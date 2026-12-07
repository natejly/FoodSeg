#!/usr/bin/env python3
"""fullplates_indep4: an independent re-derivation of stage 4 of the full-plates track (docs/FULL_PLATES_THIN.md: the thin-sheet
volume arms T and T2), written from the planner's declaration (section 0 with amendments A1, A2, A3), section 1 of that document (how the
prior table was built) and section 0 of docs/FULL_PLATES_CHAIN.md (stage 2's five conditions), and from the data files only.

Inputs (nothing else):
  results/fullplates/thin/prior_answers.jsonl  (raw answers of the two models)    -> the classes S, S2 and t, H, L are REBUILT from them
  results/fullplates/thin/names.csv, prior_table.csv                               -> only to compare my table with the frozen one
  results/fullplates/stage3/rows_slim3.csv.gz                                       -> rows G (true masks, true names)
  results/fullplates/stage2/rows_chain.csv.gz, tv_rows_*.csv (rows_chain_nonrow.csv.gz only in the HOLD step) -> rows K (chain masks and names)
  results/frozen2/hold_families.txt                                                  -> the HOLD families: THE LOADER DROPS THEIR ROWS FIRST
numpy and pandas only; nothing from pipeline/eval, nothing of the first worker (pipeline/eval/fullplates_thin.py, thinprior.py, ...).
Nothing of pipeline/tools/fullplates_indep2.py is imported: its docstring was read for the conventions of stage 2's five conditions and
the weighted-median bootstrap below is my own code, checked against a brute-force resampling (selfchecks()).

    python3 pipeline/tools/fullplates_indep4.py run    [--out DIR]   # FIT + validation: table, arms, rule 0.6, amendment A2, expectations (a) to (f)
    python3 pipeline/tools/fullplates_indep4.py knife  [--out DIR]   # step F: seeds, B, percentile, class readings, unit, leave-one-out ...
    python3 pipeline/tools/fullplates_indep4.py hold   [--out DIR]   # step E, ONLY after hold4.json is committed: verification of the HOLD step

The readings chosen where the declaration is silent are in results/fullplates/indep_stage4/own_readings.md (written before any committed result of
the stage was opened) and are the defaults of DEFAULT_RD below; every knife-edge run changes exactly the keys it names.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "results/fullplates/indep_stage4"
THIN = REPO / "results/fullplates/thin"
S2D = REPO / "results/fullplates/stage2"
S3D = REPO / "results/fullplates/stage3"
HOLD_FILE = REPO / "results/frozen2/hold_families.txt"
FROZEN_TABLE_SHA = "2a18de742cd440a07b5bfca33dda545687da26b5a38582e7205e8f9cf5c00468"

SENS = ("ip", "v3b")                                   # iphone_v2, lidar_v3b
SENS_NAME = {"ip": "iphone_v2", "v3b": "lidar_v3b"}
CELLS = ("G_ip", "G_v3b", "K_ip", "K_v3b")
G_CELLS = {"ip": ("A_T2_ip", "B_T2_ip"), "v3b": ("A_T2_v3b", "B_T2_v3b"), "val": ("C_T2_ip",)}
K_ROOTS = {"ip": ("main", "tv_rows_s1_main.csv"), "v3b": ("v3b_nom", "tv_rows_s1_v3b.csv"), "val": ("val", "tv_rows_val.csv")}
ARMS_T = ("T(C1)", "T(C2)", "T2(C1)", "T2(C2)")
ARMS_ALL = ("C1", "C2") + ARMS_T
CLASS_OF = {"T": "S", "T2": "S2"}
SEED_FAM, SEED_SCENE = 20261204, 20261205
SEEDS100 = list(range(20270001, 20270101))

DEFAULT_RD = dict(
    # --- the class (reading R3 to R8)
    conf_min=0.8, conf_incl=True,            # confidence >= 0.8 (inclusive, amendment A1)
    typ_max=8.0, typ_incl=True,              # typical thickness at most 8 mm
    ratio_max=2.0, ratio_incl=False,         # "differ by less than a factor of 2": max/min < 2
    high_max=4.0, high_incl=True,            # thickness_mm.high at most 4 mm (amendment A3)
    mean="geo",                              # t, H, L = geometric mean of the two models' numbers | arith
    numeric_fields="tHL",                    # the numbers that must be present: typical, height, dimension | all5 (also low, high)
    s2_air="both_air_or_both_high",          # A3: air_under by both models OR high <= 4 by both models | any_air_or_both_high
    name_match="exact",                      # exact | lower | plural (any member of the merged key in the class)
    # --- the arm
    cap_div=10.0,                            # cap = A [cm2] * t [mm] / 10 = mL
    size_conds=True,                         # h <= H and A <= L^2 / 100
    affected="changes",                      # changes (T(X) != V_X) | inclass_sizeok | inclass
    # --- rule 0.6
    min_affected=20, tol=1e-9, val_pts=0.25,
    c1_boot="cell",                          # scene draws over all scenes of the cell's FIT rows | affected (only scenes holding an affected item)
    B=10000, seed_scene=SEED_SCENE, seed_family=SEED_FAM,
    pct="linear", lo_pct=2.5, hi_pct=97.5,   # interval ends of every bootstrap (hi_pct=95: one-sided bound)
    median="linear",                         # median of APEs: linear | lower | higher
    c3_pts=10.0, c3_strict=True, c3_share=0.25,
    # --- amendment A2 (stage 2's conditions)
    a2_pts=1.0,
    a2_cluster="family",                     # family | scene | category | item  (cluster unit of stage 2's condition 1)
    a2_seed=None,                            # None: the declared seed of the unit
    a2_band80="ge",                          # V_g >= 80 | > 80
)

FAIL_NOTE = "NaN"


# ------------------------------------------------------------------------------------------------------------------------ helpers
def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""):
            h.update(ch)
    return h.hexdigest()


def jsonable(o):
    if isinstance(o, dict):
        return {str(k): jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple, set)):
        return [jsonable(v) for v in o]
    if isinstance(o, np.floating):
        o = float(o)
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, np.bool_):
        return bool(o)
    if isinstance(o, float) and (math.isnan(o) or math.isinf(o)):
        return str(o)
    return o


def dump_json(path: Path, obj) -> None:
    path.write_text(json.dumps(jsonable(obj), indent=1, sort_keys=True) + "\n")


def write_csv(path: Path, df: pd.DataFrame) -> None:
    df.to_csv(path, index=False, float_format="%.15g", lineterminator="\n")


def flatten(prefix: str, obj, store: dict) -> None:
    """Every number of a nested result as key -> value (the file own_numbers.csv)."""
    if isinstance(obj, dict):
        for k in sorted(obj, key=str):
            flatten(f"{prefix}/{k}" if prefix else str(k), obj[k], store)
    elif isinstance(obj, (list, tuple)):
        for i, v in enumerate(obj):
            flatten(f"{prefix}[{i}]", v, store)
    else:
        o = jsonable(obj)
        if isinstance(o, (int, float, str, bool)) or o is None:
            store[prefix] = o


def blend(vp, vc, w=0.75, floor=1.0):
    """C1 = exp(w ln F(vp) + (1 - w) ln F(vc)), F(v) = max(v, floor)."""
    vp = np.asarray(vp, float)
    vc = np.asarray(vc, float)
    return np.exp(w * np.log(np.maximum(vp, floor)) + (1.0 - w) * np.log(np.maximum(vc, floor)))


def ape_of(V, Vg, found=None):
    """per-item strict APE = 100 |V / V_g - 1|; a missed item (found == 0) has APE 100."""
    a = 100.0 * np.abs(np.asarray(V, float) / np.asarray(Vg, float) - 1.0)
    if found is not None:
        a = np.where(np.asarray(found) == 1, a, 100.0)
    return a


def sgn_of(V, Vg):
    return 100.0 * (np.asarray(V, float) / np.asarray(Vg, float) - 1.0)


def med(x, method="linear"):
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    if x.size == 0:
        return float("nan")
    return float(np.median(x)) if method == "linear" else float(np.percentile(x, 50, method=method))


# ------------------------------------------------------------------------------------------------------------------------ bootstrap
_DRAWS: dict = {}


def draws(K: int, B: int, seed: int) -> np.ndarray:
    """counts[b, k] = how often cluster k is drawn in replicate b; the draws are default_rng(seed).integers(0, K, size=(B, K))."""
    key = (K, B, seed)
    if key not in _DRAWS:
        idx = np.random.default_rng(seed).integers(0, K, size=(B, K))
        flat = (idx + np.arange(B, dtype=np.int64)[:, None] * K).ravel()
        _DRAWS[key] = np.bincount(flat, minlength=B * K).reshape(B, K).astype(np.int32)
        if len(_DRAWS) > 12:
            _DRAWS.pop(next(iter(_DRAWS)))
    return _DRAWS[key]


def wmedian(counts: np.ndarray, ci: np.ndarray, vals: np.ndarray, method="linear", chunk=10000) -> np.ndarray:
    """Median of the multiset in which item i is repeated counts[b, ci[i]] times, for every replicate b (NaN if the multiset is empty)."""
    vals = np.asarray(vals, float)
    n = len(vals)
    B = counts.shape[0]
    out = np.full(B, np.nan)
    if n == 0:
        return out
    order = np.argsort(vals, kind="stable")
    v = vals[order]
    cio = np.asarray(ci)[order]
    for s in range(0, B, chunk):
        W = counts[s:s + chunk][:, cio]
        cw = np.cumsum(W, axis=1, dtype=np.int64)
        tot = cw[:, -1]
        k1 = (tot - 1) // 2          # 0-based rank of the lower middle element
        k2 = tot // 2                # 0-based rank of the upper middle element
        i1 = np.minimum((cw <= k1[:, None]).sum(axis=1), n - 1)
        i2 = np.minimum((cw <= k2[:, None]).sum(axis=1), n - 1)
        m = 0.5 * (v[i1] + v[i2]) if method == "linear" else (v[i1] if method == "lower" else v[i2])
        out[s:s + chunk] = np.where(tot > 0, m, np.nan)
    return out


def brute_median_draws(idx_rows: np.ndarray, cluster_of_item: np.ndarray, vals: np.ndarray, method="linear") -> np.ndarray:
    """Reference implementation: for each replicate, repeat the items of every drawn cluster and take numpy's median."""
    res = []
    for row in idx_rows:
        sel = np.concatenate([np.flatnonzero(cluster_of_item == k) for k in row]) if len(row) else np.array([], int)
        x = vals[sel]
        res.append(np.nan if x.size == 0 else (np.median(x) if method == "linear" else np.percentile(x, 50, method=method)))
    return np.array(res)


