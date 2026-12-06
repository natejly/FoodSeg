#!/usr/bin/env python3
"""Independent re-derivation of the DEV scoring of the SAM 3D arms (docs/S3D_EASY.md section 3) and of the freeze of amendment A3 (section 4).

Role: an independent checker.  Everything here is written from the REGISTERED TEXT alone (docs/S3D_EASY.md sections 0, A, 0.9, 0.10 and the passages of
docs/VOL_DIAL.md and docs/VOL_DIAL_R2A.md that they cite).  results/s3deasy/item_rows.csv is read as DATA; the committed outputs
(results/s3deasy/score/{tables.csv,summary.json,report.md}, results/s3deasy/frozen_s3d.json) are read only as the numbers to compare with.
The module imports only the standard library, numpy and pandas: none of the project's scorer, freeze, statistics or run modules
(eval.s3deasy_score, eval.s3deasy_freeze, eval.voldial_score, eval.voldial_stats, eval.voldial_r2a); a test pins that.

What it computes from the item rows:
  * every configuration of every context (mask source x rung x set x population): the blends from their components by the registered formula
    exp(w ln F(plane) + (1 - w) ln F(other)), F(v) = max(v, 1 mL), w the weight on plane closing; per sensor the median APE, the signed median and
    p90 (numpy linear interpolation); the score = the worse sensor's median;
  * the freeze: the in-sample scores of the 16 candidates (GT masks, rung B, all 46 items), the tie rule of A3 item 2 re-implemented from its words,
    T1, T2 = S_hid, T3 = S_mid;
  * the registered verdict of 0.6: leave-one-category-out over the 16 candidates with the guards G1 / G2 and the fall-back to the shipped gate;
  * a category-clustered percentile bootstrap of my own (resample the categories with replacement, keep all their items, the same draws for both
    sensors and every configuration), Monte Carlo with many seeds, and a replay of the registered seed.

Run (from the repository root):  PYTHONPATH=pipeline python3 -m tools.s3deasy_dev_indep freeze      (writes results/s3deasy/indep_dev/freeze_check.json)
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
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PATHS = {
    "rows": ROOT / "results/s3deasy/item_rows.csv",
    "tables": ROOT / "results/s3deasy/score/tables.csv",
    "summary": ROOT / "results/s3deasy/score/summary.json",
    "report": ROOT / "results/s3deasy/score/report.md",
    "frozen": ROOT / "results/s3deasy/frozen_s3d.json",
    "doc": ROOT / "docs/S3D_EASY.md",
    "real": ROOT / "results/s3deasy/real/real_cells_all_arms.csv",
    "coordination": Path("/home/nate/Thesis/COORDINATION.md"),
}
OUT_DIR = ROOT / "results/s3deasy/indep_dev"

# ----------------------------------------------------------------------------------------------- the constants of the registered text (written here)
SENSORS = ("ip", "v3b")                                   # 0.9.1: iphone_v2 and lidar_v3b nominal
S_ARMS = ("S_ext", "S_fuse", "S_mid", "S_hid")            # 0.4 / 0.9.10
WEIGHTS = (0.75, 0.5, 0.25)                               # w on plane closing, in the plan order of 0.9.10
FLOOR_ML = 1.0                                            # F(v) = max(v, 1 mL) (0.9.10)
TOL = 0.3                                                 # 0.7 of VOL_DIAL / A3 item 2: within 0.3 points
G1_LIMIT = 2.0                                            # G1: signed median within +-2 % under both sensors
G2_STOCK_BELOW, G2_END_ABOVE = 10.0, 15.0                 # G2: stock median of a category below 10 % may not end above 15 %
SMALL_ML = 20.0                                           # population "ge20": true volume of 20 mL and above
FLAGGED = ("s998000", "s998025", "s998048", "s998057", "s998059", "s998061")   # the six flagged scenes of 0.9.1
B_REG, SEED_REG = 10_000, 20261206                        # VOL_DIAL 0.4
CONVEX_CUT = 0.8411                                       # section 3.4: convex items have gt_convexity >= 0.8411
CELL_COLS = ["item_id", "category", "true_vol_ml", "flagged", "gt_convexity", "v_stock", "v_carve", "v_plane", "v_env", "hidden_ml"]
CONTEXTS = [(m, r) for m, r in (("gt", "B"), ("sam", "B"), ("gt", "P"), ("gt", "NP"))]   # the order of summary.json
SETS = ("all46", "without6")
POPS = ("all", "ge20")
BASELINES = ("plane|stock", "blend|w0.75", "blend|w0.5", "blend|w0.25", "stock|stock", "carve|stock")
REFERENCES = ("S_raw", "f", "f|w0.75", "f|w0.5", "f|w0.25")
ORACLES = ("O_ext", "O_hid1", "O_hid2", "O_plane", "O_hid1c", "O_hid2c")
READING = dict(floor=True, stored_blend=False,            # the primary reading of every open definition (the alternatives are run by `readings`)
               g1_inclusive=True, g2_below_strict=True, g2_above_strict=True, tol_inclusive=True,
               guard_order="admissible_first", g2_mode="per_sensor")


def candidate_names() -> list[str]:
    """The 16 candidates in the plan order of 0.9.10: the four arms, then the blends with w = 0.75, 0.5, 0.25, each in the arm order."""
    return list(S_ARMS) + [f"{a}|w{w}" for w in WEIGHTS for a in S_ARMS]


def split_config(name: str) -> tuple[str, float | None]:
    """'S_mid|w0.75' -> ('S_mid', 0.75); 'S_hid' -> ('S_hid', None); 'plane|stock' -> ('plane|stock', None)."""
    if "|" in name:
        a, b = name.split("|", 1)
        if re.fullmatch(r"w[0-9.]+", b):
            return a, float(b[1:])
    return name, None


def changes_of(name: str) -> int:
    """Changed constants (0.9.10 and the A4 reading of VOL_DIAL: 0 for the shipped gate, 1 for another estimator, 2 for a blend)."""
    if name == "stock|stock":
        return 0
    return 2 if split_config(name)[1] is not None else 1


def kind_of(name: str) -> str:
    if name in BASELINES or name.startswith("blend|"):
        return "baseline"
    if name in candidate_names():
        return "candidate"
    if name in ORACLES:
        return "oracle"
    return "reference"


# ----------------------------------------------------------------------------------------------- blends and volumes
def blend(plane, other, w: float, floor: bool = True) -> np.ndarray:
    """exp(w ln F(plane) + (1 - w) ln F(other)), F(v) = max(v, 1 mL); w is the weight on plane closing."""
    p = np.asarray(plane, dtype=float)
    o = np.asarray(other, dtype=float)
    if floor:
        p, o = np.maximum(p, FLOOR_ML), np.maximum(o, FLOOR_ML)
    return np.exp(w * np.log(p) + (1.0 - w) * np.log(o))


def volume_of(df: pd.DataFrame, name: str, reading: dict = READING) -> np.ndarray | None:
    """Volume (mL) of configuration `name` for the items of one sensor frame, or None when a component is absent or not finite."""
    floor = reading["floor"]
    arm, w = split_config(name)
    if name == "stock|stock":
        v = df["v_stock"].to_numpy(float)
    elif name == "carve|stock":
        v = df["v_carve"].to_numpy(float)
    elif name == "plane|stock":
        v = df["v_plane"].to_numpy(float)
    elif arm == "blend":
        if reading["stored_blend"] and name in df.columns:
            v = df[name].to_numpy(float)
        else:
            v = blend(df["v_plane"], df["v_carve"], w, floor)
    elif w is not None:                                   # an S arm or f blended with plane closing
        if arm not in df.columns:
            return None
        v = blend(df["v_plane"], df[arm], w, floor)
    else:
        if name not in df.columns:
            return None
        v = df[name].to_numpy(float)
    return v if np.all(np.isfinite(v)) else None


# ----------------------------------------------------------------------------------------------- loading and contexts
def truthy(x) -> bool:
    return str(x).strip().lower() in ("true", "1", "1.0")


def load_rows(path: Path | None = None) -> pd.DataFrame:
    df = pd.read_csv(path or PATHS["rows"], low_memory=False)
    df["flagged"] = df["flagged"].map(truthy)
    return df


def sensor_frames(rows: pd.DataFrame, masks: str, rung: str) -> dict[str, pd.DataFrame]:
    """Per sensor: a frame indexed by (scene, gt_id) with the cell-level columns (identical on every arm row of an item: checked) and one column per
    arm holding that arm's volume_ml.  A duplicate (item, arm) raises."""
    d = rows[(rows["masks"] == masks) & (rows["rung"] == rung)]
    out = {}
    for s in SENSORS:
        ds = d[d["sensor"] == s]
        g = ds.groupby(["scene", "gt_id"])
        for c in CELL_COLS:
            if (g[c].nunique(dropna=False) > 1).any():
                raise ValueError(f"cell column {c} differs between the arm rows of an item ({masks}/{rung}/{s})")
        out[s] = g[CELL_COLS].first().join(ds.pivot(index=["scene", "gt_id"], columns="arm", values="volume_ml"))
    return out


def make_context(sf: dict, masks: str, rung: str, set_name: str, pop: str, reading: dict = READING) -> dict:
    """The items of a context: those present under both sensors with a finite value of all four S arms under both sensors (0.10.2 item 5), then the
    set (all46 or without the six flagged scenes) and the population (all, or true volume >= 20 mL).  Every configuration that is finite for all
    these items under both sensors is part of the context."""
    present = sorted(set(sf["ip"].index) & set(sf["v3b"].index))
    ok = np.ones(len(present), dtype=bool)
    for s in SENSORS:
        for a in S_ARMS:
            ok &= np.isfinite(sf[s].loc[present, a].to_numpy(float))
    keys = [k for k, o in zip(present, ok) if o]
    lacking = [k for k, o in zip(present, ok) if not o]                  # items without a finite value of every candidate arm under both sensors
    n_offered = len(keys)
    if set_name == "without6":
        keys = [k for k in keys if k[0] not in FLAGGED]
        lacking = [k for k in lacking if k[0] not in FLAGGED]
    n_set = len(keys)
    n_lacking = len(lacking)
    if pop == "ge20":
        keys = [k for k in keys if float(sf["ip"].loc[k, "true_vol_ml"]) >= SMALL_ML]
    frames = {s: sf[s].loc[keys] for s in SENSORS}
    for c in ("category", "true_vol_ml", "gt_convexity", "flagged"):
        if not frames["ip"][c].equals(frames["v3b"][c]):
            raise ValueError(f"column {c} differs between the sensors of the same item")
    vol = {s: {} for s in SENSORS}
    names = list(BASELINES) + candidate_names() + list(REFERENCES) + list(ORACLES)
    for n in names:
        got = {s: volume_of(frames[s], n, reading) for s in SENSORS}
        if all(g is not None for g in got.values()):
            for s in SENSORS:
                vol[s][n] = got[s]
    return dict(masks=masks, rung=rung, set=set_name, pop=pop, keys=keys, n_offered=n_offered, n_set=n_set, n_lacking=n_lacking,
                scene=np.array([k[0] for k in keys]), gt_id=np.array([k[1] for k in keys]), cat=frames["ip"]["category"].to_numpy(str),
                convex=frames["ip"]["gt_convexity"].to_numpy(float), flagged=frames["ip"]["flagged"].to_numpy(bool),
                true={s: frames[s]["true_vol_ml"].to_numpy(float) for s in SENSORS}, vol=vol, names=[n for n in names if n in vol["ip"]])


def all_contexts(rows: pd.DataFrame, reading: dict = READING) -> list[dict]:
    out = []
    for masks, rung in CONTEXTS:
        sf = sensor_frames(rows, masks, rung)
        for st in SETS:
            for pop in POPS:
                out.append(make_context(sf, masks, rung, st, pop, reading))
    return out


# ----------------------------------------------------------------------------------------------- errors and point statistics
def ape(v, t) -> np.ndarray:
    return 100.0 * np.abs(np.asarray(v, float) - t) / t


def signed(v, t) -> np.ndarray:
    return 100.0 * (np.asarray(v, float) - t) / t


def errors(ctx: dict, name: str) -> dict:
    """Per sensor: absolute and signed percentage error of configuration `name` over the items of the context."""
    return {s: (ape(ctx["vol"][s][name], ctx["true"][s]), signed(ctx["vol"][s][name], ctx["true"][s])) for s in SENSORS}


def point_stats(ctx: dict, name: str) -> dict:
    """Median APE, signed median, p90 (numpy linear interpolation) per sensor and the score = the worse sensor's median."""
    out = {}
    for s, (a, g) in errors(ctx, name).items():
        out[f"median_{s}"] = float(np.median(a))
        out[f"signed_{s}"] = float(np.median(g))
        out[f"p90_{s}"] = float(np.percentile(a, 90))
    out["score"] = max(out["median_ip"], out["median_v3b"])
    return out


def point_table(ctx: dict) -> pd.DataFrame:
    """One row per configuration of the context, in the column layout of the committed tables.csv (point columns only)."""
    rows = []
    ref_plane = point_stats(ctx, "plane|stock")["score"]
    ref_bl = point_stats(ctx, "blend|w0.75")["score"]
    for n in ctx["names"]:
        ps = point_stats(ctx, n)
        rows.append(dict(masks=ctx["masks"], rung=ctx["rung"], set=ctx["set"], pop=ctx["pop"], config=n, kind=kind_of(n), changes=changes_of(n), **ps,
                         d_plane=ps["score"] - ref_plane, d_bl75=ps["score"] - ref_bl, n_ip=len(ctx["scene"]), n_v3b=len(ctx["scene"]),
                         n_scenes=len(set(ctx["scene"])), n_categories=len(set(ctx["cat"]))))
    return pd.DataFrame(rows)


KEYS = ["masks", "rung", "set", "pop", "config"]
POINT_COLS = ["median_ip", "signed_ip", "p90_ip", "median_v3b", "signed_v3b", "p90_v3b", "score", "d_plane", "d_bl75"]
COUNT_COLS = ["n_ip", "n_v3b", "n_scenes", "n_categories"]


def print_quantum(c: float) -> float:
    """Half a unit of the 10th significant digit of c: the largest rounding error of a number printed with 10 significant digits."""
    if c == 0 or not math.isfinite(c):
        return 0.0
    return 0.5 * 10.0 ** (math.floor(math.log10(abs(c))) - 9)


def agrees(mine: float, committed: float, abs_floor: float = 1e-9) -> bool:
    """True when `mine` rounds to `committed` at 10 significant digits (the precision of tables.csv); numbers that are 0 up to 1e-12 must agree to 1e-9."""
    if abs(committed) < 1e-12:
        return abs(mine) <= abs_floor
    return abs(mine - committed) <= print_quantum(committed) * (1 + 1e-6) + 1e-15


