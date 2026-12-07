"""docs/FULL_PLATES.md, stage 1: does the owner's blend C1 (BL|w0.75: log V = 0.75 log F(Vp) + 0.25 log F(Vc), F(v) = max(v, 1 mL)) carry over from single foods to full plates when the masks are the
true ones?  Arithmetic over item rows that exist (the rows of the size-policy study, ground-truth masks, oracle names, rung B); no scan is run, no cluster is used.  numpy / pandas only.

    python -m eval.fullplates_blend slim       the only stage that reads the two source files: results/fullplates/stage1/rows_slim.csv.gz and SOURCES.json
    python -m eval.fullplates_blend identity   declaration 0.5: the published P0 / P1 numbers reproduced from the slim rows -> identity.json (no blend is computed here)
    python -m eval.fullplates_blend core       0.3, 0.4, 0.6 Q1 and Q2: the numbers of the rule and the score interval -> core.json (refuses unless identity.json is committed and passed)
    python -m eval.fullplates_blend tables     per cell and per stratum tables with intervals -> cells.csv, strata_band.csv, strata_path.csv, strata_nbr.csv
    python -m eval.fullplates_blend plates     per-plate totals -> plates.csv
    python -m eval.fullplates_blend repeat     repeat captures -> repeat.csv
    python -m eval.fullplates_blend thick      Q4, equivalent thickness -> thickness.csv
    python -m eval.fullplates_blend seeds --cluster family|scene   the 100-seed read-out of the interval of condition 1 -> seeds_cond1_<cluster>.csv
    python -m eval.fullplates_blend decide     the rule of 0.6 applied mechanically -> decision.json, TABLES.md
    python -m eval.fullplates_blend doc        pastes the blocks of TABLES.md into docs/FULL_PLATES.md (between the <!-- block: NAME --> markers)
    python -m eval.fullplates_blend hold       the one scoring of the HOLD items (refuses unless the decision record is committed; runs once) -> hold_*.csv, hold.json, blocks appended to TABLES.md
    python -m eval.fullplates_blend addendum   facts about set D (shared family units, the HOLD-family item), no arm computed; runs once, after `hold` -> addendum_D.json, ADDENDUM.md
Run from `pipeline/` (or with PYTHONPATH=pipeline).  After `slim` every stage reads only rows_slim.csv.gz, the published tables under results/sizepolicy/ and the HOLD list of results/frozen2/.

Reused, not re-implemented: eval.voldial_r2a.log_blend (the blend), eval.size_policy (floor, apply, ape, signed), eval.size_policy_study (the bands, the cluster draws, TableBoot, the paired medians),
eval.size_policy_report (the error and interval tables), eval.size_policy_run (the FIT-rows hash, the three-capture plates), eval.szp_meta (family and HOLD join).
Arms (0.3): R0 = Vs, CV = Vc, C2 = Vp (all three unfloored), C1 = log_blend(Vp, Vc, 0.75); read-outs BL25 / BL50 (same function) and P4 with the deployed parameters (sets C and D only).
Nothing here is fitted on plates.  The HOLD items are dropped right after the load (counts only) and are read again only by the `hold` stage.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from eval import size_policy as SP
from eval import size_policy_report as RP
from eval import size_policy_run as RUN
from eval import size_policy_study as SS
from eval import szp_meta as META
from eval.voldial_common import check_scene
from eval.voldial_r2a import log_blend

REPO = Path(__file__).resolve().parents[2]
SRC = Path("/home/nate/data/foodseg_main/sizepolicy")
ITEM_FILES = (SRC / "collect/ACD_items.csv", SRC / "collect/B_items.csv")
META_CHECK_FILE = SRC / "joined/ACD_items_meta.csv"
TRAIN_SUMMARY = SRC / "traincap_summary.json"
PUB = REPO / "results/sizepolicy"
OUT = REPO / "results/fullplates/stage1"
DOC = REPO / "docs/FULL_PLATES.md"
DECL_SHA256 = "070a8eed147814fa7fc899805202a5b37baa37098e5a7032e81774a9416c0cbe"       # DECL_STAGE1.md of the planner, section 0 of the document
CODE_FILES = ("pipeline/eval/fullplates_blend.py", "pipeline/tests/test_fullplates_blend.py")

# ------------------------------------------------------------------ declared constants (docs/FULL_PLATES.md section 0)
W_C1, W_BL25, W_BL50 = 0.75, 0.25, 0.5                       # 0.3: C1 and the two read-outs, same function
ARMS = ("R0", "CV", "C2", "C1")
READ_ARMS = ("BL25", "BL50")
FOCUS = ("R0", "C2", "C1")                                   # arms that get intervals (the others are read-outs)
REFS = ("R0", "C2")                                          # the references of the paired differences
BIG_ML = SS.BIG_ML                                           # 80 mL: condition 3 and expectation (d)
SMALL_ML = SS.BAND_EDGES[0]                                  # 10 mL: expectation (c)
G4_PP = 1.0                                                  # Q1: C1 not worse than R0 by more than this many points on the validation plates
COND3_PP = 1.0                                               # condition 3, same limit at 80 mL and above
ABS_BOUND_PCT = SS.GUARD_SIGNED_PCT                          # the absolute bound of guard 4 of SIZE_POLICY 0.8, reported next to condition 4
TOL = SS.TOL                                                 # 1e-9, SIZE_POLICY A4 (7): a comparison at a limit is inclusive with this tolerance
B_DEFAULT = SS.B_DEFAULT                                     # 10 000
SEED_FAMILY, SEED_SCENE = SS.SEED_FAMILY, SS.SEED_SCENE      # 20261204, 20261205
SEEDS_100 = tuple(range(20270001, 20270101))                 # 0.4: the 100 other seeds
SCORE_TABLES = SS.SCORE_TABLES                               # T2 iphone_v2 and T2 lidar_v3b nominal (0.6 Q2)
SENSORS = ("ip", "v3b")
P4_FILE = PUB / "deployed_params.json"
H_RATIO_MAX = 1.5                                            # the worker's reading of "roughly constant" (0.7 (f) gives no number), fixed before the Q4 table was computed: max / min of the band medians
H_BANDS = ("10-20", "20-40", "40-80")                        # the bands of 0.7 (f)
LIMIT_SENTENCE = "the only weighed real foods do not support the blend over the shipped gate."     # 0.6: every report of C1 must state it
CELLS = ("A_T0_ip", "A_T2_ip", "A_T2_v3b", "B_T0_ip", "B_T2_ip", "B_T0_v3b", "B_T2_v3b", "C_T2_ip", "C_R2_ip", "C_R3_ip", "D_T0_ip", "D_T2_ip")
FIT_UNITS = (("T2", "ip"), ("T2", "v3b"), ("T0", "ip"), ("T0", "v3b"))
STRATA_UNITS = ("FIT_T2_ip", "FIT_T2_v3b", "FIT_T0_ip", "FIT_T0_v3b", "C_T2_ip", "D_T0_ip", "D_T2_ip")
HOLD_CELLS = ("A_T0_ip", "A_T2_ip", "A_T2_v3b")              # the cells of the HOLD stage
EXPECT_COLLECTED = {"D_T0_ip": 66, "D_T2_ip": 66, "C_T2_ip": 381, "C_R2_ip": 371, "C_R3_ip": 372, "A_T0_ip": 1209, "A_T2_ip": 1208, "A_T2_v3b": 1207,
                    "B_T0_ip": 397, "B_T2_ip": 397, "B_T0_v3b": 397, "B_T2_v3b": 397}                      # INVENTORY.md section 1.1
SLIM_COLS = ("celltag", "set", "capture", "sensor", "scene", "item_id", "family", "category", "name", "hold", "recipe", "scored", "n_gt", "true_vol_ml", "geom_vol_ml", "dual_v_stock",
             "dual_v_carve", "dual_v_plane", "dual_path_plane", "f_footprint_cm2", "height_med_mm", "f_height_mm", "f_sl_dish_dz_mm", "f_x_n_nbr", "touch")
PAIRS = (("C1", "R0"), ("C1", "C2"), ("C2", "R0"), ("CV", "R0"), ("BL25", "R0"), ("BL50", "R0"), ("C1", "CV"))
DISH = ("all", "at floor", "above floor", "missing")


def _fail(msg: str):
    raise SystemExit("REFUSED: " + msg)


# ------------------------------------------------------------------ arms and per-item statistics
def arm_volumes(vs, vc, vp, p4: dict | None = None) -> dict:
    """The arms of 0.3 for item vectors: R0 = Vs, CV = Vc, C2 = Vp (unfloored), C1 / BL25 / BL50 = eval.voldial_r2a.log_blend(Vp, Vc, w) (floored at 1 mL inside the blend), P4 with `p4` (deployed
    parameters; eval.size_policy.apply).  A non-finite volume is an error (the study imputes none: the published rows hold none)."""
    vs, vc, vp = (np.asarray(x, float) for x in (vs, vc, vp))
    for name, x in (("Vs", vs), ("Vc", vc), ("Vp", vp)):
        if not np.isfinite(x).all():
            raise ValueError(f"non-finite {name}: the arms impute nothing")
    out = {"R0": vs, "CV": vc, "C2": vp, "C1": log_blend(vp, vc, W_C1), "BL25": log_blend(vp, vc, W_BL25), "BL50": log_blend(vp, vc, W_BL50)}
    if p4 is not None:
        out["P4"] = SP.apply("P4", p4, vs, vc, vp)
    return out


def frame_arms(df: pd.DataFrame, p4: dict | None = None) -> dict:
    return arm_volumes(df["geom_vol_ml"].to_numpy(float), df["dual_v_carve"].to_numpy(float), df["dual_v_plane"].to_numpy(float), p4)


def item_stats(v, vt) -> dict:
    """0.4 per cell and arm: n, median APE (headline), signed median, mean APE, mean signed, p90 of the APE, share of items with APE <= 10 %."""
    e, s = SP.ape(v, vt), SP.signed(v, vt)
    return {"n": int(len(e)), "median_ape": float(np.median(e)), "median_signed": float(np.median(s)), "mean_ape": float(np.mean(e)), "mean_signed": float(np.mean(s)),
            "p90_ape": float(np.percentile(e, 90)), "share_ape_le_10": float(np.mean(e <= 10.0))}


def band_index(vt) -> np.ndarray:
    """Size band of the TRUE volume: [0, 10) 0, [10, 20) 1, [20, 40) 2, [40, 80) 3, [80, inf) 4 (an edge goes to the upper band)."""
    return SS.band_index(vt)


def band_labels(vt) -> np.ndarray:
    return np.array(SS.BAND_LABELS)[band_index(vt)]


def arm_score(table_medians) -> float:
    """0.6 Q2: the score of an arm = the LARGER of its median APEs on the two T2 tables (iphone_v2, lidar_v3b nominal)."""
    return float(max(table_medians))


def plate_totals(scene, v, vt) -> pd.DataFrame:
    """0.4 per plate: total-volume APE = 100 |sum V / sum Vt - 1| over the scored items of the plate, and its signed version; one row per scene, sorted."""
    d = pd.DataFrame({"scene": np.asarray(scene).astype(str), "v": np.asarray(v, float), "vt": np.asarray(vt, float)})
    g = d.groupby("scene", sort=True).agg(n_items=("v", "size"), v_sum=("v", "sum"), vt_sum=("vt", "sum")).reset_index()
    ratio = g["v_sum"] / g["vt_sum"] - 1.0
    g["ape"] = 100.0 * np.abs(ratio)
    g["signed"] = 100.0 * ratio
    return g


def repeat_spread(vols) -> np.ndarray:
    """0.6 Q3 repeat captures: rows = items, columns = the captures of the same item; per item the largest absolute log-ratio between two captures = max - min of ln F(V) (the floor of 1 mL keeps
    a zero volume finite)."""
    L = np.log(SP.floor(np.asarray(vols, float)))
    return L.max(axis=1) - L.min(axis=1)


def equivalent_thickness(v, vt, area_cm2) -> np.ndarray:
    """0.6 Q4: d = 10 (V - Vt) / A in mm, V and Vt in mL (cm^3), A in cm^2."""
    return 10.0 * (np.asarray(v, float) - np.asarray(vt, float)) / np.asarray(area_cm2, float)


# ------------------------------------------------------------------ rows: slim file, HOLD split, units
def sha256_file(p) -> str:
    return RUN.sha256_file(Path(p))


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def read_slim(path: Path = None) -> pd.DataFrame:
    path = Path(path or (OUT / "rows_slim.csv.gz"))
    df = pd.read_csv(path, low_memory=False, float_precision="round_trip", dtype={"scene": str, "family": str, "category": str, "name": str, "recipe": str, "celltag": str, "set": str, "capture": str, "sensor": str})
    missing = [c for c in SLIM_COLS if c not in df.columns]
    if missing:
        raise KeyError(f"rows_slim.csv.gz lacks the columns {missing}")
    df["scored"] = df["scored"].astype(bool)
    return df


def check_counts(df: pd.DataFrame) -> dict:
    """The rows per cell against the inventory table (INVENTORY.md 1.1): D 66 / 66, C 381 / 371 / 372, A 1209 / 1208 / 1207, B 397 per cell; and no scene in the forbidden range of CONFIRM-2."""
    got = {k: int(v) for k, v in df.groupby("celltag").size().items()}
    if got != EXPECT_COLLECTED:
        raise ValueError(f"rows per cell {got} differ from the inventory {EXPECT_COLLECTED}")
    for sc in sorted(set(df["scene"].astype(str))):
        check_scene(sc)
    return got


def split_hold(df: pd.DataFrame, names) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(rest, hold): `hold` = the rows whose family UNIT is one of the HOLD names (any set, SIZE_POLICY A4 (3)), `rest` = every other row.  A stored `hold` column must agree with the names."""
    names = set(map(str, names))
    is_hold = df["family"].astype(str).isin(names).to_numpy()
    if "hold" in df and not np.array_equal(is_hold, df["hold"].astype(int).to_numpy() == 1):
        raise ValueError("the stored hold flag disagrees with the HOLD family list")
    return df[~is_hold].reset_index(drop=True), df[is_hold].reset_index(drop=True)


