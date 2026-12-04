"""scripts/bouchet/ng2_trainstart.sh (docs/TRAIN_DEV.md section 2): the safe start of the train plate scenes, run against a throw-away copy of the nightgen2 state with stub squeue / sbatch and the REAL
ng2_ctl.sh (paths rewritten to the sandbox).  No cluster."""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "scripts/bouchet/ng2_trainstart.sh"
CTL = REPO / "scripts/bouchet/ng2_ctl.sh"

SQUEUE = r"""#!/bin/bash
# stub: squeue -h -u U -n name[,name] -t ... -o %i  -> job ids of those names from $STUB/jobs (lines "id name"); STUB_SQUEUE_FAIL=1 -> exit 1
[ "${STUB_SQUEUE_FAIL:-0}" = 1 ] && exit 1
names=""; while [ $# -gt 0 ]; do case "$1" in -n) names=$2; shift 2;; *) shift;; esac; done
[ -f $STUB/jobs ] || exit 0
awk -v n=",$names," '{ if (index(n, "," $2 ",")>0) print $1 }' $STUB/jobs
"""
SBATCH = r"""#!/bin/bash
# stub: records the command line, "submits" a job named by --job-name and prints a fake id
name=""; for a in "$@"; do case "$a" in --job-name=*) name=${a#--job-name=};; esac; done
id=$((5000000 + $(wc -l < $STUB/sbatch.log 2>/dev/null || echo 0) + 1))
echo "$*" >> $STUB/sbatch.log
echo "$id $name" >> $STUB/jobs
echo $id
"""


def _q(sid, st, split, n=3, recipe="v1"):
    return json.dumps({"n": 1, "sid": sid, "split": split, "set": st, "stratum": "mixed", "dish": "plate", "layout": "crowded", "seed": 995, "n_items": n, "recipe": recipe})


def _m(sid, st, status="accepted", dish="plate"):
    return json.dumps({"scene": sid, "status": status, "set": st, "dish": dish, "attempt": 0, "container": {"kind": dish}})


@pytest.fixture()
def sb(tmp_path):
    scratch, project, stub = tmp_path / "scratch", tmp_path / "project", tmp_path / "stub"
    nd = scratch / "nightgen2"
    for d in (nd / "plan", nd / "state/claims", nd / "state/retry", nd / "state/retry_parked", stub, project / "poolwide", scratch / "traincap/logs", nd / "code/scripts/bouchet"):
        d.mkdir(parents=True)
    (stub / "squeue").write_text(SQUEUE)
    (stub / "sbatch").write_text(SBATCH)
    for f in ("squeue", "sbatch"):
        (stub / f).chmod(0o755)
    (nd / "code/scripts/bouchet/ng2_worker.sbatch").write_text("#!/bin/bash\n")
    (nd / "code/scripts/bouchet/ng2_fin.sbatch").write_text("#!/bin/bash\n")
    qlines = [_q("s990200", "confirm", "test"), _q("s990201", "confirm", "test"), _q("s992200", "val", "val"), _q("s992201", "val", "val")]
    train = [_q(f"s9942{k:02d}", "train", "train") for k in range(6)]
    (nd / "plan/queue.jsonl").write_text("".join(x + "\n" for x in qlines + train))
    mf = [_m("s990200", "confirm"), _m("s990201", "confirm"), _m("s990202", "confirm"), _m("s990203", "confirm", dish="bowl"), _m("s992200", "val"), _m("s992201", "val")]
    (nd / "manifest.jsonl").write_text("".join(x + "\n" for x in mf))
    (nd / "config.env").write_text(f"CODE_DIR={nd}/code\nNARRAY=3\nCAP_RUN=2\nTARGET_CONFIRM=2\nTARGET_VAL=2\nTARGET_TRAIN=0\n")
    (nd / "sets_done").write_text("confirm\nval\ntrain\n")
    ctl = tmp_path / "ng2_ctl.sh"
    ctl.write_text(CTL.read_text().replace("P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36", f"P={project}; S={scratch}"))
    order = tmp_path / "order.txt"
    order.write_text("".join(f"s9942{k:02d}\n" for k in (3, 5, 0, 4, 1, 2)))
    env = dict(os.environ, STUB=str(stub), PATH=f"{stub}:{os.environ['PATH']}", TS_ND=str(nd), TS_CTL=str(ctl), TS_PSTATUS=str(project / "poolwide/STATUS.md"), TS_LOG=str(scratch / "traincap/logs/trainstart.log"), USER="tester", TS_SLEEP="0")
    return {"nd": nd, "stub": stub, "order": order, "env": env, "log": scratch / "traincap/logs/trainstart.log", "tmp": tmp_path}


