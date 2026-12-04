"""scripts/bouchet/traincap_ctl.sh (docs/TRAIN_DEV.md section 3): the unattended controller that FOLLOWS the generation chain, run against a throw-away copy of the cluster state with stub squeue / sbatch / scontrol /
scancel / sacct (the stubs "render" and "post-process" instantly by writing the files the real jobs would write) and the REAL eval.traincap snapshot / rows and the REAL traincap_chain.sh.  No cluster, no Blender."""
from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
CTL = REPO / "scripts/bouchet/traincap_ctl.sh"

STUB_PY = '#!/bin/bash\nexec python3 "$@"\n'
STUB_NOOP = "#!/bin/bash\nexit 0\n"
STUB_SQUEUE = r"""#!/bin/bash
# the controller's call: squeue -r -h -u U -o '%i|%j|%T|%M|%r'.  $STUB/queue.txt holds the lines; after GEN_CYCLES calls the ng2 lines (the generation chain has ended) and the pending render array disappear, after PRIO_CYCLES calls the line
# of the waiting priority job disappears.
n=$(( $(cat $STUB/squeue_calls 2>/dev/null || echo 0) + 1 )); echo $n > $STUB/squeue_calls
out=$(cat $STUB/queue.txt)
[ "$n" -gt "${GEN_CYCLES:-3}" ] && out=$(echo "$out" | grep -v -E '\|ng2_|tcap_render')
[ "$n" -gt "${PRIO_CYCLES:-1000000}" ] && out=$(echo "$out" | grep -v 'vfz_gpu')
[ -n "$out" ] && echo "$out"
exit 0
"""
STUB_SBATCH = r"""#!/bin/bash
# simulates the effect of the job instantly.  $STAGE (exported by traincap_chain.sh) tells which CPU stage it is.
echo "sbatch $* STAGE=${STAGE:-}" >> $STUB/calls.log
case "$*" in *--test-only*) exit 0;; esac
id=$((6000000 + $(wc -l < $STUB/calls.log)))
OUT=$TC_S/traincap
case "$*" in
  *traincap_render.sbatch*)
    for s in $(cat $OUT/ctl/unclaimed.txt 2>/dev/null); do mkdir -p $OUT/T2/scans/$s; echo '{}' > $OUT/T2/scans/$s/gt.json; done;;
  *traincap_cpu.sbatch*)
    case "${STAGE:-}" in
      variants) for s in $(ls $OUT/T2/scans 2>/dev/null); do for v in v3b_nom v3b_high; do for l in stock T2; do mkdir -p $OUT/var/$v/$l/$s; echo '{}' > $OUT/var/$v/$l/$s/gt.json; done; done; done;;
      qa) mkdir -p $OUT/qa; for s in $(ls $OUT/T2/scans 2>/dev/null); do echo '{}' > $OUT/qa/$s.json; done;;
      lists) mkdir -p $OUT/lists; n=$(wc -l < $OUT/ctl/acc.txt); t=$(ls $OUT/T2/scans 2>/dev/null | wc -l)
             printf '{\n "n_accepted_plate_confirm": %d,\n "n_both_pass": %d,\n "n_failed": 0,\n "n_pending": %d\n}\n' $n $t $((n - t)) > $OUT/lists/traincap_summary.json;;
      finalize) echo '{"ok": true}' > $OUT/lists/FINAL_OK;;
    esac;;
esac
echo $id
"""
STUB_SCONTROL = '#!/bin/bash\necho "scontrol $*" >> $STUB/calls.log\nexit 0\n'
STUB_SCANCEL = '#!/bin/bash\necho "scancel $*" >> $STUB/calls.log\nexit 0\n'
STUB_SACCT = '#!/bin/bash\ncat $STUB/sacct.txt 2>/dev/null\nexit 0\n'


def _row(sid, recipe="v1", seed=995):
    return {"scene": sid, "attempt": 0, "status": "accepted", "set": "train", "dish": "plate", "container": {"kind": "plate"}, "layout": "crowded", "seed_arg": seed, "gap_mm": "0.1 0.4",
            "recipe_requested": recipe, "recipe": recipe, "items": [{"id": 1, "family": "A", "family_fresh": False}]}


