#!/usr/bin/env python3
"""Independent recomputation of the second sealed plate test (CONFIRM-2): every published quantity of sections 2 to 5 and 7 of
/home/nate/data/foodseg_main/confirm2/CONFIRM2_PREREG_V5.md (sha256 f629f6a09134be508f17351db50e7b7b121a8c8e7657e844325bbaad9a744da0; the planner's readings R1 to R18 and the checks of the text applied) that can be computed from the PUBLISHED ROWS, computed from
the words of that text alone, and a comparison with what the arm scorer printed.

Written by a worker who has not read the arm scorer (`eval.c2_arms`) or its tests.  This program imports no scorer of the project (not `eval.frozen_score`, not `eval.c2_arms`) and no
module that the precedence paragraph of 1.2 names: numpy and pandas only.  Those modules are MIRRORED (written out again from the text and from their docstrings) and every quantity
says which mirror it depends on (field `mirrors` of recompute.json: boot = the draws of frozen_score.boot1/boot2, thin = eval.fullplates_thin, blend = eval.voldial_r2a.log_blend,
replay = the replay's rows).  The tests import the thin module and the blend and require bit equality with the mirrors.  A difference from the scorer in a quantity that carries a mirror is
a deviation of the recomputation, not a scorer bug (planner, 2026-12-07; `compare` prints the mirrors of every difference).  Where the text allows two readings this program implements one;
the other one is in /home/nate/data/foodseg_main/confirm2/RECOMPUTE_FINDINGS.md (READING R1, R2, ... below).

    python3 pipeline/tools/c2_recompute.py compute --roots roots.json --out DIR [--B 10000] [--B-family 1000000] [--s16 100]
    python3 pipeline/tools/c2_recompute.py compare-rows --joined DIR/joined_main.csv --scorer-rows their.csv --mapping rowmap.json --report rep.json
    python3 pipeline/tools/c2_recompute.py compare --recompute DIR/recompute.json --scorer summary_arms.json --mapping map.json --report report.json
    python3 pipeline/tools/c2_recompute.py names   --recompute DIR/recompute.json

ROOTS FILE (JSON): {"prior_table": ".../prior_table.csv", "roots": {"main": {"rows_items": ..., "rows_scenes": ..., "summary": ... (optional: the first scorer's summary.json, for the
stage-1 median check), "replay_rows": ... (optional), "replay_manifest": ... (optional, hashed only), "replay_root_tag": ... (optional filter)}, ...}}.  Relative paths are relative to
the roots file.

OUTPUT `recompute.json`: {"meta", "mirror_legend", "quantities": {NAME: {"value", "kind", "mirrors"}}, "unavailable"} plus `joined_<root>.csv` (one row per scored item with the volume and
error under every arithmetic arm) and `plates_<root>.csv` (one row per plate).

NAMES (stable).  NAME = `<scope>.<group>.<field>`; scope is a root (`main`, `rep2`, `rep3`, `v3b_nom`, `v3b_high`) or `test` (quantities that read several roots).
Arms: R0 (= FROZEN-1's published volume V_hat), CV, C2, C1, T2R0, T2C1 (= FROZEN-2), T2C2; chain arms keep their names (BASE, CAP, SEG, FROZEN1, NAM8, GTM_T0, ...).
  <root>.n.plates | scored_items | found_items | crash_plates | kept_items | kept_non_row_items | name_mismatch_items   counts
  <root>.s1.failed_plates | failed_plate_ids | fallback_items | fallback_item_ids | fallback_reasons | a1_rows | cv_fallback_rows | cv_equals_plane_rows |
            median_r0_recomputed | median_r0_published | median_r0_absdiff | verdict | words | limit_pass | limit_proceed | names_outside_table |
            alt_literal_flag_failed_plates | alt_cell_flag_failed_plates      (alt_*: the other readings R1, R2, counts only; verdict PASSED | FALLBACK | NOT TESTED; words: "with k plates on the fallback" if the verdict is FALLBACK)
  <root>.abs.<arm>.<stat>   stat = n_items | median_ape.{point,lo,hi} | signed_found.{point,lo,hi} | missed_share | le10 | le20 | mean_ape | mean_ape_cap100 | p90 |
                            plate_median.{point,lo,hi} | plate_mean | plate_p90
  <root>.D1 .. D5, D7 .{n, n_scenes, point, lo, hi, p, B_eff, skipped}   (D4: the changed found items; n_scenes_part = scenes that hold one)
  <root>.S3.D2 | S3.D3 .{...}   family-clustered (n_scenes = number of family clusters), B as 3.5
  <root>.changed.n_items | n_scenes | ids
  <root>.F1.<X> | F3.<X> | F4.<X> .{n, point, lo, hi, p, status}   X in T2C1, C1, C2 (F1 and F4 on any root; F2 is F1 on v3b_nom: <root>=v3b_nom, F1)
  main.flag5.T2C1.{n_changed, n_worse, share_worse, applies, raised}
  test.H1.{point, lo, hi, label, below_1pt}   test.H1F.{lo, hi, label, n_families, B}
  test.HA1 .. HA5.{p_raw, p_adj, holm_rank, holm_threshold, label}   (HA5 needs the three captures: not in M1, marked)
  test.holm.{complete, order}     test.F2.<X>.status     test.words.<root>
  test.ship.{decision, route, blocked_by, admitted_C1, admitted_C2}
KINDS and the tolerances of `compare` (planner, 2026-12-07): count, label, text, bool, list, dict (counts, labels, flags, the ship decision): exact; point, share, p, interval_end:
relative 1e-9 of the larger magnitude (`--interval-rel` changes the interval ends only), two numbers that are both smaller than 1e-9 in magnitude are equal; two empty values (NaN, null, empty text) are equal and a NaN against a number is a difference.  The draws are reproduced exactly (default_rng(0) afresh per statistic, `rng.integers(0, G, G)` once per replicate,
groups in sorted label order, np.median, np.percentile); on the development anchors 79 of the 90 numbers of the first sealed run's summary are bit-equal and 11 differ in the last bit
(at most 2.4e-16 relative; numpy 2.2.6 here, 2.5.3 on the cluster: not established as the cause), which is why numbers are compared at 1e-9 and not exactly.

Planner's changes of 2026-12-07 (version 4), all implemented: (1) R0 is the published volume (V_hat of a row item; a kept item that is no row: the replay's v_stock stands in for the
chain's run file, which is not among the published rows); an item on the fallback takes R0's value in every arm; the median of R0 is recomputed before any fallback.  (2) changed items
never include a fallback item; HA3 needs 20 changed found items from 8 scenes, flag 5 20 items and no scene minimum.  (3) stage-1 bands, with the words "with k plates on the fallback".
(4) family-clustered intervals (H1-F, B = 1e6; S3 for D2 and D3) use boot2's draws with the `family` of each scored item as the cluster label; H1-F is NOT TESTED when H1 is.
(5) capture rule and ship table: `capture_recommendation`; HA3 NOT TESTED and NOT SHOWN count as not REVERSED.  (6) mirrors per quantity.

Version 7 (rehearsal repairs, DECISIONS_12 items 1 to 5; text sha256 4f1a3a13ab75459f3dd51b90a33ad43615dd6cdcf8ab70b858748c32873a65b6): S7 puts every scored item of a plate, found or missed, in its plate's gate-path stratum
(`plate_gate_paths`; the items of a plate without a replay row, or whose rows disagree, are in no stratum and are counted: `<root>.S7.no_stratum`, `<root>.S7.no_stratum_plates`, `<root>.S7.n_plates_gate_conflict`); `compare` and `compare-rows`: two empty
values are equal, a NaN against a number is a difference, numbers differ above 1e-9 of the larger magnitude and two numbers both below 1e-9 are equal, the report is valid JSON (NaN as null, with `mine_nan` / `scorer_nan` fields);
the words are the text's (stage-1 status PASSED, FALLBACK, NOT TESTED; a hypothesis that cannot be tested is NOT TESTED; the ship decision is `not decided`, FROZEN-1, FROZEN-2, C1 or C2; the capture recommendation is False, never empty);
the row verdict of 2.2 reads row status and cell status of a plain row, an A1 row needs a finite `v_stock` and a `v_carve` that is not finite is handled as in CV; the consensus of two captures (S12, `pair_consensus`) is the mean of the two
volumes (a missed item counts 0), found only if found in both, the plate total the mean of the two totals (rows `.c12`, `.c13` with `.n_found` and `.plate`).
M2 (text: version 5, the planner's readings R1 to R18 of DECISIONS_7 applied): row verdict of 2.2 (`prepare_replay`); consensus rows `test.cons.*` over the roots main (capture 1), rep2, rep3:
  test.cons.n.{items, scenes, plates, found_consensus, found_all, unjoined_items, unjoined_plates}; test.cons.abs.<arm>.* (3.6); test.cons.D6 (T2C1), D9 (R0) .{n, n_scenes, point, lo, hi, p, ...};
  test.cons.D6t.<T2C1|R0>.*; test.cons.S3.D6 | S3.D9 (family clusters); test.cons.S12b.D6 | D9 (items found in all three captures); test.cons.S12.<arm>.{cap1|cap2|cap3}.median_ape.*,
  c123.* (consensus of three minus capture 1), c12.*, c13.* (consensus of two captures: the mean of the two, found only if found in both), spread.* (sd over the captures, ddof 1, as percent of V_g
  and in mL), corr.c12|c13|c23.{pearson, spearman} (signed errors); test.HA5.*, test.holm.complete, test.R6.label, test.capture.recommended.
  test.R1 .. R5.{n, point, lo, hi, p, label, first_label, first_point, first_lo, first_hi, same_label, diff, diff_lo, diff_hi, verdict} (+ p_adj, holm_rank, holm_threshold for R2 to R5;
  R4.exact_*): the first test's hypotheses on the chain arms' rows of root main, and the first test's own numbers read from `first_test_summary` of the roots file as data (7.2).
  <root>.S4.<hold|other>.D1..D3 (needs `hold_families` in the roots file: NOT RUN on development rows, HOLD rule), <root>.S5.<band>.D1..D3, <root>.S6.<column>.<value>.D1..D3,
  <root>.S7.<carve|plane>.D1..D3, <root>.S8.* , <root>.S13.* , <root>.S15.<X>.d_*, <root>.S19.<X>.* ; test.S9.*, test.S14.<a>_<b>.*, <root>.S16.* / test.cons.S16.* (`--s16 100`).
  S1, S2 = the quantities of roots v3b_nom, v3b_high; S11 = those of rep2, rep3 (the code is the root's: list the root in the roots file).
<root>.chain.<arm>.{rnri_exact, rnri_price, name_acc_found_exact, name_acc_found_price, median_signed_all, per_plate_kcal_ape, per_plate_kcal_signed}.{point, lo, hi} and
  .{extras_per_scene, missed_share_scene_mean, crashed_scenes, extra_volume_share_mean, runtime_s_median}: the chain arms' names, calories, extras, crashes and run time (3.6).
M3 (third repair, 2026-12-07, text version 7): (1) 3.7 a plate with FEWER replay rows than kept items: only the kept item without a row takes the fallback (a row item: R0 = its published V_hat, in the plate total of stage 1 and
in every arm; an item that is no row and has no id: listed as `<scene>/missing<k>`, standing at what the published total leaves), the plate counts as failed, the whole plate falls back only when its TOTAL fails or it has MORE
replay rows than kept items; kept items are the chain's published count (`<root>.n.kept_items`, `n.kept_non_row_items` from the published rows; NEW `<root>.n.replay_rows`).  (2) root `main` NOT TESTED: H1, H1-F, HA1 to HA5
and every flag NOT TESTED (flag status `not evaluated`, F2 too), ship decision `not decided`, `blocked_by` = [{code: H1, reason: NOT TESTED}].  (3) fixed words: flag status ok | raised | not applicable | not evaluated;
`test.F<k>.<arm>.status` for the 13 flags (F1 to F5 of T2C1, F1 to F4 of C1 and of C2); blockers {code, reason}, codes H1, HA3, `F<k> of T2(C1)`, `F<k> of C1`, `F<k> of C2`; arm names R0 CV C2 C1 T2(R0) T2(C1) T2(C2) in values.
(4) S7: `<root>.S7.no_stratum` (items), `<root>.S7.no_stratum_plates`; the gate label of such items is empty (no replay row) or `disagree`.  (5) `test.<name>.words` for H1, H1F, HA1 to HA5, F<k>.<arm>, ship, D6t, capture
(roots that PROCEED with the fallback, each named with its own k: 'with 5 plates on the fallback (main)'; 'with 1 plate on the fallback'), and S13 beside them when a root does: `test.S13.*` (labels, p, flags, ship, capture),
`test.S13.cons.D6*`.

Every quantity carries `mirrors` (modules mirrored) and `limits` (known limits: `r0_non_row_items`).  `replay_record` (per root, a tv.sha256 file): a root whose replay rows do not verify is NOT TESTED.
Roots file additions: per root `scene_list` (a file of scene ids: restricts every file of the root), top level `first_test_summary`, `hold_families`.
`compare-rows` compares the joined rows (per scored item: the volume under every arm, the fallback flag, the changed flag) with the scorer's through a column mapping.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

PROGRAM = "c2_recompute"
VERSION = "M3 2026-12-07 (text: docs/CONFIRM2_PREREG.md version 7, sha256 4f1a3a13ab75459f3dd51b90a33ad43615dd6cdcf8ab70b858748c32873a65b6)"
PRIOR_TABLE_SHA256 = "2a18de742cd440a07b5bfca33dda545687da26b5a38582e7205e8f9cf5c00468"
THIN_MODULE_SHA256 = "f6d0406b62cb9e55606ffff5b2e1321839d67ae96cb6382e9dbd75aaf4a4d4dd"
S2_NAMES = ("crisps", "potato chips", "potato crisps", "taco shell", "tortilla chips")  # 2.2: the five names of class S2
W_PLANE = 0.75   # 2.2: C1 = exp(0.75 ln F(v_plane) + 0.25 ln F(v_carve))
FLOOR_ML = 1.0   # F(v) = max(v, 1 mL)
SEED = 0
B_DEFAULT = 10_000
B_FAMILY = 1_000_000
CHUNK = 2000
S1_REL = 1e-6          # 3.7 stage 1: v_stock vs V_hat, the per-plate total
S1_MEDIAN_ABS = 1e-9   # 3.7 stage 1: median error of R0, percentage points, absolute
OK_STATUS = ("ok", "infra_rerun_ok")   # a cell is a crash row unless its status is one of these
ARMS = ("R0", "CV", "C2", "C1", "T2R0", "T2C1", "T2C2")
FLAG_ARMS = ("T2C1", "C1", "C2")
HA_NAMES = ("HA1", "HA2", "HA3", "HA4", "HA5")
MIN_CHANGED, MIN_CHANGED_SCENES = 20, 8   # 4.1 HA3 (20 items, 8 scenes), 7.3 flag 5 (20 items, no scene minimum)
VOL_BIG_ML = 80.0                          # 7.3 F3: 80 mL and above by true volume
ALPHA = 0.05
Z95 = 1.96                                  # 7.2: SE = half-width / 1.96, the interval of the difference is d +- 1.96 SE_diff
CONS_ROOTS = ("main", "rep2", "rep3")       # captures 1, 2, 3 of 2.1
STRATA_COLS = ("true_name", "family_fresh", "mesh_in_old_pool", "convexity", "convex", "recipe")   # columns of the scorer's rows that the strata rows read
BANDS = (("lt10", 0.0, 10.0), ("10_20", 10.0, 20.0), ("20_80", 20.0, 80.0), ("ge80", 80.0, float("inf")))   # S5: true volume, lower end included
CONVEX_CUT = 0.8411                         # S6
CHIP_PATTERN = "chip|crisp"                 # S19 (READING R20): a true name that contains one of these words is a chip by truth
S16_FIRST = 1                               # S16: seeds 1 to 100
FIRST_KEYS = {"R1": "H1", "R2": "H2", "R3": "H3a", "R4": "H4", "R5": "H5"}   # 4.1: R1 to R5 replicate FH1, FH2, FH3a, FH4, FH5 = H1, H2, H3a, H4, H5 of the first test
KINDS = ("count", "label", "text", "bool", "list", "point", "share", "p", "interval_end", "dict")
NOT_TESTED = "NOT TESTED"     # the text's word for a hypothesis, flag or root that cannot be tested (never "NOT COMPUTED")
NOT_EVALUATED = "not evaluated"    # 7.3, 7.4: the status of a flag that cannot be evaluated (it counts as raised in the ship table)
NOT_APPLICABLE = "not applicable"  # 7.3: the status of flag 5 below 20 changed found items
ARM_WORDS = {"R0": "R0", "CV": "CV", "C2": "C2", "C1": "C1", "T2R0": "T2(R0)", "T2C1": "T2(C1)", "T2C2": "T2(C2)"}    # the text's names of the arms, as they stand in a code or a label
NOT_DECIDED = "not decided"    # 7.4: the ship decision when H1 is NOT TESTED (the others: FROZEN-1, FROZEN-2, C1, C2)
PASSED, FALLBACK = "PASSED", "FALLBACK"   # 3.7: the stage-1 status words of a root (the third is NOT TESTED)
CONS_PAIRS = ((0, 1), (0, 2))  # 5, S12: capture 1 with repeat 2 and capture 1 with repeat 3
TINY = 1e-9                    # `compare`: two numbers that are both smaller than this in magnitude count as equal
MIRROR_LEGEND = {"boot": "draws and order of frozen_score.boot1/boot2 (mirrored, not imported)", "thin": "eval.fullplates_thin: class S2, the cap T2 (mirrored, not imported; the tests import it and require bit equality)",
                 "blend": "eval.voldial_r2a.log_blend (mirrored, not imported; the tests require bit equality)", "replay": "the replay's rows (eval.plates_threevol), read as inputs"}
D_ARMS = {"D1": ("T2C1", "R0"), "D2": ("C1", "R0"), "D3": ("C2", "R0"), "D4": ("T2C1", "C1"), "D5": ("T2C1", "R0"), "D7": ("T2C2", "T2C1"), "D6": ("T2C1", "T2C1"), "D9": ("R0", "R0")}
HA_D = {"HA1": "D2", "HA2": "D3", "HA3": "D4", "HA4": "D5", "HA5": "D6"}


# ------------------------------------------------------------------------------------------------------------------------------------ small helpers
def sha256_file(p) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def rel_close(a, b, rel) -> bool:
    """|a - b| <= rel * max(|a|, |b|); equal values (also 0 and 0) are close; NaN or infinity is never close unless equal."""
    a, b = float(a), float(b)
    if a == b:
        return True
    if not (math.isfinite(a) and math.isfinite(b)):
        return False
    return abs(a - b) <= rel * max(abs(a), abs(b))


def rel_close_arr(a, b, rel):
    a, b = np.asarray(a, float), np.asarray(b, float)
    with np.errstate(invalid="ignore"):
        return (a == b) | (np.isfinite(a) & np.isfinite(b) & (np.abs(a - b) <= rel * np.maximum(np.abs(a), np.abs(b))))


def as_bool(x):
    """A column of True/False (bool, 'True', 'true', 1) as a bool array; a missing value is False (a missing flag does not pass)."""
    s = pd.Series(x)
    if s.dtype == bool:
        return s.to_numpy()
    return s.astype(str).str.strip().str.lower().isin(["true", "1", "1.0", "yes"]).to_numpy()


def norm_name(x) -> str:
    """The module's own match (eval.fullplates_thin.norm_name): as written, surrounding white space stripped, nothing else (no case folding, no plural folding)."""
    return x.strip() if isinstance(x, str) else ""


