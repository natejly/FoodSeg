#!/usr/bin/env python3
"""Independent re-derivation of the ceilings of docs/S3D_FIT.md section 1 (track MAIN/s3dfit, stage 1a).

Role: an independent checker.  Written from the REGISTERED TEXT alone (docs/S3D_FIT.md sections 0, A1, 0.12, 0.12.1 and the passages of
docs/S3D_EASY.md 0.5 / 0.9.10 / 0.10.4 and docs/VOL_DIAL.md 0.4 / 0.7 that they cite).  The committed ROWS (results/s3dfit/ceil/item_rows.csv,
align_rows.csv, extent_rows.csv, placement_rows.csv) are read as data; every committed TABLE (q1_tables.csv, q2_tables.csv, by_category.csv,
by_convexity.csv, align_summary.csv, extent_summary.csv, extent_paired.csv, extent_corr.csv, placement_summary.csv, picks_gap.csv, doc_extent.csv,
doc_placement.csv, doc_placement_category.csv, identities.csv/.json) and section 1 of the doc are read only as the numbers to compare with.  The geometry
that produced the rows (alignments, voxel computations) is NOT re-run.

The module imports only the standard library, numpy and pandas: none of the track's scorer / rows / placement code, none of the earlier track's scorer
or statistics code (eval.s3dfit_ceil_score, s3dfit_ceil_rows, s3dfit_ceil_place, s3deasy_score, voldial_score, voldial_stats, voldial_r2a); a test pins that.

Parts (the numbers of the check):
  1  Q1 / Q2 tables from the item rows: per-sensor median APE, signed median, p90, the score, paired differences; item values rebuilt from align_rows.csv
  2  intervals: category-clustered percentile bootstrap at the registered seed, 100 other seeds, Monte-Carlo error, robustness of every "excludes 0"
  3  category and convexity tables, IoU / Chamfer / starts summaries
  4  the extent tables (Q5): ratios, cube shares, T6 minus T0, rank correlations, picks gap
  5  the placement tables: mesh, item and category level
  6  the doc: every number of section 1, the sentences that rest on numbers
  7  the order of events (git)

Run (from the repository root):  PYTHONPATH=pipeline python3 -m tools.s3dfit_ceil_indep points   (writes results/s3dfit/indep_ceil/...)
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
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
CEIL = ROOT / "results/s3dfit/ceil"
OUT_DIR = ROOT / "results/s3dfit/indep_ceil"
PATHS = {
    "item_rows": CEIL / "item_rows.csv",
    "align_rows": CEIL / "align_rows.csv",
    "extent_rows": CEIL / "extent_rows.csv",
    "placement_rows": CEIL / "placement_rows.csv",
    "q1": CEIL / "q1_tables.csv",
    "q2": CEIL / "q2_tables.csv",
    "by_category": CEIL / "by_category.csv",
    "by_convexity": CEIL / "by_convexity.csv",
    "align_summary": CEIL / "align_summary.csv",
    "extent_summary": CEIL / "extent_summary.csv",
    "extent_paired": CEIL / "extent_paired.csv",
    "extent_corr": CEIL / "extent_corr.csv",
    "placement_summary": CEIL / "placement_summary.csv",
    "picks_gap": CEIL / "picks_gap.csv",
    "doc_extent": CEIL / "doc_extent.csv",
    "doc_placement": CEIL / "doc_placement.csv",
    "doc_placement_category": CEIL / "doc_placement_category.csv",
    "identities_csv": CEIL / "identities.csv",
    "identities_json": CEIL / "identities.json",
    "rows_checks": CEIL / "rows_checks.json",
    "split": ROOT / "results/voldial/easy_split_v2.tsv",
    "picks_summary": ROOT / "results/s3deasy/views/picks_summary.csv",
    "earlier_rows": ROOT / "results/s3deasy/item_rows.csv",
    "gates": ROOT / "results/s3dfit/checks/gates_ceil.json",
    "doc": ROOT / "docs/S3D_FIT.md",
    "planner_section0": Path("/home/nate/data/foodseg_main/s3dfit/SECTION0.md"),
    "planner_a1": Path("/home/nate/data/foodseg_main/s3dfit/AMEND_A1.md"),
}

# ----------------------------------------------------------------------------------------------- the constants of the registered text (written here)
B_REG, SEED_REG = 10_000, 20261206                       # docs/VOL_DIAL.md 0.4: B = 10 000, numpy default_rng(20261206)
SENSORS = ("ip", "v3b")                                   # iphone_v2 and lidar_v3b nominal
SMALL_ML = 20.0                                           # the population "20 mL and above" (true volume, inclusive)
FLAGGED = ("s998000", "s998025", "s998048", "s998057", "s998059", "s998061")   # docs/S3D_EASY.md 0.9.1
CONVEX_MIN = 0.8411                                       # docs/S3D_EASY.md 3.4: convex = gt_convexity >= 0.8411
TOL_ABS = 1e-9                                            # agreement of numbers that the committed files print at full precision
CTX_MASKS_RUNG = (("gt", "B"), ("gt", "NP"), ("sam", "B"))
SETS = ("all46", "without6")
POPS = ("all", "ge20")
PLANE, BLEND = "plane|stock", "blend|w0.75"
REF_ARMS = ["stock|stock", PLANE, BLEND, "S_hid", "S_ext", "O_ext", "O_hid1", "O_hid2"]
Q1_ARMS = REF_ARMS + ["TRUE|V_close", "TRUE|V_tight", "TRUE|V_mesh", "TRUE|V_close_unclipped", "TRUE|V_tight_shell"]
Q2_ARMS = REF_ARMS + [f"{fam}|{c}" for fam in ("SAM", "SAMbest", "SAM8") for c in ("aligned", "V_close", "V_tight", "V_mesh")] + ["SAM|V_close_unclipped", "SAM|V_tight_shell"]
Q_ARMS = {"Q1": Q1_ARMS, "Q2": Q2_ARMS}
POINT_COLUMNS = ["n_items", "n_dropped", "median_ip", "signed_ip", "p90_ip", "median_v3b", "signed_v3b", "p90_v3b", "score", "d_plane", "d_bl75"]
END_COLUMNS = {"ip": ("lo_ip", "hi_ip"), "v3b": ("lo_v3b", "hi_v3b"), "score": ("score_lo", "score_hi"), "d_plane": ("d_plane_lo", "d_plane_hi"), "d_bl75": ("d_bl75_lo", "d_bl75_hi")}
STATS = tuple(END_COLUMNS)


# ----------------------------------------------------------------------------------------------- definitions
def ape(v, t) -> np.ndarray:
    """Absolute percentage error, 100 |V - V_true| / V_true (docs/VOL_DIAL.md 0.4), on the unfloored volumes."""
    t = np.asarray(t, float)
    return 100.0 * np.abs(np.asarray(v, float) - t) / t


def signed(v, t) -> np.ndarray:
    """Signed percentage error, 100 (V - V_true) / V_true."""
    t = np.asarray(t, float)
    return 100.0 * (np.asarray(v, float) - t) / t


def sensor_stats(vol, true) -> dict:
    """Per sensor: median APE, signed median, 90th percentile of APE (numpy linear interpolation)."""
    a, g = ape(vol, true), signed(vol, true)
    return {"median": float(np.median(a)), "signed": float(np.median(g)), "p90": float(np.percentile(a, 90))}


def category_codes(cats) -> tuple[list[str], np.ndarray]:
    """Categories in alphabetical order (the order of the draws) and the code of every item."""
    uniq = sorted(set(cats))
    index = {c: i for i, c in enumerate(uniq)}
    return uniq, np.array([index[c] for c in cats], dtype=np.int64)


def draw_counts(K: int, B: int, seed: int) -> np.ndarray:
    """(B, K) matrix: how often each category is drawn in each replicate (K categories drawn with replacement; numpy default_rng(seed).integers(0, K, (B, K)))."""
    D = np.random.default_rng(seed).integers(0, K, size=(B, K))
    return np.bincount((D + K * np.arange(B)[:, None]).ravel(), minlength=B * K).reshape(B, K)


def item_weights(counts: np.ndarray, code: np.ndarray) -> np.ndarray:
    """(n_items, B): the multiplicity of every item in every replicate (all the items of a drawn category come with it)."""
    return counts.T[code]


def weighted_median(values: np.ndarray, WT: np.ndarray) -> np.ndarray:
    """Median of the multiset in which item i occurs WT[i, b] times, for every replicate b; numpy's median (the mean of the two middle values when the count is even)."""
    order = np.argsort(values, kind="stable")
    vs, cs = np.asarray(values, float)[order], np.cumsum(WT[order], axis=0)
    tot = cs[-1]
    first = (tot - 1) // 2                                # 0-based positions of the two middle elements of the expanded sorted array
    second = tot // 2
    i1 = (cs > first).argmax(axis=0)                      # the element at position p is the first item whose cumulative count exceeds p
    i2 = (cs > second).argmax(axis=0)
    return 0.5 * (vs[i1] + vs[i2])


def interval_ends(x: np.ndarray, method: str = "linear") -> tuple[float, float]:
    """The 95 % percentile interval: numpy's linear-interpolation percentiles 2.5 and 97.5 of the replicates."""
    lo, hi = np.percentile(x, [2.5, 97.5], method=method)
    return float(lo), float(hi)


def naive_boot_median(values: np.ndarray, code: np.ndarray, draws: np.ndarray) -> float:
    """One replicate the long way (for the tests): the drawn categories' items concatenated, numpy's median."""
    out = []
    for k in draws:
        out.extend(values[code == k].tolist())
    return float(np.median(out))


# ----------------------------------------------------------------------------------------------- loading
def load_item_rows(path: Path | None = None) -> pd.DataFrame:
    df = pd.read_csv(path or PATHS["item_rows"], dtype={"best_frame": str, "frames_used": str, "scene": str})
    df["flagged"] = df["flagged"].map(lambda x: str(x).strip().lower() == "true")
    return df


def load_categories(path: Path | None = None) -> dict[str, str]:
    """scene -> category from results/voldial/easy_split_v2.tsv; the DEV scenes only (the TEST rows of the file are dropped at once and never used)."""
    s = pd.read_csv(path or PATHS["split"], sep="\t", dtype=str)
    s = s[s["split"] == "DEV"]
    return dict(zip(s["scene_id"], s["category"]))


def load_csv(name: str, path: Path | None = None, **kw) -> pd.DataFrame:
    return pd.read_csv(path or PATHS[name], **kw)


def build_cell(rows: pd.DataFrame, masks: str, rung: str, cat_of: dict[str, str]) -> dict:
    """One (mask source, rung) cell: per arm and sensor the item volumes of every scene (NaN where a row is missing); the true volume, category (the scene's, from the split file),
    convexity and flag of every scene."""
    sub = rows[(rows["masks"] == masks) & (rows["rung"] == rung)]
    assert not sub.duplicated(["scene", "sensor", "arm"]).any(), "duplicate item rows"
    scenes = sorted(sub["scene"].unique())
    first = sub.groupby("scene").first()
    assert (sub.groupby("scene")["true_vol_ml"].nunique() == 1).all(), "a scene with two true volumes"
    vol: dict[str, dict[str, np.ndarray]] = {}
    for arm in sorted(sub["arm"].unique()):
        vol[arm] = {}
        for s in SENSORS:
            x = sub[(sub["arm"] == arm) & (sub["sensor"] == s)].set_index("scene")["volume_ml"]
            vol[arm][s] = x.reindex(scenes).to_numpy(float)
    kinds = sub.drop_duplicates("arm").set_index("arm")["kind"].to_dict()
    return dict(masks=masks, rung=rung, scenes=np.array(scenes), cat=np.array([cat_of[s] for s in scenes]), row_cat=first.loc[scenes, "category"].to_numpy(),
                true=first.loc[scenes, "true_vol_ml"].to_numpy(float), conv=first.loc[scenes, "gt_convexity"].to_numpy(float), flagged=np.array([s in FLAGGED for s in scenes]),
                row_flag=first.loc[scenes, "flagged"].to_numpy(bool), vol=vol, kind=kinds)


def select_items(cell: dict, set_name: str, pop: str, arms: list[str]) -> dict:
    """A context: the items of the set and population that every compared arm has under both sensors (n_dropped counts the others)."""
    keep = np.ones(len(cell["scenes"]), bool)
    if set_name == "without6":
        keep &= ~cell["flagged"]
    if pop == "ge20":
        keep &= cell["true"] >= SMALL_ML
    offered = int(keep.sum())
    for a in arms:
        if a not in cell["vol"]:
            continue
        for s in SENSORS:
            keep &= np.isfinite(cell["vol"][a][s])
    arms = [a for a in arms if a in cell["vol"]]
    return dict(masks=cell["masks"], rung=cell["rung"], set=set_name, pop=pop, scenes=cell["scenes"][keep], cat=cell["cat"][keep], true=cell["true"][keep], conv=cell["conv"][keep],
                n_dropped=offered - int(keep.sum()), arms=arms, kind=cell["kind"], vol={a: {s: cell["vol"][a][s][keep] for s in SENSORS} for a in arms})


def ctx_key(ctx: dict) -> str:
    return f"{ctx['masks']}/{ctx['rung']}/{ctx['set']}/{ctx['pop']}"


# ----------------------------------------------------------------------------------------------- Q1 / Q2 tables: point statistics
def arm_stats(ctx: dict, arm: str) -> dict:
    return {s: sensor_stats(ctx["vol"][arm][s], ctx["true"]) for s in SENSORS}


def q_points(ctx: dict, arms: list[str]) -> pd.DataFrame:
    """One row per configuration of the table: the point columns of q1_tables.csv / q2_tables.csv."""
    st = {a: arm_stats(ctx, a) for a in arms if a in ctx["vol"]}
    score = {a: max(st[a]["ip"]["median"], st[a]["v3b"]["median"]) for a in st}
    recs = []
    for a in arms:
        if a not in st:
            continue
        r = dict(config=a, kind=ctx["kind"][a], n_items=len(ctx["scenes"]), n_dropped=ctx["n_dropped"])
        for s in SENSORS:
            r[f"median_{s}"], r[f"signed_{s}"], r[f"p90_{s}"] = st[a][s]["median"], st[a][s]["signed"], st[a][s]["p90"]
        r["score"], r["d_plane"], r["d_bl75"] = score[a], score[a] - score[PLANE], score[a] - score[BLEND]
        recs.append(r)
    return pd.DataFrame(recs)


def replicate_stats(ctx: dict, arms: list[str], counts: np.ndarray, code: np.ndarray | None = None) -> dict:
    """{(arm, stat): (B,) replicates} for stat in ip, v3b (the sensor medians), score (the worse sensor's median) and the paired score differences d_plane, d_bl75 (the same draws
    for both sensors, every configuration and every difference)."""
    if code is None:
        uniq, code = category_codes(ctx["cat"])
    WT = item_weights(counts, code)
    med = {(a, s): weighted_median(ape(ctx["vol"][a][s], ctx["true"]), WT) for a in arms if a in ctx["vol"] for s in SENSORS}
    out = {}
    sc = {a: np.maximum(med[(a, "ip")], med[(a, "v3b")]) for a in arms if a in ctx["vol"]}
    for a in sc:
        out[(a, "ip")], out[(a, "v3b")], out[(a, "score")] = med[(a, "ip")], med[(a, "v3b")], sc[a]
        out[(a, "d_plane")], out[(a, "d_bl75")] = sc[a] - sc[PLANE], sc[a] - sc[BLEND]
    return out


def q_ends(ctx: dict, arms: list[str], B: int = B_REG, seed: int = SEED_REG, counts_fn=None, code_fn=None, method: str = "linear") -> pd.DataFrame:
    """The interval-end columns of the table at one seed (counts_fn / code_fn / method: the alternative readings of the draws that the ambiguity scan tries)."""
    uniq, code = category_codes(ctx["cat"])
    if code_fn is not None:
        code = code_fn(ctx, uniq, code)
    counts = counts_fn(len(uniq), B, seed) if counts_fn else draw_counts(len(uniq), B, seed)
    rep = replicate_stats(ctx, arms, counts, code)
    recs = []
    for a in arms:
        if a not in ctx["vol"]:
            continue
        r = dict(config=a)
        for stat, (clo, chi) in END_COLUMNS.items():
            r[clo], r[chi] = interval_ends(rep[(a, stat)], method)
        recs.append(r)
    return pd.DataFrame(recs)


def all_cells(rows: pd.DataFrame, cat_of: dict[str, str]) -> dict:
    return {(m, r): build_cell(rows, m, r, cat_of) for (m, r) in CTX_MASKS_RUNG}


def q_contexts(cells: dict) -> list[dict]:
    """Every context of Q1 and Q2 (mask source x rung x set x population) with the union of both tables' arms; the tables are cut from it."""
    union = sorted(set(Q1_ARMS) | set(Q2_ARMS), key=lambda a: (Q1_ARMS + Q2_ARMS).index(a))
    return [select_items(cells[(m, r)], st, pop, union) for (m, r) in CTX_MASKS_RUNG for st in SETS for pop in POPS]


def q_table_context(cell: dict, set_name: str, pop: str, q: str) -> dict:
    """The context of ONE table: the items that every arm of that table has (paired on the items every compared arm has)."""
    return select_items(cell, set_name, pop, Q_ARMS[q])


# ----------------------------------------------------------------------------------------------- the comparison ledger
def agree(mine, committed, tol: float = TOL_ABS) -> bool:
    if isinstance(mine, str) or isinstance(committed, str):
        return str(mine) == str(committed)
    if mine is None or committed is None:
        return mine is None and committed is None
    if isinstance(mine, float) and isinstance(committed, float) and math.isnan(mine) and math.isnan(committed):
        return True
    if (isinstance(mine, float) and math.isnan(mine)) or (isinstance(committed, float) and math.isnan(committed)):
        return False
    return abs(float(mine) - float(committed)) <= tol


class Ledger:
    """Every number compared: part, table, key, column, mine, committed, absolute difference, agreement."""

    def __init__(self) -> None:
        self.rows: list[dict] = []

    def add(self, part: int, table: str, key: str, column: str, mine, committed, tol: float = TOL_ABS, note: str = "") -> bool:
        ok = agree(mine, committed, tol)
        try:
            diff = abs(float(mine) - float(committed))
        except (TypeError, ValueError):
            diff = float("nan") if ok else float("inf")
        self.rows.append(dict(part=part, table=table, key=key, column=column, mine=mine, committed=committed, absdiff=diff, ok=bool(ok), note=note))
        return ok

    def frame(self) -> pd.DataFrame:
        return pd.DataFrame(self.rows)

    def summary(self) -> dict:
        f = self.frame()
        out = {}
        for part, g in f.groupby("part"):
            d = g.loc[np.isfinite(g["absdiff"]) & g["ok"], "absdiff"]
            out[int(part)] = dict(n_compared=int(len(g)), n_disagreements=int((~g["ok"]).sum()), largest_absdiff=float(d.max()) if len(d) else 0.0)
        return out


def compare_frame(led: Ledger, part: int, table: str, mine: pd.DataFrame, committed: pd.DataFrame, keys: list[str], cols: list[str], tol: float = TOL_ABS) -> None:
    """Row by row, column by column: mine against committed on the key columns; a row on one side only is a disagreement; a cell that is empty on both sides (not applicable) is not counted."""
    def kk(df):
        return {tuple(r[k] for k in keys): r for r in df.to_dict("records")}
    mi, co = kk(mine), kk(committed)
    for k in sorted(set(mi) | set(co), key=lambda x: tuple(map(str, x))):
        key = "/".join(map(str, k))
        if k not in mi or k not in co:
            led.add(part, table, key, "row present", k in mi, k in co)
            continue
        for c in cols:
            a, b = mi[k][c], co[k][c]
            if isinstance(a, float) and isinstance(b, float) and math.isnan(a) and math.isnan(b):
                continue
            led.add(part, table, key, c, a, b, tol)


# ----------------------------------------------------------------------------------------------- Q tables against the committed tables (parts 1 and 2)
def q_table_frames(cells: dict, B: int = B_REG, seed: int = SEED_REG, **ends_kw) -> dict[str, pd.DataFrame]:
    """My q1_tables / q2_tables: point columns and, at the given seed, the interval ends of every configuration of every context."""
    out = {}
    for q in ("Q1", "Q2"):
        parts = []
        for (m, r) in CTX_MASKS_RUNG:
            for st in SETS:
                for pop in POPS:
                    ctx = q_table_context(cells[(m, r)], st, pop, q)
                    arms = Q_ARMS[q]
                    pts = q_points(ctx, arms)
                    ends = q_ends(ctx, arms, B, seed, **ends_kw)
                    f = pts.merge(ends, on="config")
                    f.insert(0, "pop", pop), f.insert(0, "set", st), f.insert(0, "rung", r), f.insert(0, "masks", m), f.insert(0, "q", q)
                    parts.append(f)
        out[q] = pd.concat(parts, ignore_index=True)
    return out


Q_KEYS = ["q", "masks", "rung", "set", "pop", "config"]


# ----------------------------------------------------------------------------------------------- Monte Carlo over other seeds (part 2)
MC_SEEDS = tuple(range(1, 201))                           # my seeds; none is the registered 20261206
_MC: dict = {}                                            # filled before a pool is forked: the contexts and the readings whose replicates are kept


def excludes_zero(lo: float, hi: float) -> str | None:
    """'neg' when the interval lies below 0, 'pos' when above, None when it includes 0 (docs/S3D_EASY.md 0.10.4 c: includes 0 = lower end <= 0 <= upper end)."""
    if hi < 0:
        return "neg"
    if lo > 0:
        return "pos"
    return None


def mc_one_seed(seed: int) -> tuple[int, dict, dict]:
    """Every interval end of every configuration of every context at one seed, the sign counts of the replicates of every paired difference, and the replicates (float32) of the
    readings in _MC['keep']."""
    B = _MC["B"]
    out, reps = {}, {}
    for ctx in _MC["ctxs"]:
        key = ctx_key(ctx)
        uniq, code = category_codes(ctx["cat"])
        rep = replicate_stats(ctx, ctx["arms"], draw_counts(len(uniq), B, seed))
        for (arm, stat), x in rep.items():
            lo, hi = interval_ends(x)
            rec = [lo, hi]
            if stat in ("d_plane", "d_bl75"):
                rec += [int((x < 0).sum()), int((x == 0).sum()), int((x > 0).sum())]
            out[(key, arm, stat)] = rec
            if (key, arm, stat) in _MC["keep"]:
                reps[(key, arm, stat)] = x.astype(np.float32)
    return seed, out, reps


def mc_run(ctxs: list[dict], keep: set, seeds=MC_SEEDS, B: int = B_REG, procs: int = 6, log=print) -> dict:
    """Run mc_one_seed over the seeds (a pool of processes forked after _MC is set); returns the ends per (context, arm, stat) as arrays over the seeds, the sign counts, and the
    pooled replicates of the kept readings."""
    import multiprocessing as mp
    _MC.update(ctxs=ctxs, B=B, keep=keep)
    t0 = time.time()
    results = {}
    if procs <= 1:
        for sd in seeds:
            results[sd] = mc_one_seed(sd)
    else:
        with mp.get_context("fork").Pool(procs) as pool:
            for i, r in enumerate(pool.imap_unordered(mc_one_seed, seeds)):
                results[r[0]] = r
                if (i + 1) % 20 == 0:
                    log(f"  seeds done {i + 1}/{len(seeds)}  {time.time() - t0:.0f}s")
    seeds = sorted(results)
    keys = list(results[seeds[0]][1])
    ends = {k: np.array([results[sd][1][k][:2] for sd in seeds]) for k in keys}
    signs = {k: np.array([results[sd][1][k][2:5] for sd in seeds]) for k in keys if k[2] in ("d_plane", "d_bl75")}
    pooled = {k: np.concatenate([results[sd][2][k] for sd in seeds]) for k in keep}
    return dict(seeds=seeds, B=B, ends=ends, signs=signs, pooled=pooled)


def robustness_label(share: float, p_other: float) -> str:
    """How an 'interval excludes 0' reading holds up.  share = the share of my seeds at which the interval excludes 0 on the committed side; p_other = the pooled share of replicates
    (all seeds together, i.e. the bootstrap distribution itself) on the other side of 0 or at 0.
      robust          excluded at 99 % or more of the seeds and at most 1 % of the pooled replicates on the other side
      thin margin     excluded at 99 % or more of the seeds, but 1 % to 2.5 % of the pooled replicates on the other side (the exact interval excludes 0 by a little)
      seed-sensitive  excluded at 80 % to 99 % of the seeds
      fragile         excluded at less than 80 % of the seeds (or more than 2.5 % of the replicates on the other side: the exact interval includes 0)."""
    if share >= 0.99 and p_other <= 0.01:
        return "robust"
    if share >= 0.99 and p_other <= 0.025:
        return "thin margin"
    if share >= 0.80 and p_other <= 0.025:
        return "seed-sensitive"
    return "fragile"


def robustness_table(mc: dict, committed: dict[str, pd.DataFrame], regends: dict) -> pd.DataFrame:
    """One row per paired difference (every context, both tables, d_plane and d_bl75): the committed interval, the registered-seed ends, the Monte-Carlo mean and sd of every end over
    my seeds, the share of seeds at which the interval excludes 0 on the committed side (or on either side), the pooled share of replicates on the other side of 0."""
    B, n = mc["B"], len(mc["seeds"])
    recs = []
    for q, tab in committed.items():
        for r in tab.to_dict("records"):
            key = f"{r['masks']}/{r['rung']}/{r['set']}/{r['pop']}"
            for stat in ("d_plane", "d_bl75"):
                k = (key, r["config"], stat)
                if k not in mc["ends"]:
                    continue
                e = mc["ends"][k]
                lo_c, hi_c = r[END_COLUMNS[stat][0]], r[END_COLUMNS[stat][1]]
                side = excludes_zero(lo_c, hi_c)
                s = mc["signs"][k]
                tot = float(s[:, :].sum())
                below, zero, above = s[:, 0].sum() / tot, s[:, 1].sum() / tot, s[:, 2].sum() / tot
                share_neg = float((e[:, 1] < 0).mean())
                share_pos = float((e[:, 0] > 0).mean())
                rec = dict(table=q, context=key, config=r["config"], stat=stat, point=r[stat], committed_lo=lo_c, committed_hi=hi_c, committed_reading=side or "includes 0",
                           registered_lo=regends[k][0], registered_hi=regends[k][1], mc_mean_lo=float(e[:, 0].mean()), mc_sd_lo=float(e[:, 0].std(ddof=1)),
                           mc_mean_hi=float(e[:, 1].mean()), mc_sd_hi=float(e[:, 1].std(ddof=1)), n_seeds=n, share_seeds_below0=share_neg, share_seeds_above0=share_pos,
                           pooled_below0=float(below), pooled_zero=float(zero), pooled_above0=float(above))
                if side == "neg":
                    rec.update(share_seeds_committed_side=share_neg, pooled_other_side_ge0=float(above + zero), pooled_other_side_gt0=float(above))
                elif side == "pos":
                    rec.update(share_seeds_committed_side=share_pos, pooled_other_side_ge0=float(below + zero), pooled_other_side_gt0=float(below))
                else:
                    rec.update(share_seeds_committed_side=float("nan"), pooled_other_side_ge0=float("nan"), pooled_other_side_gt0=float("nan"))
                rec["robustness"] = robustness_label(rec["share_seeds_committed_side"], rec["pooled_other_side_ge0"]) if side else ""
                recs.append(rec)
    return pd.DataFrame(recs)


