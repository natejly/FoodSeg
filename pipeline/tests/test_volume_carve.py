"""Space carving vs plane closing on an undercut, and the support-plane offset of the TSDF fuse.

    python -m pytest pipeline/tests/test_volume_carve.py -q        (from the repo root; needs open3d)

* sphere on a plane (25 mm radius, 65.4 mL): the visible shell closed down to the table counts the wedge under
  the equator (plane closing = 5/3 pi R^3 = +25 %); carving from an orbit of depth maps removes it.
* mass feed: a carved volume is a solid volume for 'single' (no second envelope-ratio division), unchanged otherwise.
* support plane: a rendered box scan fused and plane-fitted puts the table within 0.3 mm of z = 0 (the half-pixel
  bug of the TSDF integration, fuse._K, left it 0.87 mm low).
"""
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
import pytest

pytest.importorskip("open3d")                                       # open3d is a cluster-environment library (not installed on every machine)
sys.path.insert(0, str(ROOT / "pipeline"))
sys.path.insert(0, str(ROOT))

from foodscan.density_table import ENVELOPE_RATIO, estimate_mass  # noqa: E402
from foodscan.volume import (Plane, carve_item_volume, carve_margin, carve_survivors, carved_mass_volume,  # noqa: E402
                             depth_noise_sigma, height_map_volume, item_volume_result)

Z = Plane(np.array([0.0, 0.0, 1.0]), 0.0)
R = 0.025
W, H, F = 160, 120, 140.0                                   # 160x120 depth, f = 140 px (~60 deg)
K = np.array([[F, 0, (W - 1) / 2], [0, F, (H - 1) / 2], [0, 0, 1.0]])   # pixel centres on integer indices


def _pose(eye, target):
    z = target - eye
    z = z / np.linalg.norm(z)
    up = np.array([0, 1.0, 0]) if abs(z[2]) > 0.99 else np.array([0, 0, 1.0])
    x = np.cross(z, up)
    x /= np.linalg.norm(x)
    T = np.eye(4)
    T[:3, :3] = np.stack([x, np.cross(z, x), z], 1)         # columns: OpenCV camera axes in world (x right, y down, z fwd)
    T[:3, 3] = eye
    return T


def _render(T, centre, noise, rng):
    """z-depth image of a sphere resting on z = 0 (0 = no return) and the sphere's visible points above the table."""
    v, u = np.mgrid[0:H, 0:W]
    dc = np.stack([(u - K[0, 2]) / F, (v - K[1, 2]) / F, np.ones((H, W))], -1).reshape(-1, 3)
    d = dc @ T[:3, :3].T                                    # rays with camera z = 1, so t is the z depth
    e = T[:3, 3]
    a, b, c = (d * d).sum(1), 2 * d @ (e - centre), ((e - centre) ** 2).sum() - R * R
    disc = b * b - 4 * a * c
    ts = np.where(disc > 0, (-b - np.sqrt(np.maximum(disc, 0))) / (2 * a), np.inf)
    tp = np.where(d[:, 2] < -1e-9, -e[2] / np.minimum(d[:, 2], -1e-9), np.inf)
    t = np.minimum(ts, tp)
    depth = np.where(np.isfinite(t), t + rng.normal(0, noise, t.shape), 0.0)
    sph = (ts < tp) & np.isfinite(ts)
    return depth.reshape(H, W).astype(np.float32), e + ts[sph, None] * d[sph]


def _orbit(rng, noise=0.001):
    centre = np.array([0, 0, R])
    views, pts = [], []
    poses = [(np.array([np.cos(az) * np.cos(el), np.sin(az) * np.cos(el), np.sin(el)]) * 0.30 + centre)
             for az, el in zip(np.radians(np.arange(0, 360, 15)), np.radians(30 + 20 * rng.random(24)))]
    poses.append(centre + np.array([0.01, 0.0, 0.30]))
    for eye in poses:
        T = _pose(eye, centre)
        depth, p = _render(T, centre, noise, rng)
        views.append((K, T, depth))
        pts.append(p)
    p = np.concatenate(pts)
    return views, p[p[:, 2] > 0.001]


