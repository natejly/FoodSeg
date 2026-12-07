# Density and calories: from a volume and a name to grams and kilocalories

This file describes the stage of the pipeline that turns a food item's volume and name into grams and kilocalories, and what was measured about it. The tables between the generated-block markers are written by `pipeline/tools/writeup_par_kcal.py` from committed result files; the last section lists those files with their commits, and the prose takes its numbers from them as they print. Each table carries an evidence label, its counts, its intervals and its sources.

**What the evidence is.** Everything is simulated: where a table uses scans, they are renders of scanned food meshes with a simulated LiDAR and simulated pose drift, and the truth is the data sheet of each dataset object (weight, mesh volume and kcal value). The only real data of the project are two weighed real scans of two foods. No number in this file comes from them. A result is labelled **sealed test** (declared before the data were read, scored once), **development** (looked at before; selection may have used the data) or **exploratory** (made after a look, no rule declared before).

## 1. The question

The pipeline estimates a volume and a name for each food item on a plate. The stage after it turns them into a mass (mass = volume times a density) and into kilocalories (kcal = mass times the kcal per 100 g of the food, divided by 100). A perfect volume still gives a wrong mass when the density is wrong, so the track asked four things:

1. Where does the density rule that ships with the pipeline stand when the volume and the name are correct? How much of its mass error is a wrong table value for the food, which a better row could fix, and how much is variation between objects of the same food, which is a floor for any rule that knows only the name?
2. Can a density rule that needs no hand-made table row do as well or better for a food it has not seen?
3. Does a density measured on dataset objects help a food that has such objects?
4. How large is the error of the kcal per 100 g, and do the stated 80 % ranges hold?

## 2. What was done (design)

### 2.1 Data and truth

The truth is the data sheet of each dataset object (MetaFood3D): the sheet weight in grams, the closed-mesh volume in millilitres and the sheet kcal. The true density is the weight divided by the volume. The pool of dataset objects has 345 objects in 75 categories and keeps densities of 0.25 to 1.3 g/mL only, so foods outside that range are not represented. Objects whose sheet weight is flagged as suspect are left out of the primary lines and shown in second lines. The unit of independence is the food family: related categories are grouped (for example five chicken categories form one family), and a category outside the merge map is its own family.

