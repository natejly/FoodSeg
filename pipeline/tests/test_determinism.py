"""Run-to-run determinism: fusion output order and the support-plane fit must not depend on thread timing / Open3D's global RNG.  python tests/test_determinism.py"""
import sys
from pathlib import Path

import numpy as np
import open3d as o3d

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
    called = []                                                           # white-box: the fit seeds Open3D's RNG itself (the black-box check above is
    real = o3d.utility.random.seed                                        # not sensitive on this fixture: the numpy refinement hides the coarse plane)
    o3d.utility.random.seed = lambda s: (called.append(s), real(s))[1]
    try:
        fit_support_plane_info(pts, up_hint=np.array([0.0, 0.0, 1.0]), seed=5)
    finally:
        o3d.utility.random.seed = real
    assert called == [5], called


if __name__ == "__main__":
    test_canonical_order_ignores_input_order(); test_plane_fit_ignores_open3d_global_rng()
