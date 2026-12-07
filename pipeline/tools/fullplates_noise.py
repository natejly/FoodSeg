#!/usr/bin/env python3
"""docs/FULL_PLATES_NOISE.md: the scan's noise estimate and the two volume estimators, an exploratory read-out (the tables T1 to T6 of the planner's note, section 0.4 of the document).

Descriptive tables over rows that stages 1 and 3 of docs/FULL_PLATES.md already scored.  Nothing is fitted, selected or proposed here; no HOLD row and no row of the older development plates (set D) is
read after the load, and no number of the document is typed by hand (the blocks are generated; the sentences are checked against them).

    python3 pipeline/tools/fullplates_noise.py run        writes results/fullplates/noise/*.csv, SOURCES.json and NOISE_TABLES.md and pastes the blocks into docs/FULL_PLATES_NOISE.md
    python3 pipeline/tools/fullplates_noise.py readings   pastes only the generated 'readings' block into the document (done before any table exists)
    python3 pipeline/tools/fullplates_noise.py check      the bytes of the planner's note, the pasted blocks against NOISE_TABLES.md, the numbers of the prose against the blocks

`run` refuses to start if this file or its test file has uncommitted changes (the tool is committed before it is run on the real rows).  Tests: pipeline/tests/test_fullplates_noise.py (hand-made rows).
The blend is eval.voldial_r2a.log_blend, the function that defined C1; numpy / pandas only otherwise.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "pipeline"))

from eval.voldial_common import check_scene  # noqa: E402
from eval.voldial_r2a import log_blend  # noqa: E402

# ------------------------------------------------------------------ inputs, outputs
ROWS = REPO / "results/fullplates/stage3/rows_slim3.csv.gz"
REAL3 = REPO / "results/fullplates/stage3/real_cells3.csv"
REAL_PUB = REPO / "results/sizepolicy/real_cells.csv"
CHAIN = REPO / "results/realsession/a3_tv_rehearsal/three_volumes.csv"
HOLD_LIST = REPO / "results/frozen2/hold_families.txt"
OUT = REPO / "results/fullplates/noise"
DOC = REPO / "docs/FULL_PLATES_NOISE.md"
CODE_FILES = ("pipeline/tools/fullplates_noise.py", "pipeline/tests/test_fullplates_noise.py")
NOTE_SHA256 = "3c72d60fe9f90b10b43f90fab23f53a561c5b132ba25aaaf3f9b977cd49b96d2"     # the planner's note, the first NOTE_BYTES bytes of the document
NOTE_BYTES = 5746

# ------------------------------------------------------------------ the declared constants (note 0.3, 0.4) and the worker's readings (the block `readings`)
ARMS = ("R0", "CV", "C2", "C1")
PICK_ARMS = ("CV", "C2", "C1")                 # T4: the arms a bin may pick; a tie goes to the earlier one
W_C1 = 0.75                                    # C1 = exp(0.75 ln F(Vp) + 0.25 ln F(Vc)), F(v) = max(v, 1 mL), eval.voldial_r2a.log_blend(Vp, Vc, 0.75)
SENSOR_NAMES = {"ip": "iphone_v2", "v3b": "lidar_v3b"}
USE_SETS = ("A", "B", "C")                     # the strict row rule: hold == 0 and one of these sets (set D, the older development plates, is dropped)
H_FLOOR_MM = 1.0                               # r = sigma / max(h, 1 mm)
FEW_ITEMS = 5                                  # a bin with fewer items is marked "few"
SIGMA_EDGES = (0.0, 3.0, 4.5, 6.0, 8.0, 10.0, 12.0)                              # T2, the last bin [12, inf) is open
R_EDGES = (0.0, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 0.7, 1.0)                   # T3, the last bin [1, inf) is open
SIGMA_LOW_MM, SIGMA_GATE_MM = 4.5, 12.0        # the shares before T2: sigma <= 4.5, sigma > 12 (12 mm is the gate's limit)
QUANTILES = (5, 25, 50, 75, 95)
SLOPE_SIGMA_MAX = 12.0                         # T5: items with sigma below this (strict)
BOOT_B, BOOT_SEED = 2000, 20261207             # T5
REAL_WINDOW_MM, REAL_MIN_ML = 0.3, 60.0        # T6: |sigma - sigma_real| <= 0.3 mm (closed), true volume >= 60 mL
TOL = 1e-9                                     # a comparison at a limit is inclusive with this tolerance (as in the size-policy study)
SMALL_BANDS = (("<10", 0.0, 10.0), ("10-20", 10.0, 20.0))                        # T1, by TRUE volume in mL
CELL_ORDER = ("A_T0_ip", "A_T2_ip", "A_T2_v3b", "B_T0_ip", "B_T2_ip", "B_T0_v3b", "B_T2_v3b", "C_T2_ip", "C_R2_ip", "C_R3_ip")
SETS = (                                       # (name, sets, captures, sensor); "train set only" of the note is read as B for both T0 sets
    ("FIT T2 iphone_v2", ("A", "B"), ("T2",), "ip"),
    ("FIT T2 lidar_v3b", ("A", "B"), ("T2",), "v3b"),
    ("FIT T0 iphone_v2", ("B",), ("T0",), "ip"),
    ("FIT T0 lidar_v3b", ("B",), ("T0",), "v3b"),
    ("validation T2", ("C",), ("T2",), "ip"),
    ("validation repeats", ("C",), ("R2", "R3"), "ip"),
)
SET_NAMES = tuple(s[0] for s in SETS)
HEADROOM_SETS = ("FIT T2 iphone_v2", "FIT T2 lidar_v3b", "validation T2")      # T4
VARIANTS = (("sigma_bins", "sigma bins of T2"), ("r_bins", "r bins of T3"), ("sigma_deciles", "deciles of sigma"), ("r_deciles", "deciles of r"))
THICKNESS_Y = (("d_c", "dc"), ("d_p", "dp"), ("Delta", "delta"))                   # T5
BLOCK_NAMES = ("readings", "rows_noise", "t1", "t2_cells", "t2", "t3", "t3b_sigma", "t3b_r", "t4", "t5", "t6_cells", "t6_shift", "t6_chain")      # the generated blocks, in document order

READ_COLS = ("celltag", "set", "capture", "sensor", "scene", "item_id", "family", "hold", "scored", "n_gt", "true_vol_ml", "geom_vol_ml", "dual_v_stock", "dual_v_carve", "dual_v_plane",
             "dual_path_plane", "f_footprint_cm2", "height_med_mm", "dual_sigma_mm")
STR_COLS = ("celltag", "set", "capture", "sensor", "scene", "family")
FINITE_COLS = ("true_vol_ml", "dual_v_stock", "dual_v_carve", "dual_v_plane", "f_footprint_cm2", "height_med_mm", "dual_sigma_mm")
REAL3_COLS = ("scan", "item", "truth_ml", "vs", "vc", "vp", "area_cm2", "sigma_mm")
REAL_PUB_COLS = ("scan", "item", "truth_ml", "vs", "vc", "vp", "hmed")
CHAIN_COLS = ("order", "scan_folder", "food_name", "vol_truth_ml", "stock_ml", "carve_ml", "plane_ml", "sigma_mm", "footprint_cm2", "height_med_mm", "err_stock_pct", "err_carve_pct",
              "err_plane_pct", "status", "valid_volume", "scan_valid")


def _fail(msg: str):
    raise SystemExit("REFUSED: " + msg)


# ------------------------------------------------------------------ small numerics
def ape(v, vt):
    vt = np.asarray(vt, float)
    return 100.0 * np.abs(np.asarray(v, float) - vt) / vt


def signed(v, vt):
    vt = np.asarray(vt, float)
    return 100.0 * (np.asarray(v, float) - vt) / vt


def thickness(v, ref, area_cm2):
    """10 (V - ref) / A in mm for V and ref in mL (cm^3) and A in cm^2: d_c = thickness(Vc, Vt, A), d_p = thickness(Vp, Vt, A), Delta = thickness(Vc, Vp, A)."""
    return 10.0 * (np.asarray(v, float) - np.asarray(ref, float)) / np.asarray(area_cm2, float)


def arm_volumes(vs, vc, vp) -> dict:
    """R0 = Vs, CV = Vc, C2 = Vp (all three unfloored) and C1 = eval.voldial_r2a.log_blend(Vp, Vc, 0.75)."""
    vs, vc, vp = (np.asarray(x, float) for x in (vs, vc, vp))
    return {"R0": vs, "CV": vc, "C2": vp, "C1": log_blend(vp, vc, W_C1)}


def bin_index(x, edges) -> np.ndarray:
    """Bin of each value for the bins [e0, e1), [e1, e2), ..., [e_last, inf): closed on the left, open on the right, the last bin open.  A value below e0 (or NaN) is an error."""
    x, e = np.asarray(x, float), np.asarray(edges, float)
    if np.isnan(x).any() or (x < e[0]).any():
        raise ValueError("a value is NaN or below the first edge of the bins")
    return np.searchsorted(e, x, side="right") - 1


def decile_edges(x) -> np.ndarray:
    """The nine interior deciles (numpy quantile, linear interpolation) of the values."""
    return np.quantile(np.asarray(x, float), [k / 10 for k in range(1, 10)])


def decile_index(x, edges) -> np.ndarray:
    """Decile 0 to 9 of each value: left-closed, an item on an edge goes to the upper decile, the last decile is open."""
    return np.searchsorted(np.asarray(edges, float), np.asarray(x, float), side="right")


def g(x) -> str:
    return f"{x:g}"


def fixed_bins(edges) -> list:
    """[{bin, lo, hi}] of the bins given by `edges`; the last bin is [e_last, inf)."""
    e = list(edges)
    out = [{"bin": f"[{g(e[k])}, {g(e[k + 1])})", "lo": float(e[k]), "hi": float(e[k + 1])} for k in range(len(e) - 1)]
    out.append({"bin": f"[{g(e[-1])}, inf)", "lo": float(e[-1]), "hi": float("inf")})
    return out


def decile_bins(x, nd: int) -> tuple:
    """(spec, index) of the deciles of the values x: spec = [{bin, lo, hi}] D1 to D10 (the first starts at the smallest value, the last ends at the largest), index = decile of each value."""
    x = np.asarray(x, float)
    if len(x) == 0:
        return [{"bin": f"D{k + 1}", "lo": float("nan"), "hi": float("nan")} for k in range(10)], np.zeros(0, dtype=int)
    e = decile_edges(x)
    lo = [float(x.min())] + [float(v) for v in e]
    hi = [float(v) for v in e] + [float(x.max())]
    spec = [{"bin": f"D{k + 1} [{lo[k]:.{nd}f}, {hi[k]:.{nd}f}{']' if k == 9 else ')'}", "lo": lo[k], "hi": hi[k]} for k in range(10)]
    return spec, decile_index(x, e)


# ------------------------------------------------------------------ rows: the strict row rule first, then the usable rows of stages 1 and 3
def read_rows(path) -> pd.DataFrame:
    return pd.read_csv(path, usecols=list(READ_COLS), low_memory=False, float_precision="round_trip", dtype={c: str for c in STR_COLS})


def apply_row_rule(raw: pd.DataFrame) -> pd.DataFrame:
    """THE ROW RULE, applied before anything else is computed or checked: only rows with hold == 0 of the sets A, B and C survive (the HOLD rows and the older development plates, set D, are dropped);
    nothing of a dropped row is looked at again."""
    keep = (raw["hold"] == 0) & raw["set"].isin(USE_SETS)
    return raw.loc[keep].reset_index(drop=True)


def usable_mask(df: pd.DataFrame) -> np.ndarray:
    """The usable rows of stages 1 and 3 (eval.size_policy_study.usable): scored, one ground-truth owner, finite stock volume, true volume above 1 mL."""
    stock, true = df["geom_vol_ml"].to_numpy(float), df["true_vol_ml"].to_numpy(float)
    return (df["scored"].astype(bool).to_numpy() & np.isfinite(stock) & np.isfinite(true) & (true > 1.0) & (pd.to_numeric(df["n_gt"], errors="coerce").to_numpy() == 1))


def validate_rows(kept: pd.DataFrame, hold_families=None) -> tuple:
    """(use, info): the usable rows among the kept ones, and the checks.  Every input of the tables must be finite, the footprint and sigma positive, the gate path 0 or 1, the key unique, sigma and the
    path constant inside a plate, no scene in the second sealed set, dual_v_stock equal to stage 1's stock volume geom_vol_ml, and (given the list) no row of a HOLD family."""
    use = kept.loc[usable_mask(kept)].reset_index(drop=True)
    for c in FINITE_COLS:
        if not np.isfinite(use[c].to_numpy(float)).all():
            raise ValueError(f"non-finite {c} among the rows used: nothing is imputed")
    if (use["f_footprint_cm2"].to_numpy(float) <= 0).any() or (use["dual_sigma_mm"].to_numpy(float) <= 0).any():
        raise ValueError("a footprint or a sigma that is not positive")
    if not set(use["dual_path_plane"].unique().tolist()) <= {0, 1}:
        raise ValueError("dual_path_plane must be 0 or 1")
    if use.duplicated(["celltag", "scene", "item_id"]).any():
        raise ValueError("duplicate (cell, scene, item) rows")
    for sc in sorted(set(use["scene"].astype(str))):
        check_scene(sc)
    plate = use.groupby(["celltag", "scene"], sort=False)
    if (plate["dual_sigma_mm"].nunique() > 1).any():
        raise ValueError("sigma is not constant inside a plate")
    if (plate["dual_path_plane"].nunique() > 1).any():
        raise ValueError("the gate path is not constant inside a plate")
    diff = float(np.abs(use["geom_vol_ml"].to_numpy(float) - use["dual_v_stock"].to_numpy(float)).max()) if len(use) else 0.0
    if diff > TOL:
        raise ValueError(f"dual_v_stock differs from stage 1's stock volume geom_vol_ml by up to {diff}")
    if hold_families is not None and set(use["family"].dropna().astype(str)) & set(map(str, hold_families)):
        raise ValueError("a row of a HOLD family is among the rows used")
    by_cell = use.groupby("celltag").agg(rows=("item_id", "size"), plates=("scene", "nunique"))
    info = {"rows_kept_by_rule": int(len(kept)), "rows_unusable_dropped": int(len(kept) - len(use)), "rows_used": int(len(use)), "stock_identity_max_abs_diff": diff,
            "rows_by_cell": {k: int(v) for k, v in by_cell["rows"].items()}, "plates_by_cell": {k: int(v) for k, v in by_cell["plates"].items()},
            "plates_used": int(plate.ngroups), "scenes_used": int(use["scene"].nunique())}
    return use, info


