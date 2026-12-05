"""scripts/bouchet/c2_ctl.sh (docs/CONFIRM2_CAPTURE.md): the unattended controller of the CONFIRM-2 set (generation chain start, three captures per scene, variants -> QA -> lists, final chain), run against a throw-away copy of the cluster
state with stub squeue / sbatch / scontrol / scancel / sacct (the stubs "render" and "post-process" instantly by writing the files the real jobs would write), the generation control script `c2_ngctl.sh` stubbed, and the REAL eval.seal2cap
snapshot / rows and the REAL c2_chain.sh.  No cluster, no Blender."""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
CTL = REPO / "scripts/bouchet/c2_ctl.sh"

STUB_PY = '#!/bin/bash\nexec python3 "$@"\n'
STUB_NOOP = "#!/bin/bash\nexit 0\n"
STUB_SQUEUE = r"""#!/bin/bash
# the controller's call: squeue -r -h -u U -o '%i|%j|%T|%M|%r|%P'.  $STUB/queue.txt holds the lines; after GEN_CYCLES calls the generation chain (c2_gen, c2_fin) and the pending render array disappear, after PRIO_CYCLES calls the line
# of the waiting priority job disappears.  Other squeue calls (the successor check: -n c2_ctl -t PD) answer with $STUB/succ.txt.
case "$*" in *"-n c2_ctl"*) [ -n "$SQ_FAIL_SUCC" ] && exit 1; cat $STUB/succ.txt 2>/dev/null; exit 0;; esac
n=$(( $(cat $STUB/squeue_calls 2>/dev/null || echo 0) + 1 )); echo $n > $STUB/squeue_calls
[ "$n" -le "${SQ_FAIL_FIRST:-0}" ] && exit 1
out=$(cat $STUB/queue.txt)
[ "$n" -gt "${GEN_CYCLES:-3}" ] && out=$(echo "$out" | grep -v -E '\|c2_gen\||\|c2_fin\||c2_render')
[ "$n" -gt "${PRIO_CYCLES:-1000000}" ] && out=$(echo "$out" | grep -v 'vfz_gpu')
[ -n "$out" ] && echo "$out"
exit 0
"""
STUB_SBATCH = r"""#!/bin/bash
echo "sbatch $* STAGE=${STAGE:-}" >> $STUB/calls.log
case "$*" in *--test-only*) exit 0;; esac
case "$*" in *c2_ctl.sh*) [ -n "$FAIL_SUCC" ] && { echo "sbatch: error: Batch job submission failed: Socket timed out"; exit 1; };; esac
id=$((6000000 + $(wc -l < $STUB/calls.log)))
OUT=$C2_S/seal2
case "$*" in
  *c2_render.sbatch*)
    for a in T2 rep2 rep3; do for s in $(cat $OUT/ctl/unclaimed_$a.txt 2>/dev/null); do mkdir -p $OUT/$a/scans/$s; echo '{}' > $OUT/$a/scans/$s/gt.json; done; done;;
  *c2_cpu.sbatch*)
    case "${STAGE:-}" in
      variants) for a in T2 rep2 rep3; do for s in $(ls $OUT/$a/scans 2>/dev/null); do for v in v3b_nom v3b_high; do for l in stock $a; do mkdir -p $OUT/var/$v/$l/$s; echo '{}' > $OUT/var/$v/$l/$s/gt.json; done; done; done; done;;
      qa) mkdir -p $OUT/qa $OUT/qa_rep/rep2 $OUT/qa_rep/rep3
          for s in $(ls $OUT/T2/scans 2>/dev/null); do echo '{}' > $OUT/qa/$s.json; done
          for a in rep2 rep3; do for s in $(ls $OUT/$a/scans 2>/dev/null); do [ -d $OUT/T2/scans/$s ] && echo '{}' > $OUT/qa_rep/$a/$s.json; done; done;;
      lists) mkdir -p $OUT/lists; n=$(wc -l < $OUT/ctl/acc.txt); t=$(ls $OUT/rep3/scans 2>/dev/null | wc -l)
             printf '{\n "n_accepted_plate_confirm": %d,\n "n_all4": %d,\n "n_primary": %d,\n "n_pending": %d\n}\n' $n $t $t $((n - t)) > $OUT/lists/confirm2cap_summary.json;;
      finalize) printf '{"ok": true, "target_met": %s}\n' "${TARGET_MET:-true}" > $OUT/lists/FINAL_OK;;
    esac;;
esac
echo $id
"""
STUB_NGCTL = '#!/bin/bash\necho "ngctl $*" >> $STUB/calls.log\nexit 0\n'
STUB_SCONTROL = '#!/bin/bash\necho "scontrol $*" >> $STUB/calls.log\nexit 0\n'
STUB_SCANCEL = '#!/bin/bash\necho "scancel $*" >> $STUB/calls.log\nexit 0\n'
STUB_SACCT = '#!/bin/bash\ncat $STUB/sacct.txt 2>/dev/null\nexit 0\n'


