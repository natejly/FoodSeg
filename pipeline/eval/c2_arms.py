"""c2_arms: the ARM SCORER of the second sealed plate test (CONFIRM-2; docs/CONFIRM2_PREREG.md, draft of 2026-12-07).  New file; nothing of the 810 files of the CONFIRM-1 seal and no committed development module is edited.

It implements sections 2 to 5 and 7 of the pre-registration for the volume arms that are arithmetic on the three volumes of each kept item of arm FROZEN1 (the chain's own volume, the forced carve, plane closing) and
nothing else: R0, CV, C2, C1, T2(C1), T2(C2) (and T2(R0) for row S19), the contrasts D1 to D9, the hypotheses and their labels, the harm flags, the ship rule, the sensitivity rows S1 to S17 and S19.  The chain arms are the
unchanged scorer's (`eval.frozen_score`), whose published rows and summary this program only reads.

    python -m eval.c2_arms layout      --base BASE [--tv-base TV] [--roots a,b,..] --out roots.json   the roots file of the sealed layout (no data is read)
    python -m eval.c2_arms identity    --roots roots.json --out IDENTITY_DIR [--seal SEAL2.json] [--prior prior_table.csv]      STAGE 1 (3.7): prints and writes nothing of any arm other than the shipped volume
    python -m eval.c2_arms score       --roots roots.json --identity IDENTITY_DIR --out OUT --prior prior_table.csv --first-test summary.json --hold-list hold_families.txt [--seal SEAL2.json] [--boot 10000]
                                       STAGE 2: refuses unless stage 1's record exists and passed for every root, refuses if OUT exists (no force option); writes the joined rows, summary_arms.json, summary_arms.md
    python -m eval.c2_arms tables      --out OUT                                                      the per-root and consensus tables from OUT/summary_arms.json (refuses to overwrite)
    python -m eval.c2_arms verify-rows --roots roots.json                                              recomputes rows.sha256 (the run tree of the chain root) and tv.sha256 (the replay's files) of every root

The roots file: {"<name>": {"role": "main|sensor_nom|sensor_high|rep2|rep3|s9|e2only (default: the name)", "score_dir": dir with rows_items.csv, rows_scenes.csv, summary.json, "tv_rows": the replay's rows.csv,
"tv_manifest": its manifest.json, "tv_record": its tv.sha256 or null, "hash_root": the chain root whose runs/ tree rows.sha256 hashes or null, "runs_dir": <root>/runs/FROZEN1 (calories) or null,
"scene_list": a list of scene ids or of `set<TAB>scan dir` lines or null}}.

Everything that carries a hypothesis, a contrast, a flag, an arm or a sensitivity row is an entry of a TABLE below (ARMS, CAP_ARMS, CONTRASTS, HYPOTHESES, FLAGS, SENSITIVITY): data, not control flow.  Each definition
lives in one function.  Statistics: `frozen_score.boot1` / `boot2` / `holm` imported and called unchanged for every registered interval and p-value; the only bootstrap of this file is the seeded copy of boot2 that
row S16 needs (`boot2_seeded`, tested equal to boot2 at seed 0).  The cap T2 is computed by the committed `eval.fullplates_thin` (its class, its name normalisation, its size conditions, its cap), whose sha256 and
that of the frozen prior table are checked at start-up.  The readings of the pre-registration where it is silent are numbered READINGS below and are written to summary_arms.json.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

from eval import frozen_score as FS
from eval import fullplates_thin as FT
from eval.voldial_r2a import log_blend

SCHEMA = "c2_arms/1"
B_DEFAULT = FS.B_DEFAULT                                                                         # 10 000 (3.5)
FT_SHA256 = "f6d0406b62cb9e55606ffff5b2e1321839d67ae96cb6382e9dbd75aaf4a4d4dd"                  # eval/fullplates_thin.py of the stage-4 decision and HOLD records (never edited)
PRIOR_SHA256 = "2a18de742cd440a07b5bfca33dda545687da26b5a38582e7205e8f9cf5c00468"               # results/fullplates/thin/prior_table.csv (the frozen table)
S2_NAMES = ["crisps", "potato chips", "potato crisps", "taco shell", "tortilla chips"]          # 2.2: the five names of class S2 (amendment A3 of docs/FULL_PLATES_THIN.md)
CAP_VARIANT = "S2"
W_PLANE = 0.75                                                                                   # 2.2: C1 = exp(0.75 ln F(v_plane) + 0.25 ln F(v_carve))
ARM_NAME, CAPTURE = "FROZEN1", "T2"
ID_RTOL, PLATE_RTOL, ID_ATOL = 1e-6, 1e-6, 1e-12                                                 # 3.7 stage 1: item and plate identity to 1e-6 relative
MEDIAN_ATOL = 1e-9                                                                               # 3.7 stage 1: the median of R0 equals the published one to 1e-9
FAIL_STOP = 0.02                                                                                 # 3.7: more than 2 % of the plates of a root fail -> stage 2 does not start
MIN_CHANGED = 20                                                                                 # 4.1 HA3: at least 20 changed found items
BIG_ML = 80.0                                                                                    # 7.3 flag 3: items of 80 mL and above (true volume)
ALPHA = 0.05
NOT_SUPPORTED_MARGIN = -2.0                                                                      # 7.1: NOT SUPPORTED iff L > -2.0
SMALL_CHANGE = 1.0                                                                               # 7.1: a SUPPORTED change below 1 point carries the sentence
WORSE_PP, WORSE_SHARE, TOL = FT.WORSE_PP, FT.WORSE_SHARE_MAX, FT.TOL                              # 7.3 flag 5: 10 points, 25 %, tolerance 1e-9 (stage 4's own constants and comparisons)
SEEDS_100 = tuple(range(20270001, 20270101))                                                     # row S16: the 100 further seeds of the development stages
BANDS = ((0.0, 10.0, "below 10 mL"), (10.0, 20.0, "10 to 20 mL"), (20.0, 80.0, "20 to 80 mL"), (80.0, math.inf, "80 mL and above"))      # row S5; an edge goes to the upper band
ROLES = ("main", "sensor_nom", "sensor_high", "rep2", "rep3", "s9", "e2only")
REQUIRED_ROLES = ("main", "sensor_nom", "rep2", "rep3")                                           # what the registered quantities need (D1 to D9, flag 2)
CONSENSUS_ROLES = ("main", "rep2", "rep3")                                                       # captures 1, 2, 3
BASE_ARM_IDS = ("R0", "CV", "C2", "C1")

# ------------------------------------------------------------------------------------------------------------------------------ the tables (data)
ARMS = {                                                                                         # id -> (label, definition text of 2.2)
    "R0": ("R0 = FROZEN-1", "v_stock, the chain's own volume (unfloored)"),
    "CV": ("CV", "v_carve, the forced carve (unfloored); where it fell back it equals v_plane"),
    "C2": ("C2", "v_plane, plane closing (unfloored); v_plane := v_env where the replay stores none and the envelope is not above 0 (amendment A1)"),
    "C1": ("C1", "exp(0.75 ln F(v_plane) + 0.25 ln F(v_carve)), F(v) = max(v, 1 mL) (eval.voldial_r2a.log_blend)"),
    "T2_C1": ("T2(C1) = FROZEN-2", "min(V_C1, A t / 10) if the chain's name is in class S2, h <= H and A <= L^2 / 100, else V_C1 (eval.fullplates_thin)"),
    "T2_C2": ("T2(C2)", "the same cap on V_C2"),
    "T2_R0": ("T2(R0)", "the same cap on the shipped volume (row S19)"),
}
ARM_ORDER = tuple(ARMS)
CAP_ARMS = {"T2_C1": "C1", "T2_C2": "C2", "T2_R0": "R0"}                                        # capped arm -> the arm whose volume it caps
CAP_BASE = {k: v for k, v in CAP_ARMS.items()}
REGISTERED_ARMS = ("R0", "C2", "C1", "T2_C1")                                                    # the arms that get single-arm intervals in the sensitivity tables
CONTRASTS = (                                                                                    # 2.4; kind: item | item_changed | plate | cons_item | cons_plate | kcal_plate
    {"id": "D1", "b": "T2_C1", "a": "R0", "kind": "item", "role": "main", "text": "T2(C1) - R0, median item error, all scored items", "registered": True},
    {"id": "D2", "b": "C1", "a": "R0", "kind": "item", "role": "main", "text": "C1 - R0, median item error", "registered": True},
    {"id": "D3", "b": "C2", "a": "R0", "kind": "item", "role": "main", "text": "C2 - R0, median item error", "registered": True},
    {"id": "D4", "b": "T2_C1", "a": "C1", "kind": "item_changed", "role": "main", "text": "T2(C1) - C1, median item error, the found items whose volume the cap changes", "registered": True},
    {"id": "D5", "b": "T2_C1", "a": "R0", "kind": "plate", "role": "main", "text": "T2(C1) - R0, median per-plate total volume error (M7)", "registered": True},
    {"id": "D6", "b": "T2_C1", "a": "T2_C1", "kind": "cons_item", "role": "main", "text": "consensus of T2(C1) over three captures - T2(C1) of capture 1, median item error", "registered": True},
    {"id": "D7", "b": "T2_C2", "a": "T2_C1", "kind": "item", "role": "main", "text": "T2(C2) - T2(C1), median item error (two-sided, descriptive)", "registered": False},
    {"id": "D9", "b": "R0", "a": "R0", "kind": "cons_item", "role": "main", "text": "consensus of R0 over three captures - R0 of capture 1 (docs/VAL_REPEAT.md 8.2)", "registered": True},
    {"id": "D6p", "b": "T2_C1", "a": "T2_C1", "kind": "cons_plate", "role": "main", "text": "consensus plate total of T2(C1) - plate total of capture 1 (flag 4 of the consensus, 7.4)", "registered": False},
    {"id": "D8", "b": "T2_C1", "a": "R0", "kind": "kcal_plate", "role": "main", "path": "K", "text": "T2(C1) - R0, median per-plate calorie error, path K (descriptive)", "registered": False},
    {"id": "D8e", "b": "T2_C1", "a": "R0", "kind": "kcal_plate", "role": "main", "path": "E", "text": "T2(C1) - R0, median per-plate calorie error, path E (descriptive)", "registered": False},
)
HYPOTHESES = (                                                                                   # 4.1, 4.2, 7.1, 7.2
    {"id": "H1", "contrast": "D1", "rule": "h1", "family": None, "text": "FROZEN-2 has a lower median per-item volume error than FROZEN-1"},
    {"id": "HA1", "contrast": "D2", "rule": "holm", "family": "HA", "text": "the blend alone is better than the shipped volume"},
    {"id": "HA2", "contrast": "D3", "rule": "holm", "family": "HA", "text": "plane closing alone is better than the shipped volume"},
    {"id": "HA3", "contrast": "D4", "rule": "holm", "family": "HA", "min_n": MIN_CHANGED, "text": "the cap lowers the error of the items it changes"},
    {"id": "HA4", "contrast": "D5", "rule": "holm", "family": "HA", "text": "FROZEN-2 has a lower per-plate total volume error"},
    {"id": "HA5", "contrast": "D6", "rule": "holm", "family": "HA", "text": "three captures are better than one, for FROZEN-2's volume"},
    {"id": "R6", "contrast": "D9", "rule": "upper", "family": None, "text": "three captures are better than one, for FROZEN-1 (docs/VAL_REPEAT.md 8.2)"},
)
REPLICATION = (("R1", "H1"), ("R2", "H2"), ("R3", "H3a"), ("R4", "H4"), ("R5", "H5"))           # 4.1: the first test's H1, H2, H3a, H4, H5 on root main, from the unchanged scorer's summary.json
FLAGS = (                                                                                        # 7.3; "pop": the population of the paired comparison with R0; cap_only: arms with the cap only
    {"n": 1, "role": "main", "pop": "all", "kind": "item", "text": "median strict item error, root main: L > 0"},
    {"n": 2, "role": "sensor_nom", "pop": "all", "kind": "item", "text": "the same under lidar_v3b nominal (root v3b_nom): L > 0"},
    {"n": 3, "role": "main", "pop": "big", "kind": "item", "text": "items of 80 mL and above (true volume), root main: L > 0"},
    {"n": 4, "role": "main", "pop": "all", "kind": "plate", "text": "median per-plate total volume error, root main: L > 0"},
    {"n": 5, "role": "main", "pop": "changed", "kind": "worse", "cap_only": True, "text": "(arms with the cap only) more than 25 % of the changed found items are more than 10 points worse than under the arm without the cap"},
)
FLAG_ARMS = ("T2_C1", "C1", "C2")                                                                # 7.3: evaluated and reported for T2(C1), C1 and C2 whatever the labels
SHIP_COMPONENTS = (("C1", "HA1"), ("C2", "HA2"))                                                 # 7.4 component rule: admitted iff the hypothesis is SUPPORTED and flags 1 to 4 are absent; exact tie: C1
READINGS = (
    "1. Fallback (2.2, 3.7): the unit is the kept chain item.  A kept item is SERVED when its replay row exists, passes the row identity verdict (the collector's identity_pass, or for an amendment-A1 row the stage-2 verdict "
    "of docs/FULL_PLATES_CHAIN.md 1.3) and, if it is the row of a found item, its v_stock equals the published V_hat to 1e-6 relative.  A found item that is not served takes the published V_hat in every arm.  A plate whose "
    "replay row count equals the chain's published n_items but whose total of v_stock differs from the published tot_v_ape (1e-6 relative) is a failed plate: none of its items is served.  The total of a plate under an arm "
    "is the sum of the arm's volume over its served kept items plus, when at least one kept item of the plate is not served, the published R0 total minus the v_stock of the served items (so that an item that is not served "
    "contributes its v_stock in every arm).  A plate with at least one item that is not served is a fallback plate (row S13 leaves these plates out); a root fails stage 1 when more than 2 % of its plates fail.",
    "2. Crashed cell: a plate with status pipeline_failure has no kept item and no replay row; every scored item is missed (volume 0, error 100) in every arm and the plate total is 0 (error 100); it passes stage 1.",
    "3. D4 (3.5 'a resample that holds no changed item is skipped and counted'): boot2 is called unchanged on the changed found items with the scenes that hold them as clusters; a resample then cannot hold no changed "
    "item, the skipped count is 0 by construction.  The development convention (all scenes of the root resampled, empty resamples skipped and counted) is reported next to it as the diagnostic D4_all_scenes (not used for the label).",
    "4. S3 (family clusters) is defined for the item-level contrasts D1 to D4 and not for D5 (a plate holds items of several families); D5 is reported as not defined there.",
    "5. Flag 3 population: scored items of root main with true volume >= 80 mL (an item at exactly 80 mL is in).  Flag 5: an item is more than 10 points worse when APE(arm) - APE(arm without the cap) > 10 + 1e-9; the "
    "flag holds when the share of such items among the changed found items is above 0.25 + 1e-9 (stage 4's comparisons); with no changed item it does not hold.",
    "6. Labels: H1 SUPPORTED has precedence over NOT SUPPORTED when both conditions hold; no N < 100 rule (N is fixed at 200 and printed).  HA1 to HA5: REVERSED needs adjusted p < 0.05 and a point estimate above 0; a point "
    "estimate of exactly 0 is NOT SHOWN.  HA3 below 20 changed found items: NOT TESTED, p = 1 in the Holm family of five, its descriptive interval is still printed.",
    "7. REPLICATED / NOT REPLICATED compares the label of R1 to R5 (the unchanged scorer's labels on root main) with the first test's label after removing the sentence 'below the 1-point threshold ...' from both.",
    "8. Mean error is reported both unbounded (mean_ape, as the development tables) and capped at 100 (mean_ape_cap100, as the first scorer's absolute table); shares within 10 and 20 % are inclusive.",
    "9. Bands of S5: below 10, 10 to 20, 20 to 80, 80 and above (true volume, an edge goes to the upper band).  S6 uses the subsets of the first test's S3 to S6 (fresh / seen families, scenes without an old-pool mesh, convex / "
    "concave, recipe v1 / v2).  S8 counts every kept item that is no row as an extra (the chain's own extras and absorbed fragments are reported separately from rows_scenes).",
    "10. S16: the 100 seeds 20270001 to 20270100 of the development stages, the registered intervals D1 to D6 and D9, a seeded copy of boot2 (tested equal to boot2 at seed 0); reported: how many intervals exclude 0, how many "
    "have an upper end below 0, the range of the two ends.",
    "11. The consensus (2.2) of an item is the median of its volume under the arm over the three captures (a missed item 0, a crashed cell 0); of a plate total the median of the three plate totals; an item is identified "
    "across captures by (scene, gid) and its truth must be identical.  Two-capture consensus (S12) is the mean of captures 1 and 2 and of 1 and 3 (docs/VAL_REPEAT.md 8.4 (b)).",
    "12. Stage 2 needs the roles main, sensor_nom, rep2 and rep3 (flag 2, D6, D9); a run without one of them is refused unless --allow-missing names it (development only).",
)

# ------------------------------------------------------------------------------------------------------------------------------ errors, small helpers
class Refused(Exception):
    """A precondition of the pre-registration is not met: nothing is computed."""


def _fail(msg: str):
    raise Refused(msg)


def sha256_file(p) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def check_modules(prior_path=None) -> dict:
    """Start-up check: the committed module eval.fullplates_thin and (when given) the frozen prior table are the expected bytes; refuse otherwise."""
    got = sha256_file(Path(FT.__file__))
    if got != FT_SHA256:
        _fail(f"eval/fullplates_thin.py has sha256 {got[:16]}, expected {FT_SHA256[:16]} (the module of the stage-4 decision record)")
    if FT.TABLE_SHA256 != PRIOR_SHA256:
        _fail("the frozen-table hash of eval.fullplates_thin is not the registered one")
    out = {"fullplates_thin_sha256": got}
    if prior_path is not None:
        g = sha256_file(prior_path)
        if g != PRIOR_SHA256:
            _fail(f"{prior_path} has sha256 {g[:16]}, expected {PRIOR_SHA256[:16]} (the frozen prior table)")
        out["prior_sha256"] = g
    return out


def load_prior(path) -> FT.Prior:
    """The frozen prior table through eval.fullplates_thin.load_prior (which refuses another table), with class S2 equal to the five names of 2.2."""
    check_modules(path)
    prior = FT.load_prior(Path(path))
    pc = FT.prior_checks(prior)
    if not (pc["S_equals_table"] and pc["any_equals_table"] and pc["S_is_the_four_names_of_A3"] and pc["S2_is_S_plus_tortilla_chips"]) or prior.names_in(CAP_VARIANT) != S2_NAMES:
        _fail("the class S2 of the frozen table is not the five names of 2.2 (crisps, potato chips, potato crisps, taco shell, tortilla chips)")
    return prior


def _floats(col) -> np.ndarray:
    """Python float() of every cell (an empty cell is NaN): the same numbers eval.frozen_score reads from its CSV rows."""
    return np.array([float(x) if x not in ("", None) else np.nan for x in col], float)


def _bools(col) -> np.ndarray:
    return np.array([str(x).strip().lower() in ("true", "1") for x in col], bool)


def _read_str(path) -> pd.DataFrame:
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def _need(d: pd.DataFrame, cols, what: str) -> None:
    miss = [c for c in cols if c not in d.columns]
    if miss:
        _fail(f"{what} lacks the columns {miss}")


# ------------------------------------------------------------------------------------------------------------------------------ readers (the published rows and the replay's rows)
ITEM_NUM = ("V_g", "V_hat", "ape", "signed", "convexity", "true_kcal", "pred_kcal")
ITEM_STR = ("true_name", "family", "family_fresh", "mesh_in_old_pool", "recipe", "convex", "variant", "pred_name")
SCENE_NUM = ("tot_v_ape", "tot_v_sgn")


def typed_items(d: pd.DataFrame, arm: str = ARM_NAME) -> pd.DataFrame:
    """The scored-item rows of one arm of rows_items.csv, sorted by (scene, gid), with numbers as floats / ints and the strings as they are."""
    _need(d, ("arm", "scene", "gid", "found", "row_item") + ITEM_NUM[:4] + ("true_name", "family"), "rows_items.csv")
    x = d[d["arm"] == arm]
    if not len(x):
        _fail(f"rows_items.csv holds no row of arm {arm}")
    out = pd.DataFrame({"scene": x["scene"].astype(str).to_numpy(), "gid": [int(float(g)) for g in x["gid"]]})
    for c in ITEM_NUM:
        out[c] = _floats(x[c]) if c in x.columns else np.nan
    for c in ITEM_STR:
        out[c] = x[c].astype(str).to_numpy() if c in x.columns else ""
    out["found"] = [int(float(g)) for g in x["found"]]
    out["row_item"] = _floats(x["row_item"])
    out["mass_suspect"] = [int(float(g)) if g != "" else 0 for g in x["mass_suspect"]] if "mass_suspect" in x.columns else 0
    out = out.sort_values(["scene", "gid"]).reset_index(drop=True)
    if out.duplicated(["scene", "gid"]).any():
        _fail(f"rows_items.csv holds duplicate (scene, gid) rows of arm {arm}")
    return out


def typed_scenes(d: pd.DataFrame, arm: str = ARM_NAME) -> pd.DataFrame:
    _need(d, ("arm", "scene", "status", "n_items", "extras", "absorbed", "tot_v_ape", "tot_v_sgn", "n_scored", "kcal_pop"), "rows_scenes.csv")
    x = d[d["arm"] == arm]
    if not len(x):
        _fail(f"rows_scenes.csv holds no row of arm {arm}")
    out = pd.DataFrame({"scene": x["scene"].astype(str).to_numpy(), "status": x["status"].astype(str).to_numpy()})
    for c in ("n_items", "extras", "absorbed", "n_scored", "kcal_pop"):
        out[c] = [int(float(v)) if v != "" else 0 for v in x[c]]
    for c in SCENE_NUM:
        out[c] = _floats(x[c])
    for c in ("tot_k_ape", "tot_k_sgn"):
        out[c] = _floats(x[c]) if c in x.columns else np.nan
    out = out.sort_values("scene").reset_index(drop=True)
    if out.duplicated("scene").any():
        _fail(f"rows_scenes.csv holds duplicate scene rows of arm {arm}")
    return out


REPLAY_STR = ("scene", "item_name", "gate_path", "row_status", "cell_status")
REPLAY_NUM = ("v_stock", "v_carve", "v_plane", "v_env", "footprint_cm2", "height_med_mm")
REPLAY_BOOL = ("carve_available", "identity_pass", "identity_conflict", "inputs_ok")


def typed_replay(d: pd.DataFrame) -> pd.DataFrame:
    """The replay's rows (one per kept chain item, no truth): exactly the columns this program reads, sorted by (scene, chain_item_id).  Read: scene, chain_item_id, item_name (the chain's name), v_stock, v_carve,
    v_plane, v_env, footprint_cm2 (A, cm^2), height_med_mm (h, mm), gate_path, carve_available, identity_pass, identity_conflict, inputs_ok, row_status, cell_status."""
    _need(d, ("chain_item_id",) + REPLAY_STR + REPLAY_NUM + REPLAY_BOOL, "the replay rows")
    if "arm" in d.columns and set(d["arm"].astype(str)) - {ARM_NAME}:
        _fail(f"the replay rows are not all of arm {ARM_NAME}")
    if "capture" in d.columns and set(d["capture"].astype(str)) - {CAPTURE}:
        _fail(f"the replay rows are not all of capture {CAPTURE}")
    out = pd.DataFrame({"scene": d["scene"].astype(str).to_numpy(), "chain_item_id": [int(float(i)) for i in d["chain_item_id"]]})
    for c in ("item_name", "gate_path", "row_status", "cell_status"):
        out[c] = d[c].astype(str).to_numpy()
    for c in REPLAY_NUM:
        out[c] = _floats(d[c])
    for c in REPLAY_BOOL:
        out[c] = _bools(d[c])
    out = out.sort_values(["scene", "chain_item_id"]).reset_index(drop=True)
    if out.duplicated(["scene", "chain_item_id"]).any():
        _fail("the replay rows hold a duplicate (scene, chain_item_id)")
    return out


# ------------------------------------------------------------------------------------------------------------------------------ amendment A1 and the row verdict (the identity flag of a replay row)
def rel_equal(a, b, rtol: float = ID_RTOL, atol: float = ID_ATOL) -> np.ndarray:
    """|a - b| <= rtol max(|a|, |b|) + atol (the absolute floor makes two exact zeros equal); False where a value is not finite."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    with np.errstate(invalid="ignore"):
        return np.isfinite(a) & np.isfinite(b) & (np.abs(a - b) <= rtol * np.maximum(np.abs(a), np.abs(b)) + atol)


