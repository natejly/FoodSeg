# Independent re-derivation of full plates, stage 1 (checker report)

Generated 2026-12-06 21:18:36 CST by `pipeline/tools/fullplates_indep.py` (stages `compute`, `seeds`, `compare`); all outputs in `results/fullplates/indep_stage1/`. The checker did not read `pipeline/eval/fullplates_blend.py`, its tests, `pipeline/tools/fullplates_mutants.py` or sections 1 to 4 and 6 of `docs/FULL_PLATES.md`, and did not read any bootstrap function: the draw convention below was fixed on the published identity-gate interval of the declaration text and then reproduced every committed interval.

## Verdict

**The committed numbers are reproduced from the declaration and the rows: 18800 of 18800 numbers compared agree (tolerance |a-b| <= 1e-9 max(1,|a|,|b|); the largest deviation of an agreeing number is 1.1e-13), 0 disagree.** The decision comes out the same: C1 carries over (conditions 1 to 4 [True, True, True, True]).

## 1. Rows, roles, counts (own reading of the HOLD rule)

* 6468 rows (sha256 of the rows file `c8d238b29158f63a...`). HOLD by my own reading: the 11 family units of `hold_families.txt` match a row if its family unit is one of them (1541 rows) or if its category, normalised (lower case, `_` to space), is one of the components of a HOLD family unit (1541 rows; the older plates carry lower-case names; `Cereal bars`, `Nutrition bars`, `Green_Bean`, `Green_beans` are components); the two readings disagree on 0 rows. Total HOLD-family rows 1541 = 1539 in set A (cells {'A_T0_ip': 514, 'A_T2_ip': 513, 'A_T2_v3b': 512}) + 2 in set D (one peach, plate s901002, in both D cells). The stage's own `hold` flag disagrees with mine on 0 rows.
* Roles: FIT = A outside HOLD + B = **3673 rows** ({'A_T0_ip': 695, 'A_T2_ip': 695, 'A_T2_v3b': 695, 'B_T0_ip': 397, 'B_T0_v3b': 397, 'B_T2_ip': 397, 'B_T2_v3b': 397}), 45 family units, 388 scenes; T2 FIT rows per sensor table {'T2/ip': 1092, 'T2/v3b': 1092}; VAL (set C) 1124 rows; older plates (set D) 130 rows without the HOLD-family item (+2 with it).

| cell | set | rows | plates | FIT | HOLD | VAL | OLD | HOLD item in D |
|---|---|---|---|---|---|---|---|---|
| A_T0_ip | A | 1209 | 285 | 695 | 514 | 0 | 0 | 0 |
| A_T2_ip | A | 1208 | 285 | 695 | 513 | 0 | 0 | 0 |
| A_T2_v3b | A | 1207 | 285 | 695 | 512 | 0 | 0 | 0 |
| B_T0_ip | B | 397 | 118 | 397 | 0 | 0 | 0 | 0 |
| B_T2_ip | B | 397 | 118 | 397 | 0 | 0 | 0 | 0 |
| B_T0_v3b | B | 397 | 118 | 397 | 0 | 0 | 0 | 0 |
| B_T2_v3b | B | 397 | 118 | 397 | 0 | 0 | 0 | 0 |
| C_T2_ip | C | 381 | 95 | 0 | 0 | 381 | 0 | 0 |
| C_R2_ip | C | 371 | 93 | 0 | 0 | 371 | 0 | 0 |
| C_R3_ip | C | 372 | 93 | 0 | 0 | 372 | 0 | 0 |
| D_T0_ip | D | 66 | 21 | 0 | 0 | 0 | 65 | 1 |
| D_T2_ip | D | 66 | 21 | 0 | 0 | 0 | 65 | 1 |

## 2. Arms and the blend function

C1, BL25, BL50 were computed from the formula of the declaration (exp of the weighted sum of logs of the floored volumes, weight on the plane volume) and with `eval.voldial_r2a.log_blend(Vp, Vc, w)` (imported: True): the two are bit-identical on all 6468 rows (`np.array_equal` True, True, True); the power-product form F(Vp)^w F(Vc)^(1-w) agrees to 1.2e-15 relative. `log_blend(va, vb, w)` gives `va` unfloored for w >= 1 and `vb` for w <= 0, otherwise the floored blend; the declared weights are interior, so the floor applies. P4 was re-fitted by SIZE_POLICY 0.5/0.6 from the declaration alone (grid tau x k, all FIT rows pooled, ties to the earlier grid point): tau = 80, k = 2 (median APE 13.8640 on the FIT rows); its validation numbers 7.5496 / -1.8578 reproduce the declaration's 7.55 / -1.86 and the committed P4 columns.

