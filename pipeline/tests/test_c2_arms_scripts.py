"""Tests of scripts/bouchet/frz_c2_arms.sbatch (the arm scorer's batch job) and scripts/bouchet/frz_c2_arms_stage2.sh (its second and last command), on a sandbox with the REAL kit marker functions
(scripts/bouchet/frz_c2_once.sh) and stub files in place of the scheduler and of python (`python -m eval.c2_arms ...`, `python -m eval.c2_seal env-check`): the stubs log their arguments and exit as
the test says.  Nothing of any sealed set is read.  What the launcher requires of the script (DESIGN_chain.md 7 and 7c): no argument, CODE / BASE / SEAL in the environment, #SBATCH lines, the marker
$BASE/ARMS.ONCE before $BASE/arms, c2_stage1_done, c2_stage2_take, the gate's record GATE_CHECK.json (PASS and the seal's sha256; env-check run here when the record is missing)."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SB = ROOT / "scripts" / "bouchet"
ARMS_SH, STAGE2_SH, ONCE_SH, RELEASE_SH = SB / "frz_c2_arms.sbatch", SB / "frz_c2_arms_stage2.sh", SB / "frz_c2_once.sh", SB / "frz_c2_stage2_release.sh"
HOLD_REL = re.search(r"^HOLD_REL=(\S+)$", ARMS_SH.read_text(), re.M).group(1)

STUB_PY = r"""#!/bin/bash
echo "$*" >> "$STUB_DIR/python.log"
[ "$1" = -u ] && shift
mod=$2; cmd=$3; shift 3
args=("$@")
opt() { local i; for ((i=0; i<${#args[@]}; i++)); do [ "${args[$i]}" = "$1" ] && { echo "${args[$((i+1))]}"; return; }; done; }
case "$mod $cmd" in
  "eval.c2_arms layout") echo '{}' > "$(opt --out)";;
  "eval.c2_arms identity") d=$(opt --out); mkdir -p "$d"; if [ -n "${STUB_NO_REPLAY:-}" ]; then echo '{"statement": "no root has a replay: the arithmetic arms are NOT TESTED"}' > "$d/NO_REPLAY.json"; else echo "{\"root\": \"main\", \"record\": {\"status\": \"${STUB_STATUS:-PASSED}\"}}" > "$d/identity_main.json"; fi; exit ${STUB_IDENTITY_EXIT:-0};;
  "eval.c2_arms score") d=$(opt --out); if [ "${STUB_SCORE_EXIT:-0}" = 0 ]; then mkdir -p "$d"; [ -n "${STUB_NO_SUMMARY:-}" ] || echo '{}' > "$d/summary_arms.json"; elif [ -n "${STUB_PARTIAL:-}" ]; then mkdir -p "$d"; echo partial > "$d/partial.txt"; fi; exit ${STUB_SCORE_EXIT:-0};;
  "eval.c2_seal env-check") echo '{"outcome": "PASS"}' > "$(opt --out)"; exit ${STUB_ENVCHECK_EXIT:-0};;
esac
exit 0
"""
STUB_SBATCH = '#!/bin/bash\necho "$*" >> "$STUB_DIR/sbatch.log"\necho 4242\n'
STUB_SACCT = '#!/bin/bash\necho "${STUB_SACCT_LINE:-}"\n'                                                      # the scheduler's record of the dead job, as the test says


class Box:
    def __init__(self, tmp: Path, gate: str = "PASS", roots=("main", "rep2"), replay=("main", "rep2")):
        self.tmp = tmp
        self.code = tmp / "code"
        sb = self.code / "scripts" / "bouchet"
        sb.mkdir(parents=True)
        for f in (ONCE_SH, ARMS_SH, STAGE2_SH, RELEASE_SH):
            shutil.copy(f, sb / f.name)
        for rel, txt in (("results/fullplates/thin/prior_table.csv", "x\n"), ("results/confirm/main/summary.json", "{}\n"), (HOLD_REL, "famB\n")):
            q = self.code / rel
            q.parent.mkdir(parents=True, exist_ok=True)
            q.write_text(txt)
        S = tmp / "S" / "frozen2"
        self.base, self.tvb = S / "c2", S / "tv"
        for r in roots:
            sd = self.base / r / "score"
            sd.mkdir(parents=True)
            for n in ("summary.json", "rows_items.csv", "rows_scenes.csv"):
                (sd / n).write_text("x\n")
        for r in replay:
            d = self.tvb / r
            d.mkdir(parents=True)
            for n in ("rows.csv", "manifest.json", "tv.sha256"):
                (d / n).write_text("x\n")
        self.seal = tmp / "seal" / "SEAL2.json"
        self.seal.parent.mkdir()
        self.seal.write_text("{}\n")
        self.sha = hashlib.sha256(self.seal.read_bytes()).hexdigest()
        if gate != "MISSING":
            (self.base / "GATE_CHECK.json").write_text(json.dumps({"outcome": {"FAIL": "FAIL", "OTHER": "MAYBE"}.get(gate, "PASS"), "seal_sha256": "0" * 64 if gate == "WRONG_SEAL" else self.sha}, indent=1))     # as the gate job writes it
        self.bin, self.stub = tmp / "bin", tmp / "stub"
        self.bin.mkdir()
        self.stub.mkdir()
        for name, txt in (("python", STUB_PY), ("sbatch", STUB_SBATCH), ("sacct", STUB_SACCT)):
            (self.bin / name).write_text(txt)
            (self.bin / name).chmod(0o755)
        self.env = {**os.environ, "CODE": str(self.code), "BASE": str(self.base), "SEAL": str(self.seal), "C2_ARMS_NO_CONDA": "1", "C2_ARMS_PYTHON": str(self.bin / "python"),
                    "STUB_DIR": str(self.stub), "PATH": f"{self.bin}:{os.environ['PATH']}"}
        for v in ("ARMS_STAGE", "ARMS_RECORD", "ARMS_REPAIR_RECORD", "SLURM_JOB_ID", "STUB_IDENTITY_EXIT", "STUB_STATUS", "STUB_SCORE_EXIT", "STUB_ENVCHECK_EXIT", "STUB_NO_REPLAY", "STUB_NO_SUMMARY", "STUB_PARTIAL", "STUB_SACCT_LINE"):
            self.env.pop(v, None)

    def job(self, **env):
        return subprocess.run(["bash", str(self.code / "scripts/bouchet/frz_c2_arms.sbatch")], env={**self.env, **env}, capture_output=True, text=True, cwd=str(self.tmp))

    def second(self, *args, **env):
        return subprocess.run(["bash", str(self.code / "scripts/bouchet/frz_c2_arms_stage2.sh"), *args], env={**self.env, **env}, capture_output=True, text=True, cwd=str(self.tmp))

    def release(self, job="555", header="2026-12-07 06:00 CST COORDINATION.md: stage 2 died of NODE_FAIL", slog=None, **env):
        """The kit's release of the stage 2 lock (scripts/bouchet/frz_c2_stage2_release.sh, the real one) with a stub scheduler record that shows `job` in NODE_FAIL."""
        slog = Path(slog) if slog else self.tmp / f"fz2_arms-{job}.out"
        if not slog.exists():
            slog.write_text("stage 2 started\nslurmstepd: error: *** JOB 555 ON n1 CANCELLED DUE TO NODE FAILURE ***\n")
        e = {**self.env, "STAGE2_RERUN_JOB": job, "STAGE2_RERUN_LOG": header, "STAGE2_LOG": str(slog), "STUB_SACCT_LINE": f"{job}|NODE_FAIL|0:0|n1|2000-01-01T00:00:00|2999-12-31T00:00:00", **env}
        return subprocess.run(["bash", str(self.code / "scripts/bouchet/frz_c2_stage2_release.sh")], env=e, capture_output=True, text=True, cwd=str(self.tmp))

    def pylog(self) -> list:
        f = self.stub / "python.log"
        return f.read_text().splitlines() if f.exists() else []

    def calls(self, what: str) -> list:
        return [ln for ln in self.pylog() if what in ln]

    def marker(self) -> str:
        f = self.base / "ARMS.ONCE"
        return f.read_text() if f.exists() else ""

    def stage1_not_all_passed(self):
        r = self.job(STUB_IDENTITY_EXIT="2", STUB_STATUS="NOT TESTED")
        assert r.returncode == 0, r.stderr
        return r


