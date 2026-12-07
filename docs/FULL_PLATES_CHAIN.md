# Full plates, stage 2: the volume arms with the chain's own masks

Status: declaration only. No volume of a chain item has been compared with a truth for any arm other than the shipped gate.

## 0. Declaration (planner's text of 2026-12-06 21:53 CST, written before the rows of the three full arrays were fetched and before any carve, plane or blend volume of a chain item was scored)

### 0.1 Question

Stages 1 and 3 (`docs/FULL_PLATES.md`) score the volume arms on full plates with the true masks, so that the estimator alone is tested. The pipeline as it runs uses its own masks (the frozen chain FROZEN-1: SAM 3 with P8a, A1 and A5 names; capture T2). This stage asks one thing: **do the results of stages 1 and 3 hold when the masks are the chain's own?** It is arithmetic over rows that exist after the re-run of the volume stage on the chain's cells (0.2). No sealed set is touched (nothing of CONFIRM-2, nothing of the held-out single-food TEST).

Use of the answer: together with stages 1 and 3 it decides which volume arm is named as primary in the pre-registration of CONFIRM-2, where the chain's masks are the primary population. Every plate used here has been looked at before, so every number is development evidence.

### 0.2 Rows

* **Three-volume rows** of the chain's cells (`pipeline/eval/plates_threevol.py`, run tree dae23668, collector tree 3e6888b2): one row per kept chain item of arm FROZEN1 at capture T2, with `v_stock` (the gate's volume, the chain's own number), `v_carve` (forced carve), `v_plane` (plane closing), the item's `footprint_cm2`, the gate record and the identity flags. Roots: validation (95 plates, `iphone_v2`), the first sealed set `main` (285 plates, `iphone_v2`) and `v3b_nom` (285 plates, `lidar_v3b` nominal). Files `results/fullplates/stage2/tv_rows_*.csv` with their manifests. The rows hold no truth.
* **Published rows** of the frozen scorer for the same cells, arm FROZEN1: `results/frozen/val/rows_items.csv`, `results/confirm/main/rows_items.csv`, `results/confirm/v3b_nom/rows_items.csv` (one row per scored ground-truth item: `gid`, `V_g`, `found`, `row_item` = the chain item matched to it, `V_hat`) and the `rows_scenes.csv` next to them (`tot_v_ape`, `extras`, `absorbed`). The matching is the published one (`docs/CONFIRM_PREREG.md` M1 to M3); nothing is matched again.
* **Join:** a scored ground-truth item with `found` = 1 takes the three volumes of the chain item `row_item` of its scene. A missed item (`found` = 0) has volume 0 and APE 100 in every arm (M2). Kept chain items that are no row (absorbed fragments, extras) enter the per-plate totals only (M7).
* **Sets:** FIT = the scored items of the first sealed set outside the 11 HOLD families of `docs/SIZE_POLICY.md` 0.4, family units and HOLD membership exactly as in stage 1 (same code). The train development set has no chain run and is not part of this stage. Validation = the 95 validation plates (no HOLD family occurs there). HOLD = the items of the HOLD families; they are scored once, after the decision record is committed, labelled "families not used for the decision; fourth use of these rows".
* **Ground-truth-mask rows for the comparison of masks:** stage 1's `results/fullplates/stage1/rows_slim.csv.gz`, cells A_T2_ip, A_T2_v3b, C_T2_ip, joined by scene and ground-truth item.

### 0.3 Identity gate (before any number of an arm other than R0)

1. Every found item has a chain row whose identity flags pass, and its `v_stock` equals the published `V_hat` to 1e-6 relative.
2. From the joined rows, the median APE and the signed median of R0 per root equal the same statistics computed from the published rows, to 1e-9, and the printed values of `docs/CONFIRM_RESULTS.md` (19.6 and +15.2 for the first sealed set) to the printed precision.
3. Per plate, 100 |sum of `v_stock` over all kept chain items / sum of `V_g` - 1| equals the published `tot_v_ape` of FROZEN1 to 1e-6 relative.

A plate whose cell failed, or one of whose rows fails a flag, is left out of every arm (R0 included) and listed; statistics of the published rows are then taken on the same plates. If more than 2 % of the plates of a root are left out, or if point 1, 2 or 3 fails on the plates that stay, the stage stops and reports, and no arm is scored.

### 0.4 Arms (no parameter is fitted in this stage)

* R0 = `v_stock` (the shipped gate with the chain's masks = FROZEN-1 as published; the reference).
* CV = `v_carve`, C2 = `v_plane`, **C1 = exp(0.75 ln F(v_plane) + 0.25 ln F(v_carve))**, F(v) = max(v, 1 mL), with `eval.voldial_r2a.log_blend`. Read-outs: the same blend with weights 0.25 and 0.5.
* L*, only if stage 3 names one: the rule of stage 3 with the numbers fitted there on all its FIT rows (true masks), unchanged, applied to the chain item's `v_carve`, `v_plane`, `footprint_cm2` and the forced run's noise estimate. If L* needs the carve boundary area, which the chain rows do not hold, it is not scored here and the result says so.
* Where the forced carve fell back (`carve_available` false), `v_carve` equals `v_plane`; such rows are counted and kept.

R0, CV and C2 are scored unfloored, as in stage 1.

### 0.5 Metrics

As the frozen scorer: per-item strict APE = 100 |V / V_g - 1| with missed = 100 (M5); the median is the headline; signed median over found items (M6); mean, p90 and the share of items within 10 %; per plate, the total-volume APE over all kept items (M7), median over plates. Strata: the true-volume bands of stage 1; the chain's gate path; plates with and without a missed item.

Intervals as stage 1 and with its code: 95 % percentile bootstrap, B = 10 000, family units as clusters (seed 20261204) and scenes as clusters (seed 20261205), the same draws for every arm; for each interval that decides something, the count over the 100 seeds 20270001 to 20270100 at which it excludes 0.

### 0.6 The rule

Score of an arm = the larger of its median APEs on the FIT items under `iphone_v2` (root `main`) and under `lidar_v3b` nominal (root `v3b_nom`). An arm X of {C1, C2, L*} **holds with the chain's masks** if all five conditions hold. Conditions 1 to 4 are the four conditions of stage 1 (0.6 there), unchanged; condition 5 is new, because only the chain's masks produce extra and fragment items.

1. score(X) - score(R0) has a family-clustered 95 % interval whose upper end is below 0.
2. Validation plates: the median APE of X is not worse than R0's by more than 1.0 point.
3. Items of 80 mL and above, FIT: the median APE of X is not worse than R0's by more than 1.0 point under either sensor model.
4. Bias: under each sensor model, |signed median of X| on the FIT items is not larger than |signed median of R0|.
5. Validation plates, per-plate total over all kept items: the median total-volume APE of X is not worse than R0's by more than 1.0 point.

The rule is applied to each arm separately and reported for each; it does not rank the arms. Which arm is primary in the pre-registration of CONFIRM-2 is decided by the planner with the owner from the tables of stages 1 to 3 and this stage, before that pre-registration is sealed. An arm that does not hold here is not named primary for the chain's masks.

Comparisons at a limit are inclusive with a tolerance of 1e-9; "below 0" is strict.

### 0.7 Read-outs (no decision)

* The cost of the masks, per arm: APE with the chain's masks minus APE with the true masks on the same items (found items that have a row in stage 1's file): difference of medians and median of the paired differences, per root and per size band.
* C1 against C2 and each against R0: by size band, gate path, and plates with and without a missed item; missed share, extras per plate and the share of the plate's volume that sits in extras, per arm.
* The per-plate totals of the first sealed set (all items of a plate, so HOLD items enter): reported with the HOLD step, not before.
* HOLD items, once, after the decision record is committed: R0, C2, C1 and L*.

### 0.8 What the planner already knows, and expects

Known before this declaration:

* Stage 1 (true masks; FIT there = the first sealed set outside HOLD plus the train development set): scores R0 16.90, C1 14.10, C2 12.70; validation R0 9.19, C1 7.55, C2 9.42.
* The published FROZEN-1 numbers with the chain's masks: validation 9.6, first sealed set 19.6 (signed +15.2), per-plate total 14.1.
* Computed by the planner on 2026-12-06 between 21:46 and 21:52 CST from stage 1's rows and the published rows, to write this declaration: (i) for the reference arm only, the chain's masks against the true masks on the same items: 19.57 against 19.64 (`main`), 21.69 against 19.88 (`v3b_nom`), 9.62 against 9.19 (validation); this read included the reference arm's error by size band on the HOLD items; (ii) with the true masks, on the items of the first sealed set outside HOLD (the FIT items of this stage): R0 20.93 / 20.59 (signed +19.10 / +15.13), C2 15.12 / 16.04 (+10.97 / +13.73), C1 16.93 / 18.92 (+14.57 / +15.69), `iphone_v2` / `lidar_v3b`; at 80 mL and above R0 9.38 / 8.49, C2 8.23 / 6.16, C1 7.19 / 6.38; validation per-plate totals R0 6.5, C2 6.9, C1 4.7; (iii) the band below 10 mL of stage 1's FIT rows is one food: 75 of its 88 items are tortilla chips (median true volume 3.9 mL over a footprint of 21 cm^2), which every arm over-estimates by 150 to 190 %.
* So the planner knows that, with the true masks, C1 misses condition 4 on these FIT items under `lidar_v3b` (15.69 against 15.13) and C2 meets all of conditions 1 to 4. The conditions are kept as stage 1 wrote them all the same; changing a rule because its outcome can be foreseen would be the larger fault.
* The smoke run of three validation plates: ten chain rows, identity only, no truth joined.

Expectations, written down so that they can fail:

(a) The identity gate passes with at most 1 % of the plates of any root left out.
(b) The masks cost little: for every arm the median APE with the chain's masks is within 1.5 points of the true-mask value on `main` and validation, and 1 to 3.5 points worse on `v3b_nom`.
(c) score(C1) - score(R0) is between -3.5 and -0.5 and its interval excludes 0; score(C2) - score(R0) is between -6.5 and -2.5 and its interval excludes 0.
(d) C1 fails condition 4 under `lidar_v3b` and passes conditions 1, 2, 3 and 5. C2 passes all five; its validation margin is the thinnest (true masks: 9.42 against 9.19).
(e) C2 is better than C1 on the FIT items (by 1 to 3.5 points) and worse on validation (by 1 to 2.5 points).

### 0.9 Limits known before the run

One chain (FROZEN-1), one capture (T2). The FIT items of this stage are 695 per sensor model from 285 plates of one generator; the train development set is missing, so the FIT population is smaller and more tilted to small and thin items than in stages 1 and 3. Validation holds no item below 10 mL. The forced carve runs outside the gate's domain on the plates where the gate refused carving. Simulated scenes only; the weighed real foods do not support the blend over the shipped gate (`docs/FULL_PLATES.md` 0.6).

