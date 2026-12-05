"""Tests of pipeline/eval/voldial_test.py, the scorer of the one TEST event of amendment A7 of docs/VOL_DIAL.md, on SYNTHETIC item rows and a synthetic copy of results/voldial/frozen.json.

Every expected value comes from an INDEPENDENT ORACLE written in this file (plain numpy / pandas; nothing from eval.voldial_r2b: log_blend, FMatrix, nothing from eval.voldial_stats: Boot, nor percentile_reps):
the blends by their formula, APE / signed error / median / p90 (numpy percentile, linear) / mean / score (the larger of the two sensors' medians), the loss rule, the populations, G1 / G2, the paired differences and the
category-cluster bootstrap by brute force (draws = default_rng(seed).integers(0, C, size=(B, C)) over the sorted unique labels; a replicate = the rows of every drawn label, repeated by its multiplicity; interval = numpy
percentiles 2.5 / 97.5).  Hand-computed literals (the HAND rows, the formula table) check the oracle itself.

The module under test is loaded from the file in the environment variable VOLDIAL_TEST_SRC (default: pipeline/eval/voldial_test.py next to these tests) and registered as `eval.voldial_test` BEFORE
tools.voldial_test_run is imported, so that both see the same, possibly mutated, module (pipeline/tools/voldial_test_mutants.py runs this file against mutated copies of the module).
"""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import math
import os
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

_HERE = Path(__file__).resolve().parent
REPO = _HERE.parents[1]
for _p in (REPO / "pipeline", REPO):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
SRC = Path(os.environ.get("VOLDIAL_TEST_SRC") or (REPO / "pipeline" / "eval" / "voldial_test.py"))

import eval as _eval_pkg                                                                   # noqa: E402  (the package pipeline/eval)


def _load_module_under_test(src: Path):
    spec = importlib.util.spec_from_file_location("eval.voldial_test", str(src))
    mod = importlib.util.module_from_spec(spec)
    sys.modules["eval.voldial_test"] = mod
    spec.loader.exec_module(mod)
    _eval_pkg.voldial_test = mod
    return mod


VT = _load_module_under_test(SRC)
from eval import voldial_score as VS                                                       # noqa: E402  (the TEST gate: the module's input rules, not an oracle)
from tools import voldial_test_run as RUN                                                  # noqa: E402

if RUN.VT is not VT:                                                                       # the command line was imported (with the unmutated module) before this file was collected: bind it to ours
    RUN = importlib.reload(RUN)

FROZEN_SRC = REPO / "results" / "voldial" / "frozen.json"
GT_ITEMS = REPO / "results" / "voldial" / "round2b" / "r2b_items.csv"
SAM_ITEMS = REPO / "results" / "voldial" / "round2b" / "r2b_sam_items.csv"
SENSORS = ("ip", "v3b")
CAPTURES = ("T0", "T2", "T6")
ARMS_T0 = ["C1", "C2", "C3", "C4", "C5", "R0", "R1"]
ARMS_T26 = ["R0", "RO_plane", "RO_BL075"]
F7COLS = ["h_on_carve_d8m8_ml", "h_only_d2m1_ml"]
VOL_COLS = ["v_stock", "v_plane", "v_carve"] + F7COLS
TOL = 1e-9
B_SYN, SEED_SYN = 1000, 424242                                                              # the synthetic frozen file: other than the committed B = 10 000 and seed 20261206 (a constant in the module shows)


# ============================================================================================================================ the frozen file
def frozen_json(mod=None, B: int = B_SYN, seed: int = SEED_SYN) -> dict:
    """A copy of the committed frozen file with a small B and another seed (and `mod(j)` applied)."""
    j = json.loads(FROZEN_SRC.read_text())
    j["endpoints"]["intervals"]["B"] = B
    j["endpoints"]["intervals"]["seed"] = seed
    if mod is not None:
        mod(j)
    return j


def write_frozen(dirpath: Path, mod=None, name: str = "frozen.json", **kw) -> Path:
    p = Path(dirpath) / name
    p.write_text(json.dumps(frozen_json(mod, **kw)))
    return p


def restrict_gt_b(j: dict) -> None:
    """Only the mask source gt at rung B: three captures x two populations = six contexts (keeps the modified-file tests fast)."""
    j["mask_sources"] = {"gt": {"rungs": ["B"], "primary_rung": "B", "note": "restricted by the test"}}


def split_table_of(rows: pd.DataFrame) -> pd.DataFrame:
    """A split table (like results/voldial/easy_split_v2.tsv: category, object, scene_id, split) that is consistent with the rows: every scene with its category and split."""
    t = rows[["scene", "category", "split"]].drop_duplicates()
    assert not t["scene"].duplicated().any()
    return pd.DataFrame({"category": t["category"].to_numpy(), "object": ("obj_" + t["scene"]).to_numpy(), "scene_id": t["scene"].to_numpy(), "split": t["split"].to_numpy()})


def restrict_rungs_b(j: dict) -> None:
    """Both mask sources at rung B only (the statements need nothing else)."""
    j["mask_sources"] = {"gt": {"rungs": ["B"], "primary_rung": "B"}, "sam": {"rungs": ["B"]}}


# ============================================================================================================================ synthetic rows
def _lcg(seed: int):
    """Deterministic uniform numbers on [-1, 1) (a plain integer LCG: no dependence on numpy's random streams)."""
    x = seed
    while True:
        x = (1103515245 * x + 12345) % 2147483648
        yield x / 2147483648.0 * 2.0 - 1.0


ITEMS = (("tomato", (150.0, 120.0, 95.0)), ("avocado", (200.0, 160.0)), ("bagel", (250.0, 18.0)), ("egg", (55.0, 20.0, 45.0)),
         ("lychee", (8.0, 12.0)), ("shrimp", (10.0, 19.5)), ("cabbage", (900.0, 750.0, 1100.0)), ("baked potato", (300.0, 350.0)))           # 19 items in 8 categories (not in alphabetical order)
COMBOS = (("gt", "B"), ("gt", "P"), ("gt", "NP"), ("sam", "B"))
# relative error of every volume column: bias + spread * u (u uniform in [-1, 1)) + CAT_SPREAD * u_category, by sensor
BIAS = {"v_stock": {"ip": (-0.06, 0.14), "v3b": (0.015, 0.07)}, "v_plane": {"ip": (0.03, 0.05), "v3b": (0.05, 0.06)}, "v_carve": {"ip": (-0.04, 0.08), "v3b": (-0.02, 0.12)},
        "h_on_carve_d8m8_ml": {"ip": (-0.01, 0.06), "v3b": (-0.01, 0.05)}, "h_only_d2m1_ml": {"ip": (0.04, 0.05), "v3b": (0.01, 0.10)}}
CAT_SPREAD = 0.04
STOCK_SCALE = {"gt": 1.0, "sam": 2.5}                                                      # the stock volumes are much worse under the SAM masks


def _sel(df: pd.DataFrame, cat=None, vol=None, sensor=None, capture=None, masks=None, rung=None) -> np.ndarray:
    m = np.ones(len(df), bool)
    for col, val in (("category", cat), ("true_vol_ml", vol), ("sensor", sensor), ("capture", capture), ("masks", masks), ("rung", rung)):
        if val is not None:
            m &= (df[col] == val).to_numpy()
    assert m.any(), (cat, vol, sensor, capture, masks, rung)
    return m


def big_rows() -> pd.DataFrame:
    """19 items x 2 sensors x 3 captures x 4 (mask source, rung) of split TEST with planted special rows (see the comments), plus rows that must be ignored (split DEV, another knob set)."""
    gen = _lcg(20261206)
    cat_eff = {(cat, col): next(gen) for cat, _ in ITEMS for col in VOL_COLS}
    rows, k = [], -1
    for cat, vols in ITEMS:
        for vol in vols:
            k += 1
            second_egg = (cat, vol) == ("egg", 45.0)                                          # two items in one scene: n_items differs from n_scenes
            for cap in CAPTURES:
                for sensor in SENSORS:
                    for masks, rung in COMBOS:
                        r = {"split": "TEST", "scene": f"syn{k - int(second_egg):03d}", "capture": cap, "sensor": sensor, "rung": rung, "masks": masks, "knob": "stock", "item_id": 2 if second_egg else 1,
                             "gt_id": 2 if second_egg else 1, "true_vol_ml": vol, "n_gt": 1, "scored": True, "category": cat,
                             "name": "food" if (masks == "sam" and k % 3 == 0) else cat}                  # the chain names some SAM-mask items "food": the category is the scene's, never the name
                        for col in VOL_COLS:
                            bias, spread = BIAS[col][sensor]
                            sc = STOCK_SCALE[masks] if col == "v_stock" else 1.0
                            r[col] = vol * (1.0 + sc * (bias + spread * next(gen) + CAT_SPREAD * cat_eff[(cat, col)]))
                        rows.append(r)
    df = pd.DataFrame(rows)
    T0B = dict(capture="T0", masks="gt", rung="B")
    # volumes below the floor, missing carve / plane volumes (replaced by the stock volume)
    df.loc[_sel(df, "egg", 20.0, "ip", **T0B), "v_carve"] = 0.5                              # carve below 1 mL on the item of exactly 20 mL (in ge20)
    df.loc[_sel(df, "lychee", 8.0, "ip", **T0B), "v_carve"] = 0.4                            # carve below 1 mL on a small item
    df.loc[_sel(df, "shrimp", 10.0, "v3b", **T0B), "v_plane"] = 0.6                          # plane below 1 mL
    df.loc[_sel(df, "cabbage", 750.0, "v3b", **T0B), "v_carve"] = np.nan                     # missing carve
    df.loc[_sel(df, "bagel", 250.0, "ip", **T0B), "v_plane"] = np.nan                        # missing plane
    df.loc[_sel(df, "tomato", 120.0, "ip", "T2", "gt", "B"), "v_carve"] = np.nan             # missing carve at T2 (used by the read-out RO_BL075 only)
    df.loc[_sel(df, "avocado", 160.0, "v3b", "T6", "gt", "B"), "v_plane"] = np.nan           # missing plane at T6 (two rows: the count is of rows, not of events)
    df.loc[_sel(df, "tomato", 120.0, "ip", "T6", "gt", "B"), "v_plane"] = np.nan
    # F7 volumes: missing at T2 and T6 (no arm of those captures needs them) and where the loss rule must act
    df.loc[df["capture"] != "T0", F7COLS] = np.nan
    df.loc[(df["capture"] == "T0") & (df["masks"] == "gt") & (df["rung"] == "NP"), F7COLS] = np.nan                        # a context emptied by the loss rule
    df.loc[_sel(df, "tomato", 150.0, "ip", **T0B), "h_on_carve_d8m8_ml"] = np.nan            # the column of C4 only
    df.loc[_sel(df, "egg", 45.0, "v3b", **T0B), "h_only_d2m1_ml"] = np.nan                   # the column of C5 only
    df.loc[_sel(df, "lychee", 12.0, "ip", **T0B), F7COLS] = np.nan                           # both columns, small item (acts on "all" only)
    df.loc[_sel(df, "cabbage", 900.0, "ip", "T0", "sam", "B"), "h_on_carve_d8m8_ml"] = np.nan
    # rows that are not in the population
    df.loc[(df["category"] == "lychee") & (df["sensor"] == "v3b"), "scored"] = False                    # a category without any scored item under one sensor
    df.loc[_sel(df, "tomato", 95.0, "ip", "T6", "gt", "P"), "scored"] = False
    df.loc[_sel(df, "tomato", 95.0, "ip", "T6", "gt", "P"), "v_stock"] = 1e6
    df.loc[_sel(df, "avocado", 160.0, "ip", **T0B), "n_gt"] = 2                                          # not a single-owner item
    df.loc[_sel(df, "avocado", 160.0, "ip", **T0B), "v_stock"] = 1e6
    df.loc[_sel(df, "cabbage", 1100.0, "v3b", "T6", "gt", "B"), "v_stock"] = np.nan                    # no finite stock volume
    df.loc[_sel(df, "bagel", 18.0, "ip", "T6", "gt", "NP"), "true_vol_ml"] = 0.0                       # no truth
    # contexts without rows
    df = df[~((df["masks"] == "sam") & (df["capture"] == "T6"))]                                       # (sam, B, T6): no row at all
    df = df[~((df["masks"] == "gt") & (df["rung"] == "P") & (df["capture"] == "T2") & (df["true_vol_ml"] >= 20.0))]       # (gt, P, T2): rows for "all", none for "ge20"
    # rows that must be ignored: another split, another knob set (duplicate keys would raise)
    t0 = df[(df["capture"] == "T0") & (df["rung"] == "B") & (df["masks"] == "gt")]
    dev = t0.head(12).copy()
    dev["split"] = "DEV"
    dev["scene"] = "dev_" + dev["scene"]
    dev[VOL_COLS] = dev[VOL_COLS] * 1000.0
    knob = t0.tail(8).copy()
    knob["knob"] = "d4m3"
    knob[VOL_COLS] = 1e6
    return pd.concat([df, dev, knob], ignore_index=True)


# the HAND rows: T0 / gt / B, split TEST, 4 categories x 2 items x 2 sensors, every true volume 100 mL: the volume of R0 (v_stock), R1 (v_carve) and C2 (v_plane) is 100 + the signed error (%) below
HAND_ITEMS = (("A", 1), ("A", 2), ("B", 1), ("B", 2), ("C", 1), ("C", 2), ("D", 1), ("D", 2))
HAND_ERR = {"v_stock": {"ip": (-4, 6, -10, 10, 12, -20, 30, 50), "v3b": (-2, 2, 4, -6, 8, -8, 10, 16)},
            "v_carve": {"ip": (20, 20, 20, 20, 30, 30, 50, 50), "v3b": (15, -15, 15.5, -15.5, 12, -12, 20, -20)},
            "v_plane": {"ip": (2, 2, 2, 2, 2, 2, 2, 2), "v3b": (14, -30, -10, 6, 40, -12, -20, 20)}}


