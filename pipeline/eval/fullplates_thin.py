"""docs/FULL_PLATES_THIN.md, stage 4B: the arm "thin sheet by name" scored on full plates.  Arithmetic over rows that exist (stage 3's true-mask rows, stage 2's chain rows) and over the frozen prior table of
stage 4A (results/fullplates/thin/prior_table.csv, read, never written).  No scan is run, no cluster is used, no language model is called, no sealed set of CONFIRM-2 and no held-out single-food TEST file
is read.  numpy / pandas only.

    python -m eval.fullplates_thin identity   the base arms R0, C1, C2 with the chain's rows and the true-mask rows reproduce stages 1 and 2 (no arm T exists yet) -> identity4.json
    python -m eval.fullplates_thin score      FIT, validation and read-out cells of G and K, every arm and variant, HOLD rows dropped at the load -> score4.json, rows_thin.csv.gz, the tables
    python -m eval.fullplates_thin decide     rule 0.6 for the four arms, amendment A2 (stage 2's five conditions, with stage 2's own functions), the expectations -> decision4.json
    python -m eval.fullplates_thin hold       once, after decision4.json is committed: the HOLD items, the second gate, expectation (g) -> hold4.json and tables
Run from `pipeline/` (or with PYTHONPATH=pipeline).

The arms (0.3 with A1, A3).  For a base arm X in {C1, C2} (stage 1's blend and plane closing; imported, not re-implemented) and an item with name n, footprint A (cm^2) and median height h (mm):
    T(X)  = min(V_X, A t / 10)  if n is in S  (A1: the class of 0.2 with both confidences at least 0.8), h <= H and A <= L^2 / 100, else V_X
    T2(X) = the same with S2 (A3: the air condition replaced by "air_under true by both models OR thickness_mm.high at most 4 mm by both models")
t, H, L are the geometric means of the two models' typical thickness, piece height and piece length (thinprior.class_numbers).  A name that is not in the table is in no class.  A missed item has volume
0 and APE 100 in every arm.  An item is AFFECTED by an arm when the arm's volume differs from the base arm's.  Read-outs: T_cap, T_one, T_flat, T_any, T_nosize, T2_nosize and, on K, T_true and
T2_true (the name of the matched ground-truth item in place of the chain's).

Reused, not re-implemented: the arms, bands, bootstrap draws, interval tables and plate totals of eval.fullplates_blend (stage 1), eval.fullplates_chain (stage 2: the join, the five conditions of 0.6 --
core_numbers, rule_inputs, evaluate_rule --, the plate frame) and eval.size_policy_study; the class numbers of eval.thinprior.  The five conditions of stage 2 are computed by stage 2's own
`core_numbers`: for the duration of that call `stage2_arms` replaces the module-level `item_arms`, `nonrow_arms`, `plate_frame` and the constant `PAIRS` of eval.fullplates_chain by wrappers that add
the arms T(X) and T2(X) to what stage 2's functions return, and restores them afterwards (an identity test: with no arm added every number equals the unwrapped call, and equals the committed score2.json).
"""
from __future__ import annotations

import argparse
import collections
import contextlib
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from eval import fullplates_blend as FB
from eval import fullplates_chain as FC
from eval import fullplates_layer as FL
from eval import size_policy as SP
from eval import size_policy_study as SS
from eval import szp_meta as META
from eval import thinprior as TP

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "results/fullplates/thin"
DOC = REPO / "docs/FULL_PLATES_THIN.md"
G_ROWS = REPO / "results/fullplates/stage3/rows_slim3.csv.gz"
K_DIR = REPO / "results/fullplates/stage2"
S1_CORE = REPO / "results/fullplates/stage1/core.json"
CODE_FILES = ("pipeline/eval/fullplates_thin.py", "pipeline/tests/test_fullplates_thin.py")
TABLE_SHA256 = "2a18de742cd440a07b5bfca33dda545687da26b5a38582e7205e8f9cf5c00468"           # the frozen prior table (commit 4991aeaf)
PLANNER_PARTS = (("DECL_STAGE4.md", 14224, "2f288298df4f4683554ca50d44afa302a226de880ec09e73156b875325aa8a4c"),
                 ("AMEND_STAGE4_A1.md", 1214, "c2e9404cee8a9844081a633e6a1e6cedb152d0ff614227a14dd333a6427b5663"),
                 ("AMEND_STAGE4_A2.md", 1221, "328f0cc97edfb1dc423273758aff0cc8d429a9c83c64dd315623a9efae21455e"),
                 ("AMEND_STAGE4_A3.md", 3888, "6061bec92dedf9a4e70cfbe6c9313b35dffaaa3c0960298a297db4a487af6619"))
PLANNER_BYTES = sum(n for _, n, _ in PLANNER_PARTS)

SEED_FAMILY, SEED_SCENE = SS.SEED_FAMILY, SS.SEED_SCENE                                     # 20261204, 20261205
B_DEFAULT = SS.B_DEFAULT                                                                     # 10 000
TOL = SS.TOL                                                                                 # 1e-9: a comparison at a limit is inclusive with this tolerance
CHIPS = "tortilla chips"

# ------------------------------------------------------------------ declared constants
FLAT_HIGH_MM = 4.0                                                                           # A3: thickness_mm.high at most 4 mm by both models (inclusive)
MIN_AFFECTED = 20                                                                            # 0.6 condition 1: at least 20 affected items in each cell
VAL_LIMIT_PP = 0.25                                                                          # 0.6 condition 2: validation, not worse by more than 0.25 point
WORSE_PP = 10.0                                                                              # 0.6 condition 3: "more than 10 points worse"
WORSE_SHARE_MAX = 0.25                                                                       # 0.6 condition 3: at most a quarter
EXP_C = (10.0, 35.0)                                                                         # 0.8 (c): median APE of the chips under T(C2), percent
EXP_D_FOUND_MIN = 0.80                                                                       # 0.8 (d): at least 80 % of the found true chips carry a name in S
EXP_D2_RANGE = (0.50, 0.75)                                                                  # A3 (d): between 50 and 75 % carry the name "tortilla chips"
EXP_D_NOT_CHIPS_MAX = 0.15                                                                   # (d): at most 15 % of the affected FIT items are not chips by truth
EXP_E = {"T": {"mean": (5.0, 18.0), "median": (0.5, 2.5)}, "T2": {"mean": (4.0, 14.0), "median": (0.3, 2.0)}}
EXP_F_MAX = 3                                                                                # (f): at most 3 validation items affected
EXP_G_SHARE = 0.05                                                                           # (g): fewer than 5 % of the HOLD items affected

# ------------------------------------------------------------------ arms and cells
BASE_X = ("C1", "C2")
SPECS = {"T": {"variant": "S", "size": True, "name": "chain", "label": "class as first declared"},
         "T2": {"variant": "S2", "size": True, "name": "chain", "label": "class changed after the prior table was read, before any volume was computed"},
         "T_cap": {"variant": "cap", "size": True, "name": "chain", "label": "read-out: the models' high thickness"},
         "T_one": {"variant": "one", "size": True, "name": "chain", "label": "read-out: class by either model"},
         "T_flat": {"variant": "flat", "size": True, "name": "chain", "label": "read-out: also flat thin sheets"},
         "T_any": {"variant": "any", "size": True, "name": "chain", "label": "read-out: without the confidence condition"},
         "T_nosize": {"variant": "S", "size": False, "name": "chain", "label": "read-out: T without the two size conditions"},
         "T2_nosize": {"variant": "S2", "size": False, "name": "chain", "label": "read-out: T2 without the two size conditions"},
         "T_true": {"variant": "S", "size": True, "name": "true", "label": "read-out: T with the true name of the matched item"},
         "T2_true": {"variant": "S2", "size": True, "name": "true", "label": "read-out: T2 with the true name of the matched item"}}
DECISION_SPECS = ("T", "T2")
DECISION_ARMS = tuple(f"{s}_{x}" for s in DECISION_SPECS for x in BASE_X)                   # T_C1, T_C2, T2_C1, T2_C2
BASE_ARMS = ("R0", "C2", "C1")
VARIANTS = ("S", "S2", "cap", "one", "flat", "any")
RULE_CELLS = ("G/ip", "G/v3b", "K/ip", "K/v3b")                                              # the four cells of 0.6 (G and K, each under iphone_v2 and lidar_v3b)
WORSE_CELLS = ("K/ip", "K/v3b")
SENSOR_OF = {"ip": "iphone_v2", "v3b": "lidar_v3b"}
G_CELLS = {"ip": ("fit", "ip", "FIT_T2_ip"), "v3b": ("fit", "v3b", "FIT_T2_v3b"), "val": ("val", "ip", "C_T2_ip"), "T0_ip": ("readout", "ip", "FIT_T0_ip"),
           "T0_v3b": ("readout", "v3b", "FIT_T0_v3b"), "D_T0": ("readout", "ip", "D_T0_ip"), "D_T2": ("readout", "ip", "D_T2_ip")}
G_HOLD_CELLS = {"ip": "A_T2_ip", "v3b": "A_T2_v3b"}
ROLE_OF_K = {"K/ip": ("fit", "ip"), "K/v3b": ("fit", "v3b"), "K/val": ("val", "ip")}
RESULT_BLOCK = "thin_outcome"
DECISION_FILES = ("decision4.json", "score4.json", "identity4.json", "rows_thin.csv.gz", "cells4.csv", "TABLES_THIN.md")


def _fail(msg: str):
    raise SystemExit("REFUSED: " + msg)


sha256_file, sha256_bytes, dump, load_json = FB.sha256_file, FB.sha256_bytes, FB.dump, FB.load_json


# ------------------------------------------------------------------ names and the class (0.2 with A1, A3)
def norm_name(x) -> str:
    """A name as it is matched to the table: as written, surrounding white space stripped, nothing else (no case folding); anything that is not text is the empty name."""
    return x.strip() if isinstance(x, str) else ""


MODEL_KEYS = ("sheet", "air_under", "thk_low", "thk_typ", "thk_high", "dim_mm", "height_mm", "confidence", "parse")


def model_view(row: dict, j: str) -> dict:
    return {k: row[f"{j}_{k}"] for k in MODEL_KEYS}


def _pos(x) -> bool:
    return x is not None and x > 0


def _confidence(x: dict) -> float:
    return x["confidence"] if x["confidence"] is not None else 0.0


