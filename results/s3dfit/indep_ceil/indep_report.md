# Independent re-derivation of the ceilings of docs/S3D_FIT.md section 1 (track MAIN/s3dfit, stage 1a)

Written 2026-12-06 16:25:48 CST by the independent checker of this track. Tool `pipeline/tools/s3dfit_ceil_indep.py` (standard library, numpy and pandas only), tests `pipeline/tests/test_s3dfit_ceil_indep.py`. Every number below comes from a file under `results/s3dfit/indep_ceil/` produced by that tool from the committed rows (`results/s3dfit/ceil/{item,align,extent,placement}_rows.csv`); the committed tables and section 1 of the doc are used only as the numbers to compare with. This file does not judge the idea (whether SAM 3D's shape is useful): it says where a second implementation, written from the registered text, agrees and disagrees with the committed numbers, and how robust the readings are.

## 0. Independence

* Written from the registered text: `docs/S3D_FIT.md` sections 0, A1, 0.12, 0.12.1 and the passages of `docs/S3D_EASY.md` (0.5, 0.9.10, 0.10.4) and `docs/VOL_DIAL.md` (0.4, 0.7) that they cite. The structure follows `pipeline/tools/s3deasy_dev_indep.py` (a model; its code is not imported).
* Not opened before my numbers were written, and not opened at all in the end: `pipeline/eval/s3dfit_ceil_score.py`, `s3dfit_ceil_rows.py`, `s3dfit_ceil_place.py`, `s3deasy_score.py`, `voldial_score.py`, `voldial_stats.py`, `voldial_r2a.py` and their tests. Only git metadata (commit times of the commits that carry the track's code) was read, for part 7. There was no disagreement to explain, so none of them was ever opened.
* The geometry that produced the rows (alignments, voxel computations) is not re-run. Nothing under `results/voldial/test`, `results/s3deasy/test_*`, `results/s3deasy/indep_test`, no scene s996000 to s997999 was read; `results/voldial/easy_split_v2.tsv` was read and its TEST rows dropped at once. No committed file was changed.

## 1. Result in one table

| part | numbers or checks compared | disagreements | largest absolute difference |
|---|---|---|---|
| 1 Q1 / Q2 point statistics, the item values rebuilt from align_rows.csv, the references | 33357 | 0 | 7.1e-15 (Q tables); 9.3e-08 mL (identities among 10-digit columns); 2.2e-04 mL (rebuilt aligned volumes, W13) |
| 2 interval ends at the registered seed, Monte-Carlo error, robustness | 4444 | 0 | 4.12e-13 |
| 3 category and convexity tables, IoU / Chamfer / starts summaries | 735 | 0 | 7.11e-15 |
| 4 extent tables (Q5), correlations, picks gap | 3131 | 0 | 7.99e-13 |
| 5 placement tables | 3868 | 0 | 2.84e-14 |
| 6 the doc (section 1) | 1705 | 0 | - |
| 7 order of events (git) | 29 | 0 | - |
| total | 47269 | 0 |  |

Criterion: the committed tables print full double precision, so a number agrees when it differs from mine by at most 1e-09 (absolute); the largest difference found over the Q tables is 5.0e-14. Where a committed file carries fewer digits (the baseline volumes of `item_rows.csv`: 10 significant digits, true volumes 6 decimals) the identities among its columns are compared to 2e-7 mL. Doc numbers are compared as printed.

**Findings.**

* No committed number disagrees with its re-derivation: 47269 numbers and checks compared, 0 disagreements. The Q1 / Q2 point statistics (4848 numbers), the category, convexity, alignment, extent and placement tables and all interval ends at the registered seed are reproduced; the largest difference over the Q tables is 5.0e-14.
* Intervals that exclude 0 are mostly robust to the seed, with a handful on the edge: of the 376 paired differences (all contexts, both tables) whose committed interval excludes 0, 314 hold at 99 % or more of 200 other seeds with at most 1 % of the pooled bootstrap on the other side, 53 hold at nearly every seed but with 1 % to 2.5 % of the pooled bootstrap on the other side, 6 are seed-sensitive and 3 fragile (section 3 lists them).
  * TRUE|V_tight minus the blend (committed 9.6 [0.7, 15.8]): excludes 0 at 100.0 % of 200 seeds; 1.27 % of the pooled replicates on the other side; the end nearest 0 is 0.518 +- 0.154 (Monte Carlo): thin margin.
  * TRUE|V_tight minus plane closing (committed 8.9 [0.2, 16.1]): excludes 0 at 94.5 % of 200 seeds; 2.24 % of the pooled replicates on the other side; the end nearest 0 is 0.212 +- 0.113 (Monte Carlo): seed-sensitive.
  * SAMbest|aligned minus the blend (committed -4.2 [-11.5, -1.0]): excludes 0 at 100.0 % of 200 seeds; 1.19 % of the pooled replicates on the other side; the end nearest 0 is -1.027 +- 0.050 (Monte Carlo): thin margin.
  * SAMbest|aligned minus plane closing (committed -4.9 [-8.8, -0.4]): excludes 0 at 100.0 % of 200 seeds; 1.77 % of the pooled replicates on the other side; the end nearest 0 is -0.453 +- 0.076 (Monte Carlo): thin margin.
  * Plainly: in the primary context 22 of the 26 readings that exclude 0 are robust to the seed and to the resampling (O_ext minus the blend, O_ext minus plane closing, O_hid2 minus the blend, O_hid2 minus plane closing, S_ext minus the blend, S_ext minus plane closing, TRUE|V_mesh minus the blend, TRUE|V_mesh minus plane closing, stock|stock minus the blend, stock|stock minus plane closing, SAM8|V_mesh minus the blend, SAM8|V_mesh minus plane closing, SAM8|V_tight minus the blend, SAM8|V_tight minus plane closing, SAM8|aligned minus the blend, SAM8|aligned minus plane closing, SAMbest|V_tight minus the blend, SAMbest|V_tight minus plane closing, SAM|V_tight minus the blend, SAM|V_tight minus plane closing, SAM|V_tight_shell minus the blend, SAM|V_tight_shell minus plane closing), including both readings of the 8-parameter aligned mesh (against plane closing -5.2 [-9.5, -2.2] and the blend -4.5 [-12.2, -3.0]); the readings on the edge are the best-view aligned mesh (-4.9 [-8.8, -0.4] against plane closing: the upper end is -0.45 +- 0.08, with 1.8 % of the bootstrap on the other side of 0) and TRUE V_tight against plane closing (8.9 [0.2, 16.1]: excluded at 94.5 % of 200 seeds, 2.2 % of the bootstrap on the other side).
* Doc: 1670 numbers of section 1 (tables and prose) compared with 0 disagreements (1622 recomputed from the rows or committed tables, 48 structural or narrative tokens pinned). Of 23 sentences that state or imply a comparison, 1 is not supported as written (S15) and 7 are supported with a qualification (S03, S06, S07, S10, S14, S18, S19) (section 7).
* Order of events: the declared order holds and no number of any committed file changed after its commit; the tables are not byte-identical: commit 7c961f52 (13:23:20) renamed interval columns in 4 table files and added two (section 8).

## 2. Part 1: Q1 and Q2 from the rows

Per sensor the median APE, the signed median, the 90th percentile of APE (numpy linear interpolation), the score = the larger of the two sensors' medians, the paired difference of scores to plane closing and to the blend; contexts = mask source x rung x set (all 46 / without the six flagged scenes) x population (all / 20 mL and above); the table of a context lists the items that every arm of the table has (none is dropped).

| table | numbers compared | disagreements | largest absolute difference |
|---|---|---|---|
| aligned_volume_is_vol_ratio_x_one_solid_volume_per_scene | 874 | 0 | 1.7e-04 |
| gates_ceil_json | 14 | 0 | 0.0e+00 |
| identities_json | 15 | 0 | 5.6e-17 |
| o_ext_from_extent_rows | 276 | 0 | 9.3e-08 |
| q1 | 1776 | 0 | 7.1e-15 |
| q2 | 3072 | 0 | 7.1e-15 |
| rebuild_from_align_rows | 10212 | 0 | 2.2e-04 |
| refs_blend_formula | 276 | 0 | 8.4e-08 |
| refs_own_columns | 828 | 0 | 0.0e+00 |
| refs_vs_earlier_track | 14168 | 0 | 0.0e+00 |
| rows_category_and_flag_columns | 276 | 0 | 0.0e+00 |
| rows_checks_json | 6 | 0 | 8.7e-17 |
| true_arms_vs_identities | 1564 | 0 | 5.2e-08 |

* `q1_tables.csv` / `q2_tables.csv`: 404 configurations of 12 contexts, 12 columns each (n_items, n_dropped, the two medians, two signed medians, two p90, score, two differences, kind).
* Item values rebuilt from the per-view rows (`align_rows.csv`): 828 item rows of the arms SAM|aligned, SAMbest|aligned and SAM8|aligned (volume, IoU, Chamfer, volume ratio, spread, best frame) and the n_meshes of 4968 SAM-type rows are rebuilt from the 1101 mesh rows: median over the views (not the mean), the best view by the 7-parameter IoU, the 8-parameter columns. The per-view composition volumes (V_close, V_tight, V_mesh of each mesh) are not committed, so the item values of those arms can only be checked through the identities below, not rebuilt.
* References: stored blend|w0.75 against exp(0.75 ln F(plane) + 0.25 ln F(carve)), plane|stock, stock|stock, carve|stock against their own columns, 2024 reference rows against the earlier track's committed rows, O_ext against s_ext^3 x V_true of the T0 extent rows, and TRUE|V_close, V_tight, V_close_unclipped, V_tight_shell, O_hid1 against `identities.csv` (V_close = v_carve + hidden - X, V_tight_shell = V_tight + v_carve + hidden - survivors).

## 3. Part 2: the intervals

**Own bootstrap at the registered seed.** Categories (the scenes' categories from `easy_split_v2.tsv`, never the pipeline's item name) resampled with replacement, all their items with them, `default_rng(20261206)`, B = 10 000, one draw matrix per set of categories shared by both sensors, every configuration and every difference; interval = percentiles 2.5 and 97.5 (linear). It reproduces 4444 of 4444 committed ends (the 4040 ends of the Q tables and the ends of the alignment, extent and placement tables), largest difference 4.1e-13.

**Monte-Carlo error.** 200 other seeds (1 to 200) of B = 10 000 for every end of the Q tables (4040 ends): the sd over the seeds is the Monte-Carlo standard error of an end printed by one run: median 0.038 points, 90th percentile 0.157, largest 1.10. 785 ends have the same value at every seed (they sit on a data value; the committed end equals it in 784); of the other 3255, 50 committed ends lie beyond 3 Monte-Carlo standard errors of my mean (largest |z| 15.3; 35 of them take the committed value at one or more of my seeds: the distribution of such an end is lumpy, a few values with different probabilities); the registered seed reproduces each of them exactly, so they are what the registered procedure prints. Per end: `part2_mc_end_summary.csv`.

**Provenance of the Monte Carlo.** q_tables_monte_carlo: read from a cache written at 2026-12-06 13:52:16 by the same functions; validated by recomputing [1, 2, 3, 100, 200] with the committed code: ends_identical = True, sign_counts_identical = True, pooled_replicates_identical = True, same_set_of_ends = True; single_median_monte_carlo: read from a cache written at 2026-12-06 15:53:53 by the same functions; validated by recomputing [1, 2, 3] with the committed code: ends_and_signs_identical = True, same_set_of_specs = True; draw_reading_scan: read from a cache written at 2026-12-06 14:44:24 by the same functions; validated by recomputing the listed readings with the committed code: identical = True. (`monte_carlo_provenance.json`)

**How stable the printed numbers are.** The doc quotes 316 interval ends of the Q tables (Tables 1.2a, 1.3a and the prose): 75 print to the same first decimal at every one of my 200 seeds, 137 at 90 % or more of them, 96 at fewer than half; the Monte-Carlo standard error of these ends is 0.050 points at the median and 0.34 at most. With another seed the first decimal of an end that is not stable would change; the points (medians, signed medians, p90, scores, differences) do not depend on the seed. Per end: `part2_doc_quoted_ends_stability.csv`.

**Readings that exclude 0 in the primary context (GT masks, rung B, all 46 items, all)**, every committed paired difference whose interval excludes 0 (the Q1 and Q2 tables share the baseline rows). Share of seeds = the share of my seeds at which the interval excludes 0 on the committed side; pooled P(other side) = the share of all 2000000 pooled replicates at or beyond 0 on the other side (above 2.5 % the exact bootstrap interval includes 0); MC mean ends = the mean of the 200 seeds' ends (a proxy for B = infinity), pooled ends = the percentiles of the pooled replicates.

| reading | committed | MC mean ends +- MC se | pooled ends | share of seeds | pooled P(other side) | label | point difference without one category (min, max) |
|---|---|---|---|---|---|---|---|
| O_ext minus the blend | 12.8 [6.9, 23.8] | [7.00 +- 0.11, 23.77 +- 0.15] | [6.94, 23.74] | 100.0 % | 0.00 % | robust | [11.9, 13.9], sign kept 21 of 21 |
| O_ext minus plane closing | 12.1 [7.9, 23.6] | [7.85 +- 0.07, 23.62 +- 0.08] | [7.83, 23.63] | 100.0 % | 0.00 % | robust | [11.3, 13.8], sign kept 21 of 21 |
| O_hid2 minus the blend | -4.5 [-12.5, -2.1] | [-12.48 +- 0.09, -2.11 +- 0.03] | [-12.49, -2.11] | 100.0 % | 0.01 % | robust | [-5.3, -3.7], sign kept 21 of 21 |
| O_hid2 minus plane closing | -5.2 [-9.8, -1.4] | [-9.84 +- 0.06, -1.43 +- 0.03] | [-9.82, -1.43] | 100.0 % | 0.10 % | robust | [-5.8, -4.4], sign kept 21 of 21 |
| S_ext minus the blend | 13.4 [2.0, 24.6] | [1.98 +- 0.10, 24.81 +- 0.13] | [1.97, 24.75] | 100.0 % | 0.94 % | robust | [12.1, 17.3], sign kept 21 of 21 |
| S_ext minus plane closing | 12.7 [2.0, 25.0] | [1.97 +- 0.07, 25.24 +- 0.17] | [1.98, 25.27] | 100.0 % | 0.57 % | robust | [11.6, 16.7], sign kept 21 of 21 |
| TRUE|V_mesh minus the blend | -6.9 [-14.8, -4.7] | [-14.73 +- 0.01, -4.73 +- 0.02] | [-14.73, -4.73] | 100.0 % | 0.00 % | robust | [-7.7, -6.3], sign kept 21 of 21 |
| TRUE|V_mesh minus plane closing | -7.5 [-12.0, -4.0] | [-12.01 +- 0.02, -4.02 +- 0.01] | [-12.01, -4.01] | 100.0 % | 0.00 % | robust | [-8.1, -7.0], sign kept 21 of 21 |
| TRUE|V_tight minus the blend | 9.6 [0.7, 15.8] | [0.52 +- 0.15, 15.79 +- 0.05] | [0.50, 15.80] | 100.0 % | 1.27 % | thin margin | [8.3, 13.0], sign kept 21 of 21 |
| TRUE|V_tight minus plane closing | 8.9 [0.2, 16.1] | [0.21 +- 0.11, 16.06 +- 0.04] | [0.21, 16.05] | 94.5 % | 2.24 % | seed-sensitive | [7.7, 12.3], sign kept 21 of 21 |
| stock|stock minus the blend | 9.1 [4.4, 11.3] | [4.34 +- 0.04, 11.33 +- 0.04] | [4.36, 11.33] | 100.0 % | 0.02 % | robust | [6.4, 9.6], sign kept 21 of 21 |
| stock|stock minus plane closing | 8.4 [3.5, 12.1] | [3.46 +- 0.05, 12.16 +- 0.06] | [3.43, 12.15] | 100.0 % | 0.01 % | robust | [5.6, 9.2], sign kept 21 of 21 |
| SAM8|V_mesh minus the blend | -4.5 [-12.2, -2.8] | [-12.15 +- 0.08, -2.84 +- 0.03] | [-12.18, -2.85] | 100.0 % | 0.06 % | robust | [-5.3, -4.0], sign kept 21 of 21 |
| SAM8|V_mesh minus plane closing | -5.2 [-9.3, -2.0] | [-9.39 +- 0.07, -2.02 +- 0.02] | [-9.40, -2.03] | 100.0 % | 0.14 % | robust | [-5.8, -4.7], sign kept 21 of 21 |
| SAM8|V_tight minus the blend | 8.2 [1.2, 14.3] | [1.22 +- 0.04, 14.24 +- 0.13] | [1.20, 14.23] | 100.0 % | 0.78 % | robust | [6.3, 9.0], sign kept 21 of 21 |
| SAM8|V_tight minus plane closing | 7.5 [1.5, 14.5] | [1.53 +- 0.05, 14.47 +- 0.08] | [1.50, 14.47] | 100.0 % | 0.37 % | robust | [5.5, 8.3], sign kept 21 of 21 |
| SAM8|aligned minus the blend | -4.5 [-12.2, -3.0] | [-12.18 +- 0.03, -3.03 +- 0.02] | [-12.19, -3.03] | 100.0 % | 0.01 % | robust | [-5.3, -4.1], sign kept 21 of 21 |
| SAM8|aligned minus plane closing | -5.2 [-9.5, -2.2] | [-9.48 +- 0.02, -2.27 +- 0.02] | [-9.47, -2.26] | 100.0 % | 0.02 % | robust | [-5.7, -4.8], sign kept 21 of 21 |
| SAMbest|V_tight minus the blend | 10.1 [3.5, 15.5] | [3.61 +- 0.07, 15.75 +- 0.11] | [3.63, 15.78] | 100.0 % | 0.04 % | robust | [8.8, 11.4], sign kept 21 of 21 |
| SAMbest|V_tight minus plane closing | 9.4 [3.4, 15.2] | [3.43 +- 0.03, 15.36 +- 0.04] | [3.44, 15.35] | 100.0 % | 0.03 % | robust | [8.2, 10.6], sign kept 21 of 21 |
| SAMbest|aligned minus the blend | -4.2 [-11.5, -1.0] | [-11.39 +- 0.11, -1.03 +- 0.05] | [-11.46, -1.03] | 100.0 % | 1.19 % | thin margin | [-5.1, -3.3], sign kept 21 of 21 |
| SAMbest|aligned minus plane closing | -4.9 [-8.8, -0.4] | [-8.81 +- 0.01, -0.45 +- 0.08] | [-8.82, -0.44] | 100.0 % | 1.77 % | thin margin | [-5.5, -4.1], sign kept 21 of 21 |
| SAM|V_tight minus the blend | 12.3 [6.8, 17.6] | [6.76 +- 0.11, 17.60 +- 0.05] | [6.76, 17.61] | 100.0 % | 0.01 % | robust | [11.5, 15.3], sign kept 21 of 21 |
| SAM|V_tight minus plane closing | 11.6 [7.1, 18.0] | [7.10 +- 0.09, 18.00 +- 0.07] | [7.12, 17.99] | 100.0 % | 0.00 % | robust | [11.1, 15.2], sign kept 21 of 21 |
| SAM|V_tight_shell minus the blend | 9.0 [3.8, 13.4] | [3.88 +- 0.06, 13.37 +- 0.06] | [3.88, 13.36] | 100.0 % | 0.13 % | robust | [7.9, 9.8], sign kept 21 of 21 |
| SAM|V_tight_shell minus plane closing | 8.3 [4.6, 12.8] | [4.55 +- 0.06, 12.87 +- 0.07] | [4.54, 12.84] | 100.0 % | 0.06 % | robust | [7.3, 9.0], sign kept 21 of 21 |

Labels: robust = excluded at 99 % or more of the seeds and at most 1 % of the pooled replicates on the other side; thin margin = excluded at 99 % or more of the seeds but 1 % to 2.5 % on the other side (another seed will not flip it, a modestly different sample might); seed-sensitive = excluded at 80 % to 99 % of the seeds; fragile = less than 80 %.

Readings of the same context that include 0 at the registered seed but exclude it at more than 5 % of the seeds: none. The sentence of the doc that reads 'both intervals include 0' (TRUE V_close against plane closing and the blend, Table 1.2a) is tested in the next table.

All contexts: 376 readings exclude 0 at the registered seed; by label {'robust': 314, 'thin margin': 53, 'seed-sensitive': 6, 'fragile': 3}; the least robust are listed in `verdict.json` (`least_robust_all_contexts`) and `part2_interval_robustness.csv` (all 808 differences).


The readings of all contexts that are seed-sensitive or fragile (excluded at fewer than 99 % of the seeds):

| context | reading | committed | MC mean ends | share of seeds | pooled P(other side) | label |
|---|---|---|---|---|---|---|
| gt/NP/all46/all | stock|stock minus plane closing | 3.8 [0.0, 8.6] | [-0.04, 8.62] | 24.5 % | 2.6 % | fragile |
| gt/NP/all46/all | stock|stock minus plane closing | 3.8 [0.0, 8.6] | [-0.04, 8.62] | 24.5 % | 2.6 % | fragile |
| sam/B/all46/ge20 | SAM8|V_tight minus the blend | 5.2 [0.1, 10.3] | [0.07, 10.62] | 78.5 % | 2.4 % | fragile |
| sam/B/without6/ge20 | S_ext minus plane closing | 11.6 [0.0, 19.2] | [0.12, 19.03] | 90.0 % | 2.3 % | seed-sensitive |
| sam/B/without6/ge20 | S_ext minus plane closing | 11.6 [0.0, 19.2] | [0.12, 19.03] | 90.0 % | 2.3 % | seed-sensitive |
| gt/NP/without6/all | O_ext minus the blend | 5.6 [0.1, 9.0] | [0.11, 8.91] | 90.5 % | 2.3 % | seed-sensitive |
| gt/NP/without6/all | O_ext minus the blend | 5.6 [0.1, 9.0] | [0.11, 8.91] | 90.5 % | 2.3 % | seed-sensitive |
| gt/B/all46/all | TRUE|V_tight minus plane closing | 8.9 [0.2, 16.1] | [0.21, 16.06] | 94.5 % | 2.2 % | seed-sensitive |
| gt/NP/without6/ge20 | TRUE|V_tight minus the blend | -1.6 [-8.4, -0.0] | [-8.37, -0.06] | 97.5 % | 2.2 % | seed-sensitive |

Single-median intervals (extent, alignment and placement tables; 222 intervals, 200 seeds): 202 exclude 0 at the registered seed; by label {'robust': 199, 'seed-sensitive': 2, 'thin margin': 1}. The readings quoted in section 1.5 of the doc:

| reading | committed | MC mean ends | share of seeds (committed side) | pooled P(other side) | label |
|---|---|---|---|---|---|
| extent_paired / B / ip / r_h | -0.026 [-0.050, -0.020] | [-0.050, -0.021] | 100.0 % | 0.00 % | robust |
| extent_paired / B / ip / r_L | -0.010 [-0.018, -0.001] | [-0.018, -0.001] | 100.0 % | 1.72 % | thin margin |
| extent_paired / B / ip / s_ext_cubed | -0.051 [-0.071, -0.040] | [-0.071, -0.040] | 100.0 % | 0.00 % | robust |
| extent_paired / B / v3b / s_ext_cubed | -0.014 [-0.032, 0.020] | [-0.032, 0.020] | includes 0 at every seed |  |  |
| extent_paired / NP / ip / s_ext_cubed | -0.019 [-0.026, -0.013] | [-0.026, -0.013] | 100.0 % | 0.00 % | robust |

**The placement ratios read against 1** (A2 item 1: the oracle stretches the meshes vertically, median k 1.05; 3 to 11 % of scale away from the oracle's): the item-level median of each ratio minus 1 has the committed interval minus 1; share of my seeds at which the interval excludes 1 and the pooled share of replicates at or beyond 1 on the other side:

| reading (E0, item level) | committed median [interval] | committed side | share of seeds (committed side) | pooled P(other side) | label |
|---|---|---|---|---|---|
| gt / ip / scale_ratio | 1.033 [1.009, 1.111] | above 1 | 100.0 % | 0.02 % | robust |
| gt / ip / scale_ratio_pose | 0.973 [0.957, 0.998] | below 1 | 85.0 % | 2.34 % | seed-sensitive |
| gt / ip / k8 | 1.051 [1.000, 1.192] | includes 1 | excludes 1 at 0.0 % |  |  |
| gt / v3b / scale_ratio | 1.107 [1.045, 1.174] | above 1 | 100.0 % | 0.00 % | robust |
| gt / v3b / scale_ratio_pose | 0.973 [0.957, 0.998] | below 1 | 85.0 % | 2.34 % | seed-sensitive |
| gt / v3b / k8 | 1.051 [1.000, 1.192] | includes 1 | excludes 1 at 0.0 % |  |  |
| sam / ip / scale_ratio | 1.030 [1.012, 1.111] | above 1 | 100.0 % | 0.08 % | robust |
| sam / ip / scale_ratio_pose | 0.973 [0.958, 0.993] | below 1 | 100.0 % | 0.90 % | robust |
| sam / ip / k8 | 1.039 [0.999, 1.152] | includes 1 | excludes 1 at 0.0 % |  |  |
| sam / v3b / scale_ratio | 1.089 [1.038, 1.169] | above 1 | 100.0 % | 0.00 % | robust |
| sam / v3b / scale_ratio_pose | 0.973 [0.958, 0.993] | below 1 | 100.0 % | 0.90 % | robust |
| sam / v3b / k8 | 1.039 [0.999, 1.152] | includes 1 | excludes 1 at 0.0 % |  |  |

**Doc-quoted differences whose interval includes 0 at the registered seed**: the share of my seeds at which the same interval would exclude 0 (either side) and the end nearest to 0 (mean over the seeds):

| reading | committed | registered seed | share of seeds that exclude 0 | nearest end (MC mean) |
|---|---|---|---|---|
| gt/B/all46/all: TRUE|V_close minus plane closing | -0.7 [-4.8, 3.9] | includes 0 | 0.0 % | 4.01 |
| gt/B/all46/all: TRUE|V_close minus the blend | 0.0 [-7.2, 4.1] | includes 0 | 0.0 % | 4.22 |
| gt/NP/all46/all: TRUE|V_close minus plane closing | -3.3 [-5.6, 0.3] | includes 0 | 0.0 % | 0.32 |
| gt/NP/all46/all: TRUE|V_close minus the blend | -2.3 [-5.8, 1.0] | includes 0 | 0.0 % | 0.95 |
| gt/B/all46/all: SAM|V_close minus plane closing | -0.4 [-4.9, 7.8] | includes 0 | 0.0 % | -4.93 |
| gt/B/all46/all: SAM|V_close minus the blend | 0.3 [-6.7, 7.1] | includes 0 | 0.0 % | -6.75 |
| gt/B/all46/all: SAMbest|V_close minus plane closing | -0.3 [-5.2, 4.6] | includes 0 | 0.0 % | 4.55 |
| gt/B/all46/all: SAMbest|V_close minus the blend | 0.4 [-6.8, 4.4] | includes 0 | 0.0 % | 4.37 |
| gt/B/all46/all: SAM8|V_close minus plane closing | -1.0 [-5.0, 4.0] | includes 0 | 0.0 % | 3.97 |
| gt/B/all46/all: SAM8|V_close minus the blend | -0.3 [-7.0, 3.7] | includes 0 | 0.0 % | 3.71 |

**Open readings of the draws** (each recomputed; the number is the count of the 4040 ends of the Q tables reproduced):

| reading | ends reproduced |
|---|---|
| one call integers(0, K, (B, K)), categories alphabetical, K = categories present in the context, linear percentiles (the reading used) | 4040 of 4040 |
| B calls of integers(0, K, K) | 4040 of 4040 |
| choice(K, (B, K)) | 4040 of 4040 |
| categories in reverse alphabetical order | 2070 of 4040 |
| categories in order of first appearance by scene id | 4040 of 4040 |
| percentile method lower | 3531 of 4040 |
| percentile method higher | 3531 of 4040 |
| percentile method nearest | 3531 of 4040 |
| percentile method midpoint | 3531 of 4040 |
| percentile method hazen | 3531 of 4040 |
| percentile method weibull | 3531 of 4040 |
| K fixed at the 21 categories of all 46 scenes also in the subsets (without6, ge20) | 2604 of 4040 |

## 4. Part 3: category and convexity tables, IoU / Chamfer / starts

`by_category.csv` (21 categories), `by_convexity.csv` (convex = gt_convexity >= 0.8411: 19 and 27 items) and `align_summary.csv` (mesh, item median over views, best view, 8-parameter read-out, starts) are rebuilt from the item rows and `align_rows.csv`; both sensors pooled = the median over the pooled (item, sensor) values (the other poolings do not reproduce, section 9).

| table | numbers compared | disagreements | largest absolute difference |
|---|---|---|---|
| align_summary | 160 | 0 | 8.9e-16 |
| by_category | 525 | 0 | 7.1e-15 |
| by_convexity | 50 | 0 | 3.6e-15 |

## 5. Part 4: the extent tables (Q5)

`extent_rows.csv` identities (r = P / M, s_ext = sqrt(r_h r_L), s_ext^3), `extent_summary.csv` (median, p10, p90 and the clustered interval of every quantity), `doc_extent.csv`, `extent_paired.csv` (the median over scenes of the paired difference T6 - T0, with its interval), `extent_corr.csv` (Spearman rho with the t approximation, implemented from the standard library) and `picks_gap.csv` (from `results/s3deasy/views/picks_summary.csv`, DEV scenes).

| table | numbers compared | disagreements | largest absolute difference |
|---|---|---|---|
| doc_extent | 120 | 0 | 4.4e-13 |
| extent_corr | 150 | 0 | 1.7e-14 |
| extent_paired | 112 | 0 | 3.0e-15 |
| extent_rows_identities | 2300 | 0 | 1.4e-14 |
| extent_summary | 440 | 0 | 8.0e-13 |
| picks_gap | 9 | 0 | 1.4e-14 |

## 6. Part 5: the placement tables

`placement_summary.csv` (mesh level: median and p90 over the meshes that have the quantity; item level: the median over an item's views first, then median, p90 and the clustered interval over items; category level), `doc_placement.csv` and `doc_placement_category.csv` rebuilt from `placement_rows.csv`.

| table | numbers compared | disagreements | largest absolute difference |
|---|---|---|---|
| doc_placement | 112 | 0 | 1.4e-14 |
| doc_placement_category | 168 | 0 | 7.1e-15 |
| placement_summary | 3588 | 0 | 2.8e-14 |

(The interval ends of these tables are counted in part 2.)

## 7. Part 6: the doc

Section 1 of `docs/S3D_FIT.md` was parsed: every table (1.2a, 1.3a, 1.3b, 1.3c, 1.4a, 1.4b, 1.5a) cell by cell and 19 prose paragraphs token by token, in order, against my numbers (interval ends at the registered seed). 1670 tokens: 1622 recomputed, 48 structural or narrative, 0 disagreements, 1670 equal as printed. Tables 1.2a and 1.3a list the same configurations as the committed Q tables (the doc puts plane closing and the blend first); Table 1.3c is sorted by the error of SAM V_close (True) and Table 1.4b by the median tilt (True). Numbers that cannot be re-derived from committed rows: the dry-run narrative of 1.1 (7 of 9 views, 12 of 12, 9 of 9) and the two maxima of 1.6 against the earlier track's rows (5.0e-08 and 4.8e-09 mL, which the capture-derived values would be needed for): they are checked as bounded by the print precision of the 10-digit volumes (5e-08 and 5e-09).

Amendment A2 (the planner's text, which quotes the ceilings and prunes a composition by them) items 1 and 4: 35 numbers compared with my numbers, 0 disagreements (`part6_doc_A2_numbers.csv`). A2 item 4 prunes a composition whose TRUE x ORACLE score is above plane closing's; under resampling of the categories (pooled replicates of the paired difference) that holds as follows:

| composition | TRUE x ORACLE score | plane closing | point difference | the point rule prunes it | share of replicates in which it is above plane closing |
|---|---|---|---|---|---|
| V_close | 6.98 | 7.67 | -0.69 | False | 40.1 % |
| V_tight | 16.59 | 7.67 | 8.93 | True | 97.8 % |
| V_mesh | 0.12 | 7.67 | -7.55 | False | 0.0 % |

**Sentences that state or imply a comparison, against the numbers they rest on.**

| id | where | verdict | evidence | note |
|---|---|---|---|---|
| S01 | 1.2 | supported | TRUE V_close 6.98 against O_hid1 6.04: difference 0.94 [-1.61, 3.70] (includes 0); ip 6.98 against 6.04, v3b 5.70 against 5.77 | the doc quotes the expectation and the number, it does not assert closeness; the numbers are close |
| S02 | 1.2 | supported | V_tight 16.59 against O_hid2 2.49: 14.1 points apart |  |
| S03 | 1.2 | supported with qualification | rung B ip: median 0.037, p90 3.67, max 28.1, 11 of 46 items above 1 %; rung B v3b: median 0.120, p90 6.25, max 18.2, 15 of 46 items above 1 %; rung NP ip: median 0.000, p90 1.50, max 4.3, 7 of 46 items above 1 %; rung NP v3b: median 0.000, p90 1.50, max 4.3, 7 of 46 items above 1 % | true at the median; at rung NP, where no registration enters, 7 of 46 items lose more than 1 % and the worst loses 4.3 % |
| S04 | 1.2 | supported | medians of V_close and V_close unclipped equal in 24 of 24 (context, family) pairs under both sensors | the p90 does differ (v3b 39.1 against 39.7 in Table 1.2a) |
| S05 | 1.3 | supported | SAM V_close best ['kiwi', 'lemon', 'sweet potato'], worst ['edamame', 'lobster', 'asparagus']; aligned best ['apple', 'lime', 'strawberry'], worst ['lobster', 'edamame', 'peach'] |  |
| S06 | 1.3 | supported with qualification | share of meshes with iou - iou_e0 > 0.02 = 18.66 %; p10 of iou - iou_e0 = -0.0032 (negative: iou_e0 exceeds the winning IoU for more than a tenth of the meshes) | the number is reproduced as mean((iou - iou_e0) > 0.02); that iou_e0 is the IoU of the POLISHED E0 start is not in the committed rows or the registered text (0.12 (d) records 'the IoU of every start'); the winning IoU is evaluated on up to ten times more points than the search (0.12 (d)), which can make iou_e0 exceed it |
| S07 | 1.4 | supported with qualification | abs(ln(oracle scale / scale)) for SAM 3D's own pose scale -> the midterm's extent-scaled mesh: ip 0.027 -> 0.033, v3b 0.027 -> 0.102 (medians of the item-level ratios; the pose scale is 2.7 % above the oracle's, the midterm scale 3.2 % below at ip and 10 % below at v3b) | clearly true at v3b; at ip the distance changes from 2.7 % to 3.3 %, on the other side of the oracle's value: no movement away that the numbers can distinguish |
| S08 | 1.5 | supported | shortfall of r_h 6.2 / 11.8 %, of r_L 2.9 / 3.2 %, of r_W 3.1 / 1.7 % (ip / v3b) | the short extent (r_W, not used by the step) is as short as the long one at ip (3.1 %); the height is the largest shortfall at both sensors |
| S09 | 1.5 | supported | B ip: T6 minus T0 of s_ext^3 = -0.051 [-0.071, -0.040]; B v3b: T6 minus T0 of s_ext^3 = -0.014 [-0.032, 0.020]; NP ip: T6 minus T0 of s_ext^3 = -0.019 [-0.026, -0.013] | the point estimate is below 0 in all three (the factor is lower at T6: the loss is larger); at v3b rung B the interval [-0.032, 0.020] includes 0, so there is no detectable change there; nowhere does the interval show a gain beyond +0.020 |
| S10 | 1.5 | supported with qualification | T0 GT rung B: ip az_gap_deg vs r_L: rho -0.09 (p 0.573); ip az_gap_deg vs r_W: rho 0.09 (p 0.567); ip cover_2mm vs r_L: rho 0.14 (p 0.340); ip cover_2mm vs r_h: rho 0.10 (p 0.520); ip cover_2mm vs s_ext_cubed: rho 0.16 (p 0.289); v3b az_gap_deg vs r_L: rho -0.03 (p 0.851); v3b az_gap_deg vs r_W: rho 0.05 (p 0.759); v3b cover_2mm vs r_L: rho 0.26 (p 0.076); v3b cover_2mm vs r_h: rho 0.30 (p 0.040); v3b cover_2mm vs s_ext_cubed: rho 0.35 (p 0.016) | for the azimuth gap, true (/rho/ at most 0.09 at T0 GT rung B, 0.27 over all 20 azimuth-gap cells of extent_corr.csv); the 2 mm coverage under v3b is the exception: rho 0.35 (p 0.016) with s_ext^3 and 0.30 (p 0.040) with r_h, i.e. about 12 % of the rank variance: the sentence's own 0.35 does not fit 'not what drives it'; 2 of 10 T0 rung-B correlations have p < 0.05; all cells with p < 0.05 (4 of 50): T0 B v3b cover_2mm vs r_h: rho 0.30 (p 0.040); T0 B v3b cover_2mm vs s_ext_cubed: rho 0.35 (p 0.016); T6 NP ip cover_2mm vs r_h: rho 0.38 (p 0.010); T6 NP v3b cover_2mm vs r_h: rho 0.38 (p 0.010) |
| S11 | 1.5 | supported | same numbers as S09 |  |
| S12 | 1.5 | supported | doc_extent rows of rung NP: ip and v3b identical in every column at T0 and T6 |  |
| S13 | 1.1 | supported | gates_ceil.json: 92 groups, aligned = attempted in 92 of them; 1101 meshes in align_rows.csv; 91 groups of 12, 1 of 9 | 'no mesh failed' is true of the meshes attempted; why the one group has 9 meshes (fewer usable views than 12) is not in the committed files |
| S14 | 1.7 | supported with qualification | T0 rung B residual: median 1.55 mm, quartiles 1.33 to 2.00, 10th to 90th percentile 1.19 to 2.55, largest 4.47 | typical, not a bound: a quarter of the cells exceed 2.0 mm |
| S15 | 1.7 | not supported as written | ip: items below 20 mL (n = 9) V_tight error median 42.7 at rung B against 19.0 at rung NP (median paired excess 13.2), larger items 6.9 against 3.6; rank correlation of the residual with the error among the thin items -0.42; v3b: items below 20 mL (n = 9) V_tight error median 33.1 at rung B against 19.0 at rung NP (median paired excess 26.1), larger items 11.0 against 3.6; rank correlation of the residual with the error among the thin items -0.82 | rung B costs the thin items 13 to 26 points more than rung NP, but the error at NP (no registration) is already 19 %; B differs from NP in the depth noise and pose error as well, so the rows cannot attribute the excess to the registration; among the thin items a larger residual goes with a smaller error (n = 9) |
| S16 | 1.3 | not checkable from the rows | the committed rows hold one IoU per mesh; the spread between iou and iou_e0 has p10 -0.0032 | no repeated measurement of the same placement is committed |
| S17 | 1.5 | supported | signed_cube_pct medians -12.750302 / -19.785840; signed medians of O_ext in the Q1 table -12.750302 / -19.785840 |  |
| S18 | 1.5 | supported with qualification | median over scenes of the paired difference (T6 - T0) = -0.0515; difference of the two medians = -0.0625 | the printed number is the first; the words 'T6 minus T0 of the median of s_ext^3' read as the second (-0.062 at ip rung B): all 28 rows of extent_paired.csv differ between the two readings |
| S20 | 1.1 | supported | 11 meshes (scenes s998003, s998004, s998041) have no E0i IoU and no E0i residual (the flag); the winning start of each is an E0 start ({'e0_yaw0_up': 5, 'e0_yaw270_up': 4, 'e0_yaw90_down': 1, 'e0_yaw90_up': 1}); the ip E0i placement rows are absent for exactly these meshes | at lidar_v3b the E0i placement of a further 15 meshes is absent (the doc does not mention it; the reason is not in the committed files) |
| S21 | 1.7 | supported | rows of O_hid1 and O_hid2 by mask source: {'gt': 368} |  |
| S22 | 1.7 | supported | 0 of 8648 item rows come from a T6 cell; the captures of the 6 cell tags: ['T0'] |  |
| S23 | 1.7 | supported | arm families in the item rows: ['O_ext', 'O_hid1', 'O_hid2', 'SAM', 'SAM8', 'SAMbest', 'S_ext', 'S_hid', 'TRUE', 'blend', 'carve', 'plane', 'stock']; none is a fit (E0, E0i, R1, R2, R3) |  |
| S19 | 1.0 / 0.4 | supported with qualification | in gt/B/all46/all: SAM8/V_close 6.68 < TRUE/V_close 6.98; SAM8/V_tight 15.19 < TRUE/V_tight 16.59; over all 108 (context, composition, family) cells the SAM oracle row has a lower score than the TRUE row in 20 | the differences are small against the intervals; section 1.7 itself says a different placement may give a smaller volume error: an oracle row is the best of one placement rule, not a bound on every placement |

## 8. Part 7: order of events

| event | commit | commit time (CST, 2026-12-06) | author time |
|---|---|---|---|
| declaration | 3a0cc31d | 12:06:32 | 12:06:32 |
| reading | f3bff7bd | 12:16:25 | 12:16:25 |
| dated_addition_0.12.1 | b6e66cf8 | 12:40:09 | 12:40:09 |
| rows | b8ee6f7d | 13:12:16 | 13:12:16 |
| tables | 10d50c02 | 13:16:23 | 13:16:23 |
| amendment_A1 | 505ec6de | 13:19:14 | 13:19:14 |
| summary_tables_renamed | 7c961f52 | 13:23:20 | 13:23:20 |
| section_1 | 933d2a05 | 13:23:26 | 13:23:26 |

Strictly increasing by commit time and by ancestry: True / True for declaration, reading, rows, tables, A1, section 1. Required checks: rows_commit_message_counts_match_the_files: True; times_strictly_increasing_chain: True; ancestry_chain: True; dated_addition_between_reading_and_rows: True; rows_commit_has_all_row_files: True; tables_commit_has_table_files: True; amendment_commit_touches_only_the_doc: True; row_files_single_commit_rows: True; row_files_equal_commit_blob: True; worktree_clean_for_ceil: True; tables_other_than_renamed_unchanged: True; changed_tables_header_only_numbers_identical: True; section_0_unchanged_since_declaration_commit: True; section_0_equals_planner_file_SECTION0: True; A1_block_equals_planner_file_AMEND_A1: True; A1_commit_adds_only_the_planner_block: True; reading_0.12_unchanged_since_reading_commit: True; section_1_equals_section_1_commit: True; doc_declaration_time_equals_commit_time: True.

The rows (`item_rows.csv, align_rows.csv, extent_rows.csv, placement_rows.csv, rows_checks.json, identities.csv, identities.json`) have one commit each and equal the blob of b8ee6f7d. Of the 11 table files of the tables commit, 7 are unchanged and 4 were changed once more: align_summary.csv: numbers identical after the rename = True, changed lines [1, 1]; extent_summary.csv: numbers identical after the rename = True, changed lines [1, 1]; extent_paired.csv: numbers identical after the rename = True, changed lines [1, 1]; placement_summary.csv: numbers identical after the rename = True, changed lines [1, 1].

Notes: (1) 7c961f52 (13:23:20 CST), after amendment A1 (13:19:14) and 6 s before section 1 (13:23:26), changed align_summary.csv, extent_summary.csv, extent_paired.csv, placement_summary.csv (the header only: the interval columns renamed, one changed line each, every number identical) and committed doc_placement_category.csv, picks_gap.csv for the first time; neither was in the tables commit 10d50c02. (2) amendment A1 states that it was written before any fit and before the planner had read any ceiling number; git cannot show that: it was committed 13:19:14, after the rows (13:12:16) and the tables (13:16:23); the planner's file AMEND_A1.md was last modified at 13:17:51 (a last-edit time, after the tables commit). (3) the stage-1a closing entry of COORDINATION.md lists the commits it names with the git times, but not b6e66cf8 (0.12.1, 12:40:09) and not 7c961f52.

The log of `COORDINATION.md` (stage-1a closing entry) names 10 commits with a time; 10 equal the git time. The message of the rows commit states the counts 8648 item rows, 1101 alignment rows, 276 T0 extent cells, 184 T6 extent cells, 4367 placement rows; they equal the files: True.

## 9. Ambiguities of the registered text

| id | where | what is open | readings | which reproduces the committed numbers | effect |
|---|---|---|---|---|---|
| W1 | docs/VOL_DIAL.md 0.4: numpy default_rng(20261206), categories resampled with replacement, 'the draws are generated once per set of categories' | the call that makes the draws, the numbering of the categories, whether a subset context (without the six flagged scenes, 20 mL and above) draws over the categories present or over all 21 | one call integers(0, K, (B, K)): 4040 of 4040 ends; B calls of integers(0, K, K): 4040; choice(K, (B, K)): 4040; categories alphabetical = in order of first appearance by scene id: 4040; reverse alphabetical: 2070; K fixed at 21 also in the subsets: 2604 | one call (the three call forms give one stream), categories alphabetical (= first appearance, the scenes are numbered in alphabetical category order), K = the categories present in the context | none for the committed numbers; a reversed numbering would change 1970 ends, a fixed K of 21 would change 1436 |
| W2 | docs/VOL_DIAL.md 0.4: '95 % percentile bootstrap' | the interpolation of the percentile | lower: 3531; higher: 3531; nearest: 3531; midpoint: 3531; hazen: 3531; weibull: 3531; linear: 4040 of 4040 | numpy's default (linear): all ends; every other method reproduces the ends that sit on a single data value only | none for the committed numbers |
| W3 | docs/S3D_EASY.md 0.5 (the score = the worse sensor's median) and its second-event passage (interval from the maximum of the two sensors' replicate medians) | how the interval of the score is formed | score interval = ends of the sensor with the larger point median: 218 of 404 rows; score interval = max of the two sensors' interval ends: 226 of 404 rows; maximum of the two sensors' replicate medians: all 404 rows | the maximum of the two sensors' replicate medians, replicate by replicate | the other two readings would change about half of the score intervals |
| W4 | docs/S3D_FIT.md 1.3c: 'both sensors pooled; median absolute percentage error of the item' | how two sensors are pooled into one number per category | median over the pooled (item, sensor) values: 210 of 210 cells (largest difference 7.1e-15); mean of the two sensors' medians: 117 of 210 cells (largest difference 6.6); larger of the two sensors' medians: 27 of 210 cells (largest difference 32) | the median over the pooled (item, sensor) values | the mean or the larger of the two sensors' medians would change most cells (up to 6.6 and 31.6 points) |
| W5 | docs/S3D_FIT.md 1.5: 'the ratio to the power 3/2 minus one, in per cent' (height, long, short shares of the volume factor) | median of the per-item shares, or the share of the median ratio | largest difference to the committed doc_extent columns: median of per-item values 4.38e-13; transform of the median ratio 3.74e-04 | the median over items of 100 (ratio^1.5 - 1) | no printed number changes (the transformed median differs by at most 4e-4 per cent points) |
| W6 | docs/S3D_FIT.md 1.5 item 2: 'T6 minus T0 of the median of s_ext^3' (extent_paired.csv) | difference of the two medians, or median of the per-scene differences | 28 of 28 rows differ between the readings (largest difference 1.249); ip rung B s_ext^3: -0.0515 (median of differences) against -0.0625 (difference of medians) | the median over scenes of (T6 - T0), with its own category-clustered interval | the printed -0.051 [-0.071, -0.040] is the first reading; the doc's words read as the second (-0.062): a wording problem, the number is consistent with the committed file |
| W7 | docs/S3D_EASY.md 0.5: 'the population of 20 mL and above' | inclusive or strict | 37 items either way; the nearest true volumes to 20 mL are [0.086, 1.495] mL away | either | none |
| W8 | docs/S3D_EASY.md 3.4: convex = gt_convexity >= 0.8411 (the earlier track's split) | inclusive or strict, and the threshold itself | 19 convex either way; the nearest convexity values are [0.0114, 0.0254] away | either | none for 0.8411; a threshold within 0.011 would move one item |
| W9 | the committed files' print precision | how close 'agree' has to be | q1 / q2 tables, by_category, extents, placements print full double precision: my numbers agree to 5.0e-14; item_rows.csv prints the baseline volumes with 10 significant digits and the true volumes with 6 decimals (the blend formula applied to the rows' own columns differs from the stored blend by up to 8.4e-08 mL, V_close = v_carve + hidden - X by up to 5.2e-08 mL) | absolute difference of at most 1e-9 for the full-precision files; 2e-7 mL for identities among 10-digit columns | none: the tables were made from the committed rows, and my numbers from the same rows agree to the last printed digits |
| W10 | docs/S3D_FIT.md 1.3: 'the polished E0 start alone misses the winning IoU by more than 0.02 in 18.7 % of the meshes' | what iou_e0 of align_rows.csv is (0.12 (d) records 'the IoU of every start', not whether it is polished) | share of meshes with iou - iou_e0 > 0.02: 18.66 %; p10 of iou - iou_e0 -0.0032 (negative) | mean((iou - iou_e0) > 0.02) = the committed share | the number is reproduced; that it describes the polished E0 start is the doc's reading of a column that the registered text does not define |
| W11 | docs/S3D_FIT.md 0.12 (d): 'the best view by IoU' | Chamfer and volume ratio of the best view: at the highest-IoU view, or the best of each | median over items 1.4177 [committed 1.4177] against 1.3814 | the values at the highest-IoU view | the other reading changes the item-level best-view Chamfer median |
| W13 | docs/S3D_FIT.md 0.12 (d): 'V_aligned / V_true' (vol_ratio of align_rows.csv) | what V_true is: the gt.json volume, or the volume of the true solid built from the samples | volume_ml / vol_ratio of the item rows is ONE number per scene (all three arms, both mask sources, every cell: relative spread at most 1e-9) and differs from the gt.json volume by up to 2.9e-05; rebuilt as vol_ratio x gt.json volume the aligned volumes differ from the item rows by up to 2.2e-04 mL | vol_ratio is relative to the volume of the true solid, not to the gt.json volume | none on any printed number (relative 3e-5 at most); the tables are made from the volumes of the rows and agree to the last digit |
| W14 | docs/S3D_FIT.md 0.12.1: 'category-clustered intervals of the medians' of the placement statistics | for which rows of placement_summary.csv an interval is made (mesh, item, category level) | 52 of 1196 rows carry an interval (the item-level rows); the mesh-level rows (meshes are not independent: 12 per item) and the category-level rows (1 to 3 items) have none | item level only, as committed | none on any committed number; the mesh-level medians of Table 1.4 are not quoted in the doc |
| W12 | docs/S3D_EASY.md 0.10.4 (c): 'includes 0 = lower end <= 0 <= upper end' | whether an end exactly at 0 excludes | the committed interval ends of the paired differences of the Q tables (self-differences left out) closest to 0 are 0.0091 away | either | none |

## 10. Tests and mutants

Tests: 42 passed in 150.66s (0:02:30) (`pipeline/tests/test_s3dfit_ceil_indep.py`: synthetic frames for every definition, the committed files for the integration tests).
Mutation check (`mutation_check.json`): **93 of 93 deliberate defects caught** (55 of 55 defects in copies of the tool, each caught by a failing test; 38 of 38 defects planted in copies of the committed data). Survivors: none.

## 11. Files

`verdict.json`, `mutation_check.json`, `indep_report.md` (this file); csv: `q1_mine.csv`, `q2_mine.csv` (my recomputed Q tables), `part1_q_points_rebuild_references.csv`, `part2_replay_registered_seed.csv`, `part2_mc_end_summary.csv`, `part2_interval_robustness.csv`, `part2_single_median_robustness.csv`, `part2_draw_and_percentile_readings.csv`, `part2_doc_quoted_ends_stability.csv`, `part2_A2_pruning_robustness.csv`, `part6_doc_A2_numbers.csv`, `monte_carlo_provenance.json`, `part3_category_convexity_align.csv`, `part4_extent.csv`, `part5_placement.csv`, `part6_doc_numbers.csv`, `part6_sentences.csv`, `part7_order_of_events_checks.csv`, `part7_git_facts.json`, `ambiguities.csv`.