def add_strata(df: pd.DataFrame) -> pd.DataFrame:
    """Strata columns (0.4): band (true volume), path (gate path of the plate, dual_path_plane), nbr (neighbour: f_x_n_nbr > 0), dish (f_sl_dish_dz_mm at its 5 mm floor, above it, or missing)."""
    d = df.reset_index(drop=True).copy()
    d["band"] = pd.Categorical(band_labels(d["true_vol_ml"].to_numpy(float)), categories=list(SS.BAND_LABELS), ordered=True)
    d["path"] = np.where(d["dual_path_plane"].astype(int) == 1, "plane", "carve")
    d["nbr"] = np.where(d["f_x_n_nbr"].astype(float) > 0, "with neighbour", "alone")
    dz = d["f_sl_dish_dz_mm"].to_numpy(float)
    d["dish"] = np.where(~np.isfinite(dz), "missing", np.where(dz == 5.0, "at floor", "above floor"))
    return d


class Rows:
    """`df` = the usable rows OUTSIDE the HOLD families (the rows of every table before the HOLD stage); `hold` = the usable HOLD rows, or None unless asked for; `summary` = counts."""

    def __init__(self, df: pd.DataFrame, hold: pd.DataFrame | None, summary: dict):
        self.df, self.hold, self.summary = df, hold, summary
        self.fit = df[df["set"].isin(["A", "B"])].reset_index(drop=True)
        self.units = make_units(df)


def make_units(df: pd.DataFrame) -> dict:
    """{name: rows}: every cell (celltag) and the pooled FIT rows (sets A and B) of the four (capture, sensor) tables."""
    out = {}
    for c in CELLS:
        out[c] = df[df["celltag"] == c].reset_index(drop=True)
    fit = df[df["set"].isin(["A", "B"])]
    for cap, sen in FIT_UNITS:
        out[f"FIT_{cap}_{sen}"] = fit[(fit["capture"] == cap) & (fit["sensor"] == sen)].reset_index(drop=True)
    return out


def load_rows(path: Path = None, keep_hold: bool = False, repo: Path = REPO) -> Rows:
    allr = read_slim(path)
    check_counts(allr)
    names = META.hold_list(repo)
    rest, hold = split_hold(allr, names)
    use, hold_use = SS.usable(rest), SS.usable(hold)
    if use.duplicated(["celltag", "scene", "item_id"]).any():
        raise ValueError("duplicate (cell, scene, item) rows")
    if (use.groupby("scene")["set"].nunique() > 1).any():
        raise ValueError("a scene id occurs in two sets")
    if set(use["family"].astype(str)) & set(names):
        raise ValueError("a HOLD family is among the rows of the decision")
    cells = {}
    for tag in CELLS:
        c = allr["celltag"] == tag
        u = use["celltag"] == tag
        cells[tag] = {"collected": int(c.sum()), "hold": int((hold["celltag"] == tag).sum()), "usable": int(u.sum()), "plates": int(use.loc[u, "scene"].nunique()),
                      "families": int(use.loc[u, "family"].nunique())}
    summary = {"rows_collected": int(len(allr)), "rows_hold_family": int(len(hold)), "rows_usable": int(len(use)), "hold_families": list(names), "cells": cells,
               "fit_rows": int(use["set"].isin(["A", "B"]).sum()), "fit_families": int(use.loc[use["set"].isin(["A", "B"]), "family"].nunique()),
               "scenes_by_set": {s: int(g["scene"].nunique()) for s, g in use.groupby("set")}, "dropped_unusable": int(len(rest) - len(use))}
    return Rows(add_strata(use), add_strata(hold_use) if keep_hold else None, summary)


def p4_params() -> dict:
    return json.loads(P4_FILE.read_text())["P4"]


def unit_arms(name: str, df: pd.DataFrame) -> dict:
    """The arms of one unit; P4 (the deployed parameters, fitted on the FIT rows) only on the sets C and D."""
    return frame_arms(df, p4_params() if name.startswith(("C_", "D_")) else None)


# ------------------------------------------------------------------ tables and intervals (paired: the same draws for every arm)
def stats_table(df: pd.DataFrame, outs: dict, arms, by) -> pd.DataFrame:
    """One row per (group, arm): n_scenes, n_families, the item statistics of 0.4 and the point difference of the median APE to R0."""
    by = list(by)
    vt = df["true_vol_ml"].to_numpy(float)
    rows = []
    for key, g in df.groupby(by, sort=True, dropna=False, observed=True):
        key = key if isinstance(key, tuple) else (key,)
        ix = g.index.to_numpy()
        med = {a: float(np.median(SP.ape(outs[a][ix], vt[ix]))) for a in arms}
        for a in arms:
            r = {**dict(zip(by, key)), "policy": a, "n_scenes": int(g["scene"].nunique()), "n_families": int(g["family"].nunique())}
            r.update(item_stats(outs[a][ix], vt[ix]))
            r["d_median_vs_R0"] = med[a] - med["R0"] if "R0" in med else float("nan")
            rows.append(r)
    return pd.DataFrame(rows)


def interval_table(df: pd.DataFrame, outs: dict, by, B: int = B_DEFAULT, focus=FOCUS, refs=REFS) -> pd.DataFrame:
    """stats_table plus the percentile intervals of eval.size_policy_report.add_intervals for the focus arms under scene clusters (seed 20261205) and family clusters (seed 20261204): the interval of
    the median APE and of its paired difference to the references; ONE Draws object per cluster kind serves every arm and every group, so the differences are paired.  Column `arm`."""
    df = df.reset_index(drop=True)
    arms = list(outs)
    st = stats_table(df, outs, arms, by)
    for cluster, seed in (("scene", SEED_SCENE), ("family", SEED_FAMILY)):
        draws = SS.Draws(df[cluster].astype(str), B, seed)
        st = RP.add_intervals(st, df, outs, by, tuple(f for f in focus if f in outs), draws, cluster, refs=tuple(r for r in refs if r in outs))
    return st.rename(columns={"policy": "arm"})


def score_block(fit: pd.DataFrame, outs: dict, pairs=PAIRS, B: int = B_DEFAULT, seeds=(SEED_FAMILY, SEED_SCENE)) -> dict:
    """The selection score of every arm in `outs` (the larger of its two T2 medians, no fit) with family- and scene-clustered intervals, and the paired differences for `pairs` (a, b): score(a) -
    score(b).  `fit` = ALL the rows of the population (T0 and T2, both sensors: the label sets of the draws are those of the published run, SIZE_POLICY selection_context); the draws are made once per
    cluster kind and serve every arm and both tables of a replicate."""
    vt = fit["true_vol_ml"].to_numpy(float)
    tabs = [f"{c}/{s}" for c, s in SCORE_TABLES]
    med = {a: {f"{c}/{s}": float(np.median(SP.ape(o[m], vt[m]))) for c, s in SCORE_TABLES for m in [SS.table_mask(fit, c, s)]} for a, o in outs.items()}
    res = {"tables": tabs, "table_medians": med, "score": {a: arm_score([med[a][t] for t in tabs]) for a in outs}, "score_ci": {}, "table_ci": {}, "diff": {},
           "B": int(B), "seeds": {"family": seeds[0], "scene": seeds[1]}}
    for cluster, seed in zip(("family", "scene"), seeds):
        draws = SS.Draws(fit[cluster].astype(str), B, seed)
        tb = SS.TableBoot(fit, outs, draws, cluster, SCORE_TABLES, policies=list(outs))
        res["score_ci"][cluster] = {a: tb.score_ci(a) for a in outs}
        res["table_ci"][cluster] = {a: {f"{c}/{s}": tb.table_ci(a, c, s) for c, s in SCORE_TABLES} for a in outs}
        res["diff"][cluster] = {f"{a}-{b}": tb.score_diff(a, b) for a, b in pairs if a in outs and b in outs}
    return res


def seed_readout(fit: pd.DataFrame, outs: dict, cluster: str, seeds=SEEDS_100, B: int = B_DEFAULT, a: str = "C1", b: str = "R0") -> pd.DataFrame:
    """The interval of score(a) - score(b) under `cluster` clusters at every seed of `seeds`: per seed the point value, the interval and whether it excludes 0."""
    rows = []
    for s in seeds:
        draws = SS.Draws(fit[cluster].astype(str), B, s)
        tb = SS.TableBoot(fit, {a: outs[a], b: outs[b]}, draws, cluster, SCORE_TABLES, policies=[a, b])
        d = tb.score_diff(a, b)
        rows.append({"seed": int(s), "cluster": cluster, "diff": d["diff"], "lo": d["lo"], "hi": d["hi"]})
    df = pd.DataFrame(rows)
    df["upper_below_0"] = df["hi"] < 0
    df["lower_above_0"] = df["lo"] > 0
    df["excludes_0"] = df["upper_below_0"] | df["lower_above_0"]
    return df


def seed_counts(df: pd.DataFrame) -> dict:
    return {"n_seeds": int(len(df)), "upper_below_0": int(df["upper_below_0"].sum()), "lower_above_0": int(df["lower_above_0"].sum()), "excludes_0": int(df["excludes_0"].sum()),
            "straddles_0": int((~df["excludes_0"]).sum()), "hi_min": float(df["hi"].min()), "hi_max": float(df["hi"].max()), "lo_min": float(df["lo"].min()), "lo_max": float(df["lo"].max())}


def plates_table(df: pd.DataFrame, outs: dict, B: int = B_DEFAULT) -> pd.DataFrame:
    """Per-plate totals of one unit (0.4): per group of plates (all, carve plates, plane plates) and arm: n plates, median total APE with its scene-cluster interval, median signed total error, mean
    total APE, and the paired differences of the median total APE to R0 and C2 (the plates are the clusters; one Draws object for every arm and group)."""
    df = df.reset_index(drop=True)
    pt = {a: plate_totals(df["scene"], o, df["true_vol_ml"]) for a, o in outs.items()}
    scenes = pt["R0"]["scene"].to_numpy()
    path = df.groupby(df["scene"].astype(str))["dual_path_plane"].agg(["min", "max"]).loc[scenes]
    if (path["min"] != path["max"]).any():
        raise ValueError("a plate has items on both gate paths")
    draws = SS.Draws(scenes, B, SEED_SCENE)
    idx = draws.index(scenes)
    p = path["min"].to_numpy(int)
    rows = []
    for gname, m in (("all", np.ones(len(scenes), bool)), ("carve plates", p == 0), ("plane plates", p == 1)):
        if not m.any():
            continue
        for a in outs:
            e, s = pt[a]["ape"].to_numpy()[m], pt[a]["signed"].to_numpy()[m]
            ci = SS.median_ci(e, idx[m], draws)
            r = {"group": gname, "arm": a, "n_plates": int(m.sum()), "n_items": int(pt[a]["n_items"].to_numpy()[m].sum()), "median_ape": ci["median"], "ape_scn_lo": ci["lo"], "ape_scn_hi": ci["hi"],
                 "median_signed": float(np.median(s)), "mean_ape": float(np.mean(e))}
            for ref in REFS:
                if ref != a and a in FOCUS:
                    d = SS.paired_median_diff(e, pt[ref]["ape"].to_numpy()[m], idx[m], draws)
                    r[f"d_{ref}"], r[f"d_{ref}_scn_lo"], r[f"d_{ref}_scn_hi"] = d["diff"], d["lo"], d["hi"]
            rows.append(r)
    return pd.DataFrame(rows)


