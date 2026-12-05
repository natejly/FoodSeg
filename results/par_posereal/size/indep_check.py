"""Independent recomputation of point estimates of tables.json from the committed item tables (and, for the C0 tables, from MAIN's items csv), stage SZ-3.

Does NOT import the aggregator or any module of the pipeline: standard library only.  The definitions are those of docs/POSE_REALISTIC.md section 4 and A6 item 7 / A7 item 3, written down here again, not read from the
aggregator's code:
  strict APE      = 100 |V - V_gt| / V_gt          signed error = 100 (V - V_gt) / V_gt
  items           = rows with scored == 1, n_gt == 1, a finite true volume and the three volumes (stock, carve, plane) finite
  size bins       = [lo, hi) of the TRUE volume, edges 10, 20, 80 mL: below 10 mL / 10 to 20 mL / 20 to 80 mL / 80 mL and above
  per-item diff   = APE(plane closing) - APE(forced carve);  D = median of the per-item differences
  diff of medians = median APE(plane closing) - median APE(forced carve)
  views           = v1 / v2: rows whose `recipe` is v1 / v2;  all: every row
Mode 1 (always): the cells of the item table items_<set>.csv (conditions RF, G, C0 of our own runs): number of items, the median signed error of forced carve (S), D, the difference of the two medians.
Mode 2 (with --main-rows): MAIN's C0 rows (celltags A_T0_ip, A_T2_ip = S285, D_T0_ip, D_T2_ip = D21, C_T2_ip = V95; only the columns celltag, set, capture, sensor, scene, item_id, scored, n_gt, true_vol_ml,
  dual_v_stock, dual_v_carve, dual_v_plane, dual_path_plane are read; the recipe stratum of a scene is the one of our item table / of the pre-flight table): (c) the C0 cell: items, S, D, difference of medians, share of items
  the gate sends to carve; (b) the paired differences RF - C0 and G - C0 of forced carve on the items both files hold (same scene and item id, true volumes equal to 1e-6 mL): number of items, the median of the
  per-item differences and the difference of the medians, of the signed error and of the APE.  Only aggregates are printed.
Every number is compared with tables.json (|difference| <= 1e-9, number of items equal): PASS / FAIL.  Exit 0 if every cell present in either source agrees, 1 otherwise.
usage: indep_check.py --items items_S285.csv [--items ...] --tables tables.json --out check.txt --set S285 --conds RF,G --views v1,v2,all --caps T0,T2 --bins "below 10 mL|10 to 20 mL" [--main-rows CSV --pre PREDIR]"""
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
TAGS = {"A_T0_ip": ("S285", "T0"), "A_T2_ip": ("S285", "T2"), "D_T0_ip": ("D21", "T0"), "D_T2_ip": ("D21", "T2"), "C_T2_ip": ("V95", "T2")}
MAIN_COLS = ("celltag", "set", "capture", "sensor", "scene", "item_id", "scored", "n_gt", "true_vol_ml", "dual_v_stock", "dual_v_carve", "dual_v_plane", "dual_path_plane")
TRUE = ("1", "1.0", "True", "true")


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return float("nan")


def finite(*xs):
    return all(math.isfinite(x) for x in xs)


def label_of(gt):
    return LABELS[bisect.bisect_right(EDGES, gt)]


def mk(gt, stock, carve, plane, path_plane, scene, iid, recipe):
    return {"gt": gt, "stock": stock, "carve": carve, "plane": plane, "path_plane": path_plane, "scene": scene, "id": iid, "recipe": recipe}


def stats_cell(items):
    """(n, S, D, diff of medians) of a list of item dicts (already restricted to a bin), or None."""
    if not items:
        return None
    sg = [100.0 * (r["carve"] - r["gt"]) / r["gt"] for r in items]
    ac = [abs(x) for x in sg]
    ap = [100.0 * abs(r["plane"] - r["gt"]) / r["gt"] for r in items]
    dd = [p - c for p, c in zip(ap, ac)]
    return (len(items), statistics.median(sg), statistics.median(dd), statistics.median(ap) - statistics.median(ac))


def cmp_line(tag, mine, theirs, names, extra=""):
    """PASS / FAIL line for two tuples (first element = number of items, equal; the others within TOL)."""
    if mine is None and theirs is None:
        return None, f"{tag}: no items in the table and no cell in tables.json: skipped"
    if mine is None or theirs is None:
        return False, f"{tag}: FAIL one source has no cell (recomputed {mine}, tables.json {theirs})"
    ok = mine[0] == theirs[0] and all(abs(x - y) <= TOL for x, y in zip(mine[1:], theirs[1:]))
    mx = max(abs(x - y) for x, y in zip(mine[1:], theirs[1:]))
    body = "  ".join(f"{n} {x:.12f} (json {y:.12f})" for n, x, y in zip(names, mine[1:], theirs[1:]))
    return ok, f"{tag}: {'PASS' if ok else 'FAIL'}  n {mine[0]} (json {theirs[0]}{extra})  {body}  max |diff| {mx:.3e}"