def mc_end_summary(mc: dict, committed: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """For every committed interval end of the Q tables: the Monte-Carlo mean over my seeds, the sd over the seeds (the Monte-Carlo standard error of an end printed by one run), and
    z = (committed - mean) / sd."""
    recs = []
    for q, tab in committed.items():
        for r in tab.to_dict("records"):
            key = f"{r['masks']}/{r['rung']}/{r['set']}/{r['pop']}"
            for stat, (clo, chi) in END_COLUMNS.items():
                k = (key, r["config"], stat)
                e = mc["ends"][k]
                for j, col in enumerate((clo, chi)):
                    sd = float(e[:, j].std(ddof=1))
                    mean = float(e[:, j].mean())
                    degenerate = sd < 1e-9                  # the same value at every seed: an end that sits on a data value
                    recs.append(dict(table=q, context=key, config=r["config"], stat=stat, end=("lo" if j == 0 else "hi"), committed=r[col], mc_mean=mean, mc_sd=sd, degenerate=bool(degenerate),
                                     z=float("nan") if degenerate else (r[col] - mean) / sd, committed_equals_data_value=bool(abs(r[col] - mean) <= 1e-9) if degenerate else None,
                                     distinct_values=int(len(np.unique(e[:, j]))), share_of_seeds_with_the_committed_value=float(np.mean(np.abs(e[:, j] - r[col]) <= 1e-9))))
    return pd.DataFrame(recs)


# ----------------------------------------------------------------------------------------------- part 1, continued: item values rebuilt from the per-view rows, references, identities
def load_align(path: Path | None = None) -> pd.DataFrame:
    return pd.read_csv(path or PATHS["align_rows"], dtype={"frame": str, "scene": str})


def aligned_item_values(align: pd.DataFrame, aggregate=np.median) -> pd.DataFrame:
    """The three aligned-volume arms rebuilt from the per-view alignment rows (one row per mesh): per (scene, mask source) group
      SAM|aligned     = the median over the views of the aligned volume (vol_ratio x true volume); iou / chamfer_mm / vol_ratio = the medians over the views; spread_pct = 100 (max - min) / median of the volumes
      SAMbest|aligned = the view with the highest IoU (7 parameters): its volume, iou, chamfer_mm, vol_ratio and frame
      SAM8|aligned    = the median over the views of the 8-parameter volume (vol_ratio8 x true volume); iou8 / chamfer8_mm / vol_ratio8 medians.
    `aggregate` is the aggregator over views (the median; a test swaps it)."""
    recs = []
    for (scene, masks), g in align.groupby(["scene", "masks"], sort=True):
        t = float(g["true_ml"].iloc[0])
        v7, v8 = g["vol_ratio"].to_numpy(float) * t, g["vol_ratio8"].to_numpy(float) * t
        med7 = float(aggregate(v7))
        recs.append(dict(scene=scene, masks=masks, arm="SAM|aligned", n_meshes=len(g), volume_ml=med7, iou=float(aggregate(g["iou"])), chamfer_mm=float(aggregate(g["chamfer_mm"])),
                         vol_ratio=float(aggregate(g["vol_ratio"])), spread_pct=100.0 * (v7.max() - v7.min()) / med7, best_frame=None))
        i = int(np.argmax(g["iou"].to_numpy(float)))
        recs.append(dict(scene=scene, masks=masks, arm="SAMbest|aligned", n_meshes=len(g), volume_ml=float(v7[i]), iou=float(g["iou"].iloc[i]), chamfer_mm=float(g["chamfer_mm"].iloc[i]),
                         vol_ratio=float(g["vol_ratio"].iloc[i]), spread_pct=None, best_frame=str(g["frame"].iloc[i])))
        recs.append(dict(scene=scene, masks=masks, arm="SAM8|aligned", n_meshes=len(g), volume_ml=float(aggregate(v8)), iou=float(aggregate(g["iou8"])), chamfer_mm=float(aggregate(g["chamfer8_mm"])),
                         vol_ratio=float(aggregate(g["vol_ratio8"])), spread_pct=None, best_frame=None))
    return pd.DataFrame(recs)


VOLUME_RATIO_TOL = 5e-5       # vol_ratio of align_rows.csv is relative to the volume of the true SOLID, which differs from the gt.json volume by up to 3e-5 (relative)


def rebuild_check(led: Ledger, rows: pd.DataFrame, align: pd.DataFrame, aggregate=np.median) -> dict:
    """Every item row of an aligned-volume arm against the value rebuilt from the per-view rows; n_meshes of every SAM-type arm and the best frame of every best-view arm too.
    iou, chamfer_mm, vol_ratio, spread_pct are medians / selections of per-view columns and are compared to 1e-9.  The volume is vol_ratio x (the volume of the true solid): the per-view
    vol_ratio of align_rows.csv is relative to that solid, whose volume is not committed and differs from the gt.json volume by up to 3e-5 (relative), so the rebuilt volume (vol_ratio x gt.json
    volume) is compared to a relative 5e-5, and the identity volume_ml = vol_ratio x V_solid is checked through V_solid = volume_ml / vol_ratio being ONE number per scene (all three arms,
    both mask sources, every cell) and within 5e-5 of the gt.json volume."""
    mine = aligned_item_values(align, aggregate).set_index(["scene", "masks", "arm"])
    sub = rows[rows["arm"].str.startswith(("SAM|", "SAMbest|", "SAM8|"))]
    n_cells = 0
    vsolid: dict[str, list] = {}
    for r in sub.to_dict("records"):
        key = f"{r['scene']}/{r['masks']}/{r['sensor']}/{r['rung']}/{r['arm']}"
        k = (r["scene"], r["masks"], r["arm"])
        grp = (r["scene"], r["masks"], "SAM|aligned")
        n_mesh_mine = float(mine.loc[grp, "n_meshes"])
        led.add(1, "rebuild_from_align_rows", key, "n_meshes", n_mesh_mine, r["n_meshes"])
        if r["arm"].startswith("SAMbest|"):
            led.add(1, "rebuild_from_align_rows", key, "best_frame", str(mine.loc[(r["scene"], r["masks"], "SAMbest|aligned"), "best_frame"]), str(r["best_frame"]))
        if k in mine.index:
            n_cells += 1
            for col in ("iou", "chamfer_mm", "vol_ratio"):
                led.add(1, "rebuild_from_align_rows", key, col, float(mine.loc[k, col]), float(r[col]))
            led.add(1, "rebuild_from_align_rows", key, "volume_ml (relative 5e-5)", float(mine.loc[k, "volume_ml"]), float(r["volume_ml"]), VOLUME_RATIO_TOL * abs(float(r["volume_ml"])))
            if r["arm"] == "SAM|aligned":
                led.add(1, "rebuild_from_align_rows", key, "spread_pct", float(mine.loc[k, "spread_pct"]), float(r["spread_pct"]))
            vsolid.setdefault(r["scene"], []).append((key, float(r["volume_ml"]) / float(r["vol_ratio"]), float(r["true_vol_ml"])))
    for scene, items in vsolid.items():
        ref = float(np.mean([x[1] for x in items]))
        for key, v, t in items:
            led.add(1, "aligned_volume_is_vol_ratio_x_one_solid_volume_per_scene", key, "volume_ml / vol_ratio equals the scene's mean (relative 1e-9)", v, ref, 1e-9 * ref)
        led.add(1, "aligned_volume_is_vol_ratio_x_one_solid_volume_per_scene", scene, "V_solid against the gt.json volume (relative 5e-5)", ref, items[0][2], VOLUME_RATIO_TOL * items[0][2])
    return dict(n_aligned_cells=n_cells, n_sam_type_rows=int(len(sub)), n_scenes_with_solid_volume=len(vsolid),
                max_rel_solid_vs_true=float(max(abs(np.mean([x[1] for x in v]) - v[0][2]) / v[0][2] for v in vsolid.values())) if vsolid else 0.0)


def reference_checks(led: Ledger, rows: pd.DataFrame, earlier: pd.DataFrame, extent: pd.DataFrame, ide: pd.DataFrame) -> dict:
    """Consistency of the committed item rows with what they are made of (print precision of the baseline columns: 10 significant digits, true volumes 6 decimals):
      * the stored blend|w0.75 against exp(0.75 ln F(plane) + 0.25 ln F(carve)), F(v) = max(v, 1 mL); plane|stock, stock|stock, carve|stock against their own columns
      * the references against the earlier track's committed rows (volume, true volume, v_carve, hidden_ml, v_plane, v_stock, v_env)
      * O_ext against s_ext^3 x V_true of the T0 extent rows
      * TRUE|V_close / V_tight / V_close_unclipped / V_tight_shell and O_hid1 against the identities rows (survivor volume, X_TRUE clipped and raw)."""
    tol_print = 2e-7                                      # 10 significant digits of volumes of up to ~300 mL: half a unit is 1.5e-7
    out = {}
    base = rows[rows["arm"] == PLANE].set_index(["celltag", "scene"])
    for arm, col in (("plane|stock", "v_plane"), ("stock|stock", "v_stock"), ("carve|stock", "v_carve")):
        sub = rows[rows["arm"] == arm]
        for r in sub.to_dict("records"):
            led.add(1, "refs_own_columns", f"{r['celltag']}/{r['scene']}/{arm}", "volume_ml vs " + col, float(r["volume_ml"]), float(r[col]), 0.0)
    for r in rows[rows["arm"] == BLEND].to_dict("records"):
        f = lambda v: max(float(v), 1.0)
        formula = math.exp(0.75 * math.log(f(r["v_plane"])) + 0.25 * math.log(f(r["v_carve"])))
        led.add(1, "refs_blend_formula", f"{r['celltag']}/{r['scene']}", "blend|w0.75 vs exp(.75 ln plane + .25 ln carve)", formula, float(r["volume_ml"]), tol_print)
    e = earlier.set_index(["scene", "sensor", "masks", "rung", "arm"])
    n = 0
    for r in rows[rows["arm"].isin(REF_ARMS)].to_dict("records"):
        k = (r["scene"], r["sensor"], r["masks"], r["rung"], r["arm"])
        if k not in e.index:
            led.add(1, "refs_vs_earlier_track", "/".join(k), "row present in earlier rows", False, True)
            continue
        n += 1
        for col in ("volume_ml", "true_vol_ml", "v_carve", "hidden_ml", "v_plane", "v_stock", "v_env"):
            led.add(1, "refs_vs_earlier_track", "/".join(k), col, float(r[col]), float(e.loc[k, col]), tol_print)
    out["n_reference_rows_matched_to_earlier"] = n
    ext = extent[extent["capture"] == "T0"].set_index(["scene", "sensor", "masks", "rung"])
    for r in rows[rows["arm"] == "O_ext"].to_dict("records"):
        k = (r["scene"], r["sensor"], r["masks"], r["rung"])
        led.add(1, "o_ext_from_extent_rows", "/".join(k), "O_ext vs s_ext^3 x V_true", float(ext.loc[k, "s_ext_cubed"]) * float(r["true_vol_ml"]), float(r["volume_ml"]), 5e-6)
    v = rows[rows["arm"].str.startswith("TRUE|") | (rows["arm"] == "O_hid1")].pivot_table(index=["celltag", "scene"], columns="arm", values="volume_ml")
    for r in ide.to_dict("records"):
        k = (r["celltag"], r["scene"])
        base_r = base.loc[k]
        vc, hid = float(base_r["v_carve"]), float(base_r["hidden_ml"])
        keyn = "/".join(k)
        led.add(1, "true_arms_vs_identities", keyn, "TRUE|V_close vs v_close_true", float(v.loc[k, "TRUE|V_close"]), float(r["v_close_true"]), 0.0)
        led.add(1, "true_arms_vs_identities", keyn, "TRUE|V_tight vs vtight_true", float(v.loc[k, "TRUE|V_tight"]), float(r["vtight_true"]), 0.0)
        led.add(1, "true_arms_vs_identities", keyn, "V_close = v_carve + hidden - X_clip", vc + hid - float(r["x_true_clip"]), float(v.loc[k, "TRUE|V_close"]), tol_print)
        led.add(1, "true_arms_vs_identities", keyn, "V_close_unclipped = v_carve + hidden - X_raw", vc + hid - float(r["x_true_raw"]), float(v.loc[k, "TRUE|V_close_unclipped"]), tol_print)
        led.add(1, "true_arms_vs_identities", keyn, "V_tight_shell = V_tight + v_carve + hidden - surv", float(v.loc[k, "TRUE|V_tight"]) + vc + hid - float(r["surv_ml"]), float(v.loc[k, "TRUE|V_tight_shell"]), tol_print)
        if r["masks"] == "gt" and not math.isnan(float(v.loc[k, "O_hid1"])):
            led.add(1, "true_arms_vs_identities", keyn, "O_hid1 vs o_hid1", float(v.loc[k, "O_hid1"]), float(r["o_hid1"]), tol_print)
    return out


# ----------------------------------------------------------------------------------------------- bootstrap of a median over items with the scenes' categories as clusters
_COUNTS_CACHE: dict = {}


def cached_counts(K: int, B: int = B_REG, seed: int = SEED_REG) -> np.ndarray:
    k = (K, B, seed)
    if k not in _COUNTS_CACHE:
        _COUNTS_CACHE[k] = draw_counts(K, B, seed)
    return _COUNTS_CACHE[k]


def boot_median_ends(values, cats, B: int = B_REG, seed: int = SEED_REG, drop_nan: bool = True) -> tuple[float, float]:
    """Interval ends of the median of per-item values: categories (of the items that have a value) resampled with replacement, all their items with them."""
    values, cats = np.asarray(values, float), np.asarray(cats)
    if drop_nan:
        ok = np.isfinite(values)
        values, cats = values[ok], cats[ok]
    uniq, code = category_codes(cats)
    return interval_ends(weighted_median(values, item_weights(cached_counts(len(uniq), B, seed), code)))


# ----------------------------------------------------------------------------------------------- part 3: category and convexity tables, alignment summaries
CAT_ARMS = ["plane|stock", "blend|w0.75", "S_hid", "TRUE|V_close", "TRUE|V_tight", "SAM|aligned", "SAM|V_close", "SAM|V_tight", "SAMbest|V_close", "SAM|V_mesh"]


def group_rows(cell: dict, mask: np.ndarray, align: pd.DataFrame, group_scenes) -> dict:
    """The row of by_category.csv / by_convexity.csv for a set of scenes: per arm the median APE and the signed median over the pooled (item, sensor) values (both sensors pooled), the
    median IoU / Chamfer / volume ratio over the meshes of the scenes' GT-mask alignments, and the counts."""
    scenes = set(np.asarray(cell["scenes"])[mask])
    r = {"n_items": int(mask.sum())}
    for arm in CAT_ARMS:
        a = np.concatenate([ape(cell["vol"][arm][s][mask], cell["true"][mask]) for s in SENSORS])
        g = np.concatenate([signed(cell["vol"][arm][s][mask], cell["true"][mask]) for s in SENSORS])
        r[f"ape_{arm}"], r[f"signed_{arm}"] = float(np.median(a)), float(np.median(g))
    al = align[(align["masks"] == "gt") & (align["scene"].isin(scenes))]
    r["iou_median"], r["chamfer_mm_median"], r["vol_ratio_median"], r["n_meshes"] = float(np.median(al["iou"])), float(np.median(al["chamfer_mm"])), float(np.median(al["vol_ratio"])), int(len(al))
    return r


def category_tables(cell: dict, align: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """by_category.csv and by_convexity.csv (GT masks, rung B, all 46 items)."""
    cats = []
    for c in sorted(set(cell["cat"])):
        r = group_rows(cell, cell["cat"] == c, align, None)
        cats.append(dict(category=c, masks=cell["masks"], rung=cell["rung"], **r))
    conv = []
    for name, m in (("convex", cell["conv"] >= CONVEX_MIN), ("concave", cell["conv"] < CONVEX_MIN)):
        r = group_rows(cell, m, align, None)
        conv.append(dict(convex=name, masks=cell["masks"], rung=cell["rung"], **r))
    return pd.DataFrame(cats), pd.DataFrame(conv)


def item_views_summary(align: pd.DataFrame, masks: str, cat_of: dict[str, str]) -> dict[str, pd.DataFrame]:
    """Per item (scene) of a mask source: the median over its views and the best view (highest 7-parameter IoU) of iou, chamfer_mm, vol_ratio."""
    g = align[align["masks"] == masks]
    med = g.groupby("scene")[["iou", "chamfer_mm", "vol_ratio"]].median()
    best = g.loc[g.groupby("scene")["iou"].idxmax()].set_index("scene")[["iou", "chamfer_mm", "vol_ratio"]]
    for d in (med, best):
        d["category"] = [cat_of[s] for s in d.index]
    return {"item_median_over_views": med, "item_best_view": best}


def summary_stats(v) -> dict:
    v = np.asarray(v, float)
    v = v[np.isfinite(v)]
    return dict(n=int(len(v)), median=float(np.median(v)), p10=float(np.percentile(v, 10)), p90=float(np.percentile(v, 90)))


def align_summary_table(align: pd.DataFrame, cat_of: dict[str, str], B: int = B_REG, seed: int = SEED_REG) -> pd.DataFrame:
    """align_summary.csv: mesh level, item level (median over views, best view) with category-clustered intervals of the median, the 8-parameter read-out and the starts."""
    recs = []
    for masks in ("gt", "sam"):
        g = align[align["masks"] == masks]
        for q in ("iou", "chamfer_mm", "vol_ratio"):
            recs.append(dict(level="mesh", masks=masks, quantity=q, **summary_stats(g[q]), median_lo=np.nan, median_hi=np.nan))
        recs.append(dict(level="mesh", masks=masks, quantity="abs_vol_ratio_error_pct", **summary_stats(100.0 * (g["vol_ratio"] - 1.0).abs()), median_lo=np.nan, median_hi=np.nan))
        for level, items in item_views_summary(align, masks, cat_of).items():
            for q in ("iou", "chamfer_mm", "vol_ratio"):
                lo, hi = boot_median_ends(items[q].to_numpy(), items["category"].to_numpy(), B, seed)
                recs.append(dict(level=level, masks=masks, quantity=q, **summary_stats(items[q]), median_lo=lo, median_hi=hi))
        for q, v in (("iou8", g["iou8"]), ("iou8_minus_iou7", g["iou8"] - g["iou"]), ("chamfer8_mm", g["chamfer8_mm"]), ("vol_ratio8", g["vol_ratio8"]), ("k8", g["k8"])):
            recs.append(dict(level="mesh_8_parameters", masks=masks, quantity=q, **summary_stats(v), median_lo=np.nan, median_hi=np.nan))
        for q, v in (("iou_minus_iou_e0_start_only", g["iou"] - g["iou_e0"]), ("iou_minus_iou_e0i_start_only", g["iou"] - g["iou_e0i"]), ("iou_minus_best_icp_before_polish", g["iou"] - g["iou_icp_best"])):
            recs.append(dict(level="starts", masks=masks, quantity=q, **summary_stats(v), median_lo=np.nan, median_hi=np.nan))
        for q, share in (("share_best_start_is_e0i", (g["start"] == "e0i").mean()), ("share_best_start_is_upright_yaw0", (g["start"] == "e0_yaw0_up").mean()),
                         ("share_e0_start_alone_misses_by_over_0.02", ((g["iou"] - g["iou_e0"]) > 0.02).mean()), ("share_iou_below_0.8", (g["iou"] < 0.8).mean())):
            recs.append(dict(level="starts", masks=masks, quantity=q, n=int(len(g)), median=float(share), p10=np.nan, p90=np.nan, median_lo=np.nan, median_hi=np.nan))
    return pd.DataFrame(recs)


# ----------------------------------------------------------------------------------------------- part 4: the extent tables (Q5)
EXTENT_QUANTITIES = ["r_h", "r_L", "r_W", "s_ext", "s_ext_cubed", "cover_2mm", "az_gap_deg", "signed_cube_pct", "height_cube_pct", "long_cube_pct", "width_cube_pct"]
DOC_EXTENT_COLUMNS = ["az_gap_deg", "cover_2mm", "height_cube_pct", "long_cube_pct", "r_L", "r_W", "r_h", "s_ext", "s_ext_cubed", "signed_cube_pct", "width_cube_pct"]
EXTENT_GROUP = ["capture", "masks", "rung", "sensor"]


def load_extent(path: Path | None = None) -> pd.DataFrame:
    return pd.read_csv(path or PATHS["extent_rows"], dtype={"scene": str})


def extent_derived(df: pd.DataFrame, exponent: float = 1.5) -> pd.DataFrame:
    """The per-cell quantities from the measured extents (observed P over true M): the three ratios, s_ext = sqrt(r_h r_L), s_ext^3 (the factor the step puts on the volume) and the shares of the
    volume factor, 100 (ratio^(3/2) - 1) for the height, the long and the short extent, and 100 (s_ext^3 - 1) for the whole step."""
    d = df.copy()
    d["r_h"], d["r_L"], d["r_W"] = d["hP"] / d["hM"], d["LP"] / d["LM"], d["WP"] / d["WM"]
    d["s_ext"] = np.sqrt(d["r_h"] * d["r_L"])
    d["s_ext_cubed"] = d["s_ext"] ** 3
    d["height_cube_pct"] = 100.0 * (d["r_h"] ** exponent - 1.0)
    d["long_cube_pct"] = 100.0 * (d["r_L"] ** exponent - 1.0)
    d["width_cube_pct"] = 100.0 * (d["r_W"] ** exponent - 1.0)
    d["signed_cube_pct"] = 100.0 * (d["s_ext_cubed"] - 1.0)
    return d


def extent_identity_check(led: Ledger, raw: pd.DataFrame, derived: pd.DataFrame) -> None:
    """The committed ratio columns against the ratios of the committed extents (r = P / M), s_ext and its cube: every cell of the extent rows."""
    for r0, r1 in zip(raw.to_dict("records"), derived.to_dict("records")):
        key = f"{r0['capture']}/{r0['celltag']}/{r0['scene']}"
        for c in ("r_h", "r_L", "r_W", "s_ext", "s_ext_cubed"):
            led.add(4, "extent_rows_identities", key, c, float(r1[c]), float(r0[c]), 1e-12)


def extent_group_values(d: pd.DataFrame, key: tuple) -> pd.DataFrame:
    g = d[(d["capture"] == key[0]) & (d["masks"] == key[1]) & (d["rung"] == key[2]) & (d["sensor"] == key[3])]
    return g.sort_values("scene")


def extent_summary_table(d: pd.DataFrame, cat_of: dict[str, str], B: int = B_REG, seed: int = SEED_REG) -> pd.DataFrame:
    """extent_summary.csv: per capture / mask source / rung / sensor and quantity: n, median over the items with its category-clustered interval, p10, p90."""
    recs = []
    for key in sorted(d.groupby(EXTENT_GROUP).groups):
        g = extent_group_values(d, key)
        cats = np.array([cat_of[s] for s in g["scene"]])
        for q in EXTENT_QUANTITIES:
            v = g[q].to_numpy(float)
            lo, hi = boot_median_ends(v, cats, B, seed)
            recs.append(dict(capture=key[0], masks=key[1], rung=key[2], sensor=key[3], quantity=q, n=int(len(v)), median=float(np.median(v)), median_lo=lo, median_hi=hi, p10=float(np.percentile(v, 10)), p90=float(np.percentile(v, 90))))
    return pd.DataFrame(recs)


def doc_extent_table(d: pd.DataFrame) -> pd.DataFrame:
    """doc_extent.csv: the medians over the items of the quantities of Table 1.5a per capture / mask source / rung / sensor."""
    recs = []
    for key in sorted(d.groupby(EXTENT_GROUP).groups):
        g = extent_group_values(d, key)
        r = dict(zip(EXTENT_GROUP, key))
        r.update({c: float(np.median(g[c])) for c in DOC_EXTENT_COLUMNS})
        r["n_items"] = int(len(g))
        recs.append(r)
    return pd.DataFrame(recs)


def extent_paired_table(d: pd.DataFrame, cat_of: dict[str, str], B: int = B_REG, seed: int = SEED_REG, statistic=np.median) -> pd.DataFrame:
    """extent_paired.csv: GT masks, T6 minus T0 on the same scenes, per rung and sensor and quantity: median of T0, median of T6 and the median OVER SCENES of the paired difference
    (T6 - T0 per scene) with its category-clustered interval."""
    recs = []
    for rung in ("B", "NP"):
        for sensor in SENSORS:
            a = extent_group_values(d, ("T0", "gt", rung, sensor)).set_index("scene")
            b = extent_group_values(d, ("T6", "gt", rung, sensor)).set_index("scene")
            common = sorted(set(a.index) & set(b.index))
            if not common:
                continue
            cats = np.array([cat_of[s] for s in common])
            for q in ["r_h", "r_L", "r_W", "s_ext", "s_ext_cubed", "cover_2mm", "az_gap_deg"]:
                x0, x6 = a.loc[common, q].to_numpy(float), b.loc[common, q].to_numpy(float)
                diff = x6 - x0
                lo, hi = boot_median_ends(diff, cats, B, seed)
                recs.append(dict(rung=rung, sensor=sensor, quantity=q, n=len(common), median_T0=float(np.median(x0)), median_T6=float(np.median(x6)), median_diff=float(statistic(diff)), median_diff_lo=lo, median_diff_hi=hi,
                                 diff_of_medians=float(np.median(x6) - np.median(x0))))
    return pd.DataFrame(recs)


# ----------------------------------------------------------------------------------------------- rank correlation (Spearman) with the t approximation, from the standard library
def rank_average(x) -> np.ndarray:
    """Ranks 1..n, ties get the mean of their ranks."""
    x = np.asarray(x, float)
    order = np.argsort(x, kind="stable")
    ranks = np.empty(len(x), float)
    i = 0
    while i < len(x):
        j = i
        while j + 1 < len(x) and x[order[j + 1]] == x[order[i]]:
            j += 1
        ranks[order[i:j + 1]] = 0.5 * (i + j) + 1.0
        i = j + 1
    return ranks


def spearman_rho(x, y) -> float:
    rx, ry = rank_average(x), rank_average(y)
    rx, ry = rx - rx.mean(), ry - ry.mean()
    return float((rx * ry).sum() / math.sqrt((rx * rx).sum() * (ry * ry).sum()))


def _betacf(a: float, b: float, x: float) -> float:
    """Continued fraction of the incomplete beta function (modified Lentz)."""
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 1000):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 3e-16:
            break
    return h


def betainc(a: float, b: float, x: float) -> float:
    """Regularised incomplete beta function I_x(a, b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    bt = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x))
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def t_two_sided_p(t: float, dof: float) -> float:
    """Two-sided p-value of Student's t with `dof` degrees of freedom."""
    return betainc(dof / 2.0, 0.5, dof / (dof + t * t))


def spearman_p(rho: float, n: int) -> float:
    """Two-sided p-value of the rank correlation by the t approximation, t = rho sqrt((n - 2) / (1 - rho^2)), n - 2 degrees of freedom."""
    if abs(rho) >= 1.0:
        return 0.0
    return t_two_sided_p(rho * math.sqrt((n - 2) / (1.0 - rho * rho)), n - 2)


EXTENT_CORR_PAIRS = [("az_gap_deg", "r_L"), ("az_gap_deg", "r_W"), ("cover_2mm", "r_L"), ("cover_2mm", "r_h"), ("cover_2mm", "s_ext_cubed")]


def extent_corr_table(d: pd.DataFrame) -> pd.DataFrame:
    """extent_corr.csv: Spearman rank correlation over the scenes of each group, for the pairs (x, y) of EXTENT_CORR_PAIRS."""
    recs = []
    for key in sorted(d.groupby(EXTENT_GROUP).groups):
        g = extent_group_values(d, key)
        for x, y in EXTENT_CORR_PAIRS:
            rho = spearman_rho(g[x].to_numpy(float), g[y].to_numpy(float))
            recs.append(dict(capture=key[0], masks=key[1], rung=key[2], sensor=key[3], x=x, y=y, n=int(len(g)), spearman=rho, p=spearman_p(rho, len(g))))
    return pd.DataFrame(recs)


def picks_gap_table(picks: pd.DataFrame, dev_scenes: set[str]) -> pd.DataFrame:
    """picks_gap.csv: per prefix, the median over the scenes of the largest azimuth gap of the picked frames and of their pool (DEV scenes only)."""
    picks = picks[picks["scene"].isin(dev_scenes)]
    recs = []
    for prefix, g in picks.groupby("prefix", sort=False):
        recs.append(dict(prefix=prefix, n=int(len(g)), median_max_az_gap_deg=float(np.median(g["max_az_gap_deg"])), median_pool_max_az_gap_deg=float(np.median(g["pool_max_az_gap_deg"]))))
    return pd.DataFrame(recs)


# ----------------------------------------------------------------------------------------------- part 5: the placement tables
PLACEMENT_QUANTITIES = ["scale_ratio", "scale_ratio_pose", "tilt_deg", "yaw_deg", "shift_inplane_mm", "shift_vertical_mm", "k8"]


def per_item_values(g: pd.DataFrame, q: str, per_item=np.median) -> pd.Series:
    """The value of quantity q of every item (scene) of g: `per_item` (the median) over the item's views that have a value; items without a value are absent."""
    out = {}
    for scene, x in g.groupby("scene", sort=True)[q]:
        v = x.dropna().to_numpy(float)
        if len(v):
            out[scene] = float(per_item(v))
    return pd.Series(out, dtype=float)


def load_placement(path: Path | None = None) -> pd.DataFrame:
    return pd.read_csv(path or PATHS["placement_rows"], dtype={"frame": str, "scene": str})


def placement_summary_table(pl: pd.DataFrame, cat_of: dict[str, str], B: int = B_REG, seed: int = SEED_REG, per_item=np.median) -> pd.DataFrame:
    """placement_summary.csv: per placement (e0, e0i), mask source, sensor and quantity: the mesh level (median and p90 over the meshes that have the quantity), the item level (the median over an
    item's views first, then the median and p90 over items, with the category-clustered interval of the median) and the category level (the same over the items of a category)."""
    recs = []
    for (placement, masks, sensor), g in pl.groupby(["placement", "masks", "sensor"], sort=True):
        for q in PLACEMENT_QUANTITIES:
            v = g[q].dropna()
            if len(v) == 0:
                continue
            recs.append(dict(level="mesh", placement=placement, masks=masks, sensor=sensor, category=None, quantity=q, n=int(len(v)), median=float(np.median(v)), p90=float(np.percentile(v, 90)), median_lo=np.nan, median_hi=np.nan))
            item = per_item_values(g, q, per_item)
            cats = np.array([cat_of[s] for s in item.index])
            lo, hi = boot_median_ends(item.to_numpy(), cats, B, seed)
            recs.append(dict(level="item", placement=placement, masks=masks, sensor=sensor, category=None, quantity=q, n=int(len(item)), median=float(np.median(item)), p90=float(np.percentile(item, 90)), median_lo=lo, median_hi=hi))
            for c in sorted(set(cats)):
                vc = item.to_numpy()[cats == c]
                recs.append(dict(level="category", placement=placement, masks=masks, sensor=sensor, category=c, quantity=q, n=int(len(vc)), median=float(np.median(vc)), p90=float(np.percentile(vc, 90)), median_lo=np.nan, median_hi=np.nan))
    return pd.DataFrame(recs)


def doc_placement_table(pl: pd.DataFrame, per_item=np.median) -> pd.DataFrame:
    """doc_placement.csv: the item-level medians and 90th percentiles per placement, mask source and sensor (wide)."""
    recs = []
    for (placement, masks, sensor), g in pl.groupby(["placement", "masks", "sensor"], sort=True):
        r = dict(placement=placement, masks=masks, sensor=sensor)
        for q in PLACEMENT_QUANTITIES:
            item = per_item_values(g, q, per_item)
            r[f"median_{q}"] = float(np.median(item)) if len(item) else np.nan
            r[f"p90_{q}"] = float(np.percentile(item, 90)) if len(item) else np.nan
        r["n_items"] = int(g["scene"].nunique())
        recs.append(r)
    return pd.DataFrame(recs)


def doc_placement_category_table(pl: pd.DataFrame, per_item=np.median) -> pd.DataFrame:
    """doc_placement_category.csv: GT masks, ip, the midterm placement E0: the median over the items of a category of the per-item medians."""
    g = pl[(pl["placement"] == "e0") & (pl["masks"] == "gt") & (pl["sensor"] == "ip")]
    recs = []
    for c, gc in g.groupby("category", sort=True):
        r = dict(category=c)
        for q in PLACEMENT_QUANTITIES:
            item = per_item_values(gc, q, per_item)
            r[f"median_{q}"] = float(np.median(item)) if len(item) else np.nan
        r["n_items"] = int(gc["scene"].nunique())
        recs.append(r)
    return pd.DataFrame(recs)


# ----------------------------------------------------------------------------------------------- Monte Carlo for single-median intervals (extent, alignment, placement tables)
_VMC: dict = {}


def vmc_one_seed(seed: int) -> tuple[int, dict]:
    B = _VMC["B"]
    out = {}
    done: dict = {}
    for name, (values, cats) in _VMC["specs"].items():
        values, cats = np.asarray(values, float), np.asarray(cats)
        ok = np.isfinite(values)
        uniq, code = category_codes(cats[ok])
        K = len(uniq)
        if K not in done:
            done[K] = draw_counts(K, B, seed)
        x = weighted_median(values[ok], item_weights(done[K], code))
        lo, hi = interval_ends(x)
        out[name] = [lo, hi, int((x < 0).sum()), int((x == 0).sum()), int((x > 0).sum())]
    return seed, out


def vmc_run(specs: dict, seeds=MC_SEEDS, B: int = B_REG, procs: int = 6) -> dict:
    """specs = {name: (per-item values, per-item categories)}; the ends of the interval of the median at every seed and the sign counts of the replicates."""
    import multiprocessing as mp
    _VMC.update(specs=specs, B=B)
    with mp.get_context("fork").Pool(procs) as pool:
        res = dict(pool.imap_unordered(vmc_one_seed, seeds))
    seeds = sorted(res)
    names = list(res[seeds[0]])
    return dict(seeds=seeds, B=B, ends={n: np.array([res[sd][n][:2] for sd in seeds]) for n in names}, signs={n: np.array([res[sd][n][2:5] for sd in seeds]) for n in names})


def vmc_table(vmc: dict, committed: dict, point: dict) -> pd.DataFrame:
    """One row per single-median interval: committed ends, Monte-Carlo mean and sd of every end over the seeds, the share of seeds at which the interval excludes 0 (either side) and the
    pooled share of replicates below / at / above 0."""
    recs = []
    for n, e in vmc["ends"].items():
        s = vmc["signs"][n]
        tot = float(s.sum())
        lo_c, hi_c = committed[n]
        side = excludes_zero(lo_c, hi_c)
        share_neg, share_pos = float((e[:, 1] < 0).mean()), float((e[:, 0] > 0).mean())
        below, zero, above = s[:, 0].sum() / tot, s[:, 1].sum() / tot, s[:, 2].sum() / tot
        r = dict(name=" / ".join(map(str, n)) if isinstance(n, tuple) else n, point=point[n], committed_lo=lo_c, committed_hi=hi_c, committed_reading=side or "includes 0", mc_mean_lo=float(e[:, 0].mean()),
                 mc_sd_lo=float(e[:, 0].std(ddof=1)), mc_mean_hi=float(e[:, 1].mean()), mc_sd_hi=float(e[:, 1].std(ddof=1)), n_seeds=len(vmc["seeds"]), share_seeds_below0=share_neg, share_seeds_above0=share_pos,
                 pooled_below0=float(below), pooled_zero=float(zero), pooled_above0=float(above))
        if side == "neg":
            r.update(share_seeds_committed_side=share_neg, pooled_other_side_ge0=float(above + zero))
        elif side == "pos":
            r.update(share_seeds_committed_side=share_pos, pooled_other_side_ge0=float(below + zero))
        else:
            r.update(share_seeds_committed_side=float("nan"), pooled_other_side_ge0=float("nan"))
        r["robustness"] = robustness_label(r["share_seeds_committed_side"], r["pooled_other_side_ge0"]) if side else ""
        recs.append(r)
    return pd.DataFrame(recs)


def vector_specs(d_extent: pd.DataFrame, align: pd.DataFrame, pl: pd.DataFrame, cat_of: dict[str, str]) -> tuple[dict, dict, dict]:
    """The per-item vectors behind every committed single-median interval of the extent, alignment and placement tables: (specs, committed ends, point medians)."""
    specs, committed, point = {}, {}, {}
    es, ep = pd.read_csv(PATHS["extent_summary"]), pd.read_csv(PATHS["extent_paired"])
    for r in es.to_dict("records"):
        g = extent_group_values(d_extent, (r["capture"], r["masks"], r["rung"], r["sensor"]))
        n = ("extent_summary", r["capture"], r["masks"], r["rung"], r["sensor"], r["quantity"])
        specs[n] = (g[r["quantity"]].to_numpy(float), np.array([cat_of[s] for s in g["scene"]]))
        committed[n], point[n] = (r["median_lo"], r["median_hi"]), r["median"]
    for r in ep.to_dict("records"):
        a = extent_group_values(d_extent, ("T0", "gt", r["rung"], r["sensor"])).set_index("scene")
        b = extent_group_values(d_extent, ("T6", "gt", r["rung"], r["sensor"])).set_index("scene")
        common = sorted(set(a.index) & set(b.index))
        n = ("extent_paired", r["rung"], r["sensor"], r["quantity"])
        specs[n] = (b.loc[common, r["quantity"]].to_numpy(float) - a.loc[common, r["quantity"]].to_numpy(float), np.array([cat_of[s] for s in common]))
        committed[n], point[n] = (r["median_diff_lo"], r["median_diff_hi"]), r["median_diff"]
    asum = pd.read_csv(PATHS["align_summary"])
    for r in asum[asum["median_lo"].notna()].to_dict("records"):
        items = item_views_summary(align, r["masks"], cat_of)[r["level"]]
        n = ("align_summary", r["level"], r["masks"], r["quantity"])
        specs[n] = (items[r["quantity"]].to_numpy(float), items["category"].to_numpy())
        committed[n], point[n] = (r["median_lo"], r["median_hi"]), r["median"]
    ps = pd.read_csv(PATHS["placement_summary"])
    for r in ps[ps["median_lo"].notna()].to_dict("records"):
        g = pl[(pl["placement"] == r["placement"]) & (pl["masks"] == r["masks"]) & (pl["sensor"] == r["sensor"])]
        item = per_item_values(g, r["quantity"])
        n = ("placement_summary", r["placement"], r["masks"], r["sensor"], r["quantity"])
        specs[n] = (item.to_numpy(float), np.array([cat_of[s] for s in item.index]))
        committed[n], point[n] = (r["median_lo"], r["median_hi"]), r["median"]
    for r in ps[ps["median_lo"].notna() & ps["quantity"].isin(["scale_ratio", "scale_ratio_pose", "k8"])].to_dict("records"):          # ratios read against 1 (no scale change, no vertical stretch)
        g = pl[(pl["placement"] == r["placement"]) & (pl["masks"] == r["masks"]) & (pl["sensor"] == r["sensor"])]
        item = per_item_values(g, r["quantity"])
        n = ("placement_vs_1", r["placement"], r["masks"], r["sensor"], r["quantity"])
        specs[n] = (item.to_numpy(float) - 1.0, np.array([cat_of[sc] for sc in item.index]))
        committed[n], point[n] = (r["median_lo"] - 1.0, r["median_hi"] - 1.0), r["median"] - 1.0
    return specs, committed, point


# ----------------------------------------------------------------------------------------------- the open readings of the registered text, each computed (ambiguities)
def draw_counts_alt(K: int, B: int, seed: int, scheme: str) -> np.ndarray:
    if scheme == "per_replicate":                          # B calls of integers(0, K, K)
        rng = np.random.default_rng(seed)
        D = np.stack([rng.integers(0, K, K) for _ in range(B)])
    elif scheme == "choice":                               # choice(K, size=(B, K))
        D = np.random.default_rng(seed).choice(K, size=(B, K), replace=True)
    else:
        raise ValueError(scheme)
    return np.bincount((D + K * np.arange(B)[:, None]).ravel(), minlength=B * K).reshape(B, K)


def count_agreeing_ends(frames: dict[str, pd.DataFrame], committed: dict[str, pd.DataFrame], tol: float = TOL_ABS) -> tuple[int, int]:
    """(ends reproduced, ends compared) over both Q tables."""
    ok = n = 0
    cols = [c for pair in END_COLUMNS.values() for c in pair]
    for q in ("Q1", "Q2"):
        m = frames[q].set_index(Q_KEYS)[cols]
        c = committed[q].set_index(Q_KEYS)[cols].reindex(m.index)
        diff = (m - c).abs().to_numpy()
        ok += int((diff <= tol).sum())
        n += int(diff.size)
    return ok, n


def draw_reading_scan(cells: dict, committed: dict[str, pd.DataFrame]) -> list[dict]:
    """Interval ends of both Q tables (4040) reproduced under each open reading of the draws and of the percentile."""
    recs = []
    contexts = [(m, r, st, pop) for (m, r) in CTX_MASKS_RUNG for st in SETS for pop in POPS]
    all_cats = sorted(set(cells[("gt", "B")]["cat"]))

    def run(label: str, **kw):
        ok, n = count_agreeing_ends(q_table_frames(cells, **kw), committed)
        recs.append(dict(reading=label, ends_reproduced=ok, ends_compared=n))

    run("one call integers(0, K, (B, K)), categories alphabetical, K = categories present in the context, linear percentiles (the reading used)")
    run("B calls of integers(0, K, K)", counts_fn=lambda K, B, seed: draw_counts_alt(K, B, seed, "per_replicate"))
    run("choice(K, (B, K))", counts_fn=lambda K, B, seed: draw_counts_alt(K, B, seed, "choice"))
    run("categories in reverse alphabetical order", code_fn=lambda ctx, uniq, code: len(uniq) - 1 - code)

    def first_appearance(ctx, uniq, code):               # categories numbered in order of first appearance by scene id
        order = list(dict.fromkeys(ctx["cat"]))
        return np.array([order.index(c) for c in ctx["cat"]])
    run("categories in order of first appearance by scene id", code_fn=first_appearance)
    for meth in ("lower", "higher", "nearest", "midpoint", "hazen", "weibull"):
        run(f"percentile method {meth}", method=meth)
    # K fixed at the 21 categories of the 46 scenes, also in the subsets (a category without items keeps its draws)
    ok = n = 0
    cols = [c for pair in END_COLUMNS.values() for c in pair]
    for q in ("Q1", "Q2"):
        parts = []
        for (m, r) in CTX_MASKS_RUNG:
            for st in SETS:
                for pop in POPS:
                    ctx = q_table_context(cells[(m, r)], st, pop, q)
                    full = {c: i for i, c in enumerate(all_cats)}
                    code = np.array([full[c] for c in ctx["cat"]])
                    rep = replicate_stats(ctx, Q_ARMS[q], draw_counts(len(all_cats), B_REG, SEED_REG), code)
                    for a in Q_ARMS[q]:
                        if a not in ctx["vol"]:
                            continue
                        row = dict(masks=m, rung=r, set=st, pop=pop, config=a, q=q)
                        for stat, (clo, chi) in END_COLUMNS.items():
                            row[clo], row[chi] = interval_ends(rep[(a, stat)])
                        parts.append(row)
        mine = pd.DataFrame(parts).set_index(Q_KEYS)[cols]
        c = committed[q].set_index(Q_KEYS)[cols].reindex(mine.index)
        diff = (mine - c).abs().to_numpy()
        ok += int((diff <= TOL_ABS).sum())
        n += int(diff.size)
    recs.append(dict(reading="K fixed at the 21 categories of all 46 scenes also in the subsets (without6, ge20)", ends_reproduced=ok, ends_compared=n))
    return recs


def score_interval_readings(committed: dict[str, pd.DataFrame]) -> list[dict]:
    """The interval of the score: from the replicates of max(median ip, median v3b) (the reading used) against two others, read off the committed columns."""
    recs = []
    for name, f in (("ends of the sensor with the larger point median", lambda r: (r["lo_ip"], r["hi_ip"]) if r["median_ip"] >= r["median_v3b"] else (r["lo_v3b"], r["hi_v3b"])),
                    ("max of the two sensors' interval ends", lambda r: (max(r["lo_ip"], r["lo_v3b"]), max(r["hi_ip"], r["hi_v3b"])))):
        ok = n = 0
        for q, tab in committed.items():
            for r in tab.to_dict("records"):
                lo, hi = f(r)
                ok += int(abs(lo - r["score_lo"]) <= TOL_ABS and abs(hi - r["score_hi"]) <= TOL_ABS)
                n += 1
        recs.append(dict(reading=f"score interval = {name}", rows_reproduced=ok, rows_compared=n))
    return recs


def pooling_readings(cell: dict, align: pd.DataFrame, committed: pd.DataFrame) -> list[dict]:
    """by_category.csv: the median APE of a category 'both sensors pooled' read three ways, against the committed column ape_plane|stock ... (all ten arms)."""
    recs = []
    for name, agg in (("median over the pooled (item, sensor) values", lambda a: float(np.median(np.concatenate(a)))), ("mean of the two sensors' medians", lambda a: float(np.mean([np.median(x) for x in a]))),
                      ("larger of the two sensors' medians", lambda a: float(max(np.median(x) for x in a)))):
        ok = n = 0
        worst = 0.0
        for c in sorted(set(cell["cat"])):
            m = cell["cat"] == c
            row = committed[committed["category"] == c].iloc[0]
            for arm in CAT_ARMS:
                v = agg([ape(cell["vol"][arm][s][m], cell["true"][m]) for s in SENSORS])
                d = abs(v - float(row[f"ape_{arm}"]))
                ok += int(d <= TOL_ABS)
                n += 1
                worst = max(worst, d)
        recs.append(dict(reading=f"by_category APE of a category = {name}", cells_reproduced=ok, cells_compared=n, largest_difference=worst))
    return recs


def extent_readings(d: pd.DataFrame, cat_of: dict, committed_doc: pd.DataFrame, committed_paired: pd.DataFrame) -> list[dict]:
    """Two open readings of the extent tables: the cube shares as the median of per-item values or as the transform of the median ratio; the paired T6 - T0 as the median of per-scene
    differences or as the difference of the two medians."""
    recs = []
    worst_a = worst_b = 0.0
    for r in committed_doc.to_dict("records"):
        g = extent_group_values(d, (r["capture"], r["masks"], r["rung"], r["sensor"]))
        for col, ratio in (("height_cube_pct", "r_h"), ("long_cube_pct", "r_L"), ("width_cube_pct", "r_W")):
            a = float(np.median(g[col]))
            b = 100.0 * (float(np.median(g[ratio])) ** 1.5 - 1.0)
            worst_a, worst_b = max(worst_a, abs(a - r[col])), max(worst_b, abs(b - r[col]))
    recs.append(dict(reading="cube shares: median over items of 100 (ratio^1.5 - 1) / transform of the median ratio", largest_difference_to_committed=f"{worst_a:.2e} / {worst_b:.2e}"))
    mism = 0
    worst = 0.0
    for r in committed_paired.to_dict("records"):
        diff_of_med = r["median_T6"] - r["median_T0"]
        worst = max(worst, abs(diff_of_med - r["median_diff"]))
        mism += int(abs(diff_of_med - r["median_diff"]) > 1e-9)
    recs.append(dict(reading="extent_paired median_diff: median over scenes of (T6 - T0) [committed] / median_T6 - median_T0", rows_where_the_two_differ=f"{mism} of {len(committed_paired)}", largest_difference=worst))
    return recs


# ----------------------------------------------------------------------------------------------- part 7: the order of events (git metadata and committed blobs only)
EVENTS = [("declaration", "3a0cc31d"), ("reading", "f3bff7bd"), ("dated_addition_0.12.1", "b6e66cf8"), ("rows", "b8ee6f7d"), ("tables", "10d50c02"), ("amendment_A1", "505ec6de"),
          ("summary_tables_renamed", "7c961f52"), ("section_1", "933d2a05")]
ROW_FILES = ["item_rows.csv", "align_rows.csv", "extent_rows.csv", "placement_rows.csv", "rows_checks.json", "identities.csv", "identities.json"]
TABLE_FILES = ["q1_tables.csv", "q2_tables.csv", "by_category.csv", "by_convexity.csv", "align_summary.csv", "extent_summary.csv", "extent_paired.csv", "extent_corr.csv", "placement_summary.csv",
               "doc_extent.csv", "doc_placement.csv"]
LATE_FILES = ["doc_placement_category.csv", "picks_gap.csv"]                  # first committed after the tables commit


def git(*args: str, check: bool = True) -> str:
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr.strip()[:200]}")
    return r.stdout.strip()


