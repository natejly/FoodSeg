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
