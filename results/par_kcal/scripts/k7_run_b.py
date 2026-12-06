#!/usr/bin/env python3
"""Stage K7b, part 2: the development lines with version 2 (amendment A4 item 7), version 2, after the look.  Everything here is a development figure.

(c2) "the pipeline as it runs" on the 51 DEV scenes (the lines of section 6.4: MAIN's reference arms, the chain's name and reported volume, the owner's arm C1 at T0 for the arms that
     read T0; mass on all 46 weighed objects and on the declared line, kcal on the declared line), priced by
       V1F  version 1 as stage K6 ran it (GATE: reproduces EVERY cell of results/par_kcal/k6/c_cells.csv, textually),
       V1L  version 1 with its table rebuilt without the scored object (identical to V1F by construction: gate),
       V2La version 2, table rebuilt without the scored object, resolution step (a) only,
       V2Lac version 2 with the steps in force by the rule of the freeze text (see b_names_rule.json; (a) only when step (c) was removed, then equal to V2La: gate),
       V2Lc extra, not in force: version 2 with steps (a) + (c).
     Paired lines (same family draws): V2Lac minus V1L, V2Lac minus the pipeline as it runs, and (extra) V2Lc minus V2La.
(b2) the development table of section 6.3 on all 46 weighed DEV objects (arm C1 at T0, masks gt and sam, both sensors, true names): V1L against V2La next to the shipped rule on the
     shipped gate's volume (R0).  GATE: the 27 development objects reproduce the cells and the paired lines M1, M2 of results/par_kcal/k6/b_cells.csv and b_paired.csv.
Ranges: the share of the objects whose true value lies inside the 80 % range at arm C1 (T0, masks gt, each sensor; convolved half-width, tables without the scored object).
Run (worktree root, through the wrapper):  run_py.sh script results/par_kcal/scripts/k7_run_b.py        (after k7_names_b.py)
Writes results/par_kcal/k7/{b_items.csv, b_cells.csv, b_paired.csv, b_rowuse.csv, b2_items.csv, b2_cells.csv, b2_paired.csv, b_ranges.csv, tables_b.md} and the parts of gates_b.json.
"""
import json
import math
import sys
import time
from collections import Counter, defaultdict

import numpy as np

import k7_common_b as C
import k7_tables_b as TB
from k7_common_b import H, K, P, V

VARS = ("V1F", "V1L", "V2La", "V2Lac", "V2Lc")
COMBOS = (("chain", "own"), ("chain", "c1"), ("true", "c1"))
QS = ("mass", "kcal_e0", "kcal_e1")
RES_FIELD = {"mass": "mass_g", "kcal_e0": "kcal_e0", "kcal_e1": "kcal_e1"}
TRUTH = {"mass": "mass_true", "kcal_e0": "kcal_true", "kcal_e1": "kcal_true"}
K6_MODES = ("dsh", "s")
K6_FN = [f"f_{nm}_{vs}_{mo}_{q}" for nm in ("chain", "true") for vs in ("own", "c1") for mo in K6_MODES for q in QS]
K6_SERIES = ([("chain|volume", "chain_vol", "true_vol"), ("chain|mass", "chain_mass", "mass_true"), ("chain|kcal", "chain_kcal", "kcal_true"), ("c1|volume", "c1_vol", "true_vol")]
             + [(k, k, "mass_true" if k.endswith("_mass") else "kcal_true") for k in K6_FN])
CELL_META = ["group", "line", "arm", "series", "pred_col", "truth_col"]
ITEM_COLS = (["scene", "object", "category", "family", "group", "mass_suspect", "mass_ok", "arm", "cap", "found", "exact", "price", "true_name", "chain_name", "true_vol", "chain_vol",
              "c1_vol", "chain_mass", "chain_kcal", "mass_true", "kcal_true"]
             + [fkey for fkey in (f"f_{v}_{nm}_{vs}_{q}" for v in VARS for nm, vs in COMBOS for q in QS)]
             + [f"row_{v}_{nm}" for v in VARS for nm in ("chain", "true")] + [f"step_{v}_{nm}" for v in VARS[2:] for nm in ("chain", "true")])