def mirrors_of(name, kind):
    """The mirrored modules a quantity depends on (planner, 2026-12-07, item 6): boot (the draws), thin (class S2 and the cap), blend (C1), replay (the replay's rows)."""
    parts = name.split(".")
    m = set()
    if kind in ("interval_end", "p") or parts[-1] in ("B_eff", "skipped", "status", "raised") or (parts[0] == "test" and parts[1] != "cons"):
        m.add("boot")
    arms = set(a for a in ARMS if a in parts)
    for tok in parts:
        if tok in D_ARMS:
            arms |= set(D_ARMS[tok])
    if parts[0] == "test":
        tok = parts[1]
        if tok in ("H1", "H1F"):
            arms |= set(D_ARMS["D1"])
        elif tok in HA_D:
            arms |= set(D_ARMS[HA_D[tok]])
            if parts[-1] in ("p_adj", "holm_rank", "holm_threshold", "label"):
                for d in HA_D.values():
                    arms |= set(D_ARMS[d])
        elif tok in ("ship", "words", "holm", "S13"):
            for d in D_ARMS.values():
                arms |= set(d)
            arms |= {"T2C1", "C1", "C2"}
        elif tok == "F2" and len(parts) > 2:
            arms.add(parts[2])
    if parts[0] != "test" and len(parts) > 1 and parts[1] in ("changed", "flag5"):
        arms |= {"T2C1", "C1"}
    if parts[0] != "test" and len(parts) > 1 and parts[1] in ("F1", "F3", "F4", "S3", "S15") and len(parts) > 2:
        arms |= set(D_ARMS.get(parts[2], ())) if parts[1] == "S3" else {parts[2]}
    if any(a.startswith("T2") for a in arms):
        m.add("thin")
    if arms & {"C1", "T2C1", "T2C2"}:
        m.add("blend")
    no_replay = {"n.plates", "n.scored_items", "n.found_items", "n.crash_plates", "s1.limit_pass", "s1.limit_proceed", "s1.median_r0_recomputed", "s1.median_r0_published",
                 "s1.median_r0_absdiff"}       # published rows only: no replay row enters
    stage = parts[0] != "test" and len(parts) > 2 and parts[1] in ("s1", "n") and ".".join(parts[1:3]) not in no_replay
    stage = stage or (parts[0] != "test" and len(parts) > 1 and parts[1] in ("S7", "S8", "S13"))
    if arms - {"R0"} or stage or ("R0" in arms and any(t.startswith("plate") or t in ("D5", "D6t", "F4") for t in parts)):
        m.add("replay")
    if len(parts) > 2 and parts[1] == "s1" and parts[2] == "names_outside_table":
        m.add("thin")
    return m


# ------------------------------------------------------------------------------------------------------------------------------------ known limits per quantity
LIMIT_LEGEND = {"r0_non_row_items": "stage 1 compares EVERY kept item with R0, but R0 of a kept item that is no row is the volume of the chain's final run file, which is not among the published rows: "
                                    "the replay's v_stock stands in for it, so that comparison is not made (the per-plate total of stage 1 is) and plate totals carry the stand-in"}
PLATE_TOKENS = ("D5", "F4", "D6t")


def limits_of(name):
    """The known limits of a quantity (planner, 2026-12-07, point 3 of the check of the text): the stage-1 quantities, every plate-level quantity of an arithmetic arm, S13 and the
    decisions that read them carry `r0_non_row_items`.  Everything computed from the published rows of scored items alone carries none."""
    parts = name.split(".")
    s1 = len(parts) > 2 and parts[1] == "s1" and parts[2] in ("failed_plates", "failed_plate_ids", "fallback_items", "fallback_item_ids", "fallback_reasons", "verdict", "words")
    decision = parts[0] == "test" and len(parts) > 1 and parts[1] in ("ship", "words", "holm", "HA4", "HA5", "capture")
    plate = any(t.startswith("plate") for t in parts) and any(t in ARMS for t in parts)
    return {"r0_non_row_items"} if (s1 or decision or plate or any(t in PLATE_TOKENS for t in parts) or (len(parts) > 1 and parts[1] == "S13")) else set()



# ------------------------------------------------------------------------------------------------------------------------------------ the arms (2.2)
def blend(v_plane, v_carve):
    """C1 (2.2): exp(0.75 ln F(v_plane) + 0.25 ln F(v_carve)), F(v) = max(v, 1 mL)."""
    vp, vc = np.asarray(v_plane, float), np.asarray(v_carve, float)
    return np.exp(W_PLANE * np.log(np.maximum(vp, FLOOR_ML)) + (1.0 - W_PLANE) * np.log(np.maximum(vc, FLOOR_ML)))


def t2_cap(vx, area, height, in_class, t, H, L):
    """T2(X) (2.2): min(V_X, A t / 10) if the name is in S2 and h <= H and A <= L^2 / 100, else V_X (A cm^2; t, H, L, h mm).  Returns (volume, changed) with
    changed = the cap binds (A t / 10 < V_X, all three conditions holding).  A missing footprint or height leaves the item on V_X."""
    vx, area, height = np.asarray(vx, float), np.asarray(area, float), np.asarray(height, float)
    with np.errstate(invalid="ignore"):
        cap = area * np.asarray(t, float) / 10.0
        size_ok = (height <= np.asarray(H, float)) & (area <= np.asarray(L, float) ** 2 / 100.0)
        use = np.asarray(in_class, bool) & size_ok & np.isfinite(cap)
        v = np.where(use, np.minimum(vx, cap), vx)
        changed = use & (cap < vx)
    return v, changed


def load_s2_class(path, check_sha=True):
    """(members, known): members = {name: (t, H, L)} of the five names of S2 with t, H, L the geometric means of the two models' typical thickness, piece height and
    piece length (the table's j1_/j2_ columns); known = every name of the table (a name outside it is counted and listed, 2.2)."""
    if check_sha and sha256_file(path) != PRIOR_TABLE_SHA256:
        raise SystemExit("REFUSED: the prior table is not the frozen one (sha256 differs from 1.2 item 3)")
    tab = pd.read_csv(path, dtype=str, keep_default_na=False)
    tab["_k"] = tab["name"].map(lambda x: x.strip())
    members = {}
    for nm in S2_NAMES:
        rows = tab[tab["_k"] == nm]
        if len(rows) != 1:
            raise SystemExit(f"REFUSED: name '{nm}' of class S2 is not exactly once in the prior table")
        r = rows.iloc[0]
        geo = lambda a, b: math.sqrt(float(a) * float(b))  # noqa: E731
        members[nm] = (geo(r["j1_thk_typ"], r["j2_thk_typ"]), geo(r["j1_height_mm"], r["j2_height_mm"]), geo(r["j1_dim_mm"], r["j2_dim_mm"]))
    return members, set(tab["_k"])


def lookup(names, members):
    """(in_class, t, H, L) arrays for the names (NaN where the name is in no class)."""
    n = len(names)
    cls, t, H, L = np.zeros(n, bool), np.full(n, np.nan), np.full(n, np.nan), np.full(n, np.nan)
    for i, x in enumerate(names):
        hit = members.get(norm_name(x))
        if hit is not None:
            cls[i], t[i], H[i], L[i] = True, hit[0], hit[1], hit[2]
    return cls, t, H, L


def r0_volume(v_hat, v_stock):
    """R0 of a kept item that is a scored item's row (planner, item 1): the scorer's PUBLISHED volume V_hat; the replay's v_stock is only compared with it (stage 1)."""
    return v_hat


# ------------------------------------------------------------------------------------------------------------------------------------ metrics (M5, M7)
def item_error(vol, vg, found):
    """M5 strict error, percent: 100 |V / V_g - 1| for a found item; a missed item has volume 0 and error 100 (M2)."""
    vol, vg, found = np.asarray(vol, float), np.asarray(vg, float), np.asarray(found, bool)
    return np.where(found, 100.0 * np.abs(vol / vg - 1.0), 100.0)


def plate_total_error(total_vol, vg_total, crash):
    """M7: 100 |sum of volume over every kept item / sum of V_g over scored items - 1|; a failed run has total 0, error 100."""
    return 100.0 if crash else 100.0 * abs(total_vol / vg_total - 1.0)


# ------------------------------------------------------------------------------------------------------------------------------------ bootstrap (3.5)
def groups_of(labels):
    """Group ids in the sorted order of the distinct labels (as `sorted(set(labels))` of the first scorer), and their number."""
    lab = np.asarray(labels, dtype=object).tolist()
    uniq = sorted(set(lab))
    index = {u: i for i, u in enumerate(uniq)}
    return np.fromiter((index[x] for x in lab), dtype=np.int64, count=len(lab)), len(uniq)


def _counts_chunk(rng, G, m):
    """m replicates: row k = how often each group is drawn; the draws are m successive calls `rng.integers(0, G, G)` (one per replicate)."""
    draws = np.empty((m, G), dtype=np.int64)
    for k in range(m):
        draws[k] = rng.integers(0, G, G)
    flat = (draws + (np.arange(m, dtype=np.int64) * G)[:, None]).ravel()
    return np.bincount(flat, minlength=m * G).reshape(m, G)


def _sorted_by_value(vals, gid):
    order = np.argsort(vals, kind="stable")
    return vals[order], gid[order]


def _wmedian(sv, sg, C):
    """np.median of the multiset in which item i (sorted ascending by value) appears C[row, group of i] times; also the size of the multiset."""
    cum = np.cumsum(C[:, sg], axis=1)
    tot = cum[:, -1]
    k1, k2 = (tot - 1) // 2, tot // 2
    i1 = (cum > k1[:, None]).argmax(axis=1)
    i2 = (cum > k2[:, None]).argmax(axis=1)
    return (sv[i1] + sv[i2]) / 2.0, tot


def _finite(x, what):
    x = np.asarray(x, float)
    if not np.isfinite(x).all():
        raise ValueError(f"non-finite value in {what}")
    return x


def p_value(d, B_eff):
    """3.5: p = min(1, 2 (1 + min(#{d* <= 0}, #{d* >= 0})) / (B' + 1))."""
    return float(min(1.0, 2.0 * (1 + min(int((d <= 0).sum()), int((d >= 0).sum()))) / (B_eff + 1)))


def _wmean(vals, gid, C):
    """Mean of the multiset in which item i appears C[row, group of i] times; also the size of the multiset (NaN for an empty multiset)."""
    G = C.shape[1]
    s = np.bincount(gid, weights=vals, minlength=G)
    n = np.bincount(gid, minlength=G).astype(float)
    tot = C @ n
    with np.errstate(invalid="ignore", divide="ignore"):
        return (C @ s) / tot, tot


def _rows_to_counts(draws, G):
    m = draws.shape[0]
    flat = (draws + (np.arange(m, dtype=np.int64) * G)[:, None]).ravel()
    return np.bincount(flat, minlength=m * G).reshape(m, G)


def boot_single(vals, labels, B=B_DEFAULT, chunk=CHUNK, seed=SEED, stat="median"):
    """Scene-clustered percentile bootstrap of the median (3.5): (point, 2.5 and 97.5 percentiles)."""
    vals = _finite(vals, "boot_single")
    n = len(vals)
    if n == 0:
        return {"n": 0, "n_scenes": 0, "point": float("nan"), "lo": float("nan"), "hi": float("nan")}
    gid, G = groups_of(labels)
    sv, sg = _sorted_by_value(vals, gid)
    rng = np.random.default_rng(seed)
    d = np.empty(B)
    for s in range(0, B, chunk):
        m = min(chunk, B - s)
        C = _counts_chunk(rng, G, m)
        d[s:s + m] = _wmean(vals, gid, C)[0] if stat == "mean" else _wmedian(sv, sg, C)[0]
    return {"n": int(n), "n_scenes": int(G), "point": float(np.mean(vals) if stat == "mean" else np.median(vals)), "lo": float(np.percentile(d, 2.5)), "hi": float(np.percentile(d, 97.5))}


def boot_paired(a, b, labels, B=B_DEFAULT, mask=None, chunk=CHUNK, stat="median", seed=SEED):
    """Paired difference a - b of medians (stat="median", 3.5) or of means (stat="mean": the RNRI of the first test's H3a and H4), both arms resampled jointly by label.  With `mask`
    (D4, F3): ALL labels are resampled, the two statistics are taken over the masked items that the resample holds, a resample that holds none is skipped and counted, and the interval and
    the p-value use the draws that were not skipped (B').  `seed` is 0 for every registered interval (S16 uses 1 to 100)."""
    a, b = _finite(a, "boot_paired a"), _finite(b, "boot_paired b")
    gid, G = groups_of(labels)
    part = np.ones(len(a), bool) if mask is None else np.asarray(mask, bool)
    n = int(part.sum())
    nan = float("nan")
    res = {"n": n, "n_scenes": int(G), "n_scenes_part": int(len(set(gid[part].tolist()))), "point": nan, "lo": nan, "hi": nan, "p": nan, "B": int(B), "B_eff": 0, "skipped": int(B)}
    if n == 0:
        return res
    ap, bp, gp = a[part], b[part], gid[part]
    sa, ga = _sorted_by_value(ap, gp)
    sb, gb = _sorted_by_value(bp, gp)
    rng = np.random.default_rng(seed)
    d, ok = np.empty(B), np.zeros(B, bool)
    for s in range(0, B, chunk):
        m = min(chunk, B - s)
        C = _counts_chunk(rng, G, m)
        if stat == "mean":
            ma, tot = _wmean(ap, gp, C)
            mb, _ = _wmean(bp, gp, C)
        else:
            ma, tot = _wmedian(sa, ga, C)
            mb, _ = _wmedian(sb, gb, C)
        d[s:s + m], ok[s:s + m] = ma - mb, tot > 0
    d = d[ok]
    point = float(np.mean(ap) - np.mean(bp)) if stat == "mean" else float(np.median(ap) - np.median(bp))
    res.update({"point": point, "B_eff": int(len(d)), "skipped": int(B - len(d))})
    if len(d):
        res.update({"lo": float(np.percentile(d, 2.5)), "hi": float(np.percentile(d, 97.5)), "p": p_value(d, len(d))})
    return res


