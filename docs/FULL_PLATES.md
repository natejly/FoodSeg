# FULL_PLATES: the owner's blend carried from single foods to full plates (track MAIN/fullplates)

Section 0 is the planner's text (`DECL_STAGE1.md`, sha256 070a8eed147814fa7fc899805202a5b37baa37098e5a7032e81774a9416c0cbe), inserted verbatim before any computation.

## 0. Declaration (planner's text of 2026-12-06 19:30 CST, written before any blend volume of a plate item was computed)

### 0.1 Question

The owner chose the volume estimator for single foods himself (`docs/VOL_DIAL.md`, amendment A7): C1 = BL|w0.75, log V = 0.75 log F(V_plane) + 0.25 log F(V_carve), F(v) = max(v, 1 mL). The goal of the project is full plates (several foods on one plate). C1 has never been scored on plates, and guard G4 of `docs/VOL_DIAL.md` 0.7 (validation plates) was registered and never run. This stage answers one question: **does C1 carry over from single foods to full plates when the masks are the true ones**, so that the estimator alone is tested and segmentation plays no part. It is arithmetic over item rows that already exist (0.2). No scan is run and no sealed set is touched (nothing of CONFIRM-2, nothing of the held-out single-food TEST).

Use of the answer: it decides which volume arm is named as primary in the pre-registration of the second sealed plate set (CONFIRM-2). This stage itself makes no claim. Every plate set used here has been looked at by earlier studies (`docs/SIZE_POLICY.md`, `docs/CONFIRM_ANATOMY.md`), so every number of this stage is development evidence, to be confirmed or refuted on CONFIRM-2.

### 0.2 Rows (existing; nothing is re-run)

