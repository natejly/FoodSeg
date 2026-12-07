#!/usr/bin/env python3
"""Independent re-derivation of "full plates, stage 1" (docs/FULL_PLATES.md section 0, the declaration).

Written by the independent checker WITHOUT reading pipeline/eval/fullplates_blend.py, its tests or its mutants.
Inputs of the compute stage: results/fullplates/stage1/rows_slim.csv.gz (the rows), results/frozen2/hold_families.txt
(the 11 HOLD families), eval.voldial_r2a.log_blend (the definition of the blend arm).  The compute stage never reads a
number of the stage's own output files; the compare stage (run afterwards) does, as data.

    python pipeline/tools/fullplates_indep.py compute [--out DIR] [--B 10000]
    python pipeline/tools/fullplates_indep.py seeds   [--out DIR]          # 100 other seeds of the interval of condition 1
    python pipeline/tools/fullplates_indep.py compare [--out DIR]          # reads the committed files as data, writes report.*

Conventions fixed from the declaration (every one is listed in report.md, "readings of the declaration"):
  APE = 100 |V/Vt - 1|, signed = 100 (V/Vt - 1); R0 = Vs, CV = Vc, C2 = Vp (unfloored); C1 = exp(.75 ln F(Vp) + .25 ln F(Vc)),
  BL25 = weight .25 on the plane volume, BL50 = weight .5; F(v) = max(v, 1 mL) inside the blends only.
  Bands of the true volume [0,10) [10,20) [20,40) [40,80) [80,inf), an edge value goes to the upper band.
  p90 = numpy percentile 90 (linear).  Percentile interval = numpy percentile (linear) of 10 000 replicates.
  Bootstrap: numpy default_rng(seed); one (B, K) matrix of integer draws in 0..K-1 over the K clusters of the table in sorted
  order; every arm, both sensor tables and every statistic of a table use the same draws; the median of a replicate is the plain
  median of the concatenated rows of the drawn clusters (computed exactly with integer multiplicities), the score of a replicate
  is the larger of the two sensors' medians, and the paired difference is formed per replicate.  Family clusters seed 20261204,
  scene clusters seed 20261205.  The convention was fixed on the published identity-gate interval of the declaration text
  (P1 minus P0, -4.20 [-5.74, -2.20]) before any C1 number existed.
  P4 (SIZE_POLICY 0.5): w = 1 / (1 + (s / tau)^k), s = Vc, grid tau in {10,15,20,30,40,60,80}, k in {1,2,4,8}, fitted by
  SIZE_POLICY 0.6 on all FIT rows pooled (every capture and sensor), ties (1e-9) to the earlier grid point (tau, then k ascending).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
ROWS = ROOT / "results/fullplates/stage1/rows_slim.csv.gz"
HOLDF = ROOT / "results/frozen2/hold_families.txt"
STAGE1 = ROOT / "results/fullplates/stage1"
DEFAULT_OUT = ROOT / "results/fullplates/indep_stage1"

ARMS = ["R0", "CV", "C2", "C1", "BL25", "BL50"]
ARMS_P4 = ARMS + ["P4"]
IARMS = ["R0", "C2", "C1"]                  # arms that carry intervals in the tables (the three arms of the decision)
EDGES = [10.0, 20.0, 40.0, 80.0]
BAND_LAB = ["<10", "10-20", "20-40", "40-80", ">=80"]
SEED_FAM, SEED_SCN = 20261204, 20261205
OTHER_SEEDS = list(range(20270001, 20270101))
TABLES = {"T2/ip": ["A_T2_ip", "B_T2_ip"], "T2/v3b": ["A_T2_v3b", "B_T2_v3b"]}
SENSOR_OF = {"T2/ip": "ip", "T2/v3b": "v3b"}
CELLS12 = ["A_T0_ip", "A_T2_ip", "A_T2_v3b", "B_T0_ip", "B_T2_ip", "B_T0_v3b", "B_T2_v3b",
           "C_T2_ip", "C_R2_ip", "C_R3_ip", "D_T0_ip", "D_T2_ip"]
P4_GRID_TAU = [10, 15, 20, 30, 40, 60, 80]
P4_GRID_K = [1, 2, 4, 8]


def norm(s: str) -> str:
    return str(s).lower().replace("_", " ").strip()


# ---------------------------------------------------------------------------------------------------------- rows and roles
def load_rows() -> pd.DataFrame:
    d = pd.read_csv(ROWS)
    d["Vt"] = d["true_vol_ml"].astype(float)
    return d


def derive_roles(d: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """My own reading of the HOLD rule: 11 family units; a row is HOLD if its family unit is one of them, or if its category
    (sealed names with capitals; older plates in lower case) normalised is one of the components of a HOLD family unit.
    FIT = set A outside HOLD plus set B; HOLD = the HOLD items of set A; VAL = set C; OLD = set D (its one HOLD-family item,
    a peach, is kept apart as OLD_HOLDITEM: it is a HOLD item, and no HOLD item enters the decision)."""
    hold_fams = [l.strip() for l in open(HOLDF) if l.strip()]
    comps = {norm(c) for f in hold_fams for c in f.split("+")}
    by_family = d["family"].isin(hold_fams)
    by_category = d["category"].map(norm).isin(comps)
    by_name = d["name"].map(norm).isin(comps)
    d = d.copy()
    d["hold_mine"] = by_family | by_category
    info = {
        "hold_families": hold_fams, "n_hold_families": len(hold_fams),
        "hold_by_family_name": int(by_family.sum()), "hold_by_category_component": int(by_category.sum()),
        "hold_by_name_component": int(by_name.sum()), "hold_union": int(d["hold_mine"].sum()),
        "family_vs_category_disagree": int((by_family != by_category).sum()),
        "category_vs_name_disagree": int((by_category != by_name).sum()),
        "slim_hold_flag_disagrees_with_mine": int((d["hold"].astype(bool) != d["hold_mine"]).sum()),
    }
    role = np.where(d["set"].eq("A") & ~d["hold_mine"], "FIT",
            np.where(d["set"].eq("A") & d["hold_mine"], "HOLD",
             np.where(d["set"].eq("B"), "FIT",
              np.where(d["set"].eq("C"), "VAL",
               np.where(d["set"].eq("D") & d["hold_mine"], "OLD_HOLDITEM",
                np.where(d["set"].eq("D"), "OLD", "?"))))))
    d["role"] = role
    return d, info


def counts_table(d: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for cell in CELLS12:
        g = d[d.celltag == cell]
        rows.append({
            "celltag": cell, "set": g["set"].iat[0], "rows": len(g), "plates": g["scene"].nunique(),
            "FIT": int((g.role == "FIT").sum()), "HOLD": int((g.role == "HOLD").sum()),
            "VAL": int((g.role == "VAL").sum()), "OLD": int((g.role == "OLD").sum()),
            "OLD_HOLDITEM": int((g.role == "OLD_HOLDITEM").sum()),
            "usable_rows": int(len(g) - ((g.role == "HOLD") | (g.role == "OLD_HOLDITEM")).sum()),
            "usable_plates": g.loc[~g.role.isin(["HOLD", "OLD_HOLDITEM"]), "scene"].nunique(),
            "usable_families": g.loc[~g.role.isin(["HOLD", "OLD_HOLDITEM"]), "family"].nunique(),
            "plates_HOLD": g.loc[g.role == "HOLD", "scene"].nunique(), "families_HOLD": g.loc[g.role == "HOLD", "family"].nunique(),
        })
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------------------------------- arms
def F(v):
    return np.maximum(np.asarray(v, float), 1.0)


def blend(vp, vc, w):
    return np.exp(w * np.log(F(vp)) + (1.0 - w) * np.log(F(vc)))


def p4_volume(vp, vc, tau, k):
    s = np.asarray(vc, float)
    w = 1.0 / (1.0 + (s / tau) ** k)
    return np.exp(w * np.log(F(vp)) + (1.0 - w) * np.log(F(vc)))


def fit_p4(d: pd.DataFrame) -> dict:
    fit = d[d.role == "FIT"]
    vp, vc, vt = fit["dual_v_plane"].to_numpy(float), fit["dual_v_carve"].to_numpy(float), fit["Vt"].to_numpy(float)
    grid = []
    for tau in P4_GRID_TAU:
        for k in P4_GRID_K:
            v = p4_volume(vp, vc, tau, k)
            grid.append({"tau": tau, "k": k, "median_ape": float(np.median(100 * np.abs(v / vt - 1)))})
    best = grid[0]
    for r in grid[1:]:
        if r["median_ape"] < best["median_ape"] - 1e-9:
            best = r
    return {"best": best, "grid": grid, "n_fit_rows": int(len(fit))}


def add_arms(d: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    d = d.copy()
    vs, vc, vp = (d[c].to_numpy(float) for c in ("dual_v_stock", "dual_v_carve", "dual_v_plane"))
    vol = {"R0": vs, "CV": vc, "C2": vp, "C1": blend(vp, vc, 0.75), "BL25": blend(vp, vc, 0.25), "BL50": blend(vp, vc, 0.5)}
    p4 = fit_p4(d)
    vol["P4"] = p4_volume(vp, vc, p4["best"]["tau"], p4["best"]["k"])
    vt = d["Vt"].to_numpy(float)
    for a in ARMS_P4:
        d["V_" + a] = vol[a]
        d["ape_" + a] = 100.0 * np.abs(vol[a] / vt - 1.0)
        d["sg_" + a] = 100.0 * (vol[a] / vt - 1.0)
    info = {"P4_fit": p4}
    # the blend as the power product, and as eval.voldial_r2a.log_blend (the function that defined C1)
    for name, w in (("C1", 0.75), ("BL25", 0.25), ("BL50", 0.5)):
        prod = F(vp) ** w * F(vc) ** (1 - w)
        info[f"{name}_power_product_max_rel_diff"] = float(np.max(np.abs(prod / vol[name] - 1.0)))
    try:
        sys.path.insert(0, str(ROOT / "pipeline"))
        from eval import voldial_r2a as R2A  # noqa: WPS433  (the function that defined C1)
        info["log_blend_imported"] = True
        for name, w in (("C1", 0.75), ("BL25", 0.25), ("BL50", 0.5)):
            lb = np.asarray(R2A.log_blend(vp, vc, w), float)
            info[f"{name}_log_blend_max_rel_diff"] = float(np.max(np.abs(lb / vol[name] - 1.0)))
            info[f"{name}_log_blend_exactly_equal"] = bool(np.array_equal(lb, vol[name]))
        info["log_blend_weight_argument"] = "w is the weight of the FIRST argument (plane volume): log_blend(Vp, Vc, 0.75) is C1"
    except Exception as e:                                   # noqa: BLE001
        info["log_blend_imported"] = False
        info["log_blend_import_error"] = repr(e)[:300]
    return d, info


# ---------------------------------------------------------------------------------------------------------------- metrics
def band_of(vt) -> np.ndarray:
    return np.digitize(np.asarray(vt, float), EDGES, right=False)       # edge value -> upper band


def stat_block(ape, sg) -> dict:
    ape, sg = np.asarray(ape, float), np.asarray(sg, float)
    if len(ape) == 0:
        return {"n": 0}
    return {"n": int(len(ape)), "median_ape": float(np.median(ape)), "median_signed": float(np.median(sg)),
            "mean_ape": float(ape.mean()), "mean_signed": float(sg.mean()), "p90_ape": float(np.percentile(ape, 90)),
            "share_ape_le_10": float((ape <= 10.0).mean())}


# --------------------------------------------------------------------------------------------------------------- bootstrap
def wmedian(vals_sorted: np.ndarray, cl_sorted: np.ndarray, counts: np.ndarray) -> np.ndarray:
    """Median of the rows resampled by cluster multiplicities `counts` (b, K): exactly np.median of the concatenated rows."""
    W = counts[:, cl_sorted]
    cw = np.cumsum(W, axis=1, dtype=np.int64)
    tot = cw[:, -1]
    p1 = (tot + 1) // 2
    p2 = tot // 2 + 1
    n = len(vals_sorted)
    i1 = np.minimum((cw < p1[:, None]).sum(axis=1), n - 1)
    i2 = np.minimum((cw < p2[:, None]).sum(axis=1), n - 1)
    out = 0.5 * (vals_sorted[i1] + vals_sorted[i2])
    out[tot == 0] = np.nan                    # a replicate that drew no cluster holding a row of this table / stratum
    return out


def draws(seed: int, K: int, B: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return rng.integers(0, K, size=(B, K))


def boot_medians(tabs: dict, clkey: str, order: list, columns: list, seed: int, B: int, chunk: int = 1000) -> dict:
    """tabs: {name: DataFrame}; for every table and column (e.g. 'ape_R0') the B replicate medians; the same draws for all."""
    K = len(order)
    pos = {c: i for i, c in enumerate(order)}
    idx = draws(seed, K, B)
    prep = {}
    for tname, df in tabs.items():
        ci = df[clkey].map(pos).to_numpy().astype(np.int64)
        for col in columns:
            v = df[col].to_numpy(float)
            o = np.argsort(v, kind="stable")
            prep[(tname, col)] = (v[o], ci[o])
    out = {k: np.empty(B) for k in prep}
    for lo in range(0, B, chunk):
        sl = idx[lo:lo + chunk]
        b = len(sl)
        flat = (sl + np.arange(b)[:, None] * K).ravel()
        counts = np.bincount(flat, minlength=b * K).reshape(b, K).astype(np.int32)
        for k, (v, c) in prep.items():
            out[k][lo:lo + b] = wmedian(v, c, counts)
    return out


def ci95(x: np.ndarray) -> list:
    lo, hi = np.nanpercentile(x, [2.5, 97.5])
    return [float(lo), float(hi)]


def cluster_intervals(g: pd.DataFrame, ckey: str, seed: int, B: int, prefix: str = "ape_", arms=IARMS, order=None) -> dict:
    """Intervals of the median of every arm of `arms` and the paired differences.  The draws are over `order` (the clusters of
    the whole unit, sorted; default: the distinct `ckey` of g); a stratum is the subset g of the unit's rows, so a replicate
    that draws no cluster holding a row of g has no median and is left out of the percentile."""
    if order is None:
        order = sorted(g[ckey].unique())
    med = boot_medians({"u": g}, ckey, order, [prefix + a for a in arms], seed, B)
    m = {a: med[("u", prefix + a)] for a in arms}
    res = {("own", a): ci95(m[a]) for a in arms}
    res[("n_empty_replicates", "")] = int(np.isnan(m[arms[0]]).sum())
    for a in ("C2", "C1"):
        if a in m and "R0" in m:
            res[("d_R0", a)] = ci95(m[a] - m["R0"])
    for a in ("R0", "C1"):
        if a in m and "C2" in m:
            res[("d_C2", a)] = ci95(m[a] - m["C2"])
    return res


def point_med(g: pd.DataFrame, prefix: str = "ape_") -> dict:
    return {a: float(np.median(g[prefix + a])) for a in ARMS_P4 if (prefix + a) in g.columns}


COLS_UNIT = ["n_scenes", "n_families", "n", "median_ape", "median_signed", "mean_ape", "mean_signed", "p90_ape", "share_ape_le_10",
             "d_median_vs_R0", "ape_scn_lo", "ape_scn_hi", "d_R0", "d_R0_scn_lo", "d_R0_scn_hi", "d_C2", "d_C2_scn_lo", "d_C2_scn_hi",
             "ape_fam_lo", "ape_fam_hi", "d_R0_fam_lo", "d_R0_fam_hi", "d_C2_fam_lo", "d_C2_fam_hi"]


def unit_rows(g: pd.DataFrame, arms: list, B: int, with_ci: bool = True, orders: dict | None = None) -> list:
    """One dict per arm for the row set g: counts, point statistics (all arms), intervals (R0, C2, C1) of both cluster types.
    `orders` = the unit's cluster lists when g is a stratum of the unit (the draws stay those of the unit)."""
    if len(g) == 0:
        return []
    pts = {a: stat_block(g["ape_" + a], g["sg_" + a]) for a in arms}
    iv = {}
    if with_ci:
        for tag, ckey, seed in (("scn", "scene", SEED_SCN), ("fam", "family", SEED_FAM)):
            iv[tag] = cluster_intervals(g, ckey, seed, B, order=None if orders is None else orders[ckey])
    rows = []
    for a in arms:
        r = {"arm": a, "n_scenes": int(g["scene"].nunique()), "n_families": int(g["family"].nunique()), **pts[a]}
        if with_ci:
            r["empty_replicates_scn"] = iv["scn"][("n_empty_replicates", "")]
            r["empty_replicates_fam"] = iv["fam"][("n_empty_replicates", "")]
        r["d_median_vs_R0"] = pts[a]["median_ape"] - pts["R0"]["median_ape"]
        if a in ("C2", "C1"):
            r["d_R0"] = pts[a]["median_ape"] - pts["R0"]["median_ape"]
        if a in ("R0", "C1"):
            r["d_C2"] = pts[a]["median_ape"] - pts["C2"]["median_ape"]
        if with_ci and a in IARMS:
            for tag in ("scn", "fam"):
                lo, hi = iv[tag][("own", a)]
                r[f"ape_{tag}_lo"], r[f"ape_{tag}_hi"] = lo, hi
                for base in ("d_R0", "d_C2"):
                    if (base, a) in iv[tag]:
                        r[f"{base}_{tag}_lo"], r[f"{base}_{tag}_hi"] = iv[tag][(base, a)]
        rows.append(r)
    return rows


