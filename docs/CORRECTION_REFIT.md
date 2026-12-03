# Correction refit (corrfit)

Status: in progress. Section A is the pre-registration of the SAM 3D feature arm (written before any SAM 3D feature was scored).
Results sections are appended below it after the runs. Code: `pipeline/eval/corrfit_{run,collect,fit,cond}.py` (+ `corrfit_sam3d.py` for section A).

## A. Pre-registration: SAM 3D outputs as FEATURES of the learned volume correction (declared 2026-12-03, before scoring)

Background: SAM 3D as the volume is a documented negative (`results/sam3d_plated/RESULTS.md`, +11.8 pp on TEST GT). The pre-registered
"S3" use (features of a learned correction, `results/sam3d_plated/PREREG.md`) was never run.

**Hypothesis H_S3.** Adding per-item SAM 3D shape evidence (volume estimates, ratio to the carve volume, view quality) to the feature set
of the learned log(true/geometric) correction lowers per-item APE, because SAM 3D carries shape prior information (underside, concavity)
that the 119 pipeline features lack. Null: it does not.

**Data (Stage A).** The old sam3_lora dev scenes only: `results/sam3d_plated/features/features_{gt,sam}.csv` (167 scenes; GT-mask arm 517 items,
SAM-mask arm 660 items; sets gtrain / v3train / v3val / gval). These are NOT the MetaFood3D plated benchmark and NOT nightgen, and this scene
family overlaps the pool on which `stack_sam_v2` was trained, so the old frozen model is not scored here. Nothing from DEV-40 / TEST-29 /
nightgen is used in Stage A.

**Added columns (exact).** Three groups, all from the CSV, nothing else:
* G_abs: `log(sam_single_flat_ml)`, `log(sam_single_table_ml)`, `log(sam_cons_flat_ml)`, `log(sam_cons_table_ml)` (log of volume + 1 mL; NaN stays NaN).
* G_ratio: `log(ratio_single_flat)`, `log(ratio_cons_flat)`, `log(ratio_cons_table)` (ratio = SAM 3D volume / carve volume `s0_ml`; clipped to [1e-3, 1e3] before the log).
* G_qual: `view_spread`, `sam_share`, `icp_resid_mm_med`, `ext_scale_med`, `n_views`.
Items without a SAM 3D volume keep NaN in all of these (HistGradientBoosting handles NaN natively; the same items are in both arms of the comparison).

**Base features (without arm).** The 119 `rm_features` columns the frozen stack uses, recomputed from the stored S0 run JSONs of the SAM 3D study
(`$PROJ/resume_s3dplated/out/{gt,sam}/s0`, the shipped run_meal B, learned correction not applied to the features), via `corrfit_run.build_rows`
(same code as the nightgen runs). Target y = log(target_ml / s0_ml) clipped to +-3 (as the stack). Items with target_ml <= 1 mL excluded.

**Model families.** Primary: `frozen_recipe_refit` (the stack_sam_v2 HGB spec: lr 0.05, 200 iterations, depth 4, leaf 10, l2 1) on the 119 features,
with vs without the added columns. Secondary (reported, not decisive): `small_gbm` (18 physical features) with vs without; `bias_kind`/`bias_global` as references.

**Split / folds.** Grouped CV by SCENE (a scene never straddles train and test), 5 folds, 3 repeats (seeds 0, 1, 2); the with and without models see the same
folds and the same items; per-repeat out-of-fold predictions are averaged in APE space after scoring (each repeat scored, then the median of the three
paired deltas is reported; the bootstrap CI is from repeat 0 and checked against repeats 1-2). Run separately for the GT arm and the SAM arm.

**Metric.** Per-item APE |pred/true - 1| on scored items (mean and median), scene-clustered bootstrap (2000 draws, seed 0), PAIRED delta
(with minus without) on the identical items. Per-name and per-scan are reported as in the main study. N is reported.

**Decision rule.** Stage B (SAM 3D features for nightgen/DEV-40, one GPU job) is triggered only if, for the primary family, the paired delta in mean per-item APE
is <= -1.0 pp with a 95 % CI that excludes 0 in BOTH mask arms. Otherwise Stage A is written up as a negative with its CI and no GPU is used.
If only one arm passes, Stage B is not run (reported as a mixed result).

