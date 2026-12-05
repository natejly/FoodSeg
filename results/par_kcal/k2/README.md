# Stage K2: the kcal-per-100-g lookup alone (track PAR/kcal, worker K2, 2026-12-05)

Measurement only. Nothing here changes the frozen configuration, the shipped pipeline or `docs/KCAL_STAGE.md`. The stage measures how far three declared lookups of kcal per 100 g for a food NAME are from the object's own value, on the development universe of amendment A1 (section 0.7 and amendment A2 of the stage document).

**The truth is the object's own FNDDS 2019-2020 code, the dataset's own table and the table that E1 and E2 consult, so every figure is agreement with that table, not accuracy.**

## 1. What was run

- **Universe.** The objects of `par_kcal_truth.load_universe()` (the only reader of the pool; the 11 TEST categories and the held-out meshes are removed while reading): 184 objects in 37 families (one name per family). 166 are primary (`mass_suspect` false, 36 families); 18 are suspect and form a second line. Two primary objects have no kcal value and are left out of every cell, so the primary cells hold 164 objects and the second line holds 182.
- **Truth.** The object's own kcal per 100 g, 100 x sheet kcal / sheet weight (column `kcal100_own` of the K0a rows). It lies within 1 % of the kcal per 100 g of the object's own FNDDS code for 175 of the 181 objects that have both, so the truth is the table's value to within rounding.
- **E0**, the shipped lookup: `nutrition.local_per100g(name)` with the frozen settings (local table first, then FNDDS at matching level L1b), the call that `foodscan.main._price` makes. A name with no row would get the flagged generic median; no development name needs it.
- **E1**, FNDDS only: `nutrition.fndds_per100g(name)`, the same matcher with the local table skipped. It is an existing frozen function called with its normal arguments; no file of the frozen code or of `data/` was touched.
- **E2**, the median kcal per 100 g of the matcher's own five best FNDDS rows: `nutrition.fndds_ranked(name, 5)`. The matcher exposes this ranked list already, so E2 is built without new matching code. Five names have fewer than five candidate rows (croissant, falafel, kiwi, melons, pasta mixed dishes); their median runs over the rows that exist.
- **O**, a reference and not a candidate: the median own value of the family, in sample. It is the best a rule can hold per family when it sees the name and nothing else.
- **Scoring.** APE = 100 |lookup / own value - 1| per object; medians, mean, 90th percentile, median signed error; 95 % percentile bootstrap over whole families, 10000 resamples, `numpy.random.default_rng(20261205)`. Every lookup of a cell and both arms of every paired line use the same family draws. A paired cell with fewer than 5 families prints no word (its interval is not meaningful).
- **Classes.** For every (lookup, family) whose lookup value is more than 10 % from the family's own value (median of the primary objects' own values), the class was assigned by reading the matched description and the descriptions of the objects' own codes. The reading rule is in the module (`CLASS_READ`), one reason per pair is in `classes.csv`, and the run refuses to finish the class table if a flagged pair has no reading.
- **Files** (this folder): `pred.csv` (object x lookup), `names.csv` (one row per name and lookup: matched row, codes, macronutrients, the own codes), `per_family.csv`, `tables.md`, `tables.json`, `classes.csv`, `between_tables.csv`, `atwater.csv`, `selection.json`, `gates.json`, `indep_check.txt`, `pytest_k2.txt`, `doccheck.txt`.
- **Re-run** (python only through the wrapper `/home/nate/data/foodseg_par/kcal/run_py.sh`): `mod par_kcal_e100 run --a2-commit <hash>` (about 2 minutes), then `scripti results/par_kcal/scripts/k2_indep.py`, `pytest pipeline/tests/test_par_kcal_e100.py`, `scripti results/par_kcal/scripts/k2_doccheck.py`.

## 2. Gates

