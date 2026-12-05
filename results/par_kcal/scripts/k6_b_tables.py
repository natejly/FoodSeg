#!/usr/bin/env python3
"""Stage K6, part (b): the markdown tables (imported by k6_b.py).  Every table title carries the words "after the look"."""
import k6_common as K

MASK_TEXT = {"gt": "ground-truth masks, the primary source", "sam": "the chain's SAM masks, the second source"}


def render(cells, paired, gates, items, SER, PAIRS, MASKS, SENSORS, LINES, LINE_TEXT):
    C = {(c["line"], c["masks"], c["sensor"], c["series"]): c for c in cells}
    PP = {(p["line"], p["masks"], p["sensor"], p["pair"]): p for p in paired}
    lab = {s[0]: s[3] for s in SER}
    L = ["# Part (b), after the look: the development table of section 3 with the five restored DEV scenes", "",
         "Every table of this file is AFTER THE LOOK: descriptive, computed after the held-out weights had been read by the scoring of section 5; nothing is tuned and nothing frozen is changed.  "
         "Rows: MAIN's `dev_arm_volumes.csv` (46 round-1 DEV scenes) and `dev_added_arm_volumes.csv` (the five DEV scenes restored after round 1: kiwi, mango, melons, onion, strawberry), rung B, "
         "capture T0, arms C1 (the owner's primary arm), C2 (plane closing) and R0 (the shipped gate).  Population: the weighed DEV objects that are pool meshes of split train or val (27), each priced "
         "with a table built without itself (as in stage K3); the volume is the arm's reported volume; the function is `par_kcal_price.price_modes` (modes dsh, d, s).  Mode s on R0 is the shipped "
         "rule on the shipped gate's volume.  Measures as section 0.4: APE = 100 |predicted / true - 1| in percent, signed = 100 (predicted / true - 1); intervals: 95 % percentile bootstrap over whole "
         "families (families by SPLIT_v2.json), 10000 resamples, numpy.random.default_rng(20261205), a fresh generator per cell, the draws of a cell shared by every line and both arms of a pair; a cell "
         "with fewer than 5 families is marked as not assessed.  Reading rule of amendment A3: a MASS table shows the line with all weighed objects and the declared primary line (no mass_suspect "
         "object), labelled; a KCAL table shows the declared primary line first and the all-objects line second.  kcal truth is the sheet kcal (FNDDS code times weight): every kcal figure is "
         "agreement with that table.", ""]
    L += ["## Table B0, after the look: the population", ""]
    po, it = gates["population"], gates["items"]
    objs = {}
    for w in items:
        objs.setdefault(w["object"], w)
    n_prim = sum(1 for w in objs.values() if not w["mass_suspect"])
    L += K.md_table(["what", "count"], [["weighed DEV objects, pool meshes of split train or val", len(objs)], ["of them declared primary (no mass_suspect)", n_prim],
                                         ["of them mass_suspect", len(objs) - n_prim], ["objects of stage K3 (primary / with the two of suspect weight)", f"{po['k3_objects_primary']} / {po['k3_objects_incl_suspect']}"],
                                         ["objects of the five restored scenes", sum(1 for w in objs.values() if w["restored_scene"])],
                                         ["families (all 27 / primary)", f"{len({w['family'] for w in objs.values()})} / {len({w['family'] for w in objs.values() if not w['mass_suspect']})}"],
                                         ["objects without a sheet kcal value", po["objects_without_kcal"]], ["item rows (all masks, sensors)", it["rows"]],
                                         ["item rows by masks and sensor", ", ".join(f"{k}: {v}" for k, v in sorted(it["by_masks_sensor"].items()))],
                                         ["item rows priced from a table row on C1 in mode dsh", it["C1_priced_from_a_row"]]])
    L += ["", "## Table B0b, after the look: the 27 objects", ""]
    rows = []
    for w in sorted(objs.values(), key=lambda w: (w["category"], w["object"])):
        rows.append([w["object"], w["category"], w["family"], "yes" if w["mass_suspect"] else "no", "yes" if w["restored_scene"] else "no", "yes" if w["in_k3_prim"] else ("suspect (K3)" if w["in_k3_incl"] else "no")])
    L += K.md_table(["object", "category", "family", "mass_suspect", "restored scene", "in the 20 of stage K3"], rows)
    n = 0
    for masks in MASKS:
        for sensor in SENSORS:
            n += 1
            L += ["", f"## Table B1.{n}, after the look: volume and mass, masks {masks} ({MASK_TEXT[masks]}), sensor {sensor}; both lines: all weighed objects and declared primary", ""]
            rows = []
            for s in [x[0] for x in SER if x[0].startswith("vol_") or x[0].startswith("mass_")]:
                for line in ("all_weighed", "primary"):
                    c = C.get((line, masks, sensor, s))
                    if c:
                        rows.append([lab[s], LINE_TEXT[line]] + K.stat_cells(c).split(" | "))
            L += K.md_table(["line", "population"] + K.STAT_HDR, rows)
            L += ["", f"## Table B2.{n}, after the look: kcal, masks {masks} ({MASK_TEXT[masks]}), sensor {sensor}; the declared primary line first, all weighed objects second", ""]
            rows = []
            for s in [x[0] for x in SER if x[0].startswith("kcal_")]:
                for line in ("primary", "all_weighed"):
                    c = C.get((line, masks, sensor, s))
                    if c:
                        rows.append([lab[s], LINE_TEXT[line]] + K.stat_cells(c).split(" | "))
            L += K.md_table(["line", "population"] + K.STAT_HDR, rows)
    n = 0
    for masks in MASKS:
        n += 1
        L += ["", f"## Table B3.{n}, after the look: paired, masks {masks} ({MASK_TEXT[masks]}); negative = the first has the lower error", "",
              "M1 / M2: the function in mode dsh on C1 minus mode s on R0 (the shipped rule on the shipped gate's volume), mass / kcal E0.  Extras, not in the brief: X1 / X2 = mode s on C1 minus mode s on "
              "R0 (the volume arm alone); X3 / X4 = mode dsh minus mode s on C1 (the measured rows alone).  Words as in stage K1.  Mass pairs: all weighed objects first, then declared primary; "
              "kcal pairs: declared primary first.", ""]
        rows = []
        for sensor in SENSORS:
            for pid, text, qty, *_ in PAIRS:
                for line in (("all_weighed", "primary") if qty == "mass" else ("primary", "all_weighed")):
                    p = PP.get((line, masks, sensor, pid))
                    if p:
                        rows.append([sensor, pid, {"mass": "mass", "kcal_e0": "kcal E0"}[qty], LINE_TEXT[line]] + K.pair_row_cells(p))
        L += K.md_table(["sensor", "pair", "quantity", "population"] + K.PAIR_HDR, rows)
    L += ["", "## Gate of part (b)", ""]
    g = gates["gate_k3_cells"]
    L.append(f"- population: {po['objects_in_universe_with_rows']} objects, {po['restored_scenes']} restored scenes, {po['rows_selected']} rows selected "
             f"({po['rows_selected_from_restored_scenes']} from the restored scenes), the objects of stage K3 all among the 27: {po['k3_objects_all_in_the_27']}, category spelling differs for "
             f"{po['category_spelling_differs_pool_vs_rows']} objects: {'PASS' if po['pass'] else 'FAIL'}.")
    L.append(f"- tables without the object: {gates['tables']['tables_built_without_the_object']} built, the object is absent from its own table: {gates['tables']['object_absent_from_its_own_table']}.")
    L.append(f"- the C1 / T0 cells of stage K3 (blend, T0, kind all; modes dsh, d, s; volume, mass, kcal E0, kcal E1; 20 and 22 objects): {g['compared']} cells compared, {g['n_not_in_file']} "
             f"not found, largest scaled difference {g['max_scaled_diff']:.1e}, exact mismatches {g['exact_mismatches']}: {'PASS' if g['pass'] else 'FAIL'}.")
    return "\n".join(L) + "\n"