SERIES_B = ([("pipeline|volume", "chain_vol", "true_vol"), ("c1|volume", "c1_vol", "true_vol"), ("pipeline|mass", "chain_mass", "mass_true"), ("pipeline|kcal", "chain_kcal", "kcal_true")]
            + [(f"f_{v}_{nm}_{vs}_{q}", f"f_{v}_{nm}_{vs}_{q}", TRUTH[q]) for v in VARS for nm, vs in COMBOS for q in QS])


def fk(var, nm, vs, q):
    return f"f_{var}_{nm}_{vs}_{q}"


def in_subset(it, s):
    return s == "all" or (s == "exact" and it["exact"] == 1) or (s == "not_exact" and it["exact"] == 0) or (s == "price_wrong" and it["price"] == 0)


def text(c, col):
    v = c.get(col)
    return v if isinstance(v, str) else H.fnum(v)


EXACT_COLS = ("pred_col", "truth_col", "n", "n_fam", "n_fam_draw", "assessed", "word", "rule_word", "n_same_value")
TOL = 1e-9                                                  # the tolerance of every earlier gate of this track (the 12-digit rounding of the item files of the scoring)


def strict_compare(mine, theirs, key_cols, cols, label):
    """`mine` (dicts) against `theirs` (csv rows of a result file written with 12 significant digits) on `cols`.  Counts, columns and words (EXACT_COLS) must be textually identical;
    every other value must agree to a scaled difference of TOL.  The number of values that are not textually identical is reported (they can differ in the 12th digit when an upstream
    truth value was itself read from a 12-digit file); every key of `theirs` must be found and no key of `mine` may be missing in `theirs`."""
    idx = {tuple(r[k] for k in key_cols): r for r in theirs}
    exact_bad, num_bad, text_diff, missing, worst = [], [], [], [], 0.0
    by_group = Counter()
    for m in mine:
        r = idx.get(tuple(str(m[k]) for k in key_cols))
        if r is None:
            missing.append("|".join(str(m[k]) for k in key_cols))
            continue
        for c in cols:
            a, b = text(m, c), r[c]
            if a == b:
                continue
            key = "|".join(str(m[k]) for k in key_cols)
            text_diff.append((key, c, a, b))
            by_group[str(m.get("group", ""))] += 1
            if c in EXACT_COLS:
                exact_bad.append((key, c, a, b))
                continue
            try:
                d = abs(float(a) - float(b)) / max(1.0, abs(float(b)))
            except ValueError:
                d = 1.0
            worst = max(worst, d)
            if d > TOL:
                num_bad.append((key, c, a, b))
    unmatched = len(theirs) - len({tuple(str(m[k]) for k in key_cols) for m in mine} & set(idx))
    return {"what": label, "cells_recomputed": len(mine), "rows_in_the_file": len(theirs), "rows_of_the_file_not_recomputed": unmatched, "recomputed_not_in_the_file": len(missing),
            "values_not_textually_identical": len(text_diff), "of_them_in_counts_columns_or_words": len(exact_bad), "of_them_above_the_tolerance": len(num_bad),
            "not_identical_by_group": dict(by_group), "largest_scaled_difference": worst, "tolerance": TOL, "first_differences": [list(x) for x in text_diff[:4]],
            "pass": bool(not exact_bad and not num_bad and not missing and unmatched == 0 and len(mine) > 0)}


