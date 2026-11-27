"""Verifier-2: fresh pose-drift realisations on a scan root, different seed and/or larger magnitude than eval.nv3d_drift.

    python -m eval.verify2_drift SRC_ROOT DST_ROOT --salt 1 --scale 1.5 [--keys a,b,...]
Same generator as eval.nv3d_drift (synth.lidar.perturb_poses via nv3d_drift.drift), same target-RMS law U(4,21) mm, but seed = crc32(key#salt)
(salt 0 = crc32(key) = the original realisation) and target RMS x scale.  Symlink views; only frames.jsonl is rewritten.
"""
from __future__ import annotations

import argparse
import json
import os
import zlib
from pathlib import Path

import numpy as np

from eval.nv3d_drift import drift


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("src", type=Path)
    ap.add_argument("dst", type=Path)
    ap.add_argument("--salt", type=int, default=1)
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--keys", default="")
    ap.add_argument("--lo-mm", type=float, default=4.0)
    ap.add_argument("--hi-mm", type=float, default=21.0)
    a = ap.parse_args()
    want = set(a.keys.split(",")) if a.keys else None
    stats = {}
    for g in sorted((a.src / "orbit").glob("*/gt.json")):
        s, k = g.parent, g.parent.name
        if want is not None and k not in want:
            continue
        d = a.dst / "orbit" / k
        d.mkdir(parents=True, exist_ok=True)
        for n in ("rgb", "depth", "conf", "meta.json", "gt", "gt.json"):
            if not (d / n).exists():
                os.symlink((s / n).resolve(), d / n)
        rows = [json.loads(l) for l in (s / "frames.jsonl").read_text().splitlines() if l.strip()]
        T = np.array([r["transform"] for r in rows])
        seed = zlib.crc32(k.encode()) if a.salt == 0 else zlib.crc32(f"{k}#{a.salt}".encode())
        tgt = float(np.random.default_rng(seed).uniform(a.lo_mm, a.hi_mm)) * a.scale
        P, r = drift(T, seed, tgt)
        for row, t in zip(rows, P):
            row["transform"] = t.tolist()
        (d / "frames.jsonl").write_text("\n".join(json.dumps(r_) for r_ in rows) + "\n")
        stats[k] = {"trans_rms_mm": r, "target_mm": tgt}
    (a.dst / "drift_stats.json").write_text(json.dumps(stats, indent=1))
    v = np.array([x["trans_rms_mm"] for x in stats.values()])
    print(len(v), "scans, trans RMS mm p10/50/90", np.percentile(v, [10, 50, 90]).round(1))


if __name__ == "__main__":
    main()
