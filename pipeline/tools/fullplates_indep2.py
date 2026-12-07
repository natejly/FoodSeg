#!/usr/bin/env python3
"""fullplates_indep2: a second, independent derivation of the stage-2 verdict of docs/FULL_PLATES_CHAIN.md
(the volume arms R0 / CV / C2 / C1 with the chain's own masks).

Written from the declaration (docs/FULL_PLATES_CHAIN.md section 0 including amendment 0.10 A1, docs/FULL_PLATES.md section 0,
docs/SIZE_POLICY.md 0.4, docs/CONFIRM_PREREG.md section 3) and from the data files only: results/fullplates/stage2/tv_rows_*.csv, the
published rows (results/frozen/val, results/confirm/main, results/confirm/v3b_nom: rows_items.csv, rows_scenes.csv), stage 1's
results/fullplates/stage1/rows_slim.csv.gz and results/frozen2/hold_families.txt.  numpy and pandas only; no import from eval.fullplates_*.
The only import of project code is the optional cross-check of the blend against eval.voldial_r2a.log_blend and of the family unit
against eval.szp_meta.join_meta (both named in the task; both only compared, never used for a number).

    python3 pipeline/tools/fullplates_indep2.py run   [--out DIR]   # identity gate, FIT and validation numbers, rule, intervals, seeds, alternatives
    python3 pipeline/tools/fullplates_indep2.py hold  [--out DIR]   # LAST, verification only: HOLD items, per-plate totals of all plates, all-item cost

Readings chosen where the declaration is silent (most literal reading; written to own_readings.json by `run`, before any comparison):
  R1  join: a found item takes the chain row (scene, chain_item_id == row_item); a missed item has volume 0 and APE 100 in every arm.
  R2  amendment A1: a tv row with an empty v_plane has V_plane := v_env (all of them have v_env <= 0); such a row passes the identity gate
      iff row_status ok, cell_status ok, inputs_ok, no identity_conflict and v_stock == v_env (plane-path plate) or v_carve (carve-path
      plate) to 1e-6 relative; identity_ok / audit_ok / cell_identity_ok of such a row are not asked (they fail only for the empty v_plane).
      Every other row must have identity_pass, row_status ok and cell_status ok.
  R3  plates left out: a plate with a row that fails (R2), a cell that is not ok, or a found item without a chain row.  A found item whose
      v_stock differs from V_hat by more than 1e-6 relative, or a statistic of points 2 / 3 off by more than the tolerance, is a STOP, not a
      leaving out.  Point 2 is computed over every item of the root (the published statistics are over every item); only R0, no other arm.
  R4  family unit and HOLD of an item: the `family` column of the published rows_items.csv; HOLD = the 11 families with the smallest
      sha256(f + "frozen2-hold-v1") (re-derived, compared with results/frozen2/hold_families.txt).  FIT = main / v3b_nom items outside HOLD
      (695 per sensor model); the three items that have no stage-1 row are all items of the HOLD family Edamame.
  R5  APE of an item = 100 |V / V_g - 1|, missed = 100; signed = 100 (V / V_g - 1) over FOUND items; median = numpy.median (linear);
      mean uncapped (the capped-at-100 mean is written next to it); p90 = numpy.percentile 90 linear; within 10 % = APE <= 10.
  R6  per-plate total of an arm = 100 |sum of V_arm over EVERY kept chain item (rows and non-rows) / sum of V_g over the plate's scored items - 1|;
      the median over plates is the statistic.  R0, CV, C2 are unfloored (the A1 rows of C2 are the envelope, negative); C1 and the two blends
      floor every item at 1 mL inside the blend.
  R7  bands: [0,10), [10,20), [20,40), [40,80), [80,inf) by V_g; "80 mL and above" = V_g >= 80; condition 3 on ALL scored FIT items of the band
      with missed = 100 (the item APE of 0.5), per sensor model; fails if worse than 1.0 point under EITHER model.
  R8  condition 1: per draw b, score_X(b) = max over the two sensor models of the median APE of the resampled FIT items (missed = 100); the
      interval is the 2.5 / 97.5 linear percentiles of score_X(b) - score_R0(b) over B = 10 000 draws; it holds iff the upper end is < 0
      (strict).  Draws: numpy.random.default_rng(seed).integers(0, K, size=(B, K)) over the SORTED cluster labels (family units of the FIT
      items: seed 20261204; scenes with a FIT item: seed 20261205), the same draws for every arm and for both sensor models; the median of
      a resample = the median of the multiset in which cluster k is repeated as often as it was drawn.
  R9  comparisons at a limit: X - R0 <= 1.0 + 1e-9 (conditions 2, 3, 5), |signed X| <= |signed R0| + 1e-9 (condition 4).
  R10 condition 4: signed medians over found FIT items per sensor model (M6 headline).
  R11 condition 5: validation plates (95), kept items of the chain, median over plates.
  R12 extras = kept chain items that are no row (no plate has an absorbed fragment: rows_scenes.absorbed is 0 everywhere).
  R13 cost of the masks: found items that have a row in stage 1's file (cells C_T2_ip, A_T2_ip, A_T2_v3b), the true-mask APE of an arm from
      dual_v_stock / dual_v_carve / dual_v_plane (C1 = blend of dual_v_plane and dual_v_carve with weight 0.75, floor 1 mL) against the chain's
      APE of the same items; difference of medians and median of paired differences; `run` does it on the FIT items of main / v3b_nom and
      on all items of validation, `hold` on every found item with a stage-1 row (HOLD included).
  R14 expectation judgement: see judge_expectations(); every threshold is the one written in 0.8, inclusive; "within 1.5 points" = absolute
      difference of the two medians.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "results/fullplates/indep_stage2"
S2 = REPO / "results/fullplates/stage2"

ROOTS = {
    "val": dict(pub="results/frozen/val", tv="tv_rows_val.csv", cell="C_T2_ip", sensor="iphone_v2"),
    "main": dict(pub="results/confirm/main", tv="tv_rows_s1_main.csv", cell="A_T2_ip", sensor="iphone_v2"),
    "v3b": dict(pub="results/confirm/v3b_nom", tv="tv_rows_s1_v3b.csv", cell="A_T2_v3b", sensor="lidar_v3b"),
}
SENSORS = ("main", "v3b")
ARMS = ["R0", "CV", "C2", "C1", "B25", "B50"]
CAND = ["C1", "C2"]
BANDS = [(0.0, 10.0), (10.0, 20.0), (20.0, 40.0), (40.0, 80.0), (80.0, math.inf)]
HOLD_SALT = "frozen2-hold-v1"
SEED_FAM, SEED_SCENE = 20261204, 20261205
SEEDS100 = list(range(20270001, 20270101))
B_DEFAULT = 10000

DECLARED = dict(
    tol=1e-9,                # conditions 2, 3, 5 (inclusive)
    tol4=1e-9,               # condition 4 (inclusive)
    band80="ge",             # "80 mL and above": ge | gt
    cond3_pop="all",         # all scored items of the band (missed = 100) | found only
    cond3_form="each",       # each (fails if worse under either model) | any (fails only if worse under both) | score (larger of the two medians)
    median="linear",         # linear | lower | higher
    score="max",             # max (declared) | each (both models separately) | mean | fixed (the model with the larger R0 median)
    c1_clusters="family",    # family | scene
    upper_pct=97.5,
    lower_pct=2.5,
    pct_method="linear",     # linear | nearest
    sorted_labels=True,
    B=B_DEFAULT,
    drop_plates="none",      # none | a1fail (plates whose A1 rows fail the flags) | a1any (every plate that holds an A1 row)
    a1_value="env",          # env | zero
    missed="count100",       # count100 | drop (per-item statistics over found items only)
    plate_den="all",         # all scored items | found items only (denominator of the per-plate total)
    c1_floor=1.0,            # 1 mL | 0
    nostage1="hold",         # hold (published family decides) | fit (items without a stage-1 row are FIT items with their own cluster label)
    cond5_pop="kept",        # kept (every kept chain item) | scored (rows only in the numerator) | scored_both (rows and found items only)
    cond5_stat="median",     # median | mean over plates
    cond4_pop="found",       # found | all_neg100 (missed counted as -100)
    hold_in_fit=False,       # True only in the verification step of the HOLD items: every scored item is a FIT item
    cluster_universe="items",  # items (the cluster labels are those of the FIT items: 16 families, 270 plates) | all (27 family units, 285 plates of the roots)
)

READINGS_TEXT = [ln.strip() for ln in __doc__.split("Readings chosen")[1].splitlines()[1:] if ln.strip()]


# ------------------------------------------------------------------------------------------------------------------------ small helpers
def close(a, b, rel: float):
    """|a - b| <= rel |b| (b = 0 asks for equality)."""
    return np.abs(np.asarray(a, float) - np.asarray(b, float)) <= rel * np.abs(np.asarray(b, float))


def med(x, method: str = "linear") -> float:
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    if x.size == 0:
        return float("nan")
    if method == "linear":
        return float(np.median(x))
    return float(np.percentile(x, 50, method=method))


def blend(vp, vc, w: float, floor: float) -> np.ndarray:
    """exp(w ln F(vp) + (1 - w) ln F(vc)), F(v) = max(v, floor); floor 0 gives 0 where either volume is not above 0."""
    vp = np.asarray(vp, float)
    vc = np.asarray(vc, float)
    with np.errstate(divide="ignore"):
        lp = np.log(np.maximum(vp, floor))
        lc = np.log(np.maximum(vc, floor))
        return np.exp(w * lp + (1.0 - w) * lc)


def band_mask(vg, lo, hi):
    return (vg >= lo) & (vg < hi)


def band_name(lo, hi):
    return f"{lo:g}-{'inf' if math.isinf(hi) else format(hi, 'g')}"


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def jsonable(o):
    if isinstance(o, dict):
        return {str(k): jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple, set)):
        return [jsonable(v) for v in o]
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, float) and (math.isnan(o) or math.isinf(o)):
        return str(o)
    return o


def dump_json(path: Path, obj) -> None:
    path.write_text(json.dumps(jsonable(obj), indent=1, sort_keys=True) + "\n")


def write_csv(path: Path, df: pd.DataFrame) -> None:
    df.to_csv(path, index=False, float_format="%.15g", lineterminator="\n")


class Numbers(dict):
    """A flat key -> value store of every number (the file own_numbers.csv)."""

    def put(self, key: str, value) -> None:
        if isinstance(value, (np.floating, float)):
            value = float(value)
        elif isinstance(value, (np.integer,)):
            value = int(value)
        elif isinstance(value, (np.bool_,)):
            value = bool(value)
        self[key] = value

    def frame(self) -> pd.DataFrame:
        rows = [(k, self[k]) for k in sorted(self)]
        return pd.DataFrame(rows, columns=["key", "value"])


# ------------------------------------------------------------------------------------------------------------------------ raw data
class Raw:
    def __init__(self) -> None:
        self.items, self.scenes, self.tv, self.src = {}, {}, {}, {}
        for r, c in ROOTS.items():
            it = pd.read_csv(REPO / c["pub"] / "rows_items.csv", low_memory=False)
            it = it[it["arm"] == "FROZEN1"].reset_index(drop=True)
            it["found"] = it["found"].astype(int)
            it["gid"] = it["gid"].astype(int)
            it["row_item_i"] = it["row_item"].fillna(-1).astype(int)
            sc = pd.read_csv(REPO / c["pub"] / "rows_scenes.csv", low_memory=False)
            sc = sc[sc["arm"] == "FROZEN1"].reset_index(drop=True)
            tvp = S2 / c["tv"]
            self.items[r], self.scenes[r], self.tv[r] = it, sc, pd.read_csv(tvp)
            self.src[r] = {"items": str(REPO / c["pub"] / "rows_items.csv"), "tv": str(tvp)}
        slimp = REPO / "results/fullplates/stage1/rows_slim.csv.gz"
        self.slim = pd.read_csv(slimp)
        fams = sorted(self.items["main"]["family"].unique())
        h = sorted(fams, key=lambda f: (hashlib.sha256((f + HOLD_SALT).encode()).hexdigest(), f))
        self.hold = sorted(h[:11])
        hp = REPO / "results/frozen2/hold_families.txt"
        self.hold_file = sorted(ln.strip() for ln in hp.read_text().splitlines() if ln.strip())
        self.sha = {"slim": sha256_file(slimp), "hold_families": sha256_file(hp)}
        for r, c in ROOTS.items():
            self.sha["tv_" + r] = sha256_file(S2 / c["tv"])
            self.sha["items_" + r] = sha256_file(REPO / c["pub"] / "rows_items.csv")
            self.sha["scenes_" + r] = sha256_file(REPO / c["pub"] / "rows_scenes.csv")
        self.stage1_keys = {}
        for r, c in ROOTS.items():
            s = self.slim[self.slim["celltag"] == c["cell"]]
            self.stage1_keys[r] = set(zip(s["scene"], s["item_id"].astype(int)))
        self.ident = {r: identity_root(self, r) for r in ROOTS}


# ------------------------------------------------------------------------------------------------------------------------ identity gate
def row_flags(tv: pd.DataFrame) -> pd.DataFrame:
    """Per tv row: a1 (empty v_plane), the A1 pass test, and the row verdict (R2)."""
    f = pd.DataFrame(index=tv.index)
    f["a1"] = tv["v_plane"].isna()
    expect = np.where(tv["gate_path"] == "plane", tv["v_env"], tv["v_carve"])
    other = (tv["row_status"] == "ok") & (tv["cell_status"] == "ok") & tv["inputs_ok"].astype(bool) & ~tv["identity_conflict"].astype(bool)
    f["a1_pass"] = f["a1"] & (tv["v_env"] <= 0) & other & close(tv["v_stock"], expect, 1e-6)
    f["pass_plain"] = tv["identity_pass"].astype(bool) & (tv["row_status"] == "ok") & (tv["cell_status"] == "ok")
    f["row_ok"] = np.where(f["a1"], f["a1_pass"], f["pass_plain"])
    return f


def identity_root(raw: Raw, r: str) -> dict:
    it, sc, tv = raw.items[r], raw.scenes[r], raw.tv[r]
    fl = row_flags(tv)
    d: dict = {"root": r, "n_plates_published": int(sc["scene"].nunique()), "n_scored_items": int(len(it)), "n_found": int(it["found"].sum()),
               "n_missed": int((it["found"] == 0).sum()), "n_tv_rows": int(len(tv)), "n_tv_rows_identity_pass_raw": int(tv["identity_pass"].sum()),
               "n_a1_rows": int(fl["a1"].sum()), "n_a1_rows_pass": int((fl["a1"] & fl["a1_pass"]).sum()),
               "n_a1_rows_identity_pass_raw": int((fl["a1"] & tv["identity_pass"]).sum()),
               "n_rows_fail_after_a1": int((~fl["row_ok"]).sum()), "a1_env_all_nonpositive": bool((tv.loc[fl["a1"], "v_env"] <= 0).all()),
               "a1_why_all_plane_none": bool(tv.loc[fl["a1"] & ~tv["identity_pass"], "identity_why"].astype(str).str.contains("plane-closing volume None").all()),
               "v_plane_empty_iff_env_nonpositive": bool((tv["v_plane"].isna() == (tv["v_env"] <= 0)).all()),
               "a1_plates": sorted(tv.loc[fl["a1"], "scene"].unique().tolist()),
               "a1_fail_plates": sorted(tv.loc[fl["a1"] & ~tv["identity_pass"], "scene"].unique().tolist())}
    # plates published but absent in tv (cell failed), rows of plates with a failing row
    pub_scenes = set(sc["scene"])
    tv_scenes = set(tv["scene"])
    bad_plates = set(tv.loc[~fl["row_ok"], "scene"]) | (pub_scenes - tv_scenes) | set(tv.loc[tv["cell_status"] != "ok", "scene"])
    # found items without a chain row
    f = it[it["found"] == 1]
    key = tv[["scene", "chain_item_id", "v_stock"]].assign(row_ok=fl["row_ok"].values)
    m = f.merge(key, left_on=["scene", "row_item_i"], right_on=["scene", "chain_item_id"], how="left")
    no_row = m["chain_item_id"].isna()
    bad_plates |= set(m.loc[no_row, "scene"])
    d["n_found_without_chain_row"] = int(no_row.sum())
    d["dup_chain_keys"] = int(tv.duplicated(["scene", "chain_item_id"]).sum())
    d["dup_row_items"] = int(f.duplicated(["scene", "row_item_i"]).sum())
    left = sorted(bad_plates)
    d["left_out"] = left
    d["n_left_out"] = len(left)
    d["share_left_out"] = len(left) / len(pub_scenes)
    d["limit_2pct_ok"] = bool(len(left) <= 0.02 * len(pub_scenes))
    d["limit_1pct_ok"] = bool(len(left) <= 0.01 * len(pub_scenes))
    stay = ~m["scene"].isin(left)
    # point 1 on the plates that stay
    ok_pt1 = (~no_row) & m["row_ok"].fillna(False).astype(bool) & close(m["v_stock"], m["V_hat"], 1e-6)
    d["point1_found_on_stay"] = int(stay.sum())
    d["point1_pass_on_stay"] = int((ok_pt1 & stay).sum())
    d["point1_max_rel_diff_vstock_vhat"] = float((np.abs(m["v_stock"] - m["V_hat"]) / np.abs(m["V_hat"]))[stay].max())
    d["point1_holds"] = bool((ok_pt1 | ~stay).all())
    # point 2: R0 from the joined rows against the published rows, same plates (every item of the plates that stay)
    j = it.merge(key, left_on=["scene", "row_item_i"], right_on=["scene", "chain_item_id"], how="left")
    jf = j["found"].values == 1
    v = np.where(jf, j["v_stock"].values, 0.0)
    ape = np.where(jf, 100 * np.abs(v / j["V_g"].values - 1), 100.0)
    sgn = np.where(jf, 100 * (v / j["V_g"].values - 1), np.nan)
    jstay = ~j["scene"].isin(left).values
    mine_med, mine_sgn = float(np.median(ape[jstay])), float(np.median(sgn[jstay & jf]))
    pub_med, pub_sgn = float(np.median(j["ape"].values[jstay])), float(np.median(j["signed"].values[jstay & jf]))
    d.update(point2_median_ape_mine=mine_med, point2_median_ape_published=pub_med, point2_signed_median_mine=mine_sgn, point2_signed_median_published=pub_sgn,
             point2_abs_diff_median=abs(mine_med - pub_med), point2_abs_diff_signed=abs(mine_sgn - pub_sgn),
             point2_holds_1e9=bool(abs(mine_med - pub_med) <= 1e-9 and abs(mine_sgn - pub_sgn) <= 1e-9))
    d["point2_max_abs_diff_item_ape"] = float(np.abs(ape - j["ape"].values).max())
    # point 3: per plate R0 total against the published tot_v_ape
    tot = tv.groupby("scene")["v_stock"].sum()
    den = it.groupby("scene")["V_g"].sum()
    mine = 100 * np.abs(tot / den.reindex(tot.index) - 1)
    pubt = sc.set_index("scene")["tot_v_ape"].reindex(mine.index)
    rel = np.abs(mine - pubt) / np.abs(pubt)
    stay_pl = ~mine.index.isin(left)
    d["point3_max_rel_diff"] = float(rel[stay_pl].max())
    d["point3_n_plates"] = int(stay_pl.sum())
    d["point3_holds_1e6"] = bool((rel[stay_pl] <= 1e-6).all())
    d["median_plate_total_published"] = float(np.median(sc["tot_v_ape"].values))
    d["median_plate_total_mine"] = float(np.median(mine.values))
    # counts of the published scene table against the chain rows
    nk = tv.groupby("scene").size().reindex(sc["scene"]).values
    nrow = f.groupby("scene").size().reindex(sc["scene"]).fillna(0).values
    d["scenes_n_items_equals_kept_rows"] = bool((nk == sc["n_items"].values).all())
    d["scenes_nonrow_equals_extras_plus_absorbed"] = bool(((nk - nrow) == (sc["extras"] + sc["absorbed"]).values).all())
    d["absorbed_total"] = int(sc["absorbed"].sum())
    d["extras_total"] = int(sc["extras"].sum())
    d["scene_status_all_ok"] = bool((sc["status"] == "ok").all())
    # extra volume share of R0 against the published column (same definition?)
    is_row = set(zip(f["scene"], f["row_item_i"]))
    t2 = tv.assign(is_row=[(s, c) in is_row for s, c in zip(tv["scene"], tv["chain_item_id"])])
    ex = t2[~t2["is_row"]].groupby("scene")["v_stock"].sum().reindex(tv["scene"].unique()).fillna(0.0)
    tt = tv.groupby("scene")["v_stock"].sum().reindex(ex.index)
    sh = (ex / tt).reindex(sc["scene"]).values
    d["extra_share_R0_max_abs_diff_vs_published"] = float(np.nanmax(np.abs(sh - sc["extra_vol_share"].values)))
    return d


# ------------------------------------------------------------------------------------------------------------------------ rows under a reading
def tv_with_vols(tv: pd.DataFrame, rd: dict) -> pd.DataFrame:
    t = tv[["scene", "chain_item_id", "gate_path", "v_stock", "v_carve", "v_plane", "v_env"]].copy()
    fill = t["v_env"] if rd["a1_value"] == "env" else 0.0
    vp = t["v_plane"].where(t["v_plane"].notna(), fill)
    fl = rd["c1_floor"]
    t["V_R0"] = t["v_stock"]
    t["V_CV"] = t["v_carve"]
    t["V_C2"] = vp
    t["V_C1"] = blend(vp, t["v_carve"], 0.75, fl)
    t["V_B25"] = blend(vp, t["v_carve"], 0.25, fl)
    t["V_B50"] = blend(vp, t["v_carve"], 0.50, fl)
    t["a1"] = t["v_plane"].isna()
    return t


def join_items(raw: Raw, r: str, rd: dict, tvv: pd.DataFrame) -> pd.DataFrame:
    it = raw.items[r][["scene", "gid", "family", "V_g", "found", "row_item_i", "V_hat", "ape", "signed"]].copy()
    it["has_stage1"] = [(s, int(g)) in raw.stage1_keys[r] for s, g in zip(it["scene"], it["gid"])]
    hold = it["family"].isin(raw.hold) if r != "val" else pd.Series(False, index=it.index)
    it["cl_family"] = it["family"]
    if rd["nostage1"] == "fit":
        hold = hold & it["has_stage1"]
        it["cl_family"] = np.where(it["has_stage1"], it["family"], "NOROW")
    it["hold"] = hold.values
    it["cl_scene"] = it["scene"]
    n0 = len(it)
    j = it.merge(tvv.drop(columns=["v_stock", "v_carve", "v_plane", "v_env"]), left_on=["scene", "row_item_i"], right_on=["scene", "chain_item_id"], how="left")
    assert len(j) == n0
    found = j["found"].values == 1
    assert not j.loc[found, "V_R0"].isna().any(), "a found item without chain row reached the join"
    vg = j["V_g"].values
    for a in ARMS:
        v = np.where(found, j["V_" + a].values, 0.0)
        j["V_" + a] = v
        j["ape_" + a] = np.where(found, 100 * np.abs(v / vg - 1), 100.0)
        j["sgn_" + a] = np.where(found, 100 * (v / vg - 1), np.nan)
    gp = tvv.groupby("scene")["gate_path"].first()
    j["path"] = j["scene"].map(gp)
    return j


def build(raw: Raw, rd: dict) -> dict:
    ctx = {}
    for r in ROOTS:
        ident = raw.ident[r]
        left = set(ident["left_out"])
        if rd["drop_plates"] == "a1fail":
            left |= set(ident["a1_fail_plates"])
        elif rd["drop_plates"] == "a1any":
            left |= set(ident["a1_plates"])
        tvv = tv_with_vols(raw.tv[r], rd)
        j = join_items(raw, r, rd, tvv)
        t = tvv[~tvv["scene"].isin(left)].copy()
        j = j[~j["scene"].isin(left)].copy()
        ctx[r] = SimpleNamespace(j=j, t=t, left=left)
    return ctx


def fit_of(c: SimpleNamespace, rd: dict) -> pd.DataFrame:
    j = c.j if rd["hold_in_fit"] else c.j[~c.j["hold"]]
    if rd["missed"] == "drop":
        j = j[j["found"] == 1]
    return j


def val_of(c: SimpleNamespace, rd: dict) -> pd.DataFrame:
    j = c.j
    if rd["missed"] == "drop":
        j = j[j["found"] == 1]
    return j


def plate_totals(c: SimpleNamespace, rd: dict, scenes=None) -> pd.DataFrame:
    """Per plate total APE of every arm (R6); `scenes` restricts to the plates given (all plates of c by default)."""
    j, t = c.j, c.t
    if scenes is not None:
        j = j[j["scene"].isin(scenes)]
        t = t[t["scene"].isin(scenes)]
    rows = set(zip(j.loc[j["found"] == 1, "scene"], j.loc[j["found"] == 1, "row_item_i"]))
    is_row = np.array([(s, c_) in rows for s, c_ in zip(t["scene"], t["chain_item_id"])], bool)
    idx = pd.Index(sorted(j["scene"].unique()), name="scene")
    den_all = j.groupby("scene")["V_g"].sum().reindex(idx)
    den_found = j[j["found"] == 1].groupby("scene")["V_g"].sum().reindex(idx).fillna(0.0)
    den = den_all if (rd["plate_den"] == "all" and rd["cond5_pop"] != "scored_both") else den_found
    out = pd.DataFrame(index=idx)
    out["n_scored"] = j.groupby("scene").size().reindex(idx)
    out["n_missed"] = j[j["found"] == 0].groupby("scene").size().reindex(idx).fillna(0).astype(int)
    out["n_kept"] = t.groupby("scene").size().reindex(idx).fillna(0).astype(int)
    out["n_nonrow"] = t[~is_row].groupby("scene").size().reindex(idx).fillna(0).astype(int)
    out["sum_Vg"] = den
    out["path"] = t.groupby("scene")["gate_path"].first().reindex(idx)
    for a in ARMS:
        num = t["V_" + a][is_row].groupby(t["scene"][is_row]).sum().reindex(idx).fillna(0.0) if rd["cond5_pop"] in ("scored", "scored_both") \
            else t.groupby("scene")["V_" + a].sum().reindex(idx)
        out["tot_" + a] = 100 * np.abs(num / den - 1)
        out["sum_" + a] = num
    return out.reset_index()


# ------------------------------------------------------------------------------------------------------------------------ bootstrap
def counts_from(idx: np.ndarray, K: int) -> np.ndarray:
    B = idx.shape[0]
    flat = (idx + (np.arange(B, dtype=np.int64)[:, None] * K)).ravel()
    return np.bincount(flat, minlength=B * K).reshape(B, K).astype(np.int32)


class Boot:
    """The draws of one clustering: numpy.random.default_rng(seed).integers(0, K, size=(B, K)) over the cluster labels (sorted unless told)."""

    def __init__(self, labels_in_order, seed: int, B: int, sorted_labels: bool = True) -> None:
        labs = list(dict.fromkeys(labels_in_order))
        if sorted_labels:
            labs = sorted(labs)
        self.labels, self.K, self.B = labs, len(labs), B
        self.pos = {lab: i for i, lab in enumerate(labs)}
        self.counts = counts_from(np.random.default_rng(seed).integers(0, self.K, size=(B, self.K)), self.K)

    def weights(self, item_labels) -> np.ndarray:
        ci = np.fromiter((self.pos[x] for x in item_labels), dtype=np.int64, count=len(item_labels))
        return self.counts[:, ci]

    @staticmethod
    def wmedian(W: np.ndarray, values: np.ndarray, method: str = "linear") -> np.ndarray:
        """Median of the multiset in which item i is repeated W[b, i] times, for every draw b (NaN if the multiset is empty)."""
        order = np.argsort(values, kind="stable")
        v = np.asarray(values, float)[order]
        cum = np.cumsum(W[:, order], axis=1, dtype=np.int64)
        N = cum[:, -1]
        lo = (N - 1) // 2 + 1
        hi = N // 2 + 1
        pos_lo = np.minimum((cum < lo[:, None]).sum(axis=1), len(v) - 1)
        pos_hi = np.minimum((cum < hi[:, None]).sum(axis=1), len(v) - 1)
        if method == "linear":
            out = 0.5 * (v[pos_lo] + v[pos_hi])
        elif method == "lower":
            out = v[pos_lo]
        else:
            out = v[pos_hi]
        return np.where(N > 0, out, np.nan)


def interval(delta: np.ndarray, rd: dict) -> tuple[float, float]:
    d = delta[~np.isnan(delta)]
    lo, hi = np.percentile(d, [rd["lower_pct"], rd["upper_pct"]], method=rd["pct_method"])
    return float(lo), float(hi)


# ------------------------------------------------------------------------------------------------------------------------ the rule
def sensor_pops(ctx: dict, rd: dict) -> dict:
    return {s: fit_of(ctx[s], rd) for s in SENSORS}


def score_value(per_sensor: dict, rd: dict, ref_sensor: str | None = None) -> float:
    vals = [per_sensor[s] for s in SENSORS]
    if rd["score"] == "mean":
        return float(np.mean(vals))
    if rd["score"] == "fixed":
        return float(per_sensor[ref_sensor])
    return float(max(vals))


def evaluate(raw: Raw, rd: dict, detail: bool = False, boot_cache: dict | None = None, arms_rule=("C1", "C2")) -> dict:
    """The full chain of the declaration under the readings rd: plates kept, FIT / validation sets, the arms, the five conditions of C1 and C2."""
    ctx = build(raw, rd)
    fit = sensor_pops(ctx, rd)
    val = val_of(ctx["val"], rd)
    m = rd["median"]
    res: dict = {"n_fit": {s: int(len(fit[s])) for s in SENSORS}, "n_val": int(len(val)), "left_out": {r: sorted(ctx[r].left) for r in ROOTS}}
    # point estimates
    pe = {a: {} for a in ARMS}
    for a in ARMS:
        for s in SENSORS:
            f = fit[s]
            pe[a]["med_" + s] = med(f["ape_" + a], m)
            sg = f["sgn_" + a] if rd["cond4_pop"] == "found" else np.where(f["found"] == 1, f["sgn_" + a], -100.0)
            pe[a]["sgn_" + s] = med(sg, m)
            big = f["V_g"] >= 80.0 if rd["band80"] == "ge" else f["V_g"] > 80.0
            g = f[big]
            if rd["cond3_pop"] == "found":
                g = g[g["found"] == 1]
            pe[a]["med80_" + s] = med(g["ape_" + a], m)
            pe[a]["n80_" + s] = int(len(g))
        pe[a]["val_med"] = med(val["ape_" + a], m)
    ref_s = max(SENSORS, key=lambda s: pe["R0"]["med_" + s])
    for a in ARMS:
        pe[a]["score"] = score_value({s: pe[a]["med_" + s] for s in SENSORS}, rd, ref_s)
    pt = plate_totals(ctx["val"], rd)
    for a in ARMS:
        pe[a]["val_plate_stat"] = float(np.mean(pt["tot_" + a])) if rd["cond5_stat"] == "mean" else med(pt["tot_" + a], m)
    res["pe"] = pe
    # condition 1: bootstrap of the score difference
    ci = {}
    if rd["c1_clusters"] == "family":
        labs = [x for s in SENSORS for x in fit[s]["cl_family"]]
        seed = SEED_FAM
        lab_of = lambda s: fit[s]["cl_family"].values
    else:
        labs = [x for s in SENSORS for x in fit[s]["cl_scene"]]
        seed = SEED_SCENE
        lab_of = lambda s: fit[s]["cl_scene"].values
    if rd["cluster_universe"] == "all":
        ocol = "family" if rd["c1_clusters"] == "family" else "scene"
        labs = [x for r_ in SENSORS for x in raw.items[r_][ocol]]
    key = (rd["c1_clusters"], seed, rd["B"], rd["sorted_labels"], tuple(sorted(ctx["main"].left)), tuple(sorted(ctx["v3b"].left)), rd["nostage1"], rd["missed"], rd["cluster_universe"])
    if boot_cache is not None and key in boot_cache:
        bt = boot_cache[key]
    else:
        bt = Boot(labs, seed, rd["B"], rd["sorted_labels"])
        if boot_cache is not None:
            boot_cache[key] = bt
    W = {s: bt.weights(lab_of(s)) for s in SENSORS}
    bm = {a: {s: Boot.wmedian(W[s], fit[s]["ape_" + a].values, m) for s in SENSORS} for a in ["R0"] + list(arms_rule)}

    def draw_score(a):
        if rd["score"] == "mean":
            return 0.5 * (bm[a]["main"] + bm[a]["v3b"])
        if rd["score"] == "fixed":
            return bm[a][ref_s]
        return np.maximum(bm[a]["main"], bm[a]["v3b"])

    for a in arms_rule:
        if rd["score"] == "each":
            per = {}
            for s in SENSORS:
                lo, hi = interval(bm[a][s] - bm["R0"][s], rd)
                per[s] = (lo, hi, pe[a]["med_" + s] - pe["R0"]["med_" + s])
            hi = max(per[s][1] for s in SENSORS)
            lo = min(per[s][0] for s in SENSORS)
            ci[a] = dict(point=max(per[s][2] for s in SENSORS), lo=lo, hi=hi, per_sensor={s: dict(lo=per[s][0], hi=per[s][1], point=per[s][2]) for s in SENSORS})
        else:
            d = draw_score(a) - draw_score("R0")
            lo, hi = interval(d, rd)
            ci[a] = dict(point=pe[a]["score"] - pe["R0"]["score"], lo=lo, hi=hi)
        ci[a]["pass"] = bool(ci[a]["hi"] < 0.0)
        ci[a]["margin"] = float(0.0 - ci[a]["hi"])
        ci[a]["excludes0"] = bool((ci[a]["lo"] > 0.0) or (ci[a]["hi"] < 0.0))
    res["cond1"] = ci
    # conditions 2-5
    tol, tol4 = rd["tol"], rd["tol4"]
    rule = {}
    for a in arms_rule:
        c = {}
        c["c1"] = dict(value=ci[a]["point"], lo=ci[a]["lo"], hi=ci[a]["hi"], margin=ci[a]["margin"], passed=ci[a]["pass"])
        d2 = pe[a]["val_med"] - pe["R0"]["val_med"]
        c["c2"] = dict(value=d2, limit=1.0, margin=1.0 - d2, passed=bool(d2 <= 1.0 + tol))
        d3 = {s: pe[a]["med80_" + s] - pe["R0"]["med80_" + s] for s in SENSORS}
        if rd["cond3_form"] == "any":
            ok3 = any(d3[s] <= 1.0 + tol for s in SENSORS)
            mg3 = 1.0 - min(d3.values())
        elif rd["cond3_form"] == "score":
            dd = max(pe[a]["med80_" + s] for s in SENSORS) - max(pe["R0"]["med80_" + s] for s in SENSORS)
            ok3, mg3 = bool(dd <= 1.0 + tol), 1.0 - dd
            d3 = {"score": dd}
        else:
            ok3 = all(d3[s] <= 1.0 + tol for s in SENSORS)
            mg3 = 1.0 - max(d3.values())
        c["c3"] = dict(value=d3, limit=1.0, margin=mg3, passed=bool(ok3))
        s4 = {s: (abs(pe[a]["sgn_" + s]), abs(pe["R0"]["sgn_" + s])) for s in SENSORS}
        ok4s = {s: bool(s4[s][0] <= s4[s][1] + tol4) for s in SENSORS}
        c["c4"] = dict(value={s: s4[s][0] for s in SENSORS}, ref={s: s4[s][1] for s in SENSORS}, margin=min(s4[s][1] - s4[s][0] for s in SENSORS),
                       passed=bool(all(ok4s.values())), per_sensor_pass=ok4s)
        d5 = pe[a]["val_plate_stat"] - pe["R0"]["val_plate_stat"]
        c["c5"] = dict(value=d5, limit=1.0, margin=1.0 - d5, passed=bool(d5 <= 1.0 + tol))
        c["fail"] = [k for k in ("c1", "c2", "c3", "c4", "c5") if not c[k]["passed"]]
        c["holds"] = len(c["fail"]) == 0
        rule[a] = c
    res["rule"] = rule
    if detail:
        res["ctx"], res["fit"], res["val"], res["plates_val"], res["boot"] = ctx, fit, val, pt, bt
    return res


# ------------------------------------------------------------------------------------------------------------------------ stats / strata
def stat_row(df: pd.DataFrame, arm: str, m: str = "linear") -> dict:
    ape = df["ape_" + arm].values
    sg = df["sgn_" + arm].values
    sg = sg[~np.isnan(sg)]
    if len(ape) == 0:
        return dict(n=0, n_found=0, median_ape=np.nan, signed_median=np.nan, mean_ape=np.nan, mean_ape_cap100=np.nan, p90=np.nan, within10=np.nan)
    return dict(n=len(ape), n_found=len(sg), median_ape=med(ape, m), signed_median=med(sg, m), mean_ape=float(np.mean(ape)), mean_ape_cap100=float(np.mean(np.minimum(ape, 100.0))),
                p90=float(np.percentile(ape, 90)), within10=float(np.mean(ape <= 10.0)))


def band_sets(df: pd.DataFrame):
    yield "all", df
    for lo, hi in BANDS:
        yield "band " + band_name(lo, hi), df[band_mask(df["V_g"].values, lo, hi)]


def metrics_table(popname: str, df: pd.DataFrame, N: Numbers, extra_strata: dict | None = None) -> list[dict]:
    rows = []
    strata = list(band_sets(df))
    for key in ("path",):
        for v in sorted(df[key].dropna().unique()):
            strata.append((f"{key} {v}", df[df[key] == v]))
    if extra_strata:
        for nm, sub in extra_strata.items():
            strata.append((nm, sub))
    for nm, sub in strata:
        for a in ARMS:
            s = stat_row(sub, a)
            rows.append(dict(pop=popname, stratum=nm, arm=a, **s))
            for k, v in s.items():
                N.put(f"{popname}.{nm.replace(' ', '_')}.{a}.{k}", v)
    return rows


# ------------------------------------------------------------------------------------------------------------------------ cost of the masks (R13)
def true_mask_frame(raw: Raw, r: str) -> pd.DataFrame:
    s = raw.slim[raw.slim["celltag"] == ROOTS[r]["cell"]][["scene", "item_id", "true_vol_ml", "dual_v_stock", "dual_v_carve", "dual_v_plane"]].copy()
    s = s.rename(columns={"item_id": "gid"})
    s["gid"] = s["gid"].astype(int)
    vt = s["true_vol_ml"].values
    vols = {"R0": s["dual_v_stock"], "CV": s["dual_v_carve"], "C2": s["dual_v_plane"], "C1": blend(s["dual_v_plane"], s["dual_v_carve"], 0.75, 1.0),
            "B25": blend(s["dual_v_plane"], s["dual_v_carve"], 0.25, 1.0), "B50": blend(s["dual_v_plane"], s["dual_v_carve"], 0.50, 1.0)}
    for a, v in vols.items():
        s["tm_ape_" + a] = 100 * np.abs(np.asarray(v, float) / vt - 1)
        s["tm_sgn_" + a] = 100 * (np.asarray(v, float) / vt - 1)
    return s[["scene", "gid"] + [c for c in s.columns if c.startswith("tm_")]]


def cost_table(raw: Raw, ctx: dict, which: str, N: Numbers, tag: str, hold_flag: str = "fit", missed_as_100: bool = False) -> pd.DataFrame:
    """Chain APE minus true-mask APE on the same found items that have a stage-1 row, per root and band (hold_flag: fit = outside HOLD, all = every item).
    missed_as_100 (added after the first commit, HOLD step only): every item that has a stage-1 row, the chain's APE of a missed item being 100 (the population that the
    planner's numbers of 0.8 (i) are reproduced by); the signed medians then run over the found items on both sides."""
    rows = []
    for r in ROOTS:
        j = ctx[r].j
        j = j[j["has_stage1"]] if missed_as_100 else j[(j["found"] == 1) & j["has_stage1"]]
        if r != "val" and hold_flag == "fit":
            j = j[~j["hold"]]
        tm = true_mask_frame(raw, r)
        mj = j.merge(tm, on=["scene", "gid"], how="inner")
        assert len(mj) == len(j)
        for nm, sub in band_sets(mj):
            for a in ARMS:
                if len(sub) == 0:
                    continue
                ch, tr = sub["ape_" + a].values, sub["tm_ape_" + a].values
                fnd = (sub["found"] == 1).values
                row = dict(root=r, stratum=nm, arm=a, n=len(sub), median_chain=med(ch), median_true=med(tr), diff_of_medians=med(ch) - med(tr), median_of_diffs=med(ch - tr),
                           mean_of_diffs=float(np.mean(ch - tr)), signed_median_chain=med(sub["sgn_" + a].values[fnd]), signed_median_true=med(sub["tm_sgn_" + a].values[fnd]))
                rows.append(row)
                for k, v in row.items():
                    if k not in ("root", "stratum", "arm"):
                        N.put(f"{tag}.{r}.{nm.replace(' ', '_')}.{a}.{k}", v)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------------------------------------ intervals (read-out)
