"""docs/FULL_PLATES_CHAIN.md, stage 2: do the results of stages 1 and 3 (the volume arms R0, CV, C2, C1 with the TRUE masks) hold when the masks are the chain's own?  Arithmetic over rows that exist:
the published rows of the frozen scorer (arm FROZEN1, capture T2: the matching of M1 to M3 is read, never redone) and the three-volume rows of the chain's own cells
(results/fullplates/stage2/tv_rows_*.csv, which hold no truth).  No scan is run, no cluster is used, no sealed set of CONFIRM-2 and no held-out single-food TEST file is read.  numpy / pandas only.

    python -m eval.fullplates_chain join       rows_chain.csv.gz, rows_chain_nonrow.csv.gz, SOURCES.json (the only reader of the published rows, the chain rows and stage 1's rows_slim.csv.gz)
    python -m eval.fullplates_chain identity   0.3 with amendment A1 -> identity2.json (the reference arm R0 only; a failed gate stops the stage and nothing else is scored)
    python -m eval.fullplates_chain score      FIT and validation only: score2.json and its tables (no HOLD item; no plate total or extras of a sealed-set plate)
    python -m eval.fullplates_chain seeds --cluster family|scene   the 100-seed read-outs of the interval of condition 1 for C1 and for C2 -> seeds2_<cluster>.csv
    python -m eval.fullplates_chain decide     the rule of 0.6 applied mechanically to C1 and to C2, the expectations of 0.8 -> decision2.json
    python -m eval.fullplates_chain hold       once, after the decision record is committed: the HOLD items, the per-plate totals and the extras of the first sealed set -> hold2*.csv, hold2.json
    python -m eval.fullplates_chain tables     the generated blocks -> TABLES_CHAIN.md (every number of the document is in one of them)
    python -m eval.fullplates_chain doc        pastes the blocks of TABLES_CHAIN.md into docs/FULL_PLATES_CHAIN.md (between the <!-- block: NAME --> markers)
Run from `pipeline/` (or with PYTHONPATH=pipeline).  After `join` every stage reads only the files of results/fullplates/stage2/, the published rows (for the identity gate) and the HOLD list.

Reused, not re-implemented (eval.fullplates_blend = stage 1's module, eval.size_policy_study, eval.size_policy, eval.szp_meta): the blend (eval.voldial_r2a.log_blend), the bands, the cluster draws and the paired
medians, the score block and its intervals, the interval tables, the block / paste helpers, the family unit and HOLD join.  Nothing is fitted here.
Arms (0.4): R0 = v_stock (the shipped gate with the chain's masks), CV = v_carve, C2 = v_plane (after A1), C1 = log_blend(v_plane, v_carve, 0.75); read-outs BL25 and BL50.  R0, CV and C2 are unfloored; the
blends floor at 1 mL inside the blend.  A missed item has volume 0 and APE 100 in every arm.  There is no layer arm L*: stage 3 named none.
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

from eval import fullplates_blend as FB
from eval import size_policy as SP
from eval import size_policy_study as SS
from eval import szp_meta as META
from eval.voldial_r2a import log_blend

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "results/fullplates/stage2"
DOC = REPO / "docs/FULL_PLATES_CHAIN.md"
S1_SLIM = REPO / "results/fullplates/stage1/rows_slim.csv.gz"
CODE_FILES = ("pipeline/eval/fullplates_chain.py", "pipeline/tests/test_fullplates_chain.py")
DECL_SHA256 = "8f4fad575d1750ac9a2b12dc822f828ce69b69eeb6c68fd2b9c82b9961879776"       # DECL_STAGE2.md of the planner
AMEND_SHA256 = "eb870d0052277a46e8543784fe6f02091ef5f81602dfadae145724d31aa58e71"      # AMEND_STAGE2_A1.md of the planner
DECL_BYTES, AMEND_BYTES, SEPARATOR = 11038, 1563, "\n"                                  # document = declaration + one line feed + amendment (then the stage's own sections)
RULE_ARMS = ("C1", "C2")                                                                # the arms the rule is applied to (no L*: stage 3 named none)

# ------------------------------------------------------------------ the roots (0.2)
ROOTS = ("val", "main", "v3b_nom")
SEALED = ("main", "v3b_nom")                                                            # the first sealed set under the two sensor models
SENSOR = {"val": "ip", "main": "ip", "v3b_nom": "v3b"}                                  # iphone_v2 / lidar_v3b nominal: the two tables of the score
SENSOR_NAME = {"ip": "iphone_v2", "v3b": "lidar_v3b nominal"}
ROOT_LABEL = {"val": "validation plates (iphone_v2)", "main": "first sealed set, iphone_v2", "v3b_nom": "first sealed set, lidar_v3b nominal"}
SRC = {"val": {"tv": "results/fullplates/stage2/tv_rows_val.csv", "manifest": "results/fullplates/stage2/manifest_val.json", "pub": "results/frozen/val", "cell": "C_T2_ip", "set": "C"},
       "main": {"tv": "results/fullplates/stage2/tv_rows_s1_main.csv", "manifest": "results/fullplates/stage2/manifest_s1_main.json", "pub": "results/confirm/main", "cell": "A_T2_ip", "set": "A"},
       "v3b_nom": {"tv": "results/fullplates/stage2/tv_rows_s1_v3b.csv", "manifest": "results/fullplates/stage2/manifest_s1_v3b.json", "pub": "results/confirm/v3b_nom", "cell": "A_T2_v3b", "set": "A"}}
ARM_NAME, CAPTURE = "FROZEN1", "T2"
A1_PLATE = "s992241"                                                                    # the plate named by A1 (read-out with it left out)

# ------------------------------------------------------------------ declared constants
W_C1, W_BL25, W_BL50 = 0.75, 0.25, 0.5                                                  # 0.4: C1 and the two read-outs, the same function as stage 1
ARMS = ("R0", "CV", "C2", "C1")
READ_ARMS = ("BL25", "BL50")
ALL_ARMS = ARMS + READ_ARMS
FOCUS = ("R0", "C2", "C1")                                                              # arms that get intervals in the tables
REFS = ("R0", "C2")
PAIRS = (("C1", "R0"), ("C2", "R0"), ("C1", "C2"), ("CV", "R0"), ("BL25", "R0"), ("BL50", "R0"), ("C1", "CV"))
BIG_ML = SS.BIG_ML                                                                      # 80 mL: condition 3
SMALL_ML = SS.BAND_EDGES[0]                                                             # 10 mL: the smallest band
COND_PP = 1.0                                                                           # conditions 2, 3 and 5: not worse than R0 by more than this many points
TOL = SS.TOL                                                                            # 1e-9: a comparison at a limit is inclusive with this tolerance
B_DEFAULT = SS.B_DEFAULT                                                                # 10 000
SEED_FAMILY, SEED_SCENE = SS.SEED_FAMILY, SS.SEED_SCENE                                 # 20261204, 20261205
SEEDS_100 = tuple(range(20270001, 20270101))
SCORE_TABLES = SS.SCORE_TABLES
ID_RTOL = 1e-6                                                                          # 0.3 points 1 and 3 and A1: relative tolerance
ID_ATOL = 1e-12                                                                         # floor of the absolute tolerance (a value that is exactly 0)
PUB_ATOL = 1e-9                                                                         # 0.3 point 2: the statistics of the joined rows against those of the published rows
LEFT_OUT_STOP = 0.02                                                                    # 0.3: more than 2 % of the plates of a root left out stops the stage
LEFT_OUT_EXPECT = 0.01                                                                  # 0.8 (a): at most 1 %
# 0.8 (b) to (e)
EXP_B_NEAR = 1.5
EXP_B_V3B = (1.0, 3.5)
EXP_C = {"C1": (-3.5, -0.5), "C2": (-6.5, -2.5)}
EXP_E_FIT = (1.0, 3.5)
EXP_E_VAL = (1.0, 2.5)
# printed numbers of the published tables: (value, printed decimals).  main: docs/CONFIRM_RESULTS.md (FROZEN1); val: results/frozen/val/summary.md; v3b_nom: results/confirm/v3b_nom/summary.md
PRINTED = {"main": {"median_ape": (19.6, 1), "median_signed": (15.2, 1), "plate_total_median": (14.1, 1)},
           "val": {"median_ape": (9.6, 1)}}
PRINTED_EXTRA = {"main": {"missed_pct": (0.2, 1), "share_le_10_pct": (30, 0), "p90_ape": (83.8, 1)},
                 "val": {"median_signed": (0.9, 1), "plate_total_median": (6.2, 1), "missed_pct": (0.0, 1), "share_le_10_pct": (52, 0), "p90_ape": (25.6, 1)},
                 "v3b_nom": {"median_ape": (21.7, 1), "median_signed": (11.8, 1), "plate_total_median": (14.8, 1), "missed_pct": (0.5, 1), "share_le_10_pct": (27, 0), "p90_ape": (89.3, 1)}}
STAT_LABEL = {"median_ape": "median strict APE", "median_signed": "signed median of found items", "plate_total_median": "median per-plate total APE", "missed_pct": "missed items, percent",
              "share_le_10_pct": "items within 10 percent, percent", "p90_ape": "90th percentile of the APE"}
LIMIT_SENTENCE = "the only weighed real foods do not support the blend over the shipped gate."

ROWS_COLS = ("root", "scene", "gid", "true_name", "family", "hold", "in_slim", "band", "found", "row_item", "V_g", "v_stock", "v_carve", "v_plane", "v_plane_replay", "v_env", "a1", "footprint_cm2",
             "height_med_mm", "gate_path", "gate_sigma_mm", "gate_forced_sigma_mm", "carve_available", "collector_identity_pass", "id_pass", "id_why", "chain_row_missing", "tm_true_vol_ml",
             "tm_v_stock", "tm_v_carve", "tm_v_plane")
NONROW_COLS = ("root", "scene", "chain_item_id", "item_name", "v_stock", "v_carve", "v_plane", "v_plane_replay", "v_env", "a1", "footprint_cm2", "height_med_mm", "gate_path", "gate_sigma_mm",
               "gate_forced_sigma_mm", "carve_available", "collector_identity_pass", "id_pass", "id_why")
TV_REQUIRED = ("scene", "chain_item_id", "item_name", "v_stock", "v_carve", "v_plane", "v_env", "gate_path", "gate_sigma_mm", "gate_forced_sigma_mm", "carve_available", "footprint_cm2",
               "height_med_mm", "identity_pass", "identity_conflict", "inputs_ok", "row_status", "cell_status")
PUB_ITEM_COLS = ("arm", "scene", "gid", "true_name", "V_g", "found", "row_item", "V_hat", "ape", "signed")
PUB_SCENE_COLS = ("arm", "scene", "status", "n_items", "extras", "absorbed", "extra_vol_share", "tot_v_ape")


def _fail(msg: str):
    raise SystemExit("REFUSED: " + msg)


sha256_file, sha256_bytes, dump, load_json = FB.sha256_file, FB.sha256_bytes, FB.dump, FB.load_json


# ------------------------------------------------------------------ arms, statistics (missed = volume 0, APE 100)
def arm_volumes(vs, vc, vp) -> dict:
    """The arms of 0.4 for the volumes of FOUND items: R0 = v_stock, CV = v_carve, C2 = v_plane (all three unfloored), C1 / BL25 / BL50 = eval.voldial_r2a.log_blend(v_plane, v_carve, w) (the floor of 1 mL
    is inside the blend).  A non-finite volume is an error: nothing is imputed."""
    vs, vc, vp = (np.asarray(x, float) for x in (vs, vc, vp))
    for name, x in (("v_stock", vs), ("v_carve", vc), ("v_plane", vp)):
        if not np.isfinite(x).all():
            raise ValueError(f"non-finite {name}: the arms impute nothing")
    return {"R0": vs, "CV": vc, "C2": vp, "C1": log_blend(vp, vc, W_C1), "BL25": log_blend(vp, vc, W_BL25), "BL50": log_blend(vp, vc, W_BL50)}


def item_arms(df: pd.DataFrame, arms=ALL_ARMS) -> dict:
    """{arm: volume per row of `df`}: a found item takes the arm's volume of its chain row, a missed item (found = 0) has volume 0 in every arm, so that its APE is 100 (M2, M5).  `arms` = ("R0",)
    reads the stock volume only (the identity gate computes no other arm)."""
    found = df["found"].to_numpy(float) == 1
    out = {a: np.zeros(len(df)) for a in arms}
    if found.any():
        if tuple(arms) == ("R0",):
            vs = df.loc[found, "v_stock"].to_numpy(float)
            if not np.isfinite(vs).all():
                raise ValueError("non-finite v_stock: the arms impute nothing")
            out["R0"][found] = vs
        else:
            got = arm_volumes(df.loc[found, "v_stock"], df.loc[found, "v_carve"], df.loc[found, "v_plane"])
            for a in arms:
                out[a][found] = got[a]
    return out


def stats_row(v, vt, found) -> dict:
    """Per set and arm: n, n_found, median strict APE (the headline; a missed item counts 100), the signed median over the FOUND items (M6), mean APE, p90 and the share of items within 10 percent."""
    v, vt, found = np.asarray(v, float), np.asarray(vt, float), np.asarray(found, bool)
    e = SP.ape(v, vt)
    s = SP.signed(v[found], vt[found])
    return {"n": int(len(e)), "n_found": int(found.sum()), "median_ape": float(np.median(e)) if len(e) else float("nan"), "median_signed": float(np.median(s)) if len(s) else float("nan"),
            "mean_ape": float(np.mean(e)) if len(e) else float("nan"), "p90_ape": float(np.percentile(e, 90)) if len(e) else float("nan"),
            "share_ape_le_10": float(np.mean(e <= 10.0)) if len(e) else float("nan")}


def chain_score(medians) -> float:
    """0.6: the score of an arm = the LARGER of its median APEs under iphone_v2 (root main) and under lidar_v3b nominal (root v3b_nom)."""
    return float(max(medians))


def band_of(vg) -> np.ndarray:
    """The true-volume band labels of stage 1 (edges 10, 20, 40, 80 mL; an edge goes to the upper band)."""
    return FB.band_labels(np.asarray(vg, float))


# ------------------------------------------------------------------ amendment A1 and the identity of a chain row (0.3)
def rel_equal(a, b, rtol: float = ID_RTOL) -> np.ndarray:
    """|a - b| <= rtol max(|a|, |b|) (plus a floor of 1e-12 for exact zeros); False where a value is not finite."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    with np.errstate(invalid="ignore"):
        return np.isfinite(a) & np.isfinite(b) & (np.abs(a - b) <= rtol * np.maximum(np.abs(a), np.abs(b)) + ID_ATOL)


