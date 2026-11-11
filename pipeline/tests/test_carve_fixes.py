"""Opt-in carve fixes: A all views, B food-centred gate, C derived hull-offset model (defaults unchanged)."""
import inspect
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))


def test_defaults_unchanged():
    """Carve-stack default = all views + shell model + hidden 'frac' (resolved inside _run from None); carve_legacy is off by default."""
    import foodscan.run_meal as rm
    p = inspect.signature(rm._run).parameters
    assert (p["carve_view_stride"].default, p["carve_gate_centre"].default, p["carve_shell_model"].default, p["carve_hidden_model"].default,
            p["carve_legacy"].default) == (None, "food", None, None, False)


def test_default_equals_explicit_flags_and_legacy_differs():
    """run(volume='auto') with no carve kwargs == explicit stride 1 + shell model + frac; carve_legacy == explicit stride 2 + constant shell, no hidden model."""
    import open3d as o3d
    import foodscan.run_meal as rm
    from eval.mf3d_to_scan import render_scan
    box = o3d.geometry.TriangleMesh.create_box(0.06, 0.05, 0.04).translate([-0.03, -0.025, 0])
    box.compute_vertex_normals()
    with tempfile.TemporaryDirectory() as d:
        render_scan(box, Path(d), "box", {}, "box", np.random.default_rng(0), rgb_w=320, depth_noise=0.002)
        scan = Path(d) / "orbit" / "box"
        kw = dict(names=["box"], nutrition=False, poses="arkit", volume="auto", pose_refine=False, support_local=False)   # carve stack only
        vol = lambda **k: rm.run(scan, **kw, **k)["totals"]["volume_ml"]  # noqa: E731
        default = vol()
        assert default == vol(carve_view_stride=1, carve_shell_model=True, carve_hidden_model="frac")
        legacy = vol(carve_legacy=True)
        assert legacy == vol(carve_view_stride=2, carve_shell_model=False, carve_hidden_model="none", fuse_stride=2, fuse_min_conf=2)   # legacy keeps the fixed fuse stride 2 / conf 2 (the view policy picks stride 1 on this 24-view orbit)
        assert legacy != default
    import pytest
    with pytest.raises(ValueError):
        rm._run(Path("/nonexistent"), carve_shell_mm=0.5)       # constant-shell option on the new stack fails loudly (before reading the scan)


def test_hull_offset_limits():
    from foodscan.volume import hull_shell_offset
    m = 0.002
    ones = np.ones((1, 12))
    assert abs(hull_shell_offset(ones, 1e-5, m, 2)[0] - m) < 0.03 * m              # noise-free, head-on: the margin shell
    assert abs(hull_shell_offset(0.5 * ones, 1e-5, m, 2)[0] - 0.5 * m) < 0.03 * m  # oblique: shell shrinks with cos
    assert hull_shell_offset(ones, 0.004, m, 2)[0] < hull_shell_offset(ones, 0.0005, m, 2)[0]   # noise erodes it
    few = np.array([[1.0, 0.8, -0.2, -0.5]])
    assert np.isnan(hull_shell_offset(few[:, :1], 0.001, m, 2)[0])                 # < min_votes cameras see it: not carved
    cos = np.array([[0.9, 0.7, 0.5, 0.3, 0.8, 0.6]])
    t_lo, t_hi = (hull_shell_offset(cos, 0.002, mm, 2)[0] for mm in (0.0044, 0.0046))
    assert abs(t_hi - t_lo) < 0.2e-3                                               # slope <= 1: no step across the old 4.5 mm switch (0.7 mm)


def test_model_beats_constant_shell_on_a_sphere():
    import test_volume_carve as T
    from foodscan import volume as V
    T.R = 0.03
    views, pts = T._orbit(np.random.default_rng(0), 0.002)
    sig = V.depth_noise_sigma(views, T.Z)
    m = V.carve_margin(sig)
    true = 4 / 3 * np.pi * T.R ** 3 * 1e6
    ml, info = V.carve_item_volume(pts, T.Z, views, margin=m, interface=True)
    assert 0.5 < info["interface"]["area_m2"] / (4 * np.pi * T.R ** 2) < 1.5          # boundary area is about the sphere's
    shell = V.carve_shell_corrected_ml(ml, m * 1e3)
    model = V.carve_shell_model_ml(ml, info["interface"], views, sig, m, info["min_votes"])
    assert abs(model / true - 1) < 0.04 and abs(model / true - 1) < abs(shell / true - 1)
    assert V.carve_shell_model_ml(ml, None, views, sig, m, 2) == ml and V.carve_shell_model_ml(ml, info["interface"], views, None, m, 2) == ml


def test_food_centred_gate():
    import open3d as o3d
    import foodscan.run_meal as rm
    from eval.mf3d_to_scan import render_scan
    box = o3d.geometry.TriangleMesh.create_box(0.06, 0.05, 0.04).translate([-0.03, -0.025, 0])
    box.compute_vertex_normals()
    centres, save = [], rm.auto_carve
    rm.auto_carve = lambda views, sigma, centre, plane, **k: (centres.append(np.asarray(centre)), save(views, sigma, centre, plane, **k))[1]
    try:
        with tempfile.TemporaryDirectory() as d:
            render_scan(box, Path(d), "box", {}, "box", np.random.default_rng(0), rgb_w=320, depth_noise=0.002)
            scan = Path(d) / "orbit" / "box"
            r0 = rm.run(scan, names=["box"], nutrition=False, poses="arkit", volume="auto", carve_gate_centre="all", carve_legacy=True)
            assert not centres and "gate_centre" not in r0["support"]["carve"]      # old behaviour: run_meal does not re-gate
            r1 = rm.run(scan, names=["box"], nutrition=False, poses="arkit", volume="auto", pose_refine=False, support_local=False)    # defaults: food centre
    finally:
        rm.auto_carve = save
    assert len(centres) == 1 and r1["support"]["carve"]["gate_centre"] == "food"
    v0, v1 = r0["totals"]["volume_ml"], r1["totals"]["volume_ml"]
    assert r1["support"]["carve"]["used"] and abs(v1 / v0 - 1) < 0.1                # box: same centre, stride 1 changes little


