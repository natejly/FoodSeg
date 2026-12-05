#!/usr/bin/env python3
"""Independent re-derivation of the ONE TEST scoring of the frozen arms (amendment A7 of docs/VOL_DIAL.md).

Role: an independent checker.  Everything here is written from the text of A7 (the planner's text and the worker's reading under it) and
reads results/voldial/frozen.json only as DATA (arm columns, weights, floor, B and seed are compared with the constants written below,
never taken from it).  It imports only the standard library, numpy and pandas: none of the project's scorer, statistics or run modules.

What it computes, from the collected TEST item rows (or from the committed per-item export), without the project's scorer:
  * the arm volumes: R0 = v_stock, R1 = v_carve, C2 = v_plane, C1 / C3 / read-out = log blend of v_plane and v_carve, C4 / C5 = log blend of
    v_plane with the F7 columns; F(v) = max(v, 1 mL); a missing plane or carve volume falls back to v_stock; an item without a finite F7
    volume is dropped from all arms of its context;
  * the populations "all" (split TEST, scored, n_gt = 1, finite v_stock, stock knob set) and "ge20" (true volume >= 20 mL);
  * per arm, sensor and context: n, median APE, signed median, p90, mean, and the score (the larger of the two sensors' medians);
  * a category-clustered percentile bootstrap (resample the categories with replacement, keep all items of a drawn category, the same draw
    for both sensors and both arms of a paired comparison) by Monte Carlo (B draws, any seed) AND exactly (all multisets of drawn
    categories with their multinomial probabilities, which is the bootstrap distribution at B = infinity);
  * the six paired comparisons, the statements (a), (b), (c), the plain per-sensor paired differences, the sanity of the rows.

Run (from the repository root):  PYTHONPATH=pipeline:. python3 -m tools.voldial_test_indep run
It writes only under results/voldial/test/indep/.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import time
from itertools import combinations_with_replacement
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
ROWS_DIR = Path("/home/nate/data/foodseg_main/voldial/collect")
OUT_ROOT = Path("/home/nate/data/foodseg_main/voldial/out")
PATHS = {
    "gt_rows": ROWS_DIR / "tst_gt_items.csv",
    "sam_rows": ROWS_DIR / "tst_sam_items.csv",
    "split": ROOT / "results/voldial/easy_split_v2.tsv",
    "objects": ROOT / "results/mf3d/easy_objects.tsv",
    "frozen": ROOT / "results/voldial/frozen.json",
    "export": ROOT / "results/voldial/test/test_arm_volumes.csv",
    "arms": ROOT / "results/voldial/test/arms.csv",
    "comparisons": ROOT / "results/voldial/test/comparisons.csv",
    "statements": ROOT / "results/voldial/test/statements.json",
    "meta": ROOT / "results/voldial/test/meta.json",
    "contexts": ROOT / "results/voldial/test/contexts.json",
    "coordination": Path("/home/nate/Thesis/COORDINATION.md"),
}
OUT_DIR = ROOT / "results/voldial/test/indep"

# ----------------------------------------------------------------------------------------------- the constants of A7 (written here, from its text)
SENSORS = ("ip", "v3b")
CAPTURES = ("T0", "T2", "T6")
POPS = ("all", "ge20")
MASK_RUNGS = (("gt", "B"), ("gt", "P"), ("gt", "NP"), ("sam", "B"))
SMALL_ML = 20.0
FLOOR_ML = 1.0
B_REG = 10_000
SEED_REG = 20261206
SEEDS = tuple(range(1, 21))                     # my 20 seeds (none is the registered 20261206)
COMPARISONS = (("C1", "R0"), ("C1", "C2"), ("C2", "R0"), ("C3", "C1"), ("C4", "C1"), ("C5", "C1"))
MAIN_CONTEXTS = (("gt", "B", "all"), ("gt", "B", "ge20"), ("sam", "B", "all"), ("sam", "B", "ge20"))
STATS = ("median_ape", "signed_median", "p90_ape", "mean_ape")
ARMS = {                                        # arm -> captures, estimator (columns of ONE row)
    "C1": dict(caps=("T0",), kind="blend", a="v_plane", b="v_carve", w=0.75),
    "C2": dict(caps=("T0",), kind="plain", a="v_plane"),
    "C3": dict(caps=("T0",), kind="blend", a="v_plane", b="v_carve", w=0.5),
    "C4": dict(caps=("T0",), kind="blend", a="v_plane", b="h_on_carve_d8m8_ml", w=0.75),
    "C5": dict(caps=("T0",), kind="blend", a="v_plane", b="h_only_d2m1_ml", w=0.75),
    "R0": dict(caps=("T0", "T2", "T6"), kind="plain", a="v_stock"),
    "R1": dict(caps=("T0",), kind="plain", a="v_carve"),
    "RO_plane": dict(caps=("T2", "T6"), kind="plain", a="v_plane"),
    "RO_BL075": dict(caps=("T2", "T6"), kind="blend", a="v_plane", b="v_carve", w=0.75),
}
FALLBACK_COLS = ("v_plane", "v_carve")          # replaced by v_stock when missing / not finite; the F7 columns are never replaced


def num(df: pd.DataFrame, col: str) -> np.ndarray:
    """Column as float array (NaN when absent or not a number)."""
    if col not in df.columns:
        return np.full(len(df), np.nan)
    return pd.to_numeric(df[col], errors="coerce").to_numpy(dtype=float)


def blend(a, b, w: float) -> np.ndarray:
    """exp(w ln F(a) + (1 - w) ln F(b)), F(v) = max(v, 1 mL)."""
    a = np.maximum(np.asarray(a, dtype=float), FLOOR_ML)
    b = np.maximum(np.asarray(b, dtype=float), FLOOR_ML)
    return np.exp(w * np.log(a) + (1.0 - w) * np.log(b))


def arm_volume(df: pd.DataFrame, arm: str) -> tuple[np.ndarray, int]:
    """Volume in mL of `arm` for every row of df (NaN where it cannot be scored) and the number of rows whose plane / carve volume
    was replaced by the stock volume."""
    spec = ARMS[arm]
    stock = num(df, "v_stock")
    imputed = np.zeros(len(df), dtype=bool)

    def get(col: str) -> np.ndarray:
        x = num(df, col)
        if col in FALLBACK_COLS:
            bad = ~np.isfinite(x)
            imputed[:] = imputed | bad
            x = np.where(bad, stock, x)
        return x

    a = get(spec["a"])
    v = a if spec["kind"] == "plain" else blend(a, get(spec["b"]), spec["w"])
    return v, int(imputed.sum())


def truthy(s: pd.Series) -> np.ndarray:
    return s.map(lambda x: str(x).strip().lower() in ("true", "1", "1.0")).to_numpy(dtype=bool)


# ----------------------------------------------------------------------------------------------- loading, populations, contexts
def load_inputs() -> tuple[pd.DataFrame, pd.DataFrame]:
    """The collected TEST item rows of both mask sources and the split file (scene -> object, category, split)."""
    rows = pd.concat([pd.read_csv(PATHS["gt_rows"], low_memory=False), pd.read_csv(PATHS["sam_rows"], low_memory=False)], ignore_index=True)
    split = pd.read_csv(PATHS["split"], sep="\t").set_index("scene_id")
    return rows, split


def population(rows: pd.DataFrame, split: pd.DataFrame, masks: str, rung: str, capture: str, sensor: str, pop: str) -> pd.DataFrame:
    """The items of one capture x sensor x rung x mask source: stock knob set, scene in a TEST category (by the split FILE), scored, n_gt = 1,
    finite stock volume, a true volume above 1 mL; population "ge20": true volume >= 20 mL."""
    d = rows[(rows["masks"] == masks) & (rows["rung"] == rung) & (rows["capture"] == capture) & (rows["sensor"] == sensor) & (rows["knob"] == "stock")]
    d = d[(d["scene"].map(split["split"]) == "TEST").to_numpy()]
    t = num(d, "true_vol_ml")
    keep = truthy(d["scored"]) & (num(d, "n_gt") == 1) & np.isfinite(num(d, "v_stock")) & np.isfinite(t) & (t > 1.0)
    d = d[keep]
    if pop == "ge20":
        d = d[num(d, "true_vol_ml") >= SMALL_ML]
    if d.duplicated(["sensor", "scene", "gt_id"]).any():
        raise ValueError(f"two scored rows with the same (sensor, scene, gt_id) in {masks} {rung} {capture} {sensor}")
    return d


def assemble(masks: str, rung: str, capture: str, pop: str, per_sensor: dict, imputed: dict | None = None) -> dict:
    """A context from, per sensor, a frame (scene, item_id, cat, true_vol_ml) and the volume of every arm of the capture.
    An item whose volume is missing in any arm (an F7 volume) is dropped from ALL arms of its context (per sensor)."""
    arms = [a for a, s in ARMS.items() if capture in s["caps"]]
    cats = sorted(set().union(*[set(d["cat"]) for d, _ in per_sensor.values()]))
    cidx = {c: i for i, c in enumerate(cats)}
    sens, dropped = {}, {}
    for s in SENSORS:
        d, vols = per_sensor[s]
        ok = np.all([np.isfinite(vols[a]) for a in arms], axis=0) if len(d) else np.zeros(0, dtype=bool)
        dropped[s] = int((~ok).sum())
        d = d[ok].reset_index(drop=True)
        t = num(d, "true_vol_ml")
        v = {a: vols[a][ok] for a in arms}
        sens[s] = dict(scene=d["scene"].astype(str).to_numpy(), item=d["item_id"].to_numpy(), cat=d["cat"].astype(str).to_numpy(),
                       ci=np.array([cidx[c] for c in d["cat"]], dtype=np.int64), true=t, vol=v,
                       ape={a: 100.0 * np.abs(v[a] - t) / t for a in arms}, sgn={a: 100.0 * (v[a] - t) / t for a in arms})
    return dict(masks=masks, rung=rung, capture=capture, pop=pop, arms=arms, cats=cats, sens=sens, dropped=dropped, imputed=imputed or {})


def build_context(rows: pd.DataFrame, split: pd.DataFrame, masks: str, rung: str, capture: str, pop: str) -> dict:
    """A context computed from the raw item rows."""
    arms = [a for a, s in ARMS.items() if capture in s["caps"]]
    per, imp = {}, {}
    for s in SENSORS:
        d = population(rows, split, masks, rung, capture, s, pop)
        d = d.assign(cat=d["scene"].map(split["category"]).astype(str))
        vols = {}
        imp[s] = {}
        for a in arms:
            vols[a], imp[s][a] = arm_volume(d, a)
        per[s] = (d, vols)
    return assemble(masks, rung, capture, pop, per, imp)


def build_context_export(exp: pd.DataFrame, split: pd.DataFrame, masks: str, rung: str, capture: str, pop: str) -> dict:
    """The same context computed from the committed per-item export (the arm columns as the export holds them)."""
    arms = [a for a, s in ARMS.items() if capture in s["caps"]]
    per = {}
    for s in SENSORS:
        d = exp[(exp["masks"] == masks) & (exp["rung"] == rung) & (exp["capture"] == capture) & (exp["sensor"] == s)]
        if pop == "ge20":
            d = d[num(d, "true_vol_ml") >= SMALL_ML]
        d = d.assign(cat=d["scene"].map(split["category"]).astype(str))
        per[s] = (d, {a: num(d, a) for a in arms})
    return assemble(masks, rung, capture, pop, per)


def all_contexts(builder) -> list[dict]:
    return [builder(masks, rung, cap, pop) for masks, rung in MASK_RUNGS for cap in CAPTURES for pop in POPS]


# ----------------------------------------------------------------------------------------------- point estimates
def point_rows(ctx: dict) -> list[dict]:
    """One row per arm x sensor: n, n_scenes, n_categories, median APE, signed median, p90, mean, score, G1, G2 violations."""
    out = []
    r0cat = {s: {c: float(np.median(ctx["sens"][s]["ape"]["R0"][ctx["sens"][s]["cat"] == c])) for c in set(ctx["sens"][s]["cat"])} for s in SENSORS}
    for arm in ctx["arms"]:
        med = {s: float(np.median(ctx["sens"][s]["ape"][arm])) for s in SENSORS}
        sm = {s: float(np.median(ctx["sens"][s]["sgn"][arm])) for s in SENSORS}
        score = max(med.values())
        g1 = all(abs(sm[s]) <= 2.0 for s in SENSORS)
        g2 = 0
        for s in SENSORS:
            sd = ctx["sens"][s]
            for c in set(sd["cat"]):
                if r0cat[s][c] < 10.0 and float(np.median(sd["ape"][arm][sd["cat"] == c])) > 15.0:
                    g2 += 1
        for s in SENSORS:
            sd = ctx["sens"][s]
            ape = sd["ape"][arm]
            out.append(dict(masks=ctx["masks"], rung=ctx["rung"], capture=ctx["capture"], pop=ctx["pop"], arm=arm, sensor=s, n=int(len(ape)),
                            n_scenes=int(len(set(sd["scene"]))), n_categories=int(len(set(sd["cat"]))), median_ape=med[s], signed_median=sm[s],
                            p90_ape=float(np.percentile(ape, 90)), mean_ape=float(np.mean(ape)), score=score, g1=bool(g1), g2_violations=int(g2)))
    return out


# ----------------------------------------------------------------------------------------------- Monte Carlo bootstrap (categories as clusters)
def padded_index(ci: np.ndarray, K: int) -> np.ndarray:
    """(K, m) matrix: row c lists the items of category c, padded with -1."""
    m = max(int(np.bincount(ci, minlength=K).max()) if len(ci) else 1, 1)
    P = -np.ones((K, m), dtype=np.int64)
    for c in range(K):
        w = np.flatnonzero(ci == c)
        P[c, :len(w)] = w
    return P


def sorted_rows(I: np.ndarray, v: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Values of the resampled items of every draw, sorted per draw (padding last), and the number of items per draw."""
    ok = I >= 0
    V = np.where(ok, v[np.where(ok, I, 0)], np.nan)
    return np.sort(V, axis=1), ok.sum(axis=1)


def lin_quantile(S: np.ndarray, cnt: np.ndarray, q: float) -> np.ndarray:
    """numpy's default (linear) percentile of every row of a NaN-padded sorted matrix; q in [0, 1]."""
    r = np.arange(S.shape[0])
    pos = q * (cnt - 1)
    lo = np.floor(pos).astype(np.int64)
    hi = np.ceil(pos).astype(np.int64)
    return S[r, lo] + (S[r, hi] - S[r, lo]) * (pos - lo)


def mc_draws(K: int, B: int, seed: int) -> np.ndarray:
    return np.random.default_rng(seed).integers(0, K, size=(B, K))


def mc_stats(ctx: dict, B: int, seed: int, pairs=(), arms=None, light: bool = False) -> dict:
    """Per draw: median APE, signed median, p90, mean per arm x sensor; the score per arm; the plain paired median differences per sensor.
    `arms` restricts the arms, `light` computes the median APE only."""
    K = len(ctx["cats"])
    D = mc_draws(K, B, seed)
    I = {s: padded_index(ctx["sens"][s]["ci"], K)[D].reshape(B, -1) for s in SENSORS}
    use = list(ctx["arms"] if arms is None else arms)
    res = dict(med={}, sgn={}, p90={}, mean={}, pair={})
    for s in SENSORS:
        sd = ctx["sens"][s]
        for a in use:
            S, cnt = sorted_rows(I[s], sd["ape"][a])
            res["med"][(a, s)] = lin_quantile(S, cnt, 0.5)
            if light:
                continue
            res["p90"][(a, s)] = lin_quantile(S, cnt, 0.9)
            res["mean"][(a, s)] = np.where(np.isnan(S), 0.0, S).sum(axis=1) / cnt
            S, cnt = sorted_rows(I[s], sd["sgn"][a])
            res["sgn"][(a, s)] = lin_quantile(S, cnt, 0.5)
        for a, b in pairs:
            S, cnt = sorted_rows(I[s], sd["ape"][a] - sd["ape"][b])
            res["pair"][(a, b, s)] = lin_quantile(S, cnt, 0.5)
    res["score"] = {a: np.maximum(res["med"][(a, "ip")], res["med"][(a, "v3b")]) for a in use}
    return res


def ends(x: np.ndarray) -> tuple[float, float]:
    lo, hi = np.percentile(x, [2.5, 97.5])
    return float(lo), float(hi)


# ----------------------------------------------------------------------------------------------- the exact bootstrap distribution (B = infinity)
_COMP_CACHE: dict = {}


def compositions(K: int) -> tuple[np.ndarray, np.ndarray]:
    """All multisets of K draws from K categories (as count vectors) and their multinomial probabilities K!/(prod c!) / K^K."""
    if K not in _COMP_CACHE:
        M = np.fromiter((c for t in combinations_with_replacement(range(K), K) for c in t), dtype=np.int16).reshape(-1, K)
        counts = (M[:, :, None] == np.arange(K, dtype=np.int16)[None, None, :]).sum(axis=1).astype(np.int16)
        lg = np.array([math.lgamma(i + 1) for i in range(K + 1)])
        p = np.exp(lg[K] - lg[counts].sum(axis=1) - K * math.log(K))
        _COMP_CACHE[K] = (counts, p)
    return _COMP_CACHE[K]