- Amendment A2 was in the document before anything was scored: the heading count is 1 in `docs/KCAL_STAGE.md`; the commit that appended it, seen before scoring, is `1a4715ab2e836a1998425fbc0ebc1f60177a6c62` (`gates.json`).
- **E0 identity with K0a: pass.** 184 objects compared with the K0a rows: 0 mismatches in kcal, protein, carbohydrate and fat per 100 g, matched description, food code, table, the object's own value and its own-code value (exact equality).
- E1 equals the top row of the matcher's ranked list for all 37 names; E1 equals E0 for the 26 names whose E0 row already comes from FNDDS. 11 names have a local-table row; 0 names fall to the generic median.
- Frozen settings: matching level L1b; no endpoint variable set; the kcal fallback cache path does not exist; the four frozen data files match their hashes; the foodscan fingerprint matches (`gates.json`).
- **Independent check** (`k2_indep.py`, standard library only; it recomputes every point statistic of `tables.json` from `pred.csv`, the classes, the between-table values, the Atwater column, the selection, and compares each matched row with the two nutrition tables read as plain csv): 7686 checks, 0 mismatches (`indep_check.txt`). Bootstrap intervals are not recomputed there; the paired intervals are checked against a brute-force bootstrap in the unit tests, and the single-cell intervals use the bootstrap of K0a (tested there).
- **Tests:** 26 passed (`pytest_k2.txt`).
- **TEST discipline.** Lookups were run on the 37 development names only; `lookup` refuses a TEST category name before it touches a table; `doccheck.txt` scans this README and the name columns of the result files for the raw TEST category names.

## 3. Main tables (copied from `tables.md`)

All rows below are lines of `tables.md`. T1, all objects, primary line (164 objects, 36 families), then the paired lines against E0:

| subset | lookup | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|---|
| all objects | E0 | 164 | 36 | 8.2 [3.2, 12.8] | 11.0 [7.2, 15.3] | 24.8 [18.3, 48.5] | 0.0 [-8.2, 0.0] |
| all objects | E1 | 164 | 36 | 2.4 [0.0, 8.1] | 12.8 [6.1, 21.0] | 47.4 [19.5, 76.8] | 0.0 [0.0, 0.0] |
| all objects | E2 | 164 | 36 | 14.5 [6.2, 23.7] | 26.0 [15.9, 38.2] | 66.0 [35.5, 145.9] | 1.0 [0.0, 6.2] |
| all objects | O | 164 | 36 | 0.0 [0.0, 0.0] | 3.5 [1.9, 5.4] | 10.4 [5.4, 16.3] | 0.0 [0.0, 0.0] |

| subset | pair | n obj | n fam | n same value | difference of the medians, points [95% CI] | median of per-object APE differences, points [95% CI] | word |
|---|---|---|---|---|---|---|---|
| all objects | E1 minus E0 | 164 | 36 | 116 | -5.85 [-10.00, -0.20] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE |
| all objects | E2 minus E0 | 164 | 36 | 22 | 6.22 [-1.37, 15.44] | 0.74 [0.00, 7.81] | NO RESOLVABLE DIFFERENCE |

Second line (primary and suspect objects together, 182 objects, 37 families):

| subset | lookup | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|---|
| all objects | E0 | 182 | 37 | 7.0 [2.3, 11.5] | 10.3 [6.6, 14.5] | 24.6 [14.8, 48.5] | 0.0 [-8.2, 0.0] |
| all objects | E1 | 182 | 37 | 1.2 [0.0, 7.0] | 11.8 [5.5, 19.7] | 44.7 [18.8, 76.8] | 0.0 [0.0, 0.0] |
| all objects | E2 | 182 | 37 | 13.6 [5.1, 23.7] | 25.2 [15.5, 36.7] | 66.0 [35.5, 145.9] | 1.0 [0.0, 6.2] |

T2, by the source of the E0 row (primary line). The 112 objects whose E0 row already comes from FNDDS have the same value under E1 by construction (the paired line shows n same value = 112):

