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

## E. Dual-estimator correction: results (protocol D / D.2 / D.3; `results/corrfit_dual/`; LOFO over TRAIN+VAL only, held-out and TEST not read)

Files: items tables `dual_gt_items.csv` (550 nightgen scenes, GT masks), `dual_sam_items.csv` (same scenes, SAM-mask replay of `$S/heat/ng/dump/ngen`), `cond_{np,ap70,npap70}_items.csv` (VAL scenes under the three sensing conditions), `dual_dev_*` (DEV-40 verification); study outputs `study/study.md|json` (LOFO, strata, VAL, SAM, conditions), `study/study_cond.md|json` (conditions re-run with the plane policies added), `study/lofo_oof_gt.csv` (per-row out-of-fold corrections of every model), `study/lofo_by_family.csv`, `estimators_*.md`. Code `corrfit_dual_{run,collect,fit,study,estimators}.py`, tests `test_corrfit_dual.py` (6 pass). 26 families, 1246 items, 425 scenes; 16.5 % of items are on the stock plane-closing path. Mean / median per-item APE on matched items (every GT item of every scene was matched with GT masks and with SAM masks, 0 misses; 119 extra SAM detections over the 550 scenes are orphans and not scored). Per-scan and per-name volumes were not computed in this arm.

### E.1 The estimators themselves (descriptive, no model; `estimators_nightgen_trainval.md`, `estimators_dev40.md`)
Nightgen TRAIN+VAL, mean signed % / mean APE %: stock +13.6 / 18.9, forced carve +18.3 / 20.7, plane closing +0.1 / 13.9 (medians 13.5 / 15.0 / 10.8). Where the stock gate chose carve (1040 items) carve and stock are identical (+17.3 / 19.9) and plane closing is +1.2 / 14.0; where it chose plane (206 items) stock = plane = -5.3 / 13.5 and carve would be +23.3 / 24.5. DEV-40: stock +13.3 / 24.3, carve +21.7 / 27.4, plane -1.3 / 16.7. On both data sets the plane-closing volume is the least biased estimator and the stock gate sends most items to the more biased one. Under clean depth (NP, below) the order reverses: carve is best.

### E.2 Primary result: leave-one-family-out, GT masks, family-clustered 95 % CIs
| model | mean | median | signed mean | d mean vs global bias | d median vs global bias |
|---|---|---|---|---|---|
| none | 18.9 [13.9, 24.4] | 13.5 [10.2, 18.9] | +13.6 | +3.57 [+1.51, +5.80] | +2.27 [+0.33, +5.37] |
| **bias_global (baseline)** | 15.3 [12.0, 18.9] | 11.2 [9.4, 13.8] | +3.1 | | |
| plane_only (no parameters, post hoc) | 13.9 [10.8, 18.1] | 10.8 [9.2, 12.4] | +0.1 | -1.36 [-3.58, +0.46] | -0.41 [-2.77, +1.44] |
| plane_bias / carve_bias (post hoc) | 14.5 / 14.0 | 10.2 / 10.4 | +4.4 / +3.4 | -0.79 [-2.15, +1.12] / -1.31 [-1.75, -0.85] | -1.02 [-2.04, -0.06] / -0.83 [-1.67, +0.08] |
| small_gbm, GT kind and dish labels | 12.7 [9.6, 16.0] | 9.4 [7.5, 12.1] | +1.2 | -2.63 [-3.71, -1.61] | -1.78 [-3.18, -0.43] |
| small_gbm, predicted labels | 14.2 [10.8, 17.8] | 11.3 [9.1, 14.1] | +0.8 | -1.08 [-2.18, -0.01] | +0.11 [-1.62, +1.63] |
| small_gbm, no labels | 14.0 [10.7, 17.7] | 10.9 [9.2, 13.7] | +0.3 | -1.29 [-2.39, -0.26] | -0.27 [-1.87, +1.37] |
| refit (stock features) | 14.2 [11.3, 17.5] | 12.0 [9.7, 15.6] | -0.2 | -1.13 [-3.07, +1.24] | +0.78 [-1.51, +4.32] |
| blend_dual | 14.2 [10.6, 18.3] | 10.9 [9.0, 13.5] | +1.7 | -1.12 [-2.25, +0.05] | -0.29 [-2.02, +1.39] |
| small_gbm_dual, predicted labels | 14.2 [10.7, 18.0] | 11.0 [8.9, 14.2] | +0.8 | -1.12 [-2.23, +0.05] | -0.23 [-1.76, +1.59] |
| refit_dual | 13.7 [11.0, 16.7] | 11.7 [9.2, 14.2] | -0.3 | -1.57 [-3.39, +0.64] | +0.53 [-1.87, +3.18] |
| refit_dual + guard | 13.4 [10.7, 16.5] | 10.8 [8.6, 13.5] | -0.2 | -1.90 [-3.63, +0.25] | -0.45 [-2.68, +2.55] |