def a1_flag(v_plane, v_env) -> np.ndarray:
    """A1: the replay has no plane-closing volume (v_plane empty) and the item's envelope is finite and NOT ABOVE 0.  An empty v_plane with an envelope above 0 (or none) is not covered."""
    vp, ve = np.asarray(v_plane, float), np.asarray(v_env, float)
    with np.errstate(invalid="ignore"):
        return ~np.isfinite(vp) & np.isfinite(ve) & (ve <= 0.0)


def plane_used(v_plane, v_env) -> np.ndarray:
    """V_plane after A1: the replay's number where it exists, v_env on an A1 row, NaN elsewhere (an uncovered empty value; its plate is left out)."""
    vp, ve = np.asarray(v_plane, float), np.asarray(v_env, float)
    return np.where(np.isfinite(vp), vp, np.where(a1_flag(vp, ve), ve, np.nan))


def row_verdict(tv: pd.DataFrame) -> pd.DataFrame:
    """Per chain row (tv_rows file): a1, v_plane_used, id_pass, id_why.  A row passes when
       * it has a plane volume (or is an A1 row) and every volume it uses is finite, and
       * a row with a plane volume carries the collector's flag identity_pass, an A1 row has row_status and cell_status ok, inputs_ok, no identity_conflict and v_stock equal to v_env (plane-path plate)
         or to v_carve (carve-path plate) to 1e-6 relative.  On a plane-path plate the flags identity_ok and audit_ok of an A1 row are False by construction (there is no plane volume to compare with)
         and are not asked for."""
    vp, ve = tv["v_plane"].to_numpy(float), tv["v_env"].to_numpy(float)
    a1 = a1_flag(vp, ve)
    used = plane_used(vp, ve)
    path = tv["gate_path"].astype(str).to_numpy()
    path_ok = np.isin(path, ["plane", "carve"])
    ref = np.where(path == "plane", ve, tv["v_carve"].to_numpy(float))
    other = ((tv["row_status"].astype(str) == "ok") & (tv["cell_status"].astype(str) == "ok") & tv["inputs_ok"].astype(bool) & ~tv["identity_conflict"].astype(bool)).to_numpy()
    eq = rel_equal(tv["v_stock"].to_numpy(float), ref)
    finite = np.isfinite(tv["v_stock"].to_numpy(float)) & np.isfinite(tv["v_carve"].to_numpy(float)) & np.isfinite(used)
    a1_ok = a1 & other & eq
    plain_ok = np.isfinite(vp) & tv["identity_pass"].astype(bool).to_numpy()
    ok = finite & path_ok & np.where(a1, a1_ok, plain_ok)
    why = []
    for i in range(len(tv)):
        if ok[i]:
            why.append("")
        elif not path_ok[i]:
            why.append("gate path is neither plane nor carve")
        elif not np.isfinite(vp[i]) and not a1[i]:
            why.append("empty v_plane with an envelope above 0 or missing: not covered by A1")
        elif not finite[i]:
            why.append("a volume is not finite")
        elif a1[i]:
            why.append("A1 row: " + ("a status or inputs flag fails" if not other[i] else "v_stock differs from " + ("v_env" if path[i] == "plane" else "v_carve")))
        else:
            why.append("the collector's identity flags fail")
    return pd.DataFrame({"a1": a1, "v_plane_used": used, "id_pass": ok, "id_why": why}, index=tv.index)


# ------------------------------------------------------------------ rows: reading and writing
def write_gz_csv(df: pd.DataFrame, path: Path) -> dict:
    """The file stage 1 writes: `to_csv(index=False)` (round-trip floats), gzip with mtime 0.  Returns the sha256 of the file and of the csv text."""
    text = df.to_csv(index=False)
    buf = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=buf, mtime=0) as gz:
        gz.write(text.encode())
    Path(path).write_bytes(buf.getvalue())
    return {"sha256": sha256_bytes(buf.getvalue()), "csv_sha256": sha256_bytes(text.encode()), "rows": int(len(df)), "columns": list(df.columns)}


STR_COLS = {"root": str, "scene": str, "family": str, "gate_path": str, "true_name": str, "band": str, "id_why": str, "item_name": str}


def read_rows(path: Path) -> pd.DataFrame:
    d = pd.read_csv(path, low_memory=False, float_precision="round_trip", dtype=STR_COLS, keep_default_na=False, na_values=[""])
    for c in ("id_why", "true_name", "item_name", "family", "gate_path"):
        if c in d:
            d[c] = d[c].fillna("")
    return d


def read_chain_rows(path: Path, root: str) -> pd.DataFrame:
    """The three-volume rows of one root (no truth): the columns the stage needs, one row per kept chain item, unique (scene, chain_item_id), arm FROZEN1 at T2."""
    d = pd.read_csv(path, low_memory=False, float_precision="round_trip", dtype={"scene": str, "gate_path": str, "item_name": str})
    miss = [c for c in TV_REQUIRED if c not in d.columns]
    if miss:
        raise KeyError(f"{path}: the chain rows lack the columns {miss}")
    if d.duplicated(["scene", "chain_item_id"]).any():
        raise ValueError(f"{root}: duplicate (scene, chain_item_id) chain rows")
    if "arm" in d and set(d["arm"].astype(str)) != {ARM_NAME}:
        raise ValueError(f"{root}: the chain rows are not all of arm {ARM_NAME}")
    if "capture" in d and set(d["capture"].astype(str)) != {CAPTURE}:
        raise ValueError(f"{root}: the chain rows are not all of capture {CAPTURE}")
    return d.sort_values(["scene", "chain_item_id"]).reset_index(drop=True)


def read_published(pub: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The published rows of the frozen scorer for arm FROZEN1: one row per scored ground-truth item (rows_items.csv) and one per plate (rows_scenes.csv)."""
    it = pd.read_csv(Path(pub) / "rows_items.csv", low_memory=False, float_precision="round_trip", dtype={"scene": str})
    sc = pd.read_csv(Path(pub) / "rows_scenes.csv", low_memory=False, float_precision="round_trip", dtype={"scene": str})
    for d, cols in ((it, PUB_ITEM_COLS), (sc, PUB_SCENE_COLS)):
        miss = [c for c in cols if c not in d.columns]
        if miss:
            raise KeyError(f"{pub}: the published rows lack the columns {miss}")
    it = it[it["arm"] == ARM_NAME].sort_values(["scene", "gid"]).reset_index(drop=True)
    sc = sc[sc["arm"] == ARM_NAME].sort_values("scene").reset_index(drop=True)
    if it.duplicated(["scene", "gid"]).any() or sc.duplicated("scene").any():
        raise ValueError(f"{pub}: duplicate published rows")
    return it, sc


# ------------------------------------------------------------------ stage join
def derive_units(missing: pd.DataFrame, set_letter: str, repo: Path = REPO, train_summary: Path = FB.TRAIN_SUMMARY) -> pd.DataFrame:
    """Family unit and HOLD flag of scored items that have no row in stage 1's file, with stage 1's own join (eval.szp_meta.join_meta, the metadata of the sealed and validation sets and the
    train summary); `missing` has the columns scene and gid; returns family and hold in the same order."""
    items = pd.DataFrame({"set": set_letter, "scene": missing["scene"].astype(str).to_numpy(), "item_id": missing["gid"].astype(int).to_numpy(), "scored": True})
    joined = META.join_meta(items, META.load_meta(repo, Path(train_summary)), META.hold_list(repo), META.N_HOLD)
    return pd.DataFrame({"family": joined["family"].astype(str).to_numpy(), "hold": joined["hold"].astype(int).to_numpy()}, index=missing.index)


def join_root(root: str, tv: pd.DataFrame, items: pd.DataFrame, slim_cell: pd.DataFrame, derive=None) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """One root: (rows, nonrow, facts).  `rows` has one row per scored ground-truth item (the published rows, found or missed): the family unit and HOLD flag of stage 1's slim rows (by scene and item id;
    `derive(missing)` for an item without a row there), the volumes of the chain item `row_item` of the same scene for a found item (empty for a missed one), and the verdict of the chain row (A1 applied).
    `nonrow` = the kept chain items that are no row (extras and absorbed fragments): they enter the per-plate totals only (M7)."""
    tv = tv.copy()
    v = row_verdict(tv)
    tv = pd.concat([tv, v], axis=1)
    items = items[["scene", "gid", "true_name", "V_g", "found", "row_item"]].sort_values(["scene", "gid"]).reset_index(drop=True)
    sl = slim_cell.rename(columns={"item_id": "gid", "true_vol_ml": "tm_true_vol_ml", "geom_vol_ml": "tm_v_stock", "dual_v_carve": "tm_v_carve", "dual_v_plane": "tm_v_plane"})
    sl = sl[["scene", "gid", "family", "hold", "tm_true_vol_ml", "tm_v_stock", "tm_v_carve", "tm_v_plane"]]
    if sl.duplicated(["scene", "gid"]).any():
        raise ValueError(f"{root}: duplicate stage-1 rows")
    rows = items.merge(sl, on=["scene", "gid"], how="left", indicator=True)
    rows["in_slim"] = (rows["_merge"] == "both").astype(int)
    rows = rows.drop(columns="_merge")
    miss = rows["in_slim"] == 0
    derived = []
    if miss.any():
        d = (derive or (lambda m: derive_units(m, SRC[root]["set"])))(rows.loc[miss, ["scene", "gid"]])
        rows.loc[miss, "family"] = d["family"].to_numpy()
        rows.loc[miss, "hold"] = d["hold"].to_numpy()
        derived = [{"scene": s, "gid": int(g), "true_name": n, "family": f, "hold": int(h)}
                   for s, g, n, f, h in zip(rows.loc[miss, "scene"], rows.loc[miss, "gid"], rows.loc[miss, "true_name"], rows.loc[miss, "family"], rows.loc[miss, "hold"])]
    rows["hold"] = rows["hold"].astype(int)
    rows["found"] = rows["found"].astype(int)
    found = rows["found"] == 1
    if rows.loc[found, "row_item"].isna().any() or rows.loc[found].duplicated(["scene", "row_item"]).any():
        raise ValueError(f"{root}: a found item without a row item, or two found items with the same chain item")
    key = tv[["scene", "chain_item_id", "v_stock", "v_carve", "v_plane_used", "v_plane", "v_env", "a1", "footprint_cm2", "height_med_mm", "gate_sigma_mm", "gate_forced_sigma_mm", "carve_available",
              "identity_pass", "id_pass", "id_why"]].rename(columns={"identity_pass": "collector_identity_pass", "v_plane": "v_plane_replay", "v_plane_used": "v_plane"})
    rows["row_item_key"] = np.where(found, rows["row_item"], -1).astype(int)
    key = key.rename(columns={"chain_item_id": "row_item_key"})
    rows = rows.merge(key, on=["scene", "row_item_key"], how="left")
    found = rows["found"] == 1
    rows["chain_row_missing"] = (found & rows["id_pass"].isna()).astype(int)
    rows["row_item"] = rows["row_item"].where(found).astype("Int64")
    # the chain's gate path and sigma are per plate: every item of a plate (a missed one too) carries the plate's
    path = tv.groupby("scene")["gate_path"].agg(lambda s: sorted(set(s.astype(str))))
    if (path.map(len) != 1).any():
        raise ValueError(f"{root}: a plate with chain items on two gate paths")
    rows["gate_path"] = rows["scene"].map(path.map(lambda x: x[0])).fillna("none")
    sig = tv.groupby("scene")[["gate_sigma_mm", "gate_forced_sigma_mm"]].first()
    if (tv.groupby("scene")[["gate_sigma_mm", "gate_forced_sigma_mm"]].nunique(dropna=False).max() > 1).any():
        raise ValueError(f"{root}: a plate whose chain items carry different gate sigmas")
    rows["gate_sigma_mm"] = rows["scene"].map(sig["gate_sigma_mm"])
    rows["gate_forced_sigma_mm"] = rows["scene"].map(sig["gate_forced_sigma_mm"])
    rows["band"] = band_of(rows["V_g"].to_numpy(float))
    rows["root"] = root
    for c in ("id_pass", "a1", "carve_available", "collector_identity_pass"):
        rows[c] = rows[c].astype(float).astype("Int64")
    rows = rows[list(ROWS_COLS)].reset_index(drop=True)
    is_row = set(zip(rows.loc[found, "scene"], rows.loc[found, "row_item"].astype(int)))
    nr = tv[[(s, int(i)) not in is_row for s, i in zip(tv["scene"], tv["chain_item_id"])]].copy()
    nr = nr.rename(columns={"identity_pass": "collector_identity_pass", "v_plane": "v_plane_replay", "v_plane_used": "v_plane"})
    nr["root"] = root
    for c in ("a1", "id_pass", "carve_available", "collector_identity_pass"):
        nr[c] = nr[c].astype(int)
    nr = nr[list(NONROW_COLS)].reset_index(drop=True)
    facts = {"scored_items": int(len(rows)), "found": int(found.sum()), "missed": int((~found).sum()), "hold_items": int(rows["hold"].sum()), "plates": int(rows["scene"].nunique()),
             "chain_rows": int(len(tv)), "chain_rows_that_are_rows": int(found.sum()), "nonrow_chain_rows": int(len(nr)), "items_without_a_stage1_row": derived,
             "a1_rows": [{"scene": s, "chain_item_id": int(i), "gate_path": p, "is_row": bool((s, int(i)) in is_row), "v_stock": float(a), "v_env": float(b), "id_pass": bool(c)}
                         for s, i, p, a, b, c in zip(tv.loc[tv["a1"], "scene"], tv.loc[tv["a1"], "chain_item_id"], tv.loc[tv["a1"], "gate_path"], tv.loc[tv["a1"], "v_stock"],
                                                     tv.loc[tv["a1"], "v_env"], tv.loc[tv["a1"], "id_pass"])],
             "chain_rows_id_pass": int(tv["id_pass"].sum()), "chain_rows_id_fail": int((~tv["id_pass"]).sum()), "collector_identity_pass_false": int((~tv["identity_pass"].astype(bool)).sum()),
             "carve_unavailable_rows": int((~tv["carve_available"].astype(bool)).sum()), "gate_paths_by_plate": {k: int(x) for k, x in path.map(lambda z: z[0]).value_counts().items()}}
    return rows, nr, facts


def stage_join(out: Path, repo: Path = REPO, allow_dirty: bool = False, slim_path: Path = S1_SLIM, derive=None) -> dict:
    """Builds rows_chain.csv.gz, rows_chain_nonrow.csv.gz and SOURCES.json from the chain rows, the published rows and stage 1's slim rows."""
    require_declaration(repo, DOC, allow_dirty)
    code = require_clean_code(allow_dirty, repo)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    slim = FB.read_slim(slim_path)
    parts, nparts, facts, srcs = [], [], {}, {}
    for root in ROOTS:
        cfg = SRC[root]
        tv = read_chain_rows(repo / cfg["tv"], root)
        items, scenes = read_published(repo / cfg["pub"])
        cell = slim[slim["celltag"] == cfg["cell"]]
        rows, nr, f = join_root(root, tv, items, cell, derive)
        f["published_plates"] = int(len(scenes))
        facts[root] = f
        parts.append(rows)
        nparts.append(nr)
        srcs[root] = {"chain_rows": {"path": cfg["tv"], "sha256": sha256_file(repo / cfg["tv"]), "rows": int(len(tv))}, "manifest": {"path": cfg["manifest"], "sha256": sha256_file(repo / cfg["manifest"])},
                      "published_items": {"path": cfg["pub"] + "/rows_items.csv", "sha256": sha256_file(repo / cfg["pub"] / "rows_items.csv"), "rows_of_arm": int(len(items))},
                      "published_scenes": {"path": cfg["pub"] + "/rows_scenes.csv", "sha256": sha256_file(repo / cfg["pub"] / "rows_scenes.csv"), "rows_of_arm": int(len(scenes))}, "stage1_cell": cfg["cell"]}
    rows, nonrow = pd.concat(parts, ignore_index=True), pd.concat(nparts, ignore_index=True)
    h_rows, h_non = write_gz_csv(rows, out / "rows_chain.csv.gz"), write_gz_csv(nonrow, out / "rows_chain_nonrow.csv.gz")
    back = read_rows(out / "rows_chain.csv.gz")
    for c in ("V_g", "v_stock", "v_carve", "v_plane", "v_env", "tm_v_stock"):
        if not np.array_equal(back[c].to_numpy(float), rows[c].to_numpy(float), equal_nan=True):
            raise ValueError(f"rows_chain.csv.gz does not round-trip {c}")
    rec = {"stage": "join", "sources": srcs, "stage1_rows_slim": {"path": str(Path(slim_path).relative_to(repo)) if Path(slim_path).is_relative_to(repo) else str(slim_path), "sha256": sha256_file(slim_path)},
           "metadata_inputs": {p: sha256_file(repo / p) for p in ("results/frozen2/hold_families.txt", "results/confirm/sealed/META.json", "results/valcap/valcap_summary.json")},
           "train_summary": {"path": str(FB.TRAIN_SUMMARY), "sha256": sha256_file(FB.TRAIN_SUMMARY) if Path(FB.TRAIN_SUMMARY).exists() else None},
           "hold_families": META.hold_list(repo), "facts": facts, "rows_chain": {"file": "rows_chain.csv.gz", **h_rows}, "rows_chain_nonrow": {"file": "rows_chain_nonrow.csv.gz", **h_non},
           "builder": code_state(repo)}
    dump(rec, out / "SOURCES.json")
    return rec


