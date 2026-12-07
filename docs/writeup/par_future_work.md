# Future work

Eleven directions, each in two to four plain sentences: what would be done, why the present results point there (with the number and its source), and what it would need. Every number is copied from a committed file and has a row in the claims ledger (`docs/writeup/par_claims_ledger.md`, ids in brackets); the glossary (`docs/writeup/par_glossary.md`) explains the names. Everything the results rest on is simulated (renders of scanned food meshes with a simulated LiDAR and simulated pose drift), except two weighed real scans that supply no number; where a direction would change that, it says so. Labels: **sealed test** (declared before the data were read, scored once), **development** (looked at before), **exploratory** (made after a look). Intervals as in the ledger: density rows, 95 % percentile bootstrap over whole food families, 10000 resamples; reconstruction rows, 95 % percentile bootstrap over the 21 food categories, 10000 resamples. Bowls are outside the project's declared scope (plates only); where an item names them, it says why.

## Density and calories

### (a) Test the full density table on objects outside the dataset

What would be done: weigh and scan real food objects, of foods that are in the table and of foods that are not, and score the full table (the frozen recipe applied to all 345 dataset objects) at the true volume and the true name against the weights. Why the results point there: no dataset object is left to test that table; the figure that stands for it is the leave-one-object-out figure, 9.6 [5.2, 14.1] for a new object of a food in the table (sealed test, cross-fitted inside the 102 objects; ledger D09), and every figure of the track is simulated. What it would need: the weighed real session, which was designed for exactly this and did not take place, and its read-out tool, which exists and was only rehearsed on the two real development scans (`docs/KCAL_SESSION.md`); the planned size of the session is in the pre-registration of the main evaluation track, which is not on this branch, so it is not recorded here.

### (b) Recalibrate the stated ranges

What would be done: re-fit the half-widths of the stated 80 % ranges, and check their coverage on objects that were not used to fit them. Why: on new objects the ranges held the sheet weight for 69.1 % [54.6, 80.6] and 67.7 % [54.9, 80.7] of the objects instead of 80 % (sealed test; ledger D16); the first held-out scoring gave 77.4 % [61.1, 92.9], and the nominal level lies inside every interval, so the first task is to learn whether the shortfall is real. What it would need: held-out objects that are not in the pool (none is left in it), and a label that the recalibration was made after this look, as the track's notes require.

### (c) Make the density robust to naming errors

What would be done: change the density step or the name step so that a wrong name costs less; how is open, because the two ideas tried made things worse. Why: on the validation plates the pipeline's name reaches the row of the true food for 24.9 % of the items and the row of another food for 26.8 %, and no row for 48.3 % (development; ledger D20), and both a blind vocabulary map and a describing-words step sent more names to a wrong row than to the right one and were dropped (ledger D21, D22). What it would need: a name step scored on plate scenes with item-level truth, and a dish-type column in the name-check files, which have none, so that plates can be separated from other dishes.

### (d) Foods without measured objects

What would be done: find how many weighed objects of a food are needed before a measured row beats the shipped rule, for the composite and piece-type foods on which it is weakest. Why: for foods without a row the shipped rule is off by 18.8 [11.4, 26.8] (sealed test; ledger D11) and none of 13 name-only rules did better (development; ledger D04), while a row built from the object's category mates, at most six other objects, gives 10.1 [5.5, 14.3] (cross-fitted; ledger D12), and version 2's rows built from one or three objects show no resolvable difference on 21 objects (ledger D13, D14). What it would need: weighed objects of more foods, chosen by food family, with enough objects per food that the number behind a row can be varied.

### (e) The kcal-per-100-g lookup as the next error term after density

What would be done: measure the error of the energy lookup against a kcal truth that does not come from the same nutrition table, and add it to the error budget after density. Why: with the leave-one-out row the kcal error at the true volume and the true name is 11.6 [6.8, 22.6] against 9.6 [5.2, 14.1] for the mass (sealed test, descriptive; ledger D15, D09), and the lookup alone misses the object's own value by 8.2 [3.2, 12.8] (development; ledger D18); but the sheet kcal is the dataset's own nutrition-table value times the weight, so these figures are agreement between two lookups, not nutrition. What it would need: an independent kcal truth, which the files do not hold (listed as open in the density chapter).

### (f) The pipeline-level effect, pending in the second sealed set

What would be done: read the two descriptive lines, version 2 as frozen and the leave-one-object-out row, on the second sealed set when it is scored, and report the plate subset with its size. Why: on development scenes the pipeline-level gain is not resolved (the pipeline as it runs 21.1 [14.0, 28.7] against 19.2 [9.6, 28.7] for version 2 with its own name and volume; ledger D19), and the name limits what a row can do (ledger D20). What it would need: the scoring of the second sealed set, which is not done; the file the numbers will come from is not recorded here; the delivered command is proved to price the 102 held-out objects exactly as the scorer does (ledger D23).

## Reconstruction

### (g) Per-item geometry and a shape prior fitted to the scan

What would be done: estimate each item's own fullness from its scan, and fit a shape prior to the scan instead of scaling it by extents. Why: the ceiling, the scan's envelope times the item's true fullness ratio, scores 4.6 [3.0, 7.4], so the upper envelope is nearly right (median ratio 0.994 to the true shape's) and what is missing is each item's own fullness (development; ledger R05); a category row leaves about 7 percent of ratio error per item (exploratory; ledger R16), and space carving carries a layer of 2.83 mm (first and third quartile 1.23 and 5.23) that grows with item size while plane closing carries none at the median (exploratory; ledger R17). What it would need: a source of the item's own fullness; a ratio estimated from the images was not part of the track, and the track tried only SAM 3D's shapes and category ratios.