def a1_flag(v_plane, v_env) -> np.ndarray:
    """Amendment A1: the replay stores no plane volume (empty) and the item's envelope is finite and NOT ABOVE 0 (exactly 0 counts).  An empty v_plane with an envelope above 0, or none, is not covered."""
    vp, ve = np.asarray(v_plane, float), np.asarray(v_env, float)
    with np.errstate(invalid="ignore"):
        return ~np.isfinite(vp) & np.isfinite(ve) & (ve <= 0.0)


def plane_used(v_plane, v_env) -> np.ndarray:
    """V_plane after A1: the replay's number where it exists, v_env on an A1 row, NaN elsewhere."""
    vp, ve = np.asarray(v_plane, float), np.asarray(v_env, float)
    return np.where(np.isfinite(vp), vp, np.where(a1_flag(vp, ve), ve, np.nan))


def row_verdict(tv: pd.DataFrame) -> pd.DataFrame:
    """Per replay row: a1, v_plane_used, id_pass, id_why.  A row passes when every volume it uses is finite, its gate path is plane or carve, and
       * it has a plane volume and the collector's flag identity_pass is true, or
       * it is an A1 row with row_status and cell_status ok, inputs_ok, no identity_conflict and v_stock equal to v_env (plane-path plate) or to v_carve (carve-path plate) to 1e-6 relative."""
    vp, ve = tv["v_plane"].to_numpy(float), tv["v_env"].to_numpy(float)
    a1 = a1_flag(vp, ve)
    used = plane_used(vp, ve)
    path = tv["gate_path"].astype(str).to_numpy()
    path_ok = np.isin(path, ["plane", "carve"])
    ref = np.where(path == "plane", ve, tv["v_carve"].to_numpy(float))
    other = ((tv["row_status"].astype(str) == "ok") & (tv["cell_status"].astype(str) == "ok") & tv["inputs_ok"].astype(bool) & ~tv["identity_conflict"].astype(bool)).to_numpy()
    eq = rel_equal(tv["v_stock"].to_numpy(float), ref)
    finite = np.isfinite(tv["v_stock"].to_numpy(float)) & np.isfinite(tv["v_carve"].to_numpy(float)) & np.isfinite(used)
    ok = finite & path_ok & np.where(a1, a1 & other & eq, np.isfinite(vp) & tv["identity_pass"].astype(bool).to_numpy())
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


