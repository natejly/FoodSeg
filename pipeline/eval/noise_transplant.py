"""Build a scan root whose depth / masks come from SRC and whose poses are given by an eval.noise_pose output dir (refined poses of another run) or
by an injected pose error, to run the carve with a controlled pose set (run with --no-pose-refine).

    python -m eval.noise_transplant SRC DST --poses POSE_DIR [--keys-file F]          # poses = the `refined` field of POSE_DIR/<key>.json
    python -m eval.noise_transplant SRC DST --gt GT_ROOT --inject-mm 2 --seed 3 [--keys-file F]
        # poses = GT poses of GT_ROOT with a smooth random walk of per-frame world-frame corrections: translation RMS `inject-mm` (horizontal 2/3, vertical 1/3), rotation
        # inject-mm * 0.1 deg per mm (the ratio of the real drift generator), the walk step-correlated like eval.nv3d_drift's (AR(1), momentum 0.6)
Symlink views; only frames.jsonl is rewritten.  CV -> ARKit: transform = T_cv @ inv(diag(1, -1, -1, 1)).
"""
from __future__ import annotations

import argparse
import json
import os
import zlib
from pathlib import Path

import numpy as np

A2C = np.diag([1.0, -1.0, -1.0, 1.0])


def rot(w):
    th = np.linalg.norm(w)
    if th < 1e-12:
        return np.eye(3)
    k = w / th
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(th) * K + (1 - np.cos(th)) * K @ K


def inject(Tw: np.ndarray, rms_mm: float, seed: int) -> np.ndarray:
    """Tw (n,4,4) camera-to-world (ARKit convention, y up). Smooth AR(1) walk of world-frame corrections, mean removed."""
    rng = np.random.default_rng(seed)
    n = len(Tw)
    t = np.zeros((n, 3)); w = np.zeros((n, 3)); vt = np.zeros(3); vw = np.zeros(3)
    for i in range(n):
        vt = 0.6 * vt + rng.normal(0, 1, 3) * np.array([1.0, 0.5, 1.0])
        vw = 0.6 * vw + rng.normal(0, 1, 3)
        t[i] = (t[i - 1] if i else 0) + vt
        w[i] = (w[i - 1] if i else 0) + vw
    t -= t.mean(0); w -= w.mean(0)
    t *= rms_mm * 1e-3 / max(np.sqrt((t ** 2).sum(1).mean()), 1e-12)
    w *= np.radians(0.1 * rms_mm) / max(np.sqrt((w ** 2).sum(1).mean()), 1e-12)
    out = Tw.copy()
    for i in range(n):
        D = np.eye(4); D[:3, :3] = rot(w[i]); D[:3, 3] = t[i]
        out[i] = D @ Tw[i]
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("src", type=Path)
    ap.add_argument("dst", type=Path)
    ap.add_argument("--poses", type=Path, default=None)
    ap.add_argument("--gt", type=Path, default=None)
    ap.add_argument("--inject-mm", type=float, default=0.0)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--keys-file", default="")
    a = ap.parse_args()
    want = set(Path(a.keys_file).read_text().strip().replace("\n", ",").split(",")) if a.keys_file else None
    n_done = 0
    for g in sorted((a.src / "orbit").glob("*/gt.json")):
        s, k = g.parent, g.parent.name
        if want is not None and k not in want:
            continue
        rows = [json.loads(l) for l in (s / "frames.jsonl").read_text().splitlines() if l.strip()]
        if a.poses is not None:
            pj = a.poses / f"{k}.json"
            if not pj.exists():
                continue
            j = json.loads(pj.read_text())
            ref = {i: np.array(p).reshape(4, 4) for i, p in zip(j["idx"], j["refined"])}
            for r in rows:
                r["transform"] = (ref[r["index"]] @ np.linalg.inv(A2C)).tolist()
        else:
            grows = [json.loads(l) for l in (a.gt / "orbit" / k / "frames.jsonl").read_text().splitlines() if l.strip()]
            Tw = inject(np.array([r["transform"] for r in grows]), a.inject_mm, zlib.crc32(f"{k}#{a.seed}".encode()))
            for r, t in zip(rows, Tw):
                r["transform"] = t.tolist()
        d = a.dst / "orbit" / k
        d.mkdir(parents=True, exist_ok=True)
        for nme in ("rgb", "depth", "conf", "meta.json", "gt", "gt.json"):
            if not (d / nme).exists():
                os.symlink((s / nme).resolve(), d / nme)
        (d / "frames.jsonl").write_text("\n".join(json.dumps(r_) for r_ in rows) + "\n")
        n_done += 1
    print(n_done, "scans ->", a.dst)


if __name__ == "__main__":
    main()