**Ablation / strata (descriptive, not decisive).** Column-group ablation: base + each of G_abs, G_ratio, G_qual alone (paired vs base), and the full set.
Strata for the paired delta: dish (bowl vs plate, from the run's container), hull convexity (`f_hf_convexity`, below vs above the median = concave/irregular vs convex),
and pipeline item kind. Concave/irregular and bowls are the pre-named subgroups where a gain is expected.

**Not done in Stage A.** No GPU, no SAM 3D run, no TEST-29/DEV-40 scoring, no tuning on the scored folds (hyperparameters are the fixed recipe).

## B. Main study: refit the per-item volume correction on nightgen scenes (550 accepted scenes)

### B.1 Setup (all numbers below come from files in `results/corrfit/`)
* Stage 1 (`corrfit_run.py`, CPU, GT instance masks, oracle names, learned correction OFF, shipped sensing = rung B, stock dish surface): 550 of 550 accepted nightgen scenes, 0 errors, 1585 kept items with GT match (`results/corrfit/main_items.csv`, 119 `f_` features in the frozen stack's order + meta). Recipe v1 347 scenes (s91/92/93), recipe v2 203 (s95/96/97). Category-disjoint split from `SPLIT.json`: train 298 scenes / 863 items / 21 categories, val 127 / 383 / 6, held-out 125 / 339 / 9. Recipe is reported separately (v1, v2) and pooled.
* Validation of the stage-1 implementation against stored runs: on the 40 DEV scenes with GT masks the geometric volumes bit-match the stored `volume_pipeline_ml` (max relative difference 4e-14) and our application of the frozen `stack_sam_v2` reproduces the stored corrected volume (median relative difference 1e-15; one of 121 items differs, gating) (`results/corrfit/frozen_check.txt`). On the old sam3_lora scenes the S0 volumes equal the SAM 3D study's `s0_ml` exactly (relative difference 0 at the 95th percentile, `results/corrfit/s3d/s3d.json`).
* Models (`corrfit_fit.py`): none; bias_global; bias_kind (shrunk per-shape-kind bias); bias_dish; two_param (y = a + b log geometric volume); small_ridge; small_gbm (18 physical features, shallow HGB, monotone constraint on `d_hidden_frac`, kind and dish one-hots); frozen_recipe_refit (the stack_sam_v2 HGB spec on all 119 features, refit in-domain); frozen_old (stack_sam_v2 as shipped, never refit). Target y = log(true / geometric volume), clipped at +-3 for training. Metrics: per-item strict (APE of each kept item against the GT items it owns), per-name (volume summed per food name per scan), per-scan; scene-clustered bootstrap, 2000 draws, seed 0, paired deltas versus "none" on the same draws; N reported in every table. Note: items the pipeline dropped or never matched are not rows of this table, so the per-item numbers are APE on matched items (the published "strict" figures count a missed item as 100 %; they are not comparable one to one).
* Selection (pre-declared in the code before any nightgen row existed): grouped CV by category on TRAIN, selection on VAL = lowest mean per-item APE, a model replaces a simpler one only if better by more than 0.5 pp. Held-out was scored once for the selected model and the references (none, frozen_old); everything else on held-out in B.3 to B.6 is descriptive and was produced after seeing the first held-out numbers.

### B.2 Headline: held-out unseen categories, shipped sensing, TRAIN fit (`results/corrfit/fit/*/report.md`, `results/corrfit/extra/extra.md`)
Mean per-item APE %, [95 % scene-clustered CI], d = paired delta versus no correction (percentage points).

| | N items / scans / scenes | none | selected by rule | frozen_old | frozen_recipe_refit (descriptive) |
|---|---|---|---|---|---|
| pooled held-out | 339 / 125 / 125 | 24.7 [22.2, 27.3] | small_gbm 17.2 [15.9, 18.6], d -7.5 [-9.8, -5.3] | 20.3 [18.0, 22.6], d -4.4 [-6.5, -2.3] | 9.7 [8.8, 10.7], d -14.9 [-17.5, -12.5] |
| v1 held-out | 223 / 82 / 82 | 23.9 [21.1, 26.8] | small_gbm 16.9 [15.4, 18.5], d -7.0 [-9.4, -4.7] | 20.3 [17.7, 23.0], d -3.6 [-6.3, -0.9] | 9.2 [8.2, 10.2] |
| v2 held-out | 116 / 43 / 43 | 26.3 [21.8, 31.0] | bias_kind 18.1 [14.9, 21.4], d -8.2 [-10.4, -5.9] | 20.3 [16.4, 24.6], d -6.0 [-9.3, -2.7] | 10.8 [9.1, 12.5] |

Per-scan volume (pooled held-out): none 19.9 [17.6, 22.4], small_gbm 8.9 [7.8, 10.1] (d -11.1 [-13.5, -8.7]), frozen_old 12.6 [10.8, 14.4], frozen_recipe_refit 7.1 [6.2, 8.1]. Per-name: none 23.5, small_gbm 16.6, frozen_old 18.9, refit 9.7 (`extra.md`). Signed per-item bias on held-out: none +21.5 % (overestimate), small_gbm +6.2, refit +3.3.
* Every in-domain refit beats no correction by at least 5 pp (CIs exclude 0) on categories never seen in training, in both recipes. The shipped stack_sam_v2 recovers about 30 % of the recipe refit's gain (d -4.4 vs -14.9).
* Caveat on the CIs: the scene bootstrap does not resample categories, and there are only 9 held-out categories. A category-clustered bootstrap (`extra.json`, `category_boot_*`) gives, TRAIN fit: refit d -14.9 [-20.9, -5.5], small_gbm -7.5 [-11.3, -3.2], bias_global -7.4 [-10.4, -3.0], frozen_old -4.4 [-8.2, +1.1] (includes 0).
* The three model-selection signals disagree. VAL (6 categories) picks small_gbm (9.7 vs refit 11.0); grouped CV on TRAIN favours bias_kind (15.5, refit 17.5, small_gbm 17.0); held-out favours the refit (9.7 vs small_gbm 17.2). The refit also depends on the training categories: refit on TRAIN+VAL (27 categories) scores 12.9 [11.9, 13.9] on held-out, not 9.7 (`extra.md`, section b). A post hoc selection by leave-category-out CV on TRAIN+VAL picks bias_kind (`extra.json`, `posthoc_cv_trainval`), which scores 19.4 on held-out. Treat the held-out ranking as one draw of 9 categories.

### B.3 Is it a global bias, a dish-type effect or a size effect? (step 4)
* The selected small_gbm is indistinguishable from a single global bias on held-out per-item APE: small_gbm minus bias_global -0.04 [-1.6, +1.5] (pooled; v1 -0.12 [-1.8, +1.5]; v2 +0.13 [-3.0, +3.0]). It only wins at scan level (aggregated volumes: 8.9 vs 12.8).
* A 2-parameter correction (a + b log V) is not enough: the recipe refit beats two_param by 8.8 pp [6.9, 10.7] on held-out (VAL: two_param minus refit +2.2 [0.8, 3.6]). A global bias alone reaches about half of the refit's gain (bias_global d -7.4 of the refit's -14.9).
* Variance of y explained (`fit/pooled/report.md`): on VAL a global bias explains 0.195 of the variance versus zero correction but its centred r2 is -0.02; adding shape kind raises it to 0.155; the full model 0.138. So the mean bias does not transfer across category sets (train mean y -0.09 v1 / -0.17 v2, val -0.06 / -0.12, held-out -0.17 / -0.20), and what transfers is kind-dependent: held-out items of kind piece are overestimated by +33.7 % (none), elongated by +1.9 %; the correction improves piece (34.6 -> 16.4) and bulky/flat but HURTS elongated items (6.3 -> 13.5 with the TRAIN+VAL refit, d +7.1 [+4.0, +10.3]) (`extra.md`, by-kind tables).
* Permutation importance of the refit (VAL, MSE of y): `d_hidden_frac` is first by a factor of 2.7 (0.0035), then carve volume, hull gap `hf_G_ml`, footprint, height_max, envelope volume, `hf_contact_ratio`, `hidden_ml`. These are the hidden-volume / carve-vs-envelope terms: consistent with the surfbias budget (the error is the unseen underside, shape dependent).

### B.4 Learning curves: does more generation help? (`fit/pooled/report.md`, mean per-item APE on VAL, 5 repeats)
* Number of training SCENES (fixed 21 categories): flat. frozen_recipe_refit 10.8 (30 scenes) / 10.7 (60) / 10.6 (119) / 10.9 (209) / 11.0 (298); small_gbm 10.6 / 10.2 / 9.7 / 9.7 / 9.7; bias_global 12.6 -> 12.3. More renders of the same meshes do not help beyond about 100 scenes.
* Number of training CATEGORIES (meshes): steep and not saturated. frozen_recipe_refit 22.6 (2 categories) / 13.2 (4) / 14.2 (8) / 12.1 (15) / 11.0 (21); small_gbm 21.0 / 13.7 / 15.5 / 11.3 / 9.7; bias_global flat 13.6 -> 12.3. Gains are driven by category diversity. The poolwide track (more MetaFood3D meshes) is where further generation pays; more scenes per mesh is not.

### B.5 Frozen models on the segbench DEV and TEST scenes (GT masks, oracle names; `results/corrfit/cond/cond_pooled.md`)
Not comparable to the published SAM-mask numbers (SAM masks change volume and add misses); mean per-item APE on matched items.

| set | N items / scenes | none | small_gbm (selected) | frozen_recipe_refit | frozen_old |
|---|---|---|---|---|---|
| DEV-40 | 121 / 40 | 24.3 [18.8, 30.3] | 16.9 [13.1, 21.6], d -7.4 [-10.9, -3.9] | 13.7 [10.0, 18.4], d -10.6 [-14.6, -7.0] | 20.5 [15.3, 26.7], d -3.8 [-7.8, -0.3] |
| TEST-29 (scored once: selected, none, frozen_old only) | 101 / 29 | 20.2 [15.3, 26.0] | 13.7 [10.8, 17.9], d -6.5 [-10.7, -2.4] | not scored | 14.9 [12.0, 18.0], d -5.3 [-9.0, -1.7] |

TEST-29 was already scored once by other tracks (heat phase 1, Part A, dishfit); this is another use of those scenes, with GT masks, one scoring, no tuning.
A correction to the premise "the frozen stack hurts on MetaFood3D plated scenes" (`results/corrfit/frozen_check.txt`, from the stored volseg run JSONs): with SAM masks on 25 DEV scenes (78 matched items) the median per-item APE goes 14.8 -> 17.9 (hurts, as published); with GT masks on the 40 DEV scenes (121 items) it goes 16.6 -> 13.4 (helps; mean 24.3 -> 20.4). The harm is specific to the SAM-mask lift features, not to the plated domain as such.

### B.6 Interaction with geometry fixes (step 5; held-out v1 scenes, 82 scenes, 223 items, same items in every condition; pooled-TRAIN-fitted models applied unchanged)
Sensing conditions via `corrfit_run`: B = shipped; NP = GT poses + clean depth; a_p70 = frozen dish-surface arm (docs/DISH_SURFACE.md, a_p70 changes bowls only); NP+a_p70.

| condition | none | bias_global d | small_gbm d | frozen_recipe_refit d | frozen_old d |
|---|---|---|---|---|---|
| B | 23.9 | -7.0 [-8.4, -5.6] | -7.1 [-9.6, -4.7] | -14.7 [-17.5, -11.9] | -3.6 [-6.3, -0.9] |
| a_p70 | 21.0 | -6.0 [-7.4, -4.6] | -5.1 [-7.4, -2.9] | -11.7 [-14.5, -9.1] | -1.8 [-4.3, +0.8] |
| NP | 13.7 | -2.5 [-4.2, -0.8] | +1.4 [-0.6, +3.2] | -2.9 [-5.0, -0.9] | +0.1 [-2.2, +2.3] |
| NP + a_p70 | 10.4 | -1.4 [-2.9, +0.1] | +3.3 [+1.7, +4.9] | -1.3 [-3.0, +0.4] | +2.6 [+0.5, +4.6] |

* A correction fitted to biased geometry is not neutral once geometry is fixed: the gain shrinks from 7 (small_gbm) / 15 (refit) pp to about 1 to 3 pp, small_gbm and frozen_old turn harmful (NP+a_p70 +3.3 and +2.6, CIs exclude 0), the median per-item APE of every model except the refit gets worse at NP (none 9.4, small_gbm 13.8, frozen_old 13.1, refit 8.3). The recipe refit is the only model that stays non-harmful in all four conditions. This reproduces the ladder study's observation.
* GT poses plus clean depth alone (NP, no learned correction) already take the held-out per-item error from 23.9 to 13.7 and with the dish arm to 10.4. If the geometry fixes ship, the correction must be refit on the fixed geometry (stage 1 supports `--poses gt --depth clean --dish a_p70`; refit not done here, the nightgen train scenes were not run in those conditions).

### B.7 Intervals (80 %, `extra.md` section d, TRAIN+VAL refit, held-out)
Conformal from grouped-CV residuals and CQR: frozen_recipe_refit conformal 91.4 % [88.5, 94.1] (too wide), CQR 80.8 % [76.2, 85.7] (right), quantile heads alone 48.1 %; small_gbm CQR 70.5 % [65.3, 75.5], conformal 63.1 %; bias_global conformal 74.6 % [68.8, 80.0]. Mean log width about 0.44 to 0.47 (hi/lo ratio about 1.55 to 1.6). Intervals fitted on a handful of categories under-cover on unseen categories; only CQR on the refit is near nominal. The old stack's own CQR interval on pooled held-out covers 94.7 % at log width 0.89 (hi/lo 2.3, too wide to be useful) (`fit/pooled/report.md`).

### B.8 Recommendation
1. Do not ship the frozen `stack_sam_v2` as the volume correction for plated scenes: with SAM masks it hurts (14.8 -> 17.9 median on DEV-25) and on unseen-category nightgen it recovers a small part of the available gain.
2. Adopt an in-domain refit instead of "none": on unseen categories every refit improves the per-item error by 5 to 15 pp, per-scan by 7 to 13 pp (B.2). Which model is not settled: the pre-declared rule selects small_gbm, whose per-item gain equals a single global bias; the recipe refit is far better on held-out (9.7 vs 17.2) but was not what the rule selected, held-out was used to see it, its TRAIN+VAL refit gives 12.9, and grouped CV does not favour it. Provisional choice: frozen_recipe_refit refit on TRAIN+VAL with CQR intervals, to be confirmed once on a fresh set of unseen categories (poolwide / plating sets) before it is called adopted; if no confirmation is possible, ship bias-only (global) as the safe floor.
3. The correction and the geometry fixes interact (B.6): refit after the dish / pose arms freeze; only the recipe refit survives the geometry fixes.
4. More generation helps through more distinct meshes, not more scenes (B.4).
5. Limits: synthetic renders, GT masks and oracle names, 9 held-out categories (40 % of held-out items are of kind piece); real scans (realcheck track) are untested.

## C. SAM 3D outputs as features: Stage A result (pre-registered in section A)
Data: 167 old sam3_lora dev scenes, stage 1 rerun with GT and SAM masks (`results/corrfit/s3dgt_items.csv`, `s3dsam_items.csv`), joined to the S3 features (GT arm 513 items, SAM arm 484 items after the target > 1 mL filter; SAM 3D volume present for 99.4 % / 97.3 %). `results/corrfit/s3d/s3d.md` has every table. Scene-grouped 5-fold CV, 3 repeats, identical folds with and without the columns, paired scene-clustered bootstrap.

Primary family (frozen_recipe_refit, all 12 SAM 3D columns), paired delta in mean per-item APE, pp [95 % CI]:
| arm | repeat 0 | repeat 1 | repeat 2 | rule |
|---|---|---|---|---|
| GT masks | -0.10 [-1.86, +1.76] | +0.07 [-1.71, +1.92] | -1.68 [-3.51, +0.26] | fail |
| SAM masks | -1.41 [-4.61, +1.39] | -1.53 [-4.22, +1.12] | -2.19 [-6.05, +1.24] | fail (CI includes 0) |

**Stage A is null by the pre-declared rule: no GPU job, Stage B not run.** Details: in the GT arm the CIs straddle 0 in all repeats and the median per-item APE changes by -0.75 [-2.3, +1.1]; in the SAM arm the mean gain is 1.4 to 2.2 pp with CIs that include 0 in every repeat. By column group (primary family, repeat 0): absolute volumes -0.22 / -1.71 (GT / SAM), ratios +0.78 / -0.92, quality signals -1.46 [-2.96, -0.04] / -0.38 (GT arm CI just excludes 0 in two of three repeats; these columns are view count, view spread, SAM-share and ICP residual, which may proxy for scene complexity rather than shape). Pre-named subgroups (primary family, all columns, repeat 0): bowls -1.85 [-5.4, +1.6] (GT) / -1.76 [-7.6, +3.7] (SAM); concave/irregular (hull convexity below median) +1.80 [-1.1, +5.0] (GT) / -4.41 [-10.6, +1.6] (SAM); none significant. Secondary family small_gbm: large mean-APE gains (GT -12.0 [-23.7, -0.7], SAM -5.8 [-10.1, -1.7]) but its base is poor in this old domain (mean 69.9 / 53.3 vs 31.0 / 41.1 for the recipe refit; heavy tails, median per-item APE unchanged, +1.1 in the GT arm), so the gain is tail repair of a weak base, not evidence for shape information; not decisive by the pre-declaration.
This is the old scene family (the same pool as the frozen stack's training data), NOT the plated MetaFood3D benchmark and not nightgen. Per-component deltas against the surfbias budget (hidden volume, shell, far) are not available for this family because it has no per-component decomposition; the only component-level reading is the hidden-volume proxy above (concave/irregular and bowls: no significant gain).