def hand_rows() -> pd.DataFrame:
    rows = []
    for sensor in SENSORS:
        for i, (cat, n) in enumerate(HAND_ITEMS):
            r = {"split": "TEST", "scene": f"hand_{cat}{n}", "capture": "T0", "sensor": sensor, "rung": "B", "masks": "gt", "knob": "stock", "item_id": 1, "gt_id": 1, "true_vol_ml": 100.0, "n_gt": 1,
                 "scored": True, "category": cat, "name": cat, "h_on_carve_d8m8_ml": 100.0, "h_only_d2m1_ml": 100.0}
            for col in HAND_ERR:
                r[col] = 100.0 + HAND_ERR[col][sensor][i]
            rows.append(r)
    return pd.DataFrame(rows)


# ============================================================================================================================ the oracle
def close(a, b, tol: float = TOL) -> bool:
    if a is None or b is None:
        return a is None and b is None
    a, b = float(a), float(b)
    if math.isnan(a) or math.isnan(b):
        return math.isnan(a) and math.isnan(b)
    return abs(a - b) <= tol * max(1.0, abs(b))


def assert_close(a, b, what: str = "", tol: float = TOL) -> None:
    assert close(a, b, tol), f"{what}: {a!r} != {b!r}"


def o_blend(a, b, w: float) -> np.ndarray:
    """exp(w ln max(a, 1) + (1 - w) ln max(b, 1)); w = 1 returns a unfloored (the frozen file's formula text).  w = 0 is not used by any arm or modification of these tests."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    if w >= 1.0:
        return a.copy()
    return np.exp(w * np.log(np.maximum(a, 1.0)) + (1.0 - w) * np.log(np.maximum(b, 1.0)))


def o_term(df: pd.DataFrame, t: dict) -> np.ndarray:
    v = pd.to_numeric(df[t["column"]], errors="coerce").to_numpy(float)
    fb = t.get("fallback")
    if fb:
        v = np.where(np.isfinite(v), v, pd.to_numeric(df[fb], errors="coerce").to_numpy(float))
    return v


def o_terms(arm: dict) -> list:
    e = arm["estimator"]
    return [e] if e["kind"] == "plain" else [e["a"], e["b"]]


def o_arm_volume(df: pd.DataFrame, arm: dict) -> np.ndarray:
    e = arm["estimator"]
    if e["kind"] == "plain":
        return o_term(df, e)
    return o_blend(o_term(df, e["a"]), o_term(df, e["b"]), float(e["w_a"]))


def o_population(rows: pd.DataFrame, split: str):
    """Rows of the split that are scored, single-owner, with a finite stock volume and a positive truth (A7: eval.voldial_score.prepare), and the counts."""
    d = rows[rows["split"] == split]
    ok = d["scored"].astype(bool) & (d["n_gt"] == 1) & np.isfinite(d["v_stock"].astype(float)) & (d["true_vol_ml"].astype(float) > 0)
    return d[ok], {"rows_split": int(len(d)), "rows_all": int(len(rows)), "rows_unscored_or_dropped": int((~ok).sum())}


class OCtx:
    """The oracle's matrix of one context (capture x rung x mask source x population): surviving rows, the volume and the errors of every arm, the counts."""

    def __init__(self, rows, frozen, split, masks, rung, capture, pop):
        d, _ = o_population(rows, split)
        g = d[(d["capture"] == capture) & (d["rung"] == rung) & (d["masks"] == masks) & (d["knob"] == "stock")]
        thr = frozen["populations"][pop]["min_true_vol_ml"]
        if thr is not None:
            g = g[g["true_vol_ml"].astype(float) >= float(thr)]
        self.arms = {aid: a for aid, a in frozen["arms"].items() if capture in a["captures"]}
        need = sorted({a["f7"]["column"] for a in self.arms.values() if a.get("f7")})
        keep = np.ones(len(g), bool)
        for col in need:
            keep &= np.isfinite(pd.to_numeric(g[col], errors="coerce").to_numpy(float))
        self.n_before, self.n_dropped = int(len(g)), int((~keep).sum())
        g = g[keep].reset_index(drop=True)
        self.n = int(len(g))
        if not self.n:
            return
        self.meta = g
        self.t = g["true_vol_ml"].to_numpy(float)
        self.sensor = g["sensor"].astype(str).to_numpy()
        self.cat = g["category"].astype(str).to_numpy()
        self.scene = g["scene"].astype(str).to_numpy()
        self.sensors = [s for s in SENSORS if (self.sensor == s).any()]
        self.V = {aid: o_arm_volume(g, a) for aid, a in self.arms.items()}
        self.ape = {aid: 100.0 * np.abs(v - self.t) / self.t for aid, v in self.V.items()}
        self.sg = {aid: 100.0 * (v - self.t) / self.t for aid, v in self.V.items()}
        self.n_items = int(len(g[["scene", "gt_id"]].drop_duplicates()))
        self.n_scenes = int(g["scene"].nunique())
        self.n_categories = int(g["category"].nunique())
        self.imputed = {}                                                                     # one count per (arm, term) that falls back, times the rows: the module counts every use
        for a in self.arms.values():
            for t in o_terms(a):
                fb = t.get("fallback")
                if fb:
                    nbad = int((~np.isfinite(pd.to_numeric(g[t["column"]], errors="coerce").to_numpy(float))).sum())
                    if nbad:
                        k = f"imputed_with_{fb}:{t['column']}"
                        self.imputed[k] = self.imputed.get(k, 0) + nbad

    def point(self, aid: str, s: str) -> dict:
        m = self.sensor == s
        a, g = self.ape[aid][m], self.sg[aid][m]
        return {"n": int(m.sum()), "median_ape": float(np.median(a)), "signed_median": float(np.median(g)), "p90_ape": float(np.percentile(a, 90)), "mean_ape": float(np.mean(a)),
                "n_scenes": int(len(set(self.scene[m]))), "n_categories": int(len(set(self.cat[m])))}

    def score(self, aid: str) -> float:
        return max(float(np.median(self.ape[aid][self.sensor == s])) for s in self.sensors)

    def g1(self, aid: str, lim: float) -> bool:
        return all(abs(float(np.median(self.sg[aid][self.sensor == s]))) <= lim for s in self.sensors)

    def g2(self, aid: str, lo: float, hi: float, ref: str = "R0"):
        if ref not in self.arms:
            return None
        n = 0
        for s in self.sensors:
            for c in sorted(set(self.cat[self.sensor == s])):
                m = (self.sensor == s) & (self.cat == c)
                if np.median(self.ape[ref][m]) < lo and np.median(self.ape[aid][m]) > hi:
                    n += 1
        return n


STAT_FN = {"median_ape": lambda a, g: np.median(a), "signed_median": lambda a, g: np.median(g), "p90_ape": lambda a, g: np.percentile(a, 90), "mean_ape": lambda a, g: np.mean(a)}


class NaiveBoot:
    """The category-cluster bootstrap by brute force."""

    def __init__(self, labels, B: int, seed: int):
        self.cats = sorted({str(x) for x in labels})
        C = len(self.cats)
        self.B = int(B)
        self.draws = np.random.default_rng(int(seed)).integers(0, C, size=(self.B, C))

    def resamples(self, labels) -> list:
        """For every replicate the row indices (into `labels`) of the pooled resampled sample: the rows of each drawn label, repeated by its multiplicity."""
        labels = np.asarray([str(x) for x in labels])
        rows_of = [np.flatnonzero(labels == c) for c in self.cats]
        return [np.concatenate([rows_of[k] for k in draw]) for draw in self.draws]


def o_reps(resamples, fn, *arrays) -> np.ndarray:
    return np.array([fn(*(a[idx] for a in arrays)) if len(idx) else np.nan for idx in resamples])


def o_interval(reps) -> tuple:
    r = np.asarray(reps, float)
    r = r[np.isfinite(r)]
    if len(r) < 10:
        return (float("nan"), float("nan"))
    lo, hi = np.percentile(r, [2.5, 97.5])
    return (float(lo), float(hi))


class OIntervals:
    """Naive replicates of one context: the draws over the categories of the whole context, shared by every arm, sensor and statistic; `labels` = the cluster label of every row (default: the category)."""

    def __init__(self, ctx: OCtx, B: int, seed: int, labels=None):
        labels = ctx.cat if labels is None else np.asarray(labels)
        self.ctx = ctx
        self.nb = NaiveBoot(labels, B, seed)
        self.rs = {s: self.nb.resamples(labels[ctx.sensor == s]) for s in ctx.sensors}
        self._rep = {}

    def rep(self, aid: str, s: str, stat: str) -> np.ndarray:
        if (aid, s, stat) not in self._rep:
            m = self.ctx.sensor == s
            self._rep[(aid, s, stat)] = o_reps(self.rs[s], STAT_FN[stat], self.ctx.ape[aid][m], self.ctx.sg[aid][m])
        return self._rep[(aid, s, stat)]

    def score_rep(self, aid: str) -> np.ndarray:
        return np.max(np.stack([self.rep(aid, s, "median_ape") for s in self.ctx.sensors]), axis=0)

    def interval(self, aid: str, s: str, stat: str) -> tuple:
        return o_interval(self.rep(aid, s, stat))

    def score_interval(self, aid: str) -> tuple:
        return o_interval(self.score_rep(aid))

    def diff_interval(self, a: str, b: str) -> tuple:
        return o_interval(self.score_rep(a) - self.score_rep(b))

    def sensor_diff_interval(self, a: str, b: str, s: str) -> tuple:
        return o_interval(self.rep(a, s, "median_ape") - self.rep(b, s, "median_ape"))


def o_verdict_a(score: float, hi: float, signed: dict, spec: dict) -> str:
    met = score <= spec["median_max_pct"] and all(abs(v) <= spec["signed_median_abs_max_pct"] for v in signed.values())
    if not met:
        return "not met"
    return "met with confidence" if hi <= spec["median_max_pct"] else "met"


def o_verdict_b(lo: float, hi: float) -> str:
    return "holds" if hi < 0 else ("worse" if lo > 0 else "includes0")


def o_verdict_c(lo: float, hi: float) -> str:
    return "C1" if hi < 0 else ("C2" if lo > 0 else "none")


B_TEXT = {"holds": "holds:", "worse": "does not hold: the interval excludes 0 on the worsening side", "includes0": "does not hold: the interval includes 0"}
C_TEXT = {"C1": "C1 is better than C2", "C2": "C2 is better than C1", "none": "no statement"}


# ============================================================================================================================ fixtures and the whole-result check
@pytest.fixture(scope="module")
def frozen_path(tmp_path_factory) -> Path:
    return write_frozen(tmp_path_factory.mktemp("frozen"))


@pytest.fixture(scope="module")
def frozen(frozen_path) -> dict:
    return VT.load_frozen(frozen_path)


@pytest.fixture(scope="module")
def big() -> pd.DataFrame:
    return big_rows()


@pytest.fixture(scope="module")
def res(big, frozen) -> dict:
    return VT.score_items(big, frozen, "TEST")


@pytest.fixture(scope="module")
def hand() -> pd.DataFrame:
    return hand_rows()


@pytest.fixture(scope="module")
def hand_res(hand, frozen) -> dict:
    return VT.score_items(hand, frozen, "TEST")


def arm_of(res: dict, masks: str, rung: str, capture: str, pop: str, arm: str) -> dict:
    for r in res["arms"]:
        if (r["masks"], r["rung"], r["capture"], r["pop"], r["arm"]) == (masks, rung, capture, pop, arm):
            return r
    raise KeyError((masks, rung, capture, pop, arm))


def keys_of(frozen: dict, pops=None) -> list:
    pops = list(frozen["populations"]) if pops is None else list(pops)
    return [(m, rg, cp, pp) for m, ms in frozen["mask_sources"].items() for rg in ms["rungs"] for cp in CAPTURES for pp in pops]