def test_the_scripts_parse_and_carry_what_the_launcher_and_the_kit_require():
    for f in (ARMS_SH, STAGE2_SH):
        assert subprocess.run(["bash", "-n", str(f)]).returncode == 0
    t = ARMS_SH.read_text()
    for key in ("account", "partition", "time", "mem", "job-name"):
        assert re.search(rf"^#SBATCH --{key}=\S+", t, re.M), key
    for word in ("frz_c2_once.sh", "ARMS.ONCE", "c2_once_take", "c2_stage1_done", "c2_stage2_take", "GATE_CHECK.json", "env-check"):
        assert word in t, word
    assert "ARMS_STAGE=2" in STAGE2_SH.read_text() and "--parsable" in STAGE2_SH.read_text()                                  # the second command submits; the job takes the lock
    assert not any(re.search(r"\bsbatch\b", ln) for ln in t.splitlines() if not ln.lstrip().startswith("#"))                    # the batch script itself submits nothing
    code = "\n".join(ln for ln in t.splitlines() if not ln.lstrip().startswith("#"))
    assert code.index('c2_once_take "$ONCE"') < code.index('mkdir "$ARMS"') < code.index("eval.c2_arms layout") < code.index('c2_stage1_done "$ONCE"') < code.index('c2_stage2_take "$ONCE" "same job')   # the marker before the output directory, stage 1 before stage 2
    assert code.index('c2_once_take "$ONCE" "FIRST') < code.index("\ncheck_inputs\n") < code.index("\ngate_check\n")                      # DECISIONS_13 a: the marker before the inputs and the gate's record are checked


def test_every_root_passing_stage_1_runs_stage_2_in_the_same_job_with_the_marker_in_order(tmp_path):
    b = Box(tmp_path)
    r = b.job()
    assert r.returncode == 0, r.stderr
    lines = b.marker().splitlines()
    assert [ln.split()[0] for ln in lines] == ["FIRST", "STAGE1_DONE", "STAGE2"] and "verdict=all_pass roots=main:PASSED" in lines[1] and "same job" in lines[2]
    assert (b.base / "ARMS.ONCE.STAGE2").is_file() and (b.base / "arms" / "stage2" / "summary_arms.json").is_file() and (b.base / "arms" / "roots.json").is_file()
    log = b.pylog()
    idx = [next(i for i, ln in enumerate(log) if f"eval.c2_arms {c} " in ln) for c in ("layout", "identity", "score")]
    assert idx == sorted(idx) and len(log) == 3 and "--no-replay" not in log[0]
    assert f"--seal {b.seal}" in log[1] and f"--out {b.base}/arms/stage1" in log[1] and "--repair-record" not in log[1]
    sc = log[2]
    assert f"--identity {b.base}/arms/stage1" in sc and f"--out {b.base}/arms/stage2" in sc and "--prior " in sc and "--first-test " in sc and f"--hold-list {b.code}/{HOLD_REL}" in sc and f"--seal {b.seal}" in sc and "--repair-record" not in sc
    rec = (b.base / "arms" / "arms_job.txt").read_text()
    assert "gate_record=PASS" in rec and "stage 2 done" in rec and "FAILED" not in r.stderr


