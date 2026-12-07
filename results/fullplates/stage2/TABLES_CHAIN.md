# Generated tables of docs/FULL_PLATES_CHAIN.md (eval.fullplates_chain; every number of the stage's own sections is in one of these blocks)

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

<!-- block: rule_outcome -->
**What the rule of 0.6 returned (applied mechanically to each arm; it does not rank the arms)**

- C1 does not hold with the chain's masks; failing: condition 1.
  By 0.6 an arm that does not hold here is not named primary for the chain's masks: C1 is not.
- C2 does not hold with the chain's masks; failing: condition 3, condition 5.
  By 0.6 an arm that does not hold here is not named primary for the chain's masks: C2 is not.

Layer arm: stage 3 (docs/FULL_PLATES.md section 10) named no layer arm, so there is no L* to score.
Limit of every report of C1 and C2: the only weighed real foods do not support the blend over the shipped gate.
<!-- end: rule_outcome -->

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

<!-- block: sources -->
| root | chain rows | rows | sha256 (first 16) | published items | items of the arm | plates of the arm |
|---|---|---|---|---|---|---|
| val | results/fullplates/stage2/tv_rows_val.csv | 391 | eaa5ea23efc9cb6b | results/frozen/val/rows_items.csv | 381 | 95 |
| main | results/fullplates/stage2/tv_rows_s1_main.csv | 1320 | 3d31414fc75285f3 | results/confirm/main/rows_items.csv | 1209 | 285 |
| v3b_nom | results/fullplates/stage2/tv_rows_s1_v3b.csv | 1309 | 1e109bffe8c9a508 | results/confirm/v3b_nom/rows_items.csv | 1209 | 285 |

rows_chain.csv.gz: 2799 rows, sha256 aeefc96b74e19825; rows_chain_nonrow.csv.gz: 229 rows, sha256 ef71d3f3386a58a1.
Stage 1's rows_slim.csv.gz: sha256 c8d238b29158f63a.
<!-- end: sources -->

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

<!-- block: hold_rows -->
**HOLD items scored once, after the decision record was committed (families not used for the decision; fourth use of these rows)**

| root | HOLD items | found | plates of the first sealed set (all items) |
|---|---|---|---|
| main | 514 | 513 | 285 |
| v3b_nom | 514 | 512 | 285 |

HOLD families: Asparagus, Biscuits, Brownies, Burrito, Cereal bars+Nutrition bars, Edamame, French_Fry, Green_Bean+Green_beans, Peach, Pork_Chop, Sushi.

no L*: stage 3 named none.
<!-- end: hold_rows -->

<!-- block: hold_cells -->
**HOLD items, families not used for the decision; fourth use of these rows: rows**

| unit | n | found | missed | plates | families |
|---|---|---|---|---|---|
| HOLD_main | 514 | 513 | 1 | 243 | 11 |
| HOLD_v3b_nom | 514 | 512 | 2 | 243 | 11 |

**HOLD items, families not used for the decision; fourth use of these rows: median APE (percent)**

| unit | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| HOLD_main | 514 | 18.5 | 21.3 | 14.1 | 13.9 | 18.6 | 15.5 |
| HOLD_v3b_nom | 514 | 19.8 | 23.9 | 14.8 | 15.3 | 19.9 | 16.6 |

**HOLD items, families not used for the decision; fourth use of these rows: signed median of the found items (percent)**

| unit | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| HOLD_main | 514 | 13.1 | 16.9 | 3.9 | 6.4 | 13.2 | 10.0 |
| HOLD_v3b_nom | 514 | 3.1 | 9.8 | 2.4 | 3.5 | 7.3 | 5.4 |

**HOLD items, families not used for the decision; fourth use of these rows: mean APE (percent)**

| unit | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| HOLD_main | 514 | 32.3 | 34.8 | 28.4 | 28.7 | 31.9 | 30.0 |
| HOLD_v3b_nom | 514 | 33.6 | 37.7 | 29.5 | 30.0 | 34.3 | 31.7 |

**HOLD items, families not used for the decision; fourth use of these rows: p90 of the APE (percent)**

| unit | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| HOLD_main | 514 | 82.9 | 86.6 | 78.6 | 76.7 | 82.8 | 79.5 |
| HOLD_v3b_nom | 514 | 86.7 | 90.4 | 81.2 | 80.2 | 81.3 | 82.4 |

**HOLD items, families not used for the decision; fourth use of these rows: share of items with APE up to 10 percent**

