# Correction refit (corrfit)

> **Audit outcome (independent audit MAIN/corraudit, `docs/CORRECTION_REFIT_AUDIT.md`, `results/corrfit_audit/`, 2026-12-03). Read this before sections B.2 and B.8.**
> * Quotable, pre-registered: on held-out unseen categories (GT masks, oracle names) the rule-selected `small_gbm` gives mean / median per-item APE 17.2 / 15.1 % against 24.7 / 20.7 % with no correction (CI below zero by scene, category and family). **A single global bias does as well on held-out (17.2 / 14.2)**, so the baseline to beat is the global bias, not "no correction".
> * The recipe refit's 9.7 % held-out headline is WITHDRAWN: it is the best of 6 model families looked at on held-out after the rule had picked another model, 99 % of its gain comes from two of six held-out families (Gyoza 62 %), and its family-clustered CI against no correction is [-21.4, +0.3]. In leave-one-category-out over train+val (27 categories) it is no better than the global bias (14.2 vs 15.3 mean, -1.1 [-3.1, +1.1]; worse on the median, 12.0 vs 11.2); `small_gbm` is best there (12.7 / 9.4, -2.6 [-3.6, -1.6] vs the global bias). The "provisional choice" in B.8 point 2 is withdrawn with it.
> * `small_gbm` (and bias_kind, small_ridge, bias_dish) read generator labels (SPLIT.json shape kind, manifest container kind) that are not available at inference; about half of its edge over the global bias comes from them. Held-out is effectively about 3 families; scene-level CIs are too narrow for a claim about new categories. Corrections hurt categories that were already well measured (the refit worsens 9 of 27; elongated +3.7 [+0.5, +6.4]).
> * Section D and everything after it follow the audit's protocol (leave-one-family-out as the primary view, family-level paired CIs against the global bias, no GT generator labels as inputs, permuted-label control, SAM-mask condition, do-no-harm guard, signed bias).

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

Note (audit): the v1 and v2 rows mix two fits. The "selected by rule" column of those rows comes from the recipe-specific fits (v1 small_gbm, v2 bias_kind, `fit/v1`, `fit/v2`); the frozen_recipe_refit column comes from the pooled fit applied to the v1 / v2 held-out rows (`extra/extra.md`). The pooled row is a single pooled TRAIN fit throughout.

Per-scan volume (pooled held-out): none 19.9 [17.6, 22.4], small_gbm 8.9 [7.8, 10.1] (d -11.1 [-13.5, -8.7]), frozen_old 12.6 [10.8, 14.4], frozen_recipe_refit 7.1 [6.2, 8.1]. Per-name: none 23.5, small_gbm 16.6, frozen_old 18.9, refit 9.7 (`extra.md`). Signed per-item bias on held-out: none +21.5 % (overestimate), small_gbm +6.2, refit +3.3.
* Scored on held-out: bias_global, bias_kind, two_param, small_gbm and the refit (bias_dish and small_ridge were never scored there). Each beats no correction on mean per-item APE with a scene-clustered CI that excludes 0. Clustering by family (audit) only small_gbm's CI excludes 0 (-9.4 to -0.4); bias_global, bias_kind and two_param reach above 0 and the refit's is [-21.4, +0.3]. Per-scan deltas are not uniformly large (bias_kind -6.4). The shipped stack_sam_v2 gains d -4.4 [-6.5, -2.3] by scene.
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

* A correction fitted to biased geometry is not neutral once geometry is fixed: the gain shrinks from 7 (small_gbm) / 15 (refit) pp to about 1 to 3 pp, small_gbm and frozen_old turn harmful (NP+a_p70 +3.3 and +2.6, CIs exclude 0), the median per-item APE of small_gbm, frozen_old and bias_global gets worse at NP (none 9.4, bias_global 10.1, small_gbm 13.8, frozen_old 13.1) while the refit (8.3) and two_param (8.6, audit) do not. The recipe refit is the only model that stays non-harmful in all four conditions. This reproduces the ladder study's observation.
* GT poses plus clean depth alone (NP, no learned correction) already take the held-out per-item error from 23.9 to 13.7 and with the dish arm to 10.4. If the geometry fixes ship, the correction must be refit on the fixed geometry (stage 1 supports `--poses gt --depth clean --dish a_p70`; refit not done here, the nightgen train scenes were not run in those conditions).

### B.7 Intervals (80 %, `extra.md` section d, TRAIN+VAL refit, held-out)
Conformal from grouped-CV residuals and CQR: frozen_recipe_refit conformal 91.4 % [88.5, 94.1] (too wide), CQR 80.8 % [76.2, 85.7] (right), quantile heads alone 48.1 %; small_gbm CQR 70.5 % [65.3, 75.5], conformal 63.1 %; bias_global conformal 74.6 % [68.8, 80.0]. Mean log width about 0.44 to 0.47 (hi/lo ratio about 1.55 to 1.6). Intervals fitted on a handful of categories under-cover on unseen categories; only CQR on the refit is near nominal. The old stack's own CQR interval on pooled held-out covers 94.7 % at log width 0.89 (hi/lo 2.3, too wide to be useful) (`fit/pooled/report.md`).