## 3. Identity gate of the declaration (0.5), my numbers against the text of the declaration

Validation P0 9.19 / +2.40, P1 9.42 / -6.74 (declared 9.19 / +2.40 and 9.42 / -6.74); FIT iphone T2 by band P0 [140.8, 23.1, 17.3, 10.5, 8.6], P1 [160.2, 16.2, 12.7, 9.5, 8.4]; scores 16.90 and 12.70; P1 minus P0 (family clusters) -4.20 [-5.74, -2.20] (declared -4.20 [-5.74, -2.20]). Reproduced to the printed precision: {'validation': True, 'by_band': True, 'scores': True, 'P1_minus_P0': True}. The floor changes none of these medians, scores or interval ends ({'validation': False, 'scores': False, 'by_band': False, 'P1_minus_P0': False}); it changes means (committed identity record: six means of P0 on lidar_v3b; my recomputation of those six, floored and unfloored, agrees, see section 4).

## 4. Comparison with the committed files

Every numeric cell of the committed file was compared with my own number for the same key (a cell that is NaN on both sides is not counted). Tolerance |a-b| <= 1e-9 max(1,|a|,|b|).

| file | compared | agree | disagree | rows only in committed | rows only in mine | largest deviation of agreeing numbers |
|---|---|---|---|---|---|---|
| cells.csv | 1522 | 1522 | 0 | 0 | 0 | 7.8e-14 |
| strata_band.csv | 3064 | 3064 | 0 | 0 | 0 | 1.1e-13 |
| strata_path.csv | 1348 | 1348 | 0 | 0 | 0 | 6.0e-14 |
| strata_nbr.csv | 1348 | 1348 | 0 | 0 | 0 | 2.8e-14 |
| plates.csv | 2697 | 2697 | 0 | 0 | 0 | 6.7e-14 |
| hold_cells.csv | 276 | 276 | 0 | 0 | 0 | 4.3e-14 |
| hold_band.csv | 1380 | 1380 | 0 | 0 | 0 | 1.0e-13 |
| hold_path.csv | 552 | 552 | 0 | 0 | 0 | 4.3e-14 |
| hold_plates.csv | 486 | 486 | 0 | 0 | 0 | 2.5e-14 |
| hold_plates_all_items.csv | 486 | 486 | 0 | 0 | 0 | 8.9e-14 |
| thickness.csv | 556 | 556 | 0 | 0 | 0 | 2.8e-14 |
| hold_thickness.csv | 516 | 516 | 0 | 0 | 0 | 2.8e-14 |
| repeat.csv | 83 | 83 | 0 | 0 | 0 | 0.0e+00 |
| repeat_items.csv | 2562 | 2562 | 0 | 0 | 0 | 5.0e-16 |
| hold_D_items.csv | 26 | 26 | 0 | 0 | 0 | 5.3e-15 |
| core.json | 333 | 333 | 0 | - | - | 3.6e-14 |
| decision.json | 123 | 123 | 0 | - | - | 2.8e-14 |
| hold.json | 175 | 175 | 0 | - | - | 1.5e-14 |
| identity.json floor.numbers_changed (6 means, floored and unfloored) | 12 | 12 | 0 | - | - | 1.4e-14 |
| identity.json headline (12 numbers) | 12 | 12 | 0 | - | - | 2.0e-14 |
| SOURCES.json checks | 25 | 25 | 0 | - | - | 0.0e+00 |
| seeds_cond1_family.csv | 600 | 600 | 0 | 0 | 0 | 2.5e-14 |
| seeds_cond1_scene.csv | 600 | 600 | 0 | 0 | 0 | 3.1e-14 |
| decision.json (seeds_100 block) | 18 | 18 | 0 | - | - | 1.7e-14 |
| **total** | **18800** | **18800** | **0** | | | |

