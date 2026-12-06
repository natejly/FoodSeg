"""Stage K7b: the markdown tables of results/par_kcal/k7/tables_b.md (imported by k7_run_b.py).  Every table title carries the words "version 2, after the look".

Table ids (the builder of section 8 copies each block verbatim): N1, N2 (names, from b_names_tables.md), L0 (rows used), L1a / L1b / L1c (the pipeline as it runs), L2a / L2b / L2c
(paired lines), B1 / B2 (the development table of section 6.3 on 46 objects), R1 (ranges).
"""
import json
from pathlib import Path

import k7_common_b as C
from k7_common_b import K

TITLE = "version 2, after the look"
VAR_TEXT = {"V1L": "V1L = version 1, table without the scored object (= V1F of section 6)", "V2La": "V2La = V2Lac = version 2, table without the scored object, steps in force (a)",
            "V2Lc": "extra, not in force: V2Lc = version 2 with steps (a) + (c)"}
NM_TEXT = {("chain", "own"): "chain's name, the arm's own volume", ("chain", "c1"): "chain's name, owner's arm C1", ("true", "c1"): "true name, owner's arm C1"}


def ci(c, k="median_ape"):
    return K.one(c, k) if c else ""


def pt(c, k="median_signed"):
    return K.f1(c[k]) if c else ""


def names_blocks():
    """The blocks of b_names_tables.md that are tables (N1, N2)."""
    text = (C.OUT / "b_names_tables.md").read_text()
    out = []
    for blk in text.split("\n## ")[0:3]:
        blk = blk if blk.startswith("## ") else "## " + blk
        out.append(blk.rstrip("\n"))
    return out[:2]


def fkey(var, nm, vs, q):
    return f"f_{var}_{nm}_{vs}_{q}"


