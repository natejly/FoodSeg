# Segmentation, naming, density, calories, public benchmarks and compute: benchmarks and results

Part of the writeup kit (`docs/writeup/README.md`). Written for a reader who has not followed the project. Every number names the committed file it comes from. The headline tables of section 1 are written by `pipeline/tools/writeup_results_other.py` into marked blocks (a test compares each block and each file of `docs/writeup/tables/` with a fresh rendering from the committed result files); the numbers of the prose are checked by `pipeline/tools/writeup_numcheck.py` against the files that the section names. The results about volume and reconstruction are in `docs/writeup/RESULTS_VOLUME.md`.

Sources: `docs/FROZEN_CONFIG.md` (commit 28230e79), `docs/CONFIRM_RESULTS.md` (commit 00af5dab), `docs/NAMER2.md` (commit f138e84b).

**Status: skeleton.** Section 1 (the headline tables with their readings) is written; sections 2 to 9 are outlines that name the studies and their documents and are filled in steps. A heading that still says "To be written" has no content yet.

**What the evidence is.** Everything in this file is simulated: renders of scanned food meshes on a plate, with a simulated LiDAR depth channel and simulated camera pose drift, scored against the ground truth that the simulator knows. Two weighed real scans of two foods exist; they are used only where a section says so, and they are too few to support any claim about real meals. Where a result could be read as a claim about real meals, the text says that it is not one. Section 5 reports public data sets and says for each what it is.

**Labels and intervals.** Every result carries the label that its own document gives it: **sealed test** (pre-registered, scored once), **development** (plates looked at before; selection may have used them) or **exploratory** (post hoc, no rule declared before). An interval is a 95 % percentile bootstrap with 10 000 draws; "scene-clustered" resamples whole plates, "family-clustered" resamples food families. The first sealed set keeps the label "sealed test" for the rows that were registered and scored once, and is a development set for anything done with it afterwards.

**Names used in this file.** The internal label of a study or arm is given once in brackets so that the files can be found.

| name here | internal label | meaning |
|---|---|---|
| shipped pipeline | BASE | the pipeline as it was shipped (standard capture, learned correction off) |
| low-ring capture, standard capture | T2, T0 | the standard ring of 24 camera frames, with or without 8 more frames at 20 degrees elevation |
| shipped pipeline with the low-ring capture | CAP | only the capture changes |
| new segmentation and naming | SEG | the package of the segmentation and naming studies with the standard capture |
| frozen configuration 1 | FROZEN-1, FROZEN1 | the new segmentation and naming with the low-ring capture: the configuration scored on the first sealed set |
| shipped 8B namer | NAM8 | frozen configuration 1 with the shipped 8-billion-parameter namer in place of the new naming |
| true-mask arms, true-name arms | GTM, ORN | diagnostic arms that use the true masks and names (GTM) or the chain's masks with true names (ORN); no decision depends on them |
| the chain | | the segmentation and naming stages of frozen configuration 1, described at the end of this list |
| right name on the right item | RNRI | share of true items that get the right name, at the exact level or at the same-price level |
| exact, same price, judged | | the name equals the true name; it maps to the same calorie-table row as the true name; it is exact or accepted by both language-model judges |
| per-plate calorie error | per-plate kcal APE | per plate, the absolute percentage error of the predicted calorie total against the true total; the median over plates is reported |
| first sealed set | A, CONFIRM-1 | 285 simulated plates, scored once on 2026-12-04 |
| validation plates, older development plates | C, D | 95 and 21 simulated plates, looked at before |
| held-out families | HOLD | 11 food families of the first sealed set that were never used to fit or select |
| iPhone LiDAR model, second sensor model | iphone_v2, lidar_v3b | the two simulated sensors; the second has a nominal and a high setting |
| shipped gate, space carving, plane closing, the blend | R0, CV, C2, C1 | volume estimators of the volume results; see `docs/writeup/RESULTS_VOLUME.md` |

The chain, in the words of `docs/FROZEN_CONFIG.md` section 1.2: the capture is the standard ring of 24 frames plus 8 low frames at 20 degrees elevation. SAM 3 runs on every frame with a generic food phrase and gives the instances (pass A). Each instance is named: the mean of the image embeddings of five visibility-chosen views is matched with the text embeddings of a vocabulary of 2404 food names, which gives a shortlist of 10; a vision-language model (MiniCPM-V 4.6) chooses one name from it. The distinct names, with the number of instances that got each, become the SAM 3 prompts of a second pass (pass B). A filter keeps, per frame and name, the k best detections, where k is the number of instances that name got (the per-name top-k filter, P8a). The shipped volume stage then runs on those detections; a multi-view heat-map consensus (A1) assigns the final names to the kept instances by a count-constrained assignment; the items are then priced from their names.

## Contents

1. Headline tables
2. Segmentation studies
3. Naming studies
4. Density and calories
5. Public data and external benchmarks
6. The system design studies for the agent
7. Run time and compute
8. Negative and null results
9. Pending slots, open questions and what is not recorded

## 1. Headline tables

Each table below is written by `pipeline/tools/writeup_results_other.py` (`python3 pipeline/tools/writeup_results_other.py write`), is the same table as the csv and tex files of `docs/writeup/tables/` that the block names, and is read against a second source by `pipeline/tests/test_writeup_results_other.py`. The by-band version of the cost of the masks is in `docs/writeup/tables/seg_cost_bands.csv`.

### 1.1 Segmentation in the chain as scored on plates

Sources: `docs/CONFIRM_RESULTS.md` (commit 00af5dab), `docs/FULL_PLATES_CHAIN.md` (commit 42f7682d), `docs/CONFIRM_PREREG.md` (commit c84cc05f), `docs/writeup/tables/seg_found.csv`, `docs/writeup/tables/seg_registered.csv`, `docs/writeup/tables/seg_cost.csv`, `results/confirm/main/summary.md` (commit 8e9187b6).

