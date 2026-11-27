"""Aggregate eval.carve_decomp output: python -m eval.carve_decomp_report DECOMP_DIR [SPLIT_JSON]  (markdown to stdout)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2] / "results/metafood3d/e2e/runs"
COLS = ["v_in2", "v_in1", "v_topmap", "v_cap", "v1", "v1_1mm", "v1_all", "v2", "v3", "v4", "v4_s1", "v4_1mm"]


def main():
    d = Path(sys.argv[1])
    split = json.loads(Path(sys.argv[2] if len(sys.argv) > 2 else ROOT / "drift_v1/split.json").read_text())
    rows = [json.loads(f.read_text()) for f in sorted(d.glob("*.json"))]
    rows = [r for r in rows if r["key"] in split]
    for sp in ("dev", "test"):
        rr = [r for r in rows if split[r["key"]] == sp]
        g = np.array([r["v_gt"] for r in rr])
        print(f"\n### {sp} (n={len(rr)}): signed error vs mesh volume, % (median / mean), mean |.| in brackets\n\n| quantity | median | mean | mean abs |\n|---|---|---|---|")
        for c in COLS:
            e = 100 * (np.array([r[c] for r in rr]) - g) / g
            print(f"| {c} | {np.median(e):+.1f} | {e.mean():+.1f} | {np.abs(e).mean():.1f} |")
        print("\nstep (median of per-object differences, % of mesh volume): "
              + ", ".join(f"{a}->{b} {np.median(100 * (np.array([r[b] for r in rr]) - np.array([r[a] for r in rr])) / g):+.1f}" for a, b in
                          [("v_gt", "v1"), ("v1", "v2"), ("v2", "v3"), ("v3", "v4"), ("v4", "v4_s1"), ("v4", "v4_1mm"), ("v1", "v1_1mm"), ("v1", "v1_all")]))
        ex = {k: np.median(100 * np.array([r[k] for r in rr]) / g) for k in ("ex_under", "ex_cavity", "ex_above")}
        print("hull excess split (median % of mesh volume): " + ", ".join(f"{k} {v:.1f}" for k, v in ex.items()))
        print(f"fp_pipe / fp_gt median {np.median([r['fp_pipe_cm2'] / r['fp_gt_cm2'] for r in rr]):.3f}, plane_off_mm median {np.median([r['plane_off_mm'] for r in rr]):+.2f}, "
              f"margin_mm median {np.median([r['margin_mm'] for r in rr]):.2f}")
        bins = [(0, 60), (60, 120), (120, 250), (250, 1e9)]
        print("\n| gt volume bin mL | n | v1 hull | v3 clean carve | v4 pipeline | v4 1mm |\n|---|---|---|---|---|---|")
        for lo, hi in bins:
            b = [r for r in rr if lo <= r["v_gt"] < hi]
            if b:
                gg = np.array([r["v_gt"] for r in b])
                f = lambda c: f"{np.median(100 * (np.array([r[c] for r in b]) - gg) / gg):+.1f}"      # noqa: E731
                print(f"| {lo}-{hi if hi < 1e8 else 'inf'} | {len(b)} | {f('v1')} | {f('v3')} | {f('v4')} | {f('v4_1mm')} |")


if __name__ == "__main__":
    main()
