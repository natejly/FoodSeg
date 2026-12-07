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

## 1. Identity gate

The declaration (`0.5`) asks for one check before any C1 number: the script reproduces, from the same rows, the published numbers of P0 and P1 of `docs/SIZE_POLICY.md`. Those numbers are the validation table, the FIT table by band, the selection scores of P0 and P1, and the paired interval of P1 minus P0 under family clusters. P0 and P1 are floored in the published tables; R0 and C2 are not. The last lines of the identity block say whether the floor changes any compared number. The identity record (`results/fullplates/stage1/identity.json`) was committed before any C1 number was computed.

### Rows

The rows are read from `results/fullplates/stage1/rows_slim.csv.gz`; the two source files and their checksums are named in `results/fullplates/stage1/SOURCES.json`. Items of the HOLD families are counted and not scored in sections 1 to 3. The counts per cell equal the inventory table and the counts of the published run.

<!-- block: rows -->
| cell | collected | HOLD-family items (not used) | usable | plates | families |
|---|---|---|---|---|---|
| A_T0_ip | 1209 | 514 | 695 | 270 | 16 |
| A_T2_ip | 1208 | 513 | 695 | 270 | 16 |
| A_T2_v3b | 1207 | 512 | 695 | 270 | 16 |
| B_T0_ip | 397 | 0 | 397 | 118 | 29 |
| B_T2_ip | 397 | 0 | 397 | 118 | 29 |
| B_T0_v3b | 397 | 0 | 397 | 118 | 29 |
| B_T2_v3b | 397 | 0 | 397 | 118 | 29 |
| C_T2_ip | 381 | 0 | 381 | 95 | 5 |
| C_R2_ip | 371 | 0 | 371 | 93 | 5 |
| C_R3_ip | 372 | 0 | 372 | 93 | 5 |
| D_T0_ip | 66 | 1 | 65 | 21 | 21 |
| D_T2_ip | 66 | 1 | 65 | 21 | 21 |

Rows collected 6468; items of the HOLD families 1541 (counted, not scored before the HOLD stage); usable rows outside HOLD 4927; FIT rows 3673 in 45 families; unusable rows dropped 0.
<!-- end: rows -->

### Published numbers reproduced

The headline rows are the numbers named in the declaration. Every compared number is in `identity.json`.

<!-- block: identity -->
| table | key | column | published | recomputed | equal | floor changes it |
|---|---|---|---|---|---|---|
| validation_overall.csv | T2/ip/P0 | median_ape | 9.1935 | 9.1935 | yes | no |
| validation_overall.csv | T2/ip/P0 | median_signed | 2.3979 | 2.3979 | yes | no |
| validation_overall.csv | T2/ip/P1 | median_ape | 9.4162 | 9.4162 | yes | no |
| validation_overall.csv | T2/ip/P1 | median_signed | -6.7447 | -6.7447 | yes | no |
| scores.csv | P0 | score | 16.9020 | 16.9020 | yes | no |
| scores.csv | P0 | d_P0 | 0.0000 | 0.0000 | yes | no |
| scores.csv | P0 | d_P0_fam_lo | 0.0000 | 0.0000 | yes | no |
| scores.csv | P0 | d_P0_fam_hi | 0.0000 | 0.0000 | yes | no |
| scores.csv | P1 | score | 12.7036 | 12.7036 | yes | no |
| scores.csv | P1 | d_P0 | -4.1984 | -4.1984 | yes | no |
| scores.csv | P1 | d_P0_fam_lo | -5.7366 | -5.7366 | yes | no |
| scores.csv | P1 | d_P0_fam_hi | -2.2007 | -2.2007 | yes | no |

Required numbers compared (validation table, FIT table by band, scores, paired interval): 460; equal to 1e-9: 460; equal at the two printed decimals: 460.
Extra numbers compared (other published tables of P0 and P1, P4 on the validation plates): 408; equal to 1e-9: 408.
FIT rows: 3673; the hash of the FIT rows equals the published hash: yes; usable and HOLD rows per cell equal the published counts: yes.
Identity gate passed: yes.

Rows below 1 mL among all rows: Vs 1, Vc 2, Vp 0. The 1 mL floor changes 6 of the 868 compared numbers.

| table | key | column | floored (published) | unfloored |
|---|---|---|---|---|
| fit_by_band.csv | T2/v3b/<10/P0 | mean_ape | 138.7924 | 138.9110 |
| fit_by_band.csv | T2/v3b/<10/P0 | mean_signed | 128.0744 | 127.9558 |
| fit_by_path.csv | T2/v3b/carve/P0 | mean_ape | 31.7690 | 31.7826 |
| fit_by_path.csv | T2/v3b/carve/P0 | mean_signed | 20.7941 | 20.7805 |
| fit_by_capture.csv | T2/v3b/P0 | mean_ape | 31.3887 | 31.3983 |
| fit_by_capture.csv | T2/v3b/P0 | mean_signed | 20.2787 | 20.2692 |
<!-- end: identity -->

## 2. Results

Arms. R0 is the stock volume of the shipped gate, CV the forced carve, C2 plane closing; all three are scored unfloored. C1 is the blend with the weight of the declaration on the plane volume, computed with `eval.voldial_r2a.log_blend`. BL25 and BL50 are the same function with the other weights; P4 uses the deployed parameters of `results/sizepolicy/deployed_params.json` and appears for the sets C and D only. APE is the absolute percentage error of an item. A difference of two arms is the median APE of the first minus that of the second, in points, with the percentile interval over draws shared by the arms; a negative difference means that the first arm is better. Family clusters and scene clusters use the two seeds of `docs/SIZE_POLICY.md` `0.7`. The tables show numbers; they are development evidence on plates that earlier studies have looked at.

### Q1: guard G4 on the validation plates

G4 is the rule of `docs/VOL_DIAL.md` `0.7` as written there: on the validation plates the median APE of C1 must not be worse than that of R0 by more than the limit. None of the validation items belongs to a HOLD family.

<!-- block: q1_validation -->
**Validation plates (C_T2_ip, iphone_v2, T2), items outside the HOLD families**

| arm | n | median APE | signed median | mean APE | p90 APE | share APE up to 10 % |
|---|---|---|---|---|---|---|
| R0 | 381 | 9.194 | 2.398 | 11.824 | 24.672 | 0.535 |
| CV | 381 | 10.451 | 7.772 | 13.573 | 31.108 | 0.491 |
| C2 | 381 | 9.416 | -6.745 | 10.955 | 20.515 | 0.528 |
| C1 | 381 | 7.549 | -2.795 | 9.545 | 19.677 | 0.630 |
| BL25 | 381 | 7.981 | 4.581 | 11.081 | 23.739 | 0.575 |
| BL50 | 381 | 6.541 | 0.548 | 9.553 | 20.150 | 0.672 |
| P4 | 381 | 7.550 | -1.858 | 9.652 | 20.272 | 0.619 |

**C1 minus R0 and C1 minus C2, difference of the median APE in points, [95 % interval]**

| unit | n | C1 - R0, family | C1 - R0, scene | C1 - C2, family | C1 - C2, scene |
|---|---|---|---|---|---|
| C_T2_ip | 381 | -1.6 [-2.5, -0.6] | -1.6 [-3.3, +0.1] | -1.9 [-3.1, -0.9] | -1.9 [-2.8, -1.1] |

G4: median APE of C1 minus median APE of R0 on the validation plates = -1.645 points (C1 7.549, R0 9.194; limit 1.0): pass.
<!-- end: q1_validation -->

### Q2: score, large items, small items, bias

The score of an arm is the larger of its median APEs on the T2 FIT rows under iphone_v2 and under lidar_v3b nominal. Nothing is fitted, so there is no leave-one-out. The first table gives the scores with intervals under both cluster kinds, the second the paired differences of scores. The lines under them give how often the interval of condition 1 excludes zero at the other seeds of the declaration. The last block gives the median APE of the largest band and of the smallest band, and the signed medians, on the T2 FIT rows of each sensor model.

<!-- block: q2_score -->
**Score = the larger of the median APEs on T2 FIT rows under iphone_v2 and under lidar_v3b nominal (no fit); 95 % intervals, B = 10000**

| arm | T2 iphone_v2 | T2 lidar_v3b | score | score, family clusters | score, scene clusters |
|---|---|---|---|---|---|
| R0 | 15.07 | 16.90 | 16.90 | 16.90 [13.14, 21.34] | 16.90 [15.61, 18.74] |
| CV | 20.72 | 21.99 | 21.99 | 21.99 [17.76, 27.40] | 21.99 [20.62, 24.33] |
| C2 | 12.49 | 12.70 | 12.70 | 12.70 [9.84, 17.03] | 12.70 [11.81, 14.09] |
| C1 | 12.17 | 14.10 | 14.10 | 14.10 [10.19, 19.33] | 14.10 [12.87, 15.66] |
| BL25 | 17.05 | 18.46 | 18.46 | 18.46 [14.51, 23.30] | 18.46 [17.39, 20.38] |
| BL50 | 13.86 | 15.85 | 15.85 | 15.85 [11.91, 21.27] | 15.85 [14.66, 17.64] |

**Paired differences of the score (points; negative = the first arm is better)**

| difference of scores | family clusters | scene clusters |
|---|---|---|
| C1 minus R0 | -2.80 [-4.10, -1.31] | -2.80 [-4.30, -1.47] |
| C1 minus C2 | +1.40 [-0.58, +2.58] | +1.40 [+0.42, +2.27] |
| C2 minus R0 | -4.20 [-5.74, -2.20] | -4.20 [-5.62, -2.92] |
| CV minus R0 | +5.09 [+3.75, +6.94] | +5.09 [+3.67, +7.03] |
| BL25 minus R0 | +1.56 [+0.39, +3.05] | +1.56 [+0.35, +2.97] |
| BL50 minus R0 | -1.05 [-2.42, +0.62] | -1.05 [-2.41, +0.23] |
| C1 minus CV | -7.89 [-9.84, -6.40] | -7.89 [-9.78, -6.52] |

Condition 1 interval (C1 minus R0, family clusters, seed 20261204): -2.80 [-4.10, -1.31].
At the 100 other seeds (20270001 to 20270100), family clusters: the upper end is below 0 at 100 of 100; the interval excludes 0 at 100 of 100 (upper ends between -1.40 and -1.29, lower ends between -4.16 and -4.05).
At the same seeds, scene clusters (read-out, decides nothing): the upper end is below 0 at 100 of 100; the interval excludes 0 at 100 of 100.
<!-- end: q2_score -->

<!-- block: q2_big_bias -->
**Items of 80 mL and above, T2 FIT rows: median APE (percent)**

| sensor | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| iphone_v2 | 253 | 8.59 | 10.50 | 8.38 | 6.61 | 7.70 | 6.44 |
| lidar_v3b | 253 | 8.09 | 10.46 | 6.21 | 6.00 | 8.54 | 7.49 |

**Items below 10 mL, T2 FIT rows: median APE (percent)**

| sensor | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| iphone_v2 | 88 | 140.80 | 157.27 | 160.20 | 157.00 | 160.18 | 157.54 |
| lidar_v3b | 88 | 101.69 | 120.85 | 143.18 | 134.21 | 128.53 | 131.50 |

**All T2 FIT rows: signed median (percent)**

| sensor | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| iphone_v2 | 1092 | 12.95 | 19.78 | 4.05 | 7.54 | 15.66 | 11.48 |
| lidar_v3b | 1092 | 9.52 | 17.21 | 6.86 | 8.89 | 14.17 | 11.36 |
<!-- end: q2_big_bias -->

### Q3: where C1 gains and loses against R0 and C2

Each split gives three tables: the median APE per arm, the signed median per arm, and the paired differences of C1 with R0 and with C2 under both cluster kinds. The strata are the true-volume band, the gate path of the plate, and items with or without a neighbour. The T2 capture is the capture of the frozen plate configuration; T0 is a read-out.

**By true-volume band, T2 FIT rows, iphone_v2**

<!-- block: q3_band_T2_ip -->
**T2 FIT rows, iphone_v2, by true-volume band: median APE (percent)**

| band | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| <10 | 88 | 140.8 | 157.3 | 160.2 | 157.0 | 160.2 | 157.5 |
| 10-20 | 325 | 23.1 | 28.7 | 16.2 | 19.4 | 25.2 | 21.9 |
| 20-40 | 220 | 17.3 | 24.9 | 12.7 | 14.4 | 20.8 | 17.3 |
| 40-80 | 206 | 10.5 | 14.6 | 9.5 | 8.7 | 10.7 | 9.0 |
| >=80 | 253 | 8.6 | 10.5 | 8.4 | 6.6 | 7.7 | 6.4 |

**T2 FIT rows, iphone_v2, by true-volume band: signed median (percent)**

| band | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| <10 | 88 | 140.8 | 157.3 | 160.2 | 157.0 | 160.2 | 157.5 |
| 10-20 | 325 | 20.0 | 28.4 | 14.5 | 17.3 | 24.2 | 19.6 |
| 20-40 | 220 | 16.0 | 24.9 | 6.8 | 11.2 | 20.6 | 16.2 |
| 40-80 | 206 | 6.7 | 14.1 | -3.0 | 2.4 | 9.9 | 6.2 |
| >=80 | 253 | 3.7 | 10.1 | -6.0 | -2.4 | 6.1 | 1.5 |

**T2 FIT rows, iphone_v2, by true-volume band: C1 minus R0 and C1 minus C2, difference of the median APE in points, [95 % interval]**

| band | n | C1 - R0, family | C1 - R0, scene | C1 - C2, family | C1 - C2, scene |
|---|---|---|---|---|---|
| <10 | 88 | +16.2 [-8.9, +24.2] | +16.2 [-1.9, +31.9] | -3.2 [-7.0, +1.8] | -3.2 [-14.0, +7.8] |
| 10-20 | 325 | -3.7 [-5.9, -0.5] | -3.7 [-5.9, -1.3] | +3.2 [+1.0, +4.2] | +3.2 [+1.9, +4.5] |
| 20-40 | 220 | -3.0 [-5.8, +0.0] | -3.0 [-6.0, +0.0] | +1.7 [-0.6, +4.3] | +1.7 [-0.2, +4.0] |
| 40-80 | 206 | -1.8 [-3.7, +0.8] | -1.8 [-3.7, +0.7] | -0.8 [-2.6, +2.3] | -0.8 [-1.7, +0.2] |
| >=80 | 253 | -2.0 [-4.7, +0.4] | -2.0 [-3.5, -0.7] | -1.8 [-2.8, -0.5] | -1.8 [-2.5, -1.0] |
<!-- end: q3_band_T2_ip -->

**By true-volume band, T2 FIT rows, lidar_v3b**

<!-- block: q3_band_T2_v3b -->
**T2 FIT rows, lidar_v3b, by true-volume band: median APE (percent)**

| band | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| <10 | 88 | 101.7 | 120.8 | 143.2 | 134.2 | 128.5 | 131.5 |
| 10-20 | 325 | 24.9 | 30.7 | 19.1 | 21.1 | 26.6 | 23.4 |
| 20-40 | 220 | 19.0 | 24.2 | 14.2 | 16.4 | 21.4 | 18.9 |
| 40-80 | 206 | 13.1 | 17.7 | 10.3 | 11.5 | 14.9 | 12.8 |
| >=80 | 253 | 8.1 | 10.5 | 6.2 | 6.0 | 8.5 | 7.5 |

**T2 FIT rows, lidar_v3b, by true-volume band: signed median (percent)**

| band | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| <10 | 88 | 101.7 | 120.8 | 143.2 | 134.2 | 128.5 | 131.5 |
| 10-20 | 325 | 16.2 | 23.6 | 15.2 | 17.3 | 20.6 | 18.8 |
| 20-40 | 220 | 12.9 | 20.4 | 10.4 | 12.9 | 18.0 | 15.2 |
| 40-80 | 206 | 4.5 | 13.8 | 1.5 | 4.2 | 10.2 | 7.1 |
| >=80 | 253 | 2.7 | 8.6 | -1.1 | 0.8 | 5.6 | 2.6 |

**T2 FIT rows, lidar_v3b, by true-volume band: C1 minus R0 and C1 minus C2, difference of the median APE in points, [95 % interval]**

| band | n | C1 - R0, family | C1 - R0, scene | C1 - C2, family | C1 - C2, scene |
|---|---|---|---|---|---|
| <10 | 88 | +32.5 [-11.3, +41.7] | +32.5 [-5.0, +62.7] | -9.0 [-29.9, +10.2] | -9.0 [-36.8, +4.7] |
| 10-20 | 325 | -3.8 [-7.8, +0.1] | -3.8 [-7.0, -0.8] | +2.0 [-0.5, +3.9] | +2.0 [-0.2, +3.4] |
| 20-40 | 220 | -2.6 [-6.2, +1.5] | -2.6 [-5.4, +1.1] | +2.2 [+0.8, +3.9] | +2.2 [+0.6, +4.6] |
| 40-80 | 206 | -1.7 [-5.9, +0.8] | -1.7 [-4.7, +0.5] | +1.2 [-0.7, +2.9] | +1.2 [-0.6, +2.4] |
| >=80 | 253 | -2.1 [-3.5, -1.1] | -2.1 [-3.4, -1.1] | -0.2 [-1.2, +0.6] | -0.2 [-1.2, +0.5] |
<!-- end: q3_band_T2_v3b -->

**By true-volume band, T0 FIT rows, iphone_v2 (read-out)**

<!-- block: q3_band_T0_ip -->
**T0 FIT rows, iphone_v2, by true-volume band: median APE (percent)**

| band | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| <10 | 88 | 169.6 | 183.0 | 163.5 | 172.7 | 178.2 | 174.3 |
| 10-20 | 325 | 31.1 | 35.6 | 19.5 | 23.4 | 30.8 | 26.3 |
| 20-40 | 220 | 24.0 | 28.7 | 12.4 | 14.9 | 23.8 | 20.1 |
| 40-80 | 206 | 15.9 | 19.3 | 9.5 | 8.3 | 14.7 | 10.2 |
| >=80 | 253 | 10.6 | 12.7 | 7.8 | 5.8 | 8.6 | 5.5 |

**T0 FIT rows, iphone_v2, by true-volume band: signed median (percent)**

| band | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| <10 | 88 | 169.6 | 183.0 | 163.5 | 172.7 | 178.2 | 174.3 |
| 10-20 | 325 | 30.7 | 35.2 | 16.2 | 20.6 | 29.5 | 25.0 |
| 20-40 | 220 | 23.8 | 28.7 | 8.4 | 12.9 | 23.4 | 18.8 |
| 40-80 | 206 | 15.9 | 19.3 | 1.4 | 5.5 | 14.7 | 10.0 |
| >=80 | 253 | 9.5 | 12.4 | -4.1 | -0.4 | 8.1 | 3.7 |

**T0 FIT rows, iphone_v2, by true-volume band: C1 minus R0 and C1 minus C2, difference of the median APE in points, [95 % interval]**

| band | n | C1 - R0, family | C1 - R0, scene | C1 - C2, family | C1 - C2, scene |
|---|---|---|---|---|---|
| <10 | 88 | +3.1 [-9.4, +5.5] | +3.1 [-18.9, +15.2] | +9.2 [-1.3, +11.3] | +9.2 [-0.6, +15.7] |
| 10-20 | 325 | -7.7 [-12.1, -3.1] | -7.7 [-10.9, -5.0] | +4.0 [+1.8, +5.3] | +4.0 [+2.3, +5.1] |
| 20-40 | 220 | -9.1 [-14.4, -5.5] | -9.1 [-13.4, -5.5] | +2.5 [-0.4, +5.2] | +2.5 [+0.6, +4.1] |
| 40-80 | 206 | -7.6 [-8.8, -5.0] | -7.6 [-9.3, -5.0] | -1.2 [-3.1, +3.2] | -1.2 [-2.3, +1.0] |
| >=80 | 253 | -4.8 [-7.8, -1.8] | -4.8 [-6.7, -3.0] | -2.0 [-3.0, -0.8] | -2.0 [-2.7, -1.1] |
<!-- end: q3_band_T0_ip -->

**By gate path of the plate, T2 FIT rows**

<!-- block: q3_path_T2_ip -->
**T2 FIT rows, iphone_v2, by gate path of the plate: median APE (percent)**

| path | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| carve | 795 | 16.8 | 16.8 | 12.4 | 12.0 | 14.5 | 12.8 |
| plane | 297 | 12.7 | 31.3 | 12.7 | 12.5 | 23.5 | 17.0 |

**T2 FIT rows, iphone_v2, by gate path of the plate: signed median (percent)**

| path | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| carve | 795 | 16.0 | 16.0 | 5.5 | 8.2 | 12.8 | 10.2 |
| plane | 297 | 0.7 | 30.0 | 0.7 | 6.6 | 22.2 | 14.5 |

**T2 FIT rows, iphone_v2, by gate path of the plate: C1 minus R0 and C1 minus C2, difference of the median APE in points, [95 % interval]**

| path | n | C1 - R0, family | C1 - R0, scene | C1 - C2, family | C1 - C2, scene |
|---|---|---|---|---|---|
| carve | 795 | -4.8 [-7.0, -2.3] | -4.8 [-6.5, -3.2] | -0.5 [-1.4, +1.5] | -0.5 [-1.2, +0.6] |
| plane | 297 | -0.2 [-2.5, +3.1] | -0.2 [-1.9, +2.0] | -0.2 [-2.5, +3.1] | -0.2 [-1.9, +2.0] |
<!-- end: q3_path_T2_ip -->

<!-- block: q3_path_T2_v3b -->
**T2 FIT rows, lidar_v3b, by gate path of the plate: median APE (percent)**

| path | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| carve | 767 | 18.9 | 18.9 | 12.3 | 13.0 | 16.4 | 14.8 |
| plane | 325 | 14.1 | 33.8 | 14.1 | 16.9 | 27.8 | 21.9 |

**T2 FIT rows, lidar_v3b, by gate path of the plate: signed median (percent)**

| path | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| carve | 767 | 11.3 | 11.3 | 7.5 | 8.1 | 9.7 | 9.1 |
| plane | 325 | 5.5 | 31.1 | 5.5 | 10.4 | 23.0 | 16.7 |

**T2 FIT rows, lidar_v3b, by gate path of the plate: C1 minus R0 and C1 minus C2, difference of the median APE in points, [95 % interval]**

| path | n | C1 - R0, family | C1 - R0, scene | C1 - C2, family | C1 - C2, scene |
|---|---|---|---|---|---|
| carve | 767 | -5.9 [-7.5, -3.2] | -5.9 [-7.2, -3.8] | +0.7 [-0.1, +1.9] | +0.7 [+0.0, +1.5] |
| plane | 325 | +2.8 [+1.0, +5.3] | +2.8 [+1.1, +5.2] | +2.8 [+1.0, +5.3] | +2.8 [+1.1, +5.2] |
<!-- end: q3_path_T2_v3b -->

**By neighbours, T2 FIT rows**

<!-- block: q3_nbr_T2_ip -->
**T2 FIT rows, iphone_v2, by neighbours: median APE (percent)**

| nbr | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| alone | 181 | 16.4 | 25.6 | 13.5 | 13.6 | 20.8 | 16.7 |
| with neighbour | 911 | 14.8 | 20.2 | 12.3 | 11.9 | 16.5 | 13.4 |

**T2 FIT rows, iphone_v2, by neighbours: signed median (percent)**

| nbr | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| alone | 181 | 15.3 | 24.5 | 7.3 | 11.2 | 19.6 | 16.2 |
| with neighbour | 911 | 12.5 | 19.2 | 3.4 | 6.6 | 14.9 | 10.5 |

**T2 FIT rows, iphone_v2, by neighbours: C1 minus R0 and C1 minus C2, difference of the median APE in points, [95 % interval]**

| nbr | n | C1 - R0, family | C1 - R0, scene | C1 - C2, family | C1 - C2, scene |
|---|---|---|---|---|---|
| alone | 181 | -2.8 [-6.8, -0.4] | -2.8 [-6.2, -0.4] | +0.0 [-1.6, +3.2] | +0.0 [-1.4, +2.2] |
| with neighbour | 911 | -3.0 [-4.5, -1.8] | -3.0 [-4.4, -1.9] | -0.4 [-1.8, +1.6] | -0.4 [-1.3, +0.5] |
<!-- end: q3_nbr_T2_ip -->

<!-- block: q3_nbr_T2_v3b -->
**T2 FIT rows, lidar_v3b, by neighbours: median APE (percent)**

| nbr | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| alone | 224 | 19.3 | 25.5 | 14.5 | 16.4 | 22.2 | 18.3 |
| with neighbour | 868 | 16.4 | 21.2 | 12.4 | 13.6 | 18.1 | 15.4 |

**T2 FIT rows, lidar_v3b, by neighbours: signed median (percent)**

| nbr | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| alone | 224 | 11.8 | 21.5 | 11.6 | 11.6 | 18.7 | 14.9 |
| with neighbour | 868 | 8.8 | 16.5 | 6.3 | 7.8 | 13.5 | 10.8 |

**T2 FIT rows, lidar_v3b, by neighbours: C1 minus R0 and C1 minus C2, difference of the median APE in points, [95 % interval]**

| nbr | n | C1 - R0, family | C1 - R0, scene | C1 - C2, family | C1 - C2, scene |
|---|---|---|---|---|---|
| alone | 224 | -2.9 [-7.2, +0.3] | -2.9 [-6.9, -0.2] | +1.9 [-0.2, +3.3] | +1.9 [-0.4, +3.8] |
| with neighbour | 868 | -2.8 [-4.0, -1.0] | -2.8 [-4.0, -1.3] | +1.2 [+0.5, +2.6] | +1.2 [+0.6, +2.3] |
<!-- end: q3_nbr_T2_v3b -->

**Cells of the sets A and B (T0 against T2, both sensor models)**

<!-- block: q3_cells_AB -->
**Cells of the sets A and B: rows**

| unit | n | plates | families |
|---|---|---|---|
| A_T0_ip | 695 | 270 | 16 |
| A_T2_ip | 695 | 270 | 16 |
| A_T2_v3b | 695 | 270 | 16 |
| B_T0_ip | 397 | 118 | 29 |
| B_T2_ip | 397 | 118 | 29 |
| B_T0_v3b | 397 | 118 | 29 |
| B_T2_v3b | 397 | 118 | 29 |

**Cells of the sets A and B: median APE (percent)**

| unit | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| A_T0_ip | 695 | 28.6 | 33.0 | 16.9 | 19.8 | 28.3 | 23.8 |
| A_T2_ip | 695 | 20.9 | 27.1 | 15.1 | 16.9 | 22.6 | 19.1 |
| A_T2_v3b | 695 | 20.6 | 26.5 | 16.0 | 18.9 | 22.9 | 20.9 |
| B_T0_ip | 397 | 13.4 | 16.1 | 8.5 | 6.9 | 11.2 | 7.9 |
| B_T2_ip | 397 | 10.7 | 13.2 | 9.3 | 8.4 | 10.0 | 8.2 |
| B_T0_v3b | 397 | 13.7 | 16.3 | 7.8 | 8.2 | 12.9 | 9.9 |
| B_T2_v3b | 397 | 13.1 | 17.0 | 8.9 | 9.0 | 13.8 | 10.9 |

**Cells of the sets A and B: signed median (percent)**

| unit | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| A_T0_ip | 695 | 28.2 | 32.9 | 14.8 | 19.0 | 28.2 | 23.4 |
| A_T2_ip | 695 | 19.1 | 26.8 | 11.0 | 14.6 | 22.1 | 18.3 |
| A_T2_v3b | 695 | 15.1 | 22.5 | 13.7 | 15.7 | 19.8 | 17.9 |
| B_T0_ip | 397 | 12.7 | 15.3 | -2.2 | 1.7 | 10.6 | 5.9 |
| B_T2_ip | 397 | 5.0 | 12.6 | -4.6 | -0.7 | 8.2 | 3.9 |
| B_T0_v3b | 397 | 9.6 | 12.9 | 0.4 | 3.3 | 9.8 | 6.4 |
| B_T2_v3b | 397 | 1.6 | 8.4 | -1.4 | 0.8 | 5.8 | 3.0 |

**Cells of the sets A and B: mean APE (percent)**

| unit | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| A_T0_ip | 695 | 49.4 | 54.3 | 38.1 | 41.1 | 49.3 | 44.9 |
| A_T2_ip | 695 | 40.3 | 47.1 | 36.0 | 37.5 | 43.1 | 39.9 |
| A_T2_v3b | 695 | 39.4 | 46.8 | 38.8 | 39.1 | 43.3 | 40.7 |
| B_T0_ip | 397 | 18.4 | 21.2 | 11.2 | 11.4 | 16.9 | 13.4 |
| B_T2_ip | 397 | 13.9 | 18.8 | 11.9 | 11.5 | 15.1 | 12.6 |
| B_T0_v3b | 397 | 17.3 | 20.6 | 11.8 | 12.8 | 17.4 | 14.8 |
| B_T2_v3b | 397 | 17.5 | 22.2 | 12.2 | 13.2 | 18.7 | 15.6 |

**Cells of the sets A and B: p90 of the APE (percent)**

| unit | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| A_T0_ip | 695 | 110.9 | 114.9 | 101.7 | 103.0 | 106.4 | 104.5 |
| A_T2_ip | 695 | 85.1 | 102.5 | 94.4 | 93.5 | 96.2 | 96.4 |
| A_T2_v3b | 695 | 76.9 | 93.1 | 93.4 | 90.1 | 91.1 | 92.0 |
| B_T0_ip | 397 | 40.8 | 47.7 | 25.7 | 29.7 | 40.6 | 34.6 |
| B_T2_ip | 397 | 29.6 | 41.7 | 24.1 | 26.2 | 36.3 | 30.7 |
| B_T0_v3b | 397 | 38.2 | 41.8 | 27.2 | 30.4 | 38.2 | 34.6 |
| B_T2_v3b | 397 | 35.6 | 50.5 | 25.5 | 29.0 | 42.4 | 34.2 |

**Cells of the sets A and B: share of items with APE up to 10 percent**

| unit | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| A_T0_ip | 695 | 0.197 | 0.150 | 0.331 | 0.286 | 0.190 | 0.235 |
| A_T2_ip | 695 | 0.272 | 0.200 | 0.364 | 0.348 | 0.258 | 0.321 |
| A_T2_v3b | 695 | 0.289 | 0.204 | 0.337 | 0.309 | 0.237 | 0.269 |
| B_T0_ip | 397 | 0.350 | 0.272 | 0.605 | 0.620 | 0.436 | 0.564 |
| B_T2_ip | 397 | 0.474 | 0.373 | 0.529 | 0.605 | 0.504 | 0.554 |
| B_T0_v3b | 397 | 0.375 | 0.297 | 0.584 | 0.569 | 0.395 | 0.504 |
| B_T2_v3b | 397 | 0.418 | 0.322 | 0.567 | 0.526 | 0.375 | 0.461 |