@pytest.fixture()
def sb(tmp_path):
    scratch, project, stub = tmp_path / "scratch", tmp_path / "project", tmp_path / "stub"
    nd, code = scratch / "nightgen2", tmp_path / "code"
    for d in (nd / "state/gen", nd / "plan", stub, project, code, scratch / "traincap/logs"):
        d.mkdir(parents=True)
    (code / "pipeline").symlink_to(REPO / "pipeline")
    (code / "scripts").symlink_to(REPO / "scripts")
    (code / "COMMIT").write_text("deadbeef\n")
    for name, body in (("python", STUB_PY), ("activate", "true\n"), ("sleep", STUB_NOOP), ("squeue", STUB_SQUEUE), ("sbatch", STUB_SBATCH), ("scontrol", STUB_SCONTROL), ("scancel", STUB_SCANCEL), ("sacct", STUB_SACCT)):
        (stub / name).write_text(body)
        (stub / name).chmod(0o755)
    rows = [_row("s994200"), _row("s995200", "v2", 996), _row("s994201")]
    (nd / "manifest.jsonl").write_text(json.dumps({"scene": "s990001", "set": "confirm", "status": "accepted"}) + "\n" + "".join(json.dumps(r) + "\n" for r in rows))
    (stub / "queue.txt").write_text("100_0|ng2_gen|RUNNING|5:00|None\n101|ng2_fin|RUNNING|5:00|None\n")
    for sid in ("s994200", "s995200", "s994201"):
        (nd / "state/gen" / f"{sid}.a0.json").write_text(json.dumps({"sid": sid, "secs": 600, "set": "train"}))
    env = dict(os.environ, STUB=str(stub), PATH=f"{stub}:{os.environ['PATH']}", TC_S=str(scratch), TC_P=str(project), CODE=str(code), INTERVAL="0", POST_GAP_S="0", WAVE_GAP_S="0", SACCT_GAP_S="0",
               GEN_CYCLES="4", USER="tester", PYTHONPATH="")
    return {"scratch": scratch, "out": scratch / "traincap", "nd": nd, "stub": stub, "env": env, "tmp": tmp_path}


def run(sb, timeout=300, **extra):
    return subprocess.run(["bash", str(CTL)], env=dict(sb["env"], **extra), capture_output=True, text=True, timeout=timeout)


def calls(sb):
    f = sb["stub"] / "calls.log"
    return f.read_text().splitlines() if f.exists() else []


def test_follows_the_generation_renders_post_processes_and_completes(sb):
    r = run(sb)
    assert r.returncode == 0, r.stdout + r.stderr
    out = sb["out"]
    assert (out / "ctl/DONE").exists(), r.stdout + r.stderr
    done = (out / "ctl/DONE").read_text()
    assert done.startswith("COMPLETE") and "accepted=3 t2=3 dead=0 backlog=0" in done and "both_pass=3" in done and "pending=0" in done
    c = calls(sb)
    waves = [x for x in c if "traincap_render.sbatch" in x]
    assert waves and all("--nice=200" in w and "--array=0-" in w for w in waves)
    posts = [x for x in c if "traincap_cpu.sbatch" in x]
    assert any("STAGE=finalize" in x for x in posts) and any("STAGE=e2cause" in x for x in posts) and any("STAGE=e2report" in x for x in posts)       # the final chain ran
    assert sorted(p.name for p in (out / "T2/scans").iterdir()) == ["s994200", "s994201", "s995200"]
    assert (out / "lists/FINAL_OK").exists() and (out / "manifest_train.jsonl").exists()
    assert "s990001" not in (out / "manifest_train.jsonl").read_text()                                            # no CONFIRM row in the snapshot
    log = (out / "ctl/ctl.log").read_text()
    assert "self-test: sbatch works" in log and "final #1" in log and "DONE:" in log
    assert not [x for x in c if x.startswith("scancel") or x.startswith("scontrol")]                              # nothing was cancelled or re-throttled
    assert not (sb["nd"] / "STOP").exists() and "REFUSED" not in r.stdout and not (out / "FAILED").exists()           # COMPLETE: no failure marker
    assert "gpu_h=0.50" in done                                                                                   # 3 scenes x 600 s of generation (sacct empty -> per-scene seconds), no render seconds