Share of families made worse than no correction: global bias 19 %, plane_only 27 %, small_gbm (predicted labels) 38 %, refit 31 %, refit_dual 27 %, blend_dual 35 %. Kind classifier accuracy (LOFO, item weighted) 0.47, dish classifier 0.94.

### E.3 H_dual (section D.2 rule): NOT supported
Paired dual minus stock-only, mean per-item APE, LOFO, family CI: blend_dual - blend_stock -1.26 [-1.86, -0.52] (median -0.90 [-1.91, +0.09]); refit_dual - refit -0.44 [-0.91, -0.01] (median -0.25 [-1.43, +0.18]); small_gbm_dual - small_gbm: -0.04 [-0.43, +0.38] (predicted labels), +0.04 [-0.24, +0.47] (GT labels), -0.05 [-0.38, +0.28] (no labels). No family passes the full rule, because no dual model beats the global bias with a family CI that excludes 0 (blend -1.12 [-2.25, +0.05], refit_dual -1.57 [-3.39, +0.64], small_gbm_dual -1.12 [-2.23, +0.05]); none beats plane_bias either (blend -0.32 [-1.80, +1.09], small_gbm_dual -0.32 [-2.12, +1.26], refit_dual -0.77 [-3.39, +1.97]). The blend's comparator (`blend_stock`, a + w log stock) is weak (it equals two_param), so its paired gain overstates the value of the second estimator; its permuted-target version is as good as the real one (+0.29 [-0.67, +1.49] real minus permuted), which says the gain comes from the estimators' own volumes, not from anything learned from y. On VAL only (secondary view, fit on TRAIN) the dual gain is small but consistent: blend -1.94 [-2.90, -1.10], small_gbm_dual -0.46 [-0.66, -0.26], refit_dual -0.83 [-1.13, -0.55] (scene-clustered); the section-D selection rule picks small_gbm_dual (predicted labels) on VAL (10.28 vs small_gbm 10.74, refit_dual 10.12, plane_bias 11.22), with the caveat that VAL is 6 families.

### E.4 Labels, controls, guard
* Generator labels: GT labels versus predicted labels for small_gbm: -1.55 [-2.74, -0.40] in mean and -1.89 [-3.10, -0.34] in median, i.e. about 60 % of the model's edge over the global bias comes from labels that are not available at inference; with predicted or no labels the edge shrinks to -1.1 to -1.3 pp and the median is no better than the global bias.
* Permuted-target control (mean of 3 seeds, real minus permuted): small_gbm (predicted labels) -1.11 [-1.92, -0.24], small_gbm_dual -1.13 [-1.99, -0.23], refit -1.65 [-3.30, +0.37], refit_dual -2.05 [-3.67, -0.25], blend_dual +0.29 [-0.67, +1.49] (medians all include 0). Real targets beat permuted ones in mean for three of five models, never clearly in the median.
* Do-no-harm guard: refit+guard - refit -0.43 [-0.94, -0.04] (median -1.01 [-2.07, -0.08]); refit_dual+guard - refit_dual -0.33 [-0.91, +0.06] (median -0.99 [-2.05, -0.04]); small_gbm (predicted labels) -0.04 [-0.24, +0.16]. The share of families worse than the global bias falls for the refit from 46 % to 35 %, refit_dual 42 % to 35 %, small_gbm_dual 38 % to 31 %; the share worse than no correction falls only for small_gbm (38 % to 23 %).

