"""Checks of eval.posefix_arm_level on a synthetic table + plate cloud whose whole frame is tilted by a known rotation: tilt recovered (g1 table ring, g2 rim plane, g3 mean implied gravity),
the leveling motion undoes it and fixes the pivot, refusal rule, identity on a level scene, g4 fallback, arm registration."""
import importlib.util
import sys

import numpy as np
import pytest
from scipy.spatial.transform import Rotation as Rot

from eval import posefix_arm_level as L
from eval import posefix_harness as H


def _real_open3d() -> bool:
    """True when the open3d library is there.  A fake module left in sys.modules (eval.lidarsim_labelfree does that when the library is missing) has no __spec__, which makes find_spec raise."""
    fake = sys.modules.get("open3d")
    if fake is not None:
        return getattr(fake, "__file__", None) is not None
    return importlib.util.find_spec("open3d") is not None


needs_o3d = pytest.mark.skipif(not _real_open3d(), reason="foodscan.volume needs open3d (cluster env)")
Y0 = -0.8
Y = np.array([0.0, 1.0, 0.0])


def _cloud(seed=0, plate=True):
    rng = np.random.default_rng(seed)
    n = 450_000
    xz = rng.uniform(-0.4, 0.4, (n, 2))
    h = rng.normal(0, 0.0007, n)
    rho = np.hypot(xz[:, 0] - 0.02, xz[:, 1] + 0.01)
    if plate:
        floor = rho < 0.10
        h[floor] += 0.004
        rim = (rho >= 0.10) & (rho < 0.12)
        h[rim] += 0.004 + (rho[rim] - 0.10) / 0.02 * 0.022          # rim rises to 26 mm
        food = rho < 0.04
        h[food] += 0.02 * (1 - rho[food] / 0.04)
        outside = rho >= 0.12
        h[(rho >= 0.12) & (rho < 0.125)] += 0.0                      # the table continues outside
    return np.stack([xz[:, 0], Y0 + h, xz[:, 1]], 1)


def _rot(axis, deg):
    return Rot.from_rotvec(np.radians(deg) * np.asarray(axis, float) / np.linalg.norm(axis)).as_matrix()


def _tilted(deg=2.0, axis=(1, 0, 1)):
    R = _rot(axis, deg)
    return _cloud() @ R.T, R


def _pose(c):
    zc = -(np.array([0, Y0, 0.0]) - c) / np.linalg.norm(np.array([0, Y0, 0.0]) - c)
    xc = np.cross([0, 1, 0], zc); xc /= np.linalg.norm(xc)
    T = np.eye(4); T[:3, :3] = np.stack([xc, np.cross(zc, xc), zc], 1); T[:3, 3] = c
    return T


def _orbit(n=12):
    return np.array([_pose(np.array([0.3 * np.cos(a), Y0 + 0.3, 0.3 * np.sin(a)])) for a in np.linspace(0, 1.6 * np.pi, n)])


@needs_o3d
@pytest.mark.parametrize("variant", ["g1", "g2"])
def test_tilt_recovered_from_cloud(variant):
    pts, R = _tilted(2.0)
    est = L.estimate_up(pts, variant)
    assert est["valid"], est["reason"]
    assert L.angle_deg(est["u_hat"], R @ Y) < 0.3                       # the true up of the tilted frame is R Y
    assert L.angle_deg(est["u_hat"], Y) > 1.5                           # and it really is off +Y


@needs_o3d
def test_dish_estimate_finds_plate():
    pts = _cloud()
    from foodscan.volume import fit_support_plane_info
    pl, _ = fit_support_plane_info(pts, up_hint=Y, gate_mode="fit")
    d = L.dish_estimate(pts, np.asarray(pl.normal), float(pl.d))
    assert d is not None
    assert abs(d["Rd"] - 0.12) < 0.012
    assert np.hypot(d["p0"][0] - 0.02, d["p0"][2] + 0.01) < 0.02


@needs_o3d
def test_level_motion_levels_cloud_and_fixes_pivot():
    pts, R = _tilted(2.0)
    est = L.estimate_up(pts, "g1")
    M = L.level_motion(est["u_hat"], est["pivot"])
    assert np.allclose(M[:3, :3] @ est["u_hat"], Y, atol=1e-9)
    assert np.allclose(L.apply_motion_pts(est["pivot"][None], M)[0], est["pivot"], atol=1e-9)
    est2 = L.estimate_up(L.apply_motion_pts(pts, M), "g1")
    assert L.angle_deg(est2["u_hat"], Y) < 0.25                          # after leveling the table is horizontal again
    # the pivot height is unchanged, so the plane height at the dish centre does not move
    assert abs(L.apply_motion_pts(est["pivot"][None], M)[0][1] - est["pivot"][1]) < 1e-12


