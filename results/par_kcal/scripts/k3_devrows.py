#!/usr/bin/env python3
"""Stage K3, part C: the candidate re-pricing function on MAIN's round-1 DEV item rows (pipeline volumes; development data only).

Run (from the worktree, through the wrapper, after k3_ranges.py):  run_py.sh script results/par_kcal/scripts/k3_devrows.py

Population and rows exactly as stage K0b (its loaders: rung B, stock knob set; the primary weighed DEV objects whose pool split is train or val; kcal lines on those
with a kcal value; a second line with the objects of suspect weight; ground-truth masks primary, SAM masks second).  A row NAMED `food` (a SAM row the chain could not
name) is priced by the function with the TRUE category of its object taken from the objects table; the shipped-chain reference lines keep the name the chain had.
The 19 held-out pool meshes and the open-licence objects have no weight in this stage: they enter only through the volume log-errors L of the range coverage.
Every priced object is priced with a table built WITHOUT that object (exclude_ids): the figures are cross-validated at object level.

Volume paths: blend = exp(0.75 ln max(v_plane, 1) + 0.25 ln max(v_carve, 1)) (the owner's primary arm), plane (underside-corrected plane closing), stock (the shipped
gate's volume); captures T0, T2, T6; sensors ip and v3b.  Lines per cell: the volume; mass and kcal by the function in modes dsh (primary), d, s (kcal with E0 and E1);
the shipped chain's own mass and kcal on its gate path (K0b).  Paired comparisons and the coverage of the ranges follow the brief of stage K3.
Writes results/par_kcal/k3/{dev_items.csv, dev_cells.csv, dev_paired.csv, dev_ranges.csv, dev_volume_logerr.csv, tables.md, tables.json, gates.json}.
"""
import csv
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from eval import par_kcal_est as E
from eval import par_kcal_price as P
from eval import par_kcal_rows as R
from eval import par_kcal_truth as T

ROOT = T.ROOT
OUT = ROOT / "results" / "par_kcal" / "k3"
K0B = ROOT / "results" / "par_kcal" / "k0b"
K1 = ROOT / "results" / "par_kcal" / "k1"
CAND = ROOT / "results" / "par_kcal" / "frozen_candidate"
SPLIT_JSON = ROOT / "results" / "poolwide" / "v2" / "SPLIT_v2.json"
B, SEED = R.N_BOOT, R.SEED
PATHS = ("blend", "plane", "stock")
MODES = P.MODES
KCAL_TXT = "kcal truth = the sheet kcal, the dataset's FNDDS code times the weight: every kcal figure is agreement with that table"

# (line, group, mode, wide column template, truth column, long-csv column template)
LINE_DEFS = [("vol", "volume", "dsh", "vol@{p}", "true_vol_ml", "vol_{p}"),
             ("mass_ship_gate", "shipped chain, gate path (K0b)", "dsh", "mass_ship_gate", "mass_true_g", "mass_ship_gate"),
             ("kcal_ship_gate", "shipped chain, gate path (K0b)", "dsh", "kcal_ship_gate", "kcal_true", "kcal_ship_gate")]
LINE_DEFS += [(f"mass_{m}", "function, mass", m, f"mass_{m}@{{p}}", "mass_true_g", "mass_{p}") for m in MODES]
LINE_DEFS += [(f"kcal_e0_{m}", "function, kcal E0", m, f"kcal_e0_{m}@{{p}}", "kcal_true", "kcal_e0_{p}") for m in MODES]
LINE_DEFS += [(f"kcal_e1_{m}", "function, kcal E1", m, f"kcal_e1_{m}@{{p}}", "kcal_true", "kcal_e1_{p}") for m in MODES]
LABEL = {"vol": "volume", "mass_ship_gate": "mass, shipped chain (gate path)", "kcal_ship_gate": "kcal, shipped chain (gate path)",
         "mass_dsh": "mass, function dsh", "mass_d": "mass, function d", "mass_s": "mass, function s",
         "kcal_e0_dsh": "kcal E0, function dsh", "kcal_e0_d": "kcal E0, function d", "kcal_e0_s": "kcal E0, function s",
         "kcal_e1_dsh": "kcal E1, function dsh", "kcal_e1_d": "kcal E1, function d", "kcal_e1_s": "kcal E1, function s"}