def interval_of(d: np.ndarray, rd: dict) -> tuple[float, float]:
    d = d[~np.isnan(d)]
    lo, hi = np.percentile(d, [rd["lo_pct"], rd["hi_pct"]], method=rd["pct"])
    return float(lo), float(hi)


# ------------------------------------------------------------------------------------------------------------------------ the prior table
def _num(x):
    if isinstance(x, bool) or x is None:
        return None
    if isinstance(x, (int, float)) and math.isfinite(x):
        return float(x)
    return None


def load_answers():
    recs = [json.loads(ln) for ln in open(THIN / "prior_answers.jsonl") if ln.strip()]
    by: dict = {}
    for r in recs:
        by.setdefault((r["name"], r["judge"]), []).append(r)
    return recs, by


def parse_answer(raw: str):
    try:
        d = json.loads(raw)
    except Exception:
        return None
    return d if isinstance(d, dict) else None


def norm_answer(d):
    if d is None:
        return dict(parsed=False, sheet=False, air=False, low=None, typ=None, high=None, dim=None, ht=None, conf=0.0)
    th = d.get("thickness_mm")
    th = th if isinstance(th, dict) else {}
    cf = _num(d.get("confidence"))
    return dict(parsed=True, sheet=d.get("sheet") is True, air=d.get("air_under") is True, low=_num(th.get("low")), typ=_num(th.get("typical")),
                high=_num(th.get("high")), dim=_num(d.get("piece_max_dimension_mm")), ht=_num(d.get("piece_max_height_mm")), conf=cf if cf is not None else 0.0)


def judge_answer(attempts):
    """The declared rule: one repeat of the call is allowed; an answer unparsable after the repeat counts as sheet false."""
    n_used = None
    for r in sorted(attempts, key=lambda r: r["attempt"]):
        if r["attempt"] > 2:
            break
        d = parse_answer(r["raw"])
        if d is not None:
            return norm_answer(d), r["attempt"]
    return norm_answer(None), n_used


def _le(x, lim, incl):
    return x <= lim if incl else x < lim


def _ge(x, lim, incl):
    return x >= lim if incl else x > lim


def classify(a1: dict, a2: dict, rd: dict, which: str):
    """which = 'S' (air by both models), 'S2' (air by both OR high <= 4 by both, amendment A3), 'Sany' (S without the confidence condition)."""
    if not (a1["sheet"] and a2["sheet"]):
        return False, "sheet_false"
    need = ["typ", "ht", "dim"] if rd["numeric_fields"] == "tHL" else ["low", "typ", "high", "ht", "dim"]
    for a in (a1, a2):
        for f in need:
            if a[f] is None or not a[f] > 0:
                return False, "numeric_missing"
    if which != "Sany":
        for a in (a1, a2):
            if not _ge(a["conf"], rd["conf_min"], rd["conf_incl"]):
                return False, "confidence"
    for a in (a1, a2):
        if not _le(a["typ"], rd["typ_max"], rd["typ_incl"]):
            return False, "typical_above_limit"
    ratio = max(a1["typ"], a2["typ"]) / min(a1["typ"], a2["typ"])
    if not (ratio <= rd["ratio_max"] if rd["ratio_incl"] else ratio < rd["ratio_max"]):
        return False, "typical_ratio"
    both_air = a1["air"] and a2["air"]
    if which in ("S", "Sany"):
        ok = both_air
    else:
        thin = all(a["high"] is not None and _le(a["high"], rd["high_max"], rd["high_incl"]) for a in (a1, a2))
        ok = (both_air or thin) if rd["s2_air"] == "both_air_or_both_high" else ((a1["air"] or a2["air"]) or thin)
    return (True, "in") if ok else (False, "air_condition")


