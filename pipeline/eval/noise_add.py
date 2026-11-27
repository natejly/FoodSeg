"""Add spatially correlated depth noise (eval.verify2_noise model) to an existing scan root, with a seed salt (verify2_noise has none).

    python -m eval.noise_add SRC DST --sigma-mm 5 --existing-mm 2 [--salt N] [--keys a,b,...]
salt 0 reproduces eval.verify2_noise exactly (seed crc32(key) + 7); salt N seeds crc32(f"{key}#n{N}") + 7. Symlink views, depth/*.f32 rewritten.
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
    ap.add_argument("--salt", type=int, default=0)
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
        seed = zlib.crc32(k.encode()) if a.salt == 0 else zlib.crc32(f"{k}#n{a.salt}".encode())
        rng = np.random.default_rng(seed + 7)
        for f in sorted((s / "depth").glob("*.f32")):
            z = np.fromfile(f, dtype="<f4").reshape(a.dh, a.dw)
            w = rng.normal(0, 1, z.shape)
            c = gaussian_filter(rng.normal(0, 1, z.shape), 3.0)
            c /= c.std()
            n = extra * (np.sqrt(0.2) * w + np.sqrt(0.8) * c)
            np.where(z > 0, np.maximum(z + n, 0.02), 0.0).astype("<f4").tofile(d / "depth" / f.name)
    print("done")


if __name__ == "__main__":
    main()
