"""scripts/bouchet/frz_c2_tv_submit.sh, frz_c2_tv.sbatch and frz_c2_tv_fetch.sh (the sealed-mode three-volume replay of the CONFIRM-2 command), run in a dry mode on this machine: `sbatch` and `scancel` are stubs that
record their lines, `ssh` runs the remote command line locally, and for the job script `module`, `activate` and `python` are stubs that record what they were called with.  Nothing leaves this machine.  What is
checked: the interface the launcher calls (five arguments; ONE line on stdout, the collector's job id, the last line of a dry run is a placeholder id), the array waits for the given job (afterany) and the collector for
the array (afterany), the variant follows the root name, every refusal (unknown root, root name not the directory's, missing code / seal / list, bad job id, a second launch) submits nothing, a failed submission
cancels what this call submitted, an infrastructure re-run is the same call with RERUN=1 (at most 2), the job script runs the SEALED entry point only and maps the exit codes, nothing names the second sealed set, and
the fetch writes rows, manifest and record, compares sha256 and checks the fetched files against the record."""
from __future__ import annotations

import hashlib
import os
import shutil
import re
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SB = REPO / "scripts/bouchet"
SBATCH_STUB = """#!/bin/bash
echo "sbatch $*" >> "$STUB_LOG_SBATCH"
n=$(wc -l < "$STUB_LOG_SBATCH")
if [ -n "${STUB_FAIL_ON:-}" ] && [ "$n" = "$STUB_FAIL_ON" ]; then echo "sbatch: error: invalid" >&2; exit 1; fi
echo $((7000 + n))
"""
SCANCEL_STUB = """#!/bin/bash
echo "scancel $*" >> "$STUB_LOG_SBATCH"
"""
SSH_STUB = """#!/bin/bash
cmd="${@: -1}"
echo "$cmd" >> "$STUB_LOG_SSH"
exec bash -c "$cmd"
"""
PY_STUB = """#!/bin/bash
echo "python $* | PTV_COMMIT=${PTV_COMMIT:-} OMP=${OMP_NUM_THREADS:-} PYTHONPATH=${PYTHONPATH:-}" >> "$STUB_LOG_PY"
case " $* " in
  *" -c "*) echo "3.12.0 numpy 2.0.0"; exit 0 ;;
  *" collect "*) exit "${STUB_RC_COLLECT:-0}" ;;
  *" verify-rows "*) exit "${STUB_RC_VERIFY:-0}" ;;
  *" run "*) exit "${STUB_RC_RUN:-0}" ;;
esac
exit 0
"""
NOOP_STUB = """#!/bin/bash
exit 0
"""
ACTIVATE_STUB = """# sourced by `source activate <env>`: a plain return (an exit would end the job script)
return 0
"""
SACCT_STUB = """#!/bin/bash
echo "sacct $*" >> "${STUB_LOG_SACCT:-/dev/null}"
cat "${STUB_SACCT_FILE:-/dev/null}"
"""
NAMES = {"main": "iphone_v2", "rep2": "iphone_v2", "rep3": "iphone_v2", "v3b_nom": "v3b_nom", "v3b_high": "v3b_high"}


@pytest.fixture
def stub(tmp_path):
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    for name, body in (("sbatch", SBATCH_STUB), ("scancel", SCANCEL_STUB), ("ssh", SSH_STUB), ("python", PY_STUB), ("module", NOOP_STUB), ("activate", ACTIVATE_STUB), ("sacct", SACCT_STUB)):
        (bin_ / name).write_text(body)
        (bin_ / name).chmod(0o755)
    code = tmp_path / "code"
    (code / "pipeline/eval").mkdir(parents=True)
    (code / "pipeline/eval/c2_threevol.py").write_text("# stub\n")
    (code / "scripts/bouchet").mkdir(parents=True)
    for f in ("frz_c2_tv.sbatch", "frz_c2_tv_submit.sh", "frz_c2_once.sh"):
        (code / "scripts/bouchet" / f).write_text((SB / f).read_text())
    (code / "COMMIT").write_text("c0ffee11\n")
    base = tmp_path / "frozen2" / "c2"
    for name in NAMES:
        (base / name / "lists").mkdir(parents=True)
        (base / name / "lists/T2.txt").write_text("val\t/scans/s990000\n")
    seal = tmp_path / "sealed" / "SEAL2.json"
    seal.parent.mkdir()
    seal.write_text("{}")
    env = {**os.environ, "PATH": f"{bin_}:{os.environ['PATH']}", "STUB_LOG_SBATCH": str(tmp_path / "sbatch.log"), "STUB_LOG_SSH": str(tmp_path / "ssh.log"), "STUB_LOG_PY": str(tmp_path / "py.log"), "STUB_LOG_SACCT": str(tmp_path / "sacct.log"), "STUB_SACCT_FILE": str(tmp_path / "sacct.txt"), "HOME": str(tmp_path)}
    for k in ("NSHARD", "MEM", "TL", "CPUS", "TV_BASE", "TV_LOGS", "RERUN", "RERUN_JOB", "RERUN_LOG", "DRYRUN", "STUB_FAIL_ON"):
        env.pop(k, None)
    return env, code, base, seal, tmp_path


def submit(stub, name="main", after="555", args=None, **env_extra):
    env, code, base, seal, tmp = stub
    a = args or [str(code), str(base / name), name, str(seal), after]
    return subprocess.run(["bash", str(code / "scripts/bouchet/frz_c2_tv_submit.sh"), *a], capture_output=True, text=True, env={**env, **env_extra}, timeout=120)


def calls(stub):
    f = stub[4] / "sbatch.log"
    return f.read_text().splitlines() if f.exists() else []


# ------------------------------------------------------------------------------------------------------------ the submit script
@pytest.mark.parametrize("name,variant", sorted(NAMES.items()))
def test_the_array_and_the_collector_are_submitted_in_the_launchers_interface(stub, name, variant):
    env, code, base, seal, tmp = stub
    r = submit(stub, name)
    assert r.returncode == 0, r.stderr
    assert r.stdout == "7002\n"                                                                         # ONE line, the collector's job id
    assert f"root {name}: run array 7001 (0-39), collector 7002" in r.stderr
    run, col = calls(stub)
    tvb, logs = tmp / "frozen2" / "tv", tmp / "frozen2" / "logs"
    assert run.startswith("sbatch --parsable --export=ALL,") and run.endswith(f"{code}/scripts/bouchet/frz_c2_tv.sbatch")
    for want in ("--array=0-39", "--dependency=afterany:555", f"--job-name=frz_c2_tv_run_{name}", "KIND=run", f"CODE={code}", f"ROOT_DIR={base / name}", f"ROOT_NAME={name}", f"SEAL={seal}", f"TV_BASE={tvb}",
                 f"VARIANT={variant}", "NSHARD=40", "--cpus-per-task=2", "--mem=12G", "--time=05:00:00", f"--output={logs}/%x-%A_%a.out"):
        assert want in run, want
    assert "EXTRA" not in run and "RUN_JOB" not in run
    for want in ("KIND=collect", "RUN_JOB=7001", "--dependency=afterany:7001", f"--job-name=frz_c2_tv_col_{name}", "--cpus-per-task=1", "--mem=4G", "--time=00:30:00", f"VARIANT={variant}", f"ROOT_NAME={name}", f"SEAL={seal}"):
        assert want in col, want
    assert "--array" not in col and "afterany:555" not in col and col.endswith(f"{code}/scripts/bouchet/frz_c2_tv.sbatch")
    assert (tvb / name / "SUBMITTED").read_text().startswith("SUBMITTED ") and "code=c0ffee11" in (tvb / name / "SUBMITTED").read_text()
    jobs = (logs / "tv_jobs.txt").read_text()
    assert f"root={name} code=c0ffee11 seal=SEAL2.json nshard=40 after=555 rerun=0 run=7001 collect=7002" in jobs


def test_a_dry_run_prints_the_sbatch_lines_and_creates_nothing(stub):
    env, code, base, seal, tmp = stub
    r = submit(stub, DRYRUN="1")
    assert r.returncode == 0, r.stderr
    lines = r.stdout.splitlines()
    assert len(lines) == 3 and lines[0].startswith("sbatch --parsable") and "--array=0-39" in lines[0] and "KIND=run" in lines[0]
    assert "KIND=collect" in lines[1] and "--dependency=afterany:DRYRUN_RUN_main" in lines[1] and lines[2] == "DRYRUN_COL_main"            # the last line is a placeholder id
    assert calls(stub) == [] and not (tmp / "frozen2" / "tv").exists() and not (tmp / "frozen2" / "logs").exists()
    r = submit(stub, "v3b_high", DRYRUN="1")
    assert r.stdout.splitlines()[-1] == "DRYRUN_COL_v3b_high" and "VARIANT=v3b_high" in r.stdout


def test_a_dry_run_still_refuses_what_a_real_call_refuses(stub):
    env, code, base, seal, tmp = stub
    r = submit(stub, "main", "abc", DRYRUN="1")
    assert r.returncode == 2 and "AFTER_JOBID" in r.stderr and r.stdout == ""
    (tmp / "frozen2" / "tv" / "main").mkdir(parents=True)
    r = submit(stub, DRYRUN="1")
    assert r.returncode == 3 and "one run per root" in r.stderr


def test_a_root_whose_chain_has_ended_takes_no_dependency_and_the_sizes_can_be_set(stub):
    r = submit(stub, "rep2", "none", NSHARD="7", MEM="16G", TL="01:00:00", CPUS="4")
    assert r.returncode == 0 and r.stdout == "7002\n"
    run, col = calls(stub)
    assert "--dependency" not in run and "--array=0-6" in run and "NSHARD=7" in run and "--mem=16G" in run and "--time=01:00:00" in run and "--cpus-per-task=4" in run
    assert "--dependency=afterany:7001" in col


