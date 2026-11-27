# Learned volume correction trained on the real `run_meal` output (plated scenes)

PLATED_RESEARCH.md proposals 1, 3, 6 and 7 together: a gradient-boosted correction of the volume that `foodscan.run_meal` reports, trained on `run_meal`'s own output (not on the oracle evaluation harness), at three levels (item, food class on the dish, dish total), with a calibrated uncertainty for every prediction and a selective-prediction rule; scored once on a freshly generated held-out scene set. Everything below is synthetic (physics-settled scenes, simulated lidar noise and pose drift). No number here says anything about real scans.

All tables: `results/error_budget/runmeal_learned/TABLES.md` (generated, complete, 2,700 lines) and the CSV / JSON next to it. Cluster copies: `$PROJ/resume_rmlearn/out/` (small tables, checkpoints), `scratch .../rmlearn/runs` (one JSON per run_meal run), `scratch .../rmlearn/fresh` (the new scenes).

## 0. Answer

Primary condition = SAM 3 masks (what a phone scan has): the model is trained on `run_meal` runs with SAM 3 masks of 820 training scenes and scored on SAM 3 `run_meal` runs of unseen scenes whose meshes were never used for training.

| set (SAM 3 masks, run_meal as it is at the snapshot) | scenes | scored items | run_meal median APE | + learned correction | paired change [95 % CI, scene-clustered] |
|---|---|---|---|---|---|
| **fresh held-out (seed 3, 3000+; test + novel pools)** | 89 | 245 | 25.2 % | **17.2 % [14.2, 20.9]** | -8.0 pp [-14.6, -3.0] |
| fresh, test-pool meshes | 60 | 164 | 30.0 % | 17.1 % [14.2, 22.4] | -13.0 pp [-19.7, -3.7] |
| fresh, novel-category meshes | 29 | 81 | 20.8 % | 17.2 % [11.4, 21.7] | -3.6 pp [-12.1, +1.8] (not significant) |
| v4 test (not pristine, one look) | 50 | 160 | 34.5 % | 19.0 % [13.4, 21.2] | -15.5 pp [-23.4, -4.8] |
| v4 novel (not pristine, one look) | 30 | 96 | 27.4 % | 17.1 % [14.5, 19.0] | -10.3 pp [-30.8, -2.5] |

Findings in order of importance:

