# VOL_DIAL_F7: round 2b, family F7 (silhouette-vote carving) on the 46 DEV scenes of round 1 (track MAIN/voldial)

Status: 2026-12-05 (round 2b is done; results in sections 1 to 13, written by the worker after the tables existed; every number in them comes from a file under `results/voldial/round2b/` and was checked by `pipeline/tools/voldial_r2b_numcheck.py`). **Section 0 is the worker's reading of amendment A5 of `docs/VOL_DIAL.md`, written and committed (387daffa) before any round-2b cell was run and before any F7 number of the 46 scenes was computed or read; it is unchanged.** Nothing in sections 1 to 13 changes a reading of section 0; the additions after the first look at the tables are: the silhouette's own effect against the raw carve and the candidate set (section 5), the per-category table (section 6), the rung-gap table and the diagnostics (section 4), the comparison of the raw H rows at T2 and T6 with plane closing of the T0 scan, and the sensitivity without the six flagged scenes (section 11); they select nothing. What F7 computes is `docs/VOL_DIAL.md` section 3 (not repeated here). Plates only, simulated scans only, DEV categories only (`results/voldial/easy_split_v2.tsv`); no TEST category and no scene of the new sealed set (s996000 to s997999) is run, read or scored; the five DEV scenes that MAIN/mf3d may re-draw are not used (the 46 scenes of round 1). Round 2b measures; nothing is chosen here (A5): the planner applies the selection rule of `docs/VOL_DIAL.md` 0.7 to rounds 2a and 2b together.

## 0. The worker's readings of A5 (facts from the committed code, `docs/VOL_DIAL.md` sections 0, 2, 3, A1 to A5 and the round-1 rows)

**0.1 What is run.** (a) *Ground-truth masks:* the 828 round-1 cells (46 scenes x T0 / T2 / T6 x ip / v3b x rungs B / P / NP, stock knob set, budget on), the lines of the round-1 cells file unchanged (`results/voldial/round2b/inputs/cells_2b_gt.tsv`, built and checked DEV-only by `pipeline/tools/voldial_r2b_inputs.py`, `inputs_check.json`), run with `--hull results/voldial/round2b/inputs/hull_2b.json` (d in {2, 4, 8}, m in {1, 2, 3, 5, 8}, variants H_on_carve, H_only, H_deep, `free` on, budget on): 15 settings per variant and four variants, 60 raw voxel volumes per item. H_free has no component budget (its grid has another layer count: `docs/VOL_DIAL.md` 3.1). The output root is NEW (`$S/voldial/out/r2b`); no round-1 or round-2a root is touched. (b) *SAM masks:* the 276 round-1 SAM cells (`cells_2b_sam.tsv`, rung B, the existing SAM dump) are run AFTER the ground-truth tables exist, with the same spec file (the settings are columns, so every setting is computed), but only the short-listed settings of 0.7 are read in the SAM analysis. Both batches use the same deployed commit and are checked against round 1 before any table (0.8).

**0.2 Rows, populations, estimators.** A row is (sensor, scene, ground-truth item) of the scored items of one capture x rung x mask source (`eval.voldial_score.prepare`: DEV split, `scored`, `n_gt` = 1, finite stock volume, true volume above 1 mL), as in round 1. Volumes: the shipped gate `v_stock`, the forced carve `v_carve`, plane closing `v_plane` (a missing carve or plane volume is replaced by the stock volume and counted, as `eval.voldial_score.est_volume` does) and the **raw H volumes** `h_<variant>_d<d>m<m>_ml` exactly as the harness wrote them: nothing is added (no shell model, no hidden-volume subtraction, no fitted scale). A context drops, from ALL its configurations, the rows for which any H volume of the context is missing or non-finite (counted and reported; an item without an F7 entry is such a row). Metrics: APE and signed error of `docs/VOL_DIAL.md` 0.4 on the unfloored volumes; score = the worse (larger) of the two sensors' median APE. Populations: **all** scored items, and **20 mL and above** (true volume >= 20 mL): each population is selected, fitted and bootstrapped on its own items (the draws made once for the categories of the population, `eval.voldial_stats.Boot`: B = 10 000, seed 20261206, categories as clusters). At rung NP the two sensors give the same values by construction.

