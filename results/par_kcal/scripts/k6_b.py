#!/usr/bin/env python3
"""Stage K6, part (b), AFTER THE LOOK: the development table of section 3 with the five DEV scenes that MAIN restored after round 1.

Rows: MAIN's dev_arm_volumes.csv (46 round-1 DEV scenes, commit 2ed70548) and dev_added_arm_volumes.csv (the 5 restored DEV scenes, commit 77e7ce37), rung B, capture T0, masks gt (primary)
and sam (second), sensors ip and v3b, arms C1 (primary), C2 and R0.  Population: the weighed DEV objects that are pool meshes of split train or val (27: the 22 of stage K3 plus the five
restored ones), truth through the sanctioned loader (par_kcal_est.build_universe); the primary line leaves out the mass_suspect objects, the second line keeps all.  Every object is priced with
a table built without itself (as in stage K3).  Lines: the volume of C1, C2 and R0; mass and kcal (E0 and E1) by the function in modes dsh, d and s on C1, mode dsh on C2, mode s on R0 ("the
shipped rule on the shipped gate's volume"); paired: function dsh on C1 minus mode s on R0 (mass, kcal E0) and two extras.  Statistics: the scorer's own functions (par_kcal_heldout).
Gate: on the objects of stage K3 (20 primary, 22 with the two of suspect weight) the C1 / T0 cells in modes dsh, d and s equal results/par_kcal/k3/dev_cells.csv (blend, T0).

Run (from the worktree, through the wrapper):  run_py.sh script results/par_kcal/scripts/k6_b.py        (about 1 minute)
Writes results/par_kcal/k6/{b_items.csv, b_cells.csv, b_paired.csv, b_tables.md} and the part `b` of gates.json.
"""
import json
import math
import time
from collections import Counter

import k6_common as K
from eval import par_kcal_est as E
from eval import par_kcal_heldout as H
from eval import par_kcal_price as P
from eval import par_kcal_rows as R

ARM_CSVS = (K.SCRATCH / "dev_arm_volumes.csv", K.SCRATCH / "dev_added_arm_volumes.csv")
MASKS, SENSORS = ("gt", "sam"), ("ip", "v3b")
LINES = ("primary", "all_weighed", "k3_prim", "k3_incl")
LINE_TEXT = {"primary": "declared primary (no mass_suspect)", "all_weighed": "all weighed objects", "k3_prim": "the 20 primary objects of stage K3 (gate only)",
             "k3_incl": "the 22 objects of stage K3 with the two of suspect weight (gate only)"}
# series: (name, pred column, truth column, label)
SER = [("vol_C1", "vol_C1", "true_vol", "volume, C1 (owner's primary arm)"), ("vol_C2", "vol_C2", "true_vol", "volume, C2 (plane closing)"), ("vol_R0", "vol_R0", "true_vol", "volume, R0 (shipped gate)")]
for q, qt in (("mass", "mass_true"), ("kcal_e0", "kcal_true"), ("kcal_e1", "kcal_true")):
    for arm, mode, lab in (("C1", "dsh", "function dsh on C1"), ("C1", "d", "function d on C1"), ("C1", "s", "function s on C1"), ("C2", "dsh", "function dsh on C2"),
                           ("R0", "s", "the shipped rule on the shipped gate's volume (mode s on R0)")):
        SER.append((f"{q}_{arm}_{mode}", f"{q}_{arm}_{mode}", qt, f"{ {'mass': 'mass', 'kcal_e0': 'kcal E0', 'kcal_e1': 'kcal E1'}[q] }: {lab}"))
PAIRS = [("M1", "mass: function dsh on C1 minus mode s on R0 (the shipped rule on the shipped gate's volume)", "mass", "mass_C1_dsh", "mass_R0_s", "mass_true"),
         ("M2", "kcal E0: function dsh on C1 minus mode s on R0", "kcal_e0", "kcal_e0_C1_dsh", "kcal_e0_R0_s", "kcal_true"),
         ("X1", "extra, not in the brief: mass, mode s on C1 minus mode s on R0 (the volume arm alone)", "mass", "mass_C1_s", "mass_R0_s", "mass_true"),
         ("X2", "extra, not in the brief: kcal E0, mode s on C1 minus mode s on R0 (the volume arm alone)", "kcal_e0", "kcal_e0_C1_s", "kcal_e0_R0_s", "kcal_true"),
         ("X3", "extra, not in the brief: mass, mode dsh minus mode s on C1 (the measured rows alone)", "mass", "mass_C1_dsh", "mass_C1_s", "mass_true"),
         ("X4", "extra, not in the brief: kcal E0, mode dsh minus mode s on C1 (the measured rows alone)", "kcal_e0", "kcal_e0_C1_dsh", "kcal_e0_C1_s", "kcal_true")]
ITEM_COLS = (["scene", "object", "category", "family", "mass_suspect", "in_k3_prim", "in_k3_incl", "restored_scene", "masks", "sensor", "item_id", "item_name_row", "true_vol", "mass_true", "kcal_true"]
             + [s[1] for s in SER] + ["density_source_C1_dsh", "kind"])