| subset | lookup | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|---|
| E0 row from the FNDDS | E0 | 112 | 25 | 5.1 [0.0, 11.5] | 10.9 [5.8, 17.2] | 27.0 [18.8, 53.5] | 0.0 [0.0, 0.0] |
| E0 row from the FNDDS | E1 | 112 | 25 | 5.1 [0.0, 11.5] | 10.9 [5.8, 17.2] | 27.0 [18.8, 53.5] | 0.0 [0.0, 0.0] |
| E0 row from the FNDDS | E2 | 112 | 25 | 10.8 [3.4, 17.6] | 17.5 [9.4, 29.7] | 35.6 [23.0, 145.9] | 0.0 [-5.1, 1.4] |
| E0 row from the local table | E0 | 52 | 11 | 10.0 [4.7, 14.8] | 11.1 [6.8, 15.5] | 20.5 [12.8, 24.8] | -9.3 [-14.8, -3.3] |
| E0 row from the local table | E1 | 52 | 11 | 0.0 [0.0, 44.7] | 17.0 [0.8, 39.1] | 76.8 [0.0, 78.1] | 0.0 [-2.6, 0.0] |
| E0 row from the local table | E2 | 52 | 11 | 31.4 [5.1, 66.0] | 44.1 [21.1, 70.8] | 85.2 [57.0, 150.0] | 7.4 [0.0, 66.0] |

| subset | pair | n obj | n fam | n same value | difference of the medians, points [95% CI] | median of per-object APE differences, points [95% CI] | word |
|---|---|---|---|---|---|---|---|
| E0 row from the FNDDS | E1 minus E0 | 112 | 25 | 112 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE |
| E0 row from the local table | E1 minus E0 | 52 | 11 | 4 | -10.00 [-13.96, 31.75] | -6.47 [-12.82, 31.58] | NO RESOLVABLE DIFFERENCE |
| E0 row from the local table | E2 minus E0 | 52 | 11 | 0 | 21.39 [-6.64, 57.73] | 6.95 [-2.92, 58.54] | NO RESOLVABLE DIFFERENCE |

T3, by FNDDS food group of the object's own code (fruits and vegetables, where the local rows sit; the other groups are in `tables.md`):

| subset | lookup | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|---|
| own food group 6 (fruits) | E0 | 30 | 6 | 8.2 [0.0, 14.8] | 7.2 [3.6, 10.8] | 14.8 [8.2, 14.8] | -6.8 [-14.8, 0.0] |
| own food group 6 (fruits) | E1 | 30 | 6 | 0.0 [0.0, 0.0] | 1.4 [0.0, 4.0] | 5.3 [0.0, 5.3] | 0.0 [0.0, 0.0] |
| own food group 7 (vegetables) | E0 | 21 | 5 | 10.0 [0.0, 13.2] | 8.3 [2.8, 12.4] | 13.2 [10.0, 13.2] | -10.0 [-12.8, 13.2] |
| own food group 7 (vegetables) | E1 | 21 | 5 | 0.0 [0.0, 44.7] | 6.6 [0.0, 24.3] | 44.7 [0.0, 44.7] | 0.0 [0.0, 44.7] |

T4, EASY-DEV categories and MAIN's EASY-DEV objects against the rest (primary line):

| subset | lookup | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|---|
| EASY-DEV categories | E0 | 51 | 12 | 5.3 [0.0, 12.8] | 6.8 [3.6, 9.8] | 14.8 [10.0, 14.8] | -4.7 [-12.8, 0.0] |
| EASY-DEV categories | E1 | 51 | 12 | 0.0 [0.0, 2.6] | 3.8 [0.2, 10.0] | 5.3 [0.0, 44.7] | 0.0 [0.0, 0.0] |
| EASY-DEV categories | E2 | 51 | 12 | 6.2 [0.4, 58.5] | 31.3 [9.6, 60.0] | 85.2 [23.7, 150.0] | 6.2 [0.4, 58.5] |
| MAIN's EASY-DEV objects | E0 | 23 | 11 | 8.6 [2.8, 12.8] | 7.5 [4.4, 10.4] | 13.2 [9.2, 14.8] | -5.3 [-11.4, 0.0] |
| MAIN's EASY-DEV objects | E1 | 23 | 11 | 0.0 [0.0, 2.8] | 4.7 [0.0, 13.7] | 5.3 [0.0, 44.7] | 0.0 [0.0, 0.0] |
| MAIN's EASY-DEV objects | E2 | 23 | 11 | 6.9 [4.1, 85.2] | 34.7 [6.5, 72.7] | 137.0 [8.6, 150.0] | 6.9 [4.1, 85.2] |
| categories that are not EASY-DEV | E0 | 113 | 24 | 8.2 [2.1, 18.8] | 12.8 [7.6, 18.9] | 27.0 [20.5, 53.5] | 0.0 [-8.2, 0.0] |
| categories that are not EASY-DEV | E1 | 113 | 24 | 7.1 [1.1, 18.8] | 16.9 [7.9, 27.8] | 55.9 [21.5, 78.0] | 0.0 [-5.2, 0.0] |