def boot_unpaired(a, la, b, lb, B=B_DEFAULT, chunk=CHUNK, seed=SEED):
    """S9: difference a - b of the medians of two independent samples, each resampled by its own scenes; ONE generator, replicate by replicate first the draw of a's scenes, then
    the draw of b's scenes (5, S9)."""
    a, b = _finite(a, "boot_unpaired a"), _finite(b, "boot_unpaired b")
    ga, Ga = groups_of(la)
    gb, Gb = groups_of(lb)
    sa, sga = _sorted_by_value(a, ga)
    sb, sgb = _sorted_by_value(b, gb)
    rng = np.random.default_rng(seed)
    d = np.empty(B)
    for s in range(0, B, chunk):
        m = min(chunk, B - s)
        da, db = np.empty((m, Ga), dtype=np.int64), np.empty((m, Gb), dtype=np.int64)
        for r in range(m):
            da[r] = rng.integers(0, Ga, Ga)
            db[r] = rng.integers(0, Gb, Gb)
        d[s:s + m] = _wmedian(sa, sga, _rows_to_counts(da, Ga))[0] - _wmedian(sb, sgb, _rows_to_counts(db, Gb))[0]
    return {"n_a": int(len(a)), "n_b": int(len(b)), "scenes_a": int(Ga), "scenes_b": int(Gb), "point": float(np.median(a) - np.median(b)), "lo": float(np.percentile(d, 2.5)),
            "hi": float(np.percentile(d, 97.5)), "p": p_value(d, B)}


def naive_boot1(vals, labels, B):
    """The first scorer's boot1 written out (the reference for the tests): concatenate the drawn scenes, np.median."""
    vals = np.asarray(vals, float)
    lab = np.asarray(labels, object)
    g = [np.flatnonzero(lab == s) for s in sorted(set(lab.tolist()))]
    rng = np.random.default_rng(SEED)
    d = np.array([np.median(np.concatenate([vals[g[i]] for i in rng.integers(0, len(g), len(g))])) for _ in range(B)])
    return float(np.median(vals)), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def naive_boot2(a, b, labels, B, mask=None, stat=np.median, seed=SEED):
    """The first scorer's boot2 written out, with the skip convention of D4 and F3 when `mask` is given; returns (point, lo, hi, p, B_eff)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    lab = np.asarray(labels, object)
    part = np.ones(len(a), bool) if mask is None else np.asarray(mask, bool)
    g = [np.flatnonzero(lab == s) for s in sorted(set(lab.tolist()))]
    rng = np.random.default_rng(seed)
    d = []
    for _ in range(B):
        idx = np.concatenate([g[i] for i in rng.integers(0, len(g), len(g))])
        idx = idx[part[idx]]
        if len(idx):
            d.append(stat(a[idx]) - stat(b[idx]))
    d = np.array(d)
    point = float(stat(a[part]) - stat(b[part]))
    if not len(d):
        return point, float("nan"), float("nan"), float("nan"), 0
    return point, float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5)), p_value(d, len(d)), int(len(d))


def naive_boot_unpaired(a, la, b, lb, B, seed=SEED):
    """boot_unpaired written out: concatenate the drawn scenes of each sample, np.median, difference (the reference for the tests)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    la, lb = np.asarray(la, object), np.asarray(lb, object)
    ga = [np.flatnonzero(la == s) for s in sorted(set(la.tolist()))]
    gb = [np.flatnonzero(lb == s) for s in sorted(set(lb.tolist()))]
    rng = np.random.default_rng(seed)
    d = []
    for _ in range(B):
        ia = rng.integers(0, len(ga), len(ga))
        ib = rng.integers(0, len(gb), len(gb))
        d.append(np.median(np.concatenate([a[ga[i]] for i in ia])) - np.median(np.concatenate([b[gb[i]] for i in ib])))
    d = np.array(d)
    return float(np.median(a) - np.median(b)), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5)), p_value(d, B)


# ------------------------------------------------------------------------------------------------------------------------------------ labels, Holm, flags, ship (4, 7)
def holm_adjust(ps):
    """4.1/3.5: Holm step-down on [(name, p), ...] in increasing order of p (equal p keep the listing order): p_adj(k) = min(1, max over j <= k of (m - j + 1) p_(j)).
    Returns {name: (p_adj, rank (1-based), threshold alpha / (m - rank + 1))}."""
    m = len(ps)
    order = sorted(range(m), key=lambda i: (ps[i][1], i))
    run, out = 0.0, {}
    for r, i in enumerate(order):
        run = max(run, min(1.0, (m - r) * ps[i][1]))
        out[ps[i][0]] = (run, r + 1, ALPHA / (m - r))
    return out


def label_h1(lo, hi):
    """7.1: SUPPORTED if U < 0; otherwise NOT SUPPORTED if L > -2.0; otherwise INCONCLUSIVE (applied in this order, on unrounded values)."""
    if hi < 0:
        return "SUPPORTED"
    if lo > -2.0:
        return "NOT SUPPORTED"
    return "INCONCLUSIVE"


def label_h1f(hi_f):
    """7.1b: SUPPORTED-F if U_F < 0, otherwise NOT SHOWN-F."""
    return "SUPPORTED-F" if hi_f < 0 else "NOT SHOWN-F"


def intervals_disagree(hi, hi_f):
    """7.1b (planner, 2026-12-07): the two intervals disagree about 0 iff exactly one of U < 0 and U_F < 0 holds (not printed when H1 is NOT TESTED)."""
    return bool((hi < 0) != (hi_f < 0))


def label_ha(point, p_adj, tested=True):
    """7.2: SUPPORTED if the adjusted p < 0.05 and the point estimate < 0; REVERSED if the adjusted p < 0.05 with the opposite sign; NOT SHOWN otherwise (an adjusted p of
    0.05 or more included); NOT TESTED when the hypothesis is not tested (HA3 below 20 changed found items or below 8 scenes that hold one)."""
    if not tested:
        return NOT_TESTED
    if p_adj < ALPHA and point < 0:
        return "SUPPORTED"
    if p_adj < ALPHA and point > 0:
        return "REVERSED"
    return "NOT SHOWN"


def ha3_testable(n_changed, n_scenes_with_changed):
    """4.1 HA3: needs at least 20 changed found items from at least 8 scenes, otherwise NOT TESTED (it then enters Holm with p = 1)."""
    return bool(n_changed >= MIN_CHANGED and n_scenes_with_changed >= MIN_CHANGED_SCENES)


def label_r6(hi):
    """7.2: R6 SUPPORTED if U < 0, NOT SHOWN otherwise."""
    return "SUPPORTED" if hi < 0 else "NOT SHOWN"


def flag_status(lo):
    """7.3 flags 1 to 4: raised iff L > 0 on the paired comparison; a flag that cannot be evaluated (no interval) is 'not evaluated' and counts as raised in 7.4."""
    if lo is None or not math.isfinite(lo):
        return NOT_EVALUATED
    return "raised" if lo > 0 else "ok"


def flag5(err_cap, err_nocap):
    """7.3 flag 5 on the changed found items: applies with at least 20 of them (no minimum number of scenes); raised if for MORE than 25 % of them the strict error under the arm
    exceeds that under the same arm without the cap by MORE than 10 percent points.  Returns n, n_worse, share_worse, applies, raised."""
    e1, e0 = np.asarray(err_cap, float), np.asarray(err_nocap, float)
    n = int(len(e1))
    n_worse = int(((e1 - e0) > 10.0).sum())
    share = n_worse / n if n else float("nan")
    applies = n >= MIN_CHANGED
    return {"n": n, "n_worse": n_worse, "share_worse": share, "applies": applies, "raised": bool(applies and share > 0.25)}


def ship_decision(h1_label, flags, ha1, ha2, ha3, point_c1, point_c2):
    """7.4.  `flags`: {X: {"F1": status, "F2": status, "F3": status, "F4": status, "F5": 'ok'|'raised'|'not applicable'|'not evaluated'}} for X in T2C1, C1, C2 (statuses as
    flag_status; a flag that is not evaluated counts as raised).  HA3 blocks only when REVERSED (NOT TESTED and NOT SHOWN are not REVERSED).
    Returns {decision, route, blocked_by, admitted_C1, admitted_C2}."""
    def bad(x, which):
        return [f for f in which if flags[x].get(f, NOT_EVALUATED) in ("raised", NOT_EVALUATED)]

    def blockers_of(x, which):          # 7.4: a blocker is a code and a reason, in separate fields; the codes are `F<k> of T2(C1)`, `F<k> of C1`, `F<k> of C2`
        return [{"code": f"{f} of {ARM_WORDS[x]}", "reason": flags[x].get(f, NOT_EVALUATED)} for f in bad(x, which)]
    out = {"decision": None, "route": None, "blocked_by": [], "admitted_C1": False, "admitted_C2": False}
    if h1_label == NOT_TESTED:
        out.update(decision=NOT_DECIDED, route="not tested", blocked_by=[{"code": "H1", "reason": NOT_TESTED}])      # 7.4, fourth row: the one blocker is H1, NOT TESTED
        return out
    blockers = blockers_of("T2C1", ("F1", "F2", "F3", "F4", "F5"))
    if ha3 == "REVERSED":
        blockers.append({"code": "HA3", "reason": "REVERSED"})
    if h1_label == "SUPPORTED" and not blockers:
        out.update(decision="FROZEN-2", route="H1")
        return out
    out["blocked_by"] = blockers if h1_label == "SUPPORTED" else [{"code": "H1", "reason": h1_label}]
    out["admitted_C1"] = bool(ha1 == "SUPPORTED" and not bad("C1", ("F1", "F2", "F3", "F4")))
    out["admitted_C2"] = bool(ha2 == "SUPPORTED" and not bad("C2", ("F1", "F2", "F3", "F4")))
    for x, ha in (("C1", ha1), ("C2", ha2)):          # the flags that stop an arm whose hypothesis holds are blockers too
        if ha == "SUPPORTED":
            out["blocked_by"] += blockers_of(x, ("F1", "F2", "F3", "F4"))
    out["route"] = "component rule"
    if out["admitted_C1"] and out["admitted_C2"]:
        out["decision"] = "C2" if point_c2 < point_c1 else "C1"   # exact tie: C1
    elif out["admitted_C1"]:
        out["decision"] = "C1"
    elif out["admitted_C2"]:
        out["decision"] = "C2"
    else:
        out["decision"] = "FROZEN-1"
    return out


def capture_recommendation(decision, ha5_label, r6_label, d6t_lo_t2c1, d6t_lo_r0):
    """7.4 in the planner's wording of 2026-12-07: three captures are recommended iff HA5 is SUPPORTED when FROZEN-2 ships, or R6 is SUPPORTED when FROZEN-1 ships or H1 is NOT TESTED,
    and the interval of D6t of that arm (T2C1 resp. R0) does not lie wholly above 0 (not L > 0).  C1 and C2: no test is registered, none is recommended.
    Returns True or False: a number that the rule needs and that is not evaluated, or a label that is NOT TESTED, gives False (7.4: otherwise not recommended; never empty)."""
    if decision == "FROZEN-2":
        label, lo = ha5_label, d6t_lo_t2c1
    elif decision == "FROZEN-1" or decision == NOT_DECIDED:
        label, lo = r6_label, d6t_lo_r0
    else:
        return False
    if label is None or lo is None or not math.isfinite(lo):
        return False
    return bool(label == "SUPPORTED" and not lo > 0)


def stage1_verdict(n, failed, median_absdiff):
    """3.7: at most floor(0.02 n) failed plates and a median of R0 that agrees (<= 1e-9 absolute): PASSED; from there to floor(0.10 n) with an agreeing median: FALLBACK;
    more failed plates or a median that differs: NOT TESTED."""
    if median_absdiff is not None and median_absdiff > S1_MEDIAN_ABS:
        return NOT_TESTED
    if failed > n // 10:
        return NOT_TESTED
    if failed > (2 * n) // 100:
        return FALLBACK
    return PASSED


def fallback_words(verdict, k):
    """3.7: every label, flag and ship decision computed from an arithmetic arm of a root that PROCEEDS carries the words 'with k plates on the fallback'."""
    if verdict != FALLBACK:
        return ""
    return f"with {k} plate on the fallback" if k == 1 else f"with {k} plates on the fallback"


def words_of(roots_s1, roots):
    """3.7: the words of a label, flag or decision that reads the arithmetic arms of `roots`: every such root that PROCEEDS with the fallback, with its own k and named ('with 5 plates on the fallback (main)',
    'with 1 plate on the fallback (rep2)'), several joined by '; ' in the order given; empty if none does."""
    parts = []
    for r in roots:
        s1 = roots_s1.get(r)
        if s1 is not None and s1["verdict"] == FALLBACK and s1["words"]:
            parts.append(f"{s1['words']} ({r})")
    return "; ".join(parts)


# ------------------------------------------------------------------------------------------------------------------------------------ the root: join, stage 1, fallback, arms
def prepare_replay(tv, members):
    """The replay rows with the row verdict of 2.2 (planner's readings R1 and R2 of 2026-12-07, now in the text), amendment A1 applied (empty v_plane, finite envelope not above 0:
    v_plane := v_env, counted), the forced-carve fallback (CV := v_plane) and the volume of every arm that does not depend on R0 (R0 and T2(R0) are set in build_root, where the published
    V_hat is known).  A row PASSES if it has a plane volume, its row status and cell status are ok and its own flag `identity_pass` is true (text v7); `cell_identity_ok` is not read.  A row of amendment A1 passes
    if its row status and cell status are ok, `inputs_ok`, no `identity_conflict`, `v_stock` finite and, on the plane path, `v_stock` equal to `v_env` to 1e-6 relative; a `v_carve` that is not finite is handled as in CV."""
    k = tv.copy().reset_index(drop=True)
    for c in ("v_stock", "v_carve", "v_plane", "v_env", "footprint_cm2", "height_med_mm"):
        k[c] = pd.to_numeric(k[c], errors="coerce")
    k["chain_item_id"] = k["chain_item_id"].astype(int)
    k["scene"] = k["scene"].astype(str)
    has_plane = np.isfinite(k["v_plane"].to_numpy(float))
    a1 = (k["v_plane"].isna() & np.isfinite(k["v_env"]) & (k["v_env"] <= 0)).to_numpy()
    vs, ve = k["v_stock"].to_numpy(float), k["v_env"].to_numpy(float)
    ok_status = ((k["row_status"].astype(str) == "ok") & (k["cell_status"].astype(str) == "ok")).to_numpy()
    plane_path = (k["gate_path"].astype(str) == "plane").to_numpy()
    a1_pass = (a1 & ok_status & as_bool(k["inputs_ok"]) & ~as_bool(k["identity_conflict"]) & np.isfinite(vs)
               & (~plane_path | rel_close_arr(vs, ve, S1_REL)))                           # READING R2 (text v7: a v_carve that is not finite is handled as in CV)
    k["row_pass"] = (has_plane & ok_status & as_bool(k["identity_pass"])) | a1_pass         # READING R1 (text v7: row status and cell status ok, identity_pass; `cell_identity_ok` is not read)
    k["a1"] = a1
    k.loc[a1, "v_plane"] = k.loc[a1, "v_env"]
    cv_fb = (~as_bool(k["carve_available"])) | ~np.isfinite(k["v_carve"].to_numpy(float))
    k["cv_fallback"] = cv_fb
    k["v_carve_eff"] = np.where(cv_fb, k["v_plane"], k["v_carve"])
    names = [norm_name(x) for x in k["item_name"]]
    k["name"] = names
    cls, t, H, L = lookup(names, members)
    k["cls"], k["t_mm"], k["H_mm"], k["L_mm"] = cls, t, H, L
    area, hgt = k["footprint_cm2"].to_numpy(float), k["height_med_mm"].to_numpy(float)   # READING R4 (decided): height_med_mm, footprint_cm2, item_name
    vc, vp = k["v_carve_eff"].to_numpy(float), k["v_plane"].to_numpy(float)
    vol = {"CV": vc, "C2": vp, "C1": blend(vp, vc)}
    changed = {}
    for x in ("C2", "C1"):
        vol["T2" + x], changed[x] = t2_cap(vol[x], area, hgt, cls, t, H, L)
    for a, v in vol.items():
        k["vol_" + a] = v
    k["changed_C1"], k["changed_C2"] = changed["C1"], changed["C2"]
    return k


def kept_count(n_published, n_replay):
    """3.7: the kept items of a plate are the chain's: the published count (the scored row items and the run record), never the number of replay rows."""
    return int(n_published)


def plate_goes_full(total_fail, n_replay, n_kept):
    """3.7: every kept item of a plate takes the fallback only if the plate's TOTAL fails or the plate has MORE replay rows than kept chain items; with fewer replay rows only the items without a row do."""
    return bool(total_fail or n_replay > n_kept)


def plate_failed(full, any_item_on_fallback, n_replay, n_kept):
    """3.7: a plate counts as failed if any of its kept items takes the fallback; with fewer replay rows than kept items it counts as failed."""
    return bool(full or any_item_on_fallback or n_replay < n_kept)


def missing_rows_volume(vhat, miss):
    """3.7: a kept row item without a replay row takes the fallback, R0 = its published V_hat, in the plate total of stage 1 and in every arm."""
    return float(np.asarray(vhat, float)[np.asarray(miss, int)].sum()) if len(miss) else 0.0


def plate_gate_paths(k):
    """S7 (planner, 2026-12-07): the chain's gate path is chosen once per plate, so every scored item of a plate, found or missed, belongs to its plate's stratum.  The plate's path is read from the
    replay rows of its kept items (`gate_path`, every row whatever its verdict).  Returns ({scene: path}, [scenes whose rows disagree]); a plate without a replay row, or whose rows disagree, has no path
    (its items are in no stratum and are counted)."""
    seen = {}
    for sc_, g in zip(k["scene"].astype(str), k["gate_path"].astype(str).str.strip()):
        if g.lower() not in ("", "nan", "none"):
            seen.setdefault(sc_, set()).add(g)
    return {sc_: next(iter(v)) for sc_, v in seen.items() if len(v) == 1}, sorted(sc_ for sc_, v in seen.items() if len(v) > 1)