def test_carving_beats_plane_closing_on_an_undercut():
    views, pts = _orbit(np.random.default_rng(0))
    true = 4 / 3 * np.pi * R ** 3 * 1e6
    closed = height_map_volume(pts, Z)
    carved, info = carve_item_volume(pts, Z, views)
    assert closed > 1.15 * true, (closed, true)             # plane closing keeps the wedge under the equator
    assert abs(carved / true - 1) < 0.08, (carved, true)
    assert abs(carved / true - 1) < abs(closed / true - 1) / 2
    assert info["carve_voxels"] > 0


def test_adaptive_margin_carves_a_noisy_sphere_within_tolerance():
    """3 mm depth noise: margin = max(1 mm, 1.0 x the sigma measured on the table pixels) keeps the sphere within 10 %;
    the old fixed 2 mm margin (1 vote) erodes it by more (-17 %)."""
    views, pts = _orbit(np.random.default_rng(1), noise=0.003)
    true = 4 / 3 * np.pi * R ** 3 * 1e6
    sigma = depth_noise_sigma(views, Z)
    adaptive = carve_item_volume(pts, Z, views, margin=carve_margin(sigma))[0]
    fixed = carve_item_volume(pts, Z, views, margin=0.002, min_votes=1, vote_frac=0.0)[0]
    assert abs(sigma - 0.003) < 0.0003 and abs(adaptive / true - 1) < 0.10 < abs(fixed / true - 1)


def test_carve_survivors_keeps_hidden_and_drops_seen_through():
    depth = np.full((H, W), 0.30, np.float32)
    T = np.eye(4)                                           # camera at the origin looking along +z
    X = np.array([[0, 0, 0.20], [0, 0, 0.29], [0, 0, 0.35], [0, 0, 0.50]])
    assert carve_survivors(X, [(K, T, depth)], margin=0.004).tolist() == [False, False, True, True]
    assert carve_survivors(X, [(K, T, depth)], margin=0.004, min_votes=2).all()   # one view is not enough
    assert carve_survivors(X, [(K, T, depth)] * 2, margin=0.004, min_votes=2).tolist() == [False, False, True, True]


def test_carved_volume_is_solid_for_single_and_unchanged_for_other_kinds():
    assert carved_mass_volume(100.0, "single") == 100.0 * ENVELOPE_RATIO["single"]
    for k in ("pile", "pieces", "puree", "leaf", "topping"):
        assert carved_mass_volume(100.0, k) == 100.0
    m = estimate_mass("kiwi", "single", carved_mass_volume(100.0, "single"), material_oracle=1.0)
    assert abs(m["mass_g"] - 100.0) < 1e-6 and abs(m["volume_solid_est_ml"] - 100.0) < 1e-6   # solid = carved
    r = item_volume_result(130.0, np.array([[0, 0, 0.01], [0.01, 0, 0.02]]), Z, "kiwi", "single", carved_ml=100.0)
    assert r["volume_ml"] == 100.0 and r["volume_envelope_ml"] == 130.0 and r["volume_solid_est_ml"] == 100.0
    assert r["mass_volume_ml"] == 100.0 * ENVELOPE_RATIO["single"]
    assert "mass_volume_ml" not in item_volume_result(130.0, np.array([[0, 0, 0.01]]), Z, "kiwi", "single")


def test_fused_support_plane_sits_on_the_table():
    import open3d as o3d
    from pipeline.eval.mf3d_to_scan import render_scan
    from foodscan.fuse import fuse
    from foodscan.loader import Scan
    from foodscan.volume import fit_support_plane_info
    box = o3d.geometry.TriangleMesh.create_box(0.06, 0.05, 0.04).translate([-0.03, -0.025, 0])
    box.compute_vertex_normals()
    with tempfile.TemporaryDirectory() as d:
        render_scan(box, Path(d), "box", {}, "box", np.random.default_rng(0), rgb_w=320, depth_noise=0.002)
        _, pcd = fuse(Scan(Path(d) / "orbit" / "box", poses="arkit"), voxel=0.0015, stride=2)
    plane, _ = fit_support_plane_info(np.asarray(pcd.points), up_hint=np.array([0, 1.0, 0]))   # scan world is Y up, table y = 0
    ring = np.array([[0.05, 0, 0.05], [-0.05, 0, -0.05], [0.05, 0, -0.05], [-0.05, 0, 0.05]])
    off_mm = 1000 * plane.height(ring).mean()
    assert abs(off_mm) < 0.3, off_mm
