# Independent re-derivation of the DEV scoring and of the freeze of the SAM 3D arms (track MAIN/s3deasy)

Written 2026-12-06 13:09:47 CST by the independent checker of this track. Tool `pipeline/tools/s3deasy_dev_indep.py` (standard library, numpy and pandas only), tests `pipeline/tests/test_s3deasy_dev_indep.py`. Every number below comes from a file under `results/s3deasy/indep_dev/` produced by that tool from `results/s3deasy/item_rows.csv`; the committed outputs (`score/tables.csv`, `score/summary.json`, `score/report.md`, `frozen_s3d.json`, `docs/S3D_EASY.md`) are used only as the numbers to compare with. This file does not grade the result (whether SAM 3D is good or bad is not the question): it says where a second implementation, written from the registered text alone, agrees and disagrees with the committed numbers.

## 0. Independence

* Written from the registered text: `docs/S3D_EASY.md` sections 0, A (A1, A2, A3 with A3.w), 0.9, 0.10 and the passages of `docs/VOL_DIAL.md` (0.4, 0.7, A1 to A4) and `docs/VOL_DIAL_R2A.md` that they cite. The structure of the check follows `pipeline/tools/voldial_test_indep.py` (a model; its code is not imported).
* Not opened before my numbers were written, and not opened at all in the end: `pipeline/eval/s3deasy_score.py`, `s3deasy_freeze.py`, `voldial_score.py`, `voldial_stats.py`, `voldial_r2a.py` and their tests. Only git metadata of these files (commit times, `git diff --quiet`) was read, for part 6. There was no disagreement to explain, so none of them was ever opened.
* Nothing under `results/voldial/test/`, `results/s3deasy/test_inputs/` or of the cluster was read; scenes s996000 to s997999 were not touched. The committed freeze file was not changed.

## 1. Result in one table

| part | numbers or checks compared | disagreements | largest absolute difference |
|---|---|---|---|
| 1 point statistics of every configuration in every context | 12186 | 0 | 5.00e-09 |
| 2 the freeze (16 scores, T1, T2, T3, frozen arms, freeze file) | 53 | 0 | 4.64e-09 |
| 3 the verdict of 0.6, the guards, the folds, the read-outs | 1383 | 0 | 4.00e-15 |
| 4 interval ends reproduced at the registered seed | 5208 | 0 | 5.00e-09 |
| 5 the doc (3.2 to 3.6, 4) | 1373 | 0 | - |
| 6 order of events (git) | 20 | 0 | - |
| total | 20223 | 0 |  |

Part 1 covers `tables.csv` (every number of its 508 rows) and `report.md` (every table cell, header, selection and procedure line of its 16 contexts). Part 1 and the freeze: agreement means equal after rounding to the 10 significant digits that `tables.csv` and the freeze file print; the largest absolute difference 5.00e-09 is half a unit of the 10th digit of a number between 10 and 100 (largest relative difference 4.9e-10); 1572 of the 4572 point numbers differ by more than 1e-9 absolute, all within that rounding. Against the full-precision `summary.json` every compared number agrees to 1e-9. Part 4 also lists 14 ends that lie beyond 3 Monte-Carlo standard errors of my mean (section 4); they are not disagreements (the registered seed reproduces all 5208 ends).

**Findings.**

