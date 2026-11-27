"""Signed bias / APE of plane envelope and auto carve on the nvsynth pilot rows, per footprint setting.

    python -m eval.footprint_synth_report LABEL=ROOT/COND [LABEL=ROOT/COND ...]     (ROOT/COND holds rows_val.json, rows_test.json)

Items: gt_ml > 1 mL and on the dish (as results/sam3d_synth/drift). Columns: median signed % / APE median / APE mean, vs gt_ml.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np


def rows(d: Path, splits=("val", "test")):
    out = []
    for s in splits:
        f = d / f"rows_{s}.json"
        if f.exists():
            out += [r for r in json.loads(f.read_text()) if r["gt_ml"] > 1 and not r.get("off_container")]
    return out


def st(rs, k):
    v = [r for r in rs if r.get(k) is not None and np.isfinite(r[k])]
    b = np.array([100 * (r[k] - r["gt_ml"]) / r["gt_ml"] for r in v])
    return f"{np.median(b):+.1f} / {np.median(np.abs(b)):.1f} / {np.abs(b).mean():.1f}"


if __name__ == "__main__":
    print("| run | n | plane envelope | auto k=1 (carved) |\n|---|---|---|---|")
    for spec in sys.argv[1:]:
        label, d = spec.split("=", 1)
        rs = rows(Path(d))
        print(f"| {label} | {len(rs)} | {st(rs, 'env_ml')} | {st(rs, 'auto1.0_ml')} |")