def git_rc(*args: str) -> int:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).returncode


def commit_row(h: str) -> dict:
    from datetime import datetime
    full, aiso, ciso, subj = git("log", "-1", "--format=%H%n%aI%n%cI%n%s", h).split("\n", 3)
    return dict(short=h, full=full, author_time=aiso, commit_time=ciso, epoch=datetime.fromisoformat(ciso).timestamp(), subject=subj[:140])


def section_block(text: str, start: str, end: str | None) -> str:
    i = text.index(start)
    j = text.index(end, i + len(start)) if end else len(text)
    return text[i:j].rstrip()


def section_1_block(text: str) -> str:
    """Section 1 of the doc: from its heading to the next heading of its own level ('## ...') or, if none follows, to the end of the text. A dated note or a later section appended after it ('## 1A', '## 2') is not section 1."""
    i = text.index("## 1. Ceilings")
    j = text.find("\n## ", i + 1)
    return text[i:j if j >= 0 else len(text)].rstrip()


def git_facts() -> dict:
    """Commit times and ancestry of the events, what each commit contains, whether the rows and tables are unchanged after their commits, and whether the planner's text is in the doc verbatim."""
    out: dict = {"events": {}, "checks": {}}
    rows = {name: commit_row(h) for name, h in EVENTS}
    out["events"] = rows
    chain = [("declaration", "reading"), ("reading", "rows"), ("rows", "tables"), ("tables", "amendment_A1"), ("amendment_A1", "section_1")]
    ck = out["checks"]
    ck["times_strictly_increasing_chain"] = all(rows[a]["epoch"] < rows[b]["epoch"] for a, b in chain)
    ck["ancestry_chain"] = all(git_rc("merge-base", "--is-ancestor", rows[a]["full"], rows[b]["full"]) == 0 for a, b in chain)
    ck["dated_addition_between_reading_and_rows"] = bool(rows["reading"]["epoch"] < rows["dated_addition_0.12.1"]["epoch"] < rows["rows"]["epoch"])
    ck["summary_tables_after_A1_before_section_1"] = bool(rows["amendment_A1"]["epoch"] < rows["summary_tables_renamed"]["epoch"] < rows["section_1"]["epoch"])
    ck["summary_tables_after_tables_commit"] = bool(rows["tables"]["epoch"] < rows["summary_tables_renamed"]["epoch"])
    # what each commit contains
    def files_of(h: str) -> list[str]:
        return git("show", "--name-only", "--format=", h).splitlines()
    out["files_of"] = {name: files_of(h) for name, h in EVENTS}
    ck["rows_commit_has_all_row_files"] = all(f"results/s3dfit/ceil/{f}" in out["files_of"]["rows"] for f in ROW_FILES)
    ck["tables_commit_has_table_files"] = all(f"results/s3dfit/ceil/{f}" in out["files_of"]["tables"] for f in TABLE_FILES)
    ck["late_files_not_in_tables_commit"] = all(f"results/s3dfit/ceil/{f}" not in out["files_of"]["tables"] for f in LATE_FILES)
    ck["late_files_in_summary_commit"] = all(f"results/s3dfit/ceil/{f}" in out["files_of"]["summary_tables_renamed"] for f in LATE_FILES)
    ck["amendment_commit_touches_only_the_doc"] = out["files_of"]["amendment_A1"] == ["docs/S3D_FIT.md"]
    # the counts that the rows commit message states against the files
    msg = git("log", "-1", "--format=%B", rows["rows"]["full"])
    ext_n = pd.read_csv(PATHS["extent_rows"], usecols=["capture"])["capture"].value_counts()
    counts = {"item rows": len(pd.read_csv(PATHS["item_rows"], usecols=["scene"])), "alignment rows": len(pd.read_csv(PATHS["align_rows"], usecols=["scene"])), "T0 extent cells": int(ext_n.get("T0", 0)),
              "T6 extent cells": int(ext_n.get("T6", 0)), "placement rows": len(pd.read_csv(PATHS["placement_rows"], usecols=["scene"]))}
    out["rows_commit_message_counts"] = {k: dict(file=v, in_message=bool(re.search(rf"\b{v}\b", msg))) for k, v in counts.items()}
    ck["rows_commit_message_counts_match_the_files"] = all(v["in_message"] for v in out["rows_commit_message_counts"].values())
    # history of every file after its commit
    hist = {}
    for f in ROW_FILES + TABLE_FILES + LATE_FILES:
        path = f"results/s3dfit/ceil/{f}"
        hist[f] = git("log", "--format=%h", "--", path).split()
    out["history"] = hist
    ck["row_files_single_commit_rows"] = all(hist[f] == [rows["rows"]["short"]] for f in ROW_FILES)
    ck["row_files_equal_commit_blob"] = all(git_rc("diff", "--quiet", rows["rows"]["full"], "--", f"results/s3dfit/ceil/{f}") == 0 for f in ROW_FILES)
    ck["worktree_clean_for_ceil"] = git("status", "--porcelain", "--", "results/s3dfit/ceil") == ""
    unchanged, renamed = [], []
    for f in TABLE_FILES:
        path = f"results/s3dfit/ceil/{f}"
        if git_rc("diff", "--quiet", rows["tables"]["full"], "--", path) == 0:
            unchanged.append(f)
        else:
            renamed.append(f)
    out["tables_unchanged_since_tables_commit"], out["tables_changed_since_tables_commit"] = unchanged, renamed
    # the changed ones: only the header (column names), every number identical
    only_header = {}
    for f in renamed:
        path = f"results/s3dfit/ceil/{f}"
        import io
        old = pd.read_csv(io.StringIO(git("show", f"{rows['tables']['full']}:{path}")))
        new = pd.read_csv(PATHS_CEIL(f))
        new = new.rename(columns={"median_lo": "lo", "median_hi": "hi", "median_diff_lo": "lo", "median_diff_hi": "hi"})
        same_shape = old.shape == new.shape and list(old.columns) == list(new.columns)
        eq = same_shape and bool(((old == new) | (old.isna() & new.isna())).all().all())
        stat = git("diff", "--numstat", rows["tables"]["full"], "HEAD", "--", path).split()
        only_header[f] = dict(numbers_identical_after_rename=bool(eq), numstat_added_deleted=[int(stat[0]), int(stat[1])], commits_after_tables=[h for h in hist[f] if h != rows["tables"]["short"]])
    out["header_only_changes"] = only_header
    ck["changed_tables_header_only_numbers_identical"] = all(v["numbers_identical_after_rename"] and v["numstat_added_deleted"] == [1, 1] for v in only_header.values())
    ck["tables_other_than_renamed_unchanged"] = all(hist[f] == [rows["tables"]["short"]] for f in unchanged)
    # the doc
    doc_head = PATHS["doc"].read_text()
    out["doc_commits_after_section_1"] = [h for h in git("log", "--format=%h", rows["section_1"]["full"] + "..HEAD", "--", "docs/S3D_FIT.md").split()]
    ck["doc_worktree_equals_head"] = git_rc("diff", "--quiet", "HEAD", "--", "docs/S3D_FIT.md") == 0
    sec0_then = git("show", f"{rows['declaration']['full']}:docs/S3D_FIT.md")
    sec0_now = section_block(doc_head, "# S3D_FIT:", "## A. Amendments")
    ck["section_0_unchanged_since_declaration_commit"] = sec0_now == sec0_then.rstrip()
    planner0 = PATHS["planner_section0"].read_text() if PATHS["planner_section0"].exists() else None
    ck["section_0_equals_planner_file_SECTION0"] = planner0 is not None and sec0_now.strip() == planner0.strip()
    a_block = section_block(doc_head, "## A. Amendments", "## 0.12 Worker")
    a1_now = a_block[:a_block.index("\n**A2 (")] if "\n**A2 (" in a_block else a_block                  # later amendments (A2) follow A1 in the same section
    planner_a1 = PATHS["planner_a1"].read_text() if PATHS["planner_a1"].exists() else None
    ck["A1_block_equals_planner_file_AMEND_A1"] = planner_a1 is not None and a1_now.strip() == planner_a1.strip()
    diff_a1 = git("diff", f"{rows['amendment_A1']['full']}^", rows["amendment_A1"]["full"], "--", "docs/S3D_FIT.md")
    added = [ln[1:] for ln in diff_a1.splitlines() if ln.startswith("+") and not ln.startswith("+++")]
    removed = [ln for ln in diff_a1.splitlines() if ln.startswith("-") and not ln.startswith("---")]
    ck["A1_commit_adds_only_the_planner_block"] = len(removed) == 0 and "\n".join(added).strip() == planner_a1.strip() if planner_a1 else False
    reading_now = section_block(doc_head, "## 0.12 Worker", "**0.12.1")
    reading_then = section_block(git("show", f"{rows['reading']['full']}:docs/S3D_FIT.md"), "## 0.12 Worker", None)
    ck["reading_0.12_unchanged_since_reading_commit"] = reading_now == reading_then
    sec1_now = section_1_block(doc_head)                                      # section 1 ends at the next '## ' heading, not at the end of the file
    sec1_then = section_1_block(git("show", f"{rows['section_1']['full']}:docs/S3D_FIT.md"))
    ck["section_1_equals_section_1_commit"] = sec1_now == sec1_then
    # the times the doc states for the declaration commit
    m = re.search(r"commit 3a0cc31d, (\d\d:\d\d:\d\d) CST", doc_head)
    ck["doc_states_declaration_time"] = m.group(1) if m else None
    ck["doc_declaration_time_equals_commit_time"] = bool(m) and rows["declaration"]["commit_time"][11:19] == m.group(1)
    return out


def PATHS_CEIL(name: str) -> Path:
    return CEIL / name


# ----------------------------------------------------------------------------------------------- part 6: the doc (section 1 of docs/S3D_FIT.md) against my numbers
TOKEN = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?(?:e-?\d+)?(?![\w])")
CODE_SPAN = re.compile(r"`[^`]*`")
REF_SPAN = re.compile(r"\b(?:Table|section|sections|Section)\s+\d+(?:\.\d+)*[a-z]?")
CONFIG_NAME = re.compile(r"\b(?:S_\w+|blend|f|O_\w+|plane|stock|carve)\|(?:w[\d.]+|stock)\b")
GA, GNP, SA, G20, G6 = "gt/B/all46/all", "gt/NP/all46/all", "sam/B/all46/all", "gt/B/all46/ge20", "gt/B/without6/all"


def numeric_tokens(paragraph: str) -> list[str]:
    """The numbers of a paragraph in order of appearance, with code spans (file names), configuration names, 'Table 1.2a' / 'section 0.10' references, a leading list number and the
    thousands space of '10 000' removed."""
    t = re.sub(r"^\d+\.\s+", "", paragraph.replace("10 000", "10000"))
    return TOKEN.findall(REF_SPAN.sub("REF", CONFIG_NAME.sub("NAME", CODE_SPAN.sub("``", t))))


def render(kind: str, v) -> str:
    """kind '1' / '2' / '3' = a decimal with that many places, 'i' = an integer, 'e' = scientific with two significant digits, 's' = a structural literal (compared as written)."""
    if kind in ("1", "2", "3"):
        return f"{float(v):.{int(kind)}f}"
    if kind == "i":
        return str(int(round(float(v))))
    if kind == "e":
        return f"{float(v):.1e}"
    if kind == "b":
        return f"<= {float(v):.1e}"
    return str(v)


def doc_agree(token: str, kind: str, v) -> tuple[bool, bool]:
    """(equal as printed, within half a unit of the last printed digit)."""
    exact = token == render(kind, v)
    if kind == "b":                                       # an upper bound that the printed maximum must not exceed
        try:
            ok = float(token) <= float(v) * (1 + 1e-9)
        except ValueError:
            ok = False
        return ok, ok
    if kind in ("1", "2", "3"):
        d = int(kind)
        try:
            return exact, abs(float(token) - float(v)) <= 0.5 * 10.0 ** (-d) * (1 + 1e-9)
        except ValueError:
            return exact, False
    return exact, exact


def check_paragraph(recs: list, name: str, paragraph: str, expected: list) -> None:
    """Compare the numbers of a paragraph, token by token and in order, with `expected`: a list of (kind, value) or (kind, value, note)."""
    toks = numeric_tokens(paragraph)
    if len(toks) != len(expected):
        recs.append(dict(paragraph=name, index=-1, token="", expected="", kind="count", ok=False, strict=False, note=f"{len(toks)} tokens in the doc against {len(expected)} expected: {toks}"))
        return
    for i, (t, e) in enumerate(zip(toks, expected)):
        k, v = e[0], e[1]
        strict, loose = doc_agree(t, k, v)
        recs.append(dict(paragraph=name, index=i, token=t, expected=render(k, v), kind="structural" if k == "s" else ("bound" if k == "b" else "number"), ok=bool(loose), strict=bool(strict), note=e[2] if len(e) > 2 else ""))


class Numbers:
    """Every number of mine that the doc quotes."""

    def __init__(self, T: dict) -> None:
        self.T = T
        q = pd.concat([T["Q1"], T["Q2"]], ignore_index=True)
        q["ctx"] = q["masks"] + "/" + q["rung"] + "/" + q["set"] + "/" + q["pop"]
        self.q = q.drop_duplicates(["ctx", "config"]).set_index(["ctx", "config"])
        self.used: set = set()                                  # the (context, configuration, statistic) triples whose interval the doc quotes

    def point(self, ctx: str, cfg: str, col: str) -> float:
        return float(self.q.loc[(ctx, cfg), col])

    def tri(self, ctx: str, cfg: str, stat: str = "score") -> list:
        col = {"ip": "median_ip", "v3b": "median_v3b", "score": "score", "d_plane": "d_plane", "d_bl75": "d_bl75"}[stat]
        lo, hi = END_COLUMNS[stat]
        r = self.q.loc[(ctx, cfg)]
        self.used.add((ctx, cfg, stat))
        return [("1", r[col]), ("1", r[lo]), ("1", r[hi])]

    def signed(self, ctx: str, cfg: str) -> list:
        r = self.q.loc[(ctx, cfg)]
        return [("1", r["signed_ip"]), ("1", r["signed_v3b"])]

    def n_items(self, ctx: str) -> int:
        return int(self.q.xs(ctx, level="ctx")["n_items"].iloc[0])

    def ext(self, capture: str, masks: str, rung: str, sensor: str, quantity: str) -> pd.Series:
        e = self.T["extent_summary"]
        return e[(e["capture"] == capture) & (e["masks"] == masks) & (e["rung"] == rung) & (e["sensor"] == sensor) & (e["quantity"] == quantity)].iloc[0]

    def ext_tri(self, capture: str, masks: str, rung: str, sensor: str, quantity: str, kind: str = "1") -> list:
        r = self.ext(capture, masks, rung, sensor, quantity)
        return [(kind, r["median"]), (kind, r["median_lo"]), (kind, r["median_hi"])]

    def paired_tri(self, rung: str, sensor: str, quantity: str) -> list:
        e = self.T["extent_paired"]
        r = e[(e["rung"] == rung) & (e["sensor"] == sensor) & (e["quantity"] == quantity)].iloc[0]
        return [("3", r["median_diff"]), ("3", r["median_diff_lo"]), ("3", r["median_diff_hi"])]

    def corr(self, capture: str, masks: str, rung: str, sensor: str, x: str, y: str) -> float:
        c = self.T["extent_corr"]
        return float(c[(c["capture"] == capture) & (c["masks"] == masks) & (c["rung"] == rung) & (c["sensor"] == sensor) & (c["x"] == x) & (c["y"] == y)].iloc[0]["spearman"])

    def align(self, level: str, quantity: str, masks: str = "gt") -> pd.Series:
        a = self.T["align_summary"]
        return a[(a["level"] == level) & (a["masks"] == masks) & (a["quantity"] == quantity)].iloc[0]

    def placement(self, placement: str, masks: str, sensor: str) -> pd.Series:
        d = self.T["doc_placement"]
        return d[(d["placement"] == placement) & (d["masks"] == masks) & (d["sensor"] == sensor)].iloc[0]

    def placement_ci(self, quantity: str, placement: str = "e0", masks: str = "gt", sensor: str = "ip") -> pd.Series:
        p = self.T["placement_summary"]
        return p[(p["level"] == "item") & (p["placement"] == placement) & (p["masks"] == masks) & (p["sensor"] == sensor) & (p["quantity"] == quantity)].iloc[0]

    def category_value(self, category: str, col: str) -> float:
        b = self.T["by_category"]
        return float(b[b["category"] == category].iloc[0][col])


def parse_md_table(lines: list[str], start: int) -> tuple[list[str], list[list[str]]]:
    """The markdown table that begins at or after line `start`: (header cells, rows of cells)."""
    i = start
    while not lines[i].startswith("|"):
        i += 1
    header = [c.strip() for c in lines[i].strip().strip("|").split("|")]
    rows = []
    i += 2
    while i < len(lines) and lines[i].startswith("|"):
        rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
        i += 1
    return header, rows


def cell_tokens(cell: str) -> list[str]:
    return TOKEN.findall(cell)


def check_cells(recs: list, name: str, cell: str, expected: list) -> None:
    check_paragraph(recs, name, cell, expected)


def table_q(recs: list, N: Numbers, lines: list[str], intro: str, arms: list[str], ctx: str = GA) -> dict:
    """Table 1.2a / 1.3a: every cell of every row against my numbers (interval ends at the registered seed), the row set and its order against the registered configuration list."""
    start = next(i for i, ln in enumerate(lines) if ln.startswith(intro))
    header, rows = parse_md_table(lines, start)
    listed = [r[0].replace("/", "|") for r in rows]
    for r in rows:
        cfg = r[0].replace("/", "|")
        name = f"{intro[:10]} {cfg}"
        pt = N.q.loc[(ctx, cfg)]
        recs.append(dict(paragraph=name, index=-2, token=r[1], expected=str(pt["kind"]), kind="table label", ok=bool(r[1] == pt["kind"]), strict=bool(r[1] == pt["kind"]), note="kind"))
        for lab, cell, exp in (("median ip", r[2], N.tri(ctx, cfg, "ip")), ("median v3b", r[3], N.tri(ctx, cfg, "v3b")), ("score", r[4], N.tri(ctx, cfg, "score")),
                               ("signed ip / v3b", r[5], N.signed(ctx, cfg)), ("p90 ip / v3b", r[6], [("1", pt["p90_ip"]), ("1", pt["p90_v3b"])]),
                               ("d_plane", r[7], N.tri(ctx, cfg, "d_plane")), ("d_bl75", r[8], N.tri(ctx, cfg, "d_bl75"))):
            check_cells(recs, f"{name} / {lab}", cell, exp)
    return dict(listed=listed, expected=arms, row_set_match=bool(sorted(listed) == sorted(arms) and len(set(listed)) == len(listed)), same_order_as_committed_csv=bool(listed == arms))


def check_cell_str(recs: list, name: str, cell: str, kind: str, v) -> None:
    """A table cell compared as a string: 'nan' / 'n/a' for a missing value, else the rendering of `v` with the kind's precision."""
    missing = v is None or (isinstance(v, float) and math.isnan(v))
    if missing:
        ok = cell in ("nan", "n/a")
        recs.append(dict(paragraph=name, index=0, token=cell, expected="nan / n/a", kind="table cell", ok=ok, strict=ok, note=""))
        return
    strict, loose = doc_agree(cell, kind, v)
    recs.append(dict(paragraph=name, index=0, token=cell, expected=render(kind, v), kind="table cell", ok=bool(loose), strict=bool(strict), note=""))


def table_13b(recs: list, N: Numbers, lines: list[str]) -> None:
    start = next(i for i, ln in enumerate(lines) if ln.startswith("Table 1.3b"))
    header, rows = parse_md_table(lines, start)
    for r in rows:
        a = N.align(r[0], r[1])
        d = "2" if r[1] == "chamfer_mm" else "3"
        name = f"Table 1.3b {r[0]} {r[1]}"
        check_cell_str(recs, name + " n", r[2], "i", a["n"])
        for lab, cell, col in (("median", r[3], "median"), ("p10", r[4], "p10"), ("p90", r[5], "p90"), ("median_lo", r[6], "median_lo"), ("median_hi", r[7], "median_hi")):
            check_cell_str(recs, f"{name} {lab}", cell, d, float(a[col]))