def test_a_root_whose_replay_files_are_not_all_there_is_listed_without_a_replay(tmp_path):
    b = Box(tmp_path, roots=("main", "rep2", "rep3"), replay=("main",))
    assert b.job().returncode == 0
    lay = b.calls("c2_arms layout")[0]
    assert "--no-replay rep2,rep3" in lay and f"--tv-base {b.tvb}" in lay and f"--base {b.base}" in lay
    (b.tvb / "main" / "manifest.json").unlink()                                                                                 # a second box: one of the three files missing
    b2 = Box(tmp_path / "x", roots=("main", "rep2"), replay=("main", "rep2"))
    (b2.tvb / "rep2" / "tv.sha256").unlink()
    assert b2.job().returncode == 0 and "--no-replay rep2" in b2.calls("c2_arms layout")[0] and "--no-replay main" not in b2.calls("c2_arms layout")[0]


def test_stage_1_not_all_passed_ends_with_exit_0_and_leaves_stage_2_to_the_second_command(tmp_path):
    b = Box(tmp_path)
    r = b.stage1_not_all_passed()
    lines = b.marker().splitlines()
    assert [ln.split()[0] for ln in lines] == ["FIRST", "STAGE1_DONE"] and "verdict=not_all_pass roots=main:NOT_TESTED" in lines[1]
    assert not (b.base / "ARMS.ONCE.STAGE2").exists() and not (b.base / "arms" / "stage2").exists() and not b.calls("c2_arms score")
    assert "frz_c2_arms_stage2.sh" in r.stdout and "not every root passed outright" in r.stdout


def test_a_refused_or_failed_stage_1_is_a_failed_job_with_the_marker_taken(tmp_path):
    b = Box(tmp_path)
    r = b.job(STUB_IDENTITY_EXIT="1")
    assert r.returncode == 1 and "FAILED" in r.stderr
    assert b.marker().startswith("FIRST ") and "STAGE1_DONE" not in b.marker() and not b.calls("c2_arms score")
    assert b.job().returncode == 3 and len(b.calls("c2_arms layout")) == 1                                                      # the marker allows no second start
    b = Box(tmp_path / "y")
    assert b.job(STUB_SCORE_EXIT="1").returncode == 1 and "STAGE2" in b.marker() and not (b.base / "arms" / "stage2" / "summary_arms.json").exists()


def test_an_existing_marker_or_arms_directory_refuses_before_anything_is_written(tmp_path):
    b = Box(tmp_path)
    (b.base / "ARMS.ONCE").write_text("FIRST earlier\n")
    r = b.job()
    assert r.returncode == 3 and "REFUSED" in r.stderr and not (b.base / "arms").exists() and not b.pylog()
    assert b.marker() == "FIRST earlier\n"                                                                                  # a second start writes nothing into the marker of the first
    b = Box(tmp_path / "z")
    (b.base / "arms").mkdir()
    r = b.job()                                                                                                             # DECISIONS_13 a: the marker is taken first, then the directory refuses; the foreign directory is not written into
    assert r.returncode == 3 and b.marker().startswith("FIRST ") and "check=arms_directory exit=3" in b.marker() and not (b.base / "arms" / "arms_job.txt").exists() and not b.pylog()


@pytest.mark.parametrize("gate,code", [("FAIL", 5), ("WRONG_SEAL", 5), ("OTHER", 5)])
def test_the_gates_record_must_say_pass_for_this_seal_or_the_job_refuses_after_the_marker_and_says_which_check(tmp_path, gate, code):
    b = Box(tmp_path, gate=gate)
    r = b.job()
    assert r.returncode == code and "REFUSED" in r.stderr and not b.pylog()
    assert b.marker().startswith("FIRST ") and f"check=gate_record exit={code}" in b.marker() and "STAGE1_DONE" not in b.marker() and "REFUSED (check gate_record" in (b.base / "arms" / "arms_job.txt").read_text()
    assert b.job().returncode == 3 and not b.pylog()                                                                        # the job that refused is not run again (8.4)


def test_a_missing_gate_record_makes_the_job_run_env_check_itself_and_say_so(tmp_path):
    b = Box(tmp_path, gate="MISSING")
    r = b.job()
    assert r.returncode == 0, r.stderr
    ec = b.calls("eval.c2_seal env-check")
    assert len(ec) == 1 and str(b.seal) in ec[0] and "--out " in ec[0] and b.pylog().index(ec[0]) == 0                           # before stage 1
    assert "gate_record=MISSING" in (b.base / "arms" / "arms_job.txt").read_text() and (b.base / "arms" / "GATE_ENV_CHECK_BY_ARMS.json").is_file()
    b = Box(tmp_path / "w", gate="MISSING")
    r = b.job(STUB_ENVCHECK_EXIT="5")
    assert r.returncode == 5 and "env-check" in r.stderr and "check=gate_env_check exit=5" in b.marker() and len(b.pylog()) == 1 and "REFUSED (check gate_env_check" in (b.base / "arms" / "arms_job.txt").read_text()


def test_a_missing_input_refuses_after_the_marker_and_says_which_check(tmp_path):
    b = Box(tmp_path)
    (b.base / "main" / "score" / "summary.json").unlink()
    r = b.job()
    assert r.returncode == 4 and "main" in r.stderr and b.marker().startswith("FIRST ") and "check=inputs exit=4" in b.marker() and "main/score/summary.json" in (b.base / "arms" / "arms_job.txt").read_text()
    assert b.job().returncode == 3 and not b.pylog()
    b = Box(tmp_path / "v")
    (b.code / HOLD_REL).unlink()
    assert b.job().returncode == 4 and "check=inputs exit=4" in b.marker()