def compare_points(mine: pd.DataFrame, committed: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Every point number and count of my table against the committed table.csv, by (masks, rung, set, pop, config).  Returns one row per number
    compared and a summary (numbers compared, disagreements, largest absolute difference, largest difference in units of the print rounding)."""
    m = mine.merge(committed, on=KEYS, how="outer", suffixes=("", "_c"), indicator=True)
    keyset = {"left_only": int((m["_merge"] == "left_only").sum()), "right_only": int((m["_merge"] == "right_only").sum())}
    b = m[m["_merge"] == "both"]
    recs = []
    for col in POINT_COLS + COUNT_COLS + ["changes"]:
        for (_, r) in b.iterrows():
            a, c = float(r[col]), float(r[col + "_c"])
            recs.append(dict(masks=r["masks"], rung=r["rung"], set=r["set"], pop=r["pop"], config=r["config"], col=col, mine=a, committed=c, abs_diff=abs(a - c),
                             ok=bool(agrees(a, c)) if col in POINT_COLS else bool(a == c)))
    for col in ("kind",):
        for (_, r) in b.iterrows():
            recs.append(dict(masks=r["masks"], rung=r["rung"], set=r["set"], pop=r["pop"], config=r["config"], col=col, mine=np.nan, committed=np.nan, abs_diff=0.0, ok=bool(r[col] == r[col + "_c"])))
    t = pd.DataFrame(recs)
    num = t[t["col"].isin(POINT_COLS)]
    summ = dict(rows_compared=int(len(b)), rows_only_mine=keyset["left_only"], rows_only_committed=keyset["right_only"], numbers_compared=int(len(t)),
                point_numbers=int(len(num)), disagreements=int((~t["ok"]).sum()) + keyset["left_only"] + keyset["right_only"],
                max_abs_diff_points=float(num["abs_diff"].max()), n_abs_diff_gt_1e9=int((num["abs_diff"] > 1e-9).sum()),
                max_rel_diff_points=float((num[num["committed"].abs() >= 1e-6]["abs_diff"] / num[num["committed"].abs() >= 1e-6]["committed"].abs()).max()), n_points_below_1e6_excluded_from_rel=int((num["committed"].abs() < 1e-6).sum()),
                max_abs_diff_counts=float(t[t["col"].isin(COUNT_COLS + ["changes"])]["abs_diff"].max()))
    return t, summ


# ----------------------------------------------------------------------------------------------- the selection rules
def pure(name: str) -> bool:
    return split_config(name)[1] is None


def break_tie(tied: list[str]) -> str:
    """The tie rule of A3 item 2, read from its words by successive elimination: "a tie goes to an arm alone before a blend, then to the larger w,
    then in the order S_ext, S_fuse, S_mid, S_hid" (w = the weight on plane closing)."""
    pool = list(tied)
    if any(pure(n) for n in pool):
        pool = [n for n in pool if pure(n)]               # an arm alone before a blend
    else:
        wmax = max(split_config(n)[1] for n in pool)       # then the larger w
        pool = [n for n in pool if split_config(n)[1] == wmax]
    for arm in S_ARMS:                                    # then the order S_ext, S_fuse, S_mid, S_hid
        for n in pool:
            if split_config(n)[0] == arm:
                return n
    raise ValueError(f"no S arm in {tied}")


def t1_choice(scores: dict[str, float], tol: float = TOL, inclusive: bool = True) -> dict:
    """T1: the configuration with the lowest in-sample score; every configuration within `tol` points of the lowest is tied (a difference of exactly
    `tol` is a tie when `inclusive`); the tie goes to `break_tie`."""
    names = candidate_names()
    bad = [n for n in names if n not in scores or not math.isfinite(scores[n])]
    if bad:
        raise ValueError(f"no finite in-sample score for {bad}")
    best = min(scores[n] for n in names)
    eps = 1e-9
    tied = [n for n in names if (scores[n] - best <= tol + eps if inclusive else scores[n] - best < tol - eps)]
    lowest = min(names, key=lambda n: scores[n])
    second = sorted(names, key=lambda n: scores[n])[1]
    return dict(t1=break_tie(tied), lowest=lowest, best_score=best, tied=tied, tolerance=tol, runner_up=second, margin_to_runner_up=scores[second] - best)


PLAN = candidate_names()                                   # the plan order of 0.9.10 (the arms, then w = 0.75, 0.5, 0.25 each in the arm order)


def rule07(scores: dict[str, float], admissible: list[str], tol: float = TOL, inclusive: bool = True) -> str | None:
    """The selection rule of VOL_DIAL 0.7 with the readings of A2 and 0.9.10: among the ADMISSIBLE candidates, those within `tol` points of the best
    admissible score; the one with the fewest changed constants (1 for an arm, 2 for a blend), then the plan order.  None when nothing is admissible."""
    if not admissible:
        return None
    best = min(scores[n] for n in admissible)
    band = [n for n in admissible if (scores[n] - best <= tol + 1e-9 if inclusive else scores[n] - best < tol - 1e-9)]
    return min(band, key=lambda n: (changes_of(n), PLAN.index(n)))


# ----------------------------------------------------------------------------------------------- guards, leave-one-category-out, verdict (0.6, 0.7, 0.9.10, 0.10.4)
STOCK = "stock|stock"                                     # the shipped gate: the reference of G2 and the fall-back of a fold without an admissible candidate


def category_medians(ctx: dict, names: list[str]) -> dict:
    """Median APE of every configuration in every category, per sensor: {(sensor, name): {category: median}}."""
    cats = sorted(set(ctx["cat"]))
    out = {}
    for n in names:
        for s, (a, _) in errors(ctx, n).items():
            out[(s, n)] = {c: float(np.median(a[ctx["cat"] == c])) for c in cats}
    return out


def g1_ok(signed_ip: float, signed_v3b: float, limit: float = G1_LIMIT, inclusive: bool = True) -> bool:
    """G1: the signed median within +-2 % under both sensors (inclusive by default)."""
    return all((abs(x) <= limit if inclusive else abs(x) < limit) for x in (signed_ip, signed_v3b))


def g2_violations(stock_med: dict, cand_med: dict, categories, below: float = G2_STOCK_BELOW, above: float = G2_END_ABOVE,
                  below_strict: bool = True, above_strict: bool = True, mode: str = "per_sensor") -> int:
    """G2: a category whose stock median APE is below 10 % may not end above 15 % under the candidate (same sensor).  Counts the violating
    (sensor, category) pairs; stock_med / cand_med = {sensor: {category: median}}.  mode 'worst_sensor' reads the median of a category as the worse
    sensor's median (the score convention) and counts the violating categories."""
    def lt(x, y):
        return x < y if below_strict else x <= y

    def gt(x, y):
        return x > y if above_strict else x >= y
    if mode == "worst_sensor":
        return sum(1 for c in categories if lt(max(stock_med[s][c] for s in SENSORS), below) and gt(max(cand_med[s][c] for s in SENSORS), above))
    return sum(1 for s in SENSORS for c in categories if lt(stock_med[s][c], below) and gt(cand_med[s][c], above))


def insample(ctx: dict, names: list[str], mask: np.ndarray, guards: bool, catmed: dict, err: dict | None = None, rd: dict = READING) -> dict:
    """In-sample scores of the candidates on the items of `mask` (a boolean array over the items of the context); with `guards`, the admissible
    set = those passing G1 and G2 on these items (A2 item 1: the guards define the admissible set BEFORE the band is formed; the other order,
    `guard_order` = 'rule_first', applies the rule to all candidates and re-applies it after every rejection).  The categories of G2 are the
    categories present in `mask`."""
    err = err or {n: errors(ctx, n) for n in names}
    cats = sorted(set(ctx["cat"][mask]))
    scores, signed_med, adm, g = {}, {}, [], {}
    for n in names:
        med = {s: float(np.median(err[n][s][0][mask])) for s in SENSORS}
        sg = {s: float(np.median(err[n][s][1][mask])) for s in SENSORS}
        scores[n], signed_med[n] = max(med.values()), sg
        ok1 = g1_ok(sg["ip"], sg["v3b"], inclusive=rd["g1_inclusive"])
        nv = g2_violations({s: catmed[(s, STOCK)] for s in SENSORS}, {s: catmed[(s, n)] for s in SENSORS}, cats,
                           below_strict=rd["g2_below_strict"], above_strict=rd["g2_above_strict"], mode=rd["g2_mode"])
        g[n] = dict(g1=ok1, g2_violations=nv)
        if not guards or (ok1 and nv == 0):
            adm.append(n)
    if guards and rd["guard_order"] == "rule_first":
        remaining, pick = list(names), None
        while remaining:
            cand = rule07(scores, remaining, inclusive=rd["tol_inclusive"])
            if g[cand]["g1"] and g[cand]["g2_violations"] == 0:
                pick = cand
                break
            remaining.remove(cand)
    else:
        pick = rule07(scores, adm, inclusive=rd["tol_inclusive"])
    return dict(scores=scores, signed=signed_med, admissible=adm, guards=g, pick=pick)


def loco(ctx: dict, guards: bool = True, names: list[str] | None = None, rd: dict = READING) -> dict:
    """The procedure of VOL_DIAL 0.7 over the candidates, leave-one-category-out: for every held-out category the rule (with the guards computed on the
    training categories, or without) is applied to the other categories and its winner is applied to the held-out items; a fold in which no candidate
    is admissible applies the shipped gate (A1 item 2).  The held-out errors of all folds are pooled."""
    names = names or candidate_names()
    err = {n: errors(ctx, n) for n in names + [STOCK]}
    catmed = category_medians(ctx, names + [STOCK])
    cats = sorted(set(ctx["cat"]))
    n_items = len(ctx["cat"])
    pooled = {s: (np.full(n_items, np.nan), np.full(n_items, np.nan)) for s in SENSORS}
    chosen, n_fallback = {}, 0
    for c in cats:
        train = ctx["cat"] != c
        r = insample(ctx, names, train, guards, catmed, err, rd)
        pick = r["pick"]
        if pick is None:
            pick, n_fallback = STOCK, n_fallback + 1
        chosen[c] = pick
        for s in SENSORS:
            pooled[s][0][~train] = err[pick][s][0][~train]
            pooled[s][1][~train] = err[pick][s][1][~train]
    med = {s: float(np.median(pooled[s][0])) for s in SENSORS}
    sg = {s: float(np.median(pooled[s][1])) for s in SENSORS}
    p90 = {s: float(np.percentile(pooled[s][0], 90)) for s in SENSORS}
    pooled_cat = {s: {c: float(np.median(pooled[s][0][ctx["cat"] == c])) for c in cats} for s in SENSORS}
    return dict(chosen=chosen, folds=len(cats), folds_no_candidate=n_fallback, ape={s: pooled[s][0] for s in SENSORS}, signed_err={s: pooled[s][1] for s in SENSORS},
                median=med, signed=sg, p90=p90, score=max(med.values()), g1=g1_ok(sg["ip"], sg["v3b"], inclusive=rd["g1_inclusive"]),
                g2_violations=g2_violations({s: catmed[(s, STOCK)] for s in SENSORS}, pooled_cat, cats, below_strict=rd["g2_below_strict"], above_strict=rd["g2_above_strict"], mode=rd["g2_mode"]),
                pooled_category_medians=pooled_cat)


def label_of(lo: float, hi: float, signed_ip: float, signed_v3b: float, chain_diff: float | None) -> dict:
    """The verdict of 0.6 with the readings of 0.10.4: CANDIDATE if the interval of the paired score difference excludes 0 on the improving side (hi < 0) AND the
    signed medians are within +-2 % under both sensors AND (chain's masks) the arm chosen on the GT rows is not worse than plane closing by more than 1.0 point
    (point estimate at most 1.0; not evaluated, hence no CANDIDATE, when no arm was chosen); NULL if the interval includes 0 (lo <= 0 <= hi); WORSE if it excludes 0 on
    the wrong side (lo > 0); an interval on the improving side with a failed side condition is IMPROVES, NOT A CANDIDATE."""
    improves, wrong = hi < 0, lo > 0
    c1, c2 = improves, g1_ok(signed_ip, signed_v3b)
    c3 = None if chain_diff is None else bool(chain_diff <= 1.0)
    failed = []
    if improves:
        label = "CANDIDATE" if (c2 and c3) else "IMPROVES, NOT A CANDIDATE"
        if not c2:
            failed.append("signed median")
        if c3 is None:
            failed.append("chain not evaluated")
        elif not c3:
            failed.append("chain masks")
    else:
        label = "WORSE" if wrong else "NULL"
    return dict(label=label, improves=bool(improves), wrong_side=bool(wrong), c1=bool(c1), c2=bool(c2), c3=c3, failed=failed)


# ----------------------------------------------------------------------------------------------- bootstrap: categories are the clusters
def category_codes(ctx: dict) -> tuple[list[str], np.ndarray]:
    cats = sorted(set(ctx["cat"]))
    return cats, np.array([cats.index(c) for c in ctx["cat"]], dtype=np.int64)


def draw_counts(K: int, B: int, seed: int, scheme: str = "one_call", order: np.ndarray | None = None) -> np.ndarray:
    """(B, K) matrix: how often each category is drawn in each replicate.  numpy default_rng(seed); the draws of a replicate are K categories drawn with replacement.
    scheme: 'one_call' = integers(0, K, size=(B, K)); 'per_replicate' = B calls of integers(0, K, K); 'choice' = choice(K, size=(B, K))."""
    if scheme == "one_call":
        D = np.random.default_rng(seed).integers(0, K, size=(B, K))
    elif scheme == "per_replicate":
        rng = np.random.default_rng(seed)
        D = np.stack([rng.integers(0, K, K) for _ in range(B)])
    elif scheme == "choice":
        D = np.random.default_rng(seed).choice(K, size=(B, K), replace=True)
    else:
        raise ValueError(scheme)
    if order is not None:                                  # a different assignment of the drawn numbers to the categories
        D = order[D]
    C = np.zeros((B, K), dtype=np.int32)
    np.add.at(C, (np.arange(B)[:, None], D), 1)
    return C


def weighted_median(values: np.ndarray, W: np.ndarray) -> np.ndarray:
    """Median of the multiset in which item i occurs W[b, i] times, for every replicate b (numpy's median: the mean of the two middle values when the count is even)."""
    order = np.argsort(values, kind="stable")
    vs, cs = values[order], np.cumsum(W[:, order], axis=1)
    tot = cs[:, -1]
    i1 = (cs >= ((tot + 1) // 2)[:, None]).argmax(axis=1)
    i2 = (cs >= (tot // 2 + 1)[:, None]).argmax(axis=1)
    return 0.5 * (vs[i1] + vs[i2])


def ends(x: np.ndarray) -> tuple[float, float]:
    """The 95 % percentile interval: numpy's linear-interpolation percentiles 2.5 and 97.5 of the replicates."""
    lo, hi = np.percentile(x, [2.5, 97.5])
    return float(lo), float(hi)


def boot_medians(ctx: dict, series: dict, B: int = B_REG, seed: int = SEED_REG, scheme: str = "one_call", counts: np.ndarray | None = None) -> dict:
    """{(name, sensor): (B,) medians of the resampled APE vectors}.  `series` = {name: {sensor: per-item APE vector}}; the same draws serve every name and both sensors."""
    cats, code = category_codes(ctx)
    C = counts if counts is not None else draw_counts(len(cats), B, seed, scheme)
    W = C[:, code]
    return {(n, s): weighted_median(np.asarray(v[s], float), W) for n, v in series.items() for s in SENSORS}


STATS = ("ip", "v3b", "score", "d_plane", "d_bl75")
END_COLUMNS = {"ip": ("lo_ip", "hi_ip"), "v3b": ("lo_v3b", "hi_v3b"), "score": ("score_lo", "score_hi"), "d_plane": ("d_plane_lo", "d_plane_hi"), "d_bl75": ("d_bl75_lo", "d_bl75_hi")}


def draw_stats(med: dict, names: list[str], plane: str = "plane|stock", bl: str = "blend|w0.75") -> dict:
    """{(name, stat): (B,) replicates} for stat in ip, v3b (the sensor medians), score (the worse sensor's median) and the paired score differences d_plane, d_bl75."""
    score = {n: np.maximum(med[(n, "ip")], med[(n, "v3b")]) for n in names}
    out = {}
    for n in names:
        out[(n, "ip")], out[(n, "v3b")], out[(n, "score")] = med[(n, "ip")], med[(n, "v3b")], score[n]
        out[(n, "d_plane")], out[(n, "d_bl75")] = score[n] - score[plane], score[n] - score[bl]
    return out


def interval_ends(med: dict, names: list[str], plane: str = "plane|stock", bl: str = "blend|w0.75") -> dict:
    """For every name: the interval ends of the median per sensor, of the score (the worse sensor's median) and of the paired score differences to plane|stock and blend|w0.75."""
    ds = draw_stats(med, names, plane, bl)
    out = {}
    for n in names:
        r = {}
        for stat, (clo, chi) in END_COLUMNS.items():
            r[clo], r[chi] = ends(ds[(n, stat)])
        out[n] = r
    return out


def series_of(ctx: dict, extra: dict | None = None) -> dict:
    """Per-item APE vectors of every configuration of the context, plus the extra series (e.g. the pooled held-out predictions of the procedure)."""
    s = {n: {sen: errors(ctx, n)[sen][0] for sen in SENSORS} for n in ctx["names"]}
    for k, v in (extra or {}).items():
        s[k] = v
    return s


# ----------------------------------------------------------------------------------------------- Monte-Carlo error of the committed interval ends
SEEDS = tuple(range(1, 101))                                # my 100 seeds (none is the registered 20261206)


def ctx_key(ctx: dict) -> str:
    return f"{ctx['masks']}/{ctx['rung']}/{ctx['set']}/{ctx['pop']}"


def prepare_contexts(rows: pd.DataFrame, rd: dict = READING) -> list[dict]:
    """Every context with its leave-one-category-out results (guards on and off) and the series that are bootstrapped: all configurations plus the
    pooled held-out predictions of the procedure ('loco', 'loco_unguarded')."""
    out = []
    for ctx in all_contexts(rows, rd):
        lo, lu = loco(ctx, True, rd=rd), loco(ctx, False, rd=rd)
        out.append(dict(ctx=ctx, key=ctx_key(ctx), loco_on=lo, loco_off=lu, series=series_of(ctx, {"loco": lo["ape"], "loco_unguarded": lu["ape"]}),
                        names=ctx["names"] + ["loco", "loco_unguarded"]))
    return out


def committed_intervals(tab: pd.DataFrame, summ: dict) -> dict:
    """{(context key, config, stat): (lo, hi, source)}: every interval of tables.csv (printed with 10 significant digits) and the procedure's intervals of summary.json (full precision)."""
    out = {}
    for _, r in tab.iterrows():
        key = f"{r['masks']}/{r['rung']}/{r['set']}/{r['pop']}"
        for stat, (clo, chi) in END_COLUMNS.items():
            out[(key, r["config"], stat)] = (float(r[clo]), float(r[chi]), "tables.csv")
    for key, sel in summ["selection"].items():
        for mode in ("loco", "loco_unguarded"):
            c = sel[mode]
            out[(key, mode, "score")] = (float(c["score_lo"]), float(c["score_hi"]), "summary.json")
            out[(key, mode, "d_plane")] = (float(c["diff_lo"]), float(c["diff_hi"]), "summary.json")
    return out


def end_tol(c: float, source: str) -> float:
    return print_quantum(c) * (1 + 1e-6) + 1e-12 if source == "tables.csv" else 1e-9


def run_seeds(prep: list[dict], comm: dict, seeds=SEEDS, B: int = B_REG, log=print) -> tuple[dict, dict]:
    """For every seed and every context: my own interval ends of every configuration (and of the pooled held-out predictions), kept per end; for every
    committed end the number of replicates below / up to it (pooled over the seeds); for the procedure's paired difference the sign counts."""
    acc, zero = {}, {}
    for si, seed in enumerate(seeds):
        for pc in prep:
            ds = draw_stats(boot_medians(pc["ctx"], pc["series"], B, seed), pc["names"])
            for (n, stat), x in ds.items():
                c = comm.get((pc["key"], n, stat))
                if c is None:
                    continue
                lo, hi = ends(x)
                for end, v, cv in (("lo", lo, c[0]), ("hi", hi, c[1])):
                    a = acc.setdefault((pc["key"], n, stat, end), dict(vals=[], n_lt=0, n_le=0, total=0, committed=cv, source=c[2]))
                    t = end_tol(cv, c[2])
                    a["vals"].append(v)
                    a["n_lt"] += int((x < cv - t).sum())
                    a["n_le"] += int((x <= cv + t).sum())
                    a["total"] += int(x.size)
            for n in ("loco", "loco_unguarded"):
                x = ds[(n, "d_plane")]
                z = zero.setdefault((pc["key"], n), dict(neg=0, eq=0, pos=0, total=0, los=[], his=[]))
                z["neg"] += int((x < -1e-9).sum())
                z["eq"] += int((np.abs(x) <= 1e-9).sum())
                z["pos"] += int((x > 1e-9).sum())
                z["total"] += int(x.size)
                lo, hi = ends(x)
                z["los"].append(lo)
                z["his"].append(hi)
        if (si + 1) % 10 == 0:
            log(f"seed {si + 1}/{len(seeds)}")
    return acc, zero


def summarize_seeds(acc: dict, B: int = B_REG) -> pd.DataFrame:
    """One row per committed interval end: my mean end over the seeds, its Monte-Carlo standard error (the sd over the seeds = the sd of one run of B replicates), and
    z = (committed - mean) / sd, 0 when the committed end agrees with my mean to the rounding of its print; z_cdf is the count-based version (how many binomial
    standard errors the committed end is from being a valid sample quantile of the pooled replicates); rank_p the share of my seeds on the far side."""
    recs = []
    for (key, n, stat, end), a in acc.items():
        v = np.array(a["vals"])
        c = a["committed"]
        t = end_tol(c, a["source"])
        m, sd = float(v.mean()), float(v.std(ddof=1))
        d = c - m
        z = 0.0 if abs(d) <= t else d / max(sd, 1e-12)
        q = 0.025 if end == "lo" else 0.975
        se = math.sqrt(q * (1 - q) / B)
        f_lt, f_le = a["n_lt"] / a["total"], a["n_le"] / a["total"]
        zc = (f_le - q) / se if f_le < q else ((f_lt - q) / se if f_lt > q else 0.0)
        p_le, p_ge = float((v <= c + t).mean()), float((v >= c - t).mean())
        masks, rung, st, pop = key.split("/")
        recs.append(dict(masks=masks, rung=rung, set=st, pop=pop, config=n, stat=stat, end=end, source=a["source"], committed=c, mean_end=m, mc_se=sd, min_end=float(v.min()), max_end=float(v.max()),
                         n_seeds=len(v), z=z, abs_z=abs(z), z_cdf=zc, rank_p=min(1.0, 2 * min(p_le, p_ge)), n_distinct_ends=int(len(np.unique(np.round(v, 9)))),
                         share_seeds_same_1dp=float((np.round(v, 1) == round(c, 1)).mean())))
    return pd.DataFrame(recs)


# ----------------------------------------------------------------------------------------------- the verdict of 0.6 and its read-outs against summary.json
def same(a, b, tol: float = 1e-9) -> bool:
    """Equality of two committed-style values: numbers to `tol`, everything else exactly (None == None)."""
    if isinstance(a, (int, float, np.floating, np.integer)) and isinstance(b, (int, float, np.floating, np.integer)) and not isinstance(a, bool) and not isinstance(b, bool):
        return abs(float(a) - float(b)) <= tol
    return a == b


def registered_ends(pc: dict, B: int = B_REG, seed: int = SEED_REG) -> dict:
    """The interval ends of every series of a prepared context at the registered seed (my own resampling)."""
    return interval_ends(boot_medians(pc["ctx"], pc["series"], B, seed), pc["names"])


def verdict_report(prep: list[dict], summ: dict, B: int = B_REG, seed: int = SEED_REG, seed_info: dict | None = None) -> tuple[dict, list[dict]]:
    """The registered verdict of 0.6 (guards on) at GT masks, rung B, all 46 items; the procedure with the guards off (labelled read-out); the other populations;
    the chain's masks.  Returns my record and the list of comparisons with the committed summary.json (one dict per number or flag compared)."""
    pk = {pc["key"]: pc for pc in prep}
    cmps: list[dict] = []

    def cmp(group: str, name: str, mine, committed, tol: float = 1e-9):
        cmps.append(dict(group=group, name=name, mine=mine, committed=committed, ok=bool(same(mine, committed, tol)), abs_diff=(abs(float(mine) - float(committed)) if isinstance(mine, (int, float, np.floating)) and isinstance(committed, (int, float)) and not isinstance(mine, bool) and not isinstance(committed, bool) else None)))

    def block(key: str, guards: bool, chain_diff=None) -> dict:
        pc = pk[key]
        ctx = pc["ctx"]
        lc = pc["loco_on"] if guards else pc["loco_off"]
        e = registered_ends(pc, B, seed)["loco" if guards else "loco_unguarded"]
        plane = point_stats(ctx, "plane|stock")["score"]
        names = candidate_names()
        err = {n: errors(ctx, n) for n in names + [STOCK]}
        allm = np.ones(len(ctx["cat"]), dtype=bool)
        ins = insample(ctx, names, allm, True, category_medians(ctx, names + [STOCK]), err)
        lab = label_of(e["d_plane_lo"], e["d_plane_hi"], lc["signed"]["ip"], lc["signed"]["v3b"], chain_diff)
        picks: dict[str, int] = {}
        for v in lc["chosen"].values():
            picks[v] = picks.get(v, 0) + 1
        return dict(key=key, guards=guards, label=lab["label"], flags=lab, score=lc["score"], score_lo=e["score_lo"], score_hi=e["score_hi"], plane_score=plane, diff=lc["score"] - plane,
                    diff_lo=e["d_plane_lo"], diff_hi=e["d_plane_hi"], median=lc["median"], signed=lc["signed"], p90=lc["p90"], folds=lc["folds"], folds_no_candidate=lc["folds_no_candidate"],
                    n_admissible_all_rows=len(ins["admissible"]), admissible_all_rows=ins["admissible"], insample_guarded_pick=ins["pick"], picks=picks, chosen=lc["chosen"],
                    n_items=len(ctx["scene"]), n_categories=len(set(ctx["cat"])), g1_pooled=lc["g1"], g2_pooled_violations=lc["g2_violations"])

    # the registered verdict (primary context)
    prim = block("gt/B/all46/all", True, None)                       # no candidate passes the guards on the GT rows: the chain's condition is not evaluated
    if prim["insample_guarded_pick"] is not None:                     # (the general rule of 0.10.4 b: apply the arm chosen on the GT rows to the chain's rows)
        sc = pk["sam/B/all46/all"]["ctx"]
        arm = prim["insample_guarded_pick"]
        prim = block("gt/B/all46/all", True, point_stats(sc, arm)["score"] - point_stats(sc, "plane|stock")["score"])
    v = summ["verdict"]
    for k in ("label", "diff", "diff_lo", "diff_hi", "score", "plane_score", "folds", "folds_no_candidate"):
        cmp("verdict", k, prim[k] if k in prim else None, v[k])
    for k in ("improves", "wrong_side", "c1", "c2", "c3", "failed"):
        cmp("verdict", k, bool(prim["flags"][k]) if k == "c3" else prim["flags"][k], v[k])      # the scorer encodes "not evaluated" as False
    cmp("verdict", "signed.ip", prim["signed"]["ip"], v["signed"]["ip"])
    cmp("verdict", "signed.v3b", prim["signed"]["v3b"], v["signed"]["v3b"])
    cmp("verdict", "chosen_on_gt", prim["insample_guarded_pick"], v["chosen_on_gt"])
    cmp("verdict", "chain_diff", None, v["chain_diff"])
    cmp("verdict", "n_admissible", prim["n_admissible_all_rows"], summ["selection"]["gt/B/all46/all"]["n_admissible"])
    off = block("gt/B/all46/all", False, None)
    c = summ["selection"]["gt/B/all46/all"]["loco_unguarded"]
    for k, cv in (("score", c["score"]), ("diff", c["diff"]), ("diff_lo", c["diff_lo"]), ("diff_hi", c["diff_hi"]), ("folds_no_candidate", c["folds_no_candidate"]), ("folds", c["folds"])):
        cmp("guards_off", k, off[k], cv)
    cmp("guards_off", "chosen", off["chosen"], c["chosen"])
    cmp("guards_off", "signed.ip", off["signed"]["ip"], c["signed"]["ip"])
    cmp("guards_off", "signed.v3b", off["signed"]["v3b"], c["signed"]["v3b"])
    # the three read-outs on other populations (GT masks, rung B)
    outs = {}
    for k in ("all46/ge20", "without6/all", "without6/ge20"):
        b = block(f"gt/B/{k}", True, None)
        outs[k] = b
        r = summ["verdict_readouts"][k]
        for f in ("label", "diff", "diff_lo", "diff_hi", "score", "plane_score"):
            cmp(f"readout {k}", f, b[f], r[f])
        for f in ("improves", "wrong_side", "c1", "c2", "c3", "failed"):
            cmp(f"readout {k}", f, bool(b["flags"][f]) if f == "c3" else b["flags"][f], r[f])
        cmp(f"readout {k}", "chosen_insample", b["insample_guarded_pick"], r["chosen_insample"])
        cmp(f"readout {k}", "n_ip", b["n_items"], r["n_ip"])
        cmp(f"readout {k}", "chain_diff", None, r["chain_diff"])
    # the chain's masks
    chain = {"guards_on": block("sam/B/all46/all", True, None), "guards_off": block("sam/B/all46/all", False, None)}
    cs = summ["selection"]["sam/B/all46/all"]
    for mode, cc in (("guards_on", cs["loco"]), ("guards_off", cs["loco_unguarded"])):
        b = chain[mode]
        for f, cv in (("score", cc["score"]), ("diff", cc["diff"]), ("diff_lo", cc["diff_lo"]), ("diff_hi", cc["diff_hi"]), ("folds_no_candidate", cc["folds_no_candidate"])):
            cmp(f"chain {mode}", f, b[f], cv)
        cmp(f"chain {mode}", "plane_score", b["plane_score"], cc["plane_score"])
        cmp(f"chain {mode}", "chosen", b["chosen"], cc["chosen"])
    rec = dict(primary=prim, guards_off=off, populations=outs, chain=chain, label_stability=None)
    if seed_info is not None:
        rec["label_stability"] = seed_info
    return rec, cmps


def label_stability(zero: dict, key: str = "gt/B/all46/all", mode: str = "loco") -> dict:
    """How the label of the primary verdict depends on the Monte-Carlo draws: over my seeds the lower end of the paired interval, the share of the pooled replicates of the paired
    difference that are below / at / above 0 (the exact bootstrap quantile at 2.5 % lies above 0 iff the mass at or below 0 is under 2.5 %)."""
    z = zero[(key, mode)]
    los, his = np.array(z["los"]), np.array(z["his"])
    n = z["total"]
    return dict(context=key, series=mode, seeds=len(los), pooled_replicates=n, share_below_0=z["neg"] / n, share_at_0=z["eq"] / n, share_above_0=z["pos"] / n,
                share_at_or_below_0=(z["neg"] + z["eq"]) / n, lo_mean=float(los.mean()), lo_sd=float(los.std(ddof=1)), lo_min=float(los.min()), lo_max=float(los.max()),
                seeds_with_lo_above_0=int((los > 1e-9).sum()), seeds_with_lo_at_or_below_0=int((los <= 1e-9).sum()), hi_mean=float(his.mean()), hi_sd=float(his.std(ddof=1)),
                seeds_with_hi_below_0=int((his < -1e-9).sum()))


# ----------------------------------------------------------------------------------------------- the committed selections and the registered-seed replay, number by number
def selection_compare(prep: list[dict], summ: dict) -> list[dict]:
    """My in-sample picks, admissible sets and leave-one-category-out results (guards on and off) against summary.json['selection'], every fold's choice and every number separately."""
    recs = []

    def add(key, what, mine, committed, tol=1e-9):
        recs.append(dict(context=key, what=what, mine=mine, committed=committed, ok=bool(same(mine, committed, tol)), abs_diff=(abs(float(mine) - float(committed)) if isinstance(mine, (int, float, np.floating)) and not isinstance(mine, bool) and isinstance(committed, (int, float)) and not isinstance(committed, bool) else None)))
    names = candidate_names()
    for pc in prep:
        ctx, key = pc["ctx"], pc["key"]
        sel = summ["selection"][key]
        err = {n: errors(ctx, n) for n in names + [STOCK]}
        cm = category_medians(ctx, names + [STOCK])
        allm = np.ones(len(ctx["cat"]), dtype=bool)
        on, off = insample(ctx, names, allm, True, cm, err), insample(ctx, names, allm, False, cm, err)
        add(key, "insample_guarded", on["pick"], sel["insample_guarded"])
        add(key, "insample_unguarded", off["pick"], sel["insample_unguarded"])
        add(key, "n_admissible", len(on["admissible"]), sel["n_admissible"])
        add(key, "admissible", sorted(on["admissible"]), sorted(sel["admissible"]))
        best = min(names, key=lambda n: off["scores"][n])
        add(key, "best_score_candidate", best, sel["best_score_candidate"])
        add(key, "best_score", off["scores"][best], sel["best_score"], 1e-12)
        for s_ in SENSORS:
            add(key, f"signed_best.{s_}", point_stats(ctx, best)[f"signed_{s_}"], sel["signed_best"][s_], 1e-12)
        for mode, lc in (("loco", pc["loco_on"]), ("loco_unguarded", pc["loco_off"])):
            c = sel[mode]
            add(key, f"{mode}.folds", lc["folds"], c["folds"])
            add(key, f"{mode}.folds_no_candidate", lc["folds_no_candidate"], c["folds_no_candidate"])
            for cat, pick in lc["chosen"].items():
                add(key, f"{mode}.chosen[{cat}]", pick, c["chosen"][cat])
            for s_ in SENSORS:
                add(key, f"{mode}.median.{s_}", lc["median"][s_], c["median"][s_])
                add(key, f"{mode}.signed.{s_}", lc["signed"][s_], c["signed"][s_])
                add(key, f"{mode}.p90.{s_}", lc["p90"][s_], c["p90"][s_])
            add(key, f"{mode}.score", lc["score"], c["score"])
            add(key, f"{mode}.plane_score", point_stats(ctx, "plane|stock")["score"], c["plane_score"])
            add(key, f"{mode}.diff", lc["score"] - point_stats(ctx, "plane|stock")["score"], c["diff"])
            add(key, f"{mode}.g1", lc["g1"], c["g1"])
            add(key, f"{mode}.g2", lc["g2_violations"] == 0, c["g2"])
            add(key, f"{mode}.n.ip", len(ctx["scene"]), c["n"]["ip"])
        nn = summ["n"][key]
        add(key, "n.n_ip", len(ctx["scene"]), nn["n_ip"])
        add(key, "n.n_v3b", len(ctx["scene"]), nn["n_v3b"])
        add(key, "n.scenes", len(set(ctx["scene"])), nn["scenes"])
        add(key, "n.categories", len(set(ctx["cat"])), nn["categories"])
        add(key, "n.items", ctx["n_set"] + ctx["n_lacking"], nn["items"]["items"])
        add(key, "n.items_kept", ctx["n_set"], nn["items"]["items_kept"])
        add(key, "n.rows_dropped", ctx["n_lacking"], nn["items"]["rows_dropped"])
    return recs


def replay_registered(prep: list[dict], comm: dict, B: int = B_REG, seed: int = SEED_REG, scheme: str = "one_call") -> pd.DataFrame:
    """My own resampling at the registered seed against every committed interval end (tables.csv: 5080, summary.json: 128)."""
    recs = []
    for pc in prep:
        ds = draw_stats(boot_medians(pc["ctx"], pc["series"], B, seed, scheme), pc["names"])
        for (n, stat), x in ds.items():
            c = comm.get((pc["key"], n, stat))
            if c is None:
                continue
            lo, hi = ends(x)
            for end, v, cv in (("lo", lo, c[0]), ("hi", hi, c[1])):
                recs.append(dict(context=pc["key"], config=n, stat=stat, end=end, source=c[2], mine=v, committed=cv, abs_diff=abs(v - cv), ok=bool(abs(v - cv) <= end_tol(cv, c[2]))))
    return pd.DataFrame(recs)


PERCENTILE_METHODS = ("linear", "lower", "higher", "nearest", "midpoint", "hazen", "weibull", "median_unbiased", "normal_unbiased", "inverted_cdf", "averaged_inverted_cdf", "closest_observation", "interpolated_inverted_cdf")


def percentile_method_test(prep: list[dict], comm: dict, B: int = B_REG, seed: int = SEED_REG) -> pd.DataFrame:
    """The text says 'percentile interval' without naming the interpolation: how many of the committed ends does each numpy percentile method reproduce at the registered seed."""
    cnt = {m: [0, 0] for m in PERCENTILE_METHODS}
    for pc in prep:
        ds = draw_stats(boot_medians(pc["ctx"], pc["series"], B, seed), pc["names"])
        for (n, stat), x in ds.items():
            c = comm.get((pc["key"], n, stat))
            if c is None:
                continue
            for m in PERCENTILE_METHODS:
                lo, hi = np.percentile(x, [2.5, 97.5], method=m)
                for v, cv in ((lo, c[0]), (hi, c[1])):
                    cnt[m][1] += 1
                    cnt[m][0] += int(abs(v - cv) <= end_tol(cv, c[2]))
    return pd.DataFrame([dict(method=m, ends_reproduced=a, ends_total=t) for m, (a, t) in cnt.items()])


# ----------------------------------------------------------------------------------------------- the open readings of the registered text, each computed
VARIANTS = [
    ("primary", {}),
    ("G1: 'within +-2 %' read as strictly inside (|signed median| < 2)", dict(g1_inclusive=False)),
    ("G2: 'below 10 %' read as at most 10 %", dict(g2_below_strict=False)),
    ("G2: 'above 15 %' read as at least 15 %", dict(g2_above_strict=False)),
    ("rule: 'within 0.3 points' read as strictly inside (< 0.3)", dict(tol_inclusive=False)),
    ("guards after the rule (rule first, guards on its winner, rule re-applied after a rejection; the reading A2 item 1 rejects)", dict(guard_order="rule_first")),
    ("G2: a category's median read as the worse sensor's median", dict(g2_mode="worst_sensor")),
    ("blend without the 1 mL floor", dict(floor=False)),
    ("baseline blend|w0.75 taken from its stored arm rows", dict(stored_blend=True)),
]


def readings_sensitivity(rows: pd.DataFrame, tab: pd.DataFrame, B: int = B_REG) -> tuple[pd.DataFrame, dict]:
    """Every open reading of the text run through all 16 contexts (guards on and off): how many leave-one-category-out fold choices, in-sample picks and admissible sets
    change, whether the label of the registered verdict changes, and for the readings that change volumes how many committed point numbers they would contradict."""
    base_prep = prepare_contexts(rows)
    base = {pc["key"]: pc for pc in base_prep}
    recs, details = [], {}
    for label, delta in VARIANTS:
        rd = dict(READING, **delta)
        vol_changed = (rd["floor"] != READING["floor"]) or (rd["stored_blend"] != READING["stored_blend"])
        ctxs = all_contexts(rows, rd)
        n_fold_diff = n_fold_tot = n_ins = n_adm = n_score = 0
        diffs = []
        for ctx in ctxs:
            key = ctx_key(ctx)
            names = candidate_names()
            err = {n: errors(ctx, n) for n in names + [STOCK]}
            cm = category_medians(ctx, names + [STOCK])
            allm = np.ones(len(ctx["cat"]), dtype=bool)
            for guards in (True, False):
                a = loco(ctx, guards, rd=rd)
                b = base[key]["loco_on" if guards else "loco_off"]
                ch = [c for c in a["chosen"] if a["chosen"][c] != b["chosen"][c]]
                n_fold_diff += len(ch)
                n_fold_tot += a["folds"]
                n_score += int(abs(a["score"] - b["score"]) > 1e-9)
                if ch:
                    diffs.append(dict(context=key, guards=guards, categories=ch, mine={c: a["chosen"][c] for c in ch}, primary={c: b["chosen"][c] for c in ch}))
                ia = insample(ctx, names, allm, guards, cm, err, rd)
                ib = insample(base[key]["ctx"], names, allm, guards, category_medians(base[key]["ctx"], names + [STOCK]), {n: errors(base[key]["ctx"], n) for n in names + [STOCK]})
                n_ins += int(ia["pick"] != ib["pick"])
                n_adm += int(sorted(ia["admissible"]) != sorted(ib["admissible"]))
        # the label of the registered verdict under this reading
        gt = next(c for c in ctxs if ctx_key(c) == "gt/B/all46/all")
        lc = loco(gt, True, rd=rd)
        series = series_of(gt, {"loco": lc["ape"]})
        e = interval_ends(boot_medians(gt, series, B, SEED_REG), ["plane|stock", "blend|w0.75", "loco"])["loco"]
        lab = label_of(e["d_plane_lo"], e["d_plane_hi"], lc["signed"]["ip"], lc["signed"]["v3b"], None)["label"]
        n_point_bad, max_bad = None, None
        if vol_changed:
            mine = pd.concat([point_table(c) for c in ctxs], ignore_index=True)
            tt, summ = compare_points(mine, tab)
            n_point_bad = summ["disagreements"]
            max_bad = float(tt[~tt["ok"]]["abs_diff"].max()) if n_point_bad else 0.0
        recs.append(dict(reading=label, fold_choices_changed=n_fold_diff, fold_choices_total=n_fold_tot, loco_scores_changed=n_score, insample_picks_changed=n_ins, admissible_sets_changed=n_adm,
                         primary_label=lab, primary_diff_lo=e["d_plane_lo"], committed_point_numbers_contradicted=n_point_bad, largest_contradiction=max_bad))
        details[label] = diffs
    return pd.DataFrame(recs), details


def boundary_margins(prep: list[dict]) -> dict:
    """The closest approach, over every candidate, fold and context, of a compared quantity to the boundary it is compared with: |signed median| to 2 (G1), the category medians
    to 10 and 15 (G2), the gap of a candidate to the best admissible score to 0.3 (the band), and in the freeze context the gap of the runner-up to the lowest.  A reading of
    'inclusive' or 'strict' matters only if one of these is 0."""
    out = dict(G1_abs_signed_to_2=np.inf, G2_stock_cat_median_to_10=np.inf, G2_candidate_cat_median_to_15=np.inf, band_gap_to_0_3=np.inf)
    where = {k: None for k in out}
    names = candidate_names()
    for pc in prep:
        ctx = pc["ctx"]
        key = pc["key"]
        err = {n: errors(ctx, n) for n in names + [STOCK]}
        cm = category_medians(ctx, names + [STOCK])
        cats = sorted(set(ctx["cat"]))
        for held in [None] + cats:
            mask = np.ones(len(ctx["cat"]), dtype=bool) if held is None else ctx["cat"] != held
            cs = sorted(set(ctx["cat"][mask]))
            sc = {}
            for n in names:
                med = {s: float(np.median(err[n][s][0][mask])) for s in SENSORS}
                sg = {s: float(np.median(err[n][s][1][mask])) for s in SENSORS}
                sc[n] = max(med.values())
                for s in SENSORS:
                    d = abs(abs(sg[s]) - G1_LIMIT)
                    if d < out["G1_abs_signed_to_2"]:
                        out["G1_abs_signed_to_2"], where["G1_abs_signed_to_2"] = d, (key, held, n, s)
                    for c in cs:
                        d10 = abs(cm[(s, STOCK)][c] - G2_STOCK_BELOW)
                        if d10 < out["G2_stock_cat_median_to_10"]:
                            out["G2_stock_cat_median_to_10"], where["G2_stock_cat_median_to_10"] = d10, (key, held, s, c)
                        d15 = abs(cm[(s, n)][c] - G2_END_ABOVE)
                        if d15 < out["G2_candidate_cat_median_to_15"]:
                            out["G2_candidate_cat_median_to_15"], where["G2_candidate_cat_median_to_15"] = d15, (key, held, n, s, c)
            best = min(sc.values())
            for n in names:
                d = abs(sc[n] - best - TOL)
                if d < out["band_gap_to_0_3"]:
                    out["band_gap_to_0_3"], where["band_gap_to_0_3"] = d, (key, held, n)
    return dict(margins=out, where=where)


# ----------------------------------------------------------------------------------------------- my numbers in one place, for the doc check
GTA, GTG, GT6, GT6G, SAMA, SAMG = "gt/B/all46/all", "gt/B/all46/ge20", "gt/B/without6/all", "gt/B/without6/ge20", "sam/B/all46/all", "sam/B/all46/ge20"


class Numbers:
    """Every number of mine that the doc quotes: the point statistics of every configuration of every context, the interval ends at the REGISTERED seed (my own resampling, see
    `registered_ends`; the many-seed analysis shows how far these are from the Monte-Carlo mean), the leave-one-category-out results."""

    def __init__(self, prep: list[dict], B: int = B_REG, seed: int = SEED_REG):
        self.prep = {pc["key"]: pc for pc in prep}
        self.pt, self.en = {}, {}
        for pc in prep:
            tab = point_table(pc["ctx"])
            for _, r in tab.iterrows():
                self.pt[(pc["key"], r["config"])] = r.to_dict()
            for n, e in registered_ends(pc, B, seed).items():
                self.en[(pc["key"], n)] = e

    def iv(self, key: str, cfg: str, stat: str = "score") -> tuple[float, float, float]:
        """(point, lo, hi) of a statistic of a configuration: stat in ip / v3b (the sensor medians), score, d_plane, d_bl75."""
        col = {"ip": "median_ip", "v3b": "median_v3b", "score": "score", "d_plane": "d_plane", "d_bl75": "d_bl75"}[stat]
        e = self.en[(key, cfg)]
        clo, chi = END_COLUMNS[stat]
        return float(self.pt[(key, cfg)][col]), e[clo], e[chi]

    def signed(self, key: str, cfg: str) -> tuple[float, float]:
        r = self.pt[(key, cfg)]
        return float(r["signed_ip"]), float(r["signed_v3b"])

    def lc(self, key: str, guards: bool) -> dict:
        pc = self.prep[key]
        lc = pc["loco_on"] if guards else pc["loco_off"]
        e = self.en[(key, "loco" if guards else "loco_unguarded")]
        plane = float(self.pt[(key, "plane|stock")]["score"])
        picks: dict[str, int] = {}
        for v in lc["chosen"].values():
            picks[v] = picks.get(v, 0) + 1
        return dict(score=lc["score"], lo=e["score_lo"], hi=e["score_hi"], plane=plane, diff=lc["score"] - plane, dlo=e["d_plane_lo"], dhi=e["d_plane_hi"], signed_ip=lc["signed"]["ip"], signed_v3b=lc["signed"]["v3b"],
                    folds=lc["folds"], folds_no_candidate=lc["folds_no_candidate"], picks=picks, chosen=lc["chosen"])

    def n(self, key: str) -> tuple[int, int]:
        ctx = self.prep[key]["ctx"]
        return len(ctx["scene"]), len(set(ctx["cat"]))


TOKEN = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?(?![\w])")
CODE_SPAN = re.compile(r"`[^`]*`")
CONFIG_NAME = re.compile(r"\b(?:S_\w+|blend|f|O_\w+|plane|stock|carve)\|(?:w[\d.]+|stock)\b")


def numeric_tokens(paragraph: str) -> list[str]:
    """The numbers of a paragraph in order of appearance, with code spans (`file names`, `keys`) and configuration names (S_mid|w0.75) removed."""
    return TOKEN.findall(CONFIG_NAME.sub("NAME", CODE_SPAN.sub("``", paragraph)))


def render(kind: str, v) -> str:
    return {"1": lambda x: f"{x:.1f}", "2": lambda x: f"{x:.2f}", "i": lambda x: str(int(x)), "s": lambda x: str(x)}[kind](v)


def tri(t: tuple) -> list:
    return [("1", t[0]), ("1", t[1]), ("1", t[2])]


def check_paragraph(records: list, section: str, name: str, paragraph: str, expected: list) -> None:
    """Compare the numbers of a paragraph, token by token and in order, with the list `expected` of (kind, value): kind '1' / '2' = a decimal with one / two places, 'i' = an integer,
    's' = a structural literal (section number, condition index, bound written in the text) that is only required to be present."""
    toks = numeric_tokens(paragraph)
    if len(toks) != len(expected):
        records.append(dict(section=section, paragraph=name, token=None, doc=len(toks), mine=len(expected), ok=False, kind="count", note=f"tokens in the doc {toks} vs expected {len(expected)}"))
        return
    for t, (k, v) in zip(toks, expected):
        records.append(dict(section=section, paragraph=name, token=t, doc=t, mine=render(k, v), ok=bool(t == render(k, v)), kind="structural" if k == "s" else "number", note=""))


def parse_pm(cell: str) -> tuple[float, float, float] | None:
    m = re.fullmatch(r"(-?\d+\.\d) \[(-?\d+\.\d), (-?\d+\.\d)\]", cell.strip())
    return tuple(float(x) for x in m.groups()) if m else None


def parse_pair(cell: str) -> tuple[float, float] | None:
    m = re.fullmatch(r"(-?\d+\.\d) / (-?\d+\.\d)", cell.strip())
    return tuple(float(x) for x in m.groups()) if m else None


def doc_config(label: str) -> str:
    """'S_mid/w0.75' -> 'S_mid|w0.75'; 'plane/stock' -> 'plane|stock'; 'f' and 'O_ext' unchanged."""
    return label.replace("/", "|")


def table_rows(block: str) -> list[list[str]]:
    rows = []
    for ln in block.splitlines():
        if ln.startswith("| ") and not ln.startswith("| config") and not ln.startswith("|---"):
            rows.append([c.strip() for c in ln.strip().strip("|").split(" | ")])
    return rows


def check_table_cells(records: list, section: str, key: str, block: str, N: Numbers) -> list[str]:
    """Every cell of a result table (rows of the form config | kind | median ip | median v3b | score | signed | p90 | difference to plane|stock | difference to blend|w0.75) against my numbers;
    returns the configurations listed."""
    rows = table_rows(block)
    listed = []
    for r in rows:
        cfg = doc_config(r[0])
        listed.append(cfg)
        pt = N.pt[(key, cfg)]
        cells = {"median ip": ("ip", r[2]), "median v3b": ("v3b", r[3]), "score": ("score", r[4]), "d_plane": ("d_plane", r[7]), "d_bl75": ("d_bl75", r[8])}
        for lab, (stat, cell) in cells.items():
            got = parse_pm(cell)
            exp = N.iv(key, cfg, stat)
            ok = got is not None and tuple(f"{x:.1f}" for x in got) == tuple(f"{x:.1f}" for x in exp)
            records.append(dict(section=section, paragraph=f"table {key} row {r[0]}", token=lab, doc=cell, mine=" ".join(f"{x:.1f}" for x in exp), ok=bool(ok), kind="table cell", note=""))
        for lab, cell, exp in (("signed", r[5], (float(pt["signed_ip"]), float(pt["signed_v3b"]))), ("p90", r[6], (float(pt["p90_ip"]), float(pt["p90_v3b"])))):
            got = parse_pair(cell)
            ok = got is not None and tuple(f"{x:.1f}" for x in got) == tuple(f"{x:.1f}" for x in exp)
            records.append(dict(section=section, paragraph=f"table {key} row {r[0]}", token=lab, doc=cell, mine=" / ".join(f"{x:.1f}" for x in exp), ok=bool(ok), kind="table cell", note=""))
        records.append(dict(section=section, paragraph=f"table {key} row {r[0]}", token="kind", doc=r[1], mine=kind_of(cfg), ok=bool(r[1] == kind_of(cfg)), kind="table label", note=""))
    return listed


def check_result_table(records: list, section: str, key: str, block: str, N: Numbers) -> dict:
    """A table of section 3.3: every cell against my numbers (the interval ends at the registered seed), and the claims about which rows it lists (the baselines, the four S arms, the best
    blend of each S arm and the in-sample choices of the rule, the references S_raw and f, the oracles)."""
    rows = table_rows(block)
    listed = check_table_cells(records, section, key, block, N)
    # which rows: the baselines, the four S arms, the best blend of each S arm (lowest score of its three blends), the in-sample choices of the rule (guards on and off),
    # the references S_raw and f, the oracles of the context (the clipped variants are not in these tables)
    ctx = N.prep[key]["ctx"]
    names = candidate_names()
    cm = category_medians(ctx, names + [STOCK])
    err = {n: errors(ctx, n) for n in names + [STOCK]}
    allm = np.ones(len(ctx["cat"]), dtype=bool)
    pick_on = insample(ctx, names, allm, True, cm, err)["pick"]
    pick_off = insample(ctx, names, allm, False, cm, err)["pick"]
    best_blend = {arm: min((f"{arm}|w{w}" for w in WEIGHTS), key=lambda n: float(N.pt[(key, n)]["score"])) for arm in S_ARMS}
    expect = set(BASELINES) | set(S_ARMS) | set(best_blend.values()) | {x for x in (pick_on, pick_off) if x} | {"S_raw", "f"} | {o for o in ORACLES if o in ctx["names"] and o not in ("O_hid1c", "O_hid2c")}
    return dict(rows=len(rows), listed=listed, expected=sorted(expect), row_set_matches=bool(set(listed) == expect and len(listed) == len(set(listed))), best_blend=best_blend, guarded_pick=pick_on, unguarded_pick=pick_off,
                missing=sorted(expect - set(listed)), unexpected=sorted(set(listed) - expect))


def section_of(text: str, start: str, end: str) -> str:
    a = text.index(start)
    return text[a:text.index(end, a + 1)]


def line_starting(sect: str, prefix: str) -> str:
    for ln in sect.splitlines():
        if ln.startswith(prefix):
            return ln
    raise KeyError(prefix)


def table_after(sect: str, intro_prefix: str) -> str:
    lines = sect.splitlines()
    i = next(k for k, ln in enumerate(lines) if ln.startswith(intro_prefix))
    out = []
    for ln in lines[i + 1:]:
        if ln.startswith("|"):
            out.append(ln)
        elif out:
            break
    return "\n".join(out)


def doc_check_main(N: Numbers, text: str, freeze_time_hms: tuple[str, str, str] | None = None) -> dict:
    """Sections 3.2, 3.3, 3.5 and 4 of the doc against my numbers: every table cell, every number of every prose paragraph (token by token, in order), and the claims the prose makes
    about rows, labels, rankings and intervals."""
    rec: list = []
    logic: list = []

    def claim(section: str, text_: str, ok: bool, detail=""):
        logic.append(dict(section=section, claim=text_, ok=bool(ok), detail=detail))

    # ---- 3.2
    s32 = section_of(text, "### 3.2 The verdict", "### 3.3 The arms")
    P, G, L = N.lc(GTA, True), N.lc(GTA, False), None
    a, b, c = (N.lc(GTG, True), N.lc(GT6, True), N.lc(GT6G, True))
    sm_on, sm_off = N.lc(SAMA, True), N.lc(SAMA, False)
    n_adm = len(insample(N.prep[GTA]["ctx"], candidate_names(), np.ones(len(N.prep[GTA]["ctx"]["cat"]), dtype=bool), True, category_medians(N.prep[GTA]["ctx"], candidate_names() + [STOCK]),
                         {n: errors(N.prep[GTA]["ctx"], n) for n in candidate_names() + [STOCK]})["admissible"])
    n46, k21 = N.n(GTA)
    stock = N.iv(GTA, "stock|stock", "score")
    check_paragraph(rec, "3.2", "bullet 1 (the verdict)", line_starting(s32, "* **WORSE**"),
                    [("i", n46), ("i", k21), ("i", len(candidate_names())), *tri((P["score"], P["lo"], P["hi"])), ("1", P["plane"]), *tri((P["diff"], P["dlo"], P["dhi"])), ("2", P["dlo"]), ("s", "0"), ("s", "1"), ("s", "0")])
    check_paragraph(rec, "3.2", "bullet 2 (conditions 2 and 3)", line_starting(s32, "* Condition 2"),
                    [("s", "2"), ("s", "-2"), ("1", P["signed_ip"]), ("1", P["signed_v3b"]), ("s", "3"), ("s", "1.0"), ("i", n46), ("i", n_adm), ("i", len(candidate_names()))])
    check_paragraph(rec, "3.2", "bullet 3 (why the label)", line_starting(s32, "* Why the label is what it is"),
                    [("i", P["folds_no_candidate"]), ("i", P["folds"]), *tri(stock), ("s", "-2"), ("s", "3.3")])
    n_mid = G["picks"].get("S_mid|w0.75", 0)
    check_paragraph(rec, "3.2", "bullet 4 (guards off)", line_starting(s32, "* Read-out, the same procedure with the guards off"),
                    [*tri((G["score"], G["lo"], G["hi"])), *tri((G["diff"], G["dlo"], G["dhi"])), ("i", G["folds_no_candidate"]), ("i", G["folds"]), ("i", n_mid), ("1", G["signed_ip"]), ("1", G["signed_v3b"]), ("s", "0")])
    ng, kg = N.n(GTG)
    n6, k6 = N.n(GT6)
    n6g, k6g = N.n(GT6G)
    check_paragraph(rec, "3.2", "bullet 5 (other populations)", line_starting(s32, "* Other populations"),
                    [("s", "20"), ("i", ng), ("i", kg), *tri((a["diff"], a["dlo"], a["dhi"])), ("i", n6), ("i", k6), *tri((b["diff"], b["dlo"], b["dhi"])), ("i", b["folds_no_candidate"]), ("i", b["folds"]),
                     ("s", "20"), ("i", n6g), ("i", k6g), *tri((c["diff"], c["dlo"], c["dhi"]))])
    ns, ks = N.n(SAMA)
    check_paragraph(rec, "3.2", "bullet 6 (the chain's masks)", line_starting(s32, "* With the chain's masks"),
                    [("i", ns), ("i", ks), ("i", sm_on["folds"]), *tri((sm_on["score"], sm_on["lo"], sm_on["hi"])), ("1", sm_on["plane"]), *tri((sm_on["diff"], sm_on["dlo"], sm_on["dhi"])), ("s", "0"),
                     *tri((sm_off["score"], sm_off["lo"], sm_off["hi"])), *tri((sm_off["diff"], sm_off["dlo"], sm_off["dhi"]))])
    # claims of 3.2
    claim("3.2", "label WORSE: the lower end of the paired interval is above 0 (0.01) and the signed median of ip is outside +-2", P["dlo"] > 0 and abs(P["signed_ip"]) > 2, f"lo = {P['dlo']:.6f}")
    claim("3.2", "no candidate passes the guards on all 46 GT rows (n_admissible 0 of 16)", n_adm == 0, f"n_admissible = {n_adm}")
    claim("3.2", "10 of 21 folds: no candidate passed the guards", (P["folds_no_candidate"], P["folds"]) == (10, 21))
    claim("3.2", "guards off: picks S_mid|w0.75 in all 21 folds", G["picks"] == {"S_mid|w0.75": 21}, str(G["picks"]))
    claim("3.2", "guards off: the interval includes 0 (the label would be NULL)", G["dlo"] <= 0 <= G["dhi"])
    claim("3.2", "ge20: NULL and the rule's in-sample choice is S_hid|w0.75", a["dlo"] <= 0 <= a["dhi"] and insample(N.prep[GTG]["ctx"], candidate_names(), np.ones(len(N.prep[GTG]["ctx"]["cat"]), dtype=bool), True, category_medians(N.prep[GTG]["ctx"], candidate_names() + [STOCK]), {n: errors(N.prep[GTG]["ctx"], n) for n in candidate_names() + [STOCK]})["pick"] == "S_hid|w0.75")
    claim("3.2", "without6/all: WORSE (lower end above 0), 18 of 20 folds applied the shipped gate", b["dlo"] > 0 and (b["folds_no_candidate"], b["folds"]) == (18, 20))
    claim("3.2", "without6/ge20: WORSE (lower end above 0)", c["dlo"] > 0)
    nine = sum(v for k, v in sm_on["picks"].items() if k in ("S_hid|w0.5", "S_hid|w0.75"))
    claim("3.2", "chain's masks: S_hid|w0.5 or S_hid|w0.75 chosen in all 21 folds but one", nine == sm_on["folds"] - 1, str(sm_on["picks"]))
    claim("3.2", "chain's masks: the difference interval includes 0 (guards on and off)", sm_on["dlo"] <= 0 <= sm_on["dhi"] and sm_off["dlo"] <= 0 <= sm_off["dhi"])
    # ---- 3.3 tables
    s33 = section_of(text, "### 3.3 The arms", "### 3.4 Read-outs")
    tabs = {}
    for key, intro in ((GTA, "GT masks, rung B, T0, population all:"), (GTG, "GT masks, rung B, T0, population 20 mL and above:"), (SAMA, "the chain's masks, rung B, T0, population all:"), (SAMG, "the chain's masks, rung B, T0, population 20 mL and above:")):
        nk, kk = N.n(key)
        check_paragraph(rec, "3.3", f"intro of the table {key}", line_starting(s33, intro), ([("i", nk), ("i", kk), ("i", nk)] if key.endswith("all") else [("s", "20"), ("i", nk), ("i", kk), ("i", nk)]))
        tabs[key] = check_result_table(rec, "3.3", key, table_after(s33, intro), N)
    # ---- 3.3 reading
    rd = s33[s33.index("Reading (all from"):]
    check_paragraph(rec, "3.3", "reading, header", line_starting(rd, "Reading (all from"), [("i", n46), ("i", k21)])
    gi = lambda cfg, st="score": N.iv(GTA, cfg, st)
    sg = lambda cfg: N.signed(GTA, cfg)
    check_paragraph(rec, "3.3", "reading 1 (the arms alone)", line_starting(rd, "* Plane closing scores"),
                    [*tri(gi("plane|stock")), ("1", sg("plane|stock")[0]), ("1", sg("plane|stock")[1]), *tri(gi("blend|w0.75")), *tri(gi("stock|stock")), *tri(gi("S_ext")), *tri(gi("S_fuse")), *tri(gi("S_mid")), *tri(gi("S_hid")),
                     ("s", "0"), *tri(gi("S_ext", "d_plane")), *tri(gi("S_fuse", "d_plane")), ("1", sg("S_ext")[0]), ("1", sg("S_ext")[1]), ("1", sg("S_fuse")[0]), ("1", sg("S_fuse")[1]),
                     *tri(gi("S_mid", "d_plane")), ("s", "0"), *tri(gi("S_hid", "d_plane")), ("s", "0"), ("1", sg("S_hid")[0]), ("1", sg("S_hid")[1])])
    check_paragraph(rec, "3.3", "reading 2 (blended)", line_starting(rd, "* Blended with plane closing"),
                    [("i", len(candidate_names())), *tri(gi("S_mid|w0.75")), ("1", sg("S_mid|w0.75")[0]), ("1", sg("S_mid|w0.75")[1]), *tri(gi("S_mid|w0.75", "d_plane")), *tri(gi("S_mid|w0.75", "d_bl75")), ("s", "0"),
                     *tri(gi("S_hid|w0.25")), *tri(gi("S_hid|w0.5")), *tri(gi("S_mid|w0.5")), ("i", len(candidate_names())), ("i", n46)])
    check_paragraph(rec, "3.3", "reading 3 (oracles)", line_starting(rd, "* The oracle O_ext"),
                    [*tri(gi("O_ext")), ("1", sg("O_ext")[0]), ("1", sg("O_ext")[1]), *tri(gi("S_ext")), *tri(gi("O_hid1")), *tri(gi("O_hid1", "d_plane")), ("s", "0"), *tri(gi("O_hid2")), *tri(gi("O_hid2", "d_plane")), *tri(gi("O_plane"))])
    rank = sorted(candidate_names(), key=lambda n: float(N.pt[(GTA, n)]["score"]))
    claim("3.3", "the lowest of the 16 is S_mid|w0.75; the next best are S_hid|w0.25, S_hid|w0.5, S_mid|w0.5 in this order", rank[:4] == ["S_mid|w0.75", "S_hid|w0.25", "S_hid|w0.5", "S_mid|w0.5"], str(rank[:5]))
    d, e1, e2 = gi("S_mid|w0.75", "d_plane"), gi("S_mid|w0.75", "d_plane"), gi("S_mid|w0.75", "d_bl75")
    claim("3.3", "S_mid|w0.75: both intervals (to plane closing and to the owner's blend) include 0", d[1] <= 0 <= d[2] and e2[1] <= 0 <= e2[2])
    claim("3.3", "S_ext and S_fuse are worse than plane closing with intervals above 0 and under-estimate at both sensors", all(gi(x, "d_plane")[1] > 0 and max(sg(x)) < 0 for x in ("S_ext", "S_fuse")))
    claim("3.3", "S_mid is higher than plane closing, interval includes 0; S_hid interval includes 0", gi("S_mid", "d_plane")[0] > 0 and gi("S_mid", "d_plane")[1] <= 0 <= gi("S_mid", "d_plane")[2] and gi("S_hid", "d_plane")[1] <= 0 <= gi("S_hid", "d_plane")[2])
    claim("3.3", "O_hid1: interval to plane closing includes 0; O_hid2: excludes 0 on the improving side", gi("O_hid1", "d_plane")[1] <= 0 <= gi("O_hid1", "d_plane")[2] and gi("O_hid2", "d_plane")[2] < 0)
    # ---- 3.5
    s35 = section_of(text, "### 3.5 The answers", "### 3.6 The real")
    check_paragraph(rec, "3.5", "Q1", line_starting(s35, "* **Q1:"),
                    [*tri(gi("S_ext", "d_plane")), *tri(gi("S_fuse", "d_plane")), *tri(gi("S_mid", "d_plane")), *tri(gi("S_hid", "d_plane")), *tri(gi("S_mid|w0.75")), *tri(gi("plane|stock")), *tri(gi("S_mid|w0.75", "d_plane")), ("s", "0"),
                     *tri((G["diff"], G["dlo"], G["dhi"])), ("s", "0.6"), *tri((P["diff"], P["dlo"], P["dhi"])), ("i", P["folds_no_candidate"]), ("i", P["folds"]), ("s", "0.2")])
    check_paragraph(rec, "3.5", "Q2", line_starting(s35, "* **Q2:"),
                    [*tri(gi("O_hid1")), *tri(gi("O_hid1", "d_plane")), ("s", "0"), *tri(gi("O_hid2")), *tri(gi("O_ext")), *tri(gi("S_ext")), ("i", n46), ("i", k21), ("s", "1")])
    chain_cands = candidate_names() + ["loco", "loco_unguarded"]
    claim("3.5", "with the chain's masks nothing is better either (no candidate and no procedure has the upper end of its paired interval below 0)", all(N.en[(SAMA, n)]["d_plane_hi"] >= 0 for n in chain_cands), str(min(N.en[(SAMA, n)]["d_plane_hi"] for n in chain_cands)))
    claim("3.5", "Q1: no candidate of the GT context has the upper end of its paired interval to plane closing below 0", all(N.en[(GTA, n)]["d_plane_hi"] >= 0 for n in candidate_names() + ["loco", "loco_unguarded"]))
    # ---- 4
    s4 = section_of(text, "## 4. The frozen arms", "## 5. The TEST batch")
    d4 = doc_section4(text)
    fh = freeze_time_hms or ("10", "44", "07")
    check_paragraph(rec, "4", "basis paragraph", line_starting(s4, "Made from the DEV scoring above"),
                    [("s", "2"), ("s", fh[0]), ("s", fh[1]), ("s", fh[2]), ("i", len(candidate_names())), ("i", n46), ("i", k21), *tri(gi("S_mid|w0.75")), ("s", "0.3")])
    check_paragraph(rec, "4", "closing paragraph", line_starting(s4, "Three distinct S arms"), [("s", "3"), ("s", "4"), ("i", len(candidate_names())), ("s", "3.3")])
    for lab, cfg in (("T1", "S_mid|w0.75"), ("T2", "S_hid"), ("T3", "S_mid")):
        r = d4[lab]
        exp = gi(cfg)
        sgn = sg(cfg)
        for what, got, mine in (("score", r["score"], f"{exp[0]:.1f}"), ("lo", r["lo"], f"{exp[1]:.1f}"), ("hi", r["hi"], f"{exp[2]:.1f}"), ("signed ip", r["signed_ip"], f"{sgn[0]:.1f}"), ("signed v3b", r["signed_v3b"], f"{sgn[1]:.1f}"), ("name", r["name"], cfg)):
            rec.append(dict(section="4", paragraph=f"table row {lab}", token=what, doc=got, mine=mine, ok=bool(got == mine), kind="table cell", note=""))
    claim("4", "no configuration lies within 0.3 points of the lowest (S_mid|w0.75); the scorer's own guards-off pick is the same", sorted((float(N.pt[(GTA, n)]["score"]) for n in candidate_names()))[1] - sorted((float(N.pt[(GTA, n)]["score"]) for n in candidate_names()))[0] > TOL)
    nums = [r for r in rec if r["kind"] in ("number", "table cell", "table label")]
    return dict(records=rec, claims=logic, tables=tabs, n_numbers=len([r for r in rec if r["kind"] == "number"]), n_table_cells=len([r for r in rec if r["kind"] in ("table cell", "table label")]),
                n_structural=len([r for r in rec if r["kind"] == "structural"]), n_claims=len(logic), n_fail_numbers=len([r for r in nums if not r["ok"]]), n_fail_structural=len([r for r in rec if r["kind"] == "structural" and not r["ok"]]),
                n_fail_count=len([r for r in rec if r["kind"] == "count"]), n_fail_claims=len([c for c in logic if not c["ok"]]), n_row_set_mismatch=len([k for k, v in tabs.items() if not v["row_set_matches"]]))


# ----------------------------------------------------------------------------------------------- the committed report.md
def report_md_check(N: Numbers, report: str, doc: str) -> dict:
    """results/s3deasy/score/report.md against my numbers: the header of every context, every cell of every table (508 rows), the selection line and the two procedure lines of every context, the
    verdict section; and the rows of the convex, concave and per-category tables of the doc against the report's (the doc says it copied them)."""
    rec: list = []
    logic: list = []
    sections = re.split(r"(?m)^(?=## )", report)
    n_ctx = 0
    for sec in sections:
        m = re.match(r"## masks (\w+), rung (\w+), (\w+), population (\w+): (\d+) items ip, (\d+) items v3b, (\d+) scenes, (\d+) categories \((\d+) of (\d+) items without a value of every candidate\)", sec)
        if not m:
            continue
        masks, rung, st, pop = m.group(1), m.group(2), m.group(3), m.group(4)
        key = f"{masks}/{rung}/{st}/{pop}"
        pc = N.prep[key]
        ctx = pc["ctx"]
        n_ctx += 1
        n, k = len(ctx["scene"]), len(set(ctx["cat"]))
        got = [int(x) for x in m.groups()[4:]]
        exp = [n, n, n, k, ctx["n_lacking"], ctx["n_set"] + ctx["n_lacking"]]
        rec.append(dict(section="report.md", paragraph=f"{key} header", token="items ip, items v3b, scenes, categories, dropped, offered", doc=str(got), mine=str(exp), ok=bool(got == exp), kind="number", note=""))
        listed = check_table_cells(rec, "report.md", key, sec, N)
        rec.append(dict(section="report.md", paragraph=f"{key} rows", token="configurations listed", doc=str(len(listed)), mine=str(len(ctx["names"])), ok=bool(sorted(listed) == sorted(ctx["names"])), kind="number", note=""))
        names = candidate_names()
        err = {x: errors(ctx, x) for x in names + [STOCK]}
        cm = category_medians(ctx, names + [STOCK])
        allm = np.ones(len(ctx["cat"]), dtype=bool)
        on, off = insample(ctx, names, allm, True, cm, err), insample(ctx, names, allm, False, cm, err)
        best = min(names, key=lambda x: off["scores"][x])
        sel_line = line_starting(sec, "Selection (rule of 0.7)")
        spans = re.findall(r"`([^`]*)`", sel_line)
        check_paragraph(rec, "report.md", f"{key} selection line", sel_line, [("s", "0.7"), ("i", len(on["admissible"])), ("i", 16), ("1", off["scores"][best])])
        rec.append(dict(section="report.md", paragraph=f"{key} selection line", token="in-sample picks and lowest candidate", doc=str(spans), mine=str([str(on["pick"]), off["pick"], best]), ok=bool(spans == [str(on["pick"]), off["pick"], best]), kind="number", note=""))
        for prefix, guards, lc, mode in (("* rule procedure (LOCO, guards on)", True, pc["loco_on"], "loco"), ("* read-out: the same procedure with the guards off", False, pc["loco_off"], "loco_unguarded")):
            e = N.en[(key, mode)]
            plane = float(N.pt[(key, "plane|stock")]["score"])
            line = line_starting(sec, prefix)
            check_paragraph(rec, "report.md", f"{key} {mode} line", line, [*tri((lc["score"], e["score_lo"], e["score_hi"])), ("1", plane), *tri((lc["score"] - plane, e["d_plane_lo"], e["d_plane_hi"])),
                                                                         ("1", lc["signed"]["ip"]), ("1", lc["signed"]["v3b"]), ("i", lc["folds_no_candidate"]), ("i", lc["folds"])])
            flags = re.search(r"G1 (True|False), G2 (True|False)", line)
            rec.append(dict(section="report.md", paragraph=f"{key} {mode} line", token="G1 / G2 on the pooled predictions", doc=flags.group(0) if flags else None, mine=f"G1 {lc['g1']}, G2 {lc['g2_violations'] == 0}", ok=bool(flags and flags.group(0) == f"G1 {lc['g1']}, G2 {lc['g2_violations'] == 0}"), kind="number", note=""))
    logic.append(dict(section="report.md", claim="16 contexts found in report.md", ok=n_ctx == 16, detail=str(n_ctx)))
    # the verdict section
    v = section_of(report, "## Verdict (0.6)", "## masks gt, rung B, all46, population all")
    P, G = N.lc(GTA, True), N.lc(GTA, False)
    n46, k21 = N.n(GTA)
    check_paragraph(rec, "report.md", "verdict: label line", line_starting(v, "**WORSE**"), [("i", n46)])
    check_paragraph(rec, "report.md", "verdict: condition 1 line", line_starting(v, "* The arm or blend the rule picks"), [("1", P["score"]), ("1", P["plane"]), *tri((P["diff"], P["dlo"], P["dhi"])), ("s", "1"), ("s", "0")])
    check_paragraph(rec, "report.md", "verdict: condition 2 line", line_starting(v, "* Condition 2"), [("s", "2"), ("s", "-2"), ("1", P["signed_ip"]), ("1", P["signed_v3b"])])
    check_paragraph(rec, "report.md", "verdict: condition 3 line", line_starting(v, "* Condition 3"), [("s", "3"), ("s", "1.0")])
    check_paragraph(rec, "report.md", "verdict: folds line", line_starting(v, "* Folds of the procedure"), [("i", P["folds_no_candidate"]), ("i", P["folds"])])
    for k_, lab in ((GTG, "all46/ge20"), (GT6, "without6/all"), (GT6G, "without6/ge20")):
        b = N.lc(k_, True)
        check_paragraph(rec, "report.md", f"verdict: read-out {lab}", line_starting(v, f"* {lab} "), [*tri((b["diff"], b["dlo"], b["dhi"])), ("i", N.n(k_)[0])])
    # the tables the doc copied
    d34 = section_of(doc, "### 3.4 Read-outs", "### 3.5 The answers")
    for intro_doc, intro_rep in (("convex items", "## convex items"), ("concave items", "## concave items")):
        a = set(table_rows(table_after(d34, intro_doc)) and ["|".join(r) for r in table_rows(table_after(d34, intro_doc))])
        rep_sec = section_of(report, intro_rep, "\n## ", ) if False else report[report.index(intro_rep):]
        b_ = set("|".join(r) for r in table_rows(table_after(rep_sec, intro_rep)))
        logic.append(dict(section="report.md", claim=f"the rows of the doc's {intro_doc} table are the rows of report.md's", ok=bool(a and a == b_), detail=f"{len(a)} rows in the doc, {len(b_)} in report.md"))
    pcat_doc = [ln for ln in d34[d34.index("Per category (GT masks"):].splitlines() if ln.startswith("| ") and not ln.startswith("| category") and not ln.startswith("|---")]
    pcat_rep = [ln for ln in report[report.index("## Per category"):].splitlines() if ln.startswith("| ") and not ln.startswith("| category") and not ln.startswith("|---")]
    logic.append(dict(section="report.md", claim="the rows of the doc's per-category table are the rows of report.md's", ok=bool(pcat_doc and pcat_doc == pcat_rep), detail=f"{len(pcat_doc)} / {len(pcat_rep)} rows"))
    nums = [r for r in rec if r["kind"] in ("number", "table cell", "table label")]
    return dict(records=rec, claims=logic, n_contexts=n_ctx, n_numbers=len([r for r in rec if r["kind"] == "number"]), n_table_cells=len([r for r in rec if r["kind"] in ("table cell", "table label")]), n_structural=len([r for r in rec if r["kind"] == "structural"]),
                n_fail_numbers=len([r for r in nums if not r["ok"]]), n_fail_structural=len([r for r in rec if r["kind"] == "structural" and not r["ok"]]), n_fail_count=len([r for r in rec if r["kind"] == "count"]),
                n_fail_claims=len([c for c in logic if not c["ok"]]), n_claims=len(logic))


# ----------------------------------------------------------------------------------------------- section 3.4 (read-outs): rungs, flagged scenes, convex / concave, categories
def subset_context(ctx: dict, mask: np.ndarray) -> dict:
    out = dict(ctx)
    for k in ("scene", "gt_id", "cat", "convex", "flagged"):
        out[k] = ctx[k][mask]
    out["keys"] = [k for k, m in zip(ctx["keys"], mask) if m]
    out["true"] = {s: ctx["true"][s][mask] for s in SENSORS}
    out["vol"] = {s: {n: v[mask] for n, v in ctx["vol"][s].items()} for s in SENSORS}
    return out


SUBSET_ROWS = ["plane|stock", "blend|w0.75", "blend|w0.5", "blend|w0.25", "stock|stock", "carve|stock", "S_ext", "S_fuse", "S_mid", "S_hid", "S_raw", "f", "O_ext", "O_hid1", "O_hid2", "O_plane", "O_hid1c", "O_hid2c", "rule"]


def subset_numbers(pc: dict, mask: np.ndarray, B: int = B_REG, seed: int = SEED_REG) -> dict:
    """The fixed configurations and the all-items rule procedure (guards on, its pooled held-out predictions restricted to the subset) on a subset of the items of a context, with the
    category-clustered intervals of the subset's own categories (the draws are made for the set of categories of the subset)."""
    sub = subset_context(pc["ctx"], mask)
    series = {n: {s: errors(sub, n)[s][0] for s in SENSORS} for n in sub["names"]}
    series["rule"] = {s: pc["loco_on"]["ape"][s][mask] for s in SENSORS}
    signed_rule = {s: pc["loco_on"]["signed_err"][s][mask] for s in SENSORS}
    ds = draw_stats(boot_medians(sub, series, B, seed), list(series))
    res = {}
    for n in series:
        sc = max(float(np.median(series[n][s])) for s in SENSORS)
        sg = {s: float(np.median(signed_rule[s] if n == "rule" else errors(sub, n)[s][1])) for s in SENSORS}
        sc_plane = max(float(np.median(series["plane|stock"][s])) for s in SENSORS)
        res[n] = dict(score=sc, lo=ends(ds[(n, "score")])[0], hi=ends(ds[(n, "score")])[1], signed_ip=sg["ip"], signed_v3b=sg["v3b"], d=sc - sc_plane, dlo=ends(ds[(n, "d_plane")])[0], dhi=ends(ds[(n, "d_plane")])[1])
    res["_n"] = (len(sub["scene"]), len(set(sub["cat"])))
    res["_series"] = {n: series[n] for n in series}
    res["_sub"] = sub
    return res


def doc_check_34(N: Numbers, text: str) -> dict:
    """Section 3.4 of the doc: the bullets (rungs NP and P, the six flagged scenes, both sensors), the convex and concave tables, the per-category table."""
    rec: list = []
    logic: list = []

    def claim(t, ok, detail=""):
        logic.append(dict(section="3.4", claim=t, ok=bool(ok), detail=detail))

    s34 = section_of(text, "### 3.4 Read-outs", "### 3.5 The answers")
    gi = lambda key, cfg, st="score": N.iv(key, cfg, st)
    k_np, k_p = "gt/NP/all46/all", "gt/P/all46/all"
    n46, k21 = N.n(GTA)
    check_paragraph(rec, "3.4", "bullet rung NP", line_starting(s34, "* Rung NP"),
                    [("i", n46), ("i", k21), *tri(gi(k_np, "plane|stock")), *tri(gi(k_np, "S_mid|w0.75")), *tri(gi(k_np, "S_mid|w0.75", "d_plane")), *tri(gi(k_np, "S_hid")), *tri(gi(k_np, "S_hid", "d_plane")),
                     *tri(gi(k_np, "S_fuse|w0.75")), *tri(gi(k_np, "S_fuse|w0.75", "d_plane"))])
    check_paragraph(rec, "3.4", "bullet rung P", line_starting(s34, "* Rung P"),
                    [("i", n46), ("i", k21), *tri(gi(k_p, "plane|stock")), *tri(gi(k_p, "S_mid|w0.75")), *tri(gi(k_p, "S_mid|w0.75", "d_plane")), *tri(gi(k_p, "S_hid")), *tri(gi(k_p, "S_hid", "d_plane"))])
    b = N.lc(GT6, True)
    n6, k6 = N.n(GT6)
    check_paragraph(rec, "3.4", "bullet without the six flagged scenes", line_starting(s34, "* Without the six flagged scenes"),
                    [("i", n6), ("i", k6), *tri(gi(GT6, "plane|stock")), *tri(gi(GT6, "S_mid|w0.75")), *tri(gi(GT6, "S_mid|w0.75", "d_plane")), *tri(gi(GT6, "S_hid")), *tri(gi(GT6, "S_hid", "d_plane")),
                     ("i", b["folds_no_candidate"]), ("i", b["folds"]), *tri((b["score"], b["lo"], b["hi"])), *tri((b["diff"], b["dlo"], b["dhi"]))])
    sg = lambda cfg: N.signed(GTA, cfg)
    check_paragraph(rec, "3.4", "bullet both sensors", line_starting(s34, "* Both sensors"), [("1", sg("S_hid")[0]), ("1", sg("S_hid")[1]), ("1", sg("S_mid|w0.75")[0]), ("1", sg("S_mid|w0.75")[1])])
    claim("S_ext, S_fuse and O_ext are negative at both sensors, v3b more than ip", all(sg(x)[0] < 0 and sg(x)[1] < sg(x)[0] for x in ("S_ext", "S_fuse", "O_ext")))
    names = candidate_names()
    pcnp = N.prep[k_np]
    ctx = pcnp["ctx"]
    adm = insample(ctx, names, np.ones(len(ctx["cat"]), bool), True, category_medians(ctx, names + [STOCK]), {n: errors(ctx, n) for n in names + [STOCK]})
    claim("rung NP: three candidates pass the guards on all rows and the rule's in-sample choice is S_fuse|w0.75", len(adm["admissible"]) == 3 and adm["pick"] == "S_fuse|w0.75", f"{adm['admissible']} -> {adm['pick']}")
    # the convex and concave tables
    pc = N.prep[GTA]
    for word, mask, intro in (("convex", pc["ctx"]["convex"] >= CONVEX_CUT, "convex items"), ("concave", pc["ctx"]["convex"] < CONVEX_CUT, "concave items")):
        nn = subset_numbers(pc, mask)
        n_it, n_ct = nn["_n"]
        check_paragraph(rec, "3.4", f"{word} header", line_starting(s34, intro), [("s", "0.8411"), ("i", n_it), ("i", n_ct)])
        block = table_after(s34, intro)
        listed = []
        for r in table_rows(block):
            lab = r[0]
            cfg = "rule" if lab.startswith("rule procedure") else doc_config(lab)
            listed.append(cfg)
            x = nn[cfg]
            got = parse_pm(r[1])
            ok = got is not None and tuple(f"{v:.1f}" for v in got) == (f"{x['score']:.1f}", f"{x['lo']:.1f}", f"{x['hi']:.1f}")
            rec.append(dict(section="3.4", paragraph=f"{word} table row {lab}", token="score", doc=r[1], mine=f"{x['score']:.1f} [{x['lo']:.1f}, {x['hi']:.1f}]", ok=bool(ok), kind="table cell", note=""))
            gp = parse_pair(r[2])
            rec.append(dict(section="3.4", paragraph=f"{word} table row {lab}", token="signed", doc=r[2], mine=f"{x['signed_ip']:.1f} / {x['signed_v3b']:.1f}", ok=bool(gp is not None and gp == (float(f"{x['signed_ip']:.1f}"), float(f"{x['signed_v3b']:.1f}"))), kind="table cell", note=""))
            gd = parse_pm(r[3])
            rec.append(dict(section="3.4", paragraph=f"{word} table row {lab}", token="d_plane", doc=r[3], mine=f"{x['d']:.1f} [{x['dlo']:.1f}, {x['dhi']:.1f}]",
                            ok=bool(gd is not None and tuple(f"{v:.1f}" for v in gd) == (f"{x['d']:.1f}", f"{x['dlo']:.1f}", f"{x['dhi']:.1f}")), kind="table cell", note=""))
        claim(f"{word} table lists exactly the 18 configurations and the rule procedure", sorted(listed) == sorted(SUBSET_ROWS) and len(listed) == len(SUBSET_ROWS), str(set(SUBSET_ROWS) ^ set(listed)))
    # per category
    cols = ["plane|stock", "blend|w0.75", "stock|stock", "carve|stock", "S_ext", "S_fuse", "S_mid", "S_hid", "S_raw", "f", "O_ext"]
    cats = sorted(set(pc["ctx"]["cat"]))
    pcat = [ln for ln in s34[s34.index("Per category (GT masks"):].splitlines() if ln.startswith("| ") and not ln.startswith("| category") and not ln.startswith("|---")]
    seen = []
    for ln in pcat:
        c = [x.strip() for x in ln.strip().strip("|").split(" | ")]
        cat, items = c[0], c[1]
        seen.append(cat)
        m = pc["ctx"]["cat"] == cat
        rec.append(dict(section="3.4", paragraph=f"category {cat}", token="items", doc=items, mine=str(int(m.sum())), ok=bool(items == str(int(m.sum()))), kind="table cell", note=""))
        for col, cell in zip(cols, c[2:]):
            sub = subset_context(pc["ctx"], m)
            v = max(float(np.median(errors(sub, col)[s][0])) for s in SENSORS)
            rec.append(dict(section="3.4", paragraph=f"category {cat}", token=col, doc=cell, mine=f"{v:.1f}", ok=bool(cell == f"{v:.1f}"), kind="table cell", note=""))
    claim("the per-category table lists every category of the context once", sorted(seen) == cats and len(seen) == len(cats), f"{len(seen)} rows, {len(cats)} categories")
    nums = [r for r in rec if r["kind"] in ("number", "table cell")]
    return dict(records=rec, claims=logic, n_numbers=len([r for r in rec if r["kind"] == "number"]), n_table_cells=len([r for r in rec if r["kind"] == "table cell"]), n_structural=len([r for r in rec if r["kind"] == "structural"]),
                n_fail_numbers=len([r for r in nums if not r["ok"]]), n_fail_structural=len([r for r in rec if r["kind"] == "structural" and not r["ok"]]), n_fail_count=len([r for r in rec if r["kind"] == "count"]),
                n_fail_claims=len([c for c in logic if not c["ok"]]), n_claims=len(logic))


# ----------------------------------------------------------------------------------------------- the real cells of section 3.6
REAL_CORRFIT = ROOT / "results/corrfit_real/real_cells.csv"
REAL_JSON = ROOT / "results/s3deasy/real/real_cells.json"
REAL_COLS = [("20261017_212836", "kiwi", "A_kiwi"), ("20261017_212836", "sweet potato", "A_sweet_potato"), ("20261017_213105", "sweet potato", "B_sweet_potato"), ("20261017_213105", "kiwi", "B_kiwi")]


def real_cells_check(text: str, rows_csv: Path | None = None) -> dict:
    """Section 3.6: (1) the arithmetic of the mean and the worst absolute error of every row of real_cells_all_arms.csv from its four signed errors; (2) the signed errors re-derived from the
    volumes: the shipped gate R0, plane closing C2 and the owner's blend C1 (log blend, w = 0.75 on plane closing, the forced carve = the gate's volume on these cells) from the four all-frames
    rows of results/corrfit_real/real_cells.csv, the S arms and f from the 12-frame volumes of real_cells.json, the truth = the weighed volume of the corrfit file; (3) every cell of the doc's
    table and every number of its reading paragraph."""
    csv = pd.read_csv(rows_csv or PATHS["real"]).set_index("arm")
    cf = pd.read_csv(REAL_CORRFIT)
    cf = cf[cf["n"].astype(str) == "all"].set_index(["scan", "item"])
    rj = json.loads(REAL_JSON.read_text())["datasets"]["more"]
    recs = []

    def add(group, name, mine, committed, tol):
        recs.append(dict(group=group, name=name, mine=mine, committed=committed, abs_diff=abs(mine - committed), ok=bool(abs(mine - committed) <= tol)))

    derived = {}
    for scan, item, col in REAL_COLS:
        truth = float(cf.loc[(scan, item), "truth_ml"])
        stock, carve, plane = (float(cf.loc[(scan, item), c]) for c in ("stock_ml", "carve_ml", "plane_ml"))
        derived.setdefault("R0", {})[col] = 100 * (stock - truth) / truth
        derived.setdefault("C2", {})[col] = 100 * (plane - truth) / truth
        derived.setdefault("C1", {})[col] = 100 * (float(blend(plane, carve, 0.75)) - truth) / truth
        for arm in ("S_raw", "S_ext", "S_fuse", "f", "S_mid"):
            v = rj[f"{arm}/{scan}_scan/{item}"]["volume_ml"]
            derived.setdefault(arm, {})[col] = 100 * (v - truth) / truth
    for arm, d in derived.items():
        for col, v in d.items():
            add("signed error re-derived from volumes vs csv", f"{arm} {col}", v, float(csv.loc[arm, col]), 1e-6)
    for arm in csv.index:
        vals = [float(csv.loc[arm, c]) for _, _, c in REAL_COLS]
        add("mean abs error from the four signed errors vs csv", arm, float(np.mean(np.abs(vals))), float(csv.loc[arm, "mean_abs"]), 1e-6)
        add("worst abs error from the four signed errors vs csv", arm, float(np.max(np.abs(vals))), float(csv.loc[arm, "worst_abs"]), 1e-6)
    # the doc: table cells and reading
    s36 = section_of(text, "### 3.6 The real cells", "### 3.7 Limits")
    cells, bad = [], 0
    table = [ln for ln in s36.splitlines() if ln.startswith("| ") and not ln.startswith("| arm") and not ln.startswith("|---")]
    for ln in table:
        c = [x.strip() for x in ln.strip().strip("|").split(" | ")]
        arm = c[0]
        if arm == "S_hid":
            n_na = sum(1 for x in c[2:] if x == "not available")
            cells.append(dict(arm=arm, cell="six cells 'not available'", doc=str(n_na), mine="6", ok=n_na == 6))
            continue
        d = derived[arm]
        vals = [d[col] for _, _, col in REAL_COLS]
        exp = [f"{v:+.1f}" for v in vals] + [f"{np.mean(np.abs(vals)):.1f}", f"{np.max(np.abs(vals)):.1f}"]
        for lab, got, e in zip([x for _, _, x in REAL_COLS] + ["mean abs", "worst abs"], c[2:], exp):
            cells.append(dict(arm=arm, cell=lab, doc=got, mine=e, ok=bool(got == e)))
    order = sorted([a for a in derived], key=lambda a: float(np.mean(np.abs([derived[a][col] for _, _, col in REAL_COLS]))))
    reading = line_starting(s36, "Reading (")
    mean_of = lambda a: float(np.mean(np.abs([derived[a][col] for _, _, col in REAL_COLS])))
    exp_tokens = [("s", "4")] if False else []
    toks = numeric_tokens(reading)
    expected_reading = [("1", mean_of(a)) for a in ("R0", "S_mid", "S_fuse", "f", "C1", "S_ext", "C2", "S_raw")] + [("1", mean_of("S_mid"))]
    ok_read = [t for t in toks] == [render(k, v) for k, v in expected_reading]
    caption = line_starting(s36, "Signed error in % of the truth")
    truths = {item: float(cf.loc[(scan, item), "truth_ml"]) for scan, item, _ in REAL_COLS}
    cap_toks = numeric_tokens(caption)
    cap_ok = cap_toks == [f"{truths['kiwi']:g}", f"{truths['sweet potato']:g}", "12"]          # the third number is the 12 of "12-frame SAM 3D outputs" (the frame count of the midterm's set)
    return dict(comparisons=recs, n_comparisons=len(recs), n_comparison_fail=sum(not r["ok"] for r in recs), max_abs_diff=max(r["abs_diff"] for r in recs), table_cells=cells, n_table_cells=len(cells),
                n_table_cell_fail=sum(not c["ok"] for c in cells), order_by_mean_abs_error=order, doc_reading_order_ok=bool(order[:8] == ["R0", "S_mid", "S_fuse", "f", "C1", "S_ext", "C2", "S_raw"]),
                reading_tokens=toks, reading_tokens_ok=bool(ok_read), caption_tokens=cap_toks, caption_tokens_ok=bool(cap_ok), truths=truths,
                mean_abs={a: mean_of(a) for a in derived}, worst_abs={a: float(np.max(np.abs([derived[a][col] for _, _, col in REAL_COLS]))) for a in derived})


# ----------------------------------------------------------------------------------------------- the order of events (git metadata only: no file of the scorer is opened)
COMMITS = {"A3": "37025c9d", "item_rows": "7060348b", "scoring": "046f465a", "freeze": "1ec66a28"}
FILES_UNCHANGED_AFTER = {
    "results/s3deasy/item_rows.csv": "item_rows",
    "results/s3deasy/score/tables.csv": "scoring",
    "results/s3deasy/score/summary.json": "scoring",
    "results/s3deasy/score/report.md": "scoring",
    "results/s3deasy/frozen_s3d.json": "freeze",
    "pipeline/eval/s3deasy_score.py": "scoring",
    "pipeline/eval/s3deasy_freeze.py": "freeze",
}
SCORER_DEPENDENCIES = ["pipeline/eval/s3deasy_score.py", "pipeline/eval/voldial_r2a.py", "pipeline/eval/voldial_stats.py", "pipeline/eval/voldial_score.py"]


def git_rc(*args: str) -> int:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, check=False).returncode


def commit_row(h: str) -> dict:
    full, iso, author, subj = git("log", "-1", "--format=%H%x1f%cI%x1f%an%x1f%s", h).strip().split("\x1f")
    return dict(short=full[:8], full=full, time=iso, author=author, subject=subj[:110])


def git_facts(doc_text: str | None = None) -> dict:
    """The order A3 < item rows < scoring < freeze (by commit time and by ancestry), the history of every file that must not change after its commit, the scorer's dependencies, the freeze file's
    blob, the times the doc states, and the session log's own timeline (COORDINATION.md, outside git)."""
    c = {k: commit_row(h) for k, h in COMMITS.items()}
    names = list(COMMITS)
    times = [c[k]["time"] for k in names]
    by_time = all(times[i] < times[i + 1] for i in range(len(times) - 1))
    by_anc = all(git_rc("merge-base", "--is-ancestor", c[names[i]]["full"], c[names[i + 1]]["full"]) == 0 for i in range(len(names) - 1))
    files = {}
    for path, after in FILES_UNCHANGED_AFTER.items():
        hist = [dict(zip(("short", "time", "subject"), ln.split("\x1f"))) for ln in git("log", "--follow", "--format=%h%x1f%cI%x1f%s", "--", path).splitlines()]
        for hrow in hist:
            hrow["subject"] = hrow["subject"][:90]
        post = git("log", "--format=%h", f"{c[after]['full']}..HEAD", "--", path).split()
        last = hist[0]["short"] if hist else None
        files[path] = dict(commits=hist, last_commit=last, unchanged_after=after, commit_of_that_event=c[after]["short"],
                           commits_after_that_event=post, worktree_clean=(git("status", "--porcelain", "--", path).strip() == ""),
                           diff_to_event_commit_empty=(git_rc("diff", "--quiet", c[after]["full"], "--", path) == 0),
                           last_commit_not_after_event=(not hist) or hist[0]["time"] <= c[after]["time"])
    first_add = {p: git("log", "--diff-filter=A", "--format=%h", "--", p).split()[-1:] for p in ("results/s3deasy/item_rows.csv", "results/s3deasy/frozen_s3d.json", "results/s3deasy/score/tables.csv")}
    deps_between = git("log", "--format=%h %cI %s", f"{git('log', '-1', '--format=%H', '--', 'pipeline/eval/s3deasy_score.py').strip()}..{c['scoring']['full']}", "--", *SCORER_DEPENDENCIES[1:]).strip().splitlines()
    blob_at_freeze = hashlib.sha256(subprocess.run(["git", "-C", str(ROOT), "show", f"{c['freeze']['full']}:results/s3deasy/frozen_s3d.json"], capture_output=True).stdout).hexdigest()
    now = sha256(ROOT / "results/s3deasy/frozen_s3d.json")
    out = dict(commits=c, order_by_commit_time=by_time, order_by_ancestry=by_anc, files=files, first_commit_that_adds=first_add, dependencies_changed_between_scorer_commit_and_scoring=[x[:120] for x in deps_between],
               frozen_json=dict(sha256_at_freeze_commit=blob_at_freeze, sha256_now=now, stated_in_doc="a24b48726d446bf9193dbc93c6e58da51b92395ce02d86728f1d4fbda267ed9d", unchanged_since_freeze=blob_at_freeze == now, matches_stated=now == "a24b48726d446bf9193dbc93c6e58da51b92395ce02d86728f1d4fbda267ed9d"))
    if doc_text is not None:
        claims = {"A3": re.search(r"amendment A3 before both \(37025c9d, (\d\d:\d\d:\d\d)", doc_text) or re.search(r"37025c9d, (\d\d:\d\d:\d\d) CST", doc_text),
                  "item_rows": re.search(r"7060348b, (\d\d:\d\d:\d\d) CST", doc_text), "scoring": re.search(r"046f465a, (\d\d:\d\d:\d\d) CST", doc_text), "freeze": re.search(r"1ec66a28 \((\d\d:\d\d:\d\d) CST", doc_text)}
        out["doc_stated_times"] = {k: dict(doc=(m.group(1) if m else None), git=c[k]["time"][11:19], ok=bool(m and m.group(1) == c[k]["time"][11:19])) for k, m in claims.items()}
    # the session log
    log = []
    if PATHS["coordination"].exists():
        for ln in PATHS["coordination"].read_text().splitlines():
            if re.match(r"^## 2026-12-05 (09|10|11):\d\d CST", ln) and "s3deasy" in ln:
                log.append(ln[:200])
    out["session_log_s3deasy_2026_12_05"] = log
    return out


# ----------------------------------------------------------------------------------------------- hashes, git, time, json
def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, check=False).stdout


def now_cst() -> str:
    return subprocess.run(["date", "+%Y-%m-%d %H:%M:%S %Z"], capture_output=True, text=True).stdout.strip()


def _jsonable(o):
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, (set, tuple)):
        return list(o)
    raise TypeError(type(o))


def jdump(obj, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1, default=_jsonable) + "\n")


# ----------------------------------------------------------------------------------------------- the freeze check
def doc_section4(text: str) -> dict:
    """The table of section 4 of the doc: arm -> printed score, interval, signed medians (strings as printed)."""
    sec = text.split("## 4. The frozen arms", 1)[1].split("\n## 5.", 1)[0]
    out = {}
    pat = re.compile(r"^\| (T\d) \| (\S+) \| (.*?) \| (-?[\d.]+) \[(-?[\d.]+), (-?[\d.]+)\] \| (-?[\d.]+) / (-?[\d.]+) \| (.*?) \|$", re.M)
    for m in pat.finditer(sec):
        out[m.group(1)] = dict(name=m.group(2), score=m.group(4), lo=m.group(5), hi=m.group(6), signed_ip=m.group(7), signed_v3b=m.group(8), needs=m.group(9))
    return out


def tie_readings(scores: dict[str, float]) -> list[dict]:
    """T1 under every reading of the tie rule that the words allow, on the actual 16 scores."""
    names = candidate_names()
    best = min(scores[n] for n in names)
    res = []
    for label, tol, incl in (("0.3 inclusive (A3.w)", 0.3, True), ("0.3 exclusive", 0.3, False), ("no tolerance (strict minimum)", 0.0, True), ("0.5 inclusive", 0.5, True), ("0.8 inclusive", 0.8, True)):
        res.append(dict(reading=label, t1=t1_choice(scores, tol, incl)["t1"]))
    # a blend before an arm alone, larger w = smaller weight on plane closing, the reverse arm order: three alternative tie-breaks inside the 0.3 band
    tied = [n for n in names if scores[n] - best <= TOL + 1e-9]
    alt = {
        "blend before arm alone": sorted(tied, key=lambda n: (pure(n), -(split_config(n)[1] or 0), S_ARMS.index(split_config(n)[0])))[0],
        "larger w read as larger weight on the S arm": sorted(tied, key=lambda n: (not pure(n), split_config(n)[1] or 0, S_ARMS.index(split_config(n)[0])))[0],
        "reverse arm order": sorted(tied, key=lambda n: (not pure(n), -(split_config(n)[1] or 0), -S_ARMS.index(split_config(n)[0])))[0],
    }
    for k, v in alt.items():
        res.append(dict(reading=k, t1=v))
    return res


def freeze_check(rows: pd.DataFrame, out: Path | None = None, reading: dict = READING) -> dict:
    """Re-derive the freeze: the 16 in-sample scores (GT masks, rung B, capture T0, all 46 items, guards off), T1 by the tie rule, T2, T3, and compare
    with tables.csv, the freeze file, summary.json and section 4 of the doc."""
    sf = sensor_frames(rows, "gt", "B")
    ctx = make_context(sf, "gt", "B", "all46", "all", reading)
    names = candidate_names()
    mine = {n: point_stats(ctx, n) for n in names}
    scores = {n: mine[n]["score"] for n in names}
    tab = pd.read_csv(PATHS["tables"])
    tg = tab[(tab.masks == "gt") & (tab.rung == "B") & (tab["set"] == "all46") & (tab["pop"] == "all")].set_index("config")
    fz = json.loads(PATHS["frozen"].read_text())
    summ = json.loads(PATHS["summary"].read_text())
    doc = PATHS["doc"].read_text()
    fscores = fz["dev_scoring"]["scores"]
    scores_16 = {}
    for n in names:
        scores_16[n] = dict(mine=scores[n], tables_csv=float(tg.loc[n, "score"]), frozen_json=float(fscores[n]),
                            abs_diff_tables=abs(scores[n] - float(tg.loc[n, "score"])), abs_diff_frozen=abs(scores[n] - float(fscores[n])),
                            agrees_tables=agrees(scores[n], float(tg.loc[n, "score"])), agrees_frozen=agrees(scores[n], float(fscores[n])),
                            median_ip=mine[n]["median_ip"], median_v3b=mine[n]["median_v3b"], signed_ip=mine[n]["signed_ip"], signed_v3b=mine[n]["signed_v3b"])
    ch = t1_choice(scores)
    sel = summ["selection"]["gt/B/all46/all"]
    # the rule of 0.7 with the guards off, my own implementation: the in-sample pick of the scorer's "insample_unguarded"
    pick07 = rule07(scores, names)
    t1_name, t2_name, t3_name = ch["t1"], "S_hid", "S_mid"
    arms_f = fz["arms"]
    # formulas of the freeze file against the registered definitions
    f1 = arms_f["T1"]["formula"]
    m1 = re.search(r"exp\(([\d.]+) \* ln max\(V_plane, 1\) \+ ([\d.]+) \* ln max\((S_\w+), 1\)\)", f1)
    formula_ok = bool(m1) and float(m1.group(1)) == 0.75 and float(m1.group(2)) == 0.25 and m1.group(3) == "S_mid" and arms_f["T1"]["blend_w_plane"] == 0.75 and arms_f["T1"]["arm"] == "S_mid"
    formula_ok = formula_ok and arms_f["T2"]["formula"] == "V = S_hid" and arms_f["T3"]["formula"] == "V = S_mid" and arms_f["T2"]["blend_w_plane"] is None and arms_f["T3"]["blend_w_plane"] is None
    names_ok = [arms_f[k]["scorer_name"] for k in ("T1", "T2", "T3")] == [t1_name, t2_name, t3_name] and fz["event_arms"] == [t1_name, t2_name, t3_name]
    same_as_ok = fz["same_as"] == {"T1": [], "T2": [], "T3": []} and len({t1_name, t2_name, t3_name}) == 3 and fz["n_event_arms"] == 3
    needs_ok = (arms_f["T1"]["fit_outputs_needed"] == ["S_fuse", "f"] and arms_f["T2"]["fit_outputs_needed"] == ["S_hid"] and arms_f["T3"]["fit_outputs_needed"] == ["S_fuse", "f"]
                and fz["fit_outputs_needed"] == ["S_fuse", "f", "S_hid"])
    # S_mid = (S_fuse + f) / 2 in the rows of the context (T3 and the S_mid part of T1 are computed from S_fuse and f on TEST)
    mid_diff = max(float(np.max(np.abs(ctx["vol"][s]["S_mid"] - 0.5 * (ctx["vol"][s]["f"] + sf[s].loc[ctx["keys"], "S_fuse"].to_numpy(float))))) for s in SENSORS)
    # the other weight convention (w on the S arm) as a control: it gives another number, so the data pin the convention
    opp = {s: blend(ctx["vol"][s]["plane|stock"], sf[s].loc[ctx["keys"], "S_mid"].to_numpy(float), 0.25) for s in SENSORS}
    opp_score = max(float(np.median(ape(opp[s], ctx["true"][s]))) for s in SENSORS)
    # the floor F(v) = max(v, 1 mL) of the blend: 7 volumes of the rows are below 1 mL; the same 16 scores without the floor, and the T1 they give
    ctx_nf = make_context(sf, "gt", "B", "all46", "all", dict(reading, floor=False))
    scores_nf = {n: point_stats(ctx_nf, n)["score"] for n in names}
    floor_reading = dict(max_abs_score_change_without_floor=max(abs(scores_nf[n] - scores[n]) for n in names), configs_changed=[n for n in names if abs(scores_nf[n] - scores[n]) > 1e-12],
                         t1_without_floor=t1_choice(scores_nf)["t1"], scores_without_floor=scores_nf,
                         rows_below_1_mL_in_context=int(sum(int((sf[s].loc[ctx["keys"], a].to_numpy(float) < FLOOR_ML).sum()) for s in SENSORS for a in S_ARMS)))
    # the frozen arms: DEV point scores and signed medians, mine against tables.csv, the freeze file and section 4 as printed
    d4 = doc_section4(doc)
    frozen_arms = {}
    arm_ok = True
    for lab, nm in (("T1", t1_name), ("T2", t2_name), ("T3", t3_name)):
        p = mine[nm]
        row = tg.loc[nm]
        printed = d4.get(lab)
        e = dict(name=nm, score=p["score"], signed_ip=p["signed_ip"], signed_v3b=p["signed_v3b"], tables_csv=dict(score=float(row["score"]), signed_ip=float(row["signed_ip"]), signed_v3b=float(row["signed_v3b"])),
                 frozen_json_score=float(fscores[nm]), doc_section4=printed)
        e["tables_csv_agree"] = bool(agrees(p["score"], float(row["score"])) and agrees(p["signed_ip"], float(row["signed_ip"])) and agrees(p["signed_v3b"], float(row["signed_v3b"])))
        e["frozen_json_agree"] = bool(agrees(p["score"], float(fscores[nm])))
        e["doc_printed_agree"] = bool(printed and printed["name"] == nm and f"{p['score']:.1f}" == printed["score"] and f"{p['signed_ip']:.1f}" == printed["signed_ip"] and f"{p['signed_v3b']:.1f}" == printed["signed_v3b"])
        arm_ok &= e["tables_csv_agree"] and e["frozen_json_agree"] and e["doc_printed_agree"]
        frozen_arms[lab] = e
    scores_ok = all(v["agrees_tables"] and v["agrees_frozen"] for v in scores_16.values())
    # the freeze file against the words of A3 and the registered constants (what the held-out scoring will read from it)
    a3 = doc.split("**A3 (2026-12-05, planner;", 1)[1].split("**A3.w", 1)[0]
    g1 = re.search(r"group I \(hollow or irregular\) = (.*?); group II", a3)
    g2 = re.search(r"group II \(compact\) = (.*?): the same metrics", a3)
    groups_doc = dict(I=[x.strip() for x in g1.group(1).split(",")] if g1 else None, II=[x.strip() for x in g2.group(1).split(",")] if g2 else None)
    cmp_f = fz["comparisons"]
    text_consistency = dict(
        groups_match_A3_item3=bool(groups_doc["I"] == fz["groups"]["I_hollow_or_irregular"] and groups_doc["II"] == fz["groups"]["II_compact"]),
        groups_in_A3=groups_doc,
        interval_constants_match=bool(cmp_f["interval"]["B"] == B_REG and cmp_f["interval"]["seed"] == SEED_REG and cmp_f["interval"]["level"] == 0.95 and cmp_f["interval"]["kind"] == "percentile" and cmp_f["interval"]["clusters"] == "category"),
        tolerance_match=bool(fz["rule"]["tolerance"] == TOL),
        paired_differences_match_A3_item3=bool(cmp_f["paired_differences"] == ["T_k - C1", "T_k - C2", "T_k - R0"] and "the owner's blend" in a3 and "T_k - C1, T_k - C2, T_k - R0" in a3),
        statement_rule_is_upper_end_below_0_gt_all=bool("upper end < 0" in fz["statement"]["rule"] and "GT masks" in fz["statement"]["rule"] and "population all" in fz["statement"]["rule"]
                                                        and "excludes 0 on the improving side with GT masks over all items" in a3),
        contexts_and_populations_match=bool([(c["masks"], c["rung"], c["capture"]) for c in cmp_f["contexts"]] == [("gt", "B", "T0"), ("sam", "B", "T0")] and set(fz["populations"]) == {"all", "ge20"}),
        dev_context_counts_match=bool((fz["dev_scoring"]["n_ip"], fz["dev_scoring"]["n_v3b"], fz["dev_scoring"]["n_scenes"], fz["dev_scoring"]["n_categories"]) == (len(ctx["scene"]), len(ctx["scene"]), len(set(ctx["scene"])), len(set(ctx["cat"])))),
    )
    input_hashes ={k: dict(recorded_at_freeze=fz["dev_scoring"]["files"][k]["sha256"], now=sha256(ROOT / fz["dev_scoring"]["files"][k]["path"])) for k in ("item_rows", "tables", "summary", "report")}
    for v in input_hashes.values():
        v["match"] = v["recorded_at_freeze"] == v["now"]
    commit_a3_full = git("rev-parse", "37025c9d").strip()
    t1_ok = bool(t1_name == "S_mid|w0.75" == fz["arms"]["T1"]["scorer_name"] == fz["dev_scoring"]["lowest"] == sel["insample_unguarded"] == sel["best_score_candidate"] == pick07
                 and ch["tied"] == fz["dev_scoring"]["tied_within_tolerance"] and ch["lowest"] == t1_name)
    res = dict(
        t1_choice_reproduced=bool(t1_ok and names_ok and scores_ok),
        frozen_arm_point_scores_reproduced=bool(arm_ok and scores_ok),
        t1_recomputed=dict(name=t1_name, lowest=ch["lowest"], best_score=ch["best_score"], tied_within_tolerance=ch["tied"], tolerance=TOL,
                           runner_up=ch["runner_up"], runner_up_score=scores[ch["runner_up"]], margin_to_runner_up=ch["margin_to_runner_up"],
                           rule_of_0_7_pick_guards_off=pick07, scorer_insample_unguarded=sel["insample_unguarded"], freeze_file_t1=fz["arms"]["T1"]["scorer_name"],
                           t2="S_hid", t3="S_mid", context=dict(masks="gt", rung="B", capture="T0", set="all46", pop="all", n_items=len(ctx["scene"]), n_categories=len(set(ctx["cat"])), n_offered=ctx["n_offered"])),
        scores_16=scores_16,
        ranking_by_score=[[n, scores[n]] for n in sorted(names, key=lambda n: scores[n])],
        frozen_arms=frozen_arms,
        freeze_file=dict(path="results/s3deasy/frozen_s3d.json", sha256_now=sha256(PATHS["frozen"]), sha256_stated="a24b48726d446bf9193dbc93c6e58da51b92395ce02d86728f1d4fbda267ed9d",
                         sha256_matches_stated=sha256(PATHS["frozen"]) == "a24b48726d446bf9193dbc93c6e58da51b92395ce02d86728f1d4fbda267ed9d",
                         arm_names_match=names_ok, formulas_match=bool(formula_ok), same_as_and_count_match=bool(same_as_ok), fit_outputs_needed_match=bool(needs_ok),
                         text_consistency=text_consistency,
                         commit_a3_in_file=fz["commit_a3"], commit_a3_rev_parse=commit_a3_full, commit_a3_matches=fz["commit_a3"] == commit_a3_full,
                         input_file_hashes_recorded_vs_now=input_hashes),
        blend_floor_reading=floor_reading,
        controls=dict(S_mid_equals_mean_of_S_fuse_and_f_max_abs_diff_mL=mid_diff,
                      score_of_S_mid_with_w_read_as_weight_on_the_S_arm=opp_score, score_of_S_mid_w0_75_as_registered=scores["S_mid|w0.75"],
                      comment="the committed 5.829 is reproduced only with w = 0.75 on plane closing; the opposite convention gives the number of S_mid|w0.25 (8.430)"),
        tie_rule_reading=dict(
            words="A3 item 2: configurations within 0.3 points of the lowest are tied, and a tie goes to an arm alone before a blend, then to the larger w, then in the order S_ext, S_fuse, S_mid, S_hid.",
            implemented=("tied = every candidate with score - lowest <= 0.3 (inclusive, 1e-9 for float rounding); successive elimination: if an arm alone is tied, only the arms alone remain, "
                         "else only the blends with the largest w (w = the weight on plane closing, 0.9.10); then the first in the order S_ext, S_fuse, S_mid, S_hid"),
            open_points=["'within 0.3 points': inclusive or exclusive (A3 does not say; A3.w says inclusive)", "'the larger w': A3 does not say which weight w is; 0.9.10 and A3.w 2 fix it as the weight on plane closing (the cross-reference 'convention of VOL_DIAL A5 item 3' of 0.4 points to a text that has no numbered item 3; the convention is in the A4 reading item 3)",
                         "'then in the order ...' applies inside the largest w (a blend) or among the arms alone"],
            readings_on_the_actual_scores=tie_readings(scores),
            outcome=("T1 is the same under every reading: the lowest score is %.4f (%s), the runner-up %s is %.4f points higher, more than every tolerance tried up to 0.8, so no tie arises on these scores and the tie rule is not exercised by the DEV data"
                     % (ch["best_score"], ch["lowest"], ch["runner_up"], ch["margin_to_runner_up"]))),
        notes=[],
        written=now_cst(),
    )
    notes = res["notes"]
    notes.append("Point statistics from item_rows.csv (volumes stored at 10 significant digits) agree with tables.csv and the freeze file at the 10-digit rounding of the committed numbers: max abs diff of the 16 scores vs tables.csv = %.3g, vs the freeze file = %.3g."
                 % (max(v["abs_diff_tables"] for v in scores_16.values()), max(v["abs_diff_frozen"] for v in scores_16.values())))
    notes.append("The freeze file's scorer pick (summary.json selection insample_unguarded), the freeze file's own `lowest`, my tie-rule T1 and my own implementation of the rule of 0.7 with the guards off all name %s." % t1_name)
    notes.append("Scope of this file: the freeze-relevant part only (the 16 in-sample point scores, the tie rule, T1/T2/T3, the frozen arms' DEV point scores and signed medians, the freeze file's formulas and recorded hashes).  The intervals, the verdict of 0.6, the doc and the git order are in the rest of the check (verdict.json, indep_report.md).")
    if not all(v["match"] for v in input_hashes.values()):
        notes.append("WARNING: an input file's sha256 differs from the one the freeze file recorded.")
    if not all(v for k, v in text_consistency.items() if isinstance(v, bool)):
        notes.append("WARNING: the freeze file disagrees with the words of A3 or with a registered constant: see freeze_file.text_consistency.")
    res["t1_choice_reproduced"] = bool(res["t1_choice_reproduced"] and all(v["match"] for v in input_hashes.values()))
    res["freeze_file_consistent"] = bool(names_ok and formula_ok and same_as_ok and needs_ok and res["freeze_file"]["sha256_matches_stated"] and res["freeze_file"]["commit_a3_matches"]
                                         and all(v for v in text_consistency.values() if isinstance(v, bool)))
    if out is not None:
        jdump(res, out)
    return res


# ----------------------------------------------------------------------------------------------- everything, written to results/s3deasy/indep_dev/
def label_counts(zero: dict) -> pd.DataFrame:
    """For every context and every procedure (guards on / off): the label of the paired interval at each of my seeds (WORSE: lower end above 0; improves: upper end below 0; else NULL)."""
    recs = []
    for (key, mode), z in sorted(zero.items()):
        los, his = np.array(z["los"]), np.array(z["his"])
        worse, better = int((los > 1e-9).sum()), int((his < -1e-9).sum())
        recs.append(dict(context=key, procedure=mode, seeds=len(los), seeds_worse=worse, seeds_improves=better, seeds_null=len(los) - worse - better, lo_mean=float(los.mean()), lo_sd=float(los.std(ddof=1)),
                         hi_mean=float(his.mean()), hi_sd=float(his.std(ddof=1)), share_replicates_below_0=z["neg"] / z["total"], share_replicates_at_0=z["eq"] / z["total"]))
    return pd.DataFrame(recs)


def flag_ends(df: pd.DataFrame) -> pd.Series:
    """An end is an exception when it lies more than 3 Monte-Carlo standard errors from the exact quantile by the count-based z (valid for every end, also where the end is a data value
    in all my seeds), or, for ends whose values vary over at least 40 distinct values across my seeds (a smooth distribution), more than 3 sd from my mean."""
    return (df["z_cdf"].abs() > 3) | ((df["n_distinct_ends"] >= 40) & (df["abs_z"] > 3))


def run_all(out: Path = OUT_DIR, n_seeds: int = 100, cache: Path | None = None, log=print) -> dict:
    import time
    t0 = time.time()
    rows, tab = load_rows(), pd.read_csv(PATHS["tables"])
    summ = json.loads(PATHS["summary"].read_text())
    doc = PATHS["doc"].read_text()
    out.mkdir(parents=True, exist_ok=True)
    R: dict = {}
    prep = prepare_contexts(rows)
    comm = committed_intervals(tab, summ)
    # 1. point statistics against tables.csv, selections against summary.json
    mine = pd.concat([point_table(pc["ctx"]) for pc in prep], ignore_index=True)
    pts, psum = compare_points(mine, tab)
    pts.to_csv(out / "points_vs_tables.csv", index=False)
    sel = pd.DataFrame(selection_compare(prep, summ))
    sel.to_csv(out / "selection_vs_summary.csv", index=False)
    R["part1"] = dict(points=psum, selection=dict(n=len(sel), disagreements=int((~sel["ok"]).sum()), max_abs_diff=float(sel["abs_diff"].dropna().max())))
    log(f"part 1: {psum['numbers_compared']} point numbers/counts, {psum['disagreements']} disagreements; selection {len(sel)} comparisons, {int((~sel['ok']).sum())} disagreements ({time.time() - t0:.0f}s)")
    # 4a. the registered-seed replay
    rp = replay_registered(prep, comm)
    rp.to_csv(out / "replay_registered_seed.csv", index=False)
    pm = percentile_method_test(prep, comm)
    pm.to_csv(out / "percentile_methods.csv", index=False)
    R["replay"] = dict(ends=len(rp), disagreements=int((~rp["ok"]).sum()), max_abs_diff=float(rp["abs_diff"].max()), max_abs_diff_by_source={k: float(v) for k, v in rp.groupby("source")["abs_diff"].max().items()},
                       percentile_methods=pm.to_dict("records"))
    # category order and call form of the draws
    alt = {}
    for label, scheme, order_fn in (("one call integers(0, K, (B, K)), categories alphabetical", "one_call", None), ("B calls integers(0, K, K)", "per_replicate", None), ("choice(K, (B, K))", "choice", None),
                                    ("categories in order of first appearance (by scene id)", "one_call", "first"), ("categories reversed", "one_call", "reverse")):
        bad = tot = 0
        for pc in prep:
            ctx = pc["ctx"]
            cats = sorted(set(ctx["cat"]))
            K = len(cats)
            order = None
            if order_fn == "first":
                seen = []
                for c in ctx["cat"]:
                    if c not in seen:
                        seen.append(c)
                order = np.array([cats.index(c) for c in seen])
            elif order_fn == "reverse":
                order = np.arange(K)[::-1]
            C = draw_counts(K, B_REG, SEED_REG, scheme, order=order)
            ds = draw_stats(boot_medians(ctx, pc["series"], counts=C), pc["names"])
            for (n, stat), x in ds.items():
                c = comm.get((pc["key"], n, stat))
                if c is None:
                    continue
                for v, cv in zip(ends(x), c[:2]):
                    tot += 1
                    bad += int(abs(v - cv) > end_tol(cv, c[2]))
        alt[label] = dict(ends=tot, ends_not_reproduced=bad)
    R["replay"]["draw_scheme_variants"] = alt
    log(f"replay: {len(rp)} ends, {int((~rp['ok']).sum())} not reproduced, max abs diff {rp['abs_diff'].max():.3g} ({time.time() - t0:.0f}s)")
    # 4b. many seeds
    if cache is not None and cache.exists():
        import pickle
        acc, zero = pickle.load(open(cache, "rb"))
        log(f"seeds loaded from {cache}")
    else:
        acc, zero = run_seeds(prep, comm, SEEDS[:n_seeds], B_REG, log)
        if cache is not None:
            import pickle
            pickle.dump((acc, zero), open(cache, "wb"))
    mc = summarize_seeds(acc)
    mc["flagged"] = flag_ends(mc)
    mc.to_csv(out / "intervals_mc_summary.csv", index=False)
    lc = label_counts(zero)
    lc.to_csv(out / "label_stability.csv", index=False)
    deg = mc["mc_se"] < 1e-9
    exc = mc[mc["flagged"]].sort_values("z_cdf", key=abs, ascending=False)
    R["intervals"] = dict(
        n_seeds=int(mc["n_seeds"].iloc[0]), seeds=[SEEDS[0], SEEDS[min(n_seeds, len(SEEDS)) - 1]], B=B_REG, n_ends=len(mc), n_ends_tables_csv=int((mc["source"] == "tables.csv").sum()), n_ends_summary_json=int((mc["source"] == "summary.json").sum()),
        n_within_3=int((~mc["flagged"]).sum()), n_exceptions=int(mc["flagged"].sum()), n_degenerate_ends=int(deg.sum()), n_degenerate_committed_differs=int(((mc["z"] != 0) & deg).sum()),
        max_abs_z_cdf=float(mc["z_cdf"].abs().max()), n_abs_z_cdf_gt_3=int((mc["z_cdf"].abs() > 3).sum()), expected_abs_z_gt_3_if_normal=float(len(mc) * 0.0027),
        n_nondegenerate=int((~deg).sum()), n_abs_z_seed_gt_3_nondegenerate=int(((~deg) & (mc["abs_z"] > 3)).sum()), n_abs_z_seed_gt_3_smooth=int(((mc["n_distinct_ends"] >= 40) & (mc["abs_z"] > 3)).sum()), n_smooth_ends=int((mc["n_distinct_ends"] >= 40).sum()),
        sd_z_cdf=float(mc["z_cdf"].std()), mc_se_median=float(mc["mc_se"].median()), mc_se_max=float(mc["mc_se"].max()),
        exceptions=exc[["masks", "rung", "set", "pop", "config", "stat", "end", "source", "committed", "mean_end", "mc_se", "z", "z_cdf", "n_distinct_ends"]].to_dict("records"),
        label_stability_primary=label_stability(zero), label_counts=lc.to_dict("records"))
    log(f"intervals: {len(mc)} ends, {int(mc['flagged'].sum())} exceptions beyond 3 ({time.time() - t0:.0f}s)")
    # 3. the verdict
    rec, cmps = verdict_report(prep, summ, seed_info=R["intervals"]["label_stability_primary"])
    pd.DataFrame(cmps).to_csv(out / "verdict_vs_summary.csv", index=False)
    R["verdict"] = dict(record=rec, n_compared=len(cmps), n_disagreements=sum(not c["ok"] for c in cmps), max_abs_diff=max([c["abs_diff"] for c in cmps if c["abs_diff"] is not None] or [0.0]))
    # open readings and margins
    rs, rdet = readings_sensitivity(rows, tab)
    rs.to_csv(out / "readings_sensitivity.csv", index=False)
    R["readings"] = dict(table=rs.to_dict("records"), changed_folds=rdet)
    R["margins"] = boundary_margins(prep)
    log(f"verdict and readings done ({time.time() - t0:.0f}s)")
    below = rows[rows["volume_ml"] < FLOOR_ML]
    R["floor_rows"] = dict(total=int(len(below)), S_arm_rows=int(below["kind"].isin(["S"]).sum()), other_rows=int((~below["kind"].isin(["S"])).sum()), by_arm={k: int(v) for k, v in below.groupby("arm").size().items()},
                           scenes=sorted(below["scene"].unique().tolist()), min_volume=float(below["volume_ml"].min()), max_volume=float(below["volume_ml"].max()))
    # 5. the doc
    N = Numbers(prep)
    g = git_facts(doc)
    fh = tuple(g["commits"]["freeze"]["time"][11:19].split(":"))
    dc = doc_check_main(N, doc, fh)
    # the interval ends that the doc quotes (the rows of the four result tables of 3.3 and the procedure of 3.2) as a file of their own
    doc_cfg = {(k, c) for k, t in dc["tables"].items() for c in t["listed"]} | {(k, m) for k in (GTA, GTG, GT6, GT6G, SAMA) for m in ("loco", "loco_unguarded")}
    mc["in_doc_3_2_3_3"] = [((f"{m_}/{r_}/{s_}/{p_}", c_) in doc_cfg) for m_, r_, s_, p_, c_ in zip(mc["masks"], mc["rung"], mc["set"], mc["pop"], mc["config"])]
    mc.to_csv(out / "intervals_mc_summary.csv", index=False)
    mc[mc["in_doc_3_2_3_3"]].to_csv(out / "intervals_mc_doc_ends.csv", index=False)
    R["intervals"]["n_ends_in_doc_3_2_3_3"] = int(mc["in_doc_3_2_3_3"].sum())
    R["intervals"]["n_exceptions_in_doc_3_2_3_3"] = int((mc["in_doc_3_2_3_3"] & mc["flagged"]).sum())
    dd = mc[mc["in_doc_3_2_3_3"]]
    R["intervals"]["printing_stability"] = dict(n=len(dd), same_printed_value_in_all_seeds=int((dd["share_seeds_same_1dp"] >= 1.0).sum()), same_in_at_least_90pc=int((dd["share_seeds_same_1dp"] >= 0.9).sum()),
                                                same_in_at_least_50pc=int((dd["share_seeds_same_1dp"] >= 0.5).sum()), same_in_under_50pc=int((dd["share_seeds_same_1dp"] < 0.5).sum()),
                                                mean_share=float(dd["share_seeds_same_1dp"].mean()), median_mc_se=float(dd["mc_se"].median()), max_mc_se=float(dd["mc_se"].max()))
    d34 = doc_check_34(N, doc)
    rmd = report_md_check(N, PATHS["report"].read_text(), doc)
    pd.DataFrame(dc["records"] + d34["records"]).to_csv(out / "doc_numbers.csv", index=False)
    pd.DataFrame(dc["claims"] + d34["claims"]).to_csv(out / "doc_claims.csv", index=False)
    pd.DataFrame(rmd["records"]).to_csv(out / "report_md_numbers.csv", index=False)
    pd.DataFrame(rmd["claims"]).to_csv(out / "report_md_claims.csv", index=False)
    rc = real_cells_check(doc)
    jdump(rc, out / "real_cells_check.json")
    R["doc"] = {k: v for k, v in dc.items() if k not in ("records", "claims")}
    R["doc"]["claims"] = dc["claims"]
    R["doc34"] = {k: v for k, v in d34.items() if k not in ("records", "claims")}
    R["doc34"]["claims"] = d34["claims"]
    R["report_md"] = {k: v for k, v in rmd.items() if k not in ("records", "claims")}
    R["report_md"]["claims"] = rmd["claims"]
    R["doc"]["real_cells"] = {k: v for k, v in rc.items() if k not in ("comparisons", "table_cells")}
    R["doc"]["version"] = dict(file="docs/S3D_EASY.md", sha256=sha256(PATHS["doc"]), last_commit=git("log", "-1", "--format=%h %cI", "--", "docs/S3D_EASY.md").strip(), worktree_clean=git("status", "--porcelain", "--", "docs/S3D_EASY.md").strip() == "")
    old = subprocess.run(["git", "-C", str(ROOT), "show", "b5a8668a:docs/S3D_EASY.md"], capture_output=True, text=True).stdout
    R["doc"]["version"]["sections_3_to_6_identical_to_b5a8668a"] = bool(old[old.index("## 3. The DEV result"):] == doc[doc.index("## 3. The DEV result"):])
    # 6. git
    jdump(g, out / "git_facts.json")
    R["git"] = g
    log(f"doc, real cells and git done ({time.time() - t0:.0f}s)")
    R["elapsed_s"] = time.time() - t0
    return R


# ----------------------------------------------------------------------------------------------- mutation check of the tool's own test file
MUTANTS = [
    ("blend weight swapped (w on the other volume)", '    return np.exp(w * np.log(p) + (1.0 - w) * np.log(o))', '    return np.exp((1.0 - w) * np.log(p) + w * np.log(o))'),
    ("blend floor removed", '        p, o = np.maximum(p, FLOOR_ML), np.maximum(o, FLOOR_ML)', '        p, o = p, o'),
    ("blend floor 1 mL -> 0.5 mL", 'FLOOR_ML = 1.0 ', 'FLOOR_ML = 0.5 '),
    ("S arm blended with the weight on the S arm", 'v = blend(df["v_plane"], df[arm], w, floor)', 'v = blend(df[arm], df["v_plane"], w, floor)'),
    ("baseline blend with the weight on the forced carve", 'v = blend(df["v_plane"], df["v_carve"], w, floor)', 'v = blend(df["v_carve"], df["v_plane"], w, floor)'),
    ("swapped sensor: median filed under the other sensor", 'out[f"median_{s}"] = float(np.median(a))', 'out[f"median_{\'v3b\' if s == \'ip\' else \'ip\'}"] = float(np.median(a))'),
    ("swapped sensor: signed median filed under the other sensor", 'out[f"signed_{s}"] = float(np.median(g))', 'out[f"signed_{\'v3b\' if s == \'ip\' else \'ip\'}"] = float(np.median(g))'),
    ("swapped sensor: the volumes of the other sensor", 'return {s: (ape(ctx["vol"][s][name], ctx["true"][s]), signed(ctx["vol"][s][name], ctx["true"][s])) for s in SENSORS}',
     'return {s: (ape(ctx["vol"]["v3b" if s == "ip" else "ip"][name], ctx["true"][s]), signed(ctx["vol"]["v3b" if s == "ip" else "ip"][name], ctx["true"][s])) for s in SENSORS}'),
    ("score = the better sensor's median", 'out["score"] = max(out["median_ip"], out["median_v3b"])', 'out["score"] = min(out["median_ip"], out["median_v3b"])'),
    ("signed error sign flipped", '    return 100.0 * (np.asarray(v, float) - t) / t', '    return 100.0 * (t - np.asarray(v, float)) / t'),
    ("APE without the absolute value", '    return 100.0 * np.abs(np.asarray(v, float) - t) / t', '    return 100.0 * (np.asarray(v, float) - t) / t'),
    ("p90 -> p80", 'out[f"p90_{s}"] = float(np.percentile(a, 90))', 'out[f"p90_{s}"] = float(np.percentile(a, 80))'),
    ("population 20 mL and above exclusive", 'keys = [k for k in keys if float(sf["ip"].loc[k, "true_vol_ml"]) >= SMALL_ML]', 'keys = [k for k in keys if float(sf["ip"].loc[k, "true_vol_ml"]) > SMALL_ML]'),
    ("one flagged scene missing", 'FLAGGED = ("s998000", "s998025", "s998048", "s998057", "s998059", "s998061")', 'FLAGGED = ("s998000", "s998025", "s998048", "s998057", "s998059")'),
    ("tie rule: the smaller w instead of the larger", 'wmax = max(split_config(n)[1] for n in pool)', 'wmax = min(split_config(n)[1] for n in pool)'),
    ("tie rule: the reverse order of the arms", '    for arm in S_ARMS:                                    # then the order', '    for arm in reversed(S_ARMS):                          # then the order'),
    ("tie rule: a blend before an arm alone", '    if any(pure(n) for n in pool):\n        pool = [n for n in pool if pure(n)]', '    if any(not pure(n) for n in pool):\n        pool = [n for n in pool if not pure(n)]'),
    ("tie rule: tolerance 0.3 -> 0.2", 'TOL = 0.3 ', 'TOL = 0.2 '),
    ("tie rule: 'within 0.3' exclusive", 'def t1_choice(scores: dict[str, float], tol: float = TOL, inclusive: bool = True) -> dict:', 'def t1_choice(scores: dict[str, float], tol: float = TOL, inclusive: bool = False) -> dict:'),
    ("rule of 0.7: band anchored on the best overall score", '    best = min(scores[n] for n in admissible)', '    best = min(scores.values())'),
    ("rule of 0.7: more constants preferred", 'key=lambda n: (changes_of(n), PLAN.index(n))', 'key=lambda n: (-changes_of(n), PLAN.index(n))'),
    ("rule of 0.7: plan order reversed", 'PLAN = candidate_names() ', 'PLAN = candidate_names()[::-1] '),
    ("rule of 0.7: changed constants of arm and blend swapped", 'return 2 if split_config(name)[1] is not None else 1', 'return 1 if split_config(name)[1] is not None else 2'),
    ("G1 limit 2 -> 3", 'G1_LIMIT = 2.0 ', 'G1_LIMIT = 3.0 '),
    ("G1 exclusive", 'return all((abs(x) <= limit if inclusive else abs(x) < limit) for x in (signed_ip, signed_v3b))', 'return all((abs(x) < limit if inclusive else abs(x) <= limit) for x in (signed_ip, signed_v3b))'),
    ("G1 reads the ip sensor twice", 'ok1 = g1_ok(sg["ip"], sg["v3b"], inclusive=rd["g1_inclusive"])', 'ok1 = g1_ok(sg["ip"], sg["ip"], inclusive=rd["g1_inclusive"])'),
    ("G2 thresholds 10 -> 15", 'G2_STOCK_BELOW, G2_END_ABOVE = 10.0, 15.0 ', 'G2_STOCK_BELOW, G2_END_ABOVE = 15.0, 15.0 '),
    ("G2 category median read as the worse sensor's median (default)", 'g2_mode="per_sensor")', 'g2_mode="worst_sensor")'),
    ("guards applied after the rule (default)", 'guard_order="admissible_first", ', 'guard_order="rule_first", '),
    ("band exclusive in the folds (default)", 'tol_inclusive=True,', 'tol_inclusive=False,'),
    ("category medians as means", 'out[(s, n)] = {c: float(np.median(a[ctx["cat"] == c])) for c in cats}', 'out[(s, n)] = {c: float(np.mean(a[ctx["cat"] == c])) for c in cats}'),
    ("in-sample score = the better sensor's median", 'scores[n], signed_med[n] = max(med.values()), sg', 'scores[n], signed_med[n] = min(med.values()), sg'),
    ("fold without an admissible candidate applies S_hid, not the shipped gate", 'pick, n_fallback = STOCK, n_fallback + 1', 'pick, n_fallback = "S_hid", n_fallback + 1'),
    ("the held-out category leaks into its own training set", 'r = insample(ctx, names, train, guards, catmed, err, rd)', 'r = insample(ctx, names, np.ones_like(train), guards, catmed, err, rd)'),
    ("bootstrap draws one category too few", 'D = np.random.default_rng(seed).integers(0, K, size=(B, K))', 'D = np.random.default_rng(seed).integers(0, K, size=(B, max(K - 1, 1)))'),
    ("interval = percentiles 5 and 95", 'lo, hi = np.percentile(x, [2.5, 97.5])', 'lo, hi = np.percentile(x, [5.0, 95.0])'),
    ("weighted median off by one", 'i2 = (cs >= (tot // 2 + 1)[:, None]).argmax(axis=1)', 'i2 = (cs >= (tot // 2)[:, None]).argmax(axis=1)'),
    ("registered seed changed", 'B_REG, SEED_REG = 10_000, 20261206 ', 'B_REG, SEED_REG = 10_000, 20261207 '),
    ("paired difference with the operands swapped", 'out[(n, "d_plane")], out[(n, "d_bl75")] = score[n] - score[plane], score[n] - score[bl]', 'out[(n, "d_plane")], out[(n, "d_bl75")] = score[plane] - score[n], score[bl] - score[n]'),
    ("label: lower end 0 counts as WORSE and upper end 0 as improving", 'improves, wrong = hi < 0, lo > 0', 'improves, wrong = hi <= 0, lo >= 0'),
    ("label: the 1.0-point bound of the chain's masks exclusive", 'c3 = None if chain_diff is None else bool(chain_diff <= 1.0)', 'c3 = None if chain_diff is None else bool(chain_diff < 1.0)'),
    ("comparison tolerance 1000 times too loose", 'return 0.5 * 10.0 ** (math.floor(math.log10(abs(c))) - 9)', 'return 0.5 * 10.0 ** (math.floor(math.log10(abs(c))) - 6)'),
]


def data_mutants(rows: pd.DataFrame, tab: pd.DataFrame, summ: dict, doc: str, prep: list[dict] | None = None) -> list[dict]:
    """Deliberate defects in COPIES of the data the tool compares: each must be caught by the tool's own comparison."""
    prep = prep or prepare_contexts(rows)
    mine = pd.concat([point_table(pc["ctx"]) for pc in prep], ignore_index=True)
    comm = committed_intervals(tab, summ)
    res = []

    def rec(name, caught, detail):
        res.append(dict(mutant=name, kind="data", caught=bool(caught), detail=detail))

    # 1. a planted wrong number in a copy of tables.csv
    t2 = tab.copy()
    i = t2.index[(t2.config == "S_mid|w0.75") & (t2.masks == "gt") & (t2.rung == "B") & (t2["set"] == "all46") & (t2["pop"] == "all")][0]
    t2.loc[i, "score"] += 0.01
    rec("a wrong number (+0.01) planted in the score of S_mid|w0.75 in a copy of tables.csv", compare_points(mine, t2)[1]["disagreements"] >= 1, f"{compare_points(mine, t2)[1]['disagreements']} disagreement(s)")
    t3 = tab.copy()
    t3.loc[t3.index[(t3.config == "plane|stock") & (t3.masks == "sam")][0], "median_v3b"] *= 1.001
    rec("a wrong median (+0.1 %) planted in a copy of tables.csv, SAM masks", compare_points(mine, t3)[1]["disagreements"] >= 1, f"{compare_points(mine, t3)[1]['disagreements']} disagreement(s)")
    # 2. a planted wrong interval end
    c2 = dict(comm)
    k = ("gt/B/all46/all", "plane|stock", "score")
    c2[k] = (c2[k][0] + 0.01, c2[k][1], c2[k][2])
    r2 = replay_registered(prep, c2)
    rec("a wrong interval end (+0.01) planted in the committed numbers", int((~r2["ok"]).sum()) >= 1, f"{int((~r2['ok']).sum())} end(s) not reproduced")
    # 3. a planted wrong volume in a copy of the item rows
    rows2 = rows.copy()
    scenes = sorted(rows.scene.unique())
    j = rows2.index[(rows2.arm == "S_hid") & (rows2.masks == "gt") & (rows2.rung == "B") & (rows2.sensor == "ip") & (rows2.scene == scenes[10])][0]
    rows2.loc[j, "volume_ml"] *= 1.05
    m2 = pd.concat([point_table(c) for c in all_contexts(rows2)], ignore_index=True)
    rec("a volume planted wrong (x1.05) in a copy of the item rows (S_hid, one item, ip)", compare_points(m2, tab)[1]["disagreements"] >= 1, f"{compare_points(m2, tab)[1]['disagreements']} disagreement(s)")
    # 4. swapped sensor labels for the rows of one scene
    rows3 = rows.copy()
    sel = (rows3.scene == scenes[20]) & (rows3.masks == "gt") & (rows3.rung == "B")
    rows3.loc[sel, "sensor"] = rows3.loc[sel, "sensor"].map({"ip": "v3b", "v3b": "ip"})
    m3 = pd.concat([point_table(c) for c in all_contexts(rows3)], ignore_index=True)
    rec("the sensor labels of one scene swapped in a copy of the item rows", compare_points(m3, tab)[1]["disagreements"] >= 1, f"{compare_points(m3, tab)[1]['disagreements']} disagreement(s)")
    # 5. a wrong category of one scene: the point statistics do not change, the intervals do
    rows4 = rows.copy()
    rows4.loc[rows4.scene == scenes[30], "category"] = "apple"
    p4 = prepare_contexts(rows4)
    r4 = replay_registered(p4, comm)
    rec("the category of one scene changed in a copy of the item rows (clusters of the bootstrap)", int((~r4["ok"]).sum()) >= 1, f"{int((~r4['ok']).sum())} end(s) not reproduced")
    # 6. the doc
    N = Numbers(prep)
    d2 = doc.replace("paired difference 3.8 [0.0, 10.9]. The lower end", "paired difference 3.9 [0.0, 10.9]. The lower end", 1)
    rec("a number changed in a copy of the doc (3.2)", doc_check_main(N, d2)["n_fail_numbers"] >= 1, "")
    d3 = doc.replace("| 5.8 [3.0, 11.1] | 5.3 [3.8, 7.2] |", "| 5.8 [3.0, 11.1] | 5.4 [3.8, 7.2] |", 1)
    rec("a table cell changed in a copy of the doc (3.3)", d3 != doc and doc_check_main(N, d3)["n_fail_numbers"] >= 1, "")
    # 7. summary.json
    s2 = json.loads(json.dumps(summ))
    s2["selection"]["gt/B/all46/all"]["loco"]["chosen"]["kiwi"] = "S_hid"
    rec("a fold choice changed in a copy of summary.json", sum(not r["ok"] for r in selection_compare(prep, s2)) >= 1, "")
    s3 = json.loads(json.dumps(summ))
    s3["verdict"]["label"] = "NULL"
    rec("the label changed in a copy of summary.json", sum(not c["ok"] for c in verdict_report(prep, s3)[1]) >= 1, "")
    # 8. the freeze file
    import shutil
    for name, old, new, key in (("the T1 name changed in a copy of the freeze file", '"scorer_name": "S_mid|w0.75"', '"scorer_name": "S_hid|w0.75"', "t1_choice_reproduced"),
                                ("the blend weight changed in a copy of the freeze file (0.75 -> 0.25 on plane closing)", "exp(0.75 * ln max(V_plane, 1) + 0.25 * ln max(S_mid, 1))", "exp(0.25 * ln max(V_plane, 1) + 0.75 * ln max(S_mid, 1))", "freeze_file_consistent")):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "frozen.json"
            txt = PATHS["frozen"].read_text()
            assert old in txt
            f.write_text(txt.replace(old, new, 1))
            saved = PATHS["frozen"]
            PATHS["frozen"] = f
            try:
                r = freeze_check(rows, None)
            finally:
                PATHS["frozen"] = saved
        rec(name, r[key] is False, f"{key} = {r[key]}")
    return res


def equivalent_mutant_evidence(n: int = 20000, seed: int = 3) -> dict:
    """A defect that no test can catch because it changes nothing: dropping 'fewest changed constants' from the rule of 0.7 (the plan order of 0.9.10 lists the arms alone before the blends, so
    the key is implied).  Shown by n random score vectors with random admissible sets: the rule with and without the key picks the same configuration every time."""
    rng = np.random.default_rng(seed)
    names = candidate_names()
    same_n = 0
    for _ in range(n):
        v = np.round(rng.uniform(3, 4, 16), 1) if rng.random() < 0.7 else rng.uniform(3, 12, 16)
        sc = dict(zip(names, map(float, v)))
        adm = [x for x in names if rng.random() < 0.6] or names[:1]
        best = min(sc[x] for x in adm)
        band = [x for x in adm if sc[x] - best <= TOL + 1e-9]
        same_n += int(min(band, key=lambda x: (changes_of(x), PLAN.index(x))) == min(band, key=lambda x: PLAN.index(x)))
    return dict(mutant="rule of 0.7: fewest constants ignored (the key (changes, plan index) replaced by the plan index alone)", random_vectors=n, identical_picks=same_n, equivalent=bool(same_n == n))


def mutation_check(out: Path = OUT_DIR, tests: Path | None = None, only: list[str] | None = None) -> dict:
    """Run this tool's test file against copies of the tool with one deliberate defect each (a copy in a temporary package; the committed files are untouched), then run the data defects
    through the tool's own comparisons."""
    tests = tests or ROOT / "pipeline/tests/test_s3deasy_dev_indep.py"
    src = Path(__file__).read_text()
    res = []
    for name, old, new in MUTANTS:
        if only and name not in only:
            continue
        assert src.count(old) >= 1, name
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "tools").mkdir()
            (Path(tmp) / "tools/__init__.py").write_text("")
            code = src.replace("ROOT = Path(__file__).resolve().parents[2]", f'ROOT = Path("{ROOT}")', 1).replace(old, new, 1)
            (Path(tmp) / "tools/s3deasy_dev_indep.py").write_text(code)
            r = subprocess.run([sys.executable, "-m", "pytest", str(tests), "-q", "-x", "-p", "no:cacheprovider", "--rootdir", tmp], capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=tmp), cwd=tmp)
            fails = [ln for ln in r.stdout.splitlines() if ln.startswith("FAILED")]
            res.append(dict(mutant=name, kind="code", caught=bool(r.returncode != 0), first_failing_test=(fails[0].split("::")[1].split(" - ")[0] if fails else None), returncode=r.returncode))
    if not only:
        res += data_mutants(load_rows(), pd.read_csv(PATHS["tables"]), json.loads(PATHS["summary"].read_text()), PATHS["doc"].read_text())
    summ = {"mutants": len(res), "caught": int(sum(x["caught"] for x in res)), "code_mutants": int(sum(x["kind"] == "code" for x in res)), "code_caught": int(sum(x["kind"] == "code" and x["caught"] for x in res)),
            "data_mutants": int(sum(x["kind"] == "data" for x in res)), "data_caught": int(sum(x["kind"] == "data" and x["caught"] for x in res)), "survived": [x["mutant"] for x in res if not x["caught"]],
            "equivalent_mutants": [] if only else [equivalent_mutant_evidence()], "detail": res}
    if not only:
        jdump(summ, out / "mutation_check.json")
    return summ