def _row(sid, recipe="v1", seed=997):
    return {"scene": sid, "attempt": 0, "status": "accepted", "set": "confirm", "dish": "plate", "container": {"kind": "plate"}, "layout": "crowded", "seed_arg": seed, "gap_mm": "0.1 0.4",
            "recipe_requested": recipe, "recipe": recipe, "items": [{"id": 1, "family": "A", "family_fresh": False}]}


@pytest.fixture()
def sb(tmp_path):
    scratch, project, stub = tmp_path / "scratch", tmp_path / "project", tmp_path / "stub"
    out = scratch / "seal2"
    nd, code = out / "ng", tmp_path / "code"
    for d in (nd / "state/gen", out / "plan", out / "logs", stub, project, code / "scripts", code / "pipeline"):
        d.mkdir(parents=True)
    for f in (REPO / "pipeline").iterdir():
        (code / "pipeline" / f.name).symlink_to(f)
    (code / "scripts/bouchet").mkdir()
    for f in (REPO / "scripts/bouchet").iterdir():
        (code / "scripts/bouchet" / f.name).symlink_to(f)
    (code / "scripts/bouchet/c2_ngctl.sh").unlink()
    (code / "scripts/bouchet/c2_ngctl.sh").write_text(STUB_NGCTL)
    (code / "COMMIT").write_text("deadbeef\n")
    for name, body in (("python", STUB_PY), ("activate", "true\n"), ("sleep", STUB_NOOP), ("squeue", STUB_SQUEUE), ("sbatch", STUB_SBATCH), ("scontrol", STUB_SCONTROL), ("scancel", STUB_SCANCEL), ("sacct", STUB_SACCT)):
        (stub / name).write_text(body)
        (stub / name).chmod(0o755)
    sids = [("s996000", "v1", 997), ("s997000", "v2", 998), ("s996001", "v1", 997)]
    (out / "plan/queue.jsonl").write_text("".join(json.dumps({"n": i, "sid": s, "set": "confirm", "recipe": r}) + "\n" for i, (s, r, _) in enumerate(sids)))
    (nd / "config.env").write_text("NARRAY=2\nCAP_RUN=2\n")
    (nd / "manifest.jsonl").write_text(json.dumps({"scene": "s990001", "set": "val", "status": "accepted"}) + "\n" + "".join(json.dumps(_row(s, r, d)) + "\n" for s, r, d in sids))
    (nd / "sets_done").write_text("val\ntrain\nconfirm\n")                                                    # the generation target is reached
    (stub / "queue.txt").write_text("100_0|c2_gen|RUNNING|5:00|None|gpu_rtx6000\n101|c2_fin|RUNNING|5:00|None|day\n")
    for s, _, _ in sids:
        (nd / "state/gen" / f"{s}.a0.json").write_text(json.dumps({"sid": s, "secs": 600, "set": "confirm"}))
    env = dict(os.environ, STUB=str(stub), PATH=f"{stub}:{os.environ['PATH']}", C2_S=str(scratch), C2_P=str(project), CODE=str(code), INTERVAL="0", POST_GAP_S="0", WAVE_GAP_S="0", SACCT_GAP_S="0",
               GEN_CYCLES="4", USER="tester", PYTHONPATH="")
    return {"scratch": scratch, "out": out, "nd": nd, "stub": stub, "env": env, "tmp": tmp_path}