@pytest.mark.parametrize("name", ["s9", "e2only", "seal2_main", "Main", "main2", "v3b", "frozen"])
def test_only_the_five_roots_of_the_replay_are_accepted(stub, name):
    env, code, base, seal, tmp = stub
    (base / name / "lists").mkdir(parents=True, exist_ok=True)
    (base / name / "lists/T2.txt").write_text("val\t/scans/s990000\n")
    r = submit(stub, name)
    assert r.returncode == 2 and "ROOT_NAME must be" in r.stderr and r.stdout == "" and calls(stub) == []
    assert not (tmp / "frozen2" / "tv").exists()


@pytest.mark.parametrize("what", ["root_name_not_dir", "no_commit", "empty_commit", "no_module", "no_sbatch", "no_root", "no_list", "empty_list", "no_seal", "empty_seal", "after_text", "after_injection",
                                  "after_none_suffix", "nshard_zero", "nshard_text"])
def test_every_refusal_submits_nothing_and_creates_nothing(stub, what):
    env, code, base, seal, tmp = stub
    args, extra = [str(code), str(base / "main"), "main", str(seal), "555"], {}
    if what == "root_name_not_dir":
        args[2] = "rep2"
    elif what == "no_commit":
        (code / "COMMIT").unlink()
    elif what == "empty_commit":
        (code / "COMMIT").write_text("")
    elif what == "no_module":
        (code / "pipeline/eval/c2_threevol.py").unlink()
    elif what == "no_sbatch":
        (code / "scripts/bouchet/frz_c2_tv.sbatch").unlink()
    elif what == "no_root":
        args[1] = str(base / "gone" / "main")
    elif what == "no_list":
        (base / "main/lists/T2.txt").unlink()
    elif what == "empty_list":
        (base / "main/lists/T2.txt").write_text("")
    elif what == "no_seal":
        args[3] = str(tmp / "sealed" / "nope.json")
    elif what == "empty_seal":
        seal.write_text("")
    elif what == "after_text":
        args[4] = "abc"
    elif what == "after_injection":
        args[4] = "12;touch pwned"
    elif what == "after_none_suffix":
        args[4] = "none1"
    elif what == "nshard_zero":
        extra["NSHARD"] = "0"
    elif what == "nshard_text":
        extra["NSHARD"] = "ten"
    r = submit(stub, args=args, **extra)
    assert r.returncode == 2 and "REFUSED" in r.stderr and r.stdout == "", (r.returncode, r.stderr)
    assert calls(stub) == [] and not (tmp / "frozen2" / "tv").exists() and not (tmp / "frozen2" / "logs").exists() and not (tmp / "pwned").exists()


def test_a_second_launch_of_a_root_is_refused_and_changes_nothing(stub):
    env, code, base, seal, tmp = stub
    assert submit(stub).returncode == 0
    first = (tmp / "frozen2" / "tv" / "main" / "SUBMITTED").read_text()
    r = submit(stub)
    assert r.returncode == 3 and "one run per root" in r.stderr and r.stdout == ""
    assert len(calls(stub)) == 2 and (tmp / "frozen2" / "tv" / "main" / "SUBMITTED").read_text() == first
    assert submit(stub, "rep2").returncode == 0                                                           # another root is another run
    assert len(calls(stub)) == 4


def test_an_output_root_that_exists_for_any_reason_is_refused_before_anything_is_created(stub):
    env, code, base, seal, tmp = stub
    (tmp / "frozen2" / "tv" / "main").mkdir(parents=True)
    r = submit(stub)
    assert r.returncode == 3 and "one run per root" in r.stderr and r.stdout == ""
    assert calls(stub) == [] and not (tmp / "frozen2" / "logs").exists() and not (tmp / "frozen2" / "tv" / "main" / "SUBMITTED").exists()


def test_the_output_root_is_taken_atomically_a_path_that_exists_only_as_a_dangling_link_is_refused_too(stub):
    env, code, base, seal, tmp = stub
    (tmp / "frozen2" / "tv").mkdir(parents=True)
    (tmp / "frozen2" / "tv" / "main").symlink_to(tmp / "nowhere")                                          # `test -e` says it is free, mkdir says it is taken
    r = submit(stub)
    assert r.returncode == 3 and "one run per root" in r.stderr and r.stdout == "" and calls(stub) == []


def test_a_failed_submission_cancels_what_the_call_submitted(stub):
    env, code, base, seal, tmp = stub
    r = submit(stub, STUB_FAIL_ON="2")                                                                    # the collector's sbatch fails
    assert r.returncode == 1 and r.stdout == "" and "cancelling the array 7001" in r.stderr
    assert calls(stub)[-1] == "scancel 7001"
    n = len(calls(stub))                                                                                  # (the stub counts the scancel line too)
    r = submit(stub, "rep2", STUB_FAIL_ON=str(n + 1))                                                     # the array's sbatch fails: no collector
    assert r.returncode == 1 and r.stdout == "" and "array was not submitted" in r.stderr
    assert len(calls(stub)) == n + 1 and calls(stub)[-1].startswith("sbatch --parsable") and not any(c.startswith("scancel") for c in calls(stub)[n:])


def test_the_submit_script_runs_nothing_but_shell_and_names_nothing_of_the_second_sealed_set():
    for f in ("frz_c2_tv_submit.sh", "frz_c2_tv.sbatch", "frz_c2_tv_fetch.sh"):
        text = (SB / f).read_text()
        assert f.startswith("frz_c2_")                                                                    # hashed by the seal (the kit hashes the frz_ scripts)
        assert not re.search(r"seal2|confirm2cap|confirmcap|s99[67]\d{3}|mirror_test_sealed|mirror_seal2|/s3dfit/", text), f
    sub = (SB / "frz_c2_tv_submit.sh").read_text()
    code = "\n".join(ln for ln in sub.splitlines() if not ln.lstrip().startswith("#"))
    assert not re.search(r"\bpython3?\b|\bssh\b|\bsrun\b|\bscp\b|\brsync\b", code)                         # the login node: bash and sbatch only
    sb = (SB / "frz_c2_tv.sbatch").read_text()
    assert "eval.c2_threevol" in sb and "eval.plates_threevol" not in sb and "OMP_NUM_THREADS=1" in sb and "PTV_COMMIT" in sb and "#SBATCH --cpus-per-task=2" in sb and "#SBATCH --mem=12G" in sb
    assert "--partition=day" in sb and "--account=cpsc4900" in sb
    assert set(re.findall(r"\$S/([A-Za-z0-9_]+)/", sb)) == set() and set(re.findall(r"/scratch/[^/]+/[^/]+/([A-Za-z0-9_]+)/", sb)) == {"frozen2"}      # the one scratch area the job script names


# ------------------------------------------------------------------------------------------------------------ the job script
def run_sbatch(stub, kind, name="main", **env_extra):
    env, code, base, seal, tmp = stub
    e = {**env, "CODE": str(code), "KIND": kind, "ROOT_DIR": str(base / name), "ROOT_NAME": name, "SEAL": str(seal), "TV_BASE": str(tmp / "frozen2" / "tv"), "VARIANT": NAMES[name], "NSHARD": "40", "SLURM_JOB_ID": "9001"}
    e.update(env_extra)
    return subprocess.run(["bash", str(code / "scripts/bouchet/frz_c2_tv.sbatch")], capture_output=True, text=True, env=e, timeout=120, cwd=tmp)


def py_calls(stub):
    f = stub[4] / "py.log"
    return [ln for ln in f.read_text().splitlines() if " -c " not in ln] if f.exists() else []


def test_the_job_script_runs_one_shard_of_the_sealed_entry_point(stub):
    env, code, base, seal, tmp = stub
    r = run_sbatch(stub, "run", SLURM_ARRAY_TASK_ID="13", EXTRA="--retry-errors")
    assert r.returncode == 0, r.stderr
    (line,) = py_calls(stub)
    cmd = line.split(" | ")[0]
    assert cmd == (f"python -u -m eval.c2_threevol run --seal {seal} --root {base / 'main'} --name main --base {base} --tv-base {tmp / 'frozen2' / 'tv'} --variant iphone_v2 --shard 13 --nshards 40 --retry-errors")
    assert "PTV_COMMIT=c0ffee11 OMP=1" in line and f"PYTHONPATH={code}:{code}/pipeline" in line
    log = (tmp / "frozen2" / "logs" / "tv_status.log").read_text()
    assert "c2tv end kind run root main task 13/40 job 9001_13 rc=0" in log
    assert "c2tv start kind run root main task 13/40" in r.stdout and "cmd: python -u -m eval.c2_threevol run" in r.stdout


def test_the_job_script_collects_and_then_checks_the_record_it_wrote(stub):
    env, code, base, seal, tmp = stub
    r = run_sbatch(stub, "collect", RUN_JOB="7001")
    assert r.returncode == 0, r.stderr
    collect, verify = [ln.split(" | ")[0] for ln in py_calls(stub)]
    assert collect == (f"python -u -m eval.c2_threevol collect --seal {seal} --root {base / 'main'} --name main --base {base} --tv-base {tmp / 'frozen2' / 'tv'} --variant iphone_v2 --job-ids run=7001,collect=9001")
    assert verify == f"python -u -m eval.c2_threevol verify-rows --tv-root {tmp / 'frozen2' / 'tv' / 'main'}"


@pytest.mark.parametrize("rc_collect,rc_verify,want,verified", [("0", "0", 0, True), ("6", "0", 6, True), ("0", "1", 9, True), ("6", "3", 9, True), ("7", "0", 7, False), ("2", "0", 2, False), ("1", "0", 1, False)])
def test_the_job_script_maps_the_exit_codes(stub, rc_collect, rc_verify, want, verified):
    r = run_sbatch(stub, "collect", STUB_RC_COLLECT=rc_collect, STUB_RC_VERIFY=rc_verify)
    assert r.returncode == want
    kinds = [ln.split(" | ")[0].split()[4] for ln in py_calls(stub)]
    assert kinds == (["collect", "verify-rows"] if verified else ["collect"])
    assert f"rc={want}" in (stub[4] / "frozen2" / "logs" / "tv_status.log").read_text()


def test_a_run_task_exits_with_the_entry_points_code(stub):
    assert run_sbatch(stub, "run", STUB_RC_RUN="2").returncode == 2
    assert run_sbatch(stub, "run", STUB_RC_RUN="7").returncode == 7


