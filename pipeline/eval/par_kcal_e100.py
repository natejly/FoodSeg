"""PAR/kcal stage K2: the kcal-per-100-g lookup alone (docs/KCAL_STAGE.md, section 0.7 and amendment A2 item 4).

Three declared lookups of kcal per 100 g for a food NAME, scored against the object's own value (100 x sheet kcal / sheet weight, column kcal100_own of the
K0a rows) on the development universe of amendment A1 (primary objects = mass_suspect false; the suspect objects form a second line):
  E0  the shipped lookup: nutrition.local_per100g(name) with the frozen settings (the local table first, then FNDDS at matching level L1b; a name with no
      row gets the flagged generic median, which is what kcal_fallback.price_per100 returns when no LLM answer exists; no endpoint is reachable here).
  E1  FNDDS only, the same matcher: nutrition.fndds_per100g(name) (the local table is skipped).
  E2  the median kcal per 100 g of the matcher's own five best FNDDS rows: nutrition.fndds_ranked(name, 5). The matcher exposes this list already.
  O   reference only, not a candidate: the median own value of the family (in-sample); the floor of any rule that sees the name and nothing else.
Everything about the rows (matched description, food code, kcal / protein / carbohydrate / fat per 100 g) is read from the frozen functions; nothing is
re-implemented. The truth is the dataset's own FNDDS 2019-2020 code, so all figures are agreement with that table, not accuracy.

TEST DISCIPLINE. The objects come from par_kcal_truth.load_universe() (the only sanctioned reader of the pool: TEST categories and held-out meshes are removed
while reading). `lookup` refuses any name that is a TEST category name before it touches a nutrition table. Only the 37 development names are ever looked up.

Importable by a later stage:  lookup(name, which="E0"|"E1"|"E2") -> dict(table, matched, food_code, kcal, protein_g, carb_g, fat_g, rows)
                              kcal100(name, which="E0") -> float.   The frozen modules are imported through par_kcal_truth._frozen() (LLM endpoint off).

Run (from the worktree, python only through the wrapper): run_py.sh mod par_kcal_e100 run --a2-commit <full hash> [--out DIR] [--boot B]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from eval import par_kcal_truth as T

ROOT = T.ROOT
OUT_DIR = T.RES / "k2"
K0A_ROWS = T.RES / "k0a" / "rows.csv"
DOC = ROOT / "docs" / "KCAL_STAGE.md"
LOOKUPS = ("E0", "E1", "E2")
REF = "O"
ALL_L = LOOKUPS + (REF,)
LOOKUP_TEXT = {
    "E0": "shipped lookup (local table first, then FNDDS at matching level L1b)",
    "E1": "FNDDS only, same matcher (local table skipped)",
    "E2": "median kcal per 100 g of the matcher's five best FNDDS rows",
    "O": "reference: median own value of the family (in-sample floor of a name-only rule; not a candidate)",
}
THRESH_PCT = 10.0
MIN_FAMILIES_FOR_WORD = 5
TRUTH_SENTENCE = ("The truth is the object's own FNDDS 2019-2020 code, the dataset's own table and the table that E1 and E2 consult, so every figure is agreement "
                  "with that table, not accuracy.")
CLASS_NAMES = {
    "a": "no row (fallback or generic median)",
    "b": "another food's row",
    "c": "same food, another preparation state or variant that the name does not fix",
    "d": "same food and state, other table (local row against FNDDS)",
    "e": "the object's own code is itself a composite or unusual choice (sauce, filling, restaurant or frozen setting)",
    "f": "E2 only: the median of the five rows is moved by neighbouring rows (other states or other foods)",
}

# The classification of the flagged (lookup, family) pairs, made by READING the matched description and the descriptions of the objects' own codes
# (letters of CLASS_NAMES; reading rule: b = the matched row names a different food or dish; c = the same food as a plain state or variant change such as raw or
# cooked, frosted or not, egg white or whole egg, a named variety; d = the same food and state, the local table against FNDDS; e = the own codes carry a sauce, a
# filling or a restaurant / frozen setting that a bare name cannot see; f = E2 only, the top row is right or within 10 % but the median of the five rows is not).
# Class a is set mechanically (no table row). The run checks that this table covers exactly the flagged pairs (a changed universe forces a new reading).
CLASS_READ: dict = {
    ("E0", "Apple"): ("d", "local row SR Legacy 'Apple raw with skin' 52 against FNDDS 'Apple, raw' 61: same food and state, other table"),
    ("E0", "Broccoli"): ("d", "local row SR Legacy 'Broccoli raw' 34 against FNDDS 'Broccoli, raw' 39: same food and state, other table"),
    ("E0", "Salmon_Grill"): ("d", "local row SR Legacy 'Salmon Atlantic farmed cooked' 206 against FNDDS salmon NFS 274 and grilled 259: cooked in both, other table"),
    ("E0", "Breaded_Fish"): ("c", "generic 'Fish, NFS' against own code 'fried' fish: coating and frying are not in the name"),
    ("E0", "Cake"): ("c", "the matcher takes the specific row 'Cake, cream'; the own codes are four other cake varieties (NFS, carrot, cheesecake, iced)"),
    ("E0", "Cinnamon_Roll"): ("c", "frosted bun matched, own code is the bun with no frosting"),
    ("E0", "Omelet"): ("c", "an egg-white omelet row is matched; own codes are whole-egg omelets"),
    ("E0", "Sweet Potato"): ("c", "local row is raw unprepared sweet potato 86; own code is boiled 76"),
    ("E0", "Meatloaf"): ("e", "matched row is about the beef meat loaf row (199); three of five own codes are 'with tomato-based sauce' (159)"),
    ("E0", "Pancake"): ("e", "generic 'Pancakes, NFS' against own codes of frozen or restaurant pancakes, some with fruit or chocolate"),
    ("E0", "Pasta_mixed_dishes"): ("e", "local row is plain cooked pasta 158; own codes are pasta with tomato-and-meat or cream sauce from a restaurant"),
    ("E1", "Breaded_Fish"): ("c", "generic 'Fish, NFS' against own code 'fried' fish"),
    ("E1", "Cake"): ("c", "the specific row 'Cake, cream' against other cake varieties"),
    ("E1", "Cinnamon_Roll"): ("c", "frosted bun matched, own code is the bun with no frosting"),
    ("E1", "Omelet"): ("c", "an egg-white omelet row is matched; own codes are whole-egg omelets"),
    ("E1", "Sweet Potato"): ("c", "'Sweet potato, NFS' 110 against own code boiled 76"),
    ("E1", "Meatloaf"): ("e", "same row as E0; three of five own codes are 'with tomato-based sauce'"),
    ("E1", "Pancake"): ("e", "same row as E0; own codes are frozen or restaurant pancakes"),
    ("E1", "Pasta_mixed_dishes"): ("b", "a potato row from Puerto Rican mixed dishes is matched for a pasta name"),
    ("E1", "Salmon_Grill"): ("b", "'Lomi salmon' (a salmon dish) is matched, not a salmon fillet row"),
    ("E2", "Breaded_Fish"): ("c", "same top row as E1 ('Fish, NFS' against fried); the neighbours are other species"),
    ("E2", "Cake"): ("c", "same top row as E1; the median stays on other cake varieties"),
    ("E2", "Omelet"): ("c", "same wrong variant as E1: three of the five rows are egg-white omelets"),
    ("E2", "Sweet Potato"): ("c", "the median equals the NFS row 110; own code is boiled 76"),
    ("E2", "Meatloaf"): ("e", "same as E1: the median sits on the beef meat loaf rows; own codes carry a sauce for three of five objects"),
    ("E2", "Pasta_mixed_dishes"): ("b", "top row is a potato row (as E1), second row is stuffed cabbage"),
    ("E2", "Salmon_Grill"): ("b", "two of the five rows are salmon dishes (lomi, stewed) and one is raw salmon; the top row is the dish as in E1"),
    ("E2", "Apple"): ("f", "top row 'Apple, raw' equals the own value; neighbours are baked, candied and dried apple and cider"),
    ("E2", "Banana"): ("f", "top row 'Banana, raw' is right; neighbours are fried banana, split, pudding and chips"),
    ("E2", "Carrot"): ("f", "top row 'Carrots, raw' is right; neighbours are cooked and glazed carrots and an ingredient row"),
    ("E2", "Cinnamon_Roll"): ("f", "the median falls on neighbouring rolls (cheese, garlic, rye), not on a cinnamon bun"),
    ("E2", "Corn dog"): ("f", "top row 'Corn dog' is right; neighbours are hot dog rows"),
    ("E2", "Crab cake"): ("f", "top row 'Crab, cake' is right; neighbours are cakes"),
    ("E2", "Lasagna"): ("f", "top row within 10 %; neighbours are lasagna rows of other settings (home recipe, canned, frozen)"),
    ("E2", "Onion"): ("f", "top row 'Onions, raw' is right; neighbours are green and cooked onions"),
    ("E2", "Sausages"): ("f", "top row 'Sausage, NFS' within 10 %; two neighbours are sausage dishes with potatoes and vegetables, two are venison and beef sausage"),
    ("E2", "Tofu"): ("f", "top row 'Soybean curd' is right; neighbours are fried and breaded soybean curd, soybean curd cheese and cottage cheese"),
    ("E2", "Tomato_slice"): ("f", "top row 'Tomatoes, raw' is right; neighbours are cooked tomato rows"),
}


# ============================================================== frozen lookups ===============================================================
def _frozen_n():
    fz = T._frozen()
    M, matching = fz["M"], fz["matching"]
    want = M.SETTINGS["matching"]
    if matching.LEVEL["v"] != want:
        matching.set_level(want)
    return fz["N"], matching, M


_GUARD: dict = {}


def check_name(name: str) -> None:
    """Refuse a TEST category name before any lookup (the names of the 11 TEST categories of results/par_kcal/inputs/test_raw_categories.json)."""
    if "g" not in _GUARD:
        _GUARD["g"] = T.load_guard()
    g = _GUARD["g"]
    if name in g.raw or T.norm_cat(name) in g.norms:
        raise ValueError("TEST guard: this name is a TEST category name; no lookup is run on it before the freeze (docs/KCAL_STAGE.md 0.8)")


def _generic(N) -> dict:
    g = N.generic_per100g()
    if g is None:
        return {"table": "none", "matched": "", "food_code": "", "kcal": None, "protein_g": None, "carb_g": None, "fat_g": None, "rows": None}
    return {"table": "generic", "matched": g["matched"], "food_code": "", "kcal": float(g["kcal"]), "protein_g": float(g["protein_g"]),
            "carb_g": float(g["carb_g"]), "fat_g": float(g["fat_g"]), "rows": None}


def _pack(per: dict) -> dict:
    code = per.get("food_code")
    return {"table": T._nutr_table(per.get("source")), "matched": per.get("matched") or "", "food_code": str(code) if code else "", "kcal": float(per["kcal"]),
            "protein_g": float(per["protein_g"]), "carb_g": float(per["carb_g"]), "fat_g": float(per["fat_g"]), "rows": None}


def lookup(name: str, which: str = "E0") -> dict:
    """Kcal and macronutrients per 100 g for a name under E0, E1 or E2 (the frozen functions; see the module docstring). `rows` lists the FNDDS rows used (E2: up to five)."""
    check_name(name)
    N, _, _ = _frozen_n()
    if which == "E0":
        per = N.local_per100g(name) if name != "food" else N.generic_per100g()      # exactly the call of foodscan.main._price
        return _pack(per) if per is not None else _generic(N)
    if which == "E1":
        per = N.fndds_per100g(name)
        return _pack(per) if per is not None else _generic(N)
    if which == "E2":
        rows = N.fndds_ranked(name, 5)
        if not rows:
            return _generic(N)
        det = [{"code": str(r["code"]), "desc": r["desc"], "kcal": float(r["nutr"]["kcal"]), "protein_g": float(r["nutr"]["protein_g"]),
                "carb_g": float(r["nutr"]["carb_g"]), "fat_g": float(r["nutr"]["fat_g"])} for r in rows]
        med = {k: float(np.median([d[k] for d in det])) for k in ("kcal", "protein_g", "carb_g", "fat_g")}
        return {"table": "fndds", "matched": f"median of {len(det)} rows", "food_code": ";".join(d["code"] for d in det), **med, "rows": det}
    raise ValueError(which)


def kcal100(name: str, which: str = "E0") -> float:
    return lookup(name, which)["kcal"]


# ================================================================ objects and rows ====================================================
def build_objects(u: dict):
    allo = T.make_objects(u)
    objs = [o for o in allo if o["has_truth"]]
    for o in objs:
        o["kcal100_own"] = 100.0 * o["kcal"] / o["mass_g"] if math.isfinite(o["kcal"]) else None
        o.update(T.own_fndds(o["fndds_code"]))
    return objs, len(allo) - len(objs)


def _ape(p, t):
    return T._ape(p, t)


def _sg(p, t):
    return T._sg(p, t)


def build_rows(objs, nt) -> list[dict]:
    fam_prim, fam_all = defaultdict(list), defaultdict(list)
    for o in objs:
        k = o["kcal100_own"]
        if k is not None and k > 0:
            fam_all[o["family"]].append(k)
            if not o["mass_suspect"]:
                fam_prim[o["family"]].append(k)
    rows = []
    for o in sorted(objs, key=lambda o: str(o["id"])):
        d = nt[o["name"]]
        r = {k: o[k] for k in ("id", "category", "name", "family", "mass_suspect", "easy_dev_cat", "easy_dev_obj", "g_easy", "fndds_code", "food_group")}
        r["kcal100_own"], r["own_fndds_desc"], r["own_fndds_kcal100"] = o["kcal100_own"], o["own_fndds_desc"], o["own_fndds_kcal100"]
        r["e0_table"] = d["E0"]["table"]
        r["e0_kcal100"], r["e1_kcal100"], r["e2_kcal100"] = d["E0"]["kcal"], d["E1"]["kcal"], d["E2"]["kcal"]
        r["o_kcal100"] = float(statistics.median(fam_prim[o["family"]])) if fam_prim.get(o["family"]) else None
        r["oall_kcal100"] = float(statistics.median(fam_all[o["family"]])) if fam_all.get(o["family"]) else None
        t = r["kcal100_own"]
        for L, c in (("e0", "e0_kcal100"), ("e1", "e1_kcal100"), ("e2", "e2_kcal100"), ("o", "o_kcal100"), ("oall", "oall_kcal100")):
            r[f"{L}_ape"], r[f"{L}_signed"] = _ape(r[c], t), _sg(r[c], t)
        rows.append(r)
    return rows


def pred_col(L: str, line: str) -> str:
    if L == REF:
        return "o_kcal100" if line == "primary" else "oall_kcal100"
    return {"E0": "e0_kcal100", "E1": "e1_kcal100", "E2": "e2_kcal100"}[L]


# ===================================================================== cells ===========================================================
def word(d_med: float, ci, med_diff: float) -> str:
    """BETTER: the interval of the difference of the medians lies entirely below 0 and the median of the per-object differences is negative; WORSE: the mirror
    image; DISAGREE: the two point estimates have opposite signs; otherwise NO RESOLVABLE DIFFERENCE."""
    if d_med * med_diff < 0:
        return "DISAGREE"
    if ci[1] < 0 and med_diff < 0:
        return "BETTER"
    if ci[0] > 0 and med_diff > 0:
        return "WORSE"
    return "NO RESOLVABLE DIFFERENCE"


def _ci(v):
    return [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]


def paired(pred_x, pred_0, ape_x, ape_0, inv, counts) -> dict:
    """Paired comparison of lookup X with E0 on the same objects and the same family draws (`counts`): the difference of the medians of APE and the median of
    the per-object APE differences (X minus E0), point and 95 % percentile interval."""
    d = ape_x - ape_0
    mx = T.stats_from_counts(ape_x, ape_x, inv, counts)["median_ape"]
    m0 = T.stats_from_counts(ape_0, ape_0, inv, counts)["median_ape"]
    md = T.stats_from_counts(d, d, inv, counts)["median_ape"]
    p_dm, p_md = float(np.median(ape_x) - np.median(ape_0)), float(np.median(d))
    ci_dm, ci_md = _ci(mx - m0), _ci(md)
    return {"diff_of_medians": {"point": p_dm, "ci": ci_dm}, "median_of_differences": {"point": p_md, "ci": ci_md}, "word": word(p_dm, ci_dm, p_md),
            "n_same_value": int(np.sum(np.asarray(pred_x, float) == np.asarray(pred_0, float)))}


def make_cell(rows, table, label, flt, line, B):
    sel = [r for r in rows if r["kcal100_own"] is not None and r["kcal100_own"] > 0 and (line != "primary" or not r["mass_suspect"])
           and (flt is None or str(r[flt["col"]]) in flt["vals"])]
    if not sel:
        return None
    fam = [r["family"] for r in sel]
    inv, F = T._factorize(fam)
    counts = T._draw_counts(F, B, T.SEED)
    truth = np.array([r["kcal100_own"] for r in sel], float)
    cell = {"id": f"{table}|{label}|{line}", "table": table, "label": label, "line": line, "filter": flt, "n": len(sel), "n_fam": len(set(fam)),
            "n_suspect_in_cell": int(sum(r["mass_suspect"] for r in sel)), "lookups": {}, "paired": {}}
    arr, pred = {}, {}
    for L in ALL_L:
        pc = pred_col(L, line)
        p = np.array([r[pc] for r in sel], float)
        ape, sg = 100 * np.abs(p / truth - 1), 100 * (p / truth - 1)
        arr[L], pred[L] = ape, p
        st = T.stats_from_counts(ape, sg, inv, counts)
        cell["lookups"][L] = {"columns": [pc, "kcal100_own"], "point": T.point_stats(ape, sg), "ci": {k: _ci(v) for k, v in st.items()}}
    for X in ("E1", "E2"):
        v = paired(pred[X], pred["E0"], arr[X], arr["E0"], inv, counts)
        v["rule_word"] = v["word"]
        if F < MIN_FAMILIES_FOR_WORD:                 # the interval of a cell with fewer than 5 families is not meaningful: no word is printed
            v["word"] = "NOT ASSESSED (fewer than 5 families)"
        cell["paired"][f"{X}_minus_E0"] = v
    return cell


def cell_specs(rows):
    specs = [("all", "all objects", None)]
    for v in sorted({r["e0_table"] for r in rows}):
        specs.append(("src", f"E0 row from the {'local table' if v == 'local' else 'FNDDS' if v == 'fndds' else v}", {"col": "e0_table", "vals": [v]}))
    for g in sorted({r["food_group"] for r in rows}):
        specs.append(("group", f"own food group {g} ({T.FOOD_GROUPS.get(g, g)})", {"col": "food_group", "vals": [g]}))
    specs += [("easy", "EASY-DEV categories", {"col": "easy_dev_cat", "vals": ["1"]}),
              ("easy", "MAIN's EASY-DEV objects", {"col": "easy_dev_obj", "vals": ["1"]}),
              ("easy", "categories that are not EASY-DEV", {"col": "easy_dev_cat", "vals": ["0"]})]
    return specs


def build_cells(rows, B):
    cells = []
    for table, label, flt in cell_specs(rows):
        for line in ("primary", "with_suspect"):
            c = make_cell(rows, table, label, flt, line, B)
            if c is not None:
                cells.append(c)
    return cells


# ================================================================== families, classes ==================================================
def family_table(rows, nt) -> list[dict]:
    by = defaultdict(list)
    for r in rows:
        by[r["family"]].append(r)
    out = []
    for f, rs in sorted(by.items()):
        names = sorted({r["name"] for r in rs})
        assert len(names) == 1, (f, names)            # family == category == name in this universe (K0a)
        nm = names[0]
        prim = [r for r in rs if not r["mass_suspect"] and r["kcal100_own"] is not None and r["kcal100_own"] > 0]
        base = prim or [r for r in rs if r["kcal100_own"] is not None and r["kcal100_own"] > 0]
        d = nt[nm]
        codes = [r["own_fndds_kcal100"] for r in base if r["own_fndds_kcal100"] is not None]
        own = float(statistics.median(r["kcal100_own"] for r in prim)) if prim else None
        rec = {"family": f, "name": nm, "n_primary": len(prim), "n_suspect": sum(r["mass_suspect"] for r in rs),
               "own_median": own, "own_code_median": float(statistics.median(codes)) if codes else None,
               "own_codes": "; ".join(f"{c or 'NA'}: {de or '(not in the FNDDS table)'} ({T._fmt(k, 1) if k is not None else ''}) x{n}"
                                      for (c, de, k), n in sorted(Counter((r["fndds_code"] or "", r["own_fndds_desc"], r["own_fndds_kcal100"]) for r in base).items())),
               "e0_table": d["E0"]["table"]}
        for L in LOOKUPS:
            rec[L] = d[L]["kcal"]
            rec[f"ape_{L}"] = _ape(d[L]["kcal"], own) if own else None
            rec[f"signed_{L}"] = _sg(d[L]["kcal"], own) if own else None
        out.append(rec)
    return out


def flagged_pairs(fams, nt, class_read) -> list[dict]:
    out = []
    for f in fams:
        if not f["n_primary"]:
            continue
        for L in LOOKUPS:
            ap = f[f"ape_{L}"]
            if ap is not None and ap > THRESH_PCT:
                d = nt[f["name"]][L]
                cl, why = ("a", "no table row: the flagged generic median") if d["table"] in ("generic", "none") else class_read.get((L, f["family"]), ("TODO", ""))
                desc = d["matched"] if L != "E2" else " | ".join(f"{x['code']} {x['desc']}" for x in d["rows"])
                out.append({"lookup": L, "family": f["family"], "n_obj": f["n_primary"], "class": cl, "class_name": CLASS_NAMES.get(cl, "TODO"), "table": d["table"],
                            "matched_desc": desc, "matched_code": d["food_code"], "matched_kcal100": d["kcal"], "own_descs": f["own_codes"],
                            "own_kcal100_median": f["own_median"], "ape_pct": ap, "signed_pct": f[f"signed_{L}"], "reason": why})
    return out


def class_counts(flagged, fams) -> dict:
    n_prim_fam = sum(1 for f in fams if f["n_primary"])
    n_prim_obj = sum(f["n_primary"] for f in fams)
    out = {"n_families_primary": n_prim_fam, "n_objects_primary": n_prim_obj, "by_lookup": {}}
    for L in LOOKUPS:
        fl = [x for x in flagged if x["lookup"] == L]
        out["by_lookup"][L] = {"families_over_10pct": len(fl), "objects_over_10pct": int(sum(x["n_obj"] for x in fl)),
                               "classes": {c: {"families": sum(1 for x in fl if x["class"] == c), "objects": int(sum(x["n_obj"] for x in fl if x["class"] == c))}
                                           for c in sorted({x["class"] for x in fl})}}
    return out


def on_the_line(fams, eps: float = 1e-6) -> list[dict]:
    """(lookup, family) pairs whose APE against the family's own value equals the 10 % threshold to within eps (not counted as above it)."""
    return [{"lookup": L, "family": f["family"], "ape_pct": f[f"ape_{L}"]} for f in fams if f["n_primary"] for L in LOOKUPS
            if f[f"ape_{L}"] is not None and abs(f[f"ape_{L}"] - THRESH_PCT) < eps]