# ------------------------------------------------------------------ git, code state, refusals
def committed_bytes(rel: str, repo: Path = REPO):
    r = subprocess.run(["git", "-C", str(repo), "show", f"HEAD:{rel}"], capture_output=True)
    return r.stdout if r.returncode == 0 else None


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


def doc_prefix_ok(data: bytes) -> bool:
    """The document starts with the declaration (11038 bytes, sha256 8f4fad57...), one line feed, then amendment A1 (1563 bytes, sha256 eb870d00...); what follows is the stage's own text."""
    n, m = DECL_BYTES, DECL_BYTES + len(SEPARATOR)
    if len(data) < m + AMEND_BYTES:
        return False
    return bool(sha256_bytes(data[:n]) == DECL_SHA256 and data[n:m] == SEPARATOR.encode() and sha256_bytes(data[m:m + AMEND_BYTES]) == AMEND_SHA256)


def require_declaration(repo: Path = REPO, doc: Path = DOC, allow_dirty: bool = False) -> None:
    """Every stage starts only when the document holds the declaration and the amendment byte for byte, and (unless allow_dirty) when HEAD holds them too."""
    doc = Path(doc)
    if not doc.exists() or not doc_prefix_ok(doc.read_bytes()):
        _fail("docs/FULL_PLATES_CHAIN.md is missing or does not start with the planner's declaration and amendment A1 (sha256 " + DECL_SHA256[:16] + ", " + AMEND_SHA256[:16] + ")")
    if not allow_dirty:
        try:
            rel = str(doc.resolve().relative_to(Path(repo).resolve()))
        except ValueError:
            _fail("the document is outside the repository")
        c = committed_bytes(rel, repo)
        if c is None or not doc_prefix_ok(c):
            _fail("HEAD does not hold the declaration and the amendment in docs/FULL_PLATES_CHAIN.md (commit them first)")


def require_files(files, repo: Path = REPO, allow_dirty: bool = False, what: str = "the files") -> None:
    miss = [str(f) for f in files if not Path(f).exists()]
    if miss:
        _fail(f"{what} are missing: " + ", ".join(miss))
    bad = [] if allow_dirty else FB.uncommitted(list(files), repo)
    if bad:
        _fail(f"{what} are not committed: " + "; ".join(bad))


def require_identity(out: Path = OUT, repo: Path = REPO, allow_dirty: bool = False) -> dict:
    """0.3: no number of an arm other than R0 before the identity gate has passed and its record is committed."""
    p = Path(out) / "identity2.json"
    if not p.exists():
        _fail("identity2.json is missing: the identity gate (declaration 0.3 with A1) comes before any number of an arm other than R0")
    j = json.loads(p.read_text())
    if not j.get("passed"):
        _fail("the identity gate did not pass (identity2.json: passed is false)")
    require_files([p, Path(out) / "rows_chain.csv.gz", Path(out) / "rows_chain_nonrow.csv.gz", Path(out) / "SOURCES.json"], repo, allow_dirty, "the identity record and the rows")
    return j


# ------------------------------------------------------------------ stage identity (0.3 with A1): the reference arm R0 only
def printed_ok(value: float, printed: float, decimals: int) -> bool:
    """`value` equals a printed number to the printed precision: within half a unit of its last printed digit (inclusive)."""
    return bool(np.isfinite(value) and abs(float(value) - float(printed)) <= 0.5 * 10.0 ** (-decimals) + 1e-9)


def r0_statistics(ape, signed_found, found, plate_ape) -> dict:
    """The statistics of the identity gate: median strict APE, the signed median of the found items, the missed share and the share within 10 percent (percent), p90, and the median per-plate total APE."""
    ape, signed_found, found, plate_ape = (np.asarray(x, float) for x in (ape, signed_found, found, plate_ape))
    return {"median_ape": float(np.median(ape)), "median_signed": float(np.median(signed_found)) if len(signed_found) else float("nan"), "missed_pct": 100.0 * float(np.mean(found == 0)),
            "share_le_10_pct": 100.0 * float(np.mean(ape <= 10.0)), "p90_ape": float(np.percentile(ape, 90)), "plate_total_median": float(np.median(plate_ape)) if len(plate_ape) else float("nan")}


def identity_root(root: str, rows: pd.DataFrame, nonrow: pd.DataFrame, pub_items: pd.DataFrame, pub_scenes: pd.DataFrame) -> dict:
    """The identity gate of one root on the joined rows (rows = rows_chain of the root, nonrow = its chain items that are no row) against the published rows of arm FROZEN1."""
    plates = sorted(set(pub_items["scene"].astype(str)) | set(pub_scenes["scene"].astype(str)))
    reasons: dict = {s: [] for s in plates}
    found = rows["found"].to_numpy(float) == 1
    ok_row = rows["id_pass"].fillna(0).to_numpy(float) == 1
    for s, g in rows[found & ~ok_row].groupby("scene"):
        reasons.setdefault(s, []).append(f"{len(g)} found item(s) whose chain row fails the identity flags or is missing")
    for s, g in nonrow[nonrow["id_pass"].fillna(0) != 1].groupby("scene"):
        reasons.setdefault(s, []).append(f"{len(g)} kept chain item(s) that are no row fail the identity flags")
    kept = pd.concat([rows.loc[found, "scene"], nonrow["scene"]]).value_counts()
    for s in plates:
        if int(kept.get(s, 0)) == 0:
            reasons[s].append("no kept chain row (the cell failed, was skipped or kept nothing)")
    left = {s: r for s, r in reasons.items() if r}
    stays = [s for s in plates if s not in left]
    sset = set(stays)
    share = len(left) / len(plates) if plates else float("nan")
    rows_s, non_s = rows[rows["scene"].isin(sset)], nonrow[nonrow["scene"].isin(sset)]
    pub_i, pub_s = pub_items[pub_items["scene"].isin(sset)], pub_scenes[pub_scenes["scene"].isin(sset)]
    # point 1: every found item has a passing chain row and v_stock equals the published V_hat
    fi = rows_s[rows_s["found"] == 1].merge(pub_i[["scene", "gid", "V_hat"]], on=["scene", "gid"], how="left")
    vs, vh = fi["v_stock"].to_numpy(float), fi["V_hat"].to_numpy(float)
    eq = rel_equal(vs, vh)
    with np.errstate(invalid="ignore", divide="ignore"):
        rel = np.abs(vs - vh) / np.maximum(np.maximum(np.abs(vs), np.abs(vh)), ID_ATOL)
    p1 = {"found_items": int(len(fi)), "with_chain_row": int((fi["chain_row_missing"] == 0).sum()), "chain_row_passes": int((fi["id_pass"] == 1).sum()), "v_stock_equals_v_hat": int(eq.sum()),
          "max_rel_diff": float(np.nanmax(rel)) if len(rel) else 0.0, "rtol": ID_RTOL}
    p1["passed"] = bool(p1["with_chain_row"] == p1["found_items"] == p1["chain_row_passes"] == p1["v_stock_equals_v_hat"])
    # point 2: the statistics of R0 from the joined rows and from the published rows, on the same plates
    ap_j, vt_j = item_arms(rows_s, ("R0",))["R0"], rows_s["V_g"].to_numpy(float)
    fj = rows_s["found"].to_numpy(float) == 1
    ape_j = SP.ape(ap_j, vt_j)
    sg_j = SP.signed(ap_j[fj], vt_j[fj])
    pf = plate_frame(rows_s, item_arms(rows_s, ("R0",)), non_s, nonrow_arms(non_s, ("R0",)), arms=("R0",))
    joined = r0_statistics(ape_j, sg_j, fj.astype(float), pf["R0_ape"].to_numpy(float))
    fp = pub_i["found"].to_numpy(float) == 1
    pub_stats = r0_statistics(pub_i["ape"].to_numpy(float), pub_i.loc[fp, "signed"].to_numpy(float), fp.astype(float), pub_s["tot_v_ape"].to_numpy(float))
    equal = {k: bool(np.isfinite(joined[k]) and abs(joined[k] - pub_stats[k]) <= PUB_ATOL) for k in joined}
    printed = []
    for table, req in ((PRINTED.get(root, {}), True), (PRINTED_EXTRA.get(root, {}), False)):
        for k, (val, nd) in table.items():
            printed.append({"statistic": k, "printed": val, "decimals": nd, "recomputed": joined[k], "published_rows": pub_stats[k], "equal": printed_ok(joined[k], val, nd), "required": req})
    p2 = {"joined": joined, "published": pub_stats, "equal_1e9": equal, "atol": PUB_ATOL, "printed": printed}
    p2["passed"] = bool(equal["median_ape"] and equal["median_signed"] and all(r["equal"] for r in printed if r["required"]))
    # point 3: per plate, 100 |sum of v_stock over all kept chain items / sum of V_g - 1| against the published tot_v_ape
    pj = pf.set_index("scene")
    ps = pub_s.set_index("scene")
    a, b = pj["R0_ape"].reindex(ps.index).to_numpy(float), ps["tot_v_ape"].to_numpy(float)
    eq3 = rel_equal(a, b)
    with np.errstate(invalid="ignore", divide="ignore"):
        rel3 = np.abs(a - b) / np.maximum(np.maximum(np.abs(a), np.abs(b)), ID_ATOL)
    p3 = {"plates": int(len(ps)), "n_equal": int(eq3.sum()), "max_rel_diff": float(np.nanmax(rel3)) if len(rel3) else 0.0, "rtol": ID_RTOL, "passed": bool(len(ps) == int(eq3.sum()))}
    # informational: counts of kept items and extras against the published plate rows; the extras volume share of R0 against the published one
    nk = (rows_s[rows_s["found"] == 1].groupby("scene").size().reindex(ps.index).fillna(0) + non_s.groupby("scene").size().reindex(ps.index).fillna(0)).to_numpy()
    nn = non_s.groupby("scene").size().reindex(ps.index).fillna(0).to_numpy()
    share_j = (pj["R0_extra_v"].reindex(ps.index) / pj["R0_v"].reindex(ps.index)).to_numpy(float)
    with np.errstate(invalid="ignore"):
        d_share = np.abs(share_j - ps["extra_vol_share"].to_numpy(float))
    info = {"published_n_items_equals_kept_chain_rows": int((ps["n_items"].to_numpy() == nk).sum()), "published_extras_plus_absorbed_equals_non_row_items": int(((ps["extras"] + ps["absorbed"]).to_numpy() == nn).sum()),
            "plates": int(len(ps)), "absorbed_total": int(ps["absorbed"].sum()), "extras_total": int(ps["extras"].sum()), "extra_vol_share_max_abs_diff": float(np.nanmax(d_share)) if len(d_share) else 0.0,
            "extra_vol_share_plates_equal_1e6": int((d_share <= 1e-6).sum())}
    a1 = pd.concat([rows_s.loc[rows_s["a1"] == 1, ["scene", "gate_path", "id_pass"]].assign(is_row=1), non_s.loc[non_s["a1"] == 1, ["scene", "gate_path", "id_pass"]].assign(is_row=0)])
    a1_rec = {"rows": int(len(a1)), "plane_path": int((a1["gate_path"] == "plane").sum()), "carve_path": int((a1["gate_path"] == "carve").sum()), "that_are_rows": int(a1["is_row"].sum()),
              "pass": int((a1["id_pass"] == 1).sum()), "plates": sorted(set(a1["scene"]))}
    stops = bool(share > LEFT_OUT_STOP + 0.0)
    return {"root": root, "plates": int(len(plates)), "plates_left_out": int(len(left)), "left_out_share": float(share), "left_out_scenes": sorted(left),
            "left_out": [{"scene": s, "reasons": left[s]} for s in sorted(left)], "stops_above_2_percent": stops, "point1": p1, "point2": p2, "point3": p3, "informational": info, "a1": a1_rec,
            "passed": bool((not stops) and p1["passed"] and p2["passed"] and p3["passed"])}


