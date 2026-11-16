"""Fake TrueDepth (front camera) FoodScan capture, in the exact app format (capture-app, depthSource "truedepth").

Textured table + flat plate disc with a box and a cylinder of known volume, seen from an orbit at about 0.3 m.
640x480 float32 depth with range-dependent noise (1.5 mm at 30 cm, growing with z^2) and dropouts, no conf/,
IDENTITY transforms in frames.jsonl, meta poseSource "none". The true trajectory goes to gt_poses.npy
(ARKit camera-to-world, world Z up) and the true volumes to gt.json.

    python tests/make_truedepth_scan.py OUT_DIR [--frames 96] [--noise 0.0015]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_synthetic_scan import look_at_arkit  # noqa: E402

RGB_W, RGB_H = 1280, 960
D_W, D_H = 640, 480
K_RGB = np.array([[1000.0, 0, 640.0], [0, 1000.0, 480.0], [0, 0, 1]])   # 4:3, ~65 deg horizontal FOV
PLATE_R, PLATE_H = 0.09, 1e-6   # the plate is a flat printed disc (different texture, no step): the table plane is the support
BOX_LO, BOX_HI = np.array([-0.07, -0.04]), np.array([-0.01, 0.0])        # box footprint 6 x 4 cm
CYL_C, CYL_R, ITEM_H = np.array([0.04, 0.025]), 0.03, 0.03
BOX_ML = 6 * 4 * 3.0
CYL_ML = float(np.pi * 3.0 ** 2 * 3.0)
_rng = np.random.default_rng(1)
_DIRS = _rng.normal(size=(10, 3)); _DIRS /= np.linalg.norm(_DIRS, axis=1, keepdims=True)
_FREQ = 2 * np.pi / _rng.uniform(0.003, 0.015, 10)       # wavelengths 3-15 mm: SIFT-friendly, resolved at 0.3 mm/px
_PHASE = _rng.uniform(0, 2 * np.pi, 10)
_BASE = np.array([[200, 170, 130], [235, 235, 230], [190, 90, 60], [90, 150, 80]], float)   # table, plate, box, cylinder


def _tex(P: np.ndarray, mat: np.ndarray) -> np.ndarray:
    s = np.sin(P @ _DIRS.T * _FREQ + _PHASE).sum(1) / 10 * 2.2
    return np.clip(_BASE[mat] * (1 + 0.45 * s[:, None]), 0, 255).astype(np.uint8)


def _plane_z(o, d, z0):
    with np.errstate(divide="ignore", invalid="ignore"):
        t = (z0 - o[2]) / d[:, 2]
    return np.where((t > 0) & np.isfinite(t), t, np.inf)


def _cyl(o, d, c, r, z0, z1):
    """Side + top cap of a vertical cylinder; t per ray (inf = miss)."""
    t = np.full(len(d), np.inf)
    ox, oy = o[0] - c[0], o[1] - c[1]
    a = d[:, 0] ** 2 + d[:, 1] ** 2
    b = 2 * (ox * d[:, 0] + oy * d[:, 1])
    disc = b * b - 4 * a * (ox * ox + oy * oy - r * r)
    with np.errstate(divide="ignore", invalid="ignore"):
        ts = (-b - np.sqrt(np.where(disc >= 0, disc, np.nan))) / (2 * a)
    z = o[2] + ts * d[:, 2]
    t = np.where((ts > 0) & (z >= z0) & (z <= z1), ts, t)
    tt = _plane_z(o, d, z1)
    p = o + tt[:, None] * d
    return np.where(((p[:, 0] - c[0]) ** 2 + (p[:, 1] - c[1]) ** 2 <= r * r) & (tt < t), tt, t)


def _box(o, d, lo, hi):
    with np.errstate(divide="ignore", invalid="ignore"):
        t0, t1 = (lo - o) / d, (hi - o) / d
    tmin, tmax = np.minimum(t0, t1).max(1), np.maximum(t0, t1).min(1)
    return np.where((tmax >= tmin) & (tmax > 0), np.maximum(tmin, 1e-9), np.inf)


def cast(o: np.ndarray, d: np.ndarray):
    """-> (t, material id 0 table / 1 plate / 2 box / 3 cylinder) for unit world rays d from o."""
    ts = np.stack([
        _plane_z(o, d, 0.0),
        _cyl(o, d, np.zeros(2), PLATE_R, 0.0, PLATE_H),
        _box(o, d, np.r_[BOX_LO, PLATE_H], np.r_[BOX_HI, PLATE_H + ITEM_H]),
        _cyl(o, d, CYL_C, CYL_R, PLATE_H, PLATE_H + ITEM_H),
    ], 1)
    return ts.min(1), ts.argmin(1)


def _rays(T, w, h, K):
    """World rays through pixel centres of a w x h image with ARKit-convention intrinsics K; -> (dirs_world, d_cv)."""
    us, vs = np.meshgrid(np.arange(w) + 0.5, np.arange(h) + 0.5)
    d_cv = np.stack([(us - K[0, 2]) / K[0, 0], (vs - K[1, 2]) / K[1, 1], np.ones_like(us)], -1).reshape(-1, 3)
    d_w = (d_cv * np.array([1, -1, -1])) @ T[:3, :3].T
    return d_w / np.linalg.norm(d_w, axis=1, keepdims=True), d_cv


def orbit_pose(i: int, n: int, radius: float = 0.20, height: float = 0.22, arc: float = 2 * np.pi) -> np.ndarray:
    a = arc * i / n
    return look_at_arkit(np.array([radius * np.cos(a), radius * np.sin(a), height]), np.array([0, 0, 0.01]))


def write_scan(out: Path, frames: int = 96, noise: float = 0.0015, seed: int = 0, rgb_scale: int = 1,
               textured: bool = True, arc_deg: float = 360.0) -> Path:
    out = Path(out)
    for sub in ("rgb", "depth", "smooth_depth"):
        (out / sub).mkdir(parents=True, exist_ok=True)       # no conf/: TrueDepth has none
    rw, rh, Kr = RGB_W // rgb_scale, RGB_H // rgb_scale, K_RGB / np.array([[rgb_scale], [rgb_scale], [1]])
    Kr[2, 2] = 1
    Kd = np.diag([D_W / rw, D_H / rh, 1.0]) @ Kr
    rng = np.random.default_rng(seed)
    gt, ident = [], np.eye(4).tolist()
    with open(out / "frames.jsonl", "w") as f:
        for i in range(frames):
            T = orbit_pose(i, frames, arc=np.radians(arc_deg))
            gt.append(T)
            o = T[:3, 3]
            d_w, d_cv = _rays(T, D_W, D_H, Kd)
            t, _ = cast(o, d_w)
            z = (t / np.linalg.norm(d_cv, axis=1)).reshape(D_H, D_W)
            z = z + rng.normal(0, 1, z.shape) * noise * (z / 0.3) ** 2
            z = np.where(np.isfinite(z) & (z >= 0.15) & (z <= 0.5) & (rng.random(z.shape) > 0.01), z, 0).astype("<f4")
            z.tofile(out / "depth" / f"{i:06d}.f32")
            z.tofile(out / "smooth_depth" / f"{i:06d}.f32")   # identical, as the app writes it
            d_w, _ = _rays(T, rw, rh, Kr)
            t, mat = cast(o, d_w)
            P = o + np.where(np.isfinite(t), t, 0)[:, None] * d_w
            rgb = _tex(P, mat) if textured else _BASE[mat].astype(np.uint8)   # untextured: geometry-only odometry
            Image.fromarray(rgb.reshape(rh, rw, 3)).save(out / "rgb" / f"{i:06d}.jpg", quality=92)
            f.write(json.dumps({"index": i, "timestamp": i / 15.0, "trackingState": "normal", "intrinsics": Kr.tolist(),
                                "transform": ident, "imageWidth": rw, "imageHeight": rh,
                                "depthWidth": D_W, "depthHeight": D_H}) + "\n")
    np.save(out / "gt_poses.npy", np.array(gt))
    (out / "meta.json").write_text(json.dumps({"formatVersion": 1, "app": "synthetic", "device": "synthetic",
                                               "savedFrames": frames, "depthSource": "truedepth", "poseSource": "none"}))
    (out / "gt.json").write_text(json.dumps({"box_ml": BOX_ML, "cylinder_ml": CYL_ML, 
                                             "noise_m_at_30cm": noise}))
    return out


def pose_error(est_arkit: np.ndarray, gt_arkit: np.ndarray) -> dict:
    """Rigidly align the estimated trajectory to GT (odometry's world is arbitrary), then per-frame errors.
    est/gt: Nx4x4 camera-to-world, same convention. -> mm / deg stats of translation and rotation error."""
    A, B = est_arkit[:, :3, 3], gt_arkit[:, :3, 3]
    ma, mb = A.mean(0), B.mean(0)
    U, _, Vt = np.linalg.svd((A - ma).T @ (B - mb))
    S = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))])
    R = Vt.T @ S @ U.T
    t = mb - R @ ma
    te = np.linalg.norm(A @ R.T + t - B, axis=1) * 1000
    re = np.array([np.degrees(np.arccos(np.clip((np.trace((R @ e[:3, :3]).T @ g[:3, :3]) - 1) / 2, -1, 1)))
                   for e, g in zip(est_arkit, gt_arkit)])
    return {"trans_rmse_mm": float(np.sqrt((te ** 2).mean())), "trans_max_mm": float(te.max()),
            "rot_mean_deg": float(re.mean()), "rot_max_deg": float(re.max())}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--frames", type=int, default=96)
    ap.add_argument("--noise", type=float, default=0.0015)
    ap.add_argument("--plain", action="store_true", help="untextured RGB (no SIFT features)")
    a = ap.parse_args()
    print(write_scan(Path(a.out), a.frames, a.noise, textured=not a.plain))