**Question.** How many of the true items on a plate does the chain's segmentation find, how many items does it add that belong to no true item, and what do its masks cost in volume error against true masks?

**Design.** Data: simulated plate scans, scored in three places: the validation plates (95 plates, 381 scored items), the first sealed set under the iPhone LiDAR model (285 plates, 1209 scored items; the registered run) and the same 285 plates under the second sensor model, nominal setting. Arms: the shipped pipeline (BASE), the shipped pipeline with the low-ring capture (CAP), the new segmentation and naming with the standard capture (SEG) and frozen configuration 1 (FROZEN-1: the same package with the low-ring capture); two diagnostic arms use true masks and true names. A scored true item is found when the scorer assigns a kept item to it (the match uses ground-truth surface points), missed otherwise; an extra is a kept item that belongs to no scored true item; an absorbed fragment is a further kept item assigned to a true item that already has its row. Declared beforehand, in the registration of the first sealed test: these counting rules and two harm criteria (the missed share rising by more than 2 points; the extras per plate rising by more than 0.25 with the lower interval bound above 0). The cost-of-masks table comes from a later development stage that re-ran the volume stage on the chain's own cells for four volume estimators; its declaration (`docs/FULL_PLATES_CHAIN.md` section 0) was written before the rows were fetched.

**Result.**