* No committed number disagrees with its re-derivation: 20223 numbers and checks compared, 0 disagreements (the point statistics to the print rounding, the leave-one-category-out results to 1e-9, every interval end at the registered seed).
* The freeze is reproduced: T1 = S_mid|w0.75 is the unique lowest of the 16 (the runner-up is 0.85 points higher), T2 = S_hid, T3 = S_mid, and the freeze file states them with the right formulas.
* The registered verdict WORSE is reproduced, but it rests on a lower interval end of +0.0125: over 100 other seeds 77 give a lower end at or below 0, and the exact bootstrap interval is about [-0.008, 10.92] (NULL). The score 11.46 against 7.67, the 10 of 21 fallback folds and 0 of 16 admissible candidates do not depend on it.
* The one reading of the registered text that changes the answer is the per-sensor reading of G2 (W8): read as the worse sensor's median it changes 121 of 608 fold choices and the label (NULL). The per-sensor reading (the text's '(same capture and sensor)') is the one that reproduces the committed picks. No inclusive-or-strict choice (0.3, +-2, 10, 15, 20 mL) matters on these data.
* The committed interval ends are what the registered seed prints; against 100 other seeds 14 of 5208 ends lie beyond 3 Monte-Carlo standard errors, which is what noise of this size produces.

## 2. The freeze (part 2; `freeze_check.json`, committed first)

`t1_choice_reproduced` = **True**, `frozen_arm_point_scores_reproduced` = **True**, `freeze_file_consistent` = True. T1 = **S_mid|w0.75** (lowest in-sample score 5.8295; runner-up S_hid|w0.25 6.6801, 0.8506 higher; tied within 0.3: ['S_mid|w0.75']), T2 = S_hid, T3 = S_mid. My own implementation of the rule of 0.7 with the guards off and the scorer's `insample_unguarded` name the same configuration.

| configuration | mine | tables.csv | frozen_s3d.json | abs diff to tables.csv |
|---|---|---|---|---|
| S_ext | 20.395556847 | 20.395556850 | 20.395556850 | 3.0e-09 |
| S_fuse | 22.044199958 | 22.044199960 | 22.044199960 | 2.2e-09 |
| S_mid | 10.421594556 | 10.421594560 | 10.421594560 | 3.6e-09 |
| S_hid | 7.213938866 | 7.213938866 | 7.213938866 | 4.6e-10 |
| S_ext\|w0.75 | 9.854826728 | 9.854826728 | 9.854826728 | 4.3e-10 |
| S_fuse\|w0.75 | 9.189479446 | 9.189479446 | 9.189479446 | 1.0e-10 |
| S_mid\|w0.75 | 5.829466374 | 5.829466374 | 5.829466374 | 1.9e-10 |
| S_hid\|w0.75 | 7.806994183 | 7.806994183 | 7.806994183 | 2.7e-11 |
| S_ext\|w0.5 | 12.397540141 | 12.397540140 | 12.397540140 | 1.0e-09 |
| S_fuse\|w0.5 | 10.964769254 | 10.964769250 | 10.964769250 | 4.3e-09 |
| S_mid\|w0.5 | 7.028898757 | 7.028898757 | 7.028898757 | 4.6e-10 |
| S_hid\|w0.5 | 6.827471615 | 6.827471615 | 6.827471615 | 4.1e-10 |
| S_ext\|w0.25 | 16.121435874 | 16.121435870 | 16.121435870 | 3.6e-09 |
| S_fuse\|w0.25 | 16.267048095 | 16.267048090 | 16.267048090 | 4.6e-09 |
| S_mid\|w0.25 | 8.430403562 | 8.430403562 | 8.430403562 | 4.2e-10 |
| S_hid\|w0.25 | 6.680101335 | 6.680101335 | 6.680101335 | 4.3e-10 |

| arm | name | score (mine) | signed ip / v3b (mine) | doc section 4 |
|---|---|---|---|---|
| T1 | S_mid\|w0.75 | 5.8295 | 1.1611 / 0.0910 | 5.8 [3.9, 11.1], 1.2 / 0.1 |
| T2 | S_hid | 7.2139 | 0.7283 / -4.3398 | 7.2 [5.9, 11.4], 0.7 / -4.3 |
| T3 | S_mid | 10.4216 | 6.2520 / 2.7200 | 10.4 [8.6, 14.3], 6.3 / 2.7 |