def check_result(res: dict, rows: pd.DataFrame, frozen: dict, split: str, pops=None, intervals=None) -> None:
    """The whole result of score_items against the oracle: contexts (also the empty ones), counts, the volume and the errors of every item, every statistic of every arm and sensor, the score, G1, G2, the paired
    comparisons.  `intervals` = {context key: list of arms (None = every arm)}: for those contexts the interval ends are compared with the naive bootstrap too."""
    iv = frozen["endpoints"]["intervals"]
    B, seed = int(iv["B"]), int(iv["seed"])
    intervals = intervals or {}
    keys = keys_of(frozen, pops)
    assert (res["split"], res["B"], res["seed"]) == (split, B, seed)
    assert res["counts"] == o_population(rows, split)[1]
    assert [(c["masks"], c["rung"], c["capture"], c["pop"]) for c in res["contexts"]] == keys
    ctxs = dict(zip(keys, res["contexts"]))
    arms_ix = {(r["masks"], r["rung"], r["capture"], r["pop"], r["arm"]): r for r in res["arms"]}
    cmp_ix = {(r["masks"], r["rung"], r["capture"], r["pop"], r["name"]): r for r in res["comparisons"]}
    items_ix = {}
    for r in res["per_item"]:
        items_ix.setdefault((r["masks"], r["rung"], r["capture"], r["pop"]), {})[(r["sensor"], r["scene"], r["gt_id"])] = r
    g1lim = float(frozen["guards"]["G1"]["signed_median_abs_max_pct"])
    g2lo, g2hi = float(frozen["guards"]["G2"]["below_pct"]), float(frozen["guards"]["G2"]["above_pct"])
    n_arms = n_cmp = n_items = 0
    for key in keys:
        masks, rung, capture, pop = key
        o = OCtx(rows, frozen, split, masks, rung, capture, pop)
        c = ctxs[key]
        if not o.n:                                                                           # nothing but the marker for an empty context
            assert c == {"masks": masks, "rung": rung, "capture": capture, "pop": pop, "n_rows": 0}, key
            assert key not in items_ix and not [k for k in arms_ix if k[:4] == key] and not [k for k in cmp_ix if k[:4] == key], key
            continue
        assert (c["n_rows"], c["n_rows_before"], c["n_dropped_missing_f7"], c["n_items"], c["n_scenes"], c["n_categories"]) == (o.n, o.n_before, o.n_dropped, o.n_items, o.n_scenes, o.n_categories), key
        assert (c["masks"], c["rung"], c["capture"], c["pop"], c["arms"], c["counts"]) == (masks, rung, capture, pop, list(o.arms), o.imputed), key
        got = items_ix[key]
        assert len(got) == o.n, key
        for i in range(o.n):
            m = o.meta.iloc[i]
            e = got[(m["sensor"], m["scene"], int(m["gt_id"]))]
            assert e["category"] == o.cat[i] and close(e["true_vol_ml"], o.t[i]), (key, i)
            for aid in o.arms:
                assert_close(e[f"v_{aid}"], o.V[aid][i], f"{key} {i} v_{aid}")
                assert_close(e[f"ape_{aid}"], o.ape[aid][i], f"{key} {i} ape_{aid}")
                assert_close(e[f"sg_{aid}"], o.sg[aid][i], f"{key} {i} sg_{aid}")
        n_items += o.n
        oi = OIntervals(o, B, seed) if key in intervals else None
        ivl = list(o.arms) if (oi and intervals[key] is None) else (intervals.get(key) or [])
        for aid in o.arms:
            r = arms_ix[key + (aid,)]
            n_arms += 1
            a = frozen["arms"][aid]
            assert (r["label"], r["role"], r["n_items"]) == (a["label"], a["role"], o.n_items), (key, aid)
            assert sorted(r["per_sensor"]) == sorted(o.sensors)
            for s in o.sensors:
                for k, v in o.point(aid, s).items():
                    assert_close(r["per_sensor"][s][k], v, f"{key} {aid} {s} {k}")
                if aid in ivl:
                    for stat in STAT_FN:
                        lo, hi = oi.interval(aid, s, stat)
                        assert_close(r["per_sensor"][s][f"{stat}_lo"], lo, f"{key} {aid} {s} {stat}_lo")
                        assert_close(r["per_sensor"][s][f"{stat}_hi"], hi, f"{key} {aid} {s} {stat}_hi")
            assert_close(r["score"], o.score(aid), f"{key} {aid} score")
            if aid in ivl:
                lo, hi = oi.score_interval(aid)
                assert_close(r["score_lo"], lo, f"{key} {aid} score_lo")
                assert_close(r["score_hi"], hi, f"{key} {aid} score_hi")
            assert r["g1"] == o.g1(aid, g1lim), (key, aid)
            assert r["g2_violations"] == o.g2(aid, g2lo, g2hi), (key, aid)
        for cm in frozen["comparisons"]:
            if cm["capture"] != capture or cm["a"] not in o.arms or cm["b"] not in o.arms:
                continue
            n_cmp += 1
            r = cmp_ix[key + (cm["name"],)]
            assert (r["a"], r["b"], r["primary"]) == (cm["a"], cm["b"], bool(cm.get("primary"))), (key, cm["name"])
            assert_close(r["diff"], o.score(cm["a"]) - o.score(cm["b"]), f"{key} {cm['name']} diff")
            for s in o.sensors:
                assert_close(r["per_sensor"][s]["diff"], o.point(cm["a"], s)["median_ape"] - o.point(cm["b"], s)["median_ape"], f"{key} {cm['name']} {s} diff")
            if oi and (cm["a"] in ivl and cm["b"] in ivl):
                lo, hi = oi.diff_interval(cm["a"], cm["b"])
                assert_close(r["lo"], lo, f"{key} {cm['name']} lo")
                assert_close(r["hi"], hi, f"{key} {cm['name']} hi")
                for s in o.sensors:
                    lo, hi = oi.sensor_diff_interval(cm["a"], cm["b"], s)
                    assert_close(r["per_sensor"][s]["lo"], lo, f"{key} {cm['name']} {s} lo")
                    assert_close(r["per_sensor"][s]["hi"], hi, f"{key} {cm['name']} {s} hi")
    assert (len(res["arms"]), len(res["comparisons"]), len(res["per_item"])) == (n_arms, n_cmp, n_items)


def check_statements(res: dict, rows: pd.DataFrame, frozen: dict, split: str) -> list:
    """The statements (a), (b), (c) of the result against the oracle's (score, upper end, signed medians, difference, interval, verdict); returns the list of verdict classes."""
    iv = frozen["endpoints"]["intervals"]
    B, seed = int(iv["B"]), int(iv["seed"])
    st = frozen["statements"]
    exp, classes = [], []
    a = st["a"]
    for masks, label in a["mask_sources"].items():
        for pop in a["populations"]:
            o = OCtx(rows, frozen, split, masks, a["rung"], a["capture"], pop)
            if not o.n or a["arm"] not in o.arms:
                continue
            hi = OIntervals(o, B, seed).score_interval(a["arm"])[1]
            sg = {s: o.point(a["arm"], s)["signed_median"] for s in o.sensors}
            v = o_verdict_a(o.score(a["arm"]), hi, sg, a)
            classes.append(("a", v))
            exp.append({"statement": "a", "masks": masks, "label": label, "pop": pop, "arm": a["arm"], "score": o.score(a["arm"]), "score_hi": hi, "signed_median": sg, "verdict": v})
    b = st["b"]
    for masks in b["mask_sources"]:
        for pop in b["populations"]:
            o = OCtx(rows, frozen, split, masks, b["rung"], b["capture"], pop)
            if not o.n or b["a"] not in o.arms or b["b"] not in o.arms:
                continue
            lo, hi = OIntervals(o, B, seed).diff_interval(b["a"], b["b"])
            v = o_verdict_b(lo, hi)
            classes.append(("b", v))
            exp.append({"statement": "b", "masks": masks, "pop": pop, "primary": masks == b.get("primary_mask_source"), "diff": o.score(b["a"]) - o.score(b["b"]), "lo": lo, "hi": hi, "verdict": B_TEXT[v]})
    c = st["c"]
    for masks in frozen["mask_sources"]:
        for pop in frozen["populations"]:
            o = OCtx(rows, frozen, split, masks, c["rung"], c["capture"], pop)
            if not o.n or c["a"] not in o.arms or c["b"] not in o.arms:
                continue
            lo, hi = OIntervals(o, B, seed).diff_interval(c["a"], c["b"])
            v = o_verdict_c(lo, hi)
            classes.append(("c", v))
            exp.append({"statement": "c", "masks": masks, "pop": pop, "diff": o.score(c["a"]) - o.score(c["b"]), "lo": lo, "hi": hi, "verdict": C_TEXT[v]})
    got = res["statements"]
    assert [(g["statement"], g["masks"], g["pop"]) for g in got] == [(e["statement"], e["masks"], e["pop"]) for e in exp]
    for g, e in zip(got, exp):
        tag = (e["statement"], e["masks"], e["pop"])
        assert set(g) == set(e), tag
        for k, v in e.items():
            if k == "verdict":
                assert g[k] == v if e["statement"] == "a" else g[k].startswith(v), (tag, g[k], v)
            elif k == "signed_median":
                assert set(g[k]) == set(v) and all(close(g[k][s], v[s]) for s in v), (tag, g[k], v)
            elif isinstance(v, float):
                assert_close(g[k], v, f"{tag} {k}")
            else:
                assert g[k] == v, (tag, k, g[k], v)
    return classes


# ============================================================================================================================ the module under test, the frozen file (k)
def test_the_module_under_test_is_the_file_named_by_the_environment():
    assert Path(VT.__file__).resolve() == SRC.resolve()
    assert sys.modules["eval.voldial_test"] is VT and RUN.VT is VT


def test_committed_frozen_file_is_the_a7_file():
    F = VT.load_frozen(FROZEN_SRC)
    assert list(F["arms"]) == ["C1", "C2", "C3", "C4", "C5", "R0", "R1", "RO_plane", "RO_BL075"]
    assert {a: F["arms"][a]["captures"] for a in F["arms"]} == {"C1": ["T0"], "C2": ["T0"], "C3": ["T0"], "C4": ["T0"], "C5": ["T0"], "R0": ["T0", "T2", "T6"], "R1": ["T0"], "RO_plane": ["T2", "T6"], "RO_BL075": ["T2", "T6"]}
    assert {a: F["arms"][a]["estimator"].get("w_a") for a in ("C1", "C3", "C4", "C5")} == {"C1": 0.75, "C3": 0.5, "C4": 0.75, "C5": 0.75}
    assert {a: F["arms"][a]["estimator"]["kind"] for a in F["arms"]} == {"C1": "log_blend", "C2": "plain", "C3": "log_blend", "C4": "log_blend", "C5": "log_blend", "R0": "plain", "R1": "plain", "RO_plane": "plain", "RO_BL075": "log_blend"}
    assert VT.f7_columns(F["arms"]) == F7COLS
    assert [c["name"] for c in F["comparisons"]] == ["C1-R0", "C1-C2", "C2-R0", "C3-C1", "C4-C1", "C5-C1"] and {c["capture"] for c in F["comparisons"]} == {"T0"}
    assert (F["endpoints"]["intervals"]["B"], F["endpoints"]["intervals"]["seed"]) == (10000, 20261206)
    assert (F["populations"]["all"]["min_true_vol_ml"], F["populations"]["ge20"]["min_true_vol_ml"]) == (None, 20.0)
    assert (F["guards"]["G1"]["signed_median_abs_max_pct"], F["guards"]["G2"]["below_pct"], F["guards"]["G2"]["above_pct"]) == (2.0, 10.0, 15.0)
    assert (F["statements"]["a"]["median_max_pct"], F["statements"]["a"]["signed_median_abs_max_pct"]) == (5.0, 2.0)
    assert F["sha256"] == hashlib.sha256(FROZEN_SRC.read_bytes()).hexdigest()


def _set(path, value):
    def mod(j):
        d = j
        for k in path[:-1]:
            d = d[k]
        d[path[-1]] = value
    return mod


BAD_FILES = {
    "not_frozen": (lambda j: j.update(frozen=False), "not a frozen file"),
    "frozen_missing": (lambda j: j.pop("frozen"), "not a frozen file"),
    "arms_empty": (lambda j: j.update(arms={}), "not a frozen file"),
    "arms_missing": (lambda j: j.pop("arms"), "not a frozen file"),
    "floor_2": (_set(("arms", "C1", "estimator", "floor_ml"), 2.0), "floor"),
    "floor_half": (_set(("arms", "C3", "estimator", "floor_ml"), 0.5), "floor"),
    "blend_term_a_without_column": (lambda j: j["arms"]["C1"]["estimator"]["a"].pop("column"), "needs a column"),
    "blend_term_b_without_column": (lambda j: j["arms"]["C3"]["estimator"]["b"].pop("column"), "needs a column"),
    "plain_without_column": (lambda j: j["arms"]["R0"]["estimator"].pop("column"), "needs a column"),
    "column_not_a_string": (_set(("arms", "R1", "estimator", "column"), 7), "needs a column"),
    "unknown_estimator_kind": (_set(("arms", "R0", "estimator", "kind"), "median"), "estimator kind"),
    "no_estimator": (lambda j: j["arms"]["R0"].pop("estimator"), "estimator kind"),
    "capture_unknown": (_set(("arms", "R0", "captures"), ["T0", "T9"]), "captures"),
    "captures_empty": (_set(("arms", "R0", "captures"), []), "captures"),
    "weight_above_one": (_set(("arms", "C1", "estimator", "w_a"), 1.01), "w_a"),
    "weight_below_zero": (_set(("arms", "C1", "estimator", "w_a"), -0.01), "w_a"),
    "f7_column_is_not_the_partner_column": (_set(("arms", "C4", "f7", "column"), "h_only_d2m1_ml"), "F7 column"),
    "comparison_arm_not_scored_at_its_capture": (_set(("comparisons", 0, "capture"), "T2"), "not scored at T2"),
    "comparison_second_arm_not_scored_at_its_capture": (_set(("comparisons", 2, "a"), "RO_plane"), "not scored at T0"),
    "comparison_unknown_arm": (_set(("comparisons", 1, "b"), "C9"), "C9"),
    "B_below_1000": (_set(("endpoints", "intervals", "B"), 999), "B = 999"),
}


@pytest.mark.parametrize("name", sorted(BAD_FILES))
def test_load_frozen_rejects_a_bad_file(tmp_path, name):
    mod, match = BAD_FILES[name]
    p = write_frozen(tmp_path, mod)
    with pytest.raises(VT.FrozenError, match=match):
        VT.load_frozen(p)
    assert issubclass(VT.FrozenError, ValueError)


def test_load_frozen_accepts_the_boundaries_and_adds_the_sha256(tmp_path):
    p = write_frozen(tmp_path, lambda j: (_set(("arms", "C1", "estimator", "w_a"), 1.0)(j), _set(("arms", "C3", "estimator", "w_a"), 0.0)(j), j["arms"]["C5"]["estimator"].pop("floor_ml"),
                                          _set(("arms", "C4", "estimator", "floor_ml"), 1)(j)), B=1000)
    F = VT.load_frozen(p)
    assert F["sha256"] == hashlib.sha256(p.read_bytes()).hexdigest()
    assert F["arms"]["C1"]["estimator"]["w_a"] == 1.0 and "floor_ml" not in F["arms"]["C5"]["estimator"]
    q = write_frozen(tmp_path, None, name="other.json", seed=1)
    assert VT.load_frozen(q)["sha256"] != F["sha256"] and VT.load_frozen(q)["sha256"] == hashlib.sha256(q.read_bytes()).hexdigest()


# ============================================================================================================================ the arm volumes (a)
NAN = float("nan")
# name, v_stock, v_plane, v_carve, h_on_carve_d8m8, h_only_d2m1 and the volume of every arm of T0 by hand (the powers are exact: 16^.75 = 8, 81^.25 = 3, 625^.25 = 5, 256^.25 = 4, sqrt(16 * 81) = 36)
FORMULA_ROWS = (
    ("exact powers", 50.0, 16.0, 81.0, 81.0, 1.0, dict(C1=24.0, C2=16.0, C3=36.0, C4=24.0, C5=8.0, R0=50.0, R1=81.0)),
    ("carve below the floor", 50.0, 16.0, 0.25, 16.0, 256.0, dict(C1=8.0, C2=16.0, C3=4.0, C4=16.0, C5=32.0, R0=50.0, R1=0.25)),
    ("plane below the floor", 50.0, 0.5, 81.0, 625.0, 16.0, dict(C1=3.0, C2=0.5, C3=9.0, C4=5.0, C5=2.0, R0=50.0, R1=81.0)),
    ("carve missing", 81.0, 16.0, NAN, 16.0, 16.0, dict(C1=24.0, C2=16.0, C3=36.0, C4=16.0, C5=16.0, R0=81.0, R1=81.0)),
    ("plane missing", 16.0, NAN, 81.0, 81.0, 81.0, dict(C1=24.0, C2=16.0, C3=36.0, C4=24.0, C5=24.0, R0=16.0, R1=81.0)),
    ("both missing", 16.0, NAN, NAN, 16.0, 16.0, dict(C1=16.0, C2=16.0, C3=16.0, C4=16.0, C5=16.0, R0=16.0, R1=16.0)),
)