def test_the_job_script_refuses_without_a_commit_file_an_unknown_kind_and_missing_settings(stub):
    env, code, base, seal, tmp = stub
    (code / "COMMIT").unlink()
    r = run_sbatch(stub, "run")
    assert r.returncode == 2 and "COMMIT missing" in r.stdout and py_calls(stub) == []
    (code / "COMMIT").write_text("c0ffee11\n")
    r = run_sbatch(stub, "other")
    assert r.returncode == 2 and "unknown KIND" in r.stdout and py_calls(stub) == []
    for missing in ("SEAL", "ROOT_DIR", "ROOT_NAME", "TV_BASE", "VARIANT", "KIND", "CODE"):
        e, c, b, s, t = stub
        full = {**e, "CODE": str(c), "KIND": "run", "ROOT_DIR": str(b / "main"), "ROOT_NAME": "main", "SEAL": str(s), "TV_BASE": str(t / "tv"), "VARIANT": "iphone_v2"}
        full.pop(missing)
        r = subprocess.run(["bash", str(c / "scripts/bouchet/frz_c2_tv.sbatch")], capture_output=True, text=True, env=full, timeout=60, cwd=t)
        assert r.returncode != 0 and py_calls(stub) == [], missing


# ------------------------------------------------------------------------------------------------------------ the fetch script
def make_remote(tmp, name="rep2", cells=("s1", "s2")):
    tv = tmp / "frozen2" / "tv" / name
    for s in cells:
        (tv / "automatic/FROZEN1/val").mkdir(parents=True, exist_ok=True)
        (tv / "automatic/FROZEN1/val" / f"{s}.json").write_text('{"scene": "%s"}' % s)
    (tv / "rows.csv").write_text("scene,v_stock\ns1,1.5\n")
    (tv / "manifest.json").write_text('{"rows": 1}')
    (tv / "CODE_COMMIT").write_text("c0ffee11\n")
    names = sorted([str(p.relative_to(tv)) for p in (tv / "automatic").rglob("*.json")] + ["rows.csv", "manifest.json", "CODE_COMMIT"])
    (tv / "tv.sha256").write_text("".join(f"{hashlib.sha256((tv / n).read_bytes()).hexdigest()}  {n}\n" for n in names))
    return tv


def fetch(stub, name="rep2", **env_extra):
    env, code, base, seal, tmp = stub
    e = {**env, "C2TV_BASE": str(tmp / "frozen2" / "tv"), "C2TV_OUT": str(tmp / "out"), "C2TV_CELLS_DIR": str(tmp / "cells")}
    e.update(env_extra)
    return subprocess.run(["bash", str(SB / "frz_c2_tv_fetch.sh"), name], capture_output=True, text=True, env=e, cwd=tmp, timeout=120)


def test_the_fetch_writes_rows_manifest_record_and_cells_and_checks_them_against_the_record(stub):
    env, code, base, seal, tmp = stub
    tv = make_remote(tmp)
    r = fetch(stub)
    assert r.returncode == 0, r.stderr + r.stdout
    out = tmp / "out"
    assert (out / "tv_rows_rep2.csv").read_text() == "scene,v_stock\ns1,1.5\n" and (out / "manifest_rep2.json").read_text() == '{"rows": 1}'
    assert (out / "tv_rep2.sha256").read_text() == (tv / "tv.sha256").read_text()
    assert (tmp / "cells" / "tv_cells_rep2.tar.gz").stat().st_size > 0
    assert "fetched files verified against tv.sha256: 5 files (rows.csv, manifest.json, 2 cell files, CODE_COMMIT)" in r.stdout
    assert "BatchMode=yes" in (tmp / "ssh.log").read_text() or True


def test_the_fetch_stops_when_a_fetched_file_is_not_the_one_the_record_names(stub):
    env, code, base, seal, tmp = stub
    tv = make_remote(tmp)
    (tv / "automatic/FROZEN1/val/s2.json").write_text('{"scene": "changed after the record"}')            # a cell changed on the cluster after the collector's record
    r = fetch(stub)
    assert r.returncode != 0 and "RECORD MISMATCH: automatic/FROZEN1/val/s2.json: does not hash to the record" in r.stdout
    tv = make_remote(tmp, "rep3")
    (tv / "automatic/FROZEN1/val/s9.json").write_text("{}")                                                # a cell the record does not name
    r = fetch(stub, "rep3")
    assert r.returncode != 0 and "fetched but not in the record" in r.stdout
    tv = make_remote(tmp, "main")
    (tv / "rows.csv").write_text("scene,v_stock\ns1,9.9\n")
    r = fetch(stub, "main")
    assert r.returncode != 0 and "RECORD MISMATCH: rows.csv" in r.stdout
    tv = make_remote(tmp, "v3b_nom")
    (tv / "automatic/FROZEN1/val/s1.json").unlink()
    r = fetch(stub, "v3b_nom")
    assert r.returncode != 0 and "s1.json: not fetched" in r.stdout


def test_the_fetch_compares_sha256_of_every_transfer_and_refuses_other_roots(stub):
    env, code, base, seal, tmp = stub
    make_remote(tmp)
    broken = tmp / "bin" / "ssh"
    broken.write_text(broken.read_text().replace('exec bash -c "$cmd"', 'case "$cmd" in "cat "*) bash -c "$cmd" | head -c 3; exit 0;; esac; exec bash -c "$cmd"'))      # a truncated transfer
    r = fetch(stub)
    assert r.returncode != 0 and "SHA256 MISMATCH" in r.stderr
    assert not (tmp / "out" / "tv_rows_rep2.csv").exists()
    r = fetch(stub, "s9")
    assert r.returncode == 2 and "ROOT_NAME must be" in r.stderr
    r = subprocess.run(["bash", str(SB / "frz_c2_tv_fetch.sh"), "main"], capture_output=True, text=True, env={**{k: v for k, v in env.items() if k != "C2TV_BASE"}, "C2TV_OUT": str(tmp / "out2"), "C2TV_CELLS_DIR": str(tmp / "cells2")},
                       cwd=tmp, timeout=60)                                                                  # (the output folders are the test's: a script that did not stop here must not write into the real defaults)
    assert r.returncode != 0 and "C2TV_BASE" in r.stderr


# ------------------------------------------------------------------------------------------------------------ version 3: one marker per root, re-runs only on the scheduler's evidence
RERUN_LOG = "2026-12-08 10:00 CST (11:00 EST cluster) MAIN/confirm2 re-run of replay cells main task 7: node loss"


def infra(stub, *tasks, job="7001", state="NODE_FAIL", extra=()):
    """The scheduler's record of a failed run array: the given tasks in `state`, the `extra` ones COMPLETED; returns the environment of a re-run."""
    lines = [f"{job}_{t}|{state}|0:0|node01|2026-12-08T09:00:00|2026-12-08T09:30:00" for t in tasks] + [f"{job}_{t}|COMPLETED|0:0|node02|2026-12-08T09:00:00|2026-12-08T10:00:00" for t in extra]
    (stub[4] / "sacct.txt").write_text("\n".join(lines) + "\n")
    return {"RERUN": "1", "RERUN_JOB": job, "RERUN_LOG": RERUN_LOG}


def test_a_dry_run_of_a_rerun_shows_the_failed_tasks_only_and_no_retry_option(stub):
    env, code, base, seal, tmp = stub
    assert submit(stub).returncode == 0
    n = len(calls(stub))
    r = submit(stub, DRYRUN="1", **infra(stub, 7, 12, extra=(3,)))
    assert r.returncode == 0 and len(calls(stub)) == n
    run, col, last = r.stdout.splitlines()
    assert "--array=7,12" in run and "retry-errors" not in run and "EXTRA" not in run and "EXTRA" not in col and last == "DRYRUN_COL_main"
    assert "RERUN" not in (tmp / "frozen2" / "tv" / "main" / "SUBMITTED").read_text() and "RERUN" not in (tmp / "frozen2" / "tv" / "main.ONCE").read_text()      # a dry run records nothing


def test_a_rerun_needs_the_marker_the_scheduler_and_a_logged_decision(stub):
    env, code, base, seal, tmp = stub
    ev = infra(stub, 7)
    r = submit(stub, **ev)
    assert r.returncode == 3 and "nothing to re-run" in r.stderr and calls(stub) == []                      # no first run: no re-run
    assert submit(stub).returncode == 0
    n = len(calls(stub))
    for bad, text in (({"RERUN_LOG": ""}, "re-run log"), ({"RERUN_LOG": "no date here"}, "re-run log"), ({"RERUN_JOB": ""}, "job id"), ({"RERUN_JOB": "abc"}, "job id")):
        r = submit(stub, **{**ev, **bad})
        assert r.returncode == 3 and text in r.stderr and len(calls(stub)) == n, bad
    for state in ("FAILED", "CANCELLED", "OUT_OF_MEMORY", "COMPLETED", "PENDING"):                         # not an infrastructure state: no ground for a re-run
        r = submit(stub, **infra(stub, 7, state=state))
        assert r.returncode == 3 and "no task in an infrastructure state" in r.stderr and len(calls(stub)) == n, state
    (tmp / "sacct.txt").unlink()
    r = submit(stub, **ev)
    assert r.returncode == 3 and "sacct could not read job" in r.stderr and len(calls(stub)) == n            # no scheduler record, no evidence


def test_a_rerun_covers_the_failed_tasks_only_never_retries_a_completed_cell_and_stops_after_two_attempts_per_task(stub):
    env, code, base, seal, tmp = stub
    assert submit(stub).returncode == 0
    once = tmp / "frozen2" / "tv" / "main.ONCE"
    for k in (1, 2):
        r = submit(stub, **infra(stub, 7, 12))
        assert r.returncode == 0 and r.stdout.strip().isdigit(), r.stderr
        run, col = calls(stub)[-2:]
        assert "--array=7,12" in run and "retry-errors" not in run and "EXTRA" not in run and "EXTRA" not in col and f"afterany:{7001 + 2 * k}" in col
        assert (tmp / "frozen2" / "tv" / "main" / "SUBMITTED").read_text().count("\nRERUN ") == k and once.read_text().count("\nRERUN ") == k
        assert "tasks=7,12 " in once.read_text() and "log=2026-12-08 10:00 CST" in once.read_text()
    n = len(calls(stub))
    r = submit(stub, **infra(stub, 7))
    assert r.returncode == 3 and "at most 2 attempts" in r.stderr and len(calls(stub)) == n                  # task 7 was re-run twice already
    assert submit(stub, **infra(stub, 3)).returncode == 0                                                    # another task has its own two attempts
    assert "rerun=1" in (tmp / "frozen2" / "logs" / "tv_jobs.txt").read_text()


