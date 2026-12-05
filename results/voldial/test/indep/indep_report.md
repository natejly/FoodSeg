# Independent check of the one TEST scoring of the frozen arms (A7 of docs/VOL_DIAL.md)

Checker: independent re-derivation from the collected TEST item rows, without the project's scorer. Tool `pipeline/tools/voldial_test_indep.py` (standard library, numpy and pandas only; it imports none of `eval.voldial_test`, `eval.voldial_stats`, `eval.voldial_r2a`, `eval.voldial_r2b`, `eval.voldial_score`, `tools.voldial_test_run`), test `pipeline/tests/test_voldial_test_indep.py`, outputs in `results/voldial/test/indep/` (every number below is read from a file there; the files and the commands are listed at the end). Worktree HEAD when the tool ran: `050b0e4b` (2026-12-05T10:06:30-06:00). Nothing of the result, of docs/VOL_DIAL.md, of the scorer or of the committed files was changed; this check only reports.

The scorer's code was not read before my own computation of the point estimates, the bootstrap and the exact bootstrap distribution was written and validated against brute force; I read the project's bootstrap module (`voldial_stats.py`, class `Boot`) afterwards, only to replay the registered seed (section 3.4).

## 0. Summary

* **Disagreements: 0.** (the list is empty; section 7)
* Order of events: clean (section 1).
* Point estimates: 208 (arm, sensor, context) rows x 9 statistics from three sources (my values from the rows, my values from the export, the committed arms.csv): largest absolute difference 2.13e-14, mismatches above 1e-9: 0; comparisons.csv point values: 48 rows, mismatches 0.
* Intervals: my engine at the registered seed and B reproduces all 2368 committed interval ends (arms.csv and comparisons.csv) to 1.2e-13; with 20 other seeds and with the exact bootstrap distribution no committed end is out of line (largest deviation 2.94 Monte-Carlo standard errors over 2368 ends).
* **Seed sensitivity of statement (b):** the primary comparison C1 - R0 sits on the edge of the registered rule in two of the four contexts. GT masks, all items: exact bootstrap P(difference >= 0) = 0.02513 (the rule's threshold is 0.025), a B = 10 000 run with a random seed excludes 0 with probability 0.46 to 0.48; chain's masks, all items: 0.02501, probability 0.49 to 0.51. The committed verdicts (GT: does not hold, upper end +0.066; chain's masks: holds, upper end -0.146) are therefore each one of two nearly equally likely outcomes; the exact (B = infinity) upper ends are +0.0031 and +0.0222, both above 0. For 20 mL and above the upper ends are far from 0 (exact P = 0.037 and 0.042).
* Statements: (a) agrees in all four rows; (b) and (c) follow the registered rule applied to the committed intervals in all eight rows; the (c) rows are no statement in all 20 of my seeds and in the exact distribution.
* Section 5 of docs/VOL_DIAL.md (commit `6689efcd`): 3442 table cells and 263 post hoc cells compared with my numbers, 0 mismatches; 22 of 22 checkable prose claims agree. The sentences I flag are about strength and wording, not numbers (section 5).
* Row sanity: all checks pass (section 6).

## 1. Order of events (from git, the log and file times)

| time (CST, 2026-12-05) | event | evidence |
|---|---|---|
| 07:33:49 | freeze commit `9885bb87`: A7 and `results/voldial/frozen.json` | git |
| 07:34 | log: A7 committed 9885bb87, before any TEST list, scan, cell or row was opened | COORDINATION.md |
| 07:37 (header typed 07:42, corrected by the next entry) | log: GPU job (SAM 3 mask dump) for the TEST scenes submitted, after the freeze commit | COORDINATION.md |
| 07:43:12 | scorer module first committed `c2235a71` (reads the arms from frozen.json) | git |
| 07:50:02 | commit `67a4433b`: the TEST cells files (cells_tst_gt.tsv 504 cells, cells_tst_sam.tsv 168 cells) | git |
| 07:57:41 | log: TEST batches tst_gt and tst_sam submitted (the log entry is headed 07:57; STATUS_test.md gives 07:57:41); first cell output written 07:57:50 (file time) | COORDINATION.md, STATUS_test.md, file times |
| 08:05:46 and 08:07:06 | done markers: `DONE cells=168 ok=168 error=0 missing=0` (tst_sam), `DONE cells=504 ok=504 error=0 missing=0` (tst_gt) | file times |
| 08:07:24 | commit `6886ad12`: the scorer refuses a row whose category is not its scene's category (after the cells had run, before any row was collected) | git |
| 08:52:15 and 08:52:20 | the item rows collected (tst_gt_items.csv, tst_sam_items.csv) | file times |
| 08:53:09 to 08:53:12 | the one scoring (commit message of `77e7ce37`; tst_score_stdout.txt 08:53:12) | git, file time |
| 08:57:01 | scoring commit `77e7ce37` | git |

Order checks: 9885bb87 is an ancestor of 67a4433b: yes; 9885bb87 is an ancestor of 77e7ce37: yes; 67a4433b is an ancestor of 77e7ce37: yes; 9885bb87 is an ancestor of c2235a71: yes; c2235a71 is an ancestor of 77e7ce37: yes.

**Commits that touched the scorer module and the frozen file since the freeze** (`git log 9885bb87^..HEAD`):

| commit | time | file | what changed |
|---|---|---|---|
| 9885bb87 | 07:33:49 | results/voldial/frozen.json | added: the machine-readable freeze; unchanged since (git diff against it is empty, 0 bytes; sha256 216ba49195b1... = meta.json) |
| c2235a71 | 07:43:12 | pipeline/eval/voldial_test.py | added: the TEST scorer (arms, populations, endpoints, comparisons, statements read from frozen.json) |
| 6886ad12 | 08:07:24 | pipeline/eval/voldial_test.py | added `load_split_table` and `check_scene_categories` and the call in `score_items` (refuses a row whose category is not its scene's category, adds `category_check` to the counts); numstat 29 added, 1 deleted: the one deleted line is the signature of `score_items`; no arm, population, statistic, bootstrap or statement code touched (I read this diff) |
| c2235a71 | 07:43:12 | pipeline/tools/voldial_test_run.py | added: the command line (score, identity) |
| 6886ad12 | 08:07:24 | pipeline/tools/voldial_test_run.py | passes the split table to `score_items`; adds the `category-check` command; numstat 75 added, 2 deleted |
| 2ed70548 | 08:34:26 | pipeline/tools/voldial_test_run.py | adds the `arm-volumes` export command (written after the scoring, a per-item table of the arm volumes); numstat 96 added, 0 deleted; the scoring path is not touched |

No commit since the freeze touched any of: `voldial_stats.py`, `voldial_r2a.py`, `voldial_r2b.py`, `voldial_score.py`, `voldial_common.py`, `voldial_collect.py`, `voldial_hull.py`, `voldial_run.py`, `voldial_scans_table.py`, `easy_split_v2.tsv`, `easy_objects.tsv`, nor `pipeline/foodscan` / the run-path files between the deployed commit `387daffa` (05:33:20, an ancestor of the freeze) and the scoring commit (none changed). The scorer module at the scoring commit has sha256 `fa8e9e4104f1...`, the working-tree file has `fa8e9e4104f1...`; the rows files on disk have the sha256 recorded in meta.json (gt True, sam True).

**After the scoring commit `77e7ce37`:** commits that touched a voldial path (docs, tools, results/voldial/test): `d62695ad` 09:16:23; `01b271e6` 09:18:24; `6689efcd` 09:46:10. Scoring outputs changed after 77e7ce37 (arms.csv, comparisons.csv, statements.json, contexts.json, per_item.csv, meta.json, report.md, test_arm_volumes.csv, dev_added_arm_volumes.csv, schema): none. Scorer, run tool, frozen.json, easy_split_v2.tsv, easy_objects.tsv, pipeline/eval voldial files changed after 77e7ce37: none. Working tree dirty in these paths: no. The voldial files that did change after the scoring commit are the write-up (docs/VOL_DIAL.md), its generator and number checks and new result files (export_check.json, gates_before_scoring.json, numcheck_section5.json, posthoc_*.csv): `docs/VOL_DIAL.md`, `pipeline/tests/test_voldial_test_numcheck.py`, `pipeline/tools/voldial_test_export_check.py`, `pipeline/tools/voldial_test_gates.py`, `pipeline/tools/voldial_test_numcheck.py`, `pipeline/tools/voldial_test_posthoc.py`, `pipeline/tools/voldial_test_section5.py`, `results/voldial/test/export_check.json`, `results/voldial/test/gates_before_scoring.json`, `results/voldial/test/numcheck_section5.json`, `results/voldial/test/posthoc_c1_largest_errors.csv`, `results/voldial/test/posthoc_category_medians.csv`.

**Verdict: clean.** Nothing after `77e7ce37` alters a number. One caveat that git and the log cannot settle: commit `6886ad12` (08:07:24) changed the scorer after the TEST cells had finished (done markers 08:05:46 and 08:07:06) and before the rows were collected (08:52); it adds a check and no computation, and the log says no TEST row was read by the stage that made it (COORDINATION.md 07:57 and 08:49 entries, STATUS_test.md); I cannot verify from git that nobody looked at a row between 08:07 and 08:52.

## 2. Point estimates (part B)

From the collected rows with my own code (arm volumes from `v_stock`, `v_carve`, `v_plane` and the two F7 columns; log blend with the 1 mL floor; populations by the rules of A7). Rung B, capture T0, both mask sources, both populations. Columns: n items; median APE per sensor; signed median per sensor; score = larger median; last column: largest absolute difference over all nine statistics (n, scenes, categories, median, signed median, p90, mean, score, G2 violations) between my rows values, my export values and the committed `arms.csv`.

| masks | population | arm | n | median APE ip | median APE v3b | signed median ip | signed median v3b | score | max abs diff, 3 sources |
|---|---|---|---|---|---|---|---|---|---|
| gt | all | C1 | 28 | 10.247 | 7.492 | +10.247 | +6.110 | 10.247 | 1.8e-14 |
| gt | all | C2 | 28 | 10.013 | 9.768 | +8.228 | +3.495 | 10.013 | 6.7e-15 |
| gt | all | C3 | 28 | 12.029 | 9.588 | +12.029 | +5.579 | 12.029 | 1.1e-14 |
| gt | all | C4 | 28 | 11.123 | 7.498 | +11.123 | +5.995 | 11.123 | 1.4e-14 |
| gt | all | C5 | 28 | 10.902 | 9.422 | +10.902 | +7.070 | 10.902 | 7.1e-15 |
| gt | all | R0 | 28 | 17.076 | 9.956 | +17.076 | +8.347 | 17.076 | 1.1e-14 |
| gt | all | R1 | 28 | 17.076 | 9.956 | +17.076 | +8.347 | 17.076 | 1.1e-14 |
| gt | ge20 | C1 | 24 | 7.547 | 7.004 | +4.665 | +3.671 | 7.547 | 7.1e-15 |
| gt | ge20 | C2 | 24 | 9.349 | 9.006 | +0.862 | +0.503 | 9.349 | 3.6e-15 |
| gt | ge20 | C3 | 24 | 8.647 | 9.588 | +8.647 | +4.248 | 9.588 | 1.1e-14 |
| gt | ge20 | C4 | 24 | 7.282 | 6.910 | +4.795 | +3.605 | 7.282 | 1.6e-14 |
| gt | ge20 | C5 | 24 | 7.082 | 8.334 | +4.339 | +3.551 | 8.334 | 1.4e-14 |
| gt | ge20 | R0 | 24 | 16.643 | 9.956 | +16.643 | +8.347 | 16.643 | 7.1e-15 |
| gt | ge20 | R1 | 24 | 16.643 | 9.956 | +16.643 | +8.347 | 16.643 | 7.1e-15 |
| sam | all | C1 | 28 | 8.578 | 9.254 | +3.771 | +3.131 | 9.254 | 1.4e-14 |
| sam | all | C2 | 28 | 10.850 | 9.655 | +0.079 | +1.613 | 10.850 | 1.8e-15 |
| sam | all | C3 | 28 | 9.656 | 9.374 | +7.600 | +5.002 | 9.656 | 1.4e-14 |
| sam | all | C4 | 28 | 9.121 | 9.164 | +3.808 | +3.419 | 9.164 | 6.2e-15 |
| sam | all | C5 | 28 | 9.490 | 8.428 | +1.538 | +1.287 | 9.490 | 6.7e-15 |
| sam | all | R0 | 28 | 15.965 | 12.938 | +15.629 | +5.532 | 15.965 | 8.9e-15 |
| sam | all | R1 | 28 | 15.965 | 12.938 | +15.629 | +5.532 | 15.965 | 8.9e-15 |
| sam | ge20 | C1 | 24 | 7.865 | 8.043 | +0.939 | -1.957 | 8.043 | 1.4e-14 |
| sam | ge20 | C2 | 24 | 10.463 | 9.250 | -2.801 | -3.772 | 10.463 | 6.7e-15 |
| sam | ge20 | C3 | 24 | 6.788 | 9.374 | +4.824 | +0.716 | 9.374 | 1.4e-14 |
| sam | ge20 | C4 | 24 | 7.627 | 7.998 | +1.206 | -1.810 | 7.998 | 1.1e-14 |
| sam | ge20 | C5 | 24 | 7.667 | 6.877 | +0.441 | -3.657 | 7.667 | 3.6e-15 |
| sam | ge20 | R0 | 24 | 15.629 | 12.938 | +12.970 | +5.532 | 15.629 | 8.9e-15 |
| sam | ge20 | R1 | 24 | 15.629 | 12.938 | +12.970 | +5.532 | 15.629 | 8.9e-15 |

**Three-source summary** (largest absolute difference per statistic, over all 208 rows of arms.csv: 24 contexts x arms x 2 sensors):

| statistic | rows vs export | rows vs committed arms.csv | export vs committed arms.csv |
|---|---|---|---|
| n | 0.00e+00 | 0.00e+00 | 0.00e+00 |
| n_scenes | 0.00e+00 | 0.00e+00 | 0.00e+00 |
| n_categories | 0.00e+00 | 0.00e+00 | 0.00e+00 |
| median_ape | 1.42e-14 | 3.55e-15 | 1.60e-14 |
| signed_median | 1.95e-14 | 1.78e-15 | 1.95e-14 |
| p90_ape | 2.13e-14 | 7.11e-15 | 2.13e-14 |
| mean_ape | 8.88e-15 | 3.55e-15 | 8.88e-15 |
| score | 1.42e-14 | 3.55e-15 | 1.60e-14 |
| g2_violations | 0.00e+00 | 0.00e+00 | 0.00e+00 |

Unmatched keys 0; G1 mismatches 0; mismatches above 1e-9: 0. Overall largest absolute difference 2.13e-14.

**Read-outs** (T2 and T6 at rung B and the rungs P and NP; arms R0, plane closing = `C2` at T0 and `RO_plane` at T2 / T6, BL|w0.75 = `C1` at T0 and `RO_BL075` at T2 / T6; GT masks and the chain's masks; every row also agrees with the committed table to the figure in the last column):

| masks | rung | capture | population | arm | n | median ip | median v3b | signed ip | signed v3b | score | max abs diff |
|---|---|---|---|---|---|---|---|---|---|---|---|
| gt | B | T0 | all | R0 | 28 | 17.08 | 9.96 | +17.08 | +8.35 | 17.08 | 1.1e-14 |
| gt | B | T0 | all | plane | 28 | 10.01 | 9.77 | +8.23 | +3.49 | 10.01 | 6.7e-15 |
| gt | B | T0 | all | BL|w0.75 | 28 | 10.25 | 7.49 | +10.25 | +6.11 | 10.25 | 1.8e-14 |
| gt | B | T0 | ge20 | R0 | 24 | 16.64 | 9.96 | +16.64 | +8.35 | 16.64 | 7.1e-15 |
| gt | B | T0 | ge20 | plane | 24 | 9.35 | 9.01 | +0.86 | +0.50 | 9.35 | 3.6e-15 |
| gt | B | T0 | ge20 | BL|w0.75 | 24 | 7.55 | 7.00 | +4.66 | +3.67 | 7.55 | 7.1e-15 |
| gt | B | T2 | all | R0 | 28 | 5.92 | 9.67 | -2.04 | -7.10 | 9.67 | 1.3e-14 |
| gt | B | T2 | all | plane | 28 | 10.06 | 7.86 | -0.07 | -2.55 | 10.06 | 6.4e-15 |
| gt | B | T2 | all | BL|w0.75 | 28 | 9.18 | 9.79 | +0.02 | -4.96 | 9.79 | 1.6e-14 |
| gt | B | T2 | ge20 | R0 | 24 | 6.07 | 8.23 | -2.65 | -5.99 | 8.23 | 3.6e-15 |
| gt | B | T2 | ge20 | plane | 24 | 8.84 | 6.95 | -4.00 | -3.41 | 8.84 | 1.1e-14 |
| gt | B | T2 | ge20 | BL|w0.75 | 24 | 7.88 | 9.79 | -3.72 | -5.23 | 9.79 | 1.6e-14 |
| gt | B | T6 | all | R0 | 28 | 6.13 | 18.47 | +2.03 | +1.13 | 18.47 | 7.1e-15 |
| gt | B | T6 | all | plane | 28 | 12.88 | 12.85 | -10.03 | -4.97 | 12.88 | 1.2e-14 |
| gt | B | T6 | all | BL|w0.75 | 28 | 12.33 | 10.91 | -7.56 | -5.67 | 12.33 | 1.1e-14 |
| gt | B | T6 | ge20 | R0 | 24 | 6.13 | 17.26 | +2.03 | +1.82 | 17.26 | 2.1e-14 |
| gt | B | T6 | ge20 | plane | 24 | 13.81 | 13.93 | -12.29 | -7.40 | 13.93 | 3.6e-15 |
| gt | B | T6 | ge20 | BL|w0.75 | 24 | 12.33 | 12.78 | -10.31 | -5.67 | 12.78 | 8.9e-15 |
| gt | P | T0 | all | R0 | 28 | 16.11 | 9.00 | +16.11 | +2.17 | 16.11 | 0.0e+00 |
| gt | P | T0 | all | plane | 28 | 10.17 | 10.54 | +5.32 | -1.27 | 10.54 | 6.7e-15 |
| gt | P | T0 | all | BL|w0.75 | 28 | 8.96 | 9.36 | +8.37 | +1.88 | 9.36 | 1.4e-14 |
| gt | P | T0 | ge20 | R0 | 24 | 15.24 | 8.90 | +15.24 | +2.17 | 15.24 | 3.6e-15 |
| gt | P | T0 | ge20 | plane | 24 | 9.41 | 9.05 | -0.84 | -2.61 | 9.41 | 7.1e-15 |
| gt | P | T0 | ge20 | BL|w0.75 | 24 | 8.33 | 8.57 | +3.22 | +0.07 | 8.57 | 6.7e-15 |
| gt | P | T2 | all | R0 | 28 | 5.45 | 13.94 | -2.58 | -11.48 | 13.94 | 3.6e-15 |
| gt | P | T2 | all | plane | 28 | 8.72 | 8.39 | -1.01 | -4.63 | 8.72 | 5.3e-15 |
| gt | P | T2 | all | BL|w0.75 | 28 | 7.49 | 9.66 | -1.02 | -8.39 | 9.66 | 1.4e-14 |
| gt | P | T2 | ge20 | R0 | 24 | 5.37 | 13.28 | -3.27 | -8.77 | 13.28 | 1.8e-15 |
| gt | P | T2 | ge20 | plane | 24 | 8.39 | 8.32 | -4.41 | -6.90 | 8.39 | 7.1e-15 |
| gt | P | T2 | ge20 | BL|w0.75 | 24 | 7.20 | 9.92 | -3.45 | -9.45 | 9.92 | 2.0e-14 |
| gt | P | T6 | all | R0 | 28 | 5.83 | 15.59 | -3.64 | -13.24 | 15.59 | 6.7e-15 |
| gt | P | T6 | all | plane | 28 | 13.69 | 9.75 | -11.51 | -5.03 | 13.69 | 1.2e-14 |
| gt | P | T6 | all | BL|w0.75 | 28 | 11.17 | 12.06 | -10.05 | -9.80 | 12.06 | 7.1e-15 |
| gt | P | T6 | ge20 | R0 | 24 | 5.47 | 14.50 | -3.64 | -12.43 | 14.50 | 6.7e-15 |
| gt | P | T6 | ge20 | plane | 24 | 13.69 | 10.30 | -13.69 | -9.04 | 13.69 | 1.1e-14 |
| gt | P | T6 | ge20 | BL|w0.75 | 24 | 11.17 | 12.06 | -10.90 | -9.80 | 12.06 | 7.1e-15 |
| gt | NP | T0 | all | R0 | 28 | 12.21 | 12.21 | +12.21 | +12.21 | 12.21 | 7.1e-15 |
| gt | NP | T0 | all | plane | 28 | 11.17 | 11.17 | +2.45 | +2.45 | 11.17 | 1.4e-14 |
| gt | NP | T0 | all | BL|w0.75 | 28 | 10.19 | 10.19 | +4.76 | +4.76 | 10.19 | 1.8e-15 |
| gt | NP | T0 | ge20 | R0 | 24 | 10.56 | 10.56 | +10.56 | +10.56 | 10.56 | 0.0e+00 |
| gt | NP | T0 | ge20 | plane | 24 | 9.30 | 9.30 | -2.47 | -2.47 | 9.30 | 6.7e-15 |
| gt | NP | T0 | ge20 | BL|w0.75 | 24 | 8.46 | 8.46 | +0.08 | +0.08 | 8.46 | 1.4e-14 |
| gt | NP | T2 | all | R0 | 28 | 6.08 | 6.08 | -5.57 | -5.57 | 6.08 | 8.9e-16 |
| gt | NP | T2 | all | plane | 28 | 10.08 | 10.08 | -1.60 | -1.60 | 10.08 | 3.6e-15 |
| gt | NP | T2 | all | BL|w0.75 | 28 | 7.93 | 7.93 | -2.75 | -2.75 | 7.93 | 1.8e-15 |
| gt | NP | T2 | ge20 | R0 | 24 | 5.57 | 5.57 | -5.40 | -5.40 | 5.57 | 7.1e-15 |
| gt | NP | T2 | ge20 | plane | 24 | 8.89 | 8.89 | -5.49 | -5.49 | 8.89 | 6.2e-15 |
| gt | NP | T2 | ge20 | BL|w0.75 | 24 | 7.02 | 7.02 | -5.06 | -5.06 | 7.02 | 7.1e-15 |
| gt | NP | T6 | all | R0 | 28 | 6.24 | 6.24 | -6.15 | -6.15 | 6.24 | 8.9e-16 |
| gt | NP | T6 | all | plane | 28 | 12.42 | 12.42 | -10.23 | -10.23 | 12.42 | 8.9e-15 |
| gt | NP | T6 | all | BL|w0.75 | 28 | 10.22 | 10.22 | -8.61 | -8.61 | 10.22 | 7.1e-15 |
| gt | NP | T6 | ge20 | R0 | 24 | 5.97 | 5.97 | -5.97 | -5.97 | 5.97 | 1.2e-14 |
| gt | NP | T6 | ge20 | plane | 24 | 11.81 | 11.81 | -11.81 | -11.81 | 11.81 | 1.8e-15 |
| gt | NP | T6 | ge20 | BL|w0.75 | 24 | 10.22 | 10.22 | -10.22 | -10.22 | 10.22 | 1.8e-15 |
| sam | B | T0 | all | R0 | 28 | 15.97 | 12.94 | +15.63 | +5.53 | 15.97 | 8.9e-15 |
| sam | B | T0 | all | plane | 28 | 10.85 | 9.66 | +0.08 | +1.61 | 10.85 | 1.8e-15 |
| sam | B | T0 | all | BL|w0.75 | 28 | 8.58 | 9.25 | +3.77 | +3.13 | 9.25 | 1.4e-14 |
| sam | B | T0 | ge20 | R0 | 24 | 15.63 | 12.94 | +12.97 | +5.53 | 15.63 | 8.9e-15 |
| sam | B | T0 | ge20 | plane | 24 | 10.46 | 9.25 | -2.80 | -3.77 | 10.46 | 6.7e-15 |
| sam | B | T0 | ge20 | BL|w0.75 | 24 | 7.87 | 8.04 | +0.94 | -1.96 | 8.04 | 1.4e-14 |
| sam | B | T2 | all | R0 | 28 | 6.14 | 11.95 | -4.90 | -10.64 | 11.95 | 7.1e-15 |
| sam | B | T2 | all | plane | 28 | 10.36 | 9.34 | -3.95 | -2.60 | 10.36 | 1.2e-14 |
| sam | B | T2 | all | BL|w0.75 | 28 | 9.43 | 9.29 | -3.89 | -7.13 | 9.43 | 1.3e-14 |
| sam | B | T2 | ge20 | R0 | 24 | 6.04 | 10.46 | -5.51 | -9.12 | 10.46 | 1.8e-15 |
| sam | B | T2 | ge20 | plane | 24 | 9.99 | 9.34 | -6.14 | -5.58 | 9.99 | 7.1e-15 |
| sam | B | T2 | ge20 | BL|w0.75 | 24 | 9.05 | 9.29 | -5.85 | -8.90 | 9.29 | 7.1e-15 |
| sam | B | T6 | all | R0 | 28 | 5.97 | 21.68 | -0.61 | -7.42 | 21.68 | 3.6e-15 |
| sam | B | T6 | all | plane | 28 | 12.03 | 10.66 | -9.48 | -2.60 | 12.03 | 7.1e-15 |
| sam | B | T6 | all | BL|w0.75 | 28 | 13.57 | 12.91 | -7.98 | -5.30 | 13.57 | 1.3e-14 |
| sam | B | T6 | ge20 | R0 | 24 | 5.22 | 19.78 | -1.25 | -7.42 | 19.78 | 6.7e-15 |
| sam | B | T6 | ge20 | plane | 24 | 12.03 | 11.20 | -10.68 | -6.25 | 12.03 | 7.1e-15 |
| sam | B | T6 | ge20 | BL|w0.75 | 24 | 12.67 | 12.79 | -10.43 | -5.30 | 12.79 | 1.3e-14 |

**comparisons.csv point values** (`diff`, `diff_ip`, `diff_v3b` of the 48 rows, mine from the rows and from the export): largest absolute differences diff:rows-export 2.84e-14, diff:rows-committed 8.88e-16, diff:export-committed 2.84e-14, diff_ip:rows-export 1.95e-14, diff_ip:rows-committed 2.22e-16, diff_ip:export-committed 1.95e-14, diff_v3b:rows-export 2.84e-14, diff_v3b:rows-committed 4.44e-16, diff_v3b:export-committed 2.84e-14; mismatches 0.

## 3. Intervals and verdicts (part C)

My bootstrap: resample the categories with replacement (as many draws as there are categories in the context: 11, or 10 for 20 mL and above), keep all items of a drawn category, one draw serves both sensors and both arms of a comparison, the score difference is score(a) - score(b) per draw, B = 10 000, 95 % percentile interval (numpy linear percentile). 20 seeds (1 to 20; none is the registered 20261206). The ends differ between seeds only by Monte-Carlo noise.

### 3.1 The six comparisons in the four contexts: committed next to mine

| context | comparison | difference of scores | committed [lo, hi] | mine, seed 1 | mine, lo over 20 seeds: median (min..max) | mine, hi over 20 seeds: median (min..max) | committed lo within my range | committed hi within my range | exact B = infinity [2.5 %, 97.5 %] |
|---|---|---|---|---|---|---|---|---|---|
| gt all | C1-R0 | -6.829 | [-10.260, +0.066] | [-10.260, -0.099] | -10.260 (-10.340..-10.260) | +0.041 (-0.099..+0.295) | yes | yes | [-10.260, +0.003] |
| gt all | C1-C2 | +0.234 | [-3.395, +3.749] | [-3.395, +3.869] | -3.395 (-3.395..-3.395) | +3.749 (+3.749..+3.870) | yes | yes | [-3.395, +3.749] |
| gt all | C2-R0 | -7.063 | [-13.549, +1.613] | [-13.549, +1.742] | -13.549 (-13.549..-13.549) | +1.846 (+1.386..+2.294) | yes | yes | [-13.549, +1.742] |
| gt all | C3-C1 | +1.782 | [-2.079, +3.324] | [-2.134, +3.324] | -2.079 (-2.202..-1.799) | +3.324 (+3.324..+3.324) | yes | yes | [-2.079, +3.324] |
| gt all | C4-C1 | +0.876 | [-0.546, +1.918] | [-0.546, +1.918] | -0.546 (-0.546..-0.546) | +1.918 (+1.918..+1.918) | yes | yes | [-0.546, +1.918] |
| gt all | C5-C1 | +0.655 | [-0.979, +3.144] | [-1.176, +3.141] | -0.993 (-1.176..-0.835) | +3.405 (+3.121..+3.458) | yes | yes | [-0.871, +3.405] |
| gt ge20 | C1-R0 | -9.096 | [-10.260, +0.968] | [-10.260, +1.093] | -10.260 (-10.265..-10.260) | +1.084 (+0.968..+1.093) | yes | yes | [-10.260, +1.077] |
| gt ge20 | C1-C2 | -1.803 | [-3.395, +3.231] | [-3.368, +3.219] | -3.368 (-3.416..-3.368) | +3.219 (+3.143..+3.231) | yes | yes | [-3.368, +3.219] |
| gt ge20 | C2-R0 | -7.293 | [-13.121, +3.217] | [-13.121, +3.267] | -13.121 (-13.126..-12.899) | +3.112 (+2.802..+3.267) | yes | yes | [-13.121, +3.025] |
| gt ge20 | C3-C1 | +2.042 | [-1.628, +3.324] | [-1.550, +3.324] | -1.567 (-1.629..-1.503) | +3.324 (+3.324..+3.324) | yes | yes | [-1.553, +3.324] |
| gt ge20 | C4-C1 | -0.264 | [-0.368, +0.331] | [-0.546, +0.331] | -0.368 (-0.546..-0.363) | +0.331 (+0.331..+0.331) | yes | yes | [-0.368, +0.331] |
| gt ge20 | C5-C1 | +0.788 | [-0.864, +2.829] | [-0.864, +2.829] | -0.864 (-0.871..-0.835) | +2.829 (+2.829..+2.829) | yes | yes | [-0.853, +2.829] |
| sam all | C1-R0 | -6.711 | [-10.325, -0.146] | [-10.454, +0.251] | -10.345 (-10.454..-10.325) | +0.119 (-0.170..+0.437) | yes | yes | [-10.350, +0.022] |
| sam all | C1-C2 | -1.596 | [-4.236, +4.232] | [-4.236, +4.232] | -4.236 (-4.236..-4.236) | +4.232 (+4.159..+4.232) | yes | yes | [-4.236, +4.232] |
| sam all | C2-R0 | -5.115 | [-13.383, +1.671] | [-13.659, +1.760] | -13.384 (-13.659..-13.383) | +1.733 (+1.580..+1.897) | yes | yes | [-13.384, +1.714] |
| sam all | C3-C1 | +0.402 | [-3.008, +3.795] | [-3.086, +3.812] | -3.152 (-3.221..-2.743) | +3.812 (+3.768..+3.812) | yes | yes | [-3.092, +3.812] |
| sam all | C4-C1 | -0.089 | [-2.623, +1.979] | [-2.623, +1.979] | -2.623 (-2.623..-2.406) | +1.979 (+1.979..+1.979) | yes | yes | [-2.623, +1.979] |
| sam all | C5-C1 | +0.236 | [-3.097, +5.505] | [-3.097, +5.306] | -2.949 (-3.097..-2.902) | +5.448 (+5.306..+5.544) | yes | yes | [-2.949, +5.416] |
| sam ge20 | C1-R0 | -7.586 | [-10.166, +1.053] | [-10.352, +1.126] | -10.337 (-10.455..-10.139) | +1.055 (+0.957..+1.469) | yes | yes | [-10.337, +1.053] |
| sam ge20 | C1-C2 | -2.420 | [-3.493, +3.492] | [-3.493, +3.297] | -3.481 (-3.594..-3.384) | +3.297 (+3.297..+3.462) | yes | NO | [-3.493, +3.297] |
| sam ge20 | C2-R0 | -5.166 | [-12.893, +2.983] | [-12.893, +2.990] | -12.893 (-12.893..-12.799) | +2.955 (+2.813..+3.483) | yes | yes | [-12.891, +2.983] |
| sam ge20 | C3-C1 | +1.331 | [-2.180, +3.527] | [-2.146, +3.527] | -2.147 (-2.266..-2.101) | +3.520 (+3.503..+3.621) | yes | yes | [-2.146, +3.527] |
| sam ge20 | C4-C1 | -0.044 | [-2.393, +0.817] | [-2.572, +0.817] | -2.572 (-2.725..-2.393) | +0.817 (+0.817..+0.817) | yes | yes | [-2.572, +0.817] |
| sam ge20 | C5-C1 | -0.375 | [-2.707, +3.435] | [-2.724, +3.417] | -2.728 (-2.902..-2.568) | +3.417 (+3.272..+3.657) | yes | yes | [-2.844, +3.417] |

The point difference (`diff`) is identical in the committed file and in mine (section 2). Ends are in score points (percentage points of APE). Of the 48 committed ends in this table 47 lie within the range of my 20 seeds; the other 1: sam ge20 C1-C2 hi +3.4919 (mine +3.2972 to +3.4616; z against the exact distribution +1.37) (a new draw falls outside the range of 20 earlier draws with probability 2/21 for a continuous statistic).

### 3.2 Verdict table: statement (b) C1 - R0, and C1 - C2, C2 - R0 (20 seeds)

| comparison | context | committed [lo, hi] | lo: median / min / max | hi: median / min / max | seeds with interval excluding 0 | improving (hi<0) / worsening (lo>0) | exact P(diff >= 0) | P(B=10 000 run has hi<0) |
|---|---|---|---|---|---|---|---|---|
| (b) C1-R0 | gt all | [-10.260, +0.066] | -10.260 / -10.340 / -10.260 | +0.041 / -0.099 / +0.295 | 6 of 20 | 6 / 0 | 0.02513 | 0.46 to 0.48 |
| (b) C1-R0 | gt ge20 | [-10.260, +0.968] | -10.260 / -10.265 / -10.260 | +1.084 / +0.968 / +1.093 | 0 of 20 | 0 / 0 | 0.03691 | 0.00 to 0.00 |
| (b) C1-R0 | sam all | [-10.325, -0.146] | -10.345 / -10.454 / -10.325 | +0.119 / -0.170 / +0.437 | 7 of 20 | 7 / 0 | 0.02501 | 0.49 to 0.51 |
| (b) C1-R0 | sam ge20 | [-10.166, +1.053] | -10.337 / -10.455 / -10.139 | +1.055 / +0.957 / +1.469 | 0 of 20 | 0 / 0 | 0.04180 | 0.00 to 0.00 |
| C1-C2 | gt all | [-3.395, +3.749] | -3.395 / -3.395 / -3.395 | +3.749 / +3.749 / +3.870 | 0 of 20 | 0 / 0 | 0.43726 | 0.00 to 0.00 |
| C1-C2 | gt ge20 | [-3.395, +3.231] | -3.368 / -3.416 / -3.368 | +3.219 / +3.143 / +3.231 | 0 of 20 | 0 / 0 | 0.31009 | 0.00 to 0.00 |
| C1-C2 | sam all | [-4.236, +4.232] | -4.236 / -4.236 / -4.236 | +4.232 / +4.159 / +4.232 | 0 of 20 | 0 / 0 | 0.30796 | 0.00 to 0.00 |
| C1-C2 | sam ge20 | [-3.493, +3.492] | -3.481 / -3.594 / -3.384 | +3.297 / +3.297 / +3.462 | 0 of 20 | 0 / 0 | 0.21795 | 0.00 to 0.00 |
| C2-R0 | gt all | [-13.549, +1.613] | -13.549 / -13.549 / -13.549 | +1.846 / +1.386 / +2.294 | 0 of 20 | 0 / 0 | 0.04694 | 0.00 to 0.00 |
| C2-R0 | gt ge20 | [-13.121, +3.217] | -13.121 / -13.126 / -12.899 | +3.112 / +2.802 / +3.267 | 0 of 20 | 0 / 0 | 0.08331 | 0.00 to 0.00 |
| C2-R0 | sam all | [-13.383, +1.671] | -13.384 / -13.659 / -13.383 | +1.733 / +1.580 / +1.897 | 0 of 20 | 0 / 0 | 0.06528 | 0.00 to 0.00 |
| C2-R0 | sam ge20 | [-12.893, +2.983] | -12.893 / -12.893 / -12.799 | +2.955 / +2.813 / +3.483 | 0 of 20 | 0 / 0 | 0.08924 | 0.00 to 0.00 |

Seed-sensitivity reading: an interval excludes 0 on the improving side when fewer than about 251 of the 10 000 draws have a difference >= 0; the number of such draws per seed for C1 - R0 is in `comparisons_seeds.csv` (`n_draws_ge0`). Over 20 seeds the mean count is 256.2 (GT masks, all items) and 256.6 (chain's masks, all items); the threshold is 250.

### 3.3 How borderline: 200 further seeds and the exact distribution (C1 - R0)

| context | extra seeds | seeds with hi<0 | fraction | hi: median (min..max) | draws with diff >= 0 of 10 000: mean (sd) | exact P(diff >= 0) | exact 97.5 % end | exact P(B=10 000 run has hi<0), binomial |
|---|---|---|---|---|---|---|---|---|
| gt all | 200 | 98 | 0.490 | +0.003 (-0.244..+0.295) | 252.0 (sd 17.2) | 0.02513 | +0.0031 | 0.459 to 0.485 |
| gt ge20 | 200 | 0 | 0.000 | +0.990 (+0.564..+1.093) | 370.0 (sd 18.8) | 0.03691 | +1.0769 | 0.000 to 0.000 |
| sam all | 200 | 109 | 0.545 | -0.091 (-0.326..+0.383) | 249.8 (sd 15.6) | 0.02501 | +0.0222 | 0.489 to 0.514 |
| sam ge20 | 200 | 0 | 0.000 | +1.053 (+0.724..+1.563) | 417.6 (sd 20.4) | 0.04180 | +1.0529 | 0.000 to 0.000 |

The exact distribution enumerates all 352 716 multisets of drawn categories (11 categories; 92 378 for 10) with their multinomial probabilities, so it is the bootstrap distribution at B = infinity; it was validated against brute-force resampling in the test. For the two all-items rows the probability that a 10 000-draw interval excludes 0 is close to one half, and the 200 extra seeds agree with it within their sampling error.

### 3.4 Replay at the registered seed

My engine with `default_rng(20261206).integers(0, C, size=(10000, C))` (C = categories of the context, sorted; the project's `Boot` documents this scheme, which I read after writing my computation) against every committed interval end: 2368 ends (arms.csv: median APE, signed median, p90, mean per sensor, and the score; comparisons.csv: score difference and the two per-sensor differences), largest absolute difference 1.23e-13, ends differing by more than 1e-9: 0. So the committed intervals, including the borderline +0.066 and -0.146, are exactly what the registered seed gives for the registered procedure.

### 3.5 Calibration of every committed end against the exact distribution

For each committed end the exact bootstrap distribution gives the probability mass below it and up to it; a valid 10 000-draw percentile end has a deviation z of 0 when 0.025 (or 0.975) lies in that range, otherwise z counts Monte-Carlo standard errors (2368 ends, rungs B, P, NP, all captures and both populations). Largest |z| 2.94; |z| > 2: 10 (at most about 107.7 if every end were continuous; an end on an atom of the discrete distribution has z = 0); |z| > 3: 0; |z| > 4: 0. arms.csv: 2080 ends, largest |z| 2.60; comparisons.csv: 288 ends, largest |z| 2.94.

### 3.6 Plain paired differences per sensor (a second view; NOT registered)

For each item the difference of the two arms' APE (first minus second), then the median over items per sensor; the interval is the category-clustered percentile interval (B = 10 000; median of the ends over my 20 seeds, and the exact B = infinity ends). `a better` counts items on which the first arm has the smaller APE. A negative median means the first arm has the smaller APE on the typical item.

| context | comparison | ip: median item difference [20-seed median ends] exact [ends]; a better / b better / ties | v3b: same |
|---|---|---|---|
| gt all | C1-R0 | -8.05 [-9.98, -2.19] exact [-9.98, -2.19]; 24/4/0 | -1.39 [-7.55, +4.58] exact [-7.55, +4.58]; 16/12/0 |
| gt all | C1-C2 | +2.16 [-2.41, +3.10] exact [-2.41, +3.10]; 10/18/0 | -1.03 [-2.27, +2.11] exact [-2.28, +2.11]; 15/13/0 |
| gt all | C2-R0 | -9.97 [-13.13, -1.21] exact [-13.13, -1.34]; 21/7/0 | +0.32 [-9.96, +7.05] exact [-9.96, +7.05]; 14/14/0 |
| gt all | C3-C1 | +2.62 [-2.48, +3.25] exact [-2.48, +3.25]; 9/19/0 | -0.17 [-2.33, +2.46] exact [-2.32, +2.46]; 14/14/0 |
| gt all | C4-C1 | +0.06 [-0.18, +0.33] exact [-0.18, +0.33]; 13/15/0 | +0.08 [-0.03, +0.42] exact [-0.03, +0.42]; 11/17/0 |
| gt all | C5-C1 | -0.34 [-0.64, +0.37] exact [-0.64, +0.37]; 18/10/0 | +0.19 [-0.42, +2.36] exact [-0.42, +2.36]; 12/16/0 |
| gt ge20 | C1-R0 | -8.05 [-10.12, -1.49] exact [-10.12, -1.49]; 20/4/0 | -3.22 [-7.55, +4.60] exact [-7.55, +4.60]; 14/10/0 |
| gt ge20 | C1-C2 | +2.16 [-2.61, +3.14] exact [-2.61, +3.14]; 10/14/0 | -0.54 [-2.28, +2.26] exact [-2.28, +2.26]; 12/12/0 |
| gt ge20 | C2-R0 | -9.97 [-13.31, +1.69] exact [-13.31, +1.69]; 17/7/0 | -3.75 [-9.96, +7.57] exact [-9.96, +7.57]; 13/11/0 |
| gt ge20 | C3-C1 | +2.62 [-2.58, +3.28] exact [-2.58, +3.28]; 9/15/0 | +0.94 [-2.34, +2.46] exact [-2.34, +2.46]; 11/13/0 |
| gt ge20 | C4-C1 | -0.07 [-0.19, +0.29] exact [-0.19, +0.29]; 13/11/0 | +0.03 [-0.08, +0.11] exact [-0.08, +0.11]; 11/13/0 |
| gt ge20 | C5-C1 | -0.42 [-0.78, +0.30] exact [-0.78, +0.30]; 17/7/0 | +0.02 [-0.56, +2.12] exact [-0.56, +2.12]; 12/12/0 |
| sam all | C1-R0 | -7.61 [-9.20, -1.48] exact [-9.27, -1.48]; 22/6/0 | -1.89 [-7.31, +3.95] exact [-7.31, +3.95]; 16/12/0 |
| sam all | C1-C2 | +1.41 [-2.72, +2.79] exact [-2.72, +2.79]; 11/17/0 | -0.15 [-1.73, +2.23] exact [-1.73, +2.23]; 14/14/0 |
| sam all | C2-R0 | -9.88 [-12.04, +0.51] exact [-12.04, +0.51]; 19/9/0 | -2.53 [-9.66, +6.06] exact [-9.66, +6.06]; 15/13/0 |
| sam all | C3-C1 | +2.49 [-2.50, +2.97] exact [-2.50, +2.97]; 10/18/0 | +0.64 [-1.76, +2.39] exact [-1.76, +2.39]; 13/15/0 |
| sam all | C4-C1 | -0.05 [-0.21, +0.36] exact [-0.21, +0.36]; 16/12/0 | +0.08 [-0.03, +0.39] exact [-0.03, +0.39]; 12/16/0 |
| sam all | C5-C1 | -0.26 [-0.39, -0.03] exact [-0.39, -0.03]; 19/9/0 | +0.30 [-0.75, +1.66] exact [-0.75, +1.66]; 12/16/0 |
| sam ge20 | C1-R0 | -8.14 [-9.82, -0.11] exact [-9.82, -0.11]; 18/6/0 | -3.20 [-7.38, +3.95] exact [-7.38, +3.95]; 14/10/0 |
| sam ge20 | C1-C2 | +1.25 [-2.92, +2.84] exact [-2.92, +2.84]; 11/13/0 | +0.64 [-1.86, +2.29] exact [-1.86, +2.29]; 11/13/0 |
| sam ge20 | C2-R0 | -9.88 [-12.91, +3.36] exact [-12.91, +3.36]; 15/9/0 | -4.30 [-9.74, +6.06] exact [-9.74, +6.06]; 14/10/0 |
| sam ge20 | C3-C1 | +2.52 [-2.80, +3.18] exact [-2.80, +3.18]; 10/14/0 | +1.08 [-1.90, +2.41] exact [-1.90, +2.41]; 10/14/0 |
| sam ge20 | C4-C1 | -0.12 [-0.21, +0.20] exact [-0.21, +0.20]; 16/8/0 | +0.02 [-0.07, +0.21] exact [-0.07, +0.21]; 12/12/0 |
| sam ge20 | C5-C1 | -0.31 [-0.58, -0.14] exact [-0.58, -0.14]; 18/6/0 | -0.10 [-0.76, +0.75] exact [-0.76, +0.75]; 12/12/0 |

### 3.7 Per-arm intervals of arms.csv (seed 1 against the committed ones)

Informational only (different draws give different ends; the exact comparison is section 3.5):

| statistic | end | median abs difference mine seed 1 - committed | largest |
|---|---|---|---|
| median_ape | lo | 0.000 | 1.441 |
| median_ape | hi | 0.000 | 1.999 |
| signed_median | lo | 0.000 | 1.437 |
| signed_median | hi | 0.000 | 1.999 |
| p90_ape | lo | 0.040 | 1.018 |
| p90_ape | hi | 0.000 | 5.374 |
| mean_ape | lo | 0.046 | 0.251 |
| mean_ape | hi | 0.044 | 0.254 |
| score | lo | 0.000 | 0.986 |
| score | hi | 0.000 | 1.231 |

## 4. Statements (a), (b), (c) (part D, first half)

| statement | context | my numbers | mine at the registered seed (replay) | committed (statements.json) | agreement |
|---|---|---|---|---|---|
| (a) C1 | gt all | score 10.247, signed +10.247 / +6.110, my score upper end (seed 1) 20.33 | not met | not met | agree |
| (a) C1 | gt ge20 | score 7.547, signed +4.665 / +3.671, my score upper end (seed 1) 16.79 | not met | not met | agree |
| (a) C1 | sam all | score 9.254, signed +3.771 / +3.131, my score upper end (seed 1) 19.59 | not met | not met | agree |
| (a) C1 | sam ge20 | score 8.043, signed +0.939 / -1.957, my score upper end (seed 1) 18.92 | not met | not met | agree |
| (b) C1-R0 | gt all | committed [-10.260, +0.066]; my 20 seeds {'does not hold': 14, 'holds': 6}; exact B = infinity: does not hold | does not hold | does not hold | agree (my seed 1 gives 'holds': seed-sensitive, section 3.3) |
| (b) C1-R0 | gt ge20 | committed [-10.260, +0.968]; my 20 seeds {'does not hold': 20}; exact B = infinity: does not hold | does not hold | does not hold | agree |
| (b) C1-R0 | sam all | committed [-10.325, -0.146]; my 20 seeds {'does not hold': 13, 'holds': 7}; exact B = infinity: does not hold | holds | holds | agree (my seed 1 gives 'does not hold': seed-sensitive, section 3.3) |
| (b) C1-R0 | sam ge20 | committed [-10.166, +1.053]; my 20 seeds {'does not hold': 20}; exact B = infinity: does not hold | does not hold | does not hold | agree |
| (c) C1-C2 | gt all | committed [-3.395, +3.749]; my 20 seeds {'no statement': 20}; exact B = infinity: no statement | no statement | no statement | agree |
| (c) C1-C2 | gt ge20 | committed [-3.395, +3.231]; my 20 seeds {'no statement': 20}; exact B = infinity: no statement | no statement | no statement | agree |
| (c) C1-C2 | sam all | committed [-4.236, +4.232]; my 20 seeds {'no statement': 20}; exact B = infinity: no statement | no statement | no statement | agree |
| (c) C1-C2 | sam ge20 | committed [-3.493, +3.492]; my 20 seeds {'no statement': 20}; exact B = infinity: no statement | no statement | no statement | agree |

(a) is not met in all four rows on every count (the scores are 7.5 to 10.2, the target is 5): no sensitivity to the seed. (b) with GT masks and 20 mL and above, and with the chain's masks and 20 mL and above, does not hold in all 20 seeds and in the exact distribution. The two all-items rows of (b) are the seed-sensitive ones (section 3.3): the registered verdict stays as committed (the rule is applied to the committed interval); this check only measures how likely each outcome is. (c) is no statement in all four contexts, in all 20 seeds and in the exact distribution.

## 5. Section 5 of docs/VOL_DIAL.md (part D, second half)

Reviewed version: `docs/VOL_DIAL.md` at commit `6689efcda3019e89395c0f2c62aae37b254a2d75` (2026-12-05T09:46:10-06:00; working tree clean: True; sha256 `53a84d7930fb...`). That commit revised section 5 after an earlier read-through; the version of 09:16 / 09:18 (`d62695ad`, `01b271e6`) is not what is reviewed here.

**Numbers.** 22 markdown tables of section 5 parsed; every TEST-side cell of Tables 5.2a-d, 5.3a-b, 5.5a-e and 5.6a-d (3442 cells in all, the DEV side of 5.6a-d against the committed DEV table, 5.6e-f against the committed table of the five added DEV scenes) agrees with my recomputed values to the printed decimal (tolerance 0.05) and the intervals with the committed csv files: mismatches 0. The post hoc Tables 5.9a-c (263 cells) agree with my per-item numbers (rankings: by APE ['s998014', 's998063', 's998013', 's998012', 's998020'], by mL ['s998011', 's998008', 's998031', 's998022', 's998005']); the sentence under 5.9c holds (the two lists share no item; bell pepper items in the APE top five at ranks and volumes [[1, 13.1], [3, 12.7], [4, 21.2]]; mL top five true volumes 79.2 to 218.5 mL). The checkable prose claims (22), each with the document's wording and the value from the files:

| where | claim | document | files | agree |
|---|---|---|---|---|
| 5.2 | the intervals of the signed medians of C1 and C2 include 0 in all eight rows | 8 and 8 | 8 and 8 | yes |
| 5.2 | those of R0 in four of the eight, and they exclude 0 for iphone_v2 in all four contexts | 4 of 8; ip excluded in 4 | 4 of 8; ip excluded (lo > 0) in 4 | yes |
| 5.2 | the four items below 20 mL are two bell pepper items (s998013, s998014) and both shrimp items (s998062, s998063); the 24-item population has 10 categories and no shrimp | s998013 s998014 (bell pepper), s998062 s998063 (shrimp); 24 items, 10 categories, no shrimp | {'s998013': 'bell pepper', 's998014': 'bell pepper', 's998062': 'shrimp', 's998063': 'shrimp'} | yes |
| 5.3 | one of the 48 score-difference intervals excludes 0: C1 - R0, chain's masks, rung B, all items (-6.7 [-10.3, -0.1], upper end -0.146) | 1 of 48 | 1 of 48 | yes |
| 5.3 | per-sensor differences of the medians: 4 of 48 intervals exclude 0 for iphone_v2 and none for lidar_v3b; the four are C1 - R0 GT (all, 20 mL and above), C1 - R0 chain's masks (all), C2 - R0 GT (all), all at rung B | 4 / 0 | 4 / 0: [('gt', 'B', 'all', 'C1-R0'), ('gt', 'B', 'all', 'C2-R0'), ('gt', 'B', 'ge20', 'C1-R0'), ('sam', 'B', 'all', 'C1-R0')] | yes |
| 5.3 / 5.8 item 4 | no interval of C1 - C2, C3 - C1, C4 - C1 or C5 - C1 excludes 0 in any of the eight contexts | none of 32 | 0 of 32 | yes |
| 5.8 item 2 | signed medians of C1 with GT masks over all items: +10.2 [-4.3, +20.3] and +6.1 [-6.7, +13.0], intervals include 0 | +10.2 [-4.3, +20.3]; +6.1 [-6.7, +13.0] | +10.2 [-4.3, +20.3]; +6.1 [-6.7, +13.0] | yes |
| 5.8 item 5 | DEV and TEST score of C1, GT masks, all: DEV 7.0 [4.9, 14.8], TEST 10.2 [6.7, 20.3] | DEV 7.0 [4.9, 14.8]; TEST 10.2 [6.7, 20.3] | DEV 7.0 [4.9, 14.8] (n=46, 21 categories); TEST 10.2 [6.7, 20.3] (n=28, 11 categories) | yes |
| 5.8 item 5 | DEV and TEST score of C2, GT masks, all: DEV 7.7 [4.1, 12.1], TEST 10.0 [8.1, 17.3] | DEV 7.7 [4.1, 12.1]; TEST 10.0 [8.1, 17.3] | DEV 7.7 [4.1, 12.1] (n=46, 21 categories); TEST 10.0 [8.1, 17.3] (n=28, 11 categories) | yes |
| 5.8 item 5 | DEV and TEST score of R0, GT masks, all: DEV 16.1 [10.9, 22.7], TEST 17.1 [8.9, 30.1] | DEV 16.1 [10.9, 22.7]; TEST 17.1 [8.9, 30.1] | DEV 16.1 [10.9, 22.7] (n=46, 21 categories); TEST 17.1 [8.9, 30.1] (n=28, 11 categories) | yes |
| 5.8 item 5 | DEV and TEST score of C1, GT masks, ge20: DEV 5.9 [4.4, 10.6], TEST 7.5 [6.7, 17.9] | DEV 5.9 [4.4, 10.6]; TEST 7.5 [6.7, 17.9] | DEV 5.9 [4.4, 10.6] (n=37, 18 categories); TEST 7.5 [6.7, 17.9] (n=24, 10 categories) | yes |
| 5.8 item 5 | DEV and TEST score of C2, GT masks, ge20: DEV 5.9 [3.1, 11.2], TEST 9.3 [7.8, 15.3] | DEV 5.9 [3.1, 11.2]; TEST 9.3 [7.8, 15.3] | DEV 5.9 [3.1, 11.2] (n=37, 18 categories); TEST 9.3 [7.8, 15.3] (n=24, 10 categories) | yes |
| 5.8 item 5 | DEV and TEST score of R0, GT masks, ge20: DEV 12.9 [10.5, 19.1], TEST 16.6 [7.4, 25.8] | DEV 12.9 [10.5, 19.1]; TEST 16.6 [7.4, 25.8] | DEV 12.9 [10.5, 19.1] (n=37, 18 categories); TEST 16.6 [7.4, 25.8] (n=24, 10 categories) | yes |
| 5.6 / 5.8 item 5 | C1 on DEV under leave-one-category-out 8.5 [5.1, 14.8] and in sample 7.0 [4.9, 14.8] (ranked_all.csv) | 8.5 [5.1, 14.8]; 7.0 [4.9, 14.8] | 8.5 [5.1, 14.8]; 7.0 [4.9, 14.8] | yes |
| 5.8 item 5 | signed medians of C2: all items TEST +8.2 [-7.3, +17.2] / +3.5 [-8.4, +14.8], DEV +0.7 [-2.8, +8.0] / -0.1 [-3.0, +3.4]; 20 mL and above TEST +0.9 / +0.5, DEV +0.7 / +0.5 | as written | all/ip: DEV +0.7 [-2.8, +8.0] TEST +8.2 [-7.3, +17.2]; all/v3b: DEV -0.1 [-3.0, +3.4] TEST +3.5 [-8.4, +14.8]; ge20/ip: DEV +0.7 [-3.0, +8.0] TEST +0.9 [-7.8, +13.7]; ge20/v3b: DEV +0.5 [-2.0, +5.3] TEST +0.5 [-10.2, +9.3] | yes |
| 5.6 | kiwi, melons, onion and strawberry already had two DEV scenes each among the 46 scenes of round 1; only mango is a category that rounds 1 to 2b did not have | 2, 2, 2, 2 and mango 0 | {'kiwi': 2, 'melons': 2, 'onion': 2, 'strawberry': 2, 'mango': 0} | yes |
| 5.8 (limits of held-out) | of the 28 TEST objects, 27 are listed in mesh_exposure.tsv and 26 of those were used as an item in at least one of the four earlier scene sets it lists | 27 listed; 26 used | 27 listed; 26 in at least one of in_dev21 / in_val95 / in_train150_plan / in_sealed285; 18 if the train150 PLAN column is left out | yes |
| 5.1 | the scorer module's sha256 is the one recorded in results/voldial/test/mutants.json | equal | mutants.json sha-like keys ['fa8e9e4104f1', 'af9578a963ae']; module fa8e9e4104f1 | yes |
| 5.1 | the independent recomputation from the export: 1144 values, largest absolute difference 2.1e-14, no mismatch | 1144; 2.1e-14; no mismatch | 1144; 2.1e-14; mismatches 0 | yes |
| 5.6 | the scorer's identity gate on DEV compares 28 tables with committed round tables (12 required, 16 informative) and they agree to 1e-14 | 28 = 12 + 16, agree to 1e-14 | 28 checks = 12 required + 16 informative, all pass: True, largest difference 7.1e-15 | yes |
| 5.6 | C3 is the blend with the smallest worst-case error on the four real cells (A7 item 4) | C3 has the smallest 'worst abs error' of the arms | worst abs error by arm (the document's Table of 5.7): {'C1': 9.6, 'C2': 12.2, 'C3': 7.2, 'C4': 9.9, 'C5': 10.1, 'R0': 9.2, 'R1': 9.2} | yes |
| 5.8 item 6 | A8 of docs/REAL_SESSION_PREREG.md (2026-12-05 08:14 CST) adds E1 to E4 as descriptive arms; C4 and C5 are not in it (A8 item 7) | A8 exists, dated 08:14 CST, E1 to E4 | found | yes |

**Sentences stronger than, or different from, what the files support.** None is a number that differs (section 5 numbers above); they are about strength and wording. Line numbers are those of the reviewed version.

1. **The two all-items rows of statement (b) are presented as a contrast the files do not support** (line 438, the paragraph after Table 5.3b: 'One of the 48 intervals excludes 0 ... None of the other 47 does'; line 460, 'Read as printed': '(b) ... "holds" with the chain's masks for all items only'; line 748, 5.8 item 3: 'With the chain's masks the interval excludes 0 for all items (-6.7 [-10.3, -0.1])' against 'with GT masks the interval of C1 - R0 includes 0 ... the upper end for all items is +0.066'). Both statements are true of the committed file and my replay at the registered seed reproduces both intervals exactly. But the two rows are the same borderline case: the exact bootstrap probability that the difference is >= 0 is 0.02513 with GT masks and 0.02501 with the chain's masks, against the rule's 0.025; the exact 97.5 % ends are +0.0031 and +0.0222, both above 0 (at B = infinity neither interval excludes 0). A 10 000-draw run with another seed excludes 0 on the improving side with probability 0.46 to 0.48 (GT) and 0.49 to 0.51 (chain's masks); in my 20 seeds 6 of 20 and 7 of 20, in 200 further seeds 98 of 200 and 109 of 200. So 'holds with the chain's masks, all items' (the only positive (b) of the TEST) and 'does not hold with GT masks, all items' (the primary statement) are each one of two nearly equally likely outcomes of the seed. The count 'one of 48' and the difference between the mask sources are not findings. The text neither gives the borderline margin nor says that another seed can flip either verdict. For 20 mL and above the (b) rows are not borderline (exact P(difference >= 0) 0.037 with GT masks, 0.042 with the chain's masks). The registered verdicts stay as committed.
2. **Line 740 (5.8, 'The limits of held-out'): '26 of those were used as an item in at least one of the four earlier scene sets it lists'.** The count is right under the wording of docs/MF3D_SINGLE.md, whose four sets include the *train development plan* (`in_train150_plan`, 'the planned train scenes'); counting only sets that were built (`in_dev21`, `in_val95`, `in_sealed285`) it is 18 of the 27 listed objects, so 8 of the 26 are in the plan only. 'Used as an item' for a plan overstates the exposure by 8 objects; 'used or planned' would be exact.
3. **Lines 299, 307 and 309 (heading and 5.1): 'no definition, option, population or seed was changed after a TEST row was read'; 'the first run of the same checks was made at 08:52 CST, before the scorer ran'.** Git and file times support everything after the scoring (nothing a number depends on changed after `77e7ce37`). For the earlier window they support less: the scorer was changed at 08:07:24 (commit `6886ad12`, a check only) after the TEST cells had finished (done markers 08:05:46 and 08:07:06) and before the rows were collected (08:52:15, 08:52:20); that no row was read in between rests on the log text. The 08:52 first run of the gates has no file of its own: `gates_before_scoring.json` says `checked_at` 09:41:10 and quotes the 08:52 run in its note; the collect files' times (08:52:15, 08:52:20) are consistent with it.
4. **Labels '(primary)' on every C1 - R0 row** (lines 407, 413, 425, 431 and the rung P and NP rows 575 to 593, from the `primary` column of comparisons.csv, which is true for all eight C1 - R0 rows). Line 438 says that A7 declares C1 - R0 as statement (b) in four rows and that the other 44 are read-outs, and line 460 and statements.json make the GT-mask rows the primary statement (`primary` false for the chain's masks); so 'primary' on the chain's-mask rows and on the rung P and NP rows reads as a claim the text does not make. Wording only.

## 6. Row sanity (part E)

| check | result |
|---|---|
| scenes / categories in the rows | 28 scenes in 11 categories; equal to the TEST scenes of easy_split_v2.tsv: True; scenes per category {'avocado': 3, 'bagel': 1, 'baked potato': 3, 'bell pepper': 3, 'cabbage': 3, 'cauliflower': 3, 'chicken wings': 3, 'egg': 3, 'lychee': 1, 'shrimp': 2, 'tomato': 3} |
| split rule of A3 (independent) | the first 11 categories by sha256(category + 'easy-split-v2') are the 11 TEST categories: True; every object follows its category: True; re-drawn scenes in the rows: ['s998010', 's998019', 's998023']; restored DEV scenes in the rows: none |
| DEV scenes | rows whose scene is not TEST in the split file: 0; scenes in s996000-s997999: none; rows with a split / scan_split / split_cell label other than TEST: {'split': 0, 'scan_split': 0, 'split_cell': 0} |
| category column | rows whose category differs from their scene's category in the split file: 0; rows with category 'food': 0; rows whose name differs from the category: 9 (the 9 rows named food) |
| duplicates | {'rows_duplicated_on_scene_capture_sensor_rung_masks_knob_item': 0, 'rows_duplicated_on_all_columns': 0} |
| one scored item per scene and context | {'contexts(masks x rung x capture x sensor)': 24, 'scenes_per_context_min_max': [28, 28], 'scene_context_cells': 672, 'cells_with_other_than_one_scored_row': 0, 'scored_rows_with_n_gt_not_1': 0, 'rows_n_gt_1_but_not_scored': 0} |
| rows outside every population | {'rows': 35, 'masks': {'sam': 35}, 'scored_false': 35, 'n_gt_values': {'0': 35}, 'of_which_named_food': 3, 'by_capture': {'T2': 17, 'T6': 14, 'T0': 4}} |
| true volumes | spread within a scene over all GT rows 0.0; over the SAM scored rows 0.0; GT vs SAM per scene, largest absolute difference 0.0; against results/mf3d/easy_objects.tsv `volume_ml`: largest absolute difference 4.94e-07 mL (relative 2.2e-08: the tsv holds 6 decimals); smallest true volume 12.67 mL; scenes below 20 mL ['s998013', 's998014', 's998062', 's998063']; the `split` column of easy_objects.tsv marks {'DEV': 18, 'TEST': 10} of these 28 scenes (it is the void object-level split, A3 item 1; the category column agrees with the split file: differences 0) |
| non-finite or missing arm inputs in the populations | {'population_rows(all contexts, both sources)': 672, 'non_finite_by_column': {'true_vol_ml': 0, 'v_stock': 0, 'v_plane': 0, 'v_carve': 0, 'h_on_carve_d8m8_ml': 0, 'h_only_d2m1_ml': 0}, 'at_or_below_zero_by_column': {'true_vol_ml': 0, 'v_stock': 0, 'v_plane': 0, 'v_carve': 0, 'h_on_carve_d8m8_ml': 0, 'h_only_d2m1_ml': 3}, 'raw_rows_outside_the_population_with_non_finite_v_plane': 14, 'raw_rows_outside_the_population_with_non_positive_v_stock': 6} |
| what the loss rule did in my 24 contexts | {'items_dropped_for_a_missing_arm_volume': 0, 'rows_with_plane_or_carve_replaced_by_stock': 0, 'contexts': 24, 'contexts_with_an_empty_sensor': 0} |
| F7 volume at or below zero in a population row | [{'masks': 'sam', 'rung': 'B', 'capture': 'T0', 'sensor': 'v3b', 'scene': 's998022', 'category': 'cauliflower', 'column': 'h_only_d2m1_ml', 'value': 0.0, 'true_vol_ml': 79.1890402633078, 'arm': 'C5', 'arm_volume_ml': 17.1657567951369, 'arm_ape': 78.32306498720045, 'note': 'finite, so not dropped; the blend floors it at 1 mL'}, {'masks': 'sam', 'rung': 'B', 'capture': 'T6', 'sensor': 'ip', 'scene': 's998011', 'category': 'baked potato', 'column': 'h_only_d2m1_ml', 'value': 0.0, 'true_vol_ml': 183.4661729561302, 'note': 'capture without a C4 / C5 arm: no effect on any table'}, {'masks': 'sam', 'rung': 'B', 'capture': 'T6', 'sensor': 'v3b', 'scene': 's998011', 'category': 'baked potato', 'column': 'h_only_d2m1_ml', 'value': 0.0, 'true_vol_ml': 183.4661729561302, 'note': 'capture without a C4 / C5 arm: no effect on any table'}] (finite values are never dropped; the blend floors them at 1 mL) |
| contexts.json and meta.json against my counts | {'contexts': 24, 'differences': [], 'meta_B_seed': [10000, 20261206], 'mine_B_seed': [10000, 20261206]} |
| R0 = R1 at T0 | {'rows': 224, 'max_abs_diff_v_stock_v_carve': 0.0} |
| rows named food | {'rows': 9, 'by_masks': {'sam': 9}, 'scored_rows_in_populations': 6, 'unscored_rows': 3, 'category_column_by_scene_of_the_scored_ones': {'s998013': ['bell pepper']}, 'scene_category_by_scene_of_the_scored_ones': {'s998013': 'bell pepper'}, 'scored_by_capture_sensor': {'T0/ip': 1, 'T0/v3b': 1, 'T2/ip': 1, 'T2/v3b': 1, 'T6/ip': 1, 'T6/v3b': 1}, 'unscored_scenes_and_categories': {'s998011': ['baked potato']}} |
| export | {'rows': 672, 'expected_rows(28 scenes x 24)': 672, 'scenes': 28, 'header_is_the_schema_header': True, 'split_values': {'TEST': 672}, 'rows_duplicated_on_scene_capture_sensor_rung_masks_item': 0, 'category_differs_from_scene_category': 0, 'object_differs_from_split_file': 0, 'rows_by_masks_rung_capture_sensor_min_max': [28, 28], 'item_name_food_rows': 6, 'keys_only_in_rows_or_only_in_export': 0}; arm columns vs my arm volumes from the rows: largest relative difference 2.8e-16, NaN patterns equal in all columns: True; captures where each arm column is filled: {'C1': ['T0'], 'C2': ['T0'], 'C3': ['T0'], 'C4': ['T0'], 'C5': ['T0'], 'R0': ['T0', 'T2', 'T6'], 'R1': ['T0'], 'RO_plane': ['T2', 'T6'], 'RO_BL075': ['T2', 'T6']} |

## 7. Disagreements, findings and notes

**Disagreements** (file, row, the two values; empty means none): none.

**Findings that are not disagreements** (the committed numbers are right; what they support is narrower than a reader may take):

* C1-R0, gt masks, rung B, all: the verdict of statement (b) is seed-dependent. Exact bootstrap P(difference >= 0) = 0.02513 against the 0.025 of the rule, exact 97.5 % end +0.0031; a B = 10 000 run excludes 0 on the improving side with probability 0.46 to 0.48 (my 20 seeds: 6 of 20); committed interval [-10.260, +0.066].
* C1-R0, sam masks, rung B, all: the verdict of statement (b) is seed-dependent. Exact bootstrap P(difference >= 0) = 0.02501 against the 0.025 of the rule, exact 97.5 % end +0.0222; a B = 10 000 run excludes 0 on the improving side with probability 0.49 to 0.51 (my 20 seeds: 7 of 20); committed interval [-10.325, -0.146].

**Notes:**

* committed end outside the range of my 20 seeds: gt NP ge20 C5-C1: lo -1.8448 (mine -1.8131 to -1.7845; z against the exact distribution -1.45), hi +4.1983 (mine +3.5700 to +4.1983; z +0.00); a committed end outside the range of 20 draws is expected now and then (2/21 for a continuous statistic) and its z is small
* committed end outside the range of my 20 seeds: sam B ge20 C1-C2: lo -3.4933 (mine -3.5940 to -3.3842; z against the exact distribution +0.00), hi +3.4919 (mine +3.2972 to +3.4616; z +1.37); a committed end outside the range of 20 draws is expected now and then (2/21 for a continuous statistic) and its z is small

## 8. Test of the tool

`pipeline/tests/test_voldial_test_indep.py`: definitions on synthetic rows (blend and floor, fallbacks, populations, the loss rule, G1 / G2, the Monte-Carlo statistics against brute-force resampling, the exact distribution against the full enumeration of the 27 ordered draws of three categories, the binomial, the statements), a check that the tool imports only the standard library, numpy and pandas, and two checks on the committed rows. Mutation check (`mutation_check.json`): 13 of 13 deliberately broken copies of the tool are caught by the test file.

## Files and commands

`PYTHONPATH=pipeline:. python3 -m tools.voldial_test_indep run` writes: order_of_events.json, frozen_crosscheck.json, points_rows.csv, points_export.csv, points_three_sources.csv (+ _summary.json), comparison_points.csv (+ _summary.json), arms_intervals_seed1.csv, comparisons_seeds.csv (20 seeds x 48 comparisons), comparisons_spread.csv, exact_comparisons.csv, exact_plain.csv, calibration_ends.csv (+ calibration_summary.json), replay_registered_seed.csv (+ replay_summary.json), many_seeds_c1_r0.csv, section5_checks.json, sanity.json, statements_indep.json, disagreements.json, mutation_check.json (`python3 -m tools.voldial_test_indep mutants`) and this report. Test: `PYTHONPATH=pipeline:. python3 -m pytest pipeline/tests/test_voldial_test_indep.py`.