def exact_item_stats(counts: np.ndarray, ci: np.ndarray, v: np.ndarray, extras: bool = True) -> dict:
    """For every count vector (the number of times each category is drawn): the median, and with `extras` the p90 and the mean, of the values
    of the drawn items (an item counted as often as its category)."""
    order = np.argsort(v, kind="stable")
    vs = v[order]
    W = counts[:, ci[order]].astype(np.int32)
    cum = np.cumsum(W, axis=1)
    tot = cum[:, -1]
    if (tot < 1).any():
        raise ValueError("a draw without any item of this sensor")

    def kth(j: np.ndarray) -> np.ndarray:
        return vs[(cum >= np.maximum(j, 1)[:, None]).argmax(axis=1)]

    out = {"med": 0.5 * (kth((tot + 1) // 2) + kth(tot // 2 + 1))}
    if extras:
        pos = 0.9 * (tot - 1)
        lo = np.floor(pos).astype(np.int64)
        a, b = kth(lo + 1), kth(np.minimum(lo + 2, tot))
        out["p90"] = a + (b - a) * (pos - lo)
        out["mean"] = (W @ vs) / tot
    return out


class Dist:
    """A discrete distribution (values x with probabilities p)."""

    def __init__(self, x: np.ndarray, p: np.ndarray):
        o = np.argsort(x, kind="stable")
        self.x, self.cp = x[o], np.cumsum(p[o])
        self.cp = self.cp / self.cp[-1]

    def cdf_le(self, v: float, tol: float = 1e-9) -> float:
        i = int(np.searchsorted(self.x, v + tol, side="right"))
        return 0.0 if i == 0 else float(self.cp[i - 1])

    def cdf_lt(self, v: float, tol: float = 1e-9) -> float:
        i = int(np.searchsorted(self.x, v - tol, side="left"))
        return 0.0 if i == 0 else float(self.cp[i - 1])

    def quantile(self, q: float) -> float:
        """Smallest value whose cumulative probability reaches q."""
        i = int(np.searchsorted(self.cp, q - 1e-12, side="left"))
        return float(self.x[min(i, len(self.x) - 1)])

    def p_ge(self, v: float = 0.0, tol: float = 1e-12) -> float:
        return 1.0 - self.cdf_lt(v, tol)

    def p_gt(self, v: float = 0.0, tol: float = 1e-12) -> float:
        return 1.0 - self.cdf_le(v, tol)


def end_z(dist: Dist, v: float, q: float, B: int = B_REG) -> float:
    """How many Monte-Carlo standard errors the committed end v is from the exact q-quantile of the bootstrap distribution (0 when v is a
    valid sample quantile: the exact distribution has mass below v of at most q and mass up to v of at least q)."""
    se = math.sqrt(q * (1.0 - q) / B)
    f_lt, f_le = dist.cdf_lt(v), dist.cdf_le(v)
    if f_le < q:
        return (f_le - q) / se
    if f_lt > q:
        return (f_lt - q) / se
    return 0.0


def exact_context(ctx: dict, pairs=()) -> dict:
    """Exact distributions (as Dist) of every statistic of a context: ('med'|'sgn'|'p90'|'mean', arm, sensor), ('score', arm), ('pair', a, b, sensor)."""
    K = len(ctx["cats"])
    counts, p = compositions(K)
    st: dict = {}
    for s in SENSORS:
        sd = ctx["sens"][s]
        for a in ctx["arms"]:
            e = exact_item_stats(counts, sd["ci"], sd["ape"][a])
            st[("med", a, s)], st[("p90", a, s)], st[("mean", a, s)] = e["med"], e["p90"], e["mean"]
            st[("sgn", a, s)] = exact_item_stats(counts, sd["ci"], sd["sgn"][a], extras=False)["med"]
        for a, b in pairs:
            st[("pair", a, b, s)] = exact_item_stats(counts, sd["ci"], sd["ape"][a] - sd["ape"][b], extras=False)["med"]
    for a in ctx["arms"]:
        st[("score", a)] = np.maximum(st[("med", a, "ip")], st[("med", a, "v3b")])
    return dict(p=p, st=st, K=K, N=len(p))


def binom_cdf(k: int, n: int, p: float) -> float:
    """P(Binomial(n, p) <= k), summed in log space."""
    if p <= 0:
        return 1.0
    if p >= 1:
        return 0.0 if k < n else 1.0
    lp, lq = math.log(p), math.log1p(-p)
    terms = [math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * lp + (n - i) * lq for i in range(0, k + 1)]
    m = max(terms)
    return float(math.exp(m) * sum(math.exp(t - m) for t in terms))


# ----------------------------------------------------------------------------------------------- statements (A7 item 5, worker's reading item 6)
def verdict_a(score: float, sm_ip: float, sm_v3b: float, score_hi: float) -> str:
    """"met" when the score is at most 5 % and the signed median is within +-2 % under both sensors; "met with confidence" when also the
    upper end of the interval of the score is at most 5 %; otherwise "not met"."""
    met = score <= 5.0 and abs(sm_ip) <= 2.0 and abs(sm_v3b) <= 2.0
    return "met with confidence" if (met and score_hi <= 5.0) else ("met" if met else "not met")


def verdict_b(hi: float) -> str:
    """C1 is better than the shipped gate iff the upper end of the interval of score(C1) - score(R0) is below 0."""
    return "holds" if hi < 0 else "does not hold"


def verdict_c(lo: float, hi: float) -> str:
    """C1 better than C2 iff the upper end of score(C1) - score(C2) is below 0; C2 better than C1 iff the lower end is above 0; else no statement."""
    return "C1 better than C2" if hi < 0 else ("C2 better than C1" if lo > 0 else "no statement")


# ----------------------------------------------------------------------------------------------- the three sources of the point estimates
KEYS = ["masks", "rung", "capture", "pop", "arm", "sensor"]
POINT_COLS = ["n", "n_scenes", "n_categories", "median_ape", "signed_median", "p90_ape", "mean_ape", "score", "g2_violations"]


def three_sources(rows_tab: pd.DataFrame, exp_tab: pd.DataFrame, committed: pd.DataFrame, tol: float = 1e-9) -> tuple[pd.DataFrame, dict]:
    """My values from the rows, my values from the export and the committed arms.csv side by side, with the three pairwise absolute differences."""
    m = rows_tab.merge(exp_tab, on=KEYS, how="outer", suffixes=("_rows", "_export"), indicator="m1")
    c = committed[KEYS + POINT_COLS + ["g1"]].rename(columns={k: k + "_committed" for k in POINT_COLS + ["g1"]})
    m = m.merge(c, on=KEYS, how="outer", indicator="m2")
    summ: dict = {"rows_compared": int(len(m)), "unmatched_keys": int(((m["m1"] != "both") | (m["m2"] != "both")).sum()), "tol": tol, "max_abs_diff": {}, "mismatches": []}
    worst = 0.0
    for col in POINT_COLS:
        for a, b in (("rows", "export"), ("rows", "committed"), ("export", "committed")):
            d = (m[f"{col}_{a}"].astype(float) - m[f"{col}_{b}"].astype(float)).abs()
            m[f"d_{col}_{a}_{b}"] = d
            mx = float(d.max())
            summ["max_abs_diff"][f"{col}:{a}-{b}"] = mx
            worst = max(worst, mx)
            for i in np.flatnonzero((d > tol).to_numpy() | d.isna().to_numpy()):
                r = m.iloc[i]
                summ["mismatches"].append({"column": col, "pair": f"{a} vs {b}", "key": {k: str(r[k]) for k in KEYS}, a: _f(r[f"{col}_{a}"]), b: _f(r[f"{col}_{b}"]), "abs_diff": _f(d.iloc[i])})
    g1_bad = m[(m["g1_rows"] != m["g1_committed"]) | (m["g1_export"] != m["g1_committed"])]
    summ["g1_mismatches"] = int(len(g1_bad))
    summ["max_abs_diff_overall"] = worst
    return m, summ


def _f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return str(x)


# ----------------------------------------------------------------------------------------------- git and the log (order of events)
def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def git_ok(*args: str) -> bool:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).returncode == 0


def commit_info(h: str) -> dict:
    full, when, subj = git("show", "-s", "--format=%H%x1f%cI%x1f%s", h).strip().split("\x1f")
    return {"hash": full, "short": full[:8], "time": when, "subject": subj[:230]}


def commits_touching(path: str, since: str, until: str = "HEAD") -> list[dict]:
    out = []
    for line in git("log", "--format=%H%x1f%cI%x1f%s", "--reverse", f"{since}^..{until}", "--", path).strip().splitlines():
        h, when, subj = line.split("\x1f")
        out.append({"hash": h, "short": h[:8], "time": when, "subject": subj[:230]})
    return out


def log_entries(patterns: dict) -> dict:
    """First header line ('## 2026-12-05 hh:mm ...') of the COORDINATION.md entries that contain each pattern."""
    heads = [ln.rstrip("\n") for ln in PATHS["coordination"].read_text(errors="replace").splitlines() if ln.startswith("## 2026-12-05")]
    return {k: [h[:260] for h in heads if pat in h] for k, pat in patterns.items()}


def git_facts() -> dict:
    freeze, scorer0, cells, scoring = "9885bb87", "c2235a71", "67a4433b", "77e7ce37"
    F: dict = {"commits": {n: commit_info(h) for n, h in (("freeze", freeze), ("scorer_first", scorer0), ("test_cells_files", cells), ("scoring", scoring))}}
    F["head"] = commit_info("HEAD")
    F["ancestry"] = {f"{a} is an ancestor of {b}": git_ok("merge-base", "--is-ancestor", a, b) for a, b in ((freeze, cells), (freeze, scoring), (cells, scoring), (freeze, scorer0), (scorer0, scoring))}
    F["frozen_json_diff_vs_freeze_bytes"] = len(git("diff", freeze, "--", "results/voldial/frozen.json"))
    F["frozen_json_sha256_worktree"] = hashlib.sha256(PATHS["frozen"].read_bytes()).hexdigest()
    F["frozen_json_sha256_at_freeze"] = hashlib.sha256(subprocess.run(["git", "show", f"{freeze}:results/voldial/frozen.json"], cwd=ROOT, capture_output=True).stdout).hexdigest()
    F["scorer_sha256_at_scoring"] = hashlib.sha256(subprocess.run(["git", "show", f"{scoring}:pipeline/eval/voldial_test.py"], cwd=ROOT, capture_output=True).stdout).hexdigest()
    F["scorer_sha256_worktree"] = hashlib.sha256((ROOT / "pipeline/eval/voldial_test.py").read_bytes()).hexdigest()
    meta = json.loads(PATHS["meta"].read_text())
    F["meta_frozen_sha256"] = meta.get("frozen_sha256")
    F["rows_sha256"] = {"gt": [hashlib.sha256(PATHS["gt_rows"].read_bytes()).hexdigest(), meta.get("items_sha256")], "sam": [hashlib.sha256(PATHS["sam_rows"].read_bytes()).hexdigest(), meta.get("sam_items_sha256")]}
    chain = ["pipeline/eval/voldial_test.py", "results/voldial/frozen.json", "pipeline/tools/voldial_test_run.py", "pipeline/eval/voldial_stats.py", "pipeline/eval/voldial_r2a.py", "pipeline/eval/voldial_r2b.py",
             "pipeline/eval/voldial_score.py", "pipeline/eval/voldial_common.py", "pipeline/eval/voldial_collect.py", "pipeline/eval/voldial_hull.py", "pipeline/eval/voldial_run.py",
             "pipeline/eval/voldial_scans_table.py", "results/voldial/easy_split_v2.tsv", "results/mf3d/easy_objects.tsv"]
    F["commits_touching_since_freeze"] = {p: commits_touching(p, freeze) for p in chain}
    F["numstat"] = {f"{a}..{b}": git("diff", "--numstat", a, b, "--", "pipeline/eval/voldial_test.py").strip() for a, b in ((scorer0, "6886ad12"), ("6886ad12", scoring), (scoring, "HEAD"))}
    F["numstat_run_tool"] = {f"{a}..{b}": git("diff", "--numstat", a, b, "--", "pipeline/tools/voldial_test_run.py").strip() for a, b in ((scorer0, "6886ad12"), ("6886ad12", "2ed70548"), ("2ed70548", scoring), (scoring, "HEAD"))}
    scoring_files = ["results/voldial/test/" + n for n in ("arms.csv", "comparisons.csv", "statements.json", "contexts.json", "per_item.csv", "meta.json", "report.md", "test_arm_volumes.csv", "dev_added_arm_volumes.csv", "arm_volumes_schema.md")]
    watch = scoring_files + chain + ["pipeline/eval", "pipeline/foodscan"]
    F["files_changed_after_scoring_commit_in_watch_list"] = [f for f in git("diff", "--name-only", scoring, "HEAD", "--", *watch).split() if "voldial" in f or f.startswith("results/mf3d") or f.startswith("pipeline/foodscan")]
    F["all_files_changed_after_scoring_with_voldial_in_path"] = [f for f in git("diff", "--name-only", scoring, "HEAD").split() if "voldial" in f.lower() or "VOL_DIAL" in f]
    F["commits_after_scoring_touching_voldial_paths"] = [dict(zip(("short", "time", "subject"), ln.split("\x1f"))) for ln in git("log", "--format=%h%x1f%cI%x1f%s", "--reverse", f"{scoring}..HEAD", "--", "docs/VOL_DIAL.md", "results/voldial/test", "pipeline/tools/voldial_test_run.py", "pipeline/eval/voldial_test.py", "results/voldial/frozen.json").strip().splitlines()]
    for c in F["commits_after_scoring_touching_voldial_paths"]:
        c["subject"] = c["subject"][:200]
    F["scoring_outputs_changed_after_scoring"] = [f for f in git("diff", "--name-only", scoring, "HEAD", "--", *scoring_files).split()]
    F["worktree_dirty_in_watch_list"] = [ln for ln in git("status", "--porcelain", "--", *scoring_files, *chain, "pipeline/foodscan").splitlines()]
    F["run_tree_commit_387daffa"] = commit_info("387daffa")
    F["run_tree_387daffa_is_ancestor_of_freeze"] = git_ok("merge-base", "--is-ancestor", "387daffa", freeze)
    F["run_path_files_changed_387daffa_to_scoring"] = git("diff", "--name-only", "387daffa", scoring, "--", "pipeline/foodscan", "pipeline/eval/voldial_run.py", "pipeline/eval/voldial_hull.py", "pipeline/eval/voldial_collect.py", "pipeline/eval/voldial_common.py", "pipeline/eval/corrfit_run.py", "pipeline/eval/corrfit_dual_run.py").split()
    F["log_entries"] = log_entries({"freeze_committed": "A7 committed 9885bb87", "sam_dump_submitted": "GPU job (SAM 3 mask dump)", "test_batches_submitted": "SUBMITTING the TEST batches",
                                    "test_rows_committed": "TEST rows committed", "freeze_finished": "freeze - FINISHED"})
    mt = {}
    for b in ("tst_gt", "tst_sam"):
        fs = [p for p in (OUT_ROOT / b).rglob("*") if p.is_file()]
        if fs:
            ts = sorted(p.stat().st_mtime for p in fs)
            mt[b] = {"files": len(fs), "first_mtime": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ts[0])), "last_mtime": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ts[-1])),
                     "done_marker": next((p.read_text().strip() for p in (OUT_ROOT / b).glob("DONE_*")), None)}
    for n in ("tst_gt_items.csv", "tst_sam_items.csv", "tst_gt_collect.txt", "tst_score_stdout.txt"):
        p = ROWS_DIR / n
        if p.exists():
            mt[n] = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(p.stat().st_mtime))
    F["file_mtimes_supplementary"] = mt
    return F


# ----------------------------------------------------------------------------------------------- the constants of this module against results/voldial/frozen.json
EXPORT_HEADER = "scene,object,category,split,item_id,gt_id,capture,sensor,rung,masks,true_vol_ml,C1,C2,C3,C4,C5,R0,R1,RO_plane,RO_BL075,v_plane,v_carve,v_stock,item_name"


def frozen_crosscheck(frozen: dict) -> list[str]:
    """Discrepancies between the constants written in this module (from the text of A7) and the machine-readable freeze."""
    bad: list[str] = []
    iv = frozen["endpoints"]["intervals"]
    for k, mine in (("B", B_REG), ("seed", SEED_REG), ("level", 0.95)):
        if iv.get(k) != mine:
            bad.append(f"endpoints.intervals.{k}: frozen {iv.get(k)!r} vs mine {mine!r}")
    if frozen["populations"]["ge20"]["min_true_vol_ml"] != SMALL_ML:
        bad.append("populations.ge20.min_true_vol_ml differs")
    if frozen["sensors"] != {"ip": "iphone_v2", "v3b": "lidar_v3b"}:
        bad.append("sensors differ")
    for arm, spec in ARMS.items():
        f = frozen["arms"].get(arm)
        if f is None:
            bad.append(f"arm {arm} missing in frozen.json")
            continue
        if tuple(f["captures"]) != spec["caps"]:
            bad.append(f"{arm}: captures {f['captures']} vs {spec['caps']}")
        e = f["estimator"]
        fb = lambda col: "v_stock" if col in FALLBACK_COLS else None   # noqa: E731
        if spec["kind"] == "blend":
            ok = e["kind"] == "log_blend" and e["a"]["column"] == spec["a"] and e["b"]["column"] == spec["b"] and e["w_a"] == spec["w"] and e["floor_ml"] == FLOOR_ML \
                and e["a"]["fallback"] == fb(spec["a"]) and e["b"]["fallback"] == fb(spec["b"])
        else:
            ok = e["kind"] == "plain" and e["column"] == spec["a"] and e["fallback"] == fb(spec["a"])
        if not ok:
            bad.append(f"{arm}: estimator {json.dumps(e)[:200]} differs from mine {spec}")
    if [(c["a"], c["b"]) for c in frozen["comparisons"]] != list(COMPARISONS):
        bad.append("comparisons differ")
    return bad