### E.5 Strata (dual minus stock-only, mean APE, family CI; `study.md`)
Stock path carve: refit_dual -0.47 [-0.89, -0.04], small_gbm_dual -0.02, blend -0.52 [-1.94, +0.74]; stock path plane (66 scenes): refit_dual -0.32 [-1.62, +0.84], blend_dual -4.96 [-10.21, +1.95] (median -9.66 [-14.17, -1.69]) but the plane-path items are the ones the blend can simply re-route. Plate: blend -1.67 [-2.12, -1.10], refit_dual -0.54 [-1.00, -0.15]; bowl: all CIs include 0. Convex items (hull convexity above the median): blend -1.74 [-2.41, -0.88]; concave / irregular: blend -0.77 [-1.74, +0.55], refit_dual -0.41 [-0.91, +0.17], small_gbm_dual +0.05 [-0.44, +0.54]: the dual features do not help concave items. Recipe v2: refit_dual -0.53 [-0.94, -0.17]; v1: -0.39 [-0.91, +0.13].
Elongated items (4 families, 47 items): the refit raises their error by +3.68 [+0.55, +6.40] pp over no correction; with the dual features +2.11 [-2.73, +5.81] (dual minus stock-only -1.57 [-3.52, -0.60]), so the regression is reduced but not removed; the small_gbm family does not hurt them (-3.25 and -3.11, CIs wide).

### E.6 SAM masks (`study.md`; every GT item matched, no misses)
Trained and tested on SAM-mask rows (LOFO): none 18.8 [14.3, 23.7], global bias 16.7 [13.2, 20.4], blend_dual 15.6, small_gbm (predicted labels) 15.3, refit 14.9, refit_dual 14.7 [11.4, 18.2] (vs global bias -2.00 [-3.88, +0.23]); dual minus stock-only all small (see study.md). GT-trained and SAM-deployed: blend_dual 15.5 (-0.96 [-1.91, +0.04] vs global bias), small_gbm (predicted labels) 15.5, refit_dual 15.5 (-0.97 [-3.05, +1.60]), none 18.8, global bias 16.5. The loss from training on GT masks and deploying on SAM masks is at most about 1 pp (refit 14.9 -> 15.9, refit_dual 14.7 -> 15.5); rankings and CIs are as in the GT-mask table. (Oracle names are among the SAM prompts, as in every table of this study.)

### E.7 Robustness to sensing (VAL scenes, models fitted on TRAIN under stock sensing, scene-clustered; `study_cond.md`)
| condition | none | global bias d | plane_only d | small_gbm_dual (pred) d | refit d | refit_dual d | blend_dual d |
|---|---|---|---|---|---|---|---|
| NP (GT poses + clean depth) | 8.0 | +2.40 [+1.20, +3.59] | +2.07 [+0.93, +3.14] | +1.82 [+0.42, +3.13] | +1.05 [-0.23, +2.29] | +0.43 [-0.89, +1.70] | +3.77 [+2.36, +5.14] |
| `a_p70` | 12.9 | -1.20 [-2.50, +0.14] | -1.45 [-2.82, -0.06] | -2.80 [-4.21, -1.36] | -1.70 [-3.32, -0.14] | -2.51 [-4.13, -0.95] | -2.02 [-3.42, -0.55] |
| NP + `a_p70` | 7.2 | +3.60 [+2.52, +4.58] | +3.12 [+2.14, +4.04] | +3.17 [+1.95, +4.25] | +2.40 [+1.38, +3.44] | +1.76 [+0.74, +2.78] | +4.94 [+3.70, +6.09] |

With clean sensing the stock volume is already the best estimate (signed +4.2 % at NP against +9.9 % under stock sensing on the same VAL scenes), every fitted correction and the plane-only policy make it worse, and the global bias over-corrects (signed -6.2 %). The dual models are not non-harmful: only refit_dual at NP (CI includes 0); at NP + `a_p70` its CI excludes 0 on the harmful side (+1.76 [+0.74, +2.78]). The earlier held-out reading of the old refit at NP + `a_p70` (-1.3 [-3.0, +0.4], section B.6) was one draw of 9 categories; on VAL the same model is harmful (+2.40). A correction (or the plane-closing policy) fitted for noisy stock sensing must therefore be switched off or refit when the sensing improves.
**lidar_v3b sensor check: not run.** The `lidar_v3b` DEV scans were not announced when this section was written (lidarsim STATUS: calibration frozen at c9dc2713, scans not yet made). Ready to run when they exist: `python -m eval.corrfit_dual_run --paths --list <v3b DEV list> --out <dir>`, collect with `corrfit_dual_collect`, then `corrfit_dual_study.py --gt dual_gt_items.csv --only-cond --sensor v3b=<items.csv>` (models fitted on all TRAIN+VAL under stock sensing, report only). The NP rows above are the available stand-in: the signed stock over-estimate falls from +9.9 % to +4.2 %, as the lidarsim agent found (+15.9 % to +7.3 / +8.3 %), and what is fitted on the noisy sensor then costs 1 to 5 pp.