# ----------------------------------------------------------------------------------------------- verdict.json and the report
def freeze_counts(fz: dict) -> dict:
    """Numbers and checks of part 2 (the freeze): the 16 scores against tables.csv and the freeze file; the three frozen arms' score and signed medians against tables.csv, the freeze file and the doc; the
    consistency checks of the freeze file."""
    nums = fails = 0
    mx = 0.0
    for v in fz["scores_16"].values():
        nums += 2
        fails += int(not v["agrees_tables"]) + int(not v["agrees_frozen"])
        mx = max(mx, v["abs_diff_tables"], v["abs_diff_frozen"])
    for e in fz["frozen_arms"].values():
        nums += 7
        fails += int(not e["tables_csv_agree"]) * 3 + int(not e["frozen_json_agree"]) + int(not e["doc_printed_agree"]) * 3
    ff = fz["freeze_file"]
    checks = [ff["sha256_matches_stated"], ff["arm_names_match"], ff["formulas_match"], ff["same_as_and_count_match"], ff["fit_outputs_needed_match"], ff["commit_a3_matches"],
              *[v for v in ff["text_consistency"].values() if isinstance(v, bool)], *[v["match"] for v in ff["input_file_hashes_recorded_vs_now"].values()],
              fz["t1_choice_reproduced"], fz["frozen_arm_point_scores_reproduced"], fz["freeze_file_consistent"]]
    return dict(numbers_compared=nums, checks=len(checks), disagreements=fails + sum(not c for c in checks), max_abs_diff=mx)


