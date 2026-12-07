# Independent re-derivation of full plates, stage 3: the layer (checker report)

Generated 2026-12-06 22:41:08 CST by `pipeline/tools/fullplates_indep3.py` (stages `compute`, `seeds`, `compare`, `report`; the probe is exploratory). All outputs are in `results/fullplates/indep_stage3/`. numpy 2.2.6, pandas 2.3.3, python 3.10.12; compute stage 121.5 s at B = 10000.

## Verdict

**The verdict of the stage is reproduced from the declaration and the rows: No layer arm: 3 candidates were examined (L3, L4, L5) and none passed; C1 and C2 stand as stage 1 left them.** My own code examines L3, L4, L5 in that order, with the same scores, the same failures (success against C2 and guard 2 for all three, guard 4 also for L4) and no pass.

**72261 committed numbers (and flags, names and lists) were compared with my own: 72191 agree to 1e-9 (|a - b| <= 1e-9 max(1, |a|, |b|); the largest deviation of an agreeing number is 8.5e-14, so no number agrees only at a looser tolerance), 70 disagree.** None of the 70 is an arithmetic error: they are two read-outs where the declaration leaves a convention open and the committed table follows the other one (section 10): the quartile bins of `layer3.csv` (21 numbers; a value equal to a cut point goes to the upper bin there, to the lower in my first reading) and `hold3_plates_all_items.csv` (49 numbers; the committed table scores the FIT items of the plate with the numbers fitted on all FIT rows, I used the out-of-fold ones that 8.3 item 3 gives for FIT rows; its caption does not say which). With the other reading of each point all of their numbers agree (the alternative-reading lines of section 10). My first comparison had 120 differences, 50 of them my own reading of the 1 mL floor of P2 (section 10).

The verdict does not change under any single one of the 19 alternative readings I ran (section 11). It rests on two independent mechanisms, and flips only if both are given up together (V20): the success interval against C2 (upper end positive for all three examined candidates, at 100 of 100 other seeds) and guard 2 (validation plates against C1, limit 1.0, candidates +1.86, +2.14, +2.54).

## 0. What was read, in which order