# ------------------------------------------------------------------------------------------------------------------ units
def make_units(d: pd.DataFrame) -> dict:
    """The row sets the tables are made of.  The 12 cells (FIT rows of A and B, set C, set D without its HOLD-family item) and
    the pooled FIT sets FIT_<capture>_<sensor> (A without HOLD plus B)."""
    u = {}
    for cell in CELLS12:
        g = d[d.celltag == cell]
        if cell[0] in "AB":
            g = g[g.role == "FIT"]
        elif cell[0] == "D":
            g = g[g.role == "OLD"]
        u[cell] = g
    for cap in ("T2", "T0"):
        for s in ("ip", "v3b"):
            cells = [c for c in CELLS12 if c[0] in "AB" and c.endswith(f"_{cap}_{s}")]
            u[f"FIT_{cap}_{s}"] = d[d.celltag.isin(cells) & (d.role == "FIT")]
    return u


def arms_for(unit: str) -> list:
    return ARMS_P4 if unit[0] in "CD" else ARMS


def stratum_masks(g: pd.DataFrame) -> dict:
    b = band_of(g["Vt"])
    out = {"band": {BAND_LAB[k]: (b == k) for k in range(5)},
           "path": {"carve": (g["dual_path_plane"] == 0).to_numpy(), "plane": (g["dual_path_plane"] == 1).to_numpy()},
           "nbr": {"alone": ~(g["f_x_n_nbr"] > 0).to_numpy(), "with neighbour": (g["f_x_n_nbr"] > 0).to_numpy()}}
    return out


def build_tables(units: dict, B: int, strata_units=None, log=None) -> dict:
    out = {"cells": [], "band": [], "path": [], "nbr": []}
    for unit, g in units.items():
        for r in unit_rows(g, arms_for(unit), B):
            out["cells"].append({"unit": unit, **r})
        if strata_units is not None and unit not in strata_units:
            continue
        sm = stratum_masks(g)
        orders = {"scene": sorted(g["scene"].unique()), "family": sorted(g["family"].unique())}
        for kind in ("band", "path", "nbr"):
            for lab, m in sm[kind].items():
                gg = g[np.asarray(m)]
                for r in unit_rows(gg, arms_for(unit), B, orders=orders):
                    out[kind].append({"unit": unit, kind: lab, **r})
        if log:
            log(f"unit {unit} done")
    return {k: pd.DataFrame(v) for k, v in out.items()}


# --------------------------------------------------------------------------------------------------------------- plates
def per_plate(g: pd.DataFrame, arms: list) -> pd.DataFrame:
    agg = g.groupby("scene").agg(tt=("Vt", "sum"), family=("family", "first"), path=("dual_path_plane", "first"),
                                 n_items=("Vt", "size"), **{"tv_" + a: ("V_" + a, "sum") for a in arms})
    for a in arms:
        agg["sg_" + a] = 100.0 * (agg["tv_" + a] / agg["tt"] - 1.0)
        agg["ape_" + a] = agg["sg_" + a].abs()
    agg = agg.reset_index()
    return agg


def plate_rows(g: pd.DataFrame, arms: list, B: int) -> list:
    rows = []
    unit_plates = sorted(g["scene"].unique())
    for grp, m in (("all", None), ("carve plates", 0), ("plane plates", 1)):
        gg = g if m is None else g[g["dual_path_plane"] == m]
        if len(gg) == 0:
            continue
        pl = per_plate(gg, arms)
        iv = cluster_intervals(pl, "scene", SEED_SCN, B, arms=arms, order=unit_plates)
        med = {a: float(np.median(pl["ape_" + a])) for a in arms}
        for a in arms:
            r = {"group": grp, "arm": a, "n_plates": int(len(pl)), "n_items": int(len(gg)), "median_ape": med[a],
                 "median_signed": float(np.median(pl["sg_" + a])), "mean_ape": float(pl["ape_" + a].mean())}
            if a in ("R0", "C1"):
                r["d_C2"] = med[a] - med["C2"]
            if a in ("C2", "C1"):
                r["d_R0"] = med[a] - med["R0"]
            r["ape_scn_lo"], r["ape_scn_hi"] = iv[("own", a)]
            for base in ("d_R0", "d_C2"):
                if (base, a) in iv:
                    r[f"{base}_scn_lo"], r[f"{base}_scn_hi"] = iv[(base, a)]
            rows.append(r)
    return rows


def build_plates(units: dict, B: int, extra: dict | None = None) -> pd.DataFrame:
    rows = []
    for unit, g in units.items():
        for r in plate_rows(g, arms_for(unit), B):
            rows.append({"unit": unit, **r})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------------------------------------------- repeat
def repeat_table(d: pd.DataFrame, B: int):
    """Plates with the three captures C_T2_ip, C_R2_ip, C_R3_ip; items present in all three captures of such a plate; per item
    the largest absolute log-ratio between two of its captures; median / mean over items, per arm."""
    caps = ["C_T2_ip", "C_R2_ip", "C_R3_ip"]
    c = d[d.celltag.isin(caps)]
    n_caps = c.groupby("scene").celltag.nunique()
    plates3 = set(n_caps[n_caps == 3].index)
    c3 = c[c.scene.isin(plates3)]
    key = c3.groupby(["scene", "item_id"]).celltag.nunique()
    keep = key[key == 3].index
    cc = c3.set_index(["scene", "item_id"]).loc[keep].reset_index()
    base = cc[cc.celltag == "C_T2_ip"].set_index(["scene", "item_id"])
    items = pd.DataFrame({"scene": base.index.get_level_values(0), "item_id": base.index.get_level_values(1),
                          "family": base["family"].to_numpy()})
    for a in ARMS_P4:
        piv = cc.pivot(index=["scene", "item_id"], columns="celltag", values="V_" + a)[caps]
        with np.errstate(divide="ignore", invalid="ignore"):
            lg = np.log(piv.to_numpy(float))
        span = lg.max(axis=1) - lg.min(axis=1)           # the largest of |ln Vi - ln Vj| over the three pairs
        items["spread_" + a] = pd.Series(span, index=piv.index).reindex(pd.MultiIndex.from_frame(items[["scene", "item_id"]])).to_numpy()
    rows = []
    ivs = {}
    for tag, ckey, seed in (("scn", "scene", SEED_SCN), ("fam", "family", SEED_FAM)):
        ivs[tag] = cluster_intervals(items, ckey, seed, B, prefix="spread_", arms=ARMS_P4)
    med = {a: float(np.median(items["spread_" + a])) for a in ARMS_P4}
    for a in ARMS_P4:
        sp = items["spread_" + a].to_numpy(float)
        r = {"arm": a, "n_items": int(len(items)), "n_plates": int(items.scene.nunique()), "median_spread_ln": med[a],
             "median_spread_pct": float(100 * (math.exp(med[a]) - 1)), "mean_spread_ln": float(np.mean(sp)),
             "n_nonfinite": int((~np.isfinite(sp)).sum())}
        if a in ("R0", "C1"):
            r["d_C2"] = med[a] - med["C2"]
        if a in ("C2", "C1"):
            r["d_R0"] = med[a] - med["R0"]
        for tag in ("scn", "fam"):
            r[f"spread_{tag}_lo"], r[f"spread_{tag}_hi"] = ivs[tag][("own", a)]
            for b_ in ("d_R0", "d_C2"):
                if (b_, a) in ivs[tag]:
                    r[f"{b_}_{tag}_lo"], r[f"{b_}_{tag}_hi"] = ivs[tag][(b_, a)]
        rows.append(r)
    # variants of the reading (items with only two captures, plates with fewer than three captures): median only
    var = []
    key2 = c.groupby(["scene", "item_id"]).celltag.nunique()
    for vname, keepidx in (("items_with_3_captures_any_plate", key2[key2 == 3].index), ("items_with_2_or_3_captures", key2[key2 >= 2].index)):
        cv = c.set_index(["scene", "item_id"]).loc[keepidx].reset_index()
        for a in ARMS_P4:
            piv = cv.pivot(index=["scene", "item_id"], columns="celltag", values="V_" + a)[caps]
            with np.errstate(divide="ignore", invalid="ignore"):
                lg = np.log(piv.to_numpy(float))
            span = np.nanmax(lg, axis=1) - np.nanmin(lg, axis=1)
            var.append({"variant": vname, "arm": a, "n_items": int(len(piv)), "median_spread_ln": float(np.median(span))})
    return pd.DataFrame(rows), items, pd.DataFrame(var)


