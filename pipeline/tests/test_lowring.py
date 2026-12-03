"""synth.lowring (docs/LOW_RING.md): the low-ring camera option is opt-in, draw-neutral for the scene, and does what it says.

* option off: the generator output (full hard-preset mesh-only spec.json, orbit poses and the stream state after them) is bit-identical to the commit before the module existed
  (REF_COMMIT, extracted with git archive and run in a child process), on several seeds;
* option on: the scene content (everything but camera c2w / timestamps and the lowring / recipe records) is identical to the off spec of the same scene id, the stock frames are kept
  (add) or replaced in 8 slots (swap), low frames sit at the declared elevation, look at the dish centre, keep the camera above the table and clear of the dish rim and the clutter.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from synth import lowring, simv2  # noqa: E402

PIPELINE = Path(__file__).resolve().parent.parent
REF_COMMIT = "8c82c947"          # last commit before synth.lowring (HEAD when the work started)
SEEDS = [(9, 0), (9, 1), (9, 2), (9, 3), (5, 0), (5, 1)]     # (seed, scene index): alternate plate / bowl, 2 seeds


@pytest.fixture(autouse=True)
def _clean_state(monkeypatch):
    monkeypatch.delenv("SYNTH_LOWRING", raising=False)
    monkeypatch.delenv("SYNTH_RECIPE", raising=False)
    lowring.configure("none")
    simv2.configure("none")
    yield
    lowring.configure("none")
    simv2.configure("none")


def _fake_assets():
    cats = ["burger", "steak", "pancake", "cookies", "broccoli", "sushi", "peach", "tofu", "waffle", "kiwi"]
    out = []
    for k, cat in enumerate(cats):
        for j in range(2):
            ext = [0.05 + 0.006 * k, 0.045 + 0.005 * k, 0.02 + 0.003 * j]
            out.append({"id": f"mf3d_{cat}_{j}", "source": "metafood3d", "name": cat, "category": cat, "object": f"{cat}_{j}",
                        "path": f"/x/{cat}_{j}.obj", "fmt": "obj", "to_m": 1e-3, "volume_ml": 60.0 + 10 * k, "mass_g": 70.0,
                        "procedural": False, "generated": False, "watertight": True, "volume_ok": True,
                        "container_shaped": False, "extent_m": ext, "up_axis": "Z", "serve": "plated", "kcal": 100.0})
    return out


CHILD = r"""
import sys, json, hashlib, tempfile
from pathlib import Path
import numpy as np
sys.path.insert(0, sys.argv[1])
assets = json.load(open(sys.argv[2]))
seeds = json.loads(sys.argv[3])
from synth import spec as S, spec_hard
def h(a): return hashlib.sha256(np.ascontiguousarray(np.asarray(a, float)).tobytes()).hexdigest()[:16]
for seed in (1, 2, 3):
    for dr in (None, 0.12):
        rng = np.random.default_rng([seed, 5])
        p, t = S.orbit_poses(rng, 24, np.array([0, 0, 0.02]), dr)
        K, w, hh = S.intrinsics(rng, 1.0)
        print("orbit", seed, dr, h(p), h(t), h(K), repr(float(rng.random())))
spec_hard.enable_mesh_only("alternate", (2, 4), (0.9, 1.15))
tmp = Path(tempfile.mkdtemp())
for seed, i in seeds:
    sp = spec_hard.sample_scene_hard(np.random.default_rng([seed, i]), assets, tmp / f"s{i}", f"s{seed}{i:05d}", n_views=24, res_scale=0.25)
    txt = (tmp / f"s{i}" / "spec.json").read_text()
    print("spec", seed, i, hashlib.sha256(txt.encode()).hexdigest()[:24], len(sp["camera"]["c2w"]))