Unless a table says otherwise, a scoring uses the true volume (the mesh volume) and the true name (the dataset's category name). The pipeline's name is the name its recognition stage gave the item. No scene, plate or bowl is involved in a scoring at the true volume.

The development objects are 184 objects (166 in the primary line, in 36 families) for version 1 of the density table and 243 objects (226 mass-ok, in 51 families) for version 2. The held-out objects are 46 objects scored in the first held-out scoring and 102 pool meshes that this track had never read before the second held-out scoring.

### 2.2 What was held out and what was declared before the data were read

**First held-out scoring** (section 5 of `docs/KCAL_STAGE.md`). The 11 test categories of the single-food set were never used to fit or select anything. Version 1 of the density table, its ranges, its scorer and the list of held-out objects were frozen first (commit `56eeedee`), and the scoring ran once on 2026-12-05. Three endpoints were named before: the mass error at the true volume (P1 in the source), the kcal error with the blended volume and ground-truth masks (P2) and the coverage of the stated 80 % mass range (P3). The objects form two groups, the weighed objects of the single-food test scenes (G1) and the development-scene objects whose meshes are held out (G2).

**Second held-out scoring** (section 9; notes A5 at commit `a1e856cd`, A5.1 at `3b3d16b1` and A5.2 at `811b2469`). The 102 objects are the held-out pool meshes outside the first scoring's list (135 held-out meshes of the dataset split minus the 33 that the first scoring used). The list of ids was built from metadata only and committed with its hash before any value was read (commit `f7883329`). The endpoints, the populations and the expectations were declared and logged before the objects were read, and the scoring ran once on 2026-12-06 (run commit `3c07dea6`, outputs at `58eb7b2b`). Nothing of version 1 or version 2 was changed before or after. A census by name, also made before the run, showed that none of the 102 objects belongs to a category with a version 1 row, so the declared test of version 1 had no object. Note A5.2 withdrew it and added a leave-one-object-out endpoint, again before any value was read.

Everything about version 2 before the second scoring is **development**: version 2 was built after the first held-out scoring had been seen. The pipeline-as-it-runs lines on the development scenes and the name statistics are also **development**.

### 2.3 The score, the intervals and the rule that decided

For each object and method the absolute percentage error is APE = 100 times |predicted / true - 1|. The primary figure is the median APE over objects; the signed median, the mean and the 90th percentile are printed next to it. Intervals are 95 % percentile bootstrap intervals over whole food families with 10000 resamples (seed 20261205). A cell with fewer than 5 families is printed with its numbers and marked as not assessed.

A paired comparison of two methods on the same objects gives the difference of the medians and the median of the per-object differences, each with an interval from the same family draws, and a word. BETTER is printed only when the interval of the difference of the medians lies entirely below zero and the median of the per-object differences is negative. WORSE is the mirror image, DISAGREE means the two point estimates have opposite signs, and anything else is NO RESOLVABLE DIFFERENCE. The rule that decided was fixed before the data were read: a method replaces the shipped rule only if its word is BETTER.

### 2.4 Names used in this file

Each internal label from the source appears here once, in brackets.

- **Shipped density rule** [S]: the pipeline's own rule, a density looked up by the food's name in its built-in table (cup densities for piece-type foods; whole items use the material density).
- **Measured row**: the density of a food category measured on dataset objects (sheet weight divided by mesh volume), shrunk towards the shipped rule's value by the number of objects behind the row.
- **Density table version 1** [F1], frozen at commit `56eeedee`: 36 measured rows from the 166 primary development objects. **Version 2** [F2], frozen at `c0c9754d`: 55 rows from 243 development objects.
- **Leave-one-object-out row** [L; the source's endpoint for it is Q2x]: for one object, the row built by the frozen recipe of version 2 from all other pool objects. It stands for a new object of a food that has measured objects. **The full table** is the same recipe applied to all 345 pool objects, so each of them is in-sample for it.
- **Blended volume** [C1]: the pipeline's blend of plane closing and space carving, in log volume. The pipeline's own volume is the volume its shipped gate reports.
- **Shipped energy lookup** [E0]: kcal per 100 g looked up by name in the pipeline's own nutrition tables; the nutrition-database-only lookup is [E1].
- **Mass-ok objects**: objects whose sheet weight passes the density audit (no density flag). **Shipped kind** of a food: how the shipped rule treats it (pieces, pile, single, solid, puree).
- **Row status** of an object's name: a row in version 2 only [R2], or no row in either version [R0].

## 3. Results

Each table below is generated. The sentences under it say what it shows; none of them adds a number that is not in a source file.

### 3.1 Where the shipped density rule stands (development)

<!-- BEGIN GENERATED par:shipped_rule -->

**The shipped density rule at the true volume and the true name, development objects**

| quantity | objects | families | median APE [95 % CI] | 90th percentile of APE [95 % CI] | median signed error [95 % CI] |
|---|---|---|---|---|---|
| Shipped rule: mass at the true volume and the true name | 166 | 36 | 10.6 [7.5, 13.9] | 29.7 [27.1, 33.5] | -1.8 [-9.1, 1.6] |
| Same, with the objects whose sheet weight is suspect added | 184 | 37 | 11.7 [8.9, 14.8] | 31.4 [27.6, 35.4] | -2.4 [-10.0, 1.3] |
| Reference: mean density of the other objects of the same food (needs the food) | 165 | 35 | 5.5 [3.8, 8.6] | 24.6 [18.2, 32.5] | -0.1 [-1.1, 0.6] |
| Reference: one constant density for all foods | 166 | 36 | 22.0 [16.0, 28.0] | 102.4 [56.5, 150.8] | 0.4 [-10.6, 23.2] |
| Shipped energy lookup alone: kcal per 100 g at the true name | 164 | 36 | 8.2 [3.2, 12.8] | 24.8 [18.3, 48.5] | 0.0 [-8.2, 0.0] |
| kcal at the true volume (shipped mass times shipped energy lookup) | 164 | 36 | 16.0 [11.9, 22.8] | 40.1 [34.9, 50.3] | -7.6 [-15.4, -2.7] |

Evidence label: **development**. APE is the absolute percentage error of the predicted against the sheet value. The primary line leaves out objects whose sheet weight is flagged as suspect. Intervals: 95 % percentile bootstrap over whole food families, 10000 resamples.

Source: `results/par_kcal/k0a/tables.md` (commit 1a99bd3d). Table files: `docs/writeup/tables/par_kcal_shipped_rule.csv` and `.tex`.

<!-- END GENERATED par:shipped_rule -->

At the true volume and the true name the shipped rule misses the sheet weight by a median of 10.6 percent (95 % interval 7.5 to 13.9) on 166 objects in 36 families. The median signed error is -1.8 [-9.1, 1.6], close to zero. A split of the variance of the log mass error puts 58.7 percent [41.6, 71.2] between families (a wrong table value for the food, which a better row could fix); the rest is variation between objects of one food. The reference that uses the mean density of the other objects of the same food has 5.5 [3.8, 8.6], and one constant density for all foods has 22.0 [16.0, 28.0]. The shipped energy lookup alone misses the object's own kcal per 100 g by 8.2 [3.2, 12.8]. The sheet kcal is the dataset's own nutrition-table value applied to the weight, so that figure measures agreement of two lookups and says nothing about nutrition.

<!-- BEGIN GENERATED par:shipped_by_kind -->

**The shipped density rule at the true volume, by the kind the rule gives the food**

| shipped kind | objects | families | median APE [95 % CI] | median signed error [95 % CI] | interval meaningful |
|---|---|---|---|---|---|
| pieces | 99 | 21 | 14.7 [11.1, 20.4] | -2.4 [-12.6, 6.9] | yes |
| pile | 8 | 4 | 18.8 [11.9, 31.0] | -18.8 [-31.0, 11.9] | no (fewer than 5 families) |
| puree | 7 | 1 | 4.8 [4.8, 4.8] | 2.8 [2.8, 2.8] | no (fewer than 5 families) |
| single (whole items) | 32 | 7 | 2.0 [0.8, 4.1] | 0.3 [-0.7, 2.0] | yes |
| solid | 20 | 3 | 11.1 [4.9, 15.5] | -11.1 [-15.5, -4.6] | no (fewer than 5 families) |

Evidence label: **development**. The kind is how the shipped rule treats the food: whole items (single) use the material density, the other kinds a bulk (cup) density. Primary objects only. Intervals: 95 % percentile bootstrap over whole food families, 10000 resamples.

Source: `results/par_kcal/k0a/tables.md` (commit 1a99bd3d). Table files: `docs/writeup/tables/par_kcal_shipped_by_kind.csv` and `.tex`.

<!-- END GENERATED par:shipped_by_kind -->

The error depends on the kind of food. Whole items, priced with the material density, have 2.0 [0.8, 4.1] (32 objects in 7 families). Piece-type foods, priced with a bulk (cup) density that counts the air between pieces, have 14.7 [11.1, 20.4] on 99 objects in 21 families, most of the pool. Pile (8 objects, 4 families) and solid (20 objects, 3 families) have too few families to assess; for both the median signed error equals minus the median APE (-18.8 and -11.1), so the typical object is priced too light.

<!-- BEGIN GENERATED par:new_food -->

**Name-only density estimators for a food without a measured row (leave-one-family-out), development objects**

| method | objects | families | median APE [95 % CI] | difference of medians against the shipped rule [95 % CI] | word |
|---|---|---|---|---|---|
| Shipped rule (the reference) | 166 | 36 | 10.6 [7.5, 13.9] | - | - |
| One constant density for all foods [K] | 166 | 36 | 22.0 [16.0, 28.0] | 11.4 [4.9, 17.4] | WORSE |
| Median density of the foods of the same shipped kind [Mk] | 166 | 36 | 22.3 [13.6, 28.3] | 11.7 [5.2, 17.0] | WORSE |
| Median density of the foods of the same nutrition-database group [Mg] | 166 | 36 | 17.2 [12.2, 27.9] | 6.5 [0.9, 16.9] | WORSE |
| Density computed from the food's composition, no air [C0] | 166 | 36 | 36.2 [18.2, 68.6] | 25.6 [6.9, 57.8] | WORSE |
| Composition density times one air factor [C1a] | 166 | 36 | 27.8 [21.4, 33.1] | 17.2 [10.8, 22.0] | WORSE |
| Composition density times an air factor per shipped kind [C1k] | 166 | 36 | 23.1 [16.9, 32.7] | 12.5 [6.7, 21.3] | WORSE |
| Composition density times an air factor per food group [C1g] | 166 | 36 | 20.9 [12.2, 29.2] | 10.3 [2.3, 18.7] | WORSE |
| Geometric mean of the shipped rule and the group-corrected composition density [Bsc] | 166 | 36 | 16.3 [10.6, 20.8] | 5.7 [0.4, 10.0] | WORSE |
| Shipped rule where its row matched exactly or by synonym, else group-corrected composition density [Gsc] | 166 | 36 | 11.8 [7.7, 16.6] | 1.2 [0.0, 3.7] | NO RESOLVABLE DIFFERENCE |
| Shipped rule times a class factor per shipped kind [Sk] | 166 | 36 | 12.6 [7.2, 16.1] | 2.0 [-1.9, 4.2] | DISAGREE |
| Shipped rule times a class factor per food group [Sg] | 166 | 36 | 14.1 [8.4, 18.1] | 3.5 [-0.8, 7.4] | NO RESOLVABLE DIFFERENCE |
| Whole-piece rule for produce [W] | 166 | 36 | 10.6 [7.5, 13.7] | 0.0 [-2.6, 2.6] | NO RESOLVABLE DIFFERENCE |
| Geometric mean of the shipped rule and the food-group median [Bsm] | 166 | 36 | 14.1 [9.3, 19.6] | 3.5 [-0.7, 8.9] | NO RESOLVABLE DIFFERENCE |

Evidence label: **development**. Each method is fitted on the other families and scored on the left-out family, at the true volume and the true name. The word is BETTER only when the interval of the difference lies entirely below zero and the median of the per-object differences is negative; WORSE is the mirror image; DISAGREE when the two point estimates have opposite signs. Four diagnostic variants that use the object's own sheet composition are in the source and are not shown (not deployable). Intervals: 95 % percentile bootstrap over whole food families, 10000 resamples.

Source: `results/par_kcal/k1/tables.md` (commit 774d3d79). Table files: `docs/writeup/tables/par_kcal_new_food.csv` and `.tex`.

<!-- END GENERATED par:new_food -->

For a food without a measured row, 13 name-only estimators were tried: one constant, class medians, a density computed from the composition with and without an air factor, mixtures with the shipped rule, and a whole-piece rule for produce. None beat the shipped table: 0 BETTER, 8 WORSE, 1 DISAGREE and 4 NO RESOLVABLE DIFFERENCE. The closest, the whole-piece rule, has 10.6 [7.5, 13.7] against 10.6 [7.5, 13.9]. The shipped table's rows were partly shaped on this dataset's categories, which favours the shipped rule, so the comparison is conservative for the others. The result reads: no estimator beats the shipped table at the level of a new food.

<!-- BEGIN GENERATED par:seen_food -->

**A measured density row for a food that has measured objects (leave-one-object-out), development objects**

| method | objects | families | median APE [95 % CI] | difference of medians against the shipped rule [95 % CI] | median of per-object differences [95 % CI] | word |
|---|---|---|---|---|---|---|
| Shipped rule (the reference) | 166 | 36 | 10.6 [7.5, 13.9] | - | - | - |
| Reference: mean density of the other objects of the same food, needs the food [F] | 165 | 35 | 5.5 [3.8, 8.6] | -5.1 [-8.0, -1.9] | -2.2 [-4.7, -0.4] | BETTER |
| Measured row: geometric-mean density of the other objects of the food [D] | 166 | 36 | 5.6 [4.0, 9.3] | -5.0 [-7.8, -1.6] | -2.2 [-4.6, -0.4] | BETTER |
| Measured row shrunk towards the shipped rule's value, the form of versions 1 and 2 [Dsh] | 166 | 36 | 6.1 [4.6, 10.0] | -4.6 [-7.0, -1.2] | -2.3 [-6.8, -0.9] | BETTER |

Evidence label: **development**. Each object is scored with a row built from the other objects of its food; the object itself never trains. This is a cross-validated figure inside the development objects, not a held-out one. Intervals: 95 % percentile bootstrap over whole food families, 10000 resamples.

Source: `results/par_kcal/k1/tables.md` (commit 774d3d79). Table files: `docs/writeup/tables/par_kcal_seen_food.csv` and `.tex`.

<!-- END GENERATED par:seen_food -->

A density row measured on the other objects of the same food does help. The shrunk measured row has 6.1 [4.6, 10.0] against 10.6 [7.5, 13.9] for the shipped rule; the difference of the medians is -4.6 [-7.0, -1.2] and the word is BETTER. The unshrunk row has 5.6 [4.0, 9.3]. This is a cross-validated figure inside the development objects, because each object is scored with a row that leaves it out; it is not a held-out figure.

### 3.2 First held-out scoring (sealed test)

<!-- BEGIN GENERATED par:first_endpoints -->

**First held-out scoring: the three declared endpoints (46 held-out objects, 31 of them in the primary line)**

| endpoint | value [95 % CI] | objects | families | declared expectation | outcome |
|---|---|---|---|---|---|
| mass at the true volume, shipped rule | 8.4 [5.5, 16.8] | 31 | 12 | near the development figure of 10.6 with a wide interval | development figure inside the interval: yes |
| kcal with the blended volume, ground-truth masks, iPhone LiDAR model | 16.9 [4.1, 24.0] | 31 | 12 | none declared | no verdict |
| kcal with the blended volume, ground-truth masks, second sensor model | 14.2 [8.0, 33.5] | 31 | 12 | none declared | no verdict |
| share of the stated 80 % mass ranges that hold the sheet weight | 77.4 % [61.1, 92.9] (24 of 31) | 31 | 12 | between 65 and 90 % | inside the band: yes; nominal 80 % inside the interval: yes |

Evidence label: **sealed test**. Version 1 and the shipped rule were frozen first; the scoring ran once. For these foods no object has a measured row, so the function equals the shipped rule. The primary line leaves out objects whose sheet weight is flagged as suspect. Intervals: 95 % percentile bootstrap over whole food families, 10000 resamples.

Source: `results/par_kcal/heldout/endpoints.json` (commit 3918f89b), `results/par_kcal/k0a/tables.md` (commit 1a99bd3d). Table files: `docs/writeup/tables/par_kcal_first_endpoints.csv` and `.tex`.

<!-- END GENERATED par:first_endpoints -->

The mass error and the coverage are scored at the true volume and the true name; the kcal error uses the pipeline's blended volume with ground-truth masks. The shipped rule has a median APE of 8.4 [5.5, 16.8] on the 31 primary objects (12 families). The declared expectation was a figure near the development figure of 10.6 with a wide interval: 10.6 lies inside the interval, and the interval is wider than the development interval. The data do not show the held-out median to be better or worse than the development one. The stated 80 % mass range held the sheet weight for 24 of the 31 objects, 77.4 % [61.1, 92.9], inside the declared band of 65 to 90 %. The kcal error with the blended volume and ground-truth masks is 16.9 [4.1, 24.0] and 14.2 [8.0, 33.5] for the two sensor models; no expectation was declared for it.

<!-- BEGIN GENERATED par:first_groups -->

**First held-out scoring: mass at the true volume and the true name, by group**

| group | line | objects | families | median APE [95 % CI] | mean APE [95 % CI] | 90th percentile [95 % CI] | median signed error [95 % CI] |
|---|---|---|---|---|---|---|---|
| weighed objects of the single-food test scenes | primary (no suspect weight) | 18 | 7 | 7.4 [1.7, 19.1] | 10.0 [5.2, 17.1] | 27.4 [10.2, 32.9] | -2.1 [-10.5, 1.4] |
| weighed objects of the single-food test scenes | all weighed objects | 27 | 10 | 8.4 [2.9, 32.4] | 14.5 [8.0, 22.2] | 35.0 [16.2, 38.7] | -7.4 [-22.2, 0.5] |
| development-scene objects with held-out meshes | primary (no suspect weight) | 13 | 6 | 11.4 [6.5, 32.6] | 21.1 [13.4, 31.3] | 47.2 [16.8, 76.8] | 1.2 [-32.6, 6.5] |
| development-scene objects with held-out meshes | all weighed objects | 19 | 7 | 16.8 [6.7, 42.3] | 30.3 [19.8, 45.1] | 56.7 [36.2, 123.2] | -3.3 [-42.3, 6.5] |
| both groups together | primary (no suspect weight) | 31 | 12 | 8.4 [5.5, 16.8] | 14.6 [8.6, 20.5] | 32.9 [16.1, 50.0] | -1.4 [-11.4, 2.1] |
| both groups together | all weighed objects | 46 | 16 | 10.4 [6.7, 32.7] | 21.0 [13.9, 29.3] | 45.1 [33.7, 51.7] | -5.3 [-19.1, 1.6] |

Evidence label: **sealed test**. Shipped rule on foods that have no measured row. Intervals: 95 % percentile bootstrap over whole food families, 10000 resamples.

Source: `results/par_kcal/heldout/h1_cells.csv` (commit 3918f89b). Table files: `docs/writeup/tables/par_kcal_first_groups.csv` and `.tex`.

<!-- END GENERATED par:first_groups -->

With the objects whose sheet weight is suspect added (46 objects in 16 families) the median is 10.4 [6.7, 32.7]. In the primary line the two groups read 7.4 [1.7, 19.1] and 11.4 [6.5, 32.6], with intervals that overlap widely. No held-out object had a measured row, so these figures are the shipped rule on new foods.

<!-- BEGIN GENERATED par:first_seen -->

**First held-out scoring: a measured row for a seen food (descriptive, seven objects)**

| density used | median APE | objects improved against the shipped rule |
|---|---|---|
| shipped rule | 8.4 | - |
| measured row, not shrunk | 1.8 | 5 of 7 better than the shipped rule, 2 worse |
| measured row, shrunk towards the shipped rule | 3.9 | 5 of 7 better than the shipped rule, 2 worse |

Evidence label: **sealed test**. Rows were built from the 12 weighed objects of bagel, baked potato and tomato that are not objects of the single-food scenes, and applied to 7 objects of the same foods at the true volume. Descriptive only: three categories cannot carry a family interval, so there is no interval and no word.

Source: `results/par_kcal/heldout/h2_summary.json` (commit 3918f89b). Table files: `docs/writeup/tables/par_kcal_first_seen.csv` and `.tex`.

<!-- END GENERATED par:first_seen -->

A small descriptive check on seven objects of three foods gave 3.9 for the shrunk measured row against 8.4 for the shipped rule, and 5 of the 7 objects improved. Three foods cannot carry a family interval, so the check has no interval and no word.

### 3.3 Version 2 and the pipeline as it runs (development)

<!-- BEGIN GENERATED par:version2_dev -->

**Version 2 on the larger development universe (243 objects, mass-ok line), cross-validated**

| setting | method | objects | families | median APE [95 % CI] | difference of medians against the shipped rule [95 % CI] | word |
|---|---|---|---|---|---|---|
| food without a row (leave-one-family-out) | Shipped rule (the reference) | 226 | 51 | 11.3 [8.5, 14.4] | - | 13 name-only methods against the shipped rule: BETTER 0, WORSE 7, DISAGREE 1, NO RESOLVABLE DIFFERENCE 5 |
| food with measured objects (leave-one-object-out) | Shipped rule (the reference) | 226 | 51 | 11.3 [8.5, 14.4] | - | - |
| food with measured objects (leave-one-object-out) | Reference: mean density of the other objects of the same food, needs the food | 222 | 47 | 5.9 [4.1, 8.4] | -5.4 [-8.6, -2.3] | BETTER |
| food with measured objects (leave-one-object-out) | Measured row: geometric-mean density of the other objects of the food | 226 | 51 | 5.7 [4.2, 8.7] | -5.6 [-8.5, -2.1] | BETTER |
| food with measured objects (leave-one-object-out) | Measured row shrunk towards the shipped rule's value, the form of versions 1 and 2 | 226 | 51 | 6.4 [5.0, 9.0] | -4.9 [-7.2, -1.8] | BETTER |

Evidence label: **development**. Version 2 was developed after the first held-out scoring had been seen; its table holds the objects it is scored on, except the one left out each time. The choices that made version 2 (the mass-ok population, the merge of families, rows for every food of the universe) are not measured by this figure. Intervals: 95 % percentile bootstrap over whole food families, 10000 resamples.

Source: `results/par_kcal/k7/a_cells.csv` (commit 6bdabda8), `results/par_kcal/k7/a_paired.csv` (commit 6bdabda8). Table files: `docs/writeup/tables/par_kcal_version2_dev.csv` and `.tex`.

<!-- END GENERATED par:version2_dev -->

Version 2 applies the same recipe to more development objects (243 instead of 184) and has 55 rows instead of 36. It changes nothing for a food without a row. On this universe the shipped rule has 11.3 [8.5, 14.4] on 226 mass-ok objects in 51 families; none of the 13 name-only methods is BETTER than it. For a food that has measured objects, the shrunk row has 6.4 [5.0, 9.0], and the difference of the medians is -4.9 [-7.2, -1.8], word BETTER. Version 2 was built after the first held-out scoring had been seen, and the choices that made it are not measured by a cross-validated figure, so this is a development result.

<!-- BEGIN GENERATED par:ranges -->

**The half-widths of the stated 80 % ranges, version 1 and version 2**

| quantity | price comes from | half-width, version 1 | half-width, version 2 | residuals, version 1 | residuals, version 2 |
|---|---|---|---|---|---|
| kcal, shipped energy lookup | name with a measured row | 0.273 | 0.266 | 164 | 207 |
| kcal, shipped energy lookup | name priced by the shipped rule | 0.395 | 0.373 | 164 | 207 |
| kcal, nutrition-database-only lookup | name with a measured row | 0.316 | 0.287 | 164 | 207 |
| kcal, nutrition-database-only lookup | name priced by the shipped rule | 0.390 | 0.373 | 164 | 207 |
| mass | name with a measured row | 0.154 | 0.164 | 166 | 226 |
| mass | name priced by the shipped rule | 0.260 | 0.284 | 166 | 226 |

Evidence label: **development**. A range for a value v is [v exp(-h), v exp(h)], with h the 80 % split-conformal half-width of the log error at the true volume, fitted on development objects only. The range holds the spread of the density rule and of the kcal lookup; it holds no volume error.

Source: `results/par_kcal/frozen/halfwidths.json` (commit f634e24d), `results/par_kcal/v2/halfwidths.json` (commit c0c9754d). Table files: `docs/writeup/tables/par_kcal_ranges.csv` and `.tex`.

<!-- END GENERATED par:ranges -->

The stated 80 % ranges are split-conformal intervals on the log error, fitted on development objects. From version 1 to version 2 the half-width for mass moves from 0.154 to 0.164 for a name with a row and from 0.260 to 0.284 for a name priced by the shipped rule. For version 2, cross-family coverage on the development population ran from 79.2 to 80.2 % at the nominal 80 %. A held-out check of the ranges of version 2 came only with the second scoring below.

<!-- BEGIN GENERATED par:pipeline_lines -->

**The pipeline as it runs and the density function with version 1 and version 2, 46 weighed development items (primary line)**

| run | line | objects (mass) | families | mass: median APE [95 % CI] | objects (kcal) | kcal: median APE [95 % CI] |
|---|---|---|---|---|---|---|
| reference run 1 | the pipeline as it runs (its own mass and kcal) | 37 | 17 | 21.1 [14.0, 28.7] | 36 | 32.3 [17.7, 54.5] |
| reference run 1 | version 1, pipeline's name, the run's own volume | 37 | 17 | 19.5 [7.8, 28.7] | 36 | 24.6 [16.0, 54.5] |
| reference run 1 | version 2, pipeline's name, the run's own volume | 37 | 17 | 19.2 [9.6, 28.7] | 36 | 25.3 [16.4, 52.5] |
| reference run 1 | version 1, pipeline's name, blended volume | 37 | 17 | 15.8 [8.0, 28.9] | 36 | 20.7 [15.7, 58.3] |
| reference run 1 | version 2, pipeline's name, blended volume | 37 | 17 | 14.1 [7.0, 29.7] | 36 | 20.7 [14.5, 50.4] |
| reference run 1 | version 1, true name, blended volume | 37 | 17 | 14.4 [6.7, 26.0] | 36 | 15.8 [10.4, 25.5] |
| reference run 1 | version 2, true name, blended volume | 37 | 17 | 13.1 [6.5, 20.4] | 36 | 14.4 [12.7, 20.6] |
| reference run 2 | the pipeline as it runs (its own mass and kcal) | 37 | 17 | 18.1 [10.0, 33.5] | 36 | 30.3 [16.3, 54.5] |
| reference run 2 | version 1, pipeline's name, the run's own volume | 37 | 17 | 16.9 [7.8, 29.5] | 36 | 23.3 [11.7, 54.5] |
| reference run 2 | version 2, pipeline's name, the run's own volume | 37 | 17 | 16.8 [9.6, 31.0] | 36 | 23.2 [11.7, 52.4] |
| reference run 2 | version 1, pipeline's name, blended volume | 37 | 17 | 14.3 [7.5, 26.3] | 36 | 21.3 [15.2, 55.5] |
| reference run 2 | version 2, pipeline's name, blended volume | 37 | 17 | 15.4 [7.0, 31.1] | 36 | 21.3 [14.5, 37.7] |
| reference run 2 | version 1, true name, blended volume | 37 | 17 | 14.4 [6.7, 26.0] | 36 | 15.8 [10.4, 25.5] |
| reference run 2 | version 2, true name, blended volume | 37 | 17 | 13.1 [6.5, 20.4] | 36 | 14.4 [12.7, 20.6] |
| reference run 3 | the pipeline as it runs (its own mass and kcal) | 37 | 17 | 20.0 [12.9, 32.5] | 36 | 20.8 [14.1, 28.9] |
| reference run 3 | version 1, pipeline's name, the run's own volume | 37 | 17 | 13.6 [12.4, 24.5] | 36 | 18.6 [9.2, 28.9] |
| reference run 3 | version 2, pipeline's name, the run's own volume | 37 | 17 | 18.1 [12.3, 25.6] | 36 | 18.5 [9.9, 28.9] |
| reference run 4 | the pipeline as it runs (its own mass and kcal) | 37 | 17 | 19.1 [12.7, 30.9] | 36 | 20.8 [14.1, 28.9] |
| reference run 4 | version 1, pipeline's name, the run's own volume | 37 | 17 | 12.9 [11.4, 20.0] | 36 | 18.6 [9.2, 26.7] |
| reference run 4 | version 2, pipeline's name, the run's own volume | 37 | 17 | 13.6 [11.3, 21.4] | 36 | 18.5 [9.9, 26.1] |
| frozen configuration 1 | the pipeline as it runs (its own mass and kcal) | 37 | 17 | 23.2 [19.0, 28.4] | 36 | 28.1 [21.4, 60.6] |
| frozen configuration 1 | version 1, pipeline's name, the run's own volume | 37 | 17 | 18.0 [13.2, 24.5] | 36 | 22.3 [9.4, 59.3] |
| frozen configuration 1 | version 2, pipeline's name, the run's own volume | 37 | 17 | 18.0 [13.1, 25.6] | 36 | 21.9 [9.2, 53.9] |

Evidence label: **development**. Every object is priced with a table built without itself. The runs are the reference runs of the volume stage; reference runs 1 to 4 are the source's BASE, SEG, CAP and NAM8, in that order, and frozen configuration 1 is its FROZEN1. A run has blended-volume lines only when it reads the standard capture. kcal uses the shipped energy lookup. Four more reference runs whose name equals the true name are in the source and are not shown. Intervals: 95 % percentile bootstrap over whole food families, 10000 resamples.

Source: `results/par_kcal/k7/b_cells.csv` (commit afa679d2). Table files: `docs/writeup/tables/par_kcal_pipeline_lines.csv` and `.tex`.

<!-- END GENERATED par:pipeline_lines -->

The table prices the pipeline's own name and volume with the density function, for five reference runs of the volume stage. For reference run 1 the pipeline as it runs has a mass error of 21.1 [14.0, 28.7]. Version 2 on the pipeline's name and the run's own volume has 19.2 [9.6, 28.7], on the blended volume 14.1 [7.0, 29.7], and with the true name on the blended volume 13.1 [6.5, 20.4]. The kcal errors for the same four lines are 32.3 [17.7, 54.5], 25.3 [16.4, 52.5], 20.7 [14.5, 50.4] and 14.4 [12.7, 20.6]. In every pair of rows the intervals of version 1 and version 2 overlap widely, so no difference between the two versions is claimed. The lines with the true name show the error that remains when the name is right, 13.1 for mass and 14.4 for kcal; their intervals overlap those of the lines with the pipeline's name, so the table does not show how much of the remaining error is due to the name.

<!-- BEGIN GENERATED par:names_dev -->

**Where the pipeline's names go in the version 2 table, five runs, 51 development items**

| run | items | name equals the true name (count and share [95 % CI], from the name study's own levels) | name reaches the true food's row | name reaches another food's row | name reaches no row |
|---|---|---|---|---|---|
| reference run 1 | 51 | 22 (43.1 [25.5, 61.5]) | 21 (41.2 %) | 5 (9.8 %) | 25 (49.0 %) |
| reference run 2 | 51 | 23 (45.1 [28.0, 63.0]) | 21 (41.2 %) | 3 (5.9 %) | 27 (52.9 %) |
| reference run 3 | 51 | 26 (51.0 [32.1, 70.6]) | 24 (47.1 %) | 6 (11.8 %) | 21 (41.2 %) |
| reference run 4 | 51 | 26 (51.0 [32.1, 70.6]) | 24 (47.1 %) | 6 (11.8 %) | 21 (41.2 %) |
| frozen configuration 1 | 51 | 25 (49.0 [30.4, 67.4]) | 23 (45.1 %) | 3 (5.9 %) | 25 (49.0 %) |
| all five runs | 255 | - | 113 (44.3 %) | 23 (9.0 %) | 119 (46.7 %) |

Evidence label: **development**. A name reaches a row only when its normalised spelling equals the row's name. The third column is quoted from the name study's file of name levels; the last three columns are counted from the item files. The runs are those of the table of the pipeline lines.

Source: `results/par_kcal/k7/b_names_n1.csv` (commit afa679d2). Table files: `docs/writeup/tables/par_kcal_names_dev.csv` and `.tex`.

<!-- END GENERATED par:names_dev -->

The pipeline's name equals the true name for 22 to 26 of the 51 items in the five runs (43.1 to 51.0 percent). Over the 255 names of the five runs, 113 (44.3 %) reach the row of the true food, 23 (9.0 %) the row of another food and 119 (46.7 %) no row. The names that reach another food's row are the pipeline's own errors for foods that happen to have a row (for example 'green bean' for edamame and 'mango' for peach); no table can repair them.

### 3.4 Census and second held-out scoring (sealed test)

The second scoring is at the true volume and the true name. That excludes the volume error, the mask error and the naming error of the pipeline, so its figures are errors of the density step alone.

<!-- BEGIN GENERATED par:census -->

**Census by name of the 102 held-out objects, declared before the objects were read**

| row status of the object's name | objects (census) | categories (census) | families (census) | objects (run) |
|---|---|---|---|---|
| category has a row in version 1 and in version 2 | 0 | 0 | 0 | 0 |
| category has a row in version 2 only | 22 | 10 | 8 | 22 |
| category has a row in neither version | 80 | 20 | 17 | 80 |
| category has a row in version 1 only | 0 | 0 | 0 | 0 |
| all | 102 | 30 | 24 | 102 |

Evidence label: **sealed test**. The census was made from ids, categories and families and the two frozen tables alone; no weight, volume, kcal, density or flag was read for it. One family has objects in two statuses, so the families of the statuses add to more than the families of the list.

Source: `results/par_kcal/heldout2/census_names.json` (commit 56bc8f03), `results/par_kcal/heldout2/endpoints.json` (commit 58eb7b2b). Table files: `docs/writeup/tables/par_kcal_census.csv` and `.tex`.

<!-- END GENERATED par:census -->

None of the 102 objects belongs to a category with a version 1 row. 22 objects in 10 categories (8 families) belong to a category to which version 2 added a row built from 1 or 3 objects. 80 objects in 20 categories (17 families) belong to a category with no row in either version. The expectation written before the census, that most objects would have a row, was wrong.

<!-- BEGIN GENERATED par:census_categories -->

**The 30 categories of the held-out objects and whether the frozen tables hold a row for them**

| category | family (merged categories) | objects | row in version 1 | row in version 2 | status |
|---|---|---|---|---|---|
| Biscuits | Biscuits | 7 | no | no | no row |
| Brownies | Brownies | 3 | no | no | no row |
| Burrito | Burrito | 3 | no | no | no row |
| Cereal bars | Cereal bars + Nutrition bars | 3 | no | no | no row |
| Chicken_Nugget | Chicken_Nugget + Chicken_breast + Chicken_tender + Chicken_thighs + Chicken_wings | 7 | no | no | no row |
| Chicken_tender | Chicken_Nugget + Chicken_breast + Chicken_tender + Chicken_thighs + Chicken_wings | 5 | no | no | no row |
| Chocolate | Chocolate | 2 | no | no | no row |
| Frankfurter_Sandwich | Frankfurter_Sandwich | 4 | no | no | no row |
| French_Fry | French_Fry | 1 | no | no | no row |
| French_toast | French_toast | 4 | no | no | no row |
| Fried mushrooms | Fried mushrooms | 4 | no | no | no row |
| Gyoza | Gyoza | 4 | no | no | no row |
| Nutrition bars | Cereal bars + Nutrition bars | 1 | no | no | no row |
| Peanut butter and jelly sandwiches | Peanut butter and jelly sandwiches + Sandwich | 5 | no | no | no row |
| Quesadilla | Quesadilla | 5 | no | no | no row |
| Quickbread | Quickbread | 4 | no | no | no row |
| Sandwich | Peanut butter and jelly sandwiches + Sandwich | 4 | no | no | no row |
| Sushi | Sushi | 6 | no | no | no row |
| Taco | Taco | 4 | no | no | no row |
| Tortilla_Chips | Tortilla_Chips | 4 | no | no | no row |
| Avocado | Avocado | 4 | no | yes (3 objects) | row in version 2 only |
| Bell Pepper | Bell Pepper | 2 | no | yes (3 objects) | row in version 2 only |
| Cabbage | Cabbage | 1 | no | yes (3 objects) | row in version 2 only |
| Chicken_breast | Chicken_Nugget + Chicken_breast + Chicken_tender + Chicken_thighs + Chicken_wings | 1 | no | yes (3 objects) | row in version 2 only |
| Chicken_thighs | Chicken_Nugget + Chicken_breast + Chicken_tender + Chicken_thighs + Chicken_wings | 3 | no | yes (3 objects) | row in version 2 only |
| Chicken_wings | Chicken_Nugget + Chicken_breast + Chicken_tender + Chicken_thighs + Chicken_wings | 3 | no | yes (3 objects) | row in version 2 only |
| Cucumber | Cucumber | 1 | no | yes (1 object) | row in version 2 only |
| Edamame | Edamame | 2 | no | yes (1 object) | row in version 2 only |
| Green_Bean | Green_Bean | 3 | no | yes (3 objects) | row in version 2 only |
| Peach | Peach | 2 | no | yes (1 object) | row in version 2 only |

Evidence label: **sealed test**. Counted from names alone before the run.

Source: `results/par_kcal/heldout2/census_names.csv` (commit 56bc8f03). Table files: `docs/writeup/tables/par_kcal_census_categories.csv` and `.tex`.

<!-- END GENERATED par:census_categories -->

<!-- BEGIN GENERATED par:second_mass -->

**Second held-out scoring: mass at the true volume and the true name, mass-ok objects**

| part | group | method | objects | families | median APE [95 % CI] | mean APE [95 % CI] | 90th percentile [95 % CI] | median signed error [95 % CI] |
|---|---|---|---|---|---|---|---|---|
| first part: scorer of note A5 (97 mass-ok objects) | all mass-ok objects | shipped rule | 97 | 23 | 17.6 [10.9, 24.4] | 23.7 [16.8, 32.5] | 64.1 [32.4, 78.3] | -2.6 [-15.9, 4.9] |
| first part: scorer of note A5 (97 mass-ok objects) | all mass-ok objects | version 1 as frozen | 97 | 23 | 17.6 [10.9, 24.4] | 23.7 [16.8, 32.5] | 64.1 [32.4, 78.3] | -2.6 [-15.9, 4.9] |
| first part: scorer of note A5 (97 mass-ok objects) | all mass-ok objects | version 2 as frozen | 97 | 23 | 17.5 [10.6, 25.0] | 22.9 [16.0, 32.0] | 62.0 [31.4, 78.3] | -1.8 [-10.0, 5.4] |
| first part: scorer of note A5 (97 mass-ok objects) | foods with a row in version 2 only | shipped rule | 21 | 8 | 12.3 [2.2, 24.6] | 18.2 [6.7, 27.6] | 42.2 [17.8, 63.8] | 1.4 [-20.0, 9.8] |
| first part: scorer of note A5 (97 mass-ok objects) | foods with a row in version 2 only | version 2 as frozen | 21 | 8 | 8.2 [2.4, 25.8] | 14.9 [5.6, 23.9] | 30.8 [15.6, 60.4] | 2.7 [-1.7, 18.8] |
| first part: scorer of note A5 (97 mass-ok objects) | foods without a row in either version | shipped rule | 76 | 16 | 18.8 [11.4, 26.8] | 25.2 [16.6, 36.4] | 65.2 [29.4, 85.8] | -5.9 [-17.6, 8.0] |
| second part: leave-one-object-out of note A5.2 (96 mass-ok objects with a row) | all mass-ok objects | shipped rule | 96 | 23 | 17.7 [11.1, 25.0] | 23.9 [16.9, 32.9] | 64.2 [32.5, 78.3] | -2.4 [-15.9, 4.9] |
| second part: leave-one-object-out of note A5.2 (96 mass-ok objects with a row) | all mass-ok objects | version 2 as frozen | 96 | 23 | 17.5 [10.6, 25.6] | 23.1 [16.2, 32.3] | 62.3 [31.5, 78.3] | -1.7 [-10.0, 5.8] |
| second part: leave-one-object-out of note A5.2 (96 mass-ok objects with a row) | all mass-ok objects | leave-one-object-out row | 96 | 23 | 9.6 [5.2, 14.1] | 14.5 [10.5, 18.9] | 37.6 [24.6, 45.0] | 0.0 [-2.2, 1.4] |
| second part: leave-one-object-out of note A5.2 (96 mass-ok objects with a row) | foods with a row in version 2 only | shipped rule | 21 | 8 | 12.3 [2.2, 24.6] | 18.2 [6.7, 27.6] | 42.2 [17.8, 63.8] | 1.4 [-20.0, 9.8] |
| second part: leave-one-object-out of note A5.2 (96 mass-ok objects with a row) | foods with a row in version 2 only | version 2 as frozen | 21 | 8 | 8.2 [2.4, 25.8] | 14.9 [5.6, 23.9] | 30.8 [15.6, 60.4] | 2.7 [-1.7, 18.8] |
| second part: leave-one-object-out of note A5.2 (96 mass-ok objects with a row) | foods with a row in version 2 only | leave-one-object-out row | 21 | 8 | 6.4 [1.8, 19.0] | 14.1 [5.1, 21.8] | 39.3 [12.6, 53.1] | 2.1 [0.0, 18.9] |
| second part: leave-one-object-out of note A5.2 (96 mass-ok objects with a row) | foods without a row in either version | shipped rule | 75 | 16 | 19.0 [11.6, 26.8] | 25.4 [16.8, 37.0] | 65.2 [29.9, 85.8] | -6.2 [-18.1, 9.1] |
| second part: leave-one-object-out of note A5.2 (96 mass-ok objects with a row) | foods without a row in either version | leave-one-object-out row | 75 | 16 | 10.1 [5.5, 14.3] | 14.7 [10.1, 20.0] | 36.7 [22.9, 45.0] | -2.1 [-3.1, -0.9] |

Evidence label: **sealed test**. Version 1 equals the shipped rule on every object because no held-out object's food has a version 1 row. The leave-one-object-out row is built by the frozen recipe of version 2 from all other pool objects and is cross-fitted inside these objects; in the group without a version 2 row its rows come from held-out objects only. Intervals: 95 % percentile bootstrap over whole food families, 10000 resamples.

Source: `results/par_kcal/heldout2/cells.csv` (commit 58eb7b2b), `results/par_kcal/heldout2/loo/cells.csv` (commit 58eb7b2b). Table files: `docs/writeup/tables/par_kcal_second_mass.csv` and `.tex`.

<!-- END GENERATED par:second_mass -->

Part one scores the frozen functions on the 97 mass-ok objects. Version 1 equals the shipped rule on every object, because no object's food has a version 1 row. Version 2 differs from the shipped rule only on the 21 objects of foods with a version 2 row. On all 97 objects it has 17.5 [10.6, 25.0] against 17.6 [10.9, 24.4], and on the 21 objects 8.2 [2.4, 25.8] against 12.3 [2.2, 24.6]; the word is NO RESOLVABLE DIFFERENCE in both; for the cell of 21 objects (8 families) that is what note A5.2 expected. Version 2 as a table is therefore neither confirmed nor refuted by this run.

Part two scores the leave-one-object-out row. For each object the table is built by the frozen recipe from all other pool objects, so the object never trains and its category mates do. On 96 mass-ok objects in 23 families the median APE is 9.6 [5.2, 14.1] against 17.7 [11.1, 25.0] for the shipped rule. The difference of the medians is -8.13 [-16.51, -2.48] and the word is BETTER. The same row beats version 2 as frozen (17.5 [10.6, 25.6]), word BETTER. It is confirmed that a density row built by the frozen recipe from the other objects of the same food roughly halves the mass error at the true volume and the true name, for a new object of a food that has measured objects. The leave-one-out figure is cross-fitted inside these objects.

![Median absolute error of the mass in the second held-out scoring](figures/par_kcal_mass_error_second.png)

Chart 1. Median APE of the mass at the true volume and the true name in the second held-out scoring (96 mass-ok objects in 23 families), for the shipped rule, version 2 as frozen and the leave-one-object-out row, with 95 % percentile bootstrap intervals over whole food families (10000 resamples). Version 2 equals the shipped rule for foods without a row and is not drawn there. Source: `results/par_kcal/heldout2/loo/cells.csv`. Regenerate with `python pipeline/tools/writeup_par_kcal.py --figures`.

<!-- BEGIN GENERATED par:second_paired -->

**Second held-out scoring: paired differences of the median absolute error of the mass (negative favours the first method)**

| part | comparison | group | objects | families | median APE, first | median APE, second | difference of medians [95 % CI] | median of per-object differences [95 % CI] | word |
|---|---|---|---|---|---|---|---|---|---|
| first part | version 2 minus shipped rule | all mass-ok objects | 97 | 23 | 17.5 | 17.6 | -0.13 [-4.17, 2.41] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE |
| first part | version 1 minus shipped rule | all mass-ok objects | 97 | 23 | 17.6 | 17.6 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE |
| first part | version 2 minus version 1 | all mass-ok objects | 97 | 23 | 17.5 | 17.6 | -0.13 [-4.17, 2.41] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE |
| first part | version 2 minus shipped rule | foods with a row in version 2 only | 21 | 8 | 8.2 | 12.3 | -4.11 [-13.89, 7.64] | -2.11 [-9.21, 1.02] | NO RESOLVABLE DIFFERENCE |
| second part | leave-one-object-out row minus shipped rule | all mass-ok objects | 96 | 23 | 9.6 | 17.7 | -8.13 [-16.51, -2.48] | -7.16 [-14.09, -2.81] | BETTER |
| second part | leave-one-object-out row minus version 2 | all mass-ok objects | 96 | 23 | 9.6 | 17.5 | -7.97 [-16.49, -2.47] | -5.75 [-10.84, -1.22] | BETTER |
| second part | leave-one-object-out row minus shipped rule | foods with a row in version 2 only | 21 | 8 | 6.4 | 12.3 | -5.91 [-15.20, 6.61] | -1.79 [-9.90, 1.10] | NO RESOLVABLE DIFFERENCE |
| second part | leave-one-object-out row minus version 2 | foods with a row in version 2 only | 21 | 8 | 6.4 | 8.2 | -1.80 [-6.76, 1.80] | 0.06 [-3.62, 0.57] | DISAGREE |
| second part | leave-one-object-out row minus shipped rule | foods without a row in either version | 75 | 16 | 10.1 | 19.0 | -8.87 [-17.51, -2.76] | -8.26 [-16.39, -4.59] | BETTER |

Evidence label: **sealed test**. Same objects for both methods, same family draws. The word is BETTER only when the interval of the difference of medians lies entirely below zero and the median of the per-object differences is negative; WORSE is the mirror image; DISAGREE when the two point estimates have opposite signs; otherwise NO RESOLVABLE DIFFERENCE. Intervals: 95 % percentile bootstrap over whole food families, 10000 resamples.

Source: `results/par_kcal/heldout2/paired.csv` (commit 58eb7b2b), `results/par_kcal/heldout2/loo/paired.csv` (commit 58eb7b2b). Table files: `docs/writeup/tables/par_kcal_second_paired.csv` and `.tex`.

<!-- END GENERATED par:second_paired -->

In the foods without a version 2 row the leave-one-out row has 10.1 [5.5, 14.3] against 19.0 [11.6, 26.8] for the shipped rule (75 objects in 16 families), word BETTER. In the 21 objects of foods with a version 2 row it has 6.4 [1.8, 19.0]; with 8 families its words against the shipped rule and against version 2 are NO RESOLVABLE DIFFERENCE and DISAGREE.

The shipped rule on foods without a row has 18.8 [11.4, 26.8] on 76 mass-ok objects in 16 families, against the expected 8 to 14 and the 8.4 of the first held-out scoring. The first held-out foods were chosen as single easy items; these are mostly composite and piece-type foods such as sandwiches, sushi, tacos, bars and nuggets. The figure of about 10 percent on new foods does not carry over to such foods and must not be quoted for them. A correction recorded in the track's document: the 76 objects are mass-ok objects of 19 of the 20 categories without a row, because the single French_Fry object is not mass-ok; on all 80 weighed objects of the 20 categories the shipped rule has 19.4 [11.9, 28.0].

<!-- BEGIN GENERATED par:second_kind -->

**Second held-out scoring: mass at the true volume by shipped kind, mass-ok objects with a leave-one-object-out row**

| shipped kind | method | objects | families | median APE [95 % CI] | interval meaningful |
|---|---|---|---|---|---|
| pieces | shipped rule | 60 | 15 | 17.7 [10.6, 25.0] | yes |
| pieces | version 2 as frozen | 60 | 15 | 18.1 [10.6, 26.2] | yes |
| pieces | leave-one-object-out row | 60 | 15 | 7.7 [5.2, 12.3] | yes |
| pile | shipped rule | 9 | 3 | 34.4 [18.1, 82.8] | no (fewer than 5 families) |
| pile | version 2 as frozen | 9 | 3 | 34.4 [7.9, 82.8] | no (fewer than 5 families) |
| pile | leave-one-object-out row | 9 | 3 | 29.8 [3.2, 40.8] | no (fewer than 5 families) |
| single (whole items) | shipped rule | 7 | 3 | 2.2 [1.4, 6.1] | no (fewer than 5 families) |
| single (whole items) | version 2 as frozen | 7 | 3 | 1.8 [0.1, 2.4] | no (fewer than 5 families) |
| single (whole items) | leave-one-object-out row | 7 | 3 | 1.8 [0.4, 2.2] | no (fewer than 5 families) |
| solid | shipped rule | 20 | 2 | 16.9 [14.6, 62.6] | no (fewer than 5 families) |
| solid | version 2 as frozen | 20 | 2 | 17.5 [16.5, 62.6] | no (fewer than 5 families) |
| solid | leave-one-object-out row | 20 | 2 | 14.0 [13.0, 28.7] | no (fewer than 5 families) |

Evidence label: **sealed test**. Cells with fewer than 5 families are printed with their numbers and are not assessed. Intervals: 95 % percentile bootstrap over whole food families, 10000 resamples.

Source: `results/par_kcal/heldout2/loo/cells.csv` (commit 58eb7b2b). Table files: `docs/writeup/tables/par_kcal_second_kind.csv` and `.tex`.

<!-- END GENERATED par:second_kind -->

The gain sits in the piece-type foods: 7.7 [5.2, 12.3] for the leave-one-out row against 17.7 [10.6, 25.0] for the shipped rule on 60 objects in 15 families. The other kinds have 2 or 3 families each and are not assessed.

![Median absolute error of the mass by shipped kind in the second held-out scoring](figures/par_kcal_mass_error_kind.png)

Chart 2. The same comparison by the kind the shipped rule gives the food. Open markers are cells with fewer than 5 families, where the interval is not meaningful. Intervals as in Chart 1. Source: `results/par_kcal/heldout2/loo/cells.csv`.

<!-- BEGIN GENERATED par:second_coverage -->

**Second held-out scoring: share of the mass-ok objects whose sheet weight lies inside the stated 80 % mass range**

| part | group | method | range taken from | half-width h | objects | families | inside | share inside [95 % CI] | nominal 80 % inside the interval |
|---|---|---|---|---|---|---|---|---|---|
| first part | all mass-ok objects | version 1 as frozen | shipped rule's half-width | 0.260 | 97 | 23 | 65 of 97 | 67.0 % [51.8, 80.7] | yes |
| first part | all mass-ok objects | version 2 as frozen | row's or shipped rule's half-width, by object | - | 97 | 23 | 67 of 97 | 69.1 % [54.6, 80.6] | yes |
| first part | foods with a row in version 2 only | version 1 as frozen | shipped rule's half-width | 0.260 | 21 | 8 | 16 of 21 | 76.2 % [50.0, 100.0] | yes |
| first part | foods with a row in version 2 only | version 2 as frozen | row's half-width | 0.164 | 21 | 8 | 13 of 21 | 61.9 % [37.5, 88.2] | yes |
| first part | foods without a row in either version | version 1 as frozen | shipped rule's half-width | 0.260 | 76 | 16 | 49 of 76 | 64.5 % [46.5, 80.6] | yes |
| first part | foods without a row in either version | version 2 as frozen | shipped rule's half-width | 0.284 | 76 | 16 | 54 of 76 | 71.1 % [52.9, 85.2] | yes |
| second part | all mass-ok objects | leave-one-object-out row | row's half-width | 0.164 | 96 | 23 | 65 of 96 | 67.7 % [54.9, 80.7] | yes |
| second part | all mass-ok objects | version 2 as frozen | row's or shipped rule's half-width, by object | - | 96 | 23 | 66 of 96 | 68.8 % [53.9, 80.5] | yes |
| second part | foods with a row in version 2 only | leave-one-object-out row | row's half-width | 0.164 | 21 | 8 | 13 of 21 | 61.9 % [37.5, 88.2] | yes |
| second part | foods with a row in version 2 only | version 2 as frozen | row's half-width | 0.164 | 21 | 8 | 13 of 21 | 61.9 % [37.5, 88.2] | yes |
| second part | foods without a row in either version | leave-one-object-out row | row's half-width | 0.164 | 75 | 16 | 52 of 75 | 69.3 % [54.7, 83.8] | yes |
| second part | foods without a row in either version | version 2 as frozen | shipped rule's half-width | 0.284 | 75 | 16 | 53 of 75 | 70.7 % [52.1, 85.1] | yes |

Evidence label: **sealed test**. The ranges were fitted on development objects and not re-fitted on these objects. A range for a value v is [v exp(-h), v exp(h)]. Intervals: 95 % percentile bootstrap over whole food families, 10000 resamples.

Source: `results/par_kcal/heldout2/coverage.csv` (commit 58eb7b2b), `results/par_kcal/heldout2/loo/coverage.csv` (commit 58eb7b2b). Table files: `docs/writeup/tables/par_kcal_second_coverage.csv` and `.tex`.

<!-- END GENERATED par:second_coverage -->

The stated 80 % mass ranges held the sheet weight for 69.1 % [54.6, 80.6] of the 97 objects with version 2 and for 67.7 % [54.9, 80.7] of the 96 objects with the leave-one-out row. Both intervals reach 80 % only at their upper end. Version 1's range, the shipped rule's half-width of 0.260, held it for 67.0 % [51.8, 80.7]. The half-widths were fitted on development objects and are too narrow for new objects. Nothing was changed; a table built from now on needs wider ranges, and that recalibration will be labelled as made after this look.

![Share of objects inside the stated 80 % range in the second held-out scoring](figures/par_kcal_coverage_second.png)

Chart 3. Share of the mass-ok objects whose sheet weight lies inside the stated 80 % mass range, against the nominal 80 % (dashed line). Version 1 and version 2 use the 97 objects of part one and the leave-one-object-out row the 96 objects of part two. Intervals as in Chart 1. Sources: `results/par_kcal/heldout2/coverage.csv` and `results/par_kcal/heldout2/loo/coverage.csv`.

<!-- BEGIN GENERATED par:second_kcal -->

**Second held-out scoring: kcal at the true volume and the true name (shipped energy lookup), objects without a suspect weight**

| group | method | objects | families | median APE [95 % CI] | median signed error [95 % CI] |
|---|---|---|---|---|---|
| all objects without a suspect weight | shipped rule | 87 | 20 | 20.0 [16.1, 34.5] | -12.2 [-23.3, 1.6] |
| all objects without a suspect weight | version 2 as frozen | 87 | 20 | 19.9 [15.9, 34.5] | -8.3 [-22.8, 1.9] |
| all objects without a suspect weight | leave-one-object-out row | 87 | 20 | 11.6 [6.8, 22.6] | -1.9 [-9.3, 1.2] |
| foods with a row in version 2 only | shipped rule | 15 | 5 | 6.8 [1.7, 18.1] | 0.8 [-18.1, 5.5] |
| foods with a row in version 2 only | version 2 as frozen | 15 | 5 | 5.2 [2.4, 10.0] | 2.7 [-5.8, 8.2] |
| foods with a row in version 2 only | leave-one-object-out row | 15 | 5 | 3.6 [1.8, 11.1] | 1.8 [0.0, 6.5] |
| foods without a row in either version | shipped rule | 72 | 16 | 24.2 [17.9, 42.2] | -15.9 [-30.3, 2.2] |
| foods without a row in either version | leave-one-object-out row | 72 | 16 | 13.0 [10.7, 25.6] | -3.7 [-12.5, 0.6] |

Evidence label: **sealed test**. Objects with a leave-one-object-out row only. The sheet kcal is the dataset's own nutrition-table value times the weight, so these figures measure agreement with that table. Intervals: 95 % percentile bootstrap over whole food families, 10000 resamples.

Source: `results/par_kcal/heldout2/loo/cells.csv` (commit 58eb7b2b). Table files: `docs/writeup/tables/par_kcal_second_kcal.csv` and `.tex`.

<!-- END GENERATED par:second_kcal -->

At the true volume and the true name, the leave-one-out row has a kcal error of 11.6 [6.8, 22.6] against 20.0 [16.1, 34.5] for the shipped rule (87 objects in 20 families). Without a row the figures are 13.0 [10.7, 25.6] against 24.2 [17.9, 42.2] (72 objects in 16 families). The kcal lines were descriptive lines of the declared scoring and not endpoints, and they measure agreement with the dataset's own nutrition table.

<!-- BEGIN GENERATED par:expectations -->

**Expectations written before the objects were read, against the results of the second held-out scoring**

| note | what | band declared before the reading | value | cell | inside or outside |
|---|---|---|---|---|---|
| A5 item 6 | objects in a category with a row (version 1 or 2) | most of the 102 objects | 22 | 102 objects | outside |
| A5 item 6 | version 2, median APE of the mass, foods with a version 2 row | 5 to 9 | 8.2 | n 21, 8 fam | inside |
| A5 item 6 | shipped rule on the same objects | 9 to 14 | 12.3 | n 21, 8 fam | inside |
| A5 item 6 | version 2 minus shipped rule, word | BETTER if at least 12 families | NO RESOLVABLE DIFFERENCE | 8 fam | does not apply |
| A5.2 (ii) | version 2 minus shipped rule, word | no resolvable word with 8 families | NO RESOLVABLE DIFFERENCE | 8 fam | inside |
| A5 item 6 | version 1, median APE of the mass, foods with a row in both versions | 5 to 9 | no value | 0 objects | no value |
| A5 item 6 | version 1 minus shipped rule, word | BETTER | no word | 0 objects | no value |
| A5 item 6 | version 2, share inside the 80 % mass range | 68 to 82 % | 69.1 % | n 97, 23 fam | inside |
| A5 item 6 | shipped rule on the foods without a row | 8 to 14 if at least 10 objects | 18.8 | n 76, 16 fam | outside |
| A5.2 point 4 | shipped rule on the objects of the leave-one-out endpoint | 10 to 18 | 17.7 | n 96, 23 fam | inside |
| A5.2 point 4 | leave-one-object-out row, median APE of the mass | 5 to 10 | 9.6 | n 96, 23 fam | inside |
| A5.2 point 4 | leave-one-object-out row minus shipped rule, word | BETTER if at least 12 families | BETTER | 23 fam | inside |
| A5.2 point 4 | leave-one-object-out row, share inside the 80 % mass range | 65 to 82 % | 67.7 % | n 96, 23 fam | inside |

Evidence label: **sealed test**. Inside and outside are the files' own flags (holds true or false); a row marked 'does not apply' has a condition that was not met, and 'no value' has no object. The row of note A5.2 (ii) compares the word printed in the file with the note, because the file holds no flag for it. Values are printed as the source tables print them.

Source: `results/par_kcal/heldout2/endpoints.json` (commit 58eb7b2b), `results/par_kcal/heldout2/loo/endpoints.json` (commit 58eb7b2b). Table files: `docs/writeup/tables/par_kcal_expectations.csv` and `.tex`.

<!-- END GENERATED par:expectations -->

Two expectations fell outside their bands: the number of objects with a row (22, expected to be most of the 102) and the shipped rule on foods without a row (18.8, expected 8 to 14). One condition did not apply, because the cell has 8 families, and two have no value, because the declared test of version 1 had no object. The other expectations fell inside their bands.

### 3.5 The vocabulary map (development)

A vocabulary map is a list of aliases for the rows of the density table: synonyms, regional names, spelling variants, menu or shop names, abbreviations, and narrower names of a food whose row is plainly its class. This one has 249 aliases for 64 rows. It was written blind, from the row names and general knowledge of how foods are called and never from names that the pipeline produced, because the foods of the sealed test sets are among the rows and a map that had seen the pipeline's names for them could not be used there. 301 candidates were written. A guard that requires the alias to have the same shipped kind as the row's own name stopped 45 of them, and a second pass that asked which other food each alias could name removed 7 of the rest, which leaves 249.

<!-- BEGIN GENERATED par:vocab_rule -->

**The vocabulary map: the rule declared before the check, and its verdict**

| block of the map | aliases | rows sent to the true food's row (right) | rows sent to another food's row (wrong) | verdict |
|---|---|---|---|---|
| synonyms, spelling variants, regional and menu names, abbreviations | 59 | 63 | 112 | removed (wrong rows exceed right rows) |
| narrower names pointing to a generic row ('kind-of') | 190 | 9 | 23 | removed (wrong rows exceed right rows) |
| map after the rule | 0 | - | - | 249 aliases removed |

Evidence label: **development**. Counted over rows with a pipeline name that the lookup by spelling does not resolve, the five runs and both plate sets together, among foods whose true category has a row. A block stays unless it sends more rows to another food's row than to the true food's row. Nothing was fitted and nothing was added to the map.

Source: `results/par_kcal/vocab/check_v0/summary.json` (commit 9a8ec1c6), `results/par_kcal/vocab/check_v0/per_alias.csv` (commit 9a8ec1c6). Table files: `docs/writeup/tables/par_kcal_vocab_rule.csv` and `.tex`.

<!-- END GENERATED par:vocab_rule -->

The rule was declared and logged before any name pair was opened: each block of the map stays unless it sends more rows to another food's row than to the true food's row. Both blocks failed, so the map was dropped and no alias is left. Three aliases ('cookie', 'brownie' and 'bread roll') account for 130 of the 135 wrong rows. In the listed cases the item's true food is another one (for example a crab cake named 'cookie'): the alias sent the name to the row of the food named, so the item got a wrong row because of the name. The rule counts such rows as wrong all the same.

<!-- BEGIN GENERATED par:vocab_landing -->

**Where the pipeline's names land in the version 2 table (spelling lookup alone), five runs together**

| plates | rows with a pipeline name | name reaches the true food's row | name reaches another food's row | name reaches no row | rows whose true food has no row |
|---|---|---|---|---|---|
| development plates | 240 | 119 (49.6 %) | 34 (14.2 %) | 87 (36.2 %) | 0 |
| validation plates | 1905 | 474 (24.9 %) | 511 (26.8 %) | 920 (48.3 %) | 0 |
| both sets | 2145 | 593 (27.6 %) | 545 (25.4 %) | 1007 (46.9 %) | 0 |

Evidence label: **development**. A row is one item named by one run; the runs are those of the table of the pipeline lines, counted together. Development plates are the older development plates, validation plates the validation plates. The files are described as plates but have no dish-type column, so no plate and bowl split could be made or checked.

Source: `results/par_kcal/vocab/check_v0/summary.json` (commit 9a8ec1c6). Table files: `docs/writeup/tables/par_kcal_vocab_landing.csv` and `.tex`.

<!-- END GENERATED par:vocab_landing -->

By spelling alone, 49.6 % of the names reach the row of the true food on the 21 older development plates (240 rows) and 24.9 % on the 95 validation plates (1905 rows). On the validation plates 26.8 % reach the row of another food and 48.3 % reach no row. The table used for the check has 75 rows: the 55 rows of version 2 and a placeholder row for each of the 20 held-out categories that have none.

![Where the pipeline's names land](figures/par_kcal_names_landing.png)

Chart 4. Where the pipeline's names land in the density table by spelling alone (the row of the true food, the row of another food, no row), for the development and validation plates, per run and for the five runs together. The number of rows with a name is in brackets. Source: `results/par_kcal/vocab/check_v0/summary.json`.

### 3.6 The two descriptive lines delivered for the second sealed set

For the second sealed set [CONFIRM-2] the track delivered one command, `pipeline/eval/par_kcal_lines.py price`, that prices rows of a name and a volume. The two descriptive lines named before the held-out reading are version 2 as frozen, with version 1 next to it, and the leave-one-object-out row:

- **Version 2 as frozen** (`--line v2`, with version 1 next to it as `--line v1`). A name has a measured row only when its normalised spelling equals a row's name; every other name is priced by the shipped rule. The alias map is not used.
- **Measured category density, leave-one-object-out** (`--line loo`). It prices a new object of a known category, not a new family, and it is not a frozen version. The item is priced by the recipe of version 2 with a table built from all pool objects except the item's own object.

The interface is a csv with the columns row_id, name, volume_ml and object_id. The output holds the mass in grams, the kcal by the shipped energy lookup, an 80 % kcal range (kcal_lo and kcal_hi) and a column that names the row or the shipped rule that priced the item. The pipeline's name is taken as given, and the volume is the volume the function multiplies by a density.

The object-id rule: for the leave-one-out line the object id is the id of the item's true mesh, and it selects the table that leaves that object out. An empty id gives the full table of all 345 pool objects, labelled as fitted on every pool object, with no pool object left to test it. An id that the pack does not hold is an error, and nothing is priced.

The range label: the range holds the spread of the density function and of the kcal-per-100-g lookup at the volume given, as measured at the true volume on development objects. It holds no volume error, because the given volume is taken as exact. For the leave-one-out line the half-widths are those of version 2, estimated from leave-one-object-out residuals of the 243 development objects, and they are not re-estimated.

<!-- BEGIN GENERATED par:lines_proofs -->

**The two descriptive lines delivered for the second sealed set: what was proved about the command**

| proof | what it shows | result |
|---|---|---|
| 1 | The pack of leave-one-object-out tables built a second time on another interpreter has the same bytes and the same hash | pass |
| 2 | The leave-one-out line prices the 102 held-out objects exactly as the scorer's leave-one-out masses (102 of 102 within tolerance); identical on two interpreters | pass |
| 3 | With an empty object id the full table prices the objects (the object id selects the table) | pass |
| 4 | The version 1 and version 2 lines reproduce the scorer's masses of the 102 objects (102 of 102 each) | pass |
| 5 | The four call forms run and give identical bytes on two interpreters | pass |
| 6 | The tests pass on both interpreters and both freeze files verify | pass |
| all | every proof | pass |

Evidence label: **no accuracy result (engineering proofs)**. The proofs concern the delivered command and its pack of tables, not the accuracy of the lines on the sealed set.

Source: `results/par_kcal/lines/gates_real.json` (commit f005ee1e). Table files: `docs/writeup/tables/par_kcal_lines_proofs.csv` and `.tex`.

<!-- END GENERATED par:lines_proofs -->

PENDING: the sealed results of these two lines on the second sealed set. That set is not scored yet. The numbers will come from the separate evaluation of the second sealed set, and the file they will come from is not recorded here. No number of the two lines on that set is stated in this file.

## 4. What it means for the pipeline, and what limits it

**Meaning.**

- At the true volume and the true name the shipped density rule is off by a median of 10.6 percent on the development objects and 8.4 on the first held-out objects. On foods without a row of the second held-out set, mostly composite and piece-type foods, it is off by 18.8 [11.4, 26.8].
- A density row built by the frozen recipe from other objects of the same food roughly halves that error: 9.6 against 17.7 for a new object of a food in the table. The gain sits in the piece-type foods.
- A table with a measured row for every food of the pool (the full table of 345 objects) is justified by this clean test of its recipe. No pool object is left to test that table itself, and the figure that stands for it is the leave-one-out figure: about 10 percent mass error at the true volume and the true name for a new object of a food in the table, and about 18 percent without a row for foods of this kind.
- At pipeline level the gain is bounded by the name. On the validation plates the pipeline's name reaches the row of the true food for 24.9 % of the items (27.6 % on both plate sets), so a row-based gain can apply to about a quarter of the items now. An item whose name reaches no row is priced by the shipped rule, and an item whose name reaches another food's row gets that food's density.
- The stated 80 % ranges are too narrow for new objects.

**Limits.**

- Everything is simulated except two weighed real scans, which supply no number here. The second held-out scoring is at the true volume and the true name. That excludes the volume error of the pipeline (scan noise, pose drift, reconstruction), the mask error and the naming error. The figures are errors of the density step alone, a floor for the item error and not an estimate of the pipeline's error on real meals.
- Few families. Cells with fewer than 5 families are not assessed, and the kinds pile, single and solid have 2 or 3 families each. Four development categories rest on one mass-ok object.
- Cross-fitting. The leave-one-out figure is cross-fitted inside the 102 objects. Objects of one category that resemble each other closely would make it optimistic for a food whose new object differs more.
- Decided after a look. Version 2 (its mass-ok population, its merge of families and its rows for every food of the universe), the pipeline-as-it-runs lines, the name statistics and the vocabulary map are development results. The leave-one-out endpoint was added after the census, before any value was read.
- The kcal truth is the dataset's own nutrition-table value times the weight, so every kcal figure is agreement with that table.
- The shipped table's rows were partly shaped on this dataset's categories, which favours the shipped rule in every comparison here. The pool keeps densities of 0.25 to 1.3 g/mL only.
- The name check could not separate plates from bowls: its files are described as plates and have no dish-type column.

## 5. Negative results and things that did not work

- No name-only density estimator beat the shipped table for a food without a measured row: 13 were tried, none was BETTER and 8 were WORSE.
- Version 2 as a table is neither confirmed nor refuted by the second held-out scoring: with 8 families its word is NO RESOLVABLE DIFFERENCE. Only the recipe that built it is confirmed.
- The first held-out figure of 8.4 for the shipped rule does not carry over to the second held-out set, where it is 18.8 on foods without a row.
- The stated 80 % mass ranges covered 69.1 % and 67.7 % of the objects, below the nominal 80 %.
- The vocabulary map failed the rule declared before the check, in both blocks, and was dropped: 249 aliases removed, none left.
- Step (c) of the name lookup, which matches describing words (for example 'grilled chicken breast'), was removed by its own rule declared before the numbers existed. Over the 119 names that the spelling lookup does not resolve it sent 1 name to the row of the true food and 8 to the row of another food.
- The declared test of version 1 on the second held-out set had no object and was withdrawn. The expectation that most of the 102 objects would have a row was wrong (22 of 102).
- The weighed real session never took place. The read-out tool for it exists (`docs/KCAL_SESSION.md`) and was only rehearsed on the two real development scans; no number of this file is a result on real data.

## 6. What exists as code and files

The track's code is under `pipeline/eval/` (modules `par_kcal_*.py`), its runners under `scripts/` and its result files under `results/par_kcal/`. Its document is `docs/KCAL_STAGE.md` (the declaration, the stages and the dated notes); the read-out tool for a weighed session is described in `docs/KCAL_SESSION.md`.

| item | where | commit |
|---|---|---|
| version 1, frozen (17 hashed files) | `results/par_kcal/frozen/` | `56eeedee` |
| version 2, frozen (13 hashed files) | `results/par_kcal/v2/` | `c0c9754d` |
| notes A5, A5.1, A5.2 | `docs/KCAL_STAGE.md`, section Amendments | `a1e856cd`, `3b3d16b1`, `811b2469` |
| id list of the 102 held-out objects | `results/par_kcal/heldout2/ids_102.json` | `f7883329` |
| census by name | `results/par_kcal/heldout2/census_names.csv` | `56bc8f03` |
| second held-out scoring, run commit and outputs | `results/par_kcal/heldout2/` and `heldout2/loo/` | `3c07dea6`, `58eb7b2b` |
| the two descriptive lines and their pack | `results/par_kcal/lines/` | `f005ee1e` |

Commands, run from the repository root with the repository root and `pipeline/` on the Python path:

```
python -m eval.par_kcal_v2 verify            # the 13 files of version 2 match their hashes
python -m eval.par_kcal_heldout verify       # the 17 files of version 1 match their hashes
scripts/par_kcal_heldout.sh <freeze commit> <test rows> <development rows> <output directory>
scripts/par_kcal_heldout2x.sh score <run commit>
python pipeline/eval/par_kcal_lines.py price --line v2  --in items.csv --out priced.csv
python pipeline/eval/par_kcal_lines.py price --line loo --pack results/par_kcal/lines/pack_345.json --in items.csv --out priced.csv
```

The pricing command also needs four files of the gitignored `data/` directory (the density and nutrition tables); they are not committed. This file's tables and charts:

```
python pipeline/tools/writeup_par_kcal.py --write           # blocks of this file and docs/writeup/tables/par_kcal_*.csv and .tex
python pipeline/tools/writeup_par_kcal.py --check           # exit 1 if a block, a table file or a chart file differs
python pipeline/tools/writeup_par_kcal.py --check-numbers   # exit 1 if a number of the prose is not in a listed source
python pipeline/tools/writeup_par_kcal.py --figures         # docs/writeup/figures/par_kcal_*.pdf and .png (needs matplotlib)
python -m pytest pipeline/tests/test_writeup_par_kcal.py
```

## 7. Open questions and "not recorded"

- PENDING: the sealed results of the two descriptive lines on the second sealed set. The file is not recorded here.
- Not done: the weighed real session. There is no real-data result for density or calories beyond the two rehearsal scans, which carry no claim.
- Not recorded in the files used: what each reference run of the volume stage changes relative to the shipped pipeline, and whether any single-food development scene of the pipeline lines shows a bowl.
- Open: whether wider ranges, fitted from now on, reach the nominal 80 % on objects that were not used to fit them. No such object is left in the pool.
- Open: an independent kcal truth. The sheet kcal is the dataset's nutrition-table value times the weight, so the kcal figures cannot show an error of that table.
- Open: how the measured rows behave for foods outside the pool's density range of 0.25 to 1.3 g/mL.
- Licence: several result files of the track hold per-object sheet weights, volumes and kcal of dataset objects (MetaFood3D, CC BY-NC 4.0; the terms are in `docs/DATA_ATTRIBUTION.md`), and the pack of the lines holds the ids of the 345 pool objects. A licence check of the per-object files and of the pack is still open before any push. This file copies none of them.

## 8. Sources

Every number of the prose above is found in one of these files at the printed precision, and every generated table is written from them.

<!-- BEGIN GENERATED par:sources -->

- `docs/DATA_ATTRIBUTION.md` (commit aa8c7679)
- `docs/KCAL_SESSION.md` (commit 17fcdfc3)
- `docs/KCAL_STAGE.md` (commit 6a7a9984)
- `results/par_kcal/frozen/halfwidths.json` (commit f634e24d)
- `results/par_kcal/heldout/endpoints.json` (commit 3918f89b)
- `results/par_kcal/heldout/h1_cells.csv` (commit 3918f89b)
- `results/par_kcal/heldout/h2_summary.json` (commit 3918f89b)
- `results/par_kcal/heldout/tables.md` (commit 3918f89b)
- `results/par_kcal/heldout2/cells.csv` (commit 58eb7b2b)
- `results/par_kcal/heldout2/census_names.csv` (commit 56bc8f03)
- `results/par_kcal/heldout2/census_names.json` (commit 56bc8f03)
- `results/par_kcal/heldout2/coverage.csv` (commit 58eb7b2b)
- `results/par_kcal/heldout2/endpoints.json` (commit 58eb7b2b)
- `results/par_kcal/heldout2/loo/cells.csv` (commit 58eb7b2b)
- `results/par_kcal/heldout2/loo/coverage.csv` (commit 58eb7b2b)
- `results/par_kcal/heldout2/loo/endpoints.json` (commit 58eb7b2b)
- `results/par_kcal/heldout2/loo/paired.csv` (commit 58eb7b2b)
- `results/par_kcal/heldout2/loo/tables.md` (commit 58eb7b2b)
- `results/par_kcal/heldout2/paired.csv` (commit 58eb7b2b)
- `results/par_kcal/heldout2/tables.md` (commit 58eb7b2b)
- `results/par_kcal/k0a/tables.md` (commit 1a99bd3d)
- `results/par_kcal/k1/tables.md` (commit 774d3d79)
- `results/par_kcal/k7/a_cells.csv` (commit 6bdabda8)
- `results/par_kcal/k7/a_paired.csv` (commit 6bdabda8)
- `results/par_kcal/k7/b_cells.csv` (commit afa679d2)
- `results/par_kcal/k7/b_names_n1.csv` (commit afa679d2)
- `results/par_kcal/lines/AFTER_READING.md` (commit f005ee1e)
- `results/par_kcal/lines/README.md` (commit bd68f899)
- `results/par_kcal/lines/gates_real.json` (commit f005ee1e)
- `results/par_kcal/v2/halfwidths.json` (commit c0c9754d)
- `results/par_kcal/vocab/README.md` (commit 0cffecff)
- `results/par_kcal/vocab/check_v0/README.md` (commit 9a8ec1c6)
- `results/par_kcal/vocab/check_v0/per_alias.csv` (commit 9a8ec1c6)
- `results/par_kcal/vocab/check_v0/summary.json` (commit 9a8ec1c6)
- `results/par_kcal/vocab/check_v0/summary.md` (commit 9a8ec1c6)

<!-- END GENERATED par:sources -->