def local_summary(fams, nt, eps: float = 1e-9) -> dict:
    """For the families whose E0 row is a local-table row: how E1 (the FNDDS row of the same name) compares with E0, family by family (APE against the family's own value)."""
    fl_ = [f for f in fams if f["n_primary"] and nt[f["name"]]["E0"]["table"] == "local"]
    return {"n_names": len(fl_), "e0_over_10": sum(f["ape_E0"] > THRESH_PCT for f in fl_), "e1_over_10": sum(f["ape_E1"] > THRESH_PCT for f in fl_),
            "e1_exact": sum(f["ape_E1"] < eps for f in fl_), "e1_closer_than_e0": sum(f["ape_E1"] < f["ape_E0"] - eps for f in fl_),
            "e1_same_as_e0": sum(abs(f["ape_E1"] - f["ape_E0"]) <= eps for f in fl_), "e1_further_than_e0": sum(f["ape_E1"] > f["ape_E0"] + eps for f in fl_),
            "families": [f["family"] for f in fl_]}


def _line_text(cc) -> str:
    ln = cc.get("on_the_10pct_line") or []
    if not ln:
        return "No pair lies exactly on the 10 % line."
    return "Pairs exactly on the 10 % line (not counted as above it): " + "; ".join(f"{x['lookup']} {x['family']} ({T._fmt(x['ape_pct'], 1)} %)" for x in ln) + "."


