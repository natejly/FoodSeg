"""Verifier-2: scan-by-scan equality of the estimate between two configs of one set.   python verify2_pair.py ALL.csv SET CFG_A CFG_B"""
import csv
import sys

a, b = {}, {}
for r in csv.DictReader(open(sys.argv[1])):
    if r["set"] == sys.argv[2] and r["status"] in ("ok", "excluded"):
        if r["cfg"] == sys.argv[3]:
            a[r["key"]] = float(r["est"])
        if r["cfg"] == sys.argv[4]:
            b[r["key"]] = float(r["est"])
ks = [k for k in a if k in b]
d = [100 * abs(a[k] / b[k] - 1) for k in ks if a[k] != b[k]]
print(f"{sys.argv[2]} {sys.argv[3]} vs {sys.argv[4]}: {len(ks)} scans, identical {len(ks) - len(d)}, differ {len(d)}, max rel diff {max(d) if d else 0:.3g} %")