def build_root(items_all, scenes_all, tv, members, known, published_median=None):
    """Join the first scorer's rows of arm FROZEN1 with the replay rows and apply stage 1 (3.7) and the fallback (2.2).  Returns a dict with the scored-item table `items`
    (volume and error under every arm), the plate table `plates` and the stage-1 numbers `s1`."""
    it = items_all[items_all["arm"] == "FROZEN1"].copy()
    it["gid"] = it["gid"].astype(int)
    it["scene"] = it["scene"].astype(str)
    it = it.sort_values(["scene", "gid"]).reset_index(drop=True)
    sc = scenes_all[scenes_all["arm"] == "FROZEN1"].copy()
    sc["scene"] = sc["scene"].astype(str)
    sc = sc[sc["scene"].isin(set(it["scene"]))].sort_values("scene").reset_index(drop=True)   # N: plates with at least one scored item (6.4 of the first text)
    sc["crash"] = ~sc["status"].astype(str).isin(OK_STATUS)
    k = prepare_replay(tv, members)
    if k.duplicated(["scene", "chain_item_id"]).any():
        raise ValueError("duplicate (scene, chain_item_id) in the replay rows")
    nk, ni = len(k), len(it)
    vg, vhat, found = it["V_g"].to_numpy(float), it["V_hat"].to_numpy(float), (it["found"].to_numpy(int) == 1)
    row_item = pd.to_numeric(it["row_item"], errors="coerce").fillna(-1).astype(int).to_numpy()
    key_index = {(s, i): j for j, (s, i) in enumerate(zip(k["scene"], k["chain_item_id"]))}
    kidx, iidx = k.groupby("scene").indices, it.groupby("scene").indices
    v_stock, row_pass = k["v_stock"].to_numpy(float), k["row_pass"].to_numpy(bool)
    fb_row, reason_row = np.zeros(nk, bool), np.array([""] * nk, dtype=object)
    r0 = v_stock.copy()    # R0 of the kept items: V_hat for a row item (set below); the replay's v_stock for a kept item that is no row (the chain's run file is not among the published rows)
    item_row, item_fb, reason_item = np.full(ni, -1), np.zeros(ni, bool), np.array([""] * ni, dtype=object)
    plate_rec = []
    for _, p in sc.iterrows():
        s, ii = p["scene"], iidx[p["scene"]]
        kk = kidx.get(s, np.array([], dtype=int))
        vg_tot = float(vg[ii].sum())
        rec = {"scene": s, "crash": bool(p["crash"]), "vg_total": vg_tot, "tot_pub": float(p["tot_v_ape"]), "sgn_pub": float(p["tot_v_sgn"]), "n_tv": int(len(kk)), "n_items": kept_count(p["n_items"], len(kk)), "n_row": int(found[ii].sum()), "n_unnamed": 0,
               "state": "crash", "failed": False, "full_fb": False, "unseen": 0.0}
        if p["crash"]:
            plate_rec.append(rec)
            continue
        vs_sum = float(v_stock[kk].sum()) if len(kk) else 0.0
        n_kept = rec["n_items"]
        have = set(k["chain_item_id"].to_numpy()[kk].tolist())
        miss = [i for i in ii if found[i] and int(row_item[i]) not in have]             # scored row items without a replay row: each takes R0 = its published V_hat (3.7)
        miss_vol = missing_rows_volume(vhat, miss)
        n_unnamed = max(n_kept - len(kk) - len(miss), 0)                                # kept items without a replay row that are no row: no id, no published volume
        unseen_nonrow = max(vg_tot * (1.0 + float(p["tot_v_sgn"]) / 100.0) - vs_sum - miss_vol, 0.0) if n_unnamed else 0.0     # READING R8: what the published total leaves for them
        total_fail = not rel_close(plate_total_error(vs_sum + miss_vol + unseen_nonrow, vg_tot, False), rec["tot_pub"], S1_REL)
        too_many = len(kk) > n_kept
        full = plate_goes_full(total_fail, len(kk), n_kept)
        why = "extra_rows" if too_many else "plate_total"
        for j in kk:
            if full:
                fb_row[j], reason_row[j] = True, why
            elif not row_pass[j]:
                fb_row[j], reason_row[j] = True, "replay_flag"
        for i in ii:
            if not found[i]:
                continue
            j = key_index.get((s, int(row_item[i])))
            if j is None:
                item_fb[i], reason_item[i] = True, "no_replay_row"
                continue
            item_row[i] = j
            r0[j] = r0_volume(vhat[i], v_stock[j])               # READING R3 (confirmed by the planner): R0 = published V_hat; the fallback takes R0's value in every arm
            if not full and row_pass[j] and not rel_close(v_stock[j], vhat[i], S1_REL):
                fb_row[j], reason_row[j] = True, "compare"
            item_fb[i], reason_item[i] = bool(fb_row[j]), str(reason_row[j])
        rec["full_fb"] = full
        rec["state"] = "full_fallback" if full else "ok"
        rec["n_unnamed"] = n_unnamed
        rec["failed"] = plate_failed(full, bool(fb_row[kk].any() or item_fb[ii].any()), len(kk), n_kept)
        if not full:               # the kept items without a replay row take R0 in every arm: a row item its published V_hat, the others (READING R8) what the published total leaves
            rec["unseen"] = miss_vol + unseen_nonrow
        plate_rec.append(rec)
    plates = pd.DataFrame(plate_rec)
    area, hgt = k["footprint_cm2"].to_numpy(float), k["height_med_mm"].to_numpy(float)
    vol = {a: k["vol_" + a].to_numpy(float) for a in ("CV", "C2", "C1", "T2C1", "T2C2")}
    vol["R0"] = r0
    vol["T2R0"], _chg_r0 = t2_cap(r0, area, hgt, k["cls"].to_numpy(bool), k["t_mm"].to_numpy(float), k["H_mm"].to_numpy(float), k["L_mm"].to_numpy(float))
    vol_eff = {a: np.where(fb_row, r0, vol[a]) for a in ARMS}
    changed_row = {x: k["changed_" + x].to_numpy(bool) & ~fb_row for x in ("C2", "C1")}      # planner, item 2: a fallback item is never a changed item
    out = it[["scene", "gid", "family", "V_g", "found", "row_item", "V_hat"] + [c for c in STRATA_COLS if c in it.columns]].copy()
    out["name"] = ""
    has = item_row >= 0
    out.loc[has, "name"] = k["name"].to_numpy(object)[item_row[has]]
    plate_gate, gate_conflicts = plate_gate_paths(k)          # S7: every scored item of a plate (found or missed) takes its plate's gate path
    out["gate"] = out["scene"].map(plate_gate).fillna("").astype(object)
    out.loc[out["scene"].isin(set(gate_conflicts)), "gate"] = "disagree"      # rows that disagree about the path: no stratum (counted), the label says why
    out["fb"], out["fb_reason"] = item_fb, reason_item
    for a in ARMS:
        v = np.zeros(ni)
        v[has] = vol_eff[a][item_row[has]]
        v[found & ~has] = vhat[found & ~has]
        out["vol_" + a] = v
        out["err_" + a] = item_error(v, vg, found)
    out["found"] = found
    out["changed"] = False
    out.loc[has, "changed"] = changed_row["C1"][item_row[has]] & found[has]
    out["changed_C2"] = False
    out.loc[has, "changed_C2"] = changed_row["C2"][item_row[has]] & found[has]
    for a in ARMS:
        tot, totv = np.empty(len(plates)), np.empty(len(plates))
        for q, rec in enumerate(plate_rec):
            kk = kidx.get(rec["scene"], np.array([], dtype=int))
            if rec["crash"]:
                tot[q], totv[q] = 100.0, 0.0                       # a failed run has total 0, APE 100
            elif rec["full_fb"]:
                tot[q] = rec["tot_pub"]                           # every kept item takes R0's value: the chain's own total
                totv[q] = rec["vg_total"] * (1.0 + rec["sgn_pub"] / 100.0)
            else:
                totv[q] = float(vol_eff[a][kk].sum()) + rec["unseen"]
                tot[q] = plate_total_error(totv[q], rec["vg_total"], False)
        plates["tot_err_" + a] = tot
        plates["tot_vol_" + a] = totv
    # stage 1 numbers
    n_pl = len(plates)
    failed = plates["failed"].to_numpy(bool)
    fb_ids = [f"{out['scene'][i]}/g{int(out['gid'][i])}" for i in np.flatnonzero(item_fb)]
    nonrow = np.ones(nk, bool)
    nonrow[item_row[has]] = False
    fb_ids += [f"{k['scene'][j]}/k{int(k['chain_item_id'][j])}" for j in np.flatnonzero(fb_row & nonrow)]
    fb_ids += [f"{r['scene']}/missing{q}" for r in plate_rec for q in range(1, r["n_unnamed"] + 1)]          # kept items without a replay row and without an id
    reasons = pd.Series(list(reason_item[item_fb]) + list(reason_row[fb_row & nonrow]) + ["no_replay_row"] * sum(r["n_unnamed"] for r in plate_rec), dtype=object).value_counts().to_dict()
    med = float(np.median(out["err_R0"]))          # R0 = published volumes: the median is the same before and after any fallback (planner, item 1)
    absdiff = None if published_median is None else abs(med - float(published_median))
    cv_equal = int(((k["v_carve_eff"] == k["v_plane"]) & ~k["cv_fallback"]).sum())
    unknown = {}
    for nm in k["name"]:
        if nm not in known:
            unknown[nm] = unknown.get(nm, 0) + 1
    pn = it["pred_name"].to_numpy(object) if "pred_name" in it.columns else None
    mism = 0 if pn is None else int(sum(1 for i in np.flatnonzero(has) if norm_name(pn[i]) != k["name"].iloc[item_row[i]]))
    verdict = stage1_verdict(n_pl, int(failed.sum()), absdiff)
    s1 = {"n_plates": int(n_pl), "failed_plates": int(failed.sum()), "failed_plate_ids": sorted(plates.loc[failed, "scene"].tolist()), "fallback_items": len(fb_ids),
          "fallback_item_ids": sorted(fb_ids), "fallback_reasons": {str(a): int(b) for a, b in reasons.items()}, "a1_rows": int(k["a1"].sum()),
          "cv_fallback_rows": int(k["cv_fallback"].sum()), "cv_equals_plane_rows": cv_equal, "median_r0_recomputed": med, "median_r0_published": published_median,
          "median_r0_absdiff": absdiff, "limit_pass": (2 * n_pl) // 100, "limit_proceed": n_pl // 10, "verdict": verdict, "words": fallback_words(verdict, int(failed.sum())),
          "names_outside_table": sorted(unknown.items()), "replay_record_verifies": None,
          "n_kept": int(sum(r["n_items"] for r in plate_rec if not r["crash"])), "n_kept_non_row": int(sum(max(r["n_items"] - r["n_row"], 0) for r in plate_rec if not r["crash"])),
          "n_replay_rows": int(nk), "name_mismatch_items": mism}                # the kept items are the chain's published ones (3.7), not the replay rows
    ka = pd.DataFrame({"scene": k["scene"].to_numpy(object), "chain_item_id": k["chain_item_id"].to_numpy(int), "nonrow": nonrow, "fb": fb_row, **{"vol_" + a: vol_eff[a] for a in ARMS}})
    return {"items": out, "plates": plates, "s1": s1, "kept": k, "kept_arms": ka, "gate_conflicts": gate_conflicts}


# ------------------------------------------------------------------------------------------------------------------------------------ absolute estimates (3.6)
def abs_estimates(err, signed, found, scenes, plate_err, plate_scenes, B):
    """3.6 for one arm: median strict error with interval, median signed error of found items with interval (READING R6: scenes drawn among those that hold a found item),
    missed share, share within 10 % and 20 %, mean error (READING R5: uncapped, and capped at 100), 90th percentile, per-plate total volume error."""
    err, found = np.asarray(err, float), np.asarray(found, bool)
    signed = np.asarray(signed, float)
    scenes = np.asarray(scenes, object)
    o = {"n_items": int(len(err)), "median_ape": boot_single(err, scenes, B), "signed_found": boot_single(signed[found], scenes[found], B),
         "missed_share": float(1 - found.mean()) if len(found) else float("nan"), "le10": float((err <= 10).mean()), "le20": float((err <= 20).mean()),
         "mean_ape": float(err.mean()), "mean_ape_cap100": float(np.minimum(err, 100).mean()), "p90": float(np.percentile(err, 90))}
    if plate_err is not None and len(plate_err):
        pe = np.asarray(plate_err, float)
        o["plate_median"] = boot_single(pe, np.asarray(plate_scenes, object), B)
        o["plate_mean"], o["plate_p90"] = float(pe.mean()), float(np.percentile(pe, 90))
    return o


# ------------------------------------------------------------------------------------------------------------------------------------ quantities
class Quantities:
    def __init__(self):
        self.q = {}

    def put(self, name, value, kind):
        if kind not in KINDS:
            raise ValueError(kind)
        if isinstance(value, (np.floating, float)):
            value = None if not math.isfinite(float(value)) else float(value)
        elif isinstance(value, (np.integer,)):
            value = int(value)
        elif isinstance(value, (np.bool_,)):
            value = bool(value)
        if name in self.q:
            raise ValueError(f"duplicate quantity name {name}")
        self.q[name] = {"value": value, "kind": kind, "mirrors": sorted(mirrors_of(name, kind)), "limits": sorted(limits_of(name))}

    def interval(self, prefix, r, keys=("point", "lo", "hi")):
        for kx in keys:
            self.put(f"{prefix}.{kx}", r[kx], "point" if kx == "point" else "interval_end")

    def contrast(self, prefix, r):
        for kx in ("n", "n_scenes", "B_eff", "skipped"):
            self.put(f"{prefix}.{kx}", r[kx], "count")
        if "n_scenes_part" in r:
            self.put(f"{prefix}.n_scenes_part", r["n_scenes_part"], "count")
        self.put(f"{prefix}.point", r["point"], "point")
        self.put(f"{prefix}.lo", r["lo"], "interval_end")
        self.put(f"{prefix}.hi", r["hi"], "interval_end")
        self.put(f"{prefix}.p", r["p"], "p")


def put_abs(Q, prefix, o):
    Q.put(f"{prefix}.n_items", o["n_items"], "count")
    Q.interval(f"{prefix}.median_ape", o["median_ape"])
    Q.interval(f"{prefix}.signed_found", o["signed_found"])
    for kx in ("missed_share", "le10", "le20"):
        Q.put(f"{prefix}.{kx}", o[kx], "share")
    for kx in ("mean_ape", "mean_ape_cap100", "p90"):
        Q.put(f"{prefix}.{kx}", o[kx], "point")
    if "plate_median" in o:
        Q.interval(f"{prefix}.plate_median", o["plate_median"])
        Q.put(f"{prefix}.plate_mean", o["plate_mean"], "point")
        Q.put(f"{prefix}.plate_p90", o["plate_p90"], "point")


def signed_error(vol, vg):
    return 100.0 * (np.asarray(vol, float) / np.asarray(vg, float) - 1.0)