def run(sb, *args, **kw):
    return subprocess.run(["bash", str(SCRIPT), *args], env=sb["env"], capture_output=True, text=True, timeout=300, **kw)


def train_order(nd):
    return [json.loads(x)["sid"] for x in (nd / "plan/queue.jsonl").read_text().splitlines() if '"set": "train"' in x]


def test_dry_run_changes_nothing(sb):
    before = {p.name: p.read_bytes() for p in (sb["nd"] / "plan/queue.jsonl", sb["nd"] / "config.env", sb["nd"] / "sets_done")}
    (sb["nd"] / "state/retry/s990037.todo").write_text("")
    r = run(sb, "--order", str(sb["order"]), "--target", "4", "--dry")
    assert r.returncode == 0, r.stdout + r.stderr
    assert {p.name: p.read_bytes() for p in (sb["nd"] / "plan/queue.jsonl", sb["nd"] / "config.env", sb["nd"] / "sets_done")} == before
    assert (sb["nd"] / "state/retry/s990037.todo").exists() and not list((sb["nd"] / "state/retry_parked").iterdir()) and not (sb["stub"] / "sbatch.log").exists()
    assert "DRY would run" in r.stdout and "permutation" in r.stdout


def test_real_start_reorders_parks_closes_and_starts_with_the_pilot_throttle(sb):
    nd = sb["nd"]
    (nd / "state/retry/s990037.todo").write_text("")                                   # a CONFIRM retry: must be parked
    (nd / "state/retry/s992201.todo").write_text("")                                   # a val retry: parked too (val stays closed)
    old_q = (nd / "plan/queue.jsonl").read_text().splitlines()
    r = run(sb, "--order", str(sb["order"]), "--target", "4", "--throttle-first", "1")
    assert r.returncode == 0, r.stdout + r.stderr
    new_q = (nd / "plan/queue.jsonl").read_text().splitlines()
    assert new_q[:4] == old_q[:4] and train_order(nd) == ["s994203", "s994205", "s994200", "s994204", "s994201", "s994202"] and sorted(new_q) == sorted(old_q)     # pure permutation, non-train lines first and untouched
    assert sorted(p.name for p in (nd / "state/retry_parked").iterdir()) == ["s990037.todo", "s992201.todo"] and not list((nd / "state/retry").iterdir())
    cfg = (nd / "config.env").read_text()
    assert "TARGET_CONFIRM=2" in cfg and "TARGET_VAL=2" in cfg and "TARGET_TRAIN=4" in cfg and "CAP_RUN=2" in cfg                  # CONFIRM / val kept, train set, CAP_RUN untouched
    assert (nd / "sets_done").read_text().split() == ["confirm", "val"]
    calls = (sb["stub"] / "sbatch.log").read_text().splitlines()
    assert len(calls) == 2 and "--job-name=ng2_gen --array=0-2%1" in calls[0] and "ng2_worker.sbatch" in calls[0] and "--job-name=ng2_fin" in calls[1]
    assert "DONE: train generation started" in r.stdout
    assert [x for x in (nd / "STATUS.md").read_text().splitlines() if "TRAIN run started" in x]
    assert (nd / "inputs/pre_traindev").is_dir() and len(list((nd / "inputs/pre_traindev").iterdir())) == 1