### 0.10 Amendment A1 (planner, 2026-12-06 21:58 CST; written after the manifest of the validation root was read and before the rows of the two sealed-set roots were fetched; nothing is scored)

What was seen: the validation root has 391 chain rows from 95 cells; 388 pass the collector's identity flag and 3 do not. The 3 are the items 11, 12 and 13 of one plane-path plate (s992241). The chain's own volume of each is negative (-1.29, -0.67, -0.43 mL): on a plane-path plate the chain reports the plane-closing number, and for these items that number is the raw envelope, which is not above 0. The replay stores no plane-closing volume when the envelope is not above 0, so `v_plane` is empty; envelope, footprint and height equal the chain's, and `v_carve` exists.

Rule, for every root: where the replay has no plane-closing volume because the item's envelope is not above 0, **V_plane := `v_env`**, the item's raw envelope (on a plane-path plate this is the chain's own number). R0 and C2 use it as it is, unfloored, as the published scorer did; C1 and the other blends floor it at 1 mL by their definition. Such a row passes the identity gate of 0.3 if its other flags pass and `v_stock` equals `v_env` (plane-path plate) or `v_carve` (carve-path plate) to 1e-6 relative. Its plate is not left out. The rows are counted and listed per root.

Everything else of 0.3 stays: any other failure leaves the plate out, and the 2 % limit and the stop apply to those. Read-out next to the main tables: the validation numbers of every arm with plate s992241 left out.

## 1. Readings fixed before the numbers

Written by the worker of this stage after the module and its unit tests existed and before any number of an arm other than R0 was computed on the real rows. The planner can veto any reading; the worker does not wait for an answer. Nothing in the declaration or the amendment above is edited. Where their text leaves room, the reading below is the one the code implements and the unit tests check.

What had been seen before this section was written, structure and counts only: the three chain-row files and the published rows (keys, counts, flags), that both sealed roots hold the same scored items, that `v_stock` equals the published `V_hat` on every found item, and how many scored items have no row in stage 1's file. A dry run of `join` and `identity` into a scratch folder (R0 only, code not yet committed) was made to debug the code; its output is not used, and the committed stages are run again on committed code. No error, score or interval of C1, C2, CV, BL25 or BL50 had been computed.

### 1.1 Populations and sets

* The scored items of a root are the rows of the published `rows_items.csv` of arm FROZEN1, found and missed. Both sealed roots hold the same scored items.
* FIT: the scored items of `main` and `v3b_nom` outside the 11 HOLD family units. Validation: all scored items of `val`; the stage refuses if one of them is in a HOLD unit. HOLD: the scored items of `main` and `v3b_nom` in a HOLD unit.
* The family unit and the HOLD flag of an item are those of stage 1's `rows_slim.csv.gz`, found by scene and item id in the cell `A_T2_ip` (`main`), `A_T2_v3b` (`v3b_nom`) or `C_T2_ip` (`val`). An item with no row there gets both from `eval.szp_meta.join_meta`, stage 1's own join (metadata of the sealed and validation sets and the train summary). Such items are counted and listed in `SOURCES.json`.
* A plate left out by the identity gate leaves every table of its root and no other root.

### 1.2 Join, missed items, A1

* A found item takes the volumes of the chain item `row_item` of its scene (the key is scene and item, never the item number alone). A missed item has volume `0` in every arm and therefore APE `100`. Signed medians are taken over found items only (M6).
* A1: a chain row is an A1 row when its `v_plane` is empty and its `v_env` is finite and not above `0` (an envelope of exactly `0` counts). Then `V_plane := v_env`, on either gate path. An empty `v_plane` with `v_env` above `0` or missing is not covered by A1: that row fails the gate and its plate is left out.
* R0, CV and C2 use the numbers as they are (unfloored, negative values stay). C1, BL25 and BL50 floor `v_plane` and `v_carve` at `1` mL inside `log_blend`, so an A1 value counts as `1` mL there. In a per-plate total the floor acts per kept chain item, before the items are added.

### 1.3 Identity gate

* A chain row passes when it has a replay plane volume and the collector's flag `identity_pass` is True, or when it is an A1 row with `row_status` and `cell_status` ok, `inputs_ok` True, `identity_conflict` False, every volume finite, and `v_stock` equal to `v_env` (plane-path plate) or to `v_carve` (carve-path plate) within relative `1e-6`: `|a - b| <= 1e-6 max(|a|, |b|)`, plus `1e-12` for exact zeros. The flags `identity_ok` and `audit_ok` of an A1 row are False on a plane-path plate by construction and are not asked for.
* A plate is left out of every arm of its root when a kept chain row of it fails (the row of a found item, or a kept item that is no row), when a found item has no chain row, or when the plate has no kept chain row. The stage stops when more than `2 %` of the plates of a root are left out (strictly above). Expectation (a) reads at most `1 %`, inclusive with `1e-9`.
* Point 1: for each found item on a plate that stays, the chain row exists, passes, and `v_stock` equals the published `V_hat` within relative `1e-6`. Point 2: on the plates that stay, the median strict APE and the signed median of the found items of R0, from the joined rows and from the published rows, differ by at most `1e-9`; the printed numbers (first sealed set `19.6`, `+15.2` and the per-plate total `14.1`; validation `9.6`) equal the recomputed statistics to the printed precision, that is within half a unit of the last printed digit, inclusive. The other printed numbers of the three summary tables (missed share, share within 10 %, 90th percentile, the validation signed median and per-plate total, all printed numbers of `v3b_nom`) are compared and shown and gate nothing. The per-plate total is the median over plates of the plate's total APE. Point 3: per plate that stays, within relative `1e-6` of the published `tot_v_ape`.
* The gate computes R0 only. Its statistics cover all scored items of a root, HOLD families included, as the published numbers do. No statistic of another arm exists before the decision record.

### 1.4 Statistics and the five conditions

* Median APE = median of the strict per-item APE (missed `100`) over the items of the set. Signed median = median of `100 (V / V_g - 1)` over the found items of the set.
* Score of an arm = the larger of its median APEs over the FIT items of `main` and of `v3b_nom`. Condition 1 uses stage 1's `score_block`: family clusters, `B = 10000`, seed `20261204`, the draws over all FIT rows of both roots, the same draws for every arm and both roots; "upper end below 0" is strict. Scene clusters (seed `20261205`) are a read-out. For the seeds `20270001` to `20270100` the record gives, per arm and cluster kind, the number of seeds at which the upper end is below `0` and the number at which the interval excludes `0` on either side.
* Condition 2: median APE on the validation items. Condition 3: per root, the FIT items with `V_g >= 80` mL (an item at exactly `80` mL is in), median APE. Condition 4: per root, `|signed median of X| <= |signed median of R0|` over the found FIT items. Condition 5: per validation plate `100 |sum of V over all kept chain items / sum of V_g over all scored items - 1|`, the kept items being the rows of the found items and the kept items that are no row, the scored items including the missed ones; median over the plates that stay. In conditions 2, 3 and 5 the limit is `1.0` point on X minus R0. Every comparison at a limit is inclusive with `1e-9`; only "below 0" in condition 1 is strict.
* An arm holds when all five conditions pass. The rule is applied to C1 and to C2 separately and ranks nothing. The margin of a condition is its distance from its limit in the passing direction, in points (condition 1: minus the upper end; conditions 3 and 4: the thinner of the two roots).
* There is no layer arm: stage 3 named none (`docs/FULL_PLATES.md` section 10: no layer arm; C1 and C2 stand), so there is no L* to score here.

### 1.5 Expectations (a) to (e) of 0.8, read mechanically

* (a) The gate passed and every root has at most `1 %` of its plates left out.
* (b) For each of R0, CV, C2, C1 and each root: the chain's median APE minus the true-mask median APE over the items of the set (FIT items, or validation items) that have a row in stage 1's file. The chain's value counts missed items as `100`; the true-mask value comes from stage 1's volumes of the same items. Held when the difference is within `1.5` points in absolute value on `main` and on the validation plates and between `1.0` and `3.5` on `v3b_nom`, for all four arms.
* (c) `score(C1) - score(R0)` in `[-3.5, -0.5]` and `score(C2) - score(R0)` in `[-6.5, -2.5]`, each with a family-clustered interval that excludes `0` (both ends on the same side, as `docs/CONFIRM_PREREG.md` 3.5 defines it).
* (d) Three parts, all must hold: C1 fails condition 4 under `lidar_v3b` nominal and passes conditions 1, 2, 3 and 5; C2 passes all five; the margin of C2 on condition 2 is smaller than its margin on each of conditions 1, 3, 4 and 5 and smaller than C1's margin on condition 2.
* (e) `score(C1) - score(C2)` in `[1.0, 3.5]` (C2 better on the FIT items, by score) and the validation median APE of C2 minus that of C1 in `[1.0, 2.5]`. Ranges are inclusive with `1e-9`.

### 1.6 Strata, extras, costs

* Size bands: stage 1's, by `V_g` (edges `10`, `20`, `40`, `80` mL, closed on the left). Gate path: the plate's (all kept items of a plate share it; a missed item takes the plate's). A plate with a missed item: a plate on which at least one item of the table's own population is missed (FIT items for a sealed root, all items for validation); a missed HOLD item does not label a plate in a FIT table. The missed share is the same for every arm.
* Absorbed fragments are `0` in every root (the identity stage compares the published plate rows), so every kept chain item that is no row is an extra. The extras' volume share of a plate is the volume of its extras over the volume of all its kept chain items, per arm; it is shown as the mean over the plates whose kept volume is above `0` and as the pooled share.
* Tables with intervals use stage 1's interval table (`B = 10000`; family seed `20261204`, scene seed `20261205`; one set of draws for every arm of a table), with the signed median over found items. The per-plate-total tables use the plates as clusters (seed `20261205`).
* The cost of the masks: the pairs are the found items that have a row in stage 1's file (same scene, same item id, same cell), outside the HOLD families for a sealed root. For each pair and arm: APE with the chain's masks minus APE with the true masks (stage 1's volumes `geom_vol_ml`, `dual_v_carve`, `dual_v_plane`, the same four arms, each APE against its own file's true volume). Per root and size band: the difference of the two medians, the median of the paired differences, the share of pairs where the chain is worse, and the intervals of the difference of medians under family and scene clusters.
* Read-out of A1: the validation numbers of every arm with plate `s992241` left out.

### 1.7 What is computed when

* `score` and `decide` read neither HOLD items nor, for a sealed root, any quantity that needs the kept chain items that are no row (plate totals, extras, extras share). The sealed-set rows of the non-row table are dropped at the load. The validation set has no HOLD item, so all its read-outs are made in `score`.
* `hold` runs once, after the decision record and the document with its results are committed. It computes the HOLD items (R0, CV, C2, C1, BL25, BL50), the per-plate totals of the first sealed set over all items of a plate, the extras and missed counts of the sealed plates, and the cost of the masks on the HOLD items.
* This document is the declaration, one line feed, the amendment, then the stage's own sections. Every number of these sections is in a generated block (`results/fullplates/stage2/TABLES_CHAIN.md`, pasted by `eval.fullplates_chain doc`).

## 2. Rows and identity gate

The joined rows are `results/fullplates/stage2/rows_chain.csv.gz` (one row per scored ground-truth item and root, found or missed) and `rows_chain_nonrow.csv.gz` (the kept chain items that are no row of a scored item). `SOURCES.json` holds the sha256 of every input, the counts, the A1 rows and the scored items that have no row in stage 1's file. The identity gate (`0.3` with A1) was run on committed code before any other arm was computed; its record is `identity2.json`, committed before the scoring. Items of the HOLD families are counted here and are not scored in sections 3 and 4.

<!-- block: rows -->
| root | scored items (published) | found | missed | plates | plates left out | kept chain items | that are rows | that are no row (extras) | A1 rows | carve unavailable |
|---|---|---|---|---|---|---|---|---|---|---|
| val | 381 | 381 | 0 | 95 | 0 | 391 | 381 | 10 | 3 | 0 |
| main | 1209 | 1207 | 2 | 285 | 0 | 1320 | 1207 | 113 | 11 | 0 |
| v3b_nom | 1209 | 1203 | 6 | 285 | 0 | 1309 | 1203 | 106 | 10 | 0 |

| root | FIT items | HOLD items (counted, not scored in the decision) | FIT plates |
|---|---|---|---|
| main | 695 | 514 | 270 |
| v3b_nom | 695 | 514 | 270 |

Validation: 381 items on 95 plates in 5 family units (no HOLD family occurs there). FIT items of the first sealed set: 695 under iphone_v2 and 695 under lidar_v3b nominal, in 16 family units.
HOLD families: Edamame, Cereal bars+Nutrition bars, French_Fry, Biscuits, Sushi, Brownies, Peach, Green_Bean+Green_beans, Pork_Chop, Asparagus, Burrito.
Scored items of main without a row in stage 1's file (1), family unit and HOLD flag derived with eval.szp_meta.join_meta: s990481 item 3 (edamame): unit Edamame, HOLD 1.
Scored items of v3b_nom without a row in stage 1's file (2), family unit and HOLD flag derived with eval.szp_meta.join_meta: s990481 item 3 (edamame): unit Edamame, HOLD 1; s991407 item 1 (edamame): unit Edamame, HOLD 1.
<!-- end: rows -->

<!-- block: identity -->
**Identity gate of 0.3 with A1 (the reference arm R0 only)**

| root | plates | left out | share left out | point 1: found items | chain row passes | v_stock = V_hat | point 1 max relative difference | point 3: plates equal | point 3 max relative difference | root passes |
|---|---|---|---|---|---|---|---|---|---|---|
| val | 95 | 0 | 0.0000 | 381 | 381 | 381 | 0.00e+00 | 95 of 95 | 3.73e-14 | yes |
| main | 285 | 0 | 0.0000 | 1207 | 1207 | 1207 | 0.00e+00 | 285 of 285 | 1.11e-13 | yes |
| v3b_nom | 285 | 0 | 0.0000 | 1203 | 1203 | 1203 | 0.00e+00 | 285 of 285 | 1.20e-14 | yes |

**Point 2: statistics of R0 from the joined rows against the published rows (the plates that stay) and the printed numbers**

| root | statistic | joined rows | published rows | equal to 1e-9 | printed | equals the printed number | required |
|---|---|---|---|---|---|---|---|
| val | median strict APE | 9.6221 | 9.6221 | yes | 9.6 | yes | yes |
| val | signed median of found items | 0.8674 | 0.8674 | yes | 0.9 | yes | no |
| val | median per-plate total APE | 6.1818 | 6.1818 | yes | 6.2 | yes | no |
| val | missed items, percent | 0.0000 | 0.0000 | yes | 0.0 | yes | no |
| val | items within 10 percent, percent | 52.2310 | 52.2310 | yes | 52 | yes | no |
| val | 90th percentile of the APE | 25.5958 | 25.5958 | yes | 25.6 | yes | no |
| main | median strict APE | 19.5964 | 19.5964 | yes | 19.6 | yes | yes |
| main | signed median of found items | 15.1941 | 15.1941 | yes | 15.2 | yes | yes |
| main | median per-plate total APE | 14.0732 | 14.0732 | yes | 14.1 | yes | yes |
| main | missed items, percent | 0.1654 | 0.1654 | yes | 0.2 | yes | no |
| main | items within 10 percent, percent | 29.7767 | 29.7767 | yes | 30 | yes | no |
| main | 90th percentile of the APE | 83.8482 | 83.8482 | yes | 83.8 | yes | no |
| v3b_nom | median strict APE | 21.6953 | 21.6953 | yes | 21.7 | yes | no |
| v3b_nom | signed median of found items | 11.8491 | 11.8491 | yes | 11.8 | yes | no |
| v3b_nom | median per-plate total APE | 14.8240 | 14.8240 | yes | 14.8 | yes | no |
| v3b_nom | missed items, percent | 0.4963 | 0.4963 | yes | 0.5 | yes | no |
| v3b_nom | items within 10 percent, percent | 27.0471 | 27.0471 | yes | 27 | yes | no |
| v3b_nom | 90th percentile of the APE | 89.3487 | 89.3487 | yes | 89.3 | yes | no |

**Rows of amendment A1 (empty plane volume, envelope not above 0)**

| root | A1 rows | plane-path plate | carve-path plate | that are rows | pass | plates |
|---|---|---|---|---|---|---|
| val | 3 | 3 | 0 | 0 | 3 | s992241 |
| main | 11 | 3 | 8 | 0 | 11 | s990048, s991010, s991016, s991058, s991206, s991403, s991424, s991441, s991503 |
| v3b_nom | 10 | 2 | 8 | 0 | 10 | s990026, s990429, s991008, s991010, s991061, s991074, s991204, s991485, s991490, s991499 |

**Counts that the published plate rows give (read-out, not part of the gate)**

| root | plates | published n_items = kept chain rows | published extras + absorbed = non-row items | absorbed fragments | extras | extras volume share equal to 1e-6 (plates) | largest difference of the extras volume share |
|---|---|---|---|---|---|---|---|
| val | 95 | 95 | 95 | 0 | 10 | 95 | 3.25e-19 |
| main | 285 | 285 | 285 | 0 | 113 | 285 | 1.11e-16 |
| v3b_nom | 285 | 285 | 285 | 0 | 106 | 285 | 1.11e-16 |

Plates left out: val none; main none; v3b_nom none.
Identity gate passed: yes.
<!-- end: identity -->

The column "that are rows" of the next table says how many A1 rows are the row of a scored item; the others enter the per-plate totals only.

<!-- block: a1_rows -->
**Chain items of amendment A1 (V_plane := v_env)**

| root | scene | chain item | gate path | is the row of a scored item | v_stock | v_env | passes the identity gate |
|---|---|---|---|---|---|---|---|
| val | s992241 | 11 | plane | no | -1.2864 | -1.2864 | yes |
| val | s992241 | 12 | plane | no | -0.6655 | -0.6655 | yes |
| val | s992241 | 13 | plane | no | -0.4257 | -0.4257 | yes |
| main | s990048 | 11 | carve | no | 0.8114 | -0.0820 | yes |
| main | s990048 | 20 | carve | no | 0.2542 | -0.0310 | yes |
| main | s991010 | 10 | carve | no | 1.1530 | -1.9741 | yes |
| main | s991016 | 9 | carve | no | 0.1582 | -0.1383 | yes |
| main | s991058 | 9 | carve | no | 1.9930 | -4.8033 | yes |
| main | s991206 | 4 | carve | no | 0.4424 | -0.4023 | yes |
| main | s991403 | 4 | carve | no | 3.2707 | -0.4343 | yes |
| main | s991424 | 11 | plane | no | -0.0241 | -0.0241 | yes |
| main | s991441 | 4 | plane | no | -0.5396 | -0.5396 | yes |
| main | s991441 | 6 | plane | no | -0.1100 | -0.1100 | yes |
| main | s991503 | 6 | carve | no | 0.1568 | -0.1834 | yes |
| v3b_nom | s990026 | 8 | carve | no | 0.9711 | -0.2503 | yes |
| v3b_nom | s990429 | 3 | carve | no | 0.1565 | -0.1415 | yes |
| v3b_nom | s991008 | 5 | carve | no | 0.1006 | -1.4125 | yes |
| v3b_nom | s991010 | 8 | carve | no | 5.0226 | -1.3957 | yes |
| v3b_nom | s991061 | 11 | carve | no | 0.2999 | -0.5305 | yes |
| v3b_nom | s991074 | 5 | carve | no | 2.0715 | -4.9660 | yes |
| v3b_nom | s991204 | 6 | carve | no | 0.8400 | -2.2354 | yes |
| v3b_nom | s991485 | 4 | carve | no | 1.8796 | -5.8459 | yes |
| v3b_nom | s991490 | 9 | plane | no | -0.4144 | -0.4144 | yes |
| v3b_nom | s991499 | 16 | plane | no | -0.1141 | -0.1141 | yes |
<!-- end: a1_rows -->

<!-- block: sources -->
| root | chain rows | rows | sha256 (first 16) | published items | items of the arm | plates of the arm |
|---|---|---|---|---|---|---|
| val | results/fullplates/stage2/tv_rows_val.csv | 391 | eaa5ea23efc9cb6b | results/frozen/val/rows_items.csv | 381 | 95 |
| main | results/fullplates/stage2/tv_rows_s1_main.csv | 1320 | 3d31414fc75285f3 | results/confirm/main/rows_items.csv | 1209 | 285 |
| v3b_nom | results/fullplates/stage2/tv_rows_s1_v3b.csv | 1309 | 1e109bffe8c9a508 | results/confirm/v3b_nom/rows_items.csv | 1209 | 285 |

rows_chain.csv.gz: 2799 rows, sha256 aeefc96b74e19825; rows_chain_nonrow.csv.gz: 229 rows, sha256 ef71d3f3386a58a1.
Stage 1's rows_slim.csv.gz: sha256 c8d238b29158f63a.
<!-- end: sources -->

## 3. Results

<!-- block: rule_outcome -->
**What the rule of 0.6 returned (applied mechanically to each arm; it does not rank the arms)**

- C1 does not hold with the chain's masks; failing: condition 1.
  By 0.6 an arm that does not hold here is not named primary for the chain's masks: C1 is not.
- C2 does not hold with the chain's masks; failing: condition 3, condition 5.
  By 0.6 an arm that does not hold here is not named primary for the chain's masks: C2 is not.

Layer arm: stage 3 (docs/FULL_PLATES.md section 10) named no layer arm, so there is no L* to score.
Limit of every report of C1 and C2: the only weighed real foods do not support the blend over the shipped gate.
<!-- end: rule_outcome -->

### 3.1 The five conditions, for C1 and for C2

Each row gives the numbers behind one condition. The margin is the distance from the limit in the passing direction, in points. The read-outs at the `100` other seeds follow the rows.

<!-- block: rule_C1 -->
**C1: the five conditions of 0.6 applied mechanically (margin = distance from the limit in the passing direction, points)**

| condition | numbers | margin | verdict |
|---|---|---|---|
| 1: score(C1) - score(R0), family clusters, upper end below 0 | -2.055 [-5.240, +0.381] | -0.381 | fail |
| 2: validation plates, median APE of C1 minus R0, at most 1.0 | -1.840 (C1 7.782, R0 9.622) | 2.840 | pass |
| 3: items of 80 mL and above, FIT, median APE C1 minus R0, at most 1.0, iphone_v2 | +0.171 (C1 8.703, R0 8.533) | 0.829 | pass |
| 3: items of 80 mL and above, FIT, median APE C1 minus R0, at most 1.0, lidar_v3b nominal | -1.311 (C1 7.380, R0 8.690) | 2.311 | pass |
| 3: both sensor models |  | 0.829 | pass |
| 4: absolute signed median of C1 not larger than that of R0, found FIT items, iphone_v2 | 12.608 against 16.711 | 4.103 | pass |
| 4: absolute signed median of C1 not larger than that of R0, found FIT items, lidar_v3b nominal | 17.597 against 18.088 | 0.491 | pass |
| 4: both sensor models |  | 0.491 | pass |
| 5: validation plates, median per-plate total APE of C1 minus R0, at most 1.0 | -0.926 (C1 5.256, R0 6.182) | 1.926 | pass |

Condition 1 at the 100 other seeds (20270001 to 20270100), family clusters: the upper end is below 0 at 0 of 100; the interval excludes 0 at 0 of 100 (upper ends between +0.25 and +0.45).
Same, scene clusters (read-out, decides nothing): upper end below 0 at 100 of 100; excludes 0 at 100 of 100.

Failing conditions: 1.

Result of the rule: C1 does not hold with the chain's masks; failing: condition 1.
<!-- end: rule_C1 -->

<!-- block: rule_C2 -->
**C2: the five conditions of 0.6 applied mechanically (margin = distance from the limit in the passing direction, points)**

| condition | numbers | margin | verdict |
|---|---|---|---|
| 1: score(C2) - score(R0), family clusters, upper end below 0 | -4.300 [-7.095, -1.241] | 1.241 | pass |
| 2: validation plates, median APE of C2 minus R0, at most 1.0 | +0.621 (C2 10.243, R0 9.622) | 0.379 | pass |
| 3: items of 80 mL and above, FIT, median APE C2 minus R0, at most 1.0, iphone_v2 | +1.001 (C2 9.534, R0 8.533) | -0.001 | fail |
| 3: items of 80 mL and above, FIT, median APE C2 minus R0, at most 1.0, lidar_v3b nominal | -2.086 (C2 6.604, R0 8.690) | 3.086 | pass |
| 3: both sensor models |  | -0.001 | fail |
| 4: absolute signed median of C2 not larger than that of R0, found FIT items, iphone_v2 | 9.157 against 16.711 | 7.554 | pass |
| 4: absolute signed median of C2 not larger than that of R0, found FIT items, lidar_v3b nominal | 15.151 against 18.088 | 2.937 | pass |
| 4: both sensor models |  | 2.937 | pass |
| 5: validation plates, median per-plate total APE of C2 minus R0, at most 1.0 | +1.219 (C2 7.401, R0 6.182) | -0.219 | fail |

Condition 1 at the 100 other seeds (20270001 to 20270100), family clusters: the upper end is below 0 at 100 of 100; the interval excludes 0 at 100 of 100 (upper ends between -1.36 and -1.09).
Same, scene clusters (read-out, decides nothing): upper end below 0 at 100 of 100; excludes 0 at 100 of 100.

Failing conditions: 3, 5.

Result of the rule: C2 does not hold with the chain's masks; failing: condition 3, condition 5.
<!-- end: rule_C2 -->

### 3.2 Score, items of 80 mL and above, bias

The score of an arm is the larger of its two median APEs over the FIT items. A missed item counts `100` in every median APE; signed medians are over found items.

<!-- block: score -->
**Score = the larger of the median APEs of the FIT items under iphone_v2 (root main) and under lidar_v3b nominal (root v3b_nom); 95 % intervals, B = 10000**

| root | FIT items | found | missed | plates | family units |
|---|---|---|---|---|---|
| main | 695 | 694 | 1 | 270 | 16 |
| v3b_nom | 695 | 691 | 4 | 270 | 16 |

| arm | iphone_v2 (main) | lidar_v3b nominal (v3b_nom) | score | score, family clusters | score, scene clusters |
|---|---|---|---|---|---|
| R0 | 20.76 | 23.31 | 23.31 | 23.31 [17.23, 34.20] | 23.31 [20.71, 26.37] |
| CV | 26.77 | 31.51 | 31.51 | 31.51 [22.73, 42.68] | 31.51 [28.61, 35.02] |
| C2 | 15.08 | 19.01 | 19.01 | 19.01 [12.81, 31.61] | 19.01 [16.88, 21.45] |
| C1 | 17.00 | 21.26 | 21.26 | 21.26 [13.72, 33.32] | 21.26 [19.30, 23.35] |
| BL25 | 22.69 | 27.15 | 27.15 | 27.15 [18.64, 40.50] | 27.15 [25.04, 30.87] |
| BL50 | 19.03 | 24.05 | 24.05 | 24.05 [16.52, 36.15] | 24.05 [21.85, 26.21] |

**Paired differences of the score (points; negative = the first arm is better)**

| difference of scores | family clusters | scene clusters |
|---|---|---|
| C1 minus R0 | -2.05 [-5.24, +0.38] | -2.05 [-4.53, -0.18] |
| C2 minus R0 | -4.30 [-7.10, -1.24] | -4.30 [-6.96, -2.03] |
| C1 minus C2 | +2.25 [-0.42, +3.19] | +2.25 [+0.73, +3.34] |
| CV minus R0 | +8.20 [+5.07, +10.45] | +8.20 [+5.69, +11.09] |
| BL25 minus R0 | +3.84 [+1.18, +6.93] | +3.84 [+1.66, +6.41] |
| BL50 minus R0 | +0.74 [-2.21, +2.94] | +0.74 [-1.67, +2.62] |
| C1 minus CV | -10.25 [-12.81, -6.92] | -10.25 [-13.07, -8.07] |
<!-- end: score -->

<!-- block: big_bias -->
**FIT items, median strict APE (percent; a missed item counts 100)**

| root | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| main | 695 | 20.76 | 26.77 | 15.08 | 17.00 | 22.69 | 19.03 |
| v3b_nom | 695 | 23.31 | 31.51 | 19.01 | 21.26 | 27.15 | 24.05 |

**FIT items of 80 mL and above, median APE (percent)**

| root | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| main | 124 | 8.53 | 9.05 | 9.53 | 8.70 | 7.72 | 6.93 |
| v3b_nom | 124 | 8.69 | 11.77 | 6.60 | 7.38 | 9.66 | 7.62 |

**FIT items below 10 mL, median APE (percent)**

| root | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| main | 79 | 146.36 | 158.93 | 157.13 | 157.60 | 158.44 | 164.45 |
| v3b_nom | 79 | 133.51 | 139.04 | 163.55 | 159.28 | 138.94 | 145.32 |

**FIT items, signed median of the found items (percent)**

| root | n found | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| main | 694 | 16.71 | 24.33 | 9.16 | 12.61 | 19.92 | 16.52 |
| v3b_nom | 691 | 18.09 | 26.41 | 15.15 | 17.60 | 22.36 | 19.07 |
<!-- end: big_bias -->

### 3.3 Validation plates

<!-- block: val -->
**Validation plates (95 plates, 381 items; iphone_v2, T2, the chain's masks)**

| arm | n | median APE | signed median | mean APE | p90 APE | share APE up to 10 % | median per-plate total APE | median per-plate signed total |
|---|---|---|---|---|---|---|---|---|
| R0 | 381 | 9.622 | 0.867 | 12.102 | 25.596 | 0.522 | 6.182 | 1.389 |
| CV | 381 | 10.293 | 6.976 | 14.308 | 31.661 | 0.488 | 7.269 | 5.773 |
| C2 | 381 | 10.243 | -7.345 | 11.793 | 22.383 | 0.493 | 7.401 | -7.096 |
| C1 | 381 | 7.782 | -4.026 | 10.630 | 22.651 | 0.591 | 5.256 | -3.759 |
| BL25 | 381 | 8.560 | 3.271 | 12.038 | 26.778 | 0.596 | 5.653 | 2.089 |
| BL50 | 381 | 7.198 | -0.281 | 10.689 | 23.687 | 0.640 | 4.331 | -0.850 |

**The same with plate s992241 left out (read-out of amendment A1; 94 plates, 377 items)**

| arm | n | median APE | signed median | median per-plate total APE |
|---|---|---|---|---|
| R0 | 377 | 9.375 | 0.893 | 6.343 |
| CV | 377 | 10.172 | 7.248 | 7.114 |
| C2 | 377 | 10.037 | -7.272 | 7.427 |
| C1 | 377 | 7.699 | -3.875 | 5.222 |
| BL25 | 377 | 8.480 | 3.340 | 5.649 |
| BL50 | 377 | 7.120 | -0.065 | 4.324 |
<!-- end: val -->

<!-- block: plates_val -->
**Validation plates, per-plate totals over all kept chain items: APE of the sum of all kept chain items against the sum of the true volumes of all scored items, median over plates (percent); intervals are scene clusters, [95 % interval]**

| plates | arm | n plates | median total APE | median signed total error | minus R0 | minus C2 |
|---|---|---|---|---|---|---|
| all | R0 | 95 | 6.2 [4.4, 7.4] | 1.4 |  | -1.2 [-3.3, +0.4] |
| all | CV | 95 | 7.3 [5.2, 10.8] | 5.8 |  |  |
| all | C2 | 95 | 7.4 [6.3, 8.9] | -7.1 | +1.2 [-0.4, +3.3] |  |
| all | C1 | 95 | 5.3 [4.2, 6.5] | -3.8 | -0.9 [-2.7, +1.4] | -2.1 [-3.3, -1.0] |
| all | BL25 | 95 | 5.7 [4.1, 7.4] | 2.1 |  |  |
| all | BL50 | 95 | 4.3 [4.0, 5.8] | -0.8 |  |  |
| carve plates | R0 | 72 | 5.5 [4.2, 7.2] | 3.1 |  | -1.8 [-3.5, +0.5] |
| carve plates | CV | 72 | 5.5 [4.2, 7.2] | 3.1 |  |  |
| carve plates | C2 | 72 | 7.3 [5.9, 8.4] | -7.0 | +1.8 [-0.5, +3.5] |  |
| carve plates | C1 | 72 | 5.3 [4.1, 6.7] | -4.1 | -0.2 [-2.4, +1.9] | -2.0 [-3.0, -0.9] |
| carve plates | BL25 | 72 | 4.6 [3.2, 6.5] | 1.0 |  |  |
| carve plates | BL50 | 72 | 4.0 [3.0, 5.8] | -1.7 |  |  |
| plane plates | R0 | 23 | 9.0 [3.4, 11.2] | -7.2 |  | +0.0 [+0.0, +0.0] |
| plane plates | CV | 23 | 17.7 [13.1, 21.6] | 16.4 |  |  |
| plane plates | C2 | 23 | 9.0 [3.4, 11.2] | -7.2 | +0.0 [+0.0, +0.0] |  |
| plane plates | C1 | 23 | 5.2 [3.0, 6.7] | -2.6 | -3.8 [-6.2, +2.1] | -3.8 [-6.2, +2.1] |
| plane plates | BL25 | 23 | 11.3 [7.4, 15.2] | 11.0 |  |  |
| plane plates | BL50 | 23 | 5.7 [4.2, 9.0] | 4.3 |  |  |
<!-- end: plates_val -->

<!-- block: extras_val -->
**Validation plates: missed items, extras and the share of the plate's volume in extras**

| arm | plates | scored items | missed items | missed share (percent) | extras | extras per plate | plates with an extra | extras volume share, mean over plates (percent) | extras volume share, pooled (percent) |
|---|---|---|---|---|---|---|---|---|---|
| R0 | 95 | 381 | 0 | 0.00 | 10 | 0.11 | 2 | 0.01 | 0.00 |
| CV | 95 | 381 | 0 | 0.00 | 10 | 0.11 | 2 | 0.52 | 0.10 |
| C2 | 95 | 381 | 0 | 0.00 | 10 | 0.11 | 2 | 0.00 | 0.00 |
| C1 | 95 | 381 | 0 | 0.00 | 10 | 0.11 | 2 | 0.12 | 0.07 |
| BL25 | 95 | 381 | 0 | 0.00 | 10 | 0.11 | 2 | 0.36 | 0.09 |
| BL50 | 95 | 381 | 0 | 0.00 | 10 | 0.11 | 2 | 0.22 | 0.08 |
<!-- end: extras_val -->

### 3.4 By true-volume band, gate path of the plate, plates with and without a missed item

The tables give the median APE of every arm, the signed median of the found items, and the differences C1 minus R0, C2 minus R0 and C1 minus C2 with family-clustered and scene-clustered intervals. The columns "plates" and "families" say how many plates and family units a row rests on. The rows "C1 - C2" show where C1 and C2 differ.

<!-- block: strata_band_main -->
**FIT items, first sealed set, iphone_v2, by true-volume band: rows**

| band | n | found | missed | plates | families |
|---|---|---|---|---|---|
| <10 | 79 | 78 | 1 | 68 | 2 |
| 10-20 | 273 | 273 | 0 | 159 | 6 |
| 20-40 | 131 | 131 | 0 | 102 | 6 |
| 40-80 | 88 | 88 | 0 | 74 | 4 |
| >=80 | 124 | 124 | 0 | 113 | 9 |

**FIT items, first sealed set, iphone_v2, by true-volume band: median APE (percent)**

| band | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| <10 | 79 | 146.4 | 158.9 | 157.1 | 157.6 | 158.4 | 164.5 |
| 10-20 | 273 | 25.1 | 29.2 | 16.8 | 20.4 | 26.0 | 23.9 |
| 20-40 | 131 | 19.4 | 25.7 | 11.7 | 13.4 | 20.4 | 17.3 |
| 40-80 | 88 | 17.1 | 28.3 | 13.1 | 13.6 | 22.3 | 18.1 |
| >=80 | 124 | 8.5 | 9.1 | 9.5 | 8.7 | 7.7 | 6.9 |

**FIT items, first sealed set, iphone_v2, by true-volume band: signed median of the found items (percent)**

| band | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| <10 | 79 | 147.9 | 160.2 | 160.5 | 159.7 | 160.1 | 165.1 |
| 10-20 | 273 | 21.0 | 28.6 | 14.4 | 17.4 | 24.4 | 20.8 |
| 20-40 | 131 | 17.9 | 25.7 | 7.7 | 11.7 | 20.1 | 16.4 |
| 40-80 | 88 | 11.2 | 20.8 | 4.9 | 8.6 | 17.3 | 12.8 |
| >=80 | 124 | 3.4 | 6.9 | -6.8 | -3.4 | 3.4 | -0.4 |

**FIT items, first sealed set, iphone_v2, by true-volume band: difference of the median APE in points, [95 % interval]**

| band | n | C1 - R0, family | C1 - R0, scene | C2 - R0, family | C2 - R0, scene | C1 - C2, family | C1 - C2, scene |
|---|---|---|---|---|---|---|---|
| <10 | 79 | +11.2 [-11.4, +15.1] | +11.2 [+1.1, +31.3] | +10.8 [-11.1, +17.3] | +10.8 [+0.0, +34.2] | +0.5 [-6.5, +0.5] | +0.5 [-13.4, +8.9] |
| 10-20 | 273 | -4.7 [-7.0, -1.0] | -4.7 [-7.3, -0.8] | -8.3 [-10.9, -3.2] | -8.3 [-10.7, -4.2] | +3.5 [+1.1, +4.5] | +3.5 [+1.7, +5.4] |
| 20-40 | 131 | -6.0 [-8.8, -2.4] | -6.0 [-9.4, -1.4] | -7.7 [-11.7, -4.9] | -7.7 [-12.1, -4.2] | +1.7 [-0.0, +3.9] | +1.7 [+0.3, +4.8] |
| 40-80 | 88 | -3.5 [-5.8, -1.2] | -3.5 [-8.4, +0.5] | -4.0 [-8.4, -0.7] | -4.0 [-11.0, -0.4] | +0.5 [-5.0, +3.5] | +0.5 [-0.7, +3.7] |
| >=80 | 124 | +0.2 [-4.6, +3.3] | +0.2 [-2.6, +2.0] | +1.0 [-3.9, +6.1] | +1.0 [-1.3, +3.3] | -0.8 [-3.4, +0.9] | -0.8 [-2.6, +0.1] |
<!-- end: strata_band_main -->

<!-- block: strata_path_main -->
**FIT items, first sealed set, iphone_v2, by gate path of the plate: rows**

| path | n | found | missed | plates | families |
|---|---|---|---|---|---|
| carve | 522 | 522 | 0 | 207 | 16 |
| plane | 173 | 172 | 1 | 63 | 15 |

**FIT items, first sealed set, iphone_v2, by gate path of the plate: median APE (percent)**

| path | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| carve | 522 | 23.3 | 23.3 | 15.1 | 16.6 | 20.3 | 18.3 |
| plane | 173 | 15.3 | 34.3 | 15.3 | 18.8 | 27.0 | 21.6 |

**FIT items, first sealed set, iphone_v2, by gate path of the plate: signed median of the found items (percent)**

| path | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| carve | 522 | 20.7 | 20.7 | 11.0 | 13.8 | 18.2 | 16.3 |
| plane | 173 | 5.6 | 31.7 | 5.6 | 11.4 | 24.3 | 17.5 |

**FIT items, first sealed set, iphone_v2, by gate path of the plate: difference of the median APE in points, [95 % interval]**

| path | n | C1 - R0, family | C1 - R0, scene | C2 - R0, family | C2 - R0, scene | C1 - C2, family | C1 - C2, scene |
|---|---|---|---|---|---|---|---|
| carve | 522 | -6.7 [-9.9, -2.2] | -6.7 [-9.4, -3.9] | -8.3 [-12.2, -1.3] | -8.3 [-11.4, -4.8] | +1.5 [-1.4, +3.1] | +1.5 [+0.3, +2.5] |
| plane | 173 | +3.6 [-0.9, +6.0] | +3.6 [+0.6, +6.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +3.6 [-0.9, +6.0] | +3.6 [+0.6, +6.0] |
<!-- end: strata_path_main -->

<!-- block: strata_missed_main -->
**FIT items, first sealed set, iphone_v2, by plates with and without a missed item: rows**

| plate_missed | n | found | missed | plates | families |
|---|---|---|---|---|---|
| plate with a missed item | 3 | 2 | 1 | 1 | 3 |
| plate without a missed item | 692 | 692 | 0 | 269 | 16 |

**FIT items, first sealed set, iphone_v2, by plates with and without a missed item: median APE (percent)**

| plate_missed | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| plate with a missed item | 3 | 13.8 | 85.6 | 13.8 | 27.5 | 63.7 | 44.5 |
| plate without a missed item | 692 | 20.8 | 26.7 | 15.1 | 17.0 | 22.7 | 19.0 |

**FIT items, first sealed set, iphone_v2, by plates with and without a missed item: signed median of the found items (percent)**

| plate_missed | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| plate with a missed item | 3 | -0.7 | 57.4 | -0.7 | 11.4 | 40.3 | 25.0 |
| plate without a missed item | 692 | 16.8 | 24.0 | 9.2 | 12.6 | 19.9 | 16.5 |

**FIT items, first sealed set, iphone_v2, by plates with and without a missed item: difference of the median APE in points, [95 % interval]**

| plate_missed | n | C1 - R0, family | C1 - R0, scene | C2 - R0, family | C2 - R0, scene | C1 - C2, family | C1 - C2, scene |
|---|---|---|---|---|---|---|---|
| plate with a missed item | 3 | +13.7 [-9.2, +15.0] | +13.7 [+13.7, +13.7] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +13.7 [-9.2, +15.0] | +13.7 [+13.7, +13.7] |
| plate without a missed item | 692 | -3.8 [-6.6, -1.4] | -3.8 [-6.3, -1.8] | -5.7 [-9.5, -0.8] | -5.7 [-8.5, -3.4] | +1.9 [-1.2, +3.4] | +1.9 [+0.9, +2.8] |
<!-- end: strata_missed_main -->

<!-- block: strata_band_v3b_nom -->
**FIT items, first sealed set, lidar_v3b nominal, by true-volume band: rows**

| band | n | found | missed | plates | families |
|---|---|---|---|---|---|
| <10 | 79 | 78 | 1 | 68 | 2 |
| 10-20 | 273 | 270 | 3 | 159 | 6 |
| 20-40 | 131 | 131 | 0 | 102 | 6 |
| 40-80 | 88 | 88 | 0 | 74 | 4 |
| >=80 | 124 | 124 | 0 | 113 | 9 |

**FIT items, first sealed set, lidar_v3b nominal, by true-volume band: median APE (percent)**

| band | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| <10 | 79 | 133.5 | 139.0 | 163.5 | 159.3 | 138.9 | 145.3 |
| 10-20 | 273 | 27.2 | 36.9 | 22.7 | 24.4 | 31.7 | 28.0 |
| 20-40 | 131 | 22.3 | 31.3 | 18.9 | 20.1 | 26.4 | 23.4 |
| 40-80 | 88 | 20.4 | 30.3 | 15.9 | 19.6 | 26.1 | 22.8 |
| >=80 | 124 | 8.7 | 11.8 | 6.6 | 7.4 | 9.7 | 7.6 |

**FIT items, first sealed set, lidar_v3b nominal, by true-volume band: signed median of the found items (percent)**

| band | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| <10 | 79 | 134.2 | 139.4 | 166.8 | 159.7 | 139.1 | 147.1 |
| 10-20 | 273 | 20.9 | 31.0 | 20.7 | 23.4 | 27.9 | 25.0 |
| 20-40 | 131 | 18.5 | 26.1 | 15.2 | 17.8 | 21.9 | 19.4 |
| 40-80 | 88 | 12.0 | 22.6 | 8.5 | 11.3 | 18.0 | 14.8 |
| >=80 | 124 | 5.8 | 8.8 | 1.6 | 2.8 | 7.3 | 4.4 |

**FIT items, first sealed set, lidar_v3b nominal, by true-volume band: difference of the median APE in points, [95 % interval]**

| band | n | C1 - R0, family | C1 - R0, scene | C2 - R0, family | C2 - R0, scene | C1 - C2, family | C1 - C2, scene |
|---|---|---|---|---|---|---|---|
| <10 | 79 | +25.8 [-11.5, +25.8] | +25.8 [-6.1, +47.4] | +30.0 [-18.0, +35.3] | +30.0 [+0.0, +64.4] | -4.3 [-16.8, +6.5] | -4.3 [-29.9, +4.3] |
| 10-20 | 273 | -2.8 [-5.3, +3.2] | -2.8 [-6.3, +1.4] | -4.5 [-7.4, +0.2] | -4.5 [-8.3, -0.2] | +1.7 [-2.3, +3.9] | +1.7 [-1.1, +4.0] |
| 20-40 | 131 | -2.2 [-8.4, +3.9] | -2.2 [-7.1, +1.2] | -3.3 [-11.0, +0.3] | -3.3 [-9.3, +0.2] | +1.2 [+0.3, +4.8] | +1.2 [-1.2, +4.6] |
| 40-80 | 88 | -0.8 [-11.3, +3.1] | -0.8 [-6.5, +2.8] | -4.4 [-11.5, -1.1] | -4.4 [-10.0, -0.5] | +3.6 [-4.1, +6.2] | +3.6 [+0.1, +5.4] |
| >=80 | 124 | -1.3 [-4.1, +0.3] | -1.3 [-4.1, +0.4] | -2.1 [-5.4, -0.0] | -2.1 [-5.2, -0.0] | +0.8 [-0.6, +2.2] | +0.8 [-1.0, +2.1] |
<!-- end: strata_band_v3b_nom -->

<!-- block: strata_path_v3b_nom -->
**FIT items, first sealed set, lidar_v3b nominal, by gate path of the plate: rows**

| path | n | found | missed | plates | families |
|---|---|---|---|---|---|
| carve | 487 | 484 | 3 | 194 | 16 |
| plane | 208 | 207 | 1 | 76 | 15 |

**FIT items, first sealed set, lidar_v3b nominal, by gate path of the plate: median APE (percent)**

| path | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| carve | 487 | 26.3 | 26.3 | 19.4 | 20.6 | 24.4 | 22.3 |
| plane | 208 | 18.3 | 40.9 | 18.3 | 22.3 | 33.7 | 27.7 |

**FIT items, first sealed set, lidar_v3b nominal, by gate path of the plate: signed median of the found items (percent)**

| path | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| carve | 487 | 20.4 | 20.4 | 16.4 | 17.1 | 18.0 | 17.4 |
| plane | 208 | 12.1 | 36.2 | 12.1 | 18.1 | 30.2 | 24.0 |

**FIT items, first sealed set, lidar_v3b nominal, by gate path of the plate: difference of the median APE in points, [95 % interval]**

| path | n | C1 - R0, family | C1 - R0, scene | C2 - R0, family | C2 - R0, scene | C1 - C2, family | C1 - C2, scene |
|---|---|---|---|---|---|---|---|
| carve | 487 | -5.8 [-9.4, -2.0] | -5.8 [-8.7, -2.9] | -6.9 [-11.2, -2.1] | -6.9 [-10.7, -3.5] | +1.2 [-2.0, +3.1] | +1.2 [-0.6, +2.8] |
| plane | 208 | +4.0 [+1.0, +7.0] | +4.0 [+1.7, +6.1] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +4.0 [+1.0, +7.0] | +4.0 [+1.7, +6.1] |
<!-- end: strata_path_v3b_nom -->

<!-- block: strata_missed_v3b_nom -->
**FIT items, first sealed set, lidar_v3b nominal, by plates with and without a missed item: rows**

| plate_missed | n | found | missed | plates | families |
|---|---|---|---|---|---|
| plate with a missed item | 10 | 6 | 4 | 2 | 6 |
| plate without a missed item | 685 | 685 | 0 | 268 | 16 |

**FIT items, first sealed set, lidar_v3b nominal, by plates with and without a missed item: median APE (percent)**

| plate_missed | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| plate with a missed item | 10 | 40.5 | 46.3 | 33.8 | 33.4 | 39.7 | 35.8 |
| plate without a missed item | 685 | 22.8 | 31.1 | 18.9 | 21.1 | 27.1 | 24.0 |

**FIT items, first sealed set, lidar_v3b nominal, by plates with and without a missed item: signed median of the found items (percent)**

| plate_missed | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| plate with a missed item | 10 | 3.1 | 23.8 | -9.0 | -3.8 | 11.1 | 1.8 |
| plate without a missed item | 685 | 18.1 | 26.4 | 15.2 | 17.9 | 22.8 | 19.1 |

**FIT items, first sealed set, lidar_v3b nominal, by plates with and without a missed item: difference of the median APE in points, [95 % interval]**

| plate_missed | n | C1 - R0, family | C1 - R0, scene | C2 - R0, family | C2 - R0, scene | C1 - C2, family | C1 - C2, scene |
|---|---|---|---|---|---|---|---|
| plate with a missed item | 10 | -7.1 [-11.0, +9.4] | -7.1 [-11.0, -3.3] | -6.7 [-14.1, +1.0] | -6.7 [-9.1, +0.0] | -0.4 [-9.7, +8.6] | -0.4 [-9.7, +1.1] |
| plate without a missed item | 685 | -1.7 [-5.1, +0.6] | -1.7 [-4.2, +0.0] | -3.9 [-7.1, -1.1] | -3.9 [-6.8, -1.9] | +2.1 [-0.1, +3.2] | +2.1 [+0.8, +3.4] |
<!-- end: strata_missed_v3b_nom -->

<!-- block: strata_band_val -->
**Validation plates, by true-volume band: rows**

| band | n | found | missed | plates | families |
|---|---|---|---|---|---|
| 10-20 | 46 | 46 | 0 | 41 | 2 |
| 20-40 | 201 | 201 | 0 | 86 | 4 |
| 40-80 | 70 | 70 | 0 | 51 | 4 |
| >=80 | 64 | 64 | 0 | 51 | 4 |

**Validation plates, by true-volume band: median APE (percent)**

| band | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| 10-20 | 46 | 21.1 | 25.4 | 15.9 | 18.9 | 22.3 | 19.6 |
| 20-40 | 201 | 9.9 | 10.4 | 9.9 | 8.1 | 8.5 | 7.9 |
| 40-80 | 70 | 8.5 | 10.7 | 9.1 | 6.0 | 7.5 | 5.2 |
| >=80 | 64 | 6.9 | 6.4 | 10.7 | 7.7 | 5.4 | 6.0 |

**Validation plates, by true-volume band: signed median of the found items (percent)**

| band | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| 10-20 | 46 | 15.5 | 19.7 | 6.7 | 12.2 | 17.1 | 14.5 |
| 20-40 | 201 | 1.1 | 7.0 | -7.3 | -3.7 | 3.4 | 0.0 |
| 40-80 | 70 | 0.1 | 8.1 | -8.3 | -4.3 | 4.9 | 0.6 |
| >=80 | 64 | -3.2 | 0.9 | -10.5 | -7.3 | -1.6 | -4.1 |

**Validation plates, by true-volume band: difference of the median APE in points, [95 % interval]**

| band | n | C1 - R0, family | C1 - R0, scene | C2 - R0, family | C2 - R0, scene | C1 - C2, family | C1 - C2, scene |
|---|---|---|---|---|---|---|---|
| 10-20 | 46 | -2.2 [-8.7, -1.7] | -2.2 [-11.0, +3.3] | -5.2 [-9.3, -3.1] | -5.2 [-13.6, +2.2] | +3.0 [-0.4, +3.0] | +3.0 [-0.8, +5.1] |
| 20-40 | 201 | -1.9 [-3.8, -0.8] | -1.9 [-3.5, +0.3] | +0.0 [-3.6, +2.1] | +0.0 [-2.0, +2.4] | -1.9 [-3.2, -0.0] | -1.9 [-2.9, -0.6] |
| 40-80 | 70 | -2.5 [-3.8, +1.6] | -2.5 [-5.4, +0.8] | +0.6 [-1.5, +2.5] | +0.6 [-2.1, +4.0] | -3.1 [-4.0, +0.7] | -3.1 [-4.6, -1.3] |
| >=80 | 64 | +0.8 [-0.9, +3.5] | +0.8 [-1.3, +3.5] | +3.7 [+0.6, +6.7] | +3.7 [+1.7, +6.0] | -2.9 [-3.6, -1.5] | -2.9 [-4.3, -1.1] |
<!-- end: strata_band_val -->

<!-- block: strata_path_val -->
**Validation plates, by gate path of the plate: rows**

| path | n | found | missed | plates | families |
|---|---|---|---|---|---|
| carve | 285 | 285 | 0 | 72 | 5 |
| plane | 96 | 96 | 0 | 23 | 5 |

**Validation plates, by gate path of the plate: median APE (percent)**

| path | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| carve | 285 | 8.6 | 8.6 | 9.5 | 7.8 | 7.6 | 7.3 |
| plane | 96 | 11.9 | 19.6 | 11.9 | 7.5 | 12.4 | 6.9 |

**Validation plates, by gate path of the plate: signed median of the found items (percent)**

| path | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| carve | 285 | 4.1 | 4.1 | -6.9 | -4.2 | 0.8 | -2.0 |
| plane | 96 | -8.8 | 17.2 | -8.8 | -3.2 | 10.0 | 3.3 |

**Validation plates, by gate path of the plate: difference of the median APE in points, [95 % interval]**

| path | n | C1 - R0, family | C1 - R0, scene | C2 - R0, family | C2 - R0, scene | C1 - C2, family | C1 - C2, scene |
|---|---|---|---|---|---|---|---|
| carve | 285 | -0.8 [-2.7, +0.3] | -0.8 [-2.5, +1.2] | +1.0 [-1.3, +2.8] | +1.0 [-1.1, +2.9] | -1.8 [-2.5, -1.0] | -1.8 [-2.5, -0.9] |
| plane | 96 | -4.3 [-5.6, -1.6] | -4.3 [-6.0, -1.7] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | -4.3 [-5.6, -1.6] | -4.3 [-6.0, -1.7] |
<!-- end: strata_path_val -->

<!-- block: strata_missed_val -->
**Validation plates, by plates with and without a missed item: rows**

| plate_missed | n | found | missed | plates | families |
|---|---|---|---|---|---|
| plate without a missed item | 381 | 381 | 0 | 95 | 5 |

**Validation plates, by plates with and without a missed item: median APE (percent)**

| plate_missed | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| plate without a missed item | 381 | 9.6 | 10.3 | 10.2 | 7.8 | 8.6 | 7.2 |

**Validation plates, by plates with and without a missed item: signed median of the found items (percent)**

| plate_missed | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| plate without a missed item | 381 | 0.9 | 7.0 | -7.3 | -4.0 | 3.3 | -0.3 |

**Validation plates, by plates with and without a missed item: difference of the median APE in points, [95 % interval]**

| plate_missed | n | C1 - R0, family | C1 - R0, scene | C2 - R0, family | C2 - R0, scene | C1 - C2, family | C1 - C2, scene |
|---|---|---|---|---|---|---|---|
| plate without a missed item | 381 | -1.8 [-2.6, -0.7] | -1.8 [-3.1, -0.2] | +0.6 [-0.9, +2.2] | +0.6 [-0.7, +2.1] | -2.5 [-3.3, -1.4] | -2.5 [-3.1, -1.6] |
<!-- end: strata_missed_val -->

### 3.5 All arms, one table per statistic

<!-- block: cells -->
**FIT items and validation plates: rows**

| unit | n | found | missed | plates | families |
|---|---|---|---|---|---|
| FIT_main | 695 | 694 | 1 | 270 | 16 |
| FIT_v3b_nom | 695 | 691 | 4 | 270 | 16 |
| VAL | 381 | 381 | 0 | 95 | 5 |

**FIT items and validation plates: median APE (percent)**

| unit | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| FIT_main | 695 | 20.8 | 26.8 | 15.1 | 17.0 | 22.7 | 19.0 |
| FIT_v3b_nom | 695 | 23.3 | 31.5 | 19.0 | 21.3 | 27.2 | 24.0 |
| VAL | 381 | 9.6 | 10.3 | 10.2 | 7.8 | 8.6 | 7.2 |

**FIT items and validation plates: signed median of the found items (percent)**

| unit | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| FIT_main | 695 | 16.7 | 24.3 | 9.2 | 12.6 | 19.9 | 16.5 |
| FIT_v3b_nom | 695 | 18.1 | 26.4 | 15.2 | 17.6 | 22.4 | 19.1 |
| VAL | 381 | 0.9 | 7.0 | -7.3 | -4.0 | 3.3 | -0.3 |

**FIT items and validation plates: mean APE (percent)**

| unit | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| FIT_main | 695 | 40.4 | 45.9 | 37.3 | 38.1 | 42.5 | 39.9 |
| FIT_v3b_nom | 695 | 43.7 | 50.8 | 42.4 | 43.0 | 47.5 | 44.9 |
| VAL | 381 | 12.1 | 14.3 | 11.8 | 10.6 | 12.0 | 10.7 |

**FIT items and validation plates: p90 of the APE (percent)**

| unit | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| FIT_main | 695 | 85.0 | 94.8 | 85.6 | 81.9 | 87.6 | 84.8 |
| FIT_v3b_nom | 695 | 95.2 | 100.0 | 100.0 | 99.8 | 99.9 | 98.2 |
| VAL | 381 | 25.6 | 31.7 | 22.4 | 22.7 | 26.8 | 23.7 |

**FIT items and validation plates: share of items with APE up to 10 percent**

| unit | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| FIT_main | 695 | 0.283 | 0.230 | 0.344 | 0.322 | 0.269 | 0.309 |
| FIT_v3b_nom | 695 | 0.249 | 0.178 | 0.304 | 0.269 | 0.214 | 0.229 |
| VAL | 381 | 0.522 | 0.488 | 0.493 | 0.591 | 0.596 | 0.640 |

**FIT items and validation plates: difference of the median APE in points, [95 % interval]**

| unit | n | C1 - R0, family | C1 - R0, scene | C2 - R0, family | C2 - R0, scene | C1 - C2, family | C1 - C2, scene |
|---|---|---|---|---|---|---|---|
| FIT_main | 695 | -3.8 [-6.6, -1.4] | -3.8 [-6.2, -1.7] | -5.7 [-9.5, -0.7] | -5.7 [-8.5, -3.3] | +1.9 [-1.2, +3.5] | +1.9 [+0.9, +2.9] |
| FIT_v3b_nom | 695 | -2.1 [-5.2, +0.5] | -2.1 [-4.5, -0.1] | -4.3 [-7.2, -1.2] | -4.3 [-6.9, -1.9] | +2.2 [-0.2, +3.2] | +2.2 [+0.7, +3.3] |
| VAL | 381 | -1.8 [-2.6, -0.7] | -1.8 [-3.1, -0.2] | +0.6 [-0.9, +2.2] | +0.6 [-0.7, +2.1] | -2.5 [-3.3, -1.4] | -2.5 [-3.1, -1.6] |
<!-- end: cells -->

### 3.6 Expectations of 0.8 against what came out

<!-- block: expectations -->
**Expectations of 0.8 against what came out (read mechanically as written in section 1)**

| expectation of 0.8 | what came out | held or failed |
|---|---|---|
| The identity gate passes with at most 1 % of the plates of any root left out. | identity gate passed; plates left out: val 0 of 95, main 0 of 285, v3b_nom 0 of 285 | held |
| The masks cost little: for every arm the median APE with the chain's masks is within 1.5 points of the true-mask value on `main` and validation, and 1 to 3.5 points worse on `v3b_nom`. | chain minus true masks, median APE (points): val: R0 +0.43, CV -0.16, C2 +0.83, C1 +0.23; main: R0 -0.17, CV -0.32, C2 -0.03, C1 +0.07; v3b_nom: R0 +2.72, CV +5.00, C2 +2.97, C1 +2.34 | failed |
| score(C1) - score(R0) is between -3.5 and -0.5 and its interval excludes 0; score(C2) - score(R0) is between -6.5 and -2.5 and its interval excludes 0. | score(C1) minus score(R0) -2.05 [-5.24, +0.38], the interval does not exclude 0; score(C2) minus score(R0) -4.30 [-7.10, -1.24], the interval excludes 0 (family clusters) | failed |
| C1 fails condition 4 under `lidar_v3b` and passes conditions 1, 2, 3 and 5. C2 passes all five; its validation margin is the thinnest (true masks: 9.42 against 9.19). | C1: condition 4 under lidar_v3b passes; conditions 1, 2, 3, 5 do not all pass (failing: condition 1). C2: failing conditions 3, 5. Margins of C2 (points): condition 1 1.24, 2 0.38, 3 -0.00, 4 2.94, 5 -0.22; margin of C1 on condition 2 2.84 | failed |
| C2 is better than C1 on the FIT items (by 1 to 3.5 points) and worse on validation (by 1 to 2.5 points). | score(C1) minus score(C2) +2.25 (C2 better by that many points on the FIT items); median APE on the validation plates C2 minus C1 +2.46 | held |
<!-- end: expectations -->

## 4. The cost of the masks

For the found items that have a row in stage 1's file, the tables give the median APE with the chain's masks and with the true masks, their difference, the median of the paired differences, and the share of pairs where the chain is worse. The first sealed set is shown on its FIT items; the HOLD items are in section 5.

<!-- block: cost_val -->
**Cost of the masks, validation plates (iphone_v2): median APE with the chain's masks and with the true masks on the same found items, and the cost (points; intervals: family clusters, then scene clusters)**

| band | arm | n | chain | true masks | difference of medians | (scene clusters) | median of paired differences | share of pairs with the chain worse |
|---|---|---|---|---|---|---|---|---|
| 10-20 | R0 | 46 | 21.14 | 19.14 | +2.00 [-4.22, +4.19] | +2.00 [-3.60, +5.96] | -0.30 | 0.41 |
| 10-20 | CV | 46 | 25.39 | 24.84 | +0.56 [-0.43, +4.56] | +0.56 [-3.23, +7.45] | -0.18 | 0.46 |
| 10-20 | C2 | 46 | 15.91 | 15.48 | +0.43 [-0.66, +0.82] | +0.43 [-1.92, +4.97] | 0.24 | 0.59 |
| 10-20 | C1 | 46 | 18.94 | 18.40 | +0.54 [-1.06, +1.80] | +0.54 [-2.42, +3.95] | 0.03 | 0.50 |
| 20-40 | R0 | 201 | 9.92 | 9.40 | +0.51 [-0.09, +2.03] | +0.51 [-0.68, +1.64] | 0.06 | 0.52 |
| 20-40 | CV | 201 | 10.38 | 10.45 | -0.08 [-1.56, +1.53] | -0.08 [-0.98, +1.36] | -0.14 | 0.48 |
| 20-40 | C2 | 201 | 9.92 | 9.19 | +0.73 [-0.62, +1.00] | +0.73 [-0.56, +1.84] | 0.39 | 0.62 |
| 20-40 | C1 | 201 | 8.06 | 7.47 | +0.59 [-0.52, +0.94] | +0.59 [-0.30, +1.70] | 0.42 | 0.63 |
| 40-80 | R0 | 70 | 8.52 | 7.67 | +0.86 [-1.35, +2.02] | +0.86 [-0.97, +2.30] | 0.02 | 0.53 |
| 40-80 | CV | 70 | 10.69 | 10.00 | +0.68 [-2.22, +2.42] | +0.68 [-2.12, +3.26] | 0.07 | 0.51 |
| 40-80 | C2 | 70 | 9.08 | 8.32 | +0.75 [-1.15, +1.44] | +0.75 [-0.23, +1.70] | 0.27 | 0.61 |
| 40-80 | C1 | 70 | 5.98 | 5.36 | +0.61 [-0.92, +1.20] | +0.61 [-0.87, +1.14] | 0.48 | 0.61 |
| >=80 | R0 | 64 | 6.92 | 7.07 | -0.15 [-1.32, +0.93] | -0.15 [-1.68, +0.92] | 0.36 | 0.56 |
| >=80 | CV | 64 | 6.38 | 7.02 | -0.64 [-1.32, +0.93] | -0.64 [-1.64, +0.89] | -0.34 | 0.44 |
| >=80 | C2 | 64 | 10.66 | 9.92 | +0.74 [-0.17, +1.56] | +0.74 [-0.04, +2.24] | 0.77 | 0.72 |
| >=80 | C1 | 64 | 7.73 | 6.34 | +1.39 [-0.38, +2.41] | +1.39 [+0.17, +2.45] | 0.90 | 0.70 |
| all | R0 | 381 | 9.62 | 9.19 | +0.43 [+0.08, +0.98] | +0.43 [-0.36, +1.30] | 0.04 | 0.51 |
| all | CV | 381 | 10.29 | 10.45 | -0.16 [-0.68, +1.17] | -0.16 [-0.94, +1.02] | -0.21 | 0.48 |
| all | C2 | 381 | 10.24 | 9.42 | +0.83 [+0.16, +1.24] | +0.83 [+0.07, +1.48] | 0.50 | 0.63 |
| all | C1 | 381 | 7.78 | 7.55 | +0.23 [-0.19, +0.94] | +0.23 [-0.28, +1.11] | 0.48 | 0.62 |
<!-- end: cost_val -->

<!-- block: cost_main -->
**Cost of the masks, first sealed set, iphone_v2 (FIT items): median APE with the chain's masks and with the true masks on the same found items, and the cost (points; intervals: family clusters, then scene clusters)**

| band | arm | n | chain | true masks | difference of medians | (scene clusters) | median of paired differences | share of pairs with the chain worse |
|---|---|---|---|---|---|---|---|---|
| <10 | R0 | 78 | 147.87 | 159.73 | -11.86 [-12.27, +6.37] | -11.86 [-24.50, +11.98] | -4.79 | 0.26 |
| <10 | CV | 78 | 160.16 | 164.12 | -3.96 [-10.00, +0.03] | -3.96 [-28.83, +13.46] | -5.31 | 0.23 |
| <10 | C2 | 78 | 160.52 | 164.60 | -4.08 [-8.48, +3.77] | -4.08 [-17.53, +10.49] | -3.44 | 0.37 |
| <10 | C1 | 78 | 159.70 | 164.54 | -4.84 [-8.49, +3.88] | -4.84 [-20.79, +14.71] | -2.78 | 0.35 |
| 10-20 | R0 | 273 | 25.09 | 24.37 | +0.73 [-2.46, +3.24] | +0.73 [-1.67, +2.50] | -0.93 | 0.37 |
| 10-20 | CV | 273 | 29.16 | 30.38 | -1.22 [-6.27, +0.00] | -1.22 [-3.50, +0.49] | -1.48 | 0.32 |
| 10-20 | C2 | 273 | 16.83 | 17.73 | -0.90 [-1.64, +2.22] | -0.90 [-1.91, +1.76] | -0.17 | 0.46 |
| 10-20 | C1 | 273 | 20.37 | 20.98 | -0.60 [-2.26, +1.93] | -0.60 [-2.15, +1.77] | -0.60 | 0.40 |
| 20-40 | R0 | 131 | 19.37 | 20.80 | -1.43 [-3.65, +3.50] | -1.43 [-4.26, +1.41] | -0.46 | 0.44 |
| 20-40 | CV | 131 | 25.68 | 28.22 | -2.53 [-6.32, -0.29] | -2.53 [-7.17, +0.36] | -1.01 | 0.33 |
| 20-40 | C2 | 131 | 11.66 | 13.92 | -2.26 [-3.09, +0.26] | -2.26 [-3.62, -0.09] | -0.00 | 0.50 |
| 20-40 | C1 | 131 | 13.37 | 17.39 | -4.02 [-4.65, +0.32] | -4.02 [-5.70, -0.03] | -0.50 | 0.40 |
| 40-80 | R0 | 88 | 17.11 | 16.24 | +0.88 [-5.63, +7.00] | +0.88 [-4.20, +6.25] | -0.51 | 0.42 |
| 40-80 | CV | 88 | 28.29 | 25.74 | +2.55 [-2.63, +20.60] | +2.55 [-1.89, +7.81] | -0.51 | 0.42 |
| 40-80 | C2 | 88 | 13.12 | 9.92 | +3.20 [-1.75, +5.51] | +3.20 [-0.04, +4.49] | 0.18 | 0.57 |
| 40-80 | C1 | 88 | 13.64 | 12.41 | +1.24 [-1.10, +6.90] | +1.24 [-0.79, +4.60] | -0.09 | 0.48 |
| >=80 | R0 | 124 | 8.53 | 9.38 | -0.85 [-2.76, +0.50] | -0.85 [-2.32, +0.88] | -0.41 | 0.40 |
| >=80 | CV | 124 | 9.05 | 10.75 | -1.70 [-3.74, +0.67] | -1.70 [-3.73, +0.32] | -0.71 | 0.32 |
| >=80 | C2 | 124 | 9.53 | 8.23 | +1.31 [-0.03, +2.82] | +1.31 [+0.35, +2.84] | 0.77 | 0.62 |
| >=80 | C1 | 124 | 8.70 | 7.19 | +1.52 [-0.80, +2.19] | +1.52 [-0.23, +2.52] | 0.45 | 0.55 |
| all | R0 | 694 | 20.73 | 20.91 | -0.19 [-1.88, +3.11] | -0.19 [-1.59, +1.66] | -0.76 | 0.38 |
| all | CV | 694 | 26.75 | 27.06 | -0.31 [-2.75, +1.57] | -0.31 [-1.98, +1.16] | -1.21 | 0.33 |
| all | C2 | 694 | 15.07 | 15.10 | -0.03 [-0.83, +2.99] | -0.03 [-0.80, +0.60] | 0.00 | 0.50 |
| all | C1 | 694 | 16.96 | 16.89 | +0.07 [-1.16, +2.73] | +0.07 [-0.78, +1.57] | -0.42 | 0.43 |
<!-- end: cost_main -->

<!-- block: cost_v3b_nom -->
**Cost of the masks, first sealed set, lidar_v3b nominal (FIT items): median APE with the chain's masks and with the true masks on the same found items, and the cost (points; intervals: family clusters, then scene clusters)**

| band | arm | n | chain | true masks | difference of medians | (scene clusters) | median of paired differences | share of pairs with the chain worse |
|---|---|---|---|---|---|---|---|---|
| <10 | R0 | 78 | 134.17 | 138.46 | -4.29 [-4.29, +22.30] | -4.29 [-21.82, +49.16] | 7.01 | 0.62 |
| <10 | CV | 78 | 139.40 | 142.14 | -2.74 [-3.41, +25.05] | -2.74 [-19.03, +50.25] | 7.01 | 0.59 |
| <10 | C2 | 78 | 166.82 | 158.96 | +7.85 [-1.52, +14.07] | +7.85 [-23.14, +30.87] | 5.13 | 0.68 |
| <10 | C1 | 78 | 159.71 | 151.62 | +8.10 [+2.61, +8.28] | +8.10 [-11.23, +27.67] | 6.70 | 0.65 |
| 10-20 | R0 | 270 | 26.45 | 25.29 | +1.17 [-1.37, +5.66] | +1.17 [-2.01, +6.03] | 1.65 | 0.58 |
| 10-20 | CV | 270 | 35.88 | 31.59 | +4.28 [-0.01, +6.56] | +4.28 [+0.37, +8.63] | 2.56 | 0.61 |
| 10-20 | C2 | 270 | 22.50 | 21.69 | +0.82 [-0.74, +5.13] | +0.82 [-1.05, +4.78] | 1.40 | 0.61 |
| 10-20 | C1 | 270 | 24.20 | 21.98 | +2.22 [-1.40, +6.09] | +2.22 [-0.04, +5.09] | 1.76 | 0.61 |
| 20-40 | R0 | 131 | 22.26 | 21.10 | +1.16 [-0.81, +4.96] | +1.16 [-1.63, +5.98] | 1.18 | 0.62 |
| 20-40 | CV | 131 | 31.30 | 25.78 | +5.51 [+0.91, +8.02] | +5.51 [+0.22, +8.59] | 2.00 | 0.67 |
| 20-40 | C2 | 131 | 18.95 | 16.44 | +2.50 [-2.53, +5.42] | +2.50 [-1.30, +5.43] | 0.92 | 0.63 |
| 20-40 | C1 | 131 | 20.11 | 19.35 | +0.75 [-0.49, +4.97] | +0.75 [-1.45, +4.13] | 1.37 | 0.66 |
| 40-80 | R0 | 88 | 20.36 | 13.79 | +6.58 [-8.67, +17.29] | +6.58 [+2.43, +12.99] | 1.34 | 0.61 |
| 40-80 | CV | 88 | 30.32 | 21.80 | +8.52 [-8.67, +17.46] | +8.52 [+1.72, +17.14] | 1.70 | 0.62 |
| 40-80 | C2 | 88 | 15.95 | 11.91 | +4.04 [-1.88, +15.93] | +4.04 [+0.98, +7.04] | 0.32 | 0.53 |
| 40-80 | C1 | 88 | 19.59 | 14.12 | +5.47 [+0.74, +10.28] | +5.47 [+1.39, +8.77] | 0.31 | 0.56 |
| >=80 | R0 | 124 | 8.69 | 8.49 | +0.20 [-0.57, +3.73] | +0.20 [-1.11, +3.06] | 0.52 | 0.56 |
| >=80 | CV | 124 | 11.77 | 10.66 | +1.11 [-3.52, +3.14] | +1.11 [-3.08, +3.06] | 0.89 | 0.59 |
| >=80 | C2 | 124 | 6.60 | 6.16 | +0.44 [-1.11, +3.62] | +0.44 [-1.07, +2.23] | 0.67 | 0.58 |
| >=80 | C1 | 124 | 7.38 | 6.38 | +1.00 [-0.71, +3.53] | +1.00 [-0.48, +2.73] | 0.67 | 0.59 |
| all | R0 | 691 | 23.10 | 20.55 | +2.55 [+0.83, +6.33] | +2.55 [+0.75, +4.91] | 1.46 | 0.59 |
| all | CV | 691 | 31.10 | 26.24 | +4.86 [+1.90, +7.55] | +4.86 [+2.22, +7.36] | 1.91 | 0.62 |
| all | C2 | 691 | 18.95 | 16.14 | +2.80 [+0.65, +5.47] | +2.80 [+1.25, +4.44] | 1.13 | 0.61 |
| all | C1 | 691 | 20.90 | 18.87 | +2.03 [+0.57, +5.59] | +2.03 [+0.81, +3.95] | 1.42 | 0.61 |
<!-- end: cost_v3b_nom -->