# paired comparisons: id, text, quantity, A column, B column, truth column   (A minus B; BETTER = A has the lower error)
PAIRS = [("1a", "mass: function dsh on the blend minus the shipped chain on its gate path", "mass", "mass_dsh@blend", "mass_ship_gate", "mass_true_g"),
         ("1b", "kcal E0: function dsh on the blend minus the shipped chain on its gate path", "kcal", "kcal_e0_dsh@blend", "kcal_ship_gate", "kcal_true"),
         ("2", "mass: mode dsh minus mode s on the same blend volume", "mass", "mass_dsh@blend", "mass_s@blend", "mass_true_g"),
         ("3", "kcal: E1 minus E0 with the dsh mass (the truth uses the FNDDS table)", "kcal", "kcal_e1_dsh@blend", "kcal_e0_dsh@blend", "kcal_true"),
         ("x1", "mass: mode s on the blend minus the shipped chain on its gate path (the volume arm and the interface alone; extra, not in the brief)", "mass",
          "mass_s@blend", "mass_ship_gate", "mass_true_g"),
         ("x2", "kcal E0: mode s on the blend minus the shipped chain on its gate path (the volume arm and the interface alone; extra, not in the brief)", "kcal",
          "kcal_e0_s@blend", "kcal_ship_gate", "kcal_true")]