def repeat_table(rep: pd.DataFrame, plates3, p4: dict | None, B: int = B_DEFAULT, captures=("T2", "R2", "R3")) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Repeat captures (0.6 Q3): the validation plates with three captures, the items found in all three; per arm the median over items of the largest absolute log-ratio between two captures, with
    scene- and family-cluster intervals and the paired differences to R0 and C2 (one Draws object per cluster kind).  Returns (summary per arm, the per-item spreads)."""
    d = rep[rep["capture"].isin(captures) & rep["scene"].isin(set(plates3))].reset_index(drop=True)
    key = d["scene"].astype(str) + ":" + d["item_id"].astype(int).astype(str)
    if key.groupby([key, d["capture"]]).size().max() > 1:
        raise ValueError("an item occurs twice in one capture")
    have = pd.DataFrame({"key": key, "cap": d["capture"]}).groupby("key")["cap"].agg(lambda s: set(s) >= set(captures))
    keep = key.isin(have[have].index).to_numpy()
    d, key = d[keep].reset_index(drop=True), key[keep].reset_index(drop=True)
    vt = d.groupby(key)["true_vol_ml"].agg(["min", "max"])
    if float((vt["max"] - vt["min"]).max()) > 1e-6:
        raise ValueError("an item's true volume differs between the captures")
    outs = frame_arms(d, p4)
    keys = vt.index.to_numpy()
    scene = np.array([k.split(":")[0] for k in keys])
    fam = d.groupby(key)["family"].first().loc[keys].to_numpy()
    spreads = {}
    for a, o in outs.items():
        wide = pd.DataFrame({"key": key, "cap": d["capture"], "v": o}).pivot(index="key", columns="cap", values="v").loc[keys, list(captures)]
        spreads[a] = repeat_spread(wide.to_numpy(float))
    draws = {"scn": SS.Draws(scene, B, SEED_SCENE), "fam": SS.Draws(fam, B, SEED_FAMILY)}
    idx = {"scn": draws["scn"].index(scene), "fam": draws["fam"].index(fam)}
    rows = []
    for a in outs:
        m = float(np.median(spreads[a]))
        r = {"arm": a, "n_items": int(len(keys)), "n_plates": int(len(set(scene))), "median_spread_ln": m, "median_spread_pct": 100.0 * (float(np.exp(m)) - 1.0), "mean_spread_ln": float(np.mean(spreads[a]))}
        for tag in ("scn", "fam"):
            ci = SS.median_ci(spreads[a], idx[tag], draws[tag])
            r[f"spread_{tag}_lo"], r[f"spread_{tag}_hi"] = ci["lo"], ci["hi"]
            for ref in REFS:
                if ref != a and a in FOCUS:
                    dd = SS.paired_median_diff(spreads[a], spreads[ref], idx[tag], draws[tag])
                    r[f"d_{ref}"], r[f"d_{ref}_{tag}_lo"], r[f"d_{ref}_{tag}_hi"] = dd["diff"], dd["lo"], dd["hi"]
        rows.append(r)
    items = pd.DataFrame({"key": keys, "scene": scene, **{f"spread_{a}": s for a, s in spreads.items()}})
    return pd.DataFrame(rows), items


def thickness_table(df: pd.DataFrame, outs: dict, arms=("C2", "CV")) -> pd.DataFrame:
    """0.6 Q4: the equivalent thickness d in mm per size band (and all bands), dish-offset split (all, at the 5 mm floor, above it, missing) and arm: n, median and quartiles of d; for the same rows the
    signed median and the median APE of the arm (percent) next to it."""
    df = df.reset_index(drop=True)
    area = df["f_footprint_cm2"].to_numpy(float)
    if not (np.isfinite(area) & (area > 0)).all():
        raise ValueError("a footprint is not positive and finite")
    vt = df["true_vol_ml"].to_numpy(float)
    band, dish = df["band"].astype(str).to_numpy(), df["dish"].astype(str).to_numpy()
    rows = []
    for bname in list(SS.BAND_LABELS) + ["all"]:
        mb = np.ones(len(df), bool) if bname == "all" else band == bname
        for dname in DISH:
            m = mb & (np.ones(len(df), bool) if dname == "all" else dish == dname)
            for a in arms:
                r = {"band": bname, "dish": dname, "arm": a, "n": int(m.sum())}
                if m.any():
                    x = equivalent_thickness(outs[a][m], vt[m], area[m])
                    q = np.percentile(x, [25, 50, 75])
                    r.update({"d_q25_mm": float(q[0]), "d_median_mm": float(q[1]), "d_q75_mm": float(q[2]), "signed_median_pct": float(np.median(SP.signed(outs[a][m], vt[m]))),
                              "median_ape_pct": float(np.median(SP.ape(outs[a][m], vt[m])))})
                rows.append(r)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ the rule of 0.6, applied mechanically
def evaluate_rule(inp: dict) -> dict:
    """The four conditions of 0.6 on plain numbers.  inp: g4 {c1, r0} (median APE on the validation plates), cond1 {diff, lo, hi} (score(C1) - score(R0), family-clustered interval),
    big {ip|v3b: {c1, r0}} (median APE at 80 mL and above, T2 FIT rows), bias {ip|v3b: {c1, r0}} (signed medians, T2 FIT rows).  Comparisons at a limit are inclusive with the 1e-9 tolerance
    (SIZE_POLICY A4 (7)); the interval condition is strict (upper end below 0)."""
    g = inp["g4"]
    q1 = {"c1": g["c1"], "r0": g["r0"], "diff": g["c1"] - g["r0"], "limit": G4_PP}
    q1["pass"] = bool(q1["diff"] <= G4_PP + TOL)
    c1 = dict(inp["cond1"])
    c1["pass"] = bool(c1["hi"] < 0)
    c2 = {"pass": q1["pass"]}
    c3 = {}
    for sen in SENSORS:
        b = inp["big"][sen]
        c3[sen] = {"c1": b["c1"], "r0": b["r0"], "diff": b["c1"] - b["r0"], "limit": COND3_PP}
        c3[sen]["pass"] = bool(c3[sen]["diff"] <= COND3_PP + TOL)
    c3["pass"] = all(c3[s]["pass"] for s in SENSORS)
    c4 = {}
    for sen in SENSORS:
        s = inp["bias"][sen]
        c4[sen] = {"signed_c1": s["c1"], "signed_r0": s["r0"], "abs_c1": abs(s["c1"]), "abs_r0": abs(s["r0"])}
        c4[sen]["pass"] = bool(c4[sen]["abs_c1"] <= c4[sen]["abs_r0"] + TOL)
        c4[sen]["abs_bound_c1_pass"] = bool(c4[sen]["abs_c1"] <= ABS_BOUND_PCT + TOL)
        c4[sen]["abs_bound_r0_pass"] = bool(c4[sen]["abs_r0"] <= ABS_BOUND_PCT + TOL)
    c4["pass"] = all(c4[s]["pass"] for s in SENSORS)
    c4["abs_bound_c1_pass"] = all(c4[s]["abs_bound_c1_pass"] for s in SENSORS)
    c4["abs_bound_limit"] = ABS_BOUND_PCT
    flags = {1: c1["pass"], 2: c2["pass"], 3: c3["pass"], 4: c4["pass"]}
    failing = [k for k, v in flags.items() if not v]
    carries = not failing
    if carries:
        sentence = "C1 carries over to plates."
        consequence = "By 0.6 the pre-registration of CONFIRM-2 names C1 as the primary volume arm against R0."
    else:
        sentence = "C1 does not carry over to plates; failing: " + ", ".join(f"condition {k}" for k in failing) + "."
        consequence = ("By 0.6 R0 stays the primary volume arm and C1 enters CONFIRM-2 as a secondary arm, with the failing condition named: "
                       + ", ".join(f"condition {k}" for k in failing) + ".")
    return {"q1": q1, "cond1": c1, "cond2": c2, "cond3": c3, "cond4": c4, "carries_over": carries, "failing": failing, "sentence": sentence, "consequence": consequence, "limit_sentence": LIMIT_SENTENCE}


def h_layer_reading(d_by_band: dict, ape_by_band: dict) -> dict:
    """Q4, mechanical reading for one arm and sensor.  d_by_band / ape_by_band: {band label: median d in mm / median APE in percent}.  `flat` = the three band medians of 0.7 (f) (10-20, 20-40, 40-80 mL) are
    all positive and max / min <= H_RATIO_MAX; `ape_falls` = the median APE of the 40-80 band is below that of the 10-20 band; `grows` = positive medians with max / min above H_RATIO_MAX and the
    40-80 value above the 10-20 value."""
    d = [d_by_band[b] for b in H_BANDS]
    positive = all(np.isfinite(x) and x > 0 for x in d)
    ratio = (max(d) / min(d)) if positive else float("nan")
    flat = bool(positive and ratio <= H_RATIO_MAX + TOL)
    grows = bool(positive and ratio > H_RATIO_MAX + TOL and d[2] > d[0])
    return {"d": d, "ratio_max_over_min": ratio, "all_positive": bool(positive), "flat": flat, "grows": grows, "ape_falls": bool(ape_by_band[H_BANDS[2]] < ape_by_band[H_BANDS[0]])}


# ------------------------------------------------------------------ git, code state, refusals
def _git(*args, repo: Path = REPO) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)


def uncommitted(files, repo: Path = REPO) -> list[str]:
    """The files that are not tracked or differ from HEAD (the stages after the gate and the HOLD stage run only on committed files)."""
    bad = []
    for f in files:
        try:
            rel = str(Path(f).resolve().relative_to(Path(repo).resolve()))
        except ValueError:
            bad.append(f"{f} (outside the repository)")
            continue
        if _git("ls-files", "--error-unmatch", "--", rel, repo=repo).returncode != 0:
            bad.append(rel + " (not tracked)")
        elif _git("diff", "--quiet", "HEAD", "--", rel, repo=repo).returncode != 0:
            bad.append(rel + " (changed since HEAD)")
    return bad


def code_state(repo: Path = REPO) -> dict:
    head = _git("rev-parse", "HEAD", repo=repo)
    dirty = _git("status", "--porcelain", "--", *CODE_FILES, repo=repo)
    return {"git_head": head.stdout.strip() if head.returncode == 0 else None, "code_sha256": {f: sha256_file(repo / f) for f in CODE_FILES if (repo / f).exists()},
            "code_dirty": bool(dirty.stdout.strip()) if dirty.returncode == 0 else None}


def require_clean_code(allow_dirty: bool, repo: Path = REPO) -> dict:
    st = code_state(repo)
    if st["code_dirty"] is not False and not allow_dirty:
        _fail("the stage code differs from the committed state (or git cannot tell): commit it first, so that the output names the code that ran (--allow-dirty for a dry run)")
    return st


def declaration_block(doc: str) -> str:
    """The text of section 0 of the document: from its heading to the line before section 1 (or to the end)."""
    start = doc.index("## 0. Declaration")
    end = doc.find("\n## 1. ", start)
    return doc[start:] if end < 0 else doc[start:end]


def declaration_ok(doc: str) -> bool:
    try:
        return sha256_bytes(declaration_block(doc).encode()) == DECL_SHA256
    except ValueError:
        return False


def require_declaration(repo: Path = REPO, doc: Path = DOC, allow_dirty: bool = False) -> None:
    """Every stage that computes a blend volume starts only when the declaration is in the committed document, byte for byte (allow_dirty: a dry run or an independent re-derivation skips the commit check)."""
    if not Path(doc).exists() or not declaration_ok(Path(doc).read_text()):
        _fail("section 0 of docs/FULL_PLATES.md is missing or differs from the planner's declaration (sha256 " + DECL_SHA256[:16] + ")")
    bad = [] if allow_dirty else uncommitted([doc], repo)
    if bad and any("not tracked" in b for b in bad):
        _fail("docs/FULL_PLATES.md is not committed: " + "; ".join(bad))


def require_identity(out: Path = OUT, repo: Path = REPO, allow_dirty: bool = False) -> dict:
    """0.5: no C1 number before the identity gate has passed and its record is committed (allow_dirty: a dry run or an independent re-derivation skips the commit check)."""
    p = Path(out) / "identity.json"
    if not p.exists():
        _fail("identity.json is missing: the identity gate (declaration 0.5) comes before any C1 number")
    j = json.loads(p.read_text())
    if not j.get("all_equal"):
        _fail("the identity gate did not pass (identity.json: all_equal is false)")
    bad = [] if allow_dirty else uncommitted([p], repo)
    if bad:
        _fail("identity.json is not committed: " + "; ".join(bad))
    return j


def dump(obj, path: Path) -> None:
    RUN.dump(obj, Path(path))


def load_json(path: Path):
    return json.loads(Path(path).read_text())


# ------------------------------------------------------------------ stage slim
def slim_checks(joined: pd.DataFrame) -> dict:
    """The structure checks of the source rows (counts and equalities); a failure is an error."""
    rec = {"rows": int(len(joined)), "scored": int(joined["scored"].astype(bool).sum()), "n_gt_eq_1": int((pd.to_numeric(joined["n_gt"], errors="coerce") == 1).sum())}
    for c in ("true_vol_ml", "geom_vol_ml", "dual_v_stock", "dual_v_carve", "dual_v_plane", "f_footprint_cm2", "height_med_mm"):
        if not np.isfinite(pd.to_numeric(joined[c], errors="coerce").to_numpy(float)).all():
            raise ValueError(f"non-finite values in {c}")
    if not np.array_equal(joined["geom_vol_ml"].to_numpy(float), joined["dual_v_stock"].to_numpy(float)):
        raise ValueError("geom_vol_ml and dual_v_stock differ on some row")
    rec["geom_vol_equals_dual_v_stock"] = True
    gu = joined["gate_used"].astype(bool).to_numpy()
    pp = pd.to_numeric(joined["dual_path_plane"], errors="coerce").to_numpy(float) == 1
    if (gu == pp).any():
        raise ValueError("gate_used and dual_path_plane agree on some row (they must be opposite)")
    rec["gate_used_is_not_dual_path_plane"] = True
    if joined.duplicated(["celltag", "scene", "item_id"]).any():
        raise ValueError("duplicate (cell, scene, item) rows")
    rec["rows_per_cell"] = check_counts(joined)
    rec["below_1_ml"] = {c: int((joined[c].to_numpy(float) < 1.0).sum()) for c in ("geom_vol_ml", "dual_v_carve", "dual_v_plane")}
    rec["hold_rows_by_cell"] = {k: int(v) for k, v in joined[joined["hold"].astype(int) == 1].groupby("celltag").size().items()}
    rec["dish_offset_missing"] = int(joined["f_sl_dish_dz_mm"].isna().sum())
    return rec


def build_slim(item_paths=ITEM_FILES, train_summary: Path = TRAIN_SUMMARY, repo: Path = REPO, out: Path = OUT, meta_check: Path = META_CHECK_FILE) -> dict:
    """The only reader of the source files: the item rows are joined with the family / HOLD metadata exactly as the published run does (eval.szp_meta.join_meta), checked, reduced to SLIM_COLS and written
    with the sha256 of every input.  The joined file of the planner's folder (ACD_items_meta.csv) is compared, not used."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    frames = [pd.read_csv(p, low_memory=False) for p in item_paths]
    items = pd.concat(frames, ignore_index=True)
    names = META.hold_list(repo)
    joined = META.join_meta(items, META.load_meta(repo, Path(train_summary)), names, META.N_HOLD)
    checks = slim_checks(joined)
    slim = joined[list(SLIM_COLS)].copy()
    slim["dual_path_plane"] = slim["dual_path_plane"].astype(int)
    slim["hold"] = slim["hold"].astype(int)
    text = slim.to_csv(index=False)
    buf = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=buf, mtime=0) as gz:
        gz.write(text.encode())
    (out / "rows_slim.csv.gz").write_bytes(buf.getvalue())
    back = read_slim(out / "rows_slim.csv.gz")
    for c in ("true_vol_ml", "geom_vol_ml", "dual_v_carve", "dual_v_plane", "f_footprint_cm2", "height_med_mm"):
        if not np.array_equal(back[c].to_numpy(float), slim[c].to_numpy(float)):
            raise ValueError(f"the slim file does not round-trip {c}")
    cmp = None
    if Path(meta_check).exists():
        m = pd.read_csv(meta_check, low_memory=False)
        j = joined[joined["set"].isin(["A", "C", "D"])].reset_index(drop=True)
        same_keys = bool((j[["celltag", "scene", "item_id"]].astype(str).to_numpy() == m[["celltag", "scene", "item_id"]].astype(str).to_numpy()).all())
        cmp = {"file": str(meta_check), "sha256": sha256_file(meta_check), "rows": int(len(m)), "same_row_order": same_keys}
        if same_keys:
            for c in ("family", "category", "hold", "recipe"):
                diff = j[c].astype(str).to_numpy() != m[c].astype(str).to_numpy()
                cmp[f"{c}_differs"] = int(diff.sum())
                cmp[f"{c}_differs_by_cell"] = {k: int(v) for k, v in j[diff].groupby("celltag").size().items()}
        cmp["note"] = ("this file is not used; family and HOLD come from eval.szp_meta.join_meta as in the published run (results/sizepolicy/rows_summary.json); the file names the older plates' food names "
                       "in lower case instead of their family unit, so one older-plate item of the Peach family (HOLD) is not flagged in it")
    meta_inputs = {"results/frozen2/hold_families.txt": sha256_file(repo / "results/frozen2/hold_families.txt"), "results/confirm/sealed/META.json": sha256_file(repo / "results/confirm/sealed/META.json"),
                   "results/valcap/valcap_summary.json": sha256_file(repo / "results/valcap/valcap_summary.json"), "traincap_summary.json": sha256_file(train_summary),
                   "results/lowring/dev/items.csv": sha256_file(repo / "results/lowring/dev/items.csv")}
    src = {Path(p).name: {"path": str(p), "sha256": sha256_file(p), "rows": int(len(f)), "columns": int(f.shape[1])} for p, f in zip(item_paths, frames)}
    rec = {"sources": src, "metadata_inputs": meta_inputs, "hold_families": list(names), "checks": checks, "meta_file_comparison": cmp,
           "slim": {"file": "rows_slim.csv.gz", "sha256": sha256_file(out / "rows_slim.csv.gz"), "csv_sha256": sha256_bytes(text.encode()), "rows": int(len(slim)), "columns": list(SLIM_COLS)},
           "builder": code_state(repo)}
    dump(rec, out / "SOURCES.json")
    return rec