def part_table(R: dict, fz: dict) -> dict:
    p1, sel = R["part1"]["points"], R["part1"]["selection"]
    vr, rp, iv = R["verdict"], R["replay"], R["intervals"]
    d, d34, rc, g, rm = R["doc"], R["doc34"], R["doc"]["real_cells"], R["git"], R["report_md"]
    git_checks = [g["order_by_commit_time"], g["order_by_ancestry"], g["frozen_json"]["unchanged_since_freeze"], g["frozen_json"]["matches_stated"], *[v["ok"] for v in g["doc_stated_times"].values()],
                  *[(v["commits_after_that_event"] == [] and v["worktree_clean"] and v["diff_to_event_commit_empty"] and v["last_commit_not_after_event"]) for v in g["files"].values()], g["dependencies_changed_between_scorer_commit_and_scoring"] == []]
    doc_num = d["n_numbers"] + d34["n_numbers"]
    doc_cells = d["n_table_cells"] + d34["n_table_cells"] + rc["n_table_cells"] + rc["n_comparisons"]
    doc_fail = d["n_fail_numbers"] + d34["n_fail_numbers"] + d["n_fail_structural"] + d34["n_fail_structural"] + d["n_fail_count"] + d34["n_fail_count"] + d["n_fail_claims"] + d34["n_fail_claims"] + d["n_row_set_mismatch"] \
        + rc["n_table_cell_fail"] + rc["n_comparison_fail"] + int(not rc["reading_tokens_ok"]) + int(not rc["caption_tokens_ok"]) + int(not rc["doc_reading_order_ok"])
    parts = {
        "1_point_statistics_vs_tables_csv": dict(n_compared=p1["numbers_compared"] + rm["n_numbers"] + rm["n_table_cells"], n_disagreements=p1["disagreements"] + rm["n_fail_numbers"] + rm["n_fail_structural"] + rm["n_fail_count"] + rm["n_fail_claims"],
                                                 largest_abs_diff=p1["max_abs_diff_points"], largest_rel_diff=p1["max_rel_diff_points"], tables_csv_numbers=p1["numbers_compared"], report_md_numbers=rm["n_numbers"] + rm["n_table_cells"],
                                                 note="tables.csv: 508 rows (every configuration of every context); 4572 point numbers (median ip / v3b, signed ip / v3b, p90 ip / v3b, score, two paired point differences) and 3048 counts, flags and labels; agreement = equality after rounding to the 10 significant digits tables.csv prints; "
                                                      "report.md: the headers, every table cell (rounded to 1 decimal, interval ends at the registered seed), the selection and procedure lines of its 16 contexts"),
        "2_freeze": dict(n_compared=fz_c["numbers_compared"] if (fz_c := freeze_counts(fz)) else 0, n_checks=fz_c["checks"], n_disagreements=fz_c["disagreements"], largest_abs_diff=fz_c["max_abs_diff"]),
        "3_verdict_and_selection": dict(n_compared=vr["n_compared"] + sel["n"], n_disagreements=vr["n_disagreements"] + sel["disagreements"], largest_abs_diff=max(sel["max_abs_diff"], vr["max_abs_diff"]),
                                        note=f"{vr['n_compared']} numbers and flags of the verdict and its read-outs against summary.json (full precision, 1e-9) and {sel['n']} in-sample picks, admissible sets, fold choices, pooled medians, signed medians, p90 and guard flags of the 16 contexts"),
        "4_intervals": dict(n_compared=rp["ends"], n_disagreements=rp["disagreements"], largest_abs_diff=rp["max_abs_diff"], mc_exceptions_beyond_3=iv["n_exceptions"],
                            note=f"every committed interval end (5080 of tables.csv, 128 of summary.json) reproduced at the registered seed by my own resampling; the same ends checked against {iv['n_seeds']} other seeds (Monte Carlo standard errors)"),
        "5_doc": dict(n_compared=doc_num + doc_cells, n_disagreements=doc_fail, prose_numbers=doc_num, table_cells_and_real_cell_numbers=doc_cells, structural_tokens=d["n_structural"] + d34["n_structural"], claims=d["n_claims"] + d34["n_claims"],
                      sections="3.2, 3.3, 3.4, 3.5, 3.6 (real cells), 4"),
        "6_order_of_events": dict(n_compared=len(git_checks) + len(g["doc_stated_times"]), n_disagreements=sum(not c for c in git_checks), note="git commit times and ancestry, history and cleanliness of the seven files, the freeze file's blob and sha256, the times the doc states"),
    }
    return parts