def formula_rows() -> pd.DataFrame:
    return pd.DataFrame([{"split": "TEST", "scene": f"f{i}", "capture": "T0", "sensor": "ip", "rung": "B", "masks": "gt", "knob": "stock", "item_id": 1, "gt_id": 1, "true_vol_ml": 20.0, "n_gt": 1, "scored": True,
                          "category": f"c{i}", "name": f"c{i}", "v_stock": vs, "v_plane": vp, "v_carve": vc, "h_on_carve_d8m8_ml": h1, "h_only_d2m1_ml": h2} for i, (_, vs, vp, vc, h1, h2, _) in enumerate(FORMULA_ROWS)])


def test_every_arm_volume_follows_its_hand_formula(frozen):
    d, _ = VT.prepare_rows(formula_rows(), "TEST")
    M, info = VT.build_context(d, frozen, "T0", "B", "gt", "all")
    assert M.names == ARMS_T0 and info["arms"] == ARMS_T0 and (info["n_rows_before"], info["n_rows"], info["n_dropped_missing_f7"]) == (6, 6, 0)
    for i, (name, *_, exp) in enumerate(FORMULA_ROWS):
        k = list(M.meta["scene"]).index(f"f{i}")
        for aid in ARMS_T0:
            j = M.name_idx[aid]
            assert M.V[k, j] == pytest.approx(exp[aid], rel=1e-12), (name, aid)
            assert M.ape[k, j] == pytest.approx(100.0 * abs(exp[aid] - 20.0) / 20.0, rel=1e-12) and M.sg[k, j] == pytest.approx(100.0 * (exp[aid] - 20.0) / 20.0, rel=1e-12), (name, aid)
    # a missing carve (2 rows) is replaced by the stock volume in C1, C3 and R1; a missing plane (2 rows) in C1 to C5; the counts are per arm and term: 2 rows x 3 arms, 2 rows x 5 arms
    assert info["counts"] == {"imputed_with_v_stock:v_carve": 6, "imputed_with_v_stock:v_plane": 10}
    # arm_volume on the frame itself: the same numbers, the same counts; counts optional
    counts = {}
    for aid in ARMS_T0:
        v = VT.arm_volume(d, frozen["arms"][aid], counts)
        assert np.allclose(v, [FORMULA_ROWS[int(s[1:])][6][aid] for s in d["scene"]], rtol=1e-12, atol=0), aid
        assert np.allclose(VT.arm_volume(d, frozen["arms"][aid]), v, rtol=1e-12, atol=0)
    assert counts == info["counts"]
    # R0 has no fallback: a missing stock volume stays missing (the population rules drop such rows before)
    broken = d.copy()
    broken.loc[broken.index[0], "v_stock"] = NAN
    assert np.isnan(VT.arm_volume(broken, frozen["arms"]["R0"])[0]) and np.isfinite(VT.arm_volume(broken, frozen["arms"]["R0"])[1:]).all()


def test_blend_weight_and_terms_are_read_from_the_arm_definition(frozen):
    d, _ = VT.prepare_rows(formula_rows(), "TEST")
    for w in (0.25, 0.6, 0.9):
        arm = copy.deepcopy(frozen["arms"]["C3"])
        arm["estimator"]["w_a"] = w
        exp = o_blend(o_term(d, arm["estimator"]["a"]), o_term(d, arm["estimator"]["b"]), w)
        assert np.allclose(VT.arm_volume(d, arm), exp, rtol=1e-12, atol=0)
    swapped = copy.deepcopy(frozen["arms"]["C1"])                                             # plane and carve exchanged: the weight belongs to the first term
    swapped["estimator"]["a"], swapped["estimator"]["b"] = swapped["estimator"]["b"], swapped["estimator"]["a"]
    assert np.allclose(VT.arm_volume(d, swapped), o_blend(o_term(d, frozen["arms"]["C1"]["estimator"]["b"]), o_term(d, frozen["arms"]["C1"]["estimator"]["a"]), 0.75), rtol=1e-12, atol=0)
    assert not np.allclose(VT.arm_volume(d, swapped), VT.arm_volume(d, frozen["arms"]["C1"]))
    one = copy.deepcopy(frozen["arms"]["C3"])                                                 # w_a = 1 returns the first term unfloored (the frozen file's formula text)
    one["estimator"]["w_a"] = 1.0
    plane = o_term(d, frozen["arms"]["C3"]["estimator"]["a"])
    assert np.allclose(VT.arm_volume(d, one), plane, rtol=1e-12, atol=0) and (VT.arm_volume(d, one) < 1.0).any()
    col = copy.deepcopy(frozen["arms"]["R1"])                                                 # a plain arm reads its column and its fallback from the definition
    col["estimator"]["column"] = "v_plane"
    col["estimator"]["fallback"] = "v_carve"
    exp = np.where(np.isfinite(d["v_plane"]), d["v_plane"], d["v_carve"])
    assert np.allclose(VT.arm_volume(d, col), exp, rtol=1e-12, atol=0, equal_nan=True) and np.isnan(exp).sum() == 1                  # the row with neither volume stays missing: no further fallback


def test_build_context_errors_and_empty_contexts(frozen, big):
    d, _ = VT.prepare_rows(big, "TEST")
    no_f7 = d.drop(columns=F7COLS)
    with pytest.raises(KeyError, match="F7 column"):
        VT.build_context(no_f7, frozen, "T0", "B", "gt", "all")                              # C4 and C5 need the hull volumes
    got = VT.build_context(no_f7, frozen, "T2", "B", "gt", "all")                            # no arm of T2 needs them
    assert got is not None and got[1]["n_dropped_missing_f7"] == 0
    with pytest.raises(KeyError, match=r"column v_plane \(arm term v_plane\) is not in the item rows"):
        VT.build_context(d.drop(columns=["v_plane"]), frozen, "T2", "B", "gt", "all")
    assert VT.build_context(d, frozen, "T0", "B", "nomask", "all") is None                 # no row
    assert VT.build_context(d, frozen, "T0", "NP", "gt", "all") is None                    # every row lost to the loss rule
    with pytest.raises(KeyError):
        VT.build_context(d, frozen, "T0", "B", "gt", "nopop")


def test_prepare_rows_keys_and_input_rules(big):
    r = big[big["split"] == "TEST"].copy()
    r["gt_id"] = r["gt_id"].astype(float)
    d, cnt = VT.prepare_rows(r, "TEST")
    assert d["gt_id"].dtype.kind == "i" and set(d["gt_id"]) == {1, 2} and cnt == o_population(r, "TEST")[1]
    d2, _ = VT.prepare_rows(r.drop(columns=["gt_id"]), "TEST")                              # without gt_id the item id is the key
    assert (d2["gt_id"].to_numpy() == d2["item_id"].to_numpy()).all() and d2["gt_id"].dtype.kind == "i"
    with pytest.raises(ValueError):
        VT.prepare_rows(r.assign(category=np.nan), "TEST")                                   # rows without a category


# ============================================================================================================================ percentile_reps against numpy on naive resamples
def test_percentile_reps_is_numpys_linear_percentile_of_the_naive_resamples():
    labels = np.array(list("aabbccddee"))
    x = np.array([3.0, 9.0, 4.0, 1.0, 7.0, 7.0, 2.0, 8.0, 6.0, 5.0])
    for sub in (np.ones(10, bool), np.isin(labels, ["a", "c"]), labels == "d"):               # every row; two of five categories; one category: some replicates have no row at all
        boot = VT.S.Boot(list("abcde"), B=500, seed=11)
        ci = boot.index(labels[sub])
        rs = NaiveBoot(list("abcde"), 500, 11).resamples(labels[sub])
        for q in (0.0, 10.0, 50.0, 90.0, 99.5, 100.0):
            got = VT.percentile_reps(boot, x[sub], ci, q)
            exp = o_reps(rs, lambda v: np.percentile(v, q), x[sub])
            np.testing.assert_allclose(got, exp, rtol=0, atol=1e-12, equal_nan=True, err_msg=f"q = {q}, {sub.sum()} rows")
        assert np.isnan(got).sum() == sum(len(i) == 0 for i in rs)
        as_list = VT.percentile_reps(boot, [int(v) for v in x[sub]], ci, 90.0)                  # a plain list of ints is accepted: the values are taken as floats
        np.testing.assert_allclose(as_list, o_reps(rs, lambda v: np.percentile(v, 90.0), x[sub]), rtol=0, atol=1e-12, equal_nan=True)
    assert np.isnan(got).any() and not np.isnan(got).all()


# ============================================================================================================================ G1, G2 (g), the statements (h)
def test_g1_flag_boundaries_and_the_limit_comes_from_the_file(frozen):
    g = frozen["guards"]
    assert VT.g1_flag({"ip": 2.0, "v3b": -2.0}, g) is True                                    # |signed median| <= 2: the boundary counts, on both signs
    assert VT.g1_flag({"ip": 2.0000001, "v3b": 0.0}, g) is False and VT.g1_flag({"ip": 0.0, "v3b": -2.0000001}, g) is False
    assert VT.g1_flag({"ip": 1.0, "v3b": 5.0}, g) is False and VT.g1_flag({"ip": 5.0, "v3b": 1.0}, g) is False          # under BOTH sensors
    assert VT.g1_flag({"ip": 2.5, "v3b": 0.0}, g) is False                                    # the limit is 2, not 3
    assert VT.g1_flag({"ip": 2.0}, g) is True and VT.g1_flag({"ip": 0.0, "v3b": 0.0}, g) is True
    g3 = copy.deepcopy(g)
    g3["G1"]["signed_median_abs_max_pct"] = 3.0
    assert VT.g1_flag({"ip": 2.5, "v3b": 0.0}, g3) is True and VT.g1_flag({"ip": 3.0, "v3b": -3.0}, g3) is True and VT.g1_flag({"ip": 3.1, "v3b": 0.0}, g3) is False


def test_statement_a_boundaries(frozen):
    spec = frozen["statements"]["a"]
    ok = {"ip": 1.0, "v3b": -2.0}
    assert VT.statement_a(4.0, 4.9, ok, spec) == "met with confidence"
    assert VT.statement_a(4.0, 5.0, ok, spec) == "met with confidence"                      # the upper end exactly at 5 %
    assert VT.statement_a(4.0, 5.0000001, ok, spec) == "met"
    assert VT.statement_a(5.0, 5.0, ok, spec) == "met with confidence"                      # the score exactly at 5 %
    assert VT.statement_a(5.0, 7.0, ok, spec) == "met"
    assert VT.statement_a(5.0000001, 7.0, ok, spec) == "not met" and VT.statement_a(6.0, 5.5, ok, spec) == "not met"
    assert VT.statement_a(4.0, 4.5, {"ip": -2.0, "v3b": 2.0}, spec) == "met with confidence"      # |signed median| exactly 2 %: met
    assert VT.statement_a(4.0, 4.5, {"ip": 2.0000001, "v3b": 0.0}, spec) == "not met"
    assert VT.statement_a(4.0, 4.5, {"ip": 0.0, "v3b": -2.5}, spec) == "not met" and VT.statement_a(4.0, 4.5, {"ip": 3.0, "v3b": 0.0}, spec) == "not met"      # both sensors
    assert VT.statement_a(6.0, 7.0, ok, {**spec, "median_max_pct": 8.0}) == "met with confidence" and VT.statement_a(6.0, 9.0, ok, {**spec, "median_max_pct": 8.0}) == "met"
    assert VT.statement_a(4.0, 4.5, {"ip": 2.5, "v3b": 0.0}, {**spec, "signed_median_abs_max_pct": 3.0}) == "met with confidence"


def test_statement_b_and_c_verdicts():
    holds = VT.statement_b(-3.0, -0.001)
    assert holds.startswith("holds") and "improving side" in holds
    for lo, hi in ((-3.0, 0.0), (0.0, 3.0), (-1.0, 1.0)):                                     # an end exactly at 0 includes 0
        v = VT.statement_b(lo, hi)
        assert v.startswith("does not hold") and "includes 0" in v and "worsening" not in v, (lo, hi)
    worse = VT.statement_b(0.001, 3.0)
    assert worse.startswith("does not hold") and "worsening side" in worse
    assert VT.statement_c(-3.0, -0.001).startswith("C1 is better than C2") and VT.statement_c(0.001, 3.0).startswith("C2 is better than C1")
    for lo, hi in ((-3.0, 0.0), (0.0, 3.0), (-1.0, 1.0)):
        assert VT.statement_c(lo, hi).startswith("no statement"), (lo, hi)


def test_number_formatting():
    assert VT._f(None) == "" and VT._f(float("nan")) == "" and VT._f(float("inf")) == "" and VT._f(float("-inf")) == ""
    assert VT._f(3.14159) == "3.1" and VT._f(3.14159, 2) == "3.14" and VT._f(3.14159, 1, True) == "+3.1" and VT._f(-3.14159, 1, True) == "-3.1" and VT._f(0.0, 1, True) == "+0.0"


# ============================================================================================================================ the HAND rows: literal statistics, the worse sensor, signed medians, p90, G1 / G2
HAND_LITERALS = {   # arm -> sensor -> (n, median APE, signed median, p90, mean APE), computed by hand from HAND_ERR (true volume 100 mL: APE = |error|)
    "R0": {"ip": (8, 11.0, 8.0, 36.0, 17.75), "v3b": (8, 7.0, 3.0, 11.8, 7.0)},
    "R1": {"ip": (8, 25.0, 25.0, 50.0, 30.0), "v3b": (8, 15.25, 0.0, 20.0, 15.625)},
    "C2": {"ip": (8, 2.0, 2.0, 2.0, 2.0), "v3b": (8, 17.0, -2.0, 33.0, 19.0)},
}
HAND_SCORE = {"R0": 11.0, "R1": 25.0, "C2": 17.0}                                           # the larger of the two medians: ip, ip, v3b
HAND_G1 = {"R0": False, "R1": False, "C2": True}                                            # C2: signed medians +2.0 and -2.0, exactly on the limit
HAND_G2 = {"R0": 0, "R1": 2, "C2": 2}                                                       # by hand, see the comments in test_hand_g2_counts