### (h) If a fusion of SAM 3D meshes is kept, size it by moments, not by extremes

What would be done: size the meshes by the scan's moments after levelling them, and fuse those. Why: levelled, moment-scaled fusion scores 9.4 [6.0, 17.6] against 22.0 [11.3, 32.6] for the midterm fusion, though still not at plane closing's 7.7 [4.1, 12.1] and so it does not hold under the declared rule (development; ledger R13, R14). What it would need: a reason to keep the fusion at all, since the envelope method with SAM 3D's ratio scores 10.5 [6.2, 14.5] without it, and a re-scoring on items that are not the 46 development items.

### (i) The height deficit of the second sensor model, a calibration question

What would be done: measure the scan-side height deficit on real scans of objects with known geometry. Why: the deficit is 5.35 [3.76, 6.15] mm with the second sensor model against 2.50 [1.09, 2.87] mm with the iPhone model at shipped poses and 1.43 [0.96, 2.04] mm at true poses with clean depth, and that model also puts the top-facing points 0.78 mm inside the true surface (development, descriptive; ledger R03, R04). What it would need: real scans with known geometry; whether the repair constants hold on real scans is not recorded, and only such scans can settle it.

### (j) Plates with several items, bowls and real scans

What would be done: score the reconstruction methods on scenes with several items per plate and on real scans. Why: the track used 46 scenes with one item each, whether a scene shows a plate or a bowl is not recorded so no plate-only subset exists, and no real scan was scored (ledger R01). Bowls are outside the project's declared scope (plates only) and are named here only because the inputs do not record the dish type. What it would need: scenes with several items and per-item truth, the dish type recorded per scene, and real scans with true volumes.

## Method

### (k) The practice itself, as a reusable procedure

What would be done: write down, as a procedure, what the declare-before-data practice, the independent recomputations and the leak probes did, so that another study can reuse it. What it caught: a first job chain stopped at its identity gate because 19 of the 21 standard-capture scans were not where the job looked, before any task started; tests on analytic shapes found that the first definitions of the envelope were biased (a sphere's fullness came out 0.755 instead of 0.800) before any data was read; a census by name showed before the run that the declared test of version 1 would have no object and that the expectation of "most" held-out objects with a row was wrong (22 of 102); the independent recomputation of the reconstruction scoring compared 246595 values with 0 mismatches and the blind second scorer reproduced 1227 of 1227 leaves of the sealed scoring while finding that the text allowed two readings in places; an audit of 172 claims of closed studies found 69 that hold as written. What it cost: 46.41 task-hours for the pose study's first stage and 28.70 task-hours for its size supplement; the working time is not recorded. What it would need: a template of the dated declaration, the gates and the recomputation, written from these studies (ledger R19, O08, O09, O12, D14).

## Sources

- `docs/writeup/par_calories.md` (commit `996fc22f`)
- `docs/writeup/par_reconstruction.md` (commit `a8de8f60`)
- `docs/KCAL_SESSION.md` (commit `17fcdfc3`)
- `docs/POSE_REALISTIC.md` (commit `bb01155a`)
- `docs/BLIND_SCORE.md` (commit `912a268a`)
- `docs/INDEX.md` (commit `d7470cd5`)
- `results/par_kcal/k0a/tables.md` (commit `1a99bd3d`)
- `results/par_kcal/k1/tables.md` (commit `774d3d79`)
- `results/par_kcal/k7/b_cells.csv` (commit `afa679d2`)
- `results/par_kcal/heldout/endpoints.json` (commit `3918f89b`)
- `results/par_kcal/heldout/tables.md` (commit `3918f89b`)
- `results/par_kcal/heldout2/tables.md` (commit `58eb7b2b`)
- `results/par_kcal/heldout2/loo/tables.md` (commit `58eb7b2b`)
- `results/par_kcal/heldout2/cells.csv` (commit `58eb7b2b`)
- `results/par_kcal/heldout2/paired.csv` (commit `58eb7b2b`)
- `results/par_kcal/heldout2/coverage.csv` (commit `58eb7b2b`)
- `results/par_kcal/heldout2/census_names.json` (commit `56bc8f03`)
- `results/par_kcal/heldout2/loo/cells.csv` (commit `58eb7b2b`)
- `results/par_kcal/heldout2/loo/coverage.csv` (commit `58eb7b2b`)
- `results/par_kcal/vocab/check_v0/summary.json` (commit `9a8ec1c6`)
- `results/par_recon/r2a/tables.md` (commit `0d848874`)
- `results/par_recon/r3/cells.csv` (commit `e6469b44`)
- `results/par_recon/r3/tables.md` (commit `e6469b44`)
- `results/par_recon/r3/indep_check.txt` (commit `c6d91d18`)
- `results/par_recon/r3/layers_summary.md` (commit `74e6305f`)
- `results/par_recon/r3/cat/tables_cat.md` (commit `b0934222`)
- `results/par_posereal/jobs_gates.md` (commit `6dd5a709`)
- `results/par_posereal/size/jobs.txt` (commit `fcd247d5`)
- `results/par_blindscore/sealed/par_section.md` (commit `912a268a`)
- `results/par_claims/SUMMARY.md` (commit `d7470cd5`)