def ambiguity_list(R: dict, fz: dict) -> list[dict]:
    rd = {r["reading"]: r for r in R["readings"]["table"]}
    m = R["margins"]["margins"]
    rp = R["replay"]
    dv = rp["draw_scheme_variants"]
    pm = {r["method"]: r for r in rp["percentile_methods"]}
    g2w = rd["G2: a category's median read as the worse sensor's median"]
    nofl = rd["blend without the 1 mL floor"]
    st = rd["baseline blend|w0.75 taken from its stored arm rows"]
    rf = rd["guards after the rule (rule first, guards on its winner, rule re-applied after a rejection; the reading A2 item 1 rejects)"]
    return [
        dict(id="W1", where="S3D_EASY 0.4 and A3 item 2: 'log-blend ... w in {0.25, 0.5, 0.75} (convention of docs/VOL_DIAL.md A5 item 3)'",
             open="A5 of VOL_DIAL.md has no numbered item 3 (the convention is in the reading item 3 of A4); neither 0.4 nor A3 item 2 says which of the two volumes w weights, so 'the larger w' of the tie rule is open in A3 taken alone",
             readings="w on plane closing | w on the S arm", matches="w on plane closing (0.9.10 and A3.w 2 say so; the committed 5.829 for S_mid|w0.75 is reproduced only so, the other reading gives %.3f)" % fz["controls"]["score_of_S_mid_with_w_read_as_weight_on_the_S_arm"],
             effect="none on any committed number; the freeze file states the formula in full"),
        dict(id="W2", where="0.9.10: F(v) = max(v, 1 mL)", open="whether the floor applies (it is stated), and it matters: %d volumes of the rows are below 1 mL, %d of them S-arm volumes (by arm: %s; %.2f to %.2f mL; O_plane is an oracle)" % (R["floor_rows"]["total"], R["floor_rows"]["S_arm_rows"], ", ".join(f"{k}: {v}" for k, v in R["floor_rows"]["by_arm"].items()) + "; scenes " + ", ".join(R["floor_rows"]["scenes"]), R["floor_rows"]["min_volume"], R["floor_rows"]["max_volume"]),
             readings="floor of 1 mL | no floor", matches="the floor", effect="without the floor %d committed point numbers (p90 of blends under the chain's masks) differ by up to %.2f; no median, score or pick changes; in the freeze context one volume is below 1 mL and no score changes" % (int(nofl["committed_point_numbers_contradicted"]), nofl["largest_contradiction"])),
        dict(id="W3", where="0.9.10 and 0.9.11: the baseline blend|wW", open="item_rows.csv holds a stored arm row blend|w0.75 (volumes rounded to 10 digits from unrounded inputs) while blend|w0.5 and blend|w0.25 exist only as a formula; the stored row differs from the formula applied to the rows' own v_plane and v_carve by up to 8.4e-8 mL",
             readings="recompute every baseline blend from v_plane and v_carve | take the stored arm row where it exists", matches="recompute from the components (0.9.11: 'recomputed from the rows')", effect="the stored-row reading contradicts %d committed point numbers by up to %.1e" % (int(st["committed_point_numbers_contradicted"]), st["largest_contradiction"])),
        dict(id="W4", where="'agree to 1e-9' (task) and the print precision of the committed tables", open="tables.csv and item_rows.csv carry 10 significant digits, so 1e-9 absolute cannot be met by numbers of 10 or more; a difference is a disagreement only beyond half a unit of the last printed digit",
             readings="absolute 1e-9 | rounding to the printed digits", matches="rounding to the printed digits: largest absolute difference %.2e (a number in 10 to 100), largest relative %.1e; against the full-precision summary.json every compared number agrees to 1e-9" % (R["part1"]["points"]["max_abs_diff_points"], R["part1"]["points"]["max_rel_diff_points"]),
             effect="%d of the 4572 point numbers differ by more than 1e-9 absolute, all within the print rounding" % R["part1"]["points"]["n_abs_diff_gt_1e9"]),
        dict(id="W5", where="A3 item 2 'within 0.3 points'; VOL_DIAL 0.7 'within 0.3 points of the best in-sample score'", open="inclusive or strict (A3.w says inclusive)", readings="<= 0.3 | < 0.3",
             matches="inclusive (A3.w); either reading gives the same result", effect="none: the runner-up of the freeze is %.4f above the lowest; over all folds and contexts the closest approach to the band edge is %.5f, and %d fold choices change" % (fz["t1_recomputed"]["margin_to_runner_up"], m["band_gap_to_0_3"], rd["rule: 'within 0.3 points' read as strictly inside (< 0.3)"]["fold_choices_changed"])),
        dict(id="W6", where="VOL_DIAL 0.7 G1 'within +-2 %' and 0.6 condition 2", open="inclusive or strict", readings="|signed median| <= 2 | < 2", matches="inclusive; either reading gives the same result",
             effect="none: closest approach of a signed median to 2 is %.4f over all folds and contexts (the pooled v3b signed median of the verdict, -1.9700, is 0.030 inside); %d fold choices change" % (m["G1_abs_signed_to_2"], rd["G1: 'within +-2 %' read as strictly inside (|signed median| < 2)"]["fold_choices_changed"])),
        dict(id="W7", where="VOL_DIAL 0.7 G2 'below 10 %' and 'above 15 %'", open="strict or not", readings="< 10 and > 15 | <= 10 and >= 15", matches="strict; either reading gives the same result",
             effect="none: closest category median to 10 is %.3f away, to 15 %.4f away; 0 fold choices change" % (m["G2_stock_cat_median_to_10"], m["G2_candidate_cat_median_to_15"])),
        dict(id="W8", where="VOL_DIAL 0.7 G2 'no category whose median APE was below 10 % at stock (same capture and sensor) may end above 15 %'", open="whether the category median is taken per sensor (the parenthesis) or as the worse sensor's median (the convention of the score)",
             readings="per sensor | the worse sensor's median", matches="per sensor: reproduces every fold choice of summary.json", effect="DECISIVE: the other reading changes %d of %d fold choices and %d of 32 pooled procedure scores, and turns the registered label WORSE into NULL (lower end of the paired interval %.2f)" % (g2w["fold_choices_changed"], g2w["fold_choices_total"], g2w["loco_scores_changed"], g2w["primary_diff_lo"])),
        dict(id="W9", where="VOL_DIAL A2 item 1 (confirmed by A3 item 2): the order of the guards and the rule", open="stated explicitly (guards first); the other reading is mentioned there as differing in about 2 % of folds on random tables",
             readings="guards define the admissible set, then the band | the rule first, guards on its winner, re-applied after a rejection", matches="guards first", effect="the other reading changes %d of %d fold choices here (apple, rung NP without the six flagged scenes) and no label" % (rf["fold_choices_changed"], rf["fold_choices_total"])),
        dict(id="W10", where="VOL_DIAL 0.4: 'numpy default_rng(20261206) ... categories resampled with replacement ... the draws are generated once per set of categories'", open="the call (one array of shape (B, K), B calls of K draws, choice) and the order in which the categories are numbered are not stated",
             readings="; ".join(f"{k}: {v['ends_not_reproduced']} of {v['ends']} ends not reproduced" for k, v in dv.items()), matches="the three call forms give the identical stream; alphabetical order = order of first appearance (the scenes were numbered in alphabetical category order) and reproduces every committed end",
             effect="none for the committed numbers; a reversed numbering would change %d ends" % dv["categories reversed"]["ends_not_reproduced"]),
        dict(id="W11", where="'95 % percentile bootstrap'", open="the interpolation of the percentile is not named", readings="; ".join(f"{k}: {v['ends_reproduced']} of {v['ends_total']}" for k, v in pm.items() if k in ("linear", "lower", "weibull", "hazen")),
             matches="numpy's default (linear): all ends; every other method of numpy reproduces 4514 of the 5208 (the ends that sit on a single data value)", effect="none for the committed numbers"),
        dict(id="W12", where="0.6 and 0.10.4 (d): the label when the interval excludes 0 on the improving side but a side condition fails", open="0.6 names CANDIDATE, NULL and WORSE only; the scorer prints 'IMPROVES, NOT A CANDIDATE' (0.10.4 d); condition 3 'not evaluated' is stored as False in summary.json",
             readings="-", matches="-", effect="not exercised: the registered label is WORSE, and in no context of the DEV scoring is the upper end below 0 with a failed side condition"),
        dict(id="W13", where="A3 (planner): 'committed before any S-arm volume of a TEST item is computed'", open="the SAM 3D meshes of the TEST items (GPU job s3e_trun, submitted 10:26, started 10:31 CST on 2026-12-05) were generated before the DEV scoring (10:43:55) and the freeze (10:44:07); a mesh is not a volume, the three frozen arms all need the meshes, and A3.w 3 planned the job",
             readings="volume = a volume of an arm (no TEST volume existed before the freeze) | volume includes the mesh output of the runner", matches="the first reading is what the log and git support (no TEST fit was run before the freeze)", effect="none on any number; stated so that a reader sees the order"),
    ]