def test_hand_statistics_are_the_hand_values(hand_res):
    for arm, per in HAND_LITERALS.items():
        r = arm_of(hand_res, "gt", "B", "T0", "all", arm)
        for s, (n, med, sg, p90, mean) in per.items():
            p = r["per_sensor"][s]
            assert p["n"] == n and p["n_scenes"] == 8 and p["n_categories"] == 4, (arm, s)
            assert p["median_ape"] == pytest.approx(med, rel=1e-12) and p["signed_median"] == pytest.approx(sg, abs=1e-12) and p["p90_ape"] == pytest.approx(p90, rel=1e-12) and p["mean_ape"] == pytest.approx(mean, rel=1e-12), (arm, s)
        assert r["score"] == pytest.approx(HAND_SCORE[arm], rel=1e-12)
        assert r["g1"] is HAND_G1[arm]


def test_hand_score_is_the_worse_sensor_and_signed_medians_keep_their_sign(hand_res):
    ip_worse = [a for a in HAND_LITERALS if HAND_LITERALS[a]["ip"][1] > HAND_LITERALS[a]["v3b"][1]]
    v3b_worse = [a for a in HAND_LITERALS if HAND_LITERALS[a]["ip"][1] < HAND_LITERALS[a]["v3b"][1]]
    assert ip_worse == ["R0", "R1"] and v3b_worse == ["C2"]                                   # the data exercise both directions
    for arm in ("R0", "R1", "C2"):
        r = arm_of(hand_res, "gt", "B", "T0", "all", arm)
        assert r["score"] == max(r["per_sensor"]["ip"]["median_ape"], r["per_sensor"]["v3b"]["median_ape"]) > min(r["per_sensor"]["ip"]["median_ape"], r["per_sensor"]["v3b"]["median_ape"])
        assert r["score_lo"] <= r["score"] <= r["score_hi"]
    sg = {a: {s: arm_of(hand_res, "gt", "B", "T0", "all", a)["per_sensor"][s]["signed_median"] for s in SENSORS} for a in ("R0", "R1", "C2")}
    assert sg["R0"]["ip"] > 0 and sg["R0"]["v3b"] > 0 and sg["R1"]["ip"] > 0 and sg["C2"]["v3b"] < 0 and sg["C2"]["ip"] > 0               # not the APE: the sign of the error
    assert sg["R1"]["v3b"] == pytest.approx(0.0, abs=1e-12)
    for a, s in (("R0", "ip"), ("R1", "ip"), ("R1", "v3b"), ("C2", "v3b")):                  # mean, median and p90 are three different numbers here (R0 v3b: median = mean = 7; C2 ip: all 2)
        p = arm_of(hand_res, "gt", "B", "T0", "all", a)["per_sensor"][s]
        assert len({round(p["median_ape"], 9), round(p["p90_ape"], 9), round(p["mean_ape"], 9)}) == 3, (a, s)


def test_hand_g2_counts(hand, hand_res, frozen):
    # R0 category medians (ip): A 5, B 10, C 16, D 40; (v3b): A 2, B 5, C 8, D 13.  R1: (ip) 20, 20, 30, 50; (v3b) 15, 15.5, 12, 20.   C2: (ip) 2, 2, 2, 2; (v3b) 22, 8, 26, 20.
    # R1: ip A (5 < 10, 20 > 15) yes, B (10 is not below 10) no; v3b A (15 is not above 15) no, B (5, 15.5) yes, C (8, 12) no  ->  2.   C2: v3b A (2, 22) yes, C (8, 26) yes  ->  2.   R0 against itself: 0.
    assert {a: arm_of(hand_res, "gt", "B", "T0", "all", a)["g2_violations"] for a in HAND_G2} == HAND_G2
    d, _ = VT.prepare_rows(hand, "TEST")
    M, _ = VT.build_context(d, frozen, "T0", "B", "gt", "all")
    ref = M.name_idx["R0"]
    assert {a: VT.g2_violations(M, M.name_idx[a], ref, frozen["guards"]) for a in HAND_G2} == HAND_G2
    assert all(VT.g2_violations(M, j, None, frozen["guards"]) is None for j in range(len(M.names)))                             # without a reference arm
    # the thresholds are read from the guards: R0 below 16.5 and the arm above 15  ->  ip A, B, C (16 < 16.5) and v3b B, D = 5 for R1
    g2 = {"G2": {"below_pct": 16.5, "above_pct": 15.0}}
    assert VT.g2_violations(M, M.name_idx["R1"], ref, g2) == 5
    o = OCtx(hand, frozen, "TEST", "gt", "B", "T0", "all")
    assert o.g2("R1", 16.5, 15.0) == 5 and all(arm_of(hand_res, "gt", "B", "T0", "all", a)["g2_violations"] == o.g2(a, 10.0, 15.0) for a in ARMS_T0)


def test_hand_whole_result_against_the_oracle(hand, hand_res, frozen):
    check_result(hand_res, hand, frozen, "TEST", intervals={("gt", "B", "T0", "all"): None})
    assert sorted((c["pop"], c.get("n_rows", 0) > 0) for c in hand_res["contexts"] if (c["masks"], c["rung"], c["capture"]) == ("gt", "B", "T0")) == [("all", True), ("ge20", True)]       # 100 mL items are in both populations
    assert sum(1 for c in hand_res["contexts"] if c.get("n_rows")) == 2 and len(hand_res["contexts"]) == 24


# ============================================================================================================================ the fixture itself: what the other tests need it to exercise
def test_the_fixture_exercises_what_the_tests_need(big, frozen):
    o = OCtx(big, frozen, "TEST", "gt", "B", "T0", "all")
    B, seed = B_SYN, SEED_SYN
    med = {a: {s: o.point(a, s)["median_ape"] for s in SENSORS} for a in o.arms}
    sg = {a: {s: o.point(a, s)["signed_median"] for s in SENSORS} for a in o.arms}
    assert [a for a in o.arms if med[a]["ip"] > med[a]["v3b"]] and [a for a in o.arms if med[a]["ip"] < med[a]["v3b"]]        # each sensor is the worse one for some arm
    assert any(v > 0 for a in sg for v in sg[a].values()) and any(v < 0 for a in sg for v in sg[a].values())                    # signed medians of both signs
    assert all(len({round(o.point(a, s)[k], 6) for k in ("median_ape", "p90_ape", "mean_ape")}) == 3 for a in o.arms for s in SENSORS)  # three different statistics
    allctx = [OCtx(big, frozen, "TEST", *k) for k in keys_of(frozen) if OCtx(big, frozen, "TEST", *k).n]
    flags = [(a, c.g1(a, 2.0), [abs(float(np.median(c.sg[a][c.sensor == s]))) <= 2.0 for s in c.sensors]) for c in allctx for a in c.arms]
    assert any(f for _, f, _ in flags) and not all(f for _, f, _ in flags) and any(sum(w) == 1 for _, _, w in flags)                # G1 True and False, and one sensor within / the other not
    g2 = [o.g2(a, 10.0, 15.0) for a in o.arms]
    assert 0 in g2 and max(g2) > 0
    oi = OIntervals(o, B, seed)
    assert any(abs(oi.score_interval(a)[0] - oi.interval(a, "ip", "median_ape")[0]) > 1e-3 for a in o.arms)                      # the score's interval is not that of the first sensor
    assert any(abs(oi.score_interval(a)[0] - oi.interval(a, "v3b", "median_ape")[0]) > 1e-3 for a in o.arms)
    assert any(abs(oi.score_interval(a)[1] - np.percentile(np.min(np.stack([oi.rep(a, s, "median_ape") for s in SENSORS]), axis=0), 97.5)) > 1e-3 for a in o.arms)       # nor that of the better sensor
    # the floor, the missing volumes, the boundary at 20 mL
    t0 = big[(big["split"] == "TEST") & (big["capture"] == "T0") & (big["masks"] == "gt") & (big["rung"] == "B")]
    assert (t0["v_carve"] < 1).any() and (t0["v_plane"] < 1).any() and t0["v_carve"].isna().any() and t0["v_plane"].isna().any() and (t0["true_vol_ml"] == 20.0).any()
    assert t0["h_on_carve_d8m8_ml"].isna().any() and t0["h_only_d2m1_ml"].isna().any()


# ============================================================================================================================ the whole result against the oracle (l), the populations (d), the loss rule (c)
E2E_INTERVALS = {("gt", "B", "T0", "all"): None, ("gt", "B", "T0", "ge20"): ["R0", "C1", "C2"], ("sam", "B", "T0", "all"): ["R0", "C1", "C3"], ("gt", "B", "T2", "all"): None,
                 ("gt", "B", "T6", "ge20"): ["R0", "RO_BL075"], ("gt", "NP", "T6", "all"): ["RO_plane"]}


def test_whole_result_matches_the_oracle_in_every_context(res, big, frozen):
    check_result(res, big, frozen, "TEST", intervals=E2E_INTERVALS)
    empty = {(c["masks"], c["rung"], c["capture"], c["pop"]) for c in res["contexts"] if not c.get("n_rows")}
    assert empty == {("gt", "P", "T2", "ge20"), ("gt", "NP", "T0", "all"), ("gt", "NP", "T0", "ge20"), ("sam", "B", "T6", "all"), ("sam", "B", "T6", "ge20")}      # no rows / no ge20 rows / every row lost to the loss rule
    assert len(res["contexts"]) == 24 and len(res["arms"]) == sum(len(ARMS_T0 if k[2] == "T0" else ARMS_T26) for k in keys_of(frozen) if k not in empty)


def _ctx(res, masks, rung, capture, pop):
    return next(c for c in res["contexts"] if (c["masks"], c["rung"], c["capture"], c["pop"]) == (masks, rung, capture, pop))


def _items(res, masks, rung, capture, pop):
    return {(r["sensor"], r["scene"], r["gt_id"]): r for r in res["per_item"] if (r["masks"], r["rung"], r["capture"], r["pop"]) == (masks, rung, capture, pop)}


def test_populations_all_and_ge20_with_the_boundary_at_20_ml(res):
    a, g = _ctx(res, "gt", "B", "T0", "all"), _ctx(res, "gt", "B", "T0", "ge20")
    assert (a["n_rows_before"], a["n_dropped_missing_f7"], a["n_rows"], a["n_items"], a["n_scenes"], a["n_categories"]) == (35, 3, 32, 18, 17, 8)
    assert (g["n_rows_before"], g["n_dropped_missing_f7"], g["n_rows"], g["n_items"], g["n_scenes"], g["n_categories"]) == (27, 2, 25, 14, 13, 6)
    for pop, n in (("all", {"ip": 16, "v3b": 16}), ("ge20", {"ip": 12, "v3b": 13})):
        for arm in ARMS_T0:
            assert {s: arm_of(res, "gt", "B", "T0", pop, arm)["per_sensor"][s]["n"] for s in SENSORS} == n, (pop, arm)
    ia, ig = _items(res, "gt", "B", "T0", "all"), _items(res, "gt", "B", "T0", "ge20")
    va, vg = {r["true_vol_ml"] for r in ia.values()}, {r["true_vol_ml"] for r in ig.values()}
    assert {8.0, 10.0, 18.0, 19.5, 20.0} <= va and min(vg) == 20.0 and 20.0 in vg and not ({8.0, 10.0, 12.0, 18.0, 19.5} & vg)       # 20 mL itself is in ge20, 19.5 mL is not
    assert vg == {v for v in va if v >= 20.0} and set(ig) == {k for k, r in ia.items() if r["true_vol_ml"] >= 20.0}
    assert {r["category"] for r in ig.values()} == {"tomato", "avocado", "bagel", "egg", "cabbage", "baked potato"} and {r["category"] for r in ia.values()} == {r["category"] for r in ig.values()} | {"lychee", "shrimp"}
    # a sensor without any item of a category: 8 categories under ip, 7 under v3b (the context has 8)
    assert (arm_of(res, "gt", "B", "T0", "all", "R0")["per_sensor"]["ip"]["n_categories"], arm_of(res, "gt", "B", "T0", "all", "R0")["per_sensor"]["v3b"]["n_categories"]) == (8, 7)
    assert (arm_of(res, "gt", "B", "T0", "all", "R0")["per_sensor"]["ip"]["n_scenes"], arm_of(res, "gt", "B", "T0", "all", "R0")["per_sensor"]["v3b"]["n_scenes"]) == (15, 16)         # ip keeps both eggs of the shared scene, v3b lost one to the loss rule


def test_loss_rule_drops_the_item_from_every_arm_of_its_t0_context_only(res):
    dropped = {("ip", "syn000", 1), ("v3b", "syn008", 2), ("ip", "syn011", 1)}               # tomato 150 mL under ip (C4's column missing), egg 45 mL under v3b (C5's column), lychee 12 mL under ip (both)
    t0, t0g = _items(res, "gt", "B", "T0", "all"), _items(res, "gt", "B", "T0", "ge20")
    assert not (dropped & set(t0)) and not (dropped & set(t0g))
    assert {("v3b", "syn000", 1), ("ip", "syn008", 2), ("ip", "syn007", 1)} <= set(t0)       # the same items under the other sensor, the other column: kept
    for cap in ("T2", "T6"):                                                                  # contexts of the read-outs need no F7 volume: the rows are there
        assert dropped <= set(_items(res, "gt", "B", cap, "all")), cap
        assert _ctx(res, "gt", "B", cap, "all")["n_dropped_missing_f7"] == 0 and _ctx(res, "gt", "B", cap, "ge20")["n_dropped_missing_f7"] == 0
    assert all(c["n_dropped_missing_f7"] == 0 for c in res["contexts"] if c.get("n_rows") and c["capture"] != "T0")
    assert (_ctx(res, "gt", "B", "T0", "all")["n_dropped_missing_f7"], _ctx(res, "gt", "B", "T0", "ge20")["n_dropped_missing_f7"], _ctx(res, "sam", "B", "T0", "all")["n_dropped_missing_f7"]) == (3, 2, 1)
    for r in t0.values():                                                                     # every arm has a finite volume on every kept row: the same item set for all arms
        assert all(np.isfinite(r[f"v_{a}"]) for a in ARMS_T0)
    for s in SENSORS:
        assert len({arm_of(res, "gt", "B", "T0", "all", a)["per_sensor"][s]["n"] for a in ARMS_T0}) == 1
    assert _ctx(res, "gt", "NP", "T0", "all") == {"masks": "gt", "rung": "NP", "capture": "T0", "pop": "all", "n_rows": 0}    # all rows lost: an empty context, not an error
    # R0 needs no F7 volume yet loses the rows at T0: fewer items than at T2
    assert arm_of(res, "gt", "B", "T0", "all", "R0")["per_sensor"]["ip"]["n"] == 16 < arm_of(res, "gt", "B", "T2", "all", "R0")["per_sensor"]["ip"]["n"] == 19