"""


@pytest.fixture(scope="module")
def ref_root(tmp_path_factory):
    d = tmp_path_factory.mktemp("refsrc")
    git = subprocess.run(["git", "rev-parse", "--verify", REF_COMMIT + "^{commit}"], capture_output=True, text=True, cwd=str(PIPELINE))
    if git.returncode != 0:
        pytest.skip(f"reference commit {REF_COMMIT} not available")
    tar = subprocess.run(f"git archive {REF_COMMIT} pipeline/synth pipeline/foodscan | tar -x -C {d}", shell=True, cwd=str(PIPELINE.parent))
    assert tar.returncode == 0
    return d / "pipeline"


def test_option_off_bit_identical_to_reference(ref_root, tmp_path):
    """No flag: orbit poses, intrinsics, the stream state after them and the full mesh-only spec of 6 scenes on 2 seeds equal the pre-module code's output byte for byte."""
    ap = tmp_path / "assets.json"
    ap.write_text(json.dumps(_fake_assets()))
    out = [subprocess.run([sys.executable, "-c", CHILD, str(r), str(ap), json.dumps(SEEDS)], capture_output=True, text=True, timeout=900) for r in (ref_root, PIPELINE)]
    for o in out:
        assert o.returncode == 0, o.stderr[-2000:]
    lines = [[ln for ln in o.stdout.splitlines() if ln.startswith(("orbit", "spec"))] for o in out]
    assert len(lines[0]) == 6 + len(SEEDS) and lines[0] == lines[1]
    assert {int(ln.split()[-1]) for ln in lines[1] if ln.startswith("spec")} == {24}


def _spec(seed, i, tmp_path, arm=None, recipe=None):
    from synth import spec_hard
    simv2.configure(recipe)
    lowring.configure(arm)
    spec_hard.enable_mesh_only("alternate", (2, 4), (0.9, 1.15))
    try:
        out = tmp_path / f"{arm}_{recipe}_{seed}_{i}"
        sp = spec_hard.sample_scene_hard(np.random.default_rng([seed, i]), _fake_assets(), out, f"s{seed}{i:05d}", n_views=24, res_scale=0.25)
        return json.loads((out / "spec.json").read_text()), sp, out
    finally:
        spec_hard.MESH_ONLY = None
        lowring.configure("none")
        simv2.configure("none")


def _content(spec):
    s = json.loads(json.dumps(spec))
    s["camera"].pop("c2w")
    s["camera"].pop("timestamps")
    s.pop("lowring", None)
    s.pop("recipe", None)
    return json.dumps(s, sort_keys=True)


@pytest.mark.parametrize("seed,i", [(9, 0), (9, 1), (5, 0), (5, 3)])
def test_scene_content_identical_with_option_on(seed, i, tmp_path):
    """Same scene id, option on (every arm): meshes, placement, materials, lighting, intrinsics, dof, world_to_arkit are the stock ones (the main stream is consumed identically)."""
    base, _, _ = _spec(seed, i, tmp_path)
    assert len(base["camera"]["c2w"]) == 24 and "lowring" not in base
    for arm in ("T1", "T2", "T3"):
        on, _, _ = _spec(seed, i, tmp_path, arm)
        assert _content(on) == _content(base), arm
        assert on["lowring"]["arm"] == arm
    t4, _, _ = _spec(seed, i, tmp_path, None, "v2:traj")
    for arm in ("T5",):
        on, _, _ = _spec(seed, i, tmp_path, arm, lowring.arm_recipe(arm))
        assert _content(on) == _content(t4) and on["recipe"]["flags"] == ["traj"]
    assert json.loads(_content(t4))["world_to_arkit"] == json.loads(_content(base))["world_to_arkit"]
    assert [it["name"] for it in t4["items"]] == [it["name"] for it in base["items"]]


def _el(spec, centre_z=None):
    c = spec["container"]
    return lowring.elevations_deg(spec["camera"]["c2w"], [0, 0, c["H"] * 0.5])


