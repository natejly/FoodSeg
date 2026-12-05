"""scripts/bouchet/c2_cpu.sbatch and c2_chain.sh (docs/CONFIRM2_CAPTURE.md): which captures each CPU stage works on and the exact commands it issues, with a stub `python` that records its arguments (the python modules themselves are tested in
test_seal2cap.py).  No cluster."""
from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
CPU = REPO / "scripts/bouchet/c2_cpu.sbatch"
CHAIN = REPO / "scripts/bouchet/c2_chain.sh"
REAL_S = "/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36"

STUB_PY = '#!/bin/bash\necho "python $*" >> $STUB/py.log\nexit 0\n'
STUB_NOOP = "#!/bin/bash\nexit 0\n"
STUB_SBATCH = '#!/bin/bash\necho "sbatch $* STAGE=${STAGE:-}" >> $STUB/sb.log\necho $((7000000 + $(wc -l < $STUB/sb.log)))\n'


@pytest.fixture()
def cp(tmp_path):
    scratch, stub, code = tmp_path / "scratch", tmp_path / "stub", tmp_path / "code"
    out = scratch / "seal2"
    for d in (out / "ng/gen", out / "plan", out / "logs", stub, code / "scripts/bouchet", code / "pipeline"):
        d.mkdir(parents=True)
    (code / "COMMIT").write_text("deadbeef\n")
    for name, body in (("python", STUB_PY), ("activate", "true\n"), ("sbatch", STUB_SBATCH)):
        (stub / name).write_text(body)
        (stub / name).chmod(0o755)
    env = dict(os.environ, STUB=str(stub), PATH=f"{stub}:{os.environ['PATH']}", CODE=str(code), OUT=str(out), ND=str(out / "ng"), PLAN=str(out / "plan"), USER="tester")
    cpu = scratch / "cpu.sh"
    cpu.write_text(CPU.read_text().replace(REAL_S, str(scratch)))
    chain = code / "scripts/bouchet/c2_chain.sh"
    chain.write_text(CHAIN.read_text().replace("/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36", str(scratch)))
    (code / "scripts/bouchet/c2_cpu.sbatch").write_text("#!/bin/bash\nexit 0\n")
    return {"out": out, "stub": stub, "env": env, "cpu": cpu, "chain": chain, "scratch": scratch, "code": code}


def scan(out, arm, sid, t=None):
    d = out / arm / "scans" / sid
    d.mkdir(parents=True, exist_ok=True)
    (d / "gt.json").write_text("{}")
    if t:
        os.utime(d / "gt.json", (t, t))


def qa_rec(out, arm, sid, t):
    f = out / ("qa" if arm == "T2" else f"qa_rep/{arm}") / f"{sid}.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("{}")
    os.utime(f, (t, t))


def dead(out, arm, sid, t=None):
    f = out / "state/dead" / f"{arm}_{sid}.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("{}")
    if t:
        os.utime(f, (t, t))