### B.8 Recommendation
1. Do not ship the frozen `stack_sam_v2` as the volume correction for plated scenes: with SAM masks it hurts (14.8 -> 17.9 median on DEV-25) and on unseen-category nightgen it recovers a small part of the available gain.
2. (WITHDRAWN in part by the audit; see the box at the top.) Adopt an in-domain correction instead of "none": the pre-registered, quotable result is small_gbm / global bias 17.2 vs 24.7 on held-out (B.2). Which model is not settled: the pre-declared rule selects small_gbm, whose per-item gain equals a single global bias; the recipe refit is far better on held-out (9.7 vs 17.2) but was not what the rule selected, held-out was used to see it, its TRAIN+VAL refit gives 12.9, and grouped CV does not favour it. [Struck by the audit: the refit is not the provisional choice; the safe floor is the global bias and the model comparison is redone in section E with leave-one-family-out.]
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

## D. Pre-registration: a correction that sees BOTH geometric estimators (declared 2026-12-03, before any dual feature was produced or scored)

Motivation (docs/SURFACE_BIAS.md, results/surfbias/dev/budget.md): the shipped stage reports one of two estimators per scan, chosen by a scene-level gate (`volume=auto`: enough views, azimuth gap <= 210 deg, sane noise). On DEV-40 83 items go through carve (signed +18.8 %, APE 18.8), 38 items through plane closing (signed -8.4 %, APE 14.1). The surfbias fix arms for hidden volume and shell were negative, so what is left is to combine what the pipeline already computes. Our refit's top feature is `d_hidden_frac`, the same direction.

**Hypothesis H_dual.** A learned correction that sees the carve volume AND the plane-closing volume of every item AND the stock gate's choice beats the same model that sees only the stock volume (the present feature set, which already contains the gate flag `s_carve_used` and the stock path's own internals).

**Estimators per item (stage 1, `corrfit_dual_run.py`, no edit to `foodscan/`).** Same scenes, GT masks, oracle names, learned correction off, shipped sensing. Run 1 = stock (`volume=auto`). Run 2 = `volume=carve` (carve forced on), made only for scenes whose stock gate chose plane closing (and for ALL DEV-40 scenes as verification). `foodscan.run_meal.item_volume_result` is wrapped from our runner (as `eval.surfbias_run` does) so that every item also records `volume_plane_ml` = the plane-closing volume with the underside correction (`underside_corrected_ml`), whichever path the scan took. Recorded per item: stock volume; forced-carve final volume `v_carve` (carve - shell model - hidden `frac`), `carve_raw`, `carve_model`, `hidden_ml`, hull features of the forced-carve run; `v_plane`; envelope `v_env`; the scene's gate decision, its reason string, sigma, margin.
Verification before any fit: on DEV-40, `v_carve` must equal the stock volume on items of gate-on scenes and `v_plane` must equal the stock volume on items of gate-off scenes, to a stated tolerance (target relative difference <= 1e-6 median; anything larger is reported with the cause). The gate flag is also compared with the `path` field of the surfbias DEV capture (12 gate-off scenes / 38 items).

**Added features (names `dual_*`):** log v_carve, log v_plane, log v_env, lr_cp = log(v_carve / v_plane), lr_sc = log(v_stock / v_carve), path_plane (1 if the stock gate chose plane closing), hidden fraction of the forced-carve run (hidden_ml / v_carve), carve shell fraction ((carve_raw - carve_model) / carve_raw), and the forced-carve run's hull convexity, fullness, contact ratio, aspect (defined for every item, unlike the stock features, which are empty on plane-path items).

**Models and their paired comparators ("same model without the new features"):**
1. small_gbm: stock-only (`SMALL_FEATURES`, as before) vs dual (`SMALL_FEATURES` + log v_carve, log v_plane, lr_cp, path_plane, hidden fraction, carve hull convexity, carve hull fullness).
2. frozen_recipe_refit: the 119 stock features vs 119 + every `dual_*` column.
3. learned geometric blend (constrained combiner): log V_hat = a + w_c log v_carve + w_p log v_plane with w_c, w_p >= 0 and a free, fit by least squares on log(true) (centred non-negative least squares, exact); `blend_path` = separate (a, w_c, w_p) for the two stock paths; comparator `blend_stock` = a + w log v_stock, w >= 0.
References: none, bias_global, two_param. Targets and clipping as in section B.