| unit | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| HOLD_main | 514 | 0.317 | 0.278 | 0.381 | 0.407 | 0.319 | 0.377 |
| HOLD_v3b_nom | 514 | 0.300 | 0.233 | 0.383 | 0.354 | 0.265 | 0.327 |

**HOLD items, families not used for the decision; fourth use of these rows: difference of the median APE in points, [95 % interval]**

| unit | n | C1 - R0, family | C1 - R0, scene | C2 - R0, family | C2 - R0, scene | C1 - C2, family | C1 - C2, scene |
|---|---|---|---|---|---|---|---|
| HOLD_main | 514 | -4.6 [-7.1, -0.4] | -4.6 [-6.5, -2.8] | -4.4 [-7.0, -0.1] | -4.4 [-6.6, -2.1] | -0.2 [-2.1, +2.5] | -0.2 [-1.6, +1.0] |
| HOLD_v3b_nom | 514 | -4.5 [-7.4, -2.9] | -4.5 [-7.0, -2.7] | -5.0 [-7.9, -3.7] | -5.0 [-7.4, -2.7] | +0.5 [-1.3, +2.0] | +0.5 [-1.2, +1.6] |
<!-- end: hold_cells -->

<!-- block: hold_score -->
**Score of the HOLD items (the larger of the two root medians), families not used for the decision; fourth use of these rows**

| arm | iphone_v2 | lidar_v3b nominal | score | score, family clusters | score, scene clusters |
|---|---|---|---|---|---|
| R0 | 18.49 | 19.80 | 19.80 | 19.80 [13.54, 31.31] | 19.80 [17.88, 22.48] |
| CV | 21.28 | 23.87 | 23.87 | 23.87 [17.31, 33.71] | 23.87 [21.69, 26.66] |
| C2 | 14.08 | 14.82 | 14.82 | 14.82 [8.96, 27.78] | 14.82 [13.03, 17.13] |
| C1 | 13.87 | 15.29 | 15.29 | 15.29 [9.64, 27.39] | 15.29 [13.01, 17.22] |
| BL25 | 18.65 | 19.86 | 19.86 | 19.86 [14.34, 30.75] | 19.86 [17.40, 22.74] |
| BL50 | 15.47 | 16.64 | 16.64 | 16.64 [11.14, 29.22] | 16.64 [14.88, 19.59] |

| difference of scores | family clusters | scene clusters |
|---|---|---|
| C1 minus R0 | -4.51 [-6.35, -2.15] | -4.51 [-6.88, -2.94] |
| C2 minus R0 | -4.98 [-7.06, -2.25] | -4.98 [-7.14, -2.81] |
| C1 minus C2 | +0.47 [-1.36, +2.48] | +0.47 [-1.23, +1.48] |
| CV minus R0 | +4.07 [+1.64, +6.03] | +4.07 [+2.01, +6.05] |
| BL25 minus R0 | +0.06 [-1.85, +1.79] | +0.06 [-1.81, +1.80] |
| BL50 minus R0 | -3.16 [-4.63, -0.81] | -3.16 [-5.09, -1.36] |
| C1 minus CV | -8.58 [-10.89, -4.49] | -8.58 [-10.95, -6.56] |
<!-- end: hold_score -->

<!-- block: hold_band -->
**HOLD_main, by true-volume band: rows**

| band | n | found | missed | plates | families |
|---|---|---|---|---|---|
| <10 | 231 | 230 | 1 | 132 | 3 |
| 10-20 | 63 | 63 | 0 | 58 | 4 |
| 20-40 | 103 | 103 | 0 | 84 | 3 |
| 40-80 | 58 | 58 | 0 | 41 | 3 |
| >=80 | 59 | 59 | 0 | 56 | 5 |

**HOLD_main, by true-volume band: median APE (percent)**

| band | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| <10 | 231 | 28.8 | 31.0 | 27.8 | 27.4 | 30.2 | 29.1 |
| 10-20 | 63 | 44.1 | 46.4 | 53.8 | 63.3 | 49.5 | 59.5 |
| 20-40 | 103 | 12.8 | 16.5 | 7.0 | 8.3 | 13.1 | 9.7 |
| 40-80 | 58 | 13.6 | 16.0 | 5.4 | 5.8 | 11.3 | 7.7 |
| >=80 | 59 | 5.9 | 5.6 | 10.4 | 7.3 | 4.4 | 4.5 |