def stage(cp, name, **extra):
    r = subprocess.run(["bash", str(cp["cpu"])], env=dict(cp["env"], STAGE=name, **extra), capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr
    f = cp["stub"] / "py.log"
    return r, (f.read_text().splitlines() if f.exists() else [])


def test_qa_is_incremental_and_a_repeat_waits_for_capture_1(cp):
    out, now = cp["out"], time.time()
    old, mid, new = now - 300, now - 200, now - 100
    for s in ("s996000", "s996001", "s996002"):
        scan(out, "T2", s, mid)
    qa_rec(out, "T2", "s996000", new)                       # fresh record: not needed
    qa_rec(out, "T2", "s996002", old)                       # older than its scan: stale, needed
    dead(out, "T2", "s996004", mid)                         # capture 1 died: its QA record (the failure with the reason) is needed
    scan(out, "rep2", "s996000", mid)
    qa_rec(out, "rep2", "s996000", new)                     # fresh: not needed
    scan(out, "rep2", "s996001", mid)                       # needs QA
    scan(out, "rep2", "s996003", mid)                       # capture 1 of s996003 is neither done nor dead: must WAIT
    scan(out, "rep2", "s996004", mid)                       # capture 1 dead -> resolved: needed (the repeat gets the no_reference record)
    scan(out, "rep3", "s996000", mid)                       # no record: needed
    dead(out, "rep3", "s996002", mid)                       # a dead repeat with capture 1 present: needed
    r, py = stage(cp, "qa")
    gate = [x for x in py if "synth.qa_gate" in x]
    qa = {x.split("--arms ")[1].split()[0]: x for x in py if "eval.seal2cap qa" in x}
    sids = lambda x: sorted(t for t in x.split() if t.startswith("s99"))                                      # noqa: E731
    assert sids(qa["T2"]) == ["s996001", "s996002", "s996004"]
    assert sids(qa["rep2"]) == ["s996001", "s996004"] and "s996003" not in qa["rep2"]
    assert sids(qa["rep3"]) == ["s996000", "s996002"]
    assert all("--identity-tol-rel 1e-12 --identity-tol-abs 1e-12" in x and "--gate-dir " + str(cp["out"] / "qa_gate") in x for x in qa.values())
    g = {("T2" if "--out " + str(out / "qa_gate") + " " in x else "rep2" if "qa_gate/rep2" in x else "rep3"): x for x in gate}
    assert all("--assets" in x and "--sheet" not in x for x in gate)                                           # sealed: the gate never writes a picture
    assert sorted(Path(t).name for t in g["T2"].split() if "/scans/s99" in t) == ["s996001", "s996002"]       # the dead capture has no scan to gate
    assert sorted(Path(t).name for t in g["rep2"].split() if "/scans/s99" in t) == ["s996001", "s996004"]
    # nothing to do -> no QA call at all
    (cp["stub"] / "py.log").unlink()
    for a, ss in (("T2", ("s996001", "s996002", "s996004")), ("rep2", ("s996001", "s996004")), ("rep3", ("s996000", "s996002"))):
        for s in ss:
            qa_rec(out, a, s, now + 5)
    r, py2 = stage(cp, "qa")
    assert not [x for x in py2 if "eval.seal2cap qa" in x or "synth.qa_gate" in x] and "captures needing QA: T2 0, rep2 0, rep3 0" in r.stdout


def test_variants_stage_shards_scenes_and_labels(cp):
    out = cp["out"]
    for s in ("s996000", "s996001", "s996002"):
        scan(out, "T2", s)
    scan(out, "rep2", "s996000")
    scan(out, "rep3", "s997000")
    scan(out, "T2", "s996000.tmp")                         # a render killed after writing gt.json, before the rename: not a scan
    r, py = stage(cp, "variants", SHARDS="2", SLURM_ARRAY_TASK_ID="0")
    labels = {x.split("--label ")[1].split()[0] for x in py}
    assert labels == {"stock", "T2", "rep2", "rep3"}
    assert [x for x in py if "--link-stock" in x] and all("--variants v3b_nom,v3b_high" in x and "--nd " + str(out / "ng") in x for x in py)
    text = (out / "lists/var_scenes_0.txt").read_text().split()
    text1 = None
    stage_py = cp["stub"] / "py.log"
    stage_py.unlink()
    r, py1 = stage(cp, "variants", SHARDS="2", SLURM_ARRAY_TASK_ID="1")
    text1 = (out / "lists/var_scenes_1.txt").read_text().split()
    assert sorted(text + text1) == ["s996000", "s996001", "s996002", "s997000"] and not set(text) & set(text1)          # (the .tmp leftover is in neither)          # the shards partition the scenes
    assert (out / "lists/var_rep3_0.txt").read_text().split() + (out / "lists/var_rep3_1.txt").read_text().split() == ["s997000"]


def test_lists_and_the_final_stages_issue_the_right_commands(cp):
    out = cp["out"]
    r, py = stage(cp, "lists")
    x = [l for l in py if "eval.seal2cap lists" in l][0]
    assert f"--var {out / 'var'}" in x and "--ng2-list" in x and "confirm_plate_accepted.txt" in x and f"--queue {out / 'plan/queue.jsonl'}" in x and "--families" in x and "--identity-tol-rel 1e-12" in x
    r, py = stage(cp, "e2only")
    assert any("eval.seal2cap e2only" in l and "--gate-dir" in l for l in py)
    r, py = stage(cp, "readiness")
    assert any("eval.seal2cap readiness" in l and "--ids" in l and "confirm2_plates_all4.txt" in l for l in py)
    r, py = stage(cp, "joincheck")
    jc = [l for l in py if "confirmcap_meta_join_check" in l]
    assert len(jc) == 3 and all("confirm2_plates_all4.txt" in l and "--stock-root" in l for l in jc) and [Path(l.split("--t2-root ")[1].split()[0]).parent.name for l in jc] == ["T2", "rep2", "rep3"]
    r, py = stage(cp, "finalize")
    assert any("tools.seal2_finalize" in l and "--live" in l and "--queue" in l and "--nd" in l for l in py)
    r = subprocess.run(["bash", str(cp["cpu"])], env=dict(cp["env"], STAGE="nope"), capture_output=True, text=True)
    assert r.returncode == 2 and "unknown STAGE" in r.stdout
    r = subprocess.run(["bash", str(cp["cpu"])], env=dict(cp["env"], STAGE="lists", OUT=str(cp["scratch"] / "traincap")), capture_output=True, text=True)
    assert r.returncode == 2 and "REFUSED" in r.stdout


def test_chain_script_orders_the_stages_and_final_adds_the_checks(cp):
    env = dict(cp["env"], NORENDER="1", NSHARD="4")
    r = subprocess.run(["bash", str(cp["chain"])], env=env, capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stdout + r.stderr
    calls = (cp["stub"] / "sb.log").read_text().splitlines()
    assert [c.split("STAGE=")[1] for c in calls] == ["variants", "qa", "lists"] and "--array=0-3" in calls[0] and "--dependency=afterany:7000001" in calls[1] and "--dependency=afterany:7000002" in calls[2]
    assert r.stdout.splitlines()[-1].startswith("lists ")
    (cp["stub"] / "sb.log").unlink()
    r = subprocess.run(["bash", str(cp["chain"])], env=dict(env, FINAL="1"), capture_output=True, text=True, timeout=60)
    calls = (cp["stub"] / "sb.log").read_text().splitlines()
    assert [c.split("STAGE=")[1] for c in calls] == ["variants", "qa", "lists", "e2only", "readiness", "joincheck", "finalize"]
    assert [c.split("--job-name=")[1].split()[0] for c in calls[3:]] == ["c2_e2o", "c2_rdy", "c2_join", "c2_final"] and r.stdout.splitlines()[-1].startswith("finalize ")
    (cp["stub"] / "sb.log").unlink()
    r = subprocess.run(["bash", str(cp["chain"])], env=dict(cp["env"], FINAL="0"), capture_output=True, text=True, timeout=60)         # with the render array first
    assert (cp["stub"] / "sb.log").read_text().splitlines()[0].startswith("sbatch --parsable --export=ALL --nice=200 --array=0-11%12") and "c2_render.sbatch" in (cp["stub"] / "sb.log").read_text().splitlines()[0]