# ================================================================ between tables, Atwater =============================================
def between_tables(fams, nt, flagged=()) -> dict:
    other_food = {x["family"] for x in flagged if x["lookup"] == "E1" and x["class"] == "b"}      # FNDDS top match is another food (read, class b)
    rows = []
    for f in fams:
        d = nt[f["name"]]
        if d["E0"]["table"] != "local":
            continue
        loc, fn = d["E0"]["kcal"], d["E1"]["kcal"]
        own = f["own_code_median"]
        rows.append({"name": f["name"], "family": f["family"], "n_primary": f["n_primary"], "local_row": d["E0"]["matched"], "local_kcal100": loc,
                     "fndds_top_desc": d["E1"]["matched"], "fndds_top_code": d["E1"]["food_code"], "fndds_top_kcal100": fn, "own_codes": f["own_codes"],
                     "own_code_kcal100_median": own, "fndds_top_is_other_food": int(f["family"] in other_food),
                     "ln_local_over_fndds_top": math.log(loc / fn) if loc and fn else None,
                     "ln_local_over_own_code": math.log(loc / own) if loc and own else None})
    out = {"rows": rows}
    series = (("ln_local_over_fndds_top", "ln_local_over_fndds_top", False), ("ln_local_over_own_code", "ln_local_over_own_code", False),
              ("ln_local_over_fndds_top_same_food", "ln_local_over_fndds_top", True))
    for key, col, excl in series:
        v = [r[col] for r in rows if r[col] is not None and not (excl and r["fndds_top_is_other_food"])]
        out[key] = {"n": len(v), "n_below_zero": int(sum(x < 0 for x in v)), "median": float(statistics.median(v)), "median_abs": float(statistics.median(abs(x) for x in v)),
                    "sd": float(statistics.stdev(v)) if len(v) > 1 else None, "mean": float(statistics.mean(v))}
    return out