**Cells of the sets A and B: C1 minus R0 and C1 minus C2, difference of the median APE in points, [95 % interval]**

| unit | n | C1 - R0, family | C1 - R0, scene | C1 - C2, family | C1 - C2, scene |
|---|---|---|---|---|---|
| A_T0_ip | 695 | -8.8 [-11.8, -5.7] | -8.8 [-11.4, -6.7] | +2.9 [+0.7, +4.9] | +2.9 [+2.3, +3.9] |
| A_T2_ip | 695 | -4.0 [-6.3, -2.1] | -4.0 [-5.8, -2.1] | +1.8 [-1.2, +3.5] | +1.8 [-0.1, +2.8] |
| A_T2_v3b | 695 | -1.7 [-4.1, +1.1] | -1.7 [-3.8, +0.2] | +2.9 [+0.2, +3.6] | +2.9 [+1.4, +3.7] |
| B_T0_ip | 397 | -6.6 [-7.9, -5.1] | -6.6 [-7.9, -5.1] | -1.6 [-2.7, +0.5] | -1.6 [-2.3, -0.6] |
| B_T2_ip | 397 | -2.4 [-3.9, -0.4] | -2.4 [-3.9, -0.9] | -0.9 [-2.4, +0.2] | -0.9 [-1.9, -0.2] |
| B_T0_v3b | 397 | -5.5 [-6.9, -3.8] | -5.5 [-6.9, -3.7] | +0.4 [-0.4, +1.7] | +0.4 [-0.2, +1.2] |
| B_T2_v3b | 397 | -4.1 [-5.8, -1.8] | -4.1 [-5.8, -2.2] | +0.1 [-1.1, +1.7] | +0.1 [-0.7, +1.6] |
<!-- end: q3_cells_AB -->

**Pooled FIT rows (sets A and B)**

<!-- block: q3_cells_FIT -->
**Pooled FIT rows (sets A and B): rows**

| unit | n | plates | families |
|---|---|---|---|
| FIT_T2_ip | 1092 | 388 | 45 |
| FIT_T2_v3b | 1092 | 388 | 45 |
| FIT_T0_ip | 1092 | 388 | 45 |
| FIT_T0_v3b | 397 | 118 | 29 |

**Pooled FIT rows (sets A and B): median APE (percent)**

| unit | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| FIT_T2_ip | 1092 | 15.1 | 20.7 | 12.5 | 12.2 | 17.1 | 13.9 |
| FIT_T2_v3b | 1092 | 16.9 | 22.0 | 12.7 | 14.1 | 18.5 | 15.9 |
| FIT_T0_ip | 1092 | 21.1 | 24.8 | 11.9 | 13.3 | 20.6 | 16.8 |
| FIT_T0_v3b | 397 | 13.7 | 16.3 | 7.8 | 8.2 | 12.9 | 9.9 |

**Pooled FIT rows (sets A and B): signed median (percent)**

| unit | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| FIT_T2_ip | 1092 | 12.9 | 19.8 | 4.1 | 7.5 | 15.7 | 11.5 |
| FIT_T2_v3b | 1092 | 9.5 | 17.2 | 6.9 | 8.9 | 14.2 | 11.4 |
| FIT_T0_ip | 1092 | 20.2 | 24.4 | 7.9 | 11.6 | 20.2 | 15.8 |
| FIT_T0_v3b | 397 | 9.6 | 12.9 | 0.4 | 3.3 | 9.8 | 6.4 |

**Pooled FIT rows (sets A and B): mean APE (percent)**

| unit | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| FIT_T2_ip | 1092 | 30.7 | 36.9 | 27.3 | 28.1 | 33.0 | 30.0 |
| FIT_T2_v3b | 1092 | 31.4 | 37.8 | 29.1 | 29.7 | 34.3 | 31.6 |
| FIT_T0_ip | 1092 | 38.1 | 42.2 | 28.3 | 30.3 | 37.5 | 33.4 |
| FIT_T0_v3b | 397 | 17.3 | 20.6 | 11.8 | 12.8 | 17.4 | 14.8 |

**Pooled FIT rows (sets A and B): p90 of the APE (percent)**

| unit | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| FIT_T2_ip | 1092 | 61.1 | 71.4 | 46.6 | 50.6 | 63.8 | 57.1 |
| FIT_T2_v3b | 1092 | 63.7 | 73.3 | 53.3 | 58.5 | 67.1 | 59.9 |
| FIT_T0_ip | 1092 | 70.0 | 78.8 | 51.6 | 55.6 | 68.2 | 60.8 |
| FIT_T0_v3b | 397 | 38.2 | 41.8 | 27.2 | 30.4 | 38.2 | 34.6 |

**Pooled FIT rows (sets A and B): share of items with APE up to 10 percent**

| unit | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| FIT_T2_ip | 1092 | 0.345 | 0.263 | 0.424 | 0.441 | 0.347 | 0.406 |
| FIT_T2_v3b | 1092 | 0.336 | 0.247 | 0.420 | 0.388 | 0.288 | 0.339 |
| FIT_T0_ip | 1092 | 0.253 | 0.194 | 0.430 | 0.408 | 0.279 | 0.354 |
| FIT_T0_v3b | 397 | 0.375 | 0.297 | 0.584 | 0.569 | 0.395 | 0.504 |

**Pooled FIT rows (sets A and B): C1 minus R0 and C1 minus C2, difference of the median APE in points, [95 % interval]**

| unit | n | C1 - R0, family | C1 - R0, scene | C1 - C2, family | C1 - C2, scene |
|---|---|---|---|---|---|
| FIT_T2_ip | 1092 | -2.9 [-4.4, -1.8] | -2.9 [-4.1, -1.9] | -0.3 [-1.6, +1.7] | -0.3 [-1.1, +0.6] |
| FIT_T2_v3b | 1092 | -2.8 [-4.1, -1.1] | -2.8 [-4.3, -1.5] | +1.4 [+0.5, +2.6] | +1.4 [+0.7, +2.3] |
| FIT_T0_ip | 1092 | -7.8 [-9.7, -5.6] | -7.8 [-9.0, -6.2] | +1.4 [-0.7, +3.2] | +1.4 [+0.8, +2.4] |
| FIT_T0_v3b | 397 | -5.5 [-6.9, -3.8] | -5.5 [-6.9, -3.7] | +0.4 [-0.4, +1.7] | +0.4 [-0.2, +1.2] |
<!-- end: q3_cells_FIT -->

**The sets C and D, with the read-out arms and P4**

P4 was fitted on the FIT rows; it is shown on the sets C and D only.

<!-- block: q3_cells_CD -->
**Sets C (validation plates and repeat captures) and D (older plates), with P4: rows**

| unit | n | plates | families |
|---|---|---|---|
| C_T2_ip | 381 | 95 | 5 |
| C_R2_ip | 371 | 93 | 5 |
| C_R3_ip | 372 | 93 | 5 |
| D_T0_ip | 65 | 21 | 21 |
| D_T2_ip | 65 | 21 | 21 |

**Sets C (validation plates and repeat captures) and D (older plates), with P4: median APE (percent)**

| unit | n | R0 | CV | C2 | C1 | BL25 | BL50 | P4 |
|---|---|---|---|---|---|---|---|---|
| C_T2_ip | 381 | 9.2 | 10.5 | 9.4 | 7.5 | 8.0 | 6.5 | 7.5 |
| C_R2_ip | 371 | 9.8 | 10.3 | 9.9 | 8.0 | 8.1 | 7.2 | 7.9 |
| C_R3_ip | 372 | 9.2 | 10.5 | 9.9 | 8.2 | 8.4 | 7.2 | 8.0 |
| D_T0_ip | 65 | 13.6 | 18.8 | 9.3 | 9.1 | 13.5 | 9.5 | 8.4 |
| D_T2_ip | 65 | 11.3 | 19.4 | 11.0 | 8.9 | 15.7 | 11.0 | 10.6 |

**Sets C (validation plates and repeat captures) and D (older plates), with P4: signed median (percent)**

| unit | n | R0 | CV | C2 | C1 | BL25 | BL50 | P4 |
|---|---|---|---|---|---|---|---|---|
| C_T2_ip | 381 | 2.4 | 7.8 | -6.7 | -2.8 | 4.6 | 0.5 | -1.9 |
| C_R2_ip | 371 | 2.7 | 8.4 | -6.9 | -3.2 | 4.2 | 0.6 | -2.2 |
| C_R3_ip | 372 | 3.0 | 8.2 | -7.1 | -3.3 | 4.3 | 0.3 | -2.0 |
| D_T0_ip | 65 | 11.1 | 18.8 | -4.5 | 0.8 | 12.2 | 5.2 | 3.6 |
| D_T2_ip | 65 | 2.1 | 19.4 | -8.1 | -2.0 | 14.0 | 5.1 | 2.3 |

**Sets C (validation plates and repeat captures) and D (older plates), with P4: mean APE (percent)**

| unit | n | R0 | CV | C2 | C1 | BL25 | BL50 | P4 |
|---|---|---|---|---|---|---|---|---|
| C_T2_ip | 381 | 11.8 | 13.6 | 11.0 | 9.5 | 11.1 | 9.6 | 9.7 |
| C_R2_ip | 371 | 12.3 | 14.2 | 11.4 | 10.2 | 11.6 | 10.2 | 10.3 |
| C_R3_ip | 372 | 12.9 | 14.5 | 12.2 | 10.9 | 12.1 | 10.9 | 11.0 |
| D_T0_ip | 65 | 20.0 | 23.5 | 12.4 | 12.0 | 17.6 | 13.7 | 13.4 |
| D_T2_ip | 65 | 14.7 | 22.8 | 11.8 | 11.0 | 16.7 | 12.9 | 11.9 |

**Sets C (validation plates and repeat captures) and D (older plates), with P4: p90 of the APE (percent)**

| unit | n | R0 | CV | C2 | C1 | BL25 | BL50 | P4 |
|---|---|---|---|---|---|---|---|---|
| C_T2_ip | 381 | 24.7 | 31.1 | 20.5 | 19.7 | 23.7 | 20.2 | 20.3 |
| C_R2_ip | 371 | 26.3 | 32.9 | 20.3 | 20.5 | 25.5 | 21.8 | 21.5 |
| C_R3_ip | 372 | 26.2 | 32.1 | 23.6 | 21.8 | 28.1 | 22.6 | 23.1 |
| D_T0_ip | 65 | 41.9 | 46.2 | 22.8 | 27.0 | 39.9 | 33.3 | 26.3 |
| D_T2_ip | 65 | 33.5 | 45.7 | 21.7 | 20.9 | 37.5 | 29.2 | 23.8 |

**Sets C (validation plates and repeat captures) and D (older plates), with P4: share of items with APE up to 10 percent**

| unit | n | R0 | CV | C2 | C1 | BL25 | BL50 | P4 |
|---|---|---|---|---|---|---|---|---|
| C_T2_ip | 381 | 0.535 | 0.491 | 0.528 | 0.630 | 0.575 | 0.672 | 0.619 |
| C_R2_ip | 371 | 0.507 | 0.485 | 0.509 | 0.625 | 0.609 | 0.652 | 0.593 |
| C_R3_ip | 372 | 0.530 | 0.481 | 0.503 | 0.599 | 0.567 | 0.645 | 0.597 |
| D_T0_ip | 65 | 0.354 | 0.262 | 0.538 | 0.523 | 0.431 | 0.538 | 0.523 |
| D_T2_ip | 65 | 0.462 | 0.338 | 0.492 | 0.569 | 0.400 | 0.446 | 0.492 |

**Sets C (validation plates and repeat captures) and D (older plates), with P4: C1 minus R0 and C1 minus C2, difference of the median APE in points, [95 % interval]**

| unit | n | C1 - R0, family | C1 - R0, scene | C1 - C2, family | C1 - C2, scene |
|---|---|---|---|---|---|
| C_T2_ip | 381 | -1.6 [-2.5, -0.6] | -1.6 [-3.3, +0.1] | -1.9 [-3.1, -0.9] | -1.9 [-2.8, -1.1] |
| C_R2_ip | 371 | -1.8 [-2.3, -1.0] | -1.8 [-3.0, -0.2] | -1.9 [-2.6, -1.0] | -1.9 [-2.6, -1.3] |
| C_R3_ip | 372 | -1.0 [-3.1, +0.2] | -1.0 [-2.8, +0.4] | -1.7 [-2.6, -0.9] | -1.7 [-2.6, -1.0] |
| D_T0_ip | 65 | -4.5 [-10.5, -1.8] | -4.5 [-12.0, -1.4] | -0.2 [-3.3, +1.9] | -0.2 [-3.3, +2.0] |
| D_T2_ip | 65 | -2.5 [-7.0, +2.8] | -2.5 [-8.3, +2.3] | -2.1 [-4.5, +0.6] | -2.1 [-4.2, +0.6] |
<!-- end: q3_cells_CD -->

**Validation plates by stratum**

<!-- block: q3_C_band -->
**C_T2_ip by true-volume band: median APE (percent)**

| band | n | R0 | CV | C2 | C1 | BL25 | BL50 | P4 |
|---|---|---|---|---|---|---|---|---|
| 10-20 | 46 | 19.1 | 24.8 | 15.5 | 18.4 | 20.8 | 20.0 | 16.7 |
| 20-40 | 201 | 9.4 | 10.5 | 9.2 | 7.5 | 8.0 | 6.9 | 8.1 |
| 40-80 | 70 | 7.7 | 10.0 | 8.3 | 5.4 | 6.7 | 5.4 | 5.4 |
| >=80 | 64 | 7.1 | 7.0 | 9.9 | 6.3 | 5.4 | 5.6 | 5.6 |

**C_T2_ip by true-volume band: signed median (percent)**

| band | n | R0 | CV | C2 | C1 | BL25 | BL50 | P4 |
|---|---|---|---|---|---|---|---|---|
| 10-20 | 46 | 18.3 | 19.1 | 7.6 | 10.9 | 17.4 | 15.6 | 8.1 |
| 20-40 | 201 | 2.8 | 7.9 | -7.0 | -2.7 | 5.3 | 1.3 | -3.6 |
| 40-80 | 70 | -0.2 | 7.6 | -7.5 | -3.2 | 4.7 | 0.2 | 0.2 |
| >=80 | 64 | -2.4 | 3.8 | -9.8 | -5.9 | 0.3 | -2.8 | -1.3 |

**C_T2_ip by true-volume band: C1 minus R0 and C1 minus C2, difference of the median APE in points, [95 % interval]**

| band | n | C1 - R0, family | C1 - R0, scene | C1 - C2, family | C1 - C2, scene |
|---|---|---|---|---|---|
| 10-20 | 46 | -0.7 [-7.1, +0.2] | -0.7 [-8.9, +3.1] | +2.9 [-0.4, +2.9] | +2.9 [-0.9, +6.1] |
| 20-40 | 201 | -1.9 [-2.6, -0.7] | -1.9 [-4.0, +0.3] | -1.7 [-3.5, -0.3] | -1.7 [-3.2, -0.7] |
| 40-80 | 70 | -2.3 [-3.4, -0.1] | -2.3 [-5.3, +1.0] | -3.0 [-4.3, +0.2] | -3.0 [-4.3, -1.1] |
| >=80 | 64 | -0.7 [-2.3, +1.4] | -0.7 [-2.2, +2.0] | -3.6 [-4.1, -0.5] | -3.6 [-4.4, -1.5] |
<!-- end: q3_C_band -->

<!-- block: q3_C_path -->
**C_T2_ip by gate path of the plate: median APE (percent)**

| path | n | R0 | CV | C2 | C1 | BL25 | BL50 | P4 |
|---|---|---|---|---|---|---|---|---|
| carve | 289 | 8.0 | 8.0 | 8.9 | 7.6 | 7.2 | 6.6 | 7.1 |
| plane | 92 | 11.3 | 18.4 | 11.3 | 6.6 | 11.8 | 6.3 | 7.9 |

**C_T2_ip by gate path of the plate: signed median (percent)**

| path | n | R0 | CV | C2 | C1 | BL25 | BL50 | P4 |
|---|---|---|---|---|---|---|---|---|
| carve | 289 | 5.4 | 5.4 | -5.9 | -2.9 | 2.2 | -0.2 | -2.3 |
| plane | 92 | -8.3 | 17.9 | -8.3 | -2.6 | 11.3 | 3.4 | 0.4 |

**C_T2_ip by gate path of the plate: C1 minus R0 and C1 minus C2, difference of the median APE in points, [95 % interval]**

| path | n | C1 - R0, family | C1 - R0, scene | C1 - C2, family | C1 - C2, scene |
|---|---|---|---|---|---|
| carve | 289 | -0.4 [-2.3, +0.7] | -0.4 [-2.5, +1.1] | -1.2 [-2.0, -0.6] | -1.2 [-2.0, -0.6] |
| plane | 92 | -4.8 [-5.9, -1.6] | -4.8 [-5.9, -2.2] | -4.8 [-5.9, -1.6] | -4.8 [-5.9, -2.2] |
<!-- end: q3_C_path -->

<!-- block: q3_C_nbr -->
**C_T2_ip by neighbours: median APE (percent)**

| nbr | n | R0 | CV | C2 | C1 | BL25 | BL50 | P4 |
|---|---|---|---|---|---|---|---|---|
| alone | 58 | 11.1 | 12.4 | 12.1 | 8.1 | 9.8 | 8.6 | 9.9 |
| with neighbour | 323 | 8.4 | 9.8 | 8.8 | 7.4 | 7.9 | 6.3 | 7.1 |

**C_T2_ip by neighbours: signed median (percent)**

| nbr | n | R0 | CV | C2 | C1 | BL25 | BL50 | P4 |
|---|---|---|---|---|---|---|---|---|
| alone | 58 | 1.4 | 10.9 | -9.7 | -2.6 | 5.3 | 0.3 | -1.3 |
| with neighbour | 323 | 2.4 | 7.5 | -6.0 | -2.8 | 4.5 | 0.5 | -1.9 |

**C_T2_ip by neighbours: C1 minus R0 and C1 minus C2, difference of the median APE in points, [95 % interval]**

| nbr | n | C1 - R0, family | C1 - R0, scene | C1 - C2, family | C1 - C2, scene |
|---|---|---|---|---|---|
| alone | 58 | -3.0 [-8.0, +0.8] | -3.0 [-7.1, +0.8] | -4.0 [-7.1, -1.1] | -4.0 [-5.6, -1.8] |
| with neighbour | 323 | -1.0 [-2.5, -0.1] | -1.0 [-3.0, +0.4] | -1.4 [-2.7, -0.8] | -1.4 [-2.5, -0.7] |
<!-- end: q3_C_nbr -->

**Older plates (set D) by true-volume band**

<!-- block: q3_D_T2_band -->
**D_T2_ip by true-volume band: median APE (percent)**

| band | n | R0 | CV | C2 | C1 | BL25 | BL50 | P4 |
|---|---|---|---|---|---|---|---|---|
| 10-20 | 4 | 17.7 | 17.7 | 9.7 | 10.4 | 13.8 | 11.3 | 10.2 |
| 20-40 | 28 | 18.8 | 29.6 | 10.5 | 10.7 | 22.1 | 13.5 | 12.5 |
| 40-80 | 17 | 7.2 | 11.3 | 14.2 | 10.7 | 7.8 | 9.4 | 9.9 |
| >=80 | 16 | 9.7 | 9.4 | 8.4 | 6.0 | 7.8 | 7.2 | 10.2 |

**D_T2_ip by true-volume band: signed median (percent)**

| band | n | R0 | CV | C2 | C1 | BL25 | BL50 | P4 |
|---|---|---|---|---|---|---|---|---|
| 10-20 | 4 | 17.7 | 17.7 | 3.6 | 6.9 | 13.8 | 10.3 | 4.7 |
| 20-40 | 28 | 6.3 | 29.6 | -2.4 | 6.1 | 19.8 | 12.1 | 5.0 |
| 40-80 | 17 | -1.3 | 3.7 | -14.2 | -9.3 | 0.9 | -3.5 | -7.2 |
| >=80 | 16 | 2.0 | 8.9 | -8.4 | -4.7 | 3.9 | -0.6 | 2.4 |

**D_T2_ip by true-volume band: C1 minus R0 and C1 minus C2, difference of the median APE in points, [95 % interval]**

| band | n | C1 - R0, family | C1 - R0, scene | C1 - C2, family | C1 - C2, scene |
|---|---|---|---|---|---|
| 10-20 | 4 | -7.2 [-15.4, +0.6] | -7.2 [-15.4, +0.6] | +0.8 [-3.1, +4.7] | +0.8 [-3.1, +4.7] |
| 20-40 | 28 | -8.2 [-14.0, +3.4] | -8.2 [-14.4, +1.8] | +0.2 [-5.1, +7.7] | +0.2 [-5.5, +5.4] |
| 40-80 | 17 | +3.5 [-3.4, +6.5] | +3.5 [-3.5, +7.2] | -3.5 [-5.4, +1.6] | -3.5 [-5.9, +2.1] |
| >=80 | 16 | -3.7 [-12.9, +1.9] | -3.7 [-13.3, +2.5] | -2.5 [-6.4, -0.7] | -2.5 [-5.6, +0.7] |
<!-- end: q3_D_T2_band -->

<!-- block: q3_D_T0_band -->
**D_T0_ip by true-volume band: median APE (percent)**

| band | n | R0 | CV | C2 | C1 | BL25 | BL50 | P4 |
|---|---|---|---|---|---|---|---|---|
| 10-20 | 4 | 45.9 | 45.9 | 22.5 | 28.0 | 39.7 | 33.7 | 25.0 |
| 20-40 | 28 | 19.1 | 24.0 | 9.4 | 10.5 | 16.3 | 10.4 | 9.9 |
| 40-80 | 17 | 12.0 | 12.6 | 9.6 | 9.1 | 8.8 | 5.2 | 6.4 |
| >=80 | 16 | 9.3 | 11.0 | 7.9 | 6.1 | 7.7 | 7.2 | 6.6 |

**D_T0_ip by true-volume band: signed median (percent)**

| band | n | R0 | CV | C2 | C1 | BL25 | BL50 | P4 |
|---|---|---|---|---|---|---|---|---|
| 10-20 | 4 | 45.9 | 45.9 | 22.5 | 28.0 | 39.7 | 33.7 | 25.0 |
| 20-40 | 28 | 17.0 | 24.0 | -1.5 | 4.3 | 16.3 | 9.3 | 3.1 |
| 40-80 | 17 | 7.8 | 12.6 | -6.4 | -2.1 | 8.6 | 2.4 | 1.2 |
| >=80 | 16 | 6.1 | 9.3 | -5.6 | -0.8 | 5.9 | 2.6 | 5.5 |

**D_T0_ip by true-volume band: C1 minus R0 and C1 minus C2, difference of the median APE in points, [95 % interval]**

| band | n | C1 - R0, family | C1 - R0, scene | C1 - C2, family | C1 - C2, scene |
|---|---|---|---|---|---|
| 10-20 | 4 | -17.9 [-17.9, -16.4] | -17.9 [-31.9, -0.9] | +5.5 [+3.3, +5.5] | +5.5 [-3.0, +9.6] |
| 20-40 | 28 | -8.5 [-15.9, -3.2] | -8.5 [-15.9, -2.8] | +1.2 [-5.3, +3.8] | +1.2 [-6.3, +4.0] |
| 40-80 | 17 | -2.8 [-10.1, +0.7] | -2.8 [-10.1, +1.9] | -0.5 [-6.0, +3.4] | -0.5 [-5.9, +2.7] |
| >=80 | 16 | -3.3 [-13.5, +3.2] | -3.3 [-12.0, +2.0] | -1.8 [-4.6, +1.9] | -1.8 [-5.8, +3.0] |
<!-- end: q3_D_T0_band -->

**Per-plate totals**

Per plate: the absolute percentage error of the summed volume of the scored items of the plate against the summed true volume, and its signed version; the tables give medians over plates. Items of the HOLD families are not in the sums of this section; a plate that has such items keeps its other items. The intervals are scene clusters, because a plate holds items of several families.

<!-- block: q3_plates_FIT -->
**Per-plate total volume: APE of the sum of the items against the sum of the true volumes, median over plates (percent); intervals are scene clusters, [95 % interval]**

| unit | plates | arm | n plates | median total APE | median signed total error | minus R0 | minus C2 |
|---|---|---|---|---|---|---|---|
| FIT_T2_ip | all | R0 | 388 | 13.1 [10.7, 14.9] | 10.6 |  | +3.4 [+1.2, +5.0] |
| FIT_T2_ip | all | CV | 388 | 18.0 [16.1, 20.5] | 17.7 |  |  |
| FIT_T2_ip | all | C2 | 388 | 9.7 [8.6, 11.0] | 1.8 | -3.4 [-5.0, -1.2] |  |
| FIT_T2_ip | all | C1 | 388 | 9.4 [7.9, 11.2] | 5.1 | -3.7 [-5.2, -1.6] | -0.3 [-1.4, +1.1] |
| FIT_T2_ip | all | BL25 | 388 | 14.1 [12.1, 16.2] | 13.5 |  |  |
| FIT_T2_ip | all | BL50 | 388 | 10.4 [9.2, 11.9] | 9.6 |  |  |
| FIT_T2_ip | carve plates | R0 | 289 | 14.7 [12.0, 17.3] | 14.2 |  | +5.1 [+2.5, +7.5] |
| FIT_T2_ip | carve plates | CV | 289 | 14.7 [12.0, 17.3] | 14.2 |  |  |
| FIT_T2_ip | carve plates | C2 | 289 | 9.6 [8.4, 11.4] | 1.8 | -5.1 [-7.5, -2.5] |  |
| FIT_T2_ip | carve plates | C1 | 289 | 9.4 [7.6, 11.3] | 4.7 | -5.2 [-7.5, -2.9] | -0.1 [-1.3, +1.0] |
| FIT_T2_ip | carve plates | BL25 | 289 | 11.7 [9.9, 14.1] | 11.0 |  |  |
| FIT_T2_ip | carve plates | BL50 | 289 | 9.5 [8.4, 11.5] | 8.4 |  |  |
| FIT_T2_ip | plane plates | R0 | 99 | 9.8 [7.7, 12.8] | 1.2 |  | +0.0 [+0.0, +0.0] |
| FIT_T2_ip | plane plates | CV | 99 | 29.2 [24.3, 34.0] | 27.8 |  |  |
| FIT_T2_ip | plane plates | C2 | 99 | 9.8 [7.7, 12.8] | 1.2 | +0.0 [+0.0, +0.0] |  |
| FIT_T2_ip | plane plates | C1 | 99 | 9.0 [6.8, 13.1] | 6.4 | -0.7 [-3.0, +3.2] | -0.7 [-3.0, +3.2] |
| FIT_T2_ip | plane plates | BL25 | 99 | 20.8 [17.2, 25.8] | 20.8 |  |  |
| FIT_T2_ip | plane plates | BL50 | 99 | 12.3 [10.0, 18.8] | 12.0 |  |  |
| FIT_T2_v3b | all | R0 | 388 | 12.0 [10.9, 14.1] | 9.3 |  | +2.8 [+1.0, +4.7] |
| FIT_T2_v3b | all | CV | 388 | 17.6 [15.9, 20.3] | 16.1 |  |  |
| FIT_T2_v3b | all | C2 | 388 | 9.2 [7.8, 11.3] | 4.7 | -2.8 [-4.7, -1.0] |  |
| FIT_T2_v3b | all | C1 | 388 | 10.4 [8.6, 12.6] | 7.3 | -1.7 [-3.6, +0.1] | +1.2 [-0.4, +2.4] |
| FIT_T2_v3b | all | BL25 | 388 | 15.0 [12.7, 17.1] | 12.6 |  |  |
| FIT_T2_v3b | all | BL50 | 388 | 12.1 [10.6, 13.8] | 9.8 |  |  |
| FIT_T2_v3b | carve plates | R0 | 279 | 13.1 [11.3, 15.7] | 10.4 |  | +4.5 [+1.6, +7.1] |
| FIT_T2_v3b | carve plates | CV | 279 | 13.1 [11.3, 15.7] | 10.4 |  |  |
| FIT_T2_v3b | carve plates | C2 | 279 | 8.6 [7.0, 11.3] | 4.4 | -4.5 [-7.1, -1.6] |  |
| FIT_T2_v3b | carve plates | C1 | 279 | 9.1 [7.4, 11.7] | 5.5 | -4.0 [-6.3, -1.8] | +0.6 [-1.2, +1.8] |
| FIT_T2_v3b | carve plates | BL25 | 279 | 11.9 [9.8, 13.0] | 8.3 |  |  |
| FIT_T2_v3b | carve plates | BL50 | 279 | 10.6 [8.5, 12.1] | 6.9 |  |  |
| FIT_T2_v3b | plane plates | R0 | 109 | 10.4 [8.5, 12.7] | 5.5 |  | +0.0 [+0.0, +0.0] |
| FIT_T2_v3b | plane plates | CV | 109 | 33.3 [27.7, 38.1] | 31.4 |  |  |
| FIT_T2_v3b | plane plates | C2 | 109 | 10.4 [8.5, 12.7] | 5.5 | +0.0 [+0.0, +0.0] |  |
| FIT_T2_v3b | plane plates | C1 | 109 | 13.9 [10.2, 16.7] | 11.4 | +3.6 [+0.8, +5.5] | +3.6 [+0.8, +5.5] |
| FIT_T2_v3b | plane plates | BL25 | 109 | 26.6 [20.7, 29.6] | 25.5 |  |  |
| FIT_T2_v3b | plane plates | BL50 | 109 | 20.2 [15.6, 22.5] | 18.4 |  |  |
| FIT_T0_ip | all | R0 | 388 | 18.8 [16.9, 20.7] | 18.7 |  | +9.5 [+7.7, +10.9] |
| FIT_T0_ip | all | CV | 388 | 22.7 [19.7, 25.7] | 22.7 |  |  |
| FIT_T0_ip | all | C2 | 388 | 9.3 [8.3, 10.7] | 5.3 | -9.5 [-10.9, -7.7] |  |
| FIT_T0_ip | all | C1 | 388 | 11.3 [8.7, 13.3] | 9.2 | -7.5 [-9.6, -6.0] | +2.0 [-0.0, +3.1] |
| FIT_T0_ip | all | BL25 | 388 | 18.7 [15.6, 20.1] | 18.6 |  |  |
| FIT_T0_ip | all | BL50 | 388 | 13.8 [11.6, 16.7] | 13.6 |  |  |
| FIT_T0_ip | carve plates | R0 | 322 | 20.5 [18.6, 23.9] | 20.5 |  | +10.9 [+9.5, +14.0] |
| FIT_T0_ip | carve plates | CV | 322 | 20.5 [18.6, 23.9] | 20.5 |  |  |
| FIT_T0_ip | carve plates | C2 | 322 | 9.5 [8.3, 10.8] | 5.3 | -10.9 [-14.0, -9.5] |  |
| FIT_T0_ip | carve plates | C1 | 322 | 11.0 [8.3, 13.4] | 8.7 | -9.5 [-12.2, -8.4] | +1.5 [-0.8, +2.8] |
| FIT_T0_ip | carve plates | BL25 | 322 | 16.9 [14.5, 20.0] | 16.8 |  |  |
| FIT_T0_ip | carve plates | BL50 | 322 | 13.0 [10.9, 16.6] | 12.7 |  |  |
| FIT_T0_ip | plane plates | R0 | 66 | 8.9 [7.5, 13.3] | 5.3 |  | +0.0 [+0.0, +0.0] |
| FIT_T0_ip | plane plates | CV | 66 | 27.9 [23.1, 35.8] | 27.9 |  |  |
| FIT_T0_ip | plane plates | C2 | 66 | 8.9 [7.5, 13.3] | 5.3 | +0.0 [+0.0, +0.0] |  |
| FIT_T0_ip | plane plates | C1 | 66 | 12.0 [8.6, 18.2] | 11.4 | +3.1 [-0.4, +6.2] | +3.1 [-0.4, +6.2] |
| FIT_T0_ip | plane plates | BL25 | 66 | 21.4 [17.4, 29.9] | 21.4 |  |  |
| FIT_T0_ip | plane plates | BL50 | 66 | 16.1 [12.8, 23.4] | 16.1 |  |  |
| FIT_T0_v3b | all | R0 | 118 | 10.9 [8.6, 12.7] | 8.9 |  | +6.1 [+3.3, +8.2] |
| FIT_T0_v3b | all | CV | 118 | 13.9 [11.4, 15.5] | 13.5 |  |  |
| FIT_T0_v3b | all | C2 | 118 | 4.8 [3.6, 6.1] | 1.0 | -6.1 [-8.2, -3.3] |  |
| FIT_T0_v3b | all | C1 | 118 | 6.0 [4.6, 7.0] | 3.4 | -4.9 [-6.9, -2.4] | +1.2 [-0.1, +2.2] |
| FIT_T0_v3b | all | BL25 | 118 | 10.8 [8.7, 12.1] | 10.4 |  |  |
| FIT_T0_v3b | all | BL50 | 118 | 7.4 [6.6, 8.8] | 7.0 |  |  |
| FIT_T0_v3b | carve plates | R0 | 92 | 11.7 [8.8, 14.1] | 11.3 |  | +6.9 [+3.9, +9.4] |
| FIT_T0_v3b | carve plates | CV | 92 | 11.7 [8.8, 14.1] | 11.3 |  |  |
| FIT_T0_v3b | carve plates | C2 | 92 | 4.8 [3.5, 6.0] | 0.2 | -6.9 [-9.4, -3.9] |  |
| FIT_T0_v3b | carve plates | C1 | 92 | 5.3 [3.9, 6.2] | 2.8 | -6.4 [-8.7, -3.7] | +0.5 [-0.8, +1.6] |
| FIT_T0_v3b | carve plates | BL25 | 92 | 8.8 [6.6, 10.9] | 8.4 |  |  |
| FIT_T0_v3b | carve plates | BL50 | 92 | 6.7 [5.0, 8.0] | 5.9 |  |  |
| FIT_T0_v3b | plane plates | R0 | 26 | 5.6 [2.7, 11.2] | 2.6 |  | +0.0 [+0.0, +0.0] |
| FIT_T0_v3b | plane plates | CV | 26 | 24.5 [18.3, 30.3] | 22.8 |  |  |
| FIT_T0_v3b | plane plates | C2 | 26 | 5.6 [2.7, 11.2] | 2.6 | +0.0 [+0.0, +0.0] |  |
| FIT_T0_v3b | plane plates | C1 | 26 | 9.6 [7.2, 14.1] | 7.4 | +3.9 [-0.7, +6.1] | +3.9 [-0.7, +6.1] |
| FIT_T0_v3b | plane plates | BL25 | 26 | 18.8 [13.2, 24.5] | 17.2 |  |  |
| FIT_T0_v3b | plane plates | BL50 | 26 | 13.1 [9.6, 17.8] | 12.8 |  |  |
<!-- end: q3_plates_FIT -->

