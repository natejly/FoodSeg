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


def decompose(dst: Path, scans_d: Path, scans_dd: Path, part: str) -> None:
    """Keep only one part of the REAL drift (scans_dd vs GT scans_d): D_i = T_drift T_gt^-1 = [R | t] in the world frame, R = R_tilt Ry(yaw) (world y up).
    part: hxz (horizontal translation only), yaw (yaw only), vtilt (vertical translation + tilt/roll only), full (all, sanity)."""
    for s in sorted((scans_d / "orbit").glob("*/gt.json")):
        s, k = s.parent, s.parent.name
        d = dst / "orbit" / k
        d.mkdir(parents=True, exist_ok=True)
        for n in ("rgb", "depth", "conf", "meta.json", "gt", "gt.json"):
            if not (d / n).exists():
                os.symlink((s / n).resolve(), d / n)
        gt = [json.loads(l) for l in (s / "frames.jsonl").read_text().splitlines() if l.strip()]
        dr = [json.loads(l) for l in (scans_dd / "orbit" / k / "frames.jsonl").read_text().splitlines() if l.strip()]
        rows = []
        for g, r in zip(gt, dr):
            Tg, Td = np.array(g["transform"]), np.array(r["transform"])
            D = Td @ np.linalg.inv(Tg)
            R, t = D[:3, :3], D[:3, 3]
            yaw = np.arctan2(R[0, 2] - R[2, 0], R[0, 0] + R[2, 2])             # rotation about world y (small-angle accurate)
            Ry = np.array([[np.cos(yaw), 0, np.sin(yaw)], [0, 1, 0], [-np.sin(yaw), 0, np.cos(yaw)]])
            Rt = R @ Ry.T
            E = np.eye(4)
            if part == "hxz":
                E[:3, 3] = [t[0], 0, t[2]]
            elif part == "yaw":
                E[:3, :3] = Ry
            elif part == "vtilt":
                E[:3, :3], E[:3, 3] = Rt, [0, t[1], 0]
            else:
                E = D
            r = dict(r); r["transform"] = (E @ Tg).tolist()
            rows.append(r)
        (d / "frames.jsonl").write_text("\n".join(json.dumps(r_) for r_ in rows) + "\n")


def main() -> None:
    if len(__import__("sys").argv) > 1 and __import__("sys").argv[1] == "decomp":
        _, _, dst, scans_d, scans_dd, part = __import__("sys").argv
        return decompose(Path(dst), Path(scans_d), Path(scans_dd), part)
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
