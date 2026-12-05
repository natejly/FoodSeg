# K0b: mass and kcal of the frozen rule on MAIN's DEV item rows

Track PAR/kcal, stage K0b. A measurement: nothing is chosen or tuned here. Plates only. Declaration: docs/KCAL_STAGE.md section 0 (0.2 to 0.5), as amended by amendment A1 (planner, 2026-12-05; text in /home/nate/data/foodseg_par/coord/kcal_A1.md). The question of this stage: what mass and kcal does the frozen rule give on each volume path of MAIN's single-food rows, against the weighed truth, and how much of the mass error comes from the interface between the volume stage and the mass rule.

## 1. What was run

Command (96.6 seconds in the last run, local CPU, no network, no cluster): `/home/nate/data/foodseg_par/kcal/run_py.sh mod par_kcal_rows run`. Code: pipeline/eval/par_kcal_rows.py (sha256 in gates.json), tests pipeline/tests/test_par_kcal_rows.py (15 passed, pytest_output.txt), independent check results/par_kcal/scripts/k0b_indep.py.

Inputs, all outside the repository (paths, sha256 and the commits of MAIN's branch worktree-state-of-work-and-fixes that last touched them are in gates.json): MAIN's rows results/voldial/round1/r1_items.csv (commit 3f84d230cb0979cece26701551f786a3254f457c), the objects table results/mf3d/easy_objects.tsv (commit 6c1360791f7969ff6f8fe8d48882ff2e96d3cff3), the split by category results/voldial/easy_split_v2.tsv (commit 7fa7f1a1e96dd67952592710b7f4ea666ad0a394), MAIN's published tables round1_baseline.csv and round1_estimators.csv (commit 3f84d230cb0979cece26701551f786a3254f457c) and the pool split results/poolwide/v2/SPLIT_v2.json of this branch (the family map and the held-out meshes). The head of MAIN's branch at the time of the look-up was bc69502497e15af3d95146845366aef82b22775c.

Rows used (gates.json, counts): 1163 rows in the file; rung B with the stock knob set leaves 611; of these 552 form MAIN's population (scored, one ground-truth owner, finite stock volume, true volume above 0): 276 with ground-truth masks and 276 with SAM masks, 46 objects (one scene each), three captures (T0, T2, T6) and two sensors (ip, v3b), 12 cells. Left out and counted: 59 unscored or dropped rows, among them 8 detection failures (no positive envelope); no row of the population has a missing envelope or a missing carve or plane volume, so none needed the "no mass" branch of the frozen price function or MAIN's replacement by the stock volume.

Truth handling (loader guards, tested):
- The objects table has 79 objects. The loader removed 28 objects of the 11 TEST categories while reading (a count only; nothing of them was kept, written, printed or looked at) and asserts that the rows hold DEV scenes only and no TEST category.
- Amendment A1: of the 51 DEV objects, 19 are held-out pool meshes (pool split test). Their weight, kcal and truth-mass columns are blanked at load; they keep their volume and appear in the volume lines of section A only. 27 DEV objects are train (19) or val (8) pool meshes with a sheet weight; 5 are open-licence objects whose only mass is a generator density value, not a weight, so they have no mass line. items.csv carries no weight, density, mass or kcal value for any of the 19 or the 5 (checked: 0 values; the independent check re-reads this).
- Of the 46 objects in the rows: 22 are weighed train or val meshes (15 train, 7 val), 19 are held out, 5 open-licence. Five of the 27 weighed objects have no scored row in MAIN's file (kiwi 1, mango 1, melons 1, onion 1, strawberry 1), so the mass lines have 22 objects, not 27.
- Primary mass population: the 22 weighed objects less the 2 with a suspect weight (carrot 1, onion 1) = 20 objects in 9 families, 240 rows. The second line "incl. suspect" (population mass_incl_suspect in cells.csv and paired.csv) has 22 objects and 264 rows. One of the 20 has no sheet kcal, so the kcal lines have 19 objects. Volume cells are given for all 46 scored items (population all_scored, gate GK2) and for the 20 primary objects (the volume lines of section B, the same items as the mass lines).

Names the rows carry (this corrects the note that the rows hold the true name only):
- ground-truth masks: the name is the true category for 276 of 276 rows.
- SAM masks: 242 of 276 rows carry the true category; 34 carry the generic name `food` (a name the chain gave an item it could not name; 17 of them are in the primary population). They are priced as the frozen chain prices an item called food: kind pile, a generic density row and generic nutrition (nutrition kind generic for 17 rows, table for the other 247 priced rows). They are not replaced by the true name. They touch the SAM cells only; the headline cells below (ground-truth masks) are not affected.
- Shipped kind of each DEV category (infer_kind of the true name): single: apple, carrot, cucumber, kiwi, lemon, lime, mango, peach, sweet potato. pieces: asparagus, broccoli, green bean, melons, onion, tomato slice, yeast bread. solid: chicken breast, chicken thighs, pork chop. pile: edamame, lobster, strawberry. The name food is pile (default).

## 2. How each line is computed

Each mass and kcal value is one call of the frozen function `foodscan.main._price` on an item dict (the call `frozen_run._reprice` makes; settings as shipped: matching L1b, kcal fallback auto with no LLM endpoint and an empty cache, so an unpriced name gets the flagged generic median and is counted; GPT assist off). The kind is `infer_kind(name)`; the carve convention is `foodscan.volume.carved_mass_volume`. Footprint and height are not passed: only the thin-layer rule of kind topping uses them and no row has that kind (gates.json).
- Shipped mass: carve path = the rule on `carved_mass_volume(v_carve, kind)`; plane path = the rule on the raw envelope v_env (for kind single the envelope divided by 1.28); gate = the path the gate took for the row (gate_used true = carve).
- Re-fed mass: the same rule fed with the REPORTED volume of the path through the carve convention (stock = the shipped gate's volume, carve, plane = underside-corrected plane closing, blend). Kind single then ends as reported volume x material density.
- Blend (amendment A1): exp(0.75 ln max(v_plane, 1) + 0.25 ln max(v_carve, 1)), MAIN's primary volume arm. The frozen chain has no such path, so it has volume, re-fed and budget lines but no shipped line.
- Budget: volume alone = reported volume x true density (its error is the volume error: checked, tables use the volume line); density alone = the rule at the TRUE volume through the carve convention; both together = the re-fed mass. Diagnostic line "volume seen by the shipped rule" = true volume x shipped mass / density-alone mass (exact, the rule is linear in volume): what the shipped rule effectively takes as volume.
- kcal: each mass line times the shipped kcal per 100 g of the name; the lookup alone = true mass times that kcal per 100 g, against the sheet kcal.
- Statistics: per cell (population x mask source x capture x sensor): median APE (primary), mean, 90th percentile, median signed error, with 95 % percentile intervals of a bootstrap over whole families (10000 resamples, numpy default_rng 20261205, one generator in a fixed order; family map = SPLIT_v2.json "families"). Paired differences re-fed minus shipped: the difference of the medians (dM) and the median of the per-item APE differences (dD), DISAGREE when their signs differ.

## 3. Gates

GK1 (identity). Mass and kcal come from `_price` itself (1848 calls over 264 priced rows). The shipped carve mass equals a direct `estimate_mass` call: largest difference 0.0 g. The re-fed carve mass equals the shipped carve mass: largest difference 0.0 g (by construction: on the carve path the reported volume is the carved volume). Re-fed mass equals density-alone mass times the volume ratio to within 1e-9 relative, and the volume-alone line has the volume's error to within 1e-9 (gates.json). The rows file holds volumes only, so there is no stored mass of the frozen chain to reproduce item by item (0 available); the identity is by construction plus the direct-call tests.

GK2 (volume cells). The 36 volume cells of the three paths (stock, carve, plane x 2 mask sources x 3 captures x 2 sensors, 46 items each) equal MAIN's published cells of round1_baseline.csv: largest difference of the median APE 3.55e-15, of the median signed error 1.78e-15, 0 differences in n, 0 missing. The brief named round1_estimators.csv; that file holds only the carve and plane median APE and the difference to stock (no stock row, no signed median), so the full comparison uses round1_baseline.csv and the 24 cells of round1_estimators.csv are compared as well (largest difference of the median APE 3.55e-15; the column minus_stock equals the difference of the medians, largest difference 5.55e-17).

Independent check (results/par_kcal/k0b/indep_check.txt, standard library only, recomputes every median, mean, 90th percentile and signed median of cells.csv and every paired difference of paired.csv from items.csv, and re-derives item identities): 18193 checks, 0 mismatches, largest absolute difference 1.56e-13. The bootstrap intervals are checked in the unit tests against a brute-force resampling loop.

## 4. Main tables (ground-truth masks; primary mass population: 20 objects, 9 families, kcal lines 19 objects)

Median APE in % [95 % family-bootstrap interval] (median signed error in %). Re-fed carve mass and kcal equal the shipped carve ones (identical by construction). All 12 cells, SAM masks, T0 and the other lines are in tables.md.

### T2

| line | gt ip | gt v3b |
|---|---|---|
| volume: stock | 8.5 [4.4, 12.3] (signed 4.2) | 13.6 [5.3, 18.9] (signed -4.3) |
| volume: carve | 8.5 [4.4, 12.3] (signed 4.2) | 13.6 [5.3, 18.9] (signed -4.3) |
| volume: plane | 6.1 [3.6, 15.6] (signed -2.3) | 6.6 [4.2, 10.0] (signed -3.8) |
| volume: blend | 6.7 [2.6, 13.2] (signed -0.4) | 8.4 [4.3, 11.0] (signed -4.6) |
| mass shipped: gate | 11.9 [8.6, 21.7] (signed -6.1) | 15.8 [6.6, 36.4] (signed -13.5) |
| mass shipped: carve | 11.9 [8.6, 21.7] (signed -6.1) | 15.8 [6.6, 36.4] (signed -13.5) |
| mass shipped: plane | 16.8 [11.5, 38.9] (signed -9.7) | 14.8 [8.2, 24.4] (signed -8.6) |
| mass re-fed: stock | 11.9 [8.6, 21.7] (signed -6.1) | 15.8 [6.6, 36.4] (signed -13.5) |
| mass re-fed: plane | 16.6 [11.7, 33.0] (signed -13.1) | 18.2 [8.2, 27.5] (signed -10.8) |
| mass re-fed: blend | 15.8 [9.4, 27.0] (signed -11.3) | 14.6 [7.8, 29.0] (signed -8.4) |
| mass density alone: true volume | 6.9 [2.8, 27.5] (signed -1.4) | 6.9 [3.0, 26.0] (signed -1.4) |
| kcal shipped: gate | 22.1 [10.1, 22.8] (signed -8.1) | 29.2 [12.4, 42.8] (signed -17.6) |
| kcal shipped: carve | 22.1 [10.1, 22.8] (signed -8.1) | 29.2 [12.4, 42.8] (signed -17.6) |
| kcal shipped: plane | 20.9 [10.8, 31.6] (signed -10.7) | 19.3 [6.1, 27.6] (signed -6.1) |
| kcal re-fed: stock | 22.1 [10.1, 22.8] (signed -8.1) | 29.2 [12.4, 42.8] (signed -17.6) |
| kcal re-fed: plane | 23.2 [11.6, 33.0] (signed -19.7) | 18.8 [8.8, 32.6] (signed -17.9) |
| kcal re-fed: blend | 22.4 [12.2, 33.2] (signed -14.2) | 18.6 [16.4, 35.3] (signed -17.0) |
| kcal density alone: true volume | 15.4 [6.7, 34.7] (signed -13.6) | 15.4 [6.7, 34.7] (signed -13.6) |
| kcal lookup alone: true mass | 10.0 [3.3, 13.2] (signed -8.6) | 10.0 [3.3, 13.2] (signed -8.6) |

### T6

| line | gt ip | gt v3b |
|---|---|---|
| volume: stock | 6.5 [3.7, 12.2] (signed 1.2) | 9.3 [6.8, 13.6] (signed -1.2) |
| volume: carve | 7.0 [3.7, 12.2] (signed 2.5) | 9.3 [7.0, 30.8] (signed 1.5) |
| volume: plane | 11.1 [4.4, 17.5] (signed -6.7) | 11.0 [8.4, 12.8] (signed -9.3) |
| volume: blend | 9.5 [5.3, 14.4] (signed -5.2) | 9.5 [7.8, 15.2] (signed -7.4) |
| mass shipped: gate | 11.5 [8.1, 17.2] (signed -6.3) | 25.8 [8.7, 34.6] (signed -15.0) |
| mass shipped: carve | 10.6 [7.8, 17.2] (signed -4.0) | 24.9 [8.7, 34.6] (signed -15.0) |
| mass shipped: plane | 19.6 [14.9, 28.3] (signed -12.9) | 15.6 [12.2, 23.6] (signed -13.0) |
| mass re-fed: stock | 11.5 [8.1, 31.3] (signed -6.3) | 23.0 [8.7, 28.9] (signed -15.0) |
| mass re-fed: plane | 20.8 [13.4, 22.4] (signed -19.3) | 19.1 [14.1, 24.4] (signed -14.9) |
| mass re-fed: blend | 18.2 [10.5, 24.5] (signed -17.7) | 22.0 [11.4, 23.8] (signed -17.4) |
| mass density alone: true volume | 6.9 [2.7, 27.5] (signed -1.4) | 6.9 [2.7, 27.5] (signed -1.4) |
| kcal shipped: gate | 22.3 [11.1, 25.5] (signed -12.5) | 26.8 [18.6, 34.3] (signed -22.6) |
| kcal shipped: carve | 19.8 [9.7, 25.5] (signed -9.7) | 26.8 [18.6, 34.3] (signed -22.6) |
| kcal shipped: plane | 17.9 [10.0, 35.9] (signed -10.0) | 21.3 [12.5, 31.4] (signed -15.0) |
| kcal re-fed: stock | 22.3 [11.1, 35.7] (signed -12.5) | 26.8 [18.6, 35.0] (signed -22.6) |
| kcal re-fed: plane | 20.7 [9.0, 34.4] (signed -19.6) | 24.2 [20.0, 31.9] (signed -22.1) |
| kcal re-fed: blend | 19.4 [11.0, 30.7] (signed -17.9) | 24.5 [21.0, 31.0] (signed -22.8) |
| kcal density alone: true volume | 15.4 [6.7, 34.7] (signed -13.6) | 15.4 [6.7, 34.7] (signed -13.6) |
| kcal lookup alone: true mass | 10.0 [3.3, 13.2] (signed -8.6) | 10.0 [3.3, 13.2] (signed -8.6) |

### By shipped kind (tables.md section D): `single` = 6 items in 3 families, other kinds = 14 items in 6 families

| line | T2 ip | T2 v3b | T6 ip | T6 v3b |
|---|---|---|---|---|
| single: volume: stock | 7.3 [2.6, 8.9] (signed -3.3) | 5.3 [2.9, 12.8] (signed 0.2) | 2.7 [1.8, 12.2] (signed -0.3) | 8.4 [5.8, 25.5] (signed 3.0) |
| single: volume: plane | 6.1 [1.7, 13.7] (signed -6.1) | 4.6 [1.4, 6.0] (signed -4.6) | 16.3 [7.6, 21.6] (signed -16.3) | 9.8 [6.8, 12.2] (signed -9.3) |
| single: volume seen by the shipped rule: plane | 14.8 [10.8, 20.6] (signed -14.8) | 13.6 [9.4, 15.5] (signed -13.6) | 23.1 [16.0, 27.1] (signed -23.1) | 17.7 [7.5, 20.6] (signed -17.7) |
| single: mass shipped: gate | 8.5 [2.6, 11.6] (signed -2.5) | 6.1 [3.7, 17.8] (signed -0.5) | 7.0 [1.7, 11.2] (signed -2.4) | 6.7 [3.6, 31.4] (signed 0.7) |
| single: mass shipped: plane | 15.7 [10.6, 19.8] (signed -15.7) | 13.6 [5.3, 15.1] (signed -13.6) | 22.9 [16.0, 28.1] (signed -22.9) | 18.1 [10.1, 21.0] (signed -18.1) |
| single: mass re-fed: plane | 6.5 [1.7, 12.5] (signed -6.5) | 5.3 [3.5, 5.9] (signed -4.1) | 16.2 [7.6, 22.3] (signed -16.2) | 12.5 [8.3, 14.0] (signed -9.7) |
| single: mass re-fed: blend | 7.1 [0.6, 11.3] (signed -5.9) | 4.2 [4.0, 7.6] (signed -3.9) | 12.8 [4.8, 18.4] (signed -12.8) | 9.7 [8.4, 12.7] (signed -9.0) |
| single: mass density alone: true volume | 1.7 [0.0, 4.4] (signed 0.7) | 1.7 [0.0, 4.4] (signed 0.7) | 1.7 [0.0, 4.4] (signed 0.7) | 1.7 [0.0, 4.4] (signed 0.7) |
| single: kcal lookup alone: true mass | 13.2 [4.7, 14.8] (signed -4.7) | 13.2 [4.7, 14.8] (signed -4.7) | 13.2 [4.7, 14.8] (signed -4.7) | 13.2 [4.7, 14.8] (signed -4.7) |
| other: volume: stock | 9.9 [4.4, 21.2] (signed 6.5) | 15.9 [13.5, 23.3] (signed -14.5) | 7.0 [4.9, 14.0] (signed 6.1) | 10.7 [5.4, 16.9] (signed -4.6) |
| other: volume: plane | 6.4 [3.3, 19.4] (signed 1.0) | 9.9 [6.2, 11.9] (signed -3.6) | 8.0 [2.6, 14.1] (signed -1.4) | 11.9 [7.9, 14.4] (signed -9.3) |
| other: volume seen by the shipped rule: plane | 21.2 [10.0, 41.6] (signed 21.2) | 14.2 [11.9, 28.2] (signed 14.2) | 16.9 [3.8, 29.7] (signed 16.9) | 10.3 [6.3, 28.1] (signed 7.4) |
| other: mass shipped: gate | 17.4 [10.8, 35.6] (signed -7.3) | 25.3 [14.2, 42.3] (signed -19.0) | 16.6 [10.0, 34.7] (signed -9.7) | 28.0 [23.0, 34.6] (signed -27.4) |
| other: mass shipped: plane | 16.8 [8.1, 50.0] (signed 0.5) | 21.7 [7.0, 40.5] (signed -5.7) | 19.0 [10.4, 35.2] (signed -4.3) | 14.0 [7.2, 33.4] (signed -9.9) |
| other: mass re-fed: plane | 26.5 [16.6, 33.1] (signed -15.2) | 20.9 [18.7, 36.0] (signed -19.3) | 21.5 [17.2, 31.3] (signed -19.3) | 23.1 [18.7, 26.2] (signed -23.1) |
| other: mass re-fed: blend | 25.5 [15.8, 33.7] (signed -13.7) | 19.2 [13.6, 38.6] (signed -18.5) | 20.0 [15.4, 24.7] (signed -17.7) | 23.1 [21.8, 25.3] (signed -23.1) |
| other: mass density alone: true volume | 17.1 [5.6, 31.0] (signed -17.1) | 17.1 [5.6, 31.0] (signed -17.1) | 17.1 [5.6, 31.0] (signed -17.1) | 17.1 [5.6, 31.0] (signed -17.1) |
| other: kcal lookup alone: true mass | 8.6 [2.3, 12.8] (signed -8.6) | 8.6 [2.3, 12.8] (signed -8.6) | 8.6 [2.3, 12.8] (signed -8.6) | 8.6 [2.3, 12.8] (signed -8.6) |

### Interface: re-fed minus shipped, plane path, mass (tables.md section C)

dM = difference of the medians of APE, dD = median of the per-item APE differences, each with the interval. n/fam = items / families.

| cap | sensor | kind | n/fam | shipped | re-fed | dM [95 %] | dD [95 %] | flag |
|---|---|---|---|---|---|---|---|---|
| T2 | ip | single | 6/3 | 15.7 | 6.5 | -9.1 [-10.5, -7.2] | -7.5 [-9.1, -7.2] |  |
| T2 | ip | other | 14/6 | 16.8 | 26.5 | 9.7 [-21.5, 16.3] | 10.3 [-22.4, 13.9] |  |
| T2 | ip | all | 20/9 | 16.8 | 16.6 | -0.1 [-13.3, 13.4] | -6.6 [-16.5, 13.1] |  |
| T2 | v3b | single | 6/3 | 13.6 | 5.3 | -8.3 [-9.7, -0.9] | -8.8 [-9.3, -0.9] |  |
| T2 | v3b | other | 14/6 | 21.7 | 20.9 | -0.8 [-19.3, 14.9] | 11.2 [-17.6, 12.4] | DISAGREE |
| T2 | v3b | all | 20/9 | 14.8 | 18.2 | 3.5 [-10.6, 12.0] | 6.3 [-17.4, 11.9] |  |
| T6 | ip | single | 6/3 | 22.9 | 16.2 | -6.7 [-8.4, -5.5] | -6.8 [-8.4, -5.5] |  |
| T6 | ip | other | 14/6 | 19.0 | 21.5 | 2.4 [-17.1, 15.4] | 10.7 [-21.4, 13.8] |  |
| T6 | ip | all | 20/9 | 19.6 | 20.8 | 1.2 [-10.7, 6.5] | -4.4 [-19.3, 13.2] | DISAGREE |
| T6 | v3b | single | 6/3 | 18.1 | 12.5 | -5.6 [-8.5, 1.8] | -8.2 [-8.3, -0.6] |  |
| T6 | v3b | other | 14/6 | 14.0 | 23.1 | 9.1 [-13.7, 15.0] | 12.0 [0.5, 13.5] |  |
| T6 | v3b | all | 20/9 | 15.6 | 19.1 | 3.6 [-6.8, 11.0] | 9.0 [-8.0, 13.4] |  |

Carve path: shipped and re-fed are the same number in every item (difference 0.0 g). Gate path (re-fed stock volume against the path the gate took): 0.0 [0.0, 0.0] in every ground-truth cell at T2 and in the single rows at T6; the small exceptions are at T6 (all kinds, ip: dM 0.0 [0.0, 14.2], v3b: dM -2.8 [-11.0, 1.1]).

## 5. Reading (plain words; ground-truth masks at the shipped sensing, T2 and T6)

How large the error is. On the shipped gate path the median mass error over the 20 primary objects is 11.9 (ip) and 15.8 (v3b) percent at T2 and 11.5 and 25.8 at T6. The volume stage alone (gate volume) is 8.5 and 13.6 at T2 and 6.5 and 9.3 at T6; the density rule at the true volume is 6.9. Kcal is worse than mass in every cell: shipped gate kcal 22.1 and 29.2 at T2, 22.3 and 26.8 at T6. The kcal lookup alone (true mass times the shipped kcal per 100 g) is 10.0 with a signed median of -8.6, and kcal with the true volume and the shipped density is 15.4 (signed -13.6). With SAM masks the shipped gate mass is 19.2 and 24.6 at T2 and 17.4 and 31.8 at T6 (tables.md; 17 of the 240 primary rows are named food).

Volume against density, by kind. For `single` (apple, kiwi, sweet potato; 6 items) the shipped density rule at the true volume is nearly exact (1.7), so the mass error is the volume error: gate mass 8.5 and 6.1 at T2, 7.0 and 6.7 at T6, next to gate volume 7.3, 5.3, 2.7, 8.4. For the other kinds (pieces, solid and pile; 14 items) the density rule at the true volume is 17.1 with a signed median of -17.1: the shipped bulk densities put the mass 17 percent too low even with a perfect volume. Their gate mass error (17.4 and 25.3 at T2, 16.6 and 28.0 at T6) is therefore mostly a density-side error, which a positive volume error (signed 6.5 at T2 ip, 6.1 at T6 ip) partly cancels and a negative one (signed -14.5 at T2 v3b) adds to. The errors do not add as medians; the per-item identity is exact: re-fed mass = density-alone mass x (reported volume / true volume).

The interface. On the carve path there is none (the reported volume is the carved volume that the rule takes). On the plane-closing path the rule takes the raw envelope, not the reported volume, and for kind single it divides it by 1.28. At the shipped sensing the plane path is therefore not "volume error plus density error". For `single` the rule effectively sees a volume that is 14.8 and 13.6 percent below the true one at T2 and 23.1 and 17.7 percent below at T6 (signed medians), while the reported plane volume is 6.1 and 4.6 below at T2 and 16.3 and 9.3 below at T6. Feeding the reported volume lowers the median mass error of the plane path from 15.7 to 6.5 and from 13.6 to 5.3 at T2, from 22.9 to 16.2 and from 18.1 to 12.5 at T6; both statistics have the same sign in all four cells, the dM interval excludes zero in three of four and the dD interval in all four, on only 3 families. For the other kinds the envelope overshoots the true volume (signed +21.2 and +14.2 at T2, +16.9 and +7.4 at T6), and that overshoot offsets part of the density deficit; feeding the reported volume removes it and the median mass error of the plane path goes from 16.8 to 26.5 (T2 ip), from 21.7 to 20.9 (T2 v3b, flagged DISAGREE), from 19.0 to 21.5 and from 14.0 to 23.1 (T6): higher in three of four cells, no dM interval excludes zero, one dD interval does. Pooled over the kinds the two effects cancel: dM is -0.1, 3.5, 1.2 and 3.6, with signs of dD that differ between cells. So feeding the reported volume helps `single` and tends to hurt the other kinds on the plane path, the opposite directions the declaration expected.

The shipped gate chooses carving for almost every primary item at the shipped sensing (plane path for 0 of 20 items at T0 and T2, for 1 and 2 of 20 at T6), so the interface reaches the shipped mass only through those few items; it matters for the plane path as an option and for any new volume path (such as the blend) that is priced through the same rule. The blend path: its volume error is lower than the gate's at T2 (6.7 and 8.4 against 8.5 and 13.6), but its re-fed mass (15.8 and 14.6 at T2, 18.2 and 22.0 at T6) is not consistently below the gate path's; only at T6 ip does an interval of blend re-fed minus shipped gate exclude zero (all kinds: dM 6.7 [1.6, 9.8], higher; see tables.md section C, path blend_vs_gate).

The kcal sheet is the dataset's own FNDDS code applied to the weight, so the lookup line measures how far the name-matched shipped row is from the dataset's code, not nutrition truth.

## 6. Not verified, limits, deviations

- No stored mass of the frozen chain exists in MAIN's rows, so GK1 is identity by construction and by direct-call tests, not a reproduction of stored masses.
- Small samples: 20 objects in 9 families (6 families for the other kinds, 3 for `single`); the family bootstrap does not include the error of the sheet weights; the intervals of the `single` rows are crude. Each cell is a separate table; the same objects appear in all 12 cells.
- Five weighed train or val objects (kiwi, mango, melons, onion, strawberry, one each) have no scored row, so the mass lines have 20 primary objects, not the 27 of the objects table.
- Rows named food (SAM masks, 17 primary rows) are priced as generic, which mixes a naming failure into the SAM cells; the ground-truth-mask cells are free of it.
- The shipped gate mass assumes the chain priced a gate-carving item with the carved volume and a plane item with the raw envelope (as `volume.item_volume_result` and `main._price` read); no stored chain mass was compared.
- The held-out pool meshes and the TEST categories were not looked at: their weights are not in any file here.
- The kcal sheet is circular with FNDDS (see above). Simulated scans and dataset truth: the true density carries the mesh-volume error and a weight to 1 g.
- Deviations from the brief: the name statement (above); GK2 against round1_baseline.csv as well as round1_estimators.csv; the blend path and the diagnostic line "volume seen by the shipped rule" were added; paired.csv and the by-kind section D of tables.md were added; 20 primary objects instead of 27.

## 7. Files

items.csv (one row per used row; 552), cells.csv (1152 cell rows), paired.csv (384 rows), tables.md, tables.json (the full grid), gates.json (GK1, GK2, counts, hashes, source commits), indep_check.txt, pytest_output.txt, this README. Re-run: `/home/nate/data/foodseg_par/kcal/run_py.sh mod par_kcal_rows run`, then `/home/nate/data/foodseg_par/kcal/run_py.sh scripti results/par_kcal/scripts/k0b_indep.py`, then `/home/nate/data/foodseg_par/kcal/run_py.sh scripti results/par_kcal/scripts/k0b_readme_check.py`.