def build_c_items(ctx):
    byid, grp = ctx["byid6"], ctx["group_of"]
    c1 = {}
    for p in C.ARM_CSVS:
        for r in K.read_csv(p):
            if r["masks"] == "sam" and r["sensor"] == "ip" and r["rung"] == "B" and r["capture"] == "T0":
                if r["scene"] in c1:
                    raise ValueError(f"two C1 rows for scene {r['scene']}")
                c1[r["scene"]] = K.num(r["C1"])
    force = C.rule_steps()
    cache = {}

    def price(var, oid, name, vol):
        k = (var, oid, name, vol)
        if k not in cache:
            if var == "V1F":
                cache[k] = P.price_modes(name, vol, ctx["t_v1f"][oid])
            elif var == "V1L":
                cache[k] = P.price_modes(name, vol, ctx["t_v1l"][oid])
            elif var == "V2La":
                cache[k] = V.price_modes_v2(name, vol, ctx["t_v2"][oid], steps=("a",))
            elif var == "V2Lac":
                cache[k] = V.price_modes_v2(name, vol, ctx["t_v2"][oid], steps=force)
            else:
                cache[k] = V.price_modes_v2(name, vol, ctx["t_v2"][oid], steps=("a", "c"))
        return cache[k]

    items = []
    for r in ctx["srows"]:
        oid = r["object"]
        if oid not in grp:
            continue
        o = byid[oid]
        arm = r["arm"]
        kc = o["kcal"] if math.isfinite(o["kcal"]) else None
        it = {"scene": r["scene"], "object": oid, "category": r["category"], "family": o["family"], "group": grp[oid], "mass_suspect": int(o["mass_suspect"]), "mass_ok": int(o["mass_ok"]),
              "arm": arm, "cap": r["cap"], "found": int(r["found"]), "exact": int(r["exact"]), "price": int(r["price"]), "true_name": r["true_name"], "chain_name": r["pred_name"],
              "true_vol": K.num(r["true_volume_ml"]), "chain_vol": K.num(r["pred_volume_ml"]), "chain_mass": K.num(r["pred_mass_g"]), "chain_kcal": K.num(r["pred_kcal"]),
              "mass_true": o["mass_g"], "kcal_true": kc, "c1_vol": c1[r["scene"]] if arm in C.T0_ARMS else None}
        for var in VARS:
            for nm, name in (("chain", r["pred_name"]), ("true", r["true_name"])):
                for vs in ("own", "c1"):
                    vol = it["chain_vol"] if vs == "own" else it["c1_vol"]
                    if vol is None or not vol > 0:
                        continue
                    if (nm, vs) not in COMBOS and var != "V1F":
                        continue
                    res = price(var, oid, name, vol)
                    d = res["dsh"]
                    for q in QS:
                        it[fk(var, nm, vs, q)] = d[RES_FIELD[q]]
                    if var == "V1F":
                        for mo in K6_MODES:
                            for q in QS:
                                it[f"f_{nm}_{vs}_{mo}_{q}"] = res[mo][RES_FIELD[q]]
            for nm, name in (("chain", r["pred_name"]), ("true", r["true_name"])):
                d = price(var, oid, name, 1.0)["dsh"]                                    # the row that a name finds does not depend on the volume
                it[f"row_{var}_{nm}"] = d["row_category"] or ""
                if var in VARS[2:]:
                    it[f"step_{var}_{nm}"] = d.get("resolve_step") or ""
        items.append(it)
    return items


def gate_v1f(items) -> dict:
    """Every cell of results/par_kcal/k6/c_cells.csv recomputed from the V1F prices (same cells, same bootstrap) and compared as text."""
    theirs = K.read_csv(C.RES / "k6" / "c_cells.csv")
    mine = []
    for gname, members in C.GROUPS:
        for line in C.LINES:
            for arm in C.ARMS:
                base = [it for it in items if it["arm"] == arm and it["group"] in members and (line == "all_weighed" or not it["mass_suspect"])]
                for sub in ("all", "exact", "not_exact", "price_wrong"):
                    ci = [it for it in base if in_subset(it, sub)]
                    if ci:
                        mine += K.cells_for_items(ci, K6_SERIES, {"group": gname, "line": line, "arm": arm, "subset": sub})
    g = strict_compare(mine, theirs, ("group", "line", "arm", "subset", "series"), ["pred_col", "truth_col"] + K.CELL_COLS, "every cell of k6/c_cells.csv recomputed from the V1F prices")
    return g