def build_table(rd: dict) -> pd.DataFrame:
    recs, by = load_answers()
    names = pd.read_csv(THIN / "names.csv")
    rows = []
    for nm, src in zip(names["name"], names["sources"]):
        a, att = {}, {}
        for j in ("J1", "J2"):
            a[j], att[j] = judge_answer(by[(nm, j)])
        inS, rS = classify(a["J1"], a["J2"], rd, "S")
        inS2, rS2 = classify(a["J1"], a["J2"], rd, "S2")
        inA, rA = classify(a["J1"], a["J2"], rd, "Sany")
        row = dict(name=nm, sources=src, in_S=inS, in_S2=inS2, in_Sany=inA, reason_S=rS, reason_S2=rS2)
        for j, p in (("J1", "j1"), ("J2", "j2")):
            for f in ("sheet", "air", "low", "typ", "high", "dim", "ht", "conf", "parsed"):
                row[f"{p}_{f}"] = a[j][f]
        if all(a[j]["typ"] is not None and a[j]["ht"] is not None and a[j]["dim"] is not None and a[j]["typ"] > 0 and a[j]["ht"] > 0 and a[j]["dim"] > 0 for j in ("J1", "J2")):
            mk = (lambda x, y: math.sqrt(x * y)) if rd["mean"] == "geo" else (lambda x, y: 0.5 * (x + y))
            row.update(t=mk(a["J1"]["typ"], a["J2"]["typ"]), H=mk(a["J1"]["ht"], a["J2"]["ht"]), L=mk(a["J1"]["dim"], a["J2"]["dim"]))
        else:
            row.update(t=np.nan, H=np.nan, L=np.nan)
        rows.append(row)
    return pd.DataFrame(rows)


def singular(s: str) -> str:
    if s.endswith("ies") and len(s) > 4:
        return s[:-3] + "y"
    if s.endswith("es") and s[:-2].endswith(("ch", "sh", "x", "s", "z", "o")):
        return s[:-2]
    if s.endswith("s") and not s.endswith("ss"):
        return s[:-1]
    return s


def norm_key(name: str, rd: dict):
    if not isinstance(name, str):
        return None
    if rd["name_match"] == "exact":
        return name
    k = name.lower().strip()
    return singular(k) if rd["name_match"] == "plural" else k


def make_lookup(tab: pd.DataFrame, rd: dict) -> pd.DataFrame:
    """key -> inS, inS2, t, H, L.  With a merged key (case or plural reading) a key is in a class if ANY of its names is; t, H, L of the first member in the class."""
    recs = {}
    for r in tab.sort_values("name").itertuples(index=False):
        k = norm_key(r.name, rd)
        e = recs.setdefault(k, dict(inS=False, inS2=False, tS=np.nan, HS=np.nan, LS=np.nan, tS2=np.nan, HS2=np.nan, LS2=np.nan))
        if r.in_S and not e["inS"]:
            e.update(inS=True, tS=r.t, HS=r.H, LS=r.L)
        if r.in_S2 and not e["inS2"]:
            e.update(inS2=True, tS2=r.t, HS2=r.H, LS2=r.L)
    return pd.DataFrame.from_dict(recs, orient="index")


def cap_apply(V, A, h, names, lk: pd.DataFrame, cls: str, rd: dict):
    """T(X) = min(V_X, A t / 10) if the name is in the class, h <= H and A <= L^2 / 100; otherwise V_X.  Returns T, affected, in_class, size_ok."""
    V = np.asarray(V, float)
    A = np.asarray(A, float)
    h = np.asarray(h, float)
    keys = [norm_key(n, rd) for n in names]
    mm = lk.reindex(keys)
    inc = np.array([False if pd.isna(x) else bool(x) for x in mm["in" + cls].values], dtype=bool)
    t, H, L = (mm[c + cls].values.astype(float) for c in ("t", "H", "L"))
    cap = A * t / rd["cap_div"]
    with np.errstate(invalid="ignore"):
        size_ok = ((h <= H) & (A <= L ** 2 / 100.0)) if rd["size_conds"] else np.ones(len(V), bool)
        use = inc & size_ok
        T = np.where(use, np.minimum(V, cap), V)
        changes = T < V
    aff = {"changes": changes, "inclass_sizeok": use, "inclass": inc}[rd["affected"]]
    return T, np.asarray(aff, bool), inc, np.asarray(size_ok, bool)


# ------------------------------------------------------------------------------------------------------------------------ rows
def load_hold() -> set:
    return {ln.strip() for ln in HOLD_FILE.read_text().splitlines() if ln.strip()}


def load_G(hold: set, acct: dict) -> dict:
    g = pd.read_csv(S3D / "rows_slim3.csv.gz", low_memory=False)
    by_list, by_flag = g["family"].isin(hold), g["hold"].astype(int).eq(1)
    acct["G"] = dict(rows=int(len(g)), dropped_by_list=int(by_list.sum()), dropped_by_flag=int(by_flag.sum()), dropped_either=int((by_list | by_flag).sum()))
    g = g.loc[~(by_list | by_flag)].copy()
    assert bool(g["scored"].astype(bool).all()) and bool((g["n_gt"] == 1).all())
    out = {}
    for k, cells in G_CELLS.items():
        f = g[g["celltag"].isin(cells)]
        d = pd.DataFrame(dict(cell=f["celltag"].values, scene=f["scene"].values, gid=f["item_id"].values, family=f["family"].values, name=f["name"].values,
                              Vg=f["true_vol_ml"].values.astype(float), V_R0=f["dual_v_stock"].values.astype(float), V_CV=f["dual_v_carve"].values.astype(float),
                              V_C2=f["dual_v_plane"].values.astype(float), A=f["f_footprint_cm2"].values.astype(float), h=f["height_med_mm"].values.astype(float)))
        d["V_C1"] = blend(d["V_C2"], d["V_CV"])
        d["found"] = 1
        assert not d.duplicated(["cell", "scene", "gid"]).any() and (d["Vg"] > 0).all()
        out[k] = d.reset_index(drop=True)
    assert set(out["ip"]["scene"]).isdisjoint(set(out["val"]["scene"]))
    return out


def tv_row_ok(t: pd.DataFrame) -> np.ndarray:
    """Identity flags of a chain row (stage 2, 0.3 and amendment 0.10 A1): a row with an empty plane volume passes if its other flags pass and v_stock = v_env (plane path) or v_carve (carve path) to 1e-6."""
    a1 = t["v_plane"].isna().values
    expect = np.where(t["gate_path"].values == "plane", t["v_env"].values, t["v_carve"].values)
    other = (t["row_status"] == "ok") & (t["cell_status"] == "ok") & t["inputs_ok"].astype(bool) & ~t["identity_conflict"].astype(bool)
    a1_pass = a1 & (t["v_env"].values <= 0) & other.values & (np.abs(t["v_stock"].values - expect) <= 1e-6 * np.abs(expect))
    plain = t["identity_pass"].astype(bool).values & (t["row_status"] == "ok").values & (t["cell_status"] == "ok").values
    return np.where(a1, a1_pass, plain)