def atwater_rows(nt, objs) -> list[dict]:
    N, _, _ = _frozen_n()
    got = {}

    def add(table, key, desc, d):
        if (table, key) in got or d is None:
            return
        k, p, c, f = d["kcal"], d["protein_g"], d["carb_g"], d["fat_g"]
        atw = 4.0 * p + 4.0 * c + 9.0 * f
        got[(table, key)] = {"table": table, "key": key, "desc": desc, "kcal": k, "protein": p, "carb": c, "fat": f, "atwater": atw,
                             "rel_diff_pct": 100.0 * (atw / k - 1.0) if k and k > 0 else None}
    for nm in sorted(nt):
        e0, e1, e2 = nt[nm]["E0"], nt[nm]["E1"], nt[nm]["E2"]
        if e0["table"] == "local":
            add("local", e0["matched"], e0["matched"], e0)
        if e0["table"] == "fndds":
            add("fndds_e0_e1", e0["food_code"], e0["matched"], e0)
        if e1["table"] == "fndds":
            add("fndds_e0_e1", e1["food_code"], e1["matched"], e1)
        for x in e2["rows"] or []:
            add("fndds_e2", x["code"], x["desc"], x)
    for c in sorted({o["fndds_code"] for o in objs if o["fndds_code"]}):
        r = N.fndds_by_code(c)
        if r:
            add("fndds_own", str(r["food_code"]), r["matched"], r)
    return list(got.values())