# ------------------------------------------------------------------------------------------------------------------------------ stage 1: the join with the shipped volume only
def ape_of(v, vg) -> np.ndarray:
    """M5: 100 |V / V_g - 1| (a missed item has V = 0, hence 100)."""
    return 100.0 * np.abs(np.asarray(v, float) / np.asarray(vg, float) - 1.0)


def signed_of(v, vg) -> np.ndarray:
    """M6: 100 (V / V_g - 1)."""
    return 100.0 * (np.asarray(v, float) / np.asarray(vg, float) - 1.0)


class Joined:
    """The result of stage 1 for one root: `items` (one row per scored item with the replay's columns and the shipped volume V_R0), `tv` (one row per replay row with the verdicts and `served`), `plates` and `facts`."""

    def __init__(self, name, items, tv, plates, facts):
        self.name, self.items, self.tv, self.plates, self.facts = name, items, tv, plates, facts


def stage1_join(name: str, items: pd.DataFrame, scenes: pd.DataFrame, tv: pd.DataFrame) -> Joined:
    """Stage 1 (3.7) for one root: the verdict of every replay row, the item and plate identity checks, the fallback bookkeeping and the shipped volume R0.  No other arm is computed here."""
    plates = scenes.copy().reset_index(drop=True)
    sc_set, it_set = set(plates["scene"]), set(items["scene"])
    if sc_set != it_set:
        _fail(f"{name}: the scenes of rows_scenes.csv and rows_items.csv differ (only in scenes: {sorted(sc_set - it_set)[:5]}, only in items: {sorted(it_set - sc_set)[:5]})")
    extra = sorted(set(tv["scene"]) - sc_set)
    if extra:
        _fail(f"{name}: the replay holds scenes that are not scored scenes: {extra[:5]}")
    found = items["found"].to_numpy(int) == 1
    if found.any() and items.loc[found, "row_item"].isna().any():
        _fail(f"{name}: a found item without a row item")
    if items.loc[found].duplicated(["scene", "row_item"]).any():
        _fail(f"{name}: two found items share one chain item")
    if (items["V_g"].to_numpy(float) <= 0).any() or not np.isfinite(items["V_g"].to_numpy(float)).all():
        _fail(f"{name}: a scored item has no positive true volume")
    verdict = row_verdict(tv)
    tv = pd.concat([tv.reset_index(drop=True), verdict.reset_index(drop=True)], axis=1)
    ref = items.loc[found, ["scene", "row_item", "V_hat", "gid"]].rename(columns={"row_item": "chain_item_id", "gid": "ref_gid", "V_hat": "ref_vhat"})
    ref["chain_item_id"] = ref["chain_item_id"].astype(int)
    tv = tv.merge(ref, on=["scene", "chain_item_id"], how="left")
    tv["is_row"] = tv["ref_gid"].notna()
    tv["vhat_match"] = np.where(tv["is_row"], rel_equal(tv["v_stock"].to_numpy(float), tv["ref_vhat"].to_numpy(float)), True)
    tv["rowfit"] = tv["id_pass"].to_numpy(bool) & tv["vhat_match"].to_numpy(bool)
    # ---- plate level
    true_total = items.groupby("scene")["V_g"].sum()
    plates["true_total"] = plates["scene"].map(true_total).to_numpy(float)
    if not np.isfinite(plates["true_total"].to_numpy(float)).all() or (plates["true_total"].to_numpy(float) <= 0).any():
        _fail(f"{name}: a scored plate has no scored item")
    n_rows = tv.groupby("scene").size().reindex(plates["scene"]).fillna(0).astype(int).to_numpy()
    sum_vs = tv.groupby("scene")["v_stock"].sum().reindex(plates["scene"]).fillna(0.0).to_numpy(float)
    nonfinite = tv.assign(_n=~np.isfinite(tv["v_stock"].to_numpy(float))).groupby("scene")["_n"].sum().reindex(plates["scene"]).fillna(0).to_numpy(int) > 0
    plates["n_replay_rows"] = n_rows
    n_pub = plates["n_items"].to_numpy(int)
    ape_re = 100.0 * np.abs(sum_vs / plates["true_total"].to_numpy(float) - 1.0)
    plates["tot_v_ape_recomputed"] = ape_re
    total_ok = rel_equal(ape_re, plates["tot_v_ape"].to_numpy(float), PLATE_RTOL) & ~nonfinite
    if (np.abs(np.abs(plates["tot_v_sgn"].to_numpy(float)) - plates["tot_v_ape"].to_numpy(float)) > 1e-9).any():
        _fail(f"{name}: the published tot_v_sgn and tot_v_ape disagree")
    plates["count_match"] = n_rows == n_pub
    plates["total_ok"] = total_ok
    plates["plate_failed"] = (n_rows > n_pub) | ((n_rows == n_pub) & ~total_ok)
    pf = dict(zip(plates["scene"], plates["plate_failed"]))
    tv["served"] = tv["rowfit"].to_numpy(bool) & ~np.array([pf[s] for s in tv["scene"]], bool)
    n_served = tv.groupby("scene")["served"].sum().reindex(plates["scene"]).fillna(0).astype(int).to_numpy()
    plates["n_served"] = n_served
    plates["n_fallback_items"] = np.maximum(n_pub - n_served, 0)
    plates["fallback"] = plates["n_fallback_items"].to_numpy(int) > 0
    served_vs = tv.assign(_v=np.where(tv["served"], tv["v_stock"], 0.0)).groupby("scene")["_v"].sum().reindex(plates["scene"]).fillna(0.0).to_numpy(float)
    published_total = plates["true_total"].to_numpy(float) * (1.0 + plates["tot_v_sgn"].to_numpy(float) / 100.0)
    plates["published_total"] = published_total
    plates["residual"] = np.where(plates["fallback"].to_numpy(bool), published_total - served_vs, 0.0)
    path = tv.groupby("scene")["gate_path"].agg(lambda s: sorted(set(s.astype(str))))
    if (path.map(len) > 1).any():
        _fail(f"{name}: a plate with chain items on two gate paths")
    plates["gate_path"] = plates["scene"].map(path.map(lambda x: x[0])).fillna("none").to_numpy()
    # ---- items: the shipped volume (a found item that is not served takes V_hat)
    keyed = tv.rename(columns={"chain_item_id": "row_key"})[["scene", "row_key", "item_name", "v_stock", "v_carve", "v_plane", "v_plane_used", "v_env", "footprint_cm2", "height_med_mm", "carve_available",
                                                            "id_pass", "id_why", "a1", "served"]]
    it = items.copy()
    it["row_key"] = np.where(found, it["row_item"].fillna(-1), -1).astype(int)
    it = it.merge(keyed, on=["scene", "row_key"], how="left")
    it["has_row"] = it["served"].notna()
    it["served"] = it["served"].eq(True).to_numpy(bool) & found                                      # NaN (no replay row) is not served; .eq keeps the dtype honest across pandas versions
    it["fallback"] = found & ~it["served"].to_numpy(bool)
    it["V_R0"] = np.where(it["served"].to_numpy(bool), it["v_stock"].to_numpy(float), np.where(found, it["V_hat"].to_numpy(float), 0.0))
    it["gate_path"] = it["scene"].map(dict(zip(plates["scene"], plates["gate_path"]))).to_numpy()
    plates["T_R0"] = served_vs + plates["residual"].to_numpy(float)
    plates["E_R0"] = ape_of(plates["T_R0"], plates["true_total"])
    plates["S_R0"] = signed_of(plates["T_R0"], plates["true_total"])
    # ---- lists of what fails
    bad_items = [{"scene": s, "gid": int(g), "reason": ("no replay row" if not h else ("v_stock differs from V_hat or the row fails its identity flag"))}
                 for s, g, h, fb in zip(it["scene"], it["gid"], it["has_row"], it["fallback"]) if fb]
    bad_rows = [{"scene": s, "chain_item_id": int(c), "reason": (w or ("v_stock differs from V_hat" if not vm else "the plate failed"))}
                for s, c, w, vm, sv in zip(tv["scene"], tv["chain_item_id"], tv["id_why"], tv["vhat_match"], tv["served"]) if not sv]
    fail_scenes = sorted(plates.loc[plates["fallback"] | plates["plate_failed"], "scene"])
    facts = {"scored_items": int(len(it)), "found": int(found.sum()), "missed": int((~found).sum()), "plates": int(len(plates)), "replay_rows": int(len(tv)), "kept_items_published": int(n_pub.sum()),
             "served_rows": int(tv["served"].sum()), "fallback_items": int(plates["n_fallback_items"].sum()), "fallback_found_items": int(it["fallback"].sum()), "fallback_plates": fail_scenes,
             "plates_failed_total_check": sorted(plates.loc[plates["plate_failed"], "scene"]), "crashed_plates": sorted(plates.loc[plates["status"] == "pipeline_failure", "scene"]),
             "a1_rows": int(tv["a1"].sum()), "a1_rows_that_are_rows": int((tv["a1"] & tv["is_row"]).sum()), "rows_failing_verdict": int((~tv["id_pass"]).sum()),
             "carve_unavailable_rows": int((~tv["carve_available"].astype(bool)).sum()), "carve_unavailable_found": int((it["carve_available"].eq(False) & it["has_row"]).sum()),
             "gate_paths_by_plate": {k: int(v) for k, v in pd.Series(plates["gate_path"]).value_counts().items()}, "items_listed_failing": bad_items, "rows_listed_failing": bad_rows}
    return Joined(name, it, tv, plates, facts)


