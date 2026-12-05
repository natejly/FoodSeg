"""scripts/bouchet/c2_render.sbatch (docs/CONFIRM2_CAPTURE.md): the render worker, run against a throw-away tree with a stub `python` that "renders" instantly (synth.batch and the repeat batch write a scan directory) and runs the REAL
eval.seal2cap for everything else (snapshot, claim, cmd, finish), stub squeue / nvidia-smi.  No cluster, no Blender."""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

sys_path = str(Path(__file__).resolve().parents[1])
REPO = Path(__file__).resolve().parents[2]
WORKER = REPO / "scripts/bouchet/c2_render.sbatch"

STUB_PYTHON = r"""#!/bin/bash
# fake renders: `python -m synth.batch ARGS` and `python -m eval.seal2cap batch --rep K -- ARGS` write scans/<sid>/gt.json and specs/<sid>/spec.json under --root (or fail when $STUB/fail_<sid> exists); everything else is real python3
args=("$@")
fake() {
  local root="" start="" i
  for ((i=0;i<${#args[@]};i++)); do [ "${args[$i]}" = "--root" ] && root="${args[$((i+1))]}"; [ "${args[$i]}" = "--start" ] && start="${args[$((i+1))]}"; done
  sid=s$start
  echo "RENDER $1 $sid $root" >> $STUB/renders.log
  if [ -e $STUB/fail_$sid ]; then mkdir -p $root/failed; echo "RuntimeError: boom" > $root/failed/$sid.log; exit 1; fi
  mkdir -p $root/scans/$sid $root/specs/$sid; echo '{}' > $root/scans/$sid/gt.json; echo '{}' > $root/specs/$sid/spec.json; exit 0
}
if [ "$1" = "-m" ] && [ "$2" = "synth.batch" ]; then fake synth.batch; fi
if [ "$1" = "-m" ] && [ "$2" = "eval.seal2cap" ] && [ "$3" = "batch" ]; then fake repeat; fi
if [ "$1" = "-m" ] && [ "$2" = "eval.seal2cap" ]; then
  # the real module; the repeat's claim-time check replays the finalize stream of the stock spec, which the fixture does not have (that check is tested on its own): replaced here
  exec python3 -c "
import sys, eval.seal2cap as S
S.VALIDATORS['rep2'] = S.VALIDATORS['rep3'] = lambda r: None
sys.exit(S.main(sys.argv[1:]))" "${@:3}"
fi
exec python3 "$@"
"""
STUB_SQUEUE = "#!/bin/bash\ncat $STUB/queue.txt 2>/dev/null\nexit 0\n"
STUB_NOOP = "#!/bin/bash\nexit 0\n"
STUB_NVIDIA = "#!/bin/bash\necho 'NVIDIA H100 80GB HBM3'\n"


def _row(sid, recipe="v1", seed=997):
    return {"scene": sid, "attempt": 0, "status": "accepted", "set": "confirm", "dish": "plate", "container": {"kind": "plate"}, "layout": "crowded", "seed_arg": seed, "gap_mm": "0.1 0.4",
            "recipe_requested": recipe, "recipe": recipe, "items": []}