def test_leveled_poses_undo_the_tilt():
    G = _orbit()
    R = _rot((1, 0, 1), 2.0)
    P = np.array([np.block([[R @ T[:3, :3], (R @ T[:3, 3])[:, None]], [np.zeros((1, 3)), np.ones((1, 1))]]) for T in G])   # whole scene rotated: frame tilted by R
    est = {"valid": True, "u_hat": R @ Y, "pivot": R @ np.array([0.0, Y0, 0.0]), "reason": None}
    P1, M, info = L.level_poses(P, est)
    assert not info["refused"] and abs(info["rot_deg"] - 2.0) < 1e-6
    # rotation part: leveled poses equal the original orientations up to the (yaw-free) minimal rotation taking R Y back to Y
    assert np.allclose(M[:3, :3] @ R @ Y, Y, atol=1e-9)
    ups = np.einsum("nij,nkj,k->ni", P1[:, :3, :3], G[:, :3, :3], Y)       # implied up per frame in the leveled frame
    assert np.degrees(np.arccos(np.clip(ups @ Y, -1, 1))).max() < 1e-4


def test_g3_mean_implied_gravity():
    G = _orbit(24)
    R = _rot((0.3, 0, 1), 2.5)
    P = np.einsum("ij,njk->nik", np.block([[R, np.zeros((3, 1))], [np.zeros((1, 3)), np.ones((1, 1))]]), G)
    u = L.up_g3(P, G, seed=1)
    assert L.angle_deg(u, R @ Y) < 0.15                                   # sensor noise 0.2 deg per frame averages down
    assert L.angle_deg(L.up_g3(G, G, seed=1), Y) < 0.15                    # level scene: no correction


@needs_o3d
def test_identity_on_level_scene():
    est = L.estimate_up(_cloud(), "g1")
    assert est["valid"] and L.angle_deg(est["u_hat"], Y) < 0.25
    P1, M, info = L.level_poses(_orbit(), est)
    assert np.allclose(P1, _orbit(), atol=1e-2) and info["rot_deg"] < 0.25


def test_refusal_rule():
    G = _orbit()
    big = {"valid": True, "u_hat": _rot((1, 0, 0), 5.0) @ Y, "pivot": np.array([0.0, Y0, 0.0]), "reason": None}
    P1, M, info = L.level_poses(G, big)
    assert info["refused"] and np.allclose(P1, G) and np.allclose(M, np.eye(4))      # 5 deg > 3 deg
    P1, M, info = L.level_poses(G, {"valid": False, "reason": "x"})
    assert info["refused"] and np.allclose(P1, G)
    ok = {"valid": True, "u_hat": _rot((1, 0, 0), 1.0) @ Y, "pivot": np.array([0.0, Y0, 0.0]), "reason": None}
    assert not L.level_poses(G, ok)[2]["refused"]


@needs_o3d
def test_cap8_variant_applies_large_tilt():
    G = _orbit()
    big = {"valid": True, "u_hat": _rot((1, 0, 0), 5.0) @ Y, "pivot": np.array([0.0, Y0, 0.0]), "reason": None}
    assert L.level_poses(G, big)[2]["refused"]
    P1, M, info = L.level_poses(G, big, *L.CAP8)
    assert not info["refused"] and abs(info["rot_deg"] - 5.0) < 1e-6
    assert L.level_poses(G, {"valid": True, "u_hat": _rot((1, 0, 0), 9.0) @ Y, "pivot": big["pivot"], "reason": None}, *L.CAP8)[2]["refused"]
    assert "g_level_g1_cap8" in H.ARMS


@needs_o3d
def test_g4_falls_back_to_g3_without_dish():
    pts = _cloud(plate=False)                                             # bare table: no dish estimate, g1 cannot run
    G = _orbit(24)
    R = _rot((1, 0, 1), 2.0)
    pts = pts @ R.T
    P = np.einsum("ij,njk->nik", np.block([[R, np.zeros((3, 1))], [np.zeros((1, 3)), np.ones((1, 1))]]), G)
    assert not L.estimate_up(pts, "g1")["valid"]
    est = L.estimate_up(pts, "g4", P, G, seed=3)
    assert est["valid"] and est["source"] == "g3" and L.angle_deg(est["u_hat"], R @ Y) < 0.2


def test_arms_registered():
    for v in ("g_level_g1", "g_level_g2", "g_level_g3", "g_level_g4", "g_level"):
        assert v in H.ARMS
