"""PAR/kcal stage K1: density estimators scored at the TRUE volume under two protocols (docs/KCAL_STAGE.md: sections 0.6, amendment A2, section 2).

Mass = volume x density. At the true volume and the true name every estimator below is a density in g/mL; the mass error is the density error.
Protocols (A2 item 1), on the development universe of amendment A1 (primary objects only fit; `mass_suspect` objects never train, they are scored in a second line):
  NEW  = leave-one-family-out: everything fitted, a measured row included, comes from the other families (a new food).
  SEEN = leave-one-object-out: everything fitted comes from all other primary objects, the category mates included (a new object of a measured food).
Estimators (all name-only except F, D, Dsh): S K Mk Mg C0 C1a C1k C1g Bsc Gsc Sk Sg W Bsm; F (reference line of K0a, SEEN only); D(X), Dsh(X);
diagnostics with the object's own sheet composition (C0o C1ao C1ko C1go; not deployable, not part of the selection).

TEST DISCIPLINE (declaration 0.3, amendment A1). The universe comes ONLY from `par_kcal_truth.load_universe()`, which removes the 11 TEST categories and the
held-out pool meshes while reading. This module never opens the pool, the split file, or any other truth file; the only files it reads besides that are the
K0a result files (rows.csv, tables.json: development objects only) for the identity gates.

Importable by a later stage (build the frozen table, price a (name, volume) pair): Fit, predict, build_universe, composition_density, group_of, mass_at,
variance_components, shrink_weight, build_alldata, price_with.

Run (from the worktree): run_py.sh mod par_kcal_est run  [--out DIR] [--boot B]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from eval import par_kcal_truth as T

ROOT = T.ROOT
RES = T.RES
K0A_DIR = RES / "k0a"
OUT_DIR = RES / "k1"
SEED = T.SEED
B_BOOT = T.B_BOOT
MIN_FAM = 5                                      # a class with fewer training families backs off (0.6)
RHO = {"water": 0.99574, "protein": 1.31953, "fat": 0.91724, "carb": 1.59289, "ash": 2.41819}      # Choi and Okos (1986), 20 C, g/mL
CANDIDATES = ["K", "Mk", "Mg", "C0", "C1a", "C1k", "C1g", "Bsc", "Gsc", "Sk", "Sg", "W", "Bsm"]       # compared with S by the selection rule
DIAGNOSTIC = ["C0o", "C1ao", "C1ko", "C1go"]                                                      # own sheet composition: not deployable
BASES = ("S", "C0", "C0o")
DESC = {
    "S": "shipped density of the name (shipped mass at true volume / volume)",
    "F": "reference line F of K0a: arithmetic mean true density of the other objects of the category (needs the category: SEEN FOOD only)",
    "K": "one constant: median over the training families of the family geometric-mean true density",
    "Mk": "median family density within the shipped kind of the name (class < 5 families: K)",
    "Mg": "median family density within the food group of the name's nutrition row (class < 5 families: K)",
    "C0": "composition density with no air from the matched nutrition row (Choi and Okos); nothing fitted",
    "C1a": "C0 x median over training families of (family density / C0 of its name), one factor for all",
    "C1k": "C0 x the same factor per shipped kind (class < 5 families: C1a factor)",
    "C1g": "C0 x the same factor per food group (class < 5 families: C1a factor)",
    "Bsc": "geometric mean of S and C1g",
    "Gsc": "S where the density row matched exactly or by synonym, C1g otherwise",
    "Sk": "S x median over training families of (family density / S of its name), per shipped kind (class < 5: all-family factor)",
    "Sg": "S x the same factor per food group (class < 5: all-family factor)",
    "W": "whole-piece rule for produce: material density of the matched density row when the food group is 6 or 7, else S; nothing fitted",
    "Bsm": "geometric mean of S and Mg",
    "D(X)": "measured row: geometric mean true density of the training objects of the category; no such object: X",
    "Dsh(X)": "shrunk measured row: ln d = ln X + w m, w = n t2 / (n t2 + s2) (m = mean of ln(true / X) over the n training objects of the category)",
    "C0o": "diagnostic: C0 with the object's own sheet composition (per 100 g = sheet grams / sheet weight)",
    "C1ao": "diagnostic: C1a with the own sheet composition",
    "C1ko": "diagnostic: C1k with the own sheet composition",
    "C1go": "diagnostic: C1g with the own sheet composition",
}
EASY_LABELS = ("EASY-DEV categories (every pool object in them)", "of these: MAIN's EASY-DEV objects (by id)", "all other categories")


# ====================================================================== composition density (C0) =========================================
def composition_density(protein100, fat100, carb100):
    """Density (g/mL) of 100 g of food with no air: protein, fat, carbohydrate per 100 g as given, ash 1 g, water by difference (not below 0; ash is reduced
    first when the three exceed 99 g); density = 100 / sum(grams / component density). Three values above 100 g in total are scaled to 100 (never occurs here)."""
    vals = (protein100, fat100, carb100)
    if any(v is None or not math.isfinite(v) for v in vals):
        return None
    p, f, c = (max(float(v), 0.0) for v in vals)
    tot = p + f + c
    if tot > 100.0:
        k = 100.0 / tot
        p, f, c, ash, water = p * k, f * k, c * k, 0.0, 0.0
    else:
        ash = min(1.0, 100.0 - tot)
        water = max(0.0, 100.0 - tot - ash)
    return 100.0 / (water / RHO["water"] + p / RHO["protein"] + f / RHO["fat"] + c / RHO["carb"] + ash / RHO["ash"])


def group_of(o) -> str | None:
    """FNDDS food group (first digit of the food code) of the nutrition row that the NAME matches; a local-table row has no code: the first digit of the FNDDS top
    match of the name (`fndds_name_code`). None when neither exists."""
    g = o.get("nutr_group")
    if g not in (None, "", "NA"):
        return str(g)
    c = o.get("fndds_name_code")
    return str(c)[:1] if c else None


# ===================================================================== objects ===========================================================
def prepare(objs):
    """Adds the name-side fields (shipped pricing by the frozen call at the true volume, d_eff, group, C0, own-composition C0o, W density) to truth objects."""
    fz = T._frozen()
    for o in objs:
        o.update(T.price_true_volume(o["name"], o["volume_ml"]))
        o["d_eff"] = o["mass_ship"] / o["volume_ml"]
        o["grp"] = group_of(o)
        o["C0"] = composition_density(o["nutr_protein100"], o["nutr_fat100"], o["nutr_carb100"])
        own = [100.0 * o[k] / o["mass_g"] if math.isfinite(o[k]) else None for k in ("protein_g", "fat_g", "carb_g")]
        o["C0o"] = None if any(x is None for x in own) else composition_density(*own)
        o["W_dens"] = None
        if o["grp"] in ("6", "7"):
            fz["matching"].set_level(fz["M"].SETTINGS["matching"])
            o["W_dens"] = float(fz["DT"].material_lookup(o["name"], o["kind"])[0])      # called, not re-implemented


def build_universe(verbose: bool = True):
    """The development universe (objects with truth, sorted by id) with every name-side field; only through the sanctioned loader."""
    u = T.load_universe(verbose=verbose)
    objs = [o for o in T.make_objects(u) if o["has_truth"]]
    T.apply_lines(objs)
    prepare(objs)
    return u, objs


def base_density(b, o):
    return o["d_eff"] if b == "S" else o[b]


def mass_at(o, dens):
    """Mass at the true volume; a density equal to the shipped one gives the shipped mass itself (no rounding noise)."""
    return o["mass_ship"] if dens == o["d_eff"] else dens * o["volume_ml"]


# ======================================================================= fit and predict ==================================================
def variance_components(groups):
    """(t2, s2) of the one-way random-effects estimate (T._anova, the estimate behind T.anova_split) from {group: [values]}; t2 not below 0. None when not
    estimable (fewer than two groups, or no replication)."""
    G = len(groups)
    n = np.array([len(v) for v in groups.values()], float)
    if G < 2 or n.sum() - G <= 0:
        return None
    S = np.array([sum(v) for v in groups.values()])
    Q = np.array([sum(x * x for x in v) for v in groups.values()])
    a = T._anova(n, S, Q, np.ones((1, G)))
    t2, s2 = float(a["s2_between"][0]), float(a["s2_within"][0])
    if not (math.isfinite(t2) and math.isfinite(s2)):
        return None
    return max(t2, 0.0), s2


class Fit:
    """Every constant of the estimators, fitted on `train` (primary objects only: the caller guarantees the fold)."""

    def __init__(self, train):
        self.train = sorted(train, key=lambda o: str(o["id"]))
        self.by_cat = defaultdict(list)
        by_fam = defaultdict(list)
        for o in self.train:
            self.by_cat[o["category"]].append(o)
            by_fam[o["family"]].append(o)
        self.gm, self.fkind, self.fgrp = {}, {}, {}
        self.ratio = {b: {} for b in BASES}
        for f, lst in by_fam.items():
            if len({o["name"] for o in lst}) != 1:
                raise ValueError(f"family {f} has more than one name: the family constants assume one name per family")
            self.gm[f] = math.exp(sum(math.log(o["d_true"]) for o in lst) / len(lst))
            self.fkind[f], self.fgrp[f] = lst[0]["kind"], lst[0]["grp"]
            for b in BASES:
                lr = [math.log(o["d_true"] / x) for o in lst for x in [base_density(b, o)] if x is not None]
                if lr:
                    self.ratio[b][f] = math.exp(sum(lr) / len(lr))        # = family gm / base density of its name (one name per family)
        self.K = float(np.median(list(self.gm.values())))
        self.L = {"gm": self._lists(self.gm)}
        self.L.update({b: self._lists(self.ratio[b]) for b in BASES})
        self.med_all = {k: (float(np.median(v[0])) if v[0] else None) for k, v in self.L.items()}
        self._var = {}

    def _lists(self, values):
        kind, grp = defaultdict(list), defaultdict(list)
        for f, v in values.items():
            kind[self.fkind[f]].append(v)
            if self.fgrp[f] is not None:
                grp[self.fgrp[f]].append(v)
        return list(values.values()), kind, grp

    def cmed(self, key, by, label, backoff):
        """Median of the family values of class `label` (kind or group) when the class has at least MIN_FAM training families, else `backoff`."""
        v = self.L[key][1 if by == "kind" else 2].get(label) if label is not None else None
        return float(np.median(v)) if v is not None and len(v) >= MIN_FAM else backoff

    def variance(self, X):
        """(t2, s2) of ln(true / X) over the training objects, grouped by family (cached)."""
        if X not in self._var:
            groups = defaultdict(list)
            for o in self.train:
                x = predict(X, self, o)
                if x is not None:
                    groups[o["family"]].append(math.log(o["d_true"] / x))
            self._var[X] = variance_components(groups)
        return self._var[X]


def shrink_weight(fit, X, n):
    """w = n t2 / (n t2 + s2) for a category with n training objects; 0 when the variances are not estimable."""
    vc = fit.variance(X)
    if vc is None or n <= 0:
        return 0.0
    t2, s2 = vc
    den = n * t2 + s2
    return n * t2 / den if den > 0 else 0.0


def _c1(fit, o, base, how):
    x = base_density(base, o)
    fac = fit.med_all[base]
    if x is None or fac is None:
        return None
    if how == "k":
        fac = fit.cmed(base, "kind", o["kind"], fac)
    elif how == "g":
        fac = fit.cmed(base, "grp", o["grp"], fac)
    return x * fac


def _measured(fit, o, X, shrink):
    base = predict(X, fit, o)
    mates = fit.by_cat.get(o["category"])
    if base is None or not mates:
        return base
    if not shrink:
        return math.exp(sum(math.log(m["d_true"]) for m in mates) / len(mates))
    n = len(mates)
    m = sum(math.log(t["d_true"] / predict(X, fit, t)) for t in mates) / n
    return base * math.exp(shrink_weight(fit, X, n) * m)


def predict(est, fit, o):
    """Density (g/mL) that estimator `est`, fitted on `fit`, gives for the name of object `o` (None when undefined)."""
    if est == "S":
        return o["d_eff"]
    if est == "F":
        mates = fit.by_cat.get(o["category"])
        return sum(m["d_true"] for m in mates) / len(mates) if mates else None
    if est == "K":
        return fit.K
    if est == "Mk":
        return fit.cmed("gm", "kind", o["kind"], fit.K)
    if est == "Mg":
        return fit.cmed("gm", "grp", o["grp"], fit.K)
    if est in ("C0", "C0o"):
        return o[est]
    if est in ("C1a", "C1k", "C1g"):
        return _c1(fit, o, "C0", est[2])
    if est in ("C1ao", "C1ko", "C1go"):
        return _c1(fit, o, "C0o", est[2])
    if est == "Bsc":
        c = predict("C1g", fit, o)
        return None if c is None else math.sqrt(o["d_eff"] * c)
    if est == "Gsc":
        return o["d_eff"] if o["match_method"] in ("exact", "synonym") else predict("C1g", fit, o)
    if est in ("Sk", "Sg"):
        by, lab = ("kind", o["kind"]) if est == "Sk" else ("grp", o["grp"])
        return o["d_eff"] * fit.cmed("S", by, lab, fit.med_all["S"])
    if est == "W":
        return o["W_dens"] if o["W_dens"] is not None else o["d_eff"]
    if est == "Bsm":
        return math.sqrt(o["d_eff"] * predict("Mg", fit, o))
    if est.startswith("Dsh(") and est.endswith(")"):
        return _measured(fit, o, est[4:-1], True)
    if est.startswith("D(") and est.endswith(")"):
        return _measured(fit, o, est[2:-1], False)
    raise KeyError(est)


def n_constants(est, fit):
    """Fitted constants of the estimator in the fit on all families (the tie-break of the selection rule): the all-family constant plus one per class that reaches
    MIN_FAM families; none for S, C0, W."""
    def classes(key, by):
        lists = fit.L[key][1 if by == "kind" else 2]
        return sum(len(v) >= MIN_FAM for v in lists.values())
    X = est[est.index("(") + 1:-1] if "(" in est else None
    if X is not None:
        return n_constants(X, fit)           # D and Dsh add one measured row per category, counted separately (n categories); the constants of X are what is tied
    table = {"S": 0, "F": 0, "W": 0, "C0": 0, "C0o": 0, "K": 1, "C1a": 1, "C1ao": 1,
             "Mk": 1 + classes("gm", "kind"), "Mg": 1 + classes("gm", "grp"), "Bsm": 1 + classes("gm", "grp"),
             "C1k": 1 + classes("C0", "kind"), "C1g": 1 + classes("C0", "grp"), "Bsc": 1 + classes("C0", "grp"), "Gsc": 1 + classes("C0", "grp"),
             "Sk": 1 + classes("S", "kind"), "Sg": 1 + classes("S", "grp"), "C1ko": 1 + classes("C0o", "kind"), "C1go": 1 + classes("C0o", "grp")}
    return table[est]


# ======================================================================= protocols ========================================================
def _check_fold(train, held, protocol):
    ids = {t["id"] for t in train}
    assert not any(h["id"] in ids for h in held), "a held-out object is in the training set"
    assert all(not t["mass_suspect"] for t in train), "a mass_suspect object is in the training set"
    if protocol == "NEW":
        fams = {h["family"] for h in held}
        assert not any(t["family"] in fams for t in train), "a member of the held-out family is in the training set"


def run_protocol(objs, protocol, ests):
    """{estimator: [density or None per object]} under protocol NEW (leave-one-family-out) or SEEN (leave-one-object-out), plus fold bookkeeping."""
    prim = [o for o in objs if not o["mass_suspect"]]
    out = {e: [None] * len(objs) for e in ests}
    n_folds = n_train_min = n_train_max = 0
    if protocol == "NEW":
        folds = [[i for i, o in enumerate(objs) if o["family"] == f] for f in sorted({o["family"] for o in objs})]
    elif protocol == "SEEN":
        folds = [[i] for i in range(len(objs))]
    else:
        raise ValueError(protocol)
    sizes = []
    for idx in folds:
        held = [objs[i] for i in idx]
        if protocol == "NEW":
            fams = {h["family"] for h in held}
            train = [o for o in prim if o["family"] not in fams]
        else:
            train = [o for o in prim if o["id"] != held[0]["id"]]
        _check_fold(train, held, protocol)
        fit = Fit(train)
        sizes.append(len(train))
        for i in idx:
            for e in ests:
                out[e][i] = predict(e, fit, objs[i])
    return out, {"folds": len(folds), "train_min": min(sizes), "train_max": max(sizes), "leak_checks_passed": True}


def price_with(est, fit, name, volume_ml, prim_obj=None):
    """Mass (g) that estimator `est` gives for a (name, volume): the name-side fields come from the frozen pricing at that volume; `fit` holds the constants
    (e.g. Fit(all primary objects)). Own-composition and F/D/Dsh need an object of a category: pass `prim_obj` with its category."""
    o = {"name": name, "volume_ml": float(volume_ml), "category": (prim_obj or {}).get("category")}
    o.update(T.price_true_volume(name, volume_ml))
    o["d_eff"] = o["mass_ship"] / o["volume_ml"]
    o["grp"] = group_of(o)
    o["C0"] = composition_density(o["nutr_protein100"], o["nutr_fat100"], o["nutr_carb100"])
    o["C0o"] = None
    o["W_dens"] = float(T._frozen()["DT"].material_lookup(name, o["kind"])[0]) if o["grp"] in ("6", "7") else None
    d = predict(est, fit, o)
    return None if d is None else mass_at(o, d)


# ======================================================================= scores and cells =================================================
_COUNTS: dict = {}


def _counts(F: int, B: int):
    """Family draws of the bootstrap (T._draw_counts with the declared seed); identical for every cell with F families, so paired arms share them."""
    if (F, B) not in _COUNTS:
        _COUNTS[(F, B)] = T._draw_counts(F, B, SEED)
    return _COUNTS[(F, B)]


def pct(v, q):
    return float(np.percentile(v, q))


class Scores:
    def __init__(self, objs, dens):
        self.dens = dens
        self.mass = np.array([float("nan") if d is None else mass_at(o, d) for o, d in zip(objs, dens)], float)
        t = np.array([o["mass_g"] for o in objs], float)
        self.ok = np.isfinite(self.mass)
        with np.errstate(invalid="ignore"):
            self.ape = 100 * np.abs(self.mass / t - 1)
            self.signed = 100 * (self.mass / t - 1)


def subset_specs(objs):
    specs = [("all", "all objects", None)]
    for k in sorted({o["kind"] for o in objs}):
        specs.append(("kind", k, {"col": "kind", "vals": [k]}))
    for g in sorted({o["food_group"] for o in objs}):
        specs.append(("food_group", f"{g} {T.FOOD_GROUPS.get(g, '')}".strip(), {"col": "food_group", "vals": [g]}))
    specs.append(("easy", EASY_LABELS[0], {"col": "g_easy", "vals": ["easy_obj", "easy_cat_other"]}))
    specs.append(("easy", EASY_LABELS[1], {"col": "g_easy", "vals": ["easy_obj"]}))
    specs.append(("easy", EASY_LABELS[2], {"col": "g_easy", "vals": ["rest"]}))
    return specs


def select_idx(objs, sc, flt, line):
    return [i for i, o in enumerate(objs)
            if sc.ok[i] and (line == "with_suspect" or not o["mass_suspect"]) and (flt is None or str(o[flt["col"]]) in flt["vals"])]


def make_cell(objs, sc, S_sc, spec, line, B, proto, est):
    table, label, flt = spec
    sel = select_idx(objs, sc, flt, line)
    if not sel:
        return None
    idx = np.array(sel)
    ape, sg = sc.ape[idx], sc.signed[idx]
    fam = [objs[i]["family"] for i in sel]
    inv, F = T._factorize(fam)
    st = T.stats_from_counts(ape, sg, inv, _counts(F, B))
    return {"id": f"{proto}|{est}|{line}|{table}|{label}", "protocol": proto, "estimator": est, "line": line, "table": table, "label": label,
            "filter": flt, "n": len(sel), "n_fam": F, "n_suspect_in_cell": int(sum(objs[i]["mass_suspect"] for i in sel)),
            "point": T.point_stats(ape, sg), "ci": {k: [pct(v, 2.5), pct(v, 97.5)] for k, v in st.items()},
            "median_ape_minus_S_point": float(np.median(ape) - np.median(S_sc.ape[idx]))}


def paired_word(point_dm, ci_dm, point_md):
    """0.4 and 0.6: DISAGREE when the two point estimates have opposite signs; BETTER when the interval of the difference of the medians lies entirely below 0
    and the median of the per-object differences is negative; WORSE the mirror image; otherwise no resolvable difference."""
    if point_dm * point_md < 0:
        return "DISAGREE"
    if ci_dm[1] < 0 and point_md < 0:
        return "BETTER"
    if ci_dm[0] > 0 and point_md > 0:
        return "WORSE"
    return "NO RESOLVABLE DIFFERENCE"


def paired(objs, scA, scB, line, B):
    """A (estimator) minus B (reference), on the objects where both are defined, same family draws for both arms."""
    sel = [i for i, o in enumerate(objs) if scA.ok[i] and scB.ok[i] and (line == "with_suspect" or not o["mass_suspect"])]
    idx = np.array(sel)
    a, b = scA.ape[idx], scB.ape[idx]
    inv, F = T._factorize([objs[i]["family"] for i in sel])
    counts = _counts(F, B)
    A = T.stats_from_counts(a, scA.signed[idx], inv, counts)
    Bs = T.stats_from_counts(b, scB.signed[idx], inv, counts)
    dm = A["median_ape"] - Bs["median_ape"]
    d = a - b
    md = T.stats_from_counts(d, d, inv, counts)["median_ape"]
    res = {"n": len(sel), "n_fam": F, "n_suspect": int(sum(objs[i]["mass_suspect"] for i in sel)),
           "diff_median": {"point": float(np.median(a) - np.median(b)), "ci": [pct(dm, 2.5), pct(dm, 97.5)]},
           "median_of_diffs": {"point": float(np.median(d)), "ci": [pct(md, 2.5), pct(md, 97.5)]}}
    res["word"] = paired_word(res["diff_median"]["point"], res["diff_median"]["ci"], res["median_of_diffs"]["point"])
    return res


def apply_rule(paired_new, score, nconst):
    """Selection rule of 0.6 (applied to the NEW FOOD primary line): a candidate replaces S only when its paired word is BETTER; among several the lowest median
    APE, then the fewest fitted constants, then the name (a tie of everything). Returns the decision with every candidate listed."""
    rows = []
    for e in CANDIDATES:
        p = paired_new[e]
        rows.append({"estimator": e, "median_ape": score[e], "fitted_constants": nconst[e], "diff_median": p["diff_median"], "median_of_diffs": p["median_of_diffs"],
                     "word": p["word"]})
    better = [r for r in rows if r["word"] == "BETTER"]
    X = "S" if not better else min(better, key=lambda r: (r["median_ape"], r["fitted_constants"], r["estimator"]))["estimator"]
    return {"X": X, "n_candidates_compared": len(CANDIDATES), "candidates": rows, "better": [r["estimator"] for r in sorted(better, key=lambda r: r["median_ape"])],
            "words_new_food": words_by(rows)}


WORDS = ("BETTER", "WORSE", "DISAGREE", "NO RESOLVABLE DIFFERENCE")


def words_by(rows):
    """{word: [estimators in the order of CANDIDATES]} from rows that carry 'estimator' and 'word'."""
    return {w: [r["estimator"] for r in rows if r["word"] == w] for w in WORDS}


# ======================================================================= all-data table (candidate, not a freeze) =========================
def class_factors(fit):
    """Every class factor fitted on all families of `fit`: for each constant, the all-family value and per class the number of families, the median and
    whether the class is used (>= MIN_FAM families) or backs off."""
    out = {"K": fit.K}
    for est, key, by in (("Mk", "gm", "kind"), ("Mg", "gm", "grp"), ("C1k", "C0", "kind"), ("C1g", "C0", "grp"), ("Sk", "S", "kind"), ("Sg", "S", "grp")):
        lists = fit.L[key][1 if by == "kind" else 2]
        out[est] = {"all_family_value": fit.med_all[key] if key != "gm" else fit.K,
                    "classes": {c: {"n_families": len(v), "median": float(np.median(v)), "used": len(v) >= MIN_FAM} for c, v in sorted(lists.items())}}
    out["C1a"] = fit.med_all["C0"]
    return out


def build_alldata(prim, Xs):
    """The rows Dsh(X) would hold when built from ALL primary objects, per X in `Xs`, and every class factor fitted on all families (candidate, not a freeze)."""
    fit = Fit(prim)
    out = {"built_from": f"all {len(prim)} primary objects of the development universe, {len(fit.gm)} families", "class_factors": class_factors(fit),
           "fitted_constants": {e: n_constants(e, fit) for e in ["S"] + CANDIDATES}, "dsh": {}}
    for X in Xs:
        vc = fit.variance(X)
        rows = []
        for cat in sorted(fit.by_cat):
            lst = fit.by_cat[cat]
            n = len(lst)
            xd = predict(X, fit, lst[0])
            m = sum(math.log(o["d_true"] / predict(X, fit, o)) for o in lst) / n
            w = shrink_weight(fit, X, n)
            gmean = math.exp(sum(math.log(o["d_true"]) for o in lst) / n)
            rows.append({"category": cat, "family": lst[0]["family"], "name": lst[0]["name"], "n": n, "gm_true_density": gmean, "X_density": xd, "m_ln_true_over_X": m,
                         "w": w, "shrunk_density": xd * math.exp(w * m)})
        ws = sorted(r["w"] for r in rows)
        out["dsh"][X] = {"X": X, "t2": vc[0] if vc else None, "s2": vc[1] if vc else None, "sd_between": math.sqrt(vc[0]) if vc else None,
                         "sd_within": math.sqrt(vc[1]) if vc else None, "n_categories": len(rows), "w_min": ws[0], "w_median": float(np.median(ws)), "w_max": ws[-1], "rows": rows}
    return out


# ======================================================================= gates ============================================================
def _same_cell(a, b, with_ci=True):
    """max abs difference of four points and (with_ci) eight interval ends between two cells; inf when n or the number of families differ."""
    if a["n"] != b["n"] or a["n_fam"] != b["n_fam"]:
        return float("inf")
    diffs = [abs(a["point"][k] - b["point"][k]) for k in a["point"]]
    if with_ci:
        diffs += [abs(a["ci"][k][j] - b["ci"][k][j]) for k in a["ci"] for j in (0, 1)]
    return max(diffs)


def read_k0a():
    with open(K0A_DIR / "rows.csv", newline="") as fh:
        rows = {r["id"]: r for r in csv.DictReader(fh)}
    tj = json.loads((K0A_DIR / "tables.json").read_text())
    return rows, {c["id"]: c for c in tj["cells"]}, tj["B"]


def build_gates(objs, dens, cell_idx, folds, u, B):
    k0_rows, k0_cells, k0_B = read_k0a()
    with_ci = (B == k0_B)              # the interval ends are comparable only at the same number of resamples (a dry run with fewer is checked on the points)
    g = {}
    g["G0_pricing_identity"] = {
        "statement": "the shipped mass recomputed here (frozen call at the true volume) equals the mass_ship column of the K0a rows for every object",
        "n_objects": len(objs), "n_in_k0a_rows": sum(o["id"] in k0_rows for o in objs),
        "max_abs_diff_g": max(abs(float(k0_rows[o["id"]]["mass_ship"]) - o["mass_ship"]) for o in objs)}
    g["G0_pricing_identity"]["pass"] = bool(g["G0_pricing_identity"]["n_in_k0a_rows"] == len(objs) and g["G0_pricing_identity"]["max_abs_diff_g"] == 0.0)
    # S under both protocols reproduces every S cell of K0a (T1, by kind, by food group, EASY-DEV: primary and with-suspect lines)
    mx, n_cmp, per = 0.0, 0, {}
    for proto in ("NEW", "SEEN"):
        worst = 0.0
        for c in [c for c in cell_idx.values() if c["protocol"] == proto and c["estimator"] == "S"]:
            k = k0_cells.get(f"{c['table']}|{c['label']}|{c['line']}|mass_S")
            if k is None:
                worst, n_cmp = float("inf"), n_cmp + 1
                continue
            worst, n_cmp = max(worst, _same_cell(c, k, with_ci)), n_cmp + 1
        per[proto] = worst
        mx = max(mx, worst)
    g["G1_S_reproduces_K0a"] = {"statement": "every S cell (all objects, by kind, by food group, EASY-DEV; primary and with-suspect lines) equals the K0a cell mass_S: n, families, four statistics, "
                                "eight interval ends", "interval_ends_compared": with_ci, "cells_compared": n_cmp, "max_abs_diff_by_protocol": per, "t1_primary_median_ape": cell_idx[("NEW", "S", "primary", "all", "all objects")]["point"]["median_ape"],
                                "pass": bool(mx == 0.0)}
    # F reproduces K0a line F (SEEN) and K reproduces line K (NEW)
    def line_gate(est, proto, key, mname):
        worst, n = 0.0, 0
        for c in [c for c in cell_idx.values() if c["protocol"] == proto and c["estimator"] == est]:
            k = k0_cells.get(f"{c['table']}|{c['label']}|{c['line']}|{mname}")
            if k is None:
                continue
            worst, n = max(worst, _same_cell(c, k, with_ci)), n + 1
        dd = 0.0
        for o, d in zip(objs, dens[(proto, est)]):
            kv = k0_rows[o["id"]][key]
            if (d is None) != (kv == ""):
                dd = float("inf")
            elif d is not None:
                dd = max(dd, abs(float(kv) - d))
        return {"cells_compared": n, "max_abs_cell_diff": worst, "max_abs_density_diff_vs_k0a_rows": dd, "pass": bool(worst == 0.0 and dd == 0.0 and n > 0)}
    g["G2_F_reproduces_K0a"] = dict(line_gate("F", "SEEN", "F_density", "mass_F"), statement="F under SEEN FOOD equals K0a line F (cells and per-object densities)")
    g["G2b_K_reproduces_K0a"] = dict(line_gate("K", "NEW", "K_density", "mass_K"), statement="K under NEW FOOD equals K0a line K (cells and per-object densities)")
    d0 = max(max(abs(a - b) for a, b in zip(dens[("NEW", e)], dens[("NEW", "S")])) for e in ("D(S)", "Dsh(S)"))
    g["G3_D_equals_S_under_NEW"] = {"statement": "D(S) and Dsh(S) under NEW FOOD equal S exactly (no training object of the category)", "max_abs_density_diff": d0, "pass": bool(d0 == 0.0)}
    dn = {e: max(abs(a - b) for a, b in zip(dens[("NEW", e)], dens[("SEEN", e)])) for e in ("S", "C0", "W")}
    g["G4_no_constant_identical"] = {"statement": "estimators with no fitted constant (S, C0, W) are identical under both protocols", "max_abs_density_diff": dn, "pass": bool(all(v == 0.0 for v in dn.values()))}
    g["G5_folds_leak_free"] = {"statement": "in every fold no held-out object (NEW: no member of the held-out family) and no mass_suspect object is in the training set (asserted while fitting)",
                               "folds": folds, "pass": bool(all(f["leak_checks_passed"] for f in folds.values()))}
    prim = [o for o in objs if not o["mass_suspect"]]
    g["counts"] = dict(u["counts"], with_truth=len(objs), primary=len(prim), suspect=len(objs) - len(prim), families_primary=len({o["family"] for o in prim}),
                       families_all=len({o["family"] for o in objs}), categories_primary=len({o["category"] for o in prim}),
                       names_per_family_max=max(Counter(o["family"] for o in {(o["family"], o["name"]): o for o in objs}.values()).values()),
                       undefined_C0=sum(o["C0"] is None for o in objs), undefined_own_composition=sum(o["C0o"] is None for o in objs),
                       produce_objects_w_differs=sum(o["W_dens"] is not None and o["W_dens"] != o["d_eff"] for o in objs),
                       objects_with_no_category_mate_in_primary=sum(1 for o in objs if sum(1 for p in prim if p["category"] == o["category"] and p["id"] != o["id"]) == 0))
    fp = {"expected": T.FROZEN_FINGERPRINT}
    try:
        from synth_learn.rm_features import pipeline_fingerprint
        fp["actual"] = pipeline_fingerprint()
        fp["match"] = fp["actual"] == T.FROZEN_FINGERPRINT
    except Exception as e:                                        # noqa: BLE001
        fp["error"] = repr(e)[:200]
    g["G6_frozen_fingerprint"] = fp
    g["bootstrap"] = {"B": B, "seed": SEED, "unit": "family", "interval": "95 % percentile"}
    g["all_pass"] = bool(all(g[k]["pass"] for k in g if isinstance(g[k], dict) and "pass" in g[k]) and fp.get("match", False))
    return g


# ======================================================================= rendering ========================================================
def fmt(v, d=1):
    if v is None or (isinstance(v, float) and not math.isfinite(v)):
        return ""
    s = f"{v:.{d}f}"
    return s[1:] if s.startswith("-") and float(s) == 0.0 else s


def _one(c, k):
    return f"{fmt(c['point'][k])} [{fmt(c['ci'][k][0])}, {fmt(c['ci'][k][1])}]"


def _nf(c):
    return f"{c['n_fam']}†" if c["n_fam"] < 5 else str(c["n_fam"])


def _pair_cols(p):
    if p is None:
        return "- | - | -"
    dm, md = p["diff_median"], p["median_of_diffs"]
    return (f"{fmt(dm['point'])} [{fmt(dm['ci'][0])}, {fmt(dm['ci'][1])}] | {fmt(md['point'])} [{fmt(md['ci'][0])}, {fmt(md['ci'][1])}] | {p['word']}")


HDR_MAIN = ("| estimator | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] | "
            "against {ref}: difference of the medians [95% CI] | against {ref}: median of per-object differences [95% CI] | word |\n|---|---|---|---|---|---|---|---|---|---|")


def main_table(title, proto, line, order, cell_idx, pair_idx):
    L = [f"## {title}", "", HDR_MAIN.format(ref="S")]
    for e in order:
        c = cell_idx.get((proto, e, line, "all", "all objects"))
        if c is None:
            continue
        p = None if e == "S" else pair_idx.get((proto, e, "S", line))
        L.append(f"| {e} | {c['n']} | {_nf(c)} | {_one(c, 'median_ape')} | {_one(c, 'mean_ape')} | {_one(c, 'p90_ape')} | {_one(c, 'median_signed')} | {_pair_cols(p)} |")
    L.append("")
    return L


def compact(title, proto, table, cols, what, cell_idx, specs):
    L = [f"## {title}", "", "| subset | n obj | n fam | " + " | ".join(cols) + " |", "|---|---|---|" + "---|" * len(cols)]
    for t, label, _ in specs:
        if t != table:
            continue
        base = cell_idx.get((proto, "S", "primary", t, label))
        if base is None:
            continue
        cells = [cell_idx.get((proto, e, "primary", t, label)) for e in cols]
        L.append(f"| {label} | {base['n']} | {_nf(base)} | " + " | ".join("" if c is None else _one(c, what) + ("" if c["n"] == base["n"] else f" (n={c['n']})") for c in cells) + " |")
    L.append("")
    return L


def render(ctx):
    cell_idx, pair_idx, sel, gates, specs = ctx["cell_idx"], ctx["pair_idx"], ctx["selection"], ctx["gates"], ctx["specs"]
    X, B = sel["X"], ctx["B"]
    cnt = gates["counts"]
    L = ["# Stage K1 tables: density estimators at the true volume, new food and seen food", "",
         "Generated by `pipeline/eval/par_kcal_est.py` (run `run_py.sh mod par_kcal_est run`); every number below comes from `pred.csv` and `tables.json` of this folder.",
         "APE = 100 |predicted mass / true mass - 1| (percent) at the TRUE volume and the TRUE name, so it is the density error; signed = 100 (predicted / true - 1). "
         f"Intervals: 95 % percentile bootstrap over whole families, {B} resamples, `numpy.random.default_rng({SEED})`; a paired comparison uses the SAME family draws "
         "for both arms. † = fewer than 5 families in the cell (the interval is not meaningful). Paired columns: estimator minus the reference, in percentage points of "
         "median APE; word: BETTER only when the interval of the difference of the medians lies entirely below 0 AND the median of the per-object APE differences is negative, "
         "WORSE the mirror image, DISAGREE when the two point estimates have opposite signs, otherwise NO RESOLVABLE DIFFERENCE.", "",
         f"Universe (amendment A1): {cnt['with_truth']} development objects ({cnt['removed_total']} of {cnt['pool_records']} pool objects removed by the loader), "
         f"{cnt['primary']} primary in {cnt['families_primary']} families (family = category); {cnt['suspect']} `mass_suspect` objects never train and form the second line. "
         "Protocols: NEW FOOD = leave-one-family-out, SEEN FOOD = leave-one-object-out (the held-out object never trains, its category mates do). "
         "SEEN FOOD figures are cross-validated figures, not held-out ones.", "",
         f"Estimators compared with S by the selection rule under NEW FOOD: {sel['n_candidates_compared']} ({', '.join(CANDIDATES)}). No multiplicity correction is applied.", ""]
    L += ["## Estimators", "", "| estimator | definition | fitted constants (fit on all families) | compared by the selection rule |", "|---|---|---|---|"]
    for e in ["S", "F"] + CANDIDATES + ["D(X)", "Dsh(X)"] + DIAGNOSTIC:
        nc = ctx["nconst"].get(e, "")
        L.append(f"| {e} | {DESC[e]} | {nc} | {'yes' if e in CANDIDATES else ('reference' if e in ('S', 'F') else ('no (X = S or the selected X)' if e in ('D(X)', 'Dsh(X)') else 'no (diagnostic)'))} |")
    L.append("")
    new_order = ["S"] + CANDIDATES + DIAGNOSTIC
    seen_order = ["S", "F"] + CANDIDATES + ["D(S)", "Dsh(S)"] + ([f"D({X})", f"Dsh({X})"] if X != "S" else []) + DIAGNOSTIC
    L += main_table("T1 NEW FOOD (leave-one-family-out), primary objects: every estimator against the shipped rule S", "NEW", "primary", new_order, cell_idx, pair_idx)
    L += ["D(S) and Dsh(S) under NEW FOOD equal S exactly (no training object of the category; gate G3), so they are not listed.", ""]
    L += main_table("T1b NEW FOOD, with the suspect objects (second line)", "NEW", "with_suspect", new_order, cell_idx, pair_idx)
    L += main_table("T2 SEEN FOOD (leave-one-object-out), primary objects: every estimator against the shipped rule S", "SEEN", "primary", seen_order, cell_idx, pair_idx)
    L += main_table("T2b SEEN FOOD, with the suspect objects (second line)", "SEEN", "with_suspect", seen_order, cell_idx, pair_idx)
    xs = ["S"] + ([X] if X != "S" else [])
    for line, ttl in (("primary", "T2c SEEN FOOD, primary objects: D(X) and Dsh(X) against their own X"), ("with_suspect", "T2d SEEN FOOD, with the suspect objects: D(X) and Dsh(X) against their own X")):
        L += [f"## {ttl}", "", HDR_MAIN.format(ref="X")]
        for x in xs:
            for e in (x, f"D({x})", f"Dsh({x})"):
                c = cell_idx.get(("SEEN", e, line, "all", "all objects"))
                p = None if e == x else pair_idx.get(("SEEN", e, x, line))
                L.append(f"| {e} | {c['n']} | {_nf(c)} | {_one(c, 'median_ape')} | {_one(c, 'mean_ape')} | {_one(c, 'p90_ape')} | {_one(c, 'median_signed')} | {_pair_cols(p)} |")
        L.append("")
    L += ["## T3 The selection rule (0.6, applied to the NEW FOOD primary line) and the freeze plan (A2 item 3)", "",
          f"Estimators compared with S: {sel['n_candidates_compared']}. BETTER than S: {', '.join(sel['better']) if sel['better'] else 'none'}. "
          f"Result for foods without a measured row: X = {X}" + ("" if X != "S" else " (no estimator beats the shipped table at the level of a new food)") + ".", "",
          "| estimator | median APE (point) | fitted constants | difference of the medians against S [95% CI] | median of per-object differences [95% CI] | word |", "|---|---|---|---|---|---|"]
    for r in sorted(sel["candidates"], key=lambda r: r["median_ape"]):
        dm, md = r["diff_median"], r["median_of_diffs"]
        L.append(f"| {r['estimator']} | {fmt(r['median_ape'])} | {r['fitted_constants']} | {fmt(dm['point'])} [{fmt(dm['ci'][0])}, {fmt(dm['ci'][1])}] | {fmt(md['point'])} [{fmt(md['ci'][0])}, {fmt(md['ci'][1])}] | {r['word']} |")
    def _w(ws):
        return "; ".join(f"{w} {len(v)}" + (f" ({', '.join(v)})" if v else "") for w, v in ws.items())
    nc = sel["n_candidates_compared"]
    L += ["", f"Words against S under NEW FOOD, {nc} comparisons: {_w(sel['words_new_food'])}.",
          f"Words against S under SEEN FOOD, the same {nc} estimators: {_w(sel['words_seen_food'])}. Reference F and the measured-row estimators under SEEN FOOD: "
          f"{'; '.join(f'{e} {w}' for e, w in sel['words_seen_food_measured_and_reference'].items())}."]
    d = sel["dsh"]
    L += ["", f"Dsh(X) against X under SEEN FOOD, X = {X}: difference of the medians {fmt(d['diff_median']['point'])} [{fmt(d['diff_median']['ci'][0])}, {fmt(d['diff_median']['ci'][1])}], "
          f"median of per-object differences {fmt(d['median_of_diffs']['point'])} [{fmt(d['median_of_diffs']['ci'][0])}, {fmt(d['median_of_diffs']['ci'][1])}], word {d['word']}. "
          f"By the criterion of amendment A2 item 3, Dsh(X) {'is to be frozen (word BETTER)' if d['freeze_criterion_met'] else 'is not to be frozen (word not BETTER): X alone'}; "
          "nothing is frozen by this stage.", ""]
    short_new = ctx["short_new"]
    short_seen = ctx["short_seen"]
    for proto, short, tag in (("NEW", short_new, "NEW FOOD"), ("SEEN", short_seen, "SEEN FOOD")):
        for table, tname in (("kind", "shipped kind"), ("food_group", "FNDDS food group (first digit of the object's own food code)"), ("easy", "EASY-DEV against the rest")):
            L += compact(f"T4 {tag}, by {tname}: median APE [95% CI], primary objects", proto, table, short, "median_ape", cell_idx, specs)
            L += compact(f"T4 {tag}, by {tname}: median signed error [95% CI], primary objects", proto, table, short, "median_signed", cell_idx, specs)
    L += ["The by-subset tables list the shortlist only (S, the best candidates of the protocol, and under SEEN FOOD F, D and Dsh); every estimator has every cell in `tables.json`.", ""]
    A = ctx["alldata"]
    for Xn, blk in A["dsh"].items():
        L += [f"## T5 Candidate table (not a freeze): the rows Dsh({Xn}) would hold when built from all primary objects", "",
              f"X = {Xn}. Built from {A['built_from']}. Variance of ln(true / X) over all primary objects, one-way random-effects estimate: between families t2 = {fmt(blk['t2'], 4)} "
              f"(sd {fmt(blk['sd_between'], 3)}), within families s2 = {fmt(blk['s2'], 4)} (sd {fmt(blk['sd_within'], 3)}); w = n t2 / (n t2 + s2) runs from {fmt(blk['w_min'], 3)} "
              f"to {fmt(blk['w_max'], 3)} (median {fmt(blk['w_median'], 3)}) over {blk['n_categories']} categories. Densities in g/mL; m = mean of ln(true / X) over the "
              "category's objects; shrunk density = X exp(w m).", "",
              "| category | name | n | geometric-mean true density | X density | m | w | shrunk density |", "|---|---|---|---|---|---|---|---|"]
        for r in blk["rows"]:
            L.append(f"| {r['category']} | {r['name']} | {r['n']} | {fmt(r['gm_true_density'], 3)} | {fmt(r['X_density'], 3)} | {fmt(r['m_ln_true_over_X'], 3)} | "
                     f"{fmt(r['w'], 3)} | {fmt(r['shrunk_density'], 3)} |")
        L.append("")
    cf = A["class_factors"]
    L += ["## T6 Class factors fitted on all primary families (candidate, not a freeze)", "",
          f"K = {fmt(cf['K'], 3)} g/mL; C1a factor = {fmt(cf['C1a'], 3)}. A class with fewer than {MIN_FAM} families is not used (the estimator backs off to K, or to the all-family factor).", "",
          "| estimator | class | n families | median | used |", "|---|---|---|---|---|"]
    for est in ("Mk", "Mg", "C1k", "C1g", "Sk", "Sg"):
        for c, dd in cf[est]["classes"].items():
            L.append(f"| {est} | {c} | {dd['n_families']} | {fmt(dd['median'], 3)} | {'yes' if dd['used'] else 'no (back-off)'} |")
    L.append("")
    return "\n".join(L)


# ======================================================================= run ==============================================================
def _write_pred(objs, dens, scores, path):
    with open(path, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["protocol", "estimator", "id", "category", "family", "mass_suspect", "pred_density", "pred_mass", "ape", "signed"])
        for (proto, e) in sorted(dens, key=lambda k: (k[0], ORDER_ALL.index(k[1]) if k[1] in ORDER_ALL else 99, k[1])):
            sc = scores[(proto, e)]
            for i, o in enumerate(objs):
                ok = bool(sc.ok[i])
                w.writerow([proto, e, o["id"], o["category"], o["family"], o["mass_suspect"], dens[(proto, e)][i] if ok else "", sc.mass[i] if ok else "",
                            sc.ape[i] if ok else "", sc.signed[i] if ok else ""])


ORDER_ALL = ["S", "F"] + CANDIDATES + ["D(S)", "Dsh(S)"] + DIAGNOSTIC


def _sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def run(out: Path = OUT_DIR, B: int = B_BOOT) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    u, objs = build_universe()
    prim = [o for o in objs if not o["mass_suspect"]]
    dens, folds = {}, {}
    for proto in ("NEW", "SEEN"):
        ests = ["S"] + CANDIDATES + DIAGNOSTIC + ["D(S)", "Dsh(S)"] + (["F"] if proto == "SEEN" else [])
        res, info = run_protocol(objs, proto, ests)
        folds[proto] = info
        for e, v in res.items():
            dens[(proto, e)] = v
    scores = {k: Scores(objs, v) for k, v in dens.items()}
    # ---- selection rule on the NEW FOOD primary line
    pnew = {e: paired(objs, scores[("NEW", e)], scores[("NEW", "S")], "primary", B) for e in CANDIDATES}
    fit_all = Fit(prim)
    nconst = {e: n_constants(e, fit_all) for e in ["S", "F"] + CANDIDATES + DIAGNOSTIC}
    score = {e: float(np.median(scores[("NEW", e)].ape[[i for i, o in enumerate(objs) if not o["mass_suspect"]]])) for e in CANDIDATES}
    selection = apply_rule(pnew, score, nconst)
    X = selection["X"]
    if X != "S":                                           # D(X) and Dsh(X) for the selected X (X is known only after the NEW FOOD scoring)
        for proto in ("NEW", "SEEN"):
            res, _ = run_protocol(objs, proto, [f"D({X})", f"Dsh({X})"])
            for e, v in res.items():
                dens[(proto, e)] = v
                scores[(proto, e)] = Scores(objs, v)
    for e in (f"D({X})", f"Dsh({X})") if X != "S" else ():
        nconst[e] = nconst[X]
    # ---- cells and paired comparisons
    specs = subset_specs(objs)
    cells, cell_idx, cache = [], {}, {}
    for (proto, e), sc in sorted(scores.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        key = tuple(dens[(proto, e)])
        for spec in specs:
            for line in ("primary", "with_suspect"):
                ck = (key, spec[0], spec[1], line)
                if ck in cache:
                    c = dict(cache[ck], id=f"{proto}|{e}|{line}|{spec[0]}|{spec[1]}", protocol=proto, estimator=e)
                else:
                    c = make_cell(objs, sc, scores[(proto, "S")], spec, line, B, proto, e)
                    if c is not None:
                        cache[ck] = c
                if c is None:
                    continue
                cells.append(c)
                cell_idx[(proto, e, line, spec[0], spec[1])] = c
    pairs, pair_idx = [], {}
    todo = []
    for proto in ("NEW", "SEEN"):
        for e in sorted({k[1] for k in scores if k[0] == proto}):
            if e != "S":
                todo.append((proto, e, "S"))
    xs = ["S"] + ([X] if X != "S" else [])
    for x in xs:
        for e in (f"D({x})", f"Dsh({x})"):
            if x != "S":
                todo.append(("SEEN", e, x))
    pcache = {}
    for proto, e, ref in todo:
        for line in ("primary", "with_suspect"):
            pk = (tuple(dens[(proto, e)]), tuple(dens[(proto, ref)]), line)
            if pk not in pcache:
                pcache[pk] = paired(objs, scores[(proto, e)], scores[(proto, ref)], line, B)
            r = dict(pcache[pk], protocol=proto, estimator=e, against=ref, line=line)
            pairs.append(r)
            pair_idx[(proto, e, ref, line)] = r
    # ---- the freeze plan (A2 item 3)
    dsh = pair_idx[("SEEN", f"Dsh({X})", X, "primary")]
    selection["dsh"] = {"X": X, "estimator": f"Dsh({X})", "against": X, "protocol": "SEEN", "line": "primary", "word": dsh["word"], "diff_median": dsh["diff_median"],
                        "median_of_diffs": dsh["median_of_diffs"], "freeze_criterion_met": dsh["word"] == "BETTER"}
    selection["freeze_plan"] = (f"re-pricing function would use {'Dsh(' + X + ')' if selection['dsh']['freeze_criterion_met'] else X} with rows built from all primary objects "
                                "(a candidate for the planner's review: nothing is frozen by this stage)"
                                if X != "S" or selection["dsh"]["freeze_criterion_met"] else "shipped table S unchanged (no estimator beats it for a new food; Dsh(S) is not better than S for a seen food)")
    selection["rule"] = ("0.6: an estimator replaces S only if the interval of the paired difference (estimator minus S, difference of the medians, NEW FOOD primary line) lies "
                         "entirely below 0 and the median of the per-object differences is negative; among several the lowest median APE, then the fewest fitted constants. "
                         "A2 item 3: Dsh(X) is to be frozen only if, under SEEN FOOD, it is BETTER than X by the same criterion.")
    def _count(proto):
        es = [k[1] for k in scores if k[0] == proto]
        return {"scored_in_total_including_S": len(es), "candidates_compared_with_S": sum(e in CANDIDATES for e in es),
                "own_composition_diagnostics": sum(e in DIAGNOSTIC for e in es), "reference_F": int("F" in es),
                "measured_row_estimators_D_Dsh": sum(e.startswith("D(") or e.startswith("Dsh(") for e in es)}
    selection["n_estimators_scored"] = {"NEW": _count("NEW"), "SEEN": _count("SEEN")}
    seen_rows = [{"estimator": e, "word": pair_idx[("SEEN", e, "S", "primary")]["word"]} for e in CANDIDATES]
    selection["words_seen_food"] = words_by(seen_rows)
    selection["words_seen_food_measured_and_reference"] = {e: pair_idx[("SEEN", e, "S", "primary")]["word"] for e in ["F", "D(S)", "Dsh(S)"] + ([f"D({X})", f"Dsh({X})"] if X != "S" else [])}
    selection["diagnostics_not_counted"] = DIAGNOSTIC
    # shortlists for the by-subset tables: S and the best candidates of the protocol
    def best(proto, n):
        pool = [e for e in CANDIDATES if (proto, e, "primary", "all", "all objects") in cell_idx]
        return sorted(pool, key=lambda e: cell_idx[(proto, e, "primary", "all", "all objects")]["point"]["median_ape"])[:n]
    short_new = list(dict.fromkeys(["S"] + best("NEW", 3) + ([X] if X != "S" else [])))
    short_seen = list(dict.fromkeys(["S", "F", "D(S)", "Dsh(S)"] + ([f"D({X})", f"Dsh({X})"] if X != "S" else []) + best("SEEN", 2)))
    alldata = build_alldata(prim, xs)
    alldata["note"] = ("CANDIDATE table for the planner's review, NOT a freeze. Rows Dsh(X) would hold when built from all primary objects; t2 and s2 are the in-sample "
                       "one-way random-effects estimates of ln(true / X) over all primary objects. The freeze, if any, is a dated section of the document.")
    gates = build_gates(objs, dens, cell_idx, folds, u, B)
    ctx = {"cell_idx": cell_idx, "pair_idx": pair_idx, "selection": selection, "gates": gates, "specs": specs, "B": B, "nconst": dict(nconst, **{"D(X)": "-", "Dsh(X)": "-"}),
           "short_new": short_new, "short_seen": short_seen, "alldata": alldata}
    _write_pred(objs, dens, scores, out / "pred.csv")
    meta = {e: {"description": DESC.get(e, DESC["D(X)"] if e.startswith("D(") else DESC["Dsh(X)"]), "fitted_constants": nconst.get(e), "in_selection": e in CANDIDATES} for e in dict.fromkeys(k[1] for k in scores)}
    (out / "tables.json").write_text(json.dumps({"seed": SEED, "B": B, "X": X, "estimators": meta, "shortlists": {"NEW": short_new, "SEEN": short_seen}, "cells": cells, "paired": pairs}, indent=1) + "\n")
    (out / "tables.md").write_text(render(ctx))
    (out / "selection.json").write_text(json.dumps(selection, indent=1) + "\n")
    (out / "table_alldata.json").write_text(json.dumps(alldata, indent=1) + "\n")
    gates["code_sha256"] = _sha(__file__)
    gates["inputs_sha256"] = {str(p.relative_to(ROOT)): _sha(p) for p in (K0A_DIR / "rows.csv", K0A_DIR / "tables.json")}
    (out / "gates.json").write_text(json.dumps(gates, indent=1, default=str) + "\n")
    print(f"K1: {len(objs)} objects ({len(prim)} primary), {len(cells)} cells, {len(pairs)} paired comparisons, all gates pass={gates['all_pass']}")
    print(f"estimators compared with S by the selection rule (NEW FOOD): {selection['n_candidates_compared']}; BETTER: {selection['better']}; X = {X}; "
          f"Dsh({X}) against {X} under SEEN FOOD: {selection['dsh']['word']} (freeze criterion met: {selection['dsh']['freeze_criterion_met']})")
    return gates


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", nargs="?", default="run", choices=["run"])
    ap.add_argument("--out", default=str(OUT_DIR))
    ap.add_argument("--boot", type=int, default=B_BOOT)
    a = ap.parse_args(argv)
    run(Path(a.out), a.boot)


if __name__ == "__main__":
    sys.exit(main())
