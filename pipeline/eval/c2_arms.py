"""c2_arms: the ARM SCORER of the second sealed plate test (CONFIRM-2; confirm2/CONFIRM2_PREREG_V3.md, sha256 6ae16fb62328cb60cd346d9355104fb082e333d866c3a711866d30ebcdfd314b, and the planner's decisions for version 4 that the hand-off
file STATUS_arms.md records).  New file; nothing of the 810 files of the CONFIRM-1 seal and no committed development module is edited.

It implements sections 2 to 5 and 7 of the pre-registration for the volume arms that are arithmetic on the three volumes of each kept item of arm FROZEN1 (the chain's own volume, the forced carve, plane closing) and
nothing else: R0, CV, C2, C1, T2(C1), T2(C2) (and T2(R0) for row S19), the contrasts D1 to D9 (D6t for X = T2(C1) and X = R0), the hypotheses and their labels, the companion H1-F, the harm flags, the ship rule and the capture
recommendation, the replication rows R1 to R6, the sensitivity rows S1 to S17 and S19.  The chain arms are the unchanged scorer's (`eval.frozen_score`), whose published rows and summary this program only reads.

    python -m eval.c2_arms layout      --base BASE [--tv-base TV] [--roots a,b,..] [--scene-list L] [--no-replay a,b] --out roots.json   the roots file of the sealed layout (no data is read)
    python -m eval.c2_arms identity    --roots roots.json --out IDENTITY_DIR [--seal SEAL2.json] [--prior prior_table.csv] [--repair-record R.json]
                                       STAGE 1 (3.7): prints the status of every root (PASSED, or FAILED stage 1 with its consequence) and ids only, never a volume, name or error; the status is PASSED, FALLBACK (more than
                                       floor(0.02 n) and at most floor(0.10 n) failed plates) or NOT TESTED; exit 0 every root PASSED, 2 a root proceeds with the fallback or is NOT TESTED, 1 refused
    python -m eval.c2_arms score       --roots roots.json --identity IDENTITY_DIR --out OUT --prior prior_table.csv --first-test summary.json --hold-list hold_families.txt [--seal SEAL2.json] [--boot 10000] [--repair-record R.json] [--seeds 100]
                                       STAGE 2: refuses unless stage 1's record exists for every root that has a replay, applies each root's status itself (no option accepts a root), refuses if OUT exists (no force option);
                                       writes the joined rows, summary_arms.json, summary_arms.md
    python -m eval.c2_arms run         --roots roots.json --identity-out IDENTITY_DIR --out OUT --prior prior_table.csv --first-test summary.json [--hold-list ..] [--seal ..] [--boot 10000] [--seeds 100]
                                       stage 1 for every root and, if every root PASSED outright, stage 2 at once; otherwise it stops after stage 1 (exit 2) and stage 2 is the second command of a person (`score`)
    python -m eval.c2_arms tables      --out OUT                                                      the per-root and consensus tables from OUT/summary_arms.json (refuses to overwrite)
    python -m eval.c2_arms verify-rows --roots roots.json                                              recomputes rows.sha256 (the run tree of the chain root), tv.sha256 (the replay's files) and reads the manifest's sealed_mode.exit of every root

The roots file: {"<name>": {"role": "main|sensor_nom|sensor_high|rep2|rep3|s9 (default: the name)", "score_dir": dir with rows_items.csv, rows_scenes.csv, summary.json, "tv_rows": the replay's rows.csv,
"tv_manifest": its manifest.json, "tv_record": its tv.sha256 or null, "hash_root": the chain root whose runs/ tree rows.sha256 hashes or null, "runs_dir": <root>/runs/FROZEN1 (R0 of a kept item that is no row, calories),
"scene_list": a list of scene ids or of `set<TAB>scan dir` lines or null}}.

Everything that carries a hypothesis, a contrast, a flag, an arm or a sensitivity row is an entry of a TABLE below (ARMS, CAP_ARMS, CONTRASTS, HYPOTHESES, FLAGS, SENSITIVITY): data, not control flow.  Each definition
lives in one function.  Statistics: `frozen_score.boot1` / `boot2` / `holm` imported and called unchanged for every registered interval and p-value; the bootstrap code of this file is the seeded copy of boot2 that row S16 needs
(`boot2_seeded`), the all-scenes frame of D4 and F3 (`boot2_all_scenes`, 3.5) and the chunked family bootstrap of H1-F (`boot2_clusters`), all tested equal to boot2's draws.  The cap T2 is computed by the committed
`eval.fullplates_thin` (its class, its name normalisation, its size conditions, its cap), whose sha256 and that of the frozen prior table are checked at start-up.  The readings of the pre-registration where it is silent are
numbered READINGS below and are written to summary_arms.json.
"""
from __future__ import annotations

import argparse
import functools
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
W_PLANE = 0.75                                                                                   # 2.2: C1 = exp(0.75 ln F(v_plane) + 0.25 ln F(CV)), CV the forced carve or, where it could not be computed, the plane volume
ARM_NAME, CAPTURE = "FROZEN1", "T2"
ID_RTOL, PLATE_RTOL, ID_ATOL = 1e-6, 1e-6, 1e-12                                                 # 3.7 stage 1: item and plate identity to 1e-6 relative
MEDIAN_ATOL = 1e-9                                                                               # 3.7 stage 1: the median of R0 equals the published one to 1e-9
PASS_PERCENT, FALLBACK_PERCENT = 2, 10                                                            # 3.7: at most floor(0.02 n) failed plates: the root passes; up to floor(0.10 n): it proceeds with the fallback
FAIL_STOP = PASS_PERCENT / 100.0                                                                 # 3.7: the pass limit as a fraction (the limits themselves are integers: stage1_limits)
FALLBACK_STOP = FALLBACK_PERCENT / 100.0
MIN_CHANGED_SCENES = 8                                                                           # 4.1 HA3: from at least 8 scenes
H1F_FACTOR, H1F_CHUNK = 100, 4096                                                                # 7.1b: B = 1 000 000 = 100 x the registered B of 10 000; the draws are made 4096 replicates at a time
SMALL_SENTENCE = "below the 1-point threshold of `docs/LOW_RING.md` 0.9"                          # 7.1
MIN_CHANGED = 20                                                                                 # 4.1 HA3: at least 20 changed found items
BIG_ML = 80.0                                                                                    # 7.3 flag 3: items of 80 mL and above (true volume)
ALPHA = 0.05
NOT_SUPPORTED_MARGIN = -2.0                                                                      # 7.1: NOT SUPPORTED iff L > -2.0
SMALL_CHANGE = 1.0                                                                               # 7.1: a SUPPORTED change below 1 point carries the sentence
WORSE_PP, WORSE_SHARE, TOL = FT.WORSE_PP, FT.WORSE_SHARE_MAX, FT.TOL                              # 7.3 flag 5: 10 points, 25 %, tolerance 1e-9 (stage 4's own constants and comparisons)
SEEDS_100 = tuple(range(20270001, 20270101))                                                     # row S16: the 100 further seeds of the development stages
BANDS = ((0.0, 10.0, "below 10 mL"), (10.0, 20.0, "10 to 20 mL"), (20.0, 80.0, "20 to 80 mL"), (80.0, math.inf, "80 mL and above"))      # row S5; an edge goes to the upper band
ROLES = ("main", "sensor_nom", "sensor_high", "rep2", "rep3", "s9")                                # 2.1: no root e2only in the second test (S10 is not used)
CRASH_FREE_STATUS = ("ok", "infra_rerun_ok")                                             # R13 (3.1, 8.4): a chain cell is crashed when its published scene status is neither
REQUIRED_ROLES = ("main", "sensor_nom", "rep2", "rep3")                                           # what the registered quantities need (D1 to D9, flag 2)
CONSENSUS_ROLES = ("main", "rep2", "rep3")                                                       # captures 1, 2, 3
BASE_ARM_IDS = ("R0", "CV", "C2", "C1")