def read_hold_families(path) -> list:
    return [ln.strip() for ln in Path(path).read_text().splitlines() if ln.strip()]


def load_rows(path, hold_families=None) -> tuple:
    """(use, info): read the rows file, apply the row rule at once, then validate the rows that remain."""
    raw = read_rows(path)
    n_file = int(len(raw))
    kept = apply_row_rule(raw)
    del raw
    use, info = validate_rows(kept, hold_families)
    info["rows_in_file"] = n_file
    return use, info


def prepare(use: pd.DataFrame) -> pd.DataFrame:
    """Per-item quantities: the four arms' APE and signed error, d_c, d_p, Delta (mm), r = sigma / max(h, 1 mm), the plate key (cell|scene) and the plate's gate path."""
    vt, A = use["true_vol_ml"].to_numpy(float), use["f_footprint_cm2"].to_numpy(float)
    h, sigma = use["height_med_mm"].to_numpy(float), use["dual_sigma_mm"].to_numpy(float)
    arms = arm_volumes(use["dual_v_stock"], use["dual_v_carve"], use["dual_v_plane"])
    d = pd.DataFrame({"cell": use["celltag"].astype(str).to_numpy(), "set": use["set"].astype(str).to_numpy(), "capture": use["capture"].astype(str).to_numpy(),
                      "sensor": use["sensor"].astype(str).to_numpy(), "scene": use["scene"].astype(str).to_numpy(), "family": use["family"].fillna("(none)").astype(str).to_numpy(),
                      "item_id": use["item_id"].to_numpy()})
    d["plate"] = d["cell"] + "|" + d["scene"]
    d["vt"], d["A"], d["h"], d["sigma"] = vt, A, h, sigma
    d["r"] = sigma / np.maximum(h, H_FLOOR_MM)
    d["plane"] = use["dual_path_plane"].to_numpy(int) == 1
    for a in ARMS:
        d[f"ape_{a}"] = ape(arms[a], vt)
        d[f"sgn_{a}"] = signed(arms[a], vt)
    d["dc"] = thickness(arms["CV"], vt, A)
    d["dp"] = thickness(arms["C2"], vt, A)
    d["delta"] = thickness(arms["CV"], arms["C2"], A)
    return d


def select_set(d: pd.DataFrame, spec) -> pd.DataFrame:
    """The rows of one set of T2: (name, sets, captures, sensor)."""
    _, sets, caps, sensor = spec
    return d[d["set"].isin(sets) & d["capture"].isin(caps) & (d["sensor"] == sensor)].reset_index(drop=True)


def set_spec(name: str):
    return next(s for s in SETS if s[0] == name)


def set_cells(spec) -> list:
    """The cell tags that make up a set: {set}_{capture}_{sensor}."""
    return [f"{s}_{c}_{spec[3]}" for s in spec[1] for c in spec[2]]


def cells_of(d: pd.DataFrame) -> list:
    cells = set(d["cell"])
    return [c for c in CELL_ORDER if c in cells] + sorted(cells - set(CELL_ORDER))


