"""Independent recomputation of the point estimates of the premise cells from the committed item table alone (stage SZ-3).

Does NOT import the aggregator or any module of the pipeline: standard library only.  The definitions are those of
docs/POSE_REALISTIC.md section 4 and A6 item 7 / A7 item 3, written down here again, not read from the aggregator's code:
  strict APE      = 100 |V - V_gt| / V_gt          signed error = 100 (V - V_gt) / V_gt
  items           = rows of the item table with scored == 1, n_gt == 1, a finite true volume and the three volumes finite
  size bins       = [lo, hi) of the TRUE volume, edges 10, 20, 80 mL: below 10 mL / 10 to 20 mL / 20 to 80 mL / 80 mL and above
  per-item diff   = APE(plane closing) - APE(forced carve);  D = median of the per-item differences
  diff of medians = median APE(plane closing) - median APE(forced carve)
  views           = v1 / v2: rows whose `recipe` is v1 / v2;  all: every row
For each cell asked for it prints: the number of items, the median signed error of forced carve (S), D, and the difference of the two
medians, from the item table and from tables.json, and PASS / FAIL (|difference| <= 1e-9, number of items equal).
usage: indep_check.py --items items_S285.csv --tables tables.json --out check.txt --set S285 --conds RF,G --views v1,v2,all --caps T0,T2 --bins "below 10 mL|10 to 20 mL"
exit 0 if every cell present in either source agrees, 1 otherwise."""
import argparse
import bisect
import csv
import json
import math
import statistics
import sys

EDGES = (10.0, 20.0, 80.0)
LABELS = ("below 10 mL", "10 to 20 mL", "20 to 80 mL", "80 mL and above")
TOL = 1e-9


def num(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return float("nan")
    return v


def finite(*xs):
    return all(math.isfinite(x) for x in xs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--items", required=True, action="append")
    ap.add_argument("--tables", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--set", required=True)
    ap.add_argument("--conds", default="RF")
    ap.add_argument("--views", default="v1")
    ap.add_argument("--caps", default="T0,T2")
    ap.add_argument("--bins", default="below 10 mL|10 to 20 mL")
    a = ap.parse_args()

    rows = []
    for p in a.items:
        with open(p, newline="") as f:
            rows += list(csv.DictReader(f))
    rows = [r for r in rows if r["set"] == a.set]
    tj = json.load(open(a.tables))
    lines = [f"independent check; items {a.items}; tables {a.tables}; set {a.set}; rows of the set {len(rows)}; tolerance {TOL:g}"]

    # eligibility recomputed from scored / n_gt / true volume, compared with the committed `eligible` column
    n_mis = 0
    for r in rows:
        el = (r["scored"] in ("1", "1.0", "True", "true")) and num(r["n_gt"]) == 1.0 and finite(num(r["true_vol_ml"]))
        if el != (r["eligible"] in ("1", "1.0", "True", "true")):
            n_mis += 1
    lines.append(f"rows where the eligible column differs from scored==1 and n_gt==1 and finite truth: {n_mis}")

    bad = 0
    n_cells = 0
    for cond in a.conds.split(","):
        for view in a.views.split(","):
            for cap in a.caps.split(","):
                for lab in a.bins.split("|"):
                    sel = [r for r in rows if r["condition"] == cond and r["capture"] == cap and (view == "all" or r["recipe"] == view)]
                    sc, dd, ap_p, ap_c, scenes = [], [], [], [], set()
                    for r in sel:
                        if not ((r["scored"] in ("1", "1.0", "True", "true")) and num(r["n_gt"]) == 1.0):
                            continue
                        gt, vc, vp, vs = num(r["true_vol_ml"]), num(r["v_carve_ml"]), num(r["v_plane_ml"]), num(r["v_stock_ml"])
                        if not finite(gt, vc, vp, vs) or gt <= 0:
                            continue
                        if LABELS[bisect.bisect_right(EDGES, gt)] != lab:
                            continue
                        e_c, e_p = 100.0 * (vc - gt) / gt, 100.0 * (vp - gt) / gt
                        sc.append(e_c)
                        ap_c.append(abs(e_c))
                        ap_p.append(abs(e_p))
                        dd.append(abs(e_p) - abs(e_c))
                        scenes.add(r["scene"])
                    n = len(sc)
                    mine = None
                    if n:
                        mine = (n, statistics.median(sc), statistics.median(dd), statistics.median(ap_p) - statistics.median(ap_c))
                    try:
                        b = tj["sets"][a.set]["cells"][f"{cap}__{cond}"][view]["bins"][lab]
                    except KeyError:
                        b = None
                    theirs = None
                    if b and b.get("n"):
                        theirs = (b["n"], b["carve"]["signed"][0], b["plane_minus_carve"]["item_median_delta"][0], b["plane_minus_carve"]["delta_ape"][0])
                    tag = f"{a.set} {cond} {view} {cap} [{lab}]"
                    if mine is None and theirs is None:
                        lines.append(f"{tag}: no items in the table and no cell in tables.json: skipped")
                        continue
                    n_cells += 1
                    if mine is None or theirs is None:
                        bad += 1
                        lines.append(f"{tag}: FAIL one source has no cell (item table {mine}, tables.json {theirs})")
                        continue
                    ok = mine[0] == theirs[0] and all(abs(x - y) <= TOL for x, y in zip(mine[1:], theirs[1:]))
                    bad += 0 if ok else 1
                    lines.append(f"{tag}: {'PASS' if ok else 'FAIL'}  n {mine[0]} (json {theirs[0]}, scenes {len(scenes)})  S {mine[1]:.12f} (json {theirs[1]:.12f})  D {mine[2]:.12f} (json {theirs[2]:.12f})  "
                                 f"diff of medians {mine[3]:.12f} (json {theirs[3]:.12f})  max |diff| {max(abs(x - y) for x, y in zip(mine[1:], theirs[1:])):.3e}")
    lines.append(f"cells compared {n_cells}; failures {bad}; eligible-column mismatches {n_mis}; RESULT {'PASS' if bad == 0 and n_mis == 0 else 'FAIL'}")
    txt = "\n".join(lines) + "\n"
    open(a.out, "w").write(txt)
    sys.stdout.write(txt)
    return 0 if (bad == 0 and n_mis == 0) else 1


if __name__ == "__main__":
    sys.exit(main())
