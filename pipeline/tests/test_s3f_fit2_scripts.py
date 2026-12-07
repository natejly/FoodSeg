"""Tests of the cluster scripts of RUN 2 (scripts/bouchet/s3f_fit2_{deploy,submit,fetch}.sh and s3f_fit2.sbatch, docs/S3D_FIT.md amendment A4, stage 2d) with a stand-in for `ssh` on the PATH and a temporary HOME: without the owner's
master socket NOT ONE ssh call is made (a fresh login attempt cannot succeed and counts as a failed login against the owner's account), a code directory that is not a run-2 directory is refused, and what the submit script
sends to the cluster names only run-2 folders (fits_run2, logs_run2, gate_run2, tests_run2, mut_run2, run2_submitted_<kind>.json) and never run 1's (fits, logs, gate, tests, mut, STATUS.log).  Nothing runs on the cluster and
no ssh call leaves this machine."""
from __future__ import annotations

import os
import re
import stat
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "scripts" / "bouchet"
S = "/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36"
CODE = f"{S}/s3dfit/stage2/code_run2_abcd1234"
FAKE_SSH = """#!/bin/bash
echo "ARGS: $*" >> "$SSH_LOG"
if [ -p /dev/stdin ] || [ ! -t 0 ]; then cat >> "$SSH_LOG.stdin" 2>/dev/null; fi
case " $* " in *" -O check "*) [ -n "${FAKE_MASTER:-}" ] && exit 0 || exit 255 ;; esac
echo 4242
exit 0
"""


@pytest.fixture
def env(tmp_path):
    home, binp = tmp_path / "home", tmp_path / "bin"
    (home / ".ssh" / "cm").mkdir(parents=True)
    binp.mkdir()
    ssh = binp / "ssh"
    ssh.write_text(FAKE_SSH)
    ssh.chmod(ssh.stat().st_mode | stat.S_IXUSR)
    rsync = binp / "rsync"
    rsync.write_text('#!/bin/bash\necho "RSYNC: $*" >> "$SSH_LOG"\nexit 0\n')
    rsync.chmod(rsync.stat().st_mode | stat.S_IXUSR)
    log = tmp_path / "ssh.log"
    base = {**os.environ, "HOME": str(home), "PATH": f"{binp}:{os.environ['PATH']}", "SSH_LOG": str(log), "S3F_RUN2_LOCAL": str(tmp_path / "local")}
    base.pop("FAKE_MASTER", None)
    return {"home": home, "env": base, "log": log, "tmp": tmp_path}


def run(script, args, env, master=False, cwd=ROOT):
    e = dict(env["env"])
    if master:
        (env["home"] / ".ssh" / "cm" / "cpsc4900_njl36@128.36.4.115:22").write_text("")
        e["FAKE_MASTER"] = "1"
    p = subprocess.run(["bash", str(SCRIPTS / script), *args], cwd=cwd, env=e, capture_output=True, text=True, timeout=120)
    return p, (env["log"].read_text() if env["log"].exists() else "")


@pytest.mark.parametrize("script,args", [("s3f_fit2_submit.sh", [CODE, "gate"]), ("s3f_fit2_submit.sh", [CODE, "fits"]), ("s3f_fit2_submit.sh", [CODE, "tests"]), ("s3f_fit2_deploy.sh", ["HEAD"]), ("s3f_fit2_fetch.sh", ["fits"]),
                                         ("s3f_fit2_fetch.sh", ["gate"])])
def test_without_the_owners_master_socket_no_ssh_call_is_made(env, script, args):
    p, log = run(script, args, env)
    assert p.returncode == 3 and "no ssh master socket" in p.stderr and "no ssh call was made" in p.stderr
    assert log == ""                                                                                           # the stand-in ssh (and rsync) was not even started: not one call
    stale = env["home"] / ".ssh" / "cm" / "stale-socket"                                                       # a socket file whose master is gone: `ssh -O check` fails, and that is the only call
    stale.write_text("")
    p, log = run(script, args, env)
    assert p.returncode == 3 and "-O check" in log and log.count("ARGS:") == 1 and "RSYNC" not in log


def test_a_code_directory_that_is_not_a_run_2_directory_is_refused_before_any_remote_command(env):
    for bad in (f"{S}/s3dfit/stage2/code_a0a0445f", f"{S}/s3dfit/stage2/code_run2", f"{S}/s3dfit/stage2/fits_run2", "/tmp/code_run2_abcd1234"):
        p, log = run("s3f_fit2_submit.sh", [bad, "gate"], env, master=True)
        assert p.returncode == 2 and "not a run-2 code directory" in p.stderr, bad
        assert log.count("ARGS:") == 1 and "-O check" in log                                                   # only the check of the master socket was sent
        env["log"].unlink()
    p, _ = run("s3f_fit2_submit.sh", [CODE, "bogus"], env, master=True)
    assert p.returncode == 2 and "KIND must be" in p.stderr
    p, _ = run("s3f_fit2_fetch.sh", ["mutants"], env, master=True)
    assert p.returncode == 2 and "KIND must be" in p.stderr


