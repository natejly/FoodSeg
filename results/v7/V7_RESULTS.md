# v7h confirmatory test of the frozen plated stack: results (2026-11-30, ONE look)

Plan: `V7_PREREG.md` "v7 run plan" (freeze commit 2bcbb5d3, marker `FREEZE_v7h.json`). Frozen stack: `results/plated_volume/FROZEN_STACK.md` (C1 + learned correction `stack_sam.pkl`, sha256 3c4b7ecd...). Code: the exact training tree 8764833e, deployed at `$PROJ/v7/code_8764833e` with data/density, COMMIT, checkpoint. Foodscan fingerprint ab7f5761... equals the checkpoint's, in every result row (no --force, skip list untouched; `apply_result` also accepted the checkpoint on a dev scene before v7 was touched, job 35253514). Oracle names, poses arkit. Each arm ran once. Raw outputs: `run/` (scores.json, rows_A*.csv, dish_totals.csv); scratch `$SCRATCH/v7run/8764833e` (purged about 2026-12-30).

Jobs: dumps 35253535 ("food", 24:59) and 35253536 ("single food item", 21:23), both 120/120 scenes; replays 35253537 (A0) and 35253538 (A1), 16 CPU tasks each; score 35253539. All COMPLETED, no errored scene, no rerun. **GPU: 46.4 min = 0.77 GPU-h** (cap 1.0).

## Result (120 scenes, 356 GT items; median APE in %, 95 % scene-clustered bootstrap CI, 10 000 draws, same draws for every arm)

| arm | per-item strict (rows) | dish total (120 scenes) |
|---|---|---|
| A0 C0 "food", merge by name, uncorrected | 25.7 [20.5, 32.4] (229) | 15.9 [11.0, 22.6] |
| A1 C1 "single food item", merge none, uncorrected | 30.7 [23.7, 35.2] (314) | 15.0 [12.2, 20.0] |
| **A2 frozen stack (C1 + learned correction)** | **28.0 [24.2, 31.8]** (314) | **16.5 [13.1, 21.3]** |
| A2 - A1 | -2.7 [-6.7, +2.9] | +1.5 [-2.5, +6.2] |
| A2 - A0 | +2.3 [-4.4, +7.9] | +0.5 [-5.5, +6.4] |

"Rows" = kept pipeline items with a GT target plus one 100 % row per scored GT item no pipeline item covers (strict convention); merged items (A0) count once, so the unit differs between A0 and A1/A2, which is why A0 has fewer rows (the paired CI is by scene, so it is still valid). Matched-only view: A0 25.0, A1 30.7, A2 28.0 (A2 - A1 -2.7 [-6.8, +2.9]). The correction was applied to 428 of 464 kept items in 84 of 120 scenes (>= 2 kept items); median signed bias A0 +1.1 %, A1 -5.0 %, A2 -10.2 %.

## Predicted vs observed (FROZEN_STACK.md)

| quantity | predicted | observed v7h |
|---|---|---|
| A2 per item | about 24 % (TEST 24.2 [22.1, 25.8], pooled OOF 23.2) | 28.0 [24.2, 31.8]: 3.8 points worse than the point prediction, CI overlaps the TEST CI (24.2 to 25.8) only at its lower edge |
| A2 dish total | about 11-14 % | 16.5 [13.1, 21.3]: above the range |
| A1 per item (C1 uncorrected, TEST) | 30.7 | 30.7 (same) |
| A1 dish (TEST 16.3, OOF 18.0) | 16-18 | 15.0 |
| correction effect per item (TEST, uncorrected -> corrected) | -6.5 [-9.3, -4.6] | -2.7 [-6.7, +2.9] (not significant) |
| correction effect on dish | -5.1 [-6.7, -2.6] | +1.5 [-2.5, +6.2] (not significant, wrong sign) |
| per item < 10 % claim | not expected | NOT met (A2 CI lower end 24.2) |

Conclusion: the headline claim (per-item median < 10 %) fails clearly. The learned correction's dev gain did not replicate on v7h: it points the right way for per-item error but the CI includes 0, and it does not improve the dish total. The point estimates stay on the side of the prediction ("may help less on novel meshes"), but the dish-total miss is outside the predicted 11-14 % range. The stack does not beat the current main-path default A0 (A2 - A0 +2.3 [-4.4, +7.9] per item, +0.5 [-5.5, +6.4] dish); with these CIs no arm is distinguishable from another.

## Strata (per-item strict median, [95 % CI]; bootstrap 5 000 draws, scene-clustered)