# ------------------------------------------------------------------ stage identity (0.5)
def published_outputs(df: pd.DataFrame, floored: bool = True, p4: dict | None = None) -> dict:
    """P0 and P1 as the study defined them (floored: eval.size_policy.apply) or unfloored (R0 = Vs, C2 = Vp under the names P0, P1); P4 (deployed parameters, floored by its definition) when asked."""
    vs, vc, vp = df["geom_vol_ml"].to_numpy(float), df["dual_v_carve"].to_numpy(float), df["dual_v_plane"].to_numpy(float)
    if floored:
        out = {p: SP.apply(p, {}, vs, vc, vp) for p in ("P0", "P1")}
    else:
        out = {"P0": vs.copy(), "P1": vp.copy()}
    if p4 is not None:
        out["P4"] = SP.apply("P4", p4, vs, vc, vp)
    return out


STAT_COLS = ("n", "n_scenes", "n_families", "median_ape", "median_signed", "mean_ape", "mean_signed", "d_median_vs_P0")
CI_COLS = ("ape_scn_lo", "ape_scn_hi", "ape_fam_lo", "ape_fam_hi")


def recompute_published(df: pd.DataFrame, outs: dict, by, B: int, focus=("P0", "P1", "P4")) -> pd.DataFrame:
    """The published table code (RP.error_stats, RP.add_intervals) on `df` and `outs` named P0 / P1 / (P4): the columns of results/sizepolicy/*.csv for these policies."""
    df = df.reset_index(drop=True)
    pols = [p for p in ("P0", "P1", "P4") if p in outs]
    st = RP.error_stats(df, outs, pols, by)
    for cluster, seed in (("scene", SEED_SCENE), ("family", SEED_FAMILY)):
        st = RP.add_intervals(st, df, outs, by, tuple(p for p in focus if p in outs), SS.Draws(df[cluster].astype(str), B, seed), cluster, refs=("P0",))
    return st


def compare_published(pub: pd.DataFrame, rec: pd.DataFrame, rec_unfloored: pd.DataFrame | None, keys, cols, table: str, required: bool, rtol: float = 1e-9) -> list[dict]:
    """One record per published number of the policies in `rec` and the columns `cols` (a blank published cell is skipped): published, recomputed, equal (to rtol / atol 1e-9), equal at the two decimals
    the document prints, and, when `rec_unfloored` is given, the unfloored value and whether the 1 mL floor changes the number."""
    keys = list(keys)
    r = {tuple(row[k] for k in keys): row for _, row in rec.iterrows()}
    ru = {tuple(row[k] for k in keys): row for _, row in rec_unfloored.iterrows()} if rec_unfloored is not None else None
    out = []
    for _, row in pub.iterrows():
        k = tuple(row[c] for c in keys)
        if k not in r:
            continue
        for c in cols:
            if c not in pub.columns or not np.isfinite(float(row[c])):
                continue
            p = float(row[c])
            v = float(r[k][c]) if c in r[k].index else float("nan")
            rec1 = {"table": table, "key": "/".join(map(str, k)), "column": c, "published": p, "recomputed": v, "equal": bool(np.isfinite(v) and np.isclose(p, v, rtol=rtol, atol=rtol)),
                    "equal_2dp": bool(np.isfinite(v) and round(p, 2) == round(v, 2)), "required": required}
            if ru is not None and k in ru and c in ru[k].index:
                u = float(ru[k][c])
                rec1["unfloored"] = u
                rec1["floor_changes"] = bool(not (np.isfinite(u) and np.isclose(v, u, rtol=rtol, atol=rtol)))
            out.append(rec1)
    return out


def stage_identity(rows: Rows, out: Path, B: int, allow_dirty: bool = False, repo: Path = REPO) -> dict:
    """0.5: the published P0 / P1 numbers from the same rows.  Required (declaration): the validation table (P0 9.19 / +2.40, P1 9.42 / -6.74), the FIT table by band, the selection scores of P0 and
    P1 and the paired interval of P1 minus P0 (family clusters).  Extra (reported, same code path): the other published tables of P0 / P1 and P4's validation row.  No blend is computed."""
    require_declaration(repo, allow_dirty=allow_dirty)
    code = require_clean_code(allow_dirty, repo)
    t0 = time.time()
    out = Path(out)
    df = rows.df
    fit = rows.fit
    val = rows.units["C_T2_ip"]
    older = df[df["set"] == "D"].reset_index(drop=True)
    p4 = p4_params()
    recs: list[dict] = []

    def pub_csv(name):
        d = pd.read_csv(PUB / name, low_memory=False)
        return d[d["recipe"] == "all"] if "recipe" in d.columns else d

    def table(name, frame, by, rename, required):
        outs_f = published_outputs(frame, True)
        outs_u = published_outputs(frame, False)
        rec_f = recompute_published(frame, outs_f, by, B)
        rec_u = recompute_published(frame, outs_u, by, B)
        pub = pub_csv(name).rename(columns=rename)
        pub = pub[pub["policy"].isin(["P0", "P1"])]
        recs.extend(compare_published(pub, rec_f, rec_u, list(by) + ["policy"], STAT_COLS + CI_COLS, name, required))

    table("validation_overall.csv", val, ["capture", "sensor"], {}, True)
    table("fit_by_band.csv", fit, ["capture", "sensor", "band"], {"band_true": "band"}, True)
    # extra tables (same published code path)
    table("validation_by_band.csv", val, ["capture", "sensor", "band"], {"band_true": "band"}, False)
    table("validation_by_path.csv", val, ["capture", "sensor", "path"], {}, False)
    table("fit_by_path.csv", fit, ["capture", "sensor", "path"], {}, False)
    table("fit_by_capture.csv", fit, ["capture", "sensor"], {}, False)
    table("older_overall.csv", older, ["capture", "sensor"], {}, False)
    # P4 on the validation plates (deployed parameters): the row of validation_overall.csv, reported as an extra
    outs4 = published_outputs(val, True, p4)
    rec4 = recompute_published(val, {"P0": outs4["P0"], "P4": outs4["P4"]}, ["capture", "sensor"], B, focus=("P4",))
    pub4 = pub_csv("validation_overall.csv")
    pub4 = pub4[pub4["policy"] == "P4"]
    recs.extend(compare_published(pub4, rec4, None, ["capture", "sensor", "policy"], STAT_COLS, "validation_overall.csv (P4, deployed parameters)", False))
    # selection scores and the paired interval of P1 minus P0 (scores.csv): the same function that scores C1 in `core`
    sb_f = score_block(fit, published_outputs(fit, True), pairs=(("P1", "P0"), ("P0", "P0")), B=B)
    sb_u = score_block(fit, published_outputs(fit, False), pairs=(("P1", "P0"), ("P0", "P0")), B=B)

    def score_rows(sb):
        rws = []
        for p in ("P0", "P1"):
            r = {"policy": p, "score": sb["score"][p], "T2/ip": sb["table_medians"][p]["T2/ip"], "T2/v3b": sb["table_medians"][p]["T2/v3b"]}
            for cl, tag in (("family", "fam"), ("scene", "scn")):
                r[f"score_{tag}_lo"], r[f"score_{tag}_hi"] = sb["score_ci"][cl][p]["lo"], sb["score_ci"][cl][p]["hi"]
                for t in ("T2/ip", "T2/v3b"):
                    r[f"{t}_{tag}_lo"], r[f"{t}_{tag}_hi"] = sb["table_ci"][cl][p][t]["lo"], sb["table_ci"][cl][p][t]["hi"]
                d = sb["diff"][cl][f"{p}-P0"]
                r["d_P0"] = d["diff"]
                r[f"d_P0_{tag}_lo"], r[f"d_P0_{tag}_hi"] = d["lo"], d["hi"]
            rws.append(r)
        return pd.DataFrame(rws)

    sc_pub = pd.read_csv(PUB / "scores.csv")
    sc_pub = sc_pub[sc_pub["policy"].isin(["P0", "P1"])]
    cols = [c for c in score_rows(sb_f).columns if c != "policy"]
    recs.extend(compare_published(sc_pub, score_rows(sb_f), score_rows(sb_u), ["policy"], cols, "scores.csv", True))
    # rows: the FIT-rows hash and the usable rows per cell against the published run
    sel = load_json(PUB / "selection.json")
    summ = load_json(PUB / "rows_summary.json")
    h = RUN.fit_rows_sha256(fit)
    rows_rec = {"fit_rows_sha256": {"published": sel["provenance"]["fit_rows_sha256"], "recomputed": h, "equal": h == sel["provenance"]["fit_rows_sha256"]},
                "n_fit_rows": {"published": int(sel["provenance"]["n_fit_rows"]), "recomputed": int(len(fit)), "equal": int(sel["provenance"]["n_fit_rows"]) == int(len(fit))},
                "usable_by_cell": {c: {"published": int(summ["cells"][c]["usable"]), "recomputed": rows.summary["cells"][c]["usable"], "equal": int(summ["cells"][c]["usable"]) == rows.summary["cells"][c]["usable"]}
                                   for c in CELLS},
                "hold_by_cell": {c: {"published": int(summ["cells"][c]["hold_usable"]), "recomputed": rows.summary["cells"][c]["hold"], "equal": int(summ["cells"][c]["hold_usable"]) == rows.summary["cells"][c]["hold"]}
                                 for c in CELLS}}
    rows_ok = bool(rows_rec["fit_rows_sha256"]["equal"] and rows_rec["n_fit_rows"]["equal"] and all(v["equal"] for v in rows_rec["usable_by_cell"].values())
                   and all(v["equal"] for v in rows_rec["hold_by_cell"].values()))
    req = [r for r in recs if r["required"]]
    ext = [r for r in recs if not r["required"]]
    floored_changes = [r for r in recs if r.get("floor_changes")]
    rec = {"stage": "identity", "declaration": "0.5", "B": int(B), "code": code, "n_numbers_required": len(req), "n_equal_required": int(sum(r["equal"] for r in req)),
           "n_equal_2dp_required": int(sum(r["equal_2dp"] for r in req)), "n_numbers_extra": len(ext), "n_equal_extra": int(sum(r["equal"] for r in ext)), "rows": rows_rec,
           "rows_equal": rows_ok, "all_equal": bool(all(r["equal"] for r in req) and rows_ok), "extra_all_equal": bool(all(r["equal"] for r in ext)),
           "floor": {"rows_below_1_ml": {c: int((df[c] < 1.0).sum()) for c in ("geom_vol_ml", "dual_v_carve", "dual_v_plane")},
                     "changes_any_number": bool(floored_changes), "n_numbers_changed": len(floored_changes), "numbers_changed": floored_changes[:50]},
           "headline": [r for r in req if (r["table"] == "validation_overall.csv" and r["column"] in ("median_ape", "median_signed"))
                        or (r["table"] == "scores.csv" and r["column"] in ("score", "d_P0", "d_P0_fam_lo", "d_P0_fam_hi"))],
           "checks": recs, "seconds": round(time.time() - t0, 1)}
    dump(rec, out / "identity.json")
    return rec


# ------------------------------------------------------------------ stage core, tables, plates, repeat, thick
def core_numbers(fit: pd.DataFrame, val: pd.DataFrame, B: int, p4: dict | None = None) -> dict:
    """The numbers the rule of 0.6 reads, from the rows: the score block on the FIT rows (T2 / iphone_v2 and T2 / lidar_v3b), the median APE of items of 80 mL and above and of items below 10 mL and the signed
    median on the T2 FIT rows of each sensor model, and the item statistics of the validation plates (G4).  Items of exactly 80 mL are in the upper band."""
    outs = frame_arms(fit)
    sb = score_block(fit, outs, PAIRS, B)
    vt = fit["true_vol_ml"].to_numpy(float)
    big, bias, small, t2n = {}, {}, {}, {}
    for sen in SENSORS:
        m = SS.table_mask(fit, "T2", sen)
        t2n[sen] = int(m.sum())
        for sel, store in ((vt >= BIG_ML, big), (vt < SMALL_ML, small)):
            mm = m & sel
            store[sen] = {"n": int(mm.sum()), **{a: float(np.median(SP.ape(o[mm], vt[mm]))) for a, o in outs.items()}}
        bias[sen] = {a: float(np.median(SP.signed(o[m], vt[m]))) for a, o in outs.items()}
    vo = frame_arms(val, p4)
    g4 = {a: item_stats(o, val["true_vol_ml"].to_numpy(float)) for a, o in vo.items()}
    return {"score": sb, "big": big, "small": small, "bias": bias, "g4": g4, "n_t2_rows": t2n}


def stage_core(rows: Rows, out: Path, B: int, allow_dirty: bool = False, repo: Path = REPO) -> dict:
    """core_numbers on the rows, with the provenance (code, FIT-rows hash, identity gate)."""
    require_declaration(repo, allow_dirty=allow_dirty)
    ident = require_identity(out, repo, allow_dirty)
    code = require_clean_code(allow_dirty, repo)
    fit = rows.fit
    rec = {"stage": "core", "B": int(B), "code": code, "identity_all_equal": ident["all_equal"], "fit_rows_sha256": RUN.fit_rows_sha256(fit), "n_fit_rows": int(len(fit)),
           **core_numbers(fit, rows.units["C_T2_ip"], B, p4_params()), "rows": rows.summary}
    dump(rec, Path(out) / "core.json")
    return rec


def _units_for_cells(rows: Rows):
    for name, df in rows.units.items():
        d = df.copy()
        d["unit"] = name
        yield name, d.reset_index(drop=True)


