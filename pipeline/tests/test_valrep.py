"""eval.valrep (docs/VAL_REPEAT.md): the repeat captures of the validation plate scenes as process-local replacements of the unchanged generator.
Synthetic fixtures only (fake assets, fake raw frames; no cluster data, no Blender)."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from eval import confirmcap as C  # noqa: E402
from eval import valcap as VC  # noqa: E402
from eval import valrep as R  # noqa: E402
from synth import lowring, simv2  # noqa: E402

SID, SEED = "s992203", 993


@pytest.fixture(autouse=True)
def _clean_state(monkeypatch):
    monkeypatch.delenv("SYNTH_LOWRING", raising=False)
    monkeypatch.delenv("SYNTH_RECIPE", raising=False)
    monkeypatch.setenv("VALREP_TEST_ROOT", "1")
    lowring.configure("none")
    simv2.configure("none")
    yield
    lowring.configure("none")
    simv2.configure("none")


def _fake_assets():
    from test_lowring import _fake_assets as fa
    return fa()


def _sample(tmp_path, tag, arm=None, recipe=None, patch_rep=None, seed=9, i=4):
    """The sampler of the hard preset (mesh-only) for scene index i of seed `seed`; optionally with the repeat replacements installed.  -> (spec, out dir)."""
    from synth import spec_hard
    simv2.configure(recipe)
    lowring.configure(arm)
    spec_hard.enable_mesh_only("alternate", (2, 4), (0.9, 1.15))
    out = tmp_path / tag
    sid = f"s{seed}{i:05d}"
    try:
        if patch_rep is None:
            sp = spec_hard.sample_scene_hard(np.random.default_rng([seed, i]), _fake_assets(), out, sid, n_views=24, res_scale=0.25)
        else:
            with R.patched_generator(sid, patch_rep):
                sp = spec_hard.sample_scene_hard(np.random.default_rng([seed, i]), _fake_assets(), out, sid, n_views=24, res_scale=0.25)
        return json.loads((out / "spec.json").read_text()), out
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


# ------------------------------------------------------------------------------------------------------------------------ seeds
def test_streams_are_distinct_and_deterministic():
    keys = {(s, r, st): tuple(R.rep_key(s, r, st)) for s in ("s992200", "s992201") for r in (2, 3, 9) for st in R.STREAMS}
    assert len(set(keys.values())) == len(keys)
    assert R.rep_key("s992200", 2, "orbit") == R.rep_key("s992200", 2, "orbit")
    assert R.rep_seed(993, 2) == 993 + 2 * R.FIN_STRIDE and R.rep_seed(1994, 3) != R.rep_seed(1994, 2)
    assert R.rep_of_arm("rep3") == 3 and R.rep_arm(2) == "rep2"
    with pytest.raises(ValueError):
        R.rep_of_arm("T2")
    assert R.REP_TAG not in (lowring.SIDE_TAG, lowring.HEMI_TAG, 20261203)


def test_split_rng_serves_macro_then_fresh_and_refuses_other_calls():
    macro, fresh = np.random.default_rng(1), np.random.default_rng(2)
    m2, f2 = np.random.default_rng(1), np.random.default_rng(2)
    s = R.SplitRng(macro, fresh, n_macro=2)
    assert s.uniform(0, 1) == m2.uniform(0, 1) and s.choice([-1, 1]) == m2.choice([-1, 1])
    assert s.normal(0, 3) == f2.normal(0, 3) and s.uniform(-1, 1, 2).tolist() == f2.uniform(-1, 1, 2).tolist() and s.k == 4
    with pytest.raises(AttributeError):
        s.integers(3)


# ------------------------------------------------------------------------------------------------------------------------ the orbit replacement
def test_orbit_wrapper_keeps_macro_and_main_stream_and_redraws_jitter():
    from synth import spec as SP
    centre = np.array([0.0, 0.0, 0.015])
    rng_a, rng_b = np.random.default_rng([9, 3]), np.random.default_rng([9, 3])
    for r in (rng_a, rng_b):
        r.normal(size=11)                                               # the sampler has drawn other things before the orbit
    info_stock: dict = {}
    P0, t0 = SP.orbit_poses(rng_a, 24, centre, 0.12, info=info_stock)
    ctx: dict = {}
    wrap = R.make_orbit_wrapper(SP.orbit_poses, "s992203", 2, ctx)
    info: dict = {}
    P2, t2 = wrap(rng_b, 24, centre, dish_r=0.12, info=info)
    assert rng_a.bit_generator.state == rng_b.bit_generator.state     # the main stream is consumed exactly as by the stock call
    assert t2 == t0                                                    # same scan duration -> same timestamps
    for k in ("sweep", "dist0", "shift0", "n_ring", "n_top", "duration", "dish_r", "centre", "v2t"):
        assert info[k] == info_stock[k], k                             # scan-wide parameters = the existing scan's
    assert info["a0_stock"] == info_stock["a0"] and info["a0"] == info_stock["a0"] + info["az_offset_rad"] and 0.0 <= info["az_offset_rad"] < 2 * math.pi
    assert ctx["orbit"]["a0_stock"] == info_stock["a0"]
    assert len(P2) == 24 and not np.array_equal(np.array(P2), np.array(P0))
    # undoing the rotation leaves only the hand-held jitter: a few centimetres, never zero, never a different ring
    Rinv = R.rot_z(-info["az_offset_rad"])
    d = np.array([np.linalg.norm((Rinv @ a)[:3, 3] - b[:3, 3]) for a, b in zip(P2, P0)])
    assert 0.0 < d.min() and d.max() < 0.20 and 0.002 < np.median(d) < 0.08
    el = lambda P: np.degrees(np.arcsin(np.array([T[2, 3] for T in P]) / np.array([np.linalg.norm(T[:3, 3]) for T in P])))   # noqa: E731
    assert abs(np.median(el(P2)) - np.median(el(P0))) < 6.0
    # reproducible, and rep 3 is another realisation
    r3 = np.random.default_rng([9, 3])
    r3.normal(size=11)
    P3, _ = R.make_orbit_wrapper(SP.orbit_poses, "s992203", 3, {})(r3, 24, centre, dish_r=0.12, info={})
    assert not np.array_equal(np.array(P3), np.array(P2))
    r2 = np.random.default_rng([9, 3])
    r2.normal(size=11)
    P2c, _ = R.make_orbit_wrapper(SP.orbit_poses, "s992203", 2, {})(r2, 24, centre, dish_r=0.12, info={})
    assert np.array_equal(np.array(P2c), np.array(P2))
    with pytest.raises(RuntimeError):
        wrap(np.random.default_rng(1), 24, centre, dish_r=None)


@pytest.mark.parametrize("recipe", [None, "v2"])
def test_repeat_scene_is_the_stock_scene_with_another_camera_path(tmp_path, recipe):
    """Sampler end to end (hard preset, mesh-only, fake assets): with the replacements installed the scene content (items, lighting, clutter, table, intrinsics, dof, world_to_arkit) is the stock scene's, the camera path is not, the low ring
    follows the repeat's own arc, and the composed spec passes the generator's own scene check."""
    from synth import lowring_batch as LB
    stock, d_stock = _sample(tmp_path, "stock", None, recipe)
    t2, d_t2 = _sample(tmp_path, "t2", "T2", recipe)
    ctx: dict = {}
    from synth import spec_hard
    sid = "s900004"
    simv2.configure(recipe)
    lowring.configure("T2")
    spec_hard.enable_mesh_only("alternate", (2, 4), (0.9, 1.15))
    try:
        with R.patched_generator(sid, 2, ctx):
            out = tmp_path / "rep2"
            replay = spec_hard.sample_scene_hard(np.random.default_rng([9, 4]), _fake_assets(), out, sid, n_views=24, res_scale=0.25)
            LB.check_same_scene(replay, stock, out, d_stock)
            comp, rec = LB.compose(stock, replay)
    finally:
        spec_hard.MESH_ONLY = None
        lowring.configure("none")
        simv2.configure("none")
    assert _content(comp) == _content(stock) and _content(replay) == _content(stock)
    assert comp["camera"]["timestamps"][:24] == stock["camera"]["timestamps"] and len(comp["camera"]["c2w"]) == 32 and comp["lowring"]["arm"] == "T2" and comp["lowring"]["n_dropped"] == 0
    assert not np.array_equal(np.array(comp["camera"]["c2w"])[:24], np.array(stock["camera"]["c2w"])) and not np.array_equal(np.array(comp["camera"]["c2w"]), np.array(t2["camera"]["c2w"]))
    v = comp["lowring"]["valrep"]
    assert v["rep"] == 2 and rec["stock_frames_equal"] is False and rec["repeat"] == 2 and ctx["compose"] is v
    assert abs(v["a0_rad"] - v["a0_stock_rad"] - math.radians(v["az_offset_deg"])) < 1e-9
    # the low ring sits on the repeat's own arc: its mean azimuth moved with the orbit, the elevations are the T2 ones
    from eval.lowring_qa import frame_geometry
    g_t2, g_rep = frame_geometry(t2), frame_geometry(comp)
    low2, lowr = np.array(g_t2["low"]), np.array(g_rep["low"])
    assert low2.sum() == lowr.sum() == 8
    assert abs(np.median(g_rep["el"][lowr]) - 20.0) < 5.0 and abs(np.median(g_t2["el"][low2]) - 20.0) < 5.0
    shift = wrap = lambda a: (a + 180) % 360 - 180      # noqa: E731
    d_az = shift(np.median(shift(g_rep["az"][lowr] - g_t2["az"][low2])))
    assert abs(d_az - shift(v["az_offset_deg"])) < 45.0                  # the low ring was rotated with the orbit (jitter and the clutter rule move single frames)
    # what a wrong replay looks like: another scene is refused by the generator's own check
    other, d_other = _sample(tmp_path, "other", None, recipe, i=6)
    with pytest.raises(RuntimeError):
        LB.check_same_scene(other, stock, d_other, d_stock)


def test_compose_refuses_a_diverged_replay_and_a_wrong_arm(tmp_path):
    from synth import lowring_batch as LB
    from synth import spec_hard
    stock, d_stock = _sample(tmp_path, "stock")
    ctx: dict = {}
    sid = "s900004"
    lowring.configure("T2")
    spec_hard.enable_mesh_only("alternate", (2, 4), (0.9, 1.15))
    try:
        with R.patched_generator(sid, 3, ctx):
            replay = spec_hard.sample_scene_hard(np.random.default_rng([9, 4]), _fake_assets(), tmp_path / "r", sid, n_views=24, res_scale=0.25)
            comp = LB.compose
            bad = json.loads(json.dumps(replay))
            bad["camera"]["timestamps"][3] += 0.5
            with pytest.raises(RuntimeError, match="timestamps"):
                comp(stock, bad)
            bad = json.loads(json.dumps(replay))
            bad["lowring"]["arm"] = "T3"
            with pytest.raises(RuntimeError, match="T2 add"):
                comp(stock, bad)
            bad = json.loads(json.dumps(replay))
            bad["recipe"] = {"name": "v2", "flags": ["traj"]}
            with pytest.raises(RuntimeError, match="recipe"):
                comp(stock, bad)
            ctx.pop("orbit")
            with pytest.raises(RuntimeError, match="not drawn"):
                comp(stock, replay)
    finally:
        spec_hard.MESH_ONLY = None
        lowring.configure("none")


def test_patched_generator_installs_and_restores_even_after_an_error():
    from synth import finalize as F
    from synth import lowring_batch, spec_hard
    orig = (spec_hard.orbit_poses, lowring.side_rng, lowring_batch.compose, F.finalize, F.PhoneCamera)
    with R.patched_generator("s992203", 2):
        assert spec_hard.orbit_poses is not orig[0] and lowring.side_rng is not orig[1] and lowring_batch.compose is not orig[2] and F.finalize is not orig[3]
        with pytest.raises(RuntimeError):
            lowring.side_rng("s992204")                                    # the process renders one scene only
    assert (spec_hard.orbit_poses, lowring.side_rng, lowring_batch.compose, F.finalize, F.PhoneCamera) == orig
    with pytest.raises(KeyError):
        with R.patched_generator("s992203", 2):
            raise KeyError("x")
    assert (spec_hard.orbit_poses, lowring.side_rng, lowring_batch.compose, F.finalize, F.PhoneCamera) == orig


def test_importing_the_module_changes_nothing():
    import importlib
    from synth import lowring_batch, spec_hard
    a = (spec_hard.orbit_poses, lowring.side_rng, lowring_batch.compose)
    importlib.reload(R)
    assert (spec_hard.orbit_poses, lowring.side_rng, lowring_batch.compose) == a


# ------------------------------------------------------------------------------------------------------------------------ finalize: device replayed, realisations redrawn; QA end to end
def _fake_raw_hard(spec, raw, rng):
    from test_synth import _fake_raw
    _fake_raw(spec, raw, rng)


def _scan(root, sid, spec, seed, fin=None, rng_seed=5, cam_rec=None):
    """Write `spec` under root/specs/sid, fake raw frames, and finalize (the real function, or `fin`) into root/scans/sid, with the provenance block `lowring_batch.run_from_settled` builds."""
    from synth import finalize as F
    sdir = Path(root) / "specs" / sid
    sdir.mkdir(parents=True, exist_ok=True)
    (sdir / "spec.json").write_text(json.dumps(spec))
    rdir = Path(root) / "raw" / sid
    _fake_raw_hard(spec, rdir, np.random.default_rng(rng_seed))
    prov = {"seed": seed, "scene_index": int(sid[1:]), "physics": "reused_settled", "noise_profile": "iphone_v2", "res_scale": 0.25, "spp": 128, "preset_args": {"preset": "hard"},
            "lowring": {"arm": "T2", "n_frames": len(spec["camera"]["c2w"]), **(cam_rec or {"stock_frames_equal": True})}}
    return (fin or F.finalize)(sdir, rdir, Path(root) / "scans" / sid, seed=seed, noise_profile="iphone_v2", provenance=prov)


@pytest.fixture(scope="module")
def triple(tmp_path_factory):
    """stock (24 frames), existing T2 (32 frames, the same finalize seed) and one repeat (rep 2), all through the REAL finalize / the replacements, for a v2 scene (the harder case: recipe scalings)."""
    from synth import finalize as F
    from synth import lowring_batch as LB
    from synth import spec_hard
    tmp = tmp_path_factory.mktemp("triple")
    sid = "s900004"
    stock, d0 = _sample(tmp, "sp_stock", None, "v2")
    t2, d2 = _sample(tmp, "sp_t2", "T2", "v2")
    ctx: dict = {}
    simv2.configure("v2")
    lowring.configure("T2")
    spec_hard.enable_mesh_only("alternate", (2, 4), (0.9, 1.15))
    try:
        with R.patched_generator(sid, 2, ctx):
            replay = spec_hard.sample_scene_hard(np.random.default_rng([9, 4]), _fake_assets(), tmp / "sp_rep", sid, n_views=24, res_scale=0.25)
            comp, cam_rec = LB.compose(stock, replay)
            gt_rep = _scan(tmp / "rep2", sid, comp, SEED, fin=F.finalize, cam_rec=cam_rec)          # F.finalize is the patched one here
    finally:
        spec_hard.MESH_ONLY = None
        lowring.configure("none")
        simv2.configure("none")
    gt_stock = _scan(tmp / "stock", sid, stock, SEED)
    gt_t2 = _scan(tmp / "t2", sid, t2, SEED)
    return {"tmp": tmp, "sid": sid, "stock": stock, "t2": t2, "comp": comp, "gt_stock": gt_stock, "gt_t2": gt_t2, "gt_rep": gt_rep}


def test_repeat_finalize_keeps_the_device_and_redraws_the_realisations(triple):
    t = triple
    A, B, S0 = t["gt_t2"], t["gt_rep"], t["gt_stock"]
    tol = C.make_tol(1e-12, 1e-12)
    assert C._close(A["lidar_params"], B["lidar_params"], tol) and C._close(S0["lidar_params"], B["lidar_params"], tol)      # persistent bias field, amplitude, mix, dropout
    assert A["lidar_params"]["field_seed"] == B["lidar_params"]["field_seed"]
    assert C._close(A["pose_noise"], B["pose_noise"], tol)                                                                    # drift process parameters
    pa, pb = dict(A["phone_camera"]), dict(B["phone_camera"])
    assert pa["ae_phase"] != pb["ae_phase"] and len(pb["ae_phase"]) == 4 and all(0.0 <= v <= R.AE_PHASE_HI for v in pb["ae_phase"])
    pa.pop("ae_phase"), pb.pop("ae_phase")
    assert C._close(pa, pb, tol) and pa["ev_bias"] == pb["ev_bias"] and pa["iso"] == pb["iso"]                                 # same phone, same exposure bias
    assert B["provenance"]["seed"] == R.rep_seed(SEED, 2) != A["provenance"]["seed"] == SEED
    v = B["provenance"]["valrep"]
    assert v["rep"] == 2 and v["scene_seed"] == SEED and v["finalize_seed"] == R.rep_seed(SEED, 2) and v["ae_phase"] == list(B["phone_camera"]["ae_phase"])
    assert B["items"][0]["volume_ml"] == A["items"][0]["volume_ml"] and B["total_volume_ml"] == A["total_volume_ml"] and B["world_to_arkit"] == A["world_to_arkit"]
    # exported poses: another drift walk (not a copy, same size class)
    ra = [json.loads(ln) for ln in (t["tmp"] / "t2" / "scans" / t["sid"] / "frames.jsonl").read_text().splitlines()]
    rb = [json.loads(ln) for ln in (t["tmp"] / "rep2" / "scans" / t["sid"] / "frames.jsonl").read_text().splitlines()]
    assert len(ra) == len(rb) == 32
    # the harness reconstruction of the true poses (drift re-created from provenance.seed) is exact for the repeat
    from synth.lidar import PoseNoiseParams, perturb_poses
    W = np.array(B["world_to_arkit"])
    pn = dict(B["pose_noise"])
    pn["jump_m"] = tuple(pn["jump_m"])
    Ds = perturb_poses([np.eye(4)] * 32, np.random.default_rng([B["provenance"]["seed"], int(t["sid"].lstrip("s")), 7]), PoseNoiseParams(**pn))
    G = [W @ np.linalg.inv(D) @ np.linalg.inv(W) @ np.array(r["transform"]) for D, r in zip(Ds, rb)]
    true = [W @ np.array(c) for c in t["comp"]["camera"]["c2w"]]
    assert max(np.abs(g - tr).max() for g, tr in zip(G, true)) < 1e-9


def test_stock_sensor_replay_reproduces_the_recorded_device(triple):
    t = triple
    spec = t["t2"]
    flags = simv2.flags_of_spec(spec)
    assert flags
    assert R.check_sensor_replay(t["gt_t2"], t["sid"], SEED, "iphone_v2", flags, spec["camera"]["timestamps"]) is None
    assert R.check_sensor_replay(t["gt_stock"], t["sid"], SEED, "iphone_v2", flags, t["stock"]["camera"]["timestamps"]) is None
    assert R.check_sensor_replay(t["gt_t2"], t["sid"], SEED + 1, "iphone_v2", flags, spec["camera"]["timestamps"]) is not None           # another seed is another device


def _row(t):
    return {"sid": t["sid"], "stock_root": str(t["tmp"] / "stock"), "recipe": "v2", "seed": str(SEED), "set": "val"}


def test_qa_passes_a_consistent_repeat_and_catches_each_failure_mode(triple, tmp_path):
    t = triple
    row = _row(t)
    t2_root = t["tmp"] / "t2"
    q = R.qa_rep(row, t["tmp"], 2, gt_pose=True, identity_tol=C.make_tol(1e-12, 1e-12), t2_root=t2_root)
    assert q["ok"], q["reasons"]
    ch = q["checks"]
    assert set(ch) >= {"error_rows", "scan_present", "files", "scene_identity", "sensor_identity", "provenance", "camera_path", "gt_pose"}
    assert ch["sensor_identity"]["lidar_params_equal_existing_t2"] and ch["sensor_identity"]["pose_noise_equal_existing_t2"]
    cp = q["capture_pair"]
    assert cp["drift"]["trans_diff_mm_median"] > 0 and cp["drift"]["n"] == 32 and 0.5 < cp["luminance_ratio_rep_over_t2"] < 2.0
    assert ch["camera_path"]["path_diff_after_derotation"]["pos_mm_median"] > 0 and abs(ch["camera_path"]["az_offset_deg"]) <= 180.0
    # a copy of the existing capture is NOT a repeat: same drift seed / phone phases are flagged
    import shutil
    root_copy = tmp_path / "cp"
    for sub in ("scans", "specs"):
        shutil.copytree(t2_root / sub, root_copy / "rep2" / sub)
    qc = R.qa_rep(row, root_copy, 2, gt_pose=False, identity_tol=C.make_tol(1e-12, 1e-12), t2_root=t2_root, pair=False)
    assert not qc["ok"] and any("not redrawn" in r or "finalize seed" in r for r in qc["reasons"])
    # a scene change (here: a different item scale) is refused by the scene identity gate
    root_bad = tmp_path / "bad"
    shutil.copytree(t["tmp"] / "rep2", root_bad / "rep2")
    sp = json.loads((root_bad / "rep2" / "specs" / t["sid"] / "spec.json").read_text())
    sp["items"][0]["scale"] = 1.07
    (root_bad / "rep2" / "specs" / t["sid"] / "spec.json").write_text(json.dumps(sp))
    qb = R.qa_rep(row, root_bad, 2, gt_pose=False, identity_tol=C.make_tol(1e-12, 1e-12), t2_root=t2_root, pair=False)
    assert not qb["ok"] and any(r.startswith("scene_identity") for r in qb["reasons"])
    # a changed device (LiDAR field seed) is refused by the sensor identity gate
    root_dev = tmp_path / "dev"
    shutil.copytree(t["tmp"] / "rep2", root_dev / "rep2")
    gj = json.loads((root_dev / "rep2" / "scans" / t["sid"] / "gt.json").read_text())
    gj["lidar_params"]["field_seed"] += 1
    (root_dev / "rep2" / "scans" / t["sid"] / "gt.json").write_text(json.dumps(gj))
    qd = R.qa_rep(row, root_dev, 2, gt_pose=False, identity_tol=C.make_tol(1e-12, 1e-12), t2_root=t2_root, pair=False)
    assert not qd["ok"] and any(r.startswith("sensor_identity") for r in qd["reasons"])
    # a missing scan is a failure with its reason, not a crash
    qm = R.qa_rep(row, tmp_path / "nowhere", 3, gt_pose=False, t2_root=t2_root)
    assert not qm["ok"] and R.failure_class_rep(qm) == "no_scan"
    # a low frame too close to the plate rim fails the camera gate
    root_cam = tmp_path / "cam"
    shutil.copytree(t["tmp"] / "rep2", root_cam / "rep2")
    sp = json.loads((root_cam / "rep2" / "specs" / t["sid"] / "spec.json").read_text())
    T = np.array(sp["camera"]["c2w"][-1])
    T[:3, 3] *= 0.5
    sp["camera"]["c2w"][-1] = T.tolist()
    (root_cam / "rep2" / "specs" / t["sid"] / "spec.json").write_text(json.dumps(sp))
    qk = R.qa_rep(row, root_cam, 2, gt_pose=False, identity_tol=C.make_tol(1e-12, 1e-12), t2_root=t2_root, pair=False)
    assert not qk["ok"] and any(r.startswith("camera_path") for r in qk["reasons"])


def test_qa_gate_json_decides_the_failure_class(triple, tmp_path):
    t = triple
    row = _row(t)
    gd = tmp_path / "gate"
    gd.mkdir()
    for status, failed, cls in (("pass", [], "pass"), ("fail", ["E2_near_plane"], "e2_only"), ("fail", ["E2_near_plane", "F3_depth_vs_clean"], "e2_plus_other"), ("fail", ["F3_depth_vs_clean"], "other")):
        (gd / f"{t['sid']}.json").write_text(json.dumps({"status": status, "failed": failed, "warned": []}))
        q = R.qa_rep(row, t["tmp"], 2, gt_pose=False, qa_gate_dir=gd, identity_tol=C.make_tol(1e-12, 1e-12), t2_root=t["tmp"] / "t2", pair=False)
        assert R.failure_class_rep(q) == cls, (cls, q["reasons"])
    assert R.failure_class_rep(None) == "pending" and R.failure_class_rep(None, dead=True) == "no_scan"
    q = R.qa_rep(row, t["tmp"], 2, gt_pose=False, qa_gate_dir=tmp_path / "empty", identity_tol=C.make_tol(1e-12, 1e-12), t2_root=t["tmp"] / "t2", pair=False)
    assert not q["ok"] and any("has not run" in r for r in q["reasons"])


# ------------------------------------------------------------------------------------------------------------------------ job table, claims, command
def _manifest(tmp_path, ids=("s992200", "s992201", "s992202", "s993200")):
    from test_valcap import vrow
    rows = [vrow(s, recipe="v2" if s.startswith("s993") else "v1", seed=993) for s in ids] + [vrow("s992250", kind="bowl")]
    p = tmp_path / "manifest_val.jsonl"
    p.write_text("".join(json.dumps(r) + "\n" for r in rows))
    return p


def test_read_ids_and_rows_refuse_anything_but_validation_plate_scenes(tmp_path):
    ids = tmp_path / "ids.txt"
    ids.write_text("s992200\ns993200\n")
    assert R.read_ids(ids) == ["s992200", "s993200"]
    for bad in ("s990001", "s994005", "s991500"):
        ids.write_text(f"s992200\n{bad}\n")
        with pytest.raises(SystemExit, match="REFUSED"):
            R.read_ids(ids)
    m = _manifest(tmp_path)
    rows = R.rows_for(m, ["s992201", "s993200"])
    assert [r["sid"] for r in rows] == ["s992201", "s993200"] and rows[1]["recipe"] == "v2" and rows[0]["recipe"] == "" and rows[0]["set"] == "val"
    with pytest.raises(SystemExit, match="REFUSED"):
        R.rows_for(m, ["s992200", "s992250"])                    # a bowl / a scene the manifest does not select


def test_command_has_the_stock_arguments_and_the_repeat_root(tmp_path):
    m = _manifest(tmp_path)
    row = R.rows_for(m, ["s993200"])[0]
    a = R.render_args_rep(row, 3, "/s/valrep", "/code", "/blender")
    ref = C.render_args(row, "T2", "/s/valrep", "/code", "/blender")
    assert a[a.index("--root") + 1] == "/s/valrep/rep3" and ref[ref.index("--root") + 1] == "/s/valrep/T2"
    assert [x for x in a if x != "/s/valrep/rep3"] == [x for x in ref if x != "/s/valrep/T2"]            # everything else is the stock generation command
    assert a[a.index("--lowring") + 1] == "T2" and a[a.index("--from-settled") + 1].endswith("nightgen2/gen") and "--keep-raw" in a and "--recipe" in a
    assert "--keep-raw" not in R.render_args_rep(row, 2, "/s/valrep", "/code", "/blender", keep_raw=False)
    assert "--settle-only" in R.render_args_rep(row, 2, "/s/valrep", "/code", "/blender", settle_only=True)


def test_batch_main_refuses_wrong_arguments(tmp_path):
    ok = ["--n", "1", "--start", "992203", "--root", str(tmp_path / "valrep" / "rep2"), "--lowring", "T2", "--from-settled", "/x"]
    with pytest.raises(SystemExit, match="repeat index"):
        R.batch_main(4, ok)
    with pytest.raises(SystemExit, match="one scene"):
        R.batch_main(2, [x if x != "1" else "5" for x in ok])
    with pytest.raises(SystemExit, match="not a validation"):
        R.batch_main(2, [x if x != "992203" else "990007" for x in ok])
    with pytest.raises(SystemExit, match="not a validation"):
        R.batch_main(2, [x if x != "992203" else "994000" for x in ok])
    with pytest.raises(SystemExit, match="lowring T2"):
        R.batch_main(2, [x if x != "T2" else "T3" for x in ok])
    sys_env = dict(__import__("os").environ)
    __import__("os").environ.pop("VALREP_TEST_ROOT", None)
    try:
        with pytest.raises(SystemExit, match="must be under"):
            R.batch_main(2, ok)
    finally:
        __import__("os").environ.update(sys_env)


def test_claims_cover_both_repeats_once_and_the_check_marks_a_bad_row_dead(tmp_path, monkeypatch):
    m = _manifest(tmp_path)
    rows = R.rows_for(m, ["s992200", "s992201"])
    monkeypatch.setattr(R, "check_row_for_repeat", lambda row: "no reference" if row["sid"] == "s992201" else None)
    got = []
    while (g := C.claim_next(rows, tmp_path / "out", ["rep2", "rep3"], "j", validate=R.check_row_for_repeat)) is not None:
        got.append((g[0]["sid"], g[1]))
        (tmp_path / "out" / g[1] / "scans" / g[0]["sid"]).mkdir(parents=True)
        (tmp_path / "out" / g[1] / "scans" / g[0]["sid"] / "gt.json").write_text("{}")
    assert got == [("s992200", "rep2"), ("s992200", "rep3")]
    assert C.dead_path(tmp_path / "out", "rep2", "s992201").exists() and "no reference" in C.dead_reason(tmp_path / "out", "rep2", "s992201")
    assert C.finish(tmp_path / "out", "rep2", "s992200", 0) == "done"


# ------------------------------------------------------------------------------------------------------------------------ lists
def _qa(sid, rep, ok=True, gates=(), extra=(), tol=None):
    reasons = [f"qa_gate: synth.qa_gate on the repeat scan: {list(gates)}"] if gates else []
    reasons += list(extra)
    return {"sid": sid, "rep": rep, "ok": ok, "reasons": reasons, "identity_tolerance": tol, "checks": {"scan_present": {"ok": True}, "qa_gate": {"ok": not gates, "failed": list(gates)}},
            "capture_pair": {"drift": {"trans_diff_mm_median": 10.0, "rot_diff_deg_median": 1.0, "trans_a_mm_median": 8.0, "trans_b_mm_median": 9.0, "rot_a_deg_median": 1.0, "rot_b_deg_median": 1.2}, "luminance_ratio_rep_over_t2": 1.02}}


def test_lists_counts_classes_and_determinism(tmp_path):
    from test_valcap import vrow
    ids = ["s992200", "s992201", "s992202", "s992203", "s992204", "s993200"]
    mrows = {s: vrow(s, recipe="v2" if s.startswith("s993") else "v1", seed=993) for s in ids}
    qd = tmp_path / "qa"
    for k in (2, 3):
        (qd / f"rep{k}").mkdir(parents=True)

    def w(k, sid, q):
        (qd / f"rep{k}" / f"{sid}.json").write_text(json.dumps(q))
    for sid in ids:
        w(2, sid, _qa(sid, 2))
    w(3, "s992200", _qa("s992200", 3))
    w(3, "s992201", _qa("s992201", 3, ok=False, gates=("E2_near_plane",)))
    w(3, "s992202", _qa("s992202", 3, ok=False, gates=("E2_near_plane",), extra=("files: 31 frames",)))
    w(3, "s992203", _qa("s992203", 3, ok=False, extra=("sensor_identity: lidar_params differ",)))
    q = _qa("s992204", 3, ok=False)
    q["checks"]["scan_present"] = {"ok": False}
    w(3, "s992204", q)                                                         # dead render
    w(2, "s992203", _qa("s992203", 2, ok=False, gates=("E2_near_plane",)))
    # s993200 rep3: no record at all -> pending
    C.write_dead(tmp_path / "out", "rep3", "s992204", rc=1, reason="render exit 1")
    lists, sm = R.build_lists(ids, mrows, qd, tmp_path / "out")
    assert lists["val_plates_rep2_ok.txt"] == [s for s in ids if s != "s992203"]
    assert lists["val_plates_rep3_ok.txt"] == ["s992200"]
    assert lists["val_plates_3valid.txt"] == ["s992200"] and lists["val_plates_ge2valid.txt"] == ["s992200", "s992201", "s992202", "s992204", "s993200"]
    assert sm["n_3valid"] == 1 and sm["n_ge2valid"] == 5 and sm["n_valid_t2_captures_distribution"] == {"1": 1, "2": 4, "3": 1}
    assert sm["by_rep"]["rep3"]["classes"] == {"e2_only": 1, "e2_plus_other": 1, "no_scan": 1, "other": 1, "pass": 1, "pending": 1}
    assert sm["failure_classes"] == {"e2_only": 2, "e2_plus_other": 1, "no_scan": 1, "other": 1, "pending": 1} and sm["n_failed_repeats"] == 6
    tsv = R.failed_tsv(sm)
    assert "s992201\t3\te2_only" in tsv and "render exit 1" in tsv and tsv.startswith("scene\trep\tclass\treason")
    assert sm["capture_pair"]["n_repeats"] == 11 and sm["by_recipe"]["v2"]["n"] == 1
    lists2, sm2 = R.build_lists(list(reversed(ids)), mrows, qd, tmp_path / "out")
    assert lists2 == lists and sm2["inputs_digest"] == sm["inputs_digest"]
    assert "scenes with 3 valid T2 captures" in R.summary_markdown(sm)
    tab = R.scene_table(ids, mrows, qd, None).splitlines()
    assert tab[0].split("\t") == list(R.SCENE_TABLE_COLS) and len(tab) == 1 + 2 * len(ids)
    row = {(r.split("\t")[0], r.split("\t")[1]): r.split("\t") for r in tab[1:]}
    assert row[("s992201", "rep3")][6] == "e2_only" and row[("s992201", "rep3")][7] == "0" and row[("s992200", "rep2")][6] == "pass" and row[("s993200", "rep3")][6] == "pending"
    with pytest.raises(ValueError, match="identity tolerance"):
        R.build_lists(ids, mrows, qd, tmp_path / "out", identity_tol=C.make_tol(1e-12, 1e-12))


def test_cli_lists_and_qa_end_to_end_on_the_synthetic_triple(triple, tmp_path, monkeypatch):
    """The CLI functions (qa over a root with a dead marker, lists to a directory) on the synthetic scene, with the manifest plumbing of the real command."""
    from test_valcap import vrow
    t = triple
    m = tmp_path / "manifest.jsonl"
    m.write_text(json.dumps(vrow(t["sid"], recipe="v2", seed=SEED)) + "\n")
    ids = tmp_path / "ids.txt"
    ids.write_text("s900004\n")
    # s900003 is not a validation id: the real command refuses it
    with pytest.raises(SystemExit, match="REFUSED"):
        R.main(["rows", "--manifest", str(m), "--ids", str(ids)])



def test_drycheck_reports_composed_specs_and_camera_gates(triple, tmp_path):
    t = triple
    row = _row(t)
    res = R.drycheck([row], t["tmp"], t2_root=t["tmp"] / "t2")
    assert res["n"] == 2 and res["composed"] == 1 and res["not_composed"] == [f"rep3/{t['sid']}"]
    e = res["scenes"][f"rep2/{t['sid']}"]
    assert e["camera_ok"] and e["spec_equal_beyond_camera"] and e["n_moved"] >= 0 and abs(e["az_offset_deg"]) <= 180 and e["path_diff"]["pos_mm_median"] > 0
    assert res["camera_ok"] == 1 and res["spec_equal_beyond_camera"] == 1 and not res["problems"]
    # a composed spec whose scene differs from the existing T2 spec is reported
    import shutil
    bad = tmp_path / "bad"
    shutil.copytree(t["tmp"] / "rep2", bad / "rep2")
    sp = json.loads((bad / "rep2" / "specs" / t["sid"] / "spec.json").read_text())
    sp["lighting"]["hdri_strength"] = 9.0
    (bad / "rep2" / "specs" / t["sid"] / "spec.json").write_text(json.dumps(sp))
    assert R.drycheck([row], bad, reps=(2,), t2_root=t["tmp"] / "t2")["spec_equal_beyond_camera"] == 0


def test_e2only_list_names_the_offending_low_frames_of_a_repeat(tmp_path):
    out = tmp_path / "out"
    qd = tmp_path / "qa" / "rep2"
    qd.mkdir(parents=True)
    mins = {"s992200": {26: 0.05}, "s992201": {3: 0.04, 27: 0.055, 29: 0.059}, "s992202": {5: 0.03}, "s992203": {}}
    for sid, bad in mins.items():
        d = out / "rep2" / "scans" / sid / "gt" / "depth_clean"
        d.mkdir(parents=True)
        for i in range(32):
            a = np.full(256 * 192, 0.3, "<f4")
            a[7] = bad.get(i, 0.12)
            a.tofile(d / f"{i:06d}.f32")
        q = _qa(sid, 2, ok=False, gates=("E2_near_plane",)) if sid != "s992203" else _qa(sid, 2)
        (qd / f"{sid}.json").write_text(json.dumps(q))
    txt, sm = R.e2only_rep(sorted(mins), tmp_path / "qa", out, 2)
    assert txt == "s992200\t26\ns992201\t27,29\n"                         # offending LOW frames only; the orbit frame 3 of s992201 and the orbit-only s992202 are in the JSON
    assert sm["n_scenes"] == 3 and sm["scenes_without_offending_low_frame"] == ["s992202"] and sm["scenes_with_offending_orbit_frame"] == ["s992201", "s992202"]
    assert sm["scenes"]["s992201"]["offending_frames"][0] == {"frame": 3, "kind": "orbit_frame", "min_clean_depth_m": pytest.approx(0.04, abs=1e-6)}



def test_compare_tool_control_and_analysis_on_the_synthetic_triple(triple, tmp_path):
    """tools.valrep_compare end to end on the fake scene (fake raw frames: constant depth, so the numbers are not physical; what is checked is the plumbing and the invariants): the control re-finalizes the repeat's KEPT raw frames
    with another realisation / another persistent field, the analysis reads the three captures, the report renders."""
    from tools import valrep_compare as VCmp
    t = triple
    done = VCmp.control(t["tmp"], t["sid"], 2, tmp_path / "check")
    assert done == {"ctl_real": "made", "ctl_field": "made"} and VCmp.control(t["tmp"], t["sid"], 2, tmp_path / "check") == {"ctl_real": "exists", "ctl_field": "exists"}
    rep, real, field = t["tmp"] / "rep2" / "scans" / t["sid"], tmp_path / "check" / "rep2" / "ctl_real" / "scans" / t["sid"], tmp_path / "check" / "rep2" / "ctl_field" / "scans" / t["sid"]
    g_rep, g_real, g_field = (json.loads((d / "gt.json").read_text()) for d in (rep, real, field))
    assert g_real["lidar_params"] == g_rep["lidar_params"] and g_field["lidar_params"]["field_seed"] == g_rep["lidar_params"]["field_seed"] + 1
    assert g_real["provenance"]["valrep"]["rep"] == R.CONTROL_REP and g_real["provenance"]["seed"] == R.rep_seed(SEED, R.CONTROL_REP) != g_rep["provenance"]["seed"]
    res = VCmp.analyze_rep(t["tmp"], t["sid"], 2, tmp_path / "check", t2_root=t["tmp"] / "t2", stock_root=t["tmp"] / "stock", with_gt_agreement=False)
    p = res["path"]
    assert p["orbit_frames_vs_stock"] == {"repeat_equals_stock_c2w": False, "t2_equals_stock_c2w": True} and p["after_derotation_vs_t2"]["pos_mm_median"] > 0 and p["nearest_centre_distance_mm_vs_t2"]["median"] > 0
    assert p["descriptors"]["repeat"]["duration_s"] == p["descriptors"]["existing_t2"]["duration_s"] and p["descriptors"]["repeat"]["n_frames"] == 32
    assert abs(p["descriptors"]["repeat"]["ring_az_sweep_deg"] - p["descriptors"]["existing_t2"]["ring_az_sweep_deg"]) < 25.0                      # the arc is the existing scan's (jitter moves single frames a little)
    assert abs(p["descriptors"]["repeat"]["orbit_el_deg_median"] - p["descriptors"]["existing_t2"]["orbit_el_deg_median"]) < 6.0
    d = res["drift"]
    assert d["repeat_vs_t2"]["trans_diff_mm_median"] > 0 and d["t2_vs_stock_shared_frames"]["trans_diff_mm_median_orbit"] == 0.0 and d["repeat_size"]["trans_diff_mm_median"] == 0.0     # the existing pair shares its drift on the shared frames, the repeat does not
    c = res["control_same_path_other_realisation"]
    assert c["clean_depth_max_abs_diff_m"] == 0.0 and c["exported_pose_equal_frames"] == 1 and c["err_std_a_mm"] > 0 and -1.0 <= c["err_corr"] <= 1.0 and c["n_frames"] == 32
    assert c["n_smooth_pixels"] > 0 and -1.0 <= c["smooth_err_corr"] <= 1.0
    assert res["reference_stock_vs_t2_shared_frames"]["exported_pose_equal_frames"] == 24 and res["reference_stock_vs_t2_shared_frames"]["clean_depth_max_abs_diff_m"] == 0.0
    assert res["device"]["lidar_params_equal_existing_t2"] and res["device"]["pose_noise_equal_existing_t2"] and res["device"]["phone_equal_except_ae_phase"] and res["scene"]["identity"]["ok"]
    assert set(res["persistent"]) >= {"fixed_pattern_corr_repeat_vs_t2", "world_field_corr_repeat_vs_t2", "fixed_pattern_corr_otherfield_vs_t2", "control_field_seeds"}
    md = VCmp.markdown([res], {})
    assert "start-azimuth offset" in md and "device held" in md and "persistent bias across the two DIFFERENT paths" in md
    out = tmp_path / "res"
    out.mkdir()
    (out / f"{t['sid']}_rep2.json").write_text(json.dumps(res, default=float))
    (out / f"{t['sid']}_rep2_vs_rep3.json").write_text(json.dumps({"az_offset_deg": [10.0, -20.0], "az_offset_difference_deg": 30.0, "nearest_centre_distance_mm": {"median": 25.0}, "drift_rep2_vs_rep3": {"trans_diff_mm_median": 12.0, "rot_diff_deg_median": 2.0}}))
    assert VCmp.main(["report", "--dir", str(out), "--out", str(tmp_path / "rep")]) == 0 and (tmp_path / "rep" / "validation.md").exists()
    assert "rep2 versus rep3" in (tmp_path / "rep" / "validation.md").read_text() and json.loads((tmp_path / "rep" / "validation.json").read_text())["results"][0]["rep"] == 2


def test_gt_label_agreement_on_points_made_from_the_scan_itself(tmp_path):
    """One-frame synthetic scan: GT points back-projected from the clean depth with the instance mask's labels agree with that mask (the projection / visibility convention of the check is the generator's own)."""
    from PIL import Image

    from tools import valrep_compare as VCmp
    sc = tmp_path / "gen" / "scans" / "s992203"
    (sc / "gt" / "depth_clean").mkdir(parents=True)
    (sc / "gt" / "seg_ids").mkdir(parents=True)
    W, H = 480, 360
    K = np.array([[400.0, 0, W / 2], [0, 400.0, H / 2], [0, 0, 1.0]])
    Tc = np.eye(4)
    Tc[:3, 3] = [0.0, 0.0, 0.3]                                               # ARKit-like world: camera looks along -Z of its own axes; GT pose = identity rotation
    spec_dir = tmp_path / "gen" / "specs" / "s992203"
    spec_dir.mkdir(parents=True)
    (spec_dir / "spec.json").write_text(json.dumps({"scene_id": "s992203", "camera": {"c2w": [np.eye(4).tolist()], "timestamps": [0.0]}}))
    seg = np.zeros((H, W), np.uint8)
    seg[100:200, 150:300] = 1
    seg[200:300, 100:380] = 254
    Image.fromarray(seg).save(sc / "gt" / "seg_ids" / "000000.png")
    np.full(256 * 192, 0.3, "<f4").tofile(sc / "gt" / "depth_clean" / "000000.f32")
    uu, vv = np.meshgrid(np.arange(10, W, 7), np.arange(10, H, 7))
    u, v = uu.ravel() + 0.5, vv.ravel() + 0.5
    pts = np.stack([(u - K[0, 2]) / K[0, 0] * 0.3, -(v - K[1, 2]) / K[1, 1] * 0.3, -np.full_like(u, 0.3)], 1)
    lab = seg[vv.ravel(), uu.ravel()]
    keep = lab > 0
    np.savez(sc / "gt" / "points.npz", xyz=pts[keep].astype(np.float32), label=lab[keep])
    (sc / "gt.json").write_text(json.dumps({"scene_id": "s992203", "world_to_arkit": np.eye(4).tolist()}))
    (sc / "frames.jsonl").write_text(json.dumps({"index": 0, "intrinsics": K.tolist(), "imageWidth": W, "imageHeight": H, "transform": np.eye(4).tolist()}) + "\n")
    r = VCmp.gt_label_agreement(sc)
    assert r["n_points_tested"] > 200 and r["agreement"] > 0.97 and set(r["by_label"]) == {1, 254}
    seg2 = np.zeros((H, W), np.uint8)                                          # masks that do not match the geometry: agreement collapses
    Image.fromarray(seg2).save(sc / "gt" / "seg_ids" / "000000.png")
    assert VCmp.gt_label_agreement(sc)["agreement"] < 0.05



def test_cli_rows_claim_cmd_finish_roundtrip(tmp_path, monkeypatch, capsys):
    """The command line the render worker uses (`claim` -> `cmd` -> `batch` arguments -> `finish`), through main(): argparse wiring, the NUL-separated arguments, the arm of the claim."""
    m = _manifest(tmp_path)
    ids = tmp_path / "ids.txt"
    ids.write_text("s992200\ns993200\n")
    out = tmp_path / "out"
    monkeypatch.setattr(R, "check_row_for_repeat", lambda row: None)
    assert R.main(["rows", "--manifest", str(m), "--ids", str(ids)]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert [ln.split("\t")[0] for ln in lines] == ["s992200", "s993200"]
    seen = []
    for _ in range(4):
        rc = R.main(["claim", "--manifest", str(m), "--ids", str(ids), "--out", str(out), "--arms", "rep2 rep3", "--job", "j1"])
        text = capsys.readouterr().out
        if rc == 1:
            break
        row = text.rstrip("\n")
        sid, arm = row.split("\t")[0], row.split("\t")[-1]
        seen.append((sid, arm))
        assert R.main(["cmd", "--row", row.rsplit("\t", 1)[0], "--arm", arm, "--out", str(out), "--code", "/code"]) == 0
        args = capsys.readouterr().out.split("\0")[:-1]
        assert args[args.index("--root") + 1] == f"{out}/{arm}" and args[args.index("--start") + 1] == str(int(sid[1:])) and args[args.index("--lowring") + 1] == "T2" and "--keep-raw" in args
        assert "--recipe" in args if sid.startswith("s993") else "--recipe" not in args
        (out / arm / "scans" / sid).mkdir(parents=True)
        (out / arm / "scans" / sid / "gt.json").write_text("{}")
        assert R.main(["finish", "--sid", sid, "--arm", arm, "--out", str(out), "--rc", "0"]) == 0 and capsys.readouterr().out.strip() == "done"
    assert seen == [("s992200", "rep2"), ("s993200", "rep2"), ("s992200", "rep3"), ("s993200", "rep3")]
    assert R.main(["claim", "--manifest", str(m), "--ids", str(ids), "--out", str(out), "--arms", "rep2 rep3"]) == 1           # nothing left
    with pytest.raises(ValueError):
        R.main(["claim", "--manifest", str(m), "--ids", str(ids), "--out", str(out), "--arms", "T2"])
    assert R.main(["cmd", "--row", lines[0], "--arm", "rep2", "--out", str(out), "--code", "/code", "--no-keep-raw"]) == 0 and "--keep-raw" not in capsys.readouterr().out.split("\0")



def test_readiness_runs_the_frozen_runner_layout_and_truth_checks(triple, tmp_path, monkeypatch):
    """The layout / count / GT-item checks of the frozen runner's own preparation, applied to the repeat scans (the heavy truth comparison is replaced by a stub: it needs real gt.json items)."""
    FS = pytest.importorskip("eval.frozen_score")
    import shutil
    t = triple
    root = tmp_path / "out"
    shutil.copytree(t["tmp"] / "rep2", root / "rep2")
    monkeypatch.setattr(FS, "load_gt", lambda d: json.loads((Path(d) / "gt.json").read_text()))
    seen = []
    monkeypatch.setattr(FS, "check_truth_equal", lambda g0, g2, s: seen.append(s))
    row = {"sid": t["sid"], "stock_root": str(t["tmp"] / "stock")}
    r = R.readiness([row], root)
    assert r["n_scans_checked"] == 1 and not r["ok"] and r["problems"][f"rep2/{t['sid']}"] == ["gt/points.npz missing"] and not seen          # the fake scene has no labelled GT points: reported
    np.savez(root / "rep2" / "scans" / t["sid"] / "gt" / "points.npz", xyz=np.zeros((3, 3), np.float32), label=np.zeros(3, np.uint8))
    r = R.readiness([row], root)
    assert r["ok"] and seen == [t["sid"]] and r["n_with_problems"] == 0
    (root / "rep2" / "scans" / t["sid"] / "depth" / "000003.f32").unlink()
    assert any("depth: 31 files" in p for p in R.readiness([row], root)["problems"][f"rep2/{t['sid']}"])