def test_stage_2_by_a_person_takes_the_one_lock_and_runs_stage_2_on_the_result_of_stage_1(tmp_path):
    b = Box(tmp_path)
    b.stage1_not_all_passed()
    rec = tmp_path / "record.txt"
    rec.write_text("COORDINATION.md entry: no repair made\n")
    assert b.job(ARMS_STAGE="2").returncode == 2                                                                                # no written record
    r = b.job(ARMS_STAGE="2", ARMS_RECORD=str(rec), USER="someone")
    assert r.returncode == 0, r.stderr
    lines = b.marker().splitlines()
    assert [ln.split()[0] for ln in lines] == ["FIRST", "STAGE1_DONE", "REFUSED", "STAGE2"] and "check=stage2_inputs" in lines[2] and "by a person: someone" in lines[3] and (b.base / "ARMS.ONCE.STAGE2").is_file()      # the refusal for the missing record is in the marker (DECISIONS_13 a)
    sc = b.calls("eval.c2_arms score")
    assert len(sc) == 1 and f"--identity {b.base}/arms/stage1" in sc[0] and "--repair-record" not in sc[0] and (b.base / "arms" / "stage2" / "summary_arms.json").is_file()
    r = b.job(ARMS_STAGE="2", ARMS_RECORD=str(rec))
    assert r.returncode == 3 and len(b.calls("eval.c2_arms score")) == 1                                                       # a second stage 2 is refused
    shutil.rmtree(b.base / "arms" / "stage2")
    r = b.job(ARMS_STAGE="2", ARMS_RECORD=str(rec))
    assert r.returncode == 3 and "STAGE2" in r.stderr and len(b.calls("eval.c2_arms score")) == 1                              # the lock holds even when the output is gone


def test_stage_2_with_a_repair_runs_stage_1_again_into_a_new_directory_and_hands_the_record_to_both(tmp_path):
    b = Box(tmp_path)
    b.stage1_not_all_passed()
    rec, rep = tmp_path / "record.txt", tmp_path / "repair.json"
    rec.write_text("repair made\n")
    rep.write_text("{}\n")
    r = b.job(ARMS_STAGE="2", ARMS_RECORD=str(rec), ARMS_REPAIR_RECORD=str(rep), SLURM_JOB_ID="77")
    assert r.returncode == 0, r.stderr
    ids = b.calls("eval.c2_arms identity")
    assert len(ids) == 2 and f"--repair-record {rep}" in ids[1] and f"--out {b.base}/arms/stage1_after_repair_77" in ids[1] and "--repair-record" not in ids[0]
    sc = b.calls("eval.c2_arms score")[0]
    assert f"--identity {b.base}/arms/stage1_after_repair_77" in sc and f"--repair-record {rep}" in sc
    assert b.pylog().index(ids[1]) < b.pylog().index(sc)
    b = Box(tmp_path / "u")
    b.stage1_not_all_passed()
    assert b.job(ARMS_STAGE="2", ARMS_RECORD=str(rec), ARMS_REPAIR_RECORD=str(tmp_path / "none.json")).returncode == 2 and not (b.base / "ARMS.ONCE.STAGE2").exists()
    b = Box(tmp_path / "t")
    assert b.job(ARMS_STAGE="2", ARMS_RECORD=str(rec)).returncode == 3 and not (b.base / "ARMS.ONCE").exists()                   # no stage 1 output: no stage 2


def test_the_second_command_needs_the_written_record_and_refuses_in_every_state_that_is_not_stage_1_done_and_not_all_passed(tmp_path):
    b = Box(tmp_path)
    rec = tmp_path / "record.txt"
    rec.write_text("declined in writing\n")
    for args in ((), (str(tmp_path / "none.txt"),)):
        r = b.second(*args)
        assert r.returncode == 2 and "record" in r.stderr and ("usage:" in r.stderr) == (args == ())                   # no argument at all: the usage line; a record that is no file: its own message
    (tmp_path / "empty.txt").write_text("")
    assert b.second(str(tmp_path / "empty.txt")).returncode == 2
    assert b.second(str(rec)).returncode == 3 and "stage 1 has not run" in b.second(str(rec)).stderr                           # no marker
    (b.base / "ARMS.ONCE").write_text("FIRST x\n")
    assert b.second(str(rec)).returncode == 3 and "did not finish" in b.second(str(rec)).stderr
    (b.base / "ARMS.ONCE").write_text("FIRST x\nSTAGE1_DONE y verdict=all_pass roots=main:PASSED\n")
    assert b.second(str(rec)).returncode == 3 and "names no job" in b.second(str(rec)).stderr                                  # died between its two markers (DECISIONS_13 b): the re-run rule asks for the scheduler's record (tests below)
    (b.base / "ARMS.ONCE").write_text("FIRST x\nSTAGE1_DONE y verdict=all_pass roots=main:PASSED\nSTAGE2 z same job\n")
    assert b.second(str(rec)).returncode == 3 and "every root passed outright" in b.second(str(rec)).stderr
    (b.base / "ARMS.ONCE").write_text("FIRST x\nSTAGE1_DONE y verdict=not_all_pass roots=main:FALLBACK\n")
    (b.base / "ARMS.ONCE.STAGE2").write_text("lock\n")
    assert b.second(str(rec)).returncode == 3 and "lock" in b.second(str(rec)).stderr
    (b.base / "ARMS.ONCE.STAGE2").unlink()
    (b.base / "arms" / "stage2").mkdir(parents=True)
    assert b.second(str(rec)).returncode == 3 and "stage2" in b.second(str(rec)).stderr
    assert not (b.stub / "sbatch.log").exists()                                                                                 # nothing was submitted in any refused state