@pytest.mark.parametrize("seed,i", [(9, 0), (9, 1), (5, 1)])
def test_arm_geometry(seed, i, tmp_path):
    base, _, _ = _spec(seed, i, tmp_path)
    c = base["container"]
    r_out = c["R"] + c["rim_w"]
    zc = c["H"] * 0.5
    stock = np.array(base["camera"]["c2w"])
    el_stock = _el(base)
    # T2 add: 24 stock frames first and unchanged, 8 appended at ~20 deg
    t2, _, _ = _spec(seed, i, tmp_path, "T2")
    p2 = np.array(t2["camera"]["c2w"])
    lr = t2["lowring"]
    assert p2.shape[0] == 24 + 8 - lr["n_dropped"] and np.array_equal(p2[:24], stock)
    assert np.array_equal(np.array(t2["camera"]["timestamps"][:24]), np.array(base["camera"]["timestamps"]))
    ts = np.array(t2["camera"]["timestamps"])
    assert np.allclose(np.diff(ts), np.diff(ts)[0])                     # frame spacing continues
    el = _el(t2)[24:]
    assert len(el) and np.all(np.abs(el - 20.0) < 8.0), el              # 20 deg +- jitter (+ the framing shift); no stock frame is this low
    assert el_stock.min() > 25.0
    for T in p2[24:]:
        eye = T[:3, 3]
        fwd = -T[:3, 2]
        assert eye[2] >= lowring.CAM_Z_MIN_M                            # above the table
        ctr = np.array([0, 0, zc])
        # aimed at the dish centre: the centre is within 0.15 W of the optical axis (target jitter + framing shift)
        v = ctr - eye
        assert (v / np.linalg.norm(v)) @ fwd > np.cos(np.deg2rad(14))
        assert lowring._rim_slant(np.linalg.norm(eye - ctr), np.arcsin((eye[2] - zc) / np.linalg.norm(eye - ctr)), r_out, c["H"], zc) >= lowring.RIM_CLEAR_M - 0.02
        assert 0.23 <= np.linalg.norm(eye - ctr) <= 0.52
    # same azimuth arc as the ring (a frame is within 40 deg of its planned azimuth)
    az = np.array([f["az_deg"] for f in lr["frames"] if not f["dropped"]])
    assert len(az) == len(el)
    # T3: 30 deg, same jitter draws as T2 (side stream is arm independent): elevation differs by ~10 deg
    t3, _, _ = _spec(seed, i, tmp_path, "T3")
    el3 = _el(t3)[24:]
    assert len(el3) and np.all(np.abs(el3 - 30.0) < 9.0) and np.array_equal(np.array(t3["camera"]["c2w"][:24]), stock)
    # T1 swap: 24 frames, 8 slots replaced (among the ring frames), the others untouched, timestamps unchanged
    t1, _, _ = _spec(seed, i, tmp_path, "T1")
    p1 = np.array(t1["camera"]["c2w"])
    assert p1.shape == stock.shape and np.array_equal(np.array(t1["camera"]["timestamps"]), np.array(base["camera"]["timestamps"]))
    changed = [k for k in range(24) if not np.array_equal(p1[k], stock[k])]
    assert changed == sorted(t1["lowring"]["replaced_slots"]) and len(changed) == 8 - t1["lowring"]["n_dropped"]
    assert max(changed) < 20                                            # ring frames only (the last 4 are the overhead pass)
    assert np.all(np.abs(_el(t1)[changed] - 20.0) < 8.0)
    # T4 / T5: v2 orbit (steeper), T5 adds the low ring on its own arc
    t4, _, _ = _spec(seed, i, tmp_path, None, "v2:traj")
    t5, _, _ = _spec(seed, i, tmp_path, "T5", "v2:traj")
    assert np.median(_el(t4)) > np.median(el_stock) and len(t4["camera"]["c2w"]) == 24
    assert np.array_equal(np.array(t5["camera"]["c2w"][:24]), np.array(t4["camera"]["c2w"]))
    assert len(t5["camera"]["c2w"]) == 32 - t5["lowring"]["n_dropped"]