### E.8 Recommendation after the audit-driven protocol
1. Nothing learned here is shown to beat a single global bias on the median with a family CI that excludes 0, once generator labels are removed; the best label-free learned models are about 1 to 2 pp better than the global bias in the mean (family CIs from just excluding 0 to including 0) and not better in the median. The recipe refit and `small_gbm` are not worth shipping over the global bias on this evidence.
2. The dual-estimator idea is not supported as a learned correction (E.3). What the data do support is a pipeline-level observation: on noisy sensing (nightgen stock, DEV-40) the plane-closing volume with the underside correction is nearly unbiased (+0.1 %) and beats the stock choice (13.9 vs 18.9 mean, 10.8 vs 13.5 median in LOFO), and a parameter-free `plane_only` policy matches every label-free learned model. It reverses with clean depth (carve better, E.7). So the choice of estimator should depend on the measured depth noise, which is exactly what the stock gate does, but it sends 83 % of nightgen items (1040 of 1246) to the carve branch, whose signed error is +17.3 % against +1.2 % for plane closing on the same items; on DEV-40 every gate-off scene is off because the noise estimate exceeds the 12 mm limit, so the noise threshold is the thing to re-examine (owner of `foodscan/volume.py`; not edited here). This is post hoc and unconfirmed.
3. Any correction must be switched off or refit when sensing improves (E.7); a global bias fitted on stock sensing over-corrects by 6 pp at NP.
4. For the single confirmation on fresh unseen categories (>= 20 families), the pre-registrable candidates are: global bias, `plane_only`, small_gbm_dual (predicted labels; VAL pick), refit_dual + guard. Everything else is dropped.
5. Limits: synthetic renders; oracle names; GT masks (SAM replay shows <= 1 pp loss); 26 families, 4 elongated families; no real scans; per-scan and per-name volumes not computed here; lidar_v3b not yet scored.

## F. Pre-registration: real scans and the policy x sensor table (declared 2026-12-03, before any tdsim sensor arm was run through the dual stage; real-scan jobs 35603999 / 35604000 were submitted before this text, nothing from them had been read)
Motivation: section E found that the right volume policy depends on the sensor regime (plane closing with underside correction is nearly unbiased under iphone_v2, carve is best with clean depth), and the simulator's depth noise is the least validated input. Two follow-ups.

### F.1 The three estimators on the real weighed scans (descriptive, N = 4 item-scan cells, anecdote)
`corrfit_dual_real.py` reuses the realcheck loader (`eval.realcheck_run.NAMES / make_work / subset_positions`, read only): the two scans `20261017_212836` (white plate, 292 frames) and `20261017_213105` (paper towel, 207 frames), the stored SAM 3 masks with oracle names (kiwi, sweet potato), shipped run_meal defaults, ARKit poses (no GT poses), learned correction off. Per scan, all frames and n = 48 (4 phases): `volume=auto` (stock) and `volume=carve` (forced), with `volume_plane_ml` captured as in section D. Report per cell: the three volumes, truth (weighed mass / handbook density, NOT a measured volume: 90.5 mL kiwi, 252 mL sweet potato) and signed error; the stock gate's branch and its depth-noise estimate sigma against the 12 mm limit; the carve shell (carve_raw - carve_model), hidden (`frac`) and the plane underside amount subtracted. Gate statistic distribution (per scene, stock gate): nightgen TRAIN+VAL (iphone_v2), DEV-40, and each tdsim sensor arm of F.2.
**Sensor match rule (declared now):** sigma_real = geometric mean of the two real scans' all-frame sigma estimates; the best-matching simulated regime is the sensor arm whose median per-scene sigma over the DEV tdsim scenes has the smallest |log(sigma_sim / sigma_real)|; the share of scenes on the carve branch is reported next to it. N = 2 scans: this indicates which regime the real phone resembles, nothing more.