def gate_identities(items, steps_force) -> dict:
    keys = [fk(v, nm, vs, q) for nm, vs in COMBOS for q in QS for v in ("V1L",)]
    d1 = max(abs(it[fk("V1F", nm, vs, q)] - it[fk("V1L", nm, vs, q)]) for it in items for nm, vs in COMBOS for q in QS if it.get(fk("V1F", nm, vs, q)) is not None)
    n1 = sum(1 for it in items for nm, vs in COMBOS for q in QS if it.get(fk("V1F", nm, vs, q)) is not None)
    out = {"V1F_equals_V1L": {"values_compared": n1, "max_abs_difference": d1, "pass": bool(d1 == 0.0 and n1 > 0)}, "steps_in_force": list(steps_force)}
    if "c" not in steps_force:
        d2 = max(abs(it[fk("V2Lac", nm, vs, q)] - it[fk("V2La", nm, vs, q)]) for it in items for nm, vs in COMBOS for q in QS if it.get(fk("V2La", nm, vs, q)) is not None)
        out["V2Lac_equals_V2La_because_step_c_was_removed"] = {"max_abs_difference": d2, "pass": bool(d2 == 0.0)}
    out["pass"] = bool(all(v["pass"] for v in out.values() if isinstance(v, dict)))
    del keys
    return out


def pairs_c(arm, force) -> list:
    out = []
    combos = [("chain", "own")] + ([("chain", "c1"), ("true", "c1")] if arm in C.T0_ARMS else [])
    c_off = "c" not in force
    for nm, vs in combos:
        for q in QS:
            t = TRUTH[q]
            a = fk("V2Lac", nm, vs, q)
            out.append((f"PA|{nm}|{vs}|{q}", "version 2 (V2Lac) minus version 1 (V1L)", q, a, fk("V1L", nm, vs, q), t))
            if nm == "chain":
                out.append((f"PB|{nm}|{vs}|{q}", "version 2 (V2Lac) minus the pipeline as it runs", q, a, "chain_mass" if q == "mass" else "chain_kcal", t))
            if c_off:
                out.append((f"PC|{nm}|{vs}|{q}", "extra: V2Lc (steps (a) + (c), not in force) minus V2La", q, fk("V2Lc", nm, vs, q), fk("V2La", nm, vs, q), t))
            else:
                out.append((f"PC|{nm}|{vs}|{q}", "V2Lac minus V2La (step (c) in force)", q, a, fk("V2La", nm, vs, q), t))
    return out


def run_c2(ctx, gates):
    t0 = time.time()
    force = C.rule_steps()
    items = build_c_items(ctx)
    gates["c2_items"] = {"rows": len(items), "weighed_objects": len({it["object"] for it in items}), "by_group": dict(Counter(it["group"] for it in items)),
                         "rows_per_arm": dict(Counter(it["arm"] for it in items)), "c1_joined_rows_t0_arms": sum(it["c1_vol"] is not None for it in items if it["arm"] in C.T0_ARMS)}
    gates["c2_items"]["pass"] = bool(gates["c2_items"]["weighed_objects"] == 46 and all(n == 46 for n in gates["c2_items"]["rows_per_arm"].values())
                                     and gates["c2_items"]["c1_joined_rows_t0_arms"] == 4 * 46)
    gates["v1f_vs_k6_c_cells"] = gate_v1f(items)
    gates["identities"] = gate_identities(items, force)
    cells, paired = [], []
    for gname, members in C.GROUPS:
        for line in C.LINES:
            for arm in C.ARMS:
                ci = [it for it in items if it["arm"] == arm and it["group"] in members and (line == "all_weighed" or not it["mass_suspect"])]
                if not ci:
                    continue
                meta = {"group": gname, "line": line, "arm": arm}
                cells += K.cells_for_items(ci, SERIES_B, meta)
                paired += K.pairs_for_items(ci, pairs_c(arm, force), meta)
    K.write_csv_full(C.OUT / "b_items.csv", items, ITEM_COLS)
    H.write_csv(C.OUT / "b_cells.csv", cells, CELL_META + K.CELL_COLS)
    H.write_csv(C.OUT / "b_paired.csv", paired, ["group", "line", "arm", "pair", "comparison", "quantity", "A_col", "B_col", "truth_col"] + K.PAIR_COLS)
    # rows used (chain's name and true name) per arm, group and variant
    ru = []
    for var in ("V1L", "V2La", "V2Lac", "V2Lc"):
        for arm in C.ARMS:
            for gname in ("W46", "DEV27", "G2"):
                members = dict(C.GROUPS)[gname]
                sub = [it for it in items if it["arm"] == arm and it["group"] in members]
                for nm in ("chain", "true"):
                    used = [it for it in sub if it.get(f"row_{var}_{nm}")]
                    right = [it for it in used if P.norm_name(it[f"row_{var}_{nm}"]) == P.norm_name(it["category"])]
                    ru.append({"variant": var, "arm": arm, "group": gname, "name": nm, "items": len(sub), "with_a_row": len(used), "row_of_the_true_food": len(right), "row_of_another_food": len(used) - len(right)})
    H.write_csv(C.OUT / "b_rowuse.csv", ru, ["variant", "arm", "group", "name", "items", "with_a_row", "row_of_the_true_food", "row_of_another_food"])
    gates["c2_cells"] = {"cells": len(cells), "paired": len(paired), "seconds": round(time.time() - t0, 1)}
    return items, cells, paired, ru