1. The correction trained on real `run_meal` output works on a fresh set: per-item median APE 25.2 -> 17.2 % (fresh), 34.5 -> 19.0 % (v4 test, comparable to the harness-trained model's 14.7 % [11.8, 18.5] measured with GT masks, GT dish and GT item definitions: the CIs overlap, the point estimate is 4 pp worse and it is the real pipeline). Signed bias goes from -11 % to +2 % (fresh). Mean APE falls from 106 % to 30 % because leafy items (GT = solid volume of a 0.6 mm cloth sheet, run_meal reports the envelope: +1,055 % median error) are brought to 22 % by the kind-conditional correction.
2. **Most of the gain needs the item name.** Without any name / kind information the held-out gain is not significant (fresh 25.2 -> 23.9 %, -1.4 pp [-7.9, +3.6]; v4 test 34.5 -> 27.4 %, -7.1 [-14.1, +3.4]); on the training pool it is -0.9 pp [-2.9, +0.7] with SAM masks. The name used is the one `run_meal` carries (in this benchmark the oracle food names, which were also the SAM 3 prompts); a predicted name was not tested (section 3). Do not read the 17 % as a name-free result.
3. **Dish total and per-class**: summing the corrected items gives dish-total median APE 11.4 -> 9.6 % on fresh (-1.8 pp [-5.9, +1.3], not significant; run_meal's dish total is already good on this set) and 16.2 -> 16.2 % on v4 test (the dedicated scene model: 10.4 % fresh, 12.2 % v4 test, also not significant, CIs include 0). Per food class on the dish the sum of corrected items is the best estimator: 27.0 -> 16.3 % on fresh (-10.7 pp [-16.3, -3.3]); the dedicated class model is worse (22.6 %). On the training pool (658 scenes) the dish-total correction is significant (17.6 -> 11.4 %, -6.2 pp [-7.5, -4.6]); on the small held-out sets it is not. So the claim "dish total improves" holds out-of-fold, not yet on a held-out set.
4. Uncertainty works as a flag, not as a rescue: calibrated 80 % intervals cover 86 % of fresh items (over-covered), 84 % on v4 test, 79 % on v4 novel; flagging the 22 % widest items (frozen threshold) leaves a median APE of 16.4 % on the kept items vs 20.7 % for run_meal on the same items. At 80 % coverage ranked within the set the kept-item error is 16.6 % (run_meal 20.9 %).
5. Safety: single-item scans are bit-identical with the correction enabled (MF3D held-out 63: 3.37 %, NV-3D clean 99: 2.17 %, NV-3D drifted test half 41: 4.81 %; 0 of 203 scans changed, 0 of them have 2 or more kept items).
6. The remaining item error is mostly the split of the dish between items, not the total: with every scene's items rescaled to the exact GT total the learned error would be 11.6 % (fresh) / 12.5 % (v4 test) (diagnostic with GT, section 7); the GT-shape ceiling of the amodal-scene study is 8.6 %.

## 1. What was built

Code (all new, nothing under `pipeline/foodscan/` touched; `pipeline/synth_learn/`):

| file | role |
|---|---|
| `rm_features.py` | per-item / per-scene features from a `run_meal` result (+ `lift.npz` for neighbour contact); aggregates for the class and dish level; `pipeline_fingerprint()` |
| `rm_match.py` | matches `run_meal` items to GT items (targets, merged / dropped / orphan items) |
| `rm_data.py`, `rm_model.py`, `rm_eval.py`, `rm_pipeline.py`, `rm_report.py` | tables, gradient boosting + conformal calibration, metrics, stages `table / select / freeze / score / transfer / retrain`, report |
| `rm_apply.py`, `apply.py` | frozen-checkpoint post-processor over a result JSON (`python -m synth_learn.apply --ckpt model_sam.pkl result.json`) |
| `rm_safety.py`, `heldout_check.py` | single-item safety check; leakage / provenance assertions for the fresh set |
| `tests/test_rm.py` | 7 tests (features, calibration, checkpoint round trip, gate, version refusal, matching with drift, leakage check); whole `synth_learn/tests` = 33 passed on the cluster |
| `pipeline/eval/runmeal_learned_run.py` | the real `run_meal` (no flags) on scenes with GT match, GT masks or SAM 3 masks, one result JSON per scene |
| `scripts/bouchet/runmeal_learned_*` | generation of the fresh scenes, run arrays (work stealing), stage jobs, chain submission |

Cluster chain (job ids; `CHAIN_JOBS.txt`): generation 33051919-22; run_meal SAM 3 33054001/03/04/05, GT masks 33054006; check 33054460; fresh runs 33054464-67; table 33054468; select sam 33054470, gt 33054471; transfer 33054472; freeze 33054473; score 33054474; safety 33054475; report 33054476. Code snapshot (once, at the start): `$PROJ/resume_rmlearn/code/`, commit `ae3401074514f9a099dc35984e8ddc05a50d4b5e` plus the dirty tree of that moment (`SNAPSHOT.txt`: 9 modified, 14 untracked entries, including other agents' uncommitted edits to `foodscan/labels.py`, `partition.py`, `run_meal.py`; their defaults are unchanged: `partition=columns`, `merge=name`). `foodscan` sha256 of that snapshot: `199c925f1654...`; every training and held-out result carries it.

## 2. Data

Training pool = the 726 scenes of the earlier learned model's pool (v3 train 240; generated seed 2, indices 2000-2599: 486 train fold) plus its validation fold (v3 val 30, generated val fold 64) = **820 scenes**, all with asset-disjointness to the test and novel pools (`check_scenes`: 0 violations on 486 + 64 generated scenes; v3 pools were checked by the earlier agent). run_meal was run on every scene twice: SAM 3 masks (condition `sam`, primary) and GT instance masks (`gt`). 0 of 1,978 runs failed. 35-55 s per scene (SAM 3 included) on one GPU task.

| | scenes | kept items | scored items (covering >= 1 scored GT item) | orphan items (cover no GT item) | merged items (>= 2 GT items) | scored GT items | GT items with no kept item |
|---|---|---|---|---|---|---|---|
| train, SAM 3 | 820 | 2,622 | 2,598 | 24 | 101 | 2,729 | 29 (5 dropped < 50 points, 24 no lifted points) |
| train, GT masks | 820 | 2,632 | 2,614 | 18 | 81 | 2,729 | 34 (23 dropped, 11 no lifted points) |
| fresh test pool, SAM 3 | 60 | 167 | 164 | 3 | 13 | 178 | 1 |
| fresh novel pool, SAM 3 | 29 | 83 | 81 | 2 | 7 | 88 | 0 |
| v4 test, SAM 3 | 50 | 164 | 160 | 4 | 13 | 182 | 9 |
| v4 novel, SAM 3 | 30 | 98 | 96 | 2 | 5 | 101 | 0 |

"Scored GT item" = shipped GT volume > 1 mL and on the dish. Training rows are the kept items of scans with >= 2 kept items (the gate): 2,460 rows, 2,436 with a target, 658 scenes (SAM); 2,471 / 2,453 / 659 (GT masks). Merged items stay in the data with target = sum of the GT items they cover and `n_gt` recorded; orphans stay in the item table (they enter dish totals and class sums) but have no target.

Matching (`rm_match.py`, uses GT only for targets and evaluation): with GT masks the lift label is the GT id (exact, merged same-name instances belong to the survivor). With SAM masks the fused food points are registered to the GT frame by rigid trimmed ICP (the fused cloud is 1-2 cm off GT, which is why the old nearest-point majority rule fails), each is given the GT item of the nearest GT point within 5 mm, and a GT item belongs to the pipeline label with the highest IoU of the two point sets (a large item covering a small one does not steal it). An earlier plurality rule was tried on one smoke scene and replaced before any bulk run.

**Fresh held-out set**: `synth.batch --preset hard --physics mpm`, 24 views, spp 64 (identical generator and scan simulation as v3, v4 and the pool), **seed 3, scene indices 3000-3089**: 3000-3059 from the TEST pool (10 meshes), 3060-3089 from the NOVEL pool (8 meshes of 5 held-out categories). `heldout_check` asserts in code, and the chain aborts on violation: pools pairwise disjoint (`assert_disjoint`), every food mesh in the right held-out pool and in no train / val pool, `provenance.seed == 3`, `scene_index >= 3000`: 0 violations on 60 + 29 scenes (181 + 88 items). 89 of the 90 scenes exist: the last scene of block 7 (novel) was lost because I cancelled its generation array to unblock the dependency chain while it was still rendering; it is independent of any result. The meshes of the test and novel pools are the ones v3 test / v4 used (a different seed, scene layout, dishes, textures, lighting, noise and drift); the claim is "new scenes of held-out meshes", not "new objects".

## 3. Features and label information

119 features per item (108 without name information), all computed from the `run_meal` result and its `lift.npz`, no simulator input:
- per item as `run_meal` reports it: reported volume (the base), envelope (plane-closed) volume, carved volume, shell-model carve volume, hidden-volume term, interface area, hull features (visual-hull fill, aspect, contact ratio, convexity, size), `fill_ratio`, footprint, p95 and max height, point count, label margin, vote agreement, mask score, support lift (dish height under the item), mask / view statistics;
- scene (broadcast to items): σ̂ and carve margin, whether the carve was used, view policy (stride, confidence gate, angular step, n views), plane tilt, pose-refinement acceptance and its held-out gains / residuals, dish-surface status (fitted / revolution bowl / fallback, scale, band points), lift agreement, number of items, dropped items, merged fragments;
- from `lift.npz` (same function in training and at apply time): contact with neighbours (share of points within 3 mm of another item, number of neighbours, neighbour volume, height relative to the highest neighbour), view coverage (mean votes, share seen >= 3 times), position (distance from the food centroid, extent), volume share and rank in the scene, same-name items, number of fragments merged into the item;
- derived: carve / envelope, hidden fraction, fill, mean height, peak ratio.

**Label information used**: the item `name` and its `kind` (pieces / pile / single / solid / puree / liquid / topping / leaf, `density_table.infer_kind(name)`) as `run_meal` carries them, one-hot `kind_*`, plus the three columns computed from the kind (`envelope_ratio`, `volume_solid_est_ml`, `mass_volume_ml`); the name's text is never used. In this benchmark the names are the oracle food names, and they were also the SAM 3 prompts (so SAM 3 segments with the right vocabulary). No predicted-name run was made (no VLM server on the cluster during this work): the effect of wrong names is unmeasured. **No-name ablation**: the same protocol with those 11 columns removed (every other feature kept); each frozen checkpoint holds both models. GT is never an input: GT volume, GT kind, asset id, GT contact (`stacked`) and the GT dish (`container`) are used for targets and subset labels only.

## 4. Protocol (fixed before the first held-out number; `rm_pipeline.py` docstring and `PROTO`)

Model: `HistGradientBoostingRegressor` on y = log(GT target / run_meal volume) (base floored at 1 mL, y clipped to +-3), point model plus q10 / q90 heads. Selection on the training pool only: 5 folds disjoint in scenes AND mesh assets (`synth_learn.data.make_folds` strict; about 57 % of the pool trains in a fold), grid of 54 configurations (loss squared / absolute, depth 2-4, 100-300 trees, min leaf 10-40), minimum out-of-fold median APE, ties within 0.2 pp go to the smaller model. Dish-total and class models: scene-grouped folds (assets cannot be separated at scene level; stated), grid of 16. Interval calibration: split-conformal quantile regression (CQR) at 80 % on the out-of-fold predictions. Flag: calibrated log width above the 80 %-keep quantile of the out-of-fold widths (frozen). Gate: scans with >= 2 kept items. Primary condition: SAM 3 if >= 85 % of the training scenes have a SAM run (met: 100 %). Freeze (`FROZEN.json`, `frozen.ok`, sha256 of the checkpoints), then each held-out set scored once through `claim_look` (`score/looks.log`).

Selected (SAM): item `squared_error`, lr 0.05, 200 trees, depth 4, min leaf 20; dish total `absolute_error`, 60 trees, depth 3, leaf 25; class `absolute_error`, 120 trees, depth 3, leaf 10. Checkpoints: `frozen/model_sam.pkl` sha256 `8c96886144cc644afb0b8b9e9c80dd8a02beb6407bf7fb1242cd3396c71c1dd4`, `model_gt.pkl` `2154997287e7581b93ac75dc9ec59e767e0ee03e15d0efa12770c32d6d0bf6f1` (3.7 MB each, one pickle holds item, item-no-name, class, class-no-name, scene, scene-no-name models).

## 5. Training pool, out-of-fold (SAM 3 masks, strict scene + asset folds)

Per item (2,436 items, 658 scenes):

| estimator | median APE % [95 % CI] | signed bias % | mean APE % | p90 | <5 / <10 / <20 % | paired change in median [CI] |
|---|---|---|---|---|---|---|
| run_meal | 29.8 [28.2, 31.8] | -6.2 | 102.6 | 120 | 10 / 20 / 37 | |
| constant bias shift | 32.1 [29.5, 33.9] | -1.5 | 107.2 | 131 | 11 / 20 / 37 | +2.4 pp [+1.0, +2.9] |
| **learned** | **20.9 [19.8, 21.9]** | -3.1 | 30.5 | 62 | 13 / 26 / 48 | **-8.9 pp [-10.8, -7.4]** |
| learned, no name information | 28.8 [27.5, 30.2] | -7.1 | 57.2 | 84 | 10 / 19 / 37 | -0.9 pp [-2.9, +0.7] |

With unmatched GT items counted as 100 % error (2,463 items): 30.3 -> 21.1 % (-9.2 pp [-11.0, -7.6]). GT-mask runs give the same picture (29.2 -> 19.7 %, no-name 22.7 %).

Subsets (median APE, run_meal -> learned): isolated 33.9 -> 19.3; stacked 29.2 -> 21.3; plate 28.2 -> 20.0; bowl 35.0 -> 22.9; small 47.4 -> 24.5; mid 25.6 -> 19.9; large 24.5 -> 17.5; merged items 32.0 -> 21.1; topping 61.3 -> 21.7; puree 45.5 -> 24.5; leaf 854 -> 24.2; pile 22.1 -> 18.7; solid 31.1 -> 29.3; single 32.2 -> 32.1.

Learning curve (out-of-fold median APE, share of the training scenes, mean of 3 subsamples; training rows per fold in brackets): 10 % [142] 31.3; 20 % [284] 26.6; 35 % [497] 23.4; 50 % [711] 22.5; 75 % [1,066] 21.6; 100 % [1,422] 20.9. The curve is still falling about 0.7 pp per 25 % more scenes; more scenes would help a little (a 10x extrapolation is not claimed).

Calibration of the 80 % interval: raw q10 / q90 heads cover 69.0 % out-of-fold (the previous model: 58-66 %); after CQR 79.5 % (in-sample Q), and calibrating on half of the scenes and testing on the other half gives 80.1 % (min 78.0, max 83.3 over 20 splits). By subset the calibrated coverage is 73-86 % (52 % for the 25 `single`-kind items; leaf 73 %, isolated 76 %, puree 74 %, solid 74 %). Dish total 80.2 %, class 79.7 %.

Dish total, out-of-fold (658 scenes): run_meal 17.6 [16.1, 19.2]; sum of corrected items 13.3 [12.1, 14.6]; scene model **11.4 [10.4, 13.1]** (-6.2 pp [-7.5, -4.6]); scene model without name 12.9. Per food class on the dish (2,005 classes): run_meal 29.7; sum of corrected items **20.4** (-9.3 pp [-11.7, -7.8]); class model 22.3; no-name class model 24.6.

Selective prediction, out-of-fold (item median APE on the kept items): coverage 100 % 20.9; 90 % 19.7; 80 % 18.3; 70 % 17.3; 50 % 15.8 (run_meal on the same items 29.8 / 27.0 / 23.8 / 21.8 / 19.0; an oracle that keeps the lowest true errors would reach 18.6 / 16.3 / 13.9 / 9.7; random keeps 21 %). The width is informative but far from the oracle.

Transfer between mask sources (out-of-fold, same folds; median APE of the learned item volume; run_meal uncorrected 29.8 on SAM runs, 29.2 on GT-mask runs): trained on SAM -> SAM 19.7, -> GT 19.0; trained on GT masks -> SAM 20.7, -> GT 19.1; trained on both -> SAM 19.9, -> GT 19.1. A model trained on GT-mask runs costs about 1 pp on SAM runs (transfer is good); SAM 3 inference was cheap enough (the 900 train / v4 scenes took about 30 minutes on about 20 GPU tasks) to train on it directly. Note that the transfer stage fits on the columns common to both conditions and gets 19.7 % for SAM -> SAM where `select` (all 119 SAM columns, same spec, same folds) gets 20.9 %: 1.2 pp is the size of the model-to-model variation under a change of the feature list, so differences of about 1 pp between rows of this table are not resolved.

## 6. Held-out sets (each scored once; looks.log)

### 6.1 Fresh set (89 scenes: 60 test-pool + 29 novel-pool, SAM 3 masks, SAM-trained model)

Per item (245 scored items; 20 are merged items scored against the summed GT; run_meal reports the volume, the correction is applied in the 69 scenes with >= 2 kept items):

| estimator | median APE % [95 % CI] | signed bias % | mean APE % | p90 | <5 / <10 / <20 % | paired change in median [CI] |
|---|---|---|---|---|---|---|
| run_meal | 25.2 [20.4, 31.9] | -11.1 | 106.1 | 137.9 | 12 / 20 / 42 | |
| **+ learned** | **17.2 [14.2, 20.9]** | +1.6 | 29.6 | 55.1 | 16 / 33 / 55 | **-8.0 pp [-14.6, -3.0]** |
| learned, no name information | 23.9 [19.8, 27.7] | -3.5 | 49.8 | 74.1 | 13 / 27 / 43 | -1.4 pp [-7.9, +3.6] |
| diagnostic: learned, each scene's items rescaled to the GT total | 11.6 [10.0, 16.8] | +1.2 | 29.1 | 59.9 | 29 / 43 / 64 | |

Unmatched GT items counted as 100 % error (one GT item has no kept item; 246 items): 25.9 -> 17.2 % (-8.6 pp [-14.7, -3.0]). Pools: test-pool scenes 30.0 -> 17.1 % (164 items), novel-pool scenes 20.8 -> 17.2 % (81 items; change -3.6 pp [-12.1, +1.8]). Secondary conditions (same frozen models, one look): SAM-trained model on GT-mask runs 25.9 -> 17.4 % [14.8, 20.3]; GT-trained model on GT-mask runs 25.9 -> 15.6 % [13.6, 19.8]; GT-trained model on SAM runs 25.2 -> 17.9 % [14.4, 21.9].

Subsets (median APE, run_meal -> learned; signed bias in brackets for the learned): isolated 19.3 -> 13.2 (-0.7), stacked 29.3 -> 19.5 (+2.7), plate 22.1 -> 15.5, bowl 32.6 -> 20.9, single GT item 24.7 -> 16.3, merged 30.2 -> 25.8, small 47.0 -> 25.1 (+21.1, still over-counted), mid 23.2 -> 17.4, large 15.7 -> 11.1, leaf 1,055 -> 22.0 (solid GT; the envelope is the unit run_meal reports), topping 44.0 -> 17.2, puree 25.6 -> 18.2, liquid 30.7 -> 13.6, pieces 20.0 -> 11.3, pile 21.0 -> 17.4, single 21.7 -> 19.4, solid 27.0 -> 25.6 (n = 11).

Per food class on the dish (225 classes present; the 3 GT classes missing from the pipeline are added at estimate 0 in the "all" row): run_meal 27.0 [19.5, 32.8]; sum of corrected items **16.3 [13.9, 20.6]** (-10.7 pp [-16.3, -3.3]); class model 22.6 [18.8, 25.2] (-4.4 [-9.0, +2.3]); no-name class model 22.7. All 228 classes: 27.5 -> 16.4 / 22.9.

Dish total (89 scenes): run_meal 11.4 [8.9, 15.5] (bias -5.7); sum of corrected items 9.6 [7.2, 13.5] (-1.8 pp [-5.9, +1.3]); scene model 10.4 [7.8, 13.4] (-1.0 [-5.0, +1.3], bias +0.3); scene model without name 10.5. None of the dish-total changes is significant on this set.

Uncertainty: calibrated 80 % interval covers 86.2 % of the corrected items (over-covered; 225 items in the corrected scenes), by kind 64-97 % (leaf 64 %, n = 14); class 78.5 %, dish total 81.2 %. Flag rule (frozen threshold, log width 1.359): 21.8 % of the items flagged; kept items median APE 16.4 % (run_meal on the same kept items 20.7 %). Selective prediction ranked inside the set, median APE on the kept items (run_meal on the same items): coverage 100 % 18.7 (28.7); 90 % 17.5 (23.7); 80 % 16.6 (20.9); 70 % 16.0 (20.1); 50 % 13.5 (17.0). (These are items in corrected scenes only, so 18.7 differs from the 17.2 above, which also includes items of single-item scenes where nothing is applied.)

### 6.2 v4 test (50 scenes, not pristine: shares its 10 test meshes with the fresh test pool and was used in earlier diagnostics; scored once with the frozen model)

Items 160: run_meal 34.5 [22.8, 42.4] -> learned **19.0 [13.4, 21.2]** (-15.5 pp [-23.4, -4.8]), bias -8.5 -> -0.9, mean 132 -> 42, <5 / <10 / <20 %: 12 / 22 / 38 -> 20 / 32 / 55; no name 27.4 (-7.1 [-14.1, +3.4]); unmatched as 100 % error (169 items) 37.3 -> 19.5; rescaled-to-GT-total diagnostic 12.5. Classes (150): 35.0 -> 19.0 (sum of corrected items), class model 22.6. Dish total: run_meal 16.2, sum of corrected items 16.2, scene model 12.2 [9.1, 21.3] (-4.1 pp [-7.8, +1.7]). Interval coverage item 84.4 %, class 84.7 %, dish total 86.5 %; flagged 25.9 %; kept-item median 17.8 % (run_meal 22.4 %). The earlier PLATED_RUNMEAL.md quotes 39.3 % / scene total 19.1 % for run_meal on v4; the 34.5 % here is the current snapshot with SAM 3 masks and this item definition (matched GT-to-item rule above), not a re-measurement of that table.

### 6.3 v4 novel (30 scenes, category-disjoint meshes, not pristine, scored once)

Items 96: 27.4 [19.1, 49.3] -> **17.1 [14.5, 19.0]** (-10.3 pp [-30.8, -2.5]); no name 28.0. Classes 30.3 -> 17.2 (sum of corrected items; class model 21.8); dish total 16.6 -> scene model 19.8 [8.3, 28.0] (+3.2 pp [-6.8, +8.7], worse, not significant), sum of corrected items 16.8. Coverage item 78.9 %; flagged 17.8 %.

### 6.4 Looks

`score/looks.log`: fresh, v4test, v4novel, one look each, 2026-11-11 23:39-23:44, frozen models sha256 as above; every (model condition, run_meal condition) pair was written in that one look. Disclosure: before the freeze, two development runs of the pipeline code (`dev/`, `dev2/` on the cluster) were scored on v4 test and v4 novel with models trained on a partial pool (239 scenes, GT-mask runs only) to debug the scoring code (first v4 test 14 scenes and v4 novel 15 scenes with the partial run_meal tables, then all 50 + 30 scenes of both conditions with the same partial model). I read those numbers (same direction as the final ones: roughly 30-34 % -> 14-18 %). Nothing was changed because of them (the only changes afterwards were crash fixes in the training code and a wider selection grid, motivated by training-pool out-of-fold results). The fresh set was never scored before the frozen look.

## 7. What the remaining gap is made of (fresh, SAM 3; diagnostics, not additive)

- Run_meal volume: 25.2 % (v4 test 34.5 %); learned: 17.2 % (19.0 %); harness-trained model on harness features (GT masks, GT dish, GT item definitions): 14.7 % on v4 [11.8, 18.5]; GT-shape ceiling (GT shapes at GT pose through the amodal-scene study): 8.6 %.
- Split of the dish between items: with each scene's items rescaled to the exact GT total the learned error falls from 17.2 to 11.6 % (fresh) and 19.0 to 12.5 % (v4 test): about 5.6-6.5 pp is how the dish total is divided among items (stacked items 19.5 % vs isolated 13.2 %; merged items 25.8 %; small items 25.1 % with +21 % bias), the rest (11.6 %) is item-level shape and hidden-volume error, 3 pp above the 8.6 % ceiling (the ceiling is for 75 GT-shape items, other items and sensor effects included here).
- Dish total error is 9.6-11.4 % (fresh), 16 % (v4); the item correction does not beat it significantly on held-out sets.
- Kinds that remain worst after correction: solid 25.6 % (n = 11), small items (25 %, over-counted +21 %), merged same-name items (26 %), leaf (22 %, definition-limited: solid GT vs envelope reported).
- Items lost to the pipeline: 1 of 266 scored GT items on fresh (no lifted points), 2 / 9 on v4 (dropped / no lift); run_meal merges 20 of 245 fresh items (against the summed GT they are 25.8 % off).
- Name information is worth about 7 pp of median error on fresh (17.2 % with names, 23.9 % without; the no-name model gains only 1.4 pp over run_meal, not significant); a wrong name in a real scan would cost part of it (unmeasured).

## 8. Single-item safety

Gate: the correction is applied only to results with >= 2 kept items; every other result is returned unchanged (`learned_applied` false, `volume_learned_ml == volume_ml`). `rm_safety` applies the SAM checkpoint to the stored run_meal results of the single-item sets (GT masks, oracle name; `$PROJ/resume_plated/out/reg_code_final3`): MF3D held-out 63: median APE 3.37 % with and without; NV-3D clean 99: 2.17 %; NV-3D drifted test half 41: 4.81 %; 0 scans changed, 0 scans with 2 or more kept items (`safety/safety.json`, `safety_scans.csv`). Limit: these sets were run with GT masks and a single oracle name; with SAM 3 masks a single dish item may be split into two kept items, and then the gate would open (not measured; a contact gate on top, `contact_frac > 0` for an item, would need that run).

## 9. Integration (opt-in, not wired) and retraining

Post-processor: `python -m synth_learn.apply --ckpt frozen/model_sam.pkl result.json [--scan-dir SCAN_DIR] [--out corrected.json] [--flag-keep 0.8] [--force]`. It adds to each item `volume_learned_ml`, `volume_learned_q10_ml` / `_q90_ml`, `learned_flag_uncertain`, `learned_applied`, and a `learned` block (corrected dish total and per-class totals with intervals, checkpoint, pipeline version); `volume_ml`, mass and kcal are never edited. `--scan-dir` supplies `lift.npz` (written by `run_meal` next to the scan) for the contact features; without it a warning is printed and those inputs are NaN. The checkpoint records the commit (`ae3401074514...`) and the sha256 of the foodscan sources it was trained against; a result whose `pipeline_version` (or, absent that, the importable `foodscan`) differs is refused with exit 2 unless `--force` (tested). With the foodscan of the laptop worktree today the call is refused: run_meal changed after the snapshot.

Call-site change for `pipeline/foodscan/run_meal.py` once the file is free (`--learned-volume CKPT`):
```python
# in main(): after the other add_argument calls
ap.add_argument("--learned-volume", default=None, metavar="CKPT",
                help="opt-in learned volume correction (synth_learn.apply): adds volume_learned_ml, interval and uncertainty flag per item, class and dish total; volume_ml is not edited; only scans with >= 2 kept items")
ap.add_argument("--learned-force", action="store_true", help="apply a checkpoint trained against another pipeline version")
# after `res = run(...)` and before `text = json.dumps(res, indent=1)`:
if args.learned_volume:
    from synth_learn.apply import apply_result      # pipeline/ is on the path under `python -m foodscan.run_meal`
    res = apply_result(res, args.learned_volume, scan_dir=args.scan_dir, force=args.learned_force)
```
and, in `_run`'s return dict, `"pipeline_version": <sha256 of foodscan/*.py>` (`synth_learn.rm_features.pipeline_fingerprint()`), so a stored result carries its version.

Retraining after the defaults of `run_meal` change (another agent is editing partition and merging): one command after the runs exist,
`python -m synth_learn.rm_pipeline retrain --runs RUNS_ROOT --out DIR --commit COMMIT` (table, select for both conditions, freeze; then `score` once on a new fresh set), where the runs come from `sbatch --export=ALL,COND=sam,LIST=trainval.txt --array=0-15 scripts/bouchet/runmeal_learned_run.sbatch` (and `COND=gt`); the whole chain is `scripts/bouchet/runmeal_learned_chain.sh`. Cost of a retrain: run_meal on 820 scenes, 35-55 s each (SAM 3 included; about 30 minutes of wall time on about 20 GPU tasks, roughly 10 GPU-hours); table, selection and freeze about 25 minutes on CPU.

## 10. Caveats, unverified

- Synthetic only: the sensor model, the 46 % procedural items (soft pieces, toppings, leaves from the same generators in every split) and the dishes are shared by train and test; the novel pool shares generators for its procedural items. Nothing is shown on real plates.
- The names are oracle names (and SAM prompts). A predicted-name run (VLM) was not made; the no-name ablation bounds the loss (fresh: gain 8.0 pp with names, 1.4 pp without) but is not the same as wrong names.
- The `run_meal` snapshot is the committed HEAD plus other agents' uncommitted edits of that moment; the 25.2 / 34.5 % baselines are that code with the matching rule above, not the numbers of PLATED_RUNMEAL.md.
- Scene-level and class-level folds are scene-grouped, not asset-disjoint; the fresh set (test-pool meshes) is the asset-disjoint check, where those models did not beat the sum of corrected items nor, for the dish total, run_meal (v4 novel: +3.2 pp, not significant).
- Held-out intervals are conservative on fresh (86 % item coverage for a nominal 80 %) and 79 % on v4 novel; coverage varies by kind (leaf 64-73 %, single-kind 52 % on 25 training items).
- 89 of the 90 planned fresh scenes (see section 2). With 245 items / 89 scenes the fresh CIs are wide (+-3 pp); the novel pool alone (81 items) shows no significant gain (-3.6 pp [-12.1, +1.8]); the gain on the test pool (164 items) is -13.0 pp [-19.7, -3.7].
- The 8.6 % ceiling and the 14.7 % harness number come from other studies (README of amodal_scene, synth_learn/final_run); they are quoted, not re-measured here.
- Transfer between GT-mask and SAM runs is measured on the training pool out-of-fold, not on the held-out sets (which do contain the cross conditions as secondary rows in TABLES.md).

## 11. Pull the tables

`rsync -rt --no-perms --include='model_*.pkl' --exclude='*.pkl' --exclude='.table.lock' bouchet:project_cpsc4900/cpsc4900_njl36/resume_rmlearn/out/ results/error_budget/runmeal_learned/` (already pulled). Contents: `TABLES.md`, `tables/counts_*.csv`, `sel/sel_{sam,gt}/` (grids, out-of-fold tables, calibration, learning curve, selection.json), `transfer/`, `frozen/` (FROZEN.json, checkpoints), `score/<set>/model_*__runmeal_*/` (items, classes, scene_total, selective, summary, per-item predictions), `safety/`, `CHAIN_JOBS.txt`, `SNAPSHOT.txt`.
