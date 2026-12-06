"""PAR/kcal stage K7a: VERSION 2 of the re-pricing function, developed after the look (docs/KCAL_STAGE.md amendment A4 and section 7).

Version 1 (freeze commit 56eeedee, results/par_kcal/frozen/) is not touched by this module.  Version 2 differs in three things:
  * the universe U2: the 184 development objects of the sanctioned loader plus the 59 objects of results/par_kcal/frozen/heldout_ids.json (G1 27, G2 19, G3 13), 243 pool
    objects, every one of them development data of version 2;
  * the mass population: an object is `mass_ok` when its pool record does not carry the audit flag `cat_density`; mass fits (table rows, variance components, the
    candidate estimators) use mass-ok objects only (version 1 used the objects without `mass_suspect`, the union of the flags `cat_density` and `atwater`);
  * the families of U2 are those of the merge map of 0.3 applied to the categories PRESENT IN U2 (the map joins, for instance, chicken breast, thighs and wings), so a family
    of U2 can hold several categories.  `par_kcal_est.Fit` asserts one name per family; this module hands it objects whose `name` is the family label (no estimator reads the
    name) and keeps the real names for the rows of the table, one name per CATEGORY (asserted).

TEST DISCIPLINE.  The pool index is read only through `read_pool_v2`: it takes the ids to read and the allow-list, raises on any id that is not on the list, records every id
it was asked for (`requested_ids`), delegates the reading of the records to `par_kcal_heldout.read_pool_records` (which returns exactly the requested records) and reads the
`audit_flags` of exactly the same ids.  The allow-list is exactly the 243 ids of U2 and is bound to a hard-coded sha256.  The 102 other held-out pool meshes (MAIN's new sealed
set) are never requested; this module never opens a scene, a `c2_` file, the train development set or a bowl.  Names of the 11 TEST categories are priced inside
`guards_lifted` (the sanctioned lift of par_kcal_heldout, restored on exit); no existing module is edited.

API for later stages: load_union, assemble_union, read_pool_v2, requested_ids, build_table_v2 (+ P.price / P.price_modes work on its tables unchanged), fit_on, view_train,
view_pop, residual_records, halfwidths_from_records, cv_coverage_eval, flag_counts, guards_lifted, families_of_universe.

Stage K7b (names, the function of version 2, the freeze check, the batch command) adds: DESCRIBING_WORDS, STEPS_IN_FORCE, shipped_kind, resolve_trace, resolve_row (steps (a) to (d) and the
guard of amendment A4 item 6), price_v2 and price_modes_v2 (density from the resolved row, kcal lookups on the name AS GIVEN, the shipped rule S when no row), load_resid_v2 and conv_h_v2
(ranges with a volume arm), verify_v2 (every hash of results/par_kcal/v2/FREEZE_V2.json), price_rows / price_csv and the command line:
    run_py.sh mod par_kcal_v2 verify
    run_py.sh mod par_kcal_v2 price-csv --version 1|2 --in IN.csv --out OUT.csv [--aliases ALIASES.csv]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from eval import par_kcal_e100 as E100
from eval import par_kcal_est as E
from eval import par_kcal_heldout as H
from eval import par_kcal_price as P
from eval import par_kcal_truth as T

ROOT = T.ROOT
RES = T.RES
K7_DIR = RES / "k7"
CAND_DIR = RES / "v2_candidate"
TABLE_JSON = CAND_DIR / "table.json"
TABLE_SHA = CAND_DIR / "table.sha256.txt"
VERSION = ("par_kcal_price table version 2 CANDIDATE, developed after the look (nothing in it is frozen; the freeze of version 2 is a later dated section of "
           "docs/KCAL_STAGE.md)")
ORIGINS = ("development", "G1", "G2", "G3")
EXPECTED_COUNTS = {"development": 184, "G1": 27, "G2": 19, "G3": 13}
EXPECTED_TOTAL = 243
ALLOWED_SHA256 = "1231da501de86f15e935f500ad1057f5bd80a4ff572e67e96a0eba9a6b0e1aaf"      # sha256 of the sorted ids of the 243 allowed objects, one per line (the allow-list is bound to it)
POPULATIONS = ("mass_ok", "all_weighed", "no_mass_suspect")
POP_FLAG = {"mass_ok": "mass_ok", "all_weighed": None, "no_mass_suspect": "primary_v1"}
POP_TEXT = {"mass_ok": "mass-ok objects (no cat_density flag): the primary line of version 2",
            "all_weighed": "all weighed objects",
            "no_mass_suspect": "objects without mass_suspect (the definition of sections 1 to 3)"}
LEVELS = (0.5, 0.8, 0.9)
SEEN_TXT = "SEEN FOOD: leave-one-object-out, mode dsh"
NEW_TXT = "NEW FOOD: leave-one-family-out, every mode equals S"
SPECS = [  # quantity, source, residual column, protocol text, population key
    ("mass", "row", "r_mass_seen_dsh", SEEN_TXT, "pop_mass"), ("mass", "shipped rule", "r_mass_new", NEW_TXT, "pop_mass"),
    ("kcal_e0", "row", "r_kcal_e0_seen_dsh", SEEN_TXT, "pop_kcal"), ("kcal_e0", "shipped rule", "r_kcal_e0_new", NEW_TXT, "pop_kcal"),
    ("kcal_e1", "row", "r_kcal_e1_seen_dsh", SEEN_TXT, "pop_kcal"), ("kcal_e1", "shipped rule", "r_kcal_e1_new", NEW_TXT, "pop_kcal")]
EXTRA = [("mass", "row, mode d (extra)", "r_mass_seen_d", "SEEN FOOD: leave-one-object-out, mode d", "pop_mass"),
         ("kcal_e0", "row, mode d (extra)", "r_kcal_e0_seen_d", "SEEN FOOD: leave-one-object-out, mode d", "pop_kcal"),
         ("kcal_e1", "row, mode d (extra)", "r_kcal_e1_seen_d", "SEEN FOOD: leave-one-object-out, mode d", "pop_kcal")]


# ============================================================ the allow-list reader ================================================================
_REQUESTED: set = set()


def requested_ids() -> frozenset:
    """Every pool id that has been passed (and accepted) by `read_pool_v2` in this process."""
    return frozenset(_REQUESTED)


def reset_requests() -> None:
    _REQUESTED.clear()


def ids_sha256(ids) -> str:
    return hashlib.sha256(("\n".join(sorted(str(i) for i in ids)) + "\n").encode()).hexdigest()


def parse_flags(v) -> set:
    """The audit flags of a pool record (a list, a delimited string or a dict of booleans) as a set of names."""
    if v is None:
        return set()
    if isinstance(v, (list, tuple, set, frozenset)):
        return {str(x) for x in v}
    if isinstance(v, str):
        return {x for x in re.split(r"[;,|\s]+", v) if x}
    if isinstance(v, dict):
        return {str(k) for k, x in v.items() if x}
    raise TypeError(f"audit_flags of unexpected type {type(v)}")


def _read_flags(pool_path, want) -> dict:
    """`audit_flags` of exactly the ids in `want` (every other record is parsed for its id and dropped)."""
    want = set(want)
    got = {}
    with open(pool_path) as f:
        for line in f:
            if not line.strip():
                continue
            r = json.loads(line)
            rid = r.get("id")
            if rid in want:
                if rid in got:
                    raise ValueError(f"duplicate pool record for {rid}")
                got[rid] = r.get("audit_flags")
    missing = sorted(want - set(got))
    if missing:
        raise KeyError(f"{len(missing)} requested id(s) are not in the pool index (first: {missing[0]})")
    return got


def read_pool_v2(ids, allowed, pool_path=None) -> list:
    """The ONLY reader of the pool index of version 2.  `ids` must be a subset of `allowed` (PermissionError before anything is read otherwise); returns exactly the records of
    `ids` (the fields of par_kcal_truth._KEEP, plus `audit_flags`), sorted by id.  The request is recorded in `requested_ids()` only after the allow-list check."""
    want = [str(i) for i in ids]
    allow = {str(i) for i in allowed}
    extra = sorted(set(want) - allow)
    if extra:
        raise PermissionError(f"{len(extra)} requested pool id(s) are not on the allow-list of version 2 (first: {extra[0]})")
    pool = Path(pool_path) if pool_path else T.POOL_INDEX
    _REQUESTED.update(want)
    recs = H.read_pool_records(pool, want, allow)
    flags = _read_flags(pool, want)
    for r in recs:
        r["audit_flags"] = flags[r["id"]]
    return recs


def split_labels(split_path=None) -> dict:
    """{mesh id: split} of SPLIT_v2.json: ids and split labels only (nothing else of a mesh entry is kept)."""
    sp = json.loads(Path(split_path or T.SPLIT_V2).read_text())
    return {m["id"]: m["split"] for m in sp["meshes"]}


def families_of_universe(objs, split_path=None) -> dict:
    """category -> family label of the merge map of 0.3 applied to the categories present among `objs` (T.family_map)."""
    sp = json.loads(Path(split_path or T.SPLIT_V2).read_text())
    return T.family_map({o["category"] for o in objs}, sp["families"])


# ============================================================ the union universe U2 ================================================================
def assemble_union(dev_ids, heldout, pool_path=None, split_path=None, expected=EXPECTED_COUNTS, allowed_sha=None) -> dict:
    """Objects of U2 from the ids of the development universe and the held-out id lists: the allow-list is their union (checked against the expected counts and, when given,
    the hard-coded sha256); the pool is read through `read_pool_v2`; the objects are built by par_kcal_heldout.build_objects (= par_kcal_truth.make_objects and
    par_kcal_est.prepare, the helpers of the frozen stages) with the family map of U2.  Every object gets `origin`, `audit_flags`, `flag_cat_density`, `flag_atwater`,
    `flag_fill`, `mass_ok` (no cat_density flag) and `primary_v1` (no mass_suspect)."""
    origin = {str(i): "development" for i in dev_ids}
    for g in ("G1", "G2", "G3"):
        for e in heldout[g]:
            i = str(e["id"])
            if i in origin:
                raise ValueError(f"object {i} is in two groups")
            origin[i] = g
    cnt = Counter(origin.values())
    if expected is not None and dict(cnt) != dict(expected):
        raise ValueError(f"the allow-list has {dict(cnt)}, expected {dict(expected)}")
    allowed = frozenset(origin)
    if allowed_sha is not None and ids_sha256(allowed) != allowed_sha:
        raise ValueError("the allow-list differs from the hard-coded sha256")
    recs = read_pool_v2(sorted(allowed), allowed, pool_path)
    flags = {r["id"]: parse_flags(r.pop("audit_flags")) for r in recs}
    objs, no_truth = H.build_objects(recs, split_path=split_path, group_of=origin)
    if no_truth:
        raise ValueError(f"{len(no_truth)} object(s) of the allow-list have no weight or volume (first: {no_truth[0]['id']})")
    for o in objs:
        fl = flags[o["id"]]
        o["origin"] = origin[o["id"]]
        o["audit_flags"] = ";".join(sorted(fl))
        o["flag_cat_density"] = int("cat_density" in fl)
        o["flag_atwater"] = int("atwater" in fl)
        o["flag_fill"] = int("fill" in fl)
        o["mass_ok"] = int("cat_density" not in fl)
        o["primary_v1"] = int(not o["mass_suspect"])
    return {"objects": objs, "records": recs, "origin": origin, "allowed": allowed, "flags": flags, "counts": dict(cnt, total=len(origin))}


def load_union(freeze=None, verbose: bool = False, pool_path=None, split_path=None, heldout_path=None) -> dict:
    """U2: the 184 objects of the sanctioned development loader (par_kcal_truth.load_universe, the loader of every earlier stage) and the 59 objects of heldout_ids.json.
    FREEZE.json is validated first (par_kcal_heldout.validate_freeze); the guard that refuses TEST names is NOT lifted here (use `guards_lifted` around what prices them)."""
    freeze = freeze if freeze is not None else H.validate_freeze()
    u = T.load_universe(verbose=verbose) if pool_path is None else T.load_universe(pool_path=pool_path, split_path=split_path or T.SPLIT_V2, verbose=verbose)
    dev_ids = [r["id"] for r in u["objects"]]
    union = assemble_union(dev_ids, H.load_heldout_ids(heldout_path), pool_path=pool_path, split_path=split_path, allowed_sha=ALLOWED_SHA256)
    bad = 0
    by_id = {r["id"]: r for r in union["records"]}
    for r in u["objects"]:
        bad += sum(r[k] != by_id[r["id"]][k] for k in T._KEEP)
    union["loader_equivalence"] = {"development_records": len(u["objects"]), "fields_compared": len(T._KEEP), "mismatching_fields": int(bad)}
    union["freeze"] = freeze
    return union


def guards_lifted(freeze=None):
    """The sanctioned lift of the TEST-name guard (par_kcal_heldout.heldout_guards_lifted), restored on exit, also after an exception.  Validates FREEZE.json when none is given."""
    return H.heldout_guards_lifted(freeze if freeze is not None else H.validate_freeze())


# ============================================================ views of the object list =============================================================
def view_train(objs, flag):
    """Copies of `objs` for the functions of par_kcal_est that read `mass_suspect` as 'not in the training / scoring population' (run_protocol, make_cell, paired): the key is
    set to 1 for the objects whose `flag` is false (flag None: nobody is left out) and `name` is the family label (Fit asserts one name per family; no estimator reads it)."""
    return [dict(o, mass_suspect=(int(not o[flag]) if flag else 0), name=o["family"]) for o in objs]


def view_pop(objs, flag):
    """Copies of `objs` with `mass_suspect` = 1 for the objects outside the population `flag` (None: all weighed objects); names unchanged (cells and pairs only)."""
    return [dict(o, mass_suspect=(int(not o[flag]) if flag else 0)) for o in objs]


def fit_on(objs, flag):
    """par_kcal_est.Fit on the objects of `objs` whose `flag` is true (names replaced by the family label, see the module text)."""
    return E.Fit([dict(o, name=o["family"]) for o in objs if o[flag]])


# ============================================================ the table builder of version 2 =======================================================
def build_table_v2(objects, exclude_ids=(), flag="mass_ok") -> dict:
    """The Dsh(S) table of version 2 from the objects of `objects` whose `flag` is true (default: mass-ok), without the objects of `exclude_ids` (removed BEFORE anything is fitted:
    rows, t2 and s2 alike; leave-one-object-out or leave-one-family-out pricing).  Same schema and arithmetic as par_kcal_price.build_table (key = norm(name), n, d_row, d_s, m,
    w = n t2 / (n t2 + s2), d_shrunk = d_s exp(w m)); t2 and s2 are the between- and within-FAMILY variances of ln(true / S) by the one-way random-effects estimate.  A category
    holds one name (asserted)."""
    ex = {str(i) for i in exclude_ids}
    ids = [str(o["id"]) for o in objects]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate object ids")
    train = [o for o in objects if o.get(flag) and str(o["id"]) not in ex]
    names = defaultdict(set)
    for o in train:
        names[o["category"]].add(o["name"])
    bad = {c: sorted(n) for c, n in names.items() if len(n) != 1}
    if bad:
        raise ValueError(f"a category holds more than one name: {bad}")
    fit = E.Fit([dict(o, name=o["family"]) for o in train]) if train else None
    vc = fit.variance("S") if fit is not None else None
    rows: dict = {}
    for cat in (sorted(fit.by_cat) if fit is not None else []):
        lst = fit.by_cat[cat]
        n = len(lst)
        d_s = E.predict("S", fit, lst[0])
        m = sum(math.log(o["d_true"] / E.predict("S", fit, o)) for o in lst) / n
        w = E.shrink_weight(fit, "S", n)
        d_row = math.exp(sum(math.log(o["d_true"]) for o in lst) / n)
        name = next(iter(names[cat]))
        key = P.norm_name(name)
        if key in rows:
            raise ValueError(f"two categories normalise to the same key {key!r}")
        rows[key] = {"category": cat, "name": name, "n": n, "d_row": d_row, "d_s": d_s, "m": m, "w": w, "d_shrunk": d_s * math.exp(w * m)}
    return {"version": VERSION, "estimator": "Dsh(S)",
            "key_rule": "foodscan.density_table.norm(pool name); a name matches a row only by exact equality of the normalised strings",
            "built_from": f"{len(train)} objects (population {flag}), {len(rows)} categories", "n_objects": len(train), "n_categories": len(rows),
            "excluded_ids": sorted(i for i in ids if i in ex), "object_ids": sorted(str(o["id"]) for o in train),
            "t2": vc[0] if vc else None, "s2": vc[1] if vc else None, "rows": rows}


# ============================================================ residuals, half-widths, coverage ====================================================
def lr(pred, true):
    """ln(pred / true); None when either is missing or not positive."""
    if pred is None or true is None or not (math.isfinite(true) and true > 0 and pred > 0):
        return None
    return math.log(pred / true)


def residual_records(objs, flag="mass_ok") -> list:
    """For every object of `objs`: the function at the TRUE volume under SEEN FOOD (table built without the object: leave-one-object-out; modes dsh and d) and NEW FOOD (table
    built without the object's family: leave-one-family-out; every mode equals S): density, mass and kcal (E0, E1) residuals r = ln(predicted / true), as stage K3 did for the
    primary objects.  The tables are built from the objects whose `flag` is true.  Needs the TEST guard lifted when a name of a TEST category is priced (guards_lifted)."""
    fam_ids = defaultdict(list)
    for o in objs:
        fam_ids[o["family"]].append(o["id"])
    new_tab = {f: build_table_v2(objs, exclude_ids=ids, flag=flag) for f, ids in fam_ids.items()}
    recs = []
    for o in objs:
        seen = P.price_modes(o["name"], o["volume_ml"], build_table_v2(objs, exclude_ids=[o["id"]], flag=flag))
        new = P.price_modes(o["name"], o["volume_ml"], new_tab[o["family"]])
        kt = o["kcal"] if (math.isfinite(o["kcal"]) and o["kcal"] > 0) else None
        r = {"id": o["id"], "category": o["category"], "name": o["name"], "family": o["family"], "origin": o.get("origin"), "mass_ok": o.get("mass_ok"),
             "mass_suspect": o["mass_suspect"], "kind": o["kind"], "volume_ml": o["volume_ml"], "mass_true_g": o["mass_g"], "kcal_true": kt,
             "kcal100_e0": seen["s"]["kcal100_e0"], "kcal100_e1": seen["s"]["kcal100_e1"], "d_true": o["d_true"], "d_s": o["d_eff"],
             "dens_seen_dsh": seen["dsh"]["density_g_ml"], "dens_seen_d": seen["d"]["density_g_ml"], "dens_new": new["s"]["density_g_ml"],
             "seen_source": seen["dsh"]["density_source"], "seen_row_n": seen["dsh"]["row_n"]}
        for tag, res in (("seen_dsh", seen["dsh"]), ("seen_d", seen["d"]), ("new", new["s"])):
            r[f"r_mass_{tag}"] = lr(res["mass_g"], o["mass_g"])
            r[f"r_kcal_e0_{tag}"] = lr(res["kcal_e0"], kt)
            r[f"r_kcal_e1_{tag}"] = lr(res["kcal_e1"], kt)
        r["_new_modes_equal_diff"] = max(abs(new["dsh"]["mass_g"] - new["s"]["mass_g"]), abs(new["d"]["mass_g"] - new["s"]["mass_g"]))
        r["_new_all_shipped"] = all(new[m]["density_source"] == "shipped rule" for m in P.MODES)
        r["_new_s_minus_mass_ship"] = abs(new["s"]["mass_g"] - o["mass_ship"])
        recs.append(r)
    return recs


def set_populations(recs, mode="v2") -> None:
    """Marks, in place, which residual records enter the half-widths: v2 = mass on the mass-ok objects, kcal on the objects without mass_suspect; v1 = all records (the
    objects were selected by the caller)."""
    for r in recs:
        if mode == "v2":
            r["pop_mass"] = bool(r["mass_ok"])
            r["pop_kcal"] = not r["mass_suspect"]
        elif mode == "v1":
            r["pop_mass"] = r["pop_kcal"] = True
        else:
            raise ValueError(mode)


def cv_coverage_eval(build_abs, build_fam, eval_abs, eval_fam, level=P.LEVEL, B=T.B_BOOT, seed=T.SEED) -> dict:
    """Coverage of the half-width that each family of the EVALUATION set gets from the residuals of the OTHER families of the BUILD set (no object is used for its own
    quantile), with the 95 % percentile interval over resamples of whole families of the evaluation set (the draws of T._draw_counts).  With build == evaluation set it equals
    par_kcal_price.cv_coverage."""
    ba = np.asarray(build_abs, float)
    bf = np.asarray([str(x) for x in build_fam], dtype=object)
    ea = np.asarray(eval_abs, float)
    labels, inv = np.unique(np.asarray([str(x) for x in eval_fam], dtype=object), return_inverse=True)
    F = len(labels)
    cov = np.zeros(len(ea))
    for f in range(F):
        mine = inv == f
        h = P.halfwidth(ba[bf != labels[f]], level)
        cov[mine] = ea[mine] <= h
    cov_f = np.bincount(inv, weights=cov, minlength=F)
    n_f = np.bincount(inv, minlength=F).astype(float)
    counts = T._draw_counts(F, B, seed)
    share = (counts @ cov_f) / (counts @ n_f)
    return {"n": int(len(ea)), "n_families": int(F), "n_covered": int(cov.sum()), "share": float(cov.sum() / len(ea)),
            "ci": [float(np.percentile(share, 2.5)), float(np.percentile(share, 97.5))], "level": level}


def halfwidths_from_records(recs, version=VERSION, B=T.B_BOOT, with_all_weighed=True) -> tuple:
    """The six half-widths (80 % nominal, log scale, split-conformal) and the cross-family coverage at 50, 80 and 90 % nominal from residual records marked by
    `set_populations`: source `row` from the SEEN FOOD residuals (mode dsh), source `shipped rule` from the NEW FOOD residuals; quantity mass on the records with `pop_mass`,
    kcal on those with `pop_kcal` (records without a kcal value are left out of the kcal sets).  Returns (hw dict in the layout of results/par_kcal/k3/halfwidths.json, coverage
    rows); the coverage rows carry `basis` = 'declared population' and, with `with_all_weighed`, the same on all weighed records ('all weighed objects': the half-width of a family
    still comes from the other families of the declared population)."""
    hw = {"version": version, "rule": "h = the ceil((n + 1) x 0.8)-th smallest |r| of r = ln(predicted / true) at the true volume (split-conformal, 80 % nominal); "
          "a range for a value v is [v exp(-h), v exp(h)]", "level": 0.8, "half_widths": {}, "other_levels": {}, "extra_mode_d": {},
          "counts": {"records": len(recs), "mass_population": sum(bool(r["pop_mass"]) for r in recs), "kcal_population": sum(bool(r["pop_kcal"]) for r in recs),
                     "kcal_population_with_kcal": sum(bool(r["pop_kcal"]) and r["kcal_true"] is not None for r in recs),
                     "families": len({r["family"] for r in recs}),
                     "seen_food_objects_priced_by_the_shipped_rule_because_no_other_object_of_the_category": sum(bool(r["pop_mass"]) and r["seen_source"] == "shipped rule" for r in recs)}}
    cov_rows = []
    for q, src, col, proto, pk in SPECS + EXTRA:
        sel = [r for r in recs if r[pk] and r[col] is not None]
        absr, fams = [abs(r[col]) for r in sel], [r["family"] for r in sel]
        info = P.halfwidth_info(absr, 0.8)
        entry = {"quantity": q, "source": src, "protocol": proto, "residual_column": col, "n": info["n"], "quantile_index_k": info["k"], "level": 0.8, "h": info["h"],
                 "factor_down": math.exp(-info["h"]), "factor_up": math.exp(info["h"]), "median_abs_r": float(np.median(absr)), "n_families": len(set(fams)),
                 "population": "mass-ok objects" if pk == "pop_mass" else "objects without mass_suspect"}
        if (q, src, col, proto, pk) in EXTRA:
            hw["extra_mode_d"][f"{q}|{src}"] = entry
            continue
        hw["half_widths"][f"{q}|{src}"] = entry
        hw["other_levels"][f"{q}|{src}"] = {str(lv): P.halfwidth_info(absr, lv) for lv in LEVELS}
        for lv in LEVELS:
            cv = P.cv_coverage(absr, fams, lv, B)
            cov_rows.append({"basis": "declared population", "quantity": q, "source": src, "protocol": proto, "nominal": lv, "n_objects": cv["n"], "n_families": cv["n_families"],
                             "h_all": P.halfwidth(absr, lv), "n_covered": cv["n_covered"], "covered_share": cv["share"], "ci_lo": cv["ci"][0], "ci_hi": cv["ci"][1]})
            if with_all_weighed:
                ev = [r for r in recs if r[col] is not None]
                cw = cv_coverage_eval(absr, fams, [abs(r[col]) for r in ev], [r["family"] for r in ev], lv, B)
                cov_rows.append({"basis": "all weighed objects", "quantity": q, "source": src, "protocol": proto, "nominal": lv, "n_objects": cw["n"], "n_families": cw["n_families"],
                                 "h_all": P.halfwidth(absr, lv), "n_covered": cw["n_covered"], "covered_share": cw["share"], "ci_lo": cw["ci"][0], "ci_hi": cw["ci"][1]})
    return hw, cov_rows


def flag_counts(objs) -> list:
    """Counts of the audit flags by origin: objects, cat_density, atwater, both, fill, mass_suspect, mass_ok (rows for each origin and a total row)."""
    rows = []
    for g in list(ORIGINS) + ["all"]:
        sel = [o for o in objs if g == "all" or o["origin"] == g]
        rows.append({"origin": g, "objects": len(sel), "cat_density": sum(o["flag_cat_density"] for o in sel), "atwater": sum(o["flag_atwater"] for o in sel),
                     "both": sum(o["flag_cat_density"] and o["flag_atwater"] for o in sel), "fill": sum(o["flag_fill"] for o in sel),
                     "mass_suspect": sum(o["mass_suspect"] for o in sel), "mass_ok": sum(o["mass_ok"] for o in sel)})
    return rows


# ============================================================ stage K7b: names (amendment A4 item 6) ===============================================
# The list of describing words is fixed by amendment A4 item 6 and was not tuned on any pair list.  Words that change the FORM of the food are deliberately not in it.
DESCRIBING_WORDS = ("raw", "fresh", "ripe", "whole", "plain", "cooked", "baked", "roasted", "grilled", "boiled", "steamed", "small", "medium", "large", "red", "green", "yellow",
                    "white", "brown", "golden", "purple")
FORM_WORDS = ("slice", "sliced", "diced", "chopped", "shredded", "mashed", "piece", "chunk", "floret", "half", "wedge", "strip", "fried", "dried", "juice")
_DESCRIBING = frozenset(DESCRIBING_WORDS)
STEPS_ALL = ("a", "b", "c")                      # step (d) is 'no row: the shipped rule S'
STEPS_IN_FORCE = ("a", "b")                      # fixed by the rule of item 2 of the freeze text (docs/KCAL_STAGE.md 8.4): on MAIN's name lists step (c) sent 8 names to the row of another
#                                                  category and 1 to the row of the true category (results/par_kcal/k7/b_names_rule.json), so (c) is OUT; recorded in results/par_kcal/v2/FREEZE_V2.json
V1_COMMIT = "56eeedee"
V1_LABEL = f"version 1 (frozen, freeze commit {V1_COMMIT}; a name has a row only by equality of the normalised strings)"
V2_DIR = RES / "v2"
FREEZE_V2_JSON = V2_DIR / "FREEZE_V2.json"
V2_TABLE_JSON = V2_DIR / "table.json"
V2_TABLE_SHA = V2_DIR / "table.sha256.txt"
V2_HALFWIDTHS_JSON = V2_DIR / "halfwidths.json"
V2_RESID_CSV = V2_DIR / "resid_true_volume.csv"
V2_REQUIRED = ("results/par_kcal/v2/table.json", "results/par_kcal/v2/table.sha256.txt", "results/par_kcal/v2/halfwidths.json", "results/par_kcal/v2/resid_true_volume.csv",
               "pipeline/eval/par_kcal_v2.py", "results/par_kcal/frozen/FREEZE.json", "results/par_kcal/frozen/vol_logerr_dev.csv")


def v2_label(steps=None) -> str:
    st = STEPS_IN_FORCE if steps is None else tuple(steps)
    return f"version 2 (developed after the look, frozen; name resolution steps {', '.join(st)}, then the shipped rule)"


def shipped_kind(name) -> str:
    """The kind the shipped rule gives a name: the frozen `foodscan.density_table.infer_kind(name, None)`, the first step of `par_kcal_truth.price_true_volume` (its `kind` field)."""
    return T._frozen()["DT"].infer_kind(str(name), None)[0]


def _check_steps(steps) -> tuple:
    st = STEPS_IN_FORCE if steps is None else tuple(steps)
    bad = [s for s in st if s not in STEPS_ALL]
    if bad:
        raise ValueError(f"unknown resolution step(s) {bad}; the steps are {STEPS_ALL}")
    return st


def _alias_map(aliases) -> dict:
    """{norm(alias): norm(row name)} from a dict or an iterable of (alias, row_name) pairs (None gives {}); one normalised alias with two different row names raises ValueError."""
    out: dict = {}
    if not aliases:
        return out
    pairs = aliases.items() if hasattr(aliases, "items") else aliases
    for a, r in pairs:
        ka, kr = P.norm_name(a), P.norm_name(r)
        if not ka or not kr:
            raise ValueError(f"empty alias or row name: {a!r} -> {r!r}")
        if out.setdefault(ka, kr) != kr:
            raise ValueError(f"the alias {a!r} maps to two different row names")
    return out


def _guard(tr: dict) -> dict:
    """The guard of A4 item 6 for steps (b) and (c): the shipped rule must give the name the same kind as it gives the row's own name; otherwise no row (the candidate stays in the
    trace, `blocked` is set and `step` becomes None)."""
    row = tr["candidate"]
    tr["kind"], tr["row_kind"] = shipped_kind(tr["name"]), shipped_kind(row["name"])
    if tr["kind"] != tr["row_kind"]:
        tr["blocked"], tr["blocked_step"], tr["step"] = True, tr["step"], None
    return tr


def resolve_trace(name, table, aliases=None, steps=None) -> dict:
    """Name resolution of amendment A4 item 6 with its trace.  Steps in this order, stopping at the first that applies: (a) equality of the normalised strings of the name and the row's
    key; (b) an alias map supplied by the caller (alias -> row name), by equality of the normalised strings, when the row exists; (c) describing words: the words of the normalised name
    (the output of the frozen normaliser) are compared with the words of the row's key; a row matches when every word of the row's name is among the words of the name and every other word
    of the name is in DESCRIBING_WORDS; with several matching rows the one with the most words is taken, and with a tie none; (d) otherwise no row.  The guard (`_guard`) applies to (b)
    and (c): when it fails there is no row (the name is NOT tried against a later step).  Returns a dict: step ('a', 'b', 'c' or None), candidate (the row of the step that applied, also
    when the guard blocked it), candidate_key, blocked, blocked_step, tie, n_matching_rows, kind, row_kind (kinds only when the guard ran)."""
    st = _check_steps(steps)
    key = P.norm_name(name)
    rows = table["rows"]
    tr = {"name": name, "key": key, "steps": list(st), "step": None, "candidate_key": None, "candidate": None, "blocked": False, "blocked_step": None, "tie": False,
          "n_matching_rows": 0, "kind": None, "row_kind": None}
    if "a" in st and key in rows:
        tr.update(step="a", candidate_key=key, candidate=rows[key])
        return tr
    if "b" in st:
        target = _alias_map(aliases).get(key)
        if target is not None and target in rows:
            tr.update(step="b", candidate_key=target, candidate=rows[target])
            return _guard(tr)
    if "c" in st:
        words = set(key.split())
        found = []
        for k in sorted(rows):
            rw = set(k.split())
            if rw and rw <= words and (words - rw) <= _DESCRIBING:
                found.append((len(k.split()), k))
        tr["n_matching_rows"] = len(found)
        if found:
            best = max(n for n, _ in found)
            top = [k for n, k in found if n == best]
            if len(top) == 1:
                tr.update(step="c", candidate_key=top[0], candidate=rows[top[0]])
                return _guard(tr)
            tr["tie"] = True
    return tr


def resolve_row(name, table, aliases=None, steps=None) -> tuple:
    """(row or None, step) with step 'a', 'b', 'c' or None: see `resolve_trace`.  `steps` None = STEPS_IN_FORCE."""
    tr = resolve_trace(name, table, aliases, steps)
    return (tr["candidate"], tr["step"]) if tr["step"] else (None, None)


def price_modes_v2(name, volume_ml, table, aliases=None, steps=None) -> dict:
    """{mode: result} of version 2: the fields of `par_kcal_price.price_modes` plus `resolve_step` and `row_name`.  The density comes from the row that `resolve_row` finds (the reported
    volume times the shrunk or unshrunk row density), the kcal per 100 g are looked up for the name AS GIVEN (never the row's name), and a name without a row is priced by the shipped
    rule S.  The TEST-name guard is called first, as in par_kcal_price.price_modes: names of TEST categories are priced inside `guards_lifted` only.  The arithmetic is that of the
    unchanged function of stage K3, fed with a one-row table {norm(name): row}."""
    E100.check_name(name)
    row, step = resolve_row(name, table, aliases, steps)
    sub = {"rows": ({P.norm_name(name): row} if row is not None else {}), "version": table.get("version")}
    out = P.price_modes(name, volume_ml, sub)
    for m in out.values():
        m["resolve_step"] = step
        m["row_name"] = row["name"] if row is not None else None
    return out


def price_v2(name, volume_ml, table, aliases=None, mode="dsh", steps=None) -> dict:
    """Mass and kcal of `volume_ml` mL of `name` by version 2 (see `price_modes_v2`); mode dsh (primary), d or s."""
    if mode not in P.MODES:
        raise ValueError(f"mode must be one of {P.MODES}, got {mode!r}")
    return price_modes_v2(name, volume_ml, table, aliases, steps)[mode]


# ============================================================ stage K7b: ranges with a volume arm ===================================================
def _read_csv(path) -> tuple:
    """(field names, rows as dicts) of a csv file (read as bytes, so that the pool reader stays the only place that opens a file in this module)."""
    rd = csv.DictReader(io.StringIO(Path(path).read_bytes().decode("utf-8"), newline=""))
    return list(rd.fieldnames or []), list(rd)


def load_resid_v2(path=None) -> dict:
    """{residual column: numpy array} of results/par_kcal/v2/resid_true_volume.csv (the file lists all 243 objects): the mass columns hold the residuals of the mass-ok objects, the kcal
    columns those of the objects without mass_suspect with a kcal value, i.e. exactly the residuals that enter the half-widths (set_populations 'v2')."""
    fields, rows = _read_csv(path or V2_RESID_CSV)
    out = {}
    for c in [c for c in fields if c.startswith("r_")]:
        is_mass = c.startswith("r_mass")
        vals = []
        for r in rows:
            if r[c] in ("", None):
                continue
            ok = int(float(r["mass_ok"])) == 1 if is_mass else int(float(r["mass_suspect"])) == 0
            if ok:
                vals.append(float(r[c]))
        out[c] = np.array(vals, float)
    return out


def conv_h_v2(hw, resid, volerr, sensor, quantity, source, arm="C1", masks="gt") -> float:
    """Convolved half-width of a volume arm and the stage of version 2 (as par_kcal_heldout.conv_h does for version 1): the frozen volume log-errors of the same arm, sensor and mask source
    (`par_kcal_heldout.load_volerr()`) combined with the residuals of the half-width entry (quantity, source) of `load_resid_v2`."""
    col = hw["half_widths"][f"{quantity}|{source}"]["residual_column"]
    return P.conv_halfwidth(volerr[(arm, sensor, masks)], resid[col], P.LEVEL)


# ============================================================ stage K7b: the freeze check and the batch command =====================================
def verify_v2(freeze_path=None, root=None) -> dict:
    """Every sha256 listed in results/par_kcal/v2/FREEZE_V2.json must equal the file on disk, the required files must be listed, and the list of describing words and the steps in force
    recorded in it must equal the ones in this module.  Raises par_kcal_heldout.FreezeError otherwise."""
    root = Path(root) if root else ROOT
    fp = Path(freeze_path) if freeze_path else (root / "results" / "par_kcal" / "v2" / "FREEZE_V2.json")
    if not fp.is_file():
        raise H.FreezeError(f"{fp} is missing: version 2 is not frozen")
    rec = json.loads(fp.read_text())
    files = rec.get("files")
    if not isinstance(files, dict) or not files:
        raise H.FreezeError("FREEZE_V2.json lists no files")
    unlisted = [r for r in V2_REQUIRED if r not in files]
    if unlisted:
        raise H.FreezeError(f"FREEZE_V2.json does not list required file(s): {unlisted}")
    bad = []
    for rel in sorted(files):
        p = root / rel
        got = H.sha256_file(p) if p.is_file() else None
        if got != files[rel]:
            bad.append((rel, str(files[rel])[:12], (got or "missing")[:12]))
    if bad:
        raise H.FreezeError(f"{len(bad)} file(s) differ from FREEZE_V2.json (file, listed, on disk): {bad}")
    if list(rec.get("describing_words", [])) != list(DESCRIBING_WORDS):
        raise H.FreezeError("the list of describing words in FREEZE_V2.json differs from the module")
    if list(rec.get("steps_in_force", [])) != list(STEPS_IN_FORCE):
        raise H.FreezeError("the steps in force in FREEZE_V2.json differ from the module")
    return {"files": len(files), "steps_in_force": list(STEPS_IN_FORCE), "freeze_file_sha256": H.sha256_file(fp)}


OUT_COLS = ["mass_g", "density_g_ml", "density_source", "row_category", "row_n", "resolve_step", "shipped_kind", "shipped_mass_g", "kcal100_e0", "kcal_e0", "kcal100_e1", "kcal_e1",
            "mass_lo", "mass_hi", "version"]


def _cell(x) -> str:
    """Text of an output cell: floats by repr (round trip), None and non-finite numbers empty."""
    if x is None:
        return ""
    if isinstance(x, bool):
        return "1" if x else "0"
    if isinstance(x, int):
        return str(x)
    if isinstance(x, str):
        return x
    x = float(x)
    return repr(x) if math.isfinite(x) else ""


def price_rows(rows, version, table, hw, aliases=None, steps=None) -> list:
    """The output columns (as text, see OUT_COLS) for rows with `name` and `volume_ml`: version 1 = the frozen function (exact match of the normalised name only, `par_kcal_price.price_modes`
    mode dsh), version 2 = `price_modes_v2` mode dsh.  mass_lo and mass_hi = the 80 % range of the density stage alone at that volume (the half-width of `hw` for the density source,
    quantity mass).  A row that cannot be priced raises ValueError with its number (no partial result)."""
    if version not in (1, 2):
        raise ValueError("version must be 1 or 2")
    label = V1_LABEL if version == 1 else v2_label(steps)
    out = []
    for i, r in enumerate(rows, start=1):
        name = r["name"]
        try:
            if not str(name).strip():
                raise ValueError("empty name")
            vol = float(r["volume_ml"])
            if version == 1:
                res = P.price_modes(name, vol, table)["dsh"]
                step = "a" if res["density_source"] == "row" else ""
            else:
                res = price_modes_v2(name, vol, table, aliases, steps)["dsh"]
                step = res["resolve_step"] or ""
            lo, hi = P.range_for(res["mass_g"], P.half_width_of(hw, "mass", res["density_source"]))
        except (ValueError, TypeError) as e:
            raise ValueError(f"row {i} (name {name!r}, volume_ml {r.get('volume_ml')!r}): {e}") from e
        out.append({"mass_g": _cell(res["mass_g"]), "density_g_ml": _cell(res["density_g_ml"]), "density_source": res["density_source"], "row_category": res["row_category"] or "",
                    "row_n": _cell(res["row_n"]), "resolve_step": step, "shipped_kind": res["shipped_kind"], "shipped_mass_g": _cell(res["shipped_mass_g"]),
                    "kcal100_e0": _cell(res["kcal100_e0"]), "kcal_e0": _cell(res["kcal_e0"]), "kcal100_e1": _cell(res["kcal100_e1"]), "kcal_e1": _cell(res["kcal_e1"]),
                    "mass_lo": _cell(lo), "mass_hi": _cell(hi), "version": label})
    return out


def read_alias_pairs(path) -> list:
    """[(alias, row_name)] of a csv with the columns `alias` and `row_name`."""
    fields, rows = _read_csv(path)
    if "alias" not in fields or "row_name" not in fields:
        raise ValueError(f"{path}: the aliases file needs the columns alias and row_name")
    return [(r["alias"], r["row_name"]) for r in rows if (r["alias"] or "").strip()]


def price_csv(in_path, out_path, version, aliases_path=None) -> dict:
    """The batch command: a csv with the columns `name` and `volume_ml` (every other column is passed through unchanged) becomes a csv with the OUT_COLS added, in the order of the input.
    The frozen files are validated first (FREEZE.json of version 1 always; FREEZE_V2.json for version 2: pricing is refused when a hash differs).  Names of TEST categories are priced
    inside the sanctioned lift of the guard.  Deterministic: no clock, no random number, the same bytes for the same input."""
    version = int(version)
    if version not in (1, 2):
        raise ValueError("version must be 1 or 2")
    if version == 1 and aliases_path:
        raise ValueError("version 1 resolves a name by exact match only: an alias file can be given for version 2 only")
    freeze = H.validate_freeze()
    if version == 2:
        verify_v2()
        table, hw = P.load_table(V2_TABLE_JSON, V2_TABLE_SHA), json.loads(V2_HALFWIDTHS_JSON.read_text())
    else:
        table, hw = json.loads(H.TABLE_JSON.read_text()), json.loads(H.HALFWIDTHS_JSON.read_text())
    aliases = read_alias_pairs(aliases_path) if aliases_path else None
    _alias_map(aliases)                                                       # conflicts raise before anything is priced
    fields, rows = _read_csv(in_path)
    missing = [c for c in ("name", "volume_ml") if c not in fields]
    if missing:
        raise ValueError(f"{in_path}: missing column(s) {missing}; the input needs the columns name and volume_ml")
    clash = [c for c in OUT_COLS if c in fields]
    if clash:
        raise ValueError(f"{in_path}: the input already has column(s) {clash} that the command adds; rename them")
    from eval import par_kcal_rows as R                                       # no LLM endpoint, no cached answer can reach the kcal fallback (as in every earlier stage)
    R.hermetic(None)
    with H.heldout_guards_lifted(freeze):
        priced = price_rows(rows, version, table, hw, aliases)
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(fields + OUT_COLS)
    for r, p in zip(rows, priced):
        w.writerow([r[c] if r[c] is not None else "" for c in fields] + [p[c] for c in OUT_COLS])
    Path(out_path).write_bytes(buf.getvalue().encode("utf-8"))
    steps = Counter(p["resolve_step"] or "none" for p in priced)
    return {"version": version, "rows": len(priced), "rows_with_a_row": sum(p["density_source"] == "row" for p in priced), "resolve_steps": dict(steps), "out": str(out_path)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="PAR/kcal version 2 (developed after the look): verify the freeze, price a csv of (name, volume_ml) rows with version 1 or version 2")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("verify", help="check every hash of results/par_kcal/v2/FREEZE_V2.json")
    p = sub.add_parser("price-csv", help="price a csv with the columns name and volume_ml")
    p.add_argument("--version", type=int, choices=[1, 2], required=True)
    p.add_argument("--in", dest="inp", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--aliases", default=None, help="csv with the columns alias,row_name (version 2 only)")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "verify":
            r = verify_v2()
            print(f"FREEZE_V2.json OK: {r['files']} files match; steps in force {', '.join(r['steps_in_force'])}; sha256 of the freeze file {r['freeze_file_sha256']}")
            return 0
        r = price_csv(a.inp, a.out, a.version, a.aliases)
        print(f"priced {r['rows']} rows with version {r['version']}: {r['rows_with_a_row']} by a table row; resolve steps {r['resolve_steps']}; written to {r['out']}")
        return 0
    except (H.FreezeError, ValueError, OSError) as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