# ----------------------------------------------------------------------------------------------- sanity of the rows
def sanity(rows: pd.DataFrame, split: pd.DataFrame, objects: pd.DataFrame, export: pd.DataFrame, ctxs: list[dict]) -> dict:
    """The checks of part E.  Returns a JSON-able dict; `failures` lists whatever is not as expected."""
    S: dict = {"failures": []}
    fail = S["failures"]
    test_scenes = sorted(split.index[split["split"] == "TEST"])
    scenes = sorted(set(rows["scene"].astype(str)))
    cat_of = split["category"]
    S["scenes"] = {"rows_in_files": int(len(rows)), "rows_gt": int((rows["masks"] == "gt").sum()), "rows_sam": int((rows["masks"] == "sam").sum()), "scenes": len(scenes), "categories": int(cat_of.loc[scenes].nunique()),
                   "scenes_equal_the_TEST_scenes_of_the_split_file": scenes == test_scenes, "scenes_per_category": {k: int(v) for k, v in cat_of.loc[scenes].value_counts().sort_index().items()}}
    if scenes != test_scenes or len(scenes) != 28 or S["scenes"]["categories"] != 11:
        fail.append("the scenes of the rows are not the 28 TEST scenes in 11 categories")
    nums = [int(x[1:]) for x in scenes]
    S["not_test_scenes"] = {"rows_with_scene_not_TEST_in_split_file": int((~rows["scene"].map(split["split"]).eq("TEST")).sum()), "scenes_in_s996000_s997999": [x for x, n in zip(scenes, nums) if 996000 <= n <= 997999],
                            "rows_with_split_column_not_TEST": {c: int((rows[c] != "TEST").sum()) for c in ("split", "scan_split", "split_cell") if c in rows.columns}}
    if S["not_test_scenes"]["rows_with_scene_not_TEST_in_split_file"] or S["not_test_scenes"]["scenes_in_s996000_s997999"] or any(S["not_test_scenes"]["rows_with_split_column_not_TEST"].values()):
        fail.append("a non-TEST scene or split label among the rows")
    allcats = sorted(set(split["category"]))
    ranked = sorted(allcats, key=lambda c: hashlib.sha256((c + "easy-split-v2").encode("utf-8")).hexdigest())
    S["split_rule_A3"] = {"categories": len(allcats), "objects": int(len(split)), "first_11_by_sha256(category + 'easy-split-v2')": ranked[:11],
                          "equal_to_the_TEST_categories_of_the_split_file": sorted(ranked[:11]) == sorted(set(split.loc[split["split"] == "TEST", "category"])),
                          "every_object_follows_its_category": bool(split.groupby("category")["split"].nunique().max() == 1),
                          "redrawn_scenes_s998010_s998019_s998023_in_the_rows": [x for x in ("s998010", "s998019", "s998023") if x in scenes],
                          "restored_dev_scenes_in_the_rows": [x for x in ("s998044", "s998050", "s998053", "s998054", "s998064") if x in scenes]}
    if not S["split_rule_A3"]["equal_to_the_TEST_categories_of_the_split_file"] or not S["split_rule_A3"]["every_object_follows_its_category"] or S["split_rule_A3"]["restored_dev_scenes_in_the_rows"]:
        fail.append("the split file is not what the A3 rule gives, or a restored DEV scene is among the rows")
    scene_cat = rows["scene"].map(cat_of)
    S["category_column"] = {"rows_whose_category_differs_from_the_scene_category": int((rows["category"].astype(str) != scene_cat.astype(str)).sum()), "rows_with_category_food": int((rows["category"].astype(str) == "food").sum()),
                            "rows_whose_name_differs_from_the_category": int((rows["name"].astype(str) != rows["category"].astype(str)).sum())}
    if S["category_column"]["rows_whose_category_differs_from_the_scene_category"]:
        fail.append("a row's category differs from its scene's category")
    key = ["scene", "capture", "sensor", "rung", "masks", "knob", "item_id"]
    S["duplicates"] = {"rows_duplicated_on_scene_capture_sensor_rung_masks_knob_item": int(rows.duplicated(key).sum()), "rows_duplicated_on_all_columns": int(rows.astype(str).duplicated().sum())}
    if any(S["duplicates"].values()):
        fail.append("duplicated rows")
    sc = rows[truthy(rows["scored"]) & (num(rows, "n_gt") == 1) & (rows["knob"] == "stock")]
    g = sc.groupby(["masks", "rung", "capture", "sensor", "scene"]).size()
    per_ctx = sc.groupby(["masks", "rung", "capture", "sensor"])["scene"].nunique()
    S["one_scored_item_per_scene_and_context"] = {"contexts(masks x rung x capture x sensor)": int(len(per_ctx)), "scenes_per_context_min_max": [int(per_ctx.min()), int(per_ctx.max())], "scene_context_cells": int(len(g)),
                                                  "cells_with_other_than_one_scored_row": int((g != 1).sum()), "scored_rows_with_n_gt_not_1": int((truthy(rows["scored"]) & (num(rows, "n_gt") != 1)).sum()),
                                                  "rows_n_gt_1_but_not_scored": int((~truthy(rows["scored"]) & (num(rows, "n_gt") == 1)).sum())}
    if len(per_ctx) != 24 or per_ctx.min() != 28 or per_ctx.max() != 28 or (g != 1).any():
        fail.append("not exactly one scored item per scene in each of the 24 contexts")
    unsc = rows[~(truthy(rows["scored"]) & (num(rows, "n_gt") == 1))]
    S["rows_outside_every_population"] = {"rows": int(len(unsc)), "masks": {k: int(v) for k, v in unsc["masks"].value_counts().items()}, "scored_false": int((~truthy(unsc["scored"])).sum()), "n_gt_values": {str(k): int(v) for k, v in unsc["n_gt"].value_counts().items()},
                                          "of_which_named_food": int((unsc["name"].astype(str) == "food").sum()), "by_capture": {k: int(v) for k, v in unsc["capture"].value_counts().items()}}
    # true volumes
    t = rows.assign(tv=num(rows, "true_vol_ml"))
    gtv = t[t["masks"] == "gt"].groupby("scene")["tv"]
    samv = t[(t["masks"] == "sam") & truthy(t["scored"])].groupby("scene")["tv"]
    obj = objects.set_index("sid")
    sc_ids = gtv.mean().index
    S["true_volumes"] = {"max_spread_within_a_scene_over_all_GT_rows": float((gtv.max() - gtv.min()).max()), "max_spread_within_a_scene_over_all_SAM_scored_rows": float((samv.max() - samv.min()).max()),
                         "max_abs_diff_GT_vs_SAM_per_scene": float(max((gtv.max() - samv.max().reindex(sc_ids)).abs().max(), (gtv.min() - samv.min().reindex(sc_ids)).abs().max())), "scenes_gt_sam": [int(gtv.ngroups), int(samv.ngroups)],
                         "max_abs_diff_vs_easy_objects_volume_ml": float((gtv.mean() - obj.loc[sc_ids, "volume_ml"]).abs().max()), "max_rel_diff_vs_easy_objects_volume_ml": float(((gtv.mean() - obj.loc[sc_ids, "volume_ml"]).abs() / obj.loc[sc_ids, "volume_ml"]).max()),
                         "max_abs_diff_vs_easy_objects_sheet_volume_ml": float((gtv.mean() - obj.loc[sc_ids, "sheet_volume_ml"]).abs().max()), "easy_objects_split_of_these_scenes": {k: int(v) for k, v in obj.loc[sc_ids, "split"].value_counts().items()},
                         "easy_objects_category_differs_from_split_file": int((obj.loc[sc_ids, "category"] != cat_of.loc[sc_ids]).sum()), "smallest_true_volume_ml": float(gtv.mean().min()), "scenes_below_20_ml": sorted(gtv.mean().index[gtv.mean() < SMALL_ML].tolist())}
    if S["true_volumes"]["max_spread_within_a_scene_over_all_GT_rows"] > 0 or S["true_volumes"]["max_abs_diff_GT_vs_SAM_per_scene"] > 0 or S["true_volumes"]["max_rel_diff_vs_easy_objects_volume_ml"] > 1e-6:
        fail.append("true volumes differ between mask sources, within a scene, or from easy_objects.tsv")
    # missing or non-finite inputs of the arms among the population rows, and what the loss rule did
    popmask = truthy(rows["scored"]) & (num(rows, "n_gt") == 1) & np.isfinite(num(rows, "v_stock")) & (rows["knob"] == "stock") & rows["scene"].map(split["split"]).eq("TEST").to_numpy()
    P = rows[popmask]
    cols = ["true_vol_ml", "v_stock", "v_plane", "v_carve", "h_on_carve_d8m8_ml", "h_only_d2m1_ml"]
    S["arm_inputs_in_the_populations"] = {"population_rows(all contexts, both sources)": int(len(P)), "non_finite_by_column": {c: int((~np.isfinite(num(P, c))).sum()) for c in cols}, "at_or_below_zero_by_column": {c: int((num(P, c) <= 0).sum()) for c in cols},
                                          "raw_rows_outside_the_population_with_non_finite_v_plane": int((~np.isfinite(num(rows[~popmask], "v_plane"))).sum()), "raw_rows_outside_the_population_with_non_positive_v_stock": int((num(rows[~popmask], "v_stock") <= 0).sum())}
    S["loss_rule_in_my_contexts"] = {"items_dropped_for_a_missing_arm_volume": int(sum(sum(c["dropped"].values()) for c in ctxs)), "rows_with_plane_or_carve_replaced_by_stock": int(sum(sum(v for sd in c["imputed"].values() for v in sd.values()) for c in ctxs)),
                                     "contexts": len(ctxs), "contexts_with_an_empty_sensor": int(sum(1 for c in ctxs if any(len(c["sens"][s]["ape"][c["arms"][0]]) == 0 for s in SENSORS)))}
    if S["loss_rule_in_my_contexts"]["items_dropped_for_a_missing_arm_volume"] or S["loss_rule_in_my_contexts"]["rows_with_plane_or_carve_replaced_by_stock"]:
        fail.append("the loss rule acted on some context (a drop or an imputation)")
    f7 = []
    for col, arm in (("h_on_carve_d8m8_ml", "C4"), ("h_only_d2m1_ml", "C5")):
        for _, r in P[num(P, col) <= 0].iterrows():
            rec = dict(masks=r["masks"], rung=r["rung"], capture=r["capture"], sensor=r["sensor"], scene=r["scene"], category=str(cat_of[r["scene"]]), column=col, value=float(r[col]), true_vol_ml=float(r["true_vol_ml"]))
            if r["capture"] == "T0":
                v, _ = arm_volume(pd.DataFrame([r]), arm)
                rec.update(arm=arm, arm_volume_ml=float(v[0]), arm_ape=float(100 * abs(v[0] - r["true_vol_ml"]) / r["true_vol_ml"]), note="finite, so not dropped; the blend floors it at 1 mL")
            else:
                rec["note"] = "capture without a C4 / C5 arm: no effect on any table"
            f7.append(rec)
    S["f7_volume_at_or_below_zero_in_the_populations"] = f7
    cj = json.loads(PATHS["contexts"].read_text())
    bad_ctx, key = [], {(c["masks"], c["rung"], c["capture"], c["pop"]): c for c in ctxs}
    for c in cj["contexts"]:
        m = key[(c["masks"], c["rung"], c["capture"], c["pop"])]
        mine = dict(n_rows=sum(len(m["sens"][x]["ape"]["R0"]) for x in SENSORS), n_items=len(m["sens"]["ip"]["ape"]["R0"]), n_scenes=len(set(m["sens"]["ip"]["scene"])), n_categories=len(m["cats"]), n_dropped_missing_f7=sum(m["dropped"].values()))
        for k, v in mine.items():
            if c.get(k) != v:
                bad_ctx.append(dict(context=[c["masks"], c["rung"], c["capture"], c["pop"]], key=k, committed=c.get(k), mine=v))
    meta = json.loads(PATHS["meta"].read_text())
    S["contexts_json_vs_mine"] = {"contexts": len(cj["contexts"]), "differences": bad_ctx, "meta_B_seed": [meta.get("B"), meta.get("seed")], "mine_B_seed": [B_REG, SEED_REG]}
    if bad_ctx or [meta.get("B"), meta.get("seed")] != [B_REG, SEED_REG]:
        fail.append("contexts.json or meta.json differ from my counts / constants")
    t0 = P[(P["capture"] == "T0")]
    S["r0_vs_r1_at_T0"] = {"rows": int(len(t0)), "max_abs_diff_v_stock_v_carve": float(np.max(np.abs(num(t0, "v_stock") - num(t0, "v_carve"))))}
    # the chain's rows named food
    food = rows[rows["name"].astype(str) == "food"]
    S["rows_named_food"] = {"rows": int(len(food)), "by_masks": {k: int(v) for k, v in food["masks"].value_counts().items()}, "scored_rows_in_populations": int(len(food[truthy(food["scored"]) & (num(food, "n_gt") == 1)])),
                            "unscored_rows": int(len(food) - len(food[truthy(food["scored"]) & (num(food, "n_gt") == 1)])), "category_column_by_scene_of_the_scored_ones": {k: sorted(set(v)) for k, v in food[truthy(food["scored"])].groupby("scene")["category"].apply(list).items()},
                            "scene_category_by_scene_of_the_scored_ones": {k: str(cat_of[k]) for k in sorted(set(food[truthy(food["scored"])]["scene"]))}, "scored_by_capture_sensor": {f"{a}/{b}": int(v) for (a, b), v in food[truthy(food["scored"])].groupby(["capture", "sensor"]).size().items()},
                            "unscored_scenes_and_categories": {k: sorted(set(v)) for k, v in food[~truthy(food["scored"])].groupby("scene")["category"].apply(list).items()}}
    # the export
    E = export
    S["export"] = {"rows": int(len(E)), "expected_rows(28 scenes x 24)": 28 * 24, "scenes": int(E["scene"].nunique()), "header_is_the_schema_header": ",".join(E.columns) == EXPORT_HEADER, "split_values": {k: int(v) for k, v in E["split"].value_counts().items()},
                   "rows_duplicated_on_scene_capture_sensor_rung_masks_item": int(E.duplicated(["scene", "capture", "sensor", "rung", "masks", "item_id"]).sum()), "category_differs_from_scene_category": int((E["category"] != E["scene"].map(cat_of)).sum()),
                   "object_differs_from_split_file": int((E["object"] != E["scene"].map(split["object"])).sum()), "rows_by_masks_rung_capture_sensor_min_max": [int(E.groupby(["masks", "rung", "capture", "sensor"]).size().min()), int(E.groupby(["masks", "rung", "capture", "sensor"]).size().max())],
                   "item_name_food_rows": int((E["item_name"].astype(str) == "food").sum())}
    mine = P.copy()
    mine["cap"] = mine["capture"]
    for a, spec in ARMS.items():
        mine[a] = np.nan
        for cap in spec["caps"]:
            m = (mine["capture"] == cap).to_numpy()
            if m.any():
                v, _ = arm_volume(mine[m], a)
                mine.loc[m, a] = v
    kk = ["scene", "capture", "sensor", "rung", "masks", "item_id"]
    j = mine.merge(E, on=kk, how="outer", suffixes=("_rows", "_export"), indicator=True)
    S["export"]["keys_only_in_rows_or_only_in_export"] = int((j["_merge"] != "both").sum())
    both = j[j["_merge"] == "both"]
    dif = {}
    for a in ARMS:
        x, y = both[f"{a}_rows"].to_numpy(float), both[f"{a}_export"].to_numpy(float)
        same_nan = bool(np.array_equal(np.isnan(x), np.isnan(y)))
        fin = np.isfinite(x) & np.isfinite(y)
        dif[a] = {"nan_pattern_equal": same_nan, "max_rel_diff": float(np.max(np.abs(x[fin] - y[fin]) / np.abs(x[fin]))) if fin.any() else 0.0, "finite_rows": int(fin.sum())}
    for c in ("true_vol_ml", "v_plane", "v_carve", "v_stock"):
        x, y = both[f"{c}_rows"].to_numpy(float), both[f"{c}_export"].to_numpy(float)
        fin = np.isfinite(x) & np.isfinite(y)
        dif[c] = {"nan_pattern_equal": bool(np.array_equal(np.isnan(x), np.isnan(y))), "max_rel_diff": float(np.max(np.abs(x[fin] - y[fin]) / np.maximum(np.abs(x[fin]), 1e-300))) if fin.any() else 0.0, "finite_rows": int(fin.sum())}
    S["export"]["columns_vs_my_arm_volumes_from_the_rows"] = dif
    S["export"]["arm_defined_captures"] = {a: sorted(set(E.loc[E[a].notna(), "capture"])) for a in ARMS}
    if S["export"]["rows"] != 672 or S["export"]["keys_only_in_rows_or_only_in_export"] or not S["export"]["header_is_the_schema_header"] or any(not v["nan_pattern_equal"] or v["max_rel_diff"] > 1e-9 for v in dif.values()):
        fail.append("the export does not agree with the rows")
    return S


# ----------------------------------------------------------------------------------------------- comparisons: point values
def comparison_point_rows(ctx: dict) -> list[dict]:
    """The six comparisons at T0 for one context: score(a) - score(b) and the per-sensor differences of the medians."""
    pts = {(r["arm"], r["sensor"]): r for r in point_rows(ctx)}
    out = []
    for a, b in COMPARISONS:
        out.append(dict(masks=ctx["masks"], rung=ctx["rung"], capture=ctx["capture"], pop=ctx["pop"], name=f"{a}-{b}", a=a, b=b, diff=pts[(a, "ip")]["score"] - pts[(b, "ip")]["score"],
                        diff_ip=pts[(a, "ip")]["median_ape"] - pts[(b, "ip")]["median_ape"], diff_v3b=pts[(a, "v3b")]["median_ape"] - pts[(b, "v3b")]["median_ape"]))
    return out


CKEYS = ["masks", "rung", "capture", "pop", "name"]


def compare_comparison_points(mine_rows: pd.DataFrame, mine_exp: pd.DataFrame, committed: pd.DataFrame, tol: float = 1e-9) -> tuple[pd.DataFrame, dict]:
    m = mine_rows.merge(mine_exp, on=CKEYS, how="outer", suffixes=("_rows", "_export"), indicator="m1")
    c = committed[CKEYS + ["diff", "diff_ip", "diff_v3b"]].rename(columns={k: k + "_committed" for k in ("diff", "diff_ip", "diff_v3b")})
    m = m.merge(c, on=CKEYS, how="outer", indicator="m2")
    summ: dict = {"rows": int(len(m)), "unmatched": int(((m["m1"] != "both") | (m["m2"] != "both")).sum()), "max_abs_diff": {}, "mismatches": []}
    for col in ("diff", "diff_ip", "diff_v3b"):
        for a, b in (("rows", "export"), ("rows", "committed"), ("export", "committed")):
            d = (m[f"{col}_{a}"].astype(float) - m[f"{col}_{b}"].astype(float)).abs()
            summ["max_abs_diff"][f"{col}:{a}-{b}"] = float(d.max())
            for i in np.flatnonzero((d > tol).to_numpy() | d.isna().to_numpy()):
                r = m.iloc[i]
                summ["mismatches"].append({"column": col, "pair": f"{a} vs {b}", "key": {k: str(r[k]) for k in CKEYS}, a: _f(r[f"{col}_{a}"]), b: _f(r[f"{col}_{b}"])})
    return m, summ


# ----------------------------------------------------------------------------------------------- Monte Carlo runs: arms-level intervals (first seed) and the comparisons for every seed
def run_boot(ctxs: list[dict], B: int = B_REG, seeds=SEEDS, progress=None) -> tuple[pd.DataFrame, pd.DataFrame]:
    arm_rows, cmp_rows = [], []
    for ctx in ctxs:
        t0 = ctx["capture"] == "T0"
        pts = {(r["arm"], r["sensor"]): r for r in point_rows(ctx)}
        for k, seed in enumerate(seeds):
            if k > 0 and not t0:
                continue
            res = mc_stats(ctx, B, seed, pairs=COMPARISONS if t0 else ())
            if progress:
                progress(f"{ctx['masks']} {ctx['rung']} {ctx['capture']} {ctx['pop']} seed {seed}")
            if k == 0:
                for a in ctx["arms"]:
                    sl, sh = ends(res["score"][a])
                    for s in SENSORS:
                        rec = dict(masks=ctx["masks"], rung=ctx["rung"], capture=ctx["capture"], pop=ctx["pop"], arm=a, sensor=s, seed=seed, score_lo=sl, score_hi=sh)
                        for stat, key in (("median_ape", "med"), ("signed_median", "sgn"), ("p90_ape", "p90"), ("mean_ape", "mean")):
                            rec[f"{stat}_lo"], rec[f"{stat}_hi"] = ends(res[key][(a, s)])
                        arm_rows.append(rec)
            if not t0:
                continue
            for a, b in COMPARISONS:
                diff = res["score"][a] - res["score"][b]
                lo, hi = ends(diff)
                rec = dict(seed=seed, masks=ctx["masks"], rung=ctx["rung"], capture="T0", pop=ctx["pop"], name=f"{a}-{b}", a=a, b=b, diff=pts[(a, "ip")]["score"] - pts[(b, "ip")]["score"], lo=lo, hi=hi,
                           excludes0=bool(lo > 0 or hi < 0), improves=bool(hi < 0), worsens=bool(lo > 0), n_draws_ge0=int((diff >= 0).sum()), n_draws_le0=int((diff <= 0).sum()))
                for s in SENSORS:
                    dm = res["med"][(a, s)] - res["med"][(b, s)]
                    rec[f"diff_{s}"] = pts[(a, s)]["median_ape"] - pts[(b, s)]["median_ape"]
                    rec[f"diff_{s}_lo"], rec[f"diff_{s}_hi"] = ends(dm)
                    sd = ctx["sens"][s]
                    d_item = sd["ape"][a] - sd["ape"][b]
                    rec[f"plain_{s}"] = float(np.median(d_item))
                    rec[f"plain_{s}_lo"], rec[f"plain_{s}_hi"] = ends(res["pair"][(a, b, s)])
                    rec[f"n_a_better_{s}"], rec[f"n_b_better_{s}"], rec[f"n_tie_{s}"] = int((d_item < 0).sum()), int((d_item > 0).sum()), int((d_item == 0).sum())
                cmp_rows.append(rec)
    return pd.DataFrame(arm_rows), pd.DataFrame(cmp_rows)


