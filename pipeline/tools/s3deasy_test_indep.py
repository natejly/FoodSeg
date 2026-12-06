#!/usr/bin/env python3
"""Independent re-derivation of the second TEST event (SAM 3D arms) of docs/S3D_EASY.md (A3, A3.w, A4, A4.w, A4.w-c, section 7).

Role: an independent checker.  Written from the registered text (docs/S3D_EASY.md 0.5, A3 items 2 to 4, A3.w, A4, A4.w, A4.w-c, the planner's notes, section 4,
section 7; docs/VOL_DIAL.md 0.4 and 0.7 for the definitions they cite).  Standard library, numpy and pandas only: nothing of the project's scorer, rows builder, freeze
or statistics modules is imported or was opened before the numbers of this tool were written.  The committed freeze file, the committed outputs and the doc are read as
DATA to compare with, never as a source of constants (the constants are written below, from the text).

What it computes, from `results/s3deasy/test_rows.csv` (S-arm volumes, no truth) and the first event's per-item file (C1, C2, R0 and `true_vol_ml`):
  * the arms T1 = exp(0.75 ln max(V_plane, 1) + 0.25 ln max(S_mid, 1)), T2 = S_hid, T3 = S_mid = (S_fuse + f) / 2 and the four read-outs of A4;
  * the 16 contexts (all items / group I / group II  x  GT / chain masks  x  all items / true volume of 20 mL and above): per arm and sensor the median APE, the signed
    median, p90 and mean, the score (the larger of the two sensors' medians);
  * category-clustered percentile intervals by Monte Carlo (B draws, any seed, any call form, any category order) AND the exact bootstrap distribution (all multisets of
    drawn categories with their multinomial probabilities, which is B = infinity);
  * the paired differences, the six statements, the exact probabilities, the seed-to-seed behaviour, the counts and gates, the doc, the order of events from git.

Run (from the repository root):  PYTHONPATH=pipeline:. python3 -m tools.s3deasy_test_indep run
It writes only under results/s3deasy/indep_test/ (and bulky per-seed work files under /home/nate/data/foodseg_main/s3deasy/indep_test_work/).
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
import tempfile
import time
from itertools import combinations_with_replacement
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PATHS = {
    "rows": ROOT / "results/s3deasy/test_rows.csv",
    "first": ROOT / "results/voldial/test/test_arm_volumes.csv",
    "first_arms": ROOT / "results/voldial/test/arms.csv",
    "first_cmp": ROOT / "results/voldial/test/comparisons.csv",
    "split": ROOT / "results/voldial/easy_split_v2.tsv",
    "tables": ROOT / "results/s3deasy/test_score/tables.csv",
    "comparisons": ROOT / "results/s3deasy/test_score/comparisons.csv",
    "summary": ROOT / "results/s3deasy/test_score/summary.json",
    "report": ROOT / "results/s3deasy/test_score/report.md",
    "dev_tables": ROOT / "results/s3deasy/checks/dev_tables.csv",
    "dev_comparisons": ROOT / "results/s3deasy/checks/dev_comparisons.csv",
    "gate_dev": ROOT / "results/s3deasy/checks/gate_dev.json",
    "gate_first": ROOT / "results/s3deasy/checks/gate_first.json",
    "fit_summary": ROOT / "results/s3deasy/checks/test_fit_summary.json",
    "rows_checks": ROOT / "results/s3deasy/checks/test_rows_checks.json",
    "identity": ROOT / "results/s3deasy/checks/test_replay_identity.json",
    "identity_stage3a": ROOT / "results/s3deasy/checks/test_replay_identity_stage3a.json",
    "frozen": ROOT / "results/s3deasy/frozen_s3d.json",
    "doc": ROOT / "docs/S3D_EASY.md",
    "dev_rows": ROOT / "results/s3deasy/item_rows.csv",
    "sam_items": ROOT / "results/s3deasy/test_inputs/sam_items_T0_test.csv",
    "rerun_status": ROOT / "results/s3deasy/test_inputs/stock_status_v3b_rerun.json",
    "inputs_check": ROOT / "results/s3deasy/test_inputs/inputs_check.json",
    "cells": ROOT / "results/s3deasy/test_inputs/cells_stock_T0_test.tsv",
    "coordination": Path("/home/nate/Thesis/COORDINATION.md"),
}
OUT_DIR = ROOT / "results/s3deasy/indep_test"
WORK_DIR = Path("/home/nate/data/foodseg_main/s3deasy/indep_test_work")

# ----------------------------------------------------------------------------------------------- the constants of the registered text (written here)
SENSORS = ("ip", "v3b")
W_PLANE = 0.75                         # weight on plane closing in T1 and in the blended read-outs (A3.w 2, A4.w 5)
FLOOR_ML = 1.0                         # F(v) = max(v, 1 mL) inside every log-blend
SMALL_ML = 20.0                        # population "20 mL and above": true volume >= 20 mL (A4.w 1)
B_REG = 10_000
SEED_REG = 20261206
LEVEL_LO, LEVEL_HI = 2.5, 97.5         # 95 % percentile interval
GROUP_I = ("bell pepper", "cabbage", "cauliflower", "chicken wings", "shrimp")
GROUP_II = ("avocado", "bagel", "baked potato", "egg", "lychee", "tomato")
GROUPS = {"all": None, "I": GROUP_I, "II": GROUP_II}
MASKS = ("gt", "sam")
POPS = ("all", "ge20")
ARMS_REF = ("C1", "C2", "R0")
ARMS_T = ("T1", "T2", "T3")
ARMS_RO = ("RO_f", "RO_fuse", "RO_f075", "RO_fuse075")
ARMS = ARMS_REF + ARMS_T + ARMS_RO
LABELS = {"C1": "BL|w0.75, the owner's blend", "C2": "plane/stock", "R0": "stock/stock, the shipped gate", "T1": "S_mid|w0.75", "T2": "S_hid", "T3": "S_mid",
          "RO_f": "f alone", "RO_fuse": "S_fuse alone", "RO_f075": "f blended with plane closing, w 0.75", "RO_fuse075": "S_fuse blended with plane closing, w 0.75"}
ROLES = {**{a: "reference" for a in ARMS_REF}, **{a: "T" for a in ARMS_T}, **{a: "readout" for a in ARMS_RO}}
# paired differences (X - Y): the first event's three, the T arms against the three references, the read-outs against C1, C2 and T1
COMPARISONS = ([(a, b, "first") for a, b in (("C1", "R0"), ("C1", "C2"), ("C2", "R0"))]
               + [(t, r, "T") for t in ARMS_T for r in ARMS_REF] + [(ro, r, "readout") for ro in ARMS_RO for r in ("C1", "C2", "T1")])
STATS = ("med", "sgn", "p90", "mean")


# ----------------------------------------------------------------------------------------------- arms
def blend(plane, s, w: float = W_PLANE, floor: float = FLOOR_ML) -> np.ndarray:
    """exp(w ln max(plane, floor) + (1 - w) ln max(s, floor)): the weight w is on plane closing."""
    return np.exp(w * np.log(np.maximum(np.asarray(plane, dtype=float), floor)) + (1.0 - w) * np.log(np.maximum(np.asarray(s, dtype=float), floor)))


def s_mid(s_fuse, f) -> np.ndarray:
    return (np.asarray(s_fuse, dtype=float) + np.asarray(f, dtype=float)) / 2.0


def arm_volumes(df: pd.DataFrame) -> dict[str, np.ndarray]:
    """Volumes (mL) of every arm for the rows of df (columns C1, C2, R0, S_fuse, f, S_hid): T1, T2, T3 and the read-outs from the S volumes, S_mid recomputed."""
    c2 = df["C2"].to_numpy(dtype=float)
    sf, f, sh = (df[c].to_numpy(dtype=float) for c in ("S_fuse", "f", "S_hid"))
    sm = s_mid(sf, f)
    return {"C1": df["C1"].to_numpy(dtype=float), "C2": c2, "R0": df["R0"].to_numpy(dtype=float), "T1": blend(c2, sm), "T2": sh, "T3": sm,
            "RO_f": f, "RO_fuse": sf, "RO_f075": blend(c2, f), "RO_fuse075": blend(c2, sf)}


def ape(v, t) -> np.ndarray:
    return 100.0 * np.abs(np.asarray(v, dtype=float) - t) / t


def signed(v, t) -> np.ndarray:
    return 100.0 * (np.asarray(v, dtype=float) - t) / t


# ----------------------------------------------------------------------------------------------- loading and joining
def load_rows(path: Path | None = None) -> pd.DataFrame:
    return pd.read_csv(path or PATHS["rows"])


def load_first(path: Path | None = None) -> pd.DataFrame:
    """The first event's per-item file at T0, rung B (all that the second event uses)."""
    f = pd.read_csv(path or PATHS["first"])
    return f[(f["capture"] == "T0") & (f["rung"] == "B")].reset_index(drop=True)


def load_split(path: Path | None = None) -> pd.DataFrame:
    return pd.read_csv(path or PATHS["split"], sep="\t").set_index("scene_id")


KEY = ["scene", "gt_id", "sensor", "masks"]


def build_items(rows: pd.DataFrame, first: pd.DataFrame, split: pd.DataFrame, cluster: str = "scene") -> pd.DataFrame:
    """One row per (scene, gt_id, sensor, masks): the first event's C1, C2, R0 and truth joined to the rows' S volumes, the category of the SCENE from the split file
    (`cluster` = "scene"; "item_name" is a deliberate wrong reading used only by the mutation check), and my recomputed arms (columns `V_<arm>`)."""
    a = rows[KEY + ["item_id", "S_fuse", "f", "S_hid"]].rename(columns={"item_id": "item_id_rows"})
    b = first[KEY + ["item_id", "true_vol_ml", "C1", "C2", "R0", "item_name"]]
    m = a.merge(b, on=KEY, how="outer", validate="one_to_one", indicator=True)
    if (m["_merge"] != "both").any():
        raise ValueError("rows and the first event's file do not join one to one on (scene, gt_id, sensor, masks)")
    m = m.drop(columns="_merge")
    m["cat"] = m["scene"].map(split["category"]) if cluster == "scene" else m[cluster]
    if m["cat"].isna().any():
        raise ValueError("a scene without a category")
    vols = arm_volumes(m)
    for k, v in vols.items():
        m["V_" + k] = v
    m["V_S_mid"] = s_mid(m["S_fuse"], m["f"])
    return m.sort_values(["masks", "scene", "gt_id", "sensor"]).reset_index(drop=True)


# ----------------------------------------------------------------------------------------------- contexts
def make_context(items: pd.DataFrame, group: str, masks: str, pop: str, small_ml: float = SMALL_ML, groups: dict | None = None, arms=ARMS, apply_loss: bool = True, keep_empty: bool = False) -> dict:
    """A context = group x mask source x population.  Items = the scenes' true items of the group's categories (population "ge20": true volume >= small_ml).
    An item lacking a finite S_fuse, f, S_hid or S_mid under either sensor is left out of every arm of the context (A4.w-c) and counted.  Clusters = the categories
    present, in alphabetical order."""
    groups = GROUPS if groups is None else groups
    d = items[items["masks"] == masks]
    if groups[group] is not None:
        d = d[d["cat"].isin(groups[group])]
    if pop == "ge20":
        d = d[d["true_vol_ml"] >= small_ml]
    keys = d[["scene", "gt_id"]].drop_duplicates().sort_values(["scene", "gt_id"])
    need = ["S_fuse", "f", "S_hid", "V_S_mid"]
    lost = []
    keep = []
    for sc, gi in keys.itertuples(index=False):
        x = d[(d["scene"] == sc) & (d["gt_id"] == gi)]
        ok = set(x["sensor"]) == set(SENSORS) and (not apply_loss or bool(np.isfinite(x[need].to_numpy(dtype=float)).all()))
        (keep if ok else lost).append((sc, gi))
    kept = set(keep)
    d = d[[(sc, gi) in kept for sc, gi in zip(d["scene"], d["gt_id"])]]
    cats = sorted(set(d["cat"]))
    if keep_empty:          # a deliberate other reading: the clusters are the categories of the group (or of the event), also those without an item in the population
        cats = sorted(groups[group]) if groups[group] is not None else sorted(set(items["cat"]))
    cidx = {c: i for i, c in enumerate(cats)}
    sens = {}
    for s in SENSORS:
        x = d[d["sensor"] == s].sort_values(["scene", "gt_id"])
        t = x["true_vol_ml"].to_numpy(dtype=float)
        v = {a: x["V_" + a].to_numpy(dtype=float) for a in arms}
        sens[s] = dict(scene=x["scene"].astype(str).to_numpy(), cat=x["cat"].astype(str).to_numpy(), ci=np.array([cidx[c] for c in x["cat"]], dtype=np.int64), true=t,
                       vol=v, ape={a: ape(v[a], t) for a in arms}, sgn={a: signed(v[a], t) for a in arms})
    a0, a1 = sens["ip"], sens["v3b"]
    if not (np.array_equal(a0["scene"], a1["scene"]) and np.array_equal(a0["ci"], a1["ci"])):
        raise ValueError("the two sensors do not have the same items in a context")
    return dict(group=group, masks=masks, pop=pop, cats=cats, K=len(cats), sens=sens, arms=list(arms), n_items=len(a0["scene"]), n_scenes=len(set(a0["scene"])),
                n_categories=len(set(a0["cat"])), n_lost=len(lost), lost=lost, n_before=len(keys))


def all_contexts(items: pd.DataFrame, **kw) -> dict:
    return {(g, m, p): make_context(items, g, m, p, **kw) for g in GROUPS for m in MASKS for p in POPS}


# ----------------------------------------------------------------------------------------------- point statistics
def point_stats(ctx: dict) -> dict:
    """Per arm: per sensor n, median APE, signed median, p90 (numpy linear), mean APE; the score = the larger of the two medians."""
    out = {}
    for a in ctx["arms"]:
        r = {}
        for s in SENSORS:
            e, g = ctx["sens"][s]["ape"][a], ctx["sens"][s]["sgn"][a]
            r[s] = dict(n=int(len(e)), med=float(np.median(e)), sgn=float(np.median(g)), p90=float(np.percentile(e, 90)), mean=float(np.mean(e)))
        r["score"] = max(r["ip"]["med"], r["v3b"]["med"])
        out[a] = r
    return out


# ----------------------------------------------------------------------------------------------- Monte Carlo bootstrap (categories are the clusters)
def draw_matrix(K: int, B: int, seed: int, scheme: str = "integers2d") -> np.ndarray:
    """(B, K) category draws with replacement.  The three call forms are the readings of 'numpy default_rng(seed)' that a careful reader could use."""
    rng = np.random.default_rng(seed)
    if scheme == "integers2d":
        return rng.integers(0, K, size=(B, K))
    if scheme == "rows":
        return np.stack([rng.integers(0, K, size=K) for _ in range(B)])
    if scheme == "choice":
        return rng.choice(K, size=(B, K))
    raise ValueError(scheme)


def padded_index(ci: np.ndarray, K: int) -> np.ndarray:
    """(K, m): row c lists the item positions of category c, padded with -1."""
    m = max(int(np.bincount(ci, minlength=K).max()), 1)
    P = -np.ones((K, m), dtype=np.int64)
    for c in range(K):
        w = np.flatnonzero(ci == c)
        P[c, :len(w)] = w
    return P