def atwater_stats(arows) -> dict:
    out = {}
    for t in sorted({r["table"] for r in arows}):
        rs = [r for r in arows if r["table"] == t and r["rel_diff_pct"] is not None]
        a = [abs(r["rel_diff_pct"]) for r in rs]
        worst = max(rs, key=lambda r: abs(r["rel_diff_pct"]))
        out[t] = {"n_rows": len(rs), "n_sum_above_kcal": int(sum(r["rel_diff_pct"] > 0 for r in rs)), "median_abs_pct": float(statistics.median(a)), "max_abs_pct": float(max(a)), "max_row": f"{worst['key']}: {worst['desc']}",
                  "median_signed_pct": float(statistics.median(r["rel_diff_pct"] for r in rs))}
    return out


# ====================================================================== selection ======================================================
def selection(cells) -> dict:
    c = next(c for c in cells if c["table"] == "all" and c["line"] == "primary")
    res = {X: c["paired"][f"{X}_minus_E0"] for X in ("E1", "E2")}
    better = [X for X in ("E1", "E2") if res[X]["word"] == "BETTER"]
    sel = min(better, key=lambda X: (c["lookups"][X]["point"]["median_ape"], X)) if better else "E0"
    w1, w2 = res["E1"]["word"], res["E2"]["word"]
    if sel == "E0":
        sent = (f"E0 stays: against E0, E1 reads {w1} and E2 reads {w2} on all primary objects ({c['n']} objects, {c['n_fam']} families). "
                f"The truth uses the same table that E1 and E2 consult (the object's own FNDDS 2019-2020 code), so a win would have been agreement with that table, not accuracy.")
    else:
        sent = (f"{sel} replaces E0 (criterion of 0.6: the interval of the difference of the medians lies below 0 and the median of the per-object differences is negative); "
                f"against E0, E1 reads {w1} and E2 reads {w2} on all primary objects ({c['n']} objects, {c['n_fam']} families). "
                f"The truth uses the same table that E1 and E2 consult (the object's own FNDDS 2019-2020 code), so the gain is agreement with that table, not accuracy.")
    supp = {}
    for c2 in cells:
        if c2["table"] in ("src", "all", "easy") and c2["line"] == "primary":
            supp[c2["label"]] = {"n": c2["n"], "n_fam": c2["n_fam"], **{k: {"word": v["word"], "n_same_value": v["n_same_value"],
                                                                         "diff_of_medians": v["diff_of_medians"]["point"],
                                                                         "median_of_differences": v["median_of_differences"]["point"]} for k, v in c2["paired"].items()}}
    return {"rule": "A2 item 4 with 0.6: E0 stays unless E1 or E2 is BETTER than E0 on all primary objects; BETTER = the 95 % interval of the difference of the medians of "
                    "APE lies entirely below 0 and the median of the per-object APE differences is negative; among several, the lowest median APE, then E1 before E2 "
                    "(neither has a fitted constant)",
            "cell": {"label": c["label"], "line": c["line"], "n": c["n"], "n_fam": c["n_fam"]},
            "E1_minus_E0": res["E1"], "E2_minus_E0": res["E2"], "median_ape_point": {L: c["lookups"][L]["point"]["median_ape"] for L in ALL_L},
            "selected": sel, "sentence": sent, "truth_note": TRUTH_SENTENCE,
            "supplementary_not_the_selection_cell": supp,
            "supplementary_note": (f"Objects whose E0 row already comes from FNDDS have the same value under E1 by construction: {res['E1']['n_same_value']} of {c['n']} "
                                   f"primary objects have the same value under E1 and E0, so the median of the per-object differences is {res['E1']['median_of_differences']['point']:.2f} "
                                   "whenever more than half of the objects are in that group, and E1 cannot be BETTER by the declared criterion on this cell. The cells by E0 source "
                                   "and the EASY-DEV cells show where E1 differs. They are descriptive (post-hoc subsets, several looks) and do not enter the selection.")}


# ====================================================================== rendering ======================================================
HDR = ("| subset | lookup | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |\n"
       "|---|---|---|---|---|---|---|---|")
PHDR = ("| subset | pair | n obj | n fam | n same value | difference of the medians, points [95% CI] | median of per-object APE differences, points [95% CI] | word |\n"
        "|---|---|---|---|---|---|---|---|")


def _nf(c):
    return f"{c['n_fam']}†" if c["n_fam"] < 5 else str(c["n_fam"])


def _lookup_line(c, L):
    p, ci = c["lookups"][L]["point"], c["lookups"][L]["ci"]

    def one(k):
        return f"{T._fmt(p[k])} [{T._fmt(ci[k][0])}, {T._fmt(ci[k][1])}]"
    return f"| {c['label']} | {L} | {c['n']} | {_nf(c)} | {one('median_ape')} | {one('mean_ape')} | {one('p90_ape')} | {one('median_signed')} |"


def _pair_line(c, k):
    v = c["paired"][k]
    a, b = v["diff_of_medians"], v["median_of_differences"]
    return (f"| {c['label']} | {k.replace('_minus_', ' minus ')} | {c['n']} | {_nf(c)} | {v['n_same_value']} | {T._fmt(a['point'], 2)} [{T._fmt(a['ci'][0], 2)}, {T._fmt(a['ci'][1], 2)}] | "
            f"{T._fmt(b['point'], 2)} [{T._fmt(b['ci'][0], 2)}, {T._fmt(b['ci'][1], 2)}] | {v['word']} |")