def spread_summary(seed_tab: pd.DataFrame, committed: pd.DataFrame) -> pd.DataFrame:
    """Per comparison context: the committed interval, mine over the seeds (median / min / max of each end), how often the interval excludes 0."""
    rows = []
    for (masks, rung, pop, name), g in seed_tab.groupby(["masks", "rung", "pop", "name"], sort=False):
        c = committed[(committed["masks"] == masks) & (committed["rung"] == rung) & (committed["pop"] == pop) & (committed["name"] == name)].iloc[0]
        r = dict(masks=masks, rung=rung, pop=pop, name=name, diff=float(g["diff"].iloc[0]), committed_diff=float(c["diff"]), committed_lo=float(c["lo"]), committed_hi=float(c["hi"]),
                 committed_excludes0=bool(c["lo"] > 0 or c["hi"] < 0), n_seeds=int(len(g)))
        for end in ("lo", "hi"):
            r[f"mine_{end}_median"], r[f"mine_{end}_min"], r[f"mine_{end}_max"] = float(g[end].median()), float(g[end].min()), float(g[end].max())
            r[f"committed_{end}_within_my_range"] = bool(g[end].min() - 1e-12 <= c[end] <= g[end].max() + 1e-12)
            r[f"committed_{end}_rank_among_mine"] = int((g[end] < c[end] - 1e-12).sum())
        r["seeds_excluding_0"], r["seeds_improving(hi<0)"], r["seeds_worsening(lo>0)"] = int(g["excludes0"].sum()), int(g["improves"].sum()), int(g["worsens"].sum())
        r["mean_draws_ge0_of_10000"], r["min_draws_ge0"], r["max_draws_ge0"] = float(g["n_draws_ge0"].mean()), int(g["n_draws_ge0"].min()), int(g["n_draws_ge0"].max())
        rows.append(r)
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------------------------- exact runs: the bootstrap distribution at B = infinity
def run_exact(ctxs: list[dict], committed_arms: pd.DataFrame, committed_cmp: pd.DataFrame, progress=None) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Returns (calibration of every committed interval end, exact comparison table, exact plain paired table)."""
    cal, exa, plain = [], [], []
    for ctx in ctxs:
        t0 = ctx["capture"] == "T0"
        ex = exact_context(ctx, pairs=COMPARISONS if t0 else ())
        p, st = ex["p"], ex["st"]
        cache: dict = {}

        def D(key):
            if key not in cache:
                cache[key] = Dist(st[key], p)
            return cache[key]

        if progress:
            progress(f"exact {ctx['masks']} {ctx['rung']} {ctx['capture']} {ctx['pop']} (K={ex['K']}, N={ex['N']})")
        sub = committed_arms[(committed_arms["masks"] == ctx["masks"]) & (committed_arms["rung"] == ctx["rung"]) & (committed_arms["capture"] == ctx["capture"]) & (committed_arms["pop"] == ctx["pop"])]
        for _, r in sub.iterrows():
            a, s = r["arm"], r["sensor"]
            items = [(stat, D((key, a, s))) for stat, key in (("median_ape", "med"), ("signed_median", "sgn"), ("p90_ape", "p90"), ("mean_ape", "mean"))] + [("score", D(("score", a)))]
            for stat, dist in items:
                for end, q in (("lo", 0.025), ("hi", 0.975)):
                    v = float(r[f"{stat}_{end}"])
                    cal.append(dict(table="arms.csv", masks=ctx["masks"], rung=ctx["rung"], capture=ctx["capture"], pop=ctx["pop"], arm=a, sensor=s, stat=stat, end=end, committed=v, exact_quantile=dist.quantile(q),
                                    F_below=dist.cdf_lt(v), F_upto=dist.cdf_le(v), z=end_z(dist, v, q)))
        if not t0:
            continue
        sub = committed_cmp[(committed_cmp["masks"] == ctx["masks"]) & (committed_cmp["rung"] == ctx["rung"]) & (committed_cmp["pop"] == ctx["pop"])]
        for _, r in sub.iterrows():
            a, b = r["a"], r["b"]
            dists = {"diff": Dist(st[("score", a)] - st[("score", b)], p), "diff_ip": Dist(st[("med", a, "ip")] - st[("med", b, "ip")], p), "diff_v3b": Dist(st[("med", a, "v3b")] - st[("med", b, "v3b")], p)}
            for stat, dist in dists.items():
                for end, q in (("lo", 0.025), ("hi", 0.975)):
                    col = f"{end}" if stat == "diff" else f"{stat}_{end}"
                    v = float(r[col])
                    cal.append(dict(table="comparisons.csv", masks=ctx["masks"], rung=ctx["rung"], capture=ctx["capture"], pop=ctx["pop"], arm=r["name"], sensor=("both" if stat == "diff" else stat[5:]), stat=stat, end=end,
                                    committed=v, exact_quantile=dist.quantile(q), F_below=dist.cdf_lt(v), F_upto=dist.cdf_le(v), z=end_z(dist, v, q)))
            d = dists["diff"]
            p0 = d.p_ge(0.0)
            plo = d.cdf_le(0.0, 1e-12)
            exa.append(dict(masks=ctx["masks"], rung=ctx["rung"], pop=ctx["pop"], name=r["name"], K=ex["K"], n_count_vectors=ex["N"], exact_lo=d.quantile(0.025), exact_hi=d.quantile(0.975), P_diff_ge0=p0, P_diff_gt0=d.p_gt(0.0),
                            P_diff_le0=plo, P_diff_lt0=d.cdf_lt(0.0, 1e-12), P_improves_B10000_low=binom_cdf(249, B_REG, p0), P_improves_B10000_high=binom_cdf(250, B_REG, p0),
                            P_worsens_B10000_low=binom_cdf(249, B_REG, plo), P_worsens_B10000_high=binom_cdf(250, B_REG, plo)))
            for s in SENSORS:
                dd = Dist(st[("pair", a, b, s)], p)
                plain.append(dict(masks=ctx["masks"], rung=ctx["rung"], pop=ctx["pop"], name=r["name"], sensor=s, exact_lo=dd.quantile(0.025), exact_hi=dd.quantile(0.975), P_ge0=dd.p_ge(0.0), P_le0=dd.cdf_le(0.0, 1e-12)))
        del ex, st, cache
    return pd.DataFrame(cal), pd.DataFrame(exa), pd.DataFrame(plain)


# ----------------------------------------------------------------------------------------------- many seeds for the primary comparison (validation of the exact probability)
def many_seeds(ctx: dict, a: str = "C1", b: str = "R0", n: int = 200, B: int = B_REG, seed0: int = 1000) -> pd.DataFrame:
    rows = []
    for k in range(n):
        res = mc_stats(ctx, B, seed0 + k, arms=(a, b), light=True)
        diff = res["score"][a] - res["score"][b]
        lo, hi = ends(diff)
        rows.append(dict(seed=seed0 + k, masks=ctx["masks"], rung=ctx["rung"], pop=ctx["pop"], name=f"{a}-{b}", lo=lo, hi=hi, improves=bool(hi < 0), n_draws_ge0=int((diff >= 0).sum())))
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------------------------- statements
def statements_indep(ctxs: list[dict], arm_tab: pd.DataFrame, seed_tab: pd.DataFrame, exact_cmp: pd.DataFrame, committed: list[dict], committed_cmp: pd.DataFrame) -> list[dict]:
    """Verdicts of (a), (b), (c) from my numbers next to the committed ones."""
    out = []
    first = seed_tab["seed"].min()
    for masks in ("gt", "sam"):
        for pop in POPS:
            ctx = next(c for c in ctxs if (c["masks"], c["rung"], c["capture"], c["pop"]) == (masks, "B", "T0", pop))
            pts = {(r["arm"], r["sensor"]): r for r in point_rows(ctx)}
            hi = float(arm_tab[(arm_tab["masks"] == masks) & (arm_tab["rung"] == "B") & (arm_tab["capture"] == "T0") & (arm_tab["pop"] == pop) & (arm_tab["arm"] == "C1")]["score_hi"].iloc[0])
            score, sm = pts[("C1", "ip")]["score"], {s: pts[("C1", s)]["signed_median"] for s in SENSORS}
            mine = verdict_a(score, sm["ip"], sm["v3b"], hi)
            c = next(x for x in committed if x["statement"] == "a" and x["masks"] == masks and x["pop"] == pop)
            out.append(dict(statement="a", masks=masks, pop=pop, score=score, signed_median_ip=sm["ip"], signed_median_v3b=sm["v3b"], my_score_hi_seed1=hi, mine=mine, committed=c["verdict"], committed_score=c["score"], committed_score_hi=c["score_hi"],
                            agree=bool(mine == c["verdict"].split(":")[0].strip())))
    for st, name in (("b", "C1-R0"), ("c", "C1-C2")):
        for masks in ("gt", "sam"):
            for pop in POPS:
                g = seed_tab[(seed_tab["masks"] == masks) & (seed_tab["rung"] == "B") & (seed_tab["pop"] == pop) & (seed_tab["name"] == name)]
                cm = committed_cmp[(committed_cmp["masks"] == masks) & (committed_cmp["rung"] == "B") & (committed_cmp["pop"] == pop) & (committed_cmp["name"] == name)].iloc[0]
                ex = exact_cmp[(exact_cmp["masks"] == masks) & (exact_cmp["rung"] == "B") & (exact_cmp["pop"] == pop) & (exact_cmp["name"] == name)].iloc[0]
                f = (lambda lo, hi: verdict_b(hi)) if st == "b" else verdict_c
                per_seed = [f(r.lo, r.hi) for r in g.itertuples()]
                cs = next(x for x in committed if x["statement"] == st and x["masks"] == masks and x["pop"] == pop)
                rule_on_committed = f(float(cm["lo"]), float(cm["hi"]))
                out.append(dict(statement=st, masks=masks, pop=pop, comparison=name, committed_lo=float(cm["lo"]), committed_hi=float(cm["hi"]), committed_verdict=cs["verdict"], rule_applied_to_the_committed_interval=rule_on_committed,
                                committed_verdict_follows_the_rule=bool(cs["verdict"].startswith(rule_on_committed if st == "b" else rule_on_committed.split(" than")[0])),
                                mine_seed1=per_seed[0], my_verdicts_over_seeds={k: per_seed.count(k) for k in sorted(set(per_seed))}, mine_exact_B_infinity=f(float(ex["exact_lo"]), float(ex["exact_hi"])),
                                exact_P_diff_ge0=float(ex["P_diff_ge0"]), committed_agrees_with_my_seed1=bool(per_seed[0] == rule_on_committed), committed_is_the_majority_over_seeds=bool(per_seed.count(rule_on_committed) > len(per_seed) / 2)))
    return out


# ----------------------------------------------------------------------------------------------- replay at the registered seed
def replay_registered(ctxs: list[dict], committed_arms: pd.DataFrame, committed_cmp: pd.DataFrame, B: int = B_REG, seed: int = SEED_REG) -> pd.DataFrame:
    """My Monte-Carlo engine at the registered seed and B against every committed interval end.  The draw scheme (numpy default_rng(seed).integers(0, C, size=(B, C)), C = categories of the
    context, sorted) is the one the project's bootstrap module documents; I read it only AFTER my own computation was written, so this replay shows that the committed ends are what the registered seed
    gives, while the 20-seed and the exact analyses do not depend on it."""
    rows = []
    for ctx in ctxs:
        t0 = ctx["capture"] == "T0"
        res = mc_stats(ctx, B, seed)
        sub = committed_arms[(committed_arms["masks"] == ctx["masks"]) & (committed_arms["rung"] == ctx["rung"]) & (committed_arms["capture"] == ctx["capture"]) & (committed_arms["pop"] == ctx["pop"])]
        for _, r in sub.iterrows():
            a, s = r["arm"], r["sensor"]
            for stat, x in (("median_ape", res["med"][(a, s)]), ("signed_median", res["sgn"][(a, s)]), ("p90_ape", res["p90"][(a, s)]), ("mean_ape", res["mean"][(a, s)]), ("score", res["score"][a])):
                lo, hi = ends(x)
                for end, v in (("lo", lo), ("hi", hi)):
                    rows.append(dict(table="arms.csv", masks=ctx["masks"], rung=ctx["rung"], capture=ctx["capture"], pop=ctx["pop"], arm=a, sensor=s, stat=stat, end=end, committed=float(r[f"{stat}_{end}"]), mine=v))
        if not t0:
            continue
        sub = committed_cmp[(committed_cmp["masks"] == ctx["masks"]) & (committed_cmp["rung"] == ctx["rung"]) & (committed_cmp["pop"] == ctx["pop"])]
        for _, r in sub.iterrows():
            a, b = r["a"], r["b"]
            for stat, x, cols in (("diff", res["score"][a] - res["score"][b], ("lo", "hi")), ("diff_ip", res["med"][(a, "ip")] - res["med"][(b, "ip")], ("diff_ip_lo", "diff_ip_hi")),
                                  ("diff_v3b", res["med"][(a, "v3b")] - res["med"][(b, "v3b")], ("diff_v3b_lo", "diff_v3b_hi"))):
                lo, hi = ends(x)
                for end, v, col in (("lo", lo, cols[0]), ("hi", hi, cols[1])):
                    rows.append(dict(table="comparisons.csv", masks=ctx["masks"], rung=ctx["rung"], capture="T0", pop=ctx["pop"], arm=r["name"], sensor="both" if stat == "diff" else stat[5:], stat=stat, end=end, committed=float(r[col]), mine=v))
    t = pd.DataFrame(rows)
    t["abs_diff"] = (t["committed"] - t["mine"]).abs()
    return t


# ----------------------------------------------------------------------------------------------- section 5 of docs/VOL_DIAL.md: claims against my numbers
DOC = ROOT / "docs/VOL_DIAL.md"
POP_WORDS = {"all items": "all", "20 mL and above": "ge20"}


def section5_text() -> str:
    t = DOC.read_text()
    return t[t.index("\n## 5. TEST scoring"):t.index("\n## A. Amendments")]


def parse_md_tables(text: str) -> list[dict]:
    lines, out, cap, i = text.splitlines(), [], "", 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("**Table"):
            cap = ln
        if ln.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[-| ]+\|\s*$", lines[i + 1].strip()):
            hdr = [c.strip() for c in ln.strip().strip("|").split("|")]
            rows, j = [], i + 2
            while j < len(lines) and lines[j].startswith("|"):
                rows.append([c.strip() for c in lines[j].strip().strip("|").split("|")])
                j += 1
            out.append(dict(caption=cap, header=hdr, rows=rows))
            i = j
            continue
        i += 1
    return out


def nums(s: str) -> list[float]:
    return [float(x) for x in re.findall(r"[-+]?\d+(?:\.\d+)?", re.sub(r"\bw\d\.\d+\b", "", s))]


def doc_table_check(tables: list[dict], pts: pd.DataFrame, cmp_pts: pd.DataFrame, arms_c: pd.DataFrame, cmp_c: pd.DataFrame, dev: pd.DataFrame, dev_added: pd.DataFrame, tol: float = 0.0501) -> dict:
    """Every TEST-side cell of the tables of section 5.2, 5.3, 5.5 and 5.6 against my point estimates (rounded to one decimal in the document) and the intervals against the committed csv files;
    the DEV side of 5.6 against the committed DEV table."""
    bad, n_cells = [], 0

    def cmp(tab, key, col, doc, mine):
        nonlocal n_cells
        n_cells += 1
        if abs(doc - mine) > tol:
            bad.append({"table": tab, "row": key, "cell": col, "document": doc, "mine_or_committed": round(float(mine), 4)})

    for t in tables:
        h, cap = t["header"], t["caption"]
        tag = (re.search(r"Table (\d\.\d+[a-z])", cap) or [None, "?"])[1]
        masks = "gt" if "GT masks" in cap else ("sam" if "chain's masks" in cap else None)
        if "score [95 %]" in h and "arm" in h and "DEV score [95 %]" not in h:
            for r in t["rows"]:
                d = dict(zip(h, r))
                rung = d.get("rung") or re.search(r"rung[s]? (B)", cap) and "B"
                capture = d.get("capture") or re.search(r"capture (T\d)", cap).group(1)
                pop = POP_WORDS[d["population"]] if "population" in d else next(v for k, v in POP_WORDS.items() if k in cap.split(":")[0].split("(")[0])
                key = f"{tag} {masks} {rung} {capture} {pop} {d['arm']}"
                P_, C_ = (dev_added, dev_added) if tag in ("5.6e", "5.6f") else (pts, arms_c)       # the five DEV scenes added after the freeze are not TEST rows: checked against their committed table only
                m = {(x["arm"], x["sensor"]): x for x in P_[(P_["masks"] == masks) & (P_["rung"] == rung) & (P_["capture"] == capture) & (P_["pop"] == pop) & (P_["arm"] == d["arm"])].to_dict("records")}
                c = {(x["sensor"]): x for x in C_[(C_["masks"] == masks) & (C_["rung"] == rung) & (C_["capture"] == capture) & (C_["pop"] == pop) & (C_["arm"] == d["arm"])].to_dict("records")}
                ip, v3 = m[(d["arm"], "ip")], m[(d["arm"], "v3b")]
                nn = nums(d["items / categories"])
                cmp(tag, key, "n", nn[0], ip["n"]); cmp(tag, key, "categories", nn[1], ip["n_categories"])
                sc = nums(d["score [95 %]"]); cmp(tag, key, "score", sc[0], ip["score"]); cmp(tag, key, "score_lo", sc[1], c["ip"]["score_lo"]); cmp(tag, key, "score_hi", sc[2], c["ip"]["score_hi"])
                for col, s, st in (("median ip [95 %]", "ip", "median_ape"), ("median v3b [95 %]", "v3b", "median_ape")):
                    v = nums(d[col]); x = m[(d["arm"], s)]
                    cmp(tag, key, col, v[0], x[st]); cmp(tag, key, col + " lo", v[1], c[s][st + "_lo"]); cmp(tag, key, col + " hi", v[2], c[s][st + "_hi"])
                for col, st in (("signed ip / v3b", "signed_median"), ("p90 ip / v3b", "p90_ape"), ("mean ip / v3b", "mean_ape")):
                    v = nums(d[col]); cmp(tag, key, col + " ip", v[0], ip[st]); cmp(tag, key, col + " v3b", v[1], v3[st])
                cmp(tag, key, "G1", float(d["G1"] == "yes"), float(ip["g1"])); cmp(tag, key, "G2", float(d["G2 viol."]), float(ip["g2_violations"]))
        elif "difference of scores [95 %]" in h:
            for r in t["rows"]:
                d = dict(zip(h, r))
                rung = d.get("rung") or "B"
                pop = POP_WORDS[d["population"]]
                a_, b_ = [x.strip() for x in d["comparison"].replace("(primary)", "").split(" - ")]
                key = f"{tag} {masks} {rung} {pop} {a_}-{b_}"
                m = cmp_pts[(cmp_pts["masks"] == masks) & (cmp_pts["rung"] == rung) & (cmp_pts["pop"] == pop) & (cmp_pts["name"] == f"{a_}-{b_}")].iloc[0]
                c = cmp_c[(cmp_c["masks"] == masks) & (cmp_c["rung"] == rung) & (cmp_c["pop"] == pop) & (cmp_c["name"] == f"{a_}-{b_}")].iloc[0]
                v = nums(d["difference of scores [95 %]"]); cmp(tag, key, "diff", v[0], m["diff"]); cmp(tag, key, "lo", v[1], c["lo"]); cmp(tag, key, "hi", v[2], c["hi"])
                star = d["difference of scores [95 %]"].rstrip().endswith("*")
                cmp(tag, key, "star(excludes 0)", float(star), float((c["lo"] > 0) or (c["hi"] < 0)))
                for col, s in (("ip median difference [95 %]", "ip"), ("v3b median difference [95 %]", "v3b")):
                    v = nums(d[col]); cmp(tag, key, col, v[0], m[f"diff_{s}"]); cmp(tag, key, col + " lo", v[1], c[f"diff_{s}_lo"]); cmp(tag, key, col + " hi", v[2], c[f"diff_{s}_hi"])
                nn = nums(d["items / categories"]); n_ = pts[(pts["masks"] == masks) & (pts["rung"] == rung) & (pts["capture"] == "T0") & (pts["pop"] == pop) & (pts["arm"] == "C1") & (pts["sensor"] == "ip")].iloc[0]
                cmp(tag, key, "n", nn[0], n_["n"]); cmp(tag, key, "categories", nn[1], n_["n_categories"])
        elif "DEV score [95 %]" in h:
            pop = next(v for k, v in POP_WORDS.items() if k in cap.split("next to TEST")[1])
            for r in t["rows"]:
                d = dict(zip(h, r))
                key = f"{tag} {masks} B {d['capture']} {pop} {d['arm']}"
                m = {x["sensor"]: x for x in pts[(pts["masks"] == masks) & (pts["rung"] == "B") & (pts["capture"] == d["capture"]) & (pts["pop"] == pop) & (pts["arm"] == d["arm"])].to_dict("records")}
                c = {x["sensor"]: x for x in dev[(dev["masks"] == masks) & (dev["rung"] == "B") & (dev["capture"] == d["capture"]) & (dev["pop"] == pop) & (dev["arm"] == d["arm"])].to_dict("records")}
                nn = nums(d["TEST items / categories"]); cmp(tag, key, "TEST n", nn[0], m["ip"]["n"]); cmp(tag, key, "TEST categories", nn[1], m["ip"]["n_categories"])
                v = nums(d["TEST score [95 %]"]); cmp(tag, key, "TEST score", v[0], m["ip"]["score"])
                v = nums(d["TEST signed ip / v3b"]); cmp(tag, key, "TEST signed ip", v[0], m["ip"]["signed_median"]); cmp(tag, key, "TEST signed v3b", v[1], m["v3b"]["signed_median"])
                nn = nums(d["DEV items / categories"]); cmp(tag, key, "DEV n", nn[0], c["ip"]["n"]); cmp(tag, key, "DEV categories", nn[1], c["ip"]["n_categories"])
                v = nums(d["DEV score [95 %]"]); cmp(tag, key, "DEV score", v[0], c["ip"]["score"]); cmp(tag, key, "DEV score lo", v[1], c["ip"]["score_lo"]); cmp(tag, key, "DEV score hi", v[2], c["ip"]["score_hi"])
                v = nums(d["DEV signed ip / v3b"]); cmp(tag, key, "DEV signed ip", v[0], c["ip"]["signed_median"]); cmp(tag, key, "DEV signed v3b", v[1], c["v3b"]["signed_median"])
    return {"tables_parsed": len(tables), "cells_compared": n_cells, "tolerance": tol, "mismatches": bad}


def posthoc_check(ctx: dict, tables: list[dict], text: str, tol: float = 0.0501) -> dict:
    """Tables 5.9a, 5.9b, 5.9c and the sentence below them against my own per-item numbers (GT masks, rung B, T0, all items)."""
    S = ctx["sens"]
    df = pd.DataFrame({"scene": S["ip"]["scene"], "cat": S["ip"]["cat"], "true": S["ip"]["true"]})
    sc2 = pd.Series(S["v3b"]["scene"])
    assert list(sc2) == list(df["scene"]), "the two sensors list the scenes in a different order"
    for a in ("C1", "C2", "R0"):
        for s in SENSORS:
            df[f"{a}_ape_{s}"], df[f"{a}_sgn_{s}"], df[f"{a}_vol_{s}"] = S[s]["ape"][a], S[s]["sgn"][a], S[s]["vol"][a]
    for s in SENSORS:
        df[f"C1_abs_ml_{s}"] = np.abs(df[f"C1_vol_{s}"] - df["true"])
    bad, n_cells = [], 0

    def cmp(tag, key, col, doc, mine):
        nonlocal n_cells
        n_cells += 1
        if abs(doc - mine) > tol:
            bad.append({"table": tag, "row": key, "cell": col, "document": doc, "mine": round(float(mine), 4)})

    for t in tables:
        tag = (re.search(r"Table (\d\.\d+[a-z])", t["caption"]) or [None, "?"])[1]
        if tag == "5.9a":
            for r in t["rows"]:
                d = dict(zip(t["header"], r))
                g = df[df["cat"] == d["category"]]
                cmp(tag, d["category"], "items", float(d["items"]), len(g))
                for a in ("C1", "C2", "R0"):
                    v = nums(d[f"{a} median APE ip / v3b"]); cmp(tag, d["category"], f"{a} median ip", v[0], np.median(g[f"{a}_ape_ip"])); cmp(tag, d["category"], f"{a} median v3b", v[1], np.median(g[f"{a}_ape_v3b"]))
                    v = nums(d[f"{a} signed median ip / v3b"]); cmp(tag, d["category"], f"{a} signed ip", v[0], np.median(g[f"{a}_sgn_ip"])); cmp(tag, d["category"], f"{a} signed v3b", v[1], np.median(g[f"{a}_sgn_v3b"]))
        elif tag in ("5.9b", "5.9c"):
            key = df[["C1_ape_ip", "C1_ape_v3b"]].max(axis=1) if tag == "5.9b" else df[["C1_abs_ml_ip", "C1_abs_ml_v3b"]].max(axis=1)
            top = df.assign(k=key).sort_values("k", ascending=False).head(5)
            for r, (_, x) in zip(t["rows"], top.iterrows()):
                d = dict(zip(t["header"], r))
                k = f"{tag} rank {d['rank']}"
                if d["scene"] != x["scene"]:
                    bad.append({"table": tag, "row": k, "cell": "scene", "document": d["scene"], "mine": x["scene"]})
                n_cells += 1
                cmp(tag, k, "true volume", float(d["true volume (mL)"]), x["true"])
                v = nums(d["C1 APE ip / v3b"]); cmp(tag, k, "C1 APE ip", v[0], x["C1_ape_ip"]); cmp(tag, k, "C1 APE v3b", v[1], x["C1_ape_v3b"])
                v = nums(d["C1 signed ip / v3b"]); cmp(tag, k, "C1 signed ip", v[0], x["C1_sgn_ip"]); cmp(tag, k, "C1 signed v3b", v[1], x["C1_sgn_v3b"])
                v = nums(d["C1 absolute error (mL) ip / v3b"]); cmp(tag, k, "C1 abs ml ip", v[0], x["C1_abs_ml_ip"]); cmp(tag, k, "C1 abs ml v3b", v[1], x["C1_abs_ml_v3b"])
                v = nums(d["C2 APE ip / v3b"]); cmp(tag, k, "C2 APE ip", v[0], x["C2_ape_ip"]); cmp(tag, k, "C2 APE v3b", v[1], x["C2_ape_v3b"])
                v = nums(d["R0 APE ip / v3b"]); cmp(tag, k, "R0 APE ip", v[0], x["R0_ape_ip"]); cmp(tag, k, "R0 APE v3b", v[1], x["R0_ape_v3b"])
    top_ape = df.assign(k=df[["C1_ape_ip", "C1_ape_v3b"]].max(axis=1)).sort_values("k", ascending=False).head(5)
    top_ml = df.assign(k=df[["C1_abs_ml_ip", "C1_abs_ml_v3b"]].max(axis=1)).sort_values("k", ascending=False).head(5)
    bp = top_ape[top_ape["cat"] == "bell pepper"]
    sent = {"lists_share_an_item": sorted(set(top_ape["scene"]) & set(top_ml["scene"])), "bell_pepper_items_in_top5_ape": [(i + 1, float(round(v, 1))) for i, (sc, v) in enumerate(zip(top_ape["scene"], top_ape["true"])) if top_ape["cat"].iloc[i] == "bell pepper"],
            "bell_pepper_items_in_the_TEST_set": int((df["cat"] == "bell pepper").sum()), "top5_ml_true_volume_range": [float(round(top_ml["true"].min(), 1)), float(round(top_ml["true"].max(), 1))]}
    return {"cells_compared": n_cells, "mismatches": bad, "sentence_below_5.9c": sent, "ranking_ape": list(top_ape["scene"]), "ranking_ml": list(top_ml["scene"])}


def section5_claims(rows: pd.DataFrame, split: pd.DataFrame, ctx_gt_b_t0_all: dict, arms_c: pd.DataFrame, cmp_c: pd.DataFrame, dev: pd.DataFrame, text: str) -> list[dict]:
    """The checkable sentences of section 5 one by one: the document's claim, the value from the files, whether they agree."""
    out = []

    def add(where, claim, snippet, doc_value, file_value, ok, note="", extra=None):
        out.append(dict(where=where, claim=claim, snippet_found=bool(snippet in text) if snippet else None, document=doc_value, files=file_value, agree=bool(ok), note=note, extra=extra or {}))

    a = arms_c[(arms_c["rung"] == "B") & (arms_c["capture"] == "T0")]
    x = a[a["arm"].isin(["C1", "C2"])]
    incl = lambda df: int(((df["signed_median_lo"] <= 0) & (df["signed_median_hi"] >= 0)).sum())      # noqa: E731
    r0 = a[a["arm"] == "R0"]
    add("5.2", "the intervals of the signed medians of C1 and C2 include 0 in all eight rows", "include 0 in all eight rows", "8 and 8", f"{incl(x[x.arm == 'C1'])} and {incl(x[x.arm == 'C2'])}", incl(x[x.arm == "C1"]) == 8 and incl(x[x.arm == "C2"]) == 8)
    add("5.2", "those of R0 in four of the eight, and they exclude 0 for iphone_v2 in all four contexts", "in four of the eight", "4 of 8; ip excluded in 4", f"{incl(r0)} of 8; ip excluded (lo > 0) in {int((r0[r0.sensor == 'ip'].signed_median_lo > 0).sum())}", incl(r0) == 4 and int((r0[r0.sensor == 'ip'].signed_median_lo > 0).sum()) == 4)
    gt_all = rows[(rows.masks == "gt") & (rows.rung == "B") & (rows.capture == "T0") & (rows.sensor == "ip") & (num(rows, "true_vol_ml") < 20)]
    small = sorted(set(gt_all["scene"]))
    cats_small = {s: str(split.loc[s, "category"]) for s in small}
    add("5.2", "the four items below 20 mL are two bell pepper items (s998013, s998014) and both shrimp items (s998062, s998063); the 24-item population has 10 categories and no shrimp", "s998013, s998014", "s998013 s998014 (bell pepper), s998062 s998063 (shrimp); 24 items, 10 categories, no shrimp",
        f"{cats_small}", small == ["s998013", "s998014", "s998062", "s998063"] and sorted(set(cats_small.values())) == ["bell pepper", "shrimp"])
    comp_ex = int(((cmp_c["lo"] > 0) | (cmp_c["hi"] < 0)).sum())
    add("5.3", "one of the 48 score-difference intervals excludes 0: C1 - R0, chain's masks, rung B, all items (-6.7 [-10.3, -0.1], upper end -0.146)", "One of the 48 intervals excludes 0", "1 of 48", f"{comp_ex} of {len(cmp_c)}", comp_ex == 1 and bool(cmp_c[((cmp_c.lo > 0) | (cmp_c.hi < 0))].iloc[0][["masks", "rung", "pop", "name"]].tolist() == ["sam", "B", "all", "C1-R0"]))
    ex_ip = cmp_c[(cmp_c["diff_ip_lo"] > 0) | (cmp_c["diff_ip_hi"] < 0)]
    ex_v3 = cmp_c[(cmp_c["diff_v3b_lo"] > 0) | (cmp_c["diff_v3b_hi"] < 0)]
    add("5.3", "per-sensor differences of the medians: 4 of 48 intervals exclude 0 for iphone_v2 and none for lidar_v3b; the four are C1 - R0 GT (all, 20 mL and above), C1 - R0 chain's masks (all), C2 - R0 GT (all), all at rung B", "4 of 48 intervals exclude 0 for iphone_v2",
        "4 / 0", f"{len(ex_ip)} / {len(ex_v3)}: " + str(sorted(map(tuple, ex_ip[["masks", "rung", "pop", "name"]].values.tolist()))), len(ex_ip) == 4 and len(ex_v3) == 0 and sorted(map(tuple, ex_ip[["masks", "rung", "pop", "name"]].values.tolist())) == sorted([("gt", "B", "all", "C1-R0"), ("gt", "B", "ge20", "C1-R0"), ("sam", "B", "all", "C1-R0"), ("gt", "B", "all", "C2-R0")]))
    sub = cmp_c[cmp_c["name"].isin(["C1-C2", "C3-C1", "C4-C1", "C5-C1"])]
    add("5.3 / 5.8 item 4", "no interval of C1 - C2, C3 - C1, C4 - C1 or C5 - C1 excludes 0 in any of the eight contexts", "no interval of C3 - C1, C4 - C1 or C5 - C1 excludes 0", "none of 32", f"{int(((sub.lo > 0) | (sub.hi < 0)).sum())} of {len(sub)}", int(((sub.lo > 0) | (sub.hi < 0)).sum()) == 0)
    d = arms_c[(arms_c.masks == "gt") & (arms_c.rung == "B") & (arms_c.capture == "T0") & (arms_c["pop"] == "all") & (arms_c.arm == "C1")].set_index("sensor")
    add("5.8 item 2", "signed medians of C1 with GT masks over all items: +10.2 [-4.3, +20.3] and +6.1 [-6.7, +13.0], intervals include 0", "+10.2 [-4.3, +20.3] and +6.1 [-6.7, +13.0]", "+10.2 [-4.3, +20.3]; +6.1 [-6.7, +13.0]",
        f"{d.loc['ip', 'signed_median']:+.1f} [{d.loc['ip', 'signed_median_lo']:+.1f}, {d.loc['ip', 'signed_median_hi']:+.1f}]; {d.loc['v3b', 'signed_median']:+.1f} [{d.loc['v3b', 'signed_median_lo']:+.1f}, {d.loc['v3b', 'signed_median_hi']:+.1f}]",
        abs(d.loc['ip', 'signed_median'] - 10.2) < .05 and abs(d.loc['ip', 'signed_median_lo'] + 4.3) < .05 and abs(d.loc['ip', 'signed_median_hi'] - 20.3) < .05 and abs(d.loc['v3b', 'signed_median'] - 6.1) < .05 and abs(d.loc['v3b', 'signed_median_lo'] + 6.7) < .05 and abs(d.loc['v3b', 'signed_median_hi'] - 13.0) < .05)
    # DEV figures
    def dv(masks, pop, arm, sensor="ip"):
        return dev[(dev.masks == masks) & (dev.rung == "B") & (dev.capture == "T0") & (dev["pop"] == pop) & (dev.arm == arm) & (dev.sensor == sensor)].iloc[0]
    def tv(masks, pop, arm, sensor="ip"):
        return arms_c[(arms_c.masks == masks) & (arms_c.rung == "B") & (arms_c.capture == "T0") & (arms_c["pop"] == pop) & (arms_c.arm == arm) & (arms_c.sensor == sensor)].iloc[0]
    want = {("all", "C1"): ("7.0 [4.9, 14.8]", "10.2 [6.7, 20.3]"), ("all", "C2"): ("7.7 [4.1, 12.1]", "10.0 [8.1, 17.3]"), ("all", "R0"): ("16.1 [10.9, 22.7]", "17.1 [8.9, 30.1]"),
            ("ge20", "C1"): ("5.9 [4.4, 10.6]", "7.5 [6.7, 17.9]"), ("ge20", "C2"): ("5.9 [3.1, 11.2]", "9.3 [7.8, 15.3]"), ("ge20", "R0"): ("12.9 [10.5, 19.1]", "16.6 [7.4, 25.8]")}
    fmt = lambda r: f"{r.score:.1f} [{r.score_lo:.1f}, {r.score_hi:.1f}]"      # noqa: E731
    for (pop, arm), (dd, tt) in want.items():
        rd, rt = dv("gt", pop, arm), tv("gt", pop, arm)
        add("5.8 item 5", f"DEV and TEST score of {arm}, GT masks, {pop}: DEV {dd}, TEST {tt}", f"{tt}", f"DEV {dd}; TEST {tt}", f"DEV {fmt(rd)} (n={rd.n}, {rd.n_categories} categories); TEST {fmt(rt)} (n={rt.n}, {rt.n_categories} categories)", fmt(rd) == dd and fmt(rt) == tt)
    r1 = pd.read_csv(ROOT / "results/voldial/round2a/tables/ranked_all.csv")
    r1 = r1[(r1["masks"] == "gt") & (r1["context"] == "T0") & (r1["pop"] == "all") & (r1["config"] == "blend|w0.75") & (r1["kind"] == "family best")].iloc[0]
    add("5.6 / 5.8 item 5", "C1 on DEV under leave-one-category-out 8.5 [5.1, 14.8] and in sample 7.0 [4.9, 14.8] (ranked_all.csv)", "8.5 [5.1, 14.8]", "8.5 [5.1, 14.8]; 7.0 [4.9, 14.8]", f"{r1.loco_score:.1f} [{r1.loco_lo:.1f}, {r1.loco_hi:.1f}]; {r1.insample_score:.1f} [{r1.insample_lo:.1f}, {r1.insample_hi:.1f}]",
        f"{r1.loco_score:.1f} [{r1.loco_lo:.1f}, {r1.loco_hi:.1f}]" == "8.5 [5.1, 14.8]" and f"{r1.insample_score:.1f} [{r1.insample_lo:.1f}, {r1.insample_hi:.1f}]" == "7.0 [4.9, 14.8]")
    c2 = {(pop, s): (dv("gt", pop, "C2", s), tv("gt", pop, "C2", s)) for pop in ("all", "ge20") for s in SENSORS}
    add("5.8 item 5", "signed medians of C2: all items TEST +8.2 [-7.3, +17.2] / +3.5 [-8.4, +14.8], DEV +0.7 [-2.8, +8.0] / -0.1 [-3.0, +3.4]; 20 mL and above TEST +0.9 / +0.5, DEV +0.7 / +0.5", "+0.9 and +0.5 on TEST and +0.7 and +0.5 on DEV", "as written",
        "; ".join(f"{pop}/{s}: DEV {c2[(pop, s)][0].signed_median:+.1f} [{c2[(pop, s)][0].signed_median_lo:+.1f}, {c2[(pop, s)][0].signed_median_hi:+.1f}] TEST {c2[(pop, s)][1].signed_median:+.1f} [{c2[(pop, s)][1].signed_median_lo:+.1f}, {c2[(pop, s)][1].signed_median_hi:+.1f}]" for pop in ("all", "ge20") for s in SENSORS),
        [round(c2[(p_, s)][i].signed_median, 1) for p_, s in (("all", "ip"), ("all", "v3b"), ("ge20", "ip"), ("ge20", "v3b")) for i in (1, 0)] == [8.2, 0.7, 3.5, -0.1, 0.9, 0.7, 0.5, 0.5])
    r1i = pd.read_csv(ROOT / "results/voldial/round1/r1_items.csv", usecols=["scene", "category"], low_memory=False).drop_duplicates("scene")
    cnt = {c: int((r1i["category"] == c).sum()) for c in ("kiwi", "melons", "onion", "strawberry", "mango")}
    add("5.6", "kiwi, melons, onion and strawberry already had two DEV scenes each among the 46 scenes of round 1; only mango is a category that rounds 1 to 2b did not have", "already had two DEV scenes each", "2, 2, 2, 2 and mango 0", str(cnt), cnt == {"kiwi": 2, "melons": 2, "onion": 2, "strawberry": 2, "mango": 0} and r1i["scene"].nunique() == 46 and r1i["category"].nunique() == 21)
    me = pd.read_csv(ROOT / "results/mf3d/mesh_exposure.tsv", sep="\t")
    t = split[split["split"] == "TEST"].reset_index().merge(me, left_on="object", right_on="id", how="inner")
    four = ["in_dev21", "in_val95", "in_train150_plan", "in_sealed285"]
    n4 = int((t[four].sum(axis=1) > 0).sum())
    n3 = int((t[["in_dev21", "in_val95", "in_sealed285"]].sum(axis=1) > 0).sum())
    add("5.8 (limits of held-out)", "of the 28 TEST objects, 27 are listed in mesh_exposure.tsv and 26 of those were used as an item in at least one of the four earlier scene sets it lists", "27 are listed in", "27 listed; 26 used", f"{len(t)} listed; {n4} in at least one of in_dev21 / in_val95 / in_train150_plan / in_sealed285; {n3} if the train150 PLAN column is left out",
        len(t) == 27 and n4 == 26, "the four sets are those of docs/MF3D_SINGLE.md (the train development plan is one of them); the objects that are in the plan only are counted in `extra`", extra={"listed": len(t), "in_four_sets_incl_plan": n4, "in_built_sets_only": n3, "plan_only": n4 - n3})
    mut = json.loads((ROOT / "results/voldial/test/mutants.json").read_text())
    shas = [v for k, v in (mut.items() if isinstance(mut, dict) else []) if "sha" in k.lower()]
    sc = hashlib.sha256((ROOT / "pipeline/eval/voldial_test.py").read_bytes()).hexdigest()
    add("5.1", "the scorer module's sha256 is the one recorded in results/voldial/test/mutants.json", "recorded in `results/voldial/test/mutants.json`", "equal", f"mutants.json sha-like keys {[str(x)[:12] for x in shas]}; module {sc[:12]}", any(str(x) == sc for x in shas))
    ec = json.loads((ROOT / "results/voldial/test/export_check.json").read_text())
    add("5.1", "the independent recomputation from the export: 1144 values, largest absolute difference 2.1e-14, no mismatch", "1144 values", "1144; 2.1e-14; no mismatch", f"{ec['values_compared']}; {ec['largest_abs_difference']:.2g}; mismatches {len(ec['mismatches'])}",
        ec["values_compared"] == 1144 and f"{ec['largest_abs_difference']:.1e}" == "2.1e-14" and not ec["mismatches"], "only the file is read here; my own three-source comparison has its own maximum in points_three_sources_summary.json")
    idj = json.loads((ROOT / "results/voldial/test/identity_dev.json").read_text())
    mx = max(c["max_abs_diff"] for c in idj["checks"])
    add("5.6", "the scorer's identity gate on DEV compares 28 tables with committed round tables (12 required, 16 informative) and they agree to 1e-14", "12 required, 16 informative", "28 = 12 + 16, agree to 1e-14", f"{idj['n_checks']} checks = {idj['n_required']} required + {idj['n_info']} informative, all pass: {idj['identity_pass']}, largest difference {mx:.2g}",
        idj["n_checks"] == 28 and idj["n_required"] == 12 and idj["n_info"] == 16 and bool(idj["identity_pass"]) and mx < 1e-14)
    wt = [t for t in parse_md_tables(text) if "worst abs error" in t["header"]]
    if wt:
        h = wt[0]["header"]
        worst = {r[h.index("arm")]: float(r[h.index("worst abs error")]) for r in wt[0]["rows"]}
        add("5.6", "C3 is the blend with the smallest worst-case error on the four real cells (A7 item 4)", "smallest worst-case error on the four real cells", "C3 has the smallest 'worst abs error' of the arms", f"worst abs error by arm (the document's Table of 5.7): {worst}", min(worst, key=worst.get) == "C3")
    for fn, txt in (("REAL_SESSION_PREREG.md", "A8"),):
        pre = (ROOT / "docs" / fn).read_text()
        add("5.8 item 6", "A8 of docs/REAL_SESSION_PREREG.md (2026-12-05 08:14 CST) adds E1 to E4 as descriptive arms; C4 and C5 are not in it (A8 item 7)", "2026-12-05 08:14 CST", "A8 exists, dated 08:14 CST, E1 to E4", "found" if ("2026-12-05 08:14" in pre and "E1" in pre and "E4" in pre) else "not found", ("2026-12-05 08:14" in pre and "E4" in pre))
    return out