def stage_identity(out: Path, repo: Path = REPO, allow_dirty: bool = False) -> dict:
    """0.3 with A1 on the joined rows: the reference arm R0 only (no other arm is computed here).  A failed gate is written (passed false) and stops everything after it."""
    require_declaration(repo, DOC, allow_dirty)
    code = require_clean_code(allow_dirty, repo)
    out = Path(out)
    t0 = time.time()
    rows, non = read_rows(out / "rows_chain.csv.gz"), read_rows(out / "rows_chain_nonrow.csv.gz")
    res = {}
    for root in ROOTS:
        it, sc = read_published(repo / SRC[root]["pub"])
        res[root] = identity_root(root, rows[rows["root"] == root], non[non["root"] == root], it, sc)
    rec = {"stage": "identity", "declaration_sha256": DECL_SHA256, "amendment_sha256": AMEND_SHA256, "code": code, "rows_chain_sha256": sha256_file(out / "rows_chain.csv.gz"),
           "rows_chain_nonrow_sha256": sha256_file(out / "rows_chain_nonrow.csv.gz"), "roots": res, "passed": bool(all(r["passed"] for r in res.values())), "left_out_scenes": {r: v["left_out_scenes"] for r, v in res.items()},
           "seconds": round(time.time() - t0, 1)}
    dump(rec, out / "identity2.json")
    return rec


# ------------------------------------------------------------------ the rows of the stages after the gate: HOLD items are dropped at the load
def nonrow_arms(nonrow: pd.DataFrame, arms=ALL_ARMS) -> dict:
    """The arms' volumes of the kept chain items that are no row (A1 applied; R0 only for the identity gate)."""
    if not len(nonrow):
        return {a: np.zeros(0) for a in arms}
    if tuple(arms) == ("R0",):
        vs = nonrow["v_stock"].to_numpy(float)
        if not np.isfinite(vs).all():
            raise ValueError("non-finite v_stock: the arms impute nothing")
        return {"R0": vs}
    got = arm_volumes(nonrow["v_stock"], nonrow["v_carve"], nonrow["v_plane"])
    return {a: got[a] for a in arms}


def prepare_frame(df: pd.DataFrame, unit_fmt: str = "{root}") -> pd.DataFrame:
    """The columns the stage-1 functions read (capture, sensor, true_vol_ml, band, path, unit) and the plate group: a plate with a missed item = a plate where at least one item OF THIS FRAME is missed."""
    d = df.reset_index(drop=True).copy()
    d["capture"] = CAPTURE
    d["sensor"] = d["root"].map(SENSOR)
    d["true_vol_ml"] = d["V_g"].astype(float)
    d["band"] = pd.Categorical(band_of(d["true_vol_ml"].to_numpy()), categories=list(SS.BAND_LABELS), ordered=True)
    d["path"] = d["gate_path"].astype(str)
    mp = set(zip(d.loc[d["found"] != 1, "root"], d.loc[d["found"] != 1, "scene"]))
    d["plate_missed"] = np.where([(r, s) in mp for r, s in zip(d["root"], d["scene"])], "plate with a missed item", "plate without a missed item")
    d["unit"] = d["root"].map(lambda r: unit_fmt.format(root=r))
    return d


class Chain:
    """`fit` = the scored items of the first sealed set (both roots) outside the HOLD families, `val` = the validation items, `nonrow_val` = the validation plates' kept chain items that are no row.  The HOLD
    items, the sealed-set rows of the non-row table and every sealed-set plate total are NOT here unless `keep_hold` was asked for (the `hold` stage): `hold`, `sealed_all`, `nonrow_sealed`."""

    def __init__(self, fit, val, nonrow_val, hold, sealed_all, nonrow_sealed, summary):
        self.fit, self.val, self.nonrow_val, self.hold, self.sealed_all, self.nonrow_sealed, self.summary = fit, val, nonrow_val, hold, sealed_all, nonrow_sealed, summary


def load_chain(out: Path, ident: dict, repo: Path = REPO, keep_hold: bool = False) -> Chain:
    """rows_chain.csv.gz without the plates left out by the identity gate, split into FIT, validation and (only with keep_hold) HOLD right after the load; counts of the HOLD items are kept."""
    out = Path(out)
    rows, non = read_rows(out / "rows_chain.csv.gz"), read_rows(out / "rows_chain_nonrow.csv.gz")
    miss = [c for c in ROWS_COLS if c not in rows.columns] + [c for c in NONROW_COLS if c not in non.columns]
    if miss:
        raise KeyError(f"the rows lack the columns {miss}")
    left = {r: set(ident["left_out_scenes"].get(r, [])) for r in ROOTS}
    keep = np.array([s not in left[r] for r, s in zip(rows["root"], rows["scene"])], bool)
    keep_n = np.array([s not in left[r] for r, s in zip(non["root"], non["scene"])], bool)
    all_rows, all_non = rows, non
    rows, non = rows[keep].reset_index(drop=True), non[keep_n].reset_index(drop=True)
    names = META.hold_list(repo)
    is_hold = rows["family"].astype(str).isin(set(names)).to_numpy()
    if not np.array_equal(is_hold, rows["hold"].astype(int).to_numpy() == 1):
        raise ValueError("the stored hold flag disagrees with the HOLD family list")
    if (is_hold & (rows["root"] == "val").to_numpy()).any():
        raise ValueError("a HOLD family occurs among the validation items")
    sealed = rows["root"].isin(SEALED).to_numpy()
    fit_rows = rows[sealed & ~is_hold]
    if set(fit_rows["family"].astype(str)) & set(names):
        raise ValueError("a HOLD family is among the rows of the decision")
    val_rows = rows[rows["root"] == "val"]
    summary = {"rows_all": int(len(all_rows)), "plates_left_out": {r: int(len(left[r])) for r in ROOTS}, "hold_families": list(names),
               "hold_items": {r: int((is_hold & (rows["root"] == r).to_numpy()).sum()) for r in SEALED},
               "fit_items": {r: int((fit_rows["root"] == r).sum()) for r in SEALED}, "val_items": int(len(val_rows)),
               "fit_plates": {r: int(fit_rows.loc[fit_rows["root"] == r, "scene"].nunique()) for r in SEALED}, "fit_families": int(fit_rows["family"].nunique()),
               "val_plates": int(val_rows["scene"].nunique()), "val_families": int(val_rows["family"].nunique()), "nonrow_val": int((non["root"] == "val").sum())}
    fit = prepare_frame(fit_rows, "FIT_{root}")
    val = prepare_frame(val_rows, "VAL")
    hold = sealed_all = nonrow_sealed = None
    if keep_hold:
        hold = prepare_frame(rows[sealed & is_hold], "HOLD_{root}")
        sealed_all = prepare_frame(rows[sealed], "ALL_{root}")
        nonrow_sealed = non[non["root"].isin(SEALED)].reset_index(drop=True)
    return Chain(fit, val, non[non["root"] == "val"].reset_index(drop=True), hold, sealed_all, nonrow_sealed, summary)


# ------------------------------------------------------------------ per-plate totals over ALL kept chain items, extras
def plate_frame(items: pd.DataFrame, outs: dict, nonrow: pd.DataFrame, nonrow_outs: dict, arms=ALL_ARMS) -> pd.DataFrame:
    """One row per plate of `items` (one root): the sum of the arm's volume over ALL kept chain items (the rows of the found items and the kept items that are no row; a missed item adds 0) against the sum
    of the true volumes of ALL scored items of the plate (a missed item included): <arm>_v, <arm>_ape = 100 |sum V / sum V_g - 1|, <arm>_signed, <arm>_extra_v (the part of the sum that sits in the non-row
    items), the plate's gate path, and the counts of scored, missed and non-row items."""
    scene_i = items["scene"].astype(str).to_numpy()
    scenes = np.array(sorted(set(scene_i)))
    nr_mask = nonrow["scene"].astype(str).isin(set(scenes)).to_numpy() if len(nonrow) else np.zeros(0, bool)
    scene_n = nonrow["scene"].astype(str).to_numpy()[nr_mask] if len(nonrow) else np.zeros(0, str)
    vt = np.concatenate([items["V_g"].to_numpy(float), np.zeros(len(scene_n))])
    sc = np.concatenate([scene_i, scene_n])
    out = pd.DataFrame({"scene": scenes})
    path = items.assign(_s=scene_i).groupby("_s")["gate_path"].agg(["min", "max"]).loc[scenes]
    if (path["min"] != path["max"]).any():
        raise ValueError("a plate has items on both gate paths")
    out["path"] = path["min"].to_numpy()
    out["n_scored"] = pd.Series(scene_i).value_counts().reindex(scenes).to_numpy()
    out["n_missed"] = pd.Series(scene_i[items["found"].to_numpy(float) != 1]).value_counts().reindex(scenes).fillna(0).astype(int).to_numpy()
    out["n_extras"] = pd.Series(scene_n).value_counts().reindex(scenes).fillna(0).astype(int).to_numpy() if len(scene_n) else 0
    for a in arms:
        extra = nonrow_outs[a][nr_mask] if len(nonrow) else np.zeros(0)
        v = np.concatenate([outs[a], extra])
        t = FB.plate_totals(sc, v, vt).set_index("scene").loc[scenes]
        out[f"{a}_v"], out[f"{a}_ape"], out[f"{a}_signed"] = t["v_sum"].to_numpy(), t["ape"].to_numpy(), t["signed"].to_numpy()
        out[f"{a}_extra_v"] = pd.Series(extra, index=scene_n).groupby(level=0).sum().reindex(scenes).fillna(0.0).to_numpy() if len(scene_n) else 0.0
    out["vt_sum"] = t["vt_sum"].to_numpy()
    return out


def plates_table(pf: pd.DataFrame, B: int = B_DEFAULT, arms=ALL_ARMS) -> pd.DataFrame:
    """Per group of plates (all, carve-path plates, plane-path plates) and arm: n plates, median total APE with its scene-cluster interval (the plates are the clusters), median signed total error, mean total
    APE and, for the focus arms, the paired difference of the median total APE to R0 and C2; ONE Draws object serves every arm and group."""
    scenes = pf["scene"].to_numpy()
    draws = SS.Draws(scenes, B, SEED_SCENE)
    idx = draws.index(scenes)
    rows = []
    for gname, m in (("all", np.ones(len(pf), bool)), ("carve plates", (pf["path"] == "carve").to_numpy()), ("plane plates", (pf["path"] == "plane").to_numpy())):
        if not m.any():
            continue
        for a in arms:
            e, s = pf[f"{a}_ape"].to_numpy()[m], pf[f"{a}_signed"].to_numpy()[m]
            ci = SS.median_ci(e, idx[m], draws)
            r = {"group": gname, "arm": a, "n_plates": int(m.sum()), "median_ape": ci["median"], "ape_scn_lo": ci["lo"], "ape_scn_hi": ci["hi"], "median_signed": float(np.median(s)), "mean_ape": float(np.mean(e))}
            for ref in REFS:
                if ref != a and a in FOCUS:
                    d = SS.paired_median_diff(e, pf[f"{ref}_ape"].to_numpy()[m], idx[m], draws)
                    r[f"d_{ref}"], r[f"d_{ref}_scn_lo"], r[f"d_{ref}_scn_hi"] = d["diff"], d["lo"], d["hi"]
            rows.append(r)
    return pd.DataFrame(rows)


def extras_table(pf: pd.DataFrame, arms=ALL_ARMS) -> pd.DataFrame:
    """Per arm: the share of a plate's kept volume that sits in the kept items that are no row (extras: absorbed fragments are 0 in every root, checked by the identity gate), as the mean over plates whose
    kept volume is above 0 and as the pooled share; the counts of plates, scored, missed and non-row items are the same for every arm (the matching is not arm-specific)."""
    n_plates = int(len(pf))
    rows = []
    for a in arms:
        tot = pf[f"{a}_v"].to_numpy(float)
        ex = pf[f"{a}_extra_v"].to_numpy(float)
        pos = tot > 0
        rows.append({"arm": a, "plates": n_plates, "scored_items": int(pf["n_scored"].sum()), "missed_items": int(pf["n_missed"].sum()), "missed_share_pct": 100.0 * float(pf["n_missed"].sum()) / max(int(pf["n_scored"].sum()), 1),
                     "extras": int(pf["n_extras"].sum()), "extras_per_plate": float(pf["n_extras"].mean()), "plates_with_an_extra": int((pf["n_extras"] > 0).sum()),
                     "extra_vol_share_mean_pct": 100.0 * float(np.mean(ex[pos] / tot[pos])) if pos.any() else float("nan"), "plates_with_positive_total": int(pos.sum()),
                     "extra_vol_share_pooled_pct": 100.0 * float(ex.sum() / tot.sum()) if tot.sum() > 0 else float("nan")})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ tables with intervals (found-only signed medians)
def found_signed(df: pd.DataFrame, outs: dict, by) -> dict:
    vt = df["true_vol_ml"].to_numpy(float)
    found = df["found"].to_numpy(float) == 1
    rec = {}
    for key, g in df.groupby(list(by), sort=True, dropna=False, observed=True):
        key = key if isinstance(key, tuple) else (key,)
        ix = g.index.to_numpy()
        ixf = ix[found[ix]]
        for a, o in outs.items():
            s = SP.signed(o[ixf], vt[ixf])
            rec[(key, a)] = (int(len(ixf)), float(np.median(s)) if len(s) else float("nan"), float(np.mean(s)) if len(s) else float("nan"))
    return rec


def chain_interval_table(df: pd.DataFrame, outs: dict, by, B: int = B_DEFAULT, focus=FOCUS, refs=REFS) -> pd.DataFrame:
    """Stage 1's interval table (percentile intervals under scene clusters, seed 20261205, and family clusters, seed 20261204, one Draws object per kind for every arm and group), with the signed median and
    mean taken over the FOUND items only (M6) and the counts n_found and n_missed."""
    df = df.reset_index(drop=True)
    t = FB.interval_table(df, outs, by, B, focus, refs)
    fs = found_signed(df, outs, by)
    nf, ms, mm = [], [], []
    for _, r in t.iterrows():
        key = tuple(r[b] for b in by)
        n, med, mean = fs[(key, r["arm"])]
        nf.append(n)
        ms.append(med)
        mm.append(mean)
    t["n_found"], t["n_missed"] = nf, (t["n"].to_numpy() - np.array(nf))
    t["median_signed"], t["mean_signed"] = ms, mm
    return t