**0.3 Candidate families and the rule.** Per (capture, rung, mask source, population): **HV[v]** = the 15 settings (d, m) of variant v; **BS[v]** = same-scan blends: log V = w log F(V_plane) + (1 - w) log F(V_H(v, d, m)), plane closing of the SAME scan, w in {0, 0.25, 0.5, 0.75, 1}, F(x) = max(x, 1 mL) (the convention of A4 reading 3; w = 0 is plain H and w = 1 plain plane closing, both unfloored); **BT[v]** = two-scan blends, captures T2 and T6 only: the same with plane closing of the T0 scan of the same object, same sensor and rung (key sensor, scene, ground-truth item). Constants counted for the rule (the reading of A4 item 6 applied to F7): plain H = 3 (the estimator, d, m), a blend with 0 < w < 1 = 4, w = 0 = 3, w = 1 = 1 (plane closing alone: an estimator other than the gate); distance from stock 0 for all; the second scan of BT is a capture and is not counted. Plan order (last tie-break): the setting that removes the fewest voxels first (it is the nearest to F7 off), i.e. d descending, then m descending, then w descending. **Rule** = `eval.voldial_score.pick` (tolerance 0.3 points of the score, then fewest constants, then distance, then plan order) applied to the candidates of ONE family and one variant WITHOUT G1 and G2 (A1 item 1: the guards act on the selection among whole configurations, which is the planner's step); G1 and G2 are reported for the winner. Every family is also read with a **strict** rule (tolerance 0: the smallest score, ties by the same order), so that the effect of the tolerance and of the tie order is visible. The shipped gate, forced carve and plane closing are references, never candidates of an H family.

**0.4 Evaluation.** In-sample: the rule on all items of the population. **Leave-one-category-out** (`eval.voldial_score.loco` logic, rewritten for F7 families in `pipeline/eval/voldial_r2b.py`): for every held-out category the rule is applied to the other categories, the winner is applied to the held-out items; held-out items are pooled; the LOCO score of a procedure is the worse sensor's pooled median APE; intervals are 95 % category-cluster percentile intervals of that pooled statistic; the winners of the folds are listed (a setting chosen by at least a third of the folds counts as a "fold choice" for the edge flags). A constant sits **at a grid edge** when the in-sample winner's level, or a fold choice's level, is the first or the last of its grid (d in {2, 8}, m in {1, 8}, w in {0, 1}). **Paired differences:** LOCO score of the procedure minus the score of a reference on the same held-out rows (all items, each held out once), same draws; references: the shipped gate, plane closing of the same scan, for BT also plane closing at T0 (single scan) and the gate of the later capture. **F7 "beats" a reference** at a (variant, capture, rung, population) iff the upper end of the paired interval is below 0; the number of such comparisons is reported together with the number of all comparisons made (72 for HV, 72 for BS, 48 for BT against plane closing), so that the reader can weigh chance findings. The in-sample score of a setting is shown with an interval but is never used for a comparison against a reference.

**0.5 What the planner's eight points map to.** (1) per variant and capture: the in-sample pick, the strict pick, the LOCO score of the procedure (rule and strict) with intervals, signed median and 90th percentile per sensor, paired differences to plane closing and to the shipped gate (rung B, all items; the same table for 20 mL and above); (2) the same at P and NP (selection within the rung) and the score of the setting chosen at B evaluated at P and NP; (3) convex (`gt_convexity` >= 0.8411, the cut of `eval.size_policy_report.CONVEX_CUT`) against concave: the held-out predictions of the all-items procedure split by class with class-own intervals and the references on the same items, plus the class-specific procedure (LOCO within the class) as a labelled read-out; and 20 mL and above (the population of 0.2); (4) BS and BT; (5) the grid of in-sample scores per (variant, capture), the number of settings within 0.3 / 1 / 2 points of the best, the spread, the worst neighbour of the best setting (one step in d or in m along the grids), the distinct fold choices; (6) the short list and the SAM analysis (0.7); (7) the edge flags of 0.4; (8) per capture at rung B the candidates ranked by LOCO score next to the round-1 baselines (shipped gate, forced carve, plane closing: no fitted constant, so their score is their plain median).

**0.6 Components.** The component budget of an H volume comes from `<prefix>_hullbudget.csv` (`eval.surfbias_budget.item_budget` with `keep` replaced, closing to V_H - V_true per row). Component tables (`eval.voldial_score.budget_table`: median % of V_true, equivalent offset in mm, median absolute value, share of the mean square error) are given for the in-sample rule pick of each variant and capture (H_free has none), next to the stock gate's own budget, per rung, for all 46 scenes and for the 40 scenes without the six flagged scenes **s998000, s998025, s998048, s998057, s998059, s998061** (A5: their truth VOLUME is exact, the split of their error into components is not); the flagged scenes are marked in every component table (`n_flagged` and the tables with `all` / `without_flagged` in their name) and the volume-error tables are NOT restricted (the volume is exact).

**0.7 The short list and the SAM analysis.** After the ground-truth tables exist, the short list per variant and capture (rung B, all items, ground-truth masks) is: the in-sample rule pick, the strict pick and the setting chosen by the most LOCO folds of the rule (ties: the smaller in-sample score), duplicates removed (at most 3 per variant and capture), and for each variant and capture the rule's pick of BS and BT; it is written to `results/voldial/round2b/shortlist.json` BEFORE any SAM-mask number is computed. The SAM analysis reads only those settings (plus the references), reports each with the chain's masks, and the cost of the masks = the paired difference of the median APE (SAM minus ground-truth masks) over the same items with the paired interval; it also reports the same difference for plane closing and the shipped gate, the share of views with a usable mask (`h_n_views_used` / `h_n_views`) and `h_pts_outside_frac` for both mask sources. Items that SAM does not find are counted, not scored.

**0.8 Checks before any table (a failure stops the analysis and is reported).** (1) 0 error cells, 0 missing cells (`eval.voldial_collect` report); (2) every column that the new items file shares with round 1 (`results/voldial/round1/r1_items.csv`, ground-truth rows; the SAM rows for the SAM batch), except `h_*` and the wall-clock readings of the pose-refinement solver, equals round 1's value for the same (cell, item) to 1e-6 mL (strings exactly); (3) an F7 entry for every item that went through a carve, none with an error, and the rebuilt candidate set, its grid and the survivor count equal the pipeline's own for every item (`eval.voldial_hull_identity wiring`); (4) the component budget of every H volume closes to V_H - V_true within 1e-6 mL per row and carries its own volume; (5) the H values of the three EASY-single scenes of the wiring check (`results/voldial/f7/sanity_items.csv`, the cells they share with this batch) equal the sanity values for the settings both runs have (d in {2, 4, 8}, m in {1, 2, 3}) to 1e-6 mL; (6) the collection gate of round 1 (`error_groups` empty, budget closure, `budget_vs_run_volume_bad` 0, no TEST row, nothing unjoined).

**0.9 Not done.** No setting, variant or weight is chosen; no knob of 2a is combined with F7; the shell model, the hidden-volume term and any scale are not applied to an H volume (a bias read-out is given only as the in-sample median APE after removing the sensor's signed median, labelled as such); TEST objects, the real scans, G3 and G4 are not touched; the re-drawn scenes of MAIN/mf3d are not used.

## 1. What ran, the gates and the cost

Two batches of one deployed tree (`$S/voldial/code_387daffa`, commit 387daffa: the identity-gated F7 commit 431327ba plus the guard that keeps a failing F7 install from stopping a cell; nothing under `pipeline/foodscan/` is touched), one F7 spec (`results/voldial/round2b/inputs/hull_2b.json`: d 2 / 4 / 8, m 1 / 2 / 3 / 5 / 8, variants H_on_carve, H_only, H_deep with their component budgets and H_free without one; 60 raw voxel volumes per item), output roots `r2b` and `r2b_sam` (new): (a) `r2b`, the 828 ground-truth-mask cells (46 DEV scenes x T0 / T2 / T6 x ip / v3b x rungs B / P / NP), array 35811554 with marker job 35811555, 48 workers of 2 CPUs, started 05:34 CST (06:34 on the cluster clock), finished 05:53 CST; (b) `r2b_sam`, the 276 SAM-mask cells of round 1 (rung B), array 35813072 with marker job 35813073, submitted after the ground-truth tables and the short list (`results/voldial/round2b/shortlist.json`) were committed (9d6b2721), started 05:55 CST, finished 06:14 CST. CPU only, no GPU job, the existing SAM dump reused. Collected rows: `r2b_items.csv` (828 rows, 60 H columns each), `r2b_hullbudget.csv.gz` (37 260 component-budget rows), `r2b_sam_items.csv` (335 rows: 276 scored SAM items and 59 SAM items that match no food, which are not scored), `r2b_sam_hullbudget.csv.gz` (12 420 rows).

**Gates (0.8), all before any table; every one passes** (files `checks.json`, `checks_sam.json`, `r2b_report.json`, `r2b_sam_report.json`). The only column of round 1's rows that the new ground-truth rows do not have is `x_detection_failed`, a column that exists only for SAM rows; the SAM comparison likewise lists 21 round-1 columns (`x_s_rf_*`, `x_s_mev_*`, `x_sl_*`) that exist only for ground-truth rows (`checks_sam.json`).

| batch | gate | value | pass |
|---|---|---|---|
| gt | 0 error cells, 0 missing cells (collector) | 828 cells, 0 error cells | PASS |
| gt | every shared column equals round 1's value (atol 1e-6 mL; h_* and wall-clock readings excluded) | 828 rows, 255 columns, largest difference 0.0e+00, rows only on one side 0 / 0 | PASS |
| gt | an F7 entry for every item, none with an error, the rebuilt candidate set / grid / survivor count equal the pipeline's | 828 of 828 rows with an entry, 0 errors, 0 mismatches, 0 run errors, 0 budget errors | PASS |
| gt | H component budgets close to V_H - V_true and carry their own volume | 37260 rows, largest abs(check_sum) 8.5e-14 mL, largest abs(volume - H column) 1.1e-13 mL | PASS |
| gt | the H values of the three-scene wiring check are reproduced | 18 cells, 27 settings, largest difference 0.0e+00 mL | PASS |
| sam | 0 error cells, 0 missing cells (collector) | 276 cells, 0 error cells | PASS |
| sam | every shared column equals round 1's value (atol 1e-6 mL; h_* and wall-clock readings excluded) | 335 rows, 235 columns, largest difference 0.0e+00, rows only on one side 0 / 0 | PASS |
| sam | an F7 entry for every item, none with an error, the rebuilt candidate set / grid / survivor count equal the pipeline's | 335 of 335 rows with an entry, 0 errors, 0 mismatches, 0 run errors, 0 budget errors | PASS |
| sam | H component budgets close to V_H - V_true and carry their own volume | 12420 rows, largest abs(check_sum) 6.9e-14 mL, largest abs(volume - H column) 1.1e-13 mL | PASS |
| sam | the H values of the three-scene wiring check are reproduced | not applicable (that check used ground-truth masks) | PASS |

| batch | quantity | n | median | p90 | max | sum |
|---|---|---|---|---|---|---|
| gt | cell wall time (s) | 828 | 24.3 | 150.2 | 404.1 | 45541 |
| gt | F7 silhouette part per carve run (s) | 852 | 0.5 | 1.4 | 3.5 | 575 |
| gt | component budget of the H volumes per carve run (s) | 852 | 1.4 | 5.2 | 25.0 | 2142 |
| gt | worker task elapsed (s) | 48 | 940.5 | 1030.9 | 1085.0 | 45776 |
| gt | peak memory of a task (MB, batch step) | 48 | 1572.2 | 1841.3 | 1924.3 | 77146 |
| sam | cell wall time (s) | 276 | 150.3 | 186.8 | 360.0 | 41015 |
| sam | F7 silhouette part per carve run (s) | 297 | 0.7 | 1.6 | 3.6 | 233 |
| sam | component budget of the H volumes per carve run (s) | 297 | 1.8 | 6.2 | 21.7 | 812 |
| sam | worker task elapsed (s) | 48 | 848.0 | 932.4 | 1083.0 | 41207 |
| sam | peak memory of a task (MB, batch step) | 48 | 1515.1 | 1653.1 | 1805.9 | 73171 |

Cost (from the cell JSONs and sacct, `cost_r2b.json`, `cost_r2b_sam.json`): the F7 part is cheap; the component budget of the 45 budgeted H volumes per carve run costs more than the silhouette part itself (second table above, rows 2 and 3 of each batch), and together they are a small share of the cell wall time (the two F7 rows sum to 575 + 2142 = 2717 s against 45541 s of cell wall time in the ground-truth batch, and to 233 + 812 = 1045 s against 41015 s in the SAM batch).

## 2. The answer in short (for the planner; nothing is chosen)

1. **F7 as built does not beat plane closing at rung B with an interval that excludes zero, at any capture, for all items or for items of 20 mL and above.** Raw H volumes (nothing added: no shell model, no hidden-volume term, no scale), leave-one-category-out, worse sensor's median APE, ground-truth masks, rung B, all 46 items: T0 H_deep 13.5 [10.0, 20.9] against plane closing 7.7 [4.1, 12.1] (paired difference +5.8 [1.1, 11.9], F7 worse) and the shipped gate 16.1 [10.9, 22.7] (-2.6 [-6.6, 3.0]); T2 H_deep 10.7 [7.8, 22.5] against 7.7 [6.0, 12.0] (+3.0 [-1.1, 14.1]) and 13.2 [8.9, 21.7] (-2.5 [-5.0, 2.9]); T6 H_only 10.9 [6.7, 16.3] against 9.5 [7.9, 14.1] (+1.5 [-6.8, 7.7]) and 10.7 [7.9, 16.9] (+0.3 [-5.8, 6.1]). Counting every comparison against plane closing (4 variants x 3 captures x 3 rungs x 2 populations, rule procedure): 0 of 72 intervals lie below 0 and 26 lie above 0 (F7 worse); for the blends with plane closing 0 of 72 (same scan) and 0 of 48 (T0 scan) lie below 0 (the count table at the end of section 10). The same count without the six flagged scenes: 0 below, 27 above. **Against the shipped gate** the raw H rows are not better either: 0 of 72 intervals below 0 and 19 above. For items of 20 mL and above the best raw H row of the rule procedure is H_only at T6, 6.7 [5.2, 12.2], against plane closing 8.8 [7.0, 14.6] (-2.2 [-9.4, 4.5]) and the gate 9.8 [5.8, 16.9] (-3.1 [-8.5, 4.1]), and plane closing at T0 scores 5.9 [3.1, 11.2]. (Of the 72 same-scan blend comparisons 9 are degenerate: the rule picked plane closing itself and the interval is [0, 0]; the 2 that lie above 0 are H_deep and H_free at T6 for 20 mL and above.)
2. **Where an interval does exclude zero in F7's favour:** against plane closing only for the convex objects (19 items in 12 categories, `gt_convexity` >= 0.8411) and only at rungs P and NP (true poses): 10 of the 36 convex-class rows, none at rung B. Against the shipped gate two rung-B convex rows also exclude 0: H_only at T2 (3.5 [2.2, 10.3] against 11.8 [5.7, 14.3], difference -8.4 [-10.7, -1.9]) and H_free at T2 (-7.2 [-9.3, -1.4]); and the blends are below the gate in many rows (25 of 72 same-scan and 10 of 48 two-scan comparisons), but they are plane closing with a small correction and are never below plane closing. The class is a ground-truth quantity (reporting only), the intervals come from 12 categories, and plane closing is itself poor on convex items at T6 (16.6 [8.6, 19.0]), so this is a post-hoc subgroup, not a selection result (section 6).
3. **The hull's advantage at rung B looks like a compensation (the label of `docs/SURFACE_BIAS.md` 0.4), not a fix, for H_only and H_free:** the H_only setting chosen at B scores 14.0 / 9.3 / 8.5 (T0 / T2 / T6, in-sample) at B, 15.4 / 8.0 / 11.0 at P and 20.0 / 11.5 / 16.4 at NP, i.e. its NP score is worse than its B score at all three captures, while plane closing at T0 goes 7.7 / 7.5 / 5.7 (B - NP 2.0 [-1.1, 5.7]) and the gate gains from true poses and clean depth at every capture (B - NP 6.7 [0.9, 12.4], 6.6 [2.9, 14.5], 4.1 [0.9, 10.7]). For H_only the paired gaps B - P and P - NP include 0 except the P - NP gap at T0 (-4.6 [-8.2, -0.8]): the pattern is clear in the point estimates and significant only at T0. The candidate set that H_only cuts is +29.0 % too large at T0 (median signed error, ip, rung B); with exact poses the silhouette hull cuts too little and with the run's refined poses the pose error erodes the rest (the share of ip items eroded by more than 20 % by the d2m1 setting is 0.304 at T6 rung B against 0.043 at NP). H_deep and H_on_carve at NP score between 4.4 and 6.5 at T2 and T6, but their picks are at d = 8, the loosest dilation, and for H_on_carve the silhouette adds nothing there (minus the raw carve at NP T6: +0.2 [-1.0, 3.3]), so that accuracy is the depth carve's; H_deep has no test-off reference (section 5).
4. **The best F7 numbers are blends, and they are plane closing with a small correction:** same-scan blends rank first at T0 (H_only strict 6.7 [4.2, 13.5] against plane closing 7.7, difference -1.0 [-2.9, 2.6]) and two-scan blends (H at T2 / T6 with plane closing of the T0 scan) at T2 (H_only 6.4 [3.9, 13.5]) and T6 (H_only strict 6.1 [4.8, 12.0]); against plane closing at T0 (single scan, 7.7 [4.1, 12.1]) all differences include 0. At rung B nothing reaches 5 % under leave-one-category-out for all items (the lowest score of the rung-B lists is 6.1); the only scores below 5 % in the round are at rung NP (true poses, clean depth), for instance H_deep at T6 4.4 [2.4, 11.7] and the two-scan blend of H_deep at T2 3.4 [1.7, 9.3] and at T6 3.7 [2.1, 7.9]. For items of 20 mL and above the lowest rung-B score is the raw H_only procedure with the strict rule at T6, 5.6 [5.0, 12.0], 0.3 points below plane closing at T0 (5.9 [3.1, 11.2]; paired difference -0.3 [-2.9, 6.6]) and 3.2 below plane closing at T6 (difference -3.2 [-9.5, 3.9]); neither excludes 0, and the rule's own H_only procedure scores 6.7 [5.2, 12.2].
5. **Where F7 loses:** at T0 with every variant (+5.8 to +6.3 against plane closing, intervals above 0; H_free +31.5 [15.1, 45.5]); on concave objects (27 items, 13 categories: H_only 23.9 [15.6, 32.4] at T0 against plane closing 12.7 [6.0, 25.2]); on thin objects (asparagus 76.2 at T2 and 81.9 at T6 for the H_only pick, against 12.1 and 21.5 for plane closing; green bean 35.5 and 44.0; edamame 38.3 and 100.0; one to three items per category, so readings, not tests); with the chain's own SAM masks, where the raw H_only settings lose 7.0 points to the masks at T2 and at T6 (cost intervals -0.4 to 15.7 and -0.5 to 19.7, so not significant) against 0.7 and 4.0 for plane closing (section 9).
6. **The grid does not bracket the optimum:** 8 of the 12 in-sample rule picks of the raw H rows sit at d = 2, the first level (the grid minima: 10 of 12), 6 at m = 1 (the grid minima: 5), and 11 of 12 have a fold-choice edge; a setting with d below 2 pixels or a different candidate set was not measured (section 8).

## 3. Family HV at rung B with ground-truth masks (planner's points 1, 3 and 7)

*Reading the table.* `rule pick` is the in-sample winner of the rule of 0.7 (tolerance 0.3, ties to the setting nearest F7 off) on all items with its score and interval; `strict pick` the smallest score; `LOCO rule` the leave-one-category-out score of the procedure with its interval; signed median and 90th percentile per sensor (ip / v3b) of the pooled held-out predictions; `minus plane` and `minus gate` are paired differences of the LOCO score (negative = F7 better, `*` = the interval excludes 0); `fold choices` the settings the 21 folds chose; `edge` the constants of the pick and the constants chosen by at least a third of the folds that sit at the first or last level of their grid. The rows `(plane closing)` and `(shipped gate)` are the round-1 baselines on the same items (the plane-closing and gate scores equal round 1's: 7.7 / 7.7 / 9.5 and 16.1 / 13.2 / 10.7).

**All 46 scored items**

| capture | variant | rule pick (in-sample) | strict pick | LOCO rule: median APE [95 %] | signed ip / v3b | p90 ip / v3b | minus plane [95 %] | minus gate [95 %] | LOCO strict | fold choices (top 3) | edge (pick; folds) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| T0 | H_on_carve | d2m2: 13.3 [9.1, 19.4] | d2m2: 13.3 | 14.0 [9.1, 20.2] | 10.7 / 6.9 | 39.4 / 45.9 | 6.3 [1.5, 11.7] * | -2.1 [-5.5, 2.1] | 14.5 [8.9, 22.8] | on_carve d2m2:17; on_carve d2m3:4 (2 distinct) | d=2; d=2:1.00 |
| T0 | H_only | d2m1: 14.0 [11.3, 23.9] | d2m1: 14.0 | 14.0 [11.3, 23.9] | 12.1 / 11.6 | 42.8 / 34.3 | 6.3 [2.2, 13.6] * | -2.1 [-5.2, 4.7] | 14.0 [11.3, 23.9] | only d2m1:21 (1 distinct) | d=2,m=1; d=2:1.00,m=1:1.00 |
| T0 | H_deep | d2m2: 13.6 [10.4, 21.9] | d2m2: 13.6 | 13.5 [10.0, 20.9] | 12.3 / 10.7 | 38.9 / 43.9 | 5.8 [1.1, 11.9] * | -2.6 [-6.6, 3.0] | 14.9 [10.0, 20.9] | deep d2m2:15; deep d2m1:6 (2 distinct) | d=2; d=2:1.00 |
| T0 | H_free | d2m1: 39.2 [23.0, 51.6] | d2m1: 39.2 | 39.2 [23.0, 51.6] | 39.2 / 36.3 | 80.9 / 66.0 | 31.5 [15.1, 45.5] * | 23.1 [8.3, 36.3] * | 39.2 [23.0, 51.6] | free d2m1:21 (1 distinct) | d=2,m=1; d=2:1.00,m=1:1.00 |
| T0 | (plane closing) |  |  | 7.7 [4.1, 12.1] | 0.7 / -0.1 | 30.0 / 27.1 |  |  |  |  |  |
| T0 | (shipped gate) |  |  | 16.1 [10.9, 22.7] | 12.7 / 10.5 | 43.4 / 49.5 |  |  |  |  |  |
| T2 | H_on_carve | d8m1: 12.8 [9.0, 26.9] | d2m8: 12.8 | 15.1 [9.0, 32.2] | -0.1 / -7.3 | 27.5 / 74.1 | 7.4 [1.1, 22.4] * | 1.9 [-3.3, 10.7] | 15.6 [9.4, 31.2] | on_carve d8m1:8; on_carve d4m1:7; on_carve d2m8:2 (6 distinct) | d=8,m=1; d=8:0.52,m=1:0.71 |
| T2 | H_only | d2m1: 9.3 [4.7, 15.2] | d2m1: 9.3 | 11.3 [4.3, 16.9] | 2.4 / 1.5 | 29.8 / 36.9 | 3.6 [-3.0, 8.2] | -1.8 [-8.0, 2.7] | 11.3 [4.3, 16.9] | only d2m1:16; only d2m2:5 (2 distinct) | d=2,m=1; d=2:1.00,m=1:0.76 |
| T2 | H_deep | d2m3: 9.7 [7.7, 22.5] | d2m3: 9.7 | 10.7 [7.8, 22.5] | 5.6 / -4.8 | 28.2 / 53.6 | 3.0 [-1.1, 14.1] | -2.5 [-5.0, 2.9] | 10.7 [7.8, 22.5] | deep d2m3:9; deep d4m3:6; deep d4m2:4 (4 distinct) | d=2; d=2:0.52 |
| T2 | H_free | d2m1: 14.7 [6.5, 24.9] | d2m1: 14.7 | 14.7 [6.5, 24.9] | 9.4 / 5.4 | 37.2 / 37.2 | 7.0 [-1.6, 17.5] | 1.5 [-7.3, 12.6] | 14.7 [6.5, 24.9] | free d2m1:21 (1 distinct) | d=2,m=1; d=2:1.00,m=1:1.00 |
| T2 | (plane closing) |  |  | 7.7 [6.0, 12.0] | -0.6 / -3.0 | 25.8 / 22.4 |  |  |  |  |  |
| T2 | (shipped gate) |  |  | 13.2 [8.9, 21.7] | 4.5 / -3.6 | 30.9 / 56.4 |  |  |  |  |  |
| T6 | H_on_carve | d4m8: 11.6 [9.2, 26.6] | d4m8: 11.6 | 12.0 [10.3, 24.6] | -5.4 / -7.8 | 22.8 / 64.5 | 2.5 [-3.3, 14.1] | 1.4 [-3.8, 12.5] | 12.5 [10.4, 24.6] | on_carve d8m8:10; on_carve d4m8:7; on_carve d8m5:4 (3 distinct) | m=8; d=8:0.67,m=8:0.81 |
| T6 | H_only | d4m2: 8.5 [5.3, 16.3] | d2m3: 8.4 | 10.9 [6.7, 16.3] | 2.7 / -1.5 | 28.2 / 63.1 | 1.5 [-6.8, 7.7] | 0.3 [-5.8, 6.1] | 10.9 [5.2, 16.3] | only d4m2:14; only d2m3:3; only d4m5:3 (4 distinct) | - |
| T6 | H_deep | d8m3: 10.4 [7.6, 18.6] | d4m8: 10.4 | 11.3 [8.8, 25.0] | 0.5 / -5.0 | 26.0 / 48.8 | 1.8 [-4.9, 13.2] | 0.6 [-5.9, 11.0] | 11.7 [9.9, 18.9] | deep d8m3:12; deep d8m2:4; deep d4m5:3 (5 distinct) | d=8; d=8:0.81 |
| T6 | H_free | d2m1: 12.9 [11.2, 34.1] | d2m1: 12.9 | 13.2 [11.4, 34.1] | -11.0 / -12.1 | 66.9 / 86.7 | 3.8 [-2.0, 21.5] | 2.6 [-2.8, 19.2] | 12.9 [11.2, 34.1] | free d2m1:20; free d4m1:1 (2 distinct) | d=2,m=1; d=2:0.95,m=1:1.00 |
| T6 | (plane closing) |  |  | 9.5 [7.9, 14.1] | -4.8 / -3.3 | 21.8 / 31.9 |  |  |  |  |  |
| T6 | (shipped gate) |  |  | 10.7 [7.9, 16.9] | -0.1 / -1.2 | 26.8 / 47.1 |  |  |  |  |  |

**Items of 20 mL and above (37 items)**, selected and bootstrapped on their own items:

| capture | variant | rule pick (in-sample) | strict pick | LOCO rule: median APE [95 %] | signed ip / v3b | p90 ip / v3b | minus plane [95 %] | minus gate [95 %] | LOCO strict | fold choices (top 3) | edge (pick; folds) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| T0 | H_on_carve | d2m2: 13.6 [8.8, 19.4] | d2m2: 13.6 | 14.6 [9.3, 19.0] | 14.1 / 9.2 | 39.9 / 28.6 | 8.7 [2.5, 13.3] * | 1.7 [-4.6, 3.8] | 14.4 [8.8, 18.3] | on_carve d2m3:9; on_carve d2m2:6; on_carve d2m1:3 (3 distinct) | d=2; d=2:1.00 |
| T0 | H_only | d2m1: 15.5 [11.0, 23.9] | d2m1: 15.5 | 15.5 [11.0, 23.9] | 15.5 / 12.7 | 42.6 / 34.9 | 9.6 [3.5, 15.9] * | 2.6 [-3.0, 5.9] | 15.5 [11.0, 23.9] | only d2m1:18 (1 distinct) | d=2,m=1; d=2:1.00,m=1:1.00 |
| T0 | H_deep | d2m1: 15.3 [8.4, 20.9] | d2m1: 15.3 | 15.3 [8.4, 20.9] | 15.3 / 11.4 | 41.4 / 30.3 | 9.4 [1.5, 13.8] * | 2.4 [-4.2, 4.4] | 15.3 [8.4, 20.9] | deep d2m1:16; deep d2m2:2 (2 distinct) | d=2,m=1; d=2:1.00,m=1:0.89 |
| T0 | H_free | d2m1: 45.9 [24.2, 53.5] | d2m1: 45.9 | 45.9 [24.2, 53.5] | 45.9 / 36.4 | 82.7 / 68.9 | 40.0 [18.1, 47.5] * | 33.0 [11.9, 38.3] * | 45.9 [24.2, 53.5] | free d2m1:18 (1 distinct) | d=2,m=1; d=2:1.00,m=1:1.00 |
| T0 | (plane closing) |  |  | 5.9 [3.1, 11.2] | 0.7 / 0.5 | 29.1 / 23.8 |  |  |  |  |  |
| T0 | (shipped gate) |  |  | 12.9 [10.5, 19.1] | 12.9 / 11.3 | 42.8 / 32.5 |  |  |  |  |  |
| T2 | H_on_carve | d8m8: 9.1 [7.8, 14.5] | d8m8: 9.1 | 11.5 [9.6, 14.8] | 5.8 / -3.6 | 21.1 / 32.7 | 4.6 [-0.3, 8.3] | 0.2 [-2.1, 4.1] | 11.2 [9.5, 16.7] | on_carve d8m8:9; on_carve d8m5:3; on_carve d2m1:2 (7 distinct) | d=8,m=8; d=8:0.78,m=8:0.56 |
| T2 | H_only | d2m1: 7.6 [3.5, 13.6] | d2m1: 7.6 | 9.0 [3.5, 13.7] | 7.6 / 2.3 | 26.9 / 25.5 | 2.1 [-4.8, 5.9] | -2.3 [-8.2, 2.6] | 9.0 [3.5, 13.7] | only d2m1:15; only d2m2:3 (2 distinct) | d=2,m=1; d=2:1.00,m=1:0.83 |
| T2 | H_deep | d4m2: 8.8 [7.4, 13.7] | d4m1: 8.7 | 10.4 [7.4, 15.2] | 7.4 / 0.0 | 26.0 / 34.5 | 3.5 [-1.3, 7.6] | -0.9 [-4.7, 3.9] | 10.1 [7.9, 14.7] | deep d4m2:7; deep d4m3:6; deep d4m5:4 (4 distinct) | - |
| T2 | H_free | d2m1: 13.8 [5.0, 25.5] | d2m1: 13.8 | 13.8 [5.0, 25.5] | 10.6 / 9.7 | 36.7 / 36.9 | 6.9 [-2.6, 18.4] | 2.5 [-6.1, 15.3] | 13.8 [5.0, 25.5] | free d2m1:18 (1 distinct) | d=2,m=1; d=2:1.00,m=1:1.00 |
| T2 | (plane closing) |  |  | 6.9 [5.2, 12.0] | -0.6 / -2.9 | 23.3 / 22.3 |  |  |  |  |  |
| T2 | (shipped gate) |  |  | 11.3 [8.3, 13.6] | 4.7 / 2.3 | 22.9 / 24.8 |  |  |  |  |  |
| T6 | H_on_carve | d8m8: 10.9 [7.9, 17.1] | d8m3: 10.7 | 11.8 [10.7, 20.8] | -6.1 / -7.7 | 19.8 / 42.3 | 2.9 [-3.1, 10.7] | 2.0 [-3.0, 8.7] | 11.3 [9.1, 22.2] | on_carve d8m5:5; on_carve d8m8:5; on_carve d8m3:4 (5 distinct) | d=8,m=8; d=8:0.83 |
| T6 | H_only | d2m3: 5.6 [3.9, 12.0] | d2m3: 5.6 | 6.7 [5.2, 12.2] | 3.4 / -0.6 | 19.9 / 29.4 | -2.2 [-9.4, 4.5] | -3.1 [-8.5, 4.1] | 5.6 [5.0, 12.0] | only d2m3:13; only d4m2:4; only d4m3:1 (3 distinct) | d=2; d=2:0.72 |
| T6 | H_deep | d8m2: 9.4 [6.3, 12.8] | d8m2: 9.4 | 10.9 [7.3, 16.5] | -1.4 / -3.3 | 22.6 / 39.2 | 2.1 [-6.6, 8.0] | 1.1 [-6.1, 7.5] | 10.8 [6.9, 15.0] | deep d8m2:12; deep d8m8:5; deep d8m3:1 (3 distinct) | d=8; d=8:1.00 |
| T6 | H_free | d2m2: 9.2 [5.3, 18.1] | d2m2: 9.2 | 11.9 [8.1, 18.1] | 1.2 / -0.3 | 26.7 / 28.3 | 3.1 [-5.7, 9.9] | 2.1 [-6.4, 8.9] | 11.9 [8.1, 18.1] | free d2m2:17; free d2m1:1 (2 distinct) | d=2; d=2:1.00 |
| T6 | (plane closing) |  |  | 8.8 [7.0, 14.6] | -6.1 / -3.4 | 20.0 / 25.1 |  |  |  |  |  |
| T6 | (shipped gate) |  |  | 9.8 [5.8, 16.9] | 1.2 / 1.5 | 14.0 / 45.9 |  |  |  |  |  |

The G1 guard (signed median within +-2 % under both sensors) fails at rung B for every pick and every LOCO procedure of the all-items table (`pick_g1`, `loco_g1` in `tables/f7_hv_best.csv`): the raw H volumes are biased (for instance the in-sample H_only pick at T0 has signed medians +12.1 / +11.6 and the in-sample H_deep pick at T6 +0.5 / -4.0, +0.5 / -5.0 under LOCO). G1 and G2 are reported, not enforced, as declared (0.3).

## 4. Rungs P and NP; the cost of the pose error and of the depth noise (planner's point 2)

Same table at rung P (true poses, the scan's own depth) and rung NP (true poses, clean depth), selection within the rung (all items; the 20 mL and above tables are in `round2b_report.md`):

**Rung P**

| capture | variant | rule pick (in-sample) | LOCO rule [95 %] | signed ip / v3b | p90 ip / v3b | plane | gate | minus plane |
|---|---|---|---|---|---|---|---|---|
| T0 | H_on_carve | d4m1: 11.1 | 11.7 [8.6, 18.9] | 10.5 / 1.8 | 31.3 / 40.5 | 7.5 [4.5, 12.0] | 13.1 [9.6, 18.4] | 4.2 [-0.4, 10.1] |
| T0 | H_only | d2m1: 15.4 | 15.4 [11.6, 22.4] | 15.4 / 10.1 | 40.6 / 31.4 | 7.5 [4.5, 12.0] | 13.1 [9.6, 18.4] | 7.9 [2.3, 13.1] * |
| T0 | H_deep | d2m1: 14.6 | 15.1 [9.7, 21.1] | 14.6 / 7.2 | 40.6 / 42.0 | 7.5 [4.5, 12.0] | 13.1 [9.6, 18.4] | 7.7 [1.1, 11.6] * |
| T0 | H_free | d2m1: 51.7 | 51.7 [32.0, 60.5] | 51.7 / 43.2 | 84.6 / 75.9 | 7.5 [4.5, 12.0] | 13.1 [9.6, 18.4] | 44.2 [26.2, 52.0] * |
| T2 | H_on_carve | d8m8: 10.9 | 12.5 [7.7, 19.1] | 3.0 / -7.7 | 25.9 / 70.1 | 8.7 [6.0, 11.6] | 10.7 [7.6, 15.4] | 3.8 [-1.3, 9.9] |
| T2 | H_only | d2m1: 8.0 | 8.0 [4.7, 14.5] | 5.5 / 0.9 | 25.4 / 24.3 | 8.7 [6.0, 11.6] | 10.7 [7.6, 15.4] | -0.7 [-6.1, 5.9] |
| T2 | H_deep | d8m3: 9.5 | 10.4 [7.5, 19.7] | 6.0 / -3.1 | 30.4 / 66.8 | 8.7 [6.0, 11.6] | 10.7 [7.6, 15.4] | 1.8 [-2.2, 9.1] |
| T2 | H_free | d2m1: 22.5 | 22.5 [12.3, 28.1] | 22.5 / 18.6 | 40.3 / 37.8 | 8.7 [6.0, 11.6] | 10.7 [7.6, 15.4] | 13.8 [3.3, 19.7] * |
| T6 | H_on_carve | d8m8: 17.4 | 17.4 [12.1, 31.3] | -5.7 / -17.3 | 22.4 / 58.3 | 10.8 [8.9, 14.8] | 14.9 [9.3, 24.3] | 6.6 [-0.7, 21.1] |
| T6 | H_only | d2m1: 7.8 | 10.9 [3.7, 17.4] | 2.1 / -1.6 | 26.2 / 27.0 | 10.8 [8.9, 14.8] | 14.9 [9.3, 24.3] | 0.2 [-10.5, 7.8] |
| T6 | H_deep | d8m8: 10.1 | 10.1 [7.5, 13.1] | 3.5 / -6.6 | 25.1 / 38.7 | 10.8 [8.9, 14.8] | 14.9 [9.3, 24.3] | -0.6 [-6.6, 4.0] |
| T6 | H_free | d2m1: 18.6 | 18.9 [7.1, 22.1] | 17.3 / 12.4 | 32.4 / 29.6 | 10.8 [8.9, 14.8] | 14.9 [9.3, 24.3] | 8.1 [-6.4, 13.3] |

**Rung NP** (the two sensors are identical by construction)

| capture | variant | rule pick (in-sample) | LOCO rule [95 %] | signed ip / v3b | p90 ip / v3b | plane | gate | minus plane |
|---|---|---|---|---|---|---|---|---|
| T0 | H_on_carve | d2m1: 11.9 | 11.9 [8.3, 19.3] | 11.9 / 11.9 | 31.9 / 31.9 | 5.7 [3.3, 8.8] | 9.4 [6.7, 17.4] | 6.2 [1.6, 11.9] * |
| T0 | H_only | d2m1: 20.0 | 20.0 [14.1, 23.6] | 20.0 / 20.0 | 45.2 / 45.2 | 5.7 [3.3, 8.8] | 9.4 [6.7, 17.4] | 14.3 [9.0, 17.8] * |
| T0 | H_deep | d2m1: 13.9 | 14.4 [9.3, 20.5] | 14.4 / 14.4 | 36.2 / 36.2 | 5.7 [3.3, 8.8] | 9.4 [6.7, 17.4] | 8.7 [2.6, 12.9] * |
| T0 | H_free | d2m1: 45.7 | 45.7 [33.2, 57.0] | 45.7 / 45.7 | 75.1 / 75.1 | 5.7 [3.3, 8.8] | 9.4 [6.7, 17.4] | 40.1 [28.5, 50.0] * |
| T2 | H_on_carve | d8m3: 5.6 | 6.5 [3.0, 10.7] | 0.3 / 0.3 | 15.8 / 15.8 | 6.3 [4.7, 8.7] | 6.6 [5.2, 7.9] | 0.3 [-4.0, 5.2] |
| T2 | H_only | d2m1: 11.5 | 11.5 [5.8, 17.3] | 11.5 / 11.5 | 28.3 / 28.3 | 6.3 [4.7, 8.7] | 6.6 [5.2, 7.9] | 5.2 [-0.1, 10.8] |
| T2 | H_deep | d8m3: 4.1 | 5.4 [2.4, 12.5] | 3.9 / 3.9 | 19.0 / 19.0 | 6.3 [4.7, 8.7] | 6.6 [5.2, 7.9] | -0.8 [-4.5, 6.0] |
| T2 | H_free | d2m1: 22.8 | 22.8 [12.7, 28.7] | 22.8 / 22.8 | 40.1 / 40.1 | 6.3 [4.7, 8.7] | 6.6 [5.2, 7.9] | 16.6 [5.8, 22.8] * |
| T6 | H_on_carve | d8m8: 5.9 | 6.1 [3.0, 10.8] | -2.0 / -2.0 | 15.6 / 15.6 | 10.0 [4.8, 14.0] | 6.6 [5.4, 8.3] | -3.8 [-10.0, 4.6] |
| T6 | H_only | d2m1: 9.9 | 9.9 [4.2, 14.5] | 8.8 / 8.8 | 24.4 / 24.4 | 10.0 [4.8, 14.0] | 6.6 [5.4, 8.3] | -0.0 [-8.9, 8.7] |
| T6 | H_deep | d8m8: 4.4 | 4.4 [2.4, 11.7] | -0.0 / -0.0 | 17.5 / 17.5 | 10.0 [4.8, 14.0] | 6.6 [5.4, 8.3] | -5.6 [-11.0, 4.1] |
| T6 | H_free | d2m1: 19.1 | 19.1 [7.5, 22.3] | 18.1 / 18.1 | 33.2 / 33.2 | 10.0 [4.8, 14.0] | 6.6 [5.4, 8.3] | 9.1 [-5.2, 16.4] |

**The setting the rule picks at B, evaluated at B, P and NP** (fixed setting, all items):

| capture | variant | setting chosen at B | B: score [95 %] | B: minus plane | P: score [95 %] | P: minus plane | NP: score [95 %] | NP: minus plane |
|---|---|---|---|---|---|---|---|---|
| T0 | H_on_carve | d2m2 | 13.3 [9.1, 19.4] | 5.6 [1.4, 11.3] * | 11.3 [9.0, 17.9] | 3.9 [-0.2, 9.7] | 12.3 [8.8, 20.0] | 6.7 [2.6, 12.3] * |
| T0 | H_only | d2m1 | 14.0 [11.3, 23.9] | 6.3 [2.2, 13.6] * | 15.4 [11.6, 22.4] | 7.9 [2.3, 13.1] * | 20.0 [14.1, 23.6] | 14.3 [9.0, 17.8] * |
| T0 | H_deep | d2m2 | 13.6 [10.4, 21.9] | 5.9 [1.4, 12.6] * | 15.4 [10.7, 21.0] | 7.9 [1.7, 11.7] * | 14.5 [9.5, 20.5] | 8.8 [3.2, 13.3] * |
| T0 | H_free | d2m1 | 39.2 [23.0, 51.6] | 31.5 [15.1, 45.5] * | 51.7 [32.0, 60.5] | 44.2 [26.2, 52.0] * | 45.7 [33.2, 57.0] | 40.1 [28.5, 50.0] * |
| T2 | H_on_carve | d8m1 | 12.8 [9.0, 26.9] | 5.1 [-0.8, 18.5] | 12.5 [9.0, 20.3] | 3.8 [-0.7, 11.7] | 5.6 [2.8, 11.1] | -0.7 [-4.5, 5.1] |
| T2 | H_only | d2m1 | 9.3 [4.7, 15.2] | 1.6 [-3.1, 6.7] | 8.0 [4.7, 14.5] | -0.7 [-6.1, 5.9] | 11.5 [5.8, 17.3] | 5.2 [-0.1, 10.8] |
| T2 | H_deep | d2m3 | 9.7 [7.7, 22.5] | 2.0 [-1.4, 13.7] | 9.6 [7.6, 15.5] | 0.9 [-2.0, 6.8] | 5.2 [2.4, 11.8] | -1.0 [-4.8, 5.5] |
| T2 | H_free | d2m1 | 14.7 [6.5, 24.9] | 7.0 [-1.6, 17.5] | 22.5 [12.3, 28.1] | 13.8 [3.3, 19.7] * | 22.8 [12.7, 28.7] | 16.6 [5.8, 22.8] * |
| T6 | H_on_carve | d4m8 | 11.6 [9.2, 26.6] | 2.2 [-3.6, 17.1] | 18.6 [12.5, 32.6] | 7.8 [-0.4, 22.5] | 6.0 [3.0, 10.8] | -4.0 [-10.0, 4.6] |
| T6 | H_only | d4m2 | 8.5 [5.3, 16.3] | -1.0 [-8.2, 7.3] | 11.0 [6.2, 15.7] | 0.3 [-8.1, 5.6] | 16.4 [7.9, 21.8] | 6.4 [-5.3, 14.1] |
| T6 | H_deep | d8m3 | 10.4 [7.6, 18.6] | 0.9 [-5.7, 7.9] | 10.5 [8.2, 16.9] | -0.3 [-5.4, 5.9] | 5.2 [2.9, 11.7] | -4.8 [-10.7, 4.2] |
| T6 | H_free | d2m1 | 12.9 [11.2, 34.1] | 3.4 [-2.1, 21.5] | 18.6 [7.1, 22.1] | 7.8 [-6.4, 13.3] | 19.1 [7.5, 22.3] | 9.1 [-5.2, 16.4] |

**Cost of the pose error (B - P) and of the depth noise (P - NP)**, on the items present at all three rungs (46), paired, in points of the score; a negative number means that the rung with true poses (or clean depth) is WORSE:

| capture | variant | estimator | items | score B / P / NP | pose error cost (B - P) [95 %] | depth noise cost (P - NP) [95 %] |
|---|---|---|---|---|---|---|
| T0 | H_on_carve | H on_carve d2m2 | 46 | 13.3 / 11.3 / 12.3 | 2.0 [-1.7, 5.9] | -1.0 [-4.1, 3.1] |
| T0 | H_only | H only d2m1 | 46 | 14.0 / 15.4 / 20.0 | -1.4 [-3.9, 4.9] | -4.6 [-8.2, -0.8] * |
| T0 |  | plane closing | 46 | 7.7 / 7.5 / 5.7 | 0.2 [-1.8, 2.1] | 1.8 [-1.1, 5.2] |
| T0 |  | shipped gate | 46 | 16.1 / 13.1 / 9.4 | 3.0 [-0.9, 7.9] | 3.7 [-0.5, 7.2] |
| T0 | H_deep | H deep d2m2 | 46 | 13.6 / 15.4 / 14.5 | -1.7 [-3.7, 4.1] | 0.9 [-2.8, 3.2] |
| T0 | H_free | H free d2m1 | 46 | 39.2 / 51.7 / 45.7 | -12.5 [-24.0, -3.0] * | 6.0 [-0.4, 9.0] |
| T2 | H_on_carve | H on_carve d8m1 | 46 | 12.8 / 12.5 / 5.6 | 0.3 [-3.7, 7.5] | 6.9 [0.7, 15.5] * |
| T2 | H_only | H only d2m1 | 46 | 9.3 / 8.0 / 11.5 | 1.3 [-1.6, 7.6] | -3.5 [-6.4, 0.3] |
| T2 |  | plane closing | 46 | 7.7 / 8.7 / 6.3 | -0.9 [-2.8, 2.2] | 2.4 [-0.3, 5.2] |
| T2 |  | shipped gate | 46 | 13.2 / 10.7 / 6.6 | 2.5 [-0.2, 8.2] | 4.1 [1.2, 8.5] * |
| T2 | H_deep | H deep d2m3 | 46 | 9.7 / 9.6 / 5.2 | 0.1 [-3.2, 7.7] | 4.4 [-0.7, 11.7] |
| T2 | H_free | H free d2m1 | 46 | 14.7 / 22.5 / 22.8 | -7.8 [-11.1, -0.4] * | -0.3 [-2.4, 0.8] |
| T6 | H_on_carve | H on_carve d4m8 | 46 | 11.6 / 18.6 / 6.0 | -7.0 [-12.8, 3.7] | 12.6 [5.1, 28.0] * |
| T6 | H_only | H only d4m2 | 46 | 8.5 / 11.0 / 16.4 | -2.6 [-5.2, 5.8] | -5.4 [-8.8, 0.1] |
| T6 |  | plane closing | 46 | 9.5 / 10.8 / 10.0 | -1.3 [-3.7, 2.2] | 0.8 [-1.9, 5.3] |
| T6 |  | shipped gate | 46 | 10.7 / 14.9 / 6.6 | -4.2 [-12.8, 4.3] | 8.3 [3.1, 17.0] * |
| T6 | H_deep | H deep d8m3 | 46 | 10.4 / 10.5 / 5.2 | -0.1 [-4.0, 3.4] | 5.3 [-0.1, 11.5] |
| T6 | H_free | H free d2m1 | 46 | 12.9 / 18.6 / 19.1 | -5.7 [-10.3, 15.8] | -0.5 [-2.8, 0.5] |

Reading. The gate gains from true poses and clean depth at every capture (16.1 / 13.1 / 9.4 from B to NP at T0, B - NP 6.7 [0.9, 12.4]); plane closing gains at T0 only as a point estimate (7.7 / 7.5 / 5.7, B - NP 2.0 [-1.1, 5.7]) and not at T2 and T6 (7.7 / 8.7 / 6.3 and 9.5 / 10.8 / 10.0). The H_only and H_free settings chosen at B do the opposite in the point estimates: H_only d2m1 at T0 is 14.0 / 15.4 / 20.0 and the depth noise cost (P - NP) is -4.6 [-8.2, -0.8] (significant, and negative: clean depth makes it worse); H_free at T0 has a pose error cost of -12.5 [-24.0, -3.0]; the other H_only gaps include 0. That is the signature of a compensation: the volumes the silhouette hull leaves are too large with exact information (the plane-closed candidate set it cuts is +29.0 % too large at T0, +29.0 % at T2, +26.8 % at T6 at rung B, ip, and +33.7 / +34.2 / +33.0 % at NP: `f7_diagnostics.csv`), and the misaligned views and the noisy depth cap erode part of the excess at B. H_deep and H_on_carve show a depth noise cost in the other direction (H_deep T6: +5.3 [-0.1, 11.5], which includes 0; H_on_carve T6: +12.6 [5.1, 28.0], significant), i.e. clean depth would help H_on_carve and, as a point estimate, H_deep, but their NP picks are at d = 8, the loosest dilation (see section 5).

## 5. What the silhouette test adds (an addition after the first look; selects nothing)

H_on_carve and H_only are cuts of two volumes that the pipeline already has: the raw carve survivors (`h_carve_ml`) and the plane-closed candidate set (`h_cand_ml`). Their scores with the test off are the natural references of what the silhouette adds (no such column exists for H_deep, whose test-off volume is a carve of the whole candidate set with a doubled margin). Paired difference of the LOCO score of the rule's procedure minus the test-off score (negative = the silhouette helps):

*Rung B*

| capture | comparison | no silhouette: score [95 %] | no silhouette: signed ip / v3b | LOCO rule [95 %] | LOCO rule minus no silhouette |
|---|---|---|---|---|---|
| T0 | H_on_carve minus the raw carve | 20.0 [13.2, 25.9] | 16.5 / 13.5 | 14.0 [9.1, 20.2] | -6.0 [-9.3, -2.5] * |
| T0 | H_only minus the candidate set | 29.0 [26.1, 36.7] | 29.0 / 26.1 | 14.0 [11.3, 23.9] | -15.0 [-21.2, -9.9] * |
| T2 | H_on_carve minus the raw carve | 14.9 [9.1, 22.9] | 6.6 / -5.6 | 15.1 [9.0, 32.2] | 0.2 [-2.9, 9.4] |
| T2 | H_only minus the candidate set | 29.0 [24.8, 35.0] | 29.0 / 23.4 | 11.3 [4.3, 16.9] | -17.7 [-23.9, -11.3] * |
| T6 | H_on_carve minus the raw carve | 11.7 [9.1, 16.4] | 0.3 / -1.1 | 12.0 [10.3, 24.6] | 0.3 [-3.5, 11.0] |
| T6 | H_only minus the candidate set | 26.8 [23.9, 32.3] | 26.8 / 24.3 | 10.9 [6.7, 16.3] | -15.8 [-20.2, -10.6] * |


*Rung NP*

| capture | comparison | no silhouette: score [95 %] | no silhouette: signed ip / v3b | LOCO rule [95 %] | LOCO rule minus no silhouette |
|---|---|---|---|---|---|
| T0 | H_on_carve minus the raw carve | 14.3 [11.5, 20.9] | 14.3 / 14.3 | 11.9 [8.3, 19.3] | -2.4 [-3.3, -0.4] * |
| T0 | H_only minus the candidate set | 33.7 [30.1, 43.4] | 33.7 / 33.7 | 20.0 [14.1, 23.6] | -13.7 [-20.5, -10.8] * |
| T2 | H_on_carve minus the raw carve | 6.1 [3.5, 10.8] | 3.1 / 3.1 | 6.5 [3.0, 10.7] | 0.4 [-0.6, 2.8] |
| T2 | H_only minus the candidate set | 34.2 [31.0, 45.9] | 34.2 / 34.2 | 11.5 [5.8, 17.3] | -22.7 [-32.4, -16.7] * |
| T6 | H_on_carve minus the raw carve | 5.9 [3.0, 10.2] | 0.9 / 0.9 | 6.1 [3.0, 10.8] | 0.2 [-1.0, 3.3] |
| T6 | H_only minus the candidate set | 33.0 [29.2, 48.4] | 33.0 / 33.0 | 9.9 [4.2, 14.5] | -23.1 [-37.0, -17.6] * |

Reading. The silhouette hull does a great deal to the candidate set (13.7 to 23.1 points at B and NP) and still leaves H_only at 11.3 and 10.9 (T2, T6) at B and at 11.5 and 9.9 at NP. On the carve survivors it helps at T0, where the carve keeps far voxels (-6.0 [-9.3, -2.5] at B, -2.4 [-3.3, -0.4] at NP); at T2 and T6 it adds nothing detectable (+0.2 [-2.9, 9.4] and +0.3 [-3.5, 11.0] at B, where the intervals are wide; +0.4 [-0.6, 2.8] and +0.2 [-1.0, 3.3] at NP), which is why the NP scores of H_on_carve at T2 and T6 (6.5 and 6.1) are the raw carve's and not an F7 effect; H_deep picks d = 8 there as well, but has no test-off reference.

## 6. Convex against concave, and where F7 loses (planner's point 3)

The convexity class is `gt_convexity` >= 0.8411 (the cut of the published scorer; a ground-truth quantity, reporting only, never a run-time input): 19 convex items in 12 categories and 27 concave items in 13 categories. The table gives the held-out predictions of the all-items rule procedure split by class, the references on the same items, the paired difference to plane closing (own class bootstrap) and, as a labelled read-out, the procedure fitted within the class (`class-specific LOCO`):

| capture | variant | class | items | cat | LOCO rule [95 %] | signed ip / v3b | plane | gate | minus plane | class-specific LOCO |
|---|---|---|---|---|---|---|---|---|---|---|
| T0 | H_on_carve | convex | 19 | 12 | 7.8 [5.8, 11.9] | 7.7 / 5.7 | 4.9 [2.5, 7.4] | 10.9 [7.3, 14.8] | 2.9 [-0.8, 8.4] | 6.3 [4.8, 11.5] |
| T0 | H_on_carve | concave | 27 | 13 | 23.3 [14.3, 35.5] | 18.6 / 10.4 | 12.7 [6.0, 25.2] | 23.5 [12.9, 36.9] | 10.6 [2.6, 18.5] * | 23.4 [13.9, 34.4] |
| T0 | H_only | convex | 19 | 12 | 10.1 [8.1, 15.5] | 10.1 / 8.7 | 4.9 [2.5, 7.4] | 10.9 [7.3, 14.8] | 5.2 [0.6, 12.5] * | 10.1 [8.1, 15.5] |
| T0 | H_only | concave | 27 | 13 | 23.9 [15.6, 32.4] | 18.5 / 12.9 | 12.7 [6.0, 25.2] | 23.5 [12.9, 36.9] | 11.2 [3.3, 16.7] * | 21.9 [16.7, 34.2] |
| T0 | H_deep | convex | 19 | 12 | 8.5 [6.6, 14.3] | 8.5 / 7.8 | 4.9 [2.5, 7.4] | 10.9 [7.3, 14.8] | 3.5 [-0.5, 11.2] | 7.7 [6.3, 14.3] |
| T0 | H_deep | concave | 27 | 13 | 20.9 [14.1, 29.6] | 18.5 / 12.4 | 12.7 [6.0, 25.2] | 23.5 [12.9, 36.9] | 8.2 [0.1, 15.4] * | 21.1 [15.1, 29.6] |
| T0 | H_free | convex | 19 | 12 | 22.4 [17.1, 39.5] | 21.1 / 22.4 | 4.9 [2.5, 7.4] | 10.9 [7.3, 14.8] | 17.5 [11.1, 36.4] * | 22.4 [17.1, 39.5] |
| T0 | H_free | concave | 27 | 13 | 52.2 [39.3, 67.4] | 51.6 / 52.2 | 12.7 [6.0, 25.2] | 23.5 [12.9, 36.9] | 39.5 [25.9, 59.0] * | 52.2 [39.3, 67.4] |
| T2 | H_on_carve | convex | 19 | 12 | 7.0 [4.6, 16.0] | -5.4 / -5.0 | 6.5 [4.5, 9.0] | 11.8 [5.7, 14.3] | 0.5 [-2.2, 10.4] | 7.6 [5.6, 13.2] |
| T2 | H_on_carve | concave | 27 | 13 | 19.2 [14.3, 49.6] | 9.9 / -16.4 | 11.1 [7.8, 17.1] | 18.0 [13.4, 41.3] | 8.1 [1.6, 36.3] * | 17.6 [13.4, 47.6] |
| T2 | H_only | convex | 19 | 12 | 3.5 [2.2, 10.3] | 0.6 / -0.7 | 6.5 [4.5, 9.0] | 11.8 [5.7, 14.3] | -3.0 [-6.2, 3.4] | 4.5 [2.2, 12.8] |
| T2 | H_only | concave | 27 | 13 | 17.8 [14.6, 29.7] | 13.3 / 6.9 | 11.1 [7.8, 17.1] | 18.0 [13.4, 41.3] | 6.7 [2.7, 18.0] * | 16.2 [13.4, 29.7] |
| T2 | H_deep | convex | 19 | 12 | 6.8 [4.6, 13.7] | -4.8 / -4.7 | 6.5 [4.5, 9.0] | 11.8 [5.7, 14.3] | 0.3 [-2.1, 8.1] | 6.3 [5.2, 17.5] |
| T2 | H_deep | concave | 27 | 13 | 15.5 [13.7, 37.8] | 13.7 / -4.9 | 11.1 [7.8, 17.1] | 18.0 [13.4, 41.3] | 4.4 [0.3, 24.7] * | 16.4 [12.5, 46.3] |
| T2 | H_free | convex | 19 | 12 | 4.6 [3.8, 6.9] | 3.6 / 1.7 | 6.5 [4.5, 9.0] | 11.8 [5.7, 14.3] | -1.9 [-4.6, 1.2] | 4.6 [3.8, 6.9] |
| T2 | H_free | concave | 27 | 13 | 26.3 [24.7, 32.8] | 25.5 / 19.0 | 11.1 [7.8, 17.1] | 18.0 [13.4, 41.3] | 15.2 [8.3, 22.9] * | 26.3 [24.7, 32.8] |
| T6 | H_on_carve | convex | 19 | 12 | 8.1 [7.3, 19.6] | -7.8 / -6.1 | 16.6 [8.6, 19.0] | 10.2 [8.1, 19.3] | -8.5 [-10.7, 10.7] | 7.6 [6.2, 17.1] |
| T6 | H_on_carve | concave | 27 | 13 | 22.3 [12.2, 31.0] | 11.3 / -17.9 | 12.3 [4.6, 15.6] | 12.7 [6.7, 27.9] | 10.0 [1.6, 18.1] * | 17.4 [12.5, 29.0] |
| T6 | H_only | convex | 19 | 12 | 6.7 [3.3, 10.3] | -1.7 / -0.2 | 16.6 [8.6, 19.0] | 10.2 [8.1, 19.3] | -9.9 [-15.0, 1.7] | 4.4 [2.6, 6.9] |
| T6 | H_only | concave | 27 | 13 | 15.0 [11.9, 43.0] | 9.9 / -6.9 | 12.3 [4.6, 15.6] | 12.7 [6.7, 27.9] | 2.7 [-0.7, 27.7] | 18.4 [11.9, 43.0] |
| T6 | H_deep | convex | 19 | 12 | 5.3 [2.6, 11.3] | -2.6 / -3.9 | 16.6 [8.6, 19.0] | 10.2 [8.1, 19.3] | -11.3 [-13.8, 1.2] | 4.7 [3.8, 9.6] |
| T6 | H_deep | concave | 27 | 13 | 15.5 [14.3, 26.8] | 11.4 / -6.4 | 12.3 [4.6, 15.6] | 12.7 [6.7, 27.9] | 3.2 [1.7, 18.5] * | 21.0 [12.9, 45.7] |
| T6 | H_free | convex | 19 | 12 | 12.7 [11.0, 27.3] | -11.7 / -12.7 | 16.6 [8.6, 19.0] | 10.2 [8.1, 19.3] | -3.9 [-7.1, 18.7] | 2.5 [1.5, 7.4] |
| T6 | H_free | concave | 27 | 13 | 13.9 [10.7, 80.7] | 0.5 / -8.2 | 12.3 [4.6, 15.6] | 12.7 [6.7, 27.9] | 1.6 [-1.3, 64.4] | 13.5 [10.5, 80.7] |

Reading. On concave objects F7 loses to plane closing in 10 of the 12 variant x capture rows at rung B (interval above 0); the other two include 0 (T6 H_only +2.7 [-0.7, 27.7], T6 H_free +1.6 [-1.3, 64.4]); on convex objects the point estimates favour H_only at T2 and T6 and H_deep at T6 (also H_on_carve at T6 and H_free at T2 and T6), not H_deep at T2 (+0.3 [-2.1, 8.1]): H_only T2 3.5 [2.2, 10.3] against plane closing 6.5 [4.5, 9.0]; T6 H_only 6.7 [3.3, 10.3] and H_deep 5.3 [2.6, 11.3] against 16.6 [8.6, 19.0]; all these intervals include 0 against plane closing at rung B. Across the three rungs 10 of the 36 convex-class rows have an interval below 0 against plane closing, all at P or NP (file `f7_convexity.csv`). The class-specific read-out for H_free at T6 on convex objects, 2.5 [1.5, 7.4], is the lowest score of the rung-B convex rows (the all-items procedure's scores there are 3.5 or more), but it needs the class at run time and a setting fitted within the class.

**Where H_only loses and wins, by category** (rung B, all items, the in-sample rule pick; the six categories where it loses most to plane closing and the six where it loses least or wins most; one to three items per category, so these are readings, not tests):

*T0*

| category | items | share concave | pick (d2m1) | plane | gate | pick minus plane |
|---|---|---|---|---|---|---|
| lemon | 1 | 0.00 | 25.8 | 2.9 | 2.9 | 22.8 |
| chicken thighs | 3 | 1.00 | 31.0 | 13.7 | 27.6 | 17.3 |
| lime | 1 | 0.00 | 22.5 | 5.7 | 19.8 | 16.8 |
| asparagus | 2 | 1.00 | 26.4 | 10.5 | 43.8 | 15.9 |
| pork chop | 3 | 1.00 | 17.4 | 4.4 | 12.9 | 13.0 |
| tomato slice | 3 | 0.67 | 19.6 | 6.6 | 17.8 | 13.0 |
| edamame | 1 | 1.00 | 31.1 | 27.0 | 61.8 | 4.1 |
| green bean | 3 | 1.00 | 27.4 | 23.3 | 25.2 | 4.1 |
| strawberry | 2 | 1.00 | 11.2 | 7.5 | 9.4 | 3.7 |
| apple | 3 | 0.00 | 7.0 | 7.4 | 8.2 | -0.4 |
| carrot | 1 | 0.00 | 9.1 | 15.2 | 11.3 | -6.0 |
| melons | 2 | 0.00 | 5.7 | 14.8 | 10.9 | -9.1 |


*T2*

| category | items | share concave | pick (d2m1) | plane | gate | pick minus plane |
|---|---|---|---|---|---|---|
| asparagus | 2 | 1.00 | 76.2 | 12.1 | 72.3 | 64.1 |
| green bean | 3 | 1.00 | 35.5 | 17.1 | 60.2 | 18.4 |
| edamame | 1 | 1.00 | 38.3 | 23.9 | 79.9 | 14.4 |
| peach | 2 | 0.00 | 16.5 | 5.8 | 24.2 | 10.7 |
| pork chop | 3 | 1.00 | 13.6 | 5.9 | 13.4 | 7.7 |
| lobster | 1 | 1.00 | 35.5 | 28.0 | 30.8 | 7.5 |
| broccoli | 3 | 1.00 | 19.9 | 22.2 | 22.2 | -2.3 |
| kiwi | 2 | 0.00 | 1.6 | 4.1 | 5.6 | -2.6 |
| sweet potato | 3 | 0.00 | 2.2 | 5.2 | 13.7 | -3.0 |
| onion | 2 | 0.50 | 14.8 | 19.2 | 20.4 | -4.3 |
| carrot | 1 | 0.00 | 12.8 | 22.4 | 8.3 | -9.6 |
| apple | 3 | 0.00 | 1.0 | 13.7 | 8.9 | -12.7 |


*T6*

| category | items | share concave | pick (d4m2) | plane | gate | pick minus plane |
|---|---|---|---|---|---|---|
| asparagus | 2 | 1.00 | 81.9 | 21.5 | 38.4 | 60.4 |
| green bean | 3 | 1.00 | 44.0 | 4.5 | 11.8 | 39.6 |
| edamame | 1 | 1.00 | 100.0 | 71.3 | 83.3 | 28.7 |
| kiwi | 2 | 0.00 | 53.3 | 37.1 | 30.8 | 16.2 |
| strawberry | 2 | 1.00 | 25.1 | 13.1 | 8.8 | 12.0 |
| chicken thighs | 3 | 1.00 | 19.5 | 8.2 | 14.6 | 11.2 |
| melons | 2 | 0.00 | 11.4 | 16.3 | 7.8 | -4.9 |
| sweet potato | 3 | 0.00 | 3.4 | 13.6 | 9.8 | -10.2 |
| onion | 2 | 0.50 | 12.5 | 26.5 | 36.4 | -14.0 |
| lemon | 1 | 0.00 | 1.5 | 16.6 | 19.0 | -15.0 |
| lime | 1 | 0.00 | 1.7 | 16.9 | 21.1 | -15.2 |
| apple | 3 | 0.00 | 3.8 | 21.6 | 12.2 | -17.9 |


## 7. Blends of H with plane closing (planner's point 4)

Log-space blends of H(variant, d, m) with plane closing, weight w on plane closing in {0, 0.25, 0.5, 0.75, 1}; the rule and the leave-one-category-out evaluation cover (d, m, w) jointly. `BS` = plane closing of the same scan, `BT` = plane closing of the T0 scan of the same object (T2 and T6 only; `minus plane at T0` is the difference to plane closing of the T0 scan alone, the best single-scan baseline of round 1). A `w1` pick is plane closing alone.

**BS, all items**

| capture | variant | rule pick (in-sample) | strict pick | LOCO rule [95 %] | signed ip / v3b | p90 ip / v3b | minus plane | minus gate | fold choices | edge (pick; folds) |
|---|---|---|---|---|---|---|---|---|---|---|
| T0 | H_on_carve | d8m8 w0.75: 6.9 [5.1, 15.9] | d8m8 w0.75: 6.9 | 7.1 [5.2, 15.9] | 3.3 / 2.5 | 33.8 / 33.6 | -0.5 [-2.3, 4.0] | -9.0 [-11.0, -4.1] * | on_carve d8m8 w0.75:11; on_carve d8m2 w0.75:6; on_carve d4m2 w0.75:2 (4 distinct) | d=8,m=8; d=8:0.90,m=8:0.52 |
| T0 | H_only | d2m1 w0.75: 6.5 [4.3, 13.5] | d2m1 w0.75: 6.5 | 7.2 [4.4, 13.5] | 4.4 / 2.2 | 33.2 / 29.6 | -0.4 [-2.6, 2.6] | -8.8 [-11.5, -4.4] * | only d2m1 w0.75:14; only d4m1 w0.75:6; only d2m2 w0.75:1 (3 distinct) | d=2,m=1; d=2:0.71,m=1:0.95 |
| T0 | H_deep | d8m5 w0.75: 7.1 [4.8, 16.4] | d2m5 w0.75: 6.8 | 7.1 [4.4, 14.2] | 4.0 / 2.5 | 33.4 / 30.7 | -0.6 [-2.1, 3.7] | -9.0 [-10.8, -4.1] * | deep d8m5 w0.75:6; deep d2m5 w0.75:4; deep d8m3 w0.75:4 (6 distinct) | d=8; d=8:0.62 |
| T0 | H_free | d8m8 w1: 7.7 [4.1, 12.1] | d8m8 w1: 7.7 | 7.7 [4.1, 12.1] | 0.7 / -0.1 | 30.0 / 27.1 | 0.0 [0.0, 0.0] | -8.4 [-12.1, -3.5] * | free d8m8 w1:21 (1 distinct) | d=8,m=8,w=1; d=8:1.00,m=8:1.00,w=1:1.00 |
| T2 | H_on_carve | d8m8 w1: 7.7 [6.0, 12.0] | d8m8 w1: 7.7 | 7.7 [6.0, 12.0] | -0.6 / -3.0 | 25.8 / 22.4 | 0.0 [0.0, 0.0] | -5.5 [-12.0, -0.7] * | on_carve d8m8 w1:21 (1 distinct) | d=8,m=8,w=1; d=8:1.00,m=8:1.00,w=1:1.00 |
| T2 | H_only | d2m3 w0.5: 6.7 [5.0, 14.3] | d2m2 w0.5: 6.4 | 7.3 [5.4, 13.9] | 3.8 / -0.8 | 30.9 / 26.1 | -0.4 [-2.9, 3.4] | -5.9 [-11.8, -1.6] * | only d8m5 w0.75:7; only d2m5 w0.75:6; only d2m3 w0.5:4 (6 distinct) | d=2; d=2:0.57,d=8:0.33 |
| T2 | H_deep | d8m8 w1: 7.7 [6.0, 12.0] | d8m8 w1: 7.7 | 7.9 [6.0, 12.0] | 1.2 / -2.2 | 25.8 / 22.4 | 0.2 [-1.1, 1.6] | -5.3 [-12.1, -0.8] * | deep d8m8 w1:12; deep d8m8 w0.75:9 (2 distinct) | d=8,m=8,w=1; d=8:1.00,m=8:1.00,w=1:0.57 |
| T2 | H_free | d8m8 w1: 7.7 [6.0, 12.0] | d2m1 w0.75: 7.5 | 8.6 [6.2, 12.1] | 4.0 / 0.9 | 25.8 / 22.3 | 0.9 [-0.7, 2.5] | -4.5 [-11.4, 0.0] | free d8m8 w1:12; free d4m1 w0.75:5; free d2m1 w0.75:4 (3 distinct) | d=8,m=8,w=1; d=8:0.57,m=1:0.43,m=8:0.57,w=1:0.57 |
| T6 | H_on_carve | d8m8 w1: 9.5 [7.9, 14.1] | d8m8 w1: 9.5 | 12.5 [9.2, 14.8] | -4.8 / -8.2 | 21.8 / 29.5 | 3.1 [0.0, 5.9] | 1.9 [-4.9, 6.5] | on_carve d8m8 w1:15; on_carve d8m3 w0.75:3; on_carve d8m2 w0.75:1 (5 distinct) | d=8,m=8,w=1; d=8:1.00,m=8:0.76,w=1:0.71 |
| T6 | H_only | d4m8 w0.25: 7.4 [5.3, 14.3] | d4m8 w0.25: 7.4 | 13.5 [8.5, 15.3] | 5.1 / -0.7 | 27.2 / 42.7 | 4.0 [-2.8, 6.3] | 2.8 [-4.9, 6.5] | only d4m8 w0.25:12; only d8m8 w0.75:6; only d2m8 w0.25:2 (4 distinct) | m=8; m=8:0.95 |
| T6 | H_deep | d8m8 w0.75: 8.8 [6.9, 13.3] | d8m8 w0.75: 8.8 | 11.1 [8.9, 13.9] | -1.2 / -4.5 | 21.8 / 32.1 | 1.6 [-1.3, 3.1] | 0.4 [-5.7, 5.1] | deep d8m8 w0.75:9; deep d8m8 w1:9; deep d8m8 w0.5:3 (3 distinct) | d=8,m=8; d=8:1.00,m=8:1.00,w=1:0.43 |
| T6 | H_free | d8m1 w0.75: 8.6 [6.9, 13.4] | d8m1 w0.75: 8.6 | 10.2 [8.2, 13.9] | -3.0 / -5.2 | 20.1 / 30.1 | 0.7 [-2.9, 3.2] | -0.4 [-6.7, 5.0] | free d8m1 w0.75:17; free d8m8 w1:3; free d4m2 w0.75:1 (3 distinct) | d=8,m=1; d=8:0.95,m=1:0.81 |

**BT, all items**

| capture | variant | rule pick (in-sample) | strict pick | LOCO rule [95 %] | signed ip / v3b | p90 ip / v3b | minus plane | minus gate | minus plane at T0 | fold choices | edge (pick; folds) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| T2 | H_on_carve | d8m8 w1: 7.7 [4.1, 12.1] | d8m8 w1: 7.7 | 7.7 [4.1, 12.1] | 0.7 / -0.7 | 30.0 / 27.1 | -0.0 [-2.9, 2.9] | -5.5 [-10.9, -1.7] * | 0.0 [-0.6, 1.5] | on_carve d8m8 w1:19; on_carve d4m5 w0.5:1; on_carve d4m8 w0.75:1 (3 distinct) | d=8,m=8,w=1; d=8:0.90,m=8:0.95,w=1:0.90 |
| T2 | H_only | d8m1 w0.75: 6.5 [3.9, 13.5] | d2m2 w0.75: 6.3 | 6.4 [3.9, 13.5] | 3.7 / 0.6 | 30.7 / 28.9 | -1.4 [-4.4, 3.8] | -6.8 [-11.6, -2.0] * | -1.3 [-3.2, 2.4] | only d8m1 w0.75:16; only d4m2 w0.75:5 (2 distinct) | d=8,m=1; d=8:0.76,m=1:0.76 |
| T2 | H_deep | d8m3 w0.75: 7.5 [5.4, 14.8] | d8m1 w0.75: 7.3 | 8.3 [5.4, 15.9] | 1.7 / -1.3 | 31.2 / 28.8 | 0.6 [-2.4, 4.1] | -4.8 [-10.5, -1.1] * | 0.7 [-0.7, 3.1] | deep d8m3 w0.75:7; deep d8m2 w0.75:6; deep d8m8 w0.75:4 (4 distinct) | d=8; d=8:1.00,m=8:0.38 |
| T2 | H_free | d8m8 w1: 7.7 [4.1, 12.1] | d8m8 w1: 7.7 | 8.6 [5.0, 12.1] | 1.4 / 0.5 | 30.0 / 27.1 | 0.9 [-2.5, 3.0] | -4.6 [-10.8, -1.5] * | 0.9 [0.0, 3.8] | free d8m8 w1:20; free d2m1 w0.75:1 (2 distinct) | d=8,m=8,w=1; d=8:0.95,m=8:0.95,w=1:0.95 |
| T6 | H_on_carve | d8m8 w1: 7.7 [4.1, 12.1] | d8m8 w1: 7.7 | 8.5 [4.9, 12.1] | 0.7 / -0.7 | 30.0 / 26.8 | -1.0 [-7.7, 3.4] | -2.2 [-9.2, 2.9] | 0.8 [0.0, 2.5] | on_carve d8m8 w1:17; on_carve d8m3 w0.75:2; on_carve d8m8 w0.75:2 (3 distinct) | d=8,m=8,w=1; d=8:1.00,m=8:0.90,w=1:0.81 |
| T6 | H_only | d8m2 w0.75: 5.6 [4.0, 12.1] | d2m5 w0.5: 5.4 | 6.8 [5.3, 14.1] | 2.9 / -1.0 | 31.9 / 34.4 | -2.7 [-8.2, 4.9] | -3.8 [-9.6, 3.7] | -0.9 [-2.4, 3.5] | only d8m2 w0.75:8; only d2m5 w0.5:5; only d8m8 w0.75:4 (5 distinct) | d=8; d=8:0.62 |
| T6 | H_deep | d4m3 w0.75: 6.7 [5.1, 11.2] | d2m3 w0.75: 6.6 | 7.5 [5.2, 13.3] | -0.3 / -5.2 | 25.0 / 31.0 | -2.0 [-7.3, 2.1] | -3.1 [-8.6, 1.2] | -0.2 [-3.0, 3.8] | deep d4m3 w0.75:9; deep d8m2 w0.75:6; deep d2m3 w0.75:3 (4 distinct) | - |
| T6 | H_free | d4m2 w0.75: 6.7 [4.4, 11.3] | d2m2 w0.75: 6.6 | 7.9 [6.9, 12.1] | 1.1 / -1.3 | 26.3 / 31.7 | -1.5 [-6.5, 2.0] | -2.7 [-9.0, 1.2] | 0.3 [-3.0, 3.4] | free d8m1 w0.75:8; free d4m1 w0.75:7; free d4m2 w0.75:3 (5 distinct) | d=8:0.38,m=1:0.71 |

Reading. The best blend of each capture scores 6.7 (T0, BS), 6.4 (T2, BT) and 6.1 (T6, BT) under leave-one-category-out against 7.7 for plane closing at T0. Against plane closing of the same capture the H_only differences are -0.4 [-2.6, 2.6] (BS, T0, rule), -1.4 [-4.4, 3.8] (BT, T2) and -2.7 [-8.2, 4.9] (BT, T6); against the T0 baseline -1.3 [-3.2, 2.4] (T2) and -0.9 [-2.4, 3.5] (T6): none excludes 0. The most chosen weight is 0.75 or 1 in 11 of the 12 BS rows and the H part sits at the loosest silhouette (BS: 9 of 12 picks at d = 8, 8 of 12 at m = 8; but 5 of the 12 picks have w = 1, plane closing alone, where d8m8 is only the rule's tie-break; among the 7 picks with w below 1, d = 8 in 4 and m = 8 in 3; section 8): the blend is mostly plane closing with a small correction. The 20 mL and above versions are in `round2b_report.md` (sections 10 and 11): plane closing at T0 5.9 [3.1, 11.2] is not beaten there either by a blend (the BT H_only pick at T6 has 4.8 in-sample and 6.8 [3.7, 8.8] under LOCO).

## 8. How sharply the score depends on d and m; settings at a grid edge (planner's points 5 and 7)

In-sample scores of the 15 settings (rung B, all items, ground-truth masks). `n_within_x` = settings within x points of the best, `spread` = worst minus best of the 15, `worst_neighbour_excess` = the largest rise of the score for one step in d or in m from the best setting:

| capture | variant | best_setting | best | n_within_0.3 | n_within_1 | n_within_2 | spread | worst_neighbour_excess |
|---|---|---|---|---|---|---|---|---|
| T0 | H_deep | d2m2 | 13.61 | 1 | 1 | 3 | 6.72 | 3.39 |
| T0 | H_free | d2m1 | 39.19 | 1 | 1 | 1 | 50.48 | 12.23 |
| T0 | H_on_carve | d2m2 | 13.28 | 1 | 2 | 6 | 6.43 | 1.57 |
| T0 | H_only | d2m1 | 13.99 | 1 | 1 | 1 | 13.50 | 2.63 |
| T2 | H_deep | d2m3 | 9.74 | 1 | 3 | 7 | 4.16 | 2.17 |
| T2 | H_free | d2m1 | 14.73 | 1 | 1 | 1 | 63.37 | 4.46 |
| T2 | H_on_carve | d2m8 | 12.82 | 4 | 12 | 15 | 1.99 | 0.43 |
| T2 | H_only | d2m1 | 9.33 | 1 | 2 | 3 | 15.89 | 1.20 |
| T6 | H_deep | d4m8 | 10.37 | 5 | 9 | 12 | 8.48 | 1.74 |
| T6 | H_free | d2m1 | 12.87 | 1 | 1 | 2 | 37.31 | 2.22 |
| T6 | H_on_carve | d4m8 | 11.64 | 1 | 3 | 4 | 18.04 | 3.05 |
| T6 | H_only | d2m3 | 8.38 | 2 | 2 | 6 | 8.26 | 3.29 |

Two grids as examples (H_only at T2 and at T6, the variant that the ranked lists favour; all 12 grids are in `round2b_report.md` and `tables/f7_grid.csv`):

*H_only, T2, rung B, all items: in-sample score (worse sensor's median APE) by d (rows) and m (columns)*

| score (worse sensor's median APE) | m=1 | m=2 | m=3 | m=5 | m=8 |
|---|---|---|---|---|---|
| d=2 | 9.3 | 10.3 | 11.8 | 16.6 | 19.5 |
| d=4 | 10.5 | 12.7 | 15.3 | 18.8 | 22.4 |
| d=8 | 15.4 | 16.9 | 17.7 | 22.3 | 25.2 |

*H_only, T6, rung B, all items: in-sample score (worse sensor's median APE) by d (rows) and m (columns)*

| score (worse sensor's median APE) | m=1 | m=2 | m=3 | m=5 | m=8 |
|---|---|---|---|---|---|
| d=2 | 15.7 | 10.1 | 8.4 | 11.3 | 9.8 |
| d=4 | 14.2 | 8.5 | 11.7 | 9.8 | 11.4 |
| d=8 | 9.7 | 11.3 | 12.6 | 16.0 | 16.6 |

**Grid edges** (in-sample rule picks at the first or last level of a grid; w = 0 and w = 1 are the plain estimators; rung B, ground-truth masks; `rows with a fold-choice edge` = rows in which a constant is at an edge in at least a third of the folds: 21 for all items, 18 for 20 mL and above):

| family | population | rows | pick at d=2 | pick at d=8 | pick at m=1 | pick at m=8 | pick with no edge | rows with a fold-choice edge | pick at w=0 | pick at w=1 |
|---|---|---|---|---|---|---|---|---|---|---|
| HV | all | 12 | 8 | 2 | 6 | 1 | 1 | 11 |  |  |
| HV | ge20 | 12 | 8 | 3 | 5 | 2 | 1 | 11 |  |  |
| BS | all | 12 | 2 | 9 | 2 | 8 | 0 | 12 | 0 | 5 |
| BS | ge20 | 12 | 1 | 10 | 0 | 10 | 1 | 12 | 1 | 10 |
| BT | all | 8 | 0 | 6 | 1 | 3 | 2 | 7 | 0 | 3 |
| BT | ge20 | 8 | 2 | 6 | 1 | 6 | 0 | 8 | 0 | 6 |

Reading. For the raw H volumes the scores are not flat: the best setting is the only one within 0.3 points in 9 of the 12 rows (the rule's tolerance matters little), 10 of the 12 have at most 3 settings within 1 point, and the worst one-step neighbour of the best setting is at least 1.2 points above it in 11 of 12 rows (H_on_carve at T2 is flat, 0.43, because it removes little; the best neighbour is that far above in 5 rows). The optimum sits at the edge of the grid: the in-sample rule picks have d = 2 in 8 of 12 rows (the grid minima in 10 of 12) and m = 1 in 6 (the grid minima in 5); the fold choices are at an edge in 11 of 12. The T6 grid is not smooth (at d = 2 the score goes 15.7, 10.1, 8.4, 11.3, 9.8 with m), so a minimum at one grid point (d2m3, 8.4 [5.0, 15.2]; the rule pick d4m2 is 8.5 [5.3, 16.3]) rests on 46 items and is within the noise of its neighbours. The blends sit at the loose end (d = 8, m = 8) and at w = 0.75 or w = 1.

## 9. SAM masks (planner's point 6)

Short list (`shortlist.json`, written and committed before any SAM cell was submitted): per variant and capture the in-sample rule pick, the strict pick and the setting chosen by the most folds, without duplicates (up to 3), plus the rule's pick of BS and BT; 36 entries. The SAM cells computed every setting (the settings are columns); only these were read. Rung B, the chain's SAM 3 masks, 92 rows per capture (46 items x 2 sensors; every ground-truth food is found, 59 phantom SAM items are not scored). `mask cost` = SAM minus ground-truth masks, the same setting on the same items, paired; `SAM minus SAM plane` = the setting against plane closing with SAM masks.

| capture | entry | why | n | SAM masks [95 %] | GT masks [95 %] | mask cost (SAM - GT) [95 %] | SAM minus SAM plane | SAM signed ip / v3b | SAM p90 ip / v3b |
|---|---|---|---|---|---|---|---|---|---|
| T0 | (reference) gate | reference | 92 | 18.2 [11.2, 23.9] | 16.1 [10.9, 22.7] | 2.1 [-0.9, 7.0] | 10.3 [3.2, 14.3] * | 12.5 / 10.4 | 44.2 / 48.1 |
| T0 | (reference) carve | reference | 92 | 18.6 [12.4, 25.9] | 16.5 [10.9, 23.5] | 2.2 [-0.9, 7.0] | 10.7 [4.0, 15.8] * | 13.6 / 10.5 | 44.2 / 48.1 |
| T0 | (reference) plane | reference | 92 | 7.9 [3.8, 13.4] | 7.7 [4.1, 12.1] | 0.2 [-1.4, 3.8] | 0.0 [0.0, 0.0] | -0.2 / 0.4 | 33.1 / 30.4 |
| T0 | on_carve HV on_carve d2m2 | rule pick | 92 | 14.1 [9.4, 19.8] | 13.3 [9.1, 19.4] | 0.8 [-2.7, 4.3] | 6.2 [0.8, 10.5] * | 8.1 / 6.7 | 39.1 / 46.7 |
| T0 | on_carve BS on_carve d8m8 w0.75 | rule pick | 92 | 8.2 [5.3, 15.9] | 6.9 [5.1, 15.9] | 1.2 [-1.4, 5.1] | 0.3 [-2.1, 4.7] | 3.8 / 3.2 | 35.4 / 34.7 |
| T0 | only HV only d2m1 | rule pick | 92 | 15.5 [10.7, 21.6] | 14.0 [11.3, 23.9] | 1.5 [-3.7, 4.5] | 7.6 [1.0, 12.5] * | 10.0 / 9.9 | 42.1 / 42.5 |
| T0 | only BS only d2m1 w0.75 | rule pick | 92 | 7.3 [4.9, 13.7] | 6.5 [4.3, 13.5] | 0.8 [-1.0, 4.8] | -0.6 [-2.8, 3.4] | 1.8 / 2.4 | 34.8 / 33.0 |
| T0 | deep HV deep d2m2 | rule pick | 92 | 15.5 [10.8, 20.2] | 13.6 [10.4, 21.9] | 1.9 [-2.8, 3.9] | 7.6 [0.7, 11.6] * | 9.5 / 10.2 | 41.7 / 42.6 |
| T0 | deep BS deep d8m5 w0.75 | rule pick | 92 | 7.9 [5.7, 16.6] | 7.1 [4.8, 16.4] | 0.8 [-1.6, 4.8] | -0.0 [-2.5, 4.2] | 4.5 / 4.8 | 32.8 / 32.7 |
| T0 | free HV free d2m1 | rule pick | 92 | 38.0 [25.6, 47.0] | 39.2 [23.0, 51.6] | -1.2 [-9.9, 6.3] | 30.1 [15.5, 39.9] * | 37.1 / 31.0 | 76.2 / 66.6 |
| T0 | free BS free d8m8 w1 | rule pick | 92 | 7.9 [3.8, 13.4] | 7.7 [4.1, 12.1] | 0.2 [-1.4, 3.8] | 0.0 [0.0, 0.0] | -0.2 / 0.4 | 33.1 / 30.4 |
| T2 | (reference) gate | reference | 92 | 14.5 [10.8, 26.2] | 13.2 [8.9, 21.7] | 1.3 [-2.3, 10.3] | 6.1 [1.7, 16.7] * | 4.2 / -2.9 | 39.1 / 65.0 |
| T2 | (reference) carve | reference | 92 | 15.0 [10.9, 26.2] | 13.6 [9.6, 21.7] | 1.4 [-2.4, 9.2] | 6.6 [2.0, 16.7] * | 4.2 / -2.9 | 41.9 / 65.0 |
| T2 | (reference) plane | reference | 92 | 8.4 [7.1, 14.3] | 7.7 [6.0, 12.0] | 0.7 [-1.1, 3.8] | 0.0 [0.0, 0.0] | -3.1 / -4.4 | 26.0 / 30.4 |
| T2 | (reference) plane_T0 | reference | 92 | 7.9 [3.8, 13.4] | 7.7 [4.1, 12.1] | 0.2 [-1.4, 3.8] | -0.5 [-3.9, 3.1] | -0.2 / 0.4 | 33.1 / 30.4 |
| T2 | on_carve HV on_carve d8m1 | rule pick | 92 | 15.0 [10.9, 57.6] | 12.8 [9.0, 26.9] | 2.2 [-0.8, 32.1] | 6.6 [1.1, 45.4] * | -5.5 / -13.4 | 58.4 / 85.8 |
| T2 | on_carve HV on_carve d2m8 | strict pick | 92 | 15.9 [10.3, 35.8] | 12.8 [8.4, 25.0] | 3.1 [-1.9, 18.4] | 7.5 [1.0, 25.5] * | 0.6 / -9.9 | 43.2 / 77.3 |
| T2 | on_carve BS on_carve d8m8 w1 | rule pick | 92 | 8.4 [7.1, 14.3] | 7.7 [6.0, 12.0] | 0.7 [-1.1, 3.8] | 0.0 [0.0, 0.0] | -3.1 / -4.4 | 26.0 / 30.4 |
| T2 | on_carve BT on_carve d8m8 w1 | rule pick | 92 | 7.9 [3.8, 13.4] | 7.7 [4.1, 12.1] | 0.2 [-1.4, 3.8] | -0.5 [-3.9, 3.1] | -0.2 / 0.4 | 33.1 / 30.4 |
| T2 | only HV only d2m1 | rule pick | 92 | 16.3 [8.2, 26.6] | 9.3 [4.7, 15.2] | 7.0 [-0.4, 15.7] | 7.9 [0.1, 18.2] * | -0.9 / -5.3 | 50.3 / 68.4 |
| T2 | only BS only d2m3 w0.5 | rule pick | 92 | 8.3 [6.5, 13.2] | 6.7 [5.0, 14.3] | 1.7 [-2.7, 4.6] | -0.1 [-3.7, 2.7] | 3.0 / -1.9 | 31.6 / 36.6 |
| T2 | only BT only d8m1 w0.75 | rule pick | 92 | 8.7 [5.6, 14.5] | 6.5 [3.9, 13.5] | 2.2 [-2.3, 5.1] | 0.3 [-4.1, 3.3] | 1.4 / -1.0 | 33.4 / 26.9 |
| T2 | deep HV deep d2m3 | rule pick | 92 | 13.5 [9.7, 27.0] | 9.7 [7.7, 22.5] | 3.8 [-1.2, 16.2] | 5.1 [-0.4, 18.8] | -0.1 / -7.1 | 39.7 / 70.1 |
| T2 | deep BS deep d8m8 w1 | rule pick | 92 | 8.4 [7.1, 14.3] | 7.7 [6.0, 12.0] | 0.7 [-1.1, 3.8] | 0.0 [0.0, 0.0] | -3.1 / -4.4 | 26.0 / 30.4 |
| T2 | deep BT deep d8m3 w0.75 | rule pick | 92 | 8.8 [5.3, 13.6] | 7.5 [5.4, 14.8] | 1.2 [-3.0, 3.3] | 0.4 [-3.3, 2.6] | 1.7 / -3.7 | 31.7 / 31.8 |
| T2 | free HV free d2m1 | rule pick | 92 | 18.4 [12.5, 26.4] | 14.7 [6.5, 24.9] | 3.6 [-5.7, 12.8] | 10.0 [1.8, 17.1] * | 3.8 / 0.1 | 46.9 / 66.0 |
| T2 | free BS free d8m8 w1 | rule pick | 92 | 8.4 [7.1, 14.3] | 7.7 [6.0, 12.0] | 0.7 [-1.1, 3.8] | 0.0 [0.0, 0.0] | -3.1 / -4.4 | 26.0 / 30.4 |
| T2 | free BT free d8m8 w1 | rule pick | 92 | 7.9 [3.8, 13.4] | 7.7 [4.1, 12.1] | 0.2 [-1.4, 3.8] | -0.5 [-3.9, 3.1] | -0.2 / 0.4 | 33.1 / 30.4 |
| T6 | (reference) gate | reference | 92 | 20.0 [11.5, 27.4] | 10.7 [7.9, 16.9] | 9.3 [2.2, 14.8] * | 6.5 [-4.2, 14.1] | -3.8 / -6.9 | 59.2 / 51.2 |
| T6 | (reference) carve | reference | 92 | 22.2 [13.6, 35.0] | 15.3 [10.2, 21.1] | 6.9 [1.1, 14.3] * | 8.7 [-2.3, 18.5] | -1.7 / -3.2 | 59.2 / 51.2 |
| T6 | (reference) plane | reference | 92 | 13.5 [8.7, 18.3] | 9.5 [7.9, 14.1] | 4.0 [-0.2, 7.6] | 0.0 [0.0, 0.0] | -10.4 / -5.6 | 59.2 / 44.3 |
| T6 | (reference) plane_T0 | reference | 92 | 7.9 [3.8, 13.4] | 7.7 [4.1, 12.1] | 0.2 [-1.4, 3.8] | -5.6 [-10.4, 1.3] | -0.2 / 0.4 | 33.1 / 30.4 |
| T6 | on_carve HV on_carve d4m8 | rule pick | 92 | 15.7 [11.9, 39.8] | 11.6 [9.2, 26.6] | 4.1 [-3.9, 21.2] | 2.2 [-3.8, 24.2] | -9.9 / -15.7 | 76.7 / 70.6 |
| T6 | on_carve HV on_carve d8m8 | most LOCO folds | 92 | 14.4 [11.6, 35.5] | 11.9 [9.7, 18.4] | 2.5 [-0.4, 20.6] | 1.0 [-4.3, 21.6] | -8.3 / -10.5 | 71.7 / 67.4 |
| T6 | on_carve BS on_carve d8m8 w1 | rule pick | 92 | 13.5 [8.7, 18.3] | 9.5 [7.9, 14.1] | 4.0 [-0.2, 7.6] | 0.0 [0.0, 0.0] | -10.4 / -5.6 | 59.2 / 44.3 |
| T6 | on_carve BT on_carve d8m8 w1 | rule pick | 92 | 7.9 [3.8, 13.4] | 7.7 [4.1, 12.1] | 0.2 [-1.4, 3.8] | -5.6 [-10.4, 1.3] | -0.2 / 0.4 | 33.1 / 30.4 |
| T6 | only HV only d4m2 | rule pick | 92 | 15.5 [7.2, 34.1] | 8.5 [5.3, 16.3] | 7.0 [-0.5, 19.7] | 2.0 [-8.1, 17.8] | -4.6 / -13.5 | 72.6 / 78.8 |
| T6 | only HV only d2m3 | strict pick | 92 | 15.5 [7.4, 29.5] | 8.4 [5.0, 15.2] | 7.1 [-1.2, 15.9] | 2.0 [-8.5, 13.1] | -4.0 / -12.7 | 70.9 / 65.0 |
| T6 | only BS only d4m8 w0.25 | rule pick | 92 | 12.5 [6.8, 18.6] | 7.4 [5.3, 14.3] | 5.2 [-0.8, 8.1] | -1.0 [-10.8, 5.5] | 1.2 / 0.9 | 48.7 / 39.7 |
| T6 | only BT only d8m2 w0.75 | rule pick | 92 | 8.9 [4.4, 14.1] | 5.6 [4.0, 12.1] | 3.3 [-0.8, 5.8] | -4.6 [-10.6, 1.4] | -0.9 / -2.4 | 29.4 / 29.5 |
| T6 | deep HV deep d8m3 | rule pick | 92 | 12.6 [10.6, 31.8] | 10.4 [7.6, 18.6] | 2.2 [-1.1, 17.0] | -0.9 [-6.3, 16.7] | -3.2 / -6.6 | 65.8 / 72.3 |
| T6 | deep HV deep d4m8 | strict pick | 92 | 14.6 [9.9, 24.9] | 10.4 [8.5, 16.2] | 4.2 [-0.2, 11.8] | 1.1 [-6.7, 10.3] | -2.5 / -5.3 | 61.8 / 55.2 |
| T6 | deep BS deep d8m8 w0.75 | rule pick | 92 | 12.6 [9.8, 15.5] | 8.8 [6.9, 13.3] | 3.8 [0.5, 6.0] * | -0.9 [-3.6, 2.6] | -9.5 / -7.0 | 57.5 / 42.7 |
| T6 | deep BT deep d4m3 w0.75 | rule pick | 92 | 9.1 [6.5, 14.4] | 6.7 [5.1, 11.2] | 2.4 [-0.3, 6.1] | -4.4 [-8.7, 2.0] | -3.7 / -5.8 | 44.7 / 32.0 |
| T6 | free HV free d2m1 | rule pick | 92 | 27.1 [13.0, 58.0] | 12.9 [11.2, 34.1] | 14.2 [1.4, 38.1] * | 13.6 [0.1, 43.9] * | -15.0 / -27.1 | 90.8 / 90.8 |
| T6 | free BS free d8m1 w0.75 | rule pick | 92 | 13.1 [8.5, 17.9] | 8.6 [6.9, 13.4] | 4.4 [0.3, 9.3] * | -0.4 [-3.4, 4.6] | -9.7 / -5.8 | 57.6 / 51.4 |
| T6 | free BT free d4m2 w0.75 | rule pick | 92 | 8.5 [6.7, 12.7] | 6.7 [4.4, 11.3] | 1.7 [-0.9, 4.9] | -5.0 [-10.1, 1.4] | -0.8 / -1.5 | 28.9 / 27.1 |

| capture | rows_common | rows_gt | rows_sam | views_used_share_sam | views_used_share_gt | pts_outside_frac_median_sam | pts_outside_frac_median_gt |
|---|---|---|---|---|---|---|---|
| T0 | 92 | 92 | 92 | 1.000 | 1.000 | 0.006 | 0.003 |
| T2 | 92 | 92 | 92 | 1.000 | 1.000 | 0.011 | 0.006 |
| T6 | 92 | 92 | 92 | 0.977 | 1.000 | 0.022 | 0.014 |

Reading. With the chain's masks the H volumes are never significantly better than plane closing with the same masks (`SAM minus SAM plane` is above 0 or includes 0 in every H row, although some blend point estimates are below, e.g. BT H_only at T6 -4.6 [-10.6, 1.4]; the rows with an interval above 0 are the four raw H volumes at T0, the raw H volumes at T2 except H_deep (H_only d2m1 at T2 +7.9 [0.1, 18.2]) and H_free at T6); the raw H_only settings lose 7.0 points to the masks at T2 and T6 (16.3 [8.2, 26.6] against 9.3 [4.7, 15.2], and 15.5 [7.2, 34.1] against 8.5 [5.3, 16.3]; intervals of the cost include 0: -0.4 and -0.5 at the lower ends), plane closing 0.7 [-1.1, 3.8] at T2 and 4.0 [-0.2, 7.6] at T6, the shipped gate 9.3 [2.2, 14.8] at T6 (significant). H_only and H_free lose clearly more to the masks than plane closing does at T2 and T6 (H_free at T6 14.2 [1.4, 38.1], the only raw-row cost interval that excludes 0), H_on_carve and H_deep about as much or less (the silhouette is what H_only and H_free are built from). At T6 the SAM masks leave 0.977 of the views usable against 1.000 and the alignment diagnostic is higher (median share of cloud points outside the dilated mask 0.022 against 0.014).

## 10. The ranked list next to the round-1 baselines (planner's point 8)

Candidates ranked by leave-one-category-out score (worse sensor's median APE; rung B, ground-truth masks, all items), the round-1 baselines (shipped gate, forced carve, plane closing, and plane closing at T0 for T2 and T6) marked `round-1 baseline`: no fitted constant, their score is their plain median. `minus plane` is the paired difference to plane closing of the SAME capture (for the two-scan blends the T0 baseline row is the relevant single-scan comparison). Entries marked `[rule]` / `[strict]` are the procedures of 0.3; `H` = raw H volumes, `H + plane (same scan)` = BS, `H + plane (T0 scan)` = BT. The 20 mL and above lists are in `round2b_report.md` (sections 21 to 23).

**T0**

| rank | entry | score [95 %] | signed ip / v3b | minus plane [95 %] | folds / note |
|---|---|---|---|---|---|
| 1 | H + plane (same scan): only [strict] | 6.7 [4.2, 13.5] | 3.5 / 2.2 | -1.0 [-2.9, 2.6] | only d2m1 w0.75:18; only d4m1 w0.75:3 |
| 2 | H + plane (same scan): deep [rule] | 7.1 [4.4, 14.2] | 4.0 / 2.5 | -0.6 [-2.1, 3.7] | deep d8m5 w0.75:6; deep d2m5 w0.75:4; deep d8m3 w0.75:4 |
| 3 | H + plane (same scan): on_carve [rule] | 7.1 [5.2, 15.9] | 3.3 / 2.5 | -0.5 [-2.3, 4.0] | on_carve d8m8 w0.75:11; on_carve d8m2 w0.75:6; on_carve d4m2 w0.75:2 |
| 4 | H + plane (same scan): only [rule] | 7.2 [4.4, 13.5] | 4.4 / 2.2 | -0.4 [-2.6, 2.6] | only d2m1 w0.75:14; only d4m1 w0.75:6; only d2m2 w0.75:1 |
| 5 | H + plane (same scan): on_carve [strict] | 7.3 [5.2, 15.0] | 3.4 / 2.6 | -0.4 [-2.4, 3.0] | on_carve d8m8 w0.75:10; on_carve d2m8 w0.75:4; on_carve d2m2 w0.75:3 |
| 6 | H + plane (same scan): deep [strict] | 7.4 [4.5, 13.5] | 3.7 / 1.8 | -0.3 [-2.2, 2.9] | deep d2m5 w0.75:7; deep d4m1 w0.75:6; deep d2m1 w0.75:5 |
| 7 | plane closing | 7.7 [4.1, 12.1] | 0.7 / -0.1 | 0.0 [0.0, 0.0] |  |
| 8 | H + plane (same scan): free [rule] | 7.7 [4.1, 12.1] | 0.7 / -0.1 | 0.0 [0.0, 0.0] | free d8m8 w1:21 |
| 9 | H + plane (same scan): free [strict] | 7.7 [4.1, 12.1] | 0.7 / -0.1 | 0.0 [0.0, 0.0] | free d8m8 w1:21 |
| 10 | H: deep [rule] | 13.5 [10.0, 20.9] | 12.3 / 10.7 | 5.8 [1.1, 11.9] * | deep d2m2:15; deep d2m1:6 |
| 11 | H: on_carve [rule] | 14.0 [9.1, 20.2] | 10.7 / 6.9 | 6.3 [1.5, 11.7] * | on_carve d2m2:17; on_carve d2m3:4 |
| 12 | H: only [rule] | 14.0 [11.3, 23.9] | 12.1 / 11.6 | 6.3 [2.2, 13.6] * | only d2m1:21 |
| 13 | H: only [strict] | 14.0 [11.3, 23.9] | 12.1 / 11.6 | 6.3 [2.2, 13.6] * | only d2m1:21 |
| 14 | H: on_carve [strict] | 14.5 [8.9, 22.8] | 10.7 / 6.7 | 6.9 [1.6, 12.2] * | on_carve d2m2:16; on_carve d2m1:4; on_carve d2m3:1 |
| 16 | shipped gate | 16.1 [10.9, 22.7] | 12.7 / 10.5 | 8.4 [3.5, 12.1] * |  |
| 17 | forced carve | 16.5 [10.9, 23.5] | 12.9 / 10.7 | 8.8 [3.8, 13.2] * |  |

**T2**

| rank | entry | score [95 %] | signed ip / v3b | minus plane [95 %] | folds / note |
|---|---|---|---|---|---|
| 1 | H + plane (T0 scan): only [rule] | 6.4 [3.9, 13.5] | 3.7 / 0.6 | -1.4 [-4.4, 3.8] | only d8m1 w0.75:16; only d4m2 w0.75:5 |
| 2 | H + plane (T0 scan): only [strict] | 6.6 [4.0, 14.9] | 1.6 / 0.3 | -1.1 [-3.9, 3.5] | only d2m2 w0.75:7; only d2m3 w0.75:7; only d8m1 w0.75:5 |
| 3 | H + plane (same scan): only [rule] | 7.3 [5.4, 13.9] | 3.8 / -0.8 | -0.4 [-2.9, 3.4] | only d8m5 w0.75:7; only d2m5 w0.75:6; only d2m3 w0.5:4 |
| 4 | H + plane (same scan): only [strict] | 7.6 [5.0, 13.2] | 4.2 / -1.1 | -0.1 [-2.9, 3.5] | only d2m2 w0.5:12; only d2m3 w0.5:5; only d8m5 w0.75:2 |
| 5 | plane closing at T0 (single scan) | 7.7 [4.1, 12.1] | 0.7 / -0.1 | -0.0 [-3.0, 2.8] |  |
| 6 | H + plane (T0 scan): on_carve [rule] | 7.7 [4.1, 12.1] | 0.7 / -0.7 | -0.0 [-2.9, 2.9] | on_carve d8m8 w1:19; on_carve d4m5 w0.5:1; on_carve d4m8 w0.75:1 |
| 7 | plane closing | 7.7 [6.0, 12.0] | -0.6 / -3.0 | 0.0 [0.0, 0.0] |  |
| 8 | H + plane (same scan): on_carve [rule] | 7.7 [6.0, 12.0] | -0.6 / -3.0 | 0.0 [0.0, 0.0] | on_carve d8m8 w1:21 |
| 9 | H + plane (same scan): on_carve [strict] | 7.7 [6.0, 12.0] | -0.6 / -3.0 | 0.0 [0.0, 0.0] | on_carve d8m8 w1:21 |
| 10 | H + plane (T0 scan): deep [strict] | 7.7 [5.3, 15.4] | 2.2 / -2.7 | 0.0 [-2.6, 4.4] | deep d2m5 w0.75:9; deep d4m5 w0.75:4; deep d8m3 w0.75:4 |
| 11 | H + plane (same scan): deep [rule] | 7.9 [6.0, 12.0] | 1.2 / -2.2 | 0.2 [-1.1, 1.6] | deep d8m8 w1:12; deep d8m8 w0.75:9 |
| 12 | H + plane (T0 scan): on_carve [strict] | 8.1 [5.0, 12.5] | 1.7 / 0.1 | 0.4 [-2.1, 3.9] | on_carve d8m8 w1:10; on_carve d2m8 w0.5:4; on_carve d4m8 w0.75:4 |
| 13 | H + plane (T0 scan): deep [rule] | 8.3 [5.4, 15.9] | 1.7 / -1.3 | 0.6 [-2.4, 4.1] | deep d8m3 w0.75:7; deep d8m2 w0.75:6; deep d8m8 w0.75:4 |
| 14 | H + plane (same scan): deep [strict] | 8.4 [6.3, 12.1] | 1.6 / -1.8 | 0.7 [-0.7, 3.2] | deep d8m8 w1:11; deep d8m8 w0.75:6; deep d4m1 w0.75:3 |
| 23 | shipped gate | 13.2 [8.9, 21.7] | 4.5 / -3.6 | 5.5 [0.7, 12.0] * |  |
| 24 | forced carve | 13.6 [9.6, 21.7] | 4.5 / -3.6 | 5.9 [1.1, 12.7] * |  |

**T6**

| rank | entry | score [95 %] | signed ip / v3b | minus plane [95 %] | folds / note |
|---|---|---|---|---|---|
| 1 | H + plane (T0 scan): only [strict] | 6.1 [4.8, 12.0] | 1.8 / -1.7 | -3.3 [-8.7, 1.6] | only d2m5 w0.5:12; only d8m2 w0.75:9 |
| 2 | H + plane (T0 scan): only [rule] | 6.8 [5.3, 14.1] | 2.9 / -1.0 | -2.7 [-8.2, 4.9] | only d8m2 w0.75:8; only d2m5 w0.5:5; only d8m8 w0.75:4 |
| 3 | H + plane (T0 scan): deep [rule] | 7.5 [5.2, 13.3] | -0.3 / -5.2 | -2.0 [-7.3, 2.1] | deep d4m3 w0.75:9; deep d8m2 w0.75:6; deep d2m3 w0.75:3 |
| 4 | plane closing at T0 (single scan) | 7.7 [4.1, 12.1] | 0.7 / -0.1 | -1.8 [-8.2, 3.4] |  |
| 5 | H + plane (T0 scan): deep [strict] | 7.7 [5.4, 11.9] | -0.3 / -5.2 | -1.8 [-7.3, 2.2] | deep d4m3 w0.75:12; deep d2m3 w0.75:6; deep d4m2 w0.75:2 |
| 6 | H + plane (T0 scan): free [rule] | 7.9 [6.9, 12.1] | 1.1 / -1.3 | -1.5 [-6.5, 2.0] | free d8m1 w0.75:8; free d4m1 w0.75:7; free d4m2 w0.75:3 |
| 7 | H + plane (T0 scan): free [strict] | 8.0 [6.8, 12.9] | -0.0 / -0.9 | -1.4 [-6.6, 3.5] | free d2m2 w0.75:8; free d4m1 w0.75:6; free d4m2 w0.75:6 |
| 8 | H + plane (T0 scan): on_carve [strict] | 8.4 [5.7, 14.4] | 0.2 / -5.1 | -1.1 [-6.6, 4.5] | on_carve d8m3 w0.75:8; on_carve d8m8 w1:8; on_carve d8m5 w0.75:4 |
| 9 | H + plane (T0 scan): on_carve [rule] | 8.5 [4.9, 12.1] | 0.7 / -0.7 | -1.0 [-7.7, 3.4] | on_carve d8m8 w1:17; on_carve d8m3 w0.75:2; on_carve d8m8 w0.75:2 |
| 10 | plane closing | 9.5 [7.9, 14.1] | -4.8 / -3.3 | 0.0 [0.0, 0.0] |  |
| 11 | H + plane (same scan): free [strict] | 9.7 [7.9, 13.5] | -4.1 / -5.2 | 0.2 [-3.8, 2.0] | free d8m1 w0.75:18; free d2m2 w0.75:1; free d2m3 w0.75:1 |
| 12 | H + plane (same scan): free [rule] | 10.2 [8.2, 13.9] | -3.0 / -5.2 | 0.7 [-2.9, 3.2] | free d8m1 w0.75:17; free d8m8 w1:3; free d4m2 w0.75:1 |
| 13 | shipped gate | 10.7 [7.9, 16.9] | -0.1 / -1.2 | 1.2 [-5.1, 6.8] |  |
| 14 | H: only [rule] | 10.9 [6.7, 16.3] | 2.7 / -1.5 | 1.5 [-6.8, 7.7] | only d4m2:14; only d2m3:3; only d4m5:3 |
| 28 | forced carve | 15.3 [10.2, 21.1] | 4.2 / 5.0 | 5.8 [-3.2, 12.1] |  |

Count of the comparisons against plane closing whose interval excludes 0 (the multiplicity to weigh; rule and strict procedures; HV = 12 per population and rung, BS 12, BT 8):

| family | population | rung | procedure | comparisons | interval below 0 (better than plane) | interval above 0 (worse than plane) |
|---|---|---|---|---|---|---|
| HV | all | B | rule | 12 | 0 | 5 |
| HV | all | B | strict | 12 | 0 | 5 |
| HV | all | NP | rule | 12 | 0 | 5 |
| HV | all | NP | strict | 12 | 0 | 5 |
| HV | all | P | rule | 12 | 0 | 4 |
| HV | all | P | strict | 12 | 0 | 4 |
| HV | ge20 | B | rule | 12 | 0 | 4 |
| HV | ge20 | B | strict | 12 | 0 | 4 |
| HV | ge20 | NP | rule | 12 | 0 | 5 |
| HV | ge20 | NP | strict | 12 | 0 | 5 |
| HV | ge20 | P | rule | 12 | 0 | 3 |
| HV | ge20 | P | strict | 12 | 0 | 3 |
| BS | all | B | rule | 12 | 0 | 0 |
| BS | all | B | strict | 12 | 0 | 0 |
| BS | all | NP | rule | 12 | 0 | 0 |
| BS | all | NP | strict | 12 | 0 | 0 |
| BS | all | P | rule | 12 | 0 | 0 |
| BS | all | P | strict | 12 | 0 | 0 |
| BS | ge20 | B | rule | 12 | 0 | 2 |
| BS | ge20 | B | strict | 12 | 0 | 2 |
| BS | ge20 | NP | rule | 12 | 0 | 0 |
| BS | ge20 | NP | strict | 12 | 0 | 0 |
| BS | ge20 | P | rule | 12 | 0 | 0 |
| BS | ge20 | P | strict | 12 | 0 | 0 |
| BT | all | B | rule | 8 | 0 | 0 |
| BT | all | B | strict | 8 | 0 | 0 |
| BT | all | NP | rule | 8 | 0 | 0 |
| BT | all | NP | strict | 8 | 0 | 0 |
| BT | all | P | rule | 8 | 0 | 0 |
| BT | all | P | strict | 8 | 0 | 0 |
| BT | ge20 | B | rule | 8 | 0 | 0 |
| BT | ge20 | B | strict | 8 | 0 | 0 |
| BT | ge20 | NP | rule | 8 | 0 | 0 |
| BT | ge20 | NP | strict | 8 | 0 | 0 |
| BT | ge20 | P | rule | 8 | 0 | 0 |
| BT | ge20 | P | strict | 8 | 0 | 0 |


## 11. Components, and the six flagged scenes (A5)

Component budget of the in-sample rule pick of each variant and capture (rung B, ip, median % of V_true) next to the stock gate's and the forced carve's own budgets, for all 46 scenes and without the six flagged scenes s998000, s998025, s998048, s998057, s998059, s998061 (their truth VOLUME is exact; the split into components is not, because their truth solid has interior surfaces: `docs/VOL_DIAL.md` 3.10 (f)). The tables for T0 and T6, the other sensor and rungs P / NP are in `tables/f7_components_all.csv` and `tables/f7_components_without_flagged.csv` (columns `n_flagged_scenes`, `scenes_set`). The volume-error tables of sections 3 to 10 are NOT restricted (the volume is exact); their sensitivity without the six scenes is in `tables_without_flagged/`: the count against plane closing is 0 below and 27 above for the raw H rows, and 0 and 0 for both blend families.

**T2, all 46 scenes (the six flagged scenes included)**

| component | H_deep|d2m3 | H_on_carve|d8m1 | H_only|d2m1 | forced carve | gate (stock) |
|---|---|---|---|---|---|
| support | -0.0 | -0.0 | -0.0 | -0.0 | -0.0 |
| top | -2.3 | -3.1 | 0.7 | -3.1 | -3.1 |
| side | -1.7 | -4.2 | 0.2 | -4.1 | -4.1 |
| bottom_vis | 0.1 | -0.0 | -0.0 | 0.9 | 0.9 |
| hidden | 2.2 | 2.1 | 0.9 | 2.8 | 2.8 |
| neighbour | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| far | 0.2 | 0.0 | 0.0 | 1.5 | 1.5 |
| deep | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| shell | 0.0 | 0.0 | 0.0 | 5.4 | 5.3 |
| mesh_closing | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| hidden_model | 0.0 | 0.0 | 0.0 | -5.9 | -6.2 |
| residual | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| total | 4.2 | 0.8 | 2.4 | 4.5 | 4.5 |

**T2, without the six flagged scenes (40 scenes)**

| component | H_deep|d2m3 | H_on_carve|d8m1 | H_only|d2m1 | forced carve | gate (stock) |
|---|---|---|---|---|---|
| support | -0.0 | -0.0 | -0.0 | 0.0 | 0.0 |
| top | -1.3 | -2.6 | 1.8 | -2.6 | -2.6 |
| side | -1.1 | -3.0 | 0.4 | -3.0 | -3.0 |
| bottom_vis | 0.3 | 0.2 | 0.0 | 1.2 | 1.2 |
| hidden | 2.2 | 2.1 | 0.9 | 3.0 | 3.0 |
| neighbour | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| far | 0.1 | 0.0 | 0.0 | 1.2 | 1.2 |
| deep | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| shell | 0.0 | 0.0 | 0.0 | 5.4 | 5.4 |
| mesh_closing | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| hidden_model | 0.0 | 0.0 | 0.0 | -6.1 | -6.4 |
| residual | -0.0 | -0.0 | -0.0 | -0.0 | -0.0 |
| total | 2.0 | -0.4 | 1.9 | 4.2 | 4.2 |

Reading. The H volumes have no shell, hidden-model or mesh-closing terms by construction (zero); the silhouette leaves almost no far component (0.0 to 0.2 against 1.5 for the stock gate) and the median top, side and hidden components of the three picks are within 4.2 % in absolute value while their scores are 9.3 to 12.8: the error of the H volumes is scatter around small component medians, not one large offset. At T2 (ip, rung B, the tables above) removing the six scenes moves the medians of top and side by up to 1.2 points and the totals by 0.3 to 2.2 points, with the same ordering of the totals of the three picks; in the other component tables (T0, T6, v3b, P, NP; `tables/f7_components_*.csv`) the shifts are larger and the ordering of the totals can change.

## 12. Limits, artefacts and what was not done

* **Raw volumes only.** H volumes carry no shell model, hidden-volume term or scale (A5). The in-sample scatter read-out (median APE after removing each sensor's signed median, one constant fitted on the same items) is 8.1 / 9.4 (ip / v3b) for the H_only pick at T2, 8.2 / 9.0 at T6, 10.2 / 11.9 for H_deep at T2 (`pick_scatter_*` in `tables/f7_hv_best.csv`): a fitted scale would not bring the raw H volumes to 5 % at rung B either (at NP the scatter is 4.4 for H_deep at T6 and 4.9 for H_on_carve at T6).
* **Pose-error compensation (section 4) is a property of the simulated pose noise** (recipe v2 for all three captures, A3 item 4; the other session reports that a pose model matched to real scans removes the T6 loss, `docs/VOL_DIAL.md` 0.9 H3): the B-chosen H_only and H_free settings may change with a different pose model; P and NP show what exact poses do.
* **Grid.** d = 2 is the first level and the optimum for the raw H rows (8 of 12); d below 2 pixels (or a vote threshold as a fraction of the views) and H_deep's own test-off reference were not measured. The pre-registered analytic tests (`docs/VOL_DIAL.md` 3.4) say d = 0 erodes by the raster of the digital mask.
* **Statistical power.** 21 categories (18 for 20 mL and above), one to three items each; the paired intervals of the raw H rows are about +-5 points or wider at rung B (about +-8 at the median) and +-1 to +-4 for the blends, which are correlated with plane closing, so a real gain below about 3 points cannot show for the raw H rows. The counts of comparisons (72 + 72 + 48 = 192 against plane closing for the rule procedure) are all reported; about 5 of 192 intervals would lie below 0 by chance if nothing differed (the comparisons are strongly correlated, so this is a loose guide), and none of the raw H and blend rows does.
* **The DEV set** is the 46 scenes of round 1 (the five dead scenes are not used; the re-drawn scenes of MAIN/mf3d are not used); 59 phantom SAM items are not scored; the NP rows of the two sensors are identical by construction.
* **H_free** has no component budget (its grid has another layer count), is the uncapped visual hull and is far too large at T0 (39.2 [23.0, 51.6]).
* **The flagged scenes** (section 11): volumes exact, component splits not.
* **`gt_convexity`** is a ground-truth quantity of the published scorer; a run-time use would need an estimate of convexity from the scan, which the chain does not have.
* **Not done:** no setting, variant or weight is chosen; no knob of 2a is combined with F7; no TEST object, real scan, G3 or G4; no `pipeline/foodscan/` file touched.
* **Harness and simulator.** No harness artefact was found: every column the harness shares with round 1 is identical to 0.0 mL, the F7 entries are complete, the budgets close to 1e-13 mL, the three-scene wiring values are reproduced. The simulator-side effects that shape the numbers are the pose noise (section 4), the truth solids with interior surfaces (section 11) and the near-plane failures that removed five DEV scenes (the scored set lacks them).

## 13. Files and commits

Inputs and gates: `results/voldial/round2b/inputs/` (spec, cell lists, `inputs_check.json`), `checks.json`, `checks_sam.json`, `r2b_report.json`, `r2b_sam_report.json`. Rows: `r2b_items.csv`, `r2b_sam_items.csv`, `r2b_hullbudget.csv.gz`, `r2b_sam_hullbudget.csv.gz`, `r2b_scenes.csv`, `r2b_sam_scenes.csv`; cost: `cost_r2b.json`, `cost_r2b_sam.json`, `sacct_r2b.txt`, `sacct_r2b_sam.txt`. Tables: `tables/` (HV, BS, BT best rows, grid, robustness, convexity, categories, fixed settings at the rungs, rung gaps, ranked lists, drops, diagnostics, components), `tables_without_flagged/` (the same without the six scenes), `tables_sam/`, `shortlist.json`, `round2b_report.md` (every table, rendered by `pipeline/tools/voldial_r2b_md.py`). Code: `pipeline/eval/voldial_r2b.py`, `pipeline/tools/voldial_r2b_{inputs,run,md,numcheck}.py`, `pipeline/tests/test_voldial_r2b.py` (18 tests), `scripts/voldial_r2b_fetch.sh`. Reproduce: `bash scripts/voldial_r2b_fetch.sh r2b results/voldial/round2b/inputs/cells_2b_gt.tsv`, then `python3 -m tools.voldial_r2b_run check|tables|sam` and `tools.voldial_r2b_md` (`/home/nate/data/foodseg_main/voldial/STATUS_2b.md`, outside git, has the commands). Commits (branch worktree-state-of-work-and-fixes, nothing pushed, no attribution lines): amendment A5 4dc40e1e; readings, spec and inputs 387daffa; analysis code 6d4a9c48 and the following code commits; ground-truth batch, rows, tables and short list 9d6b2721; SAM batch ec6d73da; report generator 84cf9804 and 98aa255b; this document f2d35616 and its corrections after an independent check of its prose against the files (218 claims, 12 discrepancies, all fixed) 470cfc51.