def test_the_second_command_submits_stage_2_with_the_record_and_the_optional_repair_record(tmp_path):
    b = Box(tmp_path)
    (b.base / "ARMS.ONCE").write_text("FIRST x\nSTAGE1_DONE y verdict=not_all_pass roots=main:FALLBACK\n")
    rec, rep = tmp_path / "record.txt", tmp_path / "repair.json"
    rec.write_text("declined in writing\n")
    r = b.second(str(rec))
    assert r.returncode == 0 and "4242" in r.stdout, r.stderr
    log = (b.stub / "sbatch.log").read_text().splitlines()
    assert len(log) == 1 and "--parsable" in log[0] and f"--export=ALL,CODE={b.code},BASE={b.base},SEAL={b.seal},ARMS_STAGE=2,ARMS_RECORD={rec}" in log[0]
    assert log[0].endswith(f"{b.code}/scripts/bouchet/frz_c2_arms.sbatch") and "ARMS_REPAIR_RECORD" not in log[0]
    rep.write_text("{}\n")
    r = b.second(str(rec), str(rep))
    assert r.returncode == 0 and f"ARMS_RECORD={rec},ARMS_REPAIR_RECORD={rep}" in (b.stub / "sbatch.log").read_text().splitlines()[1]
    assert b.second(str(rec), str(tmp_path / "none.json")).returncode == 2
    weird = tmp_path / "a,b.txt"
    weird.write_text("x\n")
    assert b.second(str(weird)).returncode == 2 and len((b.stub / "sbatch.log").read_text().splitlines()) == 2                  # a comma cannot go through --export


# ------------------------------------------------------------------------------------------------------------------------------ DECISIONS_10: item 6 (no root with a replay) and item 3 (the seal's lists)
def test_no_root_with_a_replay_ends_stage_1_with_the_record_and_stage_2_follows_with_the_verdict_no_replay(tmp_path):
    b = Box(tmp_path)
    r = b.job(STUB_NO_REPLAY="1")
    assert r.returncode == 0, r.stderr                                                             # a clean end, not a failure
    assert "verdict=no_replay" in b.marker() and "verdict=all_pass" not in b.marker() and "no root has a replay" in b.marker()
    assert len(b.calls("eval.c2_arms score")) == 1 and (b.base / "arms" / "stage2" / "summary_arms.json").is_file() and (b.base / "ARMS.ONCE.STAGE2").exists()
    assert "no root has a replay" in (b.base / "arms" / "stage1" / "NO_REPLAY.json").read_text()
    rec = tmp_path / "rec.txt"
    rec.write_text("no repair\n")
    assert b.second(str(rec)).returncode == 3                                                      # there is no second command after it


def test_the_seals_per_root_lists_are_passed_to_layout_when_the_directory_exists_and_the_job_says_so_when_it_does_not(tmp_path):
    b = Box(tmp_path)
    (b.seal.parent / "lists" / "main").mkdir(parents=True)
    r = b.job()
    assert r.returncode == 0, r.stderr
    lay = b.calls("eval.c2_arms layout")
    assert len(lay) == 1 and f"--lists-dir {b.seal.parent / 'lists'} --list-name T2" in lay[0]
    assert f"scene_lists={b.seal.parent / 'lists'} (T2.txt of each root)" in (b.base / "arms" / "arms_job.txt").read_text()
    b2 = Box(tmp_path / "other")
    assert b2.job().returncode == 0
    assert "--lists-dir" not in b2.calls("eval.c2_arms layout")[0] and "scene_lists=none" in (b2.base / "arms" / "arms_job.txt").read_text()


def test_a_lost_gate_is_listed_as_a_deviation_of_the_summary_and_a_gate_that_passed_is_not(tmp_path):
    b = Box(tmp_path, gate="MISSING")
    assert b.job().returncode == 0
    assert "--deviation" in b.calls("eval.c2_arms score")[0] and "gate's record was missing" in b.calls("eval.c2_arms score")[0]
    b2 = Box(tmp_path / "ok")
    assert b2.job().returncode == 0 and "--deviation" not in b2.calls("eval.c2_arms score")[0]


# ------------------------------------------------------------------------------------------------------------------------------ the survivors of the mutation run of 2026-12-07 (worker 7)
def test_a_stage_2_that_exits_0_without_its_summary_is_a_failed_job(tmp_path):
    b = Box(tmp_path)
    r = b.job(STUB_NO_SUMMARY="1")
    assert r.returncode == 1 and "wrote no summary_arms.json" in r.stderr
    job = (b.base / "arms" / "arms_job.txt").read_text()
    assert "FAILED: stage 2 wrote no summary_arms.json" in job and "stage 2 done" not in job


def test_stage_1_after_a_repair_that_is_refused_or_fails_stops_the_job_before_the_lock_and_exit_2_goes_on(tmp_path):
    b = Box(tmp_path)
    b.stage1_not_all_passed()
    rec, rep = tmp_path / "record.txt", tmp_path / "repair.json"
    rec.write_text("repair made\n")
    rep.write_text("{}\n")
    r = b.job(ARMS_STAGE="2", ARMS_RECORD=str(rec), ARMS_REPAIR_RECORD=str(rep), STUB_IDENTITY_EXIT="1")
    assert r.returncode == 1 and "identity after the repair exited 1" in r.stderr
    assert not (b.base / "ARMS.ONCE.STAGE2").exists() and not b.calls("eval.c2_arms score") and "STAGE2" not in b.marker()
    r = b.job(ARMS_STAGE="2", ARMS_RECORD=str(rec), ARMS_REPAIR_RECORD=str(rep), STUB_IDENTITY_EXIT="2")           # not every root passes after the repair either: stage 2 still runs (the fallback of 3.7)
    assert r.returncode == 0, r.stderr
    assert len(b.calls("eval.c2_arms score")) == 1 and (b.base / "ARMS.ONCE.STAGE2").is_file()


def test_an_existing_stage_2_directory_refuses_the_job_before_the_lock_is_taken(tmp_path):
    b = Box(tmp_path)
    b.stage1_not_all_passed()
    (b.base / "arms" / "stage2").mkdir()
    rec = tmp_path / "record.txt"
    rec.write_text("declined in writing\n")
    r = b.job(ARMS_STAGE="2", ARMS_RECORD=str(rec))
    assert r.returncode == 3 and "arms/stage2) exists" in r.stderr
    assert not (b.base / "ARMS.ONCE.STAGE2").exists() and "STAGE2" not in b.marker() and not b.calls("eval.c2_arms score")     # refused by the directory, not by the lock


