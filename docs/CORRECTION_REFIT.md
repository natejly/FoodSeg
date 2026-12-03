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
