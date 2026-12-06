"""realsession_a11_perarm: the largest difference of every arm between the local replay of rehearsal (i) and the cluster's values (check (a) of the planner's note of 2026-12-06 15:03 CST), one row per arm, from local_vs_cluster.csv
(`tools.realsession_a11_local compare`): comparisons, exactly equal, within the pass mark (0.5 % or 0.2 mL), the largest absolute difference in mL and the largest absolute relative difference in %.

    PYTHONPATH=pipeline:. python3 -m tools.realsession_a11_perarm --in local_identity/local_vs_cluster.csv --out local_identity/local_vs_cluster_per_arm.csv

The table of the paragraph "A11 rehearsal" is made of these rows, so that each of its rows is ONE row of a committed file."""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path


def per_arm(rows: list[dict]) -> list[dict]:
    out: dict = {}
    for r in rows:
        a = out.setdefault(r["arm"], {"arm": r["arm"], "comparisons": 0, "exactly_equal": 0, "within_pass_mark": 0, "max_abs_diff_ml": 0.0, "max_abs_rel_diff_pct": 0.0})
        a["comparisons"] += 1
        a["exactly_equal"] += str(r["identical"]) == "True"
        a["within_pass_mark"] += str(r["within_tolerance"]) == "True"
        a["max_abs_diff_ml"] = max(a["max_abs_diff_ml"], abs(float(r["diff_ml"])))
        a["max_abs_rel_diff_pct"] = max(a["max_abs_rel_diff_pct"], abs(float(r["rel_diff_pct"])))
    return list(out.values())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--in", dest="inp", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    with open(a.inp, newline="") as f:
        rows = per_arm(list(csv.DictReader(f)))
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} arms, {sum(r['comparisons'] for r in rows)} comparisons -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