Committed leaves I did not compute (listed in `compare.json`): {'core.json': 2, 'decision.json': 9, 'hold.json': 1, 'SOURCES.json checks': 1} (`B` = 10000, the stage's own flag `identity_all_equal`, the `flat` / `grows` classifications of Q4 which need a threshold the declaration does not give; `dropped_unusable` is computed).

### Disagreements

None at the final state of my code. **History, not smoothed over:** the first full comparison (kept as `compare_first_run.json`) had 2056 disagreements out of 17509; they had two causes, both mine, none a defect of the committed numbers:
1. 442 cells: the committed file has an interval (or a spread interval) for an arm for which my first version computed none (plate-level intervals of CV, BL25, BL50; repeat spreads of CV, BL25, BL50, P4). Omission in my code, fixed by computing them.
2. 1614 cells: intervals of strata and sub-groups (strata by band, gate path, neighbours; plate groups carve / plane; HOLD strata). My first reading drew clusters over the clusters present in the stratum; the committed numbers draw over the clusters of the whole unit (the same draws as the unit's own interval) and take the stratum's median on the resampled rows of the stratum, leaving out replicates in which the stratum is empty. I tested that as a hypothesis on one stratum (C_T2_ip, 10-20 mL: committed scene interval [14.700863, 28.699583], family [18.375368, 28.269688]; reproduced to 8 decimals, 783 of 10 000 family replicates empty) and then changed my code. The declaration ("clusters resampled with replacement with all their rows, the same draws ...") supports this reading but does not force it; see R4 below for how much it matters (no condition of the decision uses a stratum interval). Every point estimate agreed from the first run.

## 5. The decision (my numbers)

* Q1 / G4 (C_T2_ip, n = 381): median APE R0 9.1935, C1 7.5486, C1 minus R0 -1.6449 (limit +1.0): pass.
* Scores (larger of the two sensors' medians on the T2 FIT rows): R0 16.9020 (ip 15.0668, v3b 16.9020), C1 14.1011 (ip 12.1718, v3b 14.1011), C2 12.7036 (ip 12.4889, v3b 12.7036); CV 21.9878, BL25 18.4599, BL50 15.8541. The binding sensor is lidar_v3b for R0, C2 and C1.
* Condition 1: score(C1) minus score(R0) = -2.8009; family-clustered 95 % interval [-4.1019, -1.3108] (K = 45 families, seed 20261204): upper end below 0: True. Scene-clustered [-4.3013, -1.4660] (K = 388 scenes, seed 20261205).
* Other seeds (20270001 to 20270100): the interval excludes 0 at 100 of 100 (family) and 100 of 100 (scene) seeds; family upper ends between -1.3995 and -1.2878.
* Condition 3 (>= 80 mL, n = 253 per sensor): C1 minus R0 ip -1.9854, v3b -2.0965 (limit +1.0): pass.
* Condition 4: |signed median| C1 / R0: ip 7.5367 / 12.9483, v3b 8.8880 / 9.5195: pass; the absolute bound of 5 % (declared next to it, not a condition): |signed median| R0 +12.95 / +9.52, C1 +7.54 / +8.89, C2 +4.05 / +6.86 (ip / v3b): fails for R0 and C1 under both sensors, C2 passes under iphone_v2 only.
* Verdict by 0.6: **C1 carries over to plates**; failing conditions [].
* Planner's expectations (0.7), my numbers: (a) C1 on validation 7.55, signed -2.80: held; (b) score(C1) 14.10, difference -2.80: held; (c) below 10 mL R0 140.8 / 101.7, C1 157.0 / 134.2 (ip / v3b): held; (d) at 80 mL and above C1 is NOT within 1 point of R0 (it is 1.99 and 2.10 points better): the expectation fails, as the committed record says; (e) held; (f) mixed.

### HOLD items (scored after the decision; families not used for the decision)

Scores on the HOLD T2 rows (A_T2_ip 513, A_T2_v3b 512 items; 11 families, 243 plates): R0 18.8497, C2 13.6896, C1 13.8631. Paired intervals, family clusters (K = 11): C1 minus R0 -4.9866 [-7.0067, -1.8728], C2 minus R0 -5.1601 [-7.7442, -2.2228], C1 minus C2 +0.1735 [-1.4682, 2.0734]; scene clusters (K = 243): C1 minus R0 [-7.1296, -2.5871], C2 minus R0 [-7.7090, -3.2645], C1 minus C2 [-1.1079, 1.9618]. All reproduce the committed `hold.json`.

## 6. Readings of the declaration

**R1. Is the score's "larger of the two" taken before or after the bootstrap difference?** Declared and committed: the larger of the two sensors' medians is taken per replicate, then the paired difference of the scores: -2.801 [-4.102, -1.311] (family). Other readings: (a) per-sensor paired differences: ip -2.895 [-4.399, -1.834], v3b -2.801 [-4.104, -1.129]; (b) the sensor fixed at the point-estimate argmax of each arm (v3b for both): -2.801 [-4.104, -1.129]; (c) the larger of the two per-sensor differences per replicate: -2.801 [-3.626, -1.103]. Scene clusters give the same picture (upper ends -1.95 ip, -1.45 v3b). **Verdict unchanged**: the upper end is below 0 under every reading (largest -1.10).

**R2. Are the validation repeats in or out of G4?** The declaration says C_T2_ip: C1 minus R0 = -1.645 (n = 381). With C_R2_ip and C_R3_ip pooled (n = 1124): C1 7.861, R0 9.311, difference -1.450. **Verdict unchanged** (pass, far from the +1.0 limit).

**R3. Which rows are T2 FIT rows?** Declared: A outside the 11 HOLD families plus B (1092 rows per sensor). If the HOLD items of the sealed plates were left in (against 0.2 and the HOLD rule): n = {'T2/ip': 1605, 'T2/v3b': 1604}, scores R0 17.540, C1 13.949, C2 12.852; C1 minus R0 -3.591 [-4.524, -2.224] (family, K = 56). **Verdict unchanged**. (The committed stage excludes them, as the declaration says.)

**R4. Stratum intervals: draws over the stratum's own clusters or over the unit's?** The declaration (SIZE_POLICY 0.7: "clusters resampled with replacement with all their rows, the same draws for every policy") does not say. Committed: the unit's draws, stratum median on the resampled rows of the stratum, empty replicates left out (up to 7.8 % of replicates in the strata I re-ran). Own-cluster reading on the 54 intervals (strata x arms x cluster types) of the C_T2_ip and FIT_T2_ip bands: 60 of 108 ends are identical (a stratum that holds every cluster of the unit gets the same draws under both readings), 43 differ by more than 0.005, largest difference 3.71 points. No condition of the decision uses a stratum interval, so **the verdict is unchanged**; the readings differ most where a stratum holds few clusters (families: 2 to 5).

**R5. The older plates and their HOLD-family item.** SIZE_POLICY 0.4 says HOLD concerns set A only; set D holds one peach (plate s901002). Committed: the D cells have 65 items. With all 66: D_T0_ip: R0 13.617 (65: 13.647), C1 9.156 (9.147); D_T2_ip: R0 11.336 (65: 11.348), C1 9.080 (8.892). Set D enters no condition: **verdict unchanged**.

**R6. Median of an even number of values.** numpy's median (mean of the two middle values) is used everywhere, as in the committed numbers. With the lower middle value instead: score difference -2.820, G4 difference -1.645, condition 3 {'ip': -1.9854097395183405, 'v3b': -2.0965377819588396}, condition 4 |signed| C1 / R0 {'ip': [7.516540941497696, 12.936569317511681], 'v3b': [8.842473540670227, 9.512855301492106]}. **Verdict unchanged.**

**R7. Percentile method of the interval ends.** Linear (numpy default) is used. Upper end of condition 1, family: linear -1.311, lower -1.311, higher -1.310, nearest -1.311; the share of replicates with a non-negative difference is 0.04 % (family) and 0.00 % (scene). **Verdict unchanged.**

**R8. P4 fit objective.** Declared by reference (SIZE_POLICY 0.6): all FIT rows pooled, every capture and sensor: tau = 80, k = 2. Fitted on the T2 FIT rows only: tau = 80, k = 1, validation median APE 7.080. P4 is a read-out; no verdict depends on it.

**R9. Q4 "roughly constant".** No threshold is given. d (mm) in the three bands 10-20 / 20-40 / 40-80: ip/C2: [1.29, 0.73, -0.56] (max/min nan); ip/CV: [2.5, 3.13, 2.6] (max/min 1.25); v3b/C2: [1.46, 1.22, 0.25] (max/min 5.79); v3b/CV: [2.14, 2.24, 2.38] (max/min 1.11). The committed flags (flat for the two CV cases, not for C2) are the same for any ratio threshold between 1.26 and 5.79; for ip/C2 d changes sign. Q4 is a read-out; no verdict depends on it.

**R10. Repeat read-out: which items.** Committed: items present in all three captures of the plates with three captures (366 items, 92 plates). Other sets (median of the largest |log ratio|, R0 / C2 / C1): items_with_2_or_3_captures: n = 377, 0.0813 / 0.0343 / 0.0409; items_with_3_captures_any_plate: n = 366, 0.0817 / 0.0342 / 0.0408. Committed reading, my numbers: R0 0.0817, C2 0.0342, C1 0.0408. No decision condition uses it.

**R11. Condition 3 band edge.** ">= 80 mL" with the edge in the upper band, as declared; items at exactly 80 mL on the T2 FIT rows: 0, so inclusive or exclusive makes no difference.

**R12. Condition 4 is a point comparison; how thin is its margin?** Under lidar_v3b |signed median| is 8.89 (C1) against 9.52 (R0), a margin of 0.63 points; under iphone_v2 7.54 against 12.95. Paired bootstrap of |signed median C1| minus |signed median R0| (same draws as the score): v3b family -0.63 [-2.60, 0.87], condition 4 fails in 15.7 % of family replicates; v3b scene -0.63 [-2.57, 0.72], fails in 15.1 % of scene replicates; ip family fails in 0.0 %, ip scene 0.0 %. The verdict is the point verdict (unchanged); the declaration gives condition 4 no interval, and under lidar_v3b it is the thinnest of the four conditions: both arms over-estimate by about 9 %, so the condition mostly says that C1 is no more biased than R0 there.

**R13. Per-plate totals: over the FIT items of the plate or over all its items?** The declaration says "the scored items of the plate"; with the HOLD rule the FIT cells use the FIT items (committed `plates.csv`, 270 plates, 695 items in A_T2_ip), the HOLD stage also reports all items of the 285 sealed plates. Median plate total APE in A_T2_ip, R0 / C2 / C1: FIT items 17.14 / 11.95 / 12.53; all items 15.12 / 8.81 / 9.35. No condition uses the plate totals: verdict unchanged; the plate-level error that reaches the calories depends on this choice by several points.

## 7. What this check did not do

* The two source CSV files (`ACD_items.csv`, `B_items.csv`) are not on my read list: `rows_slim.csv.gz` was taken as given (its extraction from the sources, the family / HOLD join of the older and train plates and the numeric columns, is unchecked here; the family names of set B and the lower-case names of set D were used as in the slim file, HOLD re-derived from them).
* The 868 table checks of the stage's `identity.json` against `results/sizepolicy/` (published tables) were not reproduced (those tables are not on my read list); the identity numbers quoted in the declaration text (validation, FIT by band, scores, the paired interval) and the 12 headline and 6 floor numbers of the committed identity record were reproduced.
* `TABLES.md`, `ADDENDUM.md`, `addendum_D.json`, `mutants.json` and the text of sections 1 to 4 and 6 of the document were not read. The two 100-seed files (`seeds_cond1_family.csv`, `seeds_cond1_scene.csv`) were reproduced by the `seeds` stage (section 4).
* This is arithmetic over existing rows with ground-truth masks: it does not test the rows themselves (the volume code that produced them), nor real data.

## 8. Bootstrap convention (no bootstrap function was read)

`numpy.random.default_rng(seed)`; one integer matrix `rng.integers(0, K, size=(B, K))` with B = 10 000 and K = the number of clusters of the unit (sorted by name; family seed 20261204, scene seed 20261205); row b of the matrix gives the K clusters drawn in replicate b; every arm, both sensor tables and every statistic of a unit use the same draws; the replicate median is the plain median of the concatenated rows of the drawn clusters (computed from integer multiplicities, exactly numpy's median incl. the mean of the two middle values for an even count); score of a replicate = larger of the two sensors' medians; paired differences formed per replicate; interval = numpy percentile (linear) 2.5 / 97.5 of the replicates; a stratum or sub-group uses the draws of its unit (R4) and leaves out replicates in which it is empty. Convention fixed on the declaration's published P1 minus P0 interval (-4.20 [-5.74, -2.20]) before any C1 number: reproduced as -4.198 [-5.7366, -2.2007]. I did not read the size-policy bootstrap function.