def test_a_cancelled_launch_is_refused_whatever_the_gates_record_says(tmp_path):
    b = Box(tmp_path)
    (b.base / "GATE_CANCELLED").write_text("cancelled\n")
    r = b.job()
    assert r.returncode == 5 and "GATE_CANCELLED" in r.stderr and "check=gate_record exit=5" in b.marker() and not b.pylog()
    b = Box(tmp_path / "m", gate="MISSING")
    (b.base / "GATE_CANCELLED").write_text("cancelled\n")
    assert b.job().returncode == 5 and not b.pylog()                                                                 # also without a record: env-check is not run in its place


# ------------------------------------------------------------------------------------------------------------------------------ the one re-run of a stage 2 that died of an infrastructure failure (8.4)
def test_a_stage_2_that_died_in_the_job_of_stage_1_gets_its_second_command_only_after_the_kits_release_and_only_once(tmp_path):
    b = Box(tmp_path)
    r = b.job(STUB_SCORE_EXIT="1", STUB_PARTIAL="1", SLURM_JOB_ID="555")                                             # the stub stands for the node failure: stage 2 died in the job of stage 1, a partial directory is left
    assert r.returncode == 1 and "verdict=all_pass" in b.marker() and (b.base / "ARMS.ONCE.STAGE2").is_file() and (b.base / "arms" / "stage2" / "partial.txt").is_file()
    rec = tmp_path / "record.txt"
    rec.write_text("COORDINATION.md 2026-12-07 06:00 CST: stage 2 died of NODE_FAIL; sacct: 555|NODE_FAIL\n")
    s = b.second(str(rec))
    assert s.returncode == 3 and "every root passed outright" in s.stderr and not (b.stub / "sbatch.log").exists()    # no release yet: no second command
    rl = b.release()
    assert rl.returncode == 0, rl.stderr
    assert not (b.base / "ARMS.ONCE.STAGE2").exists() and (b.base / "ARMS.ONCE.STAGE2.released_1").is_file()
    assert not (b.base / "arms" / "stage2").exists() and (b.base / "arms" / "stage2.aborted_1" / "partial.txt").is_file()   # moved aside under a logged name, never deleted
    s = b.second(str(rec))
    assert s.returncode == 0 and "4242" in s.stdout, s.stderr
    sb = (b.stub / "sbatch.log").read_text()
    assert sb.count("ARMS_STAGE=2") == 1 and f"ARMS_RECORD={rec}" in sb
    r = b.job(ARMS_STAGE="2", ARMS_RECORD=str(rec), SLURM_JOB_ID="556", USER="someone")                              # the re-run itself (what sbatch starts with the second command's export)
    assert r.returncode == 0, r.stderr
    assert [ln.split()[0] for ln in b.marker().splitlines()] == ["FIRST", "STAGE1_DONE", "STAGE2", "STAGE2_RERUN", "STAGE2"]
    assert (b.base / "ARMS.ONCE.STAGE2").is_file() and (b.base / "arms" / "stage2" / "summary_arms.json").is_file() and (b.base / "arms" / "stage2.aborted_1" / "partial.txt").is_file()
    job = (b.base / "arms" / "arms_job.txt").read_text()
    assert "stage 2 RE-RUN" in job and "attempt=1" in job and "stage2.aborted_1" in job and "NODE_FAIL" in job and "stage 2 done" in job and "COORDINATION.md" in job      # the job's own record quotes the release
    s = b.second(str(rec))
    assert s.returncode == 3 and "every root passed outright" in s.stderr and (b.stub / "sbatch.log").read_text().count("ARMS_STAGE=2") == 1       # the release is used up


def test_a_stage_2_that_left_its_summary_or_printed_a_table_is_never_released_and_so_never_run_again(tmp_path):
    b = Box(tmp_path)
    rec = tmp_path / "record.txt"
    rec.write_text("COORDINATION.md entry\n")
    assert b.job(SLURM_JOB_ID="555").returncode == 0 and (b.base / "arms" / "stage2" / "summary_arms.json").is_file()
    rl = b.release()
    assert rl.returncode == 3 and "summary_arms.json" in rl.stderr and "STAGE2_RERUN" not in b.marker() and (b.base / "ARMS.ONCE.STAGE2").is_file()
    s = b.second(str(rec))
    assert s.returncode == 3 and not (b.stub / "sbatch.log").exists()
    b2 = Box(tmp_path / "t")
    assert b2.job(STUB_SCORE_EXIT="1", STUB_PARTIAL="1", SLURM_JOB_ID="555").returncode == 1
    slog = tmp_path / "t" / "fz2_arms-555.out"
    slog.write_text("score: written to /x/arms/stage2; H1 [1.0, 2.0] p 0.01: SUPPORTED; ships: FROZEN-2\n")             # the log shows the table although no summary was left
    rl = b2.release(slog=slog)
    assert rl.returncode == 3 and "table" in rl.stderr and "STAGE2_RERUN" not in b2.marker() and (b2.base / "ARMS.ONCE.STAGE2").is_file() and (b2.base / "arms" / "stage2" / "partial.txt").is_file()
    assert b2.second(str(rec)).returncode == 3 and not (b2.stub / "sbatch.log").exists()