def test_unscored_multi_owner_and_nonfinite_rows_are_not_in_the_population(res, big):
    split = big[big["split"] == "TEST"]
    assert res["counts"] == {"rows_split": len(split), "rows_all": len(big), "rows_unscored_or_dropped": int((~(split["scored"] & (split["n_gt"] == 1) & np.isfinite(split["v_stock"]) & (split["true_vol_ml"] > 0))).sum())}
    assert res["counts"]["rows_split"] == 398 and res["counts"]["rows_all"] == 410
    assert not [r for r in res["per_item"] if r["sensor"] == "v3b" and r["scene"] in ("syn010", "syn011")]                                  # lychee under v3b: not scored
    assert ("ip", "syn004", 1) not in _items(res, "gt", "B", "T0", "all") and ("v3b", "syn004", 1) in _items(res, "gt", "B", "T0", "all")        # avocado 160 mL: n_gt = 2 under ip
    assert ("ip", "syn002", 1) not in _items(res, "gt", "P", "T6", "all") and ("ip", "syn002", 1) in _items(res, "gt", "B", "T6", "all")         # tomato 95 mL, ip, rung P at T6: not scored
    assert ("v3b", "syn016", 1) not in _items(res, "gt", "B", "T6", "all") and ("ip", "syn016", 1) in _items(res, "gt", "B", "T6", "all")        # cabbage 1100 mL, v3b at T6: no stock volume
    assert ("ip", "syn006", 1) not in _items(res, "gt", "NP", "T6", "all") and ("v3b", "syn006", 1) in _items(res, "gt", "NP", "T6", "all")      # bagel 18 mL, ip: no truth
    assert max(r[f"v_{a}"] for r in res["per_item"] for a in ("R0",)) < 5000 and max(r["true_vol_ml"] for r in res["per_item"]) == 1100.0       # none of the 1e6 / 1000x rows (split DEV, other knob set, unscored) is in a context
    dev = VT.score_items(big, VT.load_frozen(FROZEN_SRC), "DEV", B=1000)                      # the split argument selects the rows
    assert dev["counts"] == {"rows_split": 12, "rows_all": len(big), "rows_unscored_or_dropped": 1} and dev["split"] == "DEV"
    assert {(r["sensor"], r["scene"]) for r in dev["per_item"]} <= {(s, f"dev_syn00{k}") for s in SENSORS for k in range(6)}


def test_split_dev_is_scored_from_the_dev_rows_only(big, frozen):
    r = VT.score_items(big, frozen, "DEV")
    check_result(r, big, frozen, "DEV", intervals={("gt", "B", "T0", "all"): ["R0", "C1"]})


# ============================================================================================================================ the category is the scene's category, never the item name
def test_clusters_follow_the_category_column_not_the_item_name(res, big, frozen):
    key = ("sam", "B", "T0", "all")
    o = OCtx(big, frozen, "TEST", *key)
    names = o.meta["name"].astype(str).to_numpy()
    food = names == "food"
    assert food.sum() >= 5 and len(set(o.cat[food])) >= 3 and len(set(names)) == 9 and len(set(o.cat)) == 8                  # "food" mixes 3+ categories: 9 names, 8 categories
    assert not (o.meta.loc[o.meta["masks"] == "gt", "name"] == "food").any() and (big.loc[big["name"] == "food", "masks"] == "sam").all()
    c = _ctx(res, *key)
    assert c["n_categories"] == 8
    assert {s: arm_of(res, *key, "R0")["per_sensor"][s]["n_categories"] for s in SENSORS} == {"ip": 8, "v3b": 7}               # categories, not names
    assert {r["category"] for r in _items(res, *key).values()} == set(o.cat) and "food" not in {r["category"] for r in _items(res, *key).values()}
    true, by_name = OIntervals(o, B_SYN, SEED_SYN), OIntervals(o, B_SYN, SEED_SYN, labels=names)
    assert len(true.nb.cats) == 8 and len(by_name.nb.cats) == 9
    far = []
    for arm in ("R0", "C1", "C3"):
        r = arm_of(res, *key, arm)
        for s in SENSORS:
            for stat in STAT_FN:
                assert_close(r["per_sensor"][s][f"{stat}_lo"], true.interval(arm, s, stat)[0], f"{arm} {s} {stat} lo")
                assert_close(r["per_sensor"][s][f"{stat}_hi"], true.interval(arm, s, stat)[1], f"{arm} {s} {stat} hi")
                far.append(abs(r["per_sensor"][s][f"{stat}_lo"] - by_name.interval(arm, s, stat)[0]) + abs(r["per_sensor"][s][f"{stat}_hi"] - by_name.interval(arm, s, stat)[1]))
        assert_close(r["score_lo"], true.score_interval(arm)[0], f"{arm} score_lo")
        assert_close(r["score_hi"], true.score_interval(arm)[1], f"{arm} score_hi")
    assert sum(f > 1e-3 for f in far) >= 20 and max(far) > 0.5, far                          # the intervals from the names would be different ones


def test_scene_category_check_accepts_the_right_rows_and_refuses_the_wrong_ones(big):
    T = split_table_of(big)
    d, _ = VT.prepare_rows(big, "TEST")
    cnt = VT.check_scene_categories(d, T, "TEST")
    assert cnt == {"rows": len(d), "scenes": 18, "categories": 8, "rows_named_food": int((d["name"] == "food").sum())} and cnt["rows"] == 372 and cnt["rows_named_food"] > 0
    assert (d.loc[d["name"] == "food", "masks"] == "sam").all() and (d.loc[d["name"] == "food", "category"] != "food").all()
    assert VT.check_scene_categories(d[d["name"] == "food"], T, "TEST")["rows_named_food"] == cnt["rows_named_food"]                  # rows named "food" with their scene's category pass
    assert VT.check_scene_categories(d.drop(columns=["name"]), T, "TEST")["rows_named_food"] is None
    assert VT.check_scene_categories(VT.prepare_rows(big, "DEV")[0], T, "DEV")["scenes"] == 6                                       # the table holds the scenes of both splits
    with pytest.raises(ValueError, match="not in the split file") as e:                                                             # a scene that is not in the table
        VT.check_scene_categories(d, T[T["scene_id"] != "syn003"], "TEST")
    assert "syn003" in str(e.value)
    wrong = d.copy()
    wrong.loc[wrong["scene"] == "syn003", "category"] = "kiwi"                                                                      # a row whose category is not its scene's
    with pytest.raises(ValueError, match="not their scene's category"):
        VT.check_scene_categories(wrong, T, "TEST")
    wrong.loc[wrong["scene"] == "syn003", "name"] = "avocado"                                                                       # the name equal to the right category does not make it right
    with pytest.raises(ValueError, match="not their scene's category"):
        VT.check_scene_categories(wrong, T, "TEST")
    T2 = T.copy()
    T2.loc[T2["scene_id"] == "syn003", "category"] = "kiwi"                                                                         # or the table says another category
    with pytest.raises(ValueError, match="not their scene's category"):
        VT.check_scene_categories(d, T2, "TEST")
    T3 = T.copy()
    T3.loc[T3["scene_id"] == "syn003", "split"] = "DEV"                                                                             # a scene of another split
    with pytest.raises(ValueError, match="another split than TEST") as e:
        VT.check_scene_categories(d, T3, "TEST")
    assert "syn003" in str(e.value)
    with pytest.raises(ValueError, match="another split than DEV"):
        VT.check_scene_categories(d, T, "DEV")


def test_load_split_table_and_the_committed_split_file(tmp_path, big):
    T = split_table_of(big)
    p = tmp_path / "split.tsv"
    T.to_csv(p, sep="\t", index=False)
    pd.testing.assert_frame_equal(VT.load_split_table(p), T)
    q = tmp_path / "dup.tsv"
    pd.concat([T, T.iloc[:1]]).to_csv(q, sep="\t", index=False)
    with pytest.raises(ValueError, match="not a split table"):
        VT.load_split_table(q)
    r = tmp_path / "nosplit.tsv"
    T.drop(columns=["split"]).to_csv(r, sep="\t", index=False)
    with pytest.raises(ValueError, match="missing"):
        VT.load_split_table(r)
    F = VT.load_frozen(FROZEN_SRC)
    C = VT.load_split_table(REPO / F["set"]["split_file"])                                  # the committed split file (the path in the frozen file is relative to the repository root)
    assert list(C.columns) == ["category", "object", "scene_id", "split"] and C["scene_id"].is_unique and set(C["split"]) == {"DEV", "TEST"}
    assert (C["split"] == "TEST").sum() == F["set"]["n_test_scenes"] == 28 and set(C.loc[C["split"] == "TEST", "category"]) == set(F["set"]["test_categories"])
    assert not (set(C.loc[C["split"] == "TEST", "category"]) & set(C.loc[C["split"] == "DEV", "category"]))               # whole categories are held out


def test_score_items_with_a_split_table_checks_and_changes_nothing_else(big, frozen, res):
    T = split_table_of(big)
    r = VT.score_items(big, frozen, "TEST", split_table=T)
    d, _ = VT.prepare_rows(big, "TEST")
    assert r["counts"]["category_check"] == VT.check_scene_categories(d, T, "TEST") and {k: v for k, v in r["counts"].items() if k != "category_check"} == res["counts"]
    assert "category_check" not in res["counts"]                                              # without a table: no check, and no key
    for k in ("contexts", "arms", "comparisons", "statements", "per_item"):
        assert json.dumps(r[k], sort_keys=True, default=float) == json.dumps(res[k], sort_keys=True, default=float), k
    bad = T.copy()
    bad.loc[bad["scene_id"] == "syn003", "category"] = "kiwi"
    with pytest.raises(ValueError, match="not their scene's category"):
        VT.score_items(big, frozen, "TEST", split_table=bad)
    with pytest.raises(ValueError, match="another split than DEV"):
        VT.score_items(big, frozen, "DEV", split_table=T.assign(split="TEST"))
    dev = VT.score_items(big, frozen, "DEV", split_table=T)                                   # the DEV rows are checked against the DEV scenes of the table
    assert dev["counts"]["category_check"] == {"rows": 11, "scenes": 6, "categories": 3, "rows_named_food": 0} and dev["split"] == "DEV"


# ============================================================================================================================ category clusters (e), B and seed from the file
def test_intervals_cluster_by_category_not_by_scene(res, big, frozen):
    key = ("gt", "B", "T0", "all")
    o = OCtx(big, frozen, "TEST", *key)
    cat, scn = OIntervals(o, B_SYN, SEED_SYN), OIntervals(o, B_SYN, SEED_SYN, labels=o.scene)           # 8 categories against 17 scenes
    assert len(cat.nb.cats) == 8 and len(scn.nb.cats) == 17
    r = arm_of(res, *key, "R0")
    far = []
    for s in SENSORS:
        for stat in STAT_FN:
            assert_close(r["per_sensor"][s][f"{stat}_lo"], cat.interval("R0", s, stat)[0], f"{s} {stat} lo")
            assert_close(r["per_sensor"][s][f"{stat}_hi"], cat.interval("R0", s, stat)[1], f"{s} {stat} hi")
            far.append(abs(r["per_sensor"][s][f"{stat}_lo"] - scn.interval("R0", s, stat)[0]) + abs(r["per_sensor"][s][f"{stat}_hi"] - scn.interval("R0", s, stat)[1]))
    assert sum(f > 1e-3 for f in far) >= 6 and max(far) > 0.5, far                              # on this data a scene-clustered interval is a different one (end points of a median interval can coincide by chance)
    assert_close(r["score_lo"], cat.score_interval("R0")[0], "score_lo")
    assert_close(r["score_hi"], cat.score_interval("R0")[1], "score_hi")
    assert abs(r["score_lo"] - scn.score_interval("R0")[0]) > 1e-3 and abs(r["score_hi"] - scn.score_interval("R0")[1]) > 1e-3
    # the draws are made once per context, over all its categories: the sensor with 7 categories uses the same 8-way draws (a replicate may then miss all its rows)
    assert (r["per_sensor"]["ip"]["n_categories"], r["per_sensor"]["v3b"]["n_categories"]) == (8, 7) and len(cat.nb.cats) == arm_of(res, *key, "C1")["per_sensor"]["ip"]["n_categories"]


def test_b_and_seed_come_from_the_frozen_file(tmp_path, big, hand):
    p = write_frozen(tmp_path, restrict_gt_b, B=1500, seed=99)
    F = VT.load_frozen(p)
    r = VT.score_items(big, F, "TEST")
    assert (r["B"], r["seed"]) == (1500, 99)
    check_result(r, big, F, "TEST", intervals={("gt", "B", "T0", "all"): ["R0", "C1"]})
    F2 = copy.deepcopy(F)                                                                       # an explicit B overrides the file's
    F2["endpoints"]["intervals"]["B"] = 1200
    r2 = VT.score_items(big, F, "TEST", B=1200)
    assert (r2["B"], r2["seed"]) == (1200, 99)
    check_result(r2, big, F2, "TEST", intervals={("gt", "B", "T0", "all"): ["R0", "C1"]})
    a, b = arm_of(r, "gt", "B", "T0", "all", "R0"), arm_of(r2, "gt", "B", "T0", "all", "R0")
    assert (a["score_lo"], a["score_hi"]) != (b["score_lo"], b["score_hi"]) and a["score"] == b["score"]
    # the committed file: B = 10 000, seed 20261206
    FC = VT.load_frozen(FROZEN_SRC)
    rc = VT.score_items(hand, FC, "TEST", pops=["all"])
    assert (rc["B"], rc["seed"]) == (10000, 20261206) and rc["frozen_sha256"] == FC["sha256"]
    o = OCtx(hand, FC, "TEST", "gt", "B", "T0", "all")
    oi = OIntervals(o, 10000, 20261206)
    for arm in ("R0", "C2"):
        lo, hi = oi.score_interval(arm)
        assert_close(arm_of(rc, "gt", "B", "T0", "all", arm)["score_lo"], lo, f"{arm} score_lo at B = 10000")
        assert_close(arm_of(rc, "gt", "B", "T0", "all", arm)["score_hi"], hi, f"{arm} score_hi at B = 10000")