def mask_cost(df: pd.DataFrame, B: int = B_DEFAULT) -> pd.DataFrame:
    """0.7: the cost of the masks.  df = prepared items of ONE root set; the pairs are its FOUND items that have a row in stage 1's file.  Per root, size band (by V_g) and arm: the median APE with the
    chain's masks, the median APE with the true masks (stage 1's volumes, the same arms), their difference, the median of the paired differences, the share of pairs where the chain is worse, and the
    intervals of the difference of the medians under scene and family clusters (the same draws for every arm and band of a root)."""
    d = df[(df["found"] == 1) & (df["in_slim"] == 1)].reset_index(drop=True)
    rows = []
    for root in [r for r in ROOTS if (d["root"] == r).any()]:
        x = d[d["root"] == root].reset_index(drop=True)
        ch = arm_volumes(x["v_stock"], x["v_carve"], x["v_plane"])
        tm = arm_volumes(x["tm_v_stock"], x["tm_v_carve"], x["tm_v_plane"])
        dr = {c: SS.Draws(x[c].astype(str), B, s) for c, s in (("scene", SEED_SCENE), ("family", SEED_FAMILY))}
        ix = {c: dr[c].index(x[c].astype(str)) for c in dr}
        band = x["band"].astype(str).to_numpy()
        for bname in list(SS.BAND_LABELS) + ["all"]:
            m = np.ones(len(x), bool) if bname == "all" else band == bname
            if not m.any():
                continue
            for a in ARMS:
                e_c = SP.ape(ch[a][m], x["true_vol_ml"].to_numpy(float)[m])
                e_t = SP.ape(tm[a][m], x["tm_true_vol_ml"].to_numpy(float)[m])
                r = {"root": root, "band": bname, "arm": a, "n": int(m.sum()), "median_ape_chain": float(np.median(e_c)), "median_ape_true": float(np.median(e_t)),
                     "diff_of_medians": float(np.median(e_c) - np.median(e_t)), "median_of_paired_diffs": float(np.median(e_c - e_t)), "share_chain_worse": float(np.mean(e_c > e_t))}
                for c, tag in (("scene", "scn"), ("family", "fam")):
                    pd_ = SS.paired_median_diff(e_c, e_t, ix[c][m], dr[c])
                    r[f"diff_{tag}_lo"], r[f"diff_{tag}_hi"] = pd_["lo"], pd_["hi"]
                rows.append(r)
    return pd.DataFrame(rows)


def b_numbers(df: pd.DataFrame) -> dict:
    """Expectation (b): per root and arm, the median APE of the chain's masks (missed = 100) over the items that have a stage-1 row, and of the true masks over the same items; the difference."""
    out = {}
    for root in [r for r in ROOTS if (df["root"] == r).any()]:
        x = df[(df["root"] == root) & (df["in_slim"] == 1)].reset_index(drop=True)
        ch = item_arms(x)
        tm = arm_volumes(x["tm_v_stock"], x["tm_v_carve"], x["tm_v_plane"])
        out[root] = {}
        for a in ARMS:
            c = float(np.median(SP.ape(ch[a], x["true_vol_ml"].to_numpy(float))))
            t = float(np.median(SP.ape(tm[a], x["tm_true_vol_ml"].to_numpy(float))))
            out[root][a] = {"n": int(len(x)), "chain": c, "true": t, "diff": c - t}
    return out


# ------------------------------------------------------------------ stage score: FIT and validation only
def core_numbers(fit: pd.DataFrame, val: pd.DataFrame, nonrow_val: pd.DataFrame, B: int = B_DEFAULT, seeds=(SEED_FAMILY, SEED_SCENE)) -> dict:
    """The numbers the rule of 0.6 reads, from the rows of FIT (both roots) and validation: the score block (score = the larger of the two root medians, intervals, paired differences), per root the median
    APE and the signed median of the found items, the median APE at 80 mL and above and below 10 mL, the validation statistics per arm, and the per-plate totals of the validation plates."""
    outs = item_arms(fit)
    sb = FB.score_block(fit, outs, PAIRS, B, seeds)
    vt = fit["true_vol_ml"].to_numpy(float)
    found = fit["found"].to_numpy(float) == 1
    roots = {}
    for root in SEALED:
        m = (fit["root"] == root).to_numpy()
        r = {"sensor": SENSOR[root], "n": int(m.sum()), "n_found": int((m & found).sum()), "n_missed": int((m & ~found).sum()), "plates": int(fit.loc[m, "scene"].nunique()),
             "families": int(fit.loc[m, "family"].nunique())}
        r["median_ape"] = {a: float(np.median(SP.ape(o[m], vt[m]))) for a, o in outs.items()}
        r["median_signed"] = {a: float(np.median(SP.signed(o[m & found], vt[m & found]))) for a, o in outs.items()}
        for name, sel in (("big", vt >= BIG_ML), ("small", vt < SMALL_ML)):
            mm = m & sel
            r[name] = {"n": int(mm.sum()), **{a: (float(np.median(SP.ape(o[mm], vt[mm]))) if mm.any() else float("nan")) for a, o in outs.items()}}
        roots[root] = r
    check = {a: chain_score([roots[r]["median_ape"][a] for r in SEALED]) for a in outs}
    if any(abs(check[a] - sb["score"][a]) > 1e-12 for a in outs):
        raise ValueError("the score of the score block differs from the larger of the two root medians")
    vo = item_arms(val)
    val_found = val["found"].to_numpy(float) == 1
    vtv = val["true_vol_ml"].to_numpy(float)
    stats = {a: stats_row(vo[a], vtv, val_found) for a in vo}
    pf = plate_frame(val, vo, nonrow_val, nonrow_arms(nonrow_val))
    plate = {a: {"median_ape": float(np.median(pf[f"{a}_ape"])), "median_signed": float(np.median(pf[f"{a}_signed"])), "mean_ape": float(np.mean(pf[f"{a}_ape"]))} for a in vo}
    wo = val[val["scene"] != A1_PLATE].reset_index(drop=True)
    wo_non = nonrow_val[nonrow_val["scene"] != A1_PLATE].reset_index(drop=True)
    wo_o = item_arms(wo)
    wo_pf = plate_frame(wo, wo_o, wo_non, nonrow_arms(wo_non))
    without = {"scene": A1_PLATE, "in_validation": bool((val["scene"] == A1_PLATE).any()), "n_items": int(len(wo)), "plates": int(len(wo_pf)),
               "stats": {a: stats_row(wo_o[a], wo["true_vol_ml"].to_numpy(float), wo["found"].to_numpy(float) == 1) for a in wo_o},
               "plate_median_ape": {a: float(np.median(wo_pf[f"{a}_ape"])) for a in wo_o}}
    return {"score": sb, "roots": roots, "val": {"n": int(len(val)), "plates": int(len(pf)), "stats": stats, "plate": plate, "without_a1_plate": without},
            "b": b_numbers(pd.concat([fit, val], ignore_index=True))}


def stage_score(chain: Chain, out: Path, B: int, allow_dirty: bool = False, repo: Path = REPO, tables: bool = True) -> dict:
    """FIT and validation only: core numbers, the cells and strata tables with intervals, the validation plate totals and extras, the cost of the masks.  No HOLD item and no sealed-set plate total or extras."""
    require_declaration(repo, DOC, allow_dirty)
    ident = require_identity(out, repo, allow_dirty)
    code = require_clean_code(allow_dirty, repo)
    out = Path(out)
    if (out / "hold2.json").exists():
        _fail("the HOLD stage has run: the scoring record is final")
    t0 = time.time()
    fit, val = chain.fit, chain.val
    core = core_numbers(fit, val, chain.nonrow_val, B)
    rec = {"stage": "score", "B": int(B), "code": code, "identity_code": ident["code"], "identity_sha256": sha256_file(out / "identity2.json"), "rows_chain_sha256": sha256_file(out / "rows_chain.csv.gz"),
           "rows_chain_nonrow_sha256": sha256_file(out / "rows_chain_nonrow.csv.gz"), "counts": chain.summary, **core}
    dump(rec, out / "score2.json")
    if not tables:
        return rec
    units = [(f"FIT_{r}", fit[fit["root"] == r].reset_index(drop=True)) for r in SEALED] + [("VAL", val)]
    parts = {"cells": [], "band": [], "path": [], "missed": []}
    for name, d in units:
        o = item_arms(d)
        parts["cells"].append(chain_interval_table(d, o, ["unit"], B))
        parts["band"].append(chain_interval_table(d, o, ["unit", "band"], B))
        parts["path"].append(chain_interval_table(d, o, ["unit", "path"], B))
        parts["missed"].append(chain_interval_table(d, o, ["unit", "plate_missed"], B))
    for k, v in parts.items():
        pd.concat(v, ignore_index=True).to_csv(out / ("cells2.csv" if k == "cells" else f"strata2_{k}.csv"), index=False)
    vo = item_arms(val)
    pf = plate_frame(val, vo, chain.nonrow_val, nonrow_arms(chain.nonrow_val))
    plates_table(pf, B).to_csv(out / "plates2_val.csv", index=False)
    extras_table(pf).to_csv(out / "extras2_val.csv", index=False)
    mask_cost(pd.concat([fit, val], ignore_index=True), B).to_csv(out / "cost2.csv", index=False)
    rec["seconds"] = round(time.time() - t0, 1)
    dump(rec, out / "score2.json")
    return rec


# ------------------------------------------------------------------ the 100-seed read-outs
def seed_readout(fit: pd.DataFrame, outs: dict, cluster: str, seeds=SEEDS_100, B: int = B_DEFAULT, arms=RULE_ARMS, ref: str = "R0") -> pd.DataFrame:
    """The interval of score(arm) - score(ref) under `cluster` clusters at every seed of `seeds`, for every arm of `arms`: the point value, the interval and whether it excludes 0.  One Draws object per seed
    serves every arm and both tables (paired)."""
    pols = [ref, *arms]
    sub = {p: outs[p] for p in pols}
    rows = []
    for s in seeds:
        draws = SS.Draws(fit[cluster].astype(str), B, s)
        tb = SS.TableBoot(fit, sub, draws, cluster, SCORE_TABLES, policies=pols)
        for a in arms:
            d = tb.score_diff(a, ref)
            rows.append({"seed": int(s), "cluster": cluster, "arm": a, "diff": d["diff"], "lo": d["lo"], "hi": d["hi"]})
    df = pd.DataFrame(rows)
    df["upper_below_0"] = df["hi"] < 0
    df["lower_above_0"] = df["lo"] > 0
    df["excludes_0"] = df["upper_below_0"] | df["lower_above_0"]
    return df


def seed_counts(df: pd.DataFrame, arm: str) -> dict:
    return FB.seed_counts(df[df["arm"] == arm])


def stage_seeds(chain: Chain, out: Path, cluster: str, B: int, allow_dirty: bool = False, repo: Path = REPO) -> pd.DataFrame:
    require_declaration(repo, DOC, allow_dirty)
    require_identity(out, repo, allow_dirty)
    require_clean_code(allow_dirty, repo)
    fit = chain.fit
    df = seed_readout(fit, item_arms(fit), cluster, SEEDS_100, B)
    df.to_csv(Path(out) / f"seeds2_{cluster}.csv", index=False)
    return df


# ------------------------------------------------------------------ the rule of 0.6, applied mechanically
def evaluate_rule(inp: dict, arm: str) -> dict:
    """The five conditions of 0.6 on plain numbers, for the arm X = `arm`.
    inp: cond1 {diff, lo, hi} (score(X) - score(R0), family clusters), val {X, R0} (median APE on the validation items), big {root: {X, R0}} (median APE of the FIT items of 80 mL and above), bias {root:
    {X, R0}} (signed medians of the found FIT items), val_plate {X, R0} (median per-plate total APE on the validation plates).  A comparison at a limit is inclusive with the tolerance of 1e-9; the interval
    condition is strict (upper end below 0).  `margin` = the distance of the number from its limit in the passing direction, in points."""
    c1 = dict(inp["cond1"])
    c1["pass"] = bool(c1["hi"] < 0)
    c1["margin"] = -c1["hi"]

    def diff_cond(x, r):
        d = {"x": x, "r0": r, "diff": x - r, "limit": COND_PP}
        d["pass"] = bool(d["diff"] <= COND_PP + TOL)
        d["margin"] = COND_PP - d["diff"]
        return d

    c2 = diff_cond(inp["val"][arm], inp["val"]["R0"])
    c3 = {r: diff_cond(inp["big"][r][arm], inp["big"][r]["R0"]) for r in SEALED}
    c3["pass"] = all(c3[r]["pass"] for r in SEALED)
    c3["margin"] = min(c3[r]["margin"] for r in SEALED)
    c4 = {}
    for r in SEALED:
        x, z = inp["bias"][r][arm], inp["bias"][r]["R0"]
        c4[r] = {"signed_x": x, "signed_r0": z, "abs_x": abs(x), "abs_r0": abs(z), "pass": bool(abs(x) <= abs(z) + TOL), "margin": abs(z) - abs(x)}
    c4["pass"] = all(c4[r]["pass"] for r in SEALED)
    c4["margin"] = min(c4[r]["margin"] for r in SEALED)
    c5 = diff_cond(inp["val_plate"][arm], inp["val_plate"]["R0"])
    conds = {1: c1, 2: c2, 3: c3, 4: c4, 5: c5}
    failing = [k for k, v in conds.items() if not v["pass"]]
    holds = not failing
    if holds:
        sentence = f"{arm} holds with the chain's masks."
        consequence = "By 0.6 the rule does not rank the arms; the primary arm is decided by the planner with the owner from the tables of stages 1 to 3 and this stage."
    else:
        sentence = f"{arm} does not hold with the chain's masks; failing: " + ", ".join(f"condition {k}" for k in failing) + "."
        consequence = f"By 0.6 an arm that does not hold here is not named primary for the chain's masks: {arm} is not."
    return {"arm": arm, "cond1": c1, "cond2": c2, "cond3": c3, "cond4": c4, "cond5": c5, "holds": holds, "failing": failing, "sentence": sentence, "consequence": consequence}