<!-- block: seg_found -->
**Segmentation of the chain as scored on plates: found, missed and extra items (counts of the scorer's rows, one row per scored true item and one per plate)**

| set | arm | label | plates | scored items | found | missed | missed % | extras | extras per plate | plates with an extra | absorbed fragments | extras' share of the plate's volume, mean % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| validation plates (C, 95 plates) | shipped pipeline (BASE) | development | 95 | 381 | 381 | 0 | 0.00 | 23 | 0.24 | 18 | 0 | 2.2 |
| validation plates (C, 95 plates) | shipped pipeline with the low-ring capture (CAP) | development | 95 | 381 | 381 | 0 | 0.00 | 39 | 0.41 | 25 | 0 | 2.5 |
| validation plates (C, 95 plates) | new segmentation and naming, standard capture (SEG) | development | 95 | 381 | 381 | 0 | 0.00 | 1 | 0.01 | 1 | 0 | 0.2 |
| validation plates (C, 95 plates) | frozen configuration 1: new segmentation and naming, low-ring capture (FROZEN-1) | development | 95 | 381 | 381 | 0 | 0.00 | 10 | 0.11 | 2 | 0 | 0.0 |
| first sealed set, iPhone LiDAR model (A, 285 plates) | shipped pipeline (BASE) | sealed test | 285 | 1209 | 1208 | 1 | 0.08 | 132 | 0.46 | 65 | 0 | 3.5 |
| first sealed set, iPhone LiDAR model (A, 285 plates) | shipped pipeline with the low-ring capture (CAP) | sealed test | 285 | 1209 | 1208 | 1 | 0.08 | 193 | 0.68 | 94 | 0 | 4.1 |
| first sealed set, iPhone LiDAR model (A, 285 plates) | new segmentation and naming, standard capture (SEG) | sealed test | 285 | 1209 | 1208 | 1 | 0.08 | 83 | 0.29 | 35 | 0 | 2.0 |
| first sealed set, iPhone LiDAR model (A, 285 plates) | frozen configuration 1: new segmentation and naming, low-ring capture (FROZEN-1) | sealed test | 285 | 1209 | 1207 | 2 | 0.17 | 113 | 0.40 | 46 | 0 | 2.2 |
| first sealed set, second sensor model nominal (A, 285 plates) | shipped pipeline (BASE) | exploratory | 285 | 1209 | 1207 | 2 | 0.17 | 128 | 0.45 | 64 | 0 | 3.7 |
| first sealed set, second sensor model nominal (A, 285 plates) | frozen configuration 1: new segmentation and naming, low-ring capture (FROZEN-1) | exploratory | 285 | 1209 | 1203 | 6 | 0.50 | 106 | 0.37 | 43 | 0 | 2.5 |

A scored true item is found when a kept item of the run is assigned to it, missed otherwise; an extra is a kept item that is neither the row of a true item nor a fragment of one; an absorbed fragment is a further kept item assigned to a true item that already has its row.

Files read, with the last commit of each: `results/frozen/val/rows_scenes.csv` (commit a8683386); `results/frozen/val/rows_items.csv` (commit a8683386); `results/confirm/main/rows_scenes.csv` (commit 8e9187b6); `results/confirm/main/rows_items.csv` (commit 8e9187b6); `results/confirm/v3b_nom/rows_scenes.csv` (commit 8e9187b6); `results/confirm/v3b_nom/rows_items.csv` (commit 8e9187b6). Written by `pipeline/tools/writeup_results_other.py`; the same table as `docs/writeup/tables/seg_found.csv` (raw values) and `docs/writeup/tables/seg_found.tex`.
<!-- end: seg_found -->

<!-- block: seg_registered -->
**What the chain's masks cost, at the shipped volume estimator: the scorer's arms with the chain's masks and with the true masks (median volume error, intervals scene-clustered)**

| set | capture | arm | kind | label | median volume error % [95 % CI] | median signed error % of found items [95 % CI] | per-scan volume error % [95 % CI] |
|---|---|---|---|---|---|---|---|
| validation plates (C, 95 plates) | standard | shipped pipeline (BASE) | shipped masks | development | 10.9 [9.9, 12.8] | +5.1 [+2.2, +8.5] | 8.5 [6.6, 10.2] |
| validation plates (C, 95 plates) | standard | new segmentation and naming, standard capture (SEG) | chain's masks | development | 10.2 [8.9, 11.8] | +6.0 [+2.7, +9.5] | 8.4 [6.6, 10.2] |
| validation plates (C, 95 plates) | standard | true masks and true names, standard capture (GTM_T0) | true masks and names (diagnostic) | development | 11.0 [9.0, 12.8] | +7.5 [+5.1, +11.1] | 9.0 [7.3, 10.9] |
| validation plates (C, 95 plates) | low-ring | shipped pipeline with the low-ring capture (CAP) | shipped masks | development | 10.2 [9.2, 11.5] | +0.3 [-2.9, +1.9] | 6.5 [4.7, 7.8] |
| validation plates (C, 95 plates) | low-ring | frozen configuration 1: new segmentation and naming, low-ring capture (FROZEN-1) | chain's masks | development | 9.6 [8.3, 10.5] | +0.9 [-1.6, +3.0] | 6.2 [4.4, 7.4] |
| validation plates (C, 95 plates) | low-ring | true masks and true names, low-ring capture (GTM_T2) | true masks and names (diagnostic) | development | 9.2 [7.6, 10.5] | +2.4 [-0.6, +4.1] | 6.5 [5.0, 7.9] |
| first sealed set, iPhone LiDAR model (A, 285 plates) | standard | shipped pipeline (BASE) | shipped masks | sealed test | 24.7 [22.6, 26.5] | +21.3 [+18.8, +24.0] | 18.7 [16.8, 21.4] |
| first sealed set, iPhone LiDAR model (A, 285 plates) | standard | new segmentation and naming, standard capture (SEG) | chain's masks | sealed test | 24.9 [23.2, 27.7] | +23.0 [+20.1, +24.9] | 18.7 [16.9, 21.7] |
| first sealed set, iPhone LiDAR model (A, 285 plates) | standard | true masks and true names, standard capture (GTM_T0) | true masks and names (diagnostic) | sealed test | 25.4 [23.0, 27.7] | +24.2 [+21.9, +26.8] | 20.4 [19.0, 22.8] |
| first sealed set, iPhone LiDAR model (A, 285 plates) | low-ring | shipped pipeline with the low-ring capture (CAP) | shipped masks | sealed test | 19.1 [17.6, 21.2] | +13.5 [+11.3, +15.9] | 14.1 [11.9, 15.6] |
| first sealed set, iPhone LiDAR model (A, 285 plates) | low-ring | frozen configuration 1: new segmentation and naming, low-ring capture (FROZEN-1) | chain's masks | sealed test | 19.6 [17.8, 21.8] | +15.2 [+13.0, +17.6] | 14.1 [12.2, 16.1] |
| first sealed set, iPhone LiDAR model (A, 285 plates) | low-ring | true masks and true names, low-ring capture (GTM_T2) | true masks and names (diagnostic) | sealed test | 19.7 [17.2, 22.0] | +16.8 [+14.9, +19.7] | 15.1 [12.7, 17.1] |

Files read, with the last commit of each: `results/frozen/val/summary.json` (commit a8683386); `results/confirm/main/summary.json` (commit 8e9187b6). Written by `pipeline/tools/writeup_results_other.py`; the same table as `docs/writeup/tables/seg_registered.csv` (raw values) and `docs/writeup/tables/seg_registered.tex`.
<!-- end: seg_registered -->

<!-- block: seg_cost -->
**Cost of the chain's masks in volume error: the same found items scored with the chain's masks and with the true masks (all size bands)**

| set | label | volume estimator | true volume (mL) | found items | median error % with the chain's masks | median error % with the true masks | difference of medians, points [95 % CI, scene clusters] | difference of medians, points [95 % CI, family clusters] | median of the paired differences | share of pairs with the chain worse |
|---|---|---|---|---|---|---|---|---|---|---|
| validation plates (C) | development | shipped gate (R0) | all | 381 | 9.62 | 9.19 | +0.43 [-0.36, +1.30] | +0.43 [+0.08, +0.98] | 0.04 | 0.51 |
| validation plates (C) | development | space carving (CV) | all | 381 | 10.29 | 10.45 | -0.16 [-0.94, +1.02] | -0.16 [-0.68, +1.17] | -0.21 | 0.48 |
| validation plates (C) | development | plane closing (C2) | all | 381 | 10.24 | 9.42 | +0.83 [+0.07, +1.48] | +0.83 [+0.16, +1.24] | 0.50 | 0.63 |
| validation plates (C) | development | the blend (C1) | all | 381 | 7.78 | 7.55 | +0.23 [-0.28, +1.11] | +0.23 [-0.19, +0.94] | 0.48 | 0.62 |
| first sealed set, iPhone LiDAR model, families used for fitting | development | shipped gate (R0) | all | 694 | 20.73 | 20.91 | -0.19 [-1.59, +1.66] | -0.19 [-1.88, +3.11] | -0.76 | 0.38 |
| first sealed set, iPhone LiDAR model, families used for fitting | development | space carving (CV) | all | 694 | 26.75 | 27.06 | -0.31 [-1.98, +1.16] | -0.31 [-2.75, +1.57] | -1.21 | 0.33 |
| first sealed set, iPhone LiDAR model, families used for fitting | development | plane closing (C2) | all | 694 | 15.07 | 15.10 | -0.03 [-0.80, +0.60] | -0.03 [-0.83, +2.99] | 0.00 | 0.50 |
| first sealed set, iPhone LiDAR model, families used for fitting | development | the blend (C1) | all | 694 | 16.96 | 16.89 | +0.07 [-0.78, +1.57] | +0.07 [-1.16, +2.73] | -0.42 | 0.43 |
| first sealed set, second sensor model nominal, families used for fitting | development | shipped gate (R0) | all | 691 | 23.10 | 20.55 | +2.55 [+0.75, +4.91] | +2.55 [+0.83, +6.33] | 1.46 | 0.59 |
| first sealed set, second sensor model nominal, families used for fitting | development | space carving (CV) | all | 691 | 31.10 | 26.24 | +4.86 [+2.22, +7.36] | +4.86 [+1.90, +7.55] | 1.91 | 0.62 |
| first sealed set, second sensor model nominal, families used for fitting | development | plane closing (C2) | all | 691 | 18.95 | 16.14 | +2.80 [+1.25, +4.44] | +2.80 [+0.65, +5.47] | 1.13 | 0.61 |
| first sealed set, second sensor model nominal, families used for fitting | development | the blend (C1) | all | 691 | 20.90 | 18.87 | +2.03 [+0.81, +3.95] | +2.03 [+0.57, +5.59] | 1.42 | 0.61 |
| first sealed set, iPhone LiDAR model, held-out families (committed table quoted) | development | shipped gate (R0) | all | 513 | 18.45 | 17.86 | +0.59 [-1.32, +2.08] | +0.59 [-3.21, +1.63] | -0.79 | 0.40 |
| first sealed set, iPhone LiDAR model, held-out families (committed table quoted) | development | space carving (CV) | all | 513 | 21.26 | 22.51 | -1.25 [-3.20, +0.14] | -1.25 [-3.60, +0.51] | -1.18 | 0.35 |
| first sealed set, iPhone LiDAR model, held-out families (committed table quoted) | development | plane closing (C2) | all | 513 | 14.05 | 13.69 | +0.36 [-0.58, +1.67] | +0.36 [-1.52, +1.78] | 0.23 | 0.55 |
| first sealed set, iPhone LiDAR model, held-out families (committed table quoted) | development | the blend (C1) | all | 513 | 13.84 | 13.86 | -0.03 [-1.74, +1.77] | -0.03 [-1.58, +1.28] | -0.01 | 0.50 |
| first sealed set, second sensor model nominal, held-out families (committed table quoted) | development | shipped gate (R0) | all | 511 | 19.56 | 18.85 | +0.71 [-1.04, +2.93] | +0.71 [-0.64, +2.50] | 0.60 | 0.53 |
| first sealed set, second sensor model nominal, held-out families (committed table quoted) | development | space carving (CV) | all | 511 | 23.69 | 22.75 | +0.94 [-1.23, +3.24] | +0.94 [-1.20, +2.94] | 1.10 | 0.55 |
| first sealed set, second sensor model nominal, held-out families (committed table quoted) | development | plane closing (C2) | all | 511 | 14.73 | 13.10 | +1.63 [-0.02, +3.22] | +1.63 [-0.79, +2.34] | 0.21 | 0.52 |
| first sealed set, second sensor model nominal, held-out families (committed table quoted) | development | the blend (C1) | all | 511 | 14.94 | 13.73 | +1.22 [-0.31, +2.79] | +1.22 [-1.36, +2.15] | 0.56 | 0.55 |

Difference of medians = median error with the chain's masks minus median error with the true masks on the same found items; a positive value is a cost of the chain's masks. Every plate used here was looked at before, so every row is development evidence.

Files read, with the last commit of each: `results/fullplates/stage2/cost2.csv` (commit 98605fab); `results/fullplates/stage2/hold2_cost.csv` (commit f04d2510). Written by `pipeline/tools/writeup_results_other.py`; the same table as `docs/writeup/tables/seg_cost.csv` (raw values) and `docs/writeup/tables/seg_cost.tex`.
<!-- end: seg_cost -->

Found and missed: the chain finds 1207 of the 1209 scored items of the first sealed set (the shipped pipeline 1208), all 381 items of the validation plates, and 1203 of 1209 under the second sensor model (the shipped pipeline 1207). Extras per plate: 0.40 for the chain against 0.46 for the shipped pipeline on the first sealed set, and 0.11 against 0.24 on the validation plates. The registered paired differences in extras per plate, scene-clustered: the low-ring capture alone (CAP minus BASE) +0.21 [+0.12, +0.32], the new segmentation and naming alone (SEG minus BASE) -0.17 [-0.24, -0.12], frozen configuration 1 minus the shipped pipeline -0.07 [-0.16, +0.03]. The absorbed-fragment count is 0 in every row.

Cost of the masks: at the shipped volume estimator with the low-ring capture the chain's median volume error on the first sealed set is 19.6 [17.8, 21.8] % against 19.7 [17.2, 22.0] % for the arm with true masks and true names; with the standard capture it is 24.9 [23.2, 27.7] % against 25.4 [23.0, 27.7] %; on the validation plates 9.6 [8.3, 10.5] % against 9.2 [7.6, 10.5] %. In the later stage, on the same found items, the median error with the chain's masks minus the median error with the true masks lies between -0.3 and +0.8 points for the four volume estimators on the validation plates and on the first sealed set (families used for fitting) under the iPhone LiDAR model, and between +2.0 and +4.9 points under the second sensor model, where every scene-clustered interval lies above 0.

**Label.** First sealed set, iPhone LiDAR model: sealed test for the registered quantities (found and missed items, extras per plate, volume error of the arms); the set has been a development set since it was scored. Validation plates: development. Second sensor model: exploratory (a pre-registered sensitivity row without a label). The cost-of-masks table: development, "every plate used here has been looked at before" (`docs/FULL_PLATES_CHAIN.md` section 0.1); the rows of the held-out families are the committed table of the document's fifth section, quoted.

**What it means and what limits it.** From the first sealed test's own reading (`docs/CONFIRM_RESULTS.md` sections 4.1 and 5): no harm flag fired for frozen configuration 1, for the capture alone or for the segmentation and naming alone; the capture alone has 0.21 more extras per plate than the shipped pipeline, which meets the first condition of the extras criterion (lower interval bound above 0) but not the second (point estimate above 0.25). The same document finds that the whole volume effect is carried by the capture change, and that the segmentation and naming package changes the volume error by +0.2 [-0.2, +1.3] points. The chain document declared that the masks would cost little and records that expectation as failed (section 3.6): the differences it read were within the declared 1.5 points for the iPhone LiDAR model, and outside the declared range of 1.0 to 3.5 for the space carving estimator under the second sensor model (+5.00 there, where missed items count as 100; the table above uses found items only). Limits stated by the documents: everything is simulated; the match of kept items to true items uses ground-truth points, so found and extra counts depend on that rule (`docs/CONFIRM_PREREG.md` threat 4: a more fragmented segmentation could gain rows, which is why fragments are absorbed); the family-clustered intervals rest on few family units and are unstable, so the scene-clustered intervals stand next to them (`docs/FULL_PLATES_CHAIN.md` section 7).

### 1.2 Naming: the arms of the second naming study

Sources: `docs/NAMER2.md` (commit f138e84b), `docs/writeup/tables/name_cal.csv`, `docs/writeup/tables/name_levels.csv`, `docs/writeup/tables/name_hold.csv`, `results/namer2/selection.json` (commit 313540ec).

**Question.** Which naming stage gives the lowest median per-plate calorie error when the masks, crops and volumes of frozen configuration 1 are held fixed and only the name of an item changes?

**Design.** Data: plates only. The choice used the plates with a calorie truth of the validation set (55 plates, V), of the older development set (21 plates, D) and of the first sealed set without the 11 held-out families (91 plates, S-FIT): 167 plates. The held-out families (71 plates, 514 items) were scored once, after the selection was committed. Arms: the shipped naming of frozen configuration 1 (N0: SigLIP 2 shortlist of ten, MiniCPM-V chooses) against seven new arms (an open chooser with Qwen3-VL-32B, N1; a paid chooser over the same list, N2; paid free naming, N3; a paid chooser over the shortlist plus the paid free names, N4; an open chooser over the shortlist plus the open free names, N5; an open chooser over a shortlist of 30, X1; open free naming alone, X2) and three oracles that are reported and never selectable. Declared beforehand (section 0 of the document, committed before any new arm produced a name): the primary is the median per-plate calorie error; an arm qualifies if the upper end of the pooled interval of its difference to N0 is below 0 and no single set is worse than N0 by more than 2.0 points; seven arms are compared without a correction for multiplicity, so that qualifying is a development decision and not a confirmation.

**Result.**

<!-- block: name_cal -->
**Second naming study: calorie error per plate of each naming arm on the plates used for selection (development)**

| arm | what it is | kind | median per-plate calorie error % [95 % CI], 167 plates | difference to N0, points [95 % CI] | difference on V, points | on D | on S-FIT | worst set, points (limit +2.0) | qualifies by the declared rule |
|---|---|---|---|---|---|---|---|---|---|
| N0 | shipped naming of frozen configuration 1: SigLIP 2 shortlist of 10, MiniCPM-V chooses (reference) | reference | 26.6 [22.7, 32.0] | n/a | n/a | n/a | n/a | n/a | reference |
| N1 | open chooser, Qwen3-VL-32B over the shortlist and 'none of these' | open | 19.1 [16.8, 23.3] | -7.6 [-13.7, -2.3] | -8.7 | +5.8 | -12.2 | +5.8 | no |
| N2 | paid chooser over the same list | paid | 21.3 [19.4, 24.5] | -5.4 [-11.2, -0.7] | -6.1 | +15.1 | -9.0 | +15.1 | no |
| N3 | paid free naming, first name priced | paid | 22.7 [16.9, 30.3] | -4.0 [-11.9, +3.7] | -9.4 | -6.2 | +0.8 | +0.8 | no |
| N4 | paid chooser over the shortlist plus the paid free names | paid | 26.1 [21.4, 33.0] | -0.5 [-9.0, +7.5] | -4.7 | +1.1 | +1.5 | +1.5 | no |
| N5 | open chooser over the shortlist plus the open free names | open | 25.1 [21.7, 31.3] | -1.5 [-7.7, +4.8] | +1.2 | +1.5 | -6.1 | +1.5 | no |
| X1 | open chooser over a shortlist of 30 | open | 25.1 [19.7, 29.3] | -1.5 [-9.3, +3.6] | -6.6 | +8.9 | -6.1 | +8.9 | no |
| X2 | open free naming alone, first name priced | open | 35.7 [30.9, 42.5] | +9.0 [+0.6, +16.9] | +17.0 | +4.7 | +2.4 | +17.0 | no |
| O1 | oracle: perfect chooser over the shortlist, exact level (never selectable) | oracle | 23.8 [19.6, 27.7] | -2.9 [-8.4, +0.2] | -3.6 | -7.4 | -3.8 | n/a | never selectable |
| O1p | oracle: perfect chooser over the shortlist, price level (never selectable) | oracle | 22.2 [19.0, 27.4] | -4.4 [-9.8, 0.0] | -4.9 | -7.4 | -3.8 | n/a | never selectable |
| O2 | oracle: every item under its true name (never selectable) | oracle | 11.7 [8.9, 14.7] | -14.9 [-22.1, -10.2] | -18.8 | -12.3 | -9.1 | n/a | never selectable |

Plates: V (validation) 55, D (older development) 21, S-FIT (first sealed set without the held-out families) 91, pooled 167. Decision recorded in `results/namer2/selection.json`: n0_stays; selected arm N0; arms scored 7; arms that qualify 0. Rule (`docs/NAMER2.md 0.8`): the pooled interval of the difference to N0 lies below 0 and no set is worse than +2.0 points.

Files read, with the last commit of each: `results/namer2/tables.csv` (commit 313540ec); `results/namer2/selection.json` (commit 313540ec). Written by `pipeline/tools/writeup_results_other.py`; the same table as `docs/writeup/tables/name_cal.csv` (raw values) and `docs/writeup/tables/name_cal.tex`.
<!-- end: name_cal -->

<!-- block: name_levels -->
**Second naming study: how often the item gets the right name, at three levels, pooled over the three sets (development)**

| arm | items | exact name, % [95 % CI] | same price, % [95 % CI] | judged right, % [95 % CI] | judged, difference to N0, points [95 % CI] |
|---|---|---|---|---|---|
| N0 | 1142 | 27.5 [24.6, 30.5] | 36.1 [32.9, 39.3] | 46.8 [43.5, 50.0] | n/a |
| N1 | 1142 | 17.9 [15.5, 20.2] | 27.0 [24.2, 29.8] | 37.0 [33.9, 40.0] | -9.8 [-12.5, -7.1] |
| N2 | 1142 | 23.6 [21.0, 26.2] | 37.9 [34.8, 40.9] | 50.2 [47.1, 53.2] | +3.4 [+0.9, +6.0] |
| N3 | 1142 | 22.8 [20.0, 25.5] | 38.0 [34.8, 41.2] | 51.6 [48.7, 54.5] | +4.8 [+1.9, +7.8] |
| N4 | 1142 | 14.9 [12.7, 17.0] | 34.0 [30.9, 37.1] | 51.2 [48.3, 54.1] | +4.5 [+1.6, +7.4] |
| N5 | 1142 | 12.5 [10.5, 14.6] | 25.0 [22.2, 27.9] | 34.8 [31.8, 37.8] | -12.0 [-15.0, -8.9] |
| X1 | 1142 | 18.2 [15.9, 20.6] | 26.5 [23.9, 29.2] | 35.2 [32.2, 38.2] | -11.6 [-14.3, -8.7] |
| X2 | 1142 | 17.4 [15.2, 19.8] | 28.5 [25.7, 31.5] | 35.5 [32.5, 38.4] | -11.3 [-14.4, -8.2] |
| O1 | 1142 | 55.1 [52.1, 58.0] | 59.1 [56.0, 62.1] | 61.2 [58.1, 64.2] | +14.4 [+12.2, +16.7] |
| O1p | 1142 | 55.1 [52.1, 58.0] | 64.7 [61.8, 67.6] | 61.7 [58.7, 64.8] | +15.0 [+12.7, +17.4] |
| O2 | 1142 | 99.9 [99.7, 100.0] | 99.9 [99.7, 100.0] | 99.9 [99.7, 100.0] | +53.2 [+50.0, +56.4] |

Exact: the name equals the true name; same price: the name maps to the same calorie-table row as the true name; judged: exact, or both language-model judges accept the name (rubric of the name-judge study). Intervals are scene-clustered, B = 10 000.

Files read, with the last commit of each: `results/namer2/tables.csv` (commit 313540ec). Written by `pipeline/tools/writeup_results_other.py`; the same table as `docs/writeup/tables/name_levels.csv` (raw values) and `docs/writeup/tables/name_levels.tex`.
<!-- end: name_levels -->

<!-- block: name_hold -->
**Second naming study: the held-out families, scored once after the selection was committed (only N0 and the oracles, because N0 stayed)**

| arm | plates | median per-plate calorie error % [95 % CI] | difference to N0, points [95 % CI] | items | exact name, % [95 % CI] | same price, % [95 % CI] | judged right, % [95 % CI] |
|---|---|---|---|---|---|---|---|
| N0 | 71 | 33.6 [23.6, 43.3] | n/a | 514 | 35.0 [31.0, 39.1] | 51.8 [47.5, 56.1] | 55.6 [51.2, 60.3] |
| O1 | 71 | 23.6 [18.3, 35.7] | -10.0 [-17.2, 0.0] | 514 | 71.8 [67.5, 75.8] | 74.9 [70.8, 78.7] | 76.3 [72.2, 80.0] |
| O1p | 71 | 22.2 [16.5, 33.6] | -11.5 [-19.7, -1.2] | 514 | 71.8 [67.5, 75.8] | 86.6 [83.3, 89.6] | n/a |
| O2 | 71 | 21.2 [14.5, 24.5] | -12.4 [-23.5, -4.2] | 514 | 99.8 [99.4, 100.0] | 99.8 [99.4, 100.0] | 99.8 [99.4, 100.0] |

Files read, with the last commit of each: `results/namer2/hold.csv` (commit 7242afc0). Written by `pipeline/tools/writeup_results_other.py`; the same table as `docs/writeup/tables/name_hold.csv` (raw values) and `docs/writeup/tables/name_hold.tex`.
<!-- end: name_hold -->

By the declared rule no arm qualifies, so the shipped naming N0 stays. N1 has the lowest median calorie error (19.1 [16.8, 23.3] % against 26.6 [22.7, 32.0] %, difference -7.6 [-13.7, -2.3] points) and is worse than N0 on the older development plates by +5.8 points, which breaks the guard of 2.0 points. N2 is second (pooled -5.4 [-11.2, -0.7]) and breaks the guard on the same set (+15.1). The pooled intervals of N3, N4, N5 and X1 include 0, and X2 is worse (+9.0 [+0.6, +16.9]). Name accuracy does not follow the calorie error: at the judged level N2, N3 and N4 are above N0 (50.2 %, 51.6 % and 51.2 % against 46.8 %), N1 is below (37.0 %), and N1's exact and same-price levels are also below N0's (exact 17.9 against 27.5 %, same price 27.0 against 36.1 %).

**Label.** Development: the choice plates were looked at before, the first sealed set is development data since it was scored, and the selection used them. The held-out families were scored once after the selection was committed and are reported as "families not used for fitting"; only N0 and the oracles have a result there. No sealed test.

**What it means and what limits it.** The document's own reading (sections 2.1 and 2.8): N1's gain in calorie error is not a gain in right names by any name metric of the study; with these data one cannot tell better calorie-typical names from compensating errors, because N0's signed median error is -11.9 [-19.2, -3.8] % on the choice plates and +0.1 [-10.4, +16.3] % on the held-out plates; the declared primary (median) and the mean error do not rank the arms alike. Thin evidence stated there: few plates (21 for the older development set), no arm other than N0 was scored on families not used for fitting, seven arms were compared without a correction, and every number is conditional on the masks and volumes of frozen configuration 1. Not done: the train development set, any held-out result for an arm other than N0, a judged level for the oracle O1p on the held-out families (two pairs without a verdict).

### 1.3 Calories per plate, end to end, and the anatomy of their error

Sources: `docs/CONFIRM_RESULTS.md` (commit 00af5dab), `docs/CONFIRM_ANATOMY.md` (commit 7d74837c), `docs/writeup/tables/kcal_arms.csv`, `docs/writeup/tables/kcal_decomp.csv`, `results/confirm/main/summary.md` (commit 8e9187b6).

**Question.** What is the median per-plate calorie error of each arm of the first sealed test, and which part of that error comes from the volume and which from the calories per millilitre?

**Design.** Data: the calorie population of the first sealed set, the 98 of 285 plates on which every scored item has mass and calories and no mass is marked suspect; the 55 validation plates as a development comparison. Arms: the five registered arms and four diagnostic arms. Declared beforehand: hypothesis H5, the median per-plate calorie error of frozen configuration 1 minus that of the shipped pipeline, on the calorie population, with a scene-clustered interval and the rule that the upper bound must lie below 0. The anatomy is post hoc: the signed error e of a plate is split into a volume term V (the calorie-weighted volume error), a term R for calories per millilitre (density, calories per gram and names together) and a cross term X.

**Result.**

<!-- block: kcal_arms -->
**Calories end to end per plate, the arms of the first sealed test (iPhone LiDAR model)**

| arm | kind | per-plate calorie error, median % [95 % CI] | per-plate signed error, median % [95 % CI] | difference to the shipped pipeline, points [95 % CI] | right name on the right item, same price, % [95 % CI] | validation plates, per-plate calorie error % [95 % CI] (development) |
|---|---|---|---|---|---|---|
| shipped pipeline (BASE) | registered arm | 37.2 [27.1, 46.4] | -17.5 [-29.1, -9.3] | n/a | 18.0 [15.5, 20.7] | 53.0 [44.0, 56.2] |
| shipped pipeline with the low-ring capture (CAP) | registered arm | 43.2 [35.4, 48.1] | -24.6 [-41.4, -19.9] | +5.9 [-1.9, +15.8] | 16.8 [14.4, 19.5] | 52.5 [47.7, 63.3] |
| new segmentation and naming, standard capture (SEG) | registered arm | 18.0 [14.4, 27.7] | +6.7 [-3.9, +11.6] | -19.3 [-28.6, -4.4] | 38.6 [35.7, 41.7] | 27.4 [20.2, 34.8] |
| frozen configuration 1: new segmentation and naming, low-ring capture (FROZEN-1) | registered arm | 23.3 [20.7, 28.6] | -2.6 [-12.1, +7.6] | -13.9 [-23.2, -1.6] | 39.0 [36.1, 41.9] | 26.3 [22.7, 32.4] |
| frozen configuration 1 with the shipped 8B namer (NAM8) | registered arm | 37.5 [27.9, 43.3] | -21.0 [-33.9, -9.9] | +0.2 [-9.8, +10.1] | 27.0 [24.0, 30.2] | 47.7 [31.0, 51.2] |
| true masks and true names, standard capture (GTM_T0) | diagnostic arm | 16.7 [10.2, 24.1] | +6.9 [+1.3, +13.7] | n/a | 100.0 [100.0, 100.0] | 9.8 [5.9, 11.5] |
| true masks and true names, low-ring capture (GTM_T2) | diagnostic arm | 16.9 [12.4, 22.7] | +1.8 [-3.6, +12.4] | n/a | 99.9 [99.7, 100.0] | 7.6 [5.7, 9.4] |
| chain's masks, true names, standard capture (ORN_T0) | diagnostic arm | 15.5 [11.6, 22.9] | +6.0 [+0.8, +12.2] | n/a | 94.0 [92.1, 95.8] | 8.7 [5.7, 9.4] |
| chain's masks, true names, low-ring capture (ORN_T2) | diagnostic arm | 16.0 [12.4, 23.0] | +0.9 [-4.7, +8.2] | n/a | 95.1 [93.5, 96.6] | 7.5 [5.4, 9.0] |

Plates: the calorie population of the first sealed set, 98 of 285 plates (every scored item has mass and calories and the manifest marks no suspect mass); 55 validation plates. Sealed test: the registered arms of the first sealed set. The diagnostic arms use true masks or true names by construction and no decision depends on them. Intervals: scene-clustered bootstrap, B = 10 000.

Files read, with the last commit of each: `results/confirm/main/summary.json` (commit 8e9187b6); `results/frozen/val/summary.json` (commit a8683386); `results/confirm/main/rows_scenes.csv` (commit 8e9187b6). Written by `pipeline/tools/writeup_results_other.py`; the same table as `docs/writeup/tables/kcal_arms.csv` (raw values) and `docs/writeup/tables/kcal_arms.tex`.
<!-- end: kcal_arms -->

<!-- block: kcal_decomp -->
**Anatomy of the calorie error of the first sealed set: volume term and calories-per-millilitre term (exploratory, post hoc, not pre-registered)**

| arm | plates | per-plate calorie error as published, median % [95 % CI] | signed error e, median % [95 % CI] | volume term V, median [95 % CI] | calories-per-millilitre term R, median [95 % CI] | cross term X, median [95 % CI] | error if the volume were exact, median % [95 % CI] | error if calories per mL were exact, median % [95 % CI] |
|---|---|---|---|---|---|---|---|---|
| shipped pipeline (BASE) | 98 | 37.2 [27.1, 46.4] | -17.5 [-29.1, -9.3] | +12.9 [+9.4, +17.7] | -23.4 [-36.5, -16.1] | -4.7 [-6.4, -2.1] | 34.0 [23.5, 45.4] | 16.5 [10.8, 19.1] |
| shipped pipeline with the low-ring capture (CAP) | 98 | 43.2 [35.4, 48.1] | -24.6 [-41.4, -19.9] | +7.7 [+5.1, +12.6] | -27.0 [-44.4, -17.6] | -2.5 [-4.2, -1.4] | 39.4 [30.5, 50.1] | 13.4 [9.1, 16.1] |
| new segmentation and naming, standard capture (SEG) | 98 | 18.0 [14.4, 27.7] | +6.7 [-3.9, +11.6] | +14.1 [+9.6, +19.5] | -5.7 [-13.0, +0.6] | -2.9 [-4.0, -1.2] | 19.1 [15.4, 24.0] | 17.3 [11.4, 19.8] |
| frozen configuration 1: new segmentation and naming, low-ring capture (FROZEN-1) | 98 | 23.3 [20.7, 28.6] | -2.6 [-12.1, +7.6] | +10.2 [+6.9, +15.7] | -7.3 [-14.8, -0.9] | -1.8 [-3.1, -0.6] | 22.0 [17.7, 29.2] | 14.6 [9.7, 17.5] |

e = V + R + X plus the missed and spurious items (zero in the median). V is the calorie-weighted volume error, R the error of calories per millilitre (density, calories per gram and names together), X the cross term. Medians of terms do not add up to the median of e. Label of the source tables: exploratory, post hoc, not pre-registered. Intervals: scene-clustered, B = 10 000.

Files read, with the last commit of each: `results/confirm_anatomy/q4_kcal_terms.csv` (commit 7d74837c); `results/confirm_anatomy/q4_cancellation.csv` (commit 7d74837c). Written by `pipeline/tools/writeup_results_other.py`; the same table as `docs/writeup/tables/kcal_decomp.csv` (raw values) and `docs/writeup/tables/kcal_decomp.tex`.
<!-- end: kcal_decomp -->

H5 is supported: 23.3 % for frozen configuration 1 against 37.2 % for the shipped pipeline, difference -13.9 [-23.2, -1.6] points. The arm with the new segmentation and naming and the standard capture has the lowest per-plate error of the registered arms (18.0 [14.4, 27.7] %); its difference to frozen configuration 1 (+5.4 [-3.0, +10.3] points) includes 0, and the low-ring capture alone does not lower the per-plate error (CAP minus BASE +5.9 [-1.9, +15.8]). With true masks and true names the error is 16.9 [12.4, 22.7] % (low-ring capture) and with the chain's masks and true names 16.0 [12.4, 23.0] %. The anatomy gives, for the new segmentation and naming and for frozen configuration 1: volume term +14.1 [+9.6, +19.5] and +10.2 [+6.9, +15.7], calories-per-millilitre term -5.7 [-13.0, +0.6] and -7.3 [-14.8, -0.9]; with exact calories per millilitre the errors would be 17.3 [11.4, 19.8] and 14.6 [9.7, 17.5] %.

**Label.** Sealed test for the registered rows of the first sealed set (H5 and the arms' per-plate errors; the document labels H5 supported); the contrast of the shipped 8B namer arm is exploratory by the registration; the anatomy is "exploratory, post hoc, not pre-registered", and the validation column is development.

**What it means and what limits it.** The anatomy's own reading (`docs/CONFIRM_ANATOMY.md` section 4): the lead of the new segmentation and naming alone over frozen configuration 1 is a cancellation within noise, because both arms over-estimate volume and under-estimate calories per millilitre, and the former does so more on volume; with exact calories per millilitre the order flips, and with exact volume nothing improves. Limits stated in `docs/CONFIRM_RESULTS.md` section 8: everything is simulated; the shipped pipeline is a weak namer (right name on the right item 18.0 % at the same-price level), so the hypotheses on names and calories are easy against it; the calorie truth comes from the same food-composition table that the pipeline prices with (circular); H5 uses only 98 of the 285 plates; the per-plate intervals are wide because the population is small.

## 2. Segmentation studies

To be written. Planned: prompting SAM 3 for food (`docs/SAM_PROMPTING.md`), robustness (`docs/segmentation_robustness.md`), masks first versus automatic order (`docs/FAMILY_M.md`), multi-view consensus of masks (`docs/HEATMAP_CONSENSUS.md`), masks on the real scans (`docs/REAL_MASKS.md`), the model survey and the model zoo (`docs/model_survey.md`, `docs/MODEL_ZOO.md`).

## 3. Naming studies

To be written. Planned: crop naming (`docs/CROP_NAMING.md`), naming from 3D context (`docs/NAME_3D.md`), the name judge and its validation (`docs/NAME_JUDGE.md`), the second naming study with its seven arms (`docs/NAMER2.md`).

## 4. Density and calories

To be written. Planned: the density table and its sources (`docs/density.md`), the density agent (`docs/DENSITY_AGENT.md`), the fallback pricing through ingredients (`docs/KCAL_FALLBACK.md`), the calorie paths compared (`docs/KCAL_PATHS.md`), the end-to-end baseline (`docs/KCAL_E2E_BASELINE.md`), the validation table (`docs/VAL_DEV_TABLE.md`), and one slot for the two density and calorie lines of the parallel session.

## 5. Public data and external benchmarks

To be written. Planned: the MADiMA data (`docs/MADIMA23.md`), the single-food benchmark built from MetaFood3D, segmentation, naming and calorie side only (`docs/MF3D_SINGLE.md`), the Nutrition5k pre-registration (`docs/n5k_preregistration.md`).

## 6. The system design studies for the agent

To be written. Planned: `docs/AGENT_SYSTEM_DESIGN.md` and `docs/AGENT_SYSTEM_DESIGN_VAL.md`: what they estimated about where the calorie error comes from (volume, name, density).

## 7. Run time and compute

To be written. Planned table: stage, hardware, time or cost, source; "not recorded" where nothing is written.

## 8. Negative and null results

To be written. Planned table: study, what was hoped, what came out, source.

## 9. Pending slots, open questions and what is not recorded

To be written. Slots: the second sealed test (its numbers will come from the scored files of the second sealed set once they exist); the two lines of the parallel session (section 4).