# ============================================================================================================================ the arms, populations, guards and comparisons are read from the frozen file (b), the comparisons (i)
def _c4_h_only(j):
    j["arms"]["C4"]["estimator"]["b"]["column"] = "h_only_d2m1_ml"
    j["arms"]["C4"]["f7"]["column"] = "h_only_d2m1_ml"


def _new_arm(j):
    j["arms"]["X9"] = {"label": "BL|w0.3 carve first", "role": "claim", "captures": ["T0", "T2"], "knob": "stock", "text": "added by the test",
                       "estimator": {"kind": "log_blend", "a": {"column": "v_carve", "fallback": "v_stock"}, "b": {"column": "v_stock", "fallback": None}, "w_a": 0.3, "floor_ml": 1.0}, "f7": None}
    j["comparisons"].append({"name": "X9-R0", "a": "X9", "b": "R0", "capture": "T0", "primary": False})


def _drop_c5(j):
    del j["arms"]["C5"]
    j["comparisons"] = [c for c in j["comparisons"] if "C5" not in (c["a"], c["b"])]


def _drop_r0(j):
    del j["arms"]["R0"]
    j["comparisons"] = [c for c in j["comparisons"] if "R0" not in (c["a"], c["b"])]


def _swap_terms(j):
    e = j["arms"]["C1"]["estimator"]
    e["a"], e["b"] = e["b"], e["a"]


def _extra_comparisons(j):
    j["comparisons"] += [{"name": "R0-RO_plane", "a": "R0", "b": "RO_plane", "capture": "T2", "primary": False}, {"name": "R0-RO_BL075", "a": "R0", "b": "RO_BL075", "capture": "T6", "primary": False}]


def _guards(j):
    j["guards"]["G1"]["signed_median_abs_max_pct"] = 3.5
    j["guards"]["G2"]["below_pct"], j["guards"]["G2"]["above_pct"] = 7.0, 9.0


T0A = ("gt", "B", "T0", "all")
MODS = {
    "c1_weight_0.6": (_set(("arms", "C1", "estimator", "w_a"), 0.6), {T0A: ["C1", "R0", "C3"], ("gt", "B", "T0", "ge20"): ["C1", "R0"]}),
    "c1_terms_swapped": (_swap_terms, {T0A: ["C1", "R0", "C2"]}),
    "c3_weight_1": (_set(("arms", "C3", "estimator", "w_a"), 1.0), {T0A: ["C3", "R0"]}),
    "c4_takes_the_h_only_column": (_c4_h_only, {T0A: ["C4", "C5", "R0", "C1"]}),
    "c5_removed": (_drop_c5, {T0A: ["C4", "C1", "R0"]}),
    "r0_removed": (_drop_r0, {T0A: ["C1", "C2"], ("gt", "B", "T2", "all"): ["RO_plane"]}),
    "new_arm_X9": (_new_arm, {T0A: ["X9", "R0"], ("gt", "B", "T2", "all"): ["X9", "R0"]}),
    "ge20_threshold_120": (_set(("populations", "ge20", "min_true_vol_ml"), 120.0), {("gt", "B", "T0", "ge20"): ["C1", "R0", "C2"]}),
    "guards_changed": (_guards, {T0A: ["R0", "C2"]}),
    "comparisons_at_t2_and_t6": (_extra_comparisons, {("gt", "B", "T2", "all"): ["R0", "RO_plane"], ("gt", "B", "T6", "ge20"): ["R0", "RO_BL075"]}),
}


@pytest.mark.parametrize("name", sorted(MODS))
def test_arms_populations_guards_and_comparisons_follow_the_frozen_file(tmp_path, big, name):
    mod, ivl = MODS[name]
    p = write_frozen(tmp_path, lambda j: (mod(j), restrict_gt_b(j)))
    F = VT.load_frozen(p)
    r = VT.score_items(big, F, "TEST")
    check_result(r, big, F, "TEST", intervals=ivl)
    arms_at = lambda cap: sorted({x["arm"] for x in r["arms"] if x["capture"] == cap})                                         # noqa: E731
    if name == "c1_weight_0.6":                                                               # C1 = the blend of the plane (C2) and the carve (R1) volumes of the same row at weight 0.6, not 0.75
        rows = list(_items(r, "gt", "B", "T0", "all").values())
        assert all(x["v_C1"] == pytest.approx(o_blend(x["v_C2"], x["v_R1"], 0.6), rel=1e-9) for x in rows)
        assert any(abs(x["v_C1"] - o_blend(x["v_C2"], x["v_R1"], 0.75)) > 1e-6 * x["v_C1"] for x in rows)                         # and it is not the blend of weight 0.75 of the committed file
    if name == "c4_takes_the_h_only_column":                                                  # the row with only the h_on_carve volume missing is kept: the loss rule follows the columns of the arms
        c = _ctx(r, "gt", "B", "T0", "all")
        assert (c["n_dropped_missing_f7"], c["n_rows"]) == (2, 33) and ("ip", "syn000", 1) in _items(r, "gt", "B", "T0", "all") and ("v3b", "syn008", 2) not in _items(r, "gt", "B", "T0", "all")
    if name == "c5_removed":
        c = _ctx(r, "gt", "B", "T0", "all")
        assert (c["n_dropped_missing_f7"], c["n_rows"]) == (2, 33) and arms_at("T0") == ["C1", "C2", "C3", "C4", "R0", "R1"] and ("v3b", "syn008", 2) in _items(r, "gt", "B", "T0", "all")
        assert not [x for x in r["comparisons"] if "C5" in (x["a"], x["b"])]
    if name == "c3_weight_1":                                                                 # w_a = 1: the plane volume itself, unfloored (0.6 mL stays 0.6 mL)
        row = _items(r, "gt", "B", "T0", "all")[("v3b", "syn012", 1)]
        assert row["v_C3"] == pytest.approx(0.6) and row["v_C2"] == pytest.approx(0.6) and row["v_C1"] > 1.0
    if name == "r0_removed":
        assert all(x["g2_violations"] is None for x in r["arms"]) and not [s for s in r["statements"] if s["statement"] == "b"] and "R0" not in arms_at("T0") + arms_at("T2")
    if name == "new_arm_X9":
        assert {x["capture"] for x in r["arms"] if x["arm"] == "X9"} == {"T0", "T2"} and {x["capture"] for x in r["comparisons"] if x["name"] == "X9-R0"} == {"T0"}
        assert all("v_X9" in x for x in r["per_item"] if x["capture"] != "T6") and not any("v_X9" in x for x in r["per_item"] if x["capture"] == "T6")
    if name == "ge20_threshold_120":
        v = {x["true_vol_ml"] for x in r["per_item"] if x["pop"] == "ge20"}
        assert min(v) == 120.0 and 95.0 not in v and {x["pop"] for x in r["per_item"]} == {"all", "ge20"}
    if name == "comparisons_at_t2_and_t6":
        got = {(x["capture"], x["name"]) for x in r["comparisons"] if x["name"].startswith("R0-")}
        assert got == {("T2", "R0-RO_plane"), ("T6", "R0-RO_BL075")}                           # a comparison is made at its own capture only (R0 is also scored at T0, both partners at T2 and T6)
    if name == "guards_changed":
        assert any(x["g1"] for x in r["arms"] if x["capture"] == "T0") and arm_of(r, *T0A, "R0")["g2_violations"] == OCtx(big, F, "TEST", *T0A).g2("R0", 7.0, 9.0)


def test_a_comparison_with_an_arm_that_is_not_scored_in_the_context_is_skipped(frozen, hand):
    F = copy.deepcopy(frozen)                                                                 # added after the validation of load_frozen, which would refuse them
    F["comparisons"] += [{"name": "C1-RO_plane", "a": "C1", "b": "RO_plane", "capture": "T0", "primary": False}, {"name": "RO_plane-C1", "a": "RO_plane", "b": "C1", "capture": "T0", "primary": False}]
    r = VT.score_items(hand, F, "TEST", pops=["all"])
    assert [x["name"] for x in r["comparisons"]] == ["C1-R0", "C1-C2", "C2-R0", "C3-C1", "C4-C1", "C5-C1"]


def test_comparisons_are_first_minus_second_and_mirror_each_other(tmp_path, hand):
    p = write_frozen(tmp_path, lambda j: j["comparisons"].extend([{"name": "R1-R0", "a": "R1", "b": "R0", "capture": "T0", "primary": False}, {"name": "R0-R1", "a": "R0", "b": "R1", "capture": "T0", "primary": False}]))
    F = VT.load_frozen(p)
    r = VT.score_items(hand, F, "TEST", pops=["all"])
    check_result(r, hand, F, "TEST", pops=["all"], intervals={T0A: None})
    cm = {x["name"]: x for x in r["comparisons"]}
    assert list(cm) == ["C1-R0", "C1-C2", "C2-R0", "C3-C1", "C4-C1", "C5-C1", "R1-R0", "R0-R1"]
    assert cm["C2-R0"]["diff"] == pytest.approx(17.0 - 11.0, rel=1e-12) and cm["R1-R0"]["diff"] == pytest.approx(25.0 - 11.0, rel=1e-12) and cm["R0-R1"]["diff"] == pytest.approx(11.0 - 25.0, rel=1e-12)
    assert {s: cm["C2-R0"]["per_sensor"][s]["diff"] for s in SENSORS} == pytest.approx({"ip": 2.0 - 11.0, "v3b": 17.0 - 7.0}) and {s: cm["R1-R0"]["per_sensor"][s]["diff"] for s in SENSORS} == pytest.approx({"ip": 25.0 - 11.0, "v3b": 15.25 - 7.0})
    a, b = cm["R1-R0"], cm["R0-R1"]
    assert (b["lo"], b["hi"]) == pytest.approx((-a["hi"], -a["lo"]), abs=1e-9) and a["lo"] <= a["diff"] <= a["hi"] and b["lo"] <= b["diff"] <= b["hi"]
    for s in SENSORS:
        assert (b["per_sensor"][s]["lo"], b["per_sensor"][s]["hi"]) == pytest.approx((-a["per_sensor"][s]["hi"], -a["per_sensor"][s]["lo"]), abs=1e-9)
    assert [x["primary"] for x in r["comparisons"]] == [True, False, False, False, False, False, False, False]
    assert all(x["capture"] == "T0" and x["pop"] in ("all", "ge20") for x in r["comparisons"])
    c1 = arm_of(r, *T0A, "C1")["score"]
    assert cm["C1-R0"]["diff"] == pytest.approx(c1 - 11.0, rel=1e-12)


# ============================================================================================================================ the statements (h) end to end
def _a_thresholds(median, signed):
    def mod(j):
        j["statements"]["a"]["median_max_pct"], j["statements"]["a"]["signed_median_abs_max_pct"] = median, signed
    return mod


def test_statements_match_the_oracle_for_all_verdicts(tmp_path, big):
    seen = set()
    for i, mod in enumerate((None, _a_thresholds(5.0, 10.0), _a_thresholds(3.8, 10.0))):
        p = write_frozen(tmp_path, (lambda j, m=mod: (m(j) if m else None, restrict_rungs_b(j))), name=f"f{i}.json")
        F = VT.load_frozen(p)
        r = VT.score_items(big, F, "TEST")
        assert len(r["statements"]) == 12
        seen |= set(check_statements(r, big, F, "TEST"))
    assert {v for s, v in seen if s == "a"} == {"not met", "met", "met with confidence"} and {v for s, v in seen if s == "b"} == {"holds", "includes0"} and {v for s, v in seen if s == "c"} == {"C1", "none"}


def test_statements_follow_the_file_and_skip_empty_contexts(res, tmp_path, big, frozen):
    st = res["statements"]
    assert [(s["statement"], s["masks"], s["pop"]) for s in st] == [("a", m, p) for m in ("gt", "sam") for p in ("all", "ge20")] + [("b", m, p) for m in ("gt", "sam") for p in ("all", "ge20")] + [("c", m, p) for m in ("gt", "sam") for p in ("all", "ge20")]
    assert [s["primary"] for s in st if s["statement"] == "b"] == [True, True, False, False] and {s["label"] for s in st if s["statement"] == "a"} == {"target of 0.1", "the pipeline as it runs"} and {s["arm"] for s in st if s["statement"] == "a"} == {"C1"}
    p = write_frozen(tmp_path, lambda j: j["mask_sources"].pop("sam"))                         # no sam mask source: no statement for it
    F = VT.load_frozen(p)
    r = VT.score_items(big, F, "TEST")
    assert {s["masks"] for s in r["statements"]} == {"gt"} and len(r["statements"]) == 6
    r1 = VT.score_items(big, frozen, "TEST", pops=["ge20"])
    assert {(s["statement"], s["pop"]) for s in r1["statements"]} == {("a", "ge20"), ("b", "ge20"), ("c", "ge20")} and len(r1["statements"]) == 6
    assert {c["pop"] for c in r1["contexts"]} == {"ge20"}


# ============================================================================================================================ the TEST gate (j), progress, the command line
def test_test_rows_are_read_only_with_the_frozen_file(tmp_path, big, frozen_path):
    items = tmp_path / "items.csv"
    big.to_csv(items, index=False)
    with pytest.raises(PermissionError):
        VS.load_items(items)
    with pytest.raises(PermissionError):
        VS.load_items(items, None)
    assert len(VS.load_items(items, FROZEN_SRC)) == len(big) and len(VS.load_items(items, frozen_path)) == len(big)
    dev = tmp_path / "dev.csv"
    big[big["split"] != "TEST"].to_csv(dev, index=False)
    assert len(VS.load_items(dev)) == (big["split"] != "TEST").sum()                           # no TEST row: no gate
    with pytest.raises(PermissionError):                                                      # the command line's loader: TEST rows only for split TEST, with the frozen file
        RUN.load_rows(items, None, frozen_path, "DEV")
    rows, meta = RUN.load_rows(items, None, frozen_path, "TEST")
    assert len(rows) == len(big) and meta["items_sha256"] == hashlib.sha256(items.read_bytes()).hexdigest() and meta["items_rows"] == len(big)
    rows2, meta2 = RUN.load_rows(items, items, frozen_path, "TEST")
    assert len(rows2) == 2 * len(big) and meta2["sam_items_rows"] == len(big)