def load_K(hold: set, acct: dict, with_nonrow: bool = False) -> dict:
    rc = pd.read_csv(S2D / "rows_chain.csv.gz", low_memory=False)
    by_list, by_flag = rc["family"].isin(hold), rc["hold"].astype(int).eq(1)
    acct["K"] = dict(rows=int(len(rc)), dropped_by_list=int(by_list.sum()), dropped_by_flag=int(by_flag.sum()), dropped_either=int((by_list | by_flag).sum()))
    rc = rc.loc[~(by_list | by_flag)].copy()
    out, xcheck, left = {}, {}, {}
    for key, (root, tvf) in K_ROOTS.items():
        r = rc[rc["root"] == root].reset_index(drop=True)
        tv = pd.read_csv(S2D / tvf, low_memory=False)
        assert not tv.duplicated(["scene", "chain_item_id"]).any()
        found = r[r["found"] == 1][["scene", "row_item"]].assign(row_item=lambda d: d["row_item"].astype(int))
        if key != "val":    # FIT roots: keep only the chain rows that a kept (non-HOLD) scored item points at; the validation root has no HOLD family
            tv = tv.merge(found, left_on=["scene", "chain_item_id"], right_on=["scene", "row_item"], how="inner").drop(columns=["row_item"])
        tv = tv.copy()
        tv["row_ok"] = tv_row_ok(tv)
        tv["v_plane_f"] = tv["v_plane"].where(tv["v_plane"].notna(), tv["v_env"])           # amendment A1: V_plane := v_env where no plane volume exists
        tv["V_C1"] = blend(tv["v_plane_f"], tv["v_carve"])
        bad = sorted(set(tv.loc[~tv["row_ok"], "scene"]))
        left[key] = bad
        m = r.merge(tv[["scene", "chain_item_id", "item_name", "v_stock", "v_carve", "v_plane_f", "V_C1", "v_env", "footprint_cm2", "height_med_mm"]],
                    left_on=["scene", "row_item"], right_on=["scene", "chain_item_id"], how="left", suffixes=("_rc", ""))
        fnd = m["found"].values == 1
        assert not m.loc[fnd, "item_name"].isna().any(), "a found item without a chain row"
        xcheck[key] = dict(
            v_stock=float(np.nanmax(np.abs(m["v_stock"] - m["v_stock_rc"])[fnd])), v_carve=float(np.nanmax(np.abs(m["v_carve"] - m["v_carve_rc"])[fnd])),
            v_plane=float(np.nanmax(np.abs(m["v_plane_f"] - m["v_plane"])[fnd])), footprint=float(np.nanmax(np.abs(m["footprint_cm2"] - m["footprint_cm2_rc"])[fnd])),
            height=float(np.nanmax(np.abs(m["height_med_mm"] - m["height_med_mm_rc"])[fnd])))
        d = pd.DataFrame(dict(scene=m["scene"].values, gid=m["gid"].values, family=m["family"].values, true_name=m["true_name"].values, found=m["found"].astype(int).values,
                              Vg=m["V_g"].values.astype(float), name=np.where(fnd, m["item_name"].values, None),
                              A=np.where(fnd, m["footprint_cm2"].values, np.nan), h=np.where(fnd, m["height_med_mm"].values, np.nan),
                              V_R0=np.where(fnd, m["v_stock"].values, 0.0), V_CV=np.where(fnd, m["v_carve"].values, 0.0),
                              V_C2=np.where(fnd, m["v_plane_f"].values, 0.0), V_C1=np.where(fnd, m["V_C1"].values, 0.0)))
        d["row_item"] = m["row_item"].values
        d["band"] = m["band"].values
        out[key] = d
        if key == "val":
            kept = pd.DataFrame(dict(scene=tv["scene"].values, chain_item_id=tv["chain_item_id"].values, name=tv["item_name"].values, A=tv["footprint_cm2"].values.astype(float),
                                     h=tv["height_med_mm"].values.astype(float), V_R0=tv["v_stock"].values.astype(float), V_CV=tv["v_carve"].values.astype(float),
                                     V_C2=tv["v_plane_f"].values.astype(float), V_C1=tv["V_C1"].values.astype(float), a1=tv["v_plane"].isna().values))
            rows_set = set(zip(d.loc[d["found"] == 1, "scene"], d.loc[d["found"] == 1, "row_item"].astype(int)))
            kept["is_row"] = [(s, c) in rows_set for s, c in zip(kept["scene"], kept["chain_item_id"])]
            out["val_kept"] = kept
    acct["K_identity"] = dict(plates_left_out={k: v for k, v in left.items()}, cross_check_max_abs_diff_vs_rows_chain=xcheck)
    return out


# ------------------------------------------------------------------------------------------------------------------------ the arms
def arm_arrays(f: pd.DataFrame, lk: pd.DataFrame, rd: dict, bases=("C1", "C2")):
    """For a frame of scored items: the volume of every arm, the affected flags of the cap arms, and (for read-outs) in_class and size flags."""
    vol, aff, inc, sz = {}, {}, {}, {}
    for X in bases:
        V = f["V_" + X].values.astype(float)
        vol[X] = V
        for lab, cls in CLASS_OF.items():
            T, a, ic, so = cap_apply(V, f["A"].values, f["h"].values, f["name"].values, lk, cls, rd)
            vol[f"{lab}({X})"], aff[f"{lab}({X})"], inc[f"{lab}({X})"], sz[f"{lab}({X})"] = T, a, ic, so
    if "V_R0" in f:
        vol["R0"] = f["V_R0"].values.astype(float)
    return vol, aff, inc, sz


def plate_total_ape(scene_of_num, V_num, scenes_den, Vg_den) -> pd.Series:
    num = pd.Series(np.asarray(V_num, float)).groupby(np.asarray(scene_of_num)).sum()
    den = pd.Series(np.asarray(Vg_den, float)).groupby(np.asarray(scenes_den)).sum()
    num = num.reindex(den.index).fillna(0.0)
    return 100.0 * np.abs(num / den - 1.0)


class Data:
    def __init__(self, with_nonrow: bool = False):
        self.acct: dict = {}
        self.hold = load_hold()
        self.G = load_G(self.hold, self.acct)
        self.K = load_K(self.hold, self.acct, with_nonrow)
        assert not any(self.acct["K_identity"]["plates_left_out"].values()), "a plate is left out by the identity flags: not handled (none expected)"


def frames_for(data: Data, cell: str) -> pd.DataFrame:
    kind, s = cell.split("_")
    return (data.G if kind == "G" else data.K)[s]


def prepare(data: Data, rd: dict) -> dict:
    """All arm volumes / APEs of the four FIT cells, the two validation cells and the validation plate totals under the readings rd."""
    tab = build_table(rd)
    lk = make_lookup(tab, rd)
    P = dict(table=tab, lk=lk, cell={}, val={})
    for cell in CELLS:
        f = frames_for(data, cell)
        vol, aff, inc, sz = arm_arrays(f, lk, rd, bases=("C1", "C2"))
        if cell.startswith("K"):
            vol["R0"] = f["V_R0"].values.astype(float)
        fnd = f["found"].values
        P["cell"][cell] = dict(f=f, vol=vol, aff=aff, inc=inc, sz=sz, ape={a: ape_of(v, f["Vg"].values, fnd) for a, v in vol.items()},
                               sgn={a: sgn_of(v, f["Vg"].values) for a, v in vol.items()})
    for kind in ("G", "K"):
        f = (data.G if kind == "G" else data.K)["val"]
        vol, aff, inc, sz = arm_arrays(f, lk, rd)
        if kind == "K":
            vol["R0"] = f["V_R0"].values.astype(float)
        v = dict(f=f, vol=vol, aff=aff, inc=inc, sz=sz, ape={a: ape_of(x, f["Vg"].values, f["found"].values) for a, x in vol.items()})
        # plate totals: G over the scored items; K over every kept chain item (rows and non-rows) against the scored items' true volume
        if kind == "G":
            v["plate"] = {a: plate_total_ape(f["scene"].values, x, f["scene"].values, f["Vg"].values) for a, x in vol.items()}
        else:
            kp = data.K["val_kept"]
            kvol = {}
            for X in ("C1", "C2"):
                kvol[X] = kp["V_" + X].values.astype(float)
                for lab, cls in CLASS_OF.items():
                    T, a, _, _ = cap_apply(kvol[X], kp["A"].values, kp["h"].values, kp["name"].values, lk, cls, rd)
                    kvol[f"{lab}({X})"] = T
                    v.setdefault("aff_kept", {})[f"{lab}({X})"] = a
            kvol["R0"] = kp["V_R0"].values.astype(float)
            v["kept"], v["kvol"] = kp, kvol
            v["plate"] = {a: plate_total_ape(kp["scene"].values, x, f["scene"].values, f["Vg"].values) for a, x in kvol.items()}
        P["val"][kind] = v
    return P


