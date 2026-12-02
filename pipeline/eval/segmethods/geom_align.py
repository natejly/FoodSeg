"""Apply the per-scene translation found by eval.segbench_anatomy --align (aligned baseline dir vs baseline lift) to
geom seg dirs, writing <out>/<scene>.seg.npz/.seg.json. Evaluation only (the shift uses GT in the scorer path).

python -m eval.segmethods.geom_align --lift RUNS --aligned ALIGNED_BASE --seg SEG --out OUT [--scenes LIST]
"""
from __future__ import annotations

import argparse
import shutil
from pathlib import Path

import numpy as np


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--lift", required=True)
    ap.add_argument("--aligned", required=True)
    ap.add_argument("--seg", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for f in sorted(Path(a.seg).glob("*.seg.npz")):
        s = f.name.split(".")[0]
        L = np.load(Path(a.lift) / f"{s}.lift.npz", allow_pickle=True)["xyz"].astype(np.float64)
        A = np.load(Path(a.aligned) / f"{s}.seg.npz")["xyz"].astype(np.float64)
        shift = (A - L).mean(0)
        z = np.load(f)
        np.savez_compressed(out / f.name, xyz=(z["xyz"].astype(np.float64) + shift).astype(np.float32), label=z["label"])
        j = f.with_name(s + ".seg.json")
        if j.exists():
            shutil.copy(j, out / j.name)


if __name__ == "__main__":
    main()