**HOLD_main, by true-volume band: signed median of the found items (percent)**

| band | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| <10 | 231 | 22.3 | 26.0 | 19.5 | 20.5 | 25.0 | 22.5 |
| 10-20 | 63 | 40.2 | 44.1 | 45.9 | 38.8 | 42.3 | 38.3 |
| 20-40 | 103 | 8.3 | 14.5 | -2.0 | 3.7 | 10.9 | 8.1 |
| 40-80 | 58 | 12.3 | 15.0 | -1.6 | 2.6 | 10.9 | 6.8 |
| >=80 | 59 | 0.5 | 3.2 | -10.4 | -7.1 | -0.1 | -4.0 |

**HOLD_main, by true-volume band: difference of the median APE in points, [95 % interval]**

| band | n | C1 - R0, family | C1 - R0, scene | C2 - R0, family | C2 - R0, scene | C1 - C2, family | C1 - C2, scene |
|---|---|---|---|---|---|---|---|
| <10 | 231 | -1.4 [-4.1, +5.0] | -1.4 [-5.0, +1.0] | -1.0 [-8.2, +1.3] | -1.0 [-6.1, +1.2] | -0.5 [-1.8, +4.1] | -0.5 [-1.7, +2.8] |
| 10-20 | 63 | +19.3 [-10.9, +19.3] | +19.3 [-11.5, +26.0] | +9.7 [-12.1, +9.7] | +9.7 [-13.6, +23.0] | +9.6 [-0.7, +10.2] | +9.6 [-8.7, +12.4] |
| 20-40 | 103 | -4.5 [-5.8, -0.7] | -4.5 [-8.7, -1.8] | -5.8 [-7.1, -0.2] | -5.8 [-10.1, -2.8] | +1.3 [-1.1, +1.8] | +1.3 [-0.2, +2.6] |
| 40-80 | 58 | -7.8 [-13.3, -7.2] | -7.8 [-10.7, -4.9] | -8.2 [-11.8, -6.3] | -8.2 [-10.9, -4.5] | +0.4 [-1.5, +1.2] | +0.4 [-1.5, +1.7] |
| >=80 | 59 | +1.4 [-0.6, +3.3] | +1.4 [-1.0, +3.2] | +4.4 [+2.7, +6.0] | +4.4 [+1.8, +6.1] | -3.0 [-3.5, -1.0] | -3.0 [-3.9, -1.5] |

**HOLD_v3b_nom, by true-volume band: rows**

| band | n | found | missed | plates | families |
|---|---|---|---|---|---|
| <10 | 231 | 229 | 2 | 132 | 3 |
| 10-20 | 63 | 63 | 0 | 58 | 4 |
| 20-40 | 103 | 103 | 0 | 84 | 3 |
| 40-80 | 58 | 58 | 0 | 41 | 3 |
| >=80 | 59 | 59 | 0 | 56 | 5 |

**HOLD_v3b_nom, by true-volume band: median APE (percent)**

| band | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| <10 | 231 | 31.0 | 33.1 | 24.0 | 26.7 | 30.3 | 29.1 |
| 10-20 | 63 | 72.3 | 95.6 | 92.1 | 100.5 | 105.1 | 109.4 |
| 20-40 | 103 | 13.7 | 21.7 | 7.9 | 10.4 | 16.4 | 11.3 |
| 40-80 | 58 | 12.6 | 16.2 | 6.5 | 8.4 | 13.1 | 11.0 |
| >=80 | 59 | 6.9 | 9.2 | 5.2 | 5.5 | 6.8 | 6.1 |

**HOLD_v3b_nom, by true-volume band: signed median of the found items (percent)**

| band | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| <10 | 231 | -1.5 | -1.0 | 10.5 | 5.5 | 2.1 | 4.6 |
| 10-20 | 63 | 71.3 | 89.1 | 92.1 | 100.5 | 105.1 | 109.4 |
| 20-40 | 103 | 1.4 | 13.1 | 0.3 | 3.4 | 10.2 | 7.2 |
| 40-80 | 58 | -0.7 | 10.0 | -1.8 | 0.3 | 6.0 | 1.8 |
| >=80 | 59 | 2.7 | 6.9 | -2.8 | -0.6 | 4.0 | 1.0 |

**HOLD_v3b_nom, by true-volume band: difference of the median APE in points, [95 % interval]**