def sha256(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def f1(x) -> str:
    s = f"{x:.1f}"
    return "0.0" if s == "-0.0" else s


def ci1(x, lo, hi) -> str:
    return f"{f1(x)} [{f1(lo)}, {f1(hi)}]"


def compare_frames(a: pd.DataFrame, b: pd.DataFrame) -> dict:
    out = {"same_columns": list(a.columns) == list(b.columns), "same_length": len(a) == len(b), "rows": len(a), "columns": len(a.columns), "n_float_columns": 0,
           "max_abs_diff": 0.0, "mismatched_columns": []}
    if not (out["same_columns"] and out["same_length"]):
        out["pass"] = False
        return out
    for c in a.columns:
        x, y = a[c].reset_index(drop=True), b[c].reset_index(drop=True)
        if pd.api.types.is_float_dtype(x) or pd.api.types.is_float_dtype(y):
            xa, ya = x.to_numpy(float), y.to_numpy(float)
            same_nan = np.array_equal(np.isnan(xa), np.isnan(ya))
            fin = ~np.isnan(xa) & ~np.isnan(ya)
            d = float(np.max(np.abs(xa[fin] - ya[fin]))) if fin.any() else 0.0
            scale = float(np.max(np.abs(ya[fin]))) if fin.any() else 1.0
            out["n_float_columns"] += 1
            out["max_abs_diff"] = max(out["max_abs_diff"], d)
            if not same_nan or d > 1e-9 * max(1.0, scale):
                out["mismatched_columns"].append(c)
        elif not x.fillna("").astype(str).equals(y.fillna("").astype(str)):
            out["mismatched_columns"].append(c)
    out["pass"] = not out["mismatched_columns"]
    return out


def cell_W(fam_values):
    labels = sorted(set(fam_values))
    codes = np.searchsorted(np.asarray(labels), np.asarray(fam_values))
    F = len(labels)
    return codes, F, T._draw_counts(F, B, SEED)[:, codes].astype(np.int64)


def kind_group(kind: str) -> str:
    return "single" if kind == "single" else "other"


def main() -> int:
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    gates = {}
    # ------------------------------------------------------------------------------------------------ K0b population through its loaders
    R.hermetic(None)
    truth = R.load_truth(R.MAIN_DOCS / "easy_objects.tsv", R.MAIN_DOCS / "easy_split_v2.tsv", SPLIT_JSON)
    print(f"loader: removed {truth['counts']['n_removed_test_category']} objects of TEST categories; blanked the truth of {truth['counts']['n_heldout_blanked']} held-out pool meshes",
          flush=True)
    pop, rcnt = R.load_rows(R.MAIN_DOCS / "r1_items.csv", truth)
    fz = R.Frozen()
    items, icnt = R.build_items(pop, truth, fz)
    print(f"K0b items rebuilt: {len(items)} rows, {icnt['n_rows_priced']} priced ({time.time() - t0:.0f} s)", flush=True)
    k0items = pd.read_csv(K0B / "items.csv", low_memory=False)
    gates["k0b_items_reproduced"] = compare_frames(items, k0items)
    # ------------------------------------------------------------------------------------------------ the universe and the tables
    u, objs = E.build_universe(verbose=True)
    prim = [o for o in objs if not o["mass_suspect"]]
    byid = {o["id"]: o for o in objs}
    pr = items[items["in_mass_incl_suspect"]].reset_index(drop=True)
    objects = sorted(pr["object"].unique())
    gates["universe_consistency"] = {"objects_priced": len(objects), "objects_in_k1_universe": sum(o in byid for o in objects)}
    bad_flag, rd, rm, rk, cat_bad, key_bad = 0, 0.0, 0.0, 0.0, 0, 0
    for r in pr.to_dict("records"):
        o = byid[r["object"]]
        bad_flag += int(bool(o["mass_suspect"]) != (not r["in_mass_prim"]))
        rd = max(rd, abs(r["density_true_g_ml"] / o["d_true"] - 1.0))
        rm = max(rm, abs(r["mass_true_g"] / o["mass_g"] - 1.0))
        if math.isfinite(r["kcal_true"]) and math.isfinite(o["kcal"]):
            rk = max(rk, abs(r["kcal_true"] / o["kcal"] - 1.0))
        cat_bad += int(r["raw_category"] != o["category"])
        key_bad += int(P.norm_name(r["category"]) != P.norm_name(o["name"]))
    gates["universe_consistency"].update({"primary_flag_disagreements": bad_flag, "max_rel_diff_density": rd, "max_rel_diff_mass": rm, "max_rel_diff_kcal": rk,
                                          "raw_category_disagreements": cat_bad, "normalised_name_disagreements": key_bad})
    gates["universe_consistency"]["pass"] = bool(gates["universe_consistency"]["objects_priced"] == gates["universe_consistency"]["objects_in_k1_universe"] and bad_flag == 0 and
                                                 rd < 1e-9 and rm < 1e-9 and rk < 1e-9 and cat_bad == 0 and key_bad == 0)
    table_for = {oid: P.build_table(prim, exclude_ids=[oid]) for oid in objects}
    ex_ok = all(oid not in t["object_ids"] and (oid in t["excluded_ids"]) == (oid in {o["id"] for o in prim}) for oid, t in table_for.items())
    # ------------------------------------------------------------------------------------------------ price every row on every path in every mode
    wide, longrows = [], []
    id_mass, id_kcal, n_ident, n_food, ident_by_path = 0.0, 0.0, 0, 0, {p: [0.0, 0.0, 0] for p in PATHS}
    n_src = {"row": 0, "shipped rule": 0}
    for r in pr.to_dict("records"):
        tab = table_for[r["object"]]
        name_p, name_c = r["category"], r["name"]
        n_food += int(name_c == R.GENERIC_NAME)
        out = {}
        for p in PATHS:
            V = float(r[f"vol_{p}"])
            out[p] = P.price_modes(name_p, V, tab)
            ref = P.price_modes(name_c, V, tab)["s"]                                  # the chain's own name: mode s must equal K0b's re-fed lines item by item
            dm, dk = abs(ref["mass_g"] - r[f"mass_refed_{p}"]), abs(ref["kcal_e0"] - r[f"kcal_refed_{p}"])
            id_mass, id_kcal, n_ident = max(id_mass, dm), max(id_kcal, dk), n_ident + 1
            ident_by_path[p] = [max(ident_by_path[p][0], dm), max(ident_by_path[p][1], dk), ident_by_path[p][2] + 1]
        kind = out["blend"]["dsh"]["shipped_kind"]
        n_src[out["blend"]["dsh"]["density_source"]] += 1
        base = {"celltag": r["celltag"], "scene": r["scene"], "capture": r["capture"], "sensor": r["sensor"], "masks": r["masks"], "item_id": r["item_id"],
                "object": r["object"], "category": r["category"], "family": r["family"], "name_chain": name_c, "name_priced": name_p, "kind": kind,
                "kind_chain": r["kind"], "in_mass_prim": bool(r["in_mass_prim"]), "in_mass_incl_suspect": bool(r["in_mass_incl_suspect"]),
                "pool_split": r["pool_split"], "true_vol_ml": r["true_vol_ml"], "mass_true_g": r["mass_true_g"], "kcal_true": r["kcal_true"],
                "mass_ship_gate": r["mass_ship_gate"], "kcal_ship_gate": r["kcal_ship_gate"]}
        w = dict(base)
        w["density_source"], w["row_n"] = out["blend"]["dsh"]["density_source"], out["blend"]["dsh"]["row_n"]
        for p in PATHS:
            w[f"vol@{p}"] = float(r[f"vol_{p}"])
            for m in MODES:
                res = out[p][m]
                w[f"mass_{m}@{p}"], w[f"kcal_e0_{m}@{p}"], w[f"kcal_e1_{m}@{p}"] = res["mass_g"], res["kcal_e0"], res["kcal_e1"]
        wide.append(w)
        for m in MODES:
            lr_ = dict(base, mode=m, density_source=out["blend"][m]["density_source"], row_n=out["blend"][m]["row_n"], density_g_ml_blend=out["blend"][m]["density_g_ml"],
                       kcal100_e0=out["blend"][m]["kcal100_e0"], kcal100_e1=out["blend"][m]["kcal100_e1"])
            for p in PATHS:
                lr_[f"vol_{p}"] = float(r[f"vol_{p}"])
                lr_[f"mass_{p}"], lr_[f"kcal_e0_{p}"], lr_[f"kcal_e1_{p}"] = out[p][m]["mass_g"], out[p][m]["kcal_e0"], out[p][m]["kcal_e1"]
            longrows.append(lr_)
    wide = pd.DataFrame(wide)
    dev = pd.DataFrame(longrows)
    gates["mode_s_identity_with_k0b_refed"] = {"rows": len(pr), "paths": list(PATHS), "line_pairs_compared": n_ident, "max_abs_diff_mass_g": id_mass, "max_abs_diff_kcal": id_kcal,
                                               "by_path": {p: {"max_abs_diff_mass_g": v[0], "max_abs_diff_kcal": v[1], "n": v[2]} for p, v in ident_by_path.items()},
                                               "rows_named_food_priced_by_the_chain_name_here_and_by_the_true_category_in_the_lines": n_food,
                                               "pass": bool(id_mass <= 1e-9 and id_kcal <= 1e-9 and n_ident == 3 * len(pr))}
    gates["tables_without_the_object"] = {"tables_built": len(table_for), "object_absent_from_its_own_table": bool(ex_ok), "rows_priced_from_a_row_at_blend_dsh": n_src["row"],
                                          "rows_priced_by_the_shipped_rule_at_blend_dsh": n_src["shipped rule"], "pass": bool(ex_ok)}
    # ------------------------------------------------------------------------------------------------ cells (family bootstrap, same draws for every line of a cell)
    cells = []
    populations = (("mass_prim", "in_mass_prim"), ("mass_incl_suspect", "in_mass_incl_suspect"))
    for pname, flag in populations:
        w0 = wide[wide[flag]]
        for masks in R.MASKS:
            for cap in R.CAPTURES:
                for sens in R.SENSORS:
                    cell = w0[(w0["masks"] == masks) & (w0["capture"] == cap) & (w0["sensor"] == sens)]
                    for kg in (("all", "single", "other") if pname == "mass_prim" else ("all",)):
                        sub = cell if kg == "all" else cell[cell["kind"].map(kind_group) == kg]
                        if len(sub) == 0:
                            continue
                        codes, F, W = cell_W(sub["family"].tolist())
                        for p in PATHS:
                            for line, group, mode, wcol, tcol, lcol in LINE_DEFS:
                                st = R.cell_stats(sub[wcol.format(p=p)].to_numpy(float), sub[tcol].to_numpy(float), codes, W)
                                if st is None:
                                    continue
                                cells.append({"population": pname, "masks": masks, "capture": cap, "sensor": sens, "path": p, "kind_group": kg, "line": line, "group": group,
                                              "mode": mode, "pred_col": lcol.format(p=p), "truth_col": tcol, **st})
    cells = pd.DataFrame(cells)
    # gate: the volume lines equal K0b's volume cells of the same items
    k0c = pd.read_csv(K0B / "cells.csv")
    mx, nmatch, nmiss = 0.0, 0, 0
    for r in cells[cells["line"] == "vol"].itertuples():
        if r.kind_group != "all" and r.masks != "gt":
            continue                                                                 # SAM rows named food are split by the TRUE category here, by the chain's kind in K0b
        q = k0c[(k0c["population"] == r.population) & (k0c["masks"] == r.masks) & (k0c["capture"] == r.capture) & (k0c["sensor"] == r.sensor) &
                (k0c["kind_group"] == r.kind_group) & (k0c["line"] == f"vol_{r.path}")]
        if len(q) != 1:
            nmiss += 1
            continue
        q = q.iloc[0]
        nmatch += 1
        mx = max(mx, abs(q["median_ape"] - r.median_ape), abs(q["mean_ape"] - r.mean_ape), abs(q["p90_ape"] - r.p90_ape), abs(q["median_signed"] - r.median_signed))
        if q["n_items"] != r.n_items or q["n_families"] != r.n_families:
            nmiss += 1
    gates["volume_cells_equal_k0b"] = {"cells_compared": nmatch, "missing_or_n_mismatch": nmiss, "max_abs_diff": mx, "pass": bool(nmiss == 0 and nmatch > 0 and mx <= 1e-9)}
    # ------------------------------------------------------------------------------------------------ paired comparisons (same family draws for both arms)
    paired = []
    wp = wide[wide["in_mass_prim"] & (wide["masks"] == "gt")]
    for cap, block in (("T0", "primary (capture T0)"), ("T2", "second block (capture T2)"), ("T6", "second block (capture T6)")):
        for sens in R.SENSORS:
            sub = wp[(wp["capture"] == cap) & (wp["sensor"] == sens)]
            codes, F, W = cell_W(sub["family"].tolist())
            for pid, text, quantity, ca, cb, tcol in PAIRS:
                st = R.paired_stats(sub[ca].to_numpy(float), sub[cb].to_numpy(float), sub[tcol].to_numpy(float), codes, W)
                word = E.paired_word(st["diff_of_medians"], [st["diff_of_medians_lo"], st["diff_of_medians_hi"]], st["median_of_diffs"])
                paired.append({"block": block, "pair": pid, "comparison": text, "quantity": quantity, "masks": "gt", "capture": cap, "sensor": sens, "path": "blend",
                               "A_col": ca, "B_col": cb, "truth_col": tcol, "n_items": st["n_items"], "n_families": st["n_families"], "median_ape_A": st["median_ape_refed"],
                               "median_ape_B": st["median_ape_ship"], "diff_of_medians": st["diff_of_medians"], "diff_of_medians_lo": st["diff_of_medians_lo"],
                               "diff_of_medians_hi": st["diff_of_medians_hi"], "median_of_diffs": st["median_of_diffs"], "median_of_diffs_lo": st["median_of_diffs_lo"],
                               "median_of_diffs_hi": st["median_of_diffs_hi"], "flag": st["flag"], "word": word})
    paired = pd.DataFrame(paired)
    # ------------------------------------------------------------------------------------------------ ranges on the blend at T0 (ground-truth masks)
    hw = json.loads((OUT / "halfwidths.json").read_text())
    resid_sha = sha256(OUT / "resid_true_volume.csv")
    gates["halfwidths_file_matches_residuals"] = {"sha256_in_halfwidths_json": hw["residual_file"]["sha256"], "sha256_of_file": resid_sha, "pass": hw["residual_file"]["sha256"] == resid_sha}
    resid = pd.read_csv(OUT / "resid_true_volume.csv")
    Rset = {("mass", "row"): resid["r_mass_seen_dsh"], ("mass", "shipped rule"): resid["r_mass_new"], ("kcal", "row"): resid["r_kcal_e0_seen_dsh"],
            ("kcal", "shipped rule"): resid["r_kcal_e0_new"]}
    Rset = {k: v.dropna().to_numpy(float) for k, v in Rset.items()}
    allw = items[(items["masks"] == "gt") & (items["capture"] == "T0")]
    rng_rows, vol_rows, hconv = [], [], {}
    for sens in R.SENSORS:
        a = allw[allw["sensor"] == sens]
        Lg = np.log(a["vol_blend"].to_numpy(float) / a["true_vol_ml"].to_numpy(float))
        for r in a.itertuples():
            vol_rows.append({"masks": "gt", "capture": "T0", "sensor": sens, "path": "blend", "object": r.object, "pool_split": r.pool_split, "vol_reported": r.vol_blend,
                             "true_vol_ml": r.true_vol_ml, "ln_ratio": math.log(r.vol_blend / r.true_vol_ml)})
        sub = wide[wide["in_mass_prim"] & (wide["masks"] == "gt") & (wide["capture"] == "T0") & (wide["sensor"] == sens)]
        for qty, vcol, tcol in (("mass", "mass_dsh@blend", "mass_true_g"), ("kcal", "kcal_e0_dsh@blend", "kcal_true")):
            for r in sub.to_dict("records"):
                if not (math.isfinite(r[tcol]) and r[tcol] > 0):
                    continue
                src = r["density_source"]
                if (sens, qty, src) not in hconv:
                    hconv[(sens, qty, src)] = {"h_conv": P.conv_halfwidth(Lg, Rset[(qty, src)]), "h_stage": P.halfwidth(np.abs(Rset[(qty, src)])), "h_volume_only": P.halfwidth(np.abs(Lg)),
                                               "n_L": int(len(Lg)), "n_R": int(len(Rset[(qty, src)]))}
                h = hconv[(sens, qty, src)]["h_conv"]
                lo, hi = P.range_for(r[vcol], h)
                rng_rows.append({"masks": "gt", "capture": "T0", "sensor": sens, "path": "blend", "object": r["object"], "category": r["category"], "quantity": qty,
                                 "source": src, "value": r[vcol], "truth": r[tcol], "h_conv": h, "lo": lo, "hi": hi, "covered": int(lo <= r[tcol] <= hi)})
    rng_df = pd.DataFrame(rng_rows)
    vol_df = pd.DataFrame(vol_rows)
    ranges = []
    for (sens, qty), g in rng_df.groupby(["sensor", "quantity"]):
        srcs = sorted(g["source"].unique())
        hs = hconv[(sens, qty, srcs[0])]
        ranges.append({"sensor": sens, "quantity": qty, "source": "+".join(srcs), "n_items": int(len(g)), "n_covered": int(g["covered"].sum()), "share": float(g["covered"].mean()),
                       "h_volume_only": hs["h_volume_only"], "h_stage": hs["h_stage"], "h_conv": hs["h_conv"], "n_L": hs["n_L"], "n_R": hs["n_R"],
                       "factor_down": math.exp(-hs["h_conv"]), "factor_up": math.exp(hs["h_conv"])})
    ranges = pd.DataFrame(ranges)
    # ------------------------------------------------------------------------------------------------ leak checks and counts
    heldout_rows = int((dev["pool_split"] == R.HELDOUT).sum())
    no_truth = int(dev["mass_true_g"].isna().sum())
    gates["no_heldout_or_blanked_object_in_dev_items"] = {"rows_with_pool_split_test": heldout_rows, "rows_without_mass_truth": no_truth,
                                                          "columns": list(dev.columns), "pass": bool(heldout_rows == 0 and no_truth == 0)}
    mp = wide[wide["in_mass_prim"]]
    gates["counts"] = {"rows_priced": len(pr), "rows_mass_prim": int(len(mp)), "objects_mass_prim": int(mp["object"].nunique()), "families_mass_prim": int(mp["family"].nunique()),
                       "categories_mass_prim": sorted(mp["category"].unique()), "objects_mass_incl_suspect": int(pr["object"].nunique()),
                       "objects_with_kcal_mass_prim": int(mp[mp["kcal_true"].notna()]["object"].nunique()), "rows_named_food_mass_prim": int((mp["name_chain"] == "food").sum()),
                       "rows_named_food_all_priced": int((wide["name_chain"] == "food").sum()), "rows_named_food_gt": int(((wide["name_chain"] == "food") & (wide["masks"] == "gt")).sum()),
                       "kind_of_priced_name_mass_prim_gt": {k: int(v) for k, v in mp[mp["masks"] == "gt"].drop_duplicates("object")["kind"].value_counts().items()},
                       "volume_L_items_per_cell_gt_T0": {s: int(((allw["sensor"] == s)).sum()) for s in R.SENSORS}, "cells": int(len(cells)), "paired": int(len(paired)),
                       "k0b_population_counts": rcnt}
    # ------------------------------------------------------------------------------------------------ write
    long_cols = ["celltag", "scene", "capture", "sensor", "masks", "item_id", "object", "category", "family", "name_chain", "name_priced", "kind", "kind_chain",
                 "in_mass_prim", "in_mass_incl_suspect", "pool_split", "mode", "density_source", "row_n", "density_g_ml_blend", "kcal100_e0", "kcal100_e1", "true_vol_ml",
                 "mass_true_g", "kcal_true", "mass_ship_gate", "kcal_ship_gate"] + [f"{q}_{p}" for p in PATHS for q in ("vol", "mass", "kcal_e0", "kcal_e1")]
    dev[long_cols].to_csv(OUT / "dev_items.csv", index=False)
    cells.to_csv(OUT / "dev_cells.csv", index=False)
    paired.to_csv(OUT / "dev_paired.csv", index=False)
    rng_df.to_csv(OUT / "dev_ranges.csv", index=False)
    vol_df.to_csv(OUT / "dev_volume_logerr.csv", index=False)
    md = render(cells, paired, ranges, rng_df, gates)
    (OUT / "tables.md").write_text(md)
    (OUT / "tables.json").write_text(json.dumps({"cells": cells.to_dict("records"), "paired": paired.to_dict("records"), "ranges": ranges.to_dict("records")}, indent=0, default=float) + "\n")
    gates["part_b"] = json.loads((OUT / "gates_ranges.json").read_text())
    gates["hashes"] = {"dev_items.csv": sha256(OUT / "dev_items.csv"), "dev_cells.csv": sha256(OUT / "dev_cells.csv"), "dev_paired.csv": sha256(OUT / "dev_paired.csv"),
                       "halfwidths.json": sha256(OUT / "halfwidths.json"), "resid_true_volume.csv": resid_sha, "candidate_table.json": sha256(CAND / "table.json"),
                       "k0b_items.csv": sha256(K0B / "items.csv"), "k0b_cells.csv": sha256(K0B / "cells.csv"), "k1_table_alldata.json": sha256(K1 / "table_alldata.json"),
                       "module_par_kcal_price": sha256(Path(P.__file__)), "module_par_kcal_rows": sha256(Path(R.__file__)), "module_par_kcal_est": sha256(Path(E.__file__)),
                       "module_par_kcal_truth": sha256(Path(T.__file__)), "script_k3_devrows.py": sha256(__file__)}
    gates["sources"] = {"r1_items.csv": {"file": str(R.MAIN_DOCS / "r1_items.csv"), "sha256": sha256(R.MAIN_DOCS / "r1_items.csv")},
                        "easy_objects.tsv": {"file": str(R.MAIN_DOCS / "easy_objects.tsv"), "sha256": sha256(R.MAIN_DOCS / "easy_objects.tsv")},
                        "easy_split_v2.tsv": {"file": str(R.MAIN_DOCS / "easy_split_v2.tsv"), "sha256": sha256(R.MAIN_DOCS / "easy_split_v2.tsv")},
                        "SPLIT_v2.json": {"file": str(SPLIT_JSON), "sha256": sha256(SPLIT_JSON)}}
    gates["code"] = {"seed": SEED, "n_boot": B, "numpy": np.__version__, "pandas": pd.__version__, "python": sys.version.split()[0], "seconds": round(time.time() - t0, 1)}
    flags = {k: v["pass"] for k, v in gates.items() if isinstance(v, dict) and "pass" in v}
    flags.update({"part_b_" + k: v["pass"] for k, v in gates["part_b"].items() if isinstance(v, dict) and "pass" in v})
    gates["all_pass"] = bool(all(flags.values()))
    gates["pass_flags"] = flags
    (OUT / "gates.json").write_text(json.dumps(gates, indent=1, default=float) + "\n")
    print("gates:", flags)
    print("seconds", gates["code"]["seconds"])
    return 0 if gates["all_pass"] else 1


# ====================================================================================================== rendering
HDR = ("| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |\n|---|---|---|---|---|---|---|")


def cell_row(c, label):
    return (f"| {label} | {c['n_items']} | {c['n_families']} | {ci1(c['median_ape'], c['median_ape_lo'], c['median_ape_hi'])} | "
            f"{ci1(c['mean_ape'], c['mean_ape_lo'], c['mean_ape_hi'])} | {ci1(c['p90_ape'], c['p90_ape_lo'], c['p90_ape_hi'])} | "
            f"{ci1(c['median_signed'], c['median_signed_lo'], c['median_signed_hi'])} |")


def cell_table(cells, title, **flt):
    sel = cells
    for k, v in flt.items():
        sel = sel[sel[k] == v]
    lines = [f"### {title}", "", HDR]
    for line, *_ in LINE_DEFS:
        q = sel[sel["line"] == line]
        if len(q):
            lab = LABEL[line] + (f" ({flt['path']})" if line == "vol" else "")
            lines.append(cell_row(q.iloc[0].to_dict(), lab))
    return lines + [""]


def paired_table(paired, title, block):
    lines = [f"### {title}", "", "| comparison | sensor | n obj | n fam | median APE A | median APE B | difference of the medians, points [95% CI] | median of per-object differences, points [95% CI] | word |",
             "|---|---|---|---|---|---|---|---|---|"]
    for r in paired[paired["block"].isin(block)].to_dict("records"):
        lines.append(f"| {r['pair']}: {r['comparison']} | {r['sensor']} ({r['capture']}) | {r['n_items']} | {r['n_families']} | {f1(r['median_ape_A'])} | {f1(r['median_ape_B'])} | "
                     f"{ci1(r['diff_of_medians'], r['diff_of_medians_lo'], r['diff_of_medians_hi'])} | {ci1(r['median_of_diffs'], r['median_of_diffs_lo'], r['median_of_diffs_hi'])} | {r['word']} |")
    return lines + [""]


def render(cells, paired, ranges, rng_df, gates):
    L = ["# K3 part C: the candidate re-pricing function on MAIN's round-1 DEV rows (pipeline volumes; development data only)", "",
         "Every priced object is priced with a table built WITHOUT that object (leave-own-object-out): the figures of the function are CROSS-VALIDATED AT OBJECT LEVEL, not held out. "
         "Population: the primary weighed DEV objects (pool split train or val), 20 objects in 9 families, kcal lines on the 19 with a kcal value; the second line adds the 2 objects of "
         "suspect weight. Volume path blend = exp(0.75 ln max(v_plane, 1) + 0.25 ln max(v_carve, 1)), the owner's primary arm. 'function dsh' = the shrunk measured row, 'd' = the "
         "unshrunk row, 's' = the shipped rule fed with the reported volume through the carve convention; 'shipped chain (gate path)' is stage K0b's own mass and kcal of the frozen "
         "chain, copied. A row named `food` (SAM masks) is priced with the true category of its object by the function; the shipped-chain lines keep the name `food`. "
         f"{KCAL_TXT}. APE and signed error in percent; intervals are percentile bootstraps over whole families (10 000 resamples, seed 20261205).", ""]
    L += ["## T0. Primary cells: ground-truth masks, capture T0, path blend, primary population", ""]
    for sens in R.SENSORS:
        L += cell_table(cells, f"T0 {sens}: ground-truth masks, capture T0, path blend", population="mass_prim", masks="gt", capture="T0", sensor=sens, path="blend", kind_group="all")
    L += ["## P. Paired comparisons (ground-truth masks, path blend, primary population; A minus B, same family draws for both arms)", ""]
    L += paired_table(paired, "P0. Primary block: capture T0", ["primary (capture T0)"])
    L += paired_table(paired, "P1. Second block: captures T2 and T6", ["second block (capture T2)", "second block (capture T6)"])
    L += ["## S. Shipped kind: single against the rest (ground-truth masks, capture T0, path blend)", ""]
    for sens in R.SENSORS:
        for kg in ("single", "other"):
            L += cell_table(cells, f"S {sens} {kg}", population="mass_prim", masks="gt", capture="T0", sensor=sens, path="blend", kind_group=kg)
    L += ["## V. Other volume paths (ground-truth masks, capture T0)", ""]
    for p in ("plane", "stock"):
        for sens in R.SENSORS:
            L += cell_table(cells, f"V {p} {sens}", population="mass_prim", masks="gt", capture="T0", sensor=sens, path=p, kind_group="all")
    L += ["## C. Other captures (ground-truth masks, path blend)", ""]
    for cap in ("T2", "T6"):
        for sens in R.SENSORS:
            L += cell_table(cells, f"C {cap} {sens}", population="mass_prim", masks="gt", capture=cap, sensor=sens, path="blend", kind_group="all")
    L += ["## M. SAM masks (second line; rows named `food` are priced with the true category by the function)", ""]
    for sens in R.SENSORS:
        L += cell_table(cells, f"M sam T0 {sens} blend", population="mass_prim", masks="sam", capture="T0", sensor=sens, path="blend", kind_group="all")
    L += ["## X. Second line with the 2 objects of suspect weight (ground-truth masks, capture T0, path blend)", ""]
    for sens in R.SENSORS:
        L += cell_table(cells, f"X incl. suspect {sens}", population="mass_incl_suspect", masks="gt", capture="T0", sensor=sens, path="blend", kind_group="all")
    L += ["## R. Range coverage on these rows (ground-truth masks, capture T0, path blend)", "",
          "The half-width combines the volume log-errors of all scored DEV items of the cell (volume truth only, no weight) with the residuals of the row's source by convolution "
          "(independence assumed); the 20 items cannot resolve a coverage to better than about 10 points.", "",
          "| sensor | quantity | residual source | n items | h volume only | h of this stage | h combined | range of a value v | covered | share % |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in ranges.to_dict("records"):
        L.append(f"| {r['sensor']} | {r['quantity']} | {r['source']} | {r['n_items']} | {r['h_volume_only']:.3f} | {r['h_stage']:.3f} | {r['h_conv']:.3f} | "
                 f"[{r['factor_down']:.2f} v, {r['factor_up']:.2f} v] | {r['n_covered']} | {100 * r['share']:.1f} |")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    sys.exit(main())
