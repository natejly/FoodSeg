"""Verifier-2: pose-refine acceptance margins per set (F config): gain_food (threshold 0.10), gain_all (0.03), gain_sil (0.0), accepted vs refused APE.

    python verify2_gains.py ALL.csv
"""
import csv
import sys

import numpy as np

rows = {}
for r in csv.DictReader(open(sys.argv[1])):
    if r["cfg"] == "F" and r["status"] == "ok":
        rows.setdefault(r["set"], []).append(r)
f = lambda x: float(x) if x not in ("", None) else np.nan                                  # noqa: E731
print("| set | n | accepted | gain_food min/median/max over all | accepted: min gain_food | refused: max gain_food | APE med accepted | APE med refused |")
print("|---|---|---|---|---|---|---|---|")
for s, R in sorted(rows.items()):
    acc = [r for r in R if r["refine_mode"] == "refine"]
    ref = [r for r in R if r["refine_mode"] != "refine"]
    gf = np.array([f(r["gain_food"]) for r in R])
    ape = lambda L: np.median([abs(100 * (f(r["est"]) / f(r["truth"]) - 1)) for r in L]) if L else np.nan      # noqa: E731
    print(f"| {s} | {len(R)} | {len(acc)} | {np.nanmin(gf):.3f} / {np.nanmedian(gf):.3f} / {np.nanmax(gf):.3f} | "
          f"{min([f(r['gain_food']) for r in acc], default=np.nan):.3f} | {max([f(r['gain_food']) for r in ref], default=np.nan):.3f} | {ape(acc):.2f} | {ape(ref):.2f} |")