def identity_record(j: Joined, published: dict) -> dict:
    """The stage-1 record of one root: the checks of 3.7 and their verdict.  `published` = the unchanged scorer's summary.json of the root.  Only the shipped volume R0 appears here."""
    found = j.items["found"].to_numpy(int) == 1
    ape_r0 = ape_of(j.items["V_R0"], j.items["V_g"])
    med = float(np.median(ape_r0))
    pub_med = float(published["absolute"][ARM_NAME]["median_ape"][0])
    fnd = j.items[found]
    sg = signed_of(fnd["V_R0"], fnd["V_g"])
    sg_med = float(np.median(sg)) if len(sg) else float("nan")
    pub_sg = float(published["absolute"][ARM_NAME]["median_signed_found"][0])
    plate_med = float(np.median(j.plates["E_R0"]))
    pub_pl = float(published["absolute"][ARM_NAME]["per_scan_volume_ape"][0])
    item_checks = {"found_items": int(found.sum()), "served": int(j.items["served"].sum()), "fallback": int(j.items["fallback"].sum()),
                   "v_stock_equals_v_hat": int(rel_equal(fnd.loc[fnd["has_row"].to_numpy(bool), "v_stock"], fnd.loc[fnd["has_row"].to_numpy(bool), "V_hat"], ID_RTOL).sum())}
    p = j.plates
    sub = p[p["count_match"].to_numpy(bool)]
    plate_checks = {"plates": int(len(p)), "plates_with_row_count_equal_to_n_items": int(len(sub)), "total_equals_published_tot_v_ape": int(sub["total_ok"].sum()),
                    "max_rel_diff_total": float(np.max(np.abs(sub["tot_v_ape_recomputed"] - sub["tot_v_ape"]) / np.maximum(np.maximum(np.abs(sub["tot_v_ape_recomputed"]), np.abs(sub["tot_v_ape"])), ID_ATOL)))
                    if len(sub) else 0.0}
    n_fail = len(j.facts["fallback_plates"])
    share = n_fail / len(p) if len(p) else float("nan")
    median_ok = bool(abs(med - pub_med) <= MEDIAN_ATOL)
    stops = bool(n_fail > FAIL_STOP * len(p))
    return {"root": j.name, "plates": int(len(p)), "plates_failing": n_fail, "failing_share": share, "stops_above_2_percent": stops, "failing_plates": j.facts["fallback_plates"],
            "item_checks": item_checks, "plate_checks": plate_checks,
            "r0_median": {"recomputed": med, "published": pub_med, "abs_diff": abs(med - pub_med), "atol": MEDIAN_ATOL, "equal": median_ok},
            "r0_signed_median_found": {"recomputed": sg_med, "published": pub_sg, "abs_diff": abs(sg_med - pub_sg), "informational": True},
            "r0_plate_total_median": {"recomputed": plate_med, "published": pub_pl, "abs_diff": abs(plate_med - pub_pl), "informational": True},
            "facts": {k: v for k, v in j.facts.items()}, "passed": bool((not stops) and median_ok)}