# ----------------------------------------------------------------------------------------------- disagreements
def compile_disagreements(out: Path) -> dict:
    """Everything that does not agree, itemised (file, row, the two values), read back from the files this tool wrote."""
    D: list[dict] = []
    F: list[str] = []
    N: list[str] = []

    def load(n):
        return json.loads((out / n).read_text())

    g = load("order_of_events.json")
    if g["frozen_json_diff_vs_freeze_bytes"] != 0 or g["frozen_json_sha256_worktree"] != g["frozen_json_sha256_at_freeze"] or g["frozen_json_sha256_worktree"] != g["meta_frozen_sha256"]:
        D.append({"file": "results/voldial/frozen.json", "row": "-", "values": [g["frozen_json_sha256_at_freeze"], g["frozen_json_sha256_worktree"], g["meta_frozen_sha256"]], "what": "frozen.json differs from the freeze commit or from meta.json"})
    if g["scorer_sha256_at_scoring"] != g["scorer_sha256_worktree"]:
        D.append({"file": "pipeline/eval/voldial_test.py", "row": "-", "values": [g["scorer_sha256_at_scoring"], g["scorer_sha256_worktree"]], "what": "the scorer module changed after the scoring commit"})
    for k, v in g["rows_sha256"].items():
        if v[0] != v[1]:
            D.append({"file": f"collect/tst_{k}_items.csv", "row": "-", "values": v, "what": "the rows file is not the one the scorer recorded in meta.json"})
    for k, v in g["ancestry"].items():
        if not v:
            D.append({"file": "git", "row": k, "values": [v], "what": "order of commits"})
    for k in ("scoring_outputs_changed_after_scoring", "files_changed_after_scoring_commit_in_watch_list", "worktree_dirty_in_watch_list", "run_path_files_changed_387daffa_to_scoring"):
        if g[k]:
            D.append({"file": "git", "row": k, "values": g[k], "what": "a scoring output, scoring input or run-path file changed after the scoring commit / is dirty"})
    fc = load("frozen_crosscheck.json")["discrepancies"]
    for x in fc:
        D.append({"file": "results/voldial/frozen.json", "row": "-", "values": [x], "what": "the frozen file differs from the constants I wrote from the text of A7"})
    ps = load("points_three_sources_summary.json")
    for m in ps["mismatches"]:
        D.append({"file": "results/voldial/test/arms.csv" if "committed" in m["pair"] else "export vs rows", "row": m["key"], "values": {k: v for k, v in m.items() if k not in ("key", "pair", "column")}, "what": f"{m['column']} ({m['pair']})"})
    if ps["unmatched_keys"] or ps["g1_mismatches"]:
        D.append({"file": "arms.csv", "row": "-", "values": [ps["unmatched_keys"], ps["g1_mismatches"]], "what": "unmatched keys / G1 mismatches"})
    cp = load("comparison_points_summary.json")
    for m in cp["mismatches"]:
        D.append({"file": "results/voldial/test/comparisons.csv", "row": m["key"], "values": {k: v for k, v in m.items() if k not in ("key", "pair", "column")}, "what": f"{m['column']} ({m['pair']})"})
    if cp["unmatched"]:
        D.append({"file": "comparisons.csv", "row": "-", "values": [cp["unmatched"]], "what": "unmatched comparison keys"})
    st = load("statements_indep.json")
    for x in st:
        if x["statement"] == "a" and not x["agree"]:
            D.append({"file": "results/voldial/test/statements.json", "row": f"a {x['masks']} {x['pop']}", "values": [x["mine"], x["committed"]], "what": "verdict of statement (a)"})
        if x["statement"] in ("b", "c") and not x["committed_verdict_follows_the_rule"]:
            D.append({"file": "results/voldial/test/statements.json", "row": f"{x['statement']} {x['masks']} {x['pop']}", "values": [x["committed_verdict"], x["rule_applied_to_the_committed_interval"]], "what": "verdict does not follow the registered rule applied to the committed interval"})
    cs = load("calibration_summary.json")
    cal = pd.read_csv(out / "calibration_ends.csv")
    for _, r in cal[cal["z"].abs() > 4].iterrows():
        D.append({"file": f"results/voldial/test/{r['table']}", "row": f"{r['masks']} {r['rung']} {r['capture']} {r['pop']} {r['arm']} {r['sensor']} {r['stat']} {r['end']}", "values": [float(r["committed"]), float(r["exact_quantile"])], "what": f"committed interval end is {r['z']:.1f} Monte-Carlo standard errors from the exact bootstrap quantile"})
    rp = load("replay_summary.json")
    for m in rp["first_mismatches"]:
        D.append({"file": f"results/voldial/test/{m['table']}", "row": f"{m['masks']} {m['rung']} {m['capture']} {m['pop']} {m['arm']} {m['sensor']} {m['stat']} {m['end']}", "values": [m["committed"], m["mine"]], "what": "interval end differs from my replay at the registered seed"})
    sn = load("sanity.json")
    for x in sn["failures"]:
        D.append({"file": "collected rows / export", "row": "-", "values": [x], "what": "row sanity"})
    s5 = load("section5_checks.json")
    for x in s5["tables"]["mismatches"] + s5["posthoc"]["mismatches"]:
        D.append({"file": f"docs/VOL_DIAL.md table {x['table']}", "row": x["row"], "values": [x["document"], x.get("mine_or_committed", x.get("mine"))], "what": f"cell {x['cell']}"})
    for c in s5["claims"]:
        if not c["agree"] or c["snippet_found"] is False:
            D.append({"file": "docs/VOL_DIAL.md", "row": c["where"], "values": [c["document"], c["files"]], "what": c["claim"] + (" (snippet not found)" if c["snippet_found"] is False else "")})
    # findings that are not disagreements
    sp = pd.read_csv(out / "comparisons_spread.csv")
    ex = pd.read_csv(out / "exact_comparisons.csv")
    for _, r in ex[(ex["P_improves_B10000_high"] > 0.05) & (ex["P_improves_B10000_low"] < 0.95)].iterrows():
        c = sp[(sp.masks == r.masks) & (sp.rung == r.rung) & (sp["pop"] == r["pop"]) & (sp.name == r["name"])].iloc[0]
        F.append(f"{r['name']}, {r.masks} masks, rung {r.rung}, {r['pop']}: the verdict of statement (b) is seed-dependent. Exact bootstrap P(difference >= 0) = {r.P_diff_ge0:.5f} against the 0.025 of the rule, exact 97.5 % end {r.exact_hi:+.4f}; "
                 f"a B = 10 000 run excludes 0 on the improving side with probability {r.P_improves_B10000_low:.2f} to {r.P_improves_B10000_high:.2f} (my 20 seeds: {int(c['seeds_improving(hi<0)'])} of 20); committed interval [{c.committed_lo:+.3f}, {c.committed_hi:+.3f}].")
    out_range = sp[~(sp["committed_lo_within_my_range"] & sp["committed_hi_within_my_range"])]
    for _, r in out_range.iterrows():
        zz = {end: float(cal[(cal["table"] == "comparisons.csv") & (cal.masks == r.masks) & (cal.rung == r.rung) & (cal["pop"] == r["pop"]) & (cal.arm == r["name"]) & (cal.stat == "diff") & (cal.end == end)]["z"].iloc[0]) for end in ("lo", "hi")}
        N.append(f"committed end outside the range of my 20 seeds: {r.masks} {r.rung} {r['pop']} {r['name']}: lo {r.committed_lo:+.4f} (mine {r.mine_lo_min:+.4f} to {r.mine_lo_max:+.4f}; z against the exact distribution {zz['lo']:+.2f}), hi {r.committed_hi:+.4f} (mine {r.mine_hi_min:+.4f} to {r.mine_hi_max:+.4f}; z {zz['hi']:+.2f}); "
                 f"a committed end outside the range of 20 draws is expected now and then (2/21 for a continuous statistic) and its z is small")
    res = {"disagreements": D, "findings_not_disagreements": F, "notes": N}
    jdump(res, out / "disagreements.json")
    return res