# ------------------------------------------------------------------------------------------------------------------------------ the tables (data)
ARMS = {                                                                                         # id -> (label, definition text of 2.2)
    "R0": ("R0 = FROZEN-1", "v_stock, the chain's own volume (unfloored)"),
    "CV": ("CV", "v_carve, the forced carve (unfloored); where it fell back it equals v_plane"),
    "C2": ("C2", "v_plane, plane closing (unfloored); v_plane := v_env where the replay stores none and the envelope is not above 0 (amendment A1)"),
    "C1": ("C1", "exp(0.75 ln F(v_plane) + 0.25 ln F(CV)), CV = the forced carve volume v_carve, or the plane volume where the carve could not be computed (2.2), F(v) = max(v, 1 mL) (eval.voldial_r2a.log_blend)"),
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
    {"id": "D6t", "b": "T2_C1", "a": "T2_C1", "kind": "cons_plate", "role": "main", "text": "consensus of the plate totals of T2(C1) (median of the three plate totals) - plate total of T2(C1) at capture 1, median per-plate total volume error (7.4)", "registered": False},
    {"id": "D6t_R0", "b": "R0", "a": "R0", "kind": "cons_plate", "role": "main", "text": "the same for X = R0 (the shipped volume): consensus plate total - plate total at capture 1 (7.4)", "registered": False},
    {"id": "D8", "b": "T2_C1", "a": "R0", "kind": "kcal_plate", "role": "main", "path": "K", "text": "T2(C1) - R0, median per-plate calorie error, path K (descriptive)", "registered": False},
    {"id": "D8e", "b": "T2_C1", "a": "R0", "kind": "kcal_plate", "role": "main", "path": "E", "text": "T2(C1) - R0, median per-plate calorie error, path E (descriptive)", "registered": False},
    {"id": "D8_nom", "b": "T2_C1", "a": "R0", "kind": "kcal_plate", "role": "sensor_nom", "path": "K", "text": "the same as D8 under lidar_v3b nominal (root v3b_nom; descriptive)", "registered": False},
    {"id": "D8e_nom", "b": "T2_C1", "a": "R0", "kind": "kcal_plate", "role": "sensor_nom", "path": "E", "text": "the same as D8e under lidar_v3b nominal (root v3b_nom; descriptive)", "registered": False},
)
HYPOTHESES = (                                                                                   # 4.1, 4.2, 7.1, 7.2
    {"id": "H1", "contrast": "D1", "rule": "h1", "family": None, "text": "FROZEN-2 has a lower median per-item volume error than FROZEN-1"},
    {"id": "HA1", "contrast": "D2", "rule": "holm", "family": "HA", "text": "the blend alone is better than the shipped volume"},
    {"id": "HA2", "contrast": "D3", "rule": "holm", "family": "HA", "text": "plane closing alone is better than the shipped volume"},
    {"id": "HA3", "contrast": "D4", "rule": "holm", "family": "HA", "min_n": MIN_CHANGED, "min_scenes": MIN_CHANGED_SCENES, "text": "the cap lowers the error of the items it changes"},
    {"id": "HA4", "contrast": "D5", "rule": "holm", "family": "HA", "text": "FROZEN-2 has a lower per-plate total volume error"},
    {"id": "HA5", "contrast": "D6", "rule": "holm", "family": "HA", "text": "three captures are better than one, for FROZEN-2's volume"},
    {"id": "R6", "contrast": "D9", "rule": "upper", "family": None, "text": "three captures are better than one, for FROZEN-1 (docs/VAL_REPEAT.md 8.2)"},
)
FIRST_TEST_NAMES = {"H1": "FH1", "H2": "FH2", "H3a": "FH3a", "H4": "FH4", "H5": "FH5"}              # version 5, 4.1: the first test's hypotheses as they are written here (its H3b is not replicated)
REPLICATION = (("R1", "H1"), ("R2", "H2"), ("R3", "H3a"), ("R4", "H4"), ("R5", "H5"))           # 4.1: the first test's H1, H2, H3a, H4, H5 on root main, from the unchanged scorer's summary.json
FLAGS = (                                                                                        # 7.3; "pop": the population of the paired comparison with R0; cap_only: arms with the cap only
    {"n": 1, "role": "main", "pop": "all", "kind": "item", "text": "median strict item error, root main: L > 0"},
    {"n": 2, "role": "sensor_nom", "pop": "all", "kind": "item", "if_missing": "raised", "text": "the same under lidar_v3b nominal (root v3b_nom): L > 0"},
    {"n": 3, "role": "main", "pop": "big", "kind": "item", "text": "items of 80 mL and above (true volume), root main: L > 0"},
    {"n": 4, "role": "main", "pop": "all", "kind": "plate", "text": "median per-plate total volume error, root main: L > 0"},
    {"n": 5, "role": "main", "pop": "changed", "kind": "worse", "cap_only": True, "text": "(arms with the cap only) more than 25 % of the changed found items are more than 10 points worse than under the arm without the cap"},
)
FLAG_ARMS = ("T2_C1", "C1", "C2")                                                                # 7.3: evaluated and reported for T2(C1), C1 and C2 whatever the labels
SHIP_COMPONENTS = (("C1", "HA1"), ("C2", "HA2"))                                                 # 7.4 component rule: admitted iff the hypothesis is SUPPORTED and flags 1 to 4 are absent; exact tie: C1
READINGS = (
    "1. Fallback (2.2, 3.7): the unit is the kept chain item.  A kept item is SERVED when its replay row exists, passes the row identity verdict (the collector's "
    'identity_pass, or for an amendment-A1 row the stage-2 verdict of docs/FULL_PLATES_CHAIN.md 1.3) and its v_stock equals R0, the published volume (V_hat of a row item; the '
    "run file's volume of a kept item that is no row), to 1e-6 relative.  A found item that is not served takes the published V_hat in every arm.  A plate whose replay row "
    "count equals the chain's published n_items but whose total of v_stock differs from the published tot_v_ape (1e-6 relative) is a failed plate: none of its items is "
    "served.  The total of a plate under an arm is the sum of the arm's volume over its served kept items plus, when at least one kept item of the plate is not served, the "
    'published R0 total minus the v_stock of the served items (so that an item that is not served contributes its v_stock in every arm).  A plate with at least one item that '
    'is not served is a fallback plate (row S13 leaves these plates out); the bands of 3.7 decide what happens to a root (reading 13).',
    '2. Crashed cell: a plate with status pipeline_failure has no kept item and no replay row; every scored item is missed (volume 0, error 100) in every arm and the plate '
    'total is 0 (error 100); it passes stage 1.',
    '3. D4 (3.5, DECISIONS_3 item 1): all scenes of the root are resampled with the generator and seed of boot2 (default_rng(0)), the two medians are taken over the changed '
    'items the replicate holds, a replicate that holds none is skipped and counted, interval and p-value use the B_eff replicates that were not skipped.  The changed items '
    'are defined by the computation: found items for which the three conditions of the cap hold and A t / 10 < V_C1 (DECISIONS_3 item 2).  boot2 unchanged on the changed '
    'items alone is reported next to it as `diagnostic_changed_items_only` (not used for the label).',
    '4. S3 (version 4) gives family-clustered intervals for D2, D3, D6 and D9 only, B as the scene bootstrap, with the draws of frozen_score.boot2 and the family of each '
    'scored item as the cluster label (the clusters are the families that hold at least one scored item); D1 is not repeated (H1-F is its family form) and D4 and D5 are '
    'reported as not defined there (D5: a plate holds items of several families).',
    '5. Flag 3 population: scored items of root main with true volume >= 80 mL (an item at exactly 80 mL is in).  Flag 5: an item is more than 10 points worse when APE(arm) - '
    "APE(arm without the cap) > 10 + 1e-9; the flag holds when the share of such items among the changed found items is above 0.25 + 1e-9 (stage 4's comparisons); with fewer "
    'than 20 changed found items it does not apply and is not raised (reading 20).',
    '6. Labels: H1 SUPPORTED has precedence over NOT SUPPORTED when both conditions hold; no N < 100 rule (N is fixed at 200 and printed).  HA1 to HA5: REVERSED needs '
    'adjusted p < 0.05 and a point estimate above 0; a point estimate of exactly 0 is NOT SHOWN.  HA3 below 20 changed found items or from fewer than 8 scenes: NOT TESTED '
    '(reading 24), p = 1 in the Holm family of five, its descriptive interval is still printed.',
    "7. REPLICATED / NOT REPLICATED compares the label of R1 to R5 (the unchanged scorer's labels on root main) with the first test's label after removing the sentence 'below "
    "the 1-point threshold ...' from both.",
    "8. Mean error is reported both unbounded (mean_ape, as the development tables) and capped at 100 (mean_ape_cap100, as the first scorer's absolute table); shares within "
    '10 and 20 % are inclusive.',
    "9. Bands of S5: below 10, 10 to 20, 20 to 80, 80 and above (true volume, an edge goes to the upper band).  S6 uses the subsets of the first test's S3 to S6 (fresh / seen "
    "families, scenes without an old-pool mesh, convex / concave, recipe v1 / v2).  S8 counts every kept item that is no row as an extra (the chain's own extras and absorbed "
    'fragments are reported separately from rows_scenes).',
    '10. S16: the 100 seeds 20270001 to 20270100 of the development stages, the registered intervals D1 to D6 and D9, a seeded copy of boot2 (tested equal to boot2 at seed '
    '0); reported: how many intervals exclude 0, how many have an upper end below 0, the range of the two ends.',
    '11. The consensus (2.2) of an item is the median of its volume under the arm over the three captures (a missed item 0, a crashed cell 0); of a plate total the median of '
    'the three plate totals; an item is identified across captures by (scene, gid) and its truth must be identical.  Two-capture consensus (S12) is the mean of captures 1 and '
    '2 and of 1 and 3 (docs/VAL_REPEAT.md 8.4 (b)).',
    "12. Missing roots (8.4, DECISIONS_3 item 5) come from the roots file, which is the launcher's record: a root of the roles main, sensor_nom, sensor_high, rep2, rep3 that "
    'is listed without a replay is a root whose replay was not completed.  main without a replay: its arithmetic arms are NOT TESTED like those of a root whose stage 1 failed (version 5, 8.4); `score` refuses only when the roots file has no main.  sensor_nom without a replay: flag 2 counts as raised for '
    'every arm and S1 is reported as missing.  rep2 or rep3 without a replay (or not listed): HA5 is NOT TESTED with p = 1 in its Holm family, three captures are not '
    'recommended, D6 and the consensus rows that need them are reported as missing; R6 needs only R0 of the three chain runs and is NOT TESTED if one of the three chain runs '
    'is not listed.',
    '13. Stage 1 (3.7, DECISIONS_5 item 8): `identity` writes one record per root that has a replay with the status PASSED (at most floor(0.02 n) failed plates and the median '
    'of R0 equal), FALLBACK (more than floor(0.02 n) and at most floor(0.10 n) failed plates, median equal: the root proceeds with the fallback) or NOT TESTED (more than '
    'floor(0.10 n) failed plates, or the median of R0 differs); the limits are integers (2 n // 100 and 10 n // 100).  `score` reads the records and applies the status '
    'itself: there is no --accept-fallback.  A NOT TESTED root is carried like a root without a replay (R0 = the published volumes): its arithmetic arms and everything that '
    'reads them are NOT TESTED or missing with the effects of 8.4.  `identity` never overwrites a record.  The one optional repair is declared by --repair-record (commit, '
    'sha256 of the repaired c2_arms.py, cause, failing plate ids, line of the text): stage 1 then runs again for every root into a NEW directory and `score` requires the same '
    'record.  `identity` logs the status and ids only (no volume, name or error); the record file holds the recomputed and the published median of R0 because the comparison '
    'needs both.  Exit code of `identity`: 0 every root PASSED, 2 a root is FALLBACK or NOT TESTED, 1 refused.',
    '14. Capture recommendation (7.4, DECISIONS_5 item 11): three captures are recommended iff, for the arm that ships, the consensus lowers the median item error (HA5 '
    'SUPPORTED when FROZEN-2 ships, R6 SUPPORTED when FROZEN-1 ships; for C1 and C2 no test is registered and none is recommended) and the interval of D6t for that arm (X = '
    'T2(C1), X = R0; the consensus plate total minus the plate total of capture 1, median per-plate total volume error) does not lie wholly above 0 (lo > 0 does not hold).  '
    'D6t not available (a capture missing or NOT TESTED) or nothing decided (H1 NOT TESTED): not recommended.  D6p of the earlier draft is D6t.',
    '15. S12: the median signed error of a consensus is taken over the items found in at least 2 of 3 captures (both captures of a two-capture mean, version 7: an item found in one of the two captures has half its volume but does not count as found).',
    "16. The calorie read-outs D8, D8e and S17 are eval.fullplates_kcal.score_cell on a cell (ArmCell) that takes the arm scorer's own volumes (amendment A1, the fallback of "
    "2.2) instead of the development convention of Cell.__init__; the kept items are those of the run JSON (runs/FROZEN1) joined with the replay's rows; a kept item that has "
    "no replay row or is not served takes its v_stock (published volume) in every arm.  S17's conversion factor is mass_volume_ml / v_stock by gate path (median); names "
    'priced differently between roots = names whose set of per-100-g calorie values (nutrition_per_100g.kcal of the run JSON) differs between two roots.',
    "17. The joined rows carry asset_id and true_mass_g only when the roots file's scene list names the scan directories (`set<TAB>scan dir` lines): they are read from "
    "gt.json with the unchanged scorer's load_gt; otherwise the columns are empty.  Calories of path K per arm are given for the six arms of eval.fullplates_kcal (R0, CV, C2, "
    'C1, T2_C1, T2_C2).',
    "18. sealed_mode.exit (DECISIONS_5): the replay's manifest field is read before any replay row is read (verify-rows, identity, score); (version 6: a code other than 0 is recorded and decides nothing, 8.4) a block without the code, "
    'or a sealed_mode block without the exit decision, refuses the root; a manifest without any sealed_mode block (version 5, planner: refused in a sealed layout) is refused unless --allow-development-replay is given, and the identity '
    'record says that the field is absent.',
    '19. No root e2only exists in the second test (2.1): the role is gone, S10 is not used (5).',
    '20. Section 7.3 and 3.5: flag 3 (F3) takes its interval from the all-scenes frame (boot2_all_scenes: all scenes of root main resampled with default_rng(0), medians over '
    "the items of 80 mL and above the resample holds, empty resamples skipped and counted, interval and p from the B' draws not skipped); flags 1, 2 and 4 are boot2 on all "
    'items or plates.  A flag whose interval is not finite counts as raised (cannot be evaluated, 7.4).  Flag 5 applies with at least 20 changed found items (MIN_CHANGED) and '
    'is then raised when more than 25 % of them are more than 10 points worse; the count, the share and the items are in the record.',
    '21. H1-F (7.1b): B = 100 x the registered B of the scene bootstrap (1 000 000 at B = 10 000; fewer at the smaller B of the tests), default_rng(0) created afresh, one '
    'rng.integers(0, 27, 27) draw of clusters per replicate taken 4096 replicates at a time (the same stream as one call per replicate: tested equal to the plain algorithm), '
    "percentiles 2.5 and 97.5, p from all B replicates; the clusters are the values of the column `family` of root main's scored items.  The summary carries L_F, U_F, the "
    "label SUPPORTED-F / NOT SHOWN-F, the line 'families as units: ...' and the fixed sentence of the pair (hypotheses.H1.h1f and .pair).",
    "22. Replication rows (7.2): the first test's estimate and interval are the published summary's (first_test file, read as data); SE = half-width / 1.96; the 95 % interval "
    "of the difference is point +- 1.96 SE_diff and 'includes 0' is inclusive.  A row whose estimate or interval is missing on either side prints the label comparison only "
    '(no word).  The labels of R1 to R5 are compared after removing the 1-point sentence.',
    "23. `label` is the bare label (the rules compare it); `label_printed` is the label followed by 'with k plates on the fallback' when a root it reads proceeds with the "
    'fallback (k = its failed plates; several roots: each named); H1, HA1 to HA4 and flags 1, 3, 4 and 5 read main, flag 2 reads v3b_nom, HA5 reads main, rep2 and rep3; R6 '
    'reads R0 only and carries no note.',
    '24. HA3 is tested only with at least 20 changed found items from at least 8 distinct scenes (n_changed_scenes counts the scenes of the changed found items), otherwise '
    'NOT TESTED with p = 1 in the family of five; an item on the fallback is not a changed item (the change is defined on served rows); the Holm rank and threshold alpha / (5 '
    '- rank + 1) of each member are in its record.',
    "25. R0 (decision 1 of the planner, version 4): R0 is the scorer's published volume: V_hat for a row item, and for a kept item that is no row the run file's "
    "volume_pipeline_ml (else volume_ml: M4).  The replay's v_stock is compared with it in stage 1 (1e-6 relative; also for kept items that are no rows) and used for nothing "
    'else; a kept item that is not served takes R0 in every arm.  The plate total of R0 is the sum of R0 over the served kept items plus the published total minus that sum on '
    'a fallback plate.  The median of R0 is recomputed from the published volumes before any fallback.  `identity` and `score` refuse a root without run JSON; a replay row '
    "whose kept item is not in the run JSON is refused.  On the development rows (no run table in the unit tests) a non-row item's v_stock stands in and every number is "
    'bitwise the earlier one.',
    '26. `run` (decision 2 of the planner, version 4): stage 1 for every root that has a replay into --identity-out; if every root PASSED outright stage 2 follows in the same '
    "command; otherwise it stops after stage 1 (exit 2, nothing of any arm printed) and stage 2 is the person's second command `score` (after the optional repair, with "
    '`identity --repair-record` into a new directory when it was repaired).  The registered fixed sentence of 7.1b for a family interval that does not lie wholly below 0 is '
    "printed word for word as version 5 gives it: the clause is always 'does not lie wholly below 0'.",
    "27. S12b: D6 and D9 on the items found in all three captures (found_all of the consensus table), the first scorer's boot2 on the rows of that stratum.  S13 is computed "
    'for main (D1 to D5 without its fallback plates, also when there are none), for every other root with k > 0 plates on the fallback (its suite without them) and for D6 and '
    'D9 without the plates that fell back in any capture; it decides nothing.',
    '28. D6t of X = R0 needs only the published rows of the chain for the three captures (version 5, 8.4: NOT TESTED only if the scorer of rep2 or rep3 published no rows; main NOT TESTED does '
    'not remove it, decision 6 of the planner); D8, D8e and S17 are also computed for v3b_nom (contrasts D8_nom, D8e_nom; KCAL_SCORE_ROLES).  A plate of rows_scenes.csv '
    'without a scored ground-truth item is not counted among the plates (2.4) and its replay rows are dropped; the ids are in facts.plates_without_scored_item.',
    '29. Main NOT TESTED (stage 1, 8.4): every flag, also F2 which reads v3b_nom, is NOT TESTED and counts as raised; H1-F is NOT TESTED with H1; R1 to R5 (the unchanged '
    "scorer's labels), R6 (R0 of the chain's runs) and D9 are still printed.  A root with a replay that is missing from the roots file or listed without a replay is not a "
    "stage-1 case: main without a replay is carried like a root whose stage 1 ended NOT TESTED (reading 12).  With k = 1 the words are 'with 1 plate on the fallback' (version 5).",
    "30. Version 5, R1 to R18 (DECISIONS_7), as implemented here.  R10: rel_equal is |a - b| <= 1e-6 max(|a|, |b|) and nothing else, equal values pass, also 0 and 0, a value that is not finite fails.  R1 and R2: a replay row passes if it has a plane volume and identity_pass is true; an A1 row passes if its row status and cell status are ok, its inputs are ok, it has no conflict, v_stock and v_carve are finite and, on the plane path only, v_stock equals v_env to 1e-6 relative (no equality on the carve path; the gate path is no part of the verdict; cell_identity_ok is not read).  R12: the forced carve could not be computed when carve_available is false or v_carve is not finite: CV := the plane volume used, the row is counted (facts carve_substituted_rows, _served, _found), and C1 and T2(C1) read the same effective carve, so C1 = F(plane volume) on such a row (the text defines the substitution for CV only; this is the reading for the blend).  R13: a chain cell is crashed when its published scene status is neither ok nor infra_rerun_ok (facts crashed_plates).",
    "31. Version 5, readings that were already as decided: R4 and R15 (the cap reads height_med_mm, footprint_cm2 and item_name of the replay row), R14 (t, H, L from the table through eval.fullplates_thin), R5 (mean_ape uncapped and mean_ape_cap100 in the absolute estimates and S15), R6 (the interval of the signed median is boot1 of the first scorer on the found rows, every arm), R7 (D4 and F3 resample the scenes that hold a scored item), R8 (fewer replay rows than kept items: the unmatched items take the fallback and the plate counts as failed), R11 (n of the bands = plates that hold a scored item), R16 (published median of R0 = summary.json absolute.FROZEN1.median_ape[0]), R17, R18; path K divides by R0 (build_kept sets the denominator v_stock of eval.fullplates_kcal to R0: V_hat of a row item, the run file's volume otherwise); S6 is the first test's S3 to S6 (fresh and seen family, scenes without an old-pool mesh, convexity, recipe).",
    "32. Version 5, the sealed layout: a replay manifest without the sealed_mode block, or a roots file that names no replay manifest, is refused by verify-rows, identity, score and run; the option --allow-development-replay accepts it (a development replay) and the identity record then carries development_replay_option = true.  The registered batch script never passes the option.  The replication rows carry first_test_name (FH1, FH2, FH3a, FH4, FH5) next to first_test_id.",
    "33. Version 5, a root whose replay did not complete (listed without a replay, layout --no-replay) has no stage 1: identity and run read the roots that have a replay, and run goes on to stage 2 at once if every one of them passed outright; the root without a replay is NOT TESTED in stage 2 (8.4).",
    "34. Version 6 (planner): the exit code of the replay's collector and the sealed_mode.exit block are read and recorded in the identity record (case, code, counts) and decide nothing; a root is refused only if the replay's records (tv.sha256, rows, manifest) do not verify or are absent, or if the manifest holds a sealed_mode block without the exit decision (or no block, without the development option).  A replay cell without a result, an error cell and a row that fails its verdict send the kept items concerned to the fallback and their plates count as failed; the bands of 3.7 decide.",
    "35. Version 6: stage 1 compares every kept item with R0 (V_hat for a row item, the run file's volume for a kept item that is no row); a kept item that is no row whose replay v_stock differs is not served and its plate counts as failed.  score writes summary_arms.json LAST (after the joined rows and summary_arms.md) and prints nothing of any table before it returns, so that no summary file means that no table was printed.  The family intervals (H1-F, S3) take their clusters in the sorted order of the labels (frozen_score._groups) and draw rng.integers(0, k, k) over them, k = the families that hold a scored item.",
    "36. Version 6, DECISIONS_10 item 1: a root whose replay record does not verify (tv.sha256, or the manifest's sealed_mode.exit decision) is a root whose replay did not complete (8.4), for that root only: it is carried like a root "
    "without a replay (R0 = the published volume, no other arm) and what its arms feed is NOT TESTED as 8.4 says per root; the other roots go through stage 1 and stage 2.  The chain root's own record (rows.sha256) still refuses, "
    "at stage 1 and at stage 2, for every root; a replay that verified at stage 1 and does not at stage 2 is refused.",
    "37. DECISIONS_10 item 6: with no root that has a replay (none listed with one, or every replay record failed) stage 1 ends with the record NO_REPLAY.json ('no root has a replay: the arithmetic arms are NOT TESTED') and exit "
    "0, no refusal; stage 2 then follows in the same job (every root that has a replay passed, none being the case) and writes the summary that says NOT TESTED.",
    "38. S13 beside the labels (3.7): for each root with k > 0 plates on the fallback that H1, H1-F, HA1 to HA5, D6t, flags 1 to 5 or the ship decision read, the contrasts, labels, flags and the ship decision are computed again "
    "on every root without the plates of that root (a plate is the same plate in every capture) and written as `s13` beside the decision, keyed by the root's name; where a decision reads several such roots `all` leaves out the "
    "plates of all of them; the draws, B and the seeds are those of the main computation; S13 decides nothing.",
    "39. DECISIONS_10 item 3: the scene list of a root is lists/<root>/T2.txt beside SEAL2.json (T2: the scans the arithmetic arms ran on); the check that the scored scenes are the listed scenes, and the truth columns of the "
    "joined rows (asset_id, true mass), read it; a gt.json that cannot be read never stops the summary (the status is in `truth_columns`).",
    "32. DECISIONS_13 d, e, f (the last worker's list): (d) S7 puts a plate with no replay row, or whose replay rows disagree about the gate path, in no stratum and counts it (`no_stratum` of S7: plates, plates without a replay row, plates with disagreeing rows, scored items); a missed item of a plate with a gate path is in that plate's stratum; (e) with no changed found item the share of flag 5 is null (not defined), the flag does not apply and is not raised (7.3 item 5), and the median of the item differences and the shares of D4 are null as its interval is; (f) what blocked a ship is printed as a code (the label or flag: `F2 of T2(C1)`, `HA3`, `H1`) and a reason (free text) in separate fields (`blocked_by_codes`, `blocked_by_reasons`, `component_codes`); `blocked_by` keeps the earlier texts.",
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
ITEM_NUM = ("V_g", "V_hat", "ape", "signed", "convexity", "true_kcal", "pred_kcal", "k_ape", "exact")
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
GP_NONE, GP_DISAGREE, GP_STRATA = "none", "disagree", ("carve", "plane")                          # DECISIONS_13 d: a plate with no replay row / whose replay rows disagree about the gate path is in no stratum of S7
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
def rel_equal(a, b, rtol: float = ID_RTOL) -> np.ndarray:
    """R10 (3.7): |a - b| <= rtol max(|a|, |b|) and nothing added: two equal values pass, also 0 and 0; False where a value is not finite."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    with np.errstate(invalid="ignore"):
        return np.isfinite(a) & np.isfinite(b) & ((a == b) | (np.abs(a - b) <= rtol * np.maximum(np.abs(a), np.abs(b))))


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
    """Per replay row: a1, v_plane_used, id_pass, id_why.  A row passes when every volume it uses is finite and
       * it has a plane volume, row_status and cell_status are ok and the collector's flag identity_pass is true (version 7, rule 1: a row of a failed replay cell never passes), or
       * it is an A1 row with row_status and cell_status ok, inputs_ok, no identity_conflict and v_stock finite (a v_carve that is not finite does not fail the row: R12 gives it the plane volume; version 7, rule 2) and, on the plane path only, v_stock equal to v_env to 1e-6 relative (R1, R2: no equality is asked on the carve path, the gate path is no part of the verdict, cell_identity_ok is not read).
    R12: v_carve_used is v_carve where the forced carve could be computed (carve_available and v_carve finite), else the plane volume used; carve_substituted marks the rows that took the plane volume."""
    vp, ve = tv["v_plane"].to_numpy(float), tv["v_env"].to_numpy(float)
    a1 = a1_flag(vp, ve)
    used = plane_used(vp, ve)
    path = tv["gate_path"].astype(str).to_numpy()
    plane_path = path == "plane"
    vcarve = tv["v_carve"].to_numpy(float)
    status_ok = ((tv["row_status"].astype(str) == "ok") & (tv["cell_status"].astype(str) == "ok")).to_numpy()              # version 7, rule 1: read for EVERY row (cell_identity_ok is not read)
    other = status_ok & (tv["inputs_ok"].astype(bool) & ~tv["identity_conflict"].astype(bool)).to_numpy()
    eq = rel_equal(tv["v_stock"].to_numpy(float), ve)
    carve_ok = tv["carve_available"].astype(bool).to_numpy() & np.isfinite(vcarve)                 # R12: the forced carve could be computed
    finite = np.isfinite(tv["v_stock"].to_numpy(float)) & np.isfinite(used)
    ok = finite & np.where(a1, a1 & other & (~plane_path | eq), np.isfinite(vp) & status_ok & tv["identity_pass"].astype(bool).to_numpy())
    why = []
    for i in range(len(tv)):
        if ok[i]:
            why.append("")
        elif not np.isfinite(vp[i]) and not a1[i]:
            why.append("empty v_plane with an envelope above 0 or missing: not covered by A1")
        elif not finite[i]:
            why.append("a volume is not finite")
        elif a1[i]:
            why.append("A1 row: " + ("a status or inputs flag fails" if not other[i] else "v_stock differs from v_env"))
        elif not status_ok[i]:
            why.append("the row's status or its cell's status is not ok")
        else:
            why.append("the collector's identity flags fail")
    return pd.DataFrame({"a1": a1, "v_plane_used": used, "id_pass": ok, "id_why": why, "v_carve_used": np.where(carve_ok, vcarve, used), "carve_substituted": ~carve_ok}, index=tv.index)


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


def r0_of_rows(name: str, tv: pd.DataFrame, runs) -> np.ndarray:
    """Decision 1 of the planner (version 4): R0 is the scorer's PUBLISHED volume: for a row item the published V_hat; for a kept item that is no row the volume of the chain's final run file (M4: volume_pipeline_ml when
    present, else volume_ml).  The replay's v_stock is compared with it in stage 1 (1e-6 relative) and used for nothing else.  Without a run table (unit tests on development rows only; `identity` and `score` always give
    one) a kept item that is no row has no published volume and its v_stock stands in."""
    r0 = np.where(tv["is_row"].to_numpy(bool), tv["ref_vhat"].to_numpy(float), np.nan)
    if runs is None or not len(runs):
        return np.where(np.isnan(r0), tv["v_stock"].to_numpy(float), r0)
    pipe = np.where(np.isfinite(runs["volume_pipeline_ml"].to_numpy(float)), runs["volume_pipeline_ml"].to_numpy(float), runs["volume_ml"].to_numpy(float))
    vol = dict(zip(zip(runs["scene"], runs["item"].astype(int)), pipe))
    key = list(zip(tv["scene"], tv["chain_item_id"].astype(int)))
    nonrow = np.array([vol.get(k, np.nan) for k in key], float)
    bad = [k for k, isrow, v in zip(key, tv["is_row"], nonrow) if not isrow and not np.isfinite(v)]
    if bad:
        _fail(f"{name}: {len(bad)} replay rows are for kept items that the run JSON does not hold or that have no volume (first: {bad[0]})")
    return np.where(np.isnan(r0), nonrow, r0)


def stage1_join(name: str, items: pd.DataFrame, scenes: pd.DataFrame, tv: pd.DataFrame, runs: pd.DataFrame | None = None) -> Joined:
    """Stage 1 (3.7) for one root: the verdict of every replay row, the item and plate identity checks, the fallback bookkeeping and the shipped volume R0.  No other arm is computed here."""
    plates = scenes.copy().reset_index(drop=True)
    no_item = sorted(set(plates["scene"]) - set(items["scene"]))                                    # 2.4: a plate without a scored ground-truth item is not counted among the plates
    if no_item:
        plates = plates[~plates["scene"].isin(no_item)].reset_index(drop=True)
        tv = tv[~tv["scene"].isin(no_item)].reset_index(drop=True)
    sc_set, it_set = set(plates["scene"]), set(items["scene"])
    if sc_set != it_set:
        _fail(f"{name}: the scenes of rows_scenes.csv and rows_items.csv differ (only in scenes: {sorted(sc_set - it_set)[:5]}, only in items: {sorted(it_set - sc_set)[:5]})")
    if not sc_set:
        _fail(f"{name}: no plate has a scored ground-truth item")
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
    tv["r0v"] = r0_of_rows(name, tv, runs)
    tv["vhat_match"] = rel_equal(tv["v_stock"].to_numpy(float), tv["r0v"].to_numpy(float))                  # the replay's v_stock agrees with R0, the published volume, to 1e-6 relative (stage 1); it is used for nothing else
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
    served_vs = tv.assign(_v=np.where(tv["served"], tv["r0v"], 0.0)).groupby("scene")["_v"].sum().reindex(plates["scene"]).fillna(0.0).to_numpy(float)
    published_total = plates["true_total"].to_numpy(float) * (1.0 + plates["tot_v_sgn"].to_numpy(float) / 100.0)
    plates["published_total"] = published_total
    plates["residual"] = np.where(plates["fallback"].to_numpy(bool), published_total - served_vs, 0.0)
    path = tv.groupby("scene")["gate_path"].agg(lambda s: sorted(set(s.astype(str))))
    plates["gate_path"] = plates["scene"].map(path.map(lambda x: x[0] if len(x) == 1 else GP_DISAGREE)).fillna(GP_NONE).to_numpy()      # DECISIONS_13 d: rows that disagree, like no replay row: no stratum of S7, counted there, no refusal
    # ---- items: the shipped volume (a found item that is not served takes V_hat)
    keyed = tv.rename(columns={"chain_item_id": "row_key"})[["scene", "row_key", "item_name", "v_stock", "v_carve", "v_plane", "v_plane_used", "v_env", "footprint_cm2", "height_med_mm", "carve_available",
                                                            "id_pass", "id_why", "a1", "served", "v_carve_used", "carve_substituted"]]
    it = items.copy()
    it["row_key"] = np.where(found, it["row_item"].fillna(-1), -1).astype(int)
    it = it.merge(keyed, on=["scene", "row_key"], how="left")
    it["has_row"] = it["served"].notna()
    it["served"] = it["served"].eq(True).to_numpy(bool) & found                                      # NaN (no replay row) is not served; .eq keeps the dtype honest across pandas versions
    it["fallback"] = found & ~it["served"].to_numpy(bool)
    it["V_R0"] = np.where(found, it["V_hat"].to_numpy(float), 0.0)                                  # R0 is the published volume, whatever the replay says (decision 1, version 4); the median of R0 is recomputed before any fallback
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
    why_plate = {}                                                                                 # version 6: stage 1's record says, per failed plate, which comparison failed (ids and words only)
    for s_, nr_, npub_, tok_, fb_, pf_ in zip(plates["scene"], n_rows, n_pub, total_ok, plates["fallback"], plates["plate_failed"]):
        if fb_ or pf_:
            why = (["the replay has more rows than the plate has kept items"] if nr_ > npub_ else (["the replay has fewer rows than the plate has kept items"] if nr_ < npub_ else []))
            why += ["the total of v_stock differs from the published total of the plate (or is not finite)"] if (nr_ == npub_ and not tok_) else []
            why_plate[s_] = why or ["a row fails its identity flag or its v_stock differs from the published volume"]
    facts = {"scored_items": int(len(it)), "found": int(found.sum()), "missed": int((~found).sum()), "plates": int(len(plates)), "replay_rows": int(len(tv)), "kept_items_published": int(n_pub.sum()),
             "served_rows": int(tv["served"].sum()), "fallback_items": int(plates["n_fallback_items"].sum()), "fallback_found_items": int(it["fallback"].sum()), "fallback_plates": fail_scenes, "plate_fail_reasons": why_plate,
             "plates_failed_total_check": sorted(plates.loc[plates["plate_failed"], "scene"]), "crashed_plates": sorted(plates.loc[~plates["status"].isin(CRASH_FREE_STATUS), "scene"]),
             "a1_rows": int(tv["a1"].sum()), "a1_rows_that_are_rows": int((tv["a1"] & tv["is_row"]).sum()), "rows_failing_verdict": int((~tv["id_pass"]).sum()),
             "carve_substituted_rows": int(tv["carve_substituted"].sum()), "carve_substituted_served": int((tv["carve_substituted"] & tv["served"]).sum()), "carve_substituted_found": int((it["carve_substituted"].eq(True) & it["served"]).sum()),
             "carve_unavailable_rows": int((~tv["carve_available"].astype(bool)).sum()), "carve_unavailable_found": int((it["carve_available"].eq(False) & it["has_row"]).sum()),
             "gate_paths_by_plate": {k: int(v) for k, v in pd.Series(plates["gate_path"]).value_counts().items()}, "items_listed_failing": bad_items, "rows_listed_failing": bad_rows}
    facts["plates_without_scored_item"] = no_item
    return Joined(name, it, tv, plates, facts)


ST_PASS, ST_FALLBACK, ST_NOT_TESTED = "PASSED", "FALLBACK", "NOT TESTED"
REPAIR_KEYS = ("commit", "sha256", "cause", "failing_plate_ids", "text_line")


def stage1_limits(n: int) -> tuple:
    """3.7: (floor(0.02 n), floor(0.10 n)) failed plates, in integer arithmetic (4 and 20 for n = 200)."""
    n = int(n)
    return (PASS_PERCENT * n) // 100, (FALLBACK_PERCENT * n) // 100


def stage1_status(n_plates: int, n_failed: int, median_equal: bool) -> str:
    """3.7: NOT TESTED when more than floor(0.10 n) plates failed or the median of R0 differs; FALLBACK (the root proceeds with the fallback) when more than floor(0.02 n) failed; PASSED otherwise."""
    lim_pass, lim_fallback = stage1_limits(n_plates)
    if (not median_equal) or n_failed > lim_fallback:
        return ST_NOT_TESTED
    return ST_PASS if n_failed <= lim_pass else ST_FALLBACK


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
    lim_pass, lim_fallback = stage1_limits(len(p))
    status = stage1_status(len(p), n_fail, median_ok)
    return {"root": j.name, "plates": int(len(p)), "plates_failing": n_fail, "failing_share": share, "limit_pass": lim_pass, "limit_fallback": lim_fallback, "above_pass_limit": bool(n_fail > lim_pass),
            "above_fallback_limit": bool(n_fail > lim_fallback), "status": status, "k_on_fallback": (n_fail if status == ST_FALLBACK else 0), "failing_plates": j.facts["fallback_plates"],
            "failing_items": [[d["scene"], d["gid"]] for d in j.facts["items_listed_failing"]],
            "failing_item_reasons": [[d["scene"], d["gid"], d["reason"]] for d in j.facts["items_listed_failing"]], "failing_plate_reasons": j.facts["plate_fail_reasons"],
            "item_checks": item_checks, "plate_checks": plate_checks,
            "r0_median": {"recomputed": med, "published": pub_med, "abs_diff": abs(med - pub_med), "atol": MEDIAN_ATOL, "equal": median_ok},
            "r0_signed_median_found": {"recomputed": sg_med, "published": pub_sg, "abs_diff": abs(sg_med - pub_sg), "informational": True},
            "r0_plate_total_median": {"recomputed": plate_med, "published": pub_pl, "abs_diff": abs(plate_med - pub_pl), "informational": True},
            "facts": {k: v for k, v in j.facts.items()}, "passed": bool(status == ST_PASS)}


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
    vols, chg = arm_volumes(tv.loc[srv, "r0v"], tv.loc[srv, "v_carve_used"], tv.loc[srv, "v_plane_used"], tv.loc[srv, "item_name"], tv.loc[srv, "footprint_cm2"], tv.loc[srv, "height_med_mm"], prior)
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


D4_FRAME = "all_scenes"                                                                           # DECISIONS_3 item 1: the registered frame of D4 / HA3; "changed_items_only" (boot2 on the changed items alone) is the diagnostic


def boot2_all_scenes(x, y, mask, labels, B: int = B_DEFAULT, seed: int = 0) -> dict:
    """D4 (3.5, DECISIONS_3 item 1; the convention of stage 4): every scene of the root is resampled with the generator of boot2 (`default_rng(seed)`, seed 0 in the registered run; one `rng.integers(0, n_scenes,
    n_scenes)` per replicate), the two medians are taken over the changed items (`mask`) the replicate holds, a replicate that holds none is skipped and counted, and the percentile interval AND the p-value use the
    replicates that were not skipped: p = min(1, 2 (1 + min(#{d <= 0}, #{d >= 0})) / (B_eff + 1)), B_eff = B - skipped."""
    x, y, mask = np.asarray(x, float), np.asarray(y, float), np.asarray(mask, bool)
    g = FS._groups(labels)
    rng = np.random.default_rng(seed)
    d, skipped = [], 0
    for _ in range(B):
        idx = np.concatenate([g[i] for i in rng.integers(0, len(g), len(g))])
        m = mask[idx]
        if not m.any():
            skipped += 1
            continue
        d.append(np.median(x[idx][m]) - np.median(y[idx][m]))
    d = np.array(d, float)
    out = {"n": int(mask.sum()), "n_scenes": len(g), "B": int(B), "B_eff": int(len(d)), "skipped": int(skipped)}
    if not mask.any() or not len(d):
        return {**out, "point": float("nan"), "lo": float("nan"), "hi": float("nan"), "p": float("nan")}
    p = min(1.0, 2.0 * (1 + min(int((d <= 0).sum()), int((d >= 0).sum()))) / (len(d) + 1))
    return {**out, "point": float(np.median(x[mask]) - np.median(y[mask])), "lo": float(np.percentile(d, 2.5)), "hi": float(np.percentile(d, 97.5)), "p": float(p)}


def boot2_clusters(x, y, labels, B: int, seed: int = 0, chunk: int = H1F_CHUNK) -> dict:
    """7.1b (H1-F): the paired difference of medians with the clusters `labels` (the 27 food families, all scored items of a family in all scenes forming one cluster) resampled jointly through the rows, `numpy.random.default_rng(seed)`
    created afresh, B replicates, percentiles 2.5 and 97.5, p = min(1, 2 (1 + min(#{d <= 0}, #{d >= 0})) / (B + 1)).  The replicates are drawn `chunk` at a time (one rng.integers(0, n, (chunk, n)) call is the same stream as
    `chunk` calls of size n: tested against the plain algorithm), so that memory holds the B differences and one chunk, never the resamples."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    g = FS._groups(labels)
    n = len(g)
    if not len(x) or n == 0:
        return {"n": 0, "n_clusters": n, "B": int(B), "point": float("nan"), "lo": float("nan"), "hi": float("nan"), "p": float("nan")}
    rng = np.random.default_rng(seed)
    d = np.empty(B)
    done = 0
    while done < B:
        m = min(chunk, B - done)
        for r, row in enumerate(rng.integers(0, n, size=(m, n)).tolist()):
            idx = np.concatenate([g[i] for i in row])
            d[done + r] = np.median(x[idx]) - np.median(y[idx])
        done += m
    p = min(1.0, 2.0 * (1 + min(int((d <= 0).sum()), int((d >= 0).sum()))) / (B + 1))
    return {"n": int(len(x)), "n_clusters": n, "B": int(B), "seed": int(seed), "point": float(np.median(x) - np.median(y)), "lo": float(np.percentile(d, 2.5)), "hi": float(np.percentile(d, 97.5)), "p": float(p)}


def run_h1f(ctx: Ctx, log=print) -> dict:
    """7.1b: D1 with the food families as clusters, B = 100 x the scene bootstrap's B (1 000 000 in the registered run); SUPPORTED-F if U_F < 0, NOT SHOWN-F otherwise; it decides nothing in 7.1, 7.3 or 7.4."""
    if not ctx.has("main"):
        return {"label": "NOT TESTED", "reason": ctx.missing.get("main", "root main not scored")}
    it = ctx.items("main")
    t0 = time.time()
    d = boot2_clusters(ape_col(it, "T2_C1"), ape_col(it, "R0"), it["family"].astype(str).to_numpy(object), H1F_FACTOR * ctx.B)
    log(f"  H1-F: {d['B']} replicates, {time.time() - t0:.0f} s")
    d.update({"L_F": d["lo"], "U_F": d["hi"], "label": "SUPPORTED-F" if (np.isfinite(d["hi"]) and d["hi"] < 0) else "NOT SHOWN-F", "text": "D1 with the food families as clusters (7.1b); decides nothing in 7.1, 7.3 or 7.4"})
    return d


def h1_pair(h1: dict, h1f: dict) -> dict:
    """7.1b: the line printed wherever the label of H1 is printed, the fixed sentence of the pair, and whether the two intervals disagree about 0."""
    out = {"line": None, "sentence": None, "disagree_about_0": None}
    if h1f.get("label") not in ("SUPPORTED-F", "NOT SHOWN-F") or "lo" not in h1:
        return out
    L, U, LF, UF = h1["lo"], h1["hi"], h1f["lo"], h1f["hi"]
    out["line"] = f"families as units: [{LF:.2f}, {UF:.2f}], H1-F: {h1f['label']}"
    pos = lambda lo, hi: -1 if hi < 0 else (1 if lo > 0 else 0)                                    # below 0, including 0, above 0
    out["disagree_about_0"] = bool(pos(L, U) != pos(LF, UF))
    head = f"On new plates of the 135 food meshes of the first sealed set the change lowers the median item error ([{L:.2f}, {U:.2f}])"
    if str(h1.get("label", "")).startswith("SUPPORTED"):
        if h1f["label"] == "SUPPORTED-F":
            out["sentence"] = head + f"; the interval that treats the families that hold at least one scored item (at most 27) as the unit also excludes 0 ([{LF:.2f}, {UF:.2f}])."
        else:
            tail = "does not lie wholly below 0"                 # the second sentence applies when the family interval does not lie wholly below 0 (version 4)
            out["sentence"] = head + f". Whether it carries over to food families outside these 27 is not shown: with families as the unit the interval is [{LF:.2f}, {UF:.2f}] and {tail}."
    return out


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
    """7.3 flag 5 input: among the changed found items of a capped arm, how many are more than 10 points worse than under the arm without the cap (stage 4's comparison, with its tolerance).  The flag applies only if the
    changed found items number at least 20 and is raised if more than 25 % of them are worse; the count, the share and the items are returned (they are printed)."""
    base = CAP_ARMS[arm]
    chg = items[f"chg_{arm}"].to_numpy(bool)
    x, y = ape_col(items, arm), ape_col(items, base)
    n = int(chg.sum())
    worse = chg & ((x - y) > WORSE_PP + TOL)
    w = int(worse.sum())
    share = (w / n) if n else None                                                                   # 7.3 item 5 (DECISIONS_13 e): with no changed found item the share is not defined (null), not 0.0
    applies = bool(n >= MIN_CHANGED)
    rows = [{"scene": a, "gid": int(g), "ape_with_cap": float(p), "ape_without_cap": float(q), "worse_by_more_than_10_points": bool(k)}
            for a, g, p, q, k in zip(items["scene"].to_numpy(object)[chg], items["gid"].to_numpy()[chg], x[chg], y[chg], worse[chg])]
    return {"n_changed": n, "n_worse10": w, "share": share, "limit": WORSE_SHARE, "applies": applies, "min_changed": MIN_CHANGED, "holds": bool(applies and share > WORSE_SHARE + TOL), "items": rows,
            **({} if n else {"reason": "no changed found item: the share is not defined and flag 5 does not apply (7.3 item 5)"})}


# ------------------------------------------------------------------------------------------------------------------------------ the consensus over three captures (2.2, 3.1)
def _aligned(dfs, key=("scene", "gid")):
    k0 = list(zip(*[dfs[0][c] for c in key]))
    for d in dfs[1:]:
        if list(zip(*[d[c] for c in key])) != k0:
            _fail("the captures do not hold the same scored items (a consensus needs the same (scene, gid) rows in every capture)")
    return k0


def consensus_items(dfs: list, arms=ARM_ORDER, how: str = "median") -> pd.DataFrame:
    """The consensus volume of every scored item under every arm: the median over the captures of the item's volume under the arm (a missed item has volume 0, a crashed cell too); `how` = 'mean' gives the
    mean (two captures: the median is their mean, a missed item counting 0, so an item found in one of two captures has HALF its volume: the committed rows mean12 and mean13 of results/valrep/consensus,
    docs/VAL_REPEAT.md 8.4 (b), version 7 section 5 S12).  `found_n` / `found_all` count the captures that found the item; whether the item COUNTS as found is `consensus_found`.  Items are identified by
    (scene, gid) and their truth must be identical."""
    _aligned(dfs)
    for d in dfs[1:]:
        if not np.allclose(d["V_g"].to_numpy(float), dfs[0]["V_g"].to_numpy(float), rtol=0, atol=1e-9):
            _fail("the true volume of a scored item differs between captures")
    out = dfs[0][["scene", "gid", "V_g", "family", "found"]].copy()
    f = np.median if how == "median" else np.mean
    for arm in arms:
        out[f"C_{arm}"] = f(np.stack([d[f"V_{arm}"].to_numpy(float) for d in dfs], axis=1), axis=1)
    out["found_all"] = np.all(np.stack([d["found"].to_numpy(int) == 1 for d in dfs], axis=1), axis=1)
    out["found_n"] = np.sum(np.stack([d["found"].to_numpy(int) == 1 for d in dfs], axis=1), axis=1)
    return out


def consensus_found(cons: pd.DataFrame) -> np.ndarray:
    """The items that count as found in a consensus (S12): found in at least 2 of three captures; of TWO captures, found in BOTH (version 7, section 5 S12; the volume of an item found in one capture is half its volume, see
    `consensus_items`)."""
    return cons["found_n"].to_numpy(int) >= 2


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
        return "SUPPORTED" + (" " + SMALL_SENTENCE if abs(pt) < SMALL_CHANGE else "")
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
    """The hypotheses of the table HYPOTHESES from the contrast results `res` {id: boot2 dict (+ n_changed_found, n_changed_scenes for D4)}: H1 (unadjusted), HA1 to HA5 (one Holm family of five, an untested one with p = 1,
    frozen_score.holm; each record carries its rank and the Holm threshold alpha / (5 - rank + 1) that applies), R6.  HA3 is tested only with at least 20 changed found items from at least 8 scenes (4.1)."""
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
        n_sc = d.get("n_changed_scenes", 0)
        tested = bool(np.isfinite(d["p"]) and n >= h.get("min_n", 1) and n_sc >= h.get("min_scenes", 0))
        rec = {"contrast": h["contrast"], "text": h["text"], "n": d.get("n"), "point": d["point"], "lo": d["lo"], "hi": d["hi"], "p": d["p"], "tested": tested}
        if "min_n" in h:
            rec.update({"n_changed_found": n, "n_changed_scenes": n_sc, "min_n": h["min_n"], "min_scenes": h.get("min_scenes", 0)})
            if not tested:
                rec["not_tested_reason"] = f"{n} changed found items from {n_sc} scenes: at least {h['min_n']} items from at least {h.get('min_scenes', 0)} scenes are needed (4.1)"
        if h["rule"] == "h1":
            rec["label"] = label_h1(d)
        elif h["rule"] == "upper":
            rec["label"] = label_upper(d)
        else:
            fam[h["id"]] = d["p"] if tested else 1.0
        out[h["id"]] = rec
    if fam:
        adj = FS.holm(fam)
        order = sorted(fam, key=lambda k: fam[k])                                                  # stable: equal p-values keep the listing order
        for r, hid in enumerate(order):
            out[hid].update({"holm_rank": r + 1, "holm_m": len(order), "holm_threshold": ALPHA / (len(order) - r)})
        for hid, p_adj in adj.items():
            rec = out[hid]
            rec["p_used"] = fam[hid]
            rec["p_holm"] = p_adj
            if rec.get("label") != "NOT TESTED" or "point" in rec:
                rec["label"] = label_holm(p_adj, rec.get("point", float("nan")), bool(rec.get("tested", False)))
    out["N_scenes"] = n_scenes
    return out


def _est(d) -> list | None:
    try:
        v = [float(d["point"]), float(d["lo"]), float(d["hi"])]
    except (KeyError, TypeError, ValueError):
        return None
    return v if all(np.isfinite(v)) else None


def replication(published: dict, first_test: dict) -> dict:
    """4.1 and 7.2, R1 to R5: the first test's H1, H2, H3a, H4, H5 on the new plates of root main as the unchanged scorer printed them (summary.json, hypotheses) against the first test's own published summary (read as data):
    SAME LABEL or DIFFERENT LABEL; both estimates; the difference (this test minus the first test) with the 95 % interval point +- 1.96 SE_diff, SE = half-width / 1.96 of each scene bootstrap, SE_diff = sqrt(SE1^2 + SE2^2);
    REPLICATED only if the labels are the same and the interval of the difference includes 0; NOT REPLICATED only if the labels differ and the interval excludes 0; otherwise LABELS DIFFER, ESTIMATES CONSISTENT or
    SAME LABEL, ESTIMATES DIFFER."""
    out = {}
    ph, fh = published.get("hypotheses", {}), first_test.get("hypotheses", {})
    for rid, hid in REPLICATION:
        d, f = ph.get(hid), fh.get(hid)
        if d is None or f is None:
            out[rid] = {"first_test_id": hid, "first_test_name": FIRST_TEST_NAMES[hid], "label": "NOT TESTED" if d is None else d.get("label"), "first_test_label": None if f is None else f.get("label"), "replicated": None, "word": None, "same_label": None,
                        "label_comparison": None, "difference": None}
            continue
        same = base_label(d["label"]) == base_label(f["label"])
        rec = {"first_test_id": hid, "first_test_name": FIRST_TEST_NAMES[hid], "label": d["label"], "first_test_label": f["label"], "same_label": bool(same), "label_comparison": "SAME LABEL" if same else "DIFFERENT LABEL",
               **{k: d[k] for k in ("point", "lo", "hi", "p", "p_holm") if k in d}, "first_test": {k: f[k] for k in ("point", "lo", "hi", "p", "p_holm") if k in f}, "difference": None, "word": None, "replicated": None}
        e2, e1 = _est(d), _est(f)
        if e2 is None or e1 is None:
            rec["reason"] = "an estimate or an interval is missing: the difference cannot be formed"
        else:
            se = float(np.sqrt(((e2[2] - e2[1]) / 2 / 1.96) ** 2 + ((e1[2] - e1[1]) / 2 / 1.96) ** 2))
            diff = e2[0] - e1[0]
            lo, hi = diff - 1.96 * se, diff + 1.96 * se
            incl = bool(lo <= 0.0 <= hi)
            rec["difference"] = {"point": diff, "se": se, "lo": lo, "hi": hi, "includes_0": incl}
            rec["word"] = ("REPLICATED" if incl else "SAME LABEL, ESTIMATES DIFFER") if same else ("LABELS DIFFER, ESTIMATES CONSISTENT" if incl else "NOT REPLICATED")
            rec["replicated"] = bool(rec["word"] == "REPLICATED")
        out[rid] = rec
    return out


# ------------------------------------------------------------------------------------------------------------------------------ harm flags (7.3) and what ships (7.4)
class Ctx:
    """The data every computation reads: the joined roots by role (stages 1 and 2 done: `J`), the roots that have no replay (`chain_only`: R0 = the published volume, no other arm), B, the memo of paired intervals (a
    contrast that is a flag and a hypothesis is bootstrapped once), the chain's BASE rows per role (S14), the score directories (S9), the further seeds (S16) and the calorie read-outs (`kcal`)."""

    def __init__(self, roles: dict, B: int = B_DEFAULT, prior=None, hold=None, published=None, first_test=None, chain_only=None, base=None, score_dirs=None, seeds=(), kcal=None, missing=None):
        self.J, self.B, self.prior, self.hold, self.published, self.first_test = roles, B, prior, hold or [], published or {}, first_test or {}
        self.chain_only, self.base, self.score_dirs, self.seeds, self.kcal, self.missing = chain_only or {}, base or {}, score_dirs or {}, tuple(seeds), kcal, missing or {}
        self.memo: dict = {}
        self.stage1: dict = {}                                                                     # role -> the root's stage-1 status (set by build_context)

    def items(self, role):
        return (self.J[role] if role in self.J else self.chain_only[role]).items

    def plates(self, role):
        return (self.J[role] if role in self.J else self.chain_only[role]).plates

    def has(self, role) -> bool:
        """The role has every arm (its replay is there)."""
        return role in self.J

    def has_r0(self, role) -> bool:
        """The role has at least the shipped volume R0 (the chain's own run is there)."""
        return role in self.J or role in self.chain_only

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
    """The paired comparison of an arm with R0 behind flags 1 to 4 (memoised; a flag that is a registered contrast of the table takes that contrast's result, so the two are one computation).  A flag whose population
    is a part of the items (flag 3: 80 mL and above by true volume, found or missed) resamples all scenes of the root, takes the medians over the part the resample holds and skips and counts an empty resample (3.5)."""
    spec = find_contrast(role, kind, arm, "R0") if pop == "all" else None
    if spec is not None:
        return run_contrast(ctx, spec)

    def run():
        if kind == "item":
            it = ctx.items(role)
            if pop == "all":
                return contrast_items(it, arm, "R0", B=ctx.B)
            return boot2_all_scenes(ape_col(it, arm), ape_col(it, "R0"), mask_of(it, pop), it["scene"].to_numpy(object), ctx.B, 0)
        return contrast_plates(ctx.plates(role), arm, "R0", B=ctx.B)
    return ctx.cached(("vs_r0", role, arm, kind, pop), run)


def why_missing(ctx: Ctx, role: str) -> str:
    return ctx.missing.get(role, f"no root with the role {role} that has a replay")


def evaluate_flags(ctx: Ctx) -> dict:
    """7.3: for each arm of FLAG_ARMS the five flags of the table FLAGS (flag 5 for arms with the cap only).  A flag that cannot be evaluated (its root has no replay or is NOT TESTED, or its interval cannot be computed)
    counts as RAISED, for every flag and arm (7.4); flag 5 with fewer than 20 changed found items does not apply and is not raised (not the case 'cannot be evaluated')."""
    out = {}
    for arm in FLAG_ARMS:
        rec = {}
        for fl in FLAGS:
            n, role = fl["n"], fl["role"]
            if fl["kind"] == "worse" and arm not in CAP_ARMS:
                rec[n] = {"evaluated": False, "applies": False, "holds": False}
                continue
            if not ctx.has("main"):
                rec[n] = {"evaluated": False, "holds": True, "reason": f"root main was not scored ({why_missing(ctx, 'main')}): every flag is NOT TESTED and counts as raised (8.4, 7.4)"}
                continue
            if not ctx.has(role):
                rec[n] = {"evaluated": False, "holds": True, "reason": f"{why_missing(ctx, role)}: the flag cannot be evaluated and counts as raised (7.4)"}
                continue
            if fl["kind"] == "worse":
                rec[n] = {"evaluated": True, **cap_worse(ctx.items(role), arm)}
                continue
            d = paired_vs_r0(ctx, role, arm, fl["kind"], fl["pop"])
            ok = bool(np.isfinite(d["lo"]) and np.isfinite(d["hi"]))
            rec[n] = {"evaluated": ok, "n": d.get("n"), "point": d["point"], "lo": d["lo"], "hi": d["hi"], "holds": bool(d["lo"] > 0) if ok else True, **{k: d[k] for k in ("n_scenes", "B_eff", "skipped", "p") if k in d}}
            if not ok:
                rec[n]["reason"] = "the interval cannot be computed (an empty population): the flag counts as raised (7.4)"
        rec["flagged"] = [k for k in sorted(k for k in rec if isinstance(k, int)) if rec[k].get("holds")]
        out[arm] = rec
    return out


def _blocker(code: str, reason: str, text: str) -> dict:
    """One thing that blocks a ship (DECISIONS_13 f): `code` names the label or flag ("F2 of T2(C1)", "HA3", "H1"), `reason` is free text, `text` is the printed form of earlier versions (`blocked_by`)."""
    return {"code": code, "reason": reason, "text": text}


def _h1_blocker(h1: str) -> dict:
    return _blocker("H1", h1, f"H1 {h1}")


def _flag_blockers(f: dict, name: str) -> list:
    """The raised flags of `f` (`flagged`) as blockers: the code is `F<n> of <arm>`, the reason the flag's own text (7.3) or, for a flag that could not be evaluated, that it counts as raised."""
    text = {fl["n"]: fl["text"] for fl in FLAGS}
    ok = lambda n: f.get(n, {}).get("evaluated", True)
    return [_blocker(f"F{n} of {name}", text[n] if ok(n) else "cannot be evaluated: counts as raised (7.4)", f"flag {n} of {name}" + ("" if ok(n) else " (cannot be evaluated: counts as raised)")) for n in f.get("flagged", [])]


def _blocked(rec: dict, blockers: list) -> None:
    """The blockers of a ship as the printed texts (`blocked_by`, as before) and as a code and a reason in separate fields, so that another program can compare the codes."""
    rec["blocked_by"] = [b["text"] for b in blockers]
    rec["blocked_by_codes"] = [b["code"] for b in blockers]
    rec["blocked_by_reasons"] = [b["reason"] for b in blockers]


def recommend_captures(ship: dict, hyp: dict, d6t) -> dict:
    """7.4: three captures are recommended iff, for the arm that ships, the consensus lowers the median item error (HA5 SUPPORTED when FROZEN-2 ships, R6 SUPPORTED when FROZEN-1 ships; no test is registered for C1 and C2 and
    none is recommended) and the interval of D6t for that arm (X = T2(C1), X = R0) does not lie wholly above 0 (lo > 0 does not hold).  Otherwise: not recommended on this evidence."""
    ships = ship.get("ships")
    no = "not recommended on this evidence"
    if ships == "FROZEN-2":
        test, x = "HA5", "T2_C1"
    elif ships in ("FROZEN-1", "not decided"):                                                     # H1 NOT TESTED: R6 and D6t of R0, as when FROZEN-1 ships (decision 6 of the planner, version 4)
        test, x = "R6", "R0"
    else:
        return {"recommended": False, "arm": None, "reason": f"{ships}: no test of three captures is registered for this arm, none is recommended on this evidence", "sentence": no}
    lab = hyp.get(test, {}).get("label")
    d = (d6t or {}).get(x)
    lo = d.get("lo") if d else None
    have = bool(d is not None and lo is not None and np.isfinite(lo))
    lowers, above = bool(lab == "SUPPORTED"), bool(have and lo > 0)
    rec = bool(lowers and have and not above)
    why = "the consensus lowers the median item error and the interval of D6t does not lie wholly above 0" if rec else (
        f"{test} is {lab}" if not lowers else ("D6t is not available" if not have else "the interval of D6t lies wholly above 0"))
    return {"recommended": rec, "arm": x, "test": test, "test_label": lab, "consensus_lowers_median_item_error": lowers, "d6t": ({k: d[k] for k in ("point", "lo", "hi")} if d else None),
            "d6t_wholly_above_0": above if have else None, "reason": why, "sentence": ("three captures are recommended on this evidence" if rec else no)}


def ship_decision(h1_label: str, flags: dict, hyp: dict, medians: dict, d6t: dict | None = None) -> dict:
    """7.4, the table of four rows: (1) H1 SUPPORTED, no flag of T2(C1) raised or unevaluated, HA3 not REVERSED (HA3 NOT TESTED counts as not REVERSED): FROZEN-2; (2) H1 SUPPORTED and at least one flag raised or not
    evaluated, or HA3 REVERSED: the component rule; (3) H1 NOT SUPPORTED or INCONCLUSIVE: the component rule; (4) H1 NOT TESTED: nothing is decided, "not decided".  Component rule: C1 admitted iff HA1 is SUPPORTED and C1 has none
    of the flags 1 to 4 (C2 likewise with HA2); ship the chain with the admitted arm of the lower point estimate of the median strict item error (exact tie: C1), FROZEN-1 if none is admitted; the cap is never added.  A ship that
    is blocked is reported with the label or flag that blocked it (`blocked_by`).  `d6t` = {"T2_C1": D6t, "R0": D6t of X = R0} for the capture recommendation."""
    h1 = str(h1_label)
    rec = {"rule": "7.4", "h1": h1}
    t2_flags = list(flags.get("T2_C1", {}).get("flagged", []))
    ha3 = hyp.get("HA3", {}).get("label")
    if h1.startswith("NOT TESTED"):
        rec.update({"table_row": 4, "decided": False, "ships": "not decided", "arm": None,
                    "reason": "H1 NOT TESTED (8.4): nothing is decided by this test; FROZEN-1 stays the system and the thesis says \"not decided\""})
        _blocked(rec, [_h1_blocker(h1)])
    else:
        blockers = (_flag_blockers(flags.get("T2_C1", {}), "T2(C1)") + ([_blocker("HA3", "REVERSED: the cap raises the error of the items it changes (4.1)", "HA3 REVERSED")] if ha3 == "REVERSED" else [])) if h1.startswith("SUPPORTED") else [_h1_blocker(h1)]
        rec.update({"table_row": (1 if not blockers else 2) if h1.startswith("SUPPORTED") else 3, "decided": True})
        _blocked(rec, blockers)
        if not blockers:
            rec.update({"ships": "FROZEN-2", "arm": "T2_C1", "reason": "H1 SUPPORTED, no flag of T2(C1) raised or unevaluated, HA3 not REVERSED"})
        else:
            admitted, why, codes = {}, {}, {}
            for arm, hid in SHIP_COMPONENTS:
                f = flags.get(arm, {})
                bad = _flag_blockers({**f, "flagged": [n for n in f.get("flagged", []) if n in (1, 2, 3, 4)]}, arm)
                lab = hyp.get(hid, {}).get("label")
                admitted[arm] = bool(lab == "SUPPORTED" and not bad)
                part = ([_blocker(hid, str(lab), f"{hid} {lab}")] if lab != "SUPPORTED" else []) + bad
                why[arm] = "admitted" if admitted[arm] else "; ".join(b["text"] for b in part)
                codes[arm] = [] if admitted[arm] else [b["code"] for b in part]
            cands = [a for a, _ in SHIP_COMPONENTS if admitted[a]]
            rec.update({"admitted": admitted, "component_reasons": why, "component_codes": codes})
            if not cands:
                rec.update({"ships": "FROZEN-1", "arm": "R0", "reason": "component rule: no arm admitted"})
            else:
                best = cands[0]
                for a in cands[1:]:
                    if medians[a] < medians[best]:                                   # exact tie keeps the first of SHIP_COMPONENTS: C1
                        best = a
                rec.update({"ships": f"chain with {best}", "arm": best, "reason": "component rule: admitted arm with the lower median strict item error (tie: C1)"})
    rec["t2_c1_flags"] = t2_flags
    rec["three_captures"] = recommend_captures(rec, hyp, d6t)
    rec["three_captures_recommended"] = rec["three_captures"]["recommended"]
    return rec


# ------------------------------------------------------------------------------------------------------------------------------ part 3: the contrasts of the table
CONTRAST_ARMS = {c["id"]: (c["b"], c["a"]) for c in CONTRASTS}


def _cons_arms(spec: dict) -> tuple:
    """The arms a consensus contrast reads: R0 alone (D9: it needs only the chain's own runs), otherwise every arm."""
    return ("R0",) if {spec["b"], spec["a"]} == {"R0"} else ARM_ORDER


def cons_of(ctx: Ctx, how: str = "median", roles=CONSENSUS_ROLES, arms=None) -> pd.DataFrame:
    arms = tuple(arms or (ARM_ORDER if all(ctx.has(r) for r in roles) else ("R0",)))
    return ctx.cached(("cons_items", how, tuple(roles), arms), lambda: consensus_items([ctx.items(r) for r in roles], arms, how))


def cons_plates_of(ctx: Ctx, how: str = "median", roles=CONSENSUS_ROLES, arms=None) -> pd.DataFrame:
    arms = tuple(arms or (ARM_ORDER if all(ctx.has(r) for r in roles) else ("R0",)))
    return ctx.cached(("cons_plates", how, tuple(roles), arms), lambda: consensus_plates([ctx.plates(r) for r in roles], arms, how))


def contrast_available(ctx: Ctx, spec: dict) -> tuple:
    """(True, '') or (False, reason): the roots a contrast reads are there and were scored (8.4).  A consensus of R0 alone needs the chain's own runs of the three captures only."""
    kind = spec["kind"]
    if kind in ("item", "item_changed", "plate"):
        return (True, "") if ctx.has(spec["role"]) else (False, why_missing(ctx, spec["role"]))
    if kind == "kcal_plate":
        if not ctx.has(spec["role"]):
            return False, why_missing(ctx, spec["role"])
        return (True, "") if (ctx.kcal and ctx.kcal.get(spec["role"], {}).get("rec")) else (False, "the calorie read-out was not computed (no run JSON of the chain, or no plate in the calorie population)")
    r0_only = {spec["b"], spec["a"]} == {"R0"}
    if kind == "cons_plate" and r0_only:                                                           # D6t of X = R0: main may be chain-only (H1 NOT TESTED, decision 6), rep2 and rep3 need only the chain's published rows (version 5, 8.4: NOT TESTED only if the scorer of one of them published no rows)
        ok = ctx.has_r0("main") and ctx.has_r0("rep2") and ctx.has_r0("rep3")
        return (True, "") if ok else (False, "main has no run, or the published rows of a repeat capture are missing (8.4: D6t of R0)")
    need = ctx.has_r0 if r0_only else ctx.has
    return (True, "") if all(need(r) for r in CONSENSUS_ROLES) else (False, "one of the three captures is missing or NOT TESTED (8.4)")


def contrast_arrays(ctx: Ctx, spec: dict):
    """(claim errors, comparator errors, cluster labels, mask of the changed items or None) of a contrast of the table: item, item_changed (all items and the mask of the found items the cap changes), plate, cons_item, cons_plate."""
    kind, role, b, a = spec["kind"], spec["role"], spec["b"], spec["a"]
    if kind in ("item", "item_changed"):
        it = ctx.items(role)
        return ape_col(it, b), ape_col(it, a), it["scene"].to_numpy(object), (it[f"chg_{b}"].to_numpy(bool) if kind == "item_changed" else None)
    if kind == "plate":
        pl = ctx.plates(role)
        return pl[f"E_{b}"].to_numpy(float), pl[f"E_{a}"].to_numpy(float), pl["scene"].to_numpy(object), None
    if kind == "cons_item":
        cons, it = cons_of(ctx, arms=_cons_arms(spec)), ctx.items(role)
        return ape_of(cons[f"C_{b}"], cons["V_g"]), ape_col(it, a), cons["scene"].to_numpy(object), None
    if kind == "cons_plate":
        cp, pl = cons_plates_of(ctx, arms=_cons_arms(spec)), ctx.plates(role)
        return cp[f"CE_{b}"].to_numpy(float), pl[f"E_{a}"].to_numpy(float), cp["scene"].to_numpy(object), None
    raise ValueError(kind)


def contrast_changed(items: pd.DataFrame, b: str, a: str, label_col: str = "scene", B: int = B_DEFAULT, seed: int = 0, frame: str = D4_FRAME) -> dict:
    """D4 (and its rows in S1 to S3, S11, S13): arm b minus arm a over the changed found items of arm b (3.5: all scenes resampled, empty replicates skipped and counted, B_eff in the interval and the p-value);
    frame 'changed_items_only' is the diagnostic (boot2 unchanged on the changed items alone)."""
    m = items[f"chg_{b}"].to_numpy(bool)
    x, y, lab = ape_col(items, b), ape_col(items, a), items[label_col].to_numpy(object)
    if frame == "all_scenes":
        d = boot2_all_scenes(x, y, m, lab, B, seed)
    elif m.any():
        d = paired(x[m], y[m], lab[m], np.median, B)
    else:
        d = {"n": 0, "point": float("nan"), "lo": float("nan"), "hi": float("nan"), "p": float("nan")}
    d["n_changed_found"] = int(m.sum())
    d["n_changed_scenes"] = int(items.loc[m, "scene"].nunique())
    d["frame"] = frame
    if m.any():
        d.update({"median_of_item_diffs": float(np.median(x[m] - y[m])), "share_improved": float(np.mean(x[m] < y[m])), "share_worse": float(np.mean(x[m] > y[m]))})
    else:
        d.update({"median_of_item_diffs": None, "share_improved": None, "share_worse": None})      # DECISIONS_13 e: no changed found item: not defined (null), not 0.0 (the interval and p are NaN, null in the summary)
    return d


def find_contrast(role: str, kind: str, b: str, a: str):
    for c in CONTRASTS:
        if c["role"] == role and c["kind"] == kind and c["b"] == b and c["a"] == a:
            return c
    return None


def run_contrast(ctx: Ctx, spec: dict) -> dict:
    """One contrast of the table (memoised): boot2 on the arrays of contrast_arrays; D4 in the registered frame (3.5) with the diagnostic next to it; D8 / D8e from the calorie read-out of eval.fullplates_kcal."""
    def run():
        if spec["kind"] == "kcal_plate":
            return kcal_contrast(ctx, spec)
        x, y, lab, m = contrast_arrays(ctx, spec)
        if spec["kind"] == "item_changed":
            it = ctx.items(spec["role"])
            d = contrast_changed(it, spec["b"], spec["a"], "scene", ctx.B)
            d["diagnostic_changed_items_only"] = contrast_changed(it, spec["b"], spec["a"], "scene", ctx.B, frame="changed_items_only")
        else:
            d = paired(x, y, lab, np.median, ctx.B)
            if len(x) and spec["kind"] in ("item", "cons_item"):
                d.update({"median_of_item_diffs": float(np.median(x - y)), "share_improved": float(np.mean(x < y)), "share_worse": float(np.mean(x > y))})
        d["text"] = spec["text"]
        return d
    return ctx.cached(("contrast", spec["id"]), run)


# ------------------------------------------------------------------------------------------------------------------------------ sensitivity rows (5)
def _istrue(s) -> np.ndarray:
    return np.array([str(x).strip().lower() == "true" for x in s], bool)


def _isfalse(s) -> np.ndarray:
    return np.array([str(x).strip().lower() == "false" for x in s], bool)


def suite(ctx: Ctx, items: pd.DataFrame, plates, label_col: str = "scene", arms=REGISTERED_ARMS) -> dict:
    """The absolute estimates of the registered arms and D1 to D5 on a set of scored items (a root, a root without some plates, family clusters); the plate contrast D5 only when `plates` is given."""
    out = {"n_items": int(len(items)), "n_scenes": int(items["scene"].nunique())}
    if not len(items):
        return out
    out["absolute"] = {a: absolute_items(items, a, ctx.B, label_col) for a in arms}
    for cid in ("D1", "D2", "D3"):
        b, a = CONTRAST_ARMS[cid]
        out[cid] = contrast_items(items, b, a, label_col=label_col, B=ctx.B)
    out["D4"] = contrast_changed(items, "T2_C1", "C1", label_col, ctx.B)
    if plates is not None and len(plates):
        out["D5"] = contrast_plates(plates, "T2_C1", "R0", B=ctx.B)
        out["absolute_plates"] = {a: absolute_plates(plates, a, ctx.B) for a in arms}
    else:
        out["D5"] = {"defined": False, "reason": "a plate holds items of several families (reading 4)" if label_col != "scene" else "no plates"}
    return out


def subset_rows(ctx: Ctx, role: str, masks: dict, contrasts=("D1", "D2", "D3"), arms=REGISTERED_ARMS) -> dict:
    """For each named item mask of root `role`: n, the median error of the arms (boot1) and the paired contrasts D1 to D3 (boot2), scenes as clusters."""
    it = ctx.items(role)
    out = {}
    for name, m in masks.items():
        sub = it[np.asarray(m, bool)]
        rec = {"n_items": int(len(sub)), "n_scenes": int(sub["scene"].nunique())}
        if len(sub):
            rec["median_ape"] = {a: single(ape_col(sub, a), sub["scene"].to_numpy(object), np.median, ctx.B) for a in arms}
            for cid in contrasts:
                b, a = CONTRAST_ARMS[cid]
                rec[cid] = contrast_items(sub, b, a, B=ctx.B)
        out[name] = rec
    return out


def s_root_suite(ctx: Ctx, role: str) -> dict:
    """S1, S2, S11: D1 to D5 and the absolute estimates on another root (sensor variant, repeat capture) as a single capture."""
    if not ctx.has(role):
        return {"status": f"missing: no root with the role {role} that has a replay (8.4)"}
    return suite(ctx, ctx.items(role), ctx.plates(role))


def s_family(ctx: Ctx) -> dict:
    """S3 (version 4): D2, D3, D6 and D9 with the food family of each scored item as the cluster label, B as the scene bootstrap, by the draws of frozen_score.boot2 itself (same generator, seed and order of draws); the
    clusters are the families that hold at least one scored item.  D1 is not repeated (H1-F is its family form); D4 and D5 get none."""
    none = {"defined": False, "reason": "S3 gives none for D4 and D5 (5)"}
    out = {"B": ctx.B, "D4": dict(none), "D5": dict(none)}
    for cid in ("D2", "D3", "D6", "D9"):
        spec = next(c for c in CONTRASTS if c["id"] == cid)
        ok, why = contrast_available(ctx, spec)
        if not ok:
            out[cid] = {"status": f"missing: {why}"}
            continue
        x, y, _, _ = contrast_arrays(ctx, spec)
        fam = (cons_of(ctx, arms=_cons_arms(spec)) if spec["kind"] == "cons_item" else ctx.items(spec["role"]))["family"].astype(str).to_numpy(object)
        out[cid] = {**paired(x, y, fam, np.median, ctx.B), "n_clusters": int(len(set(fam)))}
    return out


def s_all_three(ctx: Ctx) -> dict:
    """S12b: D6 and D9 for the items found in all three captures (the first scorer's boot2 on the rows of that stratum)."""
    out = {}
    for cid in ("D6", "D9"):
        spec = next(c for c in CONTRASTS if c["id"] == cid)
        ok, why = contrast_available(ctx, spec)
        if not ok:
            out[cid] = {"status": f"missing: {why}"}
            continue
        x, y, lab, _ = contrast_arrays(ctx, spec)
        m = cons_of(ctx, arms=_cons_arms(spec))["found_all"].to_numpy(bool)
        out[cid] = {**(paired(x[m], y[m], lab[m], np.median, ctx.B) if m.any() else {"n": 0}), "n_items_found_in_all_three": int(m.sum()), "n_items": int(len(m))}
    return out


def s_hold(ctx: Ctx) -> dict:
    """S4: D1 to D3 separately for the HOLD families and for the other family units (the hold list is an input)."""
    if not ctx.hold:
        return {"status": "not run: no hold list given"}
    h = ctx.items("main")["family"].astype(str).isin(set(ctx.hold)).to_numpy()
    return subset_rows(ctx, "main", {"HOLD families": h, "other family units": ~h})


def s_band(ctx: Ctx) -> dict:
    """S5: by true volume band (an edge goes to the upper band)."""
    vg = ctx.items("main")["V_g"].to_numpy(float)
    return subset_rows(ctx, "main", {name: (vg >= lo) & (vg < hi) for lo, hi, name in BANDS})


def s_strata(ctx: Ctx) -> dict:
    """S6: the first test's S3 to S6: fresh / seen families, scenes without an old-pool mesh, convex / concave (cut 0.8411, the scorer's own flag), recipe v1 / v2."""
    it = ctx.items("main")
    old = it.assign(_o=_istrue(it["mesh_in_old_pool"])).groupby("scene")["_o"].any()
    masks = {"fresh families": _istrue(it["family_fresh"]), "seen families": _isfalse(it["family_fresh"]),
             "scenes without an old-pool mesh": ~it["scene"].map(old).to_numpy(bool), "convex items": _istrue(it["convex"]), "concave items": _isfalse(it["convex"])}
    for rec in sorted({r for r in it["recipe"] if r}):
        masks[f"recipe {rec}"] = (it["recipe"] == rec).to_numpy()
    return subset_rows(ctx, "main", masks)


def no_stratum_counts(items: pd.DataFrame, plates: pd.DataFrame) -> dict:
    """S7 (DECISIONS_13 d): what is in no stratum, counted.  A plate with no replay row (gate path "none"), a plate whose replay rows disagree about the gate path ("disagree") and a plate on any other path than carve or plane
    is in no stratum, and so are its scored items (a missed item of a plate with a gate path is in that plate's stratum: the items take the path of their plate)."""
    pp, gp = plates["gate_path"].astype(str).to_numpy(), items["gate_path"].astype(str).to_numpy()
    out_pl, out_it = ~np.isin(pp, GP_STRATA), ~np.isin(gp, GP_STRATA)
    return {"n_plates": int(out_pl.sum()), "plates_without_replay_row": int((pp == GP_NONE).sum()), "plates_with_disagreeing_rows": int((pp == GP_DISAGREE).sum()),
            "plates_on_another_path": int((out_pl & (pp != GP_NONE) & (pp != GP_DISAGREE)).sum()), "n_plates_in_strata": int((~out_pl).sum()), "n_scored_items": int(out_it.sum())}


def s_path(ctx: Ctx) -> dict:
    """S7: by the chain's gate path of the plate (carve chosen, plane chosen)."""
    it = ctx.items("main")
    gp = it["gate_path"].astype(str).to_numpy()
    out = subset_rows(ctx, "main", {"carve chosen": gp == "carve", "plane chosen": gp == "plane"})
    out["no_stratum"] = no_stratum_counts(it, ctx.plates("main"))
    return out


def s_plates(ctx: Ctx) -> dict:
    """S8: plates with and without a missed item (D5 and the plate error of each arm on them); the chain's extras per plate, and per arm the share of the plate's volume that sits in the kept items that are no row."""
    it, pl = ctx.items("main"), ctx.plates("main")
    missed = it.assign(_m=(it["found"].to_numpy(int) == 0)).groupby("scene")["_m"].any()
    has = pl["scene"].map(missed).fillna(False).to_numpy(bool)
    out = {}
    for name, m in (("plates with a missed item", has), ("plates without a missed item", ~has)):
        sub = pl[m]
        rec = {"n_plates": int(len(sub))}
        if len(sub):
            rec["absolute_plates"] = {a: absolute_plates(sub, a, ctx.B) for a in REGISTERED_ARMS}
            rec["D5"] = contrast_plates(sub, "T2_C1", "R0", B=ctx.B)
            rec["extras_per_plate_chain"] = float(sub["extras"].mean())
            rec["absorbed_per_plate_chain"] = float(sub["absorbed"].mean())
        out[name] = rec
    shares = {}
    for a in ARM_ORDER:
        tot, nr = pl[f"T_{a}"].to_numpy(float), pl[f"NR_{a}"].to_numpy(float)
        pos = tot > 0
        shares[a] = {"mean_share_of_plate_volume": float(np.mean(nr[pos] / tot[pos])) if pos.any() else float("nan"), "pooled_share": float(nr.sum() / tot.sum()) if tot.sum() > 0 else float("nan")}
    out["non_row_volume_share_by_arm"] = shares
    out["chain_extras"] = {"extras_total": int(pl["extras"].sum()), "absorbed_total": int(pl["absorbed"].sum()), "plates": int(len(pl)), "plates_with_an_extra": int((pl["extras"] > 0).sum())}
    return out


def s_selection(ctx: Ctx) -> dict:
    """S9: BASE on the accepted scenes outside the all-four list against BASE on the listed scenes: the unchanged scorer's s9_report (not exercised on development data: there is no such root)."""
    if "s9" not in ctx.score_dirs or "main" not in ctx.score_dirs:
        return {"status": "not run: no root with the role s9"}
    return FS.s9_report(Path(ctx.score_dirs["main"]), Path(ctx.score_dirs["s9"]), ctx.B)





def s_consensus_all(ctx: Ctx) -> dict:
    """S12: the consensus of every arm (median of three), the mean of three, the consensus of two captures (the mean of captures 1 and 2, 1 and 3), and the spread between captures (docs/VAL_REPEAT.md 8.4 (e), by eval.valrep_consensus)."""
    if not all(ctx.has(r) for r in CONSENSUS_ROLES):
        return {"status": "missing: the replay of one of the three captures is not completed (8.4)"}
    from eval import valrep_consensus as VC
    items1 = ctx.items("main")
    out = {"median_of_three": {}, "mean_of_three": {}, "mean_of_two_1_2": {}, "mean_of_two_1_3": {}, "spread": {}}
    for label, how, roles, arms in (("median_of_three", "median", CONSENSUS_ROLES, ARM_ORDER), ("mean_of_three", "mean", CONSENSUS_ROLES, REGISTERED_ARMS),
                                    ("mean_of_two_1_2", "mean", ("main", "rep2"), REGISTERED_ARMS), ("mean_of_two_1_3", "mean", ("main", "rep3"), REGISTERED_ARMS)):
        cons = cons_of(ctx, how, roles, arms)
        fn = consensus_found(cons)
        lab = cons["scene"].to_numpy(object)
        for a in arms:
            e, sg = ape_of(cons[f"C_{a}"], cons["V_g"]), signed_of(cons[f"C_{a}"], cons["V_g"])
            out[label][a] = {"median_ape": single(e, lab, np.median, ctx.B), "median_signed_consensus_found": single(sg[fn], lab[fn], np.median, ctx.B), "paired_vs_capture_1": paired(e, ape_col(items1, a), lab, np.median, ctx.B),
                             "mean_ape": float(np.mean(e)), "share_le_10": float(np.mean(e <= 10.0)), "share_le_20": float(np.mean(e <= 20.0)), "p90_ape": float(np.percentile(e, 90)), "n_items": int(len(e))}
    dfs = [ctx.items(r) for r in CONSENSUS_ROLES]
    for a in ARM_ORDER:
        pop = {"pred": np.stack([d[f"V_{a}"].to_numpy(float) for d in dfs], axis=1), "truth": dfs[0]["V_g"].to_numpy(float), "found": np.stack([d["found"].to_numpy(int) for d in dfs], axis=1)}
        out["spread"][a] = VC.spread(pop)
    return out


def s_no_fallback(ctx: Ctx) -> dict:
    """S13: D1 to D5 without the plates on which the fallback of 2.2 was used (root main), the same for every other root that has such plates, and D6 and D9 without the plates that fell back in any of the three captures.  It
    is printed beside the labels that carry 'with k plates on the fallback' and decides nothing."""
    j = ctx.J["main"]
    bad = set(j.facts["fallback_plates"])
    keep_i, keep_p = ~j.items["scene"].isin(bad).to_numpy(), ~j.plates["scene"].isin(bad).to_numpy()
    out = suite(ctx, j.items[keep_i].reset_index(drop=True), j.plates[keep_p].reset_index(drop=True))
    out["plates_left_out"] = sorted(bad)
    out["roots"] = {}
    for role in ("sensor_nom", "rep2", "rep3"):
        if role in ctx.J and ctx.J[role].facts["fallback_plates"] and fallback_k(ctx, role) > 0:
            jr = ctx.J[role]
            br = set(jr.facts["fallback_plates"])
            out["roots"][role] = {**suite(ctx, jr.items[~jr.items["scene"].isin(br).to_numpy()].reset_index(drop=True), jr.plates[~jr.plates["scene"].isin(br).to_numpy()].reset_index(drop=True)), "plates_left_out": sorted(br)}
    bad_any = set().union(*[set(ctx.J[r].facts["fallback_plates"]) for r in CONSENSUS_ROLES if r in ctx.J])
    if bad_any and all(ctx.has(r) for r in CONSENSUS_ROLES):
        cw = {"plates_left_out": sorted(bad_any)}
        for cid in ("D6", "D9"):
            x, y, lab, _ = contrast_arrays(ctx, next(c for c in CONTRASTS if c["id"] == cid))
            m = ~np.isin(lab, sorted(bad_any))
            cw[cid] = paired(x[m], y[m], lab[m], np.median, ctx.B) if m.any() else {"n": 0}
        out["consensus_without_fallback_plates"] = cw
    return out


def s_floor(ctx: Ctx) -> dict:
    """S14: the run-to-run floor: BASE on the identical stock scans of the roots main, rep2, rep3 (the chain's own rows of arm BASE): median error with interval per root and the paired differences between roots."""
    bases = {r: ctx.base[r] for r in CONSENSUS_ROLES if ctx.base.get(r) is not None}
    if len(bases) < 2:
        return {"status": "not run: arm BASE rows of at least two of the roots main, rep2, rep3 are needed"}
    out = {"absolute": {r: {**single(b["ape"].to_numpy(float), b["scene"].to_numpy(object), np.median, ctx.B), "n_items": int(len(b))} for r, b in bases.items()}, "paired": {}}
    names = list(bases)
    for i in range(len(names)):
        for k in range(i + 1, len(names)):
            a, b = bases[names[i]], bases[names[k]]
            key = f"{names[k]} - {names[i]}"
            if list(zip(a["scene"], a["gid"])) != list(zip(b["scene"], b["gid"])):
                out["paired"][key] = {"status": "the two roots do not hold the same scored items"}
                continue
            d = paired(b["ape"].to_numpy(float), a["ape"].to_numpy(float), a["scene"].to_numpy(object), np.median, ctx.B)
            d["share_identical_V_hat"] = float(np.mean(rel_equal(a["V_hat"].to_numpy(float), b["V_hat"].to_numpy(float), 1e-9)))
            out["paired"][key] = d
    return out


def s_shapes(ctx: Ctx) -> dict:
    """S15: mean error, 90th percentile, share within 10 and 20 % of the arms of D1 to D3, and their paired differences (the same statistic on both arms, scenes resampled jointly)."""
    it = ctx.items("main")
    out = {"absolute": {a: {k: v for k, v in absolute_items(it, a, ctx.B).items() if k in ("mean_ape", "mean_ape_cap100", "p90_ape", "share_le_10", "share_le_20")} for a in ARM_ORDER}, "paired": {}}
    for cid in ("D1", "D2", "D3"):
        b, a = CONTRAST_ARMS[cid]
        out["paired"][cid] = {name: contrast_items(it, b, a, stat=fn, B=ctx.B) for name, fn in (("mean", np.mean), ("p90", p90), ("share_le_10", share_le(10.0)), ("share_le_20", share_le(20.0)))}
    return out


def s_seeds(ctx: Ctx) -> dict:
    """S16: the registered intervals (D1 to D6, D9) at the further seeds (reading 10): per contrast the number of seeds whose interval excludes 0, the number whose upper end is below 0, the range of the two ends."""
    out = {"seeds": [int(ctx.seeds[0]), int(ctx.seeds[-1]), len(ctx.seeds)] if len(ctx.seeds) else [], "label_of_record": "seed 0 (the registered run); S16 changes no label (5)", "contrasts": {}}
    for spec in CONTRASTS:
        if not spec["registered"] or not contrast_available(ctx, spec)[0]:
            continue
        x, y, lab, m = contrast_arrays(ctx, spec)
        rows = [boot2_all_scenes(x, y, m, lab, ctx.B, s) if m is not None else boot2_seeded(x, y, lab, np.median, ctx.B, s) for s in ctx.seeds]
        lo, hi = np.array([r["lo"] for r in rows], float), np.array([r["hi"] for r in rows], float)
        out["contrasts"][spec["id"]] = {"n_seeds": len(rows), "n_exclude_0": int(((lo > 0) | (hi < 0)).sum()) if len(rows) else 0, "n_upper_below_0": int((hi < 0).sum()) if len(rows) else 0,
                                        "lo_range": [float(np.nanmin(lo)), float(np.nanmax(lo))] if len(rows) and np.isfinite(lo).any() else None,
                                        "hi_range": [float(np.nanmin(hi)), float(np.nanmax(hi))] if len(rows) and np.isfinite(hi).any() else None,
                                        "registered_interval": {k: run_contrast(ctx, spec)[k] for k in ("point", "lo", "hi")}}
    return out


def s_extra_arms(ctx: Ctx) -> dict:
    """S19: CV, T2(C2) and the cap on the shipped volume T2(R0): absolute estimates and the paired difference to R0; the changed items by truth (chips, not chips); names outside the table."""
    it, pl, facts = ctx.items("main"), ctx.plates("main"), ctx.J["main"].facts
    out = {"absolute": {}, "paired_vs_R0": {}, "changed_by_truth": {}, "names_outside_table_kept_items": facts.get("names_outside_table_kept_items", {}), "names_outside_table_found_items": facts.get("names_outside_table_found_items", {}),
           "forced_carve_fell_back": {"kept_rows": facts["carve_unavailable_rows"], "found_items": facts["carve_unavailable_found"]}}
    for a in ("CV", "T2_C2", "T2_R0"):
        out["absolute"][a] = {**absolute_items(it, a, ctx.B), "plates": absolute_plates(pl, a, ctx.B)}
        out["paired_vs_R0"][a] = contrast_items(it, a, "R0", B=ctx.B)
    chips = (it["true_name"].astype(str).str.strip() == FT.CHIPS).to_numpy()
    for a in CAP_ARMS:
        m = it[f"chg_{a}"].to_numpy(bool)
        rec = {"changed_found": int(m.sum()), "chips_by_truth": int((m & chips).sum()), "not_chips_by_truth": int((m & ~chips).sum()),
               "not_chips": [{"scene": s, "gid": int(g), "chain_name": n, "true_name": t} for s, g, n, t in zip(it.loc[m & ~chips, "scene"], it.loc[m & ~chips, "gid"], it.loc[m & ~chips, "item_name"], it.loc[m & ~chips, "true_name"])]}
        if m.any():
            rec["median_ape_before"] = float(np.median(ape_col(it, CAP_ARMS[a])[m]))
            rec["median_ape_after"] = float(np.median(ape_col(it, a)[m]))
        out["changed_by_truth"][a] = rec
    return out


def s_calories(ctx: Ctx) -> dict:
    """S17: calories by volume arm, descriptive (D8 on path K, D8e on path E for C1, C2, T2(C1), T2(C2); the calorie terms of CONFIRM_ANATOMY section 4; the conversion factor by gate path; names priced differently between roots)."""
    if not ctx.kcal:
        return {"status": "not computed: no run JSON of the chain was given for any root"}
    return kcal_s17(ctx)


SENSITIVITY = (                                                                                  # 5: id, text, function, arguments (data; a row is an entry of this table; S18 is not part of the arm scorer)
    ("S1", "D1 to D5 and the absolute estimates under lidar_v3b nominal", s_root_suite, {"role": "sensor_nom"}),
    ("S2", "the same under lidar_v3b high", s_root_suite, {"role": "sensor_high"}),
    ("S3", "D2, D3, D6 and D9 with family-clustered intervals (D1 is H1-F; none for D4 and D5)", s_family, {}),
    ("S4", "D1 to D3 for the HOLD families and for the other family units", s_hold, {}),
    ("S5", "by true volume band", s_band, {}),
    ("S6", "by recipe, old-pool mesh, family freshness, convexity (first test S3 to S6)", s_strata, {}),
    ("S7", "by the chain's gate path", s_path, {}),
    ("S8", "plates with and without a missed item; extras and their share of the volume", s_plates, {}),
    ("S9", "selection check: BASE on the accepted scenes outside the all-four list", s_selection, {}),
    ("S11_rep2", "D1 to D5 on repeat capture 2 as a single capture", s_root_suite, {"role": "rep2"}),
    ("S11_rep3", "D1 to D5 on repeat capture 3 as a single capture", s_root_suite, {"role": "rep3"}),
    ("S12", "consensus of every arm, of two captures, spread between captures", s_consensus_all, {}),
    ("S12b", "D6 and D9 for the items found in all three captures", s_all_three, {}),
    ("S13", "D1 to D5 without the plates on which the fallback was used", s_no_fallback, {}),
    ("S14", "run-to-run floor: BASE on the identical stock scans of main, rep2, rep3", s_floor, {}),
    ("S15", "mean error, 90th percentile, shares within 10 and 20 % for D1 to D3", s_shapes, {}),
    ("S16", "the registered intervals at 100 further seeds", s_seeds, {}),
    ("S17", "calories by volume arm: D8, D8e, calorie terms, conversion factor by gate path, names priced differently", s_calories, {}),
    ("S19", "CV, T2(C2), T2(R0); the changed items by truth; names outside the table", s_extra_arms, {}),
)


SENS_NEED_ARMS = ("S3", "S4", "S5", "S6", "S7", "S8", "S13", "S15", "S19")                       # the rows that read the arms of root main: missing when main was not scored


def run_sensitivity(ctx: Ctx, log=print) -> dict:
    out = {}
    for sid, text, fn, kw in SENSITIVITY:
        t0 = time.time()
        if sid in SENS_NEED_ARMS and not ctx.has("main"):
            rec = {"status": f"missing: root main was not scored ({why_missing(ctx, 'main')}): NOT TESTED (8.4)"}
        else:
            rec = fn(ctx, **kw)
        out[sid] = {"text": text, **rec} if isinstance(rec, dict) else {"text": text, "value": rec}
        log(f"  {sid}: {time.time() - t0:.0f} s")
    return out


# ------------------------------------------------------------------------------------------------------------------------------ the roots file, the loader, the verification of the inputs
ROLE_OF_NAME = {"main": "main", "v3b_nom": "sensor_nom", "v3b_high": "sensor_high", "rep2": "rep2", "rep3": "rep3", "s9": "s9"}
NO_REPLAY_ROLES = ("s9",)                                                                     # the launcher runs no replay on s9 (2.1, 2.2)


def layout(base, tv_base=None, roots=None, scene_list=None, no_replay=(), lists_dir=None, list_name="T2") -> dict:
    """The roots file of the sealed layout: chain roots BASE/<name> (score/, runs/FROZEN1), replay outputs TV_BASE/<name> (TV_BASE = dirname(BASE)/tv unless given or set in the environment TV_BASE).  The roots whose
    score directory exists; a root named in `no_replay` (the launcher's record: its replay was not completed, 8.4) is listed without a replay.  Reads no data."""
    base = Path(base)
    tv_base = Path(tv_base or os.environ.get("TV_BASE") or (base.parent / "tv"))
    out = {}
    for name in (roots or list(ROLE_OF_NAME)):
        if not (base / name / "score" / "rows_items.csv").is_file():
            continue
        s = {"role": ROLE_OF_NAME.get(name, name), "score_dir": str(base / name / "score"), "hash_root": str(base / name), "runs_dir": str(base / name / "runs" / ARM_NAME), "root_tag": name}
        if s["role"] not in NO_REPLAY_ROLES and name not in set(no_replay):
            s["tv_root"] = str(tv_base / name)
        if s["role"] not in NO_REPLAY_ROLES:
            own = Path(lists_dir) / name / f"{list_name}.txt" if lists_dir else None
            if own is not None and own.is_file():                                                  # DECISIONS_10 item 3: the seal's list of this root (lists/<root>/T2.txt beside SEAL2.json)
                s["scene_list"] = str(own)
            elif scene_list:
                s["scene_list"] = str(scene_list)
        out[name] = s
    return out


def read_scene_list(p) -> list:
    """Scene ids of a list: one id per line, or `set<TAB>scan dir` lines (the id is the directory name)."""
    ids = []
    for ln in Path(p).read_text().splitlines():
        if ln.strip():
            ids.append(Path(ln.split("\t")[1].strip()).name if "\t" in ln else ln.split()[0])
    if len(set(ids)) != len(ids):
        _fail(f"{p}: a scene is listed twice")
    return ids


def load_roots_file(p) -> dict:
    spec = json.loads(Path(p).read_text())
    out = {}
    for name, s in spec.items():
        r = dict(s)
        r["name"] = name
        r["role"] = s.get("role", ROLE_OF_NAME.get(name, name))
        if r["role"] not in ROLES:
            _fail(f"root {name}: unknown role {r['role']!r}")
        if "score_dir" not in r:
            _fail(f"root {name}: no score_dir")
        if r.get("tv_root"):
            tv = Path(r["tv_root"])
            r.setdefault("tv_rows", str(tv / "rows.csv"))
            r.setdefault("tv_manifest", str(tv / "manifest.json"))
            r.setdefault("tv_record", str(tv / "tv.sha256"))
        out[name] = r
    roles = [r["role"] for r in out.values()]
    if len(set(roles)) != len(roles):
        _fail("two roots have the same role")
    return out


def verify_tv(tv_root) -> list:
    """The replay's record: eval.c2_threevol.verify_rows (recomputes tv.sha256 over the cell files, rows.csv, manifest.json and CODE_COMMIT); [] = verified, else the problems."""
    try:
        from eval import c2_threevol as C2TV
    except Exception as e:                                                                         # noqa: BLE001
        return [f"eval.c2_threevol cannot be imported ({type(e).__name__}: {e}): tv.sha256 cannot be verified"]
    return list(C2TV.verify_rows(tv_root))


def verify_rows_sha(hash_root, score_dir) -> list:
    """The chain root's record: rows.sha256 (written by the first scorer before it read a row) against the run tree as it is now (frozen_score.hash_run_tree)."""
    rec = Path(score_dir) / "rows.sha256"
    if not rec.is_file():
        return [f"{rec} does not exist"]
    want = rec.read_text().split()[0]
    got = FS.hash_run_tree(Path(hash_root))
    return [] if got == want else [f"the run tree {hash_root}/runs hashes to {got[:16]}, rows.sha256 says {want[:16]}"]


def check_sealed_mode(manifest_path, development_replay: bool = False) -> list:
    """DECISIONS_5: the replay's manifest field sealed_mode.exit = {case, code, ...} (eval.c2_threevol): the code decides nothing (version 6: it is recorded in the identity record, the bands of 3.7 decide); a block without the exit decision is refused; a manifest without the block is refused unless the development option is given (version 5)."""
    p = Path(manifest_path)
    if not p.is_file():
        return [f"{p} does not exist"]
    try:
        man = json.loads(p.read_text())
    except ValueError as e:
        return [f"{p} does not parse ({e})"]
    sm = man.get("sealed_mode")
    if not sm and not development_replay:
        return ["the replay's manifest has no sealed_mode block: refused (a development replay is accepted only with --allow-development-replay)"]
    if not sm:
        return []                                                                                  # a development replay: no sealed_mode block (reading 18)
    ex = sm.get("exit") if isinstance(sm, dict) else None
    if ex is None:
        return ["the replay's manifest has a sealed_mode block without the exit decision: the root is refused"]
    return []                                                                                        # version 6 (planner): the collector's exit code and the exit block are recorded (sealed_mode_of) and decide nothing; the bands of 3.7 decide


def sealed_mode_of(manifest) -> dict:
    """What the replay's manifest says about its exit decision, for the identity record."""
    ex = ((manifest or {}).get("sealed_mode") or {}).get("exit")
    if ex is None:
        return {"present": False}
    if not isinstance(ex, dict):
        return {"present": True, "raw": ex}
    return {"present": True, **{k: ex.get(k) for k in ("case", "code", "registered_identity_failures", "other_identity_failures", "blocking")}}


REPLAY_RECORDS = ("tv_sha256", "sealed_mode_exit")                                              # the replay's own records: a problem in one of them makes the root's replay "not completed" (DECISIONS_10 item 1)
NO_REPLAY_STATEMENT = "no root has a replay: the arithmetic arms are NOT TESTED"                  # DECISIONS_10 item 6


def verify_root(spec: dict, development_replay: bool = False, only=None) -> dict:
    """The records of a root, where the roots file names them: tv.sha256 and the manifest's sealed_mode.exit of the replay, rows.sha256 of the chain root; each is a list of problems or None (not applicable).  `only` names the
    records to read (the others stay None)."""
    out = {"tv_sha256": None, "rows_sha256": None, "sealed_mode_exit": None}
    want = set(out) if only is None else set(only)
    if spec.get("tv_rows"):
        if "tv_sha256" in want:
            out["tv_sha256"] = verify_tv(Path(spec["tv_record"]).parent if spec.get("tv_record") else Path(spec["tv_rows"]).parent)
        if "sealed_mode_exit" in want:
            if spec.get("tv_manifest"):
                out["sealed_mode_exit"] = check_sealed_mode(spec["tv_manifest"], development_replay)
            elif not development_replay:
                out["sealed_mode_exit"] = ["the roots file names no replay manifest: the sealed_mode.exit decision cannot be read (refused; a development replay is accepted only with --allow-development-replay)"]
    if spec.get("hash_root") and "rows_sha256" in want:
        out["rows_sha256"] = verify_rows_sha(spec["hash_root"], spec["score_dir"])
    return out


def split_unverified_replays(roots: dict, development_replay: bool = False) -> tuple:
    """DECISIONS_10 item 1 (8.4): a root whose replay record does not verify (tv.sha256 over the replay's files, or the manifest's sealed_mode.exit decision) is a root whose replay did not complete, for THAT root only: it is carried
    like a root without a replay (R0 = the published volume and no other arm; what its arms feed is NOT TESTED as 8.4 says per root) and no other root is affected.  Returns (the roots, with the replay keys of such a root removed and
    `replay_not_completed` = {record: first problems}; {root: {record: problems}}).  The input is not changed.  The chain root's own record (rows.sha256) is not read here: it still refuses (reading 36)."""
    out, bad = {}, {}
    for n, s in roots.items():
        out[n] = s
        if not s.get("tv_rows"):
            continue
        probs = {k: list(p) for k, p in verify_root(s, development_replay, only=REPLAY_RECORDS).items() if p}
        if probs:
            out[n] = {**{k: x for k, x in s.items() if k not in ("tv_root", "tv_rows", "tv_manifest", "tv_record")}, "replay_not_completed": {k: p[:3] for k, p in probs.items()}}
            bad[n] = probs
    return out, bad


def write_no_replay_record(roots: dict, out_dir, mods: dict, rep, log=print) -> dict:
    """DECISIONS_10 item 6: no root has a replay (none is listed with one, or every replay record failed): stage 1 has nothing to run and ends cleanly with a record that says so (exit 0); stage 2 then writes the summary that says NOT TESTED."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    doc = {"schema": SCHEMA, "written": time.strftime("%Y-%m-%d %H:%M:%S %Z"), "statement": NO_REPLAY_STATEMENT, "modules": mods, "repair": rep,
           "roots": {n: {"role": s["role"], "listed_without_replay": not s.get("replay_not_completed"), "replay_not_completed": s.get("replay_not_completed"), "inputs": input_hashes(s)} for n, s in roots.items()}}
    with open(out_dir / "NO_REPLAY.json", "x") as f:
        f.write(json.dumps(_clean(doc), indent=1))
    log(NO_REPLAY_STATEMENT)
    return {}


def input_hashes(spec: dict) -> dict:
    sd = Path(spec["score_dir"])
    files = {"rows_items.csv": sd / "rows_items.csv", "rows_scenes.csv": sd / "rows_scenes.csv", "summary.json": sd / "summary.json"}
    for k in ("tv_rows", "tv_manifest", "tv_record", "scene_list"):
        if spec.get(k) and Path(spec[k]).is_file():
            files[k] = Path(spec[k])
    return {k: sha256_file(p) for k, p in files.items()}


class RootData:
    def __init__(self, name, spec, items, scenes, tv, base, published, manifest):
        self.name, self.spec, self.items, self.scenes, self.tv, self.base, self.published, self.manifest = name, spec, items, scenes, tv, base, published, manifest


def load_root(name: str, spec: dict, verify: bool = True, development_replay: bool = False) -> RootData:
    """Reads one root: the published rows of arm FROZEN1 (and BASE), the summary, and (for a root with a replay) the replay's rows AFTER their records have been verified.  Refused when a record does not verify."""
    if verify:
        for k, probs in verify_root(spec, development_replay).items():
            if probs:
                _fail(f"{name}: {k} does not verify: {'; '.join(probs[:3])}")
    sd = Path(spec["score_dir"])
    raw_items, raw_scenes = _read_str(sd / "rows_items.csv"), _read_str(sd / "rows_scenes.csv")
    published = json.loads((sd / "summary.json").read_text())
    items, scenes = typed_items(raw_items, ARM_NAME), typed_scenes(raw_scenes, ARM_NAME)
    base = typed_items(raw_items, "BASE") if (raw_items["arm"] == "BASE").any() else None
    tv, manifest = None, None
    if spec.get("tv_rows"):
        raw_tv = _read_str(spec["tv_rows"])
        if spec.get("root_tag") and "root_tag" in raw_tv.columns and set(raw_tv["root_tag"]) - {spec["root_tag"]}:
            _fail(f"{name}: the replay rows carry root_tag {sorted(set(raw_tv['root_tag']))}, expected {spec['root_tag']}")
        tv = typed_replay(raw_tv)
        if spec.get("tv_manifest"):
            manifest = json.loads(Path(spec["tv_manifest"]).read_text())
            if "rows" in manifest and int(manifest["rows"]) != len(tv):
                _fail(f"{name}: the replay manifest says {manifest['rows']} rows, the file holds {len(tv)}")
    if spec.get("scene_list"):
        ids = read_scene_list(spec["scene_list"])
        if spec.get("restrict"):
            keep = set(ids)
            items, scenes = items[items["scene"].isin(keep)].reset_index(drop=True), scenes[scenes["scene"].isin(keep)].reset_index(drop=True)
            base = base[base["scene"].isin(keep)].reset_index(drop=True) if base is not None else None
            tv = tv[tv["scene"].isin(keep)].reset_index(drop=True) if tv is not None else None
        if set(scenes["scene"]) != set(ids):
            _fail(f"{name}: the scored scenes are not the listed scenes (listed {len(ids)}, scored {scenes['scene'].nunique()}; missing {sorted(set(ids) - set(scenes['scene']))[:5]}, extra {sorted(set(scenes['scene']) - set(ids))[:5]})")
    return RootData(name, spec, items, scenes, tv, base, published, manifest)


def check_seal(seal_path, scenes) -> dict:
    """The seal file must parse with the schema of the seal (eval.c2_threevol.load_seal) and name every scene scored; its own verification is the launcher's and the first scorer's job."""
    from eval import c2_threevol as C2TV
    try:
        seal, sha = C2TV.load_seal(seal_path)
    except C2TV.SealRefused as e:
        _fail(str(e))
    out = sorted(set(scenes) - set(seal["scene_ids"]))
    if out:
        _fail(f"scenes that are not in the seal: {out[:5]} ({len(out)})")
    return {"seal_sha256": sha, "seal_commit": str(seal["commit"])[:12], "scenes_in_seal": len(seal["scene_ids"])}


def chain_only_join(name: str, items: pd.DataFrame, scenes: pd.DataFrame) -> Joined:
    """A root whose replay is not there (8.4): the shipped volume R0 only (the published V_hat of a found item, 0 for a missed one) and the published plate totals.  Enough for R6 (D9); no other arm exists for it."""
    found = items["found"].to_numpy(int) == 1
    it = items.copy()
    it["V_R0"] = np.where(found, it["V_hat"].to_numpy(float), 0.0)
    pl = scenes.copy().reset_index(drop=True)
    pl["true_total"] = pl["scene"].map(it.groupby("scene")["V_g"].sum()).to_numpy(float)
    pl["T_R0"] = pl["true_total"].to_numpy(float) * (1.0 + pl["tot_v_sgn"].to_numpy(float) / 100.0)
    pl["E_R0"], pl["S_R0"] = pl["tot_v_ape"].to_numpy(float), pl["tot_v_sgn"].to_numpy(float)
    return Joined(name, it, pd.DataFrame(), pl, {"chain_only": True, "scored_items": int(len(it)), "plates": int(len(pl))})


def identity_path(identity_dir, name: str) -> Path:
    return Path(identity_dir) / f"identity_{name}.json"


# ------------------------------------------------------------------------------------------------------------------------------ calories of the volume arms (2.3, rows D8, D8e, S17): eval.fullplates_kcal, imported, not copied
def read_run_tables(runs_dir) -> tuple:
    """The kept chain items of the run JSON under `runs_dir` (the files directly, or one directory per scene set: runs/FROZEN1/<set>/<scene>.json), by eval.fullplates_kcal.read_runs.  A file with an error entry (a crashed
    cell) holds no kept item and is listed.  Returns (table, {scene: sha256}, {scene: status}, crashed scenes); an empty table when there is no run JSON."""
    import tempfile
    from eval import fullplates_kcal as FK
    root = Path(runs_dir) if runs_dir else None
    if root is None or not root.is_dir():
        return pd.DataFrame(), {}, {}, []
    dirs = ([root] if any(root.glob("*.json")) else []) + sorted(d for d in root.iterdir() if d.is_dir() and any(d.glob("*.json")))
    frames, sha, status, crashed = [], {}, {}, []
    for d in dirs:
        with tempfile.TemporaryDirectory() as td:
            n = 0
            for f in sorted(d.glob("*.json")):
                if "error" in json.loads(f.read_bytes()):
                    crashed.append(f.stem)
                    continue
                os.symlink(f.resolve(), Path(td) / f.name)
                n += 1
            if n:
                fr, sh, st = FK.read_runs(Path(td))
                frames.append(fr)
                sha.update(sh)
                status.update(st)
    return (pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()), sha, status, sorted(crashed)


def build_kept(j: Joined, runs: pd.DataFrame, hold=()) -> pd.DataFrame:
    """One row per kept chain item of the run JSON (the items that are rows and those that are not), with the replay's volumes where the item has a served replay row, the volume under every arm (an item that is not served takes
    its v_stock in every arm: the published V_hat for a row, the pipeline volume of the JSON otherwise), and the truth of the row items."""
    tv = j.tv.copy()
    tv["item"] = tv["chain_item_id"].astype(int)
    cols = ["scene", "item", "v_stock", "v_carve", "v_plane_used", "footprint_cm2", "height_med_mm", "gate_path", "served", "a1"] + [f"V_{a}" for a in ARM_ORDER] + [f"chg_{a}" for a in CAP_ARMS]
    kept = runs.merge(tv[cols].rename(columns={"v_stock": "tv_v_stock"}), on=["scene", "item"], how="outer", validate="one_to_one", indicator=True)
    if (kept["_merge"] == "right_only").any():
        _fail(f"{j.name}: {int((kept['_merge'] == 'right_only').sum())} replay rows are for kept items that the run JSON does not hold")
    kept["has_row"] = (kept["_merge"] == "both").to_numpy(bool)
    kept = kept.drop(columns="_merge")
    kept["served"] = kept["served"].eq(True).to_numpy(bool)
    found = j.items[j.items["found"].to_numpy(int) == 1][["scene", "row_item", "gid", "family", "true_kcal", "V_g", "V_hat"]].rename(columns={"row_item": "item"})
    found["item"] = found["item"].astype(int)
    kept = kept.merge(found, on=["scene", "item"], how="left")
    kept["is_row"] = kept["gid"].notna().astype(int)
    pipe = np.where(np.isfinite(kept["volume_pipeline_ml"].to_numpy(float)), kept["volume_pipeline_ml"].to_numpy(float), kept["volume_ml"].to_numpy(float))
    fallback_v = np.where(kept["is_row"].to_numpy(int) == 1, kept["V_hat"].to_numpy(float), pipe)
    srv = kept["served"].to_numpy(bool)
    kept["v_stock"] = fallback_v                                                                   # R0 = the published volume (V_hat of a row, the run file's volume otherwise), served or not
    kept["v_plane"] = np.where(srv, kept["v_plane_used"].to_numpy(float), kept["v_stock"].to_numpy(float))
    kept["v_carve"] = np.where(srv, kept["v_carve"].to_numpy(float), kept["v_stock"].to_numpy(float))
    for a in ARM_ORDER:
        kept[f"V_{a}"] = np.where(srv, kept[f"V_{a}"].to_numpy(float), kept["v_stock"].to_numpy(float))
    for a in CAP_ARMS:
        kept[f"chg_{a}"] = kept[f"chg_{a}"].eq(True).to_numpy(bool) & srv
    kept["gid"] = kept["gid"].fillna(-1).astype(int)
    kept["family"] = kept["family"].fillna("")
    kept["hold"] = kept["family"].isin(set(hold)).astype(int)
    kept["root"] = j.name
    kept["gate_path"] = kept["scene"].map(dict(zip(j.plates["scene"], j.plates["gate_path"]))).to_numpy()
    return kept.sort_values(["scene", "item"]).reset_index(drop=True)


@functools.lru_cache(maxsize=None)
def _arm_cell_class():
    from eval import fullplates_kcal as FK

    class ArmCell(FK.Cell):
        """eval.fullplates_kcal.Cell with the arm scorer's own volumes (amendment A1, the fallback of 2.2) in place of the volumes that Cell.__init__ recomputes by the development convention; everything else (pop, med, the tables) is Cell's."""

        def __init__(self, root, kept, scored, plates, vols, aff):
            self.root = root
            self.kept, self.scored, self.plates = kept.reset_index(drop=True), scored.reset_index(drop=True), plates.reset_index(drop=True)
            self.pop = sorted(self.plates.loc[self.plates["kcal_pop"] == 1, "scene"].astype(str))
            self.vols, self.aff = vols, aff
            self.med = FK.name_medians(self.kept["name"], self.kept["kcal"], self.kept["v_stock"])
    return ArmCell


def kcal_root(j: Joined, runs: pd.DataFrame, hold, B: int, score: bool) -> dict:
    """The calories of one root: the kept table with path-K and path-E calories per arm (eval.fullplates_kcal.item_calories) and, when `score`, the read-out of eval.fullplates_kcal.score_cell on an ArmCell."""
    from eval import fullplates_kcal as FK
    kept = build_kept(j, runs, hold)
    vols = {a: kept[f"V_{a}"].to_numpy(float) for a in FK.ARMS}
    aff = {a: kept[f"chg_{a}"].to_numpy(bool) for a in ("T2_C1", "T2_C2")}
    scored = j.items.assign(root=j.name, hold=j.items["family"].isin(set(hold)).astype(int))[list(FK.SCORED_COLS)].sort_values(["scene", "gid"]).reset_index(drop=True)
    cell = _arm_cell_class()(j.name, kept, scored, j.plates, vols, aff)
    for path in FK.PATHS:
        kv, _ = FK.item_calories(cell.kept, cell.vols, path, cell.med)
        for a in FK.ARMS:
            kept[f"kcal_{path}_{a}"] = kv[a]
    rec = FK.score_cell(cell, B)[0] if score else None
    return {"kept": kept, "rec": rec, "cell_pop_plates": len(cell.pop)}


def kcal_contrast(ctx: Ctx, spec: dict) -> dict:
    """D8 / D8e: T2(C1) - R0, median per-plate calorie error on path K / E (eval.fullplates_kcal.plate_stats on the kcal_pop plates; descriptive: its own draws, no p-value)."""
    pl = ctx.kcal[spec["role"]]["rec"]["paths"][spec["path"]]["plate"]
    st, dr = pl[spec["b"]], pl[spec["b"]]["diff_R0"]
    return {"n": st["n_plates"], "point": dr["diff"], "lo": dr["lo"], "hi": dr["hi"], "p": float("nan"), "median_ape_arm": st["median_ape"], "median_ape_R0": pl["R0"]["median_ape"], "text": spec["text"],
            "source": "eval.fullplates_kcal.plate_stats (descriptive, its own draws and seed)"}


def kcal_s17(ctx: Ctx) -> dict:
    """S17: D8 and D8e for C1, C2, T2(C1), T2(C2); the calorie terms per arm; the conversion factor (mass volume over the reported volume v_stock) by gate path; the number of names priced differently between roots."""
    out = {"readouts": {}, "conversion_factor_by_gate_path": {}}
    for role, k in ctx.kcal.items():
        if k.get("rec"):
            paths = k["rec"]["paths"]
            out["readouts"][role] = {"n_plates_pop": k["rec"]["n_plates_pop"], "thin_cap_items_pop": k["rec"]["thin_cap_items_pop"],
                                     "plates": {p: {a: paths[p]["plate"][a] for a in ("R0", "C1", "C2", "T2_C1", "T2_C2")} for p in paths}, "terms": {p: paths[p]["terms"] for p in paths},
                                     "special_cases_pop": {p: paths[p]["special_cases_pop"] for p in paths}}
        kept = k["kept"]
        f = (kept["mass_volume_ml"] / kept["v_stock"]).to_numpy(float)
        ok = np.isfinite(f) & (kept["v_stock"].to_numpy(float) > 0)
        out["conversion_factor_by_gate_path"][role] = {gp: {"n": int((ok & (kept["gate_path"].astype(str) == gp).to_numpy()).sum()),
                                                            "median": float(np.median(f[ok & (kept["gate_path"].astype(str) == gp).to_numpy()])) if (ok & (kept["gate_path"].astype(str) == gp).to_numpy()).any() else None}
                                                       for gp in sorted(set(kept["gate_path"].astype(str)))}
    per_root = {}
    for role, k in ctx.kcal.items():
        kept = k["kept"]
        d = kept[np.isfinite(kept["per100_kcal"].to_numpy(float))]
        per_root[role] = {FT.norm_name(n): sorted({round(float(v), 9) for v in g}) for n, g in d.groupby("name")["per100_kcal"]}
    names = sorted(set().union(*[set(v) for v in per_root.values()])) if per_root else []
    differ = [n for n in names if len({tuple(v[n]) for v in per_root.values() if n in v}) > 1]
    out["names_priced_differently_between_roots"] = {"count": len(differ), "names": differ[:50], "names_compared": len(names), "roots": sorted(per_root)}
    return out


def read_truth(scene_list_path, scenes) -> pd.DataFrame | None:
    """asset_id and true mass of every scored item from the gt.json of the scan directories of a `set<TAB>scan dir` scene list (the unchanged scorer's load_gt); None when the list names no scan directory (reading 17)."""
    if not scene_list_path:
        return None
    rows = []
    want = set(scenes)
    for ln in Path(scene_list_path).read_text().splitlines():
        if "\t" not in ln:
            continue
        sd = Path(ln.split("\t")[1].strip())
        if sd.name not in want:
            continue
        for i in FS.load_gt(sd)["items"]:
            m = i.get("mass_g")
            rows.append({"scene": sd.name, "gid": int(i["id"]), "asset_id": i.get("asset_id"), "true_mass_g": float(m) if m is not None else float("nan")})
    return pd.DataFrame(rows) if rows else None


def read_truth_safely(scene_list_path, scenes) -> tuple:
    """read_truth for the sealed run: the truth columns are an extra of the joined rows, so a list that cannot be read or a gt.json that is missing must never stop the primary result: (frame or None, status); the status is
    written to summary_arms.json (`truth_columns`)."""
    if not scene_list_path:
        return None, "no scene list: the truth columns stay empty"
    try:
        df = read_truth(scene_list_path, scenes)
    except Exception as e:                                                                         # noqa: BLE001
        return None, f"not read ({type(e).__name__}: {str(e)[:200]})"
    return (df, "read") if df is not None else (None, "no scan directories in the list: the truth columns stay empty")


# ------------------------------------------------------------------------------------------------------------------------------ the joined rows (3.8) and the columns another script reads (DECISIONS_3 item 10)
def joined_items(j: Joined, kept: pd.DataFrame | None = None, truth: pd.DataFrame | None = None) -> pd.DataFrame:
    """One row per scored item of a root with the volume of every arm.  With the run JSON also: the chain's kind, mass and calories of the row item and the calories of paths K and E per arm; with the truth also asset_id and true_mass_g."""
    it = j.items.copy()
    drop = [c for c in ("row_key", "has_row") if c in it.columns]
    it = it.drop(columns=drop)
    if kept is not None and len(kept):
        add = kept[["scene", "item", "kind", "mass_g", "kcal", "mass_volume_ml", "per100_kcal"] + [c for c in kept.columns if c.startswith("kcal_K_") or c.startswith("kcal_E_")]].rename(columns={"mass_g": "chain_mass_g", "kcal": "chain_kcal", "item": "row_item"})
        it = it.merge(add, on=["scene", "row_item"], how="left")
    if truth is not None:
        it = it.merge(truth, on=["scene", "gid"], how="left")
    else:
        it["asset_id"], it["true_mass_g"] = "", np.nan
    return it


def joined_nonrow(j: Joined, kept: pd.DataFrame | None = None) -> pd.DataFrame:
    """One row per kept chain item that is no row (an extra): the volume under every arm and, with the run JSON, its calories on path K per arm."""
    if kept is not None and len(kept):
        k = kept[kept["is_row"].to_numpy(int) == 0]
        keep = ["scene", "item", "name", "kind", "gate_path", "v_stock", "kcal", "served"] + [f"V_{a}" for a in ARM_ORDER] + [c for c in k.columns if c.startswith("kcal_K_") or c.startswith("kcal_E_")]
        return k[keep].rename(columns={"name": "item_name", "item": "chain_item_id", "kcal": "chain_kcal"}).reset_index(drop=True)
    tv = j.tv
    k = tv[~tv["is_row"].to_numpy(bool)]
    return k[["scene", "chain_item_id", "item_name", "gate_path", "v_stock", "served"] + [f"V_{a}" for a in ARM_ORDER]].reset_index(drop=True)


def _clean(o):
    """JSON-safe: numpy numbers to Python, NaN and infinity to null, keys to strings."""
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple, set)):
        return [_clean(v) for v in o]
    if isinstance(o, np.ndarray):
        return _clean(o.tolist())
    if isinstance(o, (np.bool_, bool)):
        return bool(o)
    if isinstance(o, (np.integer, int)):
        return int(o)
    if isinstance(o, (np.floating, float)):
        f = float(o)
        return f if math.isfinite(f) else None
    return o


# ------------------------------------------------------------------------------------------------------------------------------ stage 1 (identity) and stage 2 (score)
def read_repair_record(path) -> dict | None:
    """3.7: the one optional repair of the arm scorer's reading and joining code is declared by a JSON record {commit, sha256, cause, failing_plate_ids, text_line} (what COORDINATION.md logs before stage 1 runs again).
    `sha256` is the sha256 of eval/c2_arms.py after the repair (a hex string, or a dict file -> hex that holds "pipeline/eval/c2_arms.py"); it must be the module that runs now."""
    if path is None:
        return None
    p = Path(path)
    if not p.is_file():
        _fail(f"REFUSED: the repair record {p} does not exist")
    try:
        rec = json.loads(p.read_text())
    except ValueError as e:
        _fail(f"REFUSED: the repair record {p} does not parse ({e})")
    miss = [k for k in REPAIR_KEYS if k not in rec or rec[k] in (None, "", [])]
    if miss:
        _fail(f"REFUSED: the repair record lacks {', '.join(miss)}")
    sha = rec["sha256"]
    want = sha.get("pipeline/eval/c2_arms.py") if isinstance(sha, dict) else sha
    got = sha256_file(Path(__file__))
    if want != got:
        _fail(f"REFUSED: the repair record names sha256 {str(want)[:16]} for eval/c2_arms.py, the module that runs has {got[:16]}")
    return {"path": str(p), "record_sha256": sha256_file(p), "record": rec}


def run_identity(roots: dict, out_dir, prior_path=None, seal=None, log=print, repair=None, development_replay: bool = False) -> dict:
    """STAGE 1 (3.7) for every root of the roots file that has a replay: the records of the replay (tv.sha256, sealed_mode.exit) and of the chain root verified before any replay row is read, the join, the identity record (one
    file per root, never overwritten; with a repair record the directory must be new).  It logs the status (PASSED, or FAILED with its consequence) and ids only: no volume, name or error, and nothing of any arm but R0."""
    mods = check_modules(prior_path)
    rep = read_repair_record(repair)
    roots, demoted = split_unverified_replays(roots, development_replay)                           # DECISIONS_10 item 1: a replay record that does not verify = that root's replay did not complete (no refusal)
    targets = [n for n, s in roots.items() if s.get("tv_rows")]
    out_dir = Path(out_dir)
    if rep and out_dir.exists():
        _fail(f"REFUSED: after a repair stage 1 runs again into a NEW directory; {out_dir} exists")
    for n in targets:
        if identity_path(out_dir, n).exists():
            _fail(f"REFUSED: {identity_path(out_dir, n)} exists (one identity record per root; after a repair write to a new directory)")
    if not targets and (out_dir / "NO_REPLAY.json").exists():
        _fail(f"REFUSED: {out_dir / 'NO_REPLAY.json'} exists (one record per directory; after a repair write to a new directory)")
    for n, s in roots.items():                                                                     # the chain roots' own records (rows.sha256) verify before the first replay row is read, for every root (reading 36)
        for k, probs in verify_root(s, development_replay, only=("rows_sha256",)).items():
            if probs:
                _fail(f"REFUSED: {n}: {k} does not verify: {'; '.join(probs[:3])}")
    for n, d in demoted.items():
        log(f"identity {n}: the replay's record does not verify ({'; '.join(f'{k}: {p[0]}' for k, p in d.items())}): the replay did not complete (8.4); it is no stage-1 case and its arithmetic arms are NOT TESTED")
    if not targets:
        return write_no_replay_record(roots, out_dir, mods, rep, log)
    runs_of = {}
    for n in targets:                                                                              # R0 of a kept item that is no row is the run file's volume (M4): the run JSON must be there before any record is written
        runs_of[n] = read_run_tables(roots[n].get("runs_dir"))[0]
        if not len(runs_of[n]):
            _fail(f"REFUSED: {n}: no run JSON under its runs_dir: R0 of a kept item that is no row is the volume of the chain's final run file (M4)")
    out_dir.mkdir(parents=True, exist_ok=True)
    res = {}
    for n in targets:
        rd = load_root(n, roots[n], verify=False)
        sealed = check_seal(seal, rd.scenes["scene"]) if seal else None
        j = stage1_join(n, rd.items, rd.scenes, rd.tv, runs_of[n])
        rec = identity_record(j, rd.published)
        doc = {"schema": SCHEMA, "root": n, "role": roots[n]["role"], "written": time.strftime("%Y-%m-%d %H:%M:%S %Z"), "modules": mods, "inputs": input_hashes(roots[n]), "seal": sealed,
               "repair": rep, "sealed_mode_exit": sealed_mode_of(rd.manifest), "development_replay_option": bool(development_replay), "record": rec}
        with open(identity_path(out_dir, n), "x") as f:
            f.write(json.dumps(_clean(doc), indent=1))
        res[n] = rec
        state = {ST_PASS: "PASSED", ST_FALLBACK: f"FAILED stage 1, proceeds with {plates_on_fallback(rec['plates_failing'])}", ST_NOT_TESTED: "FAILED stage 1, NOT TESTED"}[rec["status"]]
        items = ", ".join(f"{a}:{b}" for a, b in rec["failing_items"][:60]) or "none"
        log(f"identity {n}: {state}; failing plates: {', '.join(rec['failing_plates']) or 'none'}; failing items: {items}; median of R0 equal: {'yes' if rec['r0_median']['equal'] else 'no'}")
    return res


def check_identity_records(identity_dir, with_replay: dict, mods: dict, repair=None) -> dict:
    """3.7: stage 2 starts only when stage 1 has ended for EVERY root that has a replay (PASSED, FALLBACK or NOT TESTED: the status is the record's, applied by `score` itself).  Refuses on a missing record, a record written for
    other input files or other modules, a record of another repair than the one given (or one with and one without), and a record of an older version.  Returns {root: status facts}."""
    out = {}
    want = repair["record_sha256"] if repair else None
    for name, spec in with_replay.items():
        p = identity_path(identity_dir, name)
        if not p.is_file():
            _fail(f"REFUSED: no identity record of root {name} ({p}): stage 1 must have ended for every root that has a replay (3.7)")
        doc = json.loads(p.read_text())
        if doc.get("inputs") != input_hashes(spec):
            _fail(f"REFUSED: the identity record of root {name} was written for other input files than the ones given now")
        dm = doc.get("modules") or {}
        if dm.get("fullplates_thin_sha256") != mods["fullplates_thin_sha256"] or any(dm[k] != mods.get(k) for k in dm):
            _fail(f"REFUSED: the identity record of root {name} was written with other module or prior-table hashes")
        if (doc.get("repair") or {}).get("record_sha256") != want:
            _fail(f"REFUSED: the identity record of root {name} was written {'with another repair record' if doc.get('repair') else 'without a repair record'} than the one given to score ({'none' if want is None else want[:12]})")
        rec = doc["record"]
        if "status" not in rec:
            _fail(f"REFUSED: the identity record of root {name} has no status (written by an older version)")
        out[name] = {"status": rec["status"], "plates": rec["plates"], "plates_failing": rec["plates_failing"], "k_on_fallback": rec["k_on_fallback"], "limit_pass": rec["limit_pass"], "limit_fallback": rec["limit_fallback"],
                     "failing_plates": rec["failing_plates"], "median_equal": rec["r0_median"]["equal"]}
    return out


def build_context(roots: dict, ident_dir, prior, hold, first_test, B: int, seeds, runs_hold=(), log=print):
    """Stages 1 and 2 of every root and the context of the statistics.  A root whose stage 1 ended NOT TESTED is carried like a root without a replay (R0 = the published volume, no other arm: 8.4).  Returns (ctx, loaded roots)."""
    loaded = {n: load_root(n, s, verify=False) for n, s in roots.items()}
    J, chain_only, base, score_dirs, published, stage1, missing = {}, {}, {}, {}, {}, {}, {}
    for n, rd in loaded.items():
        role = roots[n]["role"]
        published[role], score_dirs[role] = rd.published, roots[n]["score_dir"]
        if role in NO_REPLAY_ROLES:
            continue
        base[role] = rd.base
        if rd.tv is not None:
            rd.run_tables = read_run_tables(roots[n].get("runs_dir"))
            j1 = stage1_join(n, rd.items, rd.scenes, rd.tv, rd.run_tables[0])
            rec, old = identity_record(j1, rd.published), json.loads(identity_path(ident_dir, n).read_text())["record"]
            if rec["status"] != old["status"] or rec["failing_plates"] != old["failing_plates"] or rec["plates_failing"] != old["plates_failing"]:
                _fail(f"REFUSED: stage 1 of root {n} recomputed here differs from its identity record")
            stage1[role] = {"root": n, "status": rec["status"], "plates": rec["plates"], "k": rec["plates_failing"], "k_on_fallback": rec["k_on_fallback"], "limit_pass": rec["limit_pass"],
                            "limit_fallback": rec["limit_fallback"], "failing_plates": rec["failing_plates"], "median_equal": rec["r0_median"]["equal"]}
            if rec["status"] == ST_NOT_TESTED:
                chain_only[role] = chain_only_join(n, rd.items, rd.scenes)
                missing[role] = f"stage 1 NOT TESTED ({rec['plates_failing']} of {rec['plates']} plates failed" + ("" if rec["r0_median"]["equal"] else "; the median of R0 differs from the published one") + ")"
            else:
                J[role] = stage2_arms(j1, prior)
        else:
            chain_only[role] = chain_only_join(n, rd.items, rd.scenes)
            nc = roots[n].get("replay_not_completed")
            missing[role] = "replay not completed" + (f": its record does not verify ({'; '.join(f'{k}: {p[0]}' for k, p in nc.items())})" if nc else "")
    ctx = Ctx(J, B=B, prior=prior, hold=hold, published=published, first_test=first_test, chain_only=chain_only, base=base, score_dirs=score_dirs, seeds=seeds, missing=missing)
    ctx.stage1 = stage1
    return ctx, loaded


HYP_ROOTS = {"H1": ("main",), "HA1": ("main",), "HA2": ("main",), "HA3": ("main",), "HA4": ("main",), "HA5": ("main", "rep2", "rep3")}      # the roots whose arithmetic arms a label reads (R6 reads R0 only)


def fallback_k(ctx: Ctx, role: str) -> int:
    st = ctx.stage1.get(role)
    return int(st["k_on_fallback"]) if st and st.get("status") == ST_FALLBACK else 0


def plates_on_fallback(k: int) -> str:
    """3.7 (version 5): 'k plates on the fallback', and 'plate' for k = 1."""
    return f"{int(k)} plate on the fallback" if int(k) == 1 else f"{int(k)} plates on the fallback"


def fallback_note(ctx: Ctx, roles) -> str:
    """3.7: the words that every label and flag reading a root that proceeds with the fallback carries: 'with k plates on the fallback' (k the number of failed plates; with several roots each is named)."""
    named = [(r, fallback_k(ctx, r)) for r in roles]
    named = [(r, k) for r, k in named if k > 0]
    if not named:
        return ""
    if len(roles) == 1:
        return f"with {plates_on_fallback(named[0][1])}"
    return "; ".join(f"with {plates_on_fallback(k)} ({ctx.stage1[r]['root']})" for r, k in named)


def annotate_fallback(ctx: Ctx, hyp: dict, flags: dict, ship: dict, h1f: dict, res: dict | None = None) -> None:
    """Adds `fallback_note` and `label_printed` (the bare `label` with the words) to every hypothesis label, H1-F, every flag and the ship decision that reads a root with k plates on the fallback."""
    for hid, roles in HYP_ROOTS.items():
        rec = hyp.get(hid)
        if isinstance(rec, dict) and "label" in rec:
            note = fallback_note(ctx, roles)
            rec["fallback_note"], rec["label_printed"] = note, rec["label"] + (" " + note if note else "")
    note = fallback_note(ctx, ("main",))
    h1f["fallback_note"], h1f["label_printed"] = note, h1f["label"] + (" " + note if note else "")
    for arm, rec in flags.items():
        for fl in FLAGS:
            if fl["n"] in rec:
                rec[fl["n"]]["fallback_note"] = fallback_note(ctx, (fl["role"],))
        rec["flagged_printed"] = [f"flag {n}" + (" " + rec[n]["fallback_note"] if rec[n].get("fallback_note") else "") for n in rec["flagged"]]
    note = fallback_note(ctx, ("main", "sensor_nom", "rep2", "rep3"))
    ship["fallback_note"], ship["ships_printed"] = note, ship["ships"] + (" " + note if note else "")
    if res and "D6t" in res:                                                                       # D6t of X = T2(C1) reads the arithmetic arms of main, rep2 and rep3 (decision 3, version 4); D6t of R0 reads R0 only
        res["D6t"]["fallback_note"] = ship.get("three_captures", {})["fallback_note"] = fallback_note(ctx, ("main", "rep2", "rep3"))


S13_CONTRASTS = ("D1", "D2", "D3", "D4", "D5", "D6", "D9", "D6t", "D6t_R0")                      # the contrasts that a label, a flag or the ship decision reads (S13 computes these again)


def decisions(ctx: Ctx, log=print, only=None) -> dict:
    """The contrasts of the table, the hypotheses with H1-F, the flags and the ship decision of one context (`only`: the ids of the contrasts to compute; S13 uses it)."""
    res, missing = {}, {}
    for spec in CONTRASTS:
        if only is not None and spec["id"] not in only:
            continue
        ok, why = contrast_available(ctx, spec)
        if ok:
            t0 = time.time()
            res[spec["id"]] = run_contrast(ctx, spec)
            log(f"  {spec['id']}: {time.time() - t0:.0f} s")
        else:
            missing[spec["id"]] = why
    n_scenes = int(len(ctx.plates("main")))
    hyp = evaluate_hypotheses(res, n_scenes)
    h1f = run_h1f(ctx, log) if hyp["H1"].get("label") != "NOT TESTED" else {"label": "NOT TESTED", "reason": "H1 is NOT TESTED, so H1-F is"}
    hyp["H1"]["h1f"], hyp["H1"]["pair"] = h1f, h1_pair(hyp["H1"], h1f)
    flags = evaluate_flags(ctx)
    medians = {a: float(np.median(ape_col(ctx.items("main"), a))) for a in ("C1", "C2")} if ctx.has("main") else {}
    ship = ship_decision(hyp["H1"]["label"], flags, hyp, medians, {"T2_C1": res.get("D6t"), "R0": res.get("D6t_R0")})
    return {"res": res, "missing": missing, "hyp": hyp, "h1f": h1f, "flags": flags, "medians": medians, "ship": ship}


def drop_scenes(j: Joined, bad: set) -> Joined:
    return Joined(j.name, j.items[~j.items["scene"].isin(bad)].reset_index(drop=True), j.tv, j.plates[~j.plates["scene"].isin(bad)].reset_index(drop=True), j.facts)


def ctx_without(ctx: Ctx, bad: set) -> Ctx:
    """S13: the context with the plates `bad` left out of every root (a plate is the same plate in every capture, so the consensus rows stay aligned); no calorie read-out."""
    c = Ctx({r: drop_scenes(j, bad) for r, j in ctx.J.items()}, B=ctx.B, prior=ctx.prior, hold=ctx.hold, published=ctx.published, first_test=ctx.first_test, chain_only={r: drop_scenes(j, bad) for r, j in ctx.chain_only.items()},
            base=ctx.base, score_dirs=ctx.score_dirs, seeds=ctx.seeds, kcal=None, missing=ctx.missing)
    c.stage1 = ctx.stage1
    return c


def annotate_s13(ctx: Ctx, hyp: dict, flags: dict, ship: dict, h1f: dict, res: dict, log=print) -> None:
    """3.7: S13 (the same analysis without the plates of the root on the fallback) beside every label, flag and ship decision that carries the words 'with k plates on the fallback': H1, H1-F, HA1 to HA5, D6t, F1 to F4, flag 5 and
    what ships.  Per root with k > 0 that the decision reads (key: the root's name), and, where it reads several such roots, `all` (the plates of all of them left out).  One recomputation of the decisions per distinct set of
    plates; the added key is `s13`; nothing that exists changes; S13 decides nothing (reading 38)."""
    fb = {r: set(ctx.J[r].facts["fallback_plates"]) for r in ctx.J if fallback_k(ctx, r) > 0 and ctx.J[r].facts["fallback_plates"]}
    if not fb:
        return
    cache: dict = {}

    def beside(roles) -> dict:
        got = [r for r in roles if r in fb]
        sets = {ctx.stage1[r]["root"]: (r,) for r in got}
        if len(got) > 1:
            sets["all"] = tuple(got)
        out = {}
        for key, rs in sets.items():
            bad = frozenset().union(*[fb[r] for r in rs])
            if bad not in cache:
                log(f"S13: the decisions again without {len(bad)} plate(s) on the fallback")
                cache[bad] = {**decisions(ctx_without(ctx, set(bad)), log=lambda *a, **k: None, only=S13_CONTRASTS), "plates_left_out": sorted(bad)}
            out[key] = cache[bad]
        return out

    def put(rec, roles, pick, keys) -> None:
        b = beside(roles)
        if b and isinstance(rec, dict):
            rec["s13"] = {k: {**{x: pick(v)[x] for x in keys if isinstance(pick(v), dict) and x in pick(v)}, "plates_left_out": v["plates_left_out"]} for k, v in b.items()}

    for hid, roles in HYP_ROOTS.items():
        put(hyp.get(hid), roles, lambda v, h=hid: v["hyp"].get(h), ("label", "point", "lo", "hi", "p", "p_holm", "n"))
    put(h1f, ("main",), lambda v: v["h1f"], ("label", "point", "lo", "hi", "B"))
    put(res.get("D6t"), ("main", "rep2", "rep3"), lambda v: v["res"].get("D6t"), ("point", "lo", "hi", "p", "n"))
    for arm, rec in flags.items():
        for fl in FLAGS:
            if fl["n"] in rec:
                put(rec[fl["n"]], (fl["role"],), lambda v, a=arm, n=fl["n"]: v["flags"][a].get(n), ("evaluated", "holds", "point", "lo", "hi", "n", "applies"))
    put(ship, ("main", "sensor_nom", "rep2", "rep3"), lambda v: v["ship"], ("ships", "table_row"))
    put(ship.get("three_captures"), ("main", "rep2", "rep3"), lambda v: v["ship"].get("three_captures"), ("recommended", "sentence"))


def s13_lines(summary: dict) -> list:
    """The lines of summary_arms.md that print S13 beside the labels (from the parsed summary)."""
    L = []

    def add(name, rec):
        for key, v in ((rec or {}).get("s13") or {}).items():
            what = v.get("label") or v.get("ships") or v.get("sentence") or ("holds" if v.get("holds") else ("does not hold" if "holds" in v else ""))
            L.append(f"* {name} without the plates of {key} ({', '.join(v.get('plates_left_out', []))}): {what} {fmt_ci(v) if 'point' in v else ''}".rstrip())
    for hid, r in summary["hypotheses"].items():
        if isinstance(r, dict):
            add(hid, r)
            if hid == "H1":
                add("H1-F", r.get("h1f"))
    add("D6t", summary["contrasts"].get("D6t"))
    for arm, fl in summary["flags"].items():
        for n, d in fl.items():
            if isinstance(d, dict):
                add(f"flag {n} of {arm}", d)
    add("what ships", summary["ship"])
    add("three captures", summary["ship"].get("three_captures"))
    return L


def compute_summary(ctx: Ctx, log=print) -> dict:
    """Every number of the test: the contrasts of the table, the hypotheses with H1-F, the replication, the flags, the ship decision, the absolute estimates of every arm and root, the sensitivity rows.  A root that was not
    scored (replay not completed, or stage 1 NOT TESTED) makes everything that reads it NOT TESTED or missing (8.4).  S13 stands beside every decision that reads a root on the fallback (annotate_s13)."""
    d = decisions(ctx, log)
    res, missing, hyp, h1f, flags, medians, ship = (d[k] for k in ("res", "missing", "hyp", "h1f", "flags", "medians", "ship"))
    rep = replication(ctx.published["main"], ctx.first_test)
    annotate_fallback(ctx, hyp, flags, ship, h1f, res)
    annotate_s13(ctx, hyp, flags, ship, h1f, res, log)
    absolute = {role: {a: absolute_items(ctx.items(role), a, ctx.B) for a in ARM_ORDER} for role in ctx.J}
    absolute_pl = {role: {a: absolute_plates(ctx.plates(role), a, ctx.B) for a in ARM_ORDER} for role in ctx.J}
    chain_abs = {role: {a: absolute_items(ctx.items(role), a, ctx.B) for a in ("R0",)} for role in ctx.chain_only}
    sens = run_sensitivity(ctx, log)
    return {"contrasts": res, "contrasts_missing": missing, "hypotheses": hyp, "replication": rep, "flags": flags, "ship": ship, "medians_strict_item_error": medians, "absolute": absolute, "absolute_plates": absolute_pl,
            "absolute_chain_only_roots": chain_abs, "sensitivity": sens}


def roots_facts(ctx: Ctx, roots: dict, identity_docs: dict) -> dict:
    out = {}
    for n, s in roots.items():
        role = s["role"]
        rec = {"role": role, "replay": bool(s.get("tv_rows")), "replay_not_completed": s.get("replay_not_completed"), "score_dir": s["score_dir"], "inputs": input_hashes(s), "stage1": ctx.stage1.get(role), "not_scored": ctx.missing.get(role)}
        if role in ctx.J:
            rec["facts"] = ctx.J[role].facts
            rec["identity"] = identity_docs.get(n, {}).get("record")
        elif role in ctx.chain_only:
            rec["facts"] = ctx.chain_only[role].facts
            if n in identity_docs:
                rec["identity"] = identity_docs[n].get("record")
        out[n] = rec
    return out


def fmt_blocked(s: dict) -> str:
    """The end of the ship line of summary_arms.md: what blocked the ship, each as its code and its reason (DECISIONS_13 f); "" if nothing blocked it."""
    pairs = list(zip(s.get("blocked_by_codes", []), s.get("blocked_by_reasons", [])))
    return ("; blocked by: " + "; ".join(f"{c} ({r})" for c, r in pairs)) if pairs else ""


def fmt_ci(d: dict, nd: int = 2) -> str:
    if not d or d.get("point") is None or not np.isfinite(d.get("point", float("nan"))):
        return "n/a"
    return f"{d['point']:.{nd}f} [{d['lo']:.{nd}f}, {d['hi']:.{nd}f}]"


def render_md(summary: dict) -> str:
    """summary_arms.md: the headline, the hypotheses, the flags, what ships, the replication rows, the counts of what failed or fell back, the readings."""
    c, h, f, s = summary["contrasts"], summary["hypotheses"], summary["flags"], summary["ship"]
    h1 = h.get("H1", {})
    L = ["# CONFIRM-2 arm scorer: summary_arms", "", f"Written {summary['written']} by eval.c2_arms (schema {summary['schema']}), B = {summary['B']}; modules and inputs are hashed in summary_arms.json.", "", "## Primary result", ""]
    if "D1" in c:
        L.append(f"* H1 (D1, T2(C1) - R0, median item error, {h['N_scenes']} scenes): {fmt_ci(c['D1'])}, p = {c['D1']['p']:.4f}: **{h1.get('label_printed', h1.get('label'))}**")
    else:
        L.append(f"* H1: **{h1.get('label')}** ({h1.get('reason', 'D1 not computed')})")
    pair = h1.get("pair") or {}
    if pair.get("line"):
        L += [f"* {pair['line']}", f"* the two intervals {'DISAGREE' if pair.get('disagree_about_0') else 'do not disagree'} about 0"] + ([f"* {pair['sentence']}"] if pair.get("sentence") else [])
    L += ["", "## Hypotheses", "", "| id | contrast | point [95 % interval] | p | adjusted p | Holm rank, threshold | label |", "|---|---|---|---|---|---|---|"]
    for hid in ("H1", "HA1", "HA2", "HA3", "HA4", "HA5", "R6"):
        r = h.get(hid, {})
        p, pa = r.get("p"), r.get("p_holm")
        thr = f"{r['holm_rank']} of {r['holm_m']}, {r['holm_threshold']:.4f}" if "holm_rank" in r else ""
        L.append(f"| {hid} | {r.get('contrast', '')} | {fmt_ci(r)} | {'' if p is None else f'{p:.4f}'} | {'' if pa is None else f'{pa:.4f}'} | {thr} | {r.get('label_printed', r.get('label', ''))} |")
    L += ["", "## Harm flags (7.3)", "", "| arm | flags raised |", "|---|---|"] + [f"| {a} | {', '.join(f[a].get('flagged_printed', map(str, f[a]['flagged']))) or 'none'} |" for a in f]
    t3 = s.get("three_captures", {})
    L += ["", "## What ships (7.4)", "", f"* {s.get('ships_printed', s['ships'])} (table row {s.get('table_row')}; {s['reason']})" + fmt_blocked(s),
          f"* three captures: {t3.get('sentence', '')} ({t3.get('reason', '')})", ""]
    sl = s13_lines(summary)
    if sl:
        L += ["## S13: the labels, flags and ship decision again without the plates on the fallback (decides nothing)", ""] + sl + [""]
    L += ["## Replication of the first test (R1 to R5)", ""]
    for k, v in summary["replication"].items():
        d = v.get("difference") or {}
        L.append(f"* {k}: {v.get('label')} (first test: {v.get('first_test_label')}) {v.get('label_comparison') or ''} {v.get('word') or ''}" + (f"; difference {d['point']:.3f} [{d['lo']:.3f}, {d['hi']:.3f}]" if d else ""))
    L += ["", "## Roots", ""]
    for n, r in summary["roots"].items():
        fa, st = r.get("facts", {}), r.get("stage1") or {}
        L.append(f"* {n} ({r['role']}): replay {r['replay']}; stage 1 {st.get('status', 'n/a')}" + (f" ({st.get('k')} plates failed)" if st else "") + (f"; not scored: {r['not_scored']}" if r.get("not_scored") else "") +
                 (f"; scored items {fa.get('scored_items')}, found {fa.get('found')}, plates {fa.get('plates')}, fallback items {fa.get('fallback_items')}, A1 rows {fa.get('a1_rows')}" if fa else ""))
    if summary.get("deviations"):
        L += ["", "## Deviations", ""] + [f"* {d['root']}: {d['what']}" for d in summary["deviations"]]
    if summary["contrasts_missing"]:
        L += ["", "## Not computed", ""] + [f"* {k}: {v}" for k, v in summary["contrasts_missing"].items()]
    L += ["", "## Readings (where the pre-registration is silent)", ""] + [f"* {r}" for r in summary["readings"]]
    return "\n".join(L) + "\n"


KCAL_SCORE_ROLES = ("main", "sensor_nom")                                                    # roles whose calorie read-out is scored (D8, D8e and S17 for main and v3b_nom: 4.3, 5)


def run_score(roots: dict, ident_dir, out, prior_path, first_test_path, hold_path=None, seal=None, B: int = B_DEFAULT, repair=None, n_seeds: int = len(SEEDS_100), log=print, development_replay: bool = False, deviations=()) -> dict:
    """STAGE 2 (3.7), once: refuses when OUT exists, when a module or the prior table differs, when the roots file has no main (a main without a replay is NOT TESTED, 8.4), when any root that has a replay has no identity record (stage 1 must have ended for
    every root), when a record of the replay or of the chain root does not verify (all checked before any replay row is read); then the arms of the roots that passed or proceed with the fallback, the contrasts, the hypotheses, the
    flags, what ships, the sensitivity rows and the joined rows.  The status of each root is its identity record's (3.7): there is no option that accepts a root."""
    out = Path(out)
    if out.exists():
        _fail(f"REFUSED: the output directory {out} exists (stage 2 runs once and has no force option)")
    mods = check_modules(prior_path)
    prior = load_prior(prior_path)
    rep = read_repair_record(repair)
    mains = [n for n, s in roots.items() if s["role"] == "main"]
    if not mains:
        _fail("REFUSED: the roots file has no root with the role main (8.4: the arm scorer does not run)")
    first_test = json.loads(Path(first_test_path).read_text())
    hold = [ln.strip() for ln in Path(hold_path).read_text().splitlines() if ln.strip()] if hold_path else []
    roots, demoted = split_unverified_replays(roots, development_replay)                           # DECISIONS_10 item 1: only that root's replay did not complete
    with_replay = {n: s for n, s in roots.items() if s.get("tv_rows")}
    for n, d in demoted.items():                                                                   # a replay that verified at stage 1 (it has an identity record) and does not now: its files changed in between
        if identity_path(ident_dir, n).exists():
            k = next(iter(d))
            _fail(f"REFUSED: {n}: {k} does not verify: {'; '.join(d[k][:3])} (stage 1 wrote an identity record for this root: its replay verified then and its files changed in between)")
    for n, s in roots.items():                                                                     # the chain roots' own records first: no row of any root is read before they all verify
        for k, probs in verify_root(s, development_replay, only=("rows_sha256",)).items():
            if probs:
                _fail(f"REFUSED: {n}: {k} does not verify: {'; '.join(probs[:3])}")
    stage1 = check_identity_records(ident_dir, with_replay, mods, rep)
    ctx, loaded = build_context(roots, ident_dir, prior, hold, first_test, B, SEEDS_100[:n_seeds], log=log)
    seal_info = check_seal(seal, set().union(*[set(rd.scenes["scene"]) for rd in loaded.values()])) if seal else {"seal": "not given: the scene ids were not checked against SEAL2"}
    # the calories (D8, D8e, S17) and the truth columns of the joined rows
    kcal, truth, crashed_runs, truth_status = {}, {}, {}, {}
    for n, s in roots.items():
        role = s["role"]
        if role in ctx.J:
            runs, sha, status, crashed = loaded[n].run_tables
            crashed_runs[n] = crashed
            if len(runs):
                kcal[role] = kcal_root(ctx.J[role], runs, hold, B, score=(role in KCAL_SCORE_ROLES))
            if role == "main":
                truth[role], truth_status[role] = read_truth_safely(s.get("scene_list"), loaded[n].scenes["scene"])
            else:
                truth[role] = None
    ctx.kcal = kcal
    log("stage 2: contrasts, hypotheses, flags, ship, sensitivity")
    summary = compute_summary(ctx, log)
    docs = {n: json.loads(identity_path(ident_dir, n).read_text()) for n in with_replay}
    summary.update({"schema": SCHEMA, "written": time.strftime("%Y-%m-%d %H:%M:%S %Z"), "B": B, "seeds_for_S16": len(ctx.seeds), "modules": mods, "seal": seal_info, "deviations": [{"root": "all", "what": str(x)} for x in deviations], "stage1": stage1, "repair": rep, "truth_columns": truth_status,
                    "roots": roots_facts(ctx, roots, docs), "readings": list(READINGS), "arms": {k: list(v) for k, v in ARMS.items()}, "crashed_run_json": crashed_runs,
                    "published": {role: {"absolute": p.get("absolute"), "hypotheses": p.get("hypotheses")} for role, p in ctx.published.items()}})
    out.mkdir(parents=True, exist_ok=False)
    jd = out / "joined"
    jd.mkdir()
    for role, j in ctx.J.items():
        k = kcal.get(role, {}).get("kept")
        joined_items(j, k, truth.get(role)).to_csv(jd / f"items_{j.name}.csv", index=False)
        joined_nonrow(j, k).to_csv(jd / f"nonrow_{j.name}.csv", index=False)
        j.plates.to_csv(jd / f"plates_{j.name}.csv", index=False)
    (out / "summary_arms.md").write_text(render_md(_clean(summary)))
    (out / "summary_arms.json").write_text(json.dumps(_clean(summary), indent=1))                  # LAST: no summary file means that no table was printed (version 6)
    return summary


# ------------------------------------------------------------------------------------------------------------------------------ the tables (from summary_arms.json only)
def _row(d: dict, keys) -> list:
    return [("" if d.get(k) is None else d.get(k)) for k in keys]


def write_tables(summary: dict, out_dir) -> list:
    """The per-root and consensus tables as CSV and one Markdown file, from the parsed summary_arms.json (nothing else is read).  Refuses to overwrite."""
    out_dir = Path(out_dir)
    if out_dir.exists():
        _fail(f"REFUSED: {out_dir} exists (the tables are written once)")
    out_dir.mkdir(parents=True)
    tabs = {}
    name_of = {v["role"]: n for n, v in summary.get("roots", {}).items()}                           # the estimates are keyed by role, the tables name the root of the launcher's layout
    rows = []
    for root, arms in summary.get("absolute", {}).items():
        for arm, d in arms.items():
            m, s = d["median_ape"], d["median_signed_found"]
            rows.append([name_of.get(root, root), arm, d["n_items"], d["n_found"], m["point"], m["lo"], m["hi"], s["point"], s["lo"], s["hi"], d["missed_share"], d["share_le_10"], d["share_le_20"], d["mean_ape"], d["mean_ape_cap100"], d["p90_ape"]])
    tabs["absolute_items"] = (["root", "arm", "n_items", "n_found", "median_ape", "lo", "hi", "median_signed_found", "lo_s", "hi_s", "missed_share", "share_le_10", "share_le_20", "mean_ape", "mean_ape_cap100", "p90_ape"], rows)
    rows = []
    for root, arms in summary.get("absolute_plates", {}).items():
        for arm, d in arms.items():
            m = d["median_ape"]
            rows.append([name_of.get(root, root), arm, d["n_plates"], m["point"], m["lo"], m["hi"], d["median_signed"], d["mean_ape"]])
    tabs["absolute_plates"] = (["root", "arm", "n_plates", "median_ape", "lo", "hi", "median_signed", "mean_ape"], rows)
    tabs["contrasts"] = (["id", "n", "point", "lo", "hi", "p", "text"], [[k, *_row(d, ("n", "point", "lo", "hi", "p", "text"))] for k, d in summary.get("contrasts", {}).items()])
    tabs["hypotheses"] = (["id", "contrast", "label", "point", "lo", "hi", "p", "p_holm"], [[k, *_row(d, ("contrast", "label", "point", "lo", "hi", "p", "p_holm"))] for k, d in summary.get("hypotheses", {}).items() if isinstance(d, dict)])
    rows = []
    for arm, fl in summary.get("flags", {}).items():
        for n, d in fl.items():
            if isinstance(d, dict):
                rows.append([arm, n, d.get("evaluated"), d.get("holds"), d.get("point", ""), d.get("lo", ""), d.get("hi", ""), d.get("share", ""), d.get("reason", "")])
    tabs["flags"] = (["arm", "flag", "evaluated", "holds", "point", "lo", "hi", "share", "reason"], rows)
    rows = []
    s12 = summary.get("sensitivity", {}).get("S12", {})
    for label in ("median_of_three", "mean_of_three", "mean_of_two_1_2", "mean_of_two_1_3"):
        for arm, d in s12.get(label, {}).items():
            m, v = d["median_ape"], d["paired_vs_capture_1"]
            rows.append([label, arm, d["n_items"], m["point"], m["lo"], m["hi"], v["point"], v["lo"], v["hi"], v["p"], d["mean_ape"], d["share_le_10"], d["share_le_20"], d["p90_ape"]])
    tabs["consensus"] = (["consensus", "arm", "n_items", "median_ape", "lo", "hi", "minus_capture_1", "lo_d", "hi_d", "p", "mean_ape", "share_le_10", "share_le_20", "p90_ape"], rows)
    tabs["sensitivity_index"] = (["row", "text", "status"], [[k, d.get("text", ""), d.get("status", "computed")] for k, d in summary.get("sensitivity", {}).items()])
    import csv
    md = ["# Tables of summary_arms.json", ""]
    for name, (head, rws) in tabs.items():
        with open(out_dir / f"{name}.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(head)
            w.writerows(rws)
        md += [f"## {name}", "", "| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join("" if v is None else (f"{v:.4g}" if isinstance(v, float) else str(v)) for v in r) + " |" for r in rws] + [""]
    (out_dir / "tables.md").write_text("\n".join(md))
    return sorted(tabs)


# ------------------------------------------------------------------------------------------------------------------------------ the commands
def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="eval.c2_arms", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("layout", help="write the roots file of the sealed layout (reads no data)")
    p.add_argument("--base", required=True, type=Path)
    p.add_argument("--tv-base", type=Path, default=None)
    p.add_argument("--roots", default=None, help="comma-separated root names (default: all that exist)")
    p.add_argument("--scene-list", type=Path, default=None)
    p.add_argument("--no-replay", default="", help="comma-separated roots whose replay was not completed (the launcher's record)")
    p.add_argument("--lists-dir", type=Path, default=None, help="the seal's lists directory (beside SEAL2.json): the scene list of each root is <dir>/<root>/<list-name>.txt")
    p.add_argument("--list-name", default="T2", help="the list file of each root below --lists-dir (T2 or T0)")
    p.add_argument("--out", required=True, type=Path)
    p = sub.add_parser("identity", help="STAGE 1: the identity record of every root that has a replay (prints the status and ids only)")
    p.add_argument("--allow-development-replay", action="store_true", help="accept a replay manifest without the sealed_mode block (a development replay); never given in the sealed run")
    p.add_argument("--repair-record", type=Path, default=None, help="the record of the one optional repair (3.7); the output directory must then be new")
    p.add_argument("--roots", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--seal", type=Path, default=None)
    p.add_argument("--prior", type=Path, default=None)
    p = sub.add_parser("score", help="STAGE 2: once, after stage 1 has ended for every root that has a replay")
    p.add_argument("--allow-development-replay", action="store_true", help="accept a replay manifest without the sealed_mode block (a development replay); never given in the sealed run")
    p.add_argument("--roots", required=True, type=Path)
    p.add_argument("--identity", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--prior", required=True, type=Path)
    p.add_argument("--first-test", required=True, type=Path)
    p.add_argument("--hold-list", type=Path, default=None)
    p.add_argument("--seal", type=Path, default=None)
    p.add_argument("--boot", type=int, default=B_DEFAULT)
    p.add_argument("--repair-record", type=Path, default=None, help="the record of the one optional repair (3.7); it must be the one the identity records name")
    p.add_argument("--seeds", type=int, default=len(SEEDS_100), help="number of further seeds of row S16 (the registered run uses 100)")
    p.add_argument("--deviation", action="append", default=[], help="a deviation to list in summary_arms (8.3: a lost gate); may be repeated")
    p = sub.add_parser("run", help="stage 1 for every root, then stage 2 at once if every root passed outright; otherwise stop after stage 1 (3.7, version 4)")
    p.add_argument("--allow-development-replay", action="store_true", help="accept a replay manifest without the sealed_mode block (a development replay); never given in the sealed run")
    p.add_argument("--roots", required=True, type=Path)
    p.add_argument("--identity-out", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--prior", required=True, type=Path)
    p.add_argument("--first-test", required=True, type=Path)
    p.add_argument("--hold-list", type=Path, default=None)
    p.add_argument("--seal", type=Path, default=None)
    p.add_argument("--boot", type=int, default=B_DEFAULT)
    p.add_argument("--seeds", type=int, default=len(SEEDS_100))
    p = sub.add_parser("tables", help="the per-root and consensus tables from OUT/summary_arms.json")
    p.add_argument("--out", required=True, type=Path)
    p = sub.add_parser("verify-rows", help="recompute rows.sha256 and tv.sha256 of every root")
    p.add_argument("--allow-development-replay", action="store_true", help="accept a replay manifest without the sealed_mode block (a development replay); never given in the sealed run")
    p.add_argument("--roots", required=True, type=Path)
    return ap


def main(argv=None) -> int:
    a = build_parser().parse_args(argv)
    try:
        if a.cmd == "layout":
            if a.out.exists():
                _fail(f"REFUSED: {a.out} exists")
            spec = layout(a.base, a.tv_base, [x for x in a.roots.split(",") if x] if a.roots else None, a.scene_list, [x for x in a.no_replay.split(",") if x], a.lists_dir, a.list_name)
            a.out.write_text(json.dumps(spec, indent=1))
            absent = [n for n in ROLE_OF_NAME if n not in spec]
            print(f"layout: {len(spec)} roots written to {a.out}: {', '.join(spec) or 'none'}; with a replay: {', '.join(n for n, s in spec.items() if s.get('tv_root')) or 'none'}; not found under {a.base}: {', '.join(absent) or 'none'}")
            nolist = [n for n, s in spec.items() if s["role"] not in NO_REPLAY_ROLES and not s.get("scene_list")]
            if a.lists_dir and nolist:
                print(f"layout: no scene list found for: {', '.join(nolist)} (the check that the scored scenes are the listed scenes and the truth columns of the joined rows are skipped for them)")
            return 0
        if a.cmd == "identity":
            res = run_identity(load_roots_file(a.roots), a.out, a.prior, a.seal, repair=a.repair_record, development_replay=a.allow_development_replay)
            return 0 if all(r["status"] == ST_PASS for r in res.values()) else 2
        if a.cmd == "score":
            s = run_score(load_roots_file(a.roots), a.identity, a.out, a.prior, a.first_test, a.hold_list, a.seal, a.boot, repair=a.repair_record, n_seeds=a.seeds, development_replay=a.allow_development_replay, deviations=a.deviation)
            h1 = s["hypotheses"]["H1"]
            print(f"score: written to {a.out}; H1 {fmt_ci(h1)} p {h1.get('p')}: {h1.get('label_printed', h1['label'])}; ships: {s['ship'].get('ships_printed', s['ship']['ships'])}")
            return 0
        if a.cmd == "run":
            roots = load_roots_file(a.roots)
            res = run_identity(roots, a.identity_out, a.prior, a.seal, development_replay=a.allow_development_replay)
            if not all(r["status"] == ST_PASS for r in res.values()):
                print("stage 1 ended: not every root passed outright; no arm was computed and nothing of any arm is printed; stage 2 is the second command of a person (`score`), after the optional repair of 3.7 was made "
                      "or declined in writing (stage 1 again, into a new directory, if it was repaired)")
                return 2
            s = run_score(roots, a.identity_out, a.out, a.prior, a.first_test, a.hold_list, a.seal, a.boot, n_seeds=a.seeds, development_replay=a.allow_development_replay)
            h1 = s["hypotheses"]["H1"]
            print(f"run: stage 2 written to {a.out}; H1 {fmt_ci(h1)} p {h1.get('p')}: {h1.get('label_printed', h1['label'])}; ships: {s['ship'].get('ships_printed', s['ship']['ships'])}")
            return 0
        if a.cmd == "tables":
            p = a.out / "summary_arms.json"
            if not p.is_file():
                _fail(f"REFUSED: {p} does not exist")
            names = write_tables(json.loads(p.read_text()), a.out / "tables")
            print(f"tables: {', '.join(names)} written to {a.out / 'tables'}")
            return 0
        if a.cmd == "verify-rows":
            bad = 0
            for n, s in load_roots_file(a.roots).items():
                for k, probs in verify_root(s, a.allow_development_replay).items():
                    if probs:
                        bad += 1
                        print(f"{n}: {k} FAILS: {'; '.join(probs[:3])}")
                    elif probs is not None:
                        print(f"{n}: {k} verified")
            return 1 if bad else 0
    except Refused as e:
        print(str(e), file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    sys.exit(main())
