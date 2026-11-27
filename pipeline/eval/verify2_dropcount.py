"""Verifier-2: median APE of F with scans that lost every item counted as 100 % error (all 99 benchmark scans), vs the paired-complete number.

    python verify2_dropcount.py ALL.csv
"""
import csv
import sys

import numpy as np

R = {}
for r in csv.DictReader(open(sys.argv[1])):
    if r["cfg"] == "F" and r["truth"] not in ("", "None") and r["status"] in ("ok", "noitem"):
        R.setdefault(r["set"], []).append(r)
for s, rows in sorted(R.items()):
    ok = [abs(100 * (float(r["est"]) / float(r["truth"]) - 1)) for r in rows if r["status"] == "ok"]
    bad = sum(r["status"] == "noitem" for r in rows)
    if bad:
        print(f"{s}: {len(ok)} ok + {bad} no-item: median APE {np.median(ok):.2f} (dropped) -> {np.median(ok + [100.0] * bad):.2f} (counted as 100 %)")