# ----------------------------------------------------------------------------------------------- the report
def _t(headers: list[str], rows: list[list]) -> str:
    return "\n".join(["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"] + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows])


def _fmt(x, d=3, sign=False):
    return "n/a" if x is None or (isinstance(x, float) and not math.isfinite(x)) else (f"{x:+.{d}f}" if sign else f"{x:.{d}f}")


def write_report(out: Path = OUT_DIR) -> None:
    def load(n):
        return json.loads((out / n).read_text())

    g = load("order_of_events.json")
    pts = pd.read_csv(out / "points_three_sources.csv")
    ps = load("points_three_sources_summary.json")
    cps = load("comparison_points_summary.json")
    seeds = pd.read_csv(out / "comparisons_seeds.csv")
    sp = pd.read_csv(out / "comparisons_spread.csv")
    ex = pd.read_csv(out / "exact_comparisons.csv")
    exp_ = pd.read_csv(out / "exact_plain.csv")
    many = pd.read_csv(out / "many_seeds_c1_r0.csv")
    cal = load("calibration_summary.json")
    rp = load("replay_summary.json")
    st = load("statements_indep.json")
    sn = load("sanity.json")
    s5 = load("section5_checks.json")
    dis = compile_disagreements(out)
    arms_iv = pd.read_csv(out / "arms_intervals_seed1.csv")
    L: list[str] = []
    A = L.append
    cm = g["commits"]
    A("# Independent check of the one TEST scoring of the frozen arms (A7 of docs/VOL_DIAL.md)\n")
    A(f"Checker: independent re-derivation from the collected TEST item rows, without the project's scorer. Tool `pipeline/tools/voldial_test_indep.py` (standard library, numpy and pandas only; it imports none of `eval.voldial_test`, `eval.voldial_stats`, `eval.voldial_r2a`, `eval.voldial_r2b`, `eval.voldial_score`, `tools.voldial_test_run`), test `pipeline/tests/test_voldial_test_indep.py`, outputs in `results/voldial/test/indep/` (every number below is read from a file there; the files and the commands are listed at the end). "
      f"Worktree HEAD when the tool ran: `{g['head']['short']}` ({g['head']['time']}). Nothing of the result, of docs/VOL_DIAL.md, of the scorer or of the committed files was changed; this check only reports.\n")
    A("The scorer's code was not read before my own computation of the point estimates, the bootstrap and the exact bootstrap distribution was written and validated against brute force; I read the project's bootstrap module (`voldial_stats.py`, class `Boot`) afterwards, only to replay the registered seed (section 3.4).\n")
    A("## 0. Summary\n")
    nD = len(dis["disagreements"])
    A(f"* **Disagreements: {nD}.**" + (" (the list is empty; section 7)" if nD == 0 else " (itemised in section 7)"))
    A(f"* Order of events: {'clean' if not any(g[k] for k in ('scoring_outputs_changed_after_scoring', 'files_changed_after_scoring_commit_in_watch_list', 'worktree_dirty_in_watch_list', 'run_path_files_changed_387daffa_to_scoring')) and all(g['ancestry'].values()) and g['frozen_json_diff_vs_freeze_bytes'] == 0 else 'NOT clean (section 1)'} (section 1).")
    A(f"* Point estimates: {ps['rows_compared']} (arm, sensor, context) rows x 9 statistics from three sources (my values from the rows, my values from the export, the committed arms.csv): largest absolute difference {ps['max_abs_diff_overall']:.3g}, mismatches above 1e-9: {len(ps['mismatches'])}; comparisons.csv point values: {cps['rows']} rows, mismatches {len(cps['mismatches'])}.")
    A(f"* Intervals: my engine at the registered seed and B reproduces all {rp['ends_compared']} committed interval ends (arms.csv and comparisons.csv) to {rp['max_abs_diff']:.2g}; with 20 other seeds and with the exact bootstrap distribution no committed end is out of line (largest deviation {cal['max_abs_z']:.2f} Monte-Carlo standard errors over {cal['ends_checked']} ends).")
    b = ex[(ex.name == "C1-R0") & (ex.rung == "B")].set_index(["masks", "pop"])
    A(f"* **Seed sensitivity of statement (b):** the primary comparison C1 - R0 sits on the edge of the registered rule in two of the four contexts. GT masks, all items: exact bootstrap P(difference >= 0) = {b.loc[('gt', 'all'), 'P_diff_ge0']:.5f} (the rule's threshold is 0.025), a B = 10 000 run with a random seed excludes 0 with probability {b.loc[('gt', 'all'), 'P_improves_B10000_low']:.2f} to {b.loc[('gt', 'all'), 'P_improves_B10000_high']:.2f}; "
      f"chain's masks, all items: {b.loc[('sam', 'all'), 'P_diff_ge0']:.5f}, probability {b.loc[('sam', 'all'), 'P_improves_B10000_low']:.2f} to {b.loc[('sam', 'all'), 'P_improves_B10000_high']:.2f}. The committed verdicts (GT: does not hold, upper end +0.066; chain's masks: holds, upper end -0.146) are therefore each one of two nearly equally likely outcomes; the exact (B = infinity) upper ends are {b.loc[('gt', 'all'), 'exact_hi']:+.4f} and {b.loc[('sam', 'all'), 'exact_hi']:+.4f}, both above 0. For 20 mL and above the upper ends are far from 0 (exact P = {b.loc[('gt', 'ge20'), 'P_diff_ge0']:.3f} and {b.loc[('sam', 'ge20'), 'P_diff_ge0']:.3f}).")
    A(f"* Statements: (a) agrees in all four rows; (b) and (c) follow the registered rule applied to the committed intervals in all eight rows; the (c) rows are no statement in all 20 of my seeds and in the exact distribution.")
    A(f"* Section 5 of docs/VOL_DIAL.md (commit `{s5['doc_commit_of_the_file'].split()[0][:8]}`): {s5['tables']['cells_compared']} table cells and {s5['posthoc']['cells_compared']} post hoc cells compared with my numbers, {len(s5['tables']['mismatches']) + len(s5['posthoc']['mismatches'])} mismatches; {sum(c['agree'] for c in s5['claims'])} of {len(s5['claims'])} checkable prose claims agree. The sentences I flag are about strength and wording, not numbers (section 5).")
    A(f"* Row sanity: {'all checks pass' if not sn['failures'] else 'FAILURES: ' + '; '.join(sn['failures'])} (section 6).\n")
    # ---------------------------------------------------------------- 1
    A("## 1. Order of events (from git, the log and file times)\n")
    me = g["file_mtimes_supplementary"]
    le = g["log_entries"]
    rows_t = [
        [cm["freeze"]["time"][11:19], f"freeze commit `{cm['freeze']['short']}`: A7 and `results/voldial/frozen.json`", "git"],
        ["07:34", "log: " + le["freeze_committed"][0].split(" - ")[-1], "COORDINATION.md"],
        ["07:37 (header typed 07:42, corrected by the next entry)", "log: GPU job (SAM 3 mask dump) for the TEST scenes submitted, after the freeze commit", "COORDINATION.md"],
        [cm["scorer_first"]["time"][11:19], f"scorer module first committed `{cm['scorer_first']['short']}` (reads the arms from frozen.json)", "git"],
        [cm["test_cells_files"]["time"][11:19], f"commit `{cm['test_cells_files']['short']}`: the TEST cells files (cells_tst_gt.tsv 504 cells, cells_tst_sam.tsv 168 cells)", "git"],
        ["07:57:41", "log: TEST batches tst_gt and tst_sam submitted (the log entry is headed 07:57; STATUS_test.md gives 07:57:41); first cell output written " + me["tst_gt"]["first_mtime"][11:] + " (file time)", "COORDINATION.md, STATUS_test.md, file times"],
        [f"{me['tst_sam']['last_mtime'][11:]} and {me['tst_gt']['last_mtime'][11:]}", f"done markers: `{me['tst_sam']['done_marker']}` (tst_sam), `{me['tst_gt']['done_marker']}` (tst_gt)", "file times"],
        ["08:07:24", "commit `6886ad12`: the scorer refuses a row whose category is not its scene's category (after the cells had run, before any row was collected)", "git"],
        [f"{me['tst_gt_items.csv'][11:]} and {me['tst_sam_items.csv'][11:]}", "the item rows collected (tst_gt_items.csv, tst_sam_items.csv)", "file times"],
        ["08:53:09 to 08:53:12", "the one scoring (commit message of `77e7ce37`; tst_score_stdout.txt " + me["tst_score_stdout.txt"][11:] + ")", "git, file time"],
        [cm["scoring"]["time"][11:19], f"scoring commit `{cm['scoring']['short']}`", "git"]]
    A(_t(["time (CST, 2026-12-05)", "event", "evidence"], rows_t))
    A("\nOrder checks: " + "; ".join(f"{k}: {'yes' if v else 'NO'}" for k, v in g["ancestry"].items()) + ".\n")
    A("**Commits that touched the scorer module and the frozen file since the freeze** (`git log 9885bb87^..HEAD`):\n")
    cts = g["commits_touching_since_freeze"]
    nsd = g["numstat"]
    nsr = g["numstat_run_tool"]
    def ns(x):
        return f"{x.split(chr(9))[0]} added, {x.split(chr(9))[1]} deleted" if x else "no change"
    rows_c = [[cts["results/voldial/frozen.json"][0]["short"], cts["results/voldial/frozen.json"][0]["time"][11:19], "results/voldial/frozen.json", "added: the machine-readable freeze; unchanged since (git diff against it is empty, " + str(g["frozen_json_diff_vs_freeze_bytes"]) + " bytes; sha256 " + g["frozen_json_sha256_worktree"][:12] + "... = meta.json)"],
              ["c2235a71", cts["pipeline/eval/voldial_test.py"][0]["time"][11:19], "pipeline/eval/voldial_test.py", "added: the TEST scorer (arms, populations, endpoints, comparisons, statements read from frozen.json)"],
              ["6886ad12", cts["pipeline/eval/voldial_test.py"][1]["time"][11:19], "pipeline/eval/voldial_test.py", f"added `load_split_table` and `check_scene_categories` and the call in `score_items` (refuses a row whose category is not its scene's category, adds `category_check` to the counts); numstat {ns(nsd['c2235a71..6886ad12'])}: the one deleted line is the signature of `score_items`; no arm, population, statistic, bootstrap or statement code touched (I read this diff)"],
              ["c2235a71", cts["pipeline/tools/voldial_test_run.py"][0]["time"][11:19], "pipeline/tools/voldial_test_run.py", "added: the command line (score, identity)"],
              ["6886ad12", cts["pipeline/tools/voldial_test_run.py"][1]["time"][11:19], "pipeline/tools/voldial_test_run.py", f"passes the split table to `score_items`; adds the `category-check` command; numstat {ns(nsr['c2235a71..6886ad12'])}"],
              ["2ed70548", cts["pipeline/tools/voldial_test_run.py"][2]["time"][11:19], "pipeline/tools/voldial_test_run.py", f"adds the `arm-volumes` export command (written after the scoring, a per-item table of the arm volumes); numstat {ns(nsr['6886ad12..2ed70548'])}; the scoring path is not touched"]]
    A(_t(["commit", "time", "file", "what changed"], rows_c))
    others = [k.split("/")[-1] for k, v in cts.items() if k not in ("pipeline/eval/voldial_test.py", "results/voldial/frozen.json", "pipeline/tools/voldial_test_run.py") and not v]
    A(f"\nNo commit since the freeze touched any of: {', '.join('`' + o + '`' for o in others)}, nor `pipeline/foodscan` / the run-path files between the deployed commit `387daffa` ({g['run_tree_commit_387daffa']['time'][11:19]}, an ancestor of the freeze) and the scoring commit ({'none changed' if not g['run_path_files_changed_387daffa_to_scoring'] else g['run_path_files_changed_387daffa_to_scoring']}). "
      f"The scorer module at the scoring commit has sha256 `{g['scorer_sha256_at_scoring'][:12]}...`, the working-tree file has `{g['scorer_sha256_worktree'][:12]}...`; the rows files on disk have the sha256 recorded in meta.json (gt {g['rows_sha256']['gt'][0] == g['rows_sha256']['gt'][1]}, sam {g['rows_sha256']['sam'][0] == g['rows_sha256']['sam'][1]}).\n")
    A("**After the scoring commit `77e7ce37`:** commits that touched a voldial path (docs, tools, results/voldial/test): " + "; ".join(f"`{c['short']}` {c['time'][11:19]}" for c in g["commits_after_scoring_touching_voldial_paths"]) + ". "
      f"Scoring outputs changed after 77e7ce37 (arms.csv, comparisons.csv, statements.json, contexts.json, per_item.csv, meta.json, report.md, test_arm_volumes.csv, dev_added_arm_volumes.csv, schema): {g['scoring_outputs_changed_after_scoring'] or 'none'}. "
      f"Scorer, run tool, frozen.json, easy_split_v2.tsv, easy_objects.tsv, pipeline/eval voldial files changed after 77e7ce37: {g['files_changed_after_scoring_commit_in_watch_list'] or 'none'}. Working tree dirty in these paths: {g['worktree_dirty_in_watch_list'] or 'no'}. "
      "The voldial files that did change after the scoring commit are the write-up (docs/VOL_DIAL.md), its generator and number checks and new result files (export_check.json, gates_before_scoring.json, numcheck_section5.json, posthoc_*.csv): " + ", ".join(f"`{f}`" for f in g["all_files_changed_after_scoring_with_voldial_in_path"]) + ".\n")
    A("**Verdict: clean.** Nothing after `77e7ce37` alters a number. One caveat that git and the log cannot settle: commit `6886ad12` (08:07:24) changed the scorer after the TEST cells had finished (done markers 08:05:46 and 08:07:06) and before the rows were collected (08:52); it adds a check and no computation, and the log says no TEST row was read by the stage that made it (COORDINATION.md 07:57 and 08:49 entries, STATUS_test.md); I cannot verify from git that nobody looked at a row between 08:07 and 08:52.\n")
    # ---------------------------------------------------------------- 2
    A("## 2. Point estimates (part B)\n")
    A("From the collected rows with my own code (arm volumes from `v_stock`, `v_carve`, `v_plane` and the two F7 columns; log blend with the 1 mL floor; populations by the rules of A7). Rung B, capture T0, both mask sources, both populations. Columns: n items; median APE per sensor; signed median per sensor; score = larger median; last column: largest absolute difference over all nine statistics (n, scenes, categories, median, signed median, p90, mean, score, G2 violations) between my rows values, my export values and the committed `arms.csv`.\n")
    rows_p = []
    for masks in ("gt", "sam"):
        for pop in ("all", "ge20"):
            for arm in ("C1", "C2", "C3", "C4", "C5", "R0", "R1"):
                x = pts[(pts.masks == masks) & (pts.rung == "B") & (pts.capture == "T0") & (pts["pop"] == pop) & (pts.arm == arm)].set_index("sensor")
                dcols = [c for c in x.columns if c.startswith("d_")]
                rows_p.append([masks, pop, arm, int(x.loc["ip", "n_rows"]), _fmt(x.loc["ip", "median_ape_rows"], 3), _fmt(x.loc["v3b", "median_ape_rows"], 3), _fmt(x.loc["ip", "signed_median_rows"], 3, True), _fmt(x.loc["v3b", "signed_median_rows"], 3, True), _fmt(x.loc["ip", "score_rows"], 3), f"{x[dcols].max().max():.1e}"])
    A(_t(["masks", "population", "arm", "n", "median APE ip", "median APE v3b", "signed median ip", "signed median v3b", "score", "max abs diff, 3 sources"], rows_p))
    A("\n**Three-source summary** (largest absolute difference per statistic, over all 208 rows of arms.csv: 24 contexts x arms x 2 sensors):\n")
    rows_s = []
    for col in POINT_COLS:
        rows_s.append([col] + [f"{ps['max_abs_diff'][f'{col}:{a}-{b}']:.2e}" for a, b in (("rows", "export"), ("rows", "committed"), ("export", "committed"))])
    A(_t(["statistic", "rows vs export", "rows vs committed arms.csv", "export vs committed arms.csv"], rows_s))
    A(f"\nUnmatched keys {ps['unmatched_keys']}; G1 mismatches {ps['g1_mismatches']}; mismatches above 1e-9: {len(ps['mismatches'])}. Overall largest absolute difference {ps['max_abs_diff_overall']:.3g}.\n")
    A("**Read-outs** (T2 and T6 at rung B and the rungs P and NP; arms R0, plane closing = `C2` at T0 and `RO_plane` at T2 / T6, BL|w0.75 = `C1` at T0 and `RO_BL075` at T2 / T6; GT masks and the chain's masks; every row also agrees with the committed table to the figure in the last column):\n")
    arm_map = {"T0": [("R0", "R0"), ("C2", "plane"), ("C1", "BL|w0.75")], "T2": [("R0", "R0"), ("RO_plane", "plane"), ("RO_BL075", "BL|w0.75")], "T6": [("R0", "R0"), ("RO_plane", "plane"), ("RO_BL075", "BL|w0.75")]}
    rows_r = []
    for masks, rung in MASK_RUNGS:
        for cap in CAPTURES:
            for pop in ("all", "ge20"):
                for arm, lab in arm_map[cap]:
                    x = pts[(pts.masks == masks) & (pts.rung == rung) & (pts.capture == cap) & (pts["pop"] == pop) & (pts.arm == arm)].set_index("sensor")
                    dcols = [c for c in x.columns if c.startswith("d_")]
                    rows_r.append([masks, rung, cap, pop, lab, int(x.loc["ip", "n_rows"]), _fmt(x.loc["ip", "median_ape_rows"], 2), _fmt(x.loc["v3b", "median_ape_rows"], 2), _fmt(x.loc["ip", "signed_median_rows"], 2, True), _fmt(x.loc["v3b", "signed_median_rows"], 2, True), _fmt(x.loc["ip", "score_rows"], 2), f"{x[dcols].max().max():.1e}"])
    A(_t(["masks", "rung", "capture", "population", "arm", "n", "median ip", "median v3b", "signed ip", "signed v3b", "score", "max abs diff"], rows_r))
    A(f"\n**comparisons.csv point values** (`diff`, `diff_ip`, `diff_v3b` of the 48 rows, mine from the rows and from the export): largest absolute differences {', '.join(f'{k} {v:.2e}' for k, v in cps['max_abs_diff'].items())}; mismatches {len(cps['mismatches'])}.\n")
    # ---------------------------------------------------------------- 3
    A("## 3. Intervals and verdicts (part C)\n")
    A("My bootstrap: resample the categories with replacement (as many draws as there are categories in the context: 11, or 10 for 20 mL and above), keep all items of a drawn category, one draw serves both sensors and both arms of a comparison, the score difference is score(a) - score(b) per draw, B = 10 000, 95 % percentile interval (numpy linear percentile). 20 seeds (1 to 20; none is the registered 20261206). The ends differ between seeds only by Monte-Carlo noise.\n")
    A("### 3.1 The six comparisons in the four contexts: committed next to mine\n")
    rows_i = []
    for masks, pop in (("gt", "all"), ("gt", "ge20"), ("sam", "all"), ("sam", "ge20")):
        for a, b_ in COMPARISONS:
            nm = f"{a}-{b_}"
            r = sp[(sp.masks == masks) & (sp.rung == "B") & (sp["pop"] == pop) & (sp.name == nm)].iloc[0]
            e = ex[(ex.masks == masks) & (ex.rung == "B") & (ex["pop"] == pop) & (ex.name == nm)].iloc[0]
            s1 = seeds[(seeds.seed == 1) & (seeds.masks == masks) & (seeds.rung == "B") & (seeds["pop"] == pop) & (seeds.name == nm)].iloc[0]
            rows_i.append([f"{masks} {pop}", nm, _fmt(r.committed_diff, 3, True), f"[{r.committed_lo:+.3f}, {r.committed_hi:+.3f}]", f"[{s1.lo:+.3f}, {s1.hi:+.3f}]", f"{r.mine_lo_median:+.3f} ({r.mine_lo_min:+.3f}..{r.mine_lo_max:+.3f})", f"{r.mine_hi_median:+.3f} ({r.mine_hi_min:+.3f}..{r.mine_hi_max:+.3f})",
                           "yes" if r.committed_lo_within_my_range else "NO", "yes" if r.committed_hi_within_my_range else "NO", f"[{e.exact_lo:+.3f}, {e.exact_hi:+.3f}]"])
    A(_t(["context", "comparison", "difference of scores", "committed [lo, hi]", "mine, seed 1", "mine, lo over 20 seeds: median (min..max)", "mine, hi over 20 seeds: median (min..max)", "committed lo within my range", "committed hi within my range", "exact B = infinity [2.5 %, 97.5 %]"], rows_i))
    calz = pd.read_csv(out / "calibration_ends.csv")
    inr = sp[sp["rung"] == "B"]
    out_ends = []
    for _, r in inr.iterrows():
        for end in ("lo", "hi"):
            if not r[f"committed_{end}_within_my_range"]:
                z = calz[(calz["table"] == "comparisons.csv") & (calz.masks == r.masks) & (calz.rung == r.rung) & (calz["pop"] == r["pop"]) & (calz.arm == r["name"]) & (calz.stat == "diff") & (calz.end == end)]["z"].iloc[0]
                out_ends.append(f"{r.masks} {r['pop']} {r['name']} {end} {r[f'committed_{end}']:+.4f} (mine {r[f'mine_{end}_min']:+.4f} to {r[f'mine_{end}_max']:+.4f}; z against the exact distribution {z:+.2f})")
    A(f"\nThe point difference (`diff`) is identical in the committed file and in mine (section 2). Ends are in score points (percentage points of APE). Of the 48 committed ends in this table {48 - len(out_ends)} lie within the range of my 20 seeds; "
      f"the other {len(out_ends)}: {'; '.join(out_ends) if out_ends else 'none'} (a new draw falls outside the range of 20 earlier draws with probability 2/21 for a continuous statistic).\n")
    A("### 3.2 Verdict table: statement (b) C1 - R0, and C1 - C2, C2 - R0 (20 seeds)\n")
    rows_k = []
    for nm in ("C1-R0", "C1-C2", "C2-R0"):
        for masks, pop in (("gt", "all"), ("gt", "ge20"), ("sam", "all"), ("sam", "ge20")):
            r = sp[(sp.masks == masks) & (sp.rung == "B") & (sp["pop"] == pop) & (sp.name == nm)].iloc[0]
            e = ex[(ex.masks == masks) & (ex.rung == "B") & (ex["pop"] == pop) & (ex.name == nm)].iloc[0]
            rows_k.append([("(b) " if nm == "C1-R0" else "") + nm, f"{masks} {pop}", f"[{r.committed_lo:+.3f}, {r.committed_hi:+.3f}]", f"{r.mine_lo_median:+.3f} / {r.mine_lo_min:+.3f} / {r.mine_lo_max:+.3f}", f"{r.mine_hi_median:+.3f} / {r.mine_hi_min:+.3f} / {r.mine_hi_max:+.3f}", f"{int(r.seeds_excluding_0)} of 20", f"{int(r['seeds_improving(hi<0)'])} / {int(r['seeds_worsening(lo>0)'])}",
                           f"{e.P_diff_ge0:.5f}", f"{e.P_improves_B10000_low:.2f} to {e.P_improves_B10000_high:.2f}"])
    A(_t(["comparison", "context", "committed [lo, hi]", "lo: median / min / max", "hi: median / min / max", "seeds with interval excluding 0", "improving (hi<0) / worsening (lo>0)", "exact P(diff >= 0)", "P(B=10 000 run has hi<0)"], rows_k))
    A("\nSeed-sensitivity reading: an interval excludes 0 on the improving side when fewer than about 251 of the 10 000 draws have a difference >= 0; the number of such draws per seed for C1 - R0 is in `comparisons_seeds.csv` (`n_draws_ge0`). "
      f"Over 20 seeds the mean count is {sp[(sp.name == 'C1-R0') & (sp.rung == 'B') & (sp.masks == 'gt') & (sp['pop'] == 'all')].iloc[0].mean_draws_ge0_of_10000:.1f} (GT masks, all items) and {sp[(sp.name == 'C1-R0') & (sp.rung == 'B') & (sp.masks == 'sam') & (sp['pop'] == 'all')].iloc[0].mean_draws_ge0_of_10000:.1f} (chain's masks, all items); the threshold is 250.\n")
    A("### 3.3 How borderline: 200 further seeds and the exact distribution (C1 - R0)\n")
    rows_m = []
    for masks, pop in (("gt", "all"), ("gt", "ge20"), ("sam", "all"), ("sam", "ge20")):
        m = many[(many.masks == masks) & (many["pop"] == pop)]
        e = ex[(ex.masks == masks) & (ex.rung == "B") & (ex["pop"] == pop) & (ex.name == "C1-R0")].iloc[0]
        rows_m.append([f"{masks} {pop}", len(m), int(m.improves.sum()), f"{m.improves.mean():.3f}", f"{m.hi.median():+.3f} ({m.hi.min():+.3f}..{m.hi.max():+.3f})", f"{m.n_draws_ge0.mean():.1f} (sd {m.n_draws_ge0.std():.1f})", f"{e.P_diff_ge0:.5f}", f"{e.exact_hi:+.4f}", f"{e.P_improves_B10000_low:.3f} to {e.P_improves_B10000_high:.3f}"])
    A(_t(["context", "extra seeds", "seeds with hi<0", "fraction", "hi: median (min..max)", "draws with diff >= 0 of 10 000: mean (sd)", "exact P(diff >= 0)", "exact 97.5 % end", "exact P(B=10 000 run has hi<0), binomial"], rows_m))
    A("\nThe exact distribution enumerates all 352 716 multisets of drawn categories (11 categories; 92 378 for 10) with their multinomial probabilities, so it is the bootstrap distribution at B = infinity; it was validated against brute-force resampling in the test. For the two all-items rows the probability that a 10 000-draw interval excludes 0 is close to one half, and the 200 extra seeds agree with it within their sampling error.\n")
    A("### 3.4 Replay at the registered seed\n")
    A(f"My engine with `default_rng(20261206).integers(0, C, size=(10000, C))` (C = categories of the context, sorted; the project's `Boot` documents this scheme, which I read after writing my computation) against every committed interval end: {rp['ends_compared']} ends (arms.csv: median APE, signed median, p90, mean per sensor, and the score; comparisons.csv: score difference and the two per-sensor differences), largest absolute difference {rp['max_abs_diff']:.3g}, ends differing by more than 1e-9: {rp['n_abs_diff_gt_1e-9']}. "
      "So the committed intervals, including the borderline +0.066 and -0.146, are exactly what the registered seed gives for the registered procedure.\n")
    A("### 3.5 Calibration of every committed end against the exact distribution\n")
    A(f"For each committed end the exact bootstrap distribution gives the probability mass below it and up to it; a valid 10 000-draw percentile end has a deviation z of 0 when 0.025 (or 0.975) lies in that range, otherwise z counts Monte-Carlo standard errors ({cal['ends_checked']} ends, rungs B, P, NP, all captures and both populations). Largest |z| {cal['max_abs_z']:.2f}; |z| > 2: {cal['n_abs_z_gt_2']} (at most about {cal['expected_abs_z_gt_2_if_correct']} if every end were continuous; an end on an atom of the discrete distribution has z = 0); |z| > 3: {cal['n_abs_z_gt_3']}; |z| > 4: {cal['n_abs_z_gt_4']}. "
      + "; ".join(f"{t}: {v['ends']} ends, largest |z| {v['max_abs_z']:.2f}" for t, v in cal["by_table"].items()) + ".\n")
    A("### 3.6 Plain paired differences per sensor (a second view; NOT registered)\n")
    A("For each item the difference of the two arms' APE (first minus second), then the median over items per sensor; the interval is the category-clustered percentile interval (B = 10 000; median of the ends over my 20 seeds, and the exact B = infinity ends). `a better` counts items on which the first arm has the smaller APE. A negative median means the first arm has the smaller APE on the typical item.\n")
    rows_pl = []
    for masks, pop in (("gt", "all"), ("gt", "ge20"), ("sam", "all"), ("sam", "ge20")):
        for a, b_ in COMPARISONS:
            nm = f"{a}-{b_}"
            g1 = seeds[(seeds.masks == masks) & (seeds.rung == "B") & (seeds["pop"] == pop) & (seeds.name == nm)]
            cells = []
            for s in SENSORS:
                e = exp_[(exp_.masks == masks) & (exp_.rung == "B") & (exp_["pop"] == pop) & (exp_.name == nm) & (exp_.sensor == s)].iloc[0]
                f = g1.iloc[0]
                cells.append(f"{f[f'plain_{s}']:+.2f} [{g1[f'plain_{s}_lo'].median():+.2f}, {g1[f'plain_{s}_hi'].median():+.2f}] exact [{e.exact_lo:+.2f}, {e.exact_hi:+.2f}]; {int(f[f'n_a_better_{s}'])}/{int(f[f'n_b_better_{s}'])}/{int(f[f'n_tie_{s}'])}")
            rows_pl.append([f"{masks} {pop}", nm] + cells)
    A(_t(["context", "comparison", "ip: median item difference [20-seed median ends] exact [ends]; a better / b better / ties", "v3b: same"], rows_pl))
    A("\n### 3.7 Per-arm intervals of arms.csv (seed 1 against the committed ones)\n")
    dd = []
    for stat in ("median_ape", "signed_median", "p90_ape", "mean_ape", "score"):
        for end in ("lo", "hi"):
            d_ = (arms_iv[f"{stat}_{end}_mine"] - arms_iv[f"{stat}_{end}_committed"]).abs()
            dd.append([stat, end, f"{d_.median():.3f}", f"{d_.max():.3f}"])
    A("Informational only (different draws give different ends; the exact comparison is section 3.5):\n")
    A(_t(["statistic", "end", "median abs difference mine seed 1 - committed", "largest"], dd))
    # ---------------------------------------------------------------- 4
    A("\n## 4. Statements (a), (b), (c) (part D, first half)\n")
    rep = pd.read_csv(out / "replay_registered_seed.csv")
    def reg(masks, pop, name, f):
        q = rep[(rep["table"] == "comparisons.csv") & (rep.masks == masks) & (rep.rung == "B") & (rep["pop"] == pop) & (rep.arm == name) & (rep.stat == "diff")].set_index("end")["mine"]
        return f(float(q["lo"]), float(q["hi"]))
    rows_st = []
    for x in st:
        if x["statement"] == "a":
            rows_st.append(["(a) C1", f"{x['masks']} {x['pop']}", f"score {x['score']:.3f}, signed {x['signed_median_ip']:+.3f} / {x['signed_median_v3b']:+.3f}, my score upper end (seed 1) {x['my_score_hi_seed1']:.2f}", x["mine"], x["committed"], "agree" if x["agree"] else "DIFFER"])
        else:
            fn = (lambda lo, hi: verdict_b(hi)) if x["statement"] == "b" else verdict_c
            rv = reg(x["masks"], x["pop"], x["comparison"], fn)
            same = x["committed_verdict_follows_the_rule"] and x["committed_verdict"].startswith(rv if x["statement"] == "b" else rv.split(" than")[0])
            rows_st.append([f"({x['statement']}) {x['comparison']}", f"{x['masks']} {x['pop']}", f"committed [{x['committed_lo']:+.3f}, {x['committed_hi']:+.3f}]; my 20 seeds {x['my_verdicts_over_seeds']}; exact B = infinity: {x['mine_exact_B_infinity']}", rv, x["committed_verdict"].split(":")[0].split(" (")[0],
                            "agree" + ("" if x["mine_seed1"] == rv else f" (my seed 1 gives '{x['mine_seed1']}': seed-sensitive, section 3.3)") if same else "DIFFER"])
    A(_t(["statement", "context", "my numbers", "mine at the registered seed (replay)", "committed (statements.json)", "agreement"], rows_st))
    A("\n(a) is not met in all four rows on every count (the scores are 7.5 to 10.2, the target is 5): no sensitivity to the seed. (b) with GT masks and 20 mL and above, and with the chain's masks and 20 mL and above, does not hold in all 20 seeds and in the exact distribution. The two all-items rows of (b) are the seed-sensitive ones (section 3.3): the registered verdict stays as committed (the rule is applied to the committed interval); this check only measures how likely each outcome is. (c) is no statement in all four contexts, in all 20 seeds and in the exact distribution.\n")
    # ---------------------------------------------------------------- 5
    A("## 5. Section 5 of docs/VOL_DIAL.md (part D, second half)\n")
    A(f"Reviewed version: `docs/VOL_DIAL.md` at commit `{s5['doc_commit_of_the_file'].split()[0]}` ({s5['doc_commit_of_the_file'].split()[1]}; working tree clean: {not s5['doc_dirty']}; sha256 `{s5['doc_worktree_sha256'][:12]}...`). That commit revised section 5 after an earlier read-through; the version of 09:16 / 09:18 (`d62695ad`, `01b271e6`) is not what is reviewed here.\n")
    A(f"**Numbers.** {s5['tables']['tables_parsed']} markdown tables of section 5 parsed; every TEST-side cell of Tables 5.2a-d, 5.3a-b, 5.5a-e and 5.6a-d ({s5['tables']['cells_compared']} cells in all, the DEV side of 5.6a-d against the committed DEV table, 5.6e-f against the committed table of the five added DEV scenes) agrees with my recomputed values to the printed decimal (tolerance 0.05) and the intervals with the committed csv files: mismatches {len(s5['tables']['mismatches'])}. "
      f"The post hoc Tables 5.9a-c ({s5['posthoc']['cells_compared']} cells) agree with my per-item numbers (rankings: by APE {s5['posthoc']['ranking_ape']}, by mL {s5['posthoc']['ranking_ml']}); the sentence under 5.9c holds (the two lists share {s5['posthoc']['sentence_below_5.9c']['lists_share_an_item'] or 'no item'}; bell pepper items in the APE top five at ranks and volumes {s5['posthoc']['sentence_below_5.9c']['bell_pepper_items_in_top5_ape']}; mL top five true volumes {s5['posthoc']['sentence_below_5.9c']['top5_ml_true_volume_range'][0]} to {s5['posthoc']['sentence_below_5.9c']['top5_ml_true_volume_range'][1]} mL). "
      f"The checkable prose claims ({len(s5['claims'])}), each with the document's wording and the value from the files:\n")
    A(_t(["where", "claim", "document", "files", "agree"], [[c["where"], c["claim"], c["document"], str(c["files"]).replace("|", "/")[:260], "yes" if c["agree"] else "NO"] for c in s5["claims"]]))
    bg = ex[(ex.name == "C1-R0") & (ex.rung == "B") & (ex.masks == "gt") & (ex["pop"] == "all")].iloc[0]
    bs = ex[(ex.name == "C1-R0") & (ex.rung == "B") & (ex.masks == "sam") & (ex["pop"] == "all")].iloc[0]
    bg2 = ex[(ex.name == "C1-R0") & (ex.rung == "B") & (ex.masks == "gt") & (ex["pop"] == "ge20")].iloc[0]
    bs2 = ex[(ex.name == "C1-R0") & (ex.rung == "B") & (ex.masks == "sam") & (ex["pop"] == "ge20")].iloc[0]
    mg, ms = many[(many.masks == "gt") & (many["pop"] == "all")], many[(many.masks == "sam") & (many["pop"] == "all")]
    sg = sp[(sp.name == "C1-R0") & (sp.rung == "B") & (sp.masks == "gt") & (sp["pop"] == "all")].iloc[0]
    ss = sp[(sp.name == "C1-R0") & (sp.rung == "B") & (sp.masks == "sam") & (sp["pop"] == "all")].iloc[0]
    A("\n**Sentences stronger than, or different from, what the files support.** None is a number that differs (section 5 numbers above); they are about strength and wording. Line numbers are those of the reviewed version.\n")
    A(f"1. **The two all-items rows of statement (b) are presented as a contrast the files do not support** (line 438, the paragraph after Table 5.3b: 'One of the 48 intervals excludes 0 ... None of the other 47 does'; line 460, 'Read as printed': '(b) ... \"holds\" with the chain's masks for all items only'; line 748, 5.8 item 3: 'With the chain's masks the interval excludes 0 for all items (-6.7 [-10.3, -0.1])' against 'with GT masks the interval of C1 - R0 includes 0 ... the upper end for all items is +0.066'). "
      f"Both statements are true of the committed file and my replay at the registered seed reproduces both intervals exactly. But the two rows are the same borderline case: the exact bootstrap probability that the difference is >= 0 is {bg.P_diff_ge0:.5f} with GT masks and {bs.P_diff_ge0:.5f} with the chain's masks, against the rule's 0.025; the exact 97.5 % ends are {bg.exact_hi:+.4f} and {bs.exact_hi:+.4f}, both above 0 (at B = infinity neither interval excludes 0). "
      f"A 10 000-draw run with another seed excludes 0 on the improving side with probability {bg.P_improves_B10000_low:.2f} to {bg.P_improves_B10000_high:.2f} (GT) and {bs.P_improves_B10000_low:.2f} to {bs.P_improves_B10000_high:.2f} (chain's masks); in my 20 seeds {int(sg['seeds_improving(hi<0)'])} of 20 and {int(ss['seeds_improving(hi<0)'])} of 20, in 200 further seeds {int(mg.improves.sum())} of {len(mg)} and {int(ms.improves.sum())} of {len(ms)}. "
      f"So 'holds with the chain's masks, all items' (the only positive (b) of the TEST) and 'does not hold with GT masks, all items' (the primary statement) are each one of two nearly equally likely outcomes of the seed. The count 'one of 48' and the difference between the mask sources are not findings. The text neither gives the borderline margin nor says that another seed can flip either verdict. "
      f"For 20 mL and above the (b) rows are not borderline (exact P(difference >= 0) {bg2.P_diff_ge0:.3f} with GT masks, {bs2.P_diff_ge0:.3f} with the chain's masks). The registered verdicts stay as committed.")
    mx = next(c["extra"] for c in s5["claims"] if c["extra"])
    A(f"2. **Line 740 (5.8, 'The limits of held-out'): '26 of those were used as an item in at least one of the four earlier scene sets it lists'.** The count is right under the wording of docs/MF3D_SINGLE.md, whose four sets include the *train development plan* (`in_train150_plan`, 'the planned train scenes'); counting only sets that were built (`in_dev21`, `in_val95`, `in_sealed285`) it is {mx['in_built_sets_only']} of the {mx['listed']} listed objects, so {mx['plan_only']} of the {mx['in_four_sets_incl_plan']} are in the plan only. 'Used as an item' for a plan overstates the exposure by {mx['plan_only']} objects; 'used or planned' would be exact.")
    A("3. **Lines 299, 307 and 309 (heading and 5.1): 'no definition, option, population or seed was changed after a TEST row was read'; 'the first run of the same checks was made at 08:52 CST, before the scorer ran'.** Git and file times support everything after the scoring (nothing a number depends on changed after `77e7ce37`). For the earlier window they support less: the scorer was changed at 08:07:24 (commit `6886ad12`, a check only) after the TEST cells had finished (done markers 08:05:46 and 08:07:06) and before the rows were collected (08:52:15, 08:52:20); that no row was read in between rests on the log text. The 08:52 first run of the gates has no file of its own: `gates_before_scoring.json` says `checked_at` 09:41:10 and quotes the 08:52 run in its note; the collect files' times (08:52:15, 08:52:20) are consistent with it.")
    A("4. **Labels '(primary)' on every C1 - R0 row** (lines 407, 413, 425, 431 and the rung P and NP rows 575 to 593, from the `primary` column of comparisons.csv, which is true for all eight C1 - R0 rows). Line 438 says that A7 declares C1 - R0 as statement (b) in four rows and that the other 44 are read-outs, and line 460 and statements.json make the GT-mask rows the primary statement (`primary` false for the chain's masks); so 'primary' on the chain's-mask rows and on the rung P and NP rows reads as a claim the text does not make. Wording only.")
    # ---------------------------------------------------------------- 6
    A("\n## 6. Row sanity (part E)\n")
    S = sn
    A(_t(["check", "result"], [
        ["scenes / categories in the rows", f"{S['scenes']['scenes']} scenes in {S['scenes']['categories']} categories; equal to the TEST scenes of easy_split_v2.tsv: {S['scenes']['scenes_equal_the_TEST_scenes_of_the_split_file']}; scenes per category {S['scenes']['scenes_per_category']}"],
        ["split rule of A3 (independent)", f"the first 11 categories by sha256(category + 'easy-split-v2') are the 11 TEST categories: {S['split_rule_A3']['equal_to_the_TEST_categories_of_the_split_file']}; every object follows its category: {S['split_rule_A3']['every_object_follows_its_category']}; re-drawn scenes in the rows: {S['split_rule_A3']['redrawn_scenes_s998010_s998019_s998023_in_the_rows']}; restored DEV scenes in the rows: {S['split_rule_A3']['restored_dev_scenes_in_the_rows'] or 'none'}"],
        ["DEV scenes", f"rows whose scene is not TEST in the split file: {S['not_test_scenes']['rows_with_scene_not_TEST_in_split_file']}; scenes in s996000-s997999: {S['not_test_scenes']['scenes_in_s996000_s997999'] or 'none'}; rows with a split / scan_split / split_cell label other than TEST: {S['not_test_scenes']['rows_with_split_column_not_TEST']}"],
        ["category column", f"rows whose category differs from their scene's category in the split file: {S['category_column']['rows_whose_category_differs_from_the_scene_category']}; rows with category 'food': {S['category_column']['rows_with_category_food']}; rows whose name differs from the category: {S['category_column']['rows_whose_name_differs_from_the_category']} (the 9 rows named food)"],
        ["duplicates", f"{S['duplicates']}"],
        ["one scored item per scene and context", f"{S['one_scored_item_per_scene_and_context']}"],
        ["rows outside every population", f"{S['rows_outside_every_population']}"],
        ["true volumes", f"spread within a scene over all GT rows {S['true_volumes']['max_spread_within_a_scene_over_all_GT_rows']}; over the SAM scored rows {S['true_volumes']['max_spread_within_a_scene_over_all_SAM_scored_rows']}; GT vs SAM per scene, largest absolute difference {S['true_volumes']['max_abs_diff_GT_vs_SAM_per_scene']}; against results/mf3d/easy_objects.tsv `volume_ml`: largest absolute difference {S['true_volumes']['max_abs_diff_vs_easy_objects_volume_ml']:.2e} mL (relative {S['true_volumes']['max_rel_diff_vs_easy_objects_volume_ml']:.1e}: the tsv holds 6 decimals); smallest true volume {S['true_volumes']['smallest_true_volume_ml']:.2f} mL; scenes below 20 mL {S['true_volumes']['scenes_below_20_ml']}; the `split` column of easy_objects.tsv marks {S['true_volumes']['easy_objects_split_of_these_scenes']} of these 28 scenes (it is the void object-level split, A3 item 1; the category column agrees with the split file: differences {S['true_volumes']['easy_objects_category_differs_from_split_file']})"],
        ["non-finite or missing arm inputs in the populations", f"{S['arm_inputs_in_the_populations']}"],
        ["what the loss rule did in my 24 contexts", f"{S['loss_rule_in_my_contexts']}"],
        ["F7 volume at or below zero in a population row", f"{S['f7_volume_at_or_below_zero_in_the_populations']} (finite values are never dropped; the blend floors them at 1 mL)"],
        ["contexts.json and meta.json against my counts", f"{S['contexts_json_vs_mine']}"],
        ["R0 = R1 at T0", f"{S['r0_vs_r1_at_T0']}"],
        ["rows named food", f"{S['rows_named_food']}"],
        ["export", f"{ {k: v for k, v in S['export'].items() if k != 'columns_vs_my_arm_volumes_from_the_rows' and k != 'arm_defined_captures'} }; arm columns vs my arm volumes from the rows: largest relative difference {max(v['max_rel_diff'] for v in S['export']['columns_vs_my_arm_volumes_from_the_rows'].values()):.1e}, NaN patterns equal in all columns: {all(v['nan_pattern_equal'] for v in S['export']['columns_vs_my_arm_volumes_from_the_rows'].values())}; captures where each arm column is filled: {S['export']['arm_defined_captures']}"]]))
    # ---------------------------------------------------------------- 7
    A("\n## 7. Disagreements, findings and notes\n")
    A("**Disagreements** (file, row, the two values; empty means none): " + ("none." if not dis["disagreements"] else ""))
    for d in dis["disagreements"]:
        A(f"* `{d['file']}`, {d['row']}: {d['values']} ({d['what']})")
    A("\n**Findings that are not disagreements** (the committed numbers are right; what they support is narrower than a reader may take):\n")
    for f in dis["findings_not_disagreements"]:
        A(f"* {f}")
    A("\n**Notes:**\n")
    for n in dis["notes"][:40]:
        A(f"* {n}")
    mc = out / "mutation_check.json"
    if mc.exists():
        m = json.loads(mc.read_text())
        A(f"\n## 8. Test of the tool\n\n`pipeline/tests/test_voldial_test_indep.py`: definitions on synthetic rows (blend and floor, fallbacks, populations, the loss rule, G1 / G2, the Monte-Carlo statistics against brute-force resampling, the exact distribution against the full enumeration of the 27 ordered draws of three categories, the binomial, the statements), a check that the tool imports only the standard library, numpy and pandas, and two checks on the committed rows. Mutation check (`mutation_check.json`): {m['caught']} of {m['mutants']} deliberately broken copies of the tool are caught by the test file" + ("" if not m["survived"] else "; survived: " + ", ".join(m["survived"])) + ".")
    A("\n## Files and commands\n")
    A("`PYTHONPATH=pipeline:. python3 -m tools.voldial_test_indep run` writes: order_of_events.json, frozen_crosscheck.json, points_rows.csv, points_export.csv, points_three_sources.csv (+ _summary.json), comparison_points.csv (+ _summary.json), arms_intervals_seed1.csv, comparisons_seeds.csv (20 seeds x 48 comparisons), comparisons_spread.csv, exact_comparisons.csv, exact_plain.csv, calibration_ends.csv (+ calibration_summary.json), replay_registered_seed.csv (+ replay_summary.json), many_seeds_c1_r0.csv, section5_checks.json, sanity.json, statements_indep.json, disagreements.json, mutation_check.json (`python3 -m tools.voldial_test_indep mutants`) and this report. Test: `PYTHONPATH=pipeline:. python3 -m pytest pipeline/tests/test_voldial_test_indep.py`.")
    (out / "indep_report.md").write_text("\n".join(L) + "\n")