# -------------------------------------------------------------------------------------------------------------- thickness
def thickness_rows(g: pd.DataFrame, sensor: str) -> list:
    """d = 10 (V - Vt) / A in mm; per band and arm (C2, CV): median and quartiles, signed median and median APE of the arm;
    the same split by the dish offset flag: at the 5 mm floor (== 5.0), above it, missing (NaN)."""
    rows = []
    dz = g["f_sl_dish_dz_mm"].to_numpy(float)
    flags = {"all": np.ones(len(g), bool), "at floor": dz == 5.0, "above floor": (dz != 5.0) & np.isfinite(dz), "missing": ~np.isfinite(dz)}
    b = band_of(g["Vt"])
    A = g["f_footprint_cm2"].to_numpy(float)
    for k, lab in enumerate(BAND_LAB + ["all"]):
        for flag, fm in flags.items():
            m = fm & ((b == k) if lab != "all" else True)
            for arm in ("C2", "CV"):
                th = 10.0 * (g["V_" + arm].to_numpy(float) - g["Vt"].to_numpy(float)) / A
                x = th[m]
                r = {"sensor": sensor, "band": lab, "dish": flag, "arm": arm, "n": int(m.sum())}
                if m.sum():
                    q = np.percentile(x, [25, 50, 75])
                    r.update({"d_q25_mm": float(q[0]), "d_median_mm": float(q[1]), "d_q75_mm": float(q[2]),
                              "signed_median_pct": float(np.median(g["sg_" + arm].to_numpy(float)[m])),
                              "median_ape_pct": float(np.median(g["ape_" + arm].to_numpy(float)[m]))})
                rows.append(r)
    return rows


def thickness_table(d: pd.DataFrame, role: str = "FIT") -> pd.DataFrame:
    rows = []
    for tab, cells in TABLES.items():
        g = d[d.celltag.isin(cells) & (d.role == role)]
        rows += thickness_rows(g, SENSOR_OF[tab])
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------------------------ core and score
def t2_tables(d: pd.DataFrame, role: str = "FIT") -> dict:
    return {t: d[d.celltag.isin(c) & (d.role == role)].copy() for t, c in TABLES.items()}


def cluster_order(tabs: dict, clkey: str) -> list:
    return sorted(set().union(*[set(df[clkey]) for df in tabs.values()]))


DIFFS = {"C1-R0": ("C1", "R0"), "C1-C2": ("C1", "C2"), "C2-R0": ("C2", "R0"), "CV-R0": ("CV", "R0"),
         "BL25-R0": ("BL25", "R0"), "BL50-R0": ("BL50", "R0"), "C1-CV": ("C1", "CV")}


def score_block(tabs: dict, B: int, arms=ARMS) -> tuple[dict, dict]:
    """The structure of the score output: table medians, scores, intervals of the scores and of the table medians, paired
    differences of the scores.  Also returns the replicate scores (for the alternative readings)."""
    cols = ["ape_" + a for a in arms]
    res = {"tables": list(tabs), "table_medians": {}, "score": {}, "score_ci": {}, "table_ci": {}, "diff": {}, "B": B,
           "seeds": {"family": SEED_FAM, "scene": SEED_SCN}}
    for a in arms:
        res["table_medians"][a] = {t: float(np.median(df["ape_" + a])) for t, df in tabs.items()}
        res["score"][a] = max(res["table_medians"][a].values())
    rep = {}
    for ckey, seed, name in (("family", SEED_FAM, "family"), ("scene", SEED_SCN, "scene")):
        order = cluster_order(tabs, ckey)
        med = boot_medians(tabs, ckey, order, cols, seed, B)
        sc = {a: np.maximum.reduce([med[(t, "ape_" + a)] for t in tabs]) for a in arms}
        rep[name] = {"med": med, "sc": sc}
        res["score_ci"][name] = {a: dict(zip(("lo", "hi"), ci95(sc[a])), score=res["score"][a]) for a in arms}
        res["table_ci"][name] = {a: {t: dict(zip(("lo", "hi"), ci95(med[(t, "ape_" + a)])), median=res["table_medians"][a][t]) for t in tabs}
                                 for a in arms}
        res["diff"][name] = {}
        for dn, (x, y) in DIFFS.items():
            if x in arms and y in arms:
                res["diff"][name][dn] = dict(zip(("lo", "hi"), ci95(sc[x] - sc[y])), diff=res["score"][x] - res["score"][y])
    return res, rep


def strata_summary(tabs: dict, mask_fn, arms=ARMS) -> dict:
    out = {}
    for t, df in tabs.items():
        sub = df[mask_fn(df)]
        s = SENSOR_OF[t]
        out[s] = {"n": int(len(sub)), **{a: float(np.median(sub["ape_" + a])) for a in arms}}
    return out


def bias_summary(tabs: dict, arms=ARMS) -> dict:
    return {SENSOR_OF[t]: {a: float(np.median(df["sg_" + a])) for a in arms} for t, df in tabs.items()}


def core_block(d: pd.DataFrame, B: int, meta: dict) -> tuple[dict, dict]:
    tabs = t2_tables(d, "FIT")
    score, rep = score_block(tabs, B)
    val = d[d.celltag == "C_T2_ip"]
    core = {"n_fit_rows": int((d.role == "FIT").sum()), "n_t2_rows": {SENSOR_OF[t]: int(len(df)) for t, df in tabs.items()},
            "score": score,
            "big": strata_summary(tabs, lambda x: x["Vt"] >= 80.0),
            "small": strata_summary(tabs, lambda x: x["Vt"] < 10.0),
            "bias": bias_summary(tabs),
            "g4": {a: stat_block(val["ape_" + a], val["sg_" + a]) for a in ARMS_P4}}
    cells = {}
    for cell in CELLS12:
        g = d[d.celltag == cell]
        cells[cell] = {"collected": int(len(g)), "hold": int(g.role.isin(["HOLD", "OLD_HOLDITEM"]).sum())}
        cells[cell]["usable"] = cells[cell]["collected"] - cells[cell]["hold"]
        gu = g[~g.role.isin(["HOLD", "OLD_HOLDITEM"])]
        cells[cell]["plates"] = int(gu.scene.nunique())
        cells[cell]["families"] = int(gu.family.nunique())
    core["rows"] = {"rows_collected": int(len(d)), "rows_hold_family": int(d.role.isin(["HOLD", "OLD_HOLDITEM"]).sum()),
                    "rows_usable": int((~d.role.isin(["HOLD", "OLD_HOLDITEM"])).sum()), "fit_rows": int((d.role == "FIT").sum()),
                    "fit_families": int(d.loc[d.role == "FIT", "family"].nunique()),
                    "scenes_by_set": {s: int(d.loc[(d.set == s) & ~d.role.isin(["HOLD", "OLD_HOLDITEM"]), "scene"].nunique()) for s in "ABCD"},
                    "cells": cells, "hold_families": meta["hold_reading"]["hold_families"]}
    return core, rep


def decision_block(d: pd.DataFrame, core: dict, rep: dict, B: int) -> dict:
    """The decision of 0.6 from my own numbers, in the layout of the stage's decision record (layout only)."""
    tabs = t2_tables(d, "FIT")
    sc = core["score"]["score"]
    g4 = {"c1": core["g4"]["C1"]["median_ape"], "r0": core["g4"]["R0"]["median_ape"]}
    dif = core["score"]["diff"]["family"]["C1-R0"]
    big = {s: {"c1": core["big"][s]["C1"], "r0": core["big"][s]["R0"]} for s in core["big"]}
    bias = {s: {"c1": core["bias"][s]["C1"], "r0": core["bias"][s]["R0"]} for s in core["bias"]}
    out = {"inputs": {"g4": g4, "cond1": {"diff": dif["diff"], "lo": dif["lo"], "hi": dif["hi"]}, "big": big, "bias": bias}}
    out["q1"] = {**g4, "diff": g4["c1"] - g4["r0"], "limit": 1.0, "pass": bool(g4["c1"] - g4["r0"] <= 1.0)}
    out["cond1"] = {"diff": dif["diff"], "lo": dif["lo"], "hi": dif["hi"], "pass": bool(dif["hi"] < 0)}
    out["cond2"] = {"pass": out["q1"]["pass"]}
    out["cond3"] = {s: {"c1": big[s]["c1"], "r0": big[s]["r0"], "diff": big[s]["c1"] - big[s]["r0"], "limit": 1.0,
                        "pass": bool(big[s]["c1"] - big[s]["r0"] <= 1.0)} for s in big}
    out["cond3"]["pass"] = bool(all(out["cond3"][s]["pass"] for s in big))
    out["cond4"] = {s: {"signed_c1": bias[s]["c1"], "signed_r0": bias[s]["r0"], "abs_c1": abs(bias[s]["c1"]), "abs_r0": abs(bias[s]["r0"]),
                        "pass": bool(abs(bias[s]["c1"]) <= abs(bias[s]["r0"])),
                        "abs_bound_c1_pass": bool(abs(bias[s]["c1"]) <= 5.0), "abs_bound_r0_pass": bool(abs(bias[s]["r0"]) <= 5.0)} for s in bias}
    out["cond4"]["pass"] = bool(all(out["cond4"][s]["pass"] for s in bias))
    out["cond4"]["abs_bound_c1_pass"] = bool(all(out["cond4"][s]["abs_bound_c1_pass"] for s in bias))
    out["cond4"]["abs_bound_limit"] = 5.0
    out["carries_over"] = bool(out["cond1"]["pass"] and out["cond2"]["pass"] and out["cond3"]["pass"] and out["cond4"]["pass"])
    out["failing"] = [k for k, v in (("1", out["cond1"]["pass"]), ("2", out["cond2"]["pass"]), ("3", out["cond3"]["pass"]), ("4", out["cond4"]["pass"])) if not v]
    # Q4: thickness and APE by band, C2 and CV, by sensor (all dish states)
    th = thickness_table(d)
    q4 = {}
    for s in ("ip", "v3b"):
        for a in ("C2", "CV"):
            x = th[(th.sensor == s) & (th.arm == a) & (th.dish == "all")].set_index("band")
            q4[f"{s}/{a}"] = {"d_by_band": {b: float(x.loc[b, "d_median_mm"]) for b in BAND_LAB + ["all"]},
                              "ape_by_band": {b: float(x.loc[b, "median_ape_pct"]) for b in BAND_LAB + ["all"]}}
    out["q4"] = q4
    # alternative readings of the score: the larger of the two taken after the bootstrap difference
    alt = {}
    for name in ("family", "scene"):
        med = rep[name]["med"]
        per = {s: med[(t, "ape_C1")] - med[(t, "ape_R0")] for t, s in zip(tabs, ("ip", "v3b"))}
        pts = {a: core["score"]["table_medians"][a] for a in ("C1", "R0")}
        alt[name] = {
            "per_sensor_difference": {s: {"point": pts["C1"][t] - pts["R0"][t], "ci": ci95(per[s])} for t, s in zip(tabs, ("ip", "v3b"))},
            "max_of_per_sensor_differences": {"point": max(pts["C1"][t] - pts["R0"][t] for t in tabs), "ci": ci95(np.maximum.reduce(list(per.values())))},
        }
        sens_r0 = max(pts["R0"], key=pts["R0"].get)
        sens_c1 = max(pts["C1"], key=pts["C1"].get)
        dfix = med[(sens_c1, "ape_C1")] - med[(sens_r0, "ape_R0")]
        alt[name]["fixed_argmax_sensor"] = {"sensor_R0": sens_r0, "sensor_C1": sens_c1, "point": pts["C1"][sens_c1] - pts["R0"][sens_r0], "ci": ci95(dfix)}
    out["alternative_readings"] = alt
    # G4 with the repeats pooled
    ga = d[d.celltag.isin(["C_T2_ip", "C_R2_ip", "C_R3_ip"])]
    out["alternative_readings"]["G4_with_repeat_captures"] = {"C1": float(np.median(ga["ape_C1"])), "R0": float(np.median(ga["ape_R0"])),
                                                              "diff": float(np.median(ga["ape_C1"]) - np.median(ga["ape_R0"])), "n": int(len(ga))}
    return out