# ------------------------------------------------------------------ statistics of a line
def line_stats(d: pd.DataFrame, extra: bool = False) -> dict:
    """items, plates (distinct plates with an item in the line, once each), few, the share of those plates on the plane path (%), the median APE of the four arms (%), the signed medians of CV and C2 (%),
    the medians of d_c, d_p, Delta (mm) and of Vt (mL); with `extra` the medians of sigma and h and the difference CV - C2 of the median APEs.  An empty line has NaN statistics."""
    n = int(len(d))
    out = {"items": n, "plates": int(d["plate"].nunique()), "few": bool(n < FEW_ITEMS)}
    keys = (["plane_share_pct"] + [f"ape_{a}" for a in ARMS] + ["signed_CV", "signed_C2", "d_c_mm", "d_p_mm", "delta_mm", "vt_ml"] + (["sigma_mm", "h_mm", "cv_minus_c2_pp"] if extra else []))
    if n == 0:
        out.update({k: float("nan") for k in keys})
        return out
    out["plane_share_pct"] = 100.0 * float(d.groupby("plate", sort=False)["plane"].first().mean())
    for a in ARMS:
        out[f"ape_{a}"] = float(np.median(d[f"ape_{a}"].to_numpy()))
    out["signed_CV"], out["signed_C2"] = float(np.median(d["sgn_CV"].to_numpy())), float(np.median(d["sgn_C2"].to_numpy()))
    out["d_c_mm"], out["d_p_mm"], out["delta_mm"] = (float(np.median(d[c].to_numpy())) for c in ("dc", "dp", "delta"))
    out["vt_ml"] = float(np.median(d["vt"].to_numpy()))
    if extra:
        out["sigma_mm"], out["h_mm"] = float(np.median(d["sigma"].to_numpy())), float(np.median(d["h"].to_numpy()))
        out["cv_minus_c2_pp"] = out["ape_CV"] - out["ape_C2"]
    return out


def bin_table(d: pd.DataFrame, idx: np.ndarray, spec: list, extra: bool = False) -> pd.DataFrame:
    """One line per bin of `spec` for the rows of `d` (reset index) whose bin index is `idx`; empty bins are kept."""
    rows = []
    for k, b in enumerate(spec):
        rec = {"bin_index": k, "bin": b["bin"], "lo": b["lo"], "hi": b["hi"]}
        rec.update(line_stats(d[idx == k], extra))
        rows.append(rec)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ T1
def t1_line(sensor: str, band: str, family: str, kind: str, g_: pd.DataFrame, n_band: int) -> dict:
    n = len(g_)
    rec = {"sensor": SENSOR_NAMES[sensor], "band": band, "kind": kind, "family": family, "families": int(g_["family"].nunique()), "items": int(n), "plates": int(g_["plate"].nunique()),
           "few": bool(n < FEW_ITEMS), "share_of_band_pct": (100.0 * n / n_band) if n_band else float("nan")}
    st = line_stats(g_)
    rec["vt_ml"] = st["vt_ml"]
    rec["area_cm2"] = float(np.median(g_["A"].to_numpy())) if n else float("nan")
    rec["h_mm"] = float(np.median(g_["h"].to_numpy())) if n else float("nan")
    for a in ARMS:
        rec[f"ape_{a}"] = st[f"ape_{a}"]
    rec["signed_C2"], rec["d_c_mm"], rec["d_p_mm"] = st["signed_C2"], st["d_c_mm"], st["d_p_mm"]
    return rec


def t1_table(d: pd.DataFrame) -> pd.DataFrame:
    """T1: T2-capture rows of the FIT sets (A outside HOLD, B), the bands below 10 mL and 10 to 20 mL of the TRUE volume, per sensor model and family unit, ordered by the number of items; per
    (sensor, band) also one line pooling the families with fewer than FEW_ITEMS items and one line with all items of the band."""
    fit = d[d["set"].isin(("A", "B")) & (d["capture"] == "T2")]
    rows = []
    for sensor in ("ip", "v3b"):
        s = fit[fit["sensor"] == sensor]
        for band, lo, hi in SMALL_BANDS:
            b = s[(s["vt"] >= lo) & (s["vt"] < hi)]
            fams = sorted(((fam, grp) for fam, grp in b.groupby("family", sort=True)), key=lambda t: (-len(t[1]), t[0]))
            few_parts = []
            for fam, grp in fams:
                rows.append(t1_line(sensor, band, fam, "family", grp, len(b)))
                if len(grp) < FEW_ITEMS:
                    few_parts.append(grp)
            if few_parts:
                rows.append(t1_line(sensor, band, f"families with fewer than {FEW_ITEMS} items", "pooled_few", pd.concat(few_parts), len(b)))
            rows.append(t1_line(sensor, band, "all items of the band", "all", b, len(b)))
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ T2, T3, T3b
def sigma_cells_table(d: pd.DataFrame) -> pd.DataFrame:
    """Before T2: per cell, over plates (one sigma per plate), the quantiles 5, 25, 50, 75, 95 of sigma, the share of plates at or below 4.5 mm and above 12 mm."""
    plates = d.groupby("plate", sort=False).agg(cell=("cell", "first"), sigma=("sigma", "first"))
    members = {c: [s[0] for s in SETS if len(select_set(d[d["cell"] == c], s))] for c in cells_of(d)}
    rows = []
    for c in cells_of(d):
        x = plates.loc[plates["cell"] == c, "sigma"].to_numpy(float)
        q = np.percentile(x, QUANTILES)
        rec = {"cell": c, "t2_set": ", ".join(members[c]) if members[c] else "none", "plates": int(len(x)), "items": int((d["cell"] == c).sum())}
        rec.update({f"q{p:02d}": float(v) for p, v in zip(QUANTILES, q)})
        rec["share_le_4.5_pct"] = 100.0 * float(np.mean(x <= SIGMA_LOW_MM))
        rec["share_gt_12_pct"] = 100.0 * float(np.mean(x > SIGMA_GATE_MM))
        rows.append(rec)
    return pd.DataFrame(rows)


def per_set(d: pd.DataFrame, fn) -> pd.DataFrame:
    parts = []
    for spec in SETS:
        t = fn(select_set(d, spec))
        t.insert(0, "set", spec[0])
        parts.append(t)
    return pd.concat(parts, ignore_index=True)


def t2_bins(ds: pd.DataFrame) -> pd.DataFrame:
    return bin_table(ds, bin_index(ds["sigma"], SIGMA_EDGES) if len(ds) else np.zeros(0, int), fixed_bins(SIGMA_EDGES), extra=False)


def t3_bins(ds: pd.DataFrame) -> pd.DataFrame:
    return bin_table(ds, bin_index(ds["r"], R_EDGES) if len(ds) else np.zeros(0, int), fixed_bins(R_EDGES), extra=True)


def t3b_sigma(ds: pd.DataFrame) -> pd.DataFrame:
    spec, idx = decile_bins(ds["sigma"], 2)
    return bin_table(ds, idx, spec, extra=False)


def t3b_r(ds: pd.DataFrame) -> pd.DataFrame:
    spec, idx = decile_bins(ds["r"], 3)
    return bin_table(ds, idx, spec, extra=True)


# ------------------------------------------------------------------ T4: headroom
def best_arm_headroom(ds: pd.DataFrame, idx: np.ndarray, nbins: int) -> tuple:
    """(median, picks, bins used, bins with fewer than FEW_ITEMS items): inside each bin the arm of CV, C2, C1 with the lowest MEDIAN APE of that bin is picked (a tie goes to the earlier arm), and the
    median is taken over ALL items of the per-item APEs under the arms picked."""
    chosen = np.empty(len(ds))
    picks, used, few = [], 0, 0
    ape_cols = {a: ds[f"ape_{a}"].to_numpy() for a in PICK_ARMS}
    for k in range(nbins):
        m = idx == k
        if not m.any():
            picks.append("-")
            continue
        used += 1
        few += int(m.sum() < FEW_ITEMS)
        meds = [float(np.median(ape_cols[a][m])) for a in PICK_ARMS]
        arm = PICK_ARMS[int(np.argmin(meds))]
        picks.append(arm)
        chosen[m] = ape_cols[arm][m]
    return float(np.median(chosen)), picks, used, few


def headroom_row(ds: pd.DataFrame, name: str) -> tuple:
    """(row, pick rows) of T4 for one set: the fixed arms, the lowest of CV, C2, C1, and for each of the four slicings the headroom, the gain over the lowest fixed one and the bins used."""
    row = {"set": name, "items": int(len(ds)), "plates": int(ds["plate"].nunique())}
    if len(ds) == 0:
        nan = float("nan")
        row.update({f"fixed_{a}": nan for a in ARMS})
        row.update({"lowest_fixed_arm": "-", "lowest_fixed": nan})
        for key, _ in VARIANTS:
            row.update({f"{key}_median": nan, f"{key}_gain_pp": nan, f"{key}_bins_used": 0, f"{key}_bins_few": 0})
        return row, [{"set": name, "slicing": key, "picks": "-"} for key, _ in VARIANTS]
    for a in ARMS:
        row[f"fixed_{a}"] = float(np.median(ds[f"ape_{a}"].to_numpy()))
    best_fixed = min(PICK_ARMS, key=lambda a: row[f"fixed_{a}"])
    row["lowest_fixed_arm"], row["lowest_fixed"] = best_fixed, row[f"fixed_{best_fixed}"]
    sig, r = ds["sigma"].to_numpy(float), ds["r"].to_numpy(float)
    slicings = {"sigma_bins": (bin_index(sig, SIGMA_EDGES), len(SIGMA_EDGES)), "r_bins": (bin_index(r, R_EDGES), len(R_EDGES)),
                "sigma_deciles": (decile_index(sig, decile_edges(sig)), 10), "r_deciles": (decile_index(r, decile_edges(r)), 10)}
    picks_rows = []
    for key, _ in VARIANTS:
        idx, nb = slicings[key]
        med, picks, used, few = best_arm_headroom(ds, idx, nb)
        row[f"{key}_median"], row[f"{key}_gain_pp"] = med, row["lowest_fixed"] - med
        row[f"{key}_bins_used"], row[f"{key}_bins_few"] = used, few
        picks_rows.append({"set": name, "slicing": key, "picks": " ".join(picks)})
    return row, picks_rows