| band | n | C1 - R0, family | C1 - R0, scene | C2 - R0, family | C2 - R0, scene | C1 - C2, family | C1 - C2, scene |
|---|---|---|---|---|---|---|---|
| <10 | 231 | -4.2 [-8.5, +0.9] | -4.2 [-8.2, -0.9] | -6.9 [-9.1, -1.9] | -6.9 [-9.9, -1.4] | +2.7 [+0.2, +2.8] | +2.7 [-1.6, +4.2] |
| 10-20 | 63 | +28.2 [-14.0, +28.2] | +28.2 [-17.9, +38.3] | +19.7 [-12.4, +25.1] | +19.7 [-20.6, +36.2] | +8.5 [-9.8, +15.1] | +8.5 [-16.1, +24.0] |
| 20-40 | 103 | -3.3 [-10.2, +0.1] | -3.3 [-6.5, +1.4] | -5.8 [-12.4, -0.9] | -5.8 [-8.3, -0.4] | +2.5 [+0.3, +2.6] | +2.5 [-0.6, +3.6] |
| 40-80 | 58 | -4.2 [-9.9, +6.0] | -4.2 [-7.5, -0.4] | -6.2 [-7.4, +0.0] | -6.2 [-8.9, -1.8] | +1.9 [-2.9, +6.0] | +1.9 [-1.3, +3.4] |
| >=80 | 59 | -1.4 [-9.8, -0.3] | -1.4 [-6.0, +0.7] | -1.7 [-10.8, +0.9] | -1.7 [-6.5, +0.6] | +0.3 [-1.7, +1.1] | +0.3 [-1.0, +1.4] |
<!-- end: hold_band -->

<!-- block: hold_path -->
**HOLD_main, by gate path of the plate: rows**

| path | n | found | missed | plates | families |
|---|---|---|---|---|---|
| carve | 406 | 406 | 0 | 191 | 11 |
| plane | 108 | 107 | 1 | 52 | 10 |

**HOLD_main, by gate path of the plate: median APE (percent)**

| path | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| carve | 406 | 18.4 | 18.4 | 12.9 | 12.5 | 16.8 | 13.5 |
| plane | 108 | 19.3 | 30.5 | 19.3 | 18.5 | 25.2 | 21.4 |

**HOLD_main, by gate path of the plate: signed median of the found items (percent)**

| path | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| carve | 406 | 14.6 | 14.6 | 4.1 | 6.2 | 11.7 | 9.2 |
| plane | 108 | 3.2 | 23.4 | 3.2 | 7.8 | 19.3 | 13.3 |

**HOLD_main, by gate path of the plate: difference of the median APE in points, [95 % interval]**

| path | n | C1 - R0, family | C1 - R0, scene | C2 - R0, family | C2 - R0, scene | C1 - C2, family | C1 - C2, scene |
|---|---|---|---|---|---|---|---|
| carve | 406 | -5.9 [-8.4, -0.8] | -5.9 [-7.8, -3.5] | -5.6 [-8.4, +0.2] | -5.6 [-8.2, -2.9] | -0.3 [-2.1, +2.5] | -0.3 [-1.5, +1.3] |
| plane | 108 | -0.7 [-3.4, +3.8] | -0.7 [-3.6, +4.1] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | -0.7 [-3.4, +3.8] | -0.7 [-3.6, +4.1] |

**HOLD_v3b_nom, by gate path of the plate: rows**

| path | n | found | missed | plates | families |
|---|---|---|---|---|---|
| carve | 372 | 372 | 0 | 179 | 11 |
| plane | 142 | 140 | 2 | 64 | 10 |

**HOLD_v3b_nom, by gate path of the plate: median APE (percent)**

| path | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| carve | 372 | 21.5 | 21.5 | 13.9 | 14.3 | 17.2 | 15.1 |
| plane | 142 | 17.7 | 31.5 | 17.7 | 17.6 | 27.1 | 23.2 |

**HOLD_v3b_nom, by gate path of the plate: signed median of the found items (percent)**

| path | n | R0 | CV | C2 | C1 | BL25 | BL50 |
|---|---|---|---|---|---|---|---|
| carve | 372 | 2.3 | 2.3 | 1.6 | 1.7 | 2.1 | 1.1 |
| plane | 142 | 6.0 | 25.4 | 6.0 | 10.0 | 19.7 | 14.3 |

**HOLD_v3b_nom, by gate path of the plate: difference of the median APE in points, [95 % interval]**

