# Learned density / mass estimator vs the table: pre-registration

Written and committed BEFORE any model is fitted or any out-of-fold number is computed. Code: `pipeline/eval/mass_model.py` (to be written after this commit). Everything below is frozen; deviations go in a "Deviations" section of RESULTS.md.

## Question

The binding error is bulk density (table at the right name and the true volume: about 13-15 % median APE on MF3D, mostly spread inside a category; `results/error_budget/MASS_BUDGET.md`, `results/food_matching/DENSITY_TABLE.md`). Does a small learned model, fitted on MF3D objects with measured weight and volume, beat the L1 table out of fold (grouped by food category), for density and for end-to-end mass and kcal? Is a median error below 10 % reachable per item or per dish?

## Data

MF3D non-bowl objects with measured weight and sheet volume (`eval.user_hints.e1.load()`, n = 290, 101 categories; `eval.food_matching.records()` gives the plausibility flag `noise` = weight / sheet volume outside 0.2-1.6 g/mL, 8 objects). Matching level L1 (`SETTINGS["matching"]` default). Group = lower-cased category.

Two targets, both log-space residuals on top of the table (so zero model = the table):
- **D (density):** y = ln(w / V_sheet). Table baseline = `mass_for(name, V_sheet, fp, hh) / V_sheet` (the food-matching benchmark's density APE). Train and score on the plausible objects only (n = 282), as in the matching benchmark.
- **M (mass at the pipeline's volume):** y = ln(w / carved volume), the stored F-run carved volume. Table baseline = `mass_for(name, carved, fp, hh)` (the E1 H0 convention). Train and score on all 290; plausible-subset (282) reported as sensitivity.

Prediction = table mass x exp(f(x)); APE = |pred / w - 1|. Density prediction = predicted mass / volume.

## Name conditions

- **oracle**: the category string (`name_o`).
- **VLM**: the stored crop-vote name (`name_v`, generic words -> "food"); the deployed condition.
- **F1**: the user is asked to type the name once (E1b simulator, MED noise, 5 seeds, fusion rule F1 `foodscan.name_fusion`, `e1b.arm_outcomes` path "H1|F1"); each object-seed is one row (1,450 rows), grouped by category. Per-seed rows are a name-noise augmentation, not independent objects: all CIs bootstrap categories.

The model for a condition is trained and scored on that condition's names (matched), never on GT names for a VLM-named test row.

## Features (no GT of any kind except the training target; nothing derived from a category's weight / volume)

1. `x_tab` = ln(table mass / volume used), the effective table density at that name and volume (L1 lookup, kind rule, BULK_KIND_SCALE, envelope ratio).
2. Kind one-hot (`infer_kind` of the name), mass-rule one-hot (envelope_bulk / solid_material / thin_layer), table density confidence, generic-name flag.
3. Hashed bag of words of the name, 32 buckets (`sklearn.feature_extraction.FeatureHasher`, binary).
4. Shape from the pipeline's stored geometry (`items_F.json`; no meshes are stored locally, so no mesh surface area: surface / volume is NOT used): ln carved volume, aspect = height / sqrt(footprint), compactness = carved / (footprint x height), envelope / carved, solid-estimate / carved, hidden / carved.
5. (set B only) The VLM's own density guesses from `results/food_matching/vlm_runs/mf3d.jsonl.gz`: ln `V1_*.bulk_density_g_ml` (unanchored guess), ln `V2_*.dens`, where `*` = the name condition (vlm / oracle); missing (generic name, 11 objects) -> `x_tab` plus a missing flag. Not available for the F1 condition (the VLM never saw the typed names): set B is not run there.

Feature sets: **S0** global scale only (intercept), **S1** + kind / rule, **S2** + name BoW, **S3** + shape, **S4 = A** (S1 + BoW + shape, the primary), **S5 = B** (A + VLM guesses). All include `x_tab` as a covariate (the model can reweight the table).

## Models

- **Ridge** on standardised features, residual target, alpha in {0.1, 1, 10, 100, 1000} (alpha -> infinity = the table; large alpha is in the grid).
- **GBM** (`sklearn.ensemble.GradientBoostingRegressor`, squared error, 100 trees, learning rate 0.05, subsample 0.8, seed 0), max_depth in {2, 3} x min_samples_leaf in {5, 15}, residual target.
- Nested CV: outer = 10 folds over categories (a seeded shuffle of categories, seed 20261130 + repeat); inner = 5 grouped folds inside the outer training categories; the inner criterion is the mean absolute log error (MAE of ln pred / ln true), closer to median APE than squared loss. Repeat 0 is the headline; repeats 1-2 for the primary arms only (stability).
- Arms: **ridge** (S4, alpha chosen by inner CV; this is the shippable arm), **gbm** (S4), **best-of** (inner CV also picks the family), and the ablations S0-S3 (ridge only) and S5 (ridge and gbm). Non-learned baselines: the table; table x one global constant (S0).

## Metrics

Out-of-fold median and mean APE of density (D) and of mass (M); kcal = mass x FNDDS kcal/100 g (L1 lookup, generic fallback for "food") against the sheet kcal. Flagged: the sheet kcal is weight x FNDDS value of the dataset's own food code, so kcal APE is partly circular (weight cancels where the codes agree). Paired difference of medians (learned minus table), 95 % CI from a category-cluster bootstrap (5,000 resamples).

## Decision rules

- **Primary endpoint:** M, VLM names, all 290 objects, ridge arm (S4), repeat 0: median APE difference vs the table, CI excluding 0 (upper bound < 0).
- **Opt-in switch** (`SETTINGS["learned_density"]`, default off) is added only if (i) the primary endpoint passes, (ii) the D / VLM-name difference has a negative point estimate, and (iii) the same primary comparison with the 35 alias-shaped categories (`results/food_matching/alias_shaped_categories.txt`) removed from scoring has a negative point estimate. The shipped model is the ridge arm refit on all objects (alpha by grouped CV on all). If only the GBM or best-of arm passes, it is reported but not shipped.
- It is never made the default (needs a confirmation set). No MF3D TEST/TUNE split is used for selection here: category-grouped CV is the only evaluation, and every arm choice above is fixed in this file. Nothing about the E1 held-out half is special; this study spends no held-out set.
- Sensitivity (reported, no decision): (a) alias-shaped categories removed from scoring (training on all), (b) removed from training and scoring; (c) plausible-GT subset for M; (d) leave-one-category-out for the primary arm.

## Dish level (model-based composition, NOT a measurement)

`results/robustness/compose.py` method (STRATA.md s.5): for each plated item, volume ratio (estimate / GT) x an independent density-name-kcal factor F drawn from an MF3D pool, true kcal/mass per mL drawn jointly with F. Here the F pool is rebuilt from this study's rows at the true sheet volume (oracle volume), under (a) the table and (b) the learned out-of-fold prediction, per name condition. Volume ratios: (1) dev C1 (`seg_upgrade/.../dev06ff8224`, 174 scenes, 552 items); (2) the fresh held-out 89 scenes (245 items) from `results/error_budget/runmeal_learned/score/fresh/model_sam__runmeal_sam/preds_items.csv`, `v_pipe` (run_meal) vs `v_learned` (run_meal + learned volume correction); the "C1 + learned correction" volume errors on the dev scenes themselves do not exist in `results/plated_volume/`, so set (2) is the stand-in and is a different scene set. Dish statistic = median over scenes of |dish total ratio - 1|, for mass and kcal; 2,000 replicates resampling scenes and the pool. Floors: volume perfect, density perfect, both.

## Answer format

For each condition (oracle, VLM, F1) and level (item, dish): median APE of mass and kcal vs 10 %, and the measured floor (oracle name + oracle volume, learned and in-sample category mean as an upper bound that leaks).
