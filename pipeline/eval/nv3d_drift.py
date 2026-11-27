"""Pose-drift views of rendered orbit scans (synth.lidar.perturb_poses: smooth SE(3) random walk + jumps), symlinks + new frames.jsonl.

    python -m eval.nv3d_drift SRC_ROOT DST_ROOT [--lo-mm 4 --hi-mm 21]       # DST_ROOT/orbit/<key>/

Per scan, target translation RMS (of the drift D_i t, over frames) ~ U(lo, hi) mm = the real ARKit range 0.4-2.1 cm; the walk is
re-run with step / jump sizes scaled so it hits the target (same seed, so the path shape is kept). Stats go to DST_ROOT/drift_stats.json.
GT stays in the true frame (depth, masks, gt.json are the exact-pose renders).
"""
from __future__ import annotations

import argparse
import json
import os
import zlib
from dataclasses import replace
from pathlib import Path

import numpy as np

from synth.lidar import PoseNoiseParams, perturb_poses


def drift(T: np.ndarray, seed: int, target_mm: float):
    base = PoseNoiseParams()
    rms = lambda P: float(np.sqrt(np.mean(np.sum((np.array(P)[:, :3, 3] - T[:, :3, 3]) ** 2, 1)))) * 1e3     # noqa: E731
    f = 1.0
    for _ in range(3):                                      # linear in the scale up to the rotation lever arm: 3 passes settle it
        p = replace(base, trans_step_m=base.trans_step_m * f, rot_step_deg=base.rot_step_deg * f,
                    jump_m=tuple(j * f for j in base.jump_m))
        P = perturb_poses(list(T), np.random.default_rng(seed), p)
        r = rms(P)
        f *= target_mm / max(r, 1e-6)
    return np.array(P), r


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("src", type=Path)
    ap.add_argument("dst", type=Path)
    ap.add_argument("--lo-mm", type=float, default=4.0)
    ap.add_argument("--hi-mm", type=float, default=21.0)
    a = ap.parse_args()
    stats = {}
    for s in sorted((a.src / "orbit").glob("*/gt.json")):
        s, k = s.parent, s.parent.name
        d = a.dst / "orbit" / k
        d.mkdir(parents=True, exist_ok=True)
        for n in ("rgb", "depth", "conf", "meta.json", "gt", "gt.json"):
            if not (d / n).exists():
                os.symlink((s / n).resolve(), d / n)
        rows = [json.loads(l) for l in (s / "frames.jsonl").read_text().splitlines() if l.strip()]
        T = np.array([r["transform"] for r in rows])
        seed = zlib.crc32(k.encode())
        P, r = drift(T, seed, np.random.default_rng(seed).uniform(a.lo_mm, a.hi_mm))
        for row, t in zip(rows, P):
            row["transform"] = t.tolist()
        (d / "frames.jsonl").write_text("\n".join(json.dumps(r_) for r_ in rows) + "\n")
        stats[k] = {"trans_rms_mm": r, "end_mm": float(np.linalg.norm(P[-1, :3, 3] - T[-1, :3, 3]) * 1e3)}
    (a.dst / "drift_stats.json").write_text(json.dumps(stats, indent=1))
    v = np.array([x["trans_rms_mm"] for x in stats.values()])
    print(f"{len(v)} scans, translation RMS mm: min {v.min():.1f} p50 {np.median(v):.1f} max {v.max():.1f}")


if __name__ == "__main__":
    main()