def rule_inputs(core: dict, arm: str) -> dict:
    """The numbers of score2.json that the rule reads for one arm."""
    d = core["score"]["diff"]["family"][f"{arm}-R0"]
    return {"cond1": {"diff": d["diff"], "lo": d["lo"], "hi": d["hi"]},
            "val": {a: core["val"]["stats"][a]["median_ape"] for a in (arm, "R0")},
            "big": {r: {a: core["roots"][r]["big"][a] for a in (arm, "R0")} for r in SEALED},
            "bias": {r: {a: core["roots"][r]["median_signed"][a] for a in (arm, "R0")} for r in SEALED},
            "val_plate": {a: core["val"]["plate"][a]["median_ape"] for a in (arm, "R0")}}


def conditions_text(failing) -> str:
    return "none" if not failing else ("condition " if len(failing) == 1 else "conditions ") + ", ".join(str(k) for k in failing)


def in_range(x: float, lo: float, hi: float) -> bool:
    return bool(lo - TOL <= x <= hi + TOL)


def expectations(ident: dict, core: dict, rules: dict, texts: dict) -> list:
    """The expectations (a) to (e) of 0.8 against what came out, read mechanically (the readings are fixed in the document before any number); `texts` = the declared sentences."""
    out = []
    sh = {r: ident["roots"][r] for r in ROOTS}
    held = bool(ident["passed"] and all(v["left_out_share"] <= LEFT_OUT_EXPECT + TOL for v in sh.values()))
    out.append({"id": "a", "declared": texts.get("a", ""), "came_out": f"identity gate {'passed' if ident['passed'] else 'failed'}; plates left out: " + ", ".join(f"{r} {v['plates_left_out']} of {v['plates']}" for r, v in sh.items()),
                "held": held})
    parts, ok = [], True
    for r in ROOTS:
        for a in ARMS:
            d = core["b"][r][a]["diff"]
            good = in_range(d, *EXP_B_V3B) if r == "v3b_nom" else bool(abs(d) <= EXP_B_NEAR + TOL)
            ok = ok and good
        parts.append(f"{r}: " + ", ".join(f"{a} {core['b'][r][a]['diff']:+.2f}" for a in ARMS))
    out.append({"id": "b", "declared": texts.get("b", ""), "came_out": "chain minus true masks, median APE (points): " + "; ".join(parts), "held": ok})
    fam = core["score"]["diff"]["family"]
    parts, ok = [], True
    for a in RULE_ARMS:
        d = fam[f"{a}-R0"]
        excl = bool(d["hi"] < 0 or d["lo"] > 0)
        good = in_range(d["diff"], *EXP_C[a]) and excl
        ok = ok and good
        parts.append(f"score({a}) minus score(R0) {d['diff']:+.2f} [{d['lo']:+.2f}, {d['hi']:+.2f}], the interval {'excludes' if excl else 'does not exclude'} 0")
    out.append({"id": "c", "declared": texts.get("c", ""), "came_out": "; ".join(parts) + " (family clusters)", "held": ok})
    r1, r2 = rules["C1"], rules["C2"]
    d1 = bool((not r1["cond4"]["v3b_nom"]["pass"]) and r1["cond1"]["pass"] and r1["cond2"]["pass"] and r1["cond3"]["pass"] and r1["cond5"]["pass"])
    d2 = bool(r2["holds"])
    m2 = r2["cond2"]["margin"]
    others = [r2["cond1"]["margin"], r2["cond3"]["margin"], r2["cond4"]["margin"], r2["cond5"]["margin"]]
    d3 = bool(m2 < min(others) and m2 < r1["cond2"]["margin"])
    out.append({"id": "d", "declared": texts.get("d", ""), "came_out": (f"C1: condition 4 under lidar_v3b {'fails' if not r1['cond4']['v3b_nom']['pass'] else 'passes'}; conditions 1, 2, 3, 5 "
                                                                       f"{'pass' if all(r1[k]['pass'] for k in ('cond1', 'cond2', 'cond3', 'cond5')) else 'do not all pass'} (failing: {conditions_text(r1['failing'])}). "
                                                                       f"C2: failing {conditions_text(r2['failing'])}. Margins of C2 (points): condition 1 {r2['cond1']['margin']:.2f}, 2 {m2:.2f}, 3 {r2['cond3']['margin']:.2f}, "
                                                                       f"4 {r2['cond4']['margin']:.2f}, 5 {r2['cond5']['margin']:.2f}; margin of C1 on condition 2 {r1['cond2']['margin']:.2f}"),
                "held": bool(d1 and d2 and d3), "parts": {"c1_fails_cond4_v3b_and_passes_1_2_3_5": d1, "c2_passes_all": d2, "c2_validation_margin_is_the_thinnest": d3}})
    s = core["score"]["score"]
    fit_gain = s["C1"] - s["C2"]
    val_loss = core["val"]["stats"]["C2"]["median_ape"] - core["val"]["stats"]["C1"]["median_ape"]
    out.append({"id": "e", "declared": texts.get("e", ""), "came_out": f"score(C1) minus score(C2) {fit_gain:+.2f} (C2 better by that many points on the FIT items); median APE on the validation plates C2 minus C1 {val_loss:+.2f}",
                "held": bool(in_range(fit_gain, *EXP_E_FIT) and in_range(val_loss, *EXP_E_VAL))})
    return out


def declared_expectations(doc_text: str) -> dict:
    """The sentences (a) to (e) of 0.8, taken from the declaration part of the document."""
    sec = doc_text[:DECL_BYTES]
    return {m.group(1): m.group(2).strip() for m in re.finditer(r"^\(([a-e])\) (.*)$", sec, re.M)}


def stage_decide(out: Path, doc: Path = DOC, allow_dirty: bool = False, repo: Path = REPO) -> dict:
    """The rule of 0.6 applied mechanically to C1 and to C2, the 100-seed read-outs and the expectations of 0.8 -> decision2.json."""
    require_declaration(repo, doc, allow_dirty)
    ident = require_identity(out, repo, allow_dirty)
    code = require_clean_code(allow_dirty, repo)
    out = Path(out)
    if (out / "hold2.json").exists():
        _fail("the HOLD stage has run: the decision record is final")
    core = load_json(out / "score2.json")
    if int(core["B"]) != B_DEFAULT or core["score"]["seeds"] != {"family": SEED_FAMILY, "scene": SEED_SCENE}:
        _fail("score2.json was not made with B = 10000 and the declared seeds")
    if core["identity_sha256"] != sha256_file(out / "identity2.json") or core["rows_chain_sha256"] != sha256_file(out / "rows_chain.csv.gz"):
        _fail("score2.json was made from other rows or another identity record than the files present")
    counts = {}
    for cl in ("family", "scene"):
        sd = pd.read_csv(out / f"seeds2_{cl}.csv")
        for a in RULE_ARMS:
            if sd[sd["arm"] == a]["seed"].tolist() != list(SEEDS_100):
                _fail(f"seeds2_{cl}.csv does not hold exactly the seeds 20270001 to 20270100 for {a}")
        counts[cl] = {a: seed_counts(sd, a) for a in RULE_ARMS}
    rules = {a: evaluate_rule(rule_inputs(core, a), a) for a in RULE_ARMS}
    exps = expectations(ident, core, rules, declared_expectations(Path(doc).read_text()))
    dec = {"stage": "decide", "declaration_sha256": DECL_SHA256, "amendment_sha256": AMEND_SHA256, "B": int(core["B"]), "code": code, "score_code": core["code"], "identity_code": ident["code"],
           "rules": rules, "seeds_100": counts, "expectations": exps, "no_layer_arm": "stage 3 (docs/FULL_PLATES.md section 10) named no layer arm, so there is no L* to score",
           "inputs_sha256": {f: sha256_file(out / f) for f in ("score2.json", "identity2.json", "rows_chain.csv.gz", "rows_chain_nonrow.csv.gz", "SOURCES.json", "cells2.csv", "strata2_band.csv", "strata2_path.csv",
                                                                "strata2_missed.csv", "plates2_val.csv", "extras2_val.csv", "cost2.csv", "seeds2_family.csv", "seeds2_scene.csv")}}
    dump(dec, out / "decision2.json")
    return dec


# ------------------------------------------------------------------ stage hold (once, after the decision record is committed)
HOLD_LABEL = "families not used for the decision; fourth use of these rows"
DECISION_FILES = ("decision2.json", "score2.json", "identity2.json", "rows_chain.csv.gz", "rows_chain_nonrow.csv.gz", "SOURCES.json", "cells2.csv", "strata2_band.csv", "strata2_path.csv",
                  "strata2_missed.csv", "plates2_val.csv", "extras2_val.csv", "cost2.csv", "seeds2_family.csv", "seeds2_scene.csv", "TABLES_CHAIN.md")
RESULT_BLOCK = "rule_outcome"


def hold_preconditions(out: Path, repo: Path = REPO, doc: Path = DOC, allow_dirty: bool = False) -> None:
    """The HOLD items (and every plate total and extras count of the first sealed set) are computed once, after the decision record is committed: refuse when the output exists, when a file of the
    decision record or the document is not committed unchanged, or when the committed document has no result block."""
    out = Path(out)
    if (out / "hold2.json").exists() or list(out.glob("hold2_*.csv")):
        _fail("the HOLD stage has run (its output exists): it runs once")
    need = [out / f for f in DECISION_FILES] + [Path(doc)]
    require_files(need, repo, allow_dirty, "the files of the decision record")
    if f"<!-- block: {RESULT_BLOCK} -->" not in Path(doc).read_text():
        _fail("the document has no result block (the decision record is part of the document)")
    if "rules" not in load_json(out / "decision2.json"):
        _fail("decision2.json holds no verdict")


def stage_hold(chain: Chain, out: Path, B: int, allow_dirty: bool = False, repo: Path = REPO, doc: Path = DOC) -> dict:
    """The HOLD items (R0, CV, C2, C1 and the read-outs; no L*: stage 3 named none), the per-plate totals of the first sealed set over ALL items of a plate (HOLD items enter), the extras and the missed
    items of the sealed plates, and the cost of the masks on the HOLD items; once, labelled 'families not used for the decision; fourth use of these rows'."""
    require_declaration(repo, doc, allow_dirty)
    require_identity(out, repo, allow_dirty)
    code = require_clean_code(allow_dirty, repo)
    out = Path(out)
    hold_preconditions(out, repo, doc, allow_dirty)
    if chain.hold is None or chain.sealed_all is None or chain.nonrow_sealed is None:
        _fail("the HOLD rows were not loaded")
    hold = chain.hold
    names = set(META.hold_list(repo))
    if len(hold) == 0 or not set(hold["family"].astype(str)) <= names:
        raise ValueError("the HOLD rows are not the items of the HOLD families")
    t0 = time.time()
    cells, band, path = [], [], []
    for r in SEALED:
        d = hold[hold["root"] == r].reset_index(drop=True)
        o = item_arms(d)
        cells.append(chain_interval_table(d, o, ["unit"], B))
        band.append(chain_interval_table(d, o, ["unit", "band"], B))
        path.append(chain_interval_table(d, o, ["unit", "path"], B))
    outs = item_arms(hold)
    sb = FB.score_block(hold, outs, PAIRS, B)
    plates, extras, totals = [], [], []
    for r in SEALED:
        items = chain.sealed_all[chain.sealed_all["root"] == r].reset_index(drop=True)
        non = chain.nonrow_sealed[chain.nonrow_sealed["root"] == r].reset_index(drop=True)
        pf = plate_frame(items, item_arms(items), non, nonrow_arms(non))
        t = plates_table(pf, B)
        t.insert(0, "unit", r)
        plates.append(t)
        e = extras_table(pf)
        e.insert(0, "unit", r)
        extras.append(e)
        pf.insert(0, "root", r)
        totals.append(pf)
    cost = mask_cost(hold, B)
    pd.concat(cells, ignore_index=True).to_csv(out / "hold2_cells.csv", index=False)
    pd.concat(band, ignore_index=True).to_csv(out / "hold2_band.csv", index=False)
    pd.concat(path, ignore_index=True).to_csv(out / "hold2_path.csv", index=False)
    pd.concat(plates, ignore_index=True).to_csv(out / "hold2_plates.csv", index=False)
    pd.concat(extras, ignore_index=True).to_csv(out / "hold2_extras.csv", index=False)
    pd.concat(totals, ignore_index=True).to_csv(out / "hold2_plate_totals.csv", index=False)
    cost.to_csv(out / "hold2_cost.csv", index=False)
    found = hold["found"].to_numpy(float) == 1
    rec = {"stage": "hold", "label": HOLD_LABEL, "B": int(B), "code": code, "no_layer_arm": "no L*: stage 3 named none", "n_hold_items": {r: int((hold["root"] == r).sum()) for r in SEALED},
           "n_hold_found": {r: int(((hold["root"] == r).to_numpy() & found).sum()) for r in SEALED}, "hold_families": sorted(set(hold["family"].astype(str))), "score": sb,
           "roots": {r: {"median_ape": {a: float(np.median(SP.ape(outs[a][(hold["root"] == r).to_numpy()], hold["true_vol_ml"].to_numpy(float)[(hold["root"] == r).to_numpy()]))) for a in outs},
                         "median_signed": {a: float(np.median(SP.signed(outs[a][(hold["root"] == r).to_numpy() & found], hold["true_vol_ml"].to_numpy(float)[(hold["root"] == r).to_numpy() & found]))) for a in outs}}
                     for r in SEALED},
           "sealed_plates": {r: int(chain.sealed_all.loc[chain.sealed_all["root"] == r, "scene"].nunique()) for r in SEALED}, "seconds": round(time.time() - t0, 1)}
    dump(rec, out / "hold2.json")
    return rec


# ------------------------------------------------------------------ rendering: every number of the document is in a generated block
block, parse_blocks, paste_blocks, md, _ci, BLOCK_RE = FB.block, FB.parse_blocks, FB.paste_blocks, FB.md, FB._ci, FB.BLOCK_RE
SHOWN = ("R0", "CV", "C2", "C1", "BL25", "BL50")


def tables_md(blocks: dict) -> str:
    head = "# Generated tables of docs/FULL_PLATES_CHAIN.md (eval.fullplates_chain; every number of the stage's own sections is in one of these blocks)\n"
    return head + "\n" + "\n".join(blocks.values())


def yes(b) -> str:
    return "pass" if b else "fail"