# ============================================================ (b2) and the ranges ====================================================================
B2_ITEM_COLS = (["scene", "object", "category", "family", "group", "mass_suspect", "masks", "sensor", "item_id", "true_vol", "mass_true", "kcal_true", "vol_C1", "vol_R0"]
                + [f"{q}_C1_dsh" for q in QS] + [f"{q}_C1_dsh_V2La" for q in QS] + [f"{q}_R0_s" for q in QS] + ["ds_C1_V1L", "ds_C1_V2La", "row_C1_V1L", "row_C1_V2La"])
B2_SERIES = ([("vol_C1", "vol_C1", "true_vol"), ("vol_R0", "vol_R0", "true_vol")] + [(f"{q}_C1_dsh", f"{q}_C1_dsh", TRUTH[q]) for q in QS]
             + [(f"{q}_C1_dsh_V2La", f"{q}_C1_dsh_V2La", TRUTH[q]) for q in QS] + [(f"{q}_R0_s", f"{q}_R0_s", TRUTH[q]) for q in QS])
B2_PAIRS = ([(f"B1|{q}", "version 2 (V2La) minus version 1 (V1L), function dsh on C1", q, f"{q}_C1_dsh_V2La", f"{q}_C1_dsh", TRUTH[q]) for q in QS]
            + [(f"B2|{q}", "version 1 (V1L) dsh on C1 minus the shipped rule on the shipped gate's volume (mode s on R0)", q, f"{q}_C1_dsh", f"{q}_R0_s", TRUTH[q]) for q in ("mass", "kcal_e0")]
            + [(f"B3|{q}", "version 2 (V2La) dsh on C1 minus the shipped rule on the shipped gate's volume (mode s on R0)", q, f"{q}_C1_dsh_V2La", f"{q}_R0_s", TRUTH[q]) for q in ("mass", "kcal_e0")])
B2_META = ["group", "line", "masks", "sensor"]
RANGE_COLS = ["group", "line", "version", "sensor", "quantity", "n", "n_fam", "assessed", "n_covered", "share", "ci_lo", "ci_hi", "n_row_source", "n_shipped_source", "h_row", "h_shipped_rule"]


