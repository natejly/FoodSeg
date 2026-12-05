#!/usr/bin/env python3
"""Stage K6, part (c): the markdown tables (imported by k6_c.py).  Every table title carries the words "after the look"."""
import k6_common as K
from eval import par_kcal_heldout as H

LINE_TEXT = {"all_weighed": "all weighed objects", "primary": "declared primary (no mass_suspect)"}
SUB_TEXT = {"exact": "chain name = true name", "not_exact": "chain name differs", "price_wrong": "name not at the price level"}
GROUP_TEXT = {"W46": "all 46 weighed development objects", "DEV27": "the 27 development objects (pool meshes of split train or val)", "G2": "the 19 held-out meshes of G2 (new foods)"}


def ci(c, k="median_ape"):
    return K.one(c, k) if c else ""


def pt(c, k="median_signed"):
    return K.f1(c[k]) if c else ""


def pct(k, n):
    return f"{k} of {n} ({K.f1(100.0 * k / n)} %)" if n else "0 of 0"


def chain_rows(C, group, line, arms, t0_arms):
    out = []
    for arm in arms:
        spec = [("chain as it runs", "chain|volume", "chain|mass", "chain|kcal"), ("function: chain's name, the arm's own volume", None, "f_chain_own_dsh_mass", "f_chain_own_dsh_kcal_e0"),
                ("function: true name, the arm's own volume", None, "f_true_own_dsh_mass", "f_true_own_dsh_kcal_e0")]
        if arm in t0_arms:
            spec += [("function: chain's name, owner's arm C1", "c1|volume", "f_chain_c1_dsh_mass", "f_chain_c1_dsh_kcal_e0"),
                     ("function: true name, owner's arm C1", None, "f_true_c1_dsh_mass", "f_true_c1_dsh_kcal_e0")]
        for label, sv, sm, sk in spec:
            cm, ck, cv = (C.get((group, line, arm, "all", s)) if s else None for s in (sm, sk, sv))
            out.append([arm, label, str(cm["n"]) if cm else "", K.nf(cm) if cm else "", ci(cv), ci(cm), pt(cm), str(ck["n"]) if ck else "", ci(ck), pt(ck)])
    return out


CHAIN_HEAD = ["arm", "line", "n obj", "n fam", "volume APE [95% CI]", "mass APE [95% CI]", "mass signed", "n kcal", "kcal E0 APE [95% CI]", "kcal E0 signed"]
MODE_HEAD = ["arm", "n obj", "n fam", "mass dsh APE [95% CI]", "mass s APE [95% CI]", "kcal E0 dsh APE [95% CI]", "kcal E0 s APE [95% CI]", "kcal E1 dsh APE [95% CI]", "kcal E1 s APE [95% CI]"]
SPLIT_HEAD = ["arm", "subset", "n obj", "n fam", "chain mass APE [95% CI]", "chain mass signed", "function (chain's name) mass APE [95% CI]", "function (true name) mass APE [95% CI]",
              "chain kcal APE [95% CI]", "chain kcal signed", "function (chain's name) kcal E0 APE [95% CI]", "function (true name) kcal E0 APE [95% CI]"]
PAIR_HEAD = ["arm", "pair"] + K.PAIR_HDR