def test_high_sets_option_edits_config_and_is_verified(sb):
    cfg = sb["nd"] / "config.env"
    cfg.write_text(cfg.read_text() + 'HIGH_SETS="confirm val"\n')
    r = run(sb, "--order", str(sb["order"]), "--target", "4", "--high-sets", "none")
    assert r.returncode == 0, r.stdout + r.stderr
    t = cfg.read_text().splitlines()
    assert 'HIGH_SETS="none"' in t and 'HIGH_SETS="confirm val"' not in t and "TARGET_TRAIN=4" in t
    sb["env"]["TS_SLEEP"] = "0"
    cfg.write_text("".join(x + "\n" for x in t if not x.startswith("HIGH_SETS")))              # no HIGH_SETS line yet: appended
    (sb["stub"] / "jobs").unlink()
    r = run(sb, "--no-reorder", "--target", "4", "--high-sets", "train")
    assert r.returncode == 0 and 'HIGH_SETS="train"' in cfg.read_text().splitlines()


def test_start_without_throttle_uses_ng2_ctl_start(sb):
    r = run(sb, "--order", str(sb["order"]), "--target", "4")
    assert r.returncode == 0, r.stdout + r.stderr
    calls = (sb["stub"] / "sbatch.log").read_text().splitlines()
    assert "--array=0-2%2" in calls[0]                                                    # the config's CAP_RUN, through the real `ng2_ctl.sh start`


def test_refuses_when_the_chain_is_alive_or_squeue_fails_or_stop_exists(sb):
    (sb["stub"] / "jobs").write_text("777 ng2_fin\n")
    r = run(sb, "--order", str(sb["order"]), "--target", "4")
    assert r.returncode == 1 and "chain has not ended" in r.stdout and train_order(sb["nd"]) == [f"s9942{k:02d}" for k in range(6)]
    (sb["stub"] / "jobs").unlink()
    sb["env"]["STUB_SQUEUE_FAIL"] = "1"
    r = run(sb, "--order", str(sb["order"]), "--target", "4")
    assert r.returncode == 1 and "squeue failed" in r.stdout
    sb["env"]["STUB_SQUEUE_FAIL"] = "0"
    (sb["nd"] / "STOP").write_text("")
    r = run(sb, "--order", str(sb["order"]), "--target", "4")
    assert r.returncode == 1 and "STOP file" in r.stdout
    assert not (sb["stub"] / "sbatch.log").exists()


def test_refuses_to_reopen_val_or_confirm(sb):
    cfg = sb["nd"] / "config.env"
    cfg.write_text(cfg.read_text().replace("TARGET_VAL=2", "TARGET_VAL=5"))                # val would still generate
    r = run(sb, "--order", str(sb["order"]), "--target", "4")
    assert r.returncode == 1 and "val would not be closed" in r.stdout and not (sb["stub"] / "sbatch.log").exists()
    cfg.write_text(cfg.read_text().replace("TARGET_VAL=5", "TARGET_VAL=2").replace("TARGET_CONFIRM=2", "TARGET_CONFIRM=9"))     # accepted 3 < 9: clamped to 3 (closed, not re-opened)
    r = run(sb, "--order", str(sb["order"]), "--target", "4", "--dry")
    assert r.returncode == 0 and "clamped from 9 to 3" in r.stdout
    r = run(sb, "--order", str(sb["order"]), "--target", "4")
    assert r.returncode == 0 and "TARGET_CONFIRM=3" in cfg.read_text() and (sb["nd"] / "sets_done").read_text().split() == ["confirm", "val"]


def test_bad_order_files_and_claimed_train_scenes(sb):
    bad = sb["tmp"] / "bad.txt"
    bad.write_text("s994200\ns994200\n")
    assert run(sb, "--order", str(bad), "--target", "4").returncode == 1
    bad.write_text("".join(f"s9942{k:02d}\n" for k in range(5)) + "s999999\n")           # one id that is not a train line
    r = run(sb, "--order", str(bad), "--target", "4")
    assert r.returncode == 1 and "not a train line" in r.stdout and "MISSING" in r.stderr and not list(sb["nd"].glob("plan/queue.jsonl.td_new"))
    assert train_order(sb["nd"]) == [f"s9942{k:02d}" for k in range(6)]
    (sb["nd"] / "state/claims/s994203.a0").mkdir()                                       # a train scene was claimed: the queue is left alone, the rest goes on
    r = run(sb, "--order", str(sb["order"]), "--target", "4", "--no-reorder")
    assert r.returncode == 0 and train_order(sb["nd"]) == [f"s9942{k:02d}" for k in range(6)]
    assert run(sb, "--order", str(sb["order"]), "--target", "0").returncode == 2