def render_rows(src: dict, ident: dict, counts: dict) -> str:
    f = src["facts"]
    t = pd.DataFrame([{"root": r, "scored items (published)": f[r]["scored_items"], "found": f[r]["found"], "missed": f[r]["missed"], "plates": f[r]["plates"], "plates left out": ident["roots"][r]["plates_left_out"],
                       "kept chain items": f[r]["chain_rows"], "that are rows": f[r]["chain_rows_that_are_rows"], "that are no row (extras)": f[r]["nonrow_chain_rows"],
                       "A1 rows": len(f[r]["a1_rows"]), "carve unavailable": f[r]["carve_unavailable_rows"]} for r in ROOTS])
    fit = pd.DataFrame([{"root": r, "FIT items": counts["fit_items"][r], "HOLD items (counted, not scored in the decision)": counts["hold_items"][r], "FIT plates": counts["fit_plates"][r]} for r in SEALED])
    lines = [md(t, 0), "", md(fit, 0), "",
             f"Validation: {counts['val_items']} items on {counts['val_plates']} plates in {counts['val_families']} family units (no HOLD family occurs there). FIT items of the first sealed set: "
             f"{counts['fit_items']['main']} under iphone_v2 and {counts['fit_items']['v3b_nom']} under lidar_v3b nominal, in {counts['fit_families']} family units.",
             "HOLD families: " + ", ".join(src["hold_families"]) + "."]
    for r in ROOTS:
        w = f[r]["items_without_a_stage1_row"]
        if w:
            lines.append(f"Scored items of {r} without a row in stage 1's file ({len(w)}), family unit and HOLD flag derived with eval.szp_meta.join_meta: "
                         + "; ".join(f"{x['scene']} item {x['gid']} ({x['true_name']}): unit {x['family']}, HOLD {x['hold']}" for x in w) + ".")
    return block("rows", "\n".join(lines))


def render_identity(ident: dict, src: dict) -> str:
    rows_ = []
    for r in ROOTS:
        v = ident["roots"][r]
        rows_.append({"root": r, "plates": v["plates"], "left out": v["plates_left_out"], "share left out": f"{v['left_out_share']:.4f}",
                      "point 1: found items": v["point1"]["found_items"], "chain row passes": v["point1"]["chain_row_passes"], "v_stock = V_hat": v["point1"]["v_stock_equals_v_hat"],
                      "point 1 max relative difference": f"{v['point1']['max_rel_diff']:.2e}", "point 3: plates equal": f"{v['point3']['n_equal']} of {v['point3']['plates']}",
                      "point 3 max relative difference": f"{v['point3']['max_rel_diff']:.2e}", "root passes": v["passed"]})
    p2 = []
    for r in ROOTS:
        v = ident["roots"][r]["point2"]
        for k in ("median_ape", "median_signed", "plate_total_median", "missed_pct", "share_le_10_pct", "p90_ape"):
            pr = [x for x in v["printed"] if x["statistic"] == k]
            p2.append({"root": r, "statistic": STAT_LABEL[k], "joined rows": v["joined"][k], "published rows": v["published"][k], "equal to 1e-9": v["equal_1e9"].get(k, ""),
                       "printed": (f"{pr[0]['printed']:.{pr[0]['decimals']}f}" if pr else ""), "equals the printed number": (pr[0]["equal"] if pr else ""),
                       "required": (pr[0]["required"] if pr else "")})
    a1 = pd.DataFrame([{"root": r, "A1 rows": ident["roots"][r]["a1"]["rows"], "plane-path plate": ident["roots"][r]["a1"]["plane_path"], "carve-path plate": ident["roots"][r]["a1"]["carve_path"],
                        "that are rows": ident["roots"][r]["a1"]["that_are_rows"], "pass": ident["roots"][r]["a1"]["pass"], "plates": ", ".join(ident["roots"][r]["a1"]["plates"])} for r in ROOTS])
    inf = pd.DataFrame([{"root": r, "plates": v["informational"]["plates"], "published n_items = kept chain rows": v["informational"]["published_n_items_equals_kept_chain_rows"],
                         "published extras + absorbed = non-row items": v["informational"]["published_extras_plus_absorbed_equals_non_row_items"], "absorbed fragments": v["informational"]["absorbed_total"],
                         "extras": v["informational"]["extras_total"], "extras volume share equal to 1e-6 (plates)": v["informational"]["extra_vol_share_plates_equal_1e6"],
                         "largest difference of the extras volume share": f"{v['informational']['extra_vol_share_max_abs_diff']:.2e}"} for r, v in ident["roots"].items()])
    lines = ["**Identity gate of 0.3 with A1 (the reference arm R0 only)**", "", md(pd.DataFrame(rows_), 4), "",
             "**Point 2: statistics of R0 from the joined rows against the published rows (the plates that stay) and the printed numbers**", "", md(pd.DataFrame(p2), 4), "",
             "**Rows of amendment A1 (empty plane volume, envelope not above 0)**", "", md(a1, 0), "",
             "**Counts that the published plate rows give (read-out, not part of the gate)**", "", md(inf, 0), "",
             "Plates left out: " + ("; ".join(f"{r} {[x['scene'] for x in v['left_out']] or 'none'}" for r, v in ident["roots"].items())) + ".",
             f"Identity gate passed: {'yes' if ident['passed'] else 'no'}."]
    return block("identity", "\n".join(lines))


def render_a1_rows(src: dict) -> str:
    rows_ = []
    for r in ROOTS:
        for x in src["facts"][r]["a1_rows"]:
            rows_.append({"root": r, "scene": x["scene"], "chain item": x["chain_item_id"], "gate path": x["gate_path"], "is the row of a scored item": x["is_row"], "v_stock": x["v_stock"], "v_env": x["v_env"],
                          "passes the identity gate": x["id_pass"]})
    return block("a1_rows", "**Chain items of amendment A1 (V_plane := v_env)**\n\n" + md(pd.DataFrame(rows_), 4))


def render_rule(dec: dict, arm: str) -> str:
    r = dec["rules"][arm]
    c1, c2, c3, c4, c5 = r["cond1"], r["cond2"], r["cond3"], r["cond4"], r["cond5"]
    lab = {"main": "iphone_v2", "v3b_nom": "lidar_v3b nominal"}
    rows_ = [{"condition": f"1: score({arm}) - score(R0), family clusters, upper end below 0", "numbers": _ci(c1["diff"], c1["lo"], c1["hi"], 3, True), "margin": c1["margin"], "verdict": yes(c1["pass"])},
             {"condition": f"2: validation plates, median APE of {arm} minus R0, at most {COND_PP:.1f}", "numbers": f"{c2['diff']:+.3f} ({arm} {c2['x']:.3f}, R0 {c2['r0']:.3f})", "margin": c2["margin"], "verdict": yes(c2["pass"])}]
    for rt in SEALED:
        rows_.append({"condition": f"3: items of {BIG_ML:g} mL and above, FIT, median APE {arm} minus R0, at most {COND_PP:.1f}, {lab[rt]}", "numbers": f"{c3[rt]['diff']:+.3f} ({arm} {c3[rt]['x']:.3f}, R0 {c3[rt]['r0']:.3f})",
                      "margin": c3[rt]["margin"], "verdict": yes(c3[rt]["pass"])})
    rows_.append({"condition": "3: both sensor models", "numbers": "", "margin": c3["margin"], "verdict": yes(c3["pass"])})
    for rt in SEALED:
        rows_.append({"condition": f"4: absolute signed median of {arm} not larger than that of R0, found FIT items, {lab[rt]}", "numbers": f"{c4[rt]['abs_x']:.3f} against {c4[rt]['abs_r0']:.3f}", "margin": c4[rt]["margin"],
                      "verdict": yes(c4[rt]["pass"])})
    rows_.append({"condition": "4: both sensor models", "numbers": "", "margin": c4["margin"], "verdict": yes(c4["pass"])})
    rows_.append({"condition": f"5: validation plates, median per-plate total APE of {arm} minus R0, at most {COND_PP:.1f}", "numbers": f"{c5['diff']:+.3f} ({arm} {c5['x']:.3f}, R0 {c5['r0']:.3f})",
                  "margin": c5["margin"], "verdict": yes(c5["pass"])})
    sf, ss = dec["seeds_100"]["family"][arm], dec["seeds_100"]["scene"][arm]
    lines = [f"**{arm}: the five conditions of 0.6 applied mechanically (margin = distance from the limit in the passing direction, points)**", "", md(pd.DataFrame(rows_), 3), "",
             f"Condition 1 at the {sf['n_seeds']} other seeds ({SEEDS_100[0]} to {SEEDS_100[-1]}), family clusters: the upper end is below 0 at {sf['upper_below_0']} of {sf['n_seeds']}; the interval excludes 0 at {sf['excludes_0']} of {sf['n_seeds']} "
             f"(upper ends between {sf['hi_min']:+.2f} and {sf['hi_max']:+.2f}).",
             f"Same, scene clusters (read-out, decides nothing): upper end below 0 at {ss['upper_below_0']} of {ss['n_seeds']}; excludes 0 at {ss['excludes_0']} of {ss['n_seeds']}.", "",
             f"Failing conditions: {', '.join(str(k) for k in r['failing']) if r['failing'] else 'none'}.", "", f"Result of the rule: {r['sentence']}"]
    return block(f"rule_{arm}", "\n".join(lines))


def render_outcome(dec: dict) -> str:
    lines = [f"**What the rule of 0.6 returned (applied mechanically to each arm; it does not rank the arms)**", ""]
    for a in RULE_ARMS:
        r = dec["rules"][a]
        lines += [f"- {r['sentence']}", f"  {r['consequence']}"]
    lines += ["", f"Layer arm: {dec['no_layer_arm']}.", f"Limit of every report of C1 and C2: {LIMIT_SENTENCE}"]
    return block(RESULT_BLOCK, "\n".join(lines))


def render_score(core: dict) -> str:
    sc = core["score"]
    rows_ = []
    for a in SHOWN:
        r = {"arm": a, "iphone_v2 (main)": sc["table_medians"][a]["T2/ip"], "lidar_v3b nominal (v3b_nom)": sc["table_medians"][a]["T2/v3b"], "score": sc["score"][a]}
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
    n = pd.DataFrame([{"root": r, "FIT items": v["n"], "found": v["n_found"], "missed": v["n_missed"], "plates": v["plates"], "family units": v["families"]} for r, v in core["roots"].items()])
    return block("score", "\n".join([f"**Score = the larger of the median APEs of the FIT items under iphone_v2 (root main) and under lidar_v3b nominal (root v3b_nom); 95 % intervals, B = {sc['B']}**", "",
                                      md(n, 0), "", md(pd.DataFrame(rows_), 2), "", "**Paired differences of the score (points; negative = the first arm is better)**", "", md(pd.DataFrame(pairs), 2)]))


def render_big_bias(core: dict) -> str:
    big = pd.DataFrame([{"root": r, "n": v["big"]["n"], **{a: v["big"][a] for a in SHOWN}} for r, v in core["roots"].items()])
    small = pd.DataFrame([{"root": r, "n": v["small"]["n"], **{a: v["small"][a] for a in SHOWN}} for r, v in core["roots"].items()])
    med = pd.DataFrame([{"root": r, "n": v["n"], **{a: v["median_ape"][a] for a in SHOWN}} for r, v in core["roots"].items()])
    sg = pd.DataFrame([{"root": r, "n found": v["n_found"], **{a: v["median_signed"][a] for a in SHOWN}} for r, v in core["roots"].items()])
    return block("big_bias", "\n".join([f"**FIT items, median strict APE (percent; a missed item counts 100)**", "", md(med, 2), "",
                                         f"**FIT items of {BIG_ML:g} mL and above, median APE (percent)**", "", md(big, 2), "", f"**FIT items below {SMALL_ML:g} mL, median APE (percent)**", "", md(small, 2), "",
                                         "**FIT items, signed median of the found items (percent)**", "", md(sg, 2)]))


def render_val(core: dict) -> str:
    v = core["val"]
    t = pd.DataFrame([{"arm": a, "n": v["stats"][a]["n"], "median APE": v["stats"][a]["median_ape"], "signed median": v["stats"][a]["median_signed"], "mean APE": v["stats"][a]["mean_ape"],
                       "p90 APE": v["stats"][a]["p90_ape"], "share APE up to 10 %": v["stats"][a]["share_ape_le_10"], "median per-plate total APE": v["plate"][a]["median_ape"],
                       "median per-plate signed total": v["plate"][a]["median_signed"]} for a in SHOWN])
    w = v["without_a1_plate"]
    t2 = pd.DataFrame([{"arm": a, "n": w["stats"][a]["n"], "median APE": w["stats"][a]["median_ape"], "signed median": w["stats"][a]["median_signed"], "median per-plate total APE": w["plate_median_ape"][a]}
                       for a in SHOWN])
    return block("val", "\n".join([f"**Validation plates ({v['plates']} plates, {v['n']} items; iphone_v2, T2, the chain's masks)**", "", md(t, 3), "",
                                   f"**The same with plate {w['scene']} left out (read-out of amendment A1; {w['plates']} plates, {w['n_items']} items)**", "", md(t2, 3)]))


def wide_stats(stats: pd.DataFrame, idx_cols, value: str) -> pd.DataFrame:
    return FB.wide(stats, idx_cols, value, [a for a in SHOWN if a in set(stats["arm"])])


def diff_table(stats: pd.DataFrame, idx_cols, nd: int = 1) -> pd.DataFrame:
    """C1 minus R0, C2 minus R0 and C1 minus C2 (difference of the median APE in points) with the family- and scene-clustered intervals, per group."""
    rows_ = []
    for key, g in stats.groupby(list(idx_cols), sort=False, observed=True):
        key = key if isinstance(key, tuple) else (key,)
        r = dict(zip(idx_cols, key))
        r["n"] = int(g["n"].iloc[0])
        for lab, arm, ref in (("C1 - R0", "C1", "R0"), ("C2 - R0", "C2", "R0"), ("C1 - C2", "C1", "C2")):
            row = g[g["arm"] == arm].iloc[0]
            for tag, cl in (("fam", "family"), ("scn", "scene")):
                r[f"{lab}, {cl}"] = _ci(row[f"d_{ref}"], row[f"d_{ref}_{tag}_lo"], row[f"d_{ref}_{tag}_hi"], nd, True)
        rows_.append(r)
    return pd.DataFrame(rows_)