# ------------------------------------------------------------------------------------------------------------------------------ the arms (2.2)
def base_volumes(vs, vc, vp) -> dict:
    """R0 = v_stock, CV = v_carve, C2 = v_plane (after A1), C1 = eval.voldial_r2a.log_blend(v_plane, v_carve, 0.75) (the floor of 1 mL is inside the blend); R0, CV and C2 unfloored.  A non-finite volume is an error."""
    vs, vc, vp = (np.asarray(x, float) for x in (vs, vc, vp))
    for nm, x in (("v_stock", vs), ("v_carve", vc), ("v_plane", vp)):
        if not np.isfinite(x).all():
            raise ValueError(f"non-finite {nm}: the arms impute nothing")
    return {"R0": vs, "CV": vc, "C2": vp, "C1": log_blend(vp, vc, W_PLANE)}


def cap_volume(vx, names, area, height, prior: FT.Prior):
    """T2(X) by the committed eval.fullplates_thin: its class S2 (Prior.lookup, which normalises the name as the stage did), its size conditions and its cap (thin_arm).  Returns (volumes, changed)."""
    cls, t, H, L = prior.lookup(list(names), CAP_VARIANT)
    return FT.thin_arm(np.asarray(vx, float), np.asarray(area, float), np.asarray(height, float), cls, t, H, L, True)