def run(sb, timeout=300, **extra):
    return subprocess.run(["bash", str(CTL)], env=dict(sb["env"], **extra), capture_output=True, text=True, timeout=timeout)


def calls(sb):
    f = sb["stub"] / "calls.log"
    return f.read_text().splitlines() if f.exists() else []


def test_starts_nothing_when_the_target_is_reached_renders_all_three_captures_and_completes(sb):
    r = run(sb)
    assert r.returncode == 0, r.stdout + r.stderr
    out = sb["out"]
    done = (out / "ctl/DONE").read_text()
    assert done.startswith("COMPLETE") and "accepted=3 t2=3 rep2=3 rep3=3 dead=0 backlog=0" in done and "all4=3" in done and "primary=3" in done and "pending=0" in done, done
    c = calls(sb)
    assert not [x for x in c if x.startswith("ngctl")]                                                            # target reached: the generation chain is not (re)started
    waves = [x for x in c if "c2_render.sbatch" in x]
    assert waves and all("--nice=200" in w and "--array=0-" in w for w in waves)
    posts = [x for x in c if "c2_cpu.sbatch" in x]
    for stage in ("variants", "qa", "lists", "e2only", "readiness", "joincheck", "finalize"):
        assert any(f"STAGE={stage}" in x for x in posts), stage                                                   # the final chain ran, every stage
    for a in ("T2", "rep2", "rep3"):
        assert sorted(p.name for p in (out / a / "scans").iterdir()) == ["s996000", "s996001", "s997000"]
    assert (out / "lists/FINAL_OK").exists() and (out / "manifest_c2.jsonl").exists() and "s990001" not in (out / "manifest_c2.jsonl").read_text()
    log = (out / "ctl/ctl.log").read_text()
    assert "self-test: sbatch works" in log and "final #1" in log and "DONE:" in log and "generation chain: target reached or STOP file present, not started" in log
    assert not (out / "FAILED").exists() and not (sb["nd"] / "STOP").exists() and "REFUSED" not in r.stdout
    assert any(x.startswith("sbatch") and "--dependency=afterany" in x and "c2_ctl.sh" in x for x in c)             # the successor controller was submitted at the start ...
    assert any(x.startswith("scancel 60") for x in c)                                                             # ... and cancelled at the real ending
    assert "gpu_h=0.50" in done                                                                                   # 3 scenes x 600 s of generation (sacct empty -> per-scene seconds), no render seconds
    assert (out / "state/t_start").exists() and (out / "STATUS.md").exists()


def test_a_shortfall_is_a_failure_marker_not_a_completion(sb):
    r = run(sb, TARGET_MET="false")
    assert r.returncode == 0, r.stdout + r.stderr
    done = (sb["out"] / "ctl/DONE").read_text()
    assert done.startswith("SHORTFALL") and (sb["out"] / "FAILED").exists()


def test_starts_the_generation_chain_when_the_target_is_not_reached_and_gives_up_after_three_restarts(sb):
    (sb["nd"] / "sets_done").write_text("val\ntrain\n")
    (sb["stub"] / "queue.txt").write_text("")                                                                     # no generation job exists at all
    r = run(sb)
    assert r.returncode == 0, r.stdout + r.stderr
    c = calls(sb)
    assert len([x for x in c if x.startswith("ngctl start")]) == 4                                                # the start + 3 restarts
    log = (sb["out"] / "ctl/ctl.log").read_text()
    assert "restart 3 of 3" in log and "given up" in log
    assert (sb["out"] / "ctl/DONE").exists()                                                                      # it finalizes with what exists instead of waiting for ever
    (sb["nd"] / "STOP").write_text("")


def test_generation_that_ends_by_its_target_while_the_controller_runs(sb):
    (sb["nd"] / "sets_done").write_text("val\ntrain\n")
    (sb["stub"] / "queue.txt").write_text("100_0|c2_gen|RUNNING|5:00|None|gpu_rtx6000\n101|c2_fin|RUNNING|5:00|None|day\n")
    r = run(sb, GEN_CYCLES="3")
    assert r.returncode == 0, r.stdout + r.stderr
    # the chain's jobs vanish after 3 squeue calls, but the target is not recorded: the controller restarts the chain (the stub) instead of finalizing early
    assert len([x for x in calls(sb) if x.startswith("ngctl start")]) >= 2


