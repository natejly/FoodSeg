#!/usr/bin/env python3
"""Independent re-derivation of "full plates, stage 3: the layer" (docs/FULL_PLATES.md sections 7 to 8, 12).

Written by the independent checker WITHOUT reading pipeline/eval/fullplates_layer.py, its tests, the stage-3 mutant harness or
STATUS_stage3.md, and WITHOUT importing eval.size_policy, eval.size_policy_study or eval.fullplates_blend (an import hook below refuses
them, and a self-check after every stage fails if one of them is in sys.modules).  Only numpy and pandas are used.

Inputs of the compute / seeds stages (nothing else is read): results/fullplates/stage3/rows_slim3.csv.gz (read with
float_precision="round_trip") and results/fullplates/stage3/real_cells3.csv.  The compare stage, run afterwards, reads the committed
result files of stage 3 AS DATA.

    python pipeline/tools/fullplates_indep3.py compute [--out DIR] [--B 10000] [--part core|tables|hold|real|variants|all]
    python pipeline/tools/fullplates_indep3.py seeds   [--out DIR] [--nseeds 100]
    python pipeline/tools/fullplates_indep3.py compare [--out DIR]

Conventions (every one is from the declaration, sections 7.3 to 7.5, 7.9, 7.10 and 8.3, or from the stage-1 check that confirmed the
bootstrap convention; where the declaration is silent the choice is named in report.md):
  APE = 100 |V/Vt - 1|, signed = 100 (V/Vt - 1); median = numpy median (mean of the two middle values for an even count).
  layer(V, t) = max(V - t A / 10, 0.2 V) (t mm, A cm^2, V mL), shell(V, t) = max(V - t S / 10, 0.2 V); F(v) = max(v, 1 mL) inside blends.
  Folds: leave one FIT family out; fit rows = all FIT rows except that family and every scene (map from ALL rows) holding an item of it.
  Grid fit: the grid point with the smallest median APE over the fit rows of the fold; ties (1e-9) to the earlier grid point.
  Bootstrap: default_rng(seed).integers(0, K, size=(B, K)) over the sorted clusters, B = 10000, family seed 20261204, scene seed 20261205,
  the same draws for every arm and both tables; replicate score = larger of the two sensors' medians; paired differences per
  replicate; interval = numpy percentile (linear) 2.5 / 97.5; a stratum uses the draws of its unit and drops empty replicates.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.abc
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

# ------------------------------------------------------------------------------------------------ independence: forbidden modules
FORBIDDEN_LAST = ("fullplates_layer", "size_policy", "size_policy_study", "fullplates_blend", "test_fullplates_layer",
                  "fullplates_layer_mutants")


class _Block(importlib.abc.MetaPathFinder):
    """Refuses every import whose last dotted component is one of the forbidden modules."""

    def find_spec(self, fullname, path=None, target=None):
        if fullname.split(".")[-1] in FORBIDDEN_LAST:
            raise ImportError(f"independence rule: import of {fullname} is forbidden for the checker")
        return None


if not any(isinstance(f, _Block) for f in sys.meta_path):
    sys.meta_path.insert(0, _Block())


def self_check_independence() -> dict:
    """Fails (raises) if a forbidden module is loaded or if this file's own source imports one."""
    loaded = [m for m in sys.modules if m.split(".")[-1] in FORBIDDEN_LAST]
    src = Path(__file__).read_text()
    imported = []
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, ast.Import):
            imported += [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            imported.append((node.module or "") + "".join("." + a.name for a in node.names))
    bad_src = [m for m in imported if any(part in FORBIDDEN_LAST for part in m.replace(" ", "").split("."))]
    if loaded or bad_src:
        raise RuntimeError(f"independence self-check FAILED: loaded={loaded} imported_in_source={bad_src}")
    return {"forbidden_modules_loaded": loaded, "forbidden_imports_in_source": bad_src, "ok": True,
            "imports_in_source": sorted(set(imported))}


ROOT = Path(__file__).resolve().parents[2]
ROWS = ROOT / "results/fullplates/stage3/rows_slim3.csv.gz"
REAL = ROOT / "results/fullplates/stage3/real_cells3.csv"
STAGE3 = ROOT / "results/fullplates/stage3"
DEFAULT_OUT = ROOT / "results/fullplates/indep_stage3"

SEED_FAM, SEED_SCN = 20261204, 20261205
OTHER_SEEDS = list(range(20270001, 20270101))
TOL = 1e-9
EDGES = [10.0, 20.0, 40.0, 80.0]
BAND_LAB = ["<10", "10-20", "20-40", "40-80", ">=80"]
TABLES = {"T2/ip": ("T2", "ip"), "T2/v3b": ("T2", "v3b")}
SENSOR_OF = {"T2/ip": "ip", "T2/v3b": "v3b"}

# SIZE_POLICY.md 0.4: the 11 HOLD family units
HOLD_FAMILIES = ["Edamame", "Cereal bars+Nutrition bars", "French_Fry", "Biscuits", "Sushi", "Brownies", "Peach",
                 "Green_Bean+Green_beans", "Pork_Chop", "Asparagus", "Burrito"]

# ---------------------------------------------------------------------------------------------------------------- candidates
T1 = [0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0]
K2 = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6]
G3 = [0.0, 0.05, 0.10, 0.15, 0.20, 0.25]
W3 = [0.25, 0.5, 0.75]
T5 = [1.0, 2.0, 3.0]
G5 = [0.0, 0.10, 0.20]
T6 = [0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0]
K7 = [0.025, 0.05, 0.1, 0.15, 0.2, 0.3]

PARAM_NAMES = {"L1": ("t",), "L2": ("k",), "L3": ("t", "g"), "L4": ("t", "w"), "L5": ("t", "tp", "g", "w"),
               "L6": ("t",), "L7": ("k",), "L8": ("t", "w")}
GRIDS = {
    "L1": [(t,) for t in T1],
    "L2": [(k,) for k in K2],
    "L3": [(t, g) for t in [0.0] + T1 for g in G3],
    "L4": [(t, w) for t in T1 for w in W3],
    "L5": [(t, tp, g, w) for t in T5 for tp in T5 for g in G5 for w in W3],
    "L6": [(t,) for t in T6],
    "L7": [(k,) for k in K7],
    "L8": [(t, w) for t in T6 for w in W3],
}
LIST_ORDER = ["L1", "L2", "L6", "L7", "L3", "L4", "L8", "L5"]          # 7.9
NFIT = {c: len(PARAM_NAMES[c]) for c in LIST_ORDER}
CANDS = LIST_ORDER
REFS = ["R0", "C2", "C1", "P2"]
ARMS = ["R0", "C2", "C1", "P2"] + ["L1", "L2", "L3", "L4", "L5", "L6", "L7", "L8"]
ARMS_D = ARMS + ["CV"]                                                      # CV only for the thickness read-outs
CELLS = ["A_T0_ip", "A_T2_ip", "A_T2_v3b", "B_T0_ip", "B_T2_ip", "B_T0_v3b", "B_T2_v3b", "C_T2_ip", "C_R2_ip", "C_R3_ip",
         "D_T0_ip", "D_T2_ip"]


def F(v):
    return np.maximum(np.asarray(v, float), 1.0)


BASE_GRIDS = {k: list(v) for k, v in GRIDS.items()}


def set_grid_order(mode: str) -> None:
    """'declared': first listed parameter outermost, each ascending; 'reversed': first listed parameter innermost (an alternative)."""
    for k, v in BASE_GRIDS.items():
        GRIDS[k] = list(v) if mode == "declared" else sorted(v, key=lambda q: q[::-1])


class options:
    """Context manager that sets alternative readings (OPT keys) for the duration of a run and restores the declared ones."""

    def __init__(self, **kw):
        self.kw, self.old = kw, {}

    def __enter__(self):
        self.old = dict(OPT)
        OPT.update(self.kw)
        set_grid_order(OPT["grid_order"])

    def __exit__(self, *a):
        OPT.clear()
        OPT.update(self.old)
        set_grid_order(OPT["grid_order"])


def layer(v, t, a):
    """layer(V, t) = max(V - t A / 10, 0.2 V); t in mm, A in cm^2, V in mL (7.3)."""
    v = np.asarray(v, float)
    return np.maximum(v - t * a / 10.0, 0.2 * v)


def logblend(va, vb, w):
    """exp(w log F(va) + (1 - w) log F(vb)): the blend of C1 and of L4, L5, L8 (w is the weight of the FIRST argument)."""
    return np.exp(w * np.log(F(va)) + (1.0 - w) * np.log(F(vb)))


OPT = {"g_first": False, "median": "mean", "grid_order": "declared", "floor_on_blend": False}   # alternative readings (see report); the declared reading is the default


def cand_volume(name: str, p: tuple, vc, vp, area, shell_area, sigma):
    """Output of candidate `name` at the grid point `p` for arrays of rows (7.3 and 7.9)."""
    if name == "L1":
        return layer(vc, p[0], area)
    if name == "L2":
        return layer(vc, p[0] * sigma, area)
    if name == "L3":
        t, g = p
        if OPT["g_first"]:
            return layer((1.0 + g) * np.asarray(vp, float), t, area)
        return (1.0 + g) * layer(vp, t, area)
    if name == "L4":
        t, w = p
        if OPT["floor_on_blend"]:      # alternative: the 0.2 floor is taken on the blended output, not inside the layer of the carve term
            v = logblend(vp, np.asarray(vc, float) - t * area / 10.0, w)
            return np.maximum(v, 0.2 * logblend(vp, vc, w))
        return logblend(vp, layer(vc, t, area), w)
    if name == "L5":
        t, tp, g, w = p
        if OPT["floor_on_blend"]:
            v = logblend((1.0 + g) * (np.asarray(vp, float) - tp * area / 10.0), np.asarray(vc, float) - t * area / 10.0, w)
            return np.maximum(v, 0.2 * logblend((1.0 + g) * np.asarray(vp, float), vc, w))
        if OPT["g_first"]:
            return logblend(layer((1.0 + g) * np.asarray(vp, float), tp, area), layer(vc, t, area), w)
        return logblend((1.0 + g) * layer(vp, tp, area), layer(vc, t, area), w)
    if name == "L6":
        return layer(vc, p[0], shell_area)
    if name == "L7":
        return layer(vc, p[0] * sigma, shell_area)
    if name == "L8":
        t, w = p
        if OPT["floor_on_blend"]:
            v = logblend(vp, np.asarray(vc, float) - t * shell_area / 10.0, w)
            return np.maximum(v, 0.2 * logblend(vp, vc, w))
        return logblend(vp, layer(vc, t, shell_area), w)
    raise KeyError(name)


# ---------------------------------------------------------------------------------------------------------------------- rows
def norm(s) -> str:
    return str(s).lower().replace("_", " ").strip()


def load_rows() -> pd.DataFrame:
    d = pd.read_csv(ROWS, float_precision="round_trip")
    d["Vt"] = d["true_vol_ml"].astype(float)
    return d