def table_13c(recs: list, N: Numbers, lines: list[str]) -> dict:
    start = next(i for i, ln in enumerate(lines) if ln.startswith("Table 1.3c"))
    header, rows = parse_md_table(lines, start)
    cols = [("ape_plane|stock", "1"), ("ape_S_hid", "1"), ("ape_TRUE|V_close", "1"), ("ape_SAM|aligned", "1"), ("ape_SAM|V_close", "1"), ("ape_SAM|V_tight", "1"), ("ape_SAMbest|V_close", "1"), ("iou_median", "3"), ("chamfer_mm_median", "1")]
    vals = []
    for r in rows:
        name = f"Table 1.3c {r[0]}"
        b = N.T["by_category"]
        row = b[b["category"] == r[0]].iloc[0]
        check_cell_str(recs, name + " items", r[1], "i", row["n_items"])
        for (c, k), cell in zip(cols, r[2:]):
            check_cell_str(recs, f"{name} {c}", cell, k, float(row[c]))
        vals.append(float(row["ape_SAM|V_close"]))
    order = [r[0] for r in rows]
    b = N.T["by_category"]
    return dict(n_rows=len(rows), categories_listed=len(set(order)), all_categories_present=bool(set(order) == set(b["category"])), sorted_ascending_by_SAM_V_close=bool(all(x <= y for x, y in zip(vals, vals[1:]))))


def table_14a(recs: list, N: Numbers, lines: list[str]) -> None:
    start = next(i for i, ln in enumerate(lines) if ln.startswith("Table 1.4a"))
    header, rows = parse_md_table(lines, start)
    cols = [("n_items", "i"), ("median_scale_ratio", "2"), ("p90_scale_ratio", "2"), ("median_scale_ratio_pose", "2"), ("median_k8", "2"), ("p90_k8", "2"), ("median_tilt_deg", "2"), ("p90_tilt_deg", "2"),
            ("median_yaw_deg", "2"), ("p90_yaw_deg", "2"), ("median_shift_inplane_mm", "2"), ("p90_shift_inplane_mm", "2"), ("median_shift_vertical_mm", "2"), ("p90_shift_vertical_mm", "2")]
    for r in rows:
        pr = N.placement(r[0], r[1], r[2])
        for (c, k), cell in zip(cols, r[3:]):
            check_cell_str(recs, f"Table 1.4a {r[0]} {r[1]} {r[2]} {c}", cell, k, float(pr[c]))


def table_14b(recs: list, N: Numbers, lines: list[str]) -> dict:
    start = next(i for i, ln in enumerate(lines) if "| category | n_items | med scale_ratio" in ln)
    header, rows = parse_md_table(lines, start)
    cols = [("n_items", "i"), ("median_scale_ratio", "2"), ("median_k8", "2"), ("median_tilt_deg", "2"), ("median_yaw_deg", "2"), ("median_shift_inplane_mm", "2"), ("median_shift_vertical_mm", "2")]
    d = N.T["doc_placement_category"]
    tilts = []
    for r in rows:
        pr = d[d["category"] == r[0]].iloc[0]
        for (c, k), cell in zip(cols, r[1:]):
            check_cell_str(recs, f"Table 1.4b {r[0]} {c}", cell, k, float(pr[c]))
        tilts.append(float(pr["median_tilt_deg"]))
    return dict(n_rows=len(rows), all_categories_present=bool({r[0] for r in rows} == set(d["category"])), sorted_ascending_by_tilt=bool(all(x <= y for x, y in zip(tilts, tilts[1:]))))


def table_15a(recs: list, N: Numbers, lines: list[str]) -> None:
    start = next(i for i, ln in enumerate(lines) if ln.startswith("Table 1.5a"))
    header, rows = parse_md_table(lines, start)
    cols = [("n_items", "i"), ("r_h", "3"), ("r_L", "3"), ("r_W", "3"), ("height_cube_pct", "1"), ("long_cube_pct", "1"), ("signed_cube_pct", "1"), ("cover_2mm", "3"), ("az_gap_deg", "1")]
    d = N.T["doc_extent"]
    for r in rows:
        pr = d[(d["capture"] == r[0]) & (d["masks"] == r[1]) & (d["rung"] == r[2]) & (d["sensor"] == r[3])].iloc[0]
        for (c, k), cell in zip(cols, r[4:]):
            check_cell_str(recs, f"Table 1.5a {r[0]} {r[1]} {r[2]} {r[3]} {c}", cell, k, float(pr[c]))


def doc_paragraph_expectations(N: Numbers, F: dict) -> dict[str, list]:
    """The expected numbers of every prose paragraph of section 1 that has any, in order of appearance, keyed by the first words of the paragraph."""
    S = lambda *x: [("s", v) for v in x]
    tri, sg = N.tri, N.signed
    ex: dict[str, list] = {}
    ex["Sources: `ceil/q1_tables.csv`, `ceil/q2_tables.csv`, `ceil/align_summary.csv`, `ceil/by_category.csv`"] = S(B_REG, SEED_REG, 46)
    ex["The oracle batch ran 276 cells"] = ([("i", F["n_cells"]), ("i", F["n_scenes"]), ("i", F["n_groups"]), ("i", F["n_meshes"]), ("i", F["groups_12"]), ("s", 12), ("i", F["small_group_meshes"]),
                                             ("i", F["t6_cells"]), ("i", F["t6_cells"]), ("i", F["dirty_receipts"]), ("s", "1e-9")]
                                            + [("s", v, "narrative of the dry runs, not re-derivable") for v in (7, 9, 12, 12, 9, 9)])
    ex["Table 1.2a, GT masks"] = S(46)
    ex["With the exact true shape"] = (tri(GA, "TRUE|V_close") + sg(GA, "TRUE|V_close") + tri(GA, PLANE) + tri(GA, BLEND) + tri(GA, "TRUE|V_close", "d_plane") + tri(GA, "TRUE|V_close", "d_bl75") + S(0)
                                       + tri(GA, "O_hid1") + tri(GA, "O_hid2") + tri(GA, "TRUE|V_tight") + sg(GA, "TRUE|V_tight") + tri(GA, "TRUE|V_tight_shell") + tri(GA, "TRUE|V_mesh")
                                       + tri(GA, "TRUE|V_close_unclipped"))
    ex["At rung NP (ground-truth poses"] = (tri(GNP, "TRUE|V_close") + tri(GNP, PLANE) + tri(GNP, BLEND) + tri(GNP, "O_hid1") + tri(GNP, "O_hid2") + tri(GNP, "TRUE|V_close", "d_plane") + tri(GNP, "TRUE|V_close", "d_bl75")
                                            + tri(GNP, "TRUE|V_tight") + tri(SA, "TRUE|V_close") + tri(SA, PLANE) + tri(SA, BLEND) + tri(SA, "TRUE|V_tight") + S(20) + [("i", N.n_items(G20))]
                                            + tri(G20, "TRUE|V_close") + tri(G20, PLANE) + tri(G20, BLEND) + tri(G20, "O_hid1") + tri(G6, "TRUE|V_close") + tri(G6, PLANE) + tri(G6, BLEND))
    ex["Table 1.3a, GT masks"] = S(46, 7, 8)
    ex["The volume of SAM 3D's mesh"] = (tri(GA, "SAM|aligned") + sg(GA, "SAM|aligned") + [("1", N.point(GA, "SAM|aligned", "p90_ip"))] + tri(GA, "SAMbest|aligned") + sg(GA, "SAMbest|aligned") + tri(GA, "SAM8|aligned")
                                        + tri(GA, "SAM|V_close") + tri(GA, "SAM|V_tight") + tri(GA, "SAMbest|V_close") + S(8) + tri(GA, "SAM8|V_close")
                                        + tri(GA, "SAM|V_close", "d_plane") + tri(GA, "SAMbest|V_close", "d_plane") + tri(GA, "SAM8|V_close", "d_plane") + S(8)
                                        + tri(GA, "SAM|V_close", "d_bl75") + tri(GA, "SAMbest|V_close", "d_bl75") + tri(GA, "SAM8|V_close", "d_bl75")
                                        + tri(GA, "SAM|V_mesh") + tri(GA, "SAMbest|V_mesh") + S(8) + tri(GA, "SAM8|V_mesh")
                                        + tri(SA, "SAM|aligned") + tri(SA, "SAM|V_close") + tri(GNP, "SAM|aligned") + tri(GNP, "SAM|V_close"))
    ex["The planner's expectation for Q2"] = S(10)
    ex["Table 1.3b, IoU"] = [("i", F["n_gt_meshes"])]
    a = N.align
    ex["The IoU of a mesh at its best placement"] = (
        [("3", a("mesh", "iou")["median"]), ("i", a("mesh", "iou")["n"]), ("3", a("mesh", "iou")["p10"]), ("3", a("mesh", "iou")["p90"])]
        + [("3", a("item_median_over_views", "iou")[c]) for c in ("median", "median_lo", "median_hi")] + [("3", a("item_best_view", "iou")[c]) for c in ("median", "median_lo", "median_hi")]
        + [("2", a("item_median_over_views", "chamfer_mm")[c]) for c in ("median", "median_lo", "median_hi")] + [("2", a("item_best_view", "chamfer_mm")[c]) for c in ("median", "median_lo", "median_hi")]
        + S(8) + [("3", a("mesh_8_parameters", "iou8")["median"])] + S(7) + [("3", a("mesh_8_parameters", "iou8_minus_iou7")["median"])] + S("0.02")
        + [("1", 100 * a("starts", "share_e0_start_alone_misses_by_over_0.02")["median"]), ("1", 100 * a("starts", "share_best_start_is_e0i")["median"])] + S(0)
        + [("1", 100 * a("starts", "share_best_start_is_upright_yaw0")["median"])] + S("0.8") + [("3", a("starts", "share_iou_below_0.8")["median"])])
    cv = N.T["by_convexity"]
    cvx, ccv = cv[cv["convex"] == "convex"].iloc[0], cv[cv["convex"] == "concave"].iloc[0]
    cat = N.category_value
    ex["By the error of SAM V_close"] = ([("1", cat(c, "ape_SAM|V_close")) for c in ("kiwi", "lemon", "sweet potato", "edamame", "lobster", "asparagus")]
                                         + [("1", cat(c, "ape_SAM|aligned")) for c in ("apple", "lime", "strawberry", "lobster", "edamame", "peach")] + [("i", cvx["n_items"]), ("i", ccv["n_items"])]
                                         + [(k, v) for col, k in (("ape_plane|stock", "1"), ("ape_SAM|aligned", "1"), ("ape_SAM|V_close", "1"), ("iou_median", "1")) for v in (cvx[col], ccv[col])])
    ex["Table 1.4a, item level"] = S(8)
    p = N.placement
    ipp, v3p = p("e0", "gt", "ip"), p("e0", "gt", "v3b")
    ex["For GT masks the oracle scale"] = ([("2", ipp["median_scale_ratio"]), ("2", v3p["median_scale_ratio"]), ("2", ipp["median_scale_ratio_pose"])]
                                           + [("1", ipp["median_tilt_deg"]), ("1", v3p["median_tilt_deg"]), ("1", ipp["p90_tilt_deg"]), ("1", v3p["p90_tilt_deg"])]
                                           + [("1", ipp["median_yaw_deg"]), ("1", v3p["median_yaw_deg"]), ("1", ipp["p90_yaw_deg"]), ("1", v3p["p90_yaw_deg"])]
                                           + [("1", ipp["median_shift_inplane_mm"]), ("1", v3p["median_shift_inplane_mm"]), ("1", ipp["p90_shift_inplane_mm"]), ("1", v3p["p90_shift_inplane_mm"])]
                                           + [("1", ipp["median_shift_vertical_mm"]), ("1", v3p["median_shift_vertical_mm"]), ("1", ipp["p90_shift_vertical_mm"]), ("1", v3p["p90_shift_vertical_mm"])]
                                           + [("2", ipp["median_k8"]), ("2", ipp["p90_k8"])]
                                           + [("1", N.placement_ci(q)[c]) for q in ("tilt_deg", "yaw_deg", "shift_inplane_mm") for c in ("median", "median_lo", "median_hi")])
    ex["Table 1.5a, per cell group"] = S(46, 3, 2, 3, 3, 2)
    ex["1. At the standard capture"] = (N.ext_tri("T0", "gt", "B", "ip", "signed_cube_pct") + N.ext_tri("T0", "gt", "B", "v3b", "signed_cube_pct") + sg(GA, "O_ext")
                                        + [("3", N.ext("T0", "gt", "B", "ip", "r_h")["median"]), ("3", N.ext("T0", "gt", "B", "v3b", "r_h")["median"]),
                                           ("1", N.ext("T0", "gt", "B", "ip", "height_cube_pct")["median"]), ("1", N.ext("T0", "gt", "B", "v3b", "height_cube_pct")["median"])] + S(3)
                                        + [("1", N.ext("T0", "gt", "B", "ip", "long_cube_pct")["median"]), ("1", N.ext("T0", "gt", "B", "v3b", "long_cube_pct")["median"])])
    ex["2. At the complete-coverage capture"] = (N.ext_tri("T6", "gt", "B", "ip", "signed_cube_pct") + N.ext_tri("T6", "gt", "B", "v3b", "signed_cube_pct") + N.ext_tri("T6", "gt", "NP", "ip", "signed_cube_pct")
                                                 + N.ext_tri("T0", "gt", "NP", "ip", "signed_cube_pct") + [("1", N.ext("T0", "gt", "B", "ip", "az_gap_deg")["median"]), ("1", N.ext("T6", "gt", "B", "ip", "az_gap_deg")["median"])] + S(3)
                                                 + N.paired_tri("B", "ip", "s_ext_cubed") + N.paired_tri("B", "v3b", "s_ext_cubed") + N.paired_tri("NP", "ip", "s_ext_cubed") + N.paired_tri("B", "ip", "r_h"))
    pk = N.T["picks_gap"].set_index("prefix")
    ex["3. Coverage is not what drives it"] = ([("i", F["n_t0_scenes"]), ("2", N.corr("T0", "gt", "B", "ip", "az_gap_deg", "r_L"))] + S(2, 3) + [("2", N.corr("T0", "gt", "B", "v3b", "cover_2mm", "s_ext_cubed"))] + S(12)
                                               + [("1", pk.loc["gt", "median_max_az_gap_deg"]), ("1", pk.loc["sam", "median_max_az_gap_deg"]), ("1", pk.loc["gt", "median_pool_max_az_gap_deg"]),
                                                  ("1", pk.loc["sam", "median_pool_max_az_gap_deg"]), ("i", pk.loc["gt", "n"])] + S(82))
    I_ = F["identities"]
    ex["(I1) and (I2) hold"] = ([("i", F["n_cells"]), ("s", "1e-9"), ("s", 1), ("e", I_["max_abs_surv_diff"]), ("e", I_["max_abs_v_carve_diff"]), ("e", I_["max_abs_hidden_ml_diff"]), ("i", F["n_cells"]),
                                 ("b", F["quantum_v_carve"], "bound: half a unit of the 10th significant digit of the largest v_carve; the capture-derived values are not committed"),
                                 ("b", F["quantum_hidden"], "bound: half a unit of the 10th significant digit of the largest hidden_ml; the capture-derived values are not committed"),
                                 ("e", I_["max_abs_vtight_rel"]), ("e", I_["median_abs_vtight_rel"]), ("s", 27), ("s", 4),
                                 ("2", I_["median_x_minus_fp_unseen"]), ("s", 4), ("2", I_["median_x_minus_u"]), ("2", I_["median_fn_unseen"]), ("1", I_["median_fp_other"]), ("2", I_["median_v_close_minus_o_hid1"]), ("s", 3),
                                 ("e", F["o_ext_max_rel_diff"])])
    ex["Simulated renders, not photographs"] = [("i", N.n_items(GA)), ("i", F["n_categories"]), ("s", 9), ("s", 1, "typical registration residual, see the sentence checks"), ("s", 2)]
    return ex


def doc_check(N: Numbers, F: dict, text: str) -> dict:
    """Section 1 of the doc against my numbers: every table cell and every number of the prose."""
    lines = text.split("\n")
    i0 = next(i for i, ln in enumerate(lines) if ln.startswith("## 1. Ceilings"))
    i1 = next((i for i in range(i0 + 1, len(lines)) if lines[i].startswith("## ")), len(lines))      # section 1 ends at the next '## ' heading: a note or section appended after it is not read as part of it
    sec = lines[i0:i1]
    recs: list = []
    info = {}
    info["table_1.2a"] = table_q(recs, N, sec, "Table 1.2a", Q1_ARMS)
    info["table_1.3a"] = table_q(recs, N, sec, "Table 1.3a", Q2_ARMS)
    table_13b(recs, N, sec)
    info["table_1.3c"] = table_13c(recs, N, sec)
    table_14a(recs, N, sec)
    info["table_1.4b"] = table_14b(recs, N, sec)
    table_15a(recs, N, sec)
    ex = doc_paragraph_expectations(N, F)
    covered, uncovered = set(), []
    for ln in sec:
        if ln.startswith("|") or not ln.strip() or ln.startswith("#"):
            continue
        toks = numeric_tokens(ln)
        key = next((k for k in ex if ln.startswith(k)), None)
        if key is None:
            if toks:
                uncovered.append(ln[:60])
            continue
        covered.add(key)
        check_paragraph(recs, key[:40], ln, ex[key])
    info["paragraphs_expected"] = len(ex)
    info["paragraphs_found"] = len(covered)
    info["paragraphs_not_found"] = [k[:50] for k in ex if k not in covered]
    info["paragraphs_with_numbers_not_covered"] = uncovered
    return dict(records=recs, info=info)


def doc_facts(rows: pd.DataFrame, align: pd.DataFrame, extent: pd.DataFrame, ide: pd.DataFrame, gates: dict, cat_of: dict) -> dict:
    """The counts and magnitudes that the prose of section 1 quotes and that I can derive from the committed rows (not from the track's code)."""
    sizes = align.groupby(["scene", "masks"]).size()
    t0 = extent[extent["capture"] == "T0"].set_index(["scene", "sensor", "masks", "rung"])
    o = rows[rows["arm"] == "O_ext"]
    rel = [abs(float(t0.loc[(r["scene"], r["sensor"], r["masks"], r["rung"]), "s_ext_cubed"]) * float(r["true_vol_ml"]) - float(r["volume_ml"])) / float(r["volume_ml"]) for r in o.to_dict("records")]
    base = rows[rows["arm"] == PLANE]
    quantum = lambda x: 0.5 * 10.0 ** (math.floor(math.log10(x)) - 9)
    F = dict(n_cells=int(rows.drop_duplicates(["scene", "sensor", "masks", "rung"]).shape[0]), n_scenes=int(rows["scene"].nunique()), n_groups=int(len(sizes)), n_meshes=int(len(align)),
             groups_12=int((sizes == 12).sum()), groups_not_12=int((sizes != 12).sum()), small_group_meshes=int(sizes[sizes != 12].iloc[0]) if (sizes != 12).any() else 0,
             t6_cells=int((extent["capture"] == "T6").sum()), dirty_receipts=len(gates.get("dirty_receipts", [])), n_gt_meshes=int((align["masks"] == "gt").sum()),
             n_t0_scenes=int(len(extent[(extent["capture"] == "T0") & (extent["masks"] == "gt") & (extent["rung"] == "B") & (extent["sensor"] == "ip")])), n_categories=len(set(cat_of[s] for s in rows["scene"].unique())),
             quantum_v_carve=quantum(float(base["v_carve"].max())), quantum_hidden=quantum(float(base["hidden_ml"].max())), o_ext_max_rel_diff=float(max(rel)),
             identities=dict(max_abs_surv_diff=float(ide["surv_diff"].abs().max()), max_abs_v_carve_diff=float(ide["v_carve_diff"].abs().max()), max_abs_hidden_ml_diff=float(ide["hidden_ml_diff"].abs().max()),
                             max_abs_vtight_rel=float(ide["vtight_diff_rel_true"].abs().max()), median_abs_vtight_rel=float(ide["vtight_diff_rel_true"].abs().median()),
                             median_x_minus_fp_unseen=float(ide["x_minus_fp_unseen"].median()), median_x_minus_u=float(ide["x_minus_u"].median()), median_fn_unseen=float(ide["fn_unseen"].median()),
                             median_fp_other=float(ide["fp_other"].median()), median_v_close_minus_o_hid1=float(ide["v_close_minus_o_hid1"].median())))
    return F


# ----------------------------------------------------------------------------------------------- part 6, continued: the sentences that rest on numbers
def paired_difference(cell: dict, a: str, b: str, set_name: str = "all46", pop: str = "all", B: int = B_REG, seed: int = SEED_REG) -> dict:
    """score(a) - score(b) with its category-clustered interval at the registered seed (a difference that the committed tables do not carry)."""
    ctx = select_items(cell, set_name, pop, [a, b, PLANE, BLEND])
    uniq, code = category_codes(ctx["cat"])
    rep = replicate_stats(ctx, [a, b, PLANE, BLEND], draw_counts(len(uniq), B, seed), code)
    diff = rep[(a, "score")] - rep[(b, "score")]
    st = {x: arm_stats(ctx, x) for x in (a, b)}
    sc = {x: max(st[x]["ip"]["median"], st[x]["v3b"]["median"]) for x in (a, b)}
    lo, hi = interval_ends(diff)
    return dict(point=sc[a] - sc[b], lo=lo, hi=hi, score_a=sc[a], score_b=sc[b], median_ip_a=st[a]["ip"]["median"], median_ip_b=st[b]["ip"]["median"], median_v3b_a=st[a]["v3b"]["median"], median_v3b_b=st[b]["v3b"]["median"])


def a2_check(N: Numbers, text: str) -> list[dict]:
    """The numbers of amendment A2 items 1 and 4 (the planner's text that quotes the ceilings and prunes a composition by them) against my numbers."""
    tri, sg = N.tri, N.signed
    p = N.placement("e0", "gt", "ip")
    v3 = N.placement("e0", "gt", "v3b")
    recs: list = []
    lines = text.split("\n")
    l1 = next(ln for ln in lines if ln.startswith("1. *What section 1 showed*"))
    exp1 = ([("s", 46)] + tri(GA, "TRUE|V_close") + [("1", N.point(GA, PLANE, "score"))] + tri(GA, "TRUE|V_tight") + sg(GA, "TRUE|V_tight") + [("1", N.point(GA, "TRUE|V_mesh", "score"))]
            + tri(GA, "SAM|aligned") + tri(GA, "SAMbest|aligned") + tri(GA, "SAM8|aligned") + [("2", p["median_k8"]), ("2", p["p90_k8"])]
            + [("3", N.ext("T0", "gt", "B", "ip", "r_h")["median"]), ("3", N.ext("T0", "gt", "B", "v3b", "r_h")["median"]), ("2", N.ext("T0", "gt", "B", "ip", "r_L")["median"])]
            + [("i", p["median_tilt_deg"]), ("i", v3["median_tilt_deg"]), ("i", 100 * (p["median_scale_ratio"] - 1)), ("i", 100 * (v3["median_scale_ratio"] - 1)), ("s", "0.10")])
    check_paragraph(recs, "A2 item 1", l1, exp1)
    recs.append(dict(paragraph="A2 item 1", index=-3, token="0.97 for the long extent at both sensors", expected=f"{N.ext('T0', 'gt', 'B', 'v3b', 'r_L')['median']:.2f}", kind="number",
                     ok=bool(f"{N.ext('T0', 'gt', 'B', 'v3b', 'r_L')['median']:.2f}" == "0.97"), strict=True, note="r_L under lidar_v3b"))
    l4 = next(ln for ln in lines if ln.startswith("4. *Pruning of compositions by their ceiling"))
    check_paragraph(recs, "A2 item 4", l4, [("1", N.point(GA, "TRUE|V_tight", "score")), ("1", N.point(GA, PLANE, "score")), ("1", N.point(GA, "TRUE|V_close", "score")), ("1", N.point(GA, "TRUE|V_mesh", "score"))])
    return recs


def a2_pruning_robustness(mc: dict, N: Numbers) -> list[dict]:
    """A2 item 4 prunes a composition whose TRUE x ORACLE score is above plane closing's (GT masks, rung B, T0, all items).  How often is that so when the categories are resampled: the share of the pooled
    replicates (seeds x B) of score(TRUE|composition) - score(plane|stock) that are above 0, next to the point difference."""
    out = []
    for comp in ("V_close", "V_tight", "V_mesh"):
        key = (GA, f"TRUE|{comp}", "d_plane")
        x = mc["pooled"][key].astype(np.float64)
        out.append(dict(composition=comp, true_score=N.point(GA, f"TRUE|{comp}", "score"), plane_score=N.point(GA, PLANE, "score"), point_difference=N.point(GA, f"TRUE|{comp}", "d_plane"),
                        point_rule_prunes=bool(N.point(GA, f"TRUE|{comp}", "d_plane") > 0), share_of_replicates_above_plane=float((x > 0).mean()), share_of_replicates_at_or_below_plane=float((x <= 0).mean()), n_replicates=int(len(x))))
    return out