def test_priority_job_lowers_both_throttles_asks_to_yield_and_restores(sb):
    (sb["stub"] / "queue.txt").write_text("100_0|c2_gen|RUNNING|5:00|None|gpu_rtx6000\n100_1|c2_gen|PENDING|0:00|JobArrayTaskLimit|gpu_rtx6000\n101|c2_fin|RUNNING|5:00|None|day\n"
                                          "200|vfz_gpu_bT0|PENDING|0:00|Resources|gpu_rtx6000,gpu_h100\n201|vrs_gpu_a|PENDING|0:00|Resources|gpu_h200\n202|frz_gpu_b|PENDING|0:00|Dependency|gpu_rtx6000\n"
                                          "203|vfz_mid|PENDING|0:00|Resources|day\n204|par_gpu|PENDING|0:00|Nodes required for job are DOWN, DRAINED or reserved for jobs in higher priority partitions|gpu_rtx6000,gpu_h100\n"
                                          "300_5|c2_render|PENDING|0:00|Resources|gpu_rtx6000,gpu_h100\n")
    r = run(sb, GEN_CYCLES="8", PRIO_CYCLES="4", PRIO_LOWER_S="0", PRIO_YIELD_S="0", PRIO_CLEAR_S="0")
    assert r.returncode == 0, r.stdout + r.stderr
    log = (sb["out"] / "ctl/ctl.log").read_text()
    c = calls(sb)
    # only vfz_gpu_bT0 counts as a waiting job of another track: vrs_gpu_a waits for another partition (h200), frz_gpu_b for a dependency, vfz_mid is a CPU job, par_gpu waits for nodes that are down / reserved
    assert "throttles lowered (render 3, generation 3)" in log and "asked to yield" in log and "yield removed, throttles back (render 12, generation 6)" in log
    assert "scontrol update JobId=300 ArrayTaskThrottle=3" in c and "scontrol update JobId=100 ArrayTaskThrottle=3" in c
    assert "scontrol update JobId=300 ArrayTaskThrottle=12" in c and "scontrol update JobId=100 ArrayTaskThrottle=6" in c
    assert not (sb["out"] / "state/YIELD").exists()
    first_yield = log.index("asked to yield")
    assert "render wave" not in log[first_yield:log.index("yield removed")]                                       # no wave while yielding
    assert (sb["out"] / "ctl/DONE").read_text().startswith("COMPLETE")


def test_dry_run_changes_nothing(sb):
    (sb["nd"] / "sets_done").write_text("val\ntrain\n")
    (sb["stub"] / "queue.txt").write_text("")                                                                     # no generation job: a real start would submit the chain
    r = run(sb, DRY="1")
    assert r.returncode == 0, r.stdout + r.stderr
    assert not (sb["out"] / "T2").exists() and not (sb["out"] / "ctl/DONE").exists()
    log = (sb["out"] / "ctl_dry/ctl.log").read_text()
    assert "DRY would submit a render array" in log and "DRY would run: c2_ngctl.sh start" in log and "DRY: one cycle done" in log
    assert not [x for x in calls(sb) if "c2_render.sbatch" in x or x.startswith("ngctl") or "c2_ctl.sh" in x]      # only the self-test (--test-only) went to sbatch; no successor