def stage_tables(rows: Rows, out: Path, B: int, allow_dirty: bool = False, repo: Path = REPO) -> None:
    require_declaration(repo, allow_dirty=allow_dirty)
    require_identity(out, repo, allow_dirty)
    require_clean_code(allow_dirty, repo)
    cells, strata = [], {"band": [], "path": [], "nbr": []}
    for name, d in _units_for_cells(rows):
        outs = unit_arms(name, d)
        t0 = time.time()
        cells.append(interval_table(d, outs, ["unit"], B))
        if name in STRATA_UNITS:
            for tag in strata:
                strata[tag].append(interval_table(d, outs, ["unit", tag], B))
        print(f"{name}: {time.time() - t0:.0f} s", flush=True)
    pd.concat(cells, ignore_index=True).to_csv(Path(out) / "cells.csv", index=False)
    for tag, parts in strata.items():
        pd.concat(parts, ignore_index=True).to_csv(Path(out) / f"strata_{tag}.csv", index=False)


def stage_plates(rows: Rows, out: Path, B: int, allow_dirty: bool = False, repo: Path = REPO) -> None:
    require_declaration(repo, allow_dirty=allow_dirty)
    require_identity(out, repo, allow_dirty)
    require_clean_code(allow_dirty, repo)
    parts = []
    for name, d in _units_for_cells(rows):
        t = plates_table(d, unit_arms(name, d), B)
        t.insert(0, "unit", name)
        parts.append(t)
    pd.concat(parts, ignore_index=True).to_csv(Path(out) / "plates.csv", index=False)


def stage_repeat(rows: Rows, out: Path, B: int, allow_dirty: bool = False, repo: Path = REPO) -> None:
    require_declaration(repo, allow_dirty=allow_dirty)
    require_identity(out, repo, allow_dirty)
    require_clean_code(allow_dirty, repo)
    rep = rows.df[rows.df["set"] == "C"].reset_index(drop=True)
    plates3 = RUN.plates_with_three_captures(repo, rep)
    summ, items = repeat_table(rep, plates3, p4_params(), B)
    summ.to_csv(Path(out) / "repeat.csv", index=False)
    items.to_csv(Path(out) / "repeat_items.csv", index=False)


def stage_thick(rows: Rows, out: Path, allow_dirty: bool = False, repo: Path = REPO) -> None:
    require_declaration(repo, allow_dirty=allow_dirty)
    require_identity(out, repo, allow_dirty)
    require_clean_code(allow_dirty, repo)
    parts = []
    for sen in SENSORS:
        d = rows.units[f"FIT_T2_{sen}"]
        t = thickness_table(d, frame_arms(d))
        t.insert(0, "sensor", sen)
        parts.append(t)
    pd.concat(parts, ignore_index=True).to_csv(Path(out) / "thickness.csv", index=False)


def stage_seeds(rows: Rows, out: Path, cluster: str, B: int, allow_dirty: bool = False, repo: Path = REPO) -> None:
    require_declaration(repo, allow_dirty=allow_dirty)
    require_identity(out, repo, allow_dirty)
    require_clean_code(allow_dirty, repo)
    fit = rows.fit
    df = seed_readout(fit, frame_arms(fit), cluster, SEEDS_100, B)
    df.to_csv(Path(out) / f"seeds_cond1_{cluster}.csv", index=False)
    print(cluster, seed_counts(df))


# ------------------------------------------------------------------ rendering: every number of the document is in a generated block
def block(name: str, body: str) -> str:
    return f"<!-- block: {name} -->\n{body.rstrip()}\n<!-- end: {name} -->\n"


BLOCK_RE = re.compile(r"<!-- block: (\S+) -->\n.*?<!-- end: \1 -->\n", re.S)


def parse_blocks(text: str) -> dict:
    return {m.group(1): m.group(0) for m in BLOCK_RE.finditer(text)}


def paste_blocks(doc: str, blocks: dict) -> str:
    """Replace every <!-- block: NAME --> ... <!-- end: NAME --> region of the document by the generated block of that name; a region without a generated block is an error."""
    def sub(m):
        if m.group(1) not in blocks:
            raise KeyError(f"the document has a block region {m.group(1)!r} that TABLES.md does not generate")
        return blocks[m.group(1)]
    return BLOCK_RE.sub(sub, doc)


def tables_md(blocks: dict) -> str:
    head = "# Generated tables of docs/FULL_PLATES.md (eval.fullplates_blend; every number of sections 1 to 4 of the document is in one of these blocks)\n"
    return head + "\n" + "\n".join(blocks.values())


def append_blocks(path: Path, new: dict) -> None:
    """Append blocks to TABLES.md; the blocks that are already there stay byte for byte (a name that exists is an error)."""
    text = Path(path).read_text()
    have = parse_blocks(text)
    clash = sorted(set(new) & set(have))
    if clash:
        raise ValueError(f"TABLES.md already has the blocks {clash}")
    Path(path).write_text(text.rstrip("\n") + "\n\n" + "\n".join(new.values()))


def _ci(est, lo, hi, nd=1, signed=False) -> str:
    return RP.interval_text(est, lo, hi, nd, signed)


def md(df: pd.DataFrame, nd: int = 1) -> str:
    return RP.md_table(df, nd=nd)


ARMS_SHOWN = ("R0", "CV", "C2", "C1", "BL25", "BL50", "P4")


def shown_arms(stats: pd.DataFrame) -> list:
    have = set(stats["arm"])
    return [a for a in ARMS_SHOWN if a in have]


def wide(stats: pd.DataFrame, idx_cols, value: str, arms) -> pd.DataFrame:
    rows_ = []
    for key, g in stats.groupby(list(idx_cols), sort=False, observed=True):
        key = key if isinstance(key, tuple) else (key,)
        r = dict(zip(idx_cols, key))
        r["n"] = int(g["n"].iloc[0])
        for a in arms:
            x = g.loc[g["arm"] == a, value]
            r[a] = float(x.iloc[0]) if len(x) else float("nan")
        rows_.append(r)
    return pd.DataFrame(rows_)


def diff_rows(stats: pd.DataFrame, idx_cols, nd: int = 1) -> pd.DataFrame:
    """C1 minus R0 and C1 minus C2 (difference of the median APE, points) with the family- and scene-clustered intervals, per group."""
    rows_ = []
    for key, g in stats[stats["arm"] == "C1"].groupby(list(idx_cols), sort=False, observed=True):
        key = key if isinstance(key, tuple) else (key,)
        r = dict(zip(idx_cols, key))
        r["n"] = int(g["n"].iloc[0])
        row = g.iloc[0]
        for ref in REFS:
            for tag, lab in (("fam", "family"), ("scn", "scene")):
                r[f"C1 - {ref}, {lab}"] = _ci(row[f"d_{ref}"], row[f"d_{ref}_{tag}_lo"], row[f"d_{ref}_{tag}_hi"], nd, True)
        rows_.append(r)
    return pd.DataFrame(rows_)


def render_rows(summary: dict) -> str:
    t = pd.DataFrame([{"cell": c, "collected": v["collected"], "HOLD-family items (not used)": v["hold"], "usable": v["usable"], "plates": v["plates"], "families": v["families"]}
                      for c, v in summary["cells"].items()])
    extra = (f"Rows collected {summary['rows_collected']}; items of the HOLD families {summary['rows_hold_family']} (counted, not scored before the HOLD stage); usable rows outside HOLD "
             f"{summary['rows_usable']}; FIT rows {summary['fit_rows']} in {summary['fit_families']} families; unusable rows dropped {summary['dropped_unusable']}.")
    return block("rows", md(t, 0) + "\n\n" + extra)


def render_identity(ident: dict) -> str:
    h = pd.DataFrame([{"table": r["table"], "key": r["key"], "column": r["column"], "published": r["published"], "recomputed": r["recomputed"], "equal": r["equal"],
                       "floor changes it": r.get("floor_changes", False)} for r in ident["headline"]])
    n = ident
    txt = [md(h, 4), "",
           f"Required numbers compared (validation table, FIT table by band, scores, paired interval): {n['n_numbers_required']}; equal to 1e-9: {n['n_equal_required']}; equal at the two printed decimals: "
           f"{n['n_equal_2dp_required']}.",
           f"Extra numbers compared (other published tables of P0 and P1, P4 on the validation plates): {n['n_numbers_extra']}; equal to 1e-9: {n['n_equal_extra']}.",
           f"FIT rows: {n['rows']['n_fit_rows']['recomputed']}; the hash of the FIT rows equals the published hash: {'yes' if n['rows']['fit_rows_sha256']['equal'] else 'no'}; usable and HOLD rows per cell equal "
           f"the published counts: {'yes' if n['rows_equal'] else 'no'}.",
           f"Identity gate passed: {'yes' if n['all_equal'] else 'no'}.", "",
           f"Rows below 1 mL among all rows: Vs {n['floor']['rows_below_1_ml']['geom_vol_ml']}, Vc {n['floor']['rows_below_1_ml']['dual_v_carve']}, Vp {n['floor']['rows_below_1_ml']['dual_v_plane']}. "
           f"The 1 mL floor changes {n['floor']['n_numbers_changed']} of the {n['n_numbers_required'] + n['n_numbers_extra']} compared numbers."]
    if n["floor"]["numbers_changed"]:
        fl = pd.DataFrame([{"table": r["table"], "key": r["key"], "column": r["column"], "floored (published)": r["recomputed"], "unfloored": r["unfloored"]} for r in n["floor"]["numbers_changed"]])
        txt += ["", md(fl, 4)]
    return block("identity", "\n".join(txt))


def render_strata(stats: pd.DataFrame, unit: str, col: str, title: str) -> str:
    s = stats[stats["unit"] == unit]
    arms = shown_arms(s)
    return "\n".join([f"**{title}: median APE (percent)**", "", md(wide(s, [col], "median_ape", arms), 1), "",
                      f"**{title}: signed median (percent)**", "", md(wide(s, [col], "median_signed", arms), 1), "",
                      f"**{title}: C1 minus R0 and C1 minus C2, difference of the median APE in points, [95 % interval]**", "", md(diff_rows(s, [col]), 1)])


def render_cells(cells: pd.DataFrame, units, title: str, name: str) -> str:
    s = cells[cells["unit"].isin(list(units))]
    arms = shown_arms(s)
    meta = s[s["arm"] == "R0"][["unit", "n", "n_scenes", "n_families"]].rename(columns={"n_scenes": "plates", "n_families": "families"})
    parts = [f"**{title}: rows**", "", md(meta, 0), ""]
    for value, lab, nd in (("median_ape", "median APE (percent)", 1), ("median_signed", "signed median (percent)", 1), ("mean_ape", "mean APE (percent)", 1), ("p90_ape", "p90 of the APE (percent)", 1),
                           ("share_ape_le_10", "share of items with APE up to 10 percent", 3)):
        parts += [f"**{title}: {lab}**", "", md(wide(s, ["unit"], value, arms), nd), ""]
    parts += [f"**{title}: C1 minus R0 and C1 minus C2, difference of the median APE in points, [95 % interval]**", "", md(diff_rows(s, ["unit"]), 1)]
    return block(name, "\n".join(parts))


def render_q1(core: dict, cells: pd.DataFrame, rule: dict) -> str:
    g = core["g4"]
    t = pd.DataFrame([{"arm": a, "n": v["n"], "median APE": v["median_ape"], "signed median": v["median_signed"], "mean APE": v["mean_ape"], "p90 APE": v["p90_ape"], "share APE up to 10 %": v["share_ape_le_10"]}
                      for a, v in g.items()])
    d = diff_rows(cells[cells["unit"] == "C_T2_ip"], ["unit"])
    q = rule["q1"]
    line = (f"G4: median APE of C1 minus median APE of R0 on the validation plates = {q['diff']:+.3f} points (C1 {q['c1']:.3f}, R0 {q['r0']:.3f}; limit {q['limit']:.1f}): "
            f"{'pass' if q['pass'] else 'fail'}.")
    return block("q1_validation", "\n".join(["**Validation plates (C_T2_ip, iphone_v2, T2), items outside the HOLD families**", "", md(t, 3), "",
                                              "**C1 minus R0 and C1 minus C2, difference of the median APE in points, [95 % interval]**", "", md(d, 2), "", line]))


def render_q2_score(core: dict, counts: dict) -> str:
    sc = core["score"]
    arms = [a for a in ARMS_SHOWN if a in sc["score"]]
    rows_ = []
    for a in arms:
        r = {"arm": a, "T2 iphone_v2": sc["table_medians"][a]["T2/ip"], "T2 lidar_v3b": sc["table_medians"][a]["T2/v3b"], "score": sc["score"][a]}
        for cl in ("family", "scene"):
            c = sc["score_ci"][cl][a]
            r[f"score, {cl} clusters"] = _ci(c["score"], c["lo"], c["hi"], 2)
        rows_.append(r)
    pairs = []
    for key in sc["diff"]["family"]:
        r = {"difference of scores": key.replace("-", " minus ")}
        for cl in ("family", "scene"):
            d = sc["diff"][cl][key]
            r[f"{cl} clusters"] = _ci(d["diff"], d["lo"], d["hi"], 2, True)
        pairs.append(r)
    f, s = counts["family"], counts["scene"]
    lines = [f"Condition 1 interval (C1 minus R0, family clusters, seed {sc['seeds']['family']}): {_ci(sc['diff']['family']['C1-R0']['diff'], sc['diff']['family']['C1-R0']['lo'], sc['diff']['family']['C1-R0']['hi'], 2, True)}.",
             f"At the {len(SEEDS_100)} other seeds ({SEEDS_100[0]} to {SEEDS_100[-1]}), family clusters: the upper end is below 0 at {f['upper_below_0']} of {f['n_seeds']}; the interval excludes 0 at {f['excludes_0']} of {f['n_seeds']} "
             f"(upper ends between {f['hi_min']:+.2f} and {f['hi_max']:+.2f}, lower ends between {f['lo_min']:+.2f} and {f['lo_max']:+.2f}).",
             f"At the same seeds, scene clusters (read-out, decides nothing): the upper end is below 0 at {s['upper_below_0']} of {s['n_seeds']}; the interval excludes 0 at {s['excludes_0']} of {s['n_seeds']}."]
    return block("q2_score", "\n".join([f"**Score = the larger of the median APEs on T2 FIT rows under iphone_v2 and under lidar_v3b nominal (no fit); 95 % intervals, B = {sc['B']}**", "", md(pd.DataFrame(rows_), 2), "",
                                         "**Paired differences of the score (points; negative = the first arm is better)**", "", md(pd.DataFrame(pairs), 2), ""] + lines))