<!-- block: q3_plates_cells -->
**Per-plate total volume: APE of the sum of the items against the sum of the true volumes, median over plates (percent); intervals are scene clusters, [95 % interval]**

| unit | plates | arm | n plates | median total APE | median signed total error | minus R0 | minus C2 |
|---|---|---|---|---|---|---|---|
| A_T0_ip | all | R0 | 270 | 24.2 [20.7, 28.6] | 23.6 |  | +10.5 [+8.0, +14.2] |
| A_T0_ip | all | CV | 270 | 28.6 [26.1, 32.3] | 28.6 |  |  |
| A_T0_ip | all | C2 | 270 | 13.7 [11.2, 15.2] | 12.3 | -10.5 [-14.2, -8.0] |  |
| A_T0_ip | all | C1 | 270 | 16.3 [13.8, 19.1] | 15.7 | -7.9 [-10.9, -5.3] | +2.6 [+1.7, +4.3] |
| A_T0_ip | all | BL25 | 270 | 24.7 [20.7, 27.9] | 24.7 |  |  |
| A_T0_ip | all | BL50 | 270 | 21.2 [17.1, 23.0] | 20.6 |  |  |
| A_T2_ip | all | R0 | 270 | 17.1 [14.7, 19.5] | 16.8 |  | +5.2 [+3.3, +7.3] |
| A_T2_ip | all | CV | 270 | 21.5 [19.6, 24.5] | 21.4 |  |  |
| A_T2_ip | all | C2 | 270 | 12.0 [10.2, 13.1] | 7.5 | -5.2 [-7.3, -3.3] |  |
| A_T2_ip | all | C1 | 270 | 12.5 [11.3, 14.2] | 11.9 | -4.6 [-6.3, -2.7] | +0.6 [-0.3, +1.9] |
| A_T2_ip | all | BL25 | 270 | 19.1 [15.7, 21.2] | 18.1 |  |  |
| A_T2_ip | all | BL50 | 270 | 14.9 [11.9, 18.3] | 14.4 |  |  |
| A_T2_v3b | all | R0 | 270 | 15.5 [12.3, 17.5] | 12.3 |  | +2.4 [-0.7, +4.7] |
| A_T2_v3b | all | CV | 270 | 20.8 [17.4, 25.3] | 19.7 |  |  |
| A_T2_v3b | all | C2 | 270 | 13.1 [11.3, 15.5] | 11.8 | -2.4 [-4.7, +0.7] |  |
| A_T2_v3b | all | C1 | 270 | 15.1 [12.7, 16.9] | 14.0 | -0.4 [-2.6, +2.1] | +2.0 [+0.1, +3.3] |
| A_T2_v3b | all | BL25 | 270 | 18.2 [15.2, 22.2] | 16.6 |  |  |
| A_T2_v3b | all | BL50 | 270 | 17.0 [13.7, 19.7] | 15.8 |  |  |
| B_T0_ip | all | R0 | 118 | 12.1 [10.1, 14.0] | 11.8 |  | +6.1 [+3.5, +8.7] |
| B_T0_ip | all | CV | 118 | 14.2 [12.9, 17.0] | 14.2 |  |  |
| B_T0_ip | all | C2 | 118 | 6.0 [4.7, 7.3] | -3.2 | -6.1 [-8.7, -3.5] |  |
| B_T0_ip | all | C1 | 118 | 4.0 [3.1, 4.9] | 0.5 | -8.1 [-10.0, -6.0] | -2.0 [-3.1, -0.6] |
| B_T0_ip | all | BL25 | 118 | 9.6 [8.5, 11.4] | 9.6 |  |  |
| B_T0_ip | all | BL50 | 118 | 5.2 [4.5, 7.0] | 5.0 |  |  |
| B_T2_ip | all | R0 | 118 | 7.7 [6.2, 9.4] | 4.0 |  | +1.2 [-0.7, +3.2] |
| B_T2_ip | all | CV | 118 | 11.3 [9.2, 13.8] | 10.7 |  |  |
| B_T2_ip | all | C2 | 118 | 6.5 [5.4, 7.9] | -4.8 | -1.2 [-3.2, +0.7] |  |
| B_T2_ip | all | C1 | 118 | 4.7 [3.6, 6.0] | -0.8 | -3.0 [-5.0, -0.9] | -1.8 [-3.0, -0.6] |
| B_T2_ip | all | BL25 | 118 | 8.1 [6.2, 9.7] | 6.3 |  |  |
| B_T2_ip | all | BL50 | 118 | 5.6 [4.4, 6.5] | 3.0 |  |  |
| B_T0_v3b | all | R0 | 118 | 10.9 [8.6, 12.7] | 8.9 |  | +6.1 [+3.3, +8.2] |
| B_T0_v3b | all | CV | 118 | 13.9 [11.4, 15.5] | 13.5 |  |  |
| B_T0_v3b | all | C2 | 118 | 4.8 [3.6, 6.1] | 1.0 | -6.1 [-8.2, -3.3] |  |
| B_T0_v3b | all | C1 | 118 | 6.0 [4.6, 7.0] | 3.4 | -4.9 [-6.9, -2.4] | +1.2 [-0.1, +2.2] |
| B_T0_v3b | all | BL25 | 118 | 10.8 [8.7, 12.1] | 10.4 |  |  |
| B_T0_v3b | all | BL50 | 118 | 7.4 [6.6, 8.8] | 7.0 |  |  |
| B_T2_v3b | all | R0 | 118 | 8.9 [7.5, 10.3] | 1.6 |  | +3.9 [+1.8, +5.8] |
| B_T2_v3b | all | CV | 118 | 12.7 [10.3, 16.8] | 9.1 |  |  |
| B_T2_v3b | all | C2 | 118 | 5.0 [4.1, 6.6] | -1.5 | -3.9 [-5.8, -1.8] |  |
| B_T2_v3b | all | C1 | 118 | 5.4 [4.3, 6.4] | 1.6 | -3.5 [-5.2, -1.9] | +0.4 [-1.0, +1.3] |
| B_T2_v3b | all | BL25 | 118 | 10.4 [7.9, 12.1] | 6.2 |  |  |
| B_T2_v3b | all | BL50 | 118 | 7.0 [6.2, 8.5] | 4.0 |  |  |
| C_T2_ip | all | R0 | 95 | 6.5 [5.0, 7.9] | 2.5 |  | -0.4 [-2.6, +1.4] |
| C_T2_ip | all | CV | 95 | 7.1 [5.5, 11.1] | 7.0 |  |  |
| C_T2_ip | all | C2 | 95 | 6.9 [5.9, 8.5] | -6.5 | +0.4 [-1.4, +2.6] |  |
| C_T2_ip | all | C1 | 95 | 4.7 [3.9, 5.7] | -3.6 | -1.8 [-3.5, +0.3] | -2.2 [-3.4, -1.2] |
| C_T2_ip | all | BL25 | 95 | 5.6 [4.2, 7.5] | 4.2 |  |  |
| C_T2_ip | all | BL50 | 95 | 4.1 [3.3, 5.4] | -0.1 |  |  |
| C_T2_ip | all | P4 | 95 | 4.5 [3.4, 5.9] | -1.6 |  |  |
| C_R2_ip | all | R0 | 93 | 7.2 [6.1, 8.4] | 3.2 |  | +0.0 [-1.5, +1.7] |
| C_R2_ip | all | CV | 93 | 8.0 [6.5, 10.1] | 7.2 |  |  |
| C_R2_ip | all | C2 | 93 | 7.2 [5.9, 8.4] | -6.6 | -0.0 [-1.7, +1.5] |  |
| C_R2_ip | all | C1 | 93 | 4.4 [3.7, 5.2] | -3.5 | -2.9 [-4.2, -1.2] | -2.8 [-3.7, -1.7] |
| C_R2_ip | all | BL25 | 93 | 5.4 [4.0, 8.1] | 3.3 |  |  |
| C_R2_ip | all | BL50 | 93 | 3.5 [3.0, 5.5] | 0.1 |  |  |
| C_R2_ip | all | P4 | 93 | 4.0 [3.3, 5.2] | -1.5 |  |  |
| C_R3_ip | all | R0 | 93 | 6.4 [5.5, 8.1] | 2.3 |  | -1.3 [-3.1, +1.0] |
| C_R3_ip | all | CV | 93 | 8.0 [5.8, 10.3] | 7.0 |  |  |
| C_R3_ip | all | C2 | 93 | 7.7 [6.3, 9.0] | -6.6 | +1.3 [-1.0, +3.1] |  |
| C_R3_ip | all | C1 | 93 | 5.0 [4.2, 5.8] | -4.0 | -1.4 [-3.5, +0.2] | -2.7 [-3.9, -1.3] |
| C_R3_ip | all | BL25 | 93 | 5.2 [4.0, 7.2] | 3.5 |  |  |
| C_R3_ip | all | BL50 | 93 | 4.2 [3.2, 5.4] | -0.4 |  |  |
| C_R3_ip | all | P4 | 93 | 4.1 [3.1, 5.4] | -1.7 |  |  |
| D_T0_ip | all | R0 | 21 | 11.2 [7.1, 18.8] | 7.6 |  | +3.9 [-0.3, +12.2] |
| D_T0_ip | all | CV | 21 | 18.8 [11.0, 27.9] | 18.8 |  |  |
| D_T0_ip | all | C2 | 21 | 7.3 [5.0, 10.4] | -5.0 | -3.9 [-12.2, +0.3] |  |
| D_T0_ip | all | C1 | 21 | 4.8 [3.3, 8.6] | -1.9 | -6.5 [-14.7, +0.1] | -2.6 [-4.3, +2.3] |
| D_T0_ip | all | BL25 | 21 | 11.9 [5.3, 20.6] | 11.9 |  |  |
| D_T0_ip | all | BL50 | 21 | 6.0 [2.2, 13.4] | 3.6 |  |  |
| D_T0_ip | all | P4 | 21 | 8.3 [1.8, 13.4] | 4.8 |  |  |
| D_T2_ip | all | R0 | 21 | 5.8 [1.6, 11.7] | 0.2 |  | -1.6 [-8.0, +5.0] |
| D_T2_ip | all | CV | 21 | 20.6 [5.9, 24.6] | 20.6 |  |  |
| D_T2_ip | all | C2 | 21 | 7.3 [5.8, 11.7] | -7.3 | +1.6 [-5.0, +8.0] |  |
| D_T2_ip | all | C1 | 21 | 6.7 [5.0, 9.0] | -2.1 | +0.9 [-6.6, +5.7] | -0.7 [-4.9, +1.9] |
| D_T2_ip | all | BL25 | 21 | 13.3 [6.6, 18.6] | 13.3 |  |  |
| D_T2_ip | all | BL50 | 21 | 8.5 [6.5, 11.3] | 6.5 |  |  |
| D_T2_ip | all | P4 | 21 | 8.5 [4.0, 10.5] | 4.0 |  |  |
<!-- end: q3_plates_cells -->

**Repeat captures**

For the validation plates with three captures the table gives, per arm, the median over items of the largest absolute log-ratio between two captures of the same item. It measures how far the estimate moves between scans of the same plate. Volumes are floored at one millilitre before the logarithm.

<!-- block: q3_repeat -->
**Repeat captures: validation plates with three captures (C_T2_ip, C_R2_ip, C_R3_ip), items found in all three; per item the largest absolute log-ratio between two captures, median over items (natural log units; intervals are scene clusters)**

| arm | items | plates | median largest log-ratio | as a factor, percent | minus R0, scene | minus C2, scene |
|---|---|---|---|---|---|---|
| R0 | 366 | 92 | 0.0817 [0.0586, 0.1065] | 8.5121 |  | +0.0475 [+0.0286, +0.0686] |
| CV | 366 | 92 | 0.0770 [0.0587, 0.0971] | 8.0025 |  |  |
| C2 | 366 | 92 | 0.0342 [0.0271, 0.0445] | 3.4780 | -0.0475 [-0.0686, -0.0286] |  |
| C1 | 366 | 92 | 0.0408 [0.0332, 0.0499] | 4.1649 | -0.0409 [-0.0626, -0.0232] | +0.0066 [+0.0006, +0.0101] |
| BL25 | 366 | 92 | 0.0640 [0.0512, 0.0810] | 6.6046 |  |  |
| BL50 | 366 | 92 | 0.0527 [0.0408, 0.0674] | 5.4069 |  |  |
| P4 | 366 | 92 | 0.0492 [0.0385, 0.0616] | 5.0414 |  |  |
<!-- end: q3_repeat -->

### Q4: equivalent thickness of the error on the small items

The equivalent thickness is `d = 10 (V - Vt) / A` in mm, with `A` the footprint in square centimetres of the item. The tables give its median and quartiles on the T2 FIT rows, per band, sensor model and arm (C2 and CV), and the same split by whether the dish offset sits at its floor. The signed median and the median APE of the same rows are next to it. The reading table applies the rule of Q4 of the declaration mechanically. The ratio limit of that table is the worker's reading of "about constant"; the declaration gives no number.

<!-- block: q4_thickness -->
**Equivalent thickness d = 10 (V - Vt) / A in mm, T2 FIT rows, iphone_v2**

| band | n | C2 d, median [q25, q75] mm | C2 signed median % | C2 median APE % | CV d, median [q25, q75] mm | CV signed median % | CV median APE % |
|---|---|---|---|---|---|---|---|
| <10 | 88 | 2.95 [1.96, 3.84] | 160.20 | 160.20 | 2.96 [1.61, 4.31] | 157.27 | 157.27 |
| 10-20 | 325 | 1.29 [0.08, 2.33] | 14.50 | 16.16 | 2.50 [1.23, 4.53] | 28.37 | 28.72 |
| 20-40 | 220 | 0.73 [-0.64, 2.33] | 6.77 | 12.67 | 3.13 [1.32, 5.03] | 24.88 | 24.88 |
| 40-80 | 206 | -0.56 [-2.08, 1.34] | -2.96 | 9.47 | 2.60 [0.57, 4.81] | 14.12 | 14.57 |
| >=80 | 253 | -1.59 [-3.19, 0.37] | -5.95 | 8.38 | 2.13 [0.48, 4.40] | 10.13 | 10.50 |
| all | 1092 | 0.50 [-1.29, 2.20] | 4.05 | 12.49 | 2.59 [0.99, 4.67] | 19.78 | 20.72 |

**The same split by the dish offset (f_sl_dish_dz_mm at its 5 mm floor, above it, missing), iphone_v2**

| band | dish offset | n | C2 d, median [q25, q75] mm | CV d, median [q25, q75] mm |
|---|---|---|---|---|
| <10 | at floor | 48 | 3.07 [1.96, 3.75] | 2.71 [0.87, 4.31] |
| <10 | above floor | 40 | 2.82 [2.15, 3.84] | 3.10 [2.02, 4.40] |
| <10 | missing | 0 |  |  |
| 10-20 | at floor | 177 | 0.69 [-0.43, 2.04] | 2.18 [0.80, 3.78] |
| 10-20 | above floor | 146 | 1.74 [0.78, 2.48] | 3.18 [1.83, 5.09] |
| 10-20 | missing | 2 | -0.56 [-1.29, 0.18] | 3.32 [2.10, 4.55] |
| 20-40 | at floor | 132 | 0.35 [-0.90, 2.14] | 2.78 [0.91, 4.83] |
| 20-40 | above floor | 88 | 1.28 [0.06, 2.81] | 3.42 [1.68, 5.76] |
| 20-40 | missing | 0 |  |  |
| 40-80 | at floor | 111 | -0.69 [-2.05, 1.35] | 2.56 [0.31, 4.24] |
| 40-80 | above floor | 92 | -0.29 [-2.03, 1.37] | 2.72 [1.11, 5.49] |
| 40-80 | missing | 3 | -2.97 [-4.10, -2.92] | -0.84 [-3.92, 1.67] |
| >=80 | at floor | 157 | -1.52 [-3.19, 0.46] | 2.02 [0.45, 3.97] |
| >=80 | above floor | 92 | -1.64 [-3.03, 0.12] | 2.72 [0.94, 4.95] |
| >=80 | missing | 4 | -5.32 [-8.33, -3.34] | 0.47 [-3.89, 2.83] |
| all | at floor | 625 | 0.19 [-1.44, 1.90] | 2.32 [0.64, 4.25] |
| all | above floor | 458 | 1.03 [-0.79, 2.46] | 3.10 [1.49, 5.26] |
| all | missing | 9 | -2.97 [-5.23, -2.02] | 0.72 [-0.84, 4.17] |

**Equivalent thickness d = 10 (V - Vt) / A in mm, T2 FIT rows, lidar_v3b**

| band | n | C2 d, median [q25, q75] mm | C2 signed median % | C2 median APE % | CV d, median [q25, q75] mm | CV signed median % | CV median APE % |
|---|---|---|---|---|---|---|---|
| <10 | 88 | 2.97 [1.67, 4.28] | 143.18 | 143.18 | 2.15 [0.51, 4.18] | 120.85 | 120.85 |
| 10-20 | 325 | 1.46 [0.05, 2.97] | 15.21 | 19.09 | 2.14 [-0.11, 4.63] | 23.57 | 30.70 |
| 20-40 | 220 | 1.22 [-0.25, 2.66] | 10.38 | 14.15 | 2.24 [0.39, 4.84] | 20.35 | 24.22 |
| 40-80 | 206 | 0.25 [-1.35, 2.01] | 1.47 | 10.28 | 2.38 [-0.30, 5.27] | 13.77 | 17.73 |
| >=80 | 253 | -0.32 [-1.68, 1.16] | -1.05 | 6.21 | 2.20 [-0.20, 4.80] | 8.62 | 10.46 |
| all | 1092 | 0.88 [-0.70, 2.52] | 6.86 | 12.70 | 2.23 [-0.06, 4.80] | 17.21 | 21.99 |

**The same split by the dish offset (f_sl_dish_dz_mm at its 5 mm floor, above it, missing), lidar_v3b**

| band | dish offset | n | C2 d, median [q25, q75] mm | CV d, median [q25, q75] mm |
|---|---|---|---|---|
| <10 | at floor | 30 | 2.94 [0.66, 4.34] | 2.15 [0.47, 3.54] |
| <10 | above floor | 57 | 3.01 [1.86, 4.09] | 2.62 [0.60, 4.26] |
| <10 | missing | 1 | 1.97 [1.97, 1.97] | -1.47 [-1.47, -1.47] |
| 10-20 | at floor | 123 | 1.65 [-0.07, 3.08] | 2.14 [0.32, 4.69] |
| 10-20 | above floor | 199 | 1.44 [0.19, 2.85] | 2.19 [-0.29, 4.68] |
| 10-20 | missing | 3 | 1.53 [-1.78, 2.69] | -0.75 [-4.58, 1.85] |
| 20-40 | at floor | 83 | 0.92 [-0.38, 2.60] | 2.78 [0.74, 5.62] |
| 20-40 | above floor | 135 | 1.40 [-0.14, 2.78] | 2.12 [0.22, 4.14] |
| 20-40 | missing | 2 | -5.57 [-7.84, -3.29] | -7.25 [-8.30, -6.20] |
| 40-80 | at floor | 67 | -0.11 [-1.48, 2.23] | 1.80 [-0.17, 5.15] |
| 40-80 | above floor | 137 | 0.45 [-1.19, 2.01] | 2.60 [-0.33, 5.28] |
| 40-80 | missing | 2 | -5.05 [-5.25, -4.86] | -4.10 [-5.10, -3.11] |
| >=80 | at floor | 93 | 0.05 [-1.57, 1.59] | 2.51 [0.25, 4.80] |
| >=80 | above floor | 156 | -0.57 [-1.68, 0.80] | 1.69 [-0.35, 5.27] |
| >=80 | missing | 4 | -10.34 [-12.71, -6.41] | -8.28 [-10.41, -4.38] |
| all | at floor | 396 | 0.88 [-0.72, 2.79] | 2.43 [0.29, 4.90] |
| all | above floor | 684 | 0.92 [-0.64, 2.37] | 2.18 [-0.05, 4.75] |
| all | missing | 12 | -4.88 [-8.51, -0.38] | -5.62 [-8.65, -1.29] |
<!-- end: q4_thickness -->

