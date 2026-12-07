# Generated tables of docs/FULL_PLATES.md, sections 8 to 13 (eval.fullplates_layer; every number of those sections is in one of these blocks)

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

<!-- block3: result3 -->
**Result of 7.5: No layer arm: 3 candidates were examined by the selection rule (L3, L4, L5) and none passed; C1 and C2 stand as stage 1 left them.**

Candidates examined, in order: L3, L4, L5. At most 3 are examined.
The HOLD read-out of 7.6 takes L3 (not selected).
<!-- end3: result3 -->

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