def test_budget_stops_generation_then_cancels_renders(sb):
    (sb["stub"] / "sacct.txt").write_text("c2_gen|180:00:00\nc2_render|150:00:00\n")                            # 330 GPU-h of my jobs
    (sb["nd"] / "sets_done").write_text("val\ntrain\n")
    r = run(sb, GEN_CYCLES="3")
    assert r.returncode == 0, r.stdout + r.stderr
    log = (sb["out"] / "ctl/ctl.log").read_text()
    assert "generation stopped (STOP file" in log and "GPU budget reached" in log
    assert (sb["nd"] / "STOP").exists() and (sb["out"] / "state/STOP").exists()
    assert any(x.startswith("scancel") and "c2_render" in x for x in calls(sb))
    assert not [x for x in calls(sb) if "c2_render.sbatch" in x]                                                  # no render wave after the budget
    done = (sb["out"] / "ctl/DONE").read_text()
    assert "gpu_h=330.00" in done and done.split()[0] in ("COMPLETE", "SHORTFALL", "FINAL_CHECKS_FAILED", "INCOMPLETE_AFTER_4_FINAL_CHAINS")
    dead = sorted(p.name for p in (sb["out"] / "state/dead").glob("*.json"))                                      # every unrendered capture is a dead capture with the reason: the ending stays well defined
    assert dead == sorted(f"{a}_{s}.json" for a in ("T2", "rep2", "rep3") for s in ("s996000", "s996001", "s997000")) and "dead=9" in done
    assert "budget stop: this capture was not rendered" in json.loads((sb["out"] / "state/dead/rep2_s997000.json").read_text())["reason"]
    assert "left dead, listed" in (sb["out"] / "ctl/ctl.log").read_text() and not (sb["out"] / "ctl/ctl.log").read_text().count("retry ONCE")


def test_a_dead_capture_counts_as_resolved_and_the_infra_retry_is_recorded(sb):
    d = sb["out"] / "state/dead"
    d.mkdir(parents=True)
    (d / "rep3_s996001.json").write_text(json.dumps({"sid": "s996001", "arm": "rep3", "rc": 137, "reason": "killed", "fails": 2}, indent=1))
    r = run(sb, GEN_CYCLES="3")
    assert r.returncode == 0, r.stdout + r.stderr
    log = (sb["out"] / "ctl/ctl.log").read_text()
    assert "dead rep3_s996001" in log and "is infrastructure: retry ONCE" in log and (sb["out"] / "ctl/retried/rep3_s996001").exists()
    assert (sb["out"] / "ctl/DONE").read_text().startswith("COMPLETE")                                            # the retried capture was rendered by the next wave


def test_a_deterministic_dead_capture_stays_dead_and_is_not_retried(sb):
    d = sb["out"] / "state/dead"
    d.mkdir(parents=True)
    (d / "T2_s996001.json").write_text(json.dumps({"sid": "s996001", "arm": "T2", "rc": -1, "reason": "seed mismatch: row 997 vs stock gt.json 5", "fails": None}, indent=1))
    r = run(sb, GEN_CYCLES="3")
    assert r.returncode == 0, r.stdout + r.stderr
    assert (d / "T2_s996001.json").exists() and "is not infrastructure: left dead, listed" in (sb["out"] / "ctl/ctl.log").read_text()
    done = (sb["out"] / "ctl/DONE").read_text()
    assert "dead=1" in done and "t2=2 rep2=3 rep3=3" in done


def test_hands_over_without_a_done_marker_after_the_time_limit(sb):
    (sb["stub"] / "queue.txt").write_text("100_0|c2_gen|RUNNING|5:00|None|gpu_rtx6000\n101|c2_fin|RUNNING|5:00|None|day\n")
    r = run(sb, EXIT_AFTER_S="-1", GEN_CYCLES="1000000")
    assert r.returncode == 0, r.stdout + r.stderr
    assert not (sb["out"] / "ctl/DONE").exists() and not (sb["out"] / "FAILED").exists()
    assert "handing over to the successor controller" in (sb["out"] / "ctl/ctl.log").read_text()
    assert not [x for x in calls(sb) if x.startswith("scancel")]                                                  # the successor must survive


def test_a_pending_successor_is_not_duplicated(sb):
    (sb["stub"] / "succ.txt").write_text("5551234\n")
    r = run(sb)
    assert r.returncode == 0, r.stdout + r.stderr
    assert not [x for x in calls(sb) if "c2_ctl.sh" in x]
    assert "a pending successor controller exists: 5551234" in (sb["out"] / "ctl/ctl.log").read_text()


def test_refuses_an_output_root_outside_the_seal2_tree(sb):
    r = run(sb, OUT=str(sb["scratch"] / "traincap"))
    assert r.returncode == 2 and "REFUSED" in r.stdout