def root_statistics(Q, root, R, B, family_clusters=False):
    """Absolute estimates of every arm, D1 to D5, D7, the changed items and the flag contrasts of one root (and S3 for D2 and D3 with family clusters); returns the statistics the
    decision reads."""
    it, pl = R["items"], R["plates"]
    sc_items = it["scene"].to_numpy(object)
    found = it["found"].to_numpy(bool)
    vg = it["V_g"].to_numpy(float)
    S = {}
    for a in ARMS:
        o = abs_estimates(it["err_" + a], np.where(found, signed_error(it["vol_" + a], vg), np.nan), found, sc_items, pl["tot_err_" + a], pl["scene"], B)
        put_abs(Q, f"{root}.abs.{a}", o)
    err = {a: it["err_" + a].to_numpy(float) for a in ARMS}
    pe = {a: pl["tot_err_" + a].to_numpy(float) for a in ARMS}
    pls = pl["scene"].to_numpy(object)
    for name in ("D1", "D2", "D3", "D7"):
        x, y = D_ARMS[name]
        S[name] = boot_paired(err[x], err[y], sc_items, B)
        Q.contrast(f"{root}.{name}", S[name])
    chg = it["changed"].to_numpy(bool)
    S["D4"] = boot_paired(err["T2C1"], err["C1"], sc_items, B, mask=chg)
    Q.contrast(f"{root}.D4", S["D4"])
    S["D5"] = boot_paired(pe["T2C1"], pe["R0"], pls, B)
    Q.contrast(f"{root}.D5", S["D5"])
    Q.put(f"{root}.changed.n_items", int(chg.sum()), "count")
    Q.put(f"{root}.changed.n_scenes", int(len(set(sc_items[chg].tolist()))), "count")
    Q.put(f"{root}.changed.ids", sorted(f"{s}/g{int(g)}" for s, g in zip(it["scene"][chg], it["gid"][chg])), "list")
    if family_clusters:
        fam = it["family"].astype(str).to_numpy(object)       # planner, item 4: the family of each scored item is the cluster label; clusters = families with a scored item
        for name in ("D2", "D3"):
            x, y = D_ARMS[name]
            S[("S3", name)] = boot_paired(err[x], err[y], fam, B)
            Q.contrast(f"{root}.S3.{name}", S[("S3", name)])
    big = vg >= VOL_BIG_ML
    for x in FLAG_ARMS:
        S[("F1", x)] = boot_paired(err[x], err["R0"], sc_items, B)
        S[("F3", x)] = boot_paired(err[x], err["R0"], sc_items, B, mask=big)
        S[("F4", x)] = boot_paired(pe[x], pe["R0"], pls, B)
        for f in ("F1", "F3", "F4"):
            r = S[(f, x)]
            Q.contrast(f"{root}.{f}.{x}", r)
            Q.put(f"{root}.{f}.{x}.status", flag_status(r["lo"]), "label")
    for x in FLAG_ARMS:      # S15: mean error (both), 90th percentile, share within 10 and 20 %: the arm minus R0 (the per-arm values are the abs rows)
        ex, e0 = err[x], err["R0"]
        for kx, val in (("mean_ape", ex.mean() - e0.mean()), ("mean_ape_cap100", np.minimum(ex, 100).mean() - np.minimum(e0, 100).mean()),
                        ("p90", np.percentile(ex, 90) - np.percentile(e0, 90)), ("le10", (ex <= 10).mean() - (e0 <= 10).mean()), ("le20", (ex <= 20).mean() - (e0 <= 20).mean())):
            Q.put(f"{root}.S15.{x}.d_{kx}", float(val), "share" if kx.startswith("le") else "point")
    f5 = flag5(err["T2C1"][chg], err["C1"][chg])
    S["flag5"] = f5
    Q.put(f"{root}.flag5.T2C1.n_changed", f5["n"], "count")
    Q.put(f"{root}.flag5.T2C1.n_worse", f5["n_worse"], "count")
    Q.put(f"{root}.flag5.T2C1.share_worse", f5["share_worse"], "share")
    Q.put(f"{root}.flag5.T2C1.applies", f5["applies"], "bool")
    Q.put(f"{root}.flag5.T2C1.raised", f5["raised"], "bool")
    return S


def put_root_basics(Q, root, R):
    s1, it = R["s1"], R["items"]
    Q.put(f"{root}.n.plates", s1["n_plates"], "count")
    Q.put(f"{root}.n.scored_items", len(it), "count")
    Q.put(f"{root}.n.found_items", int(it["found"].sum()), "count")
    Q.put(f"{root}.n.crash_plates", int(R["plates"]["crash"].sum()), "count")
    Q.put(f"{root}.n.kept_items", s1["n_kept"], "count")
    Q.put(f"{root}.n.kept_non_row_items", s1["n_kept_non_row"], "count")
    Q.put(f"{root}.n.replay_rows", s1["n_replay_rows"], "count")
    Q.put(f"{root}.n.name_mismatch_items", s1["name_mismatch_items"], "count")
    kinds = {"failed_plates": "count", "failed_plate_ids": "list", "fallback_items": "count", "fallback_item_ids": "list", "fallback_reasons": "dict", "a1_rows": "count",
             "cv_fallback_rows": "count", "cv_equals_plane_rows": "count", "median_r0_recomputed": "point", "median_r0_published": "point", "median_r0_absdiff": "point",
             "verdict": "label", "words": "text", "limit_pass": "count", "limit_proceed": "count", "names_outside_table": "list", "replay_record_verifies": "bool"}
    for kx, kind in kinds.items():
        Q.put(f"{root}.s1.{kx}", s1[kx], kind)


def put_chain_abs(Q, root, items_all, scenes_all, B):
    """3.6 for the chain arms of a root from the first scorer's rows (the published `ape`, `signed`, `found`, `tot_v_ape`)."""
    for arm in sorted(items_all["arm"].unique()):
        ia = items_all[items_all["arm"] == arm].copy()
        ia["gid"] = ia["gid"].astype(int)
        ia = ia.sort_values(["scene", "gid"])
        sa = scenes_all[(scenes_all["arm"] == arm) & scenes_all["scene"].isin(set(ia["scene"]))].sort_values("scene")
        o = abs_estimates(ia["ape"], ia["signed"], ia["found"].to_numpy(int) == 1, ia["scene"].astype(str), sa["tot_v_ape"], sa["scene"].astype(str), B)
        put_abs(Q, f"{root}.abs.{arm}", o)



def put_chain_other(Q, root, items_all, scenes_all, B):
    """3.6 for the chain arms, 'everything the first test listed' (names, calories, extras, crashes, run time), from the published rows.  The definitions are fixed by the first test's own
    summary.json (the development anchors: 15 numbers for each of its 9 arms): RNRI exact and price = the mean of `exact`, `price` over the scored items (missed 0), with a scene-clustered
    interval of the mean; name accuracy among found = the same over the found items; the median signed error of ALL items; the median per-plate calorie error and signed error over the
    scenes of the calorie population (`kcal_pop`), each scene a cluster; the means per scene of `extras`, `missed_share`, `extra_vol_share`; the median `runtime_s`; the count of crashed scenes.
    Scenes: those that hold at least one scored item.  Columns that a root's rows do not have are skipped."""
    for arm in sorted(items_all["arm"].unique()):
        ia = items_all[items_all["arm"] == arm].copy()
        ia["scene"] = ia["scene"].astype(str)
        sa = scenes_all[(scenes_all["arm"] == arm) & scenes_all["scene"].astype(str).isin(set(ia["scene"]))].copy()
        sa["scene"] = sa["scene"].astype(str)
        p = f"{root}.chain.{arm}"
        sc = ia["scene"].to_numpy(object)
        found = ia["found"].to_numpy(int) == 1
        for col in ("exact", "price"):
            if col in ia.columns:
                Q.interval(f"{p}.rnri_{col}", boot_single(ia[col].astype(float).fillna(0.0).to_numpy(float), sc, B, stat="mean"))
                x = ia.loc[found, col].astype(float)
                ok = x.notna().to_numpy()
                Q.interval(f"{p}.name_acc_found_{col}", boot_single(x.to_numpy(float)[ok], sc[found][ok], B, stat="mean"))
        if "signed" in ia.columns:
            Q.interval(f"{p}.median_signed_all", boot_single(ia["signed"].to_numpy(float), sc, B))
        if "kcal_pop" in sa.columns:
            kp = as_bool(sa["kcal_pop"])
            for col, nm in (("tot_k_ape", "per_plate_kcal_ape"), ("tot_k_sgn", "per_plate_kcal_signed")):
                if col in sa.columns:
                    Q.interval(f"{p}.{nm}", boot_single(sa.loc[kp, col].to_numpy(float), sa.loc[kp, "scene"].to_numpy(object), B))
        for col, nm, fn in (("extras", "extras_per_scene", np.mean), ("missed_share", "missed_share_scene_mean", np.mean), ("extra_vol_share", "extra_volume_share_mean", np.mean),
                            ("runtime_s", "runtime_s_median", np.median)):
            if col in sa.columns:
                Q.put(f"{p}.{nm}", float(fn(sa[col].astype(float).to_numpy(float))), "point")
        if "status" in sa.columns:
            Q.put(f"{p}.crashed_scenes", int((~sa["status"].astype(str).isin(OK_STATUS)).sum()), "count")


# ------------------------------------------------------------------------------------------------------------------------------------ consensus (2.2 Three captures)
def cons_volume(v):
    """2.2: the consensus volume of an item is the MEDIAN over the captures of its volume, a missed item counting 0 (v: captures x items; the median of two is their mean)."""
    return np.median(np.asarray(v, float), axis=0)


def cons_found(found):
    """2.2: a consensus item is found if the item is found in at least two of the three captures (found: captures x items)."""
    return np.asarray(found, bool).sum(axis=0) >= 2


def cons_total(t):
    """2.2: the consensus of a plate total is the median of the three plate totals (t: captures x plates)."""
    return np.median(np.asarray(t, float), axis=0)


def spread_sd(v):
    """S12, the spread of the volume across the captures per item: the standard deviation (ddof = 1; reproduces the development column V_sd_pct = 100 sd / V_g)."""
    return np.std(np.asarray(v, float), axis=0, ddof=1)


def cons_pair_volume(vi, vj):
    """5, S12: the consensus volume of two captures is the mean of the two volumes of the item, a missed item counting 0 (an item found in one capture has half its volume there)."""
    return (np.asarray(vi, float) + np.asarray(vj, float)) / 2.0


def cons_pair_found(fi, fj):
    """5, S12: the item counts as found only if found in both captures."""
    return np.asarray(fi, bool) & np.asarray(fj, bool)


def cons_pair_total(ti, tj):
    """5, S12: the consensus of a plate total is the mean of the two totals."""
    return (np.asarray(ti, float) + np.asarray(tj, float)) / 2.0


def pair_consensus(ci, cp, arm, i, j):
    """5, S12: the consensus of the captures i and j (0-based; the pairs are CONS_PAIRS) under `arm`, from the tables of `consensus_items`: per item the volume, the found flag and the strict
    error (100 for an item that is not found in both); per plate the consensus total and its error."""
    vol = cons_pair_volume(ci[f"vol_{arm}_{i + 1}"], ci[f"vol_{arm}_{j + 1}"])
    fnd = cons_pair_found(ci[f"found_{i + 1}"], ci[f"found_{j + 1}"])
    tot = cons_pair_total(cp[f"tot_vol_{arm}_{i + 1}"], cp[f"tot_vol_{arm}_{j + 1}"])
    return {"vol": vol, "found": fnd, "err": item_error(vol, ci["V_g"].to_numpy(float), fnd), "tot_vol": tot, "tot_err": 100.0 * np.abs(tot / cp["vg_total"].to_numpy(float) - 1.0)}


def consensus_items(Rs, arms=ARMS):
    """Join the three captures' scored items by (scene, gid) and their plates by scene.  Returns (items, plates, unjoined): per item the volume of each capture under each arm
    (`vol_<arm>_<c>`, 0 where missed), the consensus volume `vol_<arm>` and error `err_<arm>`, capture 1's own error `err1_<arm>`; per plate the consensus total and error."""
    its = [R["items"].set_index(["scene", "gid"]) for R in Rs]
    idx = its[0].index
    for t in its[1:]:
        idx = idx.intersection(t.index)
    idx = idx.sort_values()
    unjoined = [int(len(t) - len(idx)) for t in its]
    its = [t.loc[idx] for t in its]
    fnd = np.stack([t["found"].to_numpy(bool) for t in its])
    vg = its[0]["V_g"].to_numpy(float)
    ci = pd.DataFrame({"scene": idx.get_level_values(0).astype(str), "gid": idx.get_level_values(1).astype(int), "family": its[0]["family"].astype(str).to_numpy(), "V_g": vg,
                       "found_cons": cons_found(fnd), "found_all": fnd.all(axis=0)})
    for c in range(3):
        ci[f"found_{c + 1}"] = fnd[c]
    for a in arms:
        v = np.stack([np.where(fnd[c], its[c]["vol_" + a].to_numpy(float), 0.0) for c in range(3)])
        for c in range(3):
            ci[f"vol_{a}_{c + 1}"] = v[c]
        ci["vol_" + a] = cons_volume(v)
        ci["err_" + a] = item_error(ci["vol_" + a].to_numpy(float), vg, ci["found_cons"].to_numpy(bool))
        ci["err1_" + a] = its[0]["err_" + a].to_numpy(float)
    pls = [R["plates"].set_index("scene") for R in Rs]
    sc = pls[0].index
    for p in pls[1:]:
        sc = sc.intersection(p.index)
    sc = sc.sort_values()
    unj_p = [int(len(p) - len(sc)) for p in pls]
    pls = [p.loc[sc] for p in pls]
    cp = pd.DataFrame({"scene": sc.astype(str), "vg_total": pls[0]["vg_total"].to_numpy(float)})
    for a in arms:
        for c in range(3):
            cp[f"tot_vol_{a}_{c + 1}"] = pls[c]["tot_vol_" + a].to_numpy(float)
        cp["tot_vol_" + a] = cons_total(np.stack([p["tot_vol_" + a].to_numpy(float) for p in pls]))
        cp["tot_err_" + a] = 100.0 * np.abs(cp["tot_vol_" + a].to_numpy(float) / cp["vg_total"].to_numpy(float) - 1.0)
        cp["tot_err1_" + a] = pls[0]["tot_err_" + a].to_numpy(float)
    return ci, cp, {"items": unjoined, "plates": unj_p}


def s16_rows(Q, prefix, pairs, seeds, B):
    """S16: the registered intervals at further seeds: for each contrast the interval at default_rng(seed) for every seed; the count of intervals that exclude 0 and the range of the ends."""
    for name, (a, b, lab, mask) in pairs.items():
        lo, hi = [], []
        for sd in seeds:
            r = boot_paired(a, b, lab, B, mask=mask, seed=sd)
            lo.append(r["lo"])
            hi.append(r["hi"])
        lo, hi = np.array(lo), np.array(hi)
        Q.put(f"{prefix}.S16.{name}.n_seeds", len(lo), "count")
        Q.put(f"{prefix}.S16.{name}.n_exclude_0", int(((lo > 0) | (hi < 0)).sum()), "count")
        for kx, arr in (("lo_min", lo.min()), ("lo_max", lo.max()), ("hi_min", hi.min()), ("hi_max", hi.max())):
            Q.put(f"{prefix}.S16.{name}.{kx}", float(arr), "interval_end")


def consensus_statistics(Q, Rs, B, arms_ok=True, seeds=()):
    """D6, D6t, D9, S3 (D6, D9), S12, S12b and the absolute estimates of the consensus arms (3.6) over the three captures `Rs` = [main, rep2, rep3] (built roots).  When a root is NOT
    TESTED at stage 1 (arms_ok False) only R0, which is the published volume, is evaluated (D9, D6t of R0)."""
    arms = ARMS if arms_ok else ("R0",)
    ci, cp, unj = consensus_items(Rs, arms)
    sc, fam, plsc = ci["scene"].to_numpy(object), ci["family"].to_numpy(object), cp["scene"].to_numpy(object)
    vg, fc, fa = ci["V_g"].to_numpy(float), ci["found_cons"].to_numpy(bool), ci["found_all"].to_numpy(bool)
    Q.put("test.cons.n.items", len(ci), "count")
    Q.put("test.cons.n.scenes", len(set(sc.tolist())), "count")
    Q.put("test.cons.n.plates", len(cp), "count")
    Q.put("test.cons.n.found_consensus", int(fc.sum()), "count")
    Q.put("test.cons.n.found_all", int(fa.sum()), "count")
    Q.put("test.cons.n.unjoined_items", unj["items"], "list")
    Q.put("test.cons.n.unjoined_plates", unj["plates"], "list")
    S = {"arms_ok": arms_ok, "D6t": {}, "S3": {}}

    def con(prefix, x, y, lab):
        r = boot_paired(x, y, lab, B)
        Q.contrast(prefix, r)
        return r

    for a in arms:
        o = abs_estimates(ci["err_" + a], np.where(fc, signed_error(ci["vol_" + a], vg), np.nan), fc, sc, cp["tot_err_" + a], plsc, B)
        put_abs(Q, f"test.cons.abs.{a}", o)
    S["D9"] = con("test.cons.D9", ci["err_R0"], ci["err1_R0"], sc)
    S["D6t"]["R0"] = con("test.cons.D6t.R0", cp["tot_err_R0"], cp["tot_err1_R0"], plsc)
    S["S3"]["D9"] = con("test.cons.S3.D9", ci["err_R0"], ci["err1_R0"], fam)
    con("test.cons.S12b.D9", ci["err_R0"].to_numpy(float)[fa], ci["err1_R0"].to_numpy(float)[fa], sc[fa])
    if arms_ok:
        S["D6"] = con("test.cons.D6", ci["err_T2C1"], ci["err1_T2C1"], sc)
        S["D6t"]["T2C1"] = con("test.cons.D6t.T2C1", cp["tot_err_T2C1"], cp["tot_err1_T2C1"], plsc)
        S["S3"]["D6"] = con("test.cons.S3.D6", ci["err_T2C1"], ci["err1_T2C1"], fam)
        con("test.cons.S12b.D6", ci["err_T2C1"].to_numpy(float)[fa], ci["err1_T2C1"].to_numpy(float)[fa], sc[fa])
    fnd = [ci[f"found_{c}"].to_numpy(bool) for c in (1, 2, 3)]
    for a in arms:
        v = np.stack([ci[f"vol_{a}_{c}"].to_numpy(float) for c in (1, 2, 3)])
        e = [item_error(v[c], vg, fnd[c]) for c in range(3)]
        sgn = [signed_error(v[c], vg) for c in range(3)]
        for c in range(3):
            Q.interval(f"test.cons.S12.{a}.cap{c + 1}.median_ape", boot_single(e[c], sc, B))
        con(f"test.cons.S12.{a}.c123", ci["err_" + a], ci["err1_" + a], sc)
        for i, j in CONS_PAIRS:                   # the consensus of two captures (5, S12): the mean of the two volumes, found only if found in both, the plate total the mean of the two totals
            pc = pair_consensus(ci, cp, a, i, j)
            pre = f"test.cons.S12.{a}.c{i + 1}{j + 1}"
            con(pre, pc["err"], e[0], sc)
            Q.put(f"{pre}.n_found", int(pc["found"].sum()), "count")
            con(f"{pre}.plate", pc["tot_err"], cp["tot_err1_" + a], plsc)
        sd = spread_sd(v)
        sdp = 100.0 * sd / vg
        rng_p = 100.0 * (v.max(axis=0) - v.min(axis=0)) / vg
        for kx, val in (("sd_pct_median", np.median(sdp)), ("sd_pct_rms", math.sqrt(float(np.mean(sdp ** 2)))), ("sd_pct_mean", float(np.mean(sdp))),
                        ("range_pct_median", np.median(rng_p)), ("sd_ml_median", np.median(sd)), ("sd_ml_rms", math.sqrt(float(np.mean(sd ** 2))))):
            Q.put(f"test.cons.S12.{a}.spread.{kx}", float(val), "point")
        for i, j in ((0, 1), (0, 2), (1, 2)):
            r_p = np.corrcoef(sgn[i], sgn[j])[0, 1]
            r_s = np.corrcoef(pd.Series(sgn[i]).rank().to_numpy(), pd.Series(sgn[j]).rank().to_numpy())[0, 1]
            Q.put(f"test.cons.S12.{a}.corr.c{i + 1}{j + 1}.pearson", float(r_p), "point")
            Q.put(f"test.cons.S12.{a}.corr.c{i + 1}{j + 1}.spearman", float(r_s), "point")
    if seeds:
        pairs = {"D9": (ci["err_R0"].to_numpy(float), ci["err1_R0"].to_numpy(float), sc, None)}
        if arms_ok:
            pairs["D6"] = (ci["err_T2C1"].to_numpy(float), ci["err1_T2C1"].to_numpy(float), sc, None)
        s16_rows(Q, "test.cons", pairs, list(seeds), B)
    return S


