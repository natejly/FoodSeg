"""Verifier-2: add spatially correlated depth noise to the depth of an existing scan root (symlink views; depth/*.f32 rewritten).

    python -m eval.verify2_noise SRC_ROOT DST_ROOT --sigma-mm 5 --existing-mm 2 [--keys ...]
Noise model = eval.hull_noise (80 % of the variance from a 3 px Gaussian-filtered field, 20 % white).  The source scans already hold iid noise of
--existing-mm, so the ADDED noise has std sqrt(sigma^2 - existing^2): total variance = sigma^2, correlated share 0.8*(1-existing^2/sigma^2) = 0.67 of the total
(MF3D 5 mm set: 0.8).  Valid pixels only (depth > 0).  Seeded by crc32(key).
"""
from __future__ import annotations

import argparse
import os
import zlib
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("src", type=Path)
    ap.add_argument("dst", type=Path)
    ap.add_argument("--sigma-mm", type=float, default=5.0)
    ap.add_argument("--existing-mm", type=float, default=2.0)
    ap.add_argument("--keys", default="")
    ap.add_argument("--dh", type=int, default=192)
    ap.add_argument("--dw", type=int, default=256)
    a = ap.parse_args()
    want = set(a.keys.split(",")) if a.keys else None
    extra = np.sqrt(max(a.sigma_mm ** 2 - a.existing_mm ** 2, 0)) / 1000
    for g in sorted((a.src / "orbit").glob("*/gt.json")):
        s, k = g.parent, g.parent.name
        if want is not None and k not in want:
            continue
        d = a.dst / "orbit" / k
        (d / "depth").mkdir(parents=True, exist_ok=True)
        for n in ("rgb", "conf", "meta.json", "gt", "gt.json", "frames.jsonl"):
            if not (d / n).exists():
                os.symlink((s / n).resolve(), d / n)
        rng = np.random.default_rng(zlib.crc32(k.encode()) + 7)
        for f in sorted((s / "depth").glob("*.f32")):
            z = np.fromfile(f, dtype="<f4")
            assert z.size == a.dh * a.dw, (f, z.size)
            z = z.reshape(a.dh, a.dw)
            w = rng.normal(0, 1, z.shape)
            c = gaussian_filter(rng.normal(0, 1, z.shape), 3.0)
            c /= c.std()
            n = extra * (np.sqrt(0.2) * w + np.sqrt(0.8) * c)
            o = np.where(z > 0, np.maximum(z + n, 0.02), 0.0).astype("<f4")
            o.tofile(d / "depth" / f.name)
    print("done")


if __name__ == "__main__":
    main()