| stratum | rows (A1) | A0 | A1 | A2 | A2 - A1 | A2 - A0 |
|---|---|---|---|---|---|---|
| bowl | 110 | 47.4 [25.4, 62.3] | 42.9 [26.6, 56.1] | 36.7 [29.1, 46.6] | -6.2 [-19.2, +6.7] | -10.7 [-26.5, +8.1] |
| plate | 204 | 21.3 [17.3, 27.1] | 27.0 [20.7, 32.0] | 25.4 [21.6, 29.3] | -1.6 [-6.5, +4.2] | +4.1 [-1.3, +8.1] |
| touching (GT item within 3 mm of another) | 201 | 23.3 [19.3, 36.0] | 27.5 [21.4, 35.1] | 28.5 [24.9, 33.3] | +1.0 [-5.5, +6.6] | +5.2 [-5.9, +9.3] |
| isolated | 113 | 27.1 [20.4, 37.2] | 34.4 [24.0, 48.1] | 25.0 [18.9, 36.6] | -9.4 [-19.8, 0.0] | -2.1 [-10.6, +8.4] |
| small (GT item <= 27.3 mL, lowest tercile) | 90 | 99.4 [56.7, 503.0] | 53.1 [38.3, 79.1] | 58.3 [38.6, 90.5] | +5.2 [-23.0, +30.6] | -41.1 [-420.9, -0.2] |
| not small | 224 | 21.3 [18.6, 27.1] | 22.7 [19.5, 30.9] | 25.0 [21.6, 28.4] | +2.2 [-4.8, +5.7] | +3.7 [-1.6, +7.0] |

Strata are secondary and exploratory (wide CIs, rows not independent). Bowl scenes are the hardest for every arm (37-47 %); small items are a near-total miss (A0 99 %: the "food" prompt with merge by name drops or merges many small items; the A2 - A0 small interval is dominated by that).

## Caveats
Synthetic scenes only; oracle names (the correction's gain on dev was not mainly the name); novel mesh pool narrow (7 meshes used, about half pork feet, sushi / rice rolls; fewer items per scene than v6: 356 GT items in 120 scenes) and all procedural generators / templates shared with the dev pool by design; correction needs >= 2 kept items (36 of 464 items in single-item scenes uncorrected); N = 120 scenes gives CIs of about +-4 to +-6 points; strict convention follows `rm_match` (close to, not identical with, `eval.honest_metric`); no real-scan validation. v7h is now spent: no re-run with changed config. Deviation from the plan text: none in the config; the freeze marker's "adapter_sha256" holds the correction checkpoint sha (no LoRA adapter exists) and its "commit" is the deployed tree 8764833e rather than the freeze commit 2bcbb5d3, as `eval.sam3_lora.freeze` requires marker commit == deployed COMMIT.


## Corrected strict table (deviation 2026-11-30, scorer bug corrected; no pipeline re-run; the original table above is kept for transparency)
Audit finding: `eval.v7_score` scored per kept item with group-sum targets (the `rm_pipeline` / `honest_metric` "group_u100" convention), so a merged blob counted once against the SUM of its GT items (errors cancel) and merged-away GT items produced no row. That flatters A0 (merge by name): 229 rows for A0 against 314 for A1/A2, with 355 scored GT items in each. The canonical strict metric (`eval.honest_metric`, one row per scored GT item, an item covered by a blob that went to another member = missed = 100 %) is re-scored from the stored run JSONs by `pipeline/eval/v7_rescore_strict.py` (blob member pick = largest GT volume, the no-`ov` proxy used for `rmlearn`; A2 volumes = frozen correction output). 355 rows per arm (the 0.55 mL GT item in s008010 is unscored by rm_match in every arm), same scene draws (seed 0, 10 000). Raw: `run/scores_strict_per_gt.json`.

| arm | per-item strict, one row per GT item (355) | own item | merged away (blob) | missed other |
|---|---|---|---|---|
| A0 "food", merge by name | 96.1 [64.1, 100.0] | 64.2 % (of which 21.7 % share a blob with another GT item) | 35.5 % | 0.3 % |
| A1 "single food item", merge none | 39.5 [32.1, 47.9] | 88.5 % (10.7 % blob owner) | 11.5 % | 0 |
| A2 frozen stack | 32.0 [27.4, 37.9] | 88.5 % | 11.5 % | 0 |
| A2 - A1 | -7.6 [-13.5, -1.2] | | | |
| A2 - A0 | -64.2 [-70.4, -33.4] | | | |

Dish total is unchanged (audited: GT total identical across arms, all arms sum every kept item volume per scene, A2 sums the corrected volumes where the gate applies, 120 scenes, checked against the JSONs): A0 15.9, A1 15.0, A2 16.5 (table above). Dish total is merge-insensitive, which is why A0 looks fine there.

Effect on the conclusion: the primary claim (A2 vs the prediction of about 24 % per item, dish 11-14 %; < 10 % fails) is unchanged in direction; A2 per item is 32.0, worse than the 24 % prediction. The A0 comparison flips: under the canonical strict metric A0 is far worse than A1 and A2 (96 % vs 40 % / 32 %), because name-merging discards 35 % of GT items, and the paired A2 - A1 correction effect becomes significant (-7.6 [-13.5, -1.2]) on the per-GT-item scale. "The stack does not beat the main-path default A0" in the original conclusion is an artifact of the group-sum convention and should not be cited; the dish total (A0 15.9 vs A2 16.5) remains a tie. Strata and the matched-only view above were computed with the group-sum scorer and were not re-scored.