def sentence_checks(N: Numbers, cells: dict, extent: pd.DataFrame, gates: dict, F: dict, ledger_frame: pd.DataFrame | None = None, align: pd.DataFrame | None = None) -> list[dict]:
    """The sentences of section 1 that state or imply a comparison, each against the numbers it rests on."""
    out: list[dict] = []

    def add(sid, where, sentence, verdict, evidence, note=""):
        out.append(dict(id=sid, where=where, sentence=sentence, verdict=verdict, evidence=evidence, note=note))

    gt, gnp = cells[("gt", "B")], cells[("gt", "NP")]
    # 1. V_close close to O_hid1 (the planner's expectation, quoted)
    pdiff = paired_difference(gt, "TRUE|V_close", "O_hid1")
    add("S01", "1.2", "The planner's expectation (section 0.10) was V_close close to O_hid1: O_hid1 scores 6.0 [4.8, 11.5]", "supported",
        f"TRUE V_close {pdiff['score_a']:.2f} against O_hid1 {pdiff['score_b']:.2f}: difference {pdiff['point']:.2f} [{pdiff['lo']:.2f}, {pdiff['hi']:.2f}] (includes 0); ip {pdiff['median_ip_a']:.2f} against {pdiff['median_ip_b']:.2f}, v3b {pdiff['median_v3b_a']:.2f} against {pdiff['median_v3b_b']:.2f}",
        "the doc quotes the expectation and the number, it does not assert closeness; the numbers are close")
    v_t, v_h2 = N.point(GA, "TRUE|V_tight", "score"), N.point(GA, "O_hid2", "score")
    add("S02", "1.2", "V_tight is far from its expectation (O_hid2 2.5 [1.3, 3.8]): V_tight scores 16.6", "supported", f"V_tight {v_t:.2f} against O_hid2 {v_h2:.2f}: {v_t - v_h2:.1f} points apart")
    # 3. the plane clip costs nothing
    ev = []
    for name, c in (("B", gt), ("NP", gnp)):
        for sen in SENSORS:
            a = ape(c["vol"]["TRUE|V_mesh"][sen], c["true"])
            ev.append(f"rung {name} {sen}: median {np.median(a):.3f}, p90 {np.percentile(a, 90):.2f}, max {a.max():.1f}, {int((a > 1).sum())} of {len(a)} items above 1 %")
    anp = ape(gnp["vol"]["TRUE|V_mesh"]["ip"], gnp["true"])
    add("S03", "1.2", "V_mesh of the true shape scores 0.1 [0.0, 0.5]: the plane clip itself costs nothing", "supported with qualification", "; ".join(ev),
        f"true at the median; at rung NP, where no registration enters, {int((anp > 1).sum())} of 46 items lose more than 1 % and the worst loses {anp.max():.1f} %")
    # 4. the clip of X_M never changes the median
    n_diff = n_cmp = 0
    for ctxk in sorted(set(N.q.index.get_level_values("ctx"))):
        for a, b in (("TRUE|V_close", "TRUE|V_close_unclipped"), ("SAM|V_close", "SAM|V_close_unclipped")):
            n_cmp += 1
            n_diff += int(max(abs(N.point(ctxk, a, "median_ip") - N.point(ctxk, b, "median_ip")), abs(N.point(ctxk, a, "median_v3b") - N.point(ctxk, b, "median_v3b"))) > 1e-12)
    add("S04", "1.2", "The clip of X_M never changes the median (V_close unclipped 7.0 [4.3, 12.3])", "supported", f"medians of V_close and V_close unclipped equal in {n_cmp - n_diff} of {n_cmp} (context, family) pairs under both sensors",
        "the p90 does differ (v3b 39.1 against 39.7 in Table 1.2a)")
    # 5. the category rankings
    bc = N.T["by_category"].set_index("category")
    best = [str(x) for x in bc["ape_SAM|V_close"].sort_values().index[:3]], [str(x) for x in bc["ape_SAM|V_close"].sort_values(ascending=False).index[:3]]
    best2 = [str(x) for x in bc["ape_SAM|aligned"].sort_values().index[:3]], [str(x) for x in bc["ape_SAM|aligned"].sort_values(ascending=False).index[:3]]
    ok5 = best == (["kiwi", "lemon", "sweet potato"], ["edamame", "lobster", "asparagus"]) and best2 == (["apple", "lime", "strawberry"], ["lobster", "edamame", "peach"])
    add("S05", "1.3", "By the error of SAM V_close the best categories are kiwi, lemon, sweet potato and the worst edamame, lobster, asparagus; by the aligned mesh alone the best are apple, lime, strawberry and the worst lobster, edamame, peach",
        "supported" if ok5 else "not supported as written", f"SAM V_close best {best[0]}, worst {best[1]}; aligned best {best2[0]}, worst {best2[1]}")
    # 6. the multi-start shares and what iou_e0 is
    a = N.align
    add("S06", "1.3", "the polished E0 start alone misses the winning IoU by more than 0.02 in 18.7 % of the meshes", "supported with qualification",
        f"share of meshes with iou - iou_e0 > 0.02 = {100 * a('starts', 'share_e0_start_alone_misses_by_over_0.02')['median']:.2f} %; p10 of iou - iou_e0 = {a('starts', 'iou_minus_iou_e0_start_only')['p10']:.4f} (negative: iou_e0 exceeds the winning IoU for more than a tenth of the meshes)",
        "the number is reproduced as mean((iou - iou_e0) > 0.02); that iou_e0 is the IoU of the POLISHED E0 start is not in the committed rows or the registered text (0.12 (d) records 'the IoU of every start'); the winning IoU is evaluated on up to ten times more points than the search (0.12 (d)), which can make iou_e0 exceed it")
    # 7. the scale: extent step moves the scale away from the oracle's
    ip, v3 = N.placement("e0", "gt", "ip"), N.placement("e0", "gt", "v3b")
    d_mid = {s: abs(math.log(float(r["median_scale_ratio"]))) for s, r in (("ip", ip), ("v3b", v3))}
    d_pose = {s: abs(math.log(float(r["median_scale_ratio_pose"]))) for s, r in (("ip", ip), ("v3b", v3))}
    add("S07", "1.4", "the extent step moves the scale away from the oracle's, more under lidar_v3b", "supported with qualification",
        f"abs(ln(oracle scale / scale)) for SAM 3D's own pose scale -> the midterm's extent-scaled mesh: ip {d_pose['ip']:.3f} -> {d_mid['ip']:.3f}, v3b {d_pose['v3b']:.3f} -> {d_mid['v3b']:.3f} (medians of the item-level ratios; the pose scale is 2.7 % above the oracle's, the midterm scale 3.2 % below at ip and 10 % below at v3b)",
        "clearly true at v3b; at ip the distance changes from 2.7 % to 3.3 %, on the other side of the oracle's value: no movement away that the numbers can distinguish")
    # 8. which extent is off
    rh, rl, rw = [N.ext("T0", "gt", "B", s, q)["median"] for s in SENSORS for q in ("r_h", "r_L", "r_W")][0::3], [N.ext("T0", "gt", "B", s, q)["median"] for s in SENSORS for q in ("r_h", "r_L", "r_W")][1::3], \
        [N.ext("T0", "gt", "B", s, q)["median"] for s in SENSORS for q in ("r_h", "r_L", "r_W")][2::3]
    add("S08", "1.5", "The height is the quantity that is off: r_h 0.938 (ip), 0.882 (v3b); the long extent is about 3 per cent short in both sensors", "supported",
        f"shortfall of r_h {100 * (1 - rh[0]):.1f} / {100 * (1 - rh[1]):.1f} %, of r_L {100 * (1 - rl[0]):.1f} / {100 * (1 - rl[1]):.1f} %, of r_W {100 * (1 - rw[0]):.1f} / {100 * (1 - rw[1]):.1f} % (ip / v3b)",
        "the short extent (r_W, not used by the step) is as short as the long one at ip (3.1 %); the height is the largest shortfall at both sensors")
    # 9. T6: the error does not shrink
    pr = {k: N.paired_tri(*k) for k in (("B", "ip", "s_ext_cubed"), ("B", "v3b", "s_ext_cubed"), ("NP", "ip", "s_ext_cubed"))}
    add("S09", "1.5", "At the complete-coverage capture T6 the error does not shrink", "supported",
        "; ".join(f"{k[0]} {k[1]}: T6 minus T0 of s_ext^3 = {v[0][1]:.3f} [{v[1][1]:.3f}, {v[2][1]:.3f}]" for k, v in pr.items()),
        "the point estimate is below 0 in all three (the factor is lower at T6: the loss is larger); at v3b rung B the interval [-0.032, 0.020] includes 0, so there is no detectable change there; nowhere does the interval show a gain beyond +0.020")
    # 10. coverage is not what drives it
    ec = N.T["extent_corr"]
    c0 = ec[(ec["capture"] == "T0") & (ec["masks"] == "gt") & (ec["rung"] == "B")]
    sig = c0[c0["p"] < 0.05]
    add("S10", "1.5", "Coverage is not what drives it: rank correlation of the largest azimuth gap with r_L is -0.09; the fraction of the true surface covered within 2 mm correlates with s_ext^3 at 0.35 under v3b", "supported with qualification",
        "T0 GT rung B: " + "; ".join(f"{r['sensor']} {r['x']} vs {r['y']}: rho {r['spearman']:.2f} (p {r['p']:.3f})" for r in c0.to_dict("records")),
        f"for the azimuth gap, true (|rho| at most {c0[c0['x'] == 'az_gap_deg']['spearman'].abs().max():.2f} at T0 GT rung B, {ec[ec['x'] == 'az_gap_deg']['spearman'].abs().max():.2f} over all {int((ec['x'] == 'az_gap_deg').sum())} azimuth-gap cells of extent_corr.csv); the 2 mm coverage under v3b is the exception: rho 0.35 (p 0.016) with s_ext^3 and 0.30 (p 0.040) with r_h, i.e. about 12 % of the rank variance: the sentence's own 0.35 does not fit 'not what drives it'; {len(sig)} of {len(c0)} T0 rung-B correlations have p < 0.05; all cells with p < 0.05 ({int((ec['p'] < 0.05).sum())} of {len(ec)}): " + "; ".join(f"{r['capture']} {r['rung']} {r['sensor']} {r['x']} vs {r['y']}: rho {r['spearman']:.2f} (p {r['p']:.3f})" for r in ec[ec["p"] < 0.05].to_dict("records")))
    # 11. the planner's expectation for T6
    add("S11", "1.5", "The planner's expectation (section 0.10) that the extent of the observed points is much better at the complete-coverage capture is not what the numbers show", "supported", "same numbers as S09")
    # 12. rung NP, both sensors the same
    de = N.T["doc_extent"]
    np_rows = de[(de["rung"] == "NP") & (de["masks"] == "gt")]
    same = all(np.allclose(np_rows[np_rows["capture"] == cap][np_rows.columns.difference(["sensor"])].select_dtypes("number").iloc[0], np_rows[np_rows["capture"] == cap][np_rows.columns.difference(["sensor"])].select_dtypes("number").iloc[1], atol=0, rtol=0) for cap in ("T0", "T6"))
    add("S12", "1.5", "At rung NP both sensors give the same numbers (the clean depth is the same)", "supported" if same else "not supported as written", "doc_extent rows of rung NP: ip and v3b identical in every column at T0 and T6" if same else "the two sensors differ")
    # 13. no mesh failed
    al = gates.get("aligned", {})
    eq = all(v[0] == v[1] for v in al.values()) if al else False
    add("S13", "1.1", "aligned 1101 SAM 3D meshes to the true shape (91 groups with 12 meshes, one with 9); no mesh failed", "supported" if eq else "not supported as written",
        f"gates_ceil.json: {len(al)} groups, aligned = attempted in {sum(v[0] == v[1] for v in al.values())} of them; {F['n_meshes']} meshes in align_rows.csv; {F['groups_12']} groups of 12, {F['groups_not_12']} of {F['small_group_meshes']}",
        "'no mesh failed' is true of the meshes attempted; why the one group has 9 meshes (fewer usable views than 12) is not in the committed files")
    # 14. the registration residual, and the registration dominating V_tight of thin items
    reg = extent[(extent["capture"] == "T0") & (extent["rung"] == "B") & (extent["masks"] == "gt")]["register_resid_mm"]
    q = reg.quantile([0.1, 0.25, 0.5, 0.75, 0.9])
    add("S14", "1.7", "the registration the budget uses (a residual of 1 to 2 mm)", "supported with qualification",
        f"T0 rung B residual: median {q[0.5]:.2f} mm, quartiles {q[0.25]:.2f} to {q[0.75]:.2f}, 10th to 90th percentile {q[0.1]:.2f} to {q[0.9]:.2f}, largest {reg.max():.2f}", "typical, not a bound: a quarter of the cells exceed 2.0 mm")
    ev = []
    thin = gt["true"] < SMALL_ML
    spear = {}
    ereg = extent[(extent["capture"] == "T0") & (extent["rung"] == "B") & (extent["masks"] == "gt")]
    for sen in SENSORS:
        ab, an = ape(gt["vol"]["TRUE|V_tight"][sen], gt["true"]), ape(gnp["vol"]["TRUE|V_tight"][sen], gnp["true"])
        r = ereg[ereg["sensor"] == sen].set_index("scene").loc[gt["scenes"], "register_resid_mm"].to_numpy()
        spear[sen] = spearman_rho(r[thin], ab[thin])
        ev.append(f"{sen}: items below 20 mL (n = {int(thin.sum())}) V_tight error median {np.median(ab[thin]):.1f} at rung B against {np.median(an[thin]):.1f} at rung NP (median paired excess {np.median((ab - an)[thin]):.1f}), larger items {np.median(ab[~thin]):.1f} against {np.median(an[~thin]):.1f}; rank correlation of the residual with the error among the thin items {spear[sen]:.2f}")
    add("S15", "1.7", "the registration ... dominates V_tight of the true shape for thin items", "not supported as written", "; ".join(ev),
        "rung B costs the thin items 13 to 26 points more than rung NP, but the error at NP (no registration) is already 19 %; B differs from NP in the depth noise and pose error as well, so the rows cannot attribute the excess to the registration; among the thin items a larger residual goes with a smaller error (n = 9)")
    # 15. the noise floor
    add("S16", "1.3", "The IoU of voxel solids has a noise floor of a few per cent", "not checkable from the rows", f"the committed rows hold one IoU per mesh; the spread between iou and iou_e0 has p10 {a('starts', 'iou_minus_iou_e0_start_only')['p10']:.4f}", "no repeated measurement of the same placement is committed")
    # 16. O_ext = the signed median of the step
    se = N.ext("T0", "gt", "B", "ip", "signed_cube_pct")["median"], N.ext("T0", "gt", "B", "v3b", "signed_cube_pct")["median"]
    qo = N.point(GA, "O_ext", "signed_ip"), N.point(GA, "O_ext", "signed_v3b")
    add("S17", "1.5", "which is the signed median of O_ext of the earlier track (-12.8 / -19.8)", "supported" if max(abs(se[0] - qo[0]), abs(se[1] - qo[1])) < 1e-6 else "not supported as written",
        f"signed_cube_pct medians {se[0]:.6f} / {se[1]:.6f}; signed medians of O_ext in the Q1 table {qo[0]:.6f} / {qo[1]:.6f}")
    # 17. the wording of the paired difference
    ep = N.T["extent_paired"]
    r = ep[(ep["rung"] == "B") & (ep["sensor"] == "ip") & (ep["quantity"] == "s_ext_cubed")].iloc[0]
    add("S18", "1.5", "Paired on the same scenes (`ceil/extent_paired.csv`, T6 minus T0 of the median of s_ext^3): ip, rung B -0.051 [-0.071, -0.040]", "supported with qualification",
        f"median over scenes of the paired difference (T6 - T0) = {r['median_diff']:.4f}; difference of the two medians = {r['median_T6'] - r['median_T0']:.4f}",
        "the printed number is the first; the words 'T6 minus T0 of the median of s_ext^3' read as the second (-0.062 at ip rung B): all 28 rows of extent_paired.csv differ between the two readings")
    # 17b. E0i falls back to E0, flagged, and never decides the alignment
    al = align if align is not None else load_align()
    nan = al[al["iou_e0i"].isna()]
    pl_rows = load_placement()
    e0i_keys = set(zip(pl_rows[(pl_rows["placement"] == "e0i") & (pl_rows["sensor"] == "ip")]["scene"], pl_rows[(pl_rows["placement"] == "e0i") & (pl_rows["sensor"] == "ip")]["masks"], pl_rows[(pl_rows["placement"] == "e0i") & (pl_rows["sensor"] == "ip")]["frame"]))
    no_e0i = set(zip(al["scene"], al["masks"], al["frame"])) - e0i_keys
    ok20 = bool((nan["start"] != "e0i").all() and bool(al["iou_e0i"].isna().equals(al["e0i_resid_mm"].isna())) and no_e0i == set(zip(nan["scene"], nan["masks"], nan["frame"])))
    add("S20", "1.1", "E0i falls back to E0, flagged, and never decides the alignment", "supported" if ok20 else "not supported as written",
        f"{len(nan)} meshes (scenes {', '.join(sorted(set(nan['scene'])))}) have no E0i IoU and no E0i residual (the flag); the winning start of each is an E0 start ({nan['start'].value_counts().to_dict()}); the ip E0i placement rows are absent for exactly these meshes",
        "at lidar_v3b the E0i placement of a further 15 meshes is absent (the doc does not mention it; the reason is not in the committed files)")
    # 17c. structural statements of 1.7 that the rows decide
    ir = load_item_rows()
    o_by = ir[ir["arm"].isin(["O_hid1", "O_hid2"])].groupby("masks").size().to_dict()
    add("S21", "1.7", "The budget ceilings O_hid1 and O_hid2 exist for GT masks only", "supported" if set(o_by) == {"gt"} else "not supported as written", f"rows of O_hid1 and O_hid2 by mask source: {o_by}")
    t6 = int(ir["celltag"].str.contains("_T6_").sum())
    captures = sorted(set(ir["celltag"].str.extract(r"EASY_(T[0-9])_")[0]))
    add("S22", "1.7", "SAM 3D views at T6 were not run", "supported" if t6 == 0 else "not supported as written", f"{t6} of {len(ir)} item rows come from a T6 cell; the captures of the {ir['celltag'].nunique()} cell tags: {captures}")
    fam = sorted({a.split("|")[0] for a in ir["arm"].unique()})
    add("S23", "1.7", "No fit was scored: E0 and E0i enter only as starts of the oracle search and as the midterm placements of Table 1.4a", "supported" if not any(f in fam for f in ("E0", "E0i", "R1", "R2", "R3", "fit")) else "not supported as written",
        f"arm families in the item rows: {fam}; none is a fit (E0, E0i, R1, R2, R3)")
    # 18. "every row labelled oracle ... is an upper bound": a SAM mesh at its oracle placement against the true shape at its true pose
    cmp_rows, n_lower, n_all = [], 0, 0
    for ctxk in sorted(set(N.q.index.get_level_values("ctx"))):
        for comp in ("V_close", "V_tight", "V_mesh"):
            t = N.point(ctxk, f"TRUE|{comp}", "score")
            for fam in ("SAM", "SAMbest", "SAM8"):
                v = N.point(ctxk, f"{fam}|{comp}", "score")
                n_all += 1
                n_lower += int(v < t)
                if ctxk == GA and v < t:
                    cmp_rows.append(f"{fam}|{comp} {v:.2f} < TRUE|{comp} {t:.2f}")
    add("S19", "1.0 / 0.4", "Every row labelled oracle uses the truth and is an upper bound (TRUE x ORACLE = the ceiling of the composition)", "supported with qualification",
        f"in {GA}: " + ("; ".join(cmp_rows) if cmp_rows else "no SAM oracle row below the TRUE row") + f"; over all {n_all} (context, composition, family) cells the SAM oracle row has a lower score than the TRUE row in {n_lower}",
        "the differences are small against the intervals; section 1.7 itself says a different placement may give a smaller volume error: an oracle row is the best of one placement rule, not a bound on every placement")
    return out


# ----------------------------------------------------------------------------------------------- threshold sensitivities, best-view reading, the log against git
def threshold_checks(cells: dict, align: pd.DataFrame, cat_of: dict[str, str]) -> list[dict]:
    """Where the registered text leaves an inclusive-or-strict choice or a view-selection choice, the effect on the data."""
    c = cells[("gt", "B")]
    out = []
    t = c["true"]
    out.append(dict(id="W7", reading="population '20 mL and above': true volume >= 20 or > 20", result=f"{int((t >= SMALL_ML).sum())} items either way; the nearest true volumes to 20 mL are {np.sort(np.abs(t - SMALL_ML))[:2].round(3).tolist()} mL away"))
    cv = c["conv"]
    out.append(dict(id="W8", reading=f"convex: gt_convexity >= {CONVEX_MIN} or > {CONVEX_MIN}", result=f"{int((cv >= CONVEX_MIN).sum())} convex either way; the nearest convexity values are {np.sort(np.abs(cv - CONVEX_MIN))[:2].round(4).tolist()} away"))
    items = item_views_summary(align, "gt", cat_of)
    g = align[align["masks"] == "gt"]
    alt = g.groupby("scene")["chamfer_mm"].min()
    out.append(dict(id="W11", reading="'best view' Chamfer: the Chamfer of the highest-IoU view [committed] or the smallest Chamfer over the views",
                    result=f"median over items {float(np.median(items['item_best_view']['chamfer_mm'])):.4f} [committed 1.4177] against {float(np.median(alt)):.4f}"))
    return out


def log_vs_git(text: str, facts: dict) -> dict:
    """The commit times the stage-1a closing entry of COORDINATION.md states against git (commits found by their 8-hex-digit id)."""
    i = text.rfind("MAIN/s3dfit stage 1a - DONE")
    block = text[i:i + 6000] if i >= 0 else ""
    pairs = re.findall(r"\b([0-9a-f]{8}) (\d\d:\d\d:\d\d)\b", block)
    rows = []
    for h, hms in pairs:
        r = subprocess.run(["git", "log", "-1", "--format=%cI", h], cwd=ROOT, capture_output=True, text=True)
        git_t = r.stdout.strip()[11:19] if r.returncode == 0 and r.stdout.strip() else None
        rows.append(dict(commit=h, log_time=hms, git_time=git_t, equal=bool(git_t == hms)))
    return dict(entry_found=bool(block), n_commits=len(rows), n_equal=int(sum(r["equal"] for r in rows)), rows=rows)


# ----------------------------------------------------------------------------------------------- everything, written to results/s3dfit/indep_ceil/
INTERVAL_COLS = {"align_summary": ["median_lo", "median_hi"], "extent_summary": ["median_lo", "median_hi"], "extent_paired": ["median_diff_lo", "median_diff_hi"], "placement_summary": ["median_lo", "median_hi"]}
REQUIRED_GIT_CHECKS = ["rows_commit_message_counts_match_the_files", "times_strictly_increasing_chain", "ancestry_chain", "dated_addition_between_reading_and_rows", "rows_commit_has_all_row_files", "tables_commit_has_table_files", "amendment_commit_touches_only_the_doc",
                       "row_files_single_commit_rows", "row_files_equal_commit_blob", "worktree_clean_for_ceil", "tables_other_than_renamed_unchanged", "changed_tables_header_only_numbers_identical",
                       "section_0_unchanged_since_declaration_commit", "section_0_equals_planner_file_SECTION0", "A1_block_equals_planner_file_AMEND_A1",
                       "A1_commit_adds_only_the_planner_block", "reading_0.12_unchanged_since_reading_commit", "section_1_equals_section_1_commit", "doc_declaration_time_equals_commit_time"]


def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def now_cst() -> str:
    return subprocess.run(["date", "+%Y-%m-%d %H:%M:%S %Z"], capture_output=True, text=True).stdout.strip()


def _jsonable(o):
    if isinstance(o, dict):
        return {str(k): _jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_jsonable(v) for v in o]
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return None if np.isnan(o) else float(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, float) and math.isnan(o):
        return None
    return o


def jdump(obj, path: Path) -> None:
    Path(path).write_text(json.dumps(_jsonable(obj), indent=1, ensure_ascii=False) + "\n")


def compute_tables(rows, cat, cells, align, ext_raw, pl, B: int = B_REG, seed: int = SEED_REG) -> dict:
    """All of my tables at one seed (the registered one by default)."""
    fr = q_table_frames(cells, B, seed)
    d = extent_derived(ext_raw)
    bc, bv = category_tables(cells[("gt", "B")], align)
    picks = pd.read_csv(PATHS["picks_summary"], dtype={"scene": str})
    return dict(Q1=fr["Q1"], Q2=fr["Q2"], by_category=bc, by_convexity=bv, align_summary=align_summary_table(align, cat, B, seed), extent_derived=d, extent_summary=extent_summary_table(d, cat, B, seed),
                doc_extent=doc_extent_table(d), extent_paired=extent_paired_table(d, cat, B, seed), extent_corr=extent_corr_table(d), picks_gap=picks_gap_table(picks, set(cat)),
                placement_summary=placement_summary_table(pl, cat, B, seed), doc_placement=doc_placement_table(pl), doc_placement_category=doc_placement_category_table(pl))


def json_checks(led: Ledger, ide: pd.DataFrame, F: dict, gates: dict, ident_json: dict, rows_checks: dict) -> None:
    """The committed identities.json, rows_checks.json and gates_ceil.json against the aggregates of my own: identities.csv columns re-aggregated, counts from the rows, the O_ext relative difference."""
    rel = lambda v: 1e-9 * abs(float(v)) + 1e-300
    a = lambda c: ide[c].abs()
    mine = {"n_cells": len(ide), "max_abs_surv_diff": a("surv_diff").max(), "max_abs_v_carve_diff": a("v_carve_diff").max(), "max_abs_hidden_ml_diff": a("hidden_ml_diff").max(),
            "vtight_diff_rel_true_median_abs": a("vtight_diff_rel_true").median(), "vtight_diff_rel_true_p90_abs": np.percentile(a("vtight_diff_rel_true"), 90), "vtight_diff_rel_true_max_abs": a("vtight_diff_rel_true").max(),
            "x_minus_fp_unseen_median": ide["x_minus_fp_unseen"].median(), "x_minus_u_median": ide["x_minus_u"].median(), "fn_unseen_median": ide["fn_unseen"].median(), "fp_other_median": ide["fp_other"].median(),
            "v_close_minus_o_hid1_median": ide["v_close_minus_o_hid1"].median(), "vtight_diff_rel_true_median_abs_rung_B": a("vtight_diff_rel_true")[ide["rung"] == "B"].median(),
            "vtight_diff_rel_true_median_abs_rung_NP": a("vtight_diff_rel_true")[ide["rung"] == "NP"].median()}
    for k, v in mine.items():
        if k in ident_json:
            led.add(1, "identities_json", k, k, float(v), float(ident_json[k]), rel(ident_json[k]))
    led.add(1, "identities_json", "n_without_round1_row", "n_without_round1_row (structural: every cell has its round-1 row)", 0, int(ident_json.get("n_without_round1_row", 0)))
    led.add(1, "rows_checks_json", "n_cells", "n_cells", F["n_cells"], rows_checks["n_cells"])
    led.add(1, "rows_checks_json", "max_o_ext_rel_diff", "max_o_ext_rel_diff (s_ext^3 x V_true against O_ext, relative to O_ext)", F["o_ext_max_rel_diff"], rows_checks["max_o_ext_rel_diff"], 1e-6 * rows_checks["max_o_ext_rel_diff"])
    led.add(1, "rows_checks_json", "max_abs_v_carve_diff", "bounded by half a unit of the 10th digit of the largest v_carve", min(rows_checks["max_abs_v_carve_diff"], F["quantum_v_carve"]), rows_checks["max_abs_v_carve_diff"])
    led.add(1, "rows_checks_json", "max_abs_hidden_diff", "bounded by half a unit of the 10th digit of the largest hidden_ml", min(rows_checks["max_abs_hidden_diff"], F["quantum_hidden"]), rows_checks["max_abs_hidden_diff"])
    for k in ("no_reference_row", "cells_without_comps"):
        led.add(1, "rows_checks_json", k, k + " is empty", 0, len(rows_checks.get(k, [])))
    led.add(1, "gates_ceil_json", "expected_cells", "expected_cells", F["n_cells"], gates["expected_cells"])
    led.add(1, "gates_ceil_json", "expected_diag6", "expected_diag6", F["t6_cells"], gates["expected_diag6"])
    led.add(1, "gates_ceil_json", "groups", "number of (scene, mask source) groups", F["n_groups"], len(gates["aligned"]))
    led.add(1, "gates_ceil_json", "aligned", "meshes aligned (sum over groups)", F["n_meshes"], sum(v[0] for v in gates["aligned"].values()))
    led.add(1, "gates_ceil_json", "aligned_equals_attempted", "groups in which aligned = attempted", F["n_groups"], sum(v[0] == v[1] for v in gates["aligned"].values()))
    for k in ("missing_cells", "missing_groups", "dirty_receipts", "identity_violations", "cells_without_comps", "errors", "few_meshes", "missing_diag6"):
        led.add(1, "gates_ceil_json", k, k + " is empty", 0, len(gates.get(k, [])))
    led.add(1, "gates_ceil_json", "ok", "ok", True, bool(gates.get("ok")))


def compare_all(led: Ledger, T: dict, rows, cells, align, ext_raw, committed: dict) -> dict:
    """Parts 1 to 5 (and the interval ends of part 2): every number of my tables against the committed ones, and the checks of the rows themselves."""
    info = {}
    ends = [c for pair in END_COLUMNS.values() for c in pair]
    for q, key in (("Q1", "q1"), ("Q2", "q2")):
        compare_frame(led, 1, key, T[q], committed[key], Q_KEYS, POINT_COLUMNS + ["kind"])
        compare_frame(led, 2, key, T[q], committed[key], Q_KEYS, ends)
    for (m, r), c in cells.items():
        for i, sc in enumerate(c["scenes"]):
            led.add(1, "rows_category_and_flag_columns", f"{m}/{r}/{sc}", "category (row column / the scene's category in easy_split_v2.tsv)", str(c["row_cat"][i]), str(c["cat"][i]))
            led.add(1, "rows_category_and_flag_columns", f"{m}/{r}/{sc}", "flagged (row column / the six scenes of S3D_EASY 0.9.1)", bool(c["row_flag"][i]), bool(c["flagged"][i]))
    info["rebuild"] = rebuild_check(led, rows, align)
    earlier = pd.read_csv(PATHS["earlier_rows"], dtype={"scene": str})
    info["references"] = reference_checks(led, rows, earlier, ext_raw, committed["identities_csv"])
    F0 = doc_facts(rows, align, ext_raw, committed["identities_csv"], json.loads(PATHS["gates"].read_text()), {sc: ct for c in cells.values() for sc, ct in zip(c["scenes"], c["cat"])})
    json_checks(led, committed["identities_csv"], F0, json.loads(PATHS["gates"].read_text()), json.loads(PATHS["identities_json"].read_text()), json.loads(PATHS["rows_checks"].read_text()))
    cat_cols = [c for c in committed["by_category"].columns if c not in ("category", "masks", "rung")]
    compare_frame(led, 3, "by_category", T["by_category"], committed["by_category"], ["category"], cat_cols)
    compare_frame(led, 3, "by_convexity", T["by_convexity"], committed["by_convexity"], ["convex"], [c for c in committed["by_convexity"].columns if c not in ("convex", "masks", "rung")])
    compare_frame(led, 3, "align_summary", T["align_summary"], committed["align_summary"], ["level", "masks", "quantity"], ["n", "median", "p10", "p90"])
    compare_frame(led, 2, "align_summary", T["align_summary"], committed["align_summary"], ["level", "masks", "quantity"], INTERVAL_COLS["align_summary"])
    extent_identity_check(led, ext_raw, T["extent_derived"])
    compare_frame(led, 4, "extent_summary", T["extent_summary"], committed["extent_summary"], ["capture", "masks", "rung", "sensor", "quantity"], ["n", "median", "p10", "p90"])
    compare_frame(led, 2, "extent_summary", T["extent_summary"], committed["extent_summary"], ["capture", "masks", "rung", "sensor", "quantity"], INTERVAL_COLS["extent_summary"])
    compare_frame(led, 4, "doc_extent", T["doc_extent"], committed["doc_extent"], EXTENT_GROUP, DOC_EXTENT_COLUMNS + ["n_items"])
    compare_frame(led, 4, "extent_paired", T["extent_paired"], committed["extent_paired"], ["rung", "sensor", "quantity"], ["n", "median_T0", "median_T6", "median_diff"])
    compare_frame(led, 2, "extent_paired", T["extent_paired"], committed["extent_paired"], ["rung", "sensor", "quantity"], INTERVAL_COLS["extent_paired"])
    compare_frame(led, 4, "extent_corr", T["extent_corr"], committed["extent_corr"], EXTENT_GROUP + ["x", "y"], ["n", "spearman", "p"])
    compare_frame(led, 4, "picks_gap", T["picks_gap"], committed["picks_gap"], ["prefix"], ["n", "median_max_az_gap_deg", "median_pool_max_az_gap_deg"])
    ps, cps = T["placement_summary"].copy(), committed["placement_summary"].copy()
    ps["category"], cps["category"] = ps["category"].fillna(""), cps["category"].fillna("")
    keys = ["level", "placement", "masks", "sensor", "category", "quantity"]
    compare_frame(led, 5, "placement_summary", ps, cps, keys, ["n", "median", "p90"])
    compare_frame(led, 2, "placement_summary", ps, cps, keys, INTERVAL_COLS["placement_summary"])
    compare_frame(led, 5, "doc_placement", T["doc_placement"], committed["doc_placement"], ["placement", "masks", "sensor"], [c for c in committed["doc_placement"].columns if c not in ("placement", "masks", "sensor")])
    compare_frame(led, 5, "doc_placement_category", T["doc_placement_category"], committed["doc_placement_category"], ["category"], [c for c in committed["doc_placement_category"].columns if c != "category"])
    return info


def mc_keep(committed: dict) -> set:
    """The readings whose replicates are kept (pooled) for the primary context: both differences of every configuration of the two Q tables."""
    com = {"Q1": committed["q1"], "Q2": committed["q2"]}
    return {("gt/B/all46/all", r["config"], st) for tab in com.values() for r in tab[(tab["masks"] == "gt") & (tab["rung"] == "B") & (tab["set"] == "all46") & (tab["pop"] == "all")].to_dict("records") for st in ("d_plane", "d_bl75")}


CACHE_CHECK_SEEDS = (1, 2, 3, 100, 200)


def validate_mc_cache(mc: dict, ctxs: list[dict], keep: set, seeds=CACHE_CHECK_SEEDS, B: int = B_REG) -> dict:
    """A cached Monte Carlo of the Q tables is used only if the committed functions reproduce it: the listed seeds are recomputed and compared bit for bit (ends, sign counts and the pooled
    replicates of the kept readings)."""
    _MC.update(ctxs=ctxs, B=B, keep=keep)
    all_seeds = list(mc["seeds"])
    ok_ends = ok_signs = ok_pool = True
    n = 0
    done = []
    for sd in seeds:
        if sd not in all_seeds:
            continue
        i = all_seeds.index(sd)
        _, out, reps = mc_one_seed(sd)
        done.append(sd)
        for k, rec in out.items():
            n += 1
            e = mc["ends"][k][i]
            ok_ends &= bool(e[0] == rec[0] and e[1] == rec[1])
            if k in mc["signs"]:
                ok_signs &= bool(list(mc["signs"][k][i]) == list(rec[2:5]))
        for k, x in reps.items():
            ok_pool &= bool(np.array_equal(mc["pooled"][k][i * B:(i + 1) * B], x))
    return dict(seeds_recomputed=done, n_ends_compared=n, ends_identical=bool(ok_ends), sign_counts_identical=bool(ok_signs), pooled_replicates_identical=bool(ok_pool), same_set_of_ends=bool(set(mc["ends"]) == {(ctx_key(c), a, st) for c in ctxs for a in c["arms"] for st in STATS}))


def validate_vmc_cache(v: dict, specs: dict, seeds=CACHE_CHECK_SEEDS[:3], B: int = B_REG) -> dict:
    """The same for the single-median intervals: the cached specs must be the current ones and the listed seeds must be reproduced bit for bit."""
    _VMC.update(specs=specs, B=B)
    all_seeds = list(v["seeds"])
    ok = True
    done = []
    for sd in seeds:
        if sd not in all_seeds:
            continue
        i = all_seeds.index(sd)
        _, out = vmc_one_seed(sd)
        done.append(sd)
        for n, rec in out.items():
            ok &= bool(n in v["ends"] and v["ends"][n][i][0] == rec[0] and v["ends"][n][i][1] == rec[1] and list(v["signs"][n][i]) == list(rec[2:5]))
    return dict(seeds_recomputed=done, n_specs=len(specs), ends_and_signs_identical=bool(ok), same_set_of_specs=bool(set(v["ends"]) == set(specs)))


def validate_draw_cache(draw_scan: list[dict], cells: dict, com: dict) -> dict:
    """The cached scan of the open readings of the draws: the reading used and the reversed numbering are recomputed and must give the cached counts."""
    cached = {x["reading"]: x["ends_reproduced"] for x in draw_scan}
    first = next(k for k in cached if k.startswith("one call"))
    rev = next(k for k in cached if k.startswith("categories in reverse"))
    ok1, _ = count_agreeing_ends(q_table_frames(cells), com)
    ok2, _ = count_agreeing_ends(q_table_frames(cells, code_fn=lambda ctx, uniq, code: len(uniq) - 1 - code), com)
    return dict(recomputed={"reading used": ok1, "reverse numbering": ok2}, identical=bool(ok1 == cached[first] and ok2 == cached[rev]))


def mc_phase(cells: dict, committed: dict, n_seeds: int, procs: int, cache: Path | None, log=print) -> dict:
    """Part 2: 200 other seeds for every interval end of the Q tables, and for every single-median interval of the extent, alignment and placement tables."""
    import pickle
    if cache is not None and Path(cache).exists():
        log(f"  using the cached Monte Carlo {cache}")
        return pickle.load(open(cache, "rb"))
    ctxs = q_contexts(cells)
    assert all(c["n_dropped"] == 0 for c in ctxs)
    keep = mc_keep(committed)
    seeds = tuple(range(1, n_seeds + 1))
    log(f"  Q tables: {len(seeds)} seeds x {len(ctxs)} contexts")
    mc = mc_run(ctxs, keep, seeds=seeds, B=B_REG, procs=procs, log=log)
    return mc


def vmc_phase(cat, ext_raw, align, pl, n_seeds: int, procs: int, log=print) -> tuple:
    d = extent_derived(ext_raw)
    specs, committed, point = vector_specs(d, align, pl, cat)
    log(f"  single-median intervals: {len(specs)} specs x {n_seeds} seeds")
    v = vmc_run(specs, seeds=tuple(range(1, n_seeds + 1)), B=B_REG, procs=procs)
    return v, committed, point