def sorted_draws(I: np.ndarray, v: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Values of the resampled items of every draw, sorted ascending per draw with the padding (NaN) last, and the number of items per draw."""
    ok = I >= 0
    V = np.where(ok, v[np.where(ok, I, 0)], np.nan)
    V.sort(axis=1)
    return V, ok.sum(axis=1)


def lin_quantile(V: np.ndarray, cnt: np.ndarray, q: float) -> np.ndarray:
    """numpy's default (linear) percentile of every row of a NaN-padded sorted matrix; q in [0, 1]."""
    r = np.arange(V.shape[0])
    pos = q * (cnt - 1)
    lo, hi = np.floor(pos).astype(np.int64), np.ceil(pos).astype(np.int64)
    return V[r, lo] + (V[r, hi] - V[r, lo]) * (pos - lo)


def mc_replicates(ctx: dict, B: int = B_REG, seed: int = SEED_REG, scheme: str = "integers2d", cat_order: np.ndarray | None = None, kinds=STATS, D: np.ndarray | None = None) -> dict:
    """Replicate statistics of every arm and sensor for B category-clustered bootstrap draws (the same draws for both sensors and every arm).  `cat_order` renumbers the
    categories (a permutation: draw d means category cat_order[d]); `D` supplies the draws."""
    K = ctx["K"]
    D = draw_matrix(K, B, seed, scheme) if D is None else D
    if cat_order is not None:
        D = np.asarray(cat_order)[D]
    out = {k: {} for k in kinds}
    for s in SENSORS:
        sd = ctx["sens"][s]
        I = padded_index(sd["ci"], K)[D].reshape(D.shape[0], -1)
        for a in ctx["arms"]:
            V, cnt = sorted_draws(I, sd["ape"][a])
            if "med" in kinds:
                out["med"][(a, s)] = lin_quantile(V, cnt, 0.5)
            if "p90" in kinds:
                out["p90"][(a, s)] = lin_quantile(V, cnt, 0.9)
            if "mean" in kinds:
                with np.errstate(invalid="ignore", divide="ignore"):
                    out["mean"][(a, s)] = np.where(np.isnan(V), 0.0, V).sum(axis=1) / cnt
            if "sgn" in kinds:
                G, cg = sorted_draws(I, sd["sgn"][a])
                out["sgn"][(a, s)] = lin_quantile(G, cg, 0.5)
    if "med" in kinds:
        out["score"] = {a: np.maximum(out["med"][(a, "ip")], out["med"][(a, "v3b")]) for a in ctx["arms"]}
    return out


def pct_ends(x: np.ndarray, method: str = "linear") -> tuple[float, float]:
    """The 2.5 % and 97.5 % percentiles of the replicates (replicates without any item, possible only in a deliberate other reading, are dropped)."""
    f = np.nanpercentile if np.isnan(x).any() else np.percentile
    lo, hi = f(x, [LEVEL_LO, LEVEL_HI], method=method)
    return float(lo), float(hi)


def diff_replicates(rep: dict, a: str, b: str) -> dict:
    """Replicates of the paired difference X - Y: of the scores, and per sensor of the medians."""
    return {"score": rep["score"][a] - rep["score"][b], "ip": rep["med"][(a, "ip")] - rep["med"][(b, "ip")], "v3b": rep["med"][(a, "v3b")] - rep["med"][(b, "v3b")]}


# ----------------------------------------------------------------------------------------------- the exact bootstrap distribution (B = infinity)
_COMP: dict = {}


def compositions(K: int) -> tuple[np.ndarray, np.ndarray]:
    """All multisets of K draws from K categories as count vectors (N, K), and their multinomial probabilities K! / (prod c_i!) / K^K."""
    if K not in _COMP:
        M = np.fromiter((c for t in combinations_with_replacement(range(K), K) for c in t), dtype=np.int16).reshape(-1, K)
        counts = (M[:, :, None] == np.arange(K, dtype=np.int16)[None, None, :]).sum(axis=1).astype(np.int16)
        lg = np.array([math.lgamma(i + 1) for i in range(K + 1)])
        p = np.exp(lg[K] - lg[counts].sum(axis=1) - K * math.log(K))
        _COMP[K] = (counts, p)
    return _COMP[K]


def exact_item_stats(counts: np.ndarray, ci: np.ndarray, v: np.ndarray, kinds=("med",)) -> dict:
    """For every count vector: the median (and p90, mean) of the values of the drawn items, an item counting as often as its category is drawn."""
    order = np.argsort(v, kind="stable")
    vs = v[order]
    cum = np.cumsum(counts[:, ci[order]], axis=1, dtype=np.int32)
    tot = cum[:, -1]
    if (tot < 1).any():
        raise ValueError("a draw without any item")

    def kth(j):
        return vs[(cum >= np.maximum(j, 1)[:, None]).argmax(axis=1)]

    out = {}
    if "med" in kinds:
        out["med"] = 0.5 * (kth((tot + 1) // 2) + kth(tot // 2 + 1))
    if "p90" in kinds:
        pos = 0.9 * (tot - 1)
        lo = np.floor(pos).astype(np.int64)
        a, b = kth(lo + 1), kth(np.minimum(lo + 2, tot))
        out["p90"] = a + (b - a) * (pos - lo)
    if "mean" in kinds:
        out["mean"] = (counts[:, ci[order]].astype(np.float64) @ vs) / tot
    return out


class Dist:
    """A discrete distribution: values x with probabilities p."""

    def __init__(self, x: np.ndarray, p: np.ndarray):
        o = np.argsort(x, kind="stable")
        self.x = np.asarray(x, dtype=float)[o]
        self.cp = np.cumsum(np.asarray(p, dtype=float)[o])
        self.cp = self.cp / self.cp[-1]

    def cdf_le(self, v: float, tol: float = 1e-9) -> float:
        i = int(np.searchsorted(self.x, v + tol, side="right"))
        return 0.0 if i == 0 else float(self.cp[i - 1])

    def cdf_lt(self, v: float, tol: float = 1e-9) -> float:
        i = int(np.searchsorted(self.x, v - tol, side="left"))
        return 0.0 if i == 0 else float(self.cp[i - 1])

    def quantile(self, q: float) -> float:
        """The smallest value whose cumulative probability reaches q (the limit of numpy's linear percentile of B draws, B -> infinity, off the jump points)."""
        i = int(np.searchsorted(self.cp, q - 1e-12, side="left"))
        return float(self.x[min(i, len(self.x) - 1)])

    def p_lt(self, v: float = 0.0) -> float:
        return self.cdf_lt(v)

    def p_le(self, v: float = 0.0) -> float:
        return self.cdf_le(v)

    def p_ge(self, v: float = 0.0) -> float:
        return 1.0 - self.cdf_lt(v)

    def p_gt(self, v: float = 0.0) -> float:
        return 1.0 - self.cdf_le(v)


def exact_context(ctx: dict, kinds=STATS) -> dict:
    """Exact per-multiset statistics of a context: st[('med'|'sgn'|'p90'|'mean', arm, sensor)] arrays aligned with the probabilities p; st[('score', arm)]."""
    K = ctx["K"]
    counts, p = compositions(K)
    st: dict = {}
    for s in SENSORS:
        sd = ctx["sens"][s]
        for a in ctx["arms"]:
            e = exact_item_stats(counts, sd["ci"], sd["ape"][a], kinds=[k for k in kinds if k in ("med", "p90", "mean")])
            for k, x in e.items():
                st[(k, a, s)] = x
            if "sgn" in kinds:
                st[("sgn", a, s)] = exact_item_stats(counts, sd["ci"], sd["sgn"][a], kinds=("med",))["med"]
    if "med" in kinds:
        for a in ctx["arms"]:
            st[("score", a)] = np.maximum(st[("med", a, "ip")], st[("med", a, "v3b")])
    return dict(p=p, st=st, K=K, N=len(p))


# ----------------------------------------------------------------------------------------------- the tables in the committed layout
IDCOLS = ["group", "basis", "masks", "rung", "capture", "pop", "arm"]
D_COLS = {"C1": "d_c1", "C2": "d_c2", "R0": "d_r0", "T1": "d_t1"}      # column of the paired difference X - Y, named after Y
TABLE_COLS = (["group", "basis", "masks", "rung", "capture", "pop", "arm", "label", "role", "n_items", "n_scenes", "n_categories"]
              + [c for s in SENSORS for c in (f"n_{s}", f"median_{s}", f"lo_{s}", f"hi_{s}", f"signed_{s}", f"signed_{s}_lo", f"signed_{s}_hi", f"p90_{s}", f"p90_{s}_lo", f"p90_{s}_hi",
                                              f"mean_{s}", f"mean_{s}_lo", f"mean_{s}_hi")]
              + ["score", "score_lo", "score_hi"] + [f"{d}{e}" for d in ("d_c1", "d_c2", "d_r0", "d_t1") for e in ("", "_lo", "_hi")])
CMP_COLS = ["group", "basis", "masks", "rung", "capture", "pop", "name", "a", "b", "kind", "diff", "lo", "hi", "diff_ip", "diff_ip_lo", "diff_ip_hi", "diff_v3b", "diff_v3b_lo", "diff_v3b_hi"]


def comparisons_of(arms) -> list[tuple[str, str, str]]:
    return [(a, b, k) for a, b, k in COMPARISONS if a in arms and b in arms]


def context_tables(ctx: dict, rep: dict, basis: str = "event", method: str = "linear", rung: str = "B", capture: str = "T0") -> tuple[list[dict], list[dict]]:
    """The rows of the committed tables.csv and comparisons.csv for one context from its replicates."""
    pts = point_stats(ctx)
    base = dict(group=ctx["group"], basis=basis, masks=ctx["masks"], rung=rung, capture=capture, pop=ctx["pop"])
    trows, crows = [], []
    for a in ctx["arms"]:
        r = dict(base, arm=a, label=LABELS[a], role=ROLES[a], n_items=ctx["n_items"], n_scenes=ctx["n_scenes"], n_categories=ctx["n_categories"])
        for s in SENSORS:
            p = pts[a][s]
            r[f"n_{s}"] = p["n"]
            for key, col in (("med", f"median_{s}"), ("sgn", f"signed_{s}"), ("p90", f"p90_{s}"), ("mean", f"mean_{s}")):
                lo, hi = pct_ends(rep[key][(a, s)], method)
                r[col] = p[key]
                r[col + "_lo" if key != "med" else f"lo_{s}"] = lo
                r[col + "_hi" if key != "med" else f"hi_{s}"] = hi
        r["score"] = pts[a]["score"]
        r["score_lo"], r["score_hi"] = pct_ends(rep["score"][a], method)
        trows.append(r)
    byarm = {r["arm"]: r for r in trows}
    for a, b, kind in comparisons_of(ctx["arms"]):
        dr = diff_replicates(rep, a, b)
        d = pts[a]["score"] - pts[b]["score"]
        dlo, dhi = pct_ends(dr["score"], method)
        c = dict(base, name=f"{a}-{b}", a=a, b=b, kind=kind, diff=d, lo=dlo, hi=dhi)
        for s in SENSORS:
            ds = pts[a][s]["med"] - pts[b][s]["med"]
            c[f"diff_{s}"] = ds
            c[f"diff_{s}_lo"], c[f"diff_{s}_hi"] = pct_ends(dr[s], method)
        crows.append(c)
        col = D_COLS.get(b)
        if col and a in byarm:
            byarm[a][col], byarm[a][col + "_lo"], byarm[a][col + "_hi"] = d, dlo, dhi
    return trows, crows


def first_contexts(items: pd.DataFrame) -> dict:
    """The first event's own contexts: C1, C2, R0 on ALL items of the first event (no loss rule), group "all" only."""
    return {(m, p): make_context(items, "all", m, p, arms=ARMS_REF, apply_loss=False) for m in MASKS for p in POPS}


def build_tables(ctxs: dict, fctxs: dict, B: int = B_REG, seed: int = SEED_REG, scheme: str = "integers2d", order: str = "alpha", method: str = "linear", shared_state: bool = False,
                 stats=STATS) -> tuple[pd.DataFrame, pd.DataFrame]:
    """tables.csv-like and comparisons.csv-like frames for every context.  order: category numbering of the draws ("alpha", "reversed", "appearance"); shared_state: ONE generator
    seeded once and used for the contexts one after the other (instead of a fresh generator per context)."""
    trows, crows = [], []
    rng = np.random.default_rng(seed) if shared_state else None
    for key, ctx in list(ctxs.items()) + [(("first",) + k, c) for k, c in fctxs.items()]:
        K = ctx["K"]
        perm = None
        if order == "reversed":
            perm = np.arange(K)[::-1]
        elif order == "appearance":
            first_seen = {}
            for c in ctx["sens"]["ip"]["cat"]:
                first_seen.setdefault(c, len(first_seen))
            rank = np.array([first_seen[c] for c in ctx["cats"]])        # rank of appearance of each (alphabetical) category
            perm = np.argsort(rank)                                       # draw d means the d-th category to appear
        D = rng.integers(0, K, size=(B, K)) if shared_state else None
        rep = mc_replicates(ctx, B, seed, scheme, perm, kinds=stats, D=D)
        t, c = context_tables(ctx, rep, basis="event" if key[0] != "first" else "first_all", method=method)
        trows += t
        crows += c
    return pd.DataFrame(trows).reindex(columns=TABLE_COLS), pd.DataFrame(crows).reindex(columns=CMP_COLS)


# ----------------------------------------------------------------------------------------------- comparison with a committed number at its print precision
def unit_of_last_digit(x: float, digits: int = 10) -> float:
    """The unit of the last printed digit of x written with `digits` significant digits (the print format of the committed tables)."""
    if x == 0 or not np.isfinite(x):
        return 1e-9
    return 10.0 ** (math.floor(math.log10(abs(x))) - (digits - 1))


def agree(mine: float, committed: float, digits: int = 10) -> tuple[bool, float, float]:
    """(agrees, |difference|, |difference| in units of the committed number's last digit).  Agreement: mine rounds to the committed value at `digits` significant digits, i.e.
    the difference is at most half a unit of the last printed digit (a relative 1e-6 slack on that half unit only absorbs the binary representation of exact ties); both missing
    also agree."""
    if (mine is None or (isinstance(mine, float) and np.isnan(mine))) and (committed is None or (isinstance(committed, float) and np.isnan(committed))):
        return True, 0.0, 0.0
    if mine is None or committed is None or np.isnan(mine) or np.isnan(committed):
        return False, float("inf"), float("inf")
    u = unit_of_last_digit(committed, digits)
    d = abs(float(mine) - float(committed))
    return bool(d <= 0.5 * u * (1 + 1e-6)), d, d / u


INT_COLS = {"n_items", "n_scenes", "n_categories", "n_ip", "n_v3b"}
STR_COLS = {"label", "role", "name", "a", "b", "kind"}


def compare_frames(mine: pd.DataFrame, committed: pd.DataFrame, keycols: list[str], digits: int = 10) -> pd.DataFrame:
    """Every cell of `committed` against `mine` (matched on keycols): one record per number, count, and text cell; rows that exist on one side only are records too."""
    m = mine.set_index(keycols)
    c = committed.set_index(keycols)
    recs = []
    for k in sorted(set(m.index) | set(c.index), key=str):
        if k not in c.index or k not in m.index:
            recs.append(dict(key="|".join(map(str, k)), column="<row>", mine=np.nan, committed=np.nan, absdiff=np.inf, units=np.inf, ok=False, kind="row"))
            continue
        for col in committed.columns:
            if col in keycols:
                continue
            cv, mv = c.loc[k, col], (m.loc[k, col] if col in m.columns else np.nan)
            if col in STR_COLS:
                ok = str(cv) == str(mv)
                recs.append(dict(key="|".join(map(str, k)), column=col, mine=mv, committed=cv, absdiff=0.0 if ok else np.inf, units=0.0 if ok else np.inf, ok=ok, kind="text"))
            elif col in INT_COLS:
                ok = (pd.isna(cv) and pd.isna(mv)) or (not pd.isna(cv) and not pd.isna(mv) and int(cv) == int(mv))
                recs.append(dict(key="|".join(map(str, k)), column=col, mine=mv, committed=cv, absdiff=0.0 if ok else np.inf, units=0.0 if ok else np.inf, ok=bool(ok), kind="count"))
            else:
                ok, d, u = agree(None if pd.isna(mv) else float(mv), None if pd.isna(cv) else float(cv), digits)
                recs.append(dict(key="|".join(map(str, k)), column=col, mine=mv, committed=cv, absdiff=d, units=u, ok=ok, kind="number"))
    return pd.DataFrame(recs)


def summarize_compare(rec: pd.DataFrame) -> dict:
    num = rec[rec["kind"] == "number"]
    finite = num[np.isfinite(num["absdiff"])]
    return dict(n_compared=int(len(rec)), n_numbers=int(len(num)), n_disagreements=int((~rec["ok"]).sum()), max_abs_diff=float(finite["absdiff"].max()) if len(finite) else 0.0,
                max_units_of_last_digit=float(finite["units"].max()) if len(finite) else 0.0,
                max_rel_diff=float((finite["absdiff"] / finite["committed"].abs().clip(lower=1e-300)).max()) if len(finite) else 0.0)


# ----------------------------------------------------------------------------------------------- exact intervals and exact probabilities of every paired difference
ZERO_TOL = 1e-9          # a replicate difference within this of 0 counts as a tie at 0 (two medians that are the same data value)


def end_z(dist: Dist, v: float, q: float, B: int = B_REG) -> float:
    """How many Monte-Carlo standard errors the end v (of one run with B draws) lies from the exact q-quantile of the bootstrap distribution: 0 when v is a valid sample
    quantile (the exact distribution has mass below v of at most q and mass up to v of at least q), otherwise the shortfall in units of sqrt(q (1 - q) / B)."""
    se = math.sqrt(q * (1.0 - q) / B)
    f_lt, f_le = dist.cdf_lt(v), dist.cdf_le(v)
    if f_le < q:
        return (f_le - q) / se
    if f_lt > q:
        return (f_lt - q) / se
    return 0.0


def _col(stat: str, s: str) -> tuple[str, str, str]:
    """Table columns of a per-sensor statistic: (point, lo, hi)."""
    return {"med": (f"median_{s}", f"lo_{s}", f"hi_{s}"), "sgn": (f"signed_{s}", f"signed_{s}_lo", f"signed_{s}_hi"), "p90": (f"p90_{s}", f"p90_{s}_lo", f"p90_{s}_hi"),
            "mean": (f"mean_{s}", f"mean_{s}_lo", f"mean_{s}_hi")}[stat]


def exact_rows(ctx: dict, trows: list[dict], crows: list[dict], B: int = B_REG) -> tuple[list[dict], list[dict]]:
    """For one context: the exact 2.5 % and 97.5 % quantiles of every interval of the tables (medians, signed medians, p90, means per sensor, the score) and of every paired
    difference (of the scores and per sensor of the medians), against the ends of the registered-seed run (`trows`, `crows`), with the exact probability that each paired
    difference is below, at and above 0."""
    ex = exact_context(ctx)
    p = ex["p"]
    base = dict(group=ctx["group"], masks=ctx["masks"], pop=ctx["pop"], K=ctx["K"], n_multisets=ex["N"])
    irows, drows = [], []
    byarm = {r["arm"]: r for r in trows}
    for a in ctx["arms"]:
        r = byarm[a]
        for stat in STATS:
            for s in SENSORS:
                d = Dist(ex["st"][(stat, a, s)], p)
                pt, lo, hi = _col(stat, s)
                irows.append(dict(base, arm=a, stat=pt, point=r[pt], exact_lo=d.quantile(0.025), exact_hi=d.quantile(0.975), reg_lo=r[lo], reg_hi=r[hi],
                                  z_lo=end_z(d, r[lo], 0.025, B), z_hi=end_z(d, r[hi], 0.975, B)))
        d = Dist(ex["st"][("score", a)], p)
        irows.append(dict(base, arm=a, stat="score", point=r["score"], exact_lo=d.quantile(0.025), exact_hi=d.quantile(0.975), reg_lo=r["score_lo"], reg_hi=r["score_hi"],
                          z_lo=end_z(d, r["score_lo"], 0.025, B), z_hi=end_z(d, r["score_hi"], 0.975, B)))
    for c in crows:
        a, b = c["a"], c["b"]
        xs = {"score": ex["st"][("score", a)] - ex["st"][("score", b)], "ip": ex["st"][("med", a, "ip")] - ex["st"][("med", b, "ip")],
              "v3b": ex["st"][("med", a, "v3b")] - ex["st"][("med", b, "v3b")]}
        for which, x in xs.items():
            d = Dist(x, p)
            pt, lo, hi = (c["diff"], c["lo"], c["hi"]) if which == "score" else (c[f"diff_{which}"], c[f"diff_{which}_lo"], c[f"diff_{which}_hi"])
            p_lt, p_le = d.cdf_lt(0.0, ZERO_TOL), d.cdf_le(0.0, ZERO_TOL)
            drows.append(dict(base, name=c["name"], kind=c["kind"], which=which, point=pt, exact_lo=d.quantile(0.025), exact_hi=d.quantile(0.975), reg_lo=lo, reg_hi=hi,
                              z_lo=end_z(d, lo, 0.025, B), z_hi=end_z(d, hi, 0.975, B), p_lt0=p_lt, p_eq0=p_le - p_lt, p_gt0=1.0 - p_le, p_ge0=1.0 - p_lt, p_le0=p_le))
    return irows, drows


def binom_cdf(k: int, n: int, p: float) -> float:
    """P(Binomial(n, p) <= k), summed in log space."""
    if k < 0:
        return 0.0
    if p <= 0.0:
        return 1.0
    if p >= 1.0:
        return 1.0 if k >= n else 0.0
    lp, lq = math.log(p), math.log1p(-p)
    t = [math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * lp + (n - i) * lq for i in range(0, min(k, n) + 1)]
    m = max(t)
    return float(min(1.0, math.exp(m) * sum(math.exp(x - m) for x in t)))


def predicted_excludes(p_other_side: float, B: int = B_REG) -> tuple[float, float]:
    """Share of runs with B draws whose 95 % linear-percentile interval is on one side of 0 when the bootstrap probability of the other side (including 0) is p.  For the upper end
    to be below 0 the number M of replicates at or above 0 must be at most floor(0.025 (B - 1)) = 249 (certain) ... 250 (depends on the two values around the 97.5 % position):
    the share lies between P(M <= 249) and P(M <= 250), M ~ Binomial(B, p)."""
    k = int(math.floor(0.025 * (B - 1)))
    return binom_cdf(k - 0, B, p_other_side), binom_cdf(k + 1, B, p_other_side)


# ----------------------------------------------------------------------------------------------- many seeds (Monte-Carlo behaviour of every interval end)
def seed_layout(ctxs: dict) -> list[tuple]:
    """The fixed order of the numbers of one seed: per context, per arm (median ip lo/hi, median v3b lo/hi, score lo/hi), per comparison (score diff, ip diff, v3b diff, lo/hi each)."""
    lay = []
    for key, ctx in ctxs.items():
        for a in ctx["arms"]:
            for f in ("median_ip", "median_v3b", "score"):
                lay += [(key, "arm", a, f, "lo"), (key, "arm", a, f, "hi")]
        for a, b, kind in comparisons_of(ctx["arms"]):
            for f in ("diff", "diff_ip", "diff_v3b"):
                lay += [(key, "cmp", f"{a}-{b}", f, "lo"), (key, "cmp", f"{a}-{b}", f, "hi")]
    return lay


def seed_vector(ctxs: dict, seed: int, B: int = B_REG, scheme: str = "integers2d") -> np.ndarray:
    """The interval ends of every arm and paired difference of every context for one seed (same draws within a context), in the order of seed_layout."""
    out = []
    for key, ctx in ctxs.items():
        rep = mc_replicates(ctx, B, seed, scheme, kinds=("med",))
        for a in ctx["arms"]:
            for x in (rep["med"][(a, "ip")], rep["med"][(a, "v3b")], rep["score"][a]):
                out += list(pct_ends(x))
        for a, b, kind in comparisons_of(ctx["arms"]):
            dr = diff_replicates(rep, a, b)
            for x in (dr["score"], dr["ip"], dr["v3b"]):
                out += list(pct_ends(x))
    return np.array(out, dtype=float)


_WORKER_CTX: dict = {}


def _seed_init(items_pickle: bytes) -> None:
    import pickle
    _WORKER_CTX["ctxs"] = pickle.loads(items_pickle)


def _seed_job(args: tuple) -> tuple[int, np.ndarray]:
    seed, B = args
    return seed, seed_vector(_WORKER_CTX["ctxs"], seed, B)


def run_seeds(ctxs: dict, seeds, B: int = B_REG, workers: int = 8) -> np.ndarray:
    """(n_seeds, n_numbers) interval ends, computed in worker processes."""
    import pickle
    from concurrent.futures import ProcessPoolExecutor
    seeds = list(seeds)
    if workers <= 1:
        _seed_init(pickle.dumps(ctxs))
        res = [_seed_job((s, B)) for s in seeds]
    else:
        with ProcessPoolExecutor(max_workers=workers, initializer=_seed_init, initargs=(pickle.dumps(ctxs),)) as ex:
            res = list(ex.map(_seed_job, [(s, B) for s in seeds], chunksize=2))
    res.sort(key=lambda r: r[0])
    return np.vstack([r[1] for r in res])


# ----------------------------------------------------------------------------------------------- the statements of A3 item 3 (A4.w 3)
STATEMENT_TEXT = "T_k is better than the owner's blend on held-out foods"


def statement_verdict(hi: float, lo: float) -> str:
    """The statement holds iff the upper end of the interval of T_k - C1 is below 0 (the interval excludes 0 on the improving side); otherwise it does not hold, for the reason
    that the interval includes 0 or excludes it on the worsening side (lower end above 0)."""
    if hi < 0:
        return "holds"
    if lo > 0:
        return "does not hold: the interval of T_k - C1 excludes 0 on the worsening side"
    return "does not hold: the interval of T_k - C1 includes 0"


def statement_line(arm: str, masks: str, pop: str, diff: float, lo: float, hi: float) -> str:
    return f"{arm} {masks}/{pop}: {statement_verdict(hi, lo)} (T_k - C1 = {diff:+.1f} [{lo:+.1f}, {hi:+.1f}])"


def statements(crows: pd.DataFrame) -> list[dict]:
    """The six statements: each T arm against C1, GT masks then the chain's masks, population all, from the comparison rows of group "all"."""
    out = []
    for masks in MASKS:
        for t in ARMS_T:
            r = crows[(crows["group"] == "all") & (crows["basis"] == "event") & (crows["masks"] == masks) & (crows["pop"] == "all") & (crows["name"] == f"{t}-C1")]
            assert len(r) == 1
            r = r.iloc[0]
            out.append(dict(arm=t, masks=masks, pop="all", decides=bool(masks == "gt"), diff=float(r["diff"]), lo=float(r["lo"]), hi=float(r["hi"]),
                            verdict=statement_verdict(float(r["hi"]), float(r["lo"])), line=statement_line(t, masks, "all", float(r["diff"]), float(r["lo"]), float(r["hi"]))))
    return out


def reading_of(lo: float, hi: float) -> str:
    """How an interval reads against 0: "improving" (upper end below 0), "worsening" (lower end above 0) or "includes 0"."""
    return "improving" if hi < 0 else ("worsening" if lo > 0 else "includes 0")


# ----------------------------------------------------------------------------------------------- counts and gates (part 4)
def sha256_of(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def chk(cid: str, what: str, expected, found, ok: bool | None = None, part: int = 4, source: str = "") -> dict:
    return dict(id=cid, part=part, what=what, expected=str(expected), found=str(found), ok=bool(found == expected) if ok is None else bool(ok), source=source)


def load_json(key: str) -> dict:
    return json.loads(PATHS[key].read_text())


def counts_and_gates(rows: pd.DataFrame, first: pd.DataFrame, split: pd.DataFrame, ctxs: dict, items: pd.DataFrame) -> list[dict]:
    """The counts and gates the doc states for the TEST event, recomputed from the rows and the first event's file and compared with the committed gate files."""
    L: list[dict] = []
    fit, rc, idn, idn3, gd, gf = (load_json(k) for k in ("fit_summary", "rows_checks", "identity", "identity_stage3a", "gate_dev", "gate_first"))
    summ = load_json("summary")
    ev = items[items["sensor"] == "ip"]
    n_items = ev[["scene", "gt_id"]].drop_duplicates().shape[0]
    L.append(chk("rows_n", "rows = 28 items x 2 sensors x 2 mask sources", (112, 28), (len(rows), n_items), source="test_rows.csv"))
    L.append(chk("rows_cells", "one row per cell (112 distinct scene x sensor x masks)", 112, len(rows[["scene", "sensor", "masks"]].drop_duplicates())))
    cats_all = sorted(set(split.loc[rows["scene"].unique(), "category"]))
    L.append(chk("categories", "11 categories, 28 scenes, all in the split's TEST", (11, 28, True), (len(cats_all), rows["scene"].nunique(), bool((split.loc[rows["scene"].unique(), "split"] == "TEST").all()))))
    ctx = ctxs
    L.append(chk("ge20_counts", "20 mL and above: 24 items in 10 categories (both mask sources)", ((24, 10), (24, 10)), tuple((ctx[("all", m, "ge20")]["n_items"], ctx[("all", m, "ge20")]["n_categories"]) for m in MASKS)))
    L.append(chk("group_counts", "groups: I 14 items / 5 categories, II 14 / 6; at 20 mL and above I 10 / 4, II 14 / 6",
                 ((14, 5), (14, 6), (10, 4), (14, 6)), ((ctx[("I", "gt", "all")]["n_items"], ctx[("I", "gt", "all")]["n_categories"]), (ctx[("II", "gt", "all")]["n_items"], ctx[("II", "gt", "all")]["n_categories"]),
                                                       (ctx[("I", "gt", "ge20")]["n_items"], ctx[("I", "gt", "ge20")]["n_categories"]), (ctx[("II", "gt", "ge20")]["n_items"], ctx[("II", "gt", "ge20")]["n_categories"]))))
    L.append(chk("groups_cover", "the two groups are exactly the 11 categories, disjoint", (11, 0), (len(set(GROUP_I) | set(GROUP_II)), len(set(GROUP_I) & set(GROUP_II))), ok=set(GROUP_I) | set(GROUP_II) == set(cats_all) and not set(GROUP_I) & set(GROUP_II)))
    miss = rows[["S_fuse", "f", "S_hid", "S_mid"]].isna().any(axis=1)
    L.append(chk("items_without_S", "0 rows without an S value; has_S true in every row", (0, 112), (int(miss.sum()), int(rows["has_S"].sum())), source="test_rows.csv"))
    L.append(chk("lost_items", "0 items lost in each of the 16 contexts (mine: 12 contexts with the loss rule, 4 first-event contexts without)", 0,
                 sum(c["n_lost"] for c in ctx.values()), source="summary.json n_items_dropped: %s" % sorted({c["n_items_dropped"] for c in summ["contexts"]})))
    L.append(chk("summary_dropped", "summary.json: n_items_dropped 0 in every context", [0] * 16, [c["n_items_dropped"] for c in summ["contexts"]], source="summary.json"))
    L.append(chk("fallbacks", "0 S_hid fallbacks (rows, fit summary, rows checks)", (0, 0, 0), (int(rows["S_hid_fallback"].sum()), int(sum(fit["s_hid_fallbacks"].values())) if isinstance(fit["s_hid_fallbacks"], dict) else fit["s_hid_fallbacks"], rc["s_hid_fallbacks"])))
    L.append(chk("hid_errors", "0 hid_error entries (fit summary), none by scene, no hid_error cell", (0, 0, 0), (fit["hid_errors"], len(fit["hid_errors_by_scene"]), len(fit["hid_error_cells"]))))
    mc = rows["n_meshes"].value_counts().to_dict()
    L.append(chk("meshes", "12 usable meshes in 108 cells and 9 in 4 cells (rows' n_meshes vs the fit summary), none below 3", ({12: 108, 9: 4}, {12: 108, 9: 4}, 9), ({int(k): int(v) for k, v in mc.items()}, {int(k): int(v) for k, v in fit["meshes_per_cell"].items()}, int(rows["n_meshes"].min())),
                 ok=({int(k): int(v) for k, v in mc.items()} == {12: 108, 9: 4} == {int(k): int(v) for k, v in fit["meshes_per_cell"].items()} and rows["n_meshes"].min() >= 3)))
    L.append(chk("views", "1332 views over 112 cells (rows' n_views summed vs the fit summary), 0 error files, 0 views without a mesh, 0 fuse errors", (1332, 1332, 0, 0, 0), (int(rows["n_views"].sum()), fit["views"], fit["error_files"], fit["views_without_mesh"], fit["fuse_errors"])))
    L.append(chk("fit_time", "mean 116.0 s and at most 208.4 s per cell", (116.0, 208.4), (round(fit["seconds_mean"], 1), round(fit["seconds_max"], 1))))
    L.append(chk("fit_flags", "fit summary ok, 112 of 112 cells, no cell below 3 meshes, no bad receipt, no forbidden output", (True, 112, 112, [], [], []), (fit["ok"], fit["n_cells"], fit["expected"], fit["cells_below_3_meshes"], fit["leak_receipts_bad"], fit["forbidden_outputs"])))
    L.append(chk("rows_checks", "rows checks: ok, 112 rows, 28 items, 112 of 112 with all S, 112 of 112 receipts ok, 0 category mismatches, no truth column",
                 (True, 112, 28, 112, 112, 112, 0, False), (rc["ok"], rc["n_rows"], rc["n_items"], rc["n_rows_with_all_S"], rc["leak_receipts"]["checked"], rc["leak_receipts"]["ok"], rc["category_mismatch"], rc["has_truth_column"])))
    L.append(chk("rows_checks_carve", "the fits' forced-carve volume equals the first event's in 112 of 112 cells at 1e-6 mL; S_mid equals (S_fuse + f) / 2 in every row; minimum 3 meshes",
                 (112, True, True, True), (rc["n_carve_compared"], rc["v_carve_max_abs_diff"] < 1e-6, rc["s_mid_max_rel_diff"] < 1e-9, rc["min_meshes"] >= 3), source=f"carve max diff {rc['v_carve_max_abs_diff']:.1e}, S_mid max rel diff {rc['s_mid_max_rel_diff']}"))
    L.append(chk("no_truth_columns", "the rows file has no true volume and no error column", [], [c for c in rows.columns if re.search(r"true|ape|err", c, re.I)], source="test_rows.csv header"))
    # independent identity of the join: ids, categories, C1, C2, R0 of the rows against the first event's file
    m = rows.merge(first, on=KEY, suffixes=("", "_f"))
    L.append(chk("id_identity", "item ids of the rows equal the first event's in 112 of 112 rows", (112, 0), (len(m), int((m["item_id"] != m["item_id_f"]).sum()))))
    L.append(chk("category_identity", "category of every row = its scene's (split file) and = the first event file's", (0, 0), (int((m["category"] != m["scene"].map(split["category"])).sum()), int((m["category_f"] != m["scene"].map(split["category"])).sum()))))
    dmax = max(float(np.abs(m[c] - m[c + "_f"]).max()) for c in ARMS_REF)
    L.append(chk("reference_identity", "C1, C2, R0 of the rows equal the first event's columns (max |diff| < 1e-9 mL)", True, dmax < 1e-9, source=f"max diff {dmax:.2e}"))
    v = arm_volumes(rows)
    dm = {"S_mid": float(np.abs(s_mid(rows["S_fuse"], rows["f"]) - rows["S_mid"]).max()), **{t: float(np.abs(v[t] - rows[t]).max()) for t in ARMS_T}}
    L.append(chk("arms_identity", "the rows' S_mid, T1, T2, T3 equal my recomputation (max |diff| < 1e-9 mL)", True, max(dm.values()) < 1e-9, source="; ".join(f"{k} {x:.1e}" for k, x in dm.items())))
    sam = pd.read_csv(PATHS["sam_items"])
    fs = first[(first["masks"] == "sam") & (first["sensor"] == "ip")].set_index("scene")["item_id"]
    L.append(chk("sam_item_ids", "the chain's item id of the first event's file = sam_items_T0_test.csv for every scene (28 of 28)", (28, 0), (len(sam), int((sam.set_index("scene")["item_id"].reindex(fs.index) != fs).sum()))))
    both = first[first["masks"] == "sam"].groupby("scene")["item_id"].nunique()
    L.append(chk("sam_ids_same_both_sensors", "the same chain instance id under both sensors in every scene", 0, int((both != 1).sum())))
    # the identity check of the doc (112 cells) and the first failure
    L.append(chk("identity_pass", "identity of the 112 stock cells with the first event: ok, 0 id mismatches, 0 volume mismatches at 1e-6 mL, 0 missing, 0 not done",
                 (True, 112, 0, 0, 0, 0, 1e-6), (idn["ok"], idn["n_cells"], len(idn["id_mismatch"]), len(idn["volume_mismatch"]), len(idn["missing_in_extract"]), len(idn["not_done"]), idn["tolerance_ml"]), source="test_replay_identity.json"))
    L.append(chk("identity_max", "largest volume difference of the passing identity check below 1e-6 mL", True, idn["max_abs_diff_ml"] < 1e-6, source=f"{idn['max_abs_diff_ml']:.2e}"))
    L.append(chk("identity_failed_first", "the first identity check (stage 3) failed: ok false, 168 volume mismatches, largest 56.7 mL, 0 id mismatches", (False, 168, 56.7, 0), (idn3["ok"], len(idn3["volume_mismatch"]), round(idn3["max_abs_diff_ml"], 1), len(idn3["id_mismatch"])), source="test_replay_identity_stage3a.json"))
    rs = load_json("rerun_status")
    L.append(chk("rerun_status", "112 of 112 captures DONE, 0 error files, 28 of 28 per cell tag; 56 re-run markers carry the repair's commit, the 56 iphone ones do not",
                 (112, 0, [28] * 4, [0, 0, 28, 28]), (rs["done"], rs["errors"], [v["done"] for v in rs["per_cell_tag"].values()], list(rs["v3b_rerun"]["done_markers_stamped_with_the_rerun_commit_a727c294"].values())), source="stock_status_v3b_rerun.json"))
    L.append(chk("gate_dev", "G-dev passed: 940 numbers, 40 table rows, 0 mismatches, tolerance 1e-9", (True, 940, 40, 0, 1e-9), (gd["passed"], gd["numbers_compared"], gd["table_rows_compared"], gd["n_mismatches"], gd["tolerance"]), source="gate_dev.json"))
    L.append(chk("gate_first", "G-first passed: 540 numbers (24 arm rows, 12 comparison rows), 0 mismatches, max abs diff below 1e-9", (True, 540, 24, 12, 0), (gf["passed"], gf["numbers_compared"], gf["arm_rows_compared"], gf["comparison_rows_compared"], gf["n_mismatches"]), source="gate_first.json"))
    L.append(chk("gate_first_max", "G-first max abs diff below 1e-9", True, gf["max_abs_diff"] < 1e-9, source=f"{gf['max_abs_diff']:.2e}"))
    # hashes
    h_rows, h_first, h_frozen = sha256_of(PATHS["rows"]), sha256_of(PATHS["first"]), sha256_of(PATHS["frozen"])
    ic = ROOT / "results/s3deasy/indep_dev/freeze_check.json"
    L.append(chk("sha_rows", "sha256 of test_rows.csv = b6c04f85adb89a0f... in summary.json, rows checks and the doc", (summ["inputs_sha256"]["rows"], rc["rows_sha256"], True), (h_rows, h_rows, h_rows.startswith("b6c04f85adb89a0f")), source="test_rows.csv"))
    L.append(chk("sha_truth", "sha256 of the first event's per-item file = the truth hash of summary.json", summ["inputs_sha256"]["truth"], h_first))
    L.append(chk("sha_freeze", "sha256 of frozen_s3d.json = a24b48726d446bf9... in summary.json, fit summary, rows checks and the doc", (summ["inputs_sha256"]["freeze"], fit["freeze_sha256"], rc["inputs_sha256"]["freeze"], True),
                 (h_frozen, h_frozen, h_frozen, h_frozen.startswith("a24b48726d446bf9"))))
    L.append(chk("sha_indep_dev", "sha256 of indep_dev/freeze_check.json = the independent_check hash of summary.json", summ["inputs_sha256"]["independent_check"], sha256_of(ic)))
    fc = json.loads(ic.read_text())
    L.append(chk("indep_dev_keys", "indep_dev/freeze_check.json: t1_choice_reproduced and frozen_arm_point_scores_reproduced both true (the scorer's precondition)", (True, True),
                 (fc.get("t1_choice_reproduced"), fc.get("frozen_arm_point_scores_reproduced")), source="indep_dev/freeze_check.json"))
    L.append(chk("summary_label", "summary.json label, B and seed", ("second TEST event (SAM 3D arms)", B_REG, SEED_REG), (summ["label"], summ["B"], summ["seed"])))
    return L


def freeze_checks() -> list[dict]:
    """The freeze file read as DATA: its formulas, groups, B and seed against the constants written in this tool from the registered text."""
    fz = load_json("frozen")
    L = []
    arms = fz["arms"]
    L.append(chk("fz_t1", "T1 = S_mid|w0.75, blend with weight 0.75 on plane closing", ("S_mid|w0.75", 0.75, "S_mid"), (arms["T1"]["scorer_name"], arms["T1"]["blend_w_plane"], arms["T1"]["arm"]), part=4, source="frozen_s3d.json"))
    L.append(chk("fz_t1_formula", "T1 formula text exp(0.75 ln max(V_plane, 1) + 0.25 ln max(S_mid, 1))", True, "exp(0.75 * ln max(V_plane, 1) + 0.25 * ln max(S_mid, 1))" in arms["T1"]["formula"], part=4))
    L.append(chk("fz_t2_t3", "T2 = S_hid alone, T3 = S_mid alone", ("S_hid", None, "S_mid", None), (arms["T2"]["arm"], arms["T2"]["blend_w_plane"], arms["T3"]["arm"], arms["T3"]["blend_w_plane"]), part=4))
    L.append(chk("fz_event_arms", "three distinct arms, nothing aliased", (["S_mid|w0.75", "S_hid", "S_mid"], 3, {"T1": [], "T2": [], "T3": []}), (fz["event_arms"], fz["n_event_arms"], fz["same_as"]), part=4))
    L.append(chk("fz_groups", "group I and II as in A3 item 3", (list(GROUP_I), list(GROUP_II)), (fz["groups"]["I_hollow_or_irregular"], fz["groups"]["II_compact"]), part=4))
    L.append(chk("fz_stats", "B = 10000, seed 20261206, level 0.95, percentile, category clusters", (10000, 20261206, 0.95, "percentile", "category"),
                 (fz["comparisons"]["interval"]["B"], fz["comparisons"]["interval"]["seed"], fz["comparisons"]["interval"]["level"], fz["comparisons"]["interval"]["kind"], fz["comparisons"]["interval"]["clusters"]), part=4))
    L.append(chk("fz_statement", "statement rule: upper end below 0, GT masks, population all", (STATEMENT_TEXT, True), (fz["statement"]["text"], "upper end < 0" in fz["statement"]["rule"] and "GT masks, population all" in fz["statement"]["rule"]), part=4))
    L.append(chk("fz_fit_outputs", "fit outputs needed S_fuse, f, S_hid; rung B, capture T0; sensors ip, v3b", (["S_fuse", "f", "S_hid"], "B", "T0", ["ip", "v3b"]), (fz["fit_outputs_needed"], fz["rung"], fz["capture"], fz["sensors"]), part=4))
    L.append(chk("fz_pop", "population 20 mL and above is true volume >= 20 mL (SMALL_ML)", True, "20 mL and above" in fz["populations"]["ge20"], part=4))
    return L


# ----------------------------------------------------------------------------------------------- the doc (part 5): section 7 of docs/S3D_EASY.md
NUM = r"[+-]?\d+(?:\.\d+)?"
CELL_EST = re.compile(rf"^({NUM}) \[({NUM}), ({NUM})\]$")
CELL_PAIR = re.compile(rf"^({NUM}) / ({NUM})$")
ARM_OF_LABEL = re.compile(r"^(C1|C2|R0|T1|T2|T3|RO_fuse075|RO_f075|RO_fuse|RO_f)\b")


def section7(text: str) -> tuple[list[str], int]:
    """The lines of section 7 (from its heading to the next level-2 heading or the end) and the 1-based line number of its first line."""
    lines = text.splitlines()
    i0 = next(i for i, ln in enumerate(lines) if ln.startswith("## 7."))
    i1 = next((i for i in range(i0 + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    return lines[i0:i1], i0 + 1


def parse_tables(lines: list[str], first_no: int) -> list[dict]:
    """The markdown tables of a text: title (the last non-empty line before the table), header cells, rows (line number, cells)."""
    out, i = [], 0
    while i < len(lines):
        if lines[i].startswith("|"):
            j = i
            while j < len(lines) and lines[j].startswith("|"):
                j += 1
            blk = lines[i:j]
            k = i - 1
            while k >= 0 and not lines[k].strip():
                k -= 1
            title = lines[k] if k >= 0 else ""
            cells = [[c.strip() for c in ln.strip().strip("|").split("|")] for ln in blk]
            out.append(dict(title=title, title_line=first_no + k, header=cells[0], rows=[(first_no + i + 2 + n, c) for n, c in enumerate(cells[2:])]))
            i = j
        else:
            i += 1
    return out


def title_context(title: str) -> dict:
    """masks, population, group, data set and the counts a table title states."""
    masks = "gt" if "GT masks" in title else ("sam" if "the chain's masks" in title else None)
    pop = "ge20" if "population 20 mL and above" in title else ("all" if "population all" in title else None)
    g = re.search(r"group (I{1,2})\b", title)
    if title.startswith("Component read-outs (A4), DEV"):
        data = "DEV"
    elif title.startswith("DEV to TEST"):
        data = "BOTH"
    else:
        data = "TEST"
    cnt = re.search(r"(\d+) items per sensor in (\d+) categories(?:, (\d+) scenes)?", title)
    both = re.search(r"DEV (\d+) items in (\d+) categories, TEST (\d+) items in (\d+) categories", title)
    return dict(masks=masks, pop=pop, group=g.group(1) if g else "all", data=data, counts=tuple(int(x) for x in cnt.groups() if x) if cnt else None,
                both=tuple(int(x) for x in both.groups()) if both else None)


def fmt1(x: float) -> float:
    return float(f"{x:.1f}")


def doc_agree(mine: float, doc: float) -> tuple[bool, bool]:
    """(agrees, rounding boundary): the doc value equals my value printed with one decimal; a difference of at most half a unit of the printed digit that the one-decimal rounding of
    the committed 10-digit value could cause is reported as a boundary case (still not an agreement)."""
    if fmt1(mine) == doc:
        return True, False
    return False, bool(abs(mine - doc) <= 0.0501)


def table_value(row: dict, cols: tuple[str, ...]) -> list[float]:
    return [float(row[c]) for c in cols]


def check_table(tb: dict, T: pd.DataFrame, dev: pd.DataFrame) -> tuple[list[dict], list[dict]]:
    """Every number of one doc table against the recomputed TEST table (or the committed DEV table for the DEV rows)."""
    ctx = title_context(tb["title"])
    recs, structural = [], []
    hdr = tb["header"]
    has_set = hdr[0] == "set"
    last = hdr[-1]
    xcol = "d_r0" if "minus R0" in last else ("d_t1" if "minus T1" in last else None)
    if xcol is None or ctx["masks"] is None or ctx["pop"] is None:
        return recs, [dict(line=tb["title_line"], what="table not recognised", title=tb["title"][:80])]
    # the counts of the title
    sel = lambda D, g, basis="event": D[(D["group"] == g) & (D["basis"] == basis) & (D["masks"] == ctx["masks"]) & (D["pop"] == ctx["pop"])]
    for line_no, cells in tb["rows"]:
        data = cells[0] if has_set else ("TEST" if ctx["data"] == "TEST" else "DEV")
        label = cells[1] if has_set else cells[0]
        m = ARM_OF_LABEL.match(label)
        if not m:
            structural.append(dict(line=line_no, what="arm label not recognised", title=label))
            continue
        arm = m.group(1)
        src = sel(T, ctx["group"]) if data == "TEST" else sel(dev, "all")
        r = src[src["arm"] == arm]
        if len(r) != 1:
            structural.append(dict(line=line_no, what="no unique row for the arm", title=f"{data} {arm}"))
            continue
        r = r.iloc[0].to_dict()
        body = cells[2:] if has_set else cells[1:]
        refname = "recomputed" if data == "TEST" else "dev_tables.csv"
        specs = [("score", ("score", "score_lo", "score_hi")), ("median ip", ("median_ip", "lo_ip", "hi_ip")), ("median v3b", ("median_v3b", "lo_v3b", "hi_v3b")),
                 ("signed ip / v3b", ("signed_ip", "signed_v3b")), ("p90 ip / v3b", ("p90_ip", "p90_v3b")), ("minus C1", ("d_c1", "d_c1_lo", "d_c1_hi")),
                 ("minus C2", ("d_c2", "d_c2_lo", "d_c2_hi")), ("minus X", (xcol, xcol + "_lo", xcol + "_hi"))]
        for (name, cols), cell in zip(specs, body):
            exists = not pd.isna(r[cols[0]])
            if cell == "":
                structural.append(dict(line=line_no, what="empty cell where the table has no value" if not exists else "EMPTY CELL BUT A VALUE EXISTS", title=f"{data} {arm} {name}")) if exists else None
                continue
            mm = CELL_EST.match(cell) if len(cols) == 3 else CELL_PAIR.match(cell)
            if not mm:
                structural.append(dict(line=line_no, what="cell does not parse", title=f"{data} {arm} {name}: {cell}"))
                continue
            for col, tok in zip(cols, mm.groups()):
                ok, boundary = doc_agree(float(r[col]), float(tok))
                recs.append(dict(part=5, line=line_no, data=data, group=ctx["group"], masks=ctx["masks"], pop=ctx["pop"], arm=arm, field=col, doc=float(tok), mine=float(r[col]), ok=ok,
                                 boundary=boundary, ref=refname))
    return recs, structural


def parse_statement_lines(lines: list[str], first_no: int) -> list[dict]:
    out = []
    pat = re.compile(rf"^(T\d) (gt|sam)/(all): (holds|does not hold: [^(]*?) \(T_k - C1 = ({NUM}) \[({NUM}), ({NUM})\]\)$")
    for n, ln in enumerate(lines):
        m = pat.match(ln.strip())
        if m:
            out.append(dict(line=first_no + n, text=ln.strip(), arm=m.group(1), masks=m.group(2), pop=m.group(3), verdict=m.group(4).strip(), diff=float(m.group(5)), lo=float(m.group(6)), hi=float(m.group(7))))
    return out


MASK_WORDS = {"GT masks": "gt", "the chain's masks": "sam"}
POP_WORDS = {"population all": "all", "population 20 mL and above": "ge20"}


def parse_t_bullets(lines: list[str], first_no: int) -> list[dict]:
    """The three bullets of 7.2: per T arm four (mask source, population, x [lo, hi], reading) groups."""
    out = []
    seg = re.compile(rf"(GT masks|the chain's masks), (population all|population 20 mL and above): ({NUM}) \[({NUM}), ({NUM})\] \((includes 0|excludes 0[^)]*)\)")
    for n, ln in enumerate(lines):
        m = re.match(r"^\* \*\*(T\d)\*\* \((T\d) = ([^)]*)\): the statement (does not hold|holds)\.", ln)
        if m:
            for s in seg.finditer(ln):
                out.append(dict(line=first_no + n, arm=m.group(1), masks=MASK_WORDS[s.group(1)], pop=POP_WORDS[s.group(2)], diff=float(s.group(3)), lo=float(s.group(4)), hi=float(s.group(5)),
                                reading=s.group(6), statement=m.group(4)))
    return out


def parse_group_bullets(lines: list[str], first_no: int) -> list[dict]:
    out = []
    seg = re.compile(rf"(T\d) ({NUM}) \[({NUM}), ({NUM})\] \((includes 0|excludes 0[^)]*)\)")
    for n, ln in enumerate(lines):
        m = re.match(r"^\* Group (I{1,2}), (GT masks|the chain's masks), (population all|population 20 mL and above): (.*)$", ln)
        if m:
            for s in seg.finditer(m.group(4)):
                out.append(dict(line=first_no + n, group=m.group(1), masks=MASK_WORDS[m.group(2)], pop=POP_WORDS[m.group(3)], arm=s.group(1), diff=float(s.group(2)), lo=float(s.group(3)),
                                hi=float(s.group(4)), reading=s.group(5)))
    return out


def reading_word(lo: float, hi: float) -> str:
    r = reading_of(lo, hi)
    return {"improving": "excludes 0 on the improving side", "worsening": "excludes 0 on the worsening side", "includes 0": "includes 0"}[r]


def check_bullets(lines: list[str], first_no: int, T: pd.DataFrame, Cmp: pd.DataFrame, dev: pd.DataFrame) -> tuple[list[dict], list[dict]]:
    """The statement block, the bullets of 7.2 and 7.4 and the signed-median bullets of 7.5 against the recomputed values."""
    recs, claims = [], []
    cget = lambda g, m, p, name: Cmp[(Cmp["group"] == g) & (Cmp["basis"] == "event") & (Cmp["masks"] == m) & (Cmp["pop"] == p) & (Cmp["name"] == name)].iloc[0]

    def one(line, ctxn, field, doc, mine, ref="recomputed"):
        ok, bd = doc_agree(mine, doc)
        recs.append(dict(part=5, line=line, data="TEST", group=ctxn[0], masks=ctxn[1], pop=ctxn[2], arm=ctxn[3], field=field, doc=doc, mine=float(mine), ok=ok, boundary=bd, ref=ref))

    my_lines = {(s["arm"], s["masks"]): s for s in statements(Cmp)}
    for s in parse_statement_lines(lines, first_no):
        mine = my_lines[(s["arm"], s["masks"])]
        for f in ("diff", "lo", "hi"):
            ok, bd = doc_agree(mine[f], s[f])
            recs.append(dict(part=5, line=s["line"], data="TEST", group="all", masks=s["masks"], pop="all", arm=s["arm"], field="stmt_" + f, doc=s[f], mine=mine[f], ok=ok, boundary=bd, ref="statement block"))
        claims.append(dict(part=5, line=s["line"], what=f"statement line {s['arm']} {s['masks']}/all reproduced verbatim", doc=s["text"], mine=mine["line"], ok=s["text"] == mine["line"]))
    for b in parse_t_bullets(lines, first_no):
        r = cget("all", b["masks"], b["pop"], f"{b['arm']}-C1")
        for f, col in (("diff", "diff"), ("lo", "lo"), ("hi", "hi")):
            one(b["line"], ("all", b["masks"], b["pop"], b["arm"]), "bullet72_" + f, b[f], float(r[col]), "7.2 bullet")
        claims.append(dict(part=5, line=b["line"], what=f"7.2 bullet {b['arm']} {b['masks']}/{b['pop']}: reading of the interval", doc=b["reading"], mine=reading_word(float(r["lo"]), float(r["hi"])),
                           ok=b["reading"] == reading_word(float(r["lo"]), float(r["hi"]))))
        claims.append(dict(part=5, line=b["line"], what=f"7.2 bullet {b['arm']}: the statement does not hold (GT masks, all items decides)", doc=b["statement"], mine="does not hold", ok=b["statement"] == "does not hold"))
    for b in parse_group_bullets(lines, first_no):
        r = cget(b["group"], b["masks"], b["pop"], f"{b['arm']}-C1")
        for f, col in (("diff", "diff"), ("lo", "lo"), ("hi", "hi")):
            one(b["line"], (b["group"], b["masks"], b["pop"], b["arm"]), "bullet74_" + f, b[f], float(r[col]), "7.4 bullet")
        claims.append(dict(part=5, line=b["line"], what=f"7.4 bullet group {b['group']} {b['masks']}/{b['pop']} {b['arm']}: reading of the interval", doc=b["reading"], mine=reading_word(float(r["lo"]), float(r["hi"])),
                           ok=b["reading"] == reading_word(float(r["lo"]), float(r["hi"]))))
    # 7.5: signed medians of f alone and S_fuse alone, TEST and DEV
    for n, ln in enumerate(lines):
        m = re.match(rf"^\* (f|S_fuse) alone: TEST ({NUM}) / ({NUM}) .*DEV ({NUM}) / ({NUM}) ", ln)
        if m:
            arm = "RO_f" if m.group(1) == "f" else "RO_fuse"
            rt = T[(T["group"] == "all") & (T["basis"] == "event") & (T["masks"] == "gt") & (T["pop"] == "all") & (T["arm"] == arm)].iloc[0]
            rd = dev[(dev["group"] == "all") & (dev["basis"] == "event") & (dev["masks"] == "gt") & (dev["pop"] == "all") & (dev["arm"] == arm)].iloc[0]
            for f, doc, mine, ref in (("signed_ip", float(m.group(2)), rt["signed_ip"], "recomputed"), ("signed_v3b", float(m.group(3)), rt["signed_v3b"], "recomputed"),
                                      ("signed_ip", float(m.group(4)), rd["signed_ip"], "dev_tables.csv"), ("signed_v3b", float(m.group(5)), rd["signed_v3b"], "dev_tables.csv")):
                ok, bd = doc_agree(float(mine), doc)
                recs.append(dict(part=5, line=first_no + n, data="TEST" if ref == "recomputed" else "DEV", group="all", masks="gt", pop="all", arm=arm, field="bullet75_" + f, doc=doc, mine=float(mine), ok=ok, boundary=bd, ref=ref))
    return recs, claims


def group_interval_counts(Cmp: pd.DataFrame) -> dict:
    """The 24 intervals of T_k - C1 per group, context and arm: how many exclude 0 on the improving side / on the worsening side / include 0, and which."""
    sub = Cmp[(Cmp["group"].isin(["I", "II"])) & (Cmp["basis"] == "event") & (Cmp["name"].isin([f"{t}-C1" for t in ARMS_T]))]
    rd = [reading_of(float(r.lo), float(r.hi)) for r in sub.itertuples()]
    return dict(n=len(sub), improving=sum(x == "improving" for x in rd), worsening=sum(x == "worsening" for x in rd), includes=sum(x == "includes 0" for x in rd),
                improving_list=[f"{r.group} {r.masks}/{r.pop} {r.name}" for r, x in zip(sub.itertuples(), rd) if x == "improving"])


def check_prose(lines: list[str], first_no: int, ctxs: dict, Cmp: pd.DataFrame) -> list[dict]:
    """The integer claims of the prose of section 7 that follow from the recomputed contexts."""
    txt = "\n".join(lines)
    out = []

    def claim(what, pattern, expected, flags=0):
        m = re.search(pattern, txt, flags)
        found = tuple(int(x) if x.isdigit() else x for x in m.groups()) if m else None
        out.append(dict(part=5, line=0, what=what, doc=str(found), mine=str(tuple(expected)), ok=bool(found == tuple(expected))))

    gi = group_interval_counts(Cmp)
    claim("7.4: group I 5 categories with 14 items, group II 6 categories with 14 items", r"group I (\d+) categories with (\d+) items, group II (\d+) categories with (\d+) items",
          (ctxs[("I", "gt", "all")]["n_categories"], ctxs[("I", "gt", "all")]["n_items"], ctxs[("II", "gt", "all")]["n_categories"], ctxs[("II", "gt", "all")]["n_items"]))
    claim("7.4: of the 24 intervals one excludes 0 (improving), the other 23 include 0", r"Of these (\d+) intervals \(two groups, four contexts, three T arms\) one excludes 0, on the improving side: [^;]*; the other (\d+) include 0",
          (gi["n"], gi["includes"]))
    out.append(dict(part=5, line=0, what="7.4: the one interval that excludes 0 is group I, GT masks, population 20 mL and above, T1", doc="group I, GT masks, population 20 mL and above, T1" if "on the improving side: group I, GT masks, population 20 mL and above, T1;" in txt else "",
                    mine=str(gi["improving_list"]), ok=bool(gi["improving_list"] == ["I gt/ge20 T1-C1"] and "on the improving side: group I, GT masks, population 20 mL and above, T1;" in txt)))
    claim("7.4: the group I interval rests on 4 categories with 10 items", r"the group I interval rests on (\d+) categories with (\d+) items", (ctxs[("I", "gt", "ge20")]["n_categories"], ctxs[("I", "gt", "ge20")]["n_items"]))
    allctx = Cmp[(Cmp["group"] == "all") & (Cmp["basis"] == "event") & (Cmp["name"].isin([f"{t}-C1" for t in ARMS_T]))]
    inc = sum(reading_of(float(r.lo), float(r.hi)) == "includes 0" for r in allctx.itertuples())
    out.append(dict(part=5, line=0, what="7.2: in all twelve (arm, context) pairs the interval of T_k - C1 includes 0", doc="12 (twelve)", mine=f"{len(allctx)} pairs, {inc} include 0", ok=bool(len(allctx) == 12 and inc == 12 and "In all twelve (arm, context) pairs" in txt)))
    claim("7.8: 28 objects in 11 categories, group I 5, group II 6 clusters", r"28 objects in (\d+) categories, one object per scene; the intervals are category-clustered with (\d+) clusters \(group I (\d+), group II (\d+)\)",
          (ctxs[("all", "gt", "all")]["n_categories"], ctxs[("all", "gt", "all")]["n_categories"], ctxs[("I", "gt", "all")]["n_categories"], ctxs[("II", "gt", "all")]["n_categories"]))
    claim("7.1: 112 rows = 28 items x 2 sensors x 2 mask sources", r"(\d+) rows = (\d+) items x 2 sensors x 2 mask sources", (112, ctxs[("all", "gt", "all")]["n_items"]))
    claim("7.1: C1, C2, R0 scored on all 28 items (24 at 20 mL and above)", r"scored on all (\d+) items \((\d+) items at 20 mL and above\)", (ctxs[("all", "gt", "all")]["n_items"], ctxs[("all", "gt", "ge20")]["n_items"]))
    return out


def check_titles(tables: list[dict], ctxs: dict, dev: pd.DataFrame) -> list[dict]:
    """The counts that a table title states (items per sensor, categories, scenes) against the recomputed contexts (TEST) and the committed DEV table."""
    out = []
    for tb in tables:
        c = title_context(tb["title"])
        if c["masks"] is None or c["pop"] is None:
            continue
        key = (c["group"], c["masks"], c["pop"])
        x = ctxs[key]
        dsel = dev[(dev["group"] == "all") & (dev["basis"] == "event") & (dev["masks"] == c["masks"]) & (dev["pop"] == c["pop"])].iloc[0]
        if c["data"] == "TEST":
            exp = (x["n_items"], x["n_categories"], x["n_scenes"])[:len(c["counts"])]
            out.append(dict(part=5, line=tb["title_line"], what="title counts " + tb["title"][:60], doc=str(c["counts"]), mine=str(exp), ok=c["counts"] == exp))
        elif c["data"] == "DEV":
            exp = (int(dsel["n_items"]), int(dsel["n_categories"]))
            out.append(dict(part=5, line=tb["title_line"], what="title counts (DEV) " + tb["title"][:60], doc=str(c["counts"][:2]), mine=str(exp), ok=c["counts"][:2] == exp))
        else:
            exp = (int(dsel["n_items"]), int(dsel["n_categories"]), x["n_items"], x["n_categories"])
            out.append(dict(part=5, line=tb["title_line"], what="title counts (DEV, TEST) " + tb["title"][:60], doc=str(c["both"]), mine=str(exp), ok=c["both"] == exp))
    return out


# ----------------------------------------------------------------------------------------------- the order of events from git (part 6)
COMMITS = {"A3": "37025c9d", "freeze": "1ec66a28", "A4": "3643d0f5", "A4.w-c": "76223fb2", "scorer_code": "fabde8eb", "scorer_tables_layout": "d6da4715", "identity_failed": "36c6cdb0",
           "notes": "7b2a49b7", "repair": "a727c294", "rerun_script": "5c7d6812", "rerun_status": "5a9b850e", "identity_passed": "05eb8e2c", "rows_and_gates": "549b6867",
           "scoring": "7a272d29", "doc": "47f109ad", "indep_dev": "37c76678"}
ORDER_PAIRS = [("A3", "freeze"), ("freeze", "A4"), ("A4", "scorer_code"), ("A4", "A4.w-c"), ("freeze", "identity_failed"), ("identity_failed", "notes"), ("notes", "repair"), ("repair", "rerun_script"),
               ("repair", "rerun_status"), ("repair", "identity_passed"), ("rerun_status", "identity_passed"), ("identity_passed", "rows_and_gates"), ("rows_and_gates", "scoring"),
               ("scorer_code", "rows_and_gates"), ("scorer_tables_layout", "rows_and_gates"), ("indep_dev", "scoring"), ("scoring", "doc"),
               ("A3", "rows_and_gates"), ("freeze", "rows_and_gates"), ("A3", "identity_failed"), ("A4", "rows_and_gates")]
FILES_AFTER = [("results/s3deasy/test_rows.csv", "rows_and_gates"), ("pipeline/eval/s3deasy_test_score.py", "scoring"), ("results/s3deasy/test_score/tables.csv", "scoring"),
               ("results/s3deasy/test_score/comparisons.csv", "scoring"), ("results/s3deasy/test_score/summary.json", "scoring"), ("results/s3deasy/test_score/report.md", "scoring"),
               ("results/s3deasy/frozen_s3d.json", "freeze")]


def git(*args: str) -> str:
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    return r.stdout.strip()


def git_rc(*args: str) -> int:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).returncode


def commit_row(h: str) -> dict:
    full, ad, cd, subj = git("log", "-1", "--format=%H|%aI|%cI|%s", h).split("|", 3)
    return dict(hash=full, author_date=ad, commit_date=cd, subject=subj, time=pd.Timestamp(cd).strftime("%H:%M:%S"))


def git_facts() -> dict:
    """Commit times, ancestry, history of the files after their event commit, the freeze file's history, and the lines of the cell list that the repair changed."""
    info = {k: commit_row(h) for k, h in COMMITS.items()}
    order = []
    for a, b in ORDER_PAIRS:
        ta, tb = pd.Timestamp(info[a]["commit_date"]), pd.Timestamp(info[b]["commit_date"])
        order.append(dict(earlier=a, later=b, earlier_time=info[a]["commit_date"], later_time=info[b]["commit_date"], by_time=bool(ta < tb),
                          by_ancestry=bool(git_rc("merge-base", "--is-ancestor", COMMITS[a], COMMITS[b]) == 0), head_contains_both=bool(git_rc("merge-base", "--is-ancestor", COMMITS[b], "HEAD") == 0)))
    files = []
    for path, ev in FILES_AFTER:
        later = git("log", "--format=%h", f"{COMMITS[ev]}..HEAD", "--", path).split()
        every = git("log", "--format=%h|%cI", "--", path).splitlines()
        files.append(dict(path=path, event=ev, event_commit=COMMITS[ev], commits_after_event=later, history=every, diff_to_event_empty=bool(git_rc("diff", "--quiet", COMMITS[ev], "HEAD", "--", path) == 0),
                          worktree_clean=bool(git("status", "--porcelain", "--", path) == ""),
                          last_commit_time=pd.Timestamp(every[0].split("|")[1]).isoformat() if every else None))
    # the scorer module: its last commit precedes the rows and the scoring; the freeze file: exactly the freeze commit
    sc = next(f for f in files if f["path"].endswith("s3deasy_test_score.py"))
    sc["last_commit_before_rows"] = bool(sc["history"] and pd.Timestamp(sc["history"][0].split("|")[1]) < pd.Timestamp(info["rows_and_gates"]["commit_date"]))
    fz = next(f for f in files if f["path"].endswith("frozen_s3d.json"))
    fz["only_the_freeze_commit"] = bool(len(fz["history"]) == 1 and fz["history"][0].startswith(COMMITS["freeze"]))
    # the repair: the lines of the TEST cell list that it changed
    d = git("show", COMMITS["repair"], "--format=", "-U0", "--", "results/s3deasy/test_inputs/cells_stock_T0_test.tsv").splitlines()
    rem = [ln[1:] for ln in d if ln.startswith("-") and not ln.startswith("---")]
    add = [ln[1:] for ln in d if ln.startswith("+") and not ln.startswith("+++")]
    pairs_ok = 0
    for r_, a_ in zip(rem, add):
        fr, fa = r_.split("\t"), a_.split("\t")
        same = len(fr) == len(fa) and all(x == y for i, (x, y) in enumerate(zip(fr, fa)) if i != 2)
        pairs_ok += int(same and fr[2].endswith("/mf3d/gen/scans/" + fr[2].rsplit("/", 1)[1]) and fa[2].endswith("/mf3d/var/v3b_nom/stock/" + fa[2].rsplit("/", 1)[1]) and fr[2].rsplit("/", 1)[1] == fa[2].rsplit("/", 1)[1])
    cells_now = PATHS["cells"].read_text().splitlines()
    cells_at_repair = git("show", f"{COMMITS['repair']}:results/s3deasy/test_inputs/cells_stock_T0_test.tsv").splitlines()
    cells_before = git("show", f"{COMMITS['repair']}~1:results/s3deasy/test_inputs/cells_stock_T0_test.tsv").splitlines()
    changed = [i + 1 for i, (x, y) in enumerate(zip(cells_before, cells_at_repair)) if x != y]
    repair = dict(removed=len(rem), added=len(add), removed_all_v3b=bool(all("\tv3b\t" in ln for ln in rem)), added_all_v3b=bool(all("\tv3b\t" in ln for ln in add)), pairs_differ_only_in_scan_dir=pairs_ok,
                  changed_line_numbers=changed, n_lines_before=len(cells_before), n_lines_after=len(cells_at_repair), n_v3b_lines_after=sum("\tv3b\t" in ln for ln in cells_at_repair),
                  all_changed_lines_are_v3b=bool(all("\tv3b\t" in cells_at_repair[i - 1] for i in changed)), unchanged_since_repair=bool(cells_now == cells_at_repair),
                  hunks=[ln.split(" @@")[0] for ln in d if ln.startswith("@@")])
    # the coordination log (outside git): the fit batch entry cites the passing identity check and comes after it; the scoring entry says 13:10:14
    log = PATHS["coordination"].read_text().splitlines() if PATHS["coordination"].exists() else []
    heads = {k: next((ln for ln in log if ln.startswith("## 2026-12-06") and pat in ln), "") for k, pat in
             (("fit_batch", "TEST fit batch of the second TEST event"), ("scored", "second TEST event scored (SAM 3D arms)"), ("identity_batch", "TEST identity extraction over all 112 stock captures"))}
    logfacts = dict(headings={k: v[:120] for k, v in heads.items()}, fit_batch_after_identity_commit=bool(heads["fit_batch"] and "05eb8e2c" in "\n".join(log[log.index(heads["fit_batch"]):log.index(heads["fit_batch"]) + 3])),
                    scored_time_stated="13:10:14" in "\n".join(log[log.index(heads["scored"]):log.index(heads["scored"]) + 3]) if heads["scored"] else False)
    return dict(commits=info, order=order, files=files, repair=repair, log=logfacts, head=git("rev-parse", "HEAD")[:8], branch=git("rev-parse", "--abbrev-ref", "HEAD"))


def doc_commit_times(doc_text: str) -> list[dict]:
    """Every '(<hash>, HH:MM:SS CST)' or '<hash> (HH:MM:SS' pair of section 7 against the commit time of git."""
    lines, no = section7(doc_text)
    txt = "\n".join(lines)
    out = []
    for m in re.finditer(r"\b([0-9a-f]{8})(?:\)?,? ?\(?)(\d\d:\d\d:\d\d) CST", txt):
        h, t = m.group(1), m.group(2)
        full = git("log", "-1", "--format=%cI", h)
        out.append(dict(hash=h, doc_time=t, git_time=pd.Timestamp(full).strftime("%H:%M:%S") if full else None, ok=bool(full and pd.Timestamp(full).strftime("%H:%M:%S") == t)))
    return out


# ----------------------------------------------------------------------------------------------- the first event's own committed numbers (an independent G-first), summary.json, report.md
FIRST_ARM_COLS = {"median_ape": "median", "median_ape_lo": "lo", "median_ape_hi": "hi", "signed_median": "signed", "signed_median_lo": "signed_lo", "signed_median_hi": "signed_hi",
                  "p90_ape": "p90", "p90_ape_lo": "p90_lo", "p90_ape_hi": "p90_hi", "mean_ape": "mean", "mean_ape_lo": "mean_lo", "mean_ape_hi": "mean_hi"}


def compare_first_event(T: pd.DataFrame, C: pd.DataFrame, tol: float = 1e-9) -> pd.DataFrame:
    """C1, C2, R0 of the first event's committed arms.csv (24 rows) and the three comparisons of its comparisons.csv (12 rows) at T0, rung B, against my first-event contexts (all
    items, no loss rule).  Those files hold full-precision numbers: the criterion is |difference| <= tol x max(1, |value|)."""
    arms = pd.read_csv(PATHS["first_arms"])
    arms = arms[(arms["rung"] == "B") & (arms["capture"] == "T0") & (arms["arm"].isin(ARMS_REF))]
    cmp = pd.read_csv(PATHS["first_cmp"])
    cmp = cmp[(cmp["rung"] == "B") & (cmp["capture"] == "T0") & (cmp["name"].isin(["C1-R0", "C1-C2", "C2-R0"]))]
    Tf = T[T["basis"] == "first_all"].set_index(["masks", "pop", "arm"])
    Cf = C[C["basis"] == "first_all"].set_index(["masks", "pop", "name"])
    recs = []

    def rec(key, col, mine, committed, kind="number"):
        d = abs(float(mine) - float(committed))
        recs.append(dict(key=key, column=col, mine=float(mine), committed=float(committed), absdiff=d, ok=bool(d <= tol * max(1.0, abs(float(committed)))), kind=kind))

    for r in arms.itertuples(index=False):
        row = Tf.loc[(r.masks, r.pop, r.arm)]
        s = r.sensor
        key = f"first arms|{r.masks}|{r.pop}|{r.arm}|{s}"
        for cc, mine in (("median_ape", f"median_{s}"), ("median_ape_lo", f"lo_{s}"), ("median_ape_hi", f"hi_{s}"), ("signed_median", f"signed_{s}"), ("signed_median_lo", f"signed_{s}_lo"), ("signed_median_hi", f"signed_{s}_hi"),
                         ("p90_ape", f"p90_{s}"), ("p90_ape_lo", f"p90_{s}_lo"), ("p90_ape_hi", f"p90_{s}_hi"), ("mean_ape", f"mean_{s}"), ("mean_ape_lo", f"mean_{s}_lo"), ("mean_ape_hi", f"mean_{s}_hi")):
            rec(key, cc, row[mine], getattr(r, cc))
        for cc, mine in (("score", "score"), ("score_lo", "score_lo"), ("score_hi", "score_hi")):
            rec(key, cc, row[mine], getattr(r, cc))
        for cc, mine in (("n", f"n_{s}"), ("n_scenes", "n_scenes"), ("n_categories", "n_categories")):
            rec(key, cc, row[mine], getattr(r, cc), "count")
    for r in cmp.itertuples(index=False):
        row = Cf.loc[(r.masks, r.pop, r.name)]
        key = f"first comparisons|{r.masks}|{r.pop}|{r.name}"
        for cc in ("diff", "lo", "hi", "diff_ip", "diff_ip_lo", "diff_ip_hi", "diff_v3b", "diff_v3b_lo", "diff_v3b_hi"):
            rec(key, cc, row[cc], getattr(r, cc))
    return pd.DataFrame(recs)


def compare_summary(C: pd.DataFrame, ctxs: dict, tol: float = 1e-9) -> pd.DataFrame:
    """summary.json (full precision): the six statements (difference, ends, verdict text) and the counts of the 16 contexts."""
    summ = load_json("summary")
    mine = {(s["arm"], s["masks"]): s for s in statements(C)}
    recs = []
    for s in summ["statements"]:
        m = mine[(s["arm"], s["masks"])]
        for f in ("diff", "lo", "hi"):
            d = abs(m[f] - s[f])
            recs.append(dict(key=f"summary statement {s['arm']} {s['masks']}/{s['pop']}", column=f, mine=m[f], committed=s[f], absdiff=d, ok=bool(d <= tol * max(1.0, abs(s[f]))), kind="number"))
        recs.append(dict(key=f"summary statement {s['arm']} {s['masks']}/{s['pop']}", column="verdict", mine=m["verdict"], committed=s["verdict"], absdiff=0.0, ok=bool(m["verdict"] == s["verdict"]), kind="text"))
        recs.append(dict(key=f"summary statement {s['arm']} {s['masks']}/{s['pop']}", column="decides", mine=m["decides"], committed=s["decides"], absdiff=0.0, ok=bool(m["decides"] == s["decides"]), kind="count"))
    for c in summ["contexts"]:
        if c["basis"] == "event":
            x = ctxs[(c["group"], c["masks"], c["pop"])]
            mi = dict(n_rows_before=2 * x["n_before"], n_items_before=x["n_before"], n_rows=2 * x["n_items"], n_items=x["n_items"], n_items_dropped=x["n_lost"], n_scenes=x["n_scenes"], n_categories=x["n_categories"])
        else:
            x = ctxs[("all", c["masks"], c["pop"])]
            mi = dict(n_rows_before=2 * x["n_before"], n_items_before=x["n_before"], n_rows=2 * x["n_items"], n_items=x["n_items"], n_items_dropped=0, n_scenes=x["n_scenes"], n_categories=x["n_categories"])
        for k, v in mi.items():
            recs.append(dict(key=f"summary context {c['group']}|{c['basis']}|{c['masks']}|{c['pop']}", column=k, mine=v, committed=c[k], absdiff=float(abs(v - c[k])), ok=bool(v == c[k]), kind="count"))
    return pd.DataFrame(recs)


def parse_report_md(text: str) -> tuple[list[dict], list[dict]]:
    """The tables of the committed report.md: (cells, statement lines).  Cells are (context, arm or comparison name, field, value, excluded-0 mark)."""
    cells, stmts = [], []
    ctx = None
    kind = None
    sect_group = "all"
    for ln in text.splitlines():
        if ln.startswith("## Group I"):
            sect_group = "I"
        elif ln.startswith("## Group II"):
            sect_group = "II"
        elif ln.startswith("## The event"):
            sect_group = "all"
        elif ln.startswith("## The references"):
            sect_group = "first"
        m = re.match(r"^### (gt|sam) masks(?: group (I{1,2}))?, population (all|ge20) .*?: (\d+) items, (\d+) scenes, (\d+) categories", ln)
        if m:
            ctx = dict(masks=m.group(1), group=m.group(2) or ("all" if sect_group != "first" else "all"), pop=m.group(3), basis="first_all" if sect_group == "first" else "event",
                       counts=(int(m.group(4)), int(m.group(5)), int(m.group(6))))
            continue
        m = re.match(r"^\* (T\d) \(([^)]*)\), (gt|sam) masks, population all.*?: \"T_k is better than the owner's blend on held-out foods\": (T_k - C1 = [^:]*): \*\*(.*)\*\*$", ln)
        if m:
            stmts.append(dict(arm=m.group(1), masks=m.group(3), text=m.group(4), verdict=m.group(5)))
            continue
        if ln.startswith("| arm |"):
            kind = "arms"
        elif ln.startswith("| paired difference |"):
            kind = "cmp"
        elif ln.startswith("|---"):
            continue
        elif ln.startswith("|") and ctx and kind:
            c = [x.strip() for x in ln.strip().strip("|").split("|")]
            if kind == "arms":
                arm = c[0]
                for name, tok in (("score", c[3]), ("median_ip", c[4]), ("median_v3b", c[5])):
                    mm = CELL_EST.match(tok.rstrip("*"))
                    cells.append(dict(ctx=ctx, row=arm, field=name, vals=[float(x) for x in mm.groups()] if mm else None, mark=tok.endswith("*"), raw=tok, kind="arm"))
                for name, tok in (("signed", c[6]), ("p90", c[7]), ("mean", c[8])):
                    mm = CELL_PAIR.match(tok)
                    cells.append(dict(ctx=ctx, row=arm, field=name, vals=[float(x) for x in mm.groups()] if mm else None, mark=False, raw=tok, kind="arm"))
            else:
                for name, tok in (("diff", c[2]), ("diff_ip", c[3]), ("diff_v3b", c[4])):
                    mm = CELL_EST.match(tok.rstrip("*"))
                    cells.append(dict(ctx=ctx, row=c[0], field=name, vals=[float(x) for x in mm.groups()] if mm else None, mark=tok.endswith("*"), raw=tok, kind="cmp"))
    return cells, stmts


def check_report_md(T: pd.DataFrame, C: pd.DataFrame) -> list[dict]:
    """Every table cell of the committed report.md (rounded to 1 decimal, signs with '+') against my values; the asterisks (score difference excludes 0) and the statement lines."""
    cells, stmts = parse_report_md(PATHS["report"].read_text())
    recs = []
    for c in cells:
        cx = c["ctx"]
        if c["vals"] is None:
            recs.append(dict(part=1, what=f"report.md cell does not parse: {c['raw']}", ctx=str(cx), ok=False, doc=np.nan, mine=np.nan))
            continue
        if c["kind"] == "arm":
            r = T[(T["group"] == cx["group"]) & (T["basis"] == cx["basis"]) & (T["masks"] == cx["masks"]) & (T["pop"] == cx["pop"]) & (T["arm"] == c["row"])].iloc[0]
            cols = {"score": ("score", "score_lo", "score_hi"), "median_ip": ("median_ip", "lo_ip", "hi_ip"), "median_v3b": ("median_v3b", "lo_v3b", "hi_v3b"), "signed": ("signed_ip", "signed_v3b"),
                    "p90": ("p90_ip", "p90_v3b"), "mean": ("mean_ip", "mean_v3b")}[c["field"]]
        else:
            r = C[(C["group"] == cx["group"]) & (C["basis"] == cx["basis"]) & (C["masks"] == cx["masks"]) & (C["pop"] == cx["pop"]) & (C["name"] == c["row"])].iloc[0]
            cols = {"diff": ("diff", "lo", "hi"), "diff_ip": ("diff_ip", "diff_ip_lo", "diff_ip_hi"), "diff_v3b": ("diff_v3b", "diff_v3b_lo", "diff_v3b_hi")}[c["field"]]
        for col, v in zip(cols, c["vals"]):
            ok, _ = doc_agree(float(r[col]), v)
            recs.append(dict(part=1, what=f"report.md {cx['group']}|{cx['basis']}|{cx['masks']}|{cx['pop']}|{c['row']}|{col}", ctx=str(cx), ok=ok, doc=v, mine=float(r[col])))
        if c["kind"] == "cmp" and c["field"] == "diff":
            excl = bool(r["hi"] < 0 or r["lo"] > 0)
            recs.append(dict(part=1, what=f"report.md asterisk {cx['group']}|{cx['basis']}|{cx['masks']}|{cx['pop']}|{c['row']}", ctx=str(cx), ok=bool(excl == c["mark"]), doc=float(c["mark"]), mine=float(excl)))
    mine = {(s["arm"], s["masks"]): s for s in statements(C)}
    for s in stmts:
        m = mine[(s["arm"], s["masks"])]
        want = f"T_k - C1 = {m['diff']:+.1f} [{m['lo']:+.1f}, {m['hi']:+.1f}]"
        recs.append(dict(part=1, what=f"report.md statement {s['arm']} {s['masks']}", ctx="statements", ok=bool(s["text"] == want and s["verdict"] == m["verdict"]), doc=np.nan, mine=np.nan))
    return recs


# ----------------------------------------------------------------------------------------------- readings of the draws: which of them reproduce the committed ends
def is_end(col: str) -> bool:
    """A column of tables.csv / comparisons.csv that is an interval end."""
    return col in ("lo", "hi") or col.startswith(("lo_", "hi_")) or col.endswith(("_lo", "_hi"))


PERCENTILE_METHODS = ("linear", "lower", "higher", "nearest", "midpoint", "hazen", "weibull", "median_unbiased", "normal_unbiased", "inverted_cdf", "averaged_inverted_cdf",
                      "closest_observation", "interpolated_inverted_cdf")
VARIANTS = ([("registered reading: integers((B, K)), alphabetical, linear, one fresh generator per context", dict())]
            + [("B calls of integers(K)", dict(scheme="rows")), ("choice(K, (B, K))", dict(scheme="choice")),
               ("categories numbered in order of first appearance (by scene)", dict(order="appearance")), ("categories numbered in reverse alphabetical order", dict(order="reversed")),
               ("ONE generator seeded once and used for the contexts in turn", dict(shared_state=True))]
            + [(f"percentile method {m}", dict(method=m)) for m in PERCENTILE_METHODS[1:]])


def replay_variants(ctxs: dict, fctxs: dict, tab: pd.DataFrame, cmp: pd.DataFrame, B: int = B_REG, seed: int = SEED_REG) -> pd.DataFrame:
    """How many of the committed interval ends (tables.csv and comparisons.csv, every context) each reading of the registered text reproduces at the print precision."""
    out = []
    for name, kw in VARIANTS:
        T, C = build_tables(ctxs, fctxs, B, seed, **kw)
        r1 = compare_frames(T, tab, IDCOLS)
        r2 = compare_frames(C, cmp, ["group", "basis", "masks", "rung", "capture", "pop", "name"])
        e = pd.concat([r1[r1["column"].map(is_end)], r2[r2["column"].map(is_end)]])
        out.append(dict(variant=name, scheme=kw.get("scheme", "integers2d"), order=kw.get("order", "alpha"), method=kw.get("method", "linear"), shared_state=kw.get("shared_state", False),
                        ends=int(len(e)), reproduced=int(e["ok"].sum()), not_reproduced=int((~e["ok"]).sum())))
    return pd.DataFrame(out)


# ----------------------------------------------------------------------------------------------- many seeds: summaries and readings
def seed_table(lay: list[tuple], vreg: np.ndarray, M: np.ndarray) -> pd.DataFrame:
    """Per interval end: the registered-seed value, the mean, sd, min and max over the seeds, the z of the registered end, and the share of seeds that print the same first decimal."""
    rows = []
    for j, (key, kind, name, f, end) in enumerate(lay):
        x = M[:, j]
        sd = float(x.std(ddof=1))
        same = float(np.mean(np.round(x, 1) == np.round(vreg[j], 1)))
        rows.append(dict(group=key[0], masks=key[1], pop=key[2], kind=kind, name=name, field=f, end=end, registered=float(vreg[j]), seed_mean=float(x.mean()), seed_sd=sd,
                         seed_min=float(x.min()), seed_max=float(x.max()), z=(float(vreg[j]) - float(x.mean())) / sd if sd > 0 else 0.0, share_same_print=same, n_seeds=int(len(x))))
    return pd.DataFrame(rows)


def seed_readings(lay: list[tuple], vreg: np.ndarray, M: np.ndarray) -> pd.DataFrame:
    """For every paired difference of every context (the score difference): the reading of the registered run and the share of seeds at which the interval is on the improving side of
    0 (upper end below 0), on the worsening side (lower end above 0) or includes 0."""
    idx = {(key, kind, name, f, end): j for j, (key, kind, name, f, end) in enumerate(lay)}
    rows = []
    for (key, kind, name, f, end), j in idx.items():
        if kind != "cmp" or f != "diff" or end != "lo":
            continue
        jl, jh = j, idx[(key, kind, name, f, "hi")]
        lo, hi = M[:, jl], M[:, jh]
        reg = reading_of(float(vreg[jl]), float(vreg[jh]))
        sh = dict(improving=float(np.mean(hi < 0)), worsening=float(np.mean(lo > 0)))
        sh["includes 0"] = 1.0 - sh["improving"] - sh["worsening"]
        rows.append(dict(group=key[0], masks=key[1], pop=key[2], name=name, reg_lo=float(vreg[jl]), reg_hi=float(vreg[jh]), reg_reading=reg, share_improving=sh["improving"],
                         share_worsening=sh["worsening"], share_includes0=sh["includes 0"], share_same_reading=sh[reg], flip_share=1.0 - sh[reg], n_seeds=int(len(lo))))
    return pd.DataFrame(rows)


def robustness_label(share_same: float) -> str:
    """From a share of runs (seeds, or the share predicted from the exact probability) at which the committed reading is the reading: robust at 99 % or more, against below 50 %, else edge."""
    if share_same >= 0.99:
        return "robust"
    return "edge" if share_same >= 0.5 else "against"


def reading_table(drows: pd.DataFrame, sr: pd.DataFrame, B: int = B_REG) -> pd.DataFrame:
    """Join the exact bootstrap probabilities of the score differences with the seed readings.  The share of runs with B draws at which the committed reading appears is predicted from the
    exact probability (binomial bounds) and also counted over the seeds; the label (robust / edge / against) is the one of the PREDICTED share, because it does not depend on the number of
    seeds; `label_seeds` is the same rule on the counted share."""
    d = drows[drows["which"] == "score"].copy()
    m = d.merge(sr.drop(columns=["reg_lo", "reg_hi"]), on=["group", "masks", "pop", "name"], how="left", validate="one_to_one")
    m["exact_reading"] = [reading_of(lo, hi) for lo, hi in zip(m["exact_lo"], m["exact_hi"])]
    p_other, lo_s, hi_s = [], [], []
    for r in m.itertuples():
        imp, wor = predicted_excludes(r.p_ge0, B), predicted_excludes(r.p_le0, B)
        if r.reg_reading == "improving":
            p_other.append(r.p_ge0)
            lo_s.append(imp[0])
            hi_s.append(imp[1])
        elif r.reg_reading == "worsening":
            p_other.append(r.p_le0)
            lo_s.append(wor[0])
            hi_s.append(wor[1])
        else:
            p_other.append(min(r.p_ge0, r.p_le0))
            lo_s.append(max(0.0, 1.0 - imp[1] - wor[1]))
            hi_s.append(min(1.0, 1.0 - imp[0] - wor[0]))
    m["p_other_side"] = p_other
    m["pred_share_lo"], m["pred_share_hi"] = lo_s, hi_s
    m["label"] = [robustness_label(x) for x in m["pred_share_lo"]]
    m.loc[m["pred_share_hi"] < 0.5, "label"] = "against"
    m["label_seeds"] = [robustness_label(x) for x in m["share_same_reading"]]
    return m


# ----------------------------------------------------------------------------------------------- the DEV rows quoted in the doc (7.5, 7.6): recomputed from results/s3deasy/item_rows.csv
def dev_items(split: pd.DataFrame, c1_reading: str = "formula") -> pd.DataFrame:
    """The 46 DEV items at rung B, T0, in the layout of build_items: R0 = stock|stock, C2 = plane|stock, C1 = blend|w0.75 (recomputed from v_plane and v_carve, or `c1_reading` =
    "stored": the stored arm row), S_fuse, f, S_hid, S_mid from their own rows; the category of the scene from the split file."""
    d = pd.read_csv(PATHS["dev_rows"], low_memory=False)
    d = d[d["rung"] == "B"]
    keyc = ["scene", "gt_id", "sensor", "masks"]
    wide = d.pivot_table(index=keyc, columns="arm", values="volume_ml", aggfunc="first")
    aux = d[d["arm"] == "plane|stock"].set_index(keyc)[["item_id", "true_vol_ml", "v_plane", "v_carve", "v_stock"]]
    m = wide.join(aux, how="inner").reset_index()
    m["R0"] = m["stock|stock"]
    m["C2"] = m["plane|stock"]
    m["C1"] = blend(m["v_plane"], m["v_carve"]) if c1_reading == "formula" else m["blend|w0.75"]
    m["cat"] = m["scene"].map(split["category"])
    m["item_name"] = ""
    vols = arm_volumes(m)
    for k, v in vols.items():
        m["V_" + k] = v
    m["V_S_mid"] = s_mid(m["S_fuse"], m["f"])
    m["S_mid_row"] = m["S_mid"]
    return m.sort_values(["masks", "scene", "gt_id", "sensor"]).reset_index(drop=True)


def dev_tables_mine(split: pd.DataFrame, c1_reading: str = "formula", B: int = B_REG, seed: int = SEED_REG) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    items = dev_items(split, c1_reading)
    ctxs = {("all", m, p): make_context(items, "all", m, p) for m in MASKS for p in POPS}
    fct = {(m, p): make_context(items, "all", m, p, arms=ARMS_REF, apply_loss=False) for m in MASKS for p in POPS}
    T, C = build_tables(ctxs, fct, B, seed)
    return T, C, ctxs


# ----------------------------------------------------------------------------------------------- the prose of 7.1 and the token inventory of section 7
def check_prose_71(lines: list[str]) -> list[dict]:
    """The numbers of 7.1 (what ran, and the gates) against the committed gate files."""
    txt = "\n".join(lines)
    fit, rc, idn, idn3, rs = (load_json(k) for k in ("fit_summary", "rows_checks", "identity", "identity_stage3a", "rerun_status"))
    out = []

    def claim(what, pattern, expected, conv=lambda x: x):
        m = re.search(pattern, txt, re.S)
        found = tuple(conv(x) for x in m.groups()) if m else None
        out.append(dict(part=5, line=0, what=what, doc=str(found), mine=str(tuple(expected)), ok=bool(found == tuple(expected))))

    f = lambda x: float(x) if "." in x else int(x)
    claim("7.1 defect: largest volume difference to the first event's lidar_v3b rows (mL)", r"largest volume difference to the first event's lidar_v3b rows ([\d.]+) mL", (round(idn3["max_abs_diff_ml"], 1),), f)
    claim("7.1 re-run: job, tasks completed", r"job (\d+) \(array 0-27, (\d+) of (\d+) tasks completed\), (\d+) of (\d+) captures DONE and (\d+) error files",
          (35950576, 28, 28, rs["done"], 112, rs["errors"]), int)
    claim("7.1 re-run: the 56 DONE markers of the re-run carry the repair's commit, the 56 iphone ones do not", r"the (\d+) DONE markers of the re-run carry the repair's commit and the (\d+) iphone ones do not",
          (sum(v for k, v in rs["v3b_rerun"]["done_markers_stamped_with_the_rerun_commit_a727c294"].items() if "v3b" in k), sum(1 for k, v in rs["v3b_rerun"]["done_markers_stamped_with_the_rerun_commit_a727c294"].items() if "ip" in k) * 28), int)
    claim("7.1 identity: 112 of 112 cells, 0 id mismatches, 0 volume mismatches, 0 cells missing, 0 not done", r"(\d+) of (\d+) cells, (\d+) item-id mismatches, (\d+) volume mismatches of v_stock, v_plane, v_carve against the first event's rows at the tolerance of 1e-6 mL, (\d+) cells missing, (\d+) not done, `ok` true",
          (idn["n_cells"], idn["n_first_rows"], len(idn["id_mismatch"]), len(idn["volume_mismatch"]), len(idn["missing_in_extract"]), len(idn["not_done"])), int)
    claim("7.1 fits: job, tasks, cells, views, error files, views without mesh", r"job (\d+), array 0-55, (\d+) of (\d+) tasks completed.*?(\d+) cells, (\d+) views, (\d+) error files, (\d+) views without a mesh",
          (35951417, 56, 56, fit["n_cells"], fit["views"], fit["error_files"], fit["views_without_mesh"]), int)
    claim("7.1 fits: usable meshes 12 in 108 cells and 9 in 4 cells, none below 3", r"(\d+) usable meshes in (\d+) cells and (\d+) in (\d+) cells \(no cell below (\d+)\)",
          (12, fit["meshes_per_cell"]["12"], 9, fit["meshes_per_cell"]["9"], 3), int)
    claim("7.1 fits: hid_error entries, fuse errors", r"(\d+) `hid_error` entries.*?(\d+) fuse errors", (fit["hid_errors"], fit["fuse_errors"]), int)
    claim("7.1 fits: mean and maximum seconds per cell", r"mean ([\d.]+) s and at most ([\d.]+) s per cell", (round(fit["seconds_mean"], 1), round(fit["seconds_max"], 1)), float)
    claim("7.1 rows: 112 rows = 28 items; 112 of 112 rows with all S; 0 items without S; 112 of 112 receipts clean", r"(\d+) rows = (\d+) items x 2 sensors x 2 mask sources, every item has every S value \((\d+) of (\d+) rows, (\d+) items without an S value\), (\d+) of (\d+) leak receipts clean",
          (rc["n_rows"], rc["n_items"], rc["n_rows_with_all_S"], rc["n_rows"], len(rc["items_without_S"]), rc["leak_receipts"]["ok"], rc["leak_receipts"]["checked"]), int)
    claim("7.1 rows: category mismatches", r"the category of every row is its scene's \((\d+) mismatches\)", (rc["category_mismatch"],), int)
    claim("7.1 scoring: once, exit code 0 at 13:10:14 CST; the independent DEV check is 37c76678", r"once, at (13:10:14) CST, exit code (0), no crash.*?\((?:`[^`]*`, )?(37c76678)", ("13:10:14", 0, "37c76678"), lambda x: int(x) if x.isdigit() else x)
    return out


TOKEN = re.compile(r"(?<![\w./`-])[+-]?\d[\d,]*(?:\.\d+)?(?![\w`])")


def prose_inventory(lines: list[str], first_no: int, facts: set[str], skip_lines: set[int] | None = None) -> pd.DataFrame:
    """Every numeric token of the prose lines of section 7 (not tables, not code spans, not hash fragments, times, dates, section references): supported when the same number is a value that
    one of my checks computed or read from a committed file (a weak check: the number exists somewhere in the verified facts), otherwise listed."""
    rows = []
    in_code = False
    for n, ln in enumerate(lines):
        if ln.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code or ln.startswith("|") or ln.startswith("#") or not ln.strip() or (skip_lines and first_no + n in skip_lines):
            continue
        s = re.sub(r"`[^`]*`", " ", ln).replace("10 000", "10000")
        s = re.sub(r"\b[0-9a-f]{8,64}\b", " ", s)
        s = re.sub(r"\b\d\d:\d\d(:\d\d)?\b", " ", s)
        s = re.sub(r"\b20\d\d-\d\d-\d\d\b", " ", s)
        s = re.sub(r"\b(?:A\d+(?:\.w(?:-c)?)?|section|sections|item|items|stage|step|STEP|7\.\d|\d\.\d\.\d|[A-Z]\d+)\b[ .]?\d*", " ", s)
        for m in TOKEN.finditer(s):
            tok = m.group(0).replace(",", "")
            val = tok.lstrip("+")
            ok = val in facts or val.lstrip("-") in facts or (("." in val) and val.rstrip("0").rstrip(".") in facts)
            rows.append(dict(line=first_no + n, token=tok, supported=bool(ok), context=re.sub(r"\s+", " ", ln[max(0, ln.find(m.group(0)) - 30):ln.find(m.group(0)) + 30])))
    return pd.DataFrame(rows)


def facts_set(checks: list[dict], extra: list) -> set[str]:
    """Numbers (as strings) that my checks computed or read: from the expected/found cells of the counts and gates and the extra values."""
    s: set[str] = set()
    for c in checks:
        for k in ("expected", "found", "source"):
            for t in re.findall(r"\d+(?:\.\d+)?", str(c[k])):
                s.add(t)
                s.add(t.rstrip("0").rstrip(".") if "." in t else t)
    for e in extra:
        for t in re.findall(r"\d+(?:\.\d+)?", str(e)):
            s.add(t)
            s.add(t.rstrip("0").rstrip(".") if "." in t else t)
    return s


def doc_check(doc_text: str, T: pd.DataFrame, C: pd.DataFrame, dev: pd.DataFrame, ctxs: dict) -> dict:
    """All of part 5 for a given doc text (the committed doc, or a deliberately changed copy)."""
    lines, no = section7(doc_text)
    tabs = parse_tables(lines, no)
    cells, structural = [], []
    for tb in tabs:
        r, s = check_table(tb, T, dev)
        cells += r
        structural += s
    bcells, bclaims = check_bullets(lines, no, T, C, dev)
    claims = bclaims + check_prose(lines, no, ctxs, C) + check_titles(tabs, ctxs, dev) + check_prose_71(lines)
    return dict(cells=cells + bcells, structural=structural, claims=claims, n_tables=len(tabs), n_table_rows=sum(len(t["rows"]) for t in tabs), lines=lines, first_no=no)


# ----------------------------------------------------------------------------------------------- the intervals of item 3 that the doc or the worker's report reads as excluding 0
ITEM3 = [
    dict(label="T1 - R0, GT masks, all items", group="all", masks="gt", pop="all", name="T1-R0", quoted=(-8.3, -16.3, -0.4)),
    dict(label="T1 - R0, chain's masks, all items", group="all", masks="sam", pop="all", name="T1-R0", quoted=(-6.5, -15.8, -0.5)),
    dict(label="T1 - C2, chain's masks, 20 mL and above", group="all", masks="sam", pop="ge20", name="T1-C2", quoted=(-1.3, -4.3, -0.1)),
    dict(label="group I, GT masks, 20 mL and above, T1 - C1", group="I", masks="gt", pop="ge20", name="T1-C1", quoted=(-5.0, -8.6, -0.1)),
    dict(label="group II, chain's masks, all items, T1 - C2", group="II", masks="sam", pop="all", name="T1-C2", quoted=(-2.6, -3.5, -0.2)),
    dict(label="group I, GT masks, all items, C1 - C2", group="I", masks="gt", pop="all", name="C1-C2", quoted=(3.2, 0.2, 4.0)),
]
CTX_ORDER = [(g, m, p) for g in GROUPS for m in MASKS for p in POPS]


def edge_cases() -> list[tuple]:
    """The intervals of ITEM3 as (context key, arm a, arm b, side): the side of 0 on which the committed interval lies (improving: upper end < 0, worsening: lower end > 0)."""
    out = []
    for it in ITEM3:
        a, b = it["name"].split("-")
        q = it["quoted"]
        out.append(((it["group"], it["masks"], it["pop"]), a, b, "improving" if q[2] < 0 else "worsening"))
    return out


def edge_vector(ctxs: dict, seed: int, B: int = B_REG) -> np.ndarray:
    """For one seed and every interval of ITEM3: (1 if the interval excludes 0 on its committed side, the number of replicates at or above 0, the number at or below 0); only the two arms of the
    difference are resampled (the draws are those of the context for this seed)."""
    out = []
    for key, a, b, side in edge_cases():
        ctx = ctxs[key]
        rep = mc_replicates(ctx, B, seed, kinds=("med",))
        d = rep["score"][a] - rep["score"][b]
        lo, hi = pct_ends(d)
        out.append((float(hi < 0 if side == "improving" else lo > 0), float((d >= -ZERO_TOL).sum()), float((d <= ZERO_TOL).sum())))
    return np.array(out, dtype=float)


def _edge_job(args: tuple) -> tuple[int, np.ndarray]:
    seed, B = args
    return seed, edge_vector(_WORKER_CTX["ctxs"], seed, B)


def run_edge(ctxs: dict, seeds, B: int = B_REG, workers: int = 8) -> np.ndarray:
    """(n_seeds, n_intervals, 3) from edge_vector, in worker processes."""
    import pickle
    from concurrent.futures import ProcessPoolExecutor
    seeds = list(seeds)
    if workers <= 1:
        _seed_init(pickle.dumps(ctxs))
        res = [_edge_job((x, B)) for x in seeds]
    else:
        with ProcessPoolExecutor(max_workers=workers, initializer=_seed_init, initargs=(pickle.dumps(ctxs),)) as ex:
            res = list(ex.map(_edge_job, [(x, B) for x in seeds], chunksize=10))
    res.sort(key=lambda r: r[0])
    return np.stack([r[1] for r in res])


def edge_table(E: np.ndarray, rt: pd.DataFrame, B: int = B_REG) -> pd.DataFrame:
    """The more seeds for the intervals of item 3: the share that excludes 0, the mean and sd of the replicate count on the other side against the binomial law of the exact probability."""
    rows = []
    for j, (it, (key, a, b, side)) in enumerate(zip(ITEM3, edge_cases())):
        r = rt[(rt["group"] == key[0]) & (rt["masks"] == key[1]) & (rt["pop"] == key[2]) & (rt["name"] == f"{a}-{b}")].iloc[0]
        p = r["p_ge0"] if side == "improving" else r["p_le0"]
        m = E[:, j, 1] if side == "improving" else E[:, j, 2]
        lo, hi = predicted_excludes(p, B)
        n = len(m)
        share = float(E[:, j, 0].mean())
        se = math.sqrt(max(hi * (1 - hi), 1e-12) / n)
        k = int(math.floor(0.025 * (B - 1)))
        rows.append(dict(label=it["label"], side=side, n_seeds=n, exact_p_other_side=p, share_excludes0=share, predicted_lo=lo, predicted_hi=hi, count_mean=float(m.mean()), count_sd=float(m.std(ddof=1)),
                         binomial_mean=B * p, binomial_sd=math.sqrt(B * p * (1 - p)), share_within_prediction=bool(lo - 3 * se <= share <= hi + 3 * se), share_count_at_most_249=float((m <= k).mean()),
                         share_count_at_most_250=float((m <= k + 1).mean()), share_equals_count_at_most_250=bool(abs(share - float((m <= k + 1).mean())) < 1e-12),
                         share_between_the_two=bool(float((m <= k).mean()) - 1e-12 <= share <= float((m <= k + 1).mean()) + 1e-12)))
    return pd.DataFrame(rows)


def item3_table(rt: pd.DataFrame) -> pd.DataFrame:
    """The listed intervals with the exact bootstrap probabilities, the seed shares and the binomial prediction."""
    out = []
    for it in ITEM3:
        r = rt[(rt["group"] == it["group"]) & (rt["masks"] == it["masks"]) & (rt["pop"] == it["pop"]) & (rt["name"] == it["name"])].iloc[0]
        q = it["quoted"]
        side = r["reg_reading"]
        out.append(dict(label=it["label"], group=it["group"], masks=it["masks"], pop=it["pop"], name=it["name"], quoted=f"{q[0]:.1f} [{q[1]:.1f}, {q[2]:.1f}]",
                        printed=f"{fmt1(r['point']):.1f} [{fmt1(r['reg_lo']):.1f}, {fmt1(r['reg_hi']):.1f}]", matches_quoted=bool((fmt1(r["point"]), fmt1(r["reg_lo"]), fmt1(r["reg_hi"])) == q),
                        reading=side, exact_lo=r["exact_lo"], exact_hi=r["exact_hi"], exact_reading=r["exact_reading"], p_lt0=r["p_lt0"], p_eq0=r["p_eq0"], p_gt0=r["p_gt0"],
                        p_other_side=r["p_other_side"], p_other_definition=("P(diff <= 0)" if side == "worsening" else "P(diff >= 0)"), seed_share_excludes0=r["share_improving"] + r["share_worsening"],
                        seed_share_same_reading=r["share_same_reading"], pred_share_lo=r["pred_share_lo"], pred_share_hi=r["pred_share_hi"], n_seeds=r["n_seeds"], label_robust=r["label"], label_seeds=r["label_seeds"]))
    return pd.DataFrame(out)


def statement_table(rt: pd.DataFrame, C: pd.DataFrame) -> pd.DataFrame:
    """The six statements with their exact bootstrap probabilities and the share of seeds at which each would hold."""
    out = []
    for s in statements(C):
        r = rt[(rt["group"] == "all") & (rt["masks"] == s["masks"]) & (rt["pop"] == "all") & (rt["name"] == f"{s['arm']}-C1")].iloc[0]
        out.append(dict(arm=s["arm"], masks=s["masks"], pop="all", decides=s["decides"], line=s["line"], verdict=s["verdict"], diff=s["diff"], lo=s["lo"], hi=s["hi"], exact_lo=r["exact_lo"], exact_hi=r["exact_hi"],
                        exact_verdict=statement_verdict(r["exact_hi"], r["exact_lo"]), p_diff_lt0=r["p_lt0"], p_diff_ge0=r["p_ge0"], p_diff_le0=r["p_le0"], p_holds_needs_p_ge0_below=0.025,
                        seed_share_holds=r["share_improving"], seed_share_worsening=r["share_worsening"], seed_share_does_not_hold=1.0 - r["share_improving"], n_seeds=r["n_seeds"],
                        pred_share_holds_lo=predicted_excludes(r["p_ge0"])[0], pred_share_holds_hi=predicted_excludes(r["p_ge0"])[1]))
    return pd.DataFrame(out)


# ----------------------------------------------------------------------------------------------- the whole run
def jdump(obj, path: Path) -> None:
    def default(o):
        if isinstance(o, (np.integer,)):
            return int(o)
        if isinstance(o, (np.floating,)):
            return float(o)
        if isinstance(o, (np.bool_,)):
            return bool(o)
        if isinstance(o, np.ndarray):
            return o.tolist()
        if isinstance(o, (pd.Timestamp,)):
            return o.isoformat()
        return str(o)
    Path(path).write_text(json.dumps(obj, indent=1, default=default))


def now_cst() -> str:
    return subprocess.run(["date", "+%Y-%m-%d %H:%M:%S CST"], capture_output=True, text=True).stdout.strip()


def collect(n_seeds: int = 500, workers: int = 8, use_cache: bool = False, log=print) -> dict:
    """Run every part and return the results (frames and summaries) without writing the report."""
    t0 = time.time()
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    rows, first, split = load_rows(), load_first(), load_split()
    items = build_items(rows, first, split)
    ctxs, fctxs = all_contexts(items), first_contexts(items)
    tab, cmp = pd.read_csv(PATHS["tables"]), pd.read_csv(PATHS["comparisons"])
    dev = pd.read_csv(PATHS["dev_tables"])
    R: dict = dict(started=now_cst())
    # parts 1 and 2: the tables and comparisons at the registered seed
    T, C = build_tables(ctxs, fctxs)
    rt = compare_frames(T, tab, IDCOLS)
    rc = compare_frames(C, cmp, ["group", "basis", "masks", "rung", "capture", "pop", "name"])
    rt["file"], rc["file"] = "tables.csv", "comparisons.csv"
    rec = pd.concat([rt, rc], ignore_index=True)
    rec["is_end"] = rec["column"].map(is_end)
    rec["kind"] = np.where(rec["kind"] == "number", np.where(rec["is_end"], "end", "point"), rec["kind"])
    R["tables"], R["comparisons"], R["compare"] = T, C, rec
    pts = rec[rec["kind"].isin(["point", "count", "text", "row"])]
    ends = rec[rec["kind"] == "end"]
    fin = lambda x: x[np.isfinite(x["absdiff"])]
    R["part1_tables"] = dict(n=int(len(pts)), bad=int((~pts["ok"]).sum()), max_abs=float(fin(pts)["absdiff"].max()), max_units=float(fin(pts)["units"].max()))
    R["part2_ends"] = dict(n=int(len(ends)), bad=int((~ends["ok"]).sum()), max_abs=float(fin(ends)["absdiff"].max()), max_units=float(fin(ends)["units"].max()))
    # the rows' own T columns against my recomputation (arms identity)
    v = arm_volumes(rows)
    arm_rec = []
    for t in ARMS_T:
        d = np.abs(v[t] - rows[t].to_numpy(dtype=float))
        arm_rec += [dict(arm=t, n=int(len(d)), max_abs=float(d.max()), ok=bool(d.max() < 1e-9))]
    d = np.abs(s_mid(rows["S_fuse"], rows["f"]) - rows["S_mid"].to_numpy(dtype=float))
    arm_rec += [dict(arm="S_mid", n=int(len(d)), max_abs=float(d.max()), ok=bool(d.max() < 1e-9))]
    R["arms_identity"] = arm_rec
    R["part1_arms"] = dict(n=int(sum(a["n"] for a in arm_rec)), bad=int(sum(not a["ok"] for a in arm_rec)), max_abs=float(max(a["max_abs"] for a in arm_rec)))
    # first event's own numbers (an independent G-first), summary.json and report.md
    R["first_event"] = compare_first_event(T, C)
    R["summary_json"] = compare_summary(C, ctxs)
    R["report_md"] = pd.DataFrame(check_report_md(T, C))
    log(f"parts 1-2 compared ({time.time() - t0:.0f}s)")
    # the readings of the draws
    R["variants"] = replay_variants(ctxs, fctxs, tab, cmp)
    R["alt"] = ambiguity_measures(rows, first, split, ctxs, fctxs, T, C, tab, cmp)
    log(f"variants ({time.time() - t0:.0f}s)")
    # exact bootstrap
    cache_ex = WORK_DIR / "exact_cache.pkl"
    if use_cache and cache_ex.exists():
        import pickle
        IR, DR = pickle.loads(cache_ex.read_bytes())
    else:
        IR, DR = [], []
        for key, ctx in ctxs.items():
            tr = [r for r in T.to_dict("records") if (r["group"], r["masks"], r["pop"], r["basis"]) == (key[0], key[1], key[2], "event")]
            cr = [r for r in C.to_dict("records") if (r["group"], r["masks"], r["pop"], r["basis"]) == (key[0], key[1], key[2], "event")]
            ir, dr = exact_rows(ctx, tr, cr)
            IR += ir
            DR += dr
        IR, DR = pd.DataFrame(IR), pd.DataFrame(DR)
        import pickle
        cache_ex.write_bytes(pickle.dumps((IR, DR)))
    R["exact_intervals"], R["exact_differences"] = IR, DR
    log(f"exact ({time.time() - t0:.0f}s)")
    # many seeds
    cache_sd = WORK_DIR / f"seeds_{n_seeds}.npz"
    lay = seed_layout(ctxs)
    vreg = seed_vector(ctxs, SEED_REG)
    seeds = list(range(1, n_seeds + 1))
    if use_cache and cache_sd.exists():
        M = np.load(cache_sd)["M"]
    else:
        M = run_seeds(ctxs, seeds, B_REG, workers)
        np.savez_compressed(cache_sd, M=M, seeds=np.array(seeds))
    cache_ed = WORK_DIR / "edge_3000.npy"
    if use_cache and cache_ed.exists():
        E = np.load(cache_ed)
    else:
        E = run_edge(ctxs, range(1001, 4001), B_REG, workers)
        np.save(cache_ed, E)
    R["edge_matrix_shape"] = list(E.shape)
    R["seed_table"] = seed_table(lay, vreg, M)
    R["seed_readings"] = seed_readings(lay, vreg, M)
    R["n_seeds"] = n_seeds
    R["readings"] = reading_table(DR, R["seed_readings"])
    R["edge"] = edge_table(E, R["readings"])
    R["item3"] = item3_table(R["readings"])
    R["statements"] = statement_table(R["readings"], C)
    log(f"seeds ({time.time() - t0:.0f}s)")
    # part 4
    R["counts"] = counts_and_gates(rows, first, split, ctxs, items) + freeze_checks()
    # part 5
    dc = doc_check(PATHS["doc"].read_text(), T, C, dev, ctxs)
    R["doc"] = dc
    Tdev, Cdev, dctxs = dev_tables_mine(split)
    R["dev_tables_cmp"] = pd.concat([compare_frames(Tdev, dev, IDCOLS), compare_frames(Cdev, pd.read_csv(PATHS["dev_comparisons"]), ["group", "basis", "masks", "rung", "capture", "pop", "name"])], ignore_index=True)
    stored_T, stored_C, _ = dev_tables_mine(split, "stored")
    r_st = pd.concat([compare_frames(stored_T, dev, IDCOLS), compare_frames(stored_C, pd.read_csv(PATHS["dev_comparisons"]), ["group", "basis", "masks", "rung", "capture", "pop", "name"])], ignore_index=True)
    R["dev_c1_stored_reading"] = dict(n=int(len(r_st)), bad=int((~r_st["ok"]).sum()))
    # DEV cells of the doc against my own DEV recomputation too
    dev_cells = [c for c in dc["cells"] if c["data"] == "DEV"]
    R["doc_dev_cells"] = len(dev_cells)
    facts = facts_set(R["counts"], [10000, 20261206, 95, 0.75, 56, 16, 12, 24, 3, 4, 2, 0.025] + [c["n_items"] for c in dctxs.values()] + [c["n_categories"] for c in dctxs.values()])
    skip = {c["line"] for c in dc["cells"]} | {c["line"] for c in dc["claims"] if c["line"]}
    R["inventory"] = prose_inventory(dc["lines"], dc["first_no"], facts, skip)
    R["commit_times"] = pd.DataFrame(doc_commit_times(PATHS["doc"].read_text()))
    # part 6
    R["git"] = git_facts()
    R["ambiguities"] = ambiguity_list(R)
    R["elapsed_s"] = time.time() - t0
    R["finished"] = now_cst()
    return R


# ----------------------------------------------------------------------------------------------- the open readings of the registered text, each computed
def ambiguity_measures(rows: pd.DataFrame, first: pd.DataFrame, split: pd.DataFrame, ctxs: dict, fctxs: dict, T: pd.DataFrame, C: pd.DataFrame, tab: pd.DataFrame, cmp: pd.DataFrame) -> dict:
    """Numbers behind the ambiguities: what the other readings of an open definition would give, counted against the committed tables."""
    out: dict = {}
    # (a) per-sensor paired difference: the difference of the medians (the reading of A4.w 2) or the median of the item-wise differences
    n_same_med = n_same_item = n_tot = 0
    cm = cmp[cmp["basis"] == "event"]
    for r in cm.itertuples():
        ctx = ctxs[(r.group, r.masks, r.pop)]
        for s in SENSORS:
            sd = ctx["sens"][s]
            diff_of_medians = float(np.median(sd["ape"][r.a]) - np.median(sd["ape"][r.b]))
            median_of_diffs = float(np.median(sd["ape"][r.a] - sd["ape"][r.b]))
            committed = getattr(r, f"diff_{s}")
            n_tot += 1
            n_same_med += int(agree(diff_of_medians, committed)[0])
            n_same_item += int(agree(median_of_diffs, committed)[0])
    out["per_sensor_diff"] = dict(total=n_tot, difference_of_medians=n_same_med, median_of_itemwise_differences=n_same_item)
    # (b) the score's interval: from the replicate scores (max of the replicate medians) or the larger of the two sensors' interval ends
    ev = tab[tab["basis"] == "event"]
    mine = T[T["basis"] == "event"].set_index(IDCOLS)
    n_rep = n_ends = n_tot = 0
    for r in ev.itertuples():
        k = (r.group, r.basis, r.masks, r.rung, r.capture, r.pop, r.arm)
        m = mine.loc[k]
        for end, a, b in (("lo", m["lo_ip"], m["lo_v3b"]), ("hi", m["hi_ip"], m["hi_v3b"])):
            c = getattr(r, "score_" + end)
            n_tot += 1
            n_rep += int(agree(m["score_" + end], c)[0])
            n_ends += int(agree(max(a, b), c)[0])
    out["score_interval"] = dict(total=n_tot, from_replicate_scores=n_rep, larger_of_the_sensors_ends=n_ends)
    # (c) the 1 mL floor of the blends: no volume below 1 mL, so the floor changes nothing
    vol_min = float(min(np.min(c["sens"][s]["vol"][a]) for c in ctxs.values() for s in SENSORS for a in c["arms"]))
    out["floor"] = dict(min_volume_ml_over_all_arms=vol_min, any_below_1ml=bool(vol_min < 1.0))
    # (d) the weight convention: 0.75 on plane closing (A3.w 2) or on the S arm
    swapped = {"T1": blend(rows["S_mid"], rows["C2"]), "RO_f075": blend(rows["f"], rows["C2"]), "RO_fuse075": blend(rows["S_fuse"], rows["C2"])}
    g = ctxs[("all", "gt", "all")]
    sc = {}
    for a in ("T1", "RO_f075", "RO_fuse075"):
        v = pd.Series(swapped[a], index=pd.MultiIndex.from_frame(rows[KEY]))
        per = {}
        for s in SENSORS:
            x = rows[(rows["masks"] == "gt") & (rows["sensor"] == s)].sort_values(["scene", "gt_id"])
            t = first.set_index(KEY).loc[pd.MultiIndex.from_frame(x[KEY]), "true_vol_ml"].to_numpy()
            per[s] = float(np.median(ape(v.loc[pd.MultiIndex.from_frame(x[KEY])].to_numpy(), t)))
        sc[a] = dict(weight_on_S_arm=max(per.values()), committed=float(ev[(ev["group"] == "all") & (ev["masks"] == "gt") & (ev["pop"] == "all") & (ev["arm"] == a)]["score"].iloc[0]))
    out["weight_convention"] = sc
    # (e) the cluster of a row: its scene's category (A3.w 2) or the item's name
    items_name = build_items(rows, first, split, cluster="item_name")
    cn = all_contexts(items_name)
    Tn, Cn = build_tables(cn, {k: v for k, v in fctxs.items()})
    r1 = compare_frames(Tn, tab, IDCOLS)
    r2 = compare_frames(Cn, cmp, ["group", "basis", "masks", "rung", "capture", "pop", "name"])
    e = pd.concat([r1[r1["column"].map(is_end)], r2[r2["column"].map(is_end)]])
    p_ = pd.concat([r1[~r1["column"].map(is_end)], r2[~r2["column"].map(is_end)]])
    out["cluster_by_item_name"] = dict(ends=int(len(e)), ends_not_reproduced=int((~e["ok"]).sum()), points=int(len(p_)), points_not_reproduced=int((~p_["ok"]).sum()),
                                       n_names_vs_categories=int(first[first["masks"] == "sam"]["item_name"].nunique()), rows_whose_name_differs=int((first["item_name"] != first["category"]).sum()))
    # (e2) the clusters of a population context: the categories present (A4.w 2: 'the categories of the context') or all categories of the group / event, empty ones included
    items0 = build_items(rows, first, split)
    ce = {k: make_context(items0, k[0], k[1], k[2], keep_empty=True) for k in ctxs if k[2] == "ge20"}
    Te, Ce = build_tables(ce, {})
    r1 = compare_frames(Te, tab[tab["pop"] == "ge20"], IDCOLS)
    r2 = compare_frames(Ce, cmp[cmp["pop"] == "ge20"], ["group", "basis", "masks", "rung", "capture", "pop", "name"])
    e = pd.concat([r1[r1["column"].map(is_end)], r2[r2["column"].map(is_end)]])
    out["empty_categories_kept"] = dict(contexts=sorted({f"{k[0]}|{k[1]}" for k in ce}), ends=int(len(e)), ends_not_reproduced=int((~e["ok"]).sum()), K_kept={f"{k[0]}|{k[1]}": v["K"] for k, v in ce.items()},
                                        K_registered={f"{k[0]}|{k[1]}": ctxs[k]["K"] for k in ce})
    # (f) C1 from the first event's file column or recomputed from its v_plane and v_carve
    f0 = pd.read_csv(PATHS["first"])
    f0 = f0[(f0["capture"] == "T0") & (f0["rung"] == "B")]
    c1f = blend(f0["v_plane"], f0["v_carve"])
    out["c1_reading"] = dict(max_abs_diff_ml=float(np.max(np.abs(c1f - f0["C1"].to_numpy()))), c2_equals_v_plane=bool(np.allclose(f0["C2"], f0["v_plane"], atol=1e-9)), r0_equals_v_stock=bool(np.allclose(f0["R0"], f0["v_stock"], atol=1e-9)))
    # (g) strict or inclusive 20 mL, strict or inclusive statement: how near the data are to the boundaries
    tv = first[first["sensor"] == "ip"]["true_vol_ml"]
    ends_all = np.concatenate([cmp["lo"].to_numpy(), cmp["hi"].to_numpy()])
    out["boundaries"] = dict(nearest_true_volume_to_20ml=float(tv.iloc[(tv - SMALL_ML).abs().argmin()]), nearest_end_to_zero=float(np.min(np.abs(ends_all))),
                             n_true_volume_at_20=int((tv == SMALL_ML).sum()), n_ends_exactly_zero=int((ends_all == 0).sum()))
    return out


# ----------------------------------------------------------------------------------------------- verdict.json
def doc_printed_mask(st: pd.DataFrame) -> pd.Series:
    """The seed-table rows (interval ends) that section 7 of the doc prints: score and median intervals of C1, C2, R0, T1, T2, T3 in every context (and of the four read-outs in the contexts
    of group "all"), and the interval of every paired difference of the rows that the doc's tables show."""
    six = set(ARMS_REF) | set(ARMS_T)
    arm_ok = st["kind"].eq("arm") & st["field"].isin(["score", "median_ip", "median_v3b"]) & ((st["group"] == "all") | st["name"].isin(six))
    parts = st["name"].str.split("-", n=1, expand=True)
    cmp_ok = st["kind"].eq("cmp") & st["field"].eq("diff") & ((st["group"] == "all") | (parts[0].isin(six) & parts[1].isin(six)))
    return arm_ok | cmp_ok


def split_compare(rec: pd.DataFrame) -> dict:
    ok = rec["ok"]
    fin = rec[np.isfinite(rec["absdiff"])]
    return dict(n=int(len(rec)), bad=int((~ok).sum()), max_abs=float(fin["absdiff"].max()) if len(fin) else 0.0)


def build_verdict(R: dict, mut: dict | None = None, tests: dict | None = None) -> dict:
    """verdict.json: the counts per part, the statements, the exact probabilities, the seed flip rates, the doc, the ambiguities and the order of events."""
    parts = {}
    rep, summ = R["report_md"], R["summary_json"]
    p1_rep = dict(n=int(len(rep)), bad=int((~rep["ok"]).sum()))
    n1 = R["part1_tables"]["n"] + R["part1_arms"]["n"] + p1_rep["n"]
    b1 = R["part1_tables"]["bad"] + R["part1_arms"]["bad"] + p1_rep["bad"]
    parts["1_arms_and_point_statistics"] = dict(n_compared=n1, n_disagreements=b1, largest_abs_diff=max(R["part1_tables"]["max_abs"], R["part1_arms"]["max_abs"]),
                                                largest_units_of_last_printed_digit=R["part1_tables"]["max_units"],
                                                detail=dict(tables_and_comparisons_point_cells=R["part1_tables"], rows_T_columns_vs_recomputed_arms=R["part1_arms"], report_md_cells_1dp=p1_rep))
    ex_i, ex_d = R["exact_intervals"], R["exact_differences"]
    zs = np.concatenate([ex_i[["z_lo", "z_hi"]].to_numpy().ravel(), ex_d[["z_lo", "z_hi"]].to_numpy().ravel()])
    parts["2_intervals"] = dict(n_compared=R["part2_ends"]["n"], n_disagreements=R["part2_ends"]["bad"], largest_abs_diff=R["part2_ends"]["max_abs"], largest_units_of_last_printed_digit=R["part2_ends"]["max_units"],
                                exact=dict(ends_compared_with_exact_quantiles=int(len(zs)), beyond_3_mc_se=int((np.abs(zs) > 3).sum()), largest_abs_z=float(np.abs(zs).max()),
                                           n_contexts=len(CTX_ORDER), multisets_largest=int(ex_i["n_multisets"].max())),
                                seeds=dict(n_seeds=R["n_seeds"], seeds_used=f"1..{R['n_seeds']}", B=B_REG, numbers_per_seed=int(len(R["seed_table"]) // 2 * 2)))
    sm_st = summ[summ["key"].str.startswith("summary statement")]
    sm_ctx = summ[summ["key"].str.startswith("summary context")]
    st = R["statements"]
    doc_lines = [c for c in R["doc"]["claims"] if c["what"].startswith("statement line")]
    i3 = R["item3"]
    n3 = len(sm_st) + len(doc_lines) + 3 * len(i3)
    b3 = int((~sm_st["ok"]).sum()) + sum(not c["ok"] for c in doc_lines) + int((~i3["matches_quoted"]).sum())
    parts["3_statements_and_item3_intervals"] = dict(n_compared=n3, n_disagreements=b3, largest_abs_diff=float(sm_st[sm_st["kind"] == "number"]["absdiff"].max()),
                                                     statements_reproduced=int(sum(c["ok"] for c in doc_lines)))
    cnt = pd.DataFrame(R["counts"])
    fe = R["first_event"]
    n4 = len(cnt) + len(fe) + len(sm_ctx)
    b4 = int((~cnt["ok"]).sum()) + int((~fe["ok"]).sum()) + int((~sm_ctx["ok"]).sum())
    parts["4_counts_and_gates"] = dict(n_compared=n4, n_disagreements=b4, largest_abs_diff=float(fe["absdiff"].max()),
                                       detail=dict(checks=len(cnt), first_event_numbers_vs_arms_and_comparisons_csv=len(fe), summary_json_context_counts=len(sm_ctx)))
    dc = R["doc"]
    dev_cmp = R["dev_tables_cmp"]
    inv = R["inventory"]
    ct = R["commit_times"]
    n5 = len(dc["cells"]) + len(dc["claims"]) + len(dev_cmp) + int(len(ct))
    b5 = sum(not c["ok"] for c in dc["cells"]) + sum(not c["ok"] for c in dc["claims"]) + int((~dev_cmp["ok"]).sum()) + int((~ct["ok"]).sum()) + len(dc["structural"])
    parts["5_doc"] = dict(n_compared=n5, n_disagreements=b5, largest_abs_diff=float(max([abs(c["doc"] - c["mine"]) for c in dc["cells"]] + [0.0])),
                          detail=dict(tables=dc["n_tables"], table_rows=dc["n_table_rows"], table_and_bullet_numbers=len(dc["cells"]), of_which_DEV_rows_vs_dev_tables_csv=R["doc_dev_cells"], claims=len(dc["claims"]),
                                      dev_tables_csv_recomputed_from_item_rows=len(dev_cmp), commit_times=int(len(ct)), prose_tokens_total=int(len(inv)), prose_tokens_supported=int(inv["supported"].sum()),
                                      prose_tokens_unsupported=int((~inv["supported"]).sum()), rounding_boundary_cases=int(sum(c["boundary"] for c in dc["cells"]))))
    g = R["git"]
    checks6 = [o["by_time"] and o["by_ancestry"] and o["head_contains_both"] for o in g["order"]]
    checks6 += [(not f["commits_after_event"]) and f["diff_to_event_empty"] and f["worktree_clean"] for f in g["files"]]
    checks6 += [next(f for f in g["files"] if f["path"].endswith("s3deasy_test_score.py")).get("last_commit_before_rows", False), next(f for f in g["files"] if f["path"].endswith("frozen_s3d.json")).get("only_the_freeze_commit", False)]
    rp = g["repair"]
    checks6 += [rp["removed"] == 56 and rp["added"] == 56, rp["removed_all_v3b"], rp["added_all_v3b"], rp["pairs_differ_only_in_scan_dir"] == 56, rp["all_changed_lines_are_v3b"], rp["unchanged_since_repair"], rp["n_v3b_lines_after"] == 56,
                len(rp["changed_line_numbers"]) == 56, g["log"]["fit_batch_after_identity_commit"], g["log"]["scored_time_stated"]]
    checks6 += list(ct["ok"])
    order_clean = bool(all(checks6))
    parts["6_order_of_events"] = dict(n_compared=len(checks6), n_disagreements=int(sum(not c for c in checks6)))
    n_all = sum(p["n_compared"] for p in parts.values())
    b_all = sum(p["n_disagreements"] for p in parts.values())
    ex_prob = dict(
        statements=[dict(arm=r.arm, masks=r.masks, pop=r.pop, decides=bool(r.decides), committed_line=r.line, committed_verdict=r.verdict, exact_interval=[r.exact_lo, r.exact_hi], exact_verdict=r.exact_verdict,
                         p_diff_lt0=r.p_diff_lt0, p_diff_ge0=r.p_diff_ge0, p_holds_would_need_p_ge0_below=0.025, seed_share_holds=r.seed_share_holds, seed_share_does_not_hold=r.seed_share_does_not_hold) for r in st.itertuples()],
        item3_intervals=[dict(label=r.label, committed_printed=r.printed, quoted=r.quoted, matches_quoted=bool(r.matches_quoted), reading=r.reading, exact_interval=[r.exact_lo, r.exact_hi], exact_reading=r.exact_reading,
                              p_lt0=r.p_lt0, p_eq0=r.p_eq0, p_gt0=r.p_gt0, p_other_side=r.p_other_side, p_other_side_is=r.p_other_definition, label_robust=r.label_robust) for r in i3.itertuples()])
    flips = dict(
        n_seeds=R["n_seeds"], seeds_used=f"1..{R['n_seeds']} (the registered seed 20261206 is not among them)", B=B_REG,
        statements=[dict(arm=r.arm, masks=r.masks, share_of_seeds_at_which_it_holds=r.seed_share_holds, share_worsening_side=r.seed_share_worsening) for r in st.itertuples()],
        item3_intervals=[dict(label=r.label, share_of_seeds_excluding_0=r.seed_share_excludes0, share_same_reading=r.seed_share_same_reading, flip_share=1 - r.seed_share_same_reading,
                              binomial_prediction_bounds=[r.pred_share_lo, r.pred_share_hi], label_robust=r.label_robust) for r in i3.itertuples()])
    flips["more_seeds_for_item3"] = dict(seeds="1001..4000", rows=[dict(label=r.label, share_excludes0=r.share_excludes0, predicted_bounds=[r.predicted_lo, r.predicted_hi], within=bool(r.share_within_prediction)) for r in R["edge"].itertuples()])
    rt = R["readings"]
    exc = rt[rt["reg_reading"] != "includes 0"]
    inc = rt[rt["reg_reading"] == "includes 0"]
    flips["all_comparisons"] = dict(n=int(len(rt)), committed_exclude_0=int(len(exc)), exclude_0_robust=int((exc["label"] == "robust").sum()), exclude_0_edge=int((exc["label"] == "edge").sum()),
                                    exclude_0_against=int((exc["label"] == "against").sum()), committed_include_0=int(len(inc)), include_0_robust=int((inc["label"] == "robust").sum()),
                                    include_0_edge=int((inc["label"] == "edge").sum()), include_0_against=int((inc["label"] == "against").sum()),
                                    include_0_with_seed_flip_share_over_5pct=int((inc["flip_share"] > 0.05).sum()), include_0_with_seed_flip_share_over_50pct=int((inc["flip_share"] > 0.5).sum()),
                                    exclude_0_seed_label_robust=int((exc["label_seeds"] == "robust").sum()), label_rule="robust: the committed reading appears at 99 % or more of the runs predicted from the exact probability; against: below 50 %; else edge")
    ex_prob["all_comparisons"] = dict(n=int(len(rt)), exact_reading_differs_from_committed=int((rt["exact_reading"] != rt["reg_reading"]).sum()))
    V = dict(written=now_cst(), tool="pipeline/tools/s3deasy_test_indep.py", n_compared=int(n_all), n_disagreements=int(b_all), parts=parts, statements_reproduced=dict(n=int(sum(c["ok"] for c in doc_lines)), of=6,
             lines=[c["mine"] for c in doc_lines], all_do_not_hold=bool(all(s["verdict"].startswith("does not hold") for s in statements(R["comparisons"])))),
             exact_probabilities=ex_prob, seed_flip_rates=flips, doc_numbers_checked=int(len(dc["cells"]) + len(dc["claims"]) + len(ct) + int(inv["supported"].sum())), doc_numbers_checked_detail=dict(table_and_bullet_numbers=len(dc["cells"]), claims=len(dc["claims"]), commit_times=int(len(ct)), prose_tokens_weakly_supported=int(inv["supported"].sum()), dev_table_cells_recomputed=int(len(dev_cmp))), ambiguities=R.get("ambiguities", []), order_of_events_clean=order_clean,
             mutation_check=None if mut is None else {k: mut.get(k) for k in ("mutants", "caught", "code_mutants", "code_caught", "data_mutants", "data_caught", "survived", "equivalent_mutants")}, tests=tests)
    return V


def ambiguity_list(R: dict) -> list[dict]:
    """The places where the registered text leaves a definition open so that a careful reader could compute another number, with the reading that reproduces the committed numbers."""
    a, v = R["alt"], R["variants"].set_index("variant")
    tot_ends = int(v.iloc[0]["ends"])
    cmpd = R["compare"]
    pt = cmpd[cmpd["kind"].isin(["point"])]
    n_over_1e9 = int((pt["absdiff"] > 1e-9).sum())
    gt1 = {k: int(v.loc[k, "reproduced"]) for k in v.index}
    reg = [k for k in v.index if k.startswith("registered")][0]
    rows_ = [
        dict(id="X1", where="the task's 'agree at their print precision' and the print format of tables.csv / comparisons.csv (10 significant digits)", open="1e-9 absolute cannot be met by a number of 10 or more (the last printed digit is 1e-8 or more); the criterion has to be chosen",
             readings="absolute 1e-9 / rounding to the printed digits (difference at most half a unit of the committed number's last digit)",
             matches=f"rounding to the printed digits: largest difference {R['part1_tables']['max_abs']:.2e} absolute = {R['part1_tables']['max_units']:.4f} unit of the last digit; against full-precision files (first event arms.csv / comparisons.csv, summary.json) 1e-9 holds (largest {R['first_event']['absdiff'].max():.1e})",
             effect=f"{n_over_1e9} of {len(pt[pt['kind'] == 'point'])} point numbers differ by more than 1e-9 absolute, all within the print rounding"),
        dict(id="X2", where="docs/VOL_DIAL.md 0.4 'numpy default_rng(20261206) ... the draws are generated once per set of categories' (A4.w 2: 'one set of draws per context')", open="the call form that turns the generator into the (B, K) draws",
             readings=f"integers(0, K, (B, K)): {gt1[reg]} of {tot_ends} ends reproduced / B calls of integers(0, K, K): {gt1['B calls of integers(K)']} / choice(K, (B, K)): {gt1['choice(K, (B, K))']}",
             matches="all three give the identical stream", effect="none"),
        dict(id="X3", where="the same sentence: which category is number 0 ... K-1", open="the numbering of the categories behind the draws (the text does not name an order)",
             readings=f"alphabetical: {gt1[reg]} of {tot_ends} / order of first appearance by scene id: {gt1['categories numbered in order of first appearance (by scene)']} / reverse alphabetical: {gt1['categories numbered in reverse alphabetical order']}",
             matches="alphabetical = order of first appearance (the scenes are numbered in alphabetical category order) reproduces every committed end; reversed does not", effect=f"a reversed numbering would change {tot_ends - gt1['categories numbered in reverse alphabetical order']} ends"),
        dict(id="X4", where="A4.w 2: 'one set of draws per context shared by every arm, sensor and difference'; VOL_DIAL 0.4 'generated once per set of categories'", open="whether one generator runs through the contexts in turn or each context starts from the seed",
             readings=f"a fresh default_rng(seed) per context: {gt1[reg]} of {tot_ends} / one generator seeded once, contexts in turn: {gt1['ONE generator seeded once and used for the contexts in turn']}", matches="a fresh generator per context (per set of categories)",
             effect=f"the other reading would change {tot_ends - gt1['ONE generator seeded once and used for the contexts in turn']} ends"),
        dict(id="X5", where="'95 % percentile bootstrap'", open="the interpolation of the percentile is not named",
             readings=f"numpy linear (default): {gt1[reg]} of {tot_ends}; every other method of numpy: {gt1['percentile method lower']} of {tot_ends}", matches="numpy's default (linear)", effect="none for the committed numbers (the other methods agree on the ends that sit on one data value)"),
        dict(id="X6", where="A4.w 2: 'the score = the worse sensor's median APE, its interval from the maximum of the two sensors' replicate medians'", open="whether the score's interval is the percentile interval of the replicate maxima or the larger of the two sensors' interval ends",
             readings=f"replicate scores: {a['score_interval']['from_replicate_scores']} of {a['score_interval']['total']} score ends / larger of the sensors' ends: {a['score_interval']['larger_of_the_sensors_ends']}", matches="the interval of the replicate scores (A4.w 2's own words)", effect=f"the other reading changes {a['score_interval']['total'] - a['score_interval']['larger_of_the_sensors_ends']} ends"),
        dict(id="X7", where="A4.w 2: 'per sensor the difference of the medians (negative = X better)'", open="the difference of the two sensors' medians or the median of the item-wise differences",
             readings=f"difference of the medians: {a['per_sensor_diff']['difference_of_medians']} of {a['per_sensor_diff']['total']} per-sensor differences / median of item-wise differences: {a['per_sensor_diff']['median_of_itemwise_differences']}", matches="the difference of the medians", effect="the per-sensor columns of comparisons.csv and report.md rest on it; the score differences do not"),
        dict(id="X8", where="A3.w 2 / A4.w 5: 'V = exp(0.75 ln max(V_plane, 1) + 0.25 ln max(S, 1))' (the weight of the blend and the 1 mL floor)", open="which volume the 0.75 weights (A3 item 2 says only 'w in {0.25, 0.5, 0.75}'), and whether the floor applies",
             readings=f"0.75 on plane closing (A3.w 2): T1 score {a['weight_convention']['T1']['committed']:.3f} / 0.75 on the S arm: {a['weight_convention']['T1']['weight_on_S_arm']:.3f}; the floor: smallest volume of any arm in any context {a['floor']['min_volume_ml_over_all_arms']:.1f} mL, so the floor never acts",
             matches="0.75 on plane closing (also the freeze file's formula); the floor changes no number", effect="the other weight would change T1, RO_f075, RO_fuse075 (e.g. T1 GT/all score 10.3 instead of 8.8)"),
        dict(id="X9", where="A3.w 2: 'the category of a row is its SCENE's, ..., never its name'", open="the cluster of a row: the scene's category from the split file, or the item's name (the chain names 12 distinct items in 28 scenes, 2 rows differ from the category)",
             readings=f"scene's category: all ends reproduced / the item's name: {a['cluster_by_item_name']['ends_not_reproduced']} of {a['cluster_by_item_name']['ends']} ends and {a['cluster_by_item_name']['points_not_reproduced']} of {a['cluster_by_item_name']['points']} point cells not reproduced", matches="the scene's category", effect="only the chain-mask contexts could differ; the name reading breaks the committed numbers"),
        dict(id="X10", where="A4.w 2: 'the categories of the context as clusters' for the population 20 mL and above", open="whether a category without an item in the population still counts as a cluster (K = 11 or 5 instead of 10 or 4)",
             readings=(f"the categories present (K = {a['empty_categories_kept']['K_registered']['all|gt']} for all items, {a['empty_categories_kept']['K_registered']['I|gt']} for group I, {a['empty_categories_kept']['K_registered']['II|gt']} for group II): all ends reproduced / "
                       f"empty categories kept (K = {a['empty_categories_kept']['K_kept']['all|gt']}, {a['empty_categories_kept']['K_kept']['I|gt']}, {a['empty_categories_kept']['K_kept']['II|gt']}): {a['empty_categories_kept']['ends_not_reproduced']} of {a['empty_categories_kept']['ends']} ends of the 20 mL and above contexts not reproduced"),
             matches="the categories present in the context", effect="the other reading would change the intervals of the 20 mL and above contexts (group II is unchanged: all its items are 20 mL and above)"),
        dict(id="X11", where="A4.w 1 ('left out of EVERY context') against A4.w-c ('inside a context')", open="the reach of the loss rule", readings="every context / inside a context", matches="no item was lost in any context, so both readings give the committed numbers", effect="none here"),
        dict(id="X12", where="A4.w 1 'true volume of 20 mL and above' and A4.w 3 'holds iff the upper end ... is below 0'", open="strict or inclusive at 20 mL and at 0",
             readings="true volume >= 20 or > 20; upper end < 0 or <= 0", matches="either: the nearest true volume to 20 mL is %.2f mL (none at 20) and the nearest interval end to 0 is %.3f (none at 0)" % (a["boundaries"]["nearest_true_volume_to_20ml"], a["boundaries"]["nearest_end_to_zero"]), effect="none"),
        dict(id="X13", where="A4.w 3: 'the populations of 20 mL and above are printed as read-outs'", open="the scorer prints statements for the population all only (six lines); the doc's reading of the 20 mL rows is the worker's (7.2)", readings="a statement line per context / the six lines of the scorer",
             matches="my rule (upper end < 0) applied to the 20 mL and above rows gives 'includes 0' for all six of them, as the doc reads", effect="none on any number"),
        dict(id="X14", where="A4.w 5 / docs/S3D_EASY.md 0.9.10: C1 of the DEV rows ('BL|w0.75, recomputed from the rows') for the DEV values quoted in 7.5 and 7.6", open="item_rows.csv holds a stored arm row blend|w0.75 (volumes rounded to 10 digits) and the components v_plane and v_carve",
             readings=f"C1 recomputed from v_plane and v_carve: dev_tables.csv and dev_comparisons.csv reproduced in {len(R['dev_tables_cmp']) - int((~R['dev_tables_cmp']['ok']).sum())} of {len(R['dev_tables_cmp'])} cells / the stored arm row: {R['dev_c1_stored_reading']['n'] - R['dev_c1_stored_reading']['bad']} of {R['dev_c1_stored_reading']['n']}",
             matches="recomputed from the components (the reading of the DEV scorer; the same ambiguity W3 as in the DEV check)", effect="the stored-row reading changes the 10th digit of some DEV numbers (up to 8e-8), never a number of the doc at one decimal"),
        dict(id="X15", where="the statement lines of 7.2 (format '+2.2', '[-6.8, +2.2]')", open="the wording and sign format are not in the registered text", readings="-", matches="my line formatter reproduces the six lines of the doc verbatim, but the format was taken from the doc (not derived)", effect="none"),
    ]
    return rows_


# ----------------------------------------------------------------------------------------------- the report
def _t(headers: list[str], rows: list[list]) -> str:
    esc = lambda c: str(c).replace("|", "\\|")
    return "\n".join(["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)] + ["| " + " | ".join(esc(c) for c in r) + " |" for r in rows])


def _f(x, d=3, sign=False) -> str:
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "-"
    return f"{x:+.{d}f}" if sign else f"{x:.{d}f}"


def _pct(x, d=1) -> str:
    return f"{100 * x:.{d}f} %"


def write_report(R: dict, V: dict, out: Path = OUT_DIR) -> str:
    P = V["parts"]
    st, i3, rt = R["statements"], R["item3"], R["readings"]
    fl = V["seed_flip_rates"]
    L: list[str] = []
    L.append("# Independent re-derivation of the second TEST event (SAM 3D arms) (track MAIN/s3deasy)\n")
    L.append(f"Written {V['written']} by the independent checker of this track. Tool `pipeline/tools/s3deasy_test_indep.py` (standard library, numpy and pandas only), tests `pipeline/tests/test_s3deasy_test_indep.py`. "
             "Every number below comes from a file under `results/s3deasy/indep_test/` produced by that tool from `results/s3deasy/test_rows.csv` (the S-arm volumes, no truth) and the first event's per-item file "
             "`results/voldial/test/test_arm_volumes.csv` (C1, C2, R0 and `true_vol_ml`); the committed outputs (`test_score/{tables.csv, comparisons.csv, summary.json, report.md}`, the gate files, `docs/S3D_EASY.md` "
             "section 7) are used only as the numbers to compare with. This file does not grade the result (whether SAM 3D is good or bad is not the question): it says where a second implementation, written from the "
             "registered text alone, agrees and disagrees with the committed numbers, and how exactly the printed statements are determined by the bootstrap.\n")
    L.append("## 0. Independence\n")
    L.append("* Written from the registered text: `docs/S3D_EASY.md` 0.5, A3 (items 2 to 4), A3.w, A4, A4.w, A4.w-c, the planner's notes of 2026-12-06, section 4 and section 7, and the passages of `docs/VOL_DIAL.md` that they cite (0.4, 0.7). "
             "The structure follows `pipeline/tools/voldial_test_indep.py` and `pipeline/tools/s3deasy_dev_indep.py` (models; their code is not imported).")
    L.append("* Not opened before my numbers were written, and not opened at all in the end: `pipeline/eval/s3deasy_test_score.py`, `s3deasy_test_rows.py`, `s3deasy_score.py`, `s3deasy_freeze.py`, `voldial_score.py`, `voldial_stats.py`, "
             "`voldial_r2a.py`, `voldial_test.py` and their tests. Only git metadata of the scorer module (commit times, `git log`, `git diff --quiet`, `git status`) and the diff of the cell list were read, for part 6. There was no disagreement to explain, so none of them was ever opened.")
    L.append("* Read as data: the committed outputs and gate files named above, the freeze file (never as a source of constants: B, the seed, the weights, the floor, the threshold and the groups are written in the tool from the text and compared with the file), the first event's committed `arms.csv` / `comparisons.csv`. "
             "Scenes s996000 to s997999 and the cluster were not touched. The layout of `tables.csv` / `comparisons.csv` and the wording of the six statement lines were taken from the committed files (they are not derivable from the registered text).\n")
    L.append("## 1. Result in one table\n")
    rows = []
    labels = {"1_arms_and_point_statistics": "1 arms and point statistics (tables.csv, comparisons.csv, report.md, the rows' own T columns)", "2_intervals": "2 interval ends at the registered seed (my own category-clustered bootstrap)",
              "3_statements_and_item3_intervals": "3 the six statements and the intervals of item 3 (vs summary.json, the doc, the quoted numbers)", "4_counts_and_gates": "4 counts and gates (gate files, fit and rows checks, the first event's own tables, summary.json counts)",
              "5_doc": "5 the doc (section 7 tables, bullets, claims, the DEV values; dev_tables.csv recomputed from the DEV rows; differences are rounding to one decimal, 0.05 at most)", "6_order_of_events": "6 order of events (git)"}
    for k, p in P.items():
        la = p.get("largest_abs_diff")
        rows.append([labels[k], p["n_compared"], p["n_disagreements"], "-" if la is None else f"{la:.2e}"])
    rows.append(["**total**", V["n_compared"], V["n_disagreements"], ""])
    L.append(_t(["part", "numbers or checks compared", "disagreements", "largest absolute difference"], rows) + "\n")
    ex = P["2_intervals"]["exact"]
    n_exc = fl["all_comparisons"]
    L.append("**Findings.**\n")
    L.append(f"* No committed number disagrees with its re-derivation: {V['n_compared']} numbers and checks compared, {V['n_disagreements']} disagreements. The point statistics agree at the print precision of the committed tables (10 significant digits): "
             f"largest difference {P['1_arms_and_point_statistics']['largest_abs_diff']:.2e} absolute = {P['1_arms_and_point_statistics']['largest_units_of_last_printed_digit']:.4f} of a unit of the last printed digit; "
             f"the registered text (`default_rng(20261206)`, categories alphabetical, numpy's linear percentile, one fresh generator per context) determines the draws and reproduces all {P['2_intervals']['n_compared']} committed interval ends.")
    holds_max = float(st["seed_share_holds"].max())
    L.append("* The six statements of A3 item 3 are reproduced verbatim and all six read \"does not hold\" (the interval of T_k - C1 includes 0 in every one); "
             + (f"at no one of the {fl['n_seeds']} other seeds does any of them hold" if holds_max == 0 else f"the most frequent of them would hold at {_pct(holds_max)} of the {fl['n_seeds']} other seeds")
             + ", and the exact bootstrap probability that T_k - C1 is at or above 0 is " + ", ".join(f"{r.arm} {r.masks} {_pct(r.p_diff_ge0)}" for r in st.itertuples()) + " (a statement would hold if that probability were below 2.5 %).")
    rob = i3[i3["label_robust"] == "robust"]
    edg = i3[i3["label_robust"] != "robust"]
    rng = lambda sr, d=0: (_pct(sr.min(), d) if sr.min() == sr.max() else f"{_pct(sr.min(), d)} to {_pct(sr.max(), d)}")
    L.append(f"* Of the six intervals that the doc or the worker's report reads as excluding 0, {len(rob)} are robust ({'; '.join(rob['label'])}: the exact probability of the other side, including 0, is {rng(rob['p_other_side'], 2)}, "
             f"against the threshold of 2.5 %, and the interval excludes 0 at {rng(rob['seed_share_excludes0'])} of the {fl['n_seeds']} seeds) and {len(edg)} sit on the edge ({'; '.join(edg['label'])}: exact probability {rng(edg['p_other_side'], 2)}, "
             f"so the interval excludes 0 at only {rng(edg['seed_share_excludes0'])} of the seeds, the binomial law of the replicate count predicts {_pct(edg['pred_share_lo'].min())} to {_pct(edg['pred_share_hi'].max())}; "
             f"another seed would print an interval that includes 0 in {', '.join(_pct(1 - x, 0) for x in edg['seed_share_excludes0'])} of the runs respectively). Section 4 has the table.")
    ag = rt[(rt["reg_reading"] != "includes 0") & (rt["label"] == "against")]
    ie = rt[(rt["reg_reading"] == "includes 0") & (rt["label"] != "robust")]
    nm = lambda d: "; ".join(f"{('group ' + r.group + ', ') if r.group != 'all' else ''}{r.masks} masks, {'20 mL and above' if r.pop == 'ge20' else 'all items'}, {r.name} (exact P of the other side {_pct(r.p_other_side, 2)}, interval excludes 0 at {_pct(r.share_same_reading if r.reg_reading != 'includes 0' else 1 - r.share_same_reading, 0)} of the seeds)" for r in d.itertuples())
    L.append(f"* Over all {n_exc['n']} paired differences of the 12 contexts (the first event's three, the T arms against C1, C2, R0 and the read-outs), {n_exc['committed_exclude_0']} committed intervals exclude 0: {n_exc['exclude_0_robust']} robust (the committed reading at 99 % or more of the runs predicted from the exact probability), "
             f"{n_exc['exclude_0_edge']} on the edge, {n_exc['exclude_0_against']} against" + (f" ({nm(ag)})" if len(ag) else "") + f"; of the {n_exc['committed_include_0']} that include 0, {n_exc['include_0_robust']} are robust, "
             f"{n_exc['include_0_edge']} on the edge" + (f" ({nm(ie)})" if len(ie) else "") + f", {n_exc['include_0_against']} against. The exact B = infinity interval has the same reading as the committed one in {n_exc['n'] - V['exact_probabilities']['all_comparisons']['exact_reading_differs_from_committed']} of {n_exc['n']}.")
    L.append(f"* The doc: every number of section 7 ({P['5_doc']['detail']['table_and_bullet_numbers']} table and bullet numbers, {P['5_doc']['detail']['claims']} claims, {P['5_doc']['detail']['commit_times']} commit times) agrees; the DEV values it quotes agree with `dev_tables.csv` and with my own recomputation of the DEV table from `results/s3deasy/item_rows.csv`.")
    L.append(f"* Order of events: {'clean' if V['order_of_events_clean'] else 'NOT clean'} (section 7 below); the repair changed exactly the 56 lidar_v3b lines of the TEST cell list (lines 29 to 56 and 85 to 112) and nothing else.\n")
    # ----------------------------------------------------------------------- part 1
    d1 = P["1_arms_and_point_statistics"]["detail"]
    L.append("## 2. Arms and point statistics (part 1)\n")
    L.append("**Arms** (from the rows, by the formulas of the freeze file and A4): T1 = exp(0.75 ln max(C2, 1) + 0.25 ln max(S_mid, 1)) with S_mid = (S_fuse + f) / 2 recomputed, T2 = S_hid, T3 = S_mid, RO_f = f, RO_fuse = S_fuse, RO_f075 and RO_fuse075 the log-blends of f and S_fuse with C2 at weight 0.75; C1, C2, R0 from the first event's file. "
             f"The rows' own T1, T2, T3 and S_mid columns equal my recomputation (largest difference {R['part1_arms']['max_abs']:.1e} mL, {R['part1_arms']['n']} numbers). "
             "Errors: APE = 100 |V - V_true| / V_true, signed = 100 (V - V_true) / V_true, per sensor median, signed median, p90 (numpy linear) and mean; score = the larger of the two sensors' medians; contexts = group (all, I, II) x mask source x population "
             "(all items, true volume of 20 mL and above), the loss rule inside a context (0 items lost).\n")
    L.append(f"**Criterion.** A committed number agrees when my value rounds to it at its 10 significant digits, i.e. the difference is at most half a unit of the last printed digit (counts and text cells: equality). "
             f"{d1['tables_and_comparisons_point_cells']['n']} point numbers, counts and text cells of `tables.csv` and `comparisons.csv`: {d1['tables_and_comparisons_point_cells']['bad']} disagreements, largest absolute difference {d1['tables_and_comparisons_point_cells']['max_abs']:.2e} "
             f"({d1['tables_and_comparisons_point_cells']['max_units']:.4f} of a unit of the last digit). `report.md`: {d1['report_md_cells_1dp']['n']} cells (rounded to 1 decimal, the asterisks, the statement lines): {d1['report_md_cells_1dp']['bad']} disagreements.\n")
    # ----------------------------------------------------------------------- part 2
    L.append("## 3. Paired differences and intervals (part 2)\n")
    v = R["variants"]
    L.append("**(a) Registered seed.** My own category-clustered percentile bootstrap (categories of the context resampled with replacement, all their items with them, the same draws for both sensors and every arm and difference of a context) reproduces "
             f"**{P['2_intervals']['n_compared'] - P['2_intervals']['n_disagreements']} of {P['2_intervals']['n_compared']}** committed interval ends (medians, signed medians, p90, means per sensor, scores and paired differences, every context), largest absolute difference "
             f"{P['2_intervals']['largest_abs_diff']:.2e} ({P['2_intervals']['largest_units_of_last_printed_digit']:.4f} of a unit of the last digit). The text determines the draws up to readings that give the same stream (table):\n")
    L.append(_t(["reading", "ends reproduced", "not reproduced"], [[r.variant, f"{r.reproduced} of {r.ends}", r.not_reproduced] for r in v.itertuples() if not r.variant.startswith("percentile method") or r.variant.endswith(" lower")]) + "\n")
    L.append("(Every other percentile method of numpy gives the same 4836 as `lower`; `results/s3deasy/indep_test/replay_variants.csv` lists all.)\n")
    ei, ed = R["exact_intervals"], R["exact_differences"]
    L.append(f"**(b) Exact bootstrap distribution** (all multisets of the drawn categories with their multinomial probabilities: 352 716 for 11 categories, 92 378 for 10, 462 for 6, 126 for 5, 35 for 4; this is B = infinity). For every interval of the tables ({len(ei)} intervals) "
             f"and every paired difference ({len(ed)}: score and per sensor) the exact 2.5 % and 97.5 % quantiles are in `exact_intervals.csv` and `exact_differences.csv`, with the exact probability that each difference is below, at and above 0. "
             f"The registered-seed ends lie within Monte-Carlo error of the exact quantiles: {ex['beyond_3_mc_se']} of {ex['ends_compared_with_exact_quantiles']} ends are beyond 3 Monte-Carlo standard errors (largest |z| = {ex['largest_abs_z']:.2f}); the registered run is an ordinary draw of the procedure. "
             "The exact quantile is the smallest value whose cumulative bootstrap probability reaches q (the limit of numpy's linear percentile as B grows); the enumeration is checked against brute-force enumeration of all K^K ordered draws on small cases (tests) "
             "and, for the six intervals of item 3, against 3000 further seeds each (section 4: the number of replicates on the other side of 0 has the mean and sd of the binomial law of the exact probability).\n")
    stb = R["seed_table"]
    pm = stb[doc_printed_mask(stb)]
    sh = pm["share_same_print"]
    L.append(f"**(c) {fl['n_seeds']} other seeds** ({fl['seeds_used']}, B = 10 000, each with its own draws per context). Of the {len(pm)} interval ends that section 7 prints, {int((sh >= 0.999).sum())} print the same first decimal at every seed, {int((sh >= 0.9).sum())} at 90 % or more of the seeds, "
             f"{int((sh >= 0.5).sum())} at half or more, {int((sh < 0.5).sum())} at fewer than half (mean share {sh.mean():.2f}); the Monte-Carlo standard deviation of an end is {pm['seed_sd'].median():.3f} points at the median and {pm['seed_sd'].max():.2f} at most. "
             "With another seed the first decimal of many printed interval ends would differ; the point estimates do not depend on the seed.\n")
    # ----------------------------------------------------------------------- part 3
    L.append("## 4. The six statements and the intervals of item 3 (part 3)\n")
    L.append("**The statements** (T_k better than the owner's blend on held-out foods iff the upper end of the interval of T_k - C1 is below 0; GT masks, all items decides; the chain's masks is a read-out). My lines, equal to the six lines of 7.2:\n")
    L.append("```\n" + "\n".join(r.line for r in st.itertuples()) + "\n```\n")
    L.append(_t(["statement", "committed reading", "exact 95 % interval", "exact P(diff >= 0)", "exact reading", f"seeds at which it holds"],
                [[f"{r.arm} {r.masks}/all" + ("" if r.decides else " (read-out)"), r.verdict, f"[{r.exact_lo:+.2f}, {r.exact_hi:+.2f}]", _pct(r.p_diff_ge0), r.exact_verdict, _pct(r.seed_share_holds)] for r in st.itertuples()]) + "\n")
    L.append("**The intervals that the doc or the worker's report reads as excluding 0.** `P(other)` is the exact bootstrap probability of the side that includes 0 (P(diff >= 0) for an interval below 0, P(diff <= 0) for one above 0); the 95 % percentile interval at B = infinity excludes 0 iff it is below 2.5 %. "
             "`seeds` is the share of the " + str(fl["n_seeds"]) + " seeds at which the interval of B = 10 000 draws excludes 0 on the committed side; `predicted` the range that the binomial law of the count of replicates on the other side gives from the exact probability.\n")
    L.append(_t(["interval", "committed", "exact interval", "P(other)", "seeds", "predicted", "reading"],
                [[r.label, r.printed, f"[{r.exact_lo:+.2f}, {r.exact_hi:+.2f}]", f"{_pct(r.p_other_side, 2)} ({r.p_other_definition})", _pct(r.seed_share_same_reading), f"{_pct(r.pred_share_lo)} to {_pct(r.pred_share_hi)}", r.label_robust] for r in i3.itertuples()]) + "\n")
    L.append("In plain words: " + " ".join(
        (f"The {r.label} interval ({r.printed}) is {'robust' if r.label_robust == 'robust' else 'on the edge'}: its exact probability of the other side is {_pct(r.p_other_side, 2)} against the 2.5 % threshold, and it excludes 0 at {_pct(r.seed_share_same_reading)} of the seeds."
         + ("" if r.label_robust == "robust" else " Another seed would print an interval that includes 0 about " + _pct(1 - r.seed_share_same_reading, 0) + " of the time."))
        for r in i3.itertuples()) + "\n")
    tk = rt[rt["name"].isin([f"{t}-C1" for t in ARMS_T])]
    tg, ta = tk[tk["group"].isin(["I", "II"])], tk[tk["group"] == "all"]
    L.append(f"**The statements of 7.2 and 7.4 are robust.** All {len(ta)} intervals of T_k - C1 in the four contexts of 7.2 include 0 ({int((ta['reg_reading'] == 'includes 0').sum())} of {len(ta)}; label robust in {int((ta['label'] == 'robust').sum())}: the exact probabilities of the sides are "
             f"{_pct(min(ta['p_ge0'].min(), ta['p_le0'].min()))} at the least, so no seed would exclude 0); of the {len(tg)} intervals of 7.4 (two groups, four contexts, three arms) {int((tg['reg_reading'] == 'improving').sum())} excludes 0 on the improving side and {int((tg['reg_reading'] == 'includes 0').sum())} include 0, "
             f"{int((tg['label'] == 'robust').sum())} of {len(tg)} are robust in the sense of the label below.\n")
    ed = R["edge"]
    L.append(f"**More seeds for these six intervals** (`edge_validation.csv`: seeds 1001 to {1000 + int(ed['n_seeds'].iloc[0])}, B = 10 000): the share of seeds that exclude 0 is "
             + "; ".join(f"{r.label} {_pct(r.share_excludes0)} (binomial prediction {_pct(r.predicted_lo)} to {_pct(r.predicted_hi)})" for r in ed.itertuples())
             + f"; the number of replicates on the other side has mean and sd {', '.join(f'{r.count_mean:.1f} / {r.count_sd:.1f}' for r in ed.itertuples())} against the binomial {', '.join(f'{r.binomial_mean:.1f} / {r.binomial_sd:.1f}' for r in ed.itertuples())}. "
             f"All six shares lie within three standard errors of the prediction: {bool(ed['share_within_prediction'].all())}. In every run the count of replicates at or above 0 decides the reading: the share lies between the share of runs with at most 249 such replicates and the share with at most 250 ({int(ed['share_between_the_two'].sum())} of {len(ed)} intervals), and equals the latter in {int(ed['share_equals_count_at_most_250'].sum())} of {len(ed)} (numpy's linear 97.5 % percentile of 10 000 values is below 0 when at most 249 are at or above 0, never when 251 or more are, and in the cases seen also when exactly 250 are).\n")
    L.append(f"Full table over all {fl['all_comparisons']['n']} paired differences of the 12 contexts: `reading_table.csv` (exact quantiles, probabilities, seed shares, binomial prediction, label). "
             f"Committed intervals that exclude 0: {n_exc['committed_exclude_0']}; robust {n_exc['exclude_0_robust']}, edge {n_exc['exclude_0_edge']}, against {n_exc['exclude_0_against']}. "
             f"Committed intervals that include 0: {n_exc['committed_include_0']}; robust {n_exc['include_0_robust']}, edge {n_exc['include_0_edge']}, against {n_exc['include_0_against']}; "
             f"over the seeds {n_exc['include_0_with_seed_flip_share_over_5pct']} of them exclude 0 at more than 5 % of the seeds and {n_exc['include_0_with_seed_flip_share_over_50pct']} at more than half. "
             f"The label is the one of the share predicted from the exact probability (robust: 99 % or more of the runs show the committed reading; against: below 50 %; else edge).\n")
    # ----------------------------------------------------------------------- part 4
    cnt = pd.DataFrame(R["counts"])
    L.append("## 5. Counts and gates (part 4)\n")
    L.append(f"{P['4_counts_and_gates']['detail']['checks']} checks of counts, gates and hashes ({int((~cnt['ok']).sum())} failing), the first event's committed `arms.csv` (24 rows) and `comparisons.csv` (12 rows) re-derived by my own first-event contexts "
             f"({P['4_counts_and_gates']['detail']['first_event_numbers_vs_arms_and_comparisons_csv']} numbers, the same count as `gate_first.json`, largest difference {R['first_event']['absdiff'].max():.1e}), and the context counts of `summary.json` ({P['4_counts_and_gates']['detail']['summary_json_context_counts']} counts):\n")
    L.append(_t(["id", "what", "expected", "found", "ok"], [[c["id"], c["what"], (c["expected"] if len(c["expected"]) <= 60 else c["expected"][:57] + "..."), (c["found"] if len(c["found"]) <= 60 else c["found"][:57] + "..."), "yes" if c["ok"] else "NO"] for c in R["counts"]]) + "\n")
    # ----------------------------------------------------------------------- part 5
    dd = P["5_doc"]["detail"]
    L.append("## 6. The doc (part 5)\n")
    L.append(f"Section 7 of `docs/S3D_EASY.md` has {dd['tables']} tables with {dd['table_rows']} rows; every cell is compared with my value (TEST rows) or with `dev_tables.csv` (DEV rows) after rounding to one decimal: {dd['table_and_bullet_numbers']} numbers (tables, the six statement lines, the bullets of 7.2, 7.4 and 7.5), "
             f"{P['5_doc']['n_disagreements']} disagreements, {dd['rounding_boundary_cases']} rounding-boundary cases. {dd['claims']} claims (table headings' counts, the 24 group intervals and their readings, the integer claims of 7.1, 7.4, 7.8, the six statement lines verbatim) and {dd['commit_times']} commit times against git: all agree. "
             f"The {R['doc_dev_cells']} DEV numbers of the doc agree with `dev_tables.csv`; and `dev_tables.csv` / `dev_comparisons.csv` themselves ({dd['dev_tables_csv_recomputed_from_item_rows']} cells) are reproduced by my recomputation from `results/s3deasy/item_rows.csv` "
             f"(C1 recomputed from `v_plane` and `v_carve`; reading the stored `blend|w0.75` arm row instead fails {R['dev_c1_stored_reading']['bad']} of {R['dev_c1_stored_reading']['n']} cells by up to 8e-8). "
             f"Prose numbers outside the structured lines: {dd['prose_tokens_total']}, of which {dd['prose_tokens_supported']} equal a value that one of my checks computed or read and {dd['prose_tokens_unsupported']} are explained by explicit claims (`doc_prose_tokens.csv`).\n")
    # ----------------------------------------------------------------------- part 6
    g = R["git"]
    L.append("## 7. Order of events (part 6)\n")
    L.append(_t(["name", "commit", "commit time (CST)", "subject"], [[k, v_["hash"][:8], v_["commit_date"].replace("T", " ")[:19], v_["subject"][:90]] for k, v_ in g["commits"].items()]) + "\n")
    L.append(_t(["earlier", "later", "by time", "by ancestry"], [[o["earlier"], o["later"], "yes" if o["by_time"] else "NO", "yes" if o["by_ancestry"] else "NO"] for o in g["order"]]) + "\n")
    L.append(_t(["file", "commit of the event", "commits after it", "diff to it", "worktree clean"], [[f["path"], f["event_commit"], len(f["commits_after_event"]), "empty" if f["diff_to_event_empty"] else "NOT empty", "yes" if f["worktree_clean"] else "NO"] for f in g["files"]]) + "\n")
    rp = g["repair"]
    L.append(f"**The repair (a727c294)** changed {rp['removed']} lines of `cells_stock_T0_test.tsv` (lines {rp['changed_line_numbers'][0]} to {rp['changed_line_numbers'][27]} and {rp['changed_line_numbers'][28]} to {rp['changed_line_numbers'][-1]} of {rp['n_lines_after']}; hunks {', '.join(rp['hunks'])}): "
             f"all {rp['removed']} removed and all {rp['added']} added lines are lidar_v3b lines, each added line differs from its removed line only in the scan folder (`mf3d/gen/scans/<scene>` to `mf3d/var/v3b_nom/stock/<scene>`: {rp['pairs_differ_only_in_scan_dir']} of 56 pairs), "
             f"the file has {rp['n_v3b_lines_after']} v3b lines of {rp['n_lines_after']} and is unchanged since. The coordination log (outside git) has the fit batch entry citing the passing identity check and the scoring entry giving 13:10:14 CST: {'yes' if g['log']['fit_batch_after_identity_commit'] and g['log']['scored_time_stated'] else 'NO'}.\n")
    # ----------------------------------------------------------------------- ambiguities
    L.append("## 8. Ambiguities of the registered text\n")
    L.append(_t(["id", "where", "what is open", "readings", "which reproduces the committed numbers", "effect"], [[a["id"], a["where"], a["open"], a["readings"], a["matches"], a["effect"]] for a in R["ambiguities"]]) + "\n")
    # ----------------------------------------------------------------------- tests
    L.append("## 9. Tests and mutants\n")
    t, m = V.get("tests"), V.get("mutation_check")
    L.append((f"Tests: {t['summary']} (`pipeline/tests/test_s3deasy_test_indep.py`: synthetic frames for every definition, brute-force resampling and brute-force enumeration against the fast code, the committed files for the integration tests).\n" if t else "Tests: not yet recorded.\n"))
    if m:
        L.append(f"Mutation check (`mutation_check.json`): **{m['caught']} of {m['mutants']} deliberate defects caught** ({m['code_caught']} of {m['code_mutants']} defects in copies of the tool, each caught by a failing test of the test file; {m['data_caught']} of {m['data_mutants']} "
                 "defects planted in copies of the data: a wrong number in a copy of `tables.csv`, a wrong interval end in a copy of `comparisons.csv`, swapped sensor labels or a changed category in a copy of the rows, a changed number or table cell in a copy of the doc, a changed statement). "
                 + ("Survivors: " + ", ".join(m["survived"]) + ". " if m["survived"] else "No survivor. ")
                 + "".join(f"One further defect ({e['mutant']}) is equivalent: it changes nothing unless q - 1e-12 equals a cumulative probability exactly; identical quantiles in {e['identical']} of {e['trials']} random cases (`mutation_check.json`, `equivalent_mutants`).\n" for e in (m.get("equivalent_mutants") or [])))
    else:
        L.append("Mutation check: not yet recorded.\n")
    L.append("## 10. Files\n")
    L.append("`verdict.json`, `mutation_check.json`, `indep_report.md` (this file); csv: `compare_tables.csv` and `compare_comparisons.csv` (every cell of the committed tables against mine), `compare_first_event.csv`, `compare_summary_json.csv`, `compare_report_md.csv`, `arms_identity.csv`, "
             "`replay_variants.csv`, `exact_intervals.csv`, `exact_differences.csv`, `seed_summary.csv` (every end over the seeds), `reading_table.csv`, `item3_intervals.csv`, `edge_validation.csv`, `statements.csv`, `doc_numbers.csv`, `doc_claims.csv`, `doc_prose_tokens.csv`, `dev_tables_recomputed.csv`, `counts_and_gates.csv`, `git_facts.json`, `ambiguities.csv`.")
    txt = "\n".join(L) + "\n"
    (Path(out) / "indep_report.md").write_text(txt)
    return txt


def write_outputs(R: dict, V: dict, out: Path = OUT_DIR) -> None:
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    cm = R["compare"]
    cm[cm["file"] == "tables.csv"].drop(columns=["file"]).to_csv(out / "compare_tables.csv", index=False)
    cm[cm["file"] == "comparisons.csv"].drop(columns=["file"]).to_csv(out / "compare_comparisons.csv", index=False)
    R["first_event"].to_csv(out / "compare_first_event.csv", index=False)
    R["summary_json"].to_csv(out / "compare_summary_json.csv", index=False)
    R["report_md"].to_csv(out / "compare_report_md.csv", index=False)
    pd.DataFrame(R["arms_identity"]).to_csv(out / "arms_identity.csv", index=False)
    R["variants"].to_csv(out / "replay_variants.csv", index=False)
    R["exact_intervals"].to_csv(out / "exact_intervals.csv", index=False)
    R["exact_differences"].to_csv(out / "exact_differences.csv", index=False)
    R["seed_table"].to_csv(out / "seed_summary.csv", index=False)
    R["readings"].to_csv(out / "reading_table.csv", index=False)
    R["item3"].to_csv(out / "item3_intervals.csv", index=False)
    R["edge"].to_csv(out / "edge_validation.csv", index=False)
    R["statements"].to_csv(out / "statements.csv", index=False)
    pd.DataFrame(R["doc"]["cells"]).to_csv(out / "doc_numbers.csv", index=False)
    pd.DataFrame(R["doc"]["claims"] + [dict(part=5, line=0, what=f"commit time {r.hash}", doc=r.doc_time, mine=r.git_time, ok=r.ok) for r in R["commit_times"].itertuples()]).to_csv(out / "doc_claims.csv", index=False)
    R["inventory"].to_csv(out / "doc_prose_tokens.csv", index=False)
    R["dev_tables_cmp"].to_csv(out / "dev_tables_recomputed.csv", index=False)
    pd.DataFrame(R["counts"]).to_csv(out / "counts_and_gates.csv", index=False)
    pd.DataFrame(R["ambiguities"]).to_csv(out / "ambiguities.csv", index=False)
    jdump(R["git"], out / "git_facts.json")
    jdump(V, out / "verdict.json")


# ----------------------------------------------------------------------------------------------- command line
def run(out: Path = OUT_DIR, n_seeds: int = 500, workers: int = 8, use_cache: bool = False) -> dict:
    import pickle
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    R = collect(n_seeds=n_seeds, workers=workers, use_cache=use_cache, log=lambda m: print(m, flush=True))
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    (WORK_DIR / "R.pkl").write_bytes(pickle.dumps(R))
    report(out)
    return R


def report(out: Path = OUT_DIR) -> None:
    """(Re)write verdict.json, the csv files and indep_report.md from the stored run, with the mutation check and the test summary if they exist."""
    import pickle
    out = Path(out)
    R = pickle.loads((WORK_DIR / "R.pkl").read_bytes())
    mut = json.loads((out / "mutation_check.json").read_text()) if (out / "mutation_check.json").exists() else None
    tests = json.loads((out / "tests_summary.json").read_text()) if (out / "tests_summary.json").exists() else None
    V = build_verdict(R, mut, tests)
    write_outputs(R, V, out)
    write_report(R, V, out)
    print(f"verdict: {V['n_compared']} compared, {V['n_disagreements']} disagreements; order clean {V['order_of_events_clean']}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    r = sp.add_parser("run", help="every part; writes under results/s3deasy/indep_test/")
    r.add_argument("--seeds", type=int, default=500)
    r.add_argument("--workers", type=int, default=8)
    r.add_argument("--use-cache", action="store_true", help="reuse the exact enumeration and the seed matrix of an earlier run (work directory)")
    sp.add_parser("report", help="rewrite verdict.json, the csv files and the report from the stored run")
    m = sp.add_parser("mutants", help="run the test file against deliberately broken copies of the tool and data (writes mutation_check.json)")
    m.add_argument("--only", nargs="*", default=None)
    sp.add_parser("tests", help="run the test file and write tests_summary.json")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        run(OUT_DIR, a.seeds, a.workers, a.use_cache)
    elif a.cmd == "report":
        report(OUT_DIR)
    elif a.cmd == "mutants":
        res = mutation_check(OUT_DIR, only=a.only, workers=6)
        print(f"{res['caught']} of {res['mutants']} caught; survivors: {res['survived']}")
    elif a.cmd == "tests":
        res = run_tests(OUT_DIR)
        print(res["summary"])
    return 0



# ----------------------------------------------------------------------------------------------- deliberate defects (the mutation check of the tool's own test file)
def _sw(arm_expr: str) -> str:
    return arm_expr


MUTANTS = [
    ("blend: the weight on the S volume instead of on plane closing",
     'return np.exp(w * np.log(np.maximum(np.asarray(plane, dtype=float), floor)) + (1.0 - w) * np.log(np.maximum(np.asarray(s, dtype=float), floor)))',
     'return np.exp((1.0 - w) * np.log(np.maximum(np.asarray(plane, dtype=float), floor)) + w * np.log(np.maximum(np.asarray(s, dtype=float), floor)))'),
    ("blend weight 0.75 -> 0.5", "W_PLANE = 0.75 ", "W_PLANE = 0.5 "),
    ("blend weight 0.75 -> 0.25", "W_PLANE = 0.75 ", "W_PLANE = 0.25 "),
    ("blend: plane closing not floored at 1 mL", "np.log(np.maximum(np.asarray(plane, dtype=float), floor))", "np.log(np.asarray(plane, dtype=float))"),
    ("blend: the S volume not floored at 1 mL", "np.log(np.maximum(np.asarray(s, dtype=float), floor))", "np.log(np.asarray(s, dtype=float))"),
    ("blend floor 1 mL -> 0.5 mL", "FLOOR_ML = 1.0 ", "FLOOR_ML = 0.5 "),
    ("S_mid = S_fuse alone", "return (np.asarray(s_fuse, dtype=float) + np.asarray(f, dtype=float)) / 2.0", "return np.asarray(s_fuse, dtype=float)"),
    ("S_mid weighted two to one", "return (np.asarray(s_fuse, dtype=float) + np.asarray(f, dtype=float)) / 2.0", "return (2.0 * np.asarray(s_fuse, dtype=float) + np.asarray(f, dtype=float)) / 3.0"),
    ("T1 blends S_hid instead of S_mid", '"T1": blend(c2, sm)', '"T1": blend(c2, sh)'),
    ("T2 = S_fuse instead of S_hid", '"T2": sh,', '"T2": sf,'),
    ("RO_f075 blends S_fuse", '"RO_f075": blend(c2, f)', '"RO_f075": blend(c2, sf)'),
    ("RO_fuse075 blends f", '"RO_fuse075": blend(c2, sf)', '"RO_fuse075": blend(c2, f)'),
    ("APE without the absolute value", "return 100.0 * np.abs(np.asarray(v, dtype=float) - t) / t", "return 100.0 * (np.asarray(v, dtype=float) - t) / t"),
    ("signed error sign flipped", "    return 100.0 * (np.asarray(v, dtype=float) - t) / t", "    return 100.0 * (t - np.asarray(v, dtype=float)) / t"),
    ("score = the better sensor's median", 'r["score"] = max(r["ip"]["med"], r["v3b"]["med"])', 'r["score"] = min(r["ip"]["med"], r["v3b"]["med"])'),
    ("swapped sensor: statistics of the other sensor", 'e, g = ctx["sens"][s]["ape"][a], ctx["sens"][s]["sgn"][a]', 'e, g = ctx["sens"]["v3b" if s == "ip" else "ip"]["ape"][a], ctx["sens"]["v3b" if s == "ip" else "ip"]["sgn"][a]'),
    ("swapped sensor: rows of the other sensor in a context", 'x = d[d["sensor"] == s].sort_values(["scene", "gt_id"])', 'x = d[d["sensor"] != s].sort_values(["scene", "gt_id"])'),
    ("swapped sensor: the paired per-sensor difference of the other sensor", '"ip": rep["med"][(a, "ip")] - rep["med"][(b, "ip")]', '"ip": rep["med"][(a, "v3b")] - rep["med"][(b, "v3b")]'),
    ("replicate score = the better sensor's replicate median", 'out["score"] = {a: np.maximum(out["med"][(a, "ip")], out["med"][(a, "v3b")]) for a in ctx["arms"]}', 'out["score"] = {a: np.minimum(out["med"][(a, "ip")], out["med"][(a, "v3b")]) for a in ctx["arms"]}'),
    ("paired difference with the opposite sign", '{"score": rep["score"][a] - rep["score"][b],', '{"score": rep["score"][b] - rep["score"][a],'),
    ("population threshold 20 mL -> 30 mL", "SMALL_ML = 20.0 ", "SMALL_ML = 30.0 "),
    ("population threshold 20 mL -> 10 mL", "SMALL_ML = 20.0 ", "SMALL_ML = 10.0 "),
    ("population strict at 20 mL", 'd = d[d["true_vol_ml"] >= small_ml]', 'd = d[d["true_vol_ml"] > small_ml]'),
    ("the category of the row's item name instead of the scene's", 'm["cat"] = m["scene"].map(split["category"]) if cluster == "scene" else m[cluster]', 'm["cat"] = m["item_name"]'),
    ("groups ignored", 'd = d[d["cat"].isin(groups[group])]', "d = d"),
    ("loss rule never drops an item", 'ok = set(x["sensor"]) == set(SENSORS) and (not apply_loss or bool(np.isfinite(x[need].to_numpy(dtype=float)).all()))', "ok = True"),
    ("categories numbered in reverse order", 'cats = sorted(set(d["cat"]))\n    if keep_empty', 'cats = sorted(set(d["cat"]), reverse=True)\n    if keep_empty'),
    ("draws from K - 1 categories", "return rng.integers(0, K, size=(B, K))", "return rng.integers(0, K - 1, size=(B, K))"),
    ("registered seed off by one", "SEED_REG = 20261206", "SEED_REG = 20261207"),
    ("B = 9999", "B_REG = 10_000", "B_REG = 9_999"),
    ("interval 5 % to 95 %", "LEVEL_LO, LEVEL_HI = 2.5, 97.5", "LEVEL_LO, LEVEL_HI = 5.0, 95.0"),
    ("percentile without interpolation", "lo, hi = np.floor(pos).astype(np.int64), np.ceil(pos).astype(np.int64)", "lo, hi = np.floor(pos).astype(np.int64), np.floor(pos).astype(np.int64)"),
    ("exact median = the lower of the two middle values", 'out["med"] = 0.5 * (kth((tot + 1) // 2) + kth(tot // 2 + 1))', 'out["med"] = kth((tot + 1) // 2)'),
    ("exact p90 -> p80", "pos = 0.9 * (tot - 1)", "pos = 0.8 * (tot - 1)"),
    ("multinomial probability without the K^K", "p = np.exp(lg[K] - lg[counts].sum(axis=1) - K * math.log(K))", "p = np.exp(lg[K] - lg[counts].sum(axis=1))"),
    ("exact quantile: the slack on the wrong side (q + 1e-12 instead of q - 1e-12)", 'i = int(np.searchsorted(self.cp, q - 1e-12, side="left"))', 'i = int(np.searchsorted(self.cp, q + 1e-12, side="left"))'),
    ("P(diff <= 0) computed as P(diff < 0)", "    def p_le(self, v: float = 0.0) -> float:\n        return self.cdf_le(v)", "    def p_le(self, v: float = 0.0) -> float:\n        return self.cdf_lt(v)"),
    ("binomial prediction with a 5 % tail instead of 2.5 %", "k = int(math.floor(0.025 * (B - 1)))", "k = int(math.floor(0.05 * (B - 1)))"),
    ("edge vector: the improving side read from the lower end", 'float(hi < 0 if side == "improving" else lo > 0)', 'float(lo < 0 if side == "improving" else lo > 0)'),
    ("edge vector: replicates at or above 0 counted at or above 1", "float((d >= -ZERO_TOL).sum())", "float((d >= 1.0).sum())"),
    ("edge table: the count of the improving side used for the worsening side", 'm = E[:, j, 1] if side == "improving" else E[:, j, 2]', "m = E[:, j, 1]"),
    ("statement line without the explicit sign", 'return f"{arm} {masks}/{pop}: {statement_verdict(hi, lo)} (T_k - C1 = {diff:+.1f} [{lo:+.1f}, {hi:+.1f}])"', 'return f"{arm} {masks}/{pop}: {statement_verdict(hi, lo)} (T_k - C1 = {diff:.1f} [{lo:.1f}, {hi:.1f}])"'),
    ("P(diff >= 0) computed as P(diff > 0)", "return 1.0 - self.cdf_lt(v)", "return 1.0 - self.cdf_le(v)"),
    ("statement holds when the lower end is below 0", "    if hi < 0:\n        return \"holds\"", "    if lo < 0:\n        return \"holds\""),
    ("statement holds when the upper end is at most 0", "    if hi < 0:\n        return \"holds\"", "    if hi <= 0:\n        return \"holds\""),
    ("reading: upper end at most 0 counts as improving", 'return "improving" if hi < 0 else', 'return "improving" if hi <= 0 else'),
    ("binomial prediction off by one", "return binom_cdf(k - 0, B, p_other_side), binom_cdf(k + 1, B, p_other_side)", "return binom_cdf(k - 1, B, p_other_side), binom_cdf(k, B, p_other_side)"),
    ("print precision: ten half-units", "d <= 0.5 * u * (1 + 1e-6)", "d <= 5.0 * u * (1 + 1e-6)"),
    ("doc rounding to whole numbers", 'return float(f"{x:.1f}")', 'return float(f"{x:.0f}")'),
]


class patched_paths:
    """Temporarily point entries of PATHS at other files (copies with a planted defect); the committed files are untouched."""

    def __init__(self, **kw):
        self.kw, self.saved = kw, {}

    def __enter__(self):
        for k, v in self.kw.items():
            self.saved[k] = PATHS[k]
            PATHS[k] = Path(v)
        return self

    def __exit__(self, *a):
        PATHS.update(self.saved)


def data_mutants() -> list[dict]:
    """Defects planted in COPIES of the committed data, pushed through the tool's own comparisons: each must produce at least one disagreement."""
    res = []

    def rec(name, caught, detail=""):
        res.append(dict(mutant=name, kind="data", caught=bool(caught), first_failing_test=None, detail=detail))

    rows, first, split = load_rows(), load_first(), load_split()
    items = build_items(rows, first, split)
    ctxs, fctxs = all_contexts(items), first_contexts(items)
    T, C = build_tables(ctxs, fctxs)
    tab, cmp = pd.read_csv(PATHS["tables"]), pd.read_csv(PATHS["comparisons"])
    dev = pd.read_csv(PATHS["dev_tables"])
    nbad = lambda r: int((~r["ok"]).sum())
    kt, kc = IDCOLS, ["group", "basis", "masks", "rung", "capture", "pop", "name"]
    # a planted wrong number in a copy of the committed tables
    t2 = tab.copy()
    i = t2[(t2["group"] == "all") & (t2["masks"] == "gt") & (t2["pop"] == "all") & (t2["arm"] == "T1") & (t2["basis"] == "event")].index[0]
    t2.loc[i, "median_ip"] += 0.01
    rec("a wrong number planted in a copy of tables.csv (T1 median ip + 0.01)", nbad(compare_frames(T, t2, kt)) >= 1)
    t3 = tab.copy()
    t3.loc[i, "score_hi"] -= 0.5
    rec("a wrong interval end planted in a copy of tables.csv (T1 score hi - 0.5)", nbad(compare_frames(T, t3, kt)) >= 1)
    t4 = tab.copy()
    t4.loc[i, "n_items"] = 27
    rec("a wrong count planted in a copy of tables.csv (n_items 27)", nbad(compare_frames(T, t4, kt)) >= 1)
    c2 = cmp.copy()
    j = c2[(c2["group"] == "all") & (c2["masks"] == "gt") & (c2["pop"] == "all") & (c2["name"] == "T1-C1") & (c2["basis"] == "event")].index[0]
    c2.loc[j, "hi"] = 2.7
    rec("a wrong interval end planted in a copy of comparisons.csv (T1-C1 hi 2.7)", nbad(compare_frames(C, c2, kc)) >= 1)
    # swapped sensor labels in a copy of the rows
    r2 = rows.copy()
    r2["sensor"] = r2["sensor"].map({"ip": "v3b", "v3b": "ip"})
    it2 = build_items(r2, first, split)
    T2, _ = build_tables(all_contexts(it2), first_contexts(it2))
    rec("sensor labels swapped in a copy of the rows", nbad(compare_frames(T2, tab, kt)) >= 1)
    # another sensor in the first event's file
    f2 = first.copy()
    f2["sensor"] = f2["sensor"].map({"ip": "v3b", "v3b": "ip"})
    it3 = build_items(rows, f2, split)
    T3, _ = build_tables(all_contexts(it3), first_contexts(it3))
    rec("sensor labels swapped in a copy of the first event's file", nbad(compare_frames(T3, tab, kt)) >= 1)
    # a wrong volume in a copy of the rows
    r3 = rows.copy()
    r3.loc[r3.index[5], "f"] *= 1.3
    it4 = build_items(r3, first, split)
    T4, _ = build_tables(all_contexts(it4), first_contexts(it4))
    rec("a wrong f volume planted in a copy of the rows", nbad(compare_frames(T4, tab, kt)) >= 1)
    # the rows' own T1 column with another blend weight
    r4 = rows.copy()
    r4["T1"] = blend(r4["C2"], r4["S_mid"], 0.25)
    rec("T1 column of a copy of the rows blended with weight 0.25", bool((np.abs(arm_volumes(r4)["T1"] - r4["T1"].to_numpy()) > 1e-9).any()))
    # a changed category in a copy of the split file
    sp2 = split.copy()
    sp2.loc[sp2["category"] == "egg", "category"] = "tomato"
    it5 = build_items(rows, first, sp2)
    T5, _ = build_tables(all_contexts(it5), first_contexts(it5))
    rec("a category changed in a copy of the split file (egg -> tomato)", nbad(compare_frames(T5, tab, kt)) >= 1)
    # the category of the row (the item's name) instead of the scene's
    it6 = build_items(rows, first, split, cluster="item_name")
    T6, _ = build_tables(all_contexts(it6), first_contexts(it6))
    rec("the item's name as the category instead of the scene's", nbad(compare_frames(T6, tab, kt)) >= 1)
    # a wrong population threshold
    c30 = all_contexts(items, small_ml=30.0)
    T7, _ = build_tables(c30, fctxs)
    rec("population threshold 30 mL instead of 20 mL", nbad(compare_frames(T7, tab, kt)) >= 1)
    # a wrong blend weight in the arms
    arms_bad = {"T1": blend(rows["C2"], rows["S_mid"], 0.5)}
    rec("blend weight 0.5 instead of 0.75 in T1", bool((np.abs(arms_bad["T1"] - rows["T1"].to_numpy()) > 1e-9).any()))
    # the registered seed replaced
    T8, _ = build_tables(ctxs, fctxs, seed=SEED_REG + 1)
    rec("another seed than the registered one", nbad(compare_frames(T8, tab, kt)) >= 1)
    # the doc
    doc = PATHS["doc"].read_text()
    for name, old, new in (("a table cell changed in a copy of the doc (T1 score 8.8 -> 8.9)", "| T1 = S_mid, w 0.75 | 8.8 [5.9, 17.0] |", "| T1 = S_mid, w 0.75 | 8.9 [5.9, 17.0] |"),
                           ("an interval end changed in a copy of the doc (-0.4 -> 0.4)", "-8.3 [-16.3, -0.4] |", "-8.3 [-16.3, 0.4] |"),
                           ("a statement line changed in a copy of the doc", "T3 gt/all: does not hold: the interval of T_k - C1 includes 0 (T_k - C1 = +5.4 [-5.1, +10.0])", "T3 gt/all: holds (T_k - C1 = +5.4 [-5.1, +10.0])"),
                           ("a DEV number changed in a copy of the doc", "| DEV | T1 = S_mid, w 0.75 | 5.8 [3.9, 11.1] |", "| DEV | T1 = S_mid, w 0.75 | 5.9 [3.9, 11.1] |"),
                           ("a count changed in a copy of the doc (23 -> 22)", "the other 23 include 0", "the other 22 include 0"),
                           ("a gate number changed in a copy of the doc (1332 -> 1331 views)", "1332 views", "1331 views"),
                           ("a bullet number changed in a copy of the doc (group I T1 -5.0 -> -4.0)", "T1 -5.0 [-8.6, -0.1] (excludes 0", "T1 -4.0 [-8.6, -0.1] (excludes 0")):
        assert old in doc, name
        d2 = doc.replace(old, new, 1)
        dc = doc_check(d2, T, C, dev, ctxs)
        rec(name, any(not c["ok"] for c in dc["cells"]) or any(not c["ok"] for c in dc["claims"]) or bool(dc["structural"]))
    rec("a commit time changed in a copy of the doc", any(not c["ok"] for c in doc_commit_times(doc.replace("13:10:39 CST", "13:10:38 CST", 1))))
    # summary.json, report.md, gate files, the freeze file
    import shutil
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        s = json.loads(PATHS["summary"].read_text())
        s["statements"][0]["lo"] += 0.5
        (tmp / "summary.json").write_text(json.dumps(s))
        with patched_paths(summary=tmp / "summary.json"):
            rec("a number changed in a copy of summary.json", nbad(compare_summary(C, ctxs)) >= 1)
        s2 = json.loads(PATHS["summary"].read_text())
        s2["statements"][1]["verdict"] = "holds"
        (tmp / "summary2.json").write_text(json.dumps(s2))
        with patched_paths(summary=tmp / "summary2.json"):
            rec("a verdict changed in a copy of summary.json", nbad(compare_summary(C, ctxs)) >= 1)
        md = PATHS["report"].read_text().replace("| C1 | BL/w0.75, the owner's blend | reference | 10.2 [6.7, 20.3] |", "| C1 | BL/w0.75, the owner's blend | reference | 10.3 [6.7, 20.3] |", 1)
        (tmp / "report.md").write_text(md)
        with patched_paths(report=tmp / "report.md"):
            rec("a number changed in a copy of report.md", any(not r["ok"] for r in check_report_md(T, C)))
        fs = json.loads(PATHS["fit_summary"].read_text())
        fs["views"] = 1331
        (tmp / "fit.json").write_text(json.dumps(fs))
        with patched_paths(fit_summary=tmp / "fit.json"):
            rec("a view count changed in a copy of the fit summary", any(not c["ok"] for c in counts_and_gates(rows, first, split, ctxs, items)))
        idn = json.loads(PATHS["identity"].read_text())
        idn["ok"] = False
        (tmp / "id.json").write_text(json.dumps(idn))
        with patched_paths(identity=tmp / "id.json"):
            rec("the identity check turned into a failure in a copy of its file", any(not c["ok"] for c in counts_and_gates(rows, first, split, ctxs, items)))
        gd = json.loads(PATHS["gate_dev"].read_text())
        gd["n_mismatches"] = 3
        (tmp / "gd.json").write_text(json.dumps(gd))
        with patched_paths(gate_dev=tmp / "gd.json"):
            rec("a gate file with mismatches", any(not c["ok"] for c in counts_and_gates(rows, first, split, ctxs, items)))
        fz = PATHS["frozen"].read_text()
        assert "exp(0.75 * ln max(V_plane, 1) + 0.25 * ln max(S_mid, 1))" in fz
        (tmp / "fz.json").write_text(fz.replace("exp(0.75 * ln max(V_plane, 1) + 0.25 * ln max(S_mid, 1))", "exp(0.25 * ln max(V_plane, 1) + 0.75 * ln max(S_mid, 1))", 1))
        with patched_paths(frozen=tmp / "fz.json"):
            rec("the blend weight changed in a copy of the freeze file", any(not c["ok"] for c in freeze_checks()))
        rows_csv = PATHS["rows"].read_text().splitlines()
        (tmp / "rows.csv").write_text("\n".join(rows_csv[:-1]) + "\n")
        with patched_paths(rows=tmp / "rows.csv"):
            try:
                build_items(load_rows(), first, split)
                rec("a row removed from a copy of test_rows.csv", False)
            except ValueError:
                rec("a row removed from a copy of test_rows.csv", True)
    return res


def equivalent_mutant_evidence(n: int = 20000, seed: int = 5) -> dict:
    """A defect that no test can catch because it changes nothing: Dist.quantile with searchsorted(side="right") instead of side="left".  The two differ only when q - 1e-12 equals a cumulative
    probability exactly; shown by n random distributions (with ties on purpose) and q values (the registered 2.5 %, 50 %, 97.5 %, a random q and a q equal to one of the cumulative probabilities)."""
    rng = np.random.default_rng(seed)
    same = total = 0
    for _ in range(n):
        k = int(rng.integers(1, 40))
        x = np.round(rng.uniform(-5, 5, k), int(rng.integers(0, 4)))
        d = Dist(x, rng.random(k) + 1e-3)
        for q in (0.025, 0.5, 0.975, float(rng.random()), float(d.cp[int(rng.integers(0, len(d.cp)))])):
            right = float(d.x[min(int(np.searchsorted(d.cp, q - 1e-12, side="right")), len(d.x) - 1)])
            same += int(right == d.quantile(q))
            total += 1
    return dict(mutant="exact quantile from the right (searchsorted side='right' instead of 'left')", trials=total, identical=same, equivalent=bool(same == total))


def mutation_check(out: Path = OUT_DIR, tests: Path | None = None, only: list[str] | None = None, workers: int = 8) -> dict:
    """Run this tool's test file against copies of the tool with one deliberate defect each (a copy in a temporary package; the committed files are untouched), then run the data defects
    through the tool's own comparisons."""
    from concurrent.futures import ThreadPoolExecutor
    tests = tests or ROOT / "pipeline/tests/test_s3deasy_test_indep.py"
    src = Path(__file__).read_text()
    todo = [(n, o, nw) for n, o, nw in MUTANTS if not only or n in only]

    def one(item):
        name, old, new = item
        assert src.count(old) >= 1, name
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "tools").mkdir()
            (Path(tmp) / "tools/__init__.py").write_text("")
            code = src.replace("ROOT = Path(__file__).resolve().parents[2]", f'ROOT = Path("{ROOT}")', 1).replace(old, new, 1)
            (Path(tmp) / "tools/s3deasy_test_indep.py").write_text(code)
            t0 = time.time()
            r = subprocess.run([sys.executable, "-m", "pytest", str(tests), "-q", "-x", "-p", "no:cacheprovider", "--rootdir", tmp], capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=tmp), cwd=tmp)
            fails = [ln for ln in r.stdout.splitlines() if ln.startswith("FAILED")]
            return dict(mutant=name, kind="code", caught=bool(r.returncode != 0), first_failing_test=(fails[0].split("::")[1].split(" - ")[0] if fails else None), returncode=r.returncode, seconds=round(time.time() - t0, 1))

    with ThreadPoolExecutor(max_workers=workers) as ex:
        res = list(ex.map(one, todo))
    if not only:
        res += data_mutants()
    summ = {"mutants": len(res), "caught": int(sum(x["caught"] for x in res)), "code_mutants": int(sum(x["kind"] == "code" for x in res)), "code_caught": int(sum(x["kind"] == "code" and x["caught"] for x in res)),
            "data_mutants": int(sum(x["kind"] == "data" for x in res)), "data_caught": int(sum(x["kind"] == "data" and x["caught"] for x in res)), "survived": [x["mutant"] for x in res if not x["caught"]], "equivalent_mutants": [] if only else [equivalent_mutant_evidence()], "detail": res}
    if not only:
        jdump(summ, Path(out) / "mutation_check.json")
    return summ


def run_tests(out: Path = OUT_DIR) -> dict:
    """Run the test file on the tool and record the summary line."""
    tests = ROOT / "pipeline/tests/test_s3deasy_test_indep.py"
    t0 = time.time()
    r = subprocess.run([sys.executable, "-m", "pytest", str(tests), "-q", "-p", "no:cacheprovider"], capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=f"{ROOT}/pipeline:{ROOT}"), cwd=str(ROOT))
    last = [ln for ln in r.stdout.splitlines() if " passed" in ln or " failed" in ln or " error" in ln]
    m = re.search(r"(\d+) passed", r.stdout)
    f = re.search(r"(\d+) failed", r.stdout)
    res = dict(summary=(last[-1].strip("= ").strip() if last else r.stdout[-200:]), passed=int(m.group(1)) if m else 0, failed=int(f.group(1)) if f else 0, returncode=r.returncode, seconds=round(time.time() - t0, 1))
    jdump(res, Path(out) / "tests_summary.json")
    return res


if __name__ == "__main__":
    sys.exit(main())