def arm_volumes(vs, vc, vp, names, area, height, prior: FT.Prior) -> tuple:
    """Every arm of ARMS for kept chain items: ({arm: volume}, {capped arm: changed by the cap})."""
    out = base_volumes(vs, vc, vp)
    chg = {}
    for arm, x in CAP_ARMS.items():
        out[arm], chg[arm] = cap_volume(out[x], names, area, height, prior)
    return out, chg


def stage2_arms(j: Joined, prior: FT.Prior) -> Joined:
    """Adds the volume of every arm to the items (a found item that is not served takes V_hat in every arm, a missed item 0), to the replay rows that are served, and the plate totals, errors and signed errors."""
    tv, it, pl = j.tv.copy(), j.items.copy(), j.plates.copy()
    srv = tv["served"].to_numpy(bool)
    vols, chg = arm_volumes(tv.loc[srv, "v_stock"], tv.loc[srv, "v_carve"], tv.loc[srv, "v_plane_used"], tv.loc[srv, "item_name"], tv.loc[srv, "footprint_cm2"], tv.loc[srv, "height_med_mm"], prior)
    for arm in ARM_ORDER:
        tv[f"V_{arm}"] = np.nan
        tv.loc[srv, f"V_{arm}"] = vols[arm]
    for arm in CAP_ARMS:
        tv[f"chg_{arm}"] = False
        tv.loc[srv, f"chg_{arm}"] = chg[arm]
    found = it["found"].to_numpy(int) == 1
    key = tv.rename(columns={"chain_item_id": "row_key"})[["scene", "row_key"] + [f"V_{a}" for a in ARM_ORDER] + [f"chg_{a}" for a in CAP_ARMS]]
    it = it.drop(columns=["V_R0"]).merge(key, on=["scene", "row_key"], how="left")
    served = it["served"].to_numpy(bool)
    for arm in ARM_ORDER:
        it[f"V_{arm}"] = np.where(served, it[f"V_{arm}"].to_numpy(float), np.where(found, it["V_hat"].to_numpy(float), 0.0))
    for arm in CAP_ARMS:
        it[f"chg_{arm}"] = it[f"chg_{arm}"].eq(True).to_numpy(bool) & served
    names_t = tv.loc[srv, "item_name"].astype(str)
    for arm in ARM_ORDER:
        tot = tv.assign(_v=np.where(srv, tv[f"V_{arm}"].fillna(0.0), 0.0)).groupby("scene")["_v"].sum().reindex(pl["scene"]).fillna(0.0).to_numpy(float)
        pl[f"T_{arm}"] = tot + pl["residual"].to_numpy(float)
        pl[f"E_{arm}"] = ape_of(pl[f"T_{arm}"], pl["true_total"])
        pl[f"S_{arm}"] = signed_of(pl[f"T_{arm}"], pl["true_total"])
        nr = tv.assign(_v=np.where(srv & ~tv["is_row"].to_numpy(bool), tv[f"V_{arm}"].fillna(0.0), 0.0)).groupby("scene")["_v"].sum().reindex(pl["scene"]).fillna(0.0).to_numpy(float)
        pl[f"NR_{arm}"] = nr
    facts = dict(j.facts)
    unknown_rows = prior.unknown(list(names_t))
    unknown_found = prior.unknown(list(it.loc[served, "item_name"].astype(str)))
    facts["names_outside_table_kept_items"] = dict(sorted(unknown_rows.items()))
    facts["names_outside_table_found_items"] = dict(sorted(unknown_found.items()))
    facts["changed_items"] = {a: {"found_items": int(it[f"chg_{a}"].sum()), "served_rows": int(tv[f"chg_{a}"].sum()), "non_row_rows": int((tv[f"chg_{a}"] & ~tv["is_row"]).sum())} for a in CAP_ARMS}
    facts["in_class_names_kept"] = dict(sorted(Counter(n for n in names_t if prior.lookup([n], CAP_VARIANT)[0][0]).items()))
    return Joined(j.name, it, tv, pl, facts)


# ------------------------------------------------------------------------------------------------------------------------------ statistics: boot1 / boot2 / holm of the first scorer, imported unchanged
def single(vals, labels, stat=np.median, B: int = B_DEFAULT) -> dict:
    """Single-arm interval: frozen_score.boot1 (scene-clustered percentile bootstrap, default_rng(0) afresh)."""
    vals = np.asarray(vals, float)
    if not len(vals):
        return {"point": float("nan"), "lo": float("nan"), "hi": float("nan")}
    p, lo, hi = FS.boot1(vals, labels, stat, B)
    return {"point": p, "lo": lo, "hi": hi}


def paired(x, y, labels, stat=np.median, B: int = B_DEFAULT) -> dict:
    """Paired difference stat(x) - stat(y), both resampled jointly by cluster: frozen_score.boot2 (x = the arm of the claim, y = the comparator); the p-value is the scorer's bootstrap p."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    if x.shape != y.shape:
        raise ValueError("the two columns must hold the same units")
    d = dict(FS.boot2(x, y, labels, stat, B))
    d.setdefault("n_scenes", 0)
    return d


def boot2_seeded(a, b, labels, stat=np.median, B: int = B_DEFAULT, seed: int = 0) -> dict:
    """The algorithm of frozen_score.boot2 with another seed (row S16 only; the registered rows use boot2 itself).  At seed 0 it returns exactly what boot2 returns (a test)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    if not len(a):
        return {"n": 0, "point": float("nan"), "lo": float("nan"), "hi": float("nan"), "p": float("nan")}
    g = FS._groups(labels)
    rng = np.random.default_rng(seed)
    d = np.empty(B)
    for k in range(B):
        idx = np.concatenate([g[i] for i in rng.integers(0, len(g), len(g))])
        d[k] = stat(a[idx]) - stat(b[idx])
    p = min(1.0, 2.0 * (1 + min(int((d <= 0).sum()), int((d >= 0).sum()))) / (B + 1))
    return {"n": int(len(a)), "n_scenes": len(g), "point": float(stat(a) - stat(b)), "lo": float(np.percentile(d, 2.5)), "hi": float(np.percentile(d, 97.5)), "p": float(p)}


def boot2_all_scenes(x, y, mask, labels, B: int = B_DEFAULT) -> dict:
    """Diagnostic D4_all_scenes (reading 3): every scene of the root is resampled (the stream of boot2), the statistic is the median over the changed items of the drawn scenes, a resample with none is skipped and counted."""
    x, y, mask = np.asarray(x, float), np.asarray(y, float), np.asarray(mask, bool)
    g = FS._groups(labels)
    rng = np.random.default_rng(0)
    d, skipped = [], 0
    for _ in range(B):
        idx = np.concatenate([g[i] for i in rng.integers(0, len(g), len(g))])
        m = mask[idx]
        if not m.any():
            skipped += 1
            continue
        d.append(np.median(x[idx][m]) - np.median(y[idx][m]))
    d = np.array(d)
    if not mask.any() or not len(d):
        return {"n": int(mask.sum()), "point": float("nan"), "lo": float("nan"), "hi": float("nan"), "skipped": skipped}
    return {"n": int(mask.sum()), "point": float(np.median(x[mask]) - np.median(y[mask])), "lo": float(np.percentile(d, 2.5)), "hi": float(np.percentile(d, 97.5)), "skipped": skipped}


def p90(x) -> float:
    return float(np.percentile(np.asarray(x, float), 90))


def share_le(limit: float):
    """A statistic for boot1 / boot2: the share of errors within `limit` percent (inclusive)."""
    return lambda x: float(np.mean(np.asarray(x, float) <= limit))


# ------------------------------------------------------------------------------------------------------------------------------ item and plate arrays, absolute estimates (3.6)
def ape_col(items: pd.DataFrame, arm: str) -> np.ndarray:
    return ape_of(items[f"V_{arm}"].to_numpy(float), items["V_g"].to_numpy(float))


