"""How exact must the poses be? Perturb the GT poses of the NV-3D noisy-depth scans per DoF group and run the volume benchmark on them.

    python -m eval.pose_sensitivity SRC_ROOT(scans_d) DST_ROOT KIND MAG [--seed 0]

KIND: horiz (world x/z shift, mm), vert (world y shift, mm), rot (rotation about the camera centre, deg), all three scaled together.
Each frame gets an independent Gaussian perturbation of per-axis std MAG (horiz: per horizontal axis; rot: per axis). The scans are
symlink views (new frames.jsonl); depth / masks / gt.json stay in the true frame.
"""
from __future__ import annotations

import argparse
import json
import os
import zlib
from pathlib import Path

import numpy as np


def rodrigues(w):
    th = np.linalg.norm(w)
    if th < 1e-12:
        return np.eye(3)
    k = w / th
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(th) * K + (1 - np.cos(th)) * K @ K


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("src", type=Path)
    ap.add_argument("dst", type=Path)
    ap.add_argument("kind", choices=["horiz", "vert", "rot", "all"])
    ap.add_argument("mag", type=float)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    for s in sorted((a.src / "orbit").glob("*/gt.json")):
        s, k = s.parent, s.parent.name
        d = a.dst / "orbit" / k
        d.mkdir(parents=True, exist_ok=True)
        for n in ("rgb", "depth", "conf", "meta.json", "gt", "gt.json"):
            if not (d / n).exists():
                os.symlink((s / n).resolve(), d / n)
        rng = np.random.default_rng(zlib.crc32(k.encode()) + a.seed)
        rows = [json.loads(l) for l in (s / "frames.jsonl").read_text().splitlines() if l.strip()]
        for r in rows:
            T = np.array(r["transform"])
            if a.kind in ("horiz", "all"):
                T[0, 3] += rng.normal(0, a.mag * 1e-3); T[2, 3] += rng.normal(0, a.mag * 1e-3)
            if a.kind in ("vert", "all"):
                T[1, 3] += rng.normal(0, a.mag * 1e-3 * (0.5 if a.kind == "all" else 1.0))
            if a.kind in ("rot", "all"):
                T[:3, :3] = T[:3, :3] @ rodrigues(rng.normal(0, np.radians(a.mag * (0.1 if a.kind == "all" else 1.0)), 3))
            r["transform"] = T.tolist()
        (d / "frames.jsonl").write_text("\n".join(json.dumps(r_) for r_ in rows) + "\n")


if __name__ == "__main__":
    main()
