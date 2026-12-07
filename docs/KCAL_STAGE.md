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

## 2. Stage K1: density estimators at true volume (new food and seen food)

Written 2026-12-05 from the files of `results/par_kcal/k1/`. Measurement and a mechanical selection; nothing is frozen here. Every number below is copied from `tables.md`, `tables.json`, `selection.json`, `table_alldata.json`, `gates.json`, `indep_check.txt` or `pytest_k1.txt` of that folder; `results/par_kcal/scripts/k1_doccheck.py` checks this (its printout is `doccheck.txt` in the same folder).

### 2.1 What was run

**Commits.** Amendment A2 `1a4715ab` (the planner's text appended verbatim, committed before any estimator other than S, F and K had been scored); code, tests and results `e9764c8f`; `9eea2cff` added the word lists, the rendered candidate table and the class factors to the result files, `2c31d833` corrected one sentence of `tables.md`, and `774d3d79` renamed the key `dsh.frozen` of `selection.json` to `dsh.freeze_criterion_met` and reworded `tables.md` the same way (predictions, cells and statistics unchanged by these three), and `252de3c5` added one test; this section, `doccheck.txt` and the check script come in the commit after that. Code: `pipeline/eval/par_kcal_est.py` (run: `run_py.sh mod par_kcal_est run`), tests `pipeline/tests/test_par_kcal_est.py`, independent recomputation `results/par_kcal/scripts/k1_indep.py`.

**Universe and truth.** Those of section 1 and amendment A1, read only through `par_kcal_truth.load_universe()`: the loader removed 161 of 345 pool objects before anything was computed, written or printed, and 184 development objects are kept; 166 are primary in 36 families (family = category, one name per family) and 18 are `mass_suspect`, which never train and form the second line. This stage reads no file of the pool and no truth file other than the K0a result files.

**Protocols (amendment A2, item 1).** NEW FOOD is leave-one-family-out: 37 folds (the suspect-only family is a fold of its own), everything fitted comes from the other families. SEEN FOOD is leave-one-object-out: 184 folds, the held-out object never trains and its category mates do. Every fit uses primary objects only. Both properties are asserted in every fold (gate G5).

**Estimators.** Declared in section 0.6 before any table existed: S (the shipped rule), K, Mk, Mg, C0, C1a, C1k, C1g, Bsc, Gsc and the reference line F. Added by amendment A2 after the K0a tables had been seen, so post-K0 in the sense of section 0.6 (confirmed only by the held-out scoring, or labelled as cross-validated): Sk, Sg, W, Bsm, D(X), Dsh(X). Definitions are those of section 0.6 and amendment A2. What those texts leave open was settled as follows.
- S is the shipped mass at the true volume divided by the volume, from the frozen call (`price_true_volume`, gate G0).
- The class of a name for Mg, C1g, Sg, Bsm and W is the FNDDS food group (first digit of the food code) of the nutrition row that the name matches. A local-table row has no code; it takes the first digit of the FNDDS top match of the name (`fndds_name_code` of the K0a rows). The class of Mk, C1k and Sk is the shipped kind. A class with fewer than 5 training families backs off: to K for Mk, Mg and Bsm, to the all-family factor for C1k, C1g, Sk and Sg.
- A family constant is the geometric mean of the true densities of its training objects. Every family has one name, so (family density / density of the family's name) is that ratio exactly.
- W calls `density_table.material_lookup(name, kind)` for the names whose food group is 6 or 7 and uses S for every other name; 40 objects get a density different from S (`gates.json`, `produce_objects_w_differs`).
- D(X) is the geometric mean of the true densities of the training objects of the category, and X when there is none. Dsh(X) is ln d = ln X + w m with w = n t2 / (n t2 + s2); t2 and s2 are the between- and within-family variances of ln(true / X) over the training objects by the one-way random-effects estimate behind `anova_split` (t2 not below 0), with X evaluated on the training objects by the constants fitted on that same training set.
- X is S, and the estimator that the selection rule returns when that is not S; the rule returned S, so D and Dsh are built on S only.
- Diagnostics with the object's own composition were built. The object dicts carry the sheet grams of protein, fat and carbohydrate per object, not per 100 g; per 100 g is taken as 100 x grams / sheet weight. Two objects have no sheet composition, so these lines have 164 objects. They are not deployable, not part of the selection and not counted among the estimators compared.

**Measures, pairing, words.** As in section 0.4: median APE (primary), mean, 90th percentile and median signed error, with 95 percent percentile intervals over whole families (10000 resamples, `default_rng(20261205)`). A paired comparison (estimator minus reference) uses the same family draws for both arms and gives the difference of the medians and the median of the per-object APE differences, each with an interval. BETTER only when the interval of the difference of the medians lies entirely below 0 and the median of the per-object differences is negative; WORSE the mirror image; DISAGREE when the two point estimates have opposite signs; otherwise NO RESOLVABLE DIFFERENCE. Every estimator is paired against S under both protocols; D(X) and Dsh(X) are also paired against X under SEEN FOOD (for X = S that is the same pairing).

**Selection rule and freeze plan, applied mechanically (section 0.6, amendment A2 item 3).** Under NEW FOOD on the primary line an estimator replaces S only when its word is BETTER; among several, the lowest median APE, then the fewest fitted constants. Then, under SEEN FOOD, Dsh(X) is to be frozen only when its word against X is BETTER. 13 estimators are compared with S by the rule (K, Mk, Mg, C0, C1a, C1k, C1g, Bsc, Gsc, Sk, Sg, W, Bsm). No multiplicity correction is applied.

**By-subset tables** list S and the three best candidates of the protocol by median APE (under SEEN FOOD: S, F, D(S), Dsh(S) and the two best name-only estimators); every estimator has every cell in `tables.json`. By food group means the food group of the object's own code, as in section 1; it can differ from the group of the matched row that Mg uses.

### 2.2 Gates

All gates pass (`gates.json`, `all_pass` true).
- **G0, identity of the pricing.** The shipped mass recomputed here equals the `mass_ship` column of the K0a rows for all 184 objects (largest absolute difference 0.0 g).
- **G1, S reproduces K0a.** Under both protocols every S cell (all objects, by kind, by food group, EASY-DEV; primary and with-suspect lines) equals the K0a cell: 60 cells compared, n, families, the four statistics and the eight interval ends, largest absolute difference 0.0.
- **G2, G2b.** F under SEEN FOOD equals the K0a line F, and K under NEW FOOD equals the K0a line K, in the cells and in every per-object density (largest differences 0.0).
- **G3.** D(S) and Dsh(S) under NEW FOOD equal S exactly (largest density difference 0.0).
- **G4.** S, C0 and W, which have no fitted constant, are identical under both protocols (largest density difference 0.0).
- **G5, no leak.** In every fold the held-out object (under NEW FOOD every member of the held-out family) and every suspect object is outside the training set: 37 folds with 158 to 166 training objects and 184 folds with 165 to 166.
- **G6.** `pipeline_fingerprint()` equals the frozen value; this stage adds files outside `pipeline/foodscan/` only.
- **Independent check.** `k1_indep.py` (standard library only) reads the K0a rows and the files of this stage. It refits every fold from scratch and recomputes every density of `pred.csv` (all estimators, both protocols), the mass, APE and signed error of every row, C0 for every object from the matched nutrition row of the K0a rows, every cell's n, families, suspect count, median, mean, 90th percentile and median signed error, every paired point estimate and word, the selection with the freeze decision, and the rows of the all-data table: 55146 checks, 0 mismatches (`indep_check.txt`). The bootstrap interval ends are not recomputed. The density of W for food groups 6 and 7 is read from `pred.csv` and checked against the material column that K0a stored for the matched row (where the row has one); it is not recomputed from the density table.
- **Tests.** 19 passed (`pytest_k1.txt`): composition density, class medians and the back-off, both protocols against closed forms (the held-out object or family and every suspect object never train), D and Dsh against a closed form, the variance estimate on a textbook example, the words, the selection rule and its tie-break, a source guard (the module names no pool file, split file or TEST path), and on the real universe the identity of the reference lines with K0a, the pricing of a name and a volume with any estimator (`price_with`), and a smoke run of the whole stage.

### 2.3 Tables

Copied from `tables.md` (the table numbers are those of that file). APE and signed error are in percent; the paired columns are in percentage points of median APE (estimator minus S). A dagger marks fewer than 5 families (the interval is not meaningful). "primary" leaves out the `mass_suspect` objects. The rows of D(S) and Dsh(S) under NEW FOOD equal S exactly (gate G3) and are not listed. Rows C0o to C1go are the diagnostics with the object's own composition.

**T1. NEW FOOD (leave-one-family-out), primary objects: every estimator against the shipped rule S.**

| estimator | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] | against S: difference of the medians [95% CI] | against S: median of per-object differences [95% CI] | word |
|---|---|---|---|---|---|---|---|---|---|
| S | 166 | 36 | 10.6 [7.5, 13.9] | 13.6 [11.0, 16.4] | 29.7 [27.1, 33.5] | -1.8 [-9.1, 1.6] | - | - | - |
| K | 166 | 36 | 22.0 [16.0, 28.0] | 38.8 [25.8, 54.0] | 102.4 [56.5, 150.8] | 0.4 [-10.6, 23.2] | 11.4 [4.9, 17.4] | 10.6 [3.3, 19.4] | WORSE |
| Mk | 166 | 36 | 22.3 [13.6, 28.3] | 28.6 [21.0, 37.9] | 58.4 [42.3, 96.3] | -1.7 [-12.8, 7.2] | 11.7 [5.2, 17.0] | 10.6 [4.1, 12.3] | WORSE |
| Mg | 166 | 36 | 17.2 [12.2, 27.9] | 25.0 [18.5, 32.4] | 53.0 [39.1, 79.1] | -1.5 [-10.8, 9.1] | 6.5 [0.9, 16.9] | 11.4 [3.3, 14.3] | WORSE |
| C0 | 166 | 36 | 36.2 [18.2, 68.6] | 74.0 [47.3, 103.9] | 206.5 [118.8, 289.5] | 36.2 [18.2, 68.6] | 25.6 [6.9, 57.8] | 24.9 [6.6, 53.2] | WORSE |
| C1a | 166 | 36 | 27.8 [21.4, 33.1] | 50.0 [33.3, 69.5] | 134.3 [67.2, 197.7] | 0.7 [-15.7, 28.8] | 17.2 [10.8, 22.0] | 16.0 [10.7, 23.8] | WORSE |
| C1k | 166 | 36 | 23.1 [16.9, 32.7] | 33.9 [24.4, 45.3] | 77.0 [46.8, 124.9] | -1.0 [-15.2, 12.6] | 12.5 [6.7, 21.3] | 14.2 [7.0, 17.5] | WORSE |
| C1g | 166 | 36 | 20.9 [12.2, 29.2] | 26.7 [19.8, 34.6] | 59.6 [39.7, 84.5] | -3.4 [-10.5, 8.1] | 10.3 [2.3, 18.7] | 9.2 [4.2, 15.4] | WORSE |
| Bsc | 166 | 36 | 16.3 [10.6, 20.8] | 17.1 [13.6, 20.7] | 32.9 [28.3, 37.5] | -1.9 [-9.4, 3.7] | 5.7 [0.4, 10.0] | 4.2 [-0.1, 7.5] | WORSE |
| Gsc | 166 | 36 | 11.8 [7.7, 16.6] | 16.2 [12.2, 21.2] | 33.8 [27.8, 49.2] | -0.7 [-8.9, 2.5] | 1.2 [0.0, 3.7] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| Sk | 166 | 36 | 12.6 [7.2, 16.1] | 14.5 [11.7, 17.4] | 31.6 [26.7, 36.2] | -1.6 [-6.6, 3.5] | 2.0 [-1.9, 4.2] | -1.0 [-2.1, 2.2] | DISAGREE |
| Sg | 166 | 36 | 14.1 [8.4, 18.1] | 16.1 [13.1, 19.4] | 33.6 [30.0, 37.6] | 0.8 [-6.8, 6.8] | 3.5 [-0.8, 7.4] | 1.0 [-1.5, 2.9] | NO RESOLVABLE DIFFERENCE |
| W | 166 | 36 | 10.6 [7.5, 13.7] | 15.5 [10.9, 22.0] | 32.6 [24.7, 68.7] | 0.1 [-4.7, 3.4] | 0.0 [-2.6, 2.6] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| Bsm | 166 | 36 | 14.1 [9.3, 19.6] | 16.5 [13.2, 19.9] | 31.7 [28.4, 34.6] | -3.3 [-8.9, 3.7] | 3.5 [-0.7, 8.9] | 4.2 [-0.2, 7.1] | NO RESOLVABLE DIFFERENCE |
| C0o | 164 | 36 | 35.4 [18.3, 68.2] | 74.7 [47.8, 104.9] | 208.6 [121.4, 288.7] | 35.4 [18.3, 68.2] | 24.8 [6.8, 57.2] | 25.3 [6.6, 55.0] | WORSE |
| C1ao | 164 | 36 | 24.7 [18.9, 29.8] | 47.6 [30.7, 67.1] | 132.3 [66.7, 192.7] | 1.6 [-11.6, 26.7] | 14.1 [8.0, 19.0] | 12.8 [7.5, 20.4] | WORSE |
| C1ko | 164 | 36 | 22.1 [15.6, 32.2] | 32.4 [23.5, 43.2] | 71.8 [46.3, 116.4] | -3.1 [-15.4, 9.5] | 11.5 [6.2, 20.4] | 11.5 [7.2, 16.9] | WORSE |
| C1go | 164 | 36 | 18.1 [12.4, 29.0] | 26.1 [19.0, 34.0] | 59.4 [39.3, 84.8] | -2.9 [-10.1, 8.4] | 7.5 [1.7, 18.4] | 8.7 [4.1, 15.4] | WORSE |

**T1b. NEW FOOD, second line with the 18 suspect objects (rows: S, K and the three best candidates; all rows are in `tables.md`).**

| estimator | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] | against S: difference of the medians [95% CI] | against S: median of per-object differences [95% CI] | word |
|---|---|---|---|---|---|---|---|---|---|
| S | 184 | 37 | 11.7 [8.9, 14.8] | 16.2 [12.8, 20.6] | 31.4 [27.6, 35.4] | -2.4 [-10.0, 1.3] | - | - | - |
| K | 184 | 37 | 21.6 [15.1, 27.0] | 38.2 [26.3, 52.6] | 102.7 [59.5, 140.5] | 1.6 [-10.2, 20.8] | 9.9 [2.6, 15.9] | 10.4 [1.5, 18.0] | WORSE |
| Gsc | 184 | 37 | 12.6 [9.1, 16.9] | 18.6 [14.0, 24.0] | 35.3 [29.8, 53.5] | -1.6 [-9.1, 2.1] | 0.9 [0.0, 3.5] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| Sk | 184 | 37 | 13.3 [8.2, 16.7] | 17.0 [13.3, 21.5] | 32.4 [29.3, 39.2] | -2.2 [-6.8, 2.2] | 1.6 [-1.6, 3.9] | -1.4 [-2.1, 2.1] | DISAGREE |
| W | 184 | 37 | 11.9 [9.0, 15.1] | 18.8 [13.5, 25.6] | 45.2 [27.7, 70.3] | 0.9 [-4.1, 5.8] | 0.2 [-2.2, 2.8] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |

**T2. SEEN FOOD (leave-one-object-out), primary objects: every estimator against the shipped rule S.** F is line F of K0a. D(S) and Dsh(S) are also paired against their own X, which for X = S is the same pairing.

| estimator | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] | against S: difference of the medians [95% CI] | against S: median of per-object differences [95% CI] | word |
|---|---|---|---|---|---|---|---|---|---|
| S | 166 | 36 | 10.6 [7.5, 13.9] | 13.6 [11.0, 16.4] | 29.7 [27.1, 33.5] | -1.8 [-9.1, 1.6] | - | - | - |
| F | 165 | 35 | 5.5 [3.8, 8.6] | 9.9 [7.4, 12.8] | 24.6 [18.2, 32.5] | -0.1 [-1.1, 0.6] | -5.1 [-8.0, -1.9] | -2.2 [-4.7, -0.4] | BETTER |
| K | 166 | 36 | 21.7 [15.3, 27.4] | 38.2 [25.2, 53.2] | 101.1 [55.5, 149.2] | 0.2 [-10.0, 22.4] | 11.1 [4.4, 17.0] | 10.2 [3.9, 18.8] | WORSE |
| Mk | 166 | 36 | 20.1 [12.1, 26.3] | 25.3 [18.7, 33.3] | 48.2 [36.7, 83.4] | -3.5 [-11.7, 4.1] | 9.5 [3.5, 14.4] | 8.1 [2.9, 10.5] | WORSE |
| Mg | 166 | 36 | 16.2 [10.4, 26.1] | 23.1 [16.8, 30.3] | 49.7 [36.2, 75.0] | -0.7 [-8.7, 6.9] | 5.6 [-0.9, 15.4] | 8.0 [0.7, 12.6] | NO RESOLVABLE DIFFERENCE |
| C0 | 166 | 36 | 36.2 [18.2, 68.6] | 74.0 [47.3, 103.9] | 206.5 [118.8, 289.5] | 36.2 [18.2, 68.6] | 25.6 [6.9, 57.8] | 24.9 [6.6, 53.2] | WORSE |
| C1a | 166 | 36 | 23.9 [18.3, 30.4] | 45.7 [29.8, 64.3] | 126.1 [61.4, 187.4] | 0.7 [-13.1, 24.4] | 13.3 [7.4, 19.0] | 13.2 [8.0, 20.9] | WORSE |
| C1k | 166 | 36 | 20.9 [13.5, 28.5] | 31.2 [21.6, 42.7] | 75.6 [42.5, 123.2] | 0.4 [-9.4, 12.1] | 10.3 [3.4, 17.3] | 9.2 [2.0, 13.9] | WORSE |
| C1g | 166 | 36 | 19.0 [10.9, 26.3] | 24.4 [17.7, 31.8] | 52.9 [37.2, 77.3] | -0.8 [-8.7, 6.8] | 8.4 [0.7, 15.8] | 7.1 [3.3, 13.1] | WORSE |
| Bsc | 166 | 36 | 15.1 [9.4, 19.4] | 16.4 [13.1, 19.7] | 31.3 [27.5, 36.4] | -1.9 [-8.0, 4.3] | 4.5 [0.2, 8.9] | 2.6 [-0.9, 6.1] | WORSE |
| Gsc | 166 | 36 | 11.8 [7.7, 16.6] | 16.1 [12.2, 20.9] | 33.8 [27.8, 46.8] | -0.7 [-8.9, 2.5] | 1.2 [0.0, 3.7] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| Sk | 166 | 36 | 12.0 [7.1, 15.6] | 14.2 [11.5, 17.1] | 30.4 [26.6, 36.0] | -1.9 [-6.0, 4.6] | 1.4 [-2.1, 4.2] | -1.2 [-2.1, 1.9] | DISAGREE |
| Sg | 166 | 36 | 11.6 [7.7, 15.2] | 14.1 [11.6, 16.9] | 31.9 [26.2, 35.9] | 0.7 [-5.8, 5.8] | 0.9 [-2.4, 4.4] | 0.0 [-3.0, 2.6] | NO RESOLVABLE DIFFERENCE |
| W | 166 | 36 | 10.6 [7.5, 13.7] | 15.5 [10.9, 22.0] | 32.6 [24.7, 68.7] | 0.1 [-4.7, 3.4] | 0.0 [-2.6, 2.6] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| Bsm | 166 | 36 | 15.4 [8.6, 18.5] | 15.9 [12.7, 19.0] | 30.1 [26.7, 34.7] | -2.4 [-7.8, 3.8] | 4.8 [-0.7, 8.2] | 2.6 [-1.6, 5.7] | NO RESOLVABLE DIFFERENCE |
| D(S) | 166 | 36 | 5.6 [4.0, 9.3] | 9.8 [7.4, 12.5] | 23.6 [17.9, 31.6] | -0.3 [-1.2, 0.4] | -5.0 [-7.8, -1.6] | -2.2 [-4.6, -0.4] | BETTER |
| Dsh(S) | 166 | 36 | 6.1 [4.6, 10.0] | 9.6 [7.5, 12.1] | 22.0 [17.1, 30.8] | -1.2 [-2.2, 0.1] | -4.6 [-7.0, -1.2] | -2.3 [-6.8, -0.9] | BETTER |
| C0o | 164 | 36 | 35.4 [18.3, 68.2] | 74.7 [47.8, 104.9] | 208.6 [121.4, 288.7] | 35.4 [18.3, 68.2] | 24.8 [6.8, 57.2] | 25.3 [6.6, 55.0] | WORSE |
| C1ao | 164 | 36 | 24.3 [18.6, 29.5] | 47.2 [30.5, 66.6] | 131.5 [66.1, 191.6] | 1.8 [-11.8, 26.2] | 13.7 [7.6, 18.7] | 12.5 [7.0, 20.1] | WORSE |
| C1ko | 164 | 36 | 21.3 [12.4, 29.1] | 30.0 [21.5, 40.4] | 67.3 [43.9, 110.7] | -1.4 [-11.9, 8.0] | 10.7 [3.0, 17.5] | 10.3 [4.9, 12.8] | WORSE |
| C1go | 164 | 36 | 17.9 [10.8, 26.9] | 24.3 [17.6, 31.8] | 53.2 [35.9, 78.1] | -1.0 [-8.0, 8.3] | 7.3 [0.6, 16.5] | 7.8 [2.7, 13.4] | WORSE |

**T2b. SEEN FOOD, second line with the suspect objects (rows: S, F, K, the best candidates, D(S), Dsh(S)).**

| estimator | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] | against S: difference of the medians [95% CI] | against S: median of per-object differences [95% CI] | word |
|---|---|---|---|---|---|---|---|---|---|
| S | 184 | 37 | 11.7 [8.9, 14.8] | 16.2 [12.8, 20.6] | 31.4 [27.6, 35.4] | -2.4 [-10.0, 1.3] | - | - | - |
| F | 177 | 35 | 6.5 [4.3, 9.4] | 12.7 [9.0, 17.3] | 30.9 [20.0, 37.9] | -0.1 [-0.8, 0.8] | -4.6 [-7.5, -1.6] | -2.2 [-4.4, -0.6] | BETTER |
| K | 184 | 37 | 21.1 [15.0, 26.6] | 37.6 [25.9, 51.9] | 102.1 [58.4, 139.0] | 1.3 [-9.6, 20.0] | 9.4 [2.4, 15.6] | 9.8 [1.6, 17.3] | WORSE |
| Gsc | 184 | 37 | 12.6 [9.1, 16.9] | 18.4 [13.9, 23.8] | 35.4 [29.7, 53.5] | -1.6 [-9.1, 2.1] | 0.9 [0.0, 3.5] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| Sk | 184 | 37 | 13.3 [8.0, 16.5] | 16.8 [13.1, 21.2] | 31.9 [29.3, 39.2] | -2.0 [-6.5, 3.3] | 1.6 [-1.8, 4.0] | -1.7 [-2.1, 1.8] | DISAGREE |
| Sg | 184 | 37 | 12.2 [8.6, 15.6] | 16.9 [13.0, 21.9] | 33.4 [28.6, 37.4] | 0.4 [-6.5, 5.3] | 0.5 [-2.4, 4.0] | -0.2 [-3.2, 1.1] | DISAGREE |
| W | 184 | 37 | 11.9 [9.0, 15.1] | 18.8 [13.5, 25.6] | 45.2 [27.7, 70.3] | 0.9 [-4.1, 5.8] | 0.2 [-2.2, 2.8] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| D(S) | 184 | 37 | 6.9 [4.5, 10.7] | 13.0 [9.3, 17.6] | 31.5 [21.3, 34.9] | -0.5 [-1.7, 0.4] | -4.8 [-7.5, -1.3] | -2.0 [-4.0, -0.2] | BETTER |
| Dsh(S) | 184 | 37 | 7.7 [4.9, 10.3] | 12.8 [9.3, 17.3] | 31.0 [19.8, 35.0] | -1.3 [-2.6, 0.1] | -4.0 [-6.7, -1.0] | -2.0 [-5.8, -0.6] | BETTER |

**T3. The selection rule applied to the NEW FOOD primary line.**

Estimators compared with S: 13. BETTER than S: none. Result for foods without a measured row: X = S (no estimator beats the shipped table at the level of a new food).

Words against S under NEW FOOD, 13 comparisons: BETTER 0; WORSE 8 (K, Mk, Mg, C0, C1a, C1k, C1g, Bsc); DISAGREE 1 (Sk); NO RESOLVABLE DIFFERENCE 4 (Gsc, Sg, W, Bsm).

Words against S under SEEN FOOD, the same 13 estimators: BETTER 0; WORSE 7 (K, Mk, C0, C1a, C1k, C1g, Bsc); DISAGREE 1 (Sk); NO RESOLVABLE DIFFERENCE 5 (Mg, Gsc, Sg, W, Bsm). Reference F and the measured-row estimators under SEEN FOOD: F BETTER; D(S) BETTER; Dsh(S) BETTER.

Dsh(X) against X under SEEN FOOD, X = S: difference of the medians -4.6 [-7.0, -1.2], median of per-object differences -2.3 [-6.8, -0.9], word BETTER. By the criterion of amendment A2 item 3, Dsh(X) is to be frozen (word BETTER); nothing is frozen by this stage.

| estimator | median APE (point) | fitted constants | difference of the medians against S [95% CI] | median of per-object differences [95% CI] | word |
|---|---|---|---|---|---|
| W | 10.6 | 0 | 0.0 [-2.6, 2.6] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| Gsc | 11.8 | 5 | 1.2 [0.0, 3.7] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| Sk | 12.6 | 3 | 2.0 [-1.9, 4.2] | -1.0 [-2.1, 2.2] | DISAGREE |
| Sg | 14.1 | 5 | 3.5 [-0.8, 7.4] | 1.0 [-1.5, 2.9] | NO RESOLVABLE DIFFERENCE |
| Bsm | 14.1 | 5 | 3.5 [-0.7, 8.9] | 4.2 [-0.2, 7.1] | NO RESOLVABLE DIFFERENCE |
| Bsc | 16.3 | 5 | 5.7 [0.4, 10.0] | 4.2 [-0.1, 7.5] | WORSE |
| Mg | 17.2 | 5 | 6.5 [0.9, 16.9] | 11.4 [3.3, 14.3] | WORSE |
| C1g | 20.9 | 5 | 10.3 [2.3, 18.7] | 9.2 [4.2, 15.4] | WORSE |
| K | 22.0 | 1 | 11.4 [4.9, 17.4] | 10.6 [3.3, 19.4] | WORSE |
| Mk | 22.3 | 3 | 11.7 [5.2, 17.0] | 10.6 [4.1, 12.3] | WORSE |
| C1k | 23.1 | 3 | 12.5 [6.7, 21.3] | 14.2 [7.0, 17.5] | WORSE |
| C1a | 27.8 | 1 | 17.2 [10.8, 22.0] | 16.0 [10.7, 23.8] | WORSE |
| C0 | 36.2 | 0 | 25.6 [6.9, 57.8] | 24.9 [6.6, 53.2] | WORSE |

**T4. By shipped kind, NEW FOOD: median APE, then median signed error (primary objects; S and the three best candidates of the protocol).**

| subset | n obj | n fam | S | W | Gsc | Sk |
|---|---|---|---|---|---|---|
| pieces | 99 | 21 | 14.7 [11.1, 20.4] | 13.4 [10.2, 19.5] | 19.4 [12.6, 26.6] | 17.5 [14.4, 21.5] |
| pile | 8 | 4† | 18.8 [11.9, 31.0] | 18.9 [11.9, 27.7] | 18.8 [11.9, 31.0] | 17.2 [10.3, 29.3] |
| puree | 7 | 1† | 4.8 [4.8, 4.8] | 4.8 [4.8, 4.8] | 4.8 [4.8, 4.8] | 7.5 [7.5, 7.5] |
| single | 32 | 7 | 2.0 [0.8, 4.1] | 2.0 [0.8, 4.1] | 2.0 [0.8, 4.1] | 2.4 [1.6, 4.7] |
| solid | 20 | 3† | 11.1 [4.9, 15.5] | 11.1 [4.9, 15.5] | 11.1 [4.9, 15.5] | 9.5 [2.4, 13.4] |

| subset | n obj | n fam | S | W | Gsc | Sk |
|---|---|---|---|---|---|---|
| pieces | 99 | 21 | -2.4 [-12.6, 6.9] | 1.4 [-8.0, 10.1] | 0.9 [-11.6, 9.8] | 2.2 [-7.9, 14.4] |
| pile | 8 | 4† | -18.8 [-31.0, 11.9] | 18.9 [3.9, 27.7] | -18.8 [-31.0, 11.9] | -16.7 [-29.3, 14.8] |
| puree | 7 | 1† | 2.8 [2.8, 2.8] | 2.8 [2.8, 2.8] | 2.8 [2.8, 2.8] | 5.5 [5.5, 5.5] |
| single | 32 | 7 | 0.3 [-0.7, 2.0] | 0.3 [-0.7, 2.0] | 0.3 [-0.7, 2.0] | -1.0 [-3.0, 0.7] |
| solid | 20 | 3† | -11.1 [-15.5, -4.6] | -11.1 [-15.5, -4.6] | -11.1 [-15.5, -4.6] | -8.9 [-13.4, -2.1] |

**T4. By shipped kind, SEEN FOOD: median APE, then median signed error (n = 7 in a cell: F is undefined for the one object whose category has no other primary object).**

| subset | n obj | n fam | S | F | D(S) | Dsh(S) | W | Sg |
|---|---|---|---|---|---|---|---|---|
| pieces | 99 | 21 | 14.7 [11.1, 20.4] | 9.4 [6.7, 14.7] | 9.6 [6.9, 14.1] | 10.1 [7.3, 13.5] | 13.4 [10.2, 19.5] | 15.9 [14.1, 19.9] |
| pile | 8 | 4† | 18.8 [11.9, 31.0] | 13.8 [1.1, 21.3] (n=7) | 12.9 [1.1, 19.1] | 11.0 [10.0, 16.1] | 18.9 [11.9, 27.7] | 19.5 [12.7, 30.7] |
| puree | 7 | 1† | 4.8 [4.8, 4.8] | 4.8 [4.8, 4.8] | 5.3 [5.3, 5.3] | 4.9 [4.9, 4.9] | 4.8 [4.8, 4.8] | 7.5 [7.5, 7.5] |
| single | 32 | 7 | 2.0 [0.8, 4.1] | 2.4 [1.8, 4.6] | 2.4 [1.9, 4.5] | 2.1 [1.3, 4.7] | 2.0 [0.8, 4.1] | 2.1 [0.8, 6.1] |
| solid | 20 | 3† | 11.1 [4.9, 15.5] | 3.2 [2.8, 6.6] | 3.3 [2.9, 6.5] | 3.7 [3.1, 4.6] | 11.1 [4.9, 15.5] | 7.5 [2.5, 11.5] |

| subset | n obj | n fam | S | F | D(S) | Dsh(S) | W | Sg |
|---|---|---|---|---|---|---|---|---|
| pieces | 99 | 21 | -2.4 [-12.6, 6.9] | 0.2 [-1.5, 1.4] | 0.2 [-1.9, 1.2] | -1.9 [-3.3, 0.8] | 1.4 [-8.0, 10.1] | 2.8 [-7.4, 14.3] |
| pile | 8 | 4† | -18.8 [-31.0, 11.9] | -0.8 [-0.8, 2.2] (n=7) | 0.6 [-0.8, 11.9] | -8.8 [-10.0, 11.9] | 18.9 [3.9, 27.7] | -17.8 [-30.7, 19.8] |
| puree | 7 | 1† | 2.8 [2.8, 2.8] | 0.4 [0.4, 0.4] | -0.1 [-0.1, -0.1] | 0.2 [0.2, 0.2] | 2.8 [2.8, 2.8] | 5.4 [5.4, 5.4] |
| single | 32 | 7 | 0.3 [-0.7, 2.0] | -0.3 [-1.9, 0.4] | -0.3 [-1.9, 0.4] | -0.3 [-1.3, 0.2] | 0.3 [-0.7, 2.0] | 1.5 [0.3, 5.2] |
| solid | 20 | 3† | -11.1 [-15.5, -4.6] | -0.6 [-2.4, 0.3] | -0.7 [-2.6, 0.3] | -2.4 [-3.1, -1.1] | -11.1 [-15.5, -4.6] | -6.9 [-11.5, -0.3] |

**T4. By FNDDS food group (of the object's own code), NEW FOOD and SEEN FOOD: median APE.**

| subset | n obj | n fam | S | W | Gsc | Sk |
|---|---|---|---|---|---|---|
| 2 meat, poultry, fish | 39 | 8 | 11.2 [6.4, 15.5] | 11.2 [6.4, 15.5] | 11.2 [6.4, 15.5] | 13.2 [6.8, 17.9] |
| 3 eggs | 7 | 1† | 4.8 [4.8, 4.8] | 4.8 [4.8, 4.8] | 4.8 [4.8, 4.8] | 7.5 [7.5, 7.5] |
| 4 legumes, nuts, seeds | 8 | 2† | 10.0 [9.2, 15.6] | 10.0 [9.2, 15.6] | 10.0 [9.2, 15.6] | 10.4 [4.9, 23.8] |
| 5 grain products | 60 | 14 | 13.4 [12.0, 19.3] | 14.1 [12.6, 21.0] | 21.3 [12.6, 31.7] | 15.4 [9.2, 18.9] |
| 6 fruits | 31 | 6 | 2.0 [0.8, 24.7] | 2.3 [0.8, 8.1] | 2.0 [0.8, 24.7] | 3.0 [1.9, 21.2] |
| 7 vegetables | 21 | 5 | 7.7 [5.5, 26.0] | 12.1 [3.9, 70.3] | 7.7 [5.5, 26.0] | 14.6 [5.7, 22.5] |

| subset | n obj | n fam | S | F | D(S) | Dsh(S) | W | Sg |
|---|---|---|---|---|---|---|---|---|
| 2 meat, poultry, fish | 39 | 8 | 11.2 [6.4, 15.5] | 5.4 [3.2, 6.7] | 5.3 [3.3, 6.9] | 4.9 [3.6, 6.8] | 11.2 [6.4, 15.5] | 11.5 [4.7, 16.4] |
| 3 eggs | 7 | 1† | 4.8 [4.8, 4.8] | 4.8 [4.8, 4.8] | 5.3 [5.3, 5.3] | 4.9 [4.9, 4.9] | 4.8 [4.8, 4.8] | 7.5 [7.5, 7.5] |
| 4 legumes, nuts, seeds | 8 | 2† | 10.0 [9.2, 15.6] | 1.5 [0.7, 8.2] | 1.3 [0.7, 8.5] | 2.7 [1.5, 6.3] | 10.0 [9.2, 15.6] | 9.0 [6.9, 18.6] |
| 5 grain products | 60 | 14 | 13.4 [12.0, 19.3] | 14.6 [8.6, 18.9] (n=59) | 13.8 [8.7, 19.0] | 12.6 [9.5, 16.7] | 14.1 [12.6, 21.0] | 15.4 [8.9, 19.2] |
| 6 fruits | 31 | 6 | 2.0 [0.8, 24.7] | 2.0 [1.3, 4.7] | 2.0 [1.3, 4.7] | 2.5 [1.6, 10.1] | 2.3 [0.8, 8.1] | 2.5 [1.3, 24.4] |
| 7 vegetables | 21 | 5 | 7.7 [5.5, 26.0] | 4.3 [2.9, 8.4] | 4.5 [2.9, 9.2] | 6.1 [4.4, 8.7] | 12.1 [3.9, 70.3] | 15.4 [10.1, 20.6] |

**T4. EASY-DEV categories against the rest, NEW FOOD and SEEN FOOD: median APE.**

| subset | n obj | n fam | S | W | Gsc | Sk |
|---|---|---|---|---|---|---|
| EASY-DEV categories (every pool object in them) | 52 | 12 | 6.8 [2.5, 24.4] | 6.2 [2.5, 18.8] | 7.0 [2.5, 27.5] | 7.9 [3.0, 20.8] |
| of these: MAIN's EASY-DEV objects (by id) | 24 | 11 | 7.4 [4.1, 27.5] | 8.5 [4.1, 19.0] | 12.3 [4.1, 31.1] | 13.1 [5.0, 24.4] |
| all other categories | 114 | 24 | 11.8 [9.0, 14.5] | 11.9 [9.0, 14.7] | 12.3 [9.2, 15.8] | 13.3 [8.0, 17.3] |

| subset | n obj | n fam | S | F | D(S) | Dsh(S) | W | Sg |
|---|---|---|---|---|---|---|---|---|
| EASY-DEV categories (every pool object in them) | 52 | 12 | 6.8 [2.5, 24.4] | 4.2 [2.0, 8.1] | 4.3 [2.0, 8.2] | 5.0 [2.2, 10.0] | 6.2 [2.5, 18.8] | 10.4 [3.4, 18.8] |
| of these: MAIN's EASY-DEV objects (by id) | 24 | 11 | 7.4 [4.1, 27.5] | 4.5 [1.9, 15.4] | 4.6 [1.9, 15.6] | 7.5 [4.3, 14.7] | 8.5 [4.1, 19.0] | 13.5 [5.8, 23.2] |
| all other categories | 114 | 24 | 11.8 [9.0, 14.5] | 7.0 [4.3, 12.0] (n=113) | 7.0 [4.3, 11.6] | 6.8 [4.6, 10.4] | 11.9 [9.0, 14.7] | 12.1 [7.7, 15.7] |

**T5, T6 (candidate rows and class factors).** The 36 rows that Dsh(S) would hold when built from all 166 primary objects (category, name, n, geometric-mean true density, S density, w, shrunk density) are T5 of `tables.md` and `table_alldata.json`, and every class factor fitted on all 36 families is T6; they are a candidate for the planner's review and not a freeze. The summary line of T5, copied:

X = S. Built from all 166 primary objects of the development universe, 36 families. Variance of ln(true / X) over all primary objects, one-way random-effects estimate: between families t2 = 0.0216 (sd 0.147), within families s2 = 0.0152 (sd 0.123); w = n t2 / (n t2 + s2) runs from 0.587 to 0.919 (median 0.877) over 36 categories. Densities in g/mL; m = mean of ln(true / X) over the category's objects; shrunk density = X exp(w m).

### 2.4 What the rule returned, and why

**New foods.** The rule returned X = S: of the 13 estimators none has the interval of the difference of the medians entirely below 0 (8 are WORSE, 1 DISAGREE, 4 show no resolvable difference; T3), so no estimator beats the shipped table at the level of a new food. W and Gsc, the two with the lowest median APE, equal S for most objects and have a median of per-object differences of 0.0 [0.0, 0.0]. Sk is the only one with a negative median of per-object differences (-1.0 [-2.1, 2.2]), but its difference of the medians is positive (2.0 [-1.9, 4.2]), so it is flagged DISAGREE and gets no better-or-worse word. `selection.json` holds the decision (`X` is S).

**Seen foods.** Under SEEN FOOD, Dsh(S) against S has a difference of the medians of -4.6 [-7.0, -1.2] and a median of per-object differences of -2.3 [-6.8, -0.9]: the interval lies entirely below 0 and the two medians have the same sign, so the word is BETTER. By amendment A2 item 3 the re-pricing function would therefore use Dsh(S) with rows built from all primary objects, and S for a food without a row (`selection.json`: `dsh.freeze_criterion_met` true, `freeze_plan`; the key means that the criterion is met, not that anything has been frozen). The candidate rows (36 categories, t2, s2 and w) are T5 of `tables.md` and `table_alldata.json`; the planner reviews them before anything is frozen, and the freeze is a dated section of this document.

### 2.5 Reading

**Level.** At the true volume and the true name the shipped rule S has a median APE of 10.6 [7.5, 13.9] on 166 objects in 36 families (mean 13.6, 90th percentile 29.7, median signed error -1.8 [-9.1, 1.6]); this is the K0a line, reproduced exactly (G1).

**A new food.** No estimator beats the shipped table. Of the 13 compared, 8 are WORSE than S (K, Mk, Mg, C0, C1a, C1k, C1g, Bsc), 1 is flagged DISAGREE (Sk: difference of the medians 2.0 [-1.9, 4.2], median of the per-object differences -1.0 [-2.1, 2.2]) and 4 show no resolvable difference (Gsc, Sg, W, Bsm). None is BETTER, so the rule returns X = S: no estimator beats the shipped table at the level of a new food. The nearest are W (10.6 [7.5, 13.7], equal to S in the median but with a higher mean, 15.5, and 90th percentile, 32.6, against 13.6 and 29.7), Gsc (11.8 [7.7, 16.6]) and Sk (12.6 [7.2, 16.1]), then Sg and Bsm (14.1 each). Estimators that learn only from the weights of other families do clearly worse: one constant for all foods, K, has 22.0 [16.0, 28.0], and the class medians have 22.3 (Mk, by kind) and 17.2 (Mg, by food group). So the shipped table carries information about foods that other families do not give to a name-only rule, with the caveat of section 0.6 that its rows were partly shaped on these categories, which favours S. The second line with the 18 suspect objects gives the same words under NEW FOOD (S 11.7 [8.9, 14.8]).

**Composition density.** C0, the density of the food with no air, is far too high: median APE 36.2 [18.2, 68.6] and median signed error +36.2, so the typical object is predicted too heavy. An air factor fitted on the other families brings it down to 27.8 (one factor, C1a), 23.1 (per kind, C1k) and 20.9 (per food group, C1g), still WORSE than S. Bsc, the geometric mean of S and C1g, has 16.3 [10.6, 20.8] and is WORSE than S by 5.7 [0.4, 10.0]; the lower interval end is close to 0. The diagnostic with the object's own sheet composition in place of the matched row does not change the picture: C0o 35.4, C1ao 24.7, C1ko 22.1, C1go 18.1 (164 objects). The matched nutrition row is therefore not the main source of the error of these estimators; what composition does not hold is the air or porosity, which differs between foods (a reading; its cause is not tested here).

**The whole-piece rule W** changes the density only for names in food groups 6 and 7 (40 objects) and leaves the median where it was; its mean and 90th percentile are worse than S. By the object's own food group, vegetables have 12.1 [3.9, 70.3] with W against 7.7 [5.5, 26.0] with S, and fruits 2.3 against 2.0.

**A seen food: what a measured row buys.** With a measured row for the category the median error falls by about half: D(S) has 5.6 [4.0, 9.3] and Dsh(S) 6.1 [4.6, 10.0] against 10.6 for S, and both are BETTER than S (D(S): difference of the medians -5.0 [-7.8, -1.6], median of per-object differences -2.2 [-4.6, -0.4]; Dsh(S): -4.6 [-7.0, -1.2] and -2.3 [-6.8, -0.9]). They come close to line F of K0a, 5.5 [3.8, 8.6] on 165 objects, which is also BETTER than S (-5.1 [-8.0, -1.9]); for a new food the nearest estimators stay about 5 points above F, which is what the missing measured row costs. The shrunk row has the smaller mean (9.6 against 9.8 for D(S) and 9.9 for F) and 90th percentile (22.0, 23.6 and 24.6), the unshrunk row the smaller median; D(S) and Dsh(S) were not compared with each other. With the suspect objects S has 11.7, D(S) 6.9, Dsh(S) 7.7 and F 6.5. The name-only estimators gain little from the category mates, which enter them only through a class median: under SEEN FOOD 7 of the 13 are WORSE than S, 1 is flagged DISAGREE and 5 show no resolvable difference; none is BETTER (Mk 20.1, Mg 16.2, C1g 19.0, Sg 11.6 against 22.3, 17.2, 20.9 and 14.1 under NEW FOOD).

**Kinds and food groups.** For a new food no kind or food group shows a gain that the intervals support. W is lower for pieces (13.4 [10.2, 19.5] against 14.7 [11.1, 20.4]) and Sk for solid (9.5 [2.4, 13.4] against 11.1 [4.9, 15.5], 3 families) and pile (17.2 against 18.8, 4 families), but each loses elsewhere (Sk: pieces 17.5, puree 7.5 against 4.8, vegetables 14.6 against 7.7). Whole items (kind single, priced with the material density) are already at 2.0 [0.8, 4.1] on 7 families and no estimator improves them. For a seen food the gain sits where S is biased: solid 11.1 to 3.3 with D(S) (3 families), pile 18.8 to 12.9 (4 families), pieces 14.7 to 9.6 (99 objects, 21 families); by food group meat, poultry and fish 11.2 to 5.3 (4.9 with Dsh(S)), vegetables 7.7 to 4.5, legumes 10.0 to 1.3 (2 families). Grain products (13.4 to 13.8 with D(S), 12.6 with Dsh(S)) and fruits (2.0 with both S and D(S)) do not gain, and whole items stay at 2.4 with D(S): a measured row gives nothing where the material density is already right. The EASY-DEV categories have lower medians than the rest for every estimator shown (NEW FOOD: S 6.8 [2.5, 24.4] on 12 families against 11.8 [9.0, 14.5] on 24), with overlapping intervals; no difference is claimed.

**Where this leaves the re-pricing function.** For a food without a measured row, S stays. For a food with a measured row, Dsh(S) built from all primary objects is the candidate that the criterion of amendment A2 admits; its constants are in T5 of `tables.md`. It is a candidate for the planner's review, not a freeze.

### 2.6 What is not verified

- **Multiplicity.** 13 estimators were compared with S under NEW FOOD, and under SEEN FOOD the same 13 plus F, D(S) and Dsh(S) (the own-composition diagnostics are not counted); no correction is applied. The NEW FOOD result (no BETTER, X = S) does not rest on a borderline cell, except that Bsc is WORSE by an interval whose lower end is 0.4, which another number of resamples could move to no resolvable difference; the SEEN FOOD result for Dsh(S) rests on one comparison, with an interval end at -1.2.
- **SEEN FOOD is a cross-validated figure, not a held-out one.** It uses the category mates of the held-out object, from the same dataset; mates of one category can share scan conditions or be near duplicates, which would make D and Dsh look better than they would for a truly new object of a measured food. The held-out scoring of section 0.8 covers new foods only (amendment A1, item 3), so it does not confirm the Dsh(S) gain.
- **The held-out scoring is still to come.** It will score X = S on foods with no measured row (the TEST categories and the held-out DEV objects of amendment A1). The post-K0 estimators (Sk, Sg, W, Bsm, D, Dsh) count as confirmed only after that scoring; none of them replaces S for a new food.
- **Few families.** The intervals rest on 36 families; many by-subset cells have fewer than 5 (daggered) and several have one, and the gains by kind and food group for a seen food are read on few families.
- **Dsh constants.** t2 and s2 are estimated on all primary objects of the 36 families with X evaluated on the objects it was fitted on (in-sample); the weights w depend on them.
- **W.** Where a matched density row has no material column, `material_lookup` returns the median material density of the row's kind (or 1.0); this was not examined name by name.
- **Own-composition lines** are derived from sheet grams per object and the sheet weight, on 164 objects, and are diagnostics.
- **Limits of section 1 still hold:** the pool keeps densities of 0.25 to 1.3 g/mL only, weights are to 1 g, mesh volumes carry a photogrammetry error, the table rows were partly shaped on MetaFood3D categories (S is favoured), and the `mass_suspect` flags are the dataset's own.
- **Mass only.** Kcal per 100 g is not scored here (stage K2).

## 3. Stage K3: the candidate re-pricing function, its ranges, and the function on MAIN's DEV rows

Written 2026-12-05 from the files of `results/par_kcal/k3/` and `results/par_kcal/frozen_candidate/`. A candidate and its measurement; nothing is frozen here and nothing held out has been opened. Every number below is copied from `tables.md`, `ranges_tables.md`, `tables.json`, `halfwidths.json`, `coverage.csv`, `gates.json`, `gates_ranges.json`, `indep_check.txt` or `pytest_k3.txt` of the first folder, from `table.json` of the second, or from `table_alldata.json` of section 2; `results/par_kcal/scripts/k3_doccheck.py` checks this (its printout is `doccheck.txt` in the first folder).

### 3.1 What was built and run

**Commits.** The function, its tests, the half-widths and the coverage: `2b7fd741`; the function on the DEV rows: `80f249de`; this section, `doccheck.txt` and the check script: `465a55c2`; the table rebuild in the independent check and the matching sentence of this section: `13368dfd`. The commit that wrote these hashes into this paragraph is the last of the stage. Nothing under `pipeline/foodscan/` and no existing module was edited.

**The function** (`pipeline/eval/par_kcal_price.py`). `build_table(primary_objects, exclude_ids=())` builds the Dsh(S) table of amendment A2 item 3 from primary development objects: one row per category (key = `foodscan.density_table.norm` of the pool name; n, the geometric-mean true density, the S density, m, w and the shrunk density), the variance components t2 and s2, the ids of the objects that built it and a version string; `exclude_ids` removes objects before anything is fitted, rows and variance components alike. `price(name, volume_ml, table, mode="dsh")` returns the density and its source (the row, with its n, or the shipped rule), mass = volume x density, the shipped kind, the kcal per 100 g under E0 (primary) and E1 (secondary) with their sources, and kcal under both. Modes: `dsh` (the shrunk row, else S), `d` (the unshrunk row, else S) and `s` (S for every name: the shipped rule fed with the given volume through the carve convention). The volume handed to it is the REPORTED volume of whatever volume arm; the densities are defined against the TRUE volume, so a volume error passes through one for one and is not corrected here. A name selects a row only by exact equality of the normalised strings (no synonym, no fuzzy match, no contained word); a name with no row is priced by S. Every S value is the frozen call through `par_kcal_truth.price_true_volume` and every kcal per 100 g comes from `par_kcal_e100.lookup`, so nothing of the shipped rule is re-implemented. The function refuses the name of a TEST category before any lookup. The candidate table, built from all 166 primary objects of the development universe, is `results/par_kcal/frozen_candidate/table.json` with its sha256 in `table.sha256.txt`; the word candidate stays in the path and in the file. Its 36 rows, t2 and s2 are those of T5 in section 2 (gate in 3.2).

**Ranges (part B).** The residual is r = ln(predicted / true) at the true volume of the primary development objects, under the two protocols of amendment A2: SEEN FOOD (each object priced with a table built without that object, leave-one-object-out; modes dsh and d) and NEW FOOD (each object priced with a table built without its whole family, leave-one-family-out; every mode then equals S). It is computed for the mass and for kcal with E0 and with E1 (the predicted mass times the kcal per 100 g of the name, against the object's own sheet kcal; the 2 primary objects without a kcal value are left out of the kcal sets and counted). The half-width h is the ceil((n + 1) x 0.8)-th smallest |r| (split-conformal, 80 % nominal, log scale), one per quantity (mass, kcal E0, kcal E1) and source (`row` from the SEEN FOOD residuals of mode dsh, `shipped rule` from the NEW FOOD residuals); the range of a value v is [v exp(-h), v exp(h)]. Coverage is estimated without re-using an object for its own quantile: the half-width for a family comes from the residuals of the other families and is applied to that family's objects, at nominal 50, 80 and 90 %, with percentile intervals over resamples of whole families (10 000, `default_rng(20261205)`). With a volume arm the log-errors L = ln(reported / true volume) and the stage residuals R are combined by convolution, independence assumed: the half-width is the same quantile of |l + r| over all pairs. For the DEV rows L is the set of all scored DEV items of the cell's mask source, capture and sensor (volume truth only, no weight involved), and R is the residual set of the row's source.

**The function on MAIN's DEV rows (part C).** Population and rows exactly as stage K0b (its loaders: rung B, stock knob set): the 20 primary weighed DEV objects whose pool split is train or val, in 9 families (apple, broccoli, kiwi, lobster, melons, strawberry, sweet potato, tomato slice, yeast bread), kcal lines on the 19 with a kcal value, a second line that adds the 2 objects of suspect weight; ground-truth masks primary, SAM masks second; captures T0, T2 and T6; both sensors. A SAM row named `food` is priced by the function with the true category of its object (from the objects table); the shipped-chain lines keep the name `food`, so the SAM cells credit the function with a name that the chain did not have (17 of the 240 primary rows, none with ground-truth masks). The 19 held-out pool meshes and the open-licence objects carry no weight in this stage; they enter only through the volume log-errors L of the range coverage. Every priced object is priced with a table built without that object, so the figures of the function are cross-validated at object level, not held out. Volume paths: blend = exp(0.75 ln max(v_plane, 1) + 0.25 ln max(v_carve, 1)) (the owner's primary arm), plane, and stock (the shipped gate's volume). Lines per cell: the volume; mass and kcal by the function in modes dsh (primary), d and s, kcal with E0 and with E1; and, copied from stage K0b for the same items, the shipped chain's own mass and kcal on its gate path. Measures, bootstrap and words as in section 2. Paired lines use the same family draws for both arms and subtract B from A, so a negative difference favours A. Besides the three comparisons of the brief, (1) function dsh on the blend against the shipped chain on its gate path, (2) mode dsh against mode s on the same blend volume, and (3) kcal E1 against kcal E0 with the dsh mass, two extra lines (x1, x2) pair mode s on the blend with the shipped chain on its gate path, which isolates the volume arm and the interface; they are labelled extra in the tables. With 6 comparisons, 3 captures and 2 sensors there are 36 paired lines and no multiplicity correction.

**Commands** (through the wrapper, from the worktree): `run_py.sh mod par_kcal_price build`, `run_py.sh script results/par_kcal/scripts/k3_ranges.py` (4.4 seconds, `gates_ranges.json`), `run_py.sh script results/par_kcal/scripts/k3_devrows.py` (146.3 seconds in the last run, `gates.json`; it rebuilds the K0b item table), `run_py.sh scripti results/par_kcal/scripts/k3_indep.py`, `run_py.sh pytest pipeline/tests/test_par_kcal_price.py`, `run_py.sh scripti results/par_kcal/scripts/k3_doccheck.py`.

### 3.2 Gates

All gates pass (`gates.json`, `all_pass` true).
- **Table.** The all-data table built by `build_table` equals the K1 candidate table (`table_alldata.json`) row by row: 36 rows, category, name and n equal, the largest absolute difference of d_row, d_s, m, w and d_shrunk is 0.0 and that of t2 and s2 is 0.0; the candidate file is the table built here (sha256 equal) and loads equal.
- **Densities equal K1's estimators.** For all 166 primary objects the densities of the function under SEEN FOOD (dsh, d) and NEW FOOD equal the `pred_density` of Dsh(S), D(S) and S in K1's `pred.csv`, largest relative difference 4.4e-16.
- **NEW FOOD identity.** With the table built without the object's family, modes dsh and d equal mode s for all 166 objects (largest difference 0.0 g), all are priced by the shipped rule, and mode s equals the K1 shipped mass.
- **K0b reproduced.** The item table rebuilt here through the K0b loaders equals K0b's `items.csv`: 552 rows, 59 columns, largest absolute difference 5.7e-14.
- **Universe consistency.** The 22 priced objects are all in the K1 universe, the primary flags agree, and density, mass and kcal agree with K1's to 2.2e-16 or better.
- **Mode s equals K0b's re-fed lines item by item.** Mode s with the name the chain had gives K0b's re-fed mass and kcal for all 264 rows on all 3 paths (792 line pairs): largest absolute difference 0.0 g in mass and 2.8e-14 in kcal. The 17 rows named `food` are included in this comparison; the lines below price them with the true category.
- **Volume cells.** The volume lines of the 108 cells compared equal K0b's volume cells of the same items (largest absolute difference 7.1e-15); the SAM cells split by kind are not compared, because K0b splits a row named `food` by the chain's kind and this stage by the true category.
- **Tables without the object.** 22 tables were built, each without the object it prices, and all 264 rows were priced from a row (none by the shipped rule), so the SEEN FOOD residual set is the one used for the ranges of these rows.
- **No held-out object.** `dev_items.csv` has 0 rows of a held-out pool mesh and 0 rows without a weight, and no column of a blanked or TEST object.
- **Independent check.** `k3_indep.py` (standard library only) recomputes every n, family count, median, mean, 90th percentile and signed median of `dev_cells.csv` from `dev_items.csv`, every paired line, every half-width of `halfwidths.json` (also at 50 and 90 %, and the extra mode d) and the covered counts of `coverage.csv` from `resid_true_volume.csv`, the residuals from the densities of the same file, the weight and shrunk density of every table row, the sha256 of the table file, the whole table rebuilt from the K0a rows (n, geometric-mean true density, S density, m, t2, s2, w and shrunk density of every category), the combined half-widths, bounds and covered flags of the DEV ranges, and relations inside `dev_items.csv`: 25724 checks, 0 mismatches (`indep_check.txt`). The bootstrap interval ends are not recomputed.
- **Tests.** 17 passed (`pytest_k3.txt`): the table against K1 row by row, a hand-computed table from three made-up objects, `exclude_ids` acting on the row of its category and on the variance components only, mode s equal to the K0a shipped mass for every development object, kcal equal to mass times the K0a lookup value, a name without a row priced by S in every mode, exact normalised matching, the guards (TEST name, mode, volume), the table file and its sha256, the quantile index in exact arithmetic, the half-widths, the convolution against a brute-force loop and the coverage against a brute-force loop with the same family draws.

### 3.3 Tables

**Half-widths and coverage at the true volume** (development objects, primary only; 166 objects for the mass, 164 with a kcal value; 36 families). R1 gives the half-widths; the last three lines are the extra mode d. R2 gives the coverage with the half-width of each family taken from the other families.

| quantity | source | protocol | n | k | h (log scale) | range of a value v |
|---|---|---|---|---|---|---|
| mass | row | SEEN FOOD: leave-one-object-out, mode dsh | 166 | 134 | 0.154 | [0.86 v, 1.17 v] |
| mass | shipped rule | NEW FOOD: leave-one-family-out, every mode equals S | 166 | 134 | 0.260 | [0.77 v, 1.30 v] |
| kcal_e0 | row | SEEN FOOD: leave-one-object-out, mode dsh | 164 | 132 | 0.273 | [0.76 v, 1.31 v] |
| kcal_e0 | shipped rule | NEW FOOD: leave-one-family-out, every mode equals S | 164 | 132 | 0.395 | [0.67 v, 1.48 v] |
| kcal_e1 | row | SEEN FOOD: leave-one-object-out, mode dsh | 164 | 132 | 0.316 | [0.73 v, 1.37 v] |
| kcal_e1 | shipped rule | NEW FOOD: leave-one-family-out, every mode equals S | 164 | 132 | 0.390 | [0.68 v, 1.48 v] |
| mass | row, mode d (extra) | SEEN FOOD: leave-one-object-out, mode d | 166 | 134 | 0.169 | [0.84 v, 1.18 v] |
| kcal_e0 | row, mode d (extra) | SEEN FOOD: leave-one-object-out, mode d | 164 | 132 | 0.271 | [0.76 v, 1.31 v] |
| kcal_e1 | row, mode d (extra) | SEEN FOOD: leave-one-object-out, mode d | 164 | 132 | 0.320 | [0.73 v, 1.38 v] |

| quantity | source | nominal | n obj | n fam | covered | share % [95% CI] |
|---|---|---|---|---|---|---|
| mass | row | 50 % | 166 | 36 | 86 | 51.8 [39.4, 63.3] |
| mass | row | 80 % | 166 | 36 | 131 | 78.9 [68.6, 87.7] |
| mass | row | 90 % | 166 | 36 | 149 | 89.8 [83.4, 95.1] |
| mass | shipped rule | 50 % | 166 | 36 | 82 | 49.4 [37.3, 61.2] |
| mass | shipped rule | 80 % | 166 | 36 | 134 | 80.7 [71.1, 88.9] |
| mass | shipped rule | 90 % | 166 | 36 | 150 | 90.4 [82.8, 96.4] |
| kcal_e0 | row | 50 % | 164 | 36 | 82 | 50.0 [37.6, 63.0] |
| kcal_e0 | row | 80 % | 164 | 36 | 131 | 79.9 [69.4, 89.3] |
| kcal_e0 | row | 90 % | 164 | 36 | 148 | 90.2 [80.3, 97.5] |
| kcal_e0 | shipped rule | 50 % | 164 | 36 | 82 | 50.0 [37.1, 63.3] |
| kcal_e0 | shipped rule | 80 % | 164 | 36 | 129 | 78.7 [65.4, 90.7] |
| kcal_e0 | shipped rule | 90 % | 164 | 36 | 148 | 90.2 [81.1, 97.2] |
| kcal_e1 | row | 50 % | 164 | 36 | 83 | 50.6 [37.7, 63.9] |
| kcal_e1 | row | 80 % | 164 | 36 | 132 | 80.5 [67.8, 91.4] |
| kcal_e1 | row | 90 % | 164 | 36 | 147 | 89.6 [77.5, 99.4] |
| kcal_e1 | shipped rule | 50 % | 164 | 36 | 83 | 50.6 [37.9, 63.4] |
| kcal_e1 | shipped rule | 80 % | 164 | 36 | 131 | 79.9 [66.5, 91.6] |
| kcal_e1 | shipped rule | 90 % | 164 | 36 | 147 | 89.6 [78.0, 98.8] |

**Primary cells on MAIN's DEV rows** (ground-truth masks, capture T0, path blend, primary population: 20 objects in 9 families, kcal on 19). Cross-validated at object level; kcal truth is the sheet kcal, the dataset's FNDDS code times the weight, so every kcal figure is agreement with that table.

*Sensor ip*

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| volume (blend) | 20 | 9 | 5.7 [1.9, 28.4] | 10.9 [4.1, 20.1] | 35.5 [7.1, 38.4] | 1.9 [-1.5, 28.4] |
| mass, shipped chain (gate path) | 20 | 9 | 18.6 [6.3, 44.1] | 22.4 [12.0, 36.0] | 52.9 [24.3, 60.9] | 2.7 [-11.9, 44.1] |
| kcal, shipped chain (gate path) | 19 | 9 | 25.6 [14.5, 34.3] | 24.3 [16.5, 32.1] | 40.4 [34.1, 52.3] | -1.3 [-20.7, 34.0] |
| mass, function dsh | 20 | 9 | 11.3 [5.8, 22.3] | 15.5 [8.6, 24.3] | 32.8 [14.1, 57.7] | 2.8 [-6.2, 20.5] |
| mass, function d | 20 | 9 | 10.0 [5.1, 26.9] | 15.7 [7.9, 25.7] | 30.8 [17.4, 69.3] | 3.6 [-5.8, 19.0] |
| mass, function s | 20 | 9 | 14.1 [6.0, 33.8] | 20.5 [11.9, 30.4] | 45.3 [29.0, 48.1] | -5.9 [-15.6, 33.8] |
| kcal E0, function dsh | 19 | 9 | 15.3 [10.6, 19.7] | 15.9 [11.0, 23.6] | 24.3 [17.8, 57.7] | 0.4 [-16.1, 14.2] |
| kcal E0, function d | 19 | 9 | 13.5 [8.6, 19.7] | 15.5 [9.7, 25.0] | 22.3 [17.5, 69.3] | 2.2 [-8.6, 12.9] |
| kcal E0, function s | 19 | 9 | 20.9 [17.2, 35.1] | 23.3 [17.4, 29.1] | 38.2 [28.0, 45.2] | -12.6 [-24.0, 17.2] |
| kcal E1, function dsh | 19 | 9 | 13.5 [6.7, 32.7] | 20.1 [11.1, 31.2] | 46.6 [14.3, 57.7] | 5.4 [-6.0, 32.0] |
| kcal E1, function d | 19 | 9 | 14.4 [5.8, 30.7] | 20.3 [10.9, 32.1] | 45.0 [21.2, 69.3] | 11.1 [0.0, 30.4] |
| kcal E1, function s | 19 | 9 | 29.0 [9.9, 45.2] | 26.4 [16.4, 36.9] | 48.5 [30.3, 55.7] | -6.0 [-15.6, 42.4] |

*Sensor v3b*

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| volume (blend) | 20 | 9 | 4.8 [2.3, 9.9] | 8.5 [3.7, 15.2] | 22.8 [6.4, 42.1] | 1.2 [-2.3, 9.9] |
| mass, shipped chain (gate path) | 20 | 9 | 21.0 [9.5, 25.9] | 20.6 [13.9, 28.4] | 39.0 [26.1, 56.7] | 5.4 [-23.8, 20.3] |
| kcal, shipped chain (gate path) | 19 | 9 | 19.9 [6.5, 36.1] | 21.5 [13.2, 31.7] | 42.5 [31.2, 56.7] | -1.6 [-30.4, 11.4] |
| mass, function dsh | 20 | 9 | 11.8 [6.2, 18.1] | 13.8 [8.4, 22.1] | 22.4 [17.0, 63.5] | 1.6 [-5.9, 9.3] |
| mass, function d | 20 | 9 | 8.4 [5.7, 17.4] | 13.5 [7.4, 23.3] | 25.2 [16.5, 75.5] | 1.6 [-3.3, 9.5] |
| mass, function s | 20 | 9 | 16.2 [7.2, 34.5] | 19.5 [11.9, 27.5] | 36.9 [28.6, 47.6] | -5.5 [-23.0, 18.4] |
| kcal E0, function dsh | 19 | 9 | 15.3 [8.3, 21.9] | 15.9 [10.4, 24.4] | 24.6 [18.7, 63.5] | -2.3 [-15.4, 10.4] |
| kcal E0, function d | 19 | 9 | 14.1 [8.8, 19.6] | 15.8 [10.2, 25.7] | 23.3 [15.3, 75.5] | -2.1 [-14.1, 11.2] |
| kcal E0, function s | 19 | 9 | 22.0 [11.9, 36.5] | 22.6 [15.8, 30.7] | 41.0 [25.8, 47.6] | -13.1 [-30.7, 10.7] |
| kcal E1, function dsh | 19 | 9 | 14.6 [5.8, 22.0] | 18.6 [9.9, 31.3] | 51.0 [18.1, 63.5] | 2.5 [-3.9, 15.3] |
| kcal E1, function d | 19 | 9 | 13.0 [4.9, 19.6] | 18.2 [9.1, 32.0] | 49.4 [18.5, 75.5] | 3.8 [-0.7, 19.6] |
| kcal E1, function s | 19 | 9 | 23.2 [9.2, 36.5] | 25.4 [15.7, 36.4] | 48.9 [35.6, 61.0] | -6.2 [-23.0, 27.0] |

**Paired comparisons** (A minus B on the same items and the same family draws; ground-truth masks, path blend). Primary block, capture T0:

| comparison | sensor | n obj | n fam | median APE A | median APE B | difference of the medians, points [95% CI] | median of per-object differences, points [95% CI] | word |
|---|---|---|---|---|---|---|---|---|
| 1a: mass: function dsh on the blend minus the shipped chain on its gate path | ip (T0) | 20 | 9 | 11.3 | 18.6 | -7.2 [-20.7, 3.3] | -7.5 [-16.7, 0.1] | NO RESOLVABLE DIFFERENCE |
| 1b: kcal E0: function dsh on the blend minus the shipped chain on its gate path | ip (T0) | 19 | 9 | 15.3 | 25.6 | -10.4 [-19.8, 4.1] | -10.0 [-18.0, 4.3] | NO RESOLVABLE DIFFERENCE |
| 2: mass: mode dsh minus mode s on the same blend volume | ip (T0) | 20 | 9 | 11.3 | 14.1 | -2.8 [-20.4, 5.7] | -5.6 [-13.5, 0.1] | NO RESOLVABLE DIFFERENCE |
| 3: kcal: E1 minus E0 with the dsh mass (the truth uses the FNDDS table) | ip (T0) | 19 | 9 | 13.5 | 15.3 | -1.7 [-10.6, 16.9] | 0.2 [-7.8, 15.4] | DISAGREE |
| x1: mass: mode s on the blend minus the shipped chain on its gate path (the volume arm and the interface alone; extra, not in the brief) | ip (T0) | 20 | 9 | 14.1 | 18.6 | -4.5 [-11.0, 5.2] | 0.4 [-10.7, 4.9] | DISAGREE |
| x2: kcal E0: mode s on the blend minus the shipped chain on its gate path (the volume arm and the interface alone; extra, not in the brief) | ip (T0) | 19 | 9 | 20.9 | 25.6 | -4.7 [-13.1, 5.3] | 3.4 [-9.8, 4.5] | DISAGREE |
| 1a: mass: function dsh on the blend minus the shipped chain on its gate path | v3b (T0) | 20 | 9 | 11.8 | 21.0 | -9.2 [-14.2, 1.8] | -8.8 [-14.2, -2.3] | NO RESOLVABLE DIFFERENCE |
| 1b: kcal E0: function dsh on the blend minus the shipped chain on its gate path | v3b (T0) | 19 | 9 | 15.3 | 19.9 | -4.6 [-17.2, 6.7] | -7.7 [-16.1, 6.7] | NO RESOLVABLE DIFFERENCE |
| 2: mass: mode dsh minus mode s on the same blend volume | v3b (T0) | 20 | 9 | 11.8 | 16.2 | -4.4 [-19.1, 3.2] | -5.5 [-14.5, -0.1] | NO RESOLVABLE DIFFERENCE |
| 3: kcal: E1 minus E0 with the dsh mass (the truth uses the FNDDS table) | v3b (T0) | 19 | 9 | 14.6 | 15.3 | -0.7 [-8.2, 6.7] | 0.0 [-7.3, 7.4] | NO RESOLVABLE DIFFERENCE |
| x1: mass: mode s on the blend minus the shipped chain on its gate path (the volume arm and the interface alone; extra, not in the brief) | v3b (T0) | 20 | 9 | 16.2 | 21.0 | -4.8 [-11.4, 10.6] | -0.9 [-9.1, 2.0] | NO RESOLVABLE DIFFERENCE |
| x2: kcal E0: mode s on the blend minus the shipped chain on its gate path (the volume arm and the interface alone; extra, not in the brief) | v3b (T0) | 19 | 9 | 22.0 | 19.9 | 2.2 [-10.3, 7.1] | 3.0 [-3.2, 6.8] | NO RESOLVABLE DIFFERENCE |

Second block, captures T2 and T6:

| comparison | sensor | n obj | n fam | median APE A | median APE B | difference of the medians, points [95% CI] | median of per-object differences, points [95% CI] | word |
|---|---|---|---|---|---|---|---|---|
| 1a: mass: function dsh on the blend minus the shipped chain on its gate path | ip (T2) | 20 | 9 | 12.3 | 11.9 | 0.4 [-9.0, 3.2] | -3.8 [-8.9, 0.2] | DISAGREE |
| 1b: kcal E0: function dsh on the blend minus the shipped chain on its gate path | ip (T2) | 19 | 9 | 12.8 | 22.1 | -9.3 [-14.1, 1.3] | -8.0 [-15.0, 2.1] | NO RESOLVABLE DIFFERENCE |
| 2: mass: mode dsh minus mode s on the same blend volume | ip (T2) | 20 | 9 | 12.3 | 15.8 | -3.4 [-15.0, 1.4] | -5.8 [-13.2, 0.0] | NO RESOLVABLE DIFFERENCE |
| 3: kcal: E1 minus E0 with the dsh mass (the truth uses the FNDDS table) | ip (T2) | 19 | 9 | 13.8 | 12.8 | 1.0 [-9.6, 12.9] | 0.0 [-7.3, 10.2] | NO RESOLVABLE DIFFERENCE |
| x1: mass: mode s on the blend minus the shipped chain on its gate path (the volume arm and the interface alone; extra, not in the brief) | ip (T2) | 20 | 9 | 15.8 | 11.9 | 3.9 [-0.5, 14.7] | 0.2 [-1.7, 1.9] | NO RESOLVABLE DIFFERENCE |
| x2: kcal E0: mode s on the blend minus the shipped chain on its gate path (the volume arm and the interface alone; extra, not in the brief) | ip (T2) | 19 | 9 | 22.4 | 22.1 | 0.2 [-6.2, 10.2] | 2.0 [-1.1, 2.9] | NO RESOLVABLE DIFFERENCE |
| 1a: mass: function dsh on the blend minus the shipped chain on its gate path | v3b (T2) | 20 | 9 | 8.9 | 15.8 | -6.9 [-20.7, 1.7] | -10.8 [-19.6, 0.6] | NO RESOLVABLE DIFFERENCE |
| 1b: kcal E0: function dsh on the blend minus the shipped chain on its gate path | v3b (T2) | 19 | 9 | 17.4 | 29.2 | -11.7 [-21.2, 0.6] | -12.5 [-17.7, -1.3] | NO RESOLVABLE DIFFERENCE |
| 2: mass: mode dsh minus mode s on the same blend volume | v3b (T2) | 20 | 9 | 8.9 | 14.6 | -5.7 [-14.5, 4.2] | -6.7 [-15.2, -0.1] | NO RESOLVABLE DIFFERENCE |
| 3: kcal: E1 minus E0 with the dsh mass (the truth uses the FNDDS table) | v3b (T2) | 19 | 9 | 8.1 | 17.4 | -9.4 [-13.8, 8.7] | -4.9 [-9.2, 0.0] | NO RESOLVABLE DIFFERENCE |
| x1: mass: mode s on the blend minus the shipped chain on its gate path (the volume arm and the interface alone; extra, not in the brief) | v3b (T2) | 20 | 9 | 14.6 | 15.8 | -1.1 [-10.0, 4.1] | -1.7 [-8.6, 0.9] | NO RESOLVABLE DIFFERENCE |
| x2: kcal E0: mode s on the blend minus the shipped chain on its gate path (the volume arm and the interface alone; extra, not in the brief) | v3b (T2) | 19 | 9 | 18.6 | 29.2 | -10.6 [-13.3, 4.0] | -1.6 [-11.5, 0.6] | NO RESOLVABLE DIFFERENCE |
| 1a: mass: function dsh on the blend minus the shipped chain on its gate path | ip (T6) | 20 | 9 | 14.2 | 11.5 | 2.7 [-9.5, 7.3] | -1.0 [-11.1, 7.0] | DISAGREE |
| 1b: kcal E0: function dsh on the blend minus the shipped chain on its gate path | ip (T6) | 19 | 9 | 11.3 | 22.3 | -11.0 [-15.0, 3.2] | -3.9 [-13.2, 4.6] | NO RESOLVABLE DIFFERENCE |
| 2: mass: mode dsh minus mode s on the same blend volume | ip (T6) | 20 | 9 | 14.2 | 18.2 | -4.0 [-12.6, 0.6] | -4.4 [-12.7, 1.7] | NO RESOLVABLE DIFFERENCE |
| 3: kcal: E1 minus E0 with the dsh mass (the truth uses the FNDDS table) | ip (T6) | 19 | 9 | 13.6 | 11.3 | 2.3 [-9.2, 13.3] | -0.7 [-8.4, 0.0] | DISAGREE |
| x1: mass: mode s on the blend minus the shipped chain on its gate path (the volume arm and the interface alone; extra, not in the brief) | ip (T6) | 20 | 9 | 18.2 | 11.5 | 6.7 [1.6, 9.8] | 4.3 [0.5, 7.1] | WORSE |
| x2: kcal E0: mode s on the blend minus the shipped chain on its gate path (the volume arm and the interface alone; extra, not in the brief) | ip (T6) | 19 | 9 | 19.4 | 22.3 | -3.0 [-10.1, 7.2] | 4.2 [-2.3, 5.8] | DISAGREE |
| 1a: mass: function dsh on the blend minus the shipped chain on its gate path | v3b (T6) | 20 | 9 | 12.5 | 25.8 | -13.3 [-19.3, 1.9] | -9.5 [-13.4, 4.8] | NO RESOLVABLE DIFFERENCE |
| 1b: kcal E0: function dsh on the blend minus the shipped chain on its gate path | v3b (T6) | 19 | 9 | 16.0 | 26.8 | -10.8 [-19.5, 4.1] | -9.5 [-16.2, -1.2] | NO RESOLVABLE DIFFERENCE |
| 2: mass: mode dsh minus mode s on the same blend volume | v3b (T6) | 20 | 9 | 12.5 | 22.0 | -9.5 [-14.5, 1.1] | -4.9 [-14.0, 0.4] | NO RESOLVABLE DIFFERENCE |
| 3: kcal: E1 minus E0 with the dsh mass (the truth uses the FNDDS table) | v3b (T6) | 19 | 9 | 11.6 | 16.0 | -4.4 [-12.8, 10.2] | -1.8 [-8.9, 0.0] | NO RESOLVABLE DIFFERENCE |
| x1: mass: mode s on the blend minus the shipped chain on its gate path (the volume arm and the interface alone; extra, not in the brief) | v3b (T6) | 20 | 9 | 22.0 | 25.8 | -3.8 [-12.5, 6.6] | -1.0 [-7.6, 4.9] | NO RESOLVABLE DIFFERENCE |
| x2: kcal E0: mode s on the blend minus the shipped chain on its gate path (the volume arm and the interface alone; extra, not in the brief) | v3b (T6) | 19 | 9 | 24.5 | 26.8 | -2.4 [-8.5, 5.4] | -1.6 [-8.1, 4.2] | NO RESOLVABLE DIFFERENCE |

**Shipped kind at T0 (blend, ground-truth masks), selected lines.** `single` is whole items priced with the material density (apple, kiwi, sweet potato: 6 objects in 3 families); the rest is pieces and piles (14 objects in 6 families). The full tables with every line are S of `tables.md`.

*ip, single*

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| volume (blend) | 6 | 3 | 2.9 [1.1, 5.7] | 3.5 [1.1, 4.8] | 6.5 [1.5, 7.2] | -0.4 [-5.7, 4.3] |
| mass, shipped chain (gate path) | 6 | 3 | 11.1 [0.9, 18.6] | 10.1 [2.5, 18.6] | 18.6 [6.3, 18.7] | 11.1 [0.3, 18.6] |
| kcal, shipped chain (gate path) | 5 | 3 | 15.5 [10.4, 34.2] | 21.8 [10.4, 34.2] | 34.2 [10.4, 34.3] | 10.4 [-15.0, 34.2] |
| mass, function dsh | 6 | 3 | 5.8 [2.9, 6.0] | 4.9 [2.9, 6.1] | 6.2 [5.4, 6.4] | -2.8 [-6.0, 5.4] |
| mass, function s | 6 | 3 | 5.7 [4.3, 5.9] | 5.5 [4.3, 5.8] | 6.7 [4.3, 7.5] | -1.0 [-5.9, 5.6] |
| kcal E0, function dsh | 5 | 3 | 19.6 [0.4, 19.8] | 14.6 [0.4, 19.8] | 19.8 [0.4, 19.9] | 0.4 [-19.8, 16.5] |

*ip, the rest*

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| volume (blend) | 14 | 6 | 6.2 [2.6, 31.8] | 14.0 [4.7, 25.9] | 36.5 [11.1, 38.4] | 4.3 [-0.8, 31.8] |
| mass, shipped chain (gate path) | 14 | 6 | 24.6 [11.4, 48.2] | 27.7 [15.1, 44.5] | 56.8 [27.2, 60.9] | -2.8 [-24.0, 48.2] |
| kcal, shipped chain (gate path) | 14 | 6 | 28.1 [11.8, 38.4] | 25.2 [15.8, 35.1] | 40.9 [33.6, 52.3] | -6.6 [-30.6, 32.0] |
| mass, function dsh | 14 | 6 | 14.7 [9.2, 32.0] | 20.0 [12.2, 31.6] | 33.6 [14.9, 57.7] | 9.7 [-7.3, 27.1] |
| mass, function s | 14 | 6 | 29.6 [14.1, 42.4] | 26.9 [18.1, 37.2] | 45.6 [30.2, 48.1] | -12.3 [-29.0, 38.1] |
| kcal E0, function dsh | 14 | 6 | 15.2 [10.6, 16.9] | 16.4 [10.4, 27.8] | 29.5 [16.8, 57.7] | 1.5 [-15.3, 15.0] |

*v3b, single*

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| volume (blend) | 6 | 3 | 2.7 [1.4, 4.3] | 2.7 [1.4, 4.3] | 4.3 [1.4, 4.4] | 1.2 [-2.1, 4.3] |
| mass, shipped chain (gate path) | 6 | 3 | 11.0 [7.1, 21.9] | 12.8 [7.0, 21.9] | 21.9 [10.2, 23.5] | 11.0 [7.1, 21.9] |
| kcal, shipped chain (gate path) | 5 | 3 | 8.7 [6.5, 38.0] | 19.4 [6.5, 38.0] | 38.3 [6.5, 39.8] | 6.5 [-7.4, 38.0] |
| mass, function dsh | 6 | 3 | 2.8 [0.7, 6.2] | 4.0 [2.5, 6.2] | 8.7 [2.5, 9.3] | 1.6 [-0.7, 6.2] |
| mass, function s | 6 | 3 | 4.0 [0.9, 8.9] | 4.7 [1.4, 8.9] | 9.2 [1.4, 11.2] | 1.1 [-0.8, 8.9] |
| kcal E0, function dsh | 5 | 3 | 15.4 [2.3, 20.2] | 14.4 [2.3, 20.2] | 20.9 [2.3, 23.7] | -2.3 [-14.7, 20.2] |

*v3b, the rest*

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| volume (blend) | 14 | 6 | 6.3 [4.3, 15.9] | 10.9 [4.5, 19.8] | 28.1 [6.8, 42.1] | 1.0 [-5.1, 15.9] |
| mass, shipped chain (gate path) | 14 | 6 | 23.9 [13.9, 33.9] | 24.0 [16.2, 33.9] | 41.1 [33.9, 56.7] | -4.2 [-24.0, 21.1] |
| kcal, shipped chain (gate path) | 14 | 6 | 21.9 [7.2, 31.6] | 22.3 [12.9, 34.9] | 43.9 [28.3, 56.7] | -8.6 [-31.2, 7.2] |
| mass, function dsh | 14 | 6 | 15.0 [12.0, 21.7] | 18.0 [12.5, 29.6] | 25.2 [19.3, 63.5] | 2.9 [-14.6, 14.4] |
| mass, function s | 14 | 6 | 26.3 [18.4, 35.2] | 25.8 [19.4, 33.6] | 38.9 [35.2, 47.6] | -13.0 [-34.5, 22.7] |
| kcal E0, function dsh | 14 | 6 | 14.4 [8.3, 22.0] | 16.5 [9.7, 29.1] | 26.7 [18.5, 63.5] | -3.4 [-21.9, 5.1] |

**Ranges on the DEV rows** (ground-truth masks, capture T0, path blend):

| sensor | quantity | residual source | n items | h volume only | h of this stage | h combined | range of a value v | covered | share % |
|---|---|---|---|---|---|---|---|---|---|
| ip | kcal | row | 19 | 0.250 | 0.273 | 0.335 | [0.72 v, 1.40 v] | 17 | 89.5 |
| ip | mass | row | 20 | 0.250 | 0.154 | 0.272 | [0.76 v, 1.31 v] | 16 | 80.0 |
| v3b | kcal | row | 19 | 0.178 | 0.273 | 0.330 | [0.72 v, 1.39 v] | 17 | 89.5 |
| v3b | mass | row | 20 | 0.178 | 0.154 | 0.254 | [0.78 v, 1.29 v] | 19 | 95.0 |

The other volume paths (plane, stock), captures T2 and T6, the SAM masks (second line) and the 2 objects of suspect weight (second line) are in `tables.md` (sections V, C, M and X) and `dev_cells.csv`; they are not read here.

### 3.4 Reading

**In short.** Fed with the blend volume and priced from a measured row, the candidate function has the lower median error than the shipped chain on its gate path in all four primary lines (mass and kcal E0, two sensors), by 4.6 to 10.4 points, but with 20 objects in 9 families none of the four differences is resolved. The two kinds of food pull in different directions: for whole items the change comes with the blend volume, for pieces and piles it comes with the measured rows. Kcal with the FNDDS-only lookup E1 shows no resolvable gain over E0. At the true volume the 80 % ranges are narrower for a food with a measured row than for one without, and their coverage matches the nominal level.

**What the function changes on these rows (comparison 1).** At capture T0 with ground-truth masks and the blend volume, the volume itself has a median APE of 5.7 [1.9, 28.4] (ip) and 4.8 [2.3, 9.9] (v3b). The shipped chain on its gate path has a mass median APE of 18.6 [6.3, 44.1] and 21.0 [9.5, 25.9] and a kcal median APE of 25.6 [14.5, 34.3] and 19.9 [6.5, 36.1]. The function in mode dsh has 11.3 [5.8, 22.3] and 11.8 [6.2, 18.1] for the mass, 15.3 [10.6, 19.7] and 15.3 [8.3, 21.9] for kcal with E0, and 13.5 [6.7, 32.7] and 14.6 [5.8, 22.0] for kcal with E1. The differences of the medians favour the function in all four pairs of the primary block: -7.2 [-20.7, 3.3] and -9.2 [-14.2, 1.8] points for the mass, -10.4 [-19.8, 4.1] and -4.6 [-17.2, 6.7] for kcal E0. Every interval contains 0, so all four read NO RESOLVABLE DIFFERENCE; at v3b the median of the per-object mass differences is -8.8 [-14.2, -2.3], an interval below 0, but the rule needs both intervals. Over the 6 lines of each comparison, the kcal pair (1b) has the function lower in every line, by 4.6 to 11.7 points, and no line reads BETTER; in the mass pair (1a) the function is not lower at the ip sensor for T2 (12.3 against 11.9) and T6 (14.2 against 11.5), and those two lines read DISAGREE.

**Where the change comes from.** *Measured rows (comparison 2).* Mode dsh against mode s on the same blend volume has a negative difference of the medians and a negative median of per-object differences in all 6 lines (at T0: -2.8 [-20.4, 5.7] at ip and -4.4 [-19.1, 3.2] at v3b), but none is resolved: all 6 read NO RESOLVABLE DIFFERENCE. *Volume arm and interface (extra lines x1 and x2).* Mode s on the blend against the shipped chain on its gate path has no consistent direction: at T0 the mass difference at ip is -4.5 [-11.0, 5.2] with a median of per-object differences of 0.4 (DISAGREE), at v3b -4.8 [-11.4, 10.6] (NO RESOLVABLE DIFFERENCE); for kcal E0 -4.7 at ip (DISAGREE) and 2.2 at v3b; at T6 with ip the mass line reads WORSE, 6.7 [1.6, 9.8]. So the volume arm and the interface alone give no consistent direction in these rows: none of the T0 lines is resolved, and the one line with a word reads WORSE. *By kind.* The two kinds explain this. For whole items (apple, kiwi, sweet potato) mode s on the blend is already well below the shipped chain on its gate path (5.7 [4.3, 5.9] against 11.1 [0.9, 18.6] at ip, 4.0 [0.9, 8.9] against 11.0 [7.1, 21.9] at v3b) and the measured rows add nothing (function dsh 5.8 [2.9, 6.0] and 2.8 [0.7, 6.2]): for whole items the change comes with the blend volume. For pieces and piles mode s on the blend is above the shipped chain (29.6 [14.1, 42.4] against 24.6 [11.4, 48.2] at ip, 26.3 [18.4, 35.2] against 23.9 [13.9, 33.9] at v3b) and the measured rows bring it to 14.7 [9.2, 32.0] and 15.0 [12.0, 21.7]: for those the change comes with the measured rows, which is what section 2 found at the true volume. These cells hold 6 and 14 objects in 3 and 6 families and carry no word. *Table choice (comparison 3).* Kcal E1 against kcal E0 with the dsh mass, where the truth uses the FNDDS table and so favours E1 in agreement, has medians of 13.5 against 15.3 at ip and 14.6 against 15.3 at v3b, and reads DISAGREE at ip and NO RESOLVABLE DIFFERENCE at v3b at T0; E0 stays primary, as stage K2 decided.

**Word counts.** All 36 paired lines: BETTER 0, WORSE 1, DISAGREE 7, NO RESOLVABLE DIFFERENCE 28. Primary block (capture T0, 12 lines): BETTER 0, WORSE 0, DISAGREE 3, NO RESOLVABLE DIFFERENCE 9. Second block (captures T2 and T6, 24 lines): BETTER 0, WORSE 1, DISAGREE 4, NO RESOLVABLE DIFFERENCE 19. Comparison 1a over the 6 lines (3 captures, 2 sensors): BETTER 0, WORSE 0, DISAGREE 2, NO RESOLVABLE DIFFERENCE 4. Comparison 1b over the 6 lines (3 captures, 2 sensors): BETTER 0, WORSE 0, DISAGREE 0, NO RESOLVABLE DIFFERENCE 6. Comparison 2 over the 6 lines (3 captures, 2 sensors): BETTER 0, WORSE 0, DISAGREE 0, NO RESOLVABLE DIFFERENCE 6. Comparison 3 over the 6 lines (3 captures, 2 sensors): BETTER 0, WORSE 0, DISAGREE 2, NO RESOLVABLE DIFFERENCE 4. Comparison x1 over the 6 lines (3 captures, 2 sensors): BETTER 0, WORSE 1, DISAGREE 1, NO RESOLVABLE DIFFERENCE 4. Comparison x2 over the 6 lines (3 captures, 2 sensors): BETTER 0, WORSE 0, DISAGREE 2, NO RESOLVABLE DIFFERENCE 4.

**Ranges at the true volume.** The 80 % half-widths on the log scale are 0.154 for the mass of a food with a measured row (range [0.86 v, 1.17 v]) and 0.260 without one (range [0.77 v, 1.30 v]); for kcal with E0 they are 0.273 and 0.395, and with E1 0.316 and 0.390. Mode d, the unshrunk row, has 0.169, 0.271 and 0.320. The coverage estimated with the half-width of each family taken from the other families lies between 78.7 and 80.7 % at nominal 80 % for the six half-widths, with intervals from 65.4 to 91.6 % (n = 164 or 166 objects in 36 families); between 49.4 and 51.8 % at nominal 50 % and between 89.6 and 90.4 % at nominal 90 %. Every nominal level lies inside every interval, so the ranges are calibrated at the true volume as far as 36 families can show; the intervals are wide because objects of one family are alike and the unit of resampling is the family.

**Ranges with a pipeline volume.** On the DEV rows (blend, T0, ground-truth masks) the convolved half-width is 0.272 at ip and 0.254 at v3b for the mass, and 0.335 and 0.330 for kcal E0; the volume stage alone has 0.250 and 0.178, and the function alone 0.154 for the mass and 0.273 for kcal. All 264 priced rows had a row, so the residual set is the SEEN FOOD one. Of the 20 items, 16 (80.0 %) at ip and 19 (95.0 %) at v3b have their true mass inside the range, and 17 of 19 (89.5 %) have their true kcal (E0) inside it at both sensors. Twenty items cannot resolve a coverage to better than about 10 points, so these counts agree with the nominal 80 % without confirming it.

### 3.5 What is not verified

- **Object-level cross-validation, not a held-out figure.** Each of the 20 objects is priced with a table built without it, but its category mates, from the same dataset and possibly the same capture session, are in the table. The figures of the function are therefore SEEN FOOD figures like those of section 2. Nothing held out has been opened: no TEST category, no held-out pool mesh weight, no row of the sealed set.
- **20 objects in 9 families.** The intervals are wide, and of the 36 paired lines none reads BETTER; the points favour the function, but no gain on the DEV rows is resolved. The kind solid, where measured rows gained most in section 2, is absent from this population (its categories are held-out pool meshes). The kind cells have 3 and 6 families and carry no word.
- **Ranges.** The coverage is estimated with 36 families; the residuals of the other families were produced by tables that contained the held-out family's objects, a small dependence the estimate does not remove. The convolution assumes that the volume error and the stage residual are independent, which is not tested. On the DEV rows L contains the cell's own items and R contains the residuals of the 20 priced objects themselves, so that coverage is partly in-sample; 20 items cannot resolve it to better than about 10 points. The kcal ranges carry the error of the kcal lookup only as far as it shows in the residuals of the 36 development names; a name that gets the generic fallback row is not covered by a range of its own.
- **Kcal is agreement with a table.** The kcal truth is the dataset's FNDDS code times the weight, so the E1 comparison favours E1 and the ranges for kcal measure agreement with that table, not nutrition accuracy.
- **Names.** A row is selected by exact equality of the normalised name. On ground-truth masks the name is the true category; on SAM masks a row named `food` is priced with the true category by the function, which the chain could not do (17 of the 240 primary rows). How a scene item name from the chain selects a row is not tested here.
- **Guard.** The function refuses TEST category names until a dated freeze step lifts the guard; scoring held-out objects and rows needs that step and loader calls that this stage does not write.
- **Candidate, not frozen.** The table, its half-widths and the mode are a candidate; the freeze is a later dated section of this document, after the planner's review. The limits of sections 1 and 2 still hold.

## 4. Freeze, and the plan of the one held-out scoring

Written by the planner on 2026-12-05 at 08:58 CST (clock read before writing), after stages K0 to K3 and before any held-out weight, any row of a TEST scene, or any file of MAIN's branch under `results/voldial/test/` other than `dev_arm_volumes.csv` and `arm_volumes_schema.md` had been read by this track. **The commit that adds this section together with `results/par_kcal/frozen/FREEZE.json` is the freeze commit.** Its hash is logged in `/home/nate/Thesis/COORDINATION.md` before the scoring of 4.4 is run. `FREEZE.json` holds the sha256 of every file named below; the scorer refuses to run when one of them differs.

### 4.1 What is frozen
- **The re-pricing function** `par_kcal_price.price(name, volume_ml, table, mode="dsh")`: mass = the REPORTED volume of the volume arm x a density defined against the true volume. Density = the shrunk measured row when the normalised name equals the name of a row (36 foods, from the 166 primary objects of the development universe; table `results/par_kcal/frozen/table.json`, a byte copy of the candidate table of stage K3); otherwise the shipped rule S fed with that volume through the carve convention. Constants of the rows: t2 = 0.0216, s2 = 0.0152 as stored in the table. kcal = mass x kcal per 100 g / 100 with the SHIPPED lookup E0 (primary, by the declared criterion of 0.6 applied in stage K2); the FNDDS-only lookup E1 is computed next to it as a labelled secondary. Secondary modes computed and labelled, never primary: `d` (the unshrunk row) and `s` (the shipped rule for every name).
- **The ranges**: the six half-widths of `results/par_kcal/frozen/halfwidths.json` (80 % nominal, log scale; mass, kcal E0, kcal E1, each for a name with a row and for a name priced by the shipped rule), and, with a volume arm, the convolution of the stage's residuals (`resid_true_volume.csv`) with the volume log-errors of the DEV items of the same arm, capture, sensor and mask source (`vol_logerr_dev.csv`, taken from MAIN's `dev_arm_volumes.csv`).
- **The code**: `pipeline/eval/par_kcal_truth.py`, `par_kcal_rows.py`, `par_kcal_est.py`, `par_kcal_e100.py`, `par_kcal_price.py`, the scorer `par_kcal_heldout.py` and the runner `scripts/par_kcal_heldout.sh`; the frozen pipeline's own code and data (the fingerprint and the hashes of stage K0a).
- **The held-out objects, by id** (`results/par_kcal/frozen/heldout_ids.json`, built from metadata only: ids, categories and split labels): G1 = the 27 objects of the single-food TEST scenes that have a sheet weight (13 train / val pool meshes, 14 held-out pool meshes); G2 = the 19 DEV objects of the single-food set that are held-out pool meshes; G3 = the 13 pool meshes of split train or val that belong to a TEST category and are NOT objects of the single-food set (Bagel 7, Baked_Potato 3, Cauliflower 1, Tomato 2). The scorer reads the truth of exactly these 59 objects and of no other removed object. The lychee scene (open-licence object, no weight) has volume lines only.

### 4.2 What this track had seen before the freeze
The development universe (184 pool objects of split train or val outside the TEST categories, 166 primary); MAIN's round-1 DEV rows, with weights for the 22 weighed DEV objects that are train or val meshes; MAIN's `dev_arm_volumes.csv` (volumes of the 46 round-1 DEV scenes). Not seen: any weight, density or kcal of G1, G2 or G3; any row of a TEST scene; any of MAIN's reference-arm files with truth columns. From general knowledge, not from data, and not used for any rule: some TEST foods are hollow or made of florets (a pepper, a cauliflower), for which the shipped bulk rows may sit on either side of the truth; no rule was added for them.

### 4.3 What the freeze means for the held-out foods
No held-out object has a measured row (by construction: G1 and G2 are foods outside the development universe). On them the function in every mode is the shipped rule S fed with the reported volume, so the held-out scoring measures (a) the shipped density rule on new foods at true volume, (b) mass and kcal when the owner's volume arm is fed to it through this track's interface, (c) the coverage of the ranges. The gain of a measured row (stage K1, cross-validated) gets one small confirmation, H2 below.

### 4.4 The one scoring (one command, `scripts/par_kcal_heldout.sh`, on a checkout of the freeze commit; inputs: MAIN's `test_arm_volumes.csv`, `dev_arm_volumes.csv` and, when it exists, `dev_added_arm_volumes.csv`; run only after MAIN's log says "TEST rows committed")
Measures as 0.4; families by the map of `SPLIT_v2.json`; primary lines without `mass_suspect` objects, a second line with them; intervals by the family bootstrap of 0.3. A cell with fewer than 5 families is printed with its numbers and marked as not assessed (no word).
- **H1, new food at true volume** (truth only). Groups G1, G2, G1 and G2 together, and G3 as an extra line. Lines: mass by the function (= S); kcal per 100 g by E0 and by E1; kcal at true volume by E0 and by E1; by shipped kind; a per-category table (n, geometric-mean true density, S density, bias in percent, kcal-per-100-g bias). Reference from development, printed next to it: NEW FOOD, S, 10.6 [7.5, 13.9].
- **H2, seen-food confirmation.** Rows for the four categories of G3, built by the frozen recipe from the G3 objects only (shrink weight w = n t2 / (n t2 + s2) with the frozen t2 and s2), applied to the G1 objects of those categories (10 objects: bagel 1, baked potato 3, cauliflower 3, tomato 3) at true volume: mass in modes dsh, d and s; per-object APE differences dsh minus s and d minus s; how many objects improve. Four categories cannot carry a family interval: the result is descriptive and says so.
- **H3, pipeline volumes** (ground-truth masks primary, the chain's SAM masks second; rung B; capture T0; both sensors). For G1 (TEST scenes) and G2 (their DEV scenes), separately and together: the volume error of arm C1 (the owner's primary arm) and of C2, R0 and R1; mass and kcal (E0, E1) by the function fed with each of these volumes. The function on R0 or R1 equals the frozen chain's own mass whenever its gate takes the carve path (it took it for every weighed DEV item at T0); that line is printed as "the shipped rule on the shipped gate's volume". Paired: the function on C1 minus the function on R0, for mass and for kcal E0.
- **H4, ranges.** At true volume: the share of G1 and G2 objects whose true mass and true kcal lie inside the range of a name priced by the shipped rule (half-widths 0.260 for mass, 0.395 for kcal E0, 0.390 for kcal E1), with a family-bootstrap interval. At pipeline volume (C1, T0, ground-truth masks, each sensor): the same with the convolved half-width.
- **Primary endpoints, named now**: (P1) H1, median APE of the mass at true volume on G1 and G2 together; (P2) H3, median APE of kcal E0 with arm C1 at T0, ground-truth masks, G1 and G2 together, each sensor; (P3) H4, coverage of the 80 % mass range at true volume on G1 and G2 together. Everything else is descriptive. The planner's expectation, for the record: P1 near the development figure of 10.6 with a wide interval; P3 between 65 and 90 %.

### 4.5 After the scoring
Nothing of the function, the table, the ranges or the scorer is changed and scored again on these objects. A later version is labelled as developed after the look at the weights of G1, G2 and G3 (MAIN's pre-registration of the new sealed set carries the 33 held-out mesh ids of G1 and G2 as a stratum). The five DEV scenes that MAIN restored after round 1 (kiwi, mango, melons, onion, strawberry: development objects of the table) are not held out; they are added to the DEV table of section 3 by a separate, labelled re-run.

## 5. The held-out scoring (run once, after the freeze)

Written by worker K5 on 2026-12-05, after the run and from the output files. The scoring of section 4.4 was run once, with the code, the table and the ranges of the freeze commit, on the two input files of MAIN's branch. Sections 0 to 4 and the amendments of this document are byte-identical to the freeze commit's document (checked by `results/par_kcal/scripts/k5_doccheck.py`). Every number below stands in a file of `results/par_kcal/heldout/` (the runner's outputs), of `results/par_kcal/k5/` (counts and checks made after the run) or of an earlier stage that is named. The tables of the subsection "Tables" are copied line by line from `results/par_kcal/heldout/tables.md`; the per-object table of H2 is generated from `h2_objects.csv` (`results/par_kcal/k5/h2_per_object.md`).

### 5.1 What was run

**Command**, on a checkout whose HEAD was the freeze commit (`git status --short` empty, `git diff --stat` against the freeze commit empty):

```
scripts/par_kcal_heldout.sh 56eeedee718c75472399f06c924d99bd8ba6fe8d <test_arm_volumes.csv> <dev_arm_volumes.csv> results/par_kcal/heldout
```

- **Result of the run.** It completed at the first attempt (exit status 0; `results/par_kcal/k5/event_log.txt`), in 15.3 seconds, written at 2026-12-05 15:33:52 UTC (`run.json`), python 3.10.12, numpy 1.26.4. Before scoring, the runner verified that all 17 files of `FREEZE.json` have their frozen sha256 (`FREEZE.json` sha256 `0365a074d53866477c0da41a70de0d8fb127a7bb9452fd7040ad9cc91e8afcf4`), that the freeze commit given is the last commit that touched `FREEZE.json`, that the pipeline fingerprint and the four data hashes of stage K0a match, and that for every held-out name the function equals the shipped rule S (no held-out name has a table row). Intervals: 95 % percentile bootstrap over whole families, 10000 resamples, seed 20261205.
- **Independent check.** `results/par_kcal/scripts/k4_indep.py` (standard library only) recomputed every cell, paired point, coverage count, the H2 rows and the endpoints from the item files: 5393 checks, 0 mismatches, 0 coverage items on the range boundary.
- **Second run.** The same command, same checkout, same two input files, into a scratch directory outside the repository: the independent check gives the same verdict, and every file of the first run except `run.json` (which carries the time; two lines differ, `written_at_utc` and `seconds`) is byte-identical in the second run (`results/par_kcal/k5/rerun_compare.txt`). The sha256 of the files of the first run are in `results/par_kcal/heldout/SHA256SUMS.txt`.

**Input files** (read-only exports from MAIN's branch `worktree-state-of-work-and-fixes` with plain `git show`; sha256 also in `run.json` and `results/par_kcal/k5/inputs_check.txt`):
- test rows: `results/voldial/test/test_arm_volumes.csv` at commit `77e7ce37747ff3c6d9c46624fef8e9d0cc79e7f5`, sha256 `ec22ae5f261df76bd9310914c3ada9603201b4cc5add1dbbb44b159f129013ce`;
- development rows: `results/voldial/test/dev_arm_volumes.csv` at commit `2ed70548ae8fb1349c4551c4301eb20ceaacf059`, sha256 `6d62e4b7757f5a93f6689f3549415dd5a79b430bf476a8baba305dfadf32e0a2` (the file the frozen `vol_logerr_dev.csv` was built from);
- the header line of both files equals the header line recorded in `FREEZE.json` (checked before the run);
- `dev_added_arm_volumes.csv` was not an input: the frozen runner takes the two files above, and the five restored development scenes belong to the separate labelled re-run of section 4.5. No other file of `results/voldial/test/` and nothing under `results/mf3d/arms/` was read.

**Objects, rows and families** (`results/par_kcal/k5/counts.txt`, made by `results/par_kcal/k5/k5_counts.py` from the runner's files):
- G1: 27 objects, 18 primary in 7 families, 9 mass_suspect, 10 families in all
- G2: 19 objects, 13 primary in 6 families, 6 mass_suspect, 7 families in all
- G1 and G2 together: 46 objects in 16 families; primary 31 in 12 families; mass_suspect 15
- G3: 13 objects, 12 primary in 3 families, 1 mass_suspect, 4 families in all
- Pool meshes: G1 holds 13 of split train or val and 14 of split test; the 19 objects of G2 are all held-out (test) meshes; the 13 objects of G3 are train or val meshes of four TEST categories. The open-licence lychee scene (1 object, no sheet weight) has volume lines only (group OL).
- Rows: the two input files hold 1776 rows together. The scorer used 188 of them (47 objects, each in 4 cells: masks gt and sam, sensors ip and v3b, rung B, capture T0), 4 of them for the lychee object. 108 rows belong to other objects of the DEV file (46 DEV items, 19 of them in G2) and 1480 rows are of other rungs, captures, mask sources or sensors; they were not used. `h3_items.csv` holds 752 item lines (G1 432, G2 304, OL 16) for the four arms C1, C2, R0 and R1; no arm cell is empty.

**What the scorer left out, and why.**
- The 15 `mass_suspect` objects of G1 and G2 (9 and 6) are not in the primary lines, as declared in section 0.3; they are in the line "with suspect" of every H1 table, in `h4_coverage.csv` and in `h3_cells.csv`. Four categories have no primary object at all: Bell Pepper, Cabbage and Cauliflower (3 objects each, G1) and Cucumber (2 objects, G2). One of the 13 G3 objects (a cauliflower) is `mass_suspect`.
- H2: the three G1 cauliflowers have no row, because the only G3 cauliflower is `mass_suspect` and never builds a row. They are listed in `h2_summary.json` as `scored_objects_without_a_row`, so 7 of the 10 objects named in section 4.4 were scored (bagel 1, baked potato 3, tomato 3).
- A cell with fewer than 5 families is printed with its numbers and marked "not assessed (fewer than 5 families)"; no word is printed for it.
- H3 is scored on rung B and capture T0 only. The line with the `mass_suspect` objects of H3 is only in `h3_cells.csv`.

### 5.2 The three primary endpoints

Copied from `tables.md`:

| endpoint | what | value | n | n fam |
|---|---|---|---|---|
| P1 | H1: median APE of the mass at true volume, G1+G2, primary line (no mass_suspect object) | 8.4 [5.5, 16.8] | 31 | 12 |
| P2 (ip) | H3: median APE of kcal E0 with arm C1 at T0, ground-truth masks, G1+G2, primary line, each sensor | 16.9 [4.1, 24.0] | 31 | 12 |
| P2 (v3b) | H3: median APE of kcal E0 with arm C1 at T0, ground-truth masks, G1+G2, primary line, each sensor | 14.2 [8.0, 33.5] | 31 | 12 |
| P3 | H4: coverage of the 80 % mass range at true volume, G1+G2, primary line | 77.4 % [61.1, 92.9] (24 of 31; h 0.260) | 31 | 12 |

- **P1, median APE of the mass at true volume, G1 and G2 together: 8.4 [5.5, 16.8] (31 objects in 12 families).** Development figure: NEW FOOD, S, 10.6 [7.5, 13.9] (stage K1, 166 primary objects in 36 families); the same line of stage K1 has the mean 13.6 [11.0, 16.4], the 90th percentile 29.7 [27.1, 33.5] and the median signed error -1.8 [-9.1, 1.6], against 14.6 [8.6, 20.5], 32.9 [16.1, 50.0] and -1.4 [-11.4, 2.1] here. Planner's expectation (section 4.4): "P1 near the development figure of 10.6 with a wide interval". It held: the point is below the development figure, 10.6 lies inside the interval, and the interval is wider than the development interval. The data do not show the held-out median to be better or worse than the development one. With the `mass_suspect` objects included (46 objects in 16 families) the median is 10.4 [6.7, 32.7], the mean 21.0 [13.9, 29.3] and the 90th percentile 45.1 [33.7, 51.7].
- **P2, median APE of kcal (shipped lookup E0) with arm C1 at T0, ground-truth masks, G1 and G2 together: 16.9 [4.1, 24.0] at ip and 14.2 [8.0, 33.5] at v3b (31 objects in 12 families).** Development figures (stage K3, MAIN's DEV rows, arm blend = C1, T0, ground-truth masks, 19 objects with a kcal value in 9 families, object-level cross-validation): the function with every name priced by the shipped rule (mode s, the case of the held-out foods) 20.9 [17.2, 35.1] at ip and 22.0 [11.9, 36.5] at v3b; the function with measured rows (mode dsh) 15.3 [10.6, 19.7] and 15.3 [8.3, 21.9]; the shipped chain on its gate path 25.6 [14.5, 34.3] and 19.9 [6.5, 36.1]. Section 4.4 states no expectation for P2, so there is no verdict. The held-out medians are lower than the development medians of mode s at both sensors and close to those of mode dsh; the intervals overlap widely, the objects differ, and no test of the difference was planned.
- **P3, coverage of the 80 % mass range at true volume, G1 and G2 together: 77.4 % [61.1, 92.9] (24 of 31 objects in 12 families; half-width 0.260).** Development figure (stage K3, shipped rule, half-width of each family taken from the other families, 166 objects in 36 families, nominal 80 %): 80.7 [71.1, 88.9]. Planner's expectation: "P3 between 65 and 90 %". It held: 77.4 % lies inside that band, and the nominal 80 % lies inside the interval. On the line with the `mass_suspect` objects the coverage is 63.0 % [43.6, 80.6] (29 of 46), below 65 %. G1 alone has 83.3 % [62.5, 95.2] (15 of 18) and G2 alone 69.2 % [33.3, 91.7] (9 of 13).

### 5.3 Tables

Copied from `tables.md` in the order of that file. APE and signed error are in percent; "all objects" is the primary line (no `mass_suspect` object), "with suspect" the second line. The intervals are the 95 % family-bootstrap intervals; the truth of kcal is the sheet kcal, the dataset's own FNDDS code times the weight.

#### H1 New food at true volume (truth only)

##### G1: mass by the function at true volume and true name

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 18 | 7 | 7.4 [1.7, 19.1] | 10.0 [5.2, 17.1] | 27.4 [10.2, 32.9] | -2.1 [-10.5, 1.4] |
| all objects (with suspect) | 27 | 10 | 8.4 [2.9, 32.4] | 14.5 [8.0, 22.2] | 35.0 [16.2, 38.7] | -7.4 [-22.2, 0.5] |
| shipped kind pieces | 3 | 2 (not assessed (fewer than 5 families)) | 32.4 [25.8, 32.9] | 28.1 [25.8, 32.9] | 32.8 [32.4, 32.9] | -19.1 [-25.8, 32.9] |
| shipped kind pieces (with suspect) | 12 | 5 | 32.7 [10.5, 35.0] | 24.7 [14.7, 33.2] | 36.9 [32.4, 40.9] | -25.8 [-35.0, 6.3] |
| shipped kind single | 12 | 4 (not assessed (fewer than 5 families)) | 4.2 [1.4, 7.9] | 4.8 [2.1, 7.6] | 10.1 [5.1, 10.4] | -0.9 [-7.9, 1.4] |
| shipped kind solid | 3 | 1 (not assessed (fewer than 5 families)) | 10.5 [10.5, 10.5] | 12.6 [12.6, 12.6] | 22.3 [22.3, 22.3] | -10.5 [-10.5, -10.5] |

##### G1: kcal per 100 g, shipped lookup E0

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 18 | 7 | 8.4 [0.0, 10.0] | 8.1 [2.5, 15.9] | 16.9 [8.4, 33.0] | 0.0 [-10.0, 8.4] |
| all objects (with suspect) | 27 | 10 | 8.4 [0.0, 10.0] | 8.8 [3.8, 14.8] | 19.4 [9.3, 33.0] | 0.0 [-10.0, 6.5] |
| shipped kind pieces | 3 | 2 (not assessed (fewer than 5 families)) | 33.0 [0.0, 33.0] | 22.0 [0.0, 33.0] | 33.0 [0.0, 33.0] | -33.0 [-33.0, 0.0] |
| shipped kind pieces (with suspect) | 12 | 5 | 12.7 [0.0, 33.0] | 13.3 [3.2, 24.0] | 31.7 [10.0, 33.0] | -7.7 [-33.0, 0.0] |
| shipped kind single | 12 | 4 (not assessed (fewer than 5 families)) | 4.2 [0.0, 10.0] | 4.6 [0.0, 9.2] | 10.0 [0.0, 10.0] | 0.0 [-10.0, 8.4] |
| shipped kind solid | 3 | 1 (not assessed (fewer than 5 families)) | 8.5 [8.5, 8.5] | 8.0 [8.0, 8.0] | 8.9 [8.9, 8.9] | 6.5 [6.5, 6.5] |

##### G1: kcal per 100 g, FNDDS-only lookup E1 (secondary)

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 18 | 7 | 0.0 [0.0, 8.5] | 5.0 [0.0, 13.9] | 16.2 [0.0, 33.0] | 0.0 [0.0, 0.0] |
| all objects (with suspect) | 27 | 10 | 0.0 [0.0, 10.0] | 6.8 [1.6, 13.5] | 19.4 [3.0, 33.0] | 0.0 [-9.0, 0.0] |
| shipped kind pieces | 3 | 2 (not assessed (fewer than 5 families)) | 33.0 [0.0, 33.0] | 22.0 [0.0, 33.0] | 33.0 [0.0, 33.0] | -33.0 [-33.0, 0.0] |
| shipped kind pieces (with suspect) | 12 | 5 | 12.7 [0.0, 33.0] | 13.3 [3.2, 24.0] | 31.7 [10.0, 33.0] | -7.7 [-33.0, 0.0] |
| shipped kind single | 12 | 4 (not assessed (fewer than 5 families)) | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| shipped kind solid | 3 | 1 (not assessed (fewer than 5 families)) | 8.5 [8.5, 8.5] | 8.0 [8.0, 8.0] | 8.9 [8.9, 8.9] | 6.5 [6.5, 6.5] |

##### G1: kcal at true volume, E0

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 18 | 7 | 9.4 [1.7, 20.4] | 14.4 [6.4, 27.2] | 36.8 [15.5, 54.8] | -2.1 [-17.5, 1.7] |
| all objects (with suspect) | 27 | 10 | 14.3 [6.6, 32.9] | 19.1 [11.1, 28.4] | 40.6 [22.3, 52.9] | -14.1 [-30.9, 0.4] |
| shipped kind pieces | 3 | 2 (not assessed (fewer than 5 families)) | 45.8 [32.9, 50.3] | 44.5 [32.9, 50.3] | 53.0 [32.9, 54.8] | -45.8 [-50.3, 32.9] |
| shipped kind pieces (with suspect) | 12 | 5 | 33.9 [20.6, 45.8] | 32.5 [24.5, 42.4] | 49.6 [32.9, 54.8] | -33.0 [-45.8, -14.2] |
| shipped kind single | 12 | 4 (not assessed (fewer than 5 families)) | 5.7 [1.4, 17.1] | 7.9 [2.8, 14.6] | 17.4 [7.8, 19.4] | 0.0 [-17.1, 5.1] |
| shipped kind solid | 3 | 1 (not assessed (fewer than 5 families)) | 7.1 [7.1, 7.1] | 10.1 [10.1, 10.1] | 17.7 [17.7, 17.7] | -7.1 [-7.1, -7.1] |

##### G1: kcal at true volume, E1 (secondary)

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 18 | 7 | 7.2 [1.7, 20.4] | 12.3 [5.0, 25.3] | 36.8 [10.2, 54.8] | -2.9 [-9.4, 0.7] |
| all objects (with suspect) | 27 | 10 | 10.4 [5.1, 32.9] | 17.7 [9.4, 27.4] | 40.6 [22.3, 52.9] | -7.4 [-30.9, -0.4] |
| shipped kind pieces | 3 | 2 (not assessed (fewer than 5 families)) | 45.8 [32.9, 50.3] | 44.5 [32.9, 50.3] | 53.0 [32.9, 54.8] | -45.8 [-50.3, 32.9] |
| shipped kind pieces (with suspect) | 12 | 5 | 33.9 [20.6, 45.8] | 32.5 [24.5, 42.4] | 49.6 [32.9, 54.8] | -33.0 [-45.8, -14.2] |
| shipped kind single | 12 | 4 (not assessed (fewer than 5 families)) | 4.2 [1.4, 7.9] | 4.8 [2.1, 7.6] | 10.1 [5.1, 10.4] | -0.9 [-7.9, 1.4] |
| shipped kind solid | 3 | 1 (not assessed (fewer than 5 families)) | 7.1 [7.1, 7.1] | 10.1 [10.1, 10.1] | 17.7 [17.7, 17.7] | -7.1 [-7.1, -7.1] |
##### G2: mass by the function at true volume and true name

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 13 | 6 | 11.4 [6.5, 32.6] | 21.1 [13.4, 31.3] | 47.2 [16.8, 76.8] | 1.2 [-32.6, 6.5] |
| all objects (with suspect) | 19 | 7 | 16.8 [6.7, 42.3] | 30.3 [19.8, 45.1] | 56.7 [36.2, 123.2] | -3.3 [-42.3, 6.5] |
| shipped kind pieces | 2 | 2 (not assessed (fewer than 5 families)) | 41.3 [32.6, 50.0] | 41.3 [32.6, 50.0] | 48.3 [32.6, 50.0] | -41.3 [-50.0, -32.6] |
| shipped kind pieces (with suspect) | 5 | 2 (not assessed (fewer than 5 families)) | 48.0 [42.1, 48.0] | 44.9 [42.1, 46.8] | 51.0 [50.0, 51.7] | -48.0 [-48.0, -42.1] |
| shipped kind pile | 1 | 1 (not assessed (fewer than 5 families)) | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | -16.8 [-16.8, -16.8] |
| shipped kind single | 1 | 1 (not assessed (fewer than 5 families)) | 5.7 [5.7, 5.7] | 5.7 [5.7, 5.7] | 5.7 [5.7, 5.7] | 5.7 [5.7, 5.7] |
| shipped kind single (with suspect) | 4 | 2 (not assessed (fewer than 5 families)) | 20.0 [18.8, 64.5] | 41.6 [18.8, 64.5] | 96.5 [34.3, 123.2] | 20.0 [15.5, 64.5] |
| shipped kind solid | 9 | 2 (not assessed (fewer than 5 families)) | 9.8 [6.6, 11.4] | 18.7 [11.8, 22.2] | 44.3 [14.2, 72.7] | 5.9 [-11.4, 6.6] |

##### G2: kcal per 100 g, shipped lookup E0

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 13 | 6 | 7.0 [0.0, 29.2] | 13.4 [5.1, 29.5] | 28.0 [3.8, 59.2] | 3.8 [0.0, 14.6] |
| all objects (with suspect) | 19 | 7 | 7.0 [0.0, 14.6] | 11.3 [4.8, 17.9] | 24.3 [10.7, 59.2] | 0.0 [-2.4, 10.7] |
| shipped kind pieces | 2 | 2 (not assessed (fewer than 5 families)) | 44.2 [29.2, 59.2] | 44.2 [29.2, 59.2] | 56.2 [29.2, 59.2] | -15.0 [-59.2, 29.2] |
| shipped kind pieces (with suspect) | 5 | 2 (not assessed (fewer than 5 families)) | 10.7 [10.7, 32.0] | 22.9 [16.9, 32.0] | 47.2 [29.2, 59.2] | 10.7 [-32.0, 10.7] |
| shipped kind pile | 1 | 1 (not assessed (fewer than 5 families)) | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| shipped kind single | 1 | 1 (not assessed (fewer than 5 families)) | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| shipped kind single (with suspect) | 4 | 2 (not assessed (fewer than 5 families)) | 0.0 [0.0, 7.4] | 3.7 [0.0, 7.4] | 10.4 [0.0, 14.8] | 0.0 [-7.4, 0.0] |
| shipped kind solid | 9 | 2 (not assessed (fewer than 5 families)) | 7.0 [3.8, 14.6] | 9.5 [3.8, 12.3] | 16.3 [3.8, 22.3] | 3.8 [3.8, 7.3] |

##### G2: kcal per 100 g, FNDDS-only lookup E1 (secondary)

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 13 | 6 | 7.0 [0.0, 29.2] | 15.0 [5.1, 29.5] | 28.0 [3.8, 59.2] | 3.8 [0.0, 21.5] |
| all objects (with suspect) | 19 | 7 | 7.0 [0.0, 21.5] | 12.4 [4.9, 18.7] | 24.3 [10.7, 59.2] | 0.0 [-2.4, 10.7] |
| shipped kind pieces | 2 | 2 (not assessed (fewer than 5 families)) | 44.2 [29.2, 59.2] | 44.2 [29.2, 59.2] | 56.2 [29.2, 59.2] | -15.0 [-59.2, 29.2] |
| shipped kind pieces (with suspect) | 5 | 2 (not assessed (fewer than 5 families)) | 10.7 [10.7, 32.0] | 22.9 [16.9, 32.0] | 47.2 [29.2, 59.2] | 10.7 [-32.0, 10.7] |
| shipped kind pile | 1 | 1 (not assessed (fewer than 5 families)) | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| shipped kind single | 1 | 1 (not assessed (fewer than 5 families)) | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| shipped kind single (with suspect) | 4 | 2 (not assessed (fewer than 5 families)) | 0.0 [0.0, 7.4] | 3.7 [0.0, 7.4] | 10.4 [0.0, 14.8] | 0.0 [-7.4, 0.0] |
| shipped kind solid | 9 | 2 (not assessed (fewer than 5 families)) | 7.0 [3.8, 21.5] | 11.8 [3.8, 15.8] | 21.8 [3.8, 23.0] | 3.8 [3.8, 10.8] |

##### G2: kcal at true volume, E0

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 13 | 6 | 16.8 [8.0, 35.4] | 28.2 [11.4, 42.2] | 69.2 [16.8, 102.5] | -6.4 [-35.4, 6.5] |
| all objects (with suspect) | 19 | 7 | 22.3 [9.4, 44.1] | 33.0 [20.4, 44.2] | 76.0 [38.6, 95.1] | -6.4 [-36.1, 6.5] |
| shipped kind pieces | 2 | 2 (not assessed (fewer than 5 families)) | 54.0 [35.4, 72.5] | 54.0 [35.4, 72.5] | 68.8 [35.4, 72.5] | -54.0 [-72.5, -35.4] |
| shipped kind pieces (with suspect) | 5 | 2 (not assessed (fewer than 5 families)) | 42.4 [36.1, 63.2] | 48.1 [38.0, 63.2] | 65.1 [42.4, 72.5] | -42.4 [-63.2, -36.1] |
| shipped kind pile | 1 | 1 (not assessed (fewer than 5 families)) | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | -16.8 [-16.8, -16.8] |
| shipped kind single | 1 | 1 (not assessed (fewer than 5 families)) | 5.7 [5.7, 5.7] | 5.7 [5.7, 5.7] | 5.7 [5.7, 5.7] | 5.7 [5.7, 5.7] |
| shipped kind single (with suspect) | 4 | 2 (not assessed (fewer than 5 families)) | 20.0 [18.8, 47.9] | 33.3 [18.8, 47.9] | 73.4 [34.3, 90.1] | 20.0 [15.5, 47.9] |
| shipped kind solid | 9 | 2 (not assessed (fewer than 5 families)) | 10.9 [8.0, 22.2] | 26.3 [8.4, 35.2] | 65.3 [10.9, 97.9] | -1.5 [-8.0, 14.4] |

##### G2: kcal at true volume, E1 (secondary)

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 13 | 6 | 16.8 [8.0, 35.4] | 30.4 [11.4, 44.1] | 71.1 [16.8, 114.8] | -6.4 [-35.4, 6.5] |
| all objects (with suspect) | 19 | 7 | 29.7 [9.4, 44.1] | 34.5 [20.4, 45.6] | 76.0 [39.3, 100.0] | -6.4 [-36.1, 6.5] |
| shipped kind pieces | 2 | 2 (not assessed (fewer than 5 families)) | 54.0 [35.4, 72.5] | 54.0 [35.4, 72.5] | 68.8 [35.4, 72.5] | -54.0 [-72.5, -35.4] |
| shipped kind pieces (with suspect) | 5 | 2 (not assessed (fewer than 5 families)) | 42.4 [36.1, 63.2] | 48.1 [38.0, 63.2] | 65.1 [42.4, 72.5] | -42.4 [-63.2, -36.1] |
| shipped kind pile | 1 | 1 (not assessed (fewer than 5 families)) | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | -16.8 [-16.8, -16.8] |
| shipped kind single | 1 | 1 (not assessed (fewer than 5 families)) | 5.7 [5.7, 5.7] | 5.7 [5.7, 5.7] | 5.7 [5.7, 5.7] | 5.7 [5.7, 5.7] |
| shipped kind single (with suspect) | 4 | 2 (not assessed (fewer than 5 families)) | 20.0 [18.8, 47.9] | 33.3 [18.8, 47.9] | 73.4 [34.3, 90.1] | 20.0 [15.5, 47.9] |
| shipped kind solid | 9 | 2 (not assessed (fewer than 5 families)) | 10.9 [8.0, 25.9] | 29.5 [8.4, 40.0] | 75.4 [10.9, 109.9] | -1.5 [-8.0, 18.1] |
##### G1+G2: mass by the function at true volume and true name

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 31 | 12 | 8.4 [5.5, 16.8] | 14.6 [8.6, 20.5] | 32.9 [16.1, 50.0] | -1.4 [-11.4, 2.1] |
| all objects (with suspect) | 46 | 16 | 10.4 [6.7, 32.7] | 21.0 [13.9, 29.3] | 45.1 [33.7, 51.7] | -5.3 [-19.1, 1.6] |
| shipped kind pieces | 5 | 4 (not assessed (fewer than 5 families)) | 32.6 [32.4, 50.0] | 33.4 [26.8, 45.6] | 43.2 [32.6, 50.0] | -32.4 [-50.0, 32.9] |
| shipped kind pieces (with suspect) | 17 | 7 | 33.5 [14.4, 42.3] | 30.6 [20.4, 40.1] | 48.8 [35.5, 51.7] | -33.5 [-42.3, -14.4] |
| shipped kind pile | 1 | 1 (not assessed (fewer than 5 families)) | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | -16.8 [-16.8, -16.8] |
| shipped kind single | 13 | 5 | 5.5 [1.4, 7.4] | 4.8 [2.5, 7.2] | 9.9 [5.7, 10.4] | -0.4 [-7.4, 1.7] |
| shipped kind single (with suspect) | 16 | 6 | 5.6 [1.7, 8.4] | 14.0 [4.1, 32.3] | 22.3 [8.5, 123.2] | -0.2 [-7.4, 5.7] |
| shipped kind solid | 12 | 2 (not assessed (fewer than 5 families)) | 10.1 [6.7, 11.4] | 17.2 [11.8, 19.0] | 35.1 [14.2, 48.4] | 1.6 [-11.4, 5.9] |

##### G1+G2: kcal per 100 g, shipped lookup E0

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 31 | 12 | 8.4 [0.0, 10.0] | 10.3 [5.1, 17.2] | 29.2 [10.0, 56.2] | 0.0 [-9.0, 5.2] |
| all objects (with suspect) | 46 | 16 | 8.4 [0.0, 10.7] | 9.9 [5.6, 14.1] | 21.2 [13.8, 33.0] | 0.0 [-5.0, 3.8] |
| shipped kind pieces | 5 | 4 (not assessed (fewer than 5 families)) | 33.0 [0.0, 59.2] | 30.9 [13.2, 48.7] | 48.7 [29.2, 59.2] | -33.0 [-59.2, 29.2] |
| shipped kind pieces (with suspect) | 17 | 7 | 10.7 [0.0, 29.2] | 16.1 [8.0, 24.5] | 33.0 [19.4, 59.2] | 0.0 [-19.4, 10.7] |
| shipped kind pile | 1 | 1 (not assessed (fewer than 5 families)) | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| shipped kind single | 13 | 5 | 0.0 [0.0, 10.0] | 4.2 [0.0, 8.5] | 10.0 [0.0, 10.0] | 0.0 [-10.0, 8.4] |
| shipped kind single (with suspect) | 16 | 6 | 0.0 [0.0, 10.0] | 4.4 [0.9, 8.0] | 10.0 [0.0, 14.8] | 0.0 [-10.0, 8.4] |
| shipped kind solid | 12 | 2 (not assessed (fewer than 5 families)) | 7.7 [3.8, 9.0] | 9.1 [3.8, 10.9] | 14.6 [3.8, 17.1] | 3.8 [3.8, 6.5] |

##### G1+G2: kcal per 100 g, FNDDS-only lookup E1 (secondary)

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 31 | 12 | 0.0 [0.0, 8.7] | 9.2 [2.5, 16.2] | 29.2 [3.8, 56.2] | 0.0 [0.0, 1.9] |
| all objects (with suspect) | 46 | 16 | 3.8 [0.0, 10.7] | 9.1 [4.2, 13.7] | 22.3 [13.9, 33.0] | 0.0 [0.0, 0.0] |
| shipped kind pieces | 5 | 4 (not assessed (fewer than 5 families)) | 33.0 [0.0, 59.2] | 30.9 [13.2, 48.7] | 48.7 [29.2, 59.2] | -33.0 [-59.2, 29.2] |
| shipped kind pieces (with suspect) | 17 | 7 | 10.7 [0.0, 29.2] | 16.1 [8.0, 24.5] | 33.0 [19.4, 59.2] | 0.0 [-19.4, 10.7] |
| shipped kind pile | 1 | 1 (not assessed (fewer than 5 families)) | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| shipped kind single | 13 | 5 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| shipped kind single (with suspect) | 16 | 6 | 0.0 [0.0, 0.0] | 0.9 [0.0, 3.2] | 0.0 [0.0, 14.8] | 0.0 [0.0, 0.0] |
| shipped kind solid | 12 | 2 (not assessed (fewer than 5 families)) | 7.7 [3.8, 9.0] | 10.8 [3.8, 13.2] | 21.5 [3.8, 22.0] | 3.8 [3.8, 6.5] |

##### G1+G2: kcal at true volume, E0

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 31 | 12 | 10.9 [5.7, 21.3] | 20.2 [10.9, 29.0] | 54.8 [19.4, 72.5] | -2.9 [-16.8, 1.4] |
| all objects (with suspect) | 46 | 16 | 17.1 [10.2, 35.0] | 24.8 [17.2, 32.4] | 54.4 [35.8, 72.5] | -7.5 [-26.8, -0.4] |
| shipped kind pieces | 5 | 4 (not assessed (fewer than 5 families)) | 45.8 [32.9, 72.5] | 48.3 [34.2, 63.2] | 65.4 [35.4, 72.5] | -45.8 [-72.5, 32.9] |
| shipped kind pieces (with suspect) | 17 | 7 | 35.4 [28.9, 49.9] | 37.1 [28.6, 47.6] | 54.3 [39.2, 72.5] | -35.4 [-49.9, -26.8] |
| shipped kind pile | 1 | 1 (not assessed (fewer than 5 families)) | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | -16.8 [-16.8, -16.8] |
| shipped kind single | 13 | 5 | 5.7 [1.4, 16.7] | 7.7 [3.0, 13.8] | 17.4 [5.7, 19.4] | 0.4 [-16.7, 5.7] |
| shipped kind single (with suspect) | 16 | 6 | 7.1 [1.7, 17.1] | 14.3 [5.7, 27.3] | 26.8 [11.9, 90.1] | 0.9 [-16.7, 8.5] |
| shipped kind solid | 12 | 2 (not assessed (fewer than 5 families)) | 9.4 [8.0, 20.4] | 22.2 [8.4, 26.8] | 52.7 [10.9, 70.0] | -4.6 [-8.0, -1.5] |

##### G1+G2: kcal at true volume, E1 (secondary)

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 31 | 12 | 8.0 [5.5, 21.3] | 19.9 [9.3, 29.4] | 54.8 [16.8, 72.5] | -2.9 [-9.4, 0.1] |
| all objects (with suspect) | 46 | 16 | 14.2 [7.4, 35.0] | 24.6 [16.1, 32.4] | 54.4 [35.8, 72.5] | -7.4 [-26.8, -1.4] |
| shipped kind pieces | 5 | 4 (not assessed (fewer than 5 families)) | 45.8 [32.9, 72.5] | 48.3 [34.2, 63.2] | 65.4 [35.4, 72.5] | -45.8 [-72.5, 32.9] |
| shipped kind pieces (with suspect) | 17 | 7 | 35.4 [28.9, 49.9] | 37.1 [28.6, 47.6] | 54.3 [39.2, 72.5] | -35.4 [-49.9, -26.8] |
| shipped kind pile | 1 | 1 (not assessed (fewer than 5 families)) | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | -16.8 [-16.8, -16.8] |
| shipped kind single | 13 | 5 | 5.5 [1.4, 7.4] | 4.8 [2.5, 7.2] | 9.9 [5.7, 10.4] | -0.4 [-7.4, 1.7] |
| shipped kind single (with suspect) | 16 | 6 | 5.6 [1.7, 8.4] | 11.9 [4.1, 25.3] | 22.3 [8.5, 90.1] | -0.2 [-7.4, 5.7] |
| shipped kind solid | 12 | 2 (not assessed (fewer than 5 families)) | 9.4 [8.0, 20.4] | 24.6 [8.4, 30.1] | 61.9 [10.9, 80.3] | -4.6 [-8.0, -1.5] |
##### G3: mass by the function at true volume and true name

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 12 | 3 (not assessed (fewer than 5 families)) | 16.6 [8.9, 25.5] | 18.0 [8.9, 23.8] | 35.7 [14.6, 37.5] | 15.7 [-8.9, 25.5] |
| all objects (with suspect) | 13 | 4 (not assessed (fewer than 5 families)) | 18.7 [12.5, 31.0] | 19.3 [9.8, 25.2] | 36.4 [18.7, 37.3] | 12.8 [-17.7, 25.5] |
| shipped kind pieces | 7 | 1 (not assessed (fewer than 5 families)) | 25.5 [25.5, 25.5] | 23.8 [23.8, 23.8] | 37.0 [37.0, 37.0] | 25.5 [25.5, 25.5] |
| shipped kind pieces (with suspect) | 8 | 2 (not assessed (fewer than 5 families)) | 26.2 [25.5, 35.1] | 25.2 [23.8, 35.1] | 36.9 [35.1, 37.3] | 25.2 [-35.1, 25.5] |
| shipped kind single | 5 | 2 (not assessed (fewer than 5 families)) | 12.5 [8.9, 12.5] | 9.8 [8.9, 10.5] | 17.0 [14.6, 18.7] | -0.3 [-8.9, 12.5] |

##### G3: kcal per 100 g, shipped lookup E0

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 12 | 3 (not assessed (fewer than 5 families)) | 0.0 [0.0, 10.0] | 1.8 [0.0, 10.0] | 9.1 [0.0, 10.0] | 0.0 [-10.0, 0.0] |
| all objects (with suspect) | 13 | 4 (not assessed (fewer than 5 families)) | 0.0 [0.0, 10.0] | 1.7 [0.0, 6.7] | 8.3 [0.0, 10.0] | 0.0 [-10.0, 0.0] |
| shipped kind pieces | 7 | 1 (not assessed (fewer than 5 families)) | 0.0 [0.0, 0.0] | 0.2 [0.2, 0.2] | 0.6 [0.6, 0.6] | 0.0 [0.0, 0.0] |
| shipped kind pieces (with suspect) | 8 | 2 (not assessed (fewer than 5 families)) | 0.0 [0.0, 0.0] | 0.2 [0.0, 0.2] | 0.4 [0.0, 1.0] | 0.0 [0.0, 0.0] |
| shipped kind single | 5 | 2 (not assessed (fewer than 5 families)) | 0.0 [0.0, 10.0] | 4.0 [0.0, 10.0] | 10.0 [0.0, 10.0] | 0.0 [-10.0, 0.0] |

##### G3: kcal per 100 g, FNDDS-only lookup E1 (secondary)

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 12 | 3 (not assessed (fewer than 5 families)) | 0.0 [0.0, 0.0] | 0.1 [0.0, 0.2] | 0.0 [0.0, 1.5] | 0.0 [0.0, 0.0] |
| all objects (with suspect) | 13 | 4 (not assessed (fewer than 5 families)) | 0.0 [0.0, 0.0] | 0.1 [0.0, 0.2] | 0.0 [0.0, 1.2] | 0.0 [0.0, 0.0] |
| shipped kind pieces | 7 | 1 (not assessed (fewer than 5 families)) | 0.0 [0.0, 0.0] | 0.2 [0.2, 0.2] | 0.6 [0.6, 0.6] | 0.0 [0.0, 0.0] |
| shipped kind pieces (with suspect) | 8 | 2 (not assessed (fewer than 5 families)) | 0.0 [0.0, 0.0] | 0.2 [0.0, 0.2] | 0.4 [0.0, 1.0] | 0.0 [0.0, 0.0] |
| shipped kind single | 5 | 2 (not assessed (fewer than 5 families)) | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |

##### G3: kcal at true volume, E0

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 12 | 3 (not assessed (fewer than 5 families)) | 20.9 [12.5, 25.0] | 19.3 [10.5, 23.5] | 35.6 [18.7, 37.5] | 15.7 [-18.0, 25.0] |
| all objects (with suspect) | 13 | 4 (not assessed (fewer than 5 families)) | 23.2 [12.5, 30.3] | 20.5 [12.9, 27.0] | 36.4 [20.3, 37.3] | 12.8 [-23.2, 25.0] |
| shipped kind pieces | 7 | 1 (not assessed (fewer than 5 families)) | 25.0 [25.0, 25.0] | 23.5 [23.5, 23.5] | 37.0 [37.0, 37.0] | 25.0 [25.0, 25.0] |
| shipped kind pieces (with suspect) | 8 | 2 (not assessed (fewer than 5 families)) | 25.3 [25.0, 35.1] | 24.9 [23.5, 35.1] | 36.9 [35.1, 37.3] | 25.0 [-35.1, 25.0] |
| shipped kind single | 5 | 2 (not assessed (fewer than 5 families)) | 12.8 [12.5, 18.0] | 13.5 [10.5, 18.0] | 21.4 [18.7, 23.2] | -0.3 [-18.0, 12.5] |

##### G3: kcal at true volume, E1 (secondary)

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 12 | 3 (not assessed (fewer than 5 families)) | 16.6 [8.9, 25.0] | 17.8 [8.9, 23.5] | 35.6 [14.6, 37.5] | 15.7 [-8.9, 25.0] |
| all objects (with suspect) | 13 | 4 (not assessed (fewer than 5 families)) | 18.7 [12.5, 30.3] | 19.1 [9.8, 24.9] | 36.4 [18.7, 37.3] | 12.8 [-17.7, 25.0] |
| shipped kind pieces | 7 | 1 (not assessed (fewer than 5 families)) | 25.0 [25.0, 25.0] | 23.5 [23.5, 23.5] | 37.0 [37.0, 37.0] | 25.0 [25.0, 25.0] |
| shipped kind pieces (with suspect) | 8 | 2 (not assessed (fewer than 5 families)) | 25.3 [25.0, 35.1] | 24.9 [23.5, 35.1] | 36.9 [35.1, 37.3] | 25.0 [-35.1, 25.0] |
| shipped kind single | 5 | 2 (not assessed (fewer than 5 families)) | 12.5 [8.9, 12.5] | 9.8 [8.9, 10.5] | 17.0 [14.6, 18.7] | -0.3 [-8.9, 12.5] |
##### Per category (primary objects; bias = geometric-mean ratio predicted / true minus 1, percent)

| group | category | n | n suspect | kinds | true density (gmean) | S density (gmean) | mass bias % | median mass APE | kcal/100 g bias E0 % | kcal/100 g bias E1 % |
|---|---|---|---|---|---|---|---|---|---|---|
| G1 | Avocado | 3 | 0 | single | 0.991 | 1.000 | 0.9 | 1.4 | 0.0 | 0.0 |
| G1 | Bagel | 1 | 0 | pieces | 0.339 | 0.450 | 32.9 | 32.9 | 0.0 | 0.0 |
| G1 | Baked_Potato | 3 | 0 | single | 1.061 | 1.080 | 1.8 | 2.9 | 0.0 | 0.0 |
| G1 | Bell Pepper | 0 | 3 | pieces |  |  |  |  |  |  |
| G1 | Cabbage | 0 | 3 | pieces |  |  |  |  |  |  |
| G1 | Cauliflower | 0 | 3 | pieces |  |  |  |  |  |  |
| G1 | Chicken_wings | 3 | 0 | solid | 0.840 | 0.739 | -11.9 | 10.5 | 1.7 | 1.7 |
| G1 | Egg | 3 | 0 | single | 1.038 | 1.030 | -0.8 | 5.5 | 8.4 | 0.0 |
| G1 | Shrimp | 2 | 0 | pieces | 0.732 | 0.541 | -26.1 | 25.8 | -33.0 | -33.0 |
| G1 | Tomato | 3 | 0 | single | 1.096 | 1.000 | -8.7 | 8.4 | -10.0 | 0.0 |
| G2 | Asparagus | 1 | 1 | pieces | 0.783 | 0.528 | -32.6 | 32.6 | -59.2 | -59.2 |
| G2 | Chicken_breast | 3 | 0 | solid | 0.667 | 0.913 | 37.0 | 36.2 | 14.6 | 21.5 |
| G2 | Chicken_thighs | 3 | 0 | solid | 0.874 | 0.913 | 4.5 | 5.9 | -10.6 | -10.6 |
| G2 | Cucumber | 0 | 2 | single |  |  |  |  |  |  |
| G2 | Edamame | 1 | 0 | pile | 0.812 | 0.676 | -16.8 | 16.8 | 0.0 | 0.0 |
| G2 | Green_Bean | 1 | 2 | pieces | 1.056 | 0.528 | -50.0 | 50.0 | 29.2 | 29.2 |
| G2 | Peach | 1 | 1 | single | 0.946 | 1.000 | 5.7 | 5.7 | 0.0 | 0.0 |
| G2 | Pork_Chop | 3 | 0 | solid | 1.046 | 0.922 | -11.8 | 11.4 | 3.8 | 3.8 |
| G3 | Bagel | 7 | 0 | pieces | 0.365 | 0.450 | 23.2 | 25.5 | -0.2 | -0.2 |
| G3 | Baked_Potato | 3 | 0 | single | 0.982 | 1.080 | 10.0 | 12.5 | 0.0 | 0.0 |
| G3 | Cauliflower | 0 | 1 | pieces |  |  |  |  |  |  |
| G3 | Tomato | 2 | 0 | single | 1.100 | 1.000 | -9.1 | 8.9 | -10.0 | 0.0 |

#### H2 Seen-food confirmation (descriptive only)

Rows built from the G3 objects only (non-suspect) with the frozen t2 and s2, applied to the G1 objects of the same categories at true volume.  descriptive only: four categories cannot carry a family interval (no interval, no word).  Frozen t2 0.0216, s2 0.0152.

| key | n (rows) | d_row | d_S | m | w | d_shrunk |
|---|---|---|---|---|---|---|
| Bagel | 7 | 0.3653 | 0.4500 | -0.2085 | 0.9088 | 0.3723 |
| Baked_Potato | 3 | 0.9818 | 1.0800 | -0.0953 | 0.8102 | 0.9997 |
| Tomato | 2 | 1.0997 | 1.0000 | 0.0950 | 0.7400 | 1.0728 |

| line | n objects | median APE dsh | median APE d | median APE s | n improve dsh / equal / worse | n improve d / equal / worse | median of diffs dsh-s | median of diffs d-s |
|---|---|---|---|---|---|---|---|---|
| primary | 7 | 3.9 | 1.8 | 8.4 | 5 / 0 / 2 | 5 / 0 / 2 | -6.7 | -7.6 |
| with_suspect | 7 | 3.9 | 1.8 | 8.4 | 5 / 0 / 2 | 5 / 0 / 2 | -6.7 | -7.6 |

Per object (generated from `h2_objects.csv`; mass in g, APE in percent; S = the shipped rule, dsh = the shrunk row, d = the unshrunk row):

| object | category | volume mL | true mass g | mass S g | mass dsh g | mass d g | APE S | APE dsh | APE d | dsh better than S |
|---|---|---|---|---|---|---|---|---|---|---|
| metafood3d_Bagel_bagel_5 | Bagel | 218.5 | 74.0 | 98.3 | 81.4 | 79.8 | 32.9 | 9.9 | 7.9 | yes |
| metafood3d_Baked_Potato_potato_1 | Baked_Potato | 234.8 | 230.0 | 253.6 | 234.7 | 230.5 | 10.2 | 2.1 | 0.2 | yes |
| metafood3d_Baked_Potato_potato_4 | Baked_Potato | 178.1 | 195.0 | 192.3 | 178.0 | 174.8 | 1.4 | 8.7 | 10.3 | no |
| metafood3d_Baked_Potato_potato_6 | Baked_Potato | 183.5 | 204.0 | 198.1 | 183.4 | 180.1 | 2.9 | 10.1 | 11.7 | no |
| metafood3d_Tomato_new_tomato_1 | Tomato | 88.0 | 95.0 | 88.0 | 94.4 | 96.7 | 7.4 | 0.7 | 1.8 | yes |
| metafood3d_Tomato_new_tomato_2 | Tomato | 92.3 | 103.0 | 92.3 | 99.0 | 101.5 | 10.4 | 3.9 | 1.5 | yes |
| metafood3d_Tomato_new_tomato_3 | Tomato | 74.2 | 81.0 | 74.2 | 79.6 | 81.6 | 8.4 | 1.7 | 0.8 | yes |

#### H3 Pipeline volumes (rung B, capture T0; primary line shown, the line with suspect objects is in `h3_cells.csv`)

Arms: C1 the owner's primary arm (the blend), C2 plane closing, R0 the shipped gate's volume (the function on it is the shipped rule on the shipped gate's volume), R1 forced carve. "C1 volume" is the volume error of the arm; "C1 mass", "C1 kcal_e0" and "C1 kcal_e1" are the mass and the kcal (lookups E0 and E1) of the function fed with that volume. Groups: G1 the objects of the TEST scenes, G2 the held-out objects of the DEV scenes, OL the open-licence lychee (volume only).

##### G1, masks gt, sensor ip

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| C1 volume | 18 | 7 | 5.5 [4.3, 10.3] | 10.3 [5.2, 16.8] | 22.3 [7.5, 43.7] | -0.6 [-5.3, 10.3] |
| C1 mass | 18 | 7 | 7.8 [4.3, 15.6] | 10.8 [6.2, 16.0] | 24.5 [12.1, 30.0] | -2.9 [-14.1, 3.6] |
| C1 kcal_e0 | 18 | 7 | 14.6 [4.1, 24.0] | 15.5 [8.7, 24.7] | 31.5 [18.7, 40.2] | 1.2 [-24.0, 6.3] |
| C1 kcal_e1 | 18 | 7 | 13.2 [4.3, 22.5] | 13.7 [7.7, 22.8] | 31.5 [15.6, 40.2] | -3.6 [-15.6, 3.6] |
| C2 volume | 18 | 7 | 8.4 [7.3, 9.9] | 10.8 [6.9, 15.9] | 19.3 [10.3, 40.9] | -3.9 [-8.6, 9.4] |
| C2 mass | 18 | 7 | 9.8 [5.7, 17.8] | 11.5 [7.7, 16.0] | 21.3 [13.9, 26.7] | -5.3 [-16.5, 0.0] |
| C2 kcal_e0 | 18 | 7 | 14.1 [4.3, 26.0] | 15.1 [7.7, 24.9] | 29.3 [15.9, 40.7] | -2.5 [-26.0, 2.7] |
| C2 kcal_e1 | 18 | 7 | 14.1 [6.6, 18.1] | 14.4 [8.8, 23.2] | 28.7 [15.9, 40.7] | -6.6 [-17.8, 0.0] |
| R0 volume | 18 | 7 | 11.9 [3.5, 18.2] | 15.1 [7.7, 23.2] | 34.8 [13.8, 52.3] | 11.9 [3.5, 18.2] |
| R0 mass | 18 | 7 | 9.5 [7.3, 16.2] | 14.5 [9.3, 21.0] | 37.2 [12.1, 44.8] | 7.7 [-6.4, 16.2] |
| R0 kcal_e0 | 18 | 7 | 16.4 [14.0, 31.1] | 20.3 [15.8, 26.9] | 37.5 [21.0, 44.8] | 12.0 [-16.6, 18.6] |
| R0 kcal_e1 | 18 | 7 | 10.8 [7.3, 31.1] | 17.3 [11.2, 25.3] | 37.5 [15.7, 44.8] | 7.7 [-7.3, 16.2] |
| R1 volume | 18 | 7 | 11.9 [3.5, 18.2] | 15.1 [7.7, 23.2] | 34.8 [13.8, 52.3] | 11.9 [3.5, 18.2] |
| R1 mass | 18 | 7 | 9.5 [7.3, 16.2] | 14.5 [9.3, 21.0] | 37.2 [12.1, 44.8] | 7.7 [-6.4, 16.2] |
| R1 kcal_e0 | 18 | 7 | 16.4 [14.0, 31.1] | 20.3 [15.8, 26.9] | 37.5 [21.0, 44.8] | 12.0 [-16.6, 18.6] |
| R1 kcal_e1 | 18 | 7 | 10.8 [7.3, 31.1] | 17.3 [11.2, 25.3] | 37.5 [15.7, 44.8] | 7.7 [-7.3, 16.2] |

##### G1, masks gt, sensor v3b

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| C1 volume | 18 | 7 | 6.8 [6.4, 10.0] | 8.8 [6.5, 11.7] | 16.3 [10.0, 24.4] | -2.0 [-7.2, 4.7] |
| C1 mass | 18 | 7 | 10.5 [6.3, 16.8] | 11.9 [7.1, 17.3] | 22.7 [12.3, 30.3] | -4.4 [-16.8, 6.4] |
| C1 kcal_e0 | 18 | 7 | 10.5 [6.5, 29.2] | 16.6 [8.2, 27.4] | 36.6 [15.0, 44.0] | 0.5 [-29.2, 6.6] |
| C1 kcal_e1 | 18 | 7 | 10.5 [6.3, 23.0] | 15.0 [7.7, 25.3] | 31.4 [15.0, 44.0] | -2.7 [-23.0, 6.4] |
| C2 volume | 18 | 7 | 7.6 [5.1, 12.7] | 9.3 [5.9, 13.4] | 19.0 [8.7, 25.0] | -4.1 [-10.2, 3.7] |
| C2 mass | 18 | 7 | 9.0 [5.5, 19.5] | 12.1 [7.0, 18.3] | 25.1 [12.0, 29.6] | -5.6 [-19.5, 2.2] |
| C2 kcal_e0 | 18 | 7 | 7.8 [4.7, 31.1] | 16.0 [6.8, 27.2] | 38.4 [12.7, 43.4] | -2.6 [-31.1, 3.7] |
| C2 kcal_e1 | 18 | 7 | 9.0 [5.5, 23.6] | 15.3 [7.6, 25.5] | 33.5 [12.7, 43.4] | -5.6 [-23.6, 2.4] |
| R0 volume | 18 | 7 | 7.4 [2.9, 13.4] | 9.8 [7.0, 12.7] | 21.3 [12.6, 25.9] | 1.8 [-4.0, 13.4] |
| R0 mass | 18 | 7 | 14.7 [6.2, 19.3] | 14.3 [10.5, 18.5] | 24.9 [19.9, 33.8] | 1.7 [-14.7, 16.3] |
| R0 kcal_e0 | 18 | 7 | 19.6 [12.2, 29.5] | 20.4 [15.2, 29.3] | 34.9 [23.0, 48.0] | 6.6 [-23.2, 17.8] |
| R0 kcal_e1 | 18 | 7 | 14.7 [11.9, 29.5] | 17.5 [11.1, 27.4] | 34.9 [20.0, 48.0] | 3.0 [-14.7, 16.3] |
| R1 volume | 18 | 7 | 7.4 [2.9, 13.4] | 9.8 [7.0, 12.7] | 21.3 [12.6, 25.9] | 1.8 [-4.0, 13.4] |
| R1 mass | 18 | 7 | 14.7 [6.2, 19.3] | 14.3 [10.5, 18.5] | 24.9 [19.9, 33.8] | 1.7 [-14.7, 16.3] |
| R1 kcal_e0 | 18 | 7 | 19.6 [12.2, 29.5] | 20.4 [15.2, 29.3] | 34.9 [23.0, 48.0] | 6.6 [-23.2, 17.8] |
| R1 kcal_e1 | 18 | 7 | 14.7 [11.9, 29.5] | 17.5 [11.1, 27.4] | 34.9 [20.0, 48.0] | 3.0 [-14.7, 16.3] |

##### G1, masks sam, sensor ip

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| C1 volume | 18 | 7 | 6.7 [4.9, 10.3] | 10.3 [5.6, 16.5] | 21.6 [7.8, 42.8] | -1.1 [-6.5, 10.3] |
| C1 mass | 18 | 7 | 8.0 [3.1, 15.8] | 10.5 [6.0, 15.5] | 22.4 [12.3, 28.7] | -2.6 [-14.5, 2.3] |
| C1 kcal_e0 | 18 | 7 | 14.7 [3.1, 24.6] | 15.1 [8.1, 24.4] | 29.4 [17.9, 40.2] | 0.7 [-24.3, 5.5] |
| C1 kcal_e1 | 18 | 7 | 13.8 [3.6, 20.6] | 13.4 [7.3, 22.5] | 29.4 [16.3, 40.2] | -3.2 [-15.8, 2.3] |
| C2 volume | 18 | 7 | 9.6 [8.4, 10.4] | 11.1 [7.5, 15.9] | 18.6 [10.6, 40.4] | -4.3 [-9.7, 9.6] |
| C2 mass | 18 | 7 | 9.8 [5.0, 18.1] | 11.4 [7.6, 15.9] | 20.7 [14.1, 25.9] | -5.1 [-17.0, -1.3] |
| C2 kcal_e0 | 18 | 7 | 14.1 [3.6, 26.3] | 14.8 [7.2, 24.6] | 29.9 [15.3, 40.6] | -2.9 [-26.3, 1.7] |
| C2 kcal_e1 | 18 | 7 | 14.1 [6.6, 19.0] | 14.3 [8.7, 22.7] | 26.1 [15.3, 40.6] | -6.6 [-18.1, -1.3] |
| R0 volume | 18 | 7 | 10.4 [3.5, 16.5] | 14.6 [7.2, 22.6] | 33.7 [12.8, 50.6] | 10.4 [3.5, 16.5] |
| R0 mass | 18 | 7 | 9.2 [7.3, 15.4] | 14.2 [9.1, 20.8] | 36.1 [11.3, 43.8] | 8.0 [-6.4, 15.4] |
| R0 kcal_e0 | 18 | 7 | 16.2 [12.2, 31.9] | 20.1 [15.1, 27.1] | 36.5 [20.3, 43.8] | 10.8 [-16.6, 18.1] |
| R0 kcal_e1 | 18 | 7 | 10.2 [7.3, 31.9] | 17.1 [11.0, 25.1] | 36.5 [14.2, 43.8] | 8.0 [-7.3, 15.4] |
| R1 volume | 18 | 7 | 10.4 [3.5, 16.5] | 14.6 [7.2, 22.6] | 33.7 [12.8, 50.6] | 10.4 [3.5, 16.5] |
| R1 mass | 18 | 7 | 9.2 [7.3, 15.4] | 14.2 [9.1, 20.8] | 36.1 [11.3, 43.8] | 8.0 [-6.4, 15.4] |
| R1 kcal_e0 | 18 | 7 | 16.2 [12.2, 31.9] | 20.1 [15.1, 27.1] | 36.5 [20.3, 43.8] | 10.8 [-16.6, 18.1] |
| R1 kcal_e1 | 18 | 7 | 10.2 [7.3, 31.9] | 17.1 [11.0, 25.1] | 36.5 [14.2, 43.8] | 8.0 [-7.3, 15.4] |

##### G1, masks sam, sensor v3b

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| C1 volume | 18 | 7 | 7.0 [5.3, 8.5] | 9.0 [6.8, 11.7] | 16.7 [12.0, 25.5] | -2.0 [-7.1, 4.5] |
| C1 mass | 18 | 7 | 10.6 [7.0, 16.0] | 11.6 [6.8, 17.0] | 21.0 [13.2, 31.0] | -4.9 [-16.0, 7.0] |
| C1 kcal_e0 | 18 | 7 | 10.9 [7.0, 24.5] | 16.3 [7.9, 27.0] | 39.7 [15.3, 44.5] | 0.4 [-24.5, 7.1] |
| C1 kcal_e1 | 18 | 7 | 10.9 [7.0, 22.9] | 14.7 [7.3, 25.0] | 34.8 [15.3, 44.5] | -2.9 [-22.9, 7.0] |
| C2 volume | 18 | 7 | 7.6 [4.7, 9.7] | 9.2 [5.9, 13.1] | 18.9 [9.6, 28.3] | -3.8 [-9.3, 3.4] |
| C2 mass | 18 | 7 | 10.0 [4.8, 17.3] | 11.8 [6.7, 17.5] | 21.6 [10.9, 33.7] | -6.1 [-17.3, 2.9] |
| C2 kcal_e0 | 18 | 7 | 8.3 [4.4, 26.5] | 15.6 [6.5, 26.6] | 40.9 [11.2, 44.1] | -2.8 [-26.5, 4.0] |
| C2 kcal_e1 | 18 | 7 | 10.0 [4.7, 23.6] | 14.8 [7.2, 24.8] | 36.2 [11.2, 44.1] | -5.2 [-23.6, 2.9] |
| R0 volume | 18 | 7 | 7.9 [3.8, 12.2] | 10.0 [7.6, 12.7] | 21.5 [16.1, 25.3] | 1.9 [-4.3, 12.2] |
| R0 mass | 18 | 7 | 13.3 [6.2, 20.4] | 14.6 [10.9, 18.6] | 24.4 [21.7, 33.2] | 1.5 [-12.5, 14.1] |
| R0 kcal_e0 | 18 | 7 | 20.7 [12.5, 28.6] | 20.6 [15.2, 29.6] | 34.7 [22.0, 48.2] | 6.4 [-21.2, 17.2] |
| R0 kcal_e1 | 18 | 7 | 13.3 [12.1, 28.6] | 17.7 [11.4, 27.7] | 33.8 [21.7, 48.2] | 3.0 [-17.4, 14.1] |
| R1 volume | 18 | 7 | 7.9 [3.8, 12.2] | 10.0 [7.6, 12.7] | 21.5 [16.1, 25.3] | 1.9 [-4.3, 12.2] |
| R1 mass | 18 | 7 | 13.3 [6.2, 20.4] | 14.6 [10.9, 18.6] | 24.4 [21.7, 33.2] | 1.5 [-12.5, 14.1] |
| R1 kcal_e0 | 18 | 7 | 20.7 [12.5, 28.6] | 20.6 [15.2, 29.6] | 34.7 [22.0, 48.2] | 6.4 [-21.2, 17.2] |
| R1 kcal_e1 | 18 | 7 | 13.3 [12.1, 28.6] | 17.7 [11.4, 27.7] | 33.8 [21.7, 48.2] | 3.0 [-17.4, 14.1] |
##### G2, masks gt, sensor ip

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| C1 volume | 13 | 6 | 12.5 [4.8, 22.0] | 15.9 [7.3, 22.6] | 33.5 [12.5, 35.1] | 10.6 [0.9, 19.5] |
| C1 mass | 13 | 6 | 18.5 [4.1, 39.7] | 31.5 [7.7, 46.8] | 63.4 [15.1, 136.7] | 6.7 [-26.7, 27.5] |
| C1 kcal_e0 | 13 | 6 | 17.8 [3.5, 58.1] | 38.1 [10.1, 55.9] | 69.7 [11.9, 171.2] | 3.5 [-58.1, 29.9] |
| C1 kcal_e1 | 13 | 6 | 17.8 [3.5, 58.1] | 40.8 [10.1, 60.4] | 76.8 [11.9, 187.6] | 3.5 [-58.1, 29.9] |
| C2 volume | 13 | 6 | 8.9 [4.4, 22.0] | 14.3 [6.9, 21.7] | 29.1 [8.9, 36.5] | 8.3 [-2.7, 15.2] |
| C2 mass | 13 | 6 | 18.0 [2.8, 36.8] | 29.9 [8.0, 43.4] | 63.0 [18.0, 128.2] | 2.8 [-27.0, 22.9] |
| C2 kcal_e0 | 13 | 6 | 15.0 [2.5, 59.0] | 36.2 [10.2, 53.4] | 68.7 [14.9, 161.5] | 1.5 [-59.0, 27.2] |
| C2 kcal_e1 | 13 | 6 | 15.0 [2.5, 59.0] | 38.9 [10.2, 56.9] | 72.1 [14.9, 177.3] | 1.5 [-59.0, 27.2] |
| R0 volume | 13 | 6 | 22.0 [11.6, 31.0] | 24.0 [14.6, 29.7] | 39.0 [22.6, 49.3] | 19.1 [10.2, 27.6] |
| R0 mass | 13 | 6 | 26.7 [5.8, 48.6] | 38.7 [8.4, 57.7] | 64.9 [19.3, 164.0] | 19.3 [-25.7, 42.5] |
| R0 kcal_e0 | 13 | 6 | 26.7 [5.7, 63.3] | 45.0 [11.9, 65.6] | 82.6 [19.3, 202.5] | 14.1 [-55.5, 38.2] |
| R0 kcal_e1 | 13 | 6 | 26.7 [5.7, 69.7] | 48.1 [11.9, 70.6] | 92.3 [19.3, 220.8] | 14.1 [-55.5, 38.2] |
| R1 volume | 13 | 6 | 22.0 [11.6, 31.0] | 24.0 [14.6, 29.7] | 39.0 [22.6, 49.3] | 19.1 [10.2, 27.6] |
| R1 mass | 13 | 6 | 26.7 [5.8, 48.6] | 38.7 [8.4, 57.7] | 64.9 [19.3, 164.0] | 19.3 [-25.7, 42.5] |
| R1 kcal_e0 | 13 | 6 | 26.7 [5.7, 63.3] | 45.0 [11.9, 65.6] | 82.6 [19.3, 202.5] | 14.1 [-55.5, 38.2] |
| R1 kcal_e1 | 13 | 6 | 26.7 [5.7, 69.7] | 48.1 [11.9, 70.6] | 92.3 [19.3, 220.8] | 14.1 [-55.5, 38.2] |

##### G2, masks gt, sensor v3b

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| C1 volume | 13 | 6 | 7.2 [3.4, 16.3] | 13.8 [4.8, 21.5] | 36.6 [7.1, 38.0] | 5.0 [-16.3, 10.7] |
| C1 mass | 13 | 6 | 18.1 [11.4, 48.4] | 34.8 [16.2, 46.8] | 51.6 [43.5, 133.2] | 11.1 [-48.4, 18.1] |
| C1 kcal_e0 | 13 | 6 | 35.3 [8.7, 48.4] | 39.9 [14.4, 56.1] | 74.2 [38.4, 167.2] | 0.3 [-48.4, 35.3] |
| C1 kcal_e1 | 13 | 6 | 35.7 [8.7, 48.4] | 42.6 [14.4, 60.0] | 76.2 [38.4, 183.4] | 0.3 [-48.4, 35.7] |
| C2 volume | 13 | 6 | 5.9 [1.8, 12.1] | 10.6 [3.0, 15.9] | 27.1 [5.3, 33.9] | 2.6 [-8.0, 8.9] |
| C2 mass | 13 | 6 | 16.3 [13.1, 39.7] | 32.2 [15.9, 42.5] | 49.2 [36.9, 124.7] | 7.4 [-39.3, 16.3] |
| C2 kcal_e0 | 13 | 6 | 31.9 [9.8, 39.3] | 37.7 [14.0, 52.6] | 71.8 [36.6, 157.5] | -1.4 [-39.3, 31.9] |
| C2 kcal_e1 | 13 | 6 | 31.9 [9.8, 41.3] | 40.2 [14.0, 56.8] | 73.7 [36.6, 173.1] | -1.4 [-39.3, 31.9] |
| R0 volume | 13 | 6 | 16.1 [11.6, 36.9] | 24.1 [13.7, 37.6] | 49.2 [16.3, 61.8] | 11.3 [-36.9, 16.3] |
| R0 mass | 13 | 6 | 23.9 [5.2, 57.5] | 42.5 [16.1, 58.4] | 66.3 [54.0, 160.5] | 18.4 [-57.5, 23.9] |
| R0 kcal_e0 | 13 | 6 | 41.9 [3.9, 68.2] | 46.9 [15.4, 66.3] | 80.7 [43.1, 198.5] | 5.5 [-68.2, 41.9] |
| R0 kcal_e1 | 13 | 6 | 43.1 [3.9, 68.2] | 49.8 [15.4, 70.0] | 83.3 [43.1, 216.6] | 5.5 [-68.2, 47.5] |
| R1 volume | 13 | 6 | 16.1 [11.6, 36.9] | 24.1 [13.7, 37.6] | 49.2 [16.3, 61.8] | 11.3 [-36.9, 16.3] |
| R1 mass | 13 | 6 | 23.9 [5.2, 57.5] | 42.5 [16.1, 58.4] | 66.3 [54.0, 160.5] | 18.4 [-57.5, 23.9] |
| R1 kcal_e0 | 13 | 6 | 41.9 [3.9, 68.2] | 46.9 [15.4, 66.3] | 80.7 [43.1, 198.5] | 5.5 [-68.2, 41.9] |
| R1 kcal_e1 | 13 | 6 | 43.1 [3.9, 68.2] | 49.8 [15.4, 70.0] | 83.3 [43.1, 216.6] | 5.5 [-68.2, 47.5] |

##### G2, masks sam, sensor ip

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| C1 volume | 13 | 6 | 11.9 [3.6, 20.8] | 15.0 [6.5, 22.0] | 32.1 [11.9, 35.9] | 10.4 [0.4, 16.8] |
| C1 mass | 13 | 6 | 17.5 [3.3, 38.2] | 30.7 [7.3, 45.6] | 63.6 [12.3, 134.3] | 6.1 [-28.9, 24.7] |
| C1 kcal_e0 | 13 | 6 | 17.5 [3.0, 58.6] | 37.3 [9.3, 55.2] | 70.2 [9.0, 168.5] | 3.0 [-58.6, 28.5] |
| C1 kcal_e1 | 13 | 6 | 17.5 [3.0, 58.6] | 40.0 [9.3, 59.3] | 76.1 [9.0, 184.8] | 3.0 [-58.6, 28.5] |
| C2 volume | 13 | 6 | 8.3 [3.4, 20.9] | 13.2 [5.8, 21.1] | 27.7 [8.3, 37.9] | 7.8 [-3.4, 12.8] |
| C2 mass | 13 | 6 | 15.6 [2.2, 35.2] | 29.1 [7.7, 42.6] | 63.4 [15.6, 125.7] | 2.2 [-28.9, 20.4] |
| C2 kcal_e0 | 13 | 6 | 14.8 [2.2, 59.9] | 35.5 [9.6, 53.2] | 69.1 [12.4, 158.6] | 0.7 [-59.9, 25.8] |
| C2 kcal_e1 | 13 | 6 | 14.8 [2.2, 59.9] | 38.1 [9.6, 56.3] | 71.3 [12.4, 174.3] | 0.7 [-59.9, 25.8] |
| R0 volume | 13 | 6 | 20.2 [12.4, 29.6] | 23.0 [13.1, 28.4] | 37.4 [21.3, 48.3] | 18.8 [5.4, 26.2] |
| R0 mass | 13 | 6 | 27.8 [1.7, 47.6] | 37.7 [7.6, 56.6] | 64.2 [18.8, 162.1] | 18.8 [-28.9, 38.5] |
| R0 kcal_e0 | 13 | 6 | 26.2 [5.5, 58.7] | 44.3 [11.5, 64.7] | 82.4 [18.8, 200.4] | 13.8 [-54.5, 37.3] |
| R0 kcal_e1 | 13 | 6 | 26.2 [5.5, 68.3] | 47.3 [11.5, 69.7] | 91.4 [18.8, 218.6] | 13.8 [-54.5, 37.3] |
| R1 volume | 13 | 6 | 20.2 [12.4, 29.6] | 23.0 [13.1, 28.4] | 37.4 [21.3, 48.3] | 18.8 [5.4, 26.2] |
| R1 mass | 13 | 6 | 27.8 [1.7, 47.6] | 37.7 [7.6, 56.6] | 64.2 [18.8, 162.1] | 18.8 [-28.9, 38.5] |
| R1 kcal_e0 | 13 | 6 | 26.2 [5.5, 58.7] | 44.3 [11.5, 64.7] | 82.4 [18.8, 200.4] | 13.8 [-54.5, 37.3] |
| R1 kcal_e1 | 13 | 6 | 26.2 [5.5, 68.3] | 47.3 [11.5, 69.7] | 91.4 [18.8, 218.6] | 13.8 [-54.5, 37.3] |

##### G2, masks sam, sensor v3b

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| C1 volume | 13 | 6 | 7.5 [3.1, 15.2] | 12.9 [3.8, 20.8] | 36.1 [6.6, 38.3] | 6.2 [-5.5, 10.1] |
| C1 mass | 13 | 6 | 17.5 [12.3, 47.8] | 34.2 [15.9, 45.9] | 51.7 [35.3, 132.3] | 12.3 [-47.8, 17.5] |
| C1 kcal_e0 | 13 | 6 | 34.7 [9.0, 47.8] | 39.6 [14.9, 55.1] | 71.2 [39.0, 166.2] | 0.6 [-47.8, 34.7] |
| C1 kcal_e1 | 13 | 6 | 36.3 [9.0, 47.8] | 42.3 [14.9, 59.2] | 73.2 [39.0, 182.3] | 0.6 [-47.8, 36.3] |
| C2 volume | 13 | 6 | 6.3 [2.6, 13.0] | 10.5 [3.4, 15.4] | 26.3 [5.6, 34.5] | 5.6 [-2.8, 8.0] |
| C2 mass | 13 | 6 | 16.3 [12.9, 38.3] | 31.3 [15.1, 41.5] | 49.6 [28.3, 123.9] | 8.7 [-37.7, 15.2] |
| C2 kcal_e0 | 13 | 6 | 32.0 [9.6, 37.7] | 37.1 [14.0, 51.6] | 68.3 [35.2, 156.5] | -1.1 [-37.7, 32.0] |
| C2 kcal_e1 | 13 | 6 | 32.5 [9.6, 40.0] | 39.7 [14.0, 55.7] | 70.2 [35.2, 172.1] | -1.1 [-37.7, 32.5] |
| R0 volume | 13 | 6 | 17.0 [11.9, 29.5] | 24.1 [13.5, 37.1] | 49.9 [17.3, 63.0] | 12.6 [-29.5, 17.3] |
| R0 mass | 13 | 6 | 24.8 [5.1, 56.6] | 42.5 [16.5, 58.4] | 67.3 [52.5, 159.6] | 19.9 [-56.6, 24.8] |
| R0 kcal_e0 | 13 | 6 | 43.0 [3.8, 69.2] | 47.1 [15.9, 66.1] | 79.0 [43.9, 197.4] | 6.0 [-69.2, 43.0] |
| R0 kcal_e1 | 13 | 6 | 43.9 [3.8, 69.2] | 50.0 [15.9, 70.0] | 82.4 [43.9, 215.5] | 6.0 [-69.2, 48.4] |
| R1 volume | 13 | 6 | 17.0 [11.9, 29.5] | 24.1 [13.5, 37.1] | 49.9 [17.3, 63.0] | 12.6 [-29.5, 17.3] |
| R1 mass | 13 | 6 | 24.8 [5.1, 56.6] | 42.5 [16.5, 58.4] | 67.3 [52.5, 159.6] | 19.9 [-56.6, 24.8] |
| R1 kcal_e0 | 13 | 6 | 43.0 [3.8, 69.2] | 47.1 [15.9, 66.1] | 79.0 [43.9, 197.4] | 6.0 [-69.2, 43.0] |
| R1 kcal_e1 | 13 | 6 | 43.9 [3.8, 69.2] | 50.0 [15.9, 70.0] | 82.4 [43.9, 215.5] | 6.0 [-69.2, 48.4] |
##### G1+G2, masks gt, sensor ip

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| C1 volume | 31 | 12 | 7.8 [4.6, 17.0] | 12.7 [6.7, 17.5] | 31.8 [12.1, 40.3] | 5.5 [-4.8, 13.8] |
| C1 mass | 31 | 12 | 14.1 [4.4, 18.5] | 19.5 [7.9, 29.9] | 39.7 [15.6, 67.6] | -0.3 [-10.7, 17.8] |
| C1 kcal_e0 | 31 | 12 | 16.9 [4.1, 24.0] | 25.0 [11.4, 36.1] | 58.1 [24.0, 70.1] | 2.8 [-22.7, 16.9] |
| C1 kcal_e1 | 31 | 12 | 14.1 [4.3, 22.5] | 25.1 [10.3, 37.9] | 58.1 [22.5, 78.4] | -0.4 [-14.1, 16.9] |
| C2 volume | 31 | 12 | 8.6 [7.3, 13.7] | 12.3 [7.8, 16.1] | 29.1 [10.3, 39.1] | 3.2 [-8.1, 10.9] |
| C2 mass | 31 | 12 | 15.0 [5.7, 19.5] | 19.2 [9.0, 28.1] | 36.8 [18.0, 68.2] | -3.4 [-12.9, 15.0] |
| C2 kcal_e0 | 31 | 12 | 14.9 [3.5, 26.0] | 24.0 [10.9, 34.4] | 59.0 [26.0, 70.2] | -0.5 [-24.9, 13.9] |
| C2 kcal_e1 | 31 | 12 | 14.9 [4.6, 20.4] | 24.7 [11.0, 36.2] | 59.0 [18.1, 72.6] | -3.4 [-16.5, 13.9] |
| R0 volume | 31 | 12 | 15.0 [8.9, 23.9] | 18.8 [10.3, 25.4] | 34.8 [20.4, 49.9] | 13.2 [5.8, 22.0] |
| R0 mass | 31 | 12 | 11.7 [7.3, 27.9] | 24.6 [10.4, 37.8] | 48.6 [17.2, 65.5] | 9.9 [-5.8, 26.7] |
| R0 kcal_e0 | 31 | 12 | 17.7 [14.0, 31.1] | 30.7 [16.5, 43.1] | 63.3 [32.6, 85.9] | 14.0 [-15.8, 25.3] |
| R0 kcal_e1 | 31 | 12 | 14.1 [7.9, 31.1] | 30.2 [13.6, 45.0] | 69.7 [32.3, 97.1] | 8.9 [-6.4, 25.3] |
| R1 volume | 31 | 12 | 15.0 [8.9, 23.9] | 18.8 [10.3, 25.4] | 34.8 [20.4, 49.9] | 13.2 [5.8, 22.0] |
| R1 mass | 31 | 12 | 11.7 [7.3, 27.9] | 24.6 [10.4, 37.8] | 48.6 [17.2, 65.5] | 9.9 [-5.8, 26.7] |
| R1 kcal_e0 | 31 | 12 | 17.7 [14.0, 31.1] | 30.7 [16.5, 43.1] | 63.3 [32.6, 85.9] | 14.0 [-15.8, 25.3] |
| R1 kcal_e1 | 31 | 12 | 14.1 [7.9, 31.1] | 30.2 [13.6, 45.0] | 69.7 [32.3, 97.1] | 8.9 [-6.4, 25.3] |

##### G1+G2, masks gt, sensor v3b

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| C1 volume | 31 | 12 | 6.8 [5.5, 10.7] | 10.9 [6.8, 14.3] | 24.4 [12.4, 37.8] | 1.7 [-7.0, 6.0] |
| C1 mass | 31 | 12 | 14.2 [8.6, 19.6] | 21.5 [11.1, 30.2] | 45.9 [19.6, 52.3] | -3.4 [-16.4, 10.5] |
| C1 kcal_e0 | 31 | 12 | 14.2 [8.0, 33.5] | 26.4 [13.3, 37.0] | 48.4 [33.5, 77.0] | 0.3 [-29.2, 6.7] |
| C1 kcal_e1 | 31 | 12 | 14.2 [8.0, 26.1] | 26.6 [12.3, 38.4] | 48.4 [26.1, 77.0] | -1.7 [-21.3, 6.4] |
| C2 volume | 31 | 12 | 6.9 [3.7, 10.2] | 9.8 [5.9, 12.9] | 25.0 [8.7, 27.1] | -0.8 [-8.4, 5.5] |
| C2 mass | 31 | 12 | 14.3 [6.1, 19.5] | 20.5 [10.9, 28.5] | 39.7 [16.0, 51.1] | -5.4 [-17.4, 7.3] |
| C2 kcal_e0 | 31 | 12 | 12.8 [5.5, 31.9] | 25.1 [12.2, 35.4] | 43.4 [33.8, 74.7] | -1.4 [-31.1, 4.4] |
| C2 kcal_e1 | 31 | 12 | 12.8 [6.1, 29.6] | 25.7 [12.3, 36.8] | 43.4 [29.6, 74.7] | -5.5 [-23.4, 3.9] |
| R0 volume | 31 | 12 | 11.4 [7.8, 14.3] | 15.8 [10.5, 21.1] | 36.9 [20.8, 58.3] | 8.2 [-1.6, 12.3] |
| R0 mass | 31 | 12 | 18.4 [11.4, 23.5] | 26.1 [14.3, 36.6] | 57.5 [22.6, 68.2] | 2.4 [-14.7, 18.8] |
| R0 kcal_e0 | 31 | 12 | 21.4 [14.2, 30.8] | 31.5 [18.3, 42.8] | 68.2 [30.8, 82.6] | 5.5 [-23.2, 17.8] |
| R0 kcal_e1 | 31 | 12 | 18.4 [11.4, 30.8] | 31.0 [15.6, 44.3] | 68.2 [30.8, 83.5] | 3.5 [-14.7, 16.3] |
| R1 volume | 31 | 12 | 11.4 [7.8, 14.3] | 15.8 [10.5, 21.1] | 36.9 [20.8, 58.3] | 8.2 [-1.6, 12.3] |
| R1 mass | 31 | 12 | 18.4 [11.4, 23.5] | 26.1 [14.3, 36.6] | 57.5 [22.6, 68.2] | 2.4 [-14.7, 18.8] |
| R1 kcal_e0 | 31 | 12 | 21.4 [14.2, 30.8] | 31.5 [18.3, 42.8] | 68.2 [30.8, 82.6] | 5.5 [-23.2, 17.8] |
| R1 kcal_e1 | 31 | 12 | 18.4 [11.4, 30.8] | 31.0 [15.6, 44.3] | 68.2 [30.8, 83.5] | 3.5 [-14.7, 16.3] |

##### G1+G2, masks sam, sensor ip

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| C1 volume | 31 | 12 | 7.6 [5.2, 15.5] | 12.2 [6.7, 16.8] | 30.5 [11.6, 40.1] | 5.1 [-5.8, 12.9] |
| C1 mass | 31 | 12 | 12.3 [4.6, 18.5] | 19.0 [7.6, 29.1] | 38.2 [16.1, 68.0] | -0.6 [-10.7, 16.9] |
| C1 kcal_e0 | 31 | 12 | 16.2 [3.2, 24.6] | 24.4 [10.8, 35.5] | 58.6 [24.6, 71.0] | 1.9 [-23.0, 16.2] |
| C1 kcal_e1 | 31 | 12 | 14.5 [3.8, 21.5] | 24.6 [9.8, 37.2] | 58.6 [20.6, 77.3] | -0.6 [-14.5, 16.2] |
| C2 volume | 31 | 12 | 9.6 [6.8, 12.1] | 12.0 [7.7, 15.8] | 27.7 [11.0, 39.4] | 2.7 [-9.2, 9.9] |
| C2 mass | 31 | 12 | 13.7 [5.2, 20.3] | 18.8 [8.8, 27.5] | 35.2 [16.0, 69.0] | -4.0 [-13.7, 13.5] |
| C2 kcal_e0 | 31 | 12 | 14.6 [3.6, 25.8] | 23.5 [10.4, 33.9] | 59.9 [25.8, 71.0] | -0.7 [-25.3, 13.2] |
| C2 kcal_e1 | 31 | 12 | 14.6 [4.6, 19.0] | 24.3 [10.7, 35.6] | 59.9 [19.0, 71.4] | -3.8 [-17.0, 13.2] |
| R0 volume | 31 | 12 | 15.4 [6.6, 23.7] | 18.1 [9.8, 24.4] | 34.9 [19.3, 48.7] | 14.6 [5.3, 20.2] |
| R0 mass | 31 | 12 | 12.2 [7.3, 27.8] | 24.0 [9.9, 37.0] | 47.6 [16.8, 64.8] | 9.4 [-2.4, 26.2] |
| R0 kcal_e0 | 31 | 12 | 17.9 [13.0, 31.9] | 30.2 [16.0, 42.6] | 58.7 [32.6, 85.3] | 12.2 [-15.8, 25.3] |
| R0 kcal_e1 | 31 | 12 | 13.8 [8.0, 31.9] | 29.7 [13.2, 44.5] | 68.3 [32.6, 96.5] | 8.7 [-6.4, 25.3] |
| R1 volume | 31 | 12 | 15.4 [6.6, 23.7] | 18.1 [9.8, 24.4] | 34.9 [19.3, 48.7] | 14.6 [5.3, 20.2] |
| R1 mass | 31 | 12 | 12.2 [7.3, 27.8] | 24.0 [9.9, 37.0] | 47.6 [16.8, 64.8] | 9.4 [-2.4, 26.2] |
| R1 kcal_e0 | 31 | 12 | 17.9 [13.0, 31.9] | 30.2 [16.0, 42.6] | 58.7 [32.6, 85.3] | 12.2 [-15.8, 25.3] |
| R1 kcal_e1 | 31 | 12 | 13.8 [8.0, 31.9] | 29.7 [13.2, 44.5] | 68.3 [32.6, 96.5] | 8.7 [-6.4, 25.3] |

##### G1+G2, masks sam, sensor v3b

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| C1 volume | 31 | 12 | 7.1 [5.3, 8.5] | 10.6 [6.6, 13.9] | 25.5 [11.0, 37.2] | 2.4 [-6.1, 5.2] |
| C1 mass | 31 | 12 | 14.9 [7.2, 16.8] | 21.1 [10.8, 29.8] | 46.5 [16.7, 52.7] | -3.1 [-16.0, 10.9] |
| C1 kcal_e0 | 31 | 12 | 14.9 [7.6, 34.7] | 26.1 [13.2, 36.5] | 47.8 [35.5, 73.6] | 0.6 [-24.5, 7.1] |
| C1 kcal_e1 | 31 | 12 | 14.9 [7.2, 31.0] | 26.2 [12.2, 37.9] | 47.8 [31.0, 73.6] | -1.9 [-16.1, 7.0] |
| C2 volume | 31 | 12 | 6.7 [3.3, 8.9] | 9.8 [6.0, 12.7] | 25.1 [9.6, 28.3] | 1.5 [-8.7, 4.7] |
| C2 mass | 31 | 12 | 13.7 [6.0, 17.3] | 20.0 [10.5, 27.9] | 38.3 [16.6, 51.4] | -4.7 [-16.8, 7.7] |
| C2 kcal_e0 | 31 | 12 | 13.1 [4.8, 32.0] | 24.7 [12.0, 34.7] | 44.1 [32.4, 70.7] | -1.9 [-26.5, 4.0] |
| C2 kcal_e1 | 31 | 12 | 13.1 [6.0, 32.5] | 25.2 [11.9, 36.1] | 44.1 [32.4, 70.7] | -4.4 [-18.4, 3.3] |
| R0 volume | 31 | 12 | 12.6 [9.2, 15.3] | 15.9 [10.8, 21.0] | 29.5 [21.1, 59.3] | 9.2 [-3.2, 12.6] |
| R0 mass | 31 | 12 | 20.4 [10.2, 24.2] | 26.3 [14.5, 36.7] | 56.6 [23.0, 69.2] | 2.3 [-12.5, 20.1] |
| R0 kcal_e0 | 31 | 12 | 21.2 [13.3, 30.1] | 31.7 [18.5, 42.9] | 69.2 [30.1, 80.6] | 6.0 [-21.2, 17.2] |
| R0 kcal_e1 | 31 | 12 | 20.4 [10.2, 28.8] | 31.2 [15.9, 44.4] | 69.2 [28.6, 82.8] | 3.6 [-12.5, 16.0] |
| R1 volume | 31 | 12 | 12.6 [9.2, 15.3] | 15.9 [10.8, 21.0] | 29.5 [21.1, 59.3] | 9.2 [-3.2, 12.6] |
| R1 mass | 31 | 12 | 20.4 [10.2, 24.2] | 26.3 [14.5, 36.7] | 56.6 [23.0, 69.2] | 2.3 [-12.5, 20.1] |
| R1 kcal_e0 | 31 | 12 | 21.2 [13.3, 30.1] | 31.7 [18.5, 42.9] | 69.2 [30.1, 80.6] | 6.0 [-21.2, 17.2] |
| R1 kcal_e1 | 31 | 12 | 20.4 [10.2, 28.8] | 31.2 [15.9, 44.4] | 69.2 [28.6, 82.8] | 3.6 [-12.5, 16.0] |
##### OL, masks gt, sensor ip

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| C1 volume | 1 | 1 (not assessed (fewer than 5 families)) | 6.1 [6.1, 6.1] | 6.1 [6.1, 6.1] | 6.1 [6.1, 6.1] | 6.1 [6.1, 6.1] |
| C2 volume | 1 | 1 (not assessed (fewer than 5 families)) | 2.6 [2.6, 2.6] | 2.6 [2.6, 2.6] | 2.6 [2.6, 2.6] | 2.6 [2.6, 2.6] |
| R0 volume | 1 | 1 (not assessed (fewer than 5 families)) | 17.5 [17.5, 17.5] | 17.5 [17.5, 17.5] | 17.5 [17.5, 17.5] | 17.5 [17.5, 17.5] |
| R1 volume | 1 | 1 (not assessed (fewer than 5 families)) | 17.5 [17.5, 17.5] | 17.5 [17.5, 17.5] | 17.5 [17.5, 17.5] | 17.5 [17.5, 17.5] |

##### OL, masks gt, sensor v3b

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| C1 volume | 1 | 1 (not assessed (fewer than 5 families)) | 6.7 [6.7, 6.7] | 6.7 [6.7, 6.7] | 6.7 [6.7, 6.7] | -6.7 [-6.7, -6.7] |
| C2 volume | 1 | 1 (not assessed (fewer than 5 families)) | 11.2 [11.2, 11.2] | 11.2 [11.2, 11.2] | 11.2 [11.2, 11.2] | -11.2 [-11.2, -11.2] |
| R0 volume | 1 | 1 (not assessed (fewer than 5 families)) | 8.5 [8.5, 8.5] | 8.5 [8.5, 8.5] | 8.5 [8.5, 8.5] | 8.5 [8.5, 8.5] |
| R1 volume | 1 | 1 (not assessed (fewer than 5 families)) | 8.5 [8.5, 8.5] | 8.5 [8.5, 8.5] | 8.5 [8.5, 8.5] | 8.5 [8.5, 8.5] |

##### OL, masks sam, sensor ip

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| C1 volume | 1 | 1 (not assessed (fewer than 5 families)) | 4.6 [4.6, 4.6] | 4.6 [4.6, 4.6] | 4.6 [4.6, 4.6] | 4.6 [4.6, 4.6] |
| C2 volume | 1 | 1 (not assessed (fewer than 5 families)) | 1.0 [1.0, 1.0] | 1.0 [1.0, 1.0] | 1.0 [1.0, 1.0] | 1.0 [1.0, 1.0] |
| R0 volume | 1 | 1 (not assessed (fewer than 5 families)) | 16.0 [16.0, 16.0] | 16.0 [16.0, 16.0] | 16.0 [16.0, 16.0] | 16.0 [16.0, 16.0] |
| R1 volume | 1 | 1 (not assessed (fewer than 5 families)) | 16.0 [16.0, 16.0] | 16.0 [16.0, 16.0] | 16.0 [16.0, 16.0] | 16.0 [16.0, 16.0] |

##### OL, masks sam, sensor v3b

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| C1 volume | 1 | 1 (not assessed (fewer than 5 families)) | 10.1 [10.1, 10.1] | 10.1 [10.1, 10.1] | 10.1 [10.1, 10.1] | -10.1 [-10.1, -10.1] |
| C2 volume | 1 | 1 (not assessed (fewer than 5 families)) | 14.4 [14.4, 14.4] | 14.4 [14.4, 14.4] | 14.4 [14.4, 14.4] | -14.4 [-14.4, -14.4] |
| R0 volume | 1 | 1 (not assessed (fewer than 5 families)) | 4.5 [4.5, 4.5] | 4.5 [4.5, 4.5] | 4.5 [4.5, 4.5] | 4.5 [4.5, 4.5] |
| R1 volume | 1 | 1 (not assessed (fewer than 5 families)) | 4.5 [4.5, 4.5] | 4.5 [4.5, 4.5] | 4.5 [4.5, 4.5] | 4.5 [4.5, 4.5] |
##### H3 paired: the function on C1 minus the function on R0 (negative = C1 better; words as in stage K1)

| group | masks | sensor | quantity | line | n obj | n fam | median APE C1 | median APE R0 | diff of medians [CI] | median of diffs [CI] | word |
|---|---|---|---|---|---|---|---|---|---|---|---|
| G1 | gt | ip | mass | primary | 18 | 7 | 7.8 | 9.5 | -1.7 [-8.4, 7.0] | -2.5 [-9.7, 6.0] | NO RESOLVABLE DIFFERENCE |
| G1 | gt | ip | kcal_e0 | primary | 18 | 7 | 14.6 | 16.4 | -1.8 [-12.1, 6.8] | -8.5 [-12.1, 6.3] | NO RESOLVABLE DIFFERENCE |
| G1 | gt | v3b | mass | primary | 18 | 7 | 10.5 | 14.7 | -4.2 [-9.9, 4.6] | -2.6 [-9.4, 6.6] | NO RESOLVABLE DIFFERENCE |
| G1 | gt | v3b | kcal_e0 | primary | 18 | 7 | 10.5 | 19.6 | -9.1 [-12.6, 5.9] | -4.8 [-9.5, 6.0] | NO RESOLVABLE DIFFERENCE |
| G1 | sam | ip | mass | primary | 18 | 7 | 8.0 | 9.2 | -1.2 [-8.3, 7.1] | -4.6 [-9.6, 5.6] | NO RESOLVABLE DIFFERENCE |
| G1 | sam | ip | kcal_e0 | primary | 18 | 7 | 14.7 | 16.2 | -1.5 [-12.4, 7.1] | -8.6 [-12.4, 6.0] | NO RESOLVABLE DIFFERENCE |
| G1 | sam | v3b | mass | primary | 18 | 7 | 10.6 | 13.3 | -2.8 [-11.6, 3.4] | -2.5 [-9.8, 3.6] | NO RESOLVABLE DIFFERENCE |
| G1 | sam | v3b | kcal_e0 | primary | 18 | 7 | 10.9 | 20.7 | -9.8 [-13.5, 3.3] | -5.3 [-10.3, 3.3] | NO RESOLVABLE DIFFERENCE |
| G2 | gt | ip | mass | primary | 13 | 6 | 18.5 | 26.7 | -8.2 [-15.0, 5.2] | -9.0 [-12.5, 2.0] | NO RESOLVABLE DIFFERENCE |
| G2 | gt | ip | kcal_e0 | primary | 13 | 6 | 17.8 | 26.7 | -8.9 [-12.8, 2.6] | -8.4 [-12.5, 1.3] | NO RESOLVABLE DIFFERENCE |
| G2 | gt | v3b | mass | primary | 13 | 6 | 18.1 | 23.9 | -5.7 [-13.9, 6.8] | -7.3 [-13.9, 3.6] | NO RESOLVABLE DIFFERENCE |
| G2 | gt | v3b | kcal_e0 | primary | 13 | 6 | 35.3 | 41.9 | -6.6 [-19.9, 4.8] | -5.7 [-11.9, 0.2] | NO RESOLVABLE DIFFERENCE |
| G2 | sam | ip | mass | primary | 13 | 6 | 17.5 | 27.8 | -10.3 [-13.8, 3.5] | -8.9 [-12.7, 3.2] | NO RESOLVABLE DIFFERENCE |
| G2 | sam | ip | kcal_e0 | primary | 13 | 6 | 17.5 | 26.2 | -8.7 [-12.7, 4.1] | -8.7 [-12.7, 2.1] | NO RESOLVABLE DIFFERENCE |
| G2 | sam | v3b | mass | primary | 13 | 6 | 17.5 | 24.8 | -7.3 [-17.2, 8.4] | -7.3 [-17.2, 3.4] | NO RESOLVABLE DIFFERENCE |
| G2 | sam | v3b | kcal_e0 | primary | 13 | 6 | 34.7 | 43.0 | -8.3 [-21.5, 5.2] | -7.0 [-11.7, 0.4] | NO RESOLVABLE DIFFERENCE |
| G1+G2 | gt | ip | mass | primary | 31 | 12 | 14.1 | 11.7 | 2.5 [-9.8, 6.3] | -8.3 [-9.6, 2.0] | DISAGREE |
| G1+G2 | gt | ip | kcal_e0 | primary | 31 | 12 | 16.9 | 17.7 | -0.8 [-11.4, 6.3] | -8.4 [-11.1, 1.6] | NO RESOLVABLE DIFFERENCE |
| G1+G2 | gt | v3b | mass | primary | 31 | 12 | 14.2 | 18.4 | -4.2 [-10.1, 3.3] | -5.7 [-10.4, 1.8] | NO RESOLVABLE DIFFERENCE |
| G1+G2 | gt | v3b | kcal_e0 | primary | 31 | 12 | 14.2 | 21.4 | -7.2 [-12.0, 5.9] | -5.7 [-7.8, -0.9] | NO RESOLVABLE DIFFERENCE |
| G1+G2 | sam | ip | mass | primary | 31 | 12 | 12.3 | 12.2 | 0.1 [-9.3, 6.2] | -8.6 [-9.4, 1.8] | DISAGREE |
| G1+G2 | sam | ip | kcal_e0 | primary | 31 | 12 | 16.2 | 17.9 | -1.7 [-11.9, 6.4] | -8.7 [-11.3, 1.4] | NO RESOLVABLE DIFFERENCE |
| G1+G2 | sam | v3b | mass | primary | 31 | 12 | 14.9 | 20.4 | -5.5 [-10.7, 3.3] | -6.6 [-11.7, 1.3] | NO RESOLVABLE DIFFERENCE |
| G1+G2 | sam | v3b | kcal_e0 | primary | 31 | 12 | 14.9 | 21.2 | -6.4 [-13.2, 3.1] | -6.1 [-8.4, -1.0] | NO RESOLVABLE DIFFERENCE |

#### H4 Ranges

80 % nominal; covered = the true value lies inside [v exp(-h), v exp(h)] with v the predicted value and h the log half-width. Basis "true volume" is the function at the true volume; basis "C1 T0 gt ip" (or v3b) is the function on arm C1, capture T0, ground-truth masks, with the convolved half-width.

| group | line | basis | quantity | source | h | n obj | n fam | covered | share % [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| G1 | primary | true volume | mass | shipped rule | 0.260 | 18 | 7 | 15 | 83.3 [62.5, 95.2] |
| G1 | primary | true volume | kcal_e0 | shipped rule | 0.395 | 18 | 7 | 16 | 88.9 [62.5, 100.0] |
| G1 | primary | true volume | kcal_e1 | shipped rule | 0.390 | 18 | 7 | 16 | 88.9 [62.5, 100.0] |
| G1 | with_suspect | true volume | mass | shipped rule | 0.260 | 27 | 10 | 19 | 70.4 [45.8, 90.0] |
| G1 | with_suspect | true volume | kcal_e0 | shipped rule | 0.395 | 27 | 10 | 21 | 77.8 [50.0, 96.7] |
| G1 | with_suspect | true volume | kcal_e1 | shipped rule | 0.390 | 27 | 10 | 21 | 77.8 [50.0, 96.7] |
| G2 | primary | true volume | mass | shipped rule | 0.260 | 13 | 6 | 9 | 69.2 [33.3, 91.7] |
| G2 | primary | true volume | kcal_e0 | shipped rule | 0.395 | 13 | 6 | 9 | 69.2 [33.3, 91.7] |
| G2 | primary | true volume | kcal_e1 | shipped rule | 0.390 | 13 | 6 | 9 | 69.2 [33.3, 91.7] |
| G2 | with_suspect | true volume | mass | shipped rule | 0.260 | 19 | 7 | 10 | 52.6 [21.4, 77.8] |
| G2 | with_suspect | true volume | kcal_e0 | shipped rule | 0.395 | 19 | 7 | 11 | 57.9 [26.7, 85.7] |
| G2 | with_suspect | true volume | kcal_e1 | shipped rule | 0.390 | 19 | 7 | 11 | 57.9 [26.7, 85.7] |
| G1+G2 | primary | true volume | mass | shipped rule | 0.260 | 31 | 12 | 24 | 77.4 [61.1, 92.9] |
| G1+G2 | primary | true volume | kcal_e0 | shipped rule | 0.395 | 31 | 12 | 25 | 80.6 [61.5, 95.5] |
| G1+G2 | primary | true volume | kcal_e1 | shipped rule | 0.390 | 31 | 12 | 25 | 80.6 [61.5, 95.5] |
| G1+G2 | with_suspect | true volume | mass | shipped rule | 0.260 | 46 | 16 | 29 | 63.0 [43.6, 80.6] |
| G1+G2 | with_suspect | true volume | kcal_e0 | shipped rule | 0.395 | 46 | 16 | 32 | 69.6 [48.8, 87.0] |
| G1+G2 | with_suspect | true volume | kcal_e1 | shipped rule | 0.390 | 46 | 16 | 32 | 69.6 [48.8, 87.0] |
| G1 | primary | C1 T0 gt ip | mass | shipped rule | 0.310 | 18 | 7 | 18 | 100.0 [100.0, 100.0] |
| G1 | primary | C1 T0 gt ip | kcal_e0 | shipped rule | 0.403 | 18 | 7 | 16 | 88.9 [62.5, 100.0] |
| G1 | primary | C1 T0 gt ip | kcal_e1 | shipped rule | 0.442 | 18 | 7 | 17 | 94.4 [81.2, 100.0] |
| G1 | primary | C1 T0 gt v3b | mass | shipped rule | 0.307 | 18 | 7 | 17 | 94.4 [83.3, 100.0] |
| G1 | primary | C1 T0 gt v3b | kcal_e0 | shipped rule | 0.407 | 18 | 7 | 15 | 83.3 [56.2, 100.0] |
| G1 | primary | C1 T0 gt v3b | kcal_e1 | shipped rule | 0.442 | 18 | 7 | 16 | 88.9 [62.5, 100.0] |
| G1 | with_suspect | C1 T0 gt ip | mass | shipped rule | 0.310 | 27 | 10 | 26 | 96.3 [88.5, 100.0] |
| G1 | with_suspect | C1 T0 gt ip | kcal_e0 | shipped rule | 0.403 | 27 | 10 | 25 | 92.6 [76.0, 100.0] |
| G1 | with_suspect | C1 T0 gt ip | kcal_e1 | shipped rule | 0.442 | 27 | 10 | 26 | 96.3 [88.0, 100.0] |
| G1 | with_suspect | C1 T0 gt v3b | mass | shipped rule | 0.307 | 27 | 10 | 25 | 92.6 [82.8, 100.0] |
| G1 | with_suspect | C1 T0 gt v3b | kcal_e0 | shipped rule | 0.407 | 27 | 10 | 24 | 88.9 [70.4, 100.0] |
| G1 | with_suspect | C1 T0 gt v3b | kcal_e1 | shipped rule | 0.442 | 27 | 10 | 25 | 92.6 [76.0, 100.0] |
| G2 | primary | C1 T0 gt ip | mass | shipped rule | 0.310 | 13 | 6 | 8 | 61.5 [33.3, 91.7] |
| G2 | primary | C1 T0 gt ip | kcal_e0 | shipped rule | 0.403 | 13 | 6 | 9 | 69.2 [33.3, 91.7] |
| G2 | primary | C1 T0 gt ip | kcal_e1 | shipped rule | 0.442 | 13 | 6 | 9 | 69.2 [33.3, 91.7] |
| G2 | primary | C1 T0 gt v3b | mass | shipped rule | 0.307 | 13 | 6 | 7 | 53.8 [16.7, 83.3] |
| G2 | primary | C1 T0 gt v3b | kcal_e0 | shipped rule | 0.407 | 13 | 6 | 8 | 61.5 [16.7, 83.3] |
| G2 | primary | C1 T0 gt v3b | kcal_e1 | shipped rule | 0.442 | 13 | 6 | 8 | 61.5 [16.7, 83.3] |
| G2 | with_suspect | C1 T0 gt ip | mass | shipped rule | 0.310 | 19 | 7 | 10 | 52.6 [25.0, 83.3] |
| G2 | with_suspect | C1 T0 gt ip | kcal_e0 | shipped rule | 0.403 | 19 | 7 | 12 | 63.2 [38.9, 86.7] |
| G2 | with_suspect | C1 T0 gt ip | kcal_e1 | shipped rule | 0.442 | 19 | 7 | 12 | 63.2 [38.9, 86.7] |
| G2 | with_suspect | C1 T0 gt v3b | mass | shipped rule | 0.307 | 19 | 7 | 9 | 47.4 [17.6, 76.0] |
| G2 | with_suspect | C1 T0 gt v3b | kcal_e0 | shipped rule | 0.407 | 19 | 7 | 11 | 57.9 [30.8, 80.0] |
| G2 | with_suspect | C1 T0 gt v3b | kcal_e1 | shipped rule | 0.442 | 19 | 7 | 11 | 57.9 [30.8, 80.0] |
| G1+G2 | primary | C1 T0 gt ip | mass | shipped rule | 0.310 | 31 | 12 | 26 | 83.9 [70.6, 100.0] |
| G1+G2 | primary | C1 T0 gt ip | kcal_e0 | shipped rule | 0.403 | 31 | 12 | 25 | 80.6 [61.5, 95.5] |
| G1+G2 | primary | C1 T0 gt ip | kcal_e1 | shipped rule | 0.442 | 31 | 12 | 26 | 83.9 [70.4, 96.2] |
| G1+G2 | primary | C1 T0 gt v3b | mass | shipped rule | 0.307 | 31 | 12 | 24 | 77.4 [60.6, 96.3] |
| G1+G2 | primary | C1 T0 gt v3b | kcal_e0 | shipped rule | 0.407 | 31 | 12 | 23 | 74.2 [52.4, 88.6] |
| G1+G2 | primary | C1 T0 gt v3b | kcal_e1 | shipped rule | 0.442 | 31 | 12 | 24 | 77.4 [55.6, 92.3] |
| G1+G2 | with_suspect | C1 T0 gt ip | mass | shipped rule | 0.310 | 46 | 16 | 36 | 78.3 [62.3, 94.3] |
| G1+G2 | with_suspect | C1 T0 gt ip | kcal_e0 | shipped rule | 0.403 | 46 | 16 | 37 | 80.4 [64.7, 94.0] |
| G1+G2 | with_suspect | C1 T0 gt ip | kcal_e1 | shipped rule | 0.442 | 46 | 16 | 38 | 82.6 [69.0, 95.0] |
| G1+G2 | with_suspect | C1 T0 gt v3b | mass | shipped rule | 0.307 | 46 | 16 | 34 | 73.9 [57.1, 91.9] |
| G1+G2 | with_suspect | C1 T0 gt v3b | kcal_e0 | shipped rule | 0.407 | 46 | 16 | 35 | 76.1 [59.5, 89.6] |
| G1+G2 | with_suspect | C1 T0 gt v3b | kcal_e1 | shipped rule | 0.442 | 46 | 16 | 36 | 78.3 [61.8, 91.8] |

### 5.4 Reading

**In short.** On 31 objects in 12 families that the shipped rule had never seen, priced at their true volume, the median mass error is 8.4 [5.5, 16.8] % (P1), near the development figure of 10.6 [7.5, 13.9]; the planner's expectation for P1 held as worded. The error is concentrated: for 7 of the 31 objects the true mass lies outside the 80 % range, 4 where the rule is too low (Asparagus, Chicken_wings, Green_Bean, Shrimp) and 3 where it is too high (Bagel, Chicken_breast twice). With the owner's volume arm C1 in the function, the median error of kcal with the shipped lookup is 16.9 [4.1, 24.0] % at ip and 14.2 [8.0, 33.5] % at v3b (P2). Against the volume of the shipped gate (R0), none of the 24 primary paired lines is resolved: 2 read DISAGREE and 22 read NO RESOLVABLE DIFFERENCE, and the points lean towards C1. The 80 % mass range covered 24 of 31 objects, 77.4 % [61.1, 92.9] (P3), inside the planner's 65 to 90 %. All of this is for the primary line, which leaves out 15 of the 46 objects as `mass_suspect`; with them the median mass error is 10.4 [6.7, 32.7], the mean 21.0 and the coverage 63.0 % [43.6, 80.6].

**The shipped density rule on foods it has never seen (H1).** At the true volume and the true name the function is the shipped rule S for all 59 held-out objects, because none has a row. On G1 and G2 together the median mass error is 8.4 [5.5, 16.8], the mean 14.6 [8.6, 20.5], the 90th percentile 32.9 [16.1, 50.0], and the median signed error -1.4 [-11.4, 2.1]: the rule is not biased as a whole, but its error has a long tail (90th percentile 32.9; for 7 of the 31 objects the true mass lies outside the 80 % range). The two groups: G1 7.4 [1.7, 19.1] (18 objects in 7 families) and G2 11.4 [6.5, 32.6] (13 objects in 6 families). The extra group G3 (12 primary objects in 3 families, not assessed) has 16.6 [8.9, 25.5] with a median signed error of 15.7 [-8.9, 25.5]: its bagels and baked potatoes are over-estimated. By shipped kind (G1 and G2 together): single 5.5 [1.4, 7.4] (13 objects, 5 families), solid 10.1 [6.7, 11.4] (12 objects, 2 families, not assessed), pieces 32.6 [32.4, 50.0] (5 objects, 4 families, not assessed), and one pile, 16.8. The line with the `mass_suspect` objects is worse in every column: median 10.4 [6.7, 32.7], mean 21.0 [13.9, 29.3], 90th percentile 45.1 [33.7, 51.7], median signed error -5.3 [-19.1, 1.6].

**Which categories carry the error, and in which direction.** At the true volume the mass bias of a category equals its density bias (per-category table, primary objects, bias = geometric-mean ratio predicted over true, minus 1). The three largest over-estimates of the density are Chicken_breast +37.0 % (3 objects, G2), Bagel +32.9 % (1 object, G1) and Peach +5.7 % (1 object, G2); the three largest under-estimates are Green_Bean -50.0 % (1 object, G2), Asparagus -32.6 % (1 object, G2) and Shrimp -26.1 % (2 objects, G1); below them come Edamame -16.8 % (1 object), Chicken_wings -11.9 % (3 objects) and Pork_Chop -11.8 % (3 objects). Bagel, Peach, Green_Bean and Asparagus rest on one primary object each. The 7 bagels of G3 give +23.2 %, the same direction as the bagel of G1. For chicken the rule has one density for breast and thighs (0.913): it misses the breast (true 0.667) and not the thighs (true 0.874). The whole items (kind single) stay close to the truth: Avocado +0.9 % (median APE 1.4), Baked_Potato +1.8 % (2.9), Egg -0.8 % (5.5), Peach +5.7 % (5.7), Tomato -8.7 % (8.4). The foods that section 4.2 expected to be hollow or made of florets (a pepper, a cauliflower) are not in the primary line: every object of Bell Pepper, Cabbage and Cauliflower is `mass_suspect`, so this scoring says nothing about the direction of the rule on them.

**Kcal at the true volume and the two lookups (H1).** Kcal per 100 g with the shipped lookup E0, G1 and G2 together: median 8.4 [0.0, 10.0], mean 10.3 [5.1, 17.2], 90th percentile 29.2 [10.0, 56.2]; with the FNDDS-only lookup E1: 0.0 [0.0, 8.7], 9.2 [2.5, 16.2], 29.2 [3.8, 56.2]. The energy density misses the sheet in a few categories (E0): Asparagus -59.2 %, Shrimp -33.0 %, Green_Bean +29.2 %, Chicken_breast +14.6 %, Chicken_thighs -10.6 %, Tomato -10.0 %, Egg +8.4 %. E0 and E1 differ only in Egg and Tomato (E0 off by +8.4 and -10.0 % where E1 is exact) and Chicken_breast (E0 +14.6, E1 +21.5). For total kcal the biases of mass and energy density add for Asparagus (-32.6 and -59.2 %) and Shrimp (-26.1 and -33.0 %) and partly cancel for Green_Bean (-50.0 and +29.2 %). Kcal at the true volume with E0: median 10.9 [5.7, 21.3], mean 20.2 [10.9, 29.0], 90th percentile 54.8 [19.4, 72.5]; with E1: 8.0 [5.5, 21.3], 19.9 [9.3, 29.4], 54.8 [16.8, 72.5]. With arm C1 at T0 and ground-truth masks the medians are 16.9 [4.1, 24.0] (E0) against 14.1 [4.3, 22.5] (E1) at ip, and 14.2 [8.0, 33.5] against 14.2 [8.0, 26.1] at v3b. E1 is lower than or equal to E0 in every one of these lines, and the intervals overlap almost completely. The kcal truth uses the FNDDS table (the dataset's own FNDDS code times the weight), so every kcal figure, E1 above all, is agreement with that table and not nutrition accuracy, and the comparison favours E1; E0 stays the primary lookup as stage K2 decided.

**What the owner's volume arm changes (H3).** Volume first (G1 and G2 together, ground-truth masks, primary line). Arm C1 has a median volume error of 7.8 [4.6, 17.0] at ip and 6.8 [5.5, 10.7] at v3b, with median signed errors of 5.5 [-4.8, 13.8] and 1.7 [-7.0, 6.0]. The shipped gate's volume (R0) has 15.0 [8.9, 23.9] and 11.4 [7.8, 14.3], with median signed errors of 13.2 [5.8, 22.0] and 8.2 [-1.6, 12.3]: the shipped gate over-estimates the volume of these foods at the median, and C1 does so less. The R0 cell equals the R1 cell in all 104 cells (`counts.txt`), so R1 adds nothing to R0 on these rows. Fed to the function, the mass has a median error of 14.1 [4.4, 18.5] (ip) and 14.2 [8.6, 19.6] (v3b) with C1, and 11.7 [7.3, 27.9] and 18.4 [11.4, 23.5] with R0 (the shipped rule on the shipped gate's volume); kcal E0 has 16.9 [4.1, 24.0] and 14.2 [8.0, 33.5] with C1, and 17.7 [14.0, 31.1] and 21.4 [14.2, 30.8] with R0. At the true volume the mass error is 8.4 [5.5, 16.8], lower than with either arm: the volume error comes on top of the density error. Paired, the function on C1 minus the function on R0: none of the 24 primary lines (G1, G2 and G1 and G2; ground-truth and SAM masks; ip and v3b; mass and kcal E0) reads BETTER or WORSE; 2 read DISAGREE and 22 NO RESOLVABLE DIFFERENCE. The difference of the medians is below 0 (C1 lower) in 22 of the 24 lines and the median of the per-object differences in all 24. The two DISAGREE lines are the mass lines at ip on G1 and G2 together: with ground-truth masks +2.5 [-9.8, 6.3] against -8.3 [-9.6, 2.0] (median error 14.1 with C1, 11.7 with R0), with SAM masks +0.1 [-9.3, 6.2] against -8.6 [-9.4, 1.8] (12.3 and 12.2). At v3b on G1 and G2 together the differences of the medians are -4.2 [-10.1, 3.3] for the mass and -7.2 [-12.0, 5.9] for kcal E0 with ground-truth masks. So on held-out foods the owner's arm changes mass and kcal by an amount these objects cannot resolve; the points lean towards less error in most lines, and at ip the mass is not better with C1 than with R0 in the two lines that read DISAGREE.

**Did a measured row help on the four categories of H2?** Descriptive only: rows built from the G3 objects were applied to the G1 objects of the same categories at true volume. Seven objects were scored; the three cauliflowers have no row. The median error is 3.9 with the shrunk row (dsh), 1.8 with the unshrunk row (d) and 8.4 with the shipped rule (S); the median of the per-object differences is -6.7 (dsh minus S) and -7.6 (d minus S); 5 objects improve, 0 are equal and 2 are worse, for dsh and for d alike. By category: the bagel improves (APE 32.9 with S, 9.9 with dsh); the three tomatoes improve (S 7.4, 10.4 and 8.4, dsh 0.7, 3.9 and 1.7); of the three baked potatoes one improves (10.2 to 2.1) and two get worse (1.4 to 8.7 and 2.9 to 10.1). The baked potatoes that got worse were already within 3 % with S: the row from the 3 G3 potatoes (density 0.9818, shrunk 0.9997) lies below S (1.0800), and the G1 potatoes' own geometric-mean density is 1.061, closer to S. So a measured row helped on two of the four categories (bagel, tomato), was mixed on the third (baked potato) and could not be applied to the fourth (cauliflower). Stage K1 found the same pattern for a seen food: the gain of a measured row sits where S is biased, and a whole item that S already prices right gains nothing. Three categories carry no family interval and no word; seven objects in three categories can show a direction and no more.

**Did the ranges cover? (H4)** At the true volume, the mass range of a name priced by the shipped rule (half-width 0.260) covered 24 of 31 objects, 77.4 % [61.1, 92.9]; the kcal ranges covered 25 of 31 (80.6 % [61.5, 95.5] for E0, half-width 0.395, and the same for E1, half-width 0.390). G1 has 83.3 % [62.5, 95.2] for the mass (15 of 18) and G2 69.2 % [33.3, 91.7] (9 of 13); the nominal 80 % lies inside all three intervals. With the `mass_suspect` objects included the mass range covers 29 of 46, 63.0 % [43.6, 80.6], and kcal E0 32 of 46, 69.6 % [48.8, 87.0]. At the pipeline volume (C1, T0, ground-truth masks, convolved half-widths 0.310 at ip and 0.307 at v3b for the mass), G1 and G2 together have 83.9 % [70.6, 100.0] (26 of 31) at ip and 77.4 % [60.6, 96.3] (24 of 31) at v3b for the mass, and 80.6 % [61.5, 95.5] (25 of 31) and 74.2 % [52.4, 88.6] (23 of 31) for kcal E0. The groups differ: G1 has 100.0 % (18 of 18) at ip and 94.4 % (17 of 18) at v3b for the mass, G2 has 61.5 % [33.3, 91.7] (8 of 13) and 53.8 % [16.7, 83.3] (7 of 13). Every interval of the two groups together contains the nominal 80 %; the shortfall sits in G2, whose coverage at pipeline volume is partly in-sample for the volume part (see the limits below), and in the line with the `mass_suspect` objects.

### 5.5 Limits

- **Numbers.** 31 primary objects in 12 families for the two groups together (18 in 7 and 13 in 6). The family bootstrap makes the intervals wide: P1 [5.5, 16.8], P2 [4.1, 24.0] at ip and [8.0, 33.5] at v3b, P3 [61.1, 92.9]. Most by-kind and per-category cells hold fewer than 5 families and carry no word; G3 (3 families), H2 (3 categories with a row, 7 objects) and the open-licence lychee (1 object, volume only) are descriptive.
- **Cells not assessed.** In G1 and G2 together only the kind single holds 5 families; solid (2 families), pieces (4 families) and pile (1 family) are printed and not assessed. The per-category table has 1 to 3 primary objects per category in G1 and G2; four of the six largest biases (Bagel, Peach, Green_Bean, Asparagus) are single objects.
- **G1 and G2 differ in how they were held out.** G1 is the 27 objects of the TEST scenes: their categories are TEST categories, none of them in the development universe, 13 of the 27 meshes are train or val pool meshes and 14 are held-out meshes. G2 is the 19 objects of MAIN's DEV scenes that are held-out pool meshes, with categories that were also outside the table. For G2 the volume side is not out-of-sample: all 19 G2 objects are among the 46 DEV items whose volume errors built the pipeline half-widths (`results/par_kcal/frozen/vol_logerr_dev.csv`), none of the 27 G1 objects is. The coverage at pipeline volume of G2 is therefore partly in-sample and that of G1 is not.
- **The primary line leaves out a third of the objects.** 15 of the 46 objects of G1 and G2 are `mass_suspect` (the dataset's own flag, not re-examined), among them every object of Bell Pepper, Cabbage, Cauliflower and Cucumber. The primary numbers do not describe those foods; the second line shows what they do (median mass error 10.4 [6.7, 32.7], mean 21.0, coverage 63.0 % [43.6, 80.6]).
- **One scoring.** The function, table, ranges, scorer and runner were run once on these objects; the second run is the same command and its outputs are byte-identical. No second look with changed code exists.
- **Simulation and dataset truth.** The volumes are the arm volumes of MAIN's simulated scenes, not real scans; the sheet weights and kcal are the MetaFood3D dataset's, the kcal truth is the FNDDS table, mesh volumes carry a photogrammetry error and weights are to 1 g (limits of sections 1 to 3 still hold). H3 is scored at capture T0 and rung B only; the SAM-mask lines are the second family of cells.
- **Container.** The input rows carry no container column; this track did not check whether any of the 47 scenes is a bowl scene and made no bowl-specific analysis.
- **Licence.** `results/par_kcal/heldout/` and `results/par_kcal/k5/` hold sheet weights and kcal of held-out MetaFood3D objects: check the licence terms before any push (the repository is public).

**Nothing was changed after the look.** No file of the function, the table, the ranges, the scorer, the runner or the independent check was edited after the run (the runner verified all 17 hashes of `FREEZE.json` at run time, and the working tree was clean before it); the new files are the runner's outputs, `results/par_kcal/k5/*`, `results/par_kcal/scripts/k5_doccheck.py` and this section. A later version is labelled as developed after the look at the weights of G1, G2 and G3 (section 4.5).

## 6. After the look: the density flag, the restored DEV scenes, and the pipeline as it runs

Written by worker K6 on 2026-12-05, from the files of `results/par_kcal/k6/`, after the held-out scoring of section 5 and amendment A3. **Everything in this section is after the look.** The scoring of section 5 has read the sheet weights of G1, G2 and G3, and these analyses are made with that knowledge: they are descriptive, nothing was tuned, nothing frozen was changed (the 17 files of `FREEZE.json` still have their frozen sha256), and no figure of this section replaces a figure of section 5 or an endpoint of 4.4. They are readings for the owner and for MAIN's new sealed set, not results of this track. The reading rule of amendment A3 holds throughout: a MASS figure is read on the line with all weighed objects next to the declared primary line (no `mass_suspect` object), and the text says which is which; a KCAL figure keeps the declared restriction first and shows the all-objects line second. Every table title carries the words "after the look". The sentences of the readings are generated from the cell files by `results/par_kcal/scripts/k6_build_section6.py`, so that each number is tied to its cell; `results/par_kcal/scripts/k6_doccheck.py` checks every number, every table block and that the rest of the document is unchanged.

### 6.1 What was run (after the look)

Everything in this subsection is after the look. **Commits.** Amendment A3 was appended to the end of this document verbatim, before any computation of this stage (`09d75d95`). The results and the scripts of this stage are in `c92b4d28`; this section is added by the commit that follows it. Nothing under `pipeline/foodscan/` and no frozen file was edited; the scorer and the other earlier modules are imported, not copied.

**Inputs.** Read-only exports from MAIN's branch `worktree-state-of-work-and-fixes` with plain `git show`, kept in the scratch folder: `results/voldial/test/dev_arm_volumes.csv` at commit `2ed70548ae8fb1349c4551c4301eb20ceaacf059`, sha256 `6d62e4b7757f5a93f6689f3549415dd5a79b430bf476a8baba305dfadf32e0a2`; `results/voldial/test/dev_added_arm_volumes.csv` at commit `77e7ce37747ff3c6d9c46624fef8e9d0cc79e7f5`, sha256 `3d75816bb716ed3c20c7f283dd28a66e1d685fca9b77a54956b7386f0e724d77`; `results/mf3d/arms/dev_items_for_par.csv` at commit `214762bd`, sha256 `c890a6ddf4c220a65368280d2b366a7d5e33754e5deb0881632ba9639492aeb7`. The sha256 of the reference-arm table is the one the brief named. The files of the scoring that the analyses read are those of `results/par_kcal/heldout/` (their sha256 equal `SHA256SUMS.txt` of the scoring). Truth: the 27 weighed development objects through the sanctioned loader of the earlier stages; the 19 held-out meshes of group G2 and the 46 objects of G1 and G2 through the files of the scoring; the `audit_flags` of the pool records of the 46 objects of G1 and G2 (no other pool record is kept). Not read: `test_arm_volumes.csv` (not needed), any other file of `results/mf3d/arms/`, any scene of the sealed range of section 0.3, any other held-out pool mesh.

**Statistics.** The scorer's own functions (`cell_stats`, `paired_cell`, `share_draws`, `coverage_stats`, `h1_cells`, `h3_cells`, `h4_true_volume` of `par_kcal_heldout.py`), imported: measures of 0.4, 95 % percentile bootstrap over whole families (families by SPLIT_v2.json), 10000 resamples, `numpy.random.default_rng(20261205)`, a fresh generator per cell, the draws of a cell shared by every line and both arms of a pair; the words BETTER, WORSE, DISAGREE and NO RESOLVABLE DIFFERENCE are those of stage K1, and a cell with fewer than 5 families is marked as not assessed.

**Commands** (through the wrapper, from the worktree): `run_py.sh script results/par_kcal/scripts/k6_a.py` (11.4 seconds), `k6_c.py` (58.2 seconds), `k6_b.py` (10.2 seconds), then `run_py.sh scripti results/par_kcal/scripts/k6_indep.py`, `k6_meta.py`, `k6_doccheck.py`. Outputs: `a_cells.csv`, `a_flags.csv`, `a_tables.md`; `b_items.csv`, `b_cells.csv`, `b_paired.csv`, `b_tables.md`; `c_items.csv`, `c_cells.csv`, `c_paired.csv`, `c_tables.md`; `gates.json`, `indep_check.txt`, `indep_tamper_test.txt`, `SHA256SUMS.txt`.

**Gates** (`gates.json`; all parts pass).
- Part (a): the first two populations reproduce the cells of the scoring: 140 H1 cells of `h1_cells.csv`, 384 H3 cells of `h3_cells.csv`, 48 paired lines of `h3_paired.csv` and 18 coverage cells of `h4_coverage.csv` (points and interval ends; largest scaled difference 3.8e-10, which is the 12-digit rounding of the item files of the scoring; no missing cell, no mismatch of a count or of a word). `mass_suspect` equals the union of the flags `atwater` and `cat_density` for 46 of 46 objects; among the 15 suspect objects 12 carry only `atwater`, 2 both and 1 only `cat_density`, as amendment A3 states.
- Part (b): on the objects of stage K3 (20 primary, 22 with the two of suspect weight) the C1 / T0 cells in modes dsh, d and s (volume, mass, kcal E0, kcal E1; both mask sources, both sensors) equal `results/par_kcal/k3/dev_cells.csv`: 80 cells, points and interval ends, largest scaled difference 1.0e-14.
- Part (c): the truth join gives 27 development objects, 19 held-out objects of G2 and 5 open-licence objects that are only counted; the true name equals the pool name for every row and the true volume equals the pool volume to 2.5e-12; the owner's arm C1 is joined for 51 of 51 scenes (none could not be joined); no arm missed an item (0 missed). The frozen shipped call (`foodscan.main._price` with the chain's name and the mass volume of the row) reproduces the chain's own mass for 452 of 452 rows with `derive_ok` 1 and a table-priced nutrition row (kcal for 452); the 7 rows outside the gate are the rows named `food` priced by the generic nutrition (BASE 6, CAP 1; LLM fallback 0, crash rows 0); the function in mode s fed with the chain's name and volume equals the chain's mass on 409 of 409 carve-path rows. The TEST-name guard would have refused the names `egg`, `tomato` (chain names on 8 rows); it is lifted by the scorer's own context manager with the validated `FREEZE.json`, which is allowed now that section 5 has read the TEST foods, and no truth is involved in pricing a name.
- Independent check: `results/par_kcal/scripts/k6_indep.py` (standard library only) recomputes every n, number of families, median, mean, 90th percentile and signed median of the cells files of the three parts from the item files, the points of the paired lines (the word is re-derived from the printed interval ends), the coverage counts and relations inside the item files: 35555 checks, 0 mismatches (`indep_check.txt`). A copy of the files with three item values changed gives 64 mismatches (`indep_tamper_test.txt`): the check can fail.

### 6.2 Part (a): the held-out mass with the density flag alone (after the look)

Everything in this subsection is after the look. Amendment A3 notes that `mass_suspect` is the union of two audit flags and that `atwater` questions the sheet's kcal, not its weight. This part re-reads the mass lines of the scoring on three populations side by side: the **declared primary** line (no `mass_suspect` object), **all weighed objects**, and **no cat_density flag** (only the objects with the density flag are left out; objects with the `atwater` flag alone are kept). H1 is the mass at true volume (the function equals the shipped rule S, since no held-out name has a row), by shipped kind and per group G1, G2 and together; H3 is the mass with the owner's arm C1 at T0, ground-truth masks, each sensor; H4 is the coverage of the 80 % mass range at true volume. The first two populations are the lines of section 5, recomputed (gate above).

#### Table A0, after the look: objects and families in each population

| group | population | n objects | n families | of them mass_suspect | of them with cat_density | of them atwater only |
|---|---|---|---|---|---|---|
| G1 | all weighed objects | 27 | 10 | 9 | 1 | 8 |
| G1 | declared primary (no mass_suspect) | 18 | 7 | 0 | 0 | 0 |
| G1 | no cat_density flag (atwater-only kept) | 26 | 10 | 8 | 0 | 8 |
| G2 | all weighed objects | 19 | 7 | 6 | 2 | 4 |
| G2 | declared primary (no mass_suspect) | 13 | 6 | 0 | 0 | 0 |
| G2 | no cat_density flag (atwater-only kept) | 17 | 7 | 4 | 0 | 4 |
| G1+G2 | all weighed objects | 46 | 16 | 15 | 3 | 12 |
| G1+G2 | declared primary (no mass_suspect) | 31 | 12 | 0 | 0 | 0 |
| G1+G2 | no cat_density flag (atwater-only kept) | 43 | 16 | 12 | 0 | 12 |

Flags of the 15 `mass_suspect` objects (read from the pool records of the 46 objects): only atwater 12, both 2, only cat_density 1; amendment A3 states 12, 2 and 1.  `mass_suspect` equals the union of the two flags for 46 of 46 objects.  Objects with the `cat_density` flag: 3; with the `atwater` flag: 14.  Another audit flag of the pool records, `fill` on 1 object, does not enter `mass_suspect` and is not used here.

#### Table A1, after the look: H1, mass at true volume (the function = the shipped rule S), all objects of the group

| group | population | n | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|---|
| G1 | all weighed objects | 27 | 10 | 8.4 [2.9, 32.4] | 14.5 [8.0, 22.2] | 35.0 [16.2, 38.7] | -7.4 [-22.2, 0.5] |
| G1 | declared primary (no mass_suspect) | 18 | 7 | 7.4 [1.7, 19.1] | 10.0 [5.2, 17.1] | 27.4 [10.2, 32.9] | -2.1 [-10.5, 1.4] |
| G1 | no cat_density flag (atwater-only kept) | 26 | 10 | 7.9 [2.9, 22.2] | 13.6 [7.8, 20.8] | 34.2 [15.4, 38.0] | -5.1 [-19.1, 0.7] |
| G2 | all weighed objects | 19 | 7 | 16.8 [6.7, 42.3] | 30.3 [19.8, 45.1] | 56.7 [36.2, 123.2] | -3.3 [-42.3, 6.5] |
| G2 | declared primary (no mass_suspect) | 13 | 6 | 11.4 [6.5, 32.6] | 21.1 [13.4, 31.3] | 47.2 [16.8, 76.8] | 1.2 [-32.6, 6.5] |
| G2 | no cat_density flag (atwater-only kept) | 17 | 7 | 14.2 [6.5, 42.3] | 24.6 [13.9, 36.0] | 50.7 [20.8, 66.7] | -9.8 [-42.3, 5.9] |
| G1+G2 | all weighed objects | 46 | 16 | 10.4 [6.7, 32.7] | 21.0 [13.9, 29.3] | 45.1 [33.7, 51.7] | -5.3 [-19.1, 1.6] |
| G1+G2 | declared primary (no mass_suspect) | 31 | 12 | 8.4 [5.5, 16.8] | 14.6 [8.6, 20.5] | 32.9 [16.1, 50.0] | -1.4 [-11.4, 2.1] |
| G1+G2 | no cat_density flag (atwater-only kept) | 43 | 16 | 10.2 [6.5, 32.4] | 18.0 [11.5, 25.0] | 42.0 [32.5, 50.0] | -7.4 [-19.1, 1.4] |

#### Table A2, after the look: H1, mass at true volume by shipped kind

| group | kind | population | n | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|---|---|
| G1 | pieces | all weighed objects | 12 | 5 | 32.7 [10.5, 35.0] | 24.7 [14.7, 33.2] | 36.9 [32.4, 40.9] | -25.8 [-35.0, 6.3] |
| G1 | pieces | declared primary (no mass_suspect) | 3 | 2 (not assessed (fewer than 5 families)) | 32.4 [25.8, 32.9] | 28.1 [25.8, 32.9] | 32.8 [32.4, 32.9] | -19.1 [-25.8, 32.9] |
| G1 | pieces | no cat_density flag (atwater-only kept) | 11 | 5 | 32.4 [10.5, 35.0] | 23.5 [14.7, 32.2] | 35.1 [32.4, 40.9] | -19.1 [-35.0, 6.3] |
| G1 | single | all weighed objects | 12 | 4 (not assessed (fewer than 5 families)) | 4.2 [1.4, 7.9] | 4.8 [2.1, 7.6] | 10.1 [5.1, 10.4] | -0.9 [-7.9, 1.4] |
| G1 | single | declared primary (no mass_suspect) | 12 | 4 (not assessed (fewer than 5 families)) | 4.2 [1.4, 7.9] | 4.8 [2.1, 7.6] | 10.1 [5.1, 10.4] | -0.9 [-7.9, 1.4] |
| G1 | single | no cat_density flag (atwater-only kept) | 12 | 4 (not assessed (fewer than 5 families)) | 4.2 [1.4, 7.9] | 4.8 [2.1, 7.6] | 10.1 [5.1, 10.4] | -0.9 [-7.9, 1.4] |
| G1 | solid | all weighed objects | 3 | 1 (not assessed (fewer than 5 families)) | 10.5 [10.5, 10.5] | 12.6 [12.6, 12.6] | 22.3 [22.3, 22.3] | -10.5 [-10.5, -10.5] |
| G1 | solid | declared primary (no mass_suspect) | 3 | 1 (not assessed (fewer than 5 families)) | 10.5 [10.5, 10.5] | 12.6 [12.6, 12.6] | 22.3 [22.3, 22.3] | -10.5 [-10.5, -10.5] |
| G1 | solid | no cat_density flag (atwater-only kept) | 3 | 1 (not assessed (fewer than 5 families)) | 10.5 [10.5, 10.5] | 12.6 [12.6, 12.6] | 22.3 [22.3, 22.3] | -10.5 [-10.5, -10.5] |
| G2 | pieces | all weighed objects | 5 | 2 (not assessed (fewer than 5 families)) | 48.0 [42.1, 48.0] | 44.9 [42.1, 46.8] | 51.0 [50.0, 51.7] | -48.0 [-48.0, -42.1] |
| G2 | pieces | declared primary (no mass_suspect) | 2 | 2 (not assessed (fewer than 5 families)) | 41.3 [32.6, 50.0] | 41.3 [32.6, 50.0] | 48.3 [32.6, 50.0] | -41.3 [-50.0, -32.6] |
| G2 | pieces | no cat_density flag (atwater-only kept) | 5 | 2 (not assessed (fewer than 5 families)) | 48.0 [42.1, 48.0] | 44.9 [42.1, 46.8] | 51.0 [50.0, 51.7] | -48.0 [-48.0, -42.1] |
| G2 | pile | all weighed objects | 1 | 1 (not assessed (fewer than 5 families)) | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | -16.8 [-16.8, -16.8] |
| G2 | pile | declared primary (no mass_suspect) | 1 | 1 (not assessed (fewer than 5 families)) | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | -16.8 [-16.8, -16.8] |
| G2 | pile | no cat_density flag (atwater-only kept) | 1 | 1 (not assessed (fewer than 5 families)) | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | -16.8 [-16.8, -16.8] |
| G2 | single | all weighed objects | 4 | 2 (not assessed (fewer than 5 families)) | 20.0 [18.8, 64.5] | 41.6 [18.8, 64.5] | 96.5 [34.3, 123.2] | 20.0 [15.5, 64.5] |
| G2 | single | declared primary (no mass_suspect) | 1 | 1 (not assessed (fewer than 5 families)) | 5.7 [5.7, 5.7] | 5.7 [5.7, 5.7] | 5.7 [5.7, 5.7] | 5.7 [5.7, 5.7] |
| G2 | single | no cat_density flag (atwater-only kept) | 2 | 2 (not assessed (fewer than 5 families)) | 4.5 [3.3, 5.7] | 4.5 [3.3, 5.7] | 5.5 [3.3, 5.7] | 1.2 [-3.3, 5.7] |
| G2 | solid | all weighed objects | 9 | 2 (not assessed (fewer than 5 families)) | 9.8 [6.6, 11.4] | 18.7 [11.8, 22.2] | 44.3 [14.2, 72.7] | 5.9 [-11.4, 6.6] |
| G2 | solid | declared primary (no mass_suspect) | 9 | 2 (not assessed (fewer than 5 families)) | 9.8 [6.6, 11.4] | 18.7 [11.8, 22.2] | 44.3 [14.2, 72.7] | 5.9 [-11.4, 6.6] |
| G2 | solid | no cat_density flag (atwater-only kept) | 9 | 2 (not assessed (fewer than 5 families)) | 9.8 [6.6, 11.4] | 18.7 [11.8, 22.2] | 44.3 [14.2, 72.7] | 5.9 [-11.4, 6.6] |
| G1+G2 | pieces | all weighed objects | 17 | 7 | 33.5 [14.4, 42.3] | 30.6 [20.4, 40.1] | 48.8 [35.5, 51.7] | -33.5 [-42.3, -14.4] |
| G1+G2 | pieces | declared primary (no mass_suspect) | 5 | 4 (not assessed (fewer than 5 families)) | 32.6 [32.4, 50.0] | 33.4 [26.8, 45.6] | 43.2 [32.6, 50.0] | -32.4 [-50.0, 32.9] |
| G1+G2 | pieces | no cat_density flag (atwater-only kept) | 16 | 7 | 33.2 [14.4, 42.3] | 30.2 [20.0, 40.3] | 49.0 [35.0, 51.7] | -33.0 [-42.3, -8.1] |
| G1+G2 | pile | all weighed objects | 1 | 1 (not assessed (fewer than 5 families)) | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | -16.8 [-16.8, -16.8] |
| G1+G2 | pile | declared primary (no mass_suspect) | 1 | 1 (not assessed (fewer than 5 families)) | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | -16.8 [-16.8, -16.8] |
| G1+G2 | pile | no cat_density flag (atwater-only kept) | 1 | 1 (not assessed (fewer than 5 families)) | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | -16.8 [-16.8, -16.8] |
| G1+G2 | single | all weighed objects | 16 | 6 | 5.6 [1.7, 8.4] | 14.0 [4.1, 32.3] | 22.3 [8.5, 123.2] | -0.2 [-7.4, 5.7] |
| G1+G2 | single | declared primary (no mass_suspect) | 13 | 5 | 5.5 [1.4, 7.4] | 4.8 [2.5, 7.2] | 9.9 [5.7, 10.4] | -0.4 [-7.4, 1.7] |
| G1+G2 | single | no cat_density flag (atwater-only kept) | 14 | 6 | 4.4 [1.6, 7.4] | 4.7 [2.6, 7.0] | 9.7 [5.7, 10.4] | -0.9 [-7.4, 1.6] |
| G1+G2 | solid | all weighed objects | 12 | 2 (not assessed (fewer than 5 families)) | 10.1 [6.7, 11.4] | 17.2 [11.8, 19.0] | 35.1 [14.2, 48.4] | 1.6 [-11.4, 5.9] |
| G1+G2 | solid | declared primary (no mass_suspect) | 12 | 2 (not assessed (fewer than 5 families)) | 10.1 [6.7, 11.4] | 17.2 [11.8, 19.0] | 35.1 [14.2, 48.4] | 1.6 [-11.4, 5.9] |
| G1+G2 | solid | no cat_density flag (atwater-only kept) | 12 | 2 (not assessed (fewer than 5 families)) | 10.1 [6.7, 11.4] | 17.2 [11.8, 19.0] | 35.1 [14.2, 48.4] | 1.6 [-11.4, 5.9] |

#### Table A3, after the look: H3, mass by the function fed with arm C1 (T0, rung B, ground-truth masks), each sensor

| group | sensor | population | n | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|---|---|
| G1 | ip | all weighed objects | 27 | 10 | 10.9 [4.7, 22.5] | 13.9 [9.2, 18.7] | 28.4 [21.2, 31.3] | -2.9 [-14.1, 7.2] |
| G1 | ip | declared primary (no mass_suspect) | 18 | 7 | 7.8 [4.3, 15.6] | 10.8 [6.2, 16.0] | 24.5 [12.1, 30.0] | -2.9 [-14.1, 3.6] |
| G1 | ip | no cat_density flag (atwater-only kept) | 26 | 10 | 10.8 [4.7, 19.1] | 13.5 [9.1, 18.2] | 28.5 [20.8, 31.5] | -1.6 [-12.5, 7.7] |
| G1 | v3b | all weighed objects | 27 | 10 | 16.0 [6.4, 20.5] | 14.9 [10.1, 19.4] | 27.6 [20.6, 32.3] | -3.6 [-18.7, 7.5] |
| G1 | v3b | declared primary (no mass_suspect) | 18 | 7 | 10.5 [6.3, 16.8] | 11.9 [7.1, 17.3] | 22.7 [12.3, 30.3] | -4.4 [-16.8, 6.4] |
| G1 | v3b | no cat_density flag (atwater-only kept) | 26 | 10 | 14.7 [6.4, 21.3] | 14.6 [10.0, 19.4] | 28.0 [20.6, 32.8] | -2.7 [-16.8, 8.6] |
| G2 | ip | all weighed objects | 19 | 7 | 27.5 [5.8, 43.2] | 39.7 [20.4, 55.0] | 81.4 [45.2, 154.9] | 1.5 [-33.7, 27.5] |
| G2 | ip | declared primary (no mass_suspect) | 13 | 6 | 18.5 [4.1, 39.7] | 31.5 [7.7, 46.8] | 63.4 [15.1, 136.7] | 6.7 [-26.7, 27.5] |
| G2 | ip | no cat_density flag (atwater-only kept) | 17 | 7 | 26.7 [4.1, 39.7] | 33.3 [11.2, 45.7] | 63.1 [23.2, 109.0] | -0.3 [-33.7, 18.5] |
| G2 | v3b | all weighed objects | 19 | 7 | 36.3 [12.7, 48.4] | 41.0 [24.3, 55.6] | 79.1 [48.4, 140.7] | -1.9 [-46.0, 18.1] |
| G2 | v3b | declared primary (no mass_suspect) | 13 | 6 | 18.1 [11.4, 48.4] | 34.8 [16.2, 46.8] | 51.6 [43.5, 133.2] | 11.1 [-48.4, 18.1] |
| G2 | v3b | no cat_density flag (atwater-only kept) | 17 | 7 | 36.3 [11.2, 48.4] | 36.1 [17.4, 46.9] | 60.5 [45.9, 106.1] | -3.4 [-48.4, 15.8] |
| G1+G2 | ip | all weighed objects | 46 | 16 | 16.6 [6.7, 26.7] | 24.6 [14.0, 34.1] | 53.1 [27.7, 67.6] | -0.3 [-14.1, 13.5] |
| G1+G2 | ip | declared primary (no mass_suspect) | 31 | 12 | 14.1 [4.4, 18.5] | 19.5 [7.9, 29.9] | 39.7 [15.6, 67.6] | -0.3 [-10.7, 17.8] |
| G1+G2 | ip | no cat_density flag (atwater-only kept) | 43 | 16 | 15.6 [4.8, 25.8] | 21.4 [11.0, 29.9] | 45.4 [26.8, 60.1] | -0.4 [-14.1, 9.3] |
| G1+G2 | v3b | all weighed objects | 46 | 16 | 17.3 [11.4, 24.2] | 25.7 [16.3, 34.4] | 50.4 [29.2, 65.5] | -2.6 [-18.7, 10.1] |
| G1+G2 | v3b | declared primary (no mass_suspect) | 31 | 12 | 14.2 [8.6, 19.6] | 21.5 [11.1, 30.2] | 45.9 [19.6, 52.3] | -3.4 [-16.4, 10.5] |
| G1+G2 | v3b | no cat_density flag (atwater-only kept) | 43 | 16 | 16.4 [11.1, 23.5] | 23.1 [14.0, 30.8] | 47.9 [26.1, 57.1] | -3.4 [-19.1, 8.9] |

#### Table A4, after the look: H4, coverage of the 80 % mass range at true volume (half-width of the shipped rule)

| group | population | n | n fam | covered | share % [95% CI] | h |
|---|---|---|---|---|---|---|
| G1 | all weighed objects | 27 | 10 | 19 of 27 | 70.4 [45.8, 90.0] | 0.260 |
| G1 | declared primary (no mass_suspect) | 18 | 7 | 15 of 18 | 83.3 [62.5, 95.2] | 0.260 |
| G1 | no cat_density flag (atwater-only kept) | 26 | 10 | 19 of 26 | 73.1 [50.0, 90.0] | 0.260 |
| G2 | all weighed objects | 19 | 7 | 10 of 19 | 52.6 [21.4, 77.8] | 0.260 |
| G2 | declared primary (no mass_suspect) | 13 | 6 | 9 of 13 | 69.2 [33.3, 91.7] | 0.260 |
| G2 | no cat_density flag (atwater-only kept) | 17 | 7 | 10 of 17 | 58.8 [25.0, 88.9] | 0.260 |
| G1+G2 | all weighed objects | 46 | 16 | 29 of 46 | 63.0 [43.6, 80.6] | 0.260 |
| G1+G2 | declared primary (no mass_suspect) | 31 | 12 | 24 of 31 | 77.4 [61.1, 92.9] | 0.260 |
| G1+G2 | no cat_density flag (atwater-only kept) | 43 | 16 | 29 of 43 | 67.4 [47.7, 85.5] | 0.260 |

#### Table A5, after the look: the objects the declared restriction removes (mass at true volume, the function = S)

Flags: A = atwater, C = cat_density.  d true and d S are densities in g/mL.

| group | category | object | flags | kind | d true | d S | mass APE | mass signed |
|---|---|---|---|---|---|---|---|---|
| G1 | Bell Pepper | metafood3d_Bell Pepper_new_bell_pepper_2 | A | pieces | 0.614 | 0.630 | 2.7 | 2.7 |
| G1 | Bell Pepper | metafood3d_Bell Pepper_new_bell_pepper_3 | A | pieces | 0.947 | 0.630 | 33.5 | -33.5 |
| G1 | Bell Pepper | metafood3d_Bell Pepper_new_bell_pepper_5 | A | pieces | 1.067 | 0.630 | 40.9 | -40.9 |
| G1 | Cabbage | metafood3d_Cabbage_cabbage_1 | A | pieces | 0.595 | 0.634 | 6.6 | 6.6 |
| G1 | Cabbage | metafood3d_Cabbage_cabbage_2 | A | pieces | 0.740 | 0.634 | 14.4 | -14.4 |
| G1 | Cabbage | metafood3d_Cabbage_cabbage_3 | A | pieces | 0.597 | 0.634 | 6.3 | 6.3 |
| G1 | Cauliflower | metafood3d_Cauliflower_new_cauliflower_3 | A + C | pieces | 0.833 | 0.524 | 37.1 | -37.1 |
| G1 | Cauliflower | metafood3d_Cauliflower_new_cauliflower_4 | A | pieces | 0.807 | 0.524 | 35.1 | -35.1 |
| G1 | Cauliflower | metafood3d_Cauliflower_new_cauliflower_5 | A | pieces | 0.806 | 0.524 | 35.0 | -35.0 |
| G2 | Asparagus | metafood3d_Asparagus_new_asparagus_2 | A | pieces | 1.093 | 0.528 | 51.7 | -51.7 |
| G2 | Cucumber | metafood3d_Cucumber_new_cucumber_2 | A | single | 1.034 | 1.000 | 3.3 | -3.3 |
| G2 | Cucumber | metafood3d_Cucumber_new_cucumber_5 | A + C | single | 0.745 | 1.000 | 34.3 | 34.3 |
| G2 | Green_Bean | metafood3d_Green_Bean_new_green_bean_1 | A | pieces | 0.915 | 0.528 | 42.3 | -42.3 |
| G2 | Green_Bean | metafood3d_Green_Bean_new_green_bean_2 | A | pieces | 1.015 | 0.528 | 48.0 | -48.0 |
| G2 | Peach | metafood3d_Peach_new_peach_5 | C | single | 0.448 | 1.000 | 123.2 | 123.2 |

The 15 objects together: median APE 35.0, median signed error -33.5; 10 of 15 have a negative signed error (the shipped rule's mass is too low); shipped kinds: pieces 12, single 3.  In categories: atwater only: Asparagus 1, Bell Pepper 3, Cabbage 3, Cauliflower 2, Cucumber 1, Green_Bean 2; with the cat_density flag: Cauliflower 1, Cucumber 1, Peach 1.

#### Reading of part (a), after the look

Mass at true volume, G1 and G2 together, median APE: on all weighed objects 10.4 [6.7, 32.7] (46 objects in 16 families); on the declared primary line 8.4 [5.5, 16.8] (31 objects in 12 families), which is endpoint P1 of section 5; with only the cat_density objects left out 10.2 [6.5, 32.4] (43 objects in 16 families). The point estimate rises from the primary line to the third line by 1.9 points when the 12 objects that carry `atwater` alone are put back (Asparagus 1, Bell Pepper 3, Cabbage 3, Cauliflower 2, Cucumber 1, Green_Bean 2), and by a further 0.2 points when the 3 cat_density objects (Cauliflower 1, Cucumber 1, Peach 1) follow. The lower ends of the intervals are 5.5, 6.5 and 6.7 and the upper ends 16.8, 32.4 and 32.7: the lines that keep the `atwater`-only objects have a much higher upper end. By group: G1 8.4 [2.9, 32.4] on all weighed objects against 7.4 [1.7, 19.1] on the primary line and 7.9 [2.9, 22.2] on the third line (27, 18 and 26 objects); G2 16.8 [6.7, 42.3] against 11.4 [6.5, 32.6] and 14.2 [6.5, 42.3] (19, 13 and 17 objects).

The flag acts through the shipped kind. Of the 15 objects the declared restriction removes, 12 are of kind pieces and 3 of kind single; 10 of the 15 have a negative signed error, the shipped rule's mass being too low (Table A5). The shipped rule's median error at true volume is 33.5 [14.4, 42.3] for the kind pieces on all weighed objects (17 objects in 7 families; the primary line keeps 5 of these 17 objects, 32.6 [32.4, 50.0], not assessed), 5.6 [1.7, 8.4] for the kind single (16 objects; 5.5 [1.4, 7.4] on the primary line) and 10.1 [6.7, 11.4] for the kind solid (12 objects in 2 families, not assessed, unchanged by any restriction). The median of a kind hardly changes between the declared primary line and the line with all weighed objects (pieces 32.6 against 33.5, single 5.5 against 5.6), but the mix of kinds does: the declared primary line holds 5 objects of kind pieces among 31, the line with all weighed objects 17 among 46. The difference between the lines is therefore mainly a difference in the share of the kind pieces, on which the shipped rule is far from the sheet weights; P1 should be read next to the other two lines.

Coverage of the 80 % mass range at true volume (half-width of the shipped rule, 0.260): all weighed objects 63.0 % [43.6, 80.6] (29 of 46), the declared primary line 77.4 % [61.1, 92.9] (24 of 31) (endpoint P3), no cat_density flag 67.4 % [47.7, 85.5] (29 of 43). The planner's expectation for P3 was 65 to 90 % (4.4): the declared line and the third line lie inside, the line with all weighed objects below 65 %.

With the owner's arm C1 at T0 and ground-truth masks the median mass error of the function, G1 and G2 together, is at sensor ip 16.6 [6.7, 26.7] on all weighed objects, 14.1 [4.4, 18.5] on the declared primary line and 15.6 [4.8, 25.8] on the third line; at sensor v3b 17.3 [11.4, 24.2], 14.2 [8.6, 19.6] and 16.4 [11.1, 23.5] (the same order as at true volume: the declared line lowest, all weighed objects highest). What the flag changes, in plain words: the figure of P1 is the figure of the lowest of the three lines; with the twelve objects whose weights the `atwater` flag does not question put back, the shipped rule's median error at true volume and the share of true masses inside its range are worse, and the intervals are wider; the cat_density objects, three of 46, move the figures little.

### 6.3 Part (b): the development table with the five restored DEV scenes (after the look)

Everything in this subsection is after the look. Stage K3 measured the function on the 22 weighed development objects that had a scored round-1 row; MAIN restored five more DEV scenes after round 1 (kiwi, mango, melons, onion, strawberry: development objects of the table, not held out; section 4.5 asked for a separate labelled re-run). This part adds them, with the volume taken from the arm columns of MAIN's files `dev_arm_volumes.csv` and `dev_added_arm_volumes.csv` (rung B, capture T0, arms C1, C2 and R0). The population is the 27 weighed development objects that are pool meshes of split train or val (24 primary, 3 `mass_suspect`; 1 without a sheet kcal value), each priced with a table built without itself; ground-truth masks are the primary mask source, the chain's SAM masks the second (the SAM tables are in `b_tables.md`). The function is fed the arm's volume in modes dsh, d and s on C1, mode dsh on C2 and mode s on R0 ("the shipped rule on the shipped gate's volume"); the paired comparison is the function in mode dsh on C1 minus mode s on R0, for mass and for kcal E0, with two extra pairs that are not in the brief.

#### Table B0, after the look: the population

| what | count |
|---|---|
| weighed DEV objects, pool meshes of split train or val | 27 |
| of them declared primary (no mass_suspect) | 24 |
| of them mass_suspect | 3 |
| objects of stage K3 (primary / with the two of suspect weight) | 20 / 22 |
| objects of the five restored scenes | 5 |
| families (all 27 / primary) | 12 / 11 |
| objects without a sheet kcal value | 1 |
| item rows (all masks, sensors) | 108 |
| item rows by masks and sensor | gt|ip: 27, gt|v3b: 27, sam|ip: 27, sam|v3b: 27 |
| item rows priced from a table row on C1 in mode dsh | 108 |

#### Table B1.1, after the look: volume and mass, masks gt (ground-truth masks, the primary source), sensor ip; both lines: all weighed objects and declared primary

| line | population | n | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|---|
| volume, C1 (owner's primary arm) | all weighed objects | 27 | 12 | 5.6 [2.4, 21.3] | 12.3 [6.3, 20.1] | 36.0 [15.6, 42.0] | 2.4 [-1.6, 21.3] |
| volume, C1 (owner's primary arm) | declared primary (no mass_suspect) | 24 | 11 | 5.6 [2.4, 17.0] | 11.0 [4.8, 19.4] | 35.1 [7.2, 38.0] | 1.9 [-1.6, 16.5] |
| volume, C2 (plane closing) | all weighed objects | 27 | 12 | 7.0 [2.4, 18.5] | 11.8 [6.7, 18.5] | 32.1 [15.1, 38.1] | 0.6 [-5.6, 18.5] |
| volume, C2 (plane closing) | declared primary (no mass_suspect) | 24 | 11 | 6.2 [2.1, 17.5] | 10.6 [4.9, 17.8] | 30.3 [9.1, 34.8] | -0.3 [-6.1, 14.7] |
| volume, R0 (shipped gate) | all weighed objects | 27 | 12 | 15.9 [10.5, 30.0] | 20.1 [12.6, 29.9] | 48.8 [18.6, 56.1] | 15.9 [10.5, 30.0] |
| volume, R0 (shipped gate) | declared primary (no mass_suspect) | 24 | 11 | 14.2 [10.1, 27.3] | 18.4 [10.9, 29.0] | 47.8 [16.6, 53.6] | 14.2 [9.4, 27.3] |
| mass: function dsh on C1 | all weighed objects | 27 | 12 | 13.5 [6.4, 24.0] | 23.1 [13.0, 38.8] | 47.9 [23.8, 135.9] | 5.4 [-6.0, 20.5] |
| mass: function dsh on C1 | declared primary (no mass_suspect) | 24 | 11 | 11.3 [5.8, 22.3] | 16.0 [9.3, 24.1] | 33.6 [14.5, 57.7] | 0.2 [-7.3, 20.5] |
| mass: function d on C1 | all weighed objects | 27 | 12 | 11.1 [5.6, 26.9] | 23.5 [12.5, 39.9] | 52.4 [26.9, 136.8] | 5.6 [-1.0, 20.1] |
| mass: function d on C1 | declared primary (no mass_suspect) | 24 | 11 | 10.1 [5.1, 21.7] | 16.1 [8.5, 25.3] | 31.9 [17.4, 69.3] | 3.6 [-5.8, 19.0] |
| mass: function s on C1 | all weighed objects | 27 | 12 | 22.7 [7.5, 38.2] | 27.8 [16.9, 43.3] | 45.4 [34.4, 136.7] | -5.9 [-18.4, 33.8] |
| mass: function s on C1 | declared primary (no mass_suspect) | 24 | 11 | 21.8 [6.0, 33.8] | 22.6 [14.3, 31.1] | 44.4 [30.3, 47.6] | -6.9 [-24.9, 20.7] |
| mass: function dsh on C2 | all weighed objects | 27 | 12 | 11.7 [7.9, 26.9] | 22.1 [13.0, 36.4] | 42.9 [23.9, 126.6] | 1.7 [-7.9, 17.6] |
| mass: function dsh on C2 | declared primary (no mass_suspect) | 24 | 11 | 11.5 [7.6, 17.6] | 15.6 [9.8, 22.6] | 33.2 [14.4, 54.2] | -3.7 [-9.4, 15.0] |
| mass: the shipped rule on the shipped gate's volume (mode s on R0) | all weighed objects | 27 | 12 | 18.7 [11.9, 44.1] | 30.9 [17.7, 50.8] | 59.6 [31.6, 167.4] | 5.2 [-12.1, 44.1] |
| mass: the shipped rule on the shipped gate's volume (mode s on R0) | declared primary (no mass_suspect) | 24 | 11 | 18.6 [8.7, 41.2] | 23.8 [13.8, 35.9] | 56.8 [25.1, 62.4] | -0.3 [-18.0, 31.4] |

#### Table B2.1, after the look: kcal, masks gt (ground-truth masks, the primary source), sensor ip; the declared primary line first, all weighed objects second

| line | population | n | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|---|
| kcal E0: function dsh on C1 | declared primary (no mass_suspect) | 23 | 11 | 15.9 [10.6, 19.7] | 16.9 [11.5, 23.9] | 31.7 [19.6, 57.7] | 0.2 [-16.9, 13.3] |
| kcal E0: function dsh on C1 | all weighed objects | 26 | 12 | 16.3 [10.6, 19.9] | 24.0 [14.5, 40.0] | 49.5 [20.6, 143.0] | 1.6 [-15.3, 15.0] |
| kcal E0: function d on C1 | declared primary (no mass_suspect) | 23 | 11 | 13.5 [8.6, 20.1] | 16.4 [10.6, 25.0] | 29.7 [18.1, 69.3] | 2.2 [-8.3, 12.8] |
| kcal E0: function d on C1 | all weighed objects | 26 | 12 | 13.6 [8.6, 20.2] | 23.9 [13.6, 40.8] | 55.2 [19.8, 142.7] | 4.6 [-7.5, 13.7] |
| kcal E0: function s on C1 | declared primary (no mass_suspect) | 23 | 11 | 21.7 [19.8, 36.3] | 25.4 [19.2, 31.1] | 42.2 [31.5, 44.7] | -19.8 [-29.7, 17.2] |
| kcal E0: function s on C1 | all weighed objects | 26 | 12 | 22.9 [19.8, 36.5] | 30.3 [20.7, 45.1] | 42.4 [36.8, 147.5] | -11.6 [-24.0, 19.5] |
| kcal E0: function dsh on C2 | declared primary (no mass_suspect) | 23 | 11 | 14.4 [8.1, 21.3] | 16.4 [11.2, 23.1] | 33.6 [21.4, 54.2] | -3.0 [-18.9, 8.3] |
| kcal E0: function dsh on C2 | all weighed objects | 26 | 12 | 15.1 [8.1, 21.5] | 22.8 [14.0, 37.5] | 44.7 [21.9, 133.2] | -2.0 [-17.1, 9.8] |
| kcal E0: the shipped rule on the shipped gate's volume (mode s on R0) | declared primary (no mass_suspect) | 23 | 11 | 25.6 [15.0, 34.3] | 25.9 [18.4, 33.6] | 41.0 [34.3, 62.4] | -11.8 [-22.9, 34.0] |
| kcal E0: the shipped rule on the shipped gate's volume (mode s on R0) | all weighed objects | 26 | 12 | 28.1 [15.0, 35.7] | 32.9 [21.4, 51.9] | 52.6 [36.8, 180.5] | 0.2 [-20.7, 34.0] |
| kcal E1: function dsh on C1 | declared primary (no mass_suspect) | 23 | 11 | 13.5 [6.7, 32.0] | 20.0 [11.7, 29.9] | 44.2 [23.1, 57.7] | 5.4 [-7.3, 32.0] |
| kcal E1: function dsh on C1 | all weighed objects | 26 | 12 | 13.8 [9.1, 33.9] | 26.9 [16.0, 43.4] | 55.4 [32.7, 143.0] | 7.9 [-6.0, 32.9] |
| kcal E1: function d on C1 | declared primary (no mass_suspect) | 23 | 11 | 14.4 [5.8, 30.5] | 20.1 [11.2, 30.9] | 42.8 [24.4, 69.3] | 9.0 [0.2, 30.4] |
| kcal E1: function d on C1 | all weighed objects | 26 | 12 | 16.7 [6.0, 32.4] | 27.4 [15.6, 44.7] | 60.7 [30.7, 142.7] | 10.9 [1.2, 31.4] |
| kcal E1: function s on C1 | declared primary (no mass_suspect) | 23 | 11 | 30.2 [12.6, 42.4] | 27.7 [18.5, 36.4] | 47.6 [36.1, 55.7] | -9.9 [-25.0, 42.4] |
| kcal E1: function s on C1 | all weighed objects | 26 | 12 | 30.2 [12.3, 42.4] | 32.5 [21.5, 48.5] | 49.0 [41.8, 148.5] | -5.9 [-20.3, 42.4] |
| kcal E1: function dsh on C2 | declared primary (no mass_suspect) | 23 | 11 | 13.7 [8.4, 30.7] | 18.9 [11.7, 27.4] | 37.9 [21.6, 54.2] | 1.7 [-9.4, 27.7] |
| kcal E1: function dsh on C2 | all weighed objects | 26 | 12 | 13.9 [8.9, 32.6] | 25.2 [15.3, 40.3] | 51.2 [30.9, 133.2] | 5.9 [-7.8, 29.3] |
| kcal E1: the shipped rule on the shipped gate's volume (mode s on R0) | declared primary (no mass_suspect) | 23 | 11 | 24.0 [11.9, 52.3] | 28.7 [15.9, 43.3] | 62.1 [33.6, 71.8] | -0.6 [-17.3, 52.3] |
| kcal E1: the shipped rule on the shipped gate's volume (mode s on R0) | all weighed objects | 26 | 12 | 24.6 [13.9, 52.9] | 35.6 [20.6, 56.7] | 66.9 [44.5, 181.4] | 1.4 [-12.4, 52.9] |

#### Table B1.2, after the look: volume and mass, masks gt (ground-truth masks, the primary source), sensor v3b; both lines: all weighed objects and declared primary

| line | population | n | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|---|
| volume, C1 (owner's primary arm) | all weighed objects | 27 | 12 | 5.9 [2.8, 9.9] | 10.5 [5.9, 16.7] | 33.1 [9.1, 42.0] | -0.7 [-3.7, 6.4] |
| volume, C1 (owner's primary arm) | declared primary (no mass_suspect) | 24 | 11 | 5.5 [2.3, 9.9] | 9.7 [4.8, 16.4] | 28.1 [8.2, 42.1] | 0.1 [-3.7, 7.1] |
| volume, C2 (plane closing) | all weighed objects | 27 | 12 | 6.6 [3.7, 11.1] | 10.5 [6.1, 16.2] | 31.1 [11.0, 38.8] | -3.0 [-4.7, 6.6] |
| volume, C2 (plane closing) | declared primary (no mass_suspect) | 24 | 11 | 5.6 [3.0, 11.1] | 9.7 [5.1, 15.8] | 27.6 [8.4, 39.3] | -2.5 [-4.7, 6.6] |
| volume, R0 (shipped gate) | all weighed objects | 27 | 12 | 10.4 [8.4, 15.7] | 15.7 [10.6, 23.2] | 39.4 [16.7, 60.4] | 9.4 [4.8, 15.7] |
| volume, R0 (shipped gate) | declared primary (no mass_suspect) | 24 | 11 | 10.5 [8.7, 16.2] | 15.4 [10.4, 23.4] | 29.7 [16.4, 62.7] | 9.8 [6.0, 15.7] |
| mass: function dsh on C1 | all weighed objects | 27 | 12 | 14.4 [8.0, 21.7] | 21.5 [12.9, 34.8] | 54.5 [21.0, 113.1] | 0.7 [-10.7, 11.5] |
| mass: function dsh on C1 | declared primary (no mass_suspect) | 24 | 11 | 13.2 [6.5, 21.7] | 15.7 [9.7, 23.6] | 26.5 [19.2, 63.5] | 0.0 [-14.6, 9.3] |
| mass: function d on C1 | all weighed objects | 27 | 12 | 10.8 [7.5, 19.6] | 21.1 [12.0, 35.3] | 59.2 [19.2, 114.1] | 1.9 [-5.9, 13.0] |
| mass: function d on C1 | declared primary (no mass_suspect) | 24 | 11 | 9.7 [5.7, 19.6] | 14.8 [8.4, 24.2] | 25.9 [16.7, 75.5] | 1.6 [-5.9, 8.7] |
| mass: function s on C1 | all weighed objects | 27 | 12 | 25.0 [11.2, 35.2] | 26.6 [17.1, 39.6] | 43.1 [36.0, 115.4] | -7.2 [-24.0, 18.4] |
| mass: function s on C1 | declared primary (no mass_suspect) | 24 | 11 | 24.0 [7.2, 35.2] | 22.6 [14.7, 30.6] | 40.1 [35.7, 49.7] | -7.7 [-29.7, 14.8] |
| mass: function dsh on C2 | all weighed objects | 27 | 12 | 13.7 [8.3, 19.5] | 20.6 [12.7, 33.0] | 49.2 [20.1, 105.9] | -2.2 [-12.2, 9.2] |
| mass: function dsh on C2 | declared primary (no mass_suspect) | 24 | 11 | 12.5 [5.6, 17.8] | 15.2 [9.7, 22.3] | 26.2 [19.5, 60.3] | -2.7 [-13.7, 8.4] |
| mass: the shipped rule on the shipped gate's volume (mode s on R0) | all weighed objects | 27 | 12 | 23.5 [10.2, 36.5] | 29.4 [19.0, 45.3] | 49.5 [40.3, 140.7] | 3.7 [-22.8, 20.3] |
| mass: the shipped rule on the shipped gate's volume (mode s on R0) | declared primary (no mass_suspect) | 24 | 11 | 22.6 [10.2, 31.2] | 24.3 [16.6, 33.3] | 41.9 [36.4, 72.1] | 2.7 [-23.8, 20.3] |

#### Table B2.2, after the look: kcal, masks gt (ground-truth masks, the primary source), sensor v3b; the declared primary line first, all weighed objects second

| line | population | n | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|---|
| kcal E0: function dsh on C1 | declared primary (no mass_suspect) | 23 | 11 | 15.4 [8.3, 22.3] | 17.9 [11.9, 26.1] | 29.9 [23.5, 63.5] | -5.0 [-19.1, 8.3] |
| kcal E0: function dsh on C1 | all weighed objects | 26 | 12 | 15.8 [10.4, 22.7] | 23.9 [15.2, 37.5] | 56.0 [26.1, 118.5] | -3.7 [-15.4, 12.8] |
| kcal E0: function d on C1 | declared primary (no mass_suspect) | 23 | 11 | 14.8 [8.8, 19.6] | 17.3 [11.3, 26.4] | 27.4 [18.4, 75.5] | -2.1 [-14.1, 10.1] |
| kcal E0: function d on C1 | all weighed objects | 26 | 12 | 14.9 [9.1, 19.6] | 23.7 [14.9, 37.9] | 61.9 [23.0, 118.3] | -1.8 [-14.1, 13.2] |
| kcal E0: function s on C1 | declared primary (no mass_suspect) | 23 | 11 | 23.8 [14.7, 40.1] | 25.7 [18.5, 33.6] | 43.7 [32.2, 49.7] | -14.0 [-35.4, 10.7] |
| kcal E0: function s on C1 | all weighed objects | 26 | 12 | 24.4 [15.5, 40.1] | 29.6 [20.5, 42.5] | 45.7 [37.6, 123.6] | -13.5 [-30.7, 15.7] |
| kcal E0: function dsh on C2 | declared primary (no mass_suspect) | 23 | 11 | 16.6 [8.0, 24.0] | 17.5 [11.9, 24.9] | 29.6 [21.7, 60.3] | -5.5 [-19.4, 6.4] |
| kcal E0: function dsh on C2 | all weighed objects | 26 | 12 | 17.1 [9.8, 24.4] | 23.0 [15.0, 35.7] | 51.0 [26.8, 111.0] | -5.5 [-17.5, 9.8] |
| kcal E0: the shipped rule on the shipped gate's volume (mode s on R0) | declared primary (no mass_suspect) | 23 | 11 | 23.9 [8.7, 38.0] | 25.6 [16.6, 35.8] | 46.1 [39.8, 72.1] | -6.0 [-30.4, 11.4] |
| kcal E0: the shipped rule on the shipped gate's volume (mode s on R0) | all weighed objects | 26 | 12 | 27.1 [11.0, 39.8] | 30.9 [19.4, 47.3] | 51.6 [43.4, 149.2] | -3.8 [-25.1, 21.3] |
| kcal E1: function dsh on C1 | declared primary (no mass_suspect) | 23 | 11 | 15.3 [6.5, 24.3] | 19.8 [11.8, 30.6] | 49.0 [20.4, 63.5] | 1.7 [-14.6, 14.8] |
| kcal E1: function dsh on C1 | all weighed objects | 26 | 12 | 15.4 [10.3, 30.2] | 25.4 [15.5, 40.1] | 60.9 [26.6, 118.5] | 2.1 [-10.7, 26.6] |
| kcal E1: function d on C1 | declared primary (no mass_suspect) | 23 | 11 | 13.0 [4.9, 22.4] | 19.0 [10.4, 30.9] | 48.1 [18.5, 75.5] | 3.4 [-5.9, 19.1] |
| kcal E1: function d on C1 | all weighed objects | 26 | 12 | 13.6 [6.9, 28.1] | 25.0 [14.6, 40.6] | 66.4 [25.1, 118.3] | 3.6 [-5.9, 25.1] |
| kcal E1: function s on C1 | declared primary (no mass_suspect) | 23 | 11 | 27.0 [13.5, 39.2] | 27.8 [18.7, 37.0] | 49.3 [38.3, 61.0] | -9.2 [-29.9, 27.0] |
| kcal E1: function s on C1 | all weighed objects | 26 | 12 | 29.6 [13.5, 38.5] | 31.3 [21.1, 44.7] | 52.0 [38.8, 124.8] | -7.7 [-24.0, 32.3] |
| kcal E1: function dsh on C2 | declared primary (no mass_suspect) | 23 | 11 | 14.2 [7.6, 25.0] | 18.8 [11.6, 28.3] | 43.0 [19.9, 60.3] | -1.7 [-13.7, 14.2] |
| kcal E1: function dsh on C2 | all weighed objects | 26 | 12 | 15.6 [8.3, 30.2] | 24.0 [15.0, 37.7] | 56.5 [26.0, 111.0] | -1.3 [-12.2, 25.3] |
| kcal E1: the shipped rule on the shipped gate's volume (mode s on R0) | declared primary (no mass_suspect) | 23 | 11 | 24.0 [11.8, 41.4] | 29.6 [19.1, 43.4] | 69.0 [41.1, 78.8] | 0.7 [-23.8, 27.8] |
| kcal E1: the shipped rule on the shipped gate's volume (mode s on R0) | all weighed objects | 26 | 12 | 25.9 [11.8, 43.4] | 34.3 [21.8, 51.9] | 73.1 [42.1, 149.9] | 1.9 [-21.6, 35.0] |

#### Table B3.1, after the look: paired, masks gt (ground-truth masks, the primary source); negative = the first has the lower error

M1 / M2: the function in mode dsh on C1 minus mode s on R0 (the shipped rule on the shipped gate's volume), mass / kcal E0.  Extras, not in the brief: X1 / X2 = mode s on C1 minus mode s on R0 (the volume arm alone); X3 / X4 = mode dsh minus mode s on C1 (the measured rows alone).  Words as in stage K1.  Mass pairs: all weighed objects first, then declared primary; kcal pairs: declared primary first.

| sensor | pair | quantity | population | n | n fam | median APE A | median APE B | diff of medians [CI] | median of diffs [CI] | word |
|---|---|---|---|---|---|---|---|---|---|---|
| ip | M1 | mass | all weighed objects | 27 | 12 | 13.5 | 18.7 | -5.2 [-20.3, 1.8] | -8.5 [-16.7, -0.7] | NO RESOLVABLE DIFFERENCE |
| ip | M1 | mass | declared primary (no mass_suspect) | 24 | 11 | 11.3 | 18.6 | -7.2 [-18.9, 2.3] | -8.7 [-16.7, 0.0] | NO RESOLVABLE DIFFERENCE |
| ip | M2 | kcal E0 | declared primary (no mass_suspect) | 23 | 11 | 15.9 | 25.6 | -9.8 [-19.0, 2.5] | -10.0 [-17.5, -2.6] | NO RESOLVABLE DIFFERENCE |
| ip | M2 | kcal E0 | all weighed objects | 26 | 12 | 16.3 | 28.1 | -11.8 [-19.6, 2.0] | -9.6 [-17.5, -4.1] | NO RESOLVABLE DIFFERENCE |
| ip | X1 | mass | all weighed objects | 27 | 12 | 22.7 | 18.7 | 4.0 [-10.3, 10.2] | -0.8 [-10.7, 4.9] | DISAGREE |
| ip | X1 | mass | declared primary (no mass_suspect) | 24 | 11 | 21.8 | 18.6 | 3.2 [-10.7, 10.4] | 2.6 [-10.7, 5.0] | NO RESOLVABLE DIFFERENCE |
| ip | X2 | kcal E0 | declared primary (no mass_suspect) | 23 | 11 | 21.7 | 25.6 | -4.0 [-12.8, 7.4] | 3.8 [-9.8, 4.8] | DISAGREE |
| ip | X2 | kcal E0 | all weighed objects | 26 | 12 | 22.9 | 28.1 | -5.2 [-12.8, 7.9] | 3.3 [-9.9, 4.5] | DISAGREE |
| ip | X3 | mass | all weighed objects | 27 | 12 | 13.5 | 22.7 | -9.2 [-21.1, 1.7] | -7.7 [-13.5, 0.1] | NO RESOLVABLE DIFFERENCE |
| ip | X3 | mass | declared primary (no mass_suspect) | 24 | 11 | 11.3 | 21.8 | -10.5 [-21.2, 1.7] | -9.0 [-14.2, -0.1] | NO RESOLVABLE DIFFERENCE |
| ip | X4 | kcal E0 | declared primary (no mass_suspect) | 23 | 11 | 15.9 | 21.7 | -5.8 [-19.4, -1.1] | -11.6 [-18.1, -0.7] | BETTER |
| ip | X4 | kcal E0 | all weighed objects | 26 | 12 | 16.3 | 22.9 | -6.6 [-19.4, -1.1] | -9.6 [-15.0, -0.2] | BETTER |
| v3b | M1 | mass | all weighed objects | 27 | 12 | 14.4 | 23.5 | -9.1 [-16.6, -0.1] | -9.3 [-14.5, -3.6] | BETTER |
| v3b | M1 | mass | declared primary (no mass_suspect) | 24 | 11 | 13.2 | 22.6 | -9.4 [-14.2, -0.1] | -9.4 [-14.9, -3.6] | BETTER |
| v3b | M2 | kcal E0 | declared primary (no mass_suspect) | 23 | 11 | 15.4 | 23.9 | -8.5 [-18.2, 5.4] | -11.2 [-16.1, 0.9] | NO RESOLVABLE DIFFERENCE |
| v3b | M2 | kcal E0 | all weighed objects | 26 | 12 | 15.8 | 27.1 | -11.3 [-19.3, 3.9] | -10.2 [-16.1, 0.9] | NO RESOLVABLE DIFFERENCE |
| v3b | X1 | mass | all weighed objects | 27 | 12 | 25.0 | 23.5 | 1.4 [-9.2, 10.6] | -1.0 [-9.1, 2.0] | DISAGREE |
| v3b | X1 | mass | declared primary (no mass_suspect) | 24 | 11 | 24.0 | 22.6 | 1.4 [-9.6, 10.6] | -0.9 [-9.1, 2.0] | DISAGREE |
| v3b | X2 | kcal E0 | declared primary (no mass_suspect) | 23 | 11 | 23.8 | 23.9 | -0.1 [-10.3, 8.6] | -0.1 [-3.0, 6.0] | NO RESOLVABLE DIFFERENCE |
| v3b | X2 | kcal E0 | all weighed objects | 26 | 12 | 24.4 | 27.1 | -2.7 [-10.3, 7.1] | -0.4 [-3.2, 5.3] | NO RESOLVABLE DIFFERENCE |
| v3b | X3 | mass | all weighed objects | 27 | 12 | 14.4 | 25.0 | -10.6 [-19.5, 0.4] | -7.4 [-13.8, -0.1] | NO RESOLVABLE DIFFERENCE |
| v3b | X3 | mass | declared primary (no mass_suspect) | 24 | 11 | 13.2 | 24.0 | -10.8 [-20.0, 0.8] | -9.0 [-15.3, -0.1] | NO RESOLVABLE DIFFERENCE |
| v3b | X4 | kcal E0 | declared primary (no mass_suspect) | 23 | 11 | 15.4 | 23.8 | -8.4 [-18.2, -0.6] | -9.0 [-17.2, -1.0] | BETTER |
| v3b | X4 | kcal E0 | all weighed objects | 26 | 12 | 15.8 | 24.4 | -8.6 [-18.0, -0.5] | -7.7 [-14.2, -0.9] | BETTER |

#### Reading of part (b), after the look

Ground-truth masks, sensor ip. Volume, median APE: the owner's arm C1 5.6 [2.4, 21.3] on all 27 weighed objects and 5.6 [2.4, 17.0] on the 24 primary ones; the shipped gate R0 15.9 [10.5, 30.0] and 14.2 [10.1, 27.3]. Mass: the function in mode dsh on C1 13.5 [6.4, 24.0] (all weighed objects) and 11.3 [5.8, 22.3] (declared primary); the shipped rule on the shipped gate's volume (mode s on R0) 18.7 [11.9, 44.1] and 18.6 [8.7, 41.2]. Paired, mass, function dsh on C1 minus mode s on R0 (negative = C1 lower): all weighed objects -5.2 [-20.3, 1.8], NO RESOLVABLE DIFFERENCE; declared primary -7.2 [-18.9, 2.3], NO RESOLVABLE DIFFERENCE. kcal E0, declared primary line first: 15.9 [10.6, 19.7] for the function on C1 against 25.6 [15.0, 34.3] for mode s on R0 (all weighed objects 16.3 [10.6, 19.9] against 28.1 [15.0, 35.7]); paired, declared primary -9.8 [-19.0, 2.5], NO RESOLVABLE DIFFERENCE; all weighed objects -11.8 [-19.6, 2.0], NO RESOLVABLE DIFFERENCE.
Ground-truth masks, sensor v3b. Volume, median APE: the owner's arm C1 5.9 [2.8, 9.9] on all 27 weighed objects and 5.5 [2.3, 9.9] on the 24 primary ones; the shipped gate R0 10.4 [8.4, 15.7] and 10.5 [8.7, 16.2]. Mass: the function in mode dsh on C1 14.4 [8.0, 21.7] (all weighed objects) and 13.2 [6.5, 21.7] (declared primary); the shipped rule on the shipped gate's volume (mode s on R0) 23.5 [10.2, 36.5] and 22.6 [10.2, 31.2]. Paired, mass, function dsh on C1 minus mode s on R0 (negative = C1 lower): all weighed objects -9.1 [-16.6, -0.1], BETTER; declared primary -9.4 [-14.2, -0.1], BETTER. kcal E0, declared primary line first: 15.4 [8.3, 22.3] for the function on C1 against 23.9 [8.7, 38.0] for mode s on R0 (all weighed objects 15.8 [10.4, 22.7] against 27.1 [11.0, 39.8]); paired, declared primary -8.5 [-18.2, 5.4], NO RESOLVABLE DIFFERENCE; all weighed objects -11.3 [-19.3, 3.9], NO RESOLVABLE DIFFERENCE.

Section 3 compared the function on the volume of the owner's arm with the shipped chain's own mass on its gate path on the 20 objects of that table (pairs 1a and 1b, ground-truth masks, capture T0): the lines read 1a at ip: NO RESOLVABLE DIFFERENCE, 1a at v3b: NO RESOLVABLE DIFFERENCE, 1b at ip: NO RESOLVABLE DIFFERENCE, 1b at v3b: NO RESOLVABLE DIFFERENCE. Mode s on R0 equals the chain's own mass whenever the gate takes the carve path, which it did for every weighed development item of round 1 at T0 (4.4); the gate path of the five restored scenes is not recorded in the files read here, so for them the equality is assumed, not checked. The comparison here is otherwise the same one, with the five restored objects added. Over the 8 ground-truth lines (mass and kcal E0, two sensors, the declared primary line and the line with all weighed objects) the words are 2 BETTER and 6 NO RESOLVABLE DIFFERENCE; with the chain's SAM masks the 8 lines read 2 BETTER and 6 NO RESOLVABLE DIFFERENCE. The point estimate of the function on C1 is lower than that of mode s on R0 in 8 of the 8 ground-truth lines. The extra lines show where the difference comes from (declared primary line, ground-truth masks): mode dsh against mode s on the same C1 volume (the measured rows alone), mass NO RESOLVABLE DIFFERENCE at ip and NO RESOLVABLE DIFFERENCE at v3b, kcal E0 BETTER at ip and BETTER at v3b; mode s on C1 against mode s on R0 (the volume arm alone), mass NO RESOLVABLE DIFFERENCE at ip and DISAGREE at v3b, kcal E0 DISAGREE at ip and NO RESOLVABLE DIFFERENCE at v3b. In plain words: with the five restored scenes the function on the owner's arm has the lower point estimate than the shipped rule on the shipped gate in 8 of the 8 ground-truth lines; the paired interval resolves it (BETTER) in: mass at v3b (declared primary), mass at v3b (all weighed objects). These are exploratory readings of a table that was built from the same objects (each priced without itself), at object level, not at family level.

### 6.4 Part (c): the pipeline as it runs on the 51 DEV scenes (after the look)

Everything in this subsection is after the look. MAIN's reference arms are the frozen chain run on the 51 DEV scenes of the EASY single-food set (`results/mf3d/arms/dev_items_for_par.csv`, 507 rows, one food alone on a plate): BASE and CAP (the shipped chain at capture T0 and T2), SEG and FROZEN1 (MAIN's segmentation changes at T0 and T2), NAM8 (T2, 8B names), GTM_T0 and GTM_T2 (ground-truth masks and names) and ORN_T0 and ORN_T2 (oracle names); each row holds the chain's own name, reported volume, mass and kcal and the true name and volume, and no truth mass or kcal. The sheet weight and kcal are joined by `object`: 27 weighed development objects through the sanctioned loader, the 19 held-out meshes of G2 (new foods; their weights were read by the scoring of section 5) through the files of the scoring, and the 5 open-licence objects, which have no weight, only enter the name counts. For every arm, on the rows with role `scored`: the counts and the share of items whose chain name equals the true name (`exact`) and whose name is at the price level (`price`); the chain as it runs (`pred_mass_g` and `pred_kcal` against the sheet values, the volume error next to it, the gate path counts); the frozen function (`par_kcal_price.price_modes`, mode dsh with the shipped rule S for a name without a row, mode s) fed with the chain's NAME and (i) the chain's reported volume and (ii) for the arms that read T0 the owner's arm C1 at T0 of the same scene (masks sam, sensor ip, rung B), and the same with the TRUE name; paired lines, per arm, of the function minus the chain as it runs, and of the function on C1 minus the chain for BASE and SEG; the errors split by whether the name is exact. A development object is priced with a table built without itself (as in stage K3), a held-out object with the frozen table; the groups are the 46 weighed objects (W46), the 27 development objects and the 19 held-out ones. The two extra pairs X1 / X2 (the true name against the chain's name) and X3 / X4 (C1 against the own volume, with the chain's name) are not in the brief.

#### Table C0, after the look: counts of the reference arms (51 scenes; names only, no weight)

| arm | capture | scenes | items found | items missed | extras | exact (51) | price level (51) | exact (46 weighed) | price level (46 weighed) | exact (27 dev) | exact (19 G2) | gate path of the chain |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE | T0 | 51 | 51 | 0 | 6 | 22 of 51 (43.1 %) | 29 of 51 (56.9 %) | 18 of 46 (39.1 %) | 25 of 46 (54.3 %) | 12 of 27 (44.4 %) | 6 of 19 (31.6 %) | carve 50, plane_closing 1 |
| CAP | T2 | 51 | 51 | 0 | 10 | 26 of 51 (51.0 %) | 35 of 51 (68.6 %) | 21 of 46 (45.7 %) | 30 of 46 (65.2 %) | 15 of 27 (55.6 %) | 6 of 19 (31.6 %) | carve 50, plane_closing 1 |
| SEG | T0 | 51 | 51 | 0 | 5 | 23 of 51 (45.1 %) | 33 of 51 (64.7 %) | 19 of 46 (41.3 %) | 28 of 46 (60.9 %) | 15 of 27 (55.6 %) | 4 of 19 (21.1 %) | carve 50, plane_closing 1 |
| FROZEN1 | T2 | 51 | 51 | 0 | 7 | 25 of 51 (49.0 %) | 33 of 51 (64.7 %) | 21 of 46 (45.7 %) | 28 of 46 (60.9 %) | 16 of 27 (59.3 %) | 5 of 19 (26.3 %) | carve 50, plane_closing 1 |
| NAM8 | T2 | 51 | 51 | 0 | 8 | 26 of 51 (51.0 %) | 36 of 51 (70.6 %) | 21 of 46 (45.7 %) | 31 of 46 (67.4 %) | 15 of 27 (55.6 %) | 6 of 19 (31.6 %) | carve 50, plane_closing 1 |
| GTM_T0 | T0 | 51 | 51 | 0 | 0 | 51 of 51 (100.0 %) | 51 of 51 (100.0 %) | 46 of 46 (100.0 %) | 46 of 46 (100.0 %) | 27 of 27 (100.0 %) | 19 of 19 (100.0 %) | carve 50, plane_closing 1 |
| GTM_T2 | T2 | 51 | 51 | 0 | 0 | 51 of 51 (100.0 %) | 51 of 51 (100.0 %) | 46 of 46 (100.0 %) | 46 of 46 (100.0 %) | 27 of 27 (100.0 %) | 19 of 19 (100.0 %) | carve 50, plane_closing 1 |
| ORN_T0 | T0 | 51 | 51 | 0 | 5 | 51 of 51 (100.0 %) | 51 of 51 (100.0 %) | 46 of 46 (100.0 %) | 46 of 46 (100.0 %) | 27 of 27 (100.0 %) | 19 of 19 (100.0 %) | carve 50, plane_closing 1 |
| ORN_T2 | T2 | 51 | 51 | 0 | 7 | 51 of 51 (100.0 %) | 51 of 51 (100.0 %) | 46 of 46 (100.0 %) | 46 of 46 (100.0 %) | 27 of 27 (100.0 %) | 19 of 19 (100.0 %) | carve 50, plane_closing 1 |

exact = the chain's name equals the true name after normalisation; price level = the names are equal, match the same nutrition-table row, or kcal per g and density of the two names agree within 15 % (a function of the two names and the tables; no weight).  extras = chain items matched to no ground-truth item.

#### Table C0b, after the look: how the function priced the name (a measured table row or the shipped rule), weighed items

| arm | weighed items | chain's name has a table row | row of the true food | row of another food | of them development objects | of them held-out (G2) | true name has a row |
|---|---|---|---|---|---|---|---|
| BASE | 46 | 13 | 12 | 1 | 13 | 0 | 27 |
| CAP | 46 | 17 | 15 | 2 | 16 | 1 | 27 |
| SEG | 46 | 16 | 15 | 1 | 15 | 1 | 27 |
| FROZEN1 | 46 | 17 | 16 | 1 | 16 | 1 | 27 |
| NAM8 | 46 | 17 | 15 | 2 | 16 | 1 | 27 |
| GTM_T0 | 46 | 27 | 27 | 0 | 27 | 0 | 27 |
| GTM_T2 | 46 | 27 | 27 | 0 | 27 | 0 | 27 |
| ORN_T0 | 46 | 27 | 27 | 0 | 27 | 0 | 27 |
| ORN_T2 | 46 | 27 | 27 | 0 | 27 | 0 | 27 |

A development object is priced with a table built without itself, so its true name finds the row of its category when the category has other objects; a held-out (G2) food has no row of its own, so any row its chain name finds is the row of another food.  A name with no row is priced by the shipped rule.  Per item: `c_items.csv` (columns row_used_chain, row_cat_chain, row_used_true, row_cat_true).

#### Table C1.1, after the look: the chain as it runs and the frozen function, all 46 weighed development objects, line: declared primary (no mass_suspect)

Mass and volume on the objects of the line; kcal on those with a sheet kcal value.  function = mode dsh.

| arm | line | n obj | n fam | volume APE [95% CI] | mass APE [95% CI] | mass signed | n kcal | kcal E0 APE [95% CI] | kcal E0 signed |
|---|---|---|---|---|---|---|---|---|---|
| BASE | chain as it runs | 37 | 17 | 15.7 [10.6, 25.0] | 21.1 [14.0, 28.7] | 3.4 | 36 | 32.3 [17.7, 54.5] | 2.9 |
| BASE | function: chain's name, the arm's own volume | 37 | 17 |  | 19.5 [7.8, 28.7] | 5.1 | 36 | 24.6 [16.0, 54.5] | 5.7 |
| BASE | function: true name, the arm's own volume | 37 | 17 |  | 17.3 [8.9, 28.4] | 9.6 | 36 | 18.6 [11.3, 29.2] | 8.2 |
| BASE | function: chain's name, owner's arm C1 | 37 | 17 | 8.0 [3.8, 16.8] | 15.8 [8.0, 28.9] | -5.1 | 36 | 20.7 [15.7, 58.3] | -2.8 |
| BASE | function: true name, owner's arm C1 | 37 | 17 |  | 14.4 [6.7, 26.0] | -0.2 | 36 | 15.8 [10.4, 25.5] | -0.5 |
| CAP | chain as it runs | 37 | 17 | 13.5 [8.4, 15.5] | 20.0 [12.9, 32.5] | -8.5 | 36 | 20.8 [14.1, 28.9] | -5.7 |
| CAP | function: chain's name, the arm's own volume | 37 | 17 |  | 13.6 [12.4, 24.5] | -3.1 | 36 | 18.6 [9.2, 28.9] | -4.0 |
| CAP | function: true name, the arm's own volume | 37 | 17 |  | 15.6 [9.4, 24.5] | 3.8 | 36 | 16.7 [9.0, 27.2] | -0.9 |
| SEG | chain as it runs | 37 | 17 | 15.7 [10.9, 23.9] | 18.1 [10.0, 33.5] | -0.8 | 36 | 30.3 [16.3, 54.5] | 2.4 |
| SEG | function: chain's name, the arm's own volume | 37 | 17 |  | 16.9 [7.8, 29.5] | 5.1 | 36 | 23.3 [11.7, 54.5] | 7.5 |
| SEG | function: true name, the arm's own volume | 37 | 17 |  | 17.3 [9.6, 29.2] | 14.2 | 36 | 18.6 [11.0, 29.2] | 10.0 |
| SEG | function: chain's name, owner's arm C1 | 37 | 17 | 8.0 [3.8, 16.8] | 14.3 [7.5, 26.3] | -5.2 | 36 | 21.3 [15.2, 55.5] | -3.3 |
| SEG | function: true name, owner's arm C1 | 37 | 17 |  | 14.4 [6.7, 26.0] | -0.2 | 36 | 15.8 [10.4, 25.5] | -0.5 |
| FROZEN1 | chain as it runs | 37 | 17 | 12.7 [8.1, 14.0] | 23.2 [19.0, 28.4] | -12.6 | 36 | 28.1 [21.4, 60.6] | -1.6 |
| FROZEN1 | function: chain's name, the arm's own volume | 37 | 17 |  | 18.0 [13.2, 24.5] | -3.2 | 36 | 22.3 [9.4, 59.3] | -1.1 |
| FROZEN1 | function: true name, the arm's own volume | 37 | 17 |  | 15.1 [7.9, 22.3] | 3.8 | 36 | 14.8 [8.5, 23.2] | -0.4 |
| NAM8 | chain as it runs | 37 | 17 | 12.7 [8.1, 14.0] | 19.1 [12.7, 30.9] | -5.2 | 36 | 20.8 [14.1, 28.9] | -5.7 |
| NAM8 | function: chain's name, the arm's own volume | 37 | 17 |  | 12.9 [11.4, 20.0] | -1.5 | 36 | 18.6 [9.2, 26.7] | -4.0 |
| NAM8 | function: true name, the arm's own volume | 37 | 17 |  | 15.1 [7.9, 22.3] | 3.8 | 36 | 14.8 [8.5, 23.2] | -0.4 |
| GTM_T0 | chain as it runs | 37 | 17 | 16.3 [10.9, 23.9] | 19.3 [10.4, 35.8] | 5.2 | 36 | 26.2 [14.3, 35.7] | 1.6 |
| GTM_T0 | function: chain's name, the arm's own volume | 37 | 17 |  | 17.1 [8.8, 29.5] | 10.9 | 36 | 18.7 [11.3, 29.9] | 11.3 |
| GTM_T0 | function: true name, the arm's own volume | 37 | 17 |  | 17.1 [8.8, 29.5] | 10.9 | 36 | 18.7 [11.3, 29.9] | 11.3 |
| GTM_T0 | function: chain's name, owner's arm C1 | 37 | 17 | 8.0 [3.8, 16.8] | 14.4 [6.7, 26.0] | -0.2 | 36 | 15.8 [10.4, 25.5] | -0.5 |
| GTM_T0 | function: true name, owner's arm C1 | 37 | 17 |  | 14.4 [6.7, 26.0] | -0.2 | 36 | 15.8 [10.4, 25.5] | -0.5 |
| GTM_T2 | chain as it runs | 37 | 17 | 11.5 [6.8, 16.9] | 19.4 [10.1, 25.0] | -2.0 | 36 | 21.7 [10.7, 24.7] | -2.4 |
| GTM_T2 | function: chain's name, the arm's own volume | 37 | 17 |  | 13.3 [6.8, 23.4] | 4.9 | 36 | 15.9 [6.4, 22.2] | 1.0 |
| GTM_T2 | function: true name, the arm's own volume | 37 | 17 |  | 13.3 [6.8, 23.4] | 4.9 | 36 | 15.9 [6.4, 22.2] | 1.0 |
| ORN_T0 | chain as it runs | 37 | 17 | 15.7 [10.9, 23.9] | 18.8 [9.6, 34.8] | 5.1 | 36 | 25.1 [14.7, 35.8] | 1.9 |
| ORN_T0 | function: chain's name, the arm's own volume | 37 | 17 |  | 17.3 [9.6, 29.2] | 14.2 | 36 | 18.6 [11.0, 29.2] | 10.0 |
| ORN_T0 | function: true name, the arm's own volume | 37 | 17 |  | 17.3 [9.6, 29.2] | 14.2 | 36 | 18.6 [11.0, 29.2] | 10.0 |
| ORN_T0 | function: chain's name, owner's arm C1 | 37 | 17 | 8.0 [3.8, 16.8] | 14.4 [6.7, 26.0] | -0.2 | 36 | 15.8 [10.4, 25.5] | -0.5 |
| ORN_T0 | function: true name, owner's arm C1 | 37 | 17 |  | 14.4 [6.7, 26.0] | -0.2 | 36 | 15.8 [10.4, 25.5] | -0.5 |
| ORN_T2 | chain as it runs | 37 | 17 | 12.7 [8.1, 14.0] | 19.1 [8.8, 23.8] | -3.2 | 36 | 21.7 [11.0, 25.6] | -3.2 |
| ORN_T2 | function: chain's name, the arm's own volume | 37 | 17 |  | 15.1 [7.9, 22.3] | 3.8 | 36 | 14.8 [8.5, 23.2] | -0.4 |
| ORN_T2 | function: true name, the arm's own volume | 37 | 17 |  | 15.1 [7.9, 22.3] | 3.8 | 36 | 14.8 [8.5, 23.2] | -0.4 |

#### Table C1.2, after the look: the chain as it runs and the frozen function, all 46 weighed development objects, line: all weighed objects

Mass and volume on the objects of the line; kcal on those with a sheet kcal value.  function = mode dsh.

| arm | line | n obj | n fam | volume APE [95% CI] | mass APE [95% CI] | mass signed | n kcal | kcal E0 APE [95% CI] | kcal E0 signed |
|---|---|---|---|---|---|---|---|---|---|
| BASE | chain as it runs | 46 | 19 | 18.2 [11.2, 26.2] | 22.2 [17.9, 35.1] | 5.5 | 45 | 37.7 [23.4, 56.5] | 4.2 |
| BASE | function: chain's name, the arm's own volume | 46 | 19 |  | 21.9 [15.0, 29.5] | 5.8 | 45 | 27.6 [16.4, 56.5] | 6.4 |
| BASE | function: true name, the arm's own volume | 46 | 19 |  | 24.3 [10.8, 29.5] | 9.3 | 45 | 20.5 [13.7, 29.6] | 7.4 |
| BASE | function: chain's name, owner's arm C1 | 46 | 19 | 9.4 [5.1, 16.8] | 19.2 [10.4, 29.5] | -3.7 | 45 | 27.8 [17.0, 58.3] | -1.9 |
| BASE | function: true name, owner's arm C1 | 46 | 19 |  | 17.2 [8.0, 31.6] | -0.5 | 45 | 17.5 [13.0, 29.9] | -1.5 |
| CAP | chain as it runs | 46 | 19 | 13.9 [9.7, 22.3] | 21.7 [13.6, 33.7] | -6.9 | 45 | 23.1 [18.0, 44.4] | -8.5 |
| CAP | function: chain's name, the arm's own volume | 46 | 19 |  | 18.5 [12.6, 33.0] | -2.3 | 45 | 20.2 [12.7, 39.1] | -5.1 |
| CAP | function: true name, the arm's own volume | 46 | 19 |  | 19.6 [12.3, 29.4] | 2.7 | 45 | 20.0 [12.3, 29.2] | -2.1 |
| SEG | chain as it runs | 46 | 19 | 18.2 [12.4, 26.2] | 21.5 [14.0, 39.4] | -1.2 | 45 | 33.6 [19.2, 58.2] | 3.2 |
| SEG | function: chain's name, the arm's own volume | 46 | 19 |  | 21.5 [12.1, 32.9] | 3.8 | 45 | 29.2 [14.3, 60.1] | 7.3 |
| SEG | function: true name, the arm's own volume | 46 | 19 |  | 24.3 [12.5, 34.0] | 12.1 | 45 | 20.5 [13.6, 33.4] | 9.4 |
| SEG | function: chain's name, owner's arm C1 | 46 | 19 | 9.4 [5.1, 16.8] | 21.0 [9.2, 32.1] | -5.9 | 45 | 34.0 [16.5, 58.4] | -1.9 |
| SEG | function: true name, owner's arm C1 | 46 | 19 |  | 17.2 [8.0, 31.6] | -0.5 | 45 | 17.5 [13.0, 29.9] | -1.5 |
| FROZEN1 | chain as it runs | 46 | 19 | 13.1 [8.5, 16.9] | 24.9 [18.0, 34.3] | -12.3 | 45 | 29.9 [21.6, 71.7] | -2.9 |
| FROZEN1 | function: chain's name, the arm's own volume | 46 | 19 |  | 20.4 [12.9, 29.2] | -8.9 | 45 | 24.5 [15.0, 71.7] | -2.1 |
| FROZEN1 | function: true name, the arm's own volume | 46 | 19 |  | 18.2 [11.9, 26.9] | 3.8 | 45 | 19.0 [11.5, 28.6] | -1.1 |
| NAM8 | chain as it runs | 46 | 19 | 13.1 [8.5, 16.9] | 20.5 [13.3, 34.1] | -4.7 | 45 | 23.1 [16.1, 46.6] | -8.5 |
| NAM8 | function: chain's name, the arm's own volume | 46 | 19 |  | 17.8 [12.3, 29.4] | -1.0 | 45 | 20.2 [12.7, 46.6] | -5.1 |
| NAM8 | function: true name, the arm's own volume | 46 | 19 |  | 18.2 [11.9, 26.9] | 3.8 | 45 | 19.0 [11.5, 28.6] | -1.1 |
| GTM_T0 | chain as it runs | 46 | 19 | 16.6 [10.9, 23.8] | 25.4 [14.1, 42.5] | 5.8 | 45 | 30.6 [15.5, 38.4] | 3.7 |
| GTM_T0 | function: chain's name, the arm's own volume | 46 | 19 |  | 24.1 [10.5, 36.2] | 12.9 | 45 | 20.0 [13.2, 35.0] | 11.6 |
| GTM_T0 | function: true name, the arm's own volume | 46 | 19 |  | 24.1 [10.5, 36.2] | 12.9 | 45 | 20.0 [13.2, 35.0] | 11.6 |
| GTM_T0 | function: chain's name, owner's arm C1 | 46 | 19 | 9.4 [5.1, 16.8] | 17.2 [8.0, 31.6] | -0.5 | 45 | 17.5 [13.0, 29.9] | -1.5 |
| GTM_T0 | function: true name, owner's arm C1 | 46 | 19 |  | 17.2 [8.0, 31.6] | -0.5 | 45 | 17.5 [13.0, 29.9] | -1.5 |
| GTM_T2 | chain as it runs | 46 | 19 | 11.9 [8.3, 17.7] | 21.0 [11.7, 30.3] | 0.3 | 45 | 22.3 [16.0, 27.0] | -2.2 |
| GTM_T2 | function: chain's name, the arm's own volume | 46 | 19 |  | 18.8 [11.7, 28.5] | 4.9 | 45 | 19.9 [11.3, 27.4] | 1.0 |
| GTM_T2 | function: true name, the arm's own volume | 46 | 19 |  | 18.8 [11.7, 28.5] | 4.9 | 45 | 19.9 [11.3, 27.4] | 1.0 |
| ORN_T0 | chain as it runs | 46 | 19 | 18.2 [12.4, 26.2] | 25.4 [12.9, 40.9] | 5.6 | 45 | 26.2 [16.3, 37.7] | 2.1 |
| ORN_T0 | function: chain's name, the arm's own volume | 46 | 19 |  | 24.3 [12.5, 34.0] | 12.1 | 45 | 20.5 [13.6, 33.4] | 9.4 |
| ORN_T0 | function: true name, the arm's own volume | 46 | 19 |  | 24.3 [12.5, 34.0] | 12.1 | 45 | 20.5 [13.6, 33.4] | 9.4 |
| ORN_T0 | function: chain's name, owner's arm C1 | 46 | 19 | 9.4 [5.1, 16.8] | 17.2 [8.0, 31.6] | -0.5 | 45 | 17.5 [13.0, 29.9] | -1.5 |
| ORN_T0 | function: true name, owner's arm C1 | 46 | 19 |  | 17.2 [8.0, 31.6] | -0.5 | 45 | 17.5 [13.0, 29.9] | -1.5 |
| ORN_T2 | chain as it runs | 46 | 19 | 13.1 [8.5, 16.9] | 20.9 [13.1, 29.2] | -3.7 | 45 | 22.0 [14.4, 27.8] | -4.2 |
| ORN_T2 | function: chain's name, the arm's own volume | 46 | 19 |  | 18.2 [11.9, 26.9] | 3.8 | 45 | 19.0 [11.5, 28.6] | -1.1 |
| ORN_T2 | function: true name, the arm's own volume | 46 | 19 |  | 18.2 [11.9, 26.9] | 3.8 | 45 | 19.0 [11.5, 28.6] | -1.1 |

#### Table C2.1, after the look: the function with the chain's name on the arm's own volume, modes dsh and s, kcal E0 and E1, all 46 weighed development objects, line: declared primary (no mass_suspect)

| arm | n obj | n fam | mass dsh APE [95% CI] | mass s APE [95% CI] | kcal E0 dsh APE [95% CI] | kcal E0 s APE [95% CI] | kcal E1 dsh APE [95% CI] | kcal E1 s APE [95% CI] |
|---|---|---|---|---|---|---|---|---|
| BASE | 37 | 17 | 19.5 [7.8, 28.7] | 21.1 [14.0, 28.7] | 24.6 [16.0, 54.5] | 32.3 [17.7, 54.5] | 23.2 [17.3, 50.6] | 24.0 [17.9, 54.5] |
| CAP | 37 | 17 | 13.6 [12.4, 24.5] | 20.0 [12.9, 32.5] | 18.6 [9.2, 28.9] | 20.8 [14.1, 28.9] | 20.1 [12.9, 40.4] | 22.8 [13.6, 47.8] |
| SEG | 37 | 17 | 16.9 [7.8, 29.5] | 18.1 [10.0, 33.5] | 23.3 [11.7, 54.5] | 30.3 [16.3, 54.5] | 29.5 [16.1, 58.3] | 30.4 [16.3, 58.2] |
| FROZEN1 | 37 | 17 | 18.0 [13.2, 24.5] | 23.2 [19.0, 28.4] | 22.3 [9.4, 59.3] | 28.1 [21.4, 60.6] | 24.0 [14.1, 64.4] | 33.4 [20.9, 64.4] |
| NAM8 | 37 | 17 | 12.9 [11.4, 20.0] | 19.1 [12.7, 30.9] | 18.6 [9.2, 26.7] | 20.8 [14.1, 28.9] | 17.8 [12.6, 37.8] | 20.6 [13.6, 39.1] |
| GTM_T0 | 37 | 17 | 17.1 [8.8, 29.5] | 19.3 [10.4, 35.8] | 18.7 [11.3, 29.9] | 26.2 [14.3, 35.7] | 19.3 [10.0, 40.9] | 24.6 [12.4, 48.2] |
| GTM_T2 | 37 | 17 | 13.3 [6.8, 23.4] | 19.4 [10.1, 25.0] | 15.9 [6.4, 22.2] | 21.7 [10.7, 24.7] | 14.9 [8.2, 27.4] | 19.5 [10.7, 31.1] |
| ORN_T0 | 37 | 17 | 17.3 [9.6, 29.2] | 18.8 [9.6, 34.8] | 18.6 [11.0, 29.2] | 25.1 [14.7, 35.8] | 19.4 [10.6, 40.0] | 21.7 [12.9, 45.1] |
| ORN_T2 | 37 | 17 | 15.1 [7.9, 22.3] | 19.1 [8.8, 23.8] | 14.8 [8.5, 23.2] | 21.7 [11.0, 25.6] | 14.2 [9.4, 28.6] | 19.6 [11.5, 32.6] |

The same on the owner's arm C1 (arms that read T0), all 46 weighed development objects, line: declared primary (no mass_suspect)

| arm | n obj | n fam | mass dsh APE [95% CI] | mass s APE [95% CI] | kcal E0 dsh APE [95% CI] | kcal E0 s APE [95% CI] | kcal E1 dsh APE [95% CI] | kcal E1 s APE [95% CI] |
|---|---|---|---|---|---|---|---|---|
| BASE | 37 | 17 | 15.8 [8.0, 28.9] | 21.5 [10.5, 30.9] | 20.7 [15.7, 58.3] | 30.6 [20.7, 58.3] | 20.7 [9.2, 38.1] | 28.7 [15.7, 45.4] |
| SEG | 37 | 17 | 14.3 [7.5, 26.3] | 23.7 [11.9, 32.9] | 21.3 [15.2, 55.5] | 33.7 [20.8, 40.4] | 31.4 [11.5, 56.8] | 33.9 [22.3, 53.8] |
| GTM_T0 | 37 | 17 | 14.4 [6.7, 26.0] | 23.7 [9.5, 32.2] | 15.8 [10.4, 25.5] | 23.3 [18.5, 35.3] | 14.1 [8.5, 31.6] | 29.0 [11.9, 41.5] |
| ORN_T0 | 37 | 17 | 14.4 [6.7, 26.0] | 23.7 [9.5, 32.2] | 15.8 [10.4, 25.5] | 23.3 [18.5, 35.3] | 14.1 [8.5, 31.6] | 29.0 [11.9, 41.5] |

#### Table C2.2, after the look: the function with the chain's name on the arm's own volume, modes dsh and s, kcal E0 and E1, all 46 weighed development objects, line: all weighed objects

| arm | n obj | n fam | mass dsh APE [95% CI] | mass s APE [95% CI] | kcal E0 dsh APE [95% CI] | kcal E0 s APE [95% CI] | kcal E1 dsh APE [95% CI] | kcal E1 s APE [95% CI] |
|---|---|---|---|---|---|---|---|---|
| BASE | 46 | 19 | 21.9 [15.0, 29.5] | 22.2 [17.9, 35.1] | 27.6 [16.4, 56.5] | 37.7 [23.4, 56.5] | 28.9 [18.3, 53.7] | 28.9 [20.0, 57.6] |
| CAP | 46 | 19 | 18.5 [12.6, 33.0] | 21.7 [13.6, 33.7] | 20.2 [12.7, 39.1] | 23.1 [18.0, 44.4] | 24.5 [13.6, 50.7] | 28.4 [15.3, 53.3] |
| SEG | 46 | 19 | 21.5 [12.1, 32.9] | 21.5 [14.0, 39.4] | 29.2 [14.3, 60.1] | 33.6 [19.2, 58.2] | 42.8 [17.3, 65.3] | 46.4 [18.7, 66.9] |
| FROZEN1 | 46 | 19 | 20.4 [12.9, 29.2] | 24.9 [18.0, 34.3] | 24.5 [15.0, 71.7] | 29.9 [21.6, 71.7] | 29.9 [15.0, 72.7] | 36.8 [21.3, 72.7] |
| NAM8 | 46 | 19 | 17.8 [12.3, 29.4] | 20.5 [13.3, 34.1] | 20.2 [12.7, 46.6] | 23.1 [16.1, 46.6] | 20.2 [13.6, 50.7] | 28.2 [14.1, 53.3] |
| GTM_T0 | 46 | 19 | 24.1 [10.5, 36.2] | 25.4 [14.1, 42.5] | 20.0 [13.2, 35.0] | 30.6 [15.5, 38.4] | 26.7 [11.6, 45.7] | 26.7 [15.9, 52.6] |
| GTM_T2 | 46 | 19 | 18.8 [11.7, 28.5] | 21.0 [11.7, 30.3] | 19.9 [11.3, 27.4] | 22.3 [16.0, 27.0] | 18.3 [11.7, 31.7] | 21.0 [13.6, 36.0] |
| ORN_T0 | 46 | 19 | 24.3 [12.5, 34.0] | 25.4 [12.9, 40.9] | 20.5 [13.6, 33.4] | 26.2 [16.3, 37.7] | 26.2 [13.8, 54.5] | 26.2 [14.4, 53.6] |
| ORN_T2 | 46 | 19 | 18.2 [11.9, 26.9] | 20.9 [13.1, 29.2] | 19.0 [11.5, 28.6] | 22.0 [14.4, 27.8] | 18.1 [12.6, 31.4] | 20.8 [14.0, 37.6] |

The same on the owner's arm C1 (arms that read T0), all 46 weighed development objects, line: all weighed objects

| arm | n obj | n fam | mass dsh APE [95% CI] | mass s APE [95% CI] | kcal E0 dsh APE [95% CI] | kcal E0 s APE [95% CI] | kcal E1 dsh APE [95% CI] | kcal E1 s APE [95% CI] |
|---|---|---|---|---|---|---|---|---|
| BASE | 46 | 19 | 19.2 [10.4, 29.5] | 25.5 [13.8, 31.4] | 27.8 [17.0, 58.3] | 35.6 [20.8, 58.3] | 27.8 [11.5, 42.4] | 30.9 [15.8, 46.7] |
| SEG | 46 | 19 | 21.0 [9.2, 32.1] | 26.0 [15.3, 33.8] | 34.0 [16.5, 58.4] | 35.6 [22.0, 58.4] | 34.0 [21.0, 58.6] | 38.4 [28.8, 58.6] |
| GTM_T0 | 46 | 19 | 17.2 [8.0, 31.6] | 28.0 [12.3, 33.8] | 17.5 [13.0, 29.9] | 26.7 [20.4, 37.4] | 20.6 [9.2, 40.3] | 30.5 [15.9, 43.1] |
| ORN_T0 | 46 | 19 | 17.2 [8.0, 31.6] | 28.0 [12.3, 33.8] | 17.5 [13.0, 29.9] | 26.7 [20.4, 37.4] | 20.6 [9.2, 40.3] | 30.5 [15.9, 43.1] |

#### Table C3.1, after the look: paired, the function minus the chain as it runs (negative = the function has the lower error), all 46 weighed development objects, line: declared primary (no mass_suspect)

P1 / P2: chain name, the arm's own volume, mass / kcal E0.  P3 / P4: chain name, owner's arm C1 (arms BASE and SEG).  Extras, not in the brief: X1 / X2 = function with the TRUE name minus function with the chain's name on the own volume (the cost of the name); X3 / X4 = function on C1 minus function on the own volume (the volume arm alone).  Words as in stage K1.

| arm | pair | n | n fam | median APE A | median APE B | diff of medians [CI] | median of diffs [CI] | word |
|---|---|---|---|---|---|---|---|---|
| BASE | P1 | 37 | 17 | 19.5 | 21.1 | -1.7 [-5.2, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | P2 | 36 | 17 | 24.6 | 32.3 | -7.7 [-13.2, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | P3 | 37 | 17 | 15.8 | 21.1 | -5.3 [-10.7, 3.7] | -3.4 [-8.2, 2.8] | NO RESOLVABLE DIFFERENCE |
| BASE | P4 | 36 | 17 | 20.7 | 32.3 | -11.6 [-18.5, 5.7] | -4.4 [-15.4, 2.4] | NO RESOLVABLE DIFFERENCE |
| BASE | X1 | 37 | 17 | 17.3 | 19.5 | -2.2 [-12.2, 10.3] | 0.0 [-0.8, 2.3] | NO RESOLVABLE DIFFERENCE |
| BASE | X2 | 36 | 17 | 18.6 | 24.6 | -6.1 [-33.8, 1.5] | 0.0 [-20.6, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | X3 | 37 | 17 | 15.8 | 19.5 | -3.7 [-8.4, 5.5] | 0.0 [-7.6, 3.1] | DISAGREE |
| BASE | X4 | 36 | 17 | 20.7 | 24.6 | -3.9 [-8.8, 5.7] | 0.0 [-8.8, 4.1] | NO RESOLVABLE DIFFERENCE |
| CAP | P1 | 37 | 17 | 13.6 | 20.0 | -6.4 [-12.3, 0.0] | 0.0 [-0.1, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | P2 | 36 | 17 | 18.6 | 20.8 | -2.2 [-10.1, 0.0] | 0.0 [-0.1, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | X1 | 37 | 17 | 15.6 | 13.6 | 2.0 [-8.9, 8.8] | 0.0 [-0.9, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | X2 | 36 | 17 | 16.7 | 18.6 | -1.9 [-8.6, 4.8] | 0.0 [-3.7, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | P1 | 37 | 17 | 16.9 | 18.1 | -1.2 [-7.4, 6.0] | 0.0 [-0.1, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | P2 | 36 | 17 | 23.3 | 30.3 | -7.0 [-14.6, 4.1] | 0.0 [-1.3, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | P3 | 37 | 17 | 14.3 | 18.1 | -3.8 [-11.4, 5.3] | 0.5 [-10.5, 3.6] | DISAGREE |
| SEG | P4 | 36 | 17 | 21.3 | 30.3 | -8.9 [-18.0, 8.0] | -5.4 [-19.5, 4.1] | NO RESOLVABLE DIFFERENCE |
| SEG | X1 | 37 | 17 | 17.3 | 16.9 | 0.4 [-9.9, 12.2] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | X2 | 36 | 17 | 18.6 | 23.3 | -4.7 [-32.5, 2.4] | 0.0 [-17.3, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | X3 | 37 | 17 | 14.3 | 16.9 | -2.6 [-8.5, 5.4] | 1.4 [-7.3, 3.2] | DISAGREE |
| SEG | X4 | 36 | 17 | 21.3 | 23.3 | -2.0 [-11.6, 11.1] | -1.9 [-8.8, 4.5] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | P1 | 37 | 17 | 18.0 | 23.2 | -5.2 [-11.0, 0.0] | 0.0 [-2.3, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | P2 | 36 | 17 | 22.3 | 28.1 | -5.8 [-14.8, 0.0] | 0.0 [-1.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | X1 | 37 | 17 | 15.1 | 18.0 | -2.9 [-10.7, 2.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | X2 | 36 | 17 | 14.8 | 22.3 | -7.5 [-39.2, 0.0] | 0.0 [-18.3, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | P1 | 37 | 17 | 12.9 | 19.1 | -6.2 [-12.4, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | P2 | 36 | 17 | 18.6 | 20.8 | -2.2 [-10.4, 0.0] | 0.0 [-0.1, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | X1 | 37 | 17 | 15.1 | 12.9 | 2.1 [-7.3, 7.6] | 0.0 [-0.9, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | X2 | 36 | 17 | 14.8 | 18.6 | -3.8 [-8.8, 2.2] | 0.0 [-3.7, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | P1 | 37 | 17 | 17.1 | 19.3 | -2.2 [-11.6, 3.2] | 0.0 [-3.9, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | P2 | 36 | 17 | 18.7 | 26.2 | -7.5 [-16.0, 1.3] | 0.0 [-12.5, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | X1 | 37 | 17 | 17.1 | 17.1 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | X2 | 36 | 17 | 18.7 | 18.7 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | P1 | 37 | 17 | 13.3 | 19.4 | -6.1 [-8.0, 2.4] | 0.0 [-7.9, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | P2 | 36 | 17 | 15.9 | 21.7 | -5.9 [-11.6, 0.6] | 0.0 [-8.7, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | X1 | 37 | 17 | 13.3 | 13.3 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | X2 | 36 | 17 | 15.9 | 15.9 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | P1 | 37 | 17 | 17.3 | 18.8 | -1.5 [-7.2, 1.8] | 0.0 [-2.9, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | P2 | 36 | 17 | 18.6 | 25.1 | -6.6 [-12.2, 0.1] | 0.0 [-10.5, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | X1 | 37 | 17 | 17.3 | 17.3 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | X2 | 36 | 17 | 18.6 | 18.6 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | P1 | 37 | 17 | 15.1 | 19.1 | -4.1 [-8.4, 2.8] | -0.1 [-7.6, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | P2 | 36 | 17 | 14.8 | 21.7 | -6.9 [-12.8, 0.6] | -0.7 [-6.7, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | X1 | 37 | 17 | 15.1 | 15.1 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | X2 | 36 | 17 | 14.8 | 14.8 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |

#### Table C3.2, after the look: paired, the function minus the chain as it runs (negative = the function has the lower error), all 46 weighed development objects, line: all weighed objects

P1 / P2: chain name, the arm's own volume, mass / kcal E0.  P3 / P4: chain name, owner's arm C1 (arms BASE and SEG).  Extras, not in the brief: X1 / X2 = function with the TRUE name minus function with the chain's name on the own volume (the cost of the name); X3 / X4 = function on C1 minus function on the own volume (the volume arm alone).  Words as in stage K1.

| arm | pair | n | n fam | median APE A | median APE B | diff of medians [CI] | median of diffs [CI] | word |
|---|---|---|---|---|---|---|---|---|
| BASE | P1 | 46 | 19 | 21.9 | 22.2 | -0.3 [-5.6, 0.2] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | P2 | 45 | 19 | 27.6 | 37.7 | -10.0 [-13.2, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | P3 | 46 | 19 | 19.2 | 22.2 | -3.0 [-9.9, 2.4] | -4.3 [-8.7, -0.2] | NO RESOLVABLE DIFFERENCE |
| BASE | P4 | 45 | 19 | 27.8 | 37.7 | -9.9 [-17.6, 4.8] | -6.2 [-15.1, -0.1] | NO RESOLVABLE DIFFERENCE |
| BASE | X1 | 46 | 19 | 24.3 | 21.9 | 2.4 [-11.1, 9.6] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | X2 | 45 | 19 | 20.5 | 27.6 | -7.1 [-33.9, 0.9] | 0.0 [-16.6, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | X3 | 46 | 19 | 19.2 | 21.9 | -2.7 [-8.2, 2.7] | -3.6 [-8.6, 1.4] | NO RESOLVABLE DIFFERENCE |
| BASE | X4 | 45 | 19 | 27.8 | 27.6 | 0.1 [-9.0, 4.8] | -4.1 [-8.8, 3.0] | DISAGREE |
| CAP | P1 | 46 | 19 | 18.5 | 21.7 | -3.2 [-11.6, 0.6] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | P2 | 45 | 19 | 20.2 | 23.1 | -3.0 [-8.8, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | X1 | 46 | 19 | 19.6 | 18.5 | 1.1 [-6.7, 8.8] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | X2 | 45 | 19 | 20.0 | 20.2 | -0.2 [-14.6, 3.9] | 0.0 [-1.3, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | P1 | 46 | 19 | 21.5 | 21.5 | 0.0 [-8.1, 6.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | P2 | 45 | 19 | 29.2 | 33.6 | -4.4 [-13.2, 7.1] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | P3 | 46 | 19 | 21.0 | 21.5 | -0.5 [-12.7, 5.2] | -0.9 [-10.0, 3.1] | NO RESOLVABLE DIFFERENCE |
| SEG | P4 | 45 | 19 | 34.0 | 33.6 | 0.4 [-17.8, 8.7] | -6.0 [-19.5, 2.7] | DISAGREE |
| SEG | X1 | 46 | 19 | 24.3 | 21.5 | 2.8 [-10.0, 10.7] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | X2 | 45 | 19 | 20.5 | 29.2 | -8.7 [-35.9, 0.9] | 0.0 [-16.8, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | X3 | 46 | 19 | 21.0 | 21.5 | -0.5 [-8.6, 5.4] | -0.9 [-7.3, 2.9] | NO RESOLVABLE DIFFERENCE |
| SEG | X4 | 45 | 19 | 34.0 | 29.2 | 4.8 [-15.0, 9.4] | -4.5 [-8.8, 3.7] | DISAGREE |
| FROZEN1 | P1 | 46 | 19 | 20.4 | 24.9 | -4.5 [-11.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | P2 | 45 | 19 | 24.5 | 29.9 | -5.3 [-14.0, 0.0] | 0.0 [-0.1, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | X1 | 46 | 19 | 18.2 | 20.4 | -2.2 [-9.1, 4.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | X2 | 45 | 19 | 19.0 | 24.5 | -5.5 [-44.4, -0.3] | 0.0 [-16.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | P1 | 46 | 19 | 17.8 | 20.5 | -2.7 [-12.5, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | P2 | 45 | 19 | 20.2 | 23.1 | -3.0 [-9.4, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | X1 | 46 | 19 | 18.2 | 17.8 | 0.4 [-6.1, 8.3] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | X2 | 45 | 19 | 19.0 | 20.2 | -1.1 [-18.0, 1.5] | 0.0 [-3.7, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | P1 | 46 | 19 | 24.1 | 25.4 | -1.3 [-12.3, 2.2] | 0.0 [-1.8, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | P2 | 45 | 19 | 20.0 | 30.6 | -10.6 [-14.9, 0.1] | 0.0 [-2.3, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | X1 | 46 | 19 | 24.1 | 24.1 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | X2 | 45 | 19 | 20.0 | 20.0 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | P1 | 46 | 19 | 18.8 | 21.0 | -2.1 [-8.3, 1.6] | 0.0 [-2.7, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | P2 | 45 | 19 | 19.9 | 22.3 | -2.4 [-10.0, 1.1] | 0.0 [-4.1, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | X1 | 46 | 19 | 18.8 | 18.8 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | X2 | 45 | 19 | 19.9 | 19.9 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | P1 | 46 | 19 | 24.3 | 25.4 | -1.1 [-9.0, 1.2] | 0.0 [-1.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | P2 | 45 | 19 | 20.5 | 26.2 | -5.7 [-12.2, 0.0] | 0.0 [-4.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | X1 | 46 | 19 | 24.3 | 24.3 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | X2 | 45 | 19 | 20.5 | 20.5 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | P1 | 46 | 19 | 18.2 | 20.9 | -2.7 [-7.4, 1.6] | 0.0 [-4.6, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | P2 | 45 | 19 | 19.0 | 22.0 | -3.0 [-9.4, 2.5] | 0.0 [-6.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | X1 | 46 | 19 | 18.2 | 18.2 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | X2 | 45 | 19 | 19.0 | 19.0 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |

#### Table C4.1, after the look: errors split by whether the chain's name is exact, all 46 weighed development objects, line: declared primary (no mass_suspect)

function = mode dsh on the arm's own volume.  `name not at the price level` is the part of the not exact items whose name has a different price (price 0).

| arm | subset | n obj | n fam | chain mass APE [95% CI] | chain mass signed | function (chain's name) mass APE [95% CI] | function (true name) mass APE [95% CI] | chain kcal APE [95% CI] | chain kcal signed | function (chain's name) kcal E0 APE [95% CI] | function (true name) kcal E0 APE [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE | chain name = true name | 13 | 7 | 18.8 [6.0, 57.9] | -0.8 | 17.3 [5.1, 42.8] | 17.3 [5.1, 42.8] | 28.2 [17.0, 44.1] | -15.9 | 17.6 [10.0, 41.9] | 17.6 [10.0, 41.9] |
| BASE | chain name differs | 24 | 11 | 21.5 [6.2, 25.9] | 4.3 | 21.5 [6.2, 25.9] | 18.7 [8.9, 28.0] | 43.2 [16.0, 68.9] | 10.1 | 43.2 [16.0, 68.9] | 18.9 [8.9, 31.4] |
| BASE | name not at the price level | 17 | 9 | 21.8 [5.9, 28.4] | -1.6 | 21.8 [4.1, 28.4] | 26.2 [7.4, 28.0] | 55.3 [39.7, 82.7] | 15.9 | 55.3 [39.7, 82.7] | 26.2 [7.4, 31.4] |
| CAP | chain name = true name | 16 | 10 | 22.8 [17.2, 37.0] | -10.6 | 19.1 [11.1, 34.6] | 19.1 [11.1, 34.6] | 23.1 [20.0, 39.8] | -22.0 | 19.0 [9.0, 38.7] | 19.0 [9.0, 38.7] |
| CAP | chain name differs | 21 | 8 | 13.6 [10.6, 33.4] | -4.1 | 12.9 [10.6, 32.5] | 15.1 [3.7, 24.7] | 18.0 [8.5, 64.0] | -1.0 | 18.0 [8.5, 64.0] | 13.8 [4.2, 29.2] |
| CAP | name not at the price level | 12 | 6 | 28.8 [8.4, 38.0] | -23.8 | 23.8 [8.4, 37.5] | 22.0 [4.2, 29.9] | 46.4 [10.3, 180.7] | -1.7 | 46.4 [10.3, 180.7] | 24.3 [4.2, 30.7] |
| SEG | chain name = true name | 15 | 9 | 17.9 [6.0, 46.4] | -0.8 | 16.1 [5.1, 42.8] | 16.1 [5.1, 42.8] | 25.1 [14.0, 37.7] | -12.9 | 14.9 [10.0, 29.2] | 14.9 [10.0, 29.2] |
| SEG | chain name differs | 22 | 10 | 20.0 [5.1, 32.9] | 0.0 | 19.0 [5.1, 32.9] | 20.6 [9.6, 28.9] | 33.5 [11.7, 269.9] | 3.7 | 33.5 [11.7, 269.9] | 20.0 [11.3, 37.3] |
| SEG | name not at the price level | 15 | 7 | 27.6 [18.8, 51.0] | 1.6 | 27.6 [16.9, 51.0] | 27.4 [9.6, 41.9] | 82.7 [29.5, 398.5] | 55.0 | 82.7 [29.5, 398.5] | 27.4 [13.8, 37.5] |
| FROZEN1 | chain name = true name | 16 | 9 | 22.8 [12.7, 33.7] | -13.4 | 12.6 [8.9, 20.5] | 12.6 [8.9, 20.5] | 23.1 [20.0, 33.0] | -22.6 | 13.0 [8.5, 23.8] | 13.0 [8.5, 23.8] |
| FROZEN1 | chain name differs | 21 | 10 | 23.2 [18.0, 35.7] | -3.2 | 23.2 [18.0, 35.7] | 18.1 [3.7, 24.7] | 56.5 [15.0, 226.4] | 2.2 | 53.9 [15.0, 217.0] | 15.2 [4.9, 28.6] |
| FROZEN1 | name not at the price level | 16 | 8 | 26.5 [21.4, 37.8] | -7.4 | 26.5 [20.4, 37.8] | 19.1 [2.2, 24.7] | 77.1 [33.0, 370.4] | 64.1 | 77.1 [33.0, 370.4] | 19.1 [4.2, 28.6] |
| NAM8 | chain name = true name | 16 | 10 | 20.5 [12.7, 31.1] | -6.9 | 15.2 [9.4, 20.9] | 15.2 [9.4, 20.9] | 22.0 [19.1, 28.4] | -13.4 | 18.1 [9.0, 23.2] | 18.1 [9.0, 23.2] |
| NAM8 | chain name differs | 21 | 8 | 13.6 [10.6, 34.8] | -4.1 | 12.9 [10.6, 33.6] | 15.1 [3.7, 24.7] | 20.2 [11.0, 65.1] | -2.9 | 20.2 [11.0, 65.1] | 14.4 [4.2, 30.0] |
| NAM8 | name not at the price level | 11 | 5 | 25.2 [4.1, 42.5] | -22.4 | 22.4 [4.1, 42.5] | 21.7 [4.2, 31.5] | 63.9 [14.1, 297.6] | -2.9 | 63.9 [14.1, 297.6] | 20.0 [4.2, 31.5] |
| GTM_T0 | chain name = true name | 37 | 17 | 19.3 [10.4, 35.8] | 5.2 | 17.1 [8.8, 29.5] | 17.1 [8.8, 29.5] | 26.2 [14.3, 35.7] | 1.6 | 18.7 [11.3, 29.9] | 18.7 [11.3, 29.9] |
| GTM_T2 | chain name = true name | 37 | 17 | 19.4 [10.1, 25.0] | -2.0 | 13.3 [6.8, 23.4] | 13.3 [6.8, 23.4] | 21.7 [10.7, 24.7] | -2.4 | 15.9 [6.4, 22.2] | 15.9 [6.4, 22.2] |
| ORN_T0 | chain name = true name | 37 | 17 | 18.8 [9.6, 34.8] | 5.1 | 17.3 [9.6, 29.2] | 17.3 [9.6, 29.2] | 25.1 [14.7, 35.8] | 1.9 | 18.6 [11.0, 29.2] | 18.6 [11.0, 29.2] |
| ORN_T2 | chain name = true name | 37 | 17 | 19.1 [8.8, 23.8] | -3.2 | 15.1 [7.9, 22.3] | 15.1 [7.9, 22.3] | 21.7 [11.0, 25.6] | -3.2 | 14.8 [8.5, 23.2] | 14.8 [8.5, 23.2] |

Paired inside the subsets, all 46 weighed development objects, line: declared primary (no mass_suspect): P1 / P2 (function with the chain's name minus the chain) and X1 / X2 (function with the true name minus function with the chain's name; extra).

| arm | subset | pair | n | n fam | median APE A | median APE B | diff of medians [CI] | median of diffs [CI] | word |
|---|---|---|---|---|---|---|---|---|---|
| BASE | chain name = true name | P1 | 13 | 7 | 17.3 | 18.8 | -1.5 [-15.1, 0.0] | -0.9 [-14.3, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain name = true name | P2 | 12 | 7 | 17.6 | 28.2 | -10.5 [-21.0, 0.0] | -7.5 [-13.2, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain name differs | P1 | 24 | 11 | 21.5 | 21.5 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain name differs | P2 | 24 | 11 | 43.2 | 43.2 | 0.0 [0.0, 1.4] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain name differs | X1 | 24 | 11 | 18.7 | 21.5 | -2.8 [-13.7, 12.0] | 1.1 [-13.7, 10.4] | DISAGREE |
| BASE | chain name differs | X2 | 24 | 11 | 18.9 | 43.2 | -24.3 [-52.2, 2.2] | -19.9 [-45.1, -2.4] | NO RESOLVABLE DIFFERENCE |
| BASE | name not at the price level | P1 | 17 | 9 | 21.8 | 21.8 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | name not at the price level | P2 | 17 | 9 | 55.3 | 55.3 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | name not at the price level | X1 | 17 | 9 | 26.2 | 21.8 | 4.4 [-18.8, 15.9] | 4.0 [-18.8, 21.3] | NO RESOLVABLE DIFFERENCE |
| BASE | name not at the price level | X2 | 17 | 9 | 26.2 | 55.3 | -29.1 [-73.8, -17.2] | -36.3 [-74.3, -20.6] | BETTER |
| CAP | chain name = true name | P1 | 16 | 10 | 19.1 | 22.8 | -3.7 [-14.0, 1.3] | -0.8 [-12.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | chain name = true name | P2 | 15 | 10 | 19.0 | 23.1 | -4.1 [-14.8, 0.0] | -0.6 [-6.5, 0.0] | BETTER |
| CAP | chain name differs | P1 | 21 | 8 | 12.9 | 13.6 | -0.6 [-14.7, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | chain name differs | P2 | 21 | 8 | 18.0 | 18.0 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | chain name differs | X1 | 21 | 8 | 15.1 | 12.9 | 2.1 [-16.9, 9.6] | -2.6 [-11.0, 5.3] | DISAGREE |
| CAP | chain name differs | X2 | 21 | 8 | 13.8 | 18.0 | -4.2 [-43.9, 8.6] | -6.0 [-28.7, 0.6] | NO RESOLVABLE DIFFERENCE |
| CAP | name not at the price level | P1 | 12 | 6 | 23.8 | 28.8 | -5.0 [-14.8, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | name not at the price level | P2 | 12 | 6 | 46.4 | 46.4 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | name not at the price level | X1 | 12 | 6 | 22.0 | 23.8 | -1.7 [-26.4, 13.3] | -3.6 [-24.6, 15.6] | NO RESOLVABLE DIFFERENCE |
| CAP | name not at the price level | X2 | 12 | 6 | 24.3 | 46.4 | -22.1 [-150.7, 13.3] | -15.5 [-156.4, 5.9] | NO RESOLVABLE DIFFERENCE |
| SEG | chain name = true name | P1 | 15 | 9 | 16.1 | 17.9 | -1.8 [-14.3, 12.2] | -0.9 [-14.3, 1.2] | NO RESOLVABLE DIFFERENCE |
| SEG | chain name = true name | P2 | 14 | 9 | 14.9 | 25.1 | -10.3 [-18.1, 0.5] | -4.7 [-12.8, 1.2] | NO RESOLVABLE DIFFERENCE |
| SEG | chain name differs | P1 | 22 | 10 | 19.0 | 20.0 | -1.0 [-2.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain name differs | P2 | 22 | 10 | 33.5 | 33.5 | 0.0 [-2.6, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain name differs | X1 | 22 | 10 | 20.6 | 19.0 | 1.6 [-13.7, 15.7] | 0.0 [-6.8, 10.1] | NO RESOLVABLE DIFFERENCE |
| SEG | chain name differs | X2 | 22 | 10 | 20.0 | 33.5 | -13.4 [-242.5, 4.1] | -16.3 [-176.1, -1.1] | NO RESOLVABLE DIFFERENCE |
| SEG | name not at the price level | P1 | 15 | 7 | 27.6 | 27.6 | 0.0 [-2.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | name not at the price level | P2 | 15 | 7 | 82.7 | 82.7 | 0.0 [-2.6, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | name not at the price level | X1 | 15 | 7 | 27.4 | 27.6 | -0.2 [-23.6, 16.7] | 0.0 [-18.4, 24.0] | NO RESOLVABLE DIFFERENCE |
| SEG | name not at the price level | X2 | 15 | 7 | 27.4 | 82.7 | -55.3 [-371.1, 4.1] | -36.7 [-371.1, -17.3] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | chain name = true name | P1 | 16 | 9 | 12.6 | 22.8 | -10.3 [-17.0, -0.5] | -5.1 [-13.2, 0.0] | BETTER |
| FROZEN1 | chain name = true name | P2 | 15 | 9 | 13.0 | 23.1 | -10.1 [-18.4, -0.7] | -6.5 [-16.2, -0.1] | BETTER |
| FROZEN1 | chain name differs | P1 | 21 | 10 | 23.2 | 23.2 | 0.0 [-2.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | chain name differs | P2 | 21 | 10 | 53.9 | 56.5 | -2.6 [-2.6, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | chain name differs | X1 | 21 | 10 | 18.1 | 23.2 | -5.1 [-20.0, 1.9] | -4.6 [-7.6, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | chain name differs | X2 | 21 | 10 | 15.2 | 53.9 | -38.7 [-194.3, -7.0] | -30.7 [-198.9, -1.1] | BETTER |
| FROZEN1 | name not at the price level | P1 | 16 | 8 | 26.5 | 26.5 | 0.0 [-1.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | name not at the price level | P2 | 16 | 8 | 77.1 | 77.1 | 0.0 [-19.3, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | name not at the price level | X1 | 16 | 8 | 19.1 | 26.5 | -7.4 [-26.3, -0.4] | -4.6 [-27.5, 0.0] | BETTER |
| FROZEN1 | name not at the price level | X2 | 16 | 8 | 19.1 | 77.1 | -58.0 [-341.8, -16.2] | -46.3 [-338.9, -24.5] | BETTER |
| NAM8 | chain name = true name | P1 | 16 | 10 | 15.2 | 20.5 | -5.3 [-14.3, 0.0] | -0.5 [-12.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | chain name = true name | P2 | 15 | 10 | 18.1 | 22.0 | -3.9 [-14.8, 0.0] | -1.0 [-6.5, 0.0] | BETTER |
| NAM8 | chain name differs | P1 | 21 | 8 | 12.9 | 13.6 | -0.6 [-14.7, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | chain name differs | P2 | 21 | 8 | 20.2 | 20.2 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | chain name differs | X1 | 21 | 8 | 15.1 | 12.9 | 2.1 [-17.2, 10.1] | -3.2 [-11.0, 5.3] | DISAGREE |
| NAM8 | chain name differs | X2 | 21 | 8 | 14.4 | 20.2 | -5.8 [-43.9, 2.7] | -6.0 [-28.7, -1.3] | NO RESOLVABLE DIFFERENCE |
| NAM8 | name not at the price level | P1 | 11 | 5 | 22.4 | 25.2 | -2.8 [-11.1, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | name not at the price level | P2 | 11 | 5 | 63.9 | 63.9 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | name not at the price level | X1 | 11 | 5 | 21.7 | 22.4 | -0.7 [-30.1, 17.6] | -4.7 [-30.1, 20.2] | NO RESOLVABLE DIFFERENCE |
| NAM8 | name not at the price level | X2 | 11 | 5 | 20.0 | 63.9 | -43.9 [-266.1, -0.3] | -17.4 [-269.0, 5.0] | BETTER |
| GTM_T0 | chain name = true name | P1 | 37 | 17 | 17.1 | 19.3 | -2.2 [-11.6, 3.2] | 0.0 [-3.9, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | chain name = true name | P2 | 36 | 17 | 18.7 | 26.2 | -7.5 [-16.0, 1.3] | 0.0 [-12.5, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | chain name = true name | P1 | 37 | 17 | 13.3 | 19.4 | -6.1 [-8.0, 2.4] | 0.0 [-7.9, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | chain name = true name | P2 | 36 | 17 | 15.9 | 21.7 | -5.9 [-11.6, 0.6] | 0.0 [-8.7, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | chain name = true name | P1 | 37 | 17 | 17.3 | 18.8 | -1.5 [-7.2, 1.8] | 0.0 [-2.9, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | chain name = true name | P2 | 36 | 17 | 18.6 | 25.1 | -6.6 [-12.2, 0.1] | 0.0 [-10.5, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | chain name = true name | P1 | 37 | 17 | 15.1 | 19.1 | -4.1 [-8.4, 2.8] | -0.1 [-7.6, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | chain name = true name | P2 | 36 | 17 | 14.8 | 21.7 | -6.9 [-12.8, 0.6] | -0.7 [-6.7, 0.0] | NO RESOLVABLE DIFFERENCE |

#### Table C4.2, after the look: errors split by whether the chain's name is exact, all 46 weighed development objects, line: all weighed objects

function = mode dsh on the arm's own volume.  `name not at the price level` is the part of the not exact items whose name has a different price (price 0).

| arm | subset | n obj | n fam | chain mass APE [95% CI] | chain mass signed | function (chain's name) mass APE [95% CI] | function (true name) mass APE [95% CI] | chain kcal APE [95% CI] | chain kcal signed | function (chain's name) kcal E0 APE [95% CI] | function (true name) kcal E0 APE [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE | chain name = true name | 18 | 10 | 21.7 [6.4, 60.7] | 2.6 | 19.0 [5.8, 53.1] | 19.0 [5.8, 53.1] | 31.0 [16.3, 57.6] | -15.4 | 18.8 [10.0, 57.6] | 18.8 [10.0, 57.6] |
| BASE | chain name differs | 28 | 14 | 22.2 [15.8, 31.7] | 5.5 | 22.2 [15.8, 31.7] | 26.7 [9.8, 38.5] | 46.7 [16.4, 82.7] | 10.1 | 46.7 [17.8, 82.7] | 20.8 [12.6, 37.3] |
| BASE | name not at the price level | 21 | 12 | 23.4 [15.9, 36.5] | 3.4 | 23.4 [15.9, 36.5] | 27.8 [9.6, 44.4] | 55.3 [43.2, 133.9] | 15.9 | 55.3 [43.2, 133.9] | 27.4 [13.8, 44.8] |
| CAP | chain name = true name | 21 | 12 | 24.6 [17.2, 55.4] | -11.9 | 20.0 [12.3, 55.4] | 20.0 [12.3, 55.4] | 24.4 [19.6, 59.0] | -17.7 | 19.5 [9.4, 59.0] | 19.5 [9.4, 59.0] |
| CAP | chain name differs | 25 | 12 | 18.7 [10.8, 33.7] | -3.1 | 13.6 [10.6, 33.7] | 19.1 [6.1, 29.9] | 21.5 [12.7, 71.7] | -1.0 | 21.5 [12.7, 71.7] | 20.0 [5.5, 31.5] |
| CAP | name not at the price level | 16 | 10 | 33.0 [12.6, 42.5] | -17.5 | 28.8 [10.7, 42.5] | 27.0 [11.5, 49.3] | 56.5 [24.5, 159.2] | -1.7 | 56.5 [24.5, 154.9] | 29.2 [13.8, 47.1] |
| SEG | chain name = true name | 19 | 12 | 18.1 [6.2, 59.7] | -0.8 | 17.3 [6.4, 61.7] | 17.3 [6.4, 61.7] | 28.2 [15.4, 50.4] | -12.9 | 15.9 [10.0, 54.5] | 15.9 [10.0, 54.5] |
| SEG | chain name differs | 27 | 14 | 21.8 [12.1, 37.6] | -1.6 | 21.8 [12.1, 37.6] | 26.2 [11.7, 38.5] | 55.0 [19.3, 322.8] | 4.2 | 52.4 [19.3, 322.8] | 21.0 [13.7, 37.7] |
| SEG | name not at the price level | 18 | 9 | 30.8 [24.7, 45.2] | 1.9 | 30.8 [24.7, 45.2] | 28.2 [12.1, 47.6] | 165.0 [31.2, 560.3] | 165.0 | 165.0 [31.2, 560.3] | 28.5 [16.3, 58.7] |
| FROZEN1 | chain name = true name | 21 | 12 | 28.4 [12.7, 37.9] | -14.0 | 14.1 [11.4, 31.4] | 14.1 [11.4, 31.4] | 24.4 [20.0, 38.1] | -22.3 | 20.3 [9.0, 27.1] | 20.3 [9.0, 27.1] |
| FROZEN1 | chain name differs | 25 | 13 | 23.2 [15.7, 35.7] | -3.2 | 23.2 [15.7, 35.7] | 19.1 [6.1, 31.5] | 71.7 [21.4, 203.1] | 2.2 | 71.7 [21.4, 203.1] | 18.1 [5.5, 31.5] |
| FROZEN1 | name not at the price level | 18 | 9 | 26.5 [21.4, 37.8] | -1.9 | 26.5 [20.4, 37.8] | 20.8 [3.2, 28.1] | 83.0 [36.2, 370.4] | 77.1 | 83.0 [36.2, 370.4] | 20.0 [5.5, 31.5] |
| NAM8 | chain name = true name | 21 | 12 | 21.0 [15.3, 55.4] | -8.5 | 18.1 [12.1, 55.4] | 18.1 [12.1, 55.4] | 22.6 [13.4, 59.0] | -12.6 | 18.6 [9.4, 59.0] | 18.6 [9.4, 59.0] |
| NAM8 | chain name differs | 25 | 12 | 18.7 [10.8, 36.2] | -3.1 | 13.6 [10.6, 36.2] | 19.1 [6.1, 35.0] | 28.2 [14.1, 71.7] | -2.9 | 28.2 [14.1, 71.7] | 20.0 [5.5, 37.8] |
| NAM8 | name not at the price level | 15 | 9 | 33.4 [12.6, 42.5] | -12.6 | 25.2 [8.8, 42.5] | 24.7 [6.1, 54.8] | 63.9 [28.2, 159.2] | -2.9 | 63.9 [28.2, 154.9] | 28.6 [14.4, 54.8] |
| GTM_T0 | chain name = true name | 46 | 19 | 25.4 [14.1, 42.5] | 5.8 | 24.1 [10.5, 36.2] | 24.1 [10.5, 36.2] | 30.6 [15.5, 38.4] | 3.7 | 20.0 [13.2, 35.0] | 20.0 [13.2, 35.0] |
| GTM_T2 | chain name = true name | 46 | 19 | 21.0 [11.7, 30.3] | 0.3 | 18.8 [11.7, 28.5] | 18.8 [11.7, 28.5] | 22.3 [16.0, 27.0] | -2.2 | 19.9 [11.3, 27.4] | 19.9 [11.3, 27.4] |
| ORN_T0 | chain name = true name | 46 | 19 | 25.4 [12.9, 40.9] | 5.6 | 24.3 [12.5, 34.0] | 24.3 [12.5, 34.0] | 26.2 [16.3, 37.7] | 2.1 | 20.5 [13.6, 33.4] | 20.5 [13.6, 33.4] |
| ORN_T2 | chain name = true name | 46 | 19 | 20.9 [13.1, 29.2] | -3.7 | 18.2 [11.9, 26.9] | 18.2 [11.9, 26.9] | 22.0 [14.4, 27.8] | -4.2 | 19.0 [11.5, 28.6] | 19.0 [11.5, 28.6] |

Paired inside the subsets, all 46 weighed development objects, line: all weighed objects: P1 / P2 (function with the chain's name minus the chain) and X1 / X2 (function with the true name minus function with the chain's name; extra).

| arm | subset | pair | n | n fam | median APE A | median APE B | diff of medians [CI] | median of diffs [CI] | word |
|---|---|---|---|---|---|---|---|---|---|
| BASE | chain name = true name | P1 | 18 | 10 | 19.0 | 21.7 | -2.7 [-15.1, 0.8] | -0.1 [-12.2, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain name = true name | P2 | 17 | 10 | 18.8 | 31.0 | -12.2 [-17.4, 0.0] | -0.1 [-12.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain name differs | P1 | 28 | 14 | 22.2 | 22.2 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain name differs | P2 | 28 | 14 | 46.7 | 46.7 | 0.0 [0.0, 0.7] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain name differs | X1 | 28 | 14 | 26.7 | 22.2 | 4.4 [-15.3, 15.5] | 1.1 [-10.4, 13.8] | NO RESOLVABLE DIFFERENCE |
| BASE | chain name differs | X2 | 28 | 14 | 20.8 | 46.7 | -25.9 [-53.2, -0.5] | -19.9 [-47.4, -3.2] | BETTER |
| BASE | name not at the price level | P1 | 21 | 12 | 23.4 | 23.4 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | name not at the price level | P2 | 21 | 12 | 55.3 | 55.3 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | name not at the price level | X1 | 21 | 12 | 27.8 | 23.4 | 4.4 [-18.8, 22.0] | 4.0 [-18.8, 23.9] | NO RESOLVABLE DIFFERENCE |
| BASE | name not at the price level | X2 | 21 | 12 | 27.4 | 55.3 | -27.9 [-86.2, -12.4] | -36.3 [-82.6, -19.9] | BETTER |
| CAP | chain name = true name | P1 | 21 | 12 | 20.0 | 24.6 | -4.6 [-13.2, 2.6] | -0.1 [-10.9, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | chain name = true name | P2 | 20 | 12 | 19.5 | 24.4 | -4.8 [-14.8, 0.0] | -0.2 [-6.5, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | chain name differs | P1 | 25 | 12 | 13.6 | 18.7 | -5.1 [-13.7, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | chain name differs | P2 | 25 | 12 | 21.5 | 21.5 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | chain name differs | X1 | 25 | 12 | 19.1 | 13.6 | 5.5 [-14.4, 11.7] | -2.6 [-6.8, 3.9] | DISAGREE |
| CAP | chain name differs | X2 | 25 | 12 | 20.0 | 21.5 | -1.5 [-43.9, 7.6] | -6.5 [-32.3, 0.6] | NO RESOLVABLE DIFFERENCE |
| CAP | name not at the price level | P1 | 16 | 10 | 28.8 | 33.0 | -4.1 [-10.9, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | name not at the price level | P2 | 16 | 10 | 56.5 | 56.5 | 0.0 [-2.1, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | name not at the price level | X1 | 16 | 10 | 27.0 | 28.8 | -1.8 [-17.3, 15.8] | -3.4 [-19.2, 15.6] | NO RESOLVABLE DIFFERENCE |
| CAP | name not at the price level | X2 | 16 | 10 | 29.2 | 56.5 | -27.2 [-121.0, 1.5] | -15.5 [-79.2, 5.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain name = true name | P1 | 19 | 12 | 17.3 | 18.1 | -0.8 [-15.1, 14.2] | -0.1 [-10.1, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain name = true name | P2 | 18 | 12 | 15.9 | 28.2 | -12.3 [-18.1, 8.2] | -2.3 [-12.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain name differs | P1 | 27 | 14 | 21.8 | 21.8 | 0.0 [-2.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain name differs | P2 | 27 | 14 | 52.4 | 55.0 | -2.6 [-2.6, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain name differs | X1 | 27 | 14 | 26.2 | 21.8 | 4.4 [-13.5, 12.0] | 0.0 [-6.2, 9.2] | NO RESOLVABLE DIFFERENCE |
| SEG | chain name differs | X2 | 27 | 14 | 21.0 | 52.4 | -31.4 [-301.8, 0.1] | -17.3 [-269.6, -4.7] | NO RESOLVABLE DIFFERENCE |
| SEG | name not at the price level | P1 | 18 | 9 | 30.8 | 30.8 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | name not at the price level | P2 | 18 | 9 | 165.0 | 165.0 | 0.0 [-2.6, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | name not at the price level | X1 | 18 | 9 | 28.2 | 30.8 | -2.5 [-18.0, 10.9] | 0.0 [-18.0, 24.0] | NO RESOLVABLE DIFFERENCE |
| SEG | name not at the price level | X2 | 18 | 9 | 28.5 | 165.0 | -136.6 [-531.8, -1.6] | -76.1 [-498.7, -17.3] | BETTER |
| FROZEN1 | chain name = true name | P1 | 21 | 12 | 14.1 | 28.4 | -14.3 [-16.5, 0.0] | -2.6 [-11.6, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | chain name = true name | P2 | 20 | 12 | 20.3 | 24.4 | -4.0 [-15.4, -0.4] | -2.6 [-12.1, 0.0] | BETTER |
| FROZEN1 | chain name differs | P1 | 25 | 13 | 23.2 | 23.2 | 0.0 [-2.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | chain name differs | P2 | 25 | 13 | 71.7 | 71.7 | 0.0 [-2.6, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | chain name differs | X1 | 25 | 13 | 19.1 | 23.2 | -4.1 [-17.2, 5.4] | -4.6 [-10.3, 2.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | chain name differs | X2 | 25 | 13 | 18.1 | 71.7 | -53.6 [-174.5, -7.8] | -30.7 [-134.3, -5.1] | BETTER |
| FROZEN1 | name not at the price level | P1 | 18 | 9 | 26.5 | 26.5 | 0.0 [-1.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | name not at the price level | P2 | 18 | 9 | 83.0 | 83.0 | 0.0 [-14.8, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | name not at the price level | X1 | 18 | 9 | 20.8 | 26.5 | -5.6 [-24.9, 3.7] | -4.6 [-27.5, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | name not at the price level | X2 | 18 | 9 | 20.0 | 83.0 | -62.9 [-341.8, -19.9] | -69.0 [-338.9, -30.7] | BETTER |
| NAM8 | chain name = true name | P1 | 21 | 12 | 18.1 | 21.0 | -2.9 [-13.2, 0.5] | 0.0 [-10.9, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | chain name = true name | P2 | 20 | 12 | 18.6 | 22.6 | -4.0 [-15.1, 0.0] | -0.2 [-6.5, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | chain name differs | P1 | 25 | 12 | 13.6 | 18.7 | -5.1 [-14.7, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | chain name differs | P2 | 25 | 12 | 28.2 | 28.2 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | chain name differs | X1 | 25 | 12 | 19.1 | 13.6 | 5.5 [-14.5, 12.0] | -3.2 [-6.8, 3.9] | DISAGREE |
| NAM8 | chain name differs | X2 | 25 | 12 | 20.0 | 28.2 | -8.2 [-43.9, 2.0] | -6.6 [-32.3, -1.3] | NO RESOLVABLE DIFFERENCE |
| NAM8 | name not at the price level | P1 | 15 | 9 | 25.2 | 33.4 | -8.3 [-12.6, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | name not at the price level | P2 | 15 | 9 | 63.9 | 63.9 | 0.0 [-4.3, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | name not at the price level | X1 | 15 | 9 | 24.7 | 25.2 | -0.5 [-21.0, 21.3] | -4.7 [-19.2, 20.2] | NO RESOLVABLE DIFFERENCE |
| NAM8 | name not at the price level | X2 | 15 | 9 | 28.6 | 63.9 | -35.3 [-123.4, -0.3] | -17.4 [-79.2, 5.0] | BETTER |
| GTM_T0 | chain name = true name | P1 | 46 | 19 | 24.1 | 25.4 | -1.3 [-12.3, 2.2] | 0.0 [-1.8, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | chain name = true name | P2 | 45 | 19 | 20.0 | 30.6 | -10.6 [-14.9, 0.1] | 0.0 [-2.3, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | chain name = true name | P1 | 46 | 19 | 18.8 | 21.0 | -2.1 [-8.3, 1.6] | 0.0 [-2.7, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | chain name = true name | P2 | 45 | 19 | 19.9 | 22.3 | -2.4 [-10.0, 1.1] | 0.0 [-4.1, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | chain name = true name | P1 | 46 | 19 | 24.3 | 25.4 | -1.1 [-9.0, 1.2] | 0.0 [-1.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | chain name = true name | P2 | 45 | 19 | 20.5 | 26.2 | -5.7 [-12.2, 0.0] | 0.0 [-4.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | chain name = true name | P1 | 46 | 19 | 18.2 | 20.9 | -2.7 [-7.4, 1.6] | 0.0 [-4.6, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | chain name = true name | P2 | 45 | 19 | 19.0 | 22.0 | -3.0 [-9.4, 2.5] | 0.0 [-6.0, 0.0] | NO RESOLVABLE DIFFERENCE |

#### Reading of part (c), after the look

**How often the chain names the food right.** On the 51 scenes the five arms that run the chain give the true name (exact) in BASE 22 of 51 (43.1 %), SEG 23 of 51 (45.1 %), FROZEN1 25 of 51 (49.0 %), CAP 26 of 51 (51.0 %), NAM8 26 of 51 (51.0 %); at the price level the names are right for BASE 29 (56.9 %), SEG 33 (64.7 %), FROZEN1 33 (64.7 %), CAP 35 (68.6 %), NAM8 36 (70.6 %). The arms with ground-truth masks or oracle names have the true name in all 51 scenes by construction. On the held-out foods (G2, new foods) the chain names the food right in 4 to 6 of 19 scenes (SEG the fewest), on the development objects in 12 to 16 of 27 (BASE the fewest). No arm missed an item (51 of 51 found in every arm), so the line in which a missed item counts as 100 % equals the first line; the extras are BASE 6, CAP 10, SEG 5, FROZEN1 7, NAM8 8, GTM_T0 0, GTM_T2 0, ORN_T0 5, ORN_T2 7. The gate path was the carve path for 50 of 51 scenes and plane closing for 1 in every arm.

**The chain as it runs.** On all 46 weighed objects (line with all weighed objects) the chain's median mass APE is from 20.5 (NAM8) to 24.9 (FROZEN1) over the five chain arms and on the declared primary line from 18.1 (SEG) to 23.2 (FROZEN1); its median kcal E0 APE, declared primary line first, is from 20.8 (CAP) to 32.3 (BASE) and on all weighed objects from 23.1 (CAP) to 37.7 (BASE); its median volume APE is from 13.1 (FROZEN1) to 18.2 (SEG).

**What a wrong name costs.** In mass little: on all weighed objects the chain's median mass APE is 21.7 when the name is exact, 22.2 when it differs and 23.4 when it is not at the price level for BASE, and the function with the true name minus the function with the chain's name (extra pair X1, mass) reads 5 DISAGREE and 5 NO RESOLVABLE DIFFERENCE over the five chain arms and both lines on the items whose name differs, and 1 BETTER and 9 NO RESOLVABLE DIFFERENCE on the items whose name is not at the price level. In kcal a lot: for BASE the chain's median kcal E0 APE on the declared primary line is 28.2 [17.0, 44.1] when the name is exact, 43.2 [16.0, 68.9] when it differs and 55.3 [39.7, 82.7] when it is not at the price level; the function with the true name (X2, kcal E0) reads 3 BETTER and 7 NO RESOLVABLE DIFFERENCE on the not exact items and 7 BETTER and 3 NO RESOLVABLE DIFFERENCE on the items at a different price. The pattern is consistent with a wrong name moving the kcal per 100 g much more than the density that the mass rule takes. The function found a table row for the chain's name in 13 of 46 weighed BASE items (12 the row of the true food, 1 the row of another food; 0 of them held-out items), so for the other items the function priced the chain's name by the shipped rule (Table C0b).

**What the frozen function changes, with the chain's own volume.** The function in mode dsh fed with the chain's name and the volume the arm reported has a point estimate of the median APE below the chain as it runs in 9 of the 10 paired lines (P1 and P2, five chain arms) on the line with all weighed objects and in 10 of 10 on the declared primary line; the words are 10 NO RESOLVABLE DIFFERENCE (all weighed objects) and 10 NO RESOLVABLE DIFFERENCE (declared primary). For BASE, mass: -0.3 [-5.6, 0.2] (NO RESOLVABLE DIFFERENCE), kcal E0: -7.7 [-13.2, 0.0] on the primary line (NO RESOLVABLE DIFFERENCE). In mode s the function reproduces the chain's own mass on every carve-path row (gate above); mode dsh differs from it through the measured rows (the chain's name found one for 13 of 46 BASE items), on the plane-closing path through the volume convention, and for a name `food` through the nutrition. By group, on the line with all weighed objects, the chain's median mass APE is from 18.1 (SEG) to 22.7 (FROZEN1) over the five chain arms on the 27 development objects and from 25.2 (CAP) to 32.9 (FROZEN1) on the 19 held-out foods; the function with the chain's name and the arm's own volume (mode dsh) from 12.9 (NAM8) to 17.3 (SEG) and from 25.2 (CAP) to 32.9 (FROZEN1) (Tables C1.3 to C1.6 of `c_tables.md`).

**With the owner's arm C1.** The owner's arm C1 at T0 (masks sam, sensor ip) has a median volume APE of 9.4 [5.1, 16.8] against 18.2 [11.2, 26.2] for the chain's own volume at BASE (SEG 18.2 [12.4, 26.2]). The function with the chain's name on C1 minus the chain as it runs, BASE: mass -3.0 [-9.9, 2.4] on all weighed objects (NO RESOLVABLE DIFFERENCE) and -5.3 [-10.7, 3.7] on the primary line (NO RESOLVABLE DIFFERENCE), kcal E0 -11.6 [-18.5, 5.7] on the primary line (NO RESOLVABLE DIFFERENCE); SEG: mass -0.5 [-12.7, 5.2] (NO RESOLVABLE DIFFERENCE) on all weighed objects, kcal E0 -8.9 [-18.0, 8.0] on the primary line (NO RESOLVABLE DIFFERENCE). Of the 4 paired lines (BASE and SEG, mass and kcal E0) of each of the two lines the point estimate is lower for the function in 3 on the line with all weighed objects and in 4 on the declared primary line; the words are 1 DISAGREE and 3 NO RESOLVABLE DIFFERENCE on the first and 1 DISAGREE and 3 NO RESOLVABLE DIFFERENCE on the second.

**In plain words.** Over the 28 paired lines of the brief on the 46 weighed objects (P1 to P4, both lines) the words are 2 DISAGREE and 26 NO RESOLVABLE DIFFERENCE: no paired line of the brief resolves a better or a worse, with 46 weighed objects in 19 families and no multiplicity correction. The owner's volume has the lower volume error (9.4 [5.1, 16.8] against 18.2 [11.2, 26.2] for the chain's own volume at BASE), and the mass and kcal lines move with it only within wide intervals. The cost that does resolve is the kcal cost of a name at another price: the function with the true name is BETTER than with the chain's name in 7 of 10 lines on the items whose name is not at the price level.

### 6.5 What is not verified (after the look)

Everything in this subsection is after the look.
- All three analyses are made after the weights of G1, G2 and G3 were read; the choice of the three populations in (a) was made by amendment A3 after the objects that the flag removes were known. The lines are descriptions, not tests, and the order of the three lines in (a) is not a result about new foods until MAIN's sealed set is scored (A3 item 3).
- Part (a) reads the flag as the pool records hold it; the `atwater` flag is a statement about the sheet's kcal, and no check of the weights of the twelve `atwater`-only objects was made here.
- Part (b): every object is priced with a table built without itself, leave-one-object-out (108 of 108 item rows were priced from a row of the object's own category built from the other objects of that category): this is a cross-validation at object level, not a held-out figure, and the 12 families (11 on the primary line) make the intervals wide. No multiplicity correction is applied to the paired lines.
- Part (c): the arms are single runs of the chain, one per scene and arm (no repeated run, no noise estimate); the true name is the category of the scene and `exact` and `price` are MAIN's definitions, not this track's. The 46 weighed objects are 27 development objects (the table's own foods, each priced without itself) and 19 held-out foods with no row, so the two groups answer different questions and the pooled figures mix them; the groups are in `c_tables.md`. Most cells of the exact-name split have fewer than 5 families and are marked.
- The function with the owner's arm C1 uses C1 of the chain's SAM masks at sensor ip for every arm that reads T0, also for the arms with ground-truth masks, whose own masks would give another C1 volume; these rows are descriptive.
- 5 open-licence scenes have no weight and are not scored; 7 rows named `food` are priced by the generic nutrition in the chain and in the function alike; the kcal truth is the sheet kcal, which is the dataset's FNDDS table times the weight (0.9), so every kcal figure is agreement with that table.
- The reference-arm table has no container column: the plate or bowl status of the 51 scenes was not checked (the scope rule is plates only).
- No range (80 % interval) is computed here; the half-widths of the freeze apply to the scoring of section 5 only. Nothing of this section is pushed; the item files carry sheet weights and kcal of MetaFood3D objects, whose licence terms must be checked before any push of this branch (public repository).


## 7. Version 2, developed after the look: density and ranges on the larger universe (stage K7a)

This section is version 2 of the re-pricing function, developed after the look (amendment A4). Version 1 (freeze commit `56eeedee`), its table, its ranges, its scorer and its results are not changed. Every number in this section is a development figure of version 2, after the look. The 243 objects of the larger universe are all development data of version 2. A figure of a protocol is cross-validated at best. The only clean tests of version 2 are data that this track has never read: the 102 other held-out pool meshes (MAIN's new sealed set) and the weighed real session.

### 7.1 What was run

**Commits.** Amendment A4 `e0781b2e`, appended verbatim before anything of version 2 was computed. Module, tests and scripts `d5b8e8a3`. Results `6bdabda8`. This section, `doccheck_a.txt`, the files of gate GA4 and the final `gates_a.json` come in the commit after that, the last of the stage. Nothing under `pipeline/foodscan/` and no existing module was edited. The document checks of stages K5 and K6 are pinned to their own commits and are not changed.

**The universe U2.** The 184 development objects of the sanctioned loader and the 59 objects of `results/par_kcal/frozen/heldout_ids.json` (G1 27, G2 19, G3 13). That is 243 pool objects, and every one has a weight and a volume. The pool is read only through `read_pool_v2` of `pipeline/eval/par_kcal_v2.py`. It takes the ids to read and an allow-list of exactly these 243 ids, bound to a hard-coded sha256. Any other id is refused before anything is read. Every accepted request is logged. The records come from `read_pool_records` of the scorer of section 4, and the `audit_flags` of the same ids are read beside them. The 102 other held-out pool meshes are on no list and were never requested. The objects are built by the helpers of the frozen stages (`make_objects`, `prepare`). The names of the TEST categories are priced inside `heldout_guards_lifted`, which is restored on exit.

**The populations.** An object is mass-ok when its pool record does not carry the audit flag `cat_density`. Mass fits use mass-ok objects only: the table rows, the variance components and the 13 candidate estimators. Mass lines are printed for three populations. (a) The mass-ok objects, the primary line of version 2. (b) All weighed objects. (c) The objects without `mass_suspect`, the definition of sections 1 to 3. The objects of (c) train as part of (a). Kcal is unchanged: its primary line is the objects without `mass_suspect`. Table A1 gives the flags by origin.

**The families.** Families are those of the merge map of section 0.3, applied to the categories that are present in U2. Three families hold more than one category: chicken breast, thighs and wings; tomato and tomato slice; baked potato and sweet potato. `par_kcal_est.Fit` asserts one name per family. The fits therefore receive the family label in the place of the name. No estimator reads the name. A row of the table has one name, asserted for every category. The family of a class estimator takes the shipped kind and the food group of its first training object by id. The variance components t2 and s2 use the family as the group, as in version 1.

**The protocols.** NEW FOOD is leave-one-family-out. It scores S and the 13 estimators of section 0.6 and amendment A2 with the unchanged code of `par_kcal_est` (`run_protocol`, `make_cell`, `paired`, `apply_rule`). The selection rule of section 0.6 is applied unchanged to the mass-ok objects. SEEN FOOD is leave-one-object-out. It scores F, S, D(S) and Dsh(S). The intervals are the family bootstrap of section 0.3 (10000 resamples, `numpy.random.default_rng(20261205)`, a fresh generator per cell). The words are those of section 0.6.

**The table builder.** `build_table_v2(objects, exclude_ids=())` builds the Dsh(S) table from the mass-ok objects. It has the schema and the arithmetic of the builder of version 1. t2 and s2 are estimated again on the objects that build the table. `exclude_ids` removes objects before anything is fitted, for leave-one-object-out and leave-one-family-out pricing. The candidate table is `results/par_kcal/v2_candidate/table.json`, with its sha256 file.

**The ranges.** The six half-widths are built as in section 3. Source `row` takes the SEEN FOOD residuals (table built without the object) and source `shipped rule` the NEW FOOD residuals (table built without the family). Mass uses the mass-ok objects. Kcal uses the objects without `mass_suspect`. Cross-family coverage is computed at 50, 80 and 90 % nominal: the half-width of a family comes from the other families and is applied to that family. It is computed on the declared population and, in addition, on all weighed objects.

**Commands** (through the wrapper, from the worktree): `run_py.sh script results/par_kcal/scripts/k7_run_a.py` runs the gates and then the results, 16.9 seconds for the gates and 27.7 seconds for the results in the last run. `run_py.sh scripti results/par_kcal/scripts/k7_indep_a.py` is the independent check, and with `--tamper` the tamper test. `run_py.sh pytest pipeline/tests/test_par_kcal_v2.py` runs the tests. `run_py.sh scripti results/par_kcal/scripts/k7_gate_a4.py` merges gate GA4. `run_py.sh scripti results/par_kcal/scripts/k7_doccheck_a.py` checks this section.

### 7.2 Gates

All gates pass (`gates_a.json`, `all_pass` true). They were written before any result number of version 2 was read. The run stops at a failed gate.
- **GA1, the new code reproduces version 1.** The new code, restricted to the 184 development objects with the version-1 population (the 166 objects without `mass_suspect`) and the version-1 family labels, reproduces: 62 cells of stage K1 (NEW FOOD for S and the 13 estimators, SEEN FOOD for S, F, the 13 estimators, D(S) and Dsh(S), on the primary and the with-suspect lines), points and interval ends, largest absolute difference 0.0; 58 paired lines, points, interval ends and words, 0.0; the selection (X = S, 13 estimators compared, the same words); the 36 rows of `results/par_kcal/frozen/table.json` (n, geometric mean, S density, m, w and shrunk density), t2 and s2 and the object ids, 0.0; the six half-widths of `results/par_kcal/frozen/halfwidths.json` (n, k, h, and the h at 50 and 90 %), 0.0; and the 18 coverage lines of stage K3 (counts, shares, interval ends), 0.0.
- **GA2, the 59 objects.** For the 46 objects of G1 and G2 the mass of S at the true volume and the kcal values equal `results/par_kcal/heldout/h1_objects.csv`. The largest scaled difference is 4.7e-12, the rounding of the 12 digits of that file. The 13 objects of G3 agree the same way (4.1e-12). No name of the 59 has a row in the frozen table.
- **GA3, the allow-list.** 243 distinct ids were requested, and they are the allow-list (sha256 `1231da50...`). A request for another id raised PermissionError and was not logged. The split file lists 135 held-out pool meshes, 33 of them on the list. The 102 others were never passed to the reader. This was checked by the set difference of ids and split labels only.
- **GA4.** `run_py.sh mod par_kcal_heldout verify` passes: the 17 files of `FREEZE.json` are unchanged. `git diff` against commit `6915c694` shows no existing file changed except `docs/KCAL_STAGE.md`; every other line is an added file. The outputs are in `results/par_kcal/k7/ga4/`.
- **Extras.** The 184 records that the allow-list reader returns equal those of the sanctioned loader (14 fields, 0 differences). `mass_suspect` equals the union of `cat_density` and `atwater` for all 243 objects. The frozen pipeline fingerprint and data files match `FREEZE.json`. With the table built without the object's family, every mode equals S for every object. One audit flag with another name, `typo`, stands on one object, which also carries `cat_density`; it is not used.
- **Independent check.** `k7_indep_a.py` (standard library only) recomputes the relations of the object and prediction files, the SEEN FOOD predictions F, D(S) and Dsh(S) of every object by its own leave-one-object-out fit, every n, family count, median, mean, 90th percentile and median signed error of the cells, every paired point, count and word, the table of version 2 (keys by the frozen normaliser written again, n, geometric mean, S density, m, t2, s2, w, shrunk density, ids, sha256), the residuals, the six half-widths (also at 50 and 90 %), the coverage counts, the comparison with version 1, the flag counts and the selection words: 22319 checks, 0 mismatches (`indep_a.txt`). The tampered copy gives 33 mismatches (`indep_a_tamper.txt`). The bootstrap interval ends and the refits of the 13 candidate estimators are not recomputed.
- **Tests.** 16 passed (`pytest_a.txt`): the allow-list refuses, the guard is lifted and restored (also after an exception), the `mass_ok` logic in three flag formats, the table arithmetic by hand with a family of two categories, `exclude_ids`, identity with the builder of version 1 on a fixture when the population is the same, a table of version 2 priced by the unchanged function, the residual records, the half-widths and the coverage against brute-force loops, and a source guard.

### 7.3 Tables

All tables are copied from `results/par_kcal/k7/tables_a.md`. They are development figures of version 2, after the look.

#### Table A1 (version 2, after the look): the universe U2 by origin and the audit flags

| origin | objects | cat_density | atwater | both | fill | mass_suspect | mass-ok |
|---|---|---|---|---|---|---|---|
| development | 184 | 14 | 6 | 2 | 1 | 18 | 170 |
| G1 | 27 | 1 | 9 | 1 | 0 | 9 | 26 |
| G2 | 19 | 2 | 5 | 1 | 1 | 6 | 17 |
| G3 | 13 | 0 | 1 | 0 | 0 | 1 | 13 |
| all | 243 | 17 | 21 | 4 | 2 | 34 | 226 |

#### Table A1b (version 2, after the look): objects and families by mass population

| population | objects | families |
|---|---|---|
| mass-ok objects (no cat_density flag): the primary line of version 2 | 226 | 51 |
| all weighed objects | 243 | 51 |
| objects without mass_suspect (the definition of sections 1 to 3) | 209 | 46 |

#### Table A2 (version 2, after the look): T1 NEW FOOD (leave-one-family-out) on U2, mass-ok objects, the primary line of version 2: every estimator against the shipped rule S

| estimator | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] | against S: difference of the medians [95% CI] | against S: median of per-object differences [95% CI] | word |
|---|---|---|---|---|---|---|---|---|---|
| S | 226 | 51 | 11.3 [8.5, 14.4] | 15.1 [12.5, 17.8] | 33.5 [29.5, 36.2] | -2.0 [-9.1, 1.3] | - | - | - |
| K | 226 | 51 | 19.6 [15.4, 24.1] | 39.2 [26.5, 53.7] | 113.3 [63.4, 151.3] | 0.4 [-9.2, 16.5] | 8.4 [3.7, 13.4] | 8.7 [5.5, 15.8] | WORSE |
| Mk | 226 | 51 | 18.1 [11.5, 23.6] | 27.8 [19.6, 37.2] | 70.8 [37.7, 101.2] | 0.1 [-6.9, 7.9] | 6.8 [1.0, 11.6] | 3.6 [1.0, 8.0] | WORSE |
| Mg | 226 | 51 | 15.2 [11.3, 24.6] | 22.2 [17.1, 28.0] | 50.2 [40.2, 58.7] | -1.1 [-6.2, 5.1] | 4.0 [-0.2, 12.7] | 5.4 [0.9, 12.8] | NO RESOLVABLE DIFFERENCE |
| C0 | 226 | 51 | 27.1 [15.9, 56.5] | 68.1 [43.7, 95.2] | 210.5 [110.8, 271.8] | 27.1 [15.9, 56.5] | 15.8 [4.2, 44.9] | 14.9 [1.8, 39.6] | WORSE |
| C1a | 226 | 51 | 21.9 [16.9, 26.9] | 47.0 [30.2, 65.9] | 146.3 [67.1, 194.9] | 0.6 [-8.8, 24.1] | 10.6 [5.5, 15.6] | 11.2 [7.4, 17.8] | WORSE |
| C1k | 226 | 51 | 19.4 [12.2, 24.4] | 31.9 [21.7, 43.4] | 88.0 [42.9, 125.0] | 0.3 [-7.2, 8.3] | 8.1 [2.1, 12.5] | 5.9 [2.1, 8.3] | WORSE |
| C1g | 226 | 51 | 17.6 [12.9, 26.2] | 24.2 [18.7, 30.3] | 54.3 [40.7, 68.4] | -1.1 [-9.3, 6.3] | 6.3 [0.8, 14.2] | 8.2 [1.7, 13.1] | WORSE |
| Bsc | 226 | 51 | 15.1 [11.5, 19.3] | 17.3 [14.3, 20.3] | 34.0 [28.6, 39.6] | -3.9 [-8.9, 1.8] | 3.9 [0.8, 7.9] | 3.3 [-0.3, 6.6] | WORSE |
| Gsc | 226 | 51 | 12.0 [9.0, 16.6] | 16.9 [13.6, 20.9] | 35.4 [31.1, 46.8] | -1.4 [-8.8, 2.0] | 0.7 [0.0, 3.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| Sk | 226 | 51 | 12.2 [9.2, 16.8] | 15.9 [13.1, 19.0] | 36.2 [29.6, 42.0] | -0.4 [-5.0, 4.5] | 0.9 [-1.2, 4.6] | -0.1 [-2.6, 0.9] | DISAGREE |
| Sg | 226 | 51 | 15.1 [10.3, 19.7] | 18.0 [14.6, 21.5] | 36.9 [32.5, 42.1] | 1.1 [-4.9, 8.4] | 3.8 [-0.3, 8.4] | 0.1 [-1.8, 5.3] | NO RESOLVABLE DIFFERENCE |
| W | 226 | 51 | 10.9 [8.0, 14.1] | 16.2 [12.2, 21.3] | 34.6 [27.6, 67.6] | 1.1 [-2.3, 5.6] | -0.4 [-2.5, 2.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| Bsm | 226 | 51 | 14.8 [9.9, 18.8] | 16.5 [13.7, 19.4] | 33.4 [28.4, 36.6] | -2.8 [-8.5, 1.6] | 3.6 [-0.1, 7.4] | 1.5 [-1.9, 6.1] | NO RESOLVABLE DIFFERENCE |

#### Table A2b (version 2, after the look): T1 NEW FOOD (leave-one-family-out) on U2, all weighed objects: every estimator against the shipped rule S

| estimator | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] | against S: difference of the medians [95% CI] | against S: median of per-object differences [95% CI] | word |
|---|---|---|---|---|---|---|---|---|---|
| S | 243 | 51 | 11.9 [9.3, 14.8] | 17.3 [14.2, 21.0] | 35.1 [31.1, 39.9] | -2.2 [-9.1, 1.4] | - | - | - |
| K | 243 | 51 | 19.6 [15.4, 24.1] | 39.3 [27.2, 53.1] | 113.3 [64.6, 147.0] | 2.8 [-8.2, 16.5] | 7.7 [3.1, 12.7] | 8.4 [4.8, 15.3] | WORSE |
| Mk | 243 | 51 | 18.5 [11.8, 23.9] | 29.0 [21.3, 37.8] | 77.5 [38.4, 101.3] | 0.5 [-6.4, 9.0] | 6.6 [0.4, 11.4] | 3.5 [1.0, 7.9] | WORSE |
| Mg | 243 | 51 | 15.8 [12.7, 24.6] | 24.0 [18.7, 29.6] | 51.2 [42.5, 65.7] | 0.0 [-5.9, 7.3] | 4.0 [0.2, 12.4] | 5.4 [0.8, 12.5] | WORSE |
| C0 | 243 | 51 | 27.9 [18.0, 55.4] | 68.6 [45.5, 94.2] | 206.6 [125.9, 263.3] | 27.9 [18.0, 55.4] | 16.0 [5.9, 43.7] | 14.8 [2.7, 37.0] | WORSE |
| C1a | 243 | 51 | 21.6 [16.9, 26.7] | 46.6 [30.8, 64.7] | 143.2 [79.2, 188.1] | 1.4 [-7.2, 23.3] | 9.7 [4.7, 14.9] | 10.3 [6.8, 16.7] | WORSE |
| C1k | 243 | 51 | 19.8 [12.5, 24.7] | 32.8 [23.3, 43.7] | 94.7 [43.7, 127.1] | 0.6 [-6.6, 8.7] | 8.0 [1.5, 12.3] | 5.5 [2.0, 8.3] | WORSE |
| C1g | 243 | 51 | 18.5 [13.5, 26.3] | 25.8 [20.2, 31.8] | 54.6 [42.9, 70.4] | -0.8 [-8.3, 7.4] | 6.6 [1.1, 13.8] | 8.1 [1.7, 13.0] | WORSE |
| Bsc | 243 | 51 | 15.7 [12.4, 19.6] | 19.2 [15.6, 23.0] | 34.7 [30.3, 42.4] | -3.7 [-8.5, 2.2] | 3.8 [0.6, 7.5] | 3.2 [-0.4, 6.0] | WORSE |
| Gsc | 243 | 51 | 12.6 [9.7, 16.7] | 19.0 [15.2, 23.4] | 36.9 [32.9, 49.1] | -1.4 [-8.9, 2.0] | 0.7 [0.0, 2.8] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| Sk | 243 | 51 | 12.5 [9.8, 17.0] | 18.0 [14.5, 21.8] | 38.2 [30.8, 44.4] | 0.0 [-4.9, 4.5] | 0.6 [-1.4, 4.4] | -0.1 [-2.6, 0.8] | DISAGREE |
| Sg | 243 | 51 | 15.2 [10.5, 20.5] | 20.8 [16.1, 26.5] | 40.0 [35.5, 46.0] | 1.2 [-4.1, 8.4] | 3.4 [-0.3, 8.2] | 0.1 [-1.7, 5.3] | NO RESOLVABLE DIFFERENCE |
| W | 243 | 51 | 11.9 [9.2, 14.8] | 19.1 [14.5, 24.5] | 40.1 [30.8, 68.7] | 1.4 [-1.8, 6.5] | 0.0 [-2.2, 2.2] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| Bsm | 243 | 51 | 15.7 [10.9, 18.9] | 18.4 [15.1, 22.2] | 34.4 [29.7, 41.4] | -2.3 [-7.9, 2.6] | 3.8 [0.0, 7.0] | 0.9 [-2.0, 5.8] | NO RESOLVABLE DIFFERENCE |

#### Table A2c (version 2, after the look): T1 NEW FOOD (leave-one-family-out) on U2, objects without mass_suspect (the definition of sections 1 to 3): every estimator against the shipped rule S

| estimator | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] | against S: difference of the medians [95% CI] | against S: median of per-object differences [95% CI] | word |
|---|---|---|---|---|---|---|---|---|---|
| S | 209 | 46 | 10.5 [7.7, 13.2] | 14.0 [11.6, 16.5] | 30.8 [27.2, 34.6] | -1.4 [-8.4, 1.9] | - | - | - |
| K | 209 | 46 | 20.2 [15.8, 25.5] | 41.0 [27.4, 56.9] | 117.7 [64.6, 151.3] | 1.7 [-8.7, 18.1] | 9.7 [5.2, 14.9] | 9.2 [7.0, 16.5] | WORSE |
| Mk | 209 | 46 | 18.6 [10.7, 24.3] | 28.5 [19.8, 38.8] | 74.4 [37.7, 101.3] | 1.7 [-6.3, 9.8] | 8.1 [1.1, 12.8] | 4.3 [1.9, 8.8] | WORSE |
| Mg | 209 | 46 | 15.9 [11.3, 25.3] | 22.7 [17.3, 28.7] | 50.1 [39.2, 61.3] | -1.9 [-7.8, 5.2] | 5.5 [0.9, 14.3] | 6.2 [2.2, 13.4] | WORSE |
| C0 | 209 | 46 | 27.9 [15.9, 61.2] | 71.6 [45.5, 101.7] | 218.0 [117.0, 280.4] | 27.9 [15.9, 61.2] | 17.4 [5.0, 49.8] | 15.5 [5.1, 45.2] | WORSE |
| C1a | 209 | 46 | 22.4 [17.1, 28.1] | 49.5 [31.8, 70.3] | 152.2 [72.1, 201.7] | 1.4 [-8.8, 27.8] | 11.9 [7.0, 17.6] | 13.0 [7.6, 18.2] | WORSE |
| C1k | 209 | 46 | 19.5 [12.2, 24.4] | 32.8 [21.9, 45.6] | 92.5 [42.4, 130.2] | 1.9 [-6.1, 11.8] | 9.0 [2.9, 13.2] | 7.2 [2.7, 10.0] | WORSE |
| C1g | 209 | 46 | 18.5 [12.6, 27.0] | 24.7 [18.8, 31.3] | 54.4 [40.1, 69.2] | -1.5 [-9.8, 6.3] | 8.0 [2.3, 15.8] | 9.4 [3.8, 13.7] | WORSE |
| Bsc | 209 | 46 | 14.8 [8.9, 19.4] | 17.1 [13.9, 20.5] | 34.1 [28.2, 41.2] | -3.2 [-7.9, 2.9] | 4.4 [0.5, 8.3] | 3.7 [-0.2, 6.9] | WORSE |
| Gsc | 209 | 46 | 11.4 [8.1, 14.9] | 16.0 [12.5, 20.0] | 34.3 [29.0, 45.2] | -0.3 [-7.5, 2.2] | 0.9 [0.0, 2.6] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| Sk | 209 | 46 | 11.5 [8.1, 16.3] | 15.2 [12.2, 18.4] | 34.6 [28.4, 41.7] | 0.3 [-4.0, 6.0] | 1.0 [-1.4, 4.3] | -0.1 [-2.4, 0.9] | DISAGREE |
| Sg | 209 | 46 | 13.7 [9.5, 18.4] | 17.4 [13.7, 21.1] | 36.6 [31.7, 42.1] | 1.3 [-2.3, 9.1] | 3.3 [-0.9, 7.6] | 0.6 [-1.5, 5.9] | NO RESOLVABLE DIFFERENCE |
| W | 209 | 46 | 10.4 [7.5, 13.2] | 15.3 [11.3, 20.9] | 33.6 [26.8, 66.1] | 0.4 [-3.6, 3.4] | -0.1 [-1.9, 2.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| Bsm | 209 | 46 | 14.0 [8.9, 18.7] | 16.2 [13.2, 19.4] | 33.7 [27.9, 37.6] | -2.1 [-7.4, 2.9] | 3.5 [-0.5, 7.6] | 2.7 [-1.5, 6.7] | NO RESOLVABLE DIFFERENCE |

Line of S on the old universe (version 1, stage K1, 166 objects without `mass_suspect`, 36 families, new food): median APE 10.6 [7.5, 13.9] (`results/par_kcal/k1/tables.json`).

#### Table A2s (version 2, after the look): what the selection rule of 0.6 returned on U2

X2 = S. The rule was applied to the mass-ok objects; 13 estimators were compared with S (K, Mk, Mg, C0, C1a, C1k, C1g, Bsc, Gsc, Sk, Sg, W, Bsm). BETTER: none.

| population | BETTER | WORSE | DISAGREE | NO RESOLVABLE DIFFERENCE |
|---|---|---|---|---|
| mass-ok objects (no cat_density flag): the primary line of version 2 | 0 | 7: K, Mk, C0, C1a, C1k, C1g, Bsc | 1: Sk | 5: Mg, Gsc, Sg, W, Bsm |
| all weighed objects | 0 | 8: K, Mk, Mg, C0, C1a, C1k, C1g, Bsc | 1: Sk | 4: Gsc, Sg, W, Bsm |
| objects without mass_suspect (the definition of sections 1 to 3) | 0 | 8: K, Mk, Mg, C0, C1a, C1k, C1g, Bsc | 1: Sk | 4: Gsc, Sg, W, Bsm |

#### Table A3 (version 2, after the look): T2 SEEN FOOD (leave-one-object-out) on U2, mass-ok objects, the primary line of version 2: F, X2 = S, D(S) and Dsh(S) against the shipped rule S

| estimator | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] | against S: difference of the medians [95% CI] | against S: median of per-object differences [95% CI] | word |
|---|---|---|---|---|---|---|---|---|---|
| S | 226 | 51 | 11.3 [8.5, 14.4] | 15.1 [12.5, 17.8] | 33.5 [29.5, 36.2] | -2.0 [-9.1, 1.3] | - | - | - |
| F | 222 | 47 | 5.9 [4.1, 8.4] | 10.1 [7.9, 12.5] | 25.0 [18.9, 31.0] | 0.4 [-0.4, 0.9] | -5.4 [-8.6, -2.3] | -2.6 [-6.8, -1.0] | BETTER |
| D(S) | 226 | 51 | 5.7 [4.2, 8.7] | 9.9 [7.8, 12.3] | 24.1 [18.8, 31.2] | 0.2 [-0.8, 0.7] | -5.6 [-8.5, -2.1] | -2.5 [-6.6, -1.0] | BETTER |
| Dsh(S) | 226 | 51 | 6.4 [5.0, 9.0] | 9.9 [8.0, 12.0] | 22.4 [18.4, 30.5] | -1.2 [-2.5, 0.0] | -4.9 [-7.2, -1.8] | -3.3 [-7.6, -1.4] | BETTER |

#### Table A3b (version 2, after the look): T2 SEEN FOOD (leave-one-object-out) on U2, all weighed objects: F, X2 = S, D(S) and Dsh(S) against the shipped rule S

| estimator | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] | against S: difference of the medians [95% CI] | against S: median of per-object differences [95% CI] | word |
|---|---|---|---|---|---|---|---|---|---|
| S | 243 | 51 | 11.9 [9.3, 14.8] | 17.3 [14.2, 21.0] | 35.1 [31.1, 39.9] | -2.2 [-9.1, 1.4] | - | - | - |
| F | 239 | 49 | 6.7 [4.6, 8.9] | 12.7 [9.7, 16.6] | 30.7 [23.4, 37.9] | 0.6 [-0.1, 1.1] | -5.2 [-8.4, -2.3] | -2.5 [-6.7, -1.0] | BETTER |
| D(S) | 243 | 51 | 6.9 [4.7, 9.5] | 12.5 [9.6, 16.3] | 28.9 [21.8, 35.3] | 0.3 [-0.4, 0.8] | -5.0 [-8.3, -2.2] | -2.4 [-6.4, -0.9] | BETTER |
| Dsh(S) | 243 | 51 | 7.6 [5.4, 9.2] | 12.5 [9.7, 16.1] | 26.5 [19.8, 35.5] | -0.8 [-2.2, 0.1] | -4.2 [-6.8, -1.8] | -3.1 [-7.2, -1.4] | BETTER |

#### Table A3c (version 2, after the look): T2 SEEN FOOD (leave-one-object-out) on U2, objects without mass_suspect (the definition of sections 1 to 3): F, X2 = S, D(S) and Dsh(S) against the shipped rule S

| estimator | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] | against S: difference of the medians [95% CI] | against S: median of per-object differences [95% CI] | word |
|---|---|---|---|---|---|---|---|---|---|
| S | 209 | 46 | 10.5 [7.7, 13.2] | 14.0 [11.6, 16.5] | 30.8 [27.2, 34.6] | -1.4 [-8.4, 1.9] | - | - | - |
| F | 206 | 43 | 5.9 [4.1, 8.3] | 9.9 [7.7, 12.4] | 24.5 [18.7, 31.2] | 0.5 [-0.6, 1.1] | -4.5 [-7.4, -2.0] | -2.4 [-5.3, -0.7] | BETTER |
| D(S) | 209 | 46 | 5.7 [4.3, 8.6] | 9.8 [7.7, 12.1] | 23.6 [18.4, 31.2] | 0.3 [-0.8, 0.8] | -4.7 [-7.3, -1.8] | -2.3 [-4.9, -0.6] | BETTER |
| Dsh(S) | 209 | 46 | 6.3 [4.8, 8.7] | 9.5 [7.5, 11.6] | 21.1 [17.7, 27.4] | -0.4 [-1.7, 0.3] | -4.2 [-6.6, -1.7] | -2.9 [-6.5, -1.3] | BETTER |

Extra pair, mass-ok objects: Dsh(S) minus D(S): difference of the medians 0.7 [-0.6, 2.2], median of per-object differences 0.0 [-0.2, 0.2], word DISAGREE.

Line of Dsh(S) on the old universe (version 1, stage K1, 166 objects, 36 families, seen food): median APE 6.1 [4.6, 10.0].

#### Table A3d (version 2, after the look): T2 SEEN FOOD on U2, mass-ok objects, by shipped kind: median APE [95% CI]; Dsh(S) against S

| kind | n obj | n fam | S | F | D(S) | Dsh(S) | Dsh(S) minus S: difference of the medians [95% CI] | word |
|---|---|---|---|---|---|---|---|---|
| pieces | 123 | 28 | 17.6 [12.9, 24.7] | 10.1 [7.2, 14.1] | 10.5 [7.3, 13.8] | 10.0 [8.6, 12.9] | -7.6 [-14.8, -2.6] | BETTER |
| pile | 13 | 6 | 29.7 [11.9, 31.5] | 1.9 [1.1, 19.1] (n=11) | 3.0 [1.3, 17.9] | 8.7 [5.3, 16.7] | -21.0 [-26.2, 2.6] | NO RESOLVABLE DIFFERENCE |
| puree | 7 | 1† | 4.8 [4.8, 4.8] | 4.8 [4.8, 4.8] | 5.3 [5.3, 5.3] | 5.0 [5.0, 5.0] | 0.2 [0.2, 0.2] | not assessed (fewer than 5 families) |
| single | 51 | 12 | 2.9 [1.4, 4.9] | 2.7 [2.0, 4.9] (n=49) | 3.0 [2.0, 5.4] | 2.5 [1.7, 5.2] | -0.4 [-1.8, 2.1] | NO RESOLVABLE DIFFERENCE |
| solid | 32 | 5 | 10.5 [5.9, 14.2] | 3.5 [3.2, 5.4] | 3.4 [3.1, 5.5] | 4.0 [2.8, 5.1] | -6.6 [-10.0, -2.2] | BETTER |

#### Table A3e (version 2, after the look): T2 SEEN FOOD on U2, mass-ok objects, by origin of the object (development, G1, G2, G3): median APE [95% CI]; Dsh(S) against S

| origin | n obj | n fam | S | F | D(S) | Dsh(S) | Dsh(S) minus S: difference of the medians [95% CI] | word |
|---|---|---|---|---|---|---|---|---|
| development | 170 | 37 | 11.2 [7.6, 14.5] | 5.4 [3.6, 8.4] (n=169) | 5.5 [3.5, 8.9] | 6.2 [4.7, 9.1] | -5.0 [-7.7, -1.7] | BETTER |
| G1 | 26 | 10 | 7.9 [2.9, 22.2] | 9.0 [2.0, 13.9] | 8.8 [2.0, 14.6] | 9.1 [2.4, 18.4] | 1.2 [-12.9, 4.7] | DISAGREE |
| G2 | 17 | 7 | 14.2 [6.5, 42.3] | 4.3 [3.4, 28.3] (n=14) | 4.7 [3.4, 17.0] | 6.2 [3.3, 16.0] | -8.0 [-34.6, -0.5] | BETTER |
| G3 | 13 | 4† | 18.7 [12.5, 31.0] | 7.9 [2.2, 10.1] | 7.8 [1.7, 10.5] | 8.7 [8.1, 9.2] | -10.0 [-21.8, -4.4] | not assessed (fewer than 5 families) |

#### Table A4 (version 2, after the look): T3 the candidate table of version 2 (Dsh(S), rows from the mass-ok objects of U2)

55 rows from 226 mass-ok objects (`results/par_kcal/v2_candidate/table.json`, sha256 `352a3d3422a5275d206bfb19d50e1de149a4bdfe3b38b44140f9c1a120a63ee2`). Variance of ln(true / S) over the mass-ok objects, one-way random-effects estimate with the family as the group: between families t2 = 0.0301 (sd 0.173), within families s2 = 0.0168 (sd 0.130); w = n t2 / (n t2 + s2) runs from 0.641 to 0.935 (median 0.877). Densities in g/mL; shrunk density = S exp(w m).

| category | name | n | geometric-mean true density | S density | m | w | shrunk density |
|---|---|---|---|---|---|---|---|
| Apple | apple | 6 | 0.849 | 0.850 | -0.001 | 0.915 | 0.849 |
| Asparagus | asparagus | 2 | 0.925 | 0.528 | 0.561 | 0.781 | 0.818 |
| Avocado | avocado | 3 | 0.991 | 1.000 | -0.009 | 0.843 | 0.992 |
| Bagel | bagel | 8 | 0.362 | 0.450 | -0.218 | 0.935 | 0.367 |
| Baked_Potato | baked potato | 6 | 1.020 | 1.080 | -0.057 | 0.915 | 1.025 |
| Banana | banana | 7 | 0.954 | 0.980 | -0.027 | 0.926 | 0.956 |
| Bell Pepper | bell pepper | 3 | 0.853 | 0.630 | 0.303 | 0.843 | 0.813 |
| Breaded_Fish | breaded fish | 7 | 0.758 | 0.739 | 0.025 | 0.926 | 0.757 |
| Broccoli | broccoli | 7 | 0.593 | 0.659 | -0.106 | 0.926 | 0.597 |
| Burger | burger | 5 | 0.519 | 0.571 | -0.096 | 0.899 | 0.524 |
| Cabbage | cabbage | 3 | 0.640 | 0.634 | 0.010 | 0.843 | 0.639 |
| Cake | cake | 4 | 0.676 | 0.415 | 0.488 | 0.877 | 0.636 |
| Carrot | carrot | 4 | 1.008 | 1.050 | -0.041 | 0.877 | 1.013 |
| Cauliflower | cauliflower | 3 | 0.807 | 0.524 | 0.432 | 0.843 | 0.754 |
| Chicken_breast | chicken breast | 3 | 0.667 | 0.913 | -0.314 | 0.843 | 0.701 |
| Chicken_thighs | chicken thighs | 3 | 0.874 | 0.913 | -0.044 | 0.843 | 0.880 |
| Chicken_wings | chicken wings | 3 | 0.840 | 0.739 | 0.127 | 0.843 | 0.823 |
| Cinnamon_Roll | cinnamon roll | 6 | 0.391 | 0.433 | -0.102 | 0.915 | 0.395 |
| Cookies | cookies | 5 | 0.765 | 0.600 | 0.243 | 0.899 | 0.746 |
| Corn dog | corn dog | 5 | 0.687 | 0.800 | -0.152 | 0.899 | 0.698 |
| Corn_Stick | corn stick | 4 | 0.926 | 0.630 | 0.386 | 0.877 | 0.884 |
| Crab cake | crab cake | 4 | 0.797 | 1.000 | -0.227 | 0.877 | 0.820 |
| Croissant | croissant | 4 | 0.267 | 0.250 | 0.067 | 0.877 | 0.265 |
| Cucumber | cucumber | 1 | 1.034 | 1.000 | 0.033 | 0.641 | 1.022 |
| Doughnut | doughnut | 6 | 0.434 | 0.433 | 0.002 | 0.915 | 0.434 |
| Edamame | edamame | 1 | 0.812 | 0.676 | 0.184 | 0.641 | 0.760 |
| Egg | egg | 3 | 1.038 | 1.030 | 0.008 | 0.843 | 1.037 |
| Falafel | falafel | 4 | 0.884 | 0.800 | 0.100 | 0.877 | 0.873 |
| Green_Bean | green bean | 3 | 0.994 | 0.528 | 0.632 | 0.843 | 0.900 |
| Kiwi | kiwi | 4 | 1.010 | 1.000 | 0.010 | 0.877 | 1.009 |
| Lasagna | lasagna | 1 | 0.853 | 0.955 | -0.112 | 0.641 | 0.889 |
| Lobster | lobster | 2 | 0.611 | 0.571 | 0.067 | 0.781 | 0.602 |
| Mango | mango | 5 | 0.981 | 1.000 | -0.019 | 0.899 | 0.983 |
| Meatloaf | meatloaf | 5 | 1.085 | 0.922 | 0.163 | 0.899 | 1.068 |
| Melons | melons | 6 | 0.884 | 0.676 | 0.269 | 0.915 | 0.864 |
| Muffin | muffin | 5 | 0.539 | 0.400 | 0.299 | 0.899 | 0.523 |
| Omelet | omelet | 7 | 0.904 | 0.930 | -0.029 | 0.926 | 0.906 |
| Onion | onion | 3 | 0.919 | 0.676 | 0.307 | 0.843 | 0.876 |
| Pancake | pancake | 5 | 0.521 | 0.433 | 0.185 | 0.899 | 0.511 |
| Pasta_mixed_dishes | pasta mixed dishes | 2 | 0.800 | 0.675 | 0.170 | 0.781 | 0.771 |
| Peach | peach | 1 | 0.946 | 1.000 | -0.056 | 0.641 | 0.965 |
| Pie | pie | 6 | 0.810 | 0.790 | 0.026 | 0.915 | 0.809 |
| Pizza | pizza | 3 | 0.523 | 0.550 | -0.050 | 0.843 | 0.527 |
| Pork_Chop | pork chop | 3 | 1.046 | 0.922 | 0.126 | 0.843 | 1.025 |
| Salmon_Grill | salmon grill | 8 | 1.062 | 0.913 | 0.151 | 0.935 | 1.052 |
| Sausages | sausages | 3 | 1.073 | 1.000 | 0.070 | 0.843 | 1.061 |
| Shrimp | shrimp | 2 | 0.732 | 0.541 | 0.302 | 0.781 | 0.685 |
| Strawberry | strawberry | 3 | 0.878 | 0.609 | 0.365 | 0.843 | 0.829 |
| Sweet Potato | sweet potato | 3 | 1.060 | 1.100 | -0.037 | 0.843 | 1.066 |
| Tofu | tofu | 4 | 0.892 | 1.048 | -0.161 | 0.877 | 0.910 |
| Tomato | tomato | 5 | 1.097 | 1.000 | 0.093 | 0.899 | 1.087 |
| Tomato_slice | tomato slice | 4 | 1.013 | 0.761 | 0.286 | 0.877 | 0.978 |
| Tortilla | tortilla | 2 | 0.442 | 0.500 | -0.124 | 0.781 | 0.454 |
| Waffle | waffle | 6 | 0.464 | 0.433 | 0.069 | 0.915 | 0.461 |
| Yeast_bread | yeast bread | 5 | 0.324 | 0.280 | 0.145 | 0.899 | 0.319 |

#### Table A4b (version 2, after the look): the rows of version 2 against version 1, per category

Density in g/mL. Version-1 density = the row of the frozen table (`row`) or the shipped rule S (`shipped rule`) for the category's name; version-2 row = the shrunk density of the table above. n = objects that build the version-2 row (mass-ok); n(all) = objects of the category in U2.

| category | origins | n(all) | n | geometric-mean true density | S density | version-1 density | version-1 source | version-2 row | w | shipped kind | new row |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Apple | development | 7 | 6 | 0.849 | 0.850 | 0.849 | row | 0.849 | 0.915 | single |  |
| Asparagus | G2 | 2 | 2 | 0.925 | 0.528 | 0.528 | shipped rule | 0.818 | 0.781 | pieces | yes |
| Avocado | G1 | 3 | 3 | 0.991 | 1.000 | 1.000 | shipped rule | 0.992 | 0.843 | single | yes |
| Bagel | G1+G3 | 8 | 8 | 0.362 | 0.450 | 0.450 | shipped rule | 0.367 | 0.935 | pieces | yes |
| Baked_Potato | G1+G3 | 6 | 6 | 1.020 | 1.080 | 1.080 | shipped rule | 1.025 | 0.915 | single | yes |
| Banana | development | 7 | 7 | 0.954 | 0.980 | 0.956 | row | 0.956 | 0.926 | single |  |
| Bell Pepper | G1 | 3 | 3 | 0.853 | 0.630 | 0.630 | shipped rule | 0.813 | 0.843 | pieces | yes |
| Breaded_Fish | development | 9 | 7 | 0.758 | 0.739 | 0.756 | row | 0.757 | 0.926 | solid |  |
| Broccoli | development | 7 | 7 | 0.593 | 0.659 | 0.598 | row | 0.597 | 0.926 | pieces |  |
| Burger | development | 6 | 5 | 0.519 | 0.571 | 0.525 | row | 0.524 | 0.899 | pieces |  |
| Cabbage | G1 | 3 | 3 | 0.640 | 0.634 | 0.634 | shipped rule | 0.639 | 0.843 | pieces | yes |
| Cake | development | 4 | 4 | 0.676 | 0.415 | 0.628 | row | 0.636 | 0.877 | pieces |  |
| Carrot | development | 6 | 4 | 1.008 | 1.050 | 1.014 | row | 1.013 | 0.877 | single |  |
| Cauliflower | G1+G3 | 4 | 3 | 0.807 | 0.524 | 0.524 | shipped rule | 0.754 | 0.843 | pieces | yes |
| Chicken_breast | G2 | 3 | 3 | 0.667 | 0.913 | 0.913 | shipped rule | 0.701 | 0.843 | solid | yes |
| Chicken_thighs | G2 | 3 | 3 | 0.874 | 0.913 | 0.913 | shipped rule | 0.880 | 0.843 | solid | yes |
| Chicken_wings | G1 | 3 | 3 | 0.840 | 0.739 | 0.739 | shipped rule | 0.823 | 0.843 | solid | yes |
| Cinnamon_Roll | development | 7 | 6 | 0.391 | 0.433 | 0.395 | row | 0.395 | 0.915 | pieces |  |
| Cookies | development | 5 | 5 | 0.765 | 0.600 | 0.742 | row | 0.746 | 0.899 | pieces |  |
| Corn dog | development | 5 | 5 | 0.687 | 0.800 | 0.700 | row | 0.698 | 0.899 | pieces |  |
| Corn_Stick | development | 6 | 4 | 0.926 | 0.630 | 0.630 | shipped rule | 0.884 | 0.877 | pile | yes |
| Crab cake | development | 4 | 4 | 0.797 | 1.000 | 0.825 | row | 0.820 | 0.877 | pieces |  |
| Croissant | development | 5 | 4 | 0.267 | 0.250 | 0.265 | row | 0.265 | 0.877 | pieces |  |
| Cucumber | G2 | 2 | 1 | 1.034 | 1.000 | 1.000 | shipped rule | 1.022 | 0.641 | single | yes |
| Doughnut | development | 6 | 6 | 0.434 | 0.433 | 0.434 | row | 0.434 | 0.915 | pieces |  |
| Edamame | G2 | 1 | 1 | 0.812 | 0.676 | 0.676 | shipped rule | 0.760 | 0.641 | pile | yes |
| Egg | G1 | 3 | 3 | 1.038 | 1.030 | 1.030 | shipped rule | 1.037 | 0.843 | single | yes |
| Falafel | development | 5 | 4 | 0.884 | 0.800 | 0.871 | row | 0.873 | 0.877 | pieces |  |
| Green_Bean | G2 | 3 | 3 | 0.994 | 0.528 | 0.528 | shipped rule | 0.900 | 0.843 | pieces | yes |
| Kiwi | development | 5 | 4 | 1.010 | 1.000 | 1.008 | row | 1.009 | 0.877 | single |  |
| Lasagna | development | 1 | 1 | 0.853 | 0.955 | 0.894 | row | 0.889 | 0.641 | pile |  |
| Lobster | development | 2 | 2 | 0.611 | 0.571 | 0.600 | row | 0.602 | 0.781 | pile |  |
| Mango | development | 5 | 5 | 0.981 | 1.000 | 0.983 | row | 0.983 | 0.899 | single |  |
| Meatloaf | development | 5 | 5 | 1.085 | 0.922 | 1.064 | row | 1.068 | 0.899 | solid |  |
| Melons | development | 6 | 6 | 0.884 | 0.676 | 0.860 | row | 0.864 | 0.915 | pieces |  |
| Muffin | development | 5 | 5 | 0.539 | 0.400 | 0.520 | row | 0.523 | 0.899 | pieces |  |
| Omelet | development | 7 | 7 | 0.904 | 0.930 | 0.906 | row | 0.906 | 0.926 | puree |  |
| Onion | development | 5 | 3 | 0.919 | 0.676 | 0.867 | row | 0.876 | 0.843 | pieces |  |
| Pancake | development | 5 | 5 | 0.521 | 0.433 | 0.509 | row | 0.511 | 0.899 | pieces |  |
| Pasta_mixed_dishes | development | 2 | 2 | 0.800 | 0.675 | 0.765 | row | 0.771 | 0.781 | pile |  |
| Peach | G2 | 2 | 1 | 0.946 | 1.000 | 1.000 | shipped rule | 0.965 | 0.641 | single | yes |
| Pie | development | 6 | 6 | 0.810 | 0.790 | 0.808 | row | 0.809 | 0.915 | pieces |  |
| Pizza | development | 3 | 3 | 0.523 | 0.550 | 0.528 | row | 0.527 | 0.843 | pieces |  |
| Pork_Chop | G2 | 3 | 3 | 1.046 | 0.922 | 0.922 | shipped rule | 1.025 | 0.843 | solid | yes |
| Salmon_Grill | development | 8 | 8 | 1.062 | 0.913 | 1.049 | row | 1.052 | 0.935 | solid |  |
| Sausages | development | 3 | 3 | 1.073 | 1.000 | 1.059 | row | 1.061 | 0.843 | single |  |
| Shrimp | G1 | 2 | 2 | 0.732 | 0.541 | 0.541 | shipped rule | 0.685 | 0.781 | pieces | yes |
| Strawberry | development | 3 | 3 | 0.878 | 0.609 | 0.819 | row | 0.829 | 0.843 | pile |  |
| Sweet Potato | development | 3 | 3 | 1.060 | 1.100 | 1.067 | row | 1.066 | 0.843 | single |  |
| Tofu | development | 4 | 4 | 0.892 | 1.048 | 0.914 | row | 0.910 | 0.877 | pieces |  |
| Tomato | G1+G3 | 5 | 5 | 1.097 | 1.000 | 1.000 | shipped rule | 1.087 | 0.899 | single | yes |
| Tomato_slice | development | 4 | 4 | 1.013 | 0.761 | 0.971 | row | 0.978 | 0.877 | pieces |  |
| Tortilla | development | 2 | 2 | 0.442 | 0.500 | 0.456 | row | 0.454 | 0.781 | pieces |  |
| Waffle | development | 6 | 6 | 0.464 | 0.433 | 0.461 | row | 0.461 | 0.915 | pieces |  |
| Yeast_bread | development | 5 | 5 | 0.324 | 0.280 | 0.318 | row | 0.319 | 0.899 | pieces |  |

Rows: version 1 36, version 2 55. Categories whose row is new in version 2 (19): Asparagus, Avocado, Bagel, Baked_Potato, Bell Pepper, Cabbage, Cauliflower, Chicken_breast, Chicken_thighs, Chicken_wings, Corn_Stick, Cucumber, Edamame, Egg, Green_Bean, Peach, Pork_Chop, Shrimp, Tomato. Categories of U2 without a row (0): none. Categories that had a row in version 1 and have none now (0): none.

The 36 rows that version 1 also had change by a median of 0.2 % and at most 1.3 % (version-2 row against version-1 row). The 19 new rows differ from the shipped density S by a median of 11.3 % and at most 70.4 %. Extra, not used: with the category as the group of the variance estimate instead of the family, t2 = 0.0319, s2 = 0.0150, and w would run from 0.680 to 0.944.

#### Table A5 (version 2, after the look): T4 the six half-widths (80 % nominal, log scale) of version 2 next to those of version 1

Residual r = ln(predicted / true) at the true volume. Half-width h = the ceil((n + 1) x 0.8)-th smallest |r|; the range of a value v is [v exp(-h), v exp(h)]. Source `row`: SEEN FOOD residuals (table without the object); source `shipped rule`: NEW FOOD residuals (table without the family). Version 2: mass on the mass-ok objects, kcal on the objects without `mass_suspect`; version 1: the primary objects of the 184. Kcal truth is the object's own sheet kcal (the dataset's FNDDS code times the weight), so every kcal figure is agreement with that table. No held-out check of the ranges of version 2 exists.

| quantity | source | n (v2) | k (v2) | h (v2) | range of a value v (v2) | n (v1) | h (v1) | range of a value v (v1) |
|---|---|---|---|---|---|---|---|---|
| mass | row | 226 | 182 | 0.164 | [0.85 v, 1.18 v] | 166 | 0.154 | [0.86 v, 1.17 v] |
| mass | shipped rule | 226 | 182 | 0.284 | [0.75 v, 1.33 v] | 166 | 0.260 | [0.77 v, 1.30 v] |
| kcal_e0 | row | 207 | 167 | 0.266 | [0.77 v, 1.30 v] | 164 | 0.273 | [0.76 v, 1.31 v] |
| kcal_e0 | shipped rule | 207 | 167 | 0.373 | [0.69 v, 1.45 v] | 164 | 0.395 | [0.67 v, 1.48 v] |
| kcal_e1 | row | 207 | 167 | 0.287 | [0.75 v, 1.33 v] | 164 | 0.316 | [0.73 v, 1.37 v] |
| kcal_e1 | shipped rule | 207 | 167 | 0.373 | [0.69 v, 1.45 v] | 164 | 0.390 | [0.68 v, 1.48 v] |

#### Table A5b (version 2, after the look): cross-family coverage of the ranges, declared population

the half-width of each family from the OTHER families, applied to the same declared population (mass-ok for mass, no mass_suspect for kcal). Version 1 (stage K3, 166 primary objects) for comparison where the basis is the declared population.

| quantity | source | nominal | n obj | n fam | covered | share % [95% CI] | version 1 share % |
|---|---|---|---|---|---|---|---|
| mass | row | 50 % | 226 | 51 | 115 | 50.9 [41.5, 60.1] | 51.8 |
| mass | row | 80 % | 226 | 51 | 181 | 80.1 [72.0, 87.2] | 78.9 |
| mass | row | 90 % | 226 | 51 | 204 | 90.3 [84.9, 95.0] | 89.8 |
| mass | shipped rule | 50 % | 226 | 51 | 114 | 50.4 [40.4, 60.1] | 49.4 |
| mass | shipped rule | 80 % | 226 | 51 | 181 | 80.1 [71.3, 87.4] | 80.7 |
| mass | shipped rule | 90 % | 226 | 51 | 201 | 88.9 [81.6, 94.8] | 90.4 |
| kcal_e0 | row | 50 % | 207 | 46 | 104 | 50.2 [39.5, 61.2] | 50.0 |
| kcal_e0 | row | 80 % | 207 | 46 | 164 | 79.2 [69.0, 88.1] | 79.9 |
| kcal_e0 | row | 90 % | 207 | 46 | 187 | 90.3 [82.0, 96.3] | 90.2 |
| kcal_e0 | shipped rule | 50 % | 207 | 46 | 105 | 50.7 [39.2, 63.0] | 50.0 |
| kcal_e0 | shipped rule | 80 % | 207 | 46 | 165 | 79.7 [68.7, 89.4] | 78.7 |
| kcal_e0 | shipped rule | 90 % | 207 | 46 | 187 | 90.3 [82.5, 96.3] | 90.2 |
| kcal_e1 | row | 50 % | 207 | 46 | 104 | 50.2 [38.8, 61.7] | 50.6 |
| kcal_e1 | row | 80 % | 207 | 46 | 166 | 80.2 [69.6, 89.4] | 80.5 |
| kcal_e1 | row | 90 % | 207 | 46 | 186 | 89.9 [79.2, 98.1] | 89.6 |
| kcal_e1 | shipped rule | 50 % | 207 | 46 | 104 | 50.2 [40.0, 60.7] | 50.6 |
| kcal_e1 | shipped rule | 80 % | 207 | 46 | 165 | 79.7 [68.5, 89.4] | 79.9 |
| kcal_e1 | shipped rule | 90 % | 207 | 46 | 185 | 89.4 [79.2, 97.3] | 89.6 |

#### Table A5c (version 2, after the look): cross-family coverage of the ranges, all weighed objects

the half-width of each family from the OTHER families of the declared population, applied to ALL weighed objects of the family. Version 1 (stage K3, 166 primary objects) for comparison where the basis is the declared population.

| quantity | source | nominal | n obj | n fam | covered | share % [95% CI] | version 1 share % |
|---|---|---|---|---|---|---|---|
| mass | row | 50 % | 243 | 51 | 116 | 47.7 [38.9, 56.3] |  |
| mass | row | 80 % | 243 | 51 | 187 | 77.0 [69.4, 83.8] |  |
| mass | row | 90 % | 243 | 51 | 213 | 87.7 [82.2, 92.6] |  |
| mass | shipped rule | 50 % | 243 | 51 | 118 | 48.6 [39.2, 57.6] |  |
| mass | shipped rule | 80 % | 243 | 51 | 190 | 78.2 [70.1, 85.2] |  |
| mass | shipped rule | 90 % | 243 | 51 | 211 | 86.8 [79.7, 92.7] |  |
| kcal_e0 | row | 50 % | 241 | 51 | 119 | 49.4 [40.0, 58.9] |  |
| kcal_e0 | row | 80 % | 241 | 51 | 185 | 76.8 [67.3, 84.9] |  |
| kcal_e0 | row | 90 % | 241 | 51 | 211 | 87.6 [80.2, 93.3] |  |
| kcal_e0 | shipped rule | 50 % | 241 | 51 | 116 | 48.1 [37.6, 58.6] |  |
| kcal_e0 | shipped rule | 80 % | 241 | 51 | 181 | 75.1 [64.2, 84.3] |  |
| kcal_e0 | shipped rule | 90 % | 241 | 51 | 212 | 88.0 [80.9, 93.6] |  |
| kcal_e1 | row | 50 % | 241 | 51 | 115 | 47.7 [37.2, 58.1] |  |
| kcal_e1 | row | 80 % | 241 | 51 | 187 | 77.6 [68.0, 85.7] |  |
| kcal_e1 | row | 90 % | 241 | 51 | 217 | 90.0 [80.4, 97.4] |  |
| kcal_e1 | shipped rule | 50 % | 241 | 51 | 115 | 47.7 [38.3, 57.1] |  |
| kcal_e1 | shipped rule | 80 % | 241 | 51 | 181 | 75.1 [64.4, 84.3] |  |
| kcal_e1 | shipped rule | 90 % | 241 | 51 | 214 | 88.8 [79.6, 95.9] |  |

#### Table A6 (version 2, after the look): T5 the mass lines of T1 and T2 on the three populations side by side (median APE [95% CI], n objects / families)

| line | mass-ok objects (no cat_density flag): the primary line of version 2 | all weighed objects | objects without mass_suspect (the definition of sections 1 to 3) |
|---|---|---|---|
| T1 NEW FOOD, S (= X2) | 11.3 [8.5, 14.4] (226 / 51) | 11.9 [9.3, 14.8] (243 / 51) | 10.5 [7.7, 13.2] (209 / 46) |
| T2 SEEN FOOD, S | 11.3 [8.5, 14.4] (226 / 51) | 11.9 [9.3, 14.8] (243 / 51) | 10.5 [7.7, 13.2] (209 / 46) |
| T2 SEEN FOOD, F | 5.9 [4.1, 8.4] (222 / 47) | 6.7 [4.6, 8.9] (239 / 49) | 5.9 [4.1, 8.3] (206 / 43) |
| T2 SEEN FOOD, D(S) | 5.7 [4.2, 8.7] (226 / 51) | 6.9 [4.7, 9.5] (243 / 51) | 5.7 [4.3, 8.6] (209 / 46) |
| T2 SEEN FOOD, Dsh(S) | 6.4 [5.0, 9.0] (226 / 51) | 7.6 [5.4, 9.2] (243 / 51) | 6.3 [4.8, 8.7] (209 / 46) |

### 7.4 Reading

This is the reading of version 2, after the look. It is written in the order of amendment A4.

**What version 2 is.** It is the function of version 1 on more data. A name with a row gets the shrunk measured row, and every other name gets the shipped rule S. The data behind it changed in three ways: 243 objects in the place of 184, mass-ok objects in the place of objects without `mass_suspect`, and the families of the merge map applied to the categories of U2.

**The rows.** The table has 55 rows against 36 in version 1. 19 rows are new. They are asparagus, avocado, bagel, baked potato, bell pepper, cabbage, cauliflower, chicken breast, chicken thighs, chicken wings, corn stick, cucumber, edamame, egg, green bean, peach, pork chop, shrimp and tomato. The 36 rows that version 1 also had change by a median of 0.2 % and at most 1.3 %. The 19 new rows differ from the shipped density S by a median of 11.3 % and at most 70.4 %. The change is therefore in the new rows. Some of them move the density a long way: asparagus from 0.528 to 0.818, green bean from 0.528 to 0.900, cauliflower from 0.524 to 0.754, bell pepper from 0.630 to 0.813, corn stick from 0.630 to 0.884, chicken breast from 0.913 to 0.701 and bagel from 0.450 to 0.367. Four categories rest on one mass-ok object (cucumber, edamame, lasagna, peach); their weight is w = 0.641, and a SEEN FOOD price for such an object falls back to the shipped rule.

**New food.** Version 2 changes nothing for a food without a row. The selection rule returned X2 = S. None of the 13 estimators is BETTER than S. On the mass-ok objects 7 are WORSE, Sk is DISAGREE and 5 show no resolvable difference (Table A2s). The picture is the one of section 2. S has a median APE of 11.3 [8.5, 14.4] on the 226 mass-ok objects in 51 families. On all weighed objects it is 11.9 [9.3, 14.8], and on the objects without `mass_suspect` 10.5 [7.7, 13.2]. On the old universe the line was 10.6 [7.5, 13.9]. The difference is far inside the intervals. The foods of G1 and G2 are development data of version 2, so this figure is not a held-out figure; the held-out figure of version 1 stays in section 5.

**Seen food.** A measured row removes the bias of a food that has one. Dsh(S) has 6.4 [5.0, 9.0] against 11.3 [8.5, 14.4] for S on the mass-ok objects. The word is BETTER, and the difference of the medians is -4.9 [-7.2, -1.8]. D(S) has 5.7 [4.2, 8.7] and F has 5.9 [4.1, 8.4]. The line of version 1 was 6.1 [4.6, 10.0]. The shrunk row does not beat the unshrunk row at the median: Dsh(S) minus D(S) is 0.7 [-0.6, 2.2], word DISAGREE. The criterion of amendment A2 item 3 compares Dsh with S, and Dsh meets it. By shipped kind, the gain sits in the pieces (S 17.6, Dsh 10.0, BETTER) and the solid foods (S 10.5, Dsh 4.0, BETTER). Single items and piles show no resolvable difference, and puree is one family. By origin of the object, the development objects (11.2 to 6.2) and G2 (14.2 to 6.2) are BETTER. G1 reads DISAGREE (S 7.9, Dsh 9.1): for these foods the rows did not help, and the interval is wide with 26 objects in 10 families. G3 has 4 families and is not assessed.

**The planner's expectation of amendment A4 item 4.** It was: X2 = S again; NEW FOOD on U2 between 10 and 13 %; SEEN FOOD with Dsh between 5.5 and 8 %; about 54 rows. All four points were met: X2 = S, 11.3, 6.4 and 55 rows. The planner wrote the expectation after seeing sections 1 to 6, so meeting it is no test of version 2.

**The ranges.** The six half-widths, version 1 to version 2: mass for a name with a row 0.154 to 0.164, mass for the shipped rule 0.260 to 0.284, kcal E0 with a row 0.273 to 0.266, kcal E0 for the shipped rule 0.395 to 0.373, kcal E1 with a row 0.316 to 0.287, kcal E1 for the shipped rule 0.390 to 0.373. The mass ranges are a little wider and the kcal ranges a little narrower. Cross-family coverage on the declared population has every nominal level inside its interval in all 18 lines, and the shares at 80 % nominal run from 79.2 to 80.2 %. On all weighed objects the shares at 80 % are lower, 75.1 to 78.2 %, and the nominal level is still inside every interval. Adding the objects that the declared population leaves out lowers the shares, so those objects are covered less often than the rest. No held-out check of the ranges of version 2 exists.

**What the cross-validated figures can and cannot say.** They say how well each rule predicts a family or an object that its fit has not seen, inside U2. They cannot measure the choices that made version 2: the mass-ok population, the merge of families and the decision to build rows for all 243 objects were made after the look at the 59 objects of G1, G2 and G3. The intervals are family bootstraps. They cover the sampling of families, not the choice of the design, so they are narrower than the real uncertainty about data that version 2 has not seen. The origin lines are small samples: G1 has 26 objects in 10 families, G2 17 in 7, G3 13 in 4. Version 2 is claimed as a development result only. It is scored without further change by MAIN on the 102 never-read meshes and on the weighed real session.

### 7.5 What is not verified

- Everything in this section is development data, after the look. No held-out check of the table, the populations or the ranges of version 2 exists.
- The independent check does not refit the 13 candidate estimators and does not recompute the bootstrap interval ends. Their identity with stage K1 is shown by gate GA1 on the 184 objects. Their cells are recomputed from their predictions.
- Three families of U2 hold several categories. The shipped kind and the food group of such a family are those of its first training object by id. The variance components use the family as the group. As an extra that is not used, with the category as the group t2 is 0.0319, s2 is 0.0150 and w would run from 0.680 to 0.944.
- Four categories rest on one mass-ok object, and a row built from one object is only as good as that object. The SEEN FOOD residuals of such objects, priced by the shipped rule, stay in the residuals of source `row` as in version 1.
- The mass-ok definition looks at `cat_density` only. The flag `atwater` questions the sheet's kcal and not its weight, so objects that carry only `atwater` train the mass fits and stay out of the declared kcal population.
- Names: a name matches a row only by equality of the normalised strings. Name resolution, the pipeline as it runs with version 2 and the freeze of version 2 are stage K7b and are not done here.
- The kcal truth is the sheet kcal, which is the dataset's FNDDS table times the weight, so every kcal figure is agreement with that table. Kcal per 100 g is unchanged (E0 primary, E1 secondary).
- Gate GA4 was run on the commit before this section. The item files carry sheet weights and kcal of MetaFood3D objects. Check the licence terms before any push of this branch. Nothing was pushed.

## 8. Version 2, developed after the look: names, the pipeline as it runs, and the freeze (stage K7b)

Version 2 is developed after the look. This section adds the name-resolution step of amendment A4 item 6 to version 2, measures it on MAIN's name lists, runs the lines of section 6 again with version 2, and freezes version 2. Every figure in it is a development figure of version 2, after the look. The table of version 2 contains the objects that it is scored on, except for the one that is left out each time. Nothing in this section is a held-out result of version 2, and none may be reported as one. The name measurements and the lines were computed after the planner's freeze text (8.4) had been written. That text fixed the rule on step (c) before any of these numbers existed.

### 8.1 What was run and the gates

**Commits.** The code and the tests of this stage are in `70d738b5`. The result files of the name measurement and of the development lines are in `afa679d2`. The facts file `b_facts.json` (the derived figures that the reading quotes) and its script were completed afterwards in `e962205f`: the kcal expectation is counted for the five arms whose names come from the chain and for all nine arms. The commit that adds this section, `results/par_kcal/v2/` and `FREEZE_V2.json` is the freeze commit of version 2. A commit cannot contain its own hash, so the hash is logged in `/home/nate/Thesis/COORDINATION.md`. Version 1 (commit 56eeedee) and every file of the stages K0 to K7a are unchanged.

**Inputs.** The chain's names, volumes, masses and kcal are those of MAIN's reference arms: `dev_items_for_par.csv` at commit `214762bd` (sha256 `c890a6dd...`), with the arm files `dev_arm_volumes.csv` and `dev_added_arm_volumes.csv` of section 6.1. The name lists are MAIN's `results/mf3d/arms/name_pairs.tsv` and the files of `results/mf3d/arms/names_judged/` (`levels.md`, `levels.json`, `pair_verdicts.tsv`, `pairs_sent.tsv`, `spend.json`), exported from the branch `worktree-state-of-work-and-fixes` with plain `git show`: names, verdicts and spend only, no truth column. No other file of MAIN's folder `results/mf3d/arms/` was read. The truth is that of the 243 objects of U2, read through `par_kcal_v2.load_union` (the 46 weighed DEV objects are 27 development objects and 19 meshes of G2, all in U2). The other held-out pool meshes (MAIN's new sealed set) were not read. The table of version 2 is the candidate of stage K7a, which is a byte copy of the frozen table.

**What was run.** The name measurement (`k7_names_b.py`): every chain name of the five reference arms BASE, CAP, SEG, FROZEN1 and NAM8 on the 51 DEV items is resolved against the 55 rows of the table of version 2, by step (a) alone and by steps (a) and (c), and counted (tables N1 and N2). The development lines (`k7_run_b.py`): the lines of section 6.4 with the pricing variants V1F, V1L, V2La, V2Lac and (extra) V2Lc, the development table of section 6.3 on all 46 weighed objects, and the ranges. V1F is version 1 as stage K6 ran it. V1L is version 1 with its table rebuilt without the scored object (`par_kcal_price.build_table` on the development objects of version 1 that have no `mass_suspect`, with `exclude_ids`). For the 27 development objects section 6 already did this, so V1L equals V1F. For the 19 meshes of G2 the object is not in the population of version 1 and the table stays the frozen table, so V1L equals V1F for them too. V2La is version 2 with its table rebuilt without the scored object (`build_table_v2`, `exclude_ids`) and resolution step (a) only. V2Lac is version 2 with the steps in force (a, b). Step (c) was removed by the rule (8.2), so with no alias given V2Lac equals V2La. V2Lc is the extra variant with steps (a) and (c), shown only to say what step (c) would have done. Cluster labels of the bootstrap are those of section 6, so that V1F reproduces section 6.

**Statistics.** The scorer's own functions of `par_kcal_heldout.py`, imported: measures of 0.4, 95 % percentile bootstrap over whole families, 10000 resamples, `numpy.random.default_rng(20261205)`, a fresh generator per cell, the draws of a cell shared by every line and both arms of a pair. The words BETTER, WORSE, DISAGREE and NO RESOLVABLE DIFFERENCE are those of stage K1. A cell with fewer than 5 families is marked as not assessed. Mass is read on all 46 weighed objects and on the declared line, kcal on the declared line (amendment A3).

**Commands** (through the wrapper, from the worktree): `run_py.sh script results/par_kcal/scripts/k7_names_b.py`, `run_py.sh script results/par_kcal/scripts/k7_run_b.py`, `run_py.sh scripti results/par_kcal/scripts/k7_facts_b.py`, `run_py.sh scripti results/par_kcal/scripts/k7_indep_b.py` (and with `--tamper`), `run_py.sh pytest pipeline/tests/test_par_kcal_v2.py`, then `run_py.sh script results/par_kcal/scripts/k7_write_freeze_v2.py` and `run_py.sh script results/par_kcal/scripts/k7_gate_batch_b.py`. Outputs are in `results/par_kcal/k7/` with the prefix `b_` (`b_names_*`, `b_items.csv`, `b_cells.csv`, `b_paired.csv`, `b_rowuse.csv`, `b2_*`, `b_ranges.csv`, `b_facts.json`, `tables_b.md`, `gates_b.json`).

**Gates** (`gates_b.json`; all pass). They were written into the scripts before any result of this stage was read, and the scripts stop at a failed gate. One criterion was changed after a failure and is reported as such: the gate that V1F reproduces the cells of section 6 first demanded that every value be textually identical to the 12 digits of the file. It failed on 117 values in the twelfth digit. The likely cause is traced below, and the criterion was then set to the tolerance of every earlier gate of this track (1e-9) for the numbers, with every count, family number and word still required to be identical.
- **Inputs.** The sha256 of the item file, of the two arm files and of the candidate table equal the expected values. The 46 weighed objects have the cluster labels of section 6 (0 differences against `c_items.csv` of stage K6); 5 of them have another family label in U2 (the objects of Sweet Potato and Tomato slice). Their truth (mass, kcal, volume, flag) equals the one in `c_items.csv` of stage K6: mass and volume exactly, the sheet kcal to a relative 3.2e-16 at most. Each object is absent from its own tables.
- **Names.** The pairs of `name_pairs.tsv` are exactly the distinct (true name, chain name) pairs of the nine arms of the item file. MAIN's counts of exact and price-level names in `levels.md` equal the flags of the item file for every arm.
- **V1F reproduces section 6.** All 3456 cells of `results/par_kcal/k6/c_cells.csv` (three groups, two lines, nine arms, four subsets) were recomputed from the V1F prices. Every count, family number and word is identical. 117 values differ in the twelfth significant digit, in the groups G2 80, W46 37; each difference is one unit of the last printed digit (the largest scaled difference is 1.0e-12). The cells of the 27 development objects alone are textually identical. The likely cause is the only input that differs: the sheet kcal of some of the 19 meshes of G2. Section 6 took it from `h1_objects.csv`, which holds 12 significant digits, and this stage takes it from the pool records. The two differ by a relative 3.2e-16 at most, one step of the last binary digit, which can turn the last printed digit of a median that lies close to a rounding boundary. The tolerance of every earlier gate of this track is 1e-9.
- **V1L = V1F and V2Lac = V2La.** Every price of V1L equals the price of V1F (0.0 difference). Step (c) is out, so every price of V2Lac equals the price of V2La (0.0 difference).
- **The development table of section 6.3.** The 27 development objects reproduce 64 cells of `b_cells.csv` of stage K6 and the 16 paired lines M1 and M2, textually.
- **Ranges.** The half-widths of both versions recomputed from the residual files equal the stored ones (0.0 difference).
- **The batch command and the freeze** (8.5): GB1 `verify` passes (13 files); GB2 `price-csv --version 1` on the names and true volumes of the 46 objects of G1 and G2 reproduces the masses and the kcal of `h1_objects.csv` (276 values, largest scaled difference 5.3e-12, the 12 digits of that file); GB3 `price-csv --version 2` gives the numbers of `price_v2` for 252 rows, every output field, with and without an alias file (in the alias file the alias `Bread Slice` resolves by step (b), and the alias `Meat on a stick` to the row of sausages is blocked by the guard: the shipped rule gives the name the kind pile and the row's name the kind single); GB4 two runs give the same bytes; GB5 `run_py.sh mod par_kcal_heldout verify` passes and the four copied files equal the candidate files of stage K7a.
- **Stage K7a.** `run_py.sh script results/par_kcal/scripts/k7_run_a.py --gates-only` (output in a scratch folder) still passes GA1, GA2, GA3 and the extras with the module of this stage (`b_gates_a_rerun.txt`); the candidate files are byte-identical.

**Independent check.** `results/par_kcal/scripts/k7_indep_b.py` (standard library only, no import of the pipeline) writes again the frozen normaliser and steps (a) and (c), recomputes the classes of all 255 chain names, the counts of tables N1 and N2 and the rule, every n, family count, median, mean, 90th percentile and signed median of the 1716 cells of the development lines and of the cells of the development table, the points and the words of all 846 paired lines, the relations inside the item files (V1F = V1L, V2Lac = V2La, the same shipped rule for both versions when neither has a row, V2Lc = V2La where step (c) did not act), the convolved half-widths of both versions from the residual files and the volume log-errors, and every cell of the ranges: 40842 checks, 0 mismatches (`indep_b.txt`). A copy with five values changed gives 49 mismatches (`indep_b_tamper.txt`). The bootstrap interval ends are not recomputed.

**Tests.** 34 passed (`pytest_b.txt`): the 16 tests of stage K7a and 18 new ones. They cover each step of the resolution, the tie rule, the guard, the words that change the form of a food (not describing words), the kcal lookup of the name as given, the equality with `par_kcal_price.price` when step (a) applies, the guard lift for names of TEST categories, the rows of the batch command, the check of `FREEZE_V2.json`, the refusal of version 2 when the check fails, and the agreement of the steps in force with the outcome of the rule.

### 8.2 Names (after the look)

Version 1 gives a name a row only when the normalised strings are equal. Version 2 adds, in this order, an alias map supplied by the caller (b) and describing words (c), with a guard: the shipped rule must give the name the same kind as it gives the row's own name. The list of describing words and the guard are those of amendment A4 item 6. The words that change the form of a food (slice, sliced, diced, chopped, shredded, mashed, piece, chunk, floret, half, wedge, strip, fried, dried, juice) are not in the list. The guard is applied to the row that step (b) or (c) selected, and a name that fails it has no row. This is the reading of the text of A4: the guard stands after the steps and says "otherwise no row". It blocked no name here.

The measurement: the five reference arms name the 51 DEV items (255 names; 22 true categories). Table N1 counts where the names go, next to MAIN's own levels. Table N2 lists every name that step (c) resolves and every name the guard blocked. Names only: no weight enters.

#### Table N1 (version 2, after the look): where the chain's names go in the table of version 2, the five reference arms, the 51 DEV items

Each chain name is resolved against the 55 rows of the table of version 2 by step (a) alone (equality of the normalised strings) and by steps (a) + (c) (describing words, with the guard). `true row` = the row of the item's true category; `another row` = a row of a different category; `no row` = the shipped rule would price it. The last three columns are MAIN's own levels from its file `names_judged/levels.md` (items of 51, with MAIN's percentage and interval). Names only: no weight enters.

| arm | items | (a): true row | (a): another row | (a): no row | (a)+(c): true row | (a)+(c): another row | (a)+(c): no row | guard blocked | MAIN: exact | MAIN: price level | MAIN: both judges accept |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE | 51 | 21 (41.2 %) | 5 (9.8 %) | 25 (49.0 %) | 22 (43.1 %) | 7 (13.7 %) | 22 (43.1 %) | 0 | 22 (43.1 [25.5, 61.5]) | 29 (56.9 [38.8, 73.8]) | 28 (54.9 [37.7, 71.2]) |
| CAP | 51 | 24 (47.1 %) | 6 (11.8 %) | 21 (41.2 %) | 24 (47.1 %) | 9 (17.6 %) | 18 (35.3 %) | 0 | 26 (51.0 [32.1, 70.6]) | 35 (68.6 [52.0, 83.6]) | 31 (60.8 [42.3, 78.3]) |
| SEG | 51 | 21 (41.2 %) | 3 (5.9 %) | 27 (52.9 %) | 21 (41.2 %) | 3 (5.9 %) | 27 (52.9 %) | 0 | 23 (45.1 [28.0, 63.0]) | 33 (64.7 [46.0, 82.0]) | 32 (62.7 [45.5, 79.2]) |
| FROZEN1 | 51 | 23 (45.1 %) | 3 (5.9 %) | 25 (49.0 %) | 23 (45.1 %) | 3 (5.9 %) | 25 (49.0 %) | 0 | 25 (49.0 [30.4, 67.4]) | 33 (64.7 [46.0, 82.2]) | 32 (62.7 [45.5, 79.2]) |
| NAM8 | 51 | 24 (47.1 %) | 6 (11.8 %) | 21 (41.2 %) | 24 (47.1 %) | 9 (17.6 %) | 18 (35.3 %) | 0 | 26 (51.0 [32.1, 70.6]) | 36 (70.6 [54.4, 85.2]) | 32 (62.7 [44.2, 80.0]) |
| all five arms | 255 | 113 (44.3 %) | 23 (9.0 %) | 119 (46.7 %) | 114 (44.7 %) | 31 (12.2 %) | 110 (43.1 %) | 0 |  |  |  |

Step (c) changes the answer for 9 of 255 names (arm and item counted separately): 1 go to the row of the true category and 8 to a row of another category.

#### Table N2 (version 2, after the look): every name that step (c) resolves, and every name the guard blocked

One line per distinct pair (true category, chain name); `items` = how many of the 255 items (five arms times 51) carry it, by arm in the order BASE / CAP / SEG / FROZEN1 / NAM8. `J1` and `J2` = MAIN's two judges on that pair (from `pair_verdicts.tsv`; empty = the pair is exact or was not judged).

Names resolved by step (c):

| name given | normalised | row (category) | true category | right or wrong | items | by arm | J1 | J2 |
|---|---|---|---|---|---|---|---|---|
| `grilled chicken breast` | `grilled chicken breast` | Chicken_breast | chicken breast | right | 1 | 1 / 0 / 0 / 0 / 0 | narrower | narrower |
| `grilled chicken breast` | `grilled chicken breast` | Chicken_breast | pork chop | wrong | 4 | 0 / 2 / 0 / 0 / 2 | different | different |
| `roasted sweet potato` | `roasted sweet potato` | Sweet Potato | pork chop | wrong | 1 | 1 / 0 / 0 / 0 / 0 | different | different |
| `grilled tomato` | `grilled tomato` | Tomato | tomato slice | wrong | 3 | 1 / 1 / 0 / 0 / 1 | different | narrower |

Names the guard blocked (step (b) or (c) found a row, but the shipped rule gives the name another kind than the row's own name):

No name was blocked by the guard.

For the reading, the names that reach a row of ANOTHER category under step (a) alone (the chain named another food that has a row):

| name given | row (category) | true category | items | by arm |
|---|---|---|---|---|
| `green bean` | Green_Bean | edamame | 5 | 1 / 1 / 1 / 1 / 1 |
| `cucumber` | Cucumber | green bean | 3 | 1 / 1 / 0 / 0 / 1 |
| `egg` | Egg | mango | 2 | 0 / 0 / 1 / 1 / 0 |
| `cake` | Cake | melons | 2 | 0 / 1 / 0 / 0 / 1 |
| `mango` | Mango | peach | 4 | 0 / 1 / 1 / 1 / 1 |
| `mango` | Mango | sweet potato | 1 | 1 / 0 / 0 / 0 / 0 |
| `tomato` | Tomato | tomato slice | 6 | 2 / 2 / 0 / 0 / 2 |

**Reading.** Step (a) alone sends 113 of the 255 names to the row of the true category and 23 to a row of another category. 119 names reach no row. Per arm, 21 to 24 of the 51 names reach the row of the true category. MAIN's exact counts are 22 to 26, its price-level counts 29 to 36 and its counts of names that both judges accept 28 to 32 (of 51). The (a) counts are a little below MAIN's exact counts because lemon and lime have no row in the table, so a correct name for them finds none. The names that reach the row of another category under (a) are the chain's own errors for foods that happen to have a row: `green bean` for edamame; `cucumber` for green bean; `egg` for mango; `cake` for melons; `mango` for peach; `mango` for sweet potato; `tomato` for tomato slice. No table can repair them.

**The rule of item 2 of the freeze text.** Over the 119 names that step (a) does not resolve (all arms together, one name per item and arm), step (c) sends 1 to the row of the true category and 8 to a row of another category. By distinct pairs the counts are 1 and 3. The names are `grilled chicken breast` (1 item, true category chicken breast, right), `grilled chicken breast` (4 items, true category pork chop, wrong), `roasted sweet potato` (1 item, true category pork chop, wrong), `grilled tomato` (3 items, true category tomato slice, wrong). More names go to the row of another category than to the row of the true category, so by the rule **step (c) is not part of version 2**. Version 2 is frozen with steps (a), (b) and (d) only, and `FREEZE_V2.json` says so. The chain's mistake in these cases is the food it names. Step (c) would hand the item the measured density of the food that the chain named, which is the wrong food. The rule was fixed before the numbers existed and nothing else of this stage changes what is frozen.

### 8.3 The pipeline as it runs, with version 2 (after the look)

The lines are those of section 6.4: MAIN's reference arms on the 51 DEV scenes, the chain's name and reported volume per item, and the owner's arm C1 at T0 for the arms that read T0 (BASE, SEG, GTM_T0, ORN_T0; FROZEN1 reads T2, so it has no C1 lines). Mass is read on the declared line and on all 46 weighed objects, kcal E0 (primary) and E1 (secondary) on the declared line. Version 1 is V1L, version 2 is V2La (equal to V2Lac, see 8.1). Every object is priced with a table built without itself. The paired line V2Lac minus V2La, which amendment A4 item 7 asks for, is zero by construction because step (c) is out. Table L2c shows the extra pair V2Lc minus V2La instead.

#### Table L0 (version 2, after the look): how the function priced the name of the 46 weighed items, by a table row or by the shipped rule

Tables built without the scored object. V1L = version 1 (36 rows), V2La = version 2, steps in force (a). `row of the true food` = the row of the item's own category; `row of another food` = the chain named another food that has a row. Per item: `b_items.csv` (columns row_V1L_chain, row_V2La_chain, row_V1L_true, row_V2La_true).

| arm | weighed items | chain's name has a row (V1L / V2La) | row of the true food (V1L / V2La) | row of another food (V1L / V2La) | true name has a row (V1L / V2La) |
|---|---|---|---|---|---|
| BASE | 46 | 13 / 21 | 12 / 16 | 1 / 5 | 27 / 43 |
| FROZEN1 | 46 | 17 / 23 | 16 / 20 | 1 / 3 | 27 / 43 |
| CAP | 46 | 17 / 25 | 15 / 19 | 2 / 6 | 27 / 43 |
| SEG | 46 | 16 / 21 | 15 / 18 | 1 / 3 | 27 / 43 |
| NAM8 | 46 | 17 / 25 | 15 / 19 | 2 / 6 | 27 / 43 |
| GTM_T0 | 46 | 27 / 43 | 27 / 43 | 0 / 0 | 27 / 43 |
| GTM_T2 | 46 | 27 / 43 | 27 / 43 | 0 / 0 | 27 / 43 |
| ORN_T0 | 46 | 27 / 43 | 27 / 43 | 0 / 0 | 27 / 43 |
| ORN_T2 | 46 | 27 / 43 | 27 / 43 | 0 / 0 | 27 / 43 |

#### Table L1a (version 2, after the look): the pipeline as it runs and the function with version 1 and version 2, all 46 weighed development objects, line: declared primary (no mass_suspect)

Mass and kcal on the declared line. V1L = version 1, table without the scored object (= V1F of section 6); V2La = V2Lac = version 2, table without the scored object, steps in force (a) (the steps in force are a, b; no alias is given, so only step (a) acts); extra, not in force: V2Lc = version 2 with steps (a) + (c). `owner's arm C1` = the owner's primary arm at T0 of the same scene (arms that read T0 only). kcal E0 primary, E1 secondary.

| arm | line | n obj | n fam | mass APE [95% CI] | mass signed | n kcal | kcal E0 APE [95% CI] | kcal E0 signed | kcal E1 APE [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| BASE | the pipeline as it runs | 37 | 17 | 21.1 [14.0, 28.7] | 3.4 | 36 | 32.3 [17.7, 54.5] | 2.9 |  |
| BASE | V1L: chain's name, the arm's own volume | 37 | 17 | 19.5 [7.8, 28.7] | 5.1 | 36 | 24.6 [16.0, 54.5] | 5.7 | 23.2 [17.3, 50.6] |
| BASE | V2La: chain's name, the arm's own volume | 37 | 17 | 19.2 [9.6, 28.7] | 6.5 | 36 | 25.3 [16.4, 52.5] | 6.6 | 23.2 [17.8, 43.4] |
| BASE | extra V2Lc (not in force): chain's name, the arm's own volume | 37 | 17 | 19.5 [9.6, 27.3] | 6.5 | 36 | 25.3 [16.4, 46.8] | 10.8 | 24.6 [18.8, 43.4] |
| BASE | V1L: chain's name, owner's arm C1 | 37 | 17 | 15.8 [8.0, 28.9] | -5.1 | 36 | 20.7 [15.7, 58.3] | -2.8 | 20.7 [9.2, 38.1] |
| BASE | V2La: chain's name, owner's arm C1 | 37 | 17 | 14.1 [7.0, 29.7] | -1.7 | 36 | 20.7 [14.5, 50.4] | -2.8 | 22.9 [7.7, 34.2] |
| BASE | V1L: true name, owner's arm C1 | 37 | 17 | 14.4 [6.7, 26.0] | -0.2 | 36 | 15.8 [10.4, 25.5] | -0.5 | 14.1 [8.5, 31.6] |
| BASE | V2La: true name, owner's arm C1 | 37 | 17 | 13.1 [6.5, 20.4] | 4.3 | 36 | 14.4 [12.7, 20.6] | 1.0 | 14.2 [7.7, 31.1] |
| FROZEN1 | the pipeline as it runs | 37 | 17 | 23.2 [19.0, 28.4] | -12.6 | 36 | 28.1 [21.4, 60.6] | -1.6 |  |
| FROZEN1 | V1L: chain's name, the arm's own volume | 37 | 17 | 18.0 [13.2, 24.5] | -3.2 | 36 | 22.3 [9.4, 59.3] | -1.1 | 24.0 [14.1, 64.4] |
| FROZEN1 | V2La: chain's name, the arm's own volume | 37 | 17 | 18.0 [13.1, 25.6] | -2.2 | 36 | 21.9 [9.2, 53.9] | -1.0 | 24.9 [13.3, 53.9] |
| FROZEN1 | extra V2Lc (not in force): chain's name, the arm's own volume | 37 | 17 | 18.0 [13.1, 25.6] | -2.2 | 36 | 21.9 [9.2, 53.9] | -1.0 | 24.9 [13.3, 53.9] |
| CAP | the pipeline as it runs | 37 | 17 | 20.0 [12.9, 32.5] | -8.5 | 36 | 20.8 [14.1, 28.9] | -5.7 |  |
| CAP | V1L: chain's name, the arm's own volume | 37 | 17 | 13.6 [12.4, 24.5] | -3.1 | 36 | 18.6 [9.2, 28.9] | -4.0 | 20.1 [12.9, 40.4] |
| CAP | V2La: chain's name, the arm's own volume | 37 | 17 | 18.1 [12.3, 25.6] | -1.0 | 36 | 18.5 [9.9, 28.9] | -3.2 | 21.5 [13.2, 37.6] |
| CAP | extra V2Lc (not in force): chain's name, the arm's own volume | 37 | 17 | 22.4 [12.6, 25.7] | -1.5 | 36 | 20.1 [10.9, 30.4] | -3.2 | 24.9 [18.1, 37.6] |
| SEG | the pipeline as it runs | 37 | 17 | 18.1 [10.0, 33.5] | -0.8 | 36 | 30.3 [16.3, 54.5] | 2.4 |  |
| SEG | V1L: chain's name, the arm's own volume | 37 | 17 | 16.9 [7.8, 29.5] | 5.1 | 36 | 23.3 [11.7, 54.5] | 7.5 | 29.5 [16.1, 58.3] |
| SEG | V2La: chain's name, the arm's own volume | 37 | 17 | 16.8 [9.6, 31.0] | 5.1 | 36 | 23.2 [11.7, 52.4] | 8.4 | 28.9 [16.2, 58.2] |
| SEG | extra V2Lc (not in force): chain's name, the arm's own volume | 37 | 17 | 16.8 [9.6, 31.0] | 5.1 | 36 | 23.2 [11.7, 52.4] | 8.4 | 28.9 [16.2, 58.2] |
| SEG | V1L: chain's name, owner's arm C1 | 37 | 17 | 14.3 [7.5, 26.3] | -5.2 | 36 | 21.3 [15.2, 55.5] | -3.3 | 31.4 [11.5, 56.8] |
| SEG | V2La: chain's name, owner's arm C1 | 37 | 17 | 15.4 [7.0, 31.1] | -4.8 | 36 | 21.3 [14.5, 37.7] | -3.3 | 31.2 [11.5, 50.5] |
| SEG | V1L: true name, owner's arm C1 | 37 | 17 | 14.4 [6.7, 26.0] | -0.2 | 36 | 15.8 [10.4, 25.5] | -0.5 | 14.1 [8.5, 31.6] |
| SEG | V2La: true name, owner's arm C1 | 37 | 17 | 13.1 [6.5, 20.4] | 4.3 | 36 | 14.4 [12.7, 20.6] | 1.0 | 14.2 [7.7, 31.1] |
| NAM8 | the pipeline as it runs | 37 | 17 | 19.1 [12.7, 30.9] | -5.2 | 36 | 20.8 [14.1, 28.9] | -5.7 |  |
| NAM8 | V1L: chain's name, the arm's own volume | 37 | 17 | 12.9 [11.4, 20.0] | -1.5 | 36 | 18.6 [9.2, 26.7] | -4.0 | 17.8 [12.6, 37.8] |
| NAM8 | V2La: chain's name, the arm's own volume | 37 | 17 | 13.6 [11.3, 21.4] | -0.5 | 36 | 18.5 [9.9, 26.1] | -3.2 | 19.1 [12.4, 36.1] |
| NAM8 | extra V2Lc (not in force): chain's name, the arm's own volume | 37 | 17 | 18.7 [12.6, 23.1] | -1.0 | 36 | 20.1 [10.9, 29.6] | -3.2 | 23.1 [14.1, 36.1] |
| GTM_T0 | the pipeline as it runs | 37 | 17 | 19.3 [10.4, 35.8] | 5.2 | 36 | 26.2 [14.3, 35.7] | 1.6 |  |
| GTM_T0 | V1L: chain's name, the arm's own volume | 37 | 17 | 17.1 [8.8, 29.5] | 10.9 | 36 | 18.7 [11.3, 29.9] | 11.3 | 19.3 [10.0, 40.9] |
| GTM_T0 | V2La: chain's name, the arm's own volume | 37 | 17 | 17.2 [10.7, 26.5] | 14.6 | 36 | 18.7 [12.7, 26.7] | 12.7 | 21.4 [11.5, 29.5] |
| GTM_T0 | extra V2Lc (not in force): chain's name, the arm's own volume | 37 | 17 | 17.2 [10.7, 26.5] | 14.6 | 36 | 18.7 [12.7, 26.7] | 12.7 | 21.4 [11.5, 29.5] |
| GTM_T0 | V1L: chain's name, owner's arm C1 | 37 | 17 | 14.4 [6.7, 26.0] | -0.2 | 36 | 15.8 [10.4, 25.5] | -0.5 | 14.1 [8.5, 31.6] |
| GTM_T0 | V2La: chain's name, owner's arm C1 | 37 | 17 | 13.1 [6.5, 20.4] | 4.3 | 36 | 14.4 [12.7, 20.6] | 1.0 | 14.2 [7.7, 31.1] |
| GTM_T0 | V1L: true name, owner's arm C1 | 37 | 17 | 14.4 [6.7, 26.0] | -0.2 | 36 | 15.8 [10.4, 25.5] | -0.5 | 14.1 [8.5, 31.6] |
| GTM_T0 | V2La: true name, owner's arm C1 | 37 | 17 | 13.1 [6.5, 20.4] | 4.3 | 36 | 14.4 [12.7, 20.6] | 1.0 | 14.2 [7.7, 31.1] |
| GTM_T2 | the pipeline as it runs | 37 | 17 | 19.4 [10.1, 25.0] | -2.0 | 36 | 21.7 [10.7, 24.7] | -2.4 |  |
| GTM_T2 | V1L: chain's name, the arm's own volume | 37 | 17 | 13.3 [6.8, 23.4] | 4.9 | 36 | 15.9 [6.4, 22.2] | 1.0 | 14.9 [8.2, 27.4] |
| GTM_T2 | V2La: chain's name, the arm's own volume | 37 | 17 | 13.0 [7.9, 20.1] | 6.6 | 36 | 16.0 [11.0, 21.2] | 2.7 | 14.0 [12.0, 26.5] |
| GTM_T2 | extra V2Lc (not in force): chain's name, the arm's own volume | 37 | 17 | 13.0 [7.9, 20.1] | 6.6 | 36 | 16.0 [11.0, 21.2] | 2.7 | 14.0 [12.0, 26.5] |
| ORN_T0 | the pipeline as it runs | 37 | 17 | 18.8 [9.6, 34.8] | 5.1 | 36 | 25.1 [14.7, 35.8] | 1.9 |  |
| ORN_T0 | V1L: chain's name, the arm's own volume | 37 | 17 | 17.3 [9.6, 29.2] | 14.2 | 36 | 18.6 [11.0, 29.2] | 10.0 | 19.4 [10.6, 40.0] |
| ORN_T0 | V2La: chain's name, the arm's own volume | 37 | 17 | 16.2 [11.1, 26.1] | 14.0 | 36 | 18.9 [12.0, 26.4] | 12.0 | 19.6 [11.4, 29.2] |
| ORN_T0 | extra V2Lc (not in force): chain's name, the arm's own volume | 37 | 17 | 16.2 [11.1, 26.1] | 14.0 | 36 | 18.9 [12.0, 26.4] | 12.0 | 19.6 [11.4, 29.2] |
| ORN_T0 | V1L: chain's name, owner's arm C1 | 37 | 17 | 14.4 [6.7, 26.0] | -0.2 | 36 | 15.8 [10.4, 25.5] | -0.5 | 14.1 [8.5, 31.6] |
| ORN_T0 | V2La: chain's name, owner's arm C1 | 37 | 17 | 13.1 [6.5, 20.4] | 4.3 | 36 | 14.4 [12.7, 20.6] | 1.0 | 14.2 [7.7, 31.1] |
| ORN_T0 | V1L: true name, owner's arm C1 | 37 | 17 | 14.4 [6.7, 26.0] | -0.2 | 36 | 15.8 [10.4, 25.5] | -0.5 | 14.1 [8.5, 31.6] |
| ORN_T0 | V2La: true name, owner's arm C1 | 37 | 17 | 13.1 [6.5, 20.4] | 4.3 | 36 | 14.4 [12.7, 20.6] | 1.0 | 14.2 [7.7, 31.1] |
| ORN_T2 | the pipeline as it runs | 37 | 17 | 19.1 [8.8, 23.8] | -3.2 | 36 | 21.7 [11.0, 25.6] | -3.2 |  |
| ORN_T2 | V1L: chain's name, the arm's own volume | 37 | 17 | 15.1 [7.9, 22.3] | 3.8 | 36 | 14.8 [8.5, 23.2] | -0.4 | 14.2 [9.4, 28.6] |
| ORN_T2 | V2La: chain's name, the arm's own volume | 37 | 17 | 13.3 [9.0, 20.0] | 5.0 | 36 | 15.7 [9.2, 21.9] | -1.1 | 14.5 [12.6, 25.6] |
| ORN_T2 | extra V2Lc (not in force): chain's name, the arm's own volume | 37 | 17 | 13.3 [9.0, 20.0] | 5.0 | 36 | 15.7 [9.2, 21.9] | -1.1 | 14.5 [12.6, 25.6] |

#### Table L1b (version 2, after the look): the same on all weighed objects, mass only, all 46 weighed development objects, line: all weighed objects

Mass on all 46 weighed objects (the reading rule of amendment A3: mass is read on this line next to the declared line).

| arm | line | n obj | n fam | mass APE [95% CI] | mass signed |
|---|---|---|---|---|---|
| BASE | the pipeline as it runs | 46 | 19 | 22.2 [17.9, 35.1] | 5.5 |
| BASE | V1L: chain's name, the arm's own volume | 46 | 19 | 21.9 [15.0, 29.5] | 5.8 |
| BASE | V2La: chain's name, the arm's own volume | 46 | 19 | 21.6 [14.0, 33.2] | 8.0 |
| BASE | extra V2Lc (not in force): chain's name, the arm's own volume | 46 | 19 | 22.2 [14.0, 33.2] | 8.0 |
| BASE | V1L: chain's name, owner's arm C1 | 46 | 19 | 19.2 [10.4, 29.5] | -3.7 |
| BASE | V2La: chain's name, owner's arm C1 | 46 | 19 | 19.1 [9.8, 30.0] | -1.2 |
| BASE | V1L: true name, owner's arm C1 | 46 | 19 | 17.2 [8.0, 31.6] | -0.5 |
| BASE | V2La: true name, owner's arm C1 | 46 | 19 | 13.7 [7.0, 20.5] | 4.9 |
| FROZEN1 | the pipeline as it runs | 46 | 19 | 24.9 [18.0, 34.3] | -12.3 |
| FROZEN1 | V1L: chain's name, the arm's own volume | 46 | 19 | 20.4 [12.9, 29.2] | -8.9 |
| FROZEN1 | V2La: chain's name, the arm's own volume | 46 | 19 | 18.7 [12.9, 27.7] | -2.7 |
| FROZEN1 | extra V2Lc (not in force): chain's name, the arm's own volume | 46 | 19 | 18.7 [12.9, 27.7] | -2.7 |
| CAP | the pipeline as it runs | 46 | 19 | 21.7 [13.6, 33.7] | -6.9 |
| CAP | V1L: chain's name, the arm's own volume | 46 | 19 | 18.5 [12.6, 33.0] | -2.3 |
| CAP | V2La: chain's name, the arm's own volume | 46 | 19 | 19.4 [12.6, 30.3] | -0.9 |
| CAP | extra V2Lc (not in force): chain's name, the arm's own volume | 46 | 19 | 22.8 [12.9, 30.3] | -1.2 |
| SEG | the pipeline as it runs | 46 | 19 | 21.5 [14.0, 39.4] | -1.2 |
| SEG | V1L: chain's name, the arm's own volume | 46 | 19 | 21.5 [12.1, 32.9] | 3.8 |
| SEG | V2La: chain's name, the arm's own volume | 46 | 19 | 24.4 [12.1, 33.2] | 5.1 |
| SEG | extra V2Lc (not in force): chain's name, the arm's own volume | 46 | 19 | 24.4 [12.1, 33.2] | 5.1 |
| SEG | V1L: chain's name, owner's arm C1 | 46 | 19 | 21.0 [9.2, 32.1] | -5.9 |
| SEG | V2La: chain's name, owner's arm C1 | 46 | 19 | 22.0 [7.9, 33.4] | -5.0 |
| SEG | V1L: true name, owner's arm C1 | 46 | 19 | 17.2 [8.0, 31.6] | -0.5 |
| SEG | V2La: true name, owner's arm C1 | 46 | 19 | 13.7 [7.0, 20.5] | 4.9 |
| NAM8 | the pipeline as it runs | 46 | 19 | 20.5 [13.3, 34.1] | -4.7 |
| NAM8 | V1L: chain's name, the arm's own volume | 46 | 19 | 17.8 [12.3, 29.4] | -1.0 |
| NAM8 | V2La: chain's name, the arm's own volume | 46 | 19 | 18.2 [12.3, 28.1] | 0.1 |
| NAM8 | extra V2Lc (not in force): chain's name, the arm's own volume | 46 | 19 | 21.2 [12.7, 28.1] | -0.7 |
| GTM_T0 | the pipeline as it runs | 46 | 19 | 25.4 [14.1, 42.5] | 5.8 |
| GTM_T0 | V1L: chain's name, the arm's own volume | 46 | 19 | 24.1 [10.5, 36.2] | 12.9 |
| GTM_T0 | V2La: chain's name, the arm's own volume | 46 | 19 | 20.3 [12.2, 28.3] | 16.7 |
| GTM_T0 | extra V2Lc (not in force): chain's name, the arm's own volume | 46 | 19 | 20.3 [12.2, 28.3] | 16.7 |
| GTM_T0 | V1L: chain's name, owner's arm C1 | 46 | 19 | 17.2 [8.0, 31.6] | -0.5 |
| GTM_T0 | V2La: chain's name, owner's arm C1 | 46 | 19 | 13.7 [7.0, 20.5] | 4.9 |
| GTM_T0 | V1L: true name, owner's arm C1 | 46 | 19 | 17.2 [8.0, 31.6] | -0.5 |
| GTM_T0 | V2La: true name, owner's arm C1 | 46 | 19 | 13.7 [7.0, 20.5] | 4.9 |
| GTM_T2 | the pipeline as it runs | 46 | 19 | 21.0 [11.7, 30.3] | 0.3 |
| GTM_T2 | V1L: chain's name, the arm's own volume | 46 | 19 | 18.8 [11.7, 28.5] | 4.9 |
| GTM_T2 | V2La: chain's name, the arm's own volume | 46 | 19 | 13.7 [12.2, 21.0] | 7.2 |
| GTM_T2 | extra V2Lc (not in force): chain's name, the arm's own volume | 46 | 19 | 13.7 [12.2, 21.0] | 7.2 |
| ORN_T0 | the pipeline as it runs | 46 | 19 | 25.4 [12.9, 40.9] | 5.6 |
| ORN_T0 | V1L: chain's name, the arm's own volume | 46 | 19 | 24.3 [12.5, 34.0] | 12.1 |
| ORN_T0 | V2La: chain's name, the arm's own volume | 46 | 19 | 19.8 [13.3, 28.1] | 14.2 |
| ORN_T0 | extra V2Lc (not in force): chain's name, the arm's own volume | 46 | 19 | 19.8 [13.3, 28.1] | 14.2 |
| ORN_T0 | V1L: chain's name, owner's arm C1 | 46 | 19 | 17.2 [8.0, 31.6] | -0.5 |
| ORN_T0 | V2La: chain's name, owner's arm C1 | 46 | 19 | 13.7 [7.0, 20.5] | 4.9 |
| ORN_T0 | V1L: true name, owner's arm C1 | 46 | 19 | 17.2 [8.0, 31.6] | -0.5 |
| ORN_T0 | V2La: true name, owner's arm C1 | 46 | 19 | 13.7 [7.0, 20.5] | 4.9 |
| ORN_T2 | the pipeline as it runs | 46 | 19 | 20.9 [13.1, 29.2] | -3.7 |
| ORN_T2 | V1L: chain's name, the arm's own volume | 46 | 19 | 18.2 [11.9, 26.9] | 3.8 |
| ORN_T2 | V2La: chain's name, the arm's own volume | 46 | 19 | 17.1 [12.3, 24.2] | 5.3 |
| ORN_T2 | extra V2Lc (not in force): chain's name, the arm's own volume | 46 | 19 | 17.1 [12.3, 24.2] | 5.3 |

#### Table L1c (version 2, after the look): the mass lines split into the 27 development objects and the 19 held-out meshes of G2, arms BASE and FROZEN1

For version 1 the 19 meshes of G2 are new foods (no row, the shipped rule); for version 2 they are seen foods (leave-one-object-out rows). Mass APE with the interval, on all weighed objects and on the declared line; kcal E0 on the declared line.

| arm | group | line | n obj / n fam (all weighed) | mass APE all weighed [95% CI] | n obj / n fam (declared) | mass APE declared [95% CI] | n kcal | kcal E0 APE declared [95% CI] |
|---|---|---|---|---|---|---|---|---|
| BASE | DEV27 | the pipeline as it runs | 27 / 12 | 18.3 [6.0, 37.6] | 24 / 11 | 18.0 [5.9, 28.7] | 23 | 25.0 [16.0, 52.5] |
| BASE | DEV27 | V1L: chain's name, the arm's own volume | 27 / 12 | 17.3 [5.1, 29.5] | 24 / 11 | 15.0 [4.9, 28.7] | 23 | 16.4 [10.0, 52.5] |
| BASE | DEV27 | V2La: chain's name, the arm's own volume | 27 / 12 | 19.2 [5.1, 29.2] | 24 / 11 | 14.9 [4.6, 28.7] | 23 | 17.8 [9.0, 52.5] |
| BASE | DEV27 | V1L: true name, owner's arm C1 | 27 / 12 | 14.3 [7.0, 28.8] | 24 / 11 | 14.1 [6.7, 26.0] | 23 | 15.7 [12.9, 20.7] |
| BASE | DEV27 | V2La: true name, owner's arm C1 | 27 / 12 | 14.9 [6.7, 28.5] | 24 / 11 | 14.0 [6.5, 25.6] | 23 | 14.5 [12.7, 20.7] |
| BASE | G2 | the pipeline as it runs | 19 / 7 | 28.9 [19.5, 61.7] | 13 / 6 | 21.8 [18.8, 46.6] | 13 | 54.5 [36.7, 82.7] |
| BASE | G2 | V1L: chain's name, the arm's own volume | 19 / 7 | 28.9 [19.5, 61.7] | 13 / 6 | 21.8 [18.8, 46.6] | 13 | 54.5 [36.7, 82.7] |
| BASE | G2 | V2La: chain's name, the arm's own volume | 19 / 7 | 33.2 [19.5, 38.2] | 13 / 6 | 21.1 [15.9, 36.3] | 13 | 46.8 [27.7, 70.5] |
| BASE | G2 | V1L: true name, owner's arm C1 | 19 / 7 | 28.9 [5.7, 58.0] | 13 / 6 | 17.5 [3.3, 38.2] | 13 | 17.5 [3.0, 58.6] |
| BASE | G2 | V2La: true name, owner's arm C1 | 19 / 7 | 13.5 [5.8, 34.4] | 13 / 6 | 11.5 [4.9, 14.4] | 13 | 14.3 [5.1, 34.2] |
| FROZEN1 | DEV27 | the pipeline as it runs | 27 / 12 | 22.7 [13.8, 28.4] | 24 / 11 | 23.0 [14.0, 28.4] | 23 | 23.1 [20.0, 42.2] |
| FROZEN1 | DEV27 | V1L: chain's name, the arm's own volume | 27 / 12 | 14.1 [10.8, 23.2] | 24 / 11 | 14.9 [12.3, 23.2] | 23 | 19.0 [8.5, 31.4] |
| FROZEN1 | DEV27 | V2La: chain's name, the arm's own volume | 27 / 12 | 13.6 [10.8, 23.5] | 24 / 11 | 14.6 [12.0, 23.5] | 23 | 18.8 [8.1, 30.8] |
| FROZEN1 | G2 | the pipeline as it runs | 19 / 7 | 32.9 [20.0, 63.0] | 13 / 6 | 25.2 [14.2, 45.5] | 13 | 56.5 [25.6, 73.7] |
| FROZEN1 | G2 | V1L: chain's name, the arm's own volume | 19 / 7 | 32.9 [18.0, 63.0] | 13 / 6 | 25.2 [14.2, 45.5] | 13 | 53.9 [25.6, 73.7] |
| FROZEN1 | G2 | V2La: chain's name, the arm's own volume | 19 / 7 | 32.9 [18.0, 40.2] | 13 / 6 | 27.5 [15.4, 45.5] | 13 | 43.4 [25.6, 71.8] |

#### Table L2a (version 2, after the look): paired, version 2 minus version 1 and version 2 minus the pipeline as it runs, all 46 weighed development objects, line: declared primary (no mass_suspect)

A minus B on the items where both are valid, the same family draws for both; a negative difference means version 2 (or the function) has the lower error. V2Lac = the steps in force (a, b); with no alias given and step (c) out it is the same number as V2La. Mass and kcal E0 (the E1 pairs are in `b_paired.csv`). Words as in stage K1.

| arm | series | measure | pair A minus B | n | n fam | median APE A | median APE B | diff of medians [CI] | median of diffs [CI] | word |
|---|---|---|---|---|---|---|---|---|---|---|
| BASE | chain's name, the arm's own volume | mass | V2Lac minus V1L | 37 | 17 | 19.2 | 19.5 | -0.3 [-5.0, 1.9] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain's name, the arm's own volume | mass | V2Lac minus the pipeline as it runs | 37 | 17 | 19.2 | 21.1 | -1.9 [-6.4, 1.6] | 0.0 [-1.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain's name, the arm's own volume | kcal E0 | V2Lac minus V1L | 36 | 17 | 25.3 | 24.6 | 0.6 [-17.8, 6.9] | 0.0 [-0.1, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain's name, the arm's own volume | kcal E0 | V2Lac minus the pipeline as it runs | 36 | 17 | 25.3 | 32.3 | -7.1 [-17.8, 2.7] | 0.0 [-8.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain's name, owner's arm C1 | mass | V2Lac minus V1L | 37 | 17 | 14.1 | 15.8 | -1.7 [-5.3, 5.3] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain's name, owner's arm C1 | mass | V2Lac minus the pipeline as it runs | 37 | 17 | 14.1 | 21.1 | -7.0 [-11.5, 6.3] | -4.0 [-11.2, 2.6] | NO RESOLVABLE DIFFERENCE |
| BASE | chain's name, owner's arm C1 | kcal E0 | V2Lac minus V1L | 36 | 17 | 20.7 | 20.7 | 0.0 [-11.3, 0.0] | 0.0 [-0.2, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain's name, owner's arm C1 | kcal E0 | V2Lac minus the pipeline as it runs | 36 | 17 | 20.7 | 32.3 | -11.6 [-20.2, 3.7] | -8.6 [-18.8, -1.4] | NO RESOLVABLE DIFFERENCE |
| BASE | true name, owner's arm C1 | mass | V2Lac minus V1L | 37 | 17 | 13.1 | 14.4 | -1.3 [-10.1, 0.5] | -0.3 [-2.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | true name, owner's arm C1 | kcal E0 | V2Lac minus V1L | 36 | 17 | 14.4 | 15.8 | -1.4 [-6.2, 2.9] | -0.3 [-1.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | chain's name, the arm's own volume | mass | V2Lac minus V1L | 37 | 17 | 18.0 | 18.0 | -0.1 [-1.3, 1.3] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | chain's name, the arm's own volume | mass | V2Lac minus the pipeline as it runs | 37 | 17 | 18.0 | 23.2 | -5.2 [-11.4, 0.5] | 0.0 [-2.9, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | chain's name, the arm's own volume | kcal E0 | V2Lac minus V1L | 36 | 17 | 21.9 | 22.3 | -0.4 [-10.5, 1.8] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | chain's name, the arm's own volume | kcal E0 | V2Lac minus the pipeline as it runs | 36 | 17 | 21.9 | 28.1 | -6.2 [-15.6, 0.0] | 0.0 [-4.3, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | chain's name, the arm's own volume | mass | V2Lac minus V1L | 37 | 17 | 18.1 | 13.6 | 4.5 [-0.3, 6.4] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | chain's name, the arm's own volume | mass | V2Lac minus the pipeline as it runs | 37 | 17 | 18.1 | 20.0 | -1.9 [-11.8, 2.9] | 0.0 [-3.8, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | chain's name, the arm's own volume | kcal E0 | V2Lac minus V1L | 36 | 17 | 18.5 | 18.6 | -0.1 [-4.6, 1.2] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | chain's name, the arm's own volume | kcal E0 | V2Lac minus the pipeline as it runs | 36 | 17 | 18.5 | 20.8 | -2.4 [-10.1, 0.0] | 0.0 [-1.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain's name, the arm's own volume | mass | V2Lac minus V1L | 37 | 17 | 16.8 | 16.9 | -0.1 [-0.2, 6.6] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain's name, the arm's own volume | mass | V2Lac minus the pipeline as it runs | 37 | 17 | 16.8 | 18.1 | -1.3 [-6.5, 9.2] | 0.0 [-0.5, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain's name, the arm's own volume | kcal E0 | V2Lac minus V1L | 36 | 17 | 23.2 | 23.3 | -0.1 [-13.8, 1.2] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain's name, the arm's own volume | kcal E0 | V2Lac minus the pipeline as it runs | 36 | 17 | 23.2 | 30.3 | -7.1 [-16.0, 0.2] | 0.0 [-4.1, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain's name, owner's arm C1 | mass | V2Lac minus V1L | 37 | 17 | 15.4 | 14.3 | 1.2 [-1.5, 6.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain's name, owner's arm C1 | mass | V2Lac minus the pipeline as it runs | 37 | 17 | 15.4 | 18.1 | -2.7 [-11.4, 8.1] | 0.5 [-13.7, 3.6] | DISAGREE |
| SEG | chain's name, owner's arm C1 | kcal E0 | V2Lac minus V1L | 36 | 17 | 21.3 | 21.3 | 0.0 [-5.6, 0.0] | 0.0 [-0.2, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain's name, owner's arm C1 | kcal E0 | V2Lac minus the pipeline as it runs | 36 | 17 | 21.3 | 30.3 | -8.9 [-19.0, 6.6] | -7.8 [-20.3, 3.3] | NO RESOLVABLE DIFFERENCE |
| SEG | true name, owner's arm C1 | mass | V2Lac minus V1L | 37 | 17 | 13.1 | 14.4 | -1.3 [-10.1, 0.5] | -0.3 [-2.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | true name, owner's arm C1 | kcal E0 | V2Lac minus V1L | 36 | 17 | 14.4 | 15.8 | -1.4 [-6.2, 2.9] | -0.3 [-1.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | chain's name, the arm's own volume | mass | V2Lac minus V1L | 37 | 17 | 13.6 | 12.9 | 0.6 [-1.3, 4.5] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | chain's name, the arm's own volume | mass | V2Lac minus the pipeline as it runs | 37 | 17 | 13.6 | 19.1 | -5.5 [-12.3, 0.6] | 0.0 [-3.8, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | chain's name, the arm's own volume | kcal E0 | V2Lac minus V1L | 36 | 17 | 18.5 | 18.6 | -0.1 [-4.6, 1.1] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | chain's name, the arm's own volume | kcal E0 | V2Lac minus the pipeline as it runs | 36 | 17 | 18.5 | 20.8 | -2.4 [-10.6, 0.0] | 0.0 [-1.1, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | chain's name, the arm's own volume | mass | V2Lac minus V1L | 37 | 17 | 17.2 | 17.1 | 0.0 [-7.4, 4.2] | -0.2 [-2.3, 0.0] | DISAGREE |
| GTM_T0 | chain's name, the arm's own volume | mass | V2Lac minus the pipeline as it runs | 37 | 17 | 17.2 | 19.3 | -2.1 [-13.4, 3.8] | -3.4 [-11.2, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | chain's name, the arm's own volume | kcal E0 | V2Lac minus V1L | 36 | 17 | 18.7 | 18.7 | 0.0 [-7.1, 4.6] | -0.3 [-1.5, 0.0] | DISAGREE |
| GTM_T0 | chain's name, the arm's own volume | kcal E0 | V2Lac minus the pipeline as it runs | 36 | 17 | 18.7 | 26.2 | -7.4 [-15.0, 3.3] | -3.7 [-13.9, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | chain's name, owner's arm C1 | mass | V2Lac minus V1L | 37 | 17 | 13.1 | 14.4 | -1.3 [-10.1, 0.5] | -0.3 [-2.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | chain's name, owner's arm C1 | mass | V2Lac minus the pipeline as it runs | 37 | 17 | 13.1 | 19.3 | -6.2 [-18.5, 0.6] | -12.1 [-16.5, -0.6] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | chain's name, owner's arm C1 | kcal E0 | V2Lac minus V1L | 36 | 17 | 14.4 | 15.8 | -1.4 [-6.2, 2.9] | -0.3 [-1.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | chain's name, owner's arm C1 | kcal E0 | V2Lac minus the pipeline as it runs | 36 | 17 | 14.4 | 26.2 | -11.7 [-19.9, 0.1] | -12.2 [-16.0, -1.6] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | true name, owner's arm C1 | mass | V2Lac minus V1L | 37 | 17 | 13.1 | 14.4 | -1.3 [-10.1, 0.5] | -0.3 [-2.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | true name, owner's arm C1 | kcal E0 | V2Lac minus V1L | 36 | 17 | 14.4 | 15.8 | -1.4 [-6.2, 2.9] | -0.3 [-1.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | chain's name, the arm's own volume | mass | V2Lac minus V1L | 37 | 17 | 13.0 | 13.3 | -0.3 [-7.6, 3.6] | -0.1 [-1.3, 0.2] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | chain's name, the arm's own volume | mass | V2Lac minus the pipeline as it runs | 37 | 17 | 13.0 | 19.4 | -6.4 [-11.7, 1.9] | -3.8 [-11.8, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | chain's name, the arm's own volume | kcal E0 | V2Lac minus V1L | 36 | 17 | 16.0 | 15.9 | 0.1 [-4.4, 5.9] | -0.1 [-1.1, 0.2] | DISAGREE |
| GTM_T2 | chain's name, the arm's own volume | kcal E0 | V2Lac minus the pipeline as it runs | 36 | 17 | 16.0 | 21.7 | -5.7 [-10.2, 2.5] | -3.8 [-15.3, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | chain's name, the arm's own volume | mass | V2Lac minus V1L | 37 | 17 | 16.2 | 17.3 | -1.1 [-9.0, 3.7] | 0.0 [-1.2, 0.5] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | chain's name, the arm's own volume | mass | V2Lac minus the pipeline as it runs | 37 | 17 | 16.2 | 18.8 | -2.7 [-12.0, 3.9] | -3.4 [-11.1, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | chain's name, the arm's own volume | kcal E0 | V2Lac minus V1L | 36 | 17 | 18.9 | 18.6 | 0.3 [-6.4, 4.7] | -0.2 [-0.8, 0.0] | DISAGREE |
| ORN_T0 | chain's name, the arm's own volume | kcal E0 | V2Lac minus the pipeline as it runs | 36 | 17 | 18.9 | 25.1 | -6.3 [-13.6, 2.6] | -3.8 [-13.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | chain's name, owner's arm C1 | mass | V2Lac minus V1L | 37 | 17 | 13.1 | 14.4 | -1.3 [-10.1, 0.5] | -0.3 [-2.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | chain's name, owner's arm C1 | mass | V2Lac minus the pipeline as it runs | 37 | 17 | 13.1 | 18.8 | -5.8 [-17.2, 1.0] | -10.2 [-15.6, 0.3] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | chain's name, owner's arm C1 | kcal E0 | V2Lac minus V1L | 36 | 17 | 14.4 | 15.8 | -1.4 [-6.2, 2.9] | -0.3 [-1.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | chain's name, owner's arm C1 | kcal E0 | V2Lac minus the pipeline as it runs | 36 | 17 | 14.4 | 25.1 | -10.7 [-20.1, 0.0] | -10.6 [-16.1, -1.4] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | true name, owner's arm C1 | mass | V2Lac minus V1L | 37 | 17 | 13.1 | 14.4 | -1.3 [-10.1, 0.5] | -0.3 [-2.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | true name, owner's arm C1 | kcal E0 | V2Lac minus V1L | 36 | 17 | 14.4 | 15.8 | -1.4 [-6.2, 2.9] | -0.3 [-1.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | chain's name, the arm's own volume | mass | V2Lac minus V1L | 37 | 17 | 13.3 | 15.1 | -1.8 [-4.5, 3.4] | -0.2 [-1.3, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | chain's name, the arm's own volume | mass | V2Lac minus the pipeline as it runs | 37 | 17 | 13.3 | 19.1 | -5.8 [-9.2, 3.2] | -4.6 [-11.1, -0.1] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | chain's name, the arm's own volume | kcal E0 | V2Lac minus V1L | 36 | 17 | 15.7 | 14.8 | 0.9 [-3.4, 5.5] | -0.2 [-1.1, 0.0] | DISAGREE |
| ORN_T2 | chain's name, the arm's own volume | kcal E0 | V2Lac minus the pipeline as it runs | 36 | 17 | 15.7 | 21.7 | -6.1 [-11.6, 2.8] | -4.9 [-13.2, -0.1] | NO RESOLVABLE DIFFERENCE |

#### Table L2b (version 2, after the look): the same pairs on all weighed objects, mass only, all 46 weighed development objects, line: all weighed objects

| arm | series | measure | pair A minus B | n | n fam | median APE A | median APE B | diff of medians [CI] | median of diffs [CI] | word |
|---|---|---|---|---|---|---|---|---|---|---|
| BASE | chain's name, the arm's own volume | mass | V2Lac minus V1L | 46 | 19 | 21.6 | 21.9 | -0.3 [-5.3, 5.6] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain's name, the arm's own volume | mass | V2Lac minus the pipeline as it runs | 46 | 19 | 21.6 | 22.2 | -0.7 [-6.1, 4.7] | 0.0 [-0.5, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain's name, owner's arm C1 | mass | V2Lac minus V1L | 46 | 19 | 19.1 | 19.2 | -0.1 [-4.7, 5.8] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain's name, owner's arm C1 | mass | V2Lac minus the pipeline as it runs | 46 | 19 | 19.1 | 22.2 | -3.1 [-10.5, 4.6] | -5.9 [-12.7, -1.7] | NO RESOLVABLE DIFFERENCE |
| BASE | true name, owner's arm C1 | mass | V2Lac minus V1L | 46 | 19 | 13.7 | 17.2 | -3.6 [-15.3, 0.5] | -0.3 [-3.2, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | chain's name, the arm's own volume | mass | V2Lac minus V1L | 46 | 19 | 18.7 | 20.4 | -1.7 [-4.6, 1.1] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | chain's name, the arm's own volume | mass | V2Lac minus the pipeline as it runs | 46 | 19 | 18.7 | 24.9 | -6.2 [-11.5, 0.0] | 0.0 [-4.1, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | chain's name, the arm's own volume | mass | V2Lac minus V1L | 46 | 19 | 19.4 | 18.5 | 0.9 [-2.5, 5.1] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | chain's name, the arm's own volume | mass | V2Lac minus the pipeline as it runs | 46 | 19 | 19.4 | 21.7 | -2.3 [-10.4, 2.8] | 0.0 [-3.8, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain's name, the arm's own volume | mass | V2Lac minus V1L | 46 | 19 | 24.4 | 21.5 | 2.9 [-0.3, 6.7] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain's name, the arm's own volume | mass | V2Lac minus the pipeline as it runs | 46 | 19 | 24.4 | 21.5 | 2.9 [-7.7, 8.6] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain's name, owner's arm C1 | mass | V2Lac minus V1L | 46 | 19 | 22.0 | 21.0 | 1.0 [-0.8, 6.9] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain's name, owner's arm C1 | mass | V2Lac minus the pipeline as it runs | 46 | 19 | 22.0 | 21.5 | 0.5 [-12.4, 8.5] | -2.5 [-13.7, 3.3] | DISAGREE |
| SEG | true name, owner's arm C1 | mass | V2Lac minus V1L | 46 | 19 | 13.7 | 17.2 | -3.6 [-15.3, 0.5] | -0.3 [-3.2, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | chain's name, the arm's own volume | mass | V2Lac minus V1L | 46 | 19 | 18.2 | 17.8 | 0.4 [-1.3, 4.6] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | chain's name, the arm's own volume | mass | V2Lac minus the pipeline as it runs | 46 | 19 | 18.2 | 20.5 | -2.3 [-11.8, 1.5] | 0.0 [-3.8, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | chain's name, the arm's own volume | mass | V2Lac minus V1L | 46 | 19 | 20.3 | 24.1 | -3.7 [-9.7, 4.1] | -0.2 [-3.2, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | chain's name, the arm's own volume | mass | V2Lac minus the pipeline as it runs | 46 | 19 | 20.3 | 25.4 | -5.0 [-16.0, 2.6] | -3.8 [-9.1, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | chain's name, owner's arm C1 | mass | V2Lac minus V1L | 46 | 19 | 13.7 | 17.2 | -3.6 [-15.3, 0.5] | -0.3 [-3.2, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | chain's name, owner's arm C1 | mass | V2Lac minus the pipeline as it runs | 46 | 19 | 13.7 | 25.4 | -11.7 [-25.5, -2.3] | -12.2 [-17.0, -1.5] | BETTER |
| GTM_T0 | true name, owner's arm C1 | mass | V2Lac minus V1L | 46 | 19 | 13.7 | 17.2 | -3.6 [-15.3, 0.5] | -0.3 [-3.2, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | chain's name, the arm's own volume | mass | V2Lac minus V1L | 46 | 19 | 13.7 | 18.8 | -5.1 [-9.5, 0.8] | -0.2 [-2.2, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | chain's name, the arm's own volume | mass | V2Lac minus the pipeline as it runs | 46 | 19 | 13.7 | 21.0 | -7.2 [-12.4, 1.2] | -4.3 [-10.8, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | chain's name, the arm's own volume | mass | V2Lac minus V1L | 46 | 19 | 19.8 | 24.3 | -4.5 [-9.6, 3.1] | -0.2 [-2.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | chain's name, the arm's own volume | mass | V2Lac minus the pipeline as it runs | 46 | 19 | 19.8 | 25.4 | -5.6 [-14.6, 2.3] | -3.5 [-9.7, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | chain's name, owner's arm C1 | mass | V2Lac minus V1L | 46 | 19 | 13.7 | 17.2 | -3.6 [-15.3, 0.5] | -0.3 [-3.2, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | chain's name, owner's arm C1 | mass | V2Lac minus the pipeline as it runs | 46 | 19 | 13.7 | 25.4 | -11.7 [-23.5, -1.8] | -11.0 [-16.0, -2.1] | BETTER |
| ORN_T0 | true name, owner's arm C1 | mass | V2Lac minus V1L | 46 | 19 | 13.7 | 17.2 | -3.6 [-15.3, 0.5] | -0.3 [-3.2, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | chain's name, the arm's own volume | mass | V2Lac minus V1L | 46 | 19 | 17.1 | 18.2 | -1.0 [-5.1, 0.6] | -0.2 [-2.1, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | chain's name, the arm's own volume | mass | V2Lac minus the pipeline as it runs | 46 | 19 | 17.1 | 20.9 | -3.8 [-9.4, 1.0] | -4.9 [-9.8, -0.1] | NO RESOLVABLE DIFFERENCE |

#### Table L2c (version 2, after the look): extra, what step (c) would have done: V2Lc (steps (a) + (c), not in force) minus V2La, all 46 weighed development objects, line: declared primary (no mass_suspect)

Not part of the frozen version; shown because the rule of the freeze text removed step (c) and the reader may ask what it cost or gained on the pipeline's own names.

| arm | series | measure | pair A minus B | n | n fam | median APE A | median APE B | diff of medians [CI] | median of diffs [CI] | word |
|---|---|---|---|---|---|---|---|---|---|---|
| BASE | chain's name, the arm's own volume | mass | V2Lc minus V2La | 37 | 17 | 19.5 | 19.2 | 0.3 [-1.7, 4.2] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain's name, the arm's own volume | kcal E0 | V2Lc minus V2La | 36 | 17 | 25.3 | 25.3 | 0.0 [-2.2, 0.8] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain's name, owner's arm C1 | mass | V2Lc minus V2La | 37 | 17 | 14.1 | 14.1 | 0.0 [-5.6, 3.9] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain's name, owner's arm C1 | kcal E0 | V2Lc minus V2La | 36 | 17 | 20.7 | 20.7 | 0.0 [-11.3, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | true name, owner's arm C1 | mass | V2Lc minus V2La | 37 | 17 | 13.1 | 13.1 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | true name, owner's arm C1 | kcal E0 | V2Lc minus V2La | 36 | 17 | 14.4 | 14.4 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | chain's name, the arm's own volume | mass | V2Lc minus V2La | 37 | 17 | 18.0 | 18.0 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | chain's name, the arm's own volume | kcal E0 | V2Lc minus V2La | 36 | 17 | 21.9 | 21.9 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | chain's name, the arm's own volume | mass | V2Lc minus V2La | 37 | 17 | 22.4 | 18.1 | 4.3 [0.0, 9.8] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | chain's name, the arm's own volume | kcal E0 | V2Lc minus V2La | 36 | 17 | 20.1 | 18.5 | 1.6 [0.0, 10.4] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain's name, the arm's own volume | mass | V2Lc minus V2La | 37 | 17 | 16.8 | 16.8 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain's name, the arm's own volume | kcal E0 | V2Lc minus V2La | 36 | 17 | 23.2 | 23.2 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain's name, owner's arm C1 | mass | V2Lc minus V2La | 37 | 17 | 15.4 | 15.4 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain's name, owner's arm C1 | kcal E0 | V2Lc minus V2La | 36 | 17 | 21.3 | 21.3 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | true name, owner's arm C1 | mass | V2Lc minus V2La | 37 | 17 | 13.1 | 13.1 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | true name, owner's arm C1 | kcal E0 | V2Lc minus V2La | 36 | 17 | 14.4 | 14.4 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | chain's name, the arm's own volume | mass | V2Lc minus V2La | 37 | 17 | 18.7 | 13.6 | 5.1 [0.0, 9.8] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | chain's name, the arm's own volume | kcal E0 | V2Lc minus V2La | 36 | 17 | 20.1 | 18.5 | 1.6 [0.0, 9.3] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | chain's name, the arm's own volume | mass | V2Lc minus V2La | 37 | 17 | 17.2 | 17.2 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | chain's name, the arm's own volume | kcal E0 | V2Lc minus V2La | 36 | 17 | 18.7 | 18.7 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | chain's name, owner's arm C1 | mass | V2Lc minus V2La | 37 | 17 | 13.1 | 13.1 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | chain's name, owner's arm C1 | kcal E0 | V2Lc minus V2La | 36 | 17 | 14.4 | 14.4 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | true name, owner's arm C1 | mass | V2Lc minus V2La | 37 | 17 | 13.1 | 13.1 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | true name, owner's arm C1 | kcal E0 | V2Lc minus V2La | 36 | 17 | 14.4 | 14.4 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | chain's name, the arm's own volume | mass | V2Lc minus V2La | 37 | 17 | 13.0 | 13.0 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | chain's name, the arm's own volume | kcal E0 | V2Lc minus V2La | 36 | 17 | 16.0 | 16.0 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | chain's name, the arm's own volume | mass | V2Lc minus V2La | 37 | 17 | 16.2 | 16.2 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | chain's name, the arm's own volume | kcal E0 | V2Lc minus V2La | 36 | 17 | 18.9 | 18.9 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | chain's name, owner's arm C1 | mass | V2Lc minus V2La | 37 | 17 | 13.1 | 13.1 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | chain's name, owner's arm C1 | kcal E0 | V2Lc minus V2La | 36 | 17 | 14.4 | 14.4 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | true name, owner's arm C1 | mass | V2Lc minus V2La | 37 | 17 | 13.1 | 13.1 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | true name, owner's arm C1 | kcal E0 | V2Lc minus V2La | 36 | 17 | 14.4 | 14.4 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | chain's name, the arm's own volume | mass | V2Lc minus V2La | 37 | 17 | 13.3 | 13.3 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | chain's name, the arm's own volume | kcal E0 | V2Lc minus V2La | 36 | 17 | 15.7 | 15.7 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |

#### Table B1 (version 2, after the look): the development table of section 6.3 with all 46 weighed objects, arm C1 at T0, ground-truth masks, true names, all 46 weighed development objects

Each object is priced with a table built without itself (V1L: version 1; V2La: version 2). The shipped rule on the shipped gate's volume is mode s on arm R0. `declared` = no mass_suspect object; `all` = all weighed objects. The same lines with the sam masks and for the 27 and 19 objects separately are in `b2_cells.csv`.

| sensor | line | series | n | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|---|---|
| ip | declared | volume, C1 (owner's primary arm) | 37 | 17 | 6.5 [2.9, 17.0] | 12.7 [7.1, 18.6] | 34.9 [16.2, 37.0] | 4.7 [-0.3, 14.4] |
| ip | declared | volume, R0 (shipped gate) | 37 | 17 | 16.3 [10.9, 23.9] | 20.4 [13.5, 27.6] | 47.3 [21.9, 49.3] | 15.9 [10.6, 21.7] |
| ip | declared | mass: V1L, function dsh on C1 | 37 | 17 | 14.3 [6.2, 24.0] | 21.5 [11.6, 31.6] | 43.5 [25.5, 67.6] | 1.5 [-6.0, 18.5] |
| ip | declared | mass: V2La, function dsh on C1 | 37 | 17 | 12.7 [6.4, 20.2] | 18.1 [11.1, 25.0] | 37.9 [18.3, 59.1] | 5.6 [-5.8, 14.6] |
| ip | declared | mass: the shipped rule on the shipped gate's volume (mode s on R0) | 37 | 17 | 19.3 [10.4, 35.8] | 29.0 [16.1, 42.1] | 61.4 [29.9, 65.5] | 5.2 [-11.9, 29.1] |
| ip | declared | kcal E0: V1L, function dsh on C1 | 36 | 17 | 16.3 [10.6, 19.9] | 24.5 [13.3, 36.7] | 57.9 [22.0, 70.1] | 1.0 [-15.3, 15.0] |
| ip | declared | kcal E0: V2La, function dsh on C1 | 36 | 17 | 14.7 [11.1, 19.7] | 20.3 [13.0, 27.7] | 37.3 [21.3, 59.1] | 2.6 [-13.9, 13.1] |
| ip | declared | kcal E0: the shipped rule on R0 | 36 | 17 | 26.2 [14.3, 35.7] | 32.8 [20.0, 46.2] | 62.9 [38.4, 85.9] | 1.6 [-16.3, 26.7] |
| ip | declared | kcal E1: V1L, function dsh on C1 | 36 | 17 | 13.8 [7.8, 32.0] | 27.5 [14.6, 41.0] | 57.9 [33.8, 78.4] | 4.5 [-6.0, 20.5] |
| ip | declared | kcal E1: V2La, function dsh on C1 | 36 | 17 | 13.8 [7.6, 27.5] | 23.1 [14.0, 31.7] | 48.4 [32.7, 59.1] | 6.6 [-5.8, 16.6] |
| ip | all | volume, C1 (owner's primary arm) | 46 | 19 | 7.5 [4.3, 16.4] | 13.2 [8.3, 18.2] | 34.9 [20.8, 37.7] | 4.5 [-0.3, 12.5] |
| ip | all | volume, R0 (shipped gate) | 46 | 19 | 16.6 [10.9, 23.8] | 21.0 [15.1, 27.0] | 47.5 [25.4, 53.2] | 15.9 [10.2, 21.5] |
| ip | all | mass: V1L, function dsh on C1 | 46 | 19 | 16.5 [7.3, 32.0] | 30.0 [18.7, 41.9] | 63.9 [36.4, 147.4] | 3.5 [-6.0, 18.5] |
| ip | all | mass: V2La, function dsh on C1 | 46 | 19 | 13.8 [7.3, 23.0] | 25.9 [17.1, 36.6] | 53.8 [35.6, 139.4] | 6.2 [-3.4, 14.5] |
| ip | all | mass: the shipped rule on the shipped gate's volume (mode s on R0) | 46 | 19 | 25.4 [14.1, 42.5] | 37.2 [23.7, 51.5] | 63.2 [52.7, 175.1] | 5.8 [-11.9, 29.1] |
| ip | all | kcal E0: V1L, function dsh on C1 | 45 | 19 | 16.9 [11.9, 28.9] | 31.5 [19.5, 43.8] | 69.3 [41.3, 127.0] | 1.5 [-14.1, 15.0] |
| ip | all | kcal E0: V2La, function dsh on C1 | 45 | 19 | 15.6 [12.8, 23.7] | 27.1 [18.6, 36.9] | 56.4 [32.9, 116.8] | 3.7 [-4.2, 13.1] |
| ip | all | kcal E0: the shipped rule on R0 | 45 | 19 | 30.6 [15.5, 38.4] | 39.2 [26.0, 53.3] | 68.1 [51.3, 152.9] | 3.7 [-15.5, 26.7] |
| ip | all | kcal E1: V1L, function dsh on C1 | 45 | 19 | 17.8 [9.8, 33.9] | 34.0 [21.4, 46.8] | 75.1 [52.2, 127.0] | 5.4 [-6.0, 20.5] |
| ip | all | kcal E1: V2La, function dsh on C1 | 45 | 19 | 15.3 [10.0, 31.7] | 29.5 [20.2, 39.8] | 56.6 [38.0, 121.0] | 10.0 [-3.6, 18.4] |
| v3b | declared | volume, C1 (owner's primary arm) | 37 | 17 | 6.2 [3.7, 9.9] | 11.1 [6.6, 16.1] | 34.2 [11.4, 41.6] | 1.7 [-2.3, 7.2] |
| v3b | declared | volume, R0 (shipped gate) | 37 | 17 | 11.8 [10.3, 16.3] | 18.5 [13.1, 25.0] | 48.3 [18.0, 61.8] | 10.5 [6.0, 15.7] |
| v3b | declared | mass: V1L, function dsh on C1 | 37 | 17 | 14.6 [10.2, 21.7] | 22.4 [13.7, 31.6] | 48.4 [26.4, 63.5] | 0.7 [-12.7, 14.2] |
| v3b | declared | mass: V2La, function dsh on C1 | 37 | 17 | 12.5 [7.7, 17.9] | 18.1 [11.4, 24.8] | 44.3 [21.5, 65.0] | 0.7 [-8.9, 10.5] |
| v3b | declared | mass: the shipped rule on the shipped gate's volume (mode s on R0) | 37 | 17 | 23.5 [11.8, 36.5] | 30.7 [20.0, 41.6] | 57.9 [41.4, 72.1] | 3.7 [-22.8, 22.9] |
| v3b | declared | kcal E0: V1L, function dsh on C1 | 36 | 17 | 15.8 [10.2, 26.1] | 25.9 [15.2, 37.5] | 55.9 [28.4, 77.0] | -3.7 [-15.8, 12.6] |
| v3b | declared | kcal E0: V2La, function dsh on C1 | 36 | 17 | 15.2 [10.1, 21.5] | 21.3 [13.5, 29.1] | 48.4 [25.2, 65.0] | -1.6 [-14.6, 10.1] |
| v3b | declared | kcal E0: the shipped rule on R0 | 36 | 17 | 27.1 [10.1, 41.9] | 33.3 [20.4, 46.3] | 70.2 [43.7, 82.6] | -1.2 [-30.4, 18.4] |
| v3b | declared | kcal E1: V1L, function dsh on C1 | 36 | 17 | 15.4 [9.4, 35.7] | 28.0 [15.7, 41.1] | 60.9 [35.7, 77.0] | 1.2 [-12.0, 14.2] |
| v3b | declared | kcal E1: V2La, function dsh on C1 | 36 | 17 | 14.1 [9.7, 21.5] | 23.0 [13.9, 32.3] | 53.5 [28.8, 65.0] | 2.0 [-3.3, 11.1] |
| v3b | all | volume, C1 (owner's primary arm) | 46 | 19 | 6.8 [4.4, 10.4] | 11.6 [7.7, 15.8] | 35.1 [13.8, 41.6] | 1.4 [-2.7, 6.4] |
| v3b | all | volume, R0 (shipped gate) | 46 | 19 | 11.8 [10.3, 16.1] | 18.9 [13.7, 24.9] | 50.2 [23.7, 61.8] | 10.4 [3.7, 12.7] |
| v3b | all | mass: V1L, function dsh on C1 | 46 | 19 | 16.9 [11.4, 26.6] | 29.6 [19.6, 40.4] | 64.5 [46.0, 124.0] | 0.0 [-12.0, 14.2] |
| v3b | all | mass: V2La, function dsh on C1 | 46 | 19 | 12.9 [9.2, 21.5] | 24.7 [16.8, 34.4] | 56.7 [36.2, 119.2] | 1.6 [-4.7, 10.8] |
| v3b | all | mass: the shipped rule on the shipped gate's volume (mode s on R0) | 46 | 19 | 23.9 [15.9, 39.0] | 37.3 [25.6, 49.9] | 73.4 [51.0, 153.6] | 2.7 [-21.7, 22.9] |
| v3b | all | kcal E0: V1L, function dsh on C1 | 45 | 19 | 21.9 [13.5, 30.2] | 31.6 [20.8, 42.9] | 67.2 [48.4, 109.9] | -2.3 [-15.4, 12.6] |
| v3b | all | kcal E0: V2La, function dsh on C1 | 45 | 19 | 16.0 [11.6, 23.6] | 26.9 [18.8, 36.2] | 64.3 [34.9, 105.6] | -1.1 [-14.1, 11.1] |
| v3b | all | kcal E0: the shipped rule on R0 | 45 | 19 | 31.2 [14.7, 42.5] | 38.6 [25.9, 52.0] | 75.6 [47.5, 128.3] | -0.8 [-24.6, 18.4] |
| v3b | all | kcal E1: V1L, function dsh on C1 | 45 | 19 | 19.2 [11.1, 38.4] | 33.2 [21.6, 45.4] | 71.7 [51.0, 109.9] | 0.7 [-11.0, 14.3] |
| v3b | all | kcal E1: V2La, function dsh on C1 | 45 | 19 | 15.3 [11.6, 29.0] | 28.2 [19.3, 38.2] | 64.3 [46.4, 105.6] | 2.1 [-2.5, 11.9] |

#### Table B2 (version 2, after the look): paired lines of the development table with 46 objects, arm C1 at T0, ground-truth masks, all 46 weighed development objects

B1 = V2La minus V1L (function dsh on C1); B2 = V1L (dsh on C1) minus the shipped rule on the shipped gate's volume; B3 = V2La (dsh on C1) minus the shipped rule on the shipped gate's volume. A negative difference means the first has the lower error. Words as in stage K1.

| sensor | line | pair | measure | A minus B | n | n fam | median APE A | median APE B | diff of medians [CI] | median of diffs [CI] | word |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ip | declared | B1 | mass | V2La minus V1L, dsh on C1 | 37 | 17 | 12.7 | 14.3 | -1.7 [-7.8, 0.6] | -0.3 [-2.3, 0.0] | NO RESOLVABLE DIFFERENCE |
| ip | declared | B1 | kcal E0 | V2La minus V1L, dsh on C1 | 36 | 17 | 14.7 | 16.3 | -1.6 [-4.2, 1.6] | -0.2 [-1.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| ip | declared | B1 | kcal E1 | V2La minus V1L, dsh on C1 | 36 | 17 | 13.8 | 13.8 | 0.0 [-11.4, 1.9] | -0.3 [-1.5, 0.0] | NO RESOLVABLE DIFFERENCE |
| ip | declared | B2 | mass | V1L dsh on C1 minus the shipped rule on R0 | 37 | 17 | 14.3 | 19.3 | -4.9 [-15.0, 1.7] | -8.9 [-12.7, 0.0] | NO RESOLVABLE DIFFERENCE |
| ip | declared | B2 | kcal E0 | V1L dsh on C1 minus the shipped rule on R0 | 36 | 17 | 16.3 | 26.2 | -9.9 [-18.5, 0.3] | -9.0 [-14.3, -2.6] | NO RESOLVABLE DIFFERENCE |
| ip | declared | B3 | mass | V2La dsh on C1 minus the shipped rule on R0 | 37 | 17 | 12.7 | 19.3 | -6.6 [-19.9, -0.1] | -10.5 [-16.1, 0.0] | BETTER |
| ip | declared | B3 | kcal E0 | V2La dsh on C1 minus the shipped rule on R0 | 36 | 17 | 14.7 | 26.2 | -11.4 [-19.7, -0.2] | -11.4 [-16.4, -0.8] | BETTER |
| ip | all | B1 | mass | V2La minus V1L, dsh on C1 | 46 | 19 | 13.8 | 16.5 | -2.7 [-13.0, 0.4] | -0.3 [-3.2, 0.0] | NO RESOLVABLE DIFFERENCE |
| ip | all | B1 | kcal E0 | V2La minus V1L, dsh on C1 | 45 | 19 | 15.6 | 16.9 | -1.4 [-7.1, 1.1] | -0.3 [-1.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| ip | all | B1 | kcal E1 | V2La minus V1L, dsh on C1 | 45 | 19 | 15.3 | 17.8 | -2.6 [-11.7, 1.5] | -0.3 [-1.5, 0.0] | NO RESOLVABLE DIFFERENCE |
| ip | all | B2 | mass | V1L dsh on C1 minus the shipped rule on R0 | 46 | 19 | 16.5 | 25.4 | -8.9 [-15.0, 0.2] | -8.7 [-12.5, -0.1] | NO RESOLVABLE DIFFERENCE |
| ip | all | B2 | kcal E0 | V1L dsh on C1 minus the shipped rule on R0 | 45 | 19 | 16.9 | 30.6 | -13.6 [-18.4, -0.2] | -8.5 [-13.6, -1.1] | BETTER |
| ip | all | B3 | mass | V2La dsh on C1 minus the shipped rule on R0 | 46 | 19 | 13.8 | 25.4 | -11.6 [-25.4, -3.3] | -10.7 [-16.0, -3.1] | BETTER |
| ip | all | B3 | kcal E0 | V2La dsh on C1 minus the shipped rule on R0 | 45 | 19 | 15.6 | 30.6 | -15.0 [-20.3, -0.4] | -10.9 [-15.9, -4.4] | BETTER |
| v3b | declared | B1 | mass | V2La minus V1L, dsh on C1 | 37 | 17 | 12.5 | 14.6 | -2.0 [-7.0, 0.5] | -0.4 [-1.9, 0.0] | NO RESOLVABLE DIFFERENCE |
| v3b | declared | B1 | kcal E0 | V2La minus V1L, dsh on C1 | 36 | 17 | 15.2 | 15.8 | -0.6 [-8.5, 0.7] | -0.2 [-1.3, 0.0] | NO RESOLVABLE DIFFERENCE |
| v3b | declared | B1 | kcal E1 | V2La minus V1L, dsh on C1 | 36 | 17 | 14.1 | 15.4 | -1.3 [-14.3, 1.1] | -0.3 [-1.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| v3b | declared | B2 | mass | V1L dsh on C1 minus the shipped rule on R0 | 37 | 17 | 14.6 | 23.5 | -9.0 [-15.4, -0.3] | -9.3 [-13.7, -3.6] | BETTER |
| v3b | declared | B2 | kcal E0 | V1L dsh on C1 minus the shipped rule on R0 | 36 | 17 | 15.8 | 27.1 | -11.3 [-19.2, 2.0] | -8.5 [-14.2, -3.9] | NO RESOLVABLE DIFFERENCE |
| v3b | declared | B3 | mass | V2La dsh on C1 minus the shipped rule on R0 | 37 | 17 | 12.5 | 23.5 | -11.0 [-19.7, -2.6] | -11.9 [-16.4, -5.6] | BETTER |
| v3b | declared | B3 | kcal E0 | V2La dsh on C1 minus the shipped rule on R0 | 36 | 17 | 15.2 | 27.1 | -11.9 [-24.5, 1.7] | -12.7 [-17.1, -2.2] | NO RESOLVABLE DIFFERENCE |
| v3b | all | B1 | mass | V2La minus V1L, dsh on C1 | 46 | 19 | 12.9 | 16.9 | -4.0 [-14.3, -0.1] | -0.3 [-1.9, 0.0] | BETTER |
| v3b | all | B1 | kcal E0 | V2La minus V1L, dsh on C1 | 45 | 19 | 16.0 | 21.9 | -5.9 [-12.1, 0.5] | -0.2 [-1.7, 0.0] | NO RESOLVABLE DIFFERENCE |
| v3b | all | B1 | kcal E1 | V2La minus V1L, dsh on C1 | 45 | 19 | 15.3 | 19.2 | -3.8 [-14.3, 0.8] | -0.3 [-1.7, 0.0] | NO RESOLVABLE DIFFERENCE |
| v3b | all | B2 | mass | V1L dsh on C1 minus the shipped rule on R0 | 46 | 19 | 16.9 | 23.9 | -7.0 [-17.4, -1.9] | -8.8 [-13.1, -3.6] | BETTER |
| v3b | all | B2 | kcal E0 | V1L dsh on C1 minus the shipped rule on R0 | 45 | 19 | 21.9 | 31.2 | -9.3 [-17.1, -1.0] | -7.7 [-12.5, -3.9] | BETTER |
| v3b | all | B3 | mass | V2La dsh on C1 minus the shipped rule on R0 | 46 | 19 | 12.9 | 23.9 | -11.0 [-23.6, -4.7] | -12.3 [-19.0, -5.1] | BETTER |
| v3b | all | B3 | kcal E0 | V2La dsh on C1 minus the shipped rule on R0 | 45 | 19 | 16.0 | 31.2 | -15.3 [-22.3, -1.2] | -11.9 [-17.1, -3.4] | BETTER |

#### Table R1 (version 2, after the look): the share of the weighed objects whose true value lies inside the 80 % range, arm C1 at T0, ground-truth masks, all 46 weighed development objects

The range of a value v is [v exp(-h), v exp(h)] with h the convolved half-width: the volume log-errors of the DEV items of the same arm, sensor and mask source (the file of version 1) combined with the residuals of the stage (version 1: `frozen/halfwidths.json`; version 2: `v2_candidate/halfwidths.json`), the half-width of the density source of the item (row or shipped rule). Each object is priced with a table built without itself. Interval: family bootstrap. These are development figures; no held-out check of the ranges of version 2 exists.

| line | sensor | measure | n obj | n fam | version 1 (V1L): inside the 80 % range | version 2 (V2La): inside the 80 % range | V1L: row / shipped rule | V2La: row / shipped rule |
|---|---|---|---|---|---|---|---|---|
| all | ip | mass | 46 | 19 | 29 of 46 (63.0 % [45.3, 80.4]) | 32 of 46 (69.6 % [55.6, 82.6]) | 27 / 19 | 43 / 3 |
| all | ip | kcal E0 | 45 | 19 | 33 of 45 (73.3 % [58.0, 86.7]) | 34 of 45 (75.6 % [60.0, 88.1]) | 26 / 19 | 42 / 3 |
| all | ip | kcal E1 | 45 | 19 | 34 of 45 (75.6 % [60.5, 88.9]) | 35 of 45 (77.8 % [63.9, 88.9]) | 26 / 19 | 42 / 3 |
| all | v3b | mass | 46 | 19 | 31 of 46 (67.4 % [48.9, 83.7]) | 34 of 46 (73.9 % [60.0, 86.0]) | 27 / 19 | 43 / 3 |
| all | v3b | kcal E0 | 45 | 19 | 31 of 45 (68.9 % [53.7, 82.2]) | 33 of 45 (73.3 % [58.3, 85.1]) | 26 / 19 | 42 / 3 |
| all | v3b | kcal E1 | 45 | 19 | 33 of 45 (73.3 % [57.5, 86.8]) | 33 of 45 (73.3 % [55.6, 86.4]) | 26 / 19 | 42 / 3 |
| declared | ip | mass | 37 | 17 | 26 of 37 (70.3 % [52.6, 87.5]) | 29 of 37 (78.4 % [63.6, 91.7]) | 24 / 13 | 35 / 2 |
| declared | ip | kcal E0 | 36 | 17 | 29 of 36 (80.6 % [66.7, 92.7]) | 30 of 36 (83.3 % [69.0, 93.9]) | 23 / 13 | 34 / 2 |
| declared | ip | kcal E1 | 36 | 17 | 30 of 36 (83.3 % [70.0, 94.7]) | 30 of 36 (83.3 % [70.4, 93.8]) | 23 / 13 | 34 / 2 |
| declared | v3b | mass | 37 | 17 | 28 of 37 (75.7 % [59.4, 90.5]) | 30 of 37 (81.1 % [66.7, 92.9]) | 24 / 13 | 35 / 2 |
| declared | v3b | kcal E0 | 36 | 17 | 27 of 36 (75.0 % [60.0, 87.9]) | 29 of 36 (80.6 % [66.7, 91.4]) | 23 / 13 | 34 / 2 |
| declared | v3b | kcal E1 | 36 | 17 | 29 of 36 (80.6 % [65.5, 93.0]) | 29 of 36 (80.6 % [62.1, 93.2]) | 23 / 13 | 34 / 2 |

**Reading (after the look).** Every statement below is about development figures.

1. *The pipeline's own numbers hardly move.* On the declared line the median mass APE with the chain's name on the arm's own volume is 19.5 for version 1 and 19.2 for version 2 (BASE), and 18.0 and 18.0 (FROZEN1). The paired lines of version 2 minus version 1 on the 46 weighed objects read 14 DISAGREE, 37 NO RESOLVABLE DIFFERENCE on the declared line (51 lines) and 51 NO RESOLVABLE DIFFERENCE on all weighed objects (51 lines). DISAGREE is the word of stage K1 for a line whose difference of medians and median of differences have opposite signs. The lines that are not NO RESOLVABLE DIFFERENCE are, on the declared line: BASE true c1 kcal_e1 (DISAGREE), SEG true c1 kcal_e1 (DISAGREE), GTM_T0 chain own mass (DISAGREE), GTM_T0 chain own kcal_e0 (DISAGREE), GTM_T0 chain own kcal_e1 (DISAGREE), GTM_T0 chain c1 kcal_e1 (DISAGREE), GTM_T0 true c1 kcal_e1 (DISAGREE), GTM_T2 chain own kcal_e0 (DISAGREE), ORN_T0 chain own kcal_e0 (DISAGREE), ORN_T0 chain own kcal_e1 (DISAGREE), ORN_T0 chain c1 kcal_e1 (DISAGREE), ORN_T0 true c1 kcal_e1 (DISAGREE), ORN_T2 chain own kcal_e0 (DISAGREE), ORN_T2 chain own kcal_e1 (DISAGREE); on all weighed objects: none. Over the 13 mass series of the declared line (chain's name, own volume and arm C1) version 2 has the lower median in 9 and the higher in 4. The largest rise is CAP, own volume (13.6 to 18.1) and the largest fall is ORN_T2, own volume (15.1 to 13.3).
2. *The names are why.* For BASE the chain's name has a table row for 13 of the 46 weighed items under version 1 and for 21 under version 2 (table L0), because the table has 55 rows instead of 36 and the 19 meshes of G2 are in it. The rows added are mostly the row of the true food (12 to 16 items), but also the row of another food (1 to 5 items). A wrong name keeps its error: the table gives a measured density to the food that the chain named, and that food is not the item.
3. *The planner's expectation of amendment A4 item 7.* (i) The mass with the true name on arm C1 for BASE on all 46 weighed objects goes from 17.2 (V1L) to 13.7 (V2La). The value of version 2 is inside the range of 12 to 15 that the planner expected. On the declared line it goes from 14.4 to 13.1. (ii) For the five arms whose names come from the chain, the median kcal E0 APE with the chain's name moves by at most 0.6 points on the declared line (BASE, own volume: 24.6 to 25.3; 7 series compared) and by at most 5.3 points on all weighed objects (SEG, C1 volume: 34.0 to 28.8). The planner expected a move of less than 3 points. On the declared line, which is the kcal line of amendment A3, that is met. On all weighed objects it is not met. With the four oracle arms added, the largest moves are 1.4 points (declared line, ORN_T0, C1 volume) and 5.3 points (all weighed objects, SEG, C1 volume).
4. *Where the gain on the true name comes from.* Table L1c splits the 46 objects. For the 27 development objects the mass with the true name on arm C1 does not move (14.3 to 14.9 on all weighed objects, BASE). For the 19 meshes of G2 it goes from 28.9 to 13.5. Those meshes are new foods for version 1 (the shipped rule) and seen foods for version 2 (a row built from the other objects of the category). The gain is therefore the effect of rows for foods that version 1 did not have, which is what the larger table is for. It is not an effect of the name step.
5. *Against the pipeline as it runs.* Version 2 has the lower median than the pipeline in most lines, and in most of them the interval contains 0: the paired lines of version 2 minus the pipeline read 2 BETTER, 3 DISAGREE, 34 NO RESOLVABLE DIFFERENCE on the declared line (39 lines) and 2 BETTER, 3 DISAGREE, 34 NO RESOLVABLE DIFFERENCE on all weighed objects (39 lines). The lines that are not NO RESOLVABLE DIFFERENCE are, on the declared line: CAP chain own kcal_e1 (DISAGREE), SEG chain c1 mass (DISAGREE), SEG chain c1 kcal_e1 (DISAGREE), GTM_T0 chain c1 kcal_e1 (BETTER), ORN_T0 chain c1 kcal_e1 (BETTER); on all weighed objects: FROZEN1 chain own kcal_e1 (DISAGREE), CAP chain own kcal_e1 (DISAGREE), SEG chain c1 mass (DISAGREE), GTM_T0 chain c1 mass (BETTER), ORN_T0 chain c1 mass (BETTER).
6. *Step (c) is out; what it would have done.* Table L2c shows V2Lc minus V2La on the declared line: 51 NO RESOLVABLE DIFFERENCE (51 lines). For most arms nothing changes. For CAP and NAM8 step (c) would have raised the median mass error on the arm's own volume (by 4.3 and 5.1 points; the intervals contain 0).
7. *The development table of section 6.3 with 46 objects (tables B1 and B2).* On arm C1 at T0 with ground-truth masks and true names, version 2 against version 1 (pair B1) reads 1 BETTER, 11 NO RESOLVABLE DIFFERENCE (12 lines). Version 2 against the shipped rule on the shipped gate's volume (pair B3) reads 7 BETTER, 1 NO RESOLVABLE DIFFERENCE (8 lines), and version 1 against it (pair B2) reads 4 BETTER, 4 NO RESOLVABLE DIFFERENCE (8 lines). Both versions with a measured volume arm do better than the shipped rule on its own gate volume, and version 2 shows the word BETTER in more lines than version 1.
8. *Ranges (table R1).* The share of the 46 weighed objects whose true mass lies inside the 80 % range at arm C1 with ground-truth masks is 29 of 46 (63.0 %) for version 1 and 32 of 46 (69.6 %) for version 2 with the sensor ip, and 31 of 46 (67.4 %) and 34 of 46 (73.9 %) with the sensor v3b. On the declared line the shares are 26 of 37 (70.3 %) and 29 of 37 (78.4 %) (ip) and 28 of 37 (75.7 %) and 30 of 37 (81.1 %) (v3b). Version 2 is higher in all four comparisons, and none of the shares of all weighed objects reaches 80 %. The intervals overlap. The ranges were built on the same objects, and the volume log-errors include the scored items.
9. *In one sentence.* With step (c) out, version 2 differs from version 1 in its larger table and its mass-ok population. On the 46 weighed objects the medians are lower for version 2 in most lines, the paired lines mostly show no resolvable difference, and the largest move is on the 19 meshes of G2 (the true name on arm C1, 28.9 to 13.5, with overlapping intervals), which are seen foods for version 2 and new foods for version 1. The share of true masses inside the 80 % range is higher for version 2 in all four comparisons, and none of the differences is resolved.

### 8.4 Freeze of version 2 (the planner's text, 2026-12-06 12:29 CST by the clock read before writing; written after stage K7a had been verified and BEFORE the name measurements and the DEV lines of stage K7b were computed)

**The commit that adds this text together with `results/par_kcal/v2/FREEZE_V2.json` is the freeze commit of version 2.** Its hash is logged in `/home/nate/Thesis/COORDINATION.md`. Version 1 (commit 56eeedee) stays what it is; nothing below replaces it.

1. **What is frozen.**
   - The table `results/par_kcal/v2/table.json`: a byte copy of the candidate of stage K7a (sha256 `352a3d3422a5275d206bfb19d50e1de149a4bdfe3b38b44140f9c1a120a63ee2`; 55 rows from the 226 mass-ok objects of U2; t2 = 0.0301, s2 = 0.0168 as stored in it).
   - The six half-widths `results/par_kcal/v2/halfwidths.json` and the residual file `results/par_kcal/v2/resid_true_volume.csv`: byte copies of the candidate files of stage K7a (sha256 `40749373526e4094d5357aa95f81993cc2cbb534ffafdb21d774090718175085` and `db49153f04770a09639b251c168a2068023e0c410143988c9cf7cf4aafaa41bb`). With a volume arm the half-width is the convolution of these residuals with the volume log-errors of the DEV items of the same arm, capture, sensor and mask source, from the same file as version 1 (`results/par_kcal/frozen/vol_logerr_dev.csv`).
   - The function: mass = the reported volume x the shrunk density of a row when the name resolves to a row by steps (a) to (c) of amendment A4 item 6 (with its guard and its list of describing words, as written there), otherwise the shipped rule S fed with that volume through the carve convention; kcal = mass x the E0 value per 100 g of the name as it was given (primary), E1 next to it as a labelled secondary.
   - The code: `pipeline/eval/par_kcal_v2.py` and the version-1 modules it calls, with their sha256 in `FREEZE_V2.json`; the batch command that prices a CSV of (name, volume) rows with version 1 or version 2.
2. **One rule about step (c), fixed before its numbers exist.** Step (c) (describing words) is part of version 2 unless, on MAIN's name lists of the reference arms, it sends more chain names to the row of ANOTHER category than to the row of the true category (counted over the names that step (a) does not resolve, all arms together). In that case version 2 is frozen with steps (a), (b) and (d) only, and the freeze file and this section say so. No other result of stage K7b changes what is frozen.
3. **What version 2 is.** A version developed after the look at the weights of the 59 objects of G1, G2 and G3. Every figure of it in sections 7 and 8 is a development figure, cross-validated at best. It is not a held-out result and is never reported as one.
4. **Where it is tested.** Without further change: (i) on MAIN's new sealed set, where only the 102 pool meshes that this track has never read count as held out for version 2 (version 1 is clean on all 135); (ii) on the weighed real session, as a line stated in advance only if the hash of this freeze commit is in `/home/nate/Thesis/COORDINATION.md` before the first scan of that session, and as an exploratory line otherwise.
5. **After this freeze.** Nothing of version 2 is changed and then scored under the name "version 2". A later change is a version 3 with its own dated section.


### 8.5 The batch command, `FREEZE_V2.json` and `verify`

**The command.** Prices a csv of (name, volume) rows with version 1 or version 2:

```
run_py.sh mod par_kcal_v2 price-csv --version 1|2 --in IN.csv --out OUT.csv [--aliases ALIASES.csv]
run_py.sh mod par_kcal_v2 verify
```

The input needs the columns `name` and `volume_ml` (the volume in mL: the reported volume of whatever volume arm produced it). Every other column is passed through unchanged, in the order of the input; an input that already has one of the output columns is refused. The aliases file has the columns `alias,row_name` and is read for version 2 only (step (b)). The output adds `mass_g`, `density_g_ml`, `density_source` (`row` or `shipped rule`), `row_category`, `row_n`, `resolve_step` (`a` or `b` for version 2, `a` or empty for version 1), `shipped_kind`, `shipped_mass_g` (the shipped rule at that volume), `kcal100_e0`, `kcal_e0` (primary), `kcal100_e1`, `kcal_e1` (secondary), `mass_lo` and `mass_hi` (the 80 % range of the density stage alone at that volume: the mass times exp(-h) and exp(h), with the half-width of the density source from the half-widths file of that version; a volume arm adds its own error, see the convolved half-width in `par_kcal_v2.conv_h_v2`) and `version`. Version 1 is the frozen function of commit 56eeedee (exact match of the normalised name only, the frozen table and half-widths). Version 2 is the function of this section with the table of `results/par_kcal/v2/`. The output is deterministic: no clock, no random number. A row that cannot be priced (empty name, a volume that is not positive) refuses the whole file, and nothing is written. Names of TEST categories are priced inside the sanctioned lift of the guard (the command does it after it has validated `FREEZE.json`). The kcal lookups read the name as it was given. An example (files kept in `results/par_kcal/k7/`):

Input `b_batch_example_in.csv` and aliases `b_batch_example_aliases.csv`:

```
id,name,volume_ml
e1,Bread Slice,180
e2,green beans,300
e3,grilled chicken breast,250
e4,food,150
```

```
alias,row_name
bread slice,Yeast_bread
```

Output of version 2 (`b_batch_example_out_v2.csv`):

```
id,name,volume_ml,mass_g,density_g_ml,density_source,row_category,row_n,resolve_step,shipped_kind,shipped_mass_g,kcal100_e0,kcal_e0,kcal100_e1,kcal_e1,mass_lo,mass_hi,version
e1,Bread Slice,180,57.440724738647546,0.3191151374369308,row,Yeast_bread,5,b,pieces,50.400000000000006,265.0,152.217920557416,267.0,153.36673505218894,48.728548710408994,67.71055050519651,"version 2 (developed after the look, frozen; name resolution steps a, b, then the shipped rule)"
e2,green beans,300,269.87073969157404,0.8995691323052468,row,Green_Bean,3,a,pieces,158.4,31.0,83.65992930438796,31.0,83.65992930438796,228.93878070669692,318.1209226189737,"version 2 (developed after the look, frozen; name resolution steps a, b, then the shipped rule)"
e3,grilled chicken breast,250,228.375,0.9135,shipped rule,,,,solid,228.375,165.0,376.81875,175.0,399.65625,171.8582574953902,303.4776529512932,"version 2 (developed after the look, frozen; name resolution steps a, b, then the shipped rule)"
e4,food,150,91.35,0.609,shipped rule,,,,pile,91.35,143.0,130.63049999999998,75.0,68.5125,68.74330299815607,121.39106118051726,"version 2 (developed after the look, frozen; name resolution steps a, b, then the shipped rule)"
```

Output of version 1 on the same input (`b_batch_example_out_v1.csv`):

```
id,name,volume_ml,mass_g,density_g_ml,density_source,row_category,row_n,resolve_step,shipped_kind,shipped_mass_g,kcal100_e0,kcal_e0,kcal100_e1,kcal_e1,mass_lo,mass_hi,version
e1,Bread Slice,180,50.400000000000006,0.28,shipped rule,,,,pieces,50.400000000000006,265.0,133.56000000000003,267.0,134.568,38.87952650962491,65.33412898871508,"version 1 (frozen, freeze commit 56eeedee; a name has a row only by equality of the normalised strings)"
e2,green beans,300,158.4,0.528,shipped rule,,,,pieces,158.4,31.0,49.104000000000006,31.0,49.104000000000006,122.19279760167827,205.33583396453307,"version 1 (frozen, freeze commit 56eeedee; a name has a row only by equality of the normalised strings)"
e3,grilled chicken breast,250,228.375,0.9135,shipped rule,,,,solid,228.375,165.0,376.81875,175.0,399.65625,176.17285449673784,296.04527198011516,"version 1 (frozen, freeze commit 56eeedee; a name has a row only by equality of the normalised strings)"
e4,food,150,91.35,0.609,shipped rule,,,,pile,91.35,143.0,130.63049999999998,75.0,68.5125,70.46914179869513,118.41810879204606,"version 1 (frozen, freeze commit 56eeedee; a name has a row only by equality of the normalised strings)"
```

**`FREEZE_V2.json`.** `results/par_kcal/v2/` holds byte copies of the four candidate files of stage K7a (`table.json`, `table.sha256.txt`, `halfwidths.json`, `resid_true_volume.csv`) and `FREEZE_V2.json`. The record lists the sha256 of 13 files: the four copies, `pipeline/eval/par_kcal_v2.py`, the version-1 modules that it imports (par_kcal_e100.py, par_kcal_est.py, par_kcal_heldout.py, par_kcal_price.py, par_kcal_rows.py, par_kcal_truth.py), `results/par_kcal/frozen/FREEZE.json` and `results/par_kcal/frozen/vol_logerr_dev.csv`. It also holds the outcome of the rule on step (c), the steps in force (a, b), the list of describing words, the full hash of the freeze commit of version 1 and the date and time read from the clock when the record was written (2026-12-06 13:17:34 CST). `verify` checks every hash, the required files, the list of describing words and the steps in force against the module, and `price-csv --version 2` refuses to price when one of them differs. After the freeze commit nothing of `pipeline/eval/par_kcal_v2.py` or `results/par_kcal/v2/` changes.

**How another module prices with version 2.**

```python
from eval import par_kcal_heldout as H, par_kcal_price as P, par_kcal_v2 as V

freeze = H.validate_freeze()                       # the 17 frozen files of version 1 must match the disk
V.verify_v2()                                      # every hash of FREEZE_V2.json; raises FreezeError otherwise
table = P.load_table(V.V2_TABLE_JSON, V.V2_TABLE_SHA)
with V.guards_lifted(freeze):                      # names of TEST categories are priced only inside this lift
    res = V.price_v2("Bread Slice", 180.0, table, aliases={"bread slice": "Yeast_bread"})   # mode dsh; mode="d" or "s" for the others
# res["mass_g"], res["kcal_e0"], res["resolve_step"] ('a', 'b' or None), res["row_name"], res["density_source"] ('row' or 'shipped rule')
```

The aliases are a dict (or a list of pairs) from an alias to the name of a row; both sides are normalised by the frozen normaliser, so spelling, case and plural endings do not matter. An alias whose target is not a row is ignored (step (b) does not apply). An alias that fails the guard gives no row. `price_modes_v2` returns the three modes at once. Ranges with a volume arm use `par_kcal_v2.load_resid_v2` and `conv_h_v2` with `par_kcal_heldout.load_volerr()`.

### 8.6 What is not verified (after the look)

- Everything in this section is development data, after the look. No held-out check of version 2 exists. The first clean tests are MAIN's new sealed set (only its meshes that this track never read count) and the weighed real session, as amendment A4 item 9 and 8.4 say.
- The name lists are those of one chain on 51 scenes of 22 foods. Five arms are variants of one chain and share most of their names. The rule on step (c) rests on 1 name that went to the true row and 8 that went to another row (3 distinct names that went the wrong way and 1 the right way).
- The guard is the shipped rule's kind of a name. It is not re-implemented by the independent check, which reads the two kinds from the result file.
- The reading of A4 on the guard (a blocked name has no row and no later step is tried) is one of two possible readings. It makes no difference to the numbers here, because no name was blocked.
- V1L equals V1F, because section 6 already priced every development object with a table built without it and the meshes of G2 have no row in version 1. The comparison of version 2 with version 1 on the 19 meshes of G2 compares a seen food (version 2, leave-one-object-out rows) with a new food (version 1).
- The clusters of the bootstrap are the families of section 6. For 5 objects they differ from the families of U2.
- Arms are single runs. The arm FROZEN1 and the other arms that read T2 have no C1 lines (C1 is the owner's arm at T0). The ranges use the volume log-errors of the DEV items, which include the scored items themselves.
- The independent check does not recompute the bootstrap interval ends and does not re-implement the guard.
- The kcal truth is the sheet kcal, which is the dataset's FNDDS table times the weight, so every kcal figure is agreement with that table. E0 stays the primary lookup and E1 the secondary one.
- The item files and the tables carry sheet weights and kcal of MetaFood3D objects. Check the licence terms before any push of this branch. Nothing was pushed.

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

### A3 (planner, 2026-12-05 09:58 CST by the clock read before writing; AFTER the held-out scoring of section 5; nothing of the frozen function, table, ranges or scorer is changed by it)
1. **The flag `mass_suspect`.** Section 0.3 took it from the pool as it is. It is the union of two audit flags (`pipeline/eval/poolwide_audit.py`): `cat_density` (the object's density is an outlier within its category) and `atwater` (the sheet's kcal is more than 15 % from 4 x protein + 4 x carbohydrate + 9 x fat). Of the 15 held-out objects it removed from the primary lines of section 5, 12 carry only `atwater`, 2 carry both and 1 only `cat_density` (read from the pool records after the scoring). The `atwater` flag questions the sheet's kcal, not its weight; it removed every bell pepper, cabbage, cauliflower and cucumber object from the primary MASS line. Reading rule from here on, for every section of this document: a MASS figure is read on the line with all weighed objects next to the declared primary line, and the text says which is which; a KCAL figure keeps the declared restriction. The primary endpoints of 4.4 stay as they were computed; nothing is re-scored under another definition and called primary.
2. **Analyses after the look** (stage K6; each table carries the words "after the look"; none changes the frozen function):
   (a) the mass lines of H1 and the mass coverage of H4 on the held-out objects with the `cat_density` flag alone as the restriction (`atwater`-only objects kept);
   (b) the development table of section 3 with the five DEV scenes that MAIN restored after round 1 (MAIN's `dev_added_arm_volumes.csv`; development objects of the table, priced without themselves), the volume taken from the arm columns of MAIN's files;
   (c) "as the pipeline runs": MAIN's reference arms on the 51 DEV scenes (`results/mf3d/arms/dev_items_for_par.csv`: the chain's own name, reported volume, mass and kcal per item) against the sheet weight and kcal; the frozen function fed with the chain's NAME and (i) the chain's reported volume, (ii) the owner's arm C1 at T0 of the same scene; the share of items whose chain name equals the true name, and the errors split by that. All 46 weighed DEV objects enter (the 19 held-out ones as new foods, their weights having been read by the scoring of section 5).
3. **No second table is built here.** A table with rows from every weighed object now read (the 59 held-out ones included) would be a version developed after the look; on MAIN's new sealed set it would be scored on the 102 never-read meshes. It is the owner's decision.

### A4 (planner, 2026-12-06 11:50 CST by the clock read before writing; AFTER the held-out scoring of section 5 and the analyses of section 6; it declares VERSION 2 of the function, labelled "developed after the look" wherever it appears; the frozen version 1 (commit 56eeedee), its table, ranges, scorer and results are not changed)
What the planner had seen when writing this: all of sections 1 to 6, i.e. the bias of the shipped density for every category of the 46 held-out objects, their flags, the coverage of the ranges, and the pipeline's names on the 51 DEV scenes (counts and a few examples from MAIN's log, not MAIN's pair lists). Every number of version 2 is therefore a development figure, cross-validated at best. Its only clean tests are data that this track has never read: the 102 held-out pool meshes outside `results/par_kcal/frozen/heldout_ids.json` (MAIN's new sealed set) and the weighed real session.

1. **Why a version 2.** (i) Section 5: on new foods the shipped rule alone is at about 10 % and the piece-type foods are a third low; a measured row removes such a bias for a food that has one (section 2, cross-validated; H2 of section 5). The weights of 59 more objects have now been read, so rows for their categories can be built. (ii) Amendment A3: the flag `mass_suspect` removes objects from the mass lines for a reason that concerns the sheet's kcal. (iii) Sections 5 and 6: the range of a name priced by the shipped rule covered 63 to 67 % of all weighed held-out objects, not 80 %. (iv) Section 6: about half of the chain's names are not equal to the true name, and a part of those differ only by a describing word.
2. **The development universe of version 2 (U2).** The 184 objects of the universe of A1 plus the 59 objects of `heldout_ids.json` (G1, G2, G3): 243 pool objects, i.e. every pool mesh of split train or val and the 33 held-out pool meshes that are objects of the single-food set. The reader is a new function with a hard allow-list of exactly these ids; any other pool id is refused, and a test shows that none of the 102 other held-out meshes is opened.
3. **Populations.** MASS: an object is mass-ok when it does not carry the audit flag `cat_density`. Mass fits use mass-ok objects only. Mass lines are printed for (a) the mass-ok objects (the primary line of version 2), (b) all weighed objects, (c) the objects without `mass_suspect` (the definition of sections 1 to 3, for comparison). KCAL: unchanged (primary = objects without `mass_suspect`).
4. **Density (stage K7a, at true volume and true name).** The protocols NEW FOOD and SEEN FOOD of A2 on U2, families by the map of 0.3. The 13 estimators of 0.6 and A2 are scored again under NEW FOOD and the selection rule of 0.6, unchanged, returns X2 (S unless one of them is BETTER). D(X2) and Dsh(X2) under SEEN FOOD. The table of version 2: Dsh(X2) rows from all mass-ok objects of U2, one row per category that has at least one, with t2 and s2 estimated again on them (the estimate of 0.4). Printed with it: the version-1 figure on the same line wherever one exists; per category the version-1 density (row or rule), the version-2 row and n; the lines by shipped kind. The planner's expectation, before anything is computed: X2 = S again; NEW FOOD on U2 between 10 and 13 %; SEEN FOOD with Dsh between 5.5 and 8 %; about 54 rows.
5. **Ranges.** The six half-widths again (80 % nominal, log scale, split-conformal, built as in section 3): source `row` from the SEEN-FOOD residuals of the objects that section 3's rule admits for it, source `shipped rule` from the NEW-FOOD residuals of X2; mass on the mass-ok objects, kcal on the objects without `mass_suspect`. Cross-family coverage as in section 3 at 50, 80 and 90 % nominal, and in addition the coverage on all weighed objects. No held-out check of these ranges exists; the document says so next to them.
6. **Names (stage K7b).** Version 1 gives a name a row only when the normalised strings are equal (the frozen normaliser already cuts plural endings). Version 2 resolves a name in this order and stops at the first step that applies: (a) equality of the normalised strings; (b) an alias map supplied by the caller (alias -> row name, for instance the `name_aliases` column of the real-session sheet), by equality of the normalised strings; (c) describing words: the normalised name is split into words; a row matches when every word of the row's name is among the words of the name and every other word of the name is in the fixed list below; with more than one matching row the one with the most words is taken, and with a tie none; (d) otherwise the name has no row and is priced by X2. Guard for (b) and (c): the shipped rule must give the name the same kind as it gives the row's own name; otherwise no row. The list of describing words, fixed now and not tuned on any pair list: raw, fresh, ripe, whole, plain, cooked, baked, roasted, grilled, boiled, steamed, small, medium, large, red, green, yellow, white, brown, golden, purple. Words that change the form of the food (slice, sliced, diced, chopped, shredded, mashed, piece, chunk, floret, half, wedge, strip, fried, dried, juice) are deliberately not in it. The kcal lookup always reads the name as it was given, never the row's name. Measured on MAIN's name lists of the reference arms (names only): how many chain names reach the row of the true category under (a) alone and under (a) + (c), how many reach another row, next to MAIN's judged name levels.
7. **The pipeline as it runs, with version 2 (stage K7b; the DEV scenes; after the look).** The lines of 6.3 and 6.4 again with the version-2 table rebuilt without the scored object each time (leave-one-object-out), names resolved by (a) alone and by (a) + (c): mass and kcal (E0 primary, E1 secondary) with the chain's name on the chain's volume, with the chain's name on arm C1, and with the true name on C1; paired against version 1 and against the pipeline as it runs; words by the rule of 0.6. Expectation: the mass with the true name on C1 falls from 17.2 to between 12 and 15 on the 46 weighed objects; the kcal with the chain's name moves by less than 3 points.
8. **Freeze of version 2.** After K7a and K7b: `results/par_kcal/v2/` (the table, the half-widths, the residual files, `FREEZE_V2.json` with the sha256 of every file) and a dated section of this document. The kcal lookup stays E0 (primary) with E1 as a labelled secondary: the owner has not decided otherwise, and in the real session the kcal reference is the pipeline's own table (MAIN's pre-registration, A1 point 3), so E0 is the consistent choice there. A batch command prices a CSV of (name, volume) rows with either version.
9. **What version 2 may claim, and where it is tested.** Development figures only. It is scored without further change (i) by MAIN on its new sealed set, where only the 102 never-read meshes count as held out for version 2 (version 1 is clean on all 135), and (ii) on the weighed real session (stage K8: a read-out tool for the session's files, a rehearsal on the two existing weighed scans, and a proposal to MAIN for descriptive mass arms to be registered before the first scan of the session; the pre-registration is MAIN's document and the registration is MAIN's and the owner's decision).
10. **Not part of this amendment.** No new kcal table and no change between E0 and E1; no naming model; no paid call; no cluster job.

### A5 (planner, 2026-12-06 19:04 CST by the clock read before writing): ONE scoring of the frozen versions 1 and 2 on the 102 held-out pool meshes that this track has never read, at true volume; declared before any value of those objects is read

**Why now.** The owner will not use real data (his words in MAIN's session on 2026-12-06 at about 18:57 CST, relayed by MAIN: "we'ren ot going to use real data"). The weighed real session, the second of the two clean tests that A4 item 9 and the freeze text 8.4 item 4 name for version 2, will not exist. The first is the set of 102 held-out pool meshes outside `results/par_kcal/frozen/heldout_ids.json`. This amendment defines one scoring of the density stage alone on them. Nothing of versions 1 and 2 is changed: the freeze commits `56eeedee718c75472399f06c924d99bd8ba6fe8d` and `c0c9754d0bbbba63eee680f52e3b3df6e7d42d12` and every file their freeze files hash stay as they are, before and after.

**What the planner had seen when writing this.** Everything of sections 1 to 8. Of the 102 objects: nothing but that they exist (135 held-out meshes of `results/poolwide/v2/SPLIT_v2.json` minus the 33 that are objects of the single-food set). No id list of them had been printed to the planner, and no weight, kcal, volume, density or audit flag of any of them has been read by this track (the reader of version 2 refuses them, tested).

**Conditions, agreed with MAIN by message (2026-12-06, about 19:08 CST by MAIN's clock), because these objects are the truth of MAIN's sealed set.** (i) Versions 1 and 2 stay frozen after the reading. (ii) No sealed configuration of MAIN's uses a function of this track: the frozen pipeline keeps its shipped rule. If MAIN reports a descriptive re-priced line on its sealed rows, it uses version 2 as frozen at `c0c9754d` (with version 1 next to it): named here, before the reading, so that the choice cannot follow these objects. (iii) The list of the 102 object ids is built from metadata only (ids, categories, split labels), committed and logged with its sha256 before the reading, so that MAIN can report its sealed result with and without the stratum "objects read at object level by PAR". The reading is object-level only: sheet weight, sheet kcal, mesh volume and the pool's audit flags of these objects; no scene of the sealed set, no pipeline output.

**The run needs the owner's word in this track's own session.** The scorer's real mode refuses to start without the file `results/par_kcal/heldout2/GO.txt`, which the planner writes with the owner's words and the time only after he has said so. Until then only the dry run on development stand-ins exists.

1. **Objects.** U102 = the held-out pool meshes of `SPLIT_v2.json` that are not in `heldout_ids.json`, by id (`results/par_kcal/heldout2/ids_102.json`). An object without a sheet weight or without a mesh volume is listed and left out. Populations as in A4 item 3: mass lines on the mass-ok objects (no `cat_density` flag; primary) and on all weighed objects (second line); kcal lines on the objects without `mass_suspect` (primary) and on all (second line). Families by the map of 0.3.
2. **Functions, at the true volume (the mesh volume) and the true name (the pool's category name), each as frozen.** S = the shipped rule fed with the true volume through the carve convention; F1 = version 1 (`par_kcal_price.price`, mode dsh, table of the version-1 freeze); F2 = version 2 (`par_kcal_v2.price_v2`, mode dsh, steps (a) and (b) with no alias map, table of the version-2 freeze). Mass against the sheet weight; kcal = mass x the value per 100 g by E0 (primary) and by E1 (secondary), against the sheet kcal. Error measures as 0.4 (absolute percentage error, its median over objects; the signed median next to it).
3. **Row status of an object, from its name alone.** R12 = its name has a row in F1 and in F2; R2 = a row in F2 only (one of the 19 categories that version 2 added); R0 = no row in either (both functions are then S).
4. **Primary endpoints, named now.**
   - (Q1) SEEN FOOD, version 2: on the mass-ok objects of R12 and R2 together, the median APE of the mass by F2, and the paired difference F2 minus S on the same objects (per-object APE difference, its median, with the family-bootstrap interval of 0.3: 10 000 resamples, seed 20261205). Word by the rule of 0.6: BETTER or WORSE when the interval excludes zero, otherwise NO RESOLVABLE DIFFERENCE.
   - (Q2) SEEN FOOD, version 1: the same for F1 against S on the mass-ok objects of R12. This is the held-out test of the claim of section 2 (measured rows for seen foods), which section 5 could check on 10 objects only.
   - (Q3) RANGES: the share of the mass-ok objects whose sheet weight lies inside the 80 % mass range of F2 (the half-width of source `row` for R12 and R2, of source `shipped rule` for R0), with the family-bootstrap interval; the same for F1 next to it.
5. **Descriptive lines, same run.** All objects, each function; NEW FOOD (R0) by S; R2 alone (a new row of version 2 against the shipped rule) and R12 alone (F2 against F1: the effect of re-estimating the old rows); kcal E0 and E1 by each function; coverage of the kcal ranges; by shipped kind; a per-category table (n, geometric-mean true density, the density each function used, bias in percent); the lines on all weighed objects and on the flagged objects. A cell with fewer than 5 families is printed and marked as not assessed (no word).
6. **The planner's expectation, before any value is read.** Counts: most of the 102 objects belong to categories that have a row (R12 or R2); the planner does not know the split. Q1: F2 between 5 and 9 %, S on the same objects between 9 and 14 %, the paired difference BETTER if at least 12 families are in the cell. Q2: F1 between 5 and 9 %, BETTER against S. Q3: between 68 and 82 % for F2. NEW FOOD by S: between 8 and 14 % if the cell has at least 10 objects.
7. **How it is run.** One command, `scripts/par_kcal_heldout2.sh`, on a checkout of the commit that holds the scorer, the id list and this amendment (logged in COORDINATION.md before the run); it checks both freeze files first and stops if a hashed file differs; it reads the pool truth of exactly the ids of `ids_102.json` and of no other object; its outputs under `results/par_kcal/heldout2/` are deterministic, so that MAIN can re-run it and compare hashes. A dry-run mode exercises the whole path on development stand-ins (the 59 objects of `heldout_ids.json` in the place of the 102) and must reproduce, for those objects, the figures of F1 and S of section 5 and the leave-nothing-out figures of F2 that the frozen table gives. The real mode runs once. Its outputs are committed as they come, whatever they show.
8. **After the scoring.** Nothing of versions 1 and 2 is changed and scored again on these objects. A later version is labelled as developed after the look at all 135 held-out meshes, and no clean pool object would be left for it.

### A5.1 (planner, 2026-12-06 19:38 CST by the clock read before writing): clarifications of A5 and two more checks before the one run; written before any value of the 102 objects is read

**What the planner had seen when writing this.** The build worker's report and status file (`/home/nate/data/foodseg_par/kcal/STATUS_K9a.md`), the gates of the dry run on the 59 stand-ins (`results/par_kcal/heldout2/dryrun/gates.json`: a path test on objects already read, not a result), and the planner's own runs at commit `026e8da425af64c506cbc9dcc85d0510af6e1b8a`: the 11 tests pass, both freeze files verify (17 and 13 files), the scorer's `verify` reports the id file with sha256 `3fabaf7d02d92a3bde2a318a4531a4c1679b1fdd8c7decb761f7a4c9886c9361` and 102 ids. Of the 102 objects: that the list holds 102 ids in 30 categories and 24 families, and nothing else. `results/par_kcal/heldout2/GO.txt` does not exist and the real mode has not been run.

1. **The word of Q1 and Q2.** Item 4 of A5 shortened the rule. The word is the one of every earlier stage, as section 2 states it ("Measures, pairing, words") and as the scoring of section 5 applied it: a paired comparison gives the difference of the medians and the median of the per-object APE differences, each with its family-bootstrap interval; BETTER only when the interval of the difference of the medians lies entirely below 0 and the median of the per-object differences is negative; WORSE the mirror image; DISAGREE when the two point estimates have opposite signs; otherwise NO RESOLVABLE DIFFERENCE. That is the column `word` of `paired.csv`. The shorter reading of A5 (the interval of the median of the per-object differences alone, column `word_md`) is printed where it differs and decides nothing.

2. **A count in A5.** "Which section 5 could check on 10 objects only": section 5 scored 7 of the 10 objects it named (the three cauliflowers had no row).

3. **What the dry run on the 59 stand-ins could and could not show.** No committed table of leave-nothing-out figures of version 2 exists, so the dry run compares version 2 object by object with the batch command of version 2 on the same names and volumes (236 values), and the shipped rule and version 1 with the committed cells and objects of section 5 (5296 values). Every one of the 59 stand-ins has row status R2 (no row in version 1, a row in version 2). The branches R12 and R0, a cell that mixes row statuses, and the list of left-out objects have so far run on made-up pools only.

4. **A second path test, declared here, before the one run.** The same code path on all 243 pool objects that this track may read (the 184 development objects and the 59 of `heldout_ids.json`; the reader's allow-list of version 2), with the 102 ids as a forbidden list. It exercises R12 (the development objects of the 36 categories with a row in both versions), R2, and R0 where an allowed object has no row, on real pool records. It is a path test and not a result: both versions were fitted on these objects. Its gates: (a) the mass and kcal of the shipped rule, of version 1 and of version 2 for every object equal the batch commands of the two versions on the same names and volumes; (b) the standard-library recomputation finds no mismatch; (c) a second run is byte-identical; (d) the reader's ledger holds exactly the 243 ids and none of the 102; (e) the three row statuses that occur are counted and each non-empty status has its cells. If this needs a change of the scorer, the dry run on the 59 stand-ins is repeated with the changed scorer and must give the committed files of `results/par_kcal/heldout2/dryrun/` byte for byte (its nine output files), the gates g1 to g5 are repeated, and the commit of the real run is the commit after that change, logged before the run.

5. **A census by name, declared here.** The number of the 102 objects and of their families per row status (R12, R2, R0) and per category, computed from the ids, categories and families of `ids_102.json` and from the two frozen tables alone (item 3 of A5: the row status is a function of the name). No weight, volume, kcal, density or audit flag of any of the 102 objects is read for it. It says how many objects and families the cells of Q1 and Q2 can hold at most; how many of them are mass-ok is not known before the run. The expectations of item 6 of A5 stay as written: they were written without the census.

6. **Lines the scorer prints beyond item 5 of A5** (descriptive): the mass on the objects without `mass_suspect` (the population of version 1's primary line, for the comparison with section 5), and the coverage of the kcal ranges at true volume for version 1 and version 2.

7. Everything else of A5 stands, with MAIN's three conditions. The list of the 102 ids is `results/par_kcal/heldout2/ids_102.json` at commit `f788332916dab7bf350b41cf78eff6a9ef9be011` (the message of that commit quotes its sha256 with one character missing; the value above is the file's).

### A5.2 (planner, 2026-12-06 20:22 CST by the clock read before writing): the census shows that the declared test of version 1 is empty; a leave-one-object-out endpoint with the frozen recipe is added; written before any value of the 102 objects is read

**What the planner had seen when writing this.** The census by name of note A5.1 item 5 (`results/par_kcal/heldout2/census_names.csv`, commit `56bc8f03649074a418f25bd07e3887a25a3ace04`; made from the ids, categories and families of the id list and from the two frozen tables; an audit hook shows that no pool file was opened): of the 102 objects, none is in a category with a row in version 1 (R12: 0 objects); 22 objects in 10 categories and 8 families are in a category to which version 2 added a row (R2: avocado 4, bell pepper 2, cabbage 1, chicken breast 1, chicken thighs 3, chicken wings 3, cucumber 1, edamame 2, green bean 3, peach 2; their rows were built from 1 or 3 objects); 80 objects in 20 categories and 17 families are in a category without a row in either version (R0), 78 of them in the 18 categories that hold at least two objects. No weight, volume, kcal, density or audit flag of any of the 102 objects has been read; `GO.txt` does not exist.

**What this means for A5.** The held-out meshes of the pool lie in categories that the development universe does not hold. So: (i) Q2 of A5 (version 1 against the shipped rule on the objects with a row in both versions) has no object and cannot be scored; it is withdrawn, and the planner's expectation in A5 item 6 that most objects belong to a category with a row was wrong. (ii) Q1 (version 2 as frozen against the shipped rule on the objects with a row) can hold at most 22 objects in 8 families; it stays as declared, and the expectation "BETTER if at least 12 families" does not apply to it: with 8 families the planner expects no resolvable word. (iii) For 80 of the 102 objects both frozen versions are the shipped rule, so the run as declared would mostly measure the shipped rule on new foods (it stays a declared descriptive line, now with up to 80 objects in 17 families).

**The endpoint that is added: the frozen recipe on a new object of a food that has measured objects (Q2x).** The claim of sections 2 and 7 is that a measured density row helps a food that has one; its cross-validated development figure is 6.4 against 11.3 for the shipped rule. Its test on objects never read, with nothing fitted after the look:

1. *The recipe.* `par_kcal_v2.build_table_v2` of the frozen module of version 2 (freeze commit `c0c9754d0bbbba63eee680f52e3b3df6e7d42d12`), unchanged, with its default population rule (`flag="mass_ok"`). For a scored object o of the 102 the table is built from all pool objects this track may then read (the 243 of version 2's universe and the 102) except o: `build_table_v2(objects, exclude_ids=(o,))`. o is priced with that table by `par_kcal_v2.price_v2` (mode dsh, steps a and b with no alias map) at its mesh volume and its pool name. This is the protocol SEEN FOOD of section 2 (leave-one-object-out: the scored object never trains, its category mates do) on new objects. The worker states in the document, from the code and before the run, which constants `build_table_v2` estimates from its input and which it takes from the freeze.
2. *Q2x, primary.* On the mass-ok objects of the 102 whose leave-one-out table has a row for their name: the median APE of the mass by the leave-one-out row, and the paired comparison against the shipped rule S on the same objects, with the family bootstrap and the word of note A5.1 item 1. Strata, descriptive: the R0 categories alone (rows built from held-out objects only); the R2 categories alone, next to version 2 as frozen on the same objects (what more objects per row change).
3. *Descriptive lines of Q2x.* kcal by E0 and E1 with the leave-one-out mass; the coverage of an 80 % mass range around the leave-one-out mass with the frozen half-width of source `row`; by shipped kind; a per-category table (n, the density of the shipped rule, of the leave-one-out row, the geometric-mean true density, bias in percent); the objects without a row under leave-one-out (single-object categories, or no other mass-ok object) are listed and priced by S.
4. *Expectation, before any value is read.* S on the objects of Q2x between 10 and 18 % (the R0 categories are mostly composite or piece-type foods: sandwiches, sushi, tacos, bars, nuggets, where section 5 found the shipped rule low); the leave-one-out row between 5 and 10 %; word BETTER if the cell holds at least 12 families. Coverage of the range 65 to 82 %.
5. *Path test before the run* (extends note A5.1 item 4): the same code on the 243 objects of version 2's universe, leaving each object out, must reproduce the leave-one-out residuals of the frozen file `results/par_kcal/v2/resid_true_volume.csv`, and `build_table_v2` on the 243 objects with nothing excluded must reproduce `results/par_kcal/v2/table.json`. The scorer of commit `026e8da4` is not edited: the new endpoint and the 243-object path test live in a new module, so the dry run on the 59 stand-ins stays byte-identical; the runner runs the declared scoring of A5 first and the new endpoint second, in one run under the same `GO.txt` and the same commit check.
6. *What it is not.* Version 2 stays frozen: its table is not changed, and the leave-one-out tables are not "version 2" and are never reported under that name. The figure of Q2x is the out-of-sample error of the frozen recipe for a new object of a food with measured category mates; it is cross-fitted inside the 102 objects, and two objects of one category that are near-copies of each other would make it optimistic (the per-category table shows the categories).

**For MAIN's sealed set (named now, before the reading, as its condition ii asks).** The frozen pipeline keeps its shipped rule in every sealed configuration. If MAIN reports descriptive re-priced lines on its sealed rows, the only candidates are: (a) version 2 as frozen at `c0c9754d`, with version 1 next to it (as in A5); (b) the leave-one-out table of point 1 for the item's object (the recipe of version 2 on all pool objects except that object). No other density function of this track is offered for the sealed rows.

**After the run.** A table built by the same recipe from all 345 pool objects may be made for use outside the sealed evaluation (the pipeline's table for the foods of the pool). It is labelled as fitted on every pool object; no pool object is left to test it, and the figure that stands for it is Q2x. Everything else of A5 and A5.1 stands.

### A5.2, the worker's statement on the recipe, written before the run (worker K9a4, 2026-12-06 21:07 CST by the clock read before writing)

Read from `par_kcal_v2.build_table_v2`, `par_kcal_est.Fit`, `variance_components`, `shrink_weight`, `predict` and `par_kcal_price.price_modes`, before any of the 102 objects was read (`GO.txt` does not exist). Nothing of this changes the meaning of A5, A5.1 or A5.2.

**Estimated from the objects the builder is given** (re-estimated for every leave-one-out table; the scored object is removed before anything is computed, rows and variance components alike): per category row of the training objects (population `mass_ok`) n, d_row (geometric mean of d_true), m (mean of ln(d_true / d_S)), d_s (the shipped rule's density of the first training object of the category by id), w = n t2 / (n t2 + s2) and d_shrunk = d_s exp(w m); the two variance components t2 (between families) and s2 (within families) of ln(d_true / d_S) over all training objects (one-way random effects, method of moments, t2 not below 0, w = 0 when not estimable); and the family partition, which is the merge map of 0.3 applied to the categories present among the objects given. Mass = reported volume x d_shrunk (mode dsh). For the 345 objects that map joins five chicken categories into one family (Chicken_breast, Chicken_thighs and Chicken_wings of the 243 with Chicken_Nugget and Chicken_tender of the 102), where version 2's universe held the first three alone; among the 102 the partition is the one of the id file (a bijection of labels, checked by the module, and the scored rows carry the id file's labels so that their bootstrap draws equal the scorer's).

**Taken from the freeze, never estimated from the objects:** the shipped rule S and each object's d_S (the frozen pipeline, fingerprint-checked), the estimator form Dsh(S) and its shrinkage formula, the population rule `mass_ok` (no `cat_density` flag), the name key (the frozen normaliser) and the resolution steps a and b without an alias map (step c is out), the kcal-per-100-g lookups E0 and E1 (frozen tables), the half-widths of the 80 % ranges (`results/par_kcal/v2/halfwidths.json`, source `row`: fitted on the 243 development objects and not re-fitted on the 102), the declared merge groups, and the bootstrap (B 10000, seed 20261205). `Fit` also computes constants of other estimators (K, class medians); Dsh(S) does not use them.

The path test of this recipe on the 243 development objects is `results/par_kcal/heldout2/loo_dry243/` (module `pipeline/eval/par_kcal_heldout2x.py`, mode `loo-dry`; its `gates.json` holds the two reproductions, with their tolerances and largest differences, against the frozen `resid_true_volume.csv` and `table.json`); it is not a result.

## 9. The second held-out scoring: 102 pool objects, one run (A5, A5.1, A5.2)

Written by worker K9c (track PAR/kcal) on 2026-12-06 at 21:50 CST (clock read directly before writing), after the run and from its output files. The one scoring declared in the notes A5, A5.1 and A5.2 (they stand in the section "Amendments" above, with the worker's statement on the recipe) has been run once on the real paths. Its outputs are committed at `58eb7b2bb14e3cf9405bbed25c307692196545f0`: `results/par_kcal/heldout2/` (the first part: the scorer of A5) and `results/par_kcal/heldout2/loo/` (the second part: the leave-one-object-out endpoint Q2x of A5.2). This section records the run. It is appended after the amendments and changes nothing above it.

Every number in the tables of subsections 9.2 to 9.4 stands in a file of the first or the second part and is printed as that file's table prints it. The two files `tables.md` are copied line by line, every table of each of them once (their headings are lowered to level five); the three small tables that are not copies (the census in subsection 9.2, the words in subsection 9.3.2, the expectations in subsection 9.4) are composed from the files named under them. Nothing is interpreted in subsections 9.1 to 9.4 and in subsection 9.6; subsection 9.5 is the planner's reading, inserted byte for byte from its file. The check of this section is `results/par_kcal/scripts/k9_doccheck.py`; its output is `results/par_kcal/heldout2/doccheck.txt`.

### 9.1 What was run

**Command**, on the run commit `3c07dea697232c24d35dae53f01cf9cd2b247094` (it holds the scorer of A5, the module of the leave-one-out endpoint `pipeline/eval/par_kcal_heldout2x.py`, both runners, `k9x_indep.py` and the worker's statement on the recipe):

```
scripts/par_kcal_heldout2x.sh score 3c07dea697232c24d35dae53f01cf9cd2b247094
```

The runner runs the declared scoring of A5 first and the leave-one-out endpoint second, in one run, under the same `GO.txt` and the same commit check (A5.2 point 5). Worker K9b started it once from the shell with its output in a log; it ran at 21:17 CST (file times 21:17:02 of the log and 21:17:42 of the exit file), took about 40 seconds and ended with exit status 0 (`/home/nate/data/foodseg_par/kcal/STATUS_K9b.md`). Python 3.10.12, numpy 1.26.4 (`run.json`).

- **The go-ahead** is `results/par_kcal/heldout2/GO.txt` (sha256 `6d6f6e9e8087e0387d284ab74d2ed785a0dc1c4a45b13ee6091518aa8a8e4bf3`, also `go_txt_sha256` of both `run.json`): the owner, asked by the planner whether to run the one-time test, wrote in this track's session on 2026-12-06 at 19:51:38 CST "do wha tever you think will improve the pipeline" (spelling as in the file), and the planner, reading this as a delegation of the decision, wrote the file at 21:14 CST with the decision RUN, once. The conditions that the file lists as met before it was written include MAIN's agreement to A5.2, both path tests below, and 41 passing tests at the run commit.
- **Checked by the runner before scoring** (`run.json` of both parts): the 17 files of `results/par_kcal/frozen/FREEZE.json` (sha256 `0365a074d53866477c0da41a70de0d8fb127a7bb9452fd7040ad9cc91e8afcf4`) and the 13 files of `results/par_kcal/v2/FREEZE_V2.json` (steps a and b in force; sha256 `5693d4272dee67fa3f21128173d27bb1091d20822b3ae42a3139388cfdc590df`); the pipeline fingerprint and the four data hashes of stage K0a (`pipeline_check.all_match` true); the id file `results/par_kcal/heldout2/ids_102.json` (sha256 `3fabaf7d02d92a3bde2a318a4531a4c1679b1fdd8c7decb761f7a4c9886c9361`, 102 ids); that the checkout is the run commit (`commit.git_checkout` true). The first part read 102 pool records (`reader.ids_requested_count`) and the second part 345, the 243 objects of version 2's universe and the 102.
- **Gates inside the leave-one-out part** (`loo/run.json`, `gates_internal`), all pass: the ledger of the pool reader (345 ids allowed, 345 requested, 0 requested that are not allowed, 0 allowed but not requested); the leak probe (6 probes on the 96 eligible objects, weight and density multiplied by 1.37 in memory: the object's own prediction unchanged, a category mate's moved); the columns of the 102 objects equal those of the first part (6630 values compared, no mismatch, the family label skipped).
- **Gates that passed before the run**, the two path tests on the 243 objects this track may read (path tests, not results; `GO.txt` names both):
  - the scorer of A5 (A5.1 item 4; `results/par_kcal/heldout2/dryrun243/gates.json`): the shipped rule, version 1 and version 2 of every object equal the batch commands of the two versions on the same names and volumes, 1701 numeric values each, largest scaled differences 8.1168756055e-12 (version 2) and 7.82204126621e-12 (version 1) against the tolerance 1e-09; `k9_indep.py` 11957 checks, 0 mismatches (14 in a copy with two values changed); a second run gives 9 equal files;
  - the leave-one-out endpoint (A5.2 point 5; `results/par_kcal/heldout2/loo_dry243/gates.json`): the leave-one-out columns of the frozen `results/par_kcal/v2/resid_true_volume.csv` reproduced, 4360 numeric values, largest scaled difference 4.87060394958e-12 (object-side columns 4.90003720486e-12) against the tolerance 1e-09; `build_table_v2` on the 243 objects with nothing excluded equals the frozen `results/par_kcal/v2/table.json`, 277 numeric values in 55 rows, largest scaled difference 0.0 against the tolerance 1e-12; `k9x_indep.py` 19358 checks, 0 mismatches (15 in a copy with two values changed); a second run gives 11 equal files.
- **Independent recomputations of the run** (`STATUS_K9b.md`, lines copied from the log of the run): `k9_indep.py` on the first part, 6070 checks, 0 mismatches; `k9x_indep.py` on the second part, 8736 checks, 0 mismatches; coverage flags decided by rounding (the sheet value on the boundary of its range within 1e-9): 0.
- **Second run.** The same command into a scratch directory outside the repository (`/home/nate/data/foodseg_par/kcal/k9b/real2`): the two recomputations give the same counts (6070 and 8736 checks, 0 mismatches), and `SHA256SUMS.txt` of the first part and of `loo/` are byte-identical to the committed ones (`diff` printed nothing, exit status 0). sha256 of the committed `results/par_kcal/heldout2/SHA256SUMS.txt`: `f785b07e678ca2a94448168c20343b77621c6f172f59195162fe5eb7b73ea377`; of `results/par_kcal/heldout2/loo/SHA256SUMS.txt`: `17179c717ab4256dd0a81e1cc851a41c8907cf24f6e0b2c093f84eef236ef96a`. They list 9 and 11 files, and the document check finds every listed file on disk with that sha256.
- **After the run**, both freeze files verify (the commands `par_kcal_v2 verify` and `par_kcal_heldout verify`, run by K9b after its commit; `STATUS_K9b.md`): `FREEZE_V2.json OK: 13 files match; steps in force a, b` and `FREEZE.json valid: 17 files match`.
- **Commits.** The list of the 102 ids `f788332916dab7bf350b41cf78eff6a9ef9be011`; the census by name `56bc8f03649074a418f25bd07e3887a25a3ace04`; the notes A5 `a1e856cdb348c9e9bb9d2047a858e8a0dd82c559`, A5.1 `3b3d16b1ee3f53976111796577c5d2a8eafdf654` and A5.2 `811b246900e90d4dd49c5db9aa633588919329ac`; the run commit `3c07dea697232c24d35dae53f01cf9cd2b247094`; the outputs `58eb7b2bb14e3cf9405bbed25c307692196545f0`.

### 9.2 Objects and populations

The id list holds 102 objects (`ids_102.json`, sha256 `3fabaf7d02d92a3bde2a318a4531a4c1679b1fdd8c7decb761f7a4c9886c9361`; A5 item 1: the held-out pool meshes of `SPLIT_v2.json` that are not in `heldout_ids.json`). The opening paragraph of each of the two files `tables.md` states what was scored:

> Mode: real.  Objects in the list: 102; scored: 102; left out (no weight or no volume): 0; categories 30, families 24.  Intervals: 95 % percentile bootstrap over whole families, 10000 resamples, seed 20261205; a cell with fewer than 5 families is printed and marked as not assessed (no word).

> Mode: loo-score.  Objects in the list: 102; scored: 102; left out (no weight or no volume): 0; with a leave-one-out row: 100; without (priced by S, listed in no_loo_row.csv): 2.  Training objects: 345 (323 mass-ok).  Q2x primary objects (mass-ok with a leave-one-out row): 96 in 28 categories and 23 families.  Intervals: 95 % percentile bootstrap over whole families, 10000 resamples, seed 20261205; a cell with fewer than 5 families is printed and marked as not assessed (no word).

The row status is a function of the name (A5 item 3): R12 a row in version 1 and in version 2, R2 a row in version 2 only, R0 a row in neither. Copied from `tables.md` of the first part:

##### Row status and populations

| status | n objects |
|---|---|
| R12 | 0 |
| R2 | 22 |
| R0 | 80 |
| R1 | 0 |

| population | n objects | n families | R12 | R2 | R0 | R1 |
|---|---|---|---|---|---|---|
| mass-ok objects (no cat_density flag) | 97 | 23 | 0 | 21 | 76 | 0 |
| all weighed objects | 102 | 24 | 0 | 22 | 80 | 0 |
| objects without mass_suspect | 89 | 20 | 0 | 15 | 74 | 0 |
| objects with the cat_density flag | 5 | 4 | 0 | 1 | 4 | 0 |
| objects with mass_suspect | 13 | 10 | 0 | 7 | 6 | 0 |

Census by name, next to the counts of the run. The census (`results/par_kcal/heldout2/census_names.json`, `summary`; commit `56bc8f03649074a418f25bd07e3887a25a3ace04`) was made before the run from the ids, categories and families of the list and from the two frozen tables alone; the counts of the run are `counts.status` of `run.json`. This table is composed from the two files:

| status | objects (census) | categories (census) | families (census) | objects (run) |
|---|---|---|---|---|
| R12 | 0 | 0 | 0 | 0 |
| R2 | 22 | 10 | 8 | 22 |
| R0 | 80 | 20 | 17 | 80 |
| R1 | 0 | 0 | 0 | 0 |
| all | 102 | 30 | 24 | 102 |

One family has objects in two statuses (`families_with_more_than_one_status` 1 in the census), so the families of R2 and R0 add to more than the 24 families of the list. The census gives, as upper bounds from names alone, 22 objects in 8 families for Q1, 0 objects for Q2 and 80 objects in 17 families for the NEW FOOD cell; the cells of the run hold the mass-ok objects of their stratum: 21 objects in 8 families for Q1 and 76 objects in 16 families for NEW FOOD (tables below).

No object was left out (`left_out.csv` of both parts holds its header line only). Two objects have no leave-one-out row; the second part lists them (reason as in the file), prices them by the shipped rule S and puts them in no Q2x cell. Copied from `loo/tables.md`; French_Fry is the only category of the per-category tables with no mass-ok object:

##### Objects without a leave-one-out row (priced by S; not in any Q2x cell)

| id | category | status | mass-ok | reason | mass g | mass S | APE S % |
|---|---|---|---|---|---|---|---|
| metafood3d_French_Fry_new_waffle_fry_1 | French_Fry | R0 | 0 | single-object category | 10.0 | 5.8 | 42.5 |
| metafood3d_Nutrition bars_new_nutrition_bar_1 | Nutrition bars | R0 | 1 | single-object category | 69.0 | 66.3 | 3.9 |

### 9.3 The declared endpoints and their tables

The word of a paired comparison is the rule of 0.6 as every earlier stage applied it (A5.1 item 1; column `word` of `paired.csv`). The literal wording of A5 (the interval of the median of the per-object differences alone) is the column `word_md`, printed as `literal A5 word` beside it; it decides nothing. The words of the declared comparisons are in the table of words in subsection 9.3.2.

#### 9.3.1 First part: the scorer of A5 (`results/par_kcal/heldout2/tables.md`)

Copied from `tables.md`:

##### Primary endpoints

| endpoint | what | value |
|---|---|---|
| Q1 | F2, median APE of the mass, mass-ok objects of R12 and R2 | 8.2 [2.4, 25.8] (n 21, 8 fam) |
| Q1 | S on the same objects | 12.3 [2.2, 24.6] (n 21, 8 fam) |
| Q1 | F2 minus S, same objects | median of per-object APE differences -2.11 [-9.21, 1.02]; difference of medians -4.11 [-13.89, 7.64] (n 21, 8 fam); word: NO RESOLVABLE DIFFERENCE |
| Q2 | F1, median APE of the mass, mass-ok objects of R12 | - |
| Q2 | S on the same objects | - |
| Q2 | F1 minus S, same objects | - |
| Q3 | F2, share of the mass-ok objects whose sheet weight lies inside the 80 % mass range | 69.1 % [54.6, 80.6] (67 of 97, 23 fam, h ) |
| Q3 | F1, the same | 67.0 % [51.8, 80.7] (65 of 97, 23 fam, h 0.260) |
| NEW FOOD | S on the R0 objects, mass-ok (primary) | 18.8 [11.4, 26.8] (n 76, 16 fam) |
| NEW FOOD | S on the R0 objects, all weighed | 19.4 [11.9, 28.0] (n 80, 17 fam) |

- **Q1** (A5 item 4; version 2 as frozen against the shipped rule S on the mass-ok objects that have a row; the cell holds R2 objects only, R12 being empty): F2 8.2 [2.4, 25.8] and S 12.3 [2.2, 24.6] on 21 objects in 8 families; the paired difference F2 minus S has the median of per-object APE differences -2.11 [-9.21, 1.02] and the difference of medians -4.11 [-13.89, 7.64]. Its words are in the table of words in subsection 9.3.2.
- **Q2** (A5 item 4; version 1 against S on the mass-ok objects of R12) is empty: R12 holds 0 objects (census above), so A5.2 (i) withdrew the endpoint, and its three lines of the table print `-`.
- **The shipped rule on the objects without a row** (NEW FOOD, R0; A5 item 5): S 18.8 [11.4, 26.8] on 76 mass-ok objects in 16 families, and 19.4 [11.9, 28.0] on all 80 weighed objects in 17 families. On the objects without `mass_suspect`, the population of the line of section 5 (line `mass_v1def`, A5.1 item 6), S on R0 is 18.8 [11.4, 26.8] on 74 objects in 16 families.
- **Q3** (A5 item 4; coverage of the 80 % mass range on the mass-ok objects, 97 in 23 families): F2 69.1 % [54.6, 80.6] (67 of 97) and F1 67.0 % [51.8, 80.7] (65 of 97, h 0.260). The source of the half-width of F2 on the whole cell is `row+shipped rule` and the file leaves h empty there; the coverage table below gives the shares by density source (`row` for the R2 objects, `shipped rule` for the R0 objects).

The other tables of the first part follow in the order of `tables.md`. The line `mass_primary` is the primary line (mass-ok objects), `mass_all` the second line (all weighed objects), `mass_v1def` the objects without `mass_suspect` (the population of the line of section 5), `mass_flagged` the objects with the cat_density flag; `kcal_primary`, `kcal_all` and `kcal_flagged` are the kcal lines (objects without `mass_suspect`, all weighed objects, objects with `mass_suspect`), each for E0 and E1. In the line tables, "seen" is R12 and R2 together, R2 and R0 are the strata of the row status, F1 and F2 are versions 1 and 2 as frozen and S is the shipped rule.

##### Line `mass_primary`: mass, mass-ok objects (primary line)

Measure mass:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 97 | 23 | 17.6 [10.9, 24.4] | 23.7 [16.8, 32.5] | 64.1 [32.4, 78.3] | -2.6 [-15.9, 4.9] |
| all, F1 | 97 | 23 | 17.6 [10.9, 24.4] | 23.7 [16.8, 32.5] | 64.1 [32.4, 78.3] | -2.6 [-15.9, 4.9] |
| all, F2 | 97 | 23 | 17.5 [10.6, 25.0] | 22.9 [16.0, 32.0] | 62.0 [31.4, 78.3] | -1.8 [-10.0, 5.4] |
| seen, S | 21 | 8 | 12.3 [2.2, 24.6] | 18.2 [6.7, 27.6] | 42.2 [17.8, 63.8] | 1.4 [-20.0, 9.8] |
| seen, F1 | 21 | 8 | 12.3 [2.2, 24.6] | 18.2 [6.7, 27.6] | 42.2 [17.8, 63.8] | 1.4 [-20.0, 9.8] |
| seen, F2 | 21 | 8 | 8.2 [2.4, 25.8] | 14.9 [5.6, 23.9] | 30.8 [15.6, 60.4] | 2.7 [-1.7, 18.8] |
| R2, S | 21 | 8 | 12.3 [2.2, 24.6] | 18.2 [6.7, 27.6] | 42.2 [17.8, 63.8] | 1.4 [-20.0, 9.8] |
| R2, F2 | 21 | 8 | 8.2 [2.4, 25.8] | 14.9 [5.6, 23.9] | 30.8 [15.6, 60.4] | 2.7 [-1.7, 18.8] |
| R0, S | 76 | 16 | 18.8 [11.4, 26.8] | 25.2 [16.6, 36.4] | 65.2 [29.4, 85.8] | -5.9 [-17.6, 8.0] |


##### Line `mass_all`: mass, all weighed objects (second line)

Measure mass:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 102 | 24 | 17.8 [11.4, 25.0] | 24.4 [17.8, 33.1] | 64.8 [33.9, 78.3] | -1.9 [-15.9, 5.1] |
| all, F1 | 102 | 24 | 17.8 [11.4, 25.0] | 24.4 [17.8, 33.1] | 64.8 [33.9, 78.3] | -1.9 [-15.9, 5.1] |
| all, F2 | 102 | 24 | 17.7 [10.9, 25.8] | 23.6 [17.0, 32.7] | 63.3 [33.4, 78.3] | -1.6 [-9.9, 5.9] |
| seen, S | 22 | 8 | 12.8 [2.2, 25.0] | 18.6 [6.7, 27.6] | 40.7 [18.0, 56.5] | 2.2 [-20.0, 9.8] |
| seen, F1 | 22 | 8 | 12.8 [2.2, 25.0] | 18.6 [6.7, 27.6] | 40.7 [18.0, 56.5] | 2.2 [-20.0, 9.8] |
| seen, F2 | 22 | 8 | 9.1 [2.4, 24.8] | 15.2 [5.6, 23.8] | 30.5 [16.2, 60.4] | 2.8 [-1.7, 18.8] |
| R2, S | 22 | 8 | 12.8 [2.2, 25.0] | 18.6 [6.7, 27.6] | 40.7 [18.0, 56.5] | 2.2 [-20.0, 9.8] |
| R2, F2 | 22 | 8 | 9.1 [2.4, 24.8] | 15.2 [5.6, 23.8] | 30.5 [16.2, 60.4] | 2.8 [-1.7, 18.8] |
| R0, S | 80 | 17 | 19.4 [11.9, 28.0] | 26.0 [17.9, 36.7] | 65.5 [33.4, 82.8] | -5.3 [-17.6, 9.1] |


##### Line `mass_v1def`: mass, objects without mass_suspect (the definition of section 5, for comparison)

Measure mass:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 89 | 20 | 17.5 [10.9, 25.0] | 23.8 [16.3, 33.7] | 65.0 [29.2, 82.8] | -2.7 [-16.2, 5.2] |
| all, F1 | 89 | 20 | 17.5 [10.9, 25.0] | 23.8 [16.3, 33.7] | 65.0 [29.2, 82.8] | -2.7 [-16.2, 5.2] |
| all, F2 | 89 | 20 | 16.3 [10.0, 23.8] | 22.6 [15.0, 32.6] | 63.9 [26.2, 79.2] | -2.6 [-13.5, 4.8] |
| seen, S | 15 | 5 | 9.8 [1.7, 20.0] | 17.0 [5.3, 27.2] | 35.5 [6.8, 86.6] | 3.1 [-18.1, 9.8] |
| seen, F1 | 15 | 5 | 9.8 [1.7, 20.0] | 17.0 [5.3, 27.2] | 35.5 [6.8, 86.6] | 3.1 [-18.1, 9.8] |
| seen, F2 | 15 | 5 | 5.8 [1.8, 14.8] | 10.0 [1.8, 17.4] | 22.5 [2.7, 46.2] | 1.8 [-5.8, 8.2] |
| R2, S | 15 | 5 | 9.8 [1.7, 20.0] | 17.0 [5.3, 27.2] | 35.5 [6.8, 86.6] | 3.1 [-18.1, 9.8] |
| R2, F2 | 15 | 5 | 5.8 [1.8, 14.8] | 10.0 [1.8, 17.4] | 22.5 [2.7, 46.2] | 1.8 [-5.8, 8.2] |
| R0, S | 74 | 16 | 18.8 [11.4, 26.8] | 25.2 [16.4, 36.8] | 65.3 [26.4, 85.8] | -5.9 [-18.1, 7.5] |


##### Line `mass_flagged`: mass, objects with the cat_density flag

Measure mass:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 5 | 4 (not assessed (fewer than 5 families)) | 42.5 [26.7, 66.0] | 38.3 [27.6, 56.2] | 61.4 [42.5, 66.0] | 26.7 [-42.5, 66.0] |
| all, F1 | 5 | 4 (not assessed (fewer than 5 families)) | 42.5 [26.7, 66.0] | 38.3 [27.6, 56.2] | 61.4 [42.5, 66.0] | 26.7 [-42.5, 66.0] |
| all, F2 | 5 | 4 (not assessed (fewer than 5 families)) | 42.5 [22.0, 66.0] | 37.3 [26.0, 55.0] | 61.4 [41.5, 66.0] | 22.0 [-42.5, 66.0] |
| seen, S | 1 | 1 (not assessed (fewer than 5 families)) | 26.7 [26.7, 26.7] | 26.7 [26.7, 26.7] | 26.7 [26.7, 26.7] | 26.7 [26.7, 26.7] |
| seen, F1 | 1 | 1 (not assessed (fewer than 5 families)) | 26.7 [26.7, 26.7] | 26.7 [26.7, 26.7] | 26.7 [26.7, 26.7] | 26.7 [26.7, 26.7] |
| seen, F2 | 1 | 1 (not assessed (fewer than 5 families)) | 22.0 [22.0, 22.0] | 22.0 [22.0, 22.0] | 22.0 [22.0, 22.0] | 22.0 [22.0, 22.0] |
| R2, S | 1 | 1 (not assessed (fewer than 5 families)) | 26.7 [26.7, 26.7] | 26.7 [26.7, 26.7] | 26.7 [26.7, 26.7] | 26.7 [26.7, 26.7] |
| R2, F2 | 1 | 1 (not assessed (fewer than 5 families)) | 22.0 [22.0, 22.0] | 22.0 [22.0, 22.0] | 22.0 [22.0, 22.0] | 22.0 [22.0, 22.0] |
| R0, S | 4 | 3 (not assessed (fewer than 5 families)) | 48.4 [28.1, 66.0] | 41.1 [28.1, 66.0] | 62.5 [42.5, 66.0] | 26.4 [-42.5, 66.0] |


##### Line `kcal_primary`: kcal, objects without mass_suspect (primary line)

Measure kcal_e0:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 88 | 20 | 20.0 [16.1, 34.5] | 28.4 [20.8, 39.0] | 65.1 [42.7, 80.9] | -11.1 [-23.1, 1.6] |
| all, F1 | 88 | 20 | 20.0 [16.1, 34.5] | 28.4 [20.8, 39.0] | 65.1 [42.7, 80.9] | -11.1 [-23.1, 1.6] |
| all, F2 | 88 | 20 | 19.9 [15.9, 34.5] | 27.5 [19.4, 38.6] | 65.1 [42.7, 80.9] | -7.0 [-22.5, 2.2] |
| seen, S | 15 | 5 | 6.8 [1.7, 18.1] | 16.6 [4.9, 26.4] | 23.2 [6.8, 111.5] | 0.8 [-18.1, 5.5] |
| seen, F1 | 15 | 5 | 6.8 [1.7, 18.1] | 16.6 [4.9, 26.4] | 23.2 [6.8, 111.5] | 0.8 [-18.1, 5.5] |
| seen, F2 | 15 | 5 | 5.2 [2.4, 10.0] | 10.9 [2.8, 17.9] | 22.2 [3.0, 64.5] | 2.7 [-5.8, 8.2] |
| R2, S | 15 | 5 | 6.8 [1.7, 18.1] | 16.6 [4.9, 26.4] | 23.2 [6.8, 111.5] | 0.8 [-18.1, 5.5] |
| R2, F2 | 15 | 5 | 5.2 [2.4, 10.0] | 10.9 [2.8, 17.9] | 22.2 [3.0, 64.5] | 2.7 [-5.8, 8.2] |
| R0, S | 73 | 16 | 23.5 [17.9, 42.2] | 30.9 [21.7, 43.0] | 65.4 [42.8, 80.9] | -15.9 [-29.1, 3.5] |

Measure kcal_e1:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 88 | 20 | 20.0 [16.1, 34.5] | 28.6 [21.0, 39.0] | 65.1 [42.7, 80.9] | -11.1 [-23.1, 1.6] |
| all, F1 | 88 | 20 | 20.0 [16.1, 34.5] | 28.6 [21.0, 39.0] | 65.1 [42.7, 80.9] | -11.1 [-23.1, 1.6] |
| all, F2 | 88 | 20 | 19.9 [15.9, 34.5] | 27.6 [19.6, 38.6] | 65.1 [42.7, 80.9] | -7.0 [-22.5, 2.2] |
| seen, S | 15 | 5 | 6.8 [1.7, 18.1] | 17.5 [4.9, 28.1] | 23.2 [6.8, 123.5] | 0.8 [-18.1, 5.5] |
| seen, F1 | 15 | 5 | 6.8 [1.7, 18.1] | 17.5 [4.9, 28.1] | 23.2 [6.8, 123.5] | 0.8 [-18.1, 5.5] |
| seen, F2 | 15 | 5 | 5.2 [2.4, 10.0] | 11.6 [2.8, 19.2] | 22.2 [3.0, 73.8] | 2.7 [-5.8, 8.2] |
| R2, S | 15 | 5 | 6.8 [1.7, 18.1] | 17.5 [4.9, 28.1] | 23.2 [6.8, 123.5] | 0.8 [-18.1, 5.5] |
| R2, F2 | 15 | 5 | 5.2 [2.4, 10.0] | 11.6 [2.8, 19.2] | 22.2 [3.0, 73.8] | 2.7 [-5.8, 8.2] |
| R0, S | 73 | 16 | 23.5 [17.9, 42.2] | 30.9 [21.7, 43.0] | 65.4 [42.8, 80.9] | -15.9 [-29.1, 3.5] |


##### Line `kcal_all`: kcal, all weighed objects (second line)

Measure kcal_e0:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 100 | 24 | 19.9 [15.9, 34.4] | 28.0 [21.0, 37.1] | 63.7 [47.4, 80.9] | -9.7 [-21.2, 0.9] |
| all, F1 | 100 | 24 | 19.9 [15.9, 34.4] | 28.0 [21.0, 37.1] | 63.7 [47.4, 80.9] | -9.7 [-21.2, 0.9] |
| all, F2 | 100 | 24 | 21.2 [15.9, 34.5] | 27.4 [20.2, 37.2] | 63.7 [43.9, 80.8] | -5.5 [-18.3, 2.0] |
| seen, S | 22 | 8 | 6.5 [2.8, 20.0] | 16.4 [5.1, 24.6] | 27.2 [11.3, 57.8] | -1.4 [-20.0, 5.3] |
| seen, F1 | 22 | 8 | 6.5 [2.8, 20.0] | 16.4 [5.1, 24.6] | 27.2 [11.3, 57.8] | -1.4 [-20.0, 5.3] |
| seen, F2 | 22 | 8 | 5.8 [2.4, 25.5] | 13.9 [5.1, 22.1] | 34.9 [8.8, 43.9] | 2.2 [-4.2, 14.8] |
| R2, S | 22 | 8 | 6.5 [2.8, 20.0] | 16.4 [5.1, 24.6] | 27.2 [11.3, 57.8] | -1.4 [-20.0, 5.3] |
| R2, F2 | 22 | 8 | 5.8 [2.4, 25.5] | 13.9 [5.1, 22.1] | 34.9 [8.8, 43.9] | 2.2 [-4.2, 14.8] |
| R0, S | 78 | 17 | 24.2 [17.9, 42.2] | 31.3 [22.8, 42.4] | 65.1 [47.4, 80.9] | -14.5 [-25.0, 2.2] |

Measure kcal_e1:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 100 | 24 | 19.9 [15.9, 34.4] | 28.1 [21.2, 37.2] | 63.7 [47.4, 80.9] | -9.7 [-21.2, 0.9] |
| all, F1 | 100 | 24 | 19.9 [15.9, 34.4] | 28.1 [21.2, 37.2] | 63.7 [47.4, 80.9] | -9.7 [-21.2, 0.9] |
| all, F2 | 100 | 24 | 21.2 [15.9, 34.5] | 27.5 [20.4, 37.2] | 63.7 [43.9, 80.8] | -5.5 [-18.3, 2.0] |
| seen, S | 22 | 8 | 6.5 [2.8, 20.0] | 17.0 [5.1, 25.4] | 27.2 [11.3, 57.8] | -1.4 [-20.0, 5.3] |
| seen, F1 | 22 | 8 | 6.5 [2.8, 20.0] | 17.0 [5.1, 25.4] | 27.2 [11.3, 57.8] | -1.4 [-20.0, 5.3] |
| seen, F2 | 22 | 8 | 5.8 [2.4, 25.5] | 14.3 [5.1, 22.5] | 34.9 [8.8, 43.9] | 2.2 [-4.2, 14.8] |
| R2, S | 22 | 8 | 6.5 [2.8, 20.0] | 17.0 [5.1, 25.4] | 27.2 [11.3, 57.8] | -1.4 [-20.0, 5.3] |
| R2, F2 | 22 | 8 | 5.8 [2.4, 25.5] | 14.3 [5.1, 22.5] | 34.9 [8.8, 43.9] | 2.2 [-4.2, 14.8] |
| R0, S | 78 | 17 | 24.2 [17.9, 42.2] | 31.3 [22.8, 42.4] | 65.1 [47.4, 80.9] | -14.5 [-25.0, 2.2] |


##### Line `kcal_flagged`: kcal, objects with mass_suspect

Measure kcal_e0:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 12 | 10 | 13.0 [5.0, 51.3] | 24.7 [11.8, 38.2] | 57.3 [14.6, 57.8] | -3.8 [-27.3, 11.5] |
| all, F1 | 12 | 10 | 13.0 [5.0, 51.3] | 24.7 [11.8, 38.2] | 57.3 [14.6, 57.8] | -3.8 [-27.3, 11.5] |
| all, F2 | 12 | 10 | 26.0 [6.2, 47.4] | 27.2 [15.4, 38.9] | 54.4 [28.1, 57.6] | -2.1 [-12.4, 39.8] |
| seen, S | 7 | 5 | 5.1 [2.4, 27.3] | 15.9 [2.9, 32.6] | 39.5 [4.1, 57.8] | -2.6 [-27.3, 5.1] |
| seen, F1 | 7 | 5 | 5.1 [2.4, 27.3] | 15.9 [2.9, 32.6] | 39.5 [4.1, 57.8] | -2.6 [-27.3, 5.1] |
| seen, F2 | 7 | 5 | 23.8 [2.1, 35.7] | 20.3 [2.9, 32.3] | 39.0 [5.4, 43.9] | -0.1 [-6.2, 35.7] |
| R2, S | 7 | 5 | 5.1 [2.4, 27.3] | 15.9 [2.9, 32.6] | 39.5 [4.1, 57.8] | -2.6 [-27.3, 5.1] |
| R2, F2 | 7 | 5 | 23.8 [2.1, 35.7] | 20.3 [2.9, 32.3] | 39.0 [5.4, 43.9] | -0.1 [-6.2, 35.7] |
| R0, S | 5 | 5 | 47.4 [10.2, 57.6] | 37.0 [19.4, 54.6] | 56.6 [34.3, 57.6] | -10.2 [-55.2, 57.6] |

Measure kcal_e1:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 12 | 10 | 13.0 [5.0, 51.3] | 24.7 [11.8, 38.2] | 57.3 [14.6, 57.8] | -3.8 [-27.3, 11.5] |
| all, F1 | 12 | 10 | 13.0 [5.0, 51.3] | 24.7 [11.8, 38.2] | 57.3 [14.6, 57.8] | -3.8 [-27.3, 11.5] |
| all, F2 | 12 | 10 | 26.0 [6.2, 47.4] | 27.2 [15.4, 38.9] | 54.4 [28.1, 57.6] | -2.1 [-12.4, 39.8] |
| seen, S | 7 | 5 | 5.1 [2.4, 27.3] | 15.9 [2.9, 32.6] | 39.5 [4.1, 57.8] | -2.6 [-27.3, 5.1] |
| seen, F1 | 7 | 5 | 5.1 [2.4, 27.3] | 15.9 [2.9, 32.6] | 39.5 [4.1, 57.8] | -2.6 [-27.3, 5.1] |
| seen, F2 | 7 | 5 | 23.8 [2.1, 35.7] | 20.3 [2.9, 32.3] | 39.0 [5.4, 43.9] | -0.1 [-6.2, 35.7] |
| R2, S | 7 | 5 | 5.1 [2.4, 27.3] | 15.9 [2.9, 32.6] | 39.5 [4.1, 57.8] | -2.6 [-27.3, 5.1] |
| R2, F2 | 7 | 5 | 23.8 [2.1, 35.7] | 20.3 [2.9, 32.3] | 39.0 [5.4, 43.9] | -0.1 [-6.2, 35.7] |
| R0, S | 5 | 5 | 47.4 [10.2, 57.6] | 37.0 [19.4, 54.6] | 56.6 [34.3, 57.6] | -10.2 [-55.2, 57.6] |

##### Paired differences (A minus B; per-object APE; negative favours A) and the words of the rule of 0.6

| line | measure | stratum | A minus B | n | n fam | median APE A | median APE B | difference of medians [CI] | median of differences [CI] | word | literal A5 word |
|---|---|---|---|---|---|---|---|---|---|---|---|
| mass_primary | mass | all | F2 - S | 97 | 23 | 17.5 | 17.6 | -0.13 [-4.17, 2.41] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_primary | mass | all | F1 - S | 97 | 23 | 17.6 | 17.6 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_primary | mass | all | F2 - F1 | 97 | 23 | 17.5 | 17.6 | -0.13 [-4.17, 2.41] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_primary | mass | seen | F2 - S | 21 | 8 | 8.2 | 12.3 | -4.11 [-13.89, 7.64] | -2.11 [-9.21, 1.02] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_primary | mass | seen | F1 - S | 21 | 8 | 12.3 | 12.3 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_primary | mass | seen | F2 - F1 | 21 | 8 | 8.2 | 12.3 | -4.11 [-13.89, 7.64] | -2.11 [-9.21, 1.02] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_primary | mass | R2 | F2 - S | 21 | 8 | 8.2 | 12.3 | -4.11 [-13.89, 7.64] | -2.11 [-9.21, 1.02] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_all | mass | all | F2 - S | 102 | 24 | 17.7 | 17.8 | -0.10 [-3.85, 2.32] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_all | mass | all | F1 - S | 102 | 24 | 17.8 | 17.8 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_all | mass | all | F2 - F1 | 102 | 24 | 17.7 | 17.8 | -0.10 [-3.85, 2.32] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_all | mass | seen | F2 - S | 22 | 8 | 9.1 | 12.8 | -3.73 [-14.01, 7.28] | -2.91 [-8.42, 0.88] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_all | mass | seen | F1 - S | 22 | 8 | 12.8 | 12.8 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_all | mass | seen | F2 - F1 | 22 | 8 | 9.1 | 12.8 | -3.73 [-14.01, 7.28] | -2.91 [-8.42, 0.88] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_all | mass | R2 | F2 - S | 22 | 8 | 9.1 | 12.8 | -3.73 [-14.01, 7.28] | -2.91 [-8.42, 0.88] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_v1def | mass | all | F2 - S | 89 | 20 | 16.3 | 17.5 | -1.20 [-5.07, 1.21] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_v1def | mass | all | F1 - S | 89 | 20 | 17.5 | 17.5 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_v1def | mass | all | F2 - F1 | 89 | 20 | 16.3 | 17.5 | -1.20 [-5.07, 1.21] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_v1def | mass | seen | F2 - S | 15 | 5 | 5.8 | 9.8 | -4.03 [-14.21, 1.43] | -3.75 [-10.23, -0.76] | NO RESOLVABLE DIFFERENCE | BETTER |
| mass_v1def | mass | seen | F1 - S | 15 | 5 | 9.8 | 9.8 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_v1def | mass | seen | F2 - F1 | 15 | 5 | 5.8 | 9.8 | -4.03 [-14.21, 1.43] | -3.75 [-10.23, -0.76] | NO RESOLVABLE DIFFERENCE | BETTER |
| mass_v1def | mass | R2 | F2 - S | 15 | 5 | 5.8 | 9.8 | -4.03 [-14.21, 1.43] | -3.75 [-10.23, -0.76] | NO RESOLVABLE DIFFERENCE | BETTER |
| mass_flagged | mass | all | F2 - S | 5 | 4 | 42.5 | 42.5 | 0.00 [-4.64, 0.00] | 0.00 [-4.64, 0.00] | not assessed (fewer than 5 families) | not assessed (fewer than 5 families) |
| mass_flagged | mass | all | F1 - S | 5 | 4 | 42.5 | 42.5 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | not assessed (fewer than 5 families) | not assessed (fewer than 5 families) |
| mass_flagged | mass | all | F2 - F1 | 5 | 4 | 42.5 | 42.5 | 0.00 [-4.64, 0.00] | 0.00 [-4.64, 0.00] | not assessed (fewer than 5 families) | not assessed (fewer than 5 families) |
| mass_flagged | mass | seen | F2 - S | 1 | 1 | 22.0 | 26.7 | -4.64 [-4.64, -4.64] | -4.64 [-4.64, -4.64] | not assessed (fewer than 5 families) | not assessed (fewer than 5 families) |
| mass_flagged | mass | seen | F1 - S | 1 | 1 | 26.7 | 26.7 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | not assessed (fewer than 5 families) | not assessed (fewer than 5 families) |
| mass_flagged | mass | seen | F2 - F1 | 1 | 1 | 22.0 | 26.7 | -4.64 [-4.64, -4.64] | -4.64 [-4.64, -4.64] | not assessed (fewer than 5 families) | not assessed (fewer than 5 families) |
| mass_flagged | mass | R2 | F2 - S | 1 | 1 | 22.0 | 26.7 | -4.64 [-4.64, -4.64] | -4.64 [-4.64, -4.64] | not assessed (fewer than 5 families) | not assessed (fewer than 5 families) |
| kcal_primary | kcal_e0 | all | F2 - S | 88 | 20 | 19.9 | 20.0 | -0.08 [-1.55, 0.91] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e0 | all | F1 - S | 88 | 20 | 20.0 | 20.0 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e0 | all | F2 - F1 | 88 | 20 | 19.9 | 20.0 | -0.08 [-1.55, 0.91] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e1 | all | F2 - S | 88 | 20 | 19.9 | 20.0 | -0.08 [-1.55, 0.91] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e1 | all | F1 - S | 88 | 20 | 20.0 | 20.0 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e1 | all | F2 - F1 | 88 | 20 | 19.9 | 20.0 | -0.08 [-1.55, 0.91] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e0 | seen | F2 - S | 15 | 5 | 5.2 | 6.8 | -1.60 [-10.46, 0.74] | -3.71 [-10.00, 0.74] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e0 | seen | F1 - S | 15 | 5 | 6.8 | 6.8 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e0 | seen | F2 - F1 | 15 | 5 | 5.2 | 6.8 | -1.60 [-10.46, 0.74] | -3.71 [-10.00, 0.74] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e1 | seen | F2 - S | 15 | 5 | 5.2 | 6.8 | -1.60 [-10.46, 0.74] | -3.71 [-10.00, 0.74] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e1 | seen | F1 - S | 15 | 5 | 6.8 | 6.8 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e1 | seen | F2 - F1 | 15 | 5 | 5.2 | 6.8 | -1.60 [-10.46, 0.74] | -3.71 [-10.00, 0.74] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e0 | R2 | F2 - S | 15 | 5 | 5.2 | 6.8 | -1.60 [-10.46, 0.74] | -3.71 [-10.00, 0.74] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e1 | R2 | F2 - S | 15 | 5 | 5.2 | 6.8 | -1.60 [-10.46, 0.74] | -3.71 [-10.00, 0.74] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e0 | all | F2 - S | 100 | 24 | 21.2 | 19.9 | 1.33 [-1.48, 5.04] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e0 | all | F1 - S | 100 | 24 | 19.9 | 19.9 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e0 | all | F2 - F1 | 100 | 24 | 21.2 | 19.9 | 1.33 [-1.48, 5.04] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e1 | all | F2 - S | 100 | 24 | 21.2 | 19.9 | 1.33 [-1.48, 5.04] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e1 | all | F1 - S | 100 | 24 | 19.9 | 19.9 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e1 | all | F2 - F1 | 100 | 24 | 21.2 | 19.9 | 1.33 [-1.48, 5.04] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e0 | seen | F2 - S | 22 | 8 | 5.8 | 6.5 | -0.67 [-9.06, 14.80] | -1.90 [-4.02, 0.06] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e0 | seen | F1 - S | 22 | 8 | 6.5 | 6.5 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e0 | seen | F2 - F1 | 22 | 8 | 5.8 | 6.5 | -0.67 [-9.06, 14.80] | -1.90 [-4.02, 0.06] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e1 | seen | F2 - S | 22 | 8 | 5.8 | 6.5 | -0.67 [-9.06, 14.80] | -1.90 [-4.02, 0.06] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e1 | seen | F1 - S | 22 | 8 | 6.5 | 6.5 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e1 | seen | F2 - F1 | 22 | 8 | 5.8 | 6.5 | -0.67 [-9.06, 14.80] | -1.90 [-4.02, 0.06] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e0 | R2 | F2 - S | 22 | 8 | 5.8 | 6.5 | -0.67 [-9.06, 14.80] | -1.90 [-4.02, 0.06] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e1 | R2 | F2 - S | 22 | 8 | 5.8 | 6.5 | -0.67 [-9.06, 14.80] | -1.90 [-4.02, 0.06] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e0 | all | F2 - S | 12 | 10 | 26.0 | 13.0 | 12.90 [-19.31, 30.55] | 0.00 [-2.11, 3.57] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e0 | all | F1 - S | 12 | 10 | 13.0 | 13.0 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e0 | all | F2 - F1 | 12 | 10 | 26.0 | 13.0 | 12.90 [-19.31, 30.55] | 0.00 [-2.11, 3.57] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e1 | all | F2 - S | 12 | 10 | 26.0 | 13.0 | 12.90 [-19.31, 30.55] | 0.00 [-2.11, 3.57] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e1 | all | F1 - S | 12 | 10 | 13.0 | 13.0 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e1 | all | F2 - F1 | 12 | 10 | 26.0 | 13.0 | 12.90 [-19.31, 30.55] | 0.00 [-2.11, 3.57] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e0 | seen | F2 - S | 7 | 5 | 23.8 | 5.1 | 18.63 [-3.57, 30.55] | -0.82 [-3.57, 30.55] | DISAGREE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e0 | seen | F1 - S | 7 | 5 | 5.1 | 5.1 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e0 | seen | F2 - F1 | 7 | 5 | 23.8 | 5.1 | 18.63 [-3.57, 30.55] | -0.82 [-3.57, 30.55] | DISAGREE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e1 | seen | F2 - S | 7 | 5 | 23.8 | 5.1 | 18.63 [-3.57, 30.55] | -0.82 [-3.57, 30.55] | DISAGREE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e1 | seen | F1 - S | 7 | 5 | 5.1 | 5.1 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e1 | seen | F2 - F1 | 7 | 5 | 23.8 | 5.1 | 18.63 [-3.57, 30.55] | -0.82 [-3.57, 30.55] | DISAGREE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e0 | R2 | F2 - S | 7 | 5 | 23.8 | 5.1 | 18.63 [-3.57, 30.55] | -0.82 [-3.57, 30.55] | DISAGREE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e1 | R2 | F2 - S | 7 | 5 | 23.8 | 5.1 | 18.63 [-3.57, 30.55] | -0.82 [-3.57, 30.55] | DISAGREE | NO RESOLVABLE DIFFERENCE |

##### Coverage of the 80 % ranges at true volume (the half-width of the function's own density source)

| line | quantity | stratum | function | source | n | n fam | covered | share [CI] |
|---|---|---|---|---|---|---|---|---|
| mass_primary | mass | all | F1 | shipped rule | 97 | 23 | 65 | 67.0 % [51.8, 80.7] |
| mass_primary | mass | all | F2 | row+shipped rule | 97 | 23 | 67 | 69.1 % [54.6, 80.6] |
| mass_primary | mass | seen | F1 | shipped rule | 21 | 8 | 16 | 76.2 % [50.0, 100.0] |
| mass_primary | mass | seen | F2 | row | 21 | 8 | 13 | 61.9 % [37.5, 88.2] |
| mass_primary | mass | R2 | F1 | shipped rule | 21 | 8 | 16 | 76.2 % [50.0, 100.0] |
| mass_primary | mass | R2 | F2 | row | 21 | 8 | 13 | 61.9 % [37.5, 88.2] |
| mass_primary | mass | R0 | F1 | shipped rule | 76 | 16 | 49 | 64.5 % [46.5, 80.6] |
| mass_primary | mass | R0 | F2 | shipped rule | 76 | 16 | 54 | 71.1 % [52.9, 85.2] |
| mass_all | mass | all | F1 | shipped rule | 102 | 24 | 67 | 65.7 % [50.6, 78.2] |
| mass_all | mass | all | F2 | row+shipped rule | 102 | 24 | 68 | 66.7 % [52.6, 77.8] |
| mass_all | mass | seen | F1 | shipped rule | 22 | 8 | 17 | 77.3 % [50.0, 100.0] |
| mass_all | mass | seen | F2 | row | 22 | 8 | 13 | 59.1 % [35.7, 88.0] |
| mass_all | mass | R2 | F1 | shipped rule | 22 | 8 | 17 | 77.3 % [50.0, 100.0] |
| mass_all | mass | R2 | F2 | row | 22 | 8 | 13 | 59.1 % [35.7, 88.0] |
| mass_all | mass | R0 | F1 | shipped rule | 80 | 17 | 50 | 62.5 % [45.1, 76.7] |
| mass_all | mass | R0 | F2 | shipped rule | 80 | 17 | 55 | 68.8 % [51.3, 82.1] |
| mass_v1def | mass | all | F1 | shipped rule | 89 | 20 | 60 | 67.4 % [51.2, 81.7] |
| mass_v1def | mass | all | F2 | row+shipped rule | 89 | 20 | 65 | 73.0 % [58.3, 85.5] |
| mass_v1def | mass | seen | F1 | shipped rule | 15 | 5 | 12 | 80.0 % [57.1, 100.0] |
| mass_v1def | mass | seen | F2 | row | 15 | 5 | 12 | 80.0 % [59.1, 100.0] |
| mass_v1def | mass | R2 | F1 | shipped rule | 15 | 5 | 12 | 80.0 % [57.1, 100.0] |
| mass_v1def | mass | R2 | F2 | row | 15 | 5 | 12 | 80.0 % [59.1, 100.0] |
| mass_v1def | mass | R0 | F1 | shipped rule | 74 | 16 | 48 | 64.9 % [46.4, 81.5] |
| mass_v1def | mass | R0 | F2 | shipped rule | 74 | 16 | 53 | 71.6 % [53.0, 86.1] |
| mass_flagged | mass | all | F1 | shipped rule | 5 | 4 (not assessed (fewer than 5 families)) | 2 | 40.0 % [0.0, 75.0] |
| mass_flagged | mass | all | F2 | row+shipped rule | 5 | 4 (not assessed (fewer than 5 families)) | 1 | 20.0 % [0.0, 42.9] |
| mass_flagged | mass | seen | F1 | shipped rule | 1 | 1 (not assessed (fewer than 5 families)) | 1 | 100.0 % [100.0, 100.0] |
| mass_flagged | mass | seen | F2 | row | 1 | 1 (not assessed (fewer than 5 families)) | 0 | 0.0 % [0.0, 0.0] |
| mass_flagged | mass | R2 | F1 | shipped rule | 1 | 1 (not assessed (fewer than 5 families)) | 1 | 100.0 % [100.0, 100.0] |
| mass_flagged | mass | R2 | F2 | row | 1 | 1 (not assessed (fewer than 5 families)) | 0 | 0.0 % [0.0, 0.0] |
| mass_flagged | mass | R0 | F1 | shipped rule | 4 | 3 (not assessed (fewer than 5 families)) | 1 | 25.0 % [0.0, 50.0] |
| mass_flagged | mass | R0 | F2 | shipped rule | 4 | 3 (not assessed (fewer than 5 families)) | 1 | 25.0 % [0.0, 50.0] |
| kcal_primary | kcal_e0 | all | F1 | shipped rule | 88 | 20 | 64 | 72.7 % [52.3, 87.3] |
| kcal_primary | kcal_e0 | all | F2 | row+shipped rule | 88 | 20 | 63 | 71.6 % [51.4, 86.0] |
| kcal_primary | kcal_e1 | all | F1 | shipped rule | 88 | 20 | 64 | 72.7 % [52.3, 87.3] |
| kcal_primary | kcal_e1 | all | F2 | row+shipped rule | 88 | 20 | 63 | 71.6 % [51.4, 86.0] |
| kcal_primary | kcal_e0 | seen | F1 | shipped rule | 15 | 5 | 14 | 93.3 % [86.4, 100.0] |
| kcal_primary | kcal_e0 | seen | F2 | row | 15 | 5 | 14 | 93.3 % [86.4, 100.0] |
| kcal_primary | kcal_e1 | seen | F1 | shipped rule | 15 | 5 | 14 | 93.3 % [86.4, 100.0] |
| kcal_primary | kcal_e1 | seen | F2 | row | 15 | 5 | 14 | 93.3 % [86.4, 100.0] |
| kcal_primary | kcal_e0 | R2 | F1 | shipped rule | 15 | 5 | 14 | 93.3 % [86.4, 100.0] |
| kcal_primary | kcal_e0 | R2 | F2 | row | 15 | 5 | 14 | 93.3 % [86.4, 100.0] |
| kcal_primary | kcal_e1 | R2 | F1 | shipped rule | 15 | 5 | 14 | 93.3 % [86.4, 100.0] |
| kcal_primary | kcal_e1 | R2 | F2 | row | 15 | 5 | 14 | 93.3 % [86.4, 100.0] |
| kcal_primary | kcal_e0 | R0 | F1 | shipped rule | 73 | 16 | 50 | 68.5 % [44.9, 85.9] |
| kcal_primary | kcal_e0 | R0 | F2 | shipped rule | 73 | 16 | 49 | 67.1 % [43.7, 84.3] |
| kcal_primary | kcal_e1 | R0 | F1 | shipped rule | 73 | 16 | 50 | 68.5 % [44.9, 85.9] |
| kcal_primary | kcal_e1 | R0 | F2 | shipped rule | 73 | 16 | 49 | 67.1 % [43.7, 84.3] |
| kcal_all | kcal_e0 | all | F1 | shipped rule | 100 | 24 | 73 | 73.0 % [55.5, 85.9] |
| kcal_all | kcal_e0 | all | F2 | row+shipped rule | 100 | 24 | 69 | 69.0 % [50.5, 82.3] |
| kcal_all | kcal_e1 | all | F1 | shipped rule | 100 | 24 | 73 | 73.0 % [55.5, 85.9] |
| kcal_all | kcal_e1 | all | F2 | row+shipped rule | 100 | 24 | 69 | 69.0 % [50.5, 82.3] |
| kcal_all | kcal_e0 | seen | F1 | shipped rule | 22 | 8 | 20 | 90.9 % [82.4, 100.0] |
| kcal_all | kcal_e0 | seen | F2 | row | 22 | 8 | 18 | 81.8 % [59.1, 100.0] |
| kcal_all | kcal_e1 | seen | F1 | shipped rule | 22 | 8 | 20 | 90.9 % [82.4, 100.0] |
| kcal_all | kcal_e1 | seen | F2 | row | 22 | 8 | 18 | 81.8 % [59.1, 100.0] |
| kcal_all | kcal_e0 | R2 | F1 | shipped rule | 22 | 8 | 20 | 90.9 % [82.4, 100.0] |
| kcal_all | kcal_e0 | R2 | F2 | row | 22 | 8 | 18 | 81.8 % [59.1, 100.0] |
| kcal_all | kcal_e1 | R2 | F1 | shipped rule | 22 | 8 | 20 | 90.9 % [82.4, 100.0] |
| kcal_all | kcal_e1 | R2 | F2 | row | 22 | 8 | 18 | 81.8 % [59.1, 100.0] |
| kcal_all | kcal_e0 | R0 | F1 | shipped rule | 78 | 17 | 53 | 67.9 % [46.5, 84.3] |
| kcal_all | kcal_e0 | R0 | F2 | shipped rule | 78 | 17 | 51 | 65.4 % [43.8, 81.7] |
| kcal_all | kcal_e1 | R0 | F1 | shipped rule | 78 | 17 | 53 | 67.9 % [46.5, 84.3] |
| kcal_all | kcal_e1 | R0 | F2 | shipped rule | 78 | 17 | 51 | 65.4 % [43.8, 81.7] |
| kcal_flagged | kcal_e0 | all | F1 | shipped rule | 12 | 10 | 9 | 75.0 % [50.0, 100.0] |
| kcal_flagged | kcal_e0 | all | F2 | row+shipped rule | 12 | 10 | 6 | 50.0 % [23.1, 80.0] |
| kcal_flagged | kcal_e1 | all | F1 | shipped rule | 12 | 10 | 9 | 75.0 % [50.0, 100.0] |
| kcal_flagged | kcal_e1 | all | F2 | row+shipped rule | 12 | 10 | 6 | 50.0 % [23.1, 80.0] |
| kcal_flagged | kcal_e0 | seen | F1 | shipped rule | 7 | 5 | 6 | 85.7 % [62.5, 100.0] |
| kcal_flagged | kcal_e0 | seen | F2 | row | 7 | 5 | 4 | 57.1 % [22.2, 100.0] |
| kcal_flagged | kcal_e1 | seen | F1 | shipped rule | 7 | 5 | 6 | 85.7 % [62.5, 100.0] |
| kcal_flagged | kcal_e1 | seen | F2 | row | 7 | 5 | 4 | 57.1 % [22.2, 100.0] |
| kcal_flagged | kcal_e0 | R2 | F1 | shipped rule | 7 | 5 | 6 | 85.7 % [62.5, 100.0] |
| kcal_flagged | kcal_e0 | R2 | F2 | row | 7 | 5 | 4 | 57.1 % [22.2, 100.0] |
| kcal_flagged | kcal_e1 | R2 | F1 | shipped rule | 7 | 5 | 6 | 85.7 % [62.5, 100.0] |
| kcal_flagged | kcal_e1 | R2 | F2 | row | 7 | 5 | 4 | 57.1 % [22.2, 100.0] |
| kcal_flagged | kcal_e0 | R0 | F1 | shipped rule | 5 | 5 | 3 | 60.0 % [20.0, 100.0] |
| kcal_flagged | kcal_e0 | R0 | F2 | shipped rule | 5 | 5 | 2 | 40.0 % [0.0, 80.0] |
| kcal_flagged | kcal_e1 | R0 | F1 | shipped rule | 5 | 5 | 3 | 60.0 % [20.0, 100.0] |
| kcal_flagged | kcal_e1 | R0 | F2 | shipped rule | 5 | 5 | 2 | 40.0 % [0.0, 80.0] |

##### By shipped kind (primary lines, all objects)

| line, kind, function, measure | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| mass_primary, pieces, S, mass | 60 | 15 | 17.7 [10.6, 25.0] | 22.6 [14.3, 31.6] | 56.9 [24.7, 65.5] | -5.3 [-18.1, 10.6] |
| mass_primary, pieces, F1, mass | 60 | 15 | 17.7 [10.6, 25.0] | 22.6 [14.3, 31.6] | 56.9 [24.7, 65.5] | -5.3 [-18.1, 10.6] |
| mass_primary, pieces, F2, mass | 60 | 15 | 18.1 [10.6, 26.2] | 22.6 [14.5, 31.4] | 60.4 [25.8, 65.5] | -2.7 [-15.9, 11.4] |
| mass_primary, pile, S, mass | 9 | 3 (not assessed (fewer than 5 families)) | 34.4 [18.1, 82.8] | 50.9 [18.1, 82.1] | 87.4 [20.0, 87.6] | -34.4 [-82.8, -18.1] |
| mass_primary, pile, F1, mass | 9 | 3 (not assessed (fewer than 5 families)) | 34.4 [18.1, 82.8] | 50.9 [18.1, 82.1] | 87.4 [20.0, 87.6] | -34.4 [-82.8, -18.1] |
| mass_primary, pile, F2, mass | 9 | 3 (not assessed (fewer than 5 families)) | 34.4 [7.9, 82.8] | 48.6 [7.9, 82.1] | 87.4 [10.0, 87.6] | -34.4 [-82.8, -7.9] |
| mass_primary, single, S, mass | 7 | 3 (not assessed (fewer than 5 families)) | 2.2 [1.4, 6.1] | 3.1 [1.8, 6.1] | 6.0 [2.2, 6.8] | 0.8 [-2.2, 6.1] |
| mass_primary, single, F1, mass | 7 | 3 (not assessed (fewer than 5 families)) | 2.2 [1.4, 6.1] | 3.1 [1.8, 6.1] | 6.0 [2.2, 6.8] | 0.8 [-2.2, 6.1] |
| mass_primary, single, F2, mass | 7 | 3 (not assessed (fewer than 5 families)) | 1.8 [0.1, 2.4] | 1.7 [0.1, 2.4] | 2.8 [0.1, 3.0] | 0.0 [-0.9, 2.4] |
| mass_primary, solid, S, mass | 21 | 3 (not assessed (fewer than 5 families)) | 16.0 [3.9, 62.6] | 21.8 [3.9, 62.6] | 39.4 [3.9, 85.8] | 2.2 [-3.9, 62.6] |
| mass_primary, solid, F1, mass | 21 | 3 (not assessed (fewer than 5 families)) | 16.0 [3.9, 62.6] | 21.8 [3.9, 62.6] | 39.4 [3.9, 85.8] | 2.2 [-3.9, 62.6] |
| mass_primary, solid, F2, mass | 21 | 3 (not assessed (fewer than 5 families)) | 17.1 [3.9, 62.6] | 20.1 [3.9, 62.6] | 39.4 [3.9, 85.8] | 2.2 [-3.9, 62.6] |
| kcal_primary, pieces, S, kcal_e0 | 52 | 13 | 25.2 [17.5, 39.7] | 29.1 [20.2, 38.8] | 60.4 [35.4, 65.5] | -16.0 [-31.3, 6.2] |
| kcal_primary, pieces, F1, kcal_e0 | 52 | 13 | 25.2 [17.5, 39.7] | 29.1 [20.2, 38.8] | 60.4 [35.4, 65.5] | -16.0 [-31.3, 6.2] |
| kcal_primary, pieces, F2, kcal_e0 | 52 | 13 | 25.7 [17.5, 39.7] | 29.1 [20.3, 38.8] | 60.4 [35.4, 65.5] | -15.1 [-31.3, 10.5] |
| kcal_primary, pieces, S, kcal_e1 | 52 | 13 | 25.2 [17.5, 39.7] | 29.1 [20.2, 38.8] | 60.4 [35.4, 65.5] | -16.0 [-31.3, 6.2] |
| kcal_primary, pieces, F1, kcal_e1 | 52 | 13 | 25.2 [17.5, 39.7] | 29.1 [20.2, 38.8] | 60.4 [35.4, 65.5] | -16.0 [-31.3, 6.2] |
| kcal_primary, pieces, F2, kcal_e1 | 52 | 13 | 25.7 [17.5, 39.7] | 29.1 [20.3, 38.8] | 60.4 [35.4, 65.5] | -15.1 [-31.3, 10.5] |
| kcal_primary, pile, S, kcal_e0 | 9 | 3 (not assessed (fewer than 5 families)) | 42.8 [18.1, 84.1] | 53.5 [18.1, 83.3] | 87.4 [20.0, 87.6] | -34.5 [-84.1, -18.1] |
| kcal_primary, pile, F1, kcal_e0 | 9 | 3 (not assessed (fewer than 5 families)) | 42.8 [18.1, 84.1] | 53.5 [18.1, 83.3] | 87.4 [20.0, 87.6] | -34.5 [-84.1, -18.1] |
| kcal_primary, pile, F2, kcal_e0 | 9 | 3 (not assessed (fewer than 5 families)) | 42.8 [7.9, 84.1] | 51.2 [7.9, 83.3] | 87.4 [10.0, 87.6] | -34.5 [-84.1, -7.9] |
| kcal_primary, pile, S, kcal_e1 | 9 | 3 (not assessed (fewer than 5 families)) | 42.8 [18.1, 84.1] | 53.5 [18.1, 83.3] | 87.4 [20.0, 87.6] | -34.5 [-84.1, -18.1] |
| kcal_primary, pile, F1, kcal_e1 | 9 | 3 (not assessed (fewer than 5 families)) | 42.8 [18.1, 84.1] | 53.5 [18.1, 83.3] | 87.4 [20.0, 87.6] | -34.5 [-84.1, -18.1] |
| kcal_primary, pile, F2, kcal_e1 | 9 | 3 (not assessed (fewer than 5 families)) | 42.8 [7.9, 84.1] | 51.2 [7.9, 83.3] | 87.4 [10.0, 87.6] | -34.5 [-84.1, -7.9] |
| kcal_primary, single, S, kcal_e0 | 6 | 2 (not assessed (fewer than 5 families)) | 2.6 [1.4, 6.1] | 3.2 [1.8, 6.1] | 6.1 [3.5, 6.8] | 2.1 [-0.2, 6.1] |
| kcal_primary, single, F1, kcal_e0 | 6 | 2 (not assessed (fewer than 5 families)) | 2.6 [1.4, 6.1] | 3.2 [1.8, 6.1] | 6.1 [3.5, 6.8] | 2.1 [-0.2, 6.1] |
| kcal_primary, single, F2, kcal_e0 | 6 | 2 (not assessed (fewer than 5 families)) | 2.1 [2.1, 2.4] | 2.0 [1.7, 2.4] | 2.8 [2.7, 3.0] | 0.9 [-0.9, 2.4] |
| kcal_primary, single, S, kcal_e1 | 6 | 2 (not assessed (fewer than 5 families)) | 2.6 [1.4, 6.1] | 3.2 [1.8, 6.1] | 6.1 [3.5, 6.8] | 2.1 [-0.2, 6.1] |
| kcal_primary, single, F1, kcal_e1 | 6 | 2 (not assessed (fewer than 5 families)) | 2.6 [1.4, 6.1] | 3.2 [1.8, 6.1] | 6.1 [3.5, 6.8] | 2.1 [-0.2, 6.1] |
| kcal_primary, single, F2, kcal_e1 | 6 | 2 (not assessed (fewer than 5 families)) | 2.1 [2.1, 2.4] | 2.0 [1.7, 2.4] | 2.8 [2.7, 3.0] | 0.9 [-0.9, 2.4] |
| kcal_primary, solid, S, kcal_e0 | 21 | 3 (not assessed (fewer than 5 families)) | 15.2 [13.5, 68.1] | 23.3 [15.2, 68.1] | 55.4 [15.2, 80.8] | 2.2 [1.3, 68.1] |
| kcal_primary, solid, F1, kcal_e0 | 21 | 3 (not assessed (fewer than 5 families)) | 15.2 [13.5, 68.1] | 23.3 [15.2, 68.1] | 55.4 [15.2, 80.8] | 2.2 [1.3, 68.1] |
| kcal_primary, solid, F2, kcal_e0 | 21 | 3 (not assessed (fewer than 5 families)) | 15.2 [12.9, 68.1] | 20.4 [15.2, 68.1] | 55.4 [15.2, 80.8] | 4.5 [1.9, 68.1] |
| kcal_primary, solid, S, kcal_e1 | 21 | 3 (not assessed (fewer than 5 families)) | 15.2 [13.5, 68.1] | 23.9 [15.2, 68.1] | 55.4 [15.2, 80.8] | 2.2 [1.3, 68.1] |
| kcal_primary, solid, F1, kcal_e1 | 21 | 3 (not assessed (fewer than 5 families)) | 15.2 [13.5, 68.1] | 23.9 [15.2, 68.1] | 55.4 [15.2, 80.8] | 2.2 [1.3, 68.1] |
| kcal_primary, solid, F2, kcal_e1 | 21 | 3 (not assessed (fewer than 5 families)) | 15.2 [12.9, 68.1] | 20.9 [15.2, 68.1] | 55.4 [15.2, 80.8] | 4.5 [1.9, 68.1] |

##### Per category (mass-ok objects: n, geometric-mean true density, the density each function used, bias in percent)

| category | family | status | n all | n mass-ok | d true | d S | d F1 | d F2 | bias S % | bias F1 % | bias F2 % | median APE S | F1 | F2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Avocado | Avocado | R2 | 4 | 4 | 0.997 | 1.000 | 1.000 | 0.992 | 0.3 | 0.3 | -0.4 | 1.4 | 1.4 | 2.1 |
| Bell Pepper | Bell Pepper | R2 | 2 | 2 | 0.561 | 0.630 | 0.630 | 0.813 | 12.2 | 12.2 | 44.8 | 12.8 | 12.8 | 45.6 |
| Biscuits | Biscuits | R0 | 7 | 7 | 0.448 | 0.400 | 0.400 | 0.400 | -10.8 | -10.8 | -10.8 | 9.3 | 9.3 | 9.3 |
| Brownies | Brownies | R0 | 3 | 3 | 0.929 | 0.740 | 0.740 | 0.740 | -20.4 | -20.4 | -20.4 | 19.9 | 19.9 | 19.9 |
| Burrito | Burrito | R0 | 3 | 3 | 0.887 | 0.800 | 0.800 | 0.800 | -9.8 | -9.8 | -9.8 | 10.2 | 10.2 | 10.2 |
| Cabbage | Cabbage | R2 | 1 | 1 | 0.538 | 0.634 | 0.634 | 0.639 | 17.8 | 17.8 | 18.8 | 17.8 | 17.8 | 18.8 |
| Cereal bars | Cereal bars+Nutrition bars | R0 | 3 | 3 | 0.625 | 0.516 | 0.516 | 0.516 | -17.5 | -17.5 | -17.5 | 32.3 | 32.3 | 32.3 |
| Chicken_Nugget | Chicken_Nugget+Chicken_breast+Chicken_tender+Chicken_thighs+Chicken_wings | R0 | 7 | 7 | 0.732 | 0.739 | 0.739 | 0.739 | 1.0 | 1.0 | 1.0 | 12.0 | 12.0 | 12.0 |
| Chicken_breast | Chicken_Nugget+Chicken_breast+Chicken_tender+Chicken_thighs+Chicken_wings | R2 | 1 | 1 | 0.472 | 0.913 | 0.913 | 0.701 | 93.4 | 93.4 | 48.4 | 93.4 | 93.4 | 48.4 |
| Chicken_tender | Chicken_Nugget+Chicken_breast+Chicken_tender+Chicken_thighs+Chicken_wings | R0 | 5 | 5 | 0.882 | 0.739 | 0.739 | 0.739 | -16.2 | -16.2 | -16.2 | 17.9 | 17.9 | 17.9 |
| Chicken_thighs | Chicken_Nugget+Chicken_breast+Chicken_tender+Chicken_thighs+Chicken_wings | R2 | 3 | 2 | 0.823 | 0.913 | 0.913 | 0.880 | 11.0 | 11.0 | 7.0 | 11.0 | 11.0 | 7.0 |
| Chicken_wings | Chicken_Nugget+Chicken_breast+Chicken_tender+Chicken_thighs+Chicken_wings | R2 | 3 | 3 | 0.775 | 0.739 | 0.739 | 0.823 | -4.5 | -4.5 | 6.3 | 13.3 | 13.3 | 17.1 |
| Chocolate | Chocolate | R0 | 2 | 2 | 0.703 | 1.131 | 1.131 | 1.131 | 61.0 | 61.0 | 61.0 | 62.6 | 62.6 | 62.6 |
| Cucumber | Cucumber | R2 | 1 | 1 | 1.022 | 1.000 | 1.000 | 1.022 | -2.2 | -2.2 | -0.1 | 2.2 | 2.2 | 0.1 |
| Edamame | Edamame | R2 | 2 | 2 | 0.826 | 0.676 | 0.676 | 0.760 | -18.1 | -18.1 | -7.9 | 18.1 | 18.1 | 7.9 |
| Frankfurter_Sandwich | Frankfurter_Sandwich | R0 | 4 | 2 | 0.555 | 0.500 | 0.500 | 0.500 | -9.9 | -9.9 | -9.9 | 9.9 | 9.9 | 9.9 |
| French_Fry | French_Fry | R0 | 1 | 0 |  |  |  |  |  |  |  |  |  |  |
| French_toast | French_toast | R0 | 4 | 4 | 0.452 | 0.433 | 0.433 | 0.433 | -4.2 | -4.2 | -4.2 | 14.2 | 14.2 | 14.2 |
| Fried mushrooms | Fried mushrooms | R0 | 4 | 4 | 0.833 | 0.296 | 0.296 | 0.296 | -64.5 | -64.5 | -64.5 | 64.5 | 64.5 | 64.5 |
| Green_Bean | Green_Bean | R2 | 3 | 3 | 0.920 | 0.528 | 0.528 | 0.900 | -42.6 | -42.6 | -2.3 | 42.2 | 42.2 | 25.8 |
| Gyoza | Gyoza | R0 | 4 | 3 | 0.698 | 0.800 | 0.800 | 0.800 | 14.6 | 14.6 | 14.6 | 11.4 | 11.4 | 11.4 |
| Nutrition bars | Cereal bars+Nutrition bars | R0 | 1 | 1 | 1.177 | 1.131 | 1.131 | 1.131 | -3.9 | -3.9 | -3.9 | 3.9 | 3.9 | 3.9 |
| Peach | Peach | R2 | 2 | 2 | 0.942 | 1.000 | 1.000 | 0.965 | 6.1 | 6.1 | 2.4 | 6.1 | 6.1 | 2.4 |
| Peanut butter and jelly sandwiches | Peanut butter and jelly sandwiches+Sandwich | R0 | 5 | 5 | 0.368 | 0.500 | 0.500 | 0.500 | 35.9 | 35.9 | 35.9 | 32.6 | 32.6 | 32.6 |
| Quesadilla | Quesadilla | R0 | 5 | 5 | 0.805 | 0.600 | 0.600 | 0.600 | -25.5 | -25.5 | -25.5 | 23.5 | 23.5 | 23.5 |
| Quickbread | Quickbread | R0 | 4 | 4 | 0.532 | 0.610 | 0.610 | 0.610 | 14.7 | 14.7 | 14.7 | 11.2 | 11.2 | 11.2 |
| Sandwich | Peanut butter and jelly sandwiches+Sandwich | R0 | 4 | 4 | 0.404 | 0.500 | 0.500 | 0.500 | 23.7 | 23.7 | 23.7 | 39.6 | 39.6 | 39.6 |
| Sushi | Sushi | R0 | 6 | 6 | 0.870 | 0.950 | 0.950 | 0.950 | 9.2 | 9.2 | 9.2 | 8.0 | 8.0 | 8.0 |
| Taco | Taco | R0 | 4 | 4 | 0.741 | 0.800 | 0.800 | 0.800 | 8.0 | 8.0 | 8.0 | 12.3 | 12.3 | 12.3 |
| Tortilla_Chips | Tortilla_Chips | R0 | 4 | 4 | 0.645 | 0.110 | 0.110 | 0.110 | -83.0 | -83.0 | -83.0 | 82.8 | 82.8 | 82.8 |

#### 9.3.2 Second part: the leave-one-object-out endpoint Q2x (`results/par_kcal/heldout2/loo/tables.md`)

Copied from `loo/tables.md`:

##### Endpoint Q2x

| endpoint | what | value |
|---|---|---|
| Q2x | L, median APE of the mass | 9.6 [5.2, 14.1] (n 96, 23 fam) |
| Q2x | S on the same objects | 17.7 [11.1, 25.0] (n 96, 23 fam) |
| Q2x | F2 (version 2 as frozen) on the same objects | 17.5 [10.6, 25.6] (n 96, 23 fam) |
| Q2x | L minus S, same objects | median of per-object APE differences -7.16 [-14.09, -2.81]; difference of medians -8.13 [-16.51, -2.48] (n 96, 23 fam); word: BETTER |
| Q2x | L minus F2, same objects | median of per-object APE differences -5.75 [-10.84, -1.22]; difference of medians -7.97 [-16.49, -2.47] (n 96, 23 fam); word: BETTER |
| Q2x | coverage of the 80 % mass range of L (half-width of source row) | 67.7 % [54.9, 80.7] (65 of 96, 23 fam, h 0.164) |
| Q2x | coverage of the 80 % mass range of F2 | 68.8 % [53.9, 80.5] (66 of 96, 23 fam, h ) |

- **Q2x** (A5.2 point 2; L = the frozen recipe of version 2, `build_table_v2`, with a table built without the scored object and priced by `price_v2` at the mesh volume and the pool name; the cell holds the mass-ok objects whose leave-one-out table has a row for their name): L 9.6 [5.2, 14.1], S 17.7 [11.1, 25.0] and F2 17.5 [10.6, 25.6] on 96 objects in 23 families. L minus S has the median of per-object APE differences -7.16 [-14.09, -2.81] and the difference of medians -8.13 [-16.51, -2.48]; L minus F2 has -5.75 [-10.84, -1.22] and -7.97 [-16.49, -2.47].
- **The two strata** (descriptive): R2 (21 objects in 8 families), L 6.4 [1.8, 19.0] against S 12.3 [2.2, 24.6] and F2 8.2 [2.4, 25.8]; R0 (75 objects in 16 families; A5.2 point 2: rows built from held-out objects only), L 10.1 [5.5, 14.3] against S 19.0 [11.6, 26.8].
- **Coverage of the leave-one-out range** (the 80 % mass range of L, half-width of source `row`): 67.7 % [54.9, 80.7] (65 of 96, h 0.164); F2 on the same objects 68.8 % [53.9, 80.5].
- **By shipped kind**, L against S: pieces 7.7 [5.2, 12.3] against 17.7 [10.6, 25.0] (60 objects in 15 families); the kinds pile (3 families), single (3) and solid (2) are marked as not assessed (fewer than 5 families).
- **kcal with the leave-one-out mass**, line `kcal_primary` (objects without `mass_suspect`), E0: L 11.6 [6.8, 22.6] against S 20.0 [16.1, 34.5] on 87 objects in 20 families; E1 gives the same median APE with the same interval. The lines `kcal_all`, the paired words and the coverage of the kcal ranges are in the tables below.

The words of the declared paired comparisons, composed from `paired.csv` of the first part (the scorer of A5) and of the second part (`loo/`). The two words are the same on the Q1 row and on 4 of the 5 rows of the line `mass_primary` of the second part; they differ on one row, the stratum R2 of L minus F2 (version 2 as frozen, on the stratum that has a row), where the rule's word is DISAGREE and the literal word is NO RESOLVABLE DIFFERENCE.

| endpoint | part | line | stratum | A minus B | n | n fam | word | literal A5 word |
|---|---|---|---|---|---|---|---|---|
| Q1 | first | mass_primary | seen | F2 - S | 21 | 8 | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| Q2x | second | mass_primary | all | L - S | 96 | 23 | BETTER | BETTER |
| Q2x | second | mass_primary | all | L - F2 | 96 | 23 | BETTER | BETTER |
| Q2x, R2 | second | mass_primary | R2 | L - S | 21 | 8 | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| Q2x, R2 | second | mass_primary | R2 | L - F2 | 21 | 8 | DISAGREE | NO RESOLVABLE DIFFERENCE |
| Q2x, R0 | second | mass_primary | R0 | L - S | 75 | 16 | BETTER | BETTER |

The other tables of the second part follow in the order of `loo/tables.md` (the objects without a leave-one-out row are in subsection 9.2). L is the leave-one-out row, S the shipped rule and F2 version 2 as frozen; every line holds only the objects that have a leave-one-out row.

##### Line `mass_primary`: mass, mass-ok objects (primary line); objects with a leave-one-out row only

Measure mass:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 96 | 23 | 17.7 [11.1, 25.0] | 23.9 [16.9, 32.9] | 64.2 [32.5, 78.3] | -2.4 [-15.9, 4.9] |
| all, L | 96 | 23 | 9.6 [5.2, 14.1] | 14.5 [10.5, 18.9] | 37.6 [24.6, 45.0] | 0.0 [-2.2, 1.4] |
| all, F2 | 96 | 23 | 17.5 [10.6, 25.6] | 23.1 [16.2, 32.3] | 62.3 [31.5, 78.3] | -1.7 [-10.0, 5.8] |
| R2, S | 21 | 8 | 12.3 [2.2, 24.6] | 18.2 [6.7, 27.6] | 42.2 [17.8, 63.8] | 1.4 [-20.0, 9.8] |
| R2, L | 21 | 8 | 6.4 [1.8, 19.0] | 14.1 [5.1, 21.8] | 39.3 [12.6, 53.1] | 2.1 [0.0, 18.9] |
| R2, F2 | 21 | 8 | 8.2 [2.4, 25.8] | 14.9 [5.6, 23.9] | 30.8 [15.6, 60.4] | 2.7 [-1.7, 18.8] |
| R0, S | 75 | 16 | 19.0 [11.6, 26.8] | 25.4 [16.8, 37.0] | 65.2 [29.9, 85.8] | -6.2 [-18.1, 9.1] |
| R0, L | 75 | 16 | 10.1 [5.5, 14.3] | 14.7 [10.1, 20.0] | 36.7 [22.9, 45.0] | -2.1 [-3.1, -0.9] |


##### Line `mass_all`: mass, all weighed objects (second line); objects with a leave-one-out row only

Measure mass:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 100 | 23 | 17.8 [11.4, 25.0] | 24.4 [17.7, 33.2] | 64.9 [33.4, 78.3] | -1.7 [-14.2, 5.5] |
| all, L | 100 | 23 | 10.0 [5.5, 14.4] | 15.4 [11.5, 19.6] | 39.7 [27.7, 47.3] | 0.2 [-2.1, 1.4] |
| all, F2 | 100 | 23 | 17.7 [10.9, 25.8] | 23.7 [17.0, 32.6] | 63.7 [33.2, 78.3] | -0.8 [-9.8, 5.9] |
| R2, S | 22 | 8 | 12.8 [2.2, 25.0] | 18.6 [6.7, 27.6] | 40.7 [18.0, 56.5] | 2.2 [-20.0, 9.8] |
| R2, L | 22 | 8 | 6.4 [1.8, 19.0] | 14.3 [5.1, 21.7] | 38.2 [12.6, 53.1] | 2.7 [0.1, 18.8] |
| R2, F2 | 22 | 8 | 9.1 [2.4, 24.8] | 15.2 [5.6, 23.8] | 30.5 [16.2, 60.4] | 2.8 [-1.7, 18.8] |
| R0, S | 78 | 16 | 19.4 [11.7, 28.0] | 26.0 [17.8, 37.1] | 65.6 [33.3, 84.6] | -5.3 [-17.5, 9.6] |
| R0, L | 78 | 16 | 10.3 [6.0, 14.7] | 15.7 [11.4, 20.8] | 39.8 [25.1, 48.2] | -2.0 [-2.7, -0.1] |


##### Line `kcal_primary`: kcal, objects without mass_suspect (primary line); objects with a leave-one-out row only

Measure kcal_e0:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 87 | 20 | 20.0 [16.1, 34.5] | 28.6 [20.9, 39.4] | 65.1 [42.8, 80.9] | -12.2 [-23.3, 1.6] |
| all, L | 87 | 20 | 11.6 [6.8, 22.6] | 19.2 [14.0, 26.1] | 48.8 [30.7, 58.2] | -1.9 [-9.3, 1.2] |
| all, F2 | 87 | 20 | 19.9 [15.9, 34.5] | 27.6 [19.5, 38.9] | 65.1 [42.8, 80.9] | -8.3 [-22.8, 1.9] |
| R2, S | 15 | 5 | 6.8 [1.7, 18.1] | 16.6 [4.9, 26.4] | 23.2 [6.8, 111.5] | 0.8 [-18.1, 5.5] |
| R2, L | 15 | 5 | 3.6 [1.8, 11.1] | 10.4 [1.9, 18.0] | 25.7 [3.4, 61.2] | 1.8 [0.0, 6.5] |
| R2, F2 | 15 | 5 | 5.2 [2.4, 10.0] | 10.9 [2.8, 17.9] | 22.2 [3.0, 64.5] | 2.7 [-5.8, 8.2] |
| R0, S | 72 | 16 | 24.2 [17.9, 42.2] | 31.1 [21.8, 43.4] | 65.4 [42.8, 80.9] | -15.9 [-30.3, 2.2] |
| R0, L | 72 | 16 | 13.0 [10.7, 25.6] | 21.0 [15.3, 29.2] | 49.6 [29.8, 59.0] | -3.7 [-12.5, 0.6] |

Measure kcal_e1:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 87 | 20 | 20.0 [16.1, 34.5] | 28.7 [21.0, 39.4] | 65.1 [42.8, 80.9] | -12.2 [-23.3, 1.6] |
| all, L | 87 | 20 | 11.6 [6.8, 22.6] | 19.3 [14.1, 26.1] | 48.8 [30.7, 58.2] | -1.9 [-9.3, 1.2] |
| all, F2 | 87 | 20 | 19.9 [15.9, 34.5] | 27.7 [19.7, 38.9] | 65.1 [42.8, 80.9] | -8.3 [-22.8, 1.9] |
| R2, S | 15 | 5 | 6.8 [1.7, 18.1] | 17.5 [4.9, 28.1] | 23.2 [6.8, 123.5] | 0.8 [-18.1, 5.5] |
| R2, L | 15 | 5 | 3.6 [1.8, 11.1] | 11.1 [1.9, 19.6] | 25.7 [3.4, 70.2] | 1.8 [0.0, 6.5] |
| R2, F2 | 15 | 5 | 5.2 [2.4, 10.0] | 11.6 [2.8, 19.2] | 22.2 [3.0, 73.8] | 2.7 [-5.8, 8.2] |
| R0, S | 72 | 16 | 24.2 [17.9, 42.2] | 31.1 [21.8, 43.4] | 65.4 [42.8, 80.9] | -15.9 [-30.3, 2.2] |
| R0, L | 72 | 16 | 13.0 [10.7, 25.6] | 21.0 [15.3, 29.2] | 49.6 [29.8, 59.0] | -3.7 [-12.5, 0.6] |


##### Line `kcal_all`: kcal, all weighed objects (second line); objects with a leave-one-out row only

Measure kcal_e0:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 98 | 23 | 19.9 [15.9, 34.4] | 27.8 [20.9, 37.3] | 64.0 [44.2, 80.9] | -9.7 [-21.2, 0.9] |
| all, L | 98 | 23 | 11.6 [8.0, 24.8] | 20.0 [15.0, 26.5] | 50.2 [32.9, 58.4] | -1.4 [-6.2, 1.3] |
| all, F2 | 98 | 23 | 21.2 [15.9, 34.5] | 27.3 [20.0, 37.2] | 64.0 [43.9, 80.8] | -5.5 [-18.3, 2.0] |
| R2, S | 22 | 8 | 6.5 [2.8, 20.0] | 16.4 [5.1, 24.6] | 27.2 [11.3, 57.8] | -1.4 [-20.0, 5.3] |
| R2, L | 22 | 8 | 5.2 [1.8, 29.4] | 13.4 [3.2, 21.7] | 31.8 [6.4, 35.0] | 1.1 [0.0, 16.4] |
| R2, F2 | 22 | 8 | 5.8 [2.4, 25.5] | 13.9 [5.1, 22.1] | 34.9 [8.8, 43.9] | 2.2 [-4.2, 14.8] |
| R0, S | 76 | 16 | 24.2 [17.9, 42.2] | 31.2 [22.5, 42.7] | 65.2 [45.3, 80.9] | -14.5 [-25.0, 2.8] |
| R0, L | 76 | 16 | 13.6 [10.7, 25.6] | 21.9 [16.1, 29.8] | 54.4 [36.8, 60.7] | -3.6 [-11.9, 1.2] |

Measure kcal_e1:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 98 | 23 | 19.9 [15.9, 34.4] | 28.0 [21.1, 37.3] | 64.0 [44.2, 80.9] | -9.7 [-21.2, 0.9] |
| all, L | 98 | 23 | 11.6 [8.0, 24.8] | 20.1 [15.1, 26.5] | 50.2 [32.9, 58.4] | -1.4 [-6.2, 1.3] |
| all, F2 | 98 | 23 | 21.2 [15.9, 34.5] | 27.4 [20.2, 37.2] | 64.0 [43.9, 80.8] | -5.5 [-18.3, 2.0] |
| R2, S | 22 | 8 | 6.5 [2.8, 20.0] | 17.0 [5.1, 25.4] | 27.2 [11.3, 57.8] | -1.4 [-20.0, 5.3] |
| R2, L | 22 | 8 | 5.2 [1.8, 29.4] | 13.8 [3.2, 22.0] | 31.8 [6.4, 35.0] | 1.1 [0.0, 16.4] |
| R2, F2 | 22 | 8 | 5.8 [2.4, 25.5] | 14.3 [5.1, 22.5] | 34.9 [8.8, 43.9] | 2.2 [-4.2, 14.8] |
| R0, S | 76 | 16 | 24.2 [17.9, 42.2] | 31.2 [22.5, 42.7] | 65.2 [45.3, 80.9] | -14.5 [-25.0, 2.8] |
| R0, L | 76 | 16 | 13.6 [10.7, 25.6] | 21.9 [16.1, 29.8] | 54.4 [36.8, 60.7] | -3.6 [-11.9, 1.2] |

##### Paired differences (A minus B; per-object APE; negative favours A) and the words of the rule of 0.6

| line | measure | stratum | A minus B | n | n fam | median APE A | median APE B | difference of medians [CI] | median of differences [CI] | word | literal A5 word |
|---|---|---|---|---|---|---|---|---|---|---|---|
| mass_primary | mass | all | L - S | 96 | 23 | 9.6 | 17.7 | -8.13 [-16.51, -2.48] | -7.16 [-14.09, -2.81] | BETTER | BETTER |
| mass_primary | mass | all | L - F2 | 96 | 23 | 9.6 | 17.5 | -7.97 [-16.49, -2.47] | -5.75 [-10.84, -1.22] | BETTER | BETTER |
| mass_primary | mass | R2 | L - S | 21 | 8 | 6.4 | 12.3 | -5.91 [-15.20, 6.61] | -1.79 [-9.90, 1.10] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_primary | mass | R2 | L - F2 | 21 | 8 | 6.4 | 8.2 | -1.80 [-6.76, 1.80] | 0.06 [-3.62, 0.57] | DISAGREE | NO RESOLVABLE DIFFERENCE |
| mass_primary | mass | R0 | L - S | 75 | 16 | 10.1 | 19.0 | -8.87 [-17.51, -2.76] | -8.26 [-16.39, -4.59] | BETTER | BETTER |
| mass_all | mass | all | L - S | 100 | 23 | 10.0 | 17.8 | -7.87 [-16.14, -2.62] | -7.16 [-13.86, -2.87] | BETTER | BETTER |
| mass_all | mass | all | L - F2 | 100 | 23 | 10.0 | 17.7 | -7.77 [-16.00, -2.56] | -5.64 [-10.11, -1.22] | BETTER | BETTER |
| mass_all | mass | R2 | L - S | 22 | 8 | 6.4 | 12.8 | -6.36 [-15.52, 6.47] | -2.51 [-9.52, 1.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_all | mass | R2 | L - F2 | 22 | 8 | 6.4 | 9.1 | -2.64 [-5.15, 1.65] | -0.15 [-3.62, 0.57] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_all | mass | R0 | L - S | 78 | 16 | 10.3 | 19.4 | -9.09 [-17.34, -2.88] | -8.16 [-15.08, -3.86] | BETTER | BETTER |
| kcal_primary | kcal_e0 | all | L - S | 87 | 20 | 11.6 | 20.0 | -8.43 [-20.72, -3.86] | -5.54 [-14.94, -0.52] | BETTER | BETTER |
| kcal_primary | kcal_e0 | all | L - F2 | 87 | 20 | 11.6 | 19.9 | -8.38 [-20.81, -3.40] | -3.79 [-14.09, 0.06] | BETTER | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e1 | all | L - S | 87 | 20 | 11.6 | 20.0 | -8.43 [-20.72, -3.86] | -5.54 [-14.94, -0.52] | BETTER | BETTER |
| kcal_primary | kcal_e1 | all | L - F2 | 87 | 20 | 11.6 | 19.9 | -8.38 [-20.81, -3.40] | -3.79 [-14.09, 0.06] | BETTER | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e0 | R2 | L - S | 15 | 5 | 3.6 | 6.8 | -3.12 [-14.04, 0.55] | -3.71 [-13.62, 0.80] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e0 | R2 | L - F2 | 15 | 5 | 3.6 | 5.2 | -1.52 [-3.81, 1.82] | -0.32 [-3.62, 0.23] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e1 | R2 | L - S | 15 | 5 | 3.6 | 6.8 | -3.12 [-14.04, 0.55] | -3.71 [-13.62, 0.80] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e1 | R2 | L - F2 | 15 | 5 | 3.6 | 5.2 | -1.52 [-3.81, 1.82] | -0.32 [-3.62, 0.23] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e0 | R0 | L - S | 72 | 16 | 13.0 | 24.2 | -11.25 [-22.96, -1.82] | -6.53 [-17.23, 0.61] | BETTER | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e1 | R0 | L - S | 72 | 16 | 13.0 | 24.2 | -11.25 [-22.96, -1.82] | -6.53 [-17.23, 0.61] | BETTER | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e0 | all | L - S | 98 | 23 | 11.6 | 19.9 | -8.27 [-17.78, 0.11] | -4.78 [-11.44, -0.02] | NO RESOLVABLE DIFFERENCE | BETTER |
| kcal_all | kcal_e0 | all | L - F2 | 98 | 23 | 11.6 | 21.2 | -9.60 [-18.40, -1.28] | -2.18 [-9.85, 0.19] | BETTER | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e1 | all | L - S | 98 | 23 | 11.6 | 19.9 | -8.27 [-17.78, 0.11] | -4.78 [-11.44, -0.02] | NO RESOLVABLE DIFFERENCE | BETTER |
| kcal_all | kcal_e1 | all | L - F2 | 98 | 23 | 11.6 | 21.2 | -9.60 [-18.40, -1.28] | -2.18 [-9.85, 0.19] | BETTER | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e0 | R2 | L - S | 22 | 8 | 5.2 | 6.5 | -1.20 [-9.88, 18.05] | -1.34 [-5.42, 6.09] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e0 | R2 | L - F2 | 22 | 8 | 5.2 | 5.8 | -0.54 [-3.62, 5.56] | 0.00 [-3.62, 1.21] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e1 | R2 | L - S | 22 | 8 | 5.2 | 6.5 | -1.20 [-9.88, 18.05] | -1.34 [-5.42, 6.09] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e1 | R2 | L - F2 | 22 | 8 | 5.2 | 5.8 | -0.54 [-3.62, 5.56] | 0.00 [-3.62, 1.21] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e0 | R0 | L - S | 76 | 16 | 13.6 | 24.2 | -10.62 [-21.95, -0.65] | -5.94 [-15.88, 1.29] | BETTER | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e1 | R0 | L - S | 76 | 16 | 13.6 | 24.2 | -10.62 [-21.95, -0.65] | -5.94 [-15.88, 1.29] | BETTER | NO RESOLVABLE DIFFERENCE |

##### Coverage of the 80 % ranges at true volume (the half-width of the function's own density source; L: source row of version 2's half-widths)

| line | quantity | stratum | function | source | n | n fam | covered | share [CI] |
|---|---|---|---|---|---|---|---|---|
| mass_primary | mass | all | L | row | 96 | 23 | 65 | 67.7 % [54.9, 80.7] |
| mass_primary | mass | all | F2 | row+shipped rule | 96 | 23 | 66 | 68.8 % [53.9, 80.5] |
| mass_primary | mass | R2 | L | row | 21 | 8 | 13 | 61.9 % [37.5, 88.2] |
| mass_primary | mass | R2 | F2 | row | 21 | 8 | 13 | 61.9 % [37.5, 88.2] |
| mass_primary | mass | R0 | L | row | 75 | 16 | 52 | 69.3 % [54.7, 83.8] |
| mass_primary | mass | R0 | F2 | shipped rule | 75 | 16 | 53 | 70.7 % [52.1, 85.1] |
| mass_all | mass | all | L | row | 100 | 23 | 66 | 66.0 % [53.8, 78.8] |
| mass_all | mass | all | F2 | row+shipped rule | 100 | 23 | 67 | 67.0 % [53.1, 78.2] |
| mass_all | mass | R2 | L | row | 22 | 8 | 13 | 59.1 % [35.7, 88.0] |
| mass_all | mass | R2 | F2 | row | 22 | 8 | 13 | 59.1 % [35.7, 88.0] |
| mass_all | mass | R0 | L | row | 78 | 16 | 53 | 67.9 % [53.9, 81.4] |
| mass_all | mass | R0 | F2 | shipped rule | 78 | 16 | 54 | 69.2 % [51.5, 82.9] |
| kcal_primary | kcal_e0 | all | L | row | 87 | 20 | 62 | 71.3 % [55.4, 82.6] |
| kcal_primary | kcal_e0 | all | F2 | row+shipped rule | 87 | 20 | 62 | 71.3 % [50.7, 85.8] |
| kcal_primary | kcal_e1 | all | L | row | 87 | 20 | 64 | 73.6 % [58.3, 84.9] |
| kcal_primary | kcal_e1 | all | F2 | row+shipped rule | 87 | 20 | 62 | 71.3 % [50.7, 85.8] |
| kcal_primary | kcal_e0 | R2 | L | row | 15 | 5 | 13 | 86.7 % [63.6, 100.0] |
| kcal_primary | kcal_e0 | R2 | F2 | row | 15 | 5 | 14 | 93.3 % [86.4, 100.0] |
| kcal_primary | kcal_e1 | R2 | L | row | 15 | 5 | 14 | 93.3 % [86.4, 100.0] |
| kcal_primary | kcal_e1 | R2 | F2 | row | 15 | 5 | 14 | 93.3 % [86.4, 100.0] |
| kcal_primary | kcal_e0 | R0 | L | row | 72 | 16 | 49 | 68.1 % [50.0, 81.0] |
| kcal_primary | kcal_e0 | R0 | F2 | shipped rule | 72 | 16 | 48 | 66.7 % [42.5, 84.1] |
| kcal_primary | kcal_e1 | R0 | L | row | 72 | 16 | 50 | 69.4 % [51.6, 82.3] |
| kcal_primary | kcal_e1 | R0 | F2 | shipped rule | 72 | 16 | 48 | 66.7 % [42.5, 84.1] |
| kcal_all | kcal_e0 | all | L | row | 98 | 23 | 67 | 68.4 % [51.9, 80.4] |
| kcal_all | kcal_e0 | all | F2 | row+shipped rule | 98 | 23 | 68 | 69.4 % [50.5, 82.8] |
| kcal_all | kcal_e1 | all | L | row | 98 | 23 | 71 | 72.4 % [58.2, 83.2] |
| kcal_all | kcal_e1 | all | F2 | row+shipped rule | 98 | 23 | 68 | 69.4 % [50.5, 82.8] |
| kcal_all | kcal_e0 | R2 | L | row | 22 | 8 | 17 | 77.3 % [47.1, 100.0] |
| kcal_all | kcal_e0 | R2 | F2 | row | 22 | 8 | 18 | 81.8 % [59.1, 100.0] |
| kcal_all | kcal_e1 | R2 | L | row | 22 | 8 | 19 | 86.4 % [68.2, 100.0] |
| kcal_all | kcal_e1 | R2 | F2 | row | 22 | 8 | 18 | 81.8 % [59.1, 100.0] |
| kcal_all | kcal_e0 | R0 | L | row | 76 | 16 | 50 | 65.8 % [47.5, 79.1] |
| kcal_all | kcal_e0 | R0 | F2 | shipped rule | 76 | 16 | 50 | 65.8 % [43.3, 82.2] |
| kcal_all | kcal_e1 | R0 | L | row | 76 | 16 | 52 | 68.4 % [51.6, 80.9] |
| kcal_all | kcal_e1 | R0 | F2 | shipped rule | 76 | 16 | 50 | 65.8 % [43.3, 82.2] |

##### By shipped kind (primary lines, all objects with a leave-one-out row)

| line, kind, function, measure | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| mass_primary, pieces, S, mass | 60 | 15 | 17.7 [10.6, 25.0] | 22.6 [14.3, 31.6] | 56.9 [24.7, 65.5] | -5.3 [-18.1, 10.6] |
| mass_primary, pieces, L, mass | 60 | 15 | 7.7 [5.2, 12.3] | 12.9 [8.6, 17.4] | 34.6 [18.8, 48.2] | -2.0 [-2.3, 1.4] |
| mass_primary, pieces, F2, mass | 60 | 15 | 18.1 [10.6, 26.2] | 22.6 [14.5, 31.4] | 60.4 [25.8, 65.5] | -2.7 [-15.9, 11.4] |
| mass_primary, pile, S, mass | 9 | 3 (not assessed (fewer than 5 families)) | 34.4 [18.1, 82.8] | 50.9 [18.1, 82.1] | 87.4 [20.0, 87.6] | -34.4 [-82.8, -18.1] |
| mass_primary, pile, L, mass | 9 | 3 (not assessed (fewer than 5 families)) | 29.8 [3.2, 40.8] | 31.7 [3.2, 45.6] | 52.1 [6.4, 80.4] | -6.4 [-26.5, -3.2] |
| mass_primary, pile, F2, mass | 9 | 3 (not assessed (fewer than 5 families)) | 34.4 [7.9, 82.8] | 48.6 [7.9, 82.1] | 87.4 [10.0, 87.6] | -34.4 [-82.8, -7.9] |
| mass_primary, single, S, mass | 7 | 3 (not assessed (fewer than 5 families)) | 2.2 [1.4, 6.1] | 3.1 [1.8, 6.1] | 6.0 [2.2, 6.8] | 0.8 [-2.2, 6.1] |
| mass_primary, single, L, mass | 7 | 3 (not assessed (fewer than 5 families)) | 1.8 [0.4, 2.2] | 1.5 [0.4, 2.0] | 2.9 [0.4, 3.4] | 0.2 [-0.8, 0.9] |
| mass_primary, single, F2, mass | 7 | 3 (not assessed (fewer than 5 families)) | 1.8 [0.1, 2.4] | 1.7 [0.1, 2.4] | 2.8 [0.1, 3.0] | 0.0 [-0.9, 2.4] |
| mass_primary, solid, S, mass | 20 | 2 (not assessed (fewer than 5 families)) | 16.9 [14.6, 62.6] | 22.7 [18.3, 62.6] | 44.1 [25.4, 85.8] | 2.7 [1.9, 62.6] |
| mass_primary, solid, L, mass | 20 | 2 (not assessed (fewer than 5 families)) | 14.0 [13.0, 28.7] | 16.5 [15.1, 28.7] | 30.9 [28.8, 43.9] | 2.5 [2.5, 15.1] |
| mass_primary, solid, F2, mass | 20 | 2 (not assessed (fewer than 5 families)) | 17.5 [16.5, 62.6] | 20.9 [16.2, 62.6] | 40.3 [25.7, 85.8] | 4.0 [1.9, 62.6] |
| kcal_primary, pieces, S, kcal_e0 | 52 | 13 | 25.2 [17.5, 39.7] | 29.1 [20.2, 38.8] | 60.4 [35.4, 65.5] | -16.0 [-31.3, 6.2] |
| kcal_primary, pieces, L, kcal_e0 | 52 | 13 | 13.0 [9.6, 25.1] | 20.7 [13.9, 29.6] | 51.1 [28.6, 58.7] | -4.1 [-16.6, 1.4] |
| kcal_primary, pieces, F2, kcal_e0 | 52 | 13 | 25.7 [17.5, 39.7] | 29.1 [20.3, 38.8] | 60.4 [35.4, 65.5] | -15.1 [-31.3, 10.5] |
| kcal_primary, pieces, S, kcal_e1 | 52 | 13 | 25.2 [17.5, 39.7] | 29.1 [20.2, 38.8] | 60.4 [35.4, 65.5] | -16.0 [-31.3, 6.2] |
| kcal_primary, pieces, L, kcal_e1 | 52 | 13 | 13.0 [9.6, 25.1] | 20.7 [13.9, 29.6] | 51.1 [28.6, 58.7] | -4.1 [-16.6, 1.4] |
| kcal_primary, pieces, F2, kcal_e1 | 52 | 13 | 25.7 [17.5, 39.7] | 29.1 [20.3, 38.8] | 60.4 [35.4, 65.5] | -15.1 [-31.3, 10.5] |
| kcal_primary, pile, S, kcal_e0 | 9 | 3 (not assessed (fewer than 5 families)) | 42.8 [18.1, 84.1] | 53.5 [18.1, 83.3] | 87.4 [20.0, 87.6] | -34.5 [-84.1, -18.1] |
| kcal_primary, pile, L, kcal_e0 | 9 | 3 (not assessed (fewer than 5 families)) | 28.9 [3.2, 34.5] | 31.7 [3.2, 54.1] | 56.8 [6.4, 103.7] | -6.4 [-28.9, -3.2] |
| kcal_primary, pile, F2, kcal_e0 | 9 | 3 (not assessed (fewer than 5 families)) | 42.8 [7.9, 84.1] | 51.2 [7.9, 83.3] | 87.4 [10.0, 87.6] | -34.5 [-84.1, -7.9] |
| kcal_primary, pile, S, kcal_e1 | 9 | 3 (not assessed (fewer than 5 families)) | 42.8 [18.1, 84.1] | 53.5 [18.1, 83.3] | 87.4 [20.0, 87.6] | -34.5 [-84.1, -18.1] |
| kcal_primary, pile, L, kcal_e1 | 9 | 3 (not assessed (fewer than 5 families)) | 28.9 [3.2, 34.5] | 31.7 [3.2, 54.1] | 56.8 [6.4, 103.7] | -6.4 [-28.9, -3.2] |
| kcal_primary, pile, F2, kcal_e1 | 9 | 3 (not assessed (fewer than 5 families)) | 42.8 [7.9, 84.1] | 51.2 [7.9, 83.3] | 87.4 [10.0, 87.6] | -34.5 [-84.1, -7.9] |
| kcal_primary, single, S, kcal_e0 | 6 | 2 (not assessed (fewer than 5 families)) | 2.6 [1.4, 6.1] | 3.2 [1.8, 6.1] | 6.1 [3.5, 6.8] | 2.1 [-0.2, 6.1] |
| kcal_primary, single, L, kcal_e0 | 6 | 2 (not assessed (fewer than 5 families)) | 1.8 [0.9, 2.2] | 1.7 [0.9, 2.0] | 3.0 [1.8, 3.4] | 0.2 [-0.8, 0.9] |
| kcal_primary, single, F2, kcal_e0 | 6 | 2 (not assessed (fewer than 5 families)) | 2.1 [2.1, 2.4] | 2.0 [1.7, 2.4] | 2.8 [2.7, 3.0] | 0.9 [-0.9, 2.4] |
| kcal_primary, single, S, kcal_e1 | 6 | 2 (not assessed (fewer than 5 families)) | 2.6 [1.4, 6.1] | 3.2 [1.8, 6.1] | 6.1 [3.5, 6.8] | 2.1 [-0.2, 6.1] |
| kcal_primary, single, L, kcal_e1 | 6 | 2 (not assessed (fewer than 5 families)) | 1.8 [0.9, 2.2] | 1.7 [0.9, 2.0] | 3.0 [1.8, 3.4] | 0.2 [-0.8, 0.9] |
| kcal_primary, single, F2, kcal_e1 | 6 | 2 (not assessed (fewer than 5 families)) | 2.1 [2.1, 2.4] | 2.0 [1.7, 2.4] | 2.8 [2.7, 3.0] | 0.9 [-0.9, 2.4] |
| kcal_primary, solid, S, kcal_e0 | 20 | 2 (not assessed (fewer than 5 families)) | 15.4 [13.5, 68.1] | 23.7 [18.7, 68.1] | 58.0 [24.4, 80.8] | 1.9 [1.3, 68.1] |
| kcal_primary, solid, L, kcal_e0 | 20 | 2 (not assessed (fewer than 5 families)) | 11.3 [11.3, 21.8] | 15.1 [14.3, 21.8] | 30.5 [27.4, 39.9] | 2.5 [2.5, 18.1] |
| kcal_primary, solid, F2, kcal_e0 | 20 | 2 (not assessed (fewer than 5 families)) | 15.4 [12.9, 68.1] | 20.7 [15.4, 68.1] | 56.9 [24.4, 80.8] | 3.3 [1.9, 68.1] |
| kcal_primary, solid, S, kcal_e1 | 20 | 2 (not assessed (fewer than 5 families)) | 15.4 [13.5, 68.1] | 24.3 [19.5, 68.1] | 58.0 [24.4, 80.8] | 1.9 [1.3, 68.1] |
| kcal_primary, solid, L, kcal_e1 | 20 | 2 (not assessed (fewer than 5 families)) | 11.3 [11.3, 21.8] | 15.6 [14.9, 21.8] | 30.5 [27.4, 39.9] | 2.5 [2.5, 18.1] |
| kcal_primary, solid, F2, kcal_e1 | 20 | 2 (not assessed (fewer than 5 families)) | 15.4 [12.9, 68.1] | 21.2 [16.0, 68.1] | 57.9 [24.4, 80.8] | 3.3 [1.9, 68.1] |

##### Per category (Q2x objects: mass-ok with a leave-one-out row; the density each function used, bias in percent)

| category | family | status | n all | n mass-ok | n Q2x | n no row | d true | d S | d L | d F2 | bias S % | bias L % | bias F2 % | median APE S | L | F2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Avocado | Avocado | R2 | 4 | 4 | 4 | 0 | 0.997 | 1.000 | 0.994 | 0.992 | 0.3 | -0.2 | -0.4 | 1.4 | 2.2 | 2.1 |
| Bell Pepper | Bell Pepper | R2 | 2 | 2 | 2 | 0 | 0.561 | 0.630 | 0.758 | 0.813 | 12.2 | 35.0 | 44.8 | 12.8 | 36.1 | 45.6 |
| Biscuits | Biscuits | R0 | 7 | 7 | 7 | 0 | 0.448 | 0.400 | 0.446 | 0.400 | -10.8 | -0.5 | -10.8 | 9.3 | 9.3 | 9.3 |
| Brownies | Brownies | R0 | 3 | 3 | 3 | 0 | 0.929 | 0.740 | 0.902 | 0.740 | -20.4 | -2.9 | -20.4 | 19.9 | 5.0 | 19.9 |
| Burrito | Burrito | R0 | 3 | 3 | 3 | 0 | 0.887 | 0.800 | 0.875 | 0.800 | -9.8 | -1.3 | -9.8 | 10.2 | 5.5 | 10.2 |
| Cabbage | Cabbage | R2 | 1 | 1 | 1 | 0 | 0.538 | 0.634 | 0.640 | 0.639 | 17.8 | 18.9 | 18.8 | 17.8 | 18.9 | 18.8 |
| Cereal bars | Cereal bars+Nutrition bars | R0 | 3 | 3 | 3 | 0 | 0.625 | 0.516 | 0.610 | 0.516 | -17.5 | -2.4 | -17.5 | 32.3 | 29.8 | 32.3 |
| Chicken_Nugget | Chicken_Nugget+Chicken_breast+Chicken_tender+Chicken_thighs+Chicken_wings | R0 | 7 | 7 | 7 | 0 | 0.732 | 0.739 | 0.732 | 0.739 | 1.0 | 0.0 | 1.0 | 12.0 | 14.7 | 12.0 |
| Chicken_breast | Chicken_Nugget+Chicken_breast+Chicken_tender+Chicken_thighs+Chicken_wings | R2 | 1 | 1 | 1 | 0 | 0.472 | 0.913 | 0.685 | 0.701 | 93.4 | 45.0 | 48.4 | 93.4 | 45.0 | 48.4 |
| Chicken_tender | Chicken_Nugget+Chicken_breast+Chicken_tender+Chicken_thighs+Chicken_wings | R0 | 5 | 5 | 5 | 0 | 0.882 | 0.739 | 0.872 | 0.739 | -16.2 | -1.2 | -16.2 | 17.9 | 10.9 | 17.9 |
| Chicken_thighs | Chicken_Nugget+Chicken_breast+Chicken_tender+Chicken_thighs+Chicken_wings | R2 | 3 | 2 | 2 | 0 | 0.823 | 0.913 | 0.864 | 0.880 | 11.0 | 5.1 | 7.0 | 11.0 | 5.1 | 7.0 |
| Chicken_wings | Chicken_Nugget+Chicken_breast+Chicken_tender+Chicken_thighs+Chicken_wings | R2 | 3 | 3 | 3 | 0 | 0.775 | 0.739 | 0.809 | 0.823 | -4.5 | 4.4 | 6.3 | 13.3 | 22.3 | 17.1 |
| Chocolate | Chocolate | R0 | 2 | 2 | 2 | 0 | 0.703 | 1.131 | 0.783 | 1.131 | 61.0 | 11.5 | 61.0 | 62.6 | 28.7 | 62.6 |
| Cucumber | Cucumber | R2 | 1 | 1 | 1 | 0 | 1.022 | 1.000 | 1.026 | 1.022 | -2.2 | 0.4 | -0.1 | 2.2 | 0.4 | 0.1 |
| Edamame | Edamame | R2 | 2 | 2 | 2 | 0 | 0.826 | 0.676 | 0.799 | 0.760 | -18.1 | -3.2 | -7.9 | 18.1 | 3.2 | 7.9 |
| Frankfurter_Sandwich | Frankfurter_Sandwich | R0 | 4 | 2 | 2 | 0 | 0.555 | 0.500 | 0.542 | 0.500 | -9.9 | -2.3 | -9.9 | 9.9 | 2.3 | 9.9 |
| French_Fry | French_Fry | R0 | 1 | 0 | 0 | 1 |  |  |  |  |  |  |  |  |  |  |
| French_toast | French_toast | R0 | 4 | 4 | 4 | 0 | 0.452 | 0.433 | 0.450 | 0.433 | -4.2 | -0.4 | -4.2 | 14.2 | 14.6 | 14.2 |
| Fried mushrooms | Fried mushrooms | R0 | 4 | 4 | 4 | 0 | 0.833 | 0.296 | 0.757 | 0.296 | -64.5 | -9.1 | -64.5 | 64.5 | 9.4 | 64.5 |
| Green_Bean | Green_Bean | R2 | 3 | 3 | 3 | 0 | 0.920 | 0.528 | 0.932 | 0.900 | -42.6 | 1.2 | -2.3 | 42.2 | 27.1 | 25.8 |
| Gyoza | Gyoza | R0 | 4 | 3 | 3 | 0 | 0.698 | 0.800 | 0.711 | 0.800 | 14.6 | 1.8 | 14.6 | 11.4 | 5.2 | 11.4 |
| Nutrition bars | Cereal bars+Nutrition bars | R0 | 1 | 1 | 0 | 1 |  |  |  |  |  |  |  |  |  |  |
| Peach | Peach | R2 | 2 | 2 | 2 | 0 | 0.942 | 1.000 | 0.951 | 0.965 | 6.1 | 0.9 | 2.4 | 6.1 | 0.9 | 2.4 |
| Peanut butter and jelly sandwiches | Peanut butter and jelly sandwiches+Sandwich | R0 | 5 | 5 | 5 | 0 | 0.368 | 0.500 | 0.376 | 0.500 | 35.9 | 2.1 | 35.9 | 32.6 | 5.0 | 32.6 |
| Quesadilla | Quesadilla | R0 | 5 | 5 | 5 | 0 | 0.805 | 0.600 | 0.789 | 0.600 | -25.5 | -2.0 | -25.5 | 23.5 | 3.2 | 23.5 |
| Quickbread | Quickbread | R0 | 4 | 4 | 4 | 0 | 0.532 | 0.610 | 0.538 | 0.610 | 14.7 | 1.2 | 14.7 | 11.2 | 6.6 | 11.2 |
| Sandwich | Peanut butter and jelly sandwiches+Sandwich | R0 | 4 | 4 | 4 | 0 | 0.404 | 0.500 | 0.412 | 0.500 | 23.7 | 1.9 | 23.7 | 39.6 | 42.5 | 39.6 |
| Sushi | Sushi | R0 | 6 | 6 | 6 | 0 | 0.870 | 0.950 | 0.874 | 0.950 | 9.2 | 0.5 | 9.2 | 8.0 | 3.7 | 8.0 |
| Taco | Taco | R0 | 4 | 4 | 4 | 0 | 0.741 | 0.800 | 0.746 | 0.800 | 8.0 | 0.7 | 8.0 | 12.3 | 17.5 | 12.3 |
| Tortilla_Chips | Tortilla_Chips | R0 | 4 | 4 | 4 | 0 | 0.645 | 0.110 | 0.543 | 0.110 | -83.0 | -15.9 | -83.0 | 82.8 | 40.8 | 82.8 |

### 9.4 Expectations against results

Copied from the `expectations` blocks of `results/par_kcal/heldout2/endpoints.json` (the bands of A5 item 6) and `results/par_kcal/heldout2/loo/endpoints.json` (the bands of A5.2 point 4); the bands were written before any value of the 102 objects was read. "Inside" and "outside" are the files' own `holds` (true and false), "does not apply" is `applies` false and "no value" is a null value. The remark of A5.2 (ii) on Q1 is not in a block of a file: its row compares the word printed in the file with the expectation of the note. Values are printed as the tables above print them. This table is composed from the two files:

| note | what | band | value | cell | inside or outside |
|---|---|---|---|---|---|
| A5 item 6 | counts: objects in a category with a row (R12 or R2) | most of the 102 objects | 22 | 102 objects | outside |
| A5 item 6 | Q1: F2, median APE of the mass | 5 to 9 | 8.2 | n 21, 8 fam | inside |
| A5 item 6 | Q1: S on the same objects | 9 to 14 | 12.3 | n 21, 8 fam | inside |
| A5 item 6 | Q1: paired difference F2 minus S | BETTER if at least 12 families | NO RESOLVABLE DIFFERENCE | 8 fam | does not apply |
| A5.2 (ii) | Q1: paired difference F2 minus S | no resolvable word with 8 families | NO RESOLVABLE DIFFERENCE | 8 fam | inside |
| A5 item 6 | Q2: F1, median APE of the mass | 5 to 9 | no value | 0 objects | no value |
| A5 item 6 | Q2: F1 minus S | BETTER | no word | 0 objects | no value |
| A5 item 6 | Q3: F2, share inside the 80 % mass range | 68 to 82 % | 69.1 % | n 97, 23 fam | inside |
| A5 item 6 | NEW FOOD: S on the R0 objects | 8 to 14 if at least 10 objects | 18.8 | n 76, 16 fam | outside |
| A5.2 point 4 | Q2x: S on the objects of Q2x | 10 to 18 | 17.7 | n 96, 23 fam | inside |
| A5.2 point 4 | Q2x: L, median APE of the mass | 5 to 10 | 9.6 | n 96, 23 fam | inside |
| A5.2 point 4 | Q2x: L minus S | BETTER if at least 12 families | BETTER | 23 fam | inside |
| A5.2 point 4 | Q2x: coverage of the 80 % range of L | 65 to 82 % | 67.7 % | n 96, 23 fam | inside |

### 9.5 The planner's reading

The block below is the file `/home/nate/data/foodseg_par/coord/kcal_section9_reading.md`, inserted byte for byte (sha256 `28079fd249bc4648801b1b4981d338c623167951b4e5f018ffa972880a607f7b`; the document check compares the inserted block with the file).

**The planner's reading (written 2026-12-06 21:25 CST, after the run, from the output files; the numbers are those of the tables above).**

1. *What kind of evidence this is.* One run of frozen code on 102 pool objects that this track had never read, with the endpoints, the population rules and the expectations written down and logged before the reading (A5, A5.1, A5.2), the list of objects committed beforehand, and the outputs committed as they came. Nothing of versions 1 and 2 was changed before or after. The run was started on the owner's delegation of the decision ("do wha tever you think will improve the pipeline", `GO.txt`). Its second endpoint, Q2x, was added after a census by name had shown that the endpoint Q2 of A5 would be empty; the census read no weight, volume or flag.

2. *A food that has measured objects.* A density row built by the frozen recipe from the other pool objects of the same food halves the mass error at true volume: 9.6 against 17.7 for the shipped rule on 96 objects in 23 families, word BETTER, with the interval of the difference well away from zero. This is the held-out confirmation of the claim of sections 2 and 7, which until now rested on cross-validation inside the development objects (6.4 against 11.3 there). The level is higher here on both sides: these foods are harder for the shipped rule, and their rows come from few objects (at most six other objects of the category). The gain sits in the piece-type foods (7.7 against 17.7 on 60 objects in 15 families); the other kinds have too few families for a word.

3. *Version 2 as frozen.* On the 21 objects whose category has a row in version 2 it has 8.2 against 12.3 for the shipped rule, and the word is NO RESOLVABLE DIFFERENCE: eight families and rows built from one or three objects cannot carry more. Version 2 as a table is therefore neither confirmed nor refuted by this run; what is confirmed is the recipe that built it.

4. *A food without any measured object.* The shipped rule has 18.8 on the 76 objects of the 20 categories without a row, against the 8.4 of the first held-out scoring (section 5) and the planner's expectation of 8 to 14. The error of the shipped rule depends strongly on the food: the first held-out groups were foods chosen as single easy items, these are mostly composite and piece-type foods (sandwiches, sushi, tacos, bars, nuggets). The figure "about 10 % on new foods" of section 5 does not carry over to such foods and must not be quoted for them.

5. *The ranges.* The stated 80 % mass ranges cover 69 % (version 2) and 68 % (the leave-one-out row) of the objects. Both intervals reach 80 % only at their upper end. The half-widths, fitted on the 243 development objects, are too narrow for new objects. Nothing is changed here; a table built from now on needs wider ranges, and that recalibration will be labelled as made after this look.

6. *What it means for the pipeline.* (i) A density table with a measured row for every food of the pool (the frozen recipe on all 345 objects) is justified by a clean test of its recipe; no pool object is left to test that table itself, and the figure that stands for it is Q2x: about 10 % mass error at the true volume and the true name for a new object of a food in the table, about 18 % without a row for foods of this kind. (ii) At pipeline level the gain is bounded by the name: on validation plates the pipeline's name reaches the row of the true food for about a quarter of the items (stage K10n). MAIN's sealed evaluation carries the two descriptive lines named in A5.2 and can show both effects.

7. *Limits.* The leave-one-out figure is cross-fitted inside the 102 objects; objects of one category that resemble each other closely make it optimistic for a food whose new object differs more. True volume and true name are used throughout. The kinds pile, single and solid have 2 or 3 families each.

### 9.6 What was not done and what follows

No version was changed: versions 1 and 2 stay frozen as at the freeze commits `56eeedee718c75472399f06c924d99bd8ba6fe8d` and `c0c9754d0bbbba63eee680f52e3b3df6e7d42d12`, nothing was scored again on these objects (A5 item 8), and both freeze files verify after the run (subsection 9.1). The table that the same recipe gives from all 345 pool objects is the full table of the pack of `results/par_kcal/lines/`; it is labelled as fitted on every pool object (A5.2 "After the run"; `results/par_kcal/lines/README.md`, section 8), no pool object is left to test it, and the figure that stands for it is Q2x. The planner's reading (subsection 9.5, point 5) records the stated 80 % mass ranges as too narrow for new objects; no range was changed here, and a later recalibration is to be labelled as made after this look (subsection 9.5, point 5; A5 item 8). MAIN's sealed evaluation carries the two descriptive lines named in A5.2 before the reading, version 2 as frozen with version 1 next to it and the leave-one-out table of the item's object; no other density function of this track is offered for the sealed rows. This section, `k9_doccheck.py` and `doccheck.txt` are the only files of the commit that adds them.

**Correction to the planner's reading above, point 4 (planner, 2026-12-06 21:53 CST, clock read).** The words "on the 76 objects of the 20 categories without a row" should read "on the 76 mass-ok objects of the categories without a row; they lie in 19 of those 20 categories, because the single French_Fry object is not mass-ok". The figure 18.8 [11.4, 26.8] is that of the 76 mass-ok objects, as the tables of this section give it; on all 80 weighed objects of the 20 categories the shipped rule has 19.4 [11.9, 28.0]. The slip was found by the worker who wrote this section; the reading is left as it was inserted.