def render_q2_big_bias(core: dict) -> str:
    arms = [a for a in ARMS_SHOWN if a in core["bias"]["ip"]]
    big = pd.DataFrame([{"sensor": {"ip": "iphone_v2", "v3b": "lidar_v3b"}[s], "n": core["big"][s]["n"], **{a: core["big"][s][a] for a in arms}} for s in SENSORS])
    bias = pd.DataFrame([{"sensor": {"ip": "iphone_v2", "v3b": "lidar_v3b"}[s], "n": core["n_t2_rows"][s], **{a: core["bias"][s][a] for a in arms}} for s in SENSORS])
    small = pd.DataFrame([{"sensor": {"ip": "iphone_v2", "v3b": "lidar_v3b"}[s], "n": core["small"][s]["n"], **{a: core["small"][s][a] for a in arms}} for s in SENSORS])
    return block("q2_big_bias", "\n".join([f"**Items of {BIG_ML:g} mL and above, T2 FIT rows: median APE (percent)**", "", md(big, 2), "",
                                            f"**Items below {SMALL_ML:g} mL, T2 FIT rows: median APE (percent)**", "", md(small, 2), "",
                                            "**All T2 FIT rows: signed median (percent)**", "", md(bias, 2)]))


def render_plates(plates: pd.DataFrame, name: str, units, groups) -> str:
    s = plates[plates["unit"].isin(list(units)) & plates["group"].isin(list(groups))]
    rows_ = []
    for _, r in s.iterrows():
        row = {"unit": r["unit"], "plates": r["group"], "arm": r["arm"], "n plates": int(r["n_plates"]), "median total APE": _ci(r["median_ape"], r["ape_scn_lo"], r["ape_scn_hi"], 1),
               "median signed total error": r["median_signed"]}
        for ref in REFS:
            row[f"minus {ref}"] = _ci(r[f"d_{ref}"], r[f"d_{ref}_scn_lo"], r[f"d_{ref}_scn_hi"], 1, True) if np.isfinite(r.get(f"d_{ref}", np.nan)) else ""
        rows_.append(row)
    return block(name, "**Per-plate total volume: APE of the sum of the items against the sum of the true volumes, median over plates (percent); intervals are scene clusters, [95 % interval]**\n\n" + md(pd.DataFrame(rows_), 1))


def render_repeat(rep: pd.DataFrame) -> str:
    rows_ = []
    for _, r in rep.iterrows():
        row = {"arm": r["arm"], "items": int(r["n_items"]), "plates": int(r["n_plates"]), "median largest log-ratio": _ci(r["median_spread_ln"], r["spread_scn_lo"], r["spread_scn_hi"], 4),
               "as a factor, percent": r["median_spread_pct"]}
        for ref in REFS:
            row[f"minus {ref}, scene"] = _ci(r[f"d_{ref}"], r[f"d_{ref}_scn_lo"], r[f"d_{ref}_scn_hi"], 4, True) if np.isfinite(r.get(f"d_{ref}", np.nan)) else ""
        rows_.append(row)
    return block("q3_repeat", "**Repeat captures: validation plates with three captures (C_T2_ip, C_R2_ip, C_R3_ip), items found in all three; per item the largest absolute log-ratio between two captures, median over items "
                              "(natural log units; intervals are scene clusters)**\n\n" + md(pd.DataFrame(rows_), 4))


def render_thickness(th: pd.DataFrame) -> str:
    parts = []
    for sen in SENSORS:
        t = th[(th["sensor"] == sen) & (th["dish"] == "all")]
        rows_ = []
        for b in list(SS.BAND_LABELS) + ["all"]:
            r = {"band": b}
            for a in ("C2", "CV"):
                x = t[(t["band"] == b) & (t["arm"] == a)].iloc[0]
                r["n"] = int(x["n"])
                r[f"{a} d, median [q25, q75] mm"] = _ci(x["d_median_mm"], x["d_q25_mm"], x["d_q75_mm"], 2) if x["n"] else ""
                r[f"{a} signed median %"] = x["signed_median_pct"]
                r[f"{a} median APE %"] = x["median_ape_pct"]
            rows_.append(r)
        parts += [f"**Equivalent thickness d = 10 (V - Vt) / A in mm, T2 FIT rows, {({'ip': 'iphone_v2', 'v3b': 'lidar_v3b'})[sen]}**", "", md(pd.DataFrame(rows_), 2), ""]
        rows_ = []
        for b in list(SS.BAND_LABELS) + ["all"]:
            for dname in ("at floor", "above floor", "missing"):
                r = {"band": b, "dish offset": dname}
                for a in ("C2", "CV"):
                    x = th[(th["sensor"] == sen) & (th["dish"] == dname) & (th["band"] == b) & (th["arm"] == a)].iloc[0]
                    r["n"] = int(x["n"])
                    r[f"{a} d, median [q25, q75] mm"] = _ci(x["d_median_mm"], x["d_q25_mm"], x["d_q75_mm"], 2) if x["n"] else ""
                rows_.append(r)
        parts += [f"**The same split by the dish offset (f_sl_dish_dz_mm at its 5 mm floor, above it, missing), {({'ip': 'iphone_v2', 'v3b': 'lidar_v3b'})[sen]}**", "", md(pd.DataFrame(rows_), 2), ""]
    return block("q4_thickness", "\n".join(parts))


def q4_readings(th: pd.DataFrame) -> dict:
    out = {}
    for sen in SENSORS:
        for arm in ("C2", "CV"):
            t = th[(th["sensor"] == sen) & (th["arm"] == arm) & (th["dish"] == "all")]
            d = {r["band"]: float(r["d_median_mm"]) for _, r in t.iterrows()}
            ape = {r["band"]: float(r["median_ape_pct"]) for _, r in t.iterrows()}
            rd = h_layer_reading(d, ape)
            rd["d_by_band"], rd["ape_by_band"] = d, ape
            rd["reading"] = "H-layer" if (rd["flat"] and rd["ape_falls"]) else ("closer to a factor" if rd["grows"] else "neither reading applies")
            out[f"{sen}/{arm}"] = rd
    return out


def render_q4_reading(rd: dict) -> str:
    rows_ = []
    for k, v in rd.items():
        sen, arm = k.split("/")
        r = {"sensor": {"ip": "iphone_v2", "v3b": "lidar_v3b"}[sen], "arm": arm}
        for b in SS.BAND_LABELS:
            r[f"d {b} (mm)"] = v["d_by_band"].get(b, float("nan"))
        r["max/min over 10-20, 20-40, 40-80"] = v["ratio_max_over_min"]
        r[f"flat (ratio up to {H_RATIO_MAX:g}, all positive)"] = v["flat"]
        r["grows"] = v["grows"]
        r["median APE falls from 10-20 to 40-80"] = v["ape_falls"]
        r["reading of Q4"] = v["reading"]
        rows_.append(r)
    return block("q4_reading", f"**Q4, the declared reading applied mechanically (the ratio limit {H_RATIO_MAX:g} is the worker's reading of 'about constant'; the declaration gives no number)**\n\n" + md(pd.DataFrame(rows_), 2))


def expectations(core: dict, rule: dict, counts: dict, rd: dict, texts: dict) -> list:
    """The expectations (a) to (f) of 0.7 against what came out; `texts` = the declared sentences."""
    out = []
    g = core["g4"]
    c1v, sgn = g["C1"]["median_ape"], g["C1"]["median_signed"]
    held = bool(rule["q1"]["pass"] and 7.5 <= c1v <= 9.5 and -6.0 <= sgn <= -2.0)
    out.append({"id": "a", "declared": texts.get("a", ""), "came_out": f"G4 {'passes' if rule['q1']['pass'] else 'fails'} (C1 minus R0 {rule['q1']['diff']:+.3f}); C1 {c1v:.2f} on the validation plates, signed median {sgn:+.2f}", "held": held})
    sc, d = core["score"], core["score"]["diff"]["family"]["C1-R0"]
    held = bool(12.0 <= sc["score"]["C1"] <= 14.5 and -4.9 <= d["diff"] <= -2.4 and d["hi"] < 0)
    out.append({"id": "b", "declared": texts.get("b", ""), "came_out": f"score(C1) {sc['score']['C1']:.2f}; difference to R0 {d['diff']:+.2f} [{d['lo']:+.2f}, {d['hi']:+.2f}] (family clusters)", "held": held})
    parts, ok = [], True
    for s in SENSORS:
        r0, c1 = core["small"][s]["R0"], core["small"][s]["C1"]
        parts.append(f"{s}: R0 {r0:.1f}, C1 {c1:.1f}")
        ok = ok and c1 >= r0 and r0 > 100.0 and c1 > 100.0
    out.append({"id": "c", "declared": texts.get("c", ""), "came_out": "median APE below 10 mL, T2 FIT rows: " + "; ".join(parts), "held": bool(ok)})
    parts, ok = [], True
    for s in SENSORS:
        r0, c1 = core["big"][s]["R0"], core["big"][s]["C1"]
        parts.append(f"{s}: R0 {r0:.2f}, C1 {c1:.2f} (difference {c1 - r0:+.2f})")
        ok = ok and abs(c1 - r0) <= 1.0 + TOL
    out.append({"id": "d", "declared": texts.get("d", ""), "came_out": "median APE at 80 mL and above, T2 FIT rows: " + "; ".join(parts), "held": bool(ok)})
    c4 = rule["cond4"]
    held = bool(c4["pass"] and not c4["abs_bound_c1_pass"])
    names_ = {"ip": "iphone_v2", "v3b": "lidar_v3b"}
    bound = "holds for C1 under both sensor models" if c4["abs_bound_c1_pass"] else "fails for C1 under " + ", ".join(names_[s] for s in SENSORS if not c4[s]["abs_bound_c1_pass"])
    out.append({"id": "e", "declared": texts.get("e", ""), "came_out": "signed medians C1 / R0: " + "; ".join(f"{s}: {c4[s]['signed_c1']:+.2f} / {c4[s]['signed_r0']:+.2f}" for s in SENSORS)
                + f"; condition 4 {'holds' if c4['pass'] else 'fails'}; the absolute bound of {c4['abs_bound_limit']:.0f} percent {bound}", "held": held})
    flats = [k for k, v in rd.items() if v["flat"]]
    desc = "; ".join(f"{k}: d {v['d'][0]:.2f} / {v['d'][1]:.2f} / {v['d'][2]:.2f} mm, " + (f"max/min {v['ratio_max_over_min']:.2f}" if v["all_positive"] else "max/min not defined (a band median is not positive)") for k, v in rd.items())
    out.append({"id": "f", "declared": texts.get("f", ""), "came_out": f"d in 10-20 / 20-40 / 40-80 mL, T2 FIT rows ({desc}); flat in {len(flats)} of {len(rd)} arm and sensor cases",
                "held": True if len(flats) == len(rd) else (False if not flats else "mixed")})
    return out


def render_decision(rule: dict, counts: dict, exps: list) -> str:
    q1, c1, c3, c4 = rule["q1"], rule["cond1"], rule["cond3"], rule["cond4"]
    yes = lambda b: "pass" if b else "fail"          # noqa: E731
    conds = pd.DataFrame([
        {"condition": "1: score(C1) - score(R0), family clusters, upper end below 0", "numbers": _ci(c1["diff"], c1["lo"], c1["hi"], 3, True), "verdict": yes(c1["pass"])},
        {"condition": f"2: G4, median APE C1 - R0 on the validation plates, at most {G4_PP:.1f}", "numbers": f"{q1['diff']:+.3f} (C1 {q1['c1']:.3f}, R0 {q1['r0']:.3f})", "verdict": yes(rule['cond2']['pass'])},
        {"condition": f"3: items of {BIG_ML:g} mL and above, T2 FIT, median APE C1 - R0, at most {COND3_PP:.1f}, iphone_v2", "numbers": f"{c3['ip']['diff']:+.3f} (C1 {c3['ip']['c1']:.3f}, R0 {c3['ip']['r0']:.3f})", "verdict": yes(c3['ip']['pass'])},
        {"condition": "3: the same under lidar_v3b nominal", "numbers": f"{c3['v3b']['diff']:+.3f} (C1 {c3['v3b']['c1']:.3f}, R0 {c3['v3b']['r0']:.3f})", "verdict": yes(c3['v3b']['pass'])},
        {"condition": "3: both sensor models", "numbers": "", "verdict": yes(c3["pass"])},
        {"condition": "4: absolute signed median of C1 not larger than that of R0, T2 FIT, iphone_v2", "numbers": f"{c4['ip']['abs_c1']:.3f} against {c4['ip']['abs_r0']:.3f}", "verdict": yes(c4['ip']['pass'])},
        {"condition": "4: the same under lidar_v3b nominal", "numbers": f"{c4['v3b']['abs_c1']:.3f} against {c4['v3b']['abs_r0']:.3f}", "verdict": yes(c4['v3b']['pass'])},
        {"condition": "4: both sensor models", "numbers": "", "verdict": yes(c4["pass"])}])
    bound = pd.DataFrame([{"sensor model": {"ip": "iphone_v2", "v3b": "lidar_v3b"}[s], "signed median of C1": c4[s]["signed_c1"], f"within +-{c4['abs_bound_limit']:.0f} percent (C1)": yes(c4[s]["abs_bound_c1_pass"]),
                           "signed median of R0": c4[s]["signed_r0"], f"within +-{c4['abs_bound_limit']:.0f} percent (R0)": yes(c4[s]["abs_bound_r0_pass"])} for s in SENSORS])
    f, s = counts["family"], counts["scene"]
    exp = pd.DataFrame([{"expectation of 0.7": e["declared"], "what came out": e["came_out"], "held or failed": ("held" if e["held"] is True else ("failed" if e["held"] is False else "mixed"))} for e in exps])
    txt = ["**The four conditions of 0.6, applied mechanically**", "", md(conds, 3), "",
           "**The absolute bound of guard 4 of SIZE_POLICY 0.8, next to condition 4 (it is not a condition here)**", "", md(bound, 3), "",
           f"Condition 1 at the {len(SEEDS_100)} other seeds ({SEEDS_100[0]} to {SEEDS_100[-1]}), family clusters: the upper end is below 0 at {f['upper_below_0']} of {f['n_seeds']} seeds; the interval excludes 0 at {f['excludes_0']} of {f['n_seeds']}.",
           f"Same, scene clusters (read-out): upper end below 0 at {s['upper_below_0']} of {s['n_seeds']}; excludes 0 at {s['excludes_0']} of {s['n_seeds']}.", "",
           f"Failing conditions: {', '.join(str(k) for k in rule['failing']) if rule['failing'] else 'none'}.", "",
           f"Result of the rule: {rule['sentence']}", "", rule["consequence"], "",
           f"Limit of every report of C1: {rule['limit_sentence']}"]
    return block("decision", "\n".join(txt)) + "\n" + block("expectations", "**Expectations of 0.7 against what came out**\n\n" + md(exp, 2))


