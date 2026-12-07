# Reconstruction track: can a generated shape, sized from the scan, beat the scan alone?

**What this chapter rests on.** Everything here is simulated: 46 scenes with one food item each, rendered from scanned food meshes with two simulated depth-sensor models and simulated camera-pose drift. Whether a scene shows a plate or a bowl is **not recorded** in the inputs of these studies, so no plate-only subset exists and every number is over all 46 items. No result is a claim about real meals. Labels used below: **development** means scored on the 46 items that earlier work had already looked at (a method declared before the data were read is marked as such; nothing here is a sealed test); **exploratory** means made after a look at results, with no rule declared beforehand. Intervals are named with their kind wherever they appear.

## The question

The pipeline estimates the volume of a food item from a phone scan: colour images, LiDAR depth and camera poses. Its shipped estimates use only the scan's own points: plane closing (the visible top surface closed down to the plate, less an allowance for the hidden space), space carving, and a blend of the two (0.75 plane closing, 0.25 carving, in log volume). None of them knows what the unseen underside of the food looks like.

The midterm tried a route that could recover that hidden part. SAM 3D is a model that proposes a complete 3D mesh of an object from one photo and its mask; the mesh has no trustworthy metric size. The midterm therefore gave each mesh a size by matching its height and long extent to those of the scan's points (extent matching), and fused the meshes of the 12 views of an item into one shape (fusion by signed distance).

On the single-food development set this route scored far worse than the label-free estimates, which need no food name: 20.4 for extent matching and 22.0 for fusion, against 7.7 for plane closing and 7.0 for the blend (the score is a median percentage error of the volume, defined below). This track asks why the route is so much worse and whether it can be repaired so that a generated shape adds something to the scan alone. It matters because a shape prior is the only way to recover volume that the scan never sees, and because mass and calories inherit the volume's error.

**Short answer.** The route could not be repaired to beat the label-free estimates on these items. The midterm's extent step is short for reasons on the scan side that were measured (a few millimetres of missing height, and one side of the outline that the cameras do not see). A new method takes the scan's envelope volume (the volume between the plate and the upper surface of the item's scan points) and multiplies it by a fullness ratio (a shape's volume divided by its own envelope volume). Given the item's true fullness ratio it would score 4.6, so the scan is not the limit; but the ratio taken from SAM 3D's shape is no better than a single constant, and the method then scores 10.5. No method held under the rule declared before the data were read, and nothing from this track is offered to the pipeline.

## What was done (design)

### Data and what is simulated

The set is the single-food development set: 46 scenes, one item per scene, in 21 food categories. Each scene is a rendered capture of a scanned food mesh (MetaFood3D) with a simulated LiDAR and simulated pose drift, standard capture. Two simulated sensor models are scored on the same scenes: the iPhone LiDAR model (`iphone_v2`) and a second sensor model (`lidar_v3b`). SAM 3D supplies one mesh per view, up to 12 views per item. The scored unit is a cell (scene, sensor model, pose rung, mask source); the final scoring run has 276 cells. The true volume is the mesh volume. No test scene of the single-food set was read by any stage. Plate or bowl status of the scenes: **not recorded**.

The poses and the depth come in a ladder: shipped poses (rung B, the camera poses the pipeline estimates from the capture itself, with the sensor's depth noise) and true poses with clean depth (rung NP, the true camera poses and noise-free depth); true poses with noisy depth were not used. Masks are either the true masks or the masks of the pipeline's own segmentation stage. Three contexts are scored: true masks at shipped poses (C1, the primary context), the pipeline's masks at shipped poses (C2) and true masks at true poses with clean depth (C3); these three labels are this track's own and are not the labels the main evaluation track uses for plane closing and the blend. At true poses with clean depth the two sensor models give the same rows.

### The score and the interval

The error of an item is the absolute percentage error of its volume against the true volume. For each sensor model the median over the items is taken, and the score is the larger of the two sensor models' medians. Intervals are 95 % percentile intervals of a bootstrap over the 21 food categories (10000 resamples, seed 20261206; the same draws for every method of a context). Differences between methods are paired on the same rows and draws, and the words are: better when the interval lies entirely below 0, worse when it lies entirely above 0, no difference when it includes 0. Every constant or choice that uses truth is fitted on the other categories only (leave one category out) and is fitted once, not refitted inside a resample, so the intervals understate the variance of the fitted constants. All 46 items are development items: nothing was held out.

### What was fixed before the data were read

Each stage was declared in its own document and committed before its numbers existed; the table below lists the declarations and the dated notes with the commit that fixed each. The stage-3 declaration fixed the methods and their definitions, the checks on analytic shapes, the expectations for each method and the rule that decides: a method **holds** if its score is at most plane closing's and its paired difference to the blend is not worse, with true masks and with the pipeline's masks; only a method that holds would be offered to the pipeline.

Five dated notes then changed or completed the declaration before any method was computed on data. The first adds a constant repair of the scan's envelope in millimetres (the methods with the height repair). The second fixes how the identity gate is read if the local libraries differ from those that wrote the baseline rows (it was not needed). The last three were written after tests on analytic shapes (spheres, boxes, a dome, a mushroom, a thin slab) had shown that the first definitions of the envelope were biased: the mesh is sampled as sparsely as the scan (without that a sphere's fullness came out 0.755 instead of 0.800), a block maximum replaces the cell maximum, and SAM 3D's meshes turned out to be double walls about 1.4 mm apart, which needs a facing test. A sixth note was written after the scoring and adds one method, described in its own section below. A glance at six rows of the baseline item table (two apple scenes) happened after the declaration and the notes were fixed and before the scoring; no definition was open at that time.

<!-- BEGIN GENERATED par:recon_notes -->
**Table 1. The declaration and the dated notes, with the commit that fixed each**

*Evidence label: development.*

| What it fixed | Relation to the data | Commit |
| --- | --- | --- |
| Stage 1 declaration (questions, scale estimators, scores, gates, the rule for a further stage, expectations) | committed alone, before any number of the track was computed | 9a94695a |
| Stage 2a declaration (the measures of the anatomy of the short extents, expectation) | committed alone, before the stage ran | f20b7cc2 |
| Stage 3 declaration (arms, definitions, gates on analytic shapes, expectations, the rule) | before any number of the stage existed | e94c3a72 |
| Constant repair of the scan's envelope in millimetres (the arms with the height repair) | after the anatomy tables, before any number of the stage | bf5ca056 |
| How the identity gate is read when the local libraries differ | before the gate had run | bf5ca056 |
| The mesh is sampled as sparsely as the scan (density matching); visibility by a depth buffer | after tests on analytic shapes, before any data was read | bf5ca056 |
| Block maximum, a wider depth tolerance, four operator variants, six test shapes | before any method was computed on data | dce423e8 |
| SAM 3D's meshes are double walls: a facing test for meshes, levelling by the hull's centre | before any method was computed on data | 32947c52 |
| The reading of the declared rules, and one method added after the look (category fullness) | after the scoring, before any number of the added method existed | 847e2d0a |

The commit is the first one after which the text is in the stage's document: for a declaration the commit that added the document, for a dated note the first commit that holds its heading.

*Source: `docs/RECON_EXTENT.md` (commit `791e4b6e`); `docs/RECON_ANATOMY.md` (commit `0d848874`); `docs/RECON_MOMENT.md` (commit `674f4ff8`). Files: `docs/writeup/tables/par_recon_notes.csv` and `.tex`.*
<!-- END GENERATED par:recon_notes -->

The scoring run carried the gates below, and all passed. Two checks came earlier: the identity gate before any method was computed on data, and the analytic-shape check before any data was read.

<!-- BEGIN GENERATED par:recon_gates -->
**Table 2. Gates of the scoring run**

*Evidence label: development.* *276 cells (46 scenes, six cell types)*

| Gate | Result |
| --- | --- |
| Identity: the midterm's baseline volumes recomputed from the local copy equal the committed rows within 1e-6 mL | 276 of 276 cells; largest difference 4.883e-08 mL; leak flags ok in 276 of 276 |
| Reference rows: the printed reference table of the baseline study is reproduced | 20 rows; 180 point values compared, 0 mismatching; 200 interval values compared, 0 mismatching |
| Leak (i): noise in place of the true volumes leaves every method that uses no truth unchanged to the last bit | 105 methods compared, 105 unchanged |
| Leak (ii): replacing the truth of one category leaves that category's own constants and operator choice unchanged | 21 categories, 42 plants; own constants moved: 0; constants of other categories moved 31499 (ratio) and 3726 (height repair) times |
| Rerun: a second complete run in a separate process gives byte-identical files | 5 of 5 files identical |

All gates passed. The analytic-shape gate (spheres, boxes, a dome, a mushroom, a thin tilted slab, a double-walled sphere) was run before any data and its final report is not a committed file of this folder.

*Source: `results/par_recon/r3/gates.json` (commit `e6469b44`). Files: `docs/writeup/tables/par_recon_gates.csv` and `.tex`.*
<!-- END GENERATED par:recon_gates -->

### Names used in this chapter

The tables use the reader's names. The label in brackets is the name in the source files and result tables, given once so that rows can be found; the csv files next to the tables carry it in a column.