def build_b2_items(ctx):
    rows = []
    for p in C.ARM_CSVS:
        rr = H.read_arm_file(p)
        for r in rr:
            r["_file"] = p.name
        rows += rr
    scene_of, cat_of = {}, {}
    for r in rows:
        scene_of.setdefault(r["object"], r["scene"])
        cat_of.setdefault(r["object"], r["category"])
    counts = Counter()
    sel = H.select_arm_rows(rows, "dev", ctx["group_of"], set(), scene_of, cat_of, counts)
    by_obj = defaultdict(list)
    for g, r in sel:
        by_obj[r["object"]].append((g, r))
    items = []
    byid6 = ctx["byid6"]
    for oid in ctx["ids46"]:
        rs = by_obj.get(oid, [])
        i1 = H.h3_items(rs, byid6, "dsh", ctx["t_v1l"][oid], Counter())
        i2 = H.h3_items(rs, byid6, "dsh", ctx["t_v2"][oid], Counter())
        is_ = H.h3_items(rs, byid6, "s", ctx["t_v1l"][oid], Counter())
        for a, b, c in zip(i1, i2, is_):
            if (a["scene"], a["masks"], a["sensor"], str(a["item_id"])) != (b["scene"], b["masks"], b["sensor"], str(b["item_id"])):
                raise ValueError("item order differs between the two tables")
            w = {"scene": a["scene"], "object": oid, "category": a["category"], "family": a["family"], "group": ctx["group_of"][oid], "mass_suspect": int(a["mass_suspect"]), "masks": a["masks"],
                 "sensor": a["sensor"], "item_id": a["item_id"], "true_vol": a["true_vol_ml"], "mass_true": a["mass_true"], "kcal_true": a["kcal_true"],
                 "vol_C1": a["arms"]["C1"]["vol"] if a["arms"]["C1"] else None, "vol_R0": a["arms"]["R0"]["vol"] if a["arms"]["R0"] else None}
            for q in QS:
                w[f"{q}_C1_dsh"] = a["arms"]["C1"][q] if a["arms"]["C1"] else None
                w[f"{q}_C1_dsh_V2La"] = b["arms"]["C1"][q] if b["arms"]["C1"] else None
                w[f"{q}_R0_s"] = c["arms"]["R0"][q] if c["arms"]["R0"] else None
            w["ds_C1_V1L"] = a["arms"]["C1"]["density_source"] if a["arms"]["C1"] else ""
            w["ds_C1_V2La"] = b["arms"]["C1"]["density_source"] if b["arms"]["C1"] else ""
            w["row_C1_V1L"] = P.price_modes(byid6[oid]["name"], 1.0, ctx["t_v1l"][oid])["dsh"]["row_category"] or ""
            w["row_C1_V2La"] = P.price_modes(byid6[oid]["name"], 1.0, ctx["t_v2"][oid])["dsh"]["row_category"] or ""
            items.append(w)
    items.sort(key=lambda w: (w["masks"], w["sensor"], w["scene"], str(w["item_id"])))
    return items, counts


def run_b2(ctx, gates):
    items, counts = build_b2_items(ctx)
    gates["b2_items"] = {"rows": len(items), "objects": len({w["object"] for w in items}), "by_masks_sensor": dict(Counter(f"{w['masks']}|{w['sensor']}" for w in items)),
                         "by_group": dict(Counter(w["group"] for w in items)), "empty_c1": sum(w["vol_C1"] is None for w in items), "empty_r0": sum(w["vol_R0"] is None for w in items),
                         "row_counts": dict(counts)}
    gates["b2_items"]["pass"] = bool(gates["b2_items"]["objects"] == 46 and gates["b2_items"]["empty_c1"] == 0)
    cells, paired = [], []
    for gname, members in C.GROUPS:
        for masks in ("gt", "sam"):
            for sensor in ("ip", "v3b"):
                for line in C.LINES:
                    ci = [w for w in items if w["group"] in members and w["masks"] == masks and w["sensor"] == sensor and (line == "all_weighed" or not w["mass_suspect"])]
                    if not ci:
                        continue
                    meta = {"group": gname, "line": line, "masks": masks, "sensor": sensor}
                    cells += K.cells_for_items(ci, B2_SERIES, meta)
                    paired += K.pairs_for_items(ci, B2_PAIRS, meta)
    K.write_csv_full(C.OUT / "b2_items.csv", items, B2_ITEM_COLS)
    H.write_csv(C.OUT / "b2_cells.csv", cells, ["group", "line", "masks", "sensor", "series", "pred_col", "truth_col"] + K.CELL_COLS)
    H.write_csv(C.OUT / "b2_paired.csv", paired, ["group", "line", "masks", "sensor", "pair", "comparison", "quantity", "A_col", "B_col", "truth_col"] + K.PAIR_COLS)
    # gate against stage K6 part (b): the 27 development objects
    k6c = K.read_csv(C.RES / "k6" / "b_cells.csv")
    mine = [c for c in cells if c["group"] == "DEV27"]
    keep = {s for s, _, _ in B2_SERIES if not s.endswith("V2La")}
    theirs = [r for r in k6c if r["line"] in C.LINES and r["series"] in keep]
    mine_k = [dict(c, key=f"{c['line']}|{c['masks']}|{c['sensor']}|{c['series']}") for c in mine if c["series"] in keep]
    theirs_k = [dict(r, key=f"{r['line']}|{r['masks']}|{r['sensor']}|{r['series']}") for r in theirs]
    gates["b2_vs_k6_b_cells"] = strict_compare(mine_k, theirs_k, ("key",), ["pred_col", "truth_col"] + K.CELL_COLS, "the 27 development objects: the cells of k6/b_cells.csv for the series volume C1, volume R0, mode dsh on C1 and mode s on R0")
    k6p = K.read_csv(C.RES / "k6" / "b_paired.csv")
    want = {"M1": "B2|mass", "M2": "B2|kcal_e0"}
    mine_p = [dict(p, key=f"{p['line']}|{p['masks']}|{p['sensor']}|{p['pair']}") for p in paired if p["group"] == "DEV27" and p["pair"] in want.values()]
    inv = {v: k for k, v in want.items()}
    for p in mine_p:
        p["key"] = f"{p['line']}|{p['masks']}|{p['sensor']}|{inv[p['pair']]}"
    theirs_p = [dict(r, key=f"{r['line']}|{r['masks']}|{r['sensor']}|{r['pair']}") for r in k6p if r["pair"] in ("M1", "M2") and r["line"] in C.LINES]
    gates["b2_vs_k6_b_paired"] = strict_compare(mine_p, theirs_p, ("key",), K.PAIR_COLS, "the 27 development objects: the paired lines M1 and M2 of k6/b_paired.csv")
    return items, cells, paired