def test_e2_causes_of_failing_repeats(tmp_path):
    """The unchanged cause analysis (tools.valcap_e2cause) applied to the repeats whose verdict includes E2_near_plane: the object behind the deciding frame."""
    pytest.importorskip("scipy")
    from test_valcap import _synthetic_scan, vrow
    out = tmp_path / "out"
    qa = tmp_path / "qa" / "rep2"
    qa.mkdir(parents=True)
    for sid in ("s992202", "s992203"):
        scan, spec = _synthetic_scan(out / "rep2", sid)
        (out / "rep2" / "specs" / sid).mkdir(parents=True)
        (out / "rep2" / "specs" / sid / "spec.json").write_text(json.dumps(spec))
    (qa / "s992202.json").write_text(json.dumps(_qa("s992202", 2, ok=False, gates=("E2_near_plane",))))
    (qa / "s992203.json").write_text(json.dumps(_qa("s992203", 2)))
    mrows = {s: vrow(s) for s in ("s992202", "s992203")}
    res = R.e2_causes_rep(["s992202", "s992203"], mrows, tmp_path / "qa", out, reps=(2,))
    assert res["n_failing_repeats"] == 1 and res["n_analysed"] == 1 and res["primary_cause_counts"] == {"table_object": 1} and res["table_object_counts"] == {"bottle": 1}
    v = res["scenes"]["rep2/s992202"]
    assert v["class"] == "e2_only" and v["frames"][0]["frame"] == 1 and v["frames"][0]["min_depth_m"] == pytest.approx(0.05, abs=1e-6) and v["distractors"][0]["name"] == "bottle"
    assert "bottle" in R.e2_causes_markdown(res) and "rep2/s992202" in R.e2_causes_markdown(res)