- the midterm's extent matching (`S_ext`) and fusion (`S_fuse`).
- scan envelope volume alone (`P_env`): the volume between the plate plane and the upper envelope of the item's scan points, that is the footprint area times the mean height. The fullness ratio of a shape is its volume divided by its envelope volume (1 for a block, 0.8 for a sphere resting on a plane).
- envelope times one constant fullness ratio (`P_envk`); envelope times SAM 3D's fullness ratio with SAM 3D's own rotation (`P_rho0`), and with the mesh stood on its resting facet (`P_rho`, the declared primary method); the ceiling, envelope times the item's true fullness ratio (`PO_rho`).
- the extent formula with one statistic on both sides (`P_ext`) and with height, long and short extent (`P_ext3`); the blend of the primary method with carving (`PB075`); the height repair (suffix `_d`).
- fusion variants: the midterm fusion recomputed with its raw voxel count (`PF0`), with a de-dilated count (`PF1`), with the median rule (`PF_med`) and the majority rule (`PF_maj`) over the views, with levelled and moment-scaled meshes (`PF_lev`), and the envelope times the fullness ratio of the fused shape (`P_rho_f`).
- category fullness: envelope times a ratio measured on the other items of the same category (`P_rhoc`), its height-repaired form (`P_rhoc_d`) and its blend with carving (`PBc075`).
- envelope operators: block maximum on the whole mesh sample (pair a), on the visible part (pair b), cell maximum (pair c), cell mean (pair d).

## Results

### Where the midterm route stood

<!-- BEGIN GENERATED par:recon_start -->
**Table 3. Where the midterm route stood: score of the label-free estimates and of the midterm's two methods**

*Evidence label: development.* *46 items (one per scene) in 21 food categories, simulated captures, two simulated sensor models; true masks, shipped poses* *Intervals: 95 % percentile bootstrap over the 21 food categories, 10000 resamples, seed 20261206.*