# ----------------------------------------------------------------------------------------------- verdict.json and the report
def md_table(headers: list[str], rows: list[list]) -> str:
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def f_(x, d: int = 2) -> str:
    return "n/a" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.{d}f}"


def robustness_summary(rb: pd.DataFrame) -> dict:
    """The readings that exclude 0 at the registered seed: how many hold at which share of the seeds, by label, in the primary context and overall."""
    ex = rb[rb["committed_reading"] != "includes 0"]
    prim = ex[ex["context"] == GA].drop_duplicates(["config", "stat", "committed_lo", "committed_hi"])
    return dict(n_readings_all_contexts=int(len(ex)), by_label_all_contexts=ex["robustness"].value_counts().to_dict(), n_readings_primary_context=int(len(prim)), by_label_primary_context=prim["robustness"].value_counts().to_dict(),
                min_share_of_seeds_all_contexts=float(ex["share_seeds_committed_side"].min()), max_pooled_other_side_all_contexts=float(ex["pooled_other_side_ge0"].max()))


def category_jackknife(cell: dict, arm: str, ref: str, set_name: str = "all46", pop: str = "all") -> dict:
    """Leave one category out: the paired difference score(arm) - score(ref) of the context without each category in turn (an influence view next to the bootstrap, which resamples the categories)."""
    ctx = select_items(cell, set_name, pop, [arm, ref])
    full = max(arm_stats(ctx, arm)[s_]["median"] for s_ in SENSORS) - max(arm_stats(ctx, ref)[s_]["median"] for s_ in SENSORS)
    vals = {}
    for c in sorted(set(ctx["cat"])):
        keep = ctx["cat"] != c
        sub = dict(ctx, vol={a: {s_: ctx["vol"][a][s_][keep] for s_ in SENSORS} for a in (arm, ref)}, true=ctx["true"][keep], cat=ctx["cat"][keep], scenes=ctx["scenes"][keep], arms=[arm, ref])
        vals[c] = max(arm_stats(sub, arm)[s_]["median"] for s_ in SENSORS) - max(arm_stats(sub, ref)[s_]["median"] for s_ in SENSORS)
    lo_c, hi_c = min(vals, key=vals.get), max(vals, key=vals.get)
    return dict(full=full, min=vals[lo_c], min_without=str(lo_c), max=vals[hi_c], max_without=str(hi_c), sign_kept_in=int(sum(np.sign(v) == np.sign(full) for v in vals.values())), n_categories=len(vals))


def reading_name(r: dict) -> str:
    return f"{r['config']} minus {'plane closing' if r['stat'] == 'd_plane' else 'the blend'}"


def reading_record(r: dict, jk: dict | None = None) -> dict:
    return dict(reading=f"{r['table']} {r['context']} {r['config']} {r['stat']}", committed=[r["committed_lo"], r["committed_hi"]], point=r["point"], side=r["committed_reading"], registered_seed_ends=[r["registered_lo"], r["registered_hi"]],
                mc_mean_ends=[r["mc_mean_lo"], r["mc_mean_hi"]], mc_standard_error_of_ends=[r["mc_sd_lo"], r["mc_sd_hi"]], share_of_seeds_excluding_0_on_committed_side=r["share_seeds_committed_side"],
                pooled_probability_other_side_of_0=r["pooled_other_side_ge0"], pooled_probability_strictly_other_side=r["pooled_other_side_gt0"], label=r["robustness"], n_seeds=r["n_seeds"],
                leave_one_category_out=jk)


def build_verdict(R: dict, out: Path, mutation: dict | None, tests: dict | None) -> dict:
    led = R["ledger_summary"]
    parts = {}
    names = {1: "Q1 / Q2 point statistics, the item values rebuilt from align_rows.csv, the references", 2: "interval ends at the registered seed, Monte-Carlo error, robustness", 3: "category and convexity tables, IoU / Chamfer / starts summaries",
             4: "extent tables (Q5), correlations, picks gap", 5: "placement tables", 6: "the doc (section 1)", 7: "order of events (git)"}
    for k in range(1, 8):
        v = led.get(k, dict(n_compared=0, n_disagreements=0, largest_absdiff=0.0))
        parts[str(k)] = dict(what=names[k], **v)
    lf = R["ledger_frame"]
    parts["1"]["largest_absdiff_q1_q2_tables"] = float(lf[lf["table"].isin(["q1", "q2"]) & lf["part"].isin([1]) & np.isfinite(lf["absdiff"])]["absdiff"].max())
    ident_tables = ["refs_blend_formula", "true_arms_vs_identities", "o_ext_from_extent_rows", "refs_vs_earlier_track", "refs_own_columns"]
    parts["1"]["largest_absdiff_identities_among_10_digit_columns"] = float(lf[lf["table"].isin(ident_tables) & np.isfinite(lf["absdiff"]) & lf["ok"]]["absdiff"].max())
    parts["1"]["largest_absdiff_rebuilt_aligned_volumes_mL"] = float(lf[lf["table"].isin(["rebuild_from_align_rows", "aligned_volume_is_vol_ratio_x_one_solid_volume_per_scene"]) & np.isfinite(lf["absdiff"]) & lf["ok"]]["absdiff"].max())
    rb = R["robustness"]
    ex = rb[rb["committed_reading"] != "includes 0"]
    prim = ex[ex["context"] == GA].sort_values(["table", "config", "stat"]).drop_duplicates(["config", "stat", "committed_lo", "committed_hi"])
    vt = R["vector_robustness"]
    vex = vt[vt["committed_reading"] != "includes 0"]
    doc = R["doc_records"]
    sent = R["sentences"]
    g = R["git"]
    req = {k: g["checks"][k] for k in REQUIRED_GIT_CHECKS}
    log_ok = R["log_vs_git"]["n_equal"] == R["log_vs_git"]["n_commits"]
    unsupported = [dict(id=x["id"], where=x["where"], sentence=x["sentence"], verdict=x["verdict"], evidence=x["evidence"], note=x["note"]) for x in sent if x["verdict"] in ("not supported as written", "supported with qualification", "not checkable from the rows")]
    V = dict(written=now_cst(), tool="pipeline/tools/s3dfit_ceil_indep.py",
             n_compared=sum(p["n_compared"] for p in parts.values()), n_disagreements=sum(p["n_disagreements"] for p in parts.values()), parts=parts,
             criterion=dict(full_precision_files=f"absolute difference <= {TOL_ABS:g}", baseline_volumes_of_item_rows="10 significant digits: identities of the rows compared to 2e-7 mL; the tables made from the rows agree to the full precision"),
             interval_robustness=dict(design=dict(own_seeds=len(R["mc"]["seeds"]), B=B_REG, registered_seed=SEED_REG, note="share of seeds = share of my seeds at which the interval excludes 0 on the committed side; pooled probability = share of all pooled replicates (seeds x B) at or beyond 0 on the other side"),
                                      summary=robustness_summary(rb), primary_context_gt_B_all46_all=[reading_record(r, R["jackknife"].get((r["config"], r["stat"]))) for r in prim.to_dict("records")],
                                      planner_examples={k: reading_record(prim[(prim["config"] == c) & (prim["stat"] == st)].iloc[0], R["jackknife"].get((c, st))) for k, (c, st) in {
                                          "SAMbest|aligned minus plane closing": ("SAMbest|aligned", "d_plane"), "SAM8|aligned minus plane closing": ("SAM8|aligned", "d_plane"), "SAM8|aligned minus the blend": ("SAM8|aligned", "d_bl75"),
                                          "TRUE|V_tight minus plane closing": ("TRUE|V_tight", "d_plane")}.items()},
                                      least_robust_all_contexts=[reading_record(r) for r in ex.sort_values(["share_seeds_committed_side", "pooled_other_side_ge0"], ascending=[True, False]).head(15).to_dict("records")],
                                      extent_alignment_placement_readings=dict(n_excluding_0=int(len(vex)), by_label=vex["robustness"].value_counts().to_dict(),
                                                                                   least_robust=vex.sort_values(["share_seeds_committed_side", "pooled_other_side_ge0"], ascending=[True, False]).head(8)[["name", "committed_lo", "committed_hi", "share_seeds_committed_side", "pooled_other_side_ge0", "robustness"]].to_dict("records"))),
             doc_quoted_interval_ends=dict(n=int(len(R["print_stability"])), print_the_same_at_every_seed=int((R["print_stability"]["share_seeds_same_print"] == 1).sum()), print_the_same_at_90_percent_of_seeds=int((R["print_stability"]["share_seeds_same_print"] >= 0.9).sum()),
                                           print_the_same_at_less_than_half_of_seeds=int((R["print_stability"]["share_seeds_same_print"] < 0.5).sum()), mc_standard_error_median=float(R["print_stability"]["mc_sd"].median()), mc_standard_error_max=float(R["print_stability"]["mc_sd"].max())),
             monte_carlo_provenance=R["provenance"],
             a2_item_4_pruning_robustness=R["a2_pruning"],
             doc_numbers_checked=dict(total=int(len(doc)), recomputed_numbers_and_table_cells=int(doc["kind"].isin(["number", "table cell", "table label", "bound"]).sum()), structural_or_narrative=int((doc["kind"] == "structural").sum()),
                                      disagreements=int((~doc["ok"]).sum()), printed_exactly=int(doc["strict"].sum()), sentences_checked=len(sent), a2_items_1_and_4_numbers=int(len(R["a2_records"])), a2_disagreements=int((~R["a2_records"]["ok"]).sum())),
             unsupported_sentences=unsupported, ambiguities=R["ambiguities"],
             order_of_events_clean=bool(all(req.values()) and log_ok), order_of_events=dict(required_checks=req, log_times_equal_git=f"{R['log_vs_git']['n_equal']} of {R['log_vs_git']['n_commits']}",
                                                                                            tables_byte_identical_since_tables_commit=bool(not g["tables_changed_since_tables_commit"]), deviations=R["git_deviations"]),
             tests=tests, mutants=None if mutation is None else {k: mutation[k] for k in ("mutants", "caught", "code_mutants", "code_caught", "data_mutants", "data_caught", "survived")})
    jdump(V, out / "verdict.json")
    return V


def ambiguity_list(R: dict) -> list[dict]:
    """The places where the registered text leaves a definition open, with the readings computed and the one that reproduces the committed numbers."""
    ds = {x["reading"]: x for x in R["draw_scan"]}
    lab = lambda key: next(v for k, v in ds.items() if k.startswith(key))
    led = R["ledger_frame"]
    md = lambda table: float(led[(led["table"] == table) & np.isfinite(led["absdiff"])]["absdiff"].max())
    sr = {x["reading"]: x for x in R["score_readings"]}
    pr = R["pooling_readings"]
    er = R["extent_readings"]
    th = {x["id"]: x for x in R["thresholds"]}
    nends = lab("one call")["ends_compared"]
    rows = [
        dict(id="W1", where="docs/VOL_DIAL.md 0.4: numpy default_rng(20261206), categories resampled with replacement, 'the draws are generated once per set of categories'",
             open="the call that makes the draws, the numbering of the categories, whether a subset context (without the six flagged scenes, 20 mL and above) draws over the categories present or over all 21",
             readings=f"one call integers(0, K, (B, K)): {lab('one call')['ends_reproduced']} of {nends} ends; B calls of integers(0, K, K): {lab('B calls')['ends_reproduced']}; choice(K, (B, K)): {lab('choice')['ends_reproduced']}; categories alphabetical = in order of first appearance by scene id: {lab('categories in order')['ends_reproduced']}; reverse alphabetical: {lab('categories in reverse')['ends_reproduced']}; K fixed at 21 also in the subsets: {lab('K fixed')['ends_reproduced']}",
             reproduces="one call (the three call forms give one stream), categories alphabetical (= first appearance, the scenes are numbered in alphabetical category order), K = the categories present in the context",
             effect=f"none for the committed numbers; a reversed numbering would change {nends - lab('categories in reverse')['ends_reproduced']} ends, a fixed K of 21 would change {nends - lab('K fixed')['ends_reproduced']}"),
        dict(id="W2", where="docs/VOL_DIAL.md 0.4: '95 % percentile bootstrap'", open="the interpolation of the percentile",
             readings="; ".join(f"{k.replace('percentile method ', '')}: {v['ends_reproduced']}" for k, v in ds.items() if k.startswith("percentile method")) + f"; linear: {lab('one call')['ends_reproduced']} of {nends}",
             reproduces="numpy's default (linear): all ends; every other method reproduces the ends that sit on a single data value only", effect="none for the committed numbers"),
        dict(id="W3", where="docs/S3D_EASY.md 0.5 (the score = the worse sensor's median) and its second-event passage (interval from the maximum of the two sensors' replicate medians)", open="how the interval of the score is formed",
             readings="; ".join(f"{k}: {v['rows_reproduced']} of {v['rows_compared']} rows" for k, v in sr.items()) + f"; maximum of the two sensors' replicate medians: all {nends // 10} rows",
             reproduces="the maximum of the two sensors' replicate medians, replicate by replicate", effect="the other two readings would change about half of the score intervals"),
        dict(id="W4", where="docs/S3D_FIT.md 1.3c: 'both sensors pooled; median absolute percentage error of the item'", open="how two sensors are pooled into one number per category",
             readings="; ".join(f"{x['reading'].replace('by_category APE of a category = ', '')}: {x['cells_reproduced']} of {x['cells_compared']} cells (largest difference {x['largest_difference']:.2g})" for x in pr),
             reproduces="the median over the pooled (item, sensor) values", effect="the mean or the larger of the two sensors' medians would change most cells (up to 6.6 and 31.6 points)"),
        dict(id="W5", where="docs/S3D_FIT.md 1.5: 'the ratio to the power 3/2 minus one, in per cent' (height, long, short shares of the volume factor)", open="median of the per-item shares, or the share of the median ratio",
             readings=f"largest difference to the committed doc_extent columns: median of per-item values {er[0]['largest_difference_to_committed'].split(' / ')[0]}; transform of the median ratio {er[0]['largest_difference_to_committed'].split(' / ')[1]}",
             reproduces="the median over items of 100 (ratio^1.5 - 1)", effect="no printed number changes (the transformed median differs by at most 4e-4 per cent points)"),
        dict(id="W6", where="docs/S3D_FIT.md 1.5 item 2: 'T6 minus T0 of the median of s_ext^3' (extent_paired.csv)", open="difference of the two medians, or median of the per-scene differences",
             readings=f"{er[1]['rows_where_the_two_differ']} rows differ between the readings (largest difference {er[1]['largest_difference']:.3f}); ip rung B s_ext^3: {R['paired_example'][0]:.4f} (median of differences) against {R['paired_example'][1]:.4f} (difference of medians)",
             reproduces="the median over scenes of (T6 - T0), with its own category-clustered interval", effect="the printed -0.051 [-0.071, -0.040] is the first reading; the doc's words read as the second (-0.062): a wording problem, the number is consistent with the committed file"),
        dict(id="W7", where="docs/S3D_EASY.md 0.5: 'the population of 20 mL and above'", open="inclusive or strict", readings=th["W7"]["result"], reproduces="either", effect="none"),
        dict(id="W8", where="docs/S3D_EASY.md 3.4: convex = gt_convexity >= 0.8411 (the earlier track's split)", open="inclusive or strict, and the threshold itself", readings=th["W8"]["result"], reproduces="either", effect="none for 0.8411; a threshold within 0.011 would move one item"),
        dict(id="W9", where="the committed files' print precision", open="how close 'agree' has to be",
             readings=f"q1 / q2 tables, by_category, extents, placements print full double precision: my numbers agree to {R['max_absdiff_full_precision']:.1e}; item_rows.csv prints the baseline volumes with 10 significant digits and the true volumes with 6 decimals (the blend formula applied to the rows' own columns differs from the stored blend by up to {md('refs_blend_formula'):.1e} mL, V_close = v_carve + hidden - X by up to {md('true_arms_vs_identities'):.1e} mL)",
             reproduces="absolute difference of at most 1e-9 for the full-precision files; 2e-7 mL for identities among 10-digit columns", effect="none: the tables were made from the committed rows, and my numbers from the same rows agree to the last printed digits"),
        dict(id="W10", where="docs/S3D_FIT.md 1.3: 'the polished E0 start alone misses the winning IoU by more than 0.02 in 18.7 % of the meshes'", open="what iou_e0 of align_rows.csv is (0.12 (d) records 'the IoU of every start', not whether it is polished)",
             readings=f"share of meshes with iou - iou_e0 > 0.02: {100 * R['share_e0']:.2f} %; p10 of iou - iou_e0 {R['p10_e0']:.4f} (negative)", reproduces="mean((iou - iou_e0) > 0.02) = the committed share", effect="the number is reproduced; that it describes the polished E0 start is the doc's reading of a column that the registered text does not define"),
        dict(id="W11", where="docs/S3D_FIT.md 0.12 (d): 'the best view by IoU'", open="Chamfer and volume ratio of the best view: at the highest-IoU view, or the best of each", readings=th["W11"]["result"], reproduces="the values at the highest-IoU view", effect="the other reading changes the item-level best-view Chamfer median"),
        dict(id="W13", where="docs/S3D_FIT.md 0.12 (d): 'V_aligned / V_true' (vol_ratio of align_rows.csv)", open="what V_true is: the gt.json volume, or the volume of the true solid built from the samples",
             readings=f"volume_ml / vol_ratio of the item rows is ONE number per scene (all three arms, both mask sources, every cell: relative spread at most 1e-9) and differs from the gt.json volume by up to {R['info']['rebuild']['max_rel_solid_vs_true']:.1e}; rebuilt as vol_ratio x gt.json volume the aligned volumes differ from the item rows by up to {R['max_rebuild_volume_absdiff']:.1e} mL",
             reproduces="vol_ratio is relative to the volume of the true solid, not to the gt.json volume", effect="none on any printed number (relative 3e-5 at most); the tables are made from the volumes of the rows and agree to the last digit"),
        dict(id="W14", where="docs/S3D_FIT.md 0.12.1: 'category-clustered intervals of the medians' of the placement statistics", open="for which rows of placement_summary.csv an interval is made (mesh, item, category level)",
             readings=f"{int(R['ledger_frame'][(R['ledger_frame']['table'] == 'placement_summary') & (R['ledger_frame']['column'] == 'median_lo')].shape[0])} of {len(R['T']['placement_summary'])} rows carry an interval (the item-level rows); the mesh-level rows (meshes are not independent: 12 per item) and the category-level rows (1 to 3 items) have none",
             reproduces="item level only, as committed", effect="none on any committed number; the mesh-level medians of Table 1.4 are not quoted in the doc"),
        dict(id="W12", where="docs/S3D_EASY.md 0.10.4 (c): 'includes 0 = lower end <= 0 <= upper end'", open="whether an end exactly at 0 excludes", readings=f"the committed interval ends of the paired differences of the Q tables (self-differences left out) closest to 0 are {R['closest_end_to_zero']:.4f} away", reproduces="either", effect="none"),
    ]
    return rows


def doc_print_stability(mc: dict, used: set, T: dict) -> pd.DataFrame:
    """For every interval end of the Q tables that the doc quotes (Tables 1.2a, 1.3a and the prose): the share of my seeds at which the end prints to the same first decimal as in the doc, and its Monte-Carlo sd."""
    reg = {}
    for q in ("Q1", "Q2"):
        for r in T[q].to_dict("records"):
            key = f"{r['masks']}/{r['rung']}/{r['set']}/{r['pop']}"
            for st, (a, b) in END_COLUMNS.items():
                reg[(key, r["config"], st)] = (r[a], r[b])
    recs = []
    for k in sorted(used):
        e = mc["ends"].get(k)
        if e is None or k not in reg:
            continue
        for j, name in enumerate(("lo", "hi")):
            printed = f"{reg[k][j]:.1f}"
            recs.append(dict(context=k[0], config=k[1], stat=k[2], end=name, printed=printed, mc_sd=float(e[:, j].std(ddof=1)), share_seeds_same_print=float(np.mean([f"{x:.1f}" == printed for x in e[:, j]]))))
    return pd.DataFrame(recs)


def table_counts(led: pd.DataFrame) -> pd.DataFrame:
    g = led.groupby(["part", "table"])
    return g.agg(n_compared=("ok", "size"), n_disagreements=("ok", lambda x: int((~x).sum())), largest_absdiff=("absdiff", lambda x: float(x[np.isfinite(x)].max()) if np.isfinite(x).any() else 0.0)).reset_index()


def git_deviation_notes(g: dict) -> list[str]:
    ev = g["events"]
    notes = []
    changed = g["tables_changed_since_tables_commit"]
    if changed:
        notes.append(f"{ev['summary_tables_renamed']['short']} ({ev['summary_tables_renamed']['commit_time'][11:19]} CST), after amendment A1 ({ev['amendment_A1']['commit_time'][11:19]}) and {int(ev['section_1']['epoch'] - ev['summary_tables_renamed']['epoch'])} s before section 1 "
                     f"({ev['section_1']['commit_time'][11:19]}), changed {', '.join(changed)} (the header only: the interval columns renamed, one changed line each, every number identical) and committed {', '.join(LATE_FILES)} for the first time; neither was in the tables commit {ev['tables']['short']}")
    mt = None
    if PATHS["planner_a1"].exists():
        from datetime import datetime
        mt = datetime.fromtimestamp(PATHS["planner_a1"].stat().st_mtime).strftime("%H:%M:%S")
    notes.append(f"amendment A1 states that it was written before any fit and before the planner had read any ceiling number; git cannot show that: it was committed {ev['amendment_A1']['commit_time'][11:19]}, after the rows ({ev['rows']['commit_time'][11:19]}) and the tables "
                 f"({ev['tables']['commit_time'][11:19]})" + (f"; the planner's file AMEND_A1.md was last modified at {mt} (a last-edit time, after the tables commit)" if mt else ""))
    notes.append(f"the stage-1a closing entry of COORDINATION.md lists the commits it names with the git times, but not {ev['dated_addition_0.12.1']['short']} (0.12.1, {ev['dated_addition_0.12.1']['commit_time'][11:19]}) and not {ev['summary_tables_renamed']['short']}")
    return notes


def run_all(out: Path = OUT_DIR, n_seeds: int = 200, procs: int = 6, cache_dir: Path | None = None, log=print) -> dict:
    """Every part, written to `out`; returns the bundle that the report is made from."""
    import pickle
    t0 = time.time()
    out.mkdir(parents=True, exist_ok=True)
    rows, cat = load_item_rows(), load_categories()
    cells, align, ext_raw, pl = all_cells(rows, cat), load_align(), load_extent(), load_placement()
    committed = {k: pd.read_csv(PATHS[k]) for k in ("q1", "q2", "by_category", "by_convexity", "align_summary", "extent_summary", "extent_paired", "extent_corr", "placement_summary", "picks_gap", "doc_extent", "doc_placement",
                                                       "doc_placement_category", "identities_csv")}
    gates = json.loads(PATHS["gates"].read_text())
    log("parts 1 to 5: my tables against the committed ones")
    T = compute_tables(rows, cat, cells, align, ext_raw, pl)
    led = Ledger()
    info = compare_all(led, T, rows, cells, align, ext_raw, committed)
    T["Q1"].to_csv(out / "q1_mine.csv", index=False)
    T["Q2"].to_csv(out / "q2_mine.csv", index=False)
    log("part 6: the doc")
    N = Numbers(T)
    F = doc_facts(rows, align, ext_raw, committed["identities_csv"], gates, cat)
    doc_res = doc_check(N, F, PATHS["doc"].read_text())
    drec = pd.DataFrame(doc_res["records"])
    sentences = sentence_checks(N, cells, ext_raw, gates, F, None, align)
    n6 = drec[drec["kind"].isin(["number", "table cell", "table label", "bound", "structural", "count"])]
    for r in n6.to_dict("records"):
        led.rows.append(dict(part=6, table="doc_section_1", key=r["paragraph"], column=f"token {r['index']} ({r['kind']})", mine=r["expected"], committed=r["token"], absdiff=0.0 if r["ok"] else float("inf"), ok=bool(r["ok"]), note=r["note"]))
    a2 = a2_check(N, PATHS["doc"].read_text())
    a2_df = pd.DataFrame(a2)
    for r in a2:
        led.rows.append(dict(part=6, table="doc_A2_items_1_and_4", key=r["paragraph"], column=f"token {r['index']} ({r['kind']})", mine=r["expected"], committed=r["token"], absdiff=0.0 if r["ok"] else float("inf"), ok=bool(r["ok"]), note=r["note"]))
    log("part 7: git")
    g = git_facts()
    txt = Path("/home/nate/Thesis/COORDINATION.md").read_text() if Path("/home/nate/Thesis/COORDINATION.md").exists() else ""
    lg = log_vs_git(txt, g)
    for k in REQUIRED_GIT_CHECKS:
        led.rows.append(dict(part=7, table="git", key=k, column="check", mine=bool(g["checks"][k]), committed=True, absdiff=0.0 if g["checks"][k] else float("inf"), ok=bool(g["checks"][k]), note=""))
    for r in lg["rows"]:
        led.rows.append(dict(part=7, table="git_vs_log", key=r["commit"], column="commit time", mine=r["git_time"], committed=r["log_time"], absdiff=0.0 if r["equal"] else float("inf"), ok=bool(r["equal"]), note=""))
    led_frame = led.frame()
    # part 2: Monte Carlo
    log("part 2: Monte Carlo over other seeds")
    cache = None if cache_dir is None else Path(cache_dir) / "mc.pkl"
    cache_loaded = cache is not None and cache.exists()
    mc = mc_phase(cells, committed, n_seeds, procs, cache, log)
    prov: dict = {}
    stamp = lambda f: time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(Path(f).stat().st_mtime))
    if cache_loaded:
        ctxs_ = q_contexts(cells)
        prov["q_tables_monte_carlo"] = dict(source="cache written earlier by the same functions", file_written=stamp(cache), n_seeds=len(mc["seeds"]), validation=validate_mc_cache(mc, ctxs_, mc_keep(committed)))
    else:
        prov["q_tables_monte_carlo"] = dict(source="computed in this run", n_seeds=len(mc["seeds"]))
    if cache is not None and not cache.exists():
        cache.parent.mkdir(parents=True, exist_ok=True)
        pickle.dump(mc, open(cache, "wb"))
    com = {"Q1": committed["q1"], "Q2": committed["q2"]}
    reg = {}
    for q in ("Q1", "Q2"):
        for r in T[q].to_dict("records"):
            key = f"{r['masks']}/{r['rung']}/{r['set']}/{r['pop']}"
            for st, (a, b) in END_COLUMNS.items():
                reg[(key, r["config"], st)] = (r[a], r[b])
    rb = robustness_table(mc, com, reg)
    ms = mc_end_summary(mc, com)
    pk = rb[(rb["context"] == GA) & (rb["committed_reading"] != "includes 0")][["config", "stat"]].drop_duplicates()
    jackknife = {(r.config, r.stat): category_jackknife(cells[("gt", "B")], r.config, PLANE if r.stat == "d_plane" else BLEND) for r in pk.itertuples()}
    vcache = None if cache_dir is None else Path(cache_dir) / "vmc.pkl"
    if vcache is not None and vcache.exists():
        v, vcom, vpoint = pickle.load(open(vcache, "rb"))
        specs_, _, _ = vector_specs(extent_derived(ext_raw), align, pl, cat)
        prov["single_median_monte_carlo"] = dict(source="cache written earlier by the same functions", file_written=stamp(vcache), n_seeds=len(v["seeds"]), validation=validate_vmc_cache(v, specs_))
    else:
        v, vcom, vpoint = vmc_phase(cat, ext_raw, align, pl, n_seeds, procs, log)
        prov["single_median_monte_carlo"] = dict(source="computed in this run", n_seeds=len(v["seeds"]))
        if vcache is not None:
            pickle.dump((v, vcom, vpoint), open(vcache, "wb"))
    vt = vmc_table(v, vcom, vpoint)
    # pooled exact ends of the primary readings
    pool = {}
    for k, x in mc["pooled"].items():
        lo, hi = np.percentile(x.astype(np.float64), [2.5, 97.5])
        pool[k] = (float(lo), float(hi))
    a2_prune = a2_pruning_robustness(mc, N)
    rb["pooled_exact_lo"] = [pool.get((f"{r['context']}", r["config"], r["stat"]), (np.nan, np.nan))[0] for r in rb.to_dict("records")]
    rb["pooled_exact_hi"] = [pool.get((f"{r['context']}", r["config"], r["stat"]), (np.nan, np.nan))[1] for r in rb.to_dict("records")]
    stab = doc_print_stability(mc, N.used, T)
    log("ambiguity scans")
    dcache = None if cache_dir is None else Path(cache_dir) / "draw_scan.pkl"
    if dcache is not None and dcache.exists():
        draw_scan = pickle.load(open(dcache, "rb"))
        prov["draw_reading_scan"] = dict(source="cache written earlier by the same functions", file_written=stamp(dcache), validation=validate_draw_cache(draw_scan, cells, com))
    else:
        draw_scan = draw_reading_scan(cells, com)
        prov["draw_reading_scan"] = dict(source="computed in this run")
        if dcache is not None:
            pickle.dump(draw_scan, open(dcache, "wb"))
    jdump(prov, out / "monte_carlo_provenance.json")
    score_r = score_interval_readings(com)
    pool_r = pooling_readings(cells[("gt", "B")], align, committed["by_category"])
    ext_r = extent_readings(T["extent_derived"], cat, committed["doc_extent"], committed["extent_paired"])
    thr = threshold_checks(cells, align, cat)
    ep = T["extent_paired"]
    pe = ep[(ep["rung"] == "B") & (ep["sensor"] == "ip") & (ep["quantity"] == "s_ext_cubed")].iloc[0]
    diff_cols = ["d_plane_lo", "d_plane_hi", "d_bl75_lo", "d_bl75_hi"]
    ends_all = np.concatenate([committed[k][~committed[k]["config"].isin([PLANE, BLEND])][diff_cols].to_numpy().ravel() for k in ("q1", "q2")])        # the self-differences (plane - plane, blend - blend) are 0 by definition
    gsum = led_frame[led_frame["part"].isin([1, 2]) & led_frame["table"].isin(["q1", "q2"])]
    R = dict(ledger_frame=led_frame, ledger_summary=led.summary(), table_counts=table_counts(led_frame), info=info, T=T, mc=mc, robustness=rb, end_summary=ms, vector_robustness=vt, draw_scan=draw_scan, score_readings=score_r,
             print_stability=stab, jackknife=jackknife, provenance=prov, a2_records=a2_df, a2_pruning=a2_prune, pooling_readings=pool_r, extent_readings=ext_r, thresholds=thr, doc_records=drec, doc_info=doc_res["info"], sentences=sentences, git=g, log_vs_git=lg, git_deviations=git_deviation_notes(g),
             paired_example=(float(pe["median_diff"]), float(pe["diff_of_medians"])), share_e0=float(T["align_summary"].query("level == 'starts' and masks == 'gt' and quantity == 'share_e0_start_alone_misses_by_over_0.02'")["median"].iloc[0]),
             max_rebuild_volume_absdiff=float(led_frame[(led_frame["table"] == "rebuild_from_align_rows") & (led_frame["column"] == "volume_ml (relative 5e-5)")]["absdiff"].max()),
             p10_e0=float(T["align_summary"].query("level == 'starts' and masks == 'gt' and quantity == 'iou_minus_iou_e0_start_only'")["p10"].iloc[0]), max_absdiff_full_precision=float(gsum["absdiff"][np.isfinite(gsum["absdiff"])].max()),
             closest_end_to_zero=float(np.min(np.abs(ends_all))), facts=F, seconds=time.time() - t0)
    R["ambiguities"] = ambiguity_list(R)
    # the csv files behind the report
    led_frame[led_frame["part"] == 1].to_csv(out / "part1_q_points_rebuild_references.csv", index=False)
    led_frame[led_frame["part"] == 2].to_csv(out / "part2_replay_registered_seed.csv", index=False)
    ms.to_csv(out / "part2_mc_end_summary.csv", index=False)
    rb.to_csv(out / "part2_interval_robustness.csv", index=False)
    vt.to_csv(out / "part2_single_median_robustness.csv", index=False)
    pd.DataFrame(draw_scan).to_csv(out / "part2_draw_and_percentile_readings.csv", index=False)
    stab.to_csv(out / "part2_doc_quoted_ends_stability.csv", index=False)
    led_frame[led_frame["part"] == 3].to_csv(out / "part3_category_convexity_align.csv", index=False)
    led_frame[led_frame["part"] == 4].to_csv(out / "part4_extent.csv", index=False)
    led_frame[led_frame["part"] == 5].to_csv(out / "part5_placement.csv", index=False)
    drec.to_csv(out / "part6_doc_numbers.csv", index=False)
    a2_df.to_csv(out / "part6_doc_A2_numbers.csv", index=False)
    pd.DataFrame(a2_prune).to_csv(out / "part2_A2_pruning_robustness.csv", index=False)
    pd.DataFrame(sentences).to_csv(out / "part6_sentences.csv", index=False)
    led_frame[led_frame["part"] == 7].to_csv(out / "part7_order_of_events_checks.csv", index=False)
    jdump(g, out / "part7_git_facts.json")
    pd.DataFrame(R["ambiguities"]).to_csv(out / "ambiguities.csv", index=False)
    log(f"done in {time.time() - t0:.0f} s")
    return R


