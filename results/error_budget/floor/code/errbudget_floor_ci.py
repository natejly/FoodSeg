"""Paired bootstrap (10000 resamples over objects) of the change in median APE between configs of the floor render runs.
python -m eval.errbudget_floor_ci FLOORDIR"""
import csv
import sys
from pathlib import Path

import numpy as np

D = Path(sys.argv[1])
rng = np.random.default_rng(0)


def load(p):
    return {(r["key"], r["sigma_mm"]): r for r in csv.DictReader(open(p))}


def ape(r, k):
    return abs(float(r[k])) if r.get(k) not in (None, "", "None") else np.nan


def paired(keys, a, b, n=10000):
    a, b = np.array(a), np.array(b)
    ix = rng.integers(0, len(a), (n, len(a)))
    d = np.median(b[ix], 1) - np.median(a[ix], 1)
    return np.median(b) - np.median(a), *np.percentile(d, [2.5, 97.5])


for name in ("render", "render_mf3d"):
    R = load(D / name / "floor_render.csv")
    keys = sorted({k for k, _ in R})
    print(f"\n== {name} (n objects {len(keys)})")
    comps = [("2.0", "auto_pct", "2.0", "carve1_pct", "default(auto, shell .7, sigma 2mm) -> raw carve margin 1 mm, same scan"),
             ("2.0", "auto_pct", "2.0", "carve2_pct", "default -> raw carve at the default margin 2 mm (shell off)"),
             ("2.0", "auto_pct", "0.0", "carve0.5_pct", "default@2mm -> raw carve margin 0.5 mm on the noise-free render (perfect-integration floor)"),
             ("2.0", "auto_pct", "1.0", "auto_pct", "default sigma 2 mm -> sigma 1 mm"),
             ("2.0", "auto_pct", "2.0", "env_pct", "default -> plane-closed envelope")]
    for s1, k1, s2, k2, lab in comps:
        ok = [k for k in keys if (k, s1) in R and (k, s2) in R and np.isfinite(ape(R[(k, s1)], k1)) and np.isfinite(ape(R[(k, s2)], k2))]
        a = [ape(R[(k, s1)], k1) for k in ok]
        b = [ape(R[(k, s2)], k2) for k in ok]
        d, lo, hi = paired(ok, a, b)
        print(f"  {lab}: n={len(ok)} median APE {np.median(a):.2f} -> {np.median(b):.2f}  change {d:+.2f} pp [95% CI {lo:+.2f}, {hi:+.2f}]")