def pair_class(a: dict, b: dict, air: str, with_confidence: bool) -> bool:
    """The class of 0.2 for the two models' answers a (J1) and b (J2): `sheet` true by both, the air condition (`air` = "both": air_under true by both, the class S of A1; "both_or_flat": air_under true by both
    OR thickness_mm.high at most 4 mm by both, the class S2 of A3), the three numeric fields in both (finite and above 0), both typical thicknesses at most 8 mm (inclusive), their ratio below 2 (exclusive),
    and with `with_confidence` both confidences at least 0.8 (inclusive; missing counts as 0)."""
    if any(x["sheet"] is not True for x in (a, b)):
        return False
    both_air = a["air_under"] is True and b["air_under"] is True
    if air == "both":
        if not both_air:
            return False
    elif air == "both_or_flat":
        if not (both_air or all(x["thk_high"] is not None and x["thk_high"] <= FLAT_HIGH_MM for x in (a, b))):
            return False
    else:
        raise ValueError(f"unknown air rule {air!r}")
    if not all(_pos(x[f]) for x in (a, b) for f in TP.NUMERIC):
        return False
    if any(x["thk_typ"] > TP.THICKNESS_MAX_MM for x in (a, b)):
        return False
    lo, hi = sorted((a["thk_typ"], b["thk_typ"]))
    if not hi < TP.RATIO_BELOW * lo:
        return False
    if with_confidence and any(_confidence(x) < TP.CONFIDENCE_MIN for x in (a, b)):
        return False
    return True


def single_ok(x: dict) -> bool:
    """T_one: one model alone satisfies the per-model conditions of S (sheet and air_under true, the three numbers, typical thickness at most 8 mm, confidence at least 0.8)."""
    return bool(x["sheet"] is True and x["air_under"] is True and all(_pos(x[f]) for f in TP.NUMERIC) and x["thk_typ"] <= TP.THICKNESS_MAX_MM and _confidence(x) >= TP.CONFIDENCE_MIN)


def class_of(a: dict, b: dict, variant: str):
    """(in the class, (t mm, H mm, L mm) or None) for one of VARIANTS.  S: A1's class; S2: A3's; any: 0.2 without the confidence condition (T_any); flat: S2's air rule without the confidence condition
    (T_flat); cap: S with t = the geometric mean of the two `high` thicknesses (T_cap); one: either model alone, its own numbers, the geometric means when both qualify (T_one)."""
    if variant == "S":
        ok = pair_class(a, b, "both", True)
    elif variant == "S2":
        ok = pair_class(a, b, "both_or_flat", True)
    elif variant == "any":
        ok = pair_class(a, b, "both", False)
    elif variant == "flat":
        ok = pair_class(a, b, "both_or_flat", False)
    elif variant == "cap":
        if not (pair_class(a, b, "both", True) and _pos(a["thk_high"]) and _pos(b["thk_high"])):
            return False, None
        _, H, L = TP.class_numbers(a, b)
        return True, (TP.gmean2(a["thk_high"], b["thk_high"]), H, L)
    elif variant == "one":
        oa, ob = single_ok(a), single_ok(b)
        if oa and ob:
            return True, TP.class_numbers(a, b)
        if oa or ob:
            x = a if oa else b
            return True, (x["thk_typ"], x["height_mm"], x["dim_mm"])
        return False, None
    else:
        raise ValueError(f"unknown class variant {variant!r}")
    return (True, TP.class_numbers(a, b)) if ok else (False, None)


class Prior:
    """The frozen table as arrays: for each class variant the names that are in it with their (t, H, L); a name that is not in the table is in no class."""

    def __init__(self, table: dict):
        self.table = table
        self.members = {v: {} for v in VARIANTS}
        for name, row in table.items():
            a, b = model_view(row, "j1"), model_view(row, "j2")
            for v in VARIANTS:
                ok, nums = class_of(a, b, v)
                if ok:
                    self.members[v][name] = nums

    def known(self, name) -> bool:
        return norm_name(name) in self.table

    def names_in(self, variant: str) -> list:
        return sorted(self.members[variant])

    def lookup(self, names, variant: str):
        """(in_class, t, H, L) arrays for the names (NaN where the name is in no class)."""
        m = self.members[variant]
        n = len(names)
        cls, t, H, L = np.zeros(n, bool), np.full(n, np.nan), np.full(n, np.nan), np.full(n, np.nan)
        for i, x in enumerate(names):
            hit = m.get(norm_name(x))
            if hit is not None:
                cls[i], t[i], H[i], L[i] = True, hit[0], hit[1], hit[2]
        return cls, t, H, L

    def unknown(self, names) -> collections.Counter:
        """The names that are not in the table (as matched: stripped), with their counts; the empty name counts as one."""
        return collections.Counter(norm_name(x) for x in names if norm_name(x) not in self.table)


# ------------------------------------------------------------------ the arm (0.3)
def thin_arm(vx, area, height, cls, t, H, L, size_conditions: bool = True):
    """T(X) = min(V_X, A t / 10) if the name is in the class, h <= H and A <= L^2 / 100, else V_X.  A in cm^2, t, H, L, h in mm.  `size_conditions` False drops the two size conditions (T_nosize).
    Returns (volumes, affected) with affected = the volume differs from V_X.  The arm never raises a volume; a missing footprint or height leaves the item on V_X."""
    vx, area, height = np.asarray(vx, float), np.asarray(area, float), np.asarray(height, float)
    with np.errstate(invalid="ignore"):
        cap = area * np.asarray(t, float) / 10.0
        size_ok = ((height <= np.asarray(H, float)) & (area <= np.asarray(L, float) ** 2 / 100.0)) if size_conditions else np.ones(len(vx), bool)
        use = np.asarray(cls, bool) & size_ok & np.isfinite(cap)
    v = np.where(use, np.minimum(vx, cap), vx)
    return v, v != vx


def binding(vx, area, height, cls, t, H, L) -> dict:
    """How often each size condition keeps an item whose name is in the class on the measured volume: items in the class, failing only the height condition, only the area condition, both, passing
    both (then capped when A t / 10 is below V_X, else unchanged)."""
    vx, area, height = np.asarray(vx, float), np.asarray(area, float), np.asarray(height, float)
    cls = np.asarray(cls, bool)
    with np.errstate(invalid="ignore"):
        h_ok = height <= np.asarray(H, float)
        a_ok = area <= np.asarray(L, float) ** 2 / 100.0
        cap = area * np.asarray(t, float) / 10.0
        both = cls & h_ok & a_ok
        return {"in_class": int(cls.sum()), "fail_height_only": int((cls & ~h_ok & a_ok).sum()), "fail_area_only": int((cls & h_ok & ~a_ok).sum()), "fail_both": int((cls & ~h_ok & ~a_ok).sum()),
                "pass_both": int(both.sum()), "pass_both_capped": int((both & (cap < vx)).sum()), "pass_both_cap_not_below_v": int((both & ~(cap < vx)).sum())}


def thin_arms(base: dict, names, true_names, area, height, prior: Prior, specs=None):
    """{arm: volumes} and {arm: affected} for every spec and base arm X in BASE_X; base = {X: V_X}; `true_names` None leaves out the specs that read the true name."""
    specs = SPECS if specs is None else specs
    outs, aff = {}, {}
    for s, spec in specs.items():
        nm = true_names if spec["name"] == "true" else names
        if nm is None:
            continue
        cls, t, H, L = prior.lookup(nm, spec["variant"])
        for x in BASE_X:
            v, a = thin_arm(base[x], area, height, cls, t, H, L, spec["size"])
            outs[f"{s}_{x}"], aff[f"{s}_{x}"] = v, a
    return outs, aff


def base_of(arm: str) -> str:
    return arm.rsplit("_", 1)[1]


def spec_of(arm: str) -> str:
    return arm.rsplit("_", 1)[0]


# ------------------------------------------------------------------ frames (G: true masks, true names; K: the chain's masks and names)
G_COLS = ("scene", "family", "name", "f_footprint_cm2", "height_med_mm", "true_vol_ml", "geom_vol_ml", "dual_v_carve", "dual_v_plane")