def interval_table(raw: Raw, res: dict, rd: dict, N: Numbers) -> pd.DataFrame:
    ctx, fit, val = res["ctx"], res["fit"], res["val"]
    rows = []
    m = rd["median"]
    contrasts = [("CV", "R0"), ("C2", "R0"), ("C1", "R0"), ("B25", "R0"), ("B50", "R0"), ("C2", "C1")]
    for cl, seed in (("family", SEED_FAM), ("scene", SEED_SCENE)):
        col = "cl_family" if cl == "family" else "cl_scene"
        labs = [x for s in SENSORS for x in fit[s][col]]
        bt = Boot(labs, seed, rd["B"], True)
        W = {s: bt.weights(fit[s][col].values) for s in SENSORS}
        bm = {a: {s: Boot.wmedian(W[s], fit[s]["ape_" + a].values, m) for s in SENSORS} for a in ARMS}
        fm = {s: fit[s]["found"].values == 1 for s in SENSORS}
        sgm = {a: {s: Boot.wmedian(W[s][:, fm[s]], fit[s]["sgn_" + a].values[fm[s]], m) for s in SENSORS} for a in ("R0", "C2", "C1")}
        pts = {a: {s: med(fit[s]["ape_" + a], m) for s in SENSORS} for a in ARMS}

        def add(name, a, b, d, point):
            lo, hi = interval(d, rd)
            rows.append(dict(clusters=cl, seed=seed, B=bt.B, K=bt.K, stat=name, arm=a, ref=b, point=point, lo=lo, hi=hi, excludes0=bool(lo > 0 or hi < 0), upper_below0=bool(hi < 0)))
            for k, v in (("point", point), ("lo", lo), ("hi", hi)):
                N.put(f"int.{cl}.{name}.{a}-{b}.{k}", v)

        for a, b in contrasts:
            sa = {s: pts[a][s] for s in SENSORS}
            sb = {s: pts[b][s] for s in SENSORS}
            add("score", a, b, np.maximum(bm[a]["main"], bm[a]["v3b"]) - np.maximum(bm[b]["main"], bm[b]["v3b"]), max(sa.values()) - max(sb.values()))
            for s in SENSORS:
                add("median_" + s, a, b, bm[a][s] - bm[b][s], sa[s] - sb[s])
        # >= 80 mL medians per sensor (vs R0)
        for a in ("C2", "C1"):
            for s in SENSORS:
                f = fit[s]
                big = (f["V_g"].values >= 80.0)
                Wb = W[s][:, big]
                d = Boot.wmedian(Wb, f.loc[big, "ape_" + a].values, m) - Boot.wmedian(Wb, f.loc[big, "ape_R0"].values, m)
                point = med(f.loc[big, "ape_" + a], m) - med(f.loc[big, "ape_R0"], m)
                add("median80_" + s, a, "R0", d, point)
        # signed medians per sensor
        for a in ("C2", "C1"):
            for s in SENSORS:
                d = np.abs(sgm[a][s]) - np.abs(sgm["R0"][s])
                f = fit[s]
                point = abs(med(f["sgn_" + a], m)) - abs(med(f["sgn_R0"], m))
                add("abs_signed_" + s, a, "R0", d, point)
    # validation (no HOLD family there): scene clusters over the 95 plates and family clusters over its five families
    for cl, seed, col in (("scene", SEED_SCENE, "cl_scene"), ("family", SEED_FAM, "cl_family")):
        bt = Boot(list(val[col]), seed, rd["B"], True)
        Wv = bt.weights(val[col].values)
        bm = {a: Boot.wmedian(Wv, val["ape_" + a].values, m) for a in ARMS}
        for a, b in contrasts:
            d = bm[a] - bm[b]
            lo, hi = interval(d, rd)
            point = med(val["ape_" + a], m) - med(val["ape_" + b], m)
            rows.append(dict(clusters=cl, seed=seed, B=bt.B, K=bt.K, stat="val_median", arm=a, ref=b, point=point, lo=lo, hi=hi, excludes0=bool(lo > 0 or hi < 0), upper_below0=bool(hi < 0)))
            for k, v in (("point", point), ("lo", lo), ("hi", hi)):
                N.put(f"int.{cl}.val_median.{a}-{b}.{k}", v)
    pt = res["plates_val"]
    bt = Boot(list(pt["scene"]), SEED_SCENE, rd["B"], True)
    Wp = bt.weights(pt["scene"].values)
    bm = {a: Boot.wmedian(Wp, pt["tot_" + a].values, m) for a in ARMS}
    for a, b in contrasts:
        d = bm[a] - bm[b]
        lo, hi = interval(d, rd)
        point = med(pt["tot_" + a], m) - med(pt["tot_" + b], m)
        rows.append(dict(clusters="scene", seed=SEED_SCENE, B=bt.B, K=bt.K, stat="val_plate_total_median", arm=a, ref=b, point=point, lo=lo, hi=hi, excludes0=bool(lo > 0 or hi < 0), upper_below0=bool(hi < 0)))
        for k, v in (("point", point), ("lo", lo), ("hi", hi)):
            N.put(f"int.scene.val_plate_total_median.{a}-{b}.{k}", v)
    return pd.DataFrame(rows)