def test_refine_and_support_local_default_resolution():
    """Pose refine + support-local are default on with the built-in kwargs; carve_legacy turns both off; an explicit bool wins."""
    import foodscan.run_meal as rm
    p = inspect.signature(rm._run).parameters
    assert p["pose_refine"].default is None and p["support_local"].default is None
    assert rm._resolve_defaults(False, None, None, None) == (True, True, rm.POSE_REFINE_DEFAULT_KW)
    assert rm._resolve_defaults(False, None, None, {}) == (True, True, rm.POSE_REFINE_DEFAULT_KW)
    assert rm._resolve_defaults(True, None, None, None)[:2] == (False, False)
    assert rm._resolve_defaults(True, True, True, None)[:2] == (True, True)                # explicit overrides legacy
    assert rm._resolve_defaults(False, False, False, None)[:2] == (False, False)
    assert rm._resolve_defaults(False, None, None, {"win": 9})[2] == {"win": 9}            # explicit non-empty kwargs replace the built-ins
    assert rm.POSE_REFINE_DEFAULT_KW == {"use_masks": True, "raw": True, "stride": 2, "win": 5, "w_sil": 1, "w_obj": 1.0, "rule": "object"}


def test_cli_flags_resolve(monkeypatch):
    """--no-pose-refine / --no-support-local / --carve-legacy / --mask-evidence reach run() as the right pose_refine / support_local values
    (None = default resolution, which _resolve_defaults turns into off under carve_legacy)."""
    import foodscan.run_meal as rm
    seen = {}
    monkeypatch.setattr(rm, "run", lambda scan_dir, **kw: seen.update(kw) or {})
    for argv, want in (([], (None, None)), (["--no-pose-refine"], (False, None)), (["--no-support-local"], (None, False)),
                       (["--pose-refine", "--support-local"], (True, True)), (["--carve-legacy"], (None, None)),
                       (["--mask-evidence"], (None, True)), (["--mask-evidence", "--no-support-local"], (None, False))):
        monkeypatch.setattr(sys, "argv", ["run_meal", "scan"] + argv)
        rm.main()
        assert (seen["pose_refine"], seen["support_local"]) == want, (argv, seen["pose_refine"], seen["support_local"])
        assert seen["carve_legacy"] == ("--carve-legacy" in argv)
    assert rm._resolve_defaults(True, None, None, None)[:2] == (False, False)


def test_maskless_default_run():
    """No-flag run on a maskless scan: refine runs depth-only (noted), support-local is skipped quietly (recorded, no crash)."""
    import open3d as o3d
    import foodscan.run_meal as rm
    from eval.mf3d_to_scan import render_scan
    box = o3d.geometry.TriangleMesh.create_box(0.06, 0.05, 0.04).translate([-0.03, -0.025, 0])
    box.compute_vertex_normals()
    with tempfile.TemporaryDirectory() as d:
        render_scan(box, Path(d), "box", {}, "box", np.random.default_rng(0), rgb_w=320, depth_noise=0.002)
        scan = Path(d) / "orbit" / "box"
        r = rm.run(scan, names=["box"], nutrition=False, poses="arkit", volume="auto", masks_dir=scan / "nomasks")
    sup = r["support"]
    assert "refine" in sup["pose_correct"] and sup["pose_correct"]["refine"].get("mask_note")
    assert sup["mask_evidence"]["skipped"] == "no masks"


def test_dish_surface_and_fuse_flag_plumbing(monkeypatch):
    """dish_surface default flat (off under carve_legacy, explicit wins); the documented 'previous default' flag combos reach run() as stated."""
    import foodscan.run_meal as rm
    assert inspect.signature(rm._run).parameters["dish_surface"].default is None
    assert [rm.resolve_dish_surface(*a) for a in ((False, None), (True, None), (True, "flat"), (False, "off"), (False, "surface"))] == ["flat", "off", "flat", "off", "surface"]
    seen = {}
    monkeypatch.setattr(rm, "run", lambda scan_dir, **kw: seen.update(kw) or {})
    prev = ["--no-pose-refine", "--no-support-local", "--dish-surface", "off", "--fuse-stride", "2", "--fuse-min-conf", "2"]
    a_only = ["--dish-surface", "off", "--fuse-stride", "2", "--fuse-min-conf", "2"]
    for argv, want in (([], (None, None, None, None, None)), (prev, (False, False, "off", 2, 2)), (a_only, (None, None, "off", 2, 2)),
                       (["--carve-legacy"], (None, None, None, None, None))):
        monkeypatch.setattr(sys, "argv", ["run_meal", "scan"] + argv)
        rm.main()
        got = tuple(seen[k] for k in ("pose_refine", "support_local", "dish_surface", "fuse_stride", "fuse_min_conf"))
        assert got == want, (argv, got)
        cl = seen["carve_legacy"]
        r = rm._resolve_defaults(cl, seen["pose_refine"], seen["support_local"], None)[:2]
        d = rm.resolve_dish_surface(cl, seen["dish_surface"])
        assert (r, d) == (((False, False), "off") if cl else ((want[0] is not False, want[1] is not False), want[2] or "flat")), argv