| subset | pair | n obj | n fam | n same value | difference of the medians, points [95% CI] | median of per-object APE differences, points [95% CI] | word |
|---|---|---|---|---|---|---|---|
| EASY-DEV categories | E1 minus E0 | 51 | 12 | 20 | -5.26 [-12.82, 0.00] | 0.00 [-12.82, 0.00] | NO RESOLVABLE DIFFERENCE |
| MAIN's EASY-DEV objects | E1 minus E0 | 23 | 11 | 6 | -8.57 [-12.82, -0.73] | -4.69 [-11.41, 0.00] | BETTER |
| categories that are not EASY-DEV | E1 minus E0 | 113 | 24 | 96 | -1.18 [-6.62, 1.49] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE |

Paired lines in T1 to T4 of this file: 30 in 15 cells: 24 NO RESOLVABLE DIFFERENCE, 1 BETTER, 1 WORSE, 0 DISAGREE, 4 NOT ASSESSED. (The BETTER is E1 on MAIN's EASY-DEV objects, above; the WORSE is E2 on own food group 2, meat, poultry, fish; the four NOT ASSESSED lines are cells with fewer than 5 families.)

## 4. Error classes

Families whose lookup is more than 10 % from the family's own value, by class (T6 of `tables.md`; classes a to e as declared in section 0.7 and amendment A2, f added for E2 only):

| lookup | class | families | objects |
|---|---|---|---|
| E0 | all families over 10 % | 11 | 59 |
| E0 | c: same food, another preparation state or variant that the name does not fix | 5 | 27 |
| E0 | d: same food and state, other table (local row against FNDDS) | 3 | 20 |
| E0 | e: the object's own code is itself a composite or unusual choice (sauce, filling, restaurant or frozen setting) | 3 | 12 |
| E1 | all families over 10 % | 9 | 47 |
| E1 | b: another food's row | 2 | 10 |
| E1 | c: same food, another preparation state or variant that the name does not fix | 5 | 27 |
| E1 | e: the object's own code is itself a composite or unusual choice (sauce, filling, restaurant or frozen setting) | 2 | 10 |
| E2 | all families over 10 % | 18 | 82 |
| E2 | b: another food's row | 2 | 10 |
| E2 | c: same food, another preparation state or variant that the name does not fix | 4 | 21 |
| E2 | e: the object's own code is itself a composite or unusual choice (sauce, filling, restaurant or frozen setting) | 1 | 5 |
| E2 | f: E2 only: the median of the five rows is moved by neighbouring rows (other states or other foods) | 11 | 46 |

Class a (no row) is empty for all three lookups; E0 has no class b either. Reading rule: b = the matched row names a different food or dish; c = the same food as a plain state or variant change (raw or cooked, frosted or not, egg white or whole egg, a named variety); d = the same food and state, the local table against FNDDS; e = the own codes carry a sauce, a filling or a restaurant or frozen setting that a bare name cannot see; f = the top row is right or within 10 % but the median of the five rows is not. One reader assigned the classes; the borderline readings are Cake and Omelet (variant, c, rather than another food, b). One pair lies exactly on the line and is not counted as above it: E0 for Tomato_slice, 18 against 20 (T6 of `tables.md`).

The worst families under E0 (T5 of `tables.md`, primary objects, own value = the family's median own value; the full table has all 36 families):

| family | n obj | E0 table | own value | E0 | E1 | E2 | APE E0 | APE E1 | APE E2 |
|---|---|---|---|---|---|---|---|---|---|
| Omelet | 7 | fndds | 185.0 | 86.0 | 86.0 | 107.0 | 53.5 | 53.5 | 42.2 |
| Meatloaf | 5 | fndds | 159.0 | 202.0 | 202.0 | 199.0 | 27.0 | 27.0 | 25.2 |
| Salmon_Grill | 8 | local | 266.5 | 206.0 | 60.0 | 188.0 | 22.7 | 77.5 | 29.5 |
| Cinnamon_Roll | 6 | fndds | 372.0 | 452.0 | 452.0 | 315.0 | 21.5 | 21.5 | 15.3 |
| Pancake | 5 | fndds | 233.0 | 282.0 | 282.0 | 241.0 | 21.0 | 21.0 | 3.4 |
| Cake | 4 | fndds | 352.0 | 286.0 | 286.0 | 290.0 | 18.8 | 18.8 | 17.6 |
| Pasta_mixed_dishes | 2 | local | 191.0 | 158.0 | 85.0 | 83.0 | 17.3 | 55.5 | 56.5 |
| Apple | 5 | local | 61.0 | 52.0 | 61.0 | 113.0 | 14.8 | 0.0 | 85.2 |
| Sweet Potato | 3 | local | 76.0 | 86.0 | 110.0 | 110.0 | 13.2 | 44.7 | 44.7 |
| Broccoli | 7 | local | 39.0 | 34.0 | 39.0 | 41.0 | 12.8 | 0.0 | 5.1 |
| Breaded_Fish | 7 | fndds | 269.0 | 238.0 | 238.0 | 217.0 | 11.5 | 11.5 | 19.3 |

What the worst rows are, read from `classes.csv`: Omelet is an egg-white omelet row matched for the name (86.0 against whole-egg omelet codes around 185.0) and is the same under E0 and E1. Meatloaf and Pancake are matched to the generic row while the objects' own codes are a sauced meat loaf (three of five objects) and frozen or restaurant pancakes. Salmon_Grill under E0 is the local row for cooked Atlantic farmed salmon (206.0) against FNDDS salmon (274.0 not otherwise specified, 259.0 grilled), and under E1 it is "Lomi salmon" (60.0), a salmon dish. Pasta_mixed_dishes under E1 is a potato row (85.0) for a pasta name; its own codes are pasta with a sauce from a restaurant. Apple and Broccoli under E0 are the local rows (52.0 and 34.0) against the same food and state in FNDDS (61.0 and 39.0).

## 5. Between-table disagreement (T7 of `tables.md`; measured, not a candidate)

For the 11 names that have a local-table row, ln(local value / FNDDS top match of the same name) and ln(local value / the family's own code). Per name:

| name | local row | local kcal/100 g | FNDDS top match | FNDDS kcal/100 g | own code kcal/100 g (family median) | ln(local / FNDDS top) | ln(local / own code) |
|---|---|---|---|---|---|---|---|
| apple | apple | 52.0 | Apple, raw | 61.0 | 61.0 | -0.160 | -0.160 |
| banana | banana | 89.0 | Banana, raw | 97.0 | 97.0 | -0.086 | -0.086 |
| broccoli | broccoli | 34.0 | Broccoli, raw | 39.0 | 39.0 | -0.137 | -0.137 |
| carrot | carrot | 41.0 | Carrots, raw | 41.0 | 41.0 | 0.000 | 0.000 |
| kiwi | kiwi | 61.0 | Kiwi fruit, raw | 64.0 | 64.0 | -0.048 | -0.048 |
| pasta mixed dishes | pasta | 158.0 | Potato only from Puerto Rican mixed dishes, gravy and other components reported separately | 85.0 | 191.0 | 0.620 | -0.190 |
| salmon grill | salmon | 206.0 | Lomi salmon | 60.0 | 266.5 | 1.234 | -0.257 |
| strawberry | strawberry | 32.0 | Strawberries, raw | 35.0 | 35.0 | -0.090 | -0.090 |
| sweet potato | sweet potato | 86.0 | Sweet potato, NFS | 110.0 | 76.0 | -0.246 | 0.124 |
| tomato slice | tomato | 18.0 | Tomatoes, raw | 20.0 | 20.0 | -0.105 | -0.105 |
| yeast bread | bread | 265.0 | Bread, white | 267.0 | 259.0 | -0.008 | 0.023 |

| series | n names | n below 0 | median | median absolute value | standard deviation | mean |
|---|---|---|---|---|---|---|
| ln(local / FNDDS top match of the same name) | 11 | 8 | -0.086 | 0.105 | 0.442 | 0.089 |
| ln(local / family's own code) | 11 | 8 | -0.090 | 0.105 | 0.106 | -0.084 |
| ln(local / FNDDS top match), only names whose top match is the same food (E1 class b left out) | 9 | 8 | -0.090 | 0.090 | 0.077 | -0.098 |

The spread against the family's own code (standard deviation 0.106 on the log scale, median -0.090) is the between-table uncertainty of kcal per 100 g for a correctly named simple food; the standard deviation against the FNDDS top match (0.442) is inflated by the two names whose top match is another food (salmon grill, pasta mixed dishes), and the same-food series gives 0.077. The local value is below the FNDDS value for 8 of the 11 names (8 of the 9 in the same-food series).

## 6. Atwater check of the matched rows (T8 of `tables.md`)

4 x protein + 4 x carbohydrate + 9 x fat against the row's kcal:

| table | n rows | rows with the sum above kcal | median absolute difference (%) | largest absolute difference (%) | row of the largest | median signed difference (%) |
|---|---|---|---|---|---|---|
| FNDDS (rows matched by E0 or E1) | 37 | 20 | 0.95 | 16.31 | 75109600: Corn, raw | 0.12 |
| FNDDS (rows in the E2 lists) | 168 | 100 | 1.09 | 19.97 | 75117010: Onions, green, raw | 0.19 |
| FNDDS (own codes of the objects, the truth side) | 79 | 41 | 0.81 | 15.99 | 75216111: Corn, fresh, cooked, no added fat | 0.03 |
| local table (rows matched by E0) | 11 | 8 | 10.89 | 21.09 | broccoli: broccoli | 10.89 |

FNDDS rows follow the 4-4-9 arithmetic to about 1 % at the median, with the sum above the row's kcal for about half of the rows. The local rows do not: the sum is above the row's kcal for 8 of the 11 rows (median signed difference 10.89, largest 21.09 for broccoli). The three rows whose sum is below their kcal are pasta, salmon and bread (`atwater.csv`); the other eight are fruits, vegetables and sweet potato. So the local fruit and vegetable rows carry energies well below the macronutrient arithmetic that FNDDS follows. That is consistent with energies computed with specific Atwater factors (the rows name "USDA FDC SR Legacy" as their source); it was not checked against the sources.

## 7. Selection (A2, applied mechanically on all primary objects)

E0 stays: against E0, E1 reads NO RESOLVABLE DIFFERENCE and E2 reads NO RESOLVABLE DIFFERENCE on all primary objects (164 objects, 36 families). The truth uses the same table that E1 and E2 consult (the object's own FNDDS 2019-2020 code), so a win would have been agreement with that table, not accuracy. (`selection.json`: `selected` = E0.)

Why E1 cannot win on that cell, stated plainly: the difference of the medians is -5.85 with an interval below 0 ([-10.00, -0.20]), but the median of the per-object differences is 0.00, because 116 of the 164 objects have the same value under E1 and E0 (their E0 row is already the FNDDS row). The declared criterion needs that median to be negative, so it cannot fire for a candidate that leaves more than half of the objects unchanged. The cells by E0 source and the EASY-DEV cells (section 3, tables T2 and T4) show where E1 differs; they are post-hoc subsets, several looks, and do not enter the selection. One of them, MAIN's EASY-DEV objects (23 objects, 11 families), reads BETTER for E1.

## 8. Reading in plain words

- **Size of the error.** The shipped lookup is 8.2 % from the object's own value at the median (3.2 to 12.8 over families), 11.0 % on average and 24.8 % at the 90th percentile. 11 of the 36 families (59 of the 164 objects) are more than 10 % off. A single number per family (O, in sample) would leave a mean error of 3.5 % and a 90th percentile of 10.4 %, so most of the shipped error is not the spread of the own codes inside a family.
- **The local table against FNDDS.** The 52 objects whose name hits a local row have a median error of 10.0 % and a median signed error of -9.3 % (interval -14.8 to -3.3): the local rows sit about 9 % low. The 112 objects priced from FNDDS have a median error of 5.1 % and a median signed error of 0.0. For the 11 names with a local row, the local value is below the FNDDS top match for 8 and the median log ratio against the family's own code is -0.090. The Atwater check points to the reason: the local fruit and vegetable rows sit below the macronutrient arithmetic that FNDDS follows (8 of the 11 local rows have the 4-4-9 sum above their kcal). Three of the 11 over-10 % families under E0 are this class (Apple, Broccoli, Salmon_Grill: 20 of the 59 objects).
- **A wrong row.** Under E0 no family has another food's row, and no name falls to the generic median. E1 creates two such families, Salmon_Grill ("Lomi salmon") and Pasta_mixed_dishes (a potato row), because for those names the matcher's top row is a different food while the local row was the right food (22.7 % and 17.3 % off under E0); E2 inherits both and adds 11 families where the top row is right or close and the median of the five rows is pulled away by the neighbouring rows (apple, banana, carrot, tomato, tofu and others). E2 is the worst lookup in the point estimates (median 14.5 against 8.2, mean 26.0 against 11.0) and its paired line against E0 reads NO RESOLVABLE DIFFERENCE on all primary objects.
- **A preparation state or variant that a name cannot tell.** Under E0, class c is 5 families (27 objects: fried against not otherwise specified fish, a cream cake against other cakes, a frosted bun, an egg-white omelet row, raw against boiled sweet potato) and class e is 3 families (12 objects: sauced meat loaf, frozen or restaurant pancakes, pasta dishes with a sauce). These are errors of the name, not of the table: no table swap removes them, and E1 keeps all 5 of class c and 2 of the 3 of class e (the third, Pasta_mixed_dishes, becomes a class b error under E1).
- **What would change for the single easy foods.** E1 gives the family's own value for 7 of the 11 names with a local row, is closer than E0 for 6, equal for 1 and further for 4 (T7 of `tables.md`). On MAIN's EASY-DEV objects the median error falls from 8.6 to 0.0 (E1 minus E0 -8.57 [-12.82, -0.73], per-object median -4.69: BETTER); on the 12 EASY-DEV categories from 5.3 to 0.0 (no resolvable difference); on the other categories 8.2 against 7.1 with 96 of 113 objects unchanged. The price is three names where E1 is much further than E0 (Salmon_Grill, Pasta_mixed_dishes, Sweet Potato), which is why E1's mean (12.8) and 90th percentile (47.4) are worse than E0's (11.0, 24.8) although its median is lower (2.4 against 8.2).

## 9. Decisions for the planner (not taken here)

1. Keep E0, or use FNDDS rows (E1) for the names that have a local row? For E1: 7 of the 11 local names land on the dataset's own value, the local table is low by an energy convention, MAIN's EASY-DEV objects read BETTER. Against: the declared criterion does not fire on the universe, E1 turns three names from moderate into large errors, and the truth is FNDDS, so E1 is favoured by construction; a hand-made exception for the three bad names would be a rule fitted on these development names.
2. E2 has no resolvable gain in any assessed cell and is worse in its point estimates on all primary objects (median 14.5 against 8.2): drop it from the list.
3. Among the 59 objects over 10 % under E0, the name-bound classes c and e (27 and 12 objects) outnumber the table class d (20 objects); the worst families (omelet, meat loaf, pancake, cake, cinnamon roll, fish) are matcher or state choices, not table values. A lookup that sees the preparation state would be needed; that is outside this stage.

## 10. What is not verified

- Which table is closer to the real energy of a real food. The truth is FNDDS, so agreement with FNDDS says nothing about whether the local rows (SR Legacy values) or the FNDDS rows are nearer to an apple on a plate. The Atwater explanation of the gap is an inference from the arithmetic of the rows; the sources were not opened (no network).
- Whether the local table's rows were chosen with MetaFood3D categories in view, as the density table partly was (`docs/DENSITY_AGENT.md`, section 0.6). If they were, E0 is favoured. Not checked.
- The class readings are one reader's; two borderline readings are named in section 4. The classes were assigned after the tables were seen.
- The intervals rest on 36 families. Cells with fewer than 5 families carry no word, the subset cells (source, food group, EASY-DEV) are post-hoc, and there are 48 paired lines in `tables.json` without a multiplicity correction; the one BETTER and the one WORSE are among them.
- E2 runs over fewer than five rows for five names. Two primary objects have no kcal value and one object's own code is absent from the FNDDS table (its own value comes from the sheet).
- No TEST data was used and the held-out scoring of section 0.8 was not run; a name-only lookup has no fitted constant, so nothing here was tuned.