def render_strata(stats: pd.DataFrame, unit: str, col: str, title: str) -> str:
    s = stats[stats["unit"] == unit]
    meta = s[s["arm"] == "R0"][[col, "n", "n_found", "n_missed", "n_scenes", "n_families"]].rename(columns={"n_found": "found", "n_missed": "missed", "n_scenes": "plates", "n_families": "families"})
    return "\n".join([f"**{title}: rows**", "", md(meta, 0), "", f"**{title}: median APE (percent)**", "", md(wide_stats(s, [col], "median_ape"), 1), "",
                      f"**{title}: signed median of the found items (percent)**", "", md(wide_stats(s, [col], "median_signed"), 1), "",
                      f"**{title}: difference of the median APE in points, [95 % interval]**", "", md(diff_table(s, [col]), 1)])


def render_cells_unit(cells: pd.DataFrame, title: str, name: str, units) -> str:
    s = cells[cells["unit"].isin(list(units))]
    meta = s[s["arm"] == "R0"][["unit", "n", "n_found", "n_missed", "n_scenes", "n_families"]].rename(columns={"n_found": "found", "n_missed": "missed", "n_scenes": "plates", "n_families": "families"})
    parts = [f"**{title}: rows**", "", md(meta, 0), ""]
    for value, lab, nd in (("median_ape", "median APE (percent)", 1), ("median_signed", "signed median of the found items (percent)", 1), ("mean_ape", "mean APE (percent)", 1), ("p90_ape", "p90 of the APE (percent)", 1),
                           ("share_ape_le_10", "share of items with APE up to 10 percent", 3)):
        parts += [f"**{title}: {lab}**", "", md(wide_stats(s, ["unit"], value), nd), ""]
    parts += [f"**{title}: difference of the median APE in points, [95 % interval]**", "", md(diff_table(s, ["unit"]), 1)]
    return block(name, "\n".join(parts))


def render_plates(plates: pd.DataFrame, name: str, units, groups, title: str) -> str:
    s = plates[plates["group"].isin(list(groups))]
    if "unit" in s:
        s = s[s["unit"].isin(list(units))]
    rows_ = []
    for _, r in s.iterrows():
        row = {"plates": r["group"], "arm": r["arm"], "n plates": int(r["n_plates"]), "median total APE": _ci(r["median_ape"], r["ape_scn_lo"], r["ape_scn_hi"], 1), "median signed total error": r["median_signed"]}
        if "unit" in s:
            row = {"unit": r["unit"], **row}
        for ref in REFS:
            row[f"minus {ref}"] = _ci(r[f"d_{ref}"], r[f"d_{ref}_scn_lo"], r[f"d_{ref}_scn_hi"], 1, True) if np.isfinite(r.get(f"d_{ref}", np.nan)) else ""
        rows_.append(row)
    return block(name, f"**{title}: APE of the sum of all kept chain items against the sum of the true volumes of all scored items, median over plates (percent); intervals are scene clusters, [95 % interval]**\n\n" + md(pd.DataFrame(rows_), 1))


EXTRAS_NAMES = {"scored_items": "scored items", "missed_items": "missed items", "missed_share_pct": "missed share (percent)", "extras_per_plate": "extras per plate", "plates_with_an_extra": "plates with an extra",
                "extra_vol_share_mean_pct": "extras volume share, mean over plates (percent)", "extra_vol_share_pooled_pct": "extras volume share, pooled (percent)", "unit": "root"}


def render_extras(ex: pd.DataFrame, name: str, title: str) -> str:
    cols = [c for c in ex.columns if c not in ("plates_with_positive_total",)]
    return block(name, f"**{title}**\n\n" + md(ex[cols].rename(columns=EXTRAS_NAMES), 2))


def render_cost(cost: pd.DataFrame, root: str, name: str, title: str) -> str:
    s = cost[cost["root"] == root]
    rows_ = []
    for _, r in s.iterrows():
        rows_.append({"band": r["band"], "arm": r["arm"], "n": int(r["n"]), "chain": r["median_ape_chain"], "true masks": r["median_ape_true"],
                      "difference of medians": _ci(r["diff_of_medians"], r["diff_fam_lo"], r["diff_fam_hi"], 2, True), "(scene clusters)": _ci(r["diff_of_medians"], r["diff_scn_lo"], r["diff_scn_hi"], 2, True),
                      "median of paired differences": r["median_of_paired_diffs"], "share of pairs with the chain worse": r["share_chain_worse"]})
    return block(name, f"**{title}: median APE with the chain's masks and with the true masks on the same found items, and the cost (points; intervals: family clusters, then scene clusters)**\n\n" + md(pd.DataFrame(rows_), 2))


def render_expectations(dec: dict) -> str:
    e = pd.DataFrame([{"expectation of 0.8": x["declared"], "what came out": x["came_out"], "held or failed": ("held" if x["held"] is True else "failed")} for x in dec["expectations"]])
    return block("expectations", "**Expectations of 0.8 against what came out (read mechanically as written in section 1)**\n\n" + md(e, 2))


def render_sources(src: dict) -> str:
    rows_ = []
    for r in ROOTS:
        s = src["sources"][r]
        rows_.append({"root": r, "chain rows": s["chain_rows"]["path"], "rows": s["chain_rows"]["rows"], "sha256 (first 16)": s["chain_rows"]["sha256"][:16], "published items": s["published_items"]["path"],
                      "items of the arm": s["published_items"]["rows_of_arm"], "plates of the arm": s["published_scenes"]["rows_of_arm"]})
    h = [f"rows_chain.csv.gz: {src['rows_chain']['rows']} rows, sha256 {src['rows_chain']['sha256'][:16]}; rows_chain_nonrow.csv.gz: {src['rows_chain_nonrow']['rows']} rows, sha256 {src['rows_chain_nonrow']['sha256'][:16]}.",
         f"Stage 1's rows_slim.csv.gz: sha256 {src['stage1_rows_slim']['sha256'][:16]}."]
    return block("sources", md(pd.DataFrame(rows_), 0) + "\n\n" + "\n".join(h))


def hold_blocks(rec: dict, cc: dict) -> dict:
    lab = HOLD_LABEL
    blocks = {}
    n = pd.DataFrame([{"root": r, "HOLD items": rec["n_hold_items"][r], "found": rec["n_hold_found"][r], "plates of the first sealed set (all items)": rec["sealed_plates"][r]} for r in SEALED])
    blocks["hold_rows"] = block("hold_rows", f"**HOLD items scored once, after the decision record was committed ({lab})**\n\n" + md(n, 0) + "\n\nHOLD families: " + ", ".join(rec["hold_families"]) + ".\n\n" + rec["no_layer_arm"] + ".")
    blocks.update(parse_blocks(render_cells_unit(cc["cells"], f"HOLD items, {lab}", "hold_cells", [f"HOLD_{r}" for r in SEALED])))
    sc = rec["score"]
    rows_ = []
    for a in SHOWN:
        r = {"arm": a, "iphone_v2": sc["table_medians"][a]["T2/ip"], "lidar_v3b nominal": sc["table_medians"][a]["T2/v3b"], "score": sc["score"][a]}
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
    blocks["hold_score"] = block("hold_score", f"**Score of the HOLD items (the larger of the two root medians), {lab}**\n\n" + md(pd.DataFrame(rows_), 2) + "\n\n" + md(pd.DataFrame(pairs), 2))
    for tag, col, what in (("band", "band", "true-volume band"), ("path", "path", "gate path of the plate")):
        parts = [render_strata(cc[tag], f"HOLD_{r}", col, f"HOLD_{r}, by {what}") for r in SEALED]
        blocks[f"hold_{tag}"] = block(f"hold_{tag}", "\n\n".join(parts))
    blocks.update(parse_blocks(render_plates(cc["plates"], "hold_plates", SEALED, ["all", "carve plates", "plane plates"], "Per-plate totals of the first sealed set, ALL items of a plate (HOLD items enter)")))
    ex = cc["extras"]
    blocks["hold_extras"] = block("hold_extras", "**Missed items, extras and the share of the plate's volume in extras, first sealed set, all items of the plates**\n\n"
                                  + md(ex[[c for c in ex.columns if c != "plates_with_positive_total"]].rename(columns=EXTRAS_NAMES), 2))
    for r in SEALED:
        blocks.update(parse_blocks(render_cost(cc["cost"], r, f"hold_cost_{r}", f"Cost of the masks on the HOLD items, {r}")))
    return blocks


def decision_blocks(src: dict, ident: dict, core: dict, dec: dict, csv: dict) -> dict:
    blocks = {}
    for text in (render_rows(src, ident, core["counts"]), render_identity(ident, src), render_a1_rows(src), render_outcome(dec), render_rule(dec, "C1"), render_rule(dec, "C2"), render_score(core),
                 render_big_bias(core), render_val(core), render_expectations(dec), render_sources(src)):
        blocks.update(parse_blocks(text))
    for r in SEALED:
        for tag, col, what in (("band", "band", "true-volume band"), ("path", "path", "gate path of the plate"), ("missed", "plate_missed", "plates with and without a missed item")):
            blocks[f"strata_{tag}_{r}"] = block(f"strata_{tag}_{r}", render_strata(csv[tag], f"FIT_{r}", col, f"FIT items, {ROOT_LABEL[r]}, by {what}"))
    for tag, col, what in (("band", "band", "true-volume band"), ("path", "path", "gate path of the plate"), ("missed", "plate_missed", "plates with and without a missed item")):
        blocks[f"strata_{tag}_val"] = block(f"strata_{tag}_val", render_strata(csv[tag], "VAL", col, f"Validation plates, by {what}"))
    blocks.update(parse_blocks(render_cells_unit(csv["cells"], "FIT items and validation plates", "cells", [f"FIT_{r}" for r in SEALED] + ["VAL"])))
    blocks.update(parse_blocks(render_plates(csv["plates_val"], "plates_val", ["val"], ["all", "carve plates", "plane plates"], "Validation plates, per-plate totals over all kept chain items")))
    blocks.update(parse_blocks(render_extras(csv["extras_val"], "extras_val", "Validation plates: missed items, extras and the share of the plate's volume in extras")))
    for r in ROOTS:
        blocks.update(parse_blocks(render_cost(csv["cost"], r, f"cost_{r}", f"Cost of the masks, {ROOT_LABEL[r]}" + (" (FIT items)" if r in SEALED else ""))))
    return blocks


def read_decision_csvs(out: Path) -> dict:
    out = Path(out)
    return {"cells": pd.read_csv(out / "cells2.csv"), "band": pd.read_csv(out / "strata2_band.csv"), "path": pd.read_csv(out / "strata2_path.csv"), "missed": pd.read_csv(out / "strata2_missed.csv"),
            "plates_val": pd.read_csv(out / "plates2_val.csv"), "extras_val": pd.read_csv(out / "extras2_val.csv"), "cost": pd.read_csv(out / "cost2.csv")}


def read_hold_csvs(out: Path) -> dict:
    out = Path(out)
    return {"cells": pd.read_csv(out / "hold2_cells.csv"), "band": pd.read_csv(out / "hold2_band.csv"), "path": pd.read_csv(out / "hold2_path.csv"), "plates": pd.read_csv(out / "hold2_plates.csv"),
            "extras": pd.read_csv(out / "hold2_extras.csv"), "cost": pd.read_csv(out / "hold2_cost.csv")}


def stage_tables(out: Path, allow_dirty: bool = False, repo: Path = REPO) -> dict:
    """TABLES_CHAIN.md: every block of the document from the files of the earlier stages; the blocks of the HOLD stage are added when hold2.json exists (the earlier blocks do not change)."""
    require_declaration(repo, DOC, allow_dirty)
    ident = require_identity(out, repo, allow_dirty)
    require_clean_code(allow_dirty, repo)
    out = Path(out)
    src, core, dec = load_json(out / "SOURCES.json"), load_json(out / "score2.json"), load_json(out / "decision2.json")
    blocks = decision_blocks(src, ident, core, dec, read_decision_csvs(out))
    if (out / "hold2.json").exists():
        blocks.update(hold_blocks(load_json(out / "hold2.json"), read_hold_csvs(out)))
    (out / "TABLES_CHAIN.md").write_text(tables_md(blocks))
    return blocks


def stage_doc(out: Path, doc: Path = DOC) -> None:
    """Paste the generated blocks into the document (the regions between the <!-- block: NAME --> and <!-- end: NAME --> markers); the hand-written text, the declaration and the amendment are not touched."""
    tables = parse_blocks(Path(out, "TABLES_CHAIN.md").read_text())
    text = Path(doc).read_text()
    if not doc_prefix_ok(text.encode()):
        _fail("the document does not start with the declaration and the amendment")
    new = paste_blocks(text, tables)
    missing = [k for k in tables if tables[k] not in new]
    if missing:
        raise ValueError(f"blocks of TABLES_CHAIN.md that the document has no region for: {missing}")
    if not doc_prefix_ok(new.encode()):
        raise ValueError("pasting the blocks changed the declaration or the amendment")
    Path(doc).write_text(new)


# ------------------------------------------------------------------ main
def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=["join", "identity", "score", "seeds", "decide", "hold", "tables", "doc"])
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
    if a.stage == "join":
        rec = stage_join(out, REPO, a.allow_dirty)
        print("join written:", rec["rows_chain"]["rows"], "rows,", rec["rows_chain_nonrow"]["rows"], "non-row chain items", rec["rows_chain"]["sha256"][:16])
        return
    if a.stage == "identity":
        rec = stage_identity(out, REPO, a.allow_dirty)
        print("identity passed:", rec["passed"], {r: (v["plates_left_out"], v["point1"]["passed"], v["point2"]["passed"], v["point3"]["passed"]) for r, v in rec["roots"].items()})
        if not rec["passed"]:
            sys.exit(3)
        return
    if a.stage == "decide":
        dec = stage_decide(out, a.doc, a.allow_dirty)
        for k, r in dec["rules"].items():
            print(r["sentence"])
        return
    if a.stage == "tables":
        stage_tables(out, a.allow_dirty)
        return
    if a.stage == "doc":
        stage_doc(out, a.doc)
        return
    ident = require_identity(out, REPO, a.allow_dirty)
    chain = load_chain(out, ident, REPO, keep_hold=(a.stage == "hold"))
    if a.stage == "score":
        rec = stage_score(chain, out, a.B, a.allow_dirty)
        print("score written; seconds", rec.get("seconds"))
    elif a.stage == "seeds":
        stage_seeds(chain, out, a.cluster, a.B, a.allow_dirty)
    elif a.stage == "hold":
        stage_hold(chain, out, a.B, a.allow_dirty, doc=a.doc)


if __name__ == "__main__":
    main(sys.argv[1:])