def test_runs_with_no_generation_manifest_yet(sb):
    (sb["nd"] / "manifest.jsonl").unlink()
    (sb["nd"] / "sets_done").write_text("val\ntrain\n")
    (sb["stub"] / "queue.txt").write_text("100_0|c2_gen|RUNNING|5:00|None|gpu_rtx6000\n101|c2_fin|RUNNING|5:00|None|day\n")
    r = run(sb, DRY="1")
    assert r.returncode == 0, r.stdout + r.stderr
    log = (sb["out"] / "ctl_dry/ctl.log").read_text()
    assert "state refresh failed" not in log and "acc 0" in log or "DRY: one cycle done" in log
    assert (sb["out"] / "manifest_c2.jsonl").read_text() == "" and "scenes: accepted 0" in (sb["out"] / "ctl_dry/state.txt").read_text()


def test_a_failed_successor_submission_is_visible_and_a_failed_handover_is_a_failure_marker(sb):
    (sb["stub"] / "queue.txt").write_text("100_0|c2_gen|RUNNING|5:00|None|gpu_rtx6000\n101|c2_fin|RUNNING|5:00|None|day\n")
    r = run(sb, FAIL_SUCC="1", EXIT_AFTER_S="-1", GEN_CYCLES="1000000")
    assert r.returncode == 0, r.stdout + r.stderr
    log = (sb["out"] / "ctl/ctl.log").read_text()
    assert "successor controller submission FAILED" in log and "handing over" not in log
    done = (sb["out"] / "ctl/DONE").read_text()
    assert done.startswith("HANDOVER_FAILED") and (sb["out"] / "FAILED").exists()                                 # never a silent stall: the wait script sees the failure marker
    assert "no successor controller could be submitted" in (sb["out"] / "ctl/state.txt").read_text()


def test_the_do_not_score_marker_is_created_when_missing_and_never_overwritten(sb):
    r = run(sb)
    assert r.returncode == 0, r.stdout + r.stderr
    txt = (sb["out"] / "DO_NOT_SCORE").read_text()
    assert "CONFIRM-2 scenes (s996000-s997999) are sealed test data: no pipeline run and no reading of pipeline output on them until a pre-registration is sealed by MAIN." in txt
    (sb["out"] / "DO_NOT_SCORE").write_text("mine\n")
    run(sb, DRY="1")
    r = run(sb, EXIT_AFTER_S="-1", GEN_CYCLES="1000000")
    assert (sb["out"] / "DO_NOT_SCORE").read_text() == "mine\n"


def test_no_second_generation_chain_while_a_chain_job_exists(sb):
    (sb["nd"] / "sets_done").write_text("val\ntrain\n")                                                           # target not reached
    r = run(sb, EXIT_AFTER_S="-1", GEN_CYCLES="1000000")
    assert r.returncode == 0, r.stdout + r.stderr
    assert not [x for x in calls(sb) if x.startswith("ngctl")]
    assert "not started again" in (sb["out"] / "ctl/ctl.log").read_text()


def test_a_failing_squeue_is_unknown_not_nothing_queued(sb):
    (sb["nd"] / "sets_done").write_text("val\ntrain\n")
    (sb["stub"] / "queue.txt").write_text("")                                                                     # no chain job (but the answer is only trusted when squeue works)
    r = run(sb, SQ_FAIL_FIRST="5", SQ_FAIL_SUCC="1", EXIT_AFTER_S="-1")
    assert r.returncode == 0, r.stdout + r.stderr
    log = (sb["out"] / "ctl/ctl.log").read_text()
    c = calls(sb)
    assert "squeue keeps failing: no successor controller was submitted" in log and "generation start is deferred" in log
    assert len([x for x in c if "c2_ctl.sh" in x and "--dependency" in x]) == 1 and "handing over to the successor controller 60" in log          # no successor at the start (squeue unknown), exactly one at the hand-over
    assert len([x for x in c if x.startswith("ngctl start")]) == 1                                                # started once, in the first cycle with a working squeue (not twice, not never)
    assert log.index("generation start is deferred") < log.index("generation chain start")