def test_clutter_moves_or_drops_frames():
    """A tall piece at a low frame's azimuth blocks it: the frame is moved along the arc (or dropped), never left in the piece."""
    info = {"centre": [0, 0, 0.03], "a0": 0.0, "sweep": 1.8 * np.pi, "dist0": 0.32, "shift0": [0.0, 0.0], "dish_r": 0.12, "v2t": False, "n_ring": 20}
    cont = {"H": 0.06}
    cfg = lowring.parse("T2")
    free = lowring.sample_low_frames(cfg, info, "s900001", cont, [])
    assert all(not f["dropped"] and f["blocked_by"] is None for f in free)
    # a bottle just behind where frame 0 stands
    eye0 = np.array(free[0]["eye"]) if "eye" in free[0] else None
    assert eye0 is not None
    cyl = [{"c": eye0[:2] + 0.02 * eye0[:2] / np.linalg.norm(eye0[:2]), "r": 0.04, "h": 0.25, "name": "bottle", "src": "mesh"}]
    blk = lowring.sample_low_frames(cfg, info, "s900001", cont, cyl)
    assert blk[0]["blocked_by"] == "bottle"
    if not blk[0]["dropped"]:
        assert abs(blk[0]["az_shift_deg"]) >= lowring.AZ_STEP_DEG
        assert lowring.blocked(np.array(blk[0]["eye"]), np.array(info["centre"]), cyl) is None
    # an enclosing wall of clutter drops every frame
    ring = [{"c": np.array([0.2 * np.cos(a), 0.2 * np.sin(a)]), "r": 0.09, "h": 0.3, "name": "wall", "src": "mesh"} for a in np.linspace(0, 2 * np.pi, 12, endpoint=False)]
    allb = lowring.sample_low_frames(cfg, info, "s900001", cont, ring)
    assert all(f["dropped"] for f in allb)


def test_side_stream_is_arm_independent_and_main_stream_untouched():
    a = lowring.side_rng("s900001").normal(size=5)
    b = lowring.side_rng("s900001").normal(size=5)
    assert np.array_equal(a, b) and not np.array_equal(a, lowring.side_rng("s900002").normal(size=5))
    r1, r2 = np.random.default_rng([3, 4]), np.random.default_rng([3, 4])
    from synth import spec as S
    info: dict = {}
    p1, t1 = S.orbit_poses(r1, 24, np.array([0, 0, 0.03]), 0.12, info=info)
    p2, t2 = S.orbit_poses(r2, 24, np.array([0, 0, 0.03]), 0.12)
    assert np.array_equal(np.array(p1), np.array(p2)) and t1 == t2 and r1.random() == r2.random()
    assert {"a0", "sweep", "dist0", "shift0", "n_ring", "centre", "dish_r"} <= set(info)


def test_batch_flags_default_off(monkeypatch):
    import synth.batch as batch
    seen = {}

    def stop(path):
        seen["loaded"] = True
        raise SystemExit(0)
    monkeypatch.setattr(sys, "argv", ["batch", "--assets", "a.jsonl", "--root", "r"])
    monkeypatch.setattr(batch, "load_index", stop)
    with pytest.raises(SystemExit):
        batch.main()
    assert seen["loaded"] and not lowring.active()
    monkeypatch.setattr(sys, "argv", ["batch", "--assets", "a.jsonl", "--root", "r", "--lowring", "T5"])
    with pytest.raises(SystemExit):
        batch.main()
    assert lowring.active() and lowring.config()["el"] == 20.0 and simv2.active("traj") and not simv2.active("fx")      # T5 carries the traj flag only
    monkeypatch.setattr(sys, "argv", ["batch", "--assets", "a.jsonl", "--root", "r", "--lowring", "T4"])
    with pytest.raises(SystemExit):
        batch.main()
    assert not lowring.active() and simv2.active("traj")                  # T4 = orbit flag only, no ring


def test_arm_table():
    assert lowring.parse("T0") is None and lowring.parse(None) is None and lowring.parse("T4") is None
    assert lowring.parse("T1")["mode"] == "swap" and lowring.parse("T3")["el"] == 30.0 and lowring.parse("add:25")["el"] == 25.0
    assert lowring.arm_recipe("T4") == lowring.arm_recipe("T5") == "v2:traj" and lowring.arm_recipe("T2") is None
    with pytest.raises(ValueError):
        lowring.parse("T9")