def t4_tables(d: pd.DataFrame) -> tuple:
    rows, picks = [], []
    for name in HEADROOM_SETS:
        r_, p_ = headroom_row(select_set(d, set_spec(name)), name)
        rows.append(r_)
        picks += p_
    return pd.DataFrame(rows), pd.DataFrame(picks)


# ------------------------------------------------------------------ T5: Theil-Sen slope with a scene-clustered bootstrap
def pair_indices(x) -> tuple:
    """(i, j) of all pairs i < j of items whose x differ (items of one plate share sigma and make no pair), and their dx = x_j - x_i."""
    x = np.asarray(x, float)
    i, j = np.triu_indices(len(x), 1)
    dx = x[j] - x[i]
    ok = dx != 0
    return i[ok], j[ok], dx[ok]


def theil_sen(x, y) -> float:
    """The Theil-Sen slope: the median of (y_j - y_i) / (x_j - x_i) over all pairs of items with x_j != x_i (NaN without a pair)."""
    y = np.asarray(y, float)
    i, j, dx = pair_indices(x)
    if len(i) == 0:
        return float("nan")
    return float(np.median((y[j] - y[i]) / dx))


def weighted_median(sorted_values, weights) -> float:
    """The median of the multiset in which sorted_values[k] occurs weights[k] times (integer weights): the same number as np.median(np.repeat(sorted_values, weights))."""
    cum = np.cumsum(weights)
    total = int(cum[-1]) if len(cum) else 0
    if total <= 0:
        return float("nan")
    lo, hi = (total + 1) // 2, total // 2 + 1                  # the ranks (1-based) of the two middle elements (equal when the total is odd)
    i, j = int(np.searchsorted(cum, lo, side="left")), int(np.searchsorted(cum, hi, side="left"))
    return 0.5 * (sorted_values[i] + sorted_values[j])


def cluster_draws(n_clusters: int, B: int, seed: int) -> np.ndarray:
    """(B, K) integer draws over the K clusters, with replacement: numpy default_rng(seed), the clusters in sorted order."""
    return np.random.default_rng(seed).integers(0, n_clusters, size=(B, n_clusters))


def multiplicities(draws: np.ndarray, n_clusters: int) -> np.ndarray:
    """(B, K): how often each cluster was drawn in each replicate."""
    return np.stack([np.bincount(row, minlength=n_clusters) for row in draws]).astype(np.int64)


def slope_replicates(x, ys: dict, cluster, draws: np.ndarray) -> dict:
    """{name: (B,) Theil-Sen slopes of the replicates}.  A replicate resamples whole clusters; its slope is the median of the pair slopes of the ORIGINAL items with each pair counted as often as its two
    items were drawn (m_i m_j), exactly the Theil-Sen slope of the resampled items."""
    x = np.asarray(x, float)
    _, cidx = np.unique(np.asarray(cluster).astype(str), return_inverse=True)
    K = int(cidx.max()) + 1 if len(cidx) else 0
    mult = multiplicities(draws, K)
    i, j, dx = pair_indices(x)
    order, svals = {}, {}
    for name, y in ys.items():
        y = np.asarray(y, float)
        s = (y[j] - y[i]) / dx
        order[name] = np.argsort(s, kind="stable")
        svals[name] = s[order[name]]
    reps = {name: np.full(len(draws), np.nan) for name in ys}
    if len(i) == 0:
        return reps
    for b in range(len(draws)):
        m = mult[b][cidx]
        w0 = m[i] * m[j]
        for name in ys:
            reps[name][b] = weighted_median(svals[name], w0[order[name]])
    return reps


def slope_rows(ds: pd.DataFrame, name: str, B: int, seed: int) -> list:
    """T5 lines of one set: the items with sigma below 12 mm; the slope of d_c, d_p and Delta on sigma, the scene-clustered 95 % percentile interval."""
    sub = ds[ds["sigma"] < SLOPE_SIGMA_MAX].reset_index(drop=True)
    x = sub["sigma"].to_numpy(float)
    i, _, _ = pair_indices(x) if len(sub) else (np.zeros(0, int), None, None)
    n_scenes = int(sub["scene"].nunique())
    ys = {label: sub[col].to_numpy(float) for label, col in THICKNESS_Y}
    reps = slope_replicates(x, ys, sub["scene"].to_numpy(), cluster_draws(n_scenes, B, seed)) if n_scenes else {k: np.full(B, np.nan) for k in ys}
    rows = []
    for label, _ in THICKNESS_Y:
        r_ = reps[label]
        fin = r_[np.isfinite(r_)]
        lo, hi = (float(v) for v in np.percentile(fin, [2.5, 97.5])) if len(fin) else (float("nan"), float("nan"))
        rows.append({"set": name, "quantity": label, "items": int(len(sub)), "plates": int(sub["plate"].nunique()), "scenes": n_scenes, "pairs": int(len(i)),
                     "slope": theil_sen(x, ys[label]) if len(sub) else float("nan"), "lo": lo, "hi": hi, "replicates": int(B), "replicates_nan": int(len(r_) - len(fin)), "seed": int(seed)})
    return rows


def t5_table(d: pd.DataFrame, B: int = BOOT_B, seed: int = BOOT_SEED) -> pd.DataFrame:
    rows = []
    for spec in SETS:
        rows += slope_rows(select_set(d, spec), spec[0], B, seed)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ T6: the real scans
def read_real(real3_path, pub_path) -> tuple:
    """(cells, checks): the four real cells of stage 3 with the median height `hmed` of results/sizepolicy/real_cells.csv joined by scan and item (real_cells3.csv has no height column); truth, Vs, Vc, Vp
    must agree between the two files."""
    r3 = pd.read_csv(real3_path, usecols=list(REAL3_COLS), float_precision="round_trip", dtype={"scan": str, "item": str})
    pub = pd.read_csv(pub_path, usecols=list(REAL_PUB_COLS), float_precision="round_trip", dtype={"scan": str, "item": str})
    m = r3.merge(pub, on=["scan", "item"], how="left", suffixes=("", "_pub"), validate="one_to_one")
    if m["hmed"].isna().any():
        raise ValueError("a real cell has no hmed in results/sizepolicy/real_cells.csv")
    diffs = {c: float(np.abs(m[c].to_numpy(float) - m[f"{c}_pub"].to_numpy(float)).max()) for c in ("truth_ml", "vs", "vc", "vp")}
    if max(diffs.values()) > TOL:
        raise ValueError(f"the real cells of stage 3 and of the size-policy study differ: {diffs}")
    return m, {"max_abs_diff_between_files": diffs, "cells": int(len(m))}


def read_chain(path) -> tuple:
    """(rows, checks): the eight chain-mask rows of the rehearsal; every row must be a valid volume with status ok."""
    c = pd.read_csv(path, usecols=list(CHAIN_COLS), float_precision="round_trip", dtype={"scan_folder": str, "food_name": str, "order": str, "status": str})
    if not (c["status"].eq("ok").all() and c["valid_volume"].astype(bool).all() and c["scan_valid"].astype(bool).all()):
        raise ValueError("a chain-mask row is not a valid volume with status ok")
    c["scan"] = c["scan_folder"].str.replace(r"_scan$", "", regex=True)
    return c, {"rows": int(len(c)), "orders": sorted(c["order"].unique().tolist())}


def sim_pool(d: pd.DataFrame) -> pd.DataFrame:
    """The simulated reference pool of T6: iphone_v2 rows of the sets A, B, C outside HOLD (the row rule), every capture, true volume 60 mL and above."""
    return d[(d["sensor"] == "ip") & (d["vt"] >= REAL_MIN_ML)]


def window_rows(pool: pd.DataFrame, sigma_real: float, width: float = REAL_WINDOW_MM) -> pd.DataFrame:
    """The pool items whose sigma lies within `width` mm of the real scan's sigma (closed window, tolerance 1e-9)."""
    return pool[np.abs(pool["sigma"].to_numpy(float) - sigma_real) <= width + TOL]