def render(ctx, items, cells, paired, ru, b2_items, b2_cells, b2_paired, ranges, gates) -> str:
    CE = {(c["group"], c["line"], c["arm"], c["series"]): c for c in cells}
    PA = {(p["group"], p["line"], p["arm"], p["pair"]): p for p in paired}
    rule = json.loads((C.OUT / "b_names_rule.json").read_text())
    force = ", ".join(rule["steps_in_force"])
    L = ["# Version 2, after the look: names, the pipeline as it runs, the development table with 46 objects and the ranges (stage K7b)", "",
         "Every table of this file is a development figure of version 2, after the look: computed after the weights of the 59 objects of G1, G2 and G3 had been read, with tables that "
         "contain those objects. Nothing is held out. Measures as section 0.4: APE = 100 |predicted / true - 1| in percent, signed = 100 (predicted / true - 1); intervals: 95 % percentile "
         "bootstrap over whole families (the cluster labels of section 6), 10000 resamples, numpy.random.default_rng(20261205), a fresh generator per cell, the draws of a cell shared by every "
         "line and both arms of a pair; a cell with fewer than 5 families is marked as not assessed.", ""]
    for b in names_blocks():
        L += b.split("\n") + [""]
    # ------------------------------------------------------------------ L0: rows used
    RU = {(r["variant"], r["arm"], r["group"], r["name"]): r for r in ru}
    L += [f"## Table L0 ({TITLE}): how the function priced the name of the 46 weighed items, by a table row or by the shipped rule", "",
          "Tables built without the scored object. V1L = version 1 (36 rows), V2La = version 2, steps in force (a). `row of the true food` = the row of the item's own category; `row of another "
          "food` = the chain named another food that has a row. Per item: `b_items.csv` (columns row_V1L_chain, row_V2La_chain, row_V1L_true, row_V2La_true).", ""]
    rows = []
    for arm in C.ARMS:
        a, b = RU[("V1L", arm, "W46", "chain")], RU[("V2La", arm, "W46", "chain")]
        ta, tb = RU[("V1L", arm, "W46", "true")], RU[("V2La", arm, "W46", "true")]
        rows.append([arm, a["items"], f"{a['with_a_row']} / {b['with_a_row']}", f"{a['row_of_the_true_food']} / {b['row_of_the_true_food']}", f"{a['row_of_another_food']} / {b['row_of_another_food']}",
                     f"{ta['with_a_row']} / {tb['with_a_row']}"])
    L += K.md_table(["arm", "weighed items", "chain's name has a row (V1L / V2La)", "row of the true food (V1L / V2La)", "row of another food (V1L / V2La)", "true name has a row (V1L / V2La)"], rows)
    L.append("")
    # ------------------------------------------------------------------ L1: the pipeline as it runs
    def chain_rows(group, line, with_kcal=True):
        out = []
        for arm in C.ARMS:
            spec = [("the pipeline as it runs", "pipeline|mass", "pipeline|kcal", None)]
            for var in ("V1L", "V2La", "V2Lc"):
                spec.append((f"{'extra V2Lc (not in force)' if var == 'V2Lc' else var}: {NM_TEXT[('chain', 'own')]}", fkey(var, "chain", "own", "mass"), fkey(var, "chain", "own", "kcal_e0"),
                             fkey(var, "chain", "own", "kcal_e1")))
            if arm in C.T0_ARMS:
                for nm in ("chain", "true"):
                    for var in ("V1L", "V2La"):
                        spec.append((f"{var}: {NM_TEXT[(nm, 'c1')]}", fkey(var, nm, "c1", "mass"), fkey(var, nm, "c1", "kcal_e0"), fkey(var, nm, "c1", "kcal_e1")))
            for label, sm, sk, se in spec:
                cm, ck, ce = CE.get((group, line, arm, sm)), CE.get((group, line, arm, sk)), CE.get((group, line, arm, se)) if se else None
                if cm is None:
                    continue
                row = [arm, label, str(cm["n"]), K.nf(cm), ci(cm), pt(cm)]
                if with_kcal:
                    row += [str(ck["n"]) if ck else "", ci(ck), pt(ck), ci(ce) if ce else ""]
                out.append(row)
        return out

    head_k = ["arm", "line", "n obj", "n fam", "mass APE [95% CI]", "mass signed", "n kcal", "kcal E0 APE [95% CI]", "kcal E0 signed", "kcal E1 APE [95% CI]"]
    L += [f"## Table L1a ({TITLE}): the pipeline as it runs and the function with version 1 and version 2, {C.GROUP_TEXT['W46']}, line: {C.LINE_TEXT['primary']}", "",
          f"Mass and kcal on the declared line. {VAR_TEXT['V1L']}; {VAR_TEXT['V2La']} (the steps in force are {force}; no alias is given, so only step (a) acts); {VAR_TEXT['V2Lc']}. "
          "`owner's arm C1` = the owner's primary arm at T0 of the same scene (arms that read T0 only). kcal E0 primary, E1 secondary.", ""]
    L += K.md_table(head_k, chain_rows("W46", "primary"))
    L.append("")
    L += [f"## Table L1b ({TITLE}): the same on all weighed objects, mass only, {C.GROUP_TEXT['W46']}, line: {C.LINE_TEXT['all_weighed']}", "",
          "Mass on all 46 weighed objects (the reading rule of amendment A3: mass is read on this line next to the declared line).", ""]
    L += K.md_table(["arm", "line", "n obj", "n fam", "mass APE [95% CI]", "mass signed"], chain_rows("W46", "all_weighed", with_kcal=False))
    L.append("")
    # L1c: split by group
    L += [f"## Table L1c ({TITLE}): the mass lines split into the 27 development objects and the 19 held-out meshes of G2, arms BASE and FROZEN1", "",
          "For version 1 the 19 meshes of G2 are new foods (no row, the shipped rule); for version 2 they are seen foods (leave-one-object-out rows). Mass APE with the interval, on all weighed "
          "objects and on the declared line; kcal E0 on the declared line.", ""]
    rows = []
    for arm in ("BASE", "FROZEN1"):
        for group in ("DEV27", "G2"):
            spec = [("the pipeline as it runs", "pipeline|mass", "pipeline|kcal"), (f"V1L: {NM_TEXT[('chain', 'own')]}", fkey("V1L", "chain", "own", "mass"), fkey("V1L", "chain", "own", "kcal_e0")),
                    (f"V2La: {NM_TEXT[('chain', 'own')]}", fkey("V2La", "chain", "own", "mass"), fkey("V2La", "chain", "own", "kcal_e0"))]
            if arm == "BASE":
                spec += [(f"V1L: {NM_TEXT[('true', 'c1')]}", fkey("V1L", "true", "c1", "mass"), fkey("V1L", "true", "c1", "kcal_e0")),
                         (f"V2La: {NM_TEXT[('true', 'c1')]}", fkey("V2La", "true", "c1", "mass"), fkey("V2La", "true", "c1", "kcal_e0"))]
            for label, sm, sk in spec:
                a, p, k_ = CE.get((group, "all_weighed", arm, sm)), CE.get((group, "primary", arm, sm)), CE.get((group, "primary", arm, sk))
                if a is None:
                    continue
                rows.append([arm, group, label, f"{a['n']} / {K.nf(a)}", ci(a), f"{p['n']} / {K.nf(p)}" if p else "", ci(p), f"{k_['n']}" if k_ else "", ci(k_)])
    L += K.md_table(["arm", "group", "line", "n obj / n fam (all weighed)", "mass APE all weighed [95% CI]", "n obj / n fam (declared)", "mass APE declared [95% CI]", "n kcal", "kcal E0 APE declared [95% CI]"], rows)
    L.append("")

    # ------------------------------------------------------------------ L2: paired lines
    def pair_rows(group, line, pids_q, qs):
        out = []
        for arm in C.ARMS:
            for nm, vs in (("chain", "own"), ("chain", "c1"), ("true", "c1")):
                for q in qs:
                    for pre, text in pids_q:
                        p = PA.get((group, line, arm, f"{pre}|{nm}|{vs}|{q}"))
                        if p:
                            out.append([arm, NM_TEXT[(nm, vs)], {"mass": "mass", "kcal_e0": "kcal E0", "kcal_e1": "kcal E1"}[q], text] + K.pair_row_cells(p))
        return out

    ph = ["arm", "series", "measure", "pair A minus B"] + K.PAIR_HDR
    a_pairs = (("PA", "V2Lac minus V1L"), ("PB", "V2Lac minus the pipeline as it runs"))
    L += [f"## Table L2a ({TITLE}): paired, version 2 minus version 1 and version 2 minus the pipeline as it runs, {C.GROUP_TEXT['W46']}, line: {C.LINE_TEXT['primary']}", "",
          "A minus B on the items where both are valid, the same family draws for both; a negative difference means version 2 (or the function) has the lower error. V2Lac = the steps in force "
          f"({force}); with no alias given and step (c) out it is the same number as V2La. Mass and kcal E0 (the E1 pairs are in `b_paired.csv`). Words as in stage K1.", ""]
    L += K.md_table(ph, pair_rows("W46", "primary", a_pairs, ("mass", "kcal_e0")))
    L.append("")
    L += [f"## Table L2b ({TITLE}): the same pairs on all weighed objects, mass only, {C.GROUP_TEXT['W46']}, line: {C.LINE_TEXT['all_weighed']}", ""]
    L += K.md_table(ph, pair_rows("W46", "all_weighed", a_pairs, ("mass",)))
    L.append("")
    L += [f"## Table L2c ({TITLE}): extra, what step (c) would have done: V2Lc (steps (a) + (c), not in force) minus V2La, {C.GROUP_TEXT['W46']}, line: {C.LINE_TEXT['primary']}", "",
          "Not part of the frozen version; shown because the rule of the freeze text removed step (c) and the reader may ask what it cost or gained on the pipeline's own names.", ""]
    L += K.md_table(ph, pair_rows("W46", "primary", (("PC", "V2Lc minus V2La"),), ("mass", "kcal_e0")))
    L.append("")

    # ------------------------------------------------------------------ B1, B2: the development table of 6.3 on 46 objects
    BC = {(c["group"], c["line"], c["masks"], c["sensor"], c["series"]): c for c in b2_cells}
    BP = {(p["group"], p["line"], p["masks"], p["sensor"], p["pair"]): p for p in b2_paired}
    LAB = [("vol_C1", "volume, C1 (owner's primary arm)"), ("vol_R0", "volume, R0 (shipped gate)"), ("mass_C1_dsh", "mass: V1L, function dsh on C1"), ("mass_C1_dsh_V2La", "mass: V2La, function dsh on C1"),
           ("mass_R0_s", "mass: the shipped rule on the shipped gate's volume (mode s on R0)"), ("kcal_e0_C1_dsh", "kcal E0: V1L, function dsh on C1"), ("kcal_e0_C1_dsh_V2La", "kcal E0: V2La, function dsh on C1"),
           ("kcal_e0_R0_s", "kcal E0: the shipped rule on R0"), ("kcal_e1_C1_dsh", "kcal E1: V1L, function dsh on C1"), ("kcal_e1_C1_dsh_V2La", "kcal E1: V2La, function dsh on C1")]
    L += [f"## Table B1 ({TITLE}): the development table of section 6.3 with all 46 weighed objects, arm C1 at T0, ground-truth masks, true names, {C.GROUP_TEXT['W46']}", "",
          "Each object is priced with a table built without itself (V1L: version 1; V2La: version 2). The shipped rule on the shipped gate's volume is mode s on arm R0. `declared` = no mass_suspect object; "
          "`all` = all weighed objects. The same lines with the sam masks and for the 27 and 19 objects separately are in `b2_cells.csv`.", ""]
    rows = []
    for sensor in ("ip", "v3b"):
        for line in ("primary", "all_weighed"):
            for s, lab in LAB:
                c = BC.get(("W46", line, "gt", sensor, s))
                if c:
                    rows.append([sensor, "declared" if line == "primary" else "all", lab, K.stat_cells(c)])
    L += K.md_table(["sensor", "line", "series"] + K.STAT_HDR, rows)
    L.append("")
    L += [f"## Table B2 ({TITLE}): paired lines of the development table with 46 objects, arm C1 at T0, ground-truth masks, {C.GROUP_TEXT['W46']}", "",
          "B1 = V2La minus V1L (function dsh on C1); B2 = V1L (dsh on C1) minus the shipped rule on the shipped gate's volume; B3 = V2La (dsh on C1) minus the shipped rule on the shipped gate's volume. "
          "A negative difference means the first has the lower error. Words as in stage K1.", ""]
    rows = []
    for sensor in ("ip", "v3b"):
        for line in ("primary", "all_weighed"):
            for pre, text in (("B1", "V2La minus V1L, dsh on C1"), ("B2", "V1L dsh on C1 minus the shipped rule on R0"), ("B3", "V2La dsh on C1 minus the shipped rule on R0")):
                for q in ("mass", "kcal_e0", "kcal_e1"):
                    p = BP.get(("W46", line, "gt", sensor, f"{pre}|{q}"))
                    if p:
                        rows.append([sensor, "declared" if line == "primary" else "all", pre, {"mass": "mass", "kcal_e0": "kcal E0", "kcal_e1": "kcal E1"}[q], text] + K.pair_row_cells(p))
    L += K.md_table(["sensor", "line", "pair", "measure", "A minus B"] + K.PAIR_HDR, rows)
    L.append("")
    # ------------------------------------------------------------------ R1: ranges
    RG = {(r["group"], r["line"], r["version"], r["sensor"], r["quantity"]): r for r in ranges}
    L += [f"## Table R1 ({TITLE}): the share of the weighed objects whose true value lies inside the 80 % range, arm C1 at T0, ground-truth masks, {C.GROUP_TEXT['W46']}", "",
          "The range of a value v is [v exp(-h), v exp(h)] with h the convolved half-width: the volume log-errors of the DEV items of the same arm, sensor and mask source (the file of version 1) "
          "combined with the residuals of the stage (version 1: `frozen/halfwidths.json`; version 2: `v2_candidate/halfwidths.json`), the half-width of the density source of the item (row or shipped "
          "rule). Each object is priced with a table built without itself. Interval: family bootstrap. These are development figures; no held-out check of the ranges of version 2 exists.", ""]
    rows = []

    def sh(r):
        return f"{r['n_covered']} of {r['n']} ({K.f1(100 * r['share'])} % [{K.f1(100 * r['ci_lo'])}, {K.f1(100 * r['ci_hi'])}])" if r else ""

    for line in ("all_weighed", "primary"):
        for sensor in ("ip", "v3b"):
            for q in ("mass", "kcal_e0", "kcal_e1"):
                a, b = RG.get(("W46", line, "V1L", sensor, q)), RG.get(("W46", line, "V2La", sensor, q))
                if a and b:
                    rows.append(["declared" if line == "primary" else "all", sensor, {"mass": "mass", "kcal_e0": "kcal E0", "kcal_e1": "kcal E1"}[q], a["n"], a["n_fam"], sh(a), sh(b),
                                 f"{a['n_row_source']} / {a['n_shipped_source']}", f"{b['n_row_source']} / {b['n_shipped_source']}"])
    L += K.md_table(["line", "sensor", "measure", "n obj", "n fam", "version 1 (V1L): inside the 80 % range", "version 2 (V2La): inside the 80 % range", "V1L: row / shipped rule", "V2La: row / shipped rule"], rows)
    L.append("")
    return "\n".join(L) + "\n"