def identity_gate(d: pd.DataFrame, B: int) -> dict:
    """Declaration 0.5: P0 = F(Vs), P1 = F(Vp) (floored) against the published numbers quoted in the declaration text; the same
    unfloored, to say whether the floor changes a number."""
    res = {"published_in_declaration": {
        "validation_P0": [9.19, 2.40], "validation_P1": [9.42, -6.74],
        "FIT_iphone_T2_by_band_P0": [140.8, 23.1, 17.3, 10.5, 8.6], "FIT_iphone_T2_by_band_P1": [160.2, 16.2, 12.7, 9.5, 8.4],
        "scores": {"P0": 16.90, "P1": 12.70}, "P1_minus_P0_family": [-4.20, -5.74, -2.20]}}
    d = d.copy()
    for tag, f in (("floored", True), ("unfloored", False)):
        vs = F(d["dual_v_stock"]) if f else d["dual_v_stock"].to_numpy(float)
        vp = F(d["dual_v_plane"]) if f else d["dual_v_plane"].to_numpy(float)
        for nm, v in (("P0", vs), ("P1", vp)):
            d[f"ape_{nm}_{tag}"] = 100 * np.abs(v / d["Vt"] - 1)
            d[f"sg_{nm}_{tag}"] = 100 * (v / d["Vt"] - 1)
    tabs = t2_tables(d)
    for tag in ("floored", "unfloored"):
        r = {}
        val = d[d.celltag == "C_T2_ip"]
        r["validation"] = {nm: [float(np.median(val[f"ape_{nm}_{tag}"])), float(np.median(val[f"sg_{nm}_{tag}"]))] for nm in ("P0", "P1")}
        fit = tabs["T2/ip"]
        b = band_of(fit["Vt"])
        r["FIT_iphone_T2_by_band"] = {nm: [float(np.median(fit.loc[b == k, f"ape_{nm}_{tag}"])) for k in range(5)] for nm in ("P0", "P1")}
        r["FIT_iphone_T2_by_band_n"] = [int((b == k).sum()) for k in range(5)]
        r["scores"] = {nm: max(float(np.median(df[f"ape_{nm}_{tag}"])) for df in tabs.values()) for nm in ("P0", "P1")}
        order = cluster_order(tabs, "family")
        med = boot_medians(tabs, "family", order, [f"ape_P0_{tag}", f"ape_P1_{tag}"], SEED_FAM, B)
        s0 = np.maximum(med[("T2/ip", f"ape_P0_{tag}")], med[("T2/v3b", f"ape_P0_{tag}")])
        s1 = np.maximum(med[("T2/ip", f"ape_P1_{tag}")], med[("T2/v3b", f"ape_P1_{tag}")])
        r["P1_minus_P0_family"] = [r["scores"]["P1"] - r["scores"]["P0"]] + ci95(s1 - s0)
        res[tag] = r
    res["floor_changes_a_number"] = {
        "validation": res["floored"]["validation"] != res["unfloored"]["validation"],
        "scores": res["floored"]["scores"] != res["unfloored"]["scores"],
        "by_band": res["floored"]["FIT_iphone_T2_by_band"] != res["unfloored"]["FIT_iphone_T2_by_band"],
        "P1_minus_P0": res["floored"]["P1_minus_P0_family"] != res["unfloored"]["P1_minus_P0_family"]}
    pub = res["published_in_declaration"]
    f = res["floored"]
    res["reproduced_to_printed_precision"] = {
        "validation": all(round(f["validation"][nm][i], 2) == pub[f"validation_{nm}"][i] for nm in ("P0", "P1") for i in (0, 1)),
        "by_band": all(round(x, 1) == y for nm in ("P0", "P1") for x, y in zip(f["FIT_iphone_T2_by_band"][nm], pub[f"FIT_iphone_T2_by_band_{nm}"])),
        "scores": all(round(f["scores"][nm], 2) == pub["scores"][nm] for nm in ("P0", "P1")),
        "P1_minus_P0": [round(x, 2) for x in f["P1_minus_P0_family"]] == pub["P1_minus_P0_family"]}
    return res


def hold_block(d: pd.DataFrame, B: int) -> tuple[dict, dict]:
    tabs = t2_tables(d, "HOLD")
    score, rep = score_block(tabs, B)
    res = {"n_hold_items_by_cell": {c: int((d[(d.celltag == c)].role == "HOLD").sum()) for c in ("A_T0_ip", "A_T2_ip", "A_T2_v3b")},
           "n_hold_items_D": int((d.role == "OLD_HOLDITEM").sum()), "score": score}
    return res, rep


# --------------------------------------------------------------------------------------------------------------------- run
def flat(o, pre=""):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from flat(v, f"{pre}/{k}" if pre else str(k))
    elif isinstance(o, (list, tuple)):
        for i, v in enumerate(o):
            yield from flat(v, f"{pre}[{i}]")
    else:
        yield pre, o


def compute(out: Path, B: int) -> dict:
    t0 = time.time()
    out.mkdir(parents=True, exist_ok=True)

    def log(msg):
        print(f"[{time.time() - t0:7.1f}s] {msg}", flush=True)

    d = load_rows()
    meta = {"rows_file": str(ROWS.relative_to(ROOT)), "rows_sha256": hashlib.sha256(open(ROWS, "rb").read()).hexdigest(),
            "n_rows": len(d), "B": B, "numpy": np.__version__, "pandas": pd.__version__, "start": time.strftime("%Y-%m-%d %H:%M:%S %Z")}
    d, hinfo = derive_roles(d)
    d, ainfo = add_arms(d)
    meta["hold_reading"], meta["arm_checks"] = hinfo, ainfo
    cnt = counts_table(d)
    cnt.to_csv(out / "counts.csv", index=False)
    meta["fit_rows_total"] = int((d.role == "FIT").sum())
    meta["fit_rows_by_cell"] = {k: int(v) for k, v in d[d.role == "FIT"].groupby("celltag").size().items()}
    meta["fit_rows_T2_by_table"] = {t: int(len(x)) for t, x in t2_tables(d).items()}
    meta["fit_families"] = int(d.loc[d.role == "FIT", "family"].nunique())
    meta["fit_scenes"] = int(d.loc[d.role == "FIT", "scene"].nunique())
    meta["roles"] = {k: int(v) for k, v in d.role.value_counts().items()}
    meta["hold_rows_by_cell"] = {k: int(v) for k, v in d[d.role == "HOLD"].groupby("celltag").size().items()}
    meta["hold_items_in_old_plates"] = d[d.role == "OLD_HOLDITEM"][["celltag", "scene", "item_id", "name"]].to_dict("records")
    d.drop(columns=[c for c in d.columns if c.startswith("sg_")]).to_csv(out / "rows_with_arms.csv.gz", index=False, float_format="%.17g")
    log("rows, roles, arms done")

    # identity gate (before any C1 number is used further)
    idr = identity_gate(d, B)
    (out / "identity.json").write_text(json.dumps(idr, indent=1))
    log(f"identity gate done: reproduced {idr['reproduced_to_printed_precision']}")

    # core and decision
    core, rep = core_block(d, B, meta)
    core["rows"]["dropped_unusable"] = int((~d["scored"].astype(bool) | ~(d["Vt"] > 0)).sum())
    (out / "core.json").write_text(json.dumps(core, indent=1))
    dec = decision_block(d, core, rep, B)
    add_q4_flags(dec)
    (out / "decision.json").write_text(json.dumps(dec, indent=1))
    log(f"core and decision done: carries_over={dec['carries_over']}")

    # tables with intervals
    units = make_units(d)
    tb = build_tables(units, B, strata_units={"C_T2_ip", "D_T0_ip", "D_T2_ip", "FIT_T2_ip", "FIT_T2_v3b", "FIT_T0_ip", "FIT_T0_v3b"}, log=log)
    for k, fn in (("cells", "cells.csv"), ("band", "strata_band.csv"), ("path", "strata_path.csv"), ("nbr", "strata_nbr.csv")):
        tb[k].to_csv(out / fn, index=False)
    build_plates(units, B).to_csv(out / "plates.csv", index=False)
    log("plates done")
    rep_tab, rep_items, rep_var = repeat_table(d, B)
    rep_tab.to_csv(out / "repeat.csv", index=False)
    rep_items.to_csv(out / "repeat_items.csv", index=False)
    rep_var.to_csv(out / "repeat_variants.csv", index=False)
    thickness_table(d).to_csv(out / "thickness.csv", index=False)
    log("repeat and thickness done")

    # HOLD stage (after the decision files exist; the committed stage did the same)
    hres, _ = hold_block(d, B)
    (out / "hold.json").write_text(json.dumps(hres, indent=1))
    hunits = {c: d[(d.celltag == c) & (d.role == "HOLD")] for c in ("A_T0_ip", "A_T2_ip", "A_T2_v3b")}
    htb = build_tables(hunits, B, strata_units=set(hunits))
    for k, fn in (("cells", "hold_cells.csv"), ("band", "hold_band.csv"), ("path", "hold_path.csv")):
        htb[k].to_csv(out / fn, index=False)
    build_plates(hunits, B).to_csv(out / "hold_plates.csv", index=False)
    hall = {c: d[(d.celltag == c)] for c in ("A_T0_ip", "A_T2_ip", "A_T2_v3b")}
    build_plates(hall, B).to_csv(out / "hold_plates_all_items.csv", index=False)
    thickness_table(d, "HOLD").to_csv(out / "hold_thickness.csv", index=False)
    log("hold done")
    # the one HOLD-family item of the older plates
    dh = d[d.role == "OLD_HOLDITEM"]
    dh[["celltag", "scene", "item_id", "name", "family", "Vt"] + [f"V_{a}" for a in ARMS] + [f"ape_{a}" for a in ARMS]].to_csv(out / "hold_D_items.csv", index=False)

    (out / "extras.json").write_text(json.dumps(extras_block(d), indent=1))
    (out / "variants.json").write_text(json.dumps(variants_block(d, B, rep, tb), indent=1))
    log("extras and variants done")
    meta["seconds"] = round(time.time() - t0, 1)
    meta["end"] = time.strftime("%Y-%m-%d %H:%M:%S %Z")
    (out / "compute_meta.json").write_text(json.dumps(meta, indent=1, default=str))
    log("all done")
    return meta



def add_q4_flags(dec: dict) -> None:
    """Q4 read-out: d in the three bands 10-20 / 20-40 / 40-80 mL; all positive; max/min; the relative error falls with size.
    'flat' and 'grows' need a threshold that the declaration does not give: not computed here (see report, readings)."""
    for k, v in dec["q4"].items():
        dd = [v["d_by_band"][b] for b in ("10-20", "20-40", "40-80")]
        ap = [v["ape_by_band"][b] for b in BAND_LAB]
        v["d"] = dd
        v["all_positive"] = bool(all(x > 0 for x in dd))
        v["ratio_max_over_min"] = float(max(dd) / min(dd)) if v["all_positive"] else float("nan")
        v["ape_falls"] = bool(all(ap[i] > ap[i + 1] for i in range(len(ap) - 1)))


def extras_block(d: pd.DataFrame) -> dict:
    """Numbers of the stage's identity record and of SOURCES.json that I can recompute from the rows alone."""
    res = {}
    g = t2_tables(d)["T2/v3b"]
    vt = g["Vt"].to_numpy(float)

    def stats(mask):
        r = {}
        for tag, v in (("floored", F(g["dual_v_stock"])), ("unfloored", g["dual_v_stock"].to_numpy(float))):
            ape, sg = (100 * np.abs(v / vt - 1))[mask], (100 * (v / vt - 1))[mask]
            r[tag] = {"mean_ape": float(ape.mean()), "mean_signed": float(sg.mean()), "median_ape": float(np.median(ape)),
                      "median_signed": float(np.median(sg)), "n": int(mask.sum())}
        return r
    res["floor_means_T2_v3b_P0"] = {"band<10": stats(band_of(vt) == 0), "path_carve": stats((g["dual_path_plane"] == 0).to_numpy()),
                                    "all": stats(np.ones(len(g), bool))}
    fit = d[d.role == "FIT"]
    t2 = pd.concat(t2_tables(d).values())
    res["rows_below_1_ml"] = {
        "all_rows": {"Vs": int((d.dual_v_stock < 1).sum()), "Vc": int((d.dual_v_carve < 1).sum()), "Vp": int((d.dual_v_plane < 1).sum())},
        "FIT_rows": {"Vs": int((fit.dual_v_stock < 1).sum()), "Vc": int((fit.dual_v_carve < 1).sum()), "Vp": int((fit.dual_v_plane < 1).sum())},
        "T2_FIT_rows": {"Vs": int((t2.dual_v_stock < 1).sum()), "Vc": int((t2.dual_v_carve < 1).sum()), "Vp": int((t2.dual_v_plane < 1).sum())}}
    res["rows_nonpositive"] = {"Vs": int((d.dual_v_stock <= 0).sum()), "Vc": int((d.dual_v_carve <= 0).sum()), "Vp": int((d.dual_v_plane <= 0).sum())}
    res["dish_offset_missing_all_rows"] = int(d["f_sl_dish_dz_mm"].isna().sum())
    res["rows_per_cell"] = {c: int((d.celltag == c).sum()) for c in CELLS12}
    res["rows"] = {"rows": int(len(d)), "scored": int(d["scored"].astype(bool).sum()), "n_gt_ge_1": int((d["n_gt"] >= 1).sum())}
    res["geom_vol_equals_dual_v_stock"] = bool(np.allclose(d["geom_vol_ml"], d["dual_v_stock"], rtol=0, atol=1e-9))
    return res


