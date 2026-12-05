#!/usr/bin/env python3
"""K5: the per-object table of H2 (standard library only), generated from results/par_kcal/heldout/h2_objects.csv.

run:  run_py.sh scripti results/par_kcal/k5/k5_h2_table.py > results/par_kcal/k5/h2_per_object.md

tables.md holds the H2 rows and the counts but not the objects; this table lists them.  One decimal for masses and APE.
"""
import csv
from pathlib import Path

WT = Path(__file__).resolve().parents[3]
with open(WT / "results/par_kcal/heldout/h2_objects.csv", newline="") as f:
    rows = list(csv.DictReader(f))

print("| object | category | volume mL | true mass g | mass S g | mass dsh g | mass d g | APE S | APE dsh | APE d | dsh better than S |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
for r in sorted(rows, key=lambda r: r["id"]):
    better = "yes" if r["improves_dsh"] == "1" else "no"
    print(f"| {r['id']} | {r['category']} | {float(r['volume_ml']):.1f} | {float(r['mass_g']):.1f} | {float(r['mass_s']):.1f} | {float(r['mass_dsh']):.1f} | {float(r['mass_d']):.1f} "
          f"| {float(r['ape_s']):.1f} | {float(r['ape_dsh']):.1f} | {float(r['ape_d']):.1f} | {better} |")
