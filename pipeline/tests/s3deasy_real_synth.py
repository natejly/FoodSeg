"""A synthetic TWO-ITEM real-scan layout for the tests of tools.s3deasy_real_cells (the midterm's data layout): two spheres on the plane y = 0 (item A = id 1 'kiwi', item B = id 2 'sweet_potato'), cameras on a ring.

`make_real(root)` writes
    root/scans/<scan>/   frames.jsonl (ARKit poses, intrinsics for 1920 px, a 96 x 72 depth map), masks/<frame>.png (960 x 720 label maps by ray casting: 1 = A, 2 = B, nearer sphere wins), depth/<frame>.f32 (z-depth of the nearest
                         sphere), lift.npz (visible surface points, labels 1 and 2)
    root/views/          <scan>__kiwi__f<frame>.npz and <scan>__sweet_potato__f<frame>.npz (the midterm's view files: plane_n, plane_d, item_id, name, the raw pose)
    root/sam3d/          <view stem>__pm.npz (icosphere "SAM 3D" meshes at a known pose, one per view)
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image

import s3deasy_synth as SY

SCAN = "20261099_000001_scan"
SPHERES = {1: ("kiwi", 0.035, np.array([-0.05, 0.035, 0.0])), 2: ("sweet_potato", 0.045, np.array([0.045, 0.045, 0.01]))}
ARKIT_TO_CV = np.diag([1.0, -1.0, -1.0, 1.0])


def cast(T: np.ndarray, K: np.ndarray, w: int, h: int, step: float) -> tuple[np.ndarray, np.ndarray]:
    """(label map, z-depth) of the nearest sphere along the ray through the centre of every pixel (a block of `step` x `step` image pixels; continuous coordinates, `project` of fusion.py subtracts 0.5 to get the index)."""
    jj, ii = np.meshgrid(np.arange(w), np.arange(h))
    u, v = (jj + 0.5) * step, (ii + 0.5) * step
    d = np.stack([(u - K[0, 2]) / K[0, 0], (v - K[1, 2]) / K[1, 1], np.ones_like(u)], -1).reshape(-1, 3)
    best, lab = np.full(len(d), np.inf), np.zeros(len(d), np.uint8)
    for sid, (_, r, c) in SPHERES.items():
        cc = T[:3, :3].T @ (c - T[:3, 3])
        a, b, e = (d * d).sum(1), -2 * d @ cc, cc @ cc - r * r
        disc = b * b - 4 * a * e
        hit = disc > 0
        t = np.where(hit, (-b - np.sqrt(np.where(hit, disc, 0.0))) / (2 * a), np.inf)
        ok = hit & (t > 0) & (t < best)
        best, lab = np.where(ok, t, best), np.where(ok, sid, lab).astype(np.uint8)
    z = np.where(np.isfinite(best), best, 0.0)
    return lab.reshape(h, w), z.reshape(h, w).astype(np.float32)


def make_real(root: Path, n_frames=24, picks=None, tracking_limited=()) -> dict:
    import trimesh
    root = Path(root)
    scan, views, sam = root / "scans" / SCAN, root / "views", root / "sam3d"
    for d in (scan / "masks", scan / "depth", views, sam):
        d.mkdir(parents=True, exist_ok=True)
    Ts = SY.ring_cameras(n_frames, 360.0, centre=(0.0, 0.04, 0.0), dist=0.5)
    Kfull = SY.K960 * 2.0
    Kfull[2, 2] = 1.0
    with open(scan / "frames.jsonl", "w") as fh:
        for k, T in enumerate(Ts):
            fh.write(json.dumps({"index": k, "trackingState": "limited" if k in tracking_limited else "normal", "imageWidth": 1920, "imageHeight": 1440, "intrinsics": Kfull.tolist(), "depthWidth": 96, "depthHeight": 72,
                                 "transform": (T @ ARKIT_TO_CV).tolist()}) + "\n")
    for k, T in enumerate(Ts):
        lab, _ = cast(T, SY.K960, 960, 720, 1.0)
        Image.fromarray(lab).save(scan / "masks" / f"{k:06d}.png")
        _, z = cast(T, SY.K960, 96, 72, 10.0)
        z.tofile(scan / "depth" / f"{k:06d}.f32")
    pts, labs = [], []
    for sid, (_, r, c) in SPHERES.items():
        p = SY.fib_sphere(5000, r, c)
        p = p[p[:, 1] > 0.002]
        pts.append(p), labs.append(np.full(len(p), sid))
    np.savez(scan / "lift.npz", xyz=np.vstack(pts).astype(np.float32), lift_label=np.concatenate(labs).astype(np.int16))
    picks = list(range(0, n_frames, max(n_frames // 12, 1)))[:12] if picks is None else list(picks)
    ico = trimesh.creation.icosphere(subdivisions=3, radius=SY.R_LOCAL)
    for sid, (name, r, c) in SPHERES.items():
        for k in picks:
            stem = f"{SCAN}__{name}__f{k:06d}"
            np.savez(views / f"{stem}.npz", rgb=np.zeros((720, 960, 3), np.uint8), mask=np.zeros((720, 960), bool), depth=np.full((720, 960), np.nan, np.float32), K=SY.K960, T_cw=Ts[k], plane_n=np.array([0.0, 1.0, 0.0]),
                     plane_d=0.0, item_id=sid, name=name, frame=k)
            np.savez(sam / f"{stem}__pm.npz", verts=np.asarray(ico.vertices, np.float32), faces=np.asarray(ico.faces), quat=np.array([1.0, 0.0, 0.0, 0.0], np.float32),
                     trans=SY.sam_pose_for(Ts[k], c).astype(np.float32), scale=np.array([0.85 * r / SY.R_LOCAL], np.float32), sec=1.0)
    return {"root": root, "scan_dir": scan, "views": views, "sam": sam, "T": Ts, "picks": picks}
