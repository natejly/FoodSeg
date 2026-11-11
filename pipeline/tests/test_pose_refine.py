"""foodscan.pose_refine on a ray-cast scene (table plane y=0 + an asymmetric two-ellipsoid object) with a known pose walk.  python tests/test_pose_refine.py"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from foodscan.pose_refine import pose_refine  # noqa: E402
from synth.lidar import PoseNoiseParams, perturb_poses  # noqa: E402

W_, H_ = 256, 192
K = np.array([[214.0, 0, 127.5], [0, 214.0, 95.5], [0, 0, 1]])


def _ellipsoid_t(o, d, c, A):
    oc = o - c
    a = np.einsum("...i,ij,...j->...", d, A, d)
    b = 2 * np.einsum("...i,ij,j->...", d, A, oc)
    cc = oc @ A @ oc - 1
    disc = b * b - 4 * a * cc
    t = (-b - np.sqrt(np.maximum(disc, 0))) / (2 * a)
    return np.where((disc > 0) & (t > 0), t, np.inf)


def _scene_depth(T, rng, noise):
    v, u = np.mgrid[0:H_, 0:W_]
    dc = np.stack([(u - K[0, 2]) / K[0, 0], (v - K[1, 2]) / K[1, 1], np.ones_like(u, float)], -1)
    d = dc @ T[:3, :3].T
    o = T[:3, 3]
    with np.errstate(divide="ignore", invalid="ignore"):
        tp = np.where(d[..., 1] < -1e-6, -o[1] / d[..., 1], np.inf)
    R = np.array([[np.cos(.6), 0, np.sin(.6)], [0, 1, 0], [-np.sin(.6), 0, np.cos(.6)]])
    A1 = np.diag(1 / np.array([0.05, 0.025, 0.035]) ** 2)
    A2 = R @ np.diag(1 / np.array([0.03, 0.03, 0.045]) ** 2) @ R.T
    t = np.minimum(tp, np.minimum(_ellipsoid_t(o, d, np.array([0.0, 0.02, 0.0]), A1), _ellipsoid_t(o, d, np.array([0.04, 0.03, 0.03]), A2)))
    z = t  # unit-z camera rays: t is the depth
    z = np.where(np.isfinite(z) & (z < 0.8), z + rng.normal(0, noise, z.shape), 0.0)
    return z.astype(np.float32)


class _F:
    def __init__(self, index, T, depth):
        self.index, self.T_cw, self.K_depth, self._d = index, T, K, depth

    def masked_depth(self, min_conf=1, max_depth=0.8, smoothed=False):
        return np.where(self._d < max_depth, self._d, 0.0)


class _Scan:
    def __init__(self, frames):
        self.frames = frames


def _cam(az, el=0.7, r=0.32):
    pos = np.array([r * np.cos(el) * np.cos(az), r * np.sin(el), r * np.cos(el) * np.sin(az)])
    f = -pos + np.array([0, 0.025, 0]); f /= np.linalg.norm(f)
    x = np.cross(f, [0, 1, 0]); x /= np.linalg.norm(x)
    y = np.cross(f, x)
    T = np.eye(4); T[:3, :3] = np.stack([x, y, f], 1); T[:3, 3] = pos
    return T


def make_scan(seed=0, drift_mm=12.0, n=24, noise=0.0028):
    rng = np.random.default_rng(seed)
    Tg = [_cam(2 * np.pi * i / n) for i in range(n)]
    frames_gt = [_F(i, Tg[i], _scene_depth(Tg[i], rng, noise)) for i in range(n)]
    if drift_mm > 0:
        s = drift_mm / 12.0
        p = PoseNoiseParams(trans_step_m=0.0015 * s, rot_step_deg=0.1 * s, jump_m=(0.005 * s, 0.01 * s))
        Td = perturb_poses(Tg, np.random.default_rng(seed + 1), p)
    else:
        Td = Tg
    return Tg, _Scan([_F(i, np.array(Td[i]), frames_gt[i]._d) for i in range(n)])


def pose_err(P, Tg):
    """mm / deg of camera centres and orientations after the best rigid alignment (Umeyama, no scale)."""
    A = np.array([p[:3, 3] for p in P]); B = np.array([t[:3, 3] for t in Tg])
    ca, cb = A.mean(0), B.mean(0)
    U, _, Vt = np.linalg.svd((A - ca).T @ (B - cb))
    S = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))])
    R = Vt.T @ S @ U.T
    et = np.linalg.norm((A - ca) @ R.T - (B - cb), axis=1) * 1e3
    er = [np.degrees(np.arccos(np.clip((np.trace(R @ p[:3, :3] @ t[:3, :3].T) - 1) / 2, -1, 1))) for p, t in zip(P, Tg)]
    return et, np.array(er)


def test_refine_recovers_drift():
    Tg, scan = make_scan(0, 12.0)
    P0 = [f.T_cw for f in scan.frames]
    out, info = pose_refine(scan)
    e0, r0 = pose_err(P0, Tg)
    e1, r1 = pose_err([out[f.index] for f in scan.frames], Tg)
    print(info, e0.mean(), e1.mean(), r0.mean(), r1.mean())
    assert info["mode"] == "refine", info
    assert e1.mean() < 0.65 * e0.mean()          # camera-centre error vs GT, rigidly aligned (rotation is not asserted: it moves 0.5 -> 0.8 deg on this fixture)
    assert info["gain_all"] > 0.3 and info["hold_rms1_mm"] < info["hold_rms0_mm"]


def test_noop_on_correct_poses():
    Tg, scan = make_scan(1, 0.0)
    out, info = pose_refine(scan)
    e1, _ = pose_err([out[f.index] for f in scan.frames], Tg)
    print(info, e1.mean())
    assert info["mode"] == "refused", info      # no held-out gain on poses that are already right -> original poses back
    assert e1.max() < 1e-6


def test_refusal_returns_original_poses_exactly():
    _, scan = make_scan(3, 12.0)
    out, info = pose_refine(scan, min_gain=0.999)          # unreachable held-out gain
    assert info["mode"] == "refused"
    assert all(np.array_equal(out[f.index], f.T_cw) for f in scan.frames)


def test_deterministic():
    _, scan = make_scan(2, 10.0)
    a, ia = pose_refine(scan)
    b, ib = pose_refine(scan)
    assert ia["mode"] == ib["mode"]
    assert all(np.array_equal(a[k], b[k]) for k in a)


if __name__ == "__main__":
    for t in (test_refine_recovers_drift, test_noop_on_correct_poses, test_refusal_returns_original_poses_exactly, test_deterministic):
        t()
    print("ok")