def render(cells, paired, counts, gates, ARMS, T0_ARMS, GROUPS, LINES):
    C = {(c["group"], c["line"], c["arm"], c["subset"], c["series"]): c for c in cells}
    PP = {(p["group"], p["line"], p["arm"], p["subset"], p["pair"]): p for p in paired}
    L = ["# Part (c), after the look: the pipeline as it runs on the 51 DEV scenes", "",
         "Every table of this file is AFTER THE LOOK: descriptive, computed after the held-out weights of G2 had been read by the scoring of section 5, nothing tuned, nothing frozen changed.  "
         "Rows: MAIN's reference-arm table of the chain (`results/mf3d/arms/dev_items_for_par.csv`: the chain's own name, reported volume, mass and kcal per item; no truth).  Arms: BASE and CAP "
         "(the shipped chain at capture T0 and T2), SEG and FROZEN1 (the segmentation changes of MAIN at T0 and T2), NAM8 (T2, 8B names), GTM_T0 and GTM_T2 (ground-truth masks and names), "
         "ORN_T0 and ORN_T2 (oracle names).  Truth joined by `object`: the 27 weighed development objects and the 19 held-out meshes of group G2 (46 weighed objects, W46); the 5 open-licence "
         "objects have no weight and enter only the name counts.  Measures as section 0.4: APE = 100 |predicted / true - 1| in percent, signed = 100 (predicted / true - 1); intervals: 95 % "
         "percentile bootstrap over whole families (families by SPLIT_v2.json), 10000 resamples, numpy.random.default_rng(20261205), a fresh generator per cell, the draws of a cell shared by "
         "every line and both arms of a pair; a cell with fewer than 5 families is marked as not assessed.  Reading rule of amendment A3: mass is read on the line with all weighed objects "
         "and on the declared primary line (no mass_suspect object); a kcal line keeps the declared restriction first and shows the all-objects line second.  kcal truth is the sheet kcal "
         "(FNDDS code times weight): every kcal figure is agreement with that table.", "",
         "The frozen function = `par_kcal_price.price_modes` (mode dsh unless stated, mode s = the shipped rule), fed with a name and a volume.  A development object is priced with a table built "
         "without itself (as in stage K3); a held-out (G2) object with the frozen table; a name without a row is priced by the shipped rule.  `own volume` = the chain's reported volume of "
         "that arm; `owner's arm C1` = the owner's primary arm at T0 of the same scene (masks sam, sensor ip, rung B), joined for all 51 scenes.  No arm missed an item (every arm found 51 of 51), "
         "so the second line in which a missed item counts as 100 % equals the first and is not printed.", ""]
    L += ["## Table C0, after the look: counts of the reference arms (51 scenes; names only, no weight)", ""]
    rows = []
    for arm in ARMS:
        c = counts[arm]
        rows.append([arm, c["cap"], c["scenes"], c["found"], c["missed"], c["extras"], pct(c["exact"], c["found"]), pct(c["price"], c["found"]), pct(c["exact_w46"], c["n_w46"]),
                     pct(c["price_w46"], c["n_w46"]), pct(c["exact_DEV27"], c["n_DEV27"]), pct(c["exact_G2"], c["n_G2"]),
                     ", ".join(f"{k} {v}" for k, v in sorted(c["gate_used"].items()))])
    L += K.md_table(["arm", "capture", "scenes", "items found", "items missed", "extras", "exact (51)", "price level (51)", "exact (46 weighed)", "price level (46 weighed)",
                     "exact (27 dev)", "exact (19 G2)", "gate path of the chain"], rows)
    L += ["", "exact = the chain's name equals the true name after normalisation; price level = the names are equal, match the same nutrition-table row, or kcal per g and density of the two names agree "
          "within 15 % (a function of the two names and the tables; no weight).  extras = chain items matched to no ground-truth item.", ""]
    L += ["## Table C0b, after the look: how the function priced the name (a measured table row or the shipped rule), weighed items", ""]
    rows = []
    for arm in ARMS:
        r = gates["row_use"][arm]
        rows.append([arm, r["weighed_items"], r["chain_name_has_a_row"], r["row_of_the_true_food"], r["row_of_another_food"], r["dev27_with_a_row"], r["g2_with_a_row"], r["true_name_has_a_row"]])
    L += K.md_table(["arm", "weighed items", "chain's name has a table row", "row of the true food", "row of another food", "of them development objects", "of them held-out (G2)",
                     "true name has a row"], rows)
    L += ["", "A development object is priced with a table built without itself, so its true name finds the row of its category when the category has other objects; a held-out (G2) food has "
          "no row of its own, so any row its chain name finds is the row of another food.  A name with no row is priced by the shipped rule.  Per item: `c_items.csv` (columns row_used_chain, "
          "row_cat_chain, row_used_true, row_cat_true).", ""]
    n_tab = 0
    for gname, _ in GROUPS:
        for line in LINES:
            n_tab += 1
            L += [f"## Table C1.{n_tab}, after the look: the chain as it runs and the frozen function, {GROUP_TEXT[gname]}, line: {LINE_TEXT[line]}", "",
                  "Mass and volume on the objects of the line; kcal on those with a sheet kcal value.  function = mode dsh.", ""]
            L += K.md_table(CHAIN_HEAD, chain_rows(C, gname, line, ARMS, T0_ARMS))
            L.append("")
    n_tab = 0
    for gname, _ in GROUPS[:1]:
        for line in LINES:
            n_tab += 1
            L += [f"## Table C2.{n_tab}, after the look: the function with the chain's name on the arm's own volume, modes dsh and s, kcal E0 and E1, {GROUP_TEXT[gname]}, line: {LINE_TEXT[line]}", ""]
            rows = []
            for arm in ARMS:
                def g(s):
                    return C.get((gname, line, arm, "all", s))
                cm = g("f_chain_own_dsh_mass")
                rows.append([arm, str(cm["n"]), K.nf(cm)] + [ci(g(f"f_chain_own_{mo}_{q}")) for q, mo in (("mass", "dsh"), ("mass", "s"), ("kcal_e0", "dsh"), ("kcal_e0", "s"), ("kcal_e1", "dsh"), ("kcal_e1", "s"))])
            L += K.md_table(MODE_HEAD, rows)
            L += ["", f"The same on the owner's arm C1 (arms that read T0), {GROUP_TEXT[gname]}, line: {LINE_TEXT[line]}", ""]
            rows = []
            for arm in T0_ARMS:
                def g(s):
                    return C.get((gname, line, arm, "all", s))
                cm = g("f_chain_c1_dsh_mass")
                rows.append([arm, str(cm["n"]), K.nf(cm)] + [ci(g(f"f_chain_c1_{mo}_{q}")) for q, mo in (("mass", "dsh"), ("mass", "s"), ("kcal_e0", "dsh"), ("kcal_e0", "s"), ("kcal_e1", "dsh"), ("kcal_e1", "s"))])
            L += K.md_table(MODE_HEAD, rows)
            L.append("")
    n_tab = 0
    for gname, _ in GROUPS:
        for line in LINES:
            n_tab += 1
            L += [f"## Table C3.{n_tab}, after the look: paired, the function minus the chain as it runs (negative = the function has the lower error), {GROUP_TEXT[gname]}, line: {LINE_TEXT[line]}", "",
                  "P1 / P2: chain name, the arm's own volume, mass / kcal E0.  P3 / P4: chain name, owner's arm C1 (arms BASE and SEG).  Extras, not in the brief: X1 / X2 = function with the TRUE name minus "
                  "function with the chain's name on the own volume (the cost of the name); X3 / X4 = function on C1 minus function on the own volume (the volume arm alone).  Words as in stage K1.", ""]
            rows = []
            for arm in ARMS:
                for pid in ("P1", "P2", "P3", "P4", "X1", "X2", "X3", "X4"):
                    p = PP.get((gname, line, arm, "all", pid))
                    if p:
                        rows.append([arm, pid] + K.pair_row_cells(p))
            L += K.md_table(PAIR_HEAD, rows)
            L.append("")
    n_tab = 0
    for gname, _ in GROUPS[:1]:
        for line in LINES:
            n_tab += 1
            L += [f"## Table C4.{n_tab}, after the look: errors split by whether the chain's name is exact, {GROUP_TEXT[gname]}, line: {LINE_TEXT[line]}", "",
                  "function = mode dsh on the arm's own volume.  `name not at the price level` is the part of the not exact items whose name has a different price (price 0).", ""]
            rows = []
            for arm in ARMS:
                for sub in ("exact", "not_exact", "price_wrong"):
                    def g(s):
                        return C.get((gname, line, arm, sub, s))
                    cm = g("chain|mass")
                    if not cm:
                        continue
                    rows.append([arm, SUB_TEXT[sub], str(cm["n"]), K.nf(cm), ci(cm), pt(cm), ci(g("f_chain_own_dsh_mass")), ci(g("f_true_own_dsh_mass")), ci(g("chain|kcal")), pt(g("chain|kcal")),
                                 ci(g("f_chain_own_dsh_kcal_e0")), ci(g("f_true_own_dsh_kcal_e0"))])
            L += K.md_table(SPLIT_HEAD, rows)
            L += ["", f"Paired inside the subsets, {GROUP_TEXT[gname]}, line: {LINE_TEXT[line]}: P1 / P2 (function with the chain's name minus the chain) and X1 / X2 (function with the true name minus function with "
                      "the chain's name; extra).", ""]
            rows = []
            for arm in ARMS:
                for sub in ("exact", "not_exact", "price_wrong"):
                    for pid in ("P1", "P2", "X1", "X2"):
                        p = PP.get((gname, line, arm, sub, pid))
                        if p:
                            rows.append([arm, SUB_TEXT[sub], pid] + K.pair_row_cells(p))
            L += K.md_table(["arm", "subset", "pair"] + K.PAIR_HDR, rows)
            L.append("")
    L += ["## Gate of part (c)", ""]
    g = gates
    tj, cj, rp, ms = g["truth_join"], g["c1_join"], g["gate_reprice_chain_mass"], g["gate_mode_s_equals_chain_on_carve_path"]
    L.append(f"- truth join: {tj['scenes']} scenes, {tj['dev27']} development objects, {tj['g2']} held-out objects of G2, {tj['open_licence_counted_only']} open-licence objects counted only; "
             f"{tj['rows_true_name_differs_from_pool_name_after_normalisation']} rows whose true name differs from the pool name; largest relative difference of the true volume against the pool "
             f"{tj['max_rel_diff_true_volume_vs_pool']:.1e}: {'PASS' if tj['pass'] else 'FAIL'}.")
    L.append(f"- tables: {g['tables']['tables_built_without_the_object']} tables built without the object; the object is absent from its own table: {g['tables']['object_absent_from_its_own_table']}; "
             f"G2 objects in the frozen table: {g['tables']['g2_ids_in_frozen_table']}: {'PASS' if g['tables']['pass'] else 'FAIL'}.")
    L.append(f"- owner's arm C1 joined for {cj['joined']} of {cj['scenes']} scenes (not joined: {len(cj['could_not_be_joined'])}); largest relative difference of the true volume between the arm files "
             f"and the reference-arm table {cj['max_rel_diff_true_volume_arm_file_vs_items']:.1e}: {'PASS' if cj['pass'] else 'FAIL'}.")
    L.append(f"- no missed item: {g['no_missed_item']['missed_items_in_all_arms']} missed items in all arms: {'PASS' if g['no_missed_item']['pass'] else 'FAIL'}.")
    L.append(f"- pricing: {g['pricing']['rows_priced']} weighed rows priced, {g['pricing']['open_licence_rows_not_priced']} open-licence rows not priced; chain's name found a table row in "
             f"{g['pricing']['chain_name_row_used_rows']} rows ({g['pricing']['chain_name_row_used_by_group']}); the true name found a row in {g['pricing']['true_name_row_used_rows']} rows "
             f"({g['pricing']['true_name_row_used_by_group']}); the file's vol_ape equals the recomputed one to {g['pricing']['vol_ape_file_vs_recomputed_max_abs_diff']:.1e}: "
             f"{'PASS' if g['pricing']['pass'] else 'FAIL'}.")
    L.append(f"- re-pricing the chain's own mass by the frozen shipped call (name = pred_name, mass volume = mass_volume_ml; rows with derive_ok 1 and a table-priced nutrition row): {rp['agree_no_footprint_height']} "
             f"of {rp['rows_in_gate']} rows agree to 1e-6 relative; with the row's footprint and height also passed, {rp['agree_with_footprint_and_height']} agree "
             f"(not forced; informational).  Rows outside the gate: {rp['rows_outside_the_gate']['total']} (generic nutrition {rp['rows_outside_the_gate']['generic_nutrition']}, LLM fallback "
             f"{rp['rows_outside_the_gate']['llm_fallback']}, crash rows {rp['rows_outside_the_gate']['crash_rows']}, derive_ok 0 {rp['rows_outside_the_gate']['derive_ok_0']}).")
    L.append(f"- the function in mode s fed with the chain's name and reported volume equals the chain's own mass on {ms['agree']} of {ms['rows']} carve-path rows to 1e-6 relative "
             f"(not forced; informational).")
    return "\n".join(L) + "\n"