**Data use.** Fit on TRAIN. SELECT ON VAL ONLY (rule of section B: lowest mean per-item APE on VAL among the models above, 0.5 pp tie band, complexity order none < bias_global < two_param < blend_stock < blend_dual < blend_path < small_gbm_stock < small_gbm_dual < refit_stock < refit_dual). Nothing new is scored on the held-out nightgen categories (s93 / s97) or on TEST; the single final confirmation is a fresh unseen-category set (to be generated after the mesh pool widens). Additionally: leave-one-category-out CV over TRAIN+VAL (27 categories) for each with / without pair.

**Metrics.** Mean AND median per-item APE (matched items), per-name and per-scan; scene-clustered paired bootstrap (2000 draws, seed 0); for the LOCO comparison also a category-level bootstrap (resample the 27 categories) of the paired delta; N reported.

**Decision rule for H_dual.** Supported iff, in at least 2 of the 3 families (small_gbm, recipe refit, blend), the paired delta dual minus stock-only in mean per-item APE is <= -1.0 pp with a scene-clustered 95 % CI that excludes 0 on VAL, AND the LOCO (train+val) paired delta is negative with a CI that excludes 0 (scene-clustered and category-level). Otherwise reported as not supported. Median per-item APE is reported next to every mean and a mean-only gain whose median gets worse is called out.

**Strata (reported, not decisive):** stock path carve vs plane; plate vs bowl; hull convexity of the forced-carve run below vs above the TRAIN median (concave / irregular vs convex); shape kind elongated vs not.

**Elongated guard (declared now; the section-B correction raised elongated items from 6.3 to 13.5 % on held-out).** If the dual model does not remove the regression in the elongated stratum of the LOCO predictions, the guard is: corrected log-ratio = lambda x predicted, lambda = 0.5 for items outside the TRAIN 5th-95th percentile box of (hull aspect, hull convexity, log v_carve), 1 otherwise. The guard is adopted only if it lowers the LOCO per-item APE of the elongated stratum without raising the overall LOCO APE by more than 0.3 pp.

**Robustness (VAL scenes, not held-out).** The models fitted on TRAIN (stock sensing) are applied unchanged to the VAL scenes re-run with GT poses + clean depth (NP), the `a_p70` dish arm, and NP + `a_p70` (forced carve in the N rungs, so stock = carve there; the plane estimator is still captured). "Non-harmful" = paired delta versus no correction with a CI not above 0 (section B.6 criterion; the old recipe refit scored -1.3 [-3.0, +0.4] on held-out there). Sensor-shift check: when the lidarsim agent announces DEV scans for `lidar_v3b`, the VAL-selected model is scored on them, report only.

