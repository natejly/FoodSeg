# Zero-shot density improvements: pre-registration (Z2 packing, Z3 multi-source table, Z4 global scale)

Written and committed BEFORE any Z2 / Z3 / Z4 parameter is fitted or any arm is scored. Context: `LIT_REVIEW.md` approaches 2, 3, 4. Constraint from the user: **zero-shot**. Nothing may need the user's own labelled data, a weighed example or a per-user calibration. Anything learned is fitted OFFLINE on benchmark data (MetaFood3D TUNE only) and frozen. "Weigh once" (`WEIGH_ONCE_PREREG.md`) is NOT part of this study.

Code (written after this commit): `pipeline/eval/zeroshot.py` (all arms, scoring, bootstrap), `pipeline/eval/fndds_cup_density.py` (builds the Z3 source file). Outputs `results/mass_model/zeroshot_*.json|csv`, write-up `ZEROSHOT.md`. CPU only, `OMP_NUM_THREADS=4`. Deviations go in a "Deviations" section of ZEROSHOT.md.

## Data, splits, conditions

- 290 MF3D non-bowl objects, 101 categories, matching level L1 (`SETTINGS["matching"]` default), stored F carved volume and geometry (`mass_model.geometry()`, `eval.user_hints.e1.load()`), exactly as `mass_model.py`.
- **TUNE / TEST** = the food-matching split: `results/food_matching/tune_keys.txt` / `test_keys.txt` (disjoint categories; 45 TUNE / 48 TEST non-bowl categories). Everything fitted uses TUNE rows only. TUNE is scored OUT OF FOLD (grouped 10-fold over TUNE categories, shuffle seed 20261130; each fold's parameters are fitted on the other folds). TEST is scored ONCE for all eligible arms, with parameters fitted on all of TUNE and frozen. No arm, rule or constant is changed after the TEST run.
- Names: **oracle** (category string) and **VLM** (stored crop-vote name, generic -> "food"). A fitted arm is fitted and scored on the same condition's names. F1 (typed names) is not run.
- Endpoints (per condition, per split):
  - **D** = density APE at the measured (sheet) volume = |mass(name, V_sheet) / w - 1| = end-to-end mass APE at the measured volume (identical quantity). Scored on the plausible objects (w / V in 0.2-1.6 g/mL, as `food_matching`).
  - **M** = end-to-end mass APE at the pipeline's stored carved volume (`mass_for(name, carved, fp, hh)`), all objects.
  - Each reported as median / mean / p90 APE. Baseline = L1 table.
- Paired category-cluster bootstrap (5,000 resamples of categories, seed 0) of arm minus L1 for median, mean and p90 separately. 95 % percentile CI. Negative = better.
- Sensitivity (reported, with one use in the decision rule below): the 38/35 alias-shaped categories (`results/food_matching/alias_shaped_categories.txt`) removed from SCORING (parameters still fitted on all TUNE), and (for fitted arms) also removed from fitting.

## Arms (all fixed here)

**L1** baseline. In every arm the table price is `mass_for(...)`; an arm multiplies the table mass by a factor or changes the table density row, never anything else. Kind = `infer_kind(name)` of the condition's name (pieces / pile / solid / single / puree / liquid / topping / leaf).

**Z2: packing-conditioned density, gated.** Gate: kind in {pieces, pile} (bulk rule, resolvable pieces); all other kinds get factor 1. Cue: fill ratio f = carved volume / (footprint x height / 10) from the stored geometry; this is the same quantity as `hull_feat.fullness` (V / (fp x h), `hull_excess.py:157`; `run_meal` stores it as `fill_ratio`). Rule: ln factor = clip(a + b (ln f - ln f0), -0.4, +0.4), f0 = median of f over gated TRAINING rows (recomputed per fold; frozen value from all TUNE for TEST). Monotone: b in [0, 1.5]. Fit by exhaustive grid, b in {0, 0.1, ..., 1.5}, a in {-0.30, -0.25, ..., +0.50}, minimising the mean absolute log error |ln(pred / w)| over gated training rows at the **M** target (the deployed volume). Two variants: **Z2** (a and b free, 2 parameters) and **Z2s** (a = 0, b free: "only the slope", the typical-fill density is untouched, 1 parameter). The same fitted factor is applied at the D endpoint (the cue comes from the scan, not from the volume used).

**Z3: multi-source density table.** Sources: (i) the existing L1 table; (ii) the existing FAO/INFOODS measured rows (matching level L1d, `data/density/bulk_density_fao.csv`, 15 rows, used verbatim, including its known cinnamon-roll defect which is NOT patched); (iii) **USDA FNDDS 2019-2020 household-measure portion weights**: `food_portion.csv` + `measure_unit.csv` + `survey_fndds_food.csv` from the one public archive FoodData_Central_survey_food_csv_2022-10-28 (sha256 e9a10d13...b958), the same release as the repo's nutrient table; (iv) AUSNUT 2023 density column if a public file can be fetched in at most 3 direct-download attempts; else reported as not obtained.
 - FNDDS portion -> density: a portion row counts only if its `portion_description` matches `^\s*<number>\s*(cup|tablespoon|teaspoon|fl oz|cubic inch)(, <modifier>)?$` (number = integer, decimal, fraction or "1 1/2"), the modifier contains none of {yield, dry, unpopped, melted, ice, equivalent, shell, bone}, no brackets. mL: cup 236.588, tablespoon 14.7868, teaspoon 4.92892, fl oz 29.5735, cubic inch 16.3871. density = gram_weight / (amount x mL); drop if outside 0.02-2.0 g/mL. Per FNDDS food code: median over its accepted portions (provenance kept per code: description, number of portions, each portion string and gram weight). Written to `data/density/fndds_cup_density.csv`. No MF3D weight, volume, density, category or name is read to build this file.
 - Name -> source row (the only mapping, no fuzzy extras): the EXISTING L1 matcher `nutrition.fndds_ranked(name, 1)` gives the top FNDDS entry. It is **accepted iff** (1) the entry's head token set equals the query's core token set (the matcher's own "hs == qs" exact-head criterion, with the matcher's own L1 stripping, aliasing and shape-word removal), and (2) its food code has a Z3 density. Otherwise the name is untouched (so "cinnamon roll" -> a "Cinnamon bun" entry with a different head is not taken). The "food" generic fallback is never touched.
 - Combination (bulk-density column only; `single` / `topping` kinds that use the material column are unchanged): let t = the L1 (or L1d) table row for the name, d_f = the FNDDS density. If the table match method is `exact` (the row is named like the query): density = geometric mean of the row's bulk density and d_f (average where several sources exist). Otherwise (synonym, fuzzy, kind or global median: a proxy row): density = d_f. `BULK_KIND_SCALE` is applied afterwards exactly as before. Provenance string appended to `density_source`.
 - Two arms: **Z3f** = L1 + FNDDS (+ AUSNUT if obtained); **Z3m** = L1d (FAO rows) + FNDDS (the full multi-source table). Z3 has no fitted parameter, so its TUNE numbers are plain (not out of fold).
 - Coverage is reported for MF3D oracle names, MF3D VLM names and the 551 Nutrition5k ingredient names (the audit universe), as number of names whose density changes, and the changed names are listed.

**Z4: global calibration.** Multiplicative scale on the table mass, fitted on TUNE M-target rows: ln s = median over training rows of (ln w - ln table mass). **Z4g** one global s over all kinds; **Z4k** one s per kind, a kind with fewer than 10 training rows uses the global s. Median is the L1-log-error optimum, i.e. a median-targeted scale (no mean-targeted variant). Same factor at D.

**Combinations** (only built from components whose single-arm TUNE out-of-fold M / VLM score (median + mean) / 2 is below L1's): **C1 = Z3f + Z2**, **C2 = Z3f + Z4k**, **C3 = Z2 + Z4k**, **C4 = Z3f + Z2 + Z4k**, and the same with Z2s / Z4g / Z3m where that component is the eligible one. A combination fits its parameters sequentially in the listed order (Z3 swap first, then Z2 on the swapped table, then Z4 on the Z2 residual), all inside the same fold.

## Decision (adoption into default `SETTINGS`)

One **decision arm** is chosen from the TUNE out-of-fold numbers BEFORE TEST is opened: the arm (single or combination) with the lowest TUNE M / VLM (median + mean) / 2. All other arms are reported on TEST but cannot be adopted (multiplicity control; 6 single arms and up to 4 combinations are in play).

The decision arm is adopted into the defaults iff on TEST, M endpoint, VLM names (deployed):
1. the paired category-bootstrap CI of the difference of MEDIANS or of MEANS excludes 0 on the negative side (upper bound < 0), AND
2. neither the median, the mean nor the p90 shows a significant regression (a CI entirely above 0) on M / VLM, M / oracle, or D / VLM, AND
3. the alias-removed-from-scoring point estimate of the improving statistic is not positive.
Otherwise it stays opt-in behind a `SETTINGS` key (default off). Z3 is adopted by making its matching level the default (like L1); Z2 / Z4 by default-on frozen parameters in a json read by `estimate_mass`. If any default changes, the full laptop suite is run (bare `python`, `cd pipeline && OMP_NUM_THREADS=4 python -m pytest tests -q`; server tests from the repo root).

## What would make this a non-result

- Fitted arms are fitted on 146 TUNE objects / 45 categories and scored on 155 TEST objects / 48 categories: the CIs will be wide. A point improvement with a CI containing 0 is reported as "not shown".
- MF3D weight / volume ground truth has about 8 implausible objects (not removed from M).
- The table was shaped on 35-38 MF3D categories (alias tables); the alias-removed sensitivity addresses it only partly.
- Z2's cue can be confounded with segmentation / carving quality; Z3 coverage on MF3D is expected to be small (the FAO attempt moved 2-4 MF3D names).
- No result here is a measurement on user data: this study cannot show the pipeline works on a new user's food, only on the MF3D categories out of fold / on the held-out half.
