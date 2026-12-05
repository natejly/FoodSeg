# The mass and calorie stage: density, mass and kcal per gram after the volume stage (track PAR/kcal)

Status: section 0 (the declaration) was written by the planner of track PAR/kcal on 2026-12-05, about 07:45 CST, before any number of this track existed: no table of this track had been computed and no row of MAIN's single-food runs had been joined with a weight. Later sections are appended, never edited in place; a change to section 0 is a dated amendment at the end of the document.

## 0. Declaration

### 0.1 Question
The volume stage gives each item a volume and a name. The stage after it turns them into grams and kilocalories: mass = (a volume) x (a density), kcal = mass x (kcal per 100 g) / 100. Three questions:
1. **Interface.** Which volume does the mass rule take, and is it the volume that the volume stage reports and is scored on?
2. **Density.** At the TRUE volume and the TRUE name, how large is the mass error, how much of it is a wrong table value for the food (bias: fixable) and how much is variation between objects of the same food (spread: a floor for any rule that knows only the name)? Can a density estimator that needs no hand-made table row do as well or better on foods it has not seen?
3. **Energy density.** How large is the error of kcal per 100 g at the true name, and which part of it can be checked without the circularity noted in docs/KCAL_PATHS.md (the sheet's kcal is the dataset's own FNDDS code applied to the weight)?

### 0.2 Facts read from the frozen code before any number (`pipeline/foodscan/`, not changed by this track)
- `density_table.estimate_mass(name, kind, volume_envelope_ml, ...)`: kind `single` (a head noun of `WHOLE_HEADS` with no word of `PILE_WORDS`) and kind `topping` use mass = volume / `ENVELOPE_RATIO[kind]` x MATERIAL density (the ratio is 1.28 for `single`; a topping lower than 4 mm uses the thin-layer rule); every other kind uses mass = volume x BULK density (x 0.87 for kind `solid`, `BULK_KIND_SCALE`).
- Carve path (`volume.item_volume_result` with `carved_ml`): the reported `volume_ml` is the carved volume; the mass rule takes `mass_volume_ml` = carved x 1.28 for `single`, else carved (`carved_mass_volume`), so a `single` item ends as carved x material density.
- Plane-closing path: the reported `volume_ml` is `underside_corrected_ml(envelope)`, while "the mass rule keeps the raw envelope" (`volume_envelope_ml`; comment in `item_volume_result`, and `main.py` reads `mass_volume_ml` with the envelope as its default). So on this path the mass rule does not see the volume that is reported and scored; for `single` it divides the raw envelope by the constant 1.28 instead.
Consequence to be measured, not assumed: on the plane-closing path the mass error is not "volume error plus density error", and a change of the volume stage (MAIN/voldial) reaches the mass only through the carve path.