Tie rule (A3 item 2, A3.w), as I read it: configurations within 0.3 points of the lowest are tied (inclusive); a tie goes to an arm alone before a blend, then to the larger w (the weight on plane closing), then in the order S_ext, S_fuse, S_mid, S_hid. On the DEV scores no tie arises, so every reading of the rule gives T1 = S_mid|w0.75: 0.3 inclusive (A3.w) -> S_mid|w0.75; 0.3 exclusive -> S_mid|w0.75; no tolerance (strict minimum) -> S_mid|w0.75; 0.5 inclusive -> S_mid|w0.75; 0.8 inclusive -> S_mid|w0.75; blend before arm alone -> S_mid|w0.75; larger w read as larger weight on the S arm -> S_mid|w0.75; reverse arm order -> S_mid|w0.75. The freeze file's formulas (T1: exp(0.75 ln max(V_plane, 1) + 0.25 ln max(S_mid, 1)); T2: S_hid; T3: S_mid), its `fit_outputs_needed`, its category groups (A3 item 3), B = 10000, seed 20261206, tolerance 0.3, and the sha256 of the four input files it recorded all match; S_mid equals (S_fuse + f)/2 in the rows to 5.7e-14 mL; the opposite weight convention would give 8.430 instead of 5.829.

## 3. The registered verdict of 0.6 (part 3)

`verdict_0_6_reproduced` = **True**. The procedure of 0.7 (16 candidates, leave-one-category-out, guards G1 / G2 on, the shipped gate where no candidate is admissible): score 11.4627 against plane|stock 7.6672, paired difference 3.7955 [0.0125, 10.9269] (registered seed, my resampling), signed medians 5.34 (ip) / -1.97 (v3b); folds without an admissible candidate 10 of 21; admissible candidates on all 46 GT rows 0 of 16; condition 1 False, condition 2 False, condition 3 not evaluated (no arm is chosen on the GT rows); label **WORSE**. All of it equals `summary.json` (87 numbers and flags; 1296 further comparisons of in-sample picks, admissible sets, fold choices, pooled statistics and counts).

| procedure | label | score | difference to plane\|stock | folds without a candidate | picks |
|---|---|---|---|---|---|
| guards on (the rule), GT masks, all 46 | WORSE | 11.46 | 3.80 [0.01, 10.93] | 10 of 21 | {'S_hid\|w0.75': 7, 'S_hid\|w0.25': 3, 'stock\|stock': 10, 'S_mid\|w0.75': 1} |
| guards off (labelled read-out) | NULL | 5.83 | -1.84 [-3.20, 0.96] | 0 of 21 | {'S_mid\|w0.75': 21} |
| guards on, GT masks, all46/ge20 | NULL | 8.11 | 2.21 [-0.84, 8.73] | 2 of 18 | in-sample choice S_hid\|w0.75 |
| guards on, GT masks, without6/all | WORSE | 16.09 | 7.96 [2.06, 11.85] | 18 of 20 | in-sample choice None |
| guards on, GT masks, without6/ge20 | WORSE | 11.31 | 5.41 [1.77, 12.11] | 14 of 17 | in-sample choice None |
| chain's masks, guards on | NULL | 9.15 | 1.25 [-2.78, 3.62] | 0 of 21 | {'S_hid\|w0.75': 9, 'S_hid\|w0.5': 11, 'S_mid\|w0.75': 1} |
| chain's masks, guards off | NULL | 10.19 | 2.30 [-1.99, 4.88] | 0 of 21 | {'S_mid\|w0.75': 6, 'S_fuse\|w0.75': 14, 'S_mid\|w0.5': 1} |