RUN1_FOLDER = re.compile(r"stage2/(fits|logs|gate|tests|mut)(?![A-Za-z0-9_])|stage2/STATUS\.log|stage2/code_[0-9a-f]{8}")


@pytest.mark.parametrize("kind,args,must", [("gate", [], ["s3f2_gate", "--array=0-91", "run2_submitted_gate.json"]), ("fits", ["92", "8G", "12:00:00", "afterok:11:22:33"], ["--dependency=afterok:11:22:33", "s3f2_fits", "--array=0-91", "fits_run2/cells", "run2_submitted_fits.json", "RESUME"]),
                                            ("tests", [], ["tests_run2/list.txt", "s3f2_tests", "--array=0-9", "run2_submitted_tests.json"]), ("mutants", ["16"], ["mut_run2/list.txt", "s3f2_mutants", "--array=0-15", "run2_submitted_mutants.json"])])
def test_what_the_submit_script_sends_names_run_2_folders_only(env, kind, args, must):
    p, log = run("s3f_fit2_submit.sh", [CODE, kind, *args], env, master=True)
    assert p.returncode == 0, p.stderr
    assert p.stdout.strip().splitlines()[-1] == "4242"                                                         # the job id is the last line
    calls = [ln for ln in log.splitlines() if ln.startswith("ARGS:")]
    assert "-O check" in calls[0] and len(calls) >= 2
    remote = " ".join(calls[1:])
    for m in must:
        assert m in remote, (kind, m)
    assert "s3f_fit2.sbatch" in remote and f"{S}/s3dfit/stage2/logs_run2" in remote
    assert not RUN1_FOLDER.search(remote), (kind, RUN1_FOLDER.search(remote).group(0))                          # run 1's folders (and its code directories) are never named
    if kind == "fits":
        assert "exit 4" in remote and "fits_run2/cells is not empty" in remote                                  # the submission refuses a folder that holds cells
    if kind == "mutants":
        stdin = Path(str(env["log"]) + ".stdin").read_text().strip().splitlines()
        assert len(stdin) == 16 and all(ln for ln in stdin)                                                    # 16 lists of mutant ids written to the cluster
    if kind == "tests":
        files = Path(str(env["log"]) + ".stdin").read_text().split()
        assert "pipeline/tests/test_s3f_shapeinput.py" in files and "pipeline/tests/test_s3f_gates2b.py" in files and "pipeline/tests/test_s3f_fit2_scripts.py" in files and len(files) == 10


def test_the_fetch_script_writes_run_2_folders_only(env):
    p, log = run("s3f_fit2_fetch.sh", ["fits"], env, master=True)
    assert p.returncode == 0, p.stderr
    rsyncs = [ln for ln in log.splitlines() if ln.startswith("RSYNC:")]
    local = str(env["tmp"] / "local")
    assert len(rsyncs) == 2 and f"bouchet:{S}/s3dfit/stage2/fits_run2/ {local}/fits_run2/" in rsyncs[0] and f"{local}/logs_cluster_run2/" in rsyncs[1] and "run2_submitted_fits.json" in rsyncs[1] and "logs_run2/s3f2_fits-*" in rsyncs[1]
    assert not re.search(r"stage2/(fits|logs|gate|tests|mut)/", " ".join(rsyncs)) and not re.search(r"/(fits|gate|tests|mut)/? ", rsyncs[0].split("bouchet:")[1])      # nothing is fetched into, or from, run 1's folders
    assert sorted(p.name for p in (env["tmp"] / "local").iterdir()) == ["fits_run2", "logs_cluster_run2"]                                           # and nothing else is created locally


def test_the_sbatch_script_refuses_an_unknown_kind_and_writes_below_run_2_names_only():
    t = (SCRIPTS / "s3f_fit2.sbatch").read_text()
    assert "--output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/s3dfit/stage2/logs_run2/%x-%A_%a.out" in t and "--job-name=s3f2_fit" in t
    outs = re.findall(r"OUT=\$O/(\S+) ;;", t)
    assert outs == ["gate_run2", "fits_run2", "tests_run2", "mut_run2"] and "STATUS_run2.log" in t and 'case "$OUT" in *_run2) ;; *) echo "refusing' in t
    cmd = re.search(r'fits\)\s+CMD="([^"]+)"', t).group(1)
    assert "--no-truefit" in cmd and "--shape-input results/s3dfit/stage2/shape_input.json" in cmd and "--specs results/s3dfit/stage2/fit_specs.json" in cmd and "--out $OUT" in cmd and "--raw-mesh" not in cmd
    assert not RUN1_FOLDER.search(re.sub(r"#.*", "", t.split("set -uo pipefail", 1)[1])), "the script body names a folder of run 1"