def test_does_not_finish_while_the_generation_chain_is_alive(sb):
    sb["env"]["GEN_CYCLES"] = "1000000"
    p = subprocess.Popen(["bash", str(CTL)], env=sb["env"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    t0 = time.time()
    while time.time() - t0 < 60 and not (sb["out"] / "lists/traincap_summary.json").exists():
        time.sleep(0.3)
    time.sleep(4)                                                                                                 # several more cycles with everything rendered and the generation still alive
    p.terminate()
    p.wait(timeout=30)
    assert (sb["out"] / "lists/traincap_summary.json").exists()                                                   # the first T2 scene was post-processed early (intermediate chain) ...
    assert not (sb["out"] / "ctl/DONE").exists() and not (sb["out"] / "lists/FINAL_OK").exists()                  # ... and the controller keeps following
    assert not [x for x in calls(sb) if "STAGE=finalize" in x or "STAGE=e2cause" in x]


def test_priority_job_lowers_both_throttles_asks_to_yield_and_restores(sb):
    (sb["stub"] / "queue.txt").write_text("100_0|ng2_gen|RUNNING|5:00|None\n100_1|ng2_gen|PENDING|0:00|JobArrayTaskLimit\n101|ng2_fin|RUNNING|5:00|None\n"
                                          "200|vfz_gpu_bT0|PENDING|0:00|Resources\n201|vrep_render|PENDING|0:00|JobArrayTaskLimit\n202|frz_gpu_b|PENDING|0:00|Dependency\n"
                                          "203|vfz_mid|PENDING|0:00|Resources\n300_5|tcap_render|PENDING|0:00|Resources\n")
    r = run(sb, GEN_CYCLES="8", PRIO_CYCLES="4", PRIO_LOWER_S="0", PRIO_YIELD_S="0", PRIO_CLEAR_S="0")
    assert r.returncode == 0, r.stdout + r.stderr
    log = (sb["out"] / "ctl/ctl.log").read_text()
    c = calls(sb)
    # only vfz_gpu_bT0 counts as a waiting priority job: vrep_render waits on its own array limit, frz_gpu_b on a dependency, vfz_mid is a CPU job
    assert "throttles lowered (render 3, generation 3)" in log and "asked to yield" in log and "yield removed, throttles back (render 12, generation 6)" in log
    assert "scontrol update JobId=300 ArrayTaskThrottle=3" in c and "scontrol update JobId=100 ArrayTaskThrottle=3" in c
    assert "scontrol update JobId=300 ArrayTaskThrottle=12" in c and "scontrol update JobId=100 ArrayTaskThrottle=6" in c
    assert not (sb["out"] / "state/YIELD").exists()                                                               # removed again
    first_yield = log.index("asked to yield")
    assert "render wave" not in log[first_yield:log.index("yield removed")]                                       # no wave while yielding
    assert (sb["out"] / "ctl/DONE").read_text().startswith("COMPLETE")


def test_dry_run_changes_nothing(sb):
    r = run(sb, DRY="1")
    assert r.returncode == 0, r.stdout + r.stderr
    assert not (sb["out"] / "T2").exists() and not (sb["out"] / "ctl/DONE").exists()
    log = (sb["out"] / "ctl_dry/ctl.log").read_text()
    assert "DRY would submit a render array" in log and "DRY: one cycle done" in log
    assert not [x for x in calls(sb) if "traincap_render.sbatch" in x]                                            # only the self-test (--test-only) went to sbatch


def test_budget_stops_generation_then_cancels_renders(sb):
    (sb["stub"] / "sacct.txt").write_text("ng2_gen|85:00:00\ntcap_render|10:00:00\n")                           # 95 GPU-h of my jobs
    r = run(sb, GEN_CYCLES="3")
    assert r.returncode == 0, r.stdout + r.stderr
    log = (sb["out"] / "ctl/ctl.log").read_text()
    assert "generation stopped (STOP file" in log and "GPU budget reached" in log
    assert (sb["nd"] / "STOP").exists() and (sb["out"] / "state/STOP").exists()
    assert any(x.startswith("scancel") and "tcap_render" in x for x in calls(sb))
    assert not [x for x in calls(sb) if "traincap_render.sbatch" in x]                                            # no render wave after the budget
    done = (sb["out"] / "ctl/DONE").read_text()
    assert "gpu_h=95.00" in done and done.split()[0] in ("COMPLETE", "FINAL_CHECKS_FAILED", "INCOMPLETE_AFTER_4_FINAL_CHAINS")
    assert (sb["out"] / "FAILED").exists() == (done.split()[0] != "COMPLETE")


def test_a_dead_scene_counts_as_resolved_and_the_infra_retry_is_recorded(sb):
    d = sb["out"] / "state/dead"
    d.mkdir(parents=True)
    (d / "T2_s994201.json").write_text(json.dumps({"sid": "s994201", "arm": "T2", "rc": 137, "reason": "killed", "fails": 2}, indent=1))
    r = run(sb, GEN_CYCLES="3")
    assert r.returncode == 0, r.stdout + r.stderr
    log = (sb["out"] / "ctl/ctl.log").read_text()
    assert "is infrastructure: retry ONCE" in log and (sb["out"] / "ctl/retried/T2_s994201").exists()
    assert (sb["out"] / "ctl/DONE").read_text().startswith("COMPLETE")                                            # the retried scene was rendered by the next wave


def test_refuses_an_output_root_outside_the_train_tree(sb):
    r = run(sb, OUT=str(sb["scratch"] / "valcap"))
    assert r.returncode == 2 and "REFUSED" in r.stdout
