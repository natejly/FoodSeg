"""Tests of eval.s3dfit_data (docs/S3D_FIT.md 0.12 (a), (c), (d)) on the synthetic scene of tests/s3deasy_synth.py (a sphere of known size on a plane) and on analytic meshes: the solid of a mesh and its cache,
the midterm placement E0 / E0i against `hid_view`'s arithmetic, the true shape against the budget's solid, the registration, the inputs of a cell."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

trimesh = pytest.importorskip("trimesh")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import s3deasy_synth as SY  # noqa: E402

from eval import s3deasy_fit as F  # noqa: E402
from eval import s3dfit_data as D  # noqa: E402
from eval import surfbias_truth as T  # noqa: E402
from eval.splat_s3d import s3d_common as SC  # noqa: E402
from eval.splat_s3d.s3d_baseline import baseline_row  # noqa: E402
from eval.splat_s3d.s3d_icp import icp  # noqa: E402


@pytest.fixture(scope="module")
def scene(tmp_path_factory):
    return SY.make_scene(tmp_path_factory.mktemp("scene"), picks=range(0, 24, 8))


def test_the_solid_of_a_mesh_is_the_unbiased_fill(tmp_path):
    box = trimesh.creation.box((0.02, 0.03, 0.04))
    m = trimesh.Trimesh(np.asarray(box.vertices) + 0.1, box.faces)
    vox, mat = SC.fill_voxels(m)
    ms = D.solid_from_fill(vox, mat)
    assert ms.vol_local_m3 == pytest.approx(SC.voxel_volume(vox, mat), rel=1e-12)             # sum(F) pitch^3 is the unbiased volume of s3d_common
    assert ms.vol_local_m3 * 1e6 == pytest.approx(24.0, rel=0.03)
    assert set(np.unique(ms.F).round(3)) <= {0.0, 0.5, 1.0} and ms.F[0, 0, 0] == 0.0
    assert np.allclose(ms.centroid, [0.1, 0.1, 0.1], atol=1.5e-3)
    c0_check = vox.indices_to_points(np.full((1, 3), -D.PAD))[0]                              # the centre of array index (0, 0, 0)
    assert np.allclose(ms.c0, c0_check)


def test_the_solid_cache_roundtrip_and_the_local_volume_patch(tmp_path):
    ico = trimesh.creation.icosphere(subdivisions=2, radius=0.5)
    V, Fc = np.asarray(ico.vertices, np.float32).astype(float), np.asarray(ico.faces)
    c1 = D.SolidCache(tmp_path / "sc")
    a = c1.solid(V, Fc)
    assert c1.solid(V, Fc) is a and len(list((tmp_path / "sc").glob("*.npz"))) == 1
    c2 = D.SolidCache(tmp_path / "sc")                                                        # a new process: reads the file
    b = c2.solid(V, Fc)
    assert np.array_equal(a.F, b.F) and np.allclose(a.c0, b.c0) and a.pitch == b.pitch and a.vol_local_m3 == pytest.approx(b.vol_local_m3, rel=1e-12)
    with pytest.raises(KeyError):
        D.SolidCache(tmp_path / "other").load_key("0" * 32)
    vol0, how0, _ = SC.local_volume(V, Fc)
    orig = SC.local_volume
    with D.solid_cache(c1):
        vol1, how1, m1 = SC.local_volume(V, Fc)
    assert SC.local_volume is orig                                                            # restored
    assert vol1 == pytest.approx(vol0, rel=1e-12) and how1 == how0 and len(m1.vertices) == len(ico.vertices)


def test_the_midterm_placement_is_hid_views_arithmetic(scene, tmp_path):
    run = F.load_run(scene["run_dir"])
    item = F.make_item(run, 1, scene["scene"])
    vfiles = sorted(scene["views"].glob("sam__*.npz"))
    frames = F.make_frames(vfiles, scene["sam"], run)
    cache = D.SolidCache(tmp_path / "sc")
    with D.solid_cache(cache):
        for f in frames[:2]:
            pl = D.midterm_placement(f, item, cache)
            s = f.sam("pm")
            row = baseline_row(f, item, "pm")
            Qs = np.asarray(trimesh.sample.sample_surface(s.mesh, 6000, seed=0)[0])
            Qw = f.sam_to_world(Qs, s, row["conv"])
            c = Qw.mean(0)
            Vw = (f.sam_to_world(s.mesh.vertices, s, row["conv"]) - c) * row["ext_scale_rel"] + c      # hid_view's extent-scaled placement
            Qx = (Qw - c) * row["ext_scale_rel"] + c
            _, Ri, ti, resid = icp(Qx, None, item.P, item.n, item.d)
            Va = Vw @ Ri.T + ti
            V = np.asarray(s.mesh.vertices, float)
            assert np.allclose(V @ pl.A_e0.T + pl.b_e0, Vw, atol=1e-9)
            assert np.allclose(V @ pl.A_e0i.T + pl.b_e0i, Va, atol=1e-9)
            assert pl.resid_mm == pytest.approx(resid * 1e3) and pl.conv == row["conv"] and pl.ext_scale_rel == pytest.approx(row["ext_scale_rel"])
            assert abs(np.linalg.det(pl.A_e0)) ** (1 / 3) == pytest.approx(s.scale * row["ext_scale_rel"] * np.linalg.norm(np.eye(3)[0]), rel=1e-9)   # a similarity: pose scale x extent scale (mesh frame is unit)
            assert pl.ms.vol_local_m3 == pytest.approx(s.local_vol, rel=1e-12)
            F._release(f)


def test_the_true_shape_is_the_budgets_solid_and_calibrated(scene):
    ts = D.true_shape(scene["scan"])
    assert ts.gt_id == 1 and ts.volume_ml == pytest.approx(SY.V_SPHERE(SY.R_TRUE))
    assert ts.grid_ml() == pytest.approx(ts.volume_ml, rel=2e-4)                              # calibrated: n voxels = round(V / pitch^3)
    z = np.load(scene["scan"] / "gt/points.npz")
    ref = T.ItemTruth(z["xyz"][z["label"] == 1].astype(float), ts.volume_ml)
    rng = np.random.default_rng(0)
    X = rng.uniform(-0.05, 0.05, (4000, 3)) + [0, SY.R_TRUE, 0]
    assert np.array_equal(ts.solid().occ(X) > 0.5, ref.inside(X))                             # the budget's lookup, exactly
    R = np.linalg.qr(rng.normal(size=(3, 3)))[0]
    R *= np.sign(np.linalg.det(R))
    t = np.array([0.003, -0.002, 0.004])
    Xr = (X - t) @ R                                                                          # run frame points of the true-frame points X
    assert np.array_equal(ts.solid_in_run(R, t).occ(Xr) > 0.5, ref.inside(X))
    assert ts.align_target()["v_true_m3"] == pytest.approx(ts.grid_ml() * 1e-6)


def test_registration_identity_for_ground_truth_poses_and_a_rotation_for_b(scene):
    run = F.load_run(scene["run_dir"])
    R, t, info = D.registration(scene["scan"], "NP", D.run_cloud(scene["run_dir"]), run["n"], run["d"])
    assert np.array_equal(R, np.eye(3)) and np.array_equal(t, np.zeros(3)) and "identity" in info["frame"]
    R, t, info = D.registration(scene["scan"], "B", D.run_cloud(scene["run_dir"]), run["n"], run["d"])
    assert np.allclose(R.T @ R, np.eye(3), atol=1e-9) and np.linalg.det(R) == pytest.approx(1.0) and info["register_resid_mm"] < 2.0 and np.linalg.norm(t) < 0.01


def test_the_inputs_of_a_cell_are_those_of_s_hid(tmp_path):
    scene = SY.make_scene(tmp_path, picks=range(0, 24, 8))
    c = D.load_cell(scene["stock"], scene["celltag"], scene["scene"], 1)
    assert c.carve["v_carve"] == 250.0 and c.carve["hidden_ml"] == 6.0 and c.carve["cap"] is not None and c.carve["dir"] == c.dirs["run1"]
    assert len(c.carve["Pall"]) == int((c.run1["lab"] == 1).sum()) and len(c.item.P) > 100 and np.allclose(c.item.n, [0, 1, 0])
    assert not any("gt_match" in k for k in c.run1) and len(D.camera_centres(c.run1)) == 24
    run2 = SY.make_run2(scene, shift=0.0, v_carve=240.0, hidden_ml=4.0)                       # the gate chose plane closing: run2 is the carve run
    c2 = D.load_cell(scene["stock"], scene["celltag"], scene["scene"], 1)
    assert c2.carve["dir"] == str(run2) and c2.carve["v_carve"] == 240.0 and c2.dirs["run1"] == str(scene["run_dir"])
    (scene["stock"] / "captures" / scene["celltag"] / scene["scene"] / "DONE").rename(scene["stock"] / "captures" / "DONE_moved")
    with pytest.raises(FileNotFoundError):
        D.load_cell(scene["stock"], scene["celltag"], scene["scene"], 1)
    (scene["stock"] / "captures" / "DONE_moved").rename(scene["stock"] / "captures" / scene["celltag"] / scene["scene"] / "DONE")
    import shutil
    shutil.rmtree(run2)


def test_a_failing_icp_gives_e0i_equal_to_e0_and_flags_it(scene, tmp_path, monkeypatch):
    run = F.load_run(scene["run_dir"])
    item = F.make_item(run, 1, scene["scene"])
    f = F.make_frames(sorted(scene["views"].glob("sam__*.npz")), scene["sam"], run)[0]
    cache = D.SolidCache(tmp_path / "sc")

    def boom(*a, **k):
        raise IndexError("index -1 is out of bounds for axis 0 with size 0")
    monkeypatch.setattr(D, "icp", boom)
    with D.solid_cache(cache):
        pl = D.midterm_placement(f, item, cache)
    assert pl.icp_ok is False and np.array_equal(pl.A_e0i, pl.A_e0) and np.array_equal(pl.b_e0i, pl.b_e0) and np.isnan(pl.resid_mm)
    assert pl.A_e0.shape == (3, 3) and np.isfinite(pl.A_e0).all()