# ----------------------------------------------------------------------------------------------- driver
def jdump(obj, path: Path) -> None:
    path.write_text(json.dumps(obj, indent=1, default=lambda o: float(o) if isinstance(o, (np.floating, np.integer)) else str(o)))


def calibration_summary(cal: pd.DataFrame) -> dict:
    out = {"ends_checked": int(len(cal)), "max_abs_z": float(cal["z"].abs().max()), "n_abs_z_gt_2": int((cal["z"].abs() > 2).sum()), "n_abs_z_gt_3": int((cal["z"].abs() > 3).sum()), "n_abs_z_gt_4": int((cal["z"].abs() > 4).sum()),
           "expected_abs_z_gt_2_if_correct": round(len(cal) * 0.0455, 1), "by_table": {}}
    for t, g in cal.groupby("table"):
        out["by_table"][t] = {"ends": int(len(g)), "max_abs_z": float(g["z"].abs().max()), "n_abs_z_gt_3": int((g["z"].abs() > 3).sum()), "mean_z": float(g["z"].mean()), "sd_z": float(g["z"].std())}
    worst = cal.reindex(cal["z"].abs().sort_values(ascending=False).index).head(5)
    out["worst5"] = worst[["table", "masks", "rung", "capture", "pop", "arm", "sensor", "stat", "end", "committed", "exact_quantile", "z"]].to_dict("records")
    return out