def render(cells, fams, flagged, ccount, btw, atw_stats, sel, gates) -> str:
    cn = gates["counts"]
    L = ["# Stage K2 tables: the kcal-per-100-g lookup alone", "",
         "Generated by `pipeline/eval/par_kcal_e100.py` (run `run_py.sh mod par_kcal_e100 run`); every number below comes from `pred.csv`, `names.csv`, `classes.csv`, "
         "`between_tables.csv`, `atwater.csv` of this folder.",
         "APE = 100 |lookup / own value - 1| (percent) per object; signed = 100 (lookup / own value - 1); own value = 100 x sheet kcal / sheet weight of the object. "
         f"Intervals: 95 % percentile bootstrap over whole families, {gates['bootstrap']['B']} resamples, `numpy.random.default_rng({T.SEED})`, the SAME family draws "
         "for every lookup of a cell and for the paired lines. † = fewer than 5 families in the cell (the interval is not meaningful).", "",
         f"**{TRUTH_SENTENCE}**", "",
         f"Universe: the development objects of amendment A1: {cn['objects']} objects with a weight and a volume in {cn['families_all']} families ({cn['names']} names); "
         f"{cn['primary']} primary objects ({cn['families_primary']} families), {cn['suspect']} `mass_suspect` objects in a second line. "
         f"Objects without a kcal value, left out of the cells: {cn['no_kcal_primary']} primary, {cn['no_kcal_suspect']} suspect.", "",
         "Lookups: " + "; ".join(f"**{k}** {v}" for k, v in LOOKUP_TEXT.items()) + ".",
         "Paired lines: X minus E0 on the same objects and the same family draws. Words: BETTER = the interval of the difference of the medians lies entirely below 0 "
         "and the median of the per-object APE differences is negative; WORSE = the mirror image; DISAGREE = the two point estimates have opposite signs; otherwise "
         "NO RESOLVABLE DIFFERENCE. `n same value` = objects whose lookup value equals E0's.", ""]
    titles = {"all": "T1 all objects", "src": "T2 by the source of the E0 row (names with a local-table row against names priced from FNDDS)",
              "group": "T3 by FNDDS food group of the object's own code", "easy": "T4 EASY-DEV categories and MAIN's EASY-DEV objects against the rest"}
    shown = []
    for tb in ("all", "src", "group", "easy"):
        L += [f"## {titles[tb]}", "", f"*{TRUTH_SENTENCE}*", ""]
        for line in ("primary", "with_suspect"):
            if line == "with_suspect" and tb not in ("all", "src"):
                continue
            cs = [c for c in cells if c["table"] == tb and c["line"] == line]
            if not cs:
                continue
            shown += cs
            L += [f"**{'primary objects' if line == 'primary' else 'primary and suspect objects together (second line)'}**", "", HDR]
            L += [_lookup_line(c, k) for c in cs for k in ALL_L]
            L += ["", PHDR]
            L += [_pair_line(c, k) for c in cs for k in c["paired"]]
            L += [""]
    words = Counter(v["word"].split(" (")[0] for c in shown for v in c["paired"].values())
    L += [f"Paired lines in T1 to T4 of this file: {sum(words.values())} in {len(shown)} cells: "
          + ", ".join(f"{words.get(w, 0)} {w}" for w in ("NO RESOLVABLE DIFFERENCE", "BETTER", "WORSE", "DISAGREE", "NOT ASSESSED")) + ".", ""]
    L += ["## T5 per family (primary objects; own value = family median; sorted by the APE of E0)", "", f"*{TRUTH_SENTENCE}*", "",
          "| family | n obj | E0 table | own value | E0 | E1 | E2 | APE E0 | APE E1 | APE E2 |", "|---|---|---|---|---|---|---|---|---|---|"]
    for f in sorted([f for f in fams if f["n_primary"]], key=lambda f: (-f["ape_E0"], f["family"])):
        L.append(f"| {f['family']} | {f['n_primary']} | {f['e0_table']} | {T._fmt(f['own_median'])} | {T._fmt(f['E0'])} | {T._fmt(f['E1'])} | {T._fmt(f['E2'])} | "
                 f"{T._fmt(f['ape_E0'])} | {T._fmt(f['ape_E1'])} | {T._fmt(f['ape_E2'])} |")
    L += ["", "## T6 error classes (families whose lookup is more than 10 % from the family's own value; primary objects)", "", f"*{TRUTH_SENTENCE}*", "",
          f"Primary families: {ccount['n_families_primary']}; primary objects: {ccount['n_objects_primary']}. " + _line_text(ccount), "",
          "| lookup | class | families | objects |", "|---|---|---|---|"]
    for lk in LOOKUPS:
        b = ccount["by_lookup"][lk]
        L.append(f"| {lk} | all families over 10 % | {b['families_over_10pct']} | {b['objects_over_10pct']} |")
        for cl, v in b["classes"].items():
            L.append(f"| {lk} | {cl}: {CLASS_NAMES.get(cl, cl)} | {v['families']} | {v['objects']} |")
    L += ["", "## T7 between-table disagreement (names that have a local-table row; measured, not a candidate)", "", f"*{TRUTH_SENTENCE}*", "",
          "| name | local row | local kcal/100 g | FNDDS top match | FNDDS kcal/100 g | own code kcal/100 g (family median) | ln(local / FNDDS top) | ln(local / own code) |",
          "|---|---|---|---|---|---|---|---|"]
    for r in btw["rows"]:
        L.append(f"| {r['name']} | {r['local_row']} | {T._fmt(r['local_kcal100'])} | {r['fndds_top_desc']} | {T._fmt(r['fndds_top_kcal100'])} | "
                 f"{T._fmt(r['own_code_kcal100_median'])} | {T._fmt(r['ln_local_over_fndds_top'], 3)} | {T._fmt(r['ln_local_over_own_code'], 3)} |")
    L += ["", "| series | n names | n below 0 | median | median absolute value | standard deviation | mean |", "|---|---|---|---|---|---|---|"]
    for key, lab in (("ln_local_over_fndds_top", "ln(local / FNDDS top match of the same name)"), ("ln_local_over_own_code", "ln(local / family's own code)"),
                     ("ln_local_over_fndds_top_same_food", "ln(local / FNDDS top match), only names whose top match is the same food (E1 class b left out)")):
        v = btw[key]
        L.append(f"| {lab} | {v['n']} | {v['n_below_zero']} | {T._fmt(v['median'], 3)} | {T._fmt(v['median_abs'], 3)} | {T._fmt(v['sd'], 3)} | {T._fmt(v['mean'], 3)} |")
    ls = btw["local_summary"]
    L += ["", f"Names with a local row, by family (own value = family median): E0 is more than 10 % off for {ls['e0_over_10']} of {ls['n_names']}, E1 for {ls['e1_over_10']}; "
              f"E1 equals the family's own value for {ls['e1_exact']}, is closer to it than E0 for {ls['e1_closer_than_e0']}, equal to E0 for {ls['e1_same_as_e0']} "
              f"and further from it than E0 for {ls['e1_further_than_e0']}."]
    L += ["", "## T8 Atwater check of the matched rows (4 x protein + 4 x carbohydrate + 9 x fat against the row's kcal)", "",
          "| table | n rows | rows with the sum above kcal | median absolute difference (%) | largest absolute difference (%) | row of the largest | median signed difference (%) |",
          "|---|---|---|---|---|---|---|"]
    lab = {"local": "local table (rows matched by E0)", "fndds_e0_e1": "FNDDS (rows matched by E0 or E1)", "fndds_e2": "FNDDS (rows in the E2 lists)",
           "fndds_own": "FNDDS (own codes of the objects, the truth side)"}
    for t, v in atw_stats.items():
        L.append(f"| {lab.get(t, t)} | {v['n_rows']} | {v['n_sum_above_kcal']} | {T._fmt(v['median_abs_pct'], 2)} | {T._fmt(v['max_abs_pct'], 2)} | {v['max_row']} | {T._fmt(v['median_signed_pct'], 2)} |")
    L += ["", "## Selection (A2 item 4, applied mechanically)", "", sel["sentence"], ""]
    return "\n".join(L) + "\n"