def test_a_stage_2_by_a_person_that_died_may_be_run_again_after_the_release_and_says_so_in_the_jobs_record(tmp_path):
    b = Box(tmp_path)
    b.stage1_not_all_passed()
    rec = tmp_path / "record.txt"
    rec.write_text("declined in writing\n")
    assert b.job(ARMS_STAGE="2", ARMS_RECORD=str(rec), STUB_SCORE_EXIT="1", STUB_PARTIAL="1", SLURM_JOB_ID="777").returncode == 1
    assert b.second(str(rec)).returncode == 3 and not (b.stub / "sbatch.log").exists()                               # the lock holds
    assert b.release(job="777").returncode == 0
    assert b.second(str(rec)).returncode == 0
    assert b.job(ARMS_STAGE="2", ARMS_RECORD=str(rec), SLURM_JOB_ID="778").returncode == 0
    jt = (b.base / "arms" / "arms_job.txt").read_text()
    assert "stage 2 RE-RUN" in jt and "job 778 started" in jt and (b.base / "arms" / "stage2.aborted_1" / "partial.txt").is_file()
    rec2 = tmp_path / "record2.txt"
    rec2.write_text("x\n")
    assert b.second(str(rec2)).returncode == 3                                                                       # the lock is taken again: no third stage 2 without a second release


# ------------------------------------------------------------------------------------------------------------------------------ the job is submitted HELD and released by a person (8.2 item 5): nothing is needed that sbatch did not capture at submission
def test_a_job_released_from_a_hold_needs_only_what_sbatch_captured_and_records_when_it_started(tmp_path):
    from datetime import datetime
    b = Box(tmp_path)
    keep = ("CODE", "BASE", "SEAL", "C2_ARMS_NO_CONDA", "C2_ARMS_PYTHON", "STUB_DIR")
    env = {**{k: b.env[k] for k in keep}, "PATH": f"{b.bin}:/usr/bin:/bin", "SLURM_JOB_ID": "9001"}                  # no USER, no TMPDIR, no terminal, no other variable of the launcher's shell
    r = subprocess.run(["bash", str(b.code / "scripts/bouchet/frz_c2_arms.sbatch")], env=env, capture_output=True, text=True, cwd="/", stdin=subprocess.DEVNULL)
    assert r.returncode == 0, r.stderr
    job = (b.base / "arms" / "arms_job.txt").read_text()
    m = re.search(r"^started=(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[-+]\d\d:\d\d)$", job, re.M)
    assert m and job.splitlines()[0] == "job=9001"
    assert abs((datetime.now().astimezone() - datetime.fromisoformat(m.group(1))).total_seconds()) < 300             # the time at which the script began to run, not the time of the submission
    assert re.match(r"FIRST \d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[-+]\d\d:\d\d job=9001 ", b.marker())


# ------------------------------------------------------------------------------------------------------------------------------ DECISIONS_13 a, b, c, g (the last worker's list)
def test_a_refusal_after_the_marker_is_recorded_with_the_check_in_the_marker_and_in_the_jobs_record_and_one_before_it_is_not(tmp_path):
    b = Box(tmp_path)
    assert b.job(ARMS_STAGE="3").returncode == 2 and not (b.base / "ARMS.ONCE").exists() and not (b.base / "arms").exists()    # before the marker: nothing recorded, nothing taken
    b = Box(tmp_path / "s2")
    assert b.job(ARMS_STAGE="2").returncode == 2 and not (b.base / "ARMS.ONCE").exists()                                        # stage 2 without a marker: the refusal creates none
    b = Box(tmp_path / "s2b")
    b.stage1_not_all_passed()
    assert b.job(ARMS_STAGE="2").returncode == 2                                                                                # no written record: stage 1's marker is there, the refusal is recorded in it and in the jobs record
    lines = b.marker().splitlines()
    assert [ln.split()[0] for ln in lines] == ["FIRST", "STAGE1_DONE", "REFUSED"] and "check=stage2_inputs exit=2" in lines[2] and "stage=2" in lines[2] and "job=" in lines[2]
    assert "REFUSED (check stage2_inputs, exit 2)" in (b.base / "arms" / "arms_job.txt").read_text() and not (b.base / "ARMS.ONCE.STAGE2").exists()


def test_the_job_records_the_release_that_started_it_and_does_not_refuse_without_one(tmp_path):
    b = Box(tmp_path)
    line = "ARMS_RELEASED 2026-12-07T08:00:00-06:00 job=9001 log=/x/log.txt header=2026-12-07_07:58_COORDINATION.md"
    (b.base / "ARMS.RELEASED").write_text(line + "\n")
    assert b.job(SLURM_JOB_ID="9001").returncode == 0 and f"arms_release={line}\n" in (b.base / "arms" / "arms_job.txt").read_text()
    b = Box(tmp_path / "n")
    assert b.job().returncode == 0 and "arms_release=none" in (b.base / "arms" / "arms_job.txt").read_text()


def test_the_limits_of_the_batch_script_are_those_of_the_measurement():
    t = ARMS_SH.read_text()
    assert re.search(r"^#SBATCH --time=03:00:00$", t, re.M) and re.search(r"^#SBATCH --mem=8G$", t, re.M) and re.search(r"^#SBATCH --cpus-per-task=1$", t, re.M)
    for word in ("12 min 53 s", "105 MB", "285 plates", "8 min 47 s", "97 MB", "92 plates", "six times", "forty times", "half an hour", "200 MB", "single core"):
        assert word in t, word
    assert "OMP_NUM_THREADS=1" in t and "MKL_NUM_THREADS=1" in t


SACCT_OK = "555|NODE_FAIL|0:0|n1|2026-12-07T06:59:00|2026-12-07T07:25:00"                                  # the job was running at 07:20, when its STAGE1_DONE line was written


def died_between_the_markers(b, job="555"):
    """ARMS.ONCE as the job of stage 1 leaves it when it dies between c2_stage1_done and c2_stage2_take: FIRST and STAGE1_DONE (verdict all_pass), no STAGE2 line, no lock."""
    (b.base / "ARMS.ONCE").write_text(f"FIRST 2026-12-07T07:00:00-06:00 job={job} code={b.code}\nSTAGE1_DONE 2026-12-07T07:20:00-06:00 verdict=all_pass roots=main:PASSED\n")
    (b.base / "arms").mkdir(exist_ok=True)
    (b.base / "arms" / "roots.json").write_text("{}\n")


