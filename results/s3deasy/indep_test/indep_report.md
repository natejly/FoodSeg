# Independent re-derivation of the second TEST event (SAM 3D arms) (track MAIN/s3deasy)

Written 2026-12-06 16:32:15 CST by the independent checker of this track. Tool `pipeline/tools/s3deasy_test_indep.py` (standard library, numpy and pandas only), tests `pipeline/tests/test_s3deasy_test_indep.py`. Every number below comes from a file under `results/s3deasy/indep_test/` produced by that tool from `results/s3deasy/test_rows.csv` (the S-arm volumes, no truth) and the first event's per-item file `results/voldial/test/test_arm_volumes.csv` (C1, C2, R0 and `true_vol_ml`); the committed outputs (`test_score/{tables.csv, comparisons.csv, summary.json, report.md}`, the gate files, `docs/S3D_EASY.md` section 7) are used only as the numbers to compare with. This file does not grade the result (whether SAM 3D is good or bad is not the question): it says where a second implementation, written from the registered text alone, agrees and disagrees with the committed numbers, and how exactly the printed statements are determined by the bootstrap.

## 0. Independence

* Written from the registered text: `docs/S3D_EASY.md` 0.5, A3 (items 2 to 4), A3.w, A4, A4.w, A4.w-c, the planner's notes of 2026-12-06, section 4 and section 7, and the passages of `docs/VOL_DIAL.md` that they cite (0.4, 0.7). The structure follows `pipeline/tools/voldial_test_indep.py` and `pipeline/tools/s3deasy_dev_indep.py` (models; their code is not imported).
* Not opened before my numbers were written, and not opened at all in the end: `pipeline/eval/s3deasy_test_score.py`, `s3deasy_test_rows.py`, `s3deasy_score.py`, `s3deasy_freeze.py`, `voldial_score.py`, `voldial_stats.py`, `voldial_r2a.py`, `voldial_test.py` and their tests. Only git metadata of the scorer module (commit times, `git log`, `git diff --quiet`, `git status`) and the diff of the cell list were read, for part 6. There was no disagreement to explain, so none of them was ever opened.
* Read as data: the committed outputs and gate files named above, the freeze file (never as a source of constants: B, the seed, the weights, the floor, the threshold and the groups are written in the tool from the text and compared with the file), the first event's committed `arms.csv` / `comparisons.csv`. Scenes s996000 to s997999 and the cluster were not touched. The layout of `tables.csv` / `comparisons.csv` and the wording of the six statement lines were taken from the committed files (they are not derivable from the registered text).

## 1. Result in one table

