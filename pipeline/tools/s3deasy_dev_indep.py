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
import re
import subprocess
import sys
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
READING = dict(floor=True, stored_blend=False)            # the primary reading of every open definition (see AMBIGUITIES in the report)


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
    keys = sorted(set(sf["ip"].index) & set(sf["v3b"].index))
    ok = np.ones(len(keys), dtype=bool)
    for s in SENSORS:
        for a in S_ARMS:
            ok &= np.isfinite(sf[s].loc[keys, a].to_numpy(float))
    keys = [k for k, o in zip(keys, ok) if o]
    n_offered = len(keys)
    if set_name == "without6":
        keys = [k for k in keys if k[0] not in FLAGGED]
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
    return dict(masks=masks, rung=rung, set=set_name, pop=pop, keys=keys, n_offered=n_offered,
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


def rule07(scores: dict[str, float], admissible: list[str], tol: float = TOL) -> str | None:
    """The selection rule of VOL_DIAL 0.7 with the readings of A2 and 0.9.10: among the ADMISSIBLE candidates, those within `tol` points of the best
    admissible score; the one with the fewest changed constants (1 for an arm, 2 for a blend), then the plan order.  None when nothing is admissible."""
    if not admissible:
        return None
    best = min(scores[n] for n in admissible)
    band = [n for n in admissible if scores[n] - best <= tol + 1e-9]
    return min(band, key=lambda n: (changes_of(n), PLAN.index(n)))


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


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    f = sp.add_parser("freeze", help="write results/s3deasy/indep_dev/freeze_check.json")
    f.add_argument("--out", type=Path, default=OUT_DIR / "freeze_check.json")
    a = ap.parse_args(argv)
    if a.cmd == "freeze":
        r = freeze_check(load_rows(), a.out)
        print(json.dumps({k: r[k] for k in ("t1_choice_reproduced", "frozen_arm_point_scores_reproduced")}), r["t1_recomputed"]["name"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