`/home/nate/data/foodseg_main/sizepolicy/collect/ACD_items.csv` (4880 rows) and `B_items.csv` (1588 rows): one row per scored ground-truth item and cell; ground-truth masks, oracle names, rung B (shipped poses with the shipped in-run refinement), learned correction off. Columns: `dual_v_stock` (Vs, the shipped gate's choice), `dual_v_carve` (Vc, forced carve), `dual_v_plane` (Vp, plane closing with the underside correction), `true_vol_ml` (Vt). The rows were produced by track MAIN/sizepolicy (commit f2190034) and identity-gated against the published ground-truth-mask arms (`docs/SIZE_POLICY.md` section 2).

Sets and cells as in `docs/SIZE_POLICY.md` 0.3: A = the first sealed set, spent (285 plates; A_T0_ip, A_T2_ip, A_T2_v3b); B = the train development set (B_T0_ip, B_T2_ip, B_T0_v3b, B_T2_v3b); C = the validation plates (95; C_T2_ip and the repeat captures C_R2_ip, C_R3_ip); D = the older development plates (21; D_T0_ip, D_T2_ip). FIT rows = A outside the 11 HOLD families of `docs/SIZE_POLICY.md` 0.4, plus B. The HOLD rule of 0.4 is kept: no HOLD item enters the decision of 0.6; the HOLD items are scored once, after the decision record is committed, under the label "families not used for the decision".

The worker copies the columns this stage uses into `results/fullplates/stage1/rows_slim.csv.gz` (with the sha256 of both source files), so that the stage can be re-derived from the repository.

### 0.3 Arms (no parameter is fitted on plates)

* R0 = Vs (the shipped gate; the reference).
* CV = Vc (forced carve).
* C2 = Vp (plane closing).
* **C1 = exp(0.75 ln F(Vp) + 0.25 ln F(Vc))**, F(v) = max(v, 1 mL); computed with `eval.voldial_r2a.log_blend`, the function that defined C1, not with a re-implementation.
* Read-outs without a decision: BL|w0.25 and BL|w0.5 (same function); P4 of `docs/SIZE_POLICY.md` 0.5 with the deployed parameters of `results/sizepolicy/deployed_params.json`, on the sets C and D only (it was fitted on the FIT rows).

R0, CV and C2 are scored unfloored, as in `docs/VOL_DIAL.md`. The capture of the frozen plate configuration is T2 (`docs/LOW_RING.md`); T0 is reported as a read-out wherever a T0 cell exists.

### 0.4 Metrics

Per item: APE = 100 |V / Vt - 1|, signed = 100 (V / Vt - 1). Per cell and arm: median APE (headline), signed median, mean APE, p90, share of items with APE <= 10 %. Per plate: total-volume APE = 100 |sum V / sum Vt - 1| over the scored items of the plate, and its signed version (median over plates); this is the error that reaches the calories of the plate. Strata: true-volume bands [0, 10), [10, 20), [20, 40), [40, 80), [80, inf) mL; the gate path of the plate (`dual_path_plane`); items with and without a neighbour (`f_x_n_nbr` > 0).

Intervals: as `docs/SIZE_POLICY.md` 0.7 and with its code: 95 % percentile bootstrap, B = 10 000, family clusters (seed 20261204) and scene clusters (seed 20261205), the same draws for every arm, so that differences are paired. For every paired interval that decides something in 0.6 the worker also reports at how many of 100 other seeds (20270001 to 20270100) the interval excludes 0.

### 0.5 Identity gate (before any C1 number)

The script must first reproduce, from the same rows and to the printed precision, the published numbers of `docs/SIZE_POLICY.md` for P0 and P1: the validation table (`results/sizepolicy/validation_overall.csv`: 9.19 / +2.40 and 9.42 / -6.74), the FIT table by band (`fit_by_band.csv`), the selection scores of P0 and P1 (16.90 and 12.70) and the paired interval of P1 minus P0 (-4.20 [-5.74, -2.20], family clusters). P0 and P1 are floored there (F(Vs), F(Vp)); the worker reports whether the floor changes any of these numbers. If a number is not reproduced the stage stops and reports, and no C1 number is computed.

### 0.6 Questions and the decision rule

**Q1, the registered guard G4** (`docs/VOL_DIAL.md` 0.7, the rule as written there): on the validation plates (C_T2_ip) the median APE of C1 must not be worse than R0's by more than 1.0 point; otherwise C1 is declared "single-food mode only".

**Q2, the decision.** Score of an arm = the larger of its median APEs on the T2 FIT rows under `iphone_v2` (A_T2_ip without HOLD, B_T2_ip) and under `lidar_v3b` nominal (A_T2_v3b without HOLD, B_T2_v3b). This is the score of `docs/SIZE_POLICY.md` 0.8 without a leave-one-out, since nothing is fitted. **C1 carries over to plates** if all four conditions hold:

1. score(C1) - score(R0) has a family-clustered 95 % interval whose upper end is below 0;
2. G4 passes (Q1);
3. items of 80 mL and above, T2 FIT rows: the median APE of C1 is not worse than R0's by more than 1.0 point under either sensor model;
4. bias: under each sensor model, |signed median of C1| on the T2 FIT rows is not larger than |signed median of R0| on the same rows.

If C1 carries over, the pre-registration of CONFIRM-2 names C1 as the primary volume arm against R0. If it does not, R0 stays the primary arm and C1 enters as a secondary arm, with the failing condition named.

Two departures from `docs/SIZE_POLICY.md` 0.8, stated before the numbers exist:

* Condition 4 replaces the absolute bound of guard 4 there (signed median within +-5 %). Reason: the absolute bound rejected plane closing although the shipped gate itself is further from 0 on the same rows. A candidate does not have to be unbiased when the reference is not; it has to be no more biased. The verdict of the absolute bound is reported next to condition 4.
* The real-cell guard (guard 3 there, G3 of `docs/VOL_DIAL.md`) is not a condition. Its outcome for C1 is already known and is unfavourable: on the four real item-scan cells (2 scans) C1 reads 6.3 / 0.7 / 9.6 / 8.7 % against the gate's 9.2 / 2.4 / 1.3 / 0.5 %, worse than the gate by more than 2 points on two cells (`docs/VOL_DIAL.md` A7). The owner chose C1 knowing this, and decided on 2026-12-06 that no further real data are collected. The guard therefore cannot decide anything here; it is a limit that every report of C1 must state: **the only weighed real foods do not support the blend over the shipped gate.**

**Q3, read-outs (no decision).** Where C1 gains and loses against R0 and C2: by size band, gate path and neighbours; the per-plate total; T0 against T2; the sets C and D; BL|w0.25, BL|w0.5 and P4. Repeat captures: for the plates with three captures (C_T2_ip, C_R2_ip, C_R3_ip), the median over items of the largest absolute log-ratio between two captures of the same item, per arm (how far the estimate moves between scans of the same plate).

**Q4, read-out on the small items (no arm is built here).** Hypothesis H-layer: the over-estimate of small items is a layer of roughly constant thickness on the item, not a factor. Read-out: the equivalent thickness d = 10 (V - Vt) / A in mm, with A = `f_footprint_cm2`, per size band, sensor model and arm (C2, CV), median and quartiles, on the T2 FIT rows; the same split by whether the dish offset sits at its 5 mm floor (`f_sl_dish_dz_mm` = 5.0). If d is about constant across the bands while the relative error falls with size, H-layer is supported and the next stage looks for where the layer comes from (support height, mask edge, fusion). If d grows with size, the error is closer to a factor.

### 0.7 What the planner already knows, and expects

Known before this stage (from `docs/SIZE_POLICY.md` and `docs/CONFIRM_ANATOMY.md`, same rows): validation plates P0 9.19 (signed +2.40), P1 9.42 (-6.74), P4 7.55 (-1.86); FIT T2 scores P0 16.90 and P1 12.70; FIT by band under `iphone_v2`: P0 140.8 / 23.1 / 17.3 / 10.5 / 8.6 and P1 160.2 / 16.2 / 12.7 / 9.5 / 8.4. No blend with a fixed weight has been computed on any plate row.

Expectations, written down so that they can fail:

(a) G4 passes: C1 between 7.5 and 9.5 on the validation plates, signed median between -6 and -2.
(b) score(C1) between 12.0 and 14.5; the difference to R0 between -4.9 and -2.4, with an interval that excludes 0.
(c) Below 10 mL C1 is no better than R0 (both above 100 %).
(d) At 80 mL and above C1 is within 1 point of R0.
(e) Condition 4 holds (the signed median of C1 is nearer 0 than R0's), while the absolute +-5 bound fails under at least one sensor model.
(f) H-layer: no number is predicted for d; the planner expects it to be roughly constant between 10 and 80 mL.

### 0.8 Limits known before the run

Ground-truth masks: this is the estimator's ceiling on plates, not the pipeline as it runs; the chain's own masks need a re-run of the volume stage on the cluster. The validation plates hold no item below 10 mL, so G4 cannot test the small-item regime, and the FIT rows hold few thin items (three of the five thin families are HOLD). Simulated scenes only. On plates whose gate refused carving, C1 uses a forced carve outside the gate's own domain; the path split of Q3 shows what that does.