# ------------------------------------------------------------------------------------------------------------------------------------ replication rows R1 to R5 (4.1, 7.2)
def se_from_interval(lo, hi):
    """7.2: SE = half-width / 1.96 of a scene bootstrap interval."""
    return (hi - lo) / 2.0 / Z95


def se_diff(se1, se2):
    """7.2: SE_diff = sqrt(SE1^2 + SE2^2)."""
    return math.sqrt(se1 ** 2 + se2 ** 2)


def replication_verdict(label2, label1, est2, est1):
    """7.2: the difference (this test minus the first test) with the 95 % interval d +- 1.96 SE_diff; REPLICATED iff the labels are the same and the interval includes 0; NOT REPLICATED iff the
    labels differ and the interval excludes 0; otherwise 'LABELS DIFFER, ESTIMATES CONSISTENT' or 'SAME LABEL, ESTIMATES DIFFER'.  est = (point, lo, hi); 'includes 0' = lo <= 0 <= hi (READING R19)."""
    d = est2[0] - est1[0]
    se = se_diff(se_from_interval(est1[1], est1[2]), se_from_interval(est2[1], est2[2]))
    lo, hi = d - Z95 * se, d + Z95 * se
    same = label2 == label1
    includes0 = lo <= 0.0 <= hi
    if same and includes0:
        v = "REPLICATED"
    elif not same and not includes0:
        v = "NOT REPLICATED"
    elif not same:
        v = "LABELS DIFFER, ESTIMATES CONSISTENT"
    else:
        v = "SAME LABEL, ESTIMATES DIFFER"
    return {"same": "SAME LABEL" if same else "DIFFERENT LABEL", "diff": d, "lo": lo, "hi": hi, "se_diff": se, "verdict": v}


def label_ha_pos(point, p_adj):
    """The first test's 7.2 for H3a and H4, where a POSITIVE estimate is better: SUPPORTED if the adjusted p < 0.05 and the point estimate > 0; REVERSED if p < 0.05 with the opposite sign."""
    if p_adj < ALPHA and point > 0:
        return "SUPPORTED"
    if p_adj < ALPHA and point < 0:
        return "REVERSED"
    return "NOT SHOWN"


def label_r4(label, exact_point, exact_hi):
    """The first test's 7.2: H4 is judged on price; if the exact level shows the opposite sign with an interval excluding 0 the label is SUPPORTED WITH CAVEAT (exact reverses)."""
    if label == "SUPPORTED" and exact_point < 0 and exact_hi < 0:
        return "SUPPORTED WITH CAVEAT (exact reverses)"
    return label


def _arm_rows(items_all, arm):
    a = items_all[items_all["arm"] == arm].copy()
    a["gid"] = a["gid"].astype(int)
    a["scene"] = a["scene"].astype(str)
    return a.sort_values(["scene", "gid"]).reset_index(drop=True)


def _paired_arms(items_all, x, y, col, B, stat):
    ax, ay = _arm_rows(items_all, x), _arm_rows(items_all, y)
    if len(ax) != len(ay) or not (ax["scene"].to_numpy() == ay["scene"].to_numpy()).all() or not (ax["gid"].to_numpy() == ay["gid"].to_numpy()).all():
        raise ValueError(f"arms {x} and {y} do not hold the same scored items")
    fx, fy = ax[col].astype(float), ay[col].astype(float)
    if col in ("price", "exact"):
        fx, fy = fx.fillna(0.0), fy.fillna(0.0)
    return boot_paired(fx.to_numpy(float), fy.to_numpy(float), ax["scene"].to_numpy(object), B, stat=stat)


def _kcal_contrast(scenes_all, x, y, B):
    sx, sy = scenes_all[scenes_all["arm"] == x].copy(), scenes_all[scenes_all["arm"] == y].copy()
    sx["scene"], sy["scene"] = sx["scene"].astype(str), sy["scene"].astype(str)
    m = sx.merge(sy, on="scene", suffixes=("_x", "_y"))
    m = m[as_bool(m["kcal_pop_x"]) & as_bool(m["kcal_pop_y"])].sort_values("scene")
    return boot_paired(m["tot_k_ape_x"].to_numpy(float), m["tot_k_ape_y"].to_numpy(float), m["scene"].to_numpy(object), B)


def replication_contrasts(items_all, scenes_all, B):
    """The first test's hypotheses (docs/CONFIRM_PREREG.md 4.1) on the chain arms' published rows of a root: R1 = median ape(FROZEN1) - median ape(BASE); R2 = median ape(GTM_T2) -
    median ape(GTM_T0); R3 = RNRI-price(SEG) - RNRI-price(BASE) (mean of `price` over the scored items, missed 0); R4 = RNRI-price(FROZEN1) - RNRI-price(NAM8) (R4x: the same on `exact`);
    R5 = median per-plate kcal ape(FROZEN1) - median(BASE) on the scenes of the kcal population in both arms."""
    return {"R1": _paired_arms(items_all, "FROZEN1", "BASE", "ape", B, "median"), "R2": _paired_arms(items_all, "GTM_T2", "GTM_T0", "ape", B, "median"),
            "R3": _paired_arms(items_all, "SEG", "BASE", "price", B, "mean"), "R4": _paired_arms(items_all, "FROZEN1", "NAM8", "price", B, "mean"),
            "R4x": _paired_arms(items_all, "FROZEN1", "NAM8", "exact", B, "mean"), "R5": _kcal_contrast(scenes_all, "FROZEN1", "BASE", B)}


def load_first_test(path):
    """The first test's estimates and intervals, read as data from its summary.json (`hypotheses`): R1 to R5 = H1, H2, H3a, H4, H5."""
    h = json.loads(Path(path).read_text())["hypotheses"]
    return {r: {k: h[v][k] for k in ("label", "point", "lo", "hi")} for r, v in FIRST_KEYS.items()}


def replication_rows(Q, contr, first):
    """R1 (unadjusted) and R2 to R5 (Holm among themselves, four p-values) with the first test's label rules and the words of 7.2."""
    ps = [(r, contr[r]["p"] if math.isfinite(contr[r]["p"]) else 1.0) for r in ("R2", "R3", "R4", "R5")]
    adj = holm_adjust(ps)
    lab = {"R1": label_h1(contr["R1"]["lo"], contr["R1"]["hi"]), "R2": label_ha(contr["R2"]["point"], adj["R2"][0]), "R3": label_ha_pos(contr["R3"]["point"], adj["R3"][0]),
           "R4": label_r4(label_ha_pos(contr["R4"]["point"], adj["R4"][0]), contr["R4x"]["point"], contr["R4x"]["hi"]), "R5": label_ha(contr["R5"]["point"], adj["R5"][0])}
    for r in ("R1", "R2", "R3", "R4", "R5"):
        c = contr[r]
        Q.contrast(f"test.{r}", c)
        Q.put(f"test.{r}.label", lab[r], "label")
        if r != "R1":
            Q.put(f"test.{r}.p_adj", adj[r][0], "p")
            Q.put(f"test.{r}.holm_rank", adj[r][1], "count")
            Q.put(f"test.{r}.holm_threshold", adj[r][2], "point")
        if r == "R4":
            for kx in ("point", "lo", "hi"):
                Q.put(f"test.R4.exact_{kx}", contr["R4x"][kx], "point" if kx == "point" else "interval_end")
        if first is not None and r in first:
            f = first[r]
            v = replication_verdict(lab[r], f["label"], (c["point"], c["lo"], c["hi"]), (f["point"], f["lo"], f["hi"]))
            Q.put(f"test.{r}.first_label", f["label"], "label")
            for kx in ("point", "lo", "hi"):
                Q.put(f"test.{r}.first_{kx}", f[kx], "point" if kx == "point" else "interval_end")
            Q.put(f"test.{r}.same_label", v["same"], "label")
            Q.put(f"test.{r}.diff", v["diff"], "point")
            Q.put(f"test.{r}.diff_lo", v["lo"], "interval_end")
            Q.put(f"test.{r}.diff_hi", v["hi"], "interval_end")
            Q.put(f"test.{r}.verdict", v["verdict"], "label")
    return lab


# ------------------------------------------------------------------------------------------------------------------------------------ sensitivity rows (5)
def in_band(vg, lo, hi):
    """S5: a band of the true volume, lower end included (below 10 mL, 10 to 20, 20 to 80, 80 and above)."""
    vg = np.asarray(vg, float)
    return (vg >= lo) & (vg < hi)


def s13_keep(plates):
    """S13: the plates on which the fallback of 2.2 was not used."""
    return set(plates.loc[~plates["failed"].to_numpy(bool), "scene"])


def stratum_d(Q, prefix, it, mask, B):
    """D1 to D3 on the rows of a stratum, the scenes of the stratum as clusters (the first scorer's own routines on the rows of the stratum, as the first test's strata rows)."""
    sub = it[np.asarray(mask, bool)]
    for nm in ("D1", "D2", "D3"):
        x, y = D_ARMS[nm]
        Q.contrast(f"{prefix}.{nm}", boot_paired(sub["err_" + x].to_numpy(float), sub["err_" + y].to_numpy(float), sub["scene"].to_numpy(object), B))


def sensitivity_rows(Q, root, R, B, hold_families=None):
    """S4 (only with `hold_families`), S5, S6, S7, S8, S13 and S19 of one root from the joined rows."""
    it, pl = R["items"], R["plates"]
    sc, vg = it["scene"].to_numpy(object), it["V_g"].to_numpy(float)
    for nm, lo, hi in BANDS:
        stratum_d(Q, f"{root}.S5.{nm}", it, in_band(vg, lo, hi), B)
    for col, lab in (("family_fresh", ("fresh", "seen")), ("mesh_in_old_pool", ("old_pool", "other")), ("convex", ("convex", "concave"))):
        if col in it.columns:
            v = as_bool(it[col])
            stratum_d(Q, f"{root}.S6.{col}.{lab[0]}", it, v, B)
            stratum_d(Q, f"{root}.S6.{col}.{lab[1]}", it, ~v, B)
    if "recipe" in it.columns:
        rec = it["recipe"].astype(str).to_numpy(object)
        for r in sorted(set(rec.tolist())):
            stratum_d(Q, f"{root}.S6.recipe.{r}", it, rec == r, B)
    if "convexity" in it.columns and "convex" in it.columns:
        Q.put(f"{root}.S6.convex.cut_mismatch_items", int(((it["convexity"].to_numpy(float) >= CONVEX_CUT) != as_bool(it["convex"])).sum()), "count")
    gate = it["gate"].to_numpy(object)
    for g in ("carve", "plane"):
        stratum_d(Q, f"{root}.S7.{g}", it, gate == g, B)
    no_path = ~np.isin(gate, ["carve", "plane"])
    Q.put(f"{root}.S7.no_stratum", int(no_path.sum()), "count")                                    # items of plates in no stratum: no replay row, or rows that disagree about the path
    Q.put(f"{root}.S7.no_stratum_plates", int(len(set(it.loc[no_path, "scene"].astype(str)))), "count")      # the plates concerned
    Q.put(f"{root}.S7.n_plates_gate_conflict", int(len(R.get("gate_conflicts", []))), "count")
    wm = it["scene"].isin(set(it.loc[~it["found"].to_numpy(bool), "scene"])).to_numpy()
    stratum_d(Q, f"{root}.S8.plates_with_missed", it, wm, B)
    stratum_d(Q, f"{root}.S8.plates_without_missed", it, ~wm, B)
    ka = R["kept_arms"]
    ka = ka[ka["scene"].isin(set(pl.loc[~pl["crash"].to_numpy(bool), "scene"]))]
    if len(ka):
        g = ka.groupby("scene")
        Q.put(f"{root}.S8.extras_per_plate", float(g["nonrow"].sum().mean()), "point")
        for a in ARMS:
            tot = g["vol_" + a].sum()
            ext = ka[ka["nonrow"].to_numpy(bool)].groupby("scene")["vol_" + a].sum().reindex(tot.index).fillna(0.0)
            share = (ext / tot.where(tot != 0)).dropna()
            Q.put(f"{root}.S8.extra_volume_share.{a}", float(share.mean()) if len(share) else float("nan"), "share")
    if hold_families is not None:
        hf = it["family"].astype(str).isin(set(hold_families)).to_numpy()
        stratum_d(Q, f"{root}.S4.hold", it, hf, B)
        stratum_d(Q, f"{root}.S4.other", it, ~hf, B)
    keep = s13_keep(pl)
    q13 = f"{root}.S13"
    Q.put(f"{q13}.n_plates_removed", int(len(pl) - len(keep)), "count")
    i2, p2 = it[it["scene"].isin(keep)], pl[pl["scene"].isin(keep)]
    e2, sc2 = {a: i2["err_" + a].to_numpy(float) for a in ARMS}, i2["scene"].to_numpy(object)
    for nm in ("D1", "D2", "D3", "D7"):
        x, y = D_ARMS[nm]
        r = boot_paired(e2[x], e2[y], sc2, B)
        Q.contrast(f"{q13}.{nm}", r)
        if nm == "D1":
            Q.put(f"{q13}.H1.label", label_h1(r["lo"], r["hi"]) if math.isfinite(r["lo"]) else "NOT EVALUATED", "label")
    Q.contrast(f"{q13}.D4", boot_paired(e2["T2C1"], e2["C1"], sc2, B, mask=i2["changed"].to_numpy(bool)))
    Q.contrast(f"{q13}.D5", boot_paired(p2["tot_err_T2C1"].to_numpy(float), p2["tot_err_R0"].to_numpy(float), p2["scene"].to_numpy(object), B))
    for x in ("CV", "T2C2", "T2R0"):
        Q.contrast(f"{root}.S19.{x}", boot_paired(it["err_" + x].to_numpy(float), it["err_R0"].to_numpy(float), sc, B))
    if "true_name" in it.columns:
        chg = it["changed"].to_numpy(bool)
        tn = it["true_name"].astype(str).str.strip().str.lower()
        chips = tn.str.contains(CHIP_PATTERN, regex=True).to_numpy()
        Q.put(f"{root}.S19.changed.n_chips", int((chg & chips).sum()), "count")
        Q.put(f"{root}.S19.changed.n_not_chips", int((chg & ~chips).sum()), "count")
        Q.put(f"{root}.S19.changed.true_names", {str(k): int(v) for k, v in tn[chg].value_counts().items()}, "dict")


def s9_check(Q, chain, B):
    """S9: BASE on the 20 scenes of root s9 against BASE on the 200 of root main (s9 minus main), one generator, per replicate first main's draw ... see boot_unpaired (READING R21:
    the text names the draw order of the 200 first, the sign is 's9 against main')."""
    a, b = _arm_rows(chain["s9"][0], "BASE"), _arm_rows(chain["main"][0], "BASE")
    r = boot_unpaired(b["ape"].to_numpy(float), b["scene"].to_numpy(object), a["ape"].to_numpy(float), a["scene"].to_numpy(object), B)
    # boot_unpaired draws its FIRST sample's scenes first: main (the 200) is passed first, s9 second; the difference is then main - s9, so its sign is flipped to s9 - main
    Q.put("test.S9.n_main", r["n_a"], "count")
    Q.put("test.S9.n_s9", r["n_b"], "count")
    Q.put("test.S9.scenes_main", r["scenes_a"], "count")
    Q.put("test.S9.scenes_s9", r["scenes_b"], "count")
    Q.put("test.S9.point", -r["point"], "point")
    Q.put("test.S9.lo", -r["hi"], "interval_end")
    Q.put("test.S9.hi", -r["lo"], "interval_end")
    Q.put("test.S9.p", r["p"], "p")