def seeds_table(raw: Raw, rd: dict, N: Numbers) -> pd.DataFrame:
    """The deciding interval (score(X) - score(R0), family clusters; scene clusters next to it) at the 100 seeds 20270001..20270100."""
    ctx = build(raw, rd)
    fit = sensor_pops(ctx, rd)
    m = rd["median"]
    rows = []
    for cl, col in (("family", "cl_family"), ("scene", "cl_scene")):
        labs = [x for s in SENSORS for x in fit[s][col]]
        for seed in SEEDS100:
            bt = Boot(labs, seed, rd["B"], True)
            W = {s: bt.weights(fit[s][col].values) for s in SENSORS}
            bm = {a: {s: Boot.wmedian(W[s], fit[s]["ape_" + a].values, m) for s in SENSORS} for a in ("R0", "C2", "C1")}
            sc = {a: np.maximum(bm[a]["main"], bm[a]["v3b"]) for a in bm}
            for a in ("C1", "C2"):
                lo, hi = interval(sc[a] - sc["R0"], rd)
                rows.append(dict(clusters=cl, seed=seed, arm=a, lo=lo, hi=hi, excludes0=bool(lo > 0 or hi < 0), upper_below0=bool(hi < 0)))
    df = pd.DataFrame(rows)
    for (cl, a), g in df.groupby(["clusters", "arm"]):
        N.put(f"seeds.{cl}.{a}.n_seeds", len(g))
        N.put(f"seeds.{cl}.{a}.n_excludes0", int(g["excludes0"].sum()))
        N.put(f"seeds.{cl}.{a}.n_upper_below0", int(g["upper_below0"].sum()))
        N.put(f"seeds.{cl}.{a}.upper_min", float(g["hi"].min()))
        N.put(f"seeds.{cl}.{a}.upper_max", float(g["hi"].max()))
        N.put(f"seeds.{cl}.{a}.upper_median", float(g["hi"].median()))
    return df