# ------------------------------------------------------------------------------------------------------------------------ rule 0.6
def cond1_cell(P: dict, cell: str, arm: str, rd: dict) -> dict:
    c = P["cell"][cell]
    X = arm[arm.index("(") + 1:-1]
    aff = c["aff"][arm]
    n = int(aff.sum())
    out = dict(n_affected=n)
    if n == 0:
        out.update(median_X=float("nan"), median_T=float("nan"), diff=float("nan"), lo=float("nan"), hi=float("nan"), passed=False, enough=False, lower=False, upper_below_0=False)
        return out
    apeX, apeT = c["ape"][X][aff], c["ape"][arm][aff]
    mX, mT = med(apeX, rd["median"]), med(apeT, rd["median"])
    scenes = c["f"]["scene"].values
    labs = sorted(set(scenes if rd["c1_boot"] == "cell" else scenes[aff]))
    pos = {l: i for i, l in enumerate(labs)}
    ci = np.array([pos[s] for s in scenes[aff]])
    cnt = draws(len(labs), rd["B"], rd["seed_scene"])
    diff = wmedian(cnt, ci, apeT, rd["median"]) - wmedian(cnt, ci, apeX, rd["median"])
    lo, hi = interval_of(diff, rd)
    enough, lower, below = n >= rd["min_affected"], bool(mT < mX), bool(hi < 0.0)
    out.update(median_X=mX, median_T=mT, diff=mT - mX, lo=lo, hi=hi, n_draws_empty=int(np.isnan(diff).sum()), n_scene_clusters=len(labs), enough=enough, lower=lower,
               upper_below_0=below, passed=bool(enough and lower and below))
    return out


def rule06(P: dict, rd: dict, arms=ARMS_T) -> dict:
    tol = rd["tol"]
    res = {}
    for arm in arms:
        X = arm[arm.index("(") + 1:-1]
        r = dict(cond1={}, cond2={}, cond3={})
        for cell in CELLS:
            r["cond1"][cell] = cond1_cell(P, cell, arm, rd)
            c = P["cell"][cell]
            mX, mT = med(c["ape"][X], rd["median"]), med(c["ape"][arm], rd["median"])
            aX, aT = float(np.mean(c["ape"][X])), float(np.mean(c["ape"][arm]))
            r["cond2"][cell] = dict(n=int(len(c["f"])), median_X=mX, median_T=mT, mean_X=aX, mean_T=aT, d_median=mT - mX, d_mean=aT - aX,
                                    passed=bool(mT <= mX + tol and aT <= aX + tol))
        for kind in ("G", "K"):
            v = P["val"][kind]
            dm = med(v["ape"][arm], rd["median"]) - med(v["ape"][X], rd["median"])
            dp = med(v["plate"][arm].values, rd["median"]) - med(v["plate"][X].values, rd["median"])
            r["cond2"]["val_" + kind] = dict(n_items=int(len(v["f"])), n_plates=int(len(v["plate"][arm])), d_median=dm, d_plate_median=dp, limit=rd["val_pts"],
                                             margin_median=rd["val_pts"] - dm, margin_plate=rd["val_pts"] - dp,
                                             passed=bool(dm <= rd["val_pts"] + tol and dp <= rd["val_pts"] + tol), n_affected_items=int(v["aff"][arm].sum()),
                                             n_affected_kept=int(v["aff_kept"][arm].sum()) if kind == "K" else None)
        for s in SENS:
            c = P["cell"]["K_" + s]
            aff = c["aff"][arm]
            n = int(aff.sum())
            worse = (c["ape"][arm][aff] - c["ape"][X][aff])
            nw = int((worse > rd["c3_pts"]).sum()) if rd["c3_strict"] else int((worse >= rd["c3_pts"]).sum())
            share = nw / n if n else 0.0
            r["cond3"]["K_" + s] = dict(n_affected=n, n_worse=nw, share=share, limit=rd["c3_share"], passed=bool(share <= rd["c3_share"] + tol),
                                        max_worsening=float(worse.max()) if n else float("nan"))
        r["c1_pass"] = all(r["cond1"][c]["passed"] for c in CELLS)
        r["c2_pass"] = all(v["passed"] for v in r["cond2"].values())
        r["c3_pass"] = all(v["passed"] for v in r["cond3"].values())
        r["holds"] = bool(r["c1_pass"] and r["c2_pass"] and r["c3_pass"])
        r["fail"] = [k for k, ok in (("c1", r["c1_pass"]), ("c2", r["c2_pass"]), ("c3", r["c3_pass"])) if not ok]
        res[arm] = r
    return res


# ------------------------------------------------------------------------------------------------------------------------ amendment A2: stage 2's five conditions (R0 is the reference)
def a2_cluster_labels(P: dict, rd: dict):
    """Cluster labels of the K FIT items of both sensor models for stage 2's condition 1, and the draws' seed."""
    unit = rd["a2_cluster"]
    seed = rd["a2_seed"] if rd["a2_seed"] is not None else (SEED_FAM if unit in ("family", "category", "item") else SEED_SCENE)
    lab = {}
    for s in SENS:
        f = P["cell"]["K_" + s]["f"]
        if unit == "family":
            lab[s] = f["family"].values
        elif unit == "scene":
            lab[s] = f["scene"].values
        elif unit == "category":
            lab[s] = f["true_name"].values
        elif unit == "item":
            lab[s] = (f["scene"] + "|" + f["gid"].astype(str)).values
        else:
            raise ValueError(unit)
    return lab, seed


def a2_score_point(P: dict, arm: str, rd: dict) -> float:
    return max(med(P["cell"]["K_" + s]["ape"][arm], rd["median"]) for s in SENS)


def a2_cond1(P: dict, arm: str, rd: dict, ref: str = "R0") -> dict:
    lab, seed = a2_cluster_labels(P, rd)
    labs = sorted(set(np.concatenate([lab[s] for s in SENS])))
    pos = {l: i for i, l in enumerate(labs)}
    cnt = draws(len(labs), rd["B"], seed)
    ds = {}
    for a in (arm, ref):
        per = []
        for s in SENS:
            ci = np.array([pos[x] for x in lab[s]])
            per.append(wmedian(cnt, ci, P["cell"]["K_" + s]["ape"][a], rd["median"]))
        ds[a] = np.maximum(per[0], per[1])
    diff = ds[arm] - ds[ref]
    lo, hi = interval_of(diff, rd)
    pt = a2_score_point(P, arm, rd) - a2_score_point(P, ref, rd)
    return dict(point=pt, lo=lo, hi=hi, margin=0.0 - hi, passed=bool(hi < 0.0), K=len(labs), seed=seed, B=rd["B"], score_arm=a2_score_point(P, arm, rd), score_ref=a2_score_point(P, ref, rd))