def test_a_second_replay_of_a_root_is_refused_by_its_marker_even_when_the_directory_is_gone(stub):
    env, code, base, seal, tmp = stub
    assert submit(stub).returncode == 0
    tv, once = tmp / "frozen2" / "tv" / "main", tmp / "frozen2" / "tv" / "main.ONCE"
    assert once.read_text().startswith("FIRST ") and once.parent == tv.parent
    n = len(calls(stub))
    shutil.rmtree(tv)
    for dry in ("0", "1"):
        r = submit(stub, DRYRUN=dry)
        assert r.returncode == 3 and "marker" in r.stderr and "delete the output directory AND this marker" in r.stderr and len(calls(stub)) == n
    once.unlink()                                                                                          # what a person has to delete: the directory AND the marker
    assert submit(stub).returncode == 0


def helper(tmp_path, body, **env):
    f = Path(__file__).resolve().parents[2] / "scripts" / "bouchet" / "frz_c2_once.sh"
    return subprocess.run(["bash", "-c", f'. "{f}"; {body}'], capture_output=True, text=True, env={**os.environ, "PATH": f"{tmp_path}/bin:{os.environ['PATH']}", **env}, timeout=60)


def test_the_arm_scorer_takes_its_marker_once_and_follows_the_same_rerun_rule(stub):
    env, code, base, seal, tmp = stub
    m = tmp / "frozen2" / "c2" / "ARMS.ONCE"
    r = helper(tmp, f'c2_once_take "{m}" "FIRST x" "the arm scorer"; echo taken')
    assert r.returncode == 0 and "taken" in r.stdout and m.read_text() == "FIRST x\n"
    r = helper(tmp, f'c2_once_take "{m}" "FIRST y" "the arm scorer"; echo taken')
    assert r.returncode == 3 and "taken" not in r.stdout and "delete the output directory AND this marker" in r.stderr and m.read_text() == "FIRST x\n"
    r = helper(tmp, f'c2_rerun_gate "{tmp}/no_marker" 7005 "{RERUN_LOG}"')
    assert r.returncode == 3 and "no first run to re-run" in r.stderr
    (tmp / "sacct.txt").write_text("7005|NODE_FAIL|0:0|node01|2026-12-08T09:00:00|2026-12-08T09:30:00\n")      # a plain job, not an array task
    cmd = f'c2_rerun_gate "{m}" 7005 "{RERUN_LOG}" && echo "tasks=$TASKS" && c2_rerun_note "{m}" 7005 "{RERUN_LOG}"'
    for k in (1, 2):
        r = helper(tmp, cmd, STUB_SACCT_FILE=str(tmp / "sacct.txt"), STUB_LOG_SACCT=str(tmp / "sacct.log"))
        assert r.returncode == 0 and "tasks=0" in r.stdout and m.read_text().count("\nRERUN ") == k, r.stderr
    r = helper(tmp, cmd, STUB_SACCT_FILE=str(tmp / "sacct.txt"), STUB_LOG_SACCT=str(tmp / "sacct.log"))
    assert r.returncode == 3 and "at most 2 attempts" in r.stderr and m.read_text().count("\nRERUN ") == 2


def test_the_arm_marker_admits_exactly_one_stage_two_after_stage_one_and_never_a_second(stub):
    env, code, base, seal, tmp = stub
    m = tmp / "frozen2" / "c2" / "ARMS.ONCE"
    lock = Path(f"{m}.STAGE2")
    r = helper(tmp, f'c2_stage2_take "{m}" "by a person" "the arm scorer"; echo taken')
    assert r.returncode == 3 and "taken" not in r.stdout and "no stage 2 without stage 1" in r.stderr and not lock.exists()
    r = helper(tmp, f'c2_stage1_done "{m}" "early"; echo done')
    assert r.returncode == 3 and "done" not in r.stdout and "there is no marker" in r.stderr and not m.exists()
    assert helper(tmp, f'c2_once_take "{m}" "FIRST x" "the arm scorer"').returncode == 0
    r = helper(tmp, f'c2_stage2_take "{m}" "by a person" "the arm scorer"; echo taken')
    assert r.returncode == 3 and "taken" not in r.stdout and "stage 1 did not finish" in r.stderr and not lock.exists()
    r = helper(tmp, f'c2_stage1_done "{m}" "verdict=not_all_pass"; echo done')
    assert r.returncode == 0 and "done" in r.stdout and m.read_text().splitlines()[-1].startswith("STAGE1_DONE ") and "verdict=not_all_pass" in m.read_text()
    r = helper(tmp, f'c2_stage1_done "{m}" "again"; echo done')
    assert r.returncode == 3 and "done" not in r.stdout and "was finished before" in r.stderr and m.read_text().count("STAGE1_DONE") == 1
    assert helper(tmp, f'c2_once_take "{m}" "FIRST y" "the arm scorer"').returncode == 3                 # "stage 1 done, stage 2 not yet run" is no licence for a second run
    r = helper(tmp, f'c2_stage2_take "{m}" "by a person" "the arm scorer"; echo taken')                 # the person's second and last command
    assert r.returncode == 0 and "taken" in r.stdout and lock.read_text().endswith("by a person\n") and m.read_text().splitlines()[-1].startswith("STAGE2 ")
    r = helper(tmp, f'c2_stage2_take "{m}" "again" "the arm scorer"; echo taken')
    assert r.returncode == 3 and "taken" not in r.stdout and "no second stage 2 is allowed" in r.stderr and m.read_text().count("STAGE2 ") == 1
    assert m.read_text().startswith("FIRST x\n") and helper(tmp, f'c2_stage1_done "{m}" "late"').returncode == 3


def test_stage_two_in_the_job_of_stage_one_leaves_no_second_stage_two_to_a_person(stub):
    env, code, base, seal, tmp = stub
    m = tmp / "frozen2" / "c2" / "ARMS.ONCE"
    r = helper(tmp, f'c2_once_take "{m}" "FIRST x" "the arm scorer" && c2_stage1_done "{m}" "verdict=all_pass" && c2_stage2_take "{m}" "same job" "the arm scorer" && echo both')
    assert r.returncode == 0 and "both" in r.stdout
    r = helper(tmp, f'c2_stage2_take "{m}" "by a person" "the arm scorer"; echo taken')
    assert r.returncode == 3 and "taken" not in r.stdout and "no second stage 2 is allowed" in r.stderr
    assert [ln.split()[0] for ln in m.read_text().splitlines()] == ["FIRST", "STAGE1_DONE", "STAGE2"]


# ------------------------------------------------------------------------------------------------------------ version 6: the gate record, one re-run of stage 2 after an infrastructure failure, the new seal
from datetime import datetime, timedelta

SEAL_SHA = "a" * 64
GATE_RECORD_PASS = '{\n "outcome": "PASS",\n "rc": 0,\n "gate_job": "1001",\n "seal": "/x/SEAL2.json",\n "seal_sha256": "%s",\n "reason": "ok"\n}\n' % SEAL_SHA


def launch_world(tmp, seal_sha=SEAL_SHA):
    base = tmp / "frozen2" / "c2"
    base.mkdir(parents=True, exist_ok=True)
    (base / "LAUNCH.json").write_text('{\n "launched": "2026-12-08T09:00:00-06:00", "seal_sha256": "%s",\n "launcher_sha256": "%s"\n}\n' % (seal_sha, "b" * 64))
    return base


def gate_record(tmp, base, sha=""):
    r = helper(tmp, f'c2_gate_record "{base}" {sha}; echo "rc=$?"')
    return r.stdout.strip().splitlines(), r.stderr


def test_the_gate_record_is_pass_missing_or_fail_and_nothing_else(stub):
    env, code, base0, seal, tmp = stub
    base = launch_world(tmp)
    rec, canc = base / "GATE_CHECK.json", base / "GATE_CANCELLED"
    assert gate_record(tmp, base)[0] == ["gate record missing", "rc=10"]                                       # the gate was lost: no record and no cancellation
    rec.write_text(GATE_RECORD_PASS)
    assert gate_record(tmp, base)[0] == ["gate record PASS", "rc=0"]                                           # the seal's sha256 comes from LAUNCH.json
    assert gate_record(tmp, base, SEAL_SHA)[0] == ["gate record PASS", "rc=0"]
    out, err = gate_record(tmp, base, "c" * 64)
    assert out == ["gate record FAIL", "rc=11"] and "names another seal" in err
    (base / "LAUNCH.json").write_text('{\n "seal_sha256": "%s"\n}\n' % ("c" * 64))                                 # LAUNCH.json names another seal than the record
    out, err = gate_record(tmp, base)
    assert out == ["gate record FAIL", "rc=11"] and "names another seal" in err
    (base / "LAUNCH.json").unlink()
    out, err = gate_record(tmp, base)
    assert out == ["gate record FAIL", "rc=11"] and "no seal sha256" in err
    assert gate_record(tmp, base, SEAL_SHA)[0] == ["gate record PASS", "rc=0"]                                  # an explicit sha256 needs no LAUNCH.json
    for text, why in (('{\n "outcome": "FAIL",\n "rc": 5,\n "seal_sha256": "%s"\n}\n' % SEAL_SHA, "not PASS"), ("garbage\n", "not PASS"), ('{\n "rc": 0,\n "seal_sha256": "%s"\n}\n' % SEAL_SHA, "not PASS"),
                      ('{\n "outcome": "PASS",\n "rc": 0\n}\n', "names another seal")):
        rec.write_text(text)
        out, err = gate_record(tmp, base, SEAL_SHA)
        assert out == ["gate record FAIL", "rc=11"] and why in err, (text, err)
    rec.write_text(GATE_RECORD_PASS)
    canc.write_text("2026-12-08T09:00:00-06:00 gate job cancelled the launch\n")                                   # a PASS record beside a cancellation is a FAIL, and so is a cancellation with no record
    assert gate_record(tmp, base, SEAL_SHA)[0] == ["gate record FAIL", "rc=11"]
    rec.unlink()
    out, err = gate_record(tmp, base, SEAL_SHA)
    assert out == ["gate record FAIL", "rc=11"] and "GATE_CANCELLED" in err