| part | numbers or checks compared | disagreements | largest absolute difference |
|---|---|---|---|
| 1 arms and point statistics (tables.csv, comparisons.csv, report.md, the rows' own T columns) | 9874 | 0 | 5.00e-09 |
| 2 interval ends at the registered seed (my own category-clustered bootstrap) | 5232 | 0 | 4.54e-08 |
| 3 the six statements and the intervals of item 3 (vs summary.json, the doc, the quoted numbers) | 54 | 0 | 7.11e-15 |
| 4 counts and gates (gate files, fit and rows checks, the first event's own tables, summary.json counts) | 698 | 0 | 1.23e-13 |
| 5 the doc (section 7 tables, bullets, claims, the DEV values; dev_tables.csv recomputed from the DEV rows; differences are rounding to one decimal, 0.05 at most) | 6687 | 0 | 5.00e-02 |
| 6 order of events (git) | 56 | 0 | - |
| **total** | 22601 | 0 |  |

**Findings.**

* No committed number disagrees with its re-derivation: 22601 numbers and checks compared, 0 disagreements. The point statistics agree at the print precision of the committed tables (10 significant digits): largest difference 5.00e-09 absolute = 0.4999 of a unit of the last printed digit; the registered text (`default_rng(20261206)`, categories alphabetical, numpy's linear percentile, one fresh generator per context) determines the draws and reproduces all 5232 committed interval ends.
* The six statements of A3 item 3 are reproduced verbatim and all six read "does not hold" (the interval of T_k - C1 includes 0 in every one); at no one of the 500 other seeds does any of them hold, and the exact bootstrap probability that T_k - C1 is at or above 0 is T1 gt 38.9 %, T2 gt 64.6 %, T3 gt 80.5 %, T1 sam 41.7 %, T2 sam 74.8 %, T3 sam 63.3 % (a statement would hold if that probability were below 2.5 %).
* Of the six intervals that the doc or the worker's report reads as excluding 0, 3 are robust (group I, GT masks, 20 mL and above, T1 - C1; group II, chain's masks, all items, T1 - C2; group I, GT masks, all items, C1 - C2: the exact probability of the other side, including 0, is 1.28 % to 1.56 %, against the threshold of 2.5 %, and the interval excludes 0 at 100 % of the 500 seeds) and 3 sit on the edge (T1 - R0, GT masks, all items; T1 - R0, chain's masks, all items; T1 - C2, chain's masks, 20 mL and above: exact probability 2.23 % to 2.37 %, so the interval excludes 0 at only 82 % to 95 % of the seeds, the binomial law of the replicate count predicts 80.1 % to 96.7 %; another seed would print an interval that includes 0 in 10 %, 5 %, 18 % of the runs respectively). Section 4 has the table.
* Over all 288 paired differences of the 12 contexts (the first event's three, the T arms against C1, C2, R0 and the read-outs), 77 committed intervals exclude 0: 70 robust (the committed reading at 99 % or more of the runs predicted from the exact probability), 6 on the edge, 1 against (sam masks, all items, C1-R0 (exact P of the other side 2.50 %, interval excludes 0 at 48 % of the seeds)); of the 211 that include 0, 210 are robust, 1 on the edge (gt masks, all items, C1-R0 (exact P of the other side 2.51 %, interval excludes 0 at 47 % of the seeds)), 0 against. The exact B = infinity interval has the same reading as the committed one in 287 of 288.
* The doc: every number of section 7 (2886 table and bullet numbers, 97 claims, 16 commit times) agrees; the DEV values it quotes agree with `dev_tables.csv` and with my own recomputation of the DEV table from `results/s3deasy/item_rows.csv`.
* Order of events: clean (section 7 below); the repair changed exactly the 56 lidar_v3b lines of the TEST cell list (lines 29 to 56 and 85 to 112) and nothing else.

## 2. Arms and point statistics (part 1)

**Arms** (from the rows, by the formulas of the freeze file and A4): T1 = exp(0.75 ln max(C2, 1) + 0.25 ln max(S_mid, 1)) with S_mid = (S_fuse + f) / 2 recomputed, T2 = S_hid, T3 = S_mid, RO_f = f, RO_fuse = S_fuse, RO_f075 and RO_fuse075 the log-blends of f and S_fuse with C2 at weight 0.75; C1, C2, R0 from the first event's file. The rows' own T1, T2, T3 and S_mid columns equal my recomputation (largest difference 5.7e-14 mL, 448 numbers). Errors: APE = 100 |V - V_true| / V_true, signed = 100 (V - V_true) / V_true, per sensor median, signed median, p90 (numpy linear) and mean; score = the larger of the two sensors' medians; contexts = group (all, I, II) x mask source x population (all items, true volume of 20 mL and above), the loss rule inside a context (0 items lost).

**Criterion.** A committed number agrees when my value rounds to it at its 10 significant digits, i.e. the difference is at most half a unit of the last printed digit (counts and text cells: equality). 4440 point numbers, counts and text cells of `tables.csv` and `comparisons.csv`: 0 disagreements, largest absolute difference 5.00e-09 (0.4999 of a unit of the last digit). `report.md`: 4986 cells (rounded to 1 decimal, the asterisks, the statement lines): 0 disagreements.

## 3. Paired differences and intervals (part 2)

**(a) Registered seed.** My own category-clustered percentile bootstrap (categories of the context resampled with replacement, all their items with them, the same draws for both sensors and every arm and difference of a context) reproduces **5232 of 5232** committed interval ends (medians, signed medians, p90, means per sensor, scores and paired differences, every context), largest absolute difference 4.54e-08 (0.5000 of a unit of the last digit). The text determines the draws up to readings that give the same stream (table):

| reading | ends reproduced | not reproduced |
|---|---|---|
| registered reading: integers((B, K)), alphabetical, linear, one fresh generator per context | 5232 of 5232 | 0 |
| B calls of integers(K) | 5232 of 5232 | 0 |
| choice(K, (B, K)) | 5232 of 5232 | 0 |
| categories numbered in order of first appearance (by scene) | 5232 of 5232 | 0 |
| categories numbered in reverse alphabetical order | 3664 of 5232 | 1568 |
| ONE generator seeded once and used for the contexts in turn | 3798 of 5232 | 1434 |
| percentile method lower | 4836 of 5232 | 396 |

(Every other percentile method of numpy gives the same 4836 as `lower`; `results/s3deasy/indep_test/replay_variants.csv` lists all.)

**(b) Exact bootstrap distribution** (all multisets of the drawn categories with their multinomial probabilities: 352 716 for 11 categories, 92 378 for 10, 462 for 6, 126 for 5, 35 for 4; this is B = infinity). For every interval of the tables (1080 intervals) and every paired difference (864: score and per sensor) the exact 2.5 % and 97.5 % quantiles are in `exact_intervals.csv` and `exact_differences.csv`, with the exact probability that each difference is below, at and above 0. The registered-seed ends lie within Monte-Carlo error of the exact quantiles: 1 of 3888 ends are beyond 3 Monte-Carlo standard errors (largest |z| = 3.05); the registered run is an ordinary draw of the procedure. The exact quantile is the smallest value whose cumulative bootstrap probability reaches q (the limit of numpy's linear percentile as B grows); the enumeration is checked against brute-force enumeration of all K^K ordered draws on small cases (tests) and, for the six intervals of item 3, against 3000 further seeds each (section 4: the number of replicates on the other side of 0 has the mean and sd of the binomial law of the exact probability).

**(c) 500 other seeds** (1..500 (the registered seed 20261206 is not among them), B = 10 000, each with its own draws per context). Of the 912 interval ends that section 7 prints, 373 print the same first decimal at every seed, 529 at 90 % or more of the seeds, 727 at half or more, 185 at fewer than half (mean share 0.78); the Monte-Carlo standard deviation of an end is 0.028 points at the median and 1.35 at most. With another seed the first decimal of many printed interval ends would differ; the point estimates do not depend on the seed.

## 4. The six statements and the intervals of item 3 (part 3)

**The statements** (T_k better than the owner's blend on held-out foods iff the upper end of the interval of T_k - C1 is below 0; GT masks, all items decides; the chain's masks is a read-out). My lines, equal to the six lines of 7.2:

```
T1 gt/all: does not hold: the interval of T_k - C1 includes 0 (T_k - C1 = -1.5 [-6.8, +2.2])
T2 gt/all: does not hold: the interval of T_k - C1 includes 0 (T_k - C1 = +1.4 [-4.6, +5.4])
T3 gt/all: does not hold: the interval of T_k - C1 includes 0 (T_k - C1 = +5.4 [-5.1, +10.0])
T1 sam/all: does not hold: the interval of T_k - C1 includes 0 (T_k - C1 = +0.2 [-6.5, +2.1])
T2 sam/all: does not hold: the interval of T_k - C1 includes 0 (T_k - C1 = +2.3 [-5.5, +6.8])
T3 sam/all: does not hold: the interval of T_k - C1 includes 0 (T_k - C1 = +3.1 [-7.5, +8.0])
```

| statement | committed reading | exact 95 % interval | exact P(diff >= 0) | exact reading | seeds at which it holds |
|---|---|---|---|---|---|
| T1 gt/all | does not hold: the interval of T_k - C1 includes 0 | [-6.84, +2.22] | 38.9 % | does not hold: the interval of T_k - C1 includes 0 | 0.0 % |
| T2 gt/all | does not hold: the interval of T_k - C1 includes 0 | [-4.69, +5.45] | 64.6 % | does not hold: the interval of T_k - C1 includes 0 | 0.0 % |
| T3 gt/all | does not hold: the interval of T_k - C1 includes 0 | [-5.13, +10.08] | 80.5 % | does not hold: the interval of T_k - C1 includes 0 | 0.0 % |
| T1 sam/all (read-out) | does not hold: the interval of T_k - C1 includes 0 | [-6.40, +2.09] | 41.7 % | does not hold: the interval of T_k - C1 includes 0 | 0.0 % |
| T2 sam/all (read-out) | does not hold: the interval of T_k - C1 includes 0 | [-5.38, +6.83] | 74.8 % | does not hold: the interval of T_k - C1 includes 0 | 0.0 % |
| T3 sam/all (read-out) | does not hold: the interval of T_k - C1 includes 0 | [-7.45, +8.12] | 63.3 % | does not hold: the interval of T_k - C1 includes 0 | 0.0 % |

**The intervals that the doc or the worker's report reads as excluding 0.** `P(other)` is the exact bootstrap probability of the side that includes 0 (P(diff >= 0) for an interval below 0, P(diff <= 0) for one above 0); the 95 % percentile interval at B = infinity excludes 0 iff it is below 2.5 %. `seeds` is the share of the 500 seeds at which the interval of B = 10 000 draws excludes 0 on the committed side; `predicted` the range that the binomial law of the count of replicates on the other side gives from the exact probability.

| interval | committed | exact interval | P(other) | seeds | predicted | reading |
|---|---|---|---|---|---|---|
| T1 - R0, GT masks, all items | -8.3 [-16.3, -0.4] | [-16.37, -0.17] | 2.31 % (P(diff >= 0)) | 89.6 % | 89.1 % to 90.3 % | edge |
| T1 - R0, chain's masks, all items | -6.5 [-15.8, -0.5] | [-15.68, -0.38] | 2.23 % (P(diff >= 0)) | 94.8 % | 96.2 % to 96.7 % | edge |
| T1 - C2, chain's masks, 20 mL and above | -1.3 [-4.3, -0.1] | [-4.35, -0.04] | 2.37 % (P(diff >= 0)) | 82.4 % | 80.1 % to 81.9 % | edge |
| group I, GT masks, 20 mL and above, T1 - C1 | -5.0 [-8.6, -0.1] | [-8.64, -0.13] | 1.56 % (P(diff >= 0)) | 100.0 % | 100.0 % to 100.0 % | robust |
| group II, chain's masks, all items, T1 - C2 | -2.6 [-3.5, -0.2] | [-3.55, -0.17] | 1.55 % (P(diff >= 0)) | 100.0 % | 100.0 % to 100.0 % | robust |
| group I, GT masks, all items, C1 - C2 | 3.2 [0.2, 4.0] | [+0.22, +4.04] | 1.28 % (P(diff <= 0)) | 100.0 % | 100.0 % to 100.0 % | robust |

In plain words: The T1 - R0, GT masks, all items interval (-8.3 [-16.3, -0.4]) is on the edge: its exact probability of the other side is 2.31 % against the 2.5 % threshold, and it excludes 0 at 89.6 % of the seeds. Another seed would print an interval that includes 0 about 10 % of the time. The T1 - R0, chain's masks, all items interval (-6.5 [-15.8, -0.5]) is on the edge: its exact probability of the other side is 2.23 % against the 2.5 % threshold, and it excludes 0 at 94.8 % of the seeds. Another seed would print an interval that includes 0 about 5 % of the time. The T1 - C2, chain's masks, 20 mL and above interval (-1.3 [-4.3, -0.1]) is on the edge: its exact probability of the other side is 2.37 % against the 2.5 % threshold, and it excludes 0 at 82.4 % of the seeds. Another seed would print an interval that includes 0 about 18 % of the time. The group I, GT masks, 20 mL and above, T1 - C1 interval (-5.0 [-8.6, -0.1]) is robust: its exact probability of the other side is 1.56 % against the 2.5 % threshold, and it excludes 0 at 100.0 % of the seeds. The group II, chain's masks, all items, T1 - C2 interval (-2.6 [-3.5, -0.2]) is robust: its exact probability of the other side is 1.55 % against the 2.5 % threshold, and it excludes 0 at 100.0 % of the seeds. The group I, GT masks, all items, C1 - C2 interval (3.2 [0.2, 4.0]) is robust: its exact probability of the other side is 1.28 % against the 2.5 % threshold, and it excludes 0 at 100.0 % of the seeds.

**The statements of 7.2 and 7.4 are robust.** All 12 intervals of T_k - C1 in the four contexts of 7.2 include 0 (12 of 12; label robust in 12: the exact probabilities of the sides are 16.2 % at the least, so no seed would exclude 0); of the 24 intervals of 7.4 (two groups, four contexts, three arms) 1 excludes 0 on the improving side and 23 include 0, 24 of 24 are robust in the sense of the label below.

**More seeds for these six intervals** (`edge_validation.csv`: seeds 1001 to 4000, B = 10 000): the share of seeds that exclude 0 is T1 - R0, GT masks, all items 89.4 % (binomial prediction 89.1 % to 90.3 %); T1 - R0, chain's masks, all items 96.0 % (binomial prediction 96.2 % to 96.7 %); T1 - C2, chain's masks, 20 mL and above 82.6 % (binomial prediction 80.1 % to 81.9 %); group I, GT masks, 20 mL and above, T1 - C1 100.0 % (binomial prediction 100.0 % to 100.0 %); group II, chain's masks, all items, T1 - C2 100.0 % (binomial prediction 100.0 % to 100.0 %); group I, GT masks, all items, C1 - C2 100.0 % (binomial prediction 100.0 % to 100.0 %); the number of replicates on the other side has mean and sd 231.6 / 15.4, 223.2 / 15.2, 236.5 / 15.0, 156.2 / 12.4, 154.5 / 12.5, 128.4 / 11.3 against the binomial 230.9 / 15.0, 222.9 / 14.8, 236.7 / 15.2, 156.2 / 12.4, 154.5 / 12.3, 128.0 / 11.2. All six shares lie within three standard errors of the prediction: True. In every run the count of replicates at or above 0 decides the reading: the share lies between the share of runs with at most 249 such replicates and the share with at most 250 (6 of 6 intervals), and equals the latter in 6 of 6 (numpy's linear 97.5 % percentile of 10 000 values is below 0 when at most 249 are at or above 0, never when 251 or more are, and in the cases seen also when exactly 250 are).

Full table over all 288 paired differences of the 12 contexts: `reading_table.csv` (exact quantiles, probabilities, seed shares, binomial prediction, label). Committed intervals that exclude 0: 77; robust 70, edge 6, against 1. Committed intervals that include 0: 211; robust 210, edge 1, against 0; over the seeds 1 of them exclude 0 at more than 5 % of the seeds and 0 at more than half. The label is the one of the share predicted from the exact probability (robust: 99 % or more of the runs show the committed reading; against: below 50 %; else edge).

## 5. Counts and gates (part 4)

46 checks of counts, gates and hashes (0 failing), the first event's committed `arms.csv` (24 rows) and `comparisons.csv` (12 rows) re-derived by my own first-event contexts (540 numbers, the same count as `gate_first.json`, largest difference 1.2e-13), and the context counts of `summary.json` (112 counts):

| id | what | expected | found | ok |
|---|---|---|---|---|
| rows_n | rows = 28 items x 2 sensors x 2 mask sources | (112, 28) | (112, 28) | yes |
| rows_cells | one row per cell (112 distinct scene x sensor x masks) | 112 | 112 | yes |
| categories | 11 categories, 28 scenes, all in the split's TEST | (11, 28, True) | (11, 28, True) | yes |
| ge20_counts | 20 mL and above: 24 items in 10 categories (both mask sources) | ((24, 10), (24, 10)) | ((24, 10), (24, 10)) | yes |
| group_counts | groups: I 14 items / 5 categories, II 14 / 6; at 20 mL and above I 10 / 4, II 14 / 6 | ((14, 5), (14, 6), (10, 4), (14, 6)) | ((14, 5), (14, 6), (10, 4), (14, 6)) | yes |
| groups_cover | the two groups are exactly the 11 categories, disjoint | (11, 0) | (11, 0) | yes |
| items_without_S | 0 rows without an S value; has_S true in every row | (0, 112) | (0, 112) | yes |
| lost_items | 0 items lost in each of the 16 contexts (mine: 12 contexts with the loss rule, 4 first-event contexts without) | 0 | 0 | yes |
| summary_dropped | summary.json: n_items_dropped 0 in every context | [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0] | [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0] | yes |
| fallbacks | 0 S_hid fallbacks (rows, fit summary, rows checks) | (0, 0, 0) | (0, 0, 0) | yes |
| hid_errors | 0 hid_error entries (fit summary), none by scene, no hid_error cell | (0, 0, 0) | (0, 0, 0) | yes |
| meshes | 12 usable meshes in 108 cells and 9 in 4 cells (rows' n_meshes vs the fit summary), none below 3 | ({12: 108, 9: 4}, {12: 108, 9: 4}, 9) | ({12: 108, 9: 4}, {9: 4, 12: 108}, 9) | yes |
| views | 1332 views over 112 cells (rows' n_views summed vs the fit summary), 0 error files, 0 views without a mesh, 0 fuse errors | (1332, 1332, 0, 0, 0) | (1332, 1332, 0, 0, 0) | yes |
| fit_time | mean 116.0 s and at most 208.4 s per cell | (116.0, 208.4) | (116.0, 208.4) | yes |
| fit_flags | fit summary ok, 112 of 112 cells, no cell below 3 meshes, no bad receipt, no forbidden output | (True, 112, 112, [], [], []) | (True, 112, 112, [], [], []) | yes |
| rows_checks | rows checks: ok, 112 rows, 28 items, 112 of 112 with all S, 112 of 112 receipts ok, 0 category mismatches, no truth column | (True, 112, 28, 112, 112, 112, 0, False) | (True, 112, 28, 112, 112, 112, 0, False) | yes |
| rows_checks_carve | the fits' forced-carve volume equals the first event's in 112 of 112 cells at 1e-6 mL; S_mid equals (S_fuse + f) / 2 in every row; minimum 3 meshes | (112, True, True, True) | (112, True, True, True) | yes |
| no_truth_columns | the rows file has no true volume and no error column | [] | [] | yes |
| id_identity | item ids of the rows equal the first event's in 112 of 112 rows | (112, 0) | (112, 0) | yes |
| category_identity | category of every row = its scene's (split file) and = the first event file's | (0, 0) | (0, 0) | yes |
| reference_identity | C1, C2, R0 of the rows equal the first event's columns (max \|diff\| < 1e-9 mL) | True | True | yes |
| arms_identity | the rows' S_mid, T1, T2, T3 equal my recomputation (max \|diff\| < 1e-9 mL) | True | True | yes |
| sam_item_ids | the chain's item id of the first event's file = sam_items_T0_test.csv for every scene (28 of 28) | (28, 0) | (28, 0) | yes |
| sam_ids_same_both_sensors | the same chain instance id under both sensors in every scene | 0 | 0 | yes |
| identity_pass | identity of the 112 stock cells with the first event: ok, 0 id mismatches, 0 volume mismatches at 1e-6 mL, 0 missing, 0 not done | (True, 112, 0, 0, 0, 0, 1e-06) | (True, 112, 0, 0, 0, 0, 1e-06) | yes |
| identity_max | largest volume difference of the passing identity check below 1e-6 mL | True | True | yes |
| identity_failed_first | the first identity check (stage 3) failed: ok false, 168 volume mismatches, largest 56.7 mL, 0 id mismatches | (False, 168, 56.7, 0) | (False, 168, 56.7, 0) | yes |
| rerun_status | 112 of 112 captures DONE, 0 error files, 28 of 28 per cell tag; 56 re-run markers carry the repair's commit, the 56 iphone ones do not | (112, 0, [28, 28, 28, 28], [0, 0, 28, 28]) | (112, 0, [28, 28, 28, 28], [0, 0, 28, 28]) | yes |
| gate_dev | G-dev passed: 940 numbers, 40 table rows, 0 mismatches, tolerance 1e-9 | (True, 940, 40, 0, 1e-09) | (True, 940, 40, 0, 1e-09) | yes |
| gate_first | G-first passed: 540 numbers (24 arm rows, 12 comparison rows), 0 mismatches, max abs diff below 1e-9 | (True, 540, 24, 12, 0) | (True, 540, 24, 12, 0) | yes |
| gate_first_max | G-first max abs diff below 1e-9 | True | True | yes |
| sha_rows | sha256 of test_rows.csv = b6c04f85adb89a0f... in summary.json, rows checks and the doc | ('b6c04f85adb89a0fac0290c2ecdde501f35d2008e3752bd20d60893... | ('b6c04f85adb89a0fac0290c2ecdde501f35d2008e3752bd20d60893... | yes |
| sha_truth | sha256 of the first event's per-item file = the truth hash of summary.json | ec22ae5f261df76bd9310914c3ada9603201b4cc5add1dbbb44b159f1... | ec22ae5f261df76bd9310914c3ada9603201b4cc5add1dbbb44b159f1... | yes |
| sha_freeze | sha256 of frozen_s3d.json = a24b48726d446bf9... in summary.json, fit summary, rows checks and the doc | ('a24b48726d446bf9193dbc93c6e58da51b92395ce02d86728f1d4fb... | ('a24b48726d446bf9193dbc93c6e58da51b92395ce02d86728f1d4fb... | yes |
| sha_indep_dev | sha256 of indep_dev/freeze_check.json = the independent_check hash of summary.json | cca467b3bbc2a844920d962f430bb826f3b188a70c72b39494a8f6467... | cca467b3bbc2a844920d962f430bb826f3b188a70c72b39494a8f6467... | yes |
| indep_dev_keys | indep_dev/freeze_check.json: t1_choice_reproduced and frozen_arm_point_scores_reproduced both true (the scorer's precondition) | (True, True) | (True, True) | yes |
| summary_label | summary.json label, B and seed | ('second TEST event (SAM 3D arms)', 10000, 20261206) | ('second TEST event (SAM 3D arms)', 10000, 20261206) | yes |
| fz_t1 | T1 = S_mid\|w0.75, blend with weight 0.75 on plane closing | ('S_mid\|w0.75', 0.75, 'S_mid') | ('S_mid\|w0.75', 0.75, 'S_mid') | yes |
| fz_t1_formula | T1 formula text exp(0.75 ln max(V_plane, 1) + 0.25 ln max(S_mid, 1)) | True | True | yes |
| fz_t2_t3 | T2 = S_hid alone, T3 = S_mid alone | ('S_hid', None, 'S_mid', None) | ('S_hid', None, 'S_mid', None) | yes |
| fz_event_arms | three distinct arms, nothing aliased | (['S_mid\|w0.75', 'S_hid', 'S_mid'], 3, {'T1': [], 'T2': [... | (['S_mid\|w0.75', 'S_hid', 'S_mid'], 3, {'T1': [], 'T2': [... | yes |
| fz_groups | group I and II as in A3 item 3 | (['bell pepper', 'cabbage', 'cauliflower', 'chicken wings... | (['bell pepper', 'cabbage', 'cauliflower', 'chicken wings... | yes |
| fz_stats | B = 10000, seed 20261206, level 0.95, percentile, category clusters | (10000, 20261206, 0.95, 'percentile', 'category') | (10000, 20261206, 0.95, 'percentile', 'category') | yes |
| fz_statement | statement rule: upper end below 0, GT masks, population all | ("T_k is better than the owner's blend on held-out foods"... | ("T_k is better than the owner's blend on held-out foods"... | yes |
| fz_fit_outputs | fit outputs needed S_fuse, f, S_hid; rung B, capture T0; sensors ip, v3b | (['S_fuse', 'f', 'S_hid'], 'B', 'T0', ['ip', 'v3b']) | (['S_fuse', 'f', 'S_hid'], 'B', 'T0', ['ip', 'v3b']) | yes |
| fz_pop | population 20 mL and above is true volume >= 20 mL (SMALL_ML) | True | True | yes |

## 6. The doc (part 5)

Section 7 of `docs/S3D_EASY.md` has 24 tables with 136 rows; every cell is compared with my value (TEST rows) or with `dev_tables.csv` (DEV rows) after rounding to one decimal: 2886 numbers (tables, the six statement lines, the bullets of 7.2, 7.4 and 7.5), 0 disagreements, 0 rounding-boundary cases. 97 claims (table headings' counts, the 24 group intervals and their readings, the integer claims of 7.1, 7.4, 7.8, the six statement lines verbatim) and 16 commit times against git: all agree. The 696 DEV numbers of the doc agree with `dev_tables.csv`; and `dev_tables.csv` / `dev_comparisons.csv` themselves (3688 cells) are reproduced by my recomputation from `results/s3deasy/item_rows.csv` (C1 recomputed from `v_plane` and `v_carve`; reading the stored `blend|w0.75` arm row instead fails 646 of 3688 cells by up to 8e-8). Prose numbers outside the structured lines: 93, of which 92 equal a value that one of my checks computed or read and 1 are explained by explicit claims (`doc_prose_tokens.csv`).

## 7. Order of events (part 6)

| name | commit | commit time (CST) | subject |
|---|---|---|---|
| A3 | 37025c9d | 2026-12-05 10:19:33 | s3deasy amendment A3 (planner): a second, labelled TEST event for the SAM 3D arms (T1 = th |
| freeze | 1ec66a28 | 2026-12-05 10:44:07 | s3deasy A3: S3D arms frozen for the second TEST event (SAM 3D arms), from the DEV scoring  |
| A4 | 3643d0f5 | 2026-12-06 11:56:02 | s3deasy A4 (planner): component read-outs RO_f, RO_fuse, RO_f075, RO_fuse075 for the secon |
| A4.w-c | 76223fb2 | 2026-12-06 12:09:28 | s3deasy A4.w-c: clarification of the loss rule of A4.w 1 (inside a context, as the DEV sco |
| scorer_code | fabde8eb | 2026-12-06 12:18:34 | s3deasy stage 3 code for the second TEST event (SAM 3D arms), before any TEST fit: TEST mo |
| scorer_tables_layout | d6da4715 | 2026-12-06 12:27:25 | s3deasy stage 3, second code commit before any TEST fit: the scorer writes its tables.csv  |
| identity_failed | 36c6cdb0 | 2026-12-06 12:37:56 | s3deasy stage 3, STEP 3: the replay identity of the TEST stock cells with the first event  |
| notes | 7b2a49b7 | 2026-12-06 12:42:23 | s3deasy stage 3b, STEP 0: three dated notes of the planner in docs/S3D_EASY.md section A a |
| repair | a727c294 | 2026-12-06 12:44:49 | s3deasy stage 3b, STEP 1: repair of the TEST stock-cell lists, before any re-run or fit: t |
| rerun_script | 5c7d6812 | 2026-12-06 12:48:27 | s3deasy stage 3b, STEP 2 (before the run): scripts/bouchet/s3e_test_rerun_v3b.sh, the exac |
| rerun_status | 5a9b850e | 2026-12-06 13:01:33 | s3deasy stage 3b, STEP 2 (after the run): the 56 lidar_v3b TEST stock cells re-run on the  |
| identity_passed | 05eb8e2c | 2026-12-06 13:03:10 | s3deasy stage 3b, STEP 3: the replay identity of the TEST stock cells with the first event |
| rows_and_gates | 549b6867 | 2026-12-06 13:10:02 | s3deasy stage 3b, STEP 4: the TEST fits of the second TEST event (job 35951417 s3e_tfit, a |
| scoring | 7a272d29 | 2026-12-06 13:10:39 | s3deasy stage 3b, STEP 6: THE ONE SCORING of the second TEST event (SAM 3D arms), output c |
| doc | 47f109ad | 2026-12-06 13:17:07 | s3deasy stage 3b, STEP 7: docs/S3D_EASY.md section 7, the result of the second TEST event  |
| indep_dev | 37c76678 | 2026-12-06 11:58:42 | s3deasy independent DEV check, freeze part: T1 = S_mid\|w0.75 re-derived from the item rows |

| earlier | later | by time | by ancestry |
|---|---|---|---|
| A3 | freeze | yes | yes |
| freeze | A4 | yes | yes |
| A4 | scorer_code | yes | yes |
| A4 | A4.w-c | yes | yes |
| freeze | identity_failed | yes | yes |
| identity_failed | notes | yes | yes |
| notes | repair | yes | yes |
| repair | rerun_script | yes | yes |
| repair | rerun_status | yes | yes |
| repair | identity_passed | yes | yes |
| rerun_status | identity_passed | yes | yes |
| identity_passed | rows_and_gates | yes | yes |
| rows_and_gates | scoring | yes | yes |
| scorer_code | rows_and_gates | yes | yes |
| scorer_tables_layout | rows_and_gates | yes | yes |
| indep_dev | scoring | yes | yes |
| scoring | doc | yes | yes |
| A3 | rows_and_gates | yes | yes |
| freeze | rows_and_gates | yes | yes |
| A3 | identity_failed | yes | yes |
| A4 | rows_and_gates | yes | yes |

| file | commit of the event | commits after it | diff to it | worktree clean |
|---|---|---|---|---|
| results/s3deasy/test_rows.csv | 549b6867 | 0 | empty | yes |
| pipeline/eval/s3deasy_test_score.py | 7a272d29 | 0 | empty | yes |
| results/s3deasy/test_score/tables.csv | 7a272d29 | 0 | empty | yes |
| results/s3deasy/test_score/comparisons.csv | 7a272d29 | 0 | empty | yes |
| results/s3deasy/test_score/summary.json | 7a272d29 | 0 | empty | yes |
| results/s3deasy/test_score/report.md | 7a272d29 | 0 | empty | yes |
| results/s3deasy/frozen_s3d.json | 1ec66a28 | 0 | empty | yes |

**The repair (a727c294)** changed 56 lines of `cells_stock_T0_test.tsv` (lines 29 to 56 and 85 to 112 of 112; hunks @@ -29,28 +29,28, @@ -85,28 +85,28): all 56 removed and all 56 added lines are lidar_v3b lines, each added line differs from its removed line only in the scan folder (`mf3d/gen/scans/<scene>` to `mf3d/var/v3b_nom/stock/<scene>`: 56 of 56 pairs), the file has 56 v3b lines of 112 and is unchanged since. The coordination log (outside git) has the fit batch entry citing the passing identity check and the scoring entry giving 13:10:14 CST: yes.

## 8. Ambiguities of the registered text

| id | where | what is open | readings | which reproduces the committed numbers | effect |
|---|---|---|---|---|---|
| X1 | the task's 'agree at their print precision' and the print format of tables.csv / comparisons.csv (10 significant digits) | 1e-9 absolute cannot be met by a number of 10 or more (the last printed digit is 1e-8 or more); the criterion has to be chosen | absolute 1e-9 / rounding to the printed digits (difference at most half a unit of the committed number's last digit) | rounding to the printed digits: largest difference 5.00e-09 absolute = 0.4999 unit of the last digit; against full-precision files (first event arms.csv / comparisons.csv, summary.json) 1e-9 holds (largest 1.2e-13) | 765 of 2616 point numbers differ by more than 1e-9 absolute, all within the print rounding |
| X2 | docs/VOL_DIAL.md 0.4 'numpy default_rng(20261206) ... the draws are generated once per set of categories' (A4.w 2: 'one set of draws per context') | the call form that turns the generator into the (B, K) draws | integers(0, K, (B, K)): 5232 of 5232 ends reproduced / B calls of integers(0, K, K): 5232 / choice(K, (B, K)): 5232 | all three give the identical stream | none |
| X3 | the same sentence: which category is number 0 ... K-1 | the numbering of the categories behind the draws (the text does not name an order) | alphabetical: 5232 of 5232 / order of first appearance by scene id: 5232 / reverse alphabetical: 3664 | alphabetical = order of first appearance (the scenes are numbered in alphabetical category order) reproduces every committed end; reversed does not | a reversed numbering would change 1568 ends |
| X4 | A4.w 2: 'one set of draws per context shared by every arm, sensor and difference'; VOL_DIAL 0.4 'generated once per set of categories' | whether one generator runs through the contexts in turn or each context starts from the seed | a fresh default_rng(seed) per context: 5232 of 5232 / one generator seeded once, contexts in turn: 3798 | a fresh generator per context (per set of categories) | the other reading would change 1434 ends |
| X5 | '95 % percentile bootstrap' | the interpolation of the percentile is not named | numpy linear (default): 5232 of 5232; every other method of numpy: 4836 of 5232 | numpy's default (linear) | none for the committed numbers (the other methods agree on the ends that sit on one data value) |
| X6 | A4.w 2: 'the score = the worse sensor's median APE, its interval from the maximum of the two sensors' replicate medians' | whether the score's interval is the percentile interval of the replicate maxima or the larger of the two sensors' interval ends | replicate scores: 240 of 240 score ends / larger of the sensors' ends: 150 | the interval of the replicate scores (A4.w 2's own words) | the other reading changes 90 ends |
| X7 | A4.w 2: 'per sensor the difference of the medians (negative = X better)' | the difference of the two sensors' medians or the median of the item-wise differences | difference of the medians: 576 of 576 per-sensor differences / median of item-wise differences: 1 | the difference of the medians | the per-sensor columns of comparisons.csv and report.md rest on it; the score differences do not |
| X8 | A3.w 2 / A4.w 5: 'V = exp(0.75 ln max(V_plane, 1) + 0.25 ln max(S, 1))' (the weight of the blend and the 1 mL floor) | which volume the 0.75 weights (A3 item 2 says only 'w in {0.25, 0.5, 0.75}'), and whether the floor applies | 0.75 on plane closing (A3.w 2): T1 score 8.776 / 0.75 on the S arm: 10.303; the floor: smallest volume of any arm in any context 12.3 mL, so the floor never acts | 0.75 on plane closing (also the freeze file's formula); the floor changes no number | the other weight would change T1, RO_f075, RO_fuse075 (e.g. T1 GT/all score 10.3 instead of 8.8) |
| X9 | A3.w 2: 'the category of a row is its SCENE's, ..., never its name' | the cluster of a row: the scene's category from the split file, or the item's name (the chain names 12 distinct items in 28 scenes, 2 rows differ from the category) | scene's category: all ends reproduced / the item's name: 480 of 5232 ends and 236 of 4440 point cells not reproduced | the scene's category | only the chain-mask contexts could differ; the name reading breaks the committed numbers |
| X10 | A4.w 2: 'the categories of the context as clusters' for the population 20 mL and above | whether a category without an item in the population still counts as a cluster (K = 11 or 5 instead of 10 or 4) | the categories present (K = 10 for all items, 4 for group I, 6 for group II): all ends reproduced / empty categories kept (K = 11, 5, 6): 912 of 2424 ends of the 20 mL and above contexts not reproduced | the categories present in the context | the other reading would change the intervals of the 20 mL and above contexts (group II is unchanged: all its items are 20 mL and above) |
| X11 | A4.w 1 ('left out of EVERY context') against A4.w-c ('inside a context') | the reach of the loss rule | every context / inside a context | no item was lost in any context, so both readings give the committed numbers | none here |
| X12 | A4.w 1 'true volume of 20 mL and above' and A4.w 3 'holds iff the upper end ... is below 0' | strict or inclusive at 20 mL and at 0 | true volume >= 20 or > 20; upper end < 0 or <= 0 | either: the nearest true volume to 20 mL is 21.19 mL (none at 20) and the nearest interval end to 0 is 0.066 (none at 0) | none |
| X13 | A4.w 3: 'the populations of 20 mL and above are printed as read-outs' | the scorer prints statements for the population all only (six lines); the doc's reading of the 20 mL rows is the worker's (7.2) | a statement line per context / the six lines of the scorer | my rule (upper end < 0) applied to the 20 mL and above rows gives 'includes 0' for all six of them, as the doc reads | none on any number |
| X14 | A4.w 5 / docs/S3D_EASY.md 0.9.10: C1 of the DEV rows ('BL\|w0.75, recomputed from the rows') for the DEV values quoted in 7.5 and 7.6 | item_rows.csv holds a stored arm row blend\|w0.75 (volumes rounded to 10 digits) and the components v_plane and v_carve | C1 recomputed from v_plane and v_carve: dev_tables.csv and dev_comparisons.csv reproduced in 3688 of 3688 cells / the stored arm row: 3042 of 3688 | recomputed from the components (the reading of the DEV scorer; the same ambiguity W3 as in the DEV check) | the stored-row reading changes the 10th digit of some DEV numbers (up to 8e-8), never a number of the doc at one decimal |
| X15 | the statement lines of 7.2 (format '+2.2', '[-6.8, +2.2]') | the wording and sign format are not in the registered text | - | my line formatter reproduces the six lines of the doc verbatim, but the format was taken from the doc (not derived) | none |

## 9. Tests and mutants

Tests: 48 passed in 189.11s (0:03:09) (`pipeline/tests/test_s3deasy_test_indep.py`: synthetic frames for every definition, brute-force resampling and brute-force enumeration against the fast code, the committed files for the integration tests).

Mutation check (`mutation_check.json`): **78 of 78 deliberate defects caught** (49 of 49 defects in copies of the tool, each caught by a failing test of the test file; 29 of 29 defects planted in copies of the data: a wrong number in a copy of `tables.csv`, a wrong interval end in a copy of `comparisons.csv`, swapped sensor labels or a changed category in a copy of the rows, a changed number or table cell in a copy of the doc, a changed statement). No survivor. One further defect (exact quantile from the right (searchsorted side='right' instead of 'left')) is equivalent: it changes nothing unless q - 1e-12 equals a cumulative probability exactly; identical quantiles in 100000 of 100000 random cases (`mutation_check.json`, `equivalent_mutants`).

## 10. Files

`verdict.json`, `mutation_check.json`, `indep_report.md` (this file); csv: `compare_tables.csv` and `compare_comparisons.csv` (every cell of the committed tables against mine), `compare_first_event.csv`, `compare_summary_json.csv`, `compare_report_md.csv`, `arms_identity.csv`, `replay_variants.csv`, `exact_intervals.csv`, `exact_differences.csv`, `seed_summary.csv` (every end over the seeds), `reading_table.csv`, `item3_intervals.csv`, `edge_validation.csv`, `statements.csv`, `doc_numbers.csv`, `doc_claims.csv`, `doc_prose_tokens.csv`, `dev_tables_recomputed.csv`, `counts_and_gates.csv`, `git_facts.json`, `ambiguities.csv`.
