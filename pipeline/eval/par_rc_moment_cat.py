"""par_rc_moment_cat: stage 3f of track PAR/recon (docs/RECON_MOMENT.md, note A3.6): ONE arm added to the scored study of stage 3, a fullness ratio measured on the OTHER items of the item's category.

    P_rhoc   = V_env(scan; pair a) x the median, over the OTHER items of the item's category in the same context (mask source, rung) and sensor, of rho_true(j) = true volume of j / V_env(true shape of j; pair a)
    P_rhoc_d = the same with the repaired envelope of note A3.1 (the delta of the scoring module for that item)
    PBc075   = the log blend of P_rhoc (weight 0.75) with MAIN's carve volume of the same cell

The arm was defined AFTER the look at the tables of stage 3 (note A3.6, appended to the doc before any number of the arm existed): every figure is a development figure, cross-validated by object.

It reuses the scoring module (`par_rc_moment_score`: its collection of cells and rows, `fold_constants`, `compose`, `score_context` = stage 1's Scorer, the words, `Rec`) and the core (`par_rc_moment`: `rho_true`, `blend_volumes`).
Nothing of either is edited or copied.  Truth enters ONLY as A3.6 defines: the ratios of the OTHER items, kappa of the scoring module (leave-one-category-out) for an item without another item, and the scoring.

    python par_rc_moment_cat.py run --cells DIR --rows CSV --r2a CSV --committed DIR --out DIR [--B 10000]
    python par_rc_moment_cat.py g5 --a DIR --b DIR                       (byte comparison of a second, separate run; writes the G5 line into DIR/gates_cat.json)

Outputs (DIR): items_cat.csv (one row per context, cell and new arm), cells_cat.csv (every number of the tables in long form), tables_cat.md, gates_cat.json.

READINGS (what the brief and the note leave open; the tables repeat the ones that matter).
R1  Pair.  The three new arms are at pair a for every item (A3.6 point 3).  The reference arms P_envk, P_rho, PO_rho of the tables are the declared arms at p*(category); all 21 categories chose a in the committed scoring
    (gate `pair` checks that the declared arms equal their `@a` arms to the last bit, so the references are pair-a arms too).
R2  The other items of an item i are the rows of the same context, the same sensor and the same category with ANOTHER OBJECT (leave-one-object-out; in the DEV rows every scene has its own object, so this is leave-one-item-out);
    a row whose rho_true is not finite and positive does not count.  The median is the median of the numbers rho_true(j).
R3  Fallback.  An item without another item takes kappa of the scoring module (`consts["kappa"][context]["a"][(category, sensor)]`, leave-one-category-out; the number P_envk uses) in the place of the median and is marked
    `fallback`.  For P_rhoc_d the replacement is kappa_d (`consts["kappa_d"]`, the number P_envk_d uses: fitted on the training items' repaired envelopes with the delta of that fold, R4 of the scoring module); the ratio of
    the other items does not involve the scan's envelope and is the same in P_rhoc and P_rhoc_d.
R4  PBc075 = `blend_volumes(P_rhoc, carve, 0.75)` with the carve volume of MAIN's row (`Ctx.carve_m3`), the form of PB075 (the gate `blend_path` applies this function to P_rho@a and finds PB075@a); there is no repaired blend.
R5  Scoring.  Stage 1's Scorer through `score_context`: bootstrap over categories (B resamples, seed of stage 1), the same draws for every arm of a set of rows.  The sets: all rows; the rows of the categories with at least two
    items (41 items in 16 categories); the rows of the single-item categories (5 items), each scored by its own Scorer with its own categories as clusters.  Words as in R9 of the scoring module; the set of single items has
    too few categories for a word and prints "too few for a word" in its place (the intervals are the Scorer's and are not a test).  Paired differences are score(arm) - score(reference) on the same draws against the
    blend (`ref:BL`), plane closing (`ref:plane`), P_envk, P_rho and PO_rho.
R6  Spread.  Of ln rho_true per context and sensor: within = pooled over the categories with at least two items, sqrt(sum of squared deviations from the category mean / (N - K)); between = standard deviation (n - 1) of ln of
    the category medians of rho_true, over the categories with at least two items and over all categories.  Per category: n, median, min, max of rho_true.
R7  Expectations (A3.6 point 5).  Bands are inclusive.  "Better than P_rho" is read as the word better (R9: the 95 % interval of the paired difference entirely below 0), the sign of the point difference is shown beside it;
    "no resolvable difference to the blend" is read as the word no difference.  The bands are for P_rhoc: 5 to 7 in C1, 3 to 5 in C3; the last two lines are shown in all three contexts.
R8  The rule (A3.6 point 6) as booleans, as T9 of the scoring module: score <= plane closing's point score; paired difference to the blend not worse (word is not worse); holds = both; proposed = holds in C1 and in C2.
    Nothing is interpreted beyond these booleans and the inside / outside lines.
R9  Leak probe on the real run.  For every scene in turn and for the factors 3 and 1/3 the true volume of the item (in every cell of the scene) is multiplied, the constants of the scoring module are refitted
    (`fold_constants`) and the arms recomputed: (i) none of the item's own values (P_rhoc, P_rhoc_d, PBc075, every context, both sensors) moves, to the last bit; (ii) every row that moves is a category mate of the item or a
    fallback row of ANOTHER category (kappa is leave-one-category-out, so the constants of other categories legitimately see the item); (iii) the probe has teeth: a category mate moves.  Two planted leaks (the item's own ratio;
    the median over the category INCLUDING the item) must be flagged for every scene.
R10 Determinism.  No clock, no set order, no process id enters items_cat.csv, cells_cat.csv or tables_cat.md; two runs in two processes give identical files (gate G5).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import statistics
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

HERE = Path(__file__).resolve().parent
WT = HERE.parents[1]


def _sibling(name: str):
    """A module of this directory: the one already imported (pytest: `eval.<name>`), else loaded by path under its bare name."""
    for key in (f"eval.{name}", name):
        if key in sys.modules:
            return sys.modules[key]
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


S = _sibling("par_rc_moment_score")
M = S.M
X = S.X

NAN = float("nan")
ML = S.ML
SENSORS = tuple(S.SENSORS)
PAIR = "a"
NEW_ARMS = ("P_rhoc", "P_rhoc_d", "PBc075")
REFS = ("ref:BL", "ref:plane", "P_envk", "P_rho", "PO_rho")                       # the references of the paired differences, in the order of the table columns
REF_ROWS = ("ref:plane", "ref:BL", "P_envk", "P_rho", "PO_rho")                     # the reference rows of the tables
BASE_ARMS = REF_ROWS + ("P_env@a", "PO_rho@a")                                       # arms taken from the scoring module's arm table (the last two for the check against the committed scoring)
CHECK_ARMS = ("P_env@a", "PO_rho@a", "P_envk", "ref:plane", "ref:BL")
CHECK_REFS = ("ref:BL", "ref:plane")
CONTEXTS = tuple(n for n, _, _ in S.CONTEXTS)
SETS = ("all", "multi", "single")
TOO_FEW = "too few for a word"
LEAD = "arm defined after the look at stage 3's tables (note A3.6); development figures, cross-validated by object"
EXPECT_BAND = {"C1": (5.0, 7.0), "C3": (3.0, 5.0)}
FACTORS = (3.0, 1.0 / 3.0)
REL_TOL = 1.0e-12
CHECK_TOL = 1.0e-9
ITEM_FIELDS_CAT = ("scene", "gt_id", "item_id", "category", "object", "sensor", "masks", "rung", "celltag", "context", "arm", "volume_ml", "true_vol_ml", "pair", "ratio_used", "n_other_items", "fallback")
G5_FILES = ("items_cat.csv", "cells_cat.csv", "tables_cat.md")
HEAD = ["arm", "n ip / v3b", "median ip [95 %]", "median v3b [95 %]", "score [95 %]", "signed ip / v3b", "minus blend [95 %]", "minus plane closing [95 %]", "minus P_envk [95 %]", "minus P_rho [95 %]", "minus PO_rho [95 %]"]


# ------------------------------------------------------------------------------------------------------------------------------ the arm: pure functions
def category_ratio(rho, cat, sensor, obj, fallback, include_own: bool = False):
    """R2, R3: per row i the median of rho over the rows j of the same sensor and category with another object (finite rho > 0 only); without such a row the `fallback` value of the row (kappa) and the flag.
    Returns (ratio, n_other, is_fallback) as arrays.  `include_own` is the PLANTED LEAK of the probes (the item's own row counts): never used by the arm."""
    rho = np.asarray(rho, float)
    cat, sensor, obj = (np.asarray(x).astype(str) for x in (cat, sensor, obj))
    fb = np.asarray(fallback, float)
    n = len(rho)
    ratio, n_other, is_fb = np.full(n, NAN), np.zeros(n, int), np.zeros(n, bool)
    usable = np.isfinite(rho) & (rho > 0.0)
    for i in range(n):
        m = (sensor == sensor[i]) & (cat == cat[i]) & usable
        if not include_own:
            m &= obj != obj[i]
        n_other[i] = int(m.sum())
        if n_other[i] > 0:
            ratio[i] = float(np.median(rho[m]))
        else:
            ratio[i], is_fb[i] = fb[i], True
    return ratio, n_other, is_fb


def planted_own_ratio(rho, cat, sensor, obj, fallback):
    """PLANTED LEAK 1: the item's own ratio (this arm is PO_rho)."""
    rho = np.asarray(rho, float)
    return rho.copy(), np.ones(len(rho), int), np.zeros(len(rho), bool)


def planted_incl_ratio(rho, cat, sensor, obj, fallback):
    """PLANTED LEAK 2: the median over the category INCLUDING the item itself."""
    return category_ratio(rho, cat, sensor, obj, fallback, include_own=True)


PLANTED = {"own_ratio": planted_own_ratio, "category_median_including_own": planted_incl_ratio}


def category_counts(cat, sensor, obj) -> np.ndarray:
    """Per row: the number of distinct objects of its (sensor, category) in the context."""
    cat, sensor, obj = (np.asarray(x).astype(str) for x in (cat, sensor, obj))
    seen = {}
    for c, s, o in zip(cat, sensor, obj):
        seen.setdefault((c, s), set()).add(o)
    return np.array([len(seen[(c, s)]) for c, s in zip(cat, sensor)], int)


def other_ratio_arms(p_env_ml, p_env_d_ml, carve_m3, ratio, ratio_d) -> dict:
    """R4: P_rhoc = P_env x ratio, P_rhoc_d = P_env_d x ratio_d (mL), PBc075 = blend_volumes(P_rhoc, carve, 0.75) in the units of the core (m^3) and back (mL)."""
    p = np.asarray(p_env_ml, float) * np.asarray(ratio, float)
    pd = np.asarray(p_env_d_ml, float) * np.asarray(ratio_d, float)
    pb = M.blend_volumes(p / ML, np.asarray(carve_m3, float), S.W_BLEND) * ML
    return dict(P_rhoc=p, P_rhoc_d=pd, PBc075=np.asarray(pb, float))


def ctx_rho(ctx, truth: dict, oracle_pair) -> np.ndarray:
    """rho_true per row at the pair: true volume / V_env(true shape), as the scoring module makes it for PO_rho (`oracle_true.stats[pair].V_env`)."""
    return np.array([M.rho_true(t / ML, e) for t, e in zip(ctx.true(truth), oracle_pair)], float)


def cat_study(ctxs: dict, consts: dict, truth: dict, oracle: dict, arms_by_ctx: dict, rows, ratio_fn=None) -> dict:
    """{context: dict(rho, ratio, ratio_d, n_other, fallback, obj, arms={P_rhoc, P_rhoc_d, PBc075} in mL)} from the scoring module's constants, truth, oracle and arm table."""
    fn = category_ratio if ratio_fn is None else ratio_fn
    out = {}
    for name, ctx in ctxs.items():
        rho = ctx_rho(ctx, truth, oracle[name][PAIR])
        obj = np.array([rows.info[k]["object"] for k in ctx.keys], dtype=str)
        kap = np.array([consts["kappa"][name][PAIR][(str(c), str(s))] for c, s in zip(ctx.cat, ctx.sensor)], float)
        kap_d = np.array([consts["kappa_d"][name][PAIR][(str(c), str(s))] for c, s in zip(ctx.cat, ctx.sensor)], float)
        ratio, n_other, fb = fn(rho, ctx.cat, ctx.sensor, obj, kap)
        ratio_d, _, _ = fn(rho, ctx.cat, ctx.sensor, obj, kap_d)
        a = arms_by_ctx[name]
        out[name] = dict(rho=rho, ratio=ratio, ratio_d=ratio_d, n_other=n_other, fallback=fb, obj=obj, arms=other_ratio_arms(a["P_env@a"], a["P_env_d@a"], ctx.carve_m3, ratio, ratio_d))
    return out


# ------------------------------------------------------------------------------------------------------------------------------ scoring
def set_masks(cat, sensor, obj) -> dict:
    n = category_counts(cat, sensor, obj)
    return dict(all=np.ones(len(n), bool), multi=n >= 2, single=n == 1)


def score_set(sensor, cat, true_ml, arms: dict, mask, B: int) -> dict:
    """R5: stage 1's Scorer through the scoring module's `score_context` on the rows of `mask`, plus the paired differences of every arm against the five references."""
    mask = np.asarray(mask, bool)
    sub = SimpleNamespace(sensor=np.asarray(sensor)[mask], cat=np.asarray(cat)[mask])
    res = S.score_context(sub, {k: np.asarray(v, float)[mask] for k, v in arms.items()}, np.asarray(true_ml, float)[mask], B)
    sc = res["scorer"]
    D = {(k, r): sc.delta(k, r) for k in res["present"] for r in REFS if r != k and r in sc.vols}
    return dict(S=res["S"], D=D, present=list(res["present"]), missing=dict(res["missing"]), undefined=list(res["undefined"]), n_rows=int(mask.sum()),
                n_items=int(max([int((sub.sensor == s).sum()) for s in SENSORS] + [0])), n_categories=int(len(set(sub.cat.tolist()))))


def set_text(setname: str, res: dict) -> str:
    """The words of a set of rows for titles: its number of items and categories (the real run: 46 items in 21 categories, 41 in 16, 5 in 5)."""
    n, k = res["n_items"], res["n_categories"]
    return {"all": f"all {n} items in {k} categories", "multi": f"the {n} items of the {k} categories with at least two items",
            "single": f"the {n} items of the {k} single-item categories (too few for a word)"}[setname]


def scored_arms(arms_by_ctx_one: dict, cs_one: dict) -> dict:
    a = {k: arms_by_ctx_one[k] for k in BASE_ARMS if k in arms_by_ctx_one}
    a.update(cs_one["arms"])
    return a


def score_all(ctxs: dict, arms_by_ctx: dict, cs: dict, truth: dict, B: int) -> dict:
    """{context: {set: result}}."""
    out = {}
    for name, ctx in ctxs.items():
        arms = scored_arms(arms_by_ctx[name], cs[name])
        true_ml = ctx.true(truth)
        masks = set_masks(ctx.cat, ctx.sensor, cs[name]["obj"])
        out[name] = {st: score_set(ctx.sensor, ctx.cat, true_ml, arms, masks[st], B) for st in SETS}
    return out


def records_of(setname: str, ctx: str, res: dict) -> list:
    """Every statistic and paired difference of one set in the long form (the names of the scoring module's cells.csv; the table name carries the set)."""
    tb_s = "score" if setname == "all" else f"score:{setname}"
    tb_p = "paired" if setname == "all" else f"paired:{setname}"
    out = []

    def add(table, arm, stat, value, sensor="", lo=None, hi=None, ref="", wd=""):
        out.append(dict(table=table, context=ctx, arm=arm, statistic=stat, sensor=sensor, value=value, lo=lo, hi=hi, ref=ref, word=wd))

    for k in res["present"]:
        s = res["S"][k]
        for sn in SENSORS:
            add(tb_s, k, "n", s[f"n_{sn}"], sn)
            add(tb_s, k, "median_ape_pct", s[f"median_{sn}"], sn, s[f"lo_{sn}"], s[f"hi_{sn}"])
            add(tb_s, k, "signed_median_pct", s[f"signed_{sn}"], sn)
            add(tb_s, k, "p90_ape_pct", s[f"p90_{sn}"], sn)
        add(tb_s, k, "score_pct", s["score"], "", s["score_lo"], s["score_hi"])
    for (k, r), (d, lo, hi) in sorted(res["D"].items()):
        add(tb_p, k, "score_difference_points", d, "", lo, hi, r, TOO_FEW if setname == "single" else S.word(lo, hi))
    return out


def dump_results(rec, results: dict):
    for ctx in CONTEXTS:
        for st in SETS:
            for r in records_of(st, ctx, results[ctx][st]):
                rec.put(r["table"], r["context"], r["arm"], r["statistic"], r["value"], r["sensor"], r["lo"], r["hi"], r["ref"], r["word"])


def check_committed(results: dict, committed_rows: list, arms=CHECK_ARMS, tol: float = CHECK_TOL) -> dict:
    """The check against the committed scoring (results/par_recon/r3/cells.csv): the scores, per-sensor medians with intervals, signed medians, p90, n, and the paired differences against the blend and plane closing of
    P_env@a, PO_rho@a, P_envk, plane closing and the blend in C1, C2, C3 equal the committed numbers (so that this collection is the scoring's collection)."""
    idx = {(r["table"], r["context"], r["arm"], r["statistic"], r["sensor"], r["ref"]): (S.num(r["value"]), S.num(r["lo"]), S.num(r["hi"]), r["word"]) for r in committed_rows if r["table"] in ("score", "paired")}
    n, worst, bad, absent = 0, 0.0, [], []
    for ctx in sorted(results):
        for rc in records_of("all", ctx, results[ctx]["all"]):
            if rc["arm"] not in arms or (rc["table"] == "paired" and rc["ref"] not in CHECK_REFS):
                continue
            key = (rc["table"], rc["context"], rc["arm"], rc["statistic"], rc["sensor"], rc["ref"])
            got = idx.get(key)
            if got is None:
                absent.append("/".join(key))
                continue
            for mine, theirs in zip((rc["value"], rc["lo"], rc["hi"]), got[:3]):
                mine = NAN if mine is None else float(mine)
                n += 1
                if math.isnan(mine) and math.isnan(theirs):
                    continue
                if math.isnan(mine) or math.isnan(theirs):
                    bad.append("/".join(key))
                    continue
                d = abs(mine - theirs)
                worst = max(worst, d)
                if d > tol * max(1.0, abs(theirs)):
                    bad.append("/".join(key))
            if rc["table"] == "paired" and rc["word"] != got[3]:
                bad.append("/".join(key) + "/word")
    return dict(gate="check against the committed scoring: scores, medians, intervals, paired differences of P_env@a, PO_rho@a, P_envk, plane closing and the blend equal results/par_recon/r3/cells.csv", n_values_compared=n,
                largest_abs_difference=worst, tolerance=tol, n_mismatching=len(bad), mismatching=sorted(set(bad))[:10], n_not_found=len(absent), not_found=absent[:10], passed=bool(n > 0 and not bad and not absent))


# ------------------------------------------------------------------------------------------------------------------------------ the spread of rho_true
def spread_stats(rho, cat, sensor) -> dict:
    """R6: per sensor the pooled within-category SD of ln rho_true (categories with at least two items), the SD between ln category medians (those categories and all categories), and per category n, median, min, max."""
    rho = np.asarray(rho, float)
    cat, sensor = np.asarray(cat).astype(str), np.asarray(sensor).astype(str)
    out = {}
    for s in SENSORS:
        m = (sensor == s) & np.isfinite(rho) & (rho > 0.0)
        cats = sorted(set(cat[m].tolist()))
        per = {}
        for c in cats:
            v = rho[m & (cat == c)]
            per[c] = dict(n=int(len(v)), median=float(np.median(v)), min=float(v.min()), max=float(v.max()))
        multi = [c for c in cats if per[c]["n"] >= 2]
        ss, df = 0.0, 0
        for c in multi:
            lv = np.log(rho[m & (cat == c)])
            ss += float(np.sum((lv - lv.mean()) ** 2))
            df += per[c]["n"] - 1

        def sd_between(cs):
            lm = np.log([per[c]["median"] for c in cs])
            return float(np.std(lm, ddof=1)) if len(lm) >= 2 else NAN

        out[s] = dict(per=per, n_items=int(m.sum()), n_categories=len(cats), n_multi_items=int(sum(per[c]["n"] for c in multi)), n_multi_categories=len(multi), within=math.sqrt(ss / df) if df > 0 else NAN,
                      within_df=int(df), between_multi=sd_between(multi), between_all=sd_between(cats))
    return out


# ------------------------------------------------------------------------------------------------------------------------------ the rule and the expectations
def rule_booleans(results: dict) -> dict:
    """R8: per arm and context (C1, C2) score <= plane closing's point score, paired difference to the blend not worse, both; P_rhoc|proposed = holds in C1 and in C2.  None = not scored."""
    out = {}
    for arm in NEW_ARMS:
        for ctx in ("C1", "C2"):
            res = results[ctx]["all"]
            if arm not in res["S"] or "ref:plane" not in res["S"]:
                out[f"{arm}|{ctx}"] = None
                continue
            at_most = bool(res["S"][arm]["score"] <= res["S"]["ref:plane"]["score"])
            d = res["D"].get((arm, "ref:BL"))
            not_worse = None if d is None else bool(S.word(d[1], d[2]) != "worse")
            out[f"{arm}|{ctx}"] = dict(score_at_most_plane=at_most, difference_to_blend_not_worse=not_worse, holds=bool(at_most and not_worse))
    h1, h2 = out.get("P_rhoc|C1"), out.get("P_rhoc|C2")
    out["P_rhoc|proposed"] = None if h1 is None or h2 is None else bool(h1["holds"] and h2["holds"])
    return out


def expectation_lines(results: dict) -> dict:
    """R7: the expectations of A3.6 point 5 for P_rhoc as booleans: the score bands (C1, C3), better than P_rho (the word) and no difference to the blend, in every context."""
    out = {}
    for ctx, band in EXPECT_BAND.items():
        s = results[ctx]["all"]["S"].get("P_rhoc")
        out[f"score_band|{ctx}"] = dict(band=list(band), score=None if s is None else float(s["score"]), inside=None if s is None else S.inside(float(s["score"]), band))
    for ctx in CONTEXTS:
        res = results[ctx]["all"]
        d = res["D"].get(("P_rhoc", "P_rho"))
        w = None if d is None else S.word(d[1], d[2])
        out[f"better_than_P_rho|{ctx}"] = dict(word=w, point_difference=None if d is None else float(d[0]), point_lower=None if d is None else bool(d[0] < 0.0), inside=None if w is None else ("inside" if w == "better" else "outside"))
        d = res["D"].get(("P_rhoc", "ref:BL"))
        w = None if d is None else S.word(d[1], d[2])
        out[f"no_difference_to_blend|{ctx}"] = dict(word=w, point_difference=None if d is None else float(d[0]), inside=None if w is None else ("inside" if w == "no difference" else "outside"))
    return out


# ------------------------------------------------------------------------------------------------------------------------------ gates
def max_rel(a, b) -> float:
    a, b = np.asarray(a, float), np.asarray(b, float)
    if a.size == 0:
        return 0.0
    if not (np.isfinite(a).all() and np.isfinite(b).all()):
        return NAN
    return float(np.max(np.abs(a - b) / np.maximum(np.abs(b), 1.0e-300)))


def gate_inputs(rows_csv, r2a_csv, hashes, committed_dir) -> dict:
    """The inputs are the scoring's inputs: the sha256 of the rows file, of stage 2a's table, the digest of the cell files and the blob of the scoring module equal those of the committed inputs.json."""
    inp = json.loads((Path(committed_dir) / "inputs.json").read_text())
    cur = dict(rows_file=X.sha256_file(rows_csv), r2a_items=X.sha256_file(r2a_csv), cell_files_digest=S.digest_of(hashes), scoring_module_blob=S.git_out("hash-object", str(Path(S.__file__).resolve())))
    com = dict(rows_file=inp["rows_file"]["sha256"], r2a_items=inp["r2a_items"]["sha256"], cell_files_digest=inp["cell_files_digest_sha256"], scoring_module_blob=inp["module_blob"])
    same = {k: bool(cur[k] == com[k]) for k in cur}
    return dict(gate="the inputs equal those of the committed scoring (inputs.json)", same=same, sha256_or_blob_current=cur, passed=bool(all(same.values())))


def gate_pair(consts: dict, arms_by_ctx: dict) -> dict:
    """R1: every category chose pair a, and the declared arms (at p*) equal their pair-a arms to the last bit."""
    pm = consts["pairmap"]
    same = all(np.array_equal(arms_by_ctx[c][k], arms_by_ctx[c][f"{k}@{PAIR}"], equal_nan=True) for c in arms_by_ctx for k in ("P_env", "P_env_d", "P_envk", "P_rho", "PO_rho"))
    n_a = sum(1 for v in pm.values() if v == PAIR)
    return dict(gate="pair: every category chose pair a, so the declared reference arms are the pair-a arms", n_categories=len(pm), n_categories_chose_a=int(n_a), declared_arms_equal_pair_a_arms=bool(same), passed=bool(n_a == len(pm) and same))


def gate_finite(ctxs: dict, cs: dict, results: dict) -> dict:
    bad = [f"{n}/{k}" for n in ctxs for k in NEW_ARMS if not np.isfinite(cs[n]["arms"][k]).all()]
    notin = [f"{n}/{st}/{k}" for n in ctxs for st in SETS for k in NEW_ARMS if k not in results[n][st]["present"]]
    return dict(gate="every new arm is finite in every row and scored in every context and set", arms_with_a_non_finite_row=bad, arms_not_scored=notin, passed=bool(not bad and not notin))


def gate_fallback(ctxs: dict, cs: dict, arms_by_ctx: dict) -> dict:
    """The fallback rows are exactly the rows of the categories with one object, and there P_rhoc is P_envk@a and P_rhoc_d is P_envk_d@a; no other row is a fallback."""
    per, ok = {}, True
    for n, ctx in ctxs.items():
        c, a = cs[n], arms_by_ctx[n]
        single = category_counts(ctx.cat, ctx.sensor, c["obj"]) == 1
        fb = c["fallback"]
        flag_ok = bool(np.array_equal(single, fb))
        r1 = max_rel(c["arms"]["P_rhoc"][fb], a[f"P_envk@{PAIR}"][fb])
        r2 = max_rel(c["arms"]["P_rhoc_d"][fb], a[f"P_envk_d@{PAIR}"][fb])
        eq = bool(math.isfinite(r1) and math.isfinite(r2) and r1 <= REL_TOL and r2 <= REL_TOL) if fb.any() else True
        uniq = bool(all(len({o for o, s_ in zip(c["obj"], ctx.sensor) if s_ == s}) == int((ctx.sensor == s).sum()) for s in SENSORS))
        per[n] = dict(n_fallback_rows=int(fb.sum()), n_rows=int(len(fb)), fallback_is_single_object_category=flag_ok, fallback_equals_envk=eq, largest_rel_difference_P_rhoc_to_P_envk=r1, largest_rel_difference_P_rhoc_d_to_P_envk_d=r2,
                      one_object_per_row=uniq)
        ok = ok and flag_ok and eq
    return dict(gate="fallback rows = rows of single-object categories; there P_rhoc = P_envk@a and P_rhoc_d = P_envk_d@a", per_context=per, passed=bool(ok))


def gate_ratio_indep(ctxs: dict, cs: dict) -> dict:
    """A second, plain implementation of R2 and R3 (lists and `statistics.median`) agrees with `category_ratio` on every row of every context."""
    worst, n, inconsistent = 0.0, 0, 0
    for name, ctx in ctxs.items():
        c = cs[name]
        for i in range(len(ctx.keys)):
            others = [float(c["rho"][j]) for j in range(len(ctx.keys)) if j != i and ctx.sensor[j] == ctx.sensor[i] and ctx.cat[j] == ctx.cat[i] and c["obj"][j] != c["obj"][i] and math.isfinite(c["rho"][j]) and c["rho"][j] > 0.0]
            if others:
                n += 1
                worst = max(worst, abs(statistics.median(others) - c["ratio"][i]) / abs(c["ratio"][i]))
                inconsistent += int(bool(c["fallback"][i]) or int(c["n_other"][i]) != len(others))
            else:
                inconsistent += int(not c["fallback"][i])
    return dict(gate="a second implementation of the other-items median agrees with category_ratio on every row", n_rows_with_other_items=n, largest_rel_difference=worst, n_rows_with_inconsistent_count_or_flag=int(inconsistent),
                passed=bool(math.isfinite(worst) and worst <= REL_TOL and inconsistent == 0))


def gate_paths(ctxs: dict, truth: dict, oracle: dict, arms_by_ctx: dict, cs: dict) -> dict:
    """ratio path: the arm with the item's OWN ratio equals PO_rho@a (the same rho_true, the same envelope); blend path: this module's blend of P_rho@a equals PB075@a (the same form, carve and units)."""
    w1 = w2 = 0.0
    for n, ctx in ctxs.items():
        a = arms_by_ctx[n]
        own = other_ratio_arms(a["P_env@a"], a["P_env_d@a"], ctx.carve_m3, cs[n]["rho"], cs[n]["rho"])
        w1 = max(w1, max_rel(own["P_rhoc"], a[f"PO_rho@{PAIR}"]))
        blend = np.asarray(M.blend_volumes(a[f"P_rho@{PAIR}"] / ML, ctx.carve_m3, S.W_BLEND), float) * ML
        w2 = max(w2, max_rel(blend, a[f"PB075@{PAIR}"]))
    return dict(gate="ratio path (own ratio = PO_rho@a) and blend path (blend of P_rho@a = PB075@a)", largest_rel_difference_ratio_path=w1, largest_rel_difference_blend_path=w2,
                passed=bool(math.isfinite(w1) and math.isfinite(w2) and w1 <= REL_TOL and w2 <= REL_TOL))


def _bits(a) -> np.ndarray:
    return np.ascontiguousarray(a, dtype=float).view(np.uint64)


def probe_truth_change(ctxs: dict, oracle: dict, truth: dict, r2a: dict, rows, arms_by_ctx: dict, consts: dict, factors=FACTORS) -> dict:
    """R9: the leak probe on the real run (see the module docstring)."""
    scenes = sorted({k[0] for ctx in ctxs.values() for k in ctx.keys})
    base = {"clean": cat_study(ctxs, consts, truth, oracle, arms_by_ctx, rows)}
    for pn, fn in PLANTED.items():
        base[pn] = cat_study(ctxs, consts, truth, oracle, arms_by_ctx, rows, fn)
    own_changed, unexpected, mates_total, mates_changed = 0, 0, 0, 0
    no_teeth, flagged, not_flagged = [], {pn: 0 for pn in PLANTED}, {pn: [] for pn in PLANTED}
    for sc in scenes:
        mate_moved, planted_hit = False, {pn: False for pn in PLANTED}
        has_mates = False
        for f in factors:
            tr = {k: (v * f if k[0] == sc else v) for k, v in truth.items()}
            cst = S.fold_constants(ctxs, oracle, tr, r2a)
            run = {"clean": cat_study(ctxs, cst, tr, oracle, arms_by_ctx, rows)}
            for pn, fn in PLANTED.items():
                run[pn] = cat_study(ctxs, cst, tr, oracle, arms_by_ctx, rows, fn)
            for name, ctx in ctxs.items():
                own = ctx.scene == sc
                in_cat = np.isin(ctx.cat, sorted(set(ctx.cat[own].tolist())))
                mates = in_cat & ~own
                has_mates = has_mates or bool(mates.any())
                allowed = mates | (base["clean"][name]["fallback"] & ~in_cat)
                for arm in NEW_ARMS:
                    ch = _bits(base["clean"][name]["arms"][arm]) != _bits(run["clean"][name]["arms"][arm])
                    own_changed += int(ch[own].any())
                    unexpected += int((ch & ~allowed).any())
                    if arm == "P_rhoc":
                        mates_total += int(mates.sum())
                        mates_changed += int((ch & mates).sum())
                        mate_moved = mate_moved or bool((ch & mates).any())
                for pn in PLANTED:
                    chp = _bits(base[pn][name]["arms"]["P_rhoc"]) != _bits(run[pn][name]["arms"]["P_rhoc"])
                    planted_hit[pn] = planted_hit[pn] or bool(chp[own].any())
        if has_mates and not mate_moved:
            no_teeth.append(sc)
        for pn in PLANTED:
            flagged[pn] += int(planted_hit[pn])
            if not planted_hit[pn]:
                not_flagged[pn].append(sc)
    planted = {pn: dict(scenes_flagged=flagged[pn], scenes=len(scenes), not_flagged=not_flagged[pn][:10]) for pn in PLANTED}
    ok = bool(own_changed == 0 and unexpected == 0 and not no_teeth and mates_total > 0 and all(v["scenes_flagged"] == len(scenes) for v in planted.values()))
    return dict(gate="leak probe: the true volume of an item (x3 and x1/3, constants refitted) moves none of its own values, only category mates and other categories' fallback rows move, planted leaks are flagged",
                n_scenes=len(scenes), factors=[float(f) for f in factors], own_values_moved=int(own_changed), rows_moved_outside_mates_and_other_fallback=int(unexpected), mate_rows_total=int(mates_total),
                mate_rows_moved=int(mates_changed), scenes_with_mates_but_no_mate_moved=no_teeth[:10], planted_leaks=planted, passed=ok)


# ------------------------------------------------------------------------------------------------------------------------------ tables
def diff_text(res: dict, k: str, r: str, with_word: bool = True) -> str:
    d = res["D"].get((k, r))
    if d is None:
        return "-"
    return f"{X.fci(*d)} {S.word(d[1], d[2])}" if with_word else f"{X.fci(*d)}"


def arm_row(res: dict, k: str, with_word: bool = True, extra=()) -> list:
    label = S.arm_label(k)
    if k not in res["S"]:
        return [label, "not scored"] + ["-"] * (len(HEAD) - 2) + list(extra)
    s = res["S"][k]
    return ([label, f"{s['n_ip']} / {s['n_v3b']}", X.fci(s["median_ip"], s["lo_ip"], s["hi_ip"]), X.fci(s["median_v3b"], s["lo_v3b"], s["hi_v3b"]), X.fci(s["score"], s["score_lo"], s["score_hi"]),
             f"{S.f1(s['signed_ip'])} / {S.f1(s['signed_v3b'])}"] + [diff_text(res, k, r, with_word) for r in REFS] + list(extra))


def md_set(title: str, ctx: str, setname: str, res: dict, with_word: bool, expect: bool) -> str:
    rows = []
    for k in REF_ROWS + NEW_ARMS:
        extra = []
        if expect:
            if k == "P_rhoc" and ctx in EXPECT_BAND and k in res["S"]:
                band = EXPECT_BAND[ctx]
                extra = [f"{S.f1(band[0])} to {S.f1(band[1])}", S.inside(res["S"][k]["score"], band)]
            else:
                extra = ["", ""]
        rows.append(arm_row(res, k, with_word, extra))
    head = HEAD + (["A3.6 point 5 band", "inside / outside"] if expect else [])
    return "\n".join([f"### {title} {set_text(setname, res)}, {ctx}", "", f"{S.CTX_TEXT[ctx]}; {set_text(setname, res)}; {res['n_rows']} rows.", "", X.md_table(head, rows)])


def md_spread(rec, ctxs: dict, rho_by_ctx: dict) -> str:
    sp = {n: spread_stats(rho_by_ctx[n], ctxs[n].cat, ctxs[n].sensor) for n in ctxs}
    L = ["### TD the spread of rho_true (pair a; rho_true = true volume / V_env(true shape))", "",
         "Standard deviation of ln rho_true per context and sensor (R6): within = pooled over the categories with at least two items (sum of squared deviations from the category mean over N - K); between = over ln of the category medians.", ""]
    rows = []
    for n in ctxs:
        for s in SENSORS:
            d = sp[n][s]
            rows.append([n, s, d["n_items"], d["n_categories"], d["n_multi_items"], d["n_multi_categories"], f"{rec.put('spread', n, 'rho_true', 'sd_ln_within_pooled', d['within'], s):.3f}", d["within_df"],
                         f"{rec.put('spread', n, 'rho_true', 'sd_ln_between_medians_multi_categories', d['between_multi'], s):.3f}", f"{rec.put('spread', n, 'rho_true', 'sd_ln_between_medians_all_categories', d['between_all'], s):.3f}"])
            for stat, v in (("n_items", d["n_items"]), ("n_categories", d["n_categories"]), ("n_items_in_multi_categories", d["n_multi_items"]), ("n_multi_categories", d["n_multi_categories"]), ("within_df", d["within_df"])):
                rec.put("spread", n, "rho_true", stat, v, s)
    L.append(X.md_table(["context", "sensor", "items", "categories", "items in categories with >= 2", "categories with >= 2", "SD within, pooled", "df", "SD between medians (categories with >= 2)", "SD between medians (all categories)"], rows))
    L += ["", "Per category: n, median [min, max] of rho_true, per context and sensor (n = items per sensor and context):", ""]
    cats = sorted({c for n in ctxs for c in ctxs[n].cat.tolist()})
    rows = []
    for c in cats:
        ns = sorted({sp[n][s]["per"][c]["n"] for n in ctxs for s in SENSORS if c in sp[n][s]["per"]})
        r = [c, "-".join(str(x) for x in (ns if len(ns) == 1 else [ns[0], ns[-1]]))]
        for n in ctxs:
            for s in SENSORS:
                p = sp[n][s]["per"].get(c)
                if p is None:
                    r.append("-")
                    continue
                rec.put("spread_cat", n, c, "n_items", p["n"], s)
                r.append(f"{rec.put('spread_cat', n, c, 'rho_true_median', p['median'], s):.3f} [{rec.put('spread_cat', n, c, 'rho_true_min', p['min'], s):.3f}, {rec.put('spread_cat', n, c, 'rho_true_max', p['max'], s):.3f}]")
        rows.append(r)
    L.append(X.md_table(["category", "n"] + [f"{n} {s}" for n in ctxs for s in SENSORS], rows))
    return "\n".join(L)


def md_rule(rec, results: dict, rb: dict, ex: dict) -> str:
    L = ["### TE the rule of A3.6 point 6 and the expectations of point 5 (booleans and inside / outside only)", "",
         "Rule (R8): P_rhoc is proposed only if, in C1 and in C2, its score is at most plane closing's and its paired difference to the blend is not worse (the word is not worse). Booleans for each new arm; n/a = not scored.", ""]
    rows = []
    for arm in NEW_ARMS:
        r = [arm]
        for ctx in ("C1", "C2"):
            v = rb[f"{arm}|{ctx}"]
            if v is None:
                r += ["n/a", "n/a", "n/a"]
            else:
                r += [rec.put("rule", ctx, arm, "score_at_most_plane", v["score_at_most_plane"]), rec.put("rule", ctx, arm, "difference_to_blend_not_worse", v["difference_to_blend_not_worse"]), rec.put("rule", ctx, arm, "holds", v["holds"])]
        r.append(str(rec.put("rule", "", arm, "holds_in_C1_and_C2", rb["P_rhoc|proposed"])) if arm == "P_rhoc" else "")
        rows.append(r)
    L.append(X.md_table(["arm", "C1 score <= plane closing", "C1 difference to blend not worse", "C1 holds", "C2 score <= plane closing", "C2 difference to blend not worse", "C2 holds", "proposed (holds in C1 and C2)"], rows))
    L += ["", "Expectations of A3.6 point 5 for P_rhoc (R7): bands inclusive; better than P_rho = the word better; no resolvable difference to the blend = the word no difference.", ""]
    rows = []
    for ctx in EXPECT_BAND:
        e = ex[f"score_band|{ctx}"]
        res = results[ctx]["all"]["S"]["P_rhoc"]
        rows.append([f"P_rhoc score between {S.f1(e['band'][0])} and {S.f1(e['band'][1])}", ctx, X.fci(res["score"], res["score_lo"], res["score_hi"]), "-", rec.put("expect", ctx, "P_rhoc", "inside_score_band", e["inside"], note=f"{e['band'][0]} to {e['band'][1]}")])
    for ctx in CONTEXTS:
        e = ex[f"better_than_P_rho|{ctx}"]
        d = results[ctx]["all"]["D"][("P_rhoc", "P_rho")]
        rows.append(["P_rhoc better than P_rho", ctx, X.fci(*d), f"{e['word']}; point difference {'below' if e['point_lower'] else 'not below'} 0", rec.put("expect", ctx, "P_rhoc", "better_than_P_rho", e["inside"], ref="P_rho", wd=e["word"])])
    for ctx in CONTEXTS:
        e = ex[f"no_difference_to_blend|{ctx}"]
        d = results[ctx]["all"]["D"][("P_rhoc", "ref:BL")]
        rows.append(["P_rhoc no resolvable difference to the blend", ctx, X.fci(*d), e["word"], rec.put("expect", ctx, "P_rhoc", "no_difference_to_blend", e["inside"], ref="ref:BL", wd=e["word"])])
    L.append(X.md_table(["expectation", "context", "observed [95 %]", "word", "inside / outside"], rows))
    return "\n".join(L)


def md_gates(gates: dict) -> str:
    rows = [[k, str(bool(v.get("passed")))] for k, v in sorted(gates.items()) if isinstance(v, dict) and "passed" in v]
    return "\n".join(["### TF gates (details in gates_cat.json; G5, the second run in a separate process, is written into gates_cat.json by the `g5` command)", "", X.md_table(["gate", "passed"], rows)])


def md_fallback(rec, ctxs: dict, cs: dict) -> str:
    rows = []
    for n in ctxs:
        fb = cs[n]["fallback"]
        for s in SENSORS:
            m = ctxs[n].sensor == s
            rows.append([n, s, int(m.sum()), f"{rec.put('fallback', n, 'P_rhoc', 'n_fallback_rows', int(fb[m].sum()), s)}",
                         f"{rec.put('ratio_used', n, 'P_rhoc', 'median_ratio_used_all_rows', float(np.median(cs[n]['ratio'][m])), s):.3f}",
                         f"{rec.put('ratio_used', n, 'P_rhoc', 'median_ratio_used_without_fallback', float(np.median(cs[n]['ratio'][m & ~fb])) if (m & ~fb).any() else NAN, s):.3f}"])
    return "\n".join(["### TC0 the ratio used and the fallback rows (a fallback row has no other item in its category and takes kappa of the scoring module; there P_rhoc = P_envk)", "",
                      X.md_table(["context", "sensor", "rows", "fallback rows", "median ratio used, all rows", "median ratio used, rows with other items"], rows)])


def md_conventions(B: int) -> str:
    return "\n".join([
        "### How to read the tables", "",
        "- Units: volumes in mL, errors in percent of the true volume, scores in percent (the larger of the two sensors' medians of the absolute percentage error), differences in percentage points; ip = iphone_v2, v3b = lidar_v3b.",
        f"- Intervals: 95 % percentile intervals of a bootstrap over categories ({B} resamples, seed {X.SEED}, stage 1's `Boot`; the same draws for every arm of a set of rows; each set of rows has its own categories as clusters).",
        "- A paired difference is score(arm) minus score(reference) on the same rows and draws; negative = the arm has the lower error. Words (R9 of the scoring module): better = the interval is entirely below 0; worse = entirely above 0; no difference = it includes 0. The set of 5 single items has too few categories for a word.",
        "- Contexts: " + "; ".join(S.CTX_TEXT[n] for n in CONTEXTS) + ". One item per scene; both sensors on the same scenes.",
        "- Arms: P_rhoc = V_env(scan; pair a) x the median of rho_true over the OTHER items of the item's category in the same context and sensor (leave-one-object-out); an item without another item takes kappa of the scoring module and is a fallback row; "
        "P_rhoc_d = the same with the repaired envelope of A3.1 (a fallback row takes kappa_d); PBc075 = log blend with weight 0.75 on P_rhoc and 0.25 on MAIN's carve volume. Reference arms are those of the scoring module (P_envk, P_rho, PO_rho at the chosen pair, which is pair a for every category; plane closing and the blend are MAIN's rows).",
        "- rho_true = true volume / V_env(true shape; pair a). Its use for the OTHER items and the scoring is all the truth these arms see (note A3.6).", ""])


def build_tables_md(rec, ctxs: dict, results: dict, cs: dict, gates: dict, rb: dict, ex: dict, B: int) -> str:
    L = [LEAD, "", f"<!-- generated by pipeline/eval/par_rc_moment_cat.py; B = {B}, seed {X.SEED}; every number below is also in cells_cat.csv -->", "", md_conventions(B), md_fallback(rec, ctxs, cs), ""]
    dump_results(rec, results)
    for i, n in enumerate(CONTEXTS, 1):
        L += [md_set(f"TA{i}", n, "all", results[n]["all"], True, True), ""]
    for i, n in enumerate(CONTEXTS, 1):
        L += [md_set(f"TB{i}", n, "multi", results[n]["multi"], True, False), ""]
    for i, n in enumerate(CONTEXTS, 1):
        L += [md_set(f"TC{i}", n, "single", results[n]["single"], False, False), ""]
    L += [md_spread(rec, ctxs, {n: cs[n]["rho"] for n in ctxs}), "", md_rule(rec, results, rb, ex), "", md_gates(gates), ""]
    return "\n".join(L)


# ------------------------------------------------------------------------------------------------------------------------------ files
def items_cat_rows(ctxs: dict, cs: dict, rows, truth: dict) -> list:
    out = []
    for name, ctx in ctxs.items():
        c = cs[name]
        for i, k in enumerate(ctx.keys):
            for arm in NEW_ARMS:
                ratio = c["ratio_d"][i] if arm == "P_rhoc_d" else c["ratio"][i]
                out.append(dict(rows.info[k], context=name, arm=arm, volume_ml=float(c["arms"][arm][i]), true_vol_ml=float(truth[k]), pair=PAIR, ratio_used=float(ratio), n_other_items=int(c["n_other"][i]), fallback=bool(c["fallback"][i])))
    return out


def run_all(cells_dir, rows_csv, r2a_csv, committed_dir, out_dir, B: int = X.B_DEFAULT) -> int:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    gates = {}

    def stop(msg):
        gates["all_pass"] = False
        gates["stopped"] = msg
        S.write_json(out / "gates_cat.json", gates)
        print("A GATE FAILED:", msg, file=sys.stderr)
        return 2

    cells, hashes, _paths = S.load_cells(cells_dir)
    st = S.gate_state(cells)
    gates["G1"] = dict(passed=bool(st["passed_g1"]), identity_ok=st["identity_ok"], n_cells=st["n_cells"], identity_largest_abs_diff_ml=st["identity_largest_abs_diff_ml"], leak_ok=st["leak_ok"])
    gates["code_state"] = dict(passed=bool(st["code_state_single"]), blob_sets=st["blob_sets"], n_cells_with_dirty_code=st["n_dirty"])
    if not st["passed_g1"]:
        return stop("G1: identity or leak flag not ok in some cell")
    if not st["code_state_single"]:
        return stop("code state: the cell files carry more than one set of code blobs")
    rows = S.Rows(S.read_csv_rows(rows_csv))
    r2a = S.load_r2a(r2a_csv)
    scenes = sorted({k[0] for k in rows.items.meta if k[2:] == ("gt", "B")})
    missing = [k for k in S.expected_keys(scenes) if k not in cells]
    gates["cells"] = dict(passed=bool(not missing), n_cells=len(cells), n_expected=len(S.expected_keys(scenes)), missing=["/".join(k) for k in missing[:10]])
    gates["blend_form"] = S.gate_blend_form(rows)
    gates["inputs"] = gate_inputs(rows_csv, r2a_csv, hashes, committed_dir)
    bad = [k for k in ("cells", "blend_form", "inputs") if not gates[k]["passed"]]
    if bad:
        return stop(f"gate(s) {', '.join(bad)} failed")
    ctxs = S.make_contexts(cells, rows)
    oracle = S.read_oracle(ctxs)
    truth = dict(rows.truth)
    consts = S.fold_constants(ctxs, oracle, truth, r2a)
    arms_by_ctx = S.compose(ctxs, consts, truth, oracle, rows)
    gates["pair"] = gate_pair(consts, arms_by_ctx)
    cs = cat_study(ctxs, consts, truth, oracle, arms_by_ctx, rows)
    results = score_all(ctxs, arms_by_ctx, cs, truth, B)
    gates["finite"] = gate_finite(ctxs, cs, results)
    gates["fallback"] = gate_fallback(ctxs, cs, arms_by_ctx)
    gates["ratio_indep"] = gate_ratio_indep(ctxs, cs)
    gates["paths"] = gate_paths(ctxs, truth, oracle, arms_by_ctx, cs)
    gates["check_committed"] = check_committed(results, S.read_csv_rows(Path(committed_dir) / "cells.csv"))
    gates["leak"] = probe_truth_change(ctxs, oracle, truth, r2a, rows, arms_by_ctx, consts)
    bad = [k for k, v in gates.items() if isinstance(v, dict) and v.get("passed") is False]
    if bad:
        return stop(f"gate(s) {', '.join(sorted(bad))} failed")
    rb, ex = rule_booleans(results), expectation_lines(results)
    gates["rule"] = rb
    gates["expectation"] = ex
    rec = S.Rec()
    md = build_tables_md(rec, ctxs, results, cs, gates, rb, ex, B)
    X.write_csv(out / "items_cat.csv", items_cat_rows(ctxs, cs, rows, truth), ITEM_FIELDS_CAT)
    X.write_csv(out / "cells_cat.csv", rec.rows, S.Rec.COLS)
    (out / "tables_cat.md").write_text(md)
    gates["inputs_record"] = dict(rows_file=dict(path=str(rows_csv), sha256=X.sha256_file(rows_csv)), r2a_items=dict(path=str(r2a_csv), sha256=X.sha256_file(r2a_csv)), committed_scoring_dir=str(committed_dir), n_cell_files=len(hashes),
                                  cell_files_digest_sha256=S.digest_of(hashes), module_blob=S.git_out("hash-object", str(Path(__file__).resolve())), commit_head=S.git_out("rev-parse", "HEAD"), B=B, seed=X.SEED, numpy=np.__version__,
                                  python=sys.version.split()[0])
    gates["all_pass"] = bool(all(g.get("passed", True) for g in gates.values() if isinstance(g, dict)))
    S.write_json(out / "gates_cat.json", gates)
    print("done; all_pass =", gates["all_pass"], flush=True)
    return 0 if gates["all_pass"] else 2


def gate_g5(dir_a, dir_b) -> dict:
    same = {f: bool((Path(dir_a) / f).exists() and (Path(dir_b) / f).exists() and (Path(dir_a) / f).read_bytes() == (Path(dir_b) / f).read_bytes()) for f in G5_FILES}
    sha = {f: X.sha256_file(Path(dir_a) / f) for f in G5_FILES if (Path(dir_a) / f).exists()}
    return dict(gate="5 a second complete run (a separate process, a second directory) gives byte-identical files", files=same, sha256_first_run=sha, passed=bool(all(same.values())))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--cells", required=True)
    r.add_argument("--rows", required=True)
    r.add_argument("--r2a", required=True)
    r.add_argument("--committed", required=True)
    r.add_argument("--out", required=True)
    r.add_argument("--B", type=int, default=X.B_DEFAULT)
    g = sub.add_parser("g5")
    g.add_argument("--a", required=True)
    g.add_argument("--b", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "run":
        return run_all(a.cells, a.rows, a.r2a, a.committed, a.out, a.B)
    g5 = gate_g5(a.a, a.b)
    gj = json.loads((Path(a.a) / "gates_cat.json").read_text())
    gj["G5"] = g5
    gj["all_pass"] = bool(all(v.get("passed", True) for v in gj.values() if isinstance(v, dict)))
    S.write_json(Path(a.a) / "gates_cat.json", gj)
    print("G5 passed:", g5["passed"], g5["files"])
    return 0 if g5["passed"] else 2


if __name__ == "__main__":
    sys.exit(main())