# ========================================================================= gates and run ===============================================
def _sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _write_csv(rows, path, cols=None):
    cols = cols or list(rows[0].keys())
    with open(path, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(cols)
        for r in rows:
            w.writerow(["" if r.get(c) is None or (isinstance(r.get(c), float) and not math.isfinite(r.get(c))) else r.get(c) for c in cols])


def k0a_gate(rows, nt) -> dict:
    """E0 must reproduce the K0a columns exactly (value, matched description, food code, table, macronutrients), and the own value must equal K0a's."""
    k = {r["id"]: r for r in csv.DictReader(open(K0A_ROWS, newline=""))}
    ids_equal = set(k) == {r["id"] for r in rows}
    mis = Counter()
    n = 0
    max_d = 0.0
    for r in rows:
        kr = k.get(r["id"])
        if kr is None:
            continue
        n += 1
        d = nt[r["name"]]["E0"]
        for key, mine, theirs in (("kcal100", d["kcal"], kr["nutr_kcal100"]), ("protein100", d["protein_g"], kr["nutr_protein100"]),
                                  ("carb100", d["carb_g"], kr["nutr_carb100"]), ("fat100", d["fat_g"], kr["nutr_fat100"])):
            tv = float(theirs) if theirs != "" else None
            if mine is None or tv is None or mine != tv:
                mis[key] += 1
            if mine is not None and tv is not None:
                max_d = max(max_d, abs(mine - tv))
        if d["matched"] != kr["nutr_matched"]:
            mis["matched"] += 1
        if d["food_code"] != kr["nutr_food_code"]:
            mis["food_code"] += 1
        if d["table"] != kr["nutr_table"]:
            mis["table"] += 1
        a, b = r["kcal100_own"], (float(kr["kcal100_own"]) if kr["kcal100_own"] != "" else None)
        if (a is None) != (b is None) or (a is not None and a != b):
            mis["kcal100_own"] += 1
        if (r["own_fndds_kcal100"] is None) != (kr["own_fndds_kcal100"] == "") or (r["own_fndds_kcal100"] is not None and r["own_fndds_kcal100"] != float(kr["own_fndds_kcal100"])):
            mis["own_fndds_kcal100"] += 1
    return {"k0a_rows_sha256": _sha(K0A_ROWS), "ids_equal": ids_equal, "n_compared": n, "mismatches": dict(mis), "max_abs_diff_kcal_macros": max_d,
            "pass": bool(ids_equal and n == len(rows) and not mis)}


def lookup_gates(nt) -> dict:
    N, _, _ = _frozen_n()
    bad_e1 = []
    bad_same = []
    for nm, d in nt.items():
        top = N.fndds_ranked(nm, 5)
        if top and (d["E1"]["food_code"] != str(top[0]["code"]) or d["E1"]["kcal"] != float(top[0]["nutr"]["kcal"])):
            bad_e1.append(nm)
        if d["E0"]["table"] == "fndds" and (d["E0"]["kcal"], d["E0"]["food_code"]) != (d["E1"]["kcal"], d["E1"]["food_code"]):
            bad_same.append(nm)
    return {"names": len(nt), "e1_equals_top_of_ranked_list": not bad_e1, "e1_mismatch_names": bad_e1, "e0_equals_e1_where_e0_row_is_fndds": not bad_same,
            "e0_fndds_mismatch_names": bad_same, "names_e0_local": sum(d["E0"]["table"] == "local" for d in nt.values()),
            "names_e0_fndds": sum(d["E0"]["table"] == "fndds" for d in nt.values()),
            "names_e0_generic_or_none": sum(d["E0"]["table"] in ("generic", "none") for d in nt.values()),
            "names_e2_fewer_than_5_rows": [nm for nm, d in nt.items() if d["E2"]["rows"] is not None and len(d["E2"]["rows"]) < 5],
            "names_e1_top_row_differs_from_e0": sorted(nm for nm, d in nt.items() if (d["E0"]["kcal"], d["E0"]["food_code"]) != (d["E1"]["kcal"], d["E1"]["food_code"]))}


def run(out: Path = OUT_DIR, B: int = T.B_BOOT, a2_commit: str = "") -> dict:
    out.mkdir(parents=True, exist_ok=True)
    doc = DOC.read_text()
    a2_count = doc.count("### A2")
    if a2_count != 1:
        raise SystemExit(f"amendment A2 is not in {DOC} (count {a2_count}); nothing is scored")
    u = T.load_universe()
    objs, n_no_truth = build_objects(u)
    N, matching, M = _frozen_n()
    names = sorted({o["name"] for o in objs})
    nt = {nm: {L: lookup(nm, L) for L in LOOKUPS} for nm in names}
    rows = build_rows(objs, nt)
    prim = [r for r in rows if not r["mass_suspect"]]
    cn = {"objects": len(rows), "primary": len(prim), "suspect": len(rows) - len(prim), "names": len(names), "families_all": len({r["family"] for r in rows}),
          "families_primary": len({r["family"] for r in prim}), "no_truth_objects_left_out_by_k0a_universe": n_no_truth,
          "no_kcal_primary": sum(r["kcal100_own"] is None for r in prim), "no_kcal_suspect": sum(r["kcal100_own"] is None for r in rows if r["mass_suspect"]),
          "e0_source_objects": dict(Counter(r["e0_table"] for r in rows)), "loader": u["counts"]}
    both = [r for r in rows if r["kcal100_own"] and r["own_fndds_kcal100"]]
    cn["own_value_vs_own_code"] = {"n_both": len(both), "n_within_1pct": sum(abs(r["kcal100_own"] / r["own_fndds_kcal100"] - 1) < 0.01 for r in both),
                                   "max_abs_rel_diff_pct": 100 * max(abs(r["kcal100_own"] / r["own_fndds_kcal100"] - 1) for r in both),
                                   "n_no_own_code_value": sum(r["own_fndds_kcal100"] is None for r in rows)}
    fams = family_table(rows, nt)
    flagged = flagged_pairs(fams, nt, CLASS_READ)
    keys = {(x["lookup"], x["family"]) for x in flagged if x["class"] != "a"}
    missing, stale = sorted(k for k in keys if k not in CLASS_READ), sorted(k for k in CLASS_READ if k not in keys)
    ccount = class_counts(flagged, fams)
    btw = between_tables(fams, nt, flagged)
    btw["local_summary"] = local_summary(fams, nt)
    ccount["on_the_10pct_line"] = on_the_line(fams)
    arows = atwater_rows(nt, objs)
    astats = atwater_stats(arows)
    cells = build_cells(rows, B)
    sel = selection(cells)
    hash_checks = []
    for rel, exp in T.FROZEN_HASHES.items():
        p = ROOT / rel
        got = _sha(p) if p.exists() else None
        hash_checks.append({"path": rel, "expected_sha256": exp, "actual_sha256": got, "match": got == exp})
    fp = {"expected": T.FROZEN_FINGERPRINT}
    try:
        from synth_learn.rm_features import pipeline_fingerprint
        fp["actual"] = pipeline_fingerprint()
        fp["match"] = fp["actual"] == T.FROZEN_FINGERPRINT
    except Exception as e:                                        # noqa: BLE001
        fp["error"] = repr(e)[:200]
    gates = {"gate": "E0 identity with K0a", "K0a_identity": k0a_gate(rows, nt), "lookups": lookup_gates(nt),
             "a2": {"heading_count_in_doc": a2_count, "commit_seen_before_scoring": a2_commit, "doc": "docs/KCAL_STAGE.md"},
             "settings": {"matching_level": matching.LEVEL["v"], "matching_setting": M.SETTINGS["matching"], "OPENAI_BASE_URL_set": "OPENAI_BASE_URL" in os.environ,
                          "KCAL_FALLBACK_CACHE": os.environ.get("KCAL_FALLBACK_CACHE"), "KCAL_FALLBACK_CACHE_exists": T.KCAL_CACHE_UNUSED.exists(),
                          "no_endpoint_used": "the K0a isolation (par_kcal_truth._frozen): endpoint variables unset, fallback cache path that must not exist; "
                                              "this stage never calls kcal_fallback: a name with no row gets nutrition.generic_per100g()"},
             "hash_checks": hash_checks, "hash_checks_all_match": all(h["match"] for h in hash_checks), "fingerprint": fp, "counts": cn,
             "classes_complete": not missing and not stale, "classes_missing": [list(k) for k in missing], "classes_stale": [list(k) for k in stale],
             "bootstrap": {"B": B, "seed": T.SEED, "unit": "family", "interval": "95 % percentile"},
             "test_discipline": {"lookups_run_on_names": names, "guard": "check_name() refuses TEST names before any lookup; objects come from par_kcal_truth.load_universe()"},
             "code_sha256": _sha(__file__)}
    gates["pass"] = bool(gates["K0a_identity"]["pass"] and gates["lookups"]["e1_equals_top_of_ranked_list"] and gates["lookups"]["e0_equals_e1_where_e0_row_is_fndds"]
                         and gates["hash_checks_all_match"] and gates["settings"]["matching_level"] == "L1b" and not gates["settings"]["OPENAI_BASE_URL_set"]
                         and not gates["settings"]["KCAL_FALLBACK_CACHE_exists"])
    # ------------------------------------------------------------------------------------------------ files
    _write_csv(rows, out / "pred.csv")
    nrows = []
    for f in fams:
        for L in LOOKUPS:
            d = nt[f["name"]][L]
            nrows.append({"name": f["name"], "family": f["family"], "n_primary": f["n_primary"], "n_suspect": f["n_suspect"], "lookup": L, "table": d["table"],
                          "matched": d["matched"], "food_code": d["food_code"], "kcal100": d["kcal"], "protein100": d["protein_g"], "carb100": d["carb_g"],
                          "fat100": d["fat_g"], "n_rows": len(d["rows"]) if d["rows"] else 1,
                          "rows_detail": " | ".join(f"{x['code']}: {x['desc']} ({T._fmt(x['kcal'], 1)})" for x in d["rows"]) if d["rows"] else "",
                          "own_codes": f["own_codes"], "own_kcal100_median": f["own_median"], "ape_vs_family_median": f[f"ape_{L}"]})
    _write_csv(nrows, out / "names.csv")
    cls_cols = ["lookup", "family", "n_obj", "class", "class_name", "table", "matched_desc", "matched_code", "matched_kcal100", "own_descs", "own_kcal100_median", "ape_pct",
                "signed_pct", "reason"]
    _write_csv(flagged, out / "classes.csv", cls_cols) if flagged else (out / "classes.csv").write_text(",".join(cls_cols) + "\n")
    _write_csv(btw["rows"], out / "between_tables.csv")
    _write_csv(arows, out / "atwater.csv")
    _write_csv(fams, out / "per_family.csv")
    tables = {"seed": T.SEED, "B": B, "n_cells": len(cells), "n_paired_lines": sum(len(c["paired"]) for c in cells), "cells": cells, "class_counts": ccount, "between_tables": {k: v for k, v in btw.items() if k != "rows"}, "atwater": astats,
              "selection": sel["selected"], "lookup_text": LOOKUP_TEXT, "truth_sentence": TRUTH_SENTENCE}
    (out / "tables.json").write_text(json.dumps(tables, indent=1) + "\n")
    (out / "selection.json").write_text(json.dumps(sel, indent=1) + "\n")
    (out / "gates.json").write_text(json.dumps(gates, indent=1, default=str) + "\n")
    (out / "tables.md").write_text(render(cells, fams, flagged, ccount, btw, astats, sel, gates))
    print(f"K2: {len(rows)} objects ({len(prim)} primary), {len(names)} names, {len(cells)} cells, K0a identity pass={gates['K0a_identity']['pass']}, gates pass={gates['pass']}, "
          f"selected={sel['selected']}, classes complete={gates['classes_complete']} (missing {len(missing)}, stale {len(stale)}), flagged pairs={len(flagged)}")
    return gates


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", nargs="?", default="run", choices=["run"])
    ap.add_argument("--out", default=str(OUT_DIR))
    ap.add_argument("--boot", type=int, default=T.B_BOOT)
    ap.add_argument("--a2-commit", default="", help="full hash of the commit that appended amendment A2 (recorded in gates.json)")
    a = ap.parse_args(argv)
    run(Path(a.out), a.boot, a.a2_commit)


if __name__ == "__main__":
    sys.exit(main())