def test_a_job_that_died_between_its_two_markers_gets_its_second_command_under_the_rerun_rule_of_a_job_that_is_no_cell(tmp_path):
    b = Box(tmp_path)
    died_between_the_markers(b)
    rec = tmp_path / "record.txt"
    rec.write_text("2026-12-07 07:40 CST COORDINATION.md: the arm scorer's job 555 died of NODE_FAIL between its two markers\n")
    bad = tmp_path / "bad.txt"
    bad.write_text("declined in writing\n")
    before = b.marker()

    def refused(msg, rec_path=rec, **env):
        s = b.second(str(rec_path), **env)
        assert s.returncode == 3 and msg in s.stderr, (msg, s.returncode, s.stderr)
        assert b.marker() == before and not (b.stub / "sbatch.log").exists()                                   # nothing written, nothing submitted

    refused("no scheduler evidence")                                                                          # sacct prints nothing
    for st in ("FAILED", "CANCELLED", "OUT_OF_MEMORY", "COMPLETED", "RUNNING", "PENDING", "CANCELLED by 123"):
        refused("no infrastructure state", STUB_SACCT_LINE=SACCT_OK.replace("NODE_FAIL", st))
    refused("no infrastructure state", STUB_SACCT_LINE=SACCT_OK.replace("555|", "556|"))                       # the record of another job
    refused("not the job in which stage 1 was done", STUB_SACCT_LINE=SACCT_OK.replace("06:59:00|2026-12-07T07:25:00", "05:00:00|2026-12-07T06:00:00"))      # ended before STAGE1_DONE
    refused("not the job in which stage 1 was done", STUB_SACCT_LINE=SACCT_OK.replace("06:59:00|2026-12-07T07:25:00", "07:30:00|2026-12-07T07:50:00"))      # started after it
    refused("not the job in which stage 1 was done", STUB_SACCT_LINE=SACCT_OK.replace("2026-12-07T07:25:00", "Unknown"))
    refused("not the job in which stage 1 was done", STUB_SACCT_LINE=SACCT_OK.replace("2026-12-07T06:59:00", "Unknown"))
    refused("not the job in which stage 1 was done", STUB_SACCT_LINE=SACCT_OK.replace("2026-12-07T06:59:00", ""))                    # no start in the scheduler's record
    refused("COORDINATION.md entry that logged it", bad, STUB_SACCT_LINE=SACCT_OK)                            # the record does not begin with a date
    (b.base / "ARMS.ONCE").write_text(before.replace("job=555", "job=none"))
    before = b.marker()
    refused("names no job", STUB_SACCT_LINE=SACCT_OK)
    (b.base / "ARMS.ONCE").write_text(before.replace("job=none", "job=555"))
    before = b.marker()
    (b.base / "ARMS.ONCE.STAGE2").write_text("lock\n")                                                         # the lock without a STAGE2 line (it died between the two): the lock refuses
    refused("lock", STUB_SACCT_LINE=SACCT_OK)
    (b.base / "ARMS.ONCE.STAGE2").unlink()
    (b.base / "arms" / "stage2").mkdir()
    refused("stage2", STUB_SACCT_LINE=SACCT_OK)
    (b.base / "arms" / "stage2").rmdir()
    s = b.second(str(rec), STUB_SACCT_LINE=SACCT_OK)
    assert s.returncode == 0 and "admitted" in s.stdout and "4242" in s.stdout, s.stderr
    lines = b.marker().splitlines()
    assert [ln.split()[0] for ln in lines] == ["FIRST", "STAGE1_DONE", "STAGE2_RERUN"] and "attempt=1 job=555 record=555|NODE_FAIL" in lines[2] and "log=2026-12-07_07:40_CST" in lines[2] and "lock=none" in lines[2]
    assert (b.stub / "sbatch.log").read_text().count("ARMS_STAGE=2") == 1 and f"ARMS_RECORD={rec}" in (b.stub / "sbatch.log").read_text()
    r = b.job(ARMS_STAGE="2", ARMS_RECORD=str(rec), SLURM_JOB_ID="556", USER="someone")                       # what sbatch starts: it takes the lock and says that it is a re-run
    assert r.returncode == 0, r.stderr
    assert [ln.split()[0] for ln in b.marker().splitlines()] == ["FIRST", "STAGE1_DONE", "STAGE2_RERUN", "STAGE2"] and (b.base / "ARMS.ONCE.STAGE2").is_file() and (b.base / "arms" / "stage2" / "summary_arms.json").is_file()
    jt = (b.base / "arms" / "arms_job.txt").read_text()
    assert "stage 2 RE-RUN" in jt and "attempt=1" in jt and "NODE_FAIL" in jt and "COORDINATION.md" not in jt.replace("2026-12-07_07:40_CST", "") or "2026-12-07_07:40_CST" in jt
    s = b.second(str(rec), STUB_SACCT_LINE=SACCT_OK)
    assert s.returncode == 3 and "every root passed outright" in s.stderr and (b.stub / "sbatch.log").read_text().count("ARMS_STAGE=2") == 1      # used up: stage 2 is taken


@pytest.mark.parametrize("state", ["NODE_FAIL", "BOOT_FAIL", "PREEMPTED", "TIMEOUT", "DEADLINE"])
def test_each_infrastructure_state_of_the_rule_admits_the_second_command_of_a_job_that_died_between_its_markers(tmp_path, state):
    b = Box(tmp_path)
    died_between_the_markers(b)
    rec = tmp_path / "record.txt"
    rec.write_text("2026-12-07 07:40 CST COORDINATION.md: the job died\n")
    s = b.second(str(rec), STUB_SACCT_LINE=SACCT_OK.replace("NODE_FAIL", state))
    assert s.returncode == 0, s.stderr
    assert b.marker().splitlines()[-1].startswith("STAGE2_RERUN ") and f"record=555|{state}|" in b.marker().splitlines()[-1]
