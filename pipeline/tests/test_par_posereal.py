"""Tests of the posereal generator, variant builder, gate G1, run plan and run wrapper (docs/POSE_REALISTIC.md section 7; amendment A1).

Synthetic part: numpy only (needs synth.lidar for the library reference).  Real-data part: the stock scans / specs of the lowring study and the T2 arm metadata, skipped when the local copies are absent.
Run from pipeline/ with the repo root on PYTHONPATH (eval.sam3d_synth_drift imports pipeline.synth):   PYTHONPATH=<repo>:. python -m pytest tests/test_par_posereal.py
"""
import dataclasses
import json
import os
import time
from pathlib import Path

import numpy as np
import pytest

lidar = pytest.importorskip("synth.lidar")
PoseNoiseParams, perturb_poses = lidar.PoseNoiseParams, lidar.perturb_poses

from eval import par_posereal as PP                                    # noqa: E402
from eval import par_posereal_run as PR                                # noqa: E402

A = np.array([[1.0, 0, 0, 0.12], [0, 0, 1.0, -0.21], [0, -1.0, 0, 0.33], [0, 0, 0, 1.0]])    # world (z up) -> ARKit (y up) and a translation


def _true_poses(n, radius=0.35, phase=0.0):
    out = []
    for i in range(n):
        az = 2 * np.pi * i / n + phase
        el = np.radians(42 + 24 * np.sin(3 * az))
        c = radius * np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
        z = c / np.linalg.norm(c)
        x = np.cross([0, 0, 1.0], z)
        x /= np.linalg.norm(x)
        y = np.cross(z, x)
        T = np.eye(4)
        T[:3, :3] = np.stack([x, y, z], 1)
        T[:3, 3] = c
        out.append(T)
    return out


def _pn(**kw):
    base = dict(trans_step_m=0.0016, rot_step_deg=0.62, momentum=0.55, jump_p=0.05, jump_m=(0.005, 0.01))
    base.update(kw)
    return PoseNoiseParams(**base)


def _pn_json(pn):
    d = dataclasses.asdict(pn)
    d["jump_m"] = list(d["jump_m"])
    return d


def _row(i, T):
    return {"index": i, "timestamp": 1.5 * i, "trackingState": "normal", "intrinsics": [[1440.0, 0, 960.5], [0, 1440.0, 720.5], [0, 0, 1]], "transform": T.tolist(), "imageWidth": 1920,
            "imageHeight": 1440, "depthWidth": 256, "depthHeight": 192, "exposureDuration": 0.01, "exposureOffset": 0.0}


def _touch_frame_files(scan: Path, n: int):
    for sub, ext in PP.FRAME_SUBS:
        (scan / sub).mkdir(parents=True, exist_ok=True)
        for i in range(n):
            (scan / sub / f"{i:06d}.{ext}").write_bytes(b"x")
    (scan / "gt" / "points.npz").write_bytes(b"x")
    (scan / "gt" / "masks" / "instances.json").write_text("{}")
    (scan / "meta.json").write_text(json.dumps({"savedFrames": n}))


def make_arm(root, arm, sid="s999001", n=24, seed=7, pn=None, phase=0.0):
    """<root>/<arm>/{scans,specs}/<sid> in the lowring layout; the exported poses are what synth.finalize writes (world_to_arkit @ perturb_poses(true, rng([seed, scene number, 7]), pn))."""
    pn = pn or _pn()
    root = Path(root)
    true = _true_poses(n, phase=phase)
    sd, spd = root / arm / "scans" / sid, root / arm / "specs" / sid
    spd.mkdir(parents=True)
    sd.mkdir(parents=True)
    (spd / "spec.json").write_text(json.dumps({"scene_id": sid, "camera": {"c2w": [t.tolist() for t in true], "timestamps": [1.7 * i for i in range(n)]}, "world_to_arkit": A.tolist()}))
    exp = [A @ T for T in perturb_poses(true, np.random.default_rng([seed, int(sid.lstrip("s")), 7]), pn)]
    gt = {"scene_id": sid, "world_to_arkit": A.tolist(), "pose_noise": _pn_json(pn), "provenance": {"seed": seed}, "table_plane_arkit": {"normal": [0.0, 1.0, 0.0], "point": (A @ np.array([0, 0, 0, 1.0]))[:3].tolist()}}
    (sd / "gt.json").write_text(json.dumps(gt))
    (sd / "frames.jsonl").write_text("".join(json.dumps(_row(i, exp[i])) + "\n" for i in range(n)))
    _touch_frame_files(sd, n)
    return sd, true, exp


def make_subset(root, parent_arm="T6", arm="T6s", sid="s999001"):
    """The T6s layout of eval.lowring_subset: rows i % 4 != 3 of the parent renumbered, gt_frame_map / views_subset in gt.json, specs/<sid> a symlink to the parent's."""
    root = Path(root)
    par = root / parent_arm / "scans" / sid
    rows = [json.loads(ln) for ln in (par / "frames.jsonl").read_text().splitlines() if ln.strip()]
    idx = [i for i in range(len(rows)) if i % 4 != 3]
    sd = root / arm / "scans" / sid
    sd.mkdir(parents=True)
    (root / arm / "specs").mkdir(exist_ok=True)
    (root / arm / "specs" / sid).symlink_to((root / parent_arm / "specs" / sid).resolve())
    gt = json.loads((par / "gt.json").read_text())
    ds = dict(gt.get("depth_sensor") or {})
    ds.setdefault("source_scan", str(par))
    gt["depth_sensor"] = ds
    gt["gt_frame_map"] = idx
    gt["views_subset"] = {"n": len(idx), "rule": "t6s", "from": str(par), "indices": idx}
    (sd / "gt.json").write_text(json.dumps(gt))
    (sd / "frames.jsonl").write_text("".join(json.dumps(dict(rows[i], index=k)) + "\n" for k, i in enumerate(idx)))
    _touch_frame_files(sd, len(idx))
    return sd, idx


def PE_A2C():
    import eval.posefix_poseerr as PEm
    return PEm.ARKIT_TO_CV


def _walk_poses(true, key, pn, **kw):
    D, info = PP.drift_walk(len(true), np.random.default_rng(key), pn, **kw)
    return np.array([A @ (D[i] @ true[i]) for i in range(len(true))]), info


def _lib(true, key, pn):
    return np.array([A @ T for T in perturb_poses(true, np.random.default_rng(key), pn)])


# ------------------------------------------------------------------------------------------------------------- identity with the library
@pytest.mark.parametrize("n", [24, 32, 64])
@pytest.mark.parametrize("seed", [0, 5])
def test_stock_parameters_reproduce_perturb_poses_to_1e12(n, seed):
    pn = _pn(jump_p=0.15)
    true = _true_poses(n)
    key = [seed, 902004, 7]
    got, info = _walk_poses(true, key, pn)
    want = _lib(true, key, pn)
    assert np.abs(got - want).max() < 1e-12
    assert len(info["jumps"]) == len(info["stock_jump_frames"])         # at stock every stock jump is applied
    if n == 64 and seed == 0:
        assert len(info["jumps"]) > 0, "the jump branch must be exercised"


def test_disabled_pose_noise_returns_the_true_poses():
    true = _true_poses(10)
    D, info = PP.drift_walk(10, np.random.default_rng(1), _pn(enabled=False), rho=0.5)
    assert np.array_equal(D, np.tile(np.eye(4), (10, 1, 1))) and not info["jumps"]
    assert np.abs(np.array([A @ (D[i] @ true[i]) for i in range(10)]) - _lib(true, [1, 2, 7], _pn(enabled=False))).max() == 0


@pytest.mark.parametrize("n", [24, 64])
def test_rho_half_equals_library_with_halved_rotation_step(n):
    pn = _pn(jump_p=0.15)
    true = _true_poses(n)
    key = [3, 902008, 7]
    got, _ = _walk_poses(true, key, pn, rho=0.5)
    want = _lib(true, key, dataclasses.replace(pn, rot_step_deg=pn.rot_step_deg * 0.5))
    assert np.abs(got - want).max() < 1e-12


def test_scales_equal_library_with_scaled_parameters_without_jumps():
    """tau x lam on the translation steps, rho x lam on the rotation steps; with no jumps there is no discrete thinning, so the library with scaled steps is the reference."""
    pn = _pn(jump_p=0.0)
    true = _true_poses(48)
    key = [4, 902012, 7]
    rho, tau, lam, kap = 0.5, 0.8, float(np.sqrt(24 / 48)), 0.7
    got, _ = _walk_poses(true, key, pn, rho=rho, tau=tau, lam=lam, kappa=kap)
    want = _lib(true, key, dataclasses.replace(pn, trans_step_m=pn.trans_step_m * tau * lam * kap, rot_step_deg=pn.rot_step_deg * rho * lam * kap))
    assert np.abs(got - want).max() < 1e-12


def test_growth_factors_against_tdsim_views(tmp_path):
    """G_fix = the `_resc` rule of eval.tdsim_views: steps x sqrt(24 / N), jump probability x 24 / N.  Compared with exported_rows(scale) on a scan: exactly when there are no jumps, and up to the first
    frame at which the stock process has a jump that the thinned one drops (the library does not draw that jump, so its stream is one jump behind from there on)."""
    tv = pytest.importorskip("eval.tdsim_views")
    for n in (24, 32, 64):
        assert PP.growth_factor("fix", n) == float(np.sqrt(24 / n)) and PP.growth_factor("time", n) == 1.0
        assert abs(PP.growth_factor("fix", n) ** 2 - 24 / n) < 1e-15
    for tag, jump_p in (("a", 0.0), ("b", 0.12)):
        root = tmp_path / tag
        sd, true, _ = make_arm(root, "T6", n=64, seed=11, pn=_pn(jump_p=jump_p))
        inp = PP.load_inputs(sd)
        lam = PP.growth_factor("fix", 64)
        ref = np.array(tv.exported_rows(sd, root / "T6", lam), float)
        got, info = PP.make_poses(inp, PP.Cond("x", "gen", 0, growth="fix"))
        stock, applied = info["stock_jump_frames"], {j["frame"] for j in info["jumps"]}
        first_drop = next((f for f in stock if f not in applied), len(true))
        assert np.abs(got[:first_drop + 1] - ref[:first_drop + 1]).max() < 1e-12
        if jump_p == 0.0:
            assert first_drop == len(true) and np.abs(got - ref).max() < 1e-12
        else:
            assert len(stock) > len(applied) >= 0 and first_drop < len(true)


def test_thinned_jumps_are_a_subset_of_the_stock_jumps():
    pn = _pn(jump_p=0.3)
    true = _true_poses(64)
    strict = False
    for seed in range(8):
        key = [seed, 902016, 7]
        _, s_stock = _walk_poses(true, key, pn)
        _, s_thin = _walk_poses(true, key, pn, lam=PP.growth_factor("fix", 64))
        assert s_thin["stock_jump_frames"] == s_stock["stock_jump_frames"]             # the stream stays aligned
        stock = {j["frame"]: j["vec_m"] for j in s_stock["jumps"]}
        thin = {j["frame"]: j["vec_m"] for j in s_thin["jumps"]}
        assert set(thin) <= set(stock) and all(thin[f] == stock[f] for f in thin)       # same frames, same vectors
        strict |= len(thin) < len(stock)
    assert strict, "at 24 / 64 of the stock rate some seed must drop a jump"
    # kappa scales the magnitude of the retained jumps
    _, s_half = _walk_poses(true, [0, 902016, 7], pn, kappa=0.5)
    _, s_one = _walk_poses(true, [0, 902016, 7], pn)
    assert np.allclose([j["vec_m"] for j in s_half["jumps"]], 0.5 * np.array([j["vec_m"] for j in s_one["jumps"]]), atol=1e-15, rtol=0)


def test_replicate_streams():
    assert PP.stream_key(902, 902004, 0) == [902, 902004, 7] and PP.stream_key(902, 902004, 2) == [902, 902004, 7, 2]
    pn, true = _pn(), _true_poses(24)
    r0, _ = _walk_poses(true, PP.stream_key(1, 5, 0), pn)
    r1, _ = _walk_poses(true, PP.stream_key(1, 5, 1), pn)
    assert np.abs(r0 - r1).max() > 1e-4 and np.array_equal(r0, _walk_poses(true, PP.stream_key(1, 5, 0), pn)[0])


# ------------------------------------------------------------------------------------------------------------- scan level: kappa 0, gates, subset, anchor
def test_kappa_zero_is_the_spec_gt_exactly_and_gate_g1_passes(tmp_path):
    sd, true, exp = make_arm(tmp_path, "T2", n=32, pn=_pn(jump_p=0.1))
    inp = PP.load_inputs(sd)
    E0, _ = PP.make_poses(inp, PP.ZERO)
    from eval.gsr_common import spec_gt_poses
    assert np.array_equal(E0, spec_gt_poses(sd)) and np.array_equal(E0, np.array([A @ t for t in true]))
    E, _ = PP.make_poses(inp, PP.STOCK)
    assert np.abs(E - np.array(exp)).max() < 1e-12
    rec = PP.check_scan(sd, tmp_path)
    assert rec["ok"] and rec["dev_stock"] < 1e-12 and rec["dev_kappa0"] == 0.0 and rec["N"] == 32 and rec["recipe"] is None and rec["missing_files"] == 0


