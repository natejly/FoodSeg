"""eval.posefix_consist recovers the order of magnitude of injected per-frame pose error on a tiny analytic scene (table + box + sphere)."""
import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("open3d")
pytest.importorskip("scipy")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import posefix_consist as pc  # noqa: E402

W, H = 128, 96
K = np.array([[107.0, 0, 64], [0, 107.0, 48], [0, 0, 1]])        # ~ARKit depth FOV


def _render(c2w_cv):
    """z-depth (H, W) of: table z=0, box [-.05,.05]x[-.03,.03]x[0,.05], sphere r=.04 at (.08,.06,.04); camera-to-world in OpenCV convention."""
    v, u = np.mgrid[0:H, 0:W]
    d_cam = np.stack([(u - K[0, 2]) / K[0, 0], (v - K[1, 2]) / K[1, 1], np.ones_like(u, float)], -1)
    R, o = c2w_cv[:3, :3], c2w_cv[:3, 3]
    d = d_cam @ R.T                                   # ray dirs (z-depth param: p = o + t d, t = z-depth)
    t = np.full((H, W), np.inf)
    with np.errstate(divide="ignore", invalid="ignore"):
        tp = -o[2] / d[..., 2]
        t = np.where((tp > 0), tp, t)
        lo, hi = np.array([-.05, -.03, 0.0]), np.array([.05, .03, .05])
        t1, t2 = (lo - o) / d, (hi - o) / d
        tn, tf = np.minimum(t1, t2).max(-1), np.maximum(t1, t2).min(-1)
        t = np.where((tn <= tf) & (tn > 0) & (tn < t), tn, t)
        c, r = np.array([.08, .06, .04]), 0.04
        oc = o - c
        b = d @ oc
        a = (d * d).sum(-1)
        disc = b ** 2 - a * (oc @ oc - r * r)
        ts = (-b - np.sqrt(np.maximum(disc, 0))) / a
        t = np.where((disc > 0) & (ts > 0) & (ts < t), ts, t)
    t = np.where(np.isfinite(t), t, 0.0)
    return t.astype(np.float32)


def _lookat(eye, tgt=np.array([0.03, 0.02, 0.02])):
    z = tgt - eye; z /= np.linalg.norm(z)
    x = np.cross(z, [0, 0, 1.0]); x /= np.linalg.norm(x)
    y = np.cross(z, x)
    T = np.eye(4); T[:3, :3] = np.stack([x, y, z], 1); T[:3, 3] = eye
    return T                                            # OpenCV camera-to-world


def _scene(n=16, seed=0):
    rng = np.random.default_rng(seed)
    cvs = [_lookat(np.array([0.30 * np.cos(a) + 0.03, 0.30 * np.sin(a) + 0.02, 0.28 + 0.03 * np.sin(3 * a)])) for a in np.linspace(0, 2 * np.pi, n, endpoint=False)]
    depth = [_render(T) for T in cvs]
    return rng, cvs, depth


def _frames(depth, noise_mm, rng):
    out = []
    for d in depth:
        dn = d + (rng.normal(0, noise_mm * 1e-3, d.shape).astype(np.float32) * (d > 0))
        out.append((dn, (d > 0).astype(np.uint8) * 2, K))
    return out


def _arkit(c2w_cv):
    return c2w_cv @ np.diag([1.0, -1.0, -1.0, 1.0])     # ARKit cam axes: +Y up, -Z forward


def _inject(cvs, rng, t_mm, r_deg):
    out = []
    for T in cvs:
        D = np.eye(4)
        v = rng.normal(size=3); D[:3, 3] = v / np.linalg.norm(v) * t_mm * 1e-3
        D[:3, :3] = pc._rotvec_to_R(rng.normal(size=3) / np.sqrt(3) * np.radians(r_deg))
        out.append(_arkit(D @ T))
    return out


def test_recovers_injected_magnitude_order():
    rng, cvs, depth = _scene()
    fr = _frames(depth, 0.5, rng)
    clean = pc.consistency(fr, [_arkit(T) for T in cvs], nsub=16)["summary"]
    assert clean["icp_t_mm_median"] < 1.0 and clean["icp_r_deg_median"] < 0.3
    res = {}
    for t_mm in (3.0, 10.0):
        r = pc.consistency(fr, _inject(cvs, np.random.default_rng(int(t_mm)), t_mm, 0.5 * t_mm / 3), nsub=16)["summary"]
        res[t_mm] = r
        # LOO consensus: expect ~ the injected translation (x sqrt(1 + 1/(n-1)) at most); order-of-magnitude window
        assert 0.5 * t_mm < r["icp_t_mm_median"] < 2.5 * t_mm, (t_mm, r["icp_t_mm_median"])
        assert r["resid_after_mm_median"] <= r["resid_before_mm_median"] + 1e-6
    assert res[10.0]["icp_t_mm_median"] > 1.4 * res[3.0]["icp_t_mm_median"]            # monotone in the injected size
    assert res[10.0]["icp_r_deg_median"] > res[3.0]["icp_r_deg_median"]


def test_plane_consistency_tracks_injected_tilt():
    rng, cvs, depth = _scene()
    fr = _frames(depth, 0.5, rng)
    p0 = pc.consistency(fr, [_arkit(T) for T in cvs], nsub=16)["plane"]
    p1 = pc.consistency(fr, _inject(cvs, np.random.default_rng(3), 3.0, 1.0), nsub=16)["plane"]
    assert p0["normal_rms_deg"] < 0.5 and p0["height_std_mm"] < 1.0
    assert 0.3 < p1["normal_rms_deg"] < 3.0 and p1["height_std_mm"] > p0["height_std_mm"]


def test_pose_steps_and_jumps():
    P = [np.eye(4) for _ in range(40)]
    for i in range(40):
        P[i][0, 3] = i * 0.001
    P[20][1, 3] = 0.010                                    # a 10 mm jump on one frame
    s = pc.pose_step_stats(P)
    assert abs(s["step_t_mm_median"] - 1.0) < 0.2
    assert 0.03 < s["jump_share"] < 0.12