<!-- block: q4_reading -->
**Q4, the declared reading applied mechanically (the ratio limit 1.5 is the worker's reading of 'about constant'; the declaration gives no number)**

| sensor | arm | d <10 (mm) | d 10-20 (mm) | d 20-40 (mm) | d 40-80 (mm) | d >=80 (mm) | max/min over 10-20, 20-40, 40-80 | flat (ratio up to 1.5, all positive) | grows | median APE falls from 10-20 to 40-80 | reading of Q4 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| iphone_v2 | C2 | 2.95 | 1.29 | 0.73 | -0.56 | -1.59 |  | no | no | yes | neither reading applies |
| iphone_v2 | CV | 2.96 | 2.50 | 3.13 | 2.60 | 2.13 | 1.25 | yes | no | yes | H-layer |
| lidar_v3b | C2 | 2.97 | 1.46 | 1.22 | 0.25 | -0.32 | 5.79 | no | no | yes | neither reading applies |
| lidar_v3b | CV | 2.15 | 2.14 | 2.24 | 2.38 | 2.20 | 1.11 | yes | no | yes | H-layer |
<!-- end: q4_reading -->

## 3. Decision record

This section applies the rule of `0.6` mechanically to the numbers of section 2. Nothing was fitted. The first block lists the four conditions with their numbers and verdicts, the verdict of the absolute bound next to condition 4 (it is not a condition here), the result sentence, the consequence the rule gives for the pre-registration of CONFIRM-2, and the limit sentence that the declaration requires with every report of C1. The second block compares the expectations of `0.7`, which were written before the run, with what came out. The readings of "no better", "within" and "roughly constant" that the declaration leaves open are given in section 6.

<!-- block: decision -->
**The four conditions of 0.6, applied mechanically**

| condition | numbers | verdict |
|---|---|---|
| 1: score(C1) - score(R0), family clusters, upper end below 0 | -2.801 [-4.102, -1.311] | pass |
| 2: G4, median APE C1 - R0 on the validation plates, at most 1.0 | -1.645 (C1 7.549, R0 9.194) | pass |
| 3: items of 80 mL and above, T2 FIT, median APE C1 - R0, at most 1.0, iphone_v2 | -1.985 (C1 6.609, R0 8.595) | pass |
| 3: the same under lidar_v3b nominal | -2.097 (C1 5.997, R0 8.093) | pass |
| 3: both sensor models |  | pass |
| 4: absolute signed median of C1 not larger than that of R0, T2 FIT, iphone_v2 | 7.537 against 12.948 | pass |
| 4: the same under lidar_v3b nominal | 8.888 against 9.520 | pass |
| 4: both sensor models |  | pass |

**The absolute bound of guard 4 of SIZE_POLICY 0.8, next to condition 4 (it is not a condition here)**

| sensor model | signed median of C1 | within +-5 percent (C1) | signed median of R0 | within +-5 percent (R0) |
|---|---|---|---|---|
| iphone_v2 | 7.537 | fail | 12.948 | fail |
| lidar_v3b | 8.888 | fail | 9.520 | fail |

Condition 1 at the 100 other seeds (20270001 to 20270100), family clusters: the upper end is below 0 at 100 of 100 seeds; the interval excludes 0 at 100 of 100.
Same, scene clusters (read-out): upper end below 0 at 100 of 100; excludes 0 at 100 of 100.

Failing conditions: none.

Result of the rule: C1 carries over to plates.

By 0.6 the pre-registration of CONFIRM-2 names C1 as the primary volume arm against R0.

Limit of every report of C1: the only weighed real foods do not support the blend over the shipped gate.
<!-- end: decision -->

<!-- block: expectations -->
**Expectations of 0.7 against what came out**

| expectation of 0.7 | what came out | held or failed |
|---|---|---|
| G4 passes: C1 between 7.5 and 9.5 on the validation plates, signed median between -6 and -2. | G4 passes (C1 minus R0 -1.645); C1 7.55 on the validation plates, signed median -2.80 | held |
| score(C1) between 12.0 and 14.5; the difference to R0 between -4.9 and -2.4, with an interval that excludes 0. | score(C1) 14.10; difference to R0 -2.80 [-4.10, -1.31] (family clusters) | held |
| Below 10 mL C1 is no better than R0 (both above 100 %). | median APE below 10 mL, T2 FIT rows: ip: R0 140.8, C1 157.0; v3b: R0 101.7, C1 134.2 | held |
| At 80 mL and above C1 is within 1 point of R0. | median APE at 80 mL and above, T2 FIT rows: ip: R0 8.59, C1 6.61 (difference -1.99); v3b: R0 8.09, C1 6.00 (difference -2.10) | failed |
| Condition 4 holds (the signed median of C1 is nearer 0 than R0's), while the absolute +-5 bound fails under at least one sensor model. | signed medians C1 / R0: ip: +7.54 / +12.95; v3b: +8.89 / +9.52; condition 4 holds; the absolute bound of 5 percent fails for C1 under iphone_v2, lidar_v3b | held |
| H-layer: no number is predicted for d; the planner expects it to be roughly constant between 10 and 80 mL. | d in 10-20 / 20-40 / 40-80 mL, T2 FIT rows (ip/C2: d 1.29 / 0.73 / -0.56 mm, max/min not defined (a band median is not positive); ip/CV: d 2.50 / 3.13 / 2.60 mm, max/min 1.25; v3b/C2: d 1.46 / 1.22 / 0.25 mm, max/min 5.79; v3b/CV: d 2.14 / 2.24 / 2.38 mm, max/min 1.11); flat in 2 of 4 arm and sensor cases | mixed |
<!-- end: expectations -->

## 4. HOLD items

The HOLD items were scored once, after the decision record was committed; a test of the test file checks the order of the commits. The label of every table of this section is: families not used for the decision. The cells are the three cells of the sealed set; the HOLD items of the older plates are listed per item. The tables repeat the metrics and intervals of section 2 for these items: per cell, by band and by gate path, the score of the two T2 cells with its paired differences, the per-plate totals (over the HOLD items of the plate, and over all items of the plate), and the equivalent thickness as a read-out. The HOLD families hold three of the five thin families, so the smallest bands carry many more items here than among the FIT rows. Nothing was chosen or changed after this stage, and the verdict of section 3 is not recomputed from it.

**Items scored**

<!-- block: hold_rows -->
**HOLD items scored once, after the decision record was committed (families not used for the decision)**

| cell | HOLD items |
|---|---|
| A_T0_ip | 514 |
| A_T2_ip | 513 |
| A_T2_v3b | 512 |

HOLD items of the older plates (set D): 2 per cell, listed below, not scored as a cell.
<!-- end: hold_rows -->

**Per cell**

<!-- block: hold_cells -->
**HOLD items, families not used for the decision: rows**

| unit | n | plates | families |
|---|---|---|---|
| A_T0_ip | 514 | 243 | 11 |
| A_T2_ip | 513 | 243 | 11 |
| A_T2_v3b | 512 | 243 | 11 |

**HOLD items, families not used for the decision: median APE (percent)**

| unit | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| A_T0_ip | 514 | 21.5 | 24.2 | 12.9 | 14.5 | 20.9 | 17.7 |
| A_T2_ip | 513 | 17.9 | 22.5 | 13.7 | 13.9 | 18.9 | 16.2 |
| A_T2_v3b | 512 | 18.8 | 22.9 | 13.1 | 13.7 | 18.7 | 15.9 |

**HOLD items, families not used for the decision: signed median (percent)**

| unit | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| A_T0_ip | 514 | 18.8 | 22.5 | 6.6 | 10.3 | 18.4 | 14.3 |
| A_T2_ip | 513 | 14.1 | 20.1 | 4.7 | 7.7 | 15.2 | 11.3 |
| A_T2_v3b | 512 | 2.0 | 8.8 | 2.5 | 3.3 | 6.5 | 5.1 |

**HOLD items, families not used for the decision: mean APE (percent)**

| unit | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| A_T0_ip | 514 | 37.1 | 39.7 | 28.9 | 30.5 | 36.0 | 32.9 |
| A_T2_ip | 513 | 33.0 | 36.2 | 28.6 | 29.0 | 32.9 | 30.6 |
| A_T2_v3b | 512 | 32.3 | 36.2 | 28.3 | 28.6 | 32.8 | 30.2 |

**HOLD items, families not used for the decision: p90 of the APE (percent)**

| unit | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| A_T0_ip | 514 | 97.8 | 103.4 | 86.5 | 90.2 | 95.8 | 94.2 |
| A_T2_ip | 513 | 84.3 | 89.4 | 81.1 | 80.1 | 86.4 | 84.2 |
| A_T2_v3b | 512 | 82.1 | 86.1 | 79.6 | 75.5 | 77.6 | 75.3 |

**HOLD items, families not used for the decision: share of items with APE up to 10 percent**

| unit | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| A_T0_ip | 514 | 0.257 | 0.216 | 0.418 | 0.401 | 0.274 | 0.356 |
| A_T2_ip | 513 | 0.300 | 0.253 | 0.388 | 0.411 | 0.302 | 0.378 |
| A_T2_v3b | 512 | 0.291 | 0.223 | 0.393 | 0.391 | 0.291 | 0.352 |

**HOLD items, families not used for the decision: C1 minus R0 and C1 minus C2, difference of the median APE in points, [95 % interval]**

| unit | n | C1 - R0, family | C1 - R0, scene | C1 - C2, family | C1 - C2, scene |
|---|---|---|---|---|---|
| A_T0_ip | 514 | -7.0 [-10.5, -2.7] | -7.0 [-9.1, -4.7] | +1.7 [-1.5, +2.7] | +1.7 [+0.5, +2.7] |
| A_T2_ip | 513 | -4.0 [-7.6, +0.0] | -4.0 [-6.9, -1.7] | +0.2 [-1.8, +2.0] | +0.2 [-1.7, +2.0] |
| A_T2_v3b | 512 | -5.1 [-7.0, -2.6] | -5.1 [-7.3, -3.0] | +0.6 [-1.1, +2.5] | +0.6 [-0.6, +1.7] |
<!-- end: hold_cells -->

**Score of the HOLD items of the sealed set**

<!-- block: hold_score -->
**Score of the HOLD items of set A (the larger of the two T2 medians), families not used for the decision**

| arm | T2 iphone_v2 | T2 lidar_v3b | score | score, family clusters | score, scene clusters |
|---|---|---|---|---|---|
| R0 | 17.86 | 18.85 | 18.85 | 18.85 [12.74, 32.03] | 18.85 [16.91, 22.13] |
| CV | 22.51 | 22.87 | 22.87 | 22.87 [16.00, 35.03] | 22.87 [20.61, 26.31] |
| C2 | 13.69 | 13.13 | 13.69 | 13.69 [8.38, 26.48] | 13.69 [12.40, 15.83] |
| C1 | 13.86 | 13.74 | 13.86 | 13.86 [8.02, 27.01] | 13.86 [12.20, 17.31] |
| BL25 | 18.94 | 18.68 | 18.94 | 18.94 [12.92, 31.18] | 18.94 [17.67, 22.01] |
| BL50 | 16.25 | 15.91 | 16.25 | 16.25 [10.05, 28.65] | 16.25 [14.57, 19.16] |

| difference of scores | family clusters | scene clusters |
|---|---|---|
| C1 minus R0 | -4.99 [-7.01, -1.87] | -4.99 [-7.13, -2.59] |
| C1 minus C2 | +0.17 [-1.47, +2.07] | +0.17 [-1.11, +1.96] |
| C2 minus R0 | -5.16 [-7.74, -2.22] | -5.16 [-7.71, -3.26] |
| CV minus R0 | +4.02 [+1.30, +5.93] | +4.02 [+2.04, +6.27] |
| BL25 minus R0 | +0.09 [-1.84, +1.85] | +0.09 [-1.58, +2.35] |
| BL50 minus R0 | -2.60 [-4.57, -0.31] | -2.60 [-4.67, -0.59] |
| C1 minus CV | -9.01 [-11.44, -4.56] | -9.01 [-11.13, -6.68] |
<!-- end: hold_score -->

**By true-volume band**

<!-- block: hold_band -->
**A_T0_ip, HOLD items, by true-volume band: median APE (percent)**

| band | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| <10 | 231 | 32.4 | 34.7 | 25.5 | 26.6 | 31.4 | 29.5 |
| 10-20 | 63 | 65.6 | 104.7 | 67.7 | 77.5 | 95.9 | 87.4 |
| 20-40 | 103 | 16.4 | 22.7 | 7.4 | 9.3 | 17.7 | 12.7 |
| 40-80 | 58 | 13.8 | 16.2 | 5.3 | 5.7 | 12.6 | 9.2 |
| >=80 | 59 | 7.0 | 7.0 | 8.1 | 5.2 | 4.7 | 4.3 |

**A_T0_ip, HOLD items, by true-volume band: signed median (percent)**

| band | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| <10 | 231 | 30.1 | 32.4 | 21.4 | 23.3 | 28.3 | 25.2 |
| 10-20 | 63 | 65.6 | 104.7 | 67.7 | 77.5 | 95.9 | 87.4 |
| 20-40 | 103 | 15.1 | 22.2 | 2.1 | 6.3 | 17.4 | 11.2 |
| 40-80 | 58 | 13.3 | 16.1 | -0.0 | 3.9 | 11.9 | 8.1 |
| >=80 | 59 | 5.1 | 7.0 | -8.1 | -4.4 | 2.7 | -0.9 |

**A_T0_ip, HOLD items, by true-volume band: C1 minus R0 and C1 minus C2, difference of the median APE in points, [95 % interval]**

| band | n | C1 - R0, family | C1 - R0, scene | C1 - C2, family | C1 - C2, scene |
|---|---|---|---|---|---|
| <10 | 231 | -5.8 [-10.4, -1.2] | -5.8 [-8.5, -1.8] | +1.2 [+0.5, +3.2] | +1.2 [-0.0, +3.3] |
| 10-20 | 63 | +11.9 [-24.1, +9.3] | +11.9 [-34.6, +11.9] | +9.7 [+0.6, +17.5] | +9.7 [-2.8, +16.0] |
| 20-40 | 103 | -7.1 [-10.2, +3.2] | -7.1 [-11.3, -5.2] | +1.9 [-1.2, +2.7] | +1.9 [+0.1, +3.4] |
| 40-80 | 58 | -8.1 [-14.3, -4.8] | -8.1 [-11.4, -5.6] | +0.4 [-1.4, +3.6] | +0.4 [-1.4, +2.1] |
| >=80 | 59 | -1.8 [-4.5, +2.1] | -1.8 [-4.8, +0.9] | -2.8 [-3.2, -0.2] | -2.8 [-4.0, -1.0] |

**A_T2_ip, HOLD items, by true-volume band: median APE (percent)**

| band | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| <10 | 230 | 31.5 | 32.4 | 26.8 | 27.3 | 30.9 | 28.6 |
| 10-20 | 63 | 49.3 | 57.9 | 55.0 | 65.8 | 64.0 | 68.1 |
| 20-40 | 103 | 11.9 | 19.3 | 7.4 | 8.2 | 14.9 | 10.5 |
| 40-80 | 58 | 13.4 | 16.6 | 6.4 | 5.6 | 11.9 | 7.9 |
| >=80 | 59 | 5.8 | 5.8 | 8.9 | 5.6 | 4.6 | 3.9 |

**A_T2_ip, HOLD items, by true-volume band: signed median (percent)**

| band | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| <10 | 230 | 26.6 | 30.2 | 20.7 | 22.2 | 28.2 | 24.6 |
| 10-20 | 63 | 42.6 | 57.7 | 49.3 | 59.2 | 53.4 | 52.0 |
| 20-40 | 103 | 10.1 | 19.3 | -0.7 | 4.9 | 14.5 | 9.1 |
| 40-80 | 58 | 12.5 | 16.3 | -0.8 | 3.1 | 11.7 | 7.3 |
| >=80 | 59 | 2.2 | 5.3 | -8.9 | -5.4 | 0.9 | -2.4 |

**A_T2_ip, HOLD items, by true-volume band: C1 minus R0 and C1 minus C2, difference of the median APE in points, [95 % interval]**

| band | n | C1 - R0, family | C1 - R0, scene | C1 - C2, family | C1 - C2, scene |
|---|---|---|---|---|---|
| <10 | 230 | -4.1 [-4.4, +2.1] | -4.1 [-6.8, +0.4] | +0.5 [-1.1, +5.2] | +0.5 [-1.1, +3.1] |
| 10-20 | 63 | +16.5 [-16.3, +16.5] | +16.5 [-16.3, +20.1] | +10.8 [-0.2, +11.3] | +10.8 [-4.3, +19.2] |
| 20-40 | 103 | -3.7 [-5.5, -1.5] | -3.7 [-6.8, -1.7] | +0.8 [+0.4, +1.6] | +0.8 [-0.5, +2.5] |
| 40-80 | 58 | -7.8 [-13.2, -7.1] | -7.8 [-10.9, -4.5] | -0.8 [-2.1, -0.4] | -0.8 [-2.2, +1.4] |
| >=80 | 59 | -0.2 [-1.8, +2.1] | -0.2 [-2.7, +1.5] | -3.3 [-3.8, -0.7] | -3.3 [-4.5, -1.8] |

**A_T2_v3b, HOLD items, by true-volume band: median APE (percent)**

| band | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| <10 | 229 | 30.5 | 32.7 | 23.3 | 26.3 | 30.8 | 27.2 |
| 10-20 | 63 | 73.8 | 89.5 | 89.8 | 98.9 | 88.5 | 97.6 |
| 20-40 | 103 | 13.5 | 18.8 | 8.0 | 9.0 | 15.0 | 11.3 |
| 40-80 | 58 | 11.0 | 15.5 | 6.2 | 7.0 | 12.0 | 9.2 |
| >=80 | 59 | 7.6 | 9.3 | 5.1 | 4.8 | 6.2 | 6.1 |

**A_T2_v3b, HOLD items, by true-volume band: signed median (percent)**

| band | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| <10 | 229 | -0.5 | 0.1 | 13.2 | 8.2 | 4.1 | 7.6 |
| 10-20 | 63 | 73.8 | 76.0 | 89.8 | 98.9 | 86.5 | 97.6 |
| 20-40 | 103 | 1.8 | 12.4 | 0.1 | 1.9 | 8.9 | 5.6 |
| 40-80 | 58 | -0.4 | 5.5 | -3.7 | -1.4 | 3.3 | 0.7 |
| >=80 | 59 | 0.9 | 4.9 | -4.5 | -2.2 | 1.5 | -0.5 |

**A_T2_v3b, HOLD items, by true-volume band: C1 minus R0 and C1 minus C2, difference of the median APE in points, [95 % interval]**

| band | n | C1 - R0, family | C1 - R0, scene | C1 - C2, family | C1 - C2, scene |
|---|---|---|---|---|---|
| <10 | 229 | -4.2 [-6.0, +1.3] | -4.2 [-7.7, +0.2] | +2.9 [-0.7, +3.4] | +2.9 [-0.8, +4.5] |
| 10-20 | 63 | +25.1 [-12.4, +31.0] | +25.1 [-15.9, +35.6] | +9.0 [-1.2, +11.6] | +9.0 [-12.5, +18.3] |
| 20-40 | 103 | -4.5 [-11.4, -3.7] | -4.5 [-7.3, -2.1] | +0.9 [-0.3, +2.4] | +0.9 [-1.2, +3.2] |
| 40-80 | 58 | -4.1 [-5.4, +5.8] | -4.1 [-6.1, -0.5] | +0.7 [-0.9, +5.8] | +0.7 [-1.3, +3.8] |
| >=80 | 59 | -2.7 [-7.6, -0.4] | -2.7 [-6.5, +0.4] | -0.2 [-1.2, +1.7] | -0.2 [-1.5, +1.3] |
<!-- end: hold_band -->

**By gate path of the plate**

<!-- block: hold_path -->
**A_T0_ip, HOLD items, by gate path of the plate: median APE (percent)**

| path | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| carve | 434 | 22.7 | 22.7 | 12.3 | 14.3 | 19.4 | 17.0 |
| plane | 80 | 14.7 | 30.6 | 14.7 | 16.6 | 24.5 | 18.7 |

**A_T0_ip, HOLD items, by gate path of the plate: signed median (percent)**

| path | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| carve | 434 | 21.2 | 21.2 | 6.7 | 10.1 | 17.8 | 13.4 |
| plane | 80 | 6.2 | 28.0 | 6.2 | 10.3 | 22.0 | 16.4 |

**A_T0_ip, HOLD items, by gate path of the plate: C1 minus R0 and C1 minus C2, difference of the median APE in points, [95 % interval]**

| path | n | C1 - R0, family | C1 - R0, scene | C1 - C2, family | C1 - C2, scene |
|---|---|---|---|---|---|
| carve | 434 | -8.4 [-12.4, -3.5] | -8.4 [-10.6, -6.3] | +2.0 [-1.6, +3.0] | +2.0 [+0.5, +3.0] |
| plane | 80 | +1.9 [-2.6, +4.7] | +1.9 [-2.2, +5.3] | +1.9 [-2.6, +4.7] | +1.9 [-2.2, +5.3] |

**A_T2_ip, HOLD items, by gate path of the plate: median APE (percent)**

| path | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| carve | 399 | 18.8 | 18.8 | 12.6 | 12.2 | 16.1 | 14.3 |
| plane | 114 | 16.7 | 29.7 | 16.7 | 17.5 | 25.8 | 21.6 |

**A_T2_ip, HOLD items, by gate path of the plate: signed median (percent)**

| path | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| carve | 399 | 16.6 | 16.6 | 4.6 | 7.5 | 13.0 | 10.5 |
| plane | 114 | 5.5 | 26.5 | 5.5 | 9.9 | 20.7 | 15.9 |

**A_T2_ip, HOLD items, by gate path of the plate: C1 minus R0 and C1 minus C2, difference of the median APE in points, [95 % interval]**

| path | n | C1 - R0, family | C1 - R0, scene | C1 - C2, family | C1 - C2, scene |
|---|---|---|---|---|---|
| carve | 399 | -6.6 [-9.7, -0.6] | -6.6 [-9.2, -3.3] | -0.5 [-1.9, +2.1] | -0.5 [-1.6, +2.0] |
| plane | 114 | +0.8 [-2.9, +4.4] | +0.8 [-2.9, +4.6] | +0.8 [-2.9, +4.4] | +0.8 [-2.9, +4.6] |

**A_T2_v3b, HOLD items, by gate path of the plate: median APE (percent)**

| path | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| carve | 378 | 20.2 | 20.2 | 12.8 | 13.2 | 17.9 | 15.4 |
| plane | 134 | 14.4 | 30.6 | 14.4 | 16.8 | 24.3 | 19.1 |

**A_T2_v3b, HOLD items, by gate path of the plate: signed median (percent)**

| path | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| carve | 378 | 1.4 | 1.4 | 1.7 | 1.5 | 1.6 | 1.5 |
| plane | 134 | 3.8 | 23.5 | 3.8 | 7.5 | 18.4 | 12.8 |

**A_T2_v3b, HOLD items, by gate path of the plate: C1 minus R0 and C1 minus C2, difference of the median APE in points, [95 % interval]**

| path | n | C1 - R0, family | C1 - R0, scene | C1 - C2, family | C1 - C2, scene |
|---|---|---|---|---|---|
| carve | 378 | -7.0 [-9.6, -4.6] | -7.0 [-10.3, -4.7] | +0.4 [-1.5, +2.6] | +0.4 [-0.9, +1.5] |
| plane | 134 | +2.4 [-1.8, +4.4] | +2.4 [-1.4, +4.6] | +2.4 [-1.8, +4.4] | +2.4 [-1.4, +4.6] |
<!-- end: hold_path -->

**Per-plate totals, HOLD items of the plate only**

<!-- block: hold_plates -->
**Per-plate total volume: APE of the sum of the items against the sum of the true volumes, median over plates (percent); intervals are scene clusters, [95 % interval]**

| unit | plates | arm | n plates | median total APE | median signed total error | minus R0 | minus C2 |
|---|---|---|---|---|---|---|---|
| A_T0_ip | all | R0 | 243 | 19.4 [15.5, 21.9] | 18.7 |  | +8.7 [+5.3, +11.1] |
| A_T0_ip | all | CV | 243 | 21.7 [19.5, 25.3] | 21.5 |  |  |
| A_T0_ip | all | C2 | 243 | 10.7 [8.7, 12.6] | 5.2 | -8.7 [-11.1, -5.3] |  |
| A_T0_ip | all | C1 | 243 | 12.1 [9.2, 14.8] | 8.3 | -7.3 [-9.7, -4.2] | +1.4 [-0.4, +2.8] |
| A_T0_ip | all | BL25 | 243 | 18.0 [15.2, 20.3] | 17.4 |  |  |
| A_T0_ip | all | BL50 | 243 | 14.5 [12.7, 17.1] | 13.4 |  |  |
| A_T0_ip | carve plates | R0 | 204 | 20.7 [17.3, 24.3] | 20.4 |  | +10.3 [+7.6, +13.0] |
| A_T0_ip | carve plates | CV | 204 | 20.7 [17.3, 24.3] | 20.4 |  |  |
| A_T0_ip | carve plates | C2 | 204 | 10.4 [8.6, 12.9] | 5.3 | -10.3 [-13.0, -7.6] |  |
| A_T0_ip | carve plates | C1 | 204 | 12.0 [8.7, 15.3] | 8.1 | -8.7 [-11.2, -6.3] | +1.6 [-0.6, +3.1] |
| A_T0_ip | carve plates | BL25 | 204 | 17.4 [14.4, 19.9] | 16.1 |  |  |
| A_T0_ip | carve plates | BL50 | 204 | 14.0 [11.6, 16.9] | 12.3 |  |  |
| A_T0_ip | plane plates | R0 | 39 | 11.3 [5.5, 16.2] | 5.0 |  | +0.0 [+0.0, +0.0] |
| A_T0_ip | plane plates | CV | 39 | 27.2 [21.7, 35.1] | 27.2 |  |  |
| A_T0_ip | plane plates | C2 | 39 | 11.3 [5.5, 16.2] | 5.0 | +0.0 [+0.0, +0.0] |  |
| A_T0_ip | plane plates | C1 | 39 | 12.5 [7.6, 19.0] | 10.2 | +1.2 [-2.4, +5.5] | +1.2 [-2.4, +5.5] |
| A_T0_ip | plane plates | BL25 | 39 | 20.2 [15.2, 28.7] | 20.2 |  |  |
| A_T0_ip | plane plates | BL50 | 39 | 15.2 [11.7, 22.6] | 15.1 |  |  |
| A_T2_ip | all | R0 | 243 | 16.2 [14.2, 18.9] | 14.3 |  | +5.8 [+2.9, +8.5] |
| A_T2_ip | all | CV | 243 | 19.4 [17.7, 22.9] | 18.9 |  |  |
| A_T2_ip | all | C2 | 243 | 10.4 [8.8, 13.3] | 3.1 | -5.8 [-8.5, -2.9] |  |
| A_T2_ip | all | C1 | 243 | 11.0 [9.4, 12.5] | 6.3 | -5.1 [-7.3, -3.3] | +0.7 [-1.5, +2.0] |
| A_T2_ip | all | BL25 | 243 | 15.5 [14.0, 19.1] | 14.4 |  |  |
| A_T2_ip | all | BL50 | 243 | 12.6 [10.4, 16.0] | 11.1 |  |  |
| A_T2_ip | carve plates | R0 | 189 | 17.7 [14.3, 21.3] | 16.8 |  | +7.4 [+3.9, +10.2] |
| A_T2_ip | carve plates | CV | 189 | 17.7 [14.3, 21.3] | 16.8 |  |  |
| A_T2_ip | carve plates | C2 | 189 | 10.3 [8.3, 13.2] | 2.9 | -7.4 [-10.2, -3.9] |  |
| A_T2_ip | carve plates | C1 | 189 | 10.5 [9.0, 12.6] | 5.6 | -7.2 [-9.3, -4.4] | +0.2 [-1.7, +1.9] |
| A_T2_ip | carve plates | BL25 | 189 | 14.4 [11.6, 18.2] | 13.2 |  |  |
| A_T2_ip | carve plates | BL50 | 189 | 11.5 [9.6, 15.3] | 9.6 |  |  |
| A_T2_ip | plane plates | R0 | 54 | 12.3 [7.8, 18.6] | 4.5 |  | +0.0 [+0.0, +0.0] |
| A_T2_ip | plane plates | CV | 54 | 26.4 [21.6, 40.3] | 24.3 |  |  |
| A_T2_ip | plane plates | C2 | 54 | 12.3 [7.8, 18.6] | 4.5 | +0.0 [+0.0, +0.0] |  |
| A_T2_ip | plane plates | C1 | 54 | 12.1 [9.3, 18.7] | 9.3 | -0.2 [-3.6, +5.0] | -0.2 [-3.6, +5.0] |
| A_T2_ip | plane plates | BL25 | 54 | 21.0 [15.5, 31.9] | 18.8 |  |  |
| A_T2_ip | plane plates | BL50 | 54 | 15.8 [11.3, 23.9] | 13.0 |  |  |
| A_T2_v3b | all | R0 | 243 | 16.4 [13.5, 18.7] | 5.1 |  | +6.2 [+3.5, +8.7] |
| A_T2_v3b | all | CV | 243 | 20.4 [17.0, 23.2] | 11.7 |  |  |
| A_T2_v3b | all | C2 | 243 | 10.2 [7.7, 12.5] | 1.8 | -6.2 [-8.7, -3.5] |  |
| A_T2_v3b | all | C1 | 243 | 10.9 [8.7, 12.6] | 4.8 | -5.6 [-7.8, -3.5] | +0.6 [-1.1, +2.4] |
| A_T2_v3b | all | BL25 | 243 | 16.4 [13.5, 20.1] | 8.2 |  |  |
| A_T2_v3b | all | BL50 | 243 | 13.3 [10.9, 14.4] | 5.7 |  |  |
| A_T2_v3b | carve plates | R0 | 182 | 16.8 [14.2, 20.6] | 5.0 |  | +6.9 [+4.7, +10.9] |
| A_T2_v3b | carve plates | CV | 182 | 16.8 [14.2, 20.6] | 5.0 |  |  |
| A_T2_v3b | carve plates | C2 | 182 | 9.9 [7.4, 12.0] | 1.1 | -6.9 [-10.9, -4.7] |  |
| A_T2_v3b | carve plates | C1 | 182 | 9.6 [7.7, 12.3] | 0.9 | -7.2 [-10.1, -4.7] | -0.3 [-1.8, +2.2] |
| A_T2_v3b | carve plates | BL25 | 182 | 13.9 [12.0, 17.4] | 3.1 |  |  |
| A_T2_v3b | carve plates | BL50 | 182 | 11.4 [9.2, 14.0] | 1.8 |  |  |
| A_T2_v3b | plane plates | R0 | 61 | 13.3 [7.4, 18.3] | 5.1 |  | +0.0 [+0.0, +0.0] |
| A_T2_v3b | plane plates | CV | 61 | 29.7 [23.5, 41.4] | 29.2 |  |  |
| A_T2_v3b | plane plates | C2 | 61 | 13.3 [7.4, 18.3] | 5.1 | +0.0 [+0.0, +0.0] |  |
| A_T2_v3b | plane plates | C1 | 61 | 13.3 [9.5, 21.9] | 9.7 | +0.0 [-3.5, +5.8] | +0.0 [-3.5, +5.8] |
| A_T2_v3b | plane plates | BL25 | 61 | 23.1 [18.9, 33.9] | 21.6 |  |  |
| A_T2_v3b | plane plates | BL50 | 61 | 16.7 [13.8, 28.1] | 14.5 |  |  |
<!-- end: hold_plates -->

**Per-plate totals, all scored items of the plate (FIT items and HOLD items together)**

<!-- block: hold_plates_all_items -->
**Per-plate total volume: APE of the sum of the items against the sum of the true volumes, median over plates (percent); intervals are scene clusters, [95 % interval]**

| unit | plates | arm | n plates | median total APE | median signed total error | minus R0 | minus C2 |
|---|---|---|---|---|---|---|---|
| A_T0_ip | all | R0 | 285 | 20.4 [19.0, 22.8] | 20.4 |  | +10.3 [+9.0, +12.4] |
| A_T0_ip | all | CV | 285 | 24.1 [21.6, 26.8] | 24.1 |  |  |
| A_T0_ip | all | C2 | 285 | 10.1 [8.5, 12.0] | 7.3 | -10.3 [-12.4, -9.0] |  |
| A_T0_ip | all | C1 | 285 | 12.2 [9.9, 15.2] | 11.4 | -8.2 [-10.2, -6.3] | +2.1 [+0.7, +3.8] |
| A_T0_ip | all | BL25 | 285 | 19.9 [17.3, 22.0] | 19.9 |  |  |
| A_T0_ip | all | BL50 | 285 | 15.4 [13.4, 18.1] | 15.3 |  |  |
| A_T2_ip | all | R0 | 285 | 15.1 [12.7, 17.1] | 14.3 |  | +6.3 [+3.9, +8.3] |
| A_T2_ip | all | CV | 285 | 19.6 [17.2, 22.3] | 19.6 |  |  |
| A_T2_ip | all | C2 | 285 | 8.8 [7.6, 10.3] | 4.7 | -6.3 [-8.3, -3.9] |  |
| A_T2_ip | all | C1 | 285 | 9.3 [7.9, 10.7] | 7.9 | -5.8 [-7.5, -3.6] | +0.5 [-0.6, +1.6] |
| A_T2_ip | all | BL25 | 285 | 16.0 [13.9, 17.3] | 15.7 |  |  |
| A_T2_ip | all | BL50 | 285 | 11.5 [10.3, 13.5] | 11.4 |  |  |
| A_T2_v3b | all | R0 | 285 | 14.3 [12.0, 17.0] | 11.2 |  | +3.9 [+2.4, +6.9] |
| A_T2_v3b | all | CV | 285 | 19.8 [17.9, 23.1] | 18.3 |  |  |
| A_T2_v3b | all | C2 | 285 | 10.4 [8.5, 11.7] | 8.2 | -3.9 [-6.9, -2.4] |  |
| A_T2_v3b | all | C1 | 285 | 11.2 [9.0, 14.2] | 8.7 | -3.1 [-5.6, -0.9] | +0.8 [-0.4, +2.9] |
| A_T2_v3b | all | BL25 | 285 | 15.8 [14.1, 19.5] | 14.3 |  |  |
| A_T2_v3b | all | BL50 | 285 | 13.5 [11.1, 16.6] | 11.3 |  |  |
<!-- end: hold_plates_all_items -->

**Equivalent thickness (read-out)**

<!-- block: hold_thickness -->
**Equivalent thickness d in mm, HOLD items of A_T2, iphone_v2 (read-out, families not used for the decision)**

| band | n | C2 d, median [q25, q75] mm | C2 signed median % | CV d, median [q25, q75] mm | CV signed median % |
|---|---|---|---|---|---|
| <10 | 230 | 0.94 [-0.08, 1.88] | 20.66 | 1.30 [0.33, 2.32] | 30.18 |
| 10-20 | 63 | 2.75 [0.14, 5.42] | 49.25 | 3.80 [1.87, 7.25] | 57.70 |
| 20-40 | 103 | -0.11 [-1.05, 0.99] | -0.67 | 2.79 [1.03, 4.61] | 19.28 |
| 40-80 | 58 | -0.13 [-1.06, 0.81] | -0.82 | 2.71 [1.75, 3.85] | 16.27 |
| >=80 | 59 | -2.15 [-3.52, -1.05] | -8.89 | 1.16 [0.12, 2.22] | 5.30 |
| all | 513 | 0.44 [-0.91, 1.48] | 4.75 | 1.83 [0.59, 3.36] | 20.15 |

**Equivalent thickness d in mm, HOLD items of A_T2, lidar_v3b (read-out, families not used for the decision)**

| band | n | C2 d, median [q25, q75] mm | C2 signed median % | CV d, median [q25, q75] mm | CV signed median % |
|---|---|---|---|---|---|
| <10 | 229 | 0.64 [-0.51, 1.57] | 13.17 | 0.01 [-1.43, 1.53] | 0.11 |
| 10-20 | 63 | 4.55 [0.32, 7.07] | 89.82 | 4.18 [1.73, 7.97] | 76.01 |
| 20-40 | 103 | 0.01 [-1.06, 0.92] | 0.09 | 1.70 [-0.89, 3.41] | 12.42 |
| 40-80 | 58 | -0.59 [-1.46, 0.51] | -3.65 | 0.87 [-2.09, 2.48] | 5.49 |
| >=80 | 59 | -1.02 [-2.19, -0.12] | -4.52 | 0.93 [-0.58, 3.89] | 4.86 |
| all | 512 | 0.29 [-0.96, 1.50] | 2.55 | 0.87 [-1.04, 2.66] | 8.76 |
<!-- end: hold_thickness -->

**HOLD items of the older plates, per item**

<!-- block: hold_D_items -->
**HOLD items of the older plates (set D), per item**

| celltag | scene | item_id | name | true_vol_ml | R0 | CV | C2 | C1 | BL25 | BL50 | ape_R0 | ape_CV | ape_C2 | ape_C1 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D_T0_ip | s901002 | 2 | peach | 218.65 | 218.52 | 218.52 | 191.34 | 197.80 | 211.39 | 204.48 | 0.06 | 0.06 | 12.49 | 9.53 |
| D_T2_ip | s901002 | 2 | peach | 218.65 | 207.89 | 207.89 | 182.42 | 188.48 | 201.21 | 194.74 | 4.92 | 4.92 | 16.57 | 13.80 |
<!-- end: hold_D_items -->

## 5. Reproduce

All commands run from `pipeline/` of the repository. Every stage except `slim` reads `results/fullplates/stage1/rows_slim.csv.gz`, the published tables of `results/sizepolicy/` and `results/frozen2/hold_families.txt`. A stage after the identity gate refuses to run unless `identity.json` and the module are committed; the HOLD stage refuses to run unless the decision record is committed, and it runs once.

```
python -m pytest tests/test_fullplates_blend.py -q
python -m eval.fullplates_blend slim            # only with the two source files of SOURCES.json; rebuilds rows_slim.csv.gz
python -m eval.fullplates_blend identity        # declaration 0.5 -> identity.json
python -m eval.fullplates_blend core            # -> core.json
python -m eval.fullplates_blend tables          # -> cells.csv, strata_band.csv, strata_path.csv, strata_nbr.csv
python -m eval.fullplates_blend plates          # -> plates.csv
python -m eval.fullplates_blend repeat          # -> repeat.csv, repeat_items.csv
python -m eval.fullplates_blend thick           # -> thickness.csv
python -m eval.fullplates_blend seeds --cluster family
python -m eval.fullplates_blend seeds --cluster scene
python -m eval.fullplates_blend decide          # -> decision.json, TABLES.md
python -m eval.fullplates_blend doc             # pastes the blocks of TABLES.md into docs/FULL_PLATES.md
python -m eval.fullplates_blend hold            # only after the decision record is committed -> hold_*.csv, hold.json
python -m eval.fullplates_blend doc
python -m tools.fullplates_mutants              # mutation check -> mutants.json
```

An independent re-derivation: copy `rows_slim.csv.gz`, `SOURCES.json` and a copy of this document to a scratch directory and run every stage with `--out <scratch> --allow-dirty` (the decide, doc and hold stages also take `--doc <copy of this document>`; the flag skips only the commit checks; the identity gate, the declaration text and the check that the HOLD output does not exist yet are never skipped), then compare `core.json`, `decision.json` and the CSV files with those of the repository. The bootstrap uses one process; the seed stages take several minutes each.

## 6. Not verified / limits

- The masks are the true ones. The numbers are the ceiling of the estimator on plates, not the pipeline as it runs; the chain's own masks need a re-run of the volume stage on the cluster.
- Every plate set used here was looked at by earlier studies, so every number is development evidence and none is a confirmation. Simulated scenes only; no real plate was scored and no scan, cluster job or chain mask was used.
- The only weighed real foods do not support the blend over the shipped gate. The real-cell guard is not a condition of the rule; the limit sentence of section 3 is the statement the declaration requires.
- The validation plates hold no item in the smallest band, so G4 does not test the small-item regime. The FIT rows hold few thin items because three of the five thin families are HOLD families.
- On plates whose gate refused carving, C1 and CV use a forced carve outside the gate's own domain; the gate-path tables show what that does.
- Readings that the declaration leaves open and that the worker fixed before the numbers existed: a comparison at a limit is inclusive with the tolerance of `docs/SIZE_POLICY.md` A4 (7); in expectation (c) "no better" means that the median APE of C1 is not lower than that of R0; in expectation (d) "within" is two-sided; in expectation (f) and in the Q4 reading "roughly constant" means three positive band medians whose largest is at most the ratio limit of the Q4 reading table times the smallest (`H_RATIO_MAX` in the module). The expectations are judged on the T2 FIT rows under both sensor models, and on the validation plates for (a).
- The per-plate totals of sections 1 to 3 leave out the HOLD items of the plate; the HOLD section also gives totals over all items of the plate.
- The family-clustered intervals of the validation plates rest on a handful of families; the scene-clustered intervals are next to them.
- The seed read-out covers the interval of condition 1; no other interval decides anything. The scene-clustered read-out of the same interval is added without a role in the rule.
- Percentile intervals over few clusters (the HOLD families, the validation families) are wide and need not contain the point value; a few intervals of the band tables of sections 2 and 4 do not. The point values are the medians of the rows; the intervals are the percentiles of the replicate differences.
- `rows_slim.csv.gz` is read with exact float parsing; the build reads the two source files with the default parser, as the published run did, so that the FIT-rows hash equals the published hash.
- `ACD_items_meta.csv` in the planner's folder is stale for the older plates (see the sources block): family and HOLD come from the committed join of `eval.szp_meta`, as in the published run, and the older set has one HOLD item per cell.
- The module gained its decision and HOLD stages after the identity run and before any other result; no function that computes an arm, a statistic, a bootstrap or the rule changed in between (`git diff` of the module between the identity commit and the later ones shows this).
- This stage was not re-derived by an independent worker; section 5 is written so that it can be.

Added after the decision record and the HOLD stage, on the planner's question whether the older plates (set D) are disjoint from the family units of the other sets: the next block gives the facts. The D tables of sections 1 to 3 hold the D items outside the HOLD families, and set D enters no condition of the rule, so the decision record is unchanged. The block is generated by the addendum stage into `results/fullplates/stage1/ADDENDUM.md`; `TABLES.md` and the HOLD output were not touched.

<!-- block: addendum_D -->
**Addendum, added after the decision record and the HOLD stage (2026-12-06 20:47 CST): the older plates (set D) against the family units of the other sets**

| cell | collected | items in HOLD families | items in the tables of sections 1 to 3 | items in sealed-set family units | of those in HOLD families | of those in FIT families | items in train-set family units |
|---|---|---|---|---|---|---|---|
| D_T0_ip | 66 | 1 | 65 | 18 | 1 | 17 | 36 |
| D_T2_ip | 66 | 1 | 65 | 18 | 1 | 17 | 36 |

Family units among the D items: 22; of them shared with the sealed set (27 units): 5 (Avocado, Chicken_Nugget+Chicken_breast+Chicken_tender+Chicken_thighs+Chicken_wings, Gyoza, Peach, Quickbread); shared with the train development set: 13.
Names of the D items in the units shared with the sealed set: avocado, chicken nugget, chicken tender, chicken wings, gyoza, peach, quickbread.
The D item of a HOLD family: D_T0_ip, plate s901002, item 2, name peach, family unit Peach; D_T2_ip, plate s901002, item 2, name peach, family unit Peach. It is left out of every table of sections 1 to 3 (the column of items in the tables is the number of D items there) and is listed in section 4; its family is the lower-case name in the D rows of the planner's joined file and the family unit in this stage.
Rows that enter a condition of the decision: conditions 1, 3 and 4 read the 3673 FIT rows (sets A, B), condition 2 reads the 381 validation items (set C). Set D enters none; its rows appear in the read-out tables only, so the decision record is unchanged.
Set D is therefore not disjoint from the family units of the FIT rows. Nothing is fitted in this stage, so the arms R0, CV, C2, C1, BL25 and BL50 are unaffected; P4 was fitted on the FIT rows, which hold items of those units, so its read-out on set D is not out of family.
<!-- end: addendum_D -->

Facts of the tables that the rule does not use and that differ from what the expectations of `0.7` suggested are listed in the next block, one line each. They are numbers from the tables above, not conclusions.

<!-- block: surprises -->
- Score of C1 minus score of C2 (plane closing alone): +1.40 [-0.58, +2.58] under family clusters, +1.40 [+0.42, +2.27] under scene clusters; the lower score is that of C2 (12.70; C1 14.10, C2 12.70).
- Smallest band (below 10 mL), T2 FIT rows, median APE: iphone_v2 R0 140.8, C1 157.0; lidar_v3b R0 101.7, C1 134.2.
- Largest band (80 mL and above), T2 FIT rows, C1 minus R0 in points: iphone_v2 -1.99, lidar_v3b -2.10.
- Validation plates, C1 minus R0 in points: -1.64 [-2.48, -0.56] under family clusters, -1.64 [-3.30, +0.07] under scene clusters.
- Repeat captures, median largest log-ratio between two captures: R0 0.0817, CV 0.0770, C2 0.0342, C1 0.0408.
- Q4 reading by the declared rule: ip/C2 neither reading applies; ip/CV H-layer; v3b/C2 neither reading applies; v3b/CV H-layer.
<!-- end: surprises -->

The sources block gives the facts of `SOURCES.json` that the limits above refer to.

<!-- block: sources -->
| item | rows | columns | sha256 (first 16) |
|---|---|---|---|
| ACD_items.csv | 4880 | 177 | 9f4c3b0e149e07a5 |
| B_items.csv | 1588 | 177 | b88db22ed1d308b8 |
| rows_slim.csv.gz | 6468 | 25 | c8d238b29158f63a |

Rows with a volume below 1 mL among all 6468 source rows (HOLD items included): stock 19, forced carve 22, plane 8.
Rows without a dish offset (f_sl_dish_dz_mm missing): 59.
HOLD-family items by cell: A_T0_ip 514, A_T2_ip 513, A_T2_v3b 512, D_T0_ip 1, D_T2_ip 1.
HOLD families: Edamame, Cereal bars+Nutrition bars, French_Fry, Biscuits, Sushi, Brownies, Peach, Green_Bean+Green_beans, Pork_Chop, Asparagus, Burrito.
The joined file of the planner's folder (ACD_items_meta.csv, 4880 rows, not used): rows whose family differs from the family unit of the committed join: 132 (cells D_T0_ip, D_T2_ip); rows whose HOLD flag differs: 2 (cells D_T0_ip, D_T2_ip).
<!-- end: sources -->

## 6A. Independent check of stage 1 (planner's note of 2026-12-06 21:19 CST)

A second worker re-derived stage 1 with its own code from section 0 and the slim rows, without reading the first worker's module (commit 76f28737; `pipeline/tools/fullplates_indep.py`, `results/fullplates/indep_stage1/report.md`). 18800 of 18800 compared numbers agree, to 1e-9, and the verdict of section 3 is reproduced: C1 carries over, all four conditions pass. Its first comparison had 2056 differences; both causes were in the checker's own code (intervals it had not yet computed, and a different convention for the intervals of strata), and no point estimate differed at any time.

What the check adds to the reading of section 3:

1. **Condition 4 is the thinnest.** Under `lidar_v3b` the |signed median| is 8.89 for C1 against 9.52 for R0, a margin of 0.63 points; in a paired bootstrap the condition fails in 15.7 % of the family replicates and 15.1 % of the scene replicates. The declaration gave this condition no interval, so it passes as declared, but "the blend is no more biased than the gate" is not a robust statement under that sensor model. Under `iphone_v2` it is 7.54 against 12.95.
2. The checker tried the other reasonable readings of the declaration (its report, R1 to R13): none changes the verdict. For the score difference the worst upper end of an interval among them is -1.10.
3. The intervals of strata are drawn over the clusters of the whole unit, and a replicate in which the stratum is empty is dropped. Section 0 does not fix this; it touches no interval that decides anything.
4. The per-plate totals of the FIT cells are over the FIT items of a plate. Over all items of the plate the medians are lower for every arm (in A_T2_ip: R0 17.14 against 15.12, C2 11.95 against 8.81, C1 12.53 against 9.35). No condition uses them.

Not covered by the check: the slim rows were taken as given (the two source files were not read again), and the 868 table comparisons of the identity gate of section 1 were not repeated.

Stage 3 starts here. Section 7 is the planner's text (`DECL_STAGE3.md`, sha256 ea8479f8caca37a18ef5a591814aa3100fab915449cfcf6d56ecee155b85c9d5), appended verbatim before any corrected volume of a plate item was computed. The sections 0 to 6 above are not edited.

## 7. Stage 3, declaration: the layer (planner's text of 2026-12-06 20:55 CST, written before any corrected volume of a plate item was computed)

### 7.1 What stage 1 showed, and the question

Stage 1 (sections 1 to 4) found, on the T2 FIT rows, that the error of the forced carve is an added layer and not a factor: the equivalent thickness d = 10 (V - Vt) / A of the carve has a median of 2.1 to 3.1 mm in every size band under `iphone_v2` (2.96, 2.50, 3.13, 2.60, 2.13 from the smallest band to the largest) and of 2.1 to 2.4 mm under `lidar_v3b`, while its relative error falls from about +157 % below 10 mL to about +10 % at 80 mL and above. Plane closing carries the same layer on the smallest items (2.95 mm) and loses volume on the large ones (d = -1.59 mm at 80 mL and above under `iphone_v2`). Below 10 mL every arm of stage 1 is above 100 % (R0 140.8, C1 157.0, C2 160.2 under `iphone_v2`), and a quarter of the items of the sealed-type plates are that small.

Question of this stage: **does removing a layer, estimated without labels from the item's own footprint, beat the best arms of stage 1 on plates?** Stage 1's best arms are C2 (plane closing; FIT score 12.70) and C1 (the owner's blend; 14.10; the arm that carries over by the rule of 0.6).

This is a fitted correction (one to four numbers), unlike C1 and C2. The project's earlier fitted corrections did not transfer from simulation to the two weighed real scans (`docs/CORRECTION_REFIT.md`). Everything here is simulation. Section 7.7 says what is checked about that and what cannot be.

### 7.2 Rows

The rows of 0.2 (`results/fullplates/stage1/rows_slim.csv.gz`), plus the per-plate carve consistency `dual_sigma_mm` of the same source files (one value per plate and cell; added to the slim file with a new hash, nothing else changes). FIT rows, HOLD families, sets and cells as in 0.2. Nothing is re-run.

Inputs of a correction are label-free: Vc (forced carve), Vp (plane closing), A = `f_footprint_cm2`, s = `dual_sigma_mm`. No truth, name, family or size band enters a correction.

### 7.3 Candidates

Write layer(V, t) = max(V - t A / 10, 0.2 V) with t in mm, A in cm^2, V in mL: a layer of thickness t over the footprint is removed, and never more than four fifths of the volume (the floor 0.2 is fixed here, not fitted).

| id | rule | fitted | grid |
|---|---|---|---|
| L1 | V = layer(Vc, t) | t | t in {0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0} mm |
| L2 | V = layer(Vc, k s) | k | k in {0.1, 0.2, 0.3, 0.4, 0.5, 0.6} |
| L3 | V = (1 + g) layer(Vp, t) | t, g | t as L1 and 0; g in {0, 0.05, 0.10, 0.15, 0.20, 0.25} |
| L4 | log V = w log F(Vp) + (1 - w) log F(layer(Vc, t)) | t, w | t as L1; w in {0.25, 0.5, 0.75} |
| L5 | log V = w log F((1 + g) layer(Vp, tp)) + (1 - w) log F(layer(Vc, t)) | t, tp, g, w | t, tp in {1.0, 2.0, 3.0}; g in {0, 0.10, 0.20}; w in {0.25, 0.5, 0.75} |

F(v) = max(v, 1 mL) inside the blends, as in C1. List order (used for ties): L1, L2, L3, L4, L5. References, not candidates: R0, C2, C1 (no parameter) and P2 of `docs/SIZE_POLICY.md` 0.5 (one global log-bias on the stock volume, fitted the same way), because that study found the global bias, not "no correction", to be the baseline a correction must beat.

### 7.4 Fitting

Leave-one-family-out over the FIT rows, exactly as `docs/SIZE_POLICY.md` 0.6 and with its code: the fit rows of a fold are all FIT rows (every capture, both sensor models pooled) except the rows of the left-out family and of every scene that holds an item of it; the grid point that minimises the median APE over the fit rows of the fold is taken, ties to the earlier grid point (parameters in the order of the table, each ascending); one parameter set per fold, not per sensor. The out-of-fold output of every FIT row is its prediction. The parameters that would be used afterwards are fitted once on all FIT rows.

### 7.5 Score, selection, success, guards

* **Score** of a candidate = the larger of its leave-one-family-out median APEs on the T2 FIT rows under `iphone_v2` and under `lidar_v3b` (as 0.6 Q2, now out of fold).
* **Selection:** among the candidates within 0.5 points of the best candidate score, the one with the fewest fitted numbers; ties to the earlier in the list.
* **Success:** score(selected) - score(C2) and score(selected) - score(P2) each have a family-clustered 95 % interval whose upper end is below 0 (B = 10 000, seed 20261204, paired draws; the 100-seed read-out of 0.4 for both).
* **Guards**, all on out-of-fold predictions unless stated: (1) items of 80 mL and above, T2 FIT rows: median APE not worse than R0's by more than 1.0 point under either sensor model. (2) Validation plates (C_T2_ip), parameters fitted on all FIT rows: median APE not worse than C1's by more than 1.0 point. (3) Bias: |signed median| on the T2 FIT rows not larger than C2's under either sensor model. (4) Small items, the purpose of the stage: in each of the bands below 10 mL and 10 to 20 mL, T2 FIT rows, median APE lower than C2's under both sensor models.
* A selected candidate that fails the success condition or a guard is reported as such, and the next candidate by the selection rule is examined (at most three are examined). If none passes, the result is "no layer arm; C1 and C2 stand as stage 1 left them".
* **If one passes:** it is named L* and enters the pre-registration of CONFIRM-2 as a volume arm next to C1 and R0. Which of them is the primary arm there is decided by the planner with the owner, from this section's tables, before the pre-registration is sealed.

### 7.6 Read-outs (no decision)

* Per band, gate path, neighbours and per plate (total volume), for L1 to L5, C1, C2, R0 and P2, T2 and T0, FIT (out of fold), validation and the older plates (the older plates without the HOLD-family item; they share five family units with the FIT rows, see the addendum of section 6).
* The fitted numbers per fold (their spread over the folds says how stable the layer is), and the fit on all FIT rows.
* The layer itself: d of Vc against s (per plate), against the dish-offset floor flag, against `height_med_mm`, against the number of neighbours; the spread of d that remains after L1 (quartiles per band): this bounds what any constant layer can do.
* HOLD families, once more and only for L* (or, if none passes, for the best-scoring candidate, labelled "not selected"): the rows of the HOLD families have been read twice before (the size-policy study and stage 1), so this is their third use and is labelled so; nothing is chosen after it.

### 7.7 Transfer: what is checked and what is not

Everything above is simulated. Two checks that cost nothing are reported in the first lines of the result, whatever they show:

1. **The four real item-scan cells** (2 scans; kiwi 90.5 mL, sweet potato 252 mL; `eval.szp_real`, truth = weighed mass over handbook density): the equivalent thickness d of the carve and of plane closing on those cells, next to the simulated d of the 80 mL and above band; and the APE of every candidate (parameters of the fit on all FIT rows) next to R0's. Not a condition (the owner decided on 2026-12-06 that no further real data are collected, and two scans cannot decide anything), but if the simulated layer is not seen on the real cells, the result says in its first sentence that the layer may belong to the simulator.
2. **The two sensor models:** the fit is pooled; the tables show whether one layer serves both (the stage-1 medians were 2.6 and 2.2 mm).

Not checked, and not checkable without new real scans: whether real small or thin foods carry the layer at all. No real item below 90 mL exists in the project.

### 7.8 What the planner already knows, and expects

Known: the stage-1 tables (the thickness table by band, sensor and dish-offset flag; scores and bands of R0, CV, C2, C1, BL25, BL50; HOLD numbers of R0, C2, C1); `dual_sigma_mm` exists for every row, one value per plate, median about 5 to 10 mm depending on the cell (its relation to the error has not been looked at). No corrected volume has been computed.

Expectations, written down so that they can fail: (a) L1 fits t between 2.0 and 3.0 mm in every fold; (b) L1's score is below C2's 12.70, between 9 and 12; (c) below 10 mL L1's median APE is between 30 and 80 % (against about 157), because the layer varies from item to item (quartiles of d about 1 to 4.7 mm); (d) L2 is not better than L1 (the carve consistency is not the cause of the layer); (e) L4 or L5 is the best candidate by a small margin, and the selection rule returns L1 or L4; (f) on the real cells the carve's d is about 1 mm, below the simulated 2.1 mm, so a layer fitted here over-corrects them by a few per cent.

### 7.9 Amendment A1 to the declaration of stage 3 (planner, 2026-12-06 21:01 CST; written before any corrected volume of a plate item was computed)

**Why.** After 7.1 to 7.8 were written the planner read, in the frozen pipeline code (`pipeline/foodscan/volume.py`, comments at `carve_item_volume`, `carve_shell_model_ml` and `CARVE_SHELL_MM`), how the carve is built: voxels of 2 mm; a voxel in front of the visible surface is kept when it lies within a margin of that surface; the margin is max(1 mm, the scan's own noise estimate), and that estimate is the per-plate value `dual_sigma_mm` of the rows (median about 5 to 10 mm at these poses); the shipped carve already subtracts a derived shell (expected offset times the area of the carve boundary, `dual_interface_cm2` in the rows). So the pipeline's own account of the carve's excess is a shell over the carve boundary whose thickness depends on the margin, not a layer over the footprint. Two things follow. Expectation (d) of 7.8 ("L2 is not better than L1") was written without this knowledge; it stays as written and may fail. And the family of 7.3 lacks the form the code itself uses. It is added here. The planner looked only at label-free quantities for this (the code, and the distribution of `dual_interface_cm2`: finite in every row, median ratio to the footprint 0.94 in the ACD rows and 1.32 in the train rows, 5 % quantile 0.02); no corrected volume and no error of one has been computed or seen.

**Added inputs.** S = `dual_interface_cm2` (cm^2), added to the slim rows of this stage like `dual_sigma_mm`.

**Added candidates.** With shell(V, t) = max(V - t S / 10, 0.2 V), t in mm:

| id | rule | fitted | grid |
|---|---|---|---|
| L6 | V = shell(Vc, t) | t | t in {0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0} mm |
| L7 | V = shell(Vc, k s) | k | k in {0.025, 0.05, 0.1, 0.15, 0.2, 0.3} |
| L8 | log V = w log F(Vp) + (1 - w) log F(shell(Vc, t)) | t, w | t as L6; w in {0.25, 0.5, 0.75} |

**List order for ties** (replaces the order of 7.3): L1, L2, L6, L7, L3, L4, L8, L5. Everything else of 7.4 to 7.7 applies to the eight candidates unchanged; the read-outs of 7.6 add d against S / A.

**Expectation added:** (g) L6 or L7 fits better than L1 below 20 mL only if small items have a large carve boundary for their footprint; the planner has no prediction for the score.

### 7.10 Readings fixed before any number of stage 3 exists (planner, 2026-12-06 21:06 CST)

The first worker of this stage stopped before any code or number existed and proposed how four points of 7.3 to 7.8 are to be read. The planner fixes them here, before any corrected volume is computed.

1. After a selected candidate fails the success condition or a guard, the window of 0.5 points is formed again from the best score among the candidates that remain (as `docs/SIZE_POLICY.md` A4 and A5 did). At most three candidates are examined in all.
2. A comparison at a limit of 7.5 is inclusive, with a tolerance of 1e-9: "not worse by more than 1.0 point" holds at exactly 1.0, "not larger than" holds at equality. "Lower than" in guard 4 and "upper end below 0" in the success condition are strict.
3. The expectations (a) to (g) of 7.8 and 7.9 are judged mechanically. (e) is three statements, each judged on its own: the best candidate is L4, L5 or L8; its margin over the next candidate is below 1.0 point; the selection rule returns L1 or L4. (g) is conditional: it is reported as "condition not met" when the small items do not have a larger carve boundary for their footprint than the others (median S / A below 20 mL not above the median of the rest), and is judged only otherwise.
4. The read-outs of d against the carve consistency, the height and S / A use quartile bins of the T2 FIT rows and a Spearman rank correlation, per sensor model.
5. The four real cells carry no carve-boundary area (the stored real runs do not hold it), and no scan is re-run for it. The transfer check of 7.7 therefore covers L1 to L5 and the references. If the candidate that 7.5 returns is L6, L7 or L8, the result says in its first lines that the returned arm has no real-cell read-out at all, and gives the read-out of L1 and L2 next to it.
6. The per-fold fitted numbers of the size-policy study were never published (only the all-rows fits and the fold sizes), so the identity gate compares fold count and sizes, every published score and interval of P2 and P4, the all-rows parameters, the hash of the FIT rows, and the out-of-fold outputs element by element against that study's own function.

## 8. Identity gate and rows (stage 3)

This section was written and committed before any candidate number existed. It holds the rows of the stage, the identity gate, and the readings that were fixed before the numbers. Every number of the sections of stage 3 after the planner's text sits in a generated block (`<!-- block3: NAME -->`, filled by `python -m eval.fullplates_layer doc` from `results/fullplates/stage3/TABLES3.md`); the markers differ from those of stage 1 on purpose, so that the document checks of stage 1 do not see these blocks.

### 8.1 Rows

The rows are the slim rows of stage 1 plus two label-free columns of the same source files, `dual_sigma_mm` (one value per plate and cell) and `dual_interface_cm2` (the area of the carve boundary, amendment `7.9`), matched by cell, plate and item. Nothing else changed, and stage 1's files are untouched. The builder is the `rows` stage of `pipeline/eval/fullplates_layer.py`.

<!-- block3: rows3 -->
**Rows of stage 3 (`results/fullplates/stage3/rows_slim3.csv.gz`, `SOURCES.json`)**

| item | value |
|---|---|
| rows (every collected row, HOLD and unusable included) | 6468 |
| columns of stage 1's file | 25 |
| columns of this file | 27 |
| columns of stage 1 equal to stage 1's file in value and dtype | yes |
| `dual_sigma_mm`: rows finite and positive | 6468 |
| `dual_sigma_mm`: (cell, plate) groups, constant inside every group | 1650 |
| `dual_sigma_mm` in mm: smallest, median, largest | 1.63, 6.14, 19.41 |
| `dual_interface_cm2`: rows finite and not negative | 6468 |
| `dual_interface_cm2`: rows at zero | 191 |
| `dual_interface_cm2` in cm^2: smallest, median, largest | 0.00, 22.85, 194.51 |
| sha256 of rows_slim3.csv.gz (first 16) | d8749bb7095b7bdc |
| sha256 of stage 1's rows_slim.csv.gz (first 16) | c8d238b29158f63a |
| sha256 of ACD_items.csv (first 16); rows, columns | 9f4c3b0e149e07a5; 4880, 177 |
| sha256 of B_items.csv (first 16); rows, columns | b88db22ed1d308b8; 1588, 177 |
<!-- end3: rows3 -->

### 8.2 Identity gate

Before any candidate was computed, the module's own fold builder and grid fit were run on P2 and P4 of the size-policy study and compared with that study's published leave-one-family-out results (`results/sizepolicy/`). The study never published per-fold parameters, so the gate compares the fold count and fold sizes, every published score and interval column, the all-rows parameters, the hash of the FIT rows, and the out-of-fold outputs element by element against the study's own function (`7.10` item 6). The verdict is in the last line of the block. The fold builder and the fit loop that the gate certified are named by a hash in `identity.json`; every later stage refuses if their source has changed.

<!-- block3: identity3 -->
**Identity gate (7.10 item 6): the size-policy study's leave-one-family-out results for P2 and P4 with this module's fold builder and fit loop (B = 10000)**

| check | published | this module | equal |
|---|---|---|---|
| folds (leave-one-family-out over the FIT rows) | 45 | 45 | yes |
| (family, rows in training, rows in test) of every fold | lofo_folds.csv | 0 folds differ | yes |
| FIT rows | 3673 | 3673 | yes |
| hash of the FIT rows (first 16) | 5792ad2eca58a9e6 | 5792ad2eca58a9e6 | yes |
| P2, out-of-fold outputs against `lofo_outputs` of the study, element by element |  | 0 of 3673 unequal | yes |
| P4, out-of-fold outputs against `lofo_outputs` of the study, element by element |  | 0 of 3673 unequal | yes |
| P2, b fitted on all FIT rows | -0.12913004396863526 | -0.12913004396863526 | yes |
| P4, tau and k fitted on all FIT rows | 80, 2 | 80, 2 | yes |
| P2, score and interval columns of scores.csv | 25 | 25 equal, 25 bit for bit | yes |
| P4, score and interval columns of scores.csv | 25 | 25 equal, 25 bit for bit | yes |
| P0, score and interval columns of scores.csv (extra, not required) | 25 | 25 equal, 25 bit for bit | yes |
| control: folds whose size would differ from the published one if only the family were left out |  | 45 of 45 | yes |

Required numbers equal: 50 of 50. Verdict of the gate: passed.
<!-- end3: identity3 -->

### 8.3 Readings fixed before the numbers

The block lists the readings. The first six are the planner's (`7.10`); the worker's readings stand in the module and in this block, committed before the first candidate number, and the planner may veto them.

<!-- block3: readings3 -->
**Readings fixed before any number of this stage existed**

The planner fixed six readings in `7.10`. The worker fixed the following before the first candidate number existed (the planner may veto them); they are in the module's constants and functions, committed before the numbers.

1. Grids, loops and ties as in `7.3`, `7.9` and `7.4`: the grids are used as listed (first listed parameter outermost, each ascending); the grid point with the smallest median APE over the fit rows of the fold is taken, the earliest one within 1e-09 of the minimum.
2. The fit rows of a fold are all FIT rows (sets A and B outside the HOLD families, both sensor models, T0 and T2) except the rows of the left-out family and of every scene that holds an item of it; the scene map is built from all collected rows before any filter.
3. The out-of-fold output of a FIT row is the output at the numbers fitted in the fold that leaves out its family. The validation plates, the older plates, the real cells and the HOLD rows use one fit on all FIT rows.
4. Score, window and ties as `7.5`: the larger of the two T2 out-of-fold medians; the window is 0.5 points, inclusive; the references are never in the list; the list order is L1, L2, L6, L7, L3, L4, L8, L5.
5. Success reads the family-clustered interval at seed 20261204 (B = 10000, one set of paired draws for every arm and both tables, labels over all FIT rows), the upper end strictly below 0, for C2 and for P2. The scene-clustered interval and the 100 seeds are read-outs.
6. Guard 1: true volume of 80 mL and above (the edge goes to the upper band), T2 FIT rows, out of fold, not worse than R0 by more than 1 point under either sensor model. Guard 2: C_T2_ip with the numbers fitted on all FIT rows, not worse than C1 by more than 1 point. Guard 3: |signed median| of the candidate not above that of C2 under each sensor model. Guard 4: bands below 10 mL and 10 to 20 mL, T2 FIT rows, lower than C2 (strict) in four cells.
7. Guard 3 stays the point comparison of `7.5`. Next to it the document reports the share of family and of scene replicates in which it fails, per sensor model (the planner's request after the independent check of stage 1).
8. The simulated layer is read as seen on the four real cells if their median d of the carve is at least 0.5 of the simulated median d of the carve at 80 mL and above under iphone_v2. The worker had read the four volumes and footprints of the real cells in the hand-off before it fixed this reading.
9. Read-outs of d: quartile bins of the T2 FIT rows of one sensor model, Spearman rank correlation with average ranks, S / A = `dual_interface_cm2` / `f_footprint_cm2`; the dish-offset flag and the neighbour flag by category.
10. HOLD read-out: L* or the best-scoring candidate labelled not selected, next to R0, C2, C1 and P2 (P2 is added to the references named in the brief because success is judged against it), numbers fitted on all FIT rows, no refit, labelled third use of the HOLD rows.

Mechanical reading of each expectation of `7.8` and `7.9` (the planner's `7.10` item 3 for e1 to e3 and g):

| id | expectation | reading |
|---|---|---|
| a | L1 fits t between 2.0 and 3.0 mm in every fold | all fold values of t of L1 (one t per fold) lie in [2.0, 3.0] mm, inclusive |
| b | L1's score is below C2's 12.70, between 9 and 12 | 9 <= score(L1) <= 12 (inclusive) and score(L1) < score(C2) (strict); scores out of fold |
| c | below 10 mL L1's median APE is between 30 and 80 % (against about 157) | the median APE of L1 on the T2 FIT items below 10 mL (out of fold) lies in [30, 80] percent under both sensor models, inclusive |
| d | L2 is not better than L1 | score(L2) >= score(L1): L2 is not lower than L1 |
| e1 | L4 or L5 is the best candidate (planner's reading, 7.10: L4, L5 or L8) | the lowest candidate score belongs to L4, L5, L8 (ties: the earlier in the list) |
| e2 | the best candidate leads by a small margin (planner's reading, 7.10: below 1.0 point) | the second-lowest candidate score minus the lowest is below 1 point (strict) |
| e3 | the selection rule returns L1 or L4 | the selection rule of 7.5 applied once to all eight candidates, before any guard, returns L1 or L4 |
| f1 | on the real cells the carve's d is about 1 mm, below the simulated 2.1 mm | the median d of the carve over the four real cells lies in [0.5, 1.5] mm (inclusive) and below the simulated median d of the carve at 80 mL and above under iphone_v2 (strict) |
| f2 | a layer fitted here over-corrects the real cells by a few per cent | the median signed error of L1 (numbers fitted on all FIT rows) over the four real cells lies in [-10, -1] percent (inclusive); not judged when the real inputs are missing |
| g | L6 or L7 fits better than L1 below 20 mL only if small items have a large carve boundary for their footprint | condition: under both sensor models the median S / A of the T2 FIT items below 20 mL is above that of the items of 20 mL and above (strict); if it is not, 'condition not met' and nothing is judged; if it is, judged: for each of the bands below 10 mL and 10 to 20 mL and each sensor model, the lower median APE of L6 and L7 is below that of L1 (strict, four comparisons, all must hold) |
<!-- end3: readings3 -->

## 9. Results (stage 3)

<!-- block3: transfer3 -->
**The layer may belong to the simulator: the four real item-scan cells do not show it by the reading of section 8.** The median d of the carve over the four cells is 0.38 mm, the simulated median at 80 mL and above under iphone_v2 is 2.13 mm, and the reading asks for at least 0.5 times the simulated median.

**Transfer check on the four real item-scan cells (7.7, 7.10 item 5): kiwi and sweet potato in two scans, truth = weighed mass over handbook density**

| scan | item | truth mL | footprint cm^2 | sigma mm | d of the carve mm | d of plane closing mm | L1 removes, percent of the truth |
|---|---|---|---|---|---|---|---|
| 20261017_212836 | kiwi | 90.50 | 33.04 | 2.30 | 2.51 | 1.46 | 7.30 |
| 20261017_212836 | sweet potato | 252.00 | 66.96 | 2.30 | 0.90 | -0.65 | 5.31 |
| 20261017_213105 | kiwi | 90.50 | 32.80 | 4.49 | -0.14 | -3.13 | 7.25 |
| 20261017_213105 | sweet potato | 252.00 | 67.60 | 4.49 | -0.48 | -4.55 | 5.37 |

|  | d of the carve mm | d of plane closing mm |
|---|---|---|
| four real cells, median | 0.38 | -1.89 |
| simulated, T2 FIT, 80 mL and above, iphone_v2 | 2.13 | -1.59 |
| simulated, T2 FIT, 80 mL and above, lidar_v3b | 2.20 | -0.32 |

APE in percent of every arm on the four cells (numbers fitted on all FIT rows next to R0)

| cell | R0 | C2 | C1 | P2 | L1 | L2 | L3 | L4 | L5 |
|---|---|---|---|---|---|---|---|---|---|
| 20261017_212836 kiwi | 9.2 | 5.3 | 6.3 | 4.1 | 1.9 | 5.8 | 6.8 | 2.5 | 2.6 |
| 20261017_212836 sweet potato | 2.4 | 1.7 | 0.7 | 10.0 | 2.9 | 0.1 | 0.4 | 3.4 | 3.4 |
| 20261017_213105 kiwi | 0.5 | 11.3 | 8.7 | 12.6 | 7.7 | 7.0 | 10.7 | 12.3 | 12.4 |
| 20261017_213105 sweet potato | 1.3 | 12.2 | 9.6 | 13.3 | 6.7 | 6.1 | 10.6 | 12.2 | 12.3 |
| median of the four cells | 1.8 | 8.3 | 7.5 | 11.3 | 4.8 | 6.0 | 8.7 | 7.8 | 7.8 |
| median signed error, percent | 0.9 | -6.5 | -4.7 | -11.3 | -4.8 | -3.1 | -5.1 | -7.8 | -7.8 |

Numbers used: L1: t = 2, L2: k = 0.4, L3: t = 1, g = 0.05, L4: t = 4, w = 0.75, L5: t = 1, tp = 1, g = 0, w = 0.75, P2: b = -0.1291.

L6, L7 and L8 have no read-out on the real cells: the stored real runs hold no carve-boundary area and no scan is re-run (7.10 item 5).
<!-- end3: transfer3 -->

The first block is the transfer check of `7.7`: the four real item-scan cells, next to the simulated band of the largest items. Everything below it is simulated.

### 9.1 Fitted numbers

The first table gives the numbers each candidate fitted on all FIT rows (the numbers used for the validation plates, the older plates, the real cells and the HOLD rows) and, for each number, its spread over the folds (one fit per left-out family). The tables after it count, for the one-number candidates, the folds that chose each grid point.

<!-- block3: fitted3 -->
**Fitted numbers: on all FIT rows, and their spread over the folds**

| candidate | fitted numbers on all FIT rows | median APE of that fit on the FIT rows (in sample) |
|---|---|---|
| L1 | t = 2 | 14.13 |
| L2 | k = 0.4 | 13.28 |
| L3 | t = 1, g = 0.05 | 11.10 |
| L4 | t = 4, w = 0.75 | 11.07 |
| L5 | t = 1, tp = 1, g = 0, w = 0.75 | 10.98 |
| L6 | t = 1.5 | 17.27 |
| L7 | k = 0.3 | 14.51 |
| L8 | t = 2, w = 0.75 | 11.85 |
| P2 | b = -0.1291 | 13.05 |

| candidate | number | smallest | median | largest | distinct values over the folds | folds at the all-rows value | folds | grid smallest | grid largest | all-rows value at an edge of the grid | folds at an edge of the grid |
|---|---|---|---|---|---|---|---|---|---|---|---|
| L1 | t | 2.000 | 2.000 | 2.500 | 2 | 44 | 45 | 0.500 | 4.000 | no | 0 |
| L2 | k | 0.400 | 0.400 | 0.400 | 1 | 45 | 45 | 0.100 | 0.600 | no | 0 |
| L3 | t | 1.000 | 1.000 | 1.500 | 2 | 26 | 45 | 0.000 | 4.000 | no | 0 |
| L3 | g | 0.050 | 0.050 | 0.050 | 1 | 45 | 45 | 0.000 | 0.250 | no | 0 |
| L4 | t | 2.500 | 4.000 | 4.000 | 3 | 30 | 45 | 0.500 | 4.000 | yes | 30 |
| L4 | w | 0.750 | 0.750 | 0.750 | 1 | 45 | 45 | 0.250 | 0.750 | yes | 45 |
| L5 | t | 1.000 | 1.000 | 2.000 | 2 | 33 | 45 | 1.000 | 3.000 | yes | 33 |
| L5 | tp | 1.000 | 1.000 | 2.000 | 2 | 32 | 45 | 1.000 | 3.000 | yes | 32 |
| L5 | g | 0.000 | 0.000 | 0.100 | 2 | 32 | 45 | 0.000 | 0.200 | yes | 32 |
| L5 | w | 0.750 | 0.750 | 0.750 | 1 | 45 | 45 | 0.250 | 0.750 | yes | 45 |
| L6 | t | 1.000 | 1.500 | 1.500 | 2 | 44 | 45 | 0.250 | 3.000 | no | 0 |
| L7 | k | 0.300 | 0.300 | 0.300 | 1 | 45 | 45 | 0.025 | 0.300 | yes | 45 |
| L8 | t | 1.500 | 2.000 | 2.000 | 2 | 32 | 45 | 0.250 | 3.000 | no | 0 |
| L8 | w | 0.750 | 0.750 | 0.750 | 1 | 45 | 45 | 0.250 | 0.750 | yes | 45 |
| P2 | b | -0.138 | -0.132 | -0.113 | 39 | 0 | 45 |  |  |  |  |

Folds per fitted value of L1 (number of folds that chose that grid point)

| 0.5 | 1 | 1.5 | 2 | 2.5 | 3 | 3.5 | 4 |
|---|---|---|---|---|---|---|---|
| 0 | 0 | 0 | 44 | 1 | 0 | 0 | 0 |

Folds per fitted value of L2 (number of folds that chose that grid point)

| 0.1 | 0.2 | 0.3 | 0.4 | 0.5 | 0.6 |
|---|---|---|---|---|---|
| 0 | 0 | 0 | 45 | 0 | 0 |

Folds per fitted value of L6 (number of folds that chose that grid point)

| 0.25 | 0.5 | 0.75 | 1 | 1.5 | 2 | 3 |
|---|---|---|---|---|---|---|
| 0 | 0 | 0 | 1 | 44 | 0 | 0 |

Folds per fitted value of L7 (number of folds that chose that grid point)

| 0.025 | 0.05 | 0.1 | 0.15 | 0.2 | 0.3 |
|---|---|---|---|---|---|
| 0 | 0 | 0 | 0 | 0 | 45 |
<!-- end3: fitted3 -->

### 9.2 Scores

The score of an arm is the larger of its two T2 out-of-fold medians (iphone_v2 and lidar_v3b). R0, C1, C2 and P2 are the references and are not in the selection. The intervals are percentile intervals of the cluster bootstrap with paired draws (B and the seeds are in the block); the differences are between scores.

<!-- block3: score3 -->
**Score of every arm on the T2 FIT rows, out of fold (the larger of the two T2 medians; 95 % intervals, B = 10000, paired draws)**

| arm | T2 iphone_v2 | T2 lidar_v3b | score | score, family clusters | score, scene clusters |
|---|---|---|---|---|---|
| L1 | 12.70 [10.19, 16.26] | 17.55 [13.99, 22.93] | 17.55 | 17.55 [13.99, 22.93] | 17.55 [16.09, 19.72] |
| L2 | 12.05 [9.38, 15.62] | 15.36 [11.52, 20.81] | 15.36 | 15.36 [11.52, 20.81] | 15.36 [13.54, 17.15] |
| L3 | 12.44 [10.53, 15.27] | 12.40 [9.23, 16.41] | 12.44 | 12.44 [10.55, 16.45] | 12.44 [11.86, 13.51] |
| L4 | 11.71 [9.53, 14.43] | 12.66 [9.71, 16.90] | 12.66 | 12.66 [10.06, 16.90] | 12.66 [11.54, 14.17] |
| L5 | 11.93 [9.94, 14.46] | 12.45 [10.06, 15.95] | 12.45 | 12.45 [10.36, 15.95] | 12.45 [11.70, 13.81] |
| L6 | 16.07 [13.28, 19.44] | 19.93 [16.54, 25.47] | 19.93 | 19.93 [16.54, 25.47] | 19.93 [18.05, 22.11] |
| L7 | 12.88 [10.28, 16.25] | 15.99 [12.39, 20.27] | 15.99 | 15.99 [12.42, 20.27] | 15.99 [14.13, 17.83] |
| L8 | 12.20 [9.87, 15.31] | 13.33 [9.92, 17.86] | 13.33 | 13.33 [10.35, 17.86] | 13.33 [11.90, 14.93] |
| C1 | 12.17 [9.12, 17.20] | 14.10 [10.19, 19.33] | 14.10 | 14.10 [10.19, 19.33] | 14.10 [12.87, 15.66] |
| C2 | 12.49 [9.79, 15.60] | 12.70 [9.19, 17.03] | 12.70 | 12.70 [9.84, 17.03] | 12.70 [11.81, 14.09] |
| R0 | 15.07 [11.54, 20.75] | 16.90 [13.14, 21.13] | 16.90 | 16.90 [13.14, 21.34] | 16.90 [15.61, 18.74] |
| P2 | 13.00 [10.96, 16.07] | 15.36 [12.93, 17.82] | 15.36 | 15.36 [12.93, 17.82] | 15.36 [13.98, 16.52] |

**Differences of scores of each candidate to the references (points; interval over the paired draws)**

| candidate | minus C2, family clusters | minus C2, scene clusters | minus P2, family clusters | minus P2, scene clusters | minus C1, family clusters | minus R0, family clusters |
|---|---|---|---|---|---|---|
| L1 | +4.85 [+2.60, +7.53] | +4.85 [+3.15, +6.71] | +2.19 [+0.19, +5.66] | +2.19 [+0.96, +4.02] | +3.45 [+1.84, +5.67] | +0.65 [-0.77, +2.86] |
| L2 | +2.66 [-0.94, +6.68] | +2.66 [+0.68, +4.20] | -0.00 [-2.37, +3.55] | -0.00 [-1.50, +1.48] | +1.26 [-2.30, +5.36] | -1.54 [-4.46, +2.12] |
| L3 | -0.27 [-1.50, +1.08] | -0.27 [-0.96, +0.51] | -2.93 [-4.08, -0.39] | -2.93 [-3.84, -1.37] | -1.67 [-3.31, +1.18] | -4.47 [-6.25, -1.83] |
| L4 | -0.05 [-1.59, +1.22] | -0.05 [-1.13, +0.97] | -2.71 [-4.21, -0.63] | -2.71 [-3.80, -1.31] | -1.45 [-3.15, +0.30] | -4.25 [-5.77, -2.58] |
| L5 | -0.25 [-1.89, +1.17] | -0.25 [-1.23, +0.74] | -2.91 [-4.06, -1.07] | -2.91 [-3.87, -1.57] | -1.65 [-3.69, +0.60] | -4.45 [-6.26, -2.32] |
| L6 | +7.23 [+4.81, +9.65] | +7.23 [+5.21, +9.12] | +4.57 [+2.57, +8.09] | +4.57 [+3.12, +6.34] | +5.83 [+3.98, +7.72] | +3.03 [+1.64, +4.91] |
| L7 | +3.28 [+0.93, +5.16] | +3.28 [+1.48, +4.86] | +0.62 [-1.36, +2.96] | +0.62 [-0.75, +2.22] | +1.89 [+0.03, +3.65] | -0.92 [-2.54, +0.72] |
| L8 | +0.62 [-0.71, +1.82] | +0.62 [-0.45, +1.74] | -2.04 [-3.78, +0.48] | -2.04 [-3.30, -0.36] | -0.77 [-1.91, +0.62] | -3.57 [-4.84, -2.10] |
<!-- end3: score3 -->

The next block reads the tables above in plain sentences; it is generated from the same files.

<!-- block3: facts3 -->
**Plain readings of the tables above (generated from the same files)**

1. Candidates with a score below that of C2 (12.70): L3 (12.44), L4 (12.66), L5 (12.45).
2. Candidates with a score below that of P2 (15.36): L2 (15.36), L3 (12.44), L4 (12.66), L5 (12.45), L8 (13.33).
3. Candidates with a score below that of C1 (14.10): L3 (12.44), L4 (12.66), L5 (12.45), L8 (13.33).
4. Candidates with a score below that of R0 (16.90): L2 (15.36), L3 (12.44), L4 (12.66), L5 (12.45), L7 (15.99), L8 (13.33).
5. Lowest candidate median under iphone_v2: L4 (11.71); C2 12.49, C1 12.17, R0 15.07, P2 13.00.
6. Lowest candidate median under lidar_v3b: L3 (12.40); C2 12.70, C1 14.10, R0 16.90, P2 15.36.
7. Items below 10 mL, iphone_v2, median APE out of fold: lowest candidate L2 (48.2); C2 160.2, C1 157.0, R0 140.8, P2 114.7.
8. Items below 10 mL, lidar_v3b, median APE out of fold: lowest candidate L2 (60.9); C2 143.2, C1 134.2, R0 101.7, P2 78.6.
9. Items 80 mL and above, iphone_v2, median APE out of fold: lowest candidate L2 (5.7); C2 8.4, C1 6.6, R0 8.6, P2 10.4.
10. Items 80 mL and above, lidar_v3b, median APE out of fold: lowest candidate L3 (6.3); C2 6.2, C1 6.0, R0 8.1, P2 11.9.
<!-- end3: facts3 -->

### 9.3 By stratum

Each block gives the median APE of every arm by true-volume band, gate path of the plate and neighbour flag. The FIT units are out of fold. The validation plates (C_T2_ip) and the older plates (D_T0_ip, D_T2_ip) use the numbers fitted on all FIT rows. The older plates are without the item of the HOLD family; they share five family units with the FIT rows, so they are not out of family (see the addendum of section 6). For the two T2 FIT units the last table of the block gives the signed median by band.

<!-- block3: strata3_FIT_T2_ip -->
**FIT_T2_ip: median APE (percent) of every arm by stratum**, out of fold

| all items | n | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | C1 | C2 | R0 | P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 1092 | 12.7 | 12.0 | 12.4 | 11.7 | 11.9 | 16.1 | 12.9 | 12.2 | 12.2 | 12.5 | 15.1 | 13.0 |

| true-volume band (mL) | n | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | C1 | C2 | R0 | P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| <10 | 88 | 64.3 | 48.2 | 116.1 | 113.9 | 105.9 | 120.8 | 99.1 | 143.8 | 157.0 | 160.2 | 140.8 | 114.7 |
| 10-20 | 325 | 16.1 | 16.9 | 14.4 | 15.2 | 14.0 | 20.6 | 16.7 | 15.8 | 19.4 | 16.2 | 23.1 | 13.7 |
| 20-40 | 220 | 16.7 | 15.0 | 13.6 | 13.4 | 12.7 | 19.4 | 15.7 | 12.7 | 14.4 | 12.7 | 17.3 | 13.3 |
| 40-80 | 206 | 11.3 | 9.0 | 10.6 | 9.7 | 10.7 | 14.7 | 10.5 | 10.4 | 8.7 | 9.5 | 10.5 | 11.1 |
| >=80 | 253 | 7.4 | 5.7 | 8.6 | 8.1 | 8.7 | 9.5 | 7.9 | 8.9 | 6.6 | 8.4 | 8.6 | 10.4 |

| gate path of the plate | n | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | C1 | C2 | R0 | P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| carve | 795 | 11.4 | 10.6 | 12.2 | 11.6 | 11.8 | 13.8 | 11.5 | 11.9 | 12.0 | 12.4 | 16.8 | 12.1 |
| plane | 297 | 20.0 | 18.8 | 12.8 | 11.9 | 12.3 | 26.7 | 19.9 | 12.9 | 12.5 | 12.7 | 12.7 | 16.0 |

| neighbour | n | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | C1 | C2 | R0 | P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| alone | 181 | 15.4 | 13.6 | 13.3 | 11.9 | 12.7 | 17.2 | 12.8 | 13.1 | 13.6 | 13.5 | 16.4 | 12.5 |
| with neighbour | 911 | 12.3 | 11.9 | 12.3 | 11.7 | 11.8 | 16.0 | 12.9 | 12.1 | 11.9 | 12.3 | 14.8 | 13.2 |

| true-volume band (mL), signed median (percent) | n | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | C1 | C2 | R0 | P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| <10 | 88 | 47.9 | 6.1 | 116.1 | 113.9 | 105.9 | 120.8 | 99.1 | 143.8 | 157.0 | 160.2 | 140.8 | 114.7 |
| 10-20 | 325 | 5.7 | 0.4 | 8.2 | 8.1 | 5.1 | 15.1 | 13.5 | 13.2 | 17.3 | 14.5 | 20.0 | 6.2 |
| 20-40 | 220 | 7.9 | 2.9 | 2.0 | 5.5 | 2.4 | 11.1 | 8.6 | 7.2 | 11.2 | 6.8 | 16.0 | 2.1 |
| 40-80 | 206 | 2.7 | -1.4 | -6.6 | -3.6 | -4.3 | 3.1 | 0.4 | -1.1 | 2.4 | -3.0 | 6.7 | -6.7 |
| >=80 | 253 | 0.6 | -1.3 | -6.3 | -6.0 | -5.5 | -1.1 | -2.4 | -4.8 | -2.4 | -6.0 | 3.7 | -9.3 |
<!-- end3: strata3_FIT_T2_ip -->

<!-- block3: strata3_FIT_T2_v3b -->
**FIT_T2_v3b: median APE (percent) of every arm by stratum**, out of fold

| all items | n | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | C1 | C2 | R0 | P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 1092 | 17.5 | 15.4 | 12.4 | 12.7 | 12.5 | 19.9 | 16.0 | 13.3 | 14.1 | 12.7 | 16.9 | 15.4 |

| true-volume band (mL) | n | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | C1 | C2 | R0 | P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| <10 | 88 | 76.4 | 60.9 | 101.4 | 87.9 | 87.3 | 90.7 | 76.1 | 123.2 | 134.2 | 143.2 | 101.7 | 78.6 |
| 10-20 | 325 | 25.2 | 26.2 | 17.9 | 19.5 | 17.5 | 29.8 | 23.6 | 19.3 | 21.1 | 19.1 | 24.9 | 18.4 |
| 20-40 | 220 | 19.5 | 16.9 | 13.2 | 14.3 | 13.5 | 23.1 | 17.0 | 15.0 | 16.4 | 14.2 | 19.0 | 12.5 |
| 40-80 | 206 | 15.2 | 13.1 | 11.8 | 10.3 | 11.0 | 17.4 | 13.1 | 10.7 | 11.5 | 10.3 | 13.1 | 12.7 |
| >=80 | 253 | 11.1 | 8.0 | 6.3 | 6.7 | 7.0 | 12.5 | 8.8 | 6.9 | 6.0 | 6.2 | 8.1 | 11.9 |

| gate path of the plate | n | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | C1 | C2 | R0 | P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| carve | 767 | 16.0 | 13.4 | 12.1 | 11.9 | 11.8 | 17.8 | 14.1 | 11.9 | 13.0 | 12.3 | 18.9 | 15.5 |
| plane | 325 | 23.9 | 21.1 | 13.3 | 14.3 | 14.5 | 29.1 | 20.2 | 16.8 | 16.9 | 14.1 | 14.1 | 15.0 |

| neighbour | n | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | C1 | C2 | R0 | P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| alone | 224 | 20.6 | 17.2 | 13.3 | 14.1 | 13.1 | 24.1 | 18.5 | 15.7 | 16.4 | 14.5 | 19.3 | 14.6 |
| with neighbour | 868 | 17.2 | 14.6 | 11.8 | 12.1 | 12.3 | 19.2 | 15.3 | 12.9 | 13.6 | 12.4 | 16.4 | 15.4 |

| true-volume band (mL), signed median (percent) | n | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | C1 | C2 | R0 | P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| <10 | 88 | 9.1 | -21.9 | 101.4 | 87.9 | 87.3 | 83.4 | 58.1 | 123.2 | 134.2 | 143.2 | 101.7 | 78.0 |
| 10-20 | 325 | 1.5 | -12.8 | 9.2 | 8.5 | 4.5 | 10.1 | 5.3 | 13.3 | 17.3 | 15.2 | 16.2 | 3.2 |
| 20-40 | 220 | 2.2 | -4.2 | 4.8 | 5.7 | 3.9 | 5.0 | 1.8 | 8.6 | 12.9 | 10.4 | 12.9 | -0.5 |
| 40-80 | 206 | 2.3 | -4.4 | -0.9 | -1.2 | -1.5 | 1.1 | -2.5 | 0.0 | 4.2 | 1.5 | 4.5 | -7.9 |
| >=80 | 253 | 0.7 | -3.2 | -1.6 | -2.8 | -2.6 | -1.5 | -4.4 | -2.4 | 0.8 | -1.1 | 2.7 | -10.1 |
<!-- end3: strata3_FIT_T2_v3b -->

<!-- block3: strata3_FIT_T0_ip -->
**FIT_T0_ip: median APE (percent) of every arm by stratum**, out of fold

| all items | n | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | C1 | C2 | R0 | P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 1092 | 13.5 | 13.2 | 11.8 | 11.2 | 11.3 | 18.6 | 17.2 | 12.4 | 13.3 | 11.9 | 21.1 | 13.0 |

| true-volume band (mL) | n | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | C1 | C2 | R0 | P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| <10 | 88 | 67.5 | 48.7 | 123.2 | 133.8 | 118.4 | 161.9 | 147.9 | 161.8 | 172.7 | 163.5 | 169.6 | 140.4 |
| 10-20 | 325 | 19.7 | 21.5 | 16.0 | 18.3 | 16.8 | 27.7 | 28.5 | 21.3 | 23.4 | 19.5 | 31.1 | 19.0 |
| 20-40 | 220 | 15.5 | 16.4 | 12.7 | 12.5 | 11.9 | 22.5 | 22.2 | 13.1 | 14.9 | 12.4 | 24.0 | 16.5 |
| 40-80 | 206 | 11.3 | 8.3 | 9.7 | 8.7 | 9.2 | 13.8 | 11.2 | 8.7 | 8.3 | 9.5 | 15.9 | 7.9 |
| >=80 | 253 | 7.1 | 6.2 | 7.8 | 7.1 | 7.4 | 8.4 | 7.5 | 7.1 | 5.8 | 7.8 | 10.6 | 8.8 |

| gate path of the plate | n | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | C1 | C2 | R0 | P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| carve | 886 | 12.6 | 12.5 | 11.7 | 11.2 | 11.2 | 15.5 | 15.0 | 12.3 | 13.1 | 11.9 | 23.0 | 12.5 |
| plane | 206 | 18.5 | 19.3 | 12.3 | 11.1 | 11.3 | 28.5 | 26.1 | 14.4 | 14.8 | 11.8 | 11.8 | 14.9 |

| neighbour | n | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | C1 | C2 | R0 | P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| alone | 328 | 13.9 | 14.3 | 12.7 | 12.2 | 12.0 | 18.5 | 18.3 | 13.7 | 14.7 | 13.3 | 21.7 | 12.9 |
| with neighbour | 764 | 13.4 | 12.5 | 11.6 | 10.9 | 11.1 | 18.6 | 17.1 | 11.9 | 13.1 | 11.4 | 20.9 | 13.1 |
<!-- end3: strata3_FIT_T0_ip -->

<!-- block3: strata3_FIT_T0_v3b -->
**FIT_T0_v3b: median APE (percent) of every arm by stratum**, out of fold

| all items | n | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | C1 | C2 | R0 | P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 397 | 12.6 | 10.9 | 8.3 | 8.4 | 9.1 | 14.3 | 11.6 | 8.9 | 8.2 | 7.8 | 13.7 | 10.3 |

| true-volume band (mL) | n | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | C1 | C2 | R0 | P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| <10 | 9 | 27.4 | 18.0 | 20.8 | 19.9 | 22.8 | 20.5 | 14.1 | 10.3 | 5.6 | 5.8 | 10.3 | 16.5 |
| 10-20 | 52 | 24.3 | 29.3 | 12.7 | 15.0 | 14.9 | 22.9 | 20.2 | 16.8 | 18.4 | 16.0 | 22.0 | 16.3 |
| 20-40 | 89 | 17.1 | 16.5 | 12.8 | 13.1 | 14.0 | 22.5 | 18.7 | 13.9 | 16.2 | 13.3 | 19.3 | 14.1 |
| 40-80 | 118 | 10.4 | 9.1 | 7.2 | 7.1 | 8.2 | 13.0 | 10.3 | 6.6 | 7.0 | 6.4 | 11.6 | 8.6 |
| >=80 | 129 | 9.9 | 7.2 | 5.8 | 5.9 | 5.6 | 12.5 | 8.6 | 5.5 | 4.9 | 6.2 | 10.4 | 9.3 |

| gate path of the plate | n | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | C1 | C2 | R0 | P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| carve | 302 | 10.6 | 9.9 | 7.7 | 8.1 | 8.5 | 12.4 | 10.1 | 7.9 | 7.6 | 7.6 | 14.3 | 9.1 |
| plane | 95 | 18.7 | 19.5 | 10.3 | 11.6 | 11.1 | 23.6 | 19.1 | 11.0 | 12.1 | 9.6 | 9.6 | 14.3 |

| neighbour | n | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | C1 | C2 | R0 | P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| alone | 126 | 13.1 | 13.4 | 7.7 | 8.3 | 8.9 | 15.2 | 13.4 | 9.2 | 8.5 | 8.1 | 15.8 | 11.1 |
| with neighbour | 271 | 12.1 | 10.0 | 8.4 | 8.7 | 9.1 | 14.1 | 11.0 | 8.1 | 8.1 | 7.8 | 12.4 | 10.3 |
<!-- end3: strata3_FIT_T0_v3b -->

<!-- block3: strata3_C_T2_ip -->
**C_T2_ip: median APE (percent) of every arm by stratum** (numbers fitted on all FIT rows)

| all items | n | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | C1 | C2 | R0 | P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 381 | 9.6 | 8.5 | 9.4 | 9.7 | 10.1 | 13.3 | 9.8 | 9.6 | 7.5 | 9.4 | 9.2 | 12.7 |

| true-volume band (mL) | n | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | C1 | C2 | R0 | P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10-20 | 46 | 15.9 | 23.0 | 13.4 | 13.9 | 13.0 | 20.9 | 18.7 | 13.8 | 18.4 | 15.5 | 19.1 | 15.6 |
| 20-40 | 201 | 9.2 | 8.0 | 9.7 | 9.5 | 9.7 | 13.2 | 9.5 | 9.4 | 7.5 | 9.2 | 9.4 | 11.3 |
| 40-80 | 70 | 9.4 | 7.5 | 8.4 | 8.7 | 8.4 | 12.4 | 8.0 | 7.5 | 5.4 | 8.3 | 7.7 | 14.0 |
| >=80 | 64 | 8.2 | 6.6 | 8.8 | 9.9 | 10.0 | 10.0 | 8.9 | 9.5 | 6.3 | 9.9 | 7.1 | 14.2 |

| gate path of the plate | n | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | C1 | C2 | R0 | P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| carve | 289 | 9.2 | 7.7 | 8.8 | 10.0 | 10.4 | 12.3 | 9.8 | 10.0 | 7.6 | 8.9 | 8.0 | 10.0 |
| plane | 92 | 11.9 | 12.8 | 10.6 | 9.6 | 9.8 | 15.2 | 9.4 | 7.1 | 6.6 | 11.3 | 11.3 | 20.1 |

| neighbour | n | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | C1 | C2 | R0 | P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| alone | 58 | 11.9 | 9.1 | 11.8 | 10.8 | 11.5 | 15.4 | 10.4 | 11.1 | 8.1 | 12.1 | 11.1 | 13.4 |
| with neighbour | 323 | 9.4 | 8.2 | 9.1 | 9.7 | 9.8 | 12.6 | 9.6 | 9.6 | 7.4 | 8.8 | 8.4 | 12.5 |
<!-- end3: strata3_C_T2_ip -->

<!-- block3: strata3_D_T0_ip -->
**D_T0_ip: median APE (percent) of every arm by stratum** (numbers fitted on all FIT rows)

| all items | n | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | C1 | C2 | R0 | P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 65 | 11.1 | 8.4 | 10.0 | 9.2 | 9.1 | 15.2 | 11.9 | 8.8 | 9.1 | 9.3 | 13.6 | 10.8 |

| true-volume band (mL) | n | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | C1 | C2 | R0 | P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10-20 | 4 | 24.8 | 26.0 | 17.6 | 18.9 | 17.7 | 30.2 | 25.7 | 23.2 | 28.0 | 22.5 | 45.9 | 28.2 |
| 20-40 | 28 | 8.8 | 9.6 | 9.9 | 8.6 | 8.8 | 16.4 | 13.4 | 10.1 | 10.5 | 9.4 | 19.1 | 10.2 |
| 40-80 | 17 | 10.9 | 7.9 | 10.1 | 9.5 | 10.1 | 5.6 | 6.3 | 8.5 | 9.1 | 9.6 | 12.0 | 9.2 |
| >=80 | 16 | 11.0 | 6.3 | 7.5 | 7.7 | 7.6 | 12.6 | 4.9 | 7.6 | 6.1 | 7.9 | 9.3 | 12.2 |

| gate path of the plate | n | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | C1 | C2 | R0 | P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| carve | 46 | 8.8 | 8.6 | 9.6 | 9.0 | 9.0 | 10.7 | 10.3 | 8.7 | 9.1 | 8.9 | 18.0 | 9.0 |
| plane | 19 | 13.6 | 8.4 | 10.1 | 9.5 | 10.1 | 18.2 | 12.2 | 9.0 | 10.2 | 9.6 | 9.6 | 18.2 |

| neighbour | n | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | C1 | C2 | R0 | P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| alone | 13 | 12.1 | 19.5 | 10.2 | 9.2 | 9.0 | 16.4 | 16.4 | 10.4 | 11.7 | 9.1 | 22.4 | 9.4 |
| with neighbour | 52 | 9.9 | 7.9 | 9.9 | 9.2 | 9.5 | 15.2 | 9.4 | 8.7 | 8.1 | 9.4 | 13.6 | 12.2 |
<!-- end3: strata3_D_T0_ip -->

<!-- block3: strata3_D_T2_ip -->
**D_T2_ip: median APE (percent) of every arm by stratum** (numbers fitted on all FIT rows)

| all items | n | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | C1 | C2 | R0 | P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 65 | 14.7 | 11.3 | 10.7 | 10.9 | 10.8 | 15.6 | 11.5 | 9.8 | 8.9 | 11.0 | 11.3 | 14.1 |

| true-volume band (mL) | n | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | C1 | C2 | R0 | P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10-20 | 4 | 18.0 | 16.4 | 11.2 | 13.4 | 12.1 | 5.0 | 3.0 | 7.5 | 10.4 | 9.7 | 17.7 | 15.2 |
| 20-40 | 28 | 21.0 | 13.6 | 9.9 | 11.3 | 10.4 | 22.2 | 14.3 | 10.1 | 10.7 | 10.5 | 18.8 | 15.3 |
| 40-80 | 17 | 14.3 | 8.6 | 14.1 | 13.9 | 13.8 | 17.7 | 18.7 | 14.3 | 10.7 | 14.2 | 7.2 | 13.2 |
| >=80 | 16 | 9.0 | 11.4 | 8.7 | 8.9 | 9.0 | 10.5 | 5.6 | 5.5 | 6.0 | 8.4 | 9.7 | 11.1 |

| gate path of the plate | n | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | C1 | C2 | R0 | P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| carve | 35 | 12.6 | 11.1 | 10.7 | 10.5 | 10.6 | 12.9 | 9.0 | 10.3 | 9.3 | 11.0 | 11.3 | 10.3 |
| plane | 30 | 21.7 | 12.9 | 11.3 | 11.1 | 11.0 | 24.4 | 14.3 | 8.8 | 8.3 | 11.0 | 11.0 | 17.8 |

| neighbour | n | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | C1 | C2 | R0 | P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| alone | 9 | 19.5 | 9.4 | 7.4 | 3.1 | 3.9 | 25.3 | 22.0 | 6.5 | 8.0 | 7.2 | 10.4 | 8.1 |
| with neighbour | 56 | 14.5 | 11.4 | 11.3 | 11.1 | 11.0 | 15.0 | 11.0 | 10.0 | 9.1 | 11.7 | 11.8 | 15.1 |
<!-- end3: strata3_D_T2_ip -->

### 9.4 Per-plate totals

The per-plate total is the APE of the summed volume of the scored items of a plate. The table gives the median over plates by group of plates and arm. The totals of the FIT units are over the FIT items of a plate.

<!-- block3: plates3 -->
**Per-plate totals: median total-volume APE (percent) of every arm, by unit and group of plates**

| FIT_T2_ip | n | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | C1 | C2 | R0 | P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 388 | 10.7 | 8.9 | 9.7 | 9.3 | 9.3 | 12.7 | 9.7 | 9.8 | 9.4 | 9.7 | 13.1 | 10.3 |
| carve plates | 289 | 8.2 | 8.0 | 9.4 | 9.3 | 9.4 | 11.1 | 8.7 | 9.8 | 9.4 | 9.6 | 14.7 | 9.3 |
| plane plates | 99 | 15.4 | 11.8 | 10.4 | 9.0 | 8.3 | 24.7 | 14.9 | 9.5 | 9.0 | 9.8 | 9.8 | 14.6 |

| FIT_T2_v3b | n | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | C1 | C2 | R0 | P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 388 | 14.3 | 10.0 | 9.0 | 8.8 | 9.1 | 17.1 | 11.8 | 9.6 | 10.4 | 9.2 | 12.0 | 12.0 |
| carve plates | 279 | 13.1 | 9.6 | 8.5 | 8.3 | 8.5 | 14.9 | 10.3 | 8.6 | 9.1 | 8.6 | 13.1 | 11.5 |
| plane plates | 109 | 18.8 | 11.1 | 10.6 | 10.4 | 9.8 | 26.2 | 14.7 | 13.0 | 13.9 | 10.4 | 10.4 | 12.8 |

| FIT_T0_ip | n | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | C1 | C2 | R0 | P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 388 | 10.9 | 9.1 | 9.3 | 8.7 | 8.9 | 14.6 | 13.4 | 9.8 | 11.3 | 9.3 | 18.8 | 10.0 |
| carve plates | 322 | 9.9 | 9.1 | 9.2 | 8.7 | 8.9 | 12.9 | 12.3 | 9.5 | 11.0 | 9.5 | 20.5 | 9.1 |
| plane plates | 66 | 16.4 | 9.8 | 9.6 | 8.8 | 8.7 | 27.0 | 25.2 | 11.8 | 12.0 | 8.9 | 8.9 | 13.5 |

| FIT_T0_v3b | n | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | C1 | C2 | R0 | P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 118 | 9.0 | 6.8 | 4.9 | 5.1 | 4.8 | 11.3 | 8.6 | 5.8 | 6.0 | 4.8 | 10.9 | 7.6 |
| carve plates | 92 | 7.0 | 6.8 | 4.9 | 4.7 | 4.7 | 10.1 | 7.2 | 4.9 | 5.3 | 4.8 | 11.7 | 6.0 |
| plane plates | 26 | 16.2 | 6.9 | 4.9 | 6.2 | 4.9 | 20.2 | 13.8 | 8.5 | 9.6 | 5.6 | 5.6 | 10.8 |

| C_T2_ip | n | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | C1 | C2 | R0 | P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 95 | 7.1 | 5.8 | 8.0 | 8.7 | 8.9 | 10.1 | 6.6 | 6.8 | 4.7 | 6.9 | 6.5 | 10.2 |
| carve plates | 73 | 6.6 | 5.5 | 7.4 | 9.2 | 9.1 | 8.6 | 7.2 | 8.5 | 4.9 | 6.5 | 5.9 | 7.9 |
| plane plates | 22 | 8.1 | 11.6 | 10.3 | 8.1 | 8.4 | 12.5 | 4.6 | 5.4 | 4.4 | 9.7 | 9.7 | 20.1 |

| D_T0_ip | n | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | C1 | C2 | R0 | P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 21 | 5.2 | 6.0 | 6.8 | 7.1 | 7.2 | 10.3 | 6.5 | 7.1 | 4.8 | 7.3 | 11.2 | 9.4 |
| carve plates | 15 | 4.1 | 3.2 | 6.8 | 7.1 | 7.2 | 8.3 | 5.5 | 7.1 | 4.7 | 7.5 | 13.6 | 8.1 |
| plane plates | 6 | 12.2 | 11.9 | 7.6 | 7.5 | 7.5 | 19.3 | 12.6 | 7.4 | 6.7 | 5.7 | 5.7 | 16.3 |

| D_T2_ip | n | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | C1 | C2 | R0 | P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 21 | 8.8 | 8.0 | 8.5 | 8.2 | 7.8 | 15.0 | 10.5 | 6.2 | 6.7 | 7.3 | 5.8 | 12.0 |
| carve plates | 12 | 7.6 | 6.5 | 9.7 | 10.2 | 10.6 | 11.7 | 9.9 | 10.5 | 7.4 | 8.6 | 8.3 | 10.0 |
| plane plates | 9 | 17.8 | 17.0 | 8.5 | 6.3 | 7.1 | 22.8 | 14.1 | 4.8 | 5.0 | 5.8 | 5.8 | 17.2 |
<!-- end3: plates3 -->

### 9.5 The layer itself

The table gives `d = 10 (Vc - Vt) / A` in mm of the carve on the T2 FIT rows, against the carve consistency s, the median height of the item, S / A, the dish-offset flag and the neighbour flag, in quartile bins with the Spearman rank correlation. The second table gives d of the carve and of plane closing by true-volume band, and the spread of d that remains after L1, L2, L6 and L4 (out of fold); that spread bounds what a constant layer can do.

<!-- block3: layer3 -->
**The layer itself: d = 10 (Vc - Vt) / A of the carve in mm on the T2 FIT rows, against s, the height, S / A, the dish-offset flag and the neighbour flag**

iphone_v2

| quantity | bin | range | items | plates | d median [q25, q75] mm | Spearman rho |
|---|---|---|---|---|---|---|
| s (mm) | all | 1.69 to 19.41 | 1092 | 388 | 2.59 [0.99, 4.67] | 0.42 |
| s (mm) | Q1 | 1.69 to 3.95 | 273 | 94 | 1.32 [0.14, 2.69] |  |
| s (mm) | Q2 | 3.95 to 5.82 | 273 | 105 | 2.17 [0.79, 3.65] |  |
| s (mm) | Q3 | 5.83 to 12.21 | 269 | 97 | 3.39 [1.75, 5.01] |  |
| s (mm) | Q4 | 12.24 to 19.41 | 277 | 92 | 4.25 [2.27, 6.58] |  |
| height (mm) | all | 3.46 to 54.14 | 1092 | 388 | 2.59 [0.99, 4.67] | 0.17 |
| height (mm) | Q1 | 3.46 to 12.34 | 273 | 173 | 1.79 [0.57, 2.88] |  |
| height (mm) | Q2 | 12.37 to 17.23 | 273 | 200 | 2.74 [1.34, 4.27] |  |
| height (mm) | Q3 | 17.24 to 22.73 | 273 | 202 | 3.66 [1.87, 6.14] |  |
| height (mm) | Q4 | 22.74 to 54.14 | 273 | 189 | 2.82 [0.45, 5.17] |  |
| S / A | all | 0.00 to 5.68 | 1092 | 388 | 2.59 [0.99, 4.67] | -0.09 |
| S / A | Q1 | 0.00 to 0.57 | 273 | 153 | 2.43 [1.11, 4.21] |  |
| S / A | Q2 | 0.57 to 1.23 | 273 | 193 | 3.01 [1.61, 5.09] |  |
| S / A | Q3 | 1.23 to 1.95 | 273 | 193 | 2.90 [1.26, 5.03] |  |
| S / A | Q4 | 1.95 to 5.68 | 273 | 163 | 1.74 [0.08, 3.72] |  |
| dish offset | above floor |  | 458 | 229 | 3.10 [1.49, 5.26] |  |
| dish offset | at floor |  | 625 | 279 | 2.32 [0.64, 4.25] |  |
| dish offset | missing |  | 9 | 5 | 0.72 [-0.84, 4.17] |  |
| neighbour | alone |  | 181 | 121 | 2.56 [1.16, 5.07] |  |
| neighbour | with neighbour |  | 911 | 340 | 2.60 [0.96, 4.58] |  |

lidar_v3b

| quantity | bin | range | items | plates | d median [q25, q75] mm | Spearman rho |
|---|---|---|---|---|---|---|
| s (mm) | all | 1.71 to 18.34 | 1092 | 388 | 2.23 [-0.06, 4.80] | 0.53 |
| s (mm) | Q1 | 1.71 to 3.97 | 273 | 97 | -0.37 [-2.12, 1.27] |  |
| s (mm) | Q2 | 3.98 to 7.60 | 271 | 102 | 2.04 [0.23, 3.57] |  |
| s (mm) | Q3 | 7.66 to 12.88 | 275 | 99 | 3.66 [1.71, 5.86] |  |
| s (mm) | Q4 | 12.93 to 18.34 | 273 | 90 | 4.53 [1.97, 6.55] |  |
| height (mm) | all | 2.41 to 61.09 | 1092 | 388 | 2.23 [-0.06, 4.80] | 0.22 |
| height (mm) | Q1 | 2.41 to 12.11 | 273 | 171 | 1.34 [-0.59, 2.95] |  |
| height (mm) | Q2 | 12.16 to 16.80 | 273 | 197 | 2.19 [0.33, 4.08] |  |
| height (mm) | Q3 | 16.80 to 22.35 | 273 | 206 | 2.90 [0.19, 6.04] |  |
| height (mm) | Q4 | 22.40 to 61.09 | 273 | 190 | 3.21 [0.24, 6.06] |  |
| S / A | all | 0.00 to 6.02 | 1092 | 388 | 2.23 [-0.06, 4.80] | -0.16 |
| S / A | Q1 | 0.00 to 0.65 | 273 | 143 | 2.57 [0.71, 4.82] |  |
| S / A | Q2 | 0.65 to 1.18 | 273 | 189 | 3.26 [1.09, 5.82] |  |
| S / A | Q3 | 1.18 to 1.67 | 273 | 187 | 1.94 [-0.49, 4.80] |  |
| S / A | Q4 | 1.67 to 6.02 | 273 | 163 | 0.87 [-1.20, 3.41] |  |
| dish offset | above floor |  | 684 | 301 | 2.18 [-0.05, 4.75] |  |
| dish offset | at floor |  | 396 | 205 | 2.43 [0.29, 4.90] |  |
| dish offset | missing |  | 12 | 5 | -5.62 [-8.65, -1.29] |  |
| neighbour | alone |  | 224 | 148 | 2.48 [0.24, 5.13] |  |
| neighbour | with neighbour |  | 868 | 333 | 2.19 [-0.13, 4.75] |  |

**Equivalent thickness d in mm by true-volume band (dish-offset flag: all): the carve (CV), plane closing (C2), and what remains after L1, L2, L6 and L4 (out of fold)**

iphone_v2

| band (mL) | items | CV: d median [q25, q75] | C2: d median [q25, q75] | L1: d median [q25, q75] | L2: d median [q25, q75] | L6: d median [q25, q75] | L4: d median [q25, q75] |
|---|---|---|---|---|---|---|---|
| <10 | 88 | 2.96 [1.61, 4.31] | 2.95 [1.96, 3.84] | 0.96 [-0.39, 2.31] | 0.25 [-0.74, 1.34] | 2.38 [0.63, 3.86] | 2.23 [0.78, 3.13] |
| 10-20 | 325 | 2.50 [1.23, 4.53] | 1.29 [0.08, 2.33] | 0.50 [-0.77, 2.53] | 0.04 [-1.70, 1.44] | 1.23 [-0.44, 2.95] | 0.82 [-0.28, 2.16] |
| 20-40 | 220 | 3.13 [1.32, 5.03] | 0.73 [-0.64, 2.33] | 1.13 [-0.78, 3.03] | 0.41 [-1.54, 2.41] | 1.39 [-0.82, 3.29] | 0.61 [-0.97, 2.24] |
| 40-80 | 206 | 2.60 [0.57, 4.81] | -0.56 [-2.08, 1.34] | 0.58 [-1.43, 2.81] | -0.23 [-1.94, 1.47] | 0.47 [-2.49, 2.81] | -0.52 [-2.24, 1.00] |
| >=80 | 253 | 2.13 [0.48, 4.40] | -1.59 [-3.19, 0.37] | 0.13 [-1.52, 2.40] | -0.31 [-1.95, 0.84] | -0.20 [-2.55, 2.13] | -1.48 [-3.20, 0.04] |
| all | 1092 | 2.59 [0.99, 4.67] | 0.50 [-1.29, 2.20] | 0.58 [-1.02, 2.67] | -0.05 [-1.67, 1.45] | 0.97 [-1.11, 2.98] | 0.15 [-1.58, 1.84] |

lidar_v3b

| band (mL) | items | CV: d median [q25, q75] | C2: d median [q25, q75] | L1: d median [q25, q75] | L2: d median [q25, q75] | L6: d median [q25, q75] | L4: d median [q25, q75] |
|---|---|---|---|---|---|---|---|
| <10 | 88 | 2.15 [0.51, 4.18] | 2.97 [1.67, 4.28] | 0.15 [-1.23, 2.18] | -0.43 [-1.54, 0.73] | 1.66 [-0.15, 3.54] | 1.80 [0.37, 3.17] |
| 10-20 | 325 | 2.14 [-0.11, 4.63] | 1.46 [0.05, 2.97] | 0.14 [-2.11, 2.63] | -1.08 [-3.35, 1.00] | 0.91 [-1.64, 3.49] | 0.80 [-0.70, 2.44] |
| 20-40 | 220 | 2.24 [0.39, 4.84] | 1.22 [-0.25, 2.66] | 0.24 [-1.66, 2.84] | -0.51 [-2.92, 0.81] | 0.62 [-1.94, 3.68] | 0.68 [-0.87, 2.22] |
| 40-80 | 206 | 2.38 [-0.30, 5.27] | 0.25 [-1.35, 2.01] | 0.38 [-2.30, 3.23] | -0.85 [-3.34, 1.21] | 0.23 [-2.77, 3.03] | -0.26 [-2.15, 1.45] |
| >=80 | 253 | 2.20 [-0.20, 4.80] | -0.32 [-1.68, 1.16] | 0.20 [-2.20, 2.80] | -0.74 [-2.33, 1.04] | -0.34 [-2.96, 2.82] | -0.75 [-2.17, 0.76] |
| all | 1092 | 2.23 [-0.06, 4.80] | 0.88 [-0.70, 2.52] | 0.23 [-1.99, 2.80] | -0.72 [-2.91, 0.96] | 0.58 [-2.11, 3.26] | 0.29 [-1.40, 2.00] |
<!-- end3: layer3 -->

## 10. Decision record (stage 3)

This section applies `7.5` mechanically, with the readings of `7.10`, to the numbers of section 9. It was committed before the HOLD rows were scored, and nothing in it is chosen or changed after them. The sentence of the next block is what the rule returns.

<!-- block3: result3 -->
**Result of 7.5: No layer arm: 3 candidates were examined by the selection rule (L3, L4, L5) and none passed; C1 and C2 stand as stage 1 left them.**

Candidates examined, in order: L3, L4, L5. At most 3 are examined.
The HOLD read-out of 7.6 takes L3 (not selected).
<!-- end3: result3 -->

### 10.1 Selection, success and guards

The first table gives the selection steps: the candidates left, the best of them, the window around its score, and the candidate the rule returns. A candidate that fails the success condition or a guard is reported and removed, the window is formed again from the best remaining score, and at most three candidates are examined. The second table gives the success condition of each examined candidate (score minus the score of C2 and of P2; the family-clustered interval decides, the scene-clustered interval and the seeds are read-outs). The third table gives every guard with its numbers. The last table is the read-out next to guard 3: guard 3 is applied as declared, as a point comparison, and the table gives the share of bootstrap replicates in which it would fail.

<!-- block3: chain3 -->
**7.5 applied mechanically (B = 10000, seeds 20261204 and 20261205)**

Selection steps: the window is formed again from the best remaining score after each failure (7.10 item 1)

| step | candidates left | best of them | window of 0.5 points | returned (fewest numbers, list order) | score | numbers fitted on all FIT rows | outcome |
|---|---|---|---|---|---|---|---|
| 1 | L1, L2, L6, L7, L3, L4, L8, L5 | L3 (12.44) | L3, L4, L5 | L3 | 12.44 | t = 1, g = 0.05 | fails: success, g2 |
| 2 | L1, L2, L6, L7, L4, L8, L5 | L5 (12.45) | L4, L5 | L4 | 12.66 | t = 4, w = 0.75 | fails: success, g2, g4 |
| 3 | L1, L2, L6, L7, L8, L5 | L5 (12.45) | L5 | L5 | 12.45 | t = 1, tp = 1, g = 0, w = 0.75 | fails: success, g2 |

Success condition of each examined candidate: score minus the score of C2 and of P2, 95 % interval, family clusters decide

| candidate | score | minus C2, family clusters | upper end below 0 (C2) | minus P2, family clusters | upper end below 0 (P2) | minus C2, scene clusters (read-out) | minus P2, scene clusters (read-out) | seeds with upper end below 0, family, C2 | seeds with upper end below 0, family, P2 | seeds with upper end below 0, scene, C2 | seeds with upper end below 0, scene, P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| L3 | 12.44 | -0.27 [-1.50, +1.08] | no | -2.93 [-4.08, -0.39] | yes | -0.27 [-0.96, +0.51] | -2.93 [-3.84, -1.37] | 0 of 100 | 100 of 100 | 0 of 100 | 100 of 100 |
| L4 | 12.66 | -0.05 [-1.59, +1.22] | no | -2.71 [-4.21, -0.63] | yes | -0.05 [-1.13, +0.97] | -2.71 [-3.80, -1.31] | 0 of 100 | 100 of 100 | 0 of 100 | 100 of 100 |
| L5 | 12.45 | -0.25 [-1.89, +1.17] | no | -2.91 [-4.06, -1.07] | yes | -0.25 [-1.23, +0.74] | -2.91 [-3.87, -1.57] | 0 of 100 | 100 of 100 | 0 of 100 | 100 of 100 |

Guards of each examined candidate with their numbers (medians in percent, differences in points)

| candidate | guard | cell | items | candidate value | reference value | difference | limit | holds |
|---|---|---|---|---|---|---|---|---|
| L3 | 1 items of 80 mL and above | iphone_v2 | 253 | 8.57 | 8.59 | -0.03 | not above 1 (R0) | yes |
| L3 | 1 items of 80 mL and above | lidar_v3b | 253 | 6.26 | 8.09 | -1.83 | not above 1 (R0) | yes |
| L3 | 2 validation plates | C_T2_ip | 381 | 9.41 | 7.55 | 1.86 | not above 1 (C1) | no |
| L3 | 3 bias, signed medians | iphone_v2 | 1092 | -0.34 | 4.05 | -3.71 | not above 0 (absolute value of the candidate minus that of C2) | yes |
| L3 | 3 bias, signed medians | lidar_v3b | 1092 | 3.14 | 6.86 | -3.72 | not above 0 (absolute value of the candidate minus that of C2) | yes |
| L3 | 4 small items | <10, iphone_v2 | 88 | 116.12 | 160.20 | -44.08 | below 0 (C2) | yes |
| L3 | 4 small items | <10, lidar_v3b | 88 | 101.45 | 143.18 | -41.74 | below 0 (C2) | yes |
| L3 | 4 small items | 10-20, iphone_v2 | 325 | 14.38 | 16.16 | -1.78 | below 0 (C2) | yes |
| L3 | 4 small items | 10-20, lidar_v3b | 325 | 17.91 | 19.09 | -1.18 | below 0 (C2) | yes |
| L4 | 1 items of 80 mL and above | iphone_v2 | 253 | 8.06 | 8.59 | -0.53 | not above 1 (R0) | yes |
| L4 | 1 items of 80 mL and above | lidar_v3b | 253 | 6.67 | 8.09 | -1.43 | not above 1 (R0) | yes |
| L4 | 2 validation plates | C_T2_ip | 381 | 9.69 | 7.55 | 2.14 | not above 1 (C1) | no |
| L4 | 3 bias, signed medians | iphone_v2 | 1092 | 1.09 | 4.05 | -2.96 | not above 0 (absolute value of the candidate minus that of C2) | yes |
| L4 | 3 bias, signed medians | lidar_v3b | 1092 | 2.35 | 6.86 | -4.52 | not above 0 (absolute value of the candidate minus that of C2) | yes |
| L4 | 4 small items | <10, iphone_v2 | 88 | 113.87 | 160.20 | -46.33 | below 0 (C2) | yes |
| L4 | 4 small items | <10, lidar_v3b | 88 | 87.88 | 143.18 | -55.30 | below 0 (C2) | yes |
| L4 | 4 small items | 10-20, iphone_v2 | 325 | 15.16 | 16.16 | -1.00 | below 0 (C2) | yes |
| L4 | 4 small items | 10-20, lidar_v3b | 325 | 19.48 | 19.09 | 0.40 | below 0 (C2) | no |
| L5 | 1 items of 80 mL and above | iphone_v2 | 253 | 8.67 | 8.59 | 0.07 | not above 1 (R0) | yes |
| L5 | 1 items of 80 mL and above | lidar_v3b | 253 | 7.02 | 8.09 | -1.07 | not above 1 (R0) | yes |
| L5 | 2 validation plates | C_T2_ip | 381 | 10.09 | 7.55 | 2.54 | not above 1 (C1) | no |
| L5 | 3 bias, signed medians | iphone_v2 | 1092 | -0.24 | 4.05 | -3.81 | not above 0 (absolute value of the candidate minus that of C2) | yes |
| L5 | 3 bias, signed medians | lidar_v3b | 1092 | 1.44 | 6.86 | -5.43 | not above 0 (absolute value of the candidate minus that of C2) | yes |
| L5 | 4 small items | <10, iphone_v2 | 88 | 105.93 | 160.20 | -54.28 | below 0 (C2) | yes |
| L5 | 4 small items | <10, lidar_v3b | 88 | 87.29 | 143.18 | -55.89 | below 0 (C2) | yes |
| L5 | 4 small items | 10-20, iphone_v2 | 325 | 14.02 | 16.16 | -2.14 | below 0 (C2) | yes |
| L5 | 4 small items | 10-20, lidar_v3b | 325 | 17.46 | 19.09 | -1.63 | below 0 (C2) | yes |

Read-out next to guard 3 (point comparison as declared): percent of the bootstrap replicates in which |signed median| of the candidate exceeds that of C2 on the T2 FIT rows

| candidate | replicates | fails under iphone_v2 | fails under lidar_v3b | fails under either | replicates used |
|---|---|---|---|---|---|
| L3 | family clusters | 27.5 | 3.3 | 27.5 | 10000 |
| L3 | scene clusters | 1.6 | 0.0 | 1.6 | 10000 |
| L4 | family clusters | 17.4 | 5.2 | 17.6 | 10000 |
| L4 | scene clusters | 0.0 | 0.0 | 0.0 | 10000 |
| L5 | family clusters | 25.4 | 6.8 | 25.4 | 10000 |
| L5 | scene clusters | 0.7 | 0.0 | 0.7 | 10000 |
<!-- end3: chain3 -->

### 10.2 The seeds

The success differences of the examined candidates were recomputed at the seeds `20270001` to `20270100`, with the family clusters and with the scene clusters. This is a read-out; the declared seed decides.

<!-- block3: seeds3 -->
**The 100 seeds 20270001 to 20270100: score differences of the examined candidates to C2 and P2 (B = 10000; a read-out, the family clusters at the declared seed decide)**

family clusters

| difference | seeds | seeds with the upper end below 0 | largest upper end | smallest upper end |
|---|---|---|---|---|
| L3-C2 | 100 | 0 | 1.12 | 1.05 |
| L3-P2 | 100 | 100 | -0.31 | -0.49 |
| L4-C2 | 100 | 0 | 1.25 | 1.16 |
| L4-P2 | 100 | 100 | -0.60 | -0.70 |
| L5-C2 | 100 | 0 | 1.19 | 1.10 |
| L5-P2 | 100 | 100 | -1.01 | -1.12 |

scene clusters

| difference | seeds | seeds with the upper end below 0 | largest upper end | smallest upper end |
|---|---|---|---|---|
| L3-C2 | 100 | 0 | 0.53 | 0.49 |
| L3-P2 | 100 | 100 | -1.32 | -1.43 |
| L4-C2 | 100 | 0 | 1.04 | 0.98 |
| L4-P2 | 100 | 100 | -1.27 | -1.35 |
| L5-C2 | 100 | 0 | 0.80 | 0.73 |
| L5-P2 | 100 | 100 | -1.52 | -1.59 |
<!-- end3: seeds3 -->

### 10.3 Expectations of 7.8 and 7.9

Each expectation is judged by the mechanical reading of section 8. Expectation (e) is three statements and (f) is two, each judged on its own; (g) is conditional.

<!-- block3: expect3 -->
**Expectations of 7.8 and 7.9, judged mechanically (readings in section 8)**

| id | expectation of 7.8 / 7.9 | what came out | verdict |
|---|---|---|---|
| a | L1 fits t between 2.0 and 3.0 mm in every fold | t of L1 over 45 folds: smallest 2, largest 2.5, 0 folds outside | held |
| b | L1's score is below C2's 12.70, between 9 and 12 | score(L1) 17.55, score(C2) 12.70 | failed |
| c | below 10 mL L1's median APE is between 30 and 80 % (against about 157) | median APE of L1 below 10 mL: iphone_v2 64.3, lidar_v3b 76.4 | held |
| d | L2 is not better than L1 | score(L2) 15.36, score(L1) 17.55 | failed |
| e1 | L4 or L5 is the best candidate (planner's reading, 7.10: L4, L5 or L8) | the lowest candidate score is L3 (12.44) | failed |
| e2 | the best candidate leads by a small margin (planner's reading, 7.10: below 1.0 point) | L5 (12.45) follows L3 (12.44): margin 0.02 | held |
| e3 | the selection rule returns L1 or L4 | the selection rule returns L3 | failed |
| f1 | on the real cells the carve's d is about 1 mm, below the simulated 2.1 mm | median d of the carve on the four real cells 0.38 mm; simulated, 80 mL and above, iphone_v2: 2.13 mm | failed |
| f2 | a layer fitted here over-corrects the real cells by a few per cent | median signed error of L1 on the four real cells -4.8 percent | held |
| g | L6 or L7 fits better than L1 below 20 mL only if small items have a large carve boundary for their footprint | condition not met: iphone_v2: median S / A 0.77 below 20 mL against 1.50 above; lidar_v3b: median S / A 0.83 below 20 mL against 1.42 above | condition not met |

held: 4; failed: 5; condition not met: 1; not judged: 0.
<!-- end3: expect3 -->

## 11. HOLD families (stage 3)

The rows of the HOLD families were read twice before this stage (the size-policy study and stage 1); this is their third use, and every table below says so. They were scored once, after the decision record of this stage was committed, with the numbers fitted on all FIT rows and nothing refitted, for the candidate that `7.5` returned or, if none passed, for the best-scoring candidate labelled not selected, next to R0, C2, C1 and P2 (`7.6`). Nothing is chosen or changed after them.

<!-- block3: hold3_rows -->
**HOLD items scored once, after the decision record was committed (third use of the HOLD rows)**

The candidate is L3 (not selected), with the numbers fitted on all FIT rows, next to R0, C2, C1, P2.

| cell | HOLD items |
|---|---|
| A_T0_ip | 514 |
| A_T2_ip | 513 |
| A_T2_v3b | 512 |

HOLD items of the older plates (set D): 2 per cell, listed below, not scored as a cell.
<!-- end3: hold3_rows -->

### 11.1 By cell

<!-- block3: hold3_cells -->
A_T0_ip, HOLD items (third use of the HOLD rows)

| arm | items | plates | median APE [family 95 %] | median APE [scene 95 %] | signed median | minus R0 [family 95 %] | minus C2 [family 95 %] |
|---|---|---|---|---|---|---|---|
| L3 | 514 | 243 | 11.2 [8.0, 20.0] | 11.2 [10.1, 13.1] | 0.7 | -10.3 [-14.5, -4.8] | -1.6 [-6.4, +0.5] |
| R0 | 514 | 243 | 21.5 [14.0, 34.1] | 21.5 [17.9, 24.9] | 18.8 |  | +8.7 [+3.2, +12.4] |
| C2 | 514 | 243 | 12.9 [8.0, 25.3] | 12.9 [11.0, 15.6] | 6.6 | -8.7 [-12.4, -3.2] |  |
| C1 | 514 | 243 | 14.5 [7.7, 26.6] | 14.5 [12.1, 16.9] | 10.3 | -7.0 [-10.5, -2.7] | +1.7 [-1.5, +2.7] |
| P2 | 514 | 243 | 14.2 [9.5, 22.3] | 14.2 [12.2, 16.1] | 4.4 | -7.3 [-12.3, -3.3] | +1.4 [-4.3, +3.4] |

A_T2_ip, HOLD items (third use of the HOLD rows)

| arm | items | plates | median APE [family 95 %] | median APE [scene 95 %] | signed median | minus R0 [family 95 %] | minus C2 [family 95 %] |
|---|---|---|---|---|---|---|---|
| L3 | 513 | 243 | 12.1 [7.8, 21.1] | 12.1 [10.3, 13.9] | -1.4 | -5.8 [-10.6, -2.2] | -1.6 [-5.9, +0.1] |
| R0 | 513 | 243 | 17.9 [11.6, 32.0] | 17.9 [15.4, 21.6] | 14.1 |  | +4.2 [+0.5, +7.7] |
| C2 | 513 | 243 | 13.7 [8.3, 26.5] | 13.7 [11.6, 15.7] | 4.7 | -4.2 [-7.7, -0.5] |  |
| C1 | 513 | 243 | 13.9 [7.6, 26.9] | 13.9 [11.5, 17.2] | 7.7 | -4.0 [-7.6, +0.0] | +0.2 [-1.8, +2.0] |
| P2 | 513 | 243 | 14.6 [10.4, 21.5] | 14.6 [12.8, 16.1] | 0.2 | -3.3 [-10.8, +0.9] | +0.9 [-5.6, +3.4] |

A_T2_v3b, HOLD items (third use of the HOLD rows)

| arm | items | plates | median APE [family 95 %] | median APE [scene 95 %] | signed median | minus R0 [family 95 %] | minus C2 [family 95 %] |
|---|---|---|---|---|---|---|---|
| L3 | 512 | 243 | 12.7 [8.4, 24.9] | 12.7 [10.6, 14.9] | -2.1 | -6.2 [-9.6, -2.5] | -0.5 [-3.7, +2.8] |
| R0 | 512 | 243 | 18.8 [12.7, 30.5] | 18.8 [16.3, 21.9] | 2.0 |  | +5.7 [+3.2, +7.8] |
| C2 | 512 | 243 | 13.1 [7.7, 24.1] | 13.1 [11.9, 15.1] | 2.5 | -5.7 [-7.8, -3.2] |  |
| C1 | 512 | 243 | 13.7 [7.9, 26.1] | 13.7 [12.1, 15.8] | 3.3 | -5.1 [-7.0, -2.6] | +0.6 [-1.1, +2.5] |
| P2 | 512 | 243 | 19.4 [13.7, 29.1] | 19.4 [16.8, 22.5] | -10.4 | +0.6 [-3.4, +3.8] | +6.3 [+1.8, +9.5] |
<!-- end3: hold3_cells -->

### 11.2 Score of set A

<!-- block3: hold3_score -->
**Score of the HOLD items of set A (the larger of the two T2 medians), third use of the HOLD rows**

| arm | T2 iphone_v2 | T2 lidar_v3b | score | score, family clusters | score, scene clusters |
|---|---|---|---|---|---|
| L3 | 12.10 | 12.67 | 12.67 | 12.67 [8.58, 24.90] | 12.67 [11.09, 14.89] |
| R0 | 17.86 | 18.85 | 18.85 | 18.85 [12.74, 32.03] | 18.85 [16.91, 22.13] |
| C2 | 13.69 | 13.13 | 13.69 | 13.69 [8.38, 26.48] | 13.69 [12.40, 15.83] |
| C1 | 13.86 | 13.74 | 13.86 | 13.86 [8.02, 27.01] | 13.86 [12.20, 17.31] |
| P2 | 14.58 | 19.43 | 19.43 | 19.43 [13.72, 29.08] | 19.43 [16.84, 22.46] |

| difference of scores | family clusters | scene clusters |
|---|---|---|
| L3 minus R0 | -6.18 [-9.95, -3.15] | -6.18 [-8.99, -4.04] |
| L3 minus C2 | -1.02 [-4.90, +1.62] | -1.02 [-2.81, +0.58] |
| L3 minus C1 | -1.19 [-5.37, +0.98] | -1.19 [-3.94, +0.42] |
| L3 minus P2 | -6.76 [-8.75, -3.03] | -6.76 [-9.08, -4.24] |
| C1 minus R0 | -4.99 [-7.01, -1.87] | -4.99 [-7.13, -2.59] |
| C2 minus R0 | -5.16 [-7.74, -2.22] | -5.16 [-7.71, -3.26] |
<!-- end3: hold3_score -->

### 11.3 By size band and by gate path

<!-- block3: hold3_band -->
**Median APE (percent) of the HOLD items by true-volume band (third use of the HOLD rows)**

| A_T0_ip, by true-volume band | n | L3 | R0 | C2 | C1 | P2 |
|---|---|---|---|---|---|---|
| <10 | 231 | 19.6 | 32.4 | 25.5 | 26.6 | 20.7 |
| 10-20 | 63 | 55.3 | 65.6 | 67.7 | 77.5 | 48.1 |
| 20-40 | 103 | 8.1 | 16.4 | 7.4 | 9.3 | 9.8 |
| 40-80 | 58 | 6.0 | 13.8 | 5.3 | 5.7 | 5.9 |
| >=80 | 59 | 7.3 | 7.0 | 8.1 | 5.2 | 7.9 |

| A_T2_ip, by true-volume band | n | L3 | R0 | C2 | C1 | P2 |
|---|---|---|---|---|---|---|
| <10 | 230 | 20.9 | 31.5 | 26.8 | 27.3 | 21.0 |
| 10-20 | 63 | 42.0 | 49.3 | 55.0 | 65.8 | 31.2 |
| 20-40 | 103 | 7.2 | 11.9 | 7.4 | 8.2 | 10.2 |
| 40-80 | 58 | 6.0 | 13.4 | 6.4 | 5.6 | 6.3 |
| >=80 | 59 | 8.3 | 5.8 | 8.9 | 5.6 | 10.1 |

| A_T2_v3b, by true-volume band | n | L3 | R0 | C2 | C1 | P2 |
|---|---|---|---|---|---|---|
| <10 | 229 | 23.9 | 30.5 | 23.3 | 26.3 | 27.7 |
| 10-20 | 63 | 78.6 | 73.8 | 89.8 | 98.9 | 54.7 |
| 20-40 | 103 | 9.0 | 13.5 | 8.0 | 9.0 | 13.6 |
| 40-80 | 58 | 7.9 | 11.0 | 6.2 | 7.0 | 15.9 |
| >=80 | 59 | 5.3 | 7.6 | 5.1 | 4.8 | 11.3 |
<!-- end3: hold3_band -->

<!-- block3: hold3_path -->
**Median APE (percent) of the HOLD items by gate path of the plate (third use of the HOLD rows)**

| A_T0_ip, by gate path of the plate | n | L3 | R0 | C2 | C1 | P2 |
|---|---|---|---|---|---|---|
| carve | 434 | 11.4 | 22.7 | 12.3 | 14.3 | 13.2 |
| plane | 80 | 10.7 | 14.7 | 14.7 | 16.6 | 16.9 |

| A_T2_ip, by gate path of the plate | n | L3 | R0 | C2 | C1 | P2 |
|---|---|---|---|---|---|---|
| carve | 399 | 12.0 | 18.8 | 12.6 | 12.2 | 13.2 |
| plane | 114 | 12.2 | 16.7 | 16.7 | 17.5 | 17.9 |

| A_T2_v3b, by gate path of the plate | n | L3 | R0 | C2 | C1 | P2 |
|---|---|---|---|---|---|---|
| carve | 378 | 12.5 | 20.2 | 12.8 | 13.2 | 21.1 |
| plane | 134 | 13.8 | 14.4 | 14.4 | 16.8 | 16.6 |
<!-- end3: hold3_path -->

### 11.4 Per-plate totals

<!-- block3: hold3_plates -->
**Median total-volume APE (percent), per-plate totals of the HOLD items (third use of the HOLD rows)**

| A_T0_ip | n | L3 | R0 | C2 | C1 | P2 |
|---|---|---|---|---|---|---|
| all | 243 | 9.4 | 19.4 | 10.7 | 12.1 | 11.3 |
| carve plates | 204 | 9.5 | 20.7 | 10.4 | 12.0 | 11.1 |
| plane plates | 39 | 8.2 | 11.3 | 11.3 | 12.5 | 14.2 |

| A_T2_ip | n | L3 | R0 | C2 | C1 | P2 |
|---|---|---|---|---|---|---|
| all | 243 | 10.2 | 16.2 | 10.4 | 11.0 | 11.9 |
| carve plates | 189 | 10.0 | 17.7 | 10.3 | 10.5 | 10.8 |
| plane plates | 54 | 11.4 | 12.3 | 12.3 | 12.1 | 16.9 |

| A_T2_v3b | n | L3 | R0 | C2 | C1 | P2 |
|---|---|---|---|---|---|---|
| all | 243 | 9.7 | 16.4 | 10.2 | 10.9 | 15.7 |
| carve plates | 182 | 9.1 | 16.8 | 9.9 | 9.6 | 16.7 |
| plane plates | 61 | 11.2 | 13.3 | 13.3 | 13.3 | 14.5 |
<!-- end3: hold3_plates -->

<!-- block3: hold3_plates_all_items -->
**Median total-volume APE (percent), per-plate totals over all items of the plate (the usable items outside the HOLD families and the HOLD items) (third use of the HOLD rows)**

| A_T0_ip | n | L3 | R0 | C2 | C1 | P2 |
|---|---|---|---|---|---|---|
| all | 285 | 8.7 | 20.4 | 10.1 | 12.2 | 9.7 |
| carve plates | 237 | 8.5 | 22.1 | 9.6 | 11.8 | 9.6 |
| plane plates | 48 | 10.3 | 11.0 | 11.0 | 14.0 | 11.4 |

| A_T2_ip | n | L3 | R0 | C2 | C1 | P2 |
|---|---|---|---|---|---|---|
| all | 285 | 7.6 | 15.1 | 8.8 | 9.3 | 8.7 |
| carve plates | 218 | 7.6 | 16.6 | 8.7 | 9.0 | 8.0 |
| plane plates | 67 | 8.2 | 10.5 | 10.5 | 12.4 | 11.8 |

| A_T2_v3b | n | L3 | R0 | C2 | C1 | P2 |
|---|---|---|---|---|---|---|
| all | 285 | 8.7 | 14.3 | 10.4 | 11.2 | 10.9 |
| carve plates | 209 | 8.3 | 15.3 | 8.8 | 9.0 | 11.5 |
| plane plates | 76 | 11.1 | 12.2 | 12.2 | 16.3 | 9.3 |
<!-- end3: hold3_plates_all_items -->

### 11.5 Equivalent thickness and the older plates

<!-- block3: hold3_thickness -->
**Equivalent thickness d of the HOLD items, read-out (third use of the HOLD rows)**

A_T2_ip, HOLD items

| band (mL) | items | CV: d median [q25, q75] mm | C2: d median [q25, q75] mm | L3: d median [q25, q75] mm |
|---|---|---|---|---|
| <10 | 230 | 1.30 [0.33, 2.32] | 0.94 [-0.08, 1.88] | 0.16 [-0.84, 1.19] |
| 10-20 | 63 | 3.80 [1.87, 7.25] | 2.75 [0.14, 5.42] | 2.13 [-0.34, 4.88] |
| 20-40 | 103 | 2.79 [1.03, 4.61] | -0.11 [-1.05, 0.99] | -0.46 [-1.55, 0.65] |
| 40-80 | 58 | 2.71 [1.75, 3.85] | -0.13 [-1.06, 0.81] | -0.30 [-1.36, 0.63] |
| >=80 | 59 | 1.16 [0.12, 2.22] | -2.15 [-3.52, -1.05] | -2.06 [-2.90, -1.10] |
| all | 513 | 1.83 [0.59, 3.36] | 0.44 [-0.91, 1.48] | -0.18 [-1.39, 1.00] |

A_T2_v3b, HOLD items

| band (mL) | items | CV: d median [q25, q75] mm | C2: d median [q25, q75] mm | L3: d median [q25, q75] mm |
|---|---|---|---|---|
| <10 | 229 | 0.01 [-1.43, 1.53] | 0.64 [-0.51, 1.57] | -0.18 [-1.38, 0.80] |
| 10-20 | 63 | 4.18 [1.73, 7.97] | 4.55 [0.32, 7.07] | 3.98 [-0.17, 6.63] |
| 20-40 | 103 | 1.70 [-0.89, 3.41] | 0.01 [-1.06, 0.92] | -0.46 [-1.49, 0.63] |
| 40-80 | 58 | 0.87 [-2.09, 2.48] | -0.59 [-1.46, 0.51] | -0.89 [-1.76, 0.33] |
| >=80 | 59 | 0.93 [-0.58, 3.89] | -1.02 [-2.19, -0.12] | -0.99 [-2.03, -0.06] |
| all | 512 | 0.87 [-1.04, 2.66] | 0.29 [-0.96, 1.50] | -0.24 [-1.42, 0.97] |
<!-- end3: hold3_thickness -->

<!-- block3: hold3_D_items -->
**HOLD items of the older plates (set D), per item (third use of the HOLD rows)**

| celltag | scene | item_id | name | true_vol_ml | L3 | R0 | C2 | C1 | P2 | ape_L3 | ape_R0 | ape_C2 | ape_C1 | ape_P2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D_T0_ip | s901002 | 2 | peach | 218.65 | 196.04 | 218.52 | 191.34 | 197.80 | 192.05 | 10.34 | 0.06 | 12.49 | 9.53 | 12.16 |
| D_T2_ip | s901002 | 2 | peach | 218.65 | 186.67 | 207.89 | 182.42 | 188.48 | 182.71 | 14.62 | 4.92 | 16.57 | 13.80 | 16.44 |
<!-- end3: hold3_D_items -->

## 12. Reproduce (stage 3)

Everything runs from `pipeline/` of this repository, one process per stage, no cluster and no GPU. Only the `rows` stage reads the two source files and only the `real` stage reads the stored real runs; both lie outside the repository, and their hashes are in `SOURCES.json` and `real3.json`. The code is `pipeline/eval/fullplates_layer.py`; it reuses `pipeline/eval/fullplates_blend.py` (rows, strata, the paired score block) and the code of the size-policy study (floor, cluster draws, the published numbers of the identity gate). The stages after the identity gate refuse unless `identity.json` passed and is committed, the fold builder and the fit loop are the ones it certified, and the module and its tests are committed.

```
python -m eval.fullplates_layer rows        # rows_slim3.csv.gz, SOURCES.json
python -m eval.fullplates_layer identity    # identity.json (before any candidate)
python -m eval.fullplates_layer fit         # fit3.json, oof3.csv.gz
python -m eval.fullplates_layer score       # core3.json
python -m eval.fullplates_layer tables      # strata3.csv, plates3.csv, layer3.csv, thickness3.csv, readout3.json
python -m eval.fullplates_layer real        # real_cells3.csv, real3.json
python -m eval.fullplates_layer seeds       # seeds3.json, seeds3_family.csv, seeds3_scene.csv (minutes: run it as one background job)
python -m eval.fullplates_layer decide      # decision3.json, TABLES3.md (commit before the next stage)
python -m eval.fullplates_layer doc         # pastes the blocks into docs/FULL_PLATES.md
python -m eval.fullplates_layer hold        # runs once, refuses unless the decision record is committed
python -m pytest tests/test_fullplates_layer.py -q
python -m tools.fullplates_layer_mutants    # results/fullplates/stage3/mutants.json
```

An independent re-derivation needs `rows_slim3.csv.gz` and the declaration (section 7 with the amendment and the readings), not the module. It rebuilds the folds (the family out and every scene that holds an item of it, the scene map from all collected rows of that file), the grid fit (median APE, the earliest grid point within the tolerance), the eight candidates with their grids, the score and its paired cluster intervals (B and the seeds are in section 8), the guards, the real cells from `real_cells3.csv`, and the HOLD rows after the decision. The numbers to compare are in `fit3.json`, `core3.json`, `real3.json`, `decision3.json` and `hold3.json`. The generated blocks of this document are made from the files that the last block of this section lists; the tests read them.

<!-- block3: repro3 -->
**Files of stage 3 and their hashes**

| file | sha256 (first 16) | bytes |
|---|---|---|
| results/fullplates/stage3/rows_slim3.csv.gz | d8749bb7095b7bdc | 518452 |
| results/fullplates/stage3/SOURCES.json | c6298d58363e669d | 2837 |
| results/fullplates/stage3/identity.json | 4256cc729d568d96 | 25357 |
| results/fullplates/stage3/fit3.json | 5a1fb4b91d523bd1 | 70088 |
| results/fullplates/stage3/oof3.csv.gz | 294d38d56fb371d5 | 407560 |
| results/fullplates/stage3/core3.json | bdd172fbf09be626 | 39087 |
| results/fullplates/stage3/strata3.csv | 8bc4a789ff9b2f36 | 130380 |
| results/fullplates/stage3/plates3.csv | cf123e2d8cc726d9 | 21501 |
| results/fullplates/stage3/layer3.csv | 57fff88065212ef4 | 4577 |
| results/fullplates/stage3/thickness3.csv | 4c51615d47c2a9cb | 32994 |
| results/fullplates/stage3/readout3.json | f094723ad8008439 | 423 |
| results/fullplates/stage3/real_cells3.csv | 11fa8b1202af2072 | 507 |
| results/fullplates/stage3/real3.json | c03b104e5e8510f7 | 7637 |
| results/fullplates/stage3/seeds3.json | efc3ec6859273ada | 3669 |
| results/fullplates/stage3/seeds3_family.csv | 592bba31a111b17f | 51817 |
| results/fullplates/stage3/seeds3_scene.csv | c193b3a59ce10fec | 51315 |
| results/fullplates/stage3/decision3.json | 3f2d8babecc699ec | 13366 |
| results/fullplates/stage3/hold3.json | 6ecfd1b02c497f8c | 7296 |
| results/fullplates/stage3/hold3_cells.csv | decbb04c6d1ac226 | 5920 |
| results/fullplates/stage3/hold3_band.csv | 01a772adcc2726ef | 28846 |
| results/fullplates/stage3/hold3_path.csv | c56555da93518de4 | 11229 |
| results/fullplates/stage3/hold3_plates.csv | 24b493d2adb26502 | 3880 |
| results/fullplates/stage3/hold3_plates_all_items.csv | 13edbbcb3c319f9f | 3892 |
| results/fullplates/stage3/hold3_thickness.csv | dc121d39142bdd8c | 16156 |
| results/fullplates/stage3/hold3_D_items.csv | de3b063dc18fd856 | 568 |
| results/fullplates/stage3/mutants.json | 40ff000497aed79a | 29205 |

Code that made the decision record

| file | sha256 (first 16) |
|---|---|
| pipeline/eval/fullplates_layer.py | 0191c5ba9c5d58e5 |
| pipeline/tests/test_fullplates_layer.py | 2571b9692051f80e |
| git head | 2b30e4c96f562934 |
<!-- end3: repro3 -->

## 13. Not verified / limits (stage 3)

- Everything except the four real cells is simulated. Whether real small or thin foods carry the layer at all is not checked: the project has no real item below the smallest of the four real cells.
- The four real cells are two scans of two foods. They cannot decide anything, and L6, L7 and L8 have no read-out on them, because the stored real runs hold no carve-boundary area and no scan was re-run.
- The fits pool the two sensor models, as `7.4` says: one set of fitted numbers serves both, and the tables of section 9 show how far apart the two sensor models sit.
- The grids are those of the declaration. Several fitted numbers sit at an edge of their grid (the table of fitted numbers marks them); a longer grid was not tried.
- Leave-one-family-out has one fold per FIT family; the numbers differ between folds only where the table of fitted numbers says so. The older plates (set D) share five family units with the FIT rows and are not out of family.
- The HOLD rows were used for the third time here; nothing was chosen after their scoring.
- The readings of section 8 beyond the planner's `7.10` are the worker's and the planner may veto them. The reading of the transfer check ("seen") was fixed after the worker had read the volumes and footprints of the four real cells in the hand-off.
- The identity gate compares with the numbers that the size-policy study published. Its per-fold parameters were never published, so the gate compares the fold sizes and the out-of-fold outputs of P2 and P4 element by element, not the per-fold parameters.
- The scene-clustered intervals, the seeds and the replicate shares of guard 3 are read-outs; the declared decision reads the family-clustered interval at the declared seed and guard 3 as a point comparison.
- The per-plate totals of the FIT units are over the FIT items of a plate, not over all items of the plate.
- This stage has not yet been re-derived by an independent worker.
- The stage-1 test `test_data_the_document_has_no_hand_typed_numbers_outside_section_zero` fails since the planner's section 7, which carries numbers, was added to this document; stage 1's files were not edited. The checks of this stage read the sections of this stage after the planner's text only.
- The mutation check (`results/fullplates/stage3/mutants.json`) is a list of hand-made changes of the module tested against its unit tests; two changes that give the same module are not in the list (see the note in the file).

## 14. Planner's reading of stage 3 (2026-12-06 23:08 CST; written after the independent check of commit 52140fbe; a first version of 22:46 CST was held back by the inserting worker because two of its sentences said more than their sources, and is corrected here; sections 7 to 13 are not edited)

1. **The result stands and has been reproduced by a second hand.** `results/fullplates/indep_stage3/report.md`: a re-derivation from the declaration and the rows with its own code. Its first numbers were saved before the committed result files were opened, apart from one slip that its report discloses (a few real-cell numbers of section 9 were seen). After its first comparison it changed one reading of its own, the 1 mL floor of P2, which `docs/SIZE_POLICY.md` defines, and ran again; the counts that follow are from that second run. Of 72261 committed numbers 72191 agree to 1e-9. The other 70 come from two places where the text left a reading open (a value that equals a quartile cut point of the noise estimate; whether the FIT items of the all-items plate table take the out-of-fold or the all-rows numbers), not from arithmetic. Twenty alternative readings were run as full chains: no single one changes the verdict, which rests on two independent failures (the success condition against plane closing, and guard 2). **No layer arm enters the pre-registration of CONFIRM-2; C1 and C2 stand as stage 1 left them.**

2. **What the candidates did.** The best three tie plane closing on the FIT rows (L3 12.44, L4 12.66, L5 12.45 against C2 12.70; L3 minus C2 = -0.27 [-1.50, +1.08]) and cost on the validation plates (L3 9.41, L4 9.69, L5 10.09 against C1's 7.55). Removing a layer does help the smallest items (below 10 mL under `iphone_v2`: L1 64.3 and L2 48.2 against 160.2 for C2), and the layer scaled by the noise estimate (L2) is better than the constant one (L1): my expectation (d) failed.

3. **Why both are true: the layer is two different things.**
   * *The carve's own layer.* The forced carve keeps a shell that grows with the scan's noise estimate (`docs/FULL_PLATES_NOISE.md`, T2 and T5: 0.231 to 0.696 mm per mm). The parallel session's layer table on the 46 single-food DEV items (`/home/nate/data/foodseg_par/coord/recon_layers_for_main.md`, commit 74e6305f on `par-tracks`; descriptive) shows the part that does not come from noise: the carve's layer has a median of 2.83 mm under `iphone_v2` and 2.48 mm under `lidar_v3b` at the shipped rung and is still 2.02 mm with true poses and clean depth, while plane closing sits at 0.13, -0.01 and 0.09 mm. The carve keeps what no view saw; the blend C1 already discounts it by giving the carve a quarter of the weight.
   * *The small items' layer.* The band below 10 mL of the FIT rows is one food, tortilla chips (75 of 88 items; `docs/FULL_PLATES_NOISE.md`, T1). What a layer removes there is the air under a thin curved sheet. That is a property of the food, not of an estimator, and a layer fitted to it is wrong for every food that lies flat: this is the cost on the validation plates, which hold no item below 10 mL.
   So no correction computed from the scan alone can serve both. The name can say what the scan cannot see; that is stage 4 (`docs/FULL_PLATES_THIN.md`).

4. **The real cells.** The declared first sentence of the result was triggered as declared: the carve's layer on the four real cells has a median of 0.38 mm against 2.13 mm for the simulated band of 80 mL and above. Read with the noise read-out, that comparison was not matched: the two real scans have noise estimates of 2.30 and 4.49 mm, and at those levels the simulated carve layer has medians of 0.25 and 1.42 mm (T6), with the real cells above it in the first scan (2.51 and 0.90 mm) and below it in the second (-0.14 and -0.48 mm). The second scan is the towel scan; `docs/COV_GAP.md` reproduced its plane-closing loss with a support surface 5.45 to 5.89 mm too high under the food, which is consistent with the data and not a proof. So the four real cells neither show the simulated layer nor show its absence; "the layer may belong to the simulator" was the declared reading of an unmatched comparison, and I do not rest anything on it in either direction.

5. **Points of the independent check that I accept as limits.** Guard 2 compares a layer arm with C1 on plates that hold no small item; that is the guard's purpose (a correction for small items must not cost on ordinary ones), and it is also why the guard is hard to pass. The order in which L3, L4 and L5 were examined is bookkeeping (their scores lie within 0.22 points). The three places where the text was silent (the quartile cut point, the all-items plate table, the 1 mL floor of P2) are recorded by a dated note of the worker below this section; none changes a number that entered the decision.

6. **Expectations.** Four held, five failed, one had no case. The failures: I expected the constant layer to score below plane closing (it scored 17.55 against 12.70), the noise-scaled layer not to beat the constant one (it did, 15.36 against 17.55), a blended candidate to come out lowest and the rule to return L1 or L4 (the lowest is L3 and the rule returned L3), and the carve's layer on the real cells to be about 1 mm (0.38 mm). Behind them is one error of mine: I took the small items' excess for a layer of the estimator.

## 15. Notes of the worker on readings the text left open and on two lines of section 13 that are out of date (2026-12-06 23:18 CST; from the independent check 52140fbe)

These notes are the worker's, not the planner's: they were written by the worker that inserted section `14`, which is the planner's text and is not edited. The counts are those of `results/fullplates/indep_stage3/report.json` and, for the first comparison, of `compare_first_run.json` in the same folder.

- (i) *The quartile bins of the noise estimate.* In `results/fullplates/stage3/layer3.csv` a value equal to a cut point goes into the UPPER bin (`quartile_bins` in `pipeline/eval/fullplates_layer.py` uses `np.searchsorted(..., side="right")`). The independent check first put it into the lower bin, which leaves 21 differences in that file (245 of 266 numbers agree); with the upper bin 266 of 266 agree.
- (ii) *The all-items plate table of the HOLD stage.* `results/fullplates/stage3/hold3_plates_all_items.csv` scores the FIT items of a plate with the numbers fitted on ALL FIT rows, not with out-of-fold numbers (`hold_compute` in `pipeline/eval/fullplates_layer.py` applies the fits of all FIT rows to every item of the plate). The independent check used the out-of-fold numbers for the FIT items, which leaves 49 differences (176 of 225 numbers agree); with the all-rows numbers 225 of 225 agree.
- (iii) *The floor of P2.* P2 is applied with its final floor of 1 mL, as `docs/SIZE_POLICY.md` `0.2` defines it (`p2_volumes` calls `eval.size_policy.apply`, which floors every output last); section `7.3` does not repeat it. The independent check first read P2 without that floor, and 50 of the 120 differences of its first comparison came from that reading.
- (iv) *Two lines of section `13` are out of date as of this note and are left as written.* The line "- This stage has not yet been re-derived by an independent worker." is out of date: it has been, in `results/fullplates/indep_stage3/report.md`. The bullet "- The stage-1 test `test_data_the_document_has_no_hand_typed_numbers_outside_section_zero` fails since the planner's section 7, which carries numbers, was added to this document; stage 1's files were not edited. The checks of this stage read the sections of this stage after the planner's text only." is out of date: the failure was fixed by commit fecb5778.