| Method | Score [95 %] | Median error, iPhone LiDAR model [95 %] | Median error, second sensor model [95 %] | Minus plane closing [95 %] |
| --- | ---: | ---: | ---: | ---: |
| Plane closing (label-free) | 7.7 [4.1, 12.1] | 7.7 [3.1, 12.1] | 5.8 [3.1, 8.9] | - |
| Blend of plane closing and carving (label-free) | 7.0 [4.9, 14.8] | 7.0 [4.4, 14.8] | 6.0 [4.4, 9.9] | -0.7 [-2.5, 3.3] no difference |
| Shipped gate (label-free) | 16.1 [10.9, 22.7] | 16.1 [10.7, 22.7] | 12.3 [10.4, 16.1] | 8.4 [3.5, 12.1] worse |
| Space carving (label-free) | 16.5 [10.9, 23.5] | 16.5 [10.9, 23.5] | 12.8 [10.5, 16.3] | 8.8 [3.8, 13.2] worse |
| Midterm extent matching (SAM 3D meshes scaled to the scan's extents) | 20.4 [10.0, 32.0] | 12.6 [5.5, 24.8] | 20.4 [10.0, 32.0] | 12.7 [2.0, 25.0] worse |
| Midterm fusion (the extent-matched meshes of 12 views fused) | 22.0 [11.3, 32.6] | 14.1 [9.3, 23.4] | 22.0 [11.3, 32.6] | 14.4 [3.2, 26.7] worse |

Score = the larger of the two sensor models' median absolute percentage errors; differences in percentage points, score of the row minus score of the reference, negative = lower error; better / worse = the interval lies entirely below / above 0.

*Source: `results/par_recon/r3/cells.csv` (commit `e6469b44`). Files: `docs/writeup/tables/par_recon_start.csv` and `.tex`.*
<!-- END GENERATED par:recon_start -->

Both midterm methods are worse than plane closing, with intervals that exclude 0, and the blend (7.0) is the best of the label-free estimates. The shipped gate, which picks carving or plane closing from the scan's noise estimate, scores 16.1 on these items, close to space carving's 16.5.

### Stage 1: arithmetic on the existing rows

Stage 1 (`docs/RECON_EXTENT.md`) used the baseline rows of the main evaluation track's single-food study (a branch of this repository, commit 505ec6de); it ran nothing on the cluster and fitted no shape. Its gates reproduce that study's printed reference table: 180 point values compared, 0 mismatching.

<!-- BEGIN GENERATED par:recon_stage1 -->
**Table 4. Stage 1, arithmetic on the existing rows: the size step, not the shape, is the bottleneck**

*Evidence label: development.* *46 items (one per scene) in 21 food categories, simulated captures, two simulated sensor models; true masks, shipped poses, standard capture* *Intervals: 95 % percentile bootstrap over the 21 food categories, 10000 resamples, seed 20261206.*

| Method | Kind | Score [95 %] | Median error, iPhone LiDAR model [95 %] | Median error, second sensor model [95 %] | Minus plane closing [95 %] |
| --- | --- | ---: | ---: | ---: | ---: |
| Plane closing | reference, label-free | 7.7 [4.1, 12.1] | 7.7 [3.1, 12.1] | 5.8 [3.1, 8.9] | - |
| Blend of plane closing and carving | reference, label-free | 7.0 [4.9, 14.8] | 7.0 [4.4, 14.8] | 6.0 [4.4, 9.9] | -0.7 [-2.5, 3.3] no difference |
| Midterm extent matching (SAM 3D meshes scaled to the scan's extents) | midterm method | 20.4 [10.0, 32.0] | 12.6 [5.5, 24.8] | 20.4 [10.0, 32.0] | 12.7 [2.0, 25.0] worse |
| Midterm fusion (the extent-matched meshes of 12 views fused) | midterm method | 22.0 [11.3, 32.6] | 14.1 [9.3, 23.4] | 22.0 [11.3, 32.6] | 14.4 [3.2, 26.7] worse |
| The true shape through the midterm's extent step | uses the true shape | 19.8 [17.1, 31.2] | 12.8 [7.7, 16.5] | 19.8 [17.1, 31.2] | 12.1 [7.9, 23.6] worse |
| True shape, midterm extent formula, bias removed (calibrated on the other categories) | uses the true shape | 13.3 [8.5, 20.0] | 8.4 [6.0, 10.2] | 13.3 [7.0, 20.0] | 5.6 [-0.2, 13.3] no difference |
| True shape, height repaired by a constant offset in mm | uses the true shape | 9.1 [5.6, 13.4] | 5.0 [3.6, 10.0] | 9.1 [5.6, 13.4] | 1.5 [-4.0, 6.6] no difference |
| True shape, long extent only, calibrated | uses the true shape | 7.9 [4.5, 11.6] | 4.8 [2.7, 7.5] | 7.9 [4.4, 11.6] | 0.2 [-5.6, 5.7] no difference |
| True shape, long and short extent only, calibrated (best of 14 closed-form scales) | uses the true shape | 7.3 [5.9, 13.5] | 5.4 [4.1, 7.9] | 7.3 [5.9, 13.5] | -0.4 [-4.8, 5.7] no difference |
| Midterm extent matching, scan-side height repaired by a constant offset | repaired midterm method | 14.4 [10.1, 17.9] | 8.0 [6.3, 14.1] | 14.4 [10.1, 17.9] | 6.7 [1.2, 11.6] worse |
| Midterm fusion, same repair (approximate: the fusion grid is not rescaled) | repaired midterm method | 16.1 [13.9, 23.7] | 15.2 [13.6, 20.7] | 16.1 [13.6, 22.0] | 8.4 [3.4, 16.5] worse |
| Midterm extent matching, calibrated, blended 0.75 with plane closing | blend, near plane closing by construction | 8.0 [6.8, 13.6] | 7.7 [4.5, 13.5] | 8.0 [6.8, 10.7] | 0.3 [-1.8, 3.9] no difference |
| Midterm fusion, calibrated, blended 0.75 with plane closing (approximate) | blend, near plane closing by construction | 7.5 [6.8, 11.2] | 6.8 [4.0, 11.2] | 7.5 [6.3, 9.6] | -0.2 [-3.2, 3.3] no difference |
| SAM 3D mesh at an oracle placement, one scale | oracle (uses the true shape) | 6.8 [4.6, 10.2] | 6.8 [4.6, 10.2] | 6.8 [4.6, 10.2] | -0.9 [-5.5, 4.3] no difference |
| SAM 3D mesh at an oracle placement, with a vertical stretch added | oracle (uses the true shape) | 2.5 [1.4, 3.7] | 2.5 [1.4, 3.7] | 2.5 [1.4, 3.7] | -5.2 [-9.5, -2.2] better |

Score = the larger of the two sensor models' median absolute percentage errors; differences in percentage points, score of the row minus score of the reference, negative = lower error; better / worse = the interval lies entirely below / above 0. Every constant is fitted on the other categories only (leave one category out).

*Source: `results/par_recon/r1/cells.csv` (commit `d2253437`); `results/par_recon/r1/tables.md` (commit `d2253437`). Files: `docs/writeup/tables/par_recon_stage1.csv` and `.tex`.*
<!-- END GENERATED par:recon_stage1 -->

The size step is the bottleneck, not SAM 3D's shape. The true shape put through the midterm's extent formula scores 19.8 [17.1, 31.2], as badly as SAM 3D's meshes (20.4), and a SAM 3D mesh placed by an oracle scores 6.8 [4.6, 10.2] with one scale and 2.5 [1.4, 3.7] with a vertical stretch added. The scan-side height is short by 2.50 mm (iPhone model) and 5.35 mm (second sensor model), closer to a constant offset in millimetres than to a ratio. Even the best closed-form scale applied to the true shape (long and short extent only, calibrated) scores 7.3 [5.9, 13.5], not below plane closing, and with clean sensing the floor of a closed-form scale is about 5 %: the spread of the items' extents sets it.

Repairing the scan side removes the bias but not the spread. With the height repaired by a constant offset the midterm's extent matching improves from 20.4 to 14.4 [10.1, 17.9], still 6.7 [1.2, 11.6] above plane closing, because the mesh side adds an item-to-item spread: the middle half of the factor the mesh side adds runs from 0.954 to 1.112 (iPhone model). Blended 0.75 with plane closing the repaired methods score 7.5 to 9.1, near plane closing by construction, since they keep three quarters of it. Fusion adds nothing the arithmetic can show (fusion minus extent matching 1.6 [-8.4, 10.4], no difference). The rule declared for stage 1 would have opened a further stage on the strength of those blends alone; the rule did not foresee that blends sit near plane closing, and that stage was not run.

### Stage 2a: why the scan-side extents are short

Stage 2a (`docs/RECON_ANATOMY.md`) measured where the scan's points sit against the true surface. The height deficit (true height minus the scan's height) splits into three terms that add up for every item: the top (true top minus the highest scan point), the percentile rule (the pipeline reads the 99th percentile of the heights, not the maximum) and the base (the item plane is raised by a dish offset of 5.0 mm, which is more than the true base's height above the run's plane).

<!-- BEGIN GENERATED par:recon_terms -->
**Table 5. Stage 2a: the three terms of the height deficit, by sensor model and pose rung**

*Evidence label: development.* *46 items in 21 categories, simulated; median over the items* *Intervals: 95 % percentile bootstrap over the 21 food categories, 10000 resamples, seed 20261206.*

| Measure | Shipped poses, iPhone LiDAR model | Shipped poses, second sensor model | True poses and clean depth (both sensor models, same rows) | Shipped poses, iPhone LiDAR model, the pipeline's masks | Shipped poses, second sensor model, the pipeline's masks |
| --- | ---: | ---: | ---: | ---: | ---: |
| Item height (mm) | 39.64 [30.23, 51.80] | 39.30 [30.21, 51.89] | 38.87 [30.21, 51.76] | 39.65 [30.21, 51.81] | 39.29 [30.23, 51.88] |
| Height deficit: true height minus scan height (mm) | 2.50 [1.09, 2.87] | 5.35 [3.76, 6.15] | 1.43 [0.96, 2.04] | 2.34 [1.05, 2.91] | 5.09 [3.85, 6.10] |
| Term 1, top: true top minus highest scan point (mm) | 0.84 [-0.57, 1.05] | 2.53 [1.80, 4.76] | 0.19 [0.07, 0.30] | 0.80 [-0.61, 1.02] | 2.56 [1.79, 4.60] |
| Term 2, percentile rule: highest scan point minus its 99th percentile (mm) | 0.78 [0.58, 0.94] | 0.47 [0.38, 0.59] | 0.86 [0.57, 1.51] | 0.75 [0.52, 1.15] | 0.48 [0.40, 0.55] |
| Term 3, base: raised item plane above the true base (mm) | 0.79 [0.29, 1.26] | 1.21 [0.80, 1.63] | 0.12 [-0.08, 0.21] | 0.81 [0.30, 1.26] | 1.23 [0.68, 1.64] |

Descriptive: no method is scored and nothing is selected. The three terms add up to the deficit for every item; medians of terms do not add up to the median of the sum.

*Source: `results/par_recon/r2a/tables.json` (commit `0d848874`); `results/par_recon/r2a/tables.md` (commit `0d848874`). Files: `docs/writeup/tables/par_recon_terms.csv` and `.tex`.*
<!-- END GENERATED par:recon_terms -->

![The height deficit in its three terms](figures/par_recon_deficit.png)

*The height deficit and its three terms: median over the 46 items, whiskers are 95 % percentile intervals of a bootstrap over the 21 food categories.*

At true poses with clean depth the deficit is 1.43 mm (4.7 % of the item height), mostly the percentile rule (0.86 mm). At shipped poses it is 2.50 mm with the iPhone model and 5.35 mm with the second sensor model; the extra comes from the top and the base. The second sensor model also pushes the top-facing scan points inside the true surface (median -0.78 mm), which the iPhone model does not (+0.17 mm), and only 0.66 of the true upper cap has a scan point within 2 mm under the second model. The outline is short on one side only: along the long axis the larger end falls short by about 2 mm and the smaller end by less than 0.6 mm, a side the cameras do not see, at true poses as at shipped poses. So the short extents have named causes: a percentile rule, a base offset, a bias of the top under one sensor model, and a hidden side; a single constant for both sensor models, or a depth bias applied to all points, would not match the measurements.

<!-- BEGIN GENERATED par:recon_anatomy -->
**Table 6. Stage 2a: where the scan points sit against the true surface, and how short the outline is**

*Evidence label: development.* *46 items in 21 categories, simulated; median over the items* *Intervals: 95 % percentile bootstrap over the 21 food categories, 10000 resamples, seed 20261206.*

| Measure | Shipped poses, iPhone LiDAR model | Shipped poses, second sensor model | True poses and clean depth (both sensor models, same rows) | Shipped poses, iPhone LiDAR model, the pipeline's masks | Shipped poses, second sensor model, the pipeline's masks |
| --- | ---: | ---: | ---: | ---: | ---: |
| Signed distance of top-facing scan points to the true surface (mm; negative = inside) | 0.17 [-0.13, 0.88] | -0.78 [-1.27, -0.14] | -0.00 [-0.01, 0.01] | 0.20 [-0.13, 0.92] | -0.75 [-1.23, -0.16] |
| Signed distance of side-facing scan points (mm) | -0.21 [-0.50, 0.14] | 0.06 [-0.04, 0.22] | -0.10 [-0.24, 0.05] | -0.25 [-0.49, 0.06] | 0.07 [-0.08, 0.25] |
| Signed distance of all oriented scan points (mm) | -0.07 [-0.35, 0.13] | -0.20 [-0.31, -0.00] | -0.05 [-0.12, 0.02] | -0.14 [-0.36, 0.21] | -0.16 [-0.31, -0.06] |
| Long axis: shortfall of the scan outline at its smaller end (mm) | 0.10 [-0.26, 0.55] | 0.01 [-0.44, 0.64] | 0.60 [0.13, 0.77] | 0.27 [0.01, 0.61] | 0.21 [-0.54, 0.61] |
| Long axis: shortfall at its larger end (mm) | 2.34 [1.38, 3.25] | 2.32 [0.96, 3.69] | 1.88 [1.22, 2.90] | 2.42 [1.63, 3.59] | 3.04 [1.21, 4.11] |
| Short axis: shortfall at its larger end (mm) | 1.29 [1.09, 2.08] | 1.43 [0.50, 2.20] | 1.18 [0.99, 2.04] | 1.30 [1.15, 2.13] | 1.21 [0.59, 2.30] |
| Share of the true upper cap with a scan point within 2 mm | 0.878 [0.715, 0.921] | 0.657 [0.298, 0.730] | 1.000 [0.997, 1.000] | 0.870 [0.730, 0.911] | 0.667 [0.270, 0.727] |

Descriptive. The shortfall of the outline is positive when the scan's outline is shorter than the true one. The signed distance uses normals estimated from the true samples, so 12 to 17 % of the points take no part in it.

*Source: `results/par_recon/r2a/tables.json` (commit `0d848874`); `results/par_recon/r2a/tables.md` (commit `0d848874`). Files: `docs/writeup/tables/par_recon_anatomy.csv` and `.tex`.*
<!-- END GENERATED par:recon_anatomy -->

### Stage 3: the idea, the envelope operator and the ladder

Stage 3 (`docs/RECON_MOMENT.md`) replaces the matching of extremes by the matching of moments of the height map, which use every cell of the footprint instead of its edge. The volume is the scan's envelope volume times a fullness ratio taken from a shape. The scan supplies every metric quantity; the generated shape supplies one dimensionless number. With the true shape in place of SAM 3D's the same formula gives the ceiling of every shape prior used this way, and its error is exactly the error of the scan's envelope.

Because a scan has only about one to three points per 2 mm cell, the envelope had to be measured with care on both sides of the ratio; four operators were compared and two passed the analytic-shape gate. The block maximum on the whole mesh sample was chosen for all 21 categories.

<!-- BEGIN GENERATED par:recon_operators -->
**Table 7. Four ways of measuring the envelope on both sides of the fullness ratio**

*Evidence label: development.* *46 items (one per scene) in 21 food categories, simulated captures, two simulated sensor models; true masks, shipped poses* *Intervals: 95 % percentile bootstrap over the 21 food categories, 10000 resamples, seed 20261206.*

| Envelope operator (scan side and mesh side alike) | Admissible (passed the analytic-shape gate) | Ceiling: median error, iPhone LiDAR model | Ceiling: median error, second sensor model | Ceiling: score [95 %] | SAM 3D fullness: median error, iPhone LiDAR model | SAM 3D fullness: median error, second sensor model | SAM 3D fullness: score [95 %] |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Block maximum, whole mesh sample | yes | 3.2 | 4.6 | 4.6 [3.0, 7.4] | 10.5 | 6.8 | 10.5 [6.2, 14.5] |
| Block maximum, visible part of the mesh | yes | 3.2 | 4.7 | 4.7 [3.0, 7.3] | 10.6 | 7.0 | 10.6 [7.0, 14.6] |
| Cell maximum, visible part | no | 7.4 | 5.9 | 7.4 [6.6, 9.8] | 10.6 | 6.8 | 10.6 [6.9, 14.1] |
| Cell mean, visible part | no | 33.1 | 31.1 | 33.1 [26.6, 41.9] | 10.6 | 7.1 | 10.6 [6.1, 17.6] |

Chosen for each held-out category by the declared rule, leave one category out: the block maximum on the whole sample for 21 of 21 categories and the block maximum on the visible part for 0. The ceiling is the envelope times the item's true fullness ratio.

*Source: `results/par_recon/r3/cells.csv` (commit `e6469b44`); `results/par_recon/r3/tables.md` (commit `e6469b44`). Files: `docs/writeup/tables/par_recon_operators.csv` and `.tex`.*
<!-- END GENERATED par:recon_operators -->

The ceiling is insensitive to the choice between the two admissible operators (4.6 and 4.7), and the two inadmissible ones give a worse ceiling (7.4 and 33.1), which is what the gate on analytic shapes was for. SAM 3D's ratio gives the same score under all four (10.5 to 10.6).

<!-- BEGIN GENERATED par:recon_ladder -->
**Table 8. The ladder of methods, true masks at shipped poses (the primary context)**

*Evidence label: development.* *46 items (one per scene) in 21 food categories, simulated captures, two simulated sensor models; true masks, shipped poses* *Intervals: 95 % percentile bootstrap over the 21 food categories, 10000 resamples, seed 20261206.*

| Method | Kind | Score [95 %] | Median error, iPhone LiDAR model [95 %] | Median error, second sensor model [95 %] | Minus blend [95 %] | Minus plane closing [95 %] | Declared band for the score | Inside / outside |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Plane closing | reference, label-free | 7.7 [4.1, 12.1] | 7.7 [3.1, 12.1] | 5.8 [3.1, 8.9] | 0.7 [-3.3, 2.5] no difference | - |  |  |
| Blend: 0.75 plane closing, 0.25 carving (log volume) | reference, label-free | 7.0 [4.9, 14.8] | 7.0 [4.4, 14.8] | 6.0 [4.4, 9.9] | - | -0.7 [-2.5, 3.3] no difference |  |  |
| Space carving | reference, label-free | 16.5 [10.9, 23.5] | 16.5 [10.9, 23.5] | 12.8 [10.5, 16.3] | 9.5 [4.9, 12.2] worse | 8.8 [3.8, 13.2] worse |  |  |
| Shipped gate (carving or plane closing by the scan's noise estimate) | reference, label-free | 16.1 [10.9, 22.7] | 16.1 [10.7, 22.7] | 12.3 [10.4, 16.1] | 9.1 [4.4, 11.3] worse | 8.4 [3.5, 12.1] worse |  |  |
| Midterm extent matching (SAM 3D meshes scaled to the scan's extents) | midterm method | 20.4 [10.0, 32.0] | 12.6 [5.5, 24.8] | 20.4 [10.0, 32.0] | 13.4 [2.0, 24.6] worse | 12.7 [2.0, 25.0] worse |  |  |
| Midterm fusion (the extent-matched meshes of 12 views fused) | midterm method | 22.0 [11.3, 32.6] | 14.1 [9.3, 23.4] | 22.0 [11.3, 32.6] | 15.1 [3.8, 26.5] worse | 14.4 [3.2, 26.7] worse |  |  |
| Scan envelope volume alone (no fullness ratio) | building block | 41.6 [35.3, 51.7] | 41.6 [35.3, 51.7] | 36.6 [32.8, 39.7] | 34.6 [27.9, 40.3] worse | 33.9 [27.6, 40.8] worse |  |  |
| Envelope x one constant fullness ratio per sensor model | constant ratio | 7.4 [5.9, 10.7] | 7.4 [5.9, 10.7] | 4.9 [2.7, 9.3] | 0.4 [-5.5, 2.0] no difference | -0.3 [-3.7, 2.7] no difference | 8.0 to 12.0 | outside |
| Envelope x SAM 3D's fullness ratio, mesh as SAM 3D rotates it | shape prior | 11.3 [8.2, 18.7] | 7.8 [4.4, 15.6] | 11.3 [8.2, 18.7] | 4.3 [-4.0, 12.0] no difference | 3.6 [-1.6, 12.2] no difference | 9.0 to 16.0 | inside |
| Envelope x SAM 3D's fullness ratio, mesh stood on its resting facet (declared primary method) | shape prior | 10.5 [6.2, 14.5] | 10.5 [6.2, 12.8] | 6.8 [3.9, 14.5] | 3.5 [-3.5, 7.0] no difference | 2.8 [-1.4, 7.2] no difference | 6.0 to 11.0 | inside |
| Extent formula with one statistic on both sides | shape prior | 17.9 [13.5, 32.5] | 16.2 [12.5, 23.8] | 17.9 [12.0, 29.6] | 11.0 [3.8, 21.4] worse | 10.3 [5.1, 22.4] worse | 10.0 to 16.0 | outside |
| Extent formula with height, long and short extent | shape prior | 11.5 [8.4, 16.7] | 10.6 [6.2, 14.9] | 11.5 [6.5, 16.7] | 4.6 [-2.1, 9.2] no difference | 3.9 [-0.5, 9.9] no difference |  |  |
| Blend: 0.75 envelope x SAM 3D fullness, 0.25 carving | shape prior | 9.5 [5.1, 16.3] | 9.5 [5.1, 14.5] | 5.9 [4.1, 13.1] | 2.5 [-2.0, 5.4] no difference | 1.8 [-2.1, 5.9] no difference | close to the primary method (within 1.0 point) | inside |
| Envelope x the item's true fullness ratio | ceiling (uses the true shape) | 4.6 [3.0, 7.4] | 3.2 [2.0, 4.3] | 4.6 [2.5, 7.4] | -2.4 [-9.9, 0.6] no difference | -3.1 [-7.8, 0.8] no difference | 4.0 to 8.0 | inside |
| Scan envelope volume alone, height repaired | with the height repair | 45.3 [41.7, 54.8] | 43.7 [36.6, 54.8] | 45.3 [41.7, 51.7] | 38.3 [33.4, 42.9] worse | 37.6 [33.6, 43.4] worse |  |  |
| Envelope x one constant ratio, height repaired | with the height repair | 7.7 [7.0, 10.9] | 7.7 [7.0, 10.9] | 5.1 [3.5, 7.7] | 0.7 [-5.6, 2.8] no difference | 0.0 [-3.5, 3.3] no difference |  |  |
| Envelope x SAM 3D's fullness ratio, height repaired | with the height repair | 12.6 [8.1, 14.4] | 12.6 [6.4, 13.9] | 11.1 [6.3, 14.3] | 5.6 [-1.7, 7.8] no difference | 4.9 [-0.5, 8.6] no difference | 5.0 to 9.0 | outside |
| Ceiling, height repaired | with the height repair | 5.0 [3.9, 6.8] | 3.7 [2.6, 5.6] | 5.0 [3.9, 6.8] | -2.0 [-9.8, 0.0] no difference | -2.7 [-7.2, 0.9] no difference | 3.0 to 6.0 | inside |
| Blend of envelope x SAM 3D fullness and carving, height repaired | with the height repair | 10.0 [6.9, 16.6] | 9.8 [5.3, 16.6] | 10.0 [6.9, 15.7] | 3.0 [-0.4, 7.5] no difference | 2.3 [-0.6, 7.7] no difference |  |  |
| Extent formula with one statistic, height repaired | with the height repair | 24.4 [14.7, 33.3] | 17.4 [14.2, 27.7] | 24.4 [11.8, 33.3] | 17.5 [5.5, 25.0] worse | 16.8 [6.3, 25.4] worse |  |  |

Score = the larger of the two sensor models' median absolute percentage errors; differences in percentage points, score of the row minus score of the reference, negative = lower error; better / worse = the interval lies entirely below / above 0. The declared bands are those of the declaration and of the dated note on the height repair; the verdict is the source's: the score itself inside or outside the band.

*Source: `results/par_recon/r3/cells.csv` (commit `e6469b44`); `results/par_recon/r3/tables.md` (commit `e6469b44`). Files: `docs/writeup/tables/par_recon_ladder.csv` and `.tex`.*
<!-- END GENERATED par:recon_ladder -->

![Methods at shipped poses with true masks](figures/par_recon_ladder.png)

*Score of each method at shipped poses with true masks; bars are 95 % percentile intervals of a bootstrap over the 21 food categories. The vertical lines mark plane closing, the blend and the ceiling. The scan envelope alone (41.6) is off the scale.*

The scan's envelope is not what limits the route: its volume is within a few percent of the true shape's (median ratio 0.994 with the iPhone model and 0.954 with the second sensor model at shipped poses), and the ceiling with the item's true fullness ratio scores 4.6 [3.0, 7.4] at shipped poses and 1.8 [1.3, 2.6] at true poses with clean depth. What limits it is the fullness ratio taken from SAM 3D's shape. The primary method scores 10.5 [6.2, 14.5], above plane closing's 7.7 although the paired difference (2.8 [-1.4, 7.2]) is not resolved; it is 5.9 [3.0, 9.1] worse than the ceiling, and it is not better than one constant per sensor model (3.1 [-0.5, 7.4], no difference). The midterm's formula with one statistic on both sides scores 17.9 [13.5, 32.5], not resolvably different from the midterm's own 20.4 (-2.5 [-13.2, 13.3]). The constant-ratio score of 7.4 at shipped poses is a cancellation and must not be quoted as a method: it is 10.4 [6.9, 14.6] at true poses with clean depth, where the envelope is exact and plane closing scores 5.7; true ratios differ by category from 0.45 to 0.76, so a constant can only do well at shipped poses through a cancellation between the envelope's errors and the items' ratios.

<!-- BEGIN GENERATED par:recon_contexts -->
**Table 9. The key methods in the three contexts**

*Evidence label: development.* *46 items (one per scene) in 21 food categories, simulated captures, two simulated sensor models* *Intervals: 95 % percentile bootstrap over the 21 food categories, 10000 resamples, seed 20261206.*

| Method | True masks, shipped poses | The pipeline's masks, shipped poses | True masks, true poses and clean depth |
| --- | ---: | ---: | ---: |
| Plane closing | 7.7 [4.1, 12.1] | 7.9 [3.8, 13.4] | 5.7 [3.3, 8.8] |
| Blend of plane closing and carving | 7.0 [4.9, 14.8] | 8.1 [5.4, 15.4] | 4.7 [2.9, 9.5] |
| Envelope x one constant fullness ratio | 7.4 [5.9, 10.7] | 7.7 [6.3, 11.0] | 10.4 [6.9, 14.6] |
| Envelope x SAM 3D's fullness ratio | 10.5 [6.2, 14.5] | 9.2 [7.5, 13.6] | 7.1 [4.5, 12.5] |
| Ceiling: envelope x the item's true fullness ratio | 4.6 [3.0, 7.4] | 4.1 [2.9, 7.9] | 1.8 [1.3, 2.6] |

Score in percent, with the interval. At true poses and clean depth the two sensor models have the same rows. The constant-ratio method scores better at shipped poses than at true poses and clean depth, where the envelope is exact: its score at shipped poses comes from a cancellation of errors.

*Source: `results/par_recon/r3/cells.csv` (commit `e6469b44`). Files: `docs/writeup/tables/par_recon_contexts.csv` and `.tex`.*
<!-- END GENERATED par:recon_contexts -->

![The key methods in the three contexts](figures/par_recon_contexts.png)

*The key methods in the three contexts; bars are 95 % percentile intervals of a bootstrap over the 21 food categories.*

The pipeline's own masks change little: the primary method scores 9.2 [7.5, 13.6] with them, against plane closing's 7.9, and the ceiling 4.1 [2.9, 7.9]. At shipped poses with true masks the height repair removes the bias of the scan's envelope under the second sensor model (the ceiling's signed error goes from -4.6 to 1.4) and lowers no declared score.

### The fullness ratio by category

<!-- BEGIN GENERATED par:recon_fullness -->
**Table 10. The fullness ratio by food category: the true ratio, SAM 3D's ratio relative to it, and the ratio plane closing implies**

*Evidence label: development.* *46 items in 21 categories; median over a category's items; true masks, shipped poses*

| Category | Items | True ratio, iPhone LiDAR model | True ratio, second sensor model | SAM 3D's ratio / true ratio, iPhone model | SAM 3D's ratio / true ratio, second model | Ratio implied by plane closing (its own envelope), iPhone model | Ratio implied by plane closing (its own envelope), second model |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| apple | 3 | 0.737 | 0.736 | 0.988 | 0.975 | 0.823 | 0.824 |
| asparagus | 2 | 0.447 | 0.456 | 0.935 | 0.897 | 0.782 | 0.817 |
| broccoli | 3 | 0.490 | 0.494 | 1.092 | 1.089 | 0.824 | 0.830 |
| carrot | 1 | 0.681 | 0.683 | 0.918 | 0.899 | 0.818 | 0.826 |
| chicken breast | 3 | 0.631 | 0.632 | 1.141 | 1.135 | 0.857 | 0.864 |
| chicken thighs | 3 | 0.642 | 0.643 | 1.233 | 1.230 | 0.853 | 0.872 |
| cucumber | 2 | 0.726 | 0.729 | 0.957 | 0.952 | 0.831 | 0.834 |
| edamame | 1 | 0.558 | 0.568 | 1.006 | 0.884 | 0.794 | 0.799 |
| green bean | 3 | 0.560 | 0.568 | 1.023 | 1.019 | 0.761 | 0.801 |
| kiwi | 2 | 0.717 | 0.717 | 0.934 | 0.932 | 0.827 | 0.828 |
| lemon | 1 | 0.708 | 0.708 | 0.994 | 0.997 | 0.829 | 0.823 |
| lime | 1 | 0.707 | 0.709 | 0.992 | 0.979 | 0.823 | 0.807 |
| lobster | 1 | 0.559 | 0.559 | 1.203 | 1.204 | 0.867 | 0.892 |
| melons | 2 | 0.732 | 0.732 | 1.125 | 1.106 | 0.818 | 0.817 |
| onion | 2 | 0.615 | 0.616 | 1.271 | 1.252 | 0.838 | 0.831 |
| peach | 2 | 0.690 | 0.691 | 1.029 | 1.022 | 0.822 | 0.824 |
| pork chop | 3 | 0.761 | 0.762 | 1.000 | 1.001 | 0.838 | 0.852 |
| strawberry | 2 | 0.592 | 0.596 | 0.930 | 0.897 | 0.826 | 0.830 |
| sweet potato | 3 | 0.738 | 0.738 | 0.977 | 0.975 | 0.835 | 0.844 |
| tomato slice | 3 | 0.669 | 0.672 | 1.046 | 1.045 | 0.815 | 0.833 |
| yeast bread | 3 | 0.740 | 0.743 | 1.100 | 1.102 | 0.827 | 0.847 |

The true ratio is the true volume divided by the envelope volume of the true shape. SAM 3D's ratio is the median over the views of its own mesh's ratio, with the mesh stood on its resting facet. The implied ratio is plane closing's volume divided by the envelope volume that the main evaluation track's own rows carry, which is not the envelope operator of the other two ratios: compare its spread across categories, not its level.

*Source: `results/par_recon/r3/cells.csv` (commit `e6469b44`); `results/par_recon/r3/cat/cells_cat.csv` (commit `b0934222`). Files: `docs/writeup/tables/par_recon_fullness.csv` and `.tex`.*
<!-- END GENERATED par:recon_fullness -->

![True fullness ratio by category with SAM 3D's ratio](figures/par_recon_fullness.png)

*True fullness ratio by category (black circles) and SAM 3D's ratio for the same category (green squares); iPhone LiDAR model, true masks at shipped poses.*

The true ratio runs from 0.45 (asparagus) to 0.76 (pork chop) across the categories, and SAM 3D's ratio differs from it by a factor of 0.88 to 1.27 by category, in both directions. The ratio that plane closing implies, measured on the main track's own envelope and therefore not on the same scale, stays between 0.761 and 0.867 for every category: plane closing applies nearly one value to all foods, a much narrower band than the true ratios occupy.

### Fusion

<!-- BEGIN GENERATED par:recon_fusion -->
**Table 11. Fusion variants in the three contexts**

*Evidence label: development.* *46 items (one per scene) in 21 food categories, simulated captures, two simulated sensor models* *Intervals: 95 % percentile bootstrap over the 21 food categories, 10000 resamples, seed 20261206.*

| Method | True masks, shipped poses | The pipeline's masks, shipped poses | True masks, true poses and clean depth | Step in the first context (paired) |
| --- | ---: | ---: | ---: | --- |
| Midterm fusion recomputed (raw voxel count) | 22.0 [11.3, 32.6] | 18.0 [11.9, 28.0] | 10.4 [7.1, 22.6] | - |
| Fusion, voxel count de-dilated | 33.6 [22.3, 42.5] | 30.5 [22.3, 41.6] | 21.8 [14.3, 33.8] | minus the raw count: 11.5 [7.6, 18.1] worse |
| Fusion, median rule over the views (de-dilated) | 36.2 [28.5, 44.1] | 32.9 [24.0, 40.7] | 23.8 [17.9, 33.1] | minus the de-dilated fusion: 2.6 [-2.2, 9.7] no difference |
| Fusion, majority rule over the views (de-dilated) | 37.2 [29.8, 46.9] | 34.1 [25.1, 42.9] | 24.3 [18.4, 34.6] | minus the de-dilated fusion: 3.6 [-0.7, 10.8] no difference |
| Fusion of meshes levelled and scaled in plan and height from the scan's moments | 9.4 [6.0, 17.6] | 9.2 [5.7, 17.3] | not defined | minus envelope x SAM 3D fullness: -1.1 [-3.0, 3.7] no difference |
| Envelope x the fullness ratio of the fused shape | 11.4 [5.0, 18.5] | 13.5 [7.3, 20.5] | not defined | minus envelope x SAM 3D fullness: 0.9 [-4.5, 7.3] no difference |
| Envelope x SAM 3D's fullness ratio (comparison row) | 10.5 [6.2, 14.5] | 9.2 [7.5, 13.6] | 7.1 [4.5, 12.5] | - |

Score = the larger of the two sensor models' median absolute percentage errors; differences in percentage points, score of the row minus score of the reference, negative = lower error; better / worse = the interval lies entirely below / above 0.

Median change of volume from the raw to the de-dilated count: -14.1 % (true masks, shipped poses), -13.6 % (the pipeline's masks), -13.7 % (true poses and clean depth); declared: 6 to 9 % below, i.e. -9 to -6: outside.

*Source: `results/par_recon/r3/cells.csv` (commit `e6469b44`); `results/par_recon/r3/tables.md` (commit `e6469b44`). Files: `docs/writeup/tables/par_recon_fusion.csv` and `.tex`.*
<!-- END GENERATED par:recon_fusion -->

Making the fusion's voxel count less generous makes the volume worse (22.0 to 33.6): the fused shape is too small, and the raw count's dilation, 14 % of the volume, was covering part of that. The median and majority rules do not help. The same meshes levelled and scaled separately in plan and in height from the scan's moments, then fused by the midterm's mean rule, score 9.4 [6.0, 17.6]: the deficit of the midterm's fusion is in the size step, not in the fusing. That method does not hold by the rule either.

### Expectations against results, and the declared rule

<!-- BEGIN GENERATED par:recon_expect -->
**Table 12. Expectations written down before the numbers, against the results**

*Evidence label: development.* *46 items (one per scene) in 21 food categories, simulated captures, two simulated sensor models* *Intervals: 95 % percentile bootstrap over the 21 food categories, 10000 resamples, seed 20261206.*

| Expectation | Written in | Context | Declared | Result [95 %] | Inside / outside |
| --- | --- | --- | --- | ---: | --- |
| Ceiling score | declaration | true masks, shipped poses | 4.0 to 8.0 | 4.6 [3.0, 7.4] | inside |
| Primary method score | declaration | true masks, shipped poses | 6.0 to 11.0 | 10.5 [6.2, 14.5] | inside |
| Score with SAM 3D's own rotation | declaration | true masks, shipped poses | 9.0 to 16.0 | 11.3 [8.2, 18.7] | inside |
| Constant-ratio score | declaration | true masks, shipped poses | 8.0 to 12.0 | 7.4 [5.9, 10.7] | outside |
| Extent formula, one statistic, score | declaration | true masks, shipped poses | 10.0 to 16.0 | 17.9 [13.5, 32.5] | outside |
| Blend with carving close to the primary method | declaration | true masks, shipped poses | close to the primary method (within 1.0 point) | 9.5 [5.1, 16.3] against 10.5 [6.2, 14.5] | inside |
| De-dilated count below the raw count, median change of volume (%) | declaration | true masks, shipped poses | 6 to 9 % below, i.e. -9 to -6 | -14.1 | outside |
| Ceiling score at true poses and clean depth | declaration | true masks, true poses and clean depth | 2.0 to 4.0 | 1.8 [1.3, 2.6] | outside |
| Ceiling score with the height repair | dated note on the height repair | true masks, shipped poses | 3.0 to 6.0 | 5.0 [3.9, 6.8] | inside |
| Primary method score with the height repair | dated note on the height repair | true masks, shipped poses | 5.0 to 9.0 | 12.6 [8.1, 14.4] | outside |
| Category-fullness score | dated note on the added arm | true masks, shipped poses | 5.0 to 7.0 | 7.9 [5.5, 14.6] | outside |
| Category-fullness score | dated note on the added arm | true masks, true poses and clean depth | 3.0 to 5.0 | 6.5 [4.6, 8.0] | outside |
| Category-fullness method better than the primary method | dated note on the added arm | true masks, shipped poses | the word better | -2.6 [-4.8, 1.5] no difference | outside |
| Category-fullness method better than the primary method | dated note on the added arm | the pipeline's masks, shipped poses | the word better | -0.9 [-4.0, 1.9] no difference | outside |
| Category-fullness method better than the primary method | dated note on the added arm | true masks, true poses and clean depth | the word better | -0.6 [-6.2, 2.1] no difference | outside |
| Category-fullness method not resolvably different from the blend | dated note on the added arm | true masks, shipped poses | the word no difference | 0.9 [-4.7, 5.9] no difference | inside |
| Category-fullness method not resolvably different from the blend | dated note on the added arm | the pipeline's masks, shipped poses | the word no difference | 0.2 [-6.0, 4.1] no difference | inside |
| Category-fullness method not resolvably different from the blend | dated note on the added arm | true masks, true poses and clean depth | the word no difference | 1.8 [-2.9, 3.4] no difference | inside |

Bands are inclusive and refer to the score itself. The expectations on the added arm were written after the tables of the declared arms had been seen, so they are not pre-registered; they are listed because they were written down before that arm had a number.

*Source: `results/par_recon/r3/cells.csv` (commit `e6469b44`); `results/par_recon/r3/tables.md` (commit `e6469b44`); `results/par_recon/r3/cat/cells_cat.csv` (commit `b0934222`); `results/par_recon/r3/cat/tables_cat.md` (commit `b0934222`). Files: `docs/writeup/tables/par_recon_expect.csv` and `.tex`.*
<!-- END GENERATED par:recon_expect -->

Several expectations missed in a direction that matters: the constant ratio did better than its band, the extent formula worse, the de-dilation changed the volume by much more than declared, and the ceiling at true poses with clean depth beat its band. The expectations for the added method were written after the declared methods' tables had been seen.

<!-- BEGIN GENERATED par:recon_rule -->
**Table 13. The declared rule: does a method hold on the development set?**

*Evidence label: development.* *46 items (one per scene) in 21 food categories, simulated captures, two simulated sensor models; shipped poses* *Intervals: 95 % percentile bootstrap over the 21 food categories, 10000 resamples, seed 20261206.*

| Method | True masks: score at most plane closing's | True masks: difference to the blend not worse | Pipeline's masks: score at most plane closing's | Pipeline's masks: difference to the blend not worse | Holds with both mask sources |
| --- | ---: | ---: | ---: | ---: | ---: |
| Envelope x SAM 3D's fullness ratio (declared primary method) | no | yes | no | yes | no |
| Extent formula with one statistic on both sides | no | no | no | no | no |
| Blend of envelope x SAM 3D fullness with carving | no | yes | no | yes | no |
| Fusion of levelled, moment-scaled meshes | no | yes | no | yes | no |
| Envelope x the fullness ratio of the fused shape | no | yes | no | yes | no |
| Envelope x SAM 3D's fullness ratio, height repaired | no | yes | no | yes | no |
| Blend with carving, height repaired | no | yes | no | yes | no |
| Envelope x category fullness ratio (added after the look) | no | yes | no | yes | no |
| Category fullness ratio, height repaired (added after the look) | yes | yes | yes | yes | yes |
| Blend of category fullness and carving (added after the look) | yes | yes | yes | yes | yes |

Rule: a method holds if its score is at most plane closing's and its paired difference to the blend is not worse (the word is not worse), with true masks and with the pipeline's masks. Only a method that holds is offered to the pipeline. The last three rows were added after the first results had been seen and are exploratory.

*Source: `results/par_recon/r3/cells.csv` (commit `e6469b44`); `results/par_recon/r3/cat/cells_cat.csv` (commit `b0934222`). Files: `docs/writeup/tables/par_recon_rule.csv` and `.tex`.*
<!-- END GENERATED par:recon_rule -->

**Outcome by the declared rule: no declared method holds, and nothing is proposed.** None of the primary method (10.5 with true masks, 9.2 with the pipeline's masks), the extent formula, the blend with carving, the fused variants or the height-repaired forms has a score at or below plane closing's (7.7 and 7.9); their paired differences to the blend are no difference, except the extent formula, which is worse.

### The arm added after the look: category fullness

After the tables of the declared methods had been seen, one method was added: the scan's envelope times a fullness ratio measured on the other items of the item's category (leave one object out). It is the reconstruction counterpart of a measured density row. It is exploratory: defined after the look, on the same 46 items, cross-validated by object and nothing more.

<!-- BEGIN GENERATED par:recon_catarm -->
**Table 14. The arm added after the look: a fullness ratio measured on the other items of the same category**

*Evidence label: exploratory.* *46 items (one per scene) in 21 food categories, simulated captures, two simulated sensor models* *Intervals: 95 % percentile bootstrap over the 21 food categories, 10000 resamples, seed 20261206.*

| Method | True masks, shipped poses | The pipeline's masks, shipped poses | True masks, true poses and clean depth | True masks, shipped poses: only the 41 items of the 16 categories with two or more items | Minus blend, first context [95 %] | Minus plane closing, first context [95 %] |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Plane closing | 7.7 [4.1, 12.1] | 7.9 [3.8, 13.4] | 5.7 [3.3, 8.8] | 8.0 [4.1, 12.1] | - | - |
| Blend of plane closing and carving | 7.0 [4.9, 14.8] | 8.1 [5.4, 15.4] | 4.7 [2.9, 9.5] | 6.8 [4.5, 14.8] | - | - |
| Envelope x one constant fullness ratio | 7.4 [5.9, 10.7] | 7.7 [6.3, 11.0] | 10.4 [6.9, 14.6] | 7.5 [6.3, 10.7] | - | - |
| Envelope x SAM 3D's fullness ratio | 10.5 [6.2, 14.5] | 9.2 [7.5, 13.6] | 7.1 [4.5, 12.5] | 10.7 [7.2, 13.9] | - | - |
| Ceiling: envelope x the item's true fullness ratio | 4.6 [3.0, 7.4] | 4.1 [2.9, 7.9] | 1.8 [1.3, 2.6] | 4.9 [2.9, 7.4] | - | - |
| Envelope x category fullness ratio | 7.9 [5.5, 14.6] | 8.3 [5.8, 14.3] | 6.5 [4.6, 8.0] | 7.6 [5.5, 14.6] | 0.9 [-4.7, 5.9] no difference | 0.2 [-3.6, 5.9] no difference |
| Category fullness ratio, height repaired | 6.3 [4.5, 9.7] | 6.5 [4.7, 12.6] | 6.2 [5.3, 8.2] | 7.0 [4.7, 10.0] | -0.6 [-7.5, 1.9] no difference | -1.3 [-5.2, 2.1] no difference |
| Blend: 0.75 category fullness, 0.25 carving | 6.5 [4.0, 10.6] | 7.8 [4.9, 12.4] | 5.2 [3.4, 7.4] | 6.2 [3.7, 10.6] | -0.5 [-7.1, 2.3] no difference | -1.2 [-4.9, 2.5] no difference |

Defined after the tables of the declared methods had been seen, on the same 46 items: every figure is cross-validated by object and nothing more. The 5 categories with a single item take the constant ratio instead (fallback rows).

*Source: `results/par_recon/r3/cat/cells_cat.csv` (commit `b0934222`); `results/par_recon/r3/cat/tables_cat.md` (commit `b0934222`). Files: `docs/writeup/tables/par_recon_catarm.csv` and `.tex`.*
<!-- END GENERATED par:recon_catarm -->

The base method scores 7.9 [5.5, 14.6] with true masks and 8.3 [5.8, 14.3] with the pipeline's masks, above plane closing in both, so the rule written for it is not met; the expectation written before it had a number (5 to 7 at shipped poses, 3 to 5 at true poses with clean depth) was wrong in both places. Its height-repaired form and its blend with carving meet the criterion (6.3 and 6.5 with true masks, 6.5 and 7.8 with the pipeline's masks), but every paired difference to the blend and to plane closing is no difference, so these are not evidence of a gain.

<!-- BEGIN GENERATED par:recon_spread -->
**Table 15. How much the true fullness ratio varies inside a category and between categories**

*Evidence label: exploratory.* *46 items in 21 categories*

| Context | Sensor model | SD of ln ratio inside a category | Degrees of freedom | SD between the 16 categories with two or more items | SD between all 21 categories |
| --- | --- | ---: | ---: | ---: | ---: |
| True masks, shipped poses | iPhone LiDAR model | 0.074 | 25 | 0.157 | 0.147 |
| True masks, shipped poses | second sensor model | 0.072 | 25 | 0.152 | 0.142 |
| The pipeline's masks, shipped poses | iPhone LiDAR model | 0.074 | 25 | 0.159 | 0.148 |
| The pipeline's masks, shipped poses | second sensor model | 0.073 | 25 | 0.155 | 0.145 |
| True masks, true poses and clean depth | iPhone LiDAR model | 0.074 | 25 | 0.159 | 0.149 |
| True masks, true poses and clean depth | second sensor model | 0.074 | 25 | 0.159 | 0.149 |

Standard deviation of the natural logarithm of the true fullness ratio.

*Source: `results/par_recon/r3/cat/cells_cat.csv` (commit `b0934222`); `results/par_recon/r3/cat/tables_cat.md` (commit `b0934222`). Files: `docs/writeup/tables/par_recon_spread.csv` and `.tex`.*
<!-- END GENERATED par:recon_spread -->

The reason it stops there: the logarithm of the true fullness ratio has a standard deviation of 0.074 inside a category and 0.157 between categories (iPhone model, true masks at shipped poses). A category row removes the between-category part and leaves about 7 % of ratio error per item, which is the level plane closing reaches without knowing the food. The ceiling needs the item's own shape, not its category's.

### The layer table

Exploratory and descriptive: made after the scoring of the declared methods had started and feeding no method. A layer is a volume error divided by the footprint area, in millimetres.

<!-- BEGIN GENERATED par:recon_layers -->
**Table 16. The layer table: volume minus true volume, per footprint area, in millimetres**

*Evidence label: exploratory.* *true masks; 46 items in each column; median [first quartile, third quartile] over the items*

| Layer (mm unless stated) | Shipped poses, iPhone LiDAR model | Shipped poses, second sensor model | True poses and clean depth |
| --- | ---: | ---: | ---: |
| Space carving | 2.83 [1.23, 5.23] | 2.48 [0.58, 4.94] | 2.02 [0.51, 3.79] |
| Plane closing | 0.13 [-0.93, 1.51] | -0.01 [-0.76, 0.81] | 0.09 [-0.88, 1.42] |
| Scan envelope | 9.37 [5.46, 13.90] | 7.26 [4.31, 11.60] | 10.00 [6.13, 14.88] |
| Envelope of the true shape | 10.24 [5.90, 14.95] | 10.10 [5.87, 14.95] | 10.27 [5.92, 14.93] |
| Scan envelope minus envelope of the true shape | -0.17 [-1.84, 0.65] | -1.10 [-2.56, -0.25] | -0.12 [-0.55, 0.27] |
| of which: difference of mean envelope heights | -0.81 [-1.97, -0.12] | -2.56 [-3.95, -1.36] | -0.10 [-0.35, 0.13] |
| of which: extra footprint times true mean height | 0.49 [-0.16, 1.25] | 0.97 [0.33, 1.76] | -0.08 [-0.44, 0.35] |
| Footprint area, scan / true (no unit) | 1.023 [0.993, 1.046] | 1.036 [1.020, 1.054] | 0.997 [0.987, 1.022] |
| Fusion: raw voxel count minus de-dilated count | 2.18 [1.70, 2.97] | 1.96 [1.54, 2.56] | 2.29 [1.70, 3.06] |

A layer is (volume minus true volume) divided by the footprint area of the scan, in mm: the thickness of a uniform sheet over the footprint that the volume error amounts to. Descriptive and made after the scoring of the declared methods had started; it feeds no method. The medians and quartiles are computed here from the per-item file and checked against the printed summary of the source.

*Source: `results/par_recon/r3/layers_items.csv` (commit `74e6305f`); `results/par_recon/r3/layers_summary.md` (commit `74e6305f`). Files: `docs/writeup/tables/par_recon_layers.csv` and `.tex`.*
<!-- END GENERATED par:recon_layers -->

<!-- BEGIN GENERATED par:recon_layerbands -->
**Table 17. Layer thickness of space carving and of plane closing by size band**

*Evidence label: exploratory.* *true masks; median [first quartile, third quartile] over the items of a band*

| Size band (true volume) | Space carving, Shipped poses, iPhone LiDAR model | Space carving, Shipped poses, second sensor model | Space carving, True poses and clean depth | Plane closing, Shipped poses, iPhone LiDAR model | Plane closing, Shipped poses, second sensor model | Plane closing, True poses and clean depth |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| below 10 mL (n = 6) | -0.43 [-1.34, 1.04] | -2.04 [-2.72, -0.84] | -0.28 [-0.39, 0.04] | -0.18 [-1.11, 0.51] | -0.21 [-1.14, 0.28] | 0.43 [0.29, 0.95] |
| 10 to 20 mL (n = 3, few) | 1.22 [0.67, 3.15] | 1.41 [0.15, 2.38] | 0.08 [-0.09, 1.35] | -0.13 [-0.16, 1.78] | -0.63 [-1.04, 1.22] | -0.17 [-0.20, 0.97] |
| 20 to 40 mL (n = 8) | 3.17 [1.72, 6.10] | 1.36 [0.65, 2.69] | 2.14 [0.80, 3.93] | 0.86 [-0.06, 4.08] | 0.40 [-0.74, 2.27] | 0.58 [-0.22, 2.73] |
| 40 to 80 mL (n = 6) | 2.04 [1.27, 3.25] | 0.63 [0.58, 2.18] | 1.15 [0.14, 1.55] | -0.12 [-0.43, 0.17] | -0.51 [-0.86, 0.00] | -1.10 [-1.88, -0.03] |
| 80 mL and above (n = 23) | 4.20 [2.14, 6.27] | 4.89 [2.54, 6.55] | 3.34 [1.75, 4.93] | 0.11 [-1.63, 1.57] | 0.19 [-0.38, 1.10] | -0.08 [-1.07, 1.21] |

A band with fewer than 4 items is marked few. Descriptive; the bands are by the item's true volume.

*Source: `results/par_recon/r3/layers_items.csv` (commit `74e6305f`); `results/par_recon/r3/layers_summary.md` (commit `74e6305f`). Files: `docs/writeup/tables/par_recon_layerbands.csv` and `.tex`.*
<!-- END GENERATED par:recon_layerbands -->

![Layer thickness of space carving and plane closing by size band](figures/par_recon_layers.png)

*Layer thickness (volume minus true volume, per footprint area) by size band of the true volume; markers are medians, bars the first to third quartile; an open marker is a band of fewer than 4 items.*

On single foods, space carving carries a layer of 2.83 mm at shipped poses with the iPhone model and still 2.02 mm at true poses with clean depth, growing with the size of the item, while plane closing carries none at the median (0.13 and 0.09 mm). The scan envelope sits below the true shape's envelope by 0.17 mm (iPhone model) and 1.10 mm (second sensor model) at shipped poses; split into a height part (-0.81 and -2.56 mm) and a footprint part (0.49 and 0.97 mm), the short height is partly cancelled by a footprint that is slightly too large (area ratio 1.023 and 1.036). The voxel-count term of the fusion, the raw count minus the de-dilated count, is 2.18 mm, 1.96 mm and 2.29 mm in the three columns, about the size of carving's layer at true poses with clean depth.

### The independent recomputation

A second implementation, written without the scorer's source, tests or scratch open and using only the standard library, recomputed from the cell files and the baseline rows every volume, constant, operator choice, median, score, paired point difference, word and the rule, and the printed tables. Over the main groups 246595 values were compared with 0 mismatches; over the extras 37419 were compared with 0 mismatches. Two values changed in copies of the files are both reported, and 7 of 7 deliberate errors put one at a time into the second implementation are reported by the comparison.

<!-- BEGIN GENERATED par:recon_indep -->
**Table 18. The independent recomputation: what it compared**

*Evidence label: development.* *276 cells of the run; 46 scenes*

| What was recomputed | Group | Values compared | Mismatches | Largest absolute difference | Tolerance |
| --- | --- | ---: | ---: | ---: | --- |
| every volume of the per-item file, recomputed | main | 26220 | 0 | 6.82e-13 | max(1e-6 mL, 1e-9 relative) |
| the other columns of every per-item row | main | 209760 | 0 | 0 | exact (true volume 1e-12 relative) |
| median errors, signed medians, scores and counts per method and context | main | 1962 | 0 | 1.99e-13 | 1e-9 absolute |
| the point value of every paired difference | main | 1132 | 0 | 1.12e-13 | 1e-9 absolute |
| the constants fitted on the other categories and the operator choices | main | 1331 | 0 | 1.95e-14 | 1e-9 absolute |
| every word (better, worse, no difference) from its stored interval | main | 1132 | 0 | 0 | exact |
| lower end not above upper end for every interval | main | 1969 | 0 | 0 | exact |
| the booleans of the declared rule | main | 65 | 0 | 0 | exact |
| the numbers printed in the operator table | main | 138 | 0 | 0.0486 | half a unit of the last printed digit |
| the numbers printed in the ladder, true masks at shipped poses | main | 764 | 0 | 0.0498 | half a unit of the last printed digit |
| the numbers printed in the ladder, the pipeline's masks | main | 716 | 0 | 0.05 | half a unit of the last printed digit |
| the numbers printed in the ladder, true poses and clean depth | main | 764 | 0 | 0.0499 | half a unit of the last printed digit |
| the numbers printed in the fusion tables | main | 613 | 0 | 0.0499 | half a unit of the last printed digit |
| the row sets of the files | main | 29 | 0 | 0 | set equality |
| the 90th percentile of the error (extra) | extra | 558 | 0 | 9.24e-14 | 1e-9 absolute |
| the receipts of the run (extra) | extra | 9 | 0 | 0 | exact / 1e-9 |
| stored ratios and volumes of the cell files against the declaration (extra) | extra | 36588 | 0 | 5.68e-14 | 1e-9 relative |
| levelling and ratio tables (extra) | extra | 264 | 0 | 4.44e-16 | 1e-9 absolute |

Sum over the main groups: 246595 values compared, 0 mismatches; sum over the extra groups: 37419 compared, 0 mismatches (sums computed here from the table).

Not recomputed: the bootstrap intervals themselves (the random draws were not available to the second implementation; only that the lower end does not exceed the upper end and that the point value lies inside its interval was checked), the geometry inside the cell files (meshes, visibility), the reference rows taken from the main track, and gates 1 to 5 apart from their receipts.

*Source: `results/par_recon/r3/indep_check.json` (commit `c6d91d18`); `results/par_recon/r3/indep_check.txt` (commit `c6d91d18`). Files: `docs/writeup/tables/par_recon_indep.csv` and `.tex`.*
<!-- END GENERATED par:recon_indep -->

## What it means for the pipeline, and what limits it

For the pipeline, nothing changes: plane closing and the blend stay the shipped volume estimates, and the midterm's SAM 3D route is not an improvement on them on these items. The scan's envelope is accurate enough that a shape prior with the right fullness ratio would reach 4.6 at shipped poses and 1.8 at true poses with clean depth; that is a ceiling that uses the true shape, not a method. No available source of the ratio reaches it: SAM 3D's shape is no better than one constant per sensor model, and a ratio measured on other objects of the same category is no better than plane closing. The category method also needs the food's name, which the density track's name statistics show to reach the true food for only part of the items (see the calorie chapter), so at pipeline level it would lose more than here.

Claims this chapter can support, all on the development set and simulated:

- The midterm's extent matching and fusion are far worse than plane closing on the 46 development items (20.4 and 22.0 against 7.7).
- The size step is the bottleneck: the true shape through the midterm's extent formula scores 19.8, as badly as SAM 3D's meshes.
- The scan-side height is short by 2.50 mm (iPhone model) and 5.35 mm (second sensor model) at shipped poses and by 1.43 mm at true poses with clean depth, with the causes listed above (descriptive).
- The scan's envelope is not the limit; SAM 3D's fullness ratio is, and it is not better than one constant.
- No declared method holds under the declared rule.
- A fullness ratio measured on the other items of a category does not beat plane closing (exploratory).

Limits. Everything is simulated, 46 items in 21 categories with one item per scene, two sensor models, and the true volume is a mesh volume. All results are development results: the stage-3 methods were declared before the data were read, but the 46 items had been looked at before, and constants fitted on them (the height repair, the constant ratio) are properties of the simulated sensing chain that would need a measurement on a real phone before they could be carried over. A few looks happened before scoring: in stage 2a the 12 smoke cells of two apple scenes were looked at before the full run and three extras were added on that basis, and six baseline rows of two apple scenes were seen before the stage-3 scoring. In stage 1 about 24 lines of a test section of a document of the main track were printed by mistake; nothing from them entered this track. The bootstrap intervals do not include the variance of the fitted constants, and the 28 candidates of one stage-1 rule are not corrected for the number tried. Descriptive tables carry no verdict.

## Negative results

- The midterm's extent matching and fusion are far worse than the label-free estimates (20.4 and 22.0 against 7.7 and 7.0), and the true shape through the same formula is as bad (19.8).
- Repairing the scan side by arithmetic removes the bias but leaves the spread: the best repaired midterm method alone scores 14.4, and the best closed-form scale on the true shape scores 7.3, not below plane closing's 7.7.
- Blends of the repaired methods with plane closing sit at plane closing (7.5 to 9.1) only because they are three quarters plane closing.
- The envelope method with SAM 3D's fullness ratio (10.5) does not beat plane closing (7.7) and is not better than one constant (3.1 [-0.5, 7.4]); the constant's 7.4 is a cancellation (10.4 at true poses with clean depth).
- The extent formula with one statistic on both sides is no better than the midterm's (17.9).
- The height repair lowers no declared score; the repaired primary method scores 12.6 and the repaired ceiling 5.0.
- A de-dilated fusion count is worse (33.6 against 22.0), median and majority rules do not help, and levelled, moment-scaled fusion (9.4) does not hold either.
- A category fullness ratio (7.9) does not beat plane closing; its repaired form and its blend meet the criterion but with no resolved difference, and the expectation written for it was wrong in both places.
- The expectations of the declaration missed for the constant ratio, the extent formula, the de-dilation and the ceiling at true poses.

## What exists as code and files

- Stage 1: `pipeline/eval/par_recon_extent.py` with its tests `pipeline/tests/test_par_recon_extent.py`; results `results/par_recon/r1/`; independent check `results/par_recon/scripts/r1_indep.py`. Run: `python -m eval.par_recon_extent --inputs <dir> --out <dir>`, with `pipeline/` on the path; its inputs are the baseline rows of the main track, exported from commit 505ec6de and not committed.
- Stage 2a: `pipeline/eval/par_rc_anatomy.py` (sub-commands `run` and `collect`) and tests; results `results/par_recon/r2a/`; independent check `results/par_recon/scripts/r2a_indep.py`.
- Stage 3: the envelope operator and levelling `pipeline/eval/par_rc_moment.py`, the loaders `pipeline/eval/par_rc_moment_io.py`, the per-cell driver `pipeline/eval/par_rc_moment_run.py`, the scoring `pipeline/eval/par_rc_moment_score.py` (sub-commands `state`, `run`, `g5`) and the category method `pipeline/eval/par_rc_moment_cat.py`, each with a test file in `pipeline/tests/`; results `results/par_recon/r3/` (the scored tables `cells.csv`, `tables.md` and `gates.json`, the arm added after the look in `cat/`; the per-cell files of the run are not committed); the independent recomputation `results/par_recon/scripts/r3_indep.py`; the layer table `results/par_recon/scripts/r3_layers.py` with `results/par_recon/scripts/r3_layers_indep.py`.
- The per-cell run needs the capture files, the SAM 3D mesh cache and the true shapes of the machine that ran it; none of these is committed (the meshes and the true volumes are MetaFood3D-derived). Each module's `--help` and docstring list its arguments.
- This chapter: `pipeline/tools/writeup_par_recon.py` writes the tables (`docs/writeup/tables/par_recon_*.csv` and `.tex`), the figure data, the generated blocks of this file and, with `--charts`, the charts (`docs/writeup/figures/par_recon_*.pdf` and `.png`); `--check` exits 1 if a block or a table file differs from what `--write` would produce; `--verify-sources` exits 1 if a number with an interval is not printed verbatim in a source table. The test is `pipeline/tests/test_writeup_par_recon.py`.

## Open questions and "not recorded"

- Plate or bowl status of the 46 scenes: **not recorded** in the inputs of any stage; no plate-only subset can be formed from these results.
- Whether the height-repair constants, or the ranking of the methods, hold on real scans: **not recorded**; no real scan was scored in this track.
- The final report of the closed-loop test on analytic shapes (the gate on spheres, boxes, a dome, a mushroom, a thin slab and a double-walled sphere): **not recorded** in a committed file; the notes record its first failure and the table of operators records which operators passed.
- A licence check of the per-item files `results/par_recon/r3/items.csv`, `results/par_recon/r3/cat/items_cat.csv` and `results/par_recon/r3/layers_items.csv` (they repeat MetaFood3D-derived true volumes) is open before anything is pushed; this chapter copies scores, differences and ratios, not those files.
- Whether a better source of the fullness ratio exists: a table of ratios for the pool's categories can be built from meshes alone, and a ratio estimated from the images was not part of this track.
- A repair of the hidden side of the scan's outline was not attempted; the visible-part operators are the only provision for it.
- Closed-form scales that use the long and short extents of each SAM 3D mesh were not computed for SAM 3D shapes: they need the extents of every mesh, which the baseline rows do not hold.

## Sources

Every number in the prose above is found, as printed, in one of these files, with the commit that last changed it. The generated tables are written from the committed result files in this list by `pipeline/tools/writeup_par_recon.py`.

<!-- BEGIN GENERATED par:recon_sources -->
- `docs/RECON_EXTENT.md` (commit `791e4b6e`)
- `docs/RECON_ANATOMY.md` (commit `0d848874`)
- `docs/RECON_MOMENT.md` (commit `674f4ff8`)
- `docs/midterm/METHODS.md` (commit `082e13ea`)
- `results/par_recon/r1/cells.csv` (commit `d2253437`)
- `results/par_recon/r1/tables.md` (commit `d2253437`)
- `results/par_recon/r2a/tables.json` (commit `0d848874`)
- `results/par_recon/r2a/tables.md` (commit `0d848874`)
- `results/par_recon/r3/cat/cells_cat.csv` (commit `b0934222`)
- `results/par_recon/r3/cat/tables_cat.md` (commit `b0934222`)
- `results/par_recon/r3/cells.csv` (commit `e6469b44`)
- `results/par_recon/r3/gates.json` (commit `e6469b44`)
- `results/par_recon/r3/indep_check.json` (commit `c6d91d18`)
- `results/par_recon/r3/indep_check.txt` (commit `c6d91d18`)
- `results/par_recon/r3/layers_items.csv` (commit `74e6305f`)
- `results/par_recon/r3/layers_summary.md` (commit `74e6305f`)
- `results/par_recon/r3/tables.md` (commit `e6469b44`)
<!-- END GENERATED par:recon_sources -->
