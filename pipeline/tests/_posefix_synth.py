"""Tiny synthetic RGB-D scans for the posefix arm tests: a table plane (y = 0) with two spheres and a box, an orbit of ARKit camera poses, analytic depth."""
import json
from pathlib import Path

import numpy as np
from PIL import Image

W, H = 96, 72
F = 100.0


def orbit(n=8, r=0.32, elev=0.8, arc=2 * np.pi * 0.8):
    out = []
    for k in range(n):
        th = arc * k / n
        c = np.array([r * np.cos(elev) * np.cos(th), r * np.sin(elev), r * np.cos(elev) * np.sin(th)])
        z = -c / np.linalg.norm(c)                       # forward
        x = np.cross(z, [0, 1, 0]); x /= np.linalg.norm(x)   # right
        y = np.cross(z, x)                                 # down
        Rcv = np.stack([x, y, z], 1)
        T = np.eye(4)
        T[:3, :3] = Rcv @ np.diag([1.0, -1.0, -1.0])
        T[:3, 3] = c
        out.append(T)
    return np.array(out)


def render(T, bias=None):
    """z-depth (H, W) of the scene from ARKit pose T; pixel centres on integer indices, principal point (W/2 - 0.5, H/2 - 0.5)."""
    v, u = np.mgrid[0:H, 0:W]
    d = np.stack([(u - (W / 2 - 0.5)) / F, (v - (H / 2 - 0.5)) / F, np.ones_like(u, float)], -1)
    R = T[:3, :3] @ np.diag([1.0, -1.0, -1.0])
    dw = d @ R.T
    c = T[:3, 3]
    t = np.full((H, W), np.inf)
    with np.errstate(all="ignore"):
        tp = -c[1] / dw[..., 1]
        t = np.where(tp > 0, tp, t)
        for ctr, rad in (((0.0, 0.03, 0.0), 0.03), ((0.07, 0.02, -0.04), 0.02)):
            oc = c - np.array(ctr)
            b = dw @ oc
            a = (dw ** 2).sum(-1)
            disc = b * b - a * (oc @ oc - rad ** 2)
            ts = (-b - np.sqrt(np.maximum(disc, 0))) / a
            t = np.where((disc > 0) & (ts > 0) & (ts < t), ts, t)
        # box [-0.1,-0.06] x [0,0.025] x [0.03,0.08]
        lo, hi = np.array([-0.1, 0.0, 0.03]), np.array([-0.06, 0.025, 0.08])
        t1, t2 = (lo - c) / dw[..., None, :].squeeze(-2)[..., :] if False else (None, None)
        inv = 1.0 / np.where(np.abs(dw) < 1e-12, 1e-12, dw)
        ta, tb = (lo - c) * inv, (hi - c) * inv
        tn, tf = np.minimum(ta, tb).max(-1), np.maximum(ta, tb).min(-1)
        t = np.where((tf > tn) & (tn > 0) & (tn < t), tn, t)
    t = np.where(np.isfinite(t) & (t < 0.8), t, 0.0)
    if bias is not None:
        t = np.where(t > 0, t - bias, 0.0)
    return t.astype(np.float32)


def write_scan(d, G, noise=0.0, bias=None, seed=0, E=None):
    """Scan dir with depth = clean (+ noise, - bias), gt/depth_clean, frames.jsonl transforms E (default G); returns (dir, clean (n,H,W))."""
    d = Path(d)
    rng = np.random.default_rng(seed)
    for sub in ("rgb", "depth", "conf", "smooth_depth", "gt/depth_clean"):
        (d / sub).mkdir(parents=True, exist_ok=True)
    rows, cleans = [], []
    for i, T in enumerate(G):
        clean = render(T)
        dep = render(T, bias)
        if noise:
            dep = np.where(dep > 0, dep + rng.normal(0, noise, dep.shape).astype(np.float32), 0).astype(np.float32)
        n = f"{i:06d}"
        clean.tofile(d / "gt/depth_clean" / f"{n}.f32")
        dep.tofile(d / "depth" / f"{n}.f32")
        dep.tofile(d / "smooth_depth" / f"{n}.f32")
        np.full((H, W), 2, np.uint8).tofile(d / "conf" / f"{n}.u8")
        Image.fromarray(np.full((H, W, 3), 128, np.uint8)).save(d / "rgb" / f"{n}.jpg")
        rows.append({"index": i, "timestamp": float(i), "trackingState": "normal", "intrinsics": [[F, 0, W / 2], [0, F, H / 2], [0, 0, 1]],
                     "transform": (G[i] if E is None else E[i]).tolist(), "imageWidth": W, "imageHeight": H, "depthWidth": W, "depthHeight": H})
        cleans.append(clean)
    (d / "frames.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (d / "meta.json").write_text(json.dumps({"formatVersion": 1}))
    return d, np.array(cleans)


def perturb(G, t_mm=2.0, r_deg=0.3, seed=1):
    rng = np.random.default_rng(seed)
    out = G.copy()
    for i in range(len(G)):
        w = rng.normal(0, np.radians(r_deg), 3)
        K = np.array([[0, -w[2], w[1]], [w[2], 0, -w[0]], [-w[1], w[0], 0]])
        R = np.eye(3) + K + 0.5 * K @ K
        out[i, :3, :3] = R @ G[i, :3, :3]
        out[i, :3, 3] += rng.normal(0, t_mm / 1e3, 3)
    return out