def write_report(R: dict, V: dict, out: Path) -> None:
    led = V["parts"]
    tc = R["table_counts"]
    rb, ms, vt = R["robustness"], R["end_summary"], R["vector_robustness"]
    ex = rb[rb["committed_reading"] != "includes 0"]
    prim = ex[ex["context"] == GA].sort_values(["table", "config", "stat"]).drop_duplicates(["config", "stat", "committed_lo", "committed_hi"])
    summ = V["interval_robustness"]["summary"]
    ns = len(R["mc"]["seeds"])
    L = []
    w = L.append
    w("# Independent re-derivation of the ceilings of docs/S3D_FIT.md section 1 (track MAIN/s3dfit, stage 1a)")
    w("")
    w(f"Written {V['written']} by the independent checker of this track. Tool `pipeline/tools/s3dfit_ceil_indep.py` (standard library, numpy and pandas only), tests `pipeline/tests/test_s3dfit_ceil_indep.py`. Every number below comes from a file under "
      "`results/s3dfit/indep_ceil/` produced by that tool from the committed rows (`results/s3dfit/ceil/{item,align,extent,placement}_rows.csv`); the committed tables and section 1 of the doc are used only as the numbers to compare with. "
      "This file does not judge the idea (whether SAM 3D's shape is useful): it says where a second implementation, written from the registered text, agrees and disagrees with the committed numbers, and how robust the readings are.")
    w("")
    w("## 0. Independence")
    w("")
    w("* Written from the registered text: `docs/S3D_FIT.md` sections 0, A1, 0.12, 0.12.1 and the passages of `docs/S3D_EASY.md` (0.5, 0.9.10, 0.10.4) and `docs/VOL_DIAL.md` (0.4, 0.7) that they cite. The structure follows `pipeline/tools/s3deasy_dev_indep.py` (a model; its code is not imported).")
    w("* Not opened before my numbers were written, and not opened at all in the end: `pipeline/eval/s3dfit_ceil_score.py`, `s3dfit_ceil_rows.py`, `s3dfit_ceil_place.py`, `s3deasy_score.py`, `voldial_score.py`, `voldial_stats.py`, `voldial_r2a.py` and their tests. "
      "Only git metadata (commit times of the commits that carry the track's code) was read, for part 7. There was no disagreement to explain, so none of them was ever opened.")
    w("* The geometry that produced the rows (alignments, voxel computations) is not re-run. Nothing under `results/voldial/test`, `results/s3deasy/test_*`, `results/s3deasy/indep_test`, no scene s996000 to s997999 was read; `results/voldial/easy_split_v2.tsv` was read and its TEST rows dropped at once. No committed file was changed.")
    w("")
    w("## 1. Result in one table")
    w("")
    w(md_table(["part", "numbers or checks compared", "disagreements", "largest absolute difference"],
               [[f"{k} {led[k]['what']}", led[k]["n_compared"], led[k]["n_disagreements"],
                 (f"{led[k]['largest_absdiff_q1_q2_tables']:.1e} (Q tables); {led[k]['largest_absdiff_identities_among_10_digit_columns']:.1e} mL (identities among 10-digit columns); {R['max_rebuild_volume_absdiff']:.1e} mL (rebuilt aligned volumes, W13)" if k == "1"
                  else (f"{led[k]['largest_absdiff']:.2e}" if k not in ("6", "7") else "-"))] for k in map(str, range(1, 8))]
               + [["total", V["n_compared"], V["n_disagreements"], ""]]))
    w("")
    dn = V["doc_numbers_checked"]
    w(f"Criterion: the committed tables print full double precision, so a number agrees when it differs from mine by at most {TOL_ABS:g} (absolute); the largest difference found over the Q tables is {R['max_absdiff_full_precision']:.1e}. "
      "Where a committed file carries fewer digits (the baseline volumes of `item_rows.csv`: 10 significant digits, true volumes 6 decimals) the identities among its columns are compared to 2e-7 mL. Doc numbers are compared as printed.")
    w("")
    w("**Findings.**")
    w("")
    tot, nd = V["n_compared"], V["n_disagreements"]
    qn = int(tc[(tc["part"] == 1) & tc["table"].isin(["q1", "q2"])]["n_compared"].sum())
    if nd == 0:
        w(f"* No committed number disagrees with its re-derivation: {tot} numbers and checks compared, 0 disagreements. The Q1 / Q2 point statistics ({qn} numbers), the category, convexity, alignment, extent and placement tables and all interval ends at the registered seed are reproduced; "
          f"the largest difference over the Q tables is {R['max_absdiff_full_precision']:.1e}.")
    else:
        bad = R["ledger_frame"][~R["ledger_frame"]["ok"]].groupby(["part", "table"]).size()
        w(f"* {nd} of {tot} numbers and checks disagree: " + "; ".join(f"part {k[0]} {k[1]}: {v}" for k, v in bad.items()) + ".")
    n_ex, bl = summ["n_readings_all_contexts"], summ["by_label_all_contexts"]
    w(f"* Intervals that exclude 0 are mostly robust to the seed, with a handful on the edge: of the {n_ex} paired differences (all contexts, both tables) whose committed interval excludes 0, {bl.get('robust', 0)} hold at 99 % or more of {ns} other seeds with at most 1 % of the pooled bootstrap on the other side, "
      f"{bl.get('thin margin', 0)} hold at nearly every seed but with 1 % to 2.5 % of the pooled bootstrap on the other side, {bl.get('seed-sensitive', 0)} are seed-sensitive and {bl.get('fragile', 0)} fragile (section 3 lists them).")
    for r in prim.to_dict("records"):
        if r["robustness"] != "robust":
            w(f"  * {reading_name(r)} (committed {f_(r['point'], 1)} [{f_(r['committed_lo'], 1)}, {f_(r['committed_hi'], 1)}]): excludes 0 at {100 * r['share_seeds_committed_side']:.1f} % of {ns} seeds; {100 * r['pooled_other_side_ge0']:.2f} % of the pooled replicates on the other side; "
              f"the end nearest 0 is {f_(r['mc_mean_hi'] if r['committed_reading'] == 'neg' else r['mc_mean_lo'], 3)} +- {f_(r['mc_sd_hi'] if r['committed_reading'] == 'neg' else r['mc_sd_lo'], 3)} (Monte Carlo): {r['robustness']}.")
    pr = prim.set_index(["table", "config", "stat"])
    robust_names = [reading_name(r) for r in prim.to_dict("records") if r["robustness"] == "robust"]
    w(f"  * Plainly: in the primary context {len(robust_names)} of the {len(prim)} readings that exclude 0 are robust to the seed and to the resampling ({', '.join(robust_names)}), including both readings of the 8-parameter aligned mesh (against plane closing -5.2 [-9.5, -2.2] and the blend -4.5 [-12.2, -3.0]); "
      f"the readings on the edge are the best-view aligned mesh (-4.9 [-8.8, -0.4] against plane closing: the upper end is {f_(prim[(prim['config'] == 'SAMbest|aligned') & (prim['stat'] == 'd_plane')]['mc_mean_hi'].iloc[0], 2)} +- {f_(prim[(prim['config'] == 'SAMbest|aligned') & (prim['stat'] == 'd_plane')]['mc_sd_hi'].iloc[0], 2)}, with {100 * prim[(prim['config'] == 'SAMbest|aligned') & (prim['stat'] == 'd_plane')]['pooled_other_side_ge0'].iloc[0]:.1f} % of the bootstrap on the other side of 0) and TRUE V_tight against plane closing "
      f"(8.9 [0.2, 16.1]: excluded at {100 * prim[(prim['config'] == 'TRUE|V_tight') & (prim['stat'] == 'd_plane')]['share_seeds_committed_side'].iloc[0]:.1f} % of {ns} seeds, {100 * prim[(prim['config'] == 'TRUE|V_tight') & (prim['stat'] == 'd_plane')]['pooled_other_side_ge0'].iloc[0]:.1f} % of the bootstrap on the other side).")
    uns = [x for x in R["sentences"] if x["verdict"] == "not supported as written"]
    qual = [x for x in R["sentences"] if x["verdict"] == "supported with qualification"]
    w(f"* Doc: {dn['total']} numbers of section 1 (tables and prose) compared with {dn['disagreements']} disagreements ({dn['recomputed_numbers_and_table_cells']} recomputed from the rows or committed tables, {dn['structural_or_narrative']} structural or narrative tokens pinned). "
      f"Of {len(R['sentences'])} sentences that state or imply a comparison, {len(uns)} {'is' if len(uns) == 1 else 'are'} not supported as written ({', '.join(x['id'] for x in uns)}) and {len(qual)} {'is' if len(qual) == 1 else 'are'} supported with a qualification ({', '.join(x['id'] for x in qual)}) (section 7).")
    w(f"* Order of events: {'the declared order holds and no number of any committed file changed after its commit' if V['order_of_events_clean'] else 'a required check FAILED (section 8)'}; the tables are not byte-identical: commit {R['git']['events']['summary_tables_renamed']['short']} "
      f"({R['git']['events']['summary_tables_renamed']['commit_time'][11:19]}) renamed interval columns in {len(R['git']['tables_changed_since_tables_commit'])} table files and added two (section 8).")
    w("")
    # ---------------------------------------------------------------- part 1
    w("## 2. Part 1: Q1 and Q2 from the rows")
    w("")
    w("Per sensor the median APE, the signed median, the 90th percentile of APE (numpy linear interpolation), the score = the larger of the two sensors' medians, the paired difference of scores to plane closing and to the blend; contexts = mask source x rung x set (all 46 / without the six flagged scenes) x population (all / 20 mL and above); "
      "the table of a context lists the items that every arm of the table has (none is dropped).")
    w("")
    w(md_table(["table", "numbers compared", "disagreements", "largest absolute difference"], [[r["table"], r["n_compared"], r["n_disagreements"], f"{r['largest_absdiff']:.1e}"] for r in tc[tc["part"] == 1].to_dict("records")]))
    w("")
    ri = R["info"]
    w(f"* `q1_tables.csv` / `q2_tables.csv`: 404 configurations of 12 contexts, 12 columns each (n_items, n_dropped, the two medians, two signed medians, two p90, score, two differences, kind).")
    w(f"* Item values rebuilt from the per-view rows (`align_rows.csv`): {ri['rebuild']['n_aligned_cells']} item rows of the arms SAM|aligned, SAMbest|aligned and SAM8|aligned (volume, IoU, Chamfer, volume ratio, spread, best frame) and the n_meshes of {ri['rebuild']['n_sam_type_rows']} SAM-type rows are rebuilt from the {R['facts']['n_meshes']} mesh rows: median over the views (not the mean), the best view by the 7-parameter IoU, the 8-parameter columns. "
      "The per-view composition volumes (V_close, V_tight, V_mesh of each mesh) are not committed, so the item values of those arms can only be checked through the identities below, not rebuilt.")
    w(f"* References: stored blend|w0.75 against exp(0.75 ln F(plane) + 0.25 ln F(carve)), plane|stock, stock|stock, carve|stock against their own columns, {ri['references']['n_reference_rows_matched_to_earlier']} reference rows against the earlier track's committed rows, O_ext against s_ext^3 x V_true of the T0 extent rows, "
      "and TRUE|V_close, V_tight, V_close_unclipped, V_tight_shell, O_hid1 against `identities.csv` (V_close = v_carve + hidden - X, V_tight_shell = V_tight + v_carve + hidden - survivors).")
    w("")
    # ---------------------------------------------------------------- part 2
    w("## 3. Part 2: the intervals")
    w("")
    w(f"**Own bootstrap at the registered seed.** Categories (the scenes' categories from `easy_split_v2.tsv`, never the pipeline's item name) resampled with replacement, all their items with them, `default_rng(20261206)`, B = 10 000, one draw matrix per set of categories shared by both sensors, every configuration and every difference; "
      f"interval = percentiles 2.5 and 97.5 (linear). It reproduces {led['2']['n_compared'] - led['2']['n_disagreements']} of {led['2']['n_compared']} committed ends (the 4040 ends of the Q tables and the ends of the alignment, extent and placement tables), largest difference {led['2']['largest_absdiff']:.1e}.")
    w("")
    nonz = ms[~ms["degenerate"]]
    beyond = nonz[nonz["z"].abs() > 3]
    w(f"**Monte-Carlo error.** {ns} other seeds (1 to {ns}) of B = 10 000 for every end of the Q tables ({len(ms)} ends): the sd over the seeds is the Monte-Carlo standard error of an end printed by one run: median {ms['mc_sd'].median():.3f} points, 90th percentile {ms['mc_sd'].quantile(0.9):.3f}, largest {ms['mc_sd'].max():.2f}. "
      f"{int(ms['degenerate'].sum())} ends have the same value at every seed (they sit on a data value; the committed end equals it in {int(ms[ms['degenerate']]['committed_equals_data_value'].sum())}); of the other {len(nonz)}, {len(beyond)} committed ends lie beyond 3 Monte-Carlo standard errors of my mean "
      f"(largest |z| {nonz['z'].abs().max():.1f}; {int((beyond['share_of_seeds_with_the_committed_value'] > 0).sum())} of them take the committed value at one or more of my seeds: the distribution of such an end is lumpy, a few values with different probabilities); "
      "the registered seed reproduces each of them exactly, so they are what the registered procedure prints. Per end: `part2_mc_end_summary.csv`.")
    w("")
    pv_ = R["provenance"]
    def _prov_line(name, d):
        if d["source"] == "computed in this run":
            return f"{name}: computed in this run"
        v_ = d["validation"]
        flags = [k for k, x in v_.items() if isinstance(x, bool)]
        return f"{name}: read from a cache written at {d['file_written']} by the same functions; validated by recomputing {v_.get('seeds_recomputed', 'the listed readings')} with the committed code: " + ", ".join(f"{k} = {v_[k]}" for k in flags) if flags else f"{name}: cache written {d['file_written']}"
    w("**Provenance of the Monte Carlo.** " + "; ".join(_prov_line(k, d) for k, d in pv_.items()) + ". (`monte_carlo_provenance.json`)")
    w("")
    st_ = R["print_stability"]
    w(f"**How stable the printed numbers are.** The doc quotes {len(st_)} interval ends of the Q tables (Tables 1.2a, 1.3a and the prose): {int((st_['share_seeds_same_print'] == 1).sum())} print to the same first decimal at every one of my {ns} seeds, "
      f"{int((st_['share_seeds_same_print'] >= 0.9).sum())} at 90 % or more of them, {int((st_['share_seeds_same_print'] < 0.5).sum())} at fewer than half; the Monte-Carlo standard error of these ends is {st_['mc_sd'].median():.3f} points at the median and {st_['mc_sd'].max():.2f} at most. "
      "With another seed the first decimal of an end that is not stable would change; the points (medians, signed medians, p90, scores, differences) do not depend on the seed. Per end: `part2_doc_quoted_ends_stability.csv`.")
    w("")
    w("**Readings that exclude 0 in the primary context (GT masks, rung B, all 46 items, all)**, every committed paired difference whose interval excludes 0 (the Q1 and Q2 tables share the baseline rows). Share of seeds = the share of my seeds at which the interval excludes 0 on the committed side; pooled P(other side) = the share of all "
      f"{ns * B_REG} pooled replicates at or beyond 0 on the other side (above 2.5 % the exact bootstrap interval includes 0); MC mean ends = the mean of the {ns} seeds' ends (a proxy for B = infinity), pooled ends = the percentiles of the pooled replicates.")
    w("")
    rows_ = []
    for r in prim.to_dict("records"):
        jk = R["jackknife"].get((r["config"], r["stat"]))
        rows_.append([reading_name(r), f"{r['point']:.1f} [{r['committed_lo']:.1f}, {r['committed_hi']:.1f}]", f"[{r['mc_mean_lo']:.2f} +- {r['mc_sd_lo']:.2f}, {r['mc_mean_hi']:.2f} +- {r['mc_sd_hi']:.2f}]",
                      f"[{f_(r['pooled_exact_lo'])}, {f_(r['pooled_exact_hi'])}]", f"{100 * r['share_seeds_committed_side']:.1f} %", f"{100 * r['pooled_other_side_ge0']:.2f} %", r["robustness"],
                      f"[{jk['min']:.1f}, {jk['max']:.1f}], sign kept {jk['sign_kept_in']} of {jk['n_categories']}" if jk else ""])
    w(md_table(["reading", "committed", "MC mean ends +- MC se", "pooled ends", "share of seeds", "pooled P(other side)", "label", "point difference without one category (min, max)"], rows_))
    w("")
    w("Labels: robust = excluded at 99 % or more of the seeds and at most 1 % of the pooled replicates on the other side; thin margin = excluded at 99 % or more of the seeds but 1 % to 2.5 % on the other side (another seed will not flip it, a modestly different sample might); seed-sensitive = excluded at 80 % to 99 % of the seeds; fragile = less than 80 %.")
    w("")
    near = rb[(rb["context"] == GA) & (rb["committed_reading"] == "includes 0") & ((rb["share_seeds_below0"] > 0.05) | (rb["share_seeds_above0"] > 0.05))]
    w(f"Readings of the same context that include 0 at the registered seed but exclude it at more than 5 % of the seeds: " + ("; ".join(f"{r['table']} {r['config']} {r['stat']} ({100 * max(r['share_seeds_below0'], r['share_seeds_above0']):.0f} %)" for r in near.to_dict("records")) if len(near) else "none") + ". "
      "The sentence of the doc that reads 'both intervals include 0' (TRUE V_close against plane closing and the blend, Table 1.2a) is tested in the next table.")
    w("")
    w(f"All contexts: {n_ex} readings exclude 0 at the registered seed; by label {bl}; the least robust are listed in `verdict.json` (`least_robust_all_contexts`) and `part2_interval_robustness.csv` (all 808 differences).")
    w("")
    weak = ex[ex["robustness"].isin(["seed-sensitive", "fragile"])].sort_values(["share_seeds_committed_side", "pooled_other_side_ge0"], ascending=[True, False])
    w("")
    w("The readings of all contexts that are seed-sensitive or fragile (excluded at fewer than 99 % of the seeds):")
    w("")
    w(md_table(["context", "reading", "committed", "MC mean ends", "share of seeds", "pooled P(other side)", "label"],
               [[r["context"], reading_name(r), f"{r['point']:.1f} [{r['committed_lo']:.1f}, {r['committed_hi']:.1f}]", f"[{r['mc_mean_lo']:.2f}, {r['mc_mean_hi']:.2f}]",
                 f"{100 * r['share_seeds_committed_side']:.1f} %", f"{100 * r['pooled_other_side_ge0']:.1f} %", r["robustness"]] for r in weak.to_dict("records")]))
    w("")
    vex = vt[vt["committed_reading"] != "includes 0"]
    w(f"Single-median intervals (extent, alignment and placement tables; {len(vt)} intervals, {ns} seeds): {len(vex)} exclude 0 at the registered seed; by label {vex['robustness'].value_counts().to_dict()}. The readings quoted in section 1.5 of the doc:")
    w("")
    sel = vt[vt["name"].isin(["extent_paired / B / ip / s_ext_cubed", "extent_paired / B / v3b / s_ext_cubed", "extent_paired / NP / ip / s_ext_cubed", "extent_paired / B / ip / r_h", "extent_paired / B / ip / r_L"])]
    w(md_table(["reading", "committed", "MC mean ends", "share of seeds (committed side)", "pooled P(other side)", "label"],
               [[r["name"], f"{r['point']:.3f} [{r['committed_lo']:.3f}, {r['committed_hi']:.3f}]", f"[{r['mc_mean_lo']:.3f}, {r['mc_mean_hi']:.3f}]",
                 "includes 0 at every seed" if r["committed_reading"] == "includes 0" and r["share_seeds_below0"] == 0 and r["share_seeds_above0"] == 0 else (f"{100 * r['share_seeds_committed_side']:.1f} %" if r["committed_reading"] != "includes 0" else f"excludes 0 at {100 * max(r['share_seeds_below0'], r['share_seeds_above0']):.1f} %"),
                 f_(100 * r["pooled_other_side_ge0"], 2) + " %" if r["committed_reading"] != "includes 0" else "", r["robustness"]] for r in sel.to_dict("records")]))
    w("")
    w("**The placement ratios read against 1** (A2 item 1: the oracle stretches the meshes vertically, median k 1.05; 3 to 11 % of scale away from the oracle's): the item-level median of each ratio minus 1 has the committed interval minus 1; share of my seeds at which the interval excludes 1 and the pooled share of replicates at or beyond 1 on the other side:")
    w("")
    pv = vt[vt["name"].str.startswith("placement_vs_1 / e0 / ")]
    w(md_table(["reading (E0, item level)", "committed median [interval]", "committed side", "share of seeds (committed side)", "pooled P(other side)", "label"],
               [[r["name"].replace("placement_vs_1 / e0 / ", ""), f"{r['point'] + 1:.3f} [{r['committed_lo'] + 1:.3f}, {r['committed_hi'] + 1:.3f}]", r["committed_reading"].replace("neg", "below 1").replace("pos", "above 1").replace("includes 0", "includes 1"),
                 (f"{100 * r['share_seeds_committed_side']:.1f} %" if r["committed_reading"] != "includes 0" else f"excludes 1 at {100 * max(r['share_seeds_below0'], r['share_seeds_above0']):.1f} %"), (f"{100 * r['pooled_other_side_ge0']:.2f} %" if r["committed_reading"] != "includes 0" else ""), r["robustness"]] for r in pv.to_dict("records")]))
    w("")
    w("**Doc-quoted differences whose interval includes 0 at the registered seed**: the share of my seeds at which the same interval would exclude 0 (either side) and the end nearest to 0 (mean over the seeds):")
    w("")
    qrows = []
    for ctxk, cfg in ((GA, "TRUE|V_close"), (GNP, "TRUE|V_close"), (GA, "SAM|V_close"), (GA, "SAMbest|V_close"), (GA, "SAM8|V_close")):
        for st in ("d_plane", "d_bl75"):
            r = rb[(rb["context"] == ctxk) & (rb["config"] == cfg) & (rb["stat"] == st)].iloc[0]
            near_end = r["mc_mean_hi"] if abs(r["mc_mean_hi"]) < abs(r["mc_mean_lo"]) else r["mc_mean_lo"]
            qrows.append([f"{ctxk}: {cfg} minus {'plane closing' if st == 'd_plane' else 'the blend'}", f"{r['point']:.1f} [{r['committed_lo']:.1f}, {r['committed_hi']:.1f}]", r["committed_reading"], f"{100 * max(r['share_seeds_below0'], r['share_seeds_above0']):.1f} %", f"{near_end:.2f}"])
    w(md_table(["reading", "committed", "registered seed", "share of seeds that exclude 0", "nearest end (MC mean)"], qrows))
    w("")
    w("**Open readings of the draws** (each recomputed; the number is the count of the 4040 ends of the Q tables reproduced):")
    w("")
    w(md_table(["reading", "ends reproduced"], [[x["reading"], f"{x['ends_reproduced']} of {x['ends_compared']}"] for x in R["draw_scan"]]))
    w("")
    # ---------------------------------------------------------------- parts 3 to 5
    for part, title, text in ((3, "Part 3: category and convexity tables, IoU / Chamfer / starts", "`by_category.csv` (21 categories), `by_convexity.csv` (convex = gt_convexity >= 0.8411: 19 and 27 items) and `align_summary.csv` (mesh, item median over views, best view, 8-parameter read-out, starts) are rebuilt from the item rows and `align_rows.csv`; both sensors pooled = the median over the pooled (item, sensor) values (the other poolings do not reproduce, section 9)."),
                              (4, "Part 4: the extent tables (Q5)", "`extent_rows.csv` identities (r = P / M, s_ext = sqrt(r_h r_L), s_ext^3), `extent_summary.csv` (median, p10, p90 and the clustered interval of every quantity), `doc_extent.csv`, `extent_paired.csv` (the median over scenes of the paired difference T6 - T0, with its interval), `extent_corr.csv` (Spearman rho with the t approximation, implemented from the standard library) and `picks_gap.csv` (from `results/s3deasy/views/picks_summary.csv`, DEV scenes)."),
                              (5, "Part 5: the placement tables", "`placement_summary.csv` (mesh level: median and p90 over the meshes that have the quantity; item level: the median over an item's views first, then median, p90 and the clustered interval over items; category level), `doc_placement.csv` and `doc_placement_category.csv` rebuilt from `placement_rows.csv`.")):
        w(f"## {part + 1}. {title}")
        w("")
        w(text)
        w("")
        w(md_table(["table", "numbers compared", "disagreements", "largest absolute difference"], [[r["table"], r["n_compared"], r["n_disagreements"], f"{r['largest_absdiff']:.1e}"] for r in tc[tc["part"] == part].to_dict("records")]))
        w("")
    w("(The interval ends of these tables are counted in part 2.)")
    w("")
    # ---------------------------------------------------------------- part 6
    w("## 7. Part 6: the doc")
    w("")
    di = R["doc_info"]
    w(f"Section 1 of `docs/S3D_FIT.md` was parsed: every table (1.2a, 1.3a, 1.3b, 1.3c, 1.4a, 1.4b, 1.5a) cell by cell and {di['paragraphs_found']} prose paragraphs token by token, in order, against my numbers (interval ends at the registered seed). {dn['total']} tokens: {dn['recomputed_numbers_and_table_cells']} recomputed, {dn['structural_or_narrative']} structural or narrative, "
      f"{dn['disagreements']} disagreements, {dn['printed_exactly']} equal as printed. Tables 1.2a and 1.3a list the same configurations as the committed Q tables (the doc puts plane closing and the blend first); Table 1.3c is sorted by the error of SAM V_close ({di['table_1.3c']['sorted_ascending_by_SAM_V_close']}) and Table 1.4b by the median tilt ({di['table_1.4b']['sorted_ascending_by_tilt']}). "
      f"Numbers that cannot be re-derived from committed rows: the dry-run narrative of 1.1 (7 of 9 views, 12 of 12, 9 of 9) and the two maxima of 1.6 against the earlier track's rows (5.0e-08 and 4.8e-09 mL, which the capture-derived values would be needed for): they are checked as bounded by the print precision of the 10-digit volumes ({R['facts']['quantum_v_carve']:.0e} and {R['facts']['quantum_hidden']:.0e}).")
    w("")
    a2r = R["a2_records"]
    w(f"Amendment A2 (the planner's text, which quotes the ceilings and prunes a composition by them) items 1 and 4: {len(a2r)} numbers compared with my numbers, {int((~a2r['ok']).sum())} disagreements (`part6_doc_A2_numbers.csv`). "
      "A2 item 4 prunes a composition whose TRUE x ORACLE score is above plane closing's; under resampling of the categories (pooled replicates of the paired difference) that holds as follows:")
    w("")
    w(md_table(["composition", "TRUE x ORACLE score", "plane closing", "point difference", "the point rule prunes it", "share of replicates in which it is above plane closing"],
               [[x["composition"], f"{x['true_score']:.2f}", f"{x['plane_score']:.2f}", f"{x['point_difference']:.2f}", x["point_rule_prunes"], f"{100 * x['share_of_replicates_above_plane']:.1f} %"] for x in R["a2_pruning"]]))
    w("")
    w("**Sentences that state or imply a comparison, against the numbers they rest on.**")
    w("")
    w(md_table(["id", "where", "verdict", "evidence", "note"], [[x["id"], x["where"], x["verdict"], x["evidence"].replace("|", "/"), x["note"].replace("|", "/")] for x in R["sentences"]]))
    w("")
    # ---------------------------------------------------------------- part 7
    g, lg = R["git"], R["log_vs_git"]
    w("## 8. Part 7: order of events")
    w("")
    w(md_table(["event", "commit", "commit time (CST, 2026-12-06)", "author time"], [[k, v["short"], v["commit_time"][11:19], v["author_time"][11:19]] for k, v in g["events"].items()]))
    w("")
    w(f"Strictly increasing by commit time and by ancestry: {g['checks']['times_strictly_increasing_chain']} / {g['checks']['ancestry_chain']} for declaration, reading, rows, tables, A1, section 1. Required checks: " + "; ".join(f"{k}: {v}" for k, v in V["order_of_events"]["required_checks"].items()) + ".")
    w("")
    w(f"The rows (`{', '.join(ROW_FILES)}`) have one commit each and equal the blob of {g['events']['rows']['short']}. Of the {len(TABLE_FILES)} table files of the tables commit, {len(g['tables_unchanged_since_tables_commit'])} are unchanged and {len(g['tables_changed_since_tables_commit'])} were changed once more: "
      + "; ".join(f"{f}: numbers identical after the rename = {v['numbers_identical_after_rename']}, changed lines {v['numstat_added_deleted']}" for f, v in g["header_only_changes"].items()) + ".")
    w("")
    w("Notes: " + " ".join(f"({i + 1}) {n}." for i, n in enumerate(R["git_deviations"])))
    w("")
    w(f"The log of `COORDINATION.md` (stage-1a closing entry) names {lg['n_commits']} commits with a time; {lg['n_equal']} equal the git time. The message of the rows commit states the counts "
      + ", ".join(f"{v['file']} {k}" for k, v in g["rows_commit_message_counts"].items()) + f"; they equal the files: {g['checks']['rows_commit_message_counts_match_the_files']}.")
    w("")
    # ---------------------------------------------------------------- ambiguities
    w("## 9. Ambiguities of the registered text")
    w("")
    w(md_table(["id", "where", "what is open", "readings", "which reproduces the committed numbers", "effect"], [[a["id"], a["where"], a["open"], a["readings"], a["reproduces"], a["effect"]] for a in R["ambiguities"]]))
    w("")
    w("## 10. Tests and mutants")
    w("")
    if V.get("tests"):
        w(f"Tests: {V['tests'].get('summary', '')} (`pipeline/tests/test_s3dfit_ceil_indep.py`: synthetic frames for every definition, the committed files for the integration tests).")
    if V.get("mutants"):
        m = V["mutants"]
        w(f"Mutation check (`mutation_check.json`): **{m['caught']} of {m['mutants']} deliberate defects caught** ({m['code_caught']} of {m['code_mutants']} defects in copies of the tool, each caught by a failing test; {m['data_caught']} of {m['data_mutants']} defects planted in copies of the committed data). Survivors: {m['survived'] or 'none'}.")
    else:
        w("Mutation check: not run in this pass.")
    w("")
    w("## 11. Files")
    w("")
    w("`verdict.json`, `mutation_check.json`, `indep_report.md` (this file); csv: `q1_mine.csv`, `q2_mine.csv` (my recomputed Q tables), `part1_q_points_rebuild_references.csv`, `part2_replay_registered_seed.csv`, `part2_mc_end_summary.csv`, `part2_interval_robustness.csv`, "
      "`part2_single_median_robustness.csv`, `part2_draw_and_percentile_readings.csv`, `part2_doc_quoted_ends_stability.csv`, `part2_A2_pruning_robustness.csv`, `part6_doc_A2_numbers.csv`, `monte_carlo_provenance.json`, `part3_category_convexity_align.csv`, `part4_extent.csv`, `part5_placement.csv`, `part6_doc_numbers.csv`, `part6_sentences.csv`, `part7_order_of_events_checks.csv`, `part7_git_facts.json`, `ambiguities.csv`.")
    (out / "indep_report.md").write_text("\n".join(L) + "\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["all", "points", "mutants", "tests"])
    ap.add_argument("--only", type=str, default=None, help="mutants: comma-separated mutant names (development only)")
    ap.add_argument("--seeds", type=int, default=200)
    ap.add_argument("--procs", type=int, default=6)
    ap.add_argument("--cache", type=str, default=None, help="directory with a cached Monte Carlo (development only)")
    a = ap.parse_args(argv)
    if a.what == "all":
        R = run_all(OUT_DIR, a.seeds, a.procs, Path(a.cache) if a.cache else None)
        mut = json.loads((OUT_DIR / "mutation_check.json").read_text()) if (OUT_DIR / "mutation_check.json").exists() else None
        tests = json.loads((OUT_DIR / "tests_summary.json").read_text()) if (OUT_DIR / "tests_summary.json").exists() else None
        V = build_verdict(R, OUT_DIR, mut, tests)
        write_report(R, V, OUT_DIR)
        print(json.dumps({k: V[k] for k in ("n_compared", "n_disagreements", "order_of_events_clean")}, indent=1))
    elif a.what == "tests":
        print(run_tests_summary())
    elif a.what == "mutants":
        m = mutation_check(OUT_DIR, only=a.only.split(";") if a.only else None, procs=a.procs)
        print(json.dumps({k: m[k] for k in ("mutants", "caught", "code_mutants", "code_caught", "data_mutants", "data_caught", "survived")}, indent=1))
    elif a.what == "points":
        cat = load_categories()
        cells = all_cells(load_item_rows(), cat)
        fr = q_table_frames(cells)
        led = Ledger()
        for q, key in (("Q1", "q1"), ("Q2", "q2")):
            compare_frame(led, 1, key, fr[q], pd.read_csv(PATHS[key]), Q_KEYS, POINT_COLUMNS + ["kind"])
        print(led.summary())
    return 0



# ----------------------------------------------------------------------------------------------- mutation check of the tool's own test file
MUTANTS = [
    ("APE without the absolute value", '    return 100.0 * np.abs(np.asarray(v, float) - t) / t', '    return 100.0 * (np.asarray(v, float) - t) / t'),
    ("signed error with the opposite sign", '    return 100.0 * (np.asarray(v, float) - t) / t', '    return 100.0 * (t - np.asarray(v, float)) / t'),
    ("median APE replaced by the mean", 'return {"median": float(np.median(a)), "signed"', 'return {"median": float(np.mean(a)), "signed"'),
    ("signed median replaced by the signed mean", '"signed": float(np.median(g))', '"signed": float(np.mean(g))'),
    ("p90 replaced by p80", '"p90": float(np.percentile(a, 90))', '"p90": float(np.percentile(a, 80))'),
    ("score = the better sensor's median", 'score = {a: max(st[a]["ip"]["median"], st[a]["v3b"]["median"]) for a in st}', 'score = {a: min(st[a]["ip"]["median"], st[a]["v3b"]["median"]) for a in st}'),
    ("swapped sensor: the median filed under the other sensor", 'r[f"median_{s}"], r[f"signed_{s}"], r[f"p90_{s}"] = st[a][s]["median"], st[a][s]["signed"], st[a][s]["p90"]',
     'r[f"median_{s}"], r[f"signed_{s}"], r[f"p90_{s}"] = st[a]["v3b" if s == "ip" else "ip"]["median"], st[a][s]["signed"], st[a][s]["p90"]'),
    ("swapped sensor: the signed median filed under the other sensor", 'r[f"median_{s}"], r[f"signed_{s}"], r[f"p90_{s}"] = st[a][s]["median"], st[a][s]["signed"], st[a][s]["p90"]',
     'r[f"median_{s}"], r[f"signed_{s}"], r[f"p90_{s}"] = st[a][s]["median"], st[a]["v3b" if s == "ip" else "ip"]["signed"], st[a][s]["p90"]'),
    ("swapped sensor: the p90 filed under the other sensor", 'r[f"median_{s}"], r[f"signed_{s}"], r[f"p90_{s}"] = st[a][s]["median"], st[a][s]["signed"], st[a][s]["p90"]',
     'r[f"median_{s}"], r[f"signed_{s}"], r[f"p90_{s}"] = st[a][s]["median"], st[a][s]["signed"], st[a]["v3b" if s == "ip" else "ip"]["p90"]'),
    ("swapped sensor: the volumes of the other sensor in the point statistics", 'return {s: sensor_stats(ctx["vol"][arm][s], ctx["true"]) for s in SENSORS}',
     'return {s: sensor_stats(ctx["vol"][arm]["v3b" if s == "ip" else "ip"], ctx["true"]) for s in SENSORS}'),
    ("swapped sensor: the volumes of the other sensor in the bootstrap replicates", 'med = {(a, s): weighted_median(ape(ctx["vol"][a][s], ctx["true"]), WT)',
     'med = {(a, s): weighted_median(ape(ctx["vol"][a]["v3b" if s == "ip" else "ip"], ctx["true"]), WT)'),
    ("population '20 mL and above' read as strictly above", 'keep &= cell["true"] >= SMALL_ML', 'keep &= cell["true"] > SMALL_ML'),
    ("population threshold 20 mL -> 10 mL", 'SMALL_ML = 20.0 ', 'SMALL_ML = 10.0 '),
    ("one of the six flagged scenes missing", 'FLAGGED = ("s998000", "s998025", "s998048", "s998057", "s998059", "s998061")', 'FLAGGED = ("s998000", "s998025", "s998048", "s998057", "s998059")'),
    ("the flagged scenes are not excluded in the 'without6' set", 'keep &= ~cell["flagged"]', 'keep &= cell["flagged"] | True'),
    ("convexity threshold 0.8411 -> 0.9", 'CONVEX_MIN = 0.8411 ', 'CONVEX_MIN = 0.9 '),
    ("category of the row's object instead of the scene's category", 'cat=np.array([cat_of[s] for s in scenes])', 'cat=first.loc[scenes, "object"].to_numpy()'),
    ("categories in reverse alphabetical order", '    uniq = sorted(set(cats))', '    uniq = sorted(set(cats), reverse=True)'),
    ("weighted median: the upper middle element off by one", 'i2 = (cs > second).argmax(axis=0)', 'i2 = (cs > second - 1).argmax(axis=0)'),
    ("weighted median: the lower middle element off by one", 'i1 = (cs > first).argmax(axis=0)', 'i1 = (cs >= first).argmax(axis=0)'),
    ("interval = percentiles 5 and 95", 'np.percentile(x, [2.5, 97.5], method=method)', 'np.percentile(x, [5.0, 95.0], method=method)'),
    ("percentile method lower", 'def interval_ends(x: np.ndarray, method: str = "linear")', 'def interval_ends(x: np.ndarray, method: str = "lower")'),
    ("registered seed changed", 'B_REG, SEED_REG = 10_000, 20261206 ', 'B_REG, SEED_REG = 10_000, 20261207 '),
    ("B = 5 000 instead of 10 000", 'B_REG, SEED_REG = 10_000, 20261206 ', 'B_REG, SEED_REG = 5_000, 20261206 '),
    ("bootstrap draws never reach the last category", 'D = np.random.default_rng(seed).integers(0, K, size=(B, K))', 'D = np.random.default_rng(seed).integers(0, max(K - 1, 1), size=(B, K))'),
    ("item weights taken for the wrong categories", 'return counts.T[code]', 'return counts.T[code[::-1]]'),
    ("paired difference with the operands swapped", 'out[(a, "d_plane")], out[(a, "d_bl75")] = sc[a] - sc[PLANE], sc[a] - sc[BLEND]', 'out[(a, "d_plane")], out[(a, "d_bl75")] = sc[PLANE] - sc[a], sc[BLEND] - sc[a]'),
    ("difference to the blend taken against plane closing", 'out[(a, "d_plane")], out[(a, "d_bl75")] = sc[a] - sc[PLANE], sc[a] - sc[BLEND]', 'out[(a, "d_plane")], out[(a, "d_bl75")] = sc[a] - sc[PLANE], sc[a] - sc[PLANE]'),
    ("replicate score = the better sensor's median", 'sc = {a: np.maximum(med[(a, "ip")], med[(a, "v3b")])', 'sc = {a: np.minimum(med[(a, "ip")], med[(a, "v3b")])'),
    ("items missing in an arm are not dropped", 'keep &= np.isfinite(cell["vol"][a][s])', 'keep &= True'),
    ("n_dropped always 0", 'n_dropped=offered - int(keep.sum())', 'n_dropped=0'),
    ("item values over views: the mean instead of the median", 'def aligned_item_values(align: pd.DataFrame, aggregate=np.median)', 'def aligned_item_values(align: pd.DataFrame, aggregate=np.mean)'),
    ("best view = the lowest IoU", 'i = int(np.argmax(g["iou"].to_numpy(float)))', 'i = int(np.argmin(g["iou"].to_numpy(float)))'),
    ("spread relative to the mean volume", 'spread_pct=100.0 * (v7.max() - v7.min()) / med7', 'spread_pct=100.0 * (v7.max() - v7.min()) / v7.mean()'),
    ("extent shares with the exponent 3", 'exponent: float = 1.5', 'exponent: float = 3.0'),
    ("s_ext without the square root", 'd["s_ext"] = np.sqrt(d["r_h"] * d["r_L"])', 'd["s_ext"] = d["r_h"] * d["r_L"]'),
    ("signed cube share from s_ext instead of its cube", 'd["signed_cube_pct"] = 100.0 * (d["s_ext_cubed"] - 1.0)', 'd["signed_cube_pct"] = 100.0 * (d["s_ext"] - 1.0)'),
    ("T6 minus T0 as the difference of the medians", 'median_diff=float(statistic(diff))', 'median_diff=float(np.median(x6) - np.median(x0))'),
    ("rank correlation: p-value with n - 1 degrees of freedom", 'return t_two_sided_p(rho * math.sqrt((n - 2) / (1.0 - rho * rho)), n - 2)', 'return t_two_sided_p(rho * math.sqrt((n - 2) / (1.0 - rho * rho)), n - 1)'),
    ("rank correlation: ties get their lowest rank", 'ranks[order[i:j + 1]] = 0.5 * (i + j) + 1.0', 'ranks[order[i:j + 1]] = i + 1.0'),
    ("rank correlation computed on the values, not the ranks", 'rx, ry = rank_average(x), rank_average(y)', 'rx, ry = np.asarray(x, float), np.asarray(y, float)'),
    ("placement item value = the mean over an item's views", 'def per_item_values(g: pd.DataFrame, q: str, per_item=np.median)', 'def per_item_values(g: pd.DataFrame, q: str, per_item=np.mean)'),
    ("category table from one sensor only", 'a = np.concatenate([ape(cell["vol"][arm][s][mask], cell["true"][mask]) for s in SENSORS])', 'a = np.concatenate([ape(cell["vol"][arm][s][mask], cell["true"][mask]) for s in ("ip",)])'),
    ("doc comparison tolerance ten half-units", 'abs(float(token) - float(v)) <= 0.5 * 10.0 ** (-d) * (1 + 1e-9)', 'abs(float(token) - float(v)) <= 5.0 * 10.0 ** (-d)'),
    ("doc bound check inverted", 'ok = float(token) <= float(v) * (1 + 1e-9)', 'ok = float(token) >= float(v) * (1 + 1e-9)'),
    ("an interval ending at 0 counts as excluding 0", '    if hi < 0:\n        return "neg"', '    if hi <= 0:\n        return "neg"'),
    ("robust label from 90 % of the seeds", 'if share >= 0.99 and p_other <= 0.01:', 'if share >= 0.9 and p_other <= 0.01:'),
    ("ledger tolerance a billion times too loose", 'return abs(float(mine) - float(committed)) <= tol', 'return abs(float(mine) - float(committed)) <= tol * 1e9'),
    ("a cell empty on both sides is counted", '            if isinstance(a, float) and isinstance(b, float) and math.isnan(a) and math.isnan(b):\n                continue\n', '            if False:\n                continue\n'),
    ("ancestry checked in the wrong direction", 'git_rc("merge-base", "--is-ancestor", rows[a]["full"], rows[b]["full"]) == 0 for a, b in chain', 'git_rc("merge-base", "--is-ancestor", rows[b]["full"], rows[a]["full"]) == 0 for a, b in chain'),
    ("A2 pruning robustness counts the replicates below plane closing", 'share_of_replicates_above_plane=float((x > 0).mean())', 'share_of_replicates_above_plane=float((x < 0).mean())'),
    ("A2 pruning rule read as 'below plane closing'", 'point_rule_prunes=bool(N.point(GA, f"TRUE|{comp}", "d_plane") > 0)', 'point_rule_prunes=bool(N.point(GA, f"TRUE|{comp}", "d_plane") < 0)'),
    ("placement ratios read against 0 instead of 1", 'specs[n] = (item.to_numpy(float) - 1.0, np.array([cat_of[sc] for sc in item.index]))', 'specs[n] = (item.to_numpy(float) - 0.0, np.array([cat_of[sc] for sc in item.index]))'),
    ("jackknife keeps only the dropped category", '        keep = ctx["cat"] != c\n        sub = dict(ctx,', '        keep = ctx["cat"] == c\n        sub = dict(ctx,'),
    ("the A1 block is not compared with the planner's file", 'ck["A1_block_equals_planner_file_AMEND_A1"] = planner_a1 is not None and a1_now.strip() == planner_a1.strip()', 'ck["A1_block_equals_planner_file_AMEND_A1"] = True'),
]


def _compile_ok(code: str) -> bool:
    try:
        compile(code, "mutant", "exec")
        return True
    except SyntaxError:
        return False


def run_one_mutant(args: tuple) -> dict:
    name, old, new, src, tests, timeout = args
    if src.count(old) < 1:
        return dict(mutant=name, kind="code", caught=False, first_failing_test=None, returncode=None, note="anchor not found: invalid mutant")
    code = src.replace("ROOT = Path(__file__).resolve().parents[2]", f'ROOT = Path("{ROOT}")', 1).replace(old, new, 1)
    if not _compile_ok(code):
        return dict(mutant=name, kind="code", caught=False, first_failing_test=None, returncode=None, note="mutant does not compile: invalid mutant")
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "tools").mkdir()
        (Path(tmp) / "tools/__init__.py").write_text("")
        (Path(tmp) / "tools/s3dfit_ceil_indep.py").write_text(code)
        try:
            r = subprocess.run([sys.executable, "-m", "pytest", str(tests), "-q", "-x", "-p", "no:cacheprovider", "--rootdir", tmp, "--tb=no"], capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=tmp), cwd=tmp, timeout=timeout)
        except subprocess.TimeoutExpired:
            return dict(mutant=name, kind="code", caught=True, first_failing_test=None, returncode=-9, note="timeout (counted as caught: the test run did not pass)")
    fails = [ln for ln in r.stdout.splitlines() if ln.startswith("FAILED") or ln.startswith("ERROR")]
    return dict(mutant=name, kind="code", caught=bool(r.returncode != 0), first_failing_test=(fails[0].split("::")[1].split(" - ")[0] if fails and "::" in fails[0] else None), returncode=r.returncode, note="")