def g_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Rows of rows_slim3.csv.gz (one cell) as the canonical frame: name = `name` (the truth's own name), A = f_footprint_cm2, h = height_med_mm, the arms R0 / C2 / C1 of stage 1 (FB.frame_arms)."""
    miss = [c for c in G_COLS if c not in df.columns]
    if miss:
        raise KeyError(f"the G rows lack the columns {miss}")
    df = df.reset_index(drop=True)
    arms = FB.frame_arms(df)
    names = [norm_name(x) for x in df["name"]]
    return pd.DataFrame({"scene": df["scene"].astype(str).to_numpy(), "family": df["family"].astype(str).to_numpy(), "name": names, "true_name": names, "area": df["f_footprint_cm2"].astype(float).to_numpy(),
                         "height": df["height_med_mm"].astype(float).to_numpy(), "vt": df["true_vol_ml"].astype(float).to_numpy(), "found": np.ones(len(df), bool),
                         "R0": arms["R0"], "C2": arms["C2"], "C1": arms["C1"]})


def k_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Prepared chain rows (eval.fullplates_chain.prepare_frame plus `chain_name`) as the canonical frame: name = the chain item's `item_name` (empty for a missed item), true_name = the matched
    ground-truth item's name, A = footprint_cm2, h = height_med_mm of the chain row, the arms R0 / C2 / C1 of stage 2 (FC.item_arms; a missed item has volume 0)."""
    df = df.reset_index(drop=True)
    outs = FC.item_arms(df, arms=BASE_ARMS)
    return pd.DataFrame({"scene": df["scene"].astype(str).to_numpy(), "family": df["family"].astype(str).to_numpy(), "name": [norm_name(x) for x in df["chain_name"]],
                         "true_name": [norm_name(x) for x in df["true_name"]], "area": df["footprint_cm2"].astype(float).to_numpy(), "height": df["height_med_mm"].astype(float).to_numpy(),
                         "vt": df["true_vol_ml"].astype(float).to_numpy(), "found": df["found"].to_numpy(float) == 1, "R0": outs["R0"], "C2": outs["C2"], "C1": outs["C1"]})


def chain_name_lookup(repo: Path = REPO) -> dict:
    """{(root, scene, chain_item_id): item_name} of the three-volume rows of stage 2 (the chain's own names; the rows hold no truth)."""
    lut = {}
    for root in FC.ROOTS:
        tv = FC.read_chain_rows(Path(repo) / FC.SRC[root]["tv"], root)
        for s, c, n in zip(tv["scene"], tv["chain_item_id"], tv["item_name"]):
            lut[(root, str(s), int(c))] = n
    return lut


def attach_names(frame: pd.DataFrame, lut: dict) -> pd.DataFrame:
    """Adds `chain_name`: the `item_name` of the chain item `row_item` of a found item (by root, scene and chain item id), the empty name for a missed item; a found item without a chain row is an error."""
    f = frame.copy()
    found = f["found"].to_numpy(float) == 1
    names = []
    for r, s, ri, ok in zip(f["root"], f["scene"], f["row_item"], found):
        if not ok:
            names.append("")
            continue
        key = (str(r), str(s), int(ri))
        if key not in lut:
            raise KeyError(f"no chain row for the found item {key}")
        names.append(norm_name(lut[key]))
    f["chain_name"] = names
    return f


def load_k(out: Path = K_DIR, repo: Path = REPO, keep_hold: bool = False, lut: dict | None = None) -> FC.Chain:
    """Stage 2's rows without the plates its identity gate left out; HOLD items are dropped right here unless keep_hold; every frame gets the chain's names."""
    ident = load_json(Path(out) / "identity2.json")
    if not ident.get("passed"):
        _fail("stage 2's identity gate did not pass (identity2.json)")
    chain = FC.load_chain(Path(out), ident, repo, keep_hold)
    lut = chain_name_lookup(repo) if lut is None else lut
    for attr in ("fit", "val", "hold", "sealed_all"):
        d = getattr(chain, attr)
        if d is not None:
            setattr(chain, attr, attach_names(d, lut))
    return chain


def load_g(repo: Path = REPO, keep_hold: bool = False, path: Path | None = None) -> FB.Rows:
    """Stage 1's loader on stage 3's rows (rows_slim3.csv.gz): the HOLD rows are dropped right here unless keep_hold."""
    return FL.load_rows3(Path(path) if path else Path(repo) / "results/fullplates/stage3/rows_slim3.csv.gz", keep_hold=keep_hold, repo=repo)


def g_inputs(rows: FB.Rows) -> dict:
    """{'fit_all': every FIT row of G (the label sets of the draws), 'cells': {key: (role, sensor, rows)}} from stage 1's units."""
    return {"fit_all": rows.fit, "cells": {k: (role, sen, rows.units[unit]) for k, (role, sen, unit) in G_CELLS.items()}}


# ------------------------------------------------------------------ statistics of one arm against its base on one cell
def _med(x) -> float:
    return float(np.median(x)) if len(x) else float("nan")


def _mean(x) -> float:
    return float(np.mean(x)) if len(x) else float("nan")


def compare_arm(vt, found, ox, ot, draws_s=None, idx_s=None, draws_f=None, idx_f=None) -> dict:
    """The arm `ot` against its base `ox` on one cell.  APE = 100 |V / V_g - 1| (a missed item has volume 0, APE 100).  An item is affected when its volume differs.  On the affected items: the median and
    mean APE before (base) and after, the difference of the medians (arm minus base) with the percentile interval over the shared cluster draws of the scenes (`draws_s`, `idx_s` = the cluster index of
    every row of the cell) and of the families; replicates without an affected item are dropped from the interval and counted (`nan_draws_*`); `n_worse10` = affected items whose APE is more than 10
    points higher under the arm."""
    vt, found = np.asarray(vt, float), np.asarray(found, bool)
    ox, ot = np.asarray(ox, float), np.asarray(ot, float)
    aff = ot != ox
    ex, et = SP.ape(ox, vt), SP.ape(ot, vt)
    r = {"n": int(len(vt)), "n_found": int(found.sum()), "n_affected": int(aff.sum()), "share_affected": float(aff.sum() / len(vt)) if len(vt) else float("nan"),
         "med_x": _med(ex), "med_t": _med(et), "mean_x": _mean(ex), "mean_t": _mean(et), "p90_x": float(np.percentile(ex, 90)) if len(ex) else float("nan"),
         "p90_t": float(np.percentile(et, 90)) if len(et) else float("nan"), "signed_x": _med(SP.signed(ox[found], vt[found])), "signed_t": _med(SP.signed(ot[found], vt[found])),
         "aff_med_x": float("nan"), "aff_med_t": float("nan"), "aff_mean_x": float("nan"), "aff_mean_t": float("nan"), "aff_diff": float("nan"), "n_worse10": 0}
    for kind in ("scene", "family"):
        r[f"aff_diff_{kind}_lo"] = r[f"aff_diff_{kind}_hi"] = float("nan")
        r[f"nan_draws_{kind}"] = 0
    if aff.any():
        ax, at = ex[aff], et[aff]
        r.update(aff_med_x=_med(ax), aff_med_t=_med(at), aff_mean_x=_mean(ax), aff_mean_t=_mean(at), aff_diff=_med(at) - _med(ax), n_worse10=int((at - ax > WORSE_PP + TOL).sum()))
        for kind, draws, idx in (("scene", draws_s, idx_s), ("family", draws_f, idx_f)):
            if draws is None:
                continue
            d = draws.medians(at, np.asarray(idx)[aff]) - draws.medians(ax, np.asarray(idx)[aff])
            r[f"aff_diff_{kind}_lo"], r[f"aff_diff_{kind}_hi"] = SS.interval(d)
            r[f"nan_draws_{kind}"] = int(np.isnan(d).sum())
    return r


# ------------------------------------------------------------------ the rule of 0.6 (three conditions), applied to plain numbers
def rule06(cells: dict, val: dict, worse_cells=WORSE_CELLS) -> dict:
    """The rule of 0.6 for one arm T(X).  cells[label] (the four RULE_CELLS) = compare_arm numbers of the affected FIT items and of all FIT items of the cell; val[side] (G, K) = {med_x, med_t,
    plate_med_x, plate_med_t}: the median item APE and the median per-plate total APE of X and of the arm on the validation plates.  A comparison at a limit is inclusive with the tolerance of 1e-9;
    "lower" and "below 0" are strict.
      1. in each cell: at least 20 affected items, median APE of the arm lower than the base's on them, scene-clustered interval of the difference of medians with its upper end below 0;
      2. in each cell: median and mean APE over all FIT items not larger; validation (G and K): median item APE and median per-plate total APE not worse by more than 0.25 point;
      3. on K, under each sensor model: at most a quarter of the affected items have an APE more than 10 points higher under the arm."""
    c1 = {}
    for lab in RULE_CELLS:
        c = cells[lab]
        r = {"n_affected": int(c["n_affected"]), "med_x": c["aff_med_x"], "med_t": c["aff_med_t"], "diff": c["aff_diff"], "hi": c["aff_diff_scene_hi"]}
        r["n_ok"], r["lower"], r["below_0"] = bool(r["n_affected"] >= MIN_AFFECTED), bool(r["med_t"] < r["med_x"]), bool(r["hi"] < 0)
        r["pass"] = r["n_ok"] and r["lower"] and r["below_0"]
        c1[lab] = r
    c1["pass"] = all(c1[lab]["pass"] for lab in RULE_CELLS)
    c2 = {"cells": {}, "val": {}}
    for lab in RULE_CELLS:
        c = cells[lab]
        r = {"med_x": c["med_x"], "med_t": c["med_t"], "mean_x": c["mean_x"], "mean_t": c["mean_t"]}
        r["median_ok"], r["mean_ok"] = bool(r["med_t"] <= r["med_x"] + TOL), bool(r["mean_t"] <= r["mean_x"] + TOL)
        r["pass"] = r["median_ok"] and r["mean_ok"]
        c2["cells"][lab] = r
    for side in ("G", "K"):
        v = val[side]
        r = {"med_x": v["med_x"], "med_t": v["med_t"], "plate_med_x": v["plate_med_x"], "plate_med_t": v["plate_med_t"], "limit": VAL_LIMIT_PP}
        r["median_diff"], r["plate_diff"] = r["med_t"] - r["med_x"], r["plate_med_t"] - r["plate_med_x"]
        r["median_ok"], r["plate_ok"] = bool(r["median_diff"] <= VAL_LIMIT_PP + TOL), bool(r["plate_diff"] <= VAL_LIMIT_PP + TOL)
        r["pass"] = r["median_ok"] and r["plate_ok"]
        c2["val"][side] = r
    c2["pass"] = all(c2["cells"][lab]["pass"] for lab in RULE_CELLS) and all(c2["val"][s]["pass"] for s in ("G", "K"))
    c3 = {}
    for lab in worse_cells:
        c = cells[lab]
        n = int(c["n_affected"])
        r = {"n_affected": n, "n_worse": int(c["n_worse10"]), "share": (c["n_worse10"] / n) if n else 0.0, "limit": WORSE_SHARE_MAX}
        r["pass"] = bool(r["share"] <= WORSE_SHARE_MAX + TOL)
        c3[lab] = r
    c3["pass"] = all(c3[lab]["pass"] for lab in worse_cells)
    failing = [k for k, c in (("1", c1), ("2", c2), ("3", c3)) if not c["pass"]]
    return {"cond1": c1, "cond2": c2, "cond3": c3, "holds": not failing, "failing": failing}


def rule_inputs06(rec: dict, arm: str) -> tuple:
    """(cells, val) of one arm from a score record, in the form `rule06` reads."""
    x = base_of(arm)
    cells = {lab: rec["cmp"][arm][lab] for lab in RULE_CELLS}
    val = {s: {"med_x": rec["val"][x][s]["med_item"], "med_t": rec["val"][arm][s]["med_item"], "plate_med_x": rec["val"][x][s]["med_plate"], "plate_med_t": rec["val"][arm][s]["med_plate"]}
           for s in ("G", "K")}
    return cells, val


def second_gate(hold_k: dict) -> dict:
    """0.6, the second gate: if on the HOLD items of K the mean APE of T(X) is larger than that of X under either sensor model, T(X) is not offered as part of a primary arm of CONFIRM-2 (it may still be
    registered as a secondary arm).  hold_k[label] = {mean_x, mean_t} for K/ip and K/v3b; larger = mean_t above mean_x by more than the tolerance."""
    per = {lab: {"mean_x": hold_k[lab]["mean_x"], "mean_t": hold_k[lab]["mean_t"], "larger": bool(hold_k[lab]["mean_t"] > hold_k[lab]["mean_x"] + TOL)} for lab in WORSE_CELLS}
    return {"cells": per, "triggered": any(v["larger"] for v in per.values())}


def offered_as_primary(holds06: bool, meets_a2: bool, gate_triggered: bool | None = None) -> bool:
    """A2: an arm T(X) is offered as a primary arm only if it holds by 0.6 AND meets stage 2's five conditions; after the HOLD step the second gate must not be triggered either."""
    return bool(holds06 and meets_a2 and not gate_triggered)


# ------------------------------------------------------------------ the five conditions of stage 2, with stage 2's own functions
@contextlib.contextmanager
def stage2_arms(prior: Prior, specs=None):
    """For the duration of the `with`: eval.fullplates_chain.item_arms, nonrow_arms and plate_frame and its constant PAIRS are replaced by wrappers that add the arms T(X) / T2(X) (the specs in `specs`,
    default T and T2) to what the originals return, reading the chain item's name from the frame's `chain_name` (items) or `item_name` (kept chain items that are no row); restored afterwards, also
    after an exception.  With `specs` = {} the wrappers add nothing and every function of stage 2 returns what it returns unwrapped."""
    specs = {s: SPECS[s] for s in DECISION_SPECS} if specs is None else specs
    saved = (FC.item_arms, FC.nonrow_arms, FC.plate_frame, FC.PAIRS)
    orig_items, orig_non, orig_plate = saved[0], saved[1], saved[2]
    arm_names = tuple(f"{s}_{x}" for s in specs for x in BASE_X)

    def item_arms(df, arms=FC.ALL_ARMS):
        base = orig_items(df, arms)
        if not specs or tuple(arms) == ("R0",):
            return base
        extra, _ = thin_arms({x: base[x] for x in BASE_X}, df["chain_name"].tolist(), None, df["footprint_cm2"], df["height_med_mm"], prior, specs)
        return {**base, **extra}

    def nonrow_arms(nonrow, arms=FC.ALL_ARMS):
        base = orig_non(nonrow, arms)
        if not specs or tuple(arms) == ("R0",):
            return base
        if not len(nonrow):
            return {**base, **{a: np.zeros(0) for a in arm_names}}
        extra, _ = thin_arms({x: base[x] for x in BASE_X}, nonrow["item_name"].tolist(), None, nonrow["footprint_cm2"], nonrow["height_med_mm"], prior, specs)
        return {**base, **extra}

    def plate_frame(items, outs, nonrow, nonrow_outs, arms=None):
        return orig_plate(items, outs, nonrow, nonrow_outs, arms=tuple(outs))

    try:
        FC.item_arms, FC.nonrow_arms, FC.plate_frame = item_arms, nonrow_arms, plate_frame
        FC.PAIRS = saved[3] + tuple((a, "R0") for a in arm_names)
        yield
    finally:
        FC.item_arms, FC.nonrow_arms, FC.plate_frame, FC.PAIRS = saved


def stage2_core(chain: FC.Chain, prior: Prior, B: int = B_DEFAULT, specs=None) -> dict:
    """Stage 2's `core_numbers` on its FIT, validation and kept-chain-item rows, with the arms T(X) and T2(X) added (see `stage2_arms`)."""
    with stage2_arms(prior, specs):
        return FC.core_numbers(chain.fit, chain.val, chain.nonrow_val, B)


def stage2_verdicts(core: dict, arms) -> dict:
    """Stage 2's rule (evaluate_rule on rule_inputs) for the arms, from a core record."""
    return {a: FC.evaluate_rule(FC.rule_inputs(core, a), a) for a in arms}


def leaves(x, path=()):
    """(path, number) of every number in a nested dict / list."""
    if isinstance(x, dict):
        for k, v in x.items():
            yield from leaves(v, path + (str(k),))
    elif isinstance(x, (list, tuple)):
        for i, v in enumerate(x):
            yield from leaves(v, path + (str(i),))
    elif isinstance(x, (bool, np.bool_)) or x is None or isinstance(x, str):
        yield path, x
    else:
        yield path, float(x)


def max_leaf_diff(a, b) -> dict:
    """Largest absolute difference between the numbers of two nested records with the same keys; a key present in one only, or two different non-numbers, are listed."""
    la, lb = dict(leaves(a)), dict(leaves(b))
    only = sorted(set(la) ^ set(lb))
    worst, n = 0.0, 0
    other = []
    for p in sorted(set(la) & set(lb)):
        x, y = la[p], lb[p]
        if isinstance(x, float) and isinstance(y, float):
            n += 1
            if math.isnan(x) and math.isnan(y):
                continue
            worst = max(worst, abs(x - y)) if not (math.isnan(x) or math.isnan(y)) else float("inf")
        elif x != y:
            other.append("/".join(p))
    return {"max_abs_diff": worst, "n_numbers": n, "keys_in_one_only": ["/".join(p) for p in only][:20], "n_keys_in_one_only": len(only), "other_differences": other[:20]}


def blend_c1(vp, vc) -> np.ndarray:
    """C1 = exp(0.75 ln F(Vp) + 0.25 ln F(Vc)), F(v) = max(v, 1 mL): the owner's blend written out (plain numpy), for the identity gate."""
    return np.exp(0.75 * np.log(np.maximum(np.asarray(vp, float), 1.0)) + 0.25 * np.log(np.maximum(np.asarray(vc, float), 1.0)))


# ------------------------------------------------------------------ expectations of 0.8 (c) to (g) and of A3, judged mechanically
def in_range(x: float, lo: float, hi: float) -> bool:
    return bool(lo - TOL <= x <= hi + TOL)


def judge_c(chips_med: dict) -> dict:
    """(c) G: the median APE of the chips under the arm (X = C2) between 10 and 35 percent under each sensor model.  chips_med[sensor] = the median APE (NaN when no chip is in the cell)."""
    ok = {s: in_range(v, *EXP_C) for s, v in chips_med.items()}
    return {"values": dict(chips_med), "range": list(EXP_C), "held": bool(ok) and all(ok.values())}


def judge_d(spec: str, k: dict, not_chips_share: dict) -> dict:
    """(d) K, per sensor model.  T: at least 80 % of the found true chips carry a name in S.  T2 (A3): between 50 and 75 % carry the name "tortilla chips".  Both: at most 15 % of the affected FIT items are not
    chips by truth.  k[sensor] = {n_found_chips, n_in_class, n_named_chips}; not_chips_share[sensor] = {n_affected, n_not_chips}."""
    parts, ok_all = {}, True
    for s, v in k.items():
        n = v["n_found_chips"]
        share_class = v["n_in_class"] / n if n else float("nan")
        share_named = v["n_named_chips"] / n if n else float("nan")
        first = (share_class >= EXP_D_FOUND_MIN - TOL) if spec == "T" else in_range(share_named, *EXP_D2_RANGE)
        na = not_chips_share[s]["n_affected"]
        share_not = not_chips_share[s]["n_not_chips"] / na if na else 0.0
        second = bool(share_not <= EXP_D_NOT_CHIPS_MAX + TOL)
        parts[s] = {"n_found_chips": n, "share_in_class": share_class, "share_named_chips": share_named, "first_part": bool(first), "n_affected": na,
                    "share_affected_not_chips": share_not, "second_part": second}
        ok_all = ok_all and bool(first) and second
    return {"parts": parts, "held": bool(parts) and ok_all}


def judge_e(spec: str, falls: dict, holds: dict) -> dict:
    """(e) both arms T(C1) and T(C2) (resp. T2) hold by the rule, and on the FIT items of K the mean APE falls by 5 to 18 points and the median by 0.5 to 2.5 (T) / 4 to 14 and 0.3 to 2 (T2), for each
    base arm and each sensor model.  falls[X][sensor] = {mean_fall, median_fall} (base minus arm, points); holds[X] = the arm holds by 0.6."""
    rng = EXP_E[spec]
    parts, ok_all = {}, all(holds.values())
    for x, per in falls.items():
        parts[x] = {}
        for s, f in per.items():
            ok = in_range(f["mean_fall"], *rng["mean"]) and in_range(f["median_fall"], *rng["median"])
            parts[x][s] = {**f, "in_range": bool(ok)}
            ok_all = ok_all and bool(ok)
    return {"holds": dict(holds), "parts": parts, "ranges": {k: list(v) for k, v in rng.items()}, "held": bool(ok_all)}


def judge_f(n_affected: dict) -> dict:
    """(f) validation: at most 3 items are affected (in G and in K)."""
    return {"n_affected": dict(n_affected), "limit": EXP_F_MAX, "held": all(v <= EXP_F_MAX for v in n_affected.values())}


def judge_g(hold_k: dict, gate: dict) -> dict:
    """(g) HOLD, K: fewer than 5 % of the HOLD items are affected (each sensor model; strict), and the second gate is not triggered."""
    shares = {lab: (hold_k[lab]["n_affected"] / hold_k[lab]["n"]) if hold_k[lab]["n"] else float("nan") for lab in WORSE_CELLS}
    return {"shares": shares, "limit": EXP_G_SHARE, "gate_triggered": bool(gate["triggered"]), "held": bool(all(v < EXP_G_SHARE for v in shares.values()) and not gate["triggered"])}


# ------------------------------------------------------------------ git, code state, refusals
def code_state(repo: Path = REPO) -> dict:
    head = FB._git("rev-parse", "HEAD", repo=repo)
    dirty = FB._git("status", "--porcelain", "--", *CODE_FILES, repo=repo)
    return {"git_head": head.stdout.strip() if head.returncode == 0 else None, "code_sha256": {f: sha256_file(Path(repo) / f) for f in CODE_FILES if (Path(repo) / f).exists()},
            "code_dirty": bool(dirty.stdout.strip()) if dirty.returncode == 0 else None}


def require_clean_code(allow_dirty: bool, repo: Path = REPO) -> dict:
    st = code_state(repo)
    if st["code_dirty"] is not False and not allow_dirty:
        _fail("the stage code differs from the committed state (or git cannot tell): commit it first, so that the output names the code that ran (--allow-dirty for a dry run)")
    return st


def planner_part_ok(data: bytes) -> bool:
    """The document begins with the planner's four files, each byte for byte (DECL_STAGE4.md, AMEND_STAGE4_A1.md, A2, A3), pinned by length and sha256."""
    pos = 0
    for _, n, sha in PLANNER_PARTS:
        if len(data) < pos + n or sha256_bytes(data[pos:pos + n]) != sha:
            return False
        pos += n
    return True


def require_planner_part(repo: Path = REPO, doc: Path = DOC, allow_dirty: bool = False) -> None:
    """Every stage starts only when the document holds the planner's declaration and its three amendments byte for byte, and (unless allow_dirty) when HEAD holds them too."""
    doc = Path(doc)
    if not doc.exists() or not planner_part_ok(doc.read_bytes()):
        _fail("docs/FULL_PLATES_THIN.md is missing or does not begin with the planner's declaration and amendments A1, A2, A3 (sha256 " + ", ".join(s[:12] for _, _, s in PLANNER_PARTS) + ")")
    if not allow_dirty:
        try:
            rel = str(doc.resolve().relative_to(Path(repo).resolve()))
        except ValueError:
            _fail("the document is outside the repository")
        c = FC.committed_bytes(rel, repo)
        if c is None or not planner_part_ok(c):
            _fail("HEAD does not hold the planner's part in docs/FULL_PLATES_THIN.md (commit it first)")


def require_files(files, repo: Path = REPO, allow_dirty: bool = False, what: str = "the files") -> None:
    miss = [str(f) for f in files if not Path(f).exists()]
    if miss:
        _fail(f"{what} are missing: " + ", ".join(miss))
    bad = [] if allow_dirty else FB.uncommitted(list(files), repo)
    if bad:
        _fail(f"{what} are not committed: " + "; ".join(bad))


def require_identity(out: Path = OUT, repo: Path = REPO, allow_dirty: bool = False) -> dict:
    """No number of an arm T before the identity gate has passed and its record is committed."""
    p = Path(out) / "identity4.json"
    if not p.exists():
        _fail("identity4.json is missing: the identity gate comes before any number of an arm T")
    j = load_json(p)
    if not j.get("passed"):
        _fail("the identity gate did not pass (identity4.json: passed is false)")
    require_files([p], repo, allow_dirty, "the identity record")
    return j


def load_prior(path: Path = TP.TABLE_CSV) -> Prior:
    """The frozen table, refused when its sha256 is not the frozen one."""
    if sha256_file(path) != TABLE_SHA256:
        _fail("prior_table.csv is not the frozen table (sha256 " + TABLE_SHA256[:16] + ")")
    return Prior(TP.load_table(path))


# ------------------------------------------------------------------ identity gate: the base arms reproduce stages 1 and 2
def prior_checks(prior: Prior) -> dict:
    """The class S computed here equals the table's own `in_S` on every name and its t, H and L to the nine significant digits the table holds; S has the four names of A3; S2 is S plus "tortilla chips"."""
    bad = [n for n, r in prior.table.items() if (n in prior.members["S"]) != bool(r["in_S"])
           or (r["in_S"] and any(abs(a - b) > 1e-8 * abs(b) for a, b in zip(prior.members["S"][n], (r["t_mm"], r["H_mm"], r["L_mm"]))))]
    any_bad = [n for n, r in prior.table.items() if (n in prior.members["any"]) != bool(r["in_S_any"])]
    s, s2 = prior.names_in("S"), prior.names_in("S2")
    return {"table_sha256": TABLE_SHA256, "n_names": len(prior.table), "S": s, "S2": s2, "S_equals_table": not bad, "S_mismatches": bad[:10], "any_equals_table": not any_bad,
            "S_is_the_four_names_of_A3": s == ["crisps", "potato chips", "potato crisps", "taco shell"], "S2_is_S_plus_tortilla_chips": s2 == sorted(s + [CHIPS]),
            "n_cap": len(prior.members["cap"]), "n_one": len(prior.members["one"]), "n_flat": len(prior.members["flat"]), "n_any": len(prior.members["any"])}


def stage_identity(out: Path = OUT, B: int = B_DEFAULT, allow_dirty: bool = False, repo: Path = REPO, doc: Path = DOC) -> dict:
    """The base arms with this module's rows: G's score block (stage 1's function on the FIT rows of rows_slim3.csv.gz) equals stage 1's committed core.json, K's score block and stage 2's core numbers
    (unwrapped and with the wrappers adding no arm) equal the committed score2.json; the chain's names attach to every found item; the table is the frozen one.  No arm T is computed."""
    require_planner_part(repo, doc, allow_dirty)
    code = require_clean_code(allow_dirty, repo)
    out = Path(out)
    t0 = time.time()
    originals = (FC.item_arms, FC.nonrow_arms, FC.plate_frame, FC.PAIRS)
    prior = load_prior(Path(repo) / "results/fullplates/thin/prior_table.csv")
    pc = prior_checks(prior)
    rows = load_g(repo)
    fit = rows.fit
    sb_g = FB.score_block(fit, FB.frame_arms(fit), FB.PAIRS, B)
    g_cmp = max_leaf_diff(sb_g, load_json(Path(repo) / "results/fullplates/stage1/core.json")["score"])
    g_arm = g_frame(rows.units["FIT_T2_ip"])
    gu = rows.units["FIT_T2_ip"]
    g_ind = {"R0": gu["geom_vol_ml"].to_numpy(float), "C2": gu["dual_v_plane"].to_numpy(float), "C1": blend_c1(gu["dual_v_plane"], gu["dual_v_carve"])}
    g_ind_diff = {a: float(np.max(np.abs(g_arm[a].to_numpy(float) - v))) for a, v in g_ind.items()}
    chain = load_k(Path(repo) / "results/fullplates/stage2", repo)
    sb_k = FB.score_block(chain.fit, FC.item_arms(chain.fit), FC.PAIRS, B)
    s2 = load_json(Path(repo) / "results/fullplates/stage2/score2.json")
    k_cmp = max_leaf_diff(sb_k, s2["score"])
    core_plain = FC.core_numbers(chain.fit, chain.val, chain.nonrow_val, B)
    core_wrapped = stage2_core(chain, prior, B, specs={})
    core_cmp = max_leaf_diff(core_plain, {k: s2[k] for k in ("score", "roots", "val", "b")})
    wrap_cmp = max_leaf_diff(core_plain, core_wrapped)
    k_frames = {lab: k_frame(chain.fit[chain.fit["root"] == r]) for lab, r in (("K/ip", "main"), ("K/v3b", "v3b_nom"))}
    k_ind_diff = {a: 0.0 for a in BASE_ARMS}
    for lab, r in (("K/ip", "main"), ("K/v3b", "v3b_nom")):
        d = chain.fit[chain.fit["root"] == r].reset_index(drop=True)
        fnd = d["found"].to_numpy(float) == 1
        ind = {"R0": d["v_stock"].to_numpy(float), "C2": d["v_plane"].to_numpy(float), "C1": blend_c1(d["v_plane"], d["v_carve"])}
        for a in BASE_ARMS:
            want = np.where(fnd, ind[a], 0.0)
            k_ind_diff[a] = max(k_ind_diff[a], float(np.max(np.abs(k_frames[lab][a].to_numpy(float) - want))))
    names = {"found_fit_items": int(sum(int(f["found"].sum()) for f in k_frames.values())), "found_without_name": int(sum(int(((f["name"] == "") & f["found"]).sum()) for f in k_frames.values())),
             "fit_names_not_in_table": dict(prior.unknown(np.concatenate([f["name"].to_numpy() for f in k_frames.values()]))),
             "g_names_not_in_table": dict(prior.unknown(g_arm["name"].to_numpy()))}
    hold_names = set(META.hold_list(repo))
    no_hold = not (set(fit["family"].astype(str)) & hold_names) and not (set(chain.fit["family"].astype(str)) & hold_names) and chain.hold is None and rows.hold is None
    checks = {"G_score_block_equals_stage1_core": g_cmp["max_abs_diff"] <= 1e-12 and not g_cmp["n_keys_in_one_only"] and not g_cmp["other_differences"],
              "G_arms_equal_independent_formula": all(v <= 1e-12 for v in g_ind_diff.values()), "K_arms_equal_independent_formula": all(v <= 1e-12 for v in k_ind_diff.values()),
              "K_score_block_equals_score2": k_cmp["max_abs_diff"] <= 1e-12 and not k_cmp["n_keys_in_one_only"] and not k_cmp["other_differences"],
              "K_core_equals_score2": core_cmp["max_abs_diff"] <= 1e-12 and not core_cmp["n_keys_in_one_only"] and not core_cmp["other_differences"],
              "wrappers_add_nothing": wrap_cmp["max_abs_diff"] == 0.0 and not wrap_cmp["n_keys_in_one_only"] and not wrap_cmp["other_differences"],
              "every_found_item_has_a_chain_name": names["found_without_name"] == 0, "S_equals_table": pc["S_equals_table"] and pc["any_equals_table"],
              "S_is_the_four_names_of_A3": pc["S_is_the_four_names_of_A3"], "S2_is_S_plus_tortilla_chips": pc["S2_is_S_plus_tortilla_chips"], "no_hold_rows_loaded": bool(no_hold),
              "wrappers_restored": (FC.item_arms, FC.nonrow_arms, FC.plate_frame, FC.PAIRS) == originals}
    rec = {"stage": "identity", "B": int(B), "code": code, "planner_part_bytes": PLANNER_BYTES, "checks": checks, "passed": bool(all(checks.values())), "prior": pc, "g_score_block": g_cmp, "g_arms_vs_formula": g_ind_diff, "k_arms_vs_formula": k_ind_diff,
           "k_score_block": k_cmp, "k_core_vs_score2": core_cmp, "k_wrapped_vs_plain": wrap_cmp, "names": names,
           "inputs_sha256": {"prior_table.csv": sha256_file(Path(repo) / "results/fullplates/thin/prior_table.csv"), "rows_slim3.csv.gz": sha256_file(Path(repo) / "results/fullplates/stage3/rows_slim3.csv.gz"),
                             "rows_chain.csv.gz": sha256_file(Path(repo) / "results/fullplates/stage2/rows_chain.csv.gz"), "score2.json": sha256_file(Path(repo) / "results/fullplates/stage2/score2.json"),
                             "core.json": sha256_file(Path(repo) / "results/fullplates/stage1/core.json")}, "seconds": round(time.time() - t0, 1)}
    out.mkdir(parents=True, exist_ok=True)
    dump(rec, out / "identity4.json")
    return rec


# ------------------------------------------------------------------ cells
class Cell:
    """One cell of the tables: `src` = the rows it was built from (stage 1's unit or stage 2's prepared frame), `frame` = the canonical frame, `outs` = every arm's volume per row, `aff` = every
    thin arm's affected mask."""

    def __init__(self, label: str, set_: str, role: str, sensor: str, src: pd.DataFrame, frame: pd.DataFrame, outs: dict, aff: dict):
        self.label, self.set, self.role, self.sensor, self.src, self.frame, self.outs, self.aff = label, set_, role, sensor, src.reset_index(drop=True), frame, outs, aff


def make_cell(label: str, set_: str, role: str, sensor: str, src: pd.DataFrame, prior: Prior, specs=None) -> Cell:
    frame = g_frame(src) if set_ == "G" else k_frame(src)
    base = {x: frame[x].to_numpy(float) for x in BASE_X}
    extra, aff = thin_arms(base, frame["name"].tolist(), frame["true_name"].tolist() if set_ == "K" else None, frame["area"], frame["height"], prior, specs)
    return Cell(label, set_, role, sensor, src, frame, {**{a: frame[a].to_numpy(float) for a in BASE_ARMS}, **extra}, aff)


def cluster_draws(labels, B: int, seeds) -> dict:
    """{kind: SS.Draws} over the sorted distinct labels (scenes: seed 20261205; families: seed 20261204)."""
    return {"scene": SS.Draws(pd.Series(labels["scene"]).astype(str), B, seeds[1]), "family": SS.Draws(pd.Series(labels["family"]).astype(str), B, seeds[0])}


def cell_draws(cell: Cell, set_draws: dict, B: int, seeds) -> dict:
    """The four RULE_CELLS use the draws of their set (all FIT rows of G, resp. of K, both sensor models: the label sets of stage 1's score block and stage 2's core numbers); a validation or read-out
    cell has draws of its own over its own scenes and families."""
    if cell.role == "fit":
        return set_draws[cell.set]
    return cluster_draws({"scene": cell.frame["scene"], "family": cell.frame["family"]}, B, seeds)


def plate_numbers_g(cell: Cell, arms) -> dict:
    """Per arm, over the plates of a G cell (the scored items of the plate in this cell): n plates, median and mean total APE, median signed total error; and the same over the plates that hold at least
    one affected item (affected = the arm's volume differs from its base)."""
    f = cell.frame
    out = {}
    for a in arms:
        t = FB.plate_totals(f["scene"], cell.outs[a], f["vt"])
        r = {"n_plates": int(len(t)), "med_plate": float(np.median(t["ape"])), "mean_plate": float(np.mean(t["ape"])), "signed_plate": float(np.median(t["signed"]))}
        if a in cell.aff:
            hit = set(f["scene"][cell.aff[a]])
            tx = FB.plate_totals(f["scene"], cell.outs[base_of(a)], f["vt"])
            m = t["scene"].isin(hit).to_numpy()
            r.update(n_plates_affected=int(m.sum()), aff_plate_med_x=_med(tx["ape"].to_numpy()[m]), aff_plate_med_t=_med(t["ape"].to_numpy()[m]))
        out[a] = r
    return out


def plate_frame_k(cell: Cell, nonrow: pd.DataFrame, prior: Prior, specs=None) -> tuple:
    """Stage 2's plate frame of K's plates over ALL kept chain items (the rows of the found items and the kept items that are no row; an extra is capped by its own name), for the base arms and every
    chain-named arm; returns (frame, arms, {arm: scenes that hold an affected extra})."""
    arms = [a for a in cell.outs if not spec_of(a).endswith("true")]
    non_base = FC.nonrow_arms(nonrow, arms=BASE_ARMS)
    non_extra, non_aff = thin_arms({x: non_base[x] for x in BASE_X}, nonrow["item_name"].tolist(), None, nonrow["footprint_cm2"], nonrow["height_med_mm"], prior, specs)
    non_outs = {**non_base, **non_extra}
    arms = [a for a in arms if a in non_outs]
    pf = FC.plate_frame(cell.src, {a: cell.outs[a] for a in arms}, nonrow, non_outs, arms=tuple(arms))
    scenes = nonrow["scene"].astype(str).to_numpy()
    return pf, arms, {a: set(scenes[m]) for a, m in non_aff.items()}


# ------------------------------------------------------------------ the score
def affected_plate_rows_g(cell: Cell, arm: str) -> pd.DataFrame:
    """The plates of a G cell that hold at least one item the arm changes: the plate's total volume against the true total, under the base arm and under the arm."""
    f = cell.frame
    x = base_of(arm)
    tx, tt = FB.plate_totals(f["scene"], cell.outs[x], f["vt"]), FB.plate_totals(f["scene"], cell.outs[arm], f["vt"])
    m = tt["scene"].isin(set(f["scene"][cell.aff[arm]])).to_numpy()
    return pd.DataFrame({"arm": arm, "cell": cell.label, "scene": tt["scene"][m], "vt_sum": tt["vt_sum"][m], "v_x": tx["v_sum"][m], "v_t": tt["v_sum"][m], "ape_x": tx["ape"][m], "ape_t": tt["ape"][m]})


def score_all(g: dict, chain: FC.Chain, prior: Prior, B: int = B_DEFAULT, seeds=(SEED_FAMILY, SEED_SCENE), specs=None, with_core: bool = True) -> tuple:
    """Every arm and variant on G (true masks, true names) and K (the chain's masks and names): FIT cells, validation, read-outs; HOLD rows are not here (the loaders drop them).  Returns (record, tables,
    rows)."""
    specs = SPECS if specs is None else specs
    cells = [make_cell(f"G/{k}", "G", role, sen, src, prior, specs) for k, (role, sen, src) in g["cells"].items()]
    ksrc = {"K/ip": chain.fit[chain.fit["root"] == "main"], "K/v3b": chain.fit[chain.fit["root"] == "v3b_nom"], "K/val": chain.val}
    cells += [make_cell(lab, "K", ROLE_OF_K[lab][0], ROLE_OF_K[lab][1], src, prior, specs) for lab, src in ksrc.items()]
    set_draws = {"G": cluster_draws({"scene": g["fit_all"]["scene"], "family": g["fit_all"]["family"]}, B, seeds), "K": cluster_draws({"scene": chain.fit["scene"], "family": chain.fit["family"]}, B, seeds)}
    rec = {"stage": "score", "B": int(B), "seeds": {"family": seeds[0], "scene": seeds[1]}, "arms": {}, "cells": {}, "cmp": {}, "val": {}, "plates": {}, "chips": {}, "binds": {}, "unknown_names": {}}
    tabs = {"family": [], "names_K": [], "plates_affected": [], "chips_K": []}
    for c in cells:
        f = c.frame
        vt = f["vt"].to_numpy()
        rec["cells"][c.label] = {"set": c.set, "role": c.role, "sensor": c.sensor, "n": int(len(f)), "n_found": int(f["found"].sum()), "plates": int(f["scene"].nunique()), "families": int(f["family"].nunique())}
        d = cell_draws(c, set_draws, B, seeds)
        idx_s, idx_f = d["scene"].index(f["scene"].astype(str)), d["family"].index(f["family"].astype(str))
        for a in c.aff:
            x, sp = base_of(a), specs[spec_of(a)]
            rec["arms"][a] = {"spec": spec_of(a), "base": x, "label": sp["label"]}
            r = rec["cmp"].setdefault(a, {})[c.label] = compare_arm(f["vt"], f["found"], c.outs[x], c.outs[a], d["scene"], idx_s, d["family"], idx_f)
            aff = c.aff[a]
            if c.set == "K":
                r.update(n_affected_true_in_class=0, n_affected_chips_by_truth=0, n_affected_not_chips=0)
            if aff.any():
                sub = f[aff].assign(arm=a, cell=c.label, ape_x=SP.ape(c.outs[x][aff], vt[aff]), ape_t=SP.ape(c.outs[a][aff], vt[aff]))
                tabs["family"].append(sub.groupby(["arm", "cell", "family"]).agg(n_affected=("ape_x", "size"), med_ape_x=("ape_x", "median"), med_ape_t=("ape_t", "median"),
                                                                              mean_ape_x=("ape_x", "mean"), mean_ape_t=("ape_t", "mean")).reset_index())
                if c.set == "K":
                    cls_true = prior.lookup(sub["true_name"].tolist(), sp["variant"])[0]
                    r.update(n_affected_true_in_class=int(cls_true.sum()), n_affected_chips_by_truth=int((sub["true_name"] == CHIPS).sum()), n_affected_not_chips=int((sub["true_name"] != CHIPS).sum()))
                    tabs["names_K"].append(sub.assign(true_in_class=cls_true).groupby(["arm", "cell", "name", "true_name", "true_in_class"]).agg(n_affected=("ape_x", "size"), med_ape_x=("ape_x", "median"),
                                                                                                                                       med_ape_t=("ape_t", "median")).reset_index())
                if c.set == "G":
                    tabs["plates_affected"].append(affected_plate_rows_g(c, a))
            nm = f["true_name"] if sp["name"] == "true" else f["name"]
            cls, t, H, L = prior.lookup(nm.tolist(), sp["variant"])
            rec["binds"].setdefault(a, {})[c.label] = binding(c.outs[x], f["area"], f["height"], cls, t, H, L)
        rec["unknown_names"][c.label] = dict(prior.unknown(f["name"][f["found"]].tolist()) + (prior.unknown(f["true_name"].tolist()) if c.set == "K" else collections.Counter()))
        chips = (f["true_name"] == CHIPS).to_numpy()
        rec["chips"][c.label] = {"n_chips": int(chips.sum()), "n_found": int((chips & f["found"].to_numpy()).sum()), "median_ape": {a: _med(SP.ape(v[chips], vt[chips])) for a, v in c.outs.items()}}
        if c.set == "K" and chips.any():
            fc = chips & f["found"].to_numpy()
            rec["chips"][c.label]["named_tortilla_chips"] = int(((f["name"] == CHIPS).to_numpy() & fc).sum())
            rec["chips"][c.label]["in_class"] = {v: int(prior.lookup(f["name"][fc].tolist(), v)[0].sum()) for v in VARIANTS}
            nm_t = f[fc].groupby("name").size().rename("n_found_chips").reset_index()
            for v in VARIANTS:
                nm_t[f"in_{v}"] = prior.lookup(nm_t["name"].tolist(), v)[0]
            tabs["chips_K"].append(nm_t.assign(cell=c.label))
        if c.set == "G":                                                         # per-plate totals over the scored items of the plate in this cell
            rec["plates"][c.label] = plate_numbers_g(c, list(c.outs))
            if c.role == "val":
                for a in c.outs:
                    rec["val"].setdefault(a, {})["G"] = {"med_item": _med(SP.ape(c.outs[a], vt)), "med_plate": rec["plates"][c.label][a]["med_plate"], "n_items": int(len(f)),
                                                         "n_plates": rec["plates"][c.label][a]["n_plates"], "n_affected": int(c.aff[a].sum()) if a in c.aff else 0}
        elif c.role == "val":                                                    # K validation: per-plate totals over ALL kept chain items (stage 2's plate frame)
            pf, parms, extra_scenes = plate_frame_k(c, chain.nonrow_val, prior, specs)
            for a in parms:
                rec["val"].setdefault(a, {})["K"] = {"med_item": _med(SP.ape(c.outs[a], vt)), "med_plate": float(np.median(pf[f"{a}_ape"])), "n_items": int(len(f)), "n_plates": int(len(pf)),
                                                     "n_affected": int(c.aff[a].sum()) if a in c.aff else 0, "n_affected_extras": int(len(extra_scenes.get(a, ())))}
                if a in c.aff:
                    x = base_of(a)
                    m = pf["scene"].isin(set(f["scene"][c.aff[a]]) | extra_scenes.get(a, set()))
                    if m.any():
                        tabs["plates_affected"].append(pd.DataFrame({"arm": a, "cell": c.label, "scene": pf["scene"][m], "vt_sum": pf["vt_sum"][m], "v_x": pf[f"{x}_v"][m], "v_t": pf[f"{a}_v"][m],
                                                                     "ape_x": pf[f"{x}_ape"][m], "ape_t": pf[f"{a}_ape"][m]}))
            tabs["plates_K_val"] = FC.plates_table(pf, B, arms=tuple(parms)).assign(cell=c.label)
    if with_core:                                                                # the five conditions of stage 2 for the base arms and the four arms of the decision (stage 2's own functions)
        rec["core_k"] = stage2_core(chain, prior, B)
    rows = pd.concat([c.frame.assign(cell=c.label, **{a: v for a, v in c.outs.items() if a not in BASE_ARMS}, **{f"aff_{a}": m for a, m in c.aff.items() if a in DECISION_ARMS}) for c in cells],
                     ignore_index=True)
    tabs["cells"] = pd.DataFrame([{"arm": a, "base": base_of(a), "cell": lab, **r} for a, per in rec["cmp"].items() for lab, r in per.items()])
    tabs["binds"] = pd.DataFrame([{"arm": a, "cell": lab, **r} for a, per in rec["binds"].items() for lab, r in per.items()])
    tabs["unknown"] = pd.DataFrame([{"cell": lab, "name": n, "count": k} for lab, per in rec["unknown_names"].items() for n, k in sorted(per.items())])
    tabs["cells_obj"] = cells
    for k in ("family", "names_K", "plates_affected", "chips_K"):
        tabs[k] = pd.concat(tabs[k], ignore_index=True) if tabs[k] else pd.DataFrame()
    return rec, tabs, rows


def interval_tables(cells: list, B: int, focus=None) -> dict:
    """Stage 1's and stage 2's interval tables per cell (median, mean, p90, signed median of every arm with intervals for the focus arms) and stage 1's per-plate tables of G, the rows T(C1), T(C2),
    T2(C1), T2(C2) added to the base arms."""
    focus = tuple(BASE_ARMS) + DECISION_ARMS if focus is None else focus
    g, k = [], []
    for c in cells:
        if c.set == "G":
            d = c.src.assign(unit=c.label).reset_index(drop=True)
            g.append(FB.interval_table(d, c.outs, ["unit"], B, focus=focus, refs=("R0", "C2")))
        else:
            d = c.src.assign(unit=c.label).reset_index(drop=True)
            k.append(FC.chain_interval_table(d, c.outs, ["unit"], B, focus=focus, refs=("R0", "C2")))
    return {"overall_G": pd.concat(g, ignore_index=True), "overall_K": pd.concat(k, ignore_index=True)}


def plate_tables_g(cells: list, B: int) -> pd.DataFrame:
    parts = []
    for c in cells:
        if c.set == "G" and c.role in ("fit", "val"):
            d = c.src.assign(unit=c.label).reset_index(drop=True)
            t = FB.plates_table(d, c.outs, B)
            t.insert(0, "cell", c.label)
            parts.append(t)
    return pd.concat(parts, ignore_index=True)


# ------------------------------------------------------------------ decide
def expectation_inputs(rec: dict, spec: str) -> dict:
    """The numbers the expectations (c) to (f) read, for the arm family `spec` (T or T2), from a score record."""
    out = {"chips_med": {}, "d_k": {}, "d_aff": {}, "falls": {}, "val_aff": {}}
    for s in ("ip", "v3b"):
        out["chips_med"][s] = rec["chips"][f"G/{s}"]["median_ape"][f"{spec}_C2"]
        k = rec["chips"][f"K/{s}"]
        out["d_k"][s] = {"n_found_chips": k["n_found"], "n_in_class": k["in_class"]["S" if spec == "T" else "S2"], "n_named_chips": k["named_tortilla_chips"]}
        out["d_aff"][s] = {"n_affected": rec["cmp"][f"{spec}_C2"][f"K/{s}"]["n_affected"], "n_not_chips": rec["cmp"][f"{spec}_C2"][f"K/{s}"]["n_affected_not_chips"]}
    for x in BASE_X:
        out["falls"][x] = {s: {"mean_fall": rec["cmp"][f"{spec}_{x}"][f"K/{s}"]["mean_x"] - rec["cmp"][f"{spec}_{x}"][f"K/{s}"]["mean_t"],
                               "median_fall": rec["cmp"][f"{spec}_{x}"][f"K/{s}"]["med_x"] - rec["cmp"][f"{spec}_{x}"][f"K/{s}"]["med_t"]} for s in ("ip", "v3b")}
    for x in BASE_X:
        out["val_aff"][x] = {"G": rec["val"][f"{spec}_{x}"]["G"]["n_affected"], "K": rec["val"][f"{spec}_{x}"]["K"]["n_affected"]}
    return out


def decide_record(rec: dict, committed2: dict | None = None) -> dict:
    """The decision of 0.6, A2 and the expectations (c) to (f) as a pure function of a score record (and of stage 2's committed decision record): per arm, holds by 0.6 yes / no with every number, meets
    stage 2's five conditions yes / no, may be offered as a primary arm (A2); stage 2's verdicts of C1 and C2 recomputed from this run's core numbers next to the committed ones."""
    rules = {}
    for a in DECISION_ARMS:
        cells, val = rule_inputs06(rec, a)
        rules[a] = rule06(cells, val)
    core = rec["core_k"]
    a2 = stage2_verdicts(core, DECISION_ARMS)
    base2 = stage2_verdicts(core, BASE_X)
    repro = None
    if committed2 is not None:
        repro = {x: max_leaf_diff({k: base2[x][k] for k in ("cond1", "cond2", "cond3", "cond4", "cond5", "holds", "failing")}, {k: committed2["rules"][x][k] for k in ("cond1", "cond2", "cond3", "cond4", "cond5", "holds", "failing")})
                 for x in BASE_X}
        for x in BASE_X:
            repro[x]["reproduced"] = bool(repro[x]["max_abs_diff"] <= 1e-12 and not repro[x]["n_keys_in_one_only"] and not repro[x]["other_differences"])
    arms = {}
    for a in DECISION_ARMS:
        arms[a] = {"spec": spec_of(a), "base": base_of(a), "label": SPECS[spec_of(a)]["label"], "holds_0_6": rules[a]["holds"], "failing_0_6": rules[a]["failing"], "meets_stage2_five": a2[a]["holds"],
                   "failing_stage2": a2[a]["failing"], "offered_as_primary_before_hold": offered_as_primary(rules[a]["holds"], a2[a]["holds"], False)}
    exps = {}
    for spec in DECISION_SPECS:
        ei = expectation_inputs(rec, spec)
        holds = {x: rules[f"{spec}_{x}"]["holds"] for x in BASE_X}
        exps[spec] = {"c": judge_c(ei["chips_med"]), "d": judge_d(spec, ei["d_k"], ei["d_aff"]), "e": judge_e(spec, ei["falls"], holds),
                      "f": judge_f({f"{x}/{side}": ei["val_aff"][x][side] for x in BASE_X for side in ("G", "K")}), "g": "pending: judged at the HOLD step"}
    return {"stage": "decide", "rules": rules, "stage2_conditions": a2, "stage2_base_arms": base2, "stage2_reproduced": repro, "arms": arms, "expectations": exps,
            "a_and_b": "(a) and (b) are judged from the table alone (docs/FULL_PLATES_THIN.md section 1.7): (a) FAILED, (b) HELD"}


def stage_score(out: Path = OUT, B: int = B_DEFAULT, allow_dirty: bool = False, repo: Path = REPO, doc: Path = DOC) -> dict:
    require_planner_part(repo, doc, allow_dirty)
    require_identity(out, repo, allow_dirty)
    code = require_clean_code(allow_dirty, repo)
    out = Path(out)
    if (out / "hold4.json").exists():
        _fail("the HOLD stage has run: the scoring record is final")
    t0 = time.time()
    prior = load_prior(Path(repo) / "results/fullplates/thin/prior_table.csv")
    rows = load_g(repo)
    chain = load_k(Path(repo) / "results/fullplates/stage2", repo)
    if chain.hold is not None or rows.hold is not None:
        raise ValueError("HOLD rows were loaded for the score stage")
    g = g_inputs(rows)
    rec, tabs, rowsdf = score_all(g, chain, prior, B)
    rec.update(code=code, identity_sha256=sha256_file(out / "identity4.json"), table_sha256=sha256_file(Path(repo) / "results/fullplates/thin/prior_table.csv"), counts=chain.summary,
               planner_part_bytes=PLANNER_BYTES)
    cells = tabs.pop("cells_obj")
    FC.write_gz_csv(rowsdf, out / "rows_thin.csv.gz")
    rec["rows_thin_sha256"] = sha256_file(out / "rows_thin.csv.gz")
    for name, f in (("cells4.csv", "cells"), ("binds4.csv", "binds"), ("unknown_names4.csv", "unknown"), ("affected4_family.csv", "family"), ("affected4_names_K.csv", "names_K"),
                    ("plates4_affected.csv", "plates_affected"), ("chips4_K.csv", "chips_K"), ("plates4_K_val.csv", "plates_K_val")):
        tabs[f].to_csv(out / name, index=False)
    it = interval_tables(cells, B)
    it["overall_G"].to_csv(out / "overall4_G.csv", index=False)
    it["overall_K"].to_csv(out / "overall4_K.csv", index=False)
    plate_tables_g(cells, B).to_csv(out / "plates4_G.csv", index=False)
    rec["seconds"] = round(time.time() - t0, 1)
    dump(rec, out / "score4.json")
    return rec


def stage_decide(out: Path = OUT, allow_dirty: bool = False, repo: Path = REPO, doc: Path = DOC) -> dict:
    require_planner_part(repo, doc, allow_dirty)
    ident = require_identity(out, repo, allow_dirty)
    code = require_clean_code(allow_dirty, repo)
    out = Path(out)
    if (out / "hold4.json").exists():
        _fail("the HOLD stage has run: the decision record is final")
    rec = load_json(out / "score4.json")
    if rec["identity_sha256"] != sha256_file(out / "identity4.json") or rec["rows_thin_sha256"] != sha256_file(out / "rows_thin.csv.gz"):
        _fail("score4.json was made from other files than the ones present")
    if int(rec["B"]) != B_DEFAULT or rec["seeds"] != {"family": SEED_FAMILY, "scene": SEED_SCENE}:
        _fail("score4.json was not made with B = 10000 and the declared seeds")
    dec = decide_record(rec, load_json(Path(repo) / "results/fullplates/stage2/decision2.json"))
    if not all(v["reproduced"] for v in dec["stage2_reproduced"].values()):
        _fail("this run does not reproduce the committed verdicts of stage 2 for C1 and C2: " + json.dumps(dec["stage2_reproduced"]))
    dec.update(code=code, score_code=rec["code"], identity_code=ident["code"], B=int(rec["B"]), planner_part_bytes=PLANNER_BYTES,
               inputs_sha256={f: sha256_file(out / f) for f in ("score4.json", "identity4.json", "rows_thin.csv.gz", "cells4.csv", "overall4_G.csv", "overall4_K.csv")})
    dump(dec, out / "decision4.json")
    return dec


# ------------------------------------------------------------------ hold (once)
HOLD_LABEL = "families not used for the design; fifth use of these rows"


def hold_preconditions(out: Path, repo: Path = REPO, doc: Path = DOC, allow_dirty: bool = False) -> None:
    """The HOLD items are read once, after the decision record is committed: refuse when the output exists, when a file of the decision record or the document is not committed unchanged, when the
    committed document has no result block, or when the decision record holds no verdict."""
    out = Path(out)
    if (out / "hold4.json").exists() or list(out.glob("hold4_*.csv")):
        _fail("the HOLD stage has run (its output exists): it runs once")
    require_files([out / f for f in DECISION_FILES] + [Path(doc)], repo, allow_dirty, "the files of the decision record")
    if f"<!-- block: {RESULT_BLOCK} -->" not in Path(doc).read_text():
        _fail("the document has no result block (the decision record is part of the document)")
    if "rules" not in load_json(out / "decision4.json"):
        _fail("decision4.json holds no verdict")


def hold_numbers(g_cells: dict, k_cells: dict, prior: Prior, B: int = B_DEFAULT, seeds=(SEED_FAMILY, SEED_SCENE), specs=None) -> dict:
    """The HOLD items under G ('ip', 'v3b': stage 1's cells of the first sealed set, HOLD families) and K ('ip' = root main, 'v3b' = root v3b_nom): every arm against its base, with the draws of the HOLD rows
    of the set; the second gate and expectation (g) for the four arms of the decision."""
    specs = SPECS if specs is None else specs
    cells = [make_cell(f"G/{k}", "G", "hold", k, src, prior, specs) for k, src in g_cells.items()] + [make_cell(f"K/{k}", "K", "hold", k, src, prior, specs) for k, src in k_cells.items()]
    draws = {s: cluster_draws({"scene": pd.concat([c.frame["scene"] for c in cells if c.set == s]), "family": pd.concat([c.frame["family"] for c in cells if c.set == s])}, B, seeds) for s in ("G", "K")}
    res = {"cells": {c.label: {"n": int(len(c.frame)), "n_found": int(c.frame["found"].sum()), "plates": int(c.frame["scene"].nunique()), "families": sorted(set(c.frame["family"]))} for c in cells}, "cmp": {}}
    detail = []
    for c in cells:
        f = c.frame
        d = draws[c.set]
        idx_s, idx_f = d["scene"].index(f["scene"].astype(str)), d["family"].index(f["family"].astype(str))
        for a in c.aff:
            x = base_of(a)
            res["cmp"].setdefault(a, {})[c.label] = compare_arm(f["vt"], f["found"], c.outs[x], c.outs[a], d["scene"], idx_s, d["family"], idx_f)
            aff = c.aff[a]
            if aff.any():
                detail.append(f[aff].assign(arm=a, cell=c.label, ape_x=SP.ape(c.outs[x][aff], f["vt"].to_numpy()[aff]), ape_t=SP.ape(c.outs[a][aff], f["vt"].to_numpy()[aff]))
                              [["arm", "cell", "scene", "family", "name", "true_name", "vt", "ape_x", "ape_t"]])
    res["gate"], res["g"] = {}, {}
    for a in DECISION_ARMS:
        hold_k = {f"K/{s}": res["cmp"][a][f"K/{s}"] for s in ("ip", "v3b")}
        gate = second_gate(hold_k)
        res["gate"][a] = gate
        res["g"][a] = judge_g({lab: {"n": hold_k[lab]["n"], "n_affected": hold_k[lab]["n_affected"]} for lab in WORSE_CELLS}, gate)
    return res, (pd.concat(detail, ignore_index=True) if detail else pd.DataFrame())


def hold_plates(g_all: dict, k_all: dict, k_non: dict, prior: Prior, specs=None) -> tuple:
    """The per-plate totals of the first sealed set over ALL items of a plate (the HOLD items enter): G ('ip', 'v3b': stage 1's cells A_T2_ip and A_T2_v3b with their HOLD rows added): the scored items of the
    plate with their true names; K ('ip' = root main, 'v3b' = root v3b_nom): every kept chain item (the rows of the found items and the kept items that are no row, k_non[root key]), an extra capped by its own
    name.  Returns ({cell: {arm: totals}}, long table cell / arm / scene / total volume / APE / whether the plate holds an item the arm changes) for the base arms and the arms named by the chain or by the truth."""
    specs = SPECS if specs is None else specs
    res, parts = {}, []
    for k, src in g_all.items():
        c = make_cell(f"G/{k}", "G", "sealed", k, src, prior, specs)
        arms = list(c.outs)
        res[c.label] = plate_numbers_g(c, arms)
        for a in arms:
            t = FB.plate_totals(c.frame["scene"], c.outs[a], c.frame["vt"])
            hit = set(c.frame["scene"][c.aff[a]]) if a in c.aff else set()
            parts.append(pd.DataFrame({"cell": c.label, "arm": a, "scene": t["scene"], "vt_sum": t["vt_sum"], "v": t["v_sum"], "ape": t["ape"], "plate_has_affected_item": t["scene"].isin(hit)}))
    for k, src in k_all.items():
        c = make_cell(f"K/{k}", "K", "sealed", k, src, prior, specs)
        pf, arms, extra_scenes = plate_frame_k(c, k_non[k], prior, specs)
        res[c.label] = {}
        for a in arms:
            hit = (set(c.frame["scene"][c.aff[a]]) | extra_scenes.get(a, set())) if a in c.aff else set()
            m = pf["scene"].isin(hit).to_numpy()
            r = {"n_plates": int(len(pf)), "med_plate": float(np.median(pf[f"{a}_ape"])), "mean_plate": float(np.mean(pf[f"{a}_ape"])), "signed_plate": float(np.median(pf[f"{a}_signed"])),
                 "n_extras": int(pf["n_extras"].sum()), "n_missed": int(pf["n_missed"].sum())}
            if a in c.aff:
                x = base_of(a)
                r.update(n_plates_affected=int(m.sum()), aff_plate_med_x=_med(pf[f"{x}_ape"].to_numpy()[m]), aff_plate_med_t=_med(pf[f"{a}_ape"].to_numpy()[m]), n_affected_extras=int(len(extra_scenes.get(a, ()))))
            res[c.label][a] = r
            parts.append(pd.DataFrame({"cell": c.label, "arm": a, "scene": pf["scene"], "vt_sum": pf["vt_sum"], "v": pf[f"{a}_v"], "ape": pf[f"{a}_ape"], "plate_has_affected_item": m}))
    return res, pd.concat(parts, ignore_index=True)


def stage_hold(out: Path = OUT, B: int = B_DEFAULT, allow_dirty: bool = False, repo: Path = REPO, doc: Path = DOC) -> dict:
    """Once, after decision4.json and the document are committed: the HOLD items of G and K, labelled 'families not used for the design; fifth use of these rows'."""
    require_planner_part(repo, doc, allow_dirty)
    require_identity(out, repo, allow_dirty)
    code = require_clean_code(allow_dirty, repo)
    out = Path(out)
    hold_preconditions(out, repo, doc, allow_dirty)
    t0 = time.time()
    prior = load_prior(Path(repo) / "results/fullplates/thin/prior_table.csv")
    rows = load_g(repo, keep_hold=True)
    chain = load_k(Path(repo) / "results/fullplates/stage2", repo, keep_hold=True)
    names = set(META.hold_list(repo))
    if rows.hold is None or chain.hold is None or not len(rows.hold) or not len(chain.hold) or not set(chain.hold["family"].astype(str)) <= names or not set(rows.hold["family"].astype(str)) <= names:
        raise ValueError("the HOLD rows are not the items of the HOLD families")
    g_cells = {k: rows.hold[rows.hold["celltag"] == tag].reset_index(drop=True) for k, tag in G_HOLD_CELLS.items()}
    k_cells = {"ip": chain.hold[chain.hold["root"] == "main"].reset_index(drop=True), "v3b": chain.hold[chain.hold["root"] == "v3b_nom"].reset_index(drop=True)}
    res, detail = hold_numbers(g_cells, k_cells, prior, B)
    g_all = {k: pd.concat([rows.df[rows.df["celltag"] == tag], rows.hold[rows.hold["celltag"] == tag]], ignore_index=True) for k, tag in G_HOLD_CELLS.items()}
    k_all = {"ip": chain.sealed_all[chain.sealed_all["root"] == "main"].reset_index(drop=True), "v3b": chain.sealed_all[chain.sealed_all["root"] == "v3b_nom"].reset_index(drop=True)}
    k_non = {"ip": chain.nonrow_sealed[chain.nonrow_sealed["root"] == "main"].reset_index(drop=True), "v3b": chain.nonrow_sealed[chain.nonrow_sealed["root"] == "v3b_nom"].reset_index(drop=True)}
    res["plates"], plate_table = hold_plates(g_all, k_all, k_non, prior)
    decision = load_json(out / "decision4.json")
    res.update(stage="hold", label=HOLD_LABEL, B=int(B), code=code, decision_sha256=sha256_file(out / "decision4.json"), seconds=round(time.time() - t0, 1))
    for a in DECISION_ARMS:
        res["g"][a]["offered_as_primary_final"] = offered_as_primary(decision["arms"][a]["holds_0_6"], decision["arms"][a]["meets_stage2_five"], res["gate"][a]["triggered"])
    pd.DataFrame([{"arm": a, "base": base_of(a), "cell": lab, **r} for a, per in res["cmp"].items() for lab, r in per.items()]).to_csv(out / "hold4_cells.csv", index=False)
    detail.to_csv(out / "hold4_affected.csv", index=False)
    plate_table.to_csv(out / "hold4_plates.csv", index=False)
    dump(res, out / "hold4.json")
    return res


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("stage", choices=("identity", "score", "decide", "hold"))
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--B", type=int, default=B_DEFAULT)
    ap.add_argument("--allow-dirty", action="store_true", help="a dry run: the commit checks are skipped (never for a result that is committed)")
    return ap


def main(argv=None) -> int:
    a = build_parser().parse_args(argv)
    if a.stage == "identity":
        rec = stage_identity(a.out, a.B, a.allow_dirty)
        print(json.dumps({"passed": rec["passed"], "checks": rec["checks"]}, indent=1))
        return 0 if rec["passed"] else 3
    if a.stage == "score":
        rec = stage_score(a.out, a.B, a.allow_dirty)
        print(f"score4.json written ({rec['seconds']} s)")
        return 0
    if a.stage == "decide":
        dec = stage_decide(a.out, a.allow_dirty)
        print(json.dumps({k: {"holds_0_6": v["holds_0_6"], "meets_stage2_five": v["meets_stage2_five"], "offered": v["offered_as_primary_before_hold"]} for k, v in dec["arms"].items()}, indent=1))
        return 0
    res = stage_hold(a.out, a.B, a.allow_dirty)
    print(f"hold4.json written ({res['seconds']} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