def test_throttles_lowered_by_a_predecessor_are_put_back_at_the_start(sb):
    (sb["stub"] / "queue.txt").write_text("100_0|c2_gen|RUNNING|5:00|None|gpu_rtx6000\n100_1|c2_gen|PENDING|0:00|JobArrayTaskLimit|gpu_rtx6000\n101|c2_fin|RUNNING|5:00|None|day\n"
                                          "300_5|c2_render|PENDING|0:00|Resources|gpu_rtx6000,gpu_h100\n")
    r = run(sb, EXIT_AFTER_S="-1", GEN_CYCLES="1000000")
    c = calls(sb)
    assert "scontrol update JobId=300 ArrayTaskThrottle=12" in c and "scontrol update JobId=100 ArrayTaskThrottle=6" in c


def test_the_queue_used_up_below_the_target_stops_the_generation(sb):
    (sb["nd"] / "sets_done").write_text("val\ntrain\n")
    for s in ("s996000", "s997000", "s996001"):
        (sb["nd"] / "state/claims" / f"{s}.a0").mkdir(parents=True)                                              # every queue line is claimed, each has its generation record, nothing waits
    (sb["stub"] / "queue.txt").write_text("100_0|c2_gen|RUNNING|5:00|None|gpu_rtx6000\n101|c2_fin|RUNNING|5:00|None|day\n")
    r = run(sb, EXIT_AFTER_S="4", GEN_CYCLES="1000000")
    assert r.returncode == 0, r.stdout + r.stderr
    assert (sb["nd"] / "STOP").exists() and "every queue line is finished and the target is not reached" in (sb["out"] / "ctl/ctl.log").read_text()


def test_a_scene_in_flight_or_a_retry_waiting_keeps_the_generation_going(sb):
    (sb["nd"] / "sets_done").write_text("val\ntrain\n")
    for s in ("s996000", "s997000", "s996001"):
        (sb["nd"] / "state/claims" / f"{s}.a0").mkdir(parents=True)
    (sb["nd"] / "state/retry").mkdir(parents=True)
    (sb["nd"] / "state/retry/s996001.todo").write_text("")                                                         # a rejected first attempt waits for its retry
    (sb["stub"] / "queue.txt").write_text("100_0|c2_gen|RUNNING|5:00|None|gpu_rtx6000\n101|c2_fin|RUNNING|5:00|None|day\n")
    r = run(sb, EXIT_AFTER_S="4", GEN_CYCLES="1000000")
    assert not (sb["nd"] / "STOP").exists()


def test_a_failing_state_refresh_still_writes_the_state_and_hands_over(sb):
    row = _row("s996000")
    del row["seed_arg"]                                                                                           # a malformed accepted row: `rows` crashes
    (sb["nd"] / "manifest.jsonl").write_text(json.dumps(row) + "\n")
    (sb["nd"] / "sets_done").write_text("val\ntrain\n")
    (sb["stub"] / "queue.txt").write_text("100_0|c2_gen|RUNNING|5:00|None|gpu_rtx6000\n101|c2_fin|RUNNING|5:00|None|day\n")
    r = run(sb, EXIT_AFTER_S="-1", GEN_CYCLES="1000000")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "the state refresh FAILED" in (sb["out"] / "ctl/state.txt").read_text()
    assert "handing over to the successor controller" in (sb["out"] / "ctl/ctl.log").read_text() and not (sb["out"] / "ctl/DONE").exists()


def test_a_leftover_tmp_scan_directory_is_not_a_scan(sb):
    (sb["out"] / "T2/scans/s996000.tmp").mkdir(parents=True)
    (sb["out"] / "T2/scans/s996000.tmp/gt.json").write_text("{}")
    (sb["stub"] / "queue.txt").write_text("100_0|c2_gen|RUNNING|5:00|None|gpu_rtx6000\n101|c2_fin|RUNNING|5:00|None|day\n")
    r = run(sb, DRY="1", GEN_CYCLES="1000000")
    assert r.returncode == 0, r.stdout + r.stderr
    assert (sb["out"] / "ctl_dry/scans_T2.txt").read_text() == "" and "s996000.tmp" not in (sb["out"] / "ctl_dry/backlog.txt").read_text()