def a2_eval(P: dict, rd: dict, arms=ARMS_ALL) -> dict:
    tol, lim = rd["tol"], rd["a2_pts"]
    res = {}
    v = P["val"]["K"]
    for arm in arms:
        c = {}
        c["c1"] = a2_cond1(P, arm, rd)
        d2 = med(v["ape"][arm], rd["median"]) - med(v["ape"]["R0"], rd["median"])
        c["c2"] = dict(value=d2, margin=lim - d2, passed=bool(d2 <= lim + tol))
        d3 = {}
        for s in SENS:
            cc = P["cell"]["K_" + s]
            big = cc["f"]["Vg"].values >= 80.0 if rd["a2_band80"] == "ge" else cc["f"]["Vg"].values > 80.0
            d3[s] = med(cc["ape"][arm][big], rd["median"]) - med(cc["ape"]["R0"][big], rd["median"])
        c["c3"] = dict(value=d3, n_band={s: int((P["cell"]["K_" + s]["f"]["Vg"].values >= 80.0).sum()) for s in SENS}, margin=lim - max(d3.values()),
                       passed=bool(all(x <= lim + tol for x in d3.values())))
        s4, r4 = {}, {}
        for s in SENS:
            cc = P["cell"]["K_" + s]
            fnd = cc["f"]["found"].values == 1
            s4[s], r4[s] = abs(med(cc["sgn"][arm][fnd], rd["median"])), abs(med(cc["sgn"]["R0"][fnd], rd["median"]))
        c["c4"] = dict(value=s4, ref=r4, margin=min(r4[s] - s4[s] for s in SENS), passed=bool(all(s4[s] <= r4[s] + tol for s in SENS)))
        d5 = med(v["plate"][arm].values, rd["median"]) - med(v["plate"]["R0"].values, rd["median"])
        c["c5"] = dict(value=d5, margin=lim - d5, passed=bool(d5 <= lim + tol))
        c["fail"] = [k for k in ("c1", "c2", "c3", "c4", "c5") if not c[k]["passed"]]
        c["holds"] = not c["fail"]
        res[arm] = c
    return res


# ------------------------------------------------------------------------------------------------------------------------ expectations (a) to (f) of 0.8 (as revised for T2 by A3); (g) is the HOLD step
def expectations(data: Data, P: dict, rd: dict, r06: dict, a2: dict) -> dict:
    tab = P["table"].set_index("name")
    truth_names = set(data.G["ip"]["name"]) | set(data.G["val"]["name"])
    e = {}
    for lab, col in (("S", "in_S"), ("S2", "in_S2")):
        inn = sorted(n for n in truth_names if bool(tab.loc[n, col]))
        e[f"a_truth_names_in_{lab}"] = inn
        e[f"a_{lab}_equals_tortilla_chips_only"] = inn == ["tortilla chips"]
        e[f"a_bell_pepper_not_in_{lab}"] = not bool(tab.loc["bell pepper", col])
    tc = tab.loc["tortilla chips"]
    e["b_typical_thickness"] = dict(J1=tc["j1_typ"], J2=tc["j2_typ"], in_1p2_to_2p5=bool(all(1.2 <= x <= 2.5 for x in (tc["j1_typ"], tc["j2_typ"]))))
    c = {}
    for arm in ("T(C2)", "T2(C2)"):
        for s in SENS:
            cc = P["cell"]["G_" + s]
            chips = cc["f"]["family"].values == "Tortilla_Chips"
            c[f"{arm}/{SENS_NAME[s]}"] = dict(n_chips=int(chips.sum()), median_ape_chips_X=med(cc["ape"]["C2"][chips]), median_ape_chips_T=med(cc["ape"][arm][chips]),
                                              n_affected_chips=int((cc["aff"][arm] & chips).sum()), in_10_35=bool(10.0 <= med(cc["ape"][arm][chips]) <= 35.0))
    e["c_G_chips_median_ape"] = c
    e["c_T2C2_holds_in_10_35_both_sensors"] = bool(all(c[f"T2(C2)/{SENS_NAME[s]}"]["in_10_35"] for s in SENS))
    d = {}
    for s in SENS:
        cc = P["cell"]["K_" + s]
        f = cc["f"]
        chips = (f["family"].values == "Tortilla_Chips") & (f["found"].values == 1)
        nm = f["name"].values[chips]
        d[SENS_NAME[s]] = dict(n_true_chips_found=int(chips.sum()), share_name_in_S=float(np.mean([bool(tab.loc[n, "in_S"]) for n in nm])),
                               share_name_in_S2=float(np.mean([bool(tab.loc[n, "in_S2"]) for n in nm])), share_named_tortilla_chips=float(np.mean(nm == "tortilla chips")),
                               names=pd.Series(nm).value_counts().to_dict())
        for arm in ARMS_T:
            aff = cc["aff"][arm]
            notchip = float(np.mean(f["family"].values[aff] != "Tortilla_Chips")) if aff.sum() else float("nan")
            d[SENS_NAME[s]][f"share_affected_not_chips/{arm}"] = notchip
            d[SENS_NAME[s]][f"n_affected/{arm}"] = int(aff.sum())
    e["d_K_chips"] = d
    e["d_orig_ge_80pct_in_S"] = bool(all(d[SENS_NAME[s]]["share_name_in_S"] >= 0.8 for s in SENS))
    e["d_rev_named_tc_50_75"] = bool(all(0.5 <= d[SENS_NAME[s]]["share_named_tortilla_chips"] <= 0.75 for s in SENS))
    e["d_rev_in_S2_50_75"] = bool(all(0.5 <= d[SENS_NAME[s]]["share_name_in_S2"] <= 0.75 for s in SENS))
    e["d_rev_not_chips_le_15pct_T2"] = bool(all(d[SENS_NAME[s]][f"share_affected_not_chips/{a}"] <= 0.15 for s in SENS for a in ("T2(C1)", "T2(C2)")))
    ee = {}
    for X in ("C1", "C2"):
        for s in SENS:
            cc = P["cell"]["K_" + s]
            arm = f"T2({X})"
            ee[f"{arm}/{SENS_NAME[s]}"] = dict(mean_fall=float(np.mean(cc["ape"][X]) - np.mean(cc["ape"][arm])), median_fall=med(cc["ape"][X]) - med(cc["ape"][arm]),
                                               mean_fall_in_4_14=bool(4 <= np.mean(cc["ape"][X]) - np.mean(cc["ape"][arm]) <= 14),
                                               median_fall_in_0p3_2=bool(0.3 <= med(cc["ape"][X]) - med(cc["ape"][arm]) <= 2.0))
    e["e_K_fit_falls_T2"] = ee
    e["e_T2_hold_by_rule06"] = {a: r06[a]["holds"] for a in ("T2(C1)", "T2(C2)")}
    e["e_all_falls_in_range"] = bool(all(v["mean_fall_in_4_14"] and v["median_fall_in_0p3_2"] for v in ee.values()))
    f_ = {}
    for arm in ARMS_T:
        for kind in ("G", "K"):
            v = P["val"][kind]
            f_[f"{arm}/{kind}"] = dict(n_affected_scored_items=int(v["aff"][arm].sum()), n_affected_kept_items=int(v["aff_kept"][arm].sum()) if kind == "K" else None)
    e["f_validation_affected"] = f_
    e["f_T2_at_most_3"] = bool(all(max(x for x in v.values() if x is not None) <= 3 for k, v in f_.items() if k.startswith("T2")))
    return e


