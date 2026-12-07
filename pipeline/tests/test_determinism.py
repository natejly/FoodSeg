"""Run-to-run determinism: fusion output order and the support-plane fit must not depend on thread timing / Open3D's global RNG.  python tests/test_determinism.py"""
import sys
from pathlib import Path

import numpy as np
import pytest
o3d = pytest.importorskip("open3d")                                       # open3d is a cluster-environment library (not installed on every machine)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from foodscan.fuse import canonical_order  # noqa: E402
from foodscan.volume import fit_support_plane_info  # noqa: E402


def test_canonical_order_ignores_input_order():
    mesh = o3d.geometry.TriangleMesh.create_sphere(0.02, 12)
    pcd = o3d.geometry.PointCloud(mesh.vertices)
    pcd.normals = o3d.utility.Vector3dVector(np.asarray(mesh.vertices) * 3.0)
    ref = canonical_order(o3d.geometry.TriangleMesh(mesh), o3d.geometry.PointCloud(pcd))
    rng = np.random.default_rng(0)
    p = rng.permutation(len(mesh.vertices))
    inv = np.argsort(p)
    shuf = o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(np.asarray(mesh.vertices)[p]), o3d.utility.Vector3iVector(inv[np.asarray(mesh.triangles)]))
    spc = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(np.asarray(pcd.points)[p]))
    spc.normals = o3d.utility.Vector3dVector(np.asarray(pcd.normals)[p])
    got = canonical_order(shuf, spc)
    assert np.array_equal(np.asarray(ref[1].points), np.asarray(got[1].points))
    assert np.array_equal(np.asarray(ref[1].normals), np.asarray(got[1].normals))
    assert np.array_equal(np.asarray(ref[0].vertices), np.asarray(got[0].vertices))
    assert np.array_equal(np.asarray(ref[0].triangles), np.asarray(got[0].triangles))


def test_plane_fit_ignores_open3d_global_rng():
    rng = np.random.default_rng(1)
    xy = rng.uniform(-0.1, 0.1, (20000, 2))
    k = rng.integers(0, 5, 20000)                                         # a drifted table: five tilted layers 2.5 mm apart
    pts = np.c_[xy, k * 0.0025 + 0.02 * xy[:, 0] * k / 5 + rng.normal(0, 0.0008, 20000)]
    out = []
    for s in (11, 22, 33):
        o3d.utility.random.seed(s)
        pl, _ = fit_support_plane_info(pts, up_hint=np.array([0.0, 0.0, 1.0]))
        out.append(np.r_[pl.normal, pl.d])
    assert all(np.array_equal(out[0], o) for o in out[1:]), out


def test_plane_fit_repeated_calls_one_plane_and_recovers_truth():
    rng = np.random.default_rng(0)
    n_true = np.array([0.01, 0.0, 1.0]); n_true /= np.linalg.norm(n_true)
    xy = rng.uniform(-0.3, 0.3, (60000, 2))
    z = -(n_true[0] * xy[:, 0]) / n_true[2] + 0.05 + rng.normal(0, 0.0007, 60000)
    clutter = rng.normal(0, 0.03, (20000, 3)) + [0, 0, 0.1]               # food-like blob above the table
    pts = np.r_[np.c_[xy, z], clutter]
    planes = {tuple(np.r_[p.normal, p.d]) for p in (fit_support_plane_info(pts, up_hint=np.array([0.0, 0.0, 1.0]))[0] for _ in range(20))}
    assert len(planes) == 1, len(planes)
    n, d = np.array(next(iter(planes))[:3]), next(iter(planes))[3]
    assert np.degrees(np.arccos(n @ n_true)) < 0.5 and abs(d + 0.05 * n_true[2]) < 2e-3, (n, d)


if __name__ == "__main__":
    test_canonical_order_ignores_input_order(); test_plane_fit_ignores_open3d_global_rng(); test_plane_fit_repeated_calls_one_plane_and_recovers_truth()