def derive_roles(d: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """FIT = set A outside the HOLD families + set B; HOLD = the HOLD-family items of set A; VAL = set C; OLD = set D (its one
    HOLD-family item kept apart).  The HOLD flag of the file is cross-checked against the 11 family names of SIZE_POLICY 0.4."""
    d = d.copy()
    by_family = d["family"].isin(HOLD_FAMILIES)
    comps = {norm(c) for f in HOLD_FAMILIES for c in f.split("+")}
    by_cat = d["category"].map(norm).isin(comps)
    d["hold_mine"] = by_family | by_cat
    info = {"hold_by_family_name": int(by_family.sum()), "hold_by_category_component": int(by_cat.sum()),
            "hold_union": int(d["hold_mine"].sum()), "flag_disagrees_with_mine": int((d["hold"].astype(bool) != d["hold_mine"]).sum())}
    role = np.where(d["set"].eq("A") & ~d["hold_mine"], "FIT", np.where(d["set"].eq("A"), "HOLD", np.where(
        d["set"].eq("B"), "FIT", np.where(d["set"].eq("C"), "VAL", np.where(d["set"].eq("D") & d["hold_mine"], "OLDHOLD",
                                                                              np.where(d["set"].eq("D"), "OLD", "?"))))))
    d["role"] = role
    info["roles"] = {k: int(v) for k, v in pd.Series(role).value_counts().items()}
    return d, info


# ------------------------------------------------------------------------------------------------------------------------ folds
def build_folds(d: pd.DataFrame, rule: str = "family+scenes") -> tuple[list, dict]:
    """The folds of the leave-one-family-out over the FIT rows.  Returns (families sorted, {family: (train_mask, test_mask)}) with
    masks over the FIT rows in file order.  rule 'family+scenes' is the declared one (scene map from ALL rows); 'family' only leaves
    the family out (an alternative reading, used for a variant)."""
    fit = d[d.role == "FIT"]
    fams = sorted(fit["family"].unique())
    fam_scenes = d.groupby("family")["scene"].agg(lambda s: set(s))
    out = {}
    for f in fams:
        test = (fit["family"] == f).to_numpy()
        if rule == "family+scenes":
            excl = fam_scenes[f]
            train = (~test) & (~fit["scene"].isin(excl).to_numpy())
        else:
            train = ~test
        out[f] = (train, test)
    return fams, out


def fold_table(fams, folds) -> pd.DataFrame:
    return pd.DataFrame([{"family": f, "n_train": int(folds[f][0].sum()), "n_test": int(folds[f][1].sum())} for f in fams])


# --------------------------------------------------------------------------------------------------------------------- fitting
def col_median(x: np.ndarray, mode: str | None = None) -> np.ndarray:
    """Median over axis 0.  mode 'mean' = numpy (mean of the two middle values), 'low' = the lower middle value."""
    mode = mode or OPT["median"]
    if mode == "mean":
        return np.median(x, axis=0)
    s = np.sort(x, axis=0)
    return s[(x.shape[0] - 1) // 2]


def med(x, axis=None):
    """The median of the declaration (numpy: mean of the two middle values); OPT['median'] == 'low' gives the lower middle value."""
    x = np.asarray(x, float)
    if OPT["median"] == "mean":
        return np.median(x, axis=axis)
    s_ = np.sort(x, axis=axis)
    n_ = x.size if axis is None else x.shape[axis]
    return s_.reshape(-1)[(n_ - 1) // 2] if axis is None else np.take(s_, (n_ - 1) // 2, axis=axis)


def choose(mv: np.ndarray, rule: str = "global", tol: float = TOL) -> int:
    """Index of the grid point taken: 'global' = the earliest point within tol of the minimum; 'sequential' = walk the grid and
    replace the current best only if the new point is better by more than tol; 'strict' = the first exact minimum."""
    if rule == "global":
        return int(np.argmax(mv <= mv.min() + tol))
    if rule == "strict":
        return int(np.argmin(mv))
    best = 0
    for i in range(1, len(mv)):
        if mv[i] < mv[best] - tol:
            best = i
    return best


def ape_of(v, vt):
    return 100.0 * np.abs(np.asarray(v, float) / np.asarray(vt, float) - 1.0)


def grid_matrix(name: str, arrs: dict, floor_out: bool = False) -> np.ndarray:
    cols = []
    for p in GRIDS[name]:
        v = cand_volume(name, p, arrs["vc"], arrs["vp"], arrs["area"], arrs["S"], arrs["sigma"])
        cols.append(np.maximum(v, 1.0) if floor_out else v)
    return np.column_stack(cols)


def fit_candidate(name: str, arrs_fit: dict, vt_fit, folds: dict, fams: list, rule="global", mode=None, floor_out=False, pool=None):
    """Grid fit per fold and on all FIT rows.  Returns dict with per-fold index, OOF volumes (aligned with the FIT rows), all-rows
    index and the median APE of every grid point of the all-rows fit."""
    Vg = grid_matrix(name, arrs_fit, floor_out)
    APE = ape_of(Vg, np.asarray(vt_fit)[:, None])
    n = len(vt_fit)
    oof = np.full(n, np.nan)
    fold_idx, fold_obj, fold_med = {}, {}, {}
    allp = np.ones(n, bool) if pool is None else pool
    for f in fams:
        train, test = folds[f]
        mv = col_median(APE[train & allp], mode)
        i = choose(mv, rule)
        fold_idx[f], fold_obj[f], fold_med[f] = i, float(mv[i]), mv
        oof[test] = Vg[test, i]
    med_all = col_median(APE[allp], mode)
    i_all = choose(med_all, rule)
    return {"oof": oof, "fold_idx": fold_idx, "fold_obj": fold_obj, "fold_med": fold_med, "all_idx": i_all, "all_obj": float(med_all[i_all]),
            "all_med": med_all, "Vg_fit": Vg}


def fit_p2(vs_fit, vt_fit, folds, fams, mode=None, outer_floor=True, pool=None):
    mode = mode or OPT["median"]
    """P2 = F(Vs) exp(b), b = median over the fit rows of log(Vt / F(Vs)) (SIZE_POLICY 0.5, 0.6)."""
    vs_fit, vt_fit = np.asarray(vs_fit, float), np.asarray(vt_fit, float)
    lr = np.log(vt_fit / F(vs_fit))
    oof = np.full(len(vt_fit), np.nan)
    fold_b, fold_obj = {}, {}
    allp = np.ones(len(lr), bool) if pool is None else pool
    for f in fams:
        train, test = folds[f]
        tr = train & allp
        b = float(np.median(lr[tr])) if mode == "mean" else float(np.sort(lr[tr])[(tr.sum() - 1) // 2])
        fold_b[f] = b
        fold_obj[f] = float(med(ape_of(F(vs_fit[tr]) * np.exp(b), vt_fit[tr])))
        oof[test] = F(vs_fit[test]) * np.exp(b)
    la = lr[allp]
    b_all = float(np.median(la)) if mode == "mean" else float(np.sort(la)[(len(la) - 1) // 2])
    if outer_floor:
        oof = F(oof)
    return {"oof": oof, "fold_b": fold_b, "fold_obj": fold_obj, "b_all": b_all,
            "all_obj": float(med(ape_of(F(vs_fit[allp]) * np.exp(b_all), vt_fit[allp])))}


def p4_fit_all(vp, vc, vt):
    """P4 of SIZE_POLICY 0.5 (identity-gate partner only): w = 1 / (1 + (s / tau)^k), s = Vc, tau in {10,15,20,30,40,60,80}, k in {1,2,4,8}."""
    best, rows = None, []
    for tau in (10, 15, 20, 30, 40, 60, 80):
        for k in (1, 2, 4, 8):
            w = 1.0 / (1.0 + (np.asarray(vc, float) / tau) ** k)
            v = np.exp(w * np.log(F(vp)) + (1.0 - w) * np.log(F(vc)))
            m = float(np.median(ape_of(v, vt)))
            rows.append((tau, k, m))
            if best is None or m < best[2] - TOL:
                best = (tau, k, m)
    return best, rows


# ------------------------------------------------------------------------------------------------------------------- metrics
def band_of(vt) -> np.ndarray:
    return np.digitize(np.asarray(vt, float), EDGES, right=False)        # an edge value goes to the upper band


def stat_block(ape, sg) -> dict:
    ape, sg = np.asarray(ape, float), np.asarray(sg, float)
    if len(ape) == 0:
        return {"n": 0}
    return {"n": int(len(ape)), "median_ape": float(np.median(ape)), "median_signed": float(np.median(sg)),
            "mean_ape": float(ape.mean()), "mean_signed": float(sg.mean()), "p90_ape": float(np.percentile(ape, 90)),
            "share_ape_le_10": float((ape <= 10.0).mean())}


# ----------------------------------------------------------------------------------------------------------------- bootstrap
def wmedian(vals_sorted: np.ndarray, cl_sorted: np.ndarray, counts: np.ndarray) -> np.ndarray:
    """Median of the rows resampled with the cluster multiplicities `counts` (b, K): numpy's median of the concatenated rows."""
    W = counts[:, cl_sorted]
    cw = np.cumsum(W, axis=1, dtype=np.int64)
    tot = cw[:, -1]
    p1 = (tot + 1) // 2
    p2 = tot // 2 + 1
    n = len(vals_sorted)
    i1 = np.minimum((cw < p1[:, None]).sum(axis=1), n - 1)
    i2 = np.minimum((cw < p2[:, None]).sum(axis=1), n - 1)
    out = 0.5 * (vals_sorted[i1] + vals_sorted[i2]) if OPT["median"] == "mean" else vals_sorted[i1].astype(float)
    out[tot == 0] = np.nan
    return out


def draws(seed: int, K: int, B: int) -> np.ndarray:
    return np.random.default_rng(seed).integers(0, K, size=(B, K))


def boot_medians(tabs: dict, ckey: str, order: list, columns: list, seed: int, B: int, chunk: int = 1000) -> dict:
    """Replicate medians of every column of every table; one set of draws (over `order`) for all of them."""
    K = len(order)
    pos = {c: i for i, c in enumerate(order)}
    idx = draws(seed, K, B)
    prep = {}
    for tname, df in tabs.items():
        ci = df[ckey].map(pos).to_numpy().astype(np.int64)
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


def cluster_order(tabs: dict, ckey: str) -> list:
    return sorted(set().union(*[set(df[ckey]) for df in tabs.values()]))


def seed_of(ckey: str) -> int:
    return SEED_FAM if ckey == "family" else SEED_SCN


# ================================================================================================================ core compute
def arrays_of(g: pd.DataFrame) -> dict:
    return {"vc": g["dual_v_carve"].to_numpy(float), "vp": g["dual_v_plane"].to_numpy(float),
            "area": g["f_footprint_cm2"].to_numpy(float), "S": g["dual_interface_cm2"].to_numpy(float),
            "sigma": g["dual_sigma_mm"].to_numpy(float)}


def fit_everything(d: pd.DataFrame, fold_rule="family+scenes", tie_rule="global", mode=None, floor_out=False,
                   p2_outer_floor=True, cands=CANDS, pool_t2=False) -> dict:
    """All grid fits (45 folds and the all-rows fit) for the eight candidates and P2."""
    fit = d[d.role == "FIT"]
    fams, folds = build_folds(d, fold_rule)
    arrs = arrays_of(fit)
    vt = fit["Vt"].to_numpy(float)
    pool = (fit["capture"] == "T2").to_numpy() if pool_t2 else None
    res = {c: fit_candidate(c, arrs, vt, folds, fams, tie_rule, mode, floor_out, pool) for c in cands}
    p2 = fit_p2(fit["dual_v_stock"].to_numpy(float), vt, folds, fams, mode, p2_outer_floor, pool)
    return {"fams": fams, "folds": folds, "res": res, "p2": p2}


def master_table(d: pd.DataFrame, fe: dict, floor_out=False, p2_outer_floor=True) -> pd.DataFrame:
    """Every row with the volume of every arm: V_<arm> = out-of-fold for FIT rows and the all-rows fit for the others; Vin_<arm> =
    the all-rows fit for every row (the 'all-rows numbers').  APE and signed error columns follow."""
    M = d.copy()
    fit_mask = (d.role == "FIT").to_numpy()
    vs, vc, vp = (d[c].to_numpy(float) for c in ("dual_v_stock", "dual_v_carve", "dual_v_plane"))
    ref = {"R0": vs, "C2": vp, "CV": vc, "C1": logblend(vp, vc, 0.75)}
    vol_in, vol = {}, {}
    for a, v in ref.items():
        vol_in[a], vol[a] = v, v
    b_all = fe["p2"]["b_all"]
    p2_in = F(vs) * np.exp(b_all)
    if p2_outer_floor:
        p2_in = F(p2_in)
    p2v = p2_in.copy()
    p2v[fit_mask] = fe["p2"]["oof"]
    vol_in["P2"], vol["P2"] = p2_in, p2v
    arr = arrays_of(d)
    for c, r in fe["res"].items():
        p = GRIDS[c][r["all_idx"]]
        v_in = cand_volume(c, p, arr["vc"], arr["vp"], arr["area"], arr["S"], arr["sigma"])
        if floor_out:
            v_in = np.maximum(v_in, 1.0)
        v = v_in.copy()
        v[fit_mask] = r["oof"]
        vol_in[c], vol[c] = v_in, v
    vt = d["Vt"].to_numpy(float)
    new = {}
    for a in vol:
        new["V_" + a], new["Vin_" + a] = vol[a], vol_in[a]
        new["ape_" + a], new["sg_" + a] = 100.0 * np.abs(vol[a] / vt - 1.0), 100.0 * (vol[a] / vt - 1.0)
        new["apein_" + a], new["sgin_" + a] = 100.0 * np.abs(vol_in[a] / vt - 1.0), 100.0 * (vol_in[a] / vt - 1.0)
    M = pd.concat([M, pd.DataFrame(new, index=M.index)], axis=1)
    return M


def t2_tables(M: pd.DataFrame, role: str = "FIT", captures: tuple = ("T2",)) -> dict:
    return {t: M[(M.role == role) & (M.capture.isin(captures)) & (M.sensor == s)].copy() for t, (c, s) in TABLES.items()}


def medians_block(tabs: dict, arms=ARMS) -> dict:
    """Per arm: median APE per table, score = larger of the two; signed medians."""
    out = {"table_median": {}, "signed_median": {}, "score": {}, "binding": {}}
    for a in arms:
        m = {t: float(med(df["ape_" + a])) for t, df in tabs.items()}
        out["table_median"][a] = m
        out["signed_median"][a] = {t: float(med(df["sg_" + a])) for t, df in tabs.items()}
        out["score"][a] = max(m.values())
        out["binding"][a] = max(m, key=m.get)
    return out


def band_medians(tabs: dict, arms=ARMS) -> dict:
    out = {}
    for t, df in tabs.items():
        b = band_of(df["Vt"])
        for k, lab in enumerate(BAND_LAB):
            sub = df[b == k]
            for a in arms:
                out[(t, lab, a)] = {"n": int(len(sub)), "median_ape": float(med(sub["ape_" + a])) if len(sub) else float("nan"),
                                    "median_signed": float(med(sub["sg_" + a])) if len(sub) else float("nan")}
    return out


def score_replicates(tabs: dict, arms: list, B: int, seeds=None) -> dict:
    """Replicate scores (larger of the two tables' replicate medians) of every arm, family and scene clusters (K over the sorted
    union of the tables' clusters), the same draws for every arm.  Returns {ckey: {arm: (B,) array}} and the replicate medians."""
    seeds = seeds or {"family": SEED_FAM, "scene": SEED_SCN}
    cols = ["ape_" + a for a in arms]
    rep = {}
    for ckey, seed in seeds.items():
        order = cluster_order(tabs, ckey)
        med = boot_medians(tabs, ckey, order, cols, seed, B)
        rep[ckey] = {"K": len(order), "seed": seed, "score": {a: np.maximum.reduce([med[(t, "ape_" + a)] for t in tabs]) for a in arms},
                     "med": {(t, a): med[(t, "ape_" + a)] for t in tabs for a in arms}}
    return rep


def pair_ci(rep: dict, ckey: str, x: str, y: str) -> dict:
    s = rep[ckey]["score"]
    diff = s[x] - s[y]
    lo, hi = ci95(diff)
    return {"lo": lo, "hi": hi, "p95": float(np.nanpercentile(diff, 95)), "n_nan": int(np.isnan(diff).sum()),
            "share_ge0": float((diff >= 0).mean()), "share_gt0": float((diff > 0).mean())}


def le(a: float, b: float, tol: float = TOL) -> bool:
    """a <= b with the tolerance of the declaration (7.10 item 2: inclusive, 1e-9)."""
    return a <= b + tol


# -------------------------------------------------------------------------------------------------------------- guards and chain
def guards_for(cand: str, M: pd.DataFrame, tabs: dict, variants: dict | None = None) -> dict:
    """The four guards of 7.5 with their numbers (variants: alternative readings, see report)."""
    v = variants or {}
    g = {}
    # guard 1: items of 80 mL and above, T2 FIT rows, out of fold: median APE not worse than R0's by more than 1.0 point
    g1 = {}
    for t, df in tabs.items():
        big = df[df["Vt"] >= 80.0]
        mc, m0 = float(med(big["ape_" + cand])), float(med(big["ape_R0"]))
        g1[t] = {"n": int(len(big)), "cand": mc, "R0": m0, "diff": mc - m0, "pass": le(mc - m0, 1.0)}
    g["g1"] = {"by_table": g1, "pass": all(x["pass"] for x in g1.values())}
    # guard 2: validation plates C_T2_ip, parameters fitted on all FIT rows: not worse than C1's by more than 1.0 point
    val = M[M.celltag == "C_T2_ip"] if not v.get("val_all_captures") else M[M.role == "VAL"]
    ref2 = v.get("g2_ref", "C1")
    mc, m1 = float(med(val["apein_" + cand])), float(med(val["apein_" + ref2]))
    g["g2"] = {"n": int(len(val)), "cand": mc, "C1": m1, "ref": ref2, "diff": mc - m1, "pass": le(mc - m1, 1.0)}
    # guard 3: |signed median| on the T2 FIT rows not larger than C2's under either sensor model
    g3 = {}
    for t, df in tabs.items():
        sc, s2 = float(med(df["sg_" + cand])), float(med(df["sg_C2"]))
        g3[t] = {"n": int(len(df)), "cand": sc, "C2": s2, "abs_cand": abs(sc), "abs_C2": abs(s2), "pass": le(abs(sc), abs(s2))}
    g["g3"] = {"by_table": g3, "pass": all(x["pass"] for x in g3.values())}
    # guard 4: small items: below 10 mL and 10 to 20 mL, T2 FIT rows, median APE lower than C2's (strict) under both sensor models
    g4 = {}
    for t, df in tabs.items():
        b = band_of(df["Vt"])
        for k, lab in ((0, "<10"), (1, "10-20")):
            sub = df[b == k]
            mc, m2 = float(med(sub["ape_" + cand])), float(med(sub["ape_C2"]))
            g4[f"{t}|{lab}"] = {"n": int(len(sub)), "cand": mc, "C2": m2, "diff": mc - m2, "pass": mc < m2 - TOL * 0 and (mc - m2) < 0}
    g["g4"] = {"by_cell": g4, "pass": all(x["pass"] for x in g4.values())}
    g["pass_all"] = all(g[k]["pass"] for k in ("g1", "g2", "g3", "g4"))
    return g


def selection_chain(scores: dict, evaluate, window: float = 0.5, inclusive: bool = True, reform: bool = True,
                    max_examined: int = 3, order=LIST_ORDER, nfit=NFIT, tol: float = TOL) -> dict:
    """7.5 and 7.10 item 1.  `evaluate(c)` -> {'success': bool, 'guards_pass': bool, ...}.  Window: candidates within `window` points of the
    best score of the REMAINING candidates (reform=True) or of the original best (reform=False)."""
    remaining = [c for c in order]
    steps = []
    best0 = min(scores[c] for c in order)
    passed = None
    for step in range(max_examined):
        if not remaining:
            break
        best = min(scores[c] for c in remaining) if reform else best0
        if inclusive:
            win = [c for c in remaining if scores[c] <= best + window + tol]
        else:
            win = [c for c in remaining if scores[c] < best + window - tol] or [min(remaining, key=lambda c: scores[c])]
        if not win:                                                        # not re-formed and window used up: fall back to the best remaining
            win = [min(remaining, key=lambda c: (scores[c], order.index(c)))]
        pick = min(win, key=lambda c: (nfit[c], order.index(c)))
        ev = evaluate(pick)
        steps.append({"step": step + 1, "best_remaining": best, "window": win, "picked": pick, "score": scores[pick], **ev})
        if ev["success"] and ev["guards_pass"]:
            passed = pick
            break
        remaining.remove(pick)
    return {"steps": steps, "passed": passed, "examined": [s["picked"] for s in steps]}


# ------------------------------------------------------------------------------------------------------------------ json helpers
def jdefault(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, tuple):
        return list(o)
    raise TypeError(type(o))


def jdump(obj, path: Path) -> None:
    Path(path).write_text(json.dumps(obj, indent=1, default=jdefault, sort_keys=False))


def sha16(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


def say(msg: str) -> None:
    print(time.strftime("%H:%M:%S"), msg, flush=True)


# ------------------------------------------------------------------------------------------------------------ the decision chain
def run_chain(d: pd.DataFrame, B: int, fe: dict | None = None, M: pd.DataFrame | None = None, window: float = 0.5, inclusive: bool = True,
              reform: bool = True, guard_variants: dict | None = None, success_ckey: str = "family", floor_out: bool = False,
              p2_outer_floor: bool = True, rep: dict | None = None, captures: tuple = ("T2",), success_rule: str = "declared",
              max_examined: int = 3, **fit_kw) -> dict:
    """Fit, score, select, test success and guards, for one reading of the declaration.  Returns every number of the chain.
    success_rule: 'declared' = family-clustered interval upper end below 0 against C2 and P2 (success_ckey picks the cluster type);
    'point' = the point difference below 0; 'onesided' = the 95th percentile of the replicate differences below 0."""
    fe = fe or fit_everything(d, floor_out=floor_out, p2_outer_floor=p2_outer_floor, **fit_kw)
    M = M if M is not None else master_table(d, fe, floor_out=floor_out, p2_outer_floor=p2_outer_floor)
    tabs = t2_tables(M, "FIT", captures)
    mb = medians_block(tabs)
    scores = {c: mb["score"][c] for c in CANDS}
    if rep is None:
        rep = score_replicates(tabs, ARMS, B)
    cache = {}

    def evaluate(c):
        if c not in cache:
            ci = {}
            for ck in ("family", "scene"):
                ci[ck] = {"C2": pair_ci(rep, ck, c, "C2"), "P2": pair_ci(rep, ck, c, "P2")}
            dC2, dP2 = mb["score"][c] - mb["score"]["C2"], mb["score"][c] - mb["score"]["P2"]
            sck = success_ckey
            if success_rule == "point":
                succ = (dC2 < 0) and (dP2 < 0)
            elif success_rule == "onesided":
                succ = (ci[sck]["C2"]["p95"] < 0) and (ci[sck]["P2"]["p95"] < 0)
            else:
                succ = (ci[sck]["C2"]["hi"] < 0) and (ci[sck]["P2"]["hi"] < 0)
            g = guards_for(c, M, tabs, guard_variants)
            cache[c] = {"success": bool(succ), "guards_pass": bool(g["pass_all"]), "diff_C2": dC2, "diff_P2": dP2, "ci": ci, "guards": g}
        return cache[c]

    chain = selection_chain(scores, evaluate, window=window, inclusive=inclusive, reform=reform, max_examined=max_examined)
    return {"fe": fe, "M": M, "tabs": tabs, "mb": mb, "scores": scores, "rep": rep, "chain": chain, "evaluate": evaluate}


def final_sentence(chain: dict) -> str:
    ex = chain["examined"]
    if chain["passed"]:
        return f"layer arm L* = {chain['passed']} passes success and all four guards ({len(ex)} examined: {', '.join(ex)})"
    names = ", ".join(ex)
    return (f"No layer arm: {len(ex)} candidates were examined ({names}) and none passed; C1 and C2 stand as stage 1 left them.")


# ================================================================================================================ stage: core
def guard3_replicates(tabs: dict, cands: list, B: int) -> dict:
    """Share of replicates (family / scene) in which |signed median| of a candidate exceeds C2's, per sensor model and under either
    (the planner's request after the check of stage 1; the point comparison stays the rule)."""
    out = {}
    cols = ["sg_" + a for a in set(cands) | {"C2"}]
    for ckey in ("family", "scene"):
        order = cluster_order(tabs, ckey)
        med_ = boot_medians(tabs, ckey, order, cols, seed_of(ckey), B)
        for c in cands:
            fails, valid = {}, None
            for t in tabs:
                a, b = np.abs(med_[(t, "sg_" + c)]), np.abs(med_[(t, "sg_C2")])
                ok = ~(np.isnan(a) | np.isnan(b))
                valid = ok if valid is None else (valid & ok)
                fails[t] = (a > b + TOL) & ok
                out[f"{ckey}|{c}|{t}"] = {"share_fail": float(fails[t].sum() / max(ok.sum(), 1)), "n_valid": int(ok.sum())}
            either = np.logical_or.reduce(list(fails.values()))
            out[f"{ckey}|{c}|either"] = {"share_fail": float(either.sum() / max(valid.sum(), 1)), "n_valid": int(valid.sum())}
    return out


def compute_core(d: pd.DataFrame, info: dict, out: Path, B: int) -> dict:
    say("core: fits")
    R = run_chain(d, B)
    fe, M, tabs, mb, rep = R["fe"], R["M"], R["tabs"], R["mb"], R["rep"]
    fams, folds, res, p2 = fe["fams"], fe["folds"], fe["res"], fe["p2"]
    fit = d[d.role == "FIT"]
    # --- folds and fitted numbers
    ft = fold_table(fams, folds)
    ft.to_csv(out / "folds.csv", index=False)
    ft_fam = fold_table(fams, build_folds(d, "family")[1])
    control_family_only = int((ft_fam.n_train.to_numpy() != ft.n_train.to_numpy()).sum())
    rows = []
    for c in CANDS:
        for f in fams:
            p = GRIDS[c][res[c]["fold_idx"][f]]
            rows.append({"candidate": c, "family": f, "grid_index": res[c]["fold_idx"][f], "objective": res[c]["fold_obj"][f],
                         **{n: v for n, v in zip(PARAM_NAMES[c], p)}})
    for f in fams:
        rows.append({"candidate": "P2", "family": f, "b": p2["fold_b"][f], "objective": p2["fold_obj"][f]})
    pd.DataFrame(rows).to_csv(out / "fit_folds.csv", index=False)
    fit_all = {c: {"params": dict(zip(PARAM_NAMES[c], GRIDS[c][res[c]["all_idx"]])), "objective": res[c]["all_obj"],
                   "grid_index": res[c]["all_idx"], "n_grid": len(GRIDS[c]),
                   "grid_median_ape": [float(x) for x in res[c]["all_med"]]} for c in CANDS}
    fit_all["P2"] = {"b": p2["b_all"], "objective": p2["all_obj"]}
    best4, rows4 = p4_fit_all(fit["dual_v_plane"], fit["dual_v_carve"], fit["Vt"])
    fit_all["P4"] = {"tau": best4[0], "k": best4[1], "objective": best4[2]}
    # fold parameter spread
    spread = {}
    for c in CANDS:
        sp = {}
        for j, n in enumerate(PARAM_NAMES[c]):
            vals = [GRIDS[c][res[c]["fold_idx"][f]][j] for f in fams]
            sp[n] = {"min": min(vals), "max": max(vals), "median": float(np.median(vals)),
                     "counts": {str(v): int(vals.count(v)) for v in sorted(set(vals))}}
        spread[c] = sp
    # --- oof rows
    oof = fit[["celltag", "scene", "item_id", "family"]].copy()
    for a in ARMS:
        oof["V_" + a] = M.loc[fit.index, "V_" + a].to_numpy()
    oof.to_csv(out / "oof.csv.gz", index=False, compression={"method": "gzip", "mtime": 0})
    # --- score intervals and paired differences, all ordered pairs
    sci, pci, tci = {}, {}, {}
    for ckey in ("family", "scene"):
        sci[ckey] = {a: dict(zip(("lo", "hi"), ci95(rep[ckey]["score"][a])), score=mb["score"][a]) for a in ARMS}
        tci[ckey] = {a: {t: dict(zip(("lo", "hi"), ci95(rep[ckey]["med"][(t, a)])), median=mb["table_median"][a][t]) for t in tabs} for a in ARMS}
        pci[ckey] = {}
        for x in ARMS:
            for y in ARMS:
                if x != y:
                    pci[ckey][f"{x}-{y}"] = {"diff": mb["score"][x] - mb["score"][y], **pair_ci(rep, ckey, x, y)}
        pci[ckey + "_K"] = rep[ckey]["K"]
    # --- bands, validation, in-sample
    bm = band_medians(tabs)
    bands = {f"{t}|{lab}|{a}": v for (t, lab, a), v in bm.items()}
    val = {}
    for cell in ("C_T2_ip", "C_R2_ip", "C_R3_ip"):
        g = M[M.celltag == cell]
        val[cell] = {"n": int(len(g)), **{a: {"median_ape": float(np.median(g["apein_" + a])), "median_signed": float(np.median(g["sgin_" + a])),
                                              "mean_ape": float(np.mean(g["apein_" + a]))} for a in ARMS}}
    insample = {}
    for t, (c, s) in TABLES.items():
        g = M[(M.role == "FIT") & (M.capture == c) & (M.sensor == s)]
        insample[t] = {a: float(np.median(g["apein_" + a])) for a in ARMS}
    in_score = {a: max(insample[t][a] for t in insample) for a in ARMS}
    # --- guard-3 replicate shares for the examined candidates
    ex = R["chain"]["examined"]
    g3rep = guard3_replicates(tabs, list(CANDS), B)
    guards_all = {c: guards_for(c, M, tabs) for c in CANDS}
    steps = []
    for s in R["chain"]["steps"]:
        steps.append({k: v for k, v in s.items()})
    core = {"B": B, "seeds": {"family": SEED_FAM, "scene": SEED_SCN}, "rows_info": info,
            "n_rows": int(len(d)), "n_fit": int(len(fit)), "n_hold_rows": int((d.role == "HOLD").sum()),
            "n_folds": len(fams), "control_folds_differ_if_only_family_left_out": control_family_only, "fold_sizes": {"train_min": int(ft.n_train.min()), "train_max": int(ft.n_train.max()),
                                                 "test_min": int(ft.n_test.min()), "test_max": int(ft.n_test.max()),
                                                 "train_total": int(ft.n_train.sum()), "test_total": int(ft.n_test.sum())},
            "T2_FIT_rows": {t: int(len(df)) for t, df in tabs.items()}, "K": {k: rep[k]["K"] for k in rep},
            "fit_all": fit_all, "fold_param_spread": spread, "medians": mb, "score_ci": sci, "table_ci": tci, "pair_ci": pci,
            "bands": bands, "validation": val, "insample_T2_medians": insample, "insample_scores": in_score,
            "guard3_replicate_shares": g3rep, "guards_all": guards_all,
            "selection_all8_once": None, "chain": {"steps": steps, "passed": R["chain"]["passed"], "examined": R["chain"]["examined"]},
            "final_sentence": final_sentence(R["chain"])}
    # selection rule once on all eight candidates, before any guard (needed by expectation e3)
    best = min(R["scores"].values())
    win = [c for c in LIST_ORDER if R["scores"][c] <= best + 0.5 + TOL]
    core["selection_all8_once"] = {"best": best, "window": win, "picked": min(win, key=lambda c: (NFIT[c], LIST_ORDER.index(c)))}
    jdump(core, out / "core.json")
    say("core: written; " + core["final_sentence"])
    return {"R": R, "core": core}


# ================================================================================================================ stage: tables
COMPS = ["R0", "C2", "C1", "P2"]


def interval_block(g: pd.DataFrame, ckey: str, order: list, seed: int, arms: list, B: int, comps=COMPS) -> dict:
    """Intervals of the median APE of every arm of the row set g and of the paired differences arm - comparator.  The draws are over
    `order` (the clusters of the whole unit); a replicate that draws no cluster holding a row of g is left out of the percentile."""
    med = boot_medians({"u": g}, ckey, order, ["ape_" + a for a in arms], seed, B)
    m = {a: med[("u", "ape_" + a)] for a in arms}
    own = {a: ci95(m[a]) for a in arms}
    diffs = {(a, c): ci95(m[a] - m[c]) for a in arms for c in comps if a != c and c in m}
    return {"own": own, "diffs": diffs, "n_empty": int(np.isnan(m[arms[0]]).sum())}


def make_units(M: pd.DataFrame) -> dict:
    u = {}
    for cell in CELLS:
        g = M[M.celltag == cell]
        if cell[0] in "AB":
            g = g[g.role == "FIT"]
        elif cell[0] == "D":
            g = g[g.role == "OLD"]
        u[cell] = g
    for cap in ("T2", "T0"):
        for s in ("ip", "v3b"):
            cells = [c for c in CELLS if c[0] in "AB" and c.endswith(f"_{cap}_{s}")]
            u[f"FIT_{cap}_{s}"] = M[M.celltag.isin(cells) & (M.role == "FIT")]
    for cell in ("A_T0_ip", "A_T2_ip", "A_T2_v3b"):
        u[f"HOLD_{cell}"] = M[(M.celltag == cell) & (M.role == "HOLD")]
    return u


def stratum_masks(g: pd.DataFrame) -> dict:
    b = band_of(g["Vt"])
    return {"all": {"all": np.ones(len(g), bool)},
            "band": {BAND_LAB[k]: (b == k) for k in range(5)},
            "path": {"carve": (g["dual_path_plane"] == 0).to_numpy(), "plane": (g["dual_path_plane"] == 1).to_numpy()},
            "nbr": {"alone": ~(g["f_x_n_nbr"] > 0).to_numpy(), "with neighbour": (g["f_x_n_nbr"] > 0).to_numpy()}}


def long_rows(unit: str, g: pd.DataFrame, kind: str, stratum: str, orders: dict | None, B: int, arms=ARMS) -> list:
    if len(g) == 0:
        return []
    pts = {a: stat_block(g["ape_" + a], g["sg_" + a]) for a in arms}
    iv = {ck: interval_block(g, ck, orders[ck], seed_of(ck), arms, B) for ck in ("family", "scene")} if orders is not None else None
    rows = []
    for a in arms:
        r = {"unit": unit, "kind": kind, "stratum": stratum, "arm": a, "n_scenes": int(g["scene"].nunique()),
             "n_families": int(g["family"].nunique()), **pts[a]}
        for c in COMPS:
            if c != a:
                r["d_" + c] = pts[a]["median_ape"] - pts[c]["median_ape"]
        if iv is not None:
            for ck, tag in (("family", "fam"), ("scene", "scn")):
                r[f"ape_{tag}_lo"], r[f"ape_{tag}_hi"] = iv[ck]["own"][a]
                r[f"empty_{tag}"] = iv[ck]["n_empty"]
                for c in COMPS:
                    if c != a:
                        r[f"d_{c}_{tag}_lo"], r[f"d_{c}_{tag}_hi"] = iv[ck]["diffs"][(a, c)]
        rows.append(r)
    return rows


def build_strata(units: dict, B: int, with_ci: bool = True, log=say) -> pd.DataFrame:
    rows = []
    for unit, g in units.items():
        orders = {"scene": sorted(g["scene"].unique()), "family": sorted(g["family"].unique())} if with_ci else None
        for kind, masks in stratum_masks(g).items():
            for lab, m in masks.items():
                rows += long_rows(unit, g[np.asarray(m)], kind, lab, orders, B)
        log(f"strata: unit {unit} done ({len(g)} rows)")
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------------------------------------------------- plates
def per_plate(g: pd.DataFrame, arms: list) -> pd.DataFrame:
    agg = g.groupby("scene").agg(tt=("Vt", "sum"), family=("family", "first"), path=("dual_path_plane", "first"),
                                 n_items=("Vt", "size"), **{"tv_" + a: ("V_" + a, "sum") for a in arms})
    for a in arms:
        agg["sg_" + a] = 100.0 * (agg["tv_" + a] / agg["tt"] - 1.0)
        agg["ape_" + a] = agg["sg_" + a].abs()
    return agg.reset_index()


def plate_rows(unit: str, g: pd.DataFrame, B: int, arms=ARMS) -> list:
    rows = []
    unit_plates = sorted(g["scene"].unique())
    for grp, m in (("all", None), ("carve plates", 0), ("plane plates", 1)):
        gg = g if m is None else g[g["dual_path_plane"] == m]
        if len(gg) == 0:
            continue
        pl = per_plate(gg, arms)
        iv = interval_block(pl, "scene", unit_plates, SEED_SCN, arms, B)
        med = {a: float(np.median(pl["ape_" + a])) for a in arms}
        for a in arms:
            r = {"unit": unit, "group": grp, "arm": a, "n_plates": int(len(pl)), "n_items": int(len(gg)), "median_ape": med[a],
                 "median_signed": float(np.median(pl["sg_" + a])), "mean_ape": float(pl["ape_" + a].mean()),
                 "ape_scn_lo": iv["own"][a][0], "ape_scn_hi": iv["own"][a][1]}
            for c in COMPS:
                if c != a:
                    r["d_" + c] = med[a] - med[c]
                    r[f"d_{c}_scn_lo"], r[f"d_{c}_scn_hi"] = iv["diffs"][(a, c)]
            rows.append(r)
    return rows


def build_plates(units: dict, B: int, log=say) -> pd.DataFrame:
    rows = []
    for unit, g in units.items():
        rows += plate_rows(unit, g, B)
        log(f"plates: unit {unit} done")
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------------------------------ thickness
def thickness_rows(g: pd.DataFrame, tag: str, arms=ARMS_D) -> list:
    """d = 10 (V - Vt) / A in mm per band, dish-offset flag (at the 5 mm floor / above / missing) and arm: quartiles of d,
    signed median and median APE of the arm."""
    rows = []
    dz = g["f_sl_dish_dz_mm"].to_numpy(float)
    flags = {"all": np.ones(len(g), bool), "at floor": dz == 5.0, "above floor": (dz != 5.0) & np.isfinite(dz), "missing": ~np.isfinite(dz)}
    b = band_of(g["Vt"])
    A = g["f_footprint_cm2"].to_numpy(float)
    vt = g["Vt"].to_numpy(float)
    for k, lab in enumerate(BAND_LAB + ["all"]):
        for flag, fm in flags.items():
            m = fm & ((b == k) if lab != "all" else True)
            for arm in arms:
                th = 10.0 * (g["V_" + arm].to_numpy(float) - vt) / A
                x = th[m]
                r = {"unit": tag, "band": lab, "dish": flag, "arm": arm, "n": int(m.sum())}
                if m.sum():
                    q = np.percentile(x, [25, 50, 75])
                    r.update({"d_q25_mm": float(q[0]), "d_median_mm": float(q[1]), "d_q75_mm": float(q[2]),
                              "signed_median_pct": float(np.median(g["sg_" + arm].to_numpy(float)[m])),
                              "median_ape_pct": float(np.median(g["ape_" + arm].to_numpy(float)[m]))})
                rows.append(r)
    return rows


def build_thickness(units: dict) -> pd.DataFrame:
    rows = []
    for unit in ("FIT_T2_ip", "FIT_T2_v3b", "HOLD_A_T2_ip", "HOLD_A_T2_v3b"):
        rows += thickness_rows(units[unit], unit)
    return pd.DataFrame(rows)


def compute_tables(d: pd.DataFrame, out: Path, B: int, R: dict | None = None, with_ci: bool = True) -> None:
    if R is None:
        R = run_chain(d, B)
    M = R["M"]
    units = make_units(M)
    say("tables: strata")
    st = build_strata(units, B, with_ci=with_ci)
    st.to_csv(out / "strata_mine.csv.gz", index=False, compression={"method": "gzip", "mtime": 0})
    say("tables: plates")
    pl = build_plates(units, B)
    pl.to_csv(out / "plates_mine.csv", index=False)
    th = build_thickness(units)
    th.to_csv(out / "thickness_mine.csv", index=False)
    say("tables: done")


# ================================================================================================================ stage: hold
def compute_hold(R: dict, out: Path, B: int) -> dict:
    """HOLD read-out (third use of the HOLD rows): the numbers fitted on all FIT rows applied to the HOLD items of the first sealed
    set; score = larger of the two T2 medians; paired differences with family (K = 11) and scene clusters, same draws for all arms."""
    M = R["M"]
    d_all = M
    tabs = t2_tables(M, "HOLD")
    mb = medians_block(tabs)
    rep = score_replicates(tabs, ARMS, B)
    res = {"n_rows": {t: int(len(df)) for t, df in tabs.items()}, "K": {k: rep[k]["K"] for k in rep}, "medians": mb, "score_ci": {},
           "pair_ci": {}, "table_ci": {},
           "n_hold_rows_by_cell": {c: int(((d_all.celltag == c) & (d_all.role == "HOLD")).sum()) for c in ("A_T0_ip", "A_T2_ip", "A_T2_v3b")},
           "n_old_hold_rows": int((d_all.role == "OLDHOLD").sum())}
    for ckey in ("family", "scene"):
        res["score_ci"][ckey] = {a: dict(zip(("lo", "hi"), ci95(rep[ckey]["score"][a])), score=mb["score"][a]) for a in ARMS}
        res["table_ci"][ckey] = {a: {t: dict(zip(("lo", "hi"), ci95(rep[ckey]["med"][(t, a)])), median=mb["table_median"][a][t]) for t in tabs}
                                 for a in ARMS}
        res["pair_ci"][ckey] = {f"{x}-{y}": {"diff": mb["score"][x] - mb["score"][y], **pair_ci(rep, ckey, x, y)}
                                for x in ARMS for y in ARMS if x != y}
    cs = {c: R["scores"][c] for c in CANDS}
    res["best_scoring_candidate_oof"] = min(CANDS, key=lambda c: (cs[c], LIST_ORDER.index(c)))
    # older plates: the one HOLD-family item (a peach) of set D
    od = M[M.role == "OLDHOLD"]
    res["old_hold_items"] = [{"celltag": r.celltag, "scene": r.scene, "item_id": int(r.item_id), "Vt": float(r.Vt),
                              **{"V_" + a: float(getattr(r, "V_" + a)) for a in ARMS_D},
                              **{"ape_" + a: float(getattr(r, "ape_" + a)) for a in ARMS_D}} for r in od.itertuples()]
    # per-plate totals over ALL items of the sealed plates (FIT items out of fold, HOLD items with the all-rows numbers)
    allu = {f"ALLITEMS_{c}": M[M.celltag == c] for c in ("A_T0_ip", "A_T2_ip", "A_T2_v3b")}
    pl = build_plates(allu, B)
    pl.to_csv(out / "hold_plates_allitems_mine.csv", index=False)
    Min = M.copy()                                  # alternative reading: every item of the plate with the numbers fitted on all FIT rows
    for a in ARMS:
        Min["V_" + a] = Min["Vin_" + a]
    allu_in = {f"ALLITEMS_{c}": Min[Min.celltag == c] for c in ("A_T0_ip", "A_T2_ip", "A_T2_v3b")}
    build_plates(allu_in, B).to_csv(out / "hold_plates_allitems_allrows_mine.csv", index=False)
    jdump(res, out / "hold.json")
    say("hold: written")
    return res


# ================================================================================================================ stage: real
def compute_real(R: dict, out: Path) -> dict:
    """The four real item-scan cells (7.7, 7.10 item 5): d of the carve and of plane closing, the APE of every arm with the numbers of
    the fit on all FIT rows (L6 to L8 need the carve boundary area, which the real cells do not hold)."""
    fe, M = R["fe"], R["M"]
    r = pd.read_csv(REAL, float_precision="round_trip")
    truth, vs, vc, vp, A, sg = (r[c].to_numpy(float) for c in ("truth_ml", "vs", "vc", "vp", "area_cm2", "sigma_mm"))
    b_all = fe["p2"]["b_all"]
    vol = {"R0": vs, "C2": vp, "CV": vc, "C1": logblend(vp, vc, 0.75), "P2": F(F(vs) * np.exp(b_all))}
    for c in ("L1", "L2", "L3", "L4", "L5"):
        p = GRIDS[c][fe["res"][c]["all_idx"]]
        vol[c] = cand_volume(c, p, vc, vp, A, np.full(len(r), np.nan), sg)
    rows = []
    for i in range(len(r)):
        row = {"scan": r["scan"].iat[i], "item": r["item"].iat[i], "truth_ml": truth[i], "area_cm2": A[i], "sigma_mm": sg[i],
               "d_carve_mm": 10.0 * (vc[i] - truth[i]) / A[i], "d_plane_mm": 10.0 * (vp[i] - truth[i]) / A[i],
               "L1_removes_pct_of_truth": 100.0 * (vc[i] - vol["L1"][i]) / truth[i]}
        for a, v in vol.items():
            row["V_" + a] = v[i]
            row["ape_" + a] = 100.0 * abs(v[i] / truth[i] - 1.0)
            row["sg_" + a] = 100.0 * (v[i] / truth[i] - 1.0)
        rows.append(row)
    df = pd.DataFrame(rows)
    df.to_csv(out / "real_mine.csv", index=False)
    t2 = {t: M[(M.role == "FIT") & (M.capture == c) & (M.sensor == s)] for t, (c, s) in TABLES.items()}
    sim = {}
    for t, g in t2.items():
        big = g[g["Vt"] >= 80.0]
        dc = 10.0 * (big["dual_v_carve"] - big["Vt"]) / big["f_footprint_cm2"]
        dp = 10.0 * (big["dual_v_plane"] - big["Vt"]) / big["f_footprint_cm2"]
        sim[t] = {"n": int(len(big)), "median_d_carve_mm": float(np.median(dc)), "median_d_plane_mm": float(np.median(dp))}
    summ = {"median_d_carve_mm": float(np.median(df["d_carve_mm"])), "median_d_plane_mm": float(np.median(df["d_plane_mm"])),
            "simulated_ge80": sim,
            "ratio_to_simulated_ip": float(np.median(df["d_carve_mm"]) / sim["T2/ip"]["median_d_carve_mm"]),
            "median_ape": {a: float(np.median(df["ape_" + a])) for a in vol}, "median_signed": {a: float(np.median(df["sg_" + a])) for a in vol},
            "mean_ape": {a: float(np.mean(df["ape_" + a])) for a in vol},
            "max_ape": {a: float(np.max(df["ape_" + a])) for a in vol},
            "ape_minus_R0": {a: [float(x) for x in (df["ape_" + a] - df["ape_R0"]).to_numpy()] for a in vol},
            "all_rows_params": {c: dict(zip(PARAM_NAMES[c], GRIDS[c][fe["res"][c]["all_idx"]])) for c in CANDS}}
    summ["seen_by_reading_8"] = bool(summ["median_d_carve_mm"] >= 0.5 * sim["T2/ip"]["median_d_carve_mm"])
    jdump({"cells": rows, "summary": summ}, out / "real.json")
    say("real: written")
    return {"df": df, "summary": summ}


# ======================================================================================================== stage: expectations
def compute_expectations(R: dict, real: dict, core: dict, out: Path) -> dict:
    """The mechanical reading of the expectations (a) to (g) of 7.8 and 7.9, as fixed in 8.3."""
    fe, M, mb, scores = R["fe"], R["M"], R["mb"], R["scores"]
    res = fe["res"]
    fams = fe["fams"]
    tabs = R["tabs"]
    e = {}
    # a: all fold values of t of L1 in [2.0, 3.0]
    tl1 = [GRIDS["L1"][res["L1"]["fold_idx"][f]][0] for f in fams]
    e["a"] = {"fold_t_min": min(tl1), "fold_t_max": max(tl1), "counts": {str(v): tl1.count(v) for v in sorted(set(tl1))},
              "holds": bool(all(2.0 - TOL <= v <= 3.0 + TOL for v in tl1))}
    # b: 9 <= score(L1) <= 12 and score(L1) < score(C2)
    s1, s2 = scores["L1"], mb["score"]["C2"]
    e["b"] = {"score_L1": s1, "score_C2": s2, "holds": bool(9.0 - TOL <= s1 <= 12.0 + TOL and s1 < s2)}
    # c: median APE of L1 on T2 FIT items below 10 mL in [30, 80] under both sensors
    c_vals = {}
    for t, df in tabs.items():
        sub = df[df["Vt"] < 10.0]
        c_vals[t] = {"n": int(len(sub)), "median_ape_L1": float(np.median(sub["ape_L1"]))}
    e["c"] = {"by_table": c_vals, "holds": bool(all(30.0 - TOL <= v["median_ape_L1"] <= 80.0 + TOL for v in c_vals.values()))}
    # d: L2 is not better than L1: score(L2) >= score(L1)
    e["d"] = {"score_L2": scores["L2"], "score_L1": scores["L1"], "holds": bool(scores["L2"] >= scores["L1"] - TOL)}
    # e1..e3
    srt = sorted(CANDS, key=lambda c: (scores[c], LIST_ORDER.index(c)))
    e["e1"] = {"lowest": srt[0], "order": srt, "holds": bool(srt[0] in ("L4", "L5", "L8"))}
    e["e2"] = {"margin": scores[srt[1]] - scores[srt[0]], "second": srt[1], "holds": bool(scores[srt[1]] - scores[srt[0]] < 1.0)}
    e["e3"] = {"picked": core["selection_all8_once"]["picked"], "holds": bool(core["selection_all8_once"]["picked"] in ("L1", "L4"))}
    # f1, f2: the real cells
    rs = real["summary"]
    simd = rs["simulated_ge80"]["T2/ip"]["median_d_carve_mm"]
    e["f1"] = {"median_d_carve_real": rs["median_d_carve_mm"], "simulated_ge80_ip": simd,
               "holds": bool(0.5 - TOL <= rs["median_d_carve_mm"] <= 1.5 + TOL and rs["median_d_carve_mm"] < simd)}
    e["f2"] = {"median_signed_L1_real": rs["median_signed"]["L1"], "holds": bool(-10.0 - TOL <= rs["median_signed"]["L1"] <= -1.0 + TOL)}
    # g: the condition and, if met, the four comparisons
    sa = {}
    for t, df in tabs.items():
        ratio = df["dual_interface_cm2"] / df["f_footprint_cm2"]
        small = df["Vt"] < 20.0
        sa[t] = {"median_SA_below20": float(np.median(ratio[small])), "median_SA_rest": float(np.median(ratio[~small])),
                 "n_below20": int(small.sum())}
    cond = all(v["median_SA_below20"] > v["median_SA_rest"] for v in sa.values())
    g = {"S_over_A": sa, "condition_met": bool(cond)}
    cmp_ = {}
    for t, df in tabs.items():
        b = band_of(df["Vt"])
        for k, lab in ((0, "<10"), (1, "10-20")):
            sub = df[b == k]
            m1 = float(np.median(sub["ape_L1"]))
            m6, m7 = float(np.median(sub["ape_L6"])), float(np.median(sub["ape_L7"]))
            cmp_[f"{t}|{lab}"] = {"L1": m1, "L6": m6, "L7": m7, "lower_of_L6_L7": min(m6, m7), "holds": bool(min(m6, m7) < m1)}
    g["comparisons"] = cmp_
    g["holds"] = bool(all(v["holds"] for v in cmp_.values())) if cond else None
    g["verdict"] = ("condition not met" if not cond else ("holds" if g["holds"] else "fails"))
    e["g"] = g
    verdict = {k: ("holds" if v["holds"] else "fails") for k, v in e.items() if k != "g"}
    verdict["g"] = g["verdict"]
    e["verdicts"] = verdict
    jdump(e, out / "expectations.json")
    say("expectations: " + json.dumps(verdict))
    return e


# ======================================================================================================== layer read-outs
def spearman(x, y) -> float:
    xs = pd.Series(np.asarray(x, float)).rank(method="average")
    ys = pd.Series(np.asarray(y, float)).rank(method="average")
    return float(np.corrcoef(xs, ys)[0, 1])


def quartile_bin(x: np.ndarray, edge: str = "lower") -> np.ndarray:
    """Bin 1..4 by the quartiles of x (linear percentiles).  edge 'lower': a value equal to a cut point stays in the lower bin (bin = 1 + the
    number of cut points that x is strictly above); 'upper': it goes to the upper bin, as an edge value of the volume bands does."""
    q = np.percentile(x, [25, 50, 75])
    if edge == "upper":
        return 1 + (x >= q[0]).astype(int) + (x >= q[1]).astype(int) + (x >= q[2]).astype(int)
    return 1 + (x > q[0]).astype(int) + (x > q[1]).astype(int) + (x > q[2]).astype(int)


def layer_readout_extra(M: pd.DataFrame) -> pd.DataFrame:
    """7.6, 7.9, 7.10 item 4 and reading 9: d of the carve (mm) against s, height_med_mm and S / A by quartile bins of the T2 FIT rows of one
    sensor model, Spearman correlation with average ranks, the dish-offset flag and the neighbour flag, and the spread of d after L1 per
    band."""
    rows = []
    for t, (cap, sens) in TABLES.items():
        g = M[(M.role == "FIT") & (M.capture == cap) & (M.sensor == sens)]
        d = 10.0 * (g["dual_v_carve"].to_numpy(float) - g["Vt"].to_numpy(float)) / g["f_footprint_cm2"].to_numpy(float)
        covs = {"sigma_mm": g["dual_sigma_mm"].to_numpy(float), "height_med_mm": g["height_med_mm"].to_numpy(float),
                "S_over_A": (g["dual_interface_cm2"] / g["f_footprint_cm2"]).to_numpy(float),
                "n_neighbours": g["f_x_n_nbr"].to_numpy(float)}
        for name, x in covs.items():
            ok = np.isfinite(x) & np.isfinite(d)
            rows.append({"sensor": sens, "covariate": name, "bin": "spearman", "n": int(ok.sum()), "spearman": spearman(x[ok], d[ok])})
            if name != "n_neighbours":
                bins = quartile_bin(x[ok])
                for k in (1, 2, 3, 4):
                    m = bins == k
                    rows.append({"sensor": sens, "covariate": name, "bin": f"Q{k}", "n": int(m.sum()), "x_median": float(np.median(x[ok][m])),
                                 "d_median_mm": float(np.median(d[ok][m])), "d_q25_mm": float(np.percentile(d[ok][m], 25)),
                                 "d_q75_mm": float(np.percentile(d[ok][m], 75))})
        dz = g["f_sl_dish_dz_mm"].to_numpy(float)
        for lab, m in (("at floor", dz == 5.0), ("above floor", (dz != 5.0) & np.isfinite(dz)), ("missing", ~np.isfinite(dz))):
            rows.append({"sensor": sens, "covariate": "dish_offset", "bin": lab, "n": int(m.sum()),
                         "d_median_mm": float(np.median(d[m])) if m.any() else float("nan")})
        nb = g["f_x_n_nbr"].to_numpy(float)
        for lab, m in (("alone", ~(nb > 0)), ("with neighbour", nb > 0)):
            rows.append({"sensor": sens, "covariate": "neighbour", "bin": lab, "n": int(m.sum()), "d_median_mm": float(np.median(d[m]))})
        # spread of d that remains after L1 (out of fold)
        d1 = 10.0 * (g["V_L1"].to_numpy(float) - g["Vt"].to_numpy(float)) / g["f_footprint_cm2"].to_numpy(float)
        b = band_of(g["Vt"])
        for k, lab in enumerate(BAND_LAB + ["all"]):
            m = (b == k) if lab != "all" else np.ones(len(g), bool)
            q = np.percentile(d1[m], [25, 50, 75])
            rows.append({"sensor": sens, "covariate": "d_after_L1", "bin": lab, "n": int(m.sum()), "d_q25_mm": float(q[0]),
                         "d_median_mm": float(q[1]), "d_q75_mm": float(q[2]), "iqr_mm": float(q[2] - q[0])})
    return pd.DataFrame(rows)


def layer_table(M: pd.DataFrame, sigma_quartiles_over: str = "rows", edge: str = "lower") -> pd.DataFrame:
    """The read-out of d of the carve against s, height_med_mm and S / A (quartile bins of the T2 FIT rows of one sensor model, Spearman
    rho with average ranks on the 'all' row), the dish-offset flag and the neighbour flag (7.6, 7.9, 7.10 item 4, reading 9).
    sigma_quartiles_over: 'rows' = the quartiles of s are those of the T2 FIT rows (the literal reading of 7.10 item 4); 'plates' = those of
    the per-plate values of s (s is one value per plate), the rows then assigned by those cut points."""
    rows = []
    for t, (cap, sens) in TABLES.items():
        g = M[(M.role == "FIT") & (M.capture == cap) & (M.sensor == sens)]
        d = 10.0 * (g["dual_v_carve"].to_numpy(float) - g["Vt"].to_numpy(float)) / g["f_footprint_cm2"].to_numpy(float)
        scn = g["scene"].to_numpy()
        covs = [("s (mm)", g["dual_sigma_mm"].to_numpy(float)), ("height (mm)", g["height_med_mm"].to_numpy(float)),
                ("S / A", (g["dual_interface_cm2"] / g["f_footprint_cm2"]).to_numpy(float))]
        for name, x in covs:
            q = np.percentile(d, [25, 50, 75])
            rows.append({"sensor": sens, "quantity": name, "bin": "all", "q_min": float(x.min()), "q_max": float(x.max()), "n_items": int(len(x)),
                         "n_plates": int(len(set(scn))), "spearman_rho": spearman(x, d), "d_q25_mm": float(q[0]), "d_median_mm": float(q[1]),
                         "d_q75_mm": float(q[2])})
            if name == "s (mm)" and sigma_quartiles_over == "plates":
                per_plate_s = pd.Series(x, index=scn).groupby(level=0).first().to_numpy(float)
                cut = np.percentile(per_plate_s, [25, 50, 75])
                bins = 1 + (x > cut[0]).astype(int) + (x > cut[1]).astype(int) + (x > cut[2]).astype(int)
            else:
                bins = quartile_bin(x, edge)
            for k in (1, 2, 3, 4):
                m = bins == k
                q = np.percentile(d[m], [25, 50, 75])
                rows.append({"sensor": sens, "quantity": name, "bin": f"Q{k}", "q_min": float(x[m].min()), "q_max": float(x[m].max()),
                             "n_items": int(m.sum()), "n_plates": int(len(set(scn[m]))), "d_q25_mm": float(q[0]), "d_median_mm": float(q[1]),
                             "d_q75_mm": float(q[2])})
        dz = g["f_sl_dish_dz_mm"].to_numpy(float)
        for lab, m in (("above floor", (dz != 5.0) & np.isfinite(dz)), ("at floor", dz == 5.0), ("missing", ~np.isfinite(dz))):
            q = np.percentile(d[m], [25, 50, 75])
            rows.append({"sensor": sens, "quantity": "dish offset", "bin": lab, "n_items": int(m.sum()), "n_plates": int(len(set(scn[m]))),
                         "d_q25_mm": float(q[0]), "d_median_mm": float(q[1]), "d_q75_mm": float(q[2])})
        nb = g["f_x_n_nbr"].to_numpy(float)
        for lab, m in (("alone", ~(nb > 0)), ("with neighbour", nb > 0)):
            q = np.percentile(d[m], [25, 50, 75])
            rows.append({"sensor": sens, "quantity": "neighbour", "bin": lab, "n_items": int(m.sum()), "n_plates": int(len(set(scn[m]))),
                         "d_q25_mm": float(q[0]), "d_median_mm": float(q[1]), "d_q75_mm": float(q[2])})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------------ readings of the success condition
def success_readings(R: dict, cands: list) -> dict:
    """The interval of the success condition under other readings of 'the score of a replicate' (as R1 of the stage-1 check):
    (a) declared: larger of the two sensors' medians per replicate, then the difference; (b) per-sensor paired differences;
    (c) the larger of the two per-sensor differences per replicate; (d) the sensor of each arm fixed at its point-estimate binding one."""
    rep, mb = R["rep"], R["mb"]
    out = {}
    for ck in ("family", "scene"):
        for c in cands:
            for comp in ("C2", "P2"):
                key = f"{ck}|{c}-{comp}"
                m = rep[ck]["med"]
                d_ip = m[("T2/ip", c)] - m[("T2/ip", comp)]
                d_v3 = m[("T2/v3b", c)] - m[("T2/v3b", comp)]
                bc, bp = mb["binding"][c], mb["binding"][comp]
                d_fix = m[(bc, c)] - m[(bp, comp)]
                out[key] = {"declared": ci95(rep[ck]["score"][c] - rep[ck]["score"][comp]),
                            "per_sensor_ip": ci95(d_ip), "per_sensor_v3b": ci95(d_v3),
                            "max_of_per_sensor_differences": ci95(np.maximum(d_ip, d_v3)),
                            "sensor_fixed_at_point_binding": ci95(d_fix), "binding": [bc, bp],
                            "point_diff_declared": mb["score"][c] - mb["score"][comp],
                            "point_diff_ip": mb["table_median"][c]["T2/ip"] - mb["table_median"][comp]["T2/ip"],
                            "point_diff_v3b": mb["table_median"][c]["T2/v3b"] - mb["table_median"][comp]["T2/v3b"]}
    return out


# ================================================================================================================ stage: variants
def tie_diagnostics(fe: dict) -> dict:
    """How often a fold's grid fit has more than one grid point within 1e-9 of its minimum, and how close the runner-up is."""
    out = {}
    for c in CANDS:
        n_tied, gaps = 0, []
        for f in fe["fams"]:
            mv = fe["res"][c]["fold_med"][f]
            n_tied += int((mv <= mv.min() + TOL).sum() > 1)
            srt = np.sort(mv)
            gaps.append(float(srt[1] - srt[0]) if len(srt) > 1 else float("nan"))
        ma = fe["res"][c]["all_med"]
        sa = np.sort(ma)
        out[c] = {"folds_with_tie": n_tied, "min_gap_to_runner_up": float(np.nanmin(gaps)), "median_gap": float(np.nanmedian(gaps)),
                  "all_rows_tied_points": int((ma <= ma.min() + TOL).sum()), "all_rows_gap_to_runner_up": float(sa[1] - sa[0])}
    return out


def fold_changes(fe_a: dict, fe_b: dict) -> dict:
    """Number of (candidate, fold) cells whose chosen parameter values differ between two fits (parameter values, not indices)."""
    n = {}
    for c in CANDS:
        n[c] = int(sum(GRIDS_OF(fe_a, c, f) != GRIDS_OF(fe_b, c, f) for f in fe_a["fams"]))
    return n


def GRIDS_OF(fe: dict, c: str, f: str):
    return tuple(fe["res"][c]["params_by_fold"][f])


def summarize_chain(R: dict) -> dict:
    ch = R["chain"]
    steps = []
    for st in ch["steps"]:
        g = st["guards"]
        steps.append({"step": st["step"], "picked": st["picked"], "window": st["window"], "score": st["score"], "success": st["success"],
                      "guards_pass": st["guards_pass"], "diff_C2": st["diff_C2"], "hi_C2_family": st["ci"]["family"]["C2"]["hi"],
                      "hi_C2_scene": st["ci"]["scene"]["C2"]["hi"], "diff_P2": st["diff_P2"], "hi_P2_family": st["ci"]["family"]["P2"]["hi"],
                      "hi_P2_scene": st["ci"]["scene"]["P2"]["hi"],
                      "g1": g["g1"]["pass"], "g1_diffs": {t: v["diff"] for t, v in g["g1"]["by_table"].items()},
                      "g2": g["g2"]["pass"], "g2_diff": g["g2"]["diff"],
                      "g3": g["g3"]["pass"], "g3_abs": {t: [v["abs_cand"], v["abs_C2"]] for t, v in g["g3"]["by_table"].items()},
                      "g4": g["g4"]["pass"], "g4_diffs": {k: v["diff"] for k, v in g["g4"]["by_cell"].items()}})
    return {"scores": R["scores"], "score_C2": R["mb"]["score"]["C2"], "score_P2": R["mb"]["score"]["P2"], "steps": steps,
            "examined": ch["examined"], "passed": ch["passed"], "sentence": final_sentence(ch)}


def run_variant(d: pd.DataFrame, B: int, name: str, desc: str, opts: dict | None = None, **kw) -> dict:
    t0 = time.time()
    with options(**(opts or {})):
        R = run_chain(d, B, **kw)
        # parameters actually chosen, by value, for the comparison with the declared reading
        for c in CANDS:
            R["fe"]["res"][c]["params_by_fold"] = {f: GRIDS[c][R["fe"]["res"][c]["fold_idx"][f]] for f in R["fe"]["fams"]}
        out = summarize_chain(R)
        out["name"], out["description"] = name, desc
        out["all_rows_params"] = {c: dict(zip(PARAM_NAMES[c], GRIDS[c][R["fe"]["res"][c]["all_idx"]])) for c in CANDS}
        out["b_all"] = R["fe"]["p2"]["b_all"]
    out["seconds"] = round(time.time() - t0, 1)
    return {"summary": out, "R": R}


VARIANTS = [
    ("V01_tie_sequential", "ties: walk the grid and replace the best only if better by more than 1e-9 (a chain of near-ties could drift)",
     {}, {"tie_rule": "sequential"}),
    ("V02_tie_strict", "ties: no tolerance, the first exact minimum", {}, {"tie_rule": "strict"}),
    ("V03_grid_order_reversed", "grid order: the first listed parameter varies fastest (ties then go to the other end)", {"grid_order": "reversed"}, {}),
    ("V04_median_lower_middle", "median = lower middle value everywhere (fits, scores, guards, bootstrap)", {"median": "low"}, {}),
    ("V05_fold_family_only", "fit rows of a fold exclude only the left-out family (its scenes stay)", {}, {"fold_rule": "family"}),
    ("V06_fit_pool_T2_only", "fit rows are the T2 FIT rows only (both sensor models), not every capture", {}, {"pool_t2": True}),
    ("V07_floor_all_outputs", "every candidate output floored at 1 mL (SIZE_POLICY 0.2 reading), not only inside the blends", {}, {"floor_out": True}),
    ("V08_P2_no_outer_floor", "P2 output NOT floored at 1 mL after the bias (V = F(Vs) exp(b) as in the table of SIZE_POLICY 0.5; my first reading)", {},
     {"p2_outer_floor": False}),
    ("V09_g_before_layer", "L3 and L5: the factor (1 + g) multiplies Vp before the layer is removed (floor 0.2 on the scaled volume)",
     {"g_first": True}, {}),
    ("V10_window_exclusive", "window of 0.5 points exclusive", {}, {"inclusive": False}),
    ("V11_window_not_reformed", "window formed once from the best score; later picks from the remaining members of it", {}, {"reform": False}),
    ("V12_success_scene_clusters", "success read on the scene-clustered interval", {}, {"success_ckey": "scene"}),
    ("V13_success_point_only", "success = point difference below 0 (no interval)", {}, {"success_rule": "point"}),
    ("V14_success_one_sided_95", "success = 95th percentile of the replicate differences below 0 (two-sided 90 % interval)", {}, {"success_rule": "onesided"}),
    ("V15_guard2_all_validation_captures", "guard 2 on the three validation captures (C_T2_ip, C_R2_ip, C_R3_ip), not C_T2_ip alone", {},
     {"guard_variants": {"val_all_captures": True}}),
    ("V19_guard2_against_C2", "guard 2 compares with C2 on the validation plates instead of C1", {}, {"guard_variants": {"g2_ref": "C2"}}),
    ("V20_joint_point_success_and_guard2_vs_C2", "BOTH of V13 and V19 together: success = point difference below 0, guard 2 against C2 (two readings that each contradict the "
     "words of 7.5; shown to locate what the verdict rests on)", {}, {"success_rule": "point", "guard_variants": {"g2_ref": "C2"}}),
    ("V16_score_T0_and_T2", "score, success and guards 1, 3, 4 on the T0 and T2 FIT rows together (per sensor model)", {}, {"captures": ("T0", "T2")}),
    ("V17_examine_all_eight", "no cap of three examined candidates (the cap of 7.5 lifted)", {}, {"max_examined": 8}),
    ("V18_floor_on_blend", "L4, L5, L8: the 0.2 floor is taken on the blended output (0.2 x the blend of the unreduced volumes), not inside the layer of each term",
     {"floor_on_blend": True}, {}),
]


def compute_variants(d: pd.DataFrame, B: int, out: Path, R0: dict) -> dict:
    """Alternative readings of the declaration: each is a full run of the chain."""
    base = summarize_chain(R0)
    res = {"declared": base, "variants": {}, "tie_diagnostics": tie_diagnostics(R0["fe"])}
    for c in CANDS:
        R0["fe"]["res"][c]["params_by_fold"] = {f: GRIDS[c][R0["fe"]["res"][c]["fold_idx"][f]] for f in R0["fe"]["fams"]}
    # all eight candidates evaluated for success and guards (declared reading), whatever the selection examines
    ev = {}
    for c in CANDS:
        e = R0["evaluate"](c)
        ev[c] = {"score": R0["scores"][c], "success": e["success"], "guards_pass": e["guards_pass"], "diff_C2": e["diff_C2"],
                 "hi_C2_family": e["ci"]["family"]["C2"]["hi"], "hi_C2_scene": e["ci"]["scene"]["C2"]["hi"],
                 "share_ge0_C2_family": e["ci"]["family"]["C2"]["share_ge0"], "diff_P2": e["diff_P2"],
                 "hi_P2_family": e["ci"]["family"]["P2"]["hi"], "hi_P2_scene": e["ci"]["scene"]["P2"]["hi"],
                 "g1": e["guards"]["g1"]["pass"], "g2": e["guards"]["g2"]["pass"], "g2_diff": e["guards"]["g2"]["diff"],
                 "g3": e["guards"]["g3"]["pass"], "g4": e["guards"]["g4"]["pass"]}
    res["all_eight_declared"] = ev
    res["success_readings"] = success_readings(R0, base["examined"])
    for name, desc, opts, kw in VARIANTS:
        say(f"variant {name}")
        r = run_variant(d, B, name, desc, opts, **kw)
        sm = r["summary"]
        sm["same_examined_as_declared"] = bool(sm["examined"] == base["examined"])
        sm["same_sentence_as_declared"] = bool(sm["sentence"] == base["sentence"])
        sm["changes_verdict"] = bool(sm["passed"] != base["passed"])
        sm["fold_param_changes_vs_declared"] = fold_changes(r["R"]["fe"], R0["fe"])
        sm["all_rows_param_changes_vs_declared"] = {c: bool(sm["all_rows_params"][c] != {n: v for n, v in zip(PARAM_NAMES[c], GRIDS[c][R0["fe"]["res"][c]["all_idx"]])})
                                                    for c in CANDS}
        res["variants"][name] = sm
        if name == "V17_examine_all_eight":
            Rv = r["R"]
            res["V17_all_eight_evaluated"] = {c: {"success": Rv["evaluate"](c)["success"], "guards_pass": Rv["evaluate"](c)["guards_pass"]} for c in CANDS}
    jdump(res, out / "variants.json")
    say("variants: written")
    return res


# ------------------------------------------------------------------------------------------------ identity-gate partners (P0, P2, P4)
def p4_volume(vp, vc, tau, k):
    w = 1.0 / (1.0 + (np.asarray(vc, float) / tau) ** k)
    return np.exp(w * np.log(F(vp)) + (1.0 - w) * np.log(F(vc)))


def compute_partners(d: pd.DataFrame, fe: dict, B: int, out: Path) -> dict:
    """P0 = F(Vs), P2 (as fitted for the stage) and P4 of SIZE_POLICY 0.5 by the same leave-one-family-out: T2 medians per sensor model,
    score, intervals and paired differences.  They are the partners of the identity gate of section 8.2 (7.10 item 6)."""
    fit = d[d.role == "FIT"]
    fams, folds = fe["fams"], fe["folds"]
    vt = fit["Vt"].to_numpy(float)
    grid = [(tau, k) for tau in (10, 15, 20, 30, 40, 60, 80) for k in (1, 2, 4, 8)]
    Vg = np.column_stack([p4_volume(fit["dual_v_plane"], fit["dual_v_carve"], tau, k) for tau, k in grid])
    APE = ape_of(Vg, vt[:, None])
    oof = np.full(len(fit), np.nan)
    fold_par, fold_obj4 = {}, {}
    for f in fams:
        tr, te = folds[f]
        mv = col_median(APE[tr])
        i = choose(mv, "global")
        fold_par[f] = grid[i]
        fold_obj4[f] = float(mv[i])
        oof[te] = Vg[te, i]
    i_all = choose(col_median(APE), "global")
    M = master_table(d, fe)
    vol = {"P0": F(fit["dual_v_stock"].to_numpy(float)), "P2": M.loc[fit.index, "V_P2"].to_numpy(), "P4": oof}
    t = fit[["capture", "sensor", "scene", "family", "Vt"]].copy()
    for a, v in vol.items():
        t["ape_" + a] = 100.0 * np.abs(v / vt - 1.0)
        t["sg_" + a] = 100.0 * (v / vt - 1.0)
    tabs = {tn: t[(t.capture == c) & (t.sensor == s_)] for tn, (c, s_) in TABLES.items()}
    arms = list(vol)
    mb = medians_block(tabs, arms)
    rep = score_replicates(tabs, arms, B)
    res = {"p4_all_rows": {"tau": grid[i_all][0], "k": grid[i_all][1], "objective": float(col_median(APE)[i_all])},
           "p4_fold_params": {f: list(v) for f, v in fold_par.items()}, "p4_fold_objective": fold_obj4,
           "medians": mb, "score_ci": {}, "table_ci": {}, "pair_ci": {}}
    for ck in ("family", "scene"):
        res["score_ci"][ck] = {a: dict(zip(("lo", "hi"), ci95(rep[ck]["score"][a])), score=mb["score"][a]) for a in arms}
        res["table_ci"][ck] = {a: {t_: dict(zip(("lo", "hi"), ci95(rep[ck]["med"][(t_, a)])), median=mb["table_median"][a][t_]) for t_ in tabs} for a in arms}
        res["pair_ci"][ck] = {f"{x}-{y}": {"diff": mb["score"][x] - mb["score"][y], **pair_ci(rep, ck, x, y)} for x in arms for y in arms if x != y}
    # validation plates (C_T2_ip) with the all-rows numbers
    val = d[d.celltag == "C_T2_ip"]
    tau_a, k_a = grid[i_all]
    vv = {"P0": F(val["dual_v_stock"].to_numpy(float)), "P2": F(F(val["dual_v_stock"].to_numpy(float)) * np.exp(fe["p2"]["b_all"])),
          "P4": p4_volume(val["dual_v_plane"], val["dual_v_carve"], tau_a, k_a)}
    res["validation_C_T2_ip"] = {a: {"median_ape": float(np.median(100 * np.abs(v / val["Vt"].to_numpy(float) - 1))),
                                     "median_signed": float(np.median(100 * (v / val["Vt"].to_numpy(float) - 1)))} for a, v in vv.items()}
    # the 12 FIT-band medians of P0 (iphone_v2 T2) for the identity of the band table
    bm = band_medians(tabs, arms)
    res["bands"] = {f"{tn}|{lab}|{a}": v for (tn, lab, a), v in bm.items()}
    jdump(res, out / "partners.json")
    say("partners: written")
    return res


# ================================================================================================================ stage: compute
def compute_all(out: Path, B: int, parts=("core", "tables", "hold", "real", "expectations", "layer", "partners", "variants")) -> None:
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    d = load_rows()
    d, info = derive_roles(d)
    sc = self_check_independence()
    r = compute_core(d, info, out, B)
    R, core = r["R"], r["core"]
    if "tables" in parts:
        compute_tables(d, out, B, R)
    if "hold" in parts:
        compute_hold(R, out, B)
    real = compute_real(R, out) if ("real" in parts or "expectations" in parts) else None
    if "expectations" in parts:
        compute_expectations(R, real, core, out)
    if "layer" in parts:
        layer_table(R["M"]).to_csv(out / "layer_mine.csv", index=False)
        layer_table(R["M"], "plates").to_csv(out / "layer_mine_plate_quartiles.csv", index=False)
        layer_table(R["M"], "rows", "upper").to_csv(out / "layer_mine_edge_upper.csv", index=False)
        layer_readout_extra(R["M"]).to_csv(out / "layer_mine_extra.csv", index=False)
    if "partners" in parts:
        compute_partners(d, R["fe"], B, out)
    if "variants" in parts:
        compute_variants(d, B, out, R)
    sc2 = self_check_independence()
    meta = {"B": B, "seconds": round(time.time() - t0, 1), "rows_sha16": sha16(ROWS), "real_cells_sha16": sha16(REAL),
            "independence_before": sc, "independence_after": sc2, "numpy": np.__version__, "pandas": pd.__version__,
            "python": sys.version.split()[0], "finished": time.strftime("%Y-%m-%d %H:%M:%S %Z")}
    jdump(meta, out / "compute_meta.json")
    say(f"compute finished in {meta['seconds']} s")


def seeds_stage(out: Path, B: int, nseeds: int = 100) -> dict:
    """The success intervals of the examined candidates (against C2 and against P2) at the 100 other seeds, family and scene clusters
    (the 100-seed read-out of 0.4, applied to the success condition of 7.5)."""
    d = load_rows()
    d, _ = derive_roles(d)
    self_check_independence()
    fe = fit_everything(d)
    M = master_table(d, fe)
    tabs = t2_tables(M)
    mb = medians_block(tabs)
    scores = {c: mb["score"][c] for c in CANDS}
    chain = selection_chain(scores, lambda c: {"success": False, "guards_pass": False})       # who is examined: the same chain
    cands = chain["examined"]
    arms = cands + ["C2", "P2"]
    summ = {"candidates": cands, "n_seeds": nseeds, "B": B}
    for ckey in ("family", "scene"):
        order = cluster_order(tabs, ckey)
        rows = []
        for sd in OTHER_SEEDS[:nseeds]:
            med = boot_medians(tabs, ckey, order, ["ape_" + a for a in arms], sd, B)
            sc = {a: np.maximum.reduce([med[(t, "ape_" + a)] for t in tabs]) for a in arms}
            for c in cands:
                for comp in ("C2", "P2"):
                    lo, hi = ci95(sc[c] - sc[comp])
                    rows.append({"seed": sd, "cluster": ckey, "candidate": c, "comparator": comp, "diff": mb["score"][c] - mb["score"][comp],
                                 "lo": lo, "hi": hi, "upper_below_0": bool(hi < 0), "lower_above_0": bool(lo > 0),
                                 "excludes_0": bool(hi < 0 or lo > 0)})
            say(f"seeds {ckey}: seed {sd} done")
        df = pd.DataFrame(rows)
        df.to_csv(out / f"seeds_{ckey}.csv", index=False)
        summ[ckey] = {f"{c}|{comp}": {"upper_below_0": int(df[(df.candidate == c) & (df.comparator == comp)].upper_below_0.sum()),
                                      "excludes_0": int(df[(df.candidate == c) & (df.comparator == comp)].excludes_0.sum()),
                                      "hi_min": float(df[(df.candidate == c) & (df.comparator == comp)].hi.min()),
                                      "hi_max": float(df[(df.candidate == c) & (df.comparator == comp)].hi.max())}
                      for c in cands for comp in ("C2", "P2")}
    jdump(summ, out / "seeds_summary.json")
    sc2 = self_check_independence()
    say("seeds: written")
    return summ


# ================================================================================================================ stage: probe (exploratory)
def probe_grid_edges(out: Path, B: int = 2000) -> dict:
    """EXPLORATORY, not part of the check: several declared fits sit on the edge of their grid (L4 at t = 4.0, L5 at the lower edge of t,
    tp and g and the upper edge of w, L8 at the upper edge of w).  This reruns the leave-one-family-out score of L3, L4, L8 and L5 on
    wider grids (FIT rows only; no HOLD row, no validation row is read) to see how much of the stage's result the declared grids limit.
    Nothing here enters the verdict."""
    d = load_rows()
    d, _ = derive_roles(d)
    fit = d[d.role == "FIT"]
    fams, folds = build_folds(d)
    arrs = arrays_of(fit)
    vt = fit["Vt"].to_numpy(float)
    wide = {
        "L3_wide": ("L3", [(t, g) for t in [0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0, 6.0] for g in [0.0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40]]),
        "L4_wide": ("L4", [(t, w) for t in T1 + [5.0, 6.0, 8.0] for w in [0.25, 0.5, 0.75, 0.9]]),
        "L8_wide": ("L8", [(t, w) for t in T6 + [4.0, 5.0, 6.0] for w in [0.25, 0.5, 0.75, 0.9]]),
        "L5_wide": ("L5", [(t, tp, g, w) for t in [0.0, 1.0, 2.0, 3.0, 4.0, 6.0] for tp in [0.0, 1.0, 2.0, 3.0] for g in [0.0, 0.10, 0.20, 0.30]
                           for w in [0.5, 0.75, 0.9]]),
    }
    res = {}
    keep = {k: list(v) for k, v in GRIDS.items()}
    try:
        for tag, (name, grid) in wide.items():
            GRIDS[name] = grid
            r = fit_candidate(name, arrs, vt, folds, fams)
            t = fit[["capture", "sensor"]].copy()
            t["ape"] = ape_of(r["oof"], vt)
            m = {s: float(np.median(t[(t.capture == "T2") & (t.sensor == s)]["ape"])) for s in ("ip", "v3b")}
            res[tag] = {"n_grid": len(grid), "all_rows_params": dict(zip(PARAM_NAMES[name], grid[r["all_idx"]])), "T2_medians": m,
                        "score": max(m.values())}
            GRIDS[name] = keep[name]
    finally:
        for k, v in keep.items():
            GRIDS[k] = v
    jdump(res, out / "probe_grid_edges.json")
    say("probe: " + json.dumps({k: round(v["score"], 3) for k, v in res.items()}))
    return res


# ================================================================================================================ stage: compare
# From here on the committed files of stage 3 are read AS DATA and compared with the numbers of the compute stage above.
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


def flat(o, pre=""):
    """Leaves of nested dicts / lists as (path, value) pairs."""
    if isinstance(o, dict):
        for k, v in o.items():
            yield from flat(v, f"{pre}{k}.")
    elif isinstance(o, (list, tuple)):
        for i, v in enumerate(o):
            yield from flat(v, f"{pre}{i}.")
    else:
        yield pre[:-1], o


def _hist_add(h: dict, dev) -> None:
    """Count agreeing numbers by absolute difference: exactly equal, up to 1e-13, up to 1e-9 (the tolerance)."""
    dev = np.asarray(dev, float)
    h["exact"] += int((dev == 0).sum())
    h["le_1e-13"] += int(((dev > 0) & (dev <= 1e-13)).sum())
    h["le_1e-9"] += int((dev > 1e-13).sum())


def compare_frames(mine: pd.DataFrame, theirs: pd.DataFrame, keys: list, name: str, skip_cols=(), tol: float = TOL) -> dict:
    """Every numeric cell of `theirs` against `mine` on the common keys (cells that are NaN on both sides are not counted)."""
    mine, theirs = mine.copy(), theirs.copy()
    for df in (mine, theirs):
        for k in keys:
            df[k] = df[k].astype(str)
    mi, ti = mine.drop_duplicates(keys).set_index(keys), theirs.drop_duplicates(keys).set_index(keys)
    res = {"file": name, "rows_theirs": int(len(theirs)), "rows_mine": int(len(mine)), "keys": keys, "compared": 0, "agree": 0,
           "disagreements": [], "cols_not_in_mine": {}, "dup_keys_theirs": int(theirs.duplicated(keys).sum()),
           "dup_keys_mine": int(mine.duplicated(keys).sum()), "max_abs_dev": 0.0, "max_abs_dev_at": None, "loose": 0,
           "dev_hist": {"exact": 0, "le_1e-13": 0, "le_1e-9": 0}}
    only_t, only_m = ti.index.difference(mi.index), mi.index.difference(ti.index)
    res["n_rows_only_theirs"], res["n_rows_only_mine"] = int(len(only_t)), int(len(only_m))
    res["rows_only_theirs"] = [list(x) if isinstance(x, tuple) else [x] for x in only_t[:15]]
    common = ti.index.intersection(mi.index)
    for col in ti.columns:
        if col in skip_cols:
            continue
        if col not in mi.columns:
            n = int(ti.loc[common, col].notna().sum()) if pd.api.types.is_numeric_dtype(ti[col]) else 0
            if n:
                res["cols_not_in_mine"][col] = n
            continue
        tv, mv = ti.loc[common, col], mi.loc[common, col]
        if pd.api.types.is_numeric_dtype(tv) and pd.api.types.is_numeric_dtype(mv):
            a, b = tv.to_numpy(float), mv.to_numpy(float)
            both_nan = np.isnan(a) & np.isnan(b)
            keep = ~both_nan
            dev = np.abs(a - b)
            scale = np.maximum(1.0, np.maximum(np.abs(a), np.abs(b)))
            ok = (dev <= tol * scale) & ~(np.isnan(a) | np.isnan(b))
            ok |= (np.isinf(a) & np.isinf(b) & (a == b))
            n_c = int(keep.sum())
            res["compared"] += n_c
            res["agree"] += int((ok & keep).sum())
            fin = ok & keep & np.isfinite(dev)
            _hist_add(res["dev_hist"], dev[fin])
            res["dev_hist"]["exact"] += int((ok & keep & ~np.isfinite(dev)).sum())
            if fin.any():
                j = int(np.argmax(np.where(fin, dev, -1)))
                if dev[j] > res["max_abs_dev"]:
                    res["max_abs_dev"], res["max_abs_dev_at"] = float(dev[j]), [str(x) for x in (common[j] if isinstance(common[j], tuple) else (common[j],))] + [col]
            bad = np.where(keep & ~ok)[0]
            for j in bad[:200]:
                k = common[j]
                res["disagreements"].append({"key": [str(x) for x in (k if isinstance(k, tuple) else (k,))], "column": col,
                                             "theirs": None if np.isnan(a[j]) else float(a[j]), "mine": None if np.isnan(b[j]) else float(b[j])})
            res.setdefault("n_disagree_by_col", {})
            if len(bad):
                res["n_disagree_by_col"][col] = int(len(bad))
        else:
            for k in common:
                a, b = tv.loc[k], mv.loc[k]
                if (pd.isna(a) and pd.isna(b)):
                    continue
                res["compared"] += 1
                if str(a) == str(b):
                    res["agree"] += 1
                    res["dev_hist"]["exact"] += 1
                else:
                    res["disagreements"].append({"key": [str(x) for x in (k if isinstance(k, tuple) else (k,))], "column": col, "theirs": str(a), "mine": str(b)})
    res["n_disagree"] = res["compared"] - res["agree"]
    return res


def compare_pairs(pairs: list, name: str, tol: float = TOL) -> dict:
    """pairs: list of (label, theirs, mine) leaves."""
    res = {"file": name, "compared": 0, "agree": 0, "disagreements": [], "max_abs_dev": 0.0, "max_abs_dev_at": None,
           "dev_hist": {"exact": 0, "le_1e-13": 0, "le_1e-9": 0}}
    for label, t, m in pairs:
        if t is None or (isinstance(t, float) and math.isnan(t)):
            continue
        res["compared"] += 1
        if m is not None and _same(t, m, tol):
            res["agree"] += 1
            if _isnum(t) and not isinstance(t, bool):
                dv = abs(float(t) - float(m))
                _hist_add(res["dev_hist"], [dv])
                if dv > res["max_abs_dev"]:
                    res["max_abs_dev"], res["max_abs_dev_at"] = dv, label
            else:
                res["dev_hist"]["exact"] += 1
        else:
            res["disagreements"].append({"key": [label], "column": "", "theirs": t, "mine": m})
    res["n_disagree"] = res["compared"] - res["agree"]
    return res


S3 = STAGE3


def _rj(path):
    return json.loads(Path(path).read_text())


def _mine_csv(out: Path, name: str) -> pd.DataFrame:
    return pd.read_csv(out / name, float_precision="round_trip")


def cmp_core3(out: Path) -> list:
    th, mine = _rj(S3 / "core3.json"), _rj(out / "core.json")
    P = []
    sc = th["score"]
    for arm, tm in sc["table_medians"].items():
        for t, v in tm.items():
            P.append((f"table_medians.{arm}.{t}", v, mine["medians"]["table_median"][arm][t]))
        P.append((f"score.{arm}", sc["score"][arm], mine["medians"]["score"][arm]))
    for ck in ("family", "scene"):
        for arm, v in sc["score_ci"][ck].items():
            for k in ("score", "lo", "hi"):
                P.append((f"score_ci.{ck}.{arm}.{k}", v[k], mine["score_ci"][ck][arm][k]))
        for arm, tv in sc["table_ci"][ck].items():
            for t, v in tv.items():
                for k in ("median", "lo", "hi"):
                    P.append((f"table_ci.{ck}.{arm}.{t}.{k}", v[k], mine["table_ci"][ck][arm][t][k]))
        for pair, v in sc["diff"][ck].items():
            for k in ("diff", "lo", "hi"):
                P.append((f"diff.{ck}.{pair}.{k}", v[k], mine["pair_ci"][ck].get(pair, {}).get(k)))
    out_res = [compare_pairs(P, "core3.json: score block (medians, scores, intervals, paired differences)")]
    # guards of all eight candidates
    P = []
    for cand, g in th["guards"].items():
        mg = mine["guards_all"][cand]
        P.append((f"{cand}.ok", g["ok"], mg["pass_all"]))
        P.append((f"{cand}.g1.ok", g["g1"]["ok"], mg["g1"]["pass"]))
        P.append((f"{cand}.g1.limit", g["g1"]["limit"], 1.0))
        for s_, t in (("ip", "T2/ip"), ("v3b", "T2/v3b")):
            c = g["g1"]["cells"][s_]
            m = mg["g1"]["by_table"][t]
            for k, mk in (("n", "n"), ("cand", "cand"), ("r0", "R0"), ("diff", "diff"), ("ok", "pass")):
                P.append((f"{cand}.g1.{s_}.{k}", c[k], m[mk]))
        P.append((f"{cand}.g2.ok", g["g2"]["ok"], mg["g2"]["pass"]))
        P.append((f"{cand}.g2.limit", g["g2"]["limit"], 1.0))
        for k, mk in (("n", "n"), ("cand", "cand"), ("c1", "C1"), ("diff", "diff")):
            P.append((f"{cand}.g2.{k}", g["g2"][k], mg["g2"][mk]))
        P.append((f"{cand}.g3.ok", g["g3"]["ok"], mg["g3"]["pass"]))
        for s_, t in (("ip", "T2/ip"), ("v3b", "T2/v3b")):
            c = g["g3"]["cells"][s_]
            m = mg["g3"]["by_table"][t]
            for k, mk in (("n", "n"), ("cand_signed", "cand"), ("c2_signed", "C2"), ("ok", "pass")):
                P.append((f"{cand}.g3.{s_}.{k}", c[k], m[mk]))
        P.append((f"{cand}.g4.ok", g["g4"]["ok"], mg["g4"]["pass"]))
        for key, c in g["g4"]["cells"].items():
            lab, s_ = key.split("/")
            m = mg["g4"]["by_cell"][f"T2/{s_}|{lab}"]
            for k, mk in (("n", "n"), ("cand", "cand"), ("c2", "C2"), ("ok", "pass")):
                P.append((f"{cand}.g4.{key}.{k}", c[k], m[mk]))
    out_res.append(compare_pairs(P, "core3.json: guards of all eight candidates (g1 to g4 with their numbers)"))
    # success intervals
    P = []
    for ck, nm in (("family", "success_family"), ("scene", "success_scene")):
        for cand, v in th[nm].items():
            both = True
            for comp in ("C2", "P2"):
                m = mine["pair_ci"][ck][f"{cand}-{comp}"]
                for k in ("diff", "lo", "hi"):
                    P.append((f"{nm}.{cand}.{comp}.{k}", v[comp][k], m[k]))
                P.append((f"{nm}.{cand}.{comp}.pass", v[comp]["pass"], bool(m["hi"] < 0)))
                both = both and bool(m["hi"] < 0)
            P.append((f"{nm}.{cand}.pass", v["pass"], both))
    out_res.append(compare_pairs(P, "core3.json: success_family and success_scene (all eight candidates, C2 and P2)"))
    # guard 3 shares
    P = []
    for cand, v in th["guard3_shares"].items():
        for ck, cv in v.items():
            for s_, cell in cv.items():
                key = f"{ck}|{cand}|" + ("either" if s_ == "either" else f"T2/{s_}")
                m = mine["guard3_replicate_shares"][key]
                P.append((f"guard3_shares.{cand}.{ck}.{s_}.share_fail", cell["share_fail"], m["share_fail"]))
                P.append((f"guard3_shares.{cand}.{ck}.{s_}.n_valid", cell["n_valid"], m["n_valid"]))
    out_res.append(compare_pairs(P, "core3.json: guard-3 replicate shares (family and scene, per sensor and either)"))
    # misc
    P = [("first_selected", th["first_selected"], mine["selection_all8_once"]["picked"]), ("n_fit_rows", th["n_fit_rows"], mine["n_fit"]),
         ("n_validation_rows", th["n_validation_rows"], mine["validation"]["C_T2_ip"]["n"]), ("B", th["B"], mine["B"]),
         ("seeds.family", th["seeds"]["family"], mine["seeds"]["family"]), ("seeds.scene", th["seeds"]["scene"], mine["seeds"]["scene"])]
    for cand, lst in th["deployed"].items():
        names = PARAM_NAMES.get(cand, ("b",))
        vals = [mine["fit_all"][cand]["params"][n] for n in names] if cand != "P2" else [mine["fit_all"]["P2"]["b"]]
        for i, (a, b) in enumerate(zip(lst, vals)):
            P.append((f"deployed.{cand}.{i}", a, b))
        P.append((f"deployed.{cand}.len", len(lst), len(vals)))
    out_res.append(compare_pairs(P, "core3.json: misc (first selected, row counts, seeds, deployed numbers)"))
    return out_res


def cmp_fit3(out: Path) -> list:
    th = _rj(S3 / "fit3.json")
    fm, ft = _mine_csv(out, "fit_folds.csv"), _mine_csv(out, "folds.csv")
    mine = _rj(out / "core.json")
    P = []
    fams_mine = sorted(ft.family)
    for cand, c in th["candidates"].items():
        names = PARAM_NAMES.get(cand, ("b",))
        P.append((f"{cand}.param_names", list(c["param_names"]), list(names)))
        P.append((f"{cand}.n_fitted", c["n_fitted"], len(names)))
        for i, f in enumerate(c["folds"]):
            fam = f["family"]
            P.append((f"{cand}.fold{i}.family", fam, fams_mine[i]))
            mr = fm[(fm.candidate == cand) & (fm.family == fam)]
            frow = ft[ft.family == fam]
            for j, nm in enumerate(names):
                P.append((f"{cand}.{fam}.{nm}", f["params"][j], float(mr[nm].iloc[0]) if len(mr) else None))
            P.append((f"{cand}.{fam}.objective", f["objective"], float(mr["objective"].iloc[0]) if len(mr) else None))
            P.append((f"{cand}.{fam}.n_train", f["n_train"], int(frow.n_train.iloc[0]) if len(frow) else None))
            P.append((f"{cand}.{fam}.n_test", f["n_test"], int(frow.n_test.iloc[0]) if len(frow) else None))
        dep = c["deployed"]
        mine_dep = mine["fit_all"][cand]
        vals = [mine_dep["params"][n] for n in names] if cand != "P2" else [mine_dep["b"]]
        for j, a in enumerate(dep["params"]):
            P.append((f"{cand}.deployed.{j}", a, vals[j]))
        P.append((f"{cand}.deployed.objective", dep["objective"], mine_dep["objective"]))
        P.append((f"{cand}.deployed.n", dep["n"], mine["n_fit"]))
    return [compare_pairs(P, "fit3.json: fitted numbers per fold and on all FIT rows (eight candidates and P2)")]


def _mine_steps(mine: dict) -> list:
    return mine["chain"]["steps"]


def cmp_decision3(out: Path) -> list:
    th, mine = _rj(S3 / "decision3.json"), _rj(out / "core.json")
    exp, hold = _rj(out / "expectations.json"), _rj(out / "hold.json")
    seeds_f, seeds_s = _mine_csv(out, "seeds_family.csv"), _mine_csv(out, "seeds_scene.csv")
    scores = mine["medians"]["score"]
    P = []
    steps = _mine_steps(mine)
    examined_mine = [s["picked"] for s in steps]
    P.append(("chain.n_examined", len(th["chain"]["examined"]), len(steps)))
    P.append(("chain.max_examined", th["chain"]["max_examined"], 3))
    P.append(("chain.result_is_none", th["chain"]["result"] is None, mine["chain"]["passed"] is None))
    P.append(("result_is_none", th["result"] is None, mine["chain"]["passed"] is None))
    P.append(("sentence.examined", "(" + ", ".join(th["chain"]["examined"][i]["candidate"] for i in range(len(th["chain"]["examined"]))) + ")",
              "(" + ", ".join(examined_mine) + ")"))
    P.append(("sentence.text_contains_none_passed_and_stand",
              ("none passed" in th["sentence"]) and ("C1 and C2 stand as stage 1 left them" in th["sentence"]) and th["sentence"].startswith("No layer arm"),
              ("none passed" in mine["final_sentence"]) and ("C1 and C2 stand as stage 1 left them" in mine["final_sentence"]) and mine["final_sentence"].startswith("No layer arm")))
    done = []
    for i, ex in enumerate(th["chain"]["examined"]):
        if i >= len(steps):
            P.append((f"examined{i}.missing_in_mine", True, False))
            continue
        st = steps[i]
        remaining = [c for c in LIST_ORDER if c not in done]
        best_name = min(remaining, key=lambda c: (scores[c], LIST_ORDER.index(c)))
        P.append((f"examined{i}.candidate", ex["candidate"], st["picked"]))
        P.append((f"examined{i}.score", ex["score"], st["score"]))
        P.append((f"examined{i}.n_fitted", ex["n_fitted"], NFIT[st["picked"]]))
        P.append((f"examined{i}.best_remaining", ex["best_remaining"], best_name))
        P.append((f"examined{i}.best_remaining_score", ex["best_remaining_score"], scores[best_name]))
        P.append((f"examined{i}.window", list(ex["window"]), list(st["window"])))
        P.append((f"examined{i}.remaining_before", list(ex["remaining_before"]), remaining))
        for comp in ("C2", "P2"):
            m = st["ci"]["family"][comp]
            for k in ("lo", "hi"):
                P.append((f"examined{i}.success.{comp}.{k}", ex["success"][comp][k], m[k]))
            P.append((f"examined{i}.success.{comp}.diff", ex["success"][comp]["diff"], st["diff_" + comp]))
            P.append((f"examined{i}.success.{comp}.pass", ex["success"][comp]["pass"], bool(m["hi"] < 0)))
        P.append((f"examined{i}.success_pass", ex["success_pass"], st["success"]))
        for g in ("g1", "g2", "g3", "g4"):
            P.append((f"examined{i}.guards_pass.{g}", ex["guards_pass"][g], st["guards"][g]["pass"]))
        P.append((f"examined{i}.all_guards_pass", ex["all_guards_pass"], st["guards_pass"]))
        P.append((f"examined{i}.passes", ex["passes"], bool(st["success"] and st["guards_pass"])))
        failed = ([] if st["success"] else ["success"]) + [g for g in ("g1", "g2", "g3", "g4") if not st["guards"][g]["pass"]]
        P.append((f"examined{i}.outcome", ex["outcome"], "fails: " + ", ".join(failed) if failed else "passes"))
        done.append(st["picked"])
    P.append(("hold_target.candidate", th["hold_target"]["candidate"], hold["best_scoring_candidate_oof"]))
    P.append(("hold_target.label", th["hold_target"]["label"], "not selected" if mine["chain"]["passed"] is None else "selected"))
    # seeds_100
    for ck, df in (("family", seeds_f), ("scene", seeds_s)):
        for pair, v in th["seeds_100"][ck].items():
            c, comp = pair.split("-")
            sub = df[(df.candidate == c) & (df.comparator == comp)]
            P.append((f"seeds_100.{ck}.{pair}.n_seeds", v["n_seeds"], int(len(sub))))
            P.append((f"seeds_100.{ck}.{pair}.upper_below_0", v["upper_below_0"], int(sub.upper_below_0.sum())))
            P.append((f"seeds_100.{ck}.{pair}.hi_max", v["hi_max"], float(sub.hi.max())))
            P.append((f"seeds_100.{ck}.{pair}.hi_min", v["hi_min"], float(sub.hi.min())))
            P.append((f"seeds_100.{ck}.{pair}.lo_max", v["lo_max"], float(sub.lo.max())))
    # expectations
    vocab = {"holds": "held", "fails": "failed", "condition not met": "condition not met", "held": "held", "failed": "failed"}
    for e in th["expectations"]:
        mv = exp["verdicts"][e["id"]]
        P.append((f"expectations.{e['id']}.verdict", e["verdict"], vocab[mv]))
    f = th["facts_for_expectations"]
    fit_th = _rj(S3 / "fit3.json")
    fm = _mine_csv(out, "fit_folds.csv")
    for i, fo in enumerate(fit_th["candidates"]["L1"]["folds"]):
        mr = fm[(fm.candidate == "L1") & (fm.family == fo["family"])]
        P.append((f"facts.l1_fold_t.{i}", f["l1_fold_t"][i], float(mr["t"].iloc[0])))
    for arm, v in f["scores"].items():
        P.append((f"facts.scores.{arm}", v, scores[arm]))
    for s_, bv in f["band_medians"].items():
        for band, av in bv.items():
            for arm, v in av.items():
                P.append((f"facts.band_medians.{s_}.{band}.{arm}", v, mine["bands"][f"T2/{s_}|{band}|{arm}"]["median_ape"]))
    P.append(("facts.first_selected", f["first_selected"], mine["selection_all8_once"]["picked"]))
    for s_ in ("ip", "v3b"):
        sa = exp["g"]["S_over_A"][f"T2/{s_}"]
        n_all = mine["T2_FIT_rows"][f"T2/{s_}"]
        P.append((f"facts.sa.{s_}.median_below", f["sa"][s_]["median_below"], sa["median_SA_below20"]))
        P.append((f"facts.sa.{s_}.median_rest", f["sa"][s_]["median_rest"], sa["median_SA_rest"]))
        P.append((f"facts.sa.{s_}.n_below", f["sa"][s_]["n_below"], sa["n_below20"]))
        P.append((f"facts.sa.{s_}.n_rest", f["sa"][s_]["n_rest"], n_all - sa["n_below20"]))
    real = _rj(out / "real.json")["summary"]
    P.append(("facts.real.median_d_carve", f["real"]["median_d_carve"], real["median_d_carve_mm"]))
    P.append(("facts.real.sim_d_carve_ge80_ip", f["real"]["sim_d_carve_ge80_ip"], real["simulated_ge80"]["T2/ip"]["median_d_carve_mm"]))
    P.append(("facts.real.median_l1_signed", f["real"]["median_l1_signed"], real["median_signed"]["L1"]))
    return [compare_pairs(P, "decision3.json: chain, success and guard flags and numbers, seeds_100, expectations, facts")]


def cmp_hold3_json(out: Path) -> list:
    th, mine = _rj(S3 / "hold3.json"), _rj(out / "hold.json")
    core = _rj(out / "core.json")
    P = []
    sc = th["score"]
    for arm, tm in sc["table_medians"].items():
        for t, v in tm.items():
            P.append((f"table_medians.{arm}.{t}", v, mine["medians"]["table_median"][arm][t]))
        P.append((f"score.{arm}", sc["score"][arm], mine["medians"]["score"][arm]))
    for ck in ("family", "scene"):
        for arm, v in sc["score_ci"][ck].items():
            for k in ("score", "lo", "hi"):
                P.append((f"score_ci.{ck}.{arm}.{k}", v[k], mine["score_ci"][ck][arm][k]))
        for arm, tv in sc["table_ci"][ck].items():
            for t, v in tv.items():
                for k in ("median", "lo", "hi"):
                    P.append((f"table_ci.{ck}.{arm}.{t}.{k}", v[k], mine["table_ci"][ck][arm][t][k]))
        for pair, v in sc["diff"][ck].items():
            for k in ("diff", "lo", "hi"):
                P.append((f"diff.{ck}.{pair}.{k}", v[k], mine["pair_ci"][ck].get(pair, {}).get(k)))
    for cand, lst in th["deployed"].items():
        names = PARAM_NAMES.get(cand, ("b",))
        vals = [core["fit_all"][cand]["params"][n] for n in names] if cand != "P2" else [core["fit_all"]["P2"]["b"]]
        for i, (a, b) in enumerate(zip(lst, vals)):
            P.append((f"deployed.{cand}.{i}", a, b))
    for cell, n in th["n_hold_items_by_cell"].items():
        P.append((f"n_hold_items_by_cell.{cell}", n, mine["n_hold_rows_by_cell"][cell]))
    P.append(("n_hold_items_D", th["n_hold_items_D"], mine["n_old_hold_rows"]))
    return [compare_pairs(P, "hold3.json: HOLD read-out (L3, R0, C2, C1, P2: scores, intervals, paired differences, deployed numbers)")]



def cmp_real3(out: Path) -> list:
    th = _rj(S3 / "real3.json")
    mine, df = _rj(out / "real.json"), _mine_csv(out, "real_mine.csv")
    sm = mine["summary"]
    P = []
    for i, c in enumerate(th["per_cell"]):
        r = df.iloc[i]
        P += [(f"cell{i}.scan", c["scan"], str(r["scan"])), (f"cell{i}.item", c["item"], r["item"])]
        for k, mk in (("truth_ml", "truth_ml"), ("area_cm2", "area_cm2"), ("sigma_mm", "sigma_mm"), ("d_carve_mm", "d_carve_mm"),
                      ("d_plane_mm", "d_plane_mm"), ("l1_removed_pct_of_truth", "L1_removes_pct_of_truth")):
            P.append((f"cell{i}.{k}", c[k], float(r[mk])))
        for arm in ("R0", "C2", "C1", "P2", "L1", "L2", "L3", "L4", "L5"):
            for sfx, mk in (("ml", "V_"), ("ape", "ape_"), ("signed", "sg_")):
                if f"{arm}_{sfx}" in c:
                    P.append((f"cell{i}.{arm}_{sfx}", c[f"{arm}_{sfx}"], float(r[f"{mk}{arm}"])))
    for arm, v in th["arms"].items():
        P.append((f"arms.{arm}.median_ape", v["median_ape"], sm["median_ape"][arm]))
        P.append((f"arms.{arm}.median_signed", v["median_signed"], sm["median_signed"][arm]))
        P.append((f"arms.{arm}.mean_ape", v["mean_ape"], sm["mean_ape"][arm]))
    P.append(("median_d_carve_mm", th["median_d_carve_mm"], sm["median_d_carve_mm"]))
    P.append(("median_d_plane_mm", th["median_d_plane_mm"], sm["median_d_plane_mm"]))
    for s_ in ("ip", "v3b"):
        P.append((f"sim_d_carve_ge80_mm.{s_}", th["sim_d_carve_ge80_mm"][s_], sm["simulated_ge80"][f"T2/{s_}"]["median_d_carve_mm"]))
        P.append((f"sim_d_plane_ge80_mm.{s_}", th["sim_d_plane_ge80_mm"][s_], sm["simulated_ge80"][f"T2/{s_}"]["median_d_plane_mm"]))
    P.append(("median_l1_removed_pct", th["median_l1_removed_pct"], float(np.median(df["L1_removes_pct_of_truth"]))))
    P.append(("seen", th["seen"], sm["seen_by_reading_8"]))
    P.append(("seen_fraction (the declared threshold of reading 8)", th["seen_fraction"], 0.5))
    for cand, lst in th["deployed"].items():
        names = PARAM_NAMES.get(cand, ("b",))
        vals = [sm["all_rows_params"][cand][n] for n in names] if cand != "P2" else [_rj(out / "core.json")["fit_all"]["P2"]["b"]]
        for j, (a, b) in enumerate(zip(lst, vals)):
            P.append((f"deployed.{cand}.{j}", a, b))
    return [compare_pairs(P, "real3.json: four real cells (d of carve and plane closing, every arm, medians, deployed numbers)")]


def cmp_strata3(out: Path) -> list:
    st = _mine_csv(out, "strata_mine.csv.gz")
    base = st[st.arm == "R0"].set_index(["unit", "kind", "stratum"])["median_ape"]
    st["d_median_vs_R0"] = [float(m - base.loc[(u, k, s)]) for u, k, s, m in zip(st.unit, st.kind, st.stratum, st.median_ape)]
    mine = st.rename(columns={"kind": "by", "stratum": "group"})
    th = pd.read_csv(S3 / "strata3.csv", float_precision="round_trip")
    r = compare_frames(mine, th, ["unit", "by", "group", "arm"], "strata3.csv (units x bands, gate path, neighbours x 12 arms)")
    return [r]


def cmp_plates3(out: Path) -> list:
    th = pd.read_csv(S3 / "plates3.csv", float_precision="round_trip")
    return [compare_frames(_mine_csv(out, "plates_mine.csv"), th, ["unit", "group", "arm"], "plates3.csv (per-plate totals)")]


def cmp_thickness3(out: Path) -> list:
    th = pd.read_csv(S3 / "thickness3.csv", float_precision="round_trip")
    m = _mine_csv(out, "thickness_mine.csv")
    m = m[m.unit.isin(["FIT_T2_ip", "FIT_T2_v3b"])].copy()
    m["sensor"] = m.unit.str.replace("FIT_T2_", "", regex=False)
    return [compare_frames(m, th, ["sensor", "band", "dish", "arm"], "thickness3.csv (d by sensor, band, dish flag, arm)")]


def cmp_layer3(out: Path) -> list:
    th = pd.read_csv(S3 / "layer3.csv", float_precision="round_trip")
    m = _mine_csv(out, "layer_mine.csv")
    return [compare_frames(m, th, ["sensor", "quantity", "bin"], "layer3.csv (d against s, height, S / A, dish flag, neighbours)")]


def cmp_seeds3(out: Path) -> list:
    res = []
    for ck in ("family", "scene"):
        th = pd.read_csv(S3 / f"seeds3_{ck}.csv", float_precision="round_trip")
        m = _mine_csv(out, f"seeds_{ck}.csv")
        m["pair"] = m["candidate"] + "-" + m["comparator"]
        res.append(compare_frames(m, th, ["seed", "cluster", "pair"], f"seeds3_{ck}.csv (100 seeds x 6 pairs)"))
    thj = _rj(S3 / "seeds3.json")
    P = []
    for ck in ("family", "scene"):
        m = _mine_csv(out, f"seeds_{ck}.csv")
        for pair, v in thj[ck].items():
            c, comp = pair.split("-")
            sub = m[(m.candidate == c) & (m.comparator == comp)]
            P += [(f"{ck}.{pair}.n_seeds", v["n_seeds"], int(len(sub))), (f"{ck}.{pair}.upper_below_0", v["upper_below_0"], int(sub.upper_below_0.sum())),
                  (f"{ck}.{pair}.hi_max", v["hi_max"], float(sub.hi.max())), (f"{ck}.{pair}.hi_min", v["hi_min"], float(sub.hi.min())),
                  (f"{ck}.{pair}.lo_max", v["lo_max"], float(sub.lo.max()))]
    P.append(("candidates", list(thj["candidates"]), _rj(out / "seeds_summary.json")["candidates"]))
    P.append(("B", thj["B"], _rj(out / "seeds_summary.json")["B"]))
    P.append(("seeds", list(thj["seeds"]), OTHER_SEEDS))
    res.append(compare_pairs(P, "seeds3.json (per pair: n seeds, upper end below 0, extremes)"))
    return res


def cmp_oof3(out: Path) -> list:
    th = pd.read_csv(S3 / "oof3.csv.gz", float_precision="round_trip")
    m = _mine_csv(out, "oof.csv.gz")
    m = m.rename(columns={"V_" + a: a for a in ARMS})
    return [compare_frames(m, th, ["celltag", "scene", "item_id"], "oof3.csv.gz (out-of-fold volume of every FIT row, 12 arms)")]


def cmp_identity(out: Path) -> list:
    th = _rj(S3 / "identity.json")
    part, core = _rj(out / "partners.json"), _rj(out / "core.json")
    P = [("n_fit_rows", th["n_fit_rows"], core["n_fit"]), ("n_fit_rows_published", th["n_fit_rows_published"], core["n_fit"]),
         ("folds.n_folds", th["folds"]["n_folds"], core["n_folds"]), ("folds.n_folds_published", th["folds"]["n_folds_published"], core["n_folds"]),
         ("control.folds_whose_size_differs", th["control_without_the_scene_rule"]["folds_whose_size_differs_from_the_published"],
          core["control_folds_differ_if_only_family_left_out"])]
    dep = th["deployed"]
    P += [("deployed.P2.b", dep["P2"]["b"], core["fit_all"]["P2"]["b"]), ("deployed.P2.b_published", dep["P2"]["b_published"], core["fit_all"]["P2"]["b"]),
          ("deployed.P2.objective", dep["P2"]["objective"], core["fit_all"]["P2"]["objective"]),
          ("deployed.P2.objective_published", dep["P2"]["objective_published"], core["fit_all"]["P2"]["objective"]),
          ("deployed.P4.tau", dep["P4"]["tau"], part["p4_all_rows"]["tau"]), ("deployed.P4.k", dep["P4"]["k"], part["p4_all_rows"]["k"]),
          ("deployed.P4.tau_published", dep["P4"]["tau_published"], part["p4_all_rows"]["tau"]),
          ("deployed.P4.k_published", dep["P4"]["k_published"], part["p4_all_rows"]["k"]),
          ("deployed.P4.objective", dep["P4"]["objective"], part["p4_all_rows"]["objective"]),
          ("deployed.P4.objective_published", dep["P4"]["objective_published"], part["p4_all_rows"]["objective"])]
    # the 25 score columns of P0, P2, P4 (this module's and the study's published, both against mine)
    for arm, v in th["scores"].items():
        for col, cv in v["columns"].items():
            mv = _identity_col(part, arm, col)
            P.append((f"scores.{arm}.{col}.mine", cv["mine"], mv))
            P.append((f"scores.{arm}.{col}.published", cv["published"], mv))
    # per-fold parameters of P2 and P4
    fm = _mine_csv(out, "fit_folds.csv")
    for e in th["per_fold_parameters"]["P2"]:
        r = fm[(fm.candidate == "P2") & (fm.family == e["family"])]
        P.append((f"per_fold.P2.{e['family']}.b", e["b"], float(r["b"].iloc[0]) if len(r) else None))
    for e in th["per_fold_parameters"]["P4"]:
        fam = e["family"]
        P.append((f"per_fold.P4.{fam}.tau", e["tau"], part["p4_fold_params"].get(fam, [None, None])[0]))
        P.append((f"per_fold.P4.{fam}.k", e["k"], part["p4_fold_params"].get(fam, [None, None])[1]))
        P.append((f"per_fold.P4.{fam}.objective", e["objective"], part["p4_fold_objective"].get(fam)))
    rs = th["rows_summary"]
    d = load_rows()
    d, info = derive_roles(d)
    P += [("rows_summary.rows_collected", rs["rows_collected"], int(len(d))), ("rows_summary.rows_hold_family", rs["rows_hold_family"], int(d.hold_mine.sum())),
          ("rows_summary.rows_usable", rs["rows_usable"], int((~d.hold_mine).sum())), ("rows_summary.fit_rows", rs["fit_rows"], int((d.role == "FIT").sum())),
          ("rows_summary.fit_families", rs["fit_families"], int(d[d.role == "FIT"].family.nunique())),
          ("rows_summary.hold_families", list(rs["hold_families"]), list(HOLD_FAMILIES))]
    for cell, v in rs["cells"].items():
        g = d[d.celltag == cell]
        P += [(f"rows_summary.{cell}.collected", v["collected"], int(len(g))), (f"rows_summary.{cell}.hold", v["hold"], int(g.hold_mine.sum())),
              (f"rows_summary.{cell}.usable", v["usable"], int((~g.hold_mine).sum())),
              (f"rows_summary.{cell}.plates", v["plates"], int(g[~g.hold_mine].scene.nunique())),
              (f"rows_summary.{cell}.families", v["families"], int(g[~g.hold_mine].family.nunique()))]
    return [compare_pairs(P, "identity.json (counts, P2 and P4 numbers on all FIT rows, the 75 score columns, per-fold P2 and P4 numbers, row summary)")]


def _identity_col(part: dict, arm: str, col: str):
    sci, tci, pci = part["score_ci"], part["table_ci"], part["pair_ci"]
    def pair(x, y, ck):
        if x == y:
            return {"diff": 0.0, "lo": 0.0, "hi": 0.0}
        return pci[ck][f"{x}-{y}"]
    if col == "score":
        return part["medians"]["score"][arm]
    if col in ("score_fam_lo", "score_fam_hi", "score_scn_lo", "score_scn_hi"):
        ck = "family" if "fam" in col else "scene"
        return sci[ck][arm]["lo" if col.endswith("lo") else "hi"]
    for t in ("T2/ip", "T2/v3b"):
        if col == t:
            return part["medians"]["table_median"][arm][t]
        if col.startswith(t + "_"):
            ck = "family" if "_fam_" in col else "scene"
            return tci[ck][arm][t]["lo" if col.endswith("lo") else "hi"]
    for comp in ("P0", "P2"):
        if col == f"d_{comp}":
            return pair(arm, comp, "family")["diff"]
        if col.startswith(f"d_{comp}_"):
            ck = "family" if "_fam_" in col else "scene"
            return pair(arm, comp, ck)["lo" if col.endswith("lo") else "hi"]
    return None


def cmp_readout3(out: Path) -> list:
    th = _rj(S3 / "readout3.json")
    exp = _rj(out / "expectations.json")
    core = _rj(out / "core.json")
    st = _mine_csv(out, "strata_mine.csv.gz")
    P = []
    for s_ in ("ip", "v3b"):
        sa = exp["g"]["S_over_A"][f"T2/{s_}"]
        v = th["sa"][s_]
        P += [(f"sa.{s_}.median_below", v["median_below"], sa["median_SA_below20"]), (f"sa.{s_}.median_rest", v["median_rest"], sa["median_SA_rest"]),
              (f"sa.{s_}.n_below", v["n_below"], sa["n_below20"]), (f"sa.{s_}.n_rest", v["n_rest"], core["T2_FIT_rows"][f"T2/{s_}"] - sa["n_below20"])]
    for u, n in th["units"].items():
        r = st[(st.unit == u) & (st.kind == "all") & (st.arm == "R0")]
        P.append((f"units.{u}", n, int(r["n"].iloc[0]) if len(r) else None))
    return [compare_pairs(P, "readout3.json (S / A medians below 20 mL and above, unit sizes)")]


def cmp_hold_csvs(out: Path) -> list:
    res = []
    st = _mine_csv(out, "strata_mine.csv.gz")
    base = st[st.arm == "R0"].set_index(["unit", "kind", "stratum"])["median_ape"]
    st["d_median_vs_R0"] = [float(m - base.loc[(u, k, s)]) for u, k, s, m in zip(st.unit, st.kind, st.stratum, st.median_ape)]
    hs = st[st.unit.str.startswith("HOLD_")].copy()
    hs["unit"] = hs.unit.str.replace("HOLD_", "", regex=False)
    cols_drop = ["kind", "stratum"]
    for name, kind, gname in (("hold3_cells.csv", "all", None), ("hold3_band.csv", "band", "band"), ("hold3_path.csv", "path", "path")):
        th = pd.read_csv(S3 / name, float_precision="round_trip")
        m = hs[hs.kind == kind].copy()
        if gname is None:
            res.append(compare_frames(m, th, ["unit", "arm"], name))
        else:
            m = m.rename(columns={"stratum": gname})
            res.append(compare_frames(m, th, ["unit", gname, "arm"], name))
    pl = _mine_csv(out, "plates_mine.csv")
    pl_h = pl[pl.unit.str.startswith("HOLD_")].copy()
    pl_h["unit"] = pl_h.unit.str.replace("HOLD_", "", regex=False)
    res.append(compare_frames(pl_h, pd.read_csv(S3 / "hold3_plates.csv", float_precision="round_trip"), ["unit", "group", "arm"], "hold3_plates.csv"))
    pa = _mine_csv(out, "hold_plates_allitems_mine.csv")
    pa["unit"] = pa.unit.str.replace("ALLITEMS_", "", regex=False)
    res.append(compare_frames(pa, pd.read_csv(S3 / "hold3_plates_all_items.csv", float_precision="round_trip"), ["unit", "group", "arm"], "hold3_plates_all_items.csv"))
    th_m = _mine_csv(out, "thickness_mine.csv")
    th_m = th_m[th_m.unit.str.startswith("HOLD_A_T2_")].copy()
    th_m["unit"] = th_m.unit.str.replace("HOLD_", "", regex=False)
    res.append(compare_frames(th_m, pd.read_csv(S3 / "hold3_thickness.csv", float_precision="round_trip"), ["unit", "band", "dish", "arm"], "hold3_thickness.csv"))
    hold = _rj(out / "hold.json")
    D = pd.read_csv(S3 / "hold3_D_items.csv", float_precision="round_trip")
    rows = []
    for it in hold["old_hold_items"]:
        r = {"celltag": it["celltag"], "scene": it["scene"], "item_id": it["item_id"], "true_vol_ml": it["Vt"]}
        for a in ("L3", "R0", "C2", "C1", "P2"):
            r[a], r["ape_" + a] = it["V_" + a], it["ape_" + a]
        rows.append(r)
    res.append(compare_frames(pd.DataFrame(rows), D, ["celltag", "scene", "item_id"], "hold3_D_items.csv"))
    return res



def cmp_layer3_alt(out: Path) -> list:
    th = pd.read_csv(S3 / "layer3.csv", float_precision="round_trip")
    return [compare_frames(_mine_csv(out, "layer_mine_plate_quartiles.csv"), th, ["sensor", "quantity", "bin"],
                           "ALT layer3.csv with the quartiles of s taken over the per-plate values")]


def cmp_allitems_alt(out: Path) -> list:
    pa = _mine_csv(out, "hold_plates_allitems_allrows_mine.csv")
    pa["unit"] = pa.unit.str.replace("ALLITEMS_", "", regex=False)
    return [compare_frames(pa, pd.read_csv(S3 / "hold3_plates_all_items.csv", float_precision="round_trip"), ["unit", "group", "arm"],
                           "ALT hold3_plates_all_items.csv with the all-rows numbers for every item (FIT items not out of fold)")]


def cmp_layer3_alt_upper(out: Path) -> list:
    th = pd.read_csv(S3 / "layer3.csv", float_precision="round_trip")
    return [compare_frames(_mine_csv(out, "layer_mine_edge_upper.csv"), th, ["sensor", "quantity", "bin"],
                           "ALT layer3.csv with a value equal to a quartile cut point put in the upper bin")]


ALT_COMPARATORS = [("ALT layer3", cmp_layer3_alt), ("ALT layer3 edge upper", cmp_layer3_alt_upper), ("ALT hold3_plates_all_items", cmp_allitems_alt)]


ALL_COMPARATORS = [("core3.json", cmp_core3), ("fit3.json", cmp_fit3), ("decision3.json", cmp_decision3), ("hold3.json", cmp_hold3_json),
                   ("real3.json", cmp_real3), ("strata3.csv", cmp_strata3), ("plates3.csv", cmp_plates3), ("thickness3.csv", cmp_thickness3),
                   ("layer3.csv", cmp_layer3), ("seeds3", cmp_seeds3), ("oof3.csv.gz", cmp_oof3), ("identity.json", cmp_identity),
                   ("readout3.json", cmp_readout3), ("hold3_*.csv", cmp_hold_csvs)]


def compare_stage(out: Path, only=None, tag: str = "compare") -> dict:
    """Reads the committed files as data, compares every number that the compute stage re-derived, writes compare.json."""
    sc = self_check_independence()
    results = []
    for name, fn in ALL_COMPARATORS:
        if only and name not in only:
            continue
        try:
            rs = fn(out)
        except Exception as e:                                                # noqa: BLE001
            rs = [{"file": name, "error": repr(e)[:400], "compared": 0, "agree": 0, "n_disagree": 0, "disagreements": []}]
        for r in rs:
            say(f"{r['file'][:70]:70s} compared {r.get('compared', 0):6d} agree {r.get('agree', 0):6d} disagree {r.get('n_disagree', 0):5d}"
                + (f" ERROR {r['error']}" if "error" in r else ""))
        results += rs
    alt = []
    for name, fn in ALT_COMPARATORS:
        if only and name not in only:
            continue
        try:
            rs = fn(out)
        except Exception as e:                                                # noqa: BLE001
            rs = [{"file": name, "error": repr(e)[:400], "compared": 0, "agree": 0, "n_disagree": 0, "disagreements": []}]
        for r in rs:
            say(f"{r['file'][:70]:70s} compared {r.get('compared', 0):6d} agree {r.get('agree', 0):6d} disagree {r.get('n_disagree', 0):5d}"
                + (f" ERROR {r['error']}" if "error" in r else ""))
        alt += rs
    tot = {"compared": sum(r.get("compared", 0) for r in results), "agree": sum(r.get("agree", 0) for r in results),
           "disagree": sum(r.get("n_disagree", 0) for r in results)}
    summary = {"tolerance": "|a - b| <= 1e-9 max(1, |a|, |b|)", "totals": tot, "files": results, "alternative_readings_of_the_committed_tables": alt,
               "independence": sc}
    jdump(summary, out / f"{tag}.json")
    say(f"TOTAL compared {tot['compared']} agree {tot['agree']} disagree {tot['disagree']}")
    return summary


# ================================================================================================================ stage: report
def _f(x, nd=2):
    if x is None:
        return "-"
    if isinstance(x, bool):
        return "yes" if x else "no"
    if isinstance(x, (int, np.integer)):
        return str(int(x))
    return f"{float(x):.{nd}f}"


def _md(headers: list, rows: list) -> str:
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(c) for c in r) + " |")
    return "\n".join(out)


def write_report(out: Path) -> None:
    core, var, exp = _rj(out / "core.json"), _rj(out / "variants.json"), _rj(out / "expectations.json")
    real, hold, seeds = _rj(out / "real.json"), _rj(out / "hold.json"), _rj(out / "seeds_summary.json")
    part, meta = _rj(out / "partners.json"), _rj(out / "compute_meta.json")
    cmp_, first = _rj(out / "compare.json"), _rj(out / "compare_first_run.json")
    probe = _rj(out / "probe_grid_edges.json") if (out / "probe_grid_edges.json").exists() else {}
    pl = _mine_csv(out, "plates_mine.csv")
    med = core["medians"]
    tot, tot1 = cmp_["totals"], first["totals"]
    alt = cmp_.get("alternative_readings_of_the_committed_tables", [])
    steps = core["chain"]["steps"]
    L = []
    A = L.append
    A("# Independent re-derivation of full plates, stage 3: the layer (checker report)\n")
    A(f"Generated {time.strftime('%Y-%m-%d %H:%M:%S %Z')} by `pipeline/tools/fullplates_indep3.py` (stages `compute`, `seeds`, `compare`, `report`; the probe is exploratory). "
      f"All outputs are in `results/fullplates/indep_stage3/`. numpy {meta['numpy']}, pandas {meta['pandas']}, python {meta['python']}; compute stage {meta['seconds']} s at B = {meta['B']}.\n")
    A("## Verdict\n")
    A(f"**The verdict of the stage is reproduced from the declaration and the rows: {core['final_sentence']}** My own code examines L3, L4, L5 in that order, with the same "
      f"scores, the same failures (success against C2 and guard 2 for all three, guard 4 also for L4) and no pass.\n")
    mx_dev = max(r.get("max_abs_dev", 0.0) for r in cmp_["files"])
    A(f"**{tot['compared']} committed numbers (and flags, names and lists) were compared with my own: {tot['agree']} agree to 1e-9 "
      f"(|a - b| <= 1e-9 max(1, |a|, |b|); the largest deviation of an agreeing number is {mx_dev:.1e}, so no number agrees only at a looser tolerance), {tot['disagree']} disagree.** "
      f"None of the {tot['disagree']} is an arithmetic error: they are two read-outs where the declaration leaves a convention open and the committed table follows the other one "
      f"(section 10): the quartile bins of `layer3.csv` (21 numbers; a value equal to a cut point goes to the upper bin there, to the lower in my first reading) and `hold3_plates_all_items.csv` "
      f"(49 numbers; the committed table scores the FIT items of the plate with the numbers fitted on all FIT rows, I used the out-of-fold ones that 8.3 item 3 gives for FIT rows; its caption does not say which). "
      f"With the other reading of each point all of their numbers agree (the alternative-reading lines of section 10). "
      f"My first comparison had {tot1['disagree']} differences, {tot1['disagree'] - tot['disagree']} of them my own reading of the 1 mL floor of P2 (section 10).\n")
    A("The verdict does not change under any single one of the 19 alternative readings I ran (section 11). It rests on two independent mechanisms, and flips only if both are given up "
      "together (V20): the success interval against C2 (upper end positive for all three examined candidates, at 100 of 100 other seeds) and guard 2 (validation plates against C1, "
      "limit 1.0, candidates +1.86, +2.14, +2.54).\n")

    A("## 0. What was read, in which order\n")
    A("* Read before any number existed: `docs/FULL_PLATES.md` lines 1 to 80 (section 0), 1596 to 1805 (6A, 7 with 7.9 and 7.10, 8) and 2617 to 2678 (section 12, including its generated "
      "block of file names and hashes); `docs/SIZE_POLICY.md` lines 1 to 96 (sections 0.1 to 0.11: more than the 0.4 to 0.8 I was given); `pipeline/tools/fullplates_indep.py` and "
      "`results/fullplates/indep_stage1/report.md` (the stage-1 check). **A slip in the read window:** lines 1795 to 1805 belong to section 9 and showed the first lines of the "
      "real-cell transfer block (a median d of the carve of 0.38 mm; kiwi 2.51 and sweet potato 0.90 mm in the first scan). Those are plain arithmetic of the four rows of `real_cells3.csv` "
      "(d = 10 (V - Vt) / A), nothing was chosen from them, and I re-derived them from the rows.")
    A("* Not read, not imported: `pipeline/eval/fullplates_layer.py`, its tests, `pipeline/tools/fullplates_layer_mutants.py`, `STATUS_stage3.md`, `eval.size_policy`, `eval.size_policy_study`, "
      "`eval.fullplates_blend`. The tool installs an import hook that refuses these names and a self-check (run at the start and end of every stage, recorded in `compute_meta.json` and "
      "`compare.json`) that fails if one of them is in `sys.modules` or imported in the tool's own source: both passed. Only numpy and pandas are used.")
    A("* Inputs of `compute` and `seeds`: `rows_slim3.csv.gz` (sha256 first 16 `" + meta["rows_sha16"] + "`) and `real_cells3.csv` (`" + meta["real_cells_sha16"] + "`). "
      "The 11 HOLD family names are those of SIZE_POLICY 0.4 (typed into the tool; the file's `hold` flag disagrees with my own derivation on " + str(core["rows_info"]["flag_disagrees_with_mine"]) + " rows).")
    A("* **Order kept:** my `compute` outputs (core, folds, fits, out-of-fold volumes, strata with intervals, plates, thickness, layer, real, HOLD, expectations, variants, partners) and the 100-seed "
      "stage were written to disk first (22:12 to 22:22 CST); the first committed result file of stage 3 was opened at about 22:23, in the compare step. After the first comparison I "
      "changed my code where the committed numbers pointed at it (the floor of P2, section 10) and added alternative outputs for two read-outs (the quartile edge of `layer3.csv`, all-rows numbers in the all-items plate table); "
      "the alternative readings V19 and V20 were added after I had seen the variant results but before the compare step ended. Everything was then re-run from the rows (final runs 22:37 to 22:39) and the "
      "first comparison is kept unchanged as `compare_first_run.json`.\n")

    A("## 1. Rows, roles, folds\n")
    ri = core["rows_info"]
    A(f"{core['n_rows']} rows; roles by my own derivation: " + ", ".join(f"{k} {v}" for k, v in ri["roles"].items()) + f". FIT = set A outside the 11 HOLD families plus set B = {core['n_fit']} rows, "
      f"{core['n_folds']} family units, {core['K']['scene']} scenes; T2 FIT rows per sensor model {core['T2_FIT_rows']}. The scene map is taken from all {core['n_rows']} rows. "
      f"Folds: {core['n_folds']} (one per FIT family), training rows {core['fold_sizes']['train_min']} to {core['fold_sizes']['train_max']}, test rows {core['fold_sizes']['test_min']} to "
      f"{core['fold_sizes']['test_max']} (the test sizes sum to {core['fold_sizes']['test_total']}). Control: if only the family were left out, the training size would differ in "
      f"{core['control_folds_differ_if_only_family_left_out']} of {core['n_folds']} folds, so the scene rule bites everywhere.\n")

    A("## 2. Fitted numbers (grid fit, ties to the earlier grid point)\n")
    rows = []
    for c in LIST_ORDER:
        fa = core["fit_all"][c]
        sp = core["fold_param_spread"][c]
        spread = "; ".join(f"{n}: " + ", ".join(f"{v} x{k}" for v, k in sp[n]["counts"].items()) for n in sp)
        rows.append([c, NFIT[c], ", ".join(f"{k} = {v}" for k, v in fa["params"].items()), _f(fa["objective"], 4), spread])
    rows.append(["P2", 1, f"b = {core['fit_all']['P2']['b']!r}", _f(core["fit_all"]["P2"]["objective"], 4), "-"])
    A(_md(["candidate", "numbers", "all-rows fit", "median APE of the all-rows fit", "values over the 45 folds (value x folds)"], rows))
    td = var["tie_diagnostics"]
    A(f"\nNo fold has two grid points within 1e-9 of its minimum for any candidate (folds with a tie: {sum(v['folds_with_tie'] for v in td.values())}); the closest runner-up of any fold lies "
      f"{min(v['min_gap_to_runner_up'] for v in td.values()):.5f} points above the minimum (L5). P4 on all FIT rows: tau {part['p4_all_rows']['tau']}, k {part['p4_all_rows']['k']} "
      f"(the identity gate's 80 and 2); P2's b = {core['fit_all']['P2']['b']!r}, the value printed in section 8.2.\n")

    A("## 3. Scores out of fold (T2 FIT rows)\n")
    rows = []
    for a in ARMS:
        rows.append([a, _f(med["table_median"][a]["T2/ip"], 4), _f(med["table_median"][a]["T2/v3b"], 4), _f(med["score"][a], 4), med["binding"][a].replace("T2/", ""),
                     _f(med["signed_median"][a]["T2/ip"], 2), _f(med["signed_median"][a]["T2/v3b"], 2),
                     f"[{_f(core['score_ci']['family'][a]['lo'])}, {_f(core['score_ci']['family'][a]['hi'])}]"])
    A(_md(["arm", "iphone_v2", "lidar_v3b", "score", "binding", "signed med. ip", "signed med. v3b", "score, family 95 %"], rows))
    A("")

    A("## 4. Selection, success, guards\n")
    A(f"Best candidate score {_f(core['selection_all8_once']['best'], 4)} (L3); the rule once on all eight candidates (window 0.5, fewest numbers, list order L1, L2, L6, L7, L3, L4, L8, L5) "
      f"returns {core['selection_all8_once']['picked']} from the window {core['selection_all8_once']['window']} (L3 and L4 both have two numbers; the list order puts L3 first).\n")
    rows = []
    for st in steps:
        g = st["guards"]
        ci = st["ci"]
        rows.append([st["step"], st["picked"], ", ".join(st["window"]), _f(st["score"], 4), _f(st["diff_C2"], 4), f"[{_f(ci['family']['C2']['lo'], 3)}, {_f(ci['family']['C2']['hi'], 3)}]",
                     _f(st["diff_P2"], 4), f"[{_f(ci['family']['P2']['lo'], 3)}, {_f(ci['family']['P2']['hi'], 3)}]",
                     "yes" if st["success"] else "NO",
                     f"g1 {'ok' if g['g1']['pass'] else 'NO'} ({_f(g['g1']['by_table']['T2/ip']['diff'], 2)}, {_f(g['g1']['by_table']['T2/v3b']['diff'], 2)}); "
                     f"g2 {'ok' if g['g2']['pass'] else 'NO'} ({_f(g['g2']['diff'], 3)}); "
                     f"g3 {'ok' if g['g3']['pass'] else 'NO'}; g4 {'ok' if g['g4']['pass'] else 'NO'}"])
    A(_md(["step", "examined", "window", "score", "minus C2", "family 95 %", "minus P2", "family 95 %", "success", "guards (g1 diffs ip, v3b; g2 diff vs C1; limits 1.0)"], rows))
    s3 = steps[0]["ci"]
    A(f"\nScene-clustered upper ends against C2: " + ", ".join(f"{st['picked']} {_f(st['ci']['scene']['C2']['hi'], 3)}" for st in steps) +
      f". Share of family replicates with score(L3) - score(C2) >= 0: {_f(s3['family']['C2']['share_ge0'], 3)}. Guard 4 for L4 fails in the cell lidar_v3b, 10 to 20 mL "
      f"(L4 {_f(steps[1]['guards']['g4']['by_cell']['T2/v3b|10-20']['cand'])} against C2 {_f(steps[1]['guards']['g4']['by_cell']['T2/v3b|10-20']['C2'])}). "
      f"Guard 3 (point comparison) passes for all three; the share of family replicates in which it would fail: " +
      ", ".join(f"{c} ip {_f(core['guard3_replicate_shares'][f'family|{c}|T2/ip']['share_fail'], 3)} / v3b {_f(core['guard3_replicate_shares'][f'family|{c}|T2/v3b']['share_fail'], 3)}" for c in ("L3", "L4", "L5")) + ".\n")
    A("**Final sentence (mine): " + core["final_sentence"] + "**\n")
    rows = []
    for c in LIST_ORDER:
        e = var["all_eight_declared"][c]
        rows.append([c, _f(e["score"], 3), _f(e["diff_C2"], 3), _f(e["hi_C2_family"], 3), _f(e["hi_P2_family"], 3), "ok" if e["success"] else "no",
                     "ok" if e["g1"] else "no", f"{'ok' if e['g2'] else 'no'} ({_f(e['g2_diff'], 2)})", "ok" if e["g3"] else "no", "ok" if e["g4"] else "no"])
    A("All eight candidates against success and the guards, whatever the selection examines (the cap of three does not matter: none passes):\n")
    A(_md(["candidate", "score", "minus C2", "upper end vs C2 (family)", "upper end vs P2 (family)", "success", "g1", "g2 (diff vs C1)", "g3", "g4"], rows))
    A("")

    A("## 5. Bands, validation, per-plate totals\n")
    rows = []
    for a in ARMS:
        b = core["bands"]
        rows.append([a] + [_f(b[f"{t}|{lab}|{a}"]["median_ape"], 2) for lab in ("<10", "10-20") for t in ("T2/ip", "T2/v3b")] +
                    [_f(core["validation"]["C_T2_ip"][a]["median_ape"], 4), _f(core["validation"]["C_T2_ip"][a]["median_signed"], 2),
                     _f(core["insample_scores"][a], 3)])
    A(_md(["arm", "<10 mL ip", "<10 mL v3b", "10-20 mL ip", "10-20 mL v3b", "validation median APE (C_T2_ip, all-rows numbers)", "validation signed", "FIT score with the all-rows numbers (in sample)"], rows))
    A("\nBand sizes (T2 FIT, per sensor): below 10 mL " + str(core["bands"]["T2/ip|<10|R0"]["n"]) + " items, 10 to 20 mL " + str(core["bands"]["T2/ip|10-20|R0"]["n"]) + ".\n")
    rows = []
    for a in ARMS:
        r = [a]
        for u in ("FIT_T2_ip", "FIT_T2_v3b", "C_T2_ip"):
            x = pl[(pl.unit == u) & (pl.group == "all") & (pl.arm == a)]
            r.append(_f(float(x.median_ape.iloc[0]), 2))
        rows.append(r)
    A("Median per-plate total-volume APE (all plates of the unit; FIT cells over the FIT items of a plate, out of fold):\n")
    A(_md(["arm", "FIT T2 iphone_v2", "FIT T2 lidar_v3b", "validation C_T2_ip"], rows))
    A("")

    A("## 6. The four real cells\n")
    sm = real["summary"]
    rows = []
    for c in real["cells"]:
        rows.append([c["scan"], c["item"], _f(c["truth_ml"], 1), _f(c["d_carve_mm"], 2), _f(c["d_plane_mm"], 2), _f(c["L1_removes_pct_of_truth"], 2)] +
                    [_f(c["ape_" + a], 2) for a in ("R0", "C2", "C1", "P2", "L1", "L2", "L3", "L4", "L5")])
    A(_md(["scan", "item", "truth mL", "d carve mm", "d plane mm", "L1 removes %", "APE R0", "C2", "C1", "P2", "L1", "L2", "L3", "L4", "L5"], rows))
    A(f"\nMedian d of the carve over the four cells {_f(sm['median_d_carve_mm'], 4)} mm (plane closing {_f(sm['median_d_plane_mm'], 4)} mm); simulated median d at 80 mL and above, iphone_v2: carve "
      f"{_f(sm['simulated_ge80']['T2/ip']['median_d_carve_mm'], 4)} mm, plane {_f(sm['simulated_ge80']['T2/ip']['median_d_plane_mm'], 4)} mm; lidar_v3b: carve "
      f"{_f(sm['simulated_ge80']['T2/v3b']['median_d_carve_mm'], 4)} mm. Ratio {_f(sm['ratio_to_simulated_ip'], 3)} against the 0.5 of reading 8: the simulated layer is NOT seen on the real cells "
      f"(\"may belong to the simulator\"). Median APE over the four cells: " + ", ".join(f"{a} {_f(sm['median_ape'][a], 2)}" for a in ("R0", "C2", "C1", "P2", "L1", "L2", "L3", "L4", "L5")) + ".\n")

    A("## 7. HOLD read-out (third use of the HOLD rows; I chose nothing after reading it)\n")
    hm = hold["medians"]
    A(f"HOLD T2 items: {hold['n_rows']} (families {hold['K']['family']}, scenes {hold['K']['scene']}). Best-scoring candidate by out-of-fold score: {hold['best_scoring_candidate_oof']} (labelled not selected).\n")
    rows = [[a, _f(hm["table_median"][a]["T2/ip"], 3), _f(hm["table_median"][a]["T2/v3b"], 3), _f(hm["score"][a], 3)] for a in ("L3", "R0", "C2", "C1", "P2")]
    A(_md(["arm", "iphone_v2", "lidar_v3b", "score"], rows))
    rows = []
    for pair in ("L3-R0", "L3-C2", "L3-C1", "L3-P2", "C1-R0", "C2-R0"):
        f_, s_ = hold["pair_ci"]["family"][pair], hold["pair_ci"]["scene"][pair]
        rows.append([pair, _f(f_["diff"], 3), f"[{_f(f_['lo'], 3)}, {_f(f_['hi'], 3)}]", f"[{_f(s_['lo'], 3)}, {_f(s_['hi'], 3)}]"])
    A("\n" + _md(["score difference", "point", "family (K = 11) 95 %", "scene (K = 243) 95 %"], rows) + "\n")

    A("## 8. Expectations of 7.8 and 7.9 (mechanical readings of 8.3)\n")
    ev = exp["verdicts"]
    desc = {"a": f"t of L1 over folds {exp['a']['fold_t_min']} to {exp['a']['fold_t_max']}", "b": f"score(L1) {_f(exp['b']['score_L1'])}, C2 {_f(exp['b']['score_C2'])}",
            "c": "L1 below 10 mL: " + ", ".join(f"{t} {_f(v['median_ape_L1'], 1)}" for t, v in exp["c"]["by_table"].items()),
            "d": f"score(L2) {_f(exp['d']['score_L2'])} against L1 {_f(exp['d']['score_L1'])}", "e1": f"lowest candidate {exp['e1']['lowest']}",
            "e2": f"margin {_f(exp['e2']['margin'], 3)} ({exp['e2']['second']} second)", "e3": f"rule returns {exp['e3']['picked']}",
            "f1": f"real {_f(exp['f1']['median_d_carve_real'], 2)} mm, simulated {_f(exp['f1']['simulated_ge80_ip'], 2)} mm",
            "f2": f"median signed error of L1 on the real cells {_f(exp['f2']['median_signed_L1_real'], 2)} %",
            "g": "S / A below 20 mL against above: " + ", ".join(f"{t} {_f(v['median_SA_below20'], 2)} vs {_f(v['median_SA_rest'], 2)}" for t, v in exp["g"]["S_over_A"].items())}
    A(_md(["id", "my verdict", "numbers"], [[k, ev[k], desc[k]] for k in ("a", "b", "c", "d", "e1", "e2", "e3", "f1", "f2", "g")]))
    A("")

    A("## 9. The 100 other seeds (20270001 to 20270100, B = 10000, all 100 run)\n")
    rows = []
    for ck in ("family", "scene"):
        for k, v in seeds[ck].items():
            rows.append([ck, k.replace("|", " - "), v["upper_below_0"], f"[{_f(v['hi_min'], 3)}, {_f(v['hi_max'], 3)}]"])
    A(_md(["clusters", "pair", "seeds (of 100) with upper end below 0", "range of the upper end"], rows))
    A("")

    A("## 10. Comparison with the committed files\n")
    rows = [[r["file"][:110], r.get("compared", 0), r.get("agree", 0), r.get("n_disagree", 0), r.get("dev_hist", {}).get("exact", "-"),
             r.get("dev_hist", {}).get("le_1e-13", "-"), r.get("dev_hist", {}).get("le_1e-9", "-"),
             f"{r.get('max_abs_dev', 0.0):.1e}" if "max_abs_dev" in r else "-"] for r in cmp_["files"]]
    hs = [r.get("dev_hist", {}) for r in cmp_["files"]]
    rows.append([f"**total**", f"**{tot['compared']}**", f"**{tot['agree']}**", f"**{tot['disagree']}**", f"**{sum(h.get('exact', 0) for h in hs)}**",
                 f"**{sum(h.get('le_1e-13', 0) for h in hs)}**", f"**{sum(h.get('le_1e-9', 0) for h in hs)}**", ""])
    A(_md(["committed file (what was compared)", "compared", "agree", "disagree", "agree: exactly equal", "agree: |diff| in (0, 1e-13]", "agree: |diff| in (1e-13, 1e-9]",
           "largest |diff| of an agreeing number"], rows))
    A("\nRows present only in my tables (not compared): units and cells the committed `strata3.csv` does not list (the 12 cells and the HOLD units, with intervals), my extra intervals and "
      "comparators. Committed leaves not compared: sha256 and code hashes, git heads, timings, `fit_rows_sha256`, `oof_sha256`, `inputs_sha256`, the stage's own flags `all_equal`, the text of captions.\n")
    A("### Disagreements and their causes\n")
    A(f"**Final state: {tot['disagree']} differences, in two files, both differences of reading, not of arithmetic:**\n")
    for r in cmp_["files"]:
        if r.get("n_disagree", 0):
            by = r.get("n_disagree_by_col", {})
            ex = r["disagreements"][:3]
            A(f"* `{r['file']}`: {r['n_disagree']} of {r['compared']}" + (f" (columns {by})" if by else "") + "; e.g. " + "; ".join(f"{d['key']} {d['column']}: committed {d['theirs']}, mine {d['mine']}" for d in ex))
    for r in alt:
        A(f"* alternative reading, same committed file: {r['file']}: compared {r['compared']}, agree {r['agree']}, disagree {r['n_disagree']}")
    _d = load_rows()
    _d, _ = derive_roles(_d)
    _thr = float(1.0 / np.exp(core["fit_all"]["P2"]["b"]))
    n_fit_lo, n_fit = int(((_d.role == "FIT") & (_d.dual_v_stock < _thr)).sum()), int((_d.role == "FIT").sum())
    n_hold_lo, n_hold = int(((_d.role == "HOLD") & (_d.dual_v_stock < _thr)).sum()), int((_d.role == "HOLD").sum())
    thr = _thr
    A(f"""
Causes:

1. `layer3.csv`, 21 numbers (the quartile bins of s, both sensor models, columns `q_min`, `q_max`, `n_items`, `n_plates` and the d quartiles of the two bins next to a cut point). The declaration (7.10 item 4, reading 9) says "quartile bins of the T2 FIT rows"
   and does not say where a value equal to a cut point goes. s is one value per plate, so many rows sit on a cut point. My first reading put such a value in the lower bin (bin = 1 + number of cut points the value is strictly above);
   the committed table puts it in the upper bin, as an edge value of the volume bands does. With "upper" all 266 numbers agree (row `ALT layer3.csv ... upper bin`). I also tested quartiles over the 388 per-plate values of s: that does not reproduce the file
   (row `ALT layer3.csv ... per-plate values`). Read-out only; no decision uses it.
2. `hold3_plates_all_items.csv`, 49 numbers (columns of L3 and P2, which carry fitted numbers; R0, C2, C1 agree). The committed table scores EVERY item of the sealed plates, the FIT items too, with the numbers fitted on all FIT rows;
   I used the out-of-fold output for the FIT items, which is how 8.3 item 3 reads for FIT rows. With the all-rows numbers for every item all 225 numbers agree. The caption in TABLES3.md ("all items of the plate (the usable items outside the HOLD families and the HOLD items)") does not say which
   numbers the usable items carry. No decision uses it; but the per-plate totals of the FIT cells (`plates3.csv`) are out of fold while this table is in sample for the same items, and the caption should say so.

**History (first comparison, `compare_first_run.json`): {tot1['disagree']} differences of {tot1['compared']}.** {tot1['disagree'] - tot['disagree']} of them were in files with P2 (`decision3.json` 1, `strata3.csv` 10, `plates3.csv` 2, `oof3.csv.gz` 1, `hold3_cells.csv` 7, `hold3_band.csv` 8, `hold3_path.csv` 13, `hold3_plates.csv` 8), all from one cause in MY code:
I had read P2 as V = F(Vs) exp(b) (the table of SIZE_POLICY 0.5) without the final 1 mL floor, while SIZE_POLICY 0.2 says "every policy output is floored at 1 mL ... the floor is part of every policy", and 7.10 item 6 requires the stage's P2 to equal the size-policy study's own function element by element.
{n_fit_lo} of the {n_fit} FIT rows (`A_T2_v3b`, scene s990048, a tortilla chip with a stock volume of 0.62 mL) and {n_hold_lo} of the {n_hold} HOLD rows have a stock volume below 1/exp(b) = {thr:.3f} mL, so F(Vs) exp(b) = 0.89 mL against the floored 1.0 mL; committed `oof3.csv.gz` has 1.0 for that FIT row, mine 0.8915. The declaration is unambiguous on this (the two sentences above), so I switched my main reading to F(F(Vs) exp(b)); the old reading is variant V08.
No P2 median, score or interval of the decision changed at any time: only means, p90 and a few medians of strata (`FIT_T2_v3b`, below 10 mL: median APE 79.30 mine before, 78.65 committed) and the HOLD means. The 21 and 49 above were there from the first comparison on and are still counted as differences.
""")

    A("## 11. Alternative readings of the declaration, with numbers\n")
    A("Where the declaration (7.3 to 7.5, 7.9, 7.10) can honestly be read in more than one way, and the rows that test it: ties in the grid fit (V01 to V03; no fold has a tie, so nothing can change); "
      "which rows the fit rows of a fold pool (V05: only the family is left out; V06: T2 rows only; the scene map from the FIT rows instead of all rows is identical by construction, because no scene id occurs in two sets); "
      "the 0.2 floor of the layer against a blend (V18: floor on the blended output; V09: (1 + g) before the layer; V07: every output floored at 1 mL); the window inclusive or exclusive (V10) and re-formed or not (V11); "
      "the cap of three examined (V17); success on scene clusters (V12), as a point difference (V13), one-sided (V14), and under other readings of the replicate score (table below); guard 2 on all validation captures (V15) or against C2 (V19); "
      "guard 3 as a point comparison (replicate shares in section 4: it would fail in 27 %, 17 %, 25 % of the family replicates under iphone_v2 for L3, L4, L5, so a replicate reading only makes it harder, never easier); "
      "whether the score takes T2 rows only (V16); the median of an even count (V04); P2 with or without its final floor (V08); both V13 and V19 together (V20).\n")
    A("Each row is a full re-run of the chain (fit, score, selection, success with 10 000 draws, guards) under one reading; `examined` is the list the selection rule produces; `verdict` is the outcome of 7.5.\n")
    rows = []
    base_ex = var["declared"]["examined"]
    rows.append(["V00 declared", "the reading used throughout", ", ".join(base_ex), "L3 " + _f(var["declared"]["scores"]["L3"], 3) + ", L4 " + _f(var["declared"]["scores"]["L4"], 3) + ", L5 " + _f(var["declared"]["scores"]["L5"], 3),
                 _f(min(s["hi_C2_family"] for s in var["declared"]["steps"]), 3), _f(min(s["g2_diff"] for s in var["declared"]["steps"]), 3), "no layer arm", "-", "-"])
    for k, v in var["variants"].items():
        ch = {c: n for c, n in v["fold_param_changes_vs_declared"].items() if n}
        rows.append([k, v["description"], ", ".join(v["examined"]) if len(v["examined"]) <= 3 else ", ".join(v["examined"][:3]) + " ... (" + str(len(v["examined"])) + ")",
                     "L3 " + _f(v["scores"]["L3"], 3) + ", L4 " + _f(v["scores"]["L4"], 3) + ", L5 " + _f(v["scores"]["L5"], 3),
                     _f(min(s["hi_C2_family"] for s in v["steps"][:3]), 3), _f(min(s["g2_diff"] for s in v["steps"][:3]), 3),
                     "no layer arm" if v["passed"] is None else str(v["passed"]) + " passes", ", ".join(f"{c} {n}" for c, n in ch.items()) or "none",
                     "yes" if v["same_sentence_as_declared"] else "no (names " + ", ".join(v["examined"][:8]) + ")" if v["passed"] is None else "no"])
    A(_md(["variant", "reading", "examined", "scores of L3, L4, L5", "smallest upper end vs C2 (family) among the first three", "smallest guard-2 difference among the first three (limit 1.0)",
           "verdict", "folds whose fitted numbers change", "same final sentence"], rows))
    sr = var["success_readings"]
    A("\n**The success condition under other readings of 'the score of a replicate'** (stage-1 R1): interval of the difference to C2, family clusters; the declared reading is the first column.\n")
    rows = []
    for c in base_ex:
        v = sr[f"family|{c}-C2"]
        rows.append([c, f"[{_f(v['declared'][0], 3)}, {_f(v['declared'][1], 3)}]", f"{_f(v['point_diff_ip'], 3)} [{_f(v['per_sensor_ip'][0], 3)}, {_f(v['per_sensor_ip'][1], 3)}]",
                     f"{_f(v['point_diff_v3b'], 3)} [{_f(v['per_sensor_v3b'][0], 3)}, {_f(v['per_sensor_v3b'][1], 3)}]",
                     f"[{_f(v['max_of_per_sensor_differences'][0], 3)}, {_f(v['max_of_per_sensor_differences'][1], 3)}]",
                     f"[{_f(v['sensor_fixed_at_point_binding'][0], 3)}, {_f(v['sensor_fixed_at_point_binding'][1], 3)}] ({'/'.join(x.replace('T2/', '') for x in v['binding'])})"])
    A(_md(["candidate", "declared (score difference)", "iphone_v2 only", "lidar_v3b only", "larger of the two differences per replicate", "sensor fixed at each arm's binding sensor"], rows))
    A("\nThe upper end is positive in every column for every examined candidate: success against C2 fails under every reading of the replicate score, and for the scene-clustered interval "
      f"({', '.join(c + ' ' + _f(sr['scene|' + c + '-C2']['declared'][1], 3) for c in base_ex)}).\n")
    A("What the verdict rests on, in one line each: **(1)** success against C2 needs an upper end below 0; the point differences are -0.27, -0.05, -0.25 points and the intervals are about 2.6 to 3.1 points wide "
      "(V13 shows that a point-only reading would pass it); **(2)** guard 2 compares with C1 on the validation plates, where C1 (7.55) is 1.87 points better than C2 (9.42), so a plane-based candidate that matches C2 there fails by "
      "about 0.9 beyond the limit (V19 shows that against C2 it would pass). Dropping either alone leaves the other; **V20 drops both and L3 then passes**; that reading contradicts the words of 7.5 twice.\n")
    A("Points with no effect at all on any number of the chain: ties (no fold has one, V01 to V03), exclusive window and window not re-formed (V10, V11: the same three are examined in the same order), 1 mL floor on every output (V07), the 0.2 floor on the blended output instead "
      "of inside each term (V18: one upper end moves from 1.221 to 1.186), the P2 floor (V08), scene clusters for success (V12), one-sided 95 % (V14), guard 2 on all three validation captures (V15). "
      "Points that change the fitted numbers and the order of examination but not the verdict: the fit pool (V05 fold excludes the family only; V06 T2 rows only), the factor (1 + g) before the layer (V09), "
      "the score on T0 and T2 together (V16), the lower middle value as the median (V04: two folds change, scores move by at most 0.02).\n")

    A("## 12. What I did not re-derive\n")
    A("* The two source files (`ACD_items.csv`, `B_items.csv`) and the extraction of `rows_slim3.csv.gz` from them (`dual_sigma_mm`, `dual_interface_cm2` and the stage-1 columns were taken as given; their join by cell, plate and item is unchecked); the stored real runs and `SOURCES.json`.\n"
      "* The identity gate against the size-policy study's own tables and functions (the study's `lofo_outputs`, `scores.csv`, `lofo_folds.csv`): I re-derived P2, P4 and P0 (fits, folds, all 3 x 25 score columns, per-fold numbers) from the rows and compared them with what `identity.json` records for both sides, "
      "but I did not read the study's files or code, so 'equal to the study' is only checked as far as the committed record shows it. The hashes (`fit_rows_sha256`, `oof_sha256`, `inputs_sha256`, code hashes, git heads) were not reproduced (the hashing recipes are in the module I did not read).\n"
      "* `TABLES3.md` and the generated blocks of `docs/FULL_PLATES.md` (sections 9 to 11 and 13): the numbers in them are renderings of the files compared above; I did not compare the text. `TABLES3.md` was only skimmed in the compare step (its first 2.5 kB, and a grep for the captions of the all-items table and of the quartile bins); sections 9 to 11 and 13 of the document were not read (except the ten lines of section 9 named in section 0).\n"
      "* `mutants.json`, the unit tests and the module itself; whether the code that wrote the files is the code whose hash they name.\n"
      "* Real data and the simulator: everything here is arithmetic over simulated rows with ground-truth masks and four real cells.\n")

    A("## 13. Fragile or odd points\n")
    A(f"* **The selection among L3, L4, L5 is decided by bookkeeping, not by evidence.** The three scores lie within {_f(core['selection_all8_once']['window'] and (max(med['score'][c] for c in ['L3','L4','L5']) - min(med['score'][c] for c in ['L3','L4','L5'])), 3)} points of each other, the intervals of any of them against C2 are about 2.6 points wide, and L3 beats L4 only by the list order at equal count of numbers. Under V05, V09, V16 the order of examination changes (L4, L5, L3).")
    A(f"* **Success against C2 is not a near miss:** {_f(s3['family']['C2']['share_ge0'], 2)} of the family replicates have score(L3) >= score(C2); the upper end is positive at 100 of 100 other seeds (family {_f(seeds['family']['L3|C2']['hi_min'], 3)} to {_f(seeds['family']['L3|C2']['hi_max'], 3)}, scene {_f(seeds['scene']['L3|C2']['hi_min'], 3)} to {_f(seeds['scene']['L3|C2']['hi_max'], 3)}).")
    A(f"* **Guard 2 is almost structural for plane-based candidates:** it compares with C1, which beats C2 on the validation plates by {_f(core['validation']['C_T2_ip']['C2']['median_ape'] - core['validation']['C_T2_ip']['C1']['median_ape'], 2)} points while C2 beats C1 on the FIT rows by {_f(med['score']['C1'] - med['score']['C2'], 2)}; the validation plates hold no item below 10 mL, where a layer matters. "
      f"L3 equals C2 on the validation plates ({_f(core['validation']['C_T2_ip']['L3']['median_ape'], 3)} against {_f(core['validation']['C_T2_ip']['C2']['median_ape'], 3)}). Whether C1 is the intended yardstick for a candidate built on plane closing is a question for the planner; the verdict does not depend on this alone (success also fails).")
    A("* **Edges of the grids:** the all-rows fit of L4 sits at the largest t of its grid (4.0; 30 of 45 folds), L5 at the smallest t, tp and g and the largest w, L7 at the largest k (0.3), L8 and L4 at w = 0.75. " +
      ("An exploratory probe on wider grids (FIT rows only, `probe_grid_edges.json`; not part of the check) does not improve the out-of-fold score: " + ", ".join(f"{k.replace('_wide', '')} {_f(v['score'], 3)}" for k, v in probe.items()) + " (declared grids: L3 12.436, L4 12.656, L8 13.328, L5 12.452), so the declared grids do not limit the outcome.") if probe else "")
    A("* **The fit pool mixes T0 and T2 captures and both sensor models** (declared, 7.4). L1 and L2, which are the carve-based candidates, pay for it: L1's T2 lidar_v3b median is 17.55 against 12.70 under iphone_v2 (a single t cannot serve both). With a T2-only pool (V06) the order changes (L4 best, 12.21) but not the verdict.")
    A("* **P2's floor is not in the table of SIZE_POLICY 0.5 nor in 7.3**; it is in SIZE_POLICY 0.2 and enforced by the identity gate. A reader of 7.3 alone gets the other P2 (my first reading, V08), which differs on a handful of rows and in no median of the decision.")
    A("* **`hold3_plates_all_items.csv` is in sample for the FIT items** (all-rows numbers) while the FIT-cell tables are out of fold; the caption does not say so (cause 2 above).")
    A("* **The real cells do not show the layer** (median d of the carve 0.38 mm against 2.13 mm simulated; ratio 0.18 against the 0.5 of reading 8), which the stage states in its first sentence; this check agrees. Of the arms, L1 is the one nearest the real truth (median APE 4.80 against R0's 1.84 and C1's 7.51), not a reason for it.")
    A("")
    A("## 14. Files\n")
    A("`pipeline/tools/fullplates_indep3.py` (the tool); in `results/fullplates/indep_stage3/`: `core.json`, `folds.csv`, `fit_folds.csv`, `oof.csv.gz`, `strata_mine.csv.gz`, `plates_mine.csv`, `thickness_mine.csv`, `layer_mine.csv` (+ `_edge_upper`, `_plate_quartiles`, `_extra`), "
      "`real.json`, `real_mine.csv`, `hold.json`, `hold_plates_allitems_mine.csv`, `hold_plates_allitems_allrows_mine.csv`, `expectations.json`, `partners.json`, `variants.json`, `seeds_family.csv`, `seeds_scene.csv`, `seeds_summary.json`, "
      "`probe_grid_edges.json`, `compute_meta.json`, `compare.json`, `compare_first_run.json`, `report.md`, `report.json`.")
    A("\nReproduce: `python pipeline/tools/fullplates_indep3.py compute` (about 2 minutes, run it as one background job), `... seeds` (about 4 minutes), `... probe`, `... compare`, `... report`.\n")
    (out / "report.md").write_text("\n".join(L))
    rep = {"generated": time.strftime("%Y-%m-%d %H:%M:%S %Z"), "totals": tot, "totals_first_run": tot1,
           "per_file": [{"file": r["file"], "compared": r.get("compared", 0), "agree": r.get("agree", 0), "disagree": r.get("n_disagree", 0)} for r in cmp_["files"]],
           "alternative_readings_of_committed_tables": [{"file": r["file"], "compared": r.get("compared", 0), "agree": r.get("agree", 0), "disagree": r.get("n_disagree", 0)} for r in alt],
           "final_sentence": core["final_sentence"], "examined": core["chain"]["examined"], "passed": core["chain"]["passed"],
           "scores": {a: med["score"][a] for a in ARMS},
           "chain": [{"picked": s["picked"], "success": s["success"], "guards": {g: s["guards"][g]["pass"] for g in ("g1", "g2", "g3", "g4")}} for s in steps],
           "variants": {k: {"examined": v["examined"], "passed": v["passed"]} for k, v in var["variants"].items()},
           "disagreements_final": [d for r in cmp_["files"] for d in r.get("disagreements", [])[:50]],
           "expectations": exp["verdicts"], "independence": cmp_["independence"], "meta": meta}
    jdump(rep, out / "report.json")
    say("report: written")


# ======================================================================================================================== main
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("stage", choices=["compute", "seeds", "compare", "probe", "report"])
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--B", type=int, default=10000)
    ap.add_argument("--nseeds", type=int, default=100)
    ap.add_argument("--only", nargs="*", default=None, help="compare: only these comparators")
    ap.add_argument("--tag", default="compare")
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if a.stage == "compute":
        compute_all(out, a.B)
    elif a.stage == "seeds":
        print(json.dumps(seeds_stage(out, a.B, a.nseeds))[:400])
    elif a.stage == "probe":
        probe_grid_edges(out)
    elif a.stage == "compare":
        compare_stage(out, a.only, a.tag)
    else:
        write_report(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