def s14_rows(Q, chain, B):
    """S14: the run-to-run floor: BASE on the identical stock scans in the roots main, rep2, rep3, pairwise (second minus first), paired by (scene, gid)."""
    for x, y in (("main", "rep2"), ("main", "rep3"), ("rep2", "rep3")):
        a, b = _arm_rows(chain[x][0], "BASE"), _arm_rows(chain[y][0], "BASE")
        m = a.merge(b, on=["scene", "gid"], suffixes=("_a", "_b"))
        p = f"test.S14.{x}_{y}"
        Q.contrast(p, boot_paired(m["ape_b"].to_numpy(float), m["ape_a"].to_numpy(float), m["scene"].to_numpy(object), B))
        va, vb = m["V_hat_a"].to_numpy(float), m["V_hat_b"].to_numpy(float)
        den = np.maximum(np.abs(va), np.abs(vb))
        Q.put(f"{p}.n_volume_differs", int((va != vb).sum()), "count")
        Q.put(f"{p}.max_rel_volume_diff", float(np.max(np.where(den > 0, np.abs(va - vb) / np.where(den > 0, den, 1.0), 0.0))) if len(m) else float("nan"), "point")
        Q.put(f"{p}.n_unjoined", int(len(a) + len(b) - 2 * len(m)), "count")


# ------------------------------------------------------------------------------------------------------------------------------------ decision (4, 7)
def flag_codes():
    """7.3, 7.4: the flags as the ship table names them, as (flag, arm key) pairs in this order: F1 to F5 of T2(C1), F1 to F4 of C1, F1 to F4 of C2."""
    return [(f, x) for x in FLAG_ARMS for f in (("F1", "F2", "F3", "F4", "F5") if x == "T2C1" else ("F1", "F2", "F3", "F4"))]


def flag_roots(f):
    """The root a flag reads (7.3): F2 reads `v3b_nom`, the others `main`."""
    return ["v3b_nom"] if f == "F2" else ["main"]


def decide_not_tested(Q, roots_s1, cons=None):
    """Root `main` is NOT TESTED (stage 1; 8.4, 7.4 fourth row): H1, H1-F, HA1 to HA5 and EVERY flag are NOT TESTED: each flag has the status `not evaluated` (counts as raised), F2 too although it reads
    root `v3b_nom` (the arm scorer does not score `main`); the ship decision is `not decided`, blocked by the one entry H1 / NOT TESTED; no label carries the words of 3.7 (nothing is computed from an arm).
    R6 and the capture rule (which then reads R6 and D6t of R0) still are decided."""
    for root, s1 in roots_s1.items():
        Q.put(f"test.words.{root}", s1["words"], "text")
    for h in ("H1", "H1F") + HA_NAMES:
        Q.put(f"test.{h}.label", NOT_TESTED, "label")
        Q.put(f"test.{h}.words", "", "text")
    for f, x in flag_codes():
        Q.put(f"test.{f}.{x}.status", NOT_EVALUATED, "label")
        Q.put(f"test.{f}.{x}.words", "", "text")
    ship = ship_decision(NOT_TESTED, {}, NOT_TESTED, NOT_TESTED, NOT_TESTED, float("nan"), float("nan"))
    for kx, kind in (("decision", "label"), ("route", "label"), ("blocked_by", "list"), ("admitted_C1", "bool"), ("admitted_C2", "bool")):
        Q.put(f"test.ship.{kx}", ship[kx], kind)
    Q.put("test.ship.words", "", "text")
    if cons is not None:
        r6 = label_r6(cons["D9"]["hi"])
        Q.put("test.R6.label", r6, "label")
        Q.put("test.capture.recommended", capture_recommendation(NOT_DECIDED, NOT_TESTED, r6, None, cons["D6t"]["R0"]["lo"]), "bool")
        Q.put("test.capture.words", words_of(roots_s1, list(CONS_ROOTS)), "text")
        Q.put("test.D6t.words", words_of(roots_s1, list(CONS_ROOTS)), "text")
    else:
        Q.put("test.R6.label", NOT_TESTED, "label")
        Q.put("test.capture.recommended", False, "bool")     # 7.4: no evidence on three captures: not recommended


def decide(Q, roots_stats, roots_s1, B_family, fam_inputs, cons=None, pre="test."):
    """H1, H1-F, HA1 to HA5 with Holm, the flags, the ship decision and the capture recommendation (4, 7) from the statistics of root `main` (v3b_nom for F2; `cons` for HA5, R6, D6t).  `pre` is "test."
    for the registered analysis and "test.S13." for S13 (the same decision on the plates without the fallback; it carries no words and decides nothing).  Every label, flag and the ship decision that reads
    a root that PROCEEDS with the fallback carries its words (`<name>.words`, 3.7: each such root named with its own k); R6 never does."""
    S = roots_stats["main"]
    reg = pre == "test."

    def put_words(name, roots, tested=True):
        if reg:
            Q.put(f"{pre}{name}.words", words_of(roots_s1, roots) if tested else "", "text")
    d1 = S["D1"]
    h1 = label_h1(d1["lo"], d1["hi"])
    Q.interval(f"{pre}H1", d1)
    Q.put(f"{pre}H1.label", h1, "label")
    put_words("H1", ["main"])
    Q.put(f"{pre}H1.below_1pt", bool(h1 == "SUPPORTED" and abs(d1["point"]) < 1.0), "bool")
    if fam_inputs is not None:
        a, b, fam = fam_inputs
        rf = boot_paired(a, b, fam, B=B_family)          # boot2's draws, the family of each scored item as the cluster label
        Q.put(f"{pre}H1F.lo", rf["lo"], "interval_end")
        Q.put(f"{pre}H1F.hi", rf["hi"], "interval_end")
        Q.put(f"{pre}H1F.n_families", rf["n_scenes"], "count")
        Q.put(f"{pre}H1F.B", B_family, "count")
        Q.put(f"{pre}H1F.label", label_h1f(rf["hi"]), "label")
        Q.put(f"{pre}H1F.intervals_disagree", intervals_disagree(d1["hi"], rf["hi"]), "bool")
        put_words("H1F", ["main"])
    d4 = S["D4"]
    ha3_tested = ha3_testable(d4["n"], d4["n_scenes_part"])
    ha5_raw = None if cons is None else cons.get("D6")
    ha5_untested = cons is not None and ha5_raw is None          # a root of the three captures is NOT TESTED at stage 1
    raw = {"HA1": S["D2"], "HA2": S["D3"], "HA3": S["D4"], "HA4": S["D5"], "HA5": ha5_raw}
    ps = []
    for h in HA_NAMES:
        r = raw[h]
        p = 1.0 if (r is None or (h == "HA3" and not ha3_tested) or not math.isfinite(r["p"])) else r["p"]
        ps.append((h, p))
    adj = holm_adjust(ps)
    labels = {}
    for (h, p) in ps:
        r = raw[h]
        padj, rank, thr = adj[h]
        if r is None:
            labels[h] = NOT_TESTED          # 7.2: a hypothesis that cannot be tested (a root of the three captures is NOT TESTED, or they are not all present) is NOT TESTED
        else:
            labels[h] = label_ha(r["point"], padj, tested=(h != "HA3" or ha3_tested))
        Q.put(f"{pre}{h}.p_raw", p, "p")
        Q.put(f"{pre}{h}.p_adj", padj, "p")
        Q.put(f"{pre}{h}.holm_rank", rank, "count")
        Q.put(f"{pre}{h}.holm_threshold", thr, "point")
        Q.put(f"{pre}{h}.label", labels[h], "label")
        put_words(h, list(CONS_ROOTS) if h == "HA5" else ["main"], tested=labels[h] != NOT_TESTED)
    Q.put(f"{pre}holm.complete", bool(cons is not None), "bool")
    Q.put(f"{pre}holm.order", [h for h, _ in sorted(ps, key=lambda t: (t[1], HA_NAMES.index(t[0])))], "list")
    if reg:
        for root, s1 in roots_s1.items():
            Q.put(f"test.words.{root}", s1["words"], "text")
    flags = {}
    v3 = roots_stats.get("v3b_nom")
    for x in FLAG_ARMS:
        f2 = flag_status(v3[("F1", x)]["lo"]) if v3 is not None else NOT_EVALUATED
        f5s = NOT_APPLICABLE
        if x == "T2C1":
            f5s = NOT_APPLICABLE if not S["flag5"]["applies"] else ("raised" if S["flag5"]["raised"] else "ok")
        flags[x] = {"F1": flag_status(S[("F1", x)]["lo"]), "F2": f2, "F3": flag_status(S[("F3", x)]["lo"]), "F4": flag_status(S[("F4", x)]["lo"]), "F5": f5s}
    for f, x in flag_codes():
        Q.put(f"{pre}{f}.{x}.status", flags[x][f], "label")
        put_words(f"{f}.{x}", flag_roots(f))
    ship = ship_decision(h1, flags, labels["HA1"], labels["HA2"], labels["HA3"], roots_stats["main_abs_point"]["C1"], roots_stats["main_abs_point"]["C2"])
    for kx, kind in (("decision", "label"), ("route", "label"), ("blocked_by", "list"), ("admitted_C1", "bool"), ("admitted_C2", "bool")):
        Q.put(f"{pre}ship.{kx}", ship[kx], kind)
    put_words("ship", ["main", "v3b_nom"])
    rec = False                       # 7.4: otherwise three captures are not recommended on this evidence (never empty)
    if cons is None:
        Q.put(f"{pre}R6.label", NOT_TESTED, "label")        # R6 reads the three captures
    else:
        r6 = label_r6(cons["D9"]["hi"])
        Q.put(f"{pre}R6.label", r6, "label")
        rec = capture_recommendation(ship["decision"], labels["HA5"], r6, cons["D6t"]["T2C1"]["lo"] if "T2C1" in cons["D6t"] else None, cons["D6t"]["R0"]["lo"])
        if ship["decision"] == "FROZEN-2" and ha5_untested:
            rec = False          # 8.4: a root of the three captures NOT TESTED: HA5 and D6t of T2(C1) are not tested and three captures are not recommended (READING R33)
        put_words("D6t", list(CONS_ROOTS))
        put_words("capture", list(CONS_ROOTS))
    Q.put(f"{pre}capture.recommended", rec, "bool")


def restricted(R):
    """S13: the root without the plates on which the fallback of 2.2 was used (scored items, plates, kept items)."""
    keep = s13_keep(R["plates"])
    R2 = dict(R)
    R2["items"] = R["items"][R["items"]["scene"].isin(keep)].reset_index(drop=True)
    R2["plates"] = R["plates"][R["plates"]["scene"].isin(keep)].reset_index(drop=True)
    R2["kept_arms"] = R["kept_arms"][R["kept_arms"]["scene"].isin(keep)].reset_index(drop=True)
    return R2


def decide_s13(Q, built, s1s, B, B_family):
    """3.7: S13 beside every label, flag and the ship decision (`test.S13.*`): the same analysis, with the same routines, on the plates without the fallback; the consensus rows D6 and D6t of S13 are
    printed as `test.S13.cons.D6*`.  Nothing it prints decides anything."""
    stats13 = {}
    for name in ("main", "v3b_nom"):
        if name in built and s1s[name]["verdict"] != NOT_TESTED:
            stats13[name] = root_statistics(Quantities(), name, restricted(built[name]), B, family_clusters=False)
    it = restricted(built["main"])["items"]
    stats13["main_abs_point"] = {a: float(np.median(it["err_" + a])) for a in ("C1", "C2")}
    fam = (it["err_T2C1"].to_numpy(float), it["err_R0"].to_numpy(float), it["family"].astype(str).to_numpy(object)) if B_family else None
    cons13 = None
    if all(r in built for r in CONS_ROOTS):
        scratch = Quantities()
        cons13 = consensus_statistics(scratch, [restricted(built[r]) for r in CONS_ROOTS], B, all(s1s[r]["verdict"] != NOT_TESTED for r in CONS_ROOTS), ())
        for nm, rec in scratch.q.items():
            if nm.startswith("test.cons.D6"):
                Q.put(nm.replace("test.cons.", "test.S13.cons.", 1), rec["value"], rec["kind"])
    decide(Q, stats13, s1s, B_family, fam, cons13, pre="test.S13.")


# ------------------------------------------------------------------------------------------------------------------------------------ compute command
def _p(base: Path, x):
    x = Path(x)
    return x if x.is_absolute() else base / x


def compute(roots_file, out, B=B_DEFAULT, B_family=B_FAMILY, only=None, s16=0):
    roots_file = Path(roots_file)
    Path(out).mkdir(parents=True, exist_ok=True)
    spec = json.loads(roots_file.read_text())
    base = roots_file.parent
    members, known = load_s2_class(_p(base, spec["prior_table"]), check_sha=spec.get("check_prior_sha", True))
    first_path = _p(base, spec["first_test_summary"]) if spec.get("first_test_summary") else None
    first = load_first_test(first_path) if first_path else None
    hold = spec.get("hold_families")
    Q = Quantities()
    inputs, built, stats, s1s, chain = {}, {}, {}, {}, {}
    if first_path:
        inputs["first_test_summary"] = sha256_file(first_path)
    for name, rs in spec["roots"].items():
        if only and name not in only:
            continue
        paths = {kx: _p(base, v) for kx, v in rs.items() if kx in ("rows_items", "rows_scenes", "summary", "replay_rows", "replay_manifest", "replay_record", "scene_list")}
        inputs[name] = {kx: sha256_file(v) for kx, v in paths.items()}
        items_all, scenes_all = pd.read_csv(paths["rows_items"]), pd.read_csv(paths["rows_scenes"])
        keep = None
        if "scene_list" in paths:
            keep = set(x.strip() for x in Path(paths["scene_list"]).read_text().split() if x.strip())
            items_all = items_all[items_all["scene"].astype(str).isin(keep)]
            scenes_all = scenes_all[scenes_all["scene"].astype(str).isin(keep)]
        chain[name] = (items_all, scenes_all)
        put_chain_abs(Q, name, items_all, scenes_all, B)
        put_chain_other(Q, name, items_all, scenes_all, B)
        if "replay_rows" not in paths:
            continue
        tv = pd.read_csv(paths["replay_rows"])
        if rs.get("replay_root_tag"):
            tv = tv[tv["root_tag"] == rs["replay_root_tag"]]
        if keep is not None:
            tv = tv[tv["scene"].astype(str).isin(keep)]
        pub = None
        if "summary" in paths:
            pub = json.loads(Path(paths["summary"]).read_text())["absolute"]["FROZEN1"]["median_ape"][0]
        R = build_root(items_all, scenes_all, tv, members, known, pub)
        if "replay_record" in paths:        # 3.8, 8.4: a root is not completed only if the replay's record (tv.sha256) does not verify; the collector's exit code decides nothing
            want = sha256_file(paths["replay_rows"])
            R["s1"]["replay_record_verifies"] = any(ln.split() and ln.split()[0] == want for ln in Path(paths["replay_record"]).read_text().splitlines())
            if not R["s1"]["replay_record_verifies"]:
                R["s1"]["verdict"], R["s1"]["words"] = NOT_TESTED, ""
        built[name], s1s[name] = R, R["s1"]
        put_root_basics(Q, name, R)
        if R["s1"]["verdict"] == NOT_TESTED:
            continue
        stats[name] = root_statistics(Q, name, R, B, family_clusters=(name == "main"))
        sensitivity_rows(Q, name, R, B, hold if name == "main" else None)
        R["items"].to_csv(Path(out) / f"joined_{name}.csv", index=False)
        R["plates"].to_csv(Path(out) / f"plates_{name}.csv", index=False)
        R["kept_arms"].to_csv(Path(out) / f"kept_{name}.csv", index=False)      # every kept item: nonrow, fallback flag, volume under every arm (compare-rows with key scene, chain_item_id)
    seeds = list(range(S16_FIRST, S16_FIRST + s16)) if s16 else []
    cons = None
    if all(r in built for r in CONS_ROOTS):
        cons = consensus_statistics(Q, [built[r] for r in CONS_ROOTS], B, all(s1s[r]["verdict"] != NOT_TESTED for r in CONS_ROOTS), seeds)
    if "main" in chain and first is not None:
        replication_rows(Q, replication_contrasts(chain["main"][0], chain["main"][1], B), first)
    if "main" in chain and "s9" in chain:
        s9_check(Q, chain, B)
    if all(r in chain for r in CONS_ROOTS):
        s14_rows(Q, chain, B)
    if "main" in stats:
        stats["main_abs_point"] = {a: float(np.median(built["main"]["items"]["err_" + a])) for a in ("C1", "C2")}
        it = built["main"]["items"]
        fam = (it["err_T2C1"].to_numpy(float), it["err_R0"].to_numpy(float), it["family"].astype(str).to_numpy(object))
        decide(Q, stats, s1s, B_family, fam if B_family else None, cons)
        if any(v["verdict"] == FALLBACK for v in s1s.values()):       # 3.7: S13 beside every label, flag and the ship decision of a root that proceeds with the fallback
            decide_s13(Q, built, s1s, B, B_family)
        if seeds:
            e, pe = {a: it["err_" + a].to_numpy(float) for a in ARMS}, {a: built["main"]["plates"]["tot_err_" + a].to_numpy(float) for a in ARMS}
            sc, pls = it["scene"].to_numpy(object), built["main"]["plates"]["scene"].to_numpy(object)
            s16_rows(Q, "main", {"D1": (e["T2C1"], e["R0"], sc, None), "D2": (e["C1"], e["R0"], sc, None), "D3": (e["C2"], e["R0"], sc, None),
                                 "D4": (e["T2C1"], e["C1"], sc, it["changed"].to_numpy(bool)), "D5": (pe["T2C1"], pe["R0"], pls, None)}, seeds, B)
    elif "main" in s1s:
        decide_not_tested(Q, s1s, cons)
    unavailable = {
        "calories (D8, D8e, S17, S18)": "need the chain's calories per item, path K and E inputs (true kcal and mass of the scored items, kcal cache): files beyond the published volume rows",
        "R0 of a kept item that is no row": "the chain's final run file is not among the published rows: the replay's v_stock stands in for it; stage 1 cannot compare those kept items with R0 (only the per-plate total is checked); every quantity that depends on it carries the limit `r0_non_row_items` (field `limits`)",
            }
    if cons is None:
        unavailable["consensus (D6, D6t, D9, HA5, R6, S3 of D6 and D9, S12, S12b, capture recommendation)"] = "needs the roots main, rep2, rep3 with replay rows"
    if first is None:
        unavailable["R1 to R5 (replication rows)"] = "need `first_test_summary` in the roots file (the first test's summary.json)"
    if hold is None:
        unavailable["S4"] = "needs `hold_families` (the 11 HOLD families) in the roots file; not run on development rows (HOLD rule)"
    if "s9" not in chain:
        unavailable["S9"] = "needs root s9 (BASE rows of the 20 further scenes)"
    if not seeds:
        unavailable["S16"] = "computed only with --s16 100 (seeds 1 to 100)"
    meta = {"program": PROGRAM, "version": VERSION, "date": time.strftime("%Y-%m-%d %H:%M:%S %Z"), "numpy": np.__version__, "pandas": pd.__version__, "B": B,
            "B_family": B_family, "seed": SEED, "prior_table_sha256": PRIOR_TABLE_SHA256, "program_sha256": sha256_file(__file__), "inputs_sha256": inputs,
            "roots_file": str(roots_file), "s16_seeds": len(seeds)}
    doc = {"meta": meta, "mirror_legend": MIRROR_LEGEND, "limit_legend": LIMIT_LEGEND, "quantities": Q.q, "unavailable": unavailable}
    (Path(out) / "recompute.json").write_text(json.dumps(doc, indent=1, allow_nan=False))
    return doc