def ref_stats(w: pd.DataFrame, which=(("delta", "delta"), ("d_c", "dc"), ("d_p", "dp"))) -> dict:
    """Items and plates of the window, the quartiles and median of Delta, d_c, d_p (mm; numpy percentile, linear)."""
    out = {"sim_items": int(len(w)), "sim_plates": int(w["plate"].nunique()), "sim_few": bool(len(w) < FEW_ITEMS)}
    for label, col in which:
        q = np.percentile(w[col].to_numpy(float), [25, 50, 75]) if len(w) else [float("nan")] * 3
        out[f"sim_{label}_q1"], out[f"sim_{label}_med"], out[f"sim_{label}_q3"] = (float(v) for v in q)
    return out


def real_tables(real: pd.DataFrame, pool: pd.DataFrame) -> tuple:
    """(cells, shifts): per real cell sigma, h, A, Delta and, with the truth, d_c and d_p, next to the simulated median and quartiles in the window of its scan; per scan the mean over its items of
    d_c, d_p (and Delta) minus the simulated median."""
    cells = []
    for _, r in real.iterrows():
        A = float(r["area_cm2"])
        rec = {"scan": r["scan"], "item": r["item"], "sigma_mm": float(r["sigma_mm"]), "h_mm": float(r["hmed"]), "area_cm2": A, "truth_ml": float(r["truth_ml"]), "vc_ml": float(r["vc"]),
               "vp_ml": float(r["vp"]), "delta_mm": float(thickness(r["vc"], r["vp"], A)), "d_c_mm": float(thickness(r["vc"], r["truth_ml"], A)), "d_p_mm": float(thickness(r["vp"], r["truth_ml"], A))}
        rec.update(ref_stats(window_rows(pool, float(r["sigma_mm"]))))
        cells.append(rec)
    cells = pd.DataFrame(cells)
    shifts = []
    for scan, grp in cells.groupby("scan", sort=True):
        rec = {"scan": scan, "items": int(len(grp)), "sigma_mm": float(grp["sigma_mm"].iloc[0]), "sim_items": int(grp["sim_items"].iloc[0]), "sim_plates": int(grp["sim_plates"].iloc[0])}
        for label, col in (("d_c", "d_c_mm"), ("d_p", "d_p_mm"), ("delta", "delta_mm")):
            rec[f"real_{label}_mean"] = float(grp[col].mean())
            rec[f"sim_{label}_med"] = float(grp[f"sim_{label}_med"].iloc[0])
            rec[f"{label}_minus_sim"] = rec[f"real_{label}_mean"] - rec[f"sim_{label}_med"]
        shifts.append(rec)
    return cells, pd.DataFrame(shifts)


def chain_table(chain: pd.DataFrame, pool: pd.DataFrame) -> pd.DataFrame:
    """The eight chain-mask rows: sigma, h, A, Delta (from the file's carve and plane volumes) and the three errors as the file gives them; the simulated Delta in the window of the row's own sigma is added."""
    rows = []
    for _, r in chain.iterrows():
        A = float(r["footprint_cm2"])
        rec = {"order": r["order"], "scan": r["scan"], "item": r["food_name"], "sigma_mm": float(r["sigma_mm"]), "h_mm": float(r["height_med_mm"]), "area_cm2": A,
               "delta_mm": float(thickness(r["carve_ml"], r["plane_ml"], A)), "err_stock_pct": float(r["err_stock_pct"]), "err_carve_pct": float(r["err_carve_pct"]),
               "err_plane_pct": float(r["err_plane_pct"])}
        rec.update(ref_stats(window_rows(pool, float(r["sigma_mm"])), which=(("delta", "delta"),)))
        rows.append(rec)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ rendering
def nf(x, nd: int = 1) -> str:
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "-"
    s = f"{x:.{nd}f}"
    return s[1:] if s.startswith("-") and float(s) == 0 else s


def sf(x, nd: int = 1) -> str:
    s = nf(x, nd)
    return s if s == "-" or s.startswith("-") else "+" + s if float(s) != 0 else s


def iv(lo, hi, nd: int = 2) -> str:
    return "-" if not (np.isfinite(lo) and np.isfinite(hi)) else f"[{nf(lo, nd)}, {nf(hi, nd)}]"


def cnt(n, few: bool) -> str:
    return f"{int(n)} (few)" if few else f"{int(n)}"