def variants_block(d: pd.DataFrame, B: int, rep: dict, tb: dict) -> dict:
    """Alternative readings of the declaration, each with its numbers (see report.md)."""
    res = {}
    tabs = t2_tables(d)
    # A. rows that count as T2 FIT: the HOLD items of the sealed plates included (against the HOLD rule)
    tabsA = {t: d[d.celltag.isin(c) & d.role.isin(["FIT", "HOLD"])].copy() for t, c in TABLES.items()}
    sc, _ = score_block(tabsA, B, arms=["R0", "C1", "C2"])
    res["A_T2_rows_with_HOLD_items_included"] = {"n": {t: int(len(x)) for t, x in tabsA.items()}, "score": sc["score"],
                                                 "diff_family_C1_R0": sc["diff"]["family"]["C1-R0"], "diff_scene_C1_R0": sc["diff"]["scene"]["C1-R0"]}
    # B. median of an even number of values: the lower of the two middle values instead of their mean
    def lowmed(x):
        return float(np.percentile(np.asarray(x, float), 50, method="lower"))
    sc_low = {a: max(lowmed(df["ape_" + a]) for df in tabs.values()) for a in ("R0", "C1", "C2")}
    val = d[d.celltag == "C_T2_ip"]
    res["B_lower_median_convention"] = {
        "score": sc_low, "score_diff_C1_R0": sc_low["C1"] - sc_low["R0"],
        "G4_diff": lowmed(val.ape_C1) - lowmed(val.ape_R0),
        "cond3_diff": {SENSOR_OF[t]: lowmed(df.loc[df.Vt >= 80, "ape_C1"]) - lowmed(df.loc[df.Vt >= 80, "ape_R0"]) for t, df in tabs.items()},
        "cond4_abs_signed": {SENSOR_OF[t]: [abs(lowmed(df["sg_C1"])), abs(lowmed(df["sg_R0"]))] for t, df in tabs.items()}}
    # C. percentile method of the interval ends of condition 1
    x = rep["family"]["sc"]["C1"] - rep["family"]["sc"]["R0"]
    y = rep["scene"]["sc"]["C1"] - rep["scene"]["sc"]["R0"]
    res["C_percentile_method_cond1"] = {m: {"family": [float(v) for v in np.percentile(x, [2.5, 97.5], method=m)],
                                            "scene": [float(v) for v in np.percentile(y, [2.5, 97.5], method=m)]}
                                        for m in ("linear", "lower", "higher", "nearest", "midpoint")}
    res["C_percentile_method_cond1"]["replicate_share_with_diff_ge_0_family"] = float((x >= 0).mean())
    res["C_percentile_method_cond1"]["replicate_share_with_diff_ge_0_scene"] = float((y >= 0).mean())
    # D. the older plates with and without their one HOLD-family item
    dd = {}
    for cell in ("D_T0_ip", "D_T2_ip"):
        g65, g66 = d[(d.celltag == cell) & (d.role == "OLD")], d[(d.celltag == cell) & d.role.isin(["OLD", "OLD_HOLDITEM"])]
        dd[cell] = {k: {a: float(np.median(g["ape_" + a])) for a in ("R0", "C2", "C1")} | {"n": int(len(g))} for k, g in (("65_rows", g65), ("66_rows", g66))}
    res["D_older_plates_HOLD_item"] = dd
    # E. P4 fitted on the T2 FIT rows only instead of all FIT rows pooled
    t2f = d[(d.role == "FIT") & (d.capture == "T2")]
    best = None
    grid = []
    for tau in P4_GRID_TAU:
        for k in P4_GRID_K:
            v = p4_volume(t2f.dual_v_plane, t2f.dual_v_carve, tau, k)
            grid.append((tau, k, float(np.median(100 * np.abs(v / t2f.Vt.to_numpy() - 1)))))
    best = grid[0]
    for r in grid[1:]:
        if r[2] < best[2] - 1e-9:
            best = r
    vv = d[d.celltag == "C_T2_ip"]
    v4 = p4_volume(vv.dual_v_plane, vv.dual_v_carve, best[0], best[1])
    res["E_P4_fit_on_T2_FIT_rows_only"] = {"best_tau_k": [best[0], best[1]], "fit_median_ape": best[2],
                                           "validation_median_ape": float(np.median(100 * np.abs(v4 / vv.Vt.to_numpy() - 1)))}
    # F. strata intervals with the draws over the stratum's own clusters (instead of the unit's), C_T2_ip and FIT_T2_ip bands
    cells = tb["band"]
    units = make_units(d)
    rows = []
    for unit in ("C_T2_ip", "FIT_T2_ip"):
        g = units[unit]
        b = band_of(g["Vt"])
        for k, lab in enumerate(BAND_LAB):
            gg = g[b == k]
            if len(gg) == 0:
                continue
            for tag, ckey, seed in (("scn", "scene", SEED_SCN), ("fam", "family", SEED_FAM)):
                own = cluster_intervals(gg, ckey, seed, B)
                for a in IARMS:
                    ref = cells[(cells.unit == unit) & (cells.band == lab) & (cells.arm == a)].iloc[0]
                    rows.append({"unit": unit, "band": lab, "arm": a, "cluster": tag, "unit_draws_lo": float(ref[f"ape_{tag}_lo"]),
                                 "unit_draws_hi": float(ref[f"ape_{tag}_hi"]), "own_clusters_lo": own[("own", a)][0], "own_clusters_hi": own[("own", a)][1],
                                 "n_scenes_in_stratum": int(gg.scene.nunique()), "n_families_in_stratum": int(gg.family.nunique()),
                                 "empty_replicates_unit_draws": int(ref[f"empty_replicates_{tag}"])})
    t = pd.DataFrame(rows)
    diff = pd.concat([(t.own_clusters_lo - t.unit_draws_lo).abs(), (t.own_clusters_hi - t.unit_draws_hi).abs()])
    res["F_strata_draws"] = {"interval_ends": int(len(diff)), "ends_differing_by_more_than_0.005": int((diff > 0.005).sum()),
                             "ends_identical": int((diff < 1e-12).sum()),
                             "max_abs_difference": float(diff.max()), "median_abs_difference": float(diff.median()),
                             "max_empty_replicate_share_unit_draws": float(t.empty_replicates_unit_draws.max() / B),
                             "strata_with_empty_replicates": int((t.empty_replicates_unit_draws > 0).sum() / 3)}
    # H. margin of condition 4 (a point comparison in the declaration): paired bootstrap of |signed median C1| - |signed median R0|
    h = {}
    for ckey, seed, name in (("family", SEED_FAM, "family"), ("scene", SEED_SCN, "scene")):
        order = cluster_order(tabs, ckey)
        med = boot_medians(tabs, ckey, order, ["sg_R0", "sg_C1"], seed, B)
        h[name] = {}
        for t, df in tabs.items():
            dlt = np.abs(med[(t, "sg_C1")]) - np.abs(med[(t, "sg_R0")])
            h[name][SENSOR_OF[t]] = {"point": float(abs(np.median(df["sg_C1"])) - abs(np.median(df["sg_R0"]))), "ci": ci95(dlt),
                                     "share_of_replicates_where_condition_4_fails": float((dlt > 0).mean())}
    res["H_condition4_margin"] = h
    # G. condition 3 with an exclusive edge (> 80 instead of >= 80)
    res["G_items_exactly_80_ml"] = int((pd.concat(tabs.values()).Vt == 80.0).sum())
    return res


def seeds(out: Path, B: int) -> dict:
    """The interval of score(C1) - score(R0) at 100 other seeds, both cluster types (declaration 0.4)."""
    d = load_rows()
    d, _ = derive_roles(d)
    d, _ = add_arms(d)
    tabs = t2_tables(d, "FIT")
    rows = []
    for ckey in ("family", "scene"):
        order = cluster_order(tabs, ckey)
        for sd in OTHER_SEEDS:
            med = boot_medians(tabs, ckey, order, ["ape_R0", "ape_C1"], sd, B)
            s0 = np.maximum(med[("T2/ip", "ape_R0")], med[("T2/v3b", "ape_R0")])
            s1 = np.maximum(med[("T2/ip", "ape_C1")], med[("T2/v3b", "ape_C1")])
            lo, hi = ci95(s1 - s0)
            pt = max(float(np.median(df["ape_C1"])) for df in tabs.values()) - max(float(np.median(df["ape_R0"])) for df in tabs.values())
            rows.append({"seed": sd, "cluster": ckey, "diff": pt, "lo": lo, "hi": hi, "upper_below_0": hi < 0, "lower_above_0": lo > 0,
                         "excludes_0": (hi < 0) or (lo > 0)})
    df = pd.DataFrame(rows)
    df.to_csv(out / "seeds_cond1.csv", index=False)
    return {c: {"n_seeds": int((df.cluster == c).sum()), "excludes_0": int(df[df.cluster == c].excludes_0.sum())} for c in ("family", "scene")}



# ======================================================================================================== compare stage
# From here on the committed files of the stage are read AS DATA and compared with the numbers of the compute stage above.
TOL = 1e-9


def _isnum(x) -> bool:
    return isinstance(x, (int, float, np.integer, np.floating)) and not isinstance(x, (bool, np.bool_))


def _same(a, b, tol=TOL) -> bool:
    if isinstance(a, (bool, np.bool_)) or isinstance(b, (bool, np.bool_)):
        return bool(a) == bool(b)
    if not (_isnum(a) and _isnum(b)):
        return a == b
    a, b = float(a), float(b)
    if math.isnan(a) and math.isnan(b):
        return True
    if math.isinf(a) or math.isinf(b):
        return a == b
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))


def compare_frames(mine: pd.DataFrame, theirs: pd.DataFrame, keys: list, name: str, rename: dict | None = None, skip_cols=()) -> dict:
    """Compare every numeric cell of `theirs` with `mine` on the common keys.  A cell where both are NaN is not counted."""
    if rename:
        mine = mine.rename(columns=rename)
    for df in (mine, theirs):
        for k in keys:
            df[k] = df[k].astype(str)
    mi = mine.set_index(keys)
    ti = theirs.set_index(keys)
    res = {"file": name, "rows_theirs": int(len(ti)), "rows_mine": int(len(mi)), "keys": keys, "compared": 0, "agree": 0,
           "disagreements": [], "rows_only_theirs": [], "rows_only_mine": [], "cols_missing_in_mine": {}, "max_abs_dev": 0.0,
           "max_abs_dev_at": None, "dup_keys_theirs": int(ti.index.duplicated().sum()), "dup_keys_mine": int(mi.index.duplicated().sum())}
    only_t = ti.index.difference(mi.index)
    only_m = mi.index.difference(ti.index)
    res["rows_only_theirs"] = [list(x) if isinstance(x, tuple) else [x] for x in only_t[:20]]
    res["n_rows_only_theirs"] = int(len(only_t))
    res["n_rows_only_mine"] = int(len(only_m))
    res["rows_only_mine"] = [list(x) if isinstance(x, tuple) else [x] for x in only_m[:20]]
    common = ti.index.intersection(mi.index)
    for col in ti.columns:
        if col in skip_cols:
            continue
        if col not in mi.columns:
            n = int(ti.loc[common, col].notna().sum())
            if n:
                res["cols_missing_in_mine"][col] = n
            continue
        tv = ti.loc[common, col]
        mv = mi.loc[common, col]
        for key in common:
            a, b = tv.loc[key], mv.loc[key]
            if isinstance(a, pd.Series):          # duplicated key: skip, counted above
                continue
            an = (a is None) or (isinstance(a, float) and math.isnan(a))
            bn = (b is None) or (isinstance(b, float) and math.isnan(b))
            if an and bn:
                continue
            res["compared"] += 1
            ok = (not an) and (not bn) and _same(a, b)
            if ok:
                res["agree"] += 1
                if _isnum(a):
                    dev = abs(float(a) - float(b))
                    if dev > res["max_abs_dev"]:
                        res["max_abs_dev"], res["max_abs_dev_at"] = dev, [str(k) for k in (key if isinstance(key, tuple) else (key,))] + [col]
            else:
                res["disagreements"].append({"key": [str(k) for k in (key if isinstance(key, tuple) else (key,))], "column": col,
                                             "theirs": None if an else (float(a) if _isnum(a) else str(a)),
                                             "mine": None if bn else (float(b) if _isnum(b) else str(b))})
    res["n_disagree"] = len(res["disagreements"])
    return res


def compare_json(mine: dict, theirs: dict, name: str, skip_prefixes=(), skip_substr=()) -> dict:
    fm = dict(flat(mine))
    ft = dict(flat(theirs))
    res = {"file": name, "compared": 0, "agree": 0, "disagreements": [], "leaves_theirs_not_computed_by_me": [], "max_abs_dev": 0.0,
           "max_abs_dev_at": None}
    for path, tv in ft.items():
        if any(path.startswith(p) for p in skip_prefixes) or any(sbs in path for sbs in skip_substr):
            continue
        if not (_isnum(tv) or isinstance(tv, (bool, np.bool_))):
            continue
        if isinstance(tv, float) and math.isnan(tv):
            continue
        if path not in fm:
            res["leaves_theirs_not_computed_by_me"].append(path)
            continue
        mv = fm[path]
        res["compared"] += 1
        if _same(mv, tv):
            res["agree"] += 1
            if _isnum(tv):
                dev = abs(float(mv) - float(tv))
                if dev > res["max_abs_dev"]:
                    res["max_abs_dev"], res["max_abs_dev_at"] = dev, path
        else:
            res["disagreements"].append({"key": [path], "column": "", "theirs": tv, "mine": mv})
    res["n_disagree"] = len(res["disagreements"])
    res["n_leaves_not_computed_by_me"] = len(res["leaves_theirs_not_computed_by_me"])
    res["leaves_theirs_not_computed_by_me"] = res["leaves_theirs_not_computed_by_me"][:40]
    return res