| path | n | C1 - R0, family | C1 - R0, scene | C2 - R0, family | C2 - R0, scene | C1 - C2, family | C1 - C2, scene |
|---|---|---|---|---|---|---|---|
| carve | 372 | -7.2 [-10.2, -4.8] | -7.2 [-9.4, -4.1] | -7.6 [-10.3, -5.3] | -7.6 [-9.9, -4.2] | +0.4 [-1.6, +1.7] | +0.4 [-1.1, +1.7] |
| plane | 142 | -0.1 [-1.5, +4.3] | -0.1 [-2.4, +4.2] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | -0.1 [-1.5, +4.3] | -0.1 [-2.4, +4.2] |
<!-- end: hold_path -->

<!-- block: hold_plates -->
**Per-plate totals of the first sealed set, ALL items of a plate (HOLD items enter): APE of the sum of all kept chain items against the sum of the true volumes of all scored items, median over plates (percent); intervals are scene clusters, [95 % interval]**

| unit | plates | arm | n plates | median total APE | median signed total error | minus R0 | minus C2 |
|---|---|---|---|---|---|---|---|
| main | all | R0 | 285 | 14.1 [12.4, 16.1] | 12.5 |  | +5.1 [+3.2, +6.9] |
| main | all | CV | 285 | 17.3 [15.5, 19.6] | 16.9 |  |  |
| main | all | C2 | 285 | 9.0 [7.6, 10.2] | 3.2 | -5.1 [-6.9, -3.2] |  |
| main | all | C1 | 285 | 9.1 [8.1, 10.4] | 6.9 | -5.0 [-6.5, -3.4] | +0.1 [-0.9, +1.2] |
| main | all | BL25 | 285 | 14.2 [12.3, 16.1] | 13.8 |  |  |
| main | all | BL50 | 285 | 10.9 [9.5, 12.8] | 10.3 |  |  |
| main | carve plates | R0 | 220 | 15.1 [13.1, 17.2] | 14.3 |  | +6.6 [+4.2, +8.9] |
| main | carve plates | CV | 220 | 15.1 [13.1, 17.2] | 14.3 |  |  |
| main | carve plates | C2 | 220 | 8.5 [7.1, 10.2] | 3.6 | -6.6 [-8.9, -4.2] |  |
| main | carve plates | C1 | 220 | 8.5 [7.7, 9.7] | 6.4 | -6.6 [-8.3, -4.8] | +0.0 [-1.1, +1.2] |
| main | carve plates | BL25 | 220 | 12.2 [10.1, 14.6] | 11.0 |  |  |
| main | carve plates | BL50 | 220 | 10.3 [8.2, 11.5] | 8.8 |  |  |
| main | plane plates | R0 | 65 | 10.0 [7.3, 14.3] | 2.9 |  | +0.0 [+0.0, +0.0] |
| main | plane plates | CV | 65 | 27.9 [22.1, 34.2] | 27.9 |  |  |
| main | plane plates | C2 | 65 | 10.0 [7.3, 14.3] | 2.9 | +0.0 [+0.0, +0.0] |  |
| main | plane plates | C1 | 65 | 11.8 [8.1, 16.3] | 8.0 | +1.8 [-2.3, +4.1] | +1.8 [-2.3, +4.1] |
| main | plane plates | BL25 | 65 | 21.8 [16.6, 26.0] | 21.6 |  |  |
| main | plane plates | BL50 | 65 | 14.9 [11.3, 19.7] | 13.9 |  |  |
| v3b_nom | all | R0 | 285 | 14.8 [12.8, 17.6] | 11.9 |  | +3.5 [+1.8, +6.2] |
| v3b_nom | all | CV | 285 | 21.3 [17.7, 23.8] | 19.2 |  |  |
| v3b_nom | all | C2 | 285 | 11.3 [9.6, 13.5] | 8.7 | -3.5 [-6.2, -1.8] |  |
| v3b_nom | all | C1 | 285 | 11.9 [10.1, 14.9] | 9.6 | -2.9 [-5.4, -0.7] | +0.6 [-0.8, +2.7] |
| v3b_nom | all | BL25 | 285 | 17.4 [15.4, 19.4] | 16.2 |  |  |
| v3b_nom | all | BL50 | 285 | 14.5 [13.0, 16.9] | 13.1 |  |  |
| v3b_nom | carve plates | R0 | 205 | 17.0 [13.5, 19.2] | 14.0 |  | +6.0 [+2.6, +8.0] |
| v3b_nom | carve plates | CV | 205 | 17.0 [13.5, 19.2] | 14.0 |  |  |
| v3b_nom | carve plates | C2 | 205 | 10.9 [8.7, 13.5] | 9.1 | -6.0 [-8.0, -2.6] |  |
| v3b_nom | carve plates | C1 | 205 | 10.3 [9.2, 14.1] | 9.1 | -6.7 [-8.0, -3.2] | -0.7 [-1.9, +1.3] |
| v3b_nom | carve plates | BL25 | 205 | 14.1 [12.4, 17.1] | 11.7 |  |  |
| v3b_nom | carve plates | BL50 | 205 | 12.3 [10.3, 14.8] | 10.0 |  |  |
| v3b_nom | plane plates | R0 | 80 | 11.7 [9.1, 16.0] | 7.7 |  | +0.0 [+0.0, +0.0] |
| v3b_nom | plane plates | CV | 80 | 33.0 [26.9, 41.6] | 31.8 |  |  |
| v3b_nom | plane plates | C2 | 80 | 11.7 [9.1, 16.0] | 7.7 | +0.0 [+0.0, +0.0] |  |
| v3b_nom | plane plates | C1 | 80 | 16.6 [11.9, 20.3] | 12.9 | +4.9 [+1.1, +6.5] | +4.9 [+1.1, +6.5] |
| v3b_nom | plane plates | BL25 | 80 | 28.7 [22.5, 33.8] | 24.9 |  |  |
| v3b_nom | plane plates | BL50 | 80 | 21.5 [16.2, 27.4] | 19.2 |  |  |
<!-- end: hold_plates -->

