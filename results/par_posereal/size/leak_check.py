"""Leak check (stage SZ-3, MAIN's rule of 2026-12-04: no breakdown by family or by food name anywhere): reads the distinct values of the columns name, family, category and gt_names of MAIN's items csv and counts their
whole-word occurrences (case-insensitive) in the given output files.  Prints counts only, never a value.  Exit 0 when every count is 0.
usage: leak_check.py MAIN_CSV FILE [FILE ...]"""
import csv
import re
import sys

main_csv, files = sys.argv[1], sys.argv[2:]
vals = set()
with open(main_csv, newline="") as f:
    for r in csv.DictReader(f):
        for c in ("name", "family", "category", "gt_names"):
            for part in re.split(r"[+;,\[\]']", r.get(c, "") or ""):
                p = part.strip().lower()
                if len(p) >= 3:
                    vals.add(p)
pats = [(v, re.compile(r"(?<![a-z0-9_])" + re.escape(v) + r"(?![a-z0-9_])")) for v in sorted(vals)]
total = 0
for fn in files:
    txt = open(fn, errors="replace").read().lower()
    n = k = 0
    for v, p in pats:
        m = len(p.findall(txt))
        if m:
            n += m
            k += 1
    total += n
    print(f"{fn.split('/')[-1]}: {n} occurrences of {k} distinct name / family / category values (of {len(vals)} distinct values read)")
print("TOTAL", total)
sys.exit(0 if total == 0 else 1)