# ------------------------------------------------------------------------------------------------------------------------ read-outs (0.7)
def readouts(raw: Raw, res: dict, rd: dict, N: Numbers, allplates: bool = False) -> pd.DataFrame:
    """C1 against C2 and each against R0 by size band, gate path and plates with / without a missed item (FIT items per sensor model, validation); missed share,
    extras per plate and the share of the plate's volume in extras per arm.  `allplates`: the plate's missed flag from every scored item (HOLD step)."""
    ctx, fit, val = res["ctx"], res["fit"], res["val"]
    rows = []
    pops = {"fit_main": fit["main"], "fit_v3b": fit["v3b"], "val": val}
    for nm, df in pops.items():
        r = {"fit_main": "main", "fit_v3b": "v3b", "val": "val"}[nm]
        allj = ctx[r].j
        if allplates:
            pm = allj.groupby("scene")["found"].apply(lambda x: bool((x == 0).any()))
        else:
            sub = allj[~allj["hold"]]
            pm = sub.groupby("scene")["found"].apply(lambda x: bool((x == 0).any()))
        df = df.assign(plate_missed=df["scene"].map(pm).fillna(False))
        extra = {"plate_with_missed": df[df["plate_missed"]], "plate_without_missed": df[~df["plate_missed"]]}
        tab = metrics_table(nm, df, N, extra)
        rows += tab
    out = pd.DataFrame(rows)
    return out