def test_scoring_changes_neither_the_rows_nor_the_frozen_file_it_is_given(big, frozen):
    rows, fz = big.copy(deep=True), copy.deepcopy(frozen)
    VT.score_items(rows, fz, "TEST", pops=["all"])
    pd.testing.assert_frame_equal(rows, big)
    assert fz == frozen


def test_progress_callback_reports_every_non_empty_context(big, frozen):
    msgs = []
    r = VT.score_items(big, frozen, "TEST", progress=msgs.append)
    ok = [c for c in r["contexts"] if c.get("n_rows")]
    assert msgs == [f"{c['masks']} {c['rung']} {c['capture']} {c['pop']}: {c['n_rows']} rows" for c in ok] and len(ok) == 19


def test_command_line_score_writes_the_tables_and_checks_the_scene_categories(tmp_path, hand, frozen, hand_res):
    items, out, split_file = tmp_path / "items.csv", tmp_path / "out", tmp_path / "split.tsv"
    hand.to_csv(items, index=False)
    split_table_of(hand).to_csv(split_file, sep="\t", index=False)
    p = write_frozen(tmp_path, lambda j: j["set"].update(split_file=str(split_file)))      # the CLI reads the split file named in the frozen file
    fz = VT.load_frozen(p)
    assert RUN.main(["score", "--items", str(items), "--split", "TEST", "--out-dir", str(out), "--frozen", str(p), "--title", "hand title"]) == 0
    assert {q.name for q in out.iterdir()} == {"arms.csv", "comparisons.csv", "per_item.csv", "statements.json", "contexts.json", "meta.json", "report.md"}
    arms = pd.read_csv(out / "arms.csv")
    assert len(arms) == len(VT.arms_table(hand_res)) == 2 * 2 * len(ARMS_T0) and set(arms["arm"]) == set(ARMS_T0)
    meta = json.loads((out / "meta.json").read_text())
    assert meta["frozen_sha256"] == fz["sha256"] and meta["items_sha256"] == hashlib.sha256(items.read_bytes()).hexdigest() and (meta["B"], meta["seed"], meta["split"]) == (B_SYN, SEED_SYN, "TEST")
    assert (out / "report.md").read_text().startswith("# hand title\n") and len(json.loads((out / "statements.json").read_text())) == len(hand_res["statements"])
    got = arms.set_index(["pop", "arm", "sensor"])
    for a in ("R0", "C2"):
        assert got.loc[("all", a, "ip"), "median_ape"] == pytest.approx(HAND_LITERALS[a]["ip"][1]) and got.loc[("all", a, "v3b"), "score"] == pytest.approx(HAND_SCORE[a])
    cc = json.loads((out / "contexts.json").read_text())["counts"]["category_check"]       # the scorer ran with the split table
    assert cc == {"rows": 16, "scenes": 8, "categories": 4, "rows_named_food": 0}
    with pytest.raises(PermissionError):                                                      # TEST rows scored as DEV: the gate
        RUN.main(["score", "--items", str(items), "--split", "DEV", "--out-dir", str(tmp_path / "o2"), "--frozen", str(p)])
    split_table_of(hand).iloc[1:].to_csv(split_file, sep="\t", index=False)                  # a scene that is not in the split file: the scorer refuses
    with pytest.raises(ValueError, match="not in the split file"):
        RUN.main(["score", "--items", str(items), "--split", "TEST", "--out-dir", str(tmp_path / "o3"), "--frozen", str(p)])
    assert not (tmp_path / "o3").exists()


# ============================================================================================================================ the tables and the markdown report (m)
def test_arms_table_and_comparisons_table_hold_every_number_of_the_result(res):
    df = VT.arms_table(res)
    assert len(df) == sum(len(r["per_sensor"]) for r in res["arms"]) and set(df["arm"]) == set(ARMS_T0) | set(ARMS_T26)
    need = ["masks", "rung", "capture", "pop", "arm", "label", "role", "sensor"] + [f"{k}{x}" for k in ("median_ape", "signed_median", "p90_ape", "mean_ape") for x in ("", "_lo", "_hi")] + ["n", "n_scenes", "n_categories", "score", "score_lo", "score_hi", "g1", "g2_violations"]
    assert [c for c in need if c not in df.columns] == []
    rec = {(x["masks"], x["rung"], x["capture"], x["pop"], x["arm"], x["sensor"]): x for x in df.to_dict("records")}
    assert len(rec) == len(df)
    for r in res["arms"]:
        for s, p in r["per_sensor"].items():
            row = rec[(r["masks"], r["rung"], r["capture"], r["pop"], r["arm"], s)]
            assert (row["label"], row["role"], bool(row["g1"])) == (r["label"], r["role"], r["g1"])
            assert (pd.isna(row["g2_violations"]) and r["g2_violations"] is None) or row["g2_violations"] == r["g2_violations"]
            for k, v in p.items():
                assert_close(row[k], v, f"{r['arm']} {s} {k}")
            for k in ("score", "score_lo", "score_hi"):
                assert_close(row[k], r[k], f"{r['arm']} {s} {k}")
    ct = VT.comparisons_table(res)
    assert len(ct) == len(res["comparisons"]) == 6 * 6 and list(ct["name"][:6]) == ["C1-R0", "C1-C2", "C2-R0", "C3-C1", "C4-C1", "C5-C1"]
    for x, row in zip(res["comparisons"], ct.to_dict("records")):
        assert (row["masks"], row["rung"], row["capture"], row["pop"], row["name"], row["a"], row["b"], bool(row["primary"])) == (x["masks"], x["rung"], x["capture"], x["pop"], x["name"], x["a"], x["b"], x["primary"])
        for k in ("diff", "lo", "hi"):
            assert_close(row[k], x[k])
        for s in SENSORS:
            for k in ("diff", "lo", "hi"):
                assert_close(row[f"diff_{s}" + ("" if k == "diff" else f"_{k}")], x["per_sensor"][s][k])


def _md_row(r: dict) -> str:
    f1 = lambda x: f"{x:.1f}"                                                                 # noqa: E731
    f1s = lambda x: f"{x:+.1f}"                                                               # noqa: E731
    ip, v3 = r["per_sensor"]["ip"], r["per_sensor"]["v3b"]
    return (f"| {r['arm']} | {r['label'].replace('|', '/')} | {f1(r['score'])} [{f1(r['score_lo'])}, {f1(r['score_hi'])}] | {f1(ip['median_ape'])} [{f1(ip['median_ape_lo'])}, {f1(ip['median_ape_hi'])}] | "
            f"{f1(v3['median_ape'])} [{f1(v3['median_ape_lo'])}, {f1(v3['median_ape_hi'])}] | {f1s(ip['signed_median'])} / {f1s(v3['signed_median'])} | {f1(ip['p90_ape'])} / {f1(v3['p90_ape'])} | "
            f"{f1(ip['mean_ape'])} / {f1(v3['mean_ape'])} | {'yes' if r['g1'] else 'no'} | {r['g2_violations'] if r['g2_violations'] is not None else ''} |")


def _md_statement(x: dict) -> str:
    f1 = lambda v: f"{v:.1f}"                                                                 # noqa: E731
    f1s = lambda v: f"{v:+.1f}"                                                               # noqa: E731
    if x["statement"] == "a":
        return (f"* (a) {x['arm']}, {x['masks']} masks ({x['label']}), population {x['pop']}: score {f1(x['score'])}, upper end {f1(x['score_hi'])}, signed median "
                f"{f1s(x['signed_median']['ip'])} / {f1s(x['signed_median']['v3b'])}: **{x['verdict']}**")
    if x["statement"] == "b":
        return (f"* (b) C1 against the shipped gate, {x['masks']} masks, population {x['pop']}{' (the primary statement)' if x['primary'] else ''}: C1 - R0 = "
                f"{f1s(x['diff'])} [{f1s(x['lo'])}, {f1s(x['hi'])}]: **{x['verdict']}**")
    return f"* (c) C1 against C2, {x['masks']} masks, population {x['pop']}: C1 - C2 = {f1s(x['diff'])} [{f1s(x['lo'])}, {f1s(x['hi'])}]: **{x['verdict']}**"


def test_markdown_report_holds_every_arm_of_every_context_and_the_statements(res, frozen):
    md = VT.to_markdown(res, frozen, "My TEST title")
    assert md.startswith("# My TEST title\n")
    assert (f"Split TEST; frozen file sha256 {frozen['sha256']}; bootstrap B = {B_SYN}, seed {SEED_SYN}, categories as clusters; score = the larger of the two sensors' median APE; "
            f"every interval is a 95 % percentile interval.") in md
    assert f"Population counts of `prepare` (rows of the split / all rows / unscored or dropped): {res['counts']}." in md
    empty = [c for c in res["contexts"] if not c.get("n_rows")]
    assert "Empty contexts (no row): " + ", ".join(f"{c['masks']}/{c['rung']}/{c['capture']}/{c['pop']}" for c in empty) in md
    sections = md.split("\n## ")[1:]
    assert md.endswith("\n") and all(t.endswith("\n") for t in sections)                        # a blank line closes every table and the file ends with a newline
    stat_section = sections.pop()
    assert stat_section.startswith("Statements (A7 item 5)")
    heads = [re.match(r"(\w+) masks, rung (\w+), capture (\w+), population (\w+) \(", s_).groups() for s_ in sections]          # (masks, rung, capture, pop) in the order of the report
    got = dict(zip(heads, sections))
    ok = [c for c in res["contexts"] if c.get("n_rows")]
    assert len(sections) == len(ok) == 19 and set(heads) == {(c["masks"], c["rung"], c["capture"], c["pop"]) for c in ok}
    rank = [(m != "gt", rg != "B", pp != "all", cp) for m, rg, cp, pp in heads]               # the report: gt before sam, rung B first, the population all before ge20, then T0, T2, T6
    assert rank == sorted(rank) and heads[0] == ("gt", "B", "T0", "all")
    for c in ok:
        key = (c["masks"], c["rung"], c["capture"], c["pop"])
        s = got[key]
        thr = "all items" if c["pop"] == "all" else "true volume at least 20.0 mL"
        assert s.startswith(f"{c['masks']} masks, rung {c['rung']}, capture {c['capture']}, population {c['pop']} ({thr}): {c['n_items']} items, {c['n_scenes']} scenes, {c['n_categories']} categories"), key
        assert f"Dropped for a missing F7 volume: {c['n_dropped_missing_f7']}; imputed with the stock volume: {c['counts'] or 'none'}." in s
        rows_md = [r for r in res["arms"] if (r["masks"], r["rung"], r["capture"], r["pop"]) == key]
        assert [_md_row(r) for r in rows_md] == [ln for ln in s.split("\n") if ln.startswith("| ") and ln.split(" | ")[0][2:] in {r["arm"] for r in rows_md} and ln.count(" | ") >= 9], key    # every arm, in the order of the file
        cm = [x for x in res["comparisons"] if (x["masks"], x["rung"], x["capture"], x["pop"]) == key]
        assert ("Paired differences of the score (first minus second, same items, same draws; negative = the first is better; `*` = the interval excludes 0):" in s) == bool(cm)
        for x in cm:
            star = "*" if (x["hi"] < 0 or x["lo"] > 0) else ""
            assert (f"| {x['name']}{' (primary)' if x['primary'] else ''} | {x['diff']:+.1f} [{x['lo']:+.1f}, {x['hi']:+.1f}]{star} | "
                    f"{x['per_sensor']['ip']['diff']:+.1f} [{x['per_sensor']['ip']['lo']:+.1f}, {x['per_sensor']['ip']['hi']:+.1f}] / "
                    f"{x['per_sensor']['v3b']['diff']:+.1f} [{x['per_sensor']['v3b']['lo']:+.1f}, {x['per_sensor']['v3b']['hi']:+.1f}] |") in s, (key, x["name"])
    assert [ln for ln in stat_section.split("\n") if ln.startswith("* (")] == [_md_statement(x) for x in res["statements"]]
    assert sum("(the primary statement)" in ln for ln in stat_section.split("\n")) == 2


def test_markdown_star_marks_exactly_the_intervals_that_exclude_zero(res, frozen):
    r = copy.deepcopy(res)
    key = ("gt", "B", "T0", "all")
    cms = [x for x in r["comparisons"] if (x["masks"], x["rung"], x["capture"], x["pop"]) == key][:5]
    for x, (lo, hi) in zip(cms, [(-3.0, 0.0), (0.0, 3.0), (0.5, 2.0), (-3.0, -0.25), (-1.0, 1.0)]):             # an end exactly at 0 includes 0; 0.5 above 0 excludes it on the worsening side
        x["lo"], x["hi"] = lo, hi
    sec = next(t for t in VT.to_markdown(r, frozen, "t").split("\n## ") if t.startswith("gt masks, rung B, capture T0, population all ("))
    for x, star in zip(cms, ["", "", "*", "*", ""]):
        assert f"| {x['name']}{' (primary)' if x['primary'] else ''} | {x['diff']:+.1f} [{x['lo']:+.1f}, {x['hi']:+.1f}]{star} | " in sec, (x["name"], star)


# ============================================================================================================================ the regression test (n): the identity gate on the committed DEV rows
@pytest.mark.skipif(not GT_ITEMS.exists(), reason="results/voldial/round2b/r2b_items.csv is not in this checkout")
def test_identity_gate_on_the_committed_dev_rows(tmp_path, monkeypatch):
    monkeypatch.chdir(REPO)                                                                   # the gate reads results/voldial/round2a|2b/tables relative to the repository root
    out = RUN.identity(FROZEN_SRC, GT_ITEMS, SAM_ITEMS if SAM_ITEMS.exists() else None, tmp_path / "identity.json")
    assert out["identity_pass"] is True and out["n_required"] == 12 and out["n_required_pass"] == 12
    assert [c["name"] for c in out["checks"] if c["required"] and not c["pass"]] == []
    if SAM_ITEMS.exists():
        assert out["n_checks"] == 28 and out["n_info"] == 16 and out["n_info_pass"] == 16 and max(c.get("max_abs_diff", 0.0) for c in out["checks"]) <= 1e-9
    assert json.loads((tmp_path / "identity.json").read_text())["identity_pass"] is True