### F.2 Policy x sensor table
* **Sensors** (lidarsim's tdsim scenes s903xxx, 57 scenes, scan lists `$S/lidarsim/lists/<arm>.txt`): iphone_v2 (`lidar`), lidar_v3 plate preset (`v3p`), `v3b_low`, `v3b_nom`, `v3b_high` (frozen at c9dc2713, bias 0.5 / 1.5 / 4.8 mm), noise-free LiDAR grid (`lidclean`). Each is run through the stock stage with GT masks and oracle names (`corrfit_dual_run --paths`), learned correction off, shipped B sensing. DEV = scene number % 4 in (0, 1) = lidarsim's `scenes_dev.txt` (29 scenes); the other 28 (TEST) are report-only because lidarsim's own protocol already scores them; nothing is fitted or selected on tdsim.
* **Policies** (all fitted, if at all, on the nightgen iphone_v2 stock-sensing TRAIN+VAL GT-mask table `dual_gt_items.csv`): (1) stock gate; (2) always carve (forced-carve volume); (3) always plane closing (underside-corrected); (4) global bias (median of y over nightgen TRAIN+VAL, applied to the stock volume); (5) label-free `small_gbm` (`small_gbm:none`: the 18 physical features, no kind / dish); (6) **gate-threshold variant, value declared now from iphone_v2 TRAIN data only**: carve iff the stock gate is on AND the scene's depth-noise estimate sigma <= tau, else plane closing, tau = 2 mm = the argmin of the mean per-item APE over the grid {1, ..., 12} mm on nightgen TRAIN (863 items): 14.91 / 14.90 / 15.36 / 16.32 / ... / 20.67 (tau = 1, 2, 3, 4, ..., 12; tau = 12 is the stock gate; median APE 10.95 / 10.89 / 10.95 / 11.64 ... 15.06). Computed in this section before any tdsim item was scored; the grid and the rule are fixed.
* **Metrics**: mean and median per-item APE (matched items), signed mean and median, paired delta versus stock on the same items (mean of per-item differences and difference of medians), scene-clustered bootstrap (2000 draws, seed 0), N items / scenes per cell. DEV rows are decisive, TEST rows are report-only.
* **Decision rule (one, declared now):** the recommended policy is the one with the smallest WORST-CASE DEV median per-item APE across the six sensors (minimax); policies within 0.3 pp of the minimax value are ranked by fewer fitted parameters (stock, carve, plane: 0; gate tau and global bias: 1; small_gbm: many). Separately, the best policy (smallest DEV median APE) under the sensor selected by the match rule of F.1 is reported. Neither rule uses TEST rows or the real scans' truth.


### F.3 Results: the three estimators on the real weighed scans (N = 4 item-scan cells, anecdote; `results/corrfit_real/`)
Truth is mass / handbook density, not a measured volume. All-frame runs, then the n = 48 subsets; the stock cells reproduce realcheck's T2 raw volumes (98.8 / 258.0 / 90.0 / 248.7 mL). Shell column: carve_raw minus carve_model (negative = the derived shell model ADDS volume back); frac = the hidden-volume subtraction.

| scan | item | truth mL | stock mL (err %) | carve forced mL (err %) | plane closing mL (err %) | stock gate | sigma mm (limit 12) | carve: shell / frac(hidden) mL | plane: underside mL |
|---|---|---|---|---|---|---|---|---|---|
| 20261017_212836 | kiwi | 90.5 | 98.8 (+9.2) | 98.8 (+9.2) | 95.3 (+5.3) | carve | 2.30 | -4.1 / 3.7 | 19.0 |
| 20261017_212836 | sweet potato | 252.0 | 258.0 (+2.4) | 258.0 (+2.4) | 247.7 (-1.7) | carve | 2.30 | -7.9 / 7.3 | 45.6 |
| 20261017_213105 | sweet potato | 252.0 | 248.7 (-1.3) | 248.7 (-1.3) | 221.3 (-12.2) | carve | 4.49 | -7.1 / 7.9 | 37.3 |
| 20261017_213105 | kiwi | 90.5 | 90.0 (-0.5) | 90.0 (-0.5) | 80.2 (-11.3) | carve | 4.49 | -4.1 / 3.8 | 15.3 |

Frame subsets (n = 48, 4 phases): per scan-item cell, mean / range of the three volumes and of the gate's sigma:

| scan | item | n runs | stock mL mean [min, max] | carve mL | plane mL | sigma mm [min, max] | runs on carve branch |
|---|---|---|---|---|---|---|---|
| 20261017_212836 | kiwi | 4 | 100.2 [98.1, 101.1] | 100.2 [98.1, 101.1] | 95.6 [94.8, 97.0] | 2.3 [2.2, 2.4] | 4 / 4 |
| 20261017_212836 | sweet potato | 4 | 260.7 [259.0, 261.7] | 260.7 [259.0, 261.7] | 247.0 [245.6, 248.1] | 2.3 [2.2, 2.4] | 4 / 4 |
| 20261017_213105 | kiwi | 4 | 90.5 [88.9, 91.4] | 90.5 [88.9, 91.4] | 81.6 [80.4, 82.9] | 4.6 [4.5, 4.7] | 4 / 4 |
| 20261017_213105 | sweet potato | 4 | 248.8 [246.8, 250.0] | 248.8 [246.8, 250.0] | 223.4 [221.6, 226.5] | 4.6 [4.5, 4.7] | 4 / 4 |

Median absolute error over the four all-frame cells (N = 4, anecdote): stock 1.8 %, carve 1.8 %, plane 8.3 %

Policies on the real cells (`real_policies.md`; global bias = median y of nightgen TRAIN+VAL = -0.0957, volume x 0.909; gate tau = 2 mm declared in F.2; `small_gbm_nolabel` not applied because the real runs did not store the 119 features):

global bias b = -0.0957 (volume x 0.909); small_gbm_nolabel not applied (the real runs did not store the 119 features).

| cell | stock gate | always carve | always plane | global bias (nightgen iphone_v2) | gate tau=2 mm |
|---|---|---|---|---|---|
| 20261017_212836 kiwi | +9.2 | +9.2 | +5.3 | -0.8 | +5.3 |
| 20261017_212836 sweet potato | +2.4 | +2.4 | -1.7 | -7.0 | -1.7 |
| 20261017_213105 sweet potato | -1.3 | -1.3 | -12.2 | -10.3 | -12.2 |
| 20261017_213105 kiwi | -0.5 | -0.5 | -11.3 | -9.6 | -11.3 |
| median abs error % (N = 4) | 1.8 | 1.8 | 8.3 | 8.3 | 8.3 |
| mean signed % (N = 4) | +2.4 | +2.4 | -5.0 | -6.9 | -5.0 |

* On both real scans the stock gate chose carve (sigma 2.30 mm plate scan, 4.49 mm towel scan, against the 12 mm limit; the n = 48 subsets give 2.2-2.4 and 4.5-4.7 mm, 8 of 8 on carve), so stock = forced carve. Stock error +9.2 / +2.4 / -1.3 / -0.5 % (median absolute 1.8 %); plane closing +5.3 / -1.7 / -12.2 / -11.3 %, 8.3 % median absolute. On these four cells the stock estimator is the better one, the opposite of the simulated sensors (below), and every policy that the simulation prefers (plane, global bias, tau = 2 mm: 8.3 % median absolute error, mean signed -5.0 to -6.9 %) makes the real cells worse.
* Real gate statistic against the simulated regimes (per-scene sigma, `gate_stat_reference.md`):

| scenes | N | sigma p10 / p50 / p90 (mm) | share > 12 mm (gate off) | share <= 2 mm | share <= 4.6 mm |
|---|---|---|---|---|---|
| nightgen iphone_v2 TRAIN+VAL (GT masks) | 425 | 2.23 / 4.72 / 13.07 | 0.16 | 0.05 | 0.49 |
| nightgen iphone_v2 TRAIN | 298 | 2.23 / 4.45 / 12.95 | 0.14 | 0.05 | 0.52 |
| DEV-40 (iphone-like MetaFood3D renders) | 40 | 2.92 / 8.27 / 13.65 | 0.30 | 0.03 | 0.30 |
| real scan 20261017_212836 (plate), all frames | 1 | 2.30 | 0 | 0 | 1 |
| real scan 20261017_213105 (paper towel), all frames | 1 | 4.49 | 0 | 0 | 1 |

The real sigma values (2.30 and 4.49 mm) sit at about the 12th and 48th percentile of the nightgen iphone_v2 scenes; the real phone's depth-noise estimate is in the lower half of the simulated range and never near the 12 mm limit that sends 14-16 % of simulated scenes to plane closing.

### F.4 Results: policy x sensor (GT masks, oracle names, tdsim s903xxx; policies fitted on nightgen iphone_v2 TRAIN+VAL; DEV = 29 scenes / 93 items, decisive; TEST = 28 scenes / 79 items, report-only; `results/corrfit_policy/policy.md|json`)
Check on the runs: stock = the lidarsim arms exactly where comparable (DEV, GT masks: iphone_v2 20.2 [13.0, 30.1] vs lidarsim 20.2 [13.0, 30.0]; v3 plate 17.6 [12.3, 23.3] vs 17.6 [12.3, 23.3]; noise-free 13.5 [9.2, 21.7] vs 13.5 [9.2, 21.1]; signed medians +17.6 / +7.2 as theirs), 172 items per sensor, the plane capture equals the stock volume on every gate-off item. Median per-item APE %, DEV [scene CI]:

| policy | iphone_v2 | lidar_v3 plate | v3b_low | v3b_nom | v3b_high | noise-free |
|---|---|---|---|---|---|---|
| stock gate | 20.2 [13.0, 30.1] | 17.6 [12.3, 23.3] | 18.3 [11.9, 23.3] | 17.1 [11.5, 26.4] | 20.9 [15.1, 30.9] | 13.5 [9.2, 21.7] |
| always carve | 23.5 | 21.5 | 20.3 | 19.8 | 24.4 | 16.2 |
| always plane closing | 10.1 [8.2, 13.9] | 12.2 [8.1, 18.1] | 12.3 [8.4, 18.1] | 11.8 [7.8, 17.6] | 17.5 [11.4, 22.9] | 10.6 [8.1, 13.5] |
| global bias | 13.4 | 16.4 | 12.6 | 15.3 | 17.2 | 14.8 |
| small_gbm, no labels | 8.5 [6.9, 13.9] | 15.0 [10.4, 20.2] | 12.1 [9.7, 15.0] | 12.7 [9.2, 17.1] | 15.3 [9.1, 20.7] | 9.8 [7.3, 15.2] |
| gate tau = 2 mm | 10.5 | 12.7 | 12.3 | 11.8 | 17.5 | 9.4 |

Signed median %, DEV: stock +17.6 / +7.2 / +11.3 / +13.5 / +13.9 / +9.2; plane +1.4 / +0.2 / +5.3 / +3.8 / +3.1 / -0.3; small_gbm +3.8 / -3.4 / -1.6 / -1.5 / +2.1 / +6.3; global bias +6.8 / -2.6 / +1.1 / +3.1 / +3.5 / -0.8; tau = 2 mm +2.4 / -0.9 / +3.5 / +3.8 / +3.1 / +2.7. Mean APE, TEST rows and every CI are in `policy.md`; TEST is report-only and ranks the policies the same way (worst-case TEST median: stock 17.8, carve 18.5, global bias 15.4, plane and tau 14.8, small_gbm 12.3).
Paired delta versus the stock gate, DEV mean per-item APE [scene CI] (iphone_v2 / v3 plate / v3b_low / v3b_nom / v3b_high / noise-free): plane -8.56 [-13.11, -4.18] / -5.20 [-8.81, -2.13] / -4.65 [-8.04, -1.72] / -5.95 [-9.66, -2.60] / -6.65 [-10.37, -3.16] / -4.35 [-8.33, -1.28]; small_gbm -11.87 [-16.93, -7.16] / -6.01 [-11.49, -1.46] / -7.75 [-13.36, -2.66] / -8.78 [-14.40, -3.89] / -9.86 [-15.18, -5.52] / -5.30 [-9.66, -1.54]; forced carve +3.0 to +4.1 worse in five of six sensors (CIs exclude 0 except noise-free). The differences of medians are smaller with wide CIs (plane vs stock -10.05 [-19.13, -2.38] under iphone_v2, -2.9 to -6.0 elsewhere with CIs reaching +1.6). Gate statistic per sensor (DEV sigma p10 / p50 / p90 mm): iphone_v2 2.6 / 5.3 / 13.5, v3 plate 1.7 / 4.2 / 13.6, v3b_low 1.9 / 5.5 / 12.8, v3b_nom 2.6 / 6.1 / 12.6, v3b_high 5.0 / 8.2 / 13.4, noise-free 0.1 / 0.6 / 12.4 (the gate does not open on noise-free depth, 66 % of scenes below 2 mm).

**Decision rule (declared in F.2).** Worst-case DEV median across the six sensors: stock 20.9, carve 24.4, global bias 17.2, plane 17.5, gate tau = 2 mm 17.5, small_gbm (no labels) 15.3 (all worst under v3b_high). Only small_gbm lies within 0.3 pp of the best, so the minimax policy is **small_gbm without labels (15.3)**, ahead of the 0-parameter plane closing (17.5). Sensor match rule: real sigma = 3.21 mm (geometric mean of 2.30 and 4.49); |log(sigma_sim / sigma_real)| = 0.28 (lidar_v3 plate), 0.50 (iphone_v2), 0.53 (v3b_low), 0.64 (v3b_nom), 0.94 (v3b_high), 1.63 (noise-free); the best-matching sensor is **lidar_v3 plate**, where the best policy is **always plane closing (12.2)**, then tau = 2 mm (12.7), small_gbm (15.0), global bias (16.4), stock (17.6), carve (21.5). The v3 plate preset is the one lidarsim later found mis-calibrated (its flat-patch RMS 0.62 mm vs 0.15 real); among the calibrated v3b levels the nearest is v3b_low, where small_gbm 12.1, plane 12.3, tau 12.3, global bias 12.6, stock 18.3.

### F.5 What the two follow-ups say together, and caveats
1. In every simulated sensor, including the calibrated v3b levels and the noise-free grid, the stock volume carries a signed median over-estimate of +7 to +18 % and plane closing, small_gbm and the global bias reduce mean APE by about 3 to 12 pp (mean-APE CIs exclude 0 for plane and small_gbm; median CIs often include 0). Forced carve and the stock gate are the two worst policies in five of six sensors (noise-free: the global bias, 14.8, is worse than stock, 13.5); worst to best by worst-case median: carve, stock, plane = tau, global bias, small_gbm. No sensor makes carve or stock the best policy, not even noise-free depth. The earlier NP result (carve best) used GT poses plus clean depth together on VAL nightgen scenes; here, with noise-free LiDAR depth but shipped poses on tdsim scenes, plane closing still wins, which suggests that pose error, not depth noise alone, is part of what the plane policy compensates (different scene sets, not tested).
2. On the only real data (N = 4 cells, two scans, two items, handbook-density truth) the ranking is reversed: stock = carve has +2.4 % mean signed error and 1.8 % median absolute error, plane closing -5.0 % and 8.3 %, the global bias -6.9 % and 8.3 %. The simulation's +7 to +18 % stock over-estimate is not seen on the real cells. Possible reasons, none tested: two compact solid items on a plate or towel versus 150+ varied MetaFood3D objects; real support surfaces (the towel is not a dish; the plane-closing underside correction removed 37 and 15 mL there); real depth noise and pose drift smaller than simulated; handbook-density truth. N = 4 cannot decide between them.
3. Therefore: do NOT ship any of plane closing, the gate-threshold variant, the global bias or small_gbm on simulated evidence alone. The minimax policy by the pre-declared rule is small_gbm without labels, and the best policy under the sensor that best matches the real depth-noise statistic is plane closing, but the real cells contradict both for the policies that move volumes down. The decisive evidence needed is more real weighed scans (several items, different dishes) run through stock, carve and plane closing, which this pipeline can now do in minutes (`corrfit_dual_real.py`).
4. Limits: GT masks and oracle names only in the sensor table (SAM masks not run); one scene set (57 tdsim scenes, 93 DEV items; the minimax CIs are wide, DEV worst-case medians have CIs of +-5 to 10 pp); policies fitted on nightgen (iphone_v2 stock sensing), none tuned on tdsim; small_gbm without labels is not applied to the real cells; the real sigma comes from 2 scans. A plumbing smoke test of `corrfit_dual_policy.py` was run on nightgen HELD-OUT rows used as a stand-in sensor (outputs in /tmp, not saved or used); it printed the policy medians on those rows (stock 22.2, plane 13.5, small_gbm 12.9 on half of them), so the held-out rows have now also been seen under the plane / tau policies; no decision depends on them.

The stored SAM-mask rung-B run files of the 25 DEV scenes (fetched from the cluster, sha256 manifest): `results/corrfit/raw/` (see its README.md).