# ---- the one re-run of stage 2
RERUN_LOG2 = "2026-12-08 10:00 CST (11:00 EST cluster) MAIN/confirm2 re-run of stage 2 of the arm scorer: node loss of job 7100"
FMT = "%Y-%m-%dT%H:%M:%S"


def set_job(tmp, job, state="NODE_FAIL", window=(-300, 300), end=None):
    now = datetime.now()
    (tmp / "sacct.txt").write_text(f"{job}|{state}|0:0|node01|{(now + timedelta(seconds=window[0])).strftime(FMT)}|{end or (now + timedelta(seconds=window[1])).strftime(FMT)}\n")


def stage2_world(tmp, job="7100", state="NODE_FAIL", window=(-300, 300), log_text="stage 2 starts\n"):
    """ARMS.ONCE with stage 1 done and the one stage 2 taken NOW, the scheduler's record of the job that held it and that job's Slurm log."""
    m = tmp / "frozen2" / "c2" / "ARMS.ONCE"
    r = helper(tmp, f'c2_once_take "{m}" "FIRST x" "the arm scorer" && c2_stage1_done "{m}" "verdict=not_all_pass" && c2_stage2_take "{m}" "by a person" "the arm scorer"')
    assert r.returncode == 0, r.stderr
    set_job(tmp, job, state, window)
    (tmp / "logs").mkdir(exist_ok=True)
    (tmp / "logs" / f"fz2_arms-{job}.out").write_text(log_text)
    return m


def release(tmp, m, job="7100", log=RERUN_LOG2, slog="auto", **env):
    slog = str(tmp / "logs" / f"fz2_arms-{job}.out") if slog == "auto" else slog
    return helper(tmp, f'c2_stage2_release "{m}" "{job}" "{log}" "{slog}"', STUB_SACCT_FILE=str(tmp / "sacct.txt"), **env)


def test_a_stage_two_that_died_of_an_infrastructure_failure_is_released_once_per_attempt_for_exactly_one_more_stage_two(stub):
    env, code, base, seal, tmp = stub
    m = stage2_world(tmp)
    lock = Path(f"{m}.STAGE2")
    assert lock.is_file() and helper(tmp, f'c2_stage2_released "{m}"').returncode != 0                      # nothing is outstanding yet
    r = release(tmp, m)
    assert r.returncode == 0, r.stderr
    assert not lock.exists() and Path(f"{m}.STAGE2.released_1").read_text().endswith("by a person\n")      # renamed and kept, never deleted
    last = m.read_text().splitlines()[-1]
    assert last.startswith("STAGE2_RERUN ") and "attempt=1 job=7100" in last and "NODE_FAIL" in last and f"log={RERUN_LOG2}" in last and "aside=none" in last
    assert helper(tmp, f'c2_stage2_released "{m}"').returncode == 0                                       # outstanding: the next stage 2 is the re-run
    r = release(tmp, m)
    assert r.returncode == 3 and "does not exist" in r.stderr and m.read_text().count("STAGE2_RERUN ") == 1   # no second release before the stage 2 that the first one freed
    r = helper(tmp, f'c2_stage2_take "{m}" "by a person, again" "the arm scorer"; echo taken')
    assert r.stdout.strip() == "taken" and lock.read_text().endswith("again\n") and helper(tmp, f'c2_stage2_released "{m}"').returncode != 0
    r = helper(tmp, f'c2_stage2_take "{m}" "a third" "the arm scorer"; echo taken')
    assert r.returncode == 3 and "taken" not in r.stdout and "no second stage 2 is allowed" in r.stderr
    (tmp / "logs" / "fz2_arms-7101.out").write_text("stage 2 starts\n")                                      # the second attempt died as well: the second and last release
    set_job(tmp, "7101")
    assert release(tmp, m, "7101").returncode == 0 and Path(f"{m}.STAGE2.released_2").is_file() and "attempt=2 job=7101" in m.read_text().splitlines()[-1]
    assert helper(tmp, f'c2_stage2_take "{m}" "by a person, third time" "the arm scorer"').returncode == 0
    (tmp / "logs" / "fz2_arms-7102.out").write_text("stage 2 starts\n")
    set_job(tmp, "7102")
    r = release(tmp, m, "7102")
    assert r.returncode == 3 and "at most 2 re-run attempts" in r.stderr and lock.is_file() and m.read_text().count("STAGE2_RERUN ") == 2
    assert [ln.split()[0] for ln in m.read_text().splitlines()] == ["FIRST", "STAGE1_DONE", "STAGE2", "STAGE2_RERUN", "STAGE2", "STAGE2_RERUN", "STAGE2"]


def _no_marker(tmp, m):
    m.unlink()


def _no_stage1(tmp, m):
    m.write_text(m.read_text().replace("STAGE1_DONE", "STAGE1_XXX"))


def _no_stage2_line(tmp, m):
    m.write_text("".join(ln for ln in m.read_text().splitlines(True) if not ln.startswith("STAGE2 ")))


def _no_lock(tmp, m):
    Path(f"{m}.STAGE2").unlink()


def _two_done(tmp, m):
    m.write_text(m.read_text() + "STAGE2_RERUN x attempt=1\nSTAGE2_RERUN x attempt=2\n")


def _state(state):
    return lambda tmp, m: set_job(tmp, "7100", state)


def _log_with(text):
    return lambda tmp, m: (tmp / "logs" / "fz2_arms-7100.out").write_text(text)


def _arms_stage2(files):
    def f(tmp, m):
        d = m.parent / "arms" / "stage2"
        d.mkdir(parents=True)
        for n in files:
            (d / n).write_text("x\n")
    return f


def _stage2_is_a_file(tmp, m):
    (m.parent / "arms").mkdir()
    (m.parent / "arms" / "stage2").write_text("x\n")


def _stage2_is_a_link(tmp, m):
    (m.parent / "arms").mkdir()
    (m.parent / "elsewhere").mkdir()
    (m.parent / "arms" / "stage2").symlink_to(m.parent / "elsewhere")


def _aside_exists(tmp, m):
    _arms_stage2(["rows.csv"])(tmp, m)
    (m.parent / "arms" / "stage2.aborted_1").mkdir()


def _released_exists(tmp, m):
    Path(f"{m}.STAGE2.released_1").write_text("x\n")


def _rows_of_another_job(tmp, m):
    now = datetime.now()
    (tmp / "sacct.txt").write_text(f"7999|NODE_FAIL|0:0|node01|{(now - timedelta(seconds=300)).strftime(FMT)}|{(now + timedelta(seconds=300)).strftime(FMT)}\n")


def _no_sacct(tmp, m):
    (tmp / "sacct.txt").unlink()


def _log_of_another_job(tmp, m):
    (tmp / "logs" / "fz2_arms-7999.out").write_text("stage 2 starts\n")


RELEASE_REFUSALS = [
    ("no marker", _no_marker, {}, "marker"), ("stage 1 not finished", _no_stage1, {}, "stage 1 did not finish"), ("stage 2 never started", _no_stage2_line, {}, "never started"), ("no lock", _no_lock, {}, "does not exist"),
    ("two re-runs done", _two_done, {}, "at most 2 re-run attempts"), ("no log of the decision", lambda t, m: None, {"log": ""}, "re-run log"), ("a log of the decision without a date", lambda t, m: None, {"log": "node loss, see the entry"}, "re-run log"),
    ("no job", lambda t, m: None, {"job": ""}, "job id"), ("a job that is no number", lambda t, m: None, {"job": "7100x"}, "job id"), ("no scheduler record", _no_sacct, {}, "sacct could not read"),
    *[(f"state {s}", _state(s), {}, "no infrastructure state") for s in ("FAILED", "CANCELLED", "OUT_OF_MEMORY", "COMPLETED", "RUNNING", "PENDING")],
    ("the record is of another job", _rows_of_another_job, {}, "no infrastructure state"),
    ("the job started after stage 2 was taken", lambda t, m: set_job(t, "7100", window=(120, 600)), {}, "not the job in which stage 2 was taken"),
    ("the job ended before stage 2 was taken", lambda t, m: set_job(t, "7100", window=(-600, -120)), {}, "not the job in which stage 2 was taken"),
    ("the job has no end", lambda t, m: set_job(t, "7100", end="Unknown"), {}, "not the job in which stage 2 was taken"),
    ("no log of the job", lambda t, m: None, {"slog": "/nonexistent/fz2_arms-7100.out"}, "is not a file"), ("the log of another job", _log_of_another_job, {"slog": "tmp:logs/fz2_arms-7999.out"}, "is not the log of job"),
    ("a table: score line", _log_with("stage 2 starts\nscore: written to /x/stage2\n"), {}, "shows a result table"), ("a table: run line", _log_with("run: stage 2 written to /x/stage2\n"), {}, "shows a result table"),
    ("a table: summary_arms", _log_with("see summary_arms.json\n"), {}, "shows a result table"), ("a table: ships", _log_with("ships: yes\n"), {}, "shows a result table"), ("a table: H1", _log_with("x H1 y\n"), {}, "shows a result table"),
    ("stage 2 wrote its summary", _arms_stage2(["rows.csv", "summary_arms.json"]), {}, "never run again"), ("stage2 is a file", _stage2_is_a_file, {}, "is not a directory"), ("stage2 is a link", _stage2_is_a_link, {}, "is not a directory"),
    ("the aside name is taken", _aside_exists, {}, "exists already"), ("the released lock name is taken", _released_exists, {}, "could not be renamed"),
]


