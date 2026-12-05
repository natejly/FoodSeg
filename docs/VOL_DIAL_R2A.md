# Volume dial-in, round 2a: constants, blends and size rules on the 46 DEV scenes (result)

This file is section 4 of `docs/VOL_DIAL.md` kept in its own file (the heading `## 4` of that document is a one-line pointer here; the pattern of `docs/VOL_DIAL_F7.md` for round 2b). What was declared where: the families, the selection rule and the guards G1 to G4 in sections 0.6 and 0.7 of `docs/VOL_DIAL.md`; what round 2a evaluates in its amendment A4 (with the worker's readings 1 to 9 under it); the margin factor 0.25 in its amendment A6. This document chooses nothing: the freeze for the one TEST scoring is amendment A7 of `docs/VOL_DIAL.md`.

Status: 2026-12-05. Written by the round-2a write-up worker from the committed results of round 2a (`results/voldial/round2a/`, results commit `ad512479`); no cell was run for this document. Every number comes from a file that is named next to it and was checked against that file by `pipeline/tools/voldial_r2a_numcheck.py` (result: `results/voldial/round2a/numcheck_doc.json`). Plates only, simulated scans only, DEV categories only (`results/voldial/easy_split_v2.tsv`): no TEST category and no scene of the new sealed set (s996000 to s997999) is run, read or scored; the five DEV scenes that MAIN/mf3d re-drew are not used (the 46 scenes of round 1).

## 0. How to read this document

Sources: `tables/families_best.csv`, `docs/VOL_DIAL.md`

* **Populations.** "All items" = the 46 scored DEV items in 21 categories; "20 mL and above" = the 37 of them in 18 categories (`tables/families_best.csv`, columns `n_items`, `n_cats`). Every number below names its population.
* **Scans, sensors, masks.** Simulated scans; captures T0 (24 frames), T2 (32 frames) and T6 (64 frames); sensors `iphone_v2` (ip) and `lidar_v3b` (v3b); rung B (the shipped poses and depth); ground-truth masks (GT) unless the text says SAM masks (the chain's own masks, part (c) only) (`docs/VOL_DIAL.md` section 0.1 and section 0.2).
* **Score and the 5 % target.** The absolute percentage error (APE) of an item volume against its true volume; the median over the items of each sensor; the **score** is the larger of the two sensors' medians. The target of `docs/VOL_DIAL.md` section 0.1 is a median of 5 % or less, with the signed median within +-2 % under both sensors (G1). Intervals are 95 % bootstrap intervals clustered by category (B = 10 000, the same draws for every configuration).
* **Leave-one-category-out (LOCO) and in-sample.** A fitted constant is judged leave-one-category-out: the rule of section 0.7 (a tolerance band around the best score, then the fewest changed constants) is applied to the other categories and its winner is scored on the held-out category; the held-out predictions of all folds are pooled (21 folds for all items, 18 for 20 mL and above). "LOCO" always means that number; "in-sample" is the score of the best setting on the same items that chose it (optimistic). A fixed configuration without a fitted constant (the shipped gate, plain plane closing, the forced carve) has one score, the same in both senses. A family whose in-sample best is such a fixed configuration can still have another LOCO score, because single folds pick another setting (the columns `folds`, `folds_stock` and `folds_top` of `tables/families_best.csv`).
* **Paired differences.** A paired difference is the score of the configuration minus the score of the reference on the same items and the same bootstrap draws, so a negative value means a lower error; `*` marks an interval that excludes 0. "Better" or "worse" is written only for such an interval; otherwise the text says that the interval includes 0 and speaks of a lower or higher point estimate. Knob sets of one family are compared with each other only by their scores (no paired interval between knob sets was computed).
* **Names.** `stock|stock` = the shipped gate; `carve|stock` = the forced carve; `plane|stock` = plain plane closing; `blend|wW` = the log-space blend of plane closing (weight W) and the forced carve of the same scan; `plane|ukK` = plane closing with the underside correction scaled by K (family F9); `P3|tauN` and `P5|hN` = the size rules P3 and P5 with threshold N; `stock|hsH_ssS_mkM_vfV` = the shipped gate with hidden-volume scale H, shell scale S, carve margin factor M and vote fraction V (only non-stock values are written); `T0plane+T6gate|wW` = the two-scan blend of plane closing at T0 with the shipped gate at T6 (weight W on the plane closing of the T0 scan, so weight 1 is that plane closing alone and weight 0 is the later scan alone). `const` = the number of changed constants (A4 readings item 6).
* **How the numbers were checked.** Each paragraph, list item and table names its source file; `pipeline/tools/voldial_r2a_numcheck.py` checks every decimal number of this file against the named file within rounding, every interval `x [lo, hi]` as the point estimate and the interval columns of one row, every table row as one row of its file, and a list of counts (`results/voldial/round2a/numcheck_claims.json`). Tables are copied from the CSV columns named under them.

## 1. The answer in short (for the planner; nothing is chosen)

1. **No configuration reaches the 5 % target.** GT masks, rung B, both sensors, score = the larger of the two sensors' medians. In-sample, none of the 3600 configuration rows of `tables/grids.csv` (every setting of every grid, all captures, both populations) has a score of 5 or below; the lowest in-sample scores are 6.8 [5.4, 15.6] for all items and 5.6 [3.8, 10.0] for 20 mL and above, both two-scan blends of plane closing at T0 with the shipped gate at T6 (section 3.1). Under leave-one-category-out (`tables/ranked_all.csv`) the lowest LOCO scores are 7.3 [5.2, 11.6] for all items (the two-scan blend plane at T0 + shipped gate at T6, weight 0.5) and 5.9 [3.1, 11.2] for 20 mL and above (plain plane closing at T0); the interval of the last includes 5, its point estimate does not reach it. Among the single-capture rows for all items the lowest LOCO score at T0 is 7.7 [4.1, 12.1] and at T2 7.7 [6.0, 12.0], both plain plane closing.
2. **Plain plane closing against the shipped gate** (all items, GT masks, LOCO, `tables/ranked_all.csv`): at T0 7.7 [4.1, 12.1] against 16.1 [10.9, 22.7], paired difference -8.4 [-12.1, -3.5] * (plane closing better); at T2 7.7 [6.0, 12.0] against 13.2 [8.9, 21.7], -5.5 [-12.0, -0.7] * (better); at T6 9.5 [7.9, 14.1] against 10.7 [7.9, 16.9], -1.2 [-6.8, +5.1] (the interval includes 0). For 20 mL and above: T0 -7.0 [-12.8, -3.6] * (better), T2 -4.4 [-7.1, +0.9] and T6 -1.0 [-6.4, +6.3] (the intervals include 0). With the chain's SAM masks (all items) the same differences are -10.3 [-14.3, -3.2] * at T0, -6.1 [-16.7, -1.7] * at T2 and -6.5 [-14.1, +4.2] at T6 (`tables/ranked_all.csv`, columns `sam_d_gate`, `sam_d_gate_lo`, `sam_d_gate_hi`).
3. **No configuration is below plain plane closing outside the noise.** In neither ranked list (all items; 20 mL and above) does a paired interval to plain plane closing lie below 0 (`tables/ranked_all.csv`). The configurations with a lower point estimate than plane closing, all with an interval that includes 0, are in section 3.4. The configurations whose interval lies above 0 (worse than plane closing; GT masks, LOCO): for all items F3 x F4, P3, P5, the forced carve and the shipped gate at T0, and F5, F5 x F3 x F4, the forced carve and the shipped gate at T2; for 20 mL and above F3 x F4, P3, P5, the forced carve and the shipped gate at T0, and F5 at T2.
4. **Constants at the edge of their grid** (section 3.4; `tables/ranked_all.csv`, column `edges_best`; GT masks; the in-sample best setting of each family, the folds' own choices are in the column `edges_folds`): the best F3 x F4 setting at every capture, P3 at T0 (tau 80 = highest), P5 at T2 and T6 (h 20 = highest), F5 at T2 (vote fraction 0.10 = highest) and at T6 (the stock set, margin factor 1 = highest), F5 x F3 x F4 at T2 (vote fraction 0.10, hidden scale 1.5 and shell scale 2, all highest) and at T6 (margin factor 1 and shell scale 0), and the two-scan weights 0 and 1; never F9's k. For a constant at an edge the optimum may lie beyond the grid; the one look beyond is the descriptive wider F3 x F4 grid (`tables/extended_f34.csv`, section 3.5): for all items at T0 it moves the in-sample optimum of the shipped gate to hidden scale 2.5 and shell scale 0.25, in-sample score 8.5 against 11.8 on the A4 grid (`tables/families_best.csv`), still above plain plane closing (in-sample 7.7; point estimates, no interval is tabulated for the wider grid, and 8.5 is the best of 289 in-sample grid points).
5. **Guards** (section 4; `tables/ranked_all.csv`, `tables/g3.csv`, `tables/families_best.csv`). On the LOCO predictions only four T6 rows pass both G1 and G2 for all items (the shipped gate, F5 whose in-sample best is the stock set, P3 with tau 15, P5 with h 20; all four pass G3) and only the shipped gate and P3 with tau 15 for 20 mL and above. Plain plane closing fails G2 at all three captures and G3. **G3 on the four real cells:** plane closing and every blend of the table fail it, by 10.9 points (plane closing), 8.3 (blend, weight 0.75) and 5.6 (blend, weight 0.5) over the shipped gate, while the two real scans point in opposite directions: in scan A plane closing is closer than the shipped gate, in scan B the gate (which carves all four cells) is closer. The truth of the real cells is the weighed mass over a handbook density, not a measured volume.
6. **Part (b), F5** (section 5; `tables/f5_effect.csv`, `tables/families_best.csv`, `tables/zero_carve_rows.csv`). All items, GT masks, T2 and T6: at the stock vote fraction the v3b median is higher for a lower margin factor (T2: 13.2, 15.0, 17.4, 19.8 for the factors 1, 0.75, 0.5, 0.25; T6: 10.7, 13.7, 17.0, 20.7; point estimates, no paired interval between knob sets, the score intervals overlap) while the ip median is 9.4, 9.7, 9.5 and 14.9 at T2 and 7.0, 7.0, 7.7 and 8.4 at T6. The best F5 setting of each family (rule of section 0.7, LOCO) is not below the shipped gate with an interval that excludes 0; at T2 the best F5 setting is worse than plain plane closing (+4.0 [+0.6, +10.0] *), at T6 the best F5 setting is the stock set itself. Seven cells have a carve that removed the whole item (volume 0, an APE of 100 %), all at T6 on v3b; six of them belong to F5 sets and enter their scores, the seventh to the combined verification set (section 5.3).
7. **Part (c), SAM masks** (section 6; `tables/sam_shortlist.csv`, `tables/ranked_all.csv`). Plane closing scores 7.9 [3.8, 13.4] at T0, 8.4 [7.1, 14.3] at T2 and 13.5 [8.7, 18.3] at T6 with SAM masks (all items); nothing reaches 5 % with SAM masks; every short-listed carve-based setting at T6 (all items and 20 mL and above) has a paired interval to the shipped gate (with SAM masks) that includes 0 (for 20 mL and above the upper end is exactly 0.0 for the three guarded candidates), and to plane closing as well.
8. **The whole procedure of section 0.7** over every configuration (`tables/union_loco.csv`, section 4.4; GT masks, rung B): with G1 and G2 as admissibility it falls back to the shipped gate in 20 of 21 folds at T0 (16.1 [10.7, 22.7], all items) and in all 21 at T2; without the guards its LOCO score is 8.5 [5.1, 14.8] at T0, 9.9 [6.4, 12.5] at T2 and 11.5 [9.3, 16.1] at T6 (all items), none below plain plane closing outside the noise.

## 2. What ran and the checks

Sources: `tables/identity.json`

* **Part (a), offline, from the round-1 rows** (A4 (a): estimators, F9, log blends, two-scan blends, F3 x F4, P3 and P5; GT and SAM masks): `tables_a_offline/round2a_offline_report.md`. An independent derivation of the offline volumes from the shipped code covered 24564 of the analysis's 27048 values and every value it covered agrees, the largest absolute difference being 5.7e-14 mL (`tables_a_offline/crosscheck_independent.json`; 4 values of the F9 plane group are NaN in the independent derivation and were not compared). The final analysis reproduces the 84 part-(a) rows of `tables/families_best.csv` exactly (`tables/part_a_consistency.json`: 84 rows matched, largest difference 0.0).
* **Part (b), new runs** (GT masks, rung B, 46 DEV scenes x T2 and T6 x both sensors, code `948a9980`): family F5 = margin factor {1, 0.75, 0.5, 0.25 (A6)} x vote fraction {0, 0.05 = stock, 0.10}, 11 non-stock knob sets (`docs/VOL_DIAL.md` A4 (b) and A6). Batch r2a has 1856 rows (8 non-stock F5 sets x 184 rows = 1472, and the 16-scene verification sample under the stock set and five F3 x F4 / combined sets, 6 x 64 rows = 384; `tables/identity.json`, `inputs/summary.json`), batch r2a_mk25 (the three sets of A6) 552 rows, each with 0 error cells and 0 missing cells; the budget closes to 9.4e-14 mL and 8.5e-14 mL (`rows/r2a_report.json`, `rows/r2a_mk25_report.json`). The four real cells were run under the stock set and the 11 F5 sets (48 run files in `rows/r2a_real/` = 12 knob sets x 2 scans x 2 modes; `tables/meta.json` lists 12 knob sets found). The offline hidden x shell grid (hidden scale {0, 0.25, 0.5, 0.75, 1, 1.5} x shell scale {0, 0.5, 1, 1.5, 2}) is applied on top of every F5 set from that set's own stored carve terms.
* **Part (c), SAM masks** (46 DEV scenes, all items, T0 / T2 / T6, SAM masks): the offline configurations are scored on the 276 SAM-mask rows of round 1; the short-listed settings that need an F5 knob set got SAM-mask cells (batch r2a_sam: 467 items of which 368 matched to a ground-truth item and are scored, 0 error cells, 0 missing cells, budget closure 6.9e-14 mL; `rows/r2a_sam_report.json`).
* **Identity and consistency checks** (`tables/identity.json`): the stock cells of the verification sample equal the round-1 rows (64 rows, every column differs by 0.0, no gate choice changed); the 11 F5 sets leave plane closing untouched (2024 rows, differences 0.0, no gate choice changed); the offline formula at hidden = shell = 1 reproduces every F5 set's own stored forced-carve and gate volumes (22 set-capture pairs, largest difference 1.7e-13 mL) and the round-1 rows at stock (GT and SAM, three captures, 5.7e-14 mL); the offline hidden x shell volumes equal the harness re-runs on the 16-scene sample for five knob sets (largest difference 1.1e-13 mL); the offline F9 volumes equal the wrapper re-runs at k = 0.5, 0.75 and 2 (largest difference 8.5e-14 mL); the stock real runs equal `results/corrfit_real/real_cells.csv` (5.1e-13 mL). At T2 (32 frames) vote fraction 0 and the stock 0.05 give the same minimum number of votes (2; `docs/VOL_DIAL.md` A3 item 3), and the cells agree exactly (92 rows per margin factor, differences 0.0), so at T2 F5 has only two distinct vote levels (2 and 4 votes).
* **Not run:** the hidden x shell values of the three A6 sets have no harness re-run (A6, reading); the offline formula was checked against harness runs of five other knob sets.

## 3. The ranked lists

### 3.1 The lowest in-sample score of any configuration

Source: `tables/grids.csv`. All items (46 items) and 20 mL and above (37 items), GT masks, rung B, T0, T2, T6 and the three two-scan pairs; one row per capture and population: the configuration with the lowest in-sample score (the larger of the two sensors' medians) among all rows of that capture and population (all families and grids, 3600 rows in all); the interval is the category bootstrap interval of that score. No row has a score of 5 or below.

| population | capture | configuration | family grid | in-sample score [95 %] | ip / v3b | signed ip / v3b |
|---|---|---|---|---|---|---|
| all items | T0 | blend\|w0.75 | blend plane + carve | 7.0 [4.9, 14.8] | 7.0 / 6.0 | +3.6 / +2.3 |
| all items | T2 | plane\|uk0.75 | F9 underside k | 7.2 [5.2, 10.9] | 7.2 / 5.8 | +3.2 / +1.8 |
| all items | T6 | stock\|hs0.25_ss0 | F3 x F4 (offline) | 8.1 [6.4, 13.9] | 7.7 / 8.1 | -2.9 / -3.4 |
| all items | T0plane+T6carve | T0plane+T6carve\|w1 | two-scan blend | 7.7 [4.1, 12.1] | 7.7 / 5.8 | +0.7 / -0.1 |
| all items | T0plane+T6gate | T0plane+T6gate\|w0.5 | two-scan blend | 6.8 [5.4, 15.6] | 6.3 / 6.8 | +0.8 / +0.5 |
| all items | T0plane+T2plane | T0plane+T2plane\|w1 | two-scan blend | 7.7 [4.1, 12.1] | 7.7 / 5.8 | +0.7 / -0.1 |
| 20 mL and above | T0 | blend\|w0.75 | blend plane + carve | 5.9 [4.4, 10.6] | 5.9 / 4.9 | +4.3 / +4.2 |
| 20 mL and above | T2 | plane\|uk0.75 | F9 underside k | 6.4 [4.0, 10.1] | 6.4 / 5.5 | +2.5 / +1.9 |
| 20 mL and above | T6 | stock\|hs0.5_ss0 | F3 x F4 (offline) | 7.0 [5.9, 13.9] | 6.8 / 7.0 | -2.6 / -2.9 |
| 20 mL and above | T0plane+T6carve | T0plane+T6carve\|w1 | two-scan blend | 5.9 [3.1, 11.2] | 5.9 / 4.7 | +0.7 / +0.5 |
| 20 mL and above | T0plane+T6gate | T0plane+T6gate\|w0.75 | two-scan blend | 5.6 [3.8, 10.0] | 5.6 / 4.5 | +2.1 / -0.2 |
| 20 mL and above | T0plane+T2plane | T0plane+T2plane\|w1 | two-scan blend | 5.9 [3.1, 11.2] | 5.9 / 4.7 | +0.7 / +0.5 |

### 3.2 All items: the best setting of every family and the references, by LOCO score

Source: `tables/ranked_all.csv` (rendered with the same grouping as `results/voldial/round2a/round2a_report.md`: rows that are the same configuration with the same numbers are one row that names all its families). All items (46 items, 21 categories), GT masks, rung B, T0 / T2 / T6 and the two-scan pairs. `LOCO` columns: the pooled held-out predictions of the rule of section 0.7 inside the family (a reference has no fitted constant); `vs plane closing` and `vs shipped gate`: paired LOCO differences at the same capture (two-scan rows: `first` = against plain plane closing of the T0 scan, `later` = against plain plane closing of the later capture, and the shipped gate of the later capture); `G1 / G2` on the LOCO predictions; `G3` on the four real cells (blank: not computed; the two-scan rows cannot be computed on one scan); `in-sample score`: the best setting's score on the items that chose it.

| rank | capture | configuration (family) | const | LOCO score [95 %] | LOCO ip / v3b | LOCO signed ip / v3b | vs plane closing | vs shipped gate | G1 / G2 | G3 | in-sample score [95 %] | grid edge of the in-sample best setting |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | T0plane+T6gate | T0plane+T6gate\|w0.5 (two-scan blend) | 2 | 7.3 [5.2, 11.6] | 7.3 / 6.6 | +0.1 / -0.2 | first: -0.4 [-3.0, +4.5] / later: -2.2 [-7.2, +2.0] | -3.4 [-8.1, +0.8] | yes / no |  | 6.8 [5.4, 15.6] |  |
| 2 | T0 | plane\|stock (F2 estimator, reference (plane)) | 1 | 7.7 [4.1, 12.1] | 7.7 / 5.8 | +0.7 / -0.1 | +0.0 [+0.0, +0.0] | -8.4 [-12.1, -3.5] * | yes / no | no | 7.7 [4.1, 12.1] |  |
| 4 | T0plane+T6carve | T0plane+T6carve\|w1 (two-scan blend) | 1 | 7.7 [4.1, 12.1] | 7.7 / 5.8 | +0.7 / -0.1 | first: +0.0 [+0.0, +0.0] / later: -1.8 [-8.2, +3.4] | -3.0 [-10.1, +2.8] | yes / no |  | 7.7 [4.1, 12.1] | w=1 (highest) |
| 5 | T2 | plane\|stock (F2 estimator, blend plane + carve, reference (plane)) | 1 | 7.7 [6.0, 12.0] | 7.7 / 6.8 | -0.6 / -3.0 | +0.0 [+0.0, +0.0] | -5.5 [-12.0, -0.7] * | no / no | no | 7.7 [6.0, 12.0] |  |
| 8 | T0 | plane\|stock (F9 underside k) | 1 | 7.9 [4.7, 12.1] | 7.9 / 6.0 | +1.4 / +0.4 | +0.3 [+0.0, +2.1] | -8.2 [-11.9, -3.3] * | yes / no | no | 7.7 [4.1, 12.1] |  |
| 9 | T0plane+T2plane | T0plane+T2plane\|w0 (two-scan blend) | 1 | 8.4 [4.7, 12.0] | 8.4 / 6.0 | +0.5 / -0.1 | first: +0.8 [-2.2, +2.9] / later: +0.7 [-1.9, +2.0] | -4.8 [-11.4, -0.3] * | yes / no |  | 7.7 [6.0, 12.0] | w=0 (lowest) |
| 10 | T0 | blend\|w0.75 (blend plane + carve) | 2 | 8.5 [5.1, 14.8] | 8.5 / 6.3 | +3.6 / +1.0 | +0.8 [-0.6, +3.3] | -7.6 [-10.9, -2.4] * | no / yes | no | 7.0 [4.9, 14.8] |  |
| 11 | T2 | P5\|h20 (P5 h) | 2 | 9.0 [7.2, 12.1] | 8.5 / 9.0 | +3.8 / +1.5 | +1.3 [-1.8, +4.6] | -4.2 [-10.8, -0.1] * | no / no | yes | 9.0 [7.2, 12.1] | hh=20 (highest) |
| 12 | T6 | plane\|stock (reference (plane)) | 1 | 9.5 [7.9, 14.1] | 9.5 / 8.6 | -4.8 / -3.3 | +0.0 [+0.0, +0.0] | -1.2 [-6.8, +5.1] | no / no | no | 9.5 [7.9, 14.1] |  |
| 13 | T6 | stock\|hs0.25_ss0 (F3 x F4 (offline)) | 2 | 9.5 [6.5, 15.5] | 7.0 / 9.5 | -2.7 / -3.4 | +0.0 [-6.4, +5.1] | -1.2 [-4.9, +2.5] | no / yes | yes | 8.1 [6.4, 13.9] | ss=0 (lowest) |
| 14 | T6 | stock\|hs0.25_ss0 (F5 x F3 x F4) | 2 | 9.5 [6.6, 15.5] | 7.0 / 9.5 | -2.3 / -3.4 | +0.0 [-6.4, +5.1] | -1.2 [-4.9, +2.5] | no / yes | yes | 8.1 [6.4, 13.9] | mk=1 (highest), ss=0 (lowest) |
| 15 | T2 | plane\|uk0.75 (F9 underside k) | 2 | 9.9 [6.4, 12.5] | 9.9 / 6.4 | +1.9 / +0.4 | +2.1 [-0.6, +3.5] | -3.3 [-10.8, +0.5] | yes / no | no | 7.2 [5.2, 10.9] |  |
| 16 | T6 | P5\|h20 (P5 h) | 2 | 10.5 [8.0, 13.6] | 7.0 / 10.5 | -0.2 / -0.6 | +1.0 [-5.1, +3.6] | -0.1 [-5.2, +1.7] | yes / yes | yes | 9.3 [6.9, 13.2] | hh=20 (highest) |
| 17 | T6 | stock\|stock (reference (gate)) | 0 | 10.7 [7.9, 16.9] | 7.0 / 10.7 | -0.1 / -1.2 | +1.2 [-5.1, +6.8] | +0.0 [+0.0, +0.0] | yes / yes | yes | 10.7 [7.9, 16.9] |  |
| 18 | T2 | P3\|tau20 (P3 tau) | 2 | 11.0 [8.5, 15.6] | 9.4 / 11.0 | +4.6 / +2.6 | +3.3 [+0.0, +6.2] | -2.2 [-9.4, +1.0] | no / no | yes | 9.2 [8.3, 13.4] |  |
| 19 | T6 | plane\|stock (F2 estimator) | 1 | 11.1 [8.0, 14.6] | 11.1 / 10.5 | -4.7 / -3.5 | +1.6 [+0.0, +4.0] | +0.4 [-4.8, +5.5] | no / no | no | 9.5 [7.9, 14.1] |  |
| 20 | T6 | stock\|stock (F5 margin x votes) | 0 | 11.3 [8.0, 16.9] | 7.0 / 11.3 | -0.1 / -1.2 | +1.8 [-3.8, +6.9] | +0.6 [+0.0, +2.8] | yes / yes | yes | 10.7 [7.9, 16.9] | mk=1 (highest) |
| 21 | T2 | stock\|hs1.5 (F3 x F4 (offline)) | 1 | 11.3 [9.2, 22.2] | 10.2 / 11.3 | +2.0 / -5.1 | +3.6 [-0.4, +14.0] | -1.9 [-2.8, +5.5] | no / yes | no | 11.3 [9.9, 22.2] | hs=1.5 (highest) |
| 22 | T6 | P3\|tau15 (P3 tau) | 2 | 11.3 [8.1, 16.3] | 7.0 / 11.3 | -0.4 / -1.2 | +1.9 [-3.8, +5.7] | +0.7 [-2.4, +2.8] | yes / yes | yes | 10.0 [6.8, 15.4] |  |
| 23 | T6 | blend\|w0.5 (blend plane + carve) | 2 | 11.5 [9.3, 15.5] | 11.5 / 10.9 | +0.1 / -2.3 | +2.0 [-1.5, +4.8] | +0.8 [-4.6, +5.2] | no / no | no | 9.1 [8.3, 13.6] |  |
| 24 | T6 | plane\|stock (F9 underside k) | 1 | 11.6 [8.8, 14.3] | 11.6 / 10.5 | -2.4 / -3.5 | +2.1 [+0.0, +4.4] | +1.0 [-4.7, +5.6] | no / no | no | 9.5 [7.9, 14.1] |  |
| 25 | T2 | stock\|vf0.1 (F5 margin x votes) | 1 | 11.7 [10.4, 20.0] | 11.4 / 11.7 | +8.7 / +3.8 | +4.0 [+0.6, +10.0] * | -1.4 [-6.0, +3.8] | no / no | no | 11.5 [10.4, 19.5] | mk=1 (highest), vf=0.1 (highest) |
| 26 | T0 | stock\|hs1.5_ss0 (F3 x F4 (offline)) | 2 | 12.1 [7.1, 18.4] | 12.1 / 9.3 | +8.1 / +4.7 | +4.5 [+0.4, +8.5] * | -3.9 [-7.1, +0.5] | no / yes | no | 11.8 [8.1, 17.0] | hs=1.5 (highest), ss=0 (lowest) |
| 27 | T0 | P3\|tau80 (P3 tau) | 2 | 12.9 [10.9, 19.1] | 12.9 / 11.2 | +11.2 / +10.4 | +5.2 [+2.5, +11.0] * | -3.2 [-6.1, +1.2] | no / yes | yes | 12.4 [9.0, 19.1] | tau=80 (highest) |
| 28 | T2 | stock\|stock (reference (gate)) | 0 | 13.2 [8.9, 21.7] | 9.4 / 13.2 | +4.5 / -3.6 | +5.5 [+0.7, +12.0] * | +0.0 [+0.0, +0.0] | no / yes | yes | 13.2 [8.9, 21.7] |  |
| 29 | T2 | carve\|stock (reference (carve)) | 1 | 13.6 [9.6, 21.7] | 9.4 / 13.6 | +4.5 / -3.6 | +5.9 [+1.1, +12.7] * | +0.4 [+0.0, +3.9] | no / no |  | 13.6 [9.6, 21.7] |  |
| 30 | T6 | carve\|stock (reference (carve)) | 1 | 15.3 [10.2, 21.1] | 10.4 / 15.3 | +4.2 / +5.0 | +5.8 [-3.2, +12.1] | +4.6 [-0.4, +10.4] | no / no |  | 15.3 [10.2, 21.1] |  |
| 31 | T0 | P5\|h10 (P5 h) | 2 | 16.1 [10.9, 22.0] | 16.1 / 11.5 | +12.7 / +10.4 | +8.4 [+3.8, +11.9] * | +0.0 [-3.4, +3.1] | no / no | yes | 12.9 [10.9, 19.8] |  |
| 32 | T0 | stock\|stock (reference (gate)) | 0 | 16.1 [10.9, 22.7] | 16.1 / 12.3 | +12.7 / +10.5 | +8.4 [+3.5, +12.1] * | +0.0 [+0.0, +0.0] | no / yes | yes | 16.1 [10.9, 22.7] |  |
| 33 | T0 | carve\|stock (reference (carve)) | 1 | 16.5 [10.9, 23.5] | 16.5 / 12.8 | +12.9 / +10.7 | +8.8 [+3.8, +13.2] * | +0.4 [+0.0, +4.0] | no / no |  | 16.5 [10.9, 23.5] |  |
| 34 | T2 | stock\|hs1.5_ss2_mk0.75_vf0.1 (F5 x F3 x F4) | 4 | 16.7 [12.3, 22.3] | 10.0 / 16.7 | +6.5 / +2.2 | +9.0 [+3.4, +14.0] * | +3.5 [-0.6, +6.9] | no / no | no | 11.0 [9.1, 17.4] | vf=0.1 (highest), hs=1.5 (highest), ss=2 (highest) |

### 3.3 20 mL and above: the best setting of every family and the references, by LOCO score

Source: `tables/ranked_all.csv`, same columns as section 3.2. 20 mL and above (37 items, 18 categories), GT masks, rung B, T0 / T2 / T6 and the two-scan pairs.

| rank | capture | configuration (family) | const | LOCO score [95 %] | LOCO ip / v3b | LOCO signed ip / v3b | vs plane closing | vs shipped gate | G1 / G2 | G3 | in-sample score [95 %] | grid edge of the in-sample best setting |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | T0 | plane\|stock (F2 estimator, F9 underside k, reference (plane)) | 1 | 5.9 [3.1, 11.2] | 5.9 / 4.7 | +0.7 / +0.5 | +0.0 [+0.0, +0.0] | -7.0 [-12.8, -3.6] * | yes / no | no | 5.9 [3.1, 11.2] |  |
| 4 | T0plane+T6carve | T0plane+T6carve\|w1 (two-scan blend) | 1 | 5.9 [3.1, 11.2] | 5.9 / 4.7 | +0.7 / +0.5 | first: +0.0 [+0.0, +0.0] / later: -2.9 [-9.3, +1.6] | -3.9 [-10.5, +2.1] | yes / no |  | 5.9 [3.1, 11.2] | w=1 (highest) |
| 5 | T0plane+T2plane | T0plane+T2plane\|w1 (two-scan blend) | 1 | 6.1 [3.2, 11.2] | 6.1 / 4.7 | +0.6 / +0.3 | first: +0.2 [+0.0, +1.2] / later: -0.8 [-3.5, +1.7] | -5.2 [-9.0, -0.9] * | yes / no |  | 5.9 [3.1, 11.2] | w=1 (highest) |
| 6 | T0plane+T6gate | T0plane+T6gate\|w1 (two-scan blend) | 1 | 6.6 [5.3, 11.2] | 6.3 / 6.6 | +2.2 / +1.9 | first: +0.7 [-0.4, +4.7] / later: -2.2 [-8.3, +2.3] | -3.2 [-8.0, +1.9] | no / no |  | 5.9 [3.1, 11.2] | w=1 (highest) |
| 7 | T0 | plane\|stock (blend plane + carve) | 1 | 6.8 [4.5, 11.6] | 6.8 / 5.1 | +2.9 / +2.6 | +0.9 [-1.1, +2.4] | -6.2 [-12.1, -3.5] * | no / no | no | 5.9 [3.1, 11.2] |  |
| 8 | T2 | plane\|stock (F2 estimator, reference (plane)) | 1 | 6.9 [5.2, 12.0] | 6.9 / 6.0 | -0.6 / -2.9 | +0.0 [+0.0, +0.0] | -4.4 [-7.1, +0.9] | no / no | no | 6.9 [5.2, 12.0] |  |
| 9 | T2 | plane\|stock (blend plane + carve) | 1 | 6.9 [5.9, 12.0] | 6.9 / 6.2 | -0.3 / -1.3 | +0.0 [+0.0, +1.4] | -4.4 [-6.7, +0.9] | yes / no | no | 6.9 [5.2, 12.0] |  |
| 11 | T6 | stock\|hs0.5_ss0 (F3 x F4 (offline)) | 2 | 8.0 [6.2, 13.9] | 6.8 / 8.0 | -1.6 / -2.9 | -0.8 [-7.2, +5.3] | -1.8 [-5.5, +3.0] | no / yes | no | 7.0 [5.9, 13.9] | ss=0 (lowest) |
| 12 | T2 | plane\|uk0.75 (F9 underside k) | 2 | 8.4 [6.0, 11.9] | 8.4 / 6.3 | +1.3 / +0.7 | +1.5 [-1.5, +3.1] | -2.9 [-6.1, +1.3] | yes / no | no | 6.4 [4.0, 10.1] |  |
| 13 | T2 | P5\|h20 (P5 h) | 2 | 8.4 [6.2, 12.0] | 8.4 / 7.2 | +3.9 / +2.9 | +1.5 [-2.0, +5.4] | -2.9 [-5.6, +0.8] | no / no | yes | 8.4 [6.2, 12.0] | hh=20 (highest) |
| 14 | T6 | stock\|hs0.5_ss0 (F5 x F3 x F4) | 2 | 8.5 [6.7, 13.9] | 6.8 / 8.5 | -1.4 / -2.9 | -0.4 [-7.0, +5.3] | -1.3 [-5.3, +3.1] | no / yes | no | 7.0 [5.9, 13.9] | mk=1 (highest), ss=0 (lowest) |
| 15 | T2 | P3\|tau15 (P3 tau) | 2 | 8.7 [7.2, 13.4] | 8.7 / 8.5 | +4.7 / +2.9 | +1.7 [-1.3, +6.6] | -2.7 [-3.6, +0.0] | no / yes | yes | 8.7 [7.2, 13.4] |  |
| 16 | T6 | P5\|h20 (P5 h) | 2 | 8.8 [6.7, 12.2] | 6.7 / 8.8 | +0.3 / -2.0 | -0.1 [-6.0, +3.0] | -1.0 [-5.5, +2.3] | no / yes | yes | 8.3 [5.9, 12.2] | hh=20 (highest) |
| 17 | T6 | plane\|stock (reference (plane)) | 1 | 8.8 [7.0, 14.6] | 8.8 / 8.3 | -6.1 / -3.4 | +0.0 [+0.0, +0.0] | -1.0 [-6.4, +6.3] | no / no | no | 8.8 [7.0, 14.6] |  |
| 18 | T2 | stock\|hs1.5_ss0 (F3 x F4 (offline)) | 2 | 9.4 [8.0, 14.9] | 8.6 / 9.4 | +1.8 / -6.7 | +2.5 [-0.9, +8.0] | -1.9 [-4.0, +3.7] | no / no | no | 8.6 [7.2, 18.5] | hs=1.5 (highest), ss=0 (lowest) |
| 19 | T2 | stock\|hs0.5_ss0_mk0.5 (F5 x F3 x F4) | 3 | 9.4 [7.1, 14.9] | 7.3 / 9.4 | -1.5 / -6.7 | +2.5 [-1.1, +8.0] | -1.9 [-4.9, +4.5] | no / no | no | 8.3 [7.1, 20.1] | ss=0 (lowest) |
| 20 | T0 | stock\|hs1.5_ss0 (F3 x F4 (offline)) | 2 | 9.7 [6.6, 14.9] | 9.7 / 6.4 | +9.1 / +5.5 | +3.8 [+0.7, +8.1] * | -3.3 [-6.2, -0.8] * | no / no | no | 9.7 [6.6, 14.9] | hs=1.5 (highest), ss=0 (lowest) |
| 21 | T6 | plane\|stock (F9 underside k) | 1 | 9.7 [7.7, 14.9] | 9.7 / 9.2 | -1.4 / -2.9 | +0.9 [-3.2, +3.7] | +0.0 [-4.7, +5.8] | no / no | no | 8.8 [7.0, 14.6] |  |
| 22 | T6 | stock\|stock (reference (gate)) | 0 | 9.8 [5.8, 16.9] | 6.6 / 9.8 | +1.2 / +1.5 | +1.0 [-6.3, +6.4] | +0.0 [+0.0, +0.0] | yes / yes | yes | 9.8 [5.8, 16.9] |  |
| 23 | T6 | plane\|stock (F2 estimator) | 1 | 10.8 [8.0, 14.6] | 9.8 / 10.8 | -4.1 / -3.5 | +1.9 [-1.9, +4.3] | +1.0 [-4.2, +6.2] | no / no | no | 8.8 [7.0, 14.6] |  |
| 24 | T6 | stock\|vf0.1 (F5 margin x votes) | 1 | 10.9 [6.6, 17.1] | 6.6 / 10.9 | +2.0 / +2.4 | +2.0 [-5.8, +7.8] | +1.1 [-1.6, +4.1] | no / no | no | 9.4 [5.0, 17.1] | mk=1 (highest), vf=0.1 (highest) |
| 25 | T6 | P3\|tau15 (P3 tau) | 2 | 11.1 [8.0, 14.8] | 6.7 / 11.1 | +0.3 / -0.5 | +2.2 [-5.7, +5.9] | +1.3 [-2.1, +3.3] | yes / yes | yes | 8.8 [5.4, 14.6] |  |
| 26 | T6 | plane\|stock (blend plane + carve) | 1 | 11.2 [10.9, 14.4] | 11.0 / 11.2 | -0.5 / -2.9 | +2.4 [-1.5, +4.6] | +1.4 [-4.3, +6.7] | no / no | no | 8.8 [7.0, 14.6] |  |
| 27 | T2 | stock\|stock (reference (gate)) | 0 | 11.3 [8.3, 13.6] | 8.7 / 11.3 | +4.7 / +2.3 | +4.4 [-0.9, +7.1] | +0.0 [+0.0, +0.0] | no / yes | yes | 11.3 [8.3, 13.6] |  |
| 28 | T2 | stock\|mk0.75_vf0.1 (F5 margin x votes) | 2 | 11.8 [9.3, 16.6] | 10.4 / 11.8 | +10.4 / +5.8 | +4.9 [+0.7, +8.2] * | +0.5 [-1.3, +4.7] | no / no | no | 10.3 [7.9, 16.5] | vf=0.1 (highest) |
| 29 | T2 | carve\|stock (reference (carve)) | 1 | 11.8 [8.4, 13.7] | 8.7 / 11.8 | +4.7 / +2.9 | +4.9 [-0.6, +7.6] | +0.5 [+0.0, +2.4] | no / no |  | 11.8 [8.4, 13.7] |  |
| 30 | T6 | carve\|stock (reference (carve)) | 1 | 12.7 [9.8, 19.3] | 9.4 / 12.7 | +4.7 / +5.4 | +3.9 [-4.4, +11.1] | +2.9 [+0.0, +9.7] | no / no |  | 12.7 [9.8, 19.3] |  |
| 31 | T0 | P3\|tau80 (P3 tau) | 2 | 12.8 [9.8, 19.1] | 12.8 / 11.3 | +11.2 / +11.1 | +6.9 [+3.6, +11.9] * | -0.1 [-4.9, +2.3] | no / no | yes | 12.1 [8.2, 19.1] | tau=80 (highest) |
| 32 | T0 | stock\|stock (reference (gate)) | 0 | 12.9 [10.5, 19.1] | 12.9 / 11.3 | +12.9 / +11.3 | +7.0 [+3.6, +12.8] * | +0.0 [+0.0, +0.0] | no / yes | yes | 12.9 [10.5, 19.1] |  |
| 33 | T0 | stock\|stock (P5 h) | 0 | 15.9 [10.5, 19.1] | 15.9 / 11.8 | +12.9 / +11.3 | +10.0 [+4.3, +12.9] * | +2.9 [-0.2, +3.7] | no / no | yes | 12.9 [10.5, 19.1] |  |
| 34 | T0 | carve\|stock (reference (carve)) | 1 | 15.9 [10.9, 20.3] | 15.9 / 11.8 | +15.9 / +11.8 | +10.0 [+3.8, +13.7] * | +2.9 [+0.0, +4.1] | no / no |  | 15.9 [10.9, 20.3] |  |

### 3.4 Reading the lists

Sources: `tables/ranked_all.csv`, `tables/families_best.csv`

* **Plain plane closing against the shipped gate** (all items, GT masks, LOCO): at T0 and at T2 the paired interval to the gate excludes 0 (-8.4 [-12.1, -3.5] and -5.5 [-12.0, -0.7]); at T6 it includes 0 (-1.2 [-6.8, +5.1]), and the forced carve (15.3 [10.2, 21.1]), the shipped gate (10.7 [7.9, 16.9]) and plane closing (9.5 [7.9, 14.1]) are not separated at T6 (the carve against plane closing +5.8 [-3.2, +12.1], the carve against the gate +4.6 [-0.4, +10.4]; all intervals include 0). The other rows with an interval below 0 against the shipped gate (all items; LOCO of the family, whose in-sample best setting is named): F9 at T0 (best setting the stock k, -8.2 [-11.9, -3.3] *), the blend family at T0 (best setting weight 0.75, -7.6 [-10.9, -2.4] *), P5 at T2 (h 20, -4.2 [-10.8, -0.1] *) and the two-scan family plane at T0 + plane at T2 (weight 0, the later scan alone, -4.8 [-11.4, -0.3] *, against the shipped gate of T2). For 20 mL and above (GT masks, LOCO, T0): plain plane closing (-7.0 [-12.8, -3.6] *), the blend family (best setting plane closing, -6.2 [-12.1, -3.5] *), the best F3 x F4 setting (-3.3 [-6.2, -0.8] *) and the two-scan family plane at T0 + plane at T2 (weight 1, -5.2 [-9.0, -0.9] *, against the shipped gate of T2). At T6 no row is separated from the shipped gate in either direction (all items, GT masks; `tables/ranked_all.csv`).
* **Below plain plane closing only inside the noise** (point estimate lower, interval includes 0). All items, GT masks, LOCO: the two-scan blend plane at T0 + shipped gate at T6 with weight 0.5 (7.3 [5.2, 11.6]) against plane closing of the T0 scan -0.4 [-3.0, +4.5] and against plane closing of the T6 scan -2.2 [-7.2, +2.0]; the two-scan rows with weight 1 (plane closing of the T0 scan alone) differ from plane closing of the later scan by -1.8 [-8.2, +3.4] (T6, forced-carve pair): that compares two scans, it is not a gain from blending. 20 mL and above, GT masks, LOCO, at T6: the best F3 x F4 setting (hidden 0.5, shell 0) -0.8 [-7.2, +5.3], the best F5 x F3 x F4 setting -0.4 [-7.0, +5.3] and P5 with h 20 -0.1 [-6.0, +3.0]. For 20 mL and above the two-scan rows with weight 1 differ from plane closing of the later scan by -2.9 [-9.3, +1.6] (T6, forced-carve pair), -0.8 [-3.5, +1.7] (T2) and -2.2 [-8.3, +2.3] (T6, gate pair), again a comparison of two scans. All of these have intervals that include 0. At T6 for all items the best F3 x F4 setting ties plane closing at one decimal (+0.0 [-6.4, +5.1]). At T6 no interval to plain plane closing excludes 0 in either population (`tables/ranked_all.csv`: no row has `d_plane_lo` above 0 or `d_plane_hi` below 0).
* **Intervals above 0 against plain plane closing.** All items, GT masks, LOCO: F5 at T2 (+4.0 [+0.6, +10.0]), F5 x F3 x F4 at T2 (+9.0 [+3.4, +14.0]), F3 x F4 at T0 (+4.5 [+0.4, +8.5]), P3 at T0 (+5.2 [+2.5, +11.0]), P5 at T0 (+8.4 [+3.8, +11.9]), and the references: the shipped gate (+8.4 [+3.5, +12.1] at T0, +5.5 [+0.7, +12.0] at T2), the forced carve (+8.8 [+3.8, +13.2] at T0, +5.9 [+1.1, +12.7] at T2). 20 mL and above, GT masks, LOCO: F3 x F4 at T0 (+3.8 [+0.7, +8.1]), F5 at T2 (+4.9 [+0.7, +8.2]), P3 at T0 (+6.9 [+3.6, +11.9]), the family P5 at T0 (+10.0 [+4.3, +12.9]), the shipped gate at T0 (+7.0 [+3.6, +12.8]) and the forced carve at T0 (+10.0 [+3.8, +13.7]). At T2 P3 (+3.3 [+0.0, +6.2], all items) has a lower end of 0.0 and its interval includes 0.
* **Why a family can score differently from its in-sample best.** For all items with GT masks at T6 the in-sample best of the F2 family is plain plane closing, but its LOCO score is 11.1 [8.0, 14.6] against 9.5 [7.9, 14.1] for plane closing as a fixed configuration, because 5 of 21 folds choose the shipped gate (`tables/families_best.csv`, `folds_top`); the F5 family at T6 for all items has the stock set as its best and 19 of 21 folds agree (LOCO 11.3 [8.0, 16.9] against the shipped gate's 10.7 [7.9, 16.9]; +0.6 [+0.0, +2.8], the interval includes 0). F3 x F4 at T0 for all items is in-sample 11.8 [8.1, 17.0] (hidden 1.5, shell 0, on the shipped gate), LOCO 12.1 [7.1, 18.4] and worse than plane closing (7.7 [4.1, 12.1]) by +4.5 [+0.4, +8.5] *; the in-sample score of the best grid point is also above that of plane closing (point estimates).
* **F5 x F3 x F4 at T2 (all items, GT masks):** in-sample 11.0 [9.1, 17.4] but LOCO 16.7 [12.3, 22.3], because the folds pick several different settings (`folds_top`: `stock|hs1.5` in 8 folds, the in-sample best in 7, `stock|ss2_vf0.1` in 3) among 720 candidates; the paired LOCO difference to the shipped gate is +3.5 [-0.6, +6.9] (includes 0) and to plane closing +9.0 [+3.4, +14.0] * (worse).
* **Constants at an edge of their grid** (the column `grid edge of the in-sample best setting`; the stock margin factor 1 is the highest level of its grid, so every setting that keeps it shows `mk=1 (highest)`). All items, GT masks: F3 x F4 at T0 (hidden 1.5 = highest, shell 0 = lowest), at T2 (hidden 1.5) and at T6 (shell 0); F5 at T2 (vote fraction 0.10 = highest, margin 1 = highest) and at T6 (the stock set, margin 1 = highest); F5 x F3 x F4 at T2 (vote 0.10, hidden 1.5 and shell 2: all three highest) and at T6 (margin 1 and shell 0); P3 at T0 (tau 80 = highest); P5 at T2 and T6 (h 20 = highest); the two-scan weights whose best weight is 0 or 1. 20 mL and above: the same pattern (P5 at T2 and T6, P3 at T0, F3 x F4 at T0 and T2 with hidden 1.5 and shell 0 and at T6 with shell 0, F5 at T2 with vote 0.10 and at T6 with margin 1 and vote 0.10, F5 x F3 x F4 at T2 with shell 0 and at T6 with margin 1 and shell 0). F9's k is never at an edge (the best is k 1 at T0 and T6, k 0.75 at T2); no best setting has the margin factor at the new lowest value 0.25. In the single-capture blend family the best setting is plain plane closing (weight 1, the end of the weight grid) at T2 for both populations and for 20 mL and above also at T0 and T6, which the column does not flag.
* **Plain plane closing and the guards:** it fails G2 at all three captures (carrot on v3b at T0 and at T2, lemon and melons on ip at T6; `tables/families_best.csv`, column `g2_violations`) and G1 at T2 and T6 (signed medians outside +-2 %).

### 3.5 A look beyond the grid edges (descriptive; not part of A4)

Source: `tables/extended_f34.csv`, `tables/families_best.csv`. GT masks, rung B, in-sample best hidden and shell scale over the wider grid (both from 0 to 4 in steps of 0.25) for the shipped gate and the forced carve; the score is the larger of the two sensors' medians. For all items at T0 the in-sample optimum of the shipped gate moves to hidden scale 2.5 and shell scale 0.25 (beyond the A4 edge of 1.5; score 8.5 against 11.8 on the A4 grid, `tables/families_best.csv`), still above plain plane closing at T0 (7.7, in-sample); at T6 it stays at shell scale 0, which cannot be lowered. The wider grid is descriptive: it was not part of A4 and is not used for any ranking.

| population | capture | estimator | best hidden scale | best shell scale | in-sample score | ip / v3b | signed ip / v3b |
|---|---|---|---|---|---|---|---|
| all items | T0 | shipped gate | 2.5 | 0.25 | 8.5 | 8.0 / 8.5 | +3.5 / +0.6 |
| all items | T0 | forced carve | 2.5 | 0.25 | 8.9 | 8.4 / 8.9 | +4.9 / +0.8 |
| all items | T2 | shipped gate | 1.25 | 0.75 | 11.1 | 9.7 / 11.1 | +1.8 / -6.8 |
| all items | T2 | forced carve | 3.5 | 2.25 | 12.4 | 12.2 / 12.4 | -6.0 / -9.2 |
| all items | T6 | shipped gate | 0.25 | 0 | 8.1 | 7.7 / 8.1 | -2.9 / -3.4 |
| all items | T6 | forced carve | 0.25 | 0.25 | 10.9 | 10.3 / 10.9 | +0.7 / +0.2 |
| 20 mL and above | T0 | shipped gate | 2.75 | 0.75 | 7.4 | 6.8 / 7.4 | +5.6 / +1.5 |
| 20 mL and above | T0 | forced carve | 3.75 | 0.5 | 7.4 | 7.4 / 7.4 | +0.1 / -3.5 |
| 20 mL and above | T2 | shipped gate | 2 | 0.5 | 8.2 | 8.0 / 8.2 | -3.4 / -6.5 |
| 20 mL and above | T2 | forced carve | 2 | 0.5 | 8.2 | 8.0 / 8.2 | -3.4 / -6.5 |
| 20 mL and above | T6 | shipped gate | 0.5 | 0 | 7.0 | 6.8 / 7.0 | -2.6 / -2.9 |
| 20 mL and above | T6 | forced carve | 1.25 | 0.5 | 9.0 | 9.0 / 8.6 | -0.8 / -0.9 |

## 4. The guards

### 4.1 G1 and G2 on the leave-one-category-out predictions

Source: `tables/ranked_all.csv`. All items and 20 mL and above, GT masks, T0, T2, T6, LOCO (columns `G1 / G2` of sections 3.2 and 3.3).

* **All items.** Rows that pass both G1 and G2: at T6 the shipped gate (10.7 [7.9, 16.9], `stock|stock`), F5 (its in-sample best is the stock set; its LOCO score is 11.3 [8.0, 16.9] because 2 of 21 folds pick another set), P3 with tau 15 (11.3 [8.1, 16.3]) and P5 with h 20 (10.5 [8.0, 13.6]); none at T0 or T2. At T0 the shipped gate fails G1 (LOCO signed medians +12.7 / +10.5, ip / v3b) and so do the forced carve, P3, P5 and F3 x F4; plain plane closing passes G1 (+0.7 / -0.1) and fails G2; the log blend with weight 0.75 fails G1 (+3.6 / +1.0). At T2 one row passes G1, the best F9 setting `plane|uk0.75` (9.9 [6.4, 12.5], LOCO signed medians +1.9 / +0.4), and it fails G2.
* **20 mL and above.** Rows that pass both G1 and G2: at T6 only the shipped gate (9.8 [5.8, 16.9]) and P3 with tau 15 (11.1 [8.0, 14.8]).

### 4.2 G3 on the four real cells

Source: `tables/g3.csv`. G3 (section 0.7) asks that none of the four real item-scan cells is worse than the shipped gate by more than 2 points of APE against the weighed truth. The four cells are the kiwi (truth 90.5 mL) and the sweet potato (252 mL) of two real scans, A = 20261017_212836 and B = 20261017_213105, all frames, stored SAM 3 masks. **The truth is the weighed mass over a handbook density, not a measured volume.** APE in %, against that truth (truth volumes 90.5 mL for the kiwi and 252.0 mL for the sweet potato, `results/corrfit_real/real_cells.csv`):

| configuration | scan A kiwi (APE %) | scan A sweet potato (APE %) | scan B sweet potato (APE %) | scan B kiwi (APE %) | worst excess over the gate (points) | G3 (limit 2 points) |
|---|---|---|---|---|---|---|
| shipped gate (stock) (`stock\|stock`) | 9.2 | 2.4 | 1.3 | 0.5 | 0.0 | yes |
| plain plane closing (`plane\|stock`) | 5.3 | 1.7 | 12.2 | 11.3 | 10.9 | no |
| log blend, w 0.75 on plane closing (`blend\|w0.75`) | 6.3 | 0.7 | 9.6 | 8.7 | 8.3 | no |
| log blend, w 0.5 on plane closing (`blend\|w0.5`) | 7.2 | 0.3 | 6.9 | 6.1 | 5.6 | no |

Source: `results/corrfit_real/real_cells.csv` (the four rows with all frames). Volumes and signed errors of the shipped gate (which carves all four cells, so it equals the forced carve) and of plain plane closing:

| cell | truth (mL) | shipped gate (mL) | forced carve (mL) | plane closing (mL) | gate error (%, signed) | plane closing error (%, signed) |
|---|---|---|---|---|---|---|
| scan A kiwi | 90.5 | 98.8 | 98.8 | 95.3 | +9.2 | +5.3 |
| scan A sweet potato | 252.0 | 258.0 | 258.0 | 247.7 | +2.4 | -1.7 |
| scan B sweet potato | 252.0 | 248.7 | 248.7 | 221.3 | -1.3 | -12.2 |
| scan B kiwi | 90.5 | 90.0 | 90.0 | 80.2 | -0.5 | -11.3 |

Plain plane closing and both blends fail G3 (worst excess over the gate 10.9, 8.3 and 5.6 points; the excess falls as the weight moves to the carve, and is 0 for the gate itself). The two real scans point in opposite directions: in scan A plane closing is closer than the shipped gate in both foods (kiwi 5.3 and sweet potato 1.7 against 9.2 and 2.4), in scan B the gate, which here is the carve, is closer (sweet potato 1.3 and kiwi 0.5 against 12.2 and 11.3: plane closing is 11 to 12 % low). On the 46 simulated DEV items at T0 (all items, GT masks, LOCO, `tables/ranked_all.csv`) the forced carve is high (signed medians +12.9 / +10.7, ip / v3b) and plane closing is not (+0.7 / -0.1), so the simulated set points the same way as real scan A (carve high, plane closing closer) and the other way from real scan B (carve within 1.3 %, plane closing 11 to 12 % low). Two scans of two foods with a density-derived truth cannot settle which estimator is biased on real food. Other configurations (`tables/g3.csv`, the `G3` column of sections 3.2 and 3.3): P3 and P5 pass because on these four cells their rules leave the shipped gate's volume unchanged (their errors equal the gate's); the best F3 x F4 setting at T6 for all items (`stock|hs0.25_ss0`, worst excess 1.3 points) passes too, while the best one for 20 mL and above (`stock|hs0.5_ss0`) fails with 2.3 points; the other settings in the table fail, among them the best F3 x F4 and F9 settings at T0 and T2 and the best F5 setting at T2; the two-scan blends cannot be computed on one scan.

### 4.3 The first guarded candidates of the rule

Source: `tables/g3.csv` for the numbers, `tables/shortlist.csv` for the choice of the rows (the first candidates of the rule of section 0.7 with G1 and G2 as admissibility, in-sample, GT masks; for all items at T0 and T2 and for 20 mL and above at T0 the short list has no guarded candidate). Guard G3 of those candidates on the four real cells (APE in %):

| population | capture | guarded candidate | configuration | scan A kiwi (APE %) | scan A sweet potato (APE %) | scan B sweet potato (APE %) | scan B kiwi (APE %) | worst excess over the gate (points) | G3 (limit 2 points) |
|---|---|---|---|---|---|---|---|---|---|
| all items | T6 | #1 | stock\|hs0.25_ss0_mk0.5_vf0.1 | 12.5 | 5.4 | 1.3 | 2.0 | 3.4 | no |
| all items | T6 | #2 | blend\|w0.75 | 6.3 | 0.7 | 9.6 | 8.7 | 8.3 | no |
| all items | T6 | #3 | stock\|hs1.5_ss2_vf0.1 | 13.1 | 5.3 | 1.5 | 0.7 | 3.9 | no |
| 20 mL and above | T2 | #1 | stock\|hs1.5 | 7.1 | 0.9 | 2.9 | 2.6 | 2.1 | no |
| 20 mL and above | T2 | #2 | stock\|hs1.5_vf0 | 5.3 | 10.5 | 3.7 | 0.1 | 8.2 | no |
| 20 mL and above | T6 | #1 | stock\|hs1.5_vf0.1 | 12.0 | 4.6 | 2.1 | 1.6 | 2.9 | no |
| 20 mL and above | T6 | #2 | stock\|hs1.5_ss0.5_vf0.1 | 11.5 | 4.3 | 2.4 | 2.0 | 2.3 | no |
| 20 mL and above | T6 | #3 | stock\|hs1.5_ss1.5_vf0.1 | 12.6 | 4.9 | 1.8 | 1.2 | 3.4 | no |

Every one of these candidates fails G3 (worst excess over the gate between 2.1 and 8.3 points, limit 2): the rule would reject them in turn.

### 4.4 The whole procedure over every configuration (information; nothing is chosen)

Source: `tables/union_loco.csv`. All items and 20 mL and above, GT masks, rung B, T0 / T2 / T6, the rule of section 0.7 applied inside each fold over every configuration of the context (all families together, the shipped gate among them), without the guards and with G1 and G2 as admissibility (a fold with no admissible candidate returns the shipped gate, `docs/VOL_DIAL.md` A1 item 2); LOCO scores of the pooled held-out predictions; paired LOCO differences to the shipped gate and to plain plane closing.

| population | capture | configurations | rule without guards, LOCO score [95 %] | vs shipped gate | vs plane closing | rule with G1 and G2 as admissibility, LOCO score [95 %] | vs shipped gate  | vs plane closing  | folds that end at the shipped gate |
|---|---|---|---|---|---|---|---|---|---|
| all items | T0 | 89 | 8.5 [5.1, 14.8] | -7.6 [-10.9, -2.4] * | +0.8 [-0.6, +3.3] | 16.1 [10.7, 22.7] | +0.0 [-0.2, +1.2] | +8.4 [+3.5, +12.1] * | 20 of 21 |
| all items | T2 | 749 | 9.9 [6.4, 12.5] | -3.3 [-10.8, +0.5] | +2.1 [-0.6, +3.5] | 13.2 [8.9, 21.7] | +0.0 [+0.0, +0.0] | +5.5 [+0.7, +12.0] * | 21 of 21 |
| all items | T6 | 749 | 11.5 [9.3, 16.1] | +0.8 [-3.8, +4.0] | +2.0 [-3.8, +6.2] | 11.6 [9.5, 16.9] | +0.9 [-1.8, +3.9] | +2.1 [-3.3, +7.1] | 0 of 21 |
| 20 mL and above | T0 | 89 | 6.8 [4.5, 11.6] | -6.2 [-12.1, -3.5] * | +0.9 [-1.1, +2.4] | 12.9 [10.3, 19.1] | +0.0 [-0.4, +1.3] | +7.0 [+3.6, +12.8] * | 17 of 18 |
| 20 mL and above | T2 | 749 | 8.4 [6.0, 11.9] | -2.9 [-6.1, +1.3] | +1.5 [-1.5, +3.1] | 11.0 [7.2, 13.7] | -0.3 [-2.6, +2.5] | +4.1 [-1.0, +7.3] | 7 of 18 |
| 20 mL and above | T6 | 749 | 9.3 [7.0, 13.9] | -0.5 [-5.2, +3.2] | +0.4 [-5.6, +5.3] | 10.2 [6.9, 18.6] | +0.4 [-2.5, +3.9] | +1.4 [-5.7, +8.5] | 0 of 18 |

With the guards the procedure returns the shipped gate (GT masks) in 20 of 21 folds at T0 and all 21 folds at T2 (all items) and 17 of 18 folds at T0 (20 mL and above). Without the guards its LOCO score is 8.5 [5.1, 14.8] at T0, 9.9 [6.4, 12.5] at T2 and 11.5 [9.3, 16.1] at T6 (all items), 6.8 [4.5, 11.6], 8.4 [6.0, 11.9] and 9.3 [7.0, 13.9] for 20 mL and above; none of these is below plain plane closing with an interval that excludes 0 (the paired differences all include 0).

## 5. Part (b): the carve margin and the vote fraction (F5; A4 (b) and A6)

Sources: `tables/f5_effect.csv`, `docs/VOL_DIAL.md`

* **What F5 is.** The two carve knobs of the shipped pipeline: the carve margin max(1 mm, margin factor x the scan's noise estimate sigma_hat) (A6) and the vote threshold `min_votes` = max(2, ceil(vote fraction x number of frames)) (`docs/VOL_DIAL.md` section 0.6); the stock margin factor is 1 and the stock vote fraction 0.05. Votes: at T2 (32 frames) 2 / 2 / 4 for the vote fractions 0 / 0.05 / 0.10, at T6 (64 frames) 2 / 4 / 7 (`docs/VOL_DIAL.md` section 0.6 and A3). The grid is margin factor {1, 0.75, 0.5, 0.25} x vote fraction {0, 0.05, 0.10}, T2 and T6 only (F5 was not run at T0).
* **What the tables are.** `tables/f5_effect.csv` (the full table also has the forced carve and the population of 20 mL and above; the same table is in `tables/f5_effect.md`): the shipped gate under each knob set, all items (46 items, 21 categories), GT masks, rung B, per sensor, in-sample. "No scales" = hidden scale = shell scale = 1; "scales" = the in-sample best hidden and shell scale on top of that knob set (30 grid points, so the second table of each capture is optimistic and the scales are fitted on the same items).

**T2 (32 frames), no scales**

Source: `tables/f5_effect.csv`. All items, GT masks, rung B, T2, the shipped gate under each knob set (rows with vote fraction 0 and 0.05 are the same cells at T2).

| margin factor | vote fraction | ip / v3b | signed ip / v3b | score [95 %] |
|---|---|---|---|---|
| 1 | 0 | 9.4 / 13.2 | +4.5 / -3.6 | 13.2 [8.9, 21.7] |
| 1 | 0.05 | 9.4 / 13.2 | +4.5 / -3.6 | 13.2 [8.9, 21.7] |
| 1 | 0.10 | 11.2 / 11.5 | +8.7 / +3.8 | 11.5 [10.4, 19.5] |
| 0.75 | 0 | 9.7 / 15.0 | +6.5 / -2.9 | 15.0 [9.3, 21.5] |
| 0.75 | 0.05 | 9.7 / 15.0 | +6.5 / -2.9 | 15.0 [9.3, 21.5] |
| 0.75 | 0.10 | 11.3 / 11.5 | +8.9 / +3.8 | 11.5 [9.2, 20.0] |
| 0.5 | 0 | 9.5 / 17.4 | +8.5 / -2.2 | 17.4 [9.4, 24.2] |
| 0.5 | 0.05 | 9.5 / 17.4 | +8.5 / -2.2 | 17.4 [9.4, 24.2] |
| 0.5 | 0.10 | 12.0 / 11.2 | +9.2 / +4.0 | 12.0 [9.0, 20.2] |
| 0.25 | 0 | 14.9 / 19.8 | +9.6 / -1.2 | 19.8 [13.4, 26.6] |
| 0.25 | 0.05 | 14.9 / 19.8 | +9.6 / -1.2 | 19.8 [13.4, 26.6] |
| 0.25 | 0.10 | 13.6 / 12.6 | +11.8 / +4.5 | 13.6 [10.0, 21.4] |

**T2, with the in-sample best scales on top**

Source: `tables/f5_effect.csv`. All items, GT masks, rung B, T2, in-sample best hidden and shell scale per knob set.

| margin factor | vote fraction | best hidden scale, shell scale | ip / v3b | signed ip / v3b | score [95 %] | scale edges |
|---|---|---|---|---|---|---|
| 1 | 0 | 1.5, 1 | 10.0 / 11.3 | +1.3 / -6.8 | 11.3 [9.9, 22.2] | hidden scale 1.5 (grid edge) |
| 1 | 0.05 | 1.5, 1 | 10.0 / 11.3 | +1.3 / -6.8 | 11.3 [9.9, 22.2] | hidden scale 1.5 (grid edge) |
| 1 | 0.10 | 1, 1 | 11.2 / 11.5 | +8.7 / +3.8 | 11.5 [10.4, 19.5] |  |
| 0.75 | 0 | 1, 0.5 | 10.0 / 12.2 | +2.4 / -6.5 | 12.2 [9.1, 25.1] |  |
| 0.75 | 0.05 | 1, 0.5 | 10.0 / 12.2 | +2.4 / -6.5 | 12.2 [9.1, 25.1] |  |
| 0.75 | 0.10 | 1.5, 2 | 9.7 / 11.0 | +8.5 / +3.7 | 11.0 [9.1, 17.4] | hidden scale 1.5 (grid edge); shell scale 2 (grid edge) |
| 0.5 | 0 | 0, 0 | 9.8 / 12.6 | -0.3 / -11.3 | 12.6 [9.9, 28.3] | hidden scale 0 (grid edge); shell scale 0 (grid edge) |
| 0.5 | 0.05 | 0, 0 | 9.8 / 12.6 | -0.3 / -11.3 | 12.6 [9.9, 28.3] | hidden scale 0 (grid edge); shell scale 0 (grid edge) |
| 0.5 | 0.10 | 0.75, 0.5 | 11.9 / 11.0 | +8.5 / +3.0 | 11.9 [9.1, 20.6] |  |
| 0.25 | 0 | 0.5, 0.5 | 10.3 / 12.7 | +4.7 / -4.7 | 12.7 [9.6, 24.1] |  |
| 0.25 | 0.05 | 0.5, 0.5 | 10.3 / 12.7 | +4.7 / -4.7 | 12.7 [9.6, 24.1] |  |
| 0.25 | 0.10 | 0.75, 0.5 | 11.3 / 11.1 | +8.6 / +2.6 | 11.3 [9.1, 20.6] |  |

**T6 (64 frames), no scales**

Source: `tables/f5_effect.csv`. All items, GT masks, rung B, T6, the shipped gate under each knob set.

| margin factor | vote fraction | ip / v3b | signed ip / v3b | score [95 %] |
|---|---|---|---|---|
| 1 | 0 | 7.8 / 15.6 | -0.2 / -2.8 | 15.6 [12.2, 22.7] |
| 1 | 0.05 | 7.0 / 10.7 | -0.1 / -1.2 | 10.7 [7.9, 16.9] |
| 1 | 0.10 | 7.1 / 11.0 | +1.0 / +1.2 | 11.0 [6.6, 17.5] |
| 0.75 | 0 | 8.7 / 18.8 | +2.5 / -2.8 | 18.8 [13.3, 31.3] |
| 0.75 | 0.05 | 7.0 / 13.7 | +1.4 / +0.8 | 13.7 [8.0, 22.3] |
| 0.75 | 0.10 | 7.4 / 10.8 | +1.7 / +1.7 | 10.8 [8.0, 20.2] |
| 0.5 | 0 | 8.1 / 20.8 | +4.0 / -1.2 | 20.8 [12.0, 31.8] |
| 0.5 | 0.05 | 7.7 / 17.0 | +3.9 / +1.6 | 17.0 [8.0, 26.1] |
| 0.5 | 0.10 | 7.5 / 13.5 | +2.2 / +1.9 | 13.5 [8.0, 19.4] |
| 0.25 | 0 | 9.2 / 21.8 | +5.9 / -1.6 | 21.8 [8.8, 30.3] |
| 0.25 | 0.05 | 8.4 / 20.7 | +4.6 / +1.9 | 20.7 [8.0, 27.3] |
| 0.25 | 0.10 | 7.0 / 15.1 | +3.5 / +3.4 | 15.1 [8.4, 24.9] |

**T6, with the in-sample best scales on top**

Source: `tables/f5_effect.csv`. All items, GT masks, rung B, T6, in-sample best hidden and shell scale per knob set.

| margin factor | vote fraction | best hidden scale, shell scale | ip / v3b | signed ip / v3b | score [95 %] | scale edges |
|---|---|---|---|---|---|---|
| 1 | 0 | 0.25, 0.5 | 8.1 / 12.3 | -2.6 / -6.3 | 12.3 [7.9, 19.6] |  |
| 1 | 0.05 | 0.25, 0 | 7.7 / 8.1 | -2.9 / -3.4 | 8.1 [6.4, 13.9] | shell scale 0 (grid edge) |
| 1 | 0.10 | 1.5, 2 | 6.4 / 9.1 | -1.0 / -0.2 | 9.1 [5.9, 17.2] | hidden scale 1.5 (grid edge); shell scale 2 (grid edge) |
| 0.75 | 0 | 0.25, 0.5 | 8.3 / 13.4 | -0.6 / -5.9 | 13.4 [8.0, 19.6] |  |
| 0.75 | 0.05 | 1, 0.5 | 7.6 / 8.6 | -1.7 / -3.1 | 8.6 [7.1, 16.5] |  |
| 0.75 | 0.10 | 1.5, 0.5 | 6.8 / 9.2 | -0.4 / -1.8 | 9.2 [6.7, 18.2] | hidden scale 1.5 (grid edge) |
| 0.5 | 0 | 0, 0.5 | 8.1 / 13.5 | -0.4 / -4.7 | 13.5 [8.0, 23.0] | hidden scale 0 (grid edge) |
| 0.5 | 0.05 | 1, 0.5 | 8.6 / 10.4 | -1.9 / -3.1 | 10.4 [7.4, 17.9] |  |
| 0.5 | 0.10 | 0.25, 0 | 7.2 / 8.5 | -0.7 / -1.8 | 8.5 [6.5, 17.3] | shell scale 0 (grid edge) |
| 0.25 | 0 | 0, 0.5 | 8.7 / 18.3 | -1.1 / -8.0 | 18.3 [8.7, 27.6] | hidden scale 0 (grid edge) |
| 0.25 | 0.05 | 0.25, 0.5 | 7.4 / 11.2 | -0.4 / -2.8 | 11.2 [7.9, 20.2] |  |
| 0.25 | 0.10 | 1.5, 0.5 | 7.1 / 8.5 | -2.4 / -3.2 | 8.5 [6.1, 18.0] | hidden scale 1.5 (grid edge) |

### 5.1 What it does, per sensor (all items, GT masks; medians in the tables above; no paired interval between knob sets)

Source: `tables/f5_effect.csv`

* **Margin factor, at the stock vote fraction 0.05** (point estimates; the score intervals of the knob sets overlap). v3b: the median is higher for a lower factor, from 1 to 0.25, at T2 from 13.2 to 19.8 (15.0 and 17.4 at 0.75 and 0.5) and at T6 from 10.7 to 20.7 (13.7 and 17.0). ip: at T2 the median is 9.4, 9.7 and 9.5 at the factors 1, 0.75 and 0.5 and 14.9 at 0.25; at T6 it is 7.0, 7.0, 7.7 and 8.4. The signed medians move up as the factor falls: at T6 ip -0.1, +1.4, +3.9, +4.6 and v3b -1.2, +0.8, +1.6, +1.9; at T2 v3b -3.6, -2.9, -2.2, -1.2. The factor 0.25 added by A6 has the highest v3b median of the margin factors at every vote fraction at both captures (T6: 21.8, 20.7 and 15.1 at the vote fractions 0, 0.05 and 0.10; T2: 19.8 at 0 and 0.05, 12.6 at 0.10, which is above the 11.5 of the stock margin).
* **Vote fraction.** At T6 and the stock margin: v3b 15.6 at 2 votes (vote fraction 0), 10.7 at 4 votes (0.05, stock) and 11.0 at 7 votes (0.10); ip 7.8, 7.0 and 7.1. At smaller margins a higher vote fraction goes with a lower v3b median (T6, v3b: 18.8, 13.7 and 10.8 at the factor 0.75 for the vote fractions 0, 0.05 and 0.10; 20.8, 17.0 and 13.5 at 0.5; 21.8, 20.7 and 15.1 at 0.25). At T2 (4 votes at the fraction 0.10, the only vote level different from the stock one) the stock margin gives v3b 11.5 (13.2 at the stock vote fraction) and ip 11.2 (9.4), and the signed medians are +8.7 / +3.8 (ip / v3b; against +4.5 / -3.6 at the stock vote fraction).
* **With the in-sample scales on top.** At T6 the lowest score is the stock margin and votes with hidden scale 0.25 and shell scale 0 (8.1 [6.4, 13.9]), which is the F3 x F4 optimum without any F5 change; at the stock vote fraction the scores still rise as the margin falls (8.1, 8.6, 10.4, 11.2 for the factors 1, 0.75, 0.5, 0.25), at vote fraction 0.10 they do not (9.1, 9.2, 8.5, 8.5), and the sets with vote fraction 0 are at 12.3 to 18.3 (point estimates; the intervals overlap). The best non-stock F5 sets at T6 are 8.5 [6.5, 17.3] (factor 0.5, vote 0.10), 8.5 [6.1, 18.0] (0.25, 0.10) and 8.6 [7.1, 16.5] (0.75, 0.05). At T2 every set with scales lands at 11.0 to 12.7 with overlapping intervals (stock margin and votes with hidden scale 1.5: 11.3 [9.9, 22.2]; the lowest, 11.0 [9.1, 17.4], is factor 0.75 with vote 0.10 and both scales at their grid edge).
* **The two sensors want different settings in three of the four family-capture pairs** (all items, in-sample, `tables/by_sensor.csv`; not for F5 alone at T6, where both pick the stock set):

Source: `tables/by_sensor.csv`. All items, GT masks, rung B, T2 and T6, in-sample: the best setting of each family judged by one sensor's median alone, against the best setting by the larger of the two sensors' medians.

| capture | family | sensor | best setting for this sensor alone (in-sample) | median (%) | best setting of the family by the worse sensor |
|---|---|---|---|---|---|
| T2 | F5 margin x votes | ip | stock\|stock | 9.4 | stock\|vf0.1 |
| T2 | F5 margin x votes | v3b | stock\|mk0.75_vf0.1 | 11.5 | stock\|vf0.1 |
| T2 | F5 x F3 x F4 | ip | stock\|hs0.5_ss0_mk0.25_vf0.1 | 7.5 | stock\|hs1.5_ss2_mk0.75_vf0.1 |
| T2 | F5 x F3 x F4 | v3b | stock\|ss1.5_mk0.75_vf0.1 | 10.5 | stock\|hs1.5_ss2_mk0.75_vf0.1 |
| T6 | F5 margin x votes | ip | stock\|stock | 7.0 | stock\|stock |
| T6 | F5 margin x votes | v3b | stock\|stock | 10.7 | stock\|stock |
| T6 | F5 x F3 x F4 | ip | stock\|hs0.75_ss1.5_vf0.1 | 6.0 | stock\|hs0.25_ss0 |
| T6 | F5 x F3 x F4 | v3b | stock\|hs0.25_ss0 | 8.1 | stock\|hs0.25_ss0 |

The score is the larger of the two sensors' medians, which at T2 and T6 is the v3b one for the best settings of these families (`tables/families_best.csv`); the setting that is best for v3b alone can have a larger ip median, so the best setting by the rule is not always the v3b optimum (F5 x F3 x F4 at T2: `stock|ss1.5_mk0.75_vf0.1` has the v3b median 10.5 and the ip median 12.4, `tables/grids.csv`).

### 5.2 The best F5 settings by the rule of section 0.7 (LOCO and in-sample)

Source: `tables/families_best.csv`. GT masks, rung B, F5 alone and F5 x F3 x F4 (the shipped gate with the knobs).

* **All items.** F5 alone at T2: vote 0.10 at the stock margin (1 changed constant; in-sample 11.5 [10.4, 19.5], LOCO 11.7 [10.4, 20.0]); LOCO difference to the shipped gate -1.4 [-6.0, +3.8] (the interval includes 0) and to plain plane closing +4.0 [+0.6, +10.0] * (worse). F5 alone at T6: the stock set itself (0 changed constants, chosen in 19 of 21 folds; LOCO 11.3 [8.0, 16.9], +1.8 [-3.8, +6.9] against plane closing). F5 x F3 x F4 at T2: margin factor 0.75, vote 0.10, hidden scale 1.5, shell scale 2 (4 changed constants; in-sample 11.0 [9.1, 17.4], LOCO 16.7 [12.3, 22.3], +9.0 [+3.4, +14.0] * against plane closing); at T6 stock margin and votes with hidden 0.25 and shell 0 (in-sample 8.1 [6.4, 13.9], LOCO 9.5 [6.6, 15.5], +0.0 [-6.4, +5.1] against plane closing).
* **20 mL and above.** F5 alone at T2: margin factor 0.75 with vote 0.10 (in-sample 10.3 [7.9, 16.5], LOCO 11.8 [9.3, 16.6], +4.9 [+0.7, +8.2] * against plane closing, worse); at T6 vote 0.10 at the stock margin (in-sample 9.4 [5.0, 17.1], LOCO 10.9 [6.6, 17.1]). F5 x F3 x F4 at T2: margin factor 0.5, hidden 0.5, shell 0 (in-sample 8.3 [7.1, 20.1], LOCO 9.4 [7.1, 14.9]); at T6 hidden 0.5, shell 0 (in-sample 7.0 [5.9, 13.9], LOCO 8.5 [6.7, 13.9]).

### 5.3 The carves that removed the whole item

Source: `tables/zero_carve_rows.csv`. All 46 DEV scenes, GT masks, rung B, T6, v3b. With a small margin or a low vote fraction the carve can remove the whole item: 7 rows have volume 0 and no budget row, all at T6 on v3b: the edamame s998036 (true volume 4.9 mL) under five knob sets (four F5 sets and the combined verification set `hs0.5_ss1.5_mk0.75_vf0`, which covers 16 scenes and enters no F5 score), the asparagus s998004 (7.3 mL) and the broccoli s998015 (23.7 mL) under margin factor 0.25 with vote fraction 0; six of the seven rows belong to F5 sets. The shipped function `carve_shell_model_ml` returns a non-positive carved volume unchanged (`pipeline/foodscan/volume.py`; commit `951795b0`), so the hidden x shell volume of such a row is its stored volume (0 mL) for every scale, and a volume of 0 is an APE of 100 % in the scores of those six rows' F5 sets; plane closing of the same cells is not zero (last columns).

| knob set | capture | sensor | scene | category | true volume (mL) | shipped gate under the knob set (mL) | plane closing (mL) | envelope (mL) |
|---|---|---|---|---|---|---|---|---|
| hs0.5_ss1.5_mk0.75_vf0 | T6 | v3b | s998036 | edamame | 4.9 | 0.0 | 1.4 | 2.0 |
| mk0.25 | T6 | v3b | s998036 | edamame | 4.9 | 0.0 | 1.4 | 2.0 |
| mk0.25_vf0 | T6 | v3b | s998004 | asparagus | 7.3 | 0.0 | 6.1 | 7.6 |
| mk0.25_vf0 | T6 | v3b | s998015 | broccoli | 23.7 | 0.0 | 3.0 | 5.9 |
| mk0.25_vf0 | T6 | v3b | s998036 | edamame | 4.9 | 0.0 | 1.4 | 2.0 |
| mk0.5_vf0 | T6 | v3b | s998036 | edamame | 4.9 | 0.0 | 1.4 | 2.0 |
| mk0.75_vf0 | T6 | v3b | s998036 | edamame | 4.9 | 0.0 | 1.4 | 2.0 |

### 5.4 The 1 mm floor of the margin

Source: `tables/margin_floor.csv`. All 46 scenes, GT masks, rung B, T2 and T6; per capture and sensor, the share of the 46 scans whose margin factor x noise estimate sigma_hat is below the 1 mm floor (so that the margin is the floor), and the spread of sigma_hat in mm.

| capture | sensor | margin factor | share of scans with factor x sigma_hat below the 1 mm floor | sigma_hat median (mm) | sigma_hat min (mm) | sigma_hat max (mm) |
|---|---|---|---|---|---|---|
| T2 | ip | 1 | 0.00 | 3.2 | 1.5 | 12.5 |
| T2 | ip | 0.75 | 0.00 | 3.2 | 1.5 | 12.5 |
| T2 | ip | 0.5 | 0.15 | 3.2 | 1.5 | 12.5 |
| T2 | ip | 0.25 | 0.76 | 3.2 | 1.5 | 12.5 |
| T2 | v3b | 1 | 0.00 | 3.2 | 1.5 | 13.2 |
| T2 | v3b | 0.75 | 0.00 | 3.2 | 1.5 | 13.2 |
| T2 | v3b | 0.5 | 0.13 | 3.2 | 1.5 | 13.2 |
| T2 | v3b | 0.25 | 0.61 | 3.2 | 1.5 | 13.2 |
| T6 | ip | 1 | 0.00 | 4.1 | 2.3 | 17.1 |
| T6 | ip | 0.75 | 0.00 | 4.1 | 2.3 | 17.1 |
| T6 | ip | 0.5 | 0.00 | 4.1 | 2.3 | 17.1 |
| T6 | ip | 0.25 | 0.46 | 4.1 | 2.3 | 17.1 |
| T6 | v3b | 1 | 0.00 | 7.7 | 2.4 | 16.3 |
| T6 | v3b | 0.75 | 0.00 | 7.7 | 2.4 | 16.3 |
| T6 | v3b | 0.5 | 0.00 | 7.7 | 2.4 | 16.3 |
| T6 | v3b | 0.25 | 0.24 | 7.7 | 2.4 | 16.3 |

At the factor 0.25 the margin is the 1 mm floor (all 46 scenes, GT masks) for 0.61 to 0.76 of the scans at T2 and for 0.46 (ip) and 0.24 (v3b) at T6; at the factor 0.5 for 0.15 (ip) and 0.13 (v3b) at T2 and for none at T6; at the factors 1 and 0.75 for none (the floor does not bind at those two factors). At the factors 1 and 0.75 the margin is therefore factor x sigma_hat for every scan, with a median sigma_hat of 3.2 mm at T2 (both sensors) and 4.1 mm (ip) / 7.7 mm (v3b) at T6.

### 5.5 Guard G3 for the F5 knob sets (hidden = shell = 1)

Source: `tables/g3_f5_sets.csv`. The four real cells under each F5 knob set (the forced carve gives the same numbers as the shipped gate on these cells), APE in % against the weighed truth (a handbook density, not a measured volume).

| F5 knob set | scan A kiwi (APE %) | scan A sweet potato (APE %) | scan B sweet potato (APE %) | scan B kiwi (APE %) | worst excess over the gate (points) | G3 (limit 2 points) |
|---|---|---|---|---|---|---|
| vf0 | 3.4 | 9.1 | 2.1 | 2.4 | 6.75 | no |
| vf0.1 | 14.1 | 6.1 | 0.5 | 0.5 | 4.95 | no |
| mk0.75_vf0 | 2.8 | 8.7 | 1.0 | 4.6 | 6.34 | no |
| mk0.75 | 9.4 | 2.7 | 0.9 | 0.9 | 0.38 | yes |
| mk0.75_vf0.1 | 14.0 | 6.2 | 0.4 | 0.5 | 4.78 | no |
| mk0.5_vf0 | 2.5 | 8.6 | 1.5 | 6.0 | 6.21 | no |
| mk0.5 | 9.9 | 3.1 | 0.4 | 2.9 | 2.36 | no |
| mk0.5_vf0.1 | 14.3 | 6.4 | 0.1 | 1.5 | 5.08 | no |
| mk0.25_vf0 | 2.4 | 8.3 | 2.9 | 7.2 | 6.73 | no |
| mk0.25 | 10.3 | 3.1 | 2.4 | 4.7 | 4.22 | no |
| mk0.25_vf0.1 | 14.3 | 6.5 | 1.6 | 3.5 | 5.14 | no |
| shipped gate (stock set) | 9.2 | 2.4 | 1.3 | 0.5 |  |  |

Only the stock set and (margin factor 0.75, vote fraction 0.05, the stock fraction of `docs/VOL_DIAL.md` A4 (b)) pass G3 (worst excess over the gate 0.38 points for the latter). Every set with vote fraction 0 fails (worst excess 6.2 to 6.7 points: the sweet potato of scan A goes from 2.4 % to 8.3 to 9.1 %), every set with vote fraction 0.10 fails (4.8 to 5.1: the kiwi of scan A goes from 9.2 % to 14.0 to 14.3 %), and the factors 0.5 and 0.25 at vote 0.05 fail (2.4 and 4.2).

## 6. Part (c): the short list with the chain's own SAM masks

Sources: `tables/sam_shortlist.csv`, `tables/ranked_all.csv`

`tables/sam_shortlist.csv` has, for every capture and for all items and 20 mL and above, the first three candidates of the rule of section 0.7 (in-sample, with and without G1 and G2 as admissibility, GT masks) and the shipped gate, scored on the SAM-mask rows. The setting is the one chosen with GT masks and is scored on the SAM-mask rows as it is (not refitted; the offline families refitted on SAM-mask rows are the `masks = sam` rows of `tables/families_best.csv`). The F5 sets that the short lists needed got SAM-mask cells (vote fraction 0 at T2; margin 0.5 with vote 0.10, margin 0.75 and vote 0.10 at the stock margin at T6; batch r2a_sam, `inputs_sam/sam_needed.json`). The SAM-mask scores are those of fixed settings (chosen with GT masks, not refitted), so they have no leave-one-category-out version; the column `same setting, GT masks, in-sample` is the same setting's in-sample score with GT masks on the same items.

* **Plain plane closing with SAM masks** (`tables/ranked_all.csv`, columns `sam_*`, all items): 7.9 [3.8, 13.4] at T0 (7.7 with GT masks), 8.4 [7.1, 14.3] at T2 (7.7) and 13.5 [8.7, 18.3] at T6 (9.5); for 20 mL and above 7.8 [3.5, 12.5], 7.7 [6.5, 12.3] and 12.8 [8.4, 18.3]. The shipped gate with SAM masks scores 18.2 [11.2, 23.9], 14.5 [10.8, 26.2] and 20.0 [11.5, 27.4] (16.1, 13.2 and 10.7 with GT masks; all items). The scores with the two mask sources are not compared by a paired interval (the intervals overlap at every capture).
* **Plane closing against the shipped gate with SAM masks** (all items, T0 / T2 / T6): -10.3 [-14.3, -3.2] *, -6.1 [-16.7, -1.7] * and -6.5 [-14.1, +4.2]; for 20 mL and above -7.5 [-12.9, -2.1] *, -3.7 [-10.4, -0.1] * and -8.5 [-15.7, +4.8].
* **Carving at T6 with SAM masks** scores 12.8 to 16.8 for the six short-listed settings (all items; the shipped gate 20.0 [11.5, 27.4]): the first guarded candidates 16.2 [10.2, 24.6] (`stock|hs0.25_ss0_mk0.5_vf0.1`, GT masks in-sample 8.5), 12.8 [10.6, 17.1] (`blend|w0.75`, 9.1) and 16.7 [10.3, 20.2] (`stock|hs1.5_ss2_vf0.1`, 9.1), and the first unguarded ones 15.2 [11.5, 28.8] (`stock|hs0.25_ss0`, 8.1), 15.8 [12.6, 29.7] (`stock|ss0.5`, 8.6) and 16.8 [11.3, 31.6] (`stock|ss0.5_mk0.75`, 8.6). Their paired differences to the shipped gate with SAM masks (-3.8 [-8.1, +1.8], -7.1 [-12.6, +2.2], -3.3 [-9.0, +1.9], -4.8 [-8.2, +3.3], -4.2 [-7.3, +4.5], -3.1 [-6.3, +6.2]) and to plane closing with SAM masks (13.5; +2.7 [-5.6, +10.2], -0.7 [-3.9, +3.2], +3.2 [-4.9, +9.0], +1.7 [-4.1, +15.7], +2.3 [-3.8, +17.1], +3.3 [-3.6, +18.0]) all include 0; the signed medians are negative on both sensors (for example -3.9 / -7.5 for the first guarded candidate); the larger of the two medians is the v3b one for the five carve-based settings and the ip one for the blend (12.8 against 11.1).
* **20 mL and above, T6, SAM masks:** the three guarded candidates (`stock|hs1.5_vf0.1`, `stock|hs1.5_ss0.5_vf0.1`, `stock|hs1.5_ss1.5_vf0.1`) score 15.6 [8.4, 22.4], 14.7 [8.4, 23.0] and 15.8 [8.4, 21.1] against the shipped gate's 21.4 [9.7, 29.5]; the paired differences to the gate (-5.8 [-9.6, +0.0], -6.7 [-9.9, +0.0], -5.5 [-9.9, +0.0]) have an upper end of exactly 0.0, so the intervals include 0 and the text does not call them better; plain plane closing scores 12.8 [8.4, 18.3] for them.
* **At T2 the F5 setting the short list needed** (vote fraction 0 with hidden scale 1.5, 20 mL and above, the same cells as the stock vote fraction) scores 10.7 [9.0, 16.1] with SAM masks (9.9 with GT masks, in-sample) against 7.7 [6.5, 12.3] for plain plane closing.
* **Ranking by mask source.** With GT masks no carve-based setting at T6 is separated from plane closing (every interval includes 0, section 3.4); with SAM masks the point estimates of the five carve-based settings are above that of plane closing (13.5 for all items) and the blend with weight 0.75 is below it (12.8, -0.7 [-3.9, +3.2]); every paired interval to plane closing includes 0. For all items at T0 and T2 plane closing has the lowest point estimate among the rows of the lists with SAM masks, and with GT masks among the LOCO rows of section 3.2 (the in-sample scores of section 3.1 are lower for the blend at T0 and the F9 setting at T2); for 20 mL and above at T0 with SAM masks the blend with weight 0.75 has 7.2 [4.9, 14.5] against 7.8 [3.5, 12.5] for plane closing (-0.6 [-2.8, +3.0], the interval includes 0). **Nothing reaches 5 % with SAM masks:** the lowest SAM-mask score of a short list is 7.2 [4.9, 14.5] (the log blend with weight 0.75 at T0, 20 mL and above; plain plane closing scores 7.8 [3.5, 12.5] there; the same blend for all items scores 8.1 [5.4, 15.4]).

Source: `tables/sam_shortlist.csv`. All items (46 items), SAM masks, rung B, T0 / T2 / T6 and the three two-scan pairs (GT masks only in the column `same setting, GT masks, in-sample`):

| capture | configuration | rule of 0.7 (in-sample, GT masks) | const | SAM score [95 %] | ip / v3b | signed ip / v3b | vs shipped gate (SAM) | vs plane closing (SAM) | same setting, GT masks, in-sample | G1 / G2 (in-sample, SAM rows) |
|---|---|---|---|---|---|---|---|---|---|---|
| T0 | blend\|w0.75 | unguarded #1 | 2 | 8.1 [5.4, 15.4] | 8.1 / 5.7 | +3.0 / +3.2 | -10.1 [-12.8, -4.1] * | +0.2 [-2.5, +3.7] | 7.0 | no / yes |
| T0 | plane\|stock | unguarded #2 | 1 | 7.9 [3.8, 13.4] | 7.9 / 5.6 | -0.2 / +0.4 | -10.3 [-14.3, -3.2] * | +0.0 [+0.0, +0.0] | 7.7 | yes / yes |
| T0 | plane\|uk0.75 | unguarded #3 | 2 | 7.9 [5.8, 17.1] | 7.9 / 7.5 | +4.4 / +5.8 | -10.3 [-12.2, -4.0] * | +0.0 [-2.4, +4.7] | 7.9 | no / yes |
| T0 | stock\|stock | reference | 0 | 18.2 [11.2, 23.9] | 18.2 / 13.6 | +12.5 / +10.4 | +0.0 [+0.0, +0.0] | +10.3 [+3.2, +14.3] * | 16.1 | no / yes |
| T2 | plane\|uk0.75 | unguarded #1 | 2 | 8.8 [5.2, 12.8] | 8.8 / 6.2 | +1.8 / -0.4 | -5.7 [-17.2, -2.1] * | +0.4 [-3.0, +2.7] | 7.2 | yes / no |
| T2 | plane\|stock | unguarded #2 | 1 | 8.4 [7.1, 14.3] | 8.4 / 7.4 | -3.1 / -4.4 | -6.1 [-16.7, -1.7] * | +0.0 [+0.0, +0.0] | 7.7 | no / no |
| T2 | plane\|uk0.5 | unguarded #3 | 2 | 8.6 [7.2, 14.8] | 8.6 / 8.5 | +7.0 / +3.8 | -5.9 [-16.0, -1.0] * | +0.2 [-3.8, +4.7] | 8.3 | no / yes |
| T2 | stock\|stock | reference | 0 | 14.5 [10.8, 26.2] | 13.6 / 14.5 | +4.2 / -2.9 | +0.0 [+0.0, +0.0] | +6.1 [+1.7, +16.7] * | 13.2 | no / yes |
| T6 | stock\|hs0.25_ss0_mk0.5_vf0.1 | guarded #1 | 4 | 16.2 [10.2, 24.6] | 9.0 / 16.2 | -3.9 / -7.5 | -3.8 [-8.1, +1.8] | +2.7 [-5.6, +10.2] | 8.5 | no / yes |
| T6 | blend\|w0.75 | guarded #2 | 2 | 12.8 [10.6, 17.1] | 12.8 / 11.1 | -9.3 / -6.7 | -7.1 [-12.6, +2.2] | -0.7 [-3.9, +3.2] | 9.1 | no / no |
| T6 | stock\|hs1.5_ss2_vf0.1 | guarded #3 | 3 | 16.7 [10.3, 20.2] | 9.8 / 16.7 | -4.5 / -6.7 | -3.3 [-9.0, +1.9] | +3.2 [-4.9, +9.0] | 9.1 | no / yes |
| T6 | stock\|hs0.25_ss0 | unguarded #1 | 2 | 15.2 [11.5, 28.8] | 10.3 / 15.2 | -6.6 / -8.2 | -4.8 [-8.2, +3.3] | +1.7 [-4.1, +15.7] | 8.1 | no / yes |
| T6 | stock\|ss0.5 | unguarded #2 | 1 | 15.8 [12.6, 29.7] | 10.5 / 15.8 | -7.6 / -9.5 | -4.2 [-7.3, +4.5] | +2.3 [-3.8, +17.1] | 8.6 | no / yes |
| T6 | stock\|ss0.5_mk0.75 | unguarded #3 | 2 | 16.8 [11.3, 31.6] | 10.7 / 16.8 | -8.0 / -8.1 | -3.1 [-6.3, +6.2] | +3.3 [-3.6, +18.0] | 8.6 | no / yes |
| T6 | stock\|stock | reference | 0 | 20.0 [11.5, 27.4] | 9.7 / 20.0 | -3.8 / -6.9 | +0.0 [+0.0, +0.0] | +6.5 [-4.2, +14.1] | 10.7 | no / yes |
| T0plane+T6carve | stock\|stock | guarded #1 | 0 | 20.0 [11.5, 27.4] | 9.7 / 20.0 | -3.8 / -6.9 | +0.0 [+0.0, +0.0] | first: +12.1 [+1.2, +20.0] * / later: +6.5 [-4.2, +14.1] | 10.7 | no / yes |
| T0plane+T6carve | T0plane+T6carve\|w1 | unguarded #1 | 1 | 7.9 [3.8, 13.4] | 7.9 / 5.6 | -0.2 / +0.4 | -12.1 [-20.0, -1.2] * | first: +0.0 [+0.0, +0.0] / later: -5.6 [-10.4, +1.3] | 7.7 | yes / no |
| T0plane+T6carve | T0plane+T6carve\|w0.75 | unguarded #2 | 2 | 9.7 [6.3, 13.7] | 9.7 / 5.8 | -1.1 / -1.0 | -10.2 [-17.9, -0.9] * | first: +1.8 [-1.6, +4.0] / later: -3.8 [-8.7, +2.0] | 8.4 | yes / no |
| T0plane+T6carve | T0plane+T6carve\|w0.5 | unguarded #3 | 2 | 12.8 [9.8, 16.1] | 11.0 / 12.8 | -1.0 / -2.0 | -7.1 [-12.7, +0.1] | first: +4.9 [-0.6, +8.8] / later: -0.6 [-6.7, +4.6] | 9.6 | no / no |
| T0plane+T6gate | T0plane+T6gate\|w0.5 | guarded #1 | 2 | 12.8 [6.7, 16.1] | 10.2 / 12.8 | -2.3 / -4.1 | -7.1 [-13.3, -0.7] * | first: +4.9 [-1.4, +8.7] / later: -0.6 [-7.4, +4.6] | 6.8 | no / yes |
| T0plane+T6gate | T0plane+T6gate\|w0.25 | guarded #2 | 2 | 16.9 [10.5, 19.7] | 8.1 / 16.9 | -2.8 / -5.7 | -3.0 [-7.4, +0.9] | first: +9.0 [+0.2, +14.1] * / later: +3.4 [-5.5, +9.1] | 10.1 | no / yes |
| T0plane+T6gate | stock\|stock | guarded #3 | 0 | 20.0 [11.5, 27.4] | 9.7 / 20.0 | -3.8 / -6.9 | +0.0 [+0.0, +0.0] | first: +12.1 [+1.2, +20.0] * / later: +6.5 [-4.2, +14.1] | 10.7 | no / yes |
| T0plane+T6gate | T0plane+T6gate\|w0.75 | unguarded #2 | 2 | 9.4 [5.3, 12.8] | 9.4 / 5.3 | -2.3 / -2.2 | -10.5 [-18.5, -2.2] * | first: +1.5 [-2.8, +3.2] / later: -4.1 [-9.6, +0.6] | 7.2 | no / yes |
| T0plane+T6gate | T0plane+T6gate\|w1 | unguarded #3 | 1 | 7.9 [3.8, 13.4] | 7.9 / 5.6 | -0.2 / +0.4 | -12.1 [-20.0, -1.2] * | first: +0.0 [+0.0, +0.0] / later: -5.6 [-10.4, +1.3] | 7.7 | yes / no |
| T0plane+T2plane | T0plane+T2plane\|w0 | unguarded #1 | 1 | 8.4 [7.1, 14.3] | 8.4 / 7.4 | -3.1 / -4.4 | -6.1 [-16.7, -1.7] * | first: +0.5 [-3.1, +3.9] / later: +0.0 [+0.0, +0.0] | 7.7 | no / no |
| T0plane+T2plane | T0plane+T2plane\|w1 | unguarded #2 | 1 | 7.9 [3.8, 13.4] | 7.9 / 5.6 | -0.2 / +0.4 | -6.6 [-17.0, -2.3] * | first: +0.0 [+0.0, +0.0] / later: -0.5 [-3.9, +3.1] | 7.7 | yes / yes |
| T0plane+T2plane | T0plane+T2plane\|w0.25 | unguarded #3 | 2 | 9.2 [6.0, 12.5] | 9.2 / 6.4 | -2.4 / -3.9 | -5.3 [-17.2, -1.9] * | first: +1.3 [-2.9, +2.8] / later: +0.8 [-2.3, +1.2] | 7.9 | no / no |
| T0plane+T2plane | stock\|stock | reference | 0 | 14.5 [10.8, 26.2] | 13.6 / 14.5 | +4.2 / -2.9 | +0.0 [+0.0, +0.0] | first: +6.6 [+2.3, +17.0] * / later: +6.1 [+1.7, +16.7] * | 13.2 | no / yes |

Source: `tables/sam_shortlist.csv`. 20 mL and above (37 items), SAM masks, rung B, T0 / T2 / T6 and the three two-scan pairs:

| capture | configuration | rule of 0.7 (in-sample, GT masks) | const | SAM score [95 %] | ip / v3b | signed ip / v3b | vs shipped gate (SAM) | vs plane closing (SAM) | same setting, GT masks, in-sample | G1 / G2 (in-sample, SAM rows) |
|---|---|---|---|---|---|---|---|---|---|---|
| T0 | plane\|stock | unguarded #1 | 1 | 7.8 [3.5, 12.5] | 7.8 / 4.8 | -0.2 / +0.7 | -7.5 [-12.9, -2.1] * | +0.0 [+0.0, +0.0] | 5.9 | yes / yes |
| T0 | blend\|w0.75 | unguarded #2 | 2 | 7.2 [4.9, 14.5] | 7.2 / 5.6 | +2.2 / +3.7 | -8.1 [-11.7, -3.1] * | -0.6 [-2.8, +3.0] | 5.9 | no / yes |
| T0 | plane\|uk0.75 | unguarded #3 | 2 | 7.7 [5.6, 13.6] | 7.7 / 7.2 | +4.3 / +5.9 | -7.6 [-10.8, -3.2] * | -0.1 [-2.5, +4.7] | 7.4 | no / yes |
| T0 | stock\|stock | reference | 0 | 15.3 [10.6, 21.5] | 15.3 / 12.6 | +12.7 / +10.6 | +0.0 [+0.0, +0.0] | +7.5 [+2.1, +12.9] * | 12.9 | no / yes |
| T2 | stock\|hs1.5 | guarded #1 | 1 | 10.7 [9.0, 16.1] | 10.7 / 9.5 | -0.3 / -1.1 | -0.7 [-3.8, +1.3] | +3.0 [-0.6, +7.9] | 9.9 | yes / yes |
| T2 | stock\|hs1.5_vf0 | guarded #2 | 2 | 10.7 [9.0, 16.1] | 10.7 / 9.5 | -0.3 / -1.1 | -0.7 [-3.8, +1.3] | +3.0 [-0.6, +7.9] | 9.9 | yes / yes |
| T2 | plane\|uk0.75 | unguarded #1 | 2 | 8.7 [5.0, 12.3] | 8.7 / 5.1 | +1.8 / -0.1 | -2.7 [-10.7, -0.6] * | +1.1 [-2.9, +2.7] | 6.4 | yes / no |
| T2 | plane\|stock | unguarded #2 | 1 | 7.7 [6.5, 12.3] | 7.7 / 6.3 | -3.2 / -4.2 | -3.7 [-10.4, -0.1] * | +0.0 [+0.0, +0.0] | 6.9 | no / no |
| T2 | plane\|uk0.5 | unguarded #3 | 2 | 8.6 [6.2, 12.6] | 8.6 / 8.2 | +4.9 / +4.2 | -2.8 [-10.6, +0.7] | +0.9 [-4.5, +4.6] | 6.8 | no / yes |
| T2 | stock\|stock | reference | 0 | 11.4 [8.4, 19.5] | 10.9 / 11.4 | +4.5 / +0.9 | +0.0 [+0.0, +0.0] | +3.7 [+0.1, +10.4] * | 11.3 | no / yes |
| T6 | stock\|hs1.5_vf0.1 | guarded #1 | 2 | 15.6 [8.4, 22.4] | 7.8 / 15.6 | -3.1 / -2.8 | -5.8 [-9.6, +0.0] | +2.8 [-6.5, +9.1] | 8.0 | no / yes |
| T6 | stock\|hs1.5_ss0.5_vf0.1 | guarded #2 | 3 | 14.7 [8.4, 23.0] | 7.6 / 14.7 | -1.8 / -4.1 | -6.7 [-9.9, +0.0] | +1.9 [-6.3, +9.6] | 7.9 | no / yes |
| T6 | stock\|hs1.5_ss1.5_vf0.1 | guarded #3 | 3 | 15.8 [8.4, 21.1] | 7.9 / 15.8 | -2.8 / -2.2 | -5.5 [-9.9, +0.0] | +3.0 [-6.8, +9.5] | 8.0 | no / yes |
| T6 | stock\|hs0.5_ss0 | unguarded #1 | 2 | 14.1 [8.6, 34.9] | 9.6 / 14.1 | -6.7 / -7.6 | -7.2 [-10.2, +7.1] | +1.3 [-6.4, +21.1] | 7.0 | no / yes |
| T6 | stock\|hs0.25_ss0 | unguarded #2 | 2 | 14.7 [8.4, 34.6] | 10.0 / 14.7 | -4.9 / -6.4 | -6.7 [-9.6, +5.1] | +1.9 [-6.2, +19.4] | 7.2 | no / yes |
| T6 | stock\|ss0.5 | unguarded #3 | 1 | 15.6 [9.6, 32.9] | 9.6 / 15.6 | -6.7 / -6.6 | -5.8 [-8.3, +4.6] | +2.8 [-5.2, +18.8] | 8.0 | no / yes |
| T6 | stock\|stock | reference | 0 | 21.4 [9.7, 29.5] | 8.6 / 21.4 | -2.5 / -4.7 | +0.0 [+0.0, +0.0] | +8.5 [-4.8, +15.7] | 9.8 | no / yes |
| T0plane+T6carve | stock\|stock | guarded #1 | 0 | 21.4 [9.7, 29.5] | 8.6 / 21.4 | -2.5 / -4.7 | +0.0 [+0.0, +0.0] | first: +13.6 [+1.7, +21.5] * / later: +8.5 [-4.8, +15.7] | 9.8 | no / yes |
| T0plane+T6carve | T0plane+T6carve\|w1 | unguarded #1 | 1 | 7.8 [3.5, 12.5] | 7.8 / 4.8 | -0.2 / +0.7 | -13.6 [-21.5, -1.7] * | first: +0.0 [+0.0, +0.0] / later: -5.0 [-11.3, +0.9] | 5.9 | yes / no |
| T0plane+T6carve | T0plane+T6carve\|w0.75 | unguarded #2 | 2 | 9.4 [5.3, 13.2] | 9.4 / 5.3 | -0.4 / -1.4 | -11.9 [-20.1, -0.5] * | first: +1.6 [-1.3, +4.0] / later: -3.4 [-10.0, +2.4] | 7.1 | yes / no |
| T0plane+T6carve | T0plane+T6carve\|w0.5 | unguarded #3 | 2 | 11.1 [9.0, 15.7] | 10.7 / 11.1 | +0.7 / -1.4 | -10.2 [-15.0, +1.1] | first: +3.3 [+0.1, +9.3] * / later: -1.7 [-7.4, +4.5] | 8.8 | yes / no |
| T0plane+T6gate | T0plane+T6gate\|w0.5 | guarded #1 | 2 | 11.1 [5.5, 15.7] | 6.5 / 11.1 | -2.1 / -2.7 | -10.2 [-15.8, -2.3] * | first: +3.3 [-2.2, +9.2] / later: -1.7 [-9.6, +4.5] | 6.0 | no / yes |
| T0plane+T6gate | T0plane+T6gate\|w0.25 | guarded #2 | 2 | 16.7 [7.6, 20.0] | 7.0 / 16.7 | -0.7 / -4.7 | -4.7 [-8.6, -0.1] * | first: +8.9 [-0.2, +14.8] / later: +3.9 [-7.0, +9.7] | 7.3 | no / yes |
| T0plane+T6gate | stock\|stock | guarded #3 | 0 | 21.4 [9.7, 29.5] | 8.6 / 21.4 | -2.5 / -4.7 | +0.0 [+0.0, +0.0] | first: +13.6 [+1.7, +21.5] * / later: +8.5 [-4.8, +15.7] | 9.8 | no / yes |
| T0plane+T6gate | T0plane+T6gate\|w1 | unguarded #1 | 1 | 7.8 [3.5, 12.5] | 7.8 / 4.8 | -0.2 / +0.7 | -13.6 [-21.5, -1.7] * | first: +0.0 [+0.0, +0.0] / later: -5.0 [-11.3, +0.9] | 5.9 | yes / no |
| T0plane+T6gate | T0plane+T6gate\|w0.75 | unguarded #2 | 2 | 7.8 [4.8, 12.8] | 7.8 / 5.3 | -1.7 / -2.2 | -13.5 [-21.1, -1.9] * | first: +0.0 [-2.0, +3.0] / later: -5.0 [-10.4, +0.7] | 5.6 | no / yes |
| T0plane+T2plane | T0plane+T2plane\|w1 | unguarded #1 | 1 | 7.8 [3.5, 12.5] | 7.8 / 4.8 | -0.2 / +0.7 | -3.6 [-11.0, -1.5] * | first: +0.0 [+0.0, +0.0] / later: +0.1 [-4.2, +2.6] | 5.9 | yes / yes |
| T0plane+T2plane | T0plane+T2plane\|w0.25 | unguarded #2 | 2 | 7.8 [5.8, 12.4] | 7.8 / 5.3 | -3.0 / -3.9 | -3.6 [-10.5, -0.2] * | first: +0.0 [-2.4, +3.1] / later: +0.2 [-2.1, +1.3] | 6.6 | no / no |
| T0plane+T2plane | T0plane+T2plane\|w0 | unguarded #3 | 1 | 7.7 [6.5, 12.3] | 7.7 / 6.3 | -3.2 / -4.2 | -3.7 [-10.4, -0.1] * | first: -0.1 [-2.6, +4.2] / later: +0.0 [+0.0, +0.0] | 6.9 | no / no |
| T0plane+T2plane | stock\|stock | reference | 0 | 11.4 [8.4, 19.5] | 10.9 / 11.4 | +4.5 / +0.9 | +0.0 [+0.0, +0.0] | first: +3.6 [+1.5, +11.0] * / later: +3.7 [+0.1, +10.4] * | 11.3 | no / yes |

## 7. Components and the six flagged scenes

Source: `docs/VOL_DIAL.md` (A5). This document uses no component table: round 2a scores volumes, not the budget split of the error. Amendment A5 flags six DEV scenes whose truth solid has interior surfaces (s998000, s998025, s998048, s998057, s998059, s998061): their truth volume is exact, the split of their error into components is not. All six are among the 46 scenes of every table here, because the volume scores need only the exact truth volume; no sensitivity without them was computed in round 2a (round 2b did it for its component tables, `docs/VOL_DIAL_F7.md` section 11).

## 8. What was not done, and limits

* **Nothing is chosen.** The rule of section 0.7 names the best setting of each family; the selection and the freeze are the planner's (amendment A7). No TEST object, scan or row was opened; no real session; no `pipeline/foodscan/` file was touched.
* **Not run or not computed in round 2a:** guard G4 (the validation plates, a label of the final selection); family F6 (the pose-refinement order, not in A4); F5 at T0 (A4 (b) runs T2 and T6); a harness re-run of the hidden x shell values of the three A6 sets (only five other knob sets were re-run); a paired interval between F5 knob sets (only the best setting of a family is compared with the shipped gate and plane closing); SAM-mask scores of F5 sets that no short list needed (`ranked_all.csv` leaves them blank); G3 for the two-scan blends (one scan only).
* **Statistical power.** 46 items in 21 categories (37 in 18 for 20 mL and above), one to a few items per category: the LOCO intervals are wide (all items, GT masks, T0: plain plane closing scores 7.7 with [4.1, 12.1], `tables/ranked_all.csv`) and differences of a few points are not resolved; a family's LOCO score has 21 folds (18 for 20 mL and above). The ranked lists hold 34 rows per population, each compared with plane closing and with the shipped gate, and no paired interval to plane closing lies below 0.
* **G3 rests on four real cells of two weighed scans** (truth = mass over a handbook density); G1 is evaluated on LOCO predictions of 46 items and G2 on category medians of one to three items (A7 gives that as the reason for overriding G2).
* **Simulator-fitted constants.** A constant tuned here is a simulator-fitted constant until the real weighed session confirms it (`docs/VOL_DIAL.md` section 0.10).
* **Part (b) cost of the zero-volume carves** (`tables/zero_carve_rows.csv`): the six F5 rows that removed the item count as 100 % errors in the F5 scores (section 5.3).

## 9. Files and commits

* **Tables** (`results/voldial/round2a/tables/`): `ranked_all.csv` (the ranked list, both populations), `families_best.csv`, `grids.csv` (every configuration of every family), `f5_effect.csv` and `f5_effect.md`, `g3.csv`, `g3_f5_sets.csv`, `sam_shortlist.csv`, `shortlist.csv`, `ranked.csv`, `by_sensor.csv`, `union_loco.csv`, `margin_floor.csv`, `zero_carve_rows.csv`, `extended_f34.csv`, `identity.json`, `part_a_consistency.json`, `meta.json`; the full report `results/voldial/round2a/round2a_report.md`; the collected rows, collection reports and the 48 real-cell runs `rows/`; the cell inputs `inputs/` (batch r2a), `inputs_a6/` (A6) and `inputs_sam/`; part (a) `tables_a_offline/`; this document's check `numcheck_doc.json` with `numcheck_claims.json`.
* **Reproduce** (from the repo root with `PYTHONPATH=pipeline:.`): `python3 -m tools.voldial_r2a_run analyse --items1 results/voldial/round1/r1_items.csv --items2 results/voldial/round2a/rows/r2a_items.csv results/voldial/round2a/rows/r2a_mk25_items.csv --sam-items2 results/voldial/round2a/rows/r2a_sam_items.csv --f9 2=results/voldial/round2a/rows/r2a_f9k2_items.csv,0.5=results/voldial/round2a/rows/r2a_f9k0.5_items.csv,0.75=results/voldial/round2a/rows/r2a_f9k0.75_items.csv --real-dir results/voldial/round2a/rows/r2a_real --out <dir> --extended` writes the tables (the committed ones were made with `--out results/voldial/round2a/tables`), `python3 -m tools.voldial_r2a_md <tables dir> <report file>` renders the report. Run again for this document (2026-12-05) into another directory, the command wrote 13 CSV tables that are identical to the committed ones (every number and text cell); the document check: `python3 -m tools.voldial_r2a_numcheck --doc docs/VOL_DIAL_R2A.md --claims results/voldial/round2a/numcheck_claims.json --out results/voldial/round2a/numcheck_doc.json`.
* **Cluster batches** (CPU only, code `948a9980`): r2a, the F9 wrapper batches, r2a_mk25, r2a_sam (job ids in the commit messages of `dc3d0bf4`, `5358ebd0` and `ad512479`).
* **Commits** (branch `worktree-state-of-work-and-fixes`, nothing pushed): `22110d2c` (A4), `406a78cd` (readings of A4), `dc3d0bf4` (inputs of batch r2a), `639e429c` (offline analysis code), `ce9f18b3` (part (a) tables), `5f80a900` (independent cross-check); `6707290d` (A6), `5358ebd0` (inputs of A6), `175f32ae` (analysis code for A6), `951795b0` (carves that removed the item, identity check per F5 set), `d75ef434` (tools), `ad512479` (rows, tables, SAM inputs, report); the commit that adds this document follows them (`git log -- docs/VOL_DIAL_R2A.md`). Code: `pipeline/eval/voldial_r2a.py`, `pipeline/eval/voldial_r2a_io.py`, `pipeline/tools/voldial_r2a_*.py`, `pipeline/tests/test_voldial_r2a.py` (54 tests, all pass when run for this document).
