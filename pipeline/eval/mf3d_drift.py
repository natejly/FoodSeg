"""Pose-drift condition for the MF3D fake ARKit scans (no re-render: depth/RGB/masks are the exact-pose renders, only the
recorded poses in frames.jsonl change, like a real tracker that reports a drifting pose for correct sensor data).

    python -m eval.mf3d_drift SRC_ROOT DST_ROOT KEYS.txt          # DST_ROOT/<cond>/orbit/<key>/ symlink views
    python -m eval.mf3d_drift --calibrate                         # drift statistics next to the real / nvsynth numbers

Model: per-frame increments of the camera centre (world, per axis) and of a world-frame rotation (about the camera centre)
are i.i.d. Gaussian and accumulate from frame 0 (random walk, frame 0 exact), plus i.i.d. jitter on every frame.
    real    1.2 mm + 0.10 deg per step per axis, jitter 1.2 mm / 0.1 deg   (matches real ARKit and the nvsynth sim, see --calibrate)
    heavy   3.0 mm + 0.30 deg per step, same jitter
Both conditions reuse the same standard-normal draws per object (paired comparison); seed = crc32(key).
"""
from __future__ import annotations

import argparse
import json
import zlib
from pathlib import Path

import numpy as np

CONDS = {"none": (0.0, 0.0, 0.0), "real": (1.2, 0.10, 1.0), "heavy": (3.0, 0.30, 1.0)}   # walk mm, walk deg, jitter x (1.2 mm, 0.1 deg)
JIT_MM, JIT_DEG = 1.2, 0.1


def _rotvec(a: np.ndarray) -> np.ndarray:
    """Rotation matrices from rotation vectors (rad), (n, 3) -> (n, 3, 3)."""
    th = np.linalg.norm(a, axis=1)[:, None, None]
    k = a / np.maximum(np.linalg.norm(a, axis=1)[:, None], 1e-12)
    K = np.zeros((len(a), 3, 3))
    K[:, 0, 1], K[:, 0, 2], K[:, 1, 0], K[:, 1, 2], K[:, 2, 0], K[:, 2, 1] = -k[:, 2], k[:, 1], k[:, 2], -k[:, 0], -k[:, 1], k[:, 0]
    return np.eye(3) + np.sin(th) * K + (1 - np.cos(th)) * K @ K


def drift_poses(T: np.ndarray, cond: str, seed: int = 0, jitter: bool = True) -> np.ndarray:
    """T: (n, 4, 4) true camera-to-world. Returns the recorded (drifted) poses. Frame 0 keeps only the jitter."""
    walk_mm, walk_deg, _ = CONDS[cond]
    rng = np.random.default_rng(seed)
    n = len(T)
    dt, da, jt, ja = (rng.normal(0, 1, (n, 3)) for _ in range(4))      # same draws for every condition
    dt[0] = da[0] = 0
    D_t = np.cumsum(dt, 0) * walk_mm / 1000
    D_r = _rotvec(np.radians(np.cumsum(da, 0) * walk_deg))
    if jitter and cond != "none":
        D_t = D_t + jt * JIT_MM / 1000
        D_r = _rotvec(np.radians(ja * JIT_DEG)) @ D_r
    out = T.copy()
    out[:, :3, :3] = D_r @ T[:, :3, :3]
    out[:, :3, 3] = T[:, :3, 3] + D_t
    return out


def stats(T: np.ndarray, Td: np.ndarray) -> dict:
    """mean-frame offset = |mean over frames of the position error| (where the fused cloud ends up vs the GT frame), end offset,
    inter-frame error (change of the error between consecutive frames), end rotation error, 1 s-gap NN-like is not computed."""
    e = Td[:, :3, 3] - T[:, :3, 3]
    ang = np.degrees(np.arccos(np.clip((np.trace(Td[:, :3, :3] @ T[:, :3, :3].transpose(0, 2, 1), axis1=1, axis2=2) - 1) / 2, -1, 1)))
    return dict(mean_frame=np.linalg.norm(e.mean(0)) * 1e3, end=np.linalg.norm(e[-1]) * 1e3,
                inter=np.median(np.linalg.norm(np.diff(e, axis=0), axis=1)) * 1e3, rot_end=ang[-1], rot_mean=ang.mean())


def calibrate() -> None:
    print("| cond | mean-frame offset p50 / p90 (mm) | end offset p50 (mm) | inter-frame p50 (mm) | end rot p50 (deg) |\n|---|---|---|---|---|")
    base = np.tile(np.eye(4), (26, 1, 1))
    for c in CONDS:
        s = [stats(base, drift_poses(base, c, k)) for k in range(500)]
        g = lambda k, q: np.percentile([x[k] for x in s], q)
        print(f"| {c} | {g('mean_frame', 50):.1f} / {g('mean_frame', 90):.1f} | {g('end', 50):.1f} | {g('inter', 50):.1f} | {g('rot_end', 50):.2f} |")
    print("\ntargets: nvsynth mean-frame 5 / 10, end 9.5, inter-frame 3.5, rotation 0.6 deg; real ARKit jitter 1.1-1.9 mm, first-vs-last cloud offset 0.4-2.1 cm")


def make_views(src: Path, dst: Path, keys: list[str], conds=("none", "real", "heavy")) -> None:
    import os
    for c in conds:
        for k in keys:
            s, d = src / "orbit" / k, dst / c / "orbit" / k
            d.mkdir(parents=True, exist_ok=True)
            for n in ("rgb", "depth", "conf", "meta.json", "gt", "gt.json"):
                if not (d / n).exists():
                    os.symlink((s / n).resolve(), d / n)
            rows = [json.loads(l) for l in (s / "frames.jsonl").read_text().splitlines() if l.strip()]
            T = np.array([r["transform"] for r in rows])
            for r, t in zip(rows, drift_poses(T, c, zlib.crc32(k.encode()))):
                r["transform"] = t.tolist()
            (d / "frames.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("src", nargs="?", type=Path)
    ap.add_argument("dst", nargs="?", type=Path)
    ap.add_argument("keys", nargs="?", type=Path)
    ap.add_argument("--calibrate", action="store_true")
    a = ap.parse_args()
    if a.calibrate:
        calibrate()
    else:
        make_views(a.src, a.dst, [l.strip() for l in a.keys.read_text().splitlines() if l.strip()])