# ------------------------------------------------------------------------------------------------------------------------ self checks
def selfchecks() -> dict:
    rng = np.random.default_rng(7)
    res = {}
    # 1. the weighted median against a brute-force resampling, for the three median methods, with ties
    n, K, B = 40, 7, 60
    cl = rng.integers(0, K, size=n)
    vals = np.round(rng.normal(size=n) * 3, 1)
    idx = rng.integers(0, K, size=(B, K))
    cnt = np.bincount((idx + np.arange(B)[:, None] * K).ravel(), minlength=B * K).reshape(B, K).astype(np.int32)
    for m in ("linear", "lower", "higher"):
        a, b = wmedian(cnt, cl, vals, m), brute_median_draws(idx, cl, vals, m)
        res[f"wmedian_vs_brute_{m}"] = bool(np.allclose(a, b, equal_nan=True, rtol=0, atol=1e-12))
    # 2. empty multiset: a cluster that no item belongs to is drawn only
    cnt2 = np.zeros((3, 4), np.int32)
    cnt2[:, 3] = 4
    res["wmedian_empty_is_nan"] = bool(np.isnan(wmedian(cnt2, np.array([0, 1, 2]), np.array([1.0, 2.0, 3.0]))).all())
    # 3. the unit of the cap by hand: a sheet of 20 cm2 and 2 mm is 20 cm2 x 0.2 cm = 4 cm3 = 4 mL; A t / 10 with A in cm2 and t in mm
    res["cap_unit_hand_example_20cm2_2mm_is_4mL"] = bool(abs(20.0 * 2.0 / 10.0 - 4.0) < 1e-12)
    res["size_unit_hand_example_L100mm_gives_100cm2"] = bool(abs(100.0 ** 2 / 100.0 - 100.0) < 1e-12)       # a 100 mm piece fits in 10 cm x 10 cm = 100 cm2
    # 4. the draws are the declared ones
    c = draws(5, 10, 123)
    ref = np.random.default_rng(123).integers(0, 5, size=(10, 5))
    res["draws_equal_declared_generator"] = bool(all((np.bincount(ref[b], minlength=5) == c[b]).all() for b in range(10)))
    # 5. blend: floor and weights
    res["blend_equal_weights_is_geometric_mean"] = bool(abs(blend(4.0, 9.0, 0.5)[()] - 6.0) < 1e-12)
    res["blend_floor_1ml"] = bool(abs(blend(0.2, 8.0, 0.75)[()] - 8.0 ** 0.25) < 1e-12)
    return res


def brute_a2_cond1(P: dict, arm: str, rd: dict, ref: str = "R0") -> dict:
    """Stage 2's condition 1 by plain resampling (a loop over the draws, numpy.median of the repeated items), to check wmedian and the interval."""
    lab, seed = a2_cluster_labels(P, rd)
    labs = sorted(set(np.concatenate([lab[s] for s in SENS])))
    pos = {l: i for i, l in enumerate(labs)}
    K, B = len(labs), rd["B"]
    idx = np.random.default_rng(seed).integers(0, K, size=(B, K))
    mem = {s: [np.flatnonzero(np.array([pos[x] for x in lab[s]]) == k) for k in range(K)] for s in SENS}
    ape = {s: {a: P["cell"]["K_" + s]["ape"][a] for a in (arm, ref)} for s in SENS}
    d = np.empty(B)
    for b in range(B):
        sc = {}
        for a in (arm, ref):
            sc[a] = max(np.median(ape[s][a][np.concatenate([mem[s][k] for k in idx[b]])]) for s in SENS)
        d[b] = sc[arm] - sc[ref]
    lo, hi = np.percentile(d, [rd["lo_pct"], rd["hi_pct"]], method=rd["pct"])
    fast = a2_cond1(P, arm, rd, ref)
    return dict(brute_lo=float(lo), brute_hi=float(hi), fast_lo=fast["lo"], fast_hi=fast["hi"], max_abs_diff=float(max(abs(lo - fast["lo"]), abs(hi - fast["hi"]))))


def brute_cond1_cell(P: dict, cell: str, arm: str, rd: dict) -> dict:
    """Rule 0.6 condition 1 of one cell by plain resampling of the scenes."""
    c = P["cell"][cell]
    X = arm[arm.index("(") + 1:-1]
    aff = c["aff"][arm]
    scenes = c["f"]["scene"].values
    labs = sorted(set(scenes))
    pos = {l: i for i, l in enumerate(labs)}
    K, B = len(labs), rd["B"]
    idx = np.random.default_rng(rd["seed_scene"]).integers(0, K, size=(B, K))
    ci = np.array([pos[x] for x in scenes[aff]])
    mem = [np.flatnonzero(ci == k) for k in range(K)]
    aT, aX = c["ape"][arm][aff], c["ape"][X][aff]
    d = np.full(B, np.nan)
    for b in range(B):
        sel = np.concatenate([mem[k] for k in idx[b]])
        if sel.size:
            d[b] = np.median(aT[sel]) - np.median(aX[sel])
    lo, hi = np.nanpercentile(d, [rd["lo_pct"], rd["hi_pct"]], method=rd["pct"])
    fast = cond1_cell(P, cell, arm, rd)
    return dict(brute_lo=float(lo), brute_hi=float(hi), fast_lo=fast["lo"], fast_hi=fast["hi"], max_abs_diff=float(max(abs(lo - fast["lo"]), abs(hi - fast["hi"]))))


def hand_example(P: dict, rd: dict) -> dict:
    """One affected item of K_ip under T2(C1), recomputed with plain Python floats from the table row and the raw columns."""
    c = P["cell"]["K_ip"]
    i = int(np.flatnonzero(c["aff"]["T2(C1)"])[0])
    f = c["f"].iloc[i]
    row = P["table"].set_index("name").loc[f["name"]]
    A, h, V = float(f["A"]), float(f["h"]), float(c["vol"]["C1"][i])
    t, H, L = float(row["t"]), float(row["H"]), float(row["L"])
    cap_ml = A * t / 10.0                            # cm2 x (mm / 10 = cm) = cm3 = mL
    cap_by_geometry = A * (t * 0.1)                  # the same sheet written as a footprint (cm2) times a thickness converted to cm
    T = min(V, cap_ml) if (h <= H and A <= L * L / 100.0) else V
    return dict(scene=f["scene"], chain_name=f["name"], A_cm2=A, h_mm=h, V_C1_ml=V, t_mm=t, H_mm=H, L_mm=L, cap_ml=cap_ml, cap_by_geometry_ml=cap_by_geometry,
                size_conditions=dict(h_le_H=bool(h <= H), A_le_L2_over_100=bool(A <= L * L / 100.0), L2_over_100_cm2=L * L / 100.0), T_ml=T,
                T_equals_pipeline=bool(abs(T - c["vol"]["T2(C1)"][i]) < 1e-12), cap_unit_agrees=bool(abs(cap_ml - cap_by_geometry) < 1e-12))


def stamp(what: str, t0: float, extra=None) -> dict:
    files = [THIN / "prior_answers.jsonl", THIN / "names.csv", THIN / "prior_table.csv", S3D / "rows_slim3.csv.gz", S2D / "rows_chain.csv.gz", HOLD_FILE,
             S2D / "tv_rows_val.csv", S2D / "tv_rows_s1_main.csv", S2D / "tv_rows_s1_v3b.csv"]
    d = dict(what=what, python=platform.python_version(), numpy=np.__version__, pandas=pd.__version__, seconds=round(time.time() - t0, 1),
             sha256={str(p.relative_to(REPO)): sha256_file(p) for p in files}, tool_sha256=sha256_file(Path(__file__)))
    if extra:
        d.update(extra)
    return d