def data_mutants(log=print) -> list[dict]:
    """Deliberate defects in COPIES of the data the tool compares: each must be caught by the tool's own comparison (the committed files are untouched)."""
    cat = load_categories()
    rows, align, raw, pl = load_item_rows(), load_align(), load_extent(), load_placement()
    cells = all_cells(rows, cat)
    T = compute_tables(rows, cat, cells, align, raw, pl)
    com = {k: pd.read_csv(PATHS[k]) for k in ("q1", "q2", "by_category", "by_convexity", "align_summary", "extent_summary", "extent_paired", "extent_corr", "placement_summary", "picks_gap", "doc_extent", "doc_placement", "doc_placement_category")}
    res: list[dict] = []

    def rec(name, caught, detail=""):
        res.append(dict(mutant=name, kind="data", caught=bool(caught), first_failing_test=detail, returncode=None, note=""))

    def disagreements(mine, committed, keys, cols, part=1):
        led = Ledger()
        compare_frame(led, part, "t", mine, committed, keys, cols)
        return led.summary().get(part, dict(n_disagreements=0))["n_disagreements"]

    ends = [c for pair in END_COLUMNS.values() for c in pair]
    for name, key, q, col, delta in (("a wrong number (+0.01) in the score of a configuration in a copy of q1_tables.csv", "q1", "Q1", "score", 0.01), ("a wrong median (x1.001) in a copy of q2_tables.csv, chain's masks", "q2", "Q2", "median_v3b", None)):
        bad = com[key].copy()
        i = bad.index[(bad["masks"] == "sam")][5] if delta is None else bad.index[17]
        bad.loc[i, col] = bad.loc[i, col] * 1.001 if delta is None else bad.loc[i, col] + delta
        n = disagreements(T[q], bad, Q_KEYS, POINT_COLUMNS + ["kind"])
        rec(name, n >= 1, f"{n} disagreement(s)")
    bad = com["q2"].copy()
    bad.loc[bad.index[40], "lo_ip"] += 0.01
    n = disagreements(T["Q2"], bad, Q_KEYS, ends, 2)
    rec("a wrong interval end (+0.01) in a copy of q2_tables.csv", n >= 1, f"{n} disagreement(s)")
    bad = com["q1"].copy()
    bad.loc[bad.index[9], "kind"] = "S"
    n = disagreements(T["Q1"], bad, Q_KEYS, ["kind"])
    rec("a kind label changed in a copy of q1_tables.csv", n >= 1, f"{n} disagreement(s)")
    for name, key, keys, col, f in (("by_category.csv", "by_category", ["category"], "ape_SAM|V_close", 1.01), ("by_convexity.csv", "by_convexity", ["convex"], "iou_median", 1.01), ("align_summary.csv", "align_summary", ["level", "masks", "quantity"], "median", 1.01),
                                    ("extent_summary.csv", "extent_summary", ["capture", "masks", "rung", "sensor", "quantity"], "median_lo", 1.01), ("extent_paired.csv", "extent_paired", ["rung", "sensor", "quantity"], "median_diff", 1.01),
                                    ("extent_corr.csv", "extent_corr", EXTENT_GROUP + ["x", "y"], "p", 1.01), ("doc_extent.csv", "doc_extent", EXTENT_GROUP, "r_h", 1.01), ("doc_placement.csv", "doc_placement", ["placement", "masks", "sensor"], "median_tilt_deg", 1.01),
                                    ("doc_placement_category.csv", "doc_placement_category", ["category"], "median_yaw_deg", 1.01), ("picks_gap.csv", "picks_gap", ["prefix"], "median_max_az_gap_deg", 1.01)):
        bad = com[key].copy()
        i2 = bad.index[min(2, len(bad) - 1)]
        bad.loc[i2, col] = bad.loc[i2, col] * f
        n = disagreements(T[key], bad, keys, [col])
        rec(f"a wrong number (x1.01) planted in a copy of {name}", n >= 1, f"{n} disagreement(s)")
    ps, cps = T["placement_summary"].copy(), com["placement_summary"].copy()
    ps["category"], cps["category"] = ps["category"].fillna(""), cps["category"].fillna("")
    cps.loc[cps.index[7], "median"] *= 1.01
    n = disagreements(ps, cps, ["level", "placement", "masks", "sensor", "category", "quantity"], ["median"], 5)
    rec("a wrong number (x1.01) planted in a copy of placement_summary.csv", n >= 1, f"{n} disagreement(s)")
    # copies of the item rows
    scene = sorted(rows["scene"].unique())[20]
    c1 = com["q1"][(com["q1"]["masks"] == "gt") & (com["q1"]["rung"] == "B") & (com["q1"]["set"] == "all46") & (com["q1"]["pop"] == "all")]

    def primary_points(r, catmap=cat):
        ctx = q_table_context(build_cell(r, "gt", "B", catmap), "all46", "all", "Q1")
        f = q_points(ctx, Q1_ARMS).merge(q_ends(ctx, Q1_ARMS), on="config")
        f.insert(0, "config_key", f["config"])
        return f

    def n_bad(f, with_ends=False):
        c = c1.set_index("config")
        cols = POINT_COLUMNS + (ends if with_ends else [])
        return int(sum(abs(float(f.set_index("config").loc[a, col]) - float(c.loc[a, col])) > TOL_ABS for a in f["config"] for col in cols))

    r2 = rows.copy()
    sel = (r2["scene"] == scene) & (r2["masks"] == "gt") & (r2["rung"] == "B")
    r2.loc[sel, "sensor"] = r2.loc[sel, "sensor"].map({"ip": "v3b", "v3b": "ip"})
    rec("the sensor labels of one scene swapped in a copy of the item rows", n_bad(primary_points(r2)) >= 1)
    r3 = rows.copy()
    j = r3.index[(r3["arm"] == "TRUE|V_close") & (r3["masks"] == "gt") & (r3["rung"] == "B") & (r3["sensor"] == "ip") & (r3["scene"] == scene)][0]
    r3.loc[j, "volume_ml"] *= 1.05
    ide_csv, earlier_rows = pd.read_csv(PATHS["identities_csv"]), pd.read_csv(PATHS["earlier_rows"], dtype={"scene": str})

    def n_identity(r_):
        led_ = Ledger()
        reference_checks(led_, r_, earlier_rows, raw, ide_csv)
        return led_.summary()[1]["n_disagreements"]

    nt, ni = n_bad(primary_points(r3)), n_identity(r3)
    rec("a volume planted wrong (x1.05) in a copy of the item rows (TRUE|V_close, one item): table comparison or identity checks", nt >= 1 or ni >= 1,
        f"table comparison {nt} disagreement(s) (the medians and p90 of a table need not move for one item), identity checks against identities.csv {ni}")
    r3b = rows.copy()
    j2 = r3b.index[(r3b["arm"] == PLANE) & (r3b["masks"] == "gt") & (r3b["rung"] == "B") & (r3b["sensor"] == "ip") & (r3b["scene"] == scene)][0]
    r3b.loc[j2, "volume_ml"] *= 1.05
    nt2, ni2 = n_bad(primary_points(r3b)), n_identity(r3b)
    rec("a volume planted wrong (x1.05) in a copy of the item rows (plane|stock, one item): table comparison or identity checks", nt2 >= 1 or ni2 >= 1, f"table comparison {nt2} disagreement(s), identity checks {ni2}")
    cat2 = dict(cat)
    cat2[scene] = "apple" if cat[scene] != "apple" else "kiwi"
    rec("the category of one scene changed in a copy of the split file (the bootstrap clusters)", n_bad(primary_points(rows, cat2), with_ends=True) >= 1)
    r4 = rows.copy()
    r4.loc[r4["scene"] == scene, "category"] = "apple" if cat[scene] != "apple" else "kiwi"
    cells4 = all_cells(r4, cat)
    bad_cat = sum(1 for c in cells4.values() for a, b in zip(c["row_cat"], c["cat"]) if a != b)
    rec("the category column of one scene changed in a copy of the item rows (the row's category against the scene's)", bad_cat >= 1, f"{bad_cat} row cell(s) disagree with the scene's category")
    r5 = rows.copy()
    r5.loc[r5["scene"] == "s998000", "flagged"] = False
    cells5 = all_cells(r5, cat)
    bad_flag = sum(int((c["row_flag"] != c["flagged"]).sum()) for c in cells5.values())
    rec("a flagged scene unflagged in a copy of the item rows", bad_flag >= 1, f"{bad_flag} row cell(s) disagree with the registered list")
    r6 = rows.copy()
    r6.loc[r6["scene"] == scene, "true_vol_ml"] = 5.0
    rec("the true volume of one scene changed in a copy of the item rows", n_bad(primary_points(r6)) >= 1)
    # per-view rows
    a2 = align.copy()
    k = a2.index[(a2["masks"] == "gt") & (a2["scene"] == scene)][0]
    a2.loc[k, "vol_ratio"] *= 1.5
    led = Ledger()
    rebuild_check(led, rows, a2)
    rec("a per-view volume ratio changed in a copy of align_rows.csv", led.summary()[1]["n_disagreements"] >= 1, f"{led.summary()[1]['n_disagreements']} disagreement(s)")
    a3 = align.copy()
    a3.loc[a3["scene"] == scene, "iou"] = a3.loc[a3["scene"] == scene, "iou"].iloc[::-1].to_numpy()
    led = Ledger()
    rebuild_check(led, rows, a3)
    rec("the IoU values of one scene's views permuted in a copy of align_rows.csv (best view and medians)", led.summary()[1]["n_disagreements"] >= 1, f"{led.summary()[1]['n_disagreements']} disagreement(s)")
    # the doc
    N = Numbers(T)
    F = doc_facts(rows, align, raw, pd.read_csv(PATHS["identities_csv"]), json.loads(PATHS["gates"].read_text()), cat)
    text = PATHS["doc"].read_text()
    for name, old, new in (("a table cell changed in a copy of the doc (Table 1.2a)", "| TRUE/V_close | oracle | 7.0 [4.3, 11.9] |", "| TRUE/V_close | oracle | 7.1 [4.3, 11.9] |"),
                           ("an interval end changed in a copy of the doc (1.2 prose)", "scores 7.0 [4.3, 12.3] (signed medians 1.1 / -2.6)", "scores 7.0 [4.3, 12.4] (signed medians 1.1 / -2.6)"),
                           ("a table cell changed in a copy of the doc (Table 1.4a)", "| e0 | gt | ip | 46 | 1.03 |", "| e0 | gt | ip | 46 | 1.04 |"),
                           ("a number changed in a copy of the doc (1.5 item 2)", "falls from 67.6 to 22.6 degrees", "falls from 67.6 to 22.7 degrees"),
                           ("a structural number changed in a copy of the doc (46 -> 45 items in the intro)", "the primary context is GT masks, rung B, all 46 items, T0", "the primary context is GT masks, rung B, all 45 items, T0"),
                           ("a count changed in a copy of the doc (1101 -> 1102 meshes)", "aligned 1101 SAM 3D meshes", "aligned 1102 SAM 3D meshes")):
        bad = text.replace(old, new, 1)
        ok = bad != text and not pd.DataFrame(doc_check(N, F, bad)["records"])["ok"].all()
        rec(name, ok)
    a2text = text
    for name, old_, new_ in (("a number changed in a copy of amendment A2 item 1 (2.7 -> 2.8)", "2.7 [1.6, 6.0] for the best view", "2.8 [1.6, 6.0] for the best view"),
                             ("a number changed in a copy of amendment A2 item 4 (7.7 -> 7.6)", "V_tight is out (16.6 against 7.7)", "V_tight is out (16.6 against 7.6)")):
        bad = a2text.replace(old_, new_, 1)
        rec(name, bad != a2text and not pd.DataFrame(a2_check(N, bad))["ok"].all())
    # the committed check files
    ide = pd.read_csv(PATHS["identities_csv"])
    gates = json.loads(PATHS["gates"].read_text())
    ij, rc = json.loads(PATHS["identities_json"].read_text()), json.loads(PATHS["rows_checks"].read_text())

    def n_json(g_, i_, r_):
        led_ = Ledger()
        json_checks(led_, ide, F, g_, i_, r_)
        return led_.summary()[1]["n_disagreements"]

    assert n_json(gates, ij, rc) == 0
    ij2 = dict(ij)
    ij2["x_minus_fp_unseen_median"] = ij["x_minus_fp_unseen_median"] + 0.01
    rec("a changed median in a copy of identities.json", n_json(gates, ij2, rc) >= 1)
    g2 = json.loads(json.dumps(gates))
    g2["expected_cells"] = 275
    rec("a changed count in a copy of gates_ceil.json", n_json(g2, ij, rc) >= 1)
    g3 = json.loads(json.dumps(gates))
    g3["dirty_receipts"] = ["x"]
    rec("a dirty receipt listed in a copy of gates_ceil.json", n_json(g3, ij, rc) >= 1)
    rc2 = dict(rc)
    rc2["max_o_ext_rel_diff"] = rc["max_o_ext_rel_diff"] * 2
    rec("a changed relative difference in a copy of rows_checks.json", n_json(gates, ij, rc2) >= 1)
    ide2 = ide.copy()
    ide2.loc[ide2.index[4], "surv_diff"] = 0.5
    led_ = Ledger()
    json_checks(led_, ide2, F, gates, ij, rc)
    rec("a survivor-volume difference of 0.5 mL planted in a copy of identities.csv (its maximum against identities.json)", led_.summary()[1]["n_disagreements"] >= 1)
    # the order of events: the list of events with the declaration and the reading swapped must fail the chain check
    saved = list(EVENTS)
    try:
        EVENTS[:] = [("declaration", "f3bff7bd"), ("reading", "3a0cc31d")] + saved[2:]
        try:
            g = git_facts()
            rec("the declaration and the reading swapped in the list of events", g["checks"]["times_strictly_increasing_chain"] is False, "times_strictly_increasing_chain is False")
        except (ValueError, RuntimeError) as exc:                           # the later checks cannot even read the blocks of the swapped commits: the tool refuses
            ev = {n: commit_row(h) for n, h in EVENTS}
            chain = [("declaration", "reading"), ("reading", "rows"), ("rows", "tables"), ("tables", "amendment_A1"), ("amendment_A1", "section_1")]
            rec("the declaration and the reading swapped in the list of events", not all(ev[x]["epoch"] < ev[y]["epoch"] for x, y in chain), f"git_facts raised {type(exc).__name__}; the time chain of the swapped list is not increasing")
    finally:
        EVENTS[:] = saved
    return res


def run_tests_summary(out: Path = OUT_DIR) -> dict:
    """Run this tool's test file once (all tests, no -x) and write the count to tests_summary.json."""
    t0 = time.time()
    r = subprocess.run([sys.executable, "-m", "pytest", str(ROOT / "pipeline/tests/test_s3dfit_ceil_indep.py"), "-q", "-p", "no:cacheprovider", "--tb=short"], capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=str(ROOT / "pipeline")), cwd=ROOT)
    last = [ln for ln in r.stdout.splitlines() if " passed" in ln or " failed" in ln]
    summ = dict(summary=last[-1].strip() if last else r.stdout[-200:], returncode=r.returncode, seconds=round(time.time() - t0, 1))
    jdump(summ, out / "tests_summary.json")
    return summ


def mutation_check(out: Path = OUT_DIR, tests: Path | None = None, only: list[str] | None = None, procs: int = 5, log=print) -> dict:
    """Run this tool's test file against copies of the tool with one deliberate defect each (a copy in a temporary package; the committed files are untouched), then run the data defects
    through the tool's own comparisons."""
    from concurrent.futures import ThreadPoolExecutor
    tests = tests or ROOT / "pipeline/tests/test_s3dfit_ceil_indep.py"
    src = Path(__file__).read_text()
    todo = [(n, o, nw, src, tests, 1500) for (n, o, nw) in MUTANTS if not only or n in only]
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=procs) as ex:
        res = list(ex.map(run_one_mutant, todo))
    log(f"  code mutants done in {time.time() - t0:.0f} s: {sum(x['caught'] for x in res)} of {len(res)} caught")
    if not only:
        jdump(dict(note="code mutants only (the data mutants follow)", mutants=len(res), caught=int(sum(x["caught"] for x in res)), survived=[x["mutant"] for x in res if not x["caught"]], detail=res), out / "mutation_check_code_partial.json")
        res += data_mutants(log)
    summ = dict(mutants=len(res), caught=int(sum(x["caught"] for x in res)), code_mutants=int(sum(x["kind"] == "code" for x in res)), code_caught=int(sum(x["kind"] == "code" and x["caught"] for x in res)),
                data_mutants=int(sum(x["kind"] == "data" for x in res)), data_caught=int(sum(x["kind"] == "data" and x["caught"] for x in res)), survived=[x["mutant"] for x in res if not x["caught"]], detail=res)
    if not only:
        jdump(summ, out / "mutation_check.json")
    return summ


if __name__ == "__main__":
    sys.exit(main())
