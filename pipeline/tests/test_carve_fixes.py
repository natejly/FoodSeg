"""Opt-in carve fixes: A all views, B food-centred gate, C derived hull-offset model (defaults unchanged)."""
import inspect
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))


def test_defaults_unchanged():
    import foodscan.run_meal as rm
    p = inspect.signature(rm._run).parameters
    assert (p["carve_view_stride"].default, p["carve_gate_centre"].default, p["carve_shell_model"].default) == (2, "food", False)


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
            r0 = rm.run(scan, names=["box"], nutrition=False, poses="arkit", volume="auto", carve_gate_centre="all")
            assert not centres and "gate_centre" not in r0["support"]["carve"]      # old behaviour: run_meal does not re-gate
            r1 = rm.run(scan, names=["box"], nutrition=False, poses="arkit", volume="auto", carve_view_stride=1)    # defaults: food centre
    finally:
        rm.auto_carve = save
    assert len(centres) == 1 and r1["support"]["carve"]["gate_centre"] == "food"
    v0, v1 = r0["totals"]["volume_ml"], r1["totals"]["volume_ml"]
    assert r1["support"]["carve"]["used"] and abs(v1 / v0 - 1) < 0.1                # box: same centre, stride 1 changes little