# ------------------------------------------------------------------------------------------------------------------------------------ compare command
def get_path(obj, path):
    """A dotted path (or a list of segments) into the scorer's JSON; integer segments index lists."""
    cur = obj
    for seg in (path.split(".") if isinstance(path, str) else path):
        if isinstance(cur, list):
            cur = cur[int(seg)]
        elif isinstance(cur, dict):
            cur = cur[seg]
        else:
            raise KeyError(path)
    return cur


def num_equal(a, b, rel=1e-9, tiny=TINY):
    """The tolerance of `compare` for numbers (planner, 2026-12-07): |a - b| <= rel max(|a|, |b|); two numbers that are both smaller than `tiny` (1e-9) in magnitude count as equal; equal values
    (infinities too) are equal.  A NaN is never equal here: the callers decide on NaN and empty cells first."""
    a, b = float(a), float(b)
    if a == b:
        return True
    if not (math.isfinite(a) and math.isfinite(b)):
        return False
    if abs(a) < tiny and abs(b) < tiny:
        return True
    return abs(a - b) <= rel * max(abs(a), abs(b))


def num_equal_arr(a, b, rel=1e-9, tiny=TINY):
    """`num_equal` on two arrays (NaN is never equal here)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    with np.errstate(invalid="ignore"):
        fin = np.isfinite(a) & np.isfinite(b)
        return (a == b) | (fin & (((np.abs(a) < tiny) & (np.abs(b) < tiny)) | (np.abs(a - b) <= rel * np.maximum(np.abs(a), np.abs(b)))))


def is_empty(v):
    """A NaN, a null or an empty text ('' or 'nan' in any case): an empty value of a report or an empty cell of a table."""
    if v is None:
        return True
    if isinstance(v, (list, tuple, dict, set)):
        return False
    if isinstance(v, str):
        t = v.strip().lower()
        return t == "" or t == "nan"
    try:
        return bool(pd.isna(v))
    except (TypeError, ValueError):
        return False


def empty_mask(s):
    """`is_empty` for each cell of a column."""
    s = pd.Series(s)
    t = s.astype(str).str.strip().str.lower()
    return (s.isna() | t.eq("") | t.eq("nan")).to_numpy()


def jclean(x):
    """A value for a JSON report: NaN becomes null, infinities the texts 'inf' and '-inf', numpy types Python types, containers are cleaned recursively (so that `allow_nan=False` never fails)."""
    if isinstance(x, dict):
        return {str(kx): jclean(v) for kx, v in x.items()}
    if isinstance(x, (list, tuple, set)):
        return [jclean(v) for v in x]
    if isinstance(x, (bool, np.bool_)):
        return bool(x)
    if isinstance(x, (int, np.integer)):
        return int(x)
    if isinstance(x, (float, np.floating)):
        f = float(x)
        return f if math.isfinite(f) else (None if math.isnan(f) else ("inf" if f > 0 else "-inf"))
    if x is None or isinstance(x, str):
        return x
    if is_empty(x):
        return None
    return str(x)


def equal_value(kind, a, b, interval_rel=1e-9):
    """Two empty values (NaN, null, empty text) are equal; an empty value against a number or a text is a difference; numbers by `num_equal` (1e-9 relative, `interval_rel` for the interval ends);
    counts, labels, flags, lists and the ship decision exactly."""
    ea, eb = is_empty(a), is_empty(b)
    if ea or eb:
        return ea and eb
    if kind in ("point", "share", "p", "interval_end"):
        try:
            return num_equal(a, b, interval_rel if kind == "interval_end" else 1e-9)      # planner, 2026-12-07: a number differs above 1e-9 relative; a count, label, flag or the ship decision at all
        except (TypeError, ValueError):
            return False
    return a == b


def compare(recompute, scorer, mapping, interval_rel=1e-9):
    """For EVERY quantity of the recomputation that the mapping places in the scorer's JSON: equal or different with both values; never stops at the first difference.
    Statuses: equal, different, missing_in_scorer (the mapped path does not exist), unmapped (no entry in the mapping: informational).  Every row carries the mirrors of the
    quantity: a difference in a quantity that carries a mirror is a deviation of the recomputation (listed as `class` deviation_candidate), not a scorer bug (planner, item 6).
    A NaN is written as null; `mine_nan` / `scorer_nan` say that the value was a NaN, a null or an empty text (two of them are equal, one against a number is a difference)."""
    rows, counts = [], {"equal": 0, "different": 0, "missing_in_scorer": 0, "unmapped": 0}
    for name, rec in recompute["quantities"].items():
        mir, mine = rec.get("mirrors", []), rec["value"]
        if not mapping.get(name):                 # a name that is not in the mapping, or mapped to null (an unfilled template), is unmapped
            counts["unmapped"] += 1
            rows.append({"name": name, "status": "unmapped", "mine": jclean(mine), "mine_nan": is_empty(mine), "mirrors": mir, "limits": rec.get("limits", [])})
            continue
        try:
            theirs = get_path(scorer, mapping[name])
        except (KeyError, IndexError, ValueError, TypeError):
            counts["missing_in_scorer"] += 1
            rows.append({"name": name, "status": "missing_in_scorer", "mine": jclean(mine), "mine_nan": is_empty(mine), "path": mapping[name], "mirrors": mir, "limits": rec.get("limits", [])})
            continue
        same = equal_value(rec["kind"], mine, theirs, interval_rel)
        counts["equal" if same else "different"] += 1
        row = {"name": name, "status": "equal" if same else "different", "kind": rec["kind"], "mine": jclean(mine), "scorer": jclean(theirs), "mine_nan": is_empty(mine), "scorer_nan": is_empty(theirs),
               "path": mapping[name], "mirrors": mir, "limits": rec.get("limits", [])}
        if not same:
            row["class"] = "deviation_candidate" if mir else "scorer_bug_candidate"
        rows.append(row)
    unknown_map = sorted(set(mapping) - set(recompute["quantities"]))
    return {"counts": counts, "mapping_names_without_quantity": unknown_map, "rows": rows,
            "exit_code": 0 if counts["different"] == 0 and counts["missing_in_scorer"] == 0 and not unknown_map else 1}


def column_mirrors(col):
    """The mirrored modules a column of the joined rows depends on (as `mirrors_of` for the summary quantities)."""
    arm = col.split("_", 1)[1] if col.startswith(("vol_", "err_")) else ""
    m = set()
    if arm.startswith("T2") or col in ("changed", "changed_C2"):
        m.add("thin")
    if arm in ("C1", "T2C1", "T2C2") or col == "changed":
        m.add("blend")
    if (arm and arm != "R0") or col in ("fb", "fb_reason", "changed", "changed_C2"):
        m.add("replay")
    return sorted(m)


def compare_rows(mine, theirs, key, colmap, rel=1e-9, limit=20):
    """Compare the joined rows (per scored item: the volume under every arm, the fallback flag, the changed flag) with the scorer's.  `key` = {my column: their column} (scene, gid),
    `colmap` = {my column: their column or None (unmapped: informational)}.  A cell is empty if it is NaN, null or an empty text: two empty cells are equal, an empty cell against a value is a
    difference.  Numbers differ above `rel` of the larger magnitude (two numbers that are both smaller than 1e-9 in magnitude are equal), flags and texts at all; rows on one side only are listed;
    nothing stops at the first difference.  The report holds no NaN: a NaN is written as null and the example carries `mine_nan` / `theirs_nan` (true for a NaN, null or empty cell)."""
    t = theirs.rename(columns={v: k for k, v in key.items()})
    mm = {mc: tc for mc, tc in colmap.items() if tc}
    t = t[list(key) + [tc for tc in mm.values()]].rename(columns={tc: mc + "__theirs" for mc, tc in mm.items()})
    a = mine.copy()
    for c in key:
        if c in ("gid", "chain_item_id"):
            a[c], t[c] = pd.to_numeric(a[c]).astype(int), pd.to_numeric(t[c]).astype(int)
        else:
            a[c], t[c] = a[c].astype(str), t[c].astype(str)
    m = a.assign(_in_mine=True).merge(t.assign(_in_theirs=True), on=list(key), how="outer")
    both = m[m["_in_mine"].notna() & m["_in_theirs"].notna()]
    om, ot = m[m["_in_theirs"].isna()], m[m["_in_mine"].isna()]
    cols, n_diff = {}, 0
    for mc, tc in mm.items():
        x, y = both[mc], both[mc + "__theirs"]
        ex, ey = empty_mask(x), empty_mask(y)
        same = ex & ey                                                   # two empty cells are equal
        live = ~ex & ~ey                                                 # an empty cell against a value is a difference
        if live.any():
            xs, ys = x[live], y[live]
            if mine[mc].dtype == bool:
                s_ = xs.astype(bool).to_numpy() == as_bool(ys)
            elif pd.api.types.is_numeric_dtype(mine[mc]):
                s_ = num_equal_arr(xs.to_numpy(float), pd.to_numeric(ys, errors="coerce").to_numpy(float), rel)
            else:
                s_ = xs.astype(str).to_numpy() == ys.astype(str).to_numpy()
            same[live] = s_
        bad = np.flatnonzero(~same)
        n_diff += len(bad)
        ex_list = [{"key": {c: jclean(both[c].iloc[i]) for c in key}, "mine": jclean(x.iloc[i]), "theirs": jclean(y.iloc[i]), "mine_nan": bool(ex[i]), "theirs_nan": bool(ey[i])} for i in bad[:limit]]
        cols[mc] = {"theirs": tc, "n": int(len(both)), "n_different": int(len(bad)), "mirrors": column_mirrors(mc), "examples": ex_list}
    unmapped = sorted(mc for mc, tc in colmap.items() if not tc)
    return {"n_mine": int(len(mine)), "n_theirs": int(len(theirs)), "n_joined": int(len(both)), "n_only_mine": int(len(om)), "n_only_theirs": int(len(ot)),
            "only_mine": [[str(r[c]) for c in key] for _, r in om.head(limit).iterrows()], "only_theirs": [[str(r[c]) for c in key] for _, r in ot.head(limit).iterrows()],
            "columns": cols, "unmapped_columns": unmapped, "n_different_cells": int(n_diff), "exit_code": 0 if (n_diff == 0 and len(om) == 0 and len(ot) == 0) else 1}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("compute")
    c.add_argument("--roots", required=True)
    c.add_argument("--out", required=True)
    c.add_argument("--B", type=int, default=B_DEFAULT)
    c.add_argument("--B-family", type=int, default=B_FAMILY)
    c.add_argument("--only", nargs="*")
    c.add_argument("--s16", type=int, default=0, help="S16: the registered intervals at seeds 1..N (the registered text: N = 100); 0 skips it")
    d = sub.add_parser("compare")
    d.add_argument("--recompute", required=True)
    d.add_argument("--scorer", required=True)
    d.add_argument("--mapping", required=True)
    d.add_argument("--report", required=True)
    d.add_argument("--interval-rel", type=float, default=1e-9)
    r = sub.add_parser("compare-rows")
    r.add_argument("--joined", required=True, help="my joined_<root>.csv")
    r.add_argument("--scorer-rows", required=True, help="the arm scorer's joined rows (csv)")
    r.add_argument("--mapping", required=True, help='json {"key": {"scene": their column, "gid": their column}, "columns": {my column: their column}}')
    r.add_argument("--report", required=True)
    r.add_argument("--rel", type=float, default=1e-9)
    n = sub.add_parser("names")
    n.add_argument("--recompute", required=True)
    n.add_argument("--template", help="write a mapping template {name: null} to this file, to be filled in with the paths into the scorer's JSON")
    n.add_argument("--joined", help="my joined_<root>.csv: with --rows-template, write the template of the column mapping of compare-rows")
    n.add_argument("--rows-template")
    a = ap.parse_args(argv)
    if a.cmd == "compute":
        doc = compute(a.roots, a.out, a.B, a.B_family, a.only, a.s16)
        q = doc["quantities"]
        print(f"{len(q)} quantities written to {a.out}/recompute.json")
        for nm in sorted(q):
            if nm.endswith(".verdict") or nm.startswith("test.") and nm.endswith((".label", ".decision")):
                print(f"  {nm} = {q[nm]['value']}")
        return 0
    if a.cmd == "names":
        qs = json.loads(Path(a.recompute).read_text())["quantities"]
        for nm, rec in qs.items():
            print(f"{nm}\t{rec['kind']}\t{','.join(rec.get('mirrors', []))}\t{','.join(rec.get('limits', []))}")
        if a.template:
            Path(a.template).write_text(json.dumps({nm: None for nm in qs}, indent=1))
        if a.joined and a.rows_template:
            head = list(pd.read_csv(a.joined, nrows=1).columns)
            keys = ["scene", "chain_item_id"] if "chain_item_id" in head else ["scene", "gid"]
            Path(a.rows_template).write_text(json.dumps({"key": {k: None for k in keys}, "columns": {c: None for c in head if c not in keys}}, indent=1))
        return 0
    if a.cmd == "compare-rows":
        mp = json.loads(Path(a.mapping).read_text())
        rep = compare_rows(pd.read_csv(a.joined), pd.read_csv(a.scorer_rows), mp["key"], mp["columns"], a.rel)
        Path(a.report).write_text(json.dumps(rep, indent=1, allow_nan=False, default=str))
        print("compare-rows:", {k: rep[k] for k in ("n_mine", "n_theirs", "n_joined", "n_only_mine", "n_only_theirs", "n_different_cells")}, "exit", rep["exit_code"])
        for col, v in rep["columns"].items():
            if v["n_different"]:
                print("  ", col, "different in", v["n_different"], "rows; mirrors", v["mirrors"])
        return rep["exit_code"]
    rep = compare(json.loads(Path(a.recompute).read_text()), json.loads(Path(a.scorer).read_text()), json.loads(Path(a.mapping).read_text()), a.interval_rel)
    Path(a.report).write_text(json.dumps(rep, indent=1, allow_nan=False))
    print("compare:", rep["counts"], "mapping names without a quantity:", len(rep["mapping_names_without_quantity"]), "exit", rep["exit_code"])
    for r in [r for r in rep["rows"] if r["status"] in ("different", "missing_in_scorer")][:20]:
        print("  ", r["status"], r["name"], "mine", r["mine"], "scorer", r.get("scorer"), "mirrors", r["mirrors"])
    return rep["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