<!-- block: hold_extras -->
**Missed items, extras and the share of the plate's volume in extras, first sealed set, all items of the plates**

| root | arm | plates | scored items | missed items | missed share (percent) | extras | extras per plate | plates with an extra | extras volume share, mean over plates (percent) | extras volume share, pooled (percent) |
|---|---|---|---|---|---|---|---|---|---|---|
| main | R0 | 285 | 1209 | 2 | 0.17 | 113 | 0.40 | 46 | 2.20 | 1.43 |
| main | CV | 285 | 1209 | 2 | 0.17 | 113 | 0.40 | 46 | 2.14 | 1.32 |
| main | C2 | 285 | 1209 | 2 | 0.17 | 113 | 0.40 | 46 | 2.40 | 1.77 |
| main | C1 | 285 | 1209 | 2 | 0.17 | 113 | 0.40 | 46 | 2.39 | 1.67 |
| main | BL25 | 285 | 1209 | 2 | 0.17 | 113 | 0.40 | 46 | 2.24 | 1.44 |
| main | BL50 | 285 | 1209 | 2 | 0.17 | 113 | 0.40 | 46 | 2.31 | 1.54 |
| v3b_nom | R0 | 285 | 1209 | 6 | 0.50 | 106 | 0.37 | 43 | 2.50 | 1.85 |
| v3b_nom | CV | 285 | 1209 | 6 | 0.50 | 106 | 0.37 | 43 | 2.52 | 1.75 |
| v3b_nom | C2 | 285 | 1209 | 6 | 0.50 | 106 | 0.37 | 43 | 2.55 | 2.03 |
| v3b_nom | C1 | 285 | 1209 | 6 | 0.50 | 106 | 0.37 | 43 | 2.60 | 1.99 |
| v3b_nom | BL25 | 285 | 1209 | 6 | 0.50 | 106 | 0.37 | 43 | 2.56 | 1.82 |
| v3b_nom | BL50 | 285 | 1209 | 6 | 0.50 | 106 | 0.37 | 43 | 2.57 | 1.90 |
<!-- end: hold_extras -->

<!-- block: hold_cost_main -->
**Cost of the masks on the HOLD items, main: median APE with the chain's masks and with the true masks on the same found items, and the cost (points; intervals: family clusters, then scene clusters)**

