"""The oracle read-out O_ext of amendment A2 (eval.s3deasy_oext): the true shape through the extent matching of S_ext, on shapes of known size.  It is an ORACLE: the tests also pin that it uses exactly the extent
arithmetic of S_ext (`eval.s3deasy_fit.extent_scale_rel`, equal to `baseline_row`) and that it reads only the truth files the oracle guard allows."""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("trimesh")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import s3deasy_synth as SY  # noqa: E402

from eval import s3deasy_fit as F  # noqa: E402
from eval import s3deasy_leak as L  # noqa: E402
from eval import s3deasy_oext as O  # noqa: E402

V_TRUE = SY.V_SPHERE(SY.R_TRUE)
N_UP = np.array([0.0, 1.0, 0.0])


def test_o_ext_of_the_exact_shape_departs_from_the_true_volume_only_by_the_scale_step():
    true_pts = SY.fib_sphere(20000)
    P = SY.fib_sphere(8000)
    P = P[P[:, 1] > 0.002]                                                  # the sphere's own surface points above the plane, as the LiDAR sees them
    r = O.o_ext_volume(P, N_UP, 0.0, true_pts, V_TRUE)
    # h_P = 99th percentile of the heights (1.98 R) against h_M = 2 R; L_P = L_M = 2 R: s = sqrt(0.99) and the volume follows s^3
    assert r["s_ext"] == pytest.approx(np.sqrt(0.99), rel=0.01)
    assert r["volume_ml"] == pytest.approx(V_TRUE * 0.99 ** 1.5, rel=0.01)
    assert r["hM"] == pytest.approx(2 * SY.R_TRUE, rel=1e-3) and r["LM"] == pytest.approx(2 * SY.R_TRUE, rel=1e-3)


def test_o_ext_scales_with_the_cube_of_the_lidar_extent_and_with_the_true_volume():
    true_pts = SY.fib_sphere(20000)
    P = SY.fib_sphere(8000)
    P = P[P[:, 1] > 0.002]
    base = O.o_ext_volume(P, N_UP, 0.0, true_pts, V_TRUE)["volume_ml"]
    P2 = (P - np.array([0.0, 0.0, 0.0])) * np.array([1.1, 1.1, 1.1])         # LiDAR points of an item 10 % larger in every direction (height above the plane included)
    assert O.o_ext_volume(P2, N_UP, 0.0, true_pts, V_TRUE)["volume_ml"] == pytest.approx(base * 1.1 ** 3, rel=0.01)
    assert O.o_ext_volume(P, N_UP, 0.0, true_pts, 2 * V_TRUE)["volume_ml"] == pytest.approx(2 * base, rel=1e-12)


def test_the_extent_step_is_the_one_of_s_ext_not_a_copy_that_could_drift():
    """`o_ext_volume` calls `extent_scale_rel` (tested equal to `baseline_row` in test_s3deasy_fit2); a shape that SAM 3D and the oracle see identically gives the same s_ext."""
    rng = np.random.default_rng(3)
    Q = rng.normal(size=(5000, 3)) * np.array([0.03, 0.01, 0.02]) + np.array([0.0, 0.02, 0.0])
    P = Q[Q[:, 1] > 0.0]
    a = F.extent_scale_rel(P, N_UP, 0.0, Q)
    b = O.o_ext_volume(P, N_UP, 0.0, Q, 100.0)
    assert b["s_ext"] == a["s_ext"] and b["volume_ml"] == pytest.approx(100.0 * a["s_ext"] ** 3)


def test_true_item_needs_exactly_one_item_and_reads_its_true_volume(tmp_path):
    (tmp_path / "gt.json").write_text(json.dumps({"items": [{"id": 1, "volume_ml": 55.5}]}))
    assert O.true_item(tmp_path) == {"id": 1, "volume_ml": 55.5}
    (tmp_path / "gt.json").write_text(json.dumps({"items": [{"id": 1, "volume_ml": 55.5}, {"id": 2, "volume_ml": 5.0}]}))
    with pytest.raises(ValueError):
        O.true_item(tmp_path)


def test_frames_of_the_true_samples_identity_at_p_and_np_and_the_registration_at_b(tmp_path):
    sc = SY.make_scene(tmp_path, picks=[0, 8, 16])
    cloud = np.load(sc["run_dir"] / "cloud.npz")
    gt = np.load(sc["scan"] / "gt" / "points.npz")
    true_pts = gt["xyz"][gt["label"] == 1].astype(float)
    p, info = O.true_points_in_frame(sc["scan"], 1, "NP", cloud["xyz"], cloud["n"], float(cloud["d"]))
    assert np.array_equal(p, true_pts) and info["frame"].startswith("gt poses")
    # rung B: the run's cloud is the item's surface seen in a frame that is 3 mm / -2 mm off; the registration (eval.dishfit_gt.register) brings the truth into that frame
    shift = np.array([0.003, 0.0, -0.002])
    pb, info = O.true_points_in_frame(sc["scan"], 1, "B", cloud["xyz"].astype(float) + shift, cloud["n"], float(cloud["d"]))
    assert info["frame"] == "registered" and info["register_shift_mm"] < 5.0
    assert np.abs(np.median(pb - true_pts, axis=0) - shift).max() < 5e-4          # moved by about the same shift (to 0.5 mm)


def test_oext_cell_on_the_synthetic_scene_at_every_rung_and_the_guard_allows_only_the_oracle_files(tmp_path):
    sc = SY.make_scene(tmp_path, picks=[0, 8, 16])
    for rung in ("P", "NP", "B"):
        with L.LeakGuard("oracle") as g:
            r = O.oext_cell(scene=sc["scene"], rung=rung, iid=1, run_dir=sc["run_dir"], scan_dir=sc["scan"])
        assert g.violations == [] and any(f.endswith("points.npz") for f in g.files) and any(f.endswith("gt.json") for f in g.files)
        assert r["gt_id"] == 1 and r["v_true_ml"] == pytest.approx(V_TRUE)
        assert r["volume_ml"] == pytest.approx(V_TRUE * 0.99 ** 1.5, rel=0.02)
    with pytest.raises(L.LeakError):
        with L.LeakGuard("oracle"):
            (tmp_path / "x" / "results" / "voldial").mkdir(parents=True)
            (tmp_path / "x" / "results" / "voldial" / "r1_items.csv").write_text("a")
            (tmp_path / "x" / "results" / "voldial" / "r1_items.csv").read_text()      # the round-1 rows hold every true volume: not an oracle input