def declared_expectations(doc: str) -> dict:
    """The text of the expectations (a) to (f) of 0.7, taken from section 0 of the document."""
    sec = declaration_block(doc)
    return {m.group(1): m.group(2).strip() for m in re.finditer(r"^\(([a-f])\) (.*)$", sec, re.M)}


def render_sources(src: dict) -> str:
    """The facts of SOURCES.json that section 6 of the document names (so that no number of it is typed by hand)."""
    rows_ = []
    for name, v in src["sources"].items():
        rows_.append({"item": name, "rows": v["rows"], "columns": v["columns"], "sha256 (first 16)": v["sha256"][:16]})
    rows_.append({"item": "rows_slim.csv.gz", "rows": src["slim"]["rows"], "columns": len(src["slim"]["columns"]), "sha256 (first 16)": src["slim"]["sha256"][:16]})
    chk, cmp = src["checks"], src["meta_file_comparison"] or {}
    lines = [md(pd.DataFrame(rows_), 0), "",
             f"Rows with a volume below 1 mL among all {chk['rows']} source rows (HOLD items included): stock {chk['below_1_ml']['geom_vol_ml']}, forced carve {chk['below_1_ml']['dual_v_carve']}, plane {chk['below_1_ml']['dual_v_plane']}.",
             f"Rows without a dish offset (f_sl_dish_dz_mm missing): {chk['dish_offset_missing']}.",
             "HOLD-family items by cell: " + ", ".join(f"{c} {n}" for c, n in chk["hold_rows_by_cell"].items()) + ".",
             "HOLD families: " + ", ".join(src["hold_families"]) + "."]
    if cmp:
        lines.append(f"The joined file of the planner's folder (ACD_items_meta.csv, {cmp['rows']} rows, not used): rows whose family differs from the family unit of the committed join: {cmp.get('family_differs', 'n/a')} "
                     f"(cells {', '.join(cmp.get('family_differs_by_cell', {}))}); rows whose HOLD flag differs: {cmp.get('hold_differs', 'n/a')} (cells {', '.join(cmp.get('hold_differs_by_cell', {}))}).")
    return block("sources", "\n".join(lines))


def render_surprises(core: dict, rule: dict, csv: dict, rd: dict) -> str:
    """Facts of the tables that the rule does not use and that differ from what the expectations of 0.7 suggested, one plain line each; every number comes from the files of the stage."""
    sc = core["score"]
    low = "C2" if sc["score"]["C2"] < sc["score"]["C1"] else "C1"
    f, s_ = sc["diff"]["family"]["C1-C2"], sc["diff"]["scene"]["C1-C2"]
    cells = csv["cells"]
    c = cells[(cells["unit"] == "C_T2_ip") & (cells["arm"] == "C1")].iloc[0]
    rep = csv["repeat"].set_index("arm")
    nm = {"ip": "iphone_v2", "v3b": "lidar_v3b"}
    lines = [f"- Score of C1 minus score of C2 (plane closing alone): {_ci(f['diff'], f['lo'], f['hi'], 2, True)} under family clusters, {_ci(s_['diff'], s_['lo'], s_['hi'], 2, True)} under scene clusters; "
             f"the lower score is that of {low} ({sc['score'][low]:.2f}; C1 {sc['score']['C1']:.2f}, C2 {sc['score']['C2']:.2f}).",
             f"- Smallest band (below {SMALL_ML:g} mL), T2 FIT rows, median APE: " + "; ".join(f"{nm[x]} R0 {core['small'][x]['R0']:.1f}, C1 {core['small'][x]['C1']:.1f}" for x in SENSORS) + ".",
             f"- Largest band ({BIG_ML:g} mL and above), T2 FIT rows, C1 minus R0 in points: " + ", ".join(f"{nm[x]} {core['big'][x]['C1'] - core['big'][x]['R0']:+.2f}" for x in SENSORS) + ".",
             f"- Validation plates, C1 minus R0 in points: {_ci(c['d_R0'], c['d_R0_fam_lo'], c['d_R0_fam_hi'], 2, True)} under family clusters, {_ci(c['d_R0'], c['d_R0_scn_lo'], c['d_R0_scn_hi'], 2, True)} under scene clusters.",
             f"- Repeat captures, median largest log-ratio between two captures: R0 {rep.loc['R0', 'median_spread_ln']:.4f}, CV {rep.loc['CV', 'median_spread_ln']:.4f}, C2 {rep.loc['C2', 'median_spread_ln']:.4f}, C1 {rep.loc['C1', 'median_spread_ln']:.4f}.",
             "- Q4 reading by the declared rule: " + "; ".join(f"{k} {v['reading']}" for k, v in rd.items()) + "."]
    return block("surprises", "\n".join(lines))


def read_csvs(out: Path) -> dict:
    out = Path(out)
    return {k: pd.read_csv(out / f"{k}.csv") for k in ("cells", "strata_band", "strata_path", "strata_nbr", "plates", "repeat", "thickness")}


def decision_blocks(core: dict, rule: dict, counts: dict, exps: list, rd: dict, csv: dict, ident: dict, src: dict) -> dict:
    """All the blocks of the decision phase, in the order of the document."""
    cells, sb, sp, sn = csv["cells"], csv["strata_band"], csv["strata_path"], csv["strata_nbr"]
    blocks = {}
    for name, text in (("rows", render_rows(core["rows"])), ("identity", render_identity(ident)), ("q1_validation", render_q1(core, cells, rule)), ("q2_score", render_q2_score(core, counts)),
                       ("q2_big_bias", render_q2_big_bias(core))):
        blocks.update(parse_blocks(text))
    for sen, lab in (("ip", "iphone_v2"), ("v3b", "lidar_v3b")):
        for tag, stats, col, what in (("band", sb, "band", "true-volume band"), ("path", sp, "path", "gate path of the plate"), ("nbr", sn, "nbr", "neighbours")):
            nm = f"q3_{tag}_T2_{sen}"
            blocks[nm] = block(nm, render_strata(stats, f"FIT_T2_{sen}", col, f"T2 FIT rows, {lab}, by {what}"))
    nm = "q3_band_T0_ip"
    blocks[nm] = block(nm, render_strata(sb, "FIT_T0_ip", "band", "T0 FIT rows, iphone_v2, by true-volume band"))
    blocks.update(parse_blocks(render_cells(cells, CELLS[:7], "Cells of the sets A and B", "q3_cells_AB")))
    blocks.update(parse_blocks(render_cells(cells, [f"FIT_{c}_{s}" for c, s in FIT_UNITS], "Pooled FIT rows (sets A and B)", "q3_cells_FIT")))
    blocks.update(parse_blocks(render_cells(cells, CELLS[7:], "Sets C (validation plates and repeat captures) and D (older plates), with P4", "q3_cells_CD")))
    for nm, unit, col, what in (("q3_C_band", "C_T2_ip", "band", "by true-volume band"), ("q3_C_path", "C_T2_ip", "path", "by gate path of the plate"), ("q3_C_nbr", "C_T2_ip", "nbr", "by neighbours"),
                                ("q3_D_T2_band", "D_T2_ip", "band", "by true-volume band"), ("q3_D_T0_band", "D_T0_ip", "band", "by true-volume band")):
        stats = {"band": sb, "path": sp, "nbr": sn}[col]
        blocks[nm] = block(nm, render_strata(stats, unit, col, f"{unit} {what}"))
    blocks.update(parse_blocks(render_plates(csv["plates"], "q3_plates_FIT", [f"FIT_{c}_{s}" for c, s in FIT_UNITS], ["all", "carve plates", "plane plates"])))
    blocks.update(parse_blocks(render_plates(csv["plates"], "q3_plates_cells", CELLS, ["all"])))
    blocks.update(parse_blocks(render_repeat(csv["repeat"])))
    blocks.update(parse_blocks(render_thickness(csv["thickness"])))
    blocks.update(parse_blocks(render_q4_reading(rd)))
    blocks.update(parse_blocks(render_decision(rule, counts, exps)))
    blocks.update(parse_blocks(render_surprises(core, rule, csv, rd)))
    blocks.update(parse_blocks(render_sources(src)))
    return blocks


def stage_decide(out: Path, doc: Path = DOC, allow_dirty: bool = False, repo: Path = REPO) -> dict:
    """The rule of 0.6 applied mechanically to the files of the earlier stages -> decision.json and TABLES.md."""
    require_declaration(repo, doc, allow_dirty)
    ident = require_identity(out, repo, allow_dirty)
    code = require_clean_code(allow_dirty, repo)
    out = Path(out)
    if (out / "hold.json").exists():
        _fail("the HOLD stage has run: the decision record is final")
    core = load_json(out / "core.json")
    if int(core["B"]) != B_DEFAULT or core["score"]["seeds"] != {"family": SEED_FAMILY, "scene": SEED_SCENE}:
        _fail("core.json was not made with B = 10000 and the declared seeds")
    if core["fit_rows_sha256"] != ident["rows"]["fit_rows_sha256"]["recomputed"]:
        _fail("core.json and identity.json name different FIT rows")
    counts = {}
    for cl in ("family", "scene"):
        sd = pd.read_csv(out / f"seeds_cond1_{cl}.csv")
        if sd["seed"].tolist() != list(SEEDS_100):
            _fail(f"seeds_cond1_{cl}.csv does not hold exactly the seeds 20270001 to 20270100")
        counts[cl] = seed_counts(sd)
    csv = read_csvs(out)
    fam = core["score"]["diff"]["family"]["C1-R0"]
    inp = {"g4": {"c1": core["g4"]["C1"]["median_ape"], "r0": core["g4"]["R0"]["median_ape"]}, "cond1": {"diff": fam["diff"], "lo": fam["lo"], "hi": fam["hi"]},
           "big": {s: {"c1": core["big"][s]["C1"], "r0": core["big"][s]["R0"]} for s in SENSORS}, "bias": {s: {"c1": core["bias"][s]["C1"], "r0": core["bias"][s]["R0"]} for s in SENSORS}}
    rule = evaluate_rule(inp)
    rd = q4_readings(csv["thickness"])
    exps = expectations(core, rule, counts, rd, declared_expectations(Path(doc).read_text()))
    dec = {"stage": "decide", "declaration_sha256": DECL_SHA256, "B": int(core["B"]), "code": code, "core_code": core["code"], "identity_code": ident["code"], "inputs": inp, **rule,
           "seeds_100": counts, "expectations": exps, "q4": rd, "fit_rows_sha256": core["fit_rows_sha256"],
           "inputs_sha256": {f: sha256_file(out / f) for f in ("core.json", "identity.json", "cells.csv", "strata_band.csv", "strata_path.csv", "strata_nbr.csv", "plates.csv", "repeat.csv", "thickness.csv",
                                                                "seeds_cond1_family.csv", "seeds_cond1_scene.csv", "rows_slim.csv.gz", "SOURCES.json")}}
    dump(dec, out / "decision.json")
    (out / "TABLES.md").write_text(tables_md(decision_blocks(core, rule, counts, exps, rd, csv, ident, load_json(out / "SOURCES.json"))))
    return dec


def stage_doc(out: Path, doc: Path = DOC) -> None:
    """Paste the generated blocks into the document (the regions between the <!-- block: NAME --> and <!-- end: NAME --> markers); the hand-written text is not touched."""
    tables = parse_blocks(Path(out, "TABLES.md").read_text())
    if Path(out, "ADDENDUM.md").exists():
        tables.update(parse_blocks(Path(out, "ADDENDUM.md").read_text()))
    text = Path(doc).read_text()
    new = paste_blocks(text, tables)
    missing = [k for k in tables if tables[k] not in new]
    if missing:
        raise ValueError(f"blocks of TABLES.md that the document has no region for: {missing}")
    Path(doc).write_text(new)


# ------------------------------------------------------------------ addendum on the older plates (set D), added after the decision record and the HOLD stage
def d_overlap_facts(raw: pd.DataFrame, names, core: dict) -> dict:
    """Facts about set D from the slim rows (no arm is computed): per D cell the items collected, in the HOLD families, in the tables of sections 1 to 3; the family units that D shares with the sealed set
    (A) and with the train development set (B) and the items in them; the sizes of the row sets that enter a condition of the decision (`core` = core.json)."""
    names = set(map(str, names))
    d = raw[raw["set"] == "D"]
    a_units, b_units = set(raw.loc[raw["set"] == "A", "family"].astype(str)), set(raw.loc[raw["set"] == "B", "family"].astype(str))
    cells = {}
    for c in sorted(set(d["celltag"])):
        x = d[d["celltag"] == c]
        hold = x["family"].astype(str).isin(names)
        shared = x["family"].astype(str).isin(a_units)
        cells[c] = {"collected": int(len(x)), "hold_family_items": int(hold.sum()), "in_tables": int((~hold).sum()), "in_sealed_units": int(shared.sum()), "in_sealed_units_hold": int((shared & hold).sum()),
                    "in_sealed_units_fit": int((shared & ~hold).sum()), "in_train_units": int(x["family"].astype(str).isin(b_units).sum())}
    first = d[d["celltag"] == sorted(cells)[0]]
    fam = set(first["family"].astype(str))
    hold_items = d[d["family"].astype(str).isin(names)][["celltag", "scene", "item_id", "name", "family"]].reset_index(drop=True)
    return {"cells": cells, "d_units": len(fam), "sealed_units": len(a_units), "shared_sealed_units": sorted(fam & a_units), "shared_train_units": sorted(fam & b_units),
            "names_in_shared_sealed_units": sorted(set(first.loc[first["family"].astype(str).isin(a_units), "name"].astype(str))), "hold_items": hold_items.to_dict("records"),
            "n_fit_rows": int(core["n_fit_rows"]), "n_validation_rows": int(core["g4"]["R0"]["n"]), "fit_sets": sorted(set(raw.loc[raw["set"].isin(["A", "B"]), "set"])), "validation_set": "C"}