def md_table(header: list, rows: list) -> str:
    esc = lambda s: str(s).replace("|", "/")
    lines = ["| " + " | ".join(esc(h) for h in header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    lines += ["| " + " | ".join(esc(c) for c in r) + " |" for r in rows]
    return "\n".join(lines)


BIN_UNITS = "Medians over items; APE and signed errors in %, d_c, d_p and Delta in mm, Vt in mL."


def render_bin_table(t: pd.DataFrame, extra: bool, label: str) -> str:
    head = [label, "items", "plates", "plane %"] + (["sigma", "h"] if extra else []) + ["APE R0", "APE CV", "APE C2", "APE C1"] + (["CV - C2"] if extra else []) + \
           ["signed CV", "signed C2", "d_c", "d_p", "Delta", "Vt"]
    rows = []
    for _, r in t.iterrows():
        rows.append([r["bin"], cnt(r["items"], r["few"]), int(r["plates"]), nf(r["plane_share_pct"], 0)] + ([nf(r["sigma_mm"], 2), nf(r["h_mm"], 1)] if extra else []) +
                    [nf(r[f"ape_{a}"]) for a in ARMS] + ([sf(r["cv_minus_c2_pp"])] if extra else []) +
                    [sf(r["signed_CV"]), sf(r["signed_C2"]), nf(r["d_c_mm"], 2), nf(r["d_p_mm"], 2), nf(r["delta_mm"], 2), nf(r["vt_ml"])])
    return md_table(head, rows)


def render_per_set(t: pd.DataFrame, d: pd.DataFrame, extra: bool, label: str, title: str) -> str:
    parts = [f"**{title}** {BIN_UNITS}"]
    for spec in SETS:
        ds = select_set(d, spec)
        parts.append(f"**{spec[0]}** (cells {', '.join(cells_of(ds)) or 'none'}; {len(ds)} items, {ds['plate'].nunique()} plates)")
        parts.append(render_bin_table(t[t["set"] == spec[0]], extra, label))
    return "\n\n".join(parts)


def render_t1(t: pd.DataFrame) -> str:
    head = ["sensor", "band (mL)", "family unit", "items", "plates", "share of band %", "Vt", "A", "h", "APE R0", "APE CV", "APE C2", "APE C1", "signed C2", "d_c", "d_p"]
    rows = []
    for _, r in t.iterrows():
        if r["kind"] == "family" and r["few"]:
            continue
        name = r["family"] if r["kind"] == "family" else f"({r['families']} families with fewer than {FEW_ITEMS} items together)" if r["kind"] == "pooled_few" else "(all items of the band)"
        rows.append([r["sensor"], r["band"], name, cnt(r["items"], r["few"]), int(r["plates"]), nf(r["share_of_band_pct"]), nf(r["vt_ml"]), nf(r["area_cm2"]), nf(r["h_mm"]),
                     *(nf(r[f"ape_{a}"]) for a in ARMS), sf(r["signed_C2"]), nf(r["d_c_mm"], 2), nf(r["d_p_mm"], 2)])
    return (f"**T1: the items below 20 mL of the T2 FIT rows, per sensor model, band of the true volume and family unit** (families with at least {FEW_ITEMS} items; the CSV has every family). "
            "Medians over items; Vt in mL, A in cm^2, h in mm, APE and signed error in %, d_c and d_p in mm.\n\n" + md_table(head, rows))


def render_cells(t: pd.DataFrame) -> str:
    head = ["cell", "T2 set", "plates", "items", "q05", "q25", "q50", "q75", "q95", "share <= 4.5 mm %", "share > 12 mm %"]
    rows = [[r["cell"], r["t2_set"], int(r["plates"]), int(r["items"]), *(nf(r[f"q{p:02d}"], 2) for p in QUANTILES), nf(r["share_le_4.5_pct"]), nf(r["share_gt_12_pct"])] for _, r in t.iterrows()]
    return "**Sigma (mm) of the plates of each cell: quantiles 5, 25, 50, 75, 95 over plates, and the shares at or below 4.5 mm and above 12 mm**\n\n" + md_table(head, rows)


def render_t4(t: pd.DataFrame, picks: pd.DataFrame) -> str:
    head = ["set", "items", "plates", "R0", "CV", "C2", "C1", "lowest of CV, C2, C1"] + [x for _, lab in VARIANTS for x in (f"{lab}: median", "gain")] + ["bins used (few)" + " per slicing"]
    rows = []
    for _, r in t.iterrows():
        used = " / ".join(f"{int(r[f'{k}_bins_used'])} ({int(r[f'{k}_bins_few'])})" for k, _ in VARIANTS)
        rows.append([r["set"], int(r["items"]), int(r["plates"]), *(nf(r[f"fixed_{a}"]) for a in ARMS), f"{nf(r['lowest_fixed'])} ({r['lowest_fixed_arm']})"] +
                    [x for k, _ in VARIANTS for x in (nf(r[f"{k}_median"]), sf(r[f"{k}_gain_pp"]))] + [used])
    prow = [[p["set"], dict(VARIANTS)[p["slicing"]], p["picks"]] for _, p in picks.iterrows()]
    return ("**T4: headroom, in sample by construction.** Median APE (%) over all items of the set when each item takes, inside its bin, the arm of CV, C2, C1 with the lowest median APE of that bin, "
            "next to the median APE of the four fixed arms; gain = the lowest fixed median among CV, C2, C1 minus the median with the picks, in points. This is not an estimator.\n\n" + md_table(head, rows) +
            "\n\n**Arm picked in each bin (bins in order, as in T2 and T3; deciles from the lowest)**\n\n" + md_table(["set", "slicing", "picks"], prow))


def render_t5(t: pd.DataFrame) -> str:
    head = ["set", "quantity", "items (sigma < 12 mm)", "plates", "scenes", "pairs", "slope (mm per mm)", "95 % interval (scene clusters)"]
    rows = [[r["set"], r["quantity"], int(r["items"]), int(r["plates"]), int(r["scenes"]), int(r["pairs"]), nf(r["slope"], 3), iv(r["lo"], r["hi"], 3)] for _, r in t.iterrows()]
    return (f"**T5: Theil-Sen slope of d_c, d_p and Delta on sigma over the items with sigma below {g(SLOPE_SIGMA_MAX)} mm**, interval from {BOOT_B} replicates over scene clusters, seed {BOOT_SEED}.\n\n" +
            md_table(head, rows))


def mi(r, label: str, nd: int = 2) -> str:
    return f"{nf(r[f'sim_{label}_med'], nd)} {iv(r[f'sim_{label}_q1'], r[f'sim_{label}_q3'], nd)}"


def render_t6_cells(cells: pd.DataFrame) -> str:
    head = ["scan", "item", "sigma", "h", "A", "Delta", "sim Delta: median [Q1, Q3]", "d_c", "sim d_c: median [Q1, Q3]", "d_p", "sim d_p: median [Q1, Q3]", "sim items", "sim plates"]
    rows = [[r["scan"], r["item"], nf(r["sigma_mm"], 2), nf(r["h_mm"]), nf(r["area_cm2"]), nf(r["delta_mm"], 2), mi(r, "delta"), nf(r["d_c_mm"], 2), mi(r, "d_c"), nf(r["d_p_mm"], 2), mi(r, "d_p"),
             cnt(r["sim_items"], r["sim_few"]), int(r["sim_plates"])] for _, r in cells.iterrows()]
    return (f"**T6: the four real item-scan cells** (sigma and h in mm, A in cm^2, Delta = 10 (Vc - Vp) / A, d_c and d_p with the weighed truth, all in mm). The simulated numbers are over the iphone_v2 items "
            f"of {g(REAL_MIN_ML)} mL and above (rows outside HOLD of the sets A, B, C, every capture) whose sigma lies within {g(REAL_WINDOW_MM)} mm of the scan's sigma.\n\n" + md_table(head, rows))


def render_t6_shift(shifts: pd.DataFrame) -> str:
    head = ["scan", "sigma", "items", "real mean d_c", "sim median d_c", "d_c shift", "real mean d_p", "sim median d_p", "d_p shift", "real mean Delta", "sim median Delta", "Delta shift", "sim items"]
    rows = [[r["scan"], nf(r["sigma_mm"], 2), int(r["items"]), nf(r["real_d_c_mean"], 2), nf(r["sim_d_c_med"], 2), sf(r["d_c_minus_sim"], 2), nf(r["real_d_p_mean"], 2), nf(r["sim_d_p_med"], 2),
             sf(r["d_p_minus_sim"], 2), nf(r["real_delta_mean"], 2), nf(r["sim_delta_med"], 2), sf(r["delta_minus_sim"], 2), int(r["sim_items"])] for _, r in shifts.iterrows()]
    return ("**T6: how far each real scan as a whole sits above (+) or below (-) the simulation, in mm** (the mean over its two items minus the simulated median; the Delta column is an addition of the "
            "worker).\n\n" + md_table(head, rows))


def render_t6_chain(t: pd.DataFrame) -> str:
    head = ["order", "scan", "item", "sigma", "h", "A", "Delta", "sim Delta: median [Q1, Q3]", "sim items", "err stock %", "err carve %", "err plane %"]
    rows = [[r["order"], r["scan"], r["item"], nf(r["sigma_mm"], 2), nf(r["h_mm"]), nf(r["area_cm2"]), nf(r["delta_mm"], 2), mi(r, "delta"), cnt(r["sim_items"], r["sim_few"]),
             sf(r["err_stock_pct"]), sf(r["err_carve_pct"]), sf(r["err_plane_pct"])] for _, r in t.iterrows()]
    return ("**T6: the same two scans under the chain's own masks, both orders** (the file's sigma, Delta from its carve and plane volumes, the three errors as the file gives them, signed, in %; the simulated "
            "Delta in the window around the row's own sigma is an addition of the worker).\n\n" + md_table(head, rows))


def render_rows(src: dict) -> str:
    info = src["rows"]
    cells = [(c, info["rows_by_cell"][c], info["plates_by_cell"][c]) for c in CELL_ORDER if c in info["rows_by_cell"]]
    lines = [("rows in the file", info["rows_in_file"]), ("rows read after the row rule (hold = 0, sets A, B, C)", info["rows_kept_by_rule"]), ("of these not usable (dropped)", info["rows_unusable_dropped"]),
             ("rows used", info["rows_used"]), ("plates (cell and scene) used", info["plates_used"]), ("scenes used", info["scenes_used"]),
             ("largest |dual_v_stock - geom_vol_ml| over the rows used (mL)", g(info["stock_identity_max_abs_diff"]))]
    body = md_table(["item", "value"], [[a, b] for a, b in lines]) + "\n\n" + md_table(["cell", "rows used", "plates"], [[c, n, p] for c, n, p in cells])
    shas = [("rows file", src["rows"]["sha256"]), ("real_cells3.csv", src["real_cells3"]["sha256"]), ("real_cells.csv (size policy)", src["real_cells_pub"]["sha256"]), ("three_volumes.csv", src["three_volumes"]["sha256"])]
    return "**Rows read by the tool (the HOLD rows and set D are dropped at the load)**\n\n" + body + "\n\n" + md_table(["input", "sha256 (first 16)"], [[a, b[:16]] for a, b in shas])


def render_readings() -> str:
    items = [
        ("Rows", "The rows file `results/fullplates/stage3/rows_slim3.csv.gz` is read once. At load, before anything is computed or checked, every row whose `hold` is not 0 and every row of a set other than "
                 f"{', '.join(USE_SETS[:-1])} and {USE_SETS[-1]} (so the older development plates, set D) is dropped, and no value of a dropped row is used again; a test changes every value of such rows (but "
                 "the two columns the rule reads) and compares every table and block byte for byte; only the sha256 of the input file itself differs. Of the rows that remain, the usable ones of stages 1 and 3 are used (scored, one ground-truth owner, finite stock volume, true volume above 1 mL). "
                 "The tool stops unless every input of the tables is finite, footprint and sigma are positive, the gate path is 0 or 1, the key is unique, sigma and the gate path are constant inside a plate, "
                 "no scene lies in the second sealed set, and no remaining row belongs to a HOLD family of `results/frozen2/hold_families.txt` (family names only are read from that file)."),
        ("Arms, errors, units", "R0 = `dual_v_stock`, CV = `dual_v_carve`, C2 = `dual_v_plane`, all unfloored; C1 = `eval.voldial_r2a.log_blend(Vp, Vc, 0.75)`, that is exp(0.75 ln F(Vp) + 0.25 ln F(Vc)) with "
                                "F(v) = max(v, 1 mL). APE = 100 |V / Vt - 1| and signed error = 100 (V / Vt - 1), per item, in percent. The tool checks that `dual_v_stock` equals the stock volume `geom_vol_ml` "
                                "that stages 1 and 3 scored as R0, on every row it uses. d_c = 10 (Vc - Vt) / A, d_p = 10 (Vp - Vt) / A, Delta = 10 (Vc - Vp) / A, in mm for volumes in mL and A = "
                                "`f_footprint_cm2` in cm^2, so Delta = d_c - d_p for every item. r = sigma / max(h, 1 mm) with h = `height_med_mm`. Every median is a plain median over items; the column "
                                "CV - C2 of T3 is the difference of the two bin medians of the APE."),
        ("Sets", " ".join(f"{spec[0]}: {' and '.join(set_cells(spec))}." for spec in SETS[:4]) +
                 " The note's \"train set only\" is read as applying to both T0 sets, so the cell A_T0_ip is in no set of T2 to T5; it is in the per-cell table before T2 and in the reference pool of T6. " +
                 " ".join(f"{spec[0]}: {' and '.join(set_cells(spec))}." for spec in SETS[4:]) + " FIT means set A outside the HOLD families, and set B."),
        ("Plates", "A plate is one scan of one plate in one cell (cell and scene id), the unit that carries one sigma. The plates of a line are the distinct plates with at least one item in the line, so a plate is "
                   "counted once per bin however many of its items fall in it, and a plate whose items fall in several r bins is counted in each of them. A validation plate scanned in both repeat captures is two "
                   "plates; the scene-clustered bootstrap of T5 clusters by scene id, so the scans of one plate stay together. The share of plates on the plane path is the share of those plates whose "
                   "`dual_path_plane` is 1."),
        ("Bins and few", f"Every bin is closed on the left and open on the right, and the last bin is open (sigma {g(SIGMA_EDGES[-1])} mm and above, r {g(R_EDGES[-1])} and above). A bin with fewer than "
                         f"{FEW_ITEMS} items is shown with its count and marked \"few\"; its statistics are those of the items it has, and nothing is merged or dropped. An empty bin is shown with 0 items "
                         "and no statistics."),
        ("Deciles (T3b)", "Per set, over items, for sigma as for r. Sigma is one value per plate, so all items of a plate fall in one decile and a decile holds about, not exactly, a tenth of the items. The "
                          "edges are the nine interior quantiles (numpy, linear interpolation) of the set's own items; an item on an edge goes to the upper decile; the first decile starts at the smallest "
                          "value and the last ends at the largest."),
        ("Sigma quantiles before T2", f"Per cell, over plates (one sigma per plate), the quantiles {', '.join(map(str, QUANTILES))} by numpy percentile (linear); the share at or below {g(SIGMA_LOW_MM)} mm "
                                      f"counts sigma <= {g(SIGMA_LOW_MM)}, the share above {g(SIGMA_GATE_MM)} mm counts sigma > {g(SIGMA_GATE_MM)}."),
        ("T1", f"Bands of the TRUE volume, [0, 10) and [10, 20) mL, per sensor model and family unit (the `family` column), T2-capture rows of the FIT sets. The document block lists the families with at least "
               f"{FEW_ITEMS} items in the band, then one line for the families with fewer items taken together and one line for all items of the band; the CSV holds every family. Added column: the share of "
               "the band's items."),
        ("T4", "For each set the fixed arms R0, CV, C2, C1 are scored over all items. For each of four slicings (the sigma bins of T2, the r bins of T3, the deciles of sigma, the deciles of r) each item takes "
               "the arm of CV, C2, C1 whose median APE in its bin is lowest (a tie goes to the earlier of CV, C2, C1), and the headroom is the median over all items of the set of the APE under the arms "
               "taken. Gain = the lowest fixed median among CV, C2, C1 minus the headroom, in points. In sample by construction: nothing is cross-validated, bins with few items are used as they are "
               "(their number is shown), and the arms picked are listed."),
        ("T5", f"Theil-Sen over items with sigma below {g(SLOPE_SIGMA_MAX)} mm (strict): the median of the slopes of all pairs of items whose sigma differs (items of one plate share sigma and make no pair; no "
               f"cap on the number of pairs was needed). Interval: scenes drawn with replacement, {BOOT_B} replicates, seed {BOOT_SEED} (numpy `default_rng`, a matrix of {BOOT_B} x K integer draws over "
               "the K scenes of the set in sorted order, the same draws for d_c, d_p and Delta, one matrix per set). A replicate's slope is the median of the pair slopes of the original items with each "
               "pair counted as many times as its two items were drawn, which is exactly the Theil-Sen slope of the resampled items (tested against an explicit resample). The 95 % interval is the 2.5th "
               "and 97.5th percentile of the replicates (linear)."),
        ("T6", f"Reference pool: iphone_v2 rows of the sets A, B, C outside HOLD, every capture (cells {', '.join(c for c in CELL_ORDER if c.endswith('_ip'))}), true volume {g(REAL_MIN_ML)} mL and above, "
               f"sigma within {g(REAL_WINDOW_MM)} mm of the real sigma (closed window, tolerance {g(TOL)}); quartiles by numpy percentile (linear). The two items of a real scan share sigma and so share the "
               "pool. The shift line of a scan is the mean over its two items of the real quantity minus the simulated median (d_c and d_p as asked; Delta is added). The median height of the real cells is "
               "column `hmed` of `results/sizepolicy/real_cells.csv`, joined by scan and item, because `real_cells3.csv` has no height column; the tool checks that truth, Vs, Vc and Vp agree between the two "
               "files. For the eight chain-mask rows the simulated Delta (median and quartiles in the window around the row's own sigma) is added next to the file's numbers; the note does not ask for it."),
        ("Display", "Percentages and points with one decimal, millimetres with two, the edges of the deciles of sigma with two decimals and those of r with three, counts as integers; the CSV files hold full precision. The sentence under each table is "
                    "written by the worker after the table exists, uses only numbers printed in the blocks, and is checked by `python3 pipeline/tools/fullplates_noise.py check`."),
    ]
    body = ("**Readings fixed before any table was produced** (the worker's; the planner may veto them; this block is generated from the constants of `pipeline/tools/fullplates_noise.py`, so the text and the "
            "code cannot differ)\n\n" + "\n".join(f"{k}. **{t}.** {x}" for k, (t, x) in enumerate(items, 1)))
    return body


# ------------------------------------------------------------------ the document: generated blocks between markers
BLOCK_RE = re.compile(r"<!-- blockN: (\S+) -->\n.*?<!-- endN: \1 -->\n", re.S)


def block(name: str, body: str) -> str:
    return f"<!-- blockN: {name} -->\n{body.rstrip()}\n<!-- endN: {name} -->\n"


def parse_blocks(text: str) -> dict:
    return {m.group(1): m.group(0) for m in BLOCK_RE.finditer(text)}


def paste_blocks(doc: str, blocks: dict, partial: bool = False) -> str:
    """Replace every <!-- blockN: NAME --> ... <!-- endN: NAME --> region of the document by the generated block of that name.  A region without a generated block is an error unless `partial`; a
    generated block without a region is an error unless `partial`."""
    found = set(parse_blocks(doc))
    if not partial and found != set(blocks):
        raise ValueError(f"regions without a generated block: {sorted(found - set(blocks))}; generated blocks without a region: {sorted(set(blocks) - found)}")
    missing = sorted(set(blocks) - found) if partial else []
    if missing:
        raise ValueError(f"the document has no region for {missing}")

    def sub(m):
        return blocks.get(m.group(1), m.group(0))
    return BLOCK_RE.sub(sub, doc)


def tables_md(blocks: dict) -> str:
    return ("# Noise read-out: generated tables (pipeline/tools/fullplates_noise.py; the blocks are pasted into docs/FULL_PLATES_NOISE.md)\n\n" + "\n".join(blocks.values()))


def note_prefix_ok(data: bytes) -> bool:
    return len(data) >= NOTE_BYTES and hashlib.sha256(data[:NOTE_BYTES]).hexdigest() == NOTE_SHA256


NUM_RE = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?(?![\w])")
READING_START = "\n## 12. Planner's reading ("     # the planner's reading of the read-out (section 12): the planner's text with numbers of its own, pinned byte for byte by its sha256 in tests/test_fullplates_noise_data.py


def without_planners_reading(body: str) -> str:
    """The text without the planner's reading: from the line break that opens its leading empty line up to the line break that opens the next heading, or to the end; what follows it stays."""
    a = body.find(READING_START)
    if a < 0:
        return body
    b = body.find("\n## ", a + 1)
    return body[:a] + (body[b:] if b >= 0 else "")


def prose_of(text: str) -> str:
    """The worker's prose: the document without the planner's note, the planner's reading (section 12), the generated blocks, the headings, the marker lines and the code fences."""
    body = BLOCK_RE.sub("", without_planners_reading(text.encode()[NOTE_BYTES:].decode()))
    out, fence = [], False
    for ln in body.splitlines():
        if ln.strip().startswith("```"):
            fence = not fence
            continue
        if fence or ln.startswith("#") or ln.startswith("<!--"):
            continue
        out.append(ln)
    return "\n".join(out)


def numbers_not_found(text: str, tables: str) -> list:
    """Numbers of the prose that occur in neither the generated blocks nor the planner's note (a prose number with a minus sign needs the same signed number there)."""
    note = text.encode()[:NOTE_BYTES].decode()
    pool = tables + "\n" + note
    signed_tokens = set(NUM_RE.findall(pool))
    abs_tokens = {t.lstrip("-") for t in signed_tokens}
    bad = []
    for t in NUM_RE.findall(prose_of(text)):
        if (t.startswith("-") and t not in signed_tokens) or (not t.startswith("-") and t not in abs_tokens):
            bad.append(t)
    return bad


# ------------------------------------------------------------------ provenance
def sha256_file(p) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _git(*args, repo: Path = REPO) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)


def code_state(repo: Path = REPO, files=CODE_FILES) -> dict:
    head = _git("rev-parse", "HEAD", repo=repo).stdout.strip()
    dirty = [f for f in files if _git("status", "--porcelain", "--", f, repo=repo).stdout.strip()]
    return {"git_head": head, "code_sha256": {f: sha256_file(Path(repo) / f) for f in files if (Path(repo) / f).exists()}, "code_dirty": bool(dirty), "dirty_files": dirty}


def require_clean_code(allow_dirty: bool, repo: Path = REPO, files=CODE_FILES) -> dict:
    st = code_state(repo, files)
    if st["code_dirty"] and not allow_dirty:
        _fail(f"uncommitted changes in {st['dirty_files']}: the tool and its tests are committed before they are run on the real rows")
    return st


def input_record(path, rows: int | None = None) -> dict:
    p = Path(path)
    try:
        shown = str(p.resolve().relative_to(REPO))
    except ValueError:
        shown = str(p)
    rec = {"path": shown, "sha256": sha256_file(p), "bytes": p.stat().st_size}
    if rows is not None:
        rec["rows"] = int(rows)
    return rec


# ------------------------------------------------------------------ the one command
def compute_all(d: pd.DataFrame, real: pd.DataFrame, chain: pd.DataFrame, B: int = BOOT_B, seed: int = BOOT_SEED) -> dict:
    """{file stem: DataFrame}: every table of the note."""
    out = {"t1_small_items": t1_table(d), "t2_sigma_cells": sigma_cells_table(d), "t2_sigma_bins": per_set(d, t2_bins), "t3_r_bins": per_set(d, t3_bins),
           "t3b_sigma_deciles": per_set(d, t3b_sigma), "t3b_r_deciles": per_set(d, t3b_r)}
    out["t4_headroom"], out["t4_picks"] = t4_tables(d)
    out["t5_slopes"] = t5_table(d, B, seed)
    pool = sim_pool(d)
    out["t6_real_cells"], out["t6_real_shift"] = real_tables(real, pool)
    out["t6_chain_masks"] = chain_table(chain, pool)
    return out


def render_all(tables: dict, d: pd.DataFrame, src: dict) -> dict:
    """{block name: generated block}, in document order."""
    b = {}
    b["readings"] = block("readings", render_readings())
    b["rows_noise"] = block("rows_noise", render_rows(src))
    b["t1"] = block("t1", render_t1(tables["t1_small_items"]))
    b["t2_cells"] = block("t2_cells", render_cells(tables["t2_sigma_cells"]))
    b["t2"] = block("t2", render_per_set(tables["t2_sigma_bins"], d, False, "sigma bin (mm)", "T2: by sigma, the hand-chosen bins of the note"))
    b["t3"] = block("t3", render_per_set(tables["t3_r_bins"], d, True, "r bin", "T3: by r = sigma / max(h, 1 mm), the hand-chosen bins of the note (sigma and h in mm)"))
    b["t3b_sigma"] = block("t3b_sigma", render_per_set(tables["t3b_sigma_deciles"], d, False, "decile of sigma (mm)", "T3b: the deciles of sigma of each set as bins"))
    b["t3b_r"] = block("t3b_r", render_per_set(tables["t3b_r_deciles"], d, True, "decile of r", "T3b: the deciles of r of each set as bins (sigma and h in mm)"))
    b["t4"] = block("t4", render_t4(tables["t4_headroom"], tables["t4_picks"]))
    b["t5"] = block("t5", render_t5(tables["t5_slopes"]))
    b["t6_cells"] = block("t6_cells", render_t6_cells(tables["t6_real_cells"]))
    b["t6_shift"] = block("t6_shift", render_t6_shift(tables["t6_real_shift"]))
    b["t6_chain"] = block("t6_chain", render_t6_chain(tables["t6_chain_masks"]))
    return b


def write_csv(df: pd.DataFrame, path: Path) -> None:
    path.write_text(df.to_csv(index=False, lineterminator="\n"))


def run(out: Path = OUT, rows=ROWS, real3=REAL3, real_pub=REAL_PUB, chain=CHAIN, hold_list=HOLD_LIST, doc=DOC, paste: bool = True, allow_dirty: bool = False, B: int = BOOT_B,
        seed: int = BOOT_SEED, repo: Path = REPO) -> dict:
    """Write the tables (CSV), SOURCES.json and NOISE_TABLES.md to `out`; paste the blocks into `doc` unless `paste` is false."""
    state = require_clean_code(allow_dirty, repo)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    hold_families = read_hold_families(hold_list) if hold_list else None
    use, info = load_rows(rows, hold_families)
    d = prepare(use)
    real, real_checks = read_real(real3, real_pub)
    chain_df, chain_checks = read_chain(chain)
    tables = compute_all(d, real, chain_df, B, seed)
    for stem, df in tables.items():
        write_csv(df, out / f"{stem}.csv")
    src = {"stage": "noise read-out", "note_sha256": NOTE_SHA256, "builder": state,
           "inputs": {"rows": {**input_record(rows, info["rows_in_file"]), **info}, "real_cells3": {**input_record(real3, len(real)), **real_checks},
                      "real_cells_pub": input_record(real_pub), "three_volumes": {**input_record(chain, chain_checks["rows"]), **chain_checks},
                      "hold_families": ({**input_record(hold_list), "families": len(hold_families)} if hold_list else None)},
           "constants": {"sigma_edges": list(SIGMA_EDGES), "r_edges": list(R_EDGES), "few_items": FEW_ITEMS, "h_floor_mm": H_FLOOR_MM, "boot_B": B, "boot_seed": seed, "slope_sigma_max": SLOPE_SIGMA_MAX,
                         "real_window_mm": REAL_WINDOW_MM, "real_min_ml": REAL_MIN_ML, "tol": TOL, "sets": [list(s) for s in SETS]},
           "outputs": {f"{stem}.csv": sha256_file(out / f"{stem}.csv") for stem in tables}}
    blocks = render_all(tables, d, {"rows": src["inputs"]["rows"], "real_cells3": src["inputs"]["real_cells3"], "real_cells_pub": src["inputs"]["real_cells_pub"],
                                     "three_volumes": src["inputs"]["three_volumes"]})
    (out / "NOISE_TABLES.md").write_text(tables_md(blocks))
    src["outputs"]["NOISE_TABLES.md"] = sha256_file(out / "NOISE_TABLES.md")
    (out / "SOURCES.json").write_text(json.dumps(src, indent=1, sort_keys=False) + "\n")
    if paste and Path(doc).exists():
        data = Path(doc).read_bytes()
        if not note_prefix_ok(data):
            _fail("the document does not start with the planner's note (sha256 mismatch)")
        new = paste_blocks(data.decode(), blocks)
        if not note_prefix_ok(new.encode()):
            raise RuntimeError("pasting changed the planner's note")
        Path(doc).write_text(new)
    return {"tables": list(tables), "blocks": list(blocks), "rows_used": info["rows_used"]}


def paste_readings(doc=DOC) -> None:
    data = Path(doc).read_bytes()
    if not note_prefix_ok(data):
        _fail("the document does not start with the planner's note (sha256 mismatch)")
    new = paste_blocks(data.decode(), {"readings": block("readings", render_readings())}, partial=True)
    if not note_prefix_ok(new.encode()):
        raise RuntimeError("pasting changed the planner's note")
    Path(doc).write_text(new)


def check(doc=DOC, out: Path = OUT) -> list:
    """The problems found (an empty list is a pass): the note's bytes, the blocks of the document equal to those of NOISE_TABLES.md and none missing, the numbers of the prose present in the blocks."""
    problems = []
    data = Path(doc).read_bytes()
    if not note_prefix_ok(data):
        problems.append("the document does not start with the planner's note (sha256 mismatch)")
    text = data.decode()
    tables = (Path(out) / "NOISE_TABLES.md").read_text()
    gen, have = parse_blocks(tables), parse_blocks(text)
    for name in sorted(set(gen) | set(have)):
        if name not in have:
            problems.append(f"block {name} is not in the document")
        elif name not in gen:
            problems.append(f"block {name} of the document has no generated block")
        elif have[name] != gen[name]:
            problems.append(f"block {name} of the document differs from NOISE_TABLES.md")
    bad = numbers_not_found(text, tables)
    if bad:
        problems.append(f"numbers of the prose that are in no block and not in the note: {sorted(set(bad))}")
    return problems


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="write the tables and paste the blocks")
    r.add_argument("--out", default=str(OUT))
    r.add_argument("--no-doc", action="store_true", help="do not touch the document")
    r.add_argument("--allow-dirty", action="store_true", help="tests only: run with uncommitted code")
    sub.add_parser("readings", help="paste only the readings block into the document")
    sub.add_parser("check", help="check the document")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        res = run(out=Path(a.out), paste=not a.no_doc, allow_dirty=a.allow_dirty)
        print(f"wrote {len(res['tables'])} tables, {len(res['blocks'])} blocks, rows used {res['rows_used']}")
        return 0
    if a.cmd == "readings":
        paste_readings()
        print("readings block pasted")
        return 0
    problems = check()
    for p in problems:
        print("PROBLEM:", p)
    print("document check:", "passed" if not problems else f"{len(problems)} problem(s)")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