**The label rests on a lower end of +0.0125.** WORSE is reproduced at the registered seed (lower end of the paired interval +0.0125), but the label is not stable over the Monte-Carlo draws: over 100 other seeds the lower end is -0.0084 +- 0.0258, 77 of 100 seeds give a lower end at or below 0 (NULL), and 2.62 % of 1000000 pooled replicates of the paired difference are below 0, more than the 2.5 % that would put the exact lower end above 0. The exact bootstrap interval of the paired difference is therefore about [-0.008, 10.92], which includes 0; the registered procedure (B = 10 000, seed 20261206) prints WORSE, and that is what the rule as written returns, but the word WORSE is a Monte-Carlo accident of a quantile 0.01 points above 0 (Monte-Carlo standard error of that end 0.026). The numbers that do not depend on it: the procedure's score 11.46 against 7.67, the 10 of 21 fallback folds, 0 of 16 admissible candidates, signed median +5.3 at ip (condition 2 fails whatever the interval).

Label at each of my seeds for every procedure and context: `label_stability.csv`.

## 4. The intervals (part 4)

**Own bootstrap.** Categories are resampled with replacement (all their items with them), numpy `default_rng(seed)`, B = 10 000, one draw matrix per set of categories, the same draws for both sensors, every configuration and every paired difference; interval = numpy's linear percentiles 2.5 and 97.5. **Registered seed:** following the text (`default_rng(20261206)`, categories in alphabetical order) my resampling reproduces **5208 of 5208** committed interval ends (5080 in `tables.csv`: every median, score and paired difference of every configuration of every context; 128 in `summary.json`: the intervals of the procedure), largest absolute difference 5.00e-09 against the 10-digit `tables.csv` and 4.3e-15 against the full-precision `summary.json`. The text fixes the generator and the seed but not the call or the category order (section 8, W10, W11): three call forms give the same stream, and the alphabetical order reproduces everything.

**Monte-Carlo error.** 100 further seeds (1 to 100) of B = 10 000 for every end: my mean end, its Monte-Carlo standard error (the sd over the seeds: median 0.044 points, largest 1.24) and z = (committed - my mean) / sd, and the count-based z for the many ends that are data values in all seeds (`intervals_mc_summary.csv`). 5194 of 5208 ends are within 3 Monte-Carlo standard errors, **14 are beyond 3** (listed below; 1 of them is among the 790 ends that the doc quotes in 3.2 and 3.3). 9 ends exceed 3 by the count-based z (largest 3.89); if z were normal about 14 of 5208 would, so the registered run is an ordinary draw of the procedure, and since the registered seed reproduces each of these ends exactly they are what the registered procedure prints; they differ from the B = infinity quantile by Monte-Carlo noise only. 1047 ends have the same value in all 100 seeds (a data value); at 1 of them the committed end is the neighbouring data value.

**How stable the printed numbers are.** Of the 790 interval ends that the doc quotes in 3.2 and 3.3, 225 print to the same first decimal at all 100 of my seeds, 332 at 90 % or more of them, 537 at half or more, 253 at fewer than half (mean share 0.68); the Monte-Carlo standard error of those ends is 0.044 points at the median and 0.83 at most. With another seed the first decimal of the other 458 of these ends would change at more than one seed in ten.