def run_ranges(ctx, b2_items, gates):
    hw1, hw2, r1, r2, vol = ctx["hw1"], ctx["hw2"], ctx["resid1"], ctx["resid2"], ctx["volerr"]
    # the loaders reproduce the stored half-widths
    chk = {}
    for tag, hw, rr in (("v1", hw1, r1), ("v2", hw2, r2)):
        worst = 0.0
        for key, e in hw["half_widths"].items():
            h = P.halfwidth(np.abs(rr[e["residual_column"]]), 0.8)
            worst = max(worst, abs(h - e["h"]))
        chk[tag] = worst
    gates["range_inputs"] = {"max_abs_difference_of_h_recomputed_from_the_residual_file": chk, "pass": bool(max(chk.values()) < 1e-9)}
    rows = []
    for gname, members in C.GROUPS:
        for line in C.LINES:
            for var in ("V1L", "V2La"):
                for sensor in ("ip", "v3b"):
                    sel = [w for w in b2_items if w["group"] in members and w["masks"] == "gt" and w["sensor"] == sensor and w["vol_C1"] is not None and (line == "all_weighed" or not w["mass_suspect"])]
                    for q in QS:
                        pk = f"{q}_C1_dsh" if var == "V1L" else f"{q}_C1_dsh_V2La"
                        it = [w for w in sel if w[pk] is not None and w[TRUTH[q]] is not None and w[TRUTH[q]] > 0]
                        if not it:
                            continue
                        cov, hs = [], {}
                        for w in it:
                            src = w[f"ds_C1_{var}"]
                            h = H.conv_h(hw1, r1, vol, sensor, q, src) if var == "V1L" else V.conv_h_v2(hw2, r2, vol, sensor, q, src)
                            hs[src] = h
                            lo, hi = P.range_for(w[pk], h)
                            cov.append(lo <= w[TRUTH[q]] <= hi)
                        cs = H.coverage_stats(cov, [w["family"] for w in it], K.B)
                        rows.append({"group": gname, "line": line, "version": var, "sensor": sensor, "quantity": q, "n": cs["n"], "n_fam": cs["n_fam"], "assessed": cs["assessed"],
                                     "n_covered": cs["n_covered"], "share": cs["share"], "ci_lo": cs["ci_lo"], "ci_hi": cs["ci_hi"],
                                     "n_row_source": sum(w[f"ds_C1_{var}"] == "row" for w in it), "n_shipped_source": sum(w[f"ds_C1_{var}"] == "shipped rule" for w in it),
                                     "h_row": hs.get("row"), "h_shipped_rule": hs.get("shipped rule")})
    H.write_csv(C.OUT / "b_ranges.csv", rows, RANGE_COLS)
    return rows