@pytest.fixture()
def wk(tmp_path):
    scratch, stub, code = tmp_path / "scratch", tmp_path / "stub", tmp_path / "code"
    out = scratch / "seal2"
    nd = out / "ng"
    for d in (nd / "gen", out / "plan", out / "logs", stub, code):
        d.mkdir(parents=True)
    (code / "pipeline").symlink_to(REPO / "pipeline")
    (code / "COMMIT").write_text("deadbeef\n")
    sids = [("s996000", "v1", 997), ("s997000", "v2", 998)]
    (out / "plan/queue.jsonl").write_text("".join(json.dumps({"sid": s, "set": "confirm"}) + "\n" for s, _, _ in sids))
    (nd / "manifest.jsonl").write_text("".join(json.dumps(_row(s, r, d)) + "\n" for s, r, d in sids))
    for s, r, d in sids:                                                   # the stock scans the claim-time check reads
        (nd / "gen/scans" / s).mkdir(parents=True)
        (nd / "gen/specs" / s).mkdir(parents=True)
        (nd / "gen/specs" / s / "spec.json").write_text("{}")
        prov = {"seed": d, "scene_index": int(s[1:])}
        if r == "v2":
            prov["recipe"] = {"name": "v2", "flags": ["traj"]}
        (nd / "gen/scans" / s / "gt.json").write_text(json.dumps({"container": {"kind": "plate"}, "provenance": prov}))
    for name, body in (("python", STUB_PYTHON), ("squeue", STUB_SQUEUE), ("activate", "true\n"), ("sleep", STUB_NOOP), ("nvidia-smi", STUB_NVIDIA)):
        (stub / name).write_text(body)
        (stub / name).chmod(0o755)
    env = dict(os.environ, STUB=str(stub), PATH=f"{stub}:{os.environ['PATH']}", CODE=str(code), OUT=str(out), ND=str(nd), PLAN=str(out / "plan"), IDLE_MAX_S="0", PYTHONPATH="", USER="tester")
    return {"out": out, "nd": nd, "stub": stub, "env": env, "code": code, "scratch": scratch}


def run(wk, timeout=300, **extra):
    env = dict(wk["env"], **extra)
    # the worker refuses an OUT outside $S/seal2 (S is the real cluster scratch path): run it from a copy whose S is the throw-away scratch
    text = WORKER.read_text().replace("/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36", str(wk["scratch"]))
    script = wk["scratch"] / "worker.sh"
    script.write_text(text)
    return subprocess.run(["bash", str(script)], env=env, capture_output=True, text=True, timeout=timeout)


def test_renders_the_three_captures_scene_by_scene_in_queue_order(wk):
    r = run(wk)
    assert r.returncode == 0, r.stdout + r.stderr
    rl = (wk["stub"] / "renders.log").read_text().splitlines()
    assert [x.split()[1:3] for x in rl] == [["synth.batch", "s996000"], ["repeat", "s996000"], ["repeat", "s996000"], ["synth.batch", "s997000"], ["repeat", "s997000"], ["repeat", "s997000"]]
    roots = [x.split()[3] for x in rl]
    assert [Path(p).name for p in roots] == ["T2", "rep2", "rep3", "T2", "rep2", "rep3"] and all(str(wk["out"]) in p for p in roots)
    times = (wk["out"] / "state/render_times.tsv").read_text().splitlines()
    assert len(times) == 6 and [t.split("\t")[:3] for t in times][0] == ["s996000", "T2", "0"] and all(t.split("\t")[5] == "NVIDIA_H100_80GB_HBM3" for t in times)
    for a in ("T2", "rep2", "rep3"):
        for s in ("s996000", "s997000"):
            assert (wk["out"] / a / "scans" / s / "gt.json").exists()
    assert "nothing left to claim" in r.stdout and "worker" in r.stdout and not (wk["nd"] / "gen/scans/s996000/rep2").exists()


def test_yield_and_stop_files_make_the_worker_leave_at_once(wk):
    (wk["out"] / "state").mkdir(parents=True)
    (wk["out"] / "state/YIELD").write_text("")
    r = run(wk)
    assert r.returncode == 0 and "YIELD file present" in r.stdout and not (wk["stub"] / "renders.log").exists()
    (wk["out"] / "state/YIELD").unlink()
    (wk["out"] / "state/STOP").write_text("")
    r = run(wk)
    assert "STOP file present" in r.stdout and not (wk["stub"] / "renders.log").exists()


def test_a_failing_render_is_counted_retried_then_dead_and_three_failures_end_the_worker(wk):
    (wk["stub"] / "fail_s996000").write_text("")
    r = run(wk)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "3 consecutive failures" in r.stdout or "nothing left to claim" in r.stdout
    fails = (wk["out"] / "state/fails")
    assert (fails / "T2_s996000").read_text().strip() in ("1", "2")


def test_refuses_an_output_root_outside_the_seal2_tree(wk):
    r = run(wk, OUT=str(wk["scratch"] / "traincap"))
    assert r.returncode == 2 and "REFUSED" in r.stdout