def extras_table(raw: Raw, ctx: dict, N: Numbers, scope: str, roots=tuple(ROOTS)) -> pd.DataFrame:
    rows = []
    for r in roots:
        c = ctx[r]
        j, t = c.j, c.t
        found_rows = set(zip(j.loc[j["found"] == 1, "scene"], j.loc[j["found"] == 1, "row_item_i"]))
        is_row = np.array([(s, k) in found_rows for s, k in zip(t["scene"], t["chain_item_id"])], bool)
        te = t.assign(is_row=is_row)
        nplate = j["scene"].nunique()
        n_missed = int((j["found"] == 0).sum())
        row = dict(root=r, plates=nplate, scored=len(j), missed=n_missed, missed_share=n_missed / len(j), extras=int((~is_row).sum()), extras_per_plate=float((~is_row).sum()) / nplate,
                   plates_with_extras=int(te[~te["is_row"]]["scene"].nunique()))
        for a in ARMS:
            tot = te.groupby("scene")["V_" + a].sum()
            ex = te[~te["is_row"]].groupby("scene")["V_" + a].sum().reindex(tot.index).fillna(0.0)
            share = ex / tot
            row["extra_share_mean_" + a] = float(share.mean())
            row["extra_share_pooled_" + a] = float(ex.sum() / tot.sum())
            row["extra_volume_total_" + a] = float(ex.sum())
        rows.append(row)
        for k, v in row.items():
            if k != "root":
                N.put(f"{scope}.{r}.{k}", v)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------------------------------------ expectations