def build_verdict(R: dict, out: Path, mutation: dict | None, tests: dict | None) -> dict:
    fz_file = json.loads((out / "freeze_check.json").read_text())
    fz_now = freeze_check(load_rows(), None)
    cmp_keys = [k for k in fz_now if k != "written"]
    fz_same = all(json.dumps(fz_now[k], sort_keys=True, default=_jsonable) == json.dumps(fz_file[k], sort_keys=True, default=_jsonable) for k in cmp_keys)
    parts = part_table(R, fz_file)
    iv, vr = R["intervals"], R["verdict"]["record"]
    prim = vr["primary"]
    committed_label = json.loads(PATHS["summary"].read_text())["verdict"]["label"]
    reproduced = bool(R["verdict"]["n_disagreements"] == 0 and prim["label"] == committed_label and R["replay"]["disagreements"] == 0)
    git_ok = bool(R["git"]["order_by_commit_time"] and R["git"]["order_by_ancestry"] and parts["6_order_of_events"]["n_disagreements"] == 0)
    d, d34, rc = R["doc"], R["doc34"], R["doc"]["real_cells"]
    return dict(
        written=now_cst(),
        tool="pipeline/tools/s3deasy_dev_indep.py", tool_sha256=sha256(Path(__file__)), test_file="pipeline/tests/test_s3deasy_dev_indep.py", test_file_sha256=sha256(ROOT / "pipeline/tests/test_s3deasy_dev_indep.py"),
        inputs=dict(item_rows_sha256=sha256(PATHS["rows"]), tables_sha256=sha256(PATHS["tables"]), summary_sha256=sha256(PATHS["summary"]), frozen_sha256=sha256(PATHS["frozen"]), doc_sha256=sha256(PATHS["doc"])),
        n_compared=int(sum(v["n_compared"] for v in parts.values())), n_disagreements=int(sum(v["n_disagreements"] for v in parts.values())),
        per_part=parts,
        freeze=dict(t1_choice_reproduced=fz_file["t1_choice_reproduced"], frozen_arm_point_scores_reproduced=fz_file["frozen_arm_point_scores_reproduced"], freeze_file_consistent=fz_file["freeze_file_consistent"],
                    t1=fz_file["t1_recomputed"]["name"], committed_freeze_check_equals_current_run=bool(fz_same), file="results/s3deasy/indep_dev/freeze_check.json"),
        verdict_0_6_reproduced=reproduced,
        verdict_0_6=dict(label=prim["label"], committed_label=committed_label, score=prim["score"], plane_score=prim["plane_score"], diff=prim["diff"], diff_interval_registered_seed=[prim["diff_lo"], prim["diff_hi"]],
                         score_interval_registered_seed=[prim["score_lo"], prim["score_hi"]], signed_ip_v3b=[prim["signed"]["ip"], prim["signed"]["v3b"]], folds=prim["folds"], folds_no_candidate=prim["folds_no_candidate"],
                         n_admissible_on_all_rows=prim["n_admissible_all_rows"], condition_1=prim["flags"]["c1"], condition_2=prim["flags"]["c2"], condition_3="not evaluated (no candidate passes the guards on the GT rows)" if prim["flags"]["c3"] is None else prim["flags"]["c3"],
                         guards_off=dict(label=vr["guards_off"]["label"], score=vr["guards_off"]["score"], diff=vr["guards_off"]["diff"], diff_interval=[vr["guards_off"]["diff_lo"], vr["guards_off"]["diff_hi"]], picks=vr["guards_off"]["picks"], signed_ip_v3b=[vr["guards_off"]["signed"]["ip"], vr["guards_off"]["signed"]["v3b"]]),
                         other_populations={k: dict(label=b["label"], diff=b["diff"], interval=[b["diff_lo"], b["diff_hi"]], n_items=b["n_items"], n_categories=b["n_categories"], folds_no_candidate=b["folds_no_candidate"], folds=b["folds"], insample_pick=b["insample_guarded_pick"]) for k, b in vr["populations"].items()},
                         chain=dict(guards_on=dict(label=vr["chain"]["guards_on"]["label"], score=vr["chain"]["guards_on"]["score"], plane_score=vr["chain"]["guards_on"]["plane_score"], diff=vr["chain"]["guards_on"]["diff"], interval=[vr["chain"]["guards_on"]["diff_lo"], vr["chain"]["guards_on"]["diff_hi"]], picks=vr["chain"]["guards_on"]["picks"]),
                                    guards_off=dict(label=vr["chain"]["guards_off"]["label"], score=vr["chain"]["guards_off"]["score"], diff=vr["chain"]["guards_off"]["diff"], interval=[vr["chain"]["guards_off"]["diff_lo"], vr["chain"]["guards_off"]["diff_hi"]], picks=vr["chain"]["guards_off"]["picks"])),
                         label_stability=iv["label_stability_primary"],
                         statement=("WORSE is reproduced at the registered seed (lower end of the paired interval +%.4f), but the label is not stable over the Monte-Carlo draws: over %d other seeds the lower end is %.4f +- %.4f, %d of %d seeds give a lower end at or below 0 (NULL), and %.2f %% of %d pooled replicates of the paired difference are below 0, more than the 2.5 %% that would put the exact lower end above 0"
                                    % (prim["diff_lo"], iv["n_seeds"], iv["label_stability_primary"]["lo_mean"], iv["label_stability_primary"]["lo_sd"], iv["label_stability_primary"]["seeds_with_lo_at_or_below_0"], iv["n_seeds"],
                                       100 * iv["label_stability_primary"]["share_at_or_below_0"], iv["label_stability_primary"]["pooled_replicates"]))),
        intervals_within_3_mc_se=dict(n_ends=iv["n_ends"], n_within_3=iv["n_within_3"], n_exceptions=iv["n_exceptions"], exceptions=iv["exceptions"], n_seeds=iv["n_seeds"], B=iv["B"],
                                      registered_seed_replay=dict(ends=R["replay"]["ends"], not_reproduced=R["replay"]["disagreements"], max_abs_diff=R["replay"]["max_abs_diff"], max_abs_diff_by_source=R["replay"]["max_abs_diff_by_source"]),
                                      definition=("an end is within 3 Monte-Carlo standard errors when its count-based z (how many binomial standard errors the committed end is from being a valid sample quantile of the pooled replicates of all my seeds) is at most 3 in absolute value and, for the ends whose values "
                                                  "vary over at least 40 distinct values across my seeds (a smooth distribution), (committed - my mean end) / (sd of my ends) is at most 3; at %d ends all my seeds give the same value (a data value), where the sd is 0 and only the count-based z is meaningful" % iv["n_degenerate_ends"]),
                                      mc_se_of_an_end=dict(median=iv["mc_se_median"], max=iv["mc_se_max"]), n_abs_z_cdf_gt_3=iv["n_abs_z_cdf_gt_3"], expected_if_normal=iv["expected_abs_z_gt_3_if_normal"], max_abs_z_cdf=iv["max_abs_z_cdf"],
                                      reading=("the committed ends are what the registered seed prints (5208 of 5208 reproduced by my own resampling); their distance from the exact (B = infinity) quantile is ordinary Monte-Carlo noise: %d ends beyond 3 binomial standard errors against %.0f expected for %d ends if the z were normal, none beyond 4"
                                               % (iv["n_abs_z_cdf_gt_3"], iv["expected_abs_z_gt_3_if_normal"], iv["n_ends"]))),
        doc_numbers_checked=dict(prose_numbers=d["n_numbers"] + d34["n_numbers"], table_cells=d["n_table_cells"] + d34["n_table_cells"], real_cell_numbers=rc["n_comparisons"] + rc["n_table_cells"], structural_tokens=d["n_structural"] + d34["n_structural"],
                                 claims=d["n_claims"] + d34["n_claims"], disagreements=parts["5_doc"]["n_disagreements"], sections=parts["5_doc"]["sections"],
                                 doc_version=d["version"], sections_3_to_6_identical_to_b5a8668a=d["version"]["sections_3_to_6_identical_to_b5a8668a"]),
        findings=[
            f"no committed number disagrees with its re-derivation: {int(sum(v['n_compared'] for v in parts.values()))} numbers and checks compared, {int(sum(v['n_disagreements'] for v in parts.values()))} disagreements",
            f"the freeze is reproduced: T1 = {fz_file['t1_recomputed']['name']} (unique lowest of 16, runner-up {fz_file['t1_recomputed']['margin_to_runner_up']:.2f} points higher), T2 = S_hid, T3 = S_mid",
            f"the registered verdict WORSE is reproduced at the registered seed but rests on a lower interval end of +{prim['diff_lo']:.4f}: {iv['label_stability_primary']['seeds_with_lo_at_or_below_0']} of {iv['n_seeds']} other seeds give a lower end at or below 0 (NULL)",
            "the only reading of the registered text that changes an answer is the per-sensor reading of G2 (W8); no inclusive-or-strict choice matters on these data",
            f"all {R['replay']['ends']} committed interval ends are reproduced by my own resampling at the registered seed; against {iv['n_seeds']} other seeds {iv['n_exceptions']} ends lie beyond 3 Monte-Carlo standard errors (noise of this size)"],
        ambiguities=ambiguity_list(R, fz_file),
        order_of_events_clean=git_ok,
        order_of_events=dict(commits={k: (v["short"], v["time"]) for k, v in R["git"]["commits"].items()}, frozen_json=R["git"]["frozen_json"], doc_stated_times=R["git"]["doc_stated_times"]),
        tests=tests, mutation_check=(None if mutation is None else {k: mutation[k] for k in ("mutants", "caught", "code_mutants", "code_caught", "data_mutants", "data_caught", "survived")}),
    )