# ------------------------------------------------------------------------------------------------------------------------ table comparison with the frozen table
def compare_with_frozen(tab: pd.DataFrame) -> dict:
    fz = pd.read_csv(THIN / "prior_table.csv", keep_default_na=False, na_values=[""])
    res = dict(frozen_sha256=sha256_file(THIN / "prior_table.csv"), frozen_sha256_expected=FROZEN_TABLE_SHA)
    res["sha256_matches_declared"] = res["frozen_sha256"] == FROZEN_TABLE_SHA
    res["n_names_mine"], res["n_names_frozen"] = int(len(tab)), int(len(fz))
    m = tab.merge(fz, on="name", how="outer", suffixes=("", "_fz"), indicator=True)
    res["names_only_in_one"] = int((m["_merge"] != "both").sum())
    m = m[m["_merge"] == "both"]
    res["sources_equal"] = bool((m["sources"] == m["sources_fz"]).all())
    bools = {"in_S": "in_S_fz", "in_Sany": "in_S_any"}
    for mine, theirs in bools.items():
        a = m[mine].astype(bool)
        b = m[theirs].astype(str).str.lower().eq("true")
        res[f"{mine}_mismatch_names"] = sorted(m.loc[a != b, "name"].tolist())
    for p in ("j1", "j2"):
        for mine, theirs, kind in (("sheet", "sheet", "b"), ("air", "air_under", "b"), ("low", "thk_low", "n"), ("typ", "thk_typ", "n"), ("high", "thk_high", "n"), ("dim", "dim_mm", "n"),
                                   ("ht", "height_mm", "n"), ("conf", "confidence", "n")):
            a, b = m[f"{p}_{mine}"], m[f"{p}_{theirs}"]
            if kind == "b":
                bad = a.astype(bool) != b.astype(str).str.lower().eq("true")
            else:
                bn = pd.to_numeric(b, errors="coerce")
                an = pd.to_numeric(a, errors="coerce")
                if mine == "conf":
                    an = an.fillna(0.0)
                    bn = bn.fillna(0.0)
                bad = ~((an.isna() & bn.isna()) | ((an - bn).abs() <= 1e-9 * bn.abs().clip(lower=1.0)))
            res[f"{p}_{mine}_mismatches"] = int(bad.sum())
    ins = m["in_S"].astype(bool)
    mx = {}
    for mine, theirs in (("t", "t_mm"), ("H", "H_mm"), ("L", "L_mm")):
        a, b = pd.to_numeric(m.loc[ins, mine]), pd.to_numeric(m.loc[ins, theirs], errors="coerce")
        mx[mine] = float(((a - b).abs() / b.abs()).max()) if len(a) else float("nan")
    res["max_rel_diff_tHL_on_S"] = mx
    res["S_names"] = sorted(tab.loc[tab["in_S"], "name"])
    res["S2_names"] = sorted(tab.loc[tab["in_S2"], "name"])
    res["Sany_names"] = sorted(tab.loc[tab["in_Sany"], "name"])
    res["S2_minus_S"] = sorted(set(res["S2_names"]) - set(res["S_names"]))
    res["answers_with_sheet_true_and_a_missing_number"] = int(sum(1 for j in ("j1", "j2") for r in tab.itertuples(index=False)
                                                                  if getattr(r, f"{j}_sheet") and any(getattr(r, f"{j}_{f}") is None or pd.isna(getattr(r, f"{j}_{f}")) for f in ("low", "typ", "high", "dim", "ht"))))
    return res


# ------------------------------------------------------------------------------------------------------------------------ commands
def cmd_run(out: Path) -> int:
    t0 = time.time()
    out.mkdir(parents=True, exist_ok=True)
    rd = dict(DEFAULT_RD)
    sc = selfchecks()
    assert all(sc.values()), sc
    data = Data()
    P = prepare(data, rd)
    r06 = rule06(P, rd)
    a2 = a2_eval(P, rd)
    ex = expectations(data, P, rd, r06, a2)
    tabc = compare_with_frozen(P["table"])
    write_csv(out / "own_table.csv", P["table"])
    dump_json(out / "own_table_check.json", tabc)
    sc["brute_a2_cond1_T2(C1)"] = brute_a2_cond1(P, "T2(C1)", rd)
    sc["brute_a2_cond1_C1"] = brute_a2_cond1(P, "C1", rd)
    sc["brute_cond1_cell"] = {f"{arm}/{cell}": brute_cond1_cell(P, cell, arm, rd) for arm in ("T2(C1)", "T2(C2)") for cell in CELLS}
    sc["hand_example"] = hand_example(P, rd)
    sc["brute_max_abs_diff_all"] = max([sc["brute_a2_cond1_T2(C1)"]["max_abs_diff"], sc["brute_a2_cond1_C1"]["max_abs_diff"]] + [v["max_abs_diff"] for v in sc["brute_cond1_cell"].values()])
    dump_json(out / "own_selfchecks.json", sc)
    dump_json(out / "own_loader.json", data.acct)
    dump_json(out / "own_rule06.json", r06)
    dump_json(out / "own_a2.json", a2)
    dump_json(out / "own_expectations.json", ex)
    # per-item files
    for kind, cells in (("G", ("G_ip", "G_v3b")), ("K", ("K_ip", "K_v3b"))):
        parts = []
        for cell in cells:
            c = P["cell"][cell]
            d = c["f"][[x for x in ("cell", "scene", "gid", "family", "name", "found", "Vg", "A", "h") if x in c["f"]]].copy()
            d.insert(0, "cellkey", cell)
            for a, v in c["vol"].items():
                d["V_" + a] = v
            for a, v in c["ape"].items():
                d["ape_" + a] = v
            for a, v in c["aff"].items():
                d["aff_" + a] = v.astype(int)
            for a in ARMS_T:
                d["inclass_" + a] = c["inc"][a].astype(int)
                d["sizeok_" + a] = c["sz"][a].astype(int)
            parts.append(d)
        pd.concat(parts, ignore_index=True).to_csv(out / f"own_items_{kind}.csv.gz", index=False, float_format="%.12g")
    pl = []
    for kind in ("G", "K"):
        v = P["val"][kind]
        d = pd.DataFrame({a: x for a, x in v["plate"].items()})
        d.insert(0, "kind", kind)
        pl.append(d.reset_index().rename(columns={"index": "scene"}))
    write_csv(out / "own_plates_val.csv", pd.concat(pl, ignore_index=True))
    store: dict = {}
    flatten("rule06", r06, store)
    flatten("a2", a2, store)
    flatten("expectations", ex, store)
    flatten("table", {k: v for k, v in tabc.items()}, store)
    write_csv(out / "own_numbers.csv", pd.DataFrame(sorted(store.items()), columns=["key", "value"]))
    dump_json(out / "own_stamp.json", stamp("run", t0, dict(readings=rd)))
    # a one-screen summary
    for arm in ARMS_T:
        r = r06[arm]
        print(f"{arm:8s} rule06 holds={r['holds']!s:5s} fail={r['fail']}  n_aff=" + ", ".join(f"{c}:{r['cond1'][c]['n_affected']}" for c in CELLS))
    for arm in ARMS_ALL:
        c = a2[arm]
        print(f"{arm:8s} A2 holds={c['holds']!s:5s} fail={c['fail']}  c1 point={c['c1']['point']:.3f} [{c['c1']['lo']:.3f}, {c['c1']['hi']:.3f}]")
    print("seconds", round(time.time() - t0, 1))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "knife", "hold"])
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    out = Path(a.out)
    if a.cmd == "run":
        return cmd_run(out)
    if a.cmd == "knife":
        from importlib import import_module  # noqa: F401  (the knife-edge runs live in the same file below once written)
        return cmd_knife(out)  # noqa: F821
    return cmd_hold(out)  # noqa: F821


if __name__ == "__main__":
    sys.exit(main())