def judge_expectations(res: dict, rd: dict, cost: pd.DataFrame | None, ident: dict, label: str) -> dict:
    pe, rule, ci = res["pe"], res["rule"], res["cond1"]
    E: dict = {}
    # (a)
    E["a"] = dict(passes=bool(all(ident[r]["n_left_out"] == 0 or ident[r]["share_left_out"] <= 0.01 for r in ROOTS) and all(ident[r]["point1_holds"] and ident[r]["point2_holds_1e9"] and ident[r]["point3_holds_1e6"] for r in ROOTS)),
                  share_left_out={r: ident[r]["share_left_out"] for r in ROOTS})
    # (b)
    if cost is not None and len(cost):
        b = {}
        okall = True
        for r, lo_, hi_ in (("main", None, 1.5), ("val", None, 1.5), ("v3b", 1.0, 3.5)):
            for a in ("R0", "CV", "C2", "C1"):
                x = cost[(cost["root"] == r) & (cost["stratum"] == "all") & (cost["arm"] == a)]
                if not len(x):
                    continue
                dm = float(x["diff_of_medians"].iloc[0])
                ok = (abs(dm) <= hi_) if lo_ is None else (lo_ <= dm <= hi_)
                b[f"{r}.{a}"] = dict(diff_of_medians=dm, ok=bool(ok))
                okall &= bool(ok)
        E["b"] = dict(label=label, passes=bool(okall), detail=b)
    # (c)
    cc = {}
    for a, lo_, hi_ in (("C1", -3.5, -0.5), ("C2", -6.5, -2.5)):
        d = ci[a]["point"]
        cc[a] = dict(score_diff=d, in_range=bool(lo_ <= d <= hi_), range=[lo_, hi_], interval=[ci[a]["lo"], ci[a]["hi"]], excludes0=ci[a]["excludes0"])
    E["c"] = dict(passes=bool(all(v["in_range"] and v["excludes0"] for v in cc.values())), detail=cc)
    # (d)
    c1r, c2r = rule["C1"], rule["C2"]
    d1 = not c1r["c4"]["per_sensor_pass"]["v3b"]
    d2 = all(c1r[k]["passed"] for k in ("c1", "c2", "c3", "c5"))
    d3 = c2r["holds"]
    margins = {"c1": c2r["c1"]["margin"], "c2": c2r["c2"]["margin"], "c3": c2r["c3"]["margin"], "c4": c2r["c4"]["margin"], "c5": c2r["c5"]["margin"]}
    thin = min(margins, key=margins.get)
    d4 = bool(min(margins["c2"], margins["c5"]) <= min(margins.values()))
    E["d"] = dict(passes=bool(d1 and d2 and d3 and d4), c1_fails_cond4_under_v3b=bool(d1), c1_passes_1_2_3_5=bool(d2), c2_passes_all=bool(d3), c2_validation_margin_thinnest=d4,
                  c2_margins=margins, c2_thinnest_condition=thin, c1_c4_per_sensor=c1r["c4"]["per_sensor_pass"])
    # (e)
    e1 = pe["C1"]["score"] - pe["C2"]["score"]
    e2 = pe["C2"]["val_med"] - pe["C1"]["val_med"]
    E["e"] = dict(passes=bool(1.0 <= e1 <= 3.5 and 1.0 <= e2 <= 2.5), fit_c1_minus_c2_score=e1, in_range_fit=bool(1.0 <= e1 <= 3.5),
                  per_sensor_c1_minus_c2={s: pe["C1"]["med_" + s] - pe["C2"]["med_" + s] for s in SENSORS},
                  val_c2_minus_c1=e2, in_range_val=bool(1.0 <= e2 <= 2.5))
    return E


# ------------------------------------------------------------------------------------------------------------------------ alternative readings
def alt_readings() -> list[tuple[str, str, dict]]:
    A = []
    A.append(("declared", "the declaration read literally (R1-R14)", {}))
    for t in (0.0, 1e-6, 1e-3, 1e-2, 1e-1):
        A.append((f"tol_{t:g}", f"tolerance at a limit {t:g} for conditions 2, 3, 5", {"tol": t}))
    for t in (0.0, 1e-3, 1e-1):
        A.append((f"tol4_{t:g}", f"tolerance at the limit of condition 4 {t:g}", {"tol4": t}))
    A.append(("band_gt80", "'80 mL and above' as V_g > 80", {"band80": "gt"}))
    A.append(("cond3_found_only", "condition 3 on found items only (missed left out of the band)", {"cond3_pop": "found"}))
    A.append(("cond3_any_sensor", "condition 3 fails only if worse than 1.0 under BOTH sensor models", {"cond3_form": "any"}))
    A.append(("cond3_score_form", "condition 3 as larger of the two medians (the form of the score)", {"cond3_form": "score"}))
    A.append(("median_lower", "every median by the 'lower' method", {"median": "lower"}))
    A.append(("median_higher", "every median by the 'higher' method", {"median": "higher"}))
    A.append(("score_each_sensor", "condition 1 on each sensor model separately (both upper ends below 0)", {"score": "each"}))
    A.append(("score_mean_sensor", "score = mean of the two sensor medians", {"score": "mean"}))
    A.append(("score_fixed_sensor", "score = median under the sensor model where R0's median is larger", {"score": "fixed"}))
    A.append(("cond1_scene_clusters", "condition 1 with scenes as clusters (seed 20261205)", {"c1_clusters": "scene"}))
    A.append(("family_K27", "family clusters over all 27 family units of the sealed set (the 11 HOLD units carry no FIT item), K = 27", {"cluster_universe": "all"}))
    A.append(("scene_K285", "condition 1 with scene clusters over all 285 plates (plates without a FIT item carry no item), K = 285", {"c1_clusters": "scene", "cluster_universe": "all"}))
    A.append(("upper_95pct", "upper end = 95th percentile (one-sided 95 %)", {"upper_pct": 95.0}))
    A.append(("upper_99_5pct", "upper end = 99.5th percentile (two-sided 99 %)", {"upper_pct": 99.5, "lower_pct": 0.5}))
    A.append(("pct_nearest", "interval percentiles by the 'nearest' method", {"pct_method": "nearest"}))
    A.append(("unsorted_labels", "cluster labels in order of first appearance, not sorted", {"sorted_labels": False}))
    A.append(("B_2000", "B = 2000", {"B": 2000}))
    A.append(("B_20000", "B = 20000", {"B": 20000}))
    A.append(("drop_a1fail_plates", "the plates whose A1 rows fail the flags are left out of every arm (per root)", {"drop_plates": "a1fail"}))
    A.append(("drop_a1any_plates", "every plate that holds an A1 row (empty v_plane) is left out (per root)", {"drop_plates": "a1any"}))
    A.append(("a1_zero", "A1 rows get V_plane = 0 instead of the envelope", {"a1_value": "zero"}))
    A.append(("missed_dropped", "missed items left out of the per-item statistics (found items only)", {"missed": "drop"}))
    A.append(("missed_dropped_den", "missed items left out and their V_g left out of the per-plate denominator", {"missed": "drop", "plate_den": "found"}))
    A.append(("c1_floor_0", "C1 (and blends) floored at 0 instead of 1 mL", {"c1_floor": 0.0}))
    A.append(("nostage1_as_fit", "the scored items without a stage-1 row are FIT items (own cluster label)", {"nostage1": "fit"}))
    A.append(("cond5_scored_only", "condition 5 over the rows (found items) only in the numerator", {"cond5_pop": "scored"}))
    A.append(("cond5_scored_both", "condition 5 over found items on both sides", {"cond5_pop": "scored_both"}))
    A.append(("cond5_mean_over_plates", "condition 5 by the mean over plates instead of the median", {"cond5_stat": "mean"}))
    A.append(("cond4_missed_neg100", "condition 4 with missed items counted as -100 in the signed median", {"cond4_pop": "all_neg100"}))
    A.append(("combo_both_sensor_floor0_tol0", "tolerance 0 with 'gt 80'", {"tol": 0.0, "band80": "gt"}))
    return A


def run_alts(raw: Raw, N: Numbers, boot_cache: dict) -> pd.DataFrame:
    rows = []
    for rid, text, over in alt_readings():
        rd = dict(DECLARED)
        rd.update(over)
        res = evaluate(raw, rd, boot_cache=boot_cache)
        row = dict(reading=rid, what_changes=text)
        for a in CAND:
            r = res["rule"][a]
            row[f"{a}_verdict"] = "holds" if r["holds"] else "fails"
            row[f"{a}_failing"] = ",".join(k[1] for k in r["fail"]) if r["fail"] else ""
            row[f"{a}_c1_hi"] = r["c1"]["hi"]
            row[f"{a}_c1_point"] = r["c1"]["value"]
            row[f"{a}_c2_margin"] = r["c2"]["margin"]
            row[f"{a}_c3_margin"] = r["c3"]["margin"]
            row[f"{a}_c4_margin"] = r["c4"]["margin"]
            row[f"{a}_c5_margin"] = r["c5"]["margin"]
        rows.append(row)
        for k, v in row.items():
            if k not in ("reading", "what_changes"):
                N.put(f"alt.{rid}.{k}", v)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------------------------------------ cross-checks against project code (compare only)
def crosschecks(raw: Raw) -> dict:
    out: dict = {}
    sys.path.insert(0, str(REPO / "pipeline"))
    sys.path.insert(0, str(REPO))
    rng = np.random.default_rng(1)
    va, vb = np.concatenate([rng.uniform(-3, 300, 500), [0.0, 1.0, -1.0, 0.5]]), np.concatenate([rng.uniform(0, 300, 500), [2.0, 0.0, 5.0, 0.2]])
    try:
        import eval.voldial_r2a as V  # noqa: PLC0415
        mx = {}
        for w in (0.25, 0.5, 0.75):
            mx[str(w)] = float(np.max(np.abs(np.asarray(V.log_blend(va, vb, w)) - blend(va, vb, w, 1.0))))
        out["log_blend_max_abs_diff_by_weight"] = mx
        tvv = tv_with_vols(raw.tv["main"], DECLARED)
        ref = np.asarray(V.log_blend(tvv["V_C2"].values, tvv["V_CV"].values, 0.75))
        out["log_blend_max_abs_diff_on_main_rows"] = float(np.max(np.abs(ref - tvv["V_C1"].values)))
        out["floor_ml"] = float(V.SP.FLOOR_ML)
    except Exception as e:  # noqa: BLE001
        out["log_blend_error"] = repr(e)[:300]
    try:
        import eval.szp_meta as M  # noqa: PLC0415
        meta = M.load_meta(REPO)
        hold = M.hold_list(REPO)
        out["szp_hold_list_equals_rule"] = bool(sorted(hold) == raw.hold)
        res = {}
        for r in ("main", "v3b", "val"):
            it = raw.items[r]
            st = "A" if r != "val" else "C"
            frame = pd.DataFrame({"set": st, "scene": it["scene"].values, "item_id": it["gid"].values, "scored": True})
            jm = M.join_meta(frame, meta, hold)
            res[r] = dict(family_equal_published=int((jm["family"].values == it["family"].values).sum()), n=int(len(it)),
                          hold_items=int(jm["hold"].sum()), hold_equal_mine=bool(((jm["hold"].values == 1) == it["family"].isin(raw.hold).values).all()))
        out["join_meta_vs_published_family"] = res
    except Exception as e:  # noqa: BLE001
        out["join_meta_error"] = repr(e)[:300]
    return out