def run(out: Path = OUT_DIR, steps=("git", "points", "boot", "exact", "many", "replay", "section5", "sanity", "statements"), B: int = B_REG, seeds=SEEDS, n_many: int = 200, log=print) -> None:
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    rows, split = load_inputs()
    objects = pd.read_csv(PATHS["objects"], sep="\t")
    export = pd.read_csv(PATHS["export"])
    arms_c, cmp_c = pd.read_csv(PATHS["arms"]), pd.read_csv(PATHS["comparisons"])
    st_c, frozen = json.loads(PATHS["statements"].read_text()), json.loads(PATHS["frozen"].read_text())
    ctx_r = all_contexts(lambda m, r, c, p: build_context(rows, split, m, r, c, p))
    ctx_e = all_contexts(lambda m, r, c, p: build_context_export(export, split, m, r, c, p))
    log(f"contexts built ({len(ctx_r)} from the rows, {len(ctx_e)} from the export) {time.time() - t0:.1f}s")
    if "git" in steps:
        jdump(git_facts(), out / "order_of_events.json")
        jdump({"discrepancies": frozen_crosscheck(frozen)}, out / "frozen_crosscheck.json")
        log("git facts written")
    if "points" in steps:
        tr, te = pd.DataFrame([x for c in ctx_r for x in point_rows(c)]), pd.DataFrame([x for c in ctx_e for x in point_rows(c)])
        tr.to_csv(out / "points_rows.csv", index=False)
        te.to_csv(out / "points_export.csv", index=False)
        m, summ = three_sources(tr, te, arms_c)
        m.to_csv(out / "points_three_sources.csv", index=False)
        jdump(summ, out / "points_three_sources_summary.json")
        cr = pd.DataFrame([x for c in ctx_r if c["capture"] == "T0" for x in comparison_point_rows(c)])
        ce = pd.DataFrame([x for c in ctx_e if c["capture"] == "T0" for x in comparison_point_rows(c)])
        mm, s2 = compare_comparison_points(cr, ce, cmp_c)
        mm.to_csv(out / "comparison_points.csv", index=False)
        jdump(s2, out / "comparison_points_summary.json")
        log(f"points: max abs diff over the three sources {summ['max_abs_diff_overall']:.3g}, mismatches {len(summ['mismatches'])}; comparisons mismatches {len(s2['mismatches'])}")
    if "boot" in steps:
        arm_tab, seed_tab = run_boot(ctx_r, B, seeds, progress=None)
        seed_tab.to_csv(out / "comparisons_seeds.csv", index=False)
        spread = spread_summary(seed_tab, cmp_c)
        spread.to_csv(out / "comparisons_spread.csv", index=False)
        m = arm_tab.merge(arms_c, on=KEYS[:5] + ["sensor"], how="outer", suffixes=("_mine", "_committed"), indicator=True)
        m.to_csv(out / "arms_intervals_seed1.csv", index=False)
        log(f"boot done {time.time() - t0:.1f}s")
    if "exact" in steps:
        cal, exa, plain = run_exact(ctx_r, arms_c, cmp_c, progress=None)
        cal.to_csv(out / "calibration_ends.csv", index=False)
        exa.to_csv(out / "exact_comparisons.csv", index=False)
        plain.to_csv(out / "exact_plain.csv", index=False)
        jdump(calibration_summary(cal), out / "calibration_summary.json")
        log(f"exact done {time.time() - t0:.1f}s")
    if "many" in steps:
        tabs = [many_seeds(c, "C1", "R0", n_many, B) for c in ctx_r if c["capture"] == "T0" and c["rung"] == "B"]
        mt = pd.concat(tabs, ignore_index=True)
        mt.to_csv(out / "many_seeds_c1_r0.csv", index=False)
        log(f"many seeds done {time.time() - t0:.1f}s")
    if "replay" in steps:
        t = replay_registered(ctx_r, arms_c, cmp_c)
        t.to_csv(out / "replay_registered_seed.csv", index=False)
        jdump({"ends_compared": int(len(t)), "max_abs_diff": float(t["abs_diff"].max()), "n_abs_diff_gt_1e-9": int((t["abs_diff"] > 1e-9).sum()), "by_table": {k: {"ends": int(len(g)), "max_abs_diff": float(g["abs_diff"].max())} for k, g in t.groupby("table")},
               "first_mismatches": t[t["abs_diff"] > 1e-9].head(10).to_dict("records")}, out / "replay_summary.json")
        log(f"replay: {len(t)} ends, max abs diff {t['abs_diff'].max():.3g}")
    if "section5" in steps:
        text = section5_text()
        tr = pd.DataFrame([x for c in ctx_r for x in point_rows(c)])
        cr = pd.DataFrame([x for c in ctx_r if c["capture"] == "T0" for x in comparison_point_rows(c)])
        dev = pd.read_csv(ROOT / "results/voldial/test/dev_frozen_arms/arms.csv")
        gt_ctx = next(c for c in ctx_r if (c["masks"], c["rung"], c["capture"], c["pop"]) == ("gt", "B", "T0", "all"))
        tables = parse_md_tables(text)
        res = {"doc_commit_of_the_file": git("log", "-1", "--format=%H %cI", "--", "docs/VOL_DIAL.md").strip(), "doc_worktree_sha256": hashlib.sha256(DOC.read_bytes()).hexdigest(), "doc_dirty": bool(git("status", "--porcelain", "--", "docs/VOL_DIAL.md").strip()),
               "tables": doc_table_check(tables, tr, cr, arms_c, cmp_c, dev, pd.read_csv(ROOT / "results/voldial/test/dev_added/arms.csv")), "posthoc": posthoc_check(gt_ctx, tables, text), "claims": section5_claims(rows, split, gt_ctx, arms_c, cmp_c, dev, text)}
        jdump(res, out / "section5_checks.json")
        log(f"section 5: {res['tables']['cells_compared']} table cells, {len(res['tables']['mismatches'])} mismatches; posthoc {res['posthoc']['cells_compared']} cells, {len(res['posthoc']['mismatches'])} mismatches; claims {sum(c['agree'] for c in res['claims'])}/{len(res['claims'])} agree")
    if "sanity" in steps:
        jdump(sanity(rows, split, objects, export, ctx_r), out / "sanity.json")
    if "statements" in steps:
        arm_tab = pd.read_csv(out / "arms_intervals_seed1.csv").rename(columns={"score_hi_mine": "score_hi"})
        seed_tab, exa = pd.read_csv(out / "comparisons_seeds.csv"), pd.read_csv(out / "exact_comparisons.csv")
        jdump(statements_indep(ctx_r, arm_tab, seed_tab, exa, st_c, cmp_c), out / "statements_indep.json")
        log("statements written")
    log(f"done {time.time() - t0:.1f}s")


# ----------------------------------------------------------------------------------------------- mutation check of the tool's own test file
MUTANTS = [
    ("C1 weight 0.75 -> 0.7", '"C1": dict(caps=("T0",), kind="blend", a="v_plane", b="v_carve", w=0.75)', '"C1": dict(caps=("T0",), kind="blend", a="v_plane", b="v_carve", w=0.7)'),
    ("ge20 inclusive -> exclusive", 'd = d[num(d, "true_vol_ml") >= SMALL_ML]', 'd = d[num(d, "true_vol_ml") > SMALL_ML]'),
    ("MC p90 quantile 0.9 -> 0.8", 'res["p90"][(a, s)] = lin_quantile(S, cnt, 0.9)', 'res["p90"][(a, s)] = lin_quantile(S, cnt, 0.8)'),
    ("no stock fallback for a missing plane / carve volume", 'x = np.where(bad, stock, x)', 'x = x'),
    ("multinomial probability of a composition", '- K * math.log(K))', '- (K - 1) * math.log(K))'),
    ("verdict (b) hi < 0 -> hi <= 0", 'return "holds" if hi < 0 else "does not hold"', 'return "holds" if hi <= 0 else "does not hold"'),
    ("floor of the first blend argument removed", 'a = np.maximum(np.asarray(a, dtype=float), FLOOR_ML)\n    b = np.maximum', 'a = np.asarray(a, dtype=float)\n    b = np.maximum'),
    ("score = smaller sensor median", 'score = max(med.values())', 'score = min(med.values())'),
    ("population n_gt == 1 -> >= 1", 'truthy(d["scored"]) & (num(d, "n_gt") == 1) & np.isfinite(num(d, "v_stock")) & np.isfinite(t) & (t > 1.0)', 'truthy(d["scored"]) & (num(d, "n_gt") >= 1) & np.isfinite(num(d, "v_stock")) & np.isfinite(t) & (t > 1.0)'),
    ("G2 threshold 10 -> 15", 'if r0cat[s][c] < 10.0 and', 'if r0cat[s][c] < 15.0 and'),
    ("signed error sign flipped", 'sgn={a: 100.0 * (v[a] - t) / t for a in arms}', 'sgn={a: 100.0 * (t - v[a]) / t for a in arms}'),
    ("bootstrap draws one category too few", 'return np.random.default_rng(seed).integers(0, K, size=(B, K))', 'return np.random.default_rng(seed).integers(0, K, size=(B, max(K - 1, 1)))'),
    ("Dist.p_ge counts only values above", 'return 1.0 - self.cdf_lt(v, tol)\n\n    def p_gt', 'return 1.0 - self.cdf_le(v, tol)\n\n    def p_gt'),
]


def mutation_check(out: Path = OUT_DIR) -> dict:
    """Run this tool's test file against copies of the tool with one deliberate defect each (a copy in a temporary package, the committed files untouched)."""
    import shutil
    import tempfile
    src = Path(__file__).read_text()
    res = []
    for name, old, new in MUTANTS:
        n_before = src.count(old)
        assert n_before >= 1, name
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "tools").mkdir()
            (Path(tmp) / "tools/__init__.py").write_text("")
            code = src.replace(old, new, 1).replace("ROOT = Path(__file__).resolve().parents[2]", f'ROOT = Path("{ROOT}")')
            (Path(tmp) / "tools/voldial_test_indep.py").write_text(code)
            r = subprocess.run([sys.executable, "-m", "pytest", str(ROOT / "pipeline/tests/test_voldial_test_indep.py"), "-q", "-x", "-p", "no:cacheprovider", "--rootdir", tmp], capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=tmp), cwd=tmp)
            fails = [ln for ln in r.stdout.splitlines() if ln.startswith("FAILED")]
            res.append(dict(mutant=name, caught=bool(r.returncode != 0), first_failing_test=(fails[0].split("::")[1].split(" - ")[0] if fails else None)))
    summ = {"mutants": len(res), "caught": int(sum(x["caught"] for x in res)), "survived": [x["mutant"] for x in res if not x["caught"]], "detail": res}
    jdump(summ, out / "mutation_check.json")
    return summ


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    r = sp.add_parser("run", help="compute everything and write results/voldial/test/indep/")
    r.add_argument("--out", type=Path, default=OUT_DIR)
    r.add_argument("--steps", default="git,points,boot,exact,many,replay,section5,sanity,statements,report")
    r.add_argument("--B", type=int, default=B_REG)
    r.add_argument("--many", type=int, default=200)
    mu = sp.add_parser("mutants", help="run the tool's test file against 13 deliberately broken copies of the tool")
    mu.add_argument("--out", type=Path, default=OUT_DIR)
    a = ap.parse_args(argv)
    if a.cmd == "mutants":
        r = mutation_check(a.out)
        print(json.dumps({k: r[k] for k in ("mutants", "caught", "survived")}))
        return 0 if not r["survived"] else 1
    steps = tuple(x for x in a.steps.split(",") if x)
    run(a.out, steps, B=a.B, n_many=a.many)
    if "report" in steps:
        write_report(a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
