"""Verifier-2: analytic S18 stats (own code) and per-shape agreement with the recorded run.

    python verify2_analytic_stats.py MYDIR_RES RECDIR_RES      (dirs of <shape>_s*.json = {F,P,L:{vol,...}, truth_ml, key})
"""
import glob
import json
import sys

import numpy as np

mine = {json.load(open(f))["key"]: json.load(open(f)) for f in glob.glob(sys.argv[1] + "/*.json")}
rec = {json.load(open(f))["key"]: json.load(open(f)) for f in glob.glob(sys.argv[2] + "/*.json")}
ks = sorted(k for k in mine if all(c in mine[k] and mine[k][c].get("vol") for c in "FPL"))
print("shapes", len(mine), "usable", len(ks), "missing/err:", [k for k in mine if k not in ks])
E = {c: 100 * (np.array([mine[k][c]["vol"] for k in ks]) / np.array([mine[k]["truth_ml"] for k in ks]) - 1) for c in "FPL"}
rng = np.random.default_rng(12345)
ix = rng.integers(0, len(ks), (10000, len(ks)))
for c in "FPL":
    a = np.abs(E[c])
    s = f"{c}: median APE {np.median(a):.2f}, median signed {np.median(E[c]):+.2f}, mean APE {a.mean():.2f}, p90 {np.percentile(a, 90):.2f}, <5 % {100 * (a < 5).mean():.0f}"
    for b in "PL":
        if b != c:
            d = np.median(a[ix], 1) - np.median(np.abs(E[b])[ix], 1)
            s += f"; vs {b} {np.median(a) - np.median(np.abs(E[b])):+.2f} [{np.percentile(d, 2.5):+.2f}, {np.percentile(d, 97.5):+.2f}]"
    print(s)
for c in "FPL":
    same = sum(mine[k][c]["vol"] == rec[k][c]["vol"] for k in ks if k in rec and c in rec[k])
    diff = [100 * abs(mine[k][c]["vol"] / rec[k][c]["vol"] - 1) for k in ks if k in rec and c in rec[k] and mine[k][c]["vol"] != rec[k][c]["vol"]]
    print(f"  agreement {c}: identical {same} of {len(ks)}, differing {len(diff)}, max rel diff {max(diff) if diff else 0:.3g} %")
sl = [str((mine[k]["F"].get("support_local") or {}).get("status", "")) for k in ks]
print("  F support-local fallback:", sum(s.startswith("fallback") for s in sl), "of", len(sl))