def compare_stage(out: Path) -> None:
    t0 = time.time()
    results = []
    T = lambda f: pd.read_csv(STAGE1 / f)          # noqa: E731
    M = lambda f: pd.read_csv(out / f)             # noqa: E731
    # tables
    for fn, keys in (("cells.csv", ["unit", "arm"]), ("strata_band.csv", ["unit", "band", "arm"]), ("strata_path.csv", ["unit", "path", "arm"]),
                     ("strata_nbr.csv", ["unit", "nbr", "arm"]), ("plates.csv", ["unit", "group", "arm"]),
                     ("hold_cells.csv", ["unit", "arm"]), ("hold_band.csv", ["unit", "band", "arm"]), ("hold_path.csv", ["unit", "path", "arm"]),
                     ("hold_plates.csv", ["unit", "group", "arm"]), ("hold_plates_all_items.csv", ["unit", "group", "arm"]),
                     ("thickness.csv", ["sensor", "band", "dish", "arm"]), ("hold_thickness.csv", ["sensor", "band", "dish", "arm"]),
                     ("repeat.csv", ["arm"])):
        results.append(compare_frames(M(fn), T(fn), keys, fn))
    # repeat items
    mi = M("repeat_items.csv")
    mi["key"] = mi["scene"].astype(str) + ":" + mi["item_id"].astype(str)
    results.append(compare_frames(mi, T("repeat_items.csv"), ["key"], "repeat_items.csv", skip_cols=("scene",)))
    # the HOLD item of the older plates
    mh = M("hold_D_items.csv").rename(columns={"Vt": "true_vol_ml", **{f"V_{a}": a for a in ARMS}})
    mh["key"] = mh["celltag"] + ":" + mh["scene"].astype(str) + ":" + mh["item_id"].astype(str)
    th = T("hold_D_items.csv")
    th["key"] = th["celltag"] + ":" + th["scene"].astype(str) + ":" + th["item_id"].astype(str)
    results.append(compare_frames(mh, th, ["key"], "hold_D_items.csv", skip_cols=("celltag", "scene", "item_id", "name", "family")))
    # json files
    core_t = json.load(open(STAGE1 / "core.json"))
    results.append(compare_json(json.load(open(out / "core.json")), core_t, "core.json", skip_prefixes=("code", "fit_rows_sha256")))
    dec_t = json.load(open(STAGE1 / "decision.json"))
    results.append(compare_json(json.load(open(out / "decision.json")), dec_t, "decision.json",
                                skip_prefixes=("code", "core_code", "identity_code", "inputs_sha256", "fit_rows_sha256", "seeds_100", "expectations")))
    hold_t = json.load(open(STAGE1 / "hold.json"))
    results.append(compare_json(json.load(open(out / "hold.json")), hold_t, "hold.json", skip_prefixes=("code", "seconds")))
    # their identity record and SOURCES.json: the numbers that can be recomputed from the rows alone
    ex = json.load(open(out / "extras.json"))
    idj = json.load(open(STAGE1 / "identity.json"))
    km = {("fit_by_band.csv", "T2/v3b/<10/P0"): "band<10", ("fit_by_path.csv", "T2/v3b/carve/P0"): "path_carve", ("fit_by_capture.csv", "T2/v3b/P0"): "all"}
    mf, tf = {}, {}
    for e in idj["floor"]["numbers_changed"]:
        for tag, tv in (("floored", e["published"]), ("unfloored", e["unfloored"])):
            nm = f"{e['table']}|{e['key']}|{e['column']}|{tag}"
            mf[nm], tf[nm] = ex["floor_means_T2_v3b_P0"][km[(e["table"], e["key"])]][tag][e["column"]], tv
    results.append(compare_json(mf, tf, "identity.json floor.numbers_changed (6 means, floored and unfloored)"))
    ident = json.load(open(out / "identity.json"))["floored"]
    mh, th = {}, {}
    for h in idj["headline"]:
        nm = f"{h['table']}|{h['key']}|{h['column']}"
        if h["table"] == "validation_overall.csv":
            mine = ident["validation"][h["key"].split("/")[-1]][0 if h["column"] == "median_ape" else 1]
        else:
            q = h["key"]
            mine = {"score": ident["scores"][q], "d_P0": ident["scores"][q] - ident["scores"]["P0"],
                    "d_P0_fam_lo": 0.0 if q == "P0" else ident["P1_minus_P0_family"][1],
                    "d_P0_fam_hi": 0.0 if q == "P0" else ident["P1_minus_P0_family"][2]}[h["column"]]
        mh[nm], th[nm] = mine, h["recomputed"]
    results.append(compare_json(mh, th, "identity.json headline (12 numbers)"))
    src = json.load(open(STAGE1 / "SOURCES.json"))["checks"]
    cnt = pd.read_csv(out / "counts.csv")
    hold_by_cell = {r.celltag: int(r.HOLD + r.OLD_HOLDITEM) for r in cnt.itertuples() if r.HOLD + r.OLD_HOLDITEM > 0}
    mine_ck = {"rows": ex["rows"]["rows"], "scored": ex["rows"]["scored"], "n_gt_eq_1": ex["rows"]["n_gt_ge_1"], "rows_per_cell": ex["rows_per_cell"],
               "below_1_ml": {"geom_vol_ml": ex["rows_below_1_ml"]["all_rows"]["Vs"], "dual_v_carve": ex["rows_below_1_ml"]["all_rows"]["Vc"],
                              "dual_v_plane": ex["rows_below_1_ml"]["all_rows"]["Vp"]},
               "hold_rows_by_cell": hold_by_cell, "dish_offset_missing": ex["dish_offset_missing_all_rows"],
               "geom_vol_equals_dual_v_stock": ex["geom_vol_equals_dual_v_stock"]}
    results.append(compare_json(mine_ck, src, "SOURCES.json checks"))
    # the 100 other seeds
    sp = out / "seeds_cond1.csv"
    if sp.exists():
        ms = pd.read_csv(sp)
        for cl in ("family", "scene"):
            results.append(compare_frames(ms[ms.cluster == cl].copy(), T(f"seeds_cond1_{cl}.csv"), ["seed"], f"seeds_cond1_{cl}.csv", skip_cols=("cluster",)))
        # the summary block of decision.json
        sm = {}
        for cl in ("family", "scene"):
            x = ms[ms.cluster == cl]
            sm[cl] = {"n_seeds": int(len(x)), "upper_below_0": int(x.upper_below_0.sum()), "lower_above_0": int(x.lower_above_0.sum()),
                      "excludes_0": int(x.excludes_0.sum()), "straddles_0": int((~x.excludes_0).sum()), "hi_min": float(x.hi.min()),
                      "hi_max": float(x.hi.max()), "lo_min": float(x.lo.min()), "lo_max": float(x.lo.max())}
        results.append(compare_json({"seeds_100": sm}, {"seeds_100": dec_t["seeds_100"]}, "decision.json (seeds_100 block)"))
    tot_c = sum(r["compared"] for r in results)
    tot_a = sum(r["agree"] for r in results)
    rep = {"generated": time.strftime("%Y-%m-%d %H:%M:%S %Z"), "tolerance": f"|a-b| <= {TOL} * max(1, |a|, |b|)",
           "files": results, "total_compared": tot_c, "total_agree": tot_a, "total_disagree": tot_c - tot_a}
    (out / "compare.json").write_text(json.dumps(rep, indent=1, default=str))
    write_report(out, rep)
    for r in results:
        print(f"{r['file']:42s} compared {r['compared']:6d} agree {r['agree']:6d} disagree {r.get('n_disagree', 0):4d} "
              f"only_theirs {r.get('n_rows_only_theirs', '-')} only_mine {r.get('n_rows_only_mine', '-')} maxdev {r['max_abs_dev']:.2e}")
    print("TOTAL", tot_c, tot_a, tot_c - tot_a, f"{time.time() - t0:.1f}s")



def _f(x, nd=2):
    return f"{x:.{nd}f}"