### D.2 Amendment after the audit (declared 2026-12-03, before any dual feature was scored; supersedes the conflicting parts of section D)
The independent audit (`docs/CORRECTION_REFIT_AUDIT.md`) changes the protocol. Stage 1 jobs were submitted with the code of commit 76ee0686 (nothing scored yet).
1. **Primary view = leave-one-FAMILY-out (LOFO) over TRAIN+VAL** (`family` column = the SPLIT.json merged family; 26 families for 27 categories, the audit found LOFO and leave-one-category-out agree to 0.1 pp). Rows of training scenes that hold a test-family item are dropped. Family-clustered bootstrap (2000 draws, seed 0), paired between models. Report mean AND median per-item APE, signed mean and median, macro mean over families, and the share of families a model makes worse. The val-only view (fit on TRAIN, score VAL, selection rule of section D) is secondary. Held-out nightgen categories and TEST are not read by any new variant.
2. **Baseline = the single global bias** (median of the training y), not "no correction". A model is interesting only if its family-level paired CI versus the global bias excludes 0 on the improving side; a model that only beats "none" is reported as no better than a global bias. The decision rule for H_dual becomes: supported iff, in at least 2 of the 3 families (small_gbm, recipe refit, blend), the LOFO paired delta dual minus stock-only in mean per-item APE has a family CI that excludes 0 on the improving side, the median delta is not positive, AND the dual model beats the global bias with a family CI excluding 0. (Section D's val-based rule is kept as a secondary readout.)
3. **No ground-truth generator labels as inputs.** Models that used `kind` (SPLIT.json shape kind) or `dish` (manifest container) are run in three modes and every model is reported in each: `gt` (as before, shown only so the cost is visible), `pred` (headline), `none`. `pred` = HistGradientBoosting classifiers trained on the training rows' labels using pipeline features only (kind: the 119 stock features; dish: the pipeline's own dish-fit columns `s_ds_*`, `sl_dish_dz_mm`, plane inliers), cross-fitted by family inside the training rows so the downstream model sees realistic label noise, then fitted on all training rows for the test rows. Classifier accuracy is reported. The recipe refit and the blend use no such labels (names reach the refit only through the density-table kind columns, as in the audit).
4. **Permuted-label control** for every reported learned model: the same fit with the training targets globally permuted (seeds 1000, 1001, 1002, APE averaged over the seeds). A model is credited only if it beats its permuted-label version with a family CI excluding 0.
5. **SAM-mask condition.** The SAM 3 dumps of all 550 nightgen scenes (`$S/heat/ng/dump/ngen`, set name `ngen`) are replayed through the same stage (`corrfit_dual_run --masks sam`). Every model is reported (a) trained and tested on GT masks, (b) trained and tested on SAM masks (LOFO on the SAM table), (c) GT-trained, SAM-deployed (fit on GT rows, test family rows from the SAM table). SAM tables hold matched items only; the miss rate (unmatched GT items / GT items) is reported next to them and per-scan volume uses the scene totals; the strict rule (misses count 100 %) is applied to the per-item mean as an additional line.
6. **Do-no-harm guard (arm; replaces the guard of section D).** corrected log-ratio = b + lambda (yhat - b), b = the global bias, lambda = max(0, 1 - d / 0.5), d = the largest exceedance of the item's guard features (log stock volume, footprint, height, forced-carve hull aspect, convexity, fullness, log v_carve) outside the TRAIN [5th, 95th] percentile box, in box widths. Reported for the pred-label small_gbm and the refit, stock-only and dual: the share of families worse than none and worse than the global bias, with and without the guard, plus mean/median APE.
7. **Signed bias.** Every table carries the signed mean and median left by each model. The lidarsim agent found the stock over-estimate is +15.9 % under iphone_v2, +7.3 % under lidar_v3 and +8.3 % noise-free, so a global bias fitted on iphone_v2 scenes would over-correct under a better sensor. When the `lidar_v3b` DEV scans are announced, the frozen LOFO-fitted models (fitted on all of TRAIN+VAL, stock sensing) are scored on them (report only, via `corrfit_dual_run --paths`), and the fraction of the gain over none that survives, and the signed bias left, are stated.
8. **Robustness conditions** (NP, `a_p70`, NP + `a_p70`) are run on VAL scenes (not held-out): models fitted on TRAIN under stock sensing, applied unchanged; non-harmful = paired CI versus none not above 0, and versus the global bias reported.
9. **Final confirmation** stays a single scoring on a fresh unseen-category set (>= 20 new families) after the mesh pool widens; this study does not use it.

### D.3 Verification result and a post hoc addition (written after the DEV-40 verification, before any nightgen item was scored)
* **Stage 1 verification (`results/corrfit_dual/dual_dev_report.json`, DEV-40, GT masks, force-all):** 40 / 40 scenes, 121 items. On the 83 items of the 28 gate-on scenes the forced-carve volume equals the stock volume bit for bit (max relative difference 0.0); on the 38 items of the 12 gate-off scenes the plane-closing volume (captured through the `item_volume_result` wrapper) equals the stock volume bit for bit (max 0.0); the plane-closing value captured in the stock run equals the one captured in the forced-carve run on all 121 items. The gate split (28 / 12 scenes, 83 / 38 items) is the surfbias capture's (83 carve items / 28 scenes, 38 plane items / 12 scenes). Every gate-off scene is off for the same reason: the depth-noise estimate is 12.6 to 16.1 mm, above the gate's 12 mm limit, not the view count or the azimuth gap.
* **Unregistered descriptive observation (no model fitted, pipeline-only quantities; DEV-40 categories largely overlap nightgen training categories and the pipeline constants were tuned on these objects, so this is a diagnostic, not a result):** mean signed error / mean APE of the three estimators on the same items: gate-on items stock = carve +24.8 % / 26.0 %, plane closing +3.5 % / 15.0 %; gate-off items stock = plane -11.8 % / 20.5 %, carve +14.9 % / 30.5 %. On DEV-40 the plane-closing volume with the underside correction is the better estimator on both gate branches; carve + shell + hidden over-estimates where it is used.
* **Post hoc addition to the model list (decided from the table above, before any nightgen LOFO was run):** three parameter-free or one-parameter geometric policies are added as baselines, because they are the cheap rivals a learned blend has to beat: `plane_only` (report the plane-closing volume for every item, no fit), `plane_bias` (plane-closing volume times the global bias of that estimator), `carve_bias` (forced-carve volume times its global bias). `blend_dual`, `small_gbm_dual`, `refit_dual` are additionally compared with `plane_bias` (paired, family-clustered), and the interest rule of D.2 point 2 is tightened: a dual model must beat BOTH the global bias and `plane_bias` with a family CI that excludes 0 to be called a gain from combining estimators. These additions are post hoc and are labelled as such in the results.
