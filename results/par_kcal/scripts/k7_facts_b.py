#!/usr/bin/env python3
"""Stage K7b: the derived figures that the reading of section 8 quotes (standard library only), written to results/par_kcal/k7/b_facts.json from the cell, pair and range files.

Run (worktree root):  run_py.sh scripti results/par_kcal/scripts/k7_facts_b.py
Facts: (1) the check against the planner's expectation of amendment A4 item 7 (the mass with the true name on arm C1 for the arm BASE on the 46 weighed objects, from the version-1
line to the version-2 line, against the range 12 to 15; the largest change of the kcal E0 median APE with the chain's name between the two versions, against 3 points); (2) the words of the
paired lines V2Lac minus V1L (PA), V2Lac minus the pipeline as it runs (PB) and V2Lc minus V2La (PC) on the 46 weighed objects, and of the pairs B1, B2, B3 of the development table;
(3) the largest changes of the mass median APE with the chain's name; (4) the share of objects inside the 80 % range, version 1 and version 2.
"""
import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
K7 = ROOT / "results" / "par_kcal" / "k7"
ARMS = ("BASE", "FROZEN1", "CAP", "SEG", "NAM8", "GTM_T0", "GTM_T2", "ORN_T0", "ORN_T2")
AUTO = ("BASE", "FROZEN1", "CAP", "SEG", "NAM8")                      # the five arms whose names come from the chain (the oracle arms carry the true name)
T0 = ("BASE", "SEG", "GTM_T0", "ORN_T0")


def rd(p):
    with open(p, newline="") as f:
        return list(csv.DictReader(f))


def main() -> int:
    cells = {(r["group"], r["line"], r["arm"], r["series"]): r for r in rd(K7 / "b_cells.csv")}
    pairs = rd(K7 / "b_paired.csv")
    b2p = rd(K7 / "b2_paired.csv")
    rng = rd(K7 / "b_ranges.csv")
    F = {}

    def med(group, line, arm, series):
        r = cells.get((group, line, arm, series))
        return None if r is None else float(r["median_ape"])

    # ---- (1) the expectation of A4 item 7
    exp = {}
    for line in ("all_weighed", "primary"):
        v1, v2 = med("W46", line, "BASE", "f_V1L_true_c1_mass"), med("W46", line, "BASE", "f_V2La_true_c1_mass")
        exp[line] = {"version_1": v1, "version_2": v2, "inside_12_to_15": bool(12.0 <= v2 <= 15.0)}
    F["expectation_mass_true_name_c1_BASE_W46"] = exp
    change = {}
    for tag, arms in (("automatic_arms", AUTO), ("all_nine_arms", ARMS)):
        change[tag] = {}
        for line in ("primary", "all_weighed"):
            rows = []
            for arm in arms:
                for vs in ("own", "c1"):
                    a, b = med("W46", line, arm, f"f_V1L_chain_{vs}_kcal_e0"), med("W46", line, arm, f"f_V2La_chain_{vs}_kcal_e0")
                    if a is not None and b is not None:
                        rows.append((abs(b - a), arm, vs, a, b))
            big = max(rows)
            change[tag][line] = {"largest_abs_change_of_the_median_kcal_E0_APE": big[0], "arm": big[1], "volume": big[2], "version_1": big[3], "version_2": big[4], "series_compared": len(rows),
                                 "less_than_3_points": bool(big[0] < 3.0)}
    F["expectation_kcal_E0_chain_name_change_W46"] = change
    # ---- (3) mass changes with the chain's name, version 2 minus version 1 (median APE)
    mch = {}
    for line in ("primary", "all_weighed"):
        rows = []
        for arm in ARMS:
            for vs in ("own", "c1"):
                a, b = med("W46", line, arm, f"f_V1L_chain_{vs}_mass"), med("W46", line, arm, f"f_V2La_chain_{vs}_mass")
                if a is not None and b is not None:
                    rows.append((b - a, arm, vs, a, b))
        lo, hi = min(rows), max(rows)
        mch[line] = {"largest_decrease": {"change": lo[0], "arm": lo[1], "volume": lo[2], "version_1": lo[3], "version_2": lo[4]},
                     "largest_increase": {"change": hi[0], "arm": hi[1], "volume": hi[2], "version_1": hi[3], "version_2": hi[4]}, "series_compared": len(rows),
                     "n_lower_with_version_2": sum(1 for r in rows if r[0] < 0), "n_higher_with_version_2": sum(1 for r in rows if r[0] > 0), "n_equal": sum(1 for r in rows if r[0] == 0)}
    F["mass_chain_name_change_version_2_minus_version_1_W46"] = mch
    # ---- (2) words
    words = {}
    for pre in ("PA", "PB", "PC"):
        for line in ("primary", "all_weighed"):
            sel = [p for p in pairs if p["group"] == "W46" and p["line"] == line and p["pair"].split("|")[0] == pre]
            c = Counter(p["word"] for p in sel)
            words[f"{pre}|{line}"] = {"lines": len(sel), "words": dict(c), "not_no_resolvable_difference": [f"{p['arm']}|{p['pair']}|{p['word']}" for p in sel if p["word"] != "NO RESOLVABLE DIFFERENCE"]}
    F["words_c2_W46"] = words
    wb = {}
    for pre in ("B1", "B2", "B3"):
        sel = [p for p in b2p if p["group"] == "W46" and p["masks"] == "gt" and p["pair"].split("|")[0] == pre]
        wb[pre] = {"lines": len(sel), "words": dict(Counter(p["word"] for p in sel)), "by_quantity": {q: dict(Counter(p["word"] for p in sel if p["pair"].endswith("|" + q))) for q in ("mass", "kcal_e0", "kcal_e1")}}
    F["words_b2_W46_gt"] = wb
    # ---- (4) ranges
    shares = {}
    for r in rng:
        if r["group"] == "W46" and r["quantity"] == "mass":
            shares[f"{r['line']}|{r['sensor']}|{r['version']}"] = {"n_covered": int(r["n_covered"]), "n": int(r["n"]), "share_percent": 100 * float(r["share"])}
    F["range_mass_W46"] = shares
    (K7 / "b_facts.json").write_text(json.dumps(F, indent=1) + "\n")
    print("facts written:", ", ".join(F))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
