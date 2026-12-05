#!/usr/bin/env python3
"""Stage K6, part (c), AFTER THE LOOK: "as the pipeline runs" on the 51 DEV scenes.

Rows: MAIN's reference-arm table results/mf3d/arms/dev_items_for_par.csv (exported to the scratch folder; 507 rows: the chain's own name, reported volume, mass and kcal per item and
arm; NO truth mass or kcal).  Truth joined by `object`: the 27 weighed development objects (pool meshes of split train or val) through the sanctioned loader
(par_kcal_est.build_universe), the 19 held-out meshes of group G2 through the files of the scoring (heldout/h1_objects.csv); the 5 open-licence objects have no weight and are counted only.
The frozen re-pricing function (par_kcal_price.price_modes) is fed (i) the chain's NAME and the chain's reported volume, (ii) for the arms that read T0 the owner's arm C1 at T0 of the same
scene (masks sam, sensor ip, rung B), and the same with the TRUE name.  A development object is priced with a table built without itself (as in stage K3); a G2 object with the frozen table
(it has no row); a name without a row is priced by the shipped rule.  Statistics: the scorer's own functions (cell_stats, paired_cell, share_draws); families by SPLIT_v2.json.
Nothing is tuned; every table of the output carries the words "after the look".

Run (from the worktree, through the wrapper):  run_py.sh script results/par_kcal/scripts/k6_c.py        (about 3 minutes)
Writes results/par_kcal/k6/{c_items.csv, c_cells.csv, c_paired.csv, c_tables.md} and the part `c` of gates.json.
"""
import json
import math
import time
from collections import Counter, defaultdict

import k6_common as K
from eval import par_kcal_e100 as E100
from eval import par_kcal_est as E
from eval import par_kcal_heldout as H
from eval import par_kcal_price as P
from eval import par_kcal_rows as R
from eval import par_kcal_truth as T

ITEMS_CSV = K.SCRATCH / "dev_items_for_par.csv"
ARM_CSVS = (K.SCRATCH / "dev_arm_volumes.csv", K.SCRATCH / "dev_added_arm_volumes.csv")
ARMS = ("BASE", "CAP", "SEG", "FROZEN1", "NAM8", "GTM_T0", "GTM_T2", "ORN_T0", "ORN_T2")
T0_ARMS = ("BASE", "SEG", "GTM_T0", "ORN_T0")
C1_PAIR_ARMS = ("BASE", "SEG")
GROUPS = (("W46", ("DEV27", "G2")), ("DEV27", ("DEV27",)), ("G2", ("G2",)))
LINES = ("primary", "all_weighed")                       # table order: the declared line first (kcal rule of amendment A3); both lines are shown for mass
LINE_TEXT = {"all_weighed": "all weighed objects", "primary": "declared primary (no mass_suspect)"}
SUBSETS = ("all", "exact", "not_exact", "price_wrong")
SUBSET_TEXT = {"all": "all items", "exact": "chain name = true name (exact)", "not_exact": "chain name differs (not exact)", "price_wrong": "name not at the price level (price 0)"}
NAMES, VOLS, MODES2 = ("chain", "true"), ("own", "c1"), ("dsh", "s")
QS = (("mass", "mass_true"), ("kcal_e0", "kcal_true"), ("kcal_e1", "kcal_true"))
FN_KEYS = [f"f_{nm}_{vs}_{mo}_{q}" for nm in NAMES for vs in VOLS for mo in MODES2 for q, _ in QS]
SERIES = [("chain|volume", "chain_vol", "true_vol"), ("chain|mass", "chain_mass", "mass_true"), ("chain|kcal", "chain_kcal", "kcal_true"), ("c1|volume", "c1_vol", "true_vol")]
SERIES += [(k, k, "mass_true" if k.endswith("_mass") else "kcal_true") for k in FN_KEYS]
PAIRS = {"P1": ("the function (chain name, the arm's own volume, mode dsh) minus the chain as it runs", "mass", "f_chain_own_dsh_mass", "chain_mass", "mass_true"),
         "P2": ("the function (chain name, the arm's own volume, mode dsh) minus the chain as it runs", "kcal_e0", "f_chain_own_dsh_kcal_e0", "chain_kcal", "kcal_true"),
         "P3": ("the function (chain name, owner's arm C1, mode dsh) minus the chain as it runs", "mass", "f_chain_c1_dsh_mass", "chain_mass", "mass_true"),
         "P4": ("the function (chain name, owner's arm C1, mode dsh) minus the chain as it runs", "kcal_e0", "f_chain_c1_dsh_kcal_e0", "chain_kcal", "kcal_true"),
         "X1": ("extra: the function with the TRUE name minus the function with the chain's name (own volume, mode dsh): the cost of the name", "mass", "f_true_own_dsh_mass",
                "f_chain_own_dsh_mass", "mass_true"),
         "X2": ("extra: the function with the TRUE name minus the function with the chain's name (own volume, mode dsh): the cost of the name", "kcal_e0", "f_true_own_dsh_kcal_e0",
                "f_chain_own_dsh_kcal_e0", "kcal_true"),
         "X3": ("extra: the function (chain name, owner's arm C1) minus the function (chain name, the arm's own volume): the volume arm alone", "mass", "f_chain_c1_dsh_mass",
                "f_chain_own_dsh_mass", "mass_true"),
         "X4": ("extra: the function (chain name, owner's arm C1) minus the function (chain name, the arm's own volume): the volume arm alone", "kcal_e0", "f_chain_c1_dsh_kcal_e0",
                "f_chain_own_dsh_kcal_e0", "kcal_true")}