def get(d, *path):
    for p in path:
        if not isinstance(d, dict) or p not in d:
            return None
        d = d[p]
    return d


def read_items(paths, set_):
    rows = []
    for p in paths:
        with open(p, newline="") as f:
            rows += [r for r in csv.DictReader(f) if r["set"] == set_]
    return rows


def our_items(rows, cond, cap, view):
    out = []
    for r in rows:
        if r["condition"] != cond or r["capture"] != cap or not (view == "all" or r["recipe"] == view):
            continue
        if not ((r["scored"] in TRUE) and num(r["n_gt"]) == 1.0):
            continue
        gt, vc, vp, vs = num(r["true_vol_ml"]), num(r["v_carve_ml"]), num(r["v_plane_ml"]), num(r["v_stock_ml"])
        if not finite(gt, vc, vp, vs) or gt <= 0:
            continue
        out.append(mk(gt, vs, vc, vp, r["gate_path"] == "plane", r["scene"], int(float(r["item_id"])), r["recipe"]))
    return out


def read_main(path, strata):
    """{(set, cap): {(scene, id): item}} of MAIN's rows (only the columns of MAIN_COLS are looked at)."""
    out = {v: {} for v in TAGS.values()}
    with open(path, newline="") as f:
        rd = csv.DictReader(f)
        for r in rd:
            tag = r["celltag"]
            if tag not in TAGS:
                continue
            s, cap = TAGS[tag]
            if r["capture"] != cap or r["sensor"] != "ip" or tag != f"{r['set']}_{r['capture']}_{r['sensor']}":
                continue
            if not ((r["scored"] in TRUE) and num(r["n_gt"]) == 1.0):
                continue
            gt, vs, vc, vp = num(r["true_vol_ml"]), num(r["dual_v_stock"]), num(r["dual_v_carve"]), num(r["dual_v_plane"])
            if not finite(gt, vs, vc, vp) or gt <= 0:
                continue
            k = (r["scene"], int(float(r["item_id"])))
            if k in out[(s, cap)]:
                continue
            out[(s, cap)][k] = mk(gt, vs, vc, vp, r["dual_path_plane"] in TRUE, r["scene"], k[1], strata.get((s, r["scene"])))
    return out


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
    ap.add_argument("--main-rows", default=None)
    ap.add_argument("--pre", default=None)
    a = ap.parse_args()

    rows = read_items(a.items, a.set)
    tj = json.load(open(a.tables))
    lines = [f"independent check; items {[p.split('/')[-1] for p in a.items]}; tables {a.tables.split('/')[-1]}; set {a.set}; rows of the set in the item table {len(rows)}; tolerance {TOL:g}"]
    n_mis = sum(1 for r in rows if (((r["scored"] in TRUE) and num(r["n_gt"]) == 1.0 and finite(num(r["true_vol_ml"]))) != (r["eligible"] in TRUE)))
    lines.append(f"rows where the eligible column differs from scored==1 and n_gt==1 and finite truth: {n_mis}")
    bad = n_cells = 0
    bins = a.bins.split("|")

    # ---- mode 1: our own cells
    for cond in a.conds.split(","):
        for view in a.views.split(","):
            for cap in a.caps.split(","):
                sel = our_items(rows, cond, cap, view)
                if view == "all" and not {"v1", "v2"} <= {r["recipe"] for r in sel}:        # the aggregator prints the "all" view only for a cell that holds both strata
                    continue
                for lab in bins:
                    mine = stats_cell([r for r in sel if label_of(r["gt"]) == lab])
                    b = get(tj, "sets", a.set, "cells", f"{cap}__{cond}", view, "bins", lab)
                    theirs = (b["n"], b["carve"]["signed"][0], b["plane_minus_carve"]["item_median_delta"][0], b["plane_minus_carve"]["delta_ape"][0]) if b and b.get("n") else None
                    ok, line = cmp_line(f"{a.set} {cond} {view} {cap} [{lab}]", mine, theirs, ("S", "D", "diff of medians"), f", scenes {len({r['scene'] for r in sel if label_of(r['gt']) == lab})}")
                    lines.append(line)
                    if ok is not None:
                        n_cells += 1
                        bad += 0 if ok else 1

    # ---- mode 2: MAIN's C0 rows
    if a.main_rows:
        strata = {}
        if a.pre:
            with open(a.pre.rstrip("/") + "/scenes_sz.tsv", newline="") as f:
                for r in csv.DictReader(f, delimiter="\t"):
                    if r["stratum"] in ("v1", "v2"):
                        strata[(r["set"], r["scene"])] = r["stratum"]
        for r in rows:                                                                     # sets that the table does not hold (D21): the stratum of our own cells
            if r["recipe"] in ("v1", "v2"):
                strata.setdefault((r["set"], r["scene"]), r["recipe"])
        main = read_main(a.main_rows, strata)
        lines.append("MAIN's rows (aggregates only): items per cell " + ", ".join(f"{s}_{c} {len(v)}" for (s, c), v in main.items()))
        for cap in a.caps.split(","):
            c0 = list(main[(a.set, cap)].values()) if (a.set, cap) in main else []
            for view in a.views.split(","):
                c0v = [r for r in c0 if view == "all" or r["recipe"] == view]
                if view == "all" and not {"v1", "v2"} <= {r["recipe"] for r in c0v}:
                    continue
                # (c) the C0 cell
                for lab in bins:
                    it = [r for r in c0v if label_of(r["gt"]) == lab]
                    mine = stats_cell(it)
                    if mine is not None:
                        mine = mine + (sum(1 for r in it if not r["path_plane"]) / len(it),)
                    b = get(tj, "c0_main", "cells", a.set, cap, view, "bins", lab)
                    theirs = (b["n"], b["carve"]["signed"][0], b["plane_minus_carve"]["item_median_delta"][0], b["plane_minus_carve"]["delta_ape"][0], b["share_carve"]["share"][0]) if b and b.get("n") else None
                    ok, line = cmp_line(f"{a.set} C0(MAIN rows) {view} {cap} [{lab}]", mine, theirs, ("S", "D", "diff of medians", "share to carve"), f", scenes {len({r['scene'] for r in it})}")
                    lines.append(line)
                    if ok is not None:
                        n_cells += 1
                        bad += 0 if ok else 1
                # (b) the paired differences
                for cond in [c for c in a.conds.split(",") if c != "C0"]:
                    ours_list = our_items(rows, cond, cap, view)
                    if view == "all" and not {"v1", "v2"} <= {r["recipe"] for r in ours_list}:
                        continue
                    ours = {(r["scene"], r["id"]): r for r in ours_list}
                    base = {(r["scene"], r["id"]): r for r in c0v}
                    keys = [k for k in ours if k in base and abs(ours[k]["gt"] - base[k]["gt"]) <= 1e-6]
                    for lab in bins:
                        ks = [k for k in keys if label_of(ours[k]["gt"]) == lab]
                        mine = None
                        if ks:
                            sg_o = [100.0 * (ours[k]["carve"] - ours[k]["gt"]) / ours[k]["gt"] for k in ks]
                            sg_b = [100.0 * (base[k]["carve"] - base[k]["gt"]) / base[k]["gt"] for k in ks]
                            ap_o, ap_b = [abs(x) for x in sg_o], [abs(x) for x in sg_b]
                            mine = (len(ks), statistics.median([x - y for x, y in zip(sg_o, sg_b)]), statistics.median(sg_o) - statistics.median(sg_b),
                                    statistics.median([x - y for x, y in zip(ap_o, ap_b)]), statistics.median(ap_o) - statistics.median(ap_b))
                        b = get(tj, "c0_main", "paired", a.set, cap, view, cond, "bins", lab)
                        theirs = (b["n"], b["signed"]["item_median"][0], b["signed"]["delta"][0], b["ape"]["item_median"][0], b["ape"]["delta"][0]) if b and b.get("n") else None
                        ok, line = cmp_line(f"{a.set} {cond} - C0(MAIN rows) {view} {cap} [{lab}]", mine, theirs, ("signed: median of diffs", "signed: diff of medians", "APE: median of diffs", "APE: diff of medians"),
                                            f", scenes {len({k[0] for k in ks})}")
                        lines.append(line)
                        if ok is not None:
                            n_cells += 1
                            bad += 0 if ok else 1

    lines.append(f"cells compared {n_cells}; failures {bad}; eligible-column mismatches {n_mis}; RESULT {'PASS' if bad == 0 and n_mis == 0 else 'FAIL'}")
    txt = "\n".join(lines) + "\n"
    open(a.out, "w").write(txt)
    sys.stdout.write(txt[-300:])
    return 0 if (bad == 0 and n_mis == 0) else 1


if __name__ == "__main__":
    sys.exit(main())
