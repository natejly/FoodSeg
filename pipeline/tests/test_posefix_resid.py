"""Checks of eval.posefix_resid on a synthetic flat-table scene: pose residual decomposition with known injected errors, plane / scale estimates, smooth / jitter split."""
import json

import numpy as np
import pytest

from eval import posefix_resid as R

HW = (48, 64)
F = 60.0
Y0 = -0.8


def _pose(c, tgt=np.array([0.0, Y0, 0.0])):
    zc = -(tgt - c) / np.linalg.norm(tgt - c)                 # ARKit camera looks along -Z
    xc = np.cross([0, 1, 0], zc); xc /= np.linalg.norm(xc)
    T = np.eye(4); T[:3, :3] = np.stack([xc, np.cross(zc, xc), zc], 1); T[:3, 3] = c
    return T


def _orbit(n=12, rad=0.25, h=0.3):
    return np.array([_pose(np.array([rad * np.cos(a), Y0 + h, rad * np.sin(a)])) for a in np.linspace(0, 1.6 * np.pi, n)])


def _depth(T):
    v, u = np.mgrid[0:HW[0], 0:HW[1]]
    d_cv = np.stack([(u - HW[1] / 2) / F, (v - HW[0] / 2) / F, np.ones(HW)], -1)
    d_w = (T[:3, :3] @ (d_cv * np.array([1, -1, -1])).reshape(-1, 3).T).T.reshape(*HW, 3)
    with np.errstate(divide="ignore", invalid="ignore"):
        t = (Y0 - T[1, 3]) / d_w[..., 1]
    t = np.where(np.isfinite(t) & (t > 0) & (t < 0.79), t, 0.0)
    return t.astype(np.float32)


@pytest.fixture()
def scan(tmp_path):
    G = _orbit()
    d = tmp_path / "s900002"
    for sub in ("depth", "conf", "gt/depth_clean"):
        (d / sub).mkdir(parents=True)
    rows = []
    for i, T in enumerate(G):
        z = _depth(T)
        z.tofile(d / "gt/depth_clean" / f"{i:06d}.f32")
        z.tofile(d / "depth" / f"{i:06d}.f32")
        (z > 0).astype(np.uint8).__mul__(2).tofile(d / "conf" / f"{i:06d}.u8")
        rows.append({"index": i, "intrinsics": [[F, 0, HW[1] / 2], [0, F, HW[0] / 2], [0, 0, 1]], "imageWidth": HW[1], "imageHeight": HW[0], "depthWidth": HW[1], "depthHeight": HW[0], "transform": T.tolist()})
    (d / "frames.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    gt = {"table_plane_arkit": {"normal": [0, 1, 0], "point": [0, Y0, 0]}, "container": {"R": 0.03}}
    return d, rows, G, gt


def _rot(axis, deg):
    from scipy.spatial.transform import Rotation as Rot
    return Rot.from_rotvec(np.radians(deg) * np.asarray(axis, float)).as_matrix()


def test_pose_residual_zero_for_gt():
    G = _orbit()
    r = R.pose_residual(G, G)
    assert r["t_total_med_mm"] < 1e-6 and r["r_total_med_deg"] < 1e-5


def test_pose_residual_roll_about_optical_axis_and_table_normal():
    G = _orbit()
    P = G.copy()
    for i in range(len(G)):
        P[i, :3, :3] = G[i, :3, :3] @ _rot([0, 0, 1], 1.0)          # camera-frame rotation about the optical axis
    r = R.pose_residual(P, G)
    assert abs(r["r_roll_med_deg"] - 1.0) < 0.02 and r["r_pan_med_deg"] < 0.02
    P2 = G.copy()
    for i in range(len(G)):
        P2[i, :3, :3] = _rot([0, 1, 0], 2.0) @ G[i, :3, :3]         # world rotation about the table normal, centres untouched (not removed by the centre alignment)
    r2 = R.pose_residual(P2, G)
    assert r2["r_tilt_med_deg"] < 0.05 and r2["r_yaw_med_deg"] > 1.0


def test_pose_residual_translation_split_and_smooth_jitter():
    G = _orbit(40)
    rng = np.random.default_rng(0)
    P = G.copy()
    P[:, 1, 3] += 0.004 * np.sin(np.linspace(0, 12, len(G)))              # smooth, along the table normal
    P[:, 0, 3] += rng.normal(0, 0.003, len(G)) * 0                         # none lateral
    r = R.pose_residual(P, G)
    assert r["t_normal_med_mm"] > 0.5 and r["t_lateral_med_mm"] < r["t_normal_med_mm"] * 0.5
    assert r["t_smooth_share"] > 0.9
    P3 = G.copy()
    P3[:, :3, 3] += rng.normal(0, 0.003, (len(G), 3))
    r3 = R.pose_residual(P3, G)
    assert r3["t_smooth_share"] < 0.5 and r3["t_rms_jitter"] > r3["t_rms_smooth"]


def test_cloud_bias_exact_scene_has_no_plane_error(scan):
    d, rows, G, gt = scan
    out = R.cloud_bias(d, rows, G, G, gt)
    for k in ("used_noisy", "gt_clean"):
        pl = out[k]["plane"]
        assert pl is not None and pl["tilt_deg"] < 0.02 and abs(pl["a_mm"]) < 0.1
        assert abs(out[k]["scale_err_pct"]) < 1e-3


def test_cloud_bias_detects_height_offset_tilt_and_scale(scan, tmp_path):
    d, rows, G, gt = scan
    # a depth that is 1 % too long (sensor scale) lowers / tilts the plane and scales the cloud
    for i in range(len(G)):
        z = np.fromfile(d / "gt/depth_clean" / f"{i:06d}.f32", "<f4")
        (z * 1.01).astype(np.float32).tofile(d / "depth" / f"{i:06d}.f32")
    out = R.cloud_bias(d, rows, G, G, gt)
    assert out["gt_clean"]["plane"]["tilt_deg"] < 0.02
    assert out["gt_noisy"]["plane"]["a_mm"] < -1.0                          # points pushed away from the cameras (down): plane below truth
    assert out["gt_noisy"]["scale_err_pct"] > 0.3
    # translation of all used poses along the normal by 3 mm: rigid alignment to GT removes it again
    P = G.copy(); P[:, 1, 3] += 0.003
    out2 = R.cloud_bias(d, rows, P, G, gt)
    assert abs(out2["used_clean"]["plane"]["a_mm"]) < 0.2


def test_sim3_recovers_scale():
    rng = np.random.default_rng(1)
    a = rng.normal(size=(500, 3))
    Rm = _rot([1, 2, 3], 20)
    b = 1.07 * a @ Rm.T + [0.1, 0.2, 0.3]
    s, Rr, t = R.umeyama_sim3(a, b)
    assert abs(s - 1.07) < 1e-9 and np.abs(Rr - Rm).max() < 1e-9