| band | arm | n | chain | true masks | difference of medians | (scene clusters) | median of paired differences | share of pairs with the chain worse |
|---|---|---|---|---|---|---|---|---|
| <10 | R0 | 230 | 28.69 | 31.47 | -2.78 [-4.76, +0.70] | -2.78 [-5.56, +2.38] | -0.87 | 0.42 |
| <10 | CV | 230 | 31.03 | 32.40 | -1.38 [-8.75, -0.25] | -1.38 [-5.48, +1.70] | -1.14 | 0.40 |
| <10 | C2 | 230 | 27.81 | 26.80 | +1.01 [-3.35, +2.26] | +1.01 [-2.53, +2.49] | -0.13 | 0.50 |
| <10 | C1 | 230 | 27.33 | 27.34 | -0.01 [-1.86, +0.99] | -0.01 [-3.26, +2.32] | -0.43 | 0.47 |
| 10-20 | R0 | 63 | 44.06 | 49.25 | -5.19 [-8.16, +6.29] | -5.19 [-13.81, +15.16] | -2.93 | 0.33 |
| 10-20 | CV | 63 | 46.44 | 57.87 | -11.43 [-11.97, +3.25] | -11.43 [-17.48, +1.51] | -3.03 | 0.32 |
| 10-20 | C2 | 63 | 53.77 | 54.97 | -1.20 [-5.04, +4.02] | -1.20 [-14.99, +15.16] | -0.42 | 0.44 |
| 10-20 | C1 | 63 | 63.32 | 65.76 | -2.43 [-8.81, +6.53] | -2.43 [-22.04, +8.13] | -1.00 | 0.37 |
| 20-40 | R0 | 103 | 12.85 | 11.89 | +0.96 [-1.63, +1.78] | +0.96 [-1.18, +3.58] | -0.68 | 0.39 |
| 20-40 | CV | 103 | 16.47 | 19.28 | -2.82 [-4.01, -0.42] | -2.82 [-5.46, +0.08] | -1.56 | 0.29 |
| 20-40 | C2 | 103 | 7.05 | 7.39 | -0.34 [-0.59, +0.95] | -0.34 [-1.44, +1.11] | 0.11 | 0.54 |
| 20-40 | C1 | 103 | 8.34 | 8.16 | +0.18 [-1.46, +2.10] | +0.18 [-1.20, +1.53] | -0.03 | 0.48 |
| 40-80 | R0 | 58 | 13.57 | 13.39 | +0.18 [-1.13, +0.60] | +0.18 [-1.13, +1.88] | -0.47 | 0.31 |
| 40-80 | CV | 58 | 15.96 | 16.57 | -0.61 [-2.86, -0.36] | -0.61 [-2.01, +1.80] | -0.76 | 0.24 |
| 40-80 | C2 | 58 | 5.38 | 6.36 | -0.98 [-2.44, -0.41] | -0.98 [-1.88, +0.59] | 0.32 | 0.59 |
| 40-80 | C1 | 58 | 5.81 | 5.55 | +0.26 [-1.24, +0.50] | +0.26 [-1.12, +1.26] | -0.24 | 0.43 |
| >=80 | R0 | 59 | 5.93 | 5.84 | +0.09 [-1.33, +0.59] | +0.09 [-1.24, +1.19] | 0.05 | 0.53 |
| >=80 | CV | 59 | 5.60 | 5.82 | -0.22 [-1.33, +0.24] | -0.22 [-1.42, +1.19] | -0.18 | 0.44 |
| >=80 | C2 | 59 | 10.36 | 8.89 | +1.47 [+0.59, +2.29] | +1.47 [+0.65, +2.08] | 0.99 | 0.86 |
| >=80 | C1 | 59 | 7.32 | 5.64 | +1.69 [+0.74, +2.73] | +1.69 [+0.78, +2.86] | 1.04 | 0.85 |
| all | R0 | 513 | 18.45 | 17.86 | +0.59 [-3.21, +1.63] | +0.59 [-1.32, +2.08] | -0.79 | 0.40 |
| all | CV | 513 | 21.26 | 22.51 | -1.25 [-3.60, +0.51] | -1.25 [-3.20, +0.14] | -1.18 | 0.35 |
| all | C2 | 513 | 14.05 | 13.69 | +0.36 [-1.52, +1.78] | +0.36 [-0.58, +1.67] | 0.23 | 0.55 |
| all | C1 | 513 | 13.84 | 13.86 | -0.03 [-1.58, +1.28] | -0.03 [-1.74, +1.77] | -0.01 | 0.50 |
<!-- end: hold_cost_main -->

<!-- block: hold_cost_v3b_nom -->
**Cost of the masks on the HOLD items, v3b_nom: median APE with the chain's masks and with the true masks on the same found items, and the cost (points; intervals: family clusters, then scene clusters)**