def render_addendum_d(f: dict, stamp: str) -> str:
    rows_ = [{"cell": c, "collected": v["collected"], "items in HOLD families": v["hold_family_items"], "items in the tables of sections 1 to 3": v["in_tables"], "items in sealed-set family units": v["in_sealed_units"],
              "of those in HOLD families": v["in_sealed_units_hold"], "of those in FIT families": v["in_sealed_units_fit"], "items in train-set family units": v["in_train_units"]} for c, v in f["cells"].items()]
    hi = f["hold_items"]
    lines = [f"**Addendum, added after the decision record and the HOLD stage ({stamp}): the older plates (set D) against the family units of the other sets**", "", md(pd.DataFrame(rows_), 0), "",
             f"Family units among the D items: {f['d_units']}; of them shared with the sealed set ({f['sealed_units']} units): {len(f['shared_sealed_units'])} ({', '.join(f['shared_sealed_units'])}); shared with the train development set: {len(f['shared_train_units'])}.",
             f"Names of the D items in the units shared with the sealed set: {', '.join(f['names_in_shared_sealed_units'])}.",
             "The D item of a HOLD family: " + "; ".join(f"{h['celltag']}, plate {h['scene']}, item {h['item_id']}, name {h['name']}, family unit {h['family']}" for h in hi) + ". "
             "It is left out of every table of sections 1 to 3 (the column of items in the tables is the number of D items there) and is listed in section 4; its family is the lower-case name in the D rows of the planner's joined file and the family unit in this stage.",
             f"Rows that enter a condition of the decision: conditions 1, 3 and 4 read the {f['n_fit_rows']} FIT rows (sets {', '.join(f['fit_sets'])}), condition 2 reads the {f['n_validation_rows']} validation items (set {f['validation_set']}). Set D enters none; its rows appear in the read-out tables only, so the decision record is unchanged.",
             "Set D is therefore not disjoint from the family units of the FIT rows. Nothing is fitted in this stage, so the arms R0, CV, C2, C1, BL25 and BL50 are unaffected; P4 was fitted on the FIT rows, which hold items of those units, so its read-out on set D is not out of family."]
    return block("addendum_D", "\n".join(lines))


def stage_addendum(out: Path, doc: Path = DOC, allow_dirty: bool = False, repo: Path = REPO) -> dict:
    """The addendum on set D (planner's question after the decision record): facts from the slim rows, written once to addendum_D.json and ADDENDUM.md; the decision record and the HOLD output are not touched."""
    require_declaration(repo, doc, allow_dirty)
    require_identity(out, repo, allow_dirty)
    code = require_clean_code(allow_dirty, repo)
    out = Path(out)
    missing = [f for f in ("decision.json", "hold.json", "core.json") if not (out / f).exists()]
    if missing:
        _fail("the addendum comes after the decision record and the HOLD stage; missing: " + ", ".join(missing))
    if (out / "ADDENDUM.md").exists() or (out / "addendum_D.json").exists():
        _fail("the addendum exists: it is written once")
    facts = d_overlap_facts(read_slim(out / "rows_slim.csv.gz"), META.hold_list(repo), load_json(out / "core.json"))
    stamp = time.strftime("%Y-%m-%d %H:%M %Z")
    dump({"stage": "addendum", "stamp": stamp, "code": code, "facts": facts}, out / "addendum_D.json")
    (out / "ADDENDUM.md").write_text("# Addendum to TABLES.md (generated by eval.fullplates_blend addendum; added after the decision record and the HOLD stage; nothing above it is changed)\n\n" + render_addendum_d(facts, stamp))
    return facts


# ------------------------------------------------------------------ stage hold
def hold_preconditions(out: Path, repo: Path = REPO, doc: Path = DOC, allow_dirty: bool = False) -> None:
    """The HOLD items are scored once, after the decision record is committed: refuse when the output exists, when the decision files or the document are not committed unchanged, or when the document has
    no decision record."""
    out = Path(out)
    if (out / "hold.json").exists() or list(out.glob("hold_*.csv")):
        _fail("the HOLD stage has run (its output exists): it runs once")
    need = [out / "decision.json", out / "core.json", out / "TABLES.md", Path(doc)]
    missing = [str(p) for p in need if not Path(p).exists()]
    if missing:
        _fail("files of the decision record are missing: " + ", ".join(missing))
    bad = [] if allow_dirty else uncommitted(need, repo)
    if bad:
        _fail("the decision record is not committed (the HOLD stage runs after it): " + "; ".join(bad))
    if "## 3. Decision record" not in Path(doc).read_text():
        _fail("the document has no section 3 (decision record)")
    if "carries_over" not in load_json(out / "decision.json"):
        _fail("decision.json holds no verdict")


def d_item_table(hold: pd.DataFrame, outs: dict) -> pd.DataFrame:
    t = hold[["celltag", "scene", "item_id", "name", "family", "true_vol_ml"]].copy()
    for a, o in outs.items():
        t[a] = o
        t[f"ape_{a}"] = SP.ape(o, hold["true_vol_ml"].to_numpy(float))
    return t.reset_index(drop=True)


def stage_hold(rows: Rows, out: Path, B: int, allow_dirty: bool = False, repo: Path = REPO, doc: Path = DOC) -> dict:
    """R0, C2, CV, C1 (and the read-out arms) on the HOLD items of A_T0_ip, A_T2_ip and A_T2_v3b, once, label 'families not used for the decision'; nothing is chosen or changed after it."""
    require_declaration(repo, doc, allow_dirty)
    require_identity(out, repo, allow_dirty)
    code = require_clean_code(allow_dirty, repo)
    out = Path(out)
    hold_preconditions(out, repo, doc, allow_dirty)
    if rows.hold is None:
        _fail("the HOLD rows were not loaded")
    hold = rows.hold
    names = set(META.hold_list(repo))
    if not set(hold["family"]) <= names or len(hold) == 0:
        raise ValueError("the HOLD rows are not the items of the HOLD families")
    t0 = time.time()
    units = {c: hold[hold["celltag"] == c].assign(unit=c).reset_index(drop=True) for c in HOLD_CELLS}
    cells, band, path = [], [], []
    for c, d in units.items():
        o = frame_arms(d)
        cells.append(interval_table(d, o, ["unit"], B))
        band.append(interval_table(d, o, ["unit", "band"], B))
        path.append(interval_table(d, o, ["unit", "path"], B))
    hold_a = hold[hold["set"] == "A"].reset_index(drop=True)
    sb = score_block(hold_a, frame_arms(hold_a), PAIRS, B)
    plates = []
    for c, d in units.items():
        t = plates_table(d, frame_arms(d), B)
        t.insert(0, "unit", c)
        plates.append(t)
    allr = rows.df[rows.df["celltag"].isin(HOLD_CELLS)]
    full = pd.concat([allr, hold[hold["celltag"].isin(HOLD_CELLS)]], ignore_index=True)
    plates_all = []
    for c in HOLD_CELLS:
        d = full[full["celltag"] == c].reset_index(drop=True)
        t = plates_table(d, frame_arms(d), B)
        t.insert(0, "unit", c)
        plates_all.append(t)
    th = []
    for sen in SENSORS:
        d = hold[(hold["celltag"] == f"A_T2_{sen}")].reset_index(drop=True)
        t = thickness_table(d, frame_arms(d))
        t.insert(0, "sensor", sen)
        th.append(t)
    dh = hold[hold["set"] == "D"].reset_index(drop=True)
    d_items = d_item_table(dh, frame_arms(dh))
    pd.concat(cells, ignore_index=True).to_csv(out / "hold_cells.csv", index=False)
    pd.concat(band, ignore_index=True).to_csv(out / "hold_band.csv", index=False)
    pd.concat(path, ignore_index=True).to_csv(out / "hold_path.csv", index=False)
    pd.concat(plates, ignore_index=True).to_csv(out / "hold_plates.csv", index=False)
    pd.concat(plates_all, ignore_index=True).to_csv(out / "hold_plates_all_items.csv", index=False)
    pd.concat(th, ignore_index=True).to_csv(out / "hold_thickness.csv", index=False)
    d_items.to_csv(out / "hold_D_items.csv", index=False)
    rec = {"stage": "hold", "label": "families not used for the decision", "B": int(B), "code": code, "n_hold_items_by_cell": {c: int(len(d)) for c, d in units.items()}, "n_hold_items_D": int(len(dh)),
           "score": sb, "hold_families": sorted(set(hold["family"])), "seconds": round(time.time() - t0, 1)}
    dump(rec, out / "hold.json")
    cc = {k: pd.read_csv(out / f"hold_{k}.csv") for k in ("cells", "band", "path", "plates", "plates_all_items", "thickness", "D_items")}
    new = hold_blocks(rec, cc)
    append_blocks(out / "TABLES.md", new)
    return rec


def hold_blocks(rec: dict, cc: dict) -> dict:
    lab = "families not used for the decision"
    blocks = {}
    n = pd.DataFrame([{"cell": c, "HOLD items": v} for c, v in rec["n_hold_items_by_cell"].items()])
    blocks["hold_rows"] = block("hold_rows", f"**HOLD items scored once, after the decision record was committed ({lab})**\n\n" + md(n, 0) + f"\n\nHOLD items of the older plates (set D): {rec['n_hold_items_D']} per cell, listed below, not scored as a cell.")
    blocks.update(parse_blocks(render_cells(cc["cells"], HOLD_CELLS, f"HOLD items, {lab}", "hold_cells")))
    sc = rec["score"]
    arms = [a for a in ARMS_SHOWN if a in sc["score"]]
    rows_ = []
    for a in arms:
        r = {"arm": a, "T2 iphone_v2": sc["table_medians"][a]["T2/ip"], "T2 lidar_v3b": sc["table_medians"][a]["T2/v3b"], "score": sc["score"][a]}
        for cl in ("family", "scene"):
            c = sc["score_ci"][cl][a]
            r[f"score, {cl} clusters"] = _ci(c["score"], c["lo"], c["hi"], 2)
        rows_.append(r)
    pairs = []
    for key in sc["diff"]["family"]:
        r = {"difference of scores": key.replace("-", " minus ")}
        for cl in ("family", "scene"):
            d = sc["diff"][cl][key]
            r[f"{cl} clusters"] = _ci(d["diff"], d["lo"], d["hi"], 2, True)
        pairs.append(r)
    blocks["hold_score"] = block("hold_score", f"**Score of the HOLD items of set A (the larger of the two T2 medians), {lab}**\n\n" + md(pd.DataFrame(rows_), 2) + "\n\n" + md(pd.DataFrame(pairs), 2))
    for tag, col, what in (("band", "band", "true-volume band"), ("path", "path", "gate path of the plate")):
        parts = [render_strata(cc[tag], c, col, f"{c}, HOLD items, by {what}") for c in HOLD_CELLS]
        blocks[f"hold_{tag}"] = block(f"hold_{tag}", "\n\n".join(parts))
    blocks.update(parse_blocks(render_plates(cc["plates"], "hold_plates", HOLD_CELLS, ["all", "carve plates", "plane plates"])))
    blocks.update(parse_blocks(render_plates(cc["plates_all_items"], "hold_plates_all_items", HOLD_CELLS, ["all"])))
    th = cc["thickness"]
    parts = []
    for sen in SENSORS:
        t = th[(th["sensor"] == sen) & (th["dish"] == "all")]
        rows2 = []
        for b in list(SS.BAND_LABELS) + ["all"]:
            r = {"band": b}
            for a in ("C2", "CV"):
                x = t[(t["band"] == b) & (t["arm"] == a)].iloc[0]
                r["n"] = int(x["n"])
                r[f"{a} d, median [q25, q75] mm"] = _ci(x["d_median_mm"], x["d_q25_mm"], x["d_q75_mm"], 2) if x["n"] else ""
                r[f"{a} signed median %"] = x["signed_median_pct"]
            rows2.append(r)
        parts += [f"**Equivalent thickness d in mm, HOLD items of A_T2, {({'ip': 'iphone_v2', 'v3b': 'lidar_v3b'})[sen]} (read-out, {lab})**", "", md(pd.DataFrame(rows2), 2), ""]
    blocks["hold_thickness"] = block("hold_thickness", "\n".join(parts))
    di = cc["D_items"]
    cols = ["celltag", "scene", "item_id", "name", "true_vol_ml"] + [a for a in ARMS_SHOWN if a in di.columns] + [f"ape_{a}" for a in ("R0", "CV", "C2", "C1")]
    blocks["hold_D_items"] = block("hold_D_items", "**HOLD items of the older plates (set D), per item**\n\n" + md(di[cols], 2))
    return blocks


# ------------------------------------------------------------------ main
def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=["slim", "identity", "core", "tables", "plates", "repeat", "thick", "seeds", "decide", "doc", "hold", "addendum"])
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--doc", type=Path, default=DOC)
    ap.add_argument("--B", type=int, default=B_DEFAULT)
    ap.add_argument("--cluster", choices=["family", "scene"], default="family")
    ap.add_argument("--allow-dirty", action="store_true", help="dry runs only: run although the stage code differs from HEAD")
    return ap


def main(argv=None) -> None:
    a = build_parser().parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if a.stage == "slim":
        rec = build_slim(out=out)
        print("slim written:", rec["slim"]["rows"], "rows", rec["slim"]["sha256"][:16])
        return
    if a.stage == "decide":
        dec = stage_decide(out, a.doc, a.allow_dirty)
        print(dec["sentence"], "failing:", dec["failing"])
        return
    if a.stage == "doc":
        stage_doc(out, a.doc)
        return
    if a.stage == "addendum":
        stage_addendum(out, a.doc, a.allow_dirty)
        return
    rows = load_rows(out / "rows_slim.csv.gz", keep_hold=(a.stage == "hold"))
    if a.stage == "identity":
        rec = stage_identity(rows, out, a.B, a.allow_dirty)
        print("identity: required", rec["n_equal_required"], "of", rec["n_numbers_required"], "equal; rows_equal", rec["rows_equal"], "; all_equal", rec["all_equal"], "; floor changes", rec["floor"]["n_numbers_changed"])
    elif a.stage == "core":
        stage_core(rows, out, a.B, a.allow_dirty)
    elif a.stage == "tables":
        stage_tables(rows, out, a.B, a.allow_dirty)
    elif a.stage == "plates":
        stage_plates(rows, out, a.B, a.allow_dirty)
    elif a.stage == "repeat":
        stage_repeat(rows, out, a.B, a.allow_dirty)
    elif a.stage == "thick":
        stage_thick(rows, out, a.allow_dirty)
    elif a.stage == "seeds":
        stage_seeds(rows, out, a.cluster, a.B, a.allow_dirty)
    elif a.stage == "hold":
        stage_hold(rows, out, a.B, a.allow_dirty, doc=a.doc)


if __name__ == "__main__":
    main(sys.argv[1:])