def test_gate_g1_detects_a_scan_that_is_not_the_stock_walk(tmp_path):
    sd, _, exp = make_arm(tmp_path, "T2", n=24)
    rows = [json.loads(ln) for ln in (sd / "frames.jsonl").read_text().splitlines() if ln.strip()]
    rows[5]["transform"][0][3] += 2e-9                                   # above the 1e-9 threshold
    (sd / "frames.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    rec = PP.check_scan(sd, tmp_path)
    assert not rec["ok"] and any("stock regeneration" in r for r in rec["reasons"])
    (sd / "frames.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows[:-1]))
    assert not PP.check_scan(sd, tmp_path)["ok"]                         # frame count differs from the spec
    os.remove(sd / "rgb" / "000003.jpg")
    (sd / "frames.jsonl").write_text("".join(json.dumps(_row(i, np.array(exp[i]))) + "\n" for i in range(24)))
    rec = PP.check_scan(sd, tmp_path)
    assert not rec["ok"] and rec["missing_files"] == 1 and any("missing files" in r for r in rec["reasons"])


def test_recipe_in_the_spec_is_reported(tmp_path):
    sd, _, _ = make_arm(tmp_path, "T0", n=24)
    sp = sd.parent.parent / "specs" / sd.name / "spec.json"
    s = json.loads(sp.read_text())
    s["recipe"] = {"name": "v2", "flags": ["rot"]}
    sp.write_text(json.dumps(s))
    assert PP.check_scan(sd, tmp_path)["recipe"] == {"name": "v2", "flags": ["rot"]}


@pytest.mark.parametrize("tag", ["G", "RF", "R1", "R2", "RT", "K25", "K50", "RFk1", "RFk2", "RFlo", "RFhi"])
def test_t6s_poses_are_the_parents_at_the_kept_indices(tmp_path, tag):
    par, true, exp = make_arm(tmp_path, "T6", n=64, pn=_pn(jump_p=0.12))
    sub, idx = make_subset(tmp_path)
    assert idx == [i for i in range(64) if i % 4 != 3] and len(idx) == 48
    ip, isub = PP.load_inputs(par), PP.load_inputs(sub)
    assert isub.subset and isub.n == 64 and not ip.subset
    Ep, _ = PP.make_poses(ip, PP.CONDS[tag])
    Es, info = PP.make_poses(isub, PP.CONDS[tag])
    assert Es.shape == (48, 4, 4) and np.array_equal(Es, Ep[idx])
    if tag != "G":
        assert info["N"] == 64                                           # T6s inherits the factor of its parent T6
    rec = PP.check_scan(sub, tmp_path)
    assert rec["ok"] and rec["dev_parent"] < 1e-12 and rec["subset"] and rec["N"] == 64


def test_gen_variant_skip_is_content_based_not_a_label(tmp_path, monkeypatch):
    """A complete variant is kept only when its stored transforms equal the regenerated ones: a variant made by other code (the variant root is shared by every deploy) is rebuilt."""
    sd, true, exp = make_arm(tmp_path, "T2", n=32, pn=_pn(jump_p=0.1))
    inp = PP.load_inputs(sd)
    g1 = PP.g1_numbers(inp)
    var = tmp_path / "v"
    PP.gen_variant(inp, "T2", PP.CONDS["K25"], var, g1=g1)
    out = var / "T2__K25" / "scans" / sd.name
    before = (out / "frames.jsonl").read_text()
    orig = PP.drift_walk

    def shifted(*a, **k):                                                  # another generator: every camera 5 cm to the side
        D, info = orig(*a, **k)
        D = D.copy()
        D[:, 0, 3] += 0.05
        return D, info
    monkeypatch.setattr(PP, "drift_walk", shifted)
    PP.gen_variant(inp, "T2", PP.CONDS["K25"], var, g1=g1)
    assert (out / "frames.jsonl").read_text() != before
    monkeypatch.undo()
    PP.gen_variant(inp, "T2", PP.CONDS["K25"], var, g1=g1)
    assert (out / "frames.jsonl").read_text() == before


def test_gen_refuses_to_build_when_gate_g1_fails(tmp_path):
    sd, _, _ = make_arm(tmp_path, "T2", n=24)
    rows = [json.loads(ln) for ln in (sd / "frames.jsonl").read_text().splitlines() if ln.strip()]
    rows[3]["transform"][0][3] += 1e-6                                       # the scan is not the stock walk any more
    (sd / "frames.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    inp = PP.load_inputs(sd)
    with pytest.raises(RuntimeError, match="gate G1 failed"):
        PP.gen_variant(inp, "T2", PP.CONDS["RF"], tmp_path / "v")
    assert not (tmp_path / "v").exists()
    assert PP.main(["gen", "--arms", "T2", "--scene", sd.name, "--orig-root", str(tmp_path), "--out", str(tmp_path / "v")]) == 1 and not (tmp_path / "v").exists()


def test_recipe_flags_that_rescale_the_pose_noise_fail_g1_other_flags_do_not(tmp_path):
    sd, _, _ = make_arm(tmp_path, "T0", n=24)
    sp = sd.parent.parent / "specs" / sd.name / "spec.json"
    s = json.loads(sp.read_text())
    for flags, ok in ((["fx", "colour"], True), (["rot"], False), (["traj", "fx"], False)):
        s["recipe"] = {"name": "custom", "flags": flags}
        sp.write_text(json.dumps(s))
        rec = PP.check_scan(sd, tmp_path)
        assert rec["ok"] is ok and rec["recipe"]["flags"] == flags and (ok or any("recipe flags" in r for r in rec["reasons"]))


def test_subset_without_a_findable_parent_fails_g1(tmp_path):
    par, true, exp = make_arm(tmp_path, "T6", n=64)
    sub, idx = make_subset(tmp_path)
    gt = json.loads((sub / "gt.json").read_text())
    gt["views_subset"]["from"] = str(tmp_path / "nowhere")
    (sub / "gt.json").write_text(json.dumps(gt))
    assert PP.check_scan(sub, tmp_path)["ok"]                                # the fallback <orig root>/T6/scans/<scene> still finds it
    os.remove(par / "frames.jsonl")
    rec = PP.check_scan(sub, tmp_path)
    assert not rec["ok"] and any("parent scan was not found" in r for r in rec["reasons"])


def test_check_cli_writes_its_report_even_when_a_scan_cannot_be_loaded(tmp_path):
    root = tmp_path / "arms"
    make_arm(root, "T0", n=24)
    (root / "T0" / "specs" / "s999001" / "spec.json").unlink()
    (tmp_path / "scenes.txt").write_text("s999001\n")
    rc = PP.main(["check", "--arms", "T0", "--orig-root", str(root), "--scenes", str(tmp_path / "scenes.txt"), "--out", str(tmp_path / "g1.json")])
    rep = json.loads((tmp_path / "g1.json").read_text())
    assert rc == 1 and not rep["ok"] and rep["n_failed"] == 1 and rep["frames_per_arm"] == {"T0": []}


def test_conditions_arithmetic_on_a_scan(tmp_path):
    """RF = rho 0.5, G_fix, anchor; R1 = rho 0.5, G_time, no anchor (== library with rot x 0.5 at N = 24); K50 halves rho, tau and the jump magnitude on the stock law; replicates differ."""
    sd, true, exp = make_arm(tmp_path, "T0", n=24, pn=_pn(jump_p=0.2))
    inp = PP.load_inputs(sd)
    r1, _ = PP.make_poses(inp, PP.CONDS["R1"])
    assert np.abs(r1 - _lib(true, [7, 999001, 7], dataclasses.replace(inp.pn, rot_step_deg=inp.pn.rot_step_deg * 0.5))).max() < 1e-12
    rf, info = PP.make_poses(inp, PP.CONDS["RF"])
    assert info["lam"] == 1.0 and "anchor" in info and info["anchor"]["up_tilt_after_deg"] < 1e-9           # N = 24: G_fix = G_time, the anchor is the only difference
    rf0 = rf.copy()
    assert np.abs(rf - r1).max() > 1e-6 and np.allclose(rf[:, :3, 3].std(0), r1[:, :3, 3].std(0), rtol=0.2)
    k50, _ = PP.make_poses(inp, PP.CONDS["K50"])
    k0, k1 = PP.make_poses(inp, PP.ZERO)[0], PP.make_poses(inp, PP.STOCK)[0]
    e50, e1 = np.linalg.norm(k50[:, :3, 3] - k0[:, :3, 3], axis=1), np.linalg.norm(k1[:, :3, 3] - k0[:, :3, 3], axis=1)
    assert e50.max() < e1.max() and e50.max() > 0.2 * e1.max()
    assert np.abs(PP.make_poses(inp, PP.CONDS["RFk1"])[0] - rf0).max() > 1e-4
    assert PP.make_poses(inp, PP.CONDS["RF"])[1]["stream_key"] == [7, 999001, 7] and PP.make_poses(inp, PP.CONDS["RFk2"])[1]["stream_key"] == [7, 999001, 7, 2]


def test_anchor_matches_gravity_anchored_exported_on_a_full_scan(tmp_path):
    H = pytest.importorskip("eval.posefix_harness")
    pytest.importorskip("pipeline.synth.lidar")                          # eval.sam3d_synth_drift (the harness GT) imports it: needs the repo root on PYTHONPATH
    sd, true, exp = make_arm(tmp_path, "T0", n=24, pn=_pn(rot_step_deg=0.88, jump_p=0.1))
    want = H.gravity_anchored_exported(sd)                               # exact only for a full unscaled scan: this is that case
    inp = PP.load_inputs(sd)
    E = np.array([r["transform"] for r in inp.rows], float)
    got, info = PP.gravity_anchor(E, inp.G, inp.gt["table_plane_arkit"]["normal"], inp.gt["table_plane_arkit"]["point"])
    assert np.abs(got - want).max() < 1e-9
    assert info["up_tilt_before_deg"] > 0.1 and info["up_tilt_after_deg"] < 1e-9
    d = np.linalg.norm(np.diff(got[:, :3, 3], axis=0), axis=1)           # relative poses unchanged
    assert np.allclose(d, np.linalg.norm(np.diff(E[:, :3, 3], axis=0), axis=1), atol=1e-12)


def test_anchor_levels_the_true_up_and_keeps_relative_poses(tmp_path):
    sd, true, exp = make_arm(tmp_path, "T2", n=32, pn=_pn(rot_step_deg=0.9))
    inp = PP.load_inputs(sd)
    E = np.array([r["transform"] for r in inp.rows], float)
    out, info = PP.gravity_anchor(E, inp.G, [0, 1.0, 0], inp.gt["table_plane_arkit"]["point"])
    R, t = PP.PE.umeyama(out[:, :3, 3], inp.G[:, :3, 3])
    up_in_out_frame = R.T @ np.array([0, 1.0, 0])
    assert np.degrees(np.arccos(np.clip(up_in_out_frame[1], -1, 1))) < 1e-6
    rel_in = np.einsum("nij,njk->nik", np.linalg.inv(E[:-1]), E[1:])
    rel_out = np.einsum("nij,njk->nik", np.linalg.inv(out[:-1]), out[1:])
    assert np.abs(rel_in - rel_out).max() < 1e-12


# ------------------------------------------------------------------------------------------------------------- variants
def test_variant_is_a_symlink_copy_and_only_the_transform_differs(tmp_path):
    sd, true, exp = make_arm(tmp_path, "T2", n=32, pn=_pn(jump_p=0.1))
    orig_names = sorted(p.name for p in sd.iterdir())
    inp = PP.load_inputs(sd)
    var_root = tmp_path / "par" / "arms"
    meta = PP.gen_variant(inp, "T2", PP.CONDS["RF"], var_root)
    out = var_root / "T2__RF" / "scans" / sd.name
    assert meta["complete"] and (out / "par_pose.json").exists()
    assert sorted(p.name for p in out.iterdir()) == sorted(orig_names + ["par_pose.json"])
    for name in orig_names:
        if name == "frames.jsonl":
            continue
        assert (out / name).is_symlink() and (out / name).resolve() == (sd / name).resolve()
    a = [json.loads(ln) for ln in (sd / "frames.jsonl").read_text().splitlines() if ln.strip()]
    b = [json.loads(ln) for ln in (out / "frames.jsonl").read_text().splitlines() if ln.strip()]
    assert len(a) == len(b) == 32
    for x, y in zip(a, b):
        assert list(x) == list(y) and {k: v for k, v in x.items() if k != "transform"} == {k: v for k, v in y.items() if k != "transform"}
    assert any(x["transform"] != y["transform"] for x, y in zip(a, b))
    # bytes: re-serialising the original rows with their own transforms gives the original file; with the new transforms only the transform fields change
    assert "".join(json.dumps(r) + "\n" for r in a) == (sd / "frames.jsonl").read_text()
    strip = lambda t: "".join(json.dumps({k: v for k, v in json.loads(ln).items() if k != "transform"}) + "\n" for ln in t.splitlines())     # noqa: E731
    assert strip((sd / "frames.jsonl").read_text()) == strip((out / "frames.jsonl").read_text())
    # the specs directory is linked next to the variant so that spec_gt_poses finds the GT of the variant itself
    from eval.gsr_common import spec_gt_poses
    assert (var_root / "T2__RF" / "specs").is_symlink() and np.array_equal(spec_gt_poses(out), inp.G)
    # a second call is a no-op (complete variant, same parameters), --force rebuilds
    mtime = (out / "par_pose.json").stat().st_mtime_ns
    time.sleep(0.05)
    assert PP.gen_variant(inp, "T2", PP.CONDS["RF"], var_root)["params"] == meta["params"] and (out / "par_pose.json").stat().st_mtime_ns == mtime
    PP.gen_variant(inp, "T2", PP.CONDS["RF"], var_root, force=True)
    assert (out / "par_pose.json").stat().st_mtime_ns != mtime
    assert meta["qa"]["raw_t_med"] > 0 and meta["walk"]["anchor"]["up_tilt_after_deg"] < 1e-9 and meta["N"] == 32 and meta["params"]["anchor"] is True


def test_variant_of_stock_parameters_writes_the_original_poses(tmp_path):
    """The generator at stock parameters, written as a variant, is the scan's own frames.jsonl up to float noise: the study's plumbing identity (C0 would be this)."""
    sd, true, exp = make_arm(tmp_path, "T0", n=24)
    inp = PP.load_inputs(sd)
    E, _ = PP.make_poses(inp, PP.STOCK)
    out = PP.build_variant(inp, E, tmp_path / "v" / "scans" / sd.name, {"x": 1})
    a = np.array([json.loads(ln)["transform"] for ln in (sd / "frames.jsonl").read_text().splitlines() if ln.strip()])
    b = np.array([json.loads(ln)["transform"] for ln in (out / "frames.jsonl").read_text().splitlines() if ln.strip()])
    assert np.abs(a - b).max() < 1e-12


def test_gen_cli_writes_every_variant_of_every_arm(tmp_path):
    root = tmp_path / "arms"
    make_arm(root, "T0", n=24)
    make_arm(root, "T2", n=32)
    make_arm(root, "T6", n=64)
    make_subset(root)
    rc = PP.main(["gen", "--scene", "s999001", "--orig-root", str(root), "--out", str(tmp_path / "var")])
    assert rc == 0
    got = sorted(p.name for p in (tmp_path / "var").iterdir())
    want = sorted(f"{arm}__{t}" for arm in PP.ARMS for t in PP.variants_for(arm))
    assert got == want and len(want) == 9 + 11 * 3
    for arm in PP.ARMS:
        for t in PP.variants_for(arm):
            side = json.loads((tmp_path / "var" / f"{arm}__{t}" / "scans" / "s999001" / "par_pose.json").read_text())
            assert side["arm"] == arm and side["params"]["tag"] == t and side["complete"]
            assert side["N"] == {"T0": 24, "T2": 32, "T6s": 64, "T6": 64}[arm]
    assert PP.main(["gen", "--scene", "s999001", "--orig-root", str(root), "--out", str(tmp_path / "var"), "--arms", "T0", "--tags", "RF,R2"]) == 0      # R2 is not generated for T0
    assert PP.main(["gen", "--scene", "s999002", "--orig-root", str(root), "--out", str(tmp_path / "var"), "--arms", "T0"]) == 1                     # missing scan


def test_check_cli_reports_g1_over_all_arms(tmp_path):
    root = tmp_path / "arms"
    make_arm(root, "T0", n=24)
    make_arm(root, "T2", n=32)
    make_arm(root, "T6", n=64)
    make_subset(root)
    (tmp_path / "scenes.txt").write_text("s999001\n")
    assert PP.main(["check", "--orig-root", str(root), "--scenes", str(tmp_path / "scenes.txt"), "--out", str(tmp_path / "g1.json")]) == 0
    rep = json.loads((tmp_path / "g1.json").read_text())
    assert rep["ok"] and rep["n_scans"] == 4 and rep["frames_per_arm"] == {"T0": [24], "T2": [32], "T6s": [48], "T6": [64]} and rep["N_per_arm"]["T6s"] == [64]
    assert rep["n_with_recipe"] == 0 and rep["max_dev_kappa0"] == 0.0
    (tmp_path / "scenes.txt").write_text("s999001\ns999009\n")
    assert PP.main(["check", "--orig-root", str(root), "--scenes", str(tmp_path / "scenes.txt"), "--out", str(tmp_path / "g1b.json")]) == 1      # four scans missing


# ------------------------------------------------------------------------------------------------------------- conditions, plan, compute plan
def test_condition_table_matches_the_preregistration():
    per_arm = {a: PP.variants_for(a) for a in PP.ARMS}
    assert len(per_arm["T0"]) == 9 and all(len(per_arm[a]) == 11 for a in ("T2", "T6s", "T6"))
    counts = {t: sum(t in v for v in per_arm.values()) for t in PP.CONDS if PP.CONDS[t].kind in ("gt", "gen")}
    assert counts == {"G": 4, "RF": 4, "R1": 4, "R2": 3, "RT": 3, "K25": 4, "K50": 4, "RFk1": 4, "RFk2": 4, "RFlo": 4, "RFhi": 4}
    assert sum(counts.values()) == 42                                    # 42 variant directories per scene, 882 for 21 scenes
    assert PP.resolve("T0", "R2") == "R1" and PP.resolve("T0", "RT") == "RF" and PP.resolve("T0", "R2off") == "R1off" and PP.resolve("T2", "R2") == "R2"
    c = PP.CONDS
    assert (c["RF"].rho, c["RF"].tau, c["RF"].growth, c["RF"].anchor, c["RF"].kappa, c["RF"].rep) == (0.5, 1.0, "fix", True, 1.0, 0)
    assert (c["R1"].rho, c["R1"].growth, c["R1"].anchor) == (0.5, "time", False) and (c["R2"].growth, c["R2"].anchor) == ("fix", False) and (c["RT"].growth, c["RT"].anchor) == ("time", True)
    assert (c["K25"].kappa, c["K50"].kappa, c["K25"].rho, c["K25"].growth, c["K25"].anchor) == (0.25, 0.5, 1.0, "time", False)
    assert (c["RFlo"].rho, c["RFhi"].rho, c["RFk1"].rep, c["RFk2"].rep) == (0.25, 1.0, 1, 2) and all(c[t].anchor and c[t].growth == "fix" for t in ("RFk1", "RFk2", "RFlo", "RFhi"))
    assert [t for t, x in c.items() if x.kind == "twin"] == ["C0off", "RFoff", "R1off", "R2off"] and not any(c[t].refine for t in ("C0off", "RFoff", "R1off", "R2off"))


def test_plan_reproduces_the_declared_seconds_per_scene(tmp_path):
    """Section 7: seconds per scene 1282 (tier 1), 1894 (tier 2), 1584 (tier 3) from the published medians per arm (refinement on: T0 86, T2 81, T6s 86, T6 143; off: 8, 8, 13, 18)."""
    on, off = {"T0": 86, "T2": 81, "T6s": 86, "T6": 143}, {"T0": 8, "T2": 8, "T6s": 13, "T6": 18}
    sec = {}
    for tier in (1, 2, 3):
        runs = PP.plan(str(tier), list(PP.ARMS), "s902000", tmp_path / "o", tmp_path / "v", tmp_path / "l")
        sec[tier] = sum((on if r["refine"] == "on" else off)[r["tag"].split("__")[0]] for r in runs)
        assert all(r["rungs"] == "B" for r in runs)
    assert sec == {1: 1282, 2: 1894, 3: 1584}
    n = {t: len(PP.plan(str(t), list(PP.ARMS), "s902000", tmp_path / "o", tmp_path / "v", tmp_path / "l")) for t in (1, 2, 3)}
    assert n == {1: 20, 2: 25, 3: 16}


def test_plan_scan_dirs_and_smoke(tmp_path):
    o, v = tmp_path / "o", tmp_path / "v"
    runs = {r["tag"]: r for r in PP.plan("1", ["T2"], "s902000", o, v, tmp_path / "l")}
    assert runs["T2__C0"]["scan"] == str(o / "T2" / "scans" / "s902000") == runs["T2__C0off"]["scan"]
    assert runs["T2__G"]["scan"] == str(v / "T2__G" / "scans" / "s902000")
    assert runs["T2__RF"]["scan"] == runs["T2__RFoff"]["scan"] == str(v / "T2__RF" / "scans" / "s902000")
    assert (runs["T2__RF"]["refine"], runs["T2__RFoff"]["refine"]) == ("on", "off")
    assert (tmp_path / "l" / "T2__RF.s902000.txt").read_text() == f"T2__RF\t{v / 'T2__RF' / 'scans' / 's902000'}\n"
    sm = {r["tag"]: r for r in PP.plan("smoke", ["T0", "T6"], "s902004", o, v, tmp_path / "l")}
    assert sorted(sm) == ["T0__C0", "T0__G", "T6__C0", "T6__G"] and sm["T0__C0"]["rungs"] == "B,P" and sm["T6__G"]["rungs"] == "B"
    cons = PP.plan("cons", list(PP.ARMS), "s902004", o, v, tmp_path / "l")
    assert [r["tag"] for r in cons] == ["T0__C0", "T0__R1", "T0__RF", "T6__C0", "T6__RF"]
    t2 = {r["tag"] for r in PP.plan("2", ["T0"], "s902000", o, v, tmp_path / "l")}
    assert t2 == {"T0__R1", "T0__K25", "T0__K50", "T0__R1off"}          # T0's R2 / RT / R2off are R1 / RF / R1off
    assert PP.main(["plan", "--tier", "1", "--arms", "T0", "--scene", "s902000", "--orig-root", str(o), "--var-root", str(v), "--lists", str(tmp_path / "l2")]) == 0


# ------------------------------------------------------------------------------------------------------------- the harness gt_poses is never called
def test_the_harness_gt_poses_is_never_called_on_the_variant_path(tmp_path, monkeypatch):
    sd, _, _ = make_arm(tmp_path / "o", "T2", n=32, pn=_pn(jump_p=0.1))
    make_arm(tmp_path / "o", "T6", n=64)
    make_subset(tmp_path / "o")

    def boom(*a, **k):
        raise AssertionError("harness gt_poses called")
    import eval.gsr_common as GC
    import eval.posefix_poseerr as PEm
    import eval.sam3d_synth_drift as D
    import eval.posefix_harness as H
    for obj, name in ((D, "gt_poses"), (H, "scene_poses"), (PEm, "load_scene"), (GC, "gt_poses")):
        monkeypatch.setattr(obj, name, boom)
    for arm in ("T2", "T6", "T6s"):
        scan = tmp_path / "o" / arm / "scans" / "s999001"
        inp = PP.load_inputs(scan)
        for t in PP.variants_for(arm):
            PP.gen_variant(inp, arm, PP.CONDS[t], tmp_path / "v")
        assert PP.check_scan(scan, tmp_path / "o")["ok"]
        # the wrapper's sidecar builder: poses given / used against the spec GT
        rows = inp.rows
        box = {"idx": [int(r["index"]) for r in rows], "given_cv": np.array([np.array(r["transform"]) @ PE_A2C() for r in rows]), "info": {"mode": "refused", "gain_all": 0.01}}
        box["used_cv"] = box["given_cv"]
        side = PR.build_sidecar(scan, "B", {}, box, inp.G, rows, 1.0)
        assert side["refine_mode"] == "refused" and "qa_error" not in side and side["given"]["rigid_t_med"] > 0


# ------------------------------------------------------------------------------------------------------------- the run wrapper
def _rows(n=6):
    rng = np.random.default_rng(0)
    G, Pg = [], []
    for T in _true_poses(n):
        g = A @ T
        G.append(g)
        p = g.copy()
        p[:3, 3] += rng.normal(0, 0.003, 3)
        Pg.append(p)
    rows = [_row(i, Pg[i]) for i in range(n)]
    return np.array(G), np.array(Pg), rows


def test_build_sidecar_modes_and_pose_error_summaries(tmp_path):
    G, Pg, rows = _rows()
    a2c = PE_A2C()
    cv = np.array([p @ a2c for p in Pg])
    used = cv.copy()
    used[:, :3, 3] += 0.002                                                  # an accepted refinement that moved every camera by a fixed offset
    box = {"idx": list(range(6)), "given_cv": cv, "used_cv": used, "pr_calls": 1,
           "info": {"mode": "refine", "gain_obj": 0.4, "n_views": 6, "timing": {"x": 1.0}, "stages": [1], "reason": "ok", "nested": {"a": 1}},
           "support": {"plane": {"tilt_deg": 0.7, "gravity_fallback": False, "n_inliers": 100, "level_w": 1.0}, "pose_correct": {"mode": "off", "refine": {"mode": "refine"}}}}
    side = PR.build_sidecar(tmp_path / "s999001", "B", {}, box, G, rows, 12.3)
    assert side["refine_mode"] == "refine" and side["refine_requested"] and side["refine_mode_from_result"] == "refine" and side["seconds"] == 12.3
    assert "timing" not in side["refine_info"] and "nested" not in side["refine_info"] and side["refine_info"]["gain_obj"] == 0.4
    assert side["plane"] == {"tilt_deg": 0.7, "gravity_fallback": False, "n_inliers": 100, "level_w": 1.0}
    assert side["moved"]["t_mm_med"] == pytest.approx(2.0 * np.sqrt(3), rel=1e-9) and side["moved"]["r_deg_max"] < 1e-9
    assert side["given"]["raw_t_med"] == pytest.approx(np.median(np.linalg.norm(Pg[:, :3, 3] - G[:, :3, 3], axis=1)) * 1e3, rel=1e-9)
    assert side["used"]["raw_t_med"] != side["given"]["raw_t_med"] and set(side["given"]) >= {"rigid_t_med", "rigid_r_med", "raw_t_med", "raw_r_med"}
    json.dumps(side)
    # refinement switched off (twins, rung P): the fusion used the given poses
    off = PR.build_sidecar(tmp_path / "s999001", "B", {"pose_refine": False}, {}, G, rows)
    assert off["refine_mode"] == "off" and off["given"] == off["used"] and off["moved"]["t_mm_max"] == 0.0 and not off["refine_requested"]
    assert PR.build_sidecar(tmp_path / "s999001", "P", {}, {}, G, rows)["refine_mode"] == "off"
    assert PR.build_sidecar(tmp_path / "s999001", "B", {}, {}, G, rows)["refine_mode"] == "not_called"
    assert "qa_error" in PR.build_sidecar(tmp_path / "s999001", "B", {}, {}, None, rows) and "qa_error" in PR.build_sidecar(tmp_path / "s999001", "B", {}, {}, G[:3], rows)


def test_sidecar_of_the_p_rung_reports_the_gt_poses_the_fusion_used(tmp_path):
    G, Pg, rows = _rows()
    side = PR.build_sidecar(tmp_path / "s999001", "P", {}, {}, G, rows)
    assert side["poses_replaced_by_gt"] and side["refine_mode"] == "off" and side["given"]["raw_t_med"] == 0.0 and side["used"]["rigid_t_med"] < 1e-9 and side["moved"]["t_mm_max"] == 0.0
    assert "poses_replaced_by_gt" not in PR.build_sidecar(tmp_path / "s999001", "B", {}, {}, G, rows)


def test_hooks_record_the_refinement_without_changing_it(tmp_path):
    PRm = pytest.importorskip("foodscan.pose_refine")
    RM = pytest.importorskip("foodscan.run_meal")
    G, Pg, rows = _rows(4)
    a2c = PE_A2C()

    class _F:
        def __init__(self, i, T):
            self.index, self.T_cw = i, T
    scan = type("S", (), {})()
    scan.frames = [_F(i, Pg[i] @ a2c) for i in range(4)]
    out_poses = {}
    for i in range(4):
        T = scan.frames[i].T_cw.copy()
        T[:3, 3] += 0.001 * (i > 1)
        out_poses[i] = T
    calls = []

    def fake_refine(scan_, **kw):
        calls.append(kw)
        return out_poses, {"mode": "refine", "move_mm_med": 1.0}

    def fake_run(*a, **k):
        return {"support": {"plane": {"tilt_deg": 0.3, "gravity_fallback": True}}, "items": []}
    old = (PRm.pose_refine, RM.run)
    PRm.pose_refine, RM.run = fake_refine, fake_run
    try:
        box: dict = {}
        with PR.install_hooks(box):
            assert PRm.pose_refine is not fake_refine and RM.run is not fake_run
            o, info = PRm.pose_refine(scan, up_hint=(0, 1.0, 0), raw=True)
            r = RM.run("x", poses="arkit")
        assert PRm.pose_refine is fake_refine and RM.run is fake_run               # restored
    finally:
        PRm.pose_refine, RM.run = old
    assert o is out_poses and info["mode"] == "refine" and r["items"] == [] and calls == [{"up_hint": (0, 1.0, 0), "raw": True}]
    assert box["idx"] == [0, 1, 2, 3] and np.array_equal(box["given_cv"][1], Pg[1] @ a2c) and np.allclose(box["used_cv"][3][:3, 3] - box["given_cv"][3][:3, 3], 0.001)
    side = PR.build_sidecar(tmp_path / "s999001", "B", {}, box, G, rows)
    assert side["refine_mode"] == "refine" and side["plane"]["gravity_fallback"] is True and side["moved"]["t_mm_max"] > 0


def test_wrapper_arms_the_hooks_per_scan_and_writes_the_sidecar(tmp_path, monkeypatch):
    """main() = lowring_run.main with run_scene wrapped: a stub run_scene stands in for the pipeline; the sidecar lands next to the run json, the run's own return value is untouched."""
    sd, true, exp = make_arm(tmp_path / "o", "T2", n=24, sid="s999001")
    from eval import lowring_run as LR
    from eval import surfbias_run as SB
    seen = {}

    def stub_run_scene(sd_, sset, rung, out_root, tag, kw, *a, **k):
        import foodscan.pose_refine as PRm
        seen["hooked"] = PRm.pose_refine.__name__ == "cap"
        return {"scene": Path(sd_).name, "items": [], "rung": rung, "tag": tag}

    def stub_lowring_main(argv):
        res = SB.run_scene(Path(argv[0]), "T2__C0", "B", Path(argv[1]), "T2__C0", {"pose_refine": False})
        seen["res"] = res
    pytest.importorskip("foodscan.pose_refine")
    monkeypatch.setattr(SB, "run_scene", stub_run_scene)
    monkeypatch.setattr(LR, "main", stub_lowring_main)
    PR.main([str(sd), str(tmp_path / "out")])
    assert seen["hooked"] and seen["res"] == {"scene": "s999001", "items": [], "rung": "B", "tag": "T2__C0"}
    side = json.loads((tmp_path / "out" / "T2__C0" / "B" / "T2__C0" / "s999001.pose.json").read_text())
    assert side["refine_mode"] == "off" and side["given"]["raw_t_med"] > 0 and side["n_frames"] == 24
    assert SB.run_scene is stub_run_scene                                  # restored after main()


# ------------------------------------------------------------------------------------------------------------- amendment A2 item 4: the forced-carve twins (tier 1b)
def test_carve_twins_are_tier_1b_conditions_outside_the_tables_of_tiers_1_to_3():
    assert list(PP.CARVE_TWINS) == ["C0c", "Gc", "RFc"] and not set(PP.CARVE_TWINS) & set(PP.CONDS)
    for tag, base in (("C0c", "C0"), ("Gc", "G"), ("RFc", "RF")):
        c = PP.CARVE_TWINS[tag]
        assert (c.kind, c.tier, c.base, c.refine, c.arms) == ("ctwin", "1b", base, True, PP.ARMS) and c.kw() == {"volume": "carve"} and c.sigma_hook
    assert PP.ALL_CONDS == {**PP.CONDS, **PP.CARVE_TWINS}
    # tiers 1 to 3 are exactly what they were: no sigma hook, the kw of the refinement-off twins is the one par_vol.sbatch used to derive, nothing overrides the estimator (never volume=plane)
    assert not any(c.sigma_hook for c in PP.CONDS.values()) and all("volume" not in c.kw() for c in PP.CONDS.values())
    assert [PP.CONDS[t].kw() for t in ("C0", "G", "RF", "C0off", "RFoff", "R1off", "R2off")] == [{}, {}, {}] + [{"pose_refine": False}] * 4
    assert all(t not in PP.variants_for(a) for a in PP.ARMS for t in PP.CARVE_TWINS)                  # the twins reuse the variants of their base: no variant of their own
    assert all(t not in PP.conds_of_tier(i, a) for a in PP.ARMS for i in (1, 2, 3) for t in PP.CARVE_TWINS)


def test_plan_tier_1b_runs_the_three_twins_of_every_arm_with_the_kw_and_the_hook(tmp_path):
    o, v = tmp_path / "o", tmp_path / "v"
    runs = PP.plan("1b", list(PP.ARMS), "s902000", o, v, tmp_path / "l")
    assert [r["tag"] for r in runs] == [f"{a}__{c}" for a in PP.ARMS for c in ("C0c", "Gc", "RFc")] and len(runs) == 12
    assert all(r["refine"] == "on" and r["rungs"] == "B" and r["kw"] == '{"volume": "carve"}' and r["hook"] == "1" for r in runs)
    by = {r["tag"]: r for r in runs}
    assert by["T2__C0c"]["scan"] == str(o / "T2" / "scans" / "s902000")                                # the untwinned scans / variants
    assert by["T2__Gc"]["scan"] == str(v / "T2__G" / "scans" / "s902000") and by["T6s__RFc"]["scan"] == str(v / "T6s__RF" / "scans" / "s902000")
    assert (tmp_path / "l" / "T6__RFc.s902000.txt").read_text() == f"T6__RFc\t{v / 'T6__RF' / 'scans' / 's902000'}\n"
    on = {"T0": 86, "T2": 81, "T6s": 86, "T6": 143}                                                   # section 7: 3 conditions x 396 s of refinement-on runs per scene (the carve surcharge is on top)
    assert sum(on[r["tag"].split("__")[0]] for r in runs) == 3 * 396
    # tiers 1 to 3 carry the kw and no hook; their tags and counts are unchanged
    for tier, n in ((1, 20), (2, 25), (3, 16)):
        rr = PP.plan(str(tier), list(PP.ARMS), "s902000", o, v, tmp_path / "l")
        assert len(rr) == n and all(r["hook"] == "0" and r["kw"] == ('{"pose_refine": false}' if r["refine"] == "off" else "{}") for r in rr)
    assert [r["tag"] for r in PP.plan("1b", ["T0"], "s902000", o, v, tmp_path / "l", ["RFc"])] == ["T0__RFc"]       # --conds selects any condition, as for every tier


def test_plan_cli_columns_are_what_par_vol_sbatch_reads(tmp_path, capsys):
    assert PP.main(["plan", "--tier", "1b", "--arms", "T2", "--scene", "s902000", "--orig-root", str(tmp_path / "o"), "--var-root", str(tmp_path / "v"), "--lists", str(tmp_path / "l")]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 3
    for ln in lines:
        tag, lst, refine, rungs, scan, kw, hook = ln.split("\t")                                       # tab-separated, the JSON keeps its space: bash `IFS=$'\t' read` splits only on tabs
        assert tag.startswith("T2__") and refine == "on" and rungs == "B" and json.loads(kw) == {"volume": "carve"} and hook == "1" and Path(lst).exists()
    sbatch = (Path(__file__).resolve().parents[2] / "scripts" / "bouchet" / "par_vol.sbatch").read_text()
    assert "read -r TAG LIST REFINE RUNGS SCAN KW HOOK" in sbatch and '--kw "$KW" $HOOKF' in sbatch and "--sigma-hook" in sbatch and "1b = the forced-carve twins" in sbatch and "par_posereal_agg g4" in sbatch
    assert PP.main(["plan", "--tier", "cons", "--arms", "T0,T6", "--scene", "s902000", "--orig-root", str(tmp_path / "o"), "--var-root", str(tmp_path / "v"), "--lists", str(tmp_path / "l")]) == 0
    assert all(len(ln.split("\t")) == 2 for ln in capsys.readouterr().out.splitlines())                # the match-check plan keeps its two columns


# ------------------------------------------------------------------------------------------------------------- amendment A2 item 5: true camera elevations and the sigma hook
def test_true_elevations_of_the_spec_cameras(tmp_path):
    sd, true, exp = make_arm(tmp_path, "T2", n=24)
    want = np.array([42 + 24 * np.sin(3 * (2 * np.pi * i / 24)) for i in range(24)])                   # _true_poses: elevation el_i about the origin
    assert np.allclose(PP.true_elevation_rows(sd), want, atol=1e-9)
    # the same numbers in the ARKit frame with the true table normal (gt.json table_plane_arkit): the quantity is a property of the spec cameras, not of the drift
    gt = json.loads((sd / "gt.json").read_text())
    n, p = np.array(gt["table_plane_arkit"]["normal"]), np.array(gt["table_plane_arkit"]["point"])
    rel = np.array([(A @ T)[:3, 3] - p for T in true])
    assert np.allclose(np.degrees(np.arcsin(rel @ n / np.linalg.norm(rel, axis=1))), want, atol=1e-9)
    # the dish centre is the spec's focus (the orbit centre (0, 0, H / 2)) when it has one
    spec = json.loads((sd.parent.parent / "specs" / "s999001" / "spec.json").read_text())
    spec["camera"]["dof"] = {"focus": [0.0, 0.0, 0.02]}
    el = PP.true_elevation_deg(spec)
    c = np.array([T[:3, 3] for T in true]) - np.array([0.0, 0.0, 0.02])
    assert np.allclose(el, np.degrees(np.arctan2(c[:, 2], np.hypot(c[:, 0], c[:, 1]))), atol=1e-9) and not np.allclose(el, want)
    spec["camera"].pop("dof")
    spec["container"] = {"H": 0.04}                                                                    # no focus: (0, 0, H / 2)
    assert np.allclose(PP.true_elevation_deg(spec), el, atol=1e-9)
    # a frame subset (T6s) takes the elevations of the kept generator indices
    make_arm(tmp_path, "T6", n=64, phase=0.1)
    sub, idx = make_subset(tmp_path)
    assert np.allclose(PP.true_elevation_rows(sub), PP.true_elevation_rows(tmp_path / "T6" / "scans" / "s999001")[idx], atol=1e-12) and len(PP.true_elevation_rows(sub)) == 48


def _views_on_a_table(n_views=14, sigma_m=0.003, seed=0, size=(48, 64), height=0.30, food=True):
    """Cameras on a ring looking at the origin, a table plane y = 0 (normal +Y), depth = the true z-depth to the plane + Gaussian noise; a block of pixels is 'food' 5 cm above the table (outside the +-20 mm band)."""
    from foodscan.volume import Plane
    rng = np.random.default_rng(seed)
    h, w = size
    K = np.array([[60.0, 0, w / 2 - 0.5], [0, 60.0, h / 2 - 0.5], [0, 0, 1.0]])
    plane = Plane(np.array([0.0, 1.0, 0.0]), 0.0)
    views = []
    for i in range(n_views):
        az = 2 * np.pi * i / n_views
        c = np.array([0.25 * np.cos(az), height, 0.25 * np.sin(az)])
        z = -c / np.linalg.norm(c)
        x = np.cross([0, -1.0, 0], z)
        x /= np.linalg.norm(x)
        T = np.eye(4)
        T[:3, :3] = np.stack([x, np.cross(z, x), z], 1)
        T[:3, 3] = c
        v, u = np.mgrid[0:h, 0:w]
        dc = np.stack([(u - K[0, 2]) / K[0, 0], (v - K[1, 2]) / K[1, 1], np.ones(u.shape)], -1)
        slope = (dc @ T[:3, :3].T) @ plane.normal
        ok = slope < -1e-3
        depth = np.where(ok, -c[1] / np.where(ok, slope, -1.0), 0.0)
        depth = depth + rng.normal(0, sigma_m, depth.shape) * ok
        if food:
            depth[h // 3:2 * h // 3, w // 3:2 * w // 3] -= 0.05
        views.append((K, T, depth))
    return views, plane


def test_per_view_residuals_are_the_estimators_own_loop_and_the_histogram_gives_its_value():
    FV = pytest.importorskip("foodscan.volume")
    views, plane = _views_on_a_table()
    shipped = FV.depth_noise_sigma(views, plane)
    res = PR.per_view_abs_residuals(views, plane)
    assert len(res) == len(views) and shipped is not None and 0.002 < shipped < 0.004
    assert 1.4826 * np.median(np.concatenate(res)) == shipped                                           # the same arrays, the same reduction: exactly the shipped value
    h = np.array([PR.hist_counts(r) for r in res])
    assert h.shape == (len(views), PP.SIGMA_BINS) == (len(views), 200) and PP.SIGMA_BIN_MM == 0.1 and [int(x) for x in h.sum(1)] == [len(r) for r in res]
    from eval import par_posereal_1b as B1
    assert abs(B1.sigma_from_counts(h.sum(0)) - 1e3 * shipped) < 0.02                                    # read off the pooled histogram (0.1 mm bins, linear inside the bin) to far better than 0.05 mm
    assert B1.sigma_from_counts(h[:2].sum(0)) is None                                                    # the estimator's rule: 2000 pixels or fewer give None
    hc = PR.hist_counts(np.array([0.0, 9.99e-5, 0.0199999, 0.5]))                                        # residuals in m: two in the first bin (0 and 0.0999 mm), one at 19.9999 mm, one overflow
    assert hc[0] == 2 and hc[199] == 2 and sum(hc) == 4 and len(hc) == 200                               # the last bin takes any overflow


class _Frame:
    def __init__(self, index, view):
        self.index, (self.K_depth, self.T_cw, self._d) = index, view

    def masked_depth(self, min_conf=2, max_depth=0.8):
        return self._d


class _Scan:
    def __init__(self, frames):
        self.frames = frames

    def good_frames(self, stride=1):
        return self.frames[::stride]


def test_sigma_hook_records_without_changing_the_value_and_is_restored():
    FV = pytest.importorskip("foodscan.volume")
    RM = pytest.importorskip("foodscan.run_meal")
    views, plane = _views_on_a_table()
    shipped = FV.depth_noise_sigma(views, plane)
    frames = [_Frame(10 + 2 * i, v) for i, v in enumerate(views)]                                        # frame indices 10, 12, ...: the views are attributed to the frames of good_frames
    orig = (FV.depth_noise_sigma, RM.depth_views)
    box: dict = {}
    with PR.install_sigma_hook(box):
        assert FV.depth_noise_sigma is not orig[0] and RM.depth_views is not orig[1]
        vs = RM.depth_views(_Scan(frames), stride=1, min_conf=2)
        use, margin, info = FV.carve_plan("auto", vs, plane, np.zeros(3))                                # the call the pipeline makes (carve_plan reads the module global at call time)
    assert (FV.depth_noise_sigma, RM.depth_views) == orig                                                # restored
    assert info["sigma_mm"] == shipped * 1000 and margin == max(0.001, shipped)                           # the gate saw the estimator's own value, to the last bit
    s = box["sigma"]
    assert s["calls"] == 1 and s["sigma_hook_m"] == shipped and s["n_views"] == len(views) == len(s["hist"]) and s["view_index"] == [10 + 2 * i for i in range(len(views))] and s["stride"] == 3
    assert [sum(h) for h in s["hist"]] == s["n_px"] == [len(r) for r in PR.per_view_abs_residuals(views, plane)] and s["band_mm"] == pytest.approx(20.0)
    # one call per run is recorded, the later ones only counted; a failing recording never reaches the run and never changes the value
    with PR.install_sigma_hook(box2 := {}):
        a = FV.depth_noise_sigma(views, plane)
        b = FV.depth_noise_sigma(views, plane)
    assert a == b == shipped and box2["sigma"]["calls"] == 2 and "view_index" in box2["sigma"] and box2["sigma"]["view_index"] is None             # depth_views was not called: the frames are unknown
    real = PR.per_view_abs_residuals
    PR.per_view_abs_residuals = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom"))
    try:
        with PR.install_sigma_hook(box3 := {}):
            c = FV.depth_noise_sigma(views, plane)
    finally:
        PR.per_view_abs_residuals = real
    assert c == shipped and "boom" in box3["sigma"]["error"] and "hist" not in box3["sigma"] and not PR.sigma_block(box3["sigma"], [], None, None)["recorded"]


def test_sigma_block_and_sidecar_hold_histograms_true_elevations_and_the_plane(tmp_path):
    G, Pg, rows = _rows(6)
    a2c = PE_A2C()
    cv = np.array([p @ a2c for p in Pg])
    elev = np.array([20.0, 25.0, 40.0, 50.0, 60.0, 30.0])
    hist = [[0] * 200 for _ in range(4)]
    for k in range(4):
        hist[k][10 + k] = 3000
    box = {"idx": list(range(6)), "given_cv": cv, "used_cv": cv, "info": {"mode": "refine"}, "support": {"plane": {"tilt_deg": 3.1, "gravity_fallback": True}},
           "sigma": {"calls": 1, "sigma_hook_m": 0.0123, "n_views": 4, "stride": 3, "band_mm": 20.0, "hist": hist, "n_px": [3000] * 4, "view_index": [5, 3, 1, 0]}}
    side = PR.build_sidecar(tmp_path / "s999001", "B", {"volume": "carve"}, box, G, rows, 3.0, elev_rows=elev)
    b = side["sigma"]
    assert b["recorded"] and b["calls"] == 1 and b["sigma_hook_mm"] == pytest.approx(12.3) and b["bins"] == 200 and b["bin_mm"] == 0.1 and b["view_index"] == [5, 3, 1, 0]
    assert b["elev_true_deg"] == [30.0, 50.0, 25.0, 20.0] and b["plane_tilt_deg"] == 3.1 and b["gravity_fallback"] is True and b["hist"] == hist and side["kw"] == {"volume": "carve"}
    json.dumps(side)
    no_elev = PR.build_sidecar(tmp_path / "s999001", "B", {}, box, G, rows, 1.0)["sigma"]
    assert no_elev["recorded"] and no_elev["elev_true_deg"] is None
    assert "sigma" not in PR.build_sidecar(tmp_path / "s999001", "B", {}, {k: v for k, v in box.items() if k != "sigma"}, G, rows)               # without the flag the sidecar is what it was
    assert PR.build_sidecar(tmp_path / "s999001", "B", {}, {**box, "sigma": {"calls": 0}}, G, rows)["sigma"] == {"schema": 1, "recorded": False, "calls": 0}


def test_wrapper_arms_the_sigma_hook_only_when_asked_and_does_not_hand_the_flag_on(tmp_path, monkeypatch):
    FV = pytest.importorskip("foodscan.volume")
    pytest.importorskip("foodscan.pose_refine")
    pytest.importorskip("foodscan.run_meal")
    sd, true, exp = make_arm(tmp_path / "o", "T2", n=24, sid="s999001")
    from eval import lowring_run as LR
    from eval import surfbias_run as SB
    seen: dict = {}
    orig = FV.depth_noise_sigma

    def stub_run_scene(sd_, sset, rung, out_root, tag, kw, *a, **k):
        seen.setdefault("hooked", []).append(FV.depth_noise_sigma is not orig)
        return {"scene": Path(sd_).name, "items": [], "rung": rung, "tag": tag}

    def stub_lowring_main(argv):
        seen["argv"] = list(argv)
        SB.run_scene(Path(argv[0]), "T2__C0c", "B", Path(argv[1]), "T2__C0c", {"volume": "carve"})
    monkeypatch.setattr(SB, "run_scene", stub_run_scene)
    monkeypatch.setattr(LR, "main", stub_lowring_main)
    PR.main([str(sd), str(tmp_path / "out0")])
    side0 = json.loads((tmp_path / "out0" / "T2__C0c" / "B" / "T2__C0c" / "s999001.pose.json").read_text())
    assert seen["hooked"] == [False] and "sigma" not in side0 and seen["argv"] == [str(sd), str(tmp_path / "out0")]
    PR.main([str(sd), str(tmp_path / "out1"), "--sigma-hook"])
    side1 = json.loads((tmp_path / "out1" / "T2__C0c" / "B" / "T2__C0c" / "s999001.pose.json").read_text())
    assert seen["hooked"] == [False, True] and seen["argv"] == [str(sd), str(tmp_path / "out1")]       # armed for the scan, the flag is ours: lowring_run never sees it
    assert side1["sigma"]["recorded"] is False and side1["sigma"]["calls"] == 0 and side1["kw"] == {"volume": "carve"}                     # the stub never reaches the gate
    assert FV.depth_noise_sigma is orig                                                                  # restored after main()


# ------------------------------------------------------------------------------------------------------------- the link farm of amendment A5
def make_world(tmp_path, scenes=("s999001", "s999002")):
    """A miniature of the cluster as A5 describes it: the STOCK T0 scans in two roots (<segbench>/{scans,specs}/<scene>, <mf3dplate>/pilot_v2/{scans,specs}/<scene>), the lowring arms T2 / T6 / T6s under
    lowring/arms (T6s specs a link to T6's, as eval.lowring_subset leaves them), the lowring lists (`<arm><TAB><scan dir>`, one extra scene that is not a plate) and the plate list (one id per line).
    Returns the paths; the farm itself is not made."""
    root = Path(tmp_path)
    arms = root / "lowring" / "arms"
    stock_dirs = {scenes[0]: root / "segbench" / "scans" / scenes[0], scenes[1]: root / "mf3dplate" / "pilot_v2" / "scans" / scenes[1], "s999003": root / "segbench" / "scans" / "s999003"}
    make_arm(root, "segbench", sid=scenes[0], n=24)
    make_arm(root / "mf3dplate", "pilot_v2", sid=scenes[1], n=24, seed=9)
    make_arm(root, "segbench", sid="s999003", n=24, seed=11)
    for sid in list(scenes) + ["s999003"]:
        make_arm(arms, "T2", sid=sid, n=32)
        make_arm(arms, "T6", sid=sid, n=64)
        make_subset(arms, sid=sid)
    lists = root / "lowring" / "lists"
    lists.mkdir(parents=True)
    for arm in ("T0", "T2", "T6s", "T6"):
        rows = [(stock_dirs[sid] if arm == "T0" else arms / arm / "scans" / sid) for sid in list(scenes) + ["s999003"]]
        (lists / f"{arm}.txt").write_text("".join(f"{arm}\t{d}\n" for d in rows))
    plates = lists / "plates21.txt"
    plates.write_text("".join(f"{s}\n" for s in scenes))
    return {"root": root, "arms": arms, "lists": lists, "plates": plates, "farm": root / "par" / "orig", "stock": stock_dirs, "scenes": list(scenes)}


def _farm_args(w, out=None, report=None, arms="T0,T2,T6s,T6"):
    a = ["farm", "--lists", str(w["lists"]), "--arms", arms, "--scenes", str(w["plates"]), "--out", str(out or w["farm"])]
    return a + (["--report", str(report)] if report else [])


def test_farm_links_every_arm_to_its_true_scans_and_specs_and_the_whole_path_reads_through_it(tmp_path):
    """A5: T0 = the stock scans of T0.txt (two different roots), T2 / T6s / T6 = the lowring arms; scans and specs of all four arms are symbolic links `<farm>/<arm>/{scans,specs}/<scene>` to the directories
    the lists name; the plate list selects (the extra scene gets no link); G1, variant generation and the run plan all work through the farm; a second call changes nothing."""
    from eval.gsr_common import spec_gt_poses
    w = make_world(tmp_path)
    assert PP.main(_farm_args(w, report=tmp_path / "farm.json")) == 0
    rep = json.loads((tmp_path / "farm.json").read_text())
    assert rep["ok"] and rep["n_expected"] == 16 and len(rep["links"]) == 16 and {x["status"] for x in rep["links"]} == {"created"} and rep["problems"] == []
    for arm in PP.ARMS:
        assert sorted(p.name for p in (w["farm"] / arm / "scans").iterdir()) == w["scenes"] and sorted(p.name for p in (w["farm"] / arm / "specs").iterdir()) == w["scenes"]      # plates only
        for sid in w["scenes"]:
            scan_dir = w["stock"][sid] if arm == "T0" else w["arms"] / arm / "scans" / sid
            assert (w["farm"] / arm / "scans" / sid).is_symlink() and os.readlink(w["farm"] / arm / "scans" / sid) == str(scan_dir)
            assert (w["farm"] / arm / "specs" / sid).is_symlink() and os.readlink(w["farm"] / arm / "specs" / sid) == str(scan_dir.parent.parent / "specs" / sid)      # <root>/specs/<scene>
            assert (w["farm"] / arm / "scans" / sid / "gt.json").is_file() and (w["farm"] / arm / "specs" / sid / "spec.json").is_file()
    assert os.readlink(w["farm"] / "T0" / "scans" / "s999002").startswith(str(w["root"] / "mf3dplate" / "pilot_v2" / "scans"))                               # the stock scenes come from two roots
    # gate G1 on all (arm, scene) pairs through the farm: the stock T0 specs are found next to the farm's scans, T6s finds its parent
    assert PP.main(["check", "--orig-root", str(w["farm"]), "--scenes", str(w["plates"]), "--out", str(tmp_path / "g1.json")]) == 0
    g1 = json.loads((tmp_path / "g1.json").read_text())
    assert g1["ok"] and g1["n_scans"] == 8 and g1["n_expected"] == 8 and g1["missing_scans"] == [] and g1["frames_per_arm"] == {"T0": [24], "T2": [32], "T6s": [48], "T6": [64]}
    assert all(r["scan"].startswith(str(w["farm"])) for r in g1["scans"]) and all(r["spec"].startswith(str(w["farm"])) for r in g1["scans"] if r["arm"] != "T6s")      # read through the farm, not around it
    #                                                                                                    (a T6s scan names its parent's arm directory in gt.json: find_spec reaches the same spec file there first)
    # variants are built through the farm and their own spec link resolves
    assert PP.main(["gen", "--scene", "s999002", "--orig-root", str(w["farm"]), "--out", str(tmp_path / "var")]) == 0
    v = tmp_path / "var" / "T0__RF" / "scans" / "s999002"
    assert (v / "par_pose.json").exists() and np.array_equal(spec_gt_poses(v), PP.load_inputs(w["farm"] / "T0" / "scans" / "s999002").G)
    assert PP.scan_dir_for("T0", "C0", "s999002", w["farm"], tmp_path / "var") == w["farm"] / "T0" / "scans" / "s999002"
    assert PP.main(["plan", "--tier", "1", "--arms", "T0,T2,T6s,T6", "--scene", "s999002", "--orig-root", str(w["farm"]), "--var-root", str(tmp_path / "var"), "--lists", str(tmp_path / "pl")]) == 0
    assert (tmp_path / "pl" / "T0__C0.s999002.txt").read_text() == f"T0__C0\t{w['farm'] / 'T0' / 'scans' / 's999002'}\n"
    # idempotent: nothing is created the second time, every link is the same
    before = {str(p): os.readlink(p) for p in w["farm"].rglob("*") if p.is_symlink()}
    assert PP.main(_farm_args(w, report=tmp_path / "farm2.json")) == 0
    rep2 = json.loads((tmp_path / "farm2.json").read_text())
    assert rep2["ok"] and {x["status"] for x in rep2["links"]} == {"exists"} and before == {str(p): os.readlink(p) for p in w["farm"].rglob("*") if p.is_symlink()} and len(before) == 16


def _break_missing_scan(w):
    import shutil
    shutil.rmtree(w["stock"]["s999002"])


def _break_missing_spec_json(w):
    (w["stock"]["s999001"].parent.parent / "specs" / "s999001" / "spec.json").unlink()


def _break_scan_without_frames(w):
    (w["arms"] / "T6" / "scans" / "s999001" / "frames.jsonl").unlink()


def _break_scene_not_listed(w):
    ln = (w["lists"] / "T2.txt").read_text().splitlines(keepends=True)
    (w["lists"] / "T2.txt").write_text("".join(x for x in ln if "s999002" not in x))


def _break_scene_listed_twice(w):
    t = (w["lists"] / "T6.txt").read_text()
    (w["lists"] / "T6.txt").write_text(t + t.splitlines()[0] + "\n")


def _break_list_missing(w):
    (w["lists"] / "T0.txt").unlink()


def _break_wrong_tag(w):
    (w["lists"] / "T6s.txt").write_text((w["lists"] / "T6s.txt").read_text().replace("T6s\t", "T6\t"))


def _break_malformed_line(w):
    (w["lists"] / "T2.txt").write_text((w["lists"] / "T2.txt").read_text() + "this line has no tab\n")


def _break_scan_not_under_scans(w):
    (w["lists"] / "T0.txt").write_text(f"T0\t{w['root'] / 'segbench'}/s999001\nT0\t{w['stock']['s999002']}\n")


@pytest.mark.parametrize("breaker,needle", [
    (_break_missing_scan, "s999002: target scan"), (_break_missing_spec_json, "target spec"), (_break_scan_without_frames, "T6 s999001: target scan"), (_break_scene_not_listed, "T2 s999002: not listed"),
    (_break_scene_listed_twice, "listed 2 times"), (_break_list_missing, "T0: the list"), (_break_wrong_tag, "is tagged 'T6'"), (_break_malformed_line, "are not '<arm><TAB><scan dir>'"),
    (_break_scan_not_under_scans, "is not a <root>/scans/<scene> directory"),
])
def test_farm_fails_loudly_and_makes_no_link_at_all_when_anything_is_wrong(tmp_path, capsys, breaker, needle):
    """A5: 'it must fail loudly if a target is missing': exit 1, a FARM FAIL line with every problem, the report written, and NOT ONE link made (no half farm for G1 to read)."""
    w = make_world(tmp_path)
    breaker(w)
    rc = PP.main(_farm_args(w, report=tmp_path / "farm.json"))
    out = capsys.readouterr().out
    rep = json.loads((tmp_path / "farm.json").read_text())
    assert rc == 1 and not rep["ok"] and rep["links"] == [] and any(needle in p for p in rep["problems"]), rep["problems"]
    assert "FARM FAIL" in out and needle in out and "no link was made" in out
    assert not w["farm"].exists()


def test_farm_refuses_to_replace_an_existing_entry_that_is_not_its_link(tmp_path):
    """Idempotent means 'the same link again', never an overwrite: a link with another target, or a real directory in the place of a link, fails the whole call (and leaves everything as it was)."""
    w = make_world(tmp_path)
    assert PP.main(_farm_args(w)) == 0
    link = w["farm"] / "T2" / "scans" / "s999001"
    link.unlink()
    link.symlink_to(w["arms"] / "T6" / "scans" / "s999001")                                              # a stale link to the wrong arm
    assert PP.main(_farm_args(w, report=tmp_path / "f.json")) == 1
    assert any("already points to" in p for p in json.loads((tmp_path / "f.json").read_text())["problems"]) and os.readlink(link) == str(w["arms"] / "T6" / "scans" / "s999001")
    link.unlink()
    link.mkdir()                                                                                         # a real directory
    assert PP.main(_farm_args(w, report=tmp_path / "f2.json")) == 1
    assert any("exists and is not a symbolic link" in p for p in json.loads((tmp_path / "f2.json").read_text())["problems"]) and link.is_dir() and not link.is_symlink()


def test_farm_resumes_after_a_partial_earlier_run_and_a_dangling_link_is_a_failure(tmp_path, monkeypatch):
    w = make_world(tmp_path)
    (w["farm"] / "T0" / "scans").mkdir(parents=True)
    (w["farm"] / "T0" / "scans" / "s999001").symlink_to(w["stock"]["s999001"])                         # one link of an interrupted run, the right one
    assert PP.main(_farm_args(w, report=tmp_path / "f.json")) == 0
    st = {(x["arm"], x["scene"], x["kind"]): x["status"] for x in json.loads((tmp_path / "f.json").read_text())["links"]}
    assert st[("T0", "s999001", "scans")] == "exists" and sum(v == "created" for v in st.values()) == 15
    # a target that disappears after the links are planned is caught by the resolution check of build_farm
    w2 = make_world(tmp_path / "second")
    real_plan = PP.farm_plan

    def plan_then_break(*a, **k):
        links, problems = real_plan(*a, **k)
        (w2["arms"] / "T2" / "scans" / "s999002" / "gt.json").unlink()
        return links, problems
    monkeypatch.setattr(PP, "farm_plan", plan_then_break)
    rep = PP.build_farm(w2["lists"], ["T2"], ["s999002"], w2["farm"])
    assert not rep["ok"] and any("does not resolve" in p for p in rep["problems"])


# ------------------------------------------------------------------------------------------------------------- the chain and the dual array (shell text, nothing is submitted)
SCRIPTS = Path(__file__).resolve().parents[2] / "scripts" / "bouchet"


def test_par_chain_dry_run_prints_the_chain_and_makes_no_ssh_call(tmp_path):
    import stat
    import subprocess
    fake = tmp_path / "bin"
    fake.mkdir()
    (fake / "ssh").write_text(f"#!/bin/bash\ntouch {tmp_path / 'ssh_was_called'}\nexit 1\n")
    (fake / "ssh").chmod((fake / "ssh").stat().st_mode | stat.S_IEXEC)
    env = dict(os.environ, PATH=f"{fake}:{os.environ['PATH']}")
    code = "/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/par/code_0123abcd"
    r = subprocess.run(["bash", str(SCRIPTS / "par_chain.sh"), "--dry-run", code], capture_output=True, text=True, env=env, timeout=60)
    assert r.returncode == 0 and not (tmp_path / "ssh_was_called").exists(), r.stderr[-500:]
    plans = [[c.strip() for c in ln[len("[plan] "):].split("|")] for ln in r.stderr.splitlines() if ln.startswith("[plan] ")]
    assert [p[0] for p in plans] == ["par_pre", "par_dual", "par_gen", "par_smoke", "par_vol_t1", "par_vol_t1b"]
    got = {p[0]: p[1:] for p in plans}
    assert [got[n][0] for n in ("par_pre", "par_dual", "par_gen", "par_smoke", "par_vol_t1", "par_vol_t1b")] == ["array none", "array 0-62%16", "array 0-20%16", "array 0-2%16", "array 0-20%16", "array 0-20%16"]
    assert all(v[1] == "4 CPU / 24G" and v[4] == "nice 2000" for v in got.values())                       # 4 CPUs, 24 GB, nice 2000 for every job (A3 item 13)
    assert {n: v[2] for n, v in got.items()} == {"par_pre": "--time 00:40:00", "par_dual": "--time 00:30:00", "par_gen": "--time 00:10:00", "par_smoke": "--time 00:30:00", "par_vol_t1": "--time 01:20:00", "par_vol_t1b": "--time 01:20:00"}
    assert {n: v[3] for n, v in got.items()} == {"par_pre": "planned <0.2 task-hours", "par_dual": "planned 3.3 (4.2 with margin) task-hours", "par_gen": "planned <0.1 task-hours", "par_smoke": "planned 0.40 (0.50 with margin) task-hours",
                                                  "par_vol_t1": "planned 7.48 (9.35 with margin) task-hours", "par_vol_t1b": "planned 7.4 (9.3 with margin) task-hours"}
    assert {n: v[5] for n, v in got.items()} == {"par_pre": "first", "par_dual": "afterok DRY_par_pre", "par_gen": "afterok DRY_par_pre, afterany DRY_par_dual", "par_smoke": "afterok DRY_par_gen", "par_vol_t1": "afterok DRY_par_smoke",
                                                  "par_vol_t1b": "afterok DRY_par_vol_t1"}
    cmds = {ln.split("--job-name=")[1].split()[0]: ln for ln in r.stderr.splitlines() if ln.startswith("[dry-run] ssh bouchet ") and "--job-name=" in ln}
    assert len(cmds) == 6 and all("--kill-on-invalid-dep=yes" in cmds[n] and "--export=ALL" in cmds[n] for n in cmds if n != "par_pre") and "--kill-on-invalid-dep" not in cmds["par_pre"]
    # A4 item 2: one array at a time: par_pre, then par_dual, then par_gen -> par_smoke -> tier 1 -> tier 1b; par_gen waits for par_pre (afterok) AND for the end of par_dual whatever its outcome (afterany)
    deps = {n: (cmds[n].split("--dependency=")[1].split()[0] if "--dependency=" in cmds[n] else None) for n in cmds}
    assert deps == {"par_pre": None, "par_dual": "afterok:DRY_par_pre", "par_gen": "afterok:DRY_par_pre,afterany:DRY_par_dual", "par_smoke": "afterok:DRY_par_gen", "par_vol_t1": "afterok:DRY_par_smoke", "par_vol_t1b": "afterok:DRY_par_vol_t1"}
    order = ["par_pre", "par_dual", "par_gen", "par_smoke", "par_vol_t1", "par_vol_t1b"]
    assert all(f"DRY_{before}" in deps[after] for before, after in zip(order, order[1:]))                  # every wave starts after the one before it: no two arrays run together
    assert [n for n in deps if "afterany" in (deps[n] or "")] == ["par_gen"] and "afterok:DRY_par_dual" not in deps["par_gen"]          # a failed dual task never blocks the pose study; nothing else is afterany
    assert "ARMS=T2,T6s,T6 SCENES=" in cmds["par_dual"] and "par_dual.sbatch" in cmds["par_dual"] and "TIER=1b" in cmds["par_vol_t1b"] and "TIER=1 " in cmds["par_vol_t1"] and "TIER=smoke" in cmds["par_smoke"] and "ARMS=T0,T6" in cmds["par_smoke"]
    assert all(cmds[n].count("ARMS=") == 1 for n in cmds) and "ARMS=T0,T2,T6s,T6" in cmds["par_pre"] and "ARMS=T0,T2,T6s,T6" in cmds["par_vol_t1b"]             # one ARMS per job: its own, else the default
    assert "cluster_wait.sh --chain DRY_par_pre,DRY_par_dual,DRY_par_gen,DRY_par_smoke,DRY_par_vol_t1,DRY_par_vol_t1b --max-minutes 110" in r.stdout          # the whole chain, in the order of the waves
    assert "cluster_wait.sh --jobs DRY_par_dual --ignore-fail --max-minutes 60" in r.stdout and "cluster_wait.sh --chain DRY_par_gen,DRY_par_smoke,DRY_par_vol_t1,DRY_par_vol_t1b --max-minutes 110" in r.stdout      # the fallback when a dual task fails
    assert "cluster_wait.sh --chain DRY_par_pre,DRY_par_dual --max-minutes 110" in r.stdout                                                                       # the dual table needs these two only
    S_ = "/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36"
    assert all(f" ORIG={S_}/par/orig VAR={S_}/par/arms " in cmds[n] for n in cmds) and not any("lowring/arms" in cmds[n] for n in cmds)                       # A5: every job reads the original scans through the link farm
    assert f"{S_}/par/pre/farm.json" in r.stdout
    bad = subprocess.run(["bash", str(SCRIPTS / "par_chain.sh"), "--dry-run", "/tmp/not_a_code_dir"], capture_output=True, text=True, env=env, timeout=60)
    assert bad.returncode == 64 and not (tmp_path / "ssh_was_called").exists()


CODE_DIR = "/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/par/code_0123abcd"
S_CLUSTER = "/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36"


def _fake_cluster(tmp_path, sacct_out="par_dual|RUNNING"):
    """A fake `ssh` on the PATH that answers the remote commands of par_chain.sh and logs every one (nothing leaves this machine): sbatch prints 1001, 1002, ...; `sacct -j` prints `sacct_out`; the
    pre-check `wc -l` prints 21; everything else succeeds silently.  Returns (env, log path)."""
    import stat
    bindir = tmp_path / "fakebin"
    bindir.mkdir()
    log = tmp_path / "ssh_log.txt"
    script = """#!/bin/bash
cmd="${@: -1}"
printf '%s\\n' "$cmd" >> @LOG@
case "$cmd" in
  *"sbatch --parsable"*) n=$(( $(cat @CNT@ 2>/dev/null || echo 1000) + 1 )); echo $n > @CNT@; echo $n ;;
  *"sacct -j"*) echo '@SACCT@' ;;
  *"wc -l <"*) echo 21 ;;
  *) : ;;
esac
exit 0
""".replace("@LOG@", str(log)).replace("@CNT@", str(tmp_path / "counter")).replace("@SACCT@", sacct_out)
    (bindir / "ssh").write_text(script)
    (bindir / "ssh").chmod((bindir / "ssh").stat().st_mode | stat.S_IEXEC)
    return dict(os.environ, PATH=f"{bindir}:{os.environ['PATH']}", PAR_LOCK=str(tmp_path / "lock"), PAR_JITTER_MS="0"), log


def _sbatch_calls(log):
    """[(job name, dependency or None, command)] of the submissions in an ssh log, in order."""
    out = []
    for ln in log.read_text().splitlines():
        if "sbatch --parsable" in ln:
            out.append((ln.split("--job-name=")[1].split()[0], ln.split("--dependency=")[1].split()[0] if "--dependency=" in ln else None, ln))
    return out


def test_par_chain_dry_run_with_an_earlier_dual_job_leaves_par_dual_out_and_waits_for_it(tmp_path):
    """A5 / A4 item 2: `--dual-job ID` = the dual array was submitted on its own: no par_dual here, par_gen is afterok par_pre AND afterany ID, one array at a time, the wait does not list the dual job."""
    import subprocess
    env, log = _fake_cluster(tmp_path)
    r = subprocess.run(["bash", str(SCRIPTS / "par_chain.sh"), "--dry-run", "--dual-job", "35745427", CODE_DIR], capture_output=True, text=True, env=env, timeout=60)
    assert r.returncode == 0 and not log.exists(), r.stderr[-500:]                                      # a dry run never calls ssh (not even the check of the job id)
    plans = [[c.strip() for c in ln[len("[plan] "):].split("|")] for ln in r.stderr.splitlines() if ln.startswith("[plan] ")]
    assert [p[0] for p in plans] == ["par_pre", "par_gen", "par_smoke", "par_vol_t1", "par_vol_t1b"]
    got = {p[0]: p[1:] for p in plans}
    assert [got[n][0] for n in got] == ["array none", "array 0-20%16", "array 0-2%16", "array 0-20%16", "array 0-20%16"]
    assert all(v[1] == "4 CPU / 24G" and v[4] == "nice 2000" for v in got.values())
    assert {n: v[2] for n, v in got.items()} == {"par_pre": "--time 00:40:00", "par_gen": "--time 00:10:00", "par_smoke": "--time 00:30:00", "par_vol_t1": "--time 01:20:00", "par_vol_t1b": "--time 01:20:00"}
    assert {n: v[5] for n, v in got.items()} == {"par_pre": "first", "par_gen": "afterok DRY_par_pre, afterany 35745427", "par_smoke": "afterok DRY_par_gen", "par_vol_t1": "afterok DRY_par_smoke", "par_vol_t1b": "afterok DRY_par_vol_t1"}
    cmds = {ln.split("--job-name=")[1].split()[0]: ln for ln in r.stderr.splitlines() if ln.startswith("[dry-run] ssh bouchet ") and "--job-name=" in ln}
    assert list(cmds) == ["par_pre", "par_gen", "par_smoke", "par_vol_t1", "par_vol_t1b"] and not any("par_dual" in c for c in cmds.values())
    assert "--dependency=afterok:DRY_par_pre,afterany:35745427 " in cmds["par_gen"] and "--kill-on-invalid-dep=yes" in cmds["par_gen"] and "--array=0-20%16" in cmds["par_gen"]
    assert all(f" ORIG={S_CLUSTER}/par/orig " in c and "--export=ALL" in c for c in cmds.values()) and not any("--gres" in c or "gpu" in c.lower() for c in cmds.values())
    wait_line = r.stdout.split("ONE background wait")[1].splitlines()[1]
    assert "cluster_wait.sh --chain DRY_par_pre,DRY_par_gen,DRY_par_smoke,DRY_par_vol_t1,DRY_par_vol_t1b --max-minutes 110" in wait_line and "35745427" not in wait_line
    assert "cluster_wait.sh --jobs 35745427 --ignore-fail" in r.stdout
    for args in (["--dual-job", "abc", CODE_DIR], ["--dual-job", CODE_DIR], ["--dual-job=", CODE_DIR], ["--dual-job=12x", CODE_DIR], ["--dual-job", "", CODE_DIR]):
        b = subprocess.run(["bash", str(SCRIPTS / "par_chain.sh"), "--dry-run"] + args, capture_output=True, text=True, env=env, timeout=60)
        assert b.returncode == 64, (args, b.stderr)                                                      # never a silent fall back to submitting a second dual array
    missing = subprocess.run(["bash", str(SCRIPTS / "par_chain.sh"), "--dry-run", CODE_DIR, "--dual-job"], capture_output=True, text=True, env=env, timeout=60)
    assert missing.returncode == 64 and "needs a job id" in missing.stderr and not log.exists()


def test_par_chain_submits_the_five_jobs_after_checking_the_earlier_dual_job(tmp_path):
    """The REAL path of par_chain.sh (not a dry run) against a fake ssh: the id check, the order and dependencies of the submissions, the ids passed on, the STATUS line."""
    import subprocess
    env, log = _fake_cluster(tmp_path)
    r = subprocess.run(["bash", str(SCRIPTS / "par_chain.sh"), "--dual-job", "35745427", CODE_DIR], capture_output=True, text=True, env=env, timeout=120)
    assert r.returncode == 0, r.stderr[-800:]
    calls = _sbatch_calls(log)
    assert [c[0] for c in calls] == ["par_pre", "par_gen", "par_smoke", "par_vol_t1", "par_vol_t1b"]
    assert [c[1] for c in calls] == [None, "afterok:1001,afterany:35745427", "afterok:1002", "afterok:1003", "afterok:1004"]
    text = log.read_text()
    assert text.count("sacct -j 35745427") == 1 and not any("par_dual" in c[2] for c in calls) and "nightgen" not in text and "squeue" not in text         # (the pre-check only tests that the deploy holds the file)
    assert text.index("sacct -j 35745427") < text.index("sbatch --parsable")                              # the dual job is checked before anything is submitted
    assert "JOBS par_pre=1001 par_dual=35745427 par_gen=1002 par_smoke=1003 par_vol_t1=1004 par_vol_t1b=1005" in r.stdout and "cluster_wait.sh --chain 1001,1002,1003,1004,1005 --max-minutes 110" in r.stdout
    assert "CHAIN SUBMITTED par_pre=1001 par_dual=35745427(earlier" in text and "par_gen=1002 par_smoke=1003 par_vol_t1=1004 par_vol_t1b=1005" in text
    assert all(f" ORIG={S_CLUSTER}/par/orig " in c[2] for c in calls)


def test_par_chain_without_dual_job_still_submits_par_dual_after_par_pre(tmp_path):
    import subprocess
    env, log = _fake_cluster(tmp_path)
    r = subprocess.run(["bash", str(SCRIPTS / "par_chain.sh"), CODE_DIR], capture_output=True, text=True, env=env, timeout=120)
    assert r.returncode == 0, r.stderr[-800:]
    calls = _sbatch_calls(log)
    assert [c[0] for c in calls] == ["par_pre", "par_dual", "par_gen", "par_smoke", "par_vol_t1", "par_vol_t1b"]
    assert [c[1] for c in calls] == [None, "afterok:1001", "afterok:1001,afterany:1002", "afterok:1003", "afterok:1004", "afterok:1005"]
    text = log.read_text()
    assert "sacct" not in text and "nightgen/manifest.jsonl" in text and "par_dual.sbatch" in calls[1][2] and "--array=0-62%16" in calls[1][2]
    assert "cluster_wait.sh --chain 1001,1002,1003,1004,1005,1006 --max-minutes 110" in r.stdout


@pytest.mark.parametrize("sacct_out", ["", "other_job|RUNNING", "par_gen|COMPLETED"])
def test_par_chain_refuses_a_dual_job_id_that_is_not_a_par_dual_job(tmp_path, sacct_out):
    """An id that does not exist (sacct prints nothing) or is another job would be 'ended' for Slurm at once and par_gen would overlap the dual array: nothing may be submitted."""
    import subprocess
    env, log = _fake_cluster(tmp_path, sacct_out=sacct_out)
    r = subprocess.run(["bash", str(SCRIPTS / "par_chain.sh"), "--dual-job", "35745427", CODE_DIR], capture_output=True, text=True, env=env, timeout=120)
    assert r.returncode == 1 and "is not a par_dual job" in r.stderr and "nothing was submitted" in r.stderr
    assert _sbatch_calls(log) == [] and "mkdir" not in log.read_text()


def test_every_par_script_reads_the_original_scans_through_the_link_farm():
    """A5: ORIG defaults to $S/par/orig in every par_ script; none still defaults to the lowring arms directory (where T0 is not)."""
    for name in ("par_pre.sbatch", "par_gen.sbatch", "par_vol.sbatch", "par_cons.sbatch", "par_dual.sbatch"):
        text = (SCRIPTS / name).read_text()
        assert "ORIG=${ORIG:-$S/par/orig}" in text and "ORIG:-$S/lowring/arms" not in text, name
    chain = (SCRIPTS / "par_chain.sh").read_text()
    assert "ORIG=$OUT/orig" in chain and "ORIG=$S/lowring/arms" not in chain


@pytest.mark.parametrize("farm_rc,check_rc,want_rc,want_check_called,want_text", [
    (0, 0, 0, True, "farm /nfs"), (0, 1, 1, True, "rc=1"), (1, 0, 4, False, "link farm FAILED rc=1"), (2, 0, 4, False, "link farm FAILED rc=2"),
])
def test_par_pre_builds_the_farm_before_g1_and_stops_when_it_fails(tmp_path, farm_rc, check_rc, want_rc, want_check_called, want_text):
    """The tail of par_pre.sbatch as it is, with a stub in place of python: the farm comes first, a failed farm is exit 4 and G1 is not run, otherwise the exit code is G1's."""
    import subprocess
    lines = (SCRIPTS / "par_pre.sbatch").read_text().splitlines()
    a = next(i for i, ln in enumerate(lines) if ln.startswith("python -u -m eval.par_posereal farm"))
    assert lines[a - 1].startswith("done < ") and not any("eval.par_posereal check" in ln for ln in lines[:a])           # nothing is checked before the farm exists
    assert "--lists $LISTS" in lines[a] and "--scenes $SCENES" in lines[a] and "--out $ORIG" in lines[a] and "--report $OUT/pre/farm.json" in lines[a]
    stub = ("python() { case \"$*\" in *' farm '*) echo FARM_CALLED >> %s; return %d ;; *' check '*) echo CHECK_CALLED >> %s; return %d ;; esac; }\n"
            % (tmp_path / "calls", farm_rc, tmp_path / "calls", check_rc))
    snippet = "set -uo pipefail\n" + stub + f"S0=$(date +%s); LISTS=/l; ARMS=T0,T2,T6s,T6; SCENES=/s; ORIG=/nfs/orig; OUT={tmp_path}\n" + "\n".join(lines[a:]) + "\n"
    r = subprocess.run(["bash", "-c", snippet], capture_output=True, text=True, timeout=30)
    assert r.returncode == want_rc, (r.returncode, r.stdout, r.stderr)
    calls = (tmp_path / "calls").read_text().split()
    assert calls == (["FARM_CALLED", "CHECK_CALLED"] if want_check_called else ["FARM_CALLED"])
    assert want_text in (tmp_path / "STATUS.md").read_text().splitlines()[-1]


def test_par_dual_has_the_resources_and_the_runner_options_of_the_amendment():
    """A2 item 3 / A3 item 13: the same account, partition, CPUs, memory and nice as par_vol.sbatch, 2 BLAS threads, `eval.corrfit_dual_run --paths ... --poses pipeline --depth pipeline --masks gt` unchanged."""
    def header(name):
        return {ln.split("=")[0]: ln.split("=", 1)[1] for ln in (SCRIPTS / name).read_text().splitlines() if ln.startswith("#SBATCH ")}
    dual, vol = header("par_dual.sbatch"), header("par_vol.sbatch")
    for k in ("#SBATCH --account", "#SBATCH --partition", "#SBATCH --cpus-per-task", "#SBATCH --mem", "#SBATCH --nice"):
        assert dual[k] == vol[k], k
    assert (dual["#SBATCH --account"], dual["#SBATCH --partition"], dual["#SBATCH --cpus-per-task"], dual["#SBATCH --mem"], dual["#SBATCH --nice"]) == ("cpsc4900", "day", "4", "24G", "2000")
    assert dual["#SBATCH --job-name"] == "par_dual" and dual["#SBATCH --time"] == "00:30:00" and "par/logs/%x-%A_%a.out" in dual["#SBATCH --output"]
    text = (SCRIPTS / "par_dual.sbatch").read_text()
    assert "OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2" in text
    assert "python -u -m eval.corrfit_dual_run --paths --list \"$LIST\" --out \"$DUAL/$ARM\" --poses pipeline --depth pipeline --masks gt --retry-errors" in text and "--force-all" not in text
    assert "dual_ppipeline_dpipeline_adopted" in text and "$ORIG/$ARM/scans/$SID" in text and "OUT=${OUT:-$S/par}" in text and "DUAL=$OUT/dual" in text


@pytest.mark.parametrize("gate_out,gate_rc,rc_in,want_rc,want_g5", [
    ("G5 PASS {'T2': ('PASS', 1e-13, 5)} env_drift False stop False", 0, 0, 0, "PASS"),
    ("G5 PASS_ENV_DRIFT {'T2': ('PASS_ENV_DRIFT', 1e-06, 5)} env_drift True stop False", 0, 0, 0, "PASS_ENV_DRIFT"),
    ("G5 NA {} env_drift False stop False", 0, 0, 0, "NA"),
    ("G5 STOP {'T6s': ('STOP', 0.0, 4)} env_drift False stop True", 3, 0, 0, "STOP"),                  # a STOP on the grade is recorded, not a failed task
    ("G5 STOP {'T2': ('STOP', None, 0)} env_drift False stop True", 4, 0, 6, "STOP"),                  # a requested pair without a dual result is a failed task
    ("", 1, 0, 7, "unknown"),                                                                          # the gate crashed
    ("", 137, 0, 7, "unknown"),
    ("", 0, 0, 7, "unknown"),                                                                          # exit 0 but no grade printed: not trusted
    ("traceback noise\nG5 PASS {} env_drift False stop False\nG5 STOP {} x", 0, 0, 0, "PASS"),         # the first G5 line wins
    ("G5 PASS {} env_drift False stop False", 0, 6, 6, "none"),                                        # the run itself failed: the gate is not called, rc stays
])
def test_par_dual_tail_records_the_grade_and_fails_only_on_a_failed_run_or_gate(tmp_path, gate_out, gate_rc, rc_in, want_rc, want_g5):
    """The tail of par_dual.sbatch as it is (from `G5=none` to `exit $rc`), with a stub in place of python: which exit code and which STATUS line each outcome of the G5 gate gives."""
    import subprocess
    lines = (SCRIPTS / "par_dual.sbatch").read_text().splitlines()
    a = next(i for i, ln in enumerate(lines) if ln.startswith("G5=none"))
    status = tmp_path / "STATUS.md"
    (tmp_path / "gate_stdout.txt").write_text(gate_out + ("\n" if gate_out else ""))
    stub = f"python() {{ cat {tmp_path / 'gate_stdout.txt'}; return {gate_rc}; }}\n"                 # the only python call of the tail is the gate
    snippet = ("set -uo pipefail\n" + stub + f"rc={rc_in}; S0=$(date +%s); DUAL=/d; ARM=T2; SID=s1; CODE=/c; OUT={tmp_path}; JID=7; K=3\n" + "\n".join(lines[a:]) + "\n")
    r = subprocess.run(["bash", "-c", snippet], capture_output=True, text=True, timeout=30)
    line = status.read_text().strip().splitlines()[-1]
    assert r.returncode == want_rc, (r.returncode, r.stdout, r.stderr)
    assert f" rc={want_rc} g5={want_g5} " in line and "par_dual job" in line and "arm T2 scene s1" in line, line


def test_par_dual_task_index_maps_to_every_arm_and_scene_pair_exactly_once(tmp_path):
    """The lines of par_dual.sbatch that turn the array index into (arm, scene), run as they are for K = 0 .. 62 (the plates list: 21 scenes) and beyond."""
    import subprocess
    lines = (SCRIPTS / "par_dual.sbatch").read_text().splitlines()
    a = next(i for i, ln in enumerate(lines) if ln.startswith("NSC=$(awk"))
    b = next(i for i, ln in enumerate(lines) if ln.startswith("SID=$(awk"))
    snippet = "set -uo pipefail\n" + "\n".join(lines[a:b + 1]) + '\necho "$ARM $SID"\n'
    scenes = [f"s9{i:05d}" for i in range(21)]
    (tmp_path / "plates.txt").write_text("\n".join(f"{s}\textra column" for s in scenes) + "\n")
    got = []
    for k in range(63):
        r = subprocess.run(["bash", "-c", snippet], capture_output=True, text=True, env=dict(os.environ, SCENES=str(tmp_path / "plates.txt"), ARMS="T2,T6s,T6", K=str(k)), timeout=30)
        assert r.returncode == 0, (k, r.stderr)
        got.append(tuple(r.stdout.split()))
    assert got == [(arm, s) for arm in ("T2", "T6s", "T6") for s in scenes] and len(set(got)) == 63
    over = subprocess.run(["bash", "-c", snippet], capture_output=True, text=True, env=dict(os.environ, SCENES=str(tmp_path / "plates.txt"), ARMS="T2,T6s,T6", K="63"), timeout=30)
    assert over.returncode == 2 and "beyond 3 arms x 21 scenes" in over.stdout
    four = subprocess.run(["bash", "-c", snippet], capture_output=True, text=True, env=dict(os.environ, SCENES=str(tmp_path / "plates.txt"), ARMS="T0,T2,T6s,T6", K="42"), timeout=30)
    assert four.returncode == 2 and "T0 is not run by the dual job" in four.stdout                      # the generic four-arm ARMS of the other par_ jobs must not shift the array onto the wrong arms
    (tmp_path / "empty.txt").write_text("")
    none = subprocess.run(["bash", "-c", snippet], capture_output=True, text=True, env=dict(os.environ, SCENES=str(tmp_path / "empty.txt"), ARMS="T2,T6s,T6", K="0"), timeout=30)
    assert none.returncode == 2 and "no scenes" in none.stdout
    assert "--array=0-62%16" in (SCRIPTS / "par_dual.sbatch").read_text() and "3 arms x 21 scenes = 63 tasks" in (SCRIPTS / "par_dual.sbatch").read_text()


# ------------------------------------------------------------------------------------------------------------- real data (skipped when the local copies are absent)
STOCK_SCANS = Path(os.environ.get("PAR_TEST_STOCK", "/home/nate/data/foodseg/scans"))
STOCK_ROOT = Path(os.environ.get("PAR_TEST_STOCK_ROOT", "/home/nate/data/foodseg_main/lowring/stock_root"))
T2_META = Path(os.environ.get("PAR_TEST_T2", "/home/nate/data/foodseg_main/lowring/arm_meta"))
PLATES = ["s901000", "s901004", "s902000", "s902016", "s902056"]


@pytest.mark.skipif(not (STOCK_SCANS / PLATES[0] / "gt.json").exists() or not (STOCK_ROOT / "specs" / PLATES[0] / "spec.json").exists(), reason="local stock scans / specs absent")
@pytest.mark.parametrize("sid", PLATES)
def test_real_t0_scan_gate_g1_and_variants(sid, tmp_path, monkeypatch):
    """T0 = the stock 24-frame scans: the generator at stock parameters reproduces the published exported poses; kappa = 0 is the spec GT; G_fix = stock at N = 24."""
    monkeypatch.setenv("GSR_GEN", str(STOCK_ROOT))
    rec = PP.check_scan(STOCK_SCANS / sid, integrity=False)
    assert rec["ok"], rec["reasons"]
    assert rec["N"] == 24 and rec["dev_stock"] < 1e-9 and rec["dev_kappa0"] == 0.0 and rec["recipe"] is None
    inp = PP.load_inputs(STOCK_SCANS / sid)
    assert np.abs(PP.make_poses(inp, PP.Cond("x", "gen", 0, growth="fix"))[0] - np.array([r["transform"] for r in inp.rows])).max() < 1e-9
    rf, info = PP.make_poses(inp, PP.CONDS["RF"])
    assert info["anchor"]["up_tilt_after_deg"] < 1e-9 and info["anchor"]["up_tilt_before_deg"] > 0.0
    assert PP.qa_summary(rf, inp.G)["raw_t_med"] > 0
    H = pytest.importorskip("eval.posefix_harness")                      # the anchor against the library function on the real scan (full scan, unscaled drift: the harness GT is exact here)
    pytest.importorskip("pipeline.synth.lidar")
    E = np.array([r["transform"] for r in inp.rows], float)
    got, _ = PP.gravity_anchor(E, inp.G, inp.gt["table_plane_arkit"]["normal"], inp.gt["table_plane_arkit"]["point"])
    assert np.abs(got - H.gravity_anchored_exported(STOCK_SCANS / sid)).max() < 1e-9


@pytest.mark.skipif(not (T2_META / "T2" / PLATES[2] / "gt.json").exists() or not (T2_META / "T2_specs" / PLATES[2] / "spec.json").exists(), reason="local T2 arm metadata absent")
@pytest.mark.parametrize("sid", PLATES[2:])
def test_real_t2_scan_gate_g1(sid, tmp_path):
    """T2 = the 24 stock frames + 8 appended: 32 frames, N = 32, shared frames unchanged; the stock regeneration reproduces its exported poses."""
    root = tmp_path / "arms" / "T2"
    (root / "scans").mkdir(parents=True)
    (root / "scans" / sid).symlink_to(T2_META / "T2" / sid)
    (root / "specs").symlink_to(T2_META / "T2_specs")
    rec = PP.check_scan(root / "scans" / sid, integrity=False)
    assert rec["ok"], rec["reasons"]
    assert rec["N"] == 32 and rec["n_rows"] == 32 and rec["dev_stock"] < 1e-9 and rec["dev_kappa0"] == 0.0
    inp = PP.load_inputs(root / "scans" / sid)
    lam = PP.make_poses(inp, PP.CONDS["R2"])[1]["lam"]
    assert lam == pytest.approx(np.sqrt(24 / 32))