def signed_col(items: pd.DataFrame, arm: str) -> np.ndarray:
    return signed_of(items[f"V_{arm}"].to_numpy(float), items["V_g"].to_numpy(float))


def absolute_items(items: pd.DataFrame, arm: str, B: int, label_col: str = "scene") -> dict:
    """3.6 for one arm on a set of scored items: median strict error and median signed error of the found items with intervals, missed share, share within 10 and 20 %, mean (unbounded and capped at 100), 90th percentile."""
    ape, sg = ape_col(items, arm), signed_col(items, arm)
    found = items["found"].to_numpy(int) == 1
    lab = items[label_col].to_numpy(object)
    return {"n_items": int(len(ape)), "n_scenes": int(len(set(items["scene"]))), "n_found": int(found.sum()), "median_ape": single(ape, lab, np.median, B),
            "median_signed_found": single(sg[found], lab[found], np.median, B), "missed_share": float(1 - found.mean()) if len(found) else float("nan"),
            "share_le_10": float(np.mean(ape <= 10.0)) if len(ape) else float("nan"), "share_le_20": float(np.mean(ape <= 20.0)) if len(ape) else float("nan"),
            "mean_ape": float(np.mean(ape)) if len(ape) else float("nan"), "mean_ape_cap100": float(np.mean(np.minimum(ape, 100.0))) if len(ape) else float("nan"),
            "p90_ape": float(np.percentile(ape, 90)) if len(ape) else float("nan")}


def absolute_plates(plates: pd.DataFrame, arm: str, B: int) -> dict:
    """The per-plate total volume error of one arm (M7): median with interval, median signed, mean."""
    e, s = plates[f"E_{arm}"].to_numpy(float), plates[f"S_{arm}"].to_numpy(float)
    lab = plates["scene"].to_numpy(object)
    return {"n_plates": int(len(e)), "median_ape": single(e, lab, np.median, B), "median_signed": float(np.median(s)) if len(s) else float("nan"), "mean_ape": float(np.mean(e)) if len(e) else float("nan")}


def contrast_items(items: pd.DataFrame, b: str, a: str, mask=None, label_col: str = "scene", stat=np.median, B: int = B_DEFAULT) -> dict:
    """Arm b minus arm a on the (masked) scored items, scenes (or the label column) resampled jointly; plus the median of the item differences and the shares improved / worse."""
    m = np.ones(len(items), bool) if mask is None else np.asarray(mask, bool)
    x, y = ape_col(items, b)[m], ape_col(items, a)[m]
    d = paired(x, y, items[label_col].to_numpy(object)[m], stat, B)
    if len(x):
        d.update({"median_of_item_diffs": float(np.median(x - y)), "share_improved": float(np.mean(x < y)), "share_worse": float(np.mean(x > y))})
    return d


def contrast_plates(plates: pd.DataFrame, b: str, a: str, mask=None, stat=np.median, B: int = B_DEFAULT) -> dict:
    m = np.ones(len(plates), bool) if mask is None else np.asarray(mask, bool)
    return paired(plates[f"E_{b}"].to_numpy(float)[m], plates[f"E_{a}"].to_numpy(float)[m], plates["scene"].to_numpy(object)[m], stat, B)


def cap_worse(items: pd.DataFrame, arm: str) -> dict:
    """7.3 flag 5 input: among the changed found items of a capped arm, how many are more than 10 points worse than under the arm without the cap (stage 4's comparison, with its tolerance)."""
    base = CAP_ARMS[arm]
    chg = items[f"chg_{arm}"].to_numpy(bool)
    x, y = ape_col(items, arm), ape_col(items, base)
    n = int(chg.sum())
    w = int(((x - y) > WORSE_PP + TOL)[chg].sum())
    share = (w / n) if n else 0.0
    return {"n_changed": n, "n_worse10": w, "share": share, "limit": WORSE_SHARE, "holds": bool(share > WORSE_SHARE + TOL)}


# ------------------------------------------------------------------------------------------------------------------------------ the consensus over three captures (2.2, 3.1)
def _aligned(dfs, key=("scene", "gid")):
    k0 = list(zip(*[dfs[0][c] for c in key]))
    for d in dfs[1:]:
        if list(zip(*[d[c] for c in key])) != k0:
            _fail("the captures do not hold the same scored items (a consensus needs the same (scene, gid) rows in every capture)")
    return k0


def consensus_items(dfs: list, arms=ARM_ORDER, how: str = "median") -> pd.DataFrame:
    """The consensus volume of every scored item under every arm: the median over the captures of the item's volume under the arm (a missed item has volume 0, a crashed cell too); `how` = 'mean' gives the
    mean (two captures: the median is their mean).  Items are identified by (scene, gid) and their truth must be identical."""
    _aligned(dfs)
    for d in dfs[1:]:
        if not np.allclose(d["V_g"].to_numpy(float), dfs[0]["V_g"].to_numpy(float), rtol=0, atol=1e-9):
            _fail("the true volume of a scored item differs between captures")
    out = dfs[0][["scene", "gid", "V_g", "family", "found"]].copy()
    f = np.median if how == "median" else np.mean
    for arm in arms:
        out[f"C_{arm}"] = f(np.stack([d[f"V_{arm}"].to_numpy(float) for d in dfs], axis=1), axis=1)
    out["found_all"] = np.all(np.stack([d["found"].to_numpy(int) == 1 for d in dfs], axis=1), axis=1)
    return out


def consensus_plates(pls: list, arms=ARM_ORDER, how: str = "median") -> pd.DataFrame:
    """The consensus of a plate total: the median of the captures' plate totals (a crashed cell counts 0)."""
    _aligned(pls, key=("scene",))
    out = pls[0][["scene", "true_total"]].copy()
    f = np.median if how == "median" else np.mean
    for arm in arms:
        out[f"CT_{arm}"] = f(np.stack([p[f"T_{arm}"].to_numpy(float) for p in pls], axis=1), axis=1)
        out[f"CE_{arm}"] = ape_of(out[f"CT_{arm}"], out["true_total"])
    return out


def contrast_consensus(cons: pd.DataFrame, items1: pd.DataFrame, arm: str, B: int, label_col: str = "scene") -> dict:
    """The consensus of an arm minus capture 1 of the same arm (D6, D9): median item error, paired by boot2."""
    x, y = ape_of(cons[f"C_{arm}"], cons["V_g"]), ape_col(items1, arm)
    return paired(x, y, cons[label_col].to_numpy(object), np.median, B)


# ------------------------------------------------------------------------------------------------------------------------------ labels (7.1, 7.2)
def base_label(s: str) -> str:
    """A label without the sentence 'below the 1-point threshold ...' (reading 7)."""
    s = str(s)
    i = s.find(" below the 1-point threshold")
    return s[:i] if i >= 0 else s


def label_h1(d: dict) -> str:
    """7.1: SUPPORTED iff U < 0; NOT SUPPORTED iff L > -2.0; INCONCLUSIVE otherwise; a SUPPORTED change smaller than 1 point carries the sentence."""
    lo, hi, pt = d["lo"], d["hi"], d["point"]
    if not (np.isfinite(lo) and np.isfinite(hi) and np.isfinite(pt)):
        return "NOT TESTED"
    if hi < 0:
        return "SUPPORTED" + (" below the 1-point threshold" if abs(pt) < SMALL_CHANGE else "")
    if lo > NOT_SUPPORTED_MARGIN:
        return "NOT SUPPORTED"
    return "INCONCLUSIVE"


def label_upper(d: dict) -> str:
    """R6: SUPPORTED if U < 0, NOT SHOWN otherwise."""
    return "SUPPORTED" if (np.isfinite(d["hi"]) and d["hi"] < 0) else "NOT SHOWN"


def label_holm(adj_p: float, point: float, tested: bool = True) -> str:
    """7.2 for HA1 to HA5: SUPPORTED if the Holm-adjusted p < 0.05 and the point estimate < 0; REVERSED if adjusted p < 0.05 and the point estimate > 0; NOT SHOWN otherwise; NOT TESTED if not tested."""
    if not tested:
        return "NOT TESTED"
    if adj_p < ALPHA and point < 0:
        return "SUPPORTED"
    if adj_p < ALPHA and point > 0:
        return "REVERSED"
    return "NOT SHOWN"