def write_report(out: Path, rep: dict) -> None:
    """report.md and report.json from my numbers, the comparison and the variants."""
    J = lambda f: json.load(open(out / f))      # noqa: E731
    meta, core, dec, idr, var, ex, hold = J("compute_meta.json"), J("core.json"), J("decision.json"), J("identity.json"), J("variants.json"), J("extras.json"), J("hold.json")
    cnt = pd.read_csv(out / "counts.csv")
    first = json.load(open(out / "compare_first_run.json")) if (out / "compare_first_run.json").exists() else None
    sd = pd.read_csv(out / "seeds_cond1.csv") if (out / "seeds_cond1.csv").exists() else None
    rv = pd.read_csv(out / "repeat_variants.csv")
    rt = pd.read_csv(out / "repeat.csv")
    pl_fit, pl_all = pd.read_csv(out / "plates.csv"), pd.read_csv(out / "hold_plates_all_items.csv")
    L = []
    A = L.append
    pts = core["score"]
    A("# Independent re-derivation of full plates, stage 1 (checker report)\n")
    A(f"Generated {rep['generated']} by `pipeline/tools/fullplates_indep.py` (stages `compute`, `seeds`, `compare`); all outputs in `results/fullplates/indep_stage1/`. "
      "The checker did not read `pipeline/eval/fullplates_blend.py`, its tests, `pipeline/tools/fullplates_mutants.py` or sections 1 to 4 and 6 of `docs/FULL_PLATES.md`, "
      "and did not read any bootstrap function: the draw convention below was fixed on the published identity-gate interval of the declaration text and then reproduced every committed interval.\n")
    A("## Verdict\n")
    tot_c, tot_a = rep["total_compared"], rep["total_agree"]
    A(f"**The committed numbers are {'reproduced' if tot_c == tot_a else 'NOT fully reproduced'} from the declaration and the rows: {tot_a} of {tot_c} numbers compared agree "
      f"(tolerance |a-b| <= 1e-9 max(1,|a|,|b|); the largest deviation of an agreeing number is {max(r['max_abs_dev'] for r in rep['files']):.1e}), "
      f"{tot_c - tot_a} disagree.** The decision comes out the same: C1 {'carries over' if dec['carries_over'] else 'does not carry over'} "
      f"(conditions 1 to 4 {[dec['cond1']['pass'], dec['cond2']['pass'], dec['cond3']['pass'], dec['cond4']['pass']]}).\n")
    A("## 1. Rows, roles, counts (own reading of the HOLD rule)\n")
    hr = meta["hold_reading"]
    A(f"* {meta['n_rows']} rows (sha256 of the rows file `{meta['rows_sha256'][:16]}...`). HOLD by my own reading: the 11 family units of `hold_families.txt` match a row if its family unit is one of them "
      f"({hr['hold_by_family_name']} rows) or if its category, normalised (lower case, `_` to space), is one of the components of a HOLD family unit ({hr['hold_by_category_component']} rows; "
      f"the older plates carry lower-case names; `Cereal bars`, `Nutrition bars`, `Green_Bean`, `Green_beans` are components); the two readings disagree on {hr['family_vs_category_disagree']} rows. "
      f"Total HOLD-family rows {hr['hold_union']} = {meta['roles'].get('HOLD', 0)} in set A (cells {meta['hold_rows_by_cell']}) + {meta['roles'].get('OLD_HOLDITEM', 0)} in set D (one peach, plate s901002, in both D cells). "
      f"The stage's own `hold` flag disagrees with mine on {hr['slim_hold_flag_disagrees_with_mine']} rows.")
    A(f"* Roles: FIT = A outside HOLD + B = **{meta['fit_rows_total']} rows** ({meta['fit_rows_by_cell']}), {meta['fit_families']} family units, {meta['fit_scenes']} scenes; "
      f"T2 FIT rows per sensor table {meta['fit_rows_T2_by_table']}; VAL (set C) {meta['roles'].get('VAL')} rows; older plates (set D) {meta['roles'].get('OLD')} rows without the HOLD-family item (+{meta['roles'].get('OLD_HOLDITEM')} with it).\n")
    A("| cell | set | rows | plates | FIT | HOLD | VAL | OLD | HOLD item in D |\n|---|---|---|---|---|---|---|---|---|")
    for r in cnt.itertuples():
        A(f"| {r.celltag} | {r.set} | {r.rows} | {r.plates} | {r.FIT} | {r.HOLD} | {r.VAL} | {r.OLD} | {r.OLD_HOLDITEM} |")
    A("")
    A("## 2. Arms and the blend function\n")
    ac = meta["arm_checks"]
    A(f"C1, BL25, BL50 were computed from the formula of the declaration (exp of the weighted sum of logs of the floored volumes, weight on the plane volume) and with `eval.voldial_r2a.log_blend(Vp, Vc, w)` "
      f"(imported: {ac['log_blend_imported']}): the two are bit-identical on all {meta['n_rows']} rows (`np.array_equal` {ac.get('C1_log_blend_exactly_equal')}, {ac.get('BL25_log_blend_exactly_equal')}, {ac.get('BL50_log_blend_exactly_equal')}); "
      f"the power-product form F(Vp)^w F(Vc)^(1-w) agrees to {max(ac['C1_power_product_max_rel_diff'], ac['BL25_power_product_max_rel_diff'], ac['BL50_power_product_max_rel_diff']):.1e} relative. "
      f"`log_blend(va, vb, w)` gives `va` unfloored for w >= 1 and `vb` for w <= 0, otherwise the floored blend; the declared weights are interior, so the floor applies. "
      f"P4 was re-fitted by SIZE_POLICY 0.5/0.6 from the declaration alone (grid tau x k, all FIT rows pooled, ties to the earlier grid point): tau = {ac['P4_fit']['best']['tau']}, k = {ac['P4_fit']['best']['k']} (median APE {ac['P4_fit']['best']['median_ape']:.4f} on the FIT rows); "
      f"its validation numbers {core['g4']['P4']['median_ape']:.4f} / {core['g4']['P4']['median_signed']:+.4f} reproduce the declaration's 7.55 / -1.86 and the committed P4 columns.\n")
    A("## 3. Identity gate of the declaration (0.5), my numbers against the text of the declaration\n")
    f_ = idr["floored"]
    A(f"Validation P0 {f_['validation']['P0'][0]:.2f} / {f_['validation']['P0'][1]:+.2f}, P1 {f_['validation']['P1'][0]:.2f} / {f_['validation']['P1'][1]:+.2f} (declared 9.19 / +2.40 and 9.42 / -6.74); "
      f"FIT iphone T2 by band P0 {[round(x, 1) for x in f_['FIT_iphone_T2_by_band']['P0']]}, P1 {[round(x, 1) for x in f_['FIT_iphone_T2_by_band']['P1']]}; scores {f_['scores']['P0']:.2f} and {f_['scores']['P1']:.2f}; "
      f"P1 minus P0 (family clusters) {f_['P1_minus_P0_family'][0]:.2f} [{f_['P1_minus_P0_family'][1]:.2f}, {f_['P1_minus_P0_family'][2]:.2f}] (declared -4.20 [-5.74, -2.20]). Reproduced to the printed precision: {idr['reproduced_to_printed_precision']}. "
      f"The floor changes none of these medians, scores or interval ends ({idr['floor_changes_a_number']}); it changes means (committed identity record: six means of P0 on lidar_v3b; my recomputation of those six, floored and unfloored, agrees, see section 4).\n")
    A("## 4. Comparison with the committed files\n")
    A("Every numeric cell of the committed file was compared with my own number for the same key (a cell that is NaN on both sides is not counted). Tolerance |a-b| <= 1e-9 max(1,|a|,|b|).\n")
    A("| file | compared | agree | disagree | rows only in committed | rows only in mine | largest deviation of agreeing numbers |\n|---|---|---|---|---|---|---|")
    for r in rep["files"]:
        A(f"| {r['file']} | {r['compared']} | {r['agree']} | {r.get('n_disagree', 0)} | {r.get('n_rows_only_theirs', '-')} | {r.get('n_rows_only_mine', '-')} | {r['max_abs_dev']:.1e} |")
    A(f"| **total** | **{tot_c}** | **{tot_a}** | **{tot_c - tot_a}** | | | |\n")
    nc = {r["file"]: r.get("n_leaves_not_computed_by_me", 0) for r in rep["files"] if r.get("n_leaves_not_computed_by_me")}
    A(f"Committed leaves I did not compute (listed in `compare.json`): {nc} (`B` = 10000, the stage's own flag `identity_all_equal`, the `flat` / `grows` classifications of Q4 which need a threshold the declaration does not give; `dropped_unusable` is computed).\n")
    A("### Disagreements\n")
    if tot_c == tot_a:
        A("None at the final state of my code. **History, not smoothed over:** the first full comparison (kept as `compare_first_run.json`) had "
          f"{first['total_disagree'] if first else '?'} disagreements out of {first['total_compared'] if first else '?'}; they had two causes, both mine, none a defect of the committed numbers:")
        if first:
            none_ct = sum(1 for f in first["files"] for d_ in f["disagreements"] if d_["mine"] is None)
            num_ct = sum(1 for f in first["files"] for d_ in f["disagreements"] if d_["mine"] is not None)
            A(f"1. {none_ct} cells: the committed file has an interval (or a spread interval) for an arm for which my first version computed none (plate-level intervals of CV, BL25, BL50; repeat spreads of CV, BL25, BL50, P4). Omission in my code, fixed by computing them.")
            A(f"2. {num_ct} cells: intervals of strata and sub-groups (strata by band, gate path, neighbours; plate groups carve / plane; HOLD strata). My first reading drew clusters over the clusters present in the stratum; "
              "the committed numbers draw over the clusters of the whole unit (the same draws as the unit's own interval) and take the stratum's median on the resampled rows of the stratum, leaving out replicates in which the stratum is empty. "
              "I tested that as a hypothesis on one stratum (C_T2_ip, 10-20 mL: committed scene interval [14.700863, 28.699583], family [18.375368, 28.269688]; reproduced to 8 decimals, 783 of 10 000 family replicates empty) and then changed my code. "
              "The declaration (\"clusters resampled with replacement with all their rows, the same draws ...\") supports this reading but does not force it; see R4 below for how much it matters (no condition of the decision uses a stratum interval). Every point estimate agreed from the first run.")
    else:
        for r in rep["files"]:
            for d_ in r["disagreements"][:50]:
                A(f"* {r['file']} {d_['key']} {d_['column']}: committed {d_['theirs']}, mine {d_['mine']}")
    A("")
    A("## 5. The decision (my numbers)\n")
    sc = pts["score"]
    tm = pts["table_medians"]
    A(f"* Q1 / G4 (C_T2_ip, n = {core['g4']['R0']['n']}): median APE R0 {core['g4']['R0']['median_ape']:.4f}, C1 {core['g4']['C1']['median_ape']:.4f}, C1 minus R0 {dec['q1']['diff']:+.4f} (limit +1.0): {'pass' if dec['q1']['pass'] else 'fail'}.")
    A(f"* Scores (larger of the two sensors' medians on the T2 FIT rows): R0 {sc['R0']:.4f} (ip {tm['R0']['T2/ip']:.4f}, v3b {tm['R0']['T2/v3b']:.4f}), C1 {sc['C1']:.4f} (ip {tm['C1']['T2/ip']:.4f}, v3b {tm['C1']['T2/v3b']:.4f}), C2 {sc['C2']:.4f} (ip {tm['C2']['T2/ip']:.4f}, v3b {tm['C2']['T2/v3b']:.4f}); CV {sc['CV']:.4f}, BL25 {sc['BL25']:.4f}, BL50 {sc['BL50']:.4f}. The binding sensor is lidar_v3b for R0, C2 and C1.")
    d1 = pts["diff"]["family"]["C1-R0"]
    d1s = pts["diff"]["scene"]["C1-R0"]
    A(f"* Condition 1: score(C1) minus score(R0) = {d1['diff']:+.4f}; family-clustered 95 % interval [{d1['lo']:.4f}, {d1['hi']:.4f}] (K = 45 families, seed 20261204): upper end below 0: {d1['hi'] < 0}. Scene-clustered [{d1s['lo']:.4f}, {d1s['hi']:.4f}] (K = 388 scenes, seed 20261205).")
    if sd is not None:
        A(f"* Other seeds (20270001 to 20270100): the interval excludes 0 at {int(sd[sd.cluster == 'family'].excludes_0.sum())} of 100 (family) and {int(sd[sd.cluster == 'scene'].excludes_0.sum())} of 100 (scene) seeds; family upper ends between {sd[sd.cluster == 'family'].hi.min():.4f} and {sd[sd.cluster == 'family'].hi.max():.4f}.")
    c3 = dec["cond3"]
    A(f"* Condition 3 (>= 80 mL, n = {core['big']['ip']['n']} per sensor): C1 minus R0 ip {c3['ip']['diff']:+.4f}, v3b {c3['v3b']['diff']:+.4f} (limit +1.0): {'pass' if c3['pass'] else 'fail'}.")
    c4 = dec["cond4"]
    A(f"* Condition 4: |signed median| C1 / R0: ip {c4['ip']['abs_c1']:.4f} / {c4['ip']['abs_r0']:.4f}, v3b {c4['v3b']['abs_c1']:.4f} / {c4['v3b']['abs_r0']:.4f}: {'pass' if c4['pass'] else 'fail'}; the absolute bound of 5 % (declared next to it, not a condition): |signed median| R0 {core['bias']['ip']['R0']:+.2f} / {core['bias']['v3b']['R0']:+.2f}, C1 {core['bias']['ip']['C1']:+.2f} / {core['bias']['v3b']['C1']:+.2f}, C2 {core['bias']['ip']['C2']:+.2f} / {core['bias']['v3b']['C2']:+.2f} (ip / v3b): fails for R0 and C1 under both sensors, C2 passes under iphone_v2 only.")
    A(f"* Verdict by 0.6: **{'C1 carries over to plates' if dec['carries_over'] else 'C1 does not carry over'}**; failing conditions {dec['failing']}.")
    A(f"* Planner's expectations (0.7), my numbers: (a) C1 on validation {core['g4']['C1']['median_ape']:.2f}, signed {core['g4']['C1']['median_signed']:+.2f}: held; (b) score(C1) {sc['C1']:.2f}, difference {d1['diff']:+.2f}: held; "
      f"(c) below 10 mL R0 {core['small']['ip']['R0']:.1f} / {core['small']['v3b']['R0']:.1f}, C1 {core['small']['ip']['C1']:.1f} / {core['small']['v3b']['C1']:.1f} (ip / v3b): held; "
      f"(d) at 80 mL and above C1 is NOT within 1 point of R0 (it is {abs(c3['ip']['diff']):.2f} and {abs(c3['v3b']['diff']):.2f} points better): the expectation fails, as the committed record says; (e) held; (f) mixed.")
    A("")
    A("### HOLD items (scored after the decision; families not used for the decision)\n")
    hp = hold["score"]
    A(f"Scores on the HOLD T2 rows (A_T2_ip {hold['n_hold_items_by_cell']['A_T2_ip']}, A_T2_v3b {hold['n_hold_items_by_cell']['A_T2_v3b']} items; 11 families, 243 plates): R0 {hp['score']['R0']:.4f}, C2 {hp['score']['C2']:.4f}, C1 {hp['score']['C1']:.4f}. "
      f"Paired intervals, family clusters (K = 11): C1 minus R0 {hp['diff']['family']['C1-R0']['diff']:+.4f} [{hp['diff']['family']['C1-R0']['lo']:.4f}, {hp['diff']['family']['C1-R0']['hi']:.4f}], "
      f"C2 minus R0 {hp['diff']['family']['C2-R0']['diff']:+.4f} [{hp['diff']['family']['C2-R0']['lo']:.4f}, {hp['diff']['family']['C2-R0']['hi']:.4f}], C1 minus C2 {hp['diff']['family']['C1-C2']['diff']:+.4f} [{hp['diff']['family']['C1-C2']['lo']:.4f}, {hp['diff']['family']['C1-C2']['hi']:.4f}]; "
      f"scene clusters (K = 243): C1 minus R0 [{hp['diff']['scene']['C1-R0']['lo']:.4f}, {hp['diff']['scene']['C1-R0']['hi']:.4f}], C2 minus R0 [{hp['diff']['scene']['C2-R0']['lo']:.4f}, {hp['diff']['scene']['C2-R0']['hi']:.4f}], C1 minus C2 [{hp['diff']['scene']['C1-C2']['lo']:.4f}, {hp['diff']['scene']['C1-C2']['hi']:.4f}]. All reproduce the committed `hold.json`.\n")
    A("## 6. Readings of the declaration\n")
    q = dec["alternative_readings"]
    vA = var["A_T2_rows_with_HOLD_items_included"]
    vB = var["B_lower_median_convention"]
    vC = var["C_percentile_method_cond1"]
    vF = var["F_strata_draws"]
    vD = var["D_older_plates_HOLD_item"]
    vE = var["E_P4_fit_on_T2_FIT_rows_only"]
    A(f"**R1. Is the score's \"larger of the two\" taken before or after the bootstrap difference?** Declared and committed: the larger of the two sensors' medians is taken per replicate, then the paired difference of the scores: {d1['diff']:+.3f} [{d1['lo']:.3f}, {d1['hi']:.3f}] (family). "
      f"Other readings: (a) per-sensor paired differences: ip {q['family']['per_sensor_difference']['ip']['point']:+.3f} [{q['family']['per_sensor_difference']['ip']['ci'][0]:.3f}, {q['family']['per_sensor_difference']['ip']['ci'][1]:.3f}], v3b {q['family']['per_sensor_difference']['v3b']['point']:+.3f} [{q['family']['per_sensor_difference']['v3b']['ci'][0]:.3f}, {q['family']['per_sensor_difference']['v3b']['ci'][1]:.3f}]; "
      f"(b) the sensor fixed at the point-estimate argmax of each arm (v3b for both): {q['family']['fixed_argmax_sensor']['point']:+.3f} [{q['family']['fixed_argmax_sensor']['ci'][0]:.3f}, {q['family']['fixed_argmax_sensor']['ci'][1]:.3f}]; "
      f"(c) the larger of the two per-sensor differences per replicate: {q['family']['max_of_per_sensor_differences']['point']:+.3f} [{q['family']['max_of_per_sensor_differences']['ci'][0]:.3f}, {q['family']['max_of_per_sensor_differences']['ci'][1]:.3f}]. Scene clusters give the same picture (upper ends {q['scene']['per_sensor_difference']['ip']['ci'][1]:.2f} ip, {q['scene']['per_sensor_difference']['v3b']['ci'][1]:.2f} v3b). **Verdict unchanged**: the upper end is below 0 under every reading (largest {max(q['family'][k]['ci'][1] if 'ci' in q['family'][k] else max(v['ci'][1] for v in q['family'][k].values()) for k in ('fixed_argmax_sensor', 'max_of_per_sensor_differences', 'per_sensor_difference')):.2f}).")
    ga = q["G4_with_repeat_captures"]
    A(f"\n**R2. Are the validation repeats in or out of G4?** The declaration says C_T2_ip: C1 minus R0 = {dec['q1']['diff']:+.3f} (n = {core['g4']['R0']['n']}). With C_R2_ip and C_R3_ip pooled (n = {ga['n']}): C1 {ga['C1']:.3f}, R0 {ga['R0']:.3f}, difference {ga['diff']:+.3f}. **Verdict unchanged** (pass, far from the +1.0 limit).")
    A(f"\n**R3. Which rows are T2 FIT rows?** Declared: A outside the 11 HOLD families plus B ({meta['fit_rows_T2_by_table']['T2/ip']} rows per sensor). If the HOLD items of the sealed plates were left in (against 0.2 and the HOLD rule): n = {vA['n']}, scores R0 {vA['score']['R0']:.3f}, C1 {vA['score']['C1']:.3f}, C2 {vA['score']['C2']:.3f}; "
      f"C1 minus R0 {vA['diff_family_C1_R0']['diff']:+.3f} [{vA['diff_family_C1_R0']['lo']:.3f}, {vA['diff_family_C1_R0']['hi']:.3f}] (family, K = 56). {'**Verdict unchanged**.' if vA['diff_family_C1_R0']['hi'] < 0 else '**Verdict changes**.'} (The committed stage excludes them, as the declaration says.)")
    A(f"\n**R4. Stratum intervals: draws over the stratum's own clusters or over the unit's?** The declaration (SIZE_POLICY 0.7: \"clusters resampled with replacement with all their rows, the same draws for every policy\") does not say. Committed: the unit's draws, stratum median on the resampled rows of the stratum, empty replicates left out "
      f"(up to {100 * vF['max_empty_replicate_share_unit_draws']:.1f} % of replicates in the strata I re-ran). Own-cluster reading on the {vF['interval_ends'] // 2} intervals (strata x arms x cluster types) of the C_T2_ip and FIT_T2_ip bands: {vF['ends_identical']} of {vF['interval_ends']} ends are identical (a stratum that holds every cluster of the unit gets the same draws under both readings), {vF['ends_differing_by_more_than_0.005']} differ by more than 0.005, largest difference {vF['max_abs_difference']:.2f} points. "
      "No condition of the decision uses a stratum interval, so **the verdict is unchanged**; the readings differ most where a stratum holds few clusters (families: 2 to 5).")
    A(f"\n**R5. The older plates and their HOLD-family item.** SIZE_POLICY 0.4 says HOLD concerns set A only; set D holds one peach (plate s901002). Committed: the D cells have 65 items. With all 66: " + "; ".join(f"{c}: R0 {v['66_rows']['R0']:.3f} (65: {v['65_rows']['R0']:.3f}), C1 {v['66_rows']['C1']:.3f} ({v['65_rows']['C1']:.3f})" for c, v in vD.items()) + ". Set D enters no condition: **verdict unchanged**.")
    A(f"\n**R6. Median of an even number of values.** numpy's median (mean of the two middle values) is used everywhere, as in the committed numbers. With the lower middle value instead: score difference {vB['score_diff_C1_R0']:+.3f}, G4 difference {vB['G4_diff']:+.3f}, condition 3 {vB['cond3_diff']}, condition 4 |signed| C1 / R0 {vB['cond4_abs_signed']}. **Verdict unchanged.**")
    A(f"\n**R7. Percentile method of the interval ends.** Linear (numpy default) is used. Upper end of condition 1, family: linear {vC['linear']['family'][1]:.3f}, lower {vC['lower']['family'][1]:.3f}, higher {vC['higher']['family'][1]:.3f}, nearest {vC['nearest']['family'][1]:.3f}; the share of replicates with a non-negative difference is {100 * vC['replicate_share_with_diff_ge_0_family']:.2f} % (family) and {100 * vC['replicate_share_with_diff_ge_0_scene']:.2f} % (scene). **Verdict unchanged.**")
    A(f"\n**R8. P4 fit objective.** Declared by reference (SIZE_POLICY 0.6): all FIT rows pooled, every capture and sensor: tau = {ac['P4_fit']['best']['tau']}, k = {ac['P4_fit']['best']['k']}. Fitted on the T2 FIT rows only: tau = {vE['best_tau_k'][0]}, k = {vE['best_tau_k'][1]}, validation median APE {vE['validation_median_ape']:.3f}. P4 is a read-out; no verdict depends on it.")
    A(f"\n**R9. Q4 \"roughly constant\".** No threshold is given. d (mm) in the three bands 10-20 / 20-40 / 40-80: " + "; ".join(f"{k}: {[round(x, 2) for x in v['d']]} (max/min {v['ratio_max_over_min']:.2f})" for k, v in dec["q4"].items()) +
      ". The committed flags (flat for the two CV cases, not for C2) are the same for any ratio threshold between 1.26 and 5.79; for ip/C2 d changes sign. Q4 is a read-out; no verdict depends on it.")
    A(f"\n**R10. Repeat read-out: which items.** Committed: items present in all three captures of the plates with three captures (366 items, 92 plates). Other sets (median of the largest |log ratio|, R0 / C2 / C1): " + "; ".join(
        f"{v}: n = {int(g[g.arm == 'R0'].n_items.iloc[0])}, {g[g.arm == 'R0'].median_spread_ln.iloc[0]:.4f} / {g[g.arm == 'C2'].median_spread_ln.iloc[0]:.4f} / {g[g.arm == 'C1'].median_spread_ln.iloc[0]:.4f}" for v, g in rv.groupby("variant")) +
      f". Committed reading, my numbers: R0 {rt.loc[rt.arm == 'R0', 'median_spread_ln'].iloc[0]:.4f}, C2 {rt.loc[rt.arm == 'C2', 'median_spread_ln'].iloc[0]:.4f}, C1 {rt.loc[rt.arm == 'C1', 'median_spread_ln'].iloc[0]:.4f}. No decision condition uses it.")
    A(f"\n**R11. Condition 3 band edge.** \">= 80 mL\" with the edge in the upper band, as declared; items at exactly 80 mL on the T2 FIT rows: {var['G_items_exactly_80_ml']}, so inclusive or exclusive makes no difference.")
    vH = var["H_condition4_margin"]
    A("\n**R12. Condition 4 is a point comparison; how thin is its margin?** Under lidar_v3b |signed median| is "
      f"{c4['v3b']['abs_c1']:.2f} (C1) against {c4['v3b']['abs_r0']:.2f} (R0), a margin of {c4['v3b']['abs_r0'] - c4['v3b']['abs_c1']:.2f} points; under iphone_v2 {c4['ip']['abs_c1']:.2f} against {c4['ip']['abs_r0']:.2f}. "
      f"Paired bootstrap of |signed median C1| minus |signed median R0| (same draws as the score): v3b family {vH['family']['v3b']['point']:+.2f} [{vH['family']['v3b']['ci'][0]:.2f}, {vH['family']['v3b']['ci'][1]:.2f}], condition 4 fails in {100 * vH['family']['v3b']['share_of_replicates_where_condition_4_fails']:.1f} % of family replicates; "
      f"v3b scene {vH['scene']['v3b']['point']:+.2f} [{vH['scene']['v3b']['ci'][0]:.2f}, {vH['scene']['v3b']['ci'][1]:.2f}], fails in {100 * vH['scene']['v3b']['share_of_replicates_where_condition_4_fails']:.1f} % of scene replicates; "
      f"ip family fails in {100 * vH['family']['ip']['share_of_replicates_where_condition_4_fails']:.1f} %, ip scene {100 * vH['scene']['ip']['share_of_replicates_where_condition_4_fails']:.1f} %. "
      "The verdict is the point verdict (unchanged); the declaration gives condition 4 no interval, and under lidar_v3b it is the thinnest of the four conditions: both arms over-estimate by about 9 %, so the condition mostly says that C1 is no more biased than R0 there.")
    pa = lambda df, a: float(df[(df.unit == 'A_T2_ip') & (df.group == 'all') & (df.arm == a)].median_ape.iloc[0])   # noqa: E731
    A(f"\n**R13. Per-plate totals: over the FIT items of the plate or over all its items?** The declaration says \"the scored items of the plate\"; with the HOLD rule the FIT cells use the FIT items (committed `plates.csv`, 270 plates, 695 items in A_T2_ip), "
      f"the HOLD stage also reports all items of the 285 sealed plates. Median plate total APE in A_T2_ip, R0 / C2 / C1: FIT items {pa(pl_fit, 'R0'):.2f} / {pa(pl_fit, 'C2'):.2f} / {pa(pl_fit, 'C1'):.2f}; all items {pa(pl_all, 'R0'):.2f} / {pa(pl_all, 'C2'):.2f} / {pa(pl_all, 'C1'):.2f}. "
      "No condition uses the plate totals: verdict unchanged; the plate-level error that reaches the calories depends on this choice by several points.")
    A("\n## 7. What this check did not do\n")
    A("* The two source CSV files (`ACD_items.csv`, `B_items.csv`) are not on my read list: `rows_slim.csv.gz` was taken as given (its extraction from the sources, the family / HOLD join of the older and train plates and the numeric columns, is unchecked here; the family names of set B and the lower-case names of set D were used as in the slim file, HOLD re-derived from them).")
    A("* The 868 table checks of the stage's `identity.json` against `results/sizepolicy/` (published tables) were not reproduced (those tables are not on my read list); the identity numbers quoted in the declaration text (validation, FIT by band, scores, the paired interval) and the 12 headline and 6 floor numbers of the committed identity record were reproduced.")
    A("* `TABLES.md`, `ADDENDUM.md`, `addendum_D.json`, `mutants.json` and the text of sections 1 to 4 and 6 of the document were not read. The two 100-seed files (`seeds_cond1_family.csv`, `seeds_cond1_scene.csv`) were reproduced by the `seeds` stage (section 4).")
    A("* This is arithmetic over existing rows with ground-truth masks: it does not test the rows themselves (the volume code that produced them), nor real data.\n")
    A("## 8. Bootstrap convention (no bootstrap function was read)\n")
    A("`numpy.random.default_rng(seed)`; one integer matrix `rng.integers(0, K, size=(B, K))` with B = 10 000 and K = the number of clusters of the unit (sorted by name; family seed 20261204, scene seed 20261205); row b of the matrix gives the K clusters drawn in replicate b; every arm, both sensor tables and every statistic of a unit use the same draws; "
      "the replicate median is the plain median of the concatenated rows of the drawn clusters (computed from integer multiplicities, exactly numpy's median incl. the mean of the two middle values for an even count); score of a replicate = larger of the two sensors' medians; paired differences formed per replicate; "
      "interval = numpy percentile (linear) 2.5 / 97.5 of the replicates; a stratum or sub-group uses the draws of its unit (R4) and leaves out replicates in which it is empty. Convention fixed on the declaration's published P1 minus P0 interval (-4.20 [-5.74, -2.20]) before any C1 number: reproduced as -4.198 [-5.7366, -2.2007]. I did not read the size-policy bootstrap function.")
    (out / "report.md").write_text("\n".join(L) + "\n")
    summary = {"generated": rep["generated"], "verdict": "reproduced" if tot_c == tot_a else "not fully reproduced", "total_compared": tot_c, "total_agree": tot_a, "total_disagree": tot_c - tot_a,
               "per_file": {r["file"]: {"compared": r["compared"], "agree": r["agree"], "disagree": r.get("n_disagree", 0), "rows_only_committed": r.get("n_rows_only_theirs"), "rows_only_mine": r.get("n_rows_only_mine"),
                                        "max_abs_dev": r["max_abs_dev"]} for r in rep["files"]},
               "disagreements": [dict(file=r["file"], **d_) for r in rep["files"] for d_ in r["disagreements"]],
               "first_run_disagreements": None if first is None else first["total_disagree"],
               "decision": {"carries_over": dec["carries_over"], "conditions": {"1": dec["cond1"]["pass"], "2": dec["cond2"]["pass"], "3": dec["cond3"]["pass"], "4": dec["cond4"]["pass"]},
                            "score": sc, "cond1_family": d1, "cond1_scene": d1s, "G4_diff": dec["q1"]["diff"]},
               "read_bootstrap_function": False, "draw_convention": "default_rng(seed).integers(0,K,size=(B,K)), K = unit's clusters sorted; percentile linear; strata use the unit's draws",
               "readings": var, "alternative_readings_decision": dec["alternative_readings"]}
    (out / "report.json").write_text(json.dumps(summary, indent=1, default=str))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["compute", "seeds", "compare"])
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--B", type=int, default=10000)
    a = ap.parse_args(argv)
    out = Path(a.out)
    if a.stage == "compute":
        compute(out, a.B)
    elif a.stage == "seeds":
        print(seeds(out, a.B))
    else:
        compare_stage(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