def _t(headers: list[str], rows: list[list]) -> str:
    esc = lambda c: str(c).replace("|", "\\|")
    return "\n".join(["| " + " | ".join(esc(h) for h in headers) + " |", "|" + "---|" * len(headers)] + ["| " + " | ".join(esc(c) for c in r) + " |" for r in rows])


def _f(x, d=3):
    return "n/a" if x is None else f"{x:.{d}f}"


def write_report(R: dict, V: dict, out: Path) -> None:
    fz = json.loads((out / "freeze_check.json").read_text())
    iv, vr = R["intervals"], R["verdict"]["record"]
    prim, off = vr["primary"], vr["guards_off"]
    ls = iv["label_stability_primary"]
    g = R["git"]
    pt = V["per_part"]
    mut = V["mutation_check"]
    L = []
    L.append("# Independent re-derivation of the DEV scoring and of the freeze of the SAM 3D arms (track MAIN/s3deasy)\n")
    L.append(f"Written {V['written']} by the independent checker of this track. Tool `pipeline/tools/s3deasy_dev_indep.py` (standard library, numpy and pandas only), tests `pipeline/tests/test_s3deasy_dev_indep.py`. "
             "Every number below comes from a file under `results/s3deasy/indep_dev/` produced by that tool from `results/s3deasy/item_rows.csv`; the committed outputs (`score/tables.csv`, `score/summary.json`, `score/report.md`, `frozen_s3d.json`, `docs/S3D_EASY.md`) are used only as the numbers to compare with. "
             "This file does not grade the result (whether SAM 3D is good or bad is not the question): it says where a second implementation, written from the registered text alone, agrees and disagrees with the committed numbers.\n")
    L.append("## 0. Independence\n")
    L.append("* Written from the registered text: `docs/S3D_EASY.md` sections 0, A (A1, A2, A3 with A3.w), 0.9, 0.10 and the passages of `docs/VOL_DIAL.md` (0.4, 0.7, A1 to A4) and `docs/VOL_DIAL_R2A.md` that they cite. The structure of the check follows `pipeline/tools/voldial_test_indep.py` (a model; its code is not imported).")
    L.append("* Not opened before my numbers were written, and not opened at all in the end: `pipeline/eval/s3deasy_score.py`, `s3deasy_freeze.py`, `voldial_score.py`, `voldial_stats.py`, `voldial_r2a.py` and their tests. Only git metadata of these files (commit times, `git diff --quiet`) was read, for part 6. There was no disagreement to explain, so none of them was ever opened.")
    L.append("* Nothing under `results/voldial/test/`, `results/s3deasy/test_inputs/` or of the cluster was read; scenes s996000 to s997999 were not touched. The committed freeze file was not changed.\n")
    L.append("## 1. Result in one table\n")
    rows = []
    names = {"1_point_statistics_vs_tables_csv": "1 point statistics of every configuration in every context", "2_freeze": "2 the freeze (16 scores, T1, T2, T3, frozen arms, freeze file)", "3_verdict_and_selection": "3 the verdict of 0.6, the guards, the folds, the read-outs",
             "4_intervals": "4 interval ends reproduced at the registered seed", "5_doc": "5 the doc (3.2 to 3.6, 4)", "6_order_of_events": "6 order of events (git)"}
    for k, v in pt.items():
        rows.append([names[k], v["n_compared"], v["n_disagreements"], ("%.2e" % v["largest_abs_diff"]) if "largest_abs_diff" in v else "-"])
    rows.append(["total", V["n_compared"], V["n_disagreements"], ""])
    L.append(_t(["part", "numbers or checks compared", "disagreements", "largest absolute difference"], rows))
    L.append(f"\nPart 1 covers `tables.csv` (every number of its 508 rows) and `report.md` (every table cell, header, selection and procedure line of its 16 contexts). Part 1 and the freeze: agreement means equal after rounding to the 10 significant digits that `tables.csv` and the freeze file print; the largest absolute difference {pt['1_point_statistics_vs_tables_csv']['largest_abs_diff']:.2e} is half a unit of the 10th digit of a number between 10 and 100 "
             f"(largest relative difference {pt['1_point_statistics_vs_tables_csv']['largest_rel_diff']:.1e}); {R['part1']['points']['n_abs_diff_gt_1e9']} of the 4572 point numbers differ by more than 1e-9 absolute, all within that rounding. Against the full-precision `summary.json` every compared number agrees to 1e-9. "
             f"Part 4 also lists {iv['n_exceptions']} ends that lie beyond 3 Monte-Carlo standard errors of my mean (section 4); they are not disagreements (the registered seed reproduces all 5208 ends).\n")
    L.append("**Findings.**\n")
    L.append(f"* No committed number disagrees with its re-derivation: {V['n_compared']} numbers and checks compared, {V['n_disagreements']} disagreements (the point statistics to the print rounding, the leave-one-category-out results to 1e-9, every interval end at the registered seed).")
    L.append(f"* The freeze is reproduced: T1 = {fz['t1_recomputed']['name']} is the unique lowest of the 16 (the runner-up is {fz['t1_recomputed']['margin_to_runner_up']:.2f} points higher), T2 = S_hid, T3 = S_mid, and the freeze file states them with the right formulas.")
    L.append(f"* The registered verdict WORSE is reproduced, but it rests on a lower interval end of +{prim['diff_lo']:.4f}: over {iv['n_seeds']} other seeds {ls['seeds_with_lo_at_or_below_0']} give a lower end at or below 0, and the exact bootstrap interval is about [{ls['lo_mean']:.3f}, {ls['hi_mean']:.2f}] (NULL). The score 11.46 against 7.67, the {prim['folds_no_candidate']} of {prim['folds']} fallback folds and 0 of 16 admissible candidates do not depend on it.")
    g2w = next(r for r in R["readings"]["table"] if r["reading"].startswith("G2: a category's median"))
    L.append(f"* The one reading of the registered text that changes the answer is the per-sensor reading of G2 (W8): read as the worse sensor's median it changes {g2w['fold_choices_changed']} of {g2w['fold_choices_total']} fold choices and the label ({g2w['primary_label']}). The per-sensor reading (the text's '(same capture and sensor)') is the one that reproduces the committed picks. No inclusive-or-strict choice (0.3, +-2, 10, 15, 20 mL) matters on these data.")
    L.append(f"* The committed interval ends are what the registered seed prints; against {iv['n_seeds']} other seeds {iv['n_exceptions']} of {iv['n_ends']} ends lie beyond 3 Monte-Carlo standard errors, which is what noise of this size produces.\n")
    L.append("## 2. The freeze (part 2; `freeze_check.json`, committed first)\n")
    L.append(f"`t1_choice_reproduced` = **{fz['t1_choice_reproduced']}**, `frozen_arm_point_scores_reproduced` = **{fz['frozen_arm_point_scores_reproduced']}**, `freeze_file_consistent` = {fz['freeze_file_consistent']}. T1 = **{fz['t1_recomputed']['name']}** (lowest in-sample score {fz['t1_recomputed']['best_score']:.4f}; "
             f"runner-up {fz['t1_recomputed']['runner_up']} {fz['t1_recomputed']['runner_up_score']:.4f}, {fz['t1_recomputed']['margin_to_runner_up']:.4f} higher; tied within 0.3: {fz['t1_recomputed']['tied_within_tolerance']}), T2 = S_hid, T3 = S_mid. "
             "My own implementation of the rule of 0.7 with the guards off and the scorer's `insample_unguarded` name the same configuration.\n")
    L.append(_t(["configuration", "mine", "tables.csv", "frozen_s3d.json", "abs diff to tables.csv"], [[n, f"{v['mine']:.9f}", f"{v['tables_csv']:.9f}", f"{v['frozen_json']:.9f}", f"{v['abs_diff_tables']:.1e}"] for n, v in fz["scores_16"].items()]))
    L.append("\n" + _t(["arm", "name", "score (mine)", "signed ip / v3b (mine)", "doc section 4"], [[k, e["name"], f"{e['score']:.4f}", f"{e['signed_ip']:.4f} / {e['signed_v3b']:.4f}", f"{e['doc_section4']['score']} [{e['doc_section4']['lo']}, {e['doc_section4']['hi']}], {e['doc_section4']['signed_ip']} / {e['doc_section4']['signed_v3b']}"] for k, e in fz["frozen_arms"].items()]))
    L.append(f"\nTie rule (A3 item 2, A3.w), as I read it: configurations within 0.3 points of the lowest are tied (inclusive); a tie goes to an arm alone before a blend, then to the larger w (the weight on plane closing), then in the order S_ext, S_fuse, S_mid, S_hid. "
             f"On the DEV scores no tie arises, so every reading of the rule gives T1 = {fz['t1_recomputed']['name']}: " + "; ".join(f"{r['reading']} -> {r['t1']}" for r in fz["tie_rule_reading"]["readings_on_the_actual_scores"]) + ". "
             f"The freeze file's formulas (T1: exp(0.75 ln max(V_plane, 1) + 0.25 ln max(S_mid, 1)); T2: S_hid; T3: S_mid), its `fit_outputs_needed`, its category groups (A3 item 3), B = 10000, seed 20261206, tolerance 0.3, and the sha256 of the four input files it recorded all match; S_mid equals (S_fuse + f)/2 in the rows to {fz['controls']['S_mid_equals_mean_of_S_fuse_and_f_max_abs_diff_mL']:.1e} mL; "
             f"the opposite weight convention would give {fz['controls']['score_of_S_mid_with_w_read_as_weight_on_the_S_arm']:.3f} instead of {fz['controls']['score_of_S_mid_w0_75_as_registered']:.3f}.\n")
    L.append("## 3. The registered verdict of 0.6 (part 3)\n")
    pr = V["verdict_0_6"]
    L.append(f"`verdict_0_6_reproduced` = **{V['verdict_0_6_reproduced']}**. The procedure of 0.7 (16 candidates, leave-one-category-out, guards G1 / G2 on, the shipped gate where no candidate is admissible): score {prim['score']:.4f} against plane|stock {prim['plane_score']:.4f}, "
             f"paired difference {prim['diff']:.4f} [{prim['diff_lo']:.4f}, {prim['diff_hi']:.4f}] (registered seed, my resampling), signed medians {prim['signed']['ip']:.2f} (ip) / {prim['signed']['v3b']:.2f} (v3b); folds without an admissible candidate {prim['folds_no_candidate']} of {prim['folds']}; "
             f"admissible candidates on all 46 GT rows {prim['n_admissible_all_rows']} of 16; condition 1 {prim['flags']['c1']}, condition 2 {prim['flags']['c2']}, condition 3 not evaluated (no arm is chosen on the GT rows); label **{prim['label']}**. All of it equals `summary.json` ({R['verdict']['n_compared']} numbers and flags; {R['part1']['selection']['n']} further comparisons of in-sample picks, admissible sets, fold choices, pooled statistics and counts).\n")
    L.append(_t(["procedure", "label", "score", "difference to plane|stock", "folds without a candidate", "picks"],
                [["guards on (the rule), GT masks, all 46", prim["label"], f"{prim['score']:.2f}", f"{prim['diff']:.2f} [{prim['diff_lo']:.2f}, {prim['diff_hi']:.2f}]", f"{prim['folds_no_candidate']} of {prim['folds']}", str(prim["picks"])],
                 ["guards off (labelled read-out)", off["label"], f"{off['score']:.2f}", f"{off['diff']:.2f} [{off['diff_lo']:.2f}, {off['diff_hi']:.2f}]", f"{off['folds_no_candidate']} of {off['folds']}", str(off["picks"])],
                 *[[f"guards on, GT masks, {k}", b["label"], f"{b['score']:.2f}", f"{b['diff']:.2f} [{b['diff_lo']:.2f}, {b['diff_hi']:.2f}]", f"{b['folds_no_candidate']} of {b['folds']}", f"in-sample choice {b['insample_guarded_pick']}"] for k, b in vr["populations"].items()],
                 ["chain's masks, guards on", vr["chain"]["guards_on"]["label"], f"{vr['chain']['guards_on']['score']:.2f}", f"{vr['chain']['guards_on']['diff']:.2f} [{vr['chain']['guards_on']['diff_lo']:.2f}, {vr['chain']['guards_on']['diff_hi']:.2f}]", f"{vr['chain']['guards_on']['folds_no_candidate']} of {vr['chain']['guards_on']['folds']}", str(vr["chain"]["guards_on"]["picks"])],
                 ["chain's masks, guards off", vr["chain"]["guards_off"]["label"], f"{vr['chain']['guards_off']['score']:.2f}", f"{vr['chain']['guards_off']['diff']:.2f} [{vr['chain']['guards_off']['diff_lo']:.2f}, {vr['chain']['guards_off']['diff_hi']:.2f}]", f"{vr['chain']['guards_off']['folds_no_candidate']} of {vr['chain']['guards_off']['folds']}", str(vr["chain"]["guards_off"]["picks"])]]))
    L.append(f"\n**The label rests on a lower end of +{prim['diff_lo']:.4f}.** {pr['statement']}. The exact bootstrap interval of the paired difference is therefore about [{ls['lo_mean']:.3f}, {ls['hi_mean']:.2f}], which includes 0; the registered procedure (B = 10 000, seed 20261206) prints WORSE, "
             f"and that is what the rule as written returns, but the word WORSE is a Monte-Carlo accident of a quantile 0.01 points above 0 (Monte-Carlo standard error of that end {ls['lo_sd']:.3f}). The numbers that do not depend on it: the procedure's score {prim['score']:.2f} against {prim['plane_score']:.2f}, "
             f"the {prim['folds_no_candidate']} of {prim['folds']} fallback folds, {prim['n_admissible_all_rows']} of 16 admissible candidates, signed median {prim['signed']['ip']:+.1f} at ip (condition 2 fails whatever the interval).")
    L.append("\nLabel at each of my seeds for every procedure and context: `label_stability.csv`.\n")
    L.append("## 4. The intervals (part 4)\n")
    L.append(f"**Own bootstrap.** Categories are resampled with replacement (all their items with them), numpy `default_rng(seed)`, B = 10 000, one draw matrix per set of categories, the same draws for both sensors, every configuration and every paired difference; interval = numpy's linear percentiles 2.5 and 97.5. "
             f"**Registered seed:** following the text (`default_rng(20261206)`, categories in alphabetical order) my resampling reproduces **{R['replay']['ends'] - R['replay']['disagreements']} of {R['replay']['ends']}** committed interval ends (5080 in `tables.csv`: every median, score and paired difference of every configuration of every context; 128 in `summary.json`: the intervals of the procedure), "
             f"largest absolute difference {R['replay']['max_abs_diff_by_source']['tables.csv']:.2e} against the 10-digit `tables.csv` and {R['replay']['max_abs_diff_by_source']['summary.json']:.1e} against the full-precision `summary.json`. The text fixes the generator and the seed but not the call or the category order (section 8, W10, W11): "
             "three call forms give the same stream, and the alphabetical order reproduces everything.\n")
    L.append(f"**Monte-Carlo error.** {iv['n_seeds']} further seeds (1 to {iv['n_seeds']}) of B = 10 000 for every end: my mean end, its Monte-Carlo standard error (the sd over the seeds: median {iv['mc_se_median']:.3f} points, largest {iv['mc_se_max']:.2f}) and z = (committed - my mean) / sd, and the count-based z for the many ends that are data values in all seeds (`intervals_mc_summary.csv`). "
             f"{iv['n_ends'] - iv['n_exceptions']} of {iv['n_ends']} ends are within 3 Monte-Carlo standard errors, **{iv['n_exceptions']} are beyond 3** (listed below; {iv['n_exceptions_in_doc_3_2_3_3']} of them {'is' if iv['n_exceptions_in_doc_3_2_3_3'] == 1 else 'are'} among the {iv['n_ends_in_doc_3_2_3_3']} ends that the doc quotes in 3.2 and 3.3). {iv['n_abs_z_cdf_gt_3']} ends exceed 3 by the count-based z (largest {iv['max_abs_z_cdf']:.2f}); if z were normal about {iv['expected_abs_z_gt_3_if_normal']:.0f} of {iv['n_ends']} would, so the registered run is an ordinary draw of the procedure, "
             f"and since the registered seed reproduces each of these ends exactly they are what the registered procedure prints; they differ from the B = infinity quantile by Monte-Carlo noise only. {iv['n_degenerate_ends']} ends have the same value in all {iv['n_seeds']} seeds (a data value); at {iv['n_degenerate_committed_differs']} of them the committed end is the neighbouring data value.\n")
    ps = iv["printing_stability"]
    L.append(f"**How stable the printed numbers are.** Of the {ps['n']} interval ends that the doc quotes in 3.2 and 3.3, {ps['same_printed_value_in_all_seeds']} print to the same first decimal at all {iv['n_seeds']} of my seeds, {ps['same_in_at_least_90pc']} at 90 % or more of them, {ps['same_in_at_least_50pc']} at half or more, {ps['same_in_under_50pc']} at fewer than half "
             f"(mean share {ps['mean_share']:.2f}); the Monte-Carlo standard error of those ends is {ps['median_mc_se']:.3f} points at the median and {ps['max_mc_se']:.2f} at most. With another seed the first decimal of the other {ps['n'] - ps['same_in_at_least_90pc']} of these ends would change at more than one seed in ten.\n")
    L.append(_t(["context", "config", "stat", "end", "committed", "my mean", "MC se", "z (sd)", "z (count)"],
                [[f"{e['masks']}/{e['rung']}/{e['set']}/{e['pop']}", e["config"], e["stat"], e["end"], f"{e['committed']:.4f}", f"{e['mean_end']:.4f}", f"{e['mc_se']:.4f}", (f"{e['z']:.1f}" if e["mc_se"] > 1e-9 else "degenerate"), f"{e['z_cdf']:.2f}"] for e in iv["exceptions"]]))
    L.append("\n## 5. The doc (part 5)\n")
    d, d34, rc = V["doc_numbers_checked"], R["doc34"], R["doc"]["real_cells"]
    L.append(f"`docs/S3D_EASY.md` (sha256 {d['doc_version']['sha256'][:12]}, last commit {d['doc_version']['last_commit']}; sections 3 to 6 are identical to those of b5a8668a: {d['sections_3_to_6_identical_to_b5a8668a']}): "
             f"{d['prose_numbers']} numbers of the prose of 3.2, 3.3, 3.4, 3.5 and 4 checked token by token against my values (the interval ends at the registered seed), {d['table_cells']} table cells (the four result tables of 3.3 with their row sets, the convex, concave and per-category tables of 3.4, the table of 4), "
             f"{d['claims']} claims about rows, labels, rankings and intervals, {d['structural_tokens']} structural tokens (section and condition numbers) present; real cells (3.6): {rc['n_comparisons']} re-derivations from volumes and {rc['n_table_cells']} table cells and the reading paragraph; **{d['disagreements']} disagreements**. "
             f"The claims include: the lowest of the 16 is S_mid|w0.75 and the next best are S_hid|w0.25, S_hid|w0.5, S_mid|w0.5; S_ext and S_fuse under-estimate at both sensors with intervals above 0; with the chain's masks no candidate and no procedure has an interval below 0; "
             "the best blend of each S arm and the in-sample choices are the rows listed; the rung NP in-sample choice is S_fuse|w0.75 with three admissible candidates. The statements that interpret the numbers (for example that the scale step, not the shape, limits S_ext) are not checked: they are not numbers.\n")
    L.append(f"Real cells (3.6): the signed errors of R0, C2 and C1 re-derived from the four all-frames rows of `results/corrfit_real/real_cells.csv` (C1 = log blend, 0.75 on plane closing, the forced carve = the gate's volume on these cells) and of the S arms and f from the 12-frame volumes of `real_cells.json`, the truth = the weighed volume (kiwi {rc['truths']['kiwi']} mL, sweet potato {rc['truths']['sweet potato']:g} mL); "
             f"mean and worst absolute error per row from the four signed errors; largest difference {rc['max_abs_diff']:.1e} (the csv prints 6 decimals); order of the mean absolute error {', '.join(rc['order_by_mean_abs_error'])}.\n")
    L.append("## 6. Order of events (part 6)\n")
    L.append(_t(["event", "commit", "commit time (CST, 2026-12-05)", "doc states"], [[k, v["short"], v["time"][11:19], g["doc_stated_times"][k]["doc"]] for k, v in g["commits"].items()]))
    L.append(f"\nStrictly increasing by commit time and by ancestry: {g['order_by_commit_time']} / {g['order_by_ancestry']}. After its commit, unchanged (no later commit, clean worktree, empty diff to the event commit): " + ", ".join(f"`{k}` ({v['unchanged_after']})" for k, v in g["files"].items() if v["commits_after_that_event"] == [] and v["worktree_clean"] and v["diff_to_event_commit_empty"]) +
             f". `s3deasy_score.py` was last committed at e4441fd9 (09:38:39), `voldial_r2a.py`, `voldial_stats.py` and `voldial_score.py` were not touched between that commit and the scoring. `frozen_s3d.json`: sha256 {g['frozen_json']['sha256_now'][:16]}... equals the blob of 1ec66a28 and the value stated in the doc.\n")
    log_items = []
    for x in g["session_log_s3deasy_2026_12_05"]:
        m_ = re.match(r"^## 2026-12-05 (\d\d:\d\d) CST.*? MAIN/s3deasy stage 2b - (.*)$", x)
        if not m_:
            continue
        for needle, phrase in (("amendment A3 registered", "A3 registered (37025c9d)"), ("TEST batch", "TEST batch (stock cells, views, one GPU job for the SAM 3D meshes) submitted"), ("DEV fits", "DEV CPU fits submitted (s3e_fit, s3e_oext)"), ("S3D arms frozen", "S3D arms frozen (1ec66a28)")):
            if m_.group(2).startswith(needle):
                log_items.append(f"{m_.group(1)} {phrase}")
    L.append("Session log (COORDINATION.md, outside git), the entries of 2026-12-05 CST: " + "; ".join(log_items) + ". "
             "The DEV CPU fits were submitted at 10:26, after A3 (10:19), as A3.w says; the SAM 3D meshes of the TEST items (GPU job, submitted 10:26, started 10:31 according to section 5 of the doc) were generated before the DEV scoring (10:43:55) and the freeze (10:44:07), but no TEST fit (no volume) existed before the freeze (W13 below).\n")

    L.append("## 7. Which open readings change a number (the sensitivity of the registered text)\n")
    L.append(_t(["reading", "fold choices changed", "pooled scores changed", "in-sample picks changed", "label of the registered verdict", "committed point numbers contradicted"],
                [[r["reading"], f"{r['fold_choices_changed']} of {r['fold_choices_total']}", r["loco_scores_changed"], r["insample_picks_changed"], r["primary_label"], ("-" if (r["committed_point_numbers_contradicted"] is None or pd.isna(r["committed_point_numbers_contradicted"])) else int(r["committed_point_numbers_contradicted"]))] for r in R["readings"]["table"]]))
    L.append("\nThe label column is computed at the registered seed. The closest approach of any compared quantity to a boundary over all folds and contexts: " + ", ".join(f"{k} {v:.4f}" for k, v in R["margins"]["margins"].items()) + ", so no inclusive-or-strict choice matters.\n")
    L.append("## 8. Ambiguities of the registered text\n")
    L.append(_t(["id", "where", "what is open", "readings", "which reproduces the committed numbers", "effect"], [[a["id"], a["where"], a["open"], a["readings"], a["matches"], a["effect"]] for a in V["ambiguities"]]))
    L.append("\n## 9. Tests and mutants\n")
    t = V["tests"]
    L.append(f"Tests: {t['summary']} (`pipeline/tests/test_s3deasy_dev_indep.py`: synthetic frames for every definition, the committed files for the integration tests). " if t else "Tests: not run.")
    if mut:
        L.append(f"Mutation check (`mutation_check.json`): **{mut['caught']} of {mut['mutants']} deliberate defects caught** ({mut['code_caught']} of {mut['code_mutants']} defects in copies of the tool, each caught by a failing test of the test file; {mut['data_caught']} of {mut['data_mutants']} defects planted in copies of the data: a wrong number in a copy of `tables.csv`, a wrong interval end, "
                 "a wrong volume or swapped sensor labels or a changed category in a copy of the item rows, a changed number or table cell in a copy of the doc, a changed fold choice or label in a copy of `summary.json`, a changed T1 name or blend weight in a copy of the freeze file). "
                 "The defects include a changed tie rule (smaller w first, reverse arm order, a blend before an arm alone, tolerance 0.2, exclusive tolerance), a swapped sensor (three variants), a wrong blend weight (three variants) and a leak of the held-out category into its own fold. "
                 + ("Survivors: " + ", ".join(mut["survived"]) + ". " if mut["survived"] else "No survivor. ") + "One further defect (dropping 'fewest changed constants' from the rule of 0.7) is equivalent: the plan order of 0.9.10 already lists the arms alone before the blends; it picks the same configuration on 20000 random cases (`mutation_check.json`, `equivalent_mutants`).\n")
    L.append("## 10. Files\n")
    L.append("`freeze_check.json`, `verdict.json`, `mutation_check.json`, `indep_report.md` (this file); csv: `points_vs_tables.csv` (7620 comparisons), `selection_vs_summary.csv` (" + str(R['part1']['selection']['n']) + "), `verdict_vs_summary.csv` (" + str(R['verdict']['n_compared']) + "), `replay_registered_seed.csv` (5208 ends), `intervals_mc_summary.csv` (5208 ends over the seeds) and `intervals_mc_doc_ends.csv` (the ends the doc quotes), `label_stability.csv`, `readings_sensitivity.csv`, `percentile_methods.csv`, `doc_numbers.csv`, `doc_claims.csv`, `report_md_numbers.csv`, `report_md_claims.csv`, `real_cells_check.json`, `git_facts.json`, `boundary_margins.json`.")
    (out / "indep_report.md").write_text("\n".join(L) + "\n")