ITEM_COLS = (["scene", "object", "category", "family", "group", "mass_suspect", "arm", "cap", "role", "found", "true_name", "pred_name", "pred_name_source", "exact", "price", "pred_kind",
              "gate_used", "derive_ok", "nutrition_provenance", "true_vol", "chain_vol", "vol_ape_file", "chain_vol_ape", "chain_mass", "chain_kcal", "mass_true", "kcal_true", "c1_vol",
              "c1_joined"] + FN_KEYS + ["row_used_chain", "row_cat_chain", "row_used_true", "row_cat_true", "kind_chain_fn", "kind_true_fn", "kcal100_e0_chain", "kcal100_e0_src_chain",
                                       "kcal100_e0_true", "kcal100_e0_src_true", "mass_s_equals_chain_mass", "test_name_guard_refused_chain"])


def in_subset(it, s):
    return s == "all" or (s == "exact" and it["exact"] == 1) or (s == "not_exact" and it["exact"] == 0) or (s == "price_wrong" and it["price"] == 0)


def rel(a, b):
    return abs(a - b) / max(abs(b), 1e-300)


def main() -> int:
    t0 = time.time()
    K.OUT.mkdir(parents=True, exist_ok=True)
    R.hermetic(None)
    fz_freeze = H.validate_freeze()
    gates = {"what": "part (c), after the look"}
    # ------------------------------------------------------------------ truth: development objects (sanctioned loader) and G2 (files of the scoring)
    u, objs = E.build_universe(verbose=False)
    prim = [o for o in objs if not o["mass_suspect"]]
    byid = {o["id"]: o for o in objs}
    all_rows = K.read_csv(ITEMS_CSV)
    scene_obj = {r["scene"]: r["object"] for r in all_rows}
    obj_ids = sorted(set(scene_obj.values()))
    ids = H.load_heldout_ids()
    g2_ids = {e["id"] for e in ids["G2"]}
    h1 = {r["id"]: r for r in K.read_csv(K.HELD / "h1_objects.csv") if r["group"] == "G2"}
    tr = {}
    for oid in obj_ids:
        if oid in byid:
            o = byid[oid]
            tr[oid] = {"group": "DEV27", "mass_true": o["mass_g"], "kcal_true": o["kcal"] if math.isfinite(o["kcal"]) else None, "mass_suspect": int(o["mass_suspect"]),
                       "family": o["family"], "name": o["name"], "vol_pool": o["volume_ml"]}
        elif oid in g2_ids:
            r = h1[oid]
            tr[oid] = {"group": "G2", "mass_true": K.num(r["mass_g"]), "kcal_true": K.num(r["kcal"]), "mass_suspect": int(float(r["mass_suspect"])), "family": r["family"], "name": r["name"],
                       "vol_pool": K.num(r["volume_ml"])}
    n_by_group = Counter(v["group"] for v in tr.values())
    ol_ids = [o for o in obj_ids if o not in tr]
    gates["truth_join"] = {"scenes": len(scene_obj), "objects": len(obj_ids), "dev27": n_by_group["DEV27"], "g2": n_by_group["G2"], "open_licence_counted_only": len(ol_ids),
                           "dev27_mass_suspect": sum(v["mass_suspect"] for v in tr.values() if v["group"] == "DEV27"), "g2_mass_suspect": sum(v["mass_suspect"] for v in tr.values() if v["group"] == "G2"),
                           "dev27_without_kcal": sum(v["kcal_true"] is None for v in tr.values() if v["group"] == "DEV27"), "g2_without_kcal": sum(v["kcal_true"] is None for v in tr.values() if v["group"] == "G2"),
                           "pass": bool(n_by_group["DEV27"] == 27 and n_by_group["G2"] == 19 and len(ol_ids) == 5)}
    # name and volume of the item rows against the truth objects (the join is by object id; names must agree after normalisation)
    srows = [r for r in all_rows if r["role"] == "scored"]
    name_bad, vol_rel = 0, 0.0
    for r in srows:
        t = tr.get(r["object"])
        if t is None:
            continue
        name_bad += int(P.norm_name(r["true_name"]) != P.norm_name(t["name"]))
        vol_rel = max(vol_rel, rel(float(r["true_volume_ml"]), t["vol_pool"]))
    gates["truth_join"].update({"rows_true_name_differs_from_pool_name_after_normalisation": name_bad, "max_rel_diff_true_volume_vs_pool": vol_rel})
    gates["truth_join"]["pass"] = bool(gates["truth_join"]["pass"] and name_bad == 0 and vol_rel < 1e-6)
    # ------------------------------------------------------------------ tables: without the object for development objects, the frozen table for G2
    frozen_table = json.loads(H.TABLE_JSON.read_text())
    table_for = {}
    for oid, t in tr.items():
        table_for[oid] = P.build_table(prim, exclude_ids=[oid]) if t["group"] == "DEV27" else frozen_table
    ex_ok = all(oid not in table_for[oid]["object_ids"] for oid, t in tr.items() if t["group"] == "DEV27")
    gates["tables"] = {"tables_built_without_the_object": n_by_group["DEV27"], "object_absent_from_its_own_table": bool(ex_ok), "g2_priced_with_the_frozen_table": n_by_group["G2"],
                       "g2_ids_in_frozen_table": sum(oid in table_for[oid]["object_ids"] for oid, t in tr.items() if t["group"] == "G2"), "pass": bool(ex_ok)}
    # ------------------------------------------------------------------ the owner's arm C1 at T0 (sam masks, sensor ip, rung B), same scene
    c1 = {}
    for p in ARM_CSVS:
        for r in K.read_csv(p):
            if r["masks"] == "sam" and r["sensor"] == "ip" and r["rung"] == "B" and r["capture"] == "T0":
                if r["scene"] in c1:
                    raise ValueError(f"two C1 rows for scene {r['scene']}")
                c1[r["scene"]] = {"C1": K.num(r["C1"]), "true_vol": K.num(r["true_vol_ml"]), "item_name": r["item_name"], "object": r["object"]}
    unjoined = sorted(s for s in scene_obj if s not in c1 or c1[s]["C1"] is None or not (c1[s]["C1"] > 0))
    tv = max([rel(c1[s]["true_vol"], float(next(r["true_volume_ml"] for r in srows if r["scene"] == s))) for s in scene_obj if s in c1] or [0.0])
    gates["c1_join"] = {"scenes": len(scene_obj), "joined": len(scene_obj) - len(unjoined), "could_not_be_joined": unjoined, "object_ids_equal": all(c1[s]["object"] == scene_obj[s] for s in c1),
                        "max_rel_diff_true_volume_arm_file_vs_items": tv, "arm_file_sha256": {p.name: K.sha256_file(p) for p in ARM_CSVS},
                        "pass": bool(not unjoined and tv < 1e-6 and all(c1[s]["object"] == scene_obj[s] for s in c1))}
    # ------------------------------------------------------------------ counts per arm (the 51 scenes: names only, no weight needed)
    counts = {}
    for arm in ARMS:
        ar = [r for r in all_rows if r["arm"] == arm]
        sc = [r for r in ar if r["role"] == "scored"]
        fnd = [r for r in sc if r["found"] == "1"]
        w46 = [r for r in fnd if r["object"] in tr]
        cnt = {"cap": ar[0]["cap"], "scenes": len({r["scene"] for r in sc}), "found": len(fnd), "missed": sum(r["found"] == "0" for r in sc), "extras": sum(r["role"] == "extra" for r in ar),
               "fragments": sum(r["role"] == "fragment" for r in ar), "exact": sum(r["exact"] == "1" for r in fnd), "price": sum(r["price"] == "1" for r in fnd), "n_w46": len(w46),
               "exact_w46": sum(r["exact"] == "1" for r in w46), "price_w46": sum(r["price"] == "1" for r in w46), "gate_used": dict(Counter(r["gate_used"] for r in sc))}
        for g in ("DEV27", "G2"):
            sub = [r for r in w46 if tr[r["object"]]["group"] == g]
            cnt[f"n_{g}"], cnt[f"exact_{g}"], cnt[f"price_{g}"] = len(sub), sum(r["exact"] == "1" for r in sub), sum(r["price"] == "1" for r in sub)
        counts[arm] = cnt
    gates["counts"] = counts
    gates["no_missed_item"] = {"missed_items_in_all_arms": sum(c["missed"] for c in counts.values()), "pass": bool(all(c["missed"] == 0 for c in counts.values()))}
    # ------------------------------------------------------------------ the guard: which names would the TEST-name guard have refused (informational)
    names = sorted({r["pred_name"] for r in srows} | {r["true_name"] for r in srows})
    refused = []
    for nm in names:
        try:
            E100.check_name(nm)
        except ValueError:
            refused.append(nm)
    gates["test_name_guard"] = {"distinct_names": len(names), "names_refused_without_lifting": refused,
                                "rows_with_a_refused_chain_name": sum(r["pred_name"] in set(refused) for r in srows),
                                "note": "the guard is lifted by the scorer's own context manager with the validated FREEZE.json (section 5 has read the weights of the TEST foods); no truth is involved in pricing a name"}
    # ------------------------------------------------------------------ items: price everything
    items, cache = [], {}
    with H.heldout_guards_lifted(fz_freeze):
        for r in srows:
            oid, t = r["object"], tr.get(r["object"])
            it = {"scene": r["scene"], "object": oid, "category": r["category"], "arm": r["arm"], "cap": r["cap"], "role": r["role"], "found": int(r["found"]),
                  "group": t["group"] if t else "OL", "family": t["family"] if t else r["category"], "mass_suspect": t["mass_suspect"] if t else None,
                  "true_name": r["true_name"], "pred_name": r["pred_name"], "pred_name_source": r["pred_name_source"], "exact": int(r["exact"]), "price": int(r["price"]),
                  "pred_kind": r["pred_kind"], "gate_used": r["gate_used"], "derive_ok": int(r["derive_ok"]), "nutrition_provenance": r["nutrition_provenance"],
                  "true_vol": K.num(r["true_volume_ml"]), "chain_vol": K.num(r["pred_volume_ml"]), "vol_ape_file": K.num(r["vol_ape"]), "chain_mass": K.num(r["pred_mass_g"]),
                  "chain_kcal": K.num(r["pred_kcal"]), "mass_true": t["mass_true"] if t else None, "kcal_true": t["kcal_true"] if t else None,
                  "c1_vol": c1[r["scene"]]["C1"] if r["arm"] in T0_ARMS and r["scene"] in c1 else None}
            it["c1_joined"] = int(it["c1_vol"] is not None) if r["arm"] in T0_ARMS else ""
            it["chain_vol_ape"] = 100.0 * abs(it["chain_vol"] / it["true_vol"] - 1.0) if it["chain_vol"] is not None and it["true_vol"] else None
            it["test_name_guard_refused_chain"] = int(r["pred_name"] in set(refused))
            if t is not None:
                for nm, name in (("chain", r["pred_name"]), ("true", r["true_name"])):
                    for vs in VOLS:
                        V = it["chain_vol"] if vs == "own" else it["c1_vol"]
                        if V is None or not (V > 0):
                            continue
                        key = (oid, name, V)
                        if key not in cache:
                            cache[key] = P.price_modes(name, V, table_for[oid])
                        res = cache[key]
                        for mo in MODES2:
                            it[f"f_{nm}_{vs}_{mo}_mass"], it[f"f_{nm}_{vs}_{mo}_kcal_e0"], it[f"f_{nm}_{vs}_{mo}_kcal_e1"] = res[mo]["mass_g"], res[mo]["kcal_e0"], res[mo]["kcal_e1"]
                        if vs == "own":
                            d = res["dsh"]
                            it[f"row_used_{nm}"], it[f"row_cat_{nm}"], it[f"kind_{nm}_fn"] = int(d["density_source"] == "row"), d["row_category"] or "", d["shipped_kind"]
                            it[f"kcal100_e0_{nm}"], it[f"kcal100_e0_src_{nm}"] = d["kcal100_e0"], d["kcal100_e0_source"]
                if r["gate_used"] == "carve" and it.get("f_chain_own_s_mass") is not None:
                    it["mass_s_equals_chain_mass"] = int(rel(it["f_chain_own_s_mass"], it["chain_mass"]) <= 1e-6)
            items.append(it)
    wt = [it for it in items if it["group"] != "OL"]
    gates["pricing"] = {"scored_rows": len(items), "rows_priced": len(wt), "open_licence_rows_not_priced": len(items) - len(wt), "prices_made": len(cache),
                        "chain_name_row_used_rows": sum(it.get("row_used_chain", 0) for it in wt), "true_name_row_used_rows": sum(it.get("row_used_true", 0) for it in wt),
                        "chain_name_row_used_by_group": dict(Counter(it["group"] for it in wt if it.get("row_used_chain"))),
                        "true_name_row_used_by_group": dict(Counter(it["group"] for it in wt if it.get("row_used_true"))),
                        "vol_ape_file_vs_recomputed_max_abs_diff": max(abs(it["vol_ape_file"] - it["chain_vol_ape"]) for it in items)}
    gates["pricing"]["pass"] = bool(gates["pricing"]["vol_ape_file_vs_recomputed_max_abs_diff"] < 1e-6 and gates["pricing"]["true_name_row_used_by_group"].get("G2", 0) == 0)
    rowstats = {}
    for arm in ARMS:
        a = [it for it in wt if it["arm"] == arm]
        used = [it for it in a if it.get("row_used_chain")]
        right = [it for it in used if P.norm_name(it["row_cat_chain"]) == P.norm_name(it["true_name"])]
        rowstats[arm] = {"weighed_items": len(a), "chain_name_has_a_row": len(used), "row_of_the_true_food": len(right), "row_of_another_food": len(used) - len(right),
                         "dev27_with_a_row": sum(1 for it in used if it["group"] == "DEV27"), "g2_with_a_row": sum(1 for it in used if it["group"] == "G2"),
                         "true_name_has_a_row": sum(it.get("row_used_true", 0) for it in a)}
    gates["row_use"] = rowstats
    # ------------------------------------------------------------------ gate: the frozen shipped pricing reproduces the chain's own mass
    fz = R.Frozen()
    M = fz.M
    T._frozen()["matching"].set_level(M.SETTINGS["matching"])

    def call(name, mv, env, fp=None, ht=None):
        d = {"name": name, "volume_envelope_ml": float(env), "mass_volume_ml": float(mv), "footprint_cm2": fp, "height_mm": ht}
        M._price(d)
        return d

    g_rows = [r for r in srows if r["derive_ok"] == "1" and r["nutrition_provenance"] == "table"]
    agree0 = agree1 = 0
    kc_agree = 0
    bad0 = []
    for r in g_rows:
        d0 = call(r["pred_name"], float(r["mass_volume_ml"]), float(r["volume_envelope_ml"]))
        ok0 = rel(d0["mass_g"], float(r["pred_mass_g"])) <= 1e-6
        agree0 += int(ok0)
        fp, ht = K.num(r["footprint_cm2"]), K.num(r["height_mm"])
        d1 = call(r["pred_name"], float(r["mass_volume_ml"]), float(r["volume_envelope_ml"]), fp, ht)
        ok1 = rel(d1["mass_g"], float(r["pred_mass_g"])) <= 1e-6
        agree1 += int(ok1)
        kc_agree += int(d1.get("kcal") is not None and rel(d1["kcal"], float(r["pred_kcal"])) <= 1e-6)
        if not ok0:
            bad0.append({"arm": r["arm"], "scene": r["scene"], "name": r["pred_name"], "kind": r["pred_kind"], "gate_used": r["gate_used"], "mass_rule": r["mass_rule"],
                         "chain_mass": float(r["pred_mass_g"]), "reprice_mass": d0["mass_g"], "agrees_with_footprint_and_height": bool(ok1)})
    other = [r for r in srows if r not in g_rows]
    gates["gate_reprice_chain_mass"] = {
        "what": "foodscan.main._price called with name = pred_name and mass volume = mass_volume_ml reproduces pred_mass_g to 1e-6 relative (rows with derive_ok 1 and a table-priced nutrition row)",
        "rows_in_gate": len(g_rows), "agree_no_footprint_height": agree0, "agree_with_footprint_and_height": agree1, "kcal_agree_with_footprint_and_height": kc_agree,
        "disagreeing_rows_no_footprint_height": len(bad0), "disagreeing_classes": {"by_kind": dict(Counter(b["kind"] for b in bad0)), "by_gate_used": dict(Counter(b["gate_used"] for b in bad0)),
                                                                                   "by_mass_rule": dict(Counter(b["mass_rule"] for b in bad0)),
                                                                                   "agree_once_footprint_and_height_are_given": sum(b["agrees_with_footprint_and_height"] for b in bad0)},
        "examples": bad0[:6],
        "rows_outside_the_gate": {"total": len(other), "derive_ok_0": sum(r["derive_ok"] != "1" for r in other), "generic_nutrition": sum(r["nutrition_provenance"] == "generic" for r in other),
                                  "llm_fallback": sum(r["nutrition_provenance"] == "llm_ingredients" for r in other), "crash_rows": sum(r["scene_status"] != "ok" or r["pred_mass_g"] == "" for r in srows),
                                  "generic_names": sorted({r["pred_name"] for r in other}), "arms_of_generic_rows": dict(Counter(r["arm"] for r in other))}}
    gates["gate_reprice_chain_mass"]["pass"] = None          # informational: agreement is reported, not forced
    carve = [it for it in wt if it["gate_used"] == "carve" and it["derive_ok"] == 1]
    s_eq = sum(it.get("mass_s_equals_chain_mass", 0) for it in carve)
    s_bad = [it for it in carve if not it.get("mass_s_equals_chain_mass", 0)]
    gates["gate_mode_s_equals_chain_on_carve_path"] = {"what": "the function in mode s, fed with the chain's name and the chain's reported volume, equals the chain's own mass on rows that took the carve path "
                                                     "(the shipped rule through the carve convention)", "rows": len(carve), "agree": s_eq, "disagree": len(s_bad),
                                                     "disagree_by_kind": dict(Counter(it["pred_kind"] for it in s_bad)), "disagree_by_name_exact": dict(Counter(it["exact"] for it in s_bad)),
                                                     "disagree_by_arm": dict(Counter(it["arm"] for it in s_bad)), "pass": None}
    # ------------------------------------------------------------------ cells and pairs
    cells, paired = [], []
    for gname, members in GROUPS:
        for line in LINES:
            for arm in ARMS:
                base = [it for it in wt if it["arm"] == arm and it["group"] in members and (line == "all_weighed" or not it["mass_suspect"])]
                for sub in SUBSETS:
                    cell_items = [it for it in base if in_subset(it, sub)]
                    if not cell_items:
                        continue
                    meta = {"group": gname, "line": line, "arm": arm, "subset": sub}
                    cells += K.cells_for_items(cell_items, SERIES, meta)
                    pids = ["P1", "P2"] + (["P3", "P4"] if arm in C1_PAIR_ARMS else [])
                    if sub != "exact":
                        pids += ["X1", "X2"]
                    if sub == "all" and arm in C1_PAIR_ARMS:
                        pids += ["X3", "X4"]
                    if sub in ("exact", "not_exact", "price_wrong", "all"):
                        paired += K.pairs_for_items(cell_items, [(p, PAIRS[p][0], PAIRS[p][1], PAIRS[p][2], PAIRS[p][3], PAIRS[p][4]) for p in pids], meta)
    gates["cells"] = {"cells": len(cells), "paired": len(paired)}
    # ------------------------------------------------------------------ write
    K.write_csv_full(K.OUT / "c_items.csv", items, ITEM_COLS)
    K.write_csv(K.OUT / "c_cells.csv", cells, ["group", "line", "arm", "subset", "series", "pred_col", "truth_col"] + K.CELL_COLS)
    K.write_csv(K.OUT / "c_paired.csv", paired, ["group", "line", "arm", "subset", "pair", "comparison", "quantity", "A_col", "B_col", "truth_col"] + K.PAIR_COLS)
    gates["seconds"] = round(time.time() - t0, 1)
    flags = {k: v["pass"] for k, v in gates.items() if isinstance(v, dict) and v.get("pass") is not None}
    gates["pass"] = bool(all(flags.values()))
    gates["pass_flags"] = flags
    K.update_gates("c", gates)
    import k6_c_tables as CT
    (K.OUT / "c_tables.md").write_text(CT.render(cells, paired, counts, gates, ARMS, T0_ARMS, GROUPS, LINES))
    print("part c gates:", flags, "all", gates["pass"], f"({gates['seconds']} s)")
    gr = gates["gate_reprice_chain_mass"]
    print("reprice gate rows", gr["rows_in_gate"], "agree", gr["agree_no_footprint_height"], "agree with fp/ht", gr["agree_with_footprint_and_height"], "kcal agree", gr["kcal_agree_with_footprint_and_height"])
    print("mode s equals chain on carve rows:", gates["gate_mode_s_equals_chain_on_carve_path"]["agree"], "of", gates["gate_mode_s_equals_chain_on_carve_path"]["rows"])
    print("guard-refused names:", refused)
    return 0 if gates["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