| context | config | stat | end | committed | my mean | MC se | z (sd) | z (count) |
|---|---|---|---|---|---|---|---|---|
| gt/B/all46/ge20 | f\|w0.5 | d_bl75 | lo | 1.1898 | 1.1196 | 0.0138 | 5.1 | 3.89 |
| gt/NP/all46/ge20 | f | d_bl75 | hi | 26.7681 | 26.4965 | 0.0007 | 370.1 | 3.73 |
| gt/NP/all46/ge20 | f\|w0.25 | d_bl75 | hi | 18.9437 | 18.8162 | 0.0658 | 1.9 | 3.48 |
| gt/B/all46/all | blend\|w0.25 | d_plane | hi | 10.0408 | 10.1680 | 0.0849 | -1.5 | -3.47 |
| gt/P/without6/all | S_hid\|w0.25 | ip | hi | 13.3316 | 13.4420 | 0.0000 | degenerate | -3.39 |
| gt/B/without6/all | S_hid\|w0.75 | d_bl75 | lo | -4.4761 | -4.7569 | 0.0644 | 4.4 | 3.32 |
| gt/NP/all46/ge20 | f | d_bl75 | lo | 15.7367 | 15.5507 | 0.0859 | 2.2 | 3.22 |
| gt/B/all46/ge20 | f\|w0.25 | d_bl75 | lo | 6.0369 | 5.8806 | 0.0539 | 2.9 | 3.19 |
| sam/B/without6/ge20 | f\|w0.75 | d_bl75 | lo | -2.0890 | -2.2899 | 0.0324 | 6.2 | 3.11 |
| gt/B/without6/all | S_hid\|w0.25 | d_bl75 | lo | -6.2321 | -6.6378 | 0.1125 | 3.6 | 2.67 |
| sam/B/all46/ge20 | loco_unguarded | d_plane | hi | 5.6918 | 5.5010 | 0.0612 | 3.1 | 2.60 |
| gt/B/without6/ge20 | O_plane | d_bl75 | hi | 3.3938 | 3.1342 | 0.0611 | 4.2 | 2.39 |
| sam/B/without6/ge20 | S_fuse\|w0.25 | d_bl75 | hi | 11.2550 | 10.7041 | 0.1774 | 3.1 | 2.29 |
| sam/B/without6/ge20 | S_raw | d_bl75 | hi | 26.6216 | 25.5375 | 0.3487 | 3.1 | 2.24 |

## 5. The doc (part 5)

`docs/S3D_EASY.md` (sha256 891a7e262fa4, last commit 7b2a49b7 2026-12-06T12:42:23-06:00; sections 3 to 6 are identical to those of b5a8668a: True): 292 numbers of the prose of 3.2, 3.3, 3.4, 3.5 and 4 checked token by token against my values (the interval ends at the registered seed), 984 table cells (the four result tables of 3.3 with their row sets, the convex, concave and per-category tables of 3.4, the table of 4), 23 claims about rows, labels, rankings and intervals, 35 structural tokens (section and condition numbers) present; real cells (3.6): 48 re-derivations from volumes and 49 table cells and the reading paragraph; **0 disagreements**. The claims include: the lowest of the 16 is S_mid|w0.75 and the next best are S_hid|w0.25, S_hid|w0.5, S_mid|w0.5; S_ext and S_fuse under-estimate at both sensors with intervals above 0; with the chain's masks no candidate and no procedure has an interval below 0; the best blend of each S arm and the in-sample choices are the rows listed; the rung NP in-sample choice is S_fuse|w0.75 with three admissible candidates. The statements that interpret the numbers (for example that the scale step, not the shape, limits S_ext) are not checked: they are not numbers.