K3_LINE = {"vol_C1": "vol", "mass_C1_dsh": "mass_dsh", "mass_C1_d": "mass_d", "mass_C1_s": "mass_s", "kcal_e0_C1_dsh": "kcal_e0_dsh", "kcal_e0_C1_d": "kcal_e0_d", "kcal_e0_C1_s": "kcal_e0_s",
           "kcal_e1_C1_dsh": "kcal_e1_dsh", "kcal_e1_C1_d": "kcal_e1_d", "kcal_e1_C1_s": "kcal_e1_s"}


def main() -> int:
    t0 = time.time()
    K.OUT.mkdir(parents=True, exist_ok=True)
    R.hermetic(None)
    u, objs = E.build_universe(verbose=False)
    prim = [o for o in objs if not o["mass_suspect"]]
    byid = {o["id"]: o for o in objs}
    for o in objs:
        o["group"] = "DEV"
    H.add_truth_side(objs)
    rows, files = [], {}
    for p in ARM_CSVS:
        rr = H.read_arm_file(p)
        files[p.name] = {"rows": len(rr), "sha256": K.sha256_file(p), "scenes": len({r["scene"] for r in rr})}
        for r in rr:
            r["_file"] = p.name
        rows += rr
    restored_scenes = {r["scene"] for r in rows if r["_file"] == "dev_added_arm_volumes.csv"}
    scene_of, cat_of = {}, {}
    for r in rows:
        scene_of.setdefault(r["object"], r["scene"])
        cat_of.setdefault(r["object"], r["category"])
    dev_ids = sorted(o for o in scene_of if o in byid)
    counts = Counter()
    sel = H.select_arm_rows(rows, "dev", {i: "DEV" for i in dev_ids}, set(), scene_of, cat_of, counts)
    gates = {"what": "part (b), after the look", "files": files}
    cat_bad = sum(H._text(byid[i]["category"]) != H._text(cat_of[i]) for i in dev_ids)
    n_added = sum(1 for g, r in sel if r["_file"] == "dev_added_arm_volumes.csv")
    gates["population"] = {"scenes_in_the_two_files": len({r["scene"] for r in rows}), "objects_in_universe_with_rows": len(dev_ids), "restored_scenes": len(restored_scenes),
                           "restored_objects_in_universe": sum(scene_of_o in dev_ids for scene_of_o in {r["object"] for r in rows if r["scene"] in restored_scenes}),
                           "mass_suspect_objects": sum(byid[i]["mass_suspect"] for i in dev_ids), "objects_without_kcal": sum(byid[i]["kcal100_own"] is None for i in dev_ids),
                           "rows_selected": len(sel), "rows_selected_from_restored_scenes": n_added, "row_counts": dict(counts), "category_spelling_differs_pool_vs_rows": int(cat_bad),
                           "pass": bool(len(dev_ids) == 27 and len(restored_scenes) == 5 and cat_bad == 0)}
    # ---- k3 object sets
    k3items = K.read_csv(K.RES / "k3" / "dev_items.csv")
    k3_prim = {r["object"] for r in k3items if r["in_mass_prim"] == "True"}
    k3_incl = {r["object"] for r in k3items if r["in_mass_incl_suspect"] == "True"}
    gates["population"]["k3_objects_primary"], gates["population"]["k3_objects_incl_suspect"] = len(k3_prim), len(k3_incl)
    gates["population"]["k3_objects_all_in_the_27"] = bool(k3_incl <= set(dev_ids))
    # ---- items: price every row with a table built without the object (modes dsh, d, s)
    table_for = {i: P.build_table(prim, exclude_ids=[i]) for i in dev_ids}
    gates["tables"] = {"tables_built_without_the_object": len(table_for), "object_absent_from_its_own_table": all(i not in table_for[i]["object_ids"] for i in dev_ids)}
    by_obj = {}
    for g, r in sel:
        by_obj.setdefault(r["object"], []).append((g, r))
    items = []
    for oid in dev_ids:
        per_mode = {m: H.h3_items(by_obj.get(oid, []), byid, m, table_for[oid], Counter()) for m in P.MODES}
        for k, it in enumerate(per_mode["dsh"]):
            o = byid[oid]
            w = {"scene": it["scene"], "object": oid, "category": it["category"], "family": it["family"], "mass_suspect": int(it["mass_suspect"]), "in_k3_prim": int(oid in k3_prim),
                 "in_k3_incl": int(oid in k3_incl), "restored_scene": int(it["scene"] in restored_scenes), "masks": it["masks"], "sensor": it["sensor"], "item_id": it["item_id"],
                 "true_vol": it["true_vol_ml"], "mass_true": it["mass_true"], "kcal_true": it["kcal_true"]}
            for arm in ("C1", "C2", "R0"):
                a = it["arms"][arm]
                w[f"vol_{arm}"] = a["vol"] if a else None
            for q, key in (("mass", "mass"), ("kcal_e0", "kcal_e0"), ("kcal_e1", "kcal_e1")):
                for arm, mode in (("C1", "dsh"), ("C1", "d"), ("C1", "s"), ("C2", "dsh"), ("R0", "s")):
                    a = per_mode[mode][k]["arms"][arm]
                    w[f"{q}_{arm}_{mode}"] = a[key] if a else None
            a = it["arms"]["C1"]
            w["density_source_C1_dsh"], w["kind"] = (a["density_source"], a["kind"]) if a else ("", "")
            w["item_name_row"] = next(r["item_name"] for g, r in by_obj[oid] if r["scene"] == it["scene"] and r["masks"] == it["masks"] and r["sensor"] == it["sensor"] and str(r["item_id"]) == str(it["item_id"]))
            items.append(w)
    items.sort(key=lambda w: (w["masks"], w["sensor"], w["scene"], str(w["item_id"])))
    gates["items"] = {"rows": len(items), "by_masks_sensor": dict(Counter(f"{w['masks']}|{w['sensor']}" for w in items)), "empty_arm_cells": {a: sum(w[f"vol_{a}"] is None for w in items) for a in ("C1", "C2", "R0")},
                      "C1_priced_from_a_row": sum(w["density_source_C1_dsh"] == "row" for w in items)}
    # ---- cells and pairs
    cells, paired = [], []
    for masks in MASKS:
        for sensor in SENSORS:
            for line in LINES:
                cell_items = [w for w in items if w["masks"] == masks and w["sensor"] == sensor and
                              (line == "all_weighed" or (line == "primary" and not w["mass_suspect"]) or (line == "k3_prim" and w["in_k3_prim"]) or (line == "k3_incl" and w["in_k3_incl"]))]
                if not cell_items:
                    continue
                meta = {"line": line, "masks": masks, "sensor": sensor}
                cells += K.cells_for_items(cell_items, [(s[0], s[1], s[2]) for s in SER], meta)
                if line in ("primary", "all_weighed"):
                    paired += K.pairs_for_items(cell_items, PAIRS, meta)
    # ---- gate against stage K3's cells (blend = C1, T0)
    k3c = K.read_csv(K.RES / "k3" / "dev_cells.csv")
    theirs = []
    for r in k3c:
        if r["capture"] == "T0" and r["path"] == "blend" and r["kind_group"] == "all" and r["population"] in ("mass_prim", "mass_incl_suspect"):
            r2 = dict(r)
            r2["n"], r2["n_fam"] = r["n_items"], r["n_families"]
            r2["key"] = f"{ 'k3_prim' if r['population'] == 'mass_prim' else 'k3_incl'}|{r['masks']}|{r['sensor']}|{r['line']}"
            theirs.append(r2)
    inv = {v: k for k, v in K3_LINE.items()}
    mine = []
    for c in cells:
        if c["line"] in ("k3_prim", "k3_incl") and c["series"] in K3_LINE:
            m = dict(c)
            m["key"] = f"{c['line']}|{c['masks']}|{c['sensor']}|{K3_LINE[c['series']]}"
            mine.append(m)
    fields = [s + x for s in K.STATS for x in ("", "_lo", "_hi")]
    gk = K.compare_rows(mine, theirs, ("key",), fields)
    gk["what"] = "C1 / T0 cells (modes dsh, d, s; volume, mass, kcal E0, kcal E1) on the objects of stage K3 equal results/par_kcal/k3/dev_cells.csv (blend, T0, kind all): points and interval ends"
    gk["k3_cells_in_file_for_these_populations"] = len(theirs)
    gates["gate_k3_cells"] = gk
    # ---- write
    K.write_csv_full(K.OUT / "b_items.csv", items, ITEM_COLS)
    K.write_csv(K.OUT / "b_cells.csv", cells, ["line", "masks", "sensor", "series", "pred_col", "truth_col"] + K.CELL_COLS)
    K.write_csv(K.OUT / "b_paired.csv", paired, ["line", "masks", "sensor", "pair", "comparison", "quantity", "A_col", "B_col", "truth_col"] + K.PAIR_COLS)
    gates["cells"] = {"cells": len(cells), "paired": len(paired)}
    gates["seconds"] = round(time.time() - t0, 1)
    gates["pass"] = bool(gates["population"]["pass"] and gates["tables"]["object_absent_from_its_own_table"] and gates["gate_k3_cells"]["pass"])
    K.update_gates("b", gates)
    import k6_b_tables as BT
    (K.OUT / "b_tables.md").write_text(BT.render(cells, paired, gates, items, SER, PAIRS, MASKS, SENSORS, LINES, LINE_TEXT))
    print("part b gates: population", gates["population"]["pass"], "k3 cells", gk["pass"], gk["compared"], "max diff", gk["max_scaled_diff"], "all", gates["pass"], f"({gates['seconds']} s)")
    print("population:", {k: v for k, v in gates["population"].items() if k != "row_counts"})
    return 0 if gates["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