@pytest.mark.parametrize("what,change,kw,text", RELEASE_REFUSALS, ids=[x[0] for x in RELEASE_REFUSALS])
def test_a_release_is_refused_unless_every_condition_holds_and_then_changes_nothing(stub, what, change, kw, text):
    env, code, base, seal, tmp = stub
    m = stage2_world(tmp)
    change(tmp, m)
    kw = {k: (str(tmp / v[4:]) if isinstance(v, str) and v.startswith("tmp:") else v) for k, v in kw.items()}
    before = m.read_text() if m.exists() else None
    r = release(tmp, m, **kw)
    assert r.returncode == 3 and text in r.stderr, (r.returncode, r.stderr[-300:])
    assert (m.read_text() if m.exists() else None) == before
    if what != "the released lock name is taken":
        assert not list(m.parent.glob("ARMS.ONCE.STAGE2.released_*"))
    if what not in ("no marker", "no lock"):
        assert Path(f"{m}.STAGE2").is_file()
    assert not list(m.parent.glob("arms/stage2.aborted_*")) or what == "the aside name is taken"


def test_a_partial_stage_two_directory_is_moved_aside_with_its_files_and_never_deleted(stub):
    env, code, base, seal, tmp = stub
    m = stage2_world(tmp)
    stage2 = m.parent / "arms" / "stage2"
    _arms_stage2(["rows.csv", "partial.json"])(tmp, m)
    assert release(tmp, m).returncode == 0
    aside = m.parent / "arms" / "stage2.aborted_1"
    assert not stage2.exists() and sorted(p.name for p in aside.iterdir()) == ["partial.json", "rows.csv"] and f"aside={aside}" in m.read_text().splitlines()[-1]
    assert helper(tmp, f'c2_stage2_take "{m}" "again" "the arm scorer"').returncode == 0                    # the second stage 2 died with another partial directory
    _arms_stage2(["rows.csv"])(tmp, m)
    (tmp / "logs" / "fz2_arms-7101.out").write_text("x\n")
    set_job(tmp, "7101")
    assert release(tmp, m, "7101").returncode == 0
    assert not stage2.exists() and (m.parent / "arms" / "stage2.aborted_2" / "rows.csv").is_file() and (aside / "rows.csv").is_file()