def main() -> int:
    t0 = time.time()
    C.OUT.mkdir(parents=True, exist_ok=True)
    ctx = C.setup()
    gates = {"what": "development lines with version 2, after the look", "steps_in_force": list(C.rule_steps())}
    gates["inputs"] = {"items_sha256": H.sha256_file(C.ITEMS_CSV), "items_sha256_expected": C.ITEMS_SHA, "arm_files_sha256": {p.name: H.sha256_file(p) for p in C.ARM_CSVS}, "arm_files_expected": C.ARM_SHA}
    gates["inputs"]["pass"] = bool(gates["inputs"]["items_sha256"] == C.ITEMS_SHA and gates["inputs"]["arm_files_sha256"] == C.ARM_SHA)
    gates["labels"] = C.label_gate(ctx)
    gates["truth"] = C.truth_gate(ctx)
    gates["tables"] = {"tables_per_object": 3, "objects": len(ctx["ids46"]), "object_absent_from_its_own_v2_table": all(i not in ctx["t_v2"][i]["object_ids"] for i in ctx["ids46"]),
                       "object_absent_from_its_own_v1_table": all(i not in ctx["t_v1l"][i]["object_ids"] for i in ctx["ids46"]),
                       "g2_v1_tables_equal_the_frozen_table": all(ctx["t_v1l"][i]["rows"] == ctx["frozen_table"]["rows"] for i in ctx["ids46"] if ctx["group_of"][i] == "G2"),
                       "v2_table_rows_min_max": [min(len(ctx["t_v2"][i]["rows"]) for i in ctx["ids46"]), max(len(ctx["t_v2"][i]["rows"]) for i in ctx["ids46"])]}
    gates["tables"]["pass"] = bool(gates["tables"]["object_absent_from_its_own_v2_table"] and gates["tables"]["object_absent_from_its_own_v1_table"] and gates["tables"]["g2_v1_tables_equal_the_frozen_table"])
    early = [k for k in ("inputs", "labels", "truth", "tables") if not gates[k]["pass"]]
    if early:
        C.update_gates("lines", gates)
        print("GATE FAILED before any result number:", early, {k: gates[k] for k in early})
        return 1
    with V.guards_lifted(ctx["freeze"]):
        items, cells, paired, ru = run_c2(ctx, gates)
        flags_c = {k: gates[k]["pass"] for k in ("c2_items", "v1f_vs_k6_c_cells", "identities")}
        if not all(flags_c.values()):
            C.update_gates("lines", gates)
            print("GATE FAILED (c2):", flags_c, {k: gates[k] for k in flags_c if not flags_c[k]})
            return 1
        b2_items, b2_cells, b2_paired = run_b2(ctx, gates)
        flags_b = {k: gates[k]["pass"] for k in ("b2_items", "b2_vs_k6_b_cells", "b2_vs_k6_b_paired")}
        if not all(flags_b.values()):
            C.update_gates("lines", gates)
            print("GATE FAILED (b2):", flags_b, {k: gates[k] for k in flags_b if not flags_b[k]})
            return 1
        ranges = run_ranges(ctx, b2_items, gates)
    if not gates["range_inputs"]["pass"]:
        C.update_gates("lines", gates)
        print("GATE FAILED (range inputs):", gates["range_inputs"])
        return 1
    gates["seconds"] = round(time.time() - t0, 1)
    gates["pass"] = True
    C.update_gates("lines", gates)
    md = TB.render(ctx, items, cells, paired, ru, b2_items, b2_cells, b2_paired, ranges, gates)
    (C.OUT / "tables_b.md").write_text(md)
    print("lines gates all pass", f"({gates['seconds']} s); cells", len(cells), "paired", len(paired), "b2 cells", len(b2_cells), "b2 paired", len(b2_paired), "ranges", len(ranges))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