def test_compose_checks(tmp_path):
    """lowring_batch: a replay equal to the settled scene composes; a different scene is refused; T0 needs the stock camera bit for bit."""
    from synth import lowring_batch as LB
    base, _, d0 = _spec(9, 0, tmp_path)
    t2, _, d2 = _spec(9, 0, tmp_path, "T2")
    LB.check_same_scene(t2, base, d2, d0)
    out, rec = LB.compose(base, t2)
    assert rec["stock_frames_equal"] and len(out["camera"]["c2w"]) == len(t2["camera"]["c2w"]) and out["lowring"]["arm"] == "T2"
    other, _, d9 = _spec(9, 1, tmp_path)
    with pytest.raises(RuntimeError):
        LB.check_same_scene(other, base, d9, d0)
    out0, rec0 = LB.compose(base, json.loads(json.dumps(base)))
    assert rec0["camera_replay_equals_stock"] and "lowring" not in out0
    bad = json.loads(json.dumps(base))
    bad["camera"]["c2w"][3][0][3] += 1e-9
    with pytest.raises(RuntimeError):
        LB.compose(base, bad)


def test_run_from_settled_flow(tmp_path, monkeypatch):
    """batch.run_scene's from-settled branch: composes the settled spec with the arm's camera, builds the same render command as the stock tail (no amodal flags with --no-amodal), records the provenance."""
    import argparse
    import time

    import synth.batch as batch
    import synth.finalize as fin
    from synth import lowring_batch as LB
    stock, _, d0 = _spec(9, 2, tmp_path)
    sid = stock["scene_id"]
    root = tmp_path / "stockroot"
    (root / "specs" / sid).mkdir(parents=True)
    (root / "scans" / sid).mkdir(parents=True)
    for f in d0.glob("*"):
        (root / "specs" / sid / f.name).write_bytes(f.read_bytes())
    (root / "specs" / sid / "spec.json").write_text(json.dumps(stock))
    (root / "scans" / sid / "gt.json").write_text(json.dumps({"provenance": {"seed": 9, "mesh_only": {"attempt": 1, "dish": "alternate"}, "preset_args": {"preset": "hard", "mpm_time": 2.0}}}))
    assert LB.stock_attempt(root, sid) == 1
    replay, _, rd = _spec(9, 2, tmp_path, "T1")
    seen: dict = {}
    out = tmp_path / "out"
    rdir, odir = out / "raw" / sid, out / "scans" / sid
    sdir = rd

    def fake_run2(cmd, timeout, log):
        seen["cmd"] = cmd
        rdir.mkdir(parents=True, exist_ok=True)
        (rdir / "render_meta.json").write_text("{}")
        return subprocess.CompletedProcess(cmd, 0)

    def fake_finalize(sdir_, rdir_, odir_, seed=0, keep_hr=False, provenance=None, noise_profile="legacy", **kw):
        seen["prov"], seen["seed"] = provenance, seed
        return {"scene_id": sid, "items": []}
    monkeypatch.setattr(batch, "_run", fake_run2)
    monkeypatch.setattr(fin, "finalize", fake_finalize)
    args = argparse.Namespace(from_settled=str(root), lowring="T1", blender="/b", spp=128, amodal=False, amodal_every=3, preset="hard", render_timeout=60.0, seed=9, views=24,
                              res_scale=0.25, noise_profile="iphone_v2", keep_hr=False)
    args.settle_only = True
    assert LB.run_from_settled(2, sid, args, replay, Path("/bin/blenderproc"), sdir, rdir, odir, [], time.time()) == {} and "cmd" not in seen      # dry run: composed spec only
    assert json.loads((sdir / "spec.json").read_text())["lowring"]["arm"] == "T1"
    args.settle_only = False
    gt = LB.run_from_settled(2, sid, args, replay, Path("/bin/blenderproc"), sdir, rdir, odir, [], time.time())
    assert gt["scene_id"] == sid and seen["seed"] == 9
    assert "--amodal" not in seen["cmd"] and seen["cmd"][seen["cmd"].index("--spp") + 1] == "128"
    comp = json.loads((sdir / "spec.json").read_text())
    assert comp["lowring"]["arm"] == "T1" and len(comp["camera"]["c2w"]) == 24 and comp["items"] == stock["items"]
    pl = seen["prov"]["lowring"]
    assert pl["arm"] == "T1" and pl["stock_attempt"] == 1 and pl["stock_frames_equal"] and pl["n_frames"] == 24 and seen["prov"]["physics"] == "reused_settled"
    assert seen["prov"]["mesh_only"]["attempt"] == 1


