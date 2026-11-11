"""Verifier-2: per-item agreement of my synth R0 / R2 runs with the recorded final/items.csv rows, and median APE on the author's matched set.

    python verify2_synthcmp.py FINAL_ITEMS.csv SYNTH_ITEMS.csv OUTDIR      (OUTDIR/synth_<ds>/<rung>/*.json as written by eval.final_synth_run)
"""
import csv
import glob
import json
import sys

import numpy as np

rec = {}
for r in csv.DictReader(open(sys.argv[1])):
    if r["set"].startswith("synth"):
        rec.setdefault(r["set"], {})[r["key"]] = r
I = {(r["scene"], int(r["id"])): float(r["gt"]) for r in csv.DictReader(open(sys.argv[2]))}
for ds in ("v3", "v4"):
    est = {}
    for rg in ("R0", "R2"):
        e = {}
        for f in glob.glob(f"{sys.argv[3]}/synth_{ds}/{rg}/*.json"):
            j = json.load(open(f))
            for it in j["items"]:
                g = it.get("gt_id", it["id"])
                if g and g > 0 and it.get("volume_ml") is not None:
                    e[(j["scene"], int(g))] = e.get((j["scene"], int(g)), 0.0) + float(it["volume_ml"])
        est[rg] = e
    R = rec.get(f"synth {ds}")
    if not R:
        continue
    print(ds, "recorded rows", len(R))
    for rg in ("R0", "R2"):
        same = diff = miss = 0
        rel = []
        for k, r in R.items():
            sc, i = k.split(":")
            key = (sc, int(i))
            if key not in est[rg]:
                miss += 1
                continue
            mine, old = 100 * (est[rg][key] / I[key] - 1), float(r["signed_" + rg])
            if abs(mine - old) < 1e-9:
                same += 1
            else:
                diff += 1
                rel.append(abs(mine - old))
        print(f"  {rg}: of {len(R)} recorded items: identical {same}, differ {diff} (max abs pp diff {max(rel) if rel else 0:.3g}, median {np.median(rel) if rel else 0:.3g}), missing in mine {miss}")
    ks = [(k.split(":")[0], int(k.split(":")[1])) for k in R]
    ok = [k for k in ks if k in est["R0"] and k in est["R2"]]
    m0 = np.array([100 * (est["R0"][k] / I[k] - 1) for k in ok])
    m2 = np.array([100 * (est["R2"][k] / I[k] - 1) for k in ok])
    print(f"  author's matched set, mine present in both ({len(ok)}): median APE R0 {np.median(abs(m0)):.2f}, R2 {np.median(abs(m2)):.2f}; recorded R0 "
          f"{np.median([abs(float(r['signed_R0'])) for r in R.values()]):.2f}, R2 {np.median([abs(float(r['signed_R2'])) for r in R.values()]):.2f}")