### 0.3 Data, truth, split
- **Truth**: MetaFood3D sheet weight (g), closed-mesh volume (mL), sheet kcal; true density d = weight / volume; true energy density = kcal / weight. Objects flagged `mass_suspect` are left out of the primary numbers and shown in a second line.
- **Development universe POOL**: the objects of `results/poolwide/v2/pool_v2_index.jsonl` (345 objects in 75 categories, closed meshes; that pool keeps densities of 0.25 to 1.3 g/mL only, which is stated with every table). A second, wider universe (the objects of `results/error_budget/mass/rows_after.csv`, or the sheet itself where it can be read) is reported next to it if it can be built at small cost.
- **EASY-single**: `results/mf3d/easy_objects.tsv` and the split by whole category `results/voldial/easy_split_v2.tsv`, both of MAIN's branch (DEV 22 categories, TEST 11: avocado, bagel, baked potato, bell pepper, cabbage, cauliflower, chicken wings, egg, lychee, shrimp, tomato). **The 11 TEST categories are test data for this track.** Their objects are removed by the loader, from the pool as well, before anything is computed or printed; nothing of them enters a fit, a table or a look before the freeze of 0.8. MAIN's rows of the single-food runs (`results/voldial/round1/r1_items.csv` and the later rounds) hold DEV scenes only.
- **Unit of independence**: the food family (the project's merge map of categories; a category outside the map is its own family). Leave-one-out folds and bootstrap clusters use that unit. Intervals: 95 % percentile bootstrap, 10 000 resamples of whole families, generator `numpy.random.default_rng(20261205)`.
- Not read and not run: any scene of s996000 to s997999, the train development set, bowls.

### 0.4 Measures
Per object and estimator: predicted mass, APE = 100 x |pred / true - 1|, signed error = 100 x (pred / true - 1), log ratio ln(pred / true). Per table cell: median APE (primary), mean APE, 90th percentile of APE, median signed error, each with the interval of 0.3; the number of objects and of families is printed with every cell. Paired comparison of two estimators on the same objects: the difference of the medians, and the median of the per-object APE differences, both with intervals; when their signs differ the cell is flagged DISAGREE and no "better" or "worse" word is printed. Split of the log error into between-family and within-family variance by the one-way random-effects estimate (two or three objects per category inflate the naive between-family share).

### 0.5 Stage K0: where the shipped rule stands (measurement only, nothing is chosen)
**K0a, truth only.** For every object of the universe: the shipped mass with the TRUE volume in the place of the carved volume (the convention of `eval/mass_budget.py`) and the TRUE name (the pool's `name`); the shipped kcal per 100 g for that name against the object's own value; kcal at true volume. Tables: all objects; by shipped kind; by FNDDS food group (first digit of the object's food code); by the way the density row was matched (exact, synonym, contain, fuzzy, kind median, global median); EASY DEV categories against the rest; per family. Reference lines: (F) the mean density of the other objects of the same category, leave-one-out: the floor for a rule that knows only the name; (K) one constant density, the median of the training families, leave-one-family-out.
**K0b, MAIN's DEV rows.** For each DEV item row of round 1 at the shipped sensing (rung B, stock knob set), both mask sources, three captures, two sensors: the mass the frozen rule gives on each path (carve: the rule on `carved_mass_volume(v_carve, kind)`; plane closing: the rule on the raw envelope `v_env`; shipped gate: the path the gate took), against the sheet weight; and next to it the same rule fed with the REPORTED volume of that path through the carve convention (so that `single` = reported volume x material density). Budget per cell: volume alone (reported volume x true density), density alone (true volume x shipped density), both together, and the interface difference above. Kcal the same way against the sheet kcal. Open-licence objects have no weight truth and are left out of mass and kcal.
**Gate GK1 (identity).** Mass and kcal are computed by calling the frozen functions themselves (`foodscan.main._price`, or exactly the calls it makes), not by a re-implementation; where a stored result of the frozen chain carries the volume its mass rule took, the track's code reproduces the stored mass item by item to 1e-6 g. **Gate GK2 (K0b).** The volume error cells of the three paths computed from the rows equal MAIN's published cells of `results/voldial/round1/tables/` on the same items.

### 0.6 Stage K1: density estimators, declared now, scored later by leave-one-family-out on the universe at TRUE volume
Each takes the name and nothing of the object; every fitted constant is fitted on the training families of the fold only.
- **S**: the shipped rule (nothing fitted here; its table rows and aliases were partly shaped on MetaFood3D categories, docs/DENSITY_AGENT.md, so S is favoured and the comparison is conservative for the others).
- **K**: one constant (the median of the training families' densities, each family counted once by its geometric mean).
- **Mk, Mg**: the median density of the training families of the same class; class = shipped kind (Mk) or FNDDS food group of the nutrition row that the NAME matches (Mg). A class with fewer than 5 training families, or a name without a matched food code, uses K.
- **C0**: composition density with no air. From the nutrition row that the name matches (the row the kcal lookup uses): protein, fat and carbohydrate per 100 g; ash fixed at 1 g; water by difference (not below 0; ash is reduced first when the three exceed 99 g). Component densities of Choi and Okos (1986) at 20 degrees C, in g/mL: water 0.99574, protein 1.31953, fat 0.91724, carbohydrate 1.59289, ash 2.41819 (fibre is inside carbohydrate in this table). Density = 100 / sum over components of (grams / component density). No fitted constant.
- **C1a, C1k, C1g**: C0 times an air factor = the median over training families of (true density / C0 density): one factor for all (C1a), one per shipped kind (C1k), one per FNDDS food group (C1g); the 5-family back-off as above (to C1a).
- **Bsc**: the geometric mean of S and C1g. **Gsc**: S where its density row was matched exactly or by synonym, C1g otherwise.
- Diagnostic only, not deployable: the C estimators with the object's own sheet composition in the place of the matched row; F of 0.5.
**Selection rule, fixed now.** Score = median APE of the mass at true volume over the leave-one-family-out predictions of the POOL universe. An estimator replaces S only if the interval of the paired difference (estimator minus S, difference of the medians) lies entirely below 0 and the median of the per-object differences has the same sign; among several such, the lowest score, then the fewest fitted constants. Otherwise S stays and the result reads "no estimator beats the shipped table at the level of a new food". Estimators added after the K0 tables have been seen are allowed, are labelled post-K0, and count as confirmed only by the TEST scoring of 0.8.
Prior, stated honestly: docs/KCAL_PATHS.md found no conversion that beats the adopted chain on single items, and results/error_budget/MASS_BUDGET.md puts the floor for a name-only rule near 10 % median.

### 0.7 Stage K2 (kcal per 100 g) and stage K3 (a range per item)
K2: from the K0a tables, the names whose row is more than 10 % from the object's own value, split into no row (fallback), another food's row, and a preparation-state difference (raw against cooked, skin, coating); candidate rules are declared in an amendment before they are scored. K3: a range for mass and kcal per item from the leave-one-family-out log errors (split-conformal, 80 % nominal), its coverage measured on held-out families and then on TEST.

### 0.8 Freeze and the one TEST scoring
Before TEST is opened this document gets a dated freeze section naming the commit, the estimator, every constant and the range half-widths. Then the objects of the 11 TEST categories are scored ONCE: at true volume (truth tables only) by this track and, in agreement with MAIN, on the TEST rows of the volume configuration that MAIN freezes. No number of the TEST categories is produced before that.

### 0.9 Limits known now
Simulated scans and dataset truth: the true density carries the mesh-volume error of a photogrammetry scan and a weight to 1 g. The kcal truth is circular with FNDDS. The universe is the pool (densities of 0.25 to 1.3 g/mL kept). Two or three objects per category. TEST is 10 categories with weights (lychee has none). Real foods: two scans. Nothing here changes the frozen configuration; a rule that wins is offered to MAIN as a re-pricing function.

## 1. Stage K0a: the shipped rule at true volume and true name

Written 2026-12-05 from the files of `results/par_kcal/k0a/`. Measurement only: the frozen mass and kcal rule is given the TRUE volume and the TRUE name, and nothing is chosen or tuned. Every number below is copied from `tables.md`, `tables.json`, `per_family.csv`, `gates.json`, `indep_check.txt` or `pytest_k0a.txt` of that folder; `results/par_kcal/scripts/k0a_doccheck.py` checks this (its printout is `doccheck.txt` in the same folder).

### 1.1 What was run

**Commits.** Declaration `6e5283e4`, amendment A1 `7e098d96`, inputs `ba778119`, code, tests and results `1a99bd3d`; this section, `pytest_k0a.txt`, `doccheck.txt` and the check script come in the commit after that. Code: `pipeline/eval/par_kcal_truth.py` (run: `run_py.sh mod par_kcal_truth run`), tests `pipeline/tests/test_par_kcal_truth.py`, independent recomputation `results/par_kcal/scripts/k0a_indep.py`. The frozen code has no override for its data folder, so the nutrition tables are read through two symbolic links in the worktree (`data/fndds` and `data/nutrition_local.csv`, pointing to the gitignored files of the main checkout; git does not see them).

**Universe (amendment A1).** The pool index has 345 objects. The loader removed 161 of them before anything was computed, written or printed, and printed only that count: the 135 held-out meshes of `SPLIT_v2.json` (key `meshes`, split test) and 26 objects of the 11 TEST categories among the remaining train and val meshes. 184 objects are kept and every one has a weight and a volume. 18 of them are `mass_suspect` and are left out of the primary lines; a second line shows them. The primary lines cover 166 objects in 36 families. The 184 objects lie in 37 categories and 37 families: in this universe no merge group keeps more than one of its categories, so every family is one category and the family bootstrap and a category-level split coincide. The wider universe is not built (amendment A1). No scene, plate or bowl is involved: single objects at their true volume.

**Pricing.** Each object goes through the frozen call `foodscan.main._price` on an item built the way `frozen_run._reprice` builds it: kind from `infer_kind(true name)`, mass volume from `carved_mass_volume(true volume, kind)`, matching level L1b, no GPT, kcal fallback on with no LLM endpoint (an unpriced name would get the flagged generic median and is counted).

**Coverage of the names.** No name falls to a kind median or the global median of the density table, no name gets the generic kcal median, and none is priced by an LLM or GPT (counts in `gates.json`). The density row was matched by synonym for 142 objects, exactly for 30 and by fuzzy match for 12 (no name matched by containment). The kcal per 100 g comes from the local nutrition table for 57 objects and from FNDDS for 127.

**EASY-DEV.** 58 objects of the pool lie in the 12 EASY-DEV categories; 27 of them are MAIN's EASY-DEV objects by id, in 12 categories (the count amendment A1 gives).

**Reference lines.** F is the mean true density of the other objects of the same category. K is one constant per object: the median over the other families of the family's geometric-mean true density (leave-one-family-out). Objects flagged `mass_suspect` never train either line, also in the with-suspect line. F is blank for the one object whose category has no other clean object, so the F cells have 165 objects.

**Measures and intervals** as in section 0.4: median APE (primary), mean, 90th percentile, median signed error, 95 percent percentile intervals from a bootstrap over whole families, 10000 resamples, `numpy.random.default_rng(20261205)`, a fresh generator per cell. A cell with fewer than 5 families is marked with a dagger. Added to the brief, and labelled as such: the row "on the objects where line F is defined" (so that the shipped rule and F are compared on the same objects), table T6 (by source of the kcal per 100 g), the kcal columns of the per-family file, and the variance split at category level.

### 1.2 Gates

**GK1 (identity): PASS.** 184 objects checked. For every object the mass from `_price` equals the mass from a direct call of `estimate_mass` on the same inputs (largest absolute difference 0.0 g), and the kcal from `_price` equals the direct `local_per100g` value times the mass up to rounding error (`gates.json`, `max_abs_kcal_diff`). The kind agrees for every object. The hand-made item (an apple of 100 mL) gets 85.0 g from both. The stored-result part of GK1 (a stored frozen run reproduced to `1e-6 g`) belongs to K0b and is not tested here.

**Frozen data.** The sha256 of `bulk_density.csv`, `bulk_density_fao.csv`, `nutrition_local.csv` and the FNDDS csv all equal the values of the frozen configuration, and `pipeline_fingerprint()` of the code in use equals the frozen value (`ff8cacd5195d8d8f68f8b6895e1df376b73291b1c6601a23a4d19969acb3dbdb`). Settings read from the code in use: matching level L1b, kcal fallback `auto`, GPT assist off, `OPENAI_BASE_URL` unset, no fallback cache file in use.

**Independent check.** `k0a_indep.py` (standard library only) reads only `rows.csv`, `tables.json` and `per_family.csv` and recomputes, from the raw columns, every cell's n, number of families, number of suspect objects, median, mean, 90th percentile and median signed error, the two reference lines, the variance splits and the per-family file: 4491 checks, 0 mismatches (`indep_check.txt`). The bootstrap intervals are not recomputed. Unit tests: 10 passed (`pytest_k0a.txt`), including both guards of the loader on a fake pool and, on the real index, that no kept object lies in a TEST category or in a mesh that is not train or val.

### 1.3 Tables

Copied from `tables.md` (the table numbers are those of that file). APE and signed error are in percent. "primary" leaves out the `mass_suspect` objects, "with suspect" has all objects. A dagger marks fewer than 5 families (the interval is not meaningful).

**T1. All objects.** The two kcal rows "kcal per 100 g" and "kcal at the true mass" are the same numbers by construction (the lookup alone).

| subset | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| shipped rule: mass at true volume and true name (primary) | 166 | 36 | 10.6 [7.5, 13.9] | 13.6 [11.0, 16.4] | 29.7 [27.1, 33.5] | -1.8 [-9.1, 1.6] |
| shipped rule on the objects where line F is defined (primary) | 165 | 35 | 10.6 [7.4, 14.0] | 13.6 [11.0, 16.4] | 29.7 [27.1, 33.5] | -1.8 [-9.2, 1.4] |
| line F: mean density of the other objects of the category (primary) | 165 | 35 | 5.5 [3.8, 8.6] | 9.9 [7.4, 12.8] | 24.6 [18.2, 32.5] | -0.1 [-1.1, 0.6] |
| line K: one constant density (median of the other families) (primary) | 166 | 36 | 22.0 [16.0, 28.0] | 38.8 [25.8, 54.0] | 102.4 [56.5, 150.8] | 0.4 [-10.6, 23.2] |
| shipped kcal per 100 g for the true name (primary) | 164 | 36 | 8.2 [3.2, 12.8] | 11.0 [7.2, 15.3] | 24.8 [18.3, 48.5] | 0.0 [-8.2, 0.0] |
| kcal at true volume (shipped mass x shipped kcal per 100 g) (primary) | 164 | 36 | 16.0 [11.9, 22.8] | 20.2 [16.2, 24.5] | 40.1 [34.9, 50.3] | -7.6 [-15.4, -2.7] |
| kcal at the true mass with the shipped kcal per 100 g (the lookup alone) (primary) | 164 | 36 | 8.2 [3.2, 12.8] | 11.0 [7.2, 15.3] | 24.8 [18.3, 48.5] | 0.0 [-8.2, 0.0] |
| shipped rule: mass at true volume and true name (with suspect) | 184 | 37 | 11.7 [8.9, 14.8] | 16.2 [12.8, 20.6] | 31.4 [27.6, 35.4] | -2.4 [-10.0, 1.3] |
| shipped rule on the objects where line F is defined (with suspect) | 177 | 35 | 11.1 [8.5, 14.1] | 15.9 [12.4, 20.3] | 30.9 [27.3, 35.6] | -1.8 [-9.1, 1.6] |
| line F: mean density of the other objects of the category (with suspect) | 177 | 35 | 6.5 [4.3, 9.4] | 12.7 [9.0, 17.3] | 30.9 [20.0, 37.9] | -0.1 [-0.8, 0.8] |
| line K: one constant density (median of the other families) (with suspect) | 184 | 37 | 21.6 [15.1, 27.0] | 38.2 [26.3, 52.6] | 102.7 [59.5, 140.5] | 1.6 [-10.2, 20.8] |
| shipped kcal per 100 g for the true name (with suspect) | 182 | 37 | 7.0 [2.3, 11.5] | 10.3 [6.6, 14.5] | 24.6 [14.8, 48.5] | 0.0 [-8.2, 0.0] |
| kcal at true volume (shipped mass x shipped kcal per 100 g) (with suspect) | 182 | 37 | 16.1 [13.0, 23.7] | 22.2 [17.7, 27.0] | 40.9 [35.2, 53.3] | -7.8 [-15.2, -3.6] |
| kcal at the true mass with the shipped kcal per 100 g (the lookup alone) (with suspect) | 182 | 37 | 7.0 [2.3, 11.5] | 10.3 [6.6, 14.5] | 24.6 [14.8, 48.5] | 0.0 [-8.2, 0.0] |

**T2. By shipped kind, mass at true volume.**

| subset | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| pieces | 99 | 21 | 14.7 [11.1, 20.4] | 17.2 [14.6, 20.3] | 32.0 [27.5, 36.1] | -2.4 [-12.6, 6.9] |
| pieces (with suspect) | 105 | 21 | 14.7 [11.7, 19.4] | 18.1 [15.9, 20.6] | 34.5 [29.0, 40.4] | -3.1 [-12.3, 6.9] |
| pile | 8 | 4† | 18.8 [11.9, 31.0] | 19.3 [10.6, 27.8] | 31.0 [15.9, 31.1] | -18.8 [-31.0, 11.9] |
| pile (with suspect) | 14 | 5 | 25.7 [11.9, 31.2] | 22.3 [11.8, 27.3] | 31.6 [17.6, 33.4] | -25.7 [-31.2, -2.6] |
| puree | 7 | 1† | 4.8 [4.8, 4.8] | 7.8 [7.8, 7.8] | 14.4 [14.4, 14.4] | 2.8 [2.8, 2.8] |
| single | 32 | 7 | 2.0 [0.8, 4.1] | 3.5 [2.0, 5.9] | 6.4 [4.8, 14.7] | 0.3 [-0.7, 2.0] |
| single (with suspect) | 36 | 7 | 2.5 [1.4, 4.8] | 13.0 [2.6, 32.8] | 10.4 [6.4, 163.8] | 0.6 [-0.7, 2.1] |
| solid | 20 | 3† | 11.1 [4.9, 15.5] | 11.1 [5.2, 14.9] | 18.2 [10.2, 19.6] | -11.1 [-15.5, -4.6] |
| solid (with suspect) | 22 | 3† | 11.7 [5.3, 15.5] | 11.6 [7.7, 14.9] | 18.7 [16.0, 19.6] | -11.1 [-15.5, -4.6] |

**T3. By FNDDS food group (first digit of the object's own food code), mass at true volume.**

| subset | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| 2 meat, poultry, fish | 39 | 8 | 11.2 [6.4, 15.5] | 12.8 [8.9, 17.1] | 26.7 [16.6, 30.5] | -4.6 [-11.9, 10.2] |
| 2 meat, poultry, fish (with suspect) | 42 | 8 | 11.7 [9.0, 15.5] | 14.3 [10.4, 18.4] | 27.2 [18.1, 30.7] | -4.4 [-11.9, 10.2] |
| 3 eggs | 7 | 1† | 4.8 [4.8, 4.8] | 7.8 [7.8, 7.8] | 14.4 [14.4, 14.4] | 2.8 [2.8, 2.8] |
| 4 legumes, nuts, seeds | 8 | 2† | 10.0 [9.2, 15.6] | 13.7 [9.5, 17.9] | 22.8 [10.6, 33.5] | -1.0 [-9.2, 15.6] |
| 4 legumes, nuts, seeds (with suspect) | 9 | 2† | 10.6 [9.3, 15.6] | 13.5 [9.9, 17.9] | 21.3 [11.7, 33.5] | -8.9 [-9.3, 15.6] |
| 5 grain products | 60 | 14 | 13.4 [12.0, 19.3] | 16.8 [13.4, 20.9] | 34.3 [24.5, 45.6] | -8.5 [-14.1, 1.4] |
| 5 grain products (with suspect) | 62 | 14 | 14.1 [12.6, 19.3] | 17.9 [15.2, 21.5] | 36.4 [27.2, 49.1] | -9.2 [-14.8, 1.1] |
| 6 fruits | 31 | 6 | 2.0 [0.8, 24.7] | 8.7 [1.8, 17.4] | 31.0 [4.8, 34.6] | -0.2 [-24.7, 0.9] |
| 6 fruits (with suspect) | 33 | 6 | 2.5 [1.1, 19.7] | 8.8 [2.6, 17.2] | 30.9 [6.1, 34.6] | -0.2 [-19.7, 1.1] |
| 7 vegetables | 21 | 5 | 7.7 [5.5, 26.0] | 14.7 [8.5, 21.9] | 27.8 [25.5, 29.6] | 2.1 [-25.1, 6.9] |
| 7 vegetables (with suspect) | 31 | 6 | 16.9 [6.7, 27.5] | 26.3 [13.0, 43.6] | 31.6 [27.3, 163.8] | -3.1 [-26.0, 6.9] |

**T3 (kcal). The same groups, shipped kcal per 100 g for the true name against the object's own value.**

| subset | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| 2 meat, poultry, fish | 39 | 8 | 10.3 [0.0, 20.5] | 11.7 [5.1, 17.9] | 25.3 [11.5, 27.0] | -2.4 [-20.5, 1.5] |
| 2 meat, poultry, fish (with suspect) | 42 | 8 | 10.9 [0.0, 20.5] | 11.6 [5.3, 17.6] | 24.8 [10.3, 27.0] | -2.7 [-20.5, 0.0] |
| 3 eggs | 7 | 1† | 53.5 [53.5, 53.5] | 50.7 [50.7, 50.7] | 57.5 [57.5, 57.5] | -53.5 [-53.5, -53.5] |
| 4 legumes, nuts, seeds | 8 | 2† | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| 4 legumes, nuts, seeds (with suspect) | 9 | 2† | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| 5 grain products | 59 | 14 | 5.7 [1.5, 18.8] | 10.0 [5.8, 14.2] | 21.5 [16.3, 25.9] | 0.0 [-1.6, 4.4] |
| 5 grain products (with suspect) | 61 | 14 | 5.7 [1.2, 18.8] | 10.1 [5.7, 14.4] | 21.5 [15.8, 25.9] | 0.0 [0.0, 6.0] |
| 6 fruits | 30 | 6 | 8.2 [0.0, 14.8] | 7.2 [3.6, 10.8] | 14.8 [8.2, 14.8] | -6.8 [-14.8, 0.0] |
| 6 fruits (with suspect) | 32 | 6 | 8.2 [0.0, 14.8] | 7.4 [3.6, 11.1] | 14.8 [8.2, 14.8] | -6.8 [-14.8, 0.0] |
| 7 vegetables | 21 | 5 | 10.0 [0.0, 13.2] | 8.3 [2.8, 12.4] | 13.2 [10.0, 13.2] | -10.0 [-12.8, 13.2] |
| 7 vegetables (with suspect) | 31 | 6 | 0.0 [0.0, 12.8] | 5.6 [1.4, 10.6] | 12.8 [5.1, 13.2] | 0.0 [-12.8, 0.0] |

**T4. By the way the density row was matched, mass at true volume.**

| subset | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| exact | 29 | 8 | 13.0 [11.1, 29.7] | 19.9 [13.2, 27.4] | 36.0 [23.9, 51.6] | -11.1 [-29.7, 6.9] |
| exact (with suspect) | 30 | 8 | 15.6 [11.9, 29.7] | 21.0 [15.6, 27.7] | 38.9 [31.0, 53.5] | -11.6 [-29.7, 6.9] |
| synonym | 126 | 26 | 9.4 [5.5, 14.0] | 12.3 [9.5, 15.1] | 27.5 [24.4, 30.5] | -0.6 [-9.1, 2.2] |
| synonym (with suspect) | 142 | 27 | 10.4 [6.9, 14.8] | 15.4 [11.1, 20.7] | 30.4 [27.0, 33.7] | -1.1 [-9.3, 2.1] |
| fuzzy | 11 | 2† | 13.3 [10.6, 13.3] | 11.9 [10.9, 13.2] | 18.4 [18.3, 24.5] | 1.1 [-13.3, 10.6] |
| fuzzy (with suspect) | 12 | 2† | 13.4 [13.3, 13.5] | 14.9 [13.2, 16.1] | 23.9 [23.9, 38.6] | -0.2 [-13.3, 7.7] |

**T5. EASY-DEV categories against the rest, mass at true volume.**

| subset | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| EASY-DEV categories (every pool object in them) | 52 | 12 | 6.8 [2.5, 24.4] | 12.4 [7.3, 18.1] | 29.7 [24.5, 34.3] | -1.1 [-20.6, 2.3] |
| EASY-DEV categories (every pool object in them) (with suspect) | 58 | 12 | 7.4 [3.2, 21.4] | 17.4 [8.6, 29.3] | 30.6 [25.0, 86.6] | -0.7 [-16.6, 2.6] |
| of these: MAIN's EASY-DEV objects (by id) | 24 | 11 | 7.4 [4.1, 27.5] | 14.5 [7.7, 21.0] | 31.1 [23.8, 35.0] | -2.8 [-27.5, 3.9] |
| of these: MAIN's EASY-DEV objects (by id) (with suspect) | 27 | 12 | 7.7 [4.1, 27.5] | 19.4 [9.2, 35.0] | 32.5 [24.4, 138.0] | -3.1 [-26.0, 3.9] |
| all other categories | 114 | 24 | 11.8 [9.0, 14.5] | 14.1 [11.3, 17.3] | 29.3 [23.2, 35.6] | -2.3 [-10.0, 3.4] |
| all other categories (with suspect) | 126 | 25 | 12.7 [10.1, 15.1] | 15.7 [13.0, 18.7] | 31.7 [27.2, 36.7] | -4.6 [-11.6, 2.4] |

**T6. By the source of the shipped kcal per 100 g, kcal per 100 g.**

| subset | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| local | 52 | 11 | 10.0 [4.7, 14.8] | 11.1 [6.8, 15.5] | 20.5 [12.8, 24.8] | -9.3 [-14.8, -3.3] |
| local (with suspect) | 56 | 11 | 10.0 [4.7, 14.8] | 10.7 [6.3, 15.1] | 20.5 [12.8, 24.8] | -8.6 [-14.8, -3.3] |
| fndds | 112 | 25 | 5.1 [0.0, 11.5] | 10.9 [5.8, 17.2] | 27.0 [18.8, 53.5] | 0.0 [0.0, 0.0] |
| fndds (with suspect) | 126 | 26 | 3.2 [0.0, 11.5] | 10.1 [5.3, 16.0] | 26.5 [15.8, 53.5] | 0.0 [0.0, 0.0] |

**T7. Between-family and within-family variance (one-way random-effects estimate).** The two units give the same numbers because every family is one category here.

| line | variable | unit | n obj | groups | mean | var between | var within | between share (ICC) [95% CI] | naive between share | sd between | sd within |
|---|---|---|---|---|---|---|---|---|---|---|---|
| primary | mass_lnratio | family | 166 | 36 | -0.0592 | 0.0216 | 0.0152 | 58.7 [41.6, 71.2] | 67.0 | 0.147 | 0.123 |
| primary | mass_lnratio | category | 166 | 36 | -0.0592 | 0.0216 | 0.0152 | 58.7 [41.6, 71.2] | 67.0 | 0.147 | 0.123 |
| primary | ln_d_true | family | 166 | 36 | -0.3408 | 0.1314 | 0.0152 | 89.6 [80.4, 94.4] | 91.6 | 0.362 | 0.123 |
| primary | ln_d_true | category | 166 | 36 | -0.3408 | 0.1314 | 0.0152 | 89.6 [80.4, 94.4] | 91.6 | 0.362 | 0.123 |
| with_suspect | mass_lnratio | family | 184 | 37 | -0.0586 | 0.0243 | 0.0303 | 44.5 [29.9, 59.0] | 54.9 | 0.156 | 0.174 |
| with_suspect | mass_lnratio | category | 184 | 37 | -0.0586 | 0.0243 | 0.0303 | 44.5 [29.9, 59.0] | 54.9 | 0.156 | 0.174 |
| with_suspect | ln_d_true | family | 184 | 37 | -0.3416 | 0.1125 | 0.0303 | 78.8 [62.7, 87.9] | 82.6 | 0.335 | 0.174 |
| with_suspect | ln_d_true | category | 184 | 37 | -0.3416 | 0.1125 | 0.0303 | 78.8 [62.7, 87.9] | 82.6 | 0.335 | 0.174 |

**T8a. The ten families with the largest positive bias (shipped density too high), with n.**

| family | n | kind(s) | density row used (value) | true density gmean | bias % | within-family sd of ln d | kcal/100 g bias % |
|---|---|---|---|---|---|---|---|
| Crab cake | 4 | pieces | fish cake (1.000) | 0.797 | 25.5 | 0.061 | -1.9 |
| Tofu | 4 | pieces | tofu (1.048) | 0.892 | 17.5 | 0.095 | 0.0 |
| Corn dog | 5 | pieces | burrito (0.800) | 0.687 | 16.5 | 0.070 | 0.0 |
| Tortilla | 2 | pieces | pita bread (0.500) | 0.442 | 13.2 | 0.164 | -7.5 |
| Lasagna | 1 | pile | lasagna (0.955) | 0.853 | 11.9 |  | 8.6 |
| Broccoli | 7 | pieces | broccoli florets (0.659) | 0.593 | 11.2 | 0.078 | -12.8 |
| Cinnamon_Roll | 6 | pieces | cornbread (0.433) | 0.391 | 10.7 | 0.060 | 21.5 |
| Burger | 5 | pieces | ground beef cooked (0.571) | 0.519 | 10.0 | 0.088 | 3.6 |
| Pizza | 3 | pieces | pizza slice (0.550) | 0.523 | 5.2 | 0.295 | 5.8 |
| Carrot | 4 | single | carrots sliced cooked (1.050) | 1.008 | 4.1 | 0.143 | 1.3 |

**T8b. The ten families with the largest negative bias (shipped density too low), with n.**

| family | n | kind(s) | density row used (value) | true density gmean | bias % | within-family sd of ln d | kcal/100 g bias % |
|---|---|---|---|---|---|---|---|
| Cake | 4 | pieces | cake (0.415) | 0.676 | -38.6 | 0.311 | -18.8 |
| Strawberry | 3 | pile | strawberries (0.609) | 0.878 | -30.6 | 0.011 | -8.6 |
| Onion | 3 | pieces | onion chopped (0.676) | 0.919 | -26.4 | 0.024 | 0.0 |
| Muffin | 5 | pieces | muffin (0.400) | 0.539 | -25.8 | 0.185 | -4.1 |
| Tomato_slice | 4 | pieces | tomato chopped (0.761) | 1.013 | -24.9 | 0.072 | -10.0 |
| Melons | 6 | pieces | cantaloupe cubes (0.676) | 0.884 | -23.6 | 0.177 | -0.6 |
| Cookies | 5 | pieces | cookie (0.600) | 0.765 | -21.5 | 0.076 | 4.8 |
| Pancake | 5 | pieces | cornbread (0.433) | 0.521 | -16.9 | 0.164 | 6.7 |
| Pasta_mixed_dishes | 2 | pile | pasta mixed dish (0.675) | 0.800 | -15.6 | 0.105 | -17.1 |
| Meatloaf | 5 | solid | steak beef (0.922) | 1.085 | -15.0 | 0.053 | 16.1 |

All 37 families, with their kinds, density rows, true density and kcal bias, are in `per_family.csv`.

### 1.4 Reading

**Level.** At the true volume and the true name the shipped rule misses the weight by a median of 10.6 percent (interval 7.5 to 13.9) on 166 objects in 36 families; the mean is 13.6 and the 90th percentile 29.7. The median signed error is -1.8 [-9.1, 1.6], close to zero. 79 of the 166 objects are within 10 percent and 123 within 20 percent. With the 18 suspect objects the median APE is 11.7 [8.9, 14.8].

**Bias and spread.** The variance of the log mass error splits into a part between families (the table value is wrong for the food, which a better table row could fix) and a part within families (objects of one food differ). By the random-effects estimate 58.7 percent [41.6, 71.2] lies between families; the naive share is 67.0, which groups of two or three objects inflate. The variance is 0.0216 between and 0.0152 within families (sd 0.147 and 0.123 in log units). The within-family variance of the log error is the within-family variance of ln(true density), 0.0152 in both rows of T7, because the shipped density is the same for every object of a family: it is the spread between objects of one food, which no rule that knows only the name can remove. The true density itself varies mostly between families (89.6 percent [80.4, 94.4]); one constant density (line K) has a median APE of 22.0 [16.0, 28.0] against 10.6 for the shipped table. With the suspect objects the within-family variance doubles to 0.0303 and the between share falls to 44.5 [29.9, 59.0].

**Distance to line F.** On the 165 objects where F is defined the shipped rule has a median APE of 10.6 [7.4, 14.0] and line F 5.5 [3.8, 8.6] (mean 13.6 and 9.9, 90th percentile 29.7 and 24.6). F uses the true densities of other objects of the same food, which no rule has for a new food, so it is a reference level and not a competitor. The two intervals overlap; no paired interval is computed in this stage (K1 does that), so no word of better or worse is used.

**Kinds.** The kind `single` (whole items, priced with the void-free material density) has a median APE of 2.0 [0.8, 4.1] on 32 objects in 7 families. The other kinds use bulk (cup-weight) rows: pieces 14.7 [11.1, 20.4] (99 objects in 21 families, most of the pool), solid 11.1 [4.9, 15.5], pile 18.8 [11.9, 31.0] and puree 4.8; the last three have fewer than 5 families. For pile (-18.8) and solid (-11.1) the median signed error equals minus the median APE: the typical object is too light.

**Food groups.** Fruits have the lowest median APE, 2.0 [0.8, 24.7] (31 objects, 6 families, with a wide interval). Grain products, the largest group, have 13.4 [12.0, 19.3] (60 objects in 14 families, median signed -8.5 [-14.1, 1.4]). Meat, poultry and fish have 11.2 [6.4, 15.5] (39 objects, 8 families) and vegetables 7.7 [5.5, 26.0] (21 objects, 5 families). The egg group (one family) and the legume group (2 families) are too small to read.

**Match methods.** Rows matched exactly are not more accurate than rows matched by synonym: exact 13.0 [11.1, 29.7] (29 objects, 8 families, median signed -11.1), synonym 9.4 [5.5, 14.0] (126 objects, 26 families), fuzzy 13.3 on 2 families. No name fell back to a kind or global median, so those two cells of the declared table are empty.

**Families with the largest bias (T8).** Positive: Crab cake (n 4) 25.5, Tofu (4) 17.5, Corn dog (5) 16.5, Tortilla (2) 13.2, Lasagna (1) 11.9, Broccoli (7) 11.2, Cinnamon_Roll (6) 10.7, Burger (5) 10.0, Pizza (3) 5.2, Carrot (4) 4.1. Negative: Cake (4) -38.6, Strawberry (3) -30.6, Onion (3) -26.4, Muffin (5) -25.8, Tomato_slice (4) -24.9, Melons (6) -23.6, Cookies (5) -21.5, Pancake (5) -16.9, Pasta_mixed_dishes (2) -15.6, Meatloaf (5) -15.0. The negative side is larger. Several of these families are priced with the row of another food: Corn dog and Falafel use the burrito row, Cinnamon_Roll, Pancake, Doughnut and Waffle the cornbread row, Meatloaf the steak beef row, Tortilla the pita bread row. Four of the negative families use bulk rows of chopped, cubed or whole-berry food (onion chopped, tomato chopped, cantaloupe cubes, strawberries). A bulk row is a cup weight that counts the air between pieces, and the true volume here is a closed mesh without it; that fits the sign, but it is a reading and is not tested in this stage.

**Kcal per 100 g alone.** The shipped kcal per 100 g for the true name has a median APE of 8.2 [3.2, 12.8] against the object's own value (164 objects); 69 of the 164 are more than 10 percent away. The median signed error is 0.0 [-8.2, 0.0]. The comparison is circular: the object's own value is the FNDDS entry of its own food code (175 of the 183 objects whose code is found have an own kcal per 100 g within 1 percent of that entry), and the shipped lookup returns an FNDDS entry for 127 objects, so an error of 0.0 means that the name reached the same entry as the code and shows agreement of two lookups, not nutrition. By source (T6): names priced from FNDDS have 5.1 [0.0, 11.5] with median signed 0.0 [0.0, 0.0] (112 objects, 25 families); names priced from the local table have 10.0 [4.7, 14.8] with median signed -9.3 [-14.8, -3.3] (52 objects, 11 families), so the local rows give lower kcal per 100 g than the object's own value. The largest miss is one family: Omelet (n 7, kind puree) has a kcal bias of -51.3 percent (T3 kcal: group 3, 53.5), and its mass bias is only 2.9. In `rows.csv` the shipped row of every Omelet object (`nutr_matched`) is an egg white omelet entry of FNDDS while the object's own code (`own_fndds_desc`) is a whole-egg omelet entry: a difference of preparation, the kind that K2 sorts out.

**Kcal at true volume.** Mass and kcal per 100 g errors compound: kcal at true volume has a median APE of 16.0 [11.9, 22.8] and a median signed error of -7.6 [-15.4, -2.7], whose interval excludes zero, while the two medians that feed it are -1.8 and 0.0. In several families the two errors have the same sign (mass bias and kcal bias in `per_family.csv`: Cake -38.6 and -18.8, Salmon_Grill -14.0 and -22.7, Tomato_slice -24.9 and -10.0, Pasta_mixed_dishes -15.6 and -17.1).

**EASY-DEV.** The EASY-DEV categories (52 objects, 12 families) have a median APE of 6.8 [2.5, 24.4] and all other categories (114 objects, 24 families) 11.8 [9.0, 14.5]; MAIN's 24 clean EASY-DEV objects by id have 7.4 [4.1, 27.5]. The intervals overlap widely and no difference is claimed.

### 1.5 What is not verified

- Only the true-volume path is measured. The interface question of 0.1 (what volume the mass rule takes on the plane-closing path) and the effect of the reported volume belong to K0b.
- The stored-result part of GK1 is not tested here (K0b).
- The intervals rest on 36 families (12 for EASY-DEV); several cells have fewer than 5 families. No paired comparison is made in this stage, so no estimator is called better or worse than another.
- The kcal truth is circular with FNDDS (the object's own food code), so the kcal per 100 g numbers measure agreement of two lookups, and the 0.0 medians of FNDDS-priced names say nothing about nutrition.
- The pool keeps densities of 0.25 to 1.3 g/mL only; foods outside that range are not represented, and lines F and K may look easier here than on a wider range.
- The weights are to 1 g and the mesh volumes carry the error of a photogrammetry scan, so the true density has an error that is not removed.
- The table rows were partly shaped on MetaFood3D categories (section 0.6), which favours the shipped rule.
- The 18 `mass_suspect` flags are the dataset's own; they were not re-examined, and the second line shows what they do.
- The food group names are the standard USDA main food groups for the first digit of a food code; the digit comes from the object's own code, the names were not checked against a file of this repository.
- The reading that bulk rows count air between pieces is not tested here.
- The TEST guard works by category names taken from MAIN's table and by the mesh split; the leak check found no spelling variant, but a TEST object whose raw category name does not resemble any TEST name could only be caught by the mesh split.

## Amendments

### A1 (planner, 2026-12-05 07:28 CST; before any table of this track existed and before any weight had been joined to a row)
Correction of a time stamp: the status line of section 0 says "about 07:45 CST"; the text was written at 07:22 CST (file time) and committed at 07:25 CST as `6e5283e4`. The planner wrote the stamp before reading the clock.

Reason for the amendment: MAIN's reply to this track's questions (COORDINATION.md, MAIN planner entry of 2026-12-05 about 07:30 CST): the new sealed set (scene ids s996000 to s997999) will carry mass and kcal endpoints whose truth is the sheet weight of the HELD-OUT meshes of the pool split (`results/poolwide/v2/SPLIT_v2.json`, key `meshes`, split `test`: 135 of the 345 meshes). An estimator fitted or designed with those weights in view would touch that set.

1. **The held-out pool meshes are test data for this track.** The loader removes them, together with the objects of the 11 TEST categories, before anything is computed, written or printed. The development universe of 0.3 becomes: the pool meshes of split `train` or `val` (by the `meshes` list of `SPLIT_v2.json`, not by the `split` field of the index file) whose category is not a TEST category. The wider universe of 0.3 is not built.
2. **EASY-single DEV.** Counted from metadata only (object ids and split labels, no weight): of the 51 DEV objects, 27 are `train` or `val` meshes (12 categories: apple, broccoli, carrot, kiwi, lobster, mango, melons, onion, strawberry, sweet potato, tomato slice, yeast bread), 19 are held-out pool meshes (8 categories: asparagus, chicken breast, chicken thighs, cucumber, edamame, green bean, peach, pork chop) and 5 are open-licence objects without a weight. Before the freeze of 0.8, stage K0b and every later look use the weight, density and kcal of the 27 only. The 19 keep their volume lines (their volumes are MAIN's development data) and have no mass, density or kcal line; their truth columns are blanked by the loader.
3. **The one scoring after the freeze (0.8) covers two held-out groups**, reported separately and together: (i) the objects of the 11 TEST categories; (ii) the 19 DEV objects that are held-out pool meshes: new foods for the mass rule, 8 categories of which this track has seen no weight. The other held-out pool meshes are never read by this track.
4. After that scoring, no estimator of this track is changed and then scored on the new sealed set as if it had not seen those weights: a later version is labelled as developed after the look.
5. Reading of MAIN's answers that changes nothing above but is recorded: MAIN/voldial's rows carry the TRUE name only (no name given by the chain exists in its files); MAIN's primary volume arm (owner's decision of this morning, amendment A7 of docs/VOL_DIAL.md) is exp(0.75 ln max(v_plane, 1) + 0.25 ln max(v_carve, 1)) at the standard capture T0; MAIN scores its volume arms on the TEST scenes today, and this track does not read `results/voldial/test/` of MAIN's branch (except files named `dev_*` or `identity_dev*`) before its own freeze commit is logged.

### A2 (planner, 2026-12-05 07:54 CST by the clock read before writing; after the planner had read the K0a tables of section 1, before any estimator other than the shipped rule S and the lines F and K had been scored)
What the planner had seen when writing this: `results/par_kcal/k0a/tables.md` and `per_family.csv`, i.e. the bias of the shipped density and of the shipped kcal per 100 g for each of the 36 development families. Everything in this amendment is therefore "post-K0" in the sense of 0.6: it is confirmed only by the held-out scoring of 0.8 (new foods) or labelled as a cross-validated figure (seen foods). Nothing of stage K0b had been read.

1. **Two protocols**, both on the universe of A1 (primary objects only for every fit; `mass_suspect` objects never train and are scored in a second line):
   - NEW FOOD = leave-one-family-out (0.6): everything fitted, a measured row included, comes from the other families.
   - SEEN FOOD = leave-one-object-out: everything fitted comes from all other objects, those of the same category included. It measures a new object of a food that the table has measured.
   The selection rule of 0.6 stays as it is and decides, under NEW FOOD, which estimator serves foods without a measured row.
2. **Post-K0 estimators** added to the list of 0.6 (name-only, like the others):
   - **Sk, Sg**: S times a class factor = the median over training families of (family geometric-mean true density / S density of that family); class = shipped kind (Sk) or FNDDS food group of the name's nutrition row (Sg); a class with fewer than 5 training families uses the all-family factor.
   - **W** (whole-piece rule for produce): when the food group of the name's nutrition row is 6 (fruits) or 7 (vegetables), mass = volume x the MATERIAL density of the matched density row (`density_table.material_lookup`, the density that kind `single` already uses); otherwise S. Nothing is fitted.
   - **Bsm**: the geometric mean of S and Mg.
   - **D(X)** (measured row): the geometric mean of the true densities of the training objects of the same category; with no training object of the category, the fallback X. Under NEW FOOD D(X) equals X by construction, so D is scored under SEEN FOOD.
   - **Dsh(X)** (shrunk measured row): ln d = ln X + w x m, where m is the mean over the n training objects of the category of ln(true density / X density), w = n t2 / (n t2 + s2), and t2 (between families, not below 0) and s2 (within families) are the variances of ln(true / X) on the training objects by the one-way random-effects estimate of 0.4. With no training object of the category: X.
   X is S, and also the estimator that the selection rule of 0.6 returns when that is not S.
   Food group of a name whose nutrition row is a local-table row (it has no food code): the first digit of the FNDDS top match of the name (`fndds_name_code` of the K0a rows).
3. **What is planned to be frozen.** The re-pricing function uses Dsh(X) with rows built from ALL primary objects of the universe, X being the result of the selection rule. Dsh(X) is frozen only if, under SEEN FOOD, it is better than X by the criterion of 0.6 (the interval of the paired difference of the medians lies below 0 and the median of the per-object differences has the same sign); otherwise X alone is frozen. The held-out scoring of 0.8 then measures X on new foods (the TEST categories and the 19 held-out DEV objects have no measured row by construction); the SEEN-FOOD figure stays a cross-validated figure and is labelled so. The number of estimators compared is printed with the result; no multiplicity correction is applied, the held-out scoring is the confirmation.
4. **Stage K2, kcal per 100 g** (post-K0 as well). Scored against the object's own value on the same universe; that value is the dataset's own FNDDS 2019-2020 code, so every figure of K2 is agreement with that table, not accuracy, and each table says so.
   - **E0**: the shipped lookup (the local table first, then FNDDS at matching level L1b).
   - **E1**: FNDDS only, same matcher (the local table is skipped).
   - **E2**: the median kcal per 100 g of the matcher's own five best FNDDS rows for the name; built only if the matcher exposes a ranked list without new matching code, otherwise "not built".
   - Measured, not a candidate: the disagreement of the two tables on the names that have a local row (ln of local value over the value of the FNDDS top match); its spread is quoted as the between-table uncertainty of kcal per 100 g for a correctly named simple food. And the error classes of 0.7 (no row, another food's row, a preparation-state difference) for the names more than 10 % off.
   E1 or E2 replaces E0 in the re-pricing function only by the criterion of 0.6, and the document says in the same sentence that the truth uses the same table.