def evaluate_hypotheses(res: dict, n_scenes: int) -> dict:
    """The hypotheses of the table HYPOTHESES from the contrast results `res` {id: boot2 dict (+ n_changed_found for D4)}: H1 (unadjusted), HA1 to HA5 (one Holm family of five, an untested one with p = 1,
    frozen_score.holm), R6.  Returns {id: {label, point, lo, hi, p, p_holm, ...}}."""
    out: dict = {}
    fam: dict = {}
    for h in HYPOTHESES:
        d = res.get(h["contrast"])
        if d is None:
            out[h["id"]] = {"label": "NOT TESTED", "contrast": h["contrast"], "reason": "contrast not computed"}
            if h["rule"] == "holm":
                fam[h["id"]] = 1.0
            continue
        n = d.get("n_changed_found", d.get("n", 0))
        tested = bool(np.isfinite(d["p"]) and n >= h.get("min_n", 1))
        rec = {"contrast": h["contrast"], "text": h["text"], "n": d.get("n"), "point": d["point"], "lo": d["lo"], "hi": d["hi"], "p": d["p"], "tested": tested}
        if "min_n" in h:
            rec["n_changed_found"] = n
            rec["min_n"] = h["min_n"]
        if h["rule"] == "h1":
            rec["label"] = label_h1(d)
        elif h["rule"] == "upper":
            rec["label"] = label_upper(d)
        else:
            fam[h["id"]] = d["p"] if tested else 1.0
        out[h["id"]] = rec
    if fam:
        adj = FS.holm(fam)
        for hid, p_adj in adj.items():
            rec = out[hid]
            rec["p_used"] = fam[hid]
            rec["p_holm"] = p_adj
            if rec.get("label") != "NOT TESTED" or "point" in rec:
                rec["label"] = label_holm(p_adj, rec.get("point", float("nan")), bool(rec.get("tested", False)))
    out["N_scenes"] = n_scenes
    return out


def replication(published: dict, first_test: dict) -> dict:
    """4.1 R1 to R5: the first test's H1, H2, H3a, H4, H5 on the new plates of root main as the unchanged scorer printed them (summary.json, hypotheses), and the word REPLICATED when the label equals the first test's."""
    out = {}
    ph, fh = published.get("hypotheses", {}), first_test.get("hypotheses", {})
    for rid, hid in REPLICATION:
        d, f = ph.get(hid), fh.get(hid)
        if d is None or f is None:
            out[rid] = {"first_test_id": hid, "label": "NOT TESTED" if d is None else d.get("label"), "first_test_label": None if f is None else f.get("label"), "replicated": None}
            continue
        out[rid] = {"first_test_id": hid, "label": d["label"], "first_test_label": f["label"], "replicated": bool(base_label(d["label"]) == base_label(f["label"])),
                    "word": "REPLICATED" if base_label(d["label"]) == base_label(f["label"]) else "NOT REPLICATED",
                    **{k: d[k] for k in ("point", "lo", "hi", "p", "p_holm") if k in d}}
    return out


# ------------------------------------------------------------------------------------------------------------------------------ harm flags (7.3) and what ships (7.4)
class Ctx:
    """The data every computation reads: the joined roots by role (stages 1 and 2 done), B, the memo of paired intervals (a contrast that is a flag and a hypothesis is bootstrapped once)."""

    def __init__(self, roles: dict, B: int = B_DEFAULT, prior=None, hold=None, published=None, first_test=None):
        self.J, self.B, self.prior, self.hold, self.published, self.first_test = roles, B, prior, hold or [], published or {}, first_test or {}
        self.memo: dict = {}

    def items(self, role):
        return self.J[role].items

    def plates(self, role):
        return self.J[role].plates

    def has(self, role) -> bool:
        return role in self.J

    def cached(self, key, fn):
        if key not in self.memo:
            self.memo[key] = fn()
        return self.memo[key]


def mask_of(items: pd.DataFrame, pop: str, arm: str | None = None) -> np.ndarray:
    """The population masks of the tables: all, big (true volume >= 80 mL), changed (the found items the capped arm changes)."""
    if pop == "all":
        return np.ones(len(items), bool)
    if pop == "big":
        return items["V_g"].to_numpy(float) >= BIG_ML
    if pop == "changed":
        return items[f"chg_{arm}"].to_numpy(bool)
    raise ValueError(pop)


def paired_vs_r0(ctx: Ctx, role: str, arm: str, kind: str, pop: str) -> dict:
    """The paired comparison of an arm with R0 behind flags 1 to 4 (memoised)."""
    def run():
        if kind == "item":
            it = ctx.items(role)
            return contrast_items(it, arm, "R0", mask_of(it, pop), B=ctx.B)
        return contrast_plates(ctx.plates(role), arm, "R0", B=ctx.B)
    return ctx.cached(("vs_r0", role, arm, kind, pop), run)


def evaluate_flags(ctx: Ctx) -> dict:
    """7.3: for each arm of FLAG_ARMS the five flags of the table FLAGS (flag 5 for arms with the cap only)."""
    out = {}
    for arm in FLAG_ARMS:
        rec = {}
        for fl in FLAGS:
            if fl["role"] not in ctx.J:
                rec[fl["n"]] = {"evaluated": False, "holds": None, "reason": f"no root with the role {fl['role']}"}
                continue
            if fl["kind"] == "worse":
                if arm not in CAP_ARMS:
                    rec[fl["n"]] = {"evaluated": False, "applies": False, "holds": False}
                    continue
                rec[fl["n"]] = {"evaluated": True, "applies": True, **cap_worse(ctx.items(fl["role"]), arm)}
                continue
            d = paired_vs_r0(ctx, fl["role"], arm, fl["kind"], fl["pop"])
            rec[fl["n"]] = {"evaluated": True, "n": d.get("n"), "point": d["point"], "lo": d["lo"], "hi": d["hi"], "holds": bool(np.isfinite(d["lo"]) and d["lo"] > 0)}
        rec["flagged"] = [n for n in sorted(k for k in rec if isinstance(k, int)) if rec[n].get("holds")]
        out[arm] = rec
    return out


def ship_decision(h1_label: str, flags: dict, hyp: dict, medians: dict, consensus_flags: dict | None = None) -> dict:
    """7.4.  H1 SUPPORTED and no flag of T2(C1): FROZEN-2.  Anything else: the component rule - C1 admitted iff HA1 is SUPPORTED and C1 has none of the flags 1 to 4, C2 likewise with HA2; ship the chain with the admitted
    arm of the lower point estimate of the median strict item error (exact tie: C1), FROZEN-1 if none is admitted; the cap is never added.  Three captures are recommended iff HA5 is SUPPORTED and the consensus has neither
    flag 1 nor flag 4 against the single capture (consensus_flags = {1: holds, 4: holds})."""
    rec = {"rule": "7.4"}
    t2_flags = flags.get("T2_C1", {}).get("flagged", [])
    if str(h1_label).startswith("SUPPORTED") and not t2_flags:
        rec.update({"ships": "FROZEN-2", "arm": "T2_C1", "reason": "H1 SUPPORTED and no flag of T2(C1)"})
    else:
        admitted = {}
        for arm, hid in SHIP_COMPONENTS:
            f = flags.get(arm, {})
            admitted[arm] = bool(hyp.get(hid, {}).get("label") == "SUPPORTED" and not any(n in f.get("flagged", []) for n in (1, 2, 3, 4)))
        cands = [a for a, _ in SHIP_COMPONENTS if admitted[a]]
        rec["admitted"] = admitted
        if not cands:
            rec.update({"ships": "FROZEN-1", "arm": "R0", "reason": "component rule: no arm admitted"})
        else:
            best = cands[0]
            for a in cands[1:]:
                if medians[a] < medians[best]:                                   # exact tie keeps the first of SHIP_COMPONENTS: C1
                    best = a
            rec.update({"ships": f"chain with {best}", "arm": best, "reason": "component rule: admitted arm with the lower median strict item error (tie: C1)"})
    cf = consensus_flags or {}
    rec["three_captures_recommended"] = bool(hyp.get("HA5", {}).get("label") == "SUPPORTED" and not cf.get(1, False) and not cf.get(4, False))
    rec["t2_c1_flags"] = t2_flags
    return rec