Real cells (3.6): the signed errors of R0, C2 and C1 re-derived from the four all-frames rows of `results/corrfit_real/real_cells.csv` (C1 = log blend, 0.75 on plane closing, the forced carve = the gate's volume on these cells) and of the S arms and f from the 12-frame volumes of `real_cells.json`, the truth = the weighed volume (kiwi 90.5 mL, sweet potato 252 mL); mean and worst absolute error per row from the four signed errors; largest difference 5.0e-07 (the csv prints 6 decimals); order of the mean absolute error R0, S_mid, S_fuse, f, C1, S_ext, C2, S_raw.

## 6. Order of events (part 6)

| event | commit | commit time (CST, 2026-12-05) | doc states |
|---|---|---|---|
| A3 | 37025c9d | 10:19:33 | 10:19:33 |
| item_rows | 7060348b | 10:43:17 | 10:43:17 |
| scoring | 046f465a | 10:43:55 | 10:43:55 |
| freeze | 1ec66a28 | 10:44:07 | 10:44:07 |

Strictly increasing by commit time and by ancestry: True / True. After its commit, unchanged (no later commit, clean worktree, empty diff to the event commit): `results/s3deasy/item_rows.csv` (item_rows), `results/s3deasy/score/tables.csv` (scoring), `results/s3deasy/score/summary.json` (scoring), `results/s3deasy/score/report.md` (scoring), `results/s3deasy/frozen_s3d.json` (freeze), `pipeline/eval/s3deasy_score.py` (scoring), `pipeline/eval/s3deasy_freeze.py` (freeze). `s3deasy_score.py` was last committed at e4441fd9 (09:38:39), `voldial_r2a.py`, `voldial_stats.py` and `voldial_score.py` were not touched between that commit and the scoring. `frozen_s3d.json`: sha256 a24b48726d446bf9... equals the blob of 1ec66a28 and the value stated in the doc.

Session log (COORDINATION.md, outside git), the entries of 2026-12-05 CST: 10:19 A3 registered (37025c9d); 10:26 TEST batch (stock cells, views, one GPU job for the SAM 3D meshes) submitted; 10:26 DEV CPU fits submitted (s3e_fit, s3e_oext); 10:44 S3D arms frozen (1ec66a28). The DEV CPU fits were submitted at 10:26, after A3 (10:19), as A3.w says; the SAM 3D meshes of the TEST items (GPU job, submitted 10:26, started 10:31 according to section 5 of the doc) were generated before the DEV scoring (10:43:55) and the freeze (10:44:07), but no TEST fit (no volume) existed before the freeze (W13 below).

## 7. Which open readings change a number (the sensitivity of the registered text)

| reading | fold choices changed | pooled scores changed | in-sample picks changed | label of the registered verdict | committed point numbers contradicted |
|---|---|---|---|---|---|
| primary | 0 of 608 | 0 | 0 | WORSE | - |
| G1: 'within +-2 %' read as strictly inside (\|signed median\| < 2) | 0 of 608 | 0 | 0 | WORSE | - |
| G2: 'below 10 %' read as at most 10 % | 0 of 608 | 0 | 0 | WORSE | - |
| G2: 'above 15 %' read as at least 15 % | 0 of 608 | 0 | 0 | WORSE | - |
| rule: 'within 0.3 points' read as strictly inside (< 0.3) | 0 of 608 | 0 | 0 | WORSE | - |
| guards after the rule (rule first, guards on its winner, rule re-applied after a rejection; the reading A2 item 1 rejects) | 1 of 608 | 1 | 0 | WORSE | - |
| G2: a category's median read as the worse sensor's median | 121 of 608 | 8 | 8 | NULL | - |
| blend without the 1 mL floor | 0 of 608 | 0 | 0 | WORSE | 6 |
| baseline blend\|w0.75 taken from its stored arm rows | 0 of 608 | 0 | 0 | WORSE | 554 |

The label column is computed at the registered seed. The closest approach of any compared quantity to a boundary over all folds and contexts: G1_abs_signed_to_2 0.0026, G2_stock_cat_median_to_10 0.0286, G2_candidate_cat_median_to_15 0.0043, band_gap_to_0_3 0.0006, so no inclusive-or-strict choice matters.

## 8. Ambiguities of the registered text

| id | where | what is open | readings | which reproduces the committed numbers | effect |
|---|---|---|---|---|---|
| W1 | S3D_EASY 0.4 and A3 item 2: 'log-blend ... w in {0.25, 0.5, 0.75} (convention of docs/VOL_DIAL.md A5 item 3)' | A5 of VOL_DIAL.md has no numbered item 3 (the convention is in the reading item 3 of A4); neither 0.4 nor A3 item 2 says which of the two volumes w weights, so 'the larger w' of the tie rule is open in A3 taken alone | w on plane closing \| w on the S arm | w on plane closing (0.9.10 and A3.w 2 say so; the committed 5.829 for S_mid\|w0.75 is reproduced only so, the other reading gives 8.430) | none on any committed number; the freeze file states the formula in full |
| W2 | 0.9.10: F(v) = max(v, 1 mL) | whether the floor applies (it is stated), and it matters: 7 volumes of the rows are below 1 mL, 5 of them S-arm volumes (by arm: O_plane: 2, S_ext: 1, S_fuse: 4; scenes s998003, s998036; 0.57 to 0.96 mL; O_plane is an oracle) | floor of 1 mL \| no floor | the floor | without the floor 6 committed point numbers (p90 of blends under the chain's masks) differ by up to 1.05; no median, score or pick changes; in the freeze context one volume is below 1 mL and no score changes |
| W3 | 0.9.10 and 0.9.11: the baseline blend\|wW | item_rows.csv holds a stored arm row blend\|w0.75 (volumes rounded to 10 digits from unrounded inputs) while blend\|w0.5 and blend\|w0.25 exist only as a formula; the stored row differs from the formula applied to the rows' own v_plane and v_carve by up to 8.4e-8 mL | recompute every baseline blend from v_plane and v_carve \| take the stored arm row where it exists | recompute from the components (0.9.11: 'recomputed from the rows') | the stored-row reading contradicts 554 committed point numbers by up to 6.3e-08 |
| W4 | 'agree to 1e-9' (task) and the print precision of the committed tables | tables.csv and item_rows.csv carry 10 significant digits, so 1e-9 absolute cannot be met by numbers of 10 or more; a difference is a disagreement only beyond half a unit of the last printed digit | absolute 1e-9 \| rounding to the printed digits | rounding to the printed digits: largest absolute difference 5.00e-09 (a number in 10 to 100), largest relative 4.9e-10; against the full-precision summary.json every compared number agrees to 1e-9 | 1572 of the 4572 point numbers differ by more than 1e-9 absolute, all within the print rounding |
| W5 | A3 item 2 'within 0.3 points'; VOL_DIAL 0.7 'within 0.3 points of the best in-sample score' | inclusive or strict (A3.w says inclusive) | <= 0.3 \| < 0.3 | inclusive (A3.w); either reading gives the same result | none: the runner-up of the freeze is 0.8506 above the lowest; over all folds and contexts the closest approach to the band edge is 0.00057, and 0 fold choices change |
| W6 | VOL_DIAL 0.7 G1 'within +-2 %' and 0.6 condition 2 | inclusive or strict | \|signed median\| <= 2 \| < 2 | inclusive; either reading gives the same result | none: closest approach of a signed median to 2 is 0.0026 over all folds and contexts (the pooled v3b signed median of the verdict, -1.9700, is 0.030 inside); 0 fold choices change |
| W7 | VOL_DIAL 0.7 G2 'below 10 %' and 'above 15 %' | strict or not | < 10 and > 15 \| <= 10 and >= 15 | strict; either reading gives the same result | none: closest category median to 10 is 0.029 away, to 15 0.0043 away; 0 fold choices change |
| W8 | VOL_DIAL 0.7 G2 'no category whose median APE was below 10 % at stock (same capture and sensor) may end above 15 %' | whether the category median is taken per sensor (the parenthesis) or as the worse sensor's median (the convention of the score) | per sensor \| the worse sensor's median | per sensor: reproduces every fold choice of summary.json | DECISIVE: the other reading changes 121 of 608 fold choices and 8 of 32 pooled procedure scores, and turns the registered label WORSE into NULL (lower end of the paired interval -3.20) |
| W9 | VOL_DIAL A2 item 1 (confirmed by A3 item 2): the order of the guards and the rule | stated explicitly (guards first); the other reading is mentioned there as differing in about 2 % of folds on random tables | guards define the admissible set, then the band \| the rule first, guards on its winner, re-applied after a rejection | guards first | the other reading changes 1 of 608 fold choices here (apple, rung NP without the six flagged scenes) and no label |
| W10 | VOL_DIAL 0.4: 'numpy default_rng(20261206) ... categories resampled with replacement ... the draws are generated once per set of categories' | the call (one array of shape (B, K), B calls of K draws, choice) and the order in which the categories are numbered are not stated | one call integers(0, K, (B, K)), categories alphabetical: 0 of 5208 ends not reproduced; B calls integers(0, K, K): 0 of 5208 ends not reproduced; choice(K, (B, K)): 0 of 5208 ends not reproduced; categories in order of first appearance (by scene id): 0 of 5208 ends not reproduced; categories reversed: 2575 of 5208 ends not reproduced | the three call forms give the identical stream; alphabetical order = order of first appearance (the scenes were numbered in alphabetical category order) and reproduces every committed end | none for the committed numbers; a reversed numbering would change 2575 ends |
| W11 | '95 % percentile bootstrap' | the interpolation of the percentile is not named | linear: 5208 of 5208; lower: 4514 of 5208; hazen: 4514 of 5208; weibull: 4514 of 5208 | numpy's default (linear): all ends; every other method of numpy reproduces 4514 of the 5208 (the ends that sit on a single data value) | none for the committed numbers |
| W12 | 0.6 and 0.10.4 (d): the label when the interval excludes 0 on the improving side but a side condition fails | 0.6 names CANDIDATE, NULL and WORSE only; the scorer prints 'IMPROVES, NOT A CANDIDATE' (0.10.4 d); condition 3 'not evaluated' is stored as False in summary.json | - | - | not exercised: the registered label is WORSE, and in no context of the DEV scoring is the upper end below 0 with a failed side condition |
| W13 | A3 (planner): 'committed before any S-arm volume of a TEST item is computed' | the SAM 3D meshes of the TEST items (GPU job s3e_trun, submitted 10:26, started 10:31 CST on 2026-12-05) were generated before the DEV scoring (10:43:55) and the freeze (10:44:07); a mesh is not a volume, the three frozen arms all need the meshes, and A3.w 3 planned the job | volume = a volume of an arm (no TEST volume existed before the freeze) \| volume includes the mesh output of the runner | the first reading is what the log and git support (no TEST fit was run before the freeze) | none on any number; stated so that a reader sees the order |

## 9. Tests and mutants

Tests: 26 passed in 64.44s (0:01:04) (`pipeline/tests/test_s3deasy_dev_indep.py`: synthetic frames for every definition, the committed files for the integration tests). 
Mutation check (`mutation_check.json`): **54 of 54 deliberate defects caught** (42 of 42 defects in copies of the tool, each caught by a failing test of the test file; 12 of 12 defects planted in copies of the data: a wrong number in a copy of `tables.csv`, a wrong interval end, a wrong volume or swapped sensor labels or a changed category in a copy of the item rows, a changed number or table cell in a copy of the doc, a changed fold choice or label in a copy of `summary.json`, a changed T1 name or blend weight in a copy of the freeze file). The defects include a changed tie rule (smaller w first, reverse arm order, a blend before an arm alone, tolerance 0.2, exclusive tolerance), a swapped sensor (three variants), a wrong blend weight (three variants) and a leak of the held-out category into its own fold. No survivor. One further defect (dropping 'fewest changed constants' from the rule of 0.7) is equivalent: the plan order of 0.9.10 already lists the arms alone before the blends; it picks the same configuration on 20000 random cases (`mutation_check.json`, `equivalent_mutants`).

## 10. Files

`freeze_check.json`, `verdict.json`, `mutation_check.json`, `indep_report.md` (this file); csv: `points_vs_tables.csv` (7620 comparisons), `selection_vs_summary.csv` (1296), `verdict_vs_summary.csv` (87), `replay_registered_seed.csv` (5208 ends), `intervals_mc_summary.csv` (5208 ends over the seeds) and `intervals_mc_doc_ends.csv` (the ends the doc quotes), `label_stability.csv`, `readings_sensitivity.csv`, `percentile_methods.csv`, `doc_numbers.csv`, `doc_claims.csv`, `report_md_numbers.csv`, `report_md_claims.csv`, `real_cells_check.json`, `git_facts.json`, `boundary_margins.json`.