| band | arm | n | chain | true masks | difference of medians | (scene clusters) | median of paired differences | share of pairs with the chain worse |
|---|---|---|---|---|---|---|---|---|
| <10 | R0 | 228 | 30.58 | 30.33 | +0.25 [-1.97, +2.23] | +0.25 [-3.78, +4.62] | 1.04 | 0.54 |
| <10 | CV | 228 | 32.36 | 32.54 | -0.18 [-3.73, +1.72] | -0.18 [-5.96, +3.50] | 1.23 | 0.53 |
| <10 | C2 | 228 | 23.65 | 23.26 | +0.39 [-2.92, +2.36] | +0.39 [-3.83, +4.09] | 0.15 | 0.51 |
| <10 | C1 | 228 | 26.36 | 26.21 | +0.15 [-2.03, +2.35] | +0.15 [-4.14, +3.00] | 0.00 | 0.49 |
| 10-20 | R0 | 63 | 72.34 | 73.79 | -1.45 [-7.15, +22.43] | -1.45 [-17.11, +30.95] | 2.18 | 0.60 |
| 10-20 | CV | 63 | 95.63 | 89.45 | +6.18 [-7.15, +28.54] | +6.18 [-17.22, +39.49] | 2.87 | 0.65 |
| 10-20 | C2 | 63 | 92.06 | 89.82 | +2.24 [-4.41, +17.12] | +2.24 [-20.17, +34.34] | 1.40 | 0.59 |
| 10-20 | C1 | 63 | 100.55 | 98.86 | +1.69 [-2.87, +15.89] | +1.69 [-13.16, +31.86] | 1.52 | 0.62 |
| 20-40 | R0 | 103 | 13.72 | 13.47 | +0.25 [-6.33, +3.40] | +0.25 [-4.46, +2.92] | -0.34 | 0.48 |
| 20-40 | CV | 103 | 21.69 | 18.84 | +2.86 [-1.76, +3.74] | +2.86 [-1.86, +6.35] | 0.46 | 0.53 |
| 20-40 | C2 | 103 | 7.91 | 8.04 | -0.14 [-0.24, +4.12] | -0.14 [-1.31, +3.13] | 0.33 | 0.53 |
| 20-40 | C1 | 103 | 10.41 | 8.97 | +1.45 [+0.79, +4.69] | +1.45 [-0.86, +3.99] | 1.14 | 0.59 |
| 40-80 | R0 | 58 | 12.62 | 11.03 | +1.60 [-0.19, +3.87] | +1.60 [-2.56, +3.66] | -0.17 | 0.50 |
| 40-80 | CV | 58 | 16.20 | 15.47 | +0.73 [+0.44, +4.41] | +0.73 [-3.78, +3.72] | 1.35 | 0.59 |
| 40-80 | C2 | 58 | 6.45 | 6.24 | +0.21 [-1.38, +3.10] | +0.21 [-2.07, +2.94] | 0.07 | 0.50 |
| 40-80 | C1 | 58 | 8.39 | 6.97 | +1.42 [-3.07, +3.22] | +1.42 [-2.96, +3.43] | 0.49 | 0.57 |
| >=80 | R0 | 59 | 6.86 | 7.58 | -0.72 [-4.05, +2.67] | -0.72 [-3.12, +2.87] | 0.04 | 0.51 |
| >=80 | CV | 59 | 9.16 | 9.25 | -0.09 [-5.00, +2.93] | -0.09 [-3.21, +3.45] | 0.15 | 0.54 |
| >=80 | C2 | 59 | 5.17 | 5.06 | +0.11 [-0.36, +2.94] | +0.11 [-1.21, +1.70] | 0.11 | 0.51 |
| >=80 | C1 | 59 | 5.47 | 4.84 | +0.63 [-0.90, +1.13] | +0.63 [-0.82, +1.86] | 0.63 | 0.61 |
| all | R0 | 511 | 19.56 | 18.85 | +0.71 [-0.64, +2.50] | +0.71 [-1.04, +2.93] | 0.60 | 0.53 |
| all | CV | 511 | 23.69 | 22.75 | +0.94 [-1.20, +2.94] | +0.94 [-1.23, +3.24] | 1.10 | 0.55 |
| all | C2 | 511 | 14.73 | 13.10 | +1.63 [-0.79, +2.34] | +1.63 [-0.02, +3.22] | 0.21 | 0.52 |
| all | C1 | 511 | 14.94 | 13.73 | +1.22 [-1.36, +2.15] | +1.22 [-0.31, +2.79] | 0.56 | 0.55 |
<!-- end: hold_cost_v3b_nom -->
