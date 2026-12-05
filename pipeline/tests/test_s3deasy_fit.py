"""The scale step of docs/S3D_EASY.md 0.9.5 (eval.s3deasy_fit) on a synthetic SAM 3D output: a mesh of KNOWN volume placed with a known pose, a LiDAR point cloud of an object of known size; the result must follow the
extent of the points (the only input besides the mesh) and no truth (0.7 check 1)."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

trimesh = pytest.importorskip("trimesh")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import s3deasy_fit as F  # noqa: E402
from eval.splat_s3d.s3d_common import Item  # noqa: E402

R_TRUE = 0.04                      # the LiDAR sphere radius (m): volume 268.1 mL
R_LOCAL, S_POSE = 0.5, 0.06        # mesh radius in its own frame and the pose scale: raw world radius 0.03 m, volume 113.1 mL
V_SPHERE_ML = lambda r: 4 / 3 * np.pi * r ** 3 * 1e6      # noqa: E731


def sphere_points(n=20000, seed=0):
    rng = np.random.default_rng(seed)
    v = rng.normal(size=(n, 3))
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    return v * R_TRUE + np.array([0.0, R_TRUE, 0.5])         # the sphere rests on the plane y = 0 (normal +y), 0.5 m in front of the camera


def write_view_and_sam(tmp: Path, idx=7, quat=(1.0, 0.0, 0.0, 0.0)):
    sphere = trimesh.creation.icosphere(subdivisions=3, radius=R_LOCAL)
    vdir, sdir = tmp / "views", tmp / "sam"
    vdir.mkdir(), sdir.mkdir()
    stem = f"gt__s998000__i1__f{idx:06d}"
    np.savez(vdir / f"{stem}.npz", rgb=np.zeros((720, 960, 3), np.uint8), mask=np.zeros((720, 960), bool), depth=np.full((720, 960), np.nan, np.float32), K=np.eye(3), T_cw=np.eye(4), item_id=1, frame=idx)
    # SAM 3D pose: x_p3d = scale * R x_local + trans; the P3D camera frame is the OpenCV frame with x, y flipped; the sphere centre is at world (0, R_TRUE, 0.5): trans = (0, -R_TRUE, 0.5)
    np.savez(sdir / f"{stem}__pm.npz", verts=np.asarray(sphere.vertices, np.float32), faces=np.asarray(sphere.faces), quat=np.array(quat, np.float32), trans=np.array([0.0, -R_TRUE, 0.5], np.float32),
             scale=np.array([S_POSE], np.float32), sec=1.0)
    return vdir / f"{stem}.npz", sdir


def item_of(truth_ml: float) -> Item:
    return Item("s998000", "sphere", truth_ml, None, np.array([0.0, 1.0, 0.0]), 0.0, sphere_points())


def test_extent_scale_follows_the_lidar_extent_and_raw_follows_the_pose_scale(tmp_path):
    vf, sdir = write_view_and_sam(tmp_path)
    frames = F.make_frames([vf] * 1, sdir)
    r = F.s_ext_item(frames, item_of(0.0))
    row = next(iter(r["per_view"].values()))
    assert "error" not in row
    # raw = pose-scale volume of the mesh: a 0.03 m sphere (the icosphere is a polyhedron and the fill is voxelised: a few percent)
    assert row["raw"] == pytest.approx(V_SPHERE_ML(R_LOCAL * S_POSE), rel=0.05)
    # extent matching: the scaled mesh takes the LiDAR sphere's height (99th percentile = 1.98 R) and long extent (2 R): volume of the radius sqrt(1.98 x 2) R / 2 ... about the LiDAR sphere
    assert row["extent_matched"] == pytest.approx(V_SPHERE_ML(R_TRUE) * (1.98 / 2) ** 1.5 * 1.0, rel=0.06)
    assert row["ext_scale_rel"] == pytest.approx(np.sqrt((1.98 * R_TRUE / (2 * R_LOCAL * S_POSE)) * (2 * R_TRUE / (2 * R_LOCAL * S_POSE))), rel=0.03)
    assert r["n_meshes"] == 1 and r["S_ext"] is None            # fewer than MIN_MESHES meshes: no arm value


def test_the_result_does_not_depend_on_any_truth_value_and_needs_three_meshes(tmp_path):
    vf, sdir = write_view_and_sam(tmp_path)
    frames = F.make_frames([vf], sdir) * 3
    a = F.s_ext_item(frames, item_of(0.0))
    b = F.s_ext_item(frames, item_of(1e6))                       # an absurd 'truth': Item.truth_ml is never read
    assert a["per_view"] == b["per_view"]
    # three views (the same file three times under one id: the median of three equal volumes)
    assert a["n_meshes"] == 1                                    # one id, three entries collapse in the dict (a view is keyed by its frame id)
    f3 = []
    for k in range(3):
        d = tmp_path / f"v{k}"
        d.mkdir()
        vfk, sdk = write_view_and_sam(d, idx=10 + k)
        f3 += F.make_frames([vfk], sdk)
    c = F.s_ext_item(f3, item_of(0.0))
    assert c["n_meshes"] == 3 and c["S_ext"] == pytest.approx(next(iter(a["per_view"].values()))["extent_matched"], rel=1e-9) and c["S_raw"] > 0


def test_a_mesh_that_is_twice_the_scale_gives_the_same_extent_matched_volume(tmp_path):
    """The extent matching removes the pose scale: the same sphere with the pose scale doubled gives the same S_ext and a raw volume 8 times larger."""
    (tmp_path / "a").mkdir()
    vf, sdir = write_view_and_sam(tmp_path / "a")
    z = dict(np.load(sdir / "gt__s998000__i1__f000007__pm.npz"))
    (tmp_path / "b" / "sam").mkdir(parents=True)
    np.savez(tmp_path / "b/sam/gt__s998000__i1__f000007__pm.npz", **{**z, "scale": z["scale"] * 2.0})
    fa = F.make_frames([vf], sdir)
    fb = F.make_frames([vf], tmp_path / "b/sam")
    ra, rb = F.s_ext_item(fa, item_of(0.0)), F.s_ext_item(fb, item_of(0.0))
    a, b = next(iter(ra["per_view"].values())), next(iter(rb["per_view"].values()))
    assert b["raw"] == pytest.approx(8 * a["raw"], rel=1e-6)
    assert b["extent_matched"] == pytest.approx(a["extent_matched"], rel=0.02)