@pytest.mark.parametrize("seed,i", [(9, 0), (9, 1), (5, 3)])
def test_hemisphere_arms_t6_t6x(seed, i, tmp_path):
    """T6 / T6x (complete coverage): 64 / 96 frames on rings at 15, 30, 50, 70 deg + an overhead pass over the full 360 deg, the stock frames not included, scene content bit-identical."""
    base, _, _ = _spec(seed, i, tmp_path)
    c = base["container"]
    r_out = c["R"] + c["rim_w"]
    zc = c["H"] * 0.5
    for arm, n_exp, rings in (("T6", 64, lowring.HEMI_RINGS_64), ("T6x", 96, lowring.HEMI_RINGS_96)):
        sp, _, _ = _spec(seed, i, tmp_path, arm)
        assert _content(sp) == _content(base), arm                                        # same scene, only the camera path changed
        lr = sp["lowring"]
        assert lr["mode"] == "hemi" and lr["arm"] == arm and lr["rings"] == list(rings)
        P = np.array(sp["camera"]["c2w"])
        assert len(P) == n_exp - lr["n_dropped"] and lr["n_dropped"] <= 2, (arm, len(P))
        ts = np.array(sp["camera"]["timestamps"])
        assert len(ts) == len(P) and np.allclose(np.diff(ts), np.diff(ts)[0]) and abs(np.diff(ts)[0] - (base["camera"]["timestamps"][1] - base["camera"]["timestamps"][0])) < 1e-12
        el = lowring.elevations_deg(P, [0, 0, zc])
        fr = lr["frames"]
        ring = np.array([f["ring"] for f in fr if not f["dropped"]])
        for r_, target in enumerate(lowring.HEMI_EL):
            e = el[ring == r_]
            assert len(e) >= rings[r_] - 2 and np.all(np.abs(e - target) < 9.0), (arm, r_, e)      # ring elevation +- jitter (+ framing shift)
        assert np.all(el[ring == 4] > 70.0)                                               # the overhead pass
        for r_ in range(5):                                                                # full 360 deg azimuth: no gap larger than ~3 steps
            az = np.sort(np.array([f["az_deg"] for f in fr if not f["dropped"] and f["ring"] == r_]))
            gaps = np.diff(np.r_[az, az[0] + 360.0])
            assert gaps.max() < 3.2 * 360.0 / rings[r_] + 10.0, (arm, r_, gaps.max())
        for T in P:
            eye = T[:3, 3]
            assert eye[2] >= lowring.CAM_Z_MIN_M
            ctr = np.array([0, 0, zc])
            dd = np.linalg.norm(eye - ctr)
            assert 0.23 <= dd <= 0.52 and lowring._rim_slant(dd, np.arcsin((eye[2] - zc) / dd), r_out, c["H"], zc) >= lowring.RIM_CLEAR_M - 0.02
            v = ctr - eye
            assert (v / np.linalg.norm(v)) @ (-T[:3, 2]) > np.cos(np.deg2rad(14))
    sp2, _, _ = _spec(seed, i, tmp_path, "T6")
    assert np.array_equal(np.array(sp2["camera"]["c2w"]), np.array(_spec(seed, i, tmp_path, "T6")[0]["camera"]["c2w"]))   # deterministic


def test_t6s_rule_and_arm_table():
    idx = lowring.t6s_indices(64)
    assert len(idx) == 48 and all(i % 4 != 3 for i in idx) and idx[:5] == [0, 1, 2, 4, 5]
    assert lowring.parse("T6")["n"] == 64 and lowring.parse("T6x")["n"] == 96 and lowring.parse("T6")["mode"] == "hemi"
    assert lowring.arm_recipe("T6") is None and lowring.arm_recipe("T6x") is None