* Read before any number existed: `docs/FULL_PLATES.md` lines 1 to 80 (section 0), 1596 to 1805 (6A, 7 with 7.9 and 7.10, 8) and 2617 to 2678 (section 12, including its generated block of file names and hashes); `docs/SIZE_POLICY.md` lines 1 to 96 (sections 0.1 to 0.11: more than the 0.4 to 0.8 I was given); `pipeline/tools/fullplates_indep.py` and `results/fullplates/indep_stage1/report.md` (the stage-1 check). **A slip in the read window:** lines 1795 to 1805 belong to section 9 and showed the first lines of the real-cell transfer block (a median d of the carve of 0.38 mm; kiwi 2.51 and sweet potato 0.90 mm in the first scan). Those are plain arithmetic of the four rows of `real_cells3.csv` (d = 10 (V - Vt) / A), nothing was chosen from them, and I re-derived them from the rows.
* Not read, not imported: `pipeline/eval/fullplates_layer.py`, its tests, `pipeline/tools/fullplates_layer_mutants.py`, `STATUS_stage3.md`, `eval.size_policy`, `eval.size_policy_study`, `eval.fullplates_blend`. The tool installs an import hook that refuses these names and a self-check (run at the start and end of every stage, recorded in `compute_meta.json` and `compare.json`) that fails if one of them is in `sys.modules` or imported in the tool's own source: both passed. Only numpy and pandas are used.
* Inputs of `compute` and `seeds`: `rows_slim3.csv.gz` (sha256 first 16 `d8749bb7095b7bdc`) and `real_cells3.csv` (`11fa8b1202af2072`). The 11 HOLD family names are those of SIZE_POLICY 0.4 (typed into the tool; the file's `hold` flag disagrees with my own derivation on 0 rows).
* **Order kept:** my `compute` outputs (core, folds, fits, out-of-fold volumes, strata with intervals, plates, thickness, layer, real, HOLD, expectations, variants, partners) and the 100-seed stage were written to disk first (22:12 to 22:22 CST); the first committed result file of stage 3 was opened at about 22:23, in the compare step. After the first comparison I changed my code where the committed numbers pointed at it (the floor of P2, section 10) and added alternative outputs for two read-outs (the quartile edge of `layer3.csv`, all-rows numbers in the all-items plate table); the alternative readings V19 and V20 were added after I had seen the variant results but before the compare step ended. Everything was then re-run from the rows (final runs 22:37 to 22:39) and the first comparison is kept unchanged as `compare_first_run.json`.

## 1. Rows, roles, folds

6468 rows; roles by my own derivation: FIT 3673, HOLD 1539, VAL 1124, OLD 130, OLDHOLD 2. FIT = set A outside the 11 HOLD families plus set B = 3673 rows, 45 family units, 388 scenes; T2 FIT rows per sensor model {'T2/ip': 1092, 'T2/v3b': 1092}. The scene map is taken from all 6468 rows. Folds: 45 (one per FIT family), training rows 2938 to 3645, test rows 8 to 270 (the test sizes sum to 3673). Control: if only the family were left out, the training size would differ in 45 of 45 folds, so the scene rule bites everywhere.

## 2. Fitted numbers (grid fit, ties to the earlier grid point)

| candidate | numbers | all-rows fit | median APE of the all-rows fit | values over the 45 folds (value x folds) |
|---|---|---|---|---|
| L1 | 1 | t = 2.0 | 14.1307 | t: 2.0 x44, 2.5 x1 |
| L2 | 1 | k = 0.4 | 13.2800 | k: 0.4 x45 |
| L6 | 1 | t = 1.5 | 17.2721 | t: 1.0 x1, 1.5 x44 |
| L7 | 1 | k = 0.3 | 14.5128 | k: 0.3 x45 |
| L3 | 2 | t = 1.0, g = 0.05 | 11.0995 | t: 1.0 x26, 1.5 x19; g: 0.05 x45 |
| L4 | 2 | t = 4.0, w = 0.75 | 11.0688 | t: 2.5 x6, 3.5 x9, 4.0 x30; w: 0.75 x45 |
| L8 | 2 | t = 2.0, w = 0.75 | 11.8533 | t: 1.5 x13, 2.0 x32; w: 0.75 x45 |
| L5 | 4 | t = 1.0, tp = 1.0, g = 0.0, w = 0.75 | 10.9776 | t: 1.0 x33, 2.0 x12; tp: 1.0 x32, 2.0 x13; g: 0.0 x32, 0.1 x13; w: 0.75 x45 |
| P2 | 1 | b = -0.12913004396863526 | 13.0469 | - |

No fold has two grid points within 1e-9 of its minimum for any candidate (folds with a tie: 0); the closest runner-up of any fold lies 0.00030 points above the minimum (L5). P4 on all FIT rows: tau 80, k 2 (the identity gate's 80 and 2); P2's b = -0.12913004396863526, the value printed in section 8.2.

## 3. Scores out of fold (T2 FIT rows)

| arm | iphone_v2 | lidar_v3b | score | binding | signed med. ip | signed med. v3b | score, family 95 % |
|---|---|---|---|---|---|---|---|
| R0 | 15.0668 | 16.9020 | 16.9020 | v3b | 12.95 | 9.52 | [13.14, 21.34] |
| C2 | 12.4889 | 12.7036 | 12.7036 | v3b | 4.05 | 6.86 | [9.84, 17.03] |
| C1 | 12.1718 | 14.1011 | 14.1011 | v3b | 7.54 | 8.89 | [10.19, 19.33] |
| P2 | 13.0003 | 15.3640 | 15.3640 | v3b | -0.63 | -3.53 | [12.93, 17.82] |
| L1 | 12.6965 | 17.5492 | 17.5492 | v3b | 4.48 | 1.51 | [13.99, 22.93] |
| L2 | 12.0469 | 15.3601 | 15.3601 | v3b | -0.34 | -4.97 | [11.52, 20.81] |
| L3 | 12.4355 | 12.3972 | 12.4355 | ip | -0.34 | 3.14 | [10.55, 16.45] |
| L4 | 11.7130 | 12.6557 | 12.6557 | v3b | 1.09 | 2.35 | [10.06, 16.90] |
| L5 | 11.9275 | 12.4518 | 12.4518 | v3b | -0.24 | 1.44 | [10.36, 15.95] |
| L6 | 16.0676 | 19.9336 | 19.9336 | v3b | 7.29 | 4.87 | [16.54, 25.47] |
| L7 | 12.8807 | 15.9867 | 15.9867 | v3b | 5.28 | 0.27 | [12.42, 20.27] |
| L8 | 12.1965 | 13.3275 | 13.3275 | v3b | 4.19 | 4.87 | [10.35, 17.86] |

## 4. Selection, success, guards

Best candidate score 12.4355 (L3); the rule once on all eight candidates (window 0.5, fewest numbers, list order L1, L2, L6, L7, L3, L4, L8, L5) returns L3 from the window ['L3', 'L4', 'L5'] (L3 and L4 both have two numbers; the list order puts L3 first).

| step | examined | window | score | minus C2 | family 95 % | minus P2 | family 95 % | success | guards (g1 diffs ip, v3b; g2 diff vs C1; limits 1.0) |
|---|---|---|---|---|---|---|---|---|---|
| 1 | L3 | L3, L4, L5 | 12.4355 | -0.2681 | [-1.505, 1.080] | -2.9285 | [-4.084, -0.393] | NO | g1 ok (-0.03, -1.83); g2 NO (1.859); g3 ok; g4 ok |
| 2 | L4 | L4, L5 | 12.6557 | -0.0479 | [-1.587, 1.221] | -2.7083 | [-4.209, -0.630] | NO | g1 ok (-0.53, -1.43); g2 NO (2.145); g3 ok; g4 NO |
| 3 | L5 | L5 | 12.4518 | -0.2518 | [-1.892, 1.170] | -2.9122 | [-4.062, -1.073] | NO | g1 ok (0.07, -1.07); g2 NO (2.541); g3 ok; g4 ok |

Scene-clustered upper ends against C2: L3 0.509, L4 0.970, L5 0.738. Share of family replicates with score(L3) - score(C2) >= 0: 0.443. Guard 4 for L4 fails in the cell lidar_v3b, 10 to 20 mL (L4 19.48 against C2 19.09). Guard 3 (point comparison) passes for all three; the share of family replicates in which it would fail: L3 ip 0.275 / v3b 0.033, L4 ip 0.174 / v3b 0.052, L5 ip 0.254 / v3b 0.068.

**Final sentence (mine): No layer arm: 3 candidates were examined (L3, L4, L5) and none passed; C1 and C2 stand as stage 1 left them.**

All eight candidates against success and the guards, whatever the selection examines (the cap of three does not matter: none passes):

| candidate | score | minus C2 | upper end vs C2 (family) | upper end vs P2 (family) | success | g1 | g2 (diff vs C1) | g3 | g4 |
|---|---|---|---|---|---|---|---|---|---|
| L1 | 17.549 | 4.846 | 7.532 | 5.655 | no | no | no (2.03) | no | no |
| L2 | 15.360 | 2.656 | 6.681 | 3.549 | no | ok | ok (0.90) | ok | no |
| L6 | 19.934 | 7.230 | 9.653 | 8.092 | no | no | no (5.77) | no | no |
| L7 | 15.987 | 3.283 | 5.161 | 2.957 | no | ok | no (2.21) | no | no |
| L3 | 12.436 | -0.268 | 1.080 | -0.393 | no | ok | no (1.86) | ok | ok |
| L4 | 12.656 | -0.048 | 1.221 | -0.630 | no | ok | no (2.14) | ok | no |
| L8 | 13.328 | 0.624 | 1.822 | 0.479 | no | ok | no (2.02) | no | no |
| L5 | 12.452 | -0.252 | 1.170 | -1.073 | no | ok | no (2.54) | ok | ok |

## 5. Bands, validation, per-plate totals

| arm | <10 mL ip | <10 mL v3b | 10-20 mL ip | 10-20 mL v3b | validation median APE (C_T2_ip, all-rows numbers) | validation signed | FIT score with the all-rows numbers (in sample) |
|---|---|---|---|---|---|---|---|
| R0 | 140.80 | 101.69 | 23.08 | 24.88 | 9.1935 | 2.40 | 16.902 |
| C2 | 160.20 | 143.18 | 16.16 | 19.09 | 9.4162 | -6.74 | 12.704 |
| C1 | 157.00 | 134.21 | 19.38 | 21.06 | 7.5486 | -2.80 | 14.101 |
| P2 | 114.68 | 78.65 | 13.66 | 18.37 | 12.6783 | -10.01 | 15.094 |
| L1 | 64.28 | 76.36 | 16.08 | 25.21 | 9.5772 | -3.54 | 17.490 |
| L2 | 48.17 | 60.94 | 16.93 | 26.19 | 8.4521 | -5.81 | 15.360 |
| L3 | 116.12 | 101.45 | 14.38 | 17.91 | 9.4071 | -7.94 | 11.805 |
| L4 | 113.87 | 87.88 | 15.16 | 19.48 | 9.6936 | -8.25 | 11.865 |
| L5 | 105.93 | 87.29 | 14.02 | 17.46 | 10.0898 | -8.09 | 11.639 |
| L6 | 120.81 | 90.67 | 20.59 | 29.81 | 13.3221 | -3.05 | 19.725 |
| L7 | 99.11 | 76.14 | 16.69 | 23.62 | 9.7579 | -3.44 | 15.987 |
| L8 | 143.83 | 123.18 | 15.83 | 19.30 | 9.5671 | -6.57 | 12.992 |

Band sizes (T2 FIT, per sensor): below 10 mL 88 items, 10 to 20 mL 325.

Median per-plate total-volume APE (all plates of the unit; FIT cells over the FIT items of a plate, out of fold):

| arm | FIT T2 iphone_v2 | FIT T2 lidar_v3b | validation C_T2_ip |
|---|---|---|---|
| R0 | 13.10 | 12.04 | 6.50 |
| C2 | 9.68 | 9.20 | 6.91 |
| C1 | 9.41 | 10.37 | 4.71 |
| P2 | 10.26 | 11.98 | 10.16 |
| L1 | 10.71 | 14.35 | 7.06 |
| L2 | 8.93 | 10.02 | 5.78 |
| L3 | 9.72 | 8.96 | 7.97 |
| L4 | 9.28 | 8.81 | 8.67 |
| L5 | 9.31 | 9.08 | 8.90 |
| L6 | 12.66 | 17.12 | 10.12 |
| L7 | 9.73 | 11.76 | 6.58 |
| L8 | 9.75 | 9.58 | 6.76 |

## 6. The four real cells

| scan | item | truth mL | d carve mm | d plane mm | L1 removes % | APE R0 | C2 | C1 | P2 | L1 | L2 | L3 | L4 | L5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 20261017_212836 | kiwi | 90.5 | 2.51 | 1.46 | 7.30 | 9.17 | 5.34 | 6.29 | 4.05 | 1.87 | 5.82 | 6.77 | 2.54 | 2.63 |
| 20261017_212836 | sweet potato | 252.0 | 0.90 | -0.65 | 5.31 | 2.38 | 1.72 | 0.71 | 10.02 | 2.93 | 0.06 | 0.40 | 3.40 | 3.37 |
| 20261017_213105 | kiwi | 90.5 | -0.14 | -3.13 | 7.25 | 0.50 | 11.33 | 8.74 | 12.55 | 7.75 | 7.01 | 10.70 | 12.26 | 12.37 |
| 20261017_213105 | sweet potato | 252.0 | -0.48 | -4.55 | 5.37 | 1.29 | 12.20 | 9.59 | 13.25 | 6.66 | 6.11 | 10.62 | 12.15 | 12.28 |

Median d of the carve over the four cells 0.3789 mm (plane closing -1.8866 mm); simulated median d at 80 mL and above, iphone_v2: carve 2.1282 mm, plane -1.5931 mm; lidar_v3b: carve 2.1994 mm. Ratio 0.178 against the 0.5 of reading 8: the simulated layer is NOT seen on the real cells ("may belong to the simulator"). Median APE over the four cells: R0 1.84, C2 8.33, C1 7.51, P2 11.29, L1 4.80, L2 5.96, L3 8.70, L4 7.77, L5 7.82.

## 7. HOLD read-out (third use of the HOLD rows; I chose nothing after reading it)

HOLD T2 items: {'T2/ip': 513, 'T2/v3b': 512} (families 11, scenes 243). Best-scoring candidate by out-of-fold score: L3 (labelled not selected).

| arm | iphone_v2 | lidar_v3b | score |
|---|---|---|---|
| L3 | 12.100 | 12.671 | 12.671 |
| R0 | 17.862 | 18.850 | 18.850 |
| C2 | 13.690 | 13.130 | 13.690 |
| C1 | 13.863 | 13.745 | 13.863 |
| P2 | 14.577 | 19.429 | 19.429 |

| score difference | point | family (K = 11) 95 % | scene (K = 243) 95 % |
|---|---|---|---|
| L3-R0 | -6.179 | [-9.951, -3.147] | [-8.989, -4.039] |
| L3-C2 | -1.019 | [-4.901, 1.623] | [-2.812, 0.577] |
| L3-C1 | -1.192 | [-5.369, 0.980] | [-3.937, 0.423] |
| L3-P2 | -6.758 | [-8.749, -3.028] | [-9.076, -4.238] |
| C1-R0 | -4.987 | [-7.007, -1.873] | [-7.130, -2.587] |
| C2-R0 | -5.160 | [-7.744, -2.223] | [-7.709, -3.264] |

## 8. Expectations of 7.8 and 7.9 (mechanical readings of 8.3)

| id | my verdict | numbers |
|---|---|---|
| a | holds | t of L1 over folds 2.0 to 2.5 |
| b | fails | score(L1) 17.55, C2 12.70 |
| c | holds | L1 below 10 mL: T2/ip 64.3, T2/v3b 76.4 |
| d | fails | score(L2) 15.36 against L1 17.55 |
| e1 | fails | lowest candidate L3 |
| e2 | holds | margin 0.016 (L5 second) |
| e3 | fails | rule returns L3 |
| f1 | fails | real 0.38 mm, simulated 2.13 mm |
| f2 | holds | median signed error of L1 on the real cells -4.80 % |
| g | condition not met | S / A below 20 mL against above: T2/ip 0.77 vs 1.50, T2/v3b 0.83 vs 1.42 |

## 9. The 100 other seeds (20270001 to 20270100, B = 10000, all 100 run)

| clusters | pair | seeds (of 100) with upper end below 0 | range of the upper end |
|---|---|---|---|
| family | L3 - C2 | 0 | [1.048, 1.124] |
| family | L3 - P2 | 100 | [-0.493, -0.307] |
| family | L4 - C2 | 0 | [1.160, 1.250] |
| family | L4 - P2 | 100 | [-0.703, -0.599] |
| family | L5 - C2 | 0 | [1.095, 1.186] |
| family | L5 - P2 | 100 | [-1.119, -1.008] |
| scene | L3 - C2 | 0 | [0.485, 0.529] |
| scene | L3 - P2 | 100 | [-1.426, -1.320] |
| scene | L4 - C2 | 0 | [0.979, 1.039] |
| scene | L4 - P2 | 100 | [-1.348, -1.268] |
| scene | L5 - C2 | 0 | [0.728, 0.796] |
| scene | L5 - P2 | 100 | [-1.595, -1.517] |

## 10. Comparison with the committed files

| committed file (what was compared) | compared | agree | disagree | agree: exactly equal | agree: |diff| in (0, 1e-13] | agree: |diff| in (1e-13, 1e-9] | largest |diff| of an agreeing number |
|---|---|---|---|---|---|---|---|
| core3.json: score block (medians, scores, intervals, paired differences) | 444 | 444 | 0 | 80 | 364 | 0 | 2.1e-14 |
| core3.json: guards of all eight candidates (g1 to g4 with their numbers) | 360 | 360 | 0 | 214 | 146 | 0 | 2.8e-14 |
| core3.json: success_family and success_scene (all eight candidates, C2 and P2) | 144 | 144 | 0 | 55 | 89 | 0 | 1.5e-14 |
| core3.json: guard-3 replicate shares (family and scene, per sensor and either) | 96 | 96 | 0 | 96 | 0 | 0 | 0.0e+00 |
| core3.json: misc (first selected, row counts, seeds, deployed numbers) | 30 | 30 | 0 | 30 | 0 | 0 | 0.0e+00 |
| fit3.json: fitted numbers per fold and on all FIT rows (eight candidates and P2) | 2346 | 2346 | 0 | 2001 | 345 | 0 | 1.2e-14 |
| decision3.json: chain, success and guard flags and numbers, seeds_100, expectations, facts | 336 | 336 | 0 | 183 | 153 | 0 | 4.3e-14 |
| hold3.json: HOLD read-out (L3, R0, C2, C1, P2: scores, intervals, paired differences, deployed numbers) | 160 | 160 | 0 | 39 | 121 | 0 | 1.3e-14 |
| real3.json: four real cells (d of carve and plane closing, every arm, medians, deployed numbers) | 187 | 187 | 0 | 96 | 91 | 0 | 1.2e-14 |
| strata3.csv (units x bands, gate path, neighbours x 12 arms) | 8040 | 8040 | 0 | 4918 | 3122 | 0 | 8.5e-14 |
| plates3.csv (per-plate totals) | 1260 | 1260 | 0 | 1260 | 0 | 0 | 0.0e+00 |
| thickness3.csv (d by sensor, band, dish flag, arm) | 1668 | 1668 | 0 | 1258 | 410 | 0 | 2.8e-14 |
| layer3.csv (d against s, height, S / A, dish flag, neighbours) | 266 | 245 | 21 | 245 | 0 | 0 | 0.0e+00 |
| seeds3_family.csv (100 seeds x 6 pairs) | 2400 | 2400 | 0 | 676 | 1724 | 0 | 1.9e-14 |
| seeds3_scene.csv (100 seeds x 6 pairs) | 2400 | 2400 | 0 | 668 | 1732 | 0 | 2.0e-14 |
| seeds3.json (per pair: n seeds, upper end below 0, extremes) | 63 | 63 | 0 | 28 | 35 | 0 | 1.5e-14 |
| oof3.csv.gz (out-of-fold volume of every FIT row, 12 arms) | 47749 | 47749 | 0 | 47749 | 0 | 0 | 0.0e+00 |
| identity.json (counts, P2 and P4 numbers on all FIT rows, the 75 score columns, per-fold P2 and P4 numbers, ro | 411 | 411 | 0 | 269 | 142 | 0 | 1.1e-14 |
| readout3.json (S / A medians below 20 mL and above, unit sizes) | 15 | 15 | 0 | 15 | 0 | 0 | 0.0e+00 |
| hold3_cells.csv | 330 | 330 | 0 | 132 | 198 | 0 | 1.8e-14 |
| hold3_band.csv | 1650 | 1650 | 0 | 611 | 1039 | 0 | 4.3e-14 |
| hold3_path.csv | 660 | 660 | 0 | 298 | 362 | 0 | 1.8e-14 |
| hold3_plates.csv | 225 | 225 | 0 | 225 | 0 | 0 | 0.0e+00 |
| hold3_plates_all_items.csv | 225 | 176 | 49 | 163 | 13 | 0 | 1.1e-14 |
| hold3_thickness.csv | 774 | 774 | 0 | 592 | 182 | 0 | 1.4e-14 |
| hold3_D_items.csv | 22 | 22 | 0 | 16 | 6 | 0 | 5.3e-15 |
| **total** | **72261** | **72191** | **70** | **61917** | **10274** | **0** |  |

Rows present only in my tables (not compared): units and cells the committed `strata3.csv` does not list (the 12 cells and the HOLD units, with intervals), my extra intervals and comparators. Committed leaves not compared: sha256 and code hashes, git heads, timings, `fit_rows_sha256`, `oof_sha256`, `inputs_sha256`, the stage's own flags `all_equal`, the text of captions.

### Disagreements and their causes

**Final state: 70 differences, in two files, both differences of reading, not of arithmetic:**

* `layer3.csv (d against s, height, S / A, dish flag, neighbours)`: 21 of 266 (columns {'q_min': 2, 'q_max': 2, 'n_items': 4, 'n_plates': 4, 'd_q25_mm': 2, 'd_median_mm': 3, 'd_q75_mm': 4}); e.g. ['ip', 's (mm)', 'Q4'] q_min: committed 12.23819435023625, mine 12.306358720979912; ['v3b', 's (mm)', 'Q3'] q_min: committed 7.663464182760753, mine 7.707741022344068; ['ip', 's (mm)', 'Q3'] q_max: committed 12.212579509113041, mine 12.23819435023625
* `hold3_plates_all_items.csv`: 49 of 225 (columns {'median_ape': 17, 'median_signed': 14, 'mean_ape': 18}); e.g. ['A_T0_ip', 'all', 'L3'] median_ape: committed 8.656903425929974, mine 8.86069775535171; ['A_T0_ip', 'all', 'P2'] median_ape: committed 9.711391933657964, mine 10.01450530269896; ['A_T0_ip', 'carve plates', 'L3'] median_ape: committed 8.522942764385643, mine 8.765680835916623
* alternative reading, same committed file: ALT layer3.csv with the quartiles of s taken over the per-plate values: compared 266, agree 223, disagree 43
* alternative reading, same committed file: ALT layer3.csv with a value equal to a quartile cut point put in the upper bin: compared 266, agree 266, disagree 0
* alternative reading, same committed file: ALT hold3_plates_all_items.csv with the all-rows numbers for every item (FIT items not out of fold): compared 225, agree 225, disagree 0

Causes:

1. `layer3.csv`, 21 numbers (the quartile bins of s, both sensor models, columns `q_min`, `q_max`, `n_items`, `n_plates` and the d quartiles of the two bins next to a cut point). The declaration (7.10 item 4, reading 9) says "quartile bins of the T2 FIT rows"
   and does not say where a value equal to a cut point goes. s is one value per plate, so many rows sit on a cut point. My first reading put such a value in the lower bin (bin = 1 + number of cut points the value is strictly above);
   the committed table puts it in the upper bin, as an edge value of the volume bands does. With "upper" all 266 numbers agree (row `ALT layer3.csv ... upper bin`). I also tested quartiles over the 388 per-plate values of s: that does not reproduce the file
   (row `ALT layer3.csv ... per-plate values`). Read-out only; no decision uses it.
2. `hold3_plates_all_items.csv`, 49 numbers (columns of L3 and P2, which carry fitted numbers; R0, C2, C1 agree). The committed table scores EVERY item of the sealed plates, the FIT items too, with the numbers fitted on all FIT rows;
   I used the out-of-fold output for the FIT items, which is how 8.3 item 3 reads for FIT rows. With the all-rows numbers for every item all 225 numbers agree. The caption in TABLES3.md ("all items of the plate (the usable items outside the HOLD families and the HOLD items)") does not say which
   numbers the usable items carry. No decision uses it; but the per-plate totals of the FIT cells (`plates3.csv`) are out of fold while this table is in sample for the same items, and the caption should say so.

**History (first comparison, `compare_first_run.json`): 120 differences of 72261.** 50 of them were in files with P2 (`decision3.json` 1, `strata3.csv` 10, `plates3.csv` 2, `oof3.csv.gz` 1, `hold3_cells.csv` 7, `hold3_band.csv` 8, `hold3_path.csv` 13, `hold3_plates.csv` 8), all from one cause in MY code:
I had read P2 as V = F(Vs) exp(b) (the table of SIZE_POLICY 0.5) without the final 1 mL floor, while SIZE_POLICY 0.2 says "every policy output is floored at 1 mL ... the floor is part of every policy", and 7.10 item 6 requires the stage's P2 to equal the size-policy study's own function element by element.
1 of the 3673 FIT rows (`A_T2_v3b`, scene s990048, a tortilla chip with a stock volume of 0.62 mL) and 19 of the 1539 HOLD rows have a stock volume below 1/exp(b) = 1.138 mL, so F(Vs) exp(b) = 0.89 mL against the floored 1.0 mL; committed `oof3.csv.gz` has 1.0 for that FIT row, mine 0.8915. The declaration is unambiguous on this (the two sentences above), so I switched my main reading to F(F(Vs) exp(b)); the old reading is variant V08.
No P2 median, score or interval of the decision changed at any time: only means, p90 and a few medians of strata (`FIT_T2_v3b`, below 10 mL: median APE 79.30 mine before, 78.65 committed) and the HOLD means. The 21 and 49 above were there from the first comparison on and are still counted as differences.

## 11. Alternative readings of the declaration, with numbers

Where the declaration (7.3 to 7.5, 7.9, 7.10) can honestly be read in more than one way, and the rows that test it: ties in the grid fit (V01 to V03; no fold has a tie, so nothing can change); which rows the fit rows of a fold pool (V05: only the family is left out; V06: T2 rows only; the scene map from the FIT rows instead of all rows is identical by construction, because no scene id occurs in two sets); the 0.2 floor of the layer against a blend (V18: floor on the blended output; V09: (1 + g) before the layer; V07: every output floored at 1 mL); the window inclusive or exclusive (V10) and re-formed or not (V11); the cap of three examined (V17); success on scene clusters (V12), as a point difference (V13), one-sided (V14), and under other readings of the replicate score (table below); guard 2 on all validation captures (V15) or against C2 (V19); guard 3 as a point comparison (replicate shares in section 4: it would fail in 27 %, 17 %, 25 % of the family replicates under iphone_v2 for L3, L4, L5, so a replicate reading only makes it harder, never easier); whether the score takes T2 rows only (V16); the median of an even count (V04); P2 with or without its final floor (V08); both V13 and V19 together (V20).

Each row is a full re-run of the chain (fit, score, selection, success with 10 000 draws, guards) under one reading; `examined` is the list the selection rule produces; `verdict` is the outcome of 7.5.

| variant | reading | examined | scores of L3, L4, L5 | smallest upper end vs C2 (family) among the first three | smallest guard-2 difference among the first three (limit 1.0) | verdict | folds whose fitted numbers change | same final sentence |
|---|---|---|---|---|---|---|---|---|
| V00 declared | the reading used throughout | L3, L4, L5 | L3 12.436, L4 12.656, L5 12.452 | 1.080 | 1.859 | no layer arm | - | - |
| V01_tie_sequential | ties: walk the grid and replace the best only if better by more than 1e-9 (a chain of near-ties could drift) | L3, L4, L5 | L3 12.436, L4 12.656, L5 12.452 | 1.080 | 1.859 | no layer arm | none | yes |
| V02_tie_strict | ties: no tolerance, the first exact minimum | L3, L4, L5 | L3 12.436, L4 12.656, L5 12.452 | 1.080 | 1.859 | no layer arm | none | yes |
| V03_grid_order_reversed | grid order: the first listed parameter varies fastest (ties then go to the other end) | L3, L4, L5 | L3 12.436, L4 12.656, L5 12.452 | 1.080 | 1.859 | no layer arm | none | yes |
| V04_median_lower_middle | median = lower middle value everywhere (fits, scores, guards, bootstrap) | L3, L4, L5 | L3 12.430, L4 12.637, L5 12.464 | 1.079 | 1.859 | no layer arm | L8 1, L5 1 | yes |
| V05_fold_family_only | fit rows of a fold exclude only the left-out family (its scenes stay) | L4, L5, L3 | L3 12.542, L4 12.387, L5 11.983 | 0.677 | 1.859 | no layer arm | L1 1, L6 1, L3 13, L4 11, L8 8, L5 22 | no (names L4, L5, L3) |
| V06_fit_pool_T2_only | fit rows are the T2 FIT rows only (both sensor models), not every capture | L3, L4, L5 | L3 12.636, L4 12.209, L5 12.484 | 0.782 | 1.976 | no layer arm | L1 1, L6 38, L3 23, L4 40, L8 8, L5 26 | yes |
| V07_floor_all_outputs | every candidate output floored at 1 mL (SIZE_POLICY 0.2 reading), not only inside the blends | L3, L4, L5 | L3 12.436, L4 12.656, L5 12.452 | 1.080 | 1.859 | no layer arm | none | yes |
| V08_P2_no_outer_floor | P2 output NOT floored at 1 mL after the bias (V = F(Vs) exp(b) as in the table of SIZE_POLICY 0.5; my first reading) | L3, L4, L5 | L3 12.436, L4 12.656, L5 12.452 | 1.080 | 1.859 | no layer arm | none | yes |
| V09_g_before_layer | L3 and L5: the factor (1 + g) multiplies Vp before the layer is removed (floor 0.2 on the scaled volume) | L4, L5, L3 | L3 12.703, L4 12.656, L5 12.180 | 1.138 | 1.717 | no layer arm | L3 18, L5 14 | no (names L4, L5, L3) |
| V10_window_exclusive | window of 0.5 points exclusive | L3, L4, L5 | L3 12.436, L4 12.656, L5 12.452 | 1.080 | 1.859 | no layer arm | none | yes |
| V11_window_not_reformed | window formed once from the best score; later picks from the remaining members of it | L3, L4, L5 | L3 12.436, L4 12.656, L5 12.452 | 1.080 | 1.859 | no layer arm | none | yes |
| V12_success_scene_clusters | success read on the scene-clustered interval | L3, L4, L5 | L3 12.436, L4 12.656, L5 12.452 | 1.080 | 1.859 | no layer arm | none | yes |
| V13_success_point_only | success = point difference below 0 (no interval) | L3, L4, L5 | L3 12.436, L4 12.656, L5 12.452 | 1.080 | 1.859 | no layer arm | none | yes |
| V14_success_one_sided_95 | success = 95th percentile of the replicate differences below 0 (two-sided 90 % interval) | L3, L4, L5 | L3 12.436, L4 12.656, L5 12.452 | 1.080 | 1.859 | no layer arm | none | yes |
| V15_guard2_all_validation_captures | guard 2 on the three validation captures (C_T2_ip, C_R2_ip, C_R3_ip), not C_T2_ip alone | L3, L4, L5 | L3 12.436, L4 12.656, L5 12.452 | 1.080 | 1.954 | no layer arm | none | yes |
| V19_guard2_against_C2 | guard 2 compares with C2 on the validation plates instead of C1 | L3, L4, L5 | L3 12.436, L4 12.656, L5 12.452 | 1.080 | -0.009 | no layer arm | none | yes |
| V20_joint_point_success_and_guard2_vs_C2 | BOTH of V13 and V19 together: success = point difference below 0, guard 2 against C2 (two readings that each contradict the words of 7.5; shown to locate what the verdict rests on) | L3 | L3 12.436, L4 12.656, L5 12.452 | 1.080 | -0.009 | L3 passes | none | no |
| V16_score_T0_and_T2 | score, success and guards 1, 3, 4 on the T0 and T2 FIT rows together (per sensor model) | L4, L5, L3 | L3 12.212, L4 11.507, L5 11.662 | 0.821 | 1.859 | no layer arm | none | no (names L4, L5, L3) |
| V17_examine_all_eight | no cap of three examined candidates (the cap of 7.5 lifted) | L3, L4, L5 ... (8) | L3 12.436, L4 12.656, L5 12.452 | 1.080 | 1.859 | no layer arm | none | no (names L3, L4, L5, L8, L2, L7, L1, L6) |
| V18_floor_on_blend | L4, L5, L8: the 0.2 floor is taken on the blended output (0.2 x the blend of the unreduced volumes), not inside the layer of each term | L3, L4, L5 | L3 12.436, L4 12.656, L5 12.452 | 1.080 | 1.859 | no layer arm | none | yes |

**The success condition under other readings of 'the score of a replicate'** (stage-1 R1): interval of the difference to C2, family clusters; the declared reading is the first column.

| candidate | declared (score difference) | iphone_v2 only | lidar_v3b only | larger of the two differences per replicate | sensor fixed at each arm's binding sensor |
|---|---|---|---|---|---|
| L3 | [-1.505, 1.080] | -0.053 [-0.986, 1.153] | -0.306 [-1.665, 0.910] | [-0.924, 1.221] | [-2.558, 2.196] (ip/v3b) |
| L4 | [-1.587, 1.221] | -0.776 [-1.899, 0.227] | -0.048 [-1.542, 1.443] | [-1.320, 1.443] | [-1.542, 1.443] (v3b/v3b) |
| L5 | [-1.892, 1.170] | -0.561 [-1.721, 0.708] | -0.252 [-1.917, 1.461] | [-1.542, 1.461] | [-1.917, 1.461] (v3b/v3b) |

The upper end is positive in every column for every examined candidate: success against C2 fails under every reading of the replicate score, and for the scene-clustered interval (L3 0.509, L4 0.970, L5 0.738).

What the verdict rests on, in one line each: **(1)** success against C2 needs an upper end below 0; the point differences are -0.27, -0.05, -0.25 points and the intervals are about 2.6 to 3.1 points wide (V13 shows that a point-only reading would pass it); **(2)** guard 2 compares with C1 on the validation plates, where C1 (7.55) is 1.87 points better than C2 (9.42), so a plane-based candidate that matches C2 there fails by about 0.9 beyond the limit (V19 shows that against C2 it would pass). Dropping either alone leaves the other; **V20 drops both and L3 then passes**; that reading contradicts the words of 7.5 twice.

Points with no effect at all on any number of the chain: ties (no fold has one, V01 to V03), exclusive window and window not re-formed (V10, V11: the same three are examined in the same order), 1 mL floor on every output (V07), the 0.2 floor on the blended output instead of inside each term (V18: one upper end moves from 1.221 to 1.186), the P2 floor (V08), scene clusters for success (V12), one-sided 95 % (V14), guard 2 on all three validation captures (V15). Points that change the fitted numbers and the order of examination but not the verdict: the fit pool (V05 fold excludes the family only; V06 T2 rows only), the factor (1 + g) before the layer (V09), the score on T0 and T2 together (V16), the lower middle value as the median (V04: two folds change, scores move by at most 0.02).

## 12. What I did not re-derive

* The two source files (`ACD_items.csv`, `B_items.csv`) and the extraction of `rows_slim3.csv.gz` from them (`dual_sigma_mm`, `dual_interface_cm2` and the stage-1 columns were taken as given; their join by cell, plate and item is unchecked); the stored real runs and `SOURCES.json`.
* The identity gate against the size-policy study's own tables and functions (the study's `lofo_outputs`, `scores.csv`, `lofo_folds.csv`): I re-derived P2, P4 and P0 (fits, folds, all 3 x 25 score columns, per-fold numbers) from the rows and compared them with what `identity.json` records for both sides, but I did not read the study's files or code, so 'equal to the study' is only checked as far as the committed record shows it. The hashes (`fit_rows_sha256`, `oof_sha256`, `inputs_sha256`, code hashes, git heads) were not reproduced (the hashing recipes are in the module I did not read).
* `TABLES3.md` and the generated blocks of `docs/FULL_PLATES.md` (sections 9 to 11 and 13): the numbers in them are renderings of the files compared above; I did not compare the text. `TABLES3.md` was only skimmed in the compare step (its first 2.5 kB, and a grep for the captions of the all-items table and of the quartile bins); sections 9 to 11 and 13 of the document were not read (except the ten lines of section 9 named in section 0).
* `mutants.json`, the unit tests and the module itself; whether the code that wrote the files is the code whose hash they name.
* Real data and the simulator: everything here is arithmetic over simulated rows with ground-truth masks and four real cells.

## 13. Fragile or odd points

* **The selection among L3, L4, L5 is decided by bookkeeping, not by evidence.** The three scores lie within 0.220 points of each other, the intervals of any of them against C2 are about 2.6 points wide, and L3 beats L4 only by the list order at equal count of numbers. Under V05, V09, V16 the order of examination changes (L4, L5, L3).
* **Success against C2 is not a near miss:** 0.44 of the family replicates have score(L3) >= score(C2); the upper end is positive at 100 of 100 other seeds (family 1.048 to 1.124, scene 0.485 to 0.529).
* **Guard 2 is almost structural for plane-based candidates:** it compares with C1, which beats C2 on the validation plates by 1.87 points while C2 beats C1 on the FIT rows by 1.40; the validation plates hold no item below 10 mL, where a layer matters. L3 equals C2 on the validation plates (9.407 against 9.416). Whether C1 is the intended yardstick for a candidate built on plane closing is a question for the planner; the verdict does not depend on this alone (success also fails).
* **Edges of the grids:** the all-rows fit of L4 sits at the largest t of its grid (4.0; 30 of 45 folds), L5 at the smallest t, tp and g and the largest w, L7 at the largest k (0.3), L8 and L4 at w = 0.75. An exploratory probe on wider grids (FIT rows only, `probe_grid_edges.json`; not part of the check) does not improve the out-of-fold score: L3 12.436, L4 13.022, L8 13.042, L5 12.646 (declared grids: L3 12.436, L4 12.656, L8 13.328, L5 12.452), so the declared grids do not limit the outcome.
* **The fit pool mixes T0 and T2 captures and both sensor models** (declared, 7.4). L1 and L2, which are the carve-based candidates, pay for it: L1's T2 lidar_v3b median is 17.55 against 12.70 under iphone_v2 (a single t cannot serve both). With a T2-only pool (V06) the order changes (L4 best, 12.21) but not the verdict.
* **P2's floor is not in the table of SIZE_POLICY 0.5 nor in 7.3**; it is in SIZE_POLICY 0.2 and enforced by the identity gate. A reader of 7.3 alone gets the other P2 (my first reading, V08), which differs on a handful of rows and in no median of the decision.
* **`hold3_plates_all_items.csv` is in sample for the FIT items** (all-rows numbers) while the FIT-cell tables are out of fold; the caption does not say so (cause 2 above).
* **The real cells do not show the layer** (median d of the carve 0.38 mm against 2.13 mm simulated; ratio 0.18 against the 0.5 of reading 8), which the stage states in its first sentence; this check agrees. Of the arms, L1 is the one nearest the real truth (median APE 4.80 against R0's 1.84 and C1's 7.51), not a reason for it.

## 14. Files

`pipeline/tools/fullplates_indep3.py` (the tool); in `results/fullplates/indep_stage3/`: `core.json`, `folds.csv`, `fit_folds.csv`, `oof.csv.gz`, `strata_mine.csv.gz`, `plates_mine.csv`, `thickness_mine.csv`, `layer_mine.csv` (+ `_edge_upper`, `_plate_quartiles`, `_extra`), `real.json`, `real_mine.csv`, `hold.json`, `hold_plates_allitems_mine.csv`, `hold_plates_allitems_allrows_mine.csv`, `expectations.json`, `partners.json`, `variants.json`, `seeds_family.csv`, `seeds_scene.csv`, `seeds_summary.json`, `probe_grid_edges.json`, `compute_meta.json`, `compare.json`, `compare_first_run.json`, `report.md`, `report.json`.

Reproduce: `python pipeline/tools/fullplates_indep3.py compute` (about 2 minutes, run it as one background job), `... seeds` (about 4 minutes), `... probe`, `... compare`, `... report`.
