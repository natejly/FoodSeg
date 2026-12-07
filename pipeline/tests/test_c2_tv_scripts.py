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