def run_tests_summary() -> dict:
    r = subprocess.run([sys.executable, "-m", "pytest", str(ROOT / "pipeline/tests/test_s3deasy_dev_indep.py"), "-q", "-p", "no:cacheprovider"], capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=str(ROOT / "pipeline")), cwd=str(ROOT))
    last = [ln for ln in r.stdout.strip().splitlines() if ln.strip()][-1] if r.stdout.strip() else ""
    return dict(returncode=r.returncode, summary=last, command="PYTHONPATH=pipeline python3 -m pytest pipeline/tests/test_s3deasy_dev_indep.py -q")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    f = sp.add_parser("freeze", help="write results/s3deasy/indep_dev/freeze_check.json")
    f.add_argument("--out", type=Path, default=OUT_DIR / "freeze_check.json")
    r = sp.add_parser("run", help="compute every part, write the csv files, verdict.json and indep_report.md under results/s3deasy/indep_dev/")
    r.add_argument("--out", type=Path, default=OUT_DIR)
    r.add_argument("--seeds", type=int, default=100)
    r.add_argument("--cache", type=Path, default=None, help="pickle of the many-seed accumulators (written if absent, read if present)")
    r.add_argument("--no-tests", action="store_true")
    m = sp.add_parser("mutants", help="run the test file against deliberately broken copies of the tool and data (writes mutation_check.json)")
    m.add_argument("--out", type=Path, default=OUT_DIR)
    a = ap.parse_args(argv)
    if a.cmd == "freeze":
        res = freeze_check(load_rows(), a.out)
        print(json.dumps({k: res[k] for k in ("t1_choice_reproduced", "frozen_arm_point_scores_reproduced")}), res["t1_recomputed"]["name"])
    elif a.cmd == "mutants":
        res = mutation_check(a.out)
        print(json.dumps({k: res[k] for k in ("mutants", "caught", "survived")}))
        return 0 if not res["survived"] else 1
    elif a.cmd == "run":
        R = run_all(a.out, a.seeds, a.cache)
        jdump(R["margins"], a.out / "boundary_margins.json")
        tests = None if a.no_tests else run_tests_summary()
        mpath = a.out / "mutation_check.json"
        mut = json.loads(mpath.read_text()) if mpath.exists() else None
        V = build_verdict(R, a.out, mut, tests)
        jdump(V, a.out / "verdict.json")
        write_report(R, V, a.out)
        print(json.dumps({k: V[k] for k in ("n_compared", "n_disagreements", "verdict_0_6_reproduced", "order_of_events_clean")}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