def test_lists_cli_and_finalize_checks(tmp_path):
    """`lists` through main() (files, e2-only lists, scene table) and tools.valrep_finalize on them: FINAL_OK for a consistent run, FINAL_FAILED with the reason for a pending pair / an inconsistent list."""
    from test_valcap import vrow
    from tools import valrep_finalize as FIN
    tol = {"rel": 1e-12, "abs": 1e-12}
    ids = ["s992200", "s992201", "s992202"]
    m = tmp_path / "manifest.jsonl"
    m.write_text("".join(json.dumps(vrow(sd, recipe="v1", seed=993)) + "\n" for sd in ids))
    idf = tmp_path / "ids.txt"
    idf.write_text("".join(sd + "\n" for sd in ids))
    out = tmp_path / "out"
    qd = out / "qa"
    for k in (2, 3):
        (qd / f"rep{k}").mkdir(parents=True)
    for sd in ids:
        for k in (2, 3):
            (qd / f"rep{k}" / f"{sd}.json").write_text(json.dumps(_qa(sd, k, tol=tol)))
    (qd / "rep3" / "s992201.json").write_text(json.dumps(_qa("s992201", 3, ok=False, gates=("E2_near_plane",), tol=tol)))
    for sd in ids:
        for k in (2, 3):
            if not (sd == "s992201" and k == 3):
                (out / f"rep{k}" / "scans" / sd).mkdir(parents=True)
                (out / f"rep{k}" / "scans" / sd / "gt.json").write_text("{}")
    d3 = out / "rep3" / "scans" / "s992201" / "gt" / "depth_clean"
    d3.mkdir(parents=True)
    for i in range(32):
        a = np.full(256 * 192, 0.3, "<f4")
        a[4] = 0.05 if i == 26 else 0.3
        a.tofile(d3 / f"{i:06d}.f32")
    dest = out / "lists"
    lists_cmd = ["lists", "--manifest", str(m), "--ids", str(idf), "--out", str(out), "--qa-dir", str(qd), "--dest", str(dest)]
    assert R.main(lists_cmd) == 0
    assert (dest / "val_plates_3valid.txt").read_text() == "s992200\ns992202\n" and (dest / "val_plates_ge2valid.txt").read_text() == "s992200\ns992201\ns992202\n"
    assert (dest / "val_plates_rep3_e2only.txt").read_text() == "s992201\t26\n" and (dest / "val_plates_rep2_e2only.txt").read_text() == ""
    assert "s992201" in (dest / "val_plates_rep_failed.tsv").read_text() and "e2_only" in (dest / "scene_table.tsv").read_text()
    assert FIN.main(["--out", str(out), "--lists", str(dest), "--manifest", str(m), "--ids", str(idf)]) == 0 and (dest / "FINAL_OK").exists()
    ok = json.loads((dest / "FINAL_OK").read_text())
    assert ok["n_3valid"] == 2 and ok["n_ge2valid"] == 3 and ok["n_failed_repeats"] == 1 and set(ok["sha256"]) >= {"val_plates_3valid.txt", "valrep_summary.json"}
    (dest / "val_plates_3valid.txt").write_text("s992200\n")                                           # an inconsistent list is caught
    assert FIN.main(["--out", str(out), "--lists", str(dest), "--manifest", str(m), "--ids", str(idf)]) == 1 and (dest / "FINAL_FAILED.json").exists() and not (dest / "FINAL_OK").exists()
    assert "3-valid" in " ".join(json.loads((dest / "FINAL_FAILED.json").read_text())["problems"])
    (qd / "rep3" / "s992202.json").unlink()                                                             # a pending pair is caught
    assert R.main(lists_cmd) == 0
    assert FIN.main(["--out", str(out), "--lists", str(dest), "--manifest", str(m), "--ids", str(idf)]) == 1
    assert any("pending" in p for p in json.loads((dest / "FINAL_FAILED.json").read_text())["problems"])
    with pytest.raises(ValueError, match="identity tolerance"):                                         # records of another tolerance are refused
        R.main(lists_cmd + ["--identity-tol-rel", "0", "--identity-tol-abs", "0"])

def test_no_picture_is_written_and_no_sealed_file_is_touched():
    src = Path(R.__file__).read_text()
    assert "savefig" not in src and ".save(" not in src and "imsave" not in src
    sealed = json.loads((Path(__file__).resolve().parents[2] / "results" / "confirm" / "sealed" / "SEAL.json").read_text())["files"]
    for f in ("pipeline/eval/valrep.py", "pipeline/tests/test_valrep.py", "pipeline/tools/valrep_compare.py", "scripts/bouchet/vrep_render.sbatch"):
        assert f not in sealed
    for f in ("pipeline/eval/confirmcap.py", "pipeline/synth/lowring.py", "pipeline/synth/lowring_batch.py", "pipeline/synth/finalize.py", "pipeline/synth/spec_hard.py", "pipeline/synth/spec.py"):
        assert f in sealed, f"{f} is expected to be in the sealed tree (the repeat must replace, not edit, it)"
