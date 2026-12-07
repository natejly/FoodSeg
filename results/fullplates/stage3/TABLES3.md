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