def selfchecks() -> dict:
    """The weighted median of a resample against numpy.median of the replicated array, and the count construction."""
    rng = np.random.default_rng(7)
    out = {}
    for method in ("linear", "lower", "higher"):
        bad = 0
        for trial in range(40):
            n, K = int(rng.integers(5, 60)), int(rng.integers(2, 9))
            lab = rng.integers(0, K, size=n)
            val = np.round(rng.uniform(0, 100, size=n), 1)            # ties on purpose
            idx = rng.integers(0, K, size=(30, K))
            cnt = counts_from(idx, K)
            W = cnt[:, lab]
            got = Boot.wmedian(W, val, method)
            for b in range(30):
                rep = np.concatenate([val[lab == k] for k in idx[b]]) if any((lab == k).any() for k in idx[b]) else np.array([])
                if rep.size == 0:
                    ok = np.isnan(got[b])
                else:
                    exp = np.median(rep) if method == "linear" else np.percentile(rep, 50, method=method)
                    ok = abs(got[b] - exp) < 1e-12
                bad += int(not ok)
        out[f"wmedian_{method}_mismatches_of_1200"] = bad
    return out



def brute_checks(raw: Raw, res: dict, rd: dict) -> dict:
    """The deciding intervals and the validation plate totals recomputed the slow way (explicit replicated resamples, np.median, loops), compared with the vectorised numbers."""
    fit = res["fit"]
    out: dict = {}
    B = rd["B"]
    for cl, col, seed in (("family", "cl_family", SEED_FAM), ("scene", "cl_scene", SEED_SCENE)):
        labs = sorted(set(fit["main"][col]) | set(fit["v3b"][col]))
        K = len(labs)
        idx = np.random.default_rng(seed).integers(0, K, size=(B, K))
        members = {s: {lab: np.flatnonzero(fit[s][col].values == lab) for lab in labs} for s in SENSORS}
        ape = {s: {a: fit[s]["ape_" + a].values for a in ("R0", "C1", "C2")} for s in SENSORS}
        D = {a: np.empty(B) for a in ("C1", "C2")}
        for b in range(B):
            sc = {a: [] for a in ("R0", "C1", "C2")}
            for s in SENSORS:
                ii = np.concatenate([members[s][labs[k]] for k in idx[b]])
                for a in sc:
                    sc[a].append(np.median(ape[s][a][ii]))
            for a in ("C1", "C2"):
                D[a][b] = max(sc[a]) - max(sc["R0"])
        for a in ("C1", "C2"):
            lo, hi = np.percentile(D[a], [2.5, 97.5])
            vec = res["cond1"][a] if cl == "family" else None
            out[f"{cl}.{a}"] = dict(lo=float(lo), hi=float(hi), K=K, vectorised_lo=(vec["lo"] if vec else None), vectorised_hi=(vec["hi"] if vec else None))
    # scene clusters of the vectorised run: the interval_table value
    # validation plate totals by loops
    tv, it = raw.tv["val"], raw.items["val"]
    tot = {a: [] for a in ARMS}
    for sc in sorted(it["scene"].unique()):
        k = tv[tv["scene"] == sc]
        vp = np.where(k["v_plane"].isna(), k["v_env"], k["v_plane"])
        vc = k["v_carve"].values
        vols = {"R0": k["v_stock"].values, "CV": vc, "C2": vp, "C1": np.exp(0.75 * np.log(np.maximum(vp, 1.0)) + 0.25 * np.log(np.maximum(vc, 1.0))),
                "B25": np.exp(0.25 * np.log(np.maximum(vp, 1.0)) + 0.75 * np.log(np.maximum(vc, 1.0))), "B50": np.exp(0.5 * np.log(np.maximum(vp, 1.0)) + 0.5 * np.log(np.maximum(vc, 1.0)))}
        vg = it.loc[it["scene"] == sc, "V_g"].sum()
        for a in ARMS:
            tot[a].append(100 * abs(vols[a].sum() / vg - 1))
    pv = res["plates_val"].set_index("scene").sort_index()
    out["val_plate_total_max_abs_diff"] = {a: float(np.max(np.abs(np.array(tot[a]) - pv["tot_" + a].values))) for a in ARMS}
    out["val_plate_total_median_loops"] = {a: float(np.median(tot[a])) for a in ARMS}
    # FIT medians by sorted lists
    srt = {}
    for s in SENSORS:
        for a in ARMS:
            v = sorted(fit[s]["ape_" + a].tolist())
            n = len(v)
            srt[f"{s}.{a}"] = float(v[n // 2] if n % 2 else 0.5 * (v[n // 2 - 1] + v[n // 2]))
    out["fit_median_by_sorted_list_max_abs_diff"] = max(abs(srt[f"{s}.{a}"] - res["pe"][a]["med_" + s]) for s in SENSORS for a in ARMS)
    return out

# ------------------------------------------------------------------------------------------------------------------------ outputs
def stamp(raw: Raw, t0: float, what: str, extra: dict | None = None) -> dict:
    try:
        head = subprocess.run(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    except Exception:  # noqa: BLE001
        head = "?"
    d = dict(step=what, written=time.strftime("%Y-%m-%d %H:%M:%S %Z"), seconds=round(time.time() - t0, 1), git_head=head, tool_sha256=sha256_file(Path(__file__)),
             python=platform.python_version(), numpy=np.__version__, pandas=pd.__version__, input_sha256=raw.sha)
    d.update(extra or {})
    return d


def cmd_run(out: Path) -> int:
    t0 = time.time()
    out.mkdir(parents=True, exist_ok=True)
    raw = Raw()
    N = Numbers()
    rd = dict(DECLARED)
    dump_json(out / "own_readings.json", {"declared_parameters": DECLARED, "text": READINGS_TEXT, "alternatives": [{"id": a, "what": b, "override": c} for a, b, c in alt_readings()]})
    # identity gate
    ident = raw.ident
    ident_out = {"hold_rule_equals_file": raw.hold == raw.hold_file, "hold_families": raw.hold, "roots": ident}
    for r, d in ident.items():
        for k, v in d.items():
            if isinstance(v, (int, float, bool)):
                N.put(f"gate.{r}.{k}", v)
    stop = [r for r in ROOTS if not (ident[r]["point1_holds"] and ident[r]["point2_holds_1e9"] and ident[r]["point3_holds_1e6"] and ident[r]["limit_2pct_ok"])]
    ident_out["stop_roots"] = stop
    # the printed values of the declaration (first sealed set 19.6 and +15.2; validation 9.6; per-plate total 14.1)
    ident_out["printed_values"] = dict(main_median_ape_round1=round(ident["main"]["point2_median_ape_mine"], 1), main_signed_round1=round(ident["main"]["point2_signed_median_mine"], 1),
                                       val_median_ape_round1=round(ident["val"]["point2_median_ape_mine"], 1), main_plate_total_median_round1=round(ident["main"]["median_plate_total_mine"], 1),
                                       main_equals_19_6=bool(round(ident["main"]["point2_median_ape_mine"], 1) == 19.6), main_signed_equals_15_2=bool(round(ident["main"]["point2_signed_median_mine"], 1) == 15.2))
    ident_out["crosschecks"] = crosschecks(raw)
    ident_out["selfchecks"] = selfchecks()
    dump_json(out / "own_identity.json", ident_out)
    if stop:
        print("STOP: identity gate failed for", stop)
        dump_json(out / "own_stamp.json", stamp(raw, t0, "run (stopped)"))
        return 2
    # declared chain
    cache: dict = {}
    res = evaluate(raw, rd, detail=True, boot_cache=cache)
    ctx, fit, val = res["ctx"], res["fit"], res["val"]
    # joined rows of FIT and validation items (no HOLD item is written here)
    cols = ["scene", "gid", "family", "V_g", "found", "row_item_i", "path", "has_stage1"] + ["V_" + a for a in ARMS] + ["ape_" + a for a in ARMS]
    write_csv(out / "own_joined_val.csv", val[cols].sort_values(["scene", "gid"]))
    write_csv(out / "own_joined_fit_main.csv", fit["main"][cols].sort_values(["scene", "gid"]))
    write_csv(out / "own_joined_fit_v3b.csv", fit["v3b"][cols].sort_values(["scene", "gid"]))
    write_csv(out / "own_plates_val.csv", res["plates_val"])
    a1 = []
    for r in ROOTS:
        tv = raw.tv[r]
        fl = row_flags(tv)
        x = tv.loc[fl["a1"], ["scene", "chain_item_id", "gate_path", "v_stock", "v_carve", "v_env", "identity_pass"]].assign(root=r, a1_pass=fl.loc[fl["a1"], "a1_pass"].values)
        a1.append(x)
    write_csv(out / "own_a1_rows.csv", pd.concat(a1))
    # metrics (FIT per sensor, validation)
    mt = []
    mt += metrics_table("fit_main", fit["main"], N)
    mt += metrics_table("fit_v3b", fit["v3b"], N)
    mt += metrics_table("val", val, N)
    write_csv(out / "own_metrics.csv", pd.DataFrame(mt))
    pt = res["plates_val"]
    for a in ARMS:
        N.put(f"val.plate_total.{a}.median", med(pt["tot_" + a]))
        N.put(f"val.plate_total.{a}.mean", float(pt["tot_" + a].mean()))
        N.put(f"val.plate_total.{a}.p90", float(np.percentile(pt["tot_" + a], 90)))
    for a in ARMS:
        for k, v in res["pe"][a].items():
            N.put(f"pe.{a}.{k}", v)
    # rule
    for a in CAND:
        for ck, c in res["rule"][a].items():
            if isinstance(c, dict):
                for k, v in c.items():
                    if isinstance(v, dict):
                        for k2, v2 in v.items():
                            N.put(f"rule.{a}.{ck}.{k}.{k2}", v2)
                    elif isinstance(v, (int, float, bool, np.floating, np.bool_)):
                        N.put(f"rule.{a}.{ck}.{k}", v)
        N.put(f"rule.{a}.holds", res["rule"][a]["holds"])
        N.put(f"rule.{a}.failing", ",".join(res["rule"][a]["fail"]))
    dump_json(out / "own_rule.json", {"declared_parameters": rd, "rule": res["rule"], "cond1": res["cond1"], "point_estimates": res["pe"], "n_fit": res["n_fit"], "n_val": res["n_val"], "left_out": res["left_out"]})
    # the rule applied to the other arms for information
    other = evaluate(raw, rd, boot_cache=cache, arms_rule=("CV", "B25", "B50"))
    dump_json(out / "own_rule_other_arms.json", {"rule": other["rule"], "cond1": other["cond1"]})
    for a in ("CV", "B25", "B50"):
        N.put(f"rule.{a}.holds", other["rule"][a]["holds"])
        N.put(f"rule.{a}.failing", ",".join(other["rule"][a]["fail"]))
    # intervals and seeds
    it_tab = interval_table(raw, res, rd, N)
    write_csv(out / "own_intervals.csv", it_tab)
    print("intervals done", round(time.time() - t0, 1), "s", flush=True)
    sd = seeds_table(raw, rd, N)
    write_csv(out / "own_seeds.csv", sd)
    print("seeds done", round(time.time() - t0, 1), "s", flush=True)
    bf = brute_checks(raw, res, rd)
    dump_json(out / "own_bruteforce.json", bf)
    print("bruteforce done", round(time.time() - t0, 1), "s", flush=True)
    # read-outs
    ro = readouts(raw, res, rd, N)
    write_csv(out / "own_readouts_strata.csv", ro)
    ex = extras_table(raw, ctx, N, "extras", roots=("val",))                  # main / v3b_nom: the plates hold HOLD items, read in the HOLD step
    write_csv(out / "own_readouts_extras_val.csv", ex)
    cost = cost_table(raw, ctx, "fit", N, "cost_fit", hold_flag="fit")
    write_csv(out / "own_cost_fit.csv", cost)
    # expectations (b on the FIT population here; the all-item population is read in the HOLD step)
    E = judge_expectations(res, rd, cost, ident, "b judged on FIT found items with a stage-1 row (validation: all)")
    dump_json(out / "own_expectations.json", E)
    for k, v in E.items():
        N.put(f"expect.{k}.passes", v["passes"])
    # alternatives
    alt = run_alts(raw, N, cache)
    write_csv(out / "own_alt.csv", alt)
    print("alternatives done", round(time.time() - t0, 1), "s", flush=True)
    write_csv(out / "own_numbers.csv", N.frame())
    dump_json(out / "own_stamp.json", stamp(raw, t0, "run"))
    # screen summary (no HOLD item is touched in this step)
    pe = res["pe"]
    print("identity: ", {r: (ident[r]["n_left_out"], ident[r]["point1_holds"], ident[r]["point2_holds_1e9"], ident[r]["point3_holds_1e6"]) for r in ROOTS})
    print("score:", {a: round(pe[a]["score"], 4) for a in ARMS})
    for a in CAND:
        c = res["rule"][a]
        print(a, "holds" if c["holds"] else "fails", c["fail"], "c1 hi=%.4f point=%.4f" % (c["c1"]["hi"], c["c1"]["value"]), "c2 d=%.4f" % c["c2"]["value"], "c3", {k: round(v, 4) for k, v in c["c3"]["value"].items()},
              "c4", c["c4"]["per_sensor_pass"], "c5 d=%.4f" % c["c5"]["value"])
    return 0


def cmd_hold(out: Path) -> int:
    """LAST step, verification only: HOLD items, per-plate totals of all plates of the first sealed set, the cost of the masks over every found item with a stage-1
    row, and the chain on every item.  Nothing here selects anything."""
    t0 = time.time()
    raw = Raw()
    N = Numbers()
    rd = dict(DECLARED)
    cache: dict = {}
    res = evaluate(raw, rd, detail=True, boot_cache=cache)
    ctx = res["ctx"]
    hold = {s: ctx[s].j[ctx[s].j["hold"]] for s in SENSORS}
    cols = ["scene", "gid", "family", "V_g", "found", "row_item_i", "path", "has_stage1"] + ["V_" + a for a in ARMS] + ["ape_" + a for a in ARMS]
    for s in SENSORS:
        write_csv(out / f"own_hold_items_{s}.csv", hold[s][cols].sort_values(["scene", "gid"]))
    mt = metrics_table("hold_main", hold["main"], N) + metrics_table("hold_v3b", hold["v3b"], N)
    write_csv(out / "own_hold_metrics.csv", pd.DataFrame(mt))
    # per-plate totals of every plate (all items of a plate, HOLD included)
    pts = {}
    for s in SENSORS:
        pts[s] = plate_totals(ctx[s], rd)
        write_csv(out / f"own_hold_plates_{s}.csv", pts[s])
        for a in ARMS:
            N.put(f"hold_plates.{s}.{a}.median_total_ape", med(pts[s]["tot_" + a]))
            N.put(f"hold_plates.{s}.{a}.mean_total_ape", float(pts[s]["tot_" + a].mean()))
            N.put(f"hold_plates.{s}.{a}.p90_total_ape", float(np.percentile(pts[s]["tot_" + a], 90)))
        N.put(f"hold_plates.{s}.n_plates", len(pts[s]))
    # signed per-plate totals are not needed by the declaration; the intervals of the per-plate totals (scene clusters) are
    rows = []
    for s in SENSORS:
        bt = Boot(list(pts[s]["scene"]), SEED_SCENE, rd["B"], True)
        Wp = bt.weights(pts[s]["scene"].values)
        bm = {a: Boot.wmedian(Wp, pts[s]["tot_" + a].values, "linear") for a in ARMS}
        for a, b in (("C2", "R0"), ("C1", "R0"), ("CV", "R0"), ("B25", "R0"), ("B50", "R0"), ("C2", "C1")):
            lo, hi = interval(bm[a] - bm[b], rd)
            point = med(pts[s]["tot_" + a]) - med(pts[s]["tot_" + b])
            rows.append(dict(sensor=s, arm=a, ref=b, point=point, lo=lo, hi=hi))
            for k, v in (("point", point), ("lo", lo), ("hi", hi)):
                N.put(f"hold_int.plate_total.{s}.{a}-{b}.{k}", v)
    write_csv(out / "own_hold_plate_intervals.csv", pd.DataFrame(rows))
    # the cost of the masks over every found item with a stage-1 row (HOLD included), and its read of 0.8 (b)
    cost_all = cost_table(raw, ctx, "all", N, "cost_all", hold_flag="all")
    write_csv(out / "own_hold_cost_all.csv", cost_all)
    E = judge_expectations(res, rd, cost_all, raw.ident, "b judged on every found item with a stage-1 row (HOLD included)")
    dump_json(out / "own_hold_expectations.json", E)
    # added after the first commit (before any first-worker file was opened): the population of the planner's 0.8 (i), every item with a stage-1 row, missed = 100 on the chain side
    cost_fit_p2 = cost_table(raw, ctx, "fit", N, "cost_fit_p2", hold_flag="fit", missed_as_100=True)
    cost_all_p2 = cost_table(raw, ctx, "all", N, "cost_all_p2", hold_flag="all", missed_as_100=True)
    write_csv(out / "own_hold_cost_fit_p2.csv", cost_fit_p2)
    write_csv(out / "own_hold_cost_all_p2.csv", cost_all_p2)
    cost_fit_p1 = cost_table(raw, ctx, "fit", Numbers(), "x", hold_flag="fit")
    Eb = {}
    for nm_, tb in (("p1_fit", cost_fit_p1), ("p1_all", cost_all), ("p2_fit", cost_fit_p2), ("p2_all", cost_all_p2)):
        Eb[nm_] = judge_expectations(res, rd, tb, raw.ident, nm_)["b"]
    dump_json(out / "own_hold_expectation_b_variants.json", Eb)
    # the planner's own numbers of 0.8 (i): R0, chain against true masks, on the same items (a check of the population, not a choice)
    chk = {}
    for r in ("main", "v3b", "val"):
        for nm_, tb in (("p1_found_with_row", cost_all), ("p2_all_with_row_missed_100", cost_all_p2)):
            x = tb[(tb["root"] == r) & (tb["stratum"] == "all") & (tb["arm"] == "R0")]
            chk[f"{r}.{nm_}"] = dict(n=int(x["n"].iloc[0]), median_chain=float(x["median_chain"].iloc[0]), median_true=float(x["median_true"].iloc[0]))
    dump_json(out / "own_hold_planner_check_0_8_i.json", chk)
    # the chain on every scored item (FIT + HOLD): the verdict as a read-out
    rd_all = dict(DECLARED)
    rd_all["hold_in_fit"] = True
    r_all = evaluate(raw, rd_all, boot_cache={})
    res_all = {"rule": r_all["rule"], "cond1": r_all["cond1"], "pe": r_all["pe"], "n_fit": r_all["n_fit"]}
    dump_json(out / "own_hold_all_items_rule.json", res_all)
    for a in CAND:
        N.put(f"hold_all.rule.{a}.holds", res_all["rule"][a]["holds"])
        N.put(f"hold_all.rule.{a}.failing", ",".join(res_all["rule"][a]["fail"]))
        for k, v in res_all["pe"][a].items():
            N.put(f"hold_all.pe.{a}.{k}", v)
    ro = readouts(raw, res, rd, N, allplates=True)
    write_csv(out / "own_hold_readouts_strata_allplates.csv", ro[ro["pop"].isin(["fit_main", "fit_v3b"]) & ro["stratum"].str.startswith("plate")])
    ex = extras_table(raw, ctx, N, "extras", roots=("main", "v3b"))
    write_csv(out / "own_hold_extras.csv", ex)
    write_csv(out / "own_hold_numbers.csv", N.frame())
    dump_json(out / "own_hold_stamp.json", stamp(raw, t0, "hold"))
    print("hold step done; planner check 0.8(i):", chk)
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("step", choices=["run", "hold"])
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args(argv)
    return cmd_run(a.out) if a.step == "run" else cmd_hold(a.out)


if __name__ == "__main__":
    sys.exit(main())