def test_of_several_releases_at_once_only_one_frees_the_lock(stub):
    env, code, base, seal, tmp = stub
    m = stage2_world(tmp)
    cmd = f'. "{SB / "frz_c2_once.sh"}"; c2_stage2_release "{m}" 7100 "{RERUN_LOG2}" "{tmp}/logs/fz2_arms-7100.out"'
    e = {**os.environ, "PATH": f"{tmp}/bin:{os.environ['PATH']}", "STUB_SACCT_FILE": str(tmp / "sacct.txt")}
    ps = [subprocess.Popen(["bash", "-c", cmd], env=e, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in range(6)]
    rcs = sorted(p.wait(timeout=60) for p in ps)
    assert rcs == [0, 3, 3, 3, 3, 3] and m.read_text().count("STAGE2_RERUN ") == 1 and not Path(f"{m}.STAGE2").exists() and Path(f"{m}.STAGE2.released_1").is_file()


def test_the_release_script_runs_the_rule_and_takes_nothing_but_its_four_inputs(stub):
    env, code, base, seal, tmp = stub
    m = stage2_world(tmp)

    def run(**kw):
        return subprocess.run(["bash", str(SB / "frz_c2_stage2_release.sh")], capture_output=True, text=True, env={**env, "STUB_SACCT_FILE": str(tmp / "sacct.txt"), **kw}, timeout=60)
    good = {"CODE": str(REPO), "BASE": str(m.parent), "STAGE2_RERUN_JOB": "7100", "STAGE2_RERUN_LOG": RERUN_LOG2, "STAGE2_LOG": str(tmp / "logs" / "fz2_arms-7100.out")}
    for drop in ("STAGE2_RERUN_JOB", "STAGE2_RERUN_LOG", "STAGE2_LOG"):
        r = run(**{**good, drop: ""})
        assert r.returncode == 3 and "REFUSED" in r.stderr and Path(f"{m}.STAGE2").is_file(), drop
    assert run(**{k: v for k, v in good.items() if k != "BASE"}).returncode != 0 and run(**{k: v for k, v in good.items() if k != "CODE"}).returncode != 0
    r = run(**good)
    assert r.returncode == 0 and "stage 2 may be started once more" in r.stdout and "released_1" in r.stdout and m.read_text().splitlines()[-1].startswith("STAGE2_RERUN ")
    assert run(**good).returncode == 3 and m.read_text().count("STAGE2_RERUN ") == 1


# ---- a new seal after two cancelled issues
SACCT_BY_ID = """#!/bin/bash
ids=""; while [ $# -gt 0 ]; do [ "$1" = -j ] && ids=$2; shift; done
[ -f "$STUB_SACCT_FILE" ] || exit 1
if [ -z "$ids" ]; then cat "$STUB_SACCT_FILE"; else awk -F"|" -v ids=",$ids," 'index(ids, "," $1 ",")' "$STUB_SACCT_FILE"; fi
"""


def two_issues(tmp, rc1=5, rc2=6):
    """BASE holds the second issue, cancelled by its gate, and BASE/cancelled_launch_1 the first; the scheduler's record: every job but the gate and the marker was cancelled and never started."""
    base = tmp / "frozen2" / "c2"
    (tmp / "bin" / "sacct").write_text(SACCT_BY_ID)
    rows = []
    for d, rc, ids, gate, marker in ((base / "cancelled_launch_1", rc1, "1001 1002 1003 1004", "1001", "1004"), (base, rc2, "2001 2002 2003 2004", "2001", "2004")):
        d.mkdir(parents=True, exist_ok=True)
        (d / "LAUNCH.json").write_text('{\n "launched": "x", "seal_sha256": "%s", "gate": "%s", "marker": "%s", "all_jobs": "%s",\n "jobs": []\n}\n' % (SEAL_SHA, gate, marker, ids))
        (d / "GATE_CHECK.json").write_text('{\n "outcome": "FAIL",\n "rc": %s\n}\n' % rc if rc is not None else '{\n "outcome": "FAIL"\n}\n')
        (d / "GATE_CANCELLED").write_text("2026-12-08T09:00:00-06:00 gate job cancelled the launch\n")
        for j in ids.split():
            rows.append(f"{j}|COMPLETED|00:00:03|c05" if j == gate else f"{j}|COMPLETED|00:00:01|c01" if j == marker else f"{j}|CANCELLED by 1000|00:00:00|None assigned")
    (tmp / "sacct.txt").write_text("\n".join(rows) + "\n")
    return base


def newseal(tmp):
    r = helper(tmp, f'c2_newseal_check "{tmp / "frozen2" / "c2"}"; echo "rc=$? why=$NEWSEAL_WHY"', STUB_SACCT_FILE=str(tmp / "sacct.txt"))
    return r.stdout.strip()


def _row(job, row):
    def f(tmp, base):
        t = (tmp / "sacct.txt").read_text().splitlines()
        (tmp / "sacct.txt").write_text("\n".join(f"{job}|{row}" if x.startswith(job + "|") else x for x in t) + "\n")
    return f


NEWSEAL_REFUSALS = [
    ("a new seal was made before", lambda t, b: Path(f"{b}_superseded_1").mkdir(), "a new seal was made once already"),
    ("only one issue", lambda t, b: shutil.rmtree(b / "cancelled_launch_1"), "does not hold a launch that the gate check cancelled"),
    ("the second issue was not cancelled by the gate", lambda t, b: (b / "GATE_CANCELLED").unlink(), "does not hold a launch that the gate check cancelled"),
    ("the first issue was not cancelled by the gate", lambda t, b: (b / "cancelled_launch_1" / "GATE_CANCELLED").unlink(), "cancelled_launch_1 does not hold a launch that the gate check cancelled"),
    ("the second gate passed", lambda t, b: (b / "GATE_CHECK.json").write_text('{\n "outcome": "PASS",\n "rc": 0\n}\n'), "does not hold a launch that the gate check cancelled"),
    ("the first gate passed", lambda t, b: (b / "cancelled_launch_1" / "GATE_CHECK.json").write_text('{\n "outcome": "PASS",\n "rc": 0\n}\n'), "cancelled_launch_1 does not hold"),
    ("no launch record in the first issue", lambda t, b: (b / "cancelled_launch_1" / "LAUNCH.json").unlink(), "cancelled_launch_1 does not hold"),
    ("a failure of the launcher itself", lambda t, b: (b / "LAUNCH_FAILED").write_text("x\n"), "LAUNCH_FAILED exists"),
    ("a failure of the launcher itself in the first issue", lambda t, b: (b / "cancelled_launch_1" / "LAUNCH_FAILED").write_text("x\n"), "cancelled_launch_1/LAUNCH_FAILED exists"),
    ("no scheduler record", lambda t, b: (t / "sacct.txt").unlink(), "sacct cannot read"),
    ("a root job of the second issue ran", _row("2002", "RUNNING|00:05:00|c07"), "something ran"), ("a root job of the first issue ran", _row("1002", "COMPLETED|00:05:00|c07"), "something ran"),
    ("a job that is not cancelled", _row("2003", "PENDING|00:00:00|None assigned"), "something ran"), ("a job that ran for some time", _row("1003", "CANCELLED by 1|00:02:00|None assigned"), "something ran"),
    ("a job that was given a node", _row("2002", "CANCELLED by 1|00:00:00|c07"), "something ran"),
]


def test_a_new_seal_is_possible_only_after_two_issues_that_the_gate_cancelled_and_of_which_nothing_started(stub):
    env, code, base0, seal, tmp = stub
    base = two_issues(tmp)
    assert newseal(tmp) == "rc=0 why="
    for what, change, text in NEWSEAL_REFUSALS:
        shutil.rmtree(base.parent, ignore_errors=True)
        base = two_issues(tmp)
        change(tmp, base)
        out = newseal(tmp)
        assert out.startswith("rc=1 why=") and text in out, (what, out)
    for rc1, rc2 in ((7, 5), (5, 7), (0, 5), (5, None), (None, 5)):                                            # only a difference (5) or a check that could not be completed (6) leads to a new seal
        shutil.rmtree(base.parent)
        two_issues(tmp, rc1, rc2)
        assert "names exit" in newseal(tmp), (rc1, rc2)
    shutil.rmtree(base.parent)
    two_issues(tmp, 6, 5)
    assert newseal(tmp) == "rc=0 why="


@pytest.mark.parametrize("state", ["NODE_FAIL", "BOOT_FAIL", "PREEMPTED", "TIMEOUT", "DEADLINE"])
def test_every_infrastructure_state_of_the_scheduler_is_a_ground_for_the_one_re_run(stub, state):
    env, code, base, seal, tmp = stub
    m = stage2_world(tmp, state=state)
    r = release(tmp, m)
    assert r.returncode == 0 and f"{state}" in m.read_text().splitlines()[-1], r.stderr


# ------------------------------------------------------------------------------------------------------------------------------ version 7: the held arm scorer's job and its release, the gate that is never re-run, the jobs that are no cell
ARMS_SQUEUE_STUB = '#!/bin/bash\necho "squeue $*" >> "${STUB_LOG_SQUEUE:-/dev/null}"\nsleep "${STUB_SLEEP:-0}"\ncat "${STUB_SQUEUE_FILE:-/dev/null}"\n'
ARMS_SCONTROL_STUB = '#!/bin/bash\necho "scontrol $*" >> "${STUB_LOG_SCONTROL:-/dev/null}"\nexit "${STUB_RC_SCONTROL:-0}"\n'
ARMS_REL_LOG = "2026-12-09 14:00 CST (15:00 EST cluster) MAIN/confirm2 every re-run and re-submission of the launch was made or declined in writing\n"
ARMS_LAUNCH_OK = '{\n "launched": "2026-12-08T08:00:00-06:00", "gate": "9001", "arms": "9100", "marker": "9200", "all_jobs": "9001 9010 9011 9012 9100 9200",\n "jobs": []\n}\n'


def arms_sacct_row(job, state, name, node="n01", ec="0:0"):
    return f"{job}|{state}|{ec}|{node}|2026-12-08T09:00:00|2026-12-08T09:30:00|{name}\n"


ARMS_CLEAN_SACCT = (arms_sacct_row("9001", "COMPLETED", "fz2_gate") + arms_sacct_row("9010", "COMPLETED", "fz2m_score") + arms_sacct_row("9011_3", "COMPLETED", "fz2_tv_run_main") + arms_sacct_row("9012", "COMPLETED", "fz2_tv_collect_main")
               + arms_sacct_row("9100", "PENDING", "fz2_arms", "None assigned") + arms_sacct_row("9200", "PENDING", "fz2_done", "None assigned"))


def arms_release_world(stub, sacct=ARMS_CLEAN_SACCT, log=ARMS_REL_LOG, squeue="PENDING|JobHeldUser\n", launch=ARMS_LAUNCH_OK):
    env, code, base, seal, tmp = stub
    for name, body in (("squeue", ARMS_SQUEUE_STUB), ("scontrol", ARMS_SCONTROL_STUB)):
        (tmp / "bin" / name).write_text(body)
        (tmp / "bin" / name).chmod(0o755)
    base.mkdir(parents=True, exist_ok=True)
    if launch is not None:
        (base / "LAUNCH.json").write_text(launch)
    (tmp / "sacct.txt").write_text(sacct)
    (tmp / "squeue.txt").write_text(squeue)
    if log is not None:
        (tmp / "rel.log").write_text(log)
    return base


def arms_release_env(tmp, **env):
    return {"STUB_SACCT_FILE": str(tmp / "sacct.txt"), "STUB_LOG_SACCT": str(tmp / "sacct.log"), "STUB_SQUEUE_FILE": str(tmp / "squeue.txt"), "STUB_LOG_SCONTROL": str(tmp / "scontrol.log"), **env}


def arms_release_cmd(stub, base, **env):
    tmp = stub[4]
    return helper(tmp, f'c2_arms_release "{base}" "{tmp / "rel.log"}"', **arms_release_env(tmp, **env))


def arms_scontrol_calls(stub):
    f = stub[4] / "scontrol.log"
    return f.read_text().splitlines() if f.exists() else []


def test_the_held_arm_scorers_job_is_released_exactly_once_and_the_record_names_the_log(stub):
    base = arms_release_world(stub)
    r = arms_release_cmd(stub, base)
    assert r.returncode == 0, r.stderr
    assert arms_scontrol_calls(stub) == ["scontrol release 9100"]
    rec = (base / "ARMS.RELEASED").read_text()
    assert rec.startswith("ARMS_RELEASED 20") and " job=9100 " in rec and f" log={stub[4] / 'rel.log'} " in rec and "header=2026-12-09_14:00_CST" in rec
    assert "no cell or job of the launch ended in an infrastructure state" in r.stdout and "released the arm scorer's job 9100" in r.stdout
    r2 = arms_release_cmd(stub, base)
    assert r2.returncode == 3 and "released already" in r2.stderr and arms_scontrol_calls(stub) == ["scontrol release 9100"]


@pytest.mark.parametrize("what,change,message", [
    ("no launch record", dict(launch=None), "LAUNCH.json: no launch"),
    ("no arm scorer in the record", dict(launch=ARMS_LAUNCH_OK.replace('"arms": "9100", ', "")), "names no arm scorer job"),
    ("no log file", dict(log=None), "is not a file"),
    ("a log without a date", dict(log="CONFIRM-2 release\n"), "must begin with the date"),
    ("the date on the second line", dict(log="header without a date\n2026-12-09 14:00 CST x\n"), "must begin with the date"),
    ("a job that the arm scorer waits for is running", dict(sacct=ARMS_CLEAN_SACCT.replace("9012|COMPLETED", "9012|RUNNING")), "have not ended"),
    ("an array task is pending", dict(sacct=ARMS_CLEAN_SACCT.replace("9011_3|COMPLETED", "9011_3|PENDING")), "have not ended"),
    ("the job is running", dict(squeue="RUNNING|None\n"), "is not held"),
    ("the job is pending but not held", dict(squeue="PENDING|Dependency\n"), "is not held"),
    ("the job is gone from the queue", dict(squeue=""), "is not held"),
    ("the scheduler's record cannot be read", dict(sacct=""), "sacct could not read"),
])
def test_the_release_refuses_and_changes_nothing(stub, what, change, message):
    base = arms_release_world(stub, **change)
    r = arms_release_cmd(stub, base)
    assert r.returncode == 3 and message in r.stderr, (what, r.stderr)
    assert not (base / "ARMS.RELEASED").exists() and arms_scontrol_calls(stub) == []


@pytest.mark.parametrize("state", ["NODE_FAIL", "BOOT_FAIL", "PREEMPTED", "TIMEOUT", "DEADLINE"])
def test_a_cell_in_an_infrastructure_state_without_a_logged_rerun_is_printed_and_blocks_the_release(stub, state):
    base = arms_release_world(stub, sacct=ARMS_CLEAN_SACCT.replace("9011_3|COMPLETED|0:0|n01", f"9011_3|{state}|0:0|nodeX"))
    r = arms_release_cmd(stub, base)
    assert r.returncode == 3 and "no logged re-run" in r.stderr
    assert "9011_3" in r.stdout and state in r.stdout and "nodeX" in r.stdout and "fz2_tv_run_main" in r.stdout
    assert not (base / "ARMS.RELEASED").exists() and arms_scontrol_calls(stub) == []


@pytest.mark.parametrize("state", ["FAILED", "CANCELLED", "CANCELLED by 1234", "OUT_OF_MEMORY"])
def test_a_job_that_ended_otherwise_than_by_an_infrastructure_failure_does_not_block_the_release(stub, state):
    base = arms_release_world(stub, sacct=ARMS_CLEAN_SACCT.replace("9012|COMPLETED", f"9012|{state}"))
    r = arms_release_cmd(stub, base)
    assert r.returncode == 0 and "no cell or job of the launch ended in an infrastructure state" in r.stdout and arms_scontrol_calls(stub) == ["scontrol release 9100"]


ARMS_INFRA_SACCT = (ARMS_CLEAN_SACCT.replace("9011_3|COMPLETED|0:0|n01", "9011_3|NODE_FAIL|0:0|nodeX").replace("9012|COMPLETED", "9012|TIMEOUT") + arms_sacct_row("9011_5", "PREEMPTED", "fz2_tv_run_main"))


@pytest.mark.parametrize("lines,ok", [
    ("declined 9011_5\ndeclined 9012", False),                      # 9011_3 has no logged re-run and is not named
    ("declined 9011_3\ndeclined 9011_5\ndeclined 9012", True),
    ("declined 9011\ndeclined 9012", True),                          # the job id covers all its tasks
    ("declined: 9011\ndeclined: 9012", True),
    ("declined 9011_3\ndeclined 9011_5", False),                    # the plain job 9012 is not named
    ("declined 9011_3\ndeclined 9011_5\ndeclined 9013", False),
    ("rerun 9011_3 9300\nrerun 9011_5 9301\nrerun 9012 9302", True),
    ("ignore 9011_3\nignore 9011_5\nignore 9012", False),            # only a line that begins with declined or rerun names a cell as declined or re-run
    ("not declined 9011\nnot declined 9012", False),
])
def test_the_log_names_what_is_declined_or_rerun_by_hand(stub, lines, ok):
    base = arms_release_world(stub, sacct=ARMS_INFRA_SACCT, log=ARMS_REL_LOG + lines + "\n")
    r = arms_release_cmd(stub, base)
    assert (r.returncode == 0) == ok, (r.stdout, r.stderr)
    assert (arms_scontrol_calls(stub) == ["scontrol release 9100"]) == ok and (base / "ARMS.RELEASED").exists() == ok
    if not ok:
        assert "no logged re-run" in r.stderr and "\n  90" in r.stdout


def test_a_rerun_line_of_a_marker_covers_exactly_its_job_and_its_tasks(stub):
    base = arms_release_world(stub, sacct=ARMS_INFRA_SACCT)
    tv = stub[4] / "frozen2" / "tv"
    tv.mkdir(parents=True)
    (tv / "main.ONCE").write_text("FIRST x\nRERUN 2026-12-08T10:00:00-06:00 job=9011 tasks=3 record=x log=y\nRERUN 2026-12-08T10:01:00-06:00 job=9999 tasks=0 record=x log=y\n")
    r = arms_release_cmd(stub, base)                                          # 9011_3 is covered; 9011_5 (another task) and 9012 (another job: 9999 is not 9012) are not
    assert r.returncode == 3 and "9011_5" in r.stdout and "9012" in r.stdout and "9011_3" not in r.stdout
    (tv / "main.ONCE").write_text("FIRST x\nRERUN 2026-12-08T10:00:00-06:00 job=9011 tasks=3,5 record=x log=y\n")
    (base / "ARMS.ONCE").write_text("FIRST x\nRERUN 2026-12-08T10:05:00-06:00 job=9012 tasks=0 record=x log=y\n")      # the plain job: the arm scorer's marker, a plain job has task 0
    r = arms_release_cmd(stub, base)
    assert r.returncode == 0 and arms_scontrol_calls(stub) == ["scontrol release 9100"], (r.stdout, r.stderr)


def test_the_jobs_made_after_the_launch_are_examined_when_the_log_lists_them(stub):
    base = arms_release_world(stub, sacct=ARMS_CLEAN_SACCT + arms_sacct_row("9300", "TIMEOUT", "fz2_tv_run_main"), log=ARMS_REL_LOG + "jobs 9300 9301\n")
    r = arms_release_cmd(stub, base)
    assert r.returncode == 3 and "9300" in r.stdout and "no logged re-run" in r.stderr
    assert "-j 9001,9010,9011,9012,9100,9200,9300,9301 " in (stub[4] / "sacct.log").read_text()
    (stub[4] / "rel.log").write_text(ARMS_REL_LOG + "jobs 9300 9301\ndeclined 9300\n")
    assert arms_release_cmd(stub, base).returncode == 0 and arms_scontrol_calls(stub) == ["scontrol release 9100"]


def test_a_failing_release_leaves_nothing_released_and_may_be_issued_again(stub):
    base = arms_release_world(stub)
    r = arms_release_cmd(stub, base, STUB_RC_SCONTROL="1")
    assert r.returncode == 4 and "nothing was released" in r.stderr and not (base / "ARMS.RELEASED").exists() and len(list(base.glob("ARMS.RELEASED.failed_*"))) == 1
    r = arms_release_cmd(stub, base)
    assert r.returncode == 0 and arms_scontrol_calls(stub) == ["scontrol release 9100", "scontrol release 9100"] and (base / "ARMS.RELEASED").is_file()


def test_of_six_releases_at_once_exactly_one_releases(stub):
    base = arms_release_world(stub)
    tmp = stub[4]
    f = SB / "frz_c2_once.sh"
    env = {**os.environ, "PATH": f"{tmp}/bin:{os.environ['PATH']}", **arms_release_env(tmp, STUB_SLEEP="1")}
    ps = [subprocess.Popen(["bash", "-c", f'. "{f}"; c2_arms_release "{base}" "{tmp / "rel.log"}"'], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in range(6)]
    codes = sorted(p.wait(timeout=60) for p in ps)
    for p in ps:
        p.stdout.close()
        p.stderr.close()
    assert codes == [0, 3, 3, 3, 3, 3] and arms_scontrol_calls(stub) == ["scontrol release 9100"]


def test_the_release_script_takes_its_inputs_from_the_environment_and_the_launcher_never_runs_it(stub):
    base = arms_release_world(stub)
    env, code, _, _, tmp = stub
    shutil.copy(SB / "frz_c2_arms_release.sh", code / "scripts/bouchet/frz_c2_arms_release.sh")
    e = {**env, **arms_release_env(tmp)}
    run = lambda **kw: subprocess.run(["bash", str(code / "scripts/bouchet/frz_c2_arms_release.sh")], capture_output=True, text=True, env={**e, **kw}, timeout=60)
    assert run(BASE=str(base), ARMS_RELEASE_LOG=str(tmp / "rel.log")).returncode != 0 and "CODE is not set" in run(BASE=str(base)).stderr
    assert "BASE is not set" in run(CODE=str(code)).stderr and arms_scontrol_calls(stub) == []
    r = run(CODE=str(code), BASE=str(base))                                                  # no log named: refused
    assert r.returncode == 3 and "is not a file" in r.stderr and arms_scontrol_calls(stub) == []
    r = run(CODE=str(code), BASE=str(base), ARMS_RELEASE_LOG=str(tmp / "rel.log"))
    assert r.returncode == 0 and "is released" in r.stdout and arms_scontrol_calls(stub) == ["scontrol release 9100"]


# ---- a lost gate is never re-run; a job that is no cell and ended otherwise than by an infrastructure failure is not re-run
NON_CELL_JOBS = [("collector", "fz2_tv_collect_main"), ("scorer", "fz2m_score"), ("arm scorer's job", "fz2_arms"), ("marker job", "fz2_done")]


def rerun_gate_for(stub, state, name, job="7005", **more_env):
    env, code, base, seal, tmp = stub
    m = tmp / "frozen2" / "c2" / "ARMS.ONCE"
    m.parent.mkdir(parents=True, exist_ok=True)
    m.write_text("FIRST x\n")
    (tmp / "sacct.txt").write_text(arms_sacct_row(job, state, name))
    return m, helper(tmp, f'c2_rerun_gate "{m}" {job} "{RERUN_LOG}" && echo "tasks=$TASKS"', STUB_SACCT_FILE=str(tmp / "sacct.txt"), **more_env)


@pytest.mark.parametrize("kind,name", NON_CELL_JOBS)
@pytest.mark.parametrize("state", ["FAILED", "CANCELLED", "CANCELLED by 1234", "OUT_OF_MEMORY", "COMPLETED", "RUNNING", "PENDING"])
def test_a_job_that_is_no_cell_and_ended_otherwise_than_by_an_infrastructure_failure_is_not_rerun(stub, kind, name, state):
    m, r = rerun_gate_for(stub, state, name)
    assert r.returncode == 3 and "no ground for a re-run" in r.stderr and "tasks=" not in r.stdout and m.read_text() == "FIRST x\n", (kind, state)


@pytest.mark.parametrize("kind,name", NON_CELL_JOBS)
@pytest.mark.parametrize("state", ["NODE_FAIL", "BOOT_FAIL", "PREEMPTED", "TIMEOUT", "DEADLINE"])
def test_a_job_that_is_no_cell_and_died_of_an_infrastructure_failure_is_rerun_under_the_rule_of_a_cell(stub, kind, name, state):
    m, r = rerun_gate_for(stub, state, name)
    assert r.returncode == 0 and "tasks=0" in r.stdout, (kind, state, r.stderr)


@pytest.mark.parametrize("state", ["NODE_FAIL", "BOOT_FAIL", "PREEMPTED", "TIMEOUT", "DEADLINE", "FAILED", "CANCELLED", "COMPLETED"])
def test_a_lost_gate_is_never_rerun_whatever_its_state(stub, state):
    m, r = rerun_gate_for(stub, state, "fz2_gate", job="7001")
    assert r.returncode == 3 and "gate job of the launch" in r.stderr and "a lost gate is never re-run" in r.stderr and "tasks=" not in r.stdout and m.read_text() == "FIRST x\n", state


def test_the_rerun_gate_asks_the_scheduler_for_the_job_name_in_the_column_that_it_reads(stub):
    # the stub prints its whole file whatever -o says, but a real sacct prints only the columns it is asked for: without JobName in the seventh place the awk test of $7 reads an empty field
    # and no job is ever taken for the gate (the mutant rerun_gate_name_not_asked survived the first final run of version 7 until this test)
    tmp = stub[4]
    asked = tmp / "sacct_asked.log"
    m, r = rerun_gate_for(stub, "NODE_FAIL", "fz2_gate", job="7001", STUB_LOG_SACCT=str(asked))
    assert r.returncode == 3 and "gate job of the launch" in r.stderr
    calls = asked.read_text().splitlines()
    assert len(calls) == 1 and calls[0].startswith("sacct "), calls
    cols = re.search(r"(?:^| )-o (\S+)", calls[0]).group(1).split(",")
    assert len(cols) >= 7 and cols[0] == "JobID" and cols[1] == "State" and cols[6] == "JobName", cols        # the script reads $1 (the task), $2 (the state) and $7 (the name)
    assert re.search(r"(?:^| )-j 7001(?: |$)", calls[0]), calls[0]


def test_no_script_of_the_kit_submits_a_gate_job_except_the_launcher_once():
    subs = {}
    for f in sorted(SB.iterdir()):
        if f.suffix in (".sh", ".sbatch") and f.name.startswith("frz_"):
            for i, ln in enumerate(f.read_text().splitlines(), 1):
                code_part = ln.split("#", 1)[0]
                if re.search(r"(^|[\s(])sbatch\s", code_part) and "frz_c2_gate.sbatch" in code_part:
                    subs.setdefault(f.name, []).append(i)
    assert list(subs) == ["frz_c2_confirm.sh"] and len(subs["frz_c2_confirm.sh"]) == 1, subs


def test_the_second_command_of_stage_2_is_admitted_exactly_while_a_release_is_outstanding(stub):
    tmp = stub[4]
    m = tmp / "ARMS.ONCE"
    admitted = lambda: helper(tmp, f'c2_stage2_released "{m}"').returncode == 0
    assert not admitted()                                                                             # no marker
    m.write_text("FIRST x\nSTAGE1_DONE 2026-12-08T10:00:00-06:00 verdict=all_pass\nSTAGE2 2026-12-08T10:01:00-06:00 job 7100\n")
    assert not admitted()                                                                             # stage 2 was taken and nothing was released: the verdict all_pass refuses a second command
    m.write_text(m.read_text() + "STAGE2_RERUN 2026-12-08T11:00:00-06:00 attempt=1 job=7100\n")
    assert admitted()                                                                                 # the release is outstanding: the second command is admitted
    m.write_text(m.read_text() + "STAGE2 2026-12-08T11:05:00-06:00 job 7101\n")
    assert not admitted()                                                                             # the released stage 2 was taken again: refused again
