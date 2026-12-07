# Segmentation, naming, density, calories, public benchmarks and compute: benchmarks and results

Part of the writeup kit (`docs/writeup/README.md`). Written for a reader who has not followed the project. Every number names the committed file it comes from. The headline tables of section 1 are written by `pipeline/tools/writeup_results_other.py` into marked blocks (a test compares each block and each file of `docs/writeup/tables/` with a fresh rendering from the committed result files); the numbers of the prose are checked by `pipeline/tools/writeup_numcheck.py` against the files that the section names. The results about volume and reconstruction are in `docs/writeup/RESULTS_VOLUME.md`.

Sources: `docs/FROZEN_CONFIG.md` (commit 28230e79), `docs/CONFIRM_RESULTS.md` (commit 00af5dab), `docs/NAMER2.md` (commit f138e84b).

**Status: partly written.** Sections 1 to 4 (the headline tables, the segmentation, naming, density and calorie studies) are written; sections 5 to 9 are outlines that name the studies and their documents and are filled in steps. A heading that still says "To be written" has no content yet.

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

Sources: `docs/CONFIRM_RESULTS.md` (commit 00af5dab), `docs/FULL_PLATES_CHAIN.md` (commit 42f7682d), `docs/CONFIRM_PREREG.md` (commit c84cc05f), `docs/writeup/tables/seg_found.csv`, `docs/writeup/tables/seg_registered.csv`, `docs/writeup/tables/seg_cost.csv`, `results/confirm/main/summary.md` (commit 8e9187b6), `results/frozen/val/summary.md` (commit a8683386).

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

Found and missed: the chain finds 1207 of the 1209 scored items of the first sealed set (the shipped pipeline 1208), all 381 items of the validation plates, and 1203 of 1209 under the second sensor model (the shipped pipeline 1207). Extras per plate: 0.40 for the chain against 0.46 for the shipped pipeline on the first sealed set; on the 95 validation plates the chain adds 10 extra items and the shipped pipeline 23. The registered paired differences in extras per plate, scene-clustered: the low-ring capture alone (CAP minus BASE) +0.21 [+0.12, +0.32], the new segmentation and naming alone (SEG minus BASE) -0.17 [-0.24, -0.12], frozen configuration 1 minus the shipped pipeline -0.07 [-0.16, +0.03]. The absorbed-fragment count is 0 in every row.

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

H5 is supported: 23.3 [20.7, 28.6] % for frozen configuration 1 against 37.2 [27.1, 46.4] % for the shipped pipeline, difference -13.9 [-23.2, -1.6] points. The arm with the new segmentation and naming and the standard capture has the lowest per-plate error of the registered arms (18.0 [14.4, 27.7] %); its difference to frozen configuration 1 (+5.4 [-3.0, +10.3] points) includes 0, and the low-ring capture alone does not lower the per-plate error (CAP minus BASE +5.9 [-1.9, +15.8]). With true masks and true names the error is 16.9 [12.4, 22.7] % (low-ring capture) and with the chain's masks and true names 16.0 [12.4, 23.0] %. The anatomy gives, for the new segmentation and naming and for frozen configuration 1: volume term +14.1 [+9.6, +19.5] and +10.2 [+6.9, +15.7], calories-per-millilitre term -5.7 [-13.0, +0.6] and -7.3 [-14.8, -0.9]; with exact calories per millilitre the errors would be 17.3 [11.4, 19.8] and 14.6 [9.7, 17.5] %.

**Label.** Sealed test for the registered rows of the first sealed set (H5 and the arms' per-plate errors; the document labels H5 supported); the contrast of the shipped 8B namer arm is exploratory by the registration; the anatomy is "exploratory, post hoc, not pre-registered", and the validation column is development.

**What it means and what limits it.** The anatomy's own reading (`docs/CONFIRM_ANATOMY.md` section 4): the lead of the new segmentation and naming alone over frozen configuration 1 is a cancellation within noise, because both arms over-estimate volume and under-estimate calories per millilitre, and the former does so more on volume; with exact calories per millilitre the order flips, and with exact volume nothing improves. Limits stated in `docs/CONFIRM_RESULTS.md` section 8: everything is simulated; the shipped pipeline is a weak namer (right name on the right item 18.0 % at the same-price level), so the hypotheses on names and calories are easy against it; the calorie truth comes from the same food-composition table that the pipeline prices with (circular); H5 uses only 98 of the 285 plates; the per-plate intervals are wide because the population is small.

## 2. Segmentation studies

Each study below has the same shape: question, design, result, label, what it means and what limits it, sources. The numbers of a study are in the files named in its sources line. Everything is simulated unless the text says otherwise.

### 2.1 Prompting SAM 3 for food

**Question.** Two mask problems had been measured earlier: a generic prompt can give one mask that spans two touching foods, and a prompt with a food name can fire on the neighbouring food. Can better use of SAM 3 itself (cropping, tiling, exemplar prompts, rendered views, filtering of the detections) fix them? (Internal label: samprompt2.)

**Design.** Data: 40 development scenes with ground-truth masks (122 scored items; the development scenes include 19 bowls) and 29 test scenes (101 items), simulated scans of meals built from scanned food meshes. About a dozen arms (P0 to P8) change the input views (a native-resolution dish crop, tiles, rendered views), the prompt (exemplar boxes, negative exemplars, 3D-consistent box prompts) or filter the detections (score floors, suppression of overlapping masks, keeping the k best detections per name). The ground-truth inputs at inference are the food names (and, where an arm says so, the count per name); ground-truth masks are used for scoring only. Declared beforehand, on 2026-12-03 before any arm was scored: the protocol, the arms and an adoption rule (an arm wins if a primary metric improves on the development scenes with the scene-clustered 95 % interval excluding 0, while the median per-item volume error is not worse by more than 2 points and the extras per scene not worse by more than 0.25). Three dated addenda followed: one after the baseline's 2D metrics were seen and before any other arm was scored, one after the single-arm development results and before any combination, and the freeze before any test scoring.

**Result.** Development, paired against the baseline dump P0, scene-clustered 95 % intervals. The premise of merged masks did not hold on these scenes: the share of true items whose best mask is shared with another item is 0.1 % [0.0, 0.3], so the arms aimed at merging could only be tested for harm. The name prompt fires on a food of another name over 34.8 % [26.1, 42.6] of the detected area (test 44.4 % [34.6, 52.5]), although the top-scoring detection per frame and name is on the right food in 98.7 % of the cases (test 91.8 %). The winner is the filter that keeps, per frame and name, the k best detections, k being the count of that name (P8a): own-name accuracy +17.2 [+9.6, +25.9] percentage points and the wrong-food share of the name-prompt area -32.7 [-38.0, -25.6]; the variant with k = 1 (P8b), which needs no counts, gives +15.6. Exemplar refinement on the full frame (P3fg) was also adopted (wrong-food share -9.8, aligned 3D mIoU +0.019 [+0.009, +0.030]). Not adopted: the native-resolution crop (no effect, twice the run time), tiles (harm), negative boxes for the generic prompt (items are dropped), rendered views (own-name accuracy -21.3 [-33.8, -9.2] points), 3D-consistent box prompts (mIoU -0.076 [-0.098, -0.059]), score floors and suppression (the naming gain is not significant). Apart from the rejected rendered-views arm (+26.0 [+9.3, +37.2] points), no arm moved the per-item volume error (-1.6 to +1.2 points, every interval contains 0). The pre-stated combination Ca (P8a after P3fg) was frozen on the development scenes with own-name accuracy 84.4 % [76.8, 91.2] (P8a alone 83.6 %, baseline 66.4 %). On the 29 test scenes, run once with the frozen configuration: own-name accuracy 60.4 [51.5, 69.1] % for the baseline, 79.2 [71.3, 86.1] % for Ca (+18.8 [+9.1, +28.3]) and 79.2 % for P8a alone (+18.8 [+9.7, +27.8]); the per-name volume error with the pipeline's own names 88.9 % for the baseline, 16.3 % for Ca and 16.0 % for P8a alone; the per-item volume error 11.3 % to 11.7 % (+0.4 [-1.4, +3.5]). With the frozen heat-map assignment of section 2.4 the accuracy is 89.1 % for the baseline and 94.1 % for Ca (+5.0 [-2.3, +13.3], the interval includes 0). Frozen configuration 1 uses P8a alone: P3fg adds +0.8 points on the development scenes and 0 on the test scenes (not significant) at about 17 s of GPU time more per scene (`docs/FROZEN_CONFIG.md` section 4.2).

**Label.** Development. The 40 development scenes (122 items) selected the arms. The 29 test scenes were run once with the frozen configuration after a committed freeze, but they had already been scored by the heat-map consensus study (phase 1 and part A; its first scoring of these scenes was on 2026-12-02, see the heat-map study below) and by the dish fit, which the document names as the earlier scorings. This is a later use of a held-out set, so the kit counts it as development evidence.

**What it means and what limits it.** The document's own reading: the main finding is that keeping the top detections per name raises the pipeline's own-name accuracy from about 66 % to 83 % on the development scenes and from 60 % to 79 % on the test scenes, at no GPU cost; the heat-map assignment of section 2.4 stays the stronger layer when names must be right (94.3 % to 98.4 % on the development scenes). Limits it states: the arms aimed at merged masks were never tested where merging occurs (the untidy-plating benchmark was not ready); the arm P8a takes the count of each name from the ground truth (frozen configuration 1 replaces the oracle names and counts by those of its own naming step); the sets are small (122 and 101 items), so the intervals for volume are wide; the test scenes had been used before; there are no real scans.

**Sources:** `docs/SAM_PROMPTING.md` (commit 563303f9), `results/sp2/dev/report.md` (commit a4af1e50), `results/sp2/test/report.md` (commit a4af1e50), `results/sp2/dev/sweep.md` (commit a4af1e50), `docs/FROZEN_CONFIG.md` (commit 28230e79), `docs/HEATMAP_CONSENSUS.md` (commit 9e32d07d).

### 2.2 Robustness of the segmentation (a plan; not run)

**Question.** How robust are SAM 3 and the multi-view fusion of its masks to image corruption, depth noise, the number of frames and the wording of the prompt on food scenes?

**Design.** A literature review and a two-week experiment plan compiled on 2026-09-28: 12 to 15 scans stratified by difficulty, every 30th frame labelled; 8 image corruptions at three severities plus the clean image; depth noise at three levels, edge-biased hole dropout at three levels and frame strides from 1 to 16; 3 prompt granularities with 3 synonyms each; utensil occlusions at three severities; robustness aggregates over metrics of frame mIoU, false-positive rate, drift, volatility, 3D re-projection mIoU and volume error. The compute estimate is 60 to 120 GPU-hours on an L40S.

**Result.** None. The document is a plan and records no measurement. A review of the project on 2026-10-14 states that the plan "is entirely unimplemented (no corruption harness, no labelled scans, no PTv3/Sonata code in main)". The only results directory that carries the word robustness, `results/robustness/`, holds a stratified replay of the volume (2026-11-30), which is not this plan.

**Label.** Not applicable: nothing was scored.

**What it means and what limits it.** The questions of the plan (corruption, frame stride, prompt wording) were not answered by it. Robustness evidence of another kind exists in the project (the second sensor model of the headline tables, the stratified replays in `results/robustness/`) and is not the experiment planned here.

**Sources:** `docs/segmentation_robustness.md` (commit 7ea7df91), `docs/review_2026-10-14_synth_and_pipeline.md` (commit 03f2844c).

### 2.3 Masks first versus the automatic order (family M)

**Question.** In the automatic chain the poses are refined before any mask exists. Does handing the masks to the refinement first, the order that the component studies used, change the volume, the names or the calories? (Internal label: sensitivity family M.)

**Design.** A sensitivity family registered with the first sealed test, four arms (the shipped pipeline, the capture alone, the new segmentation and naming, frozen configuration 1), each in the automatic order and masks-first. The chain's own saved masks are handed to the shipped entry point first; no SAM 3, no namer, no GPU. Run on the 21 older development plates (66 scored items) and on the two real scans (4 items), then once on the first sealed set (285 plates, 1209 items, 1140 cells, no crash row). Nothing was tuned; intervals are scene-clustered 95 %.

**Result.** First sealed set, median per-item volume error, automatic order then masks-first: shipped pipeline 24.7 % then 25.2 %, capture alone 19.1 % then 19.2 %, new segmentation and naming 24.9 % then 25.7 %, frozen configuration 1 19.6 % then 19.6 %; paired changes +0.6 [-0.6, +1.7], +0.0 [-1.1, +0.9], +0.8 [-0.7, +1.7] and -0.0 [-0.9, +1.2] points, every interval contains 0. The registered primary contrast (frozen configuration 1 minus the shipped pipeline) is -5.1 [-6.7, -3.2] in the automatic order and -5.7 [-7.2, -3.4] masks-first, the difference of the two -0.6 [-1.9, +1.1]. The refinement decision differs between the orders on 15 or 16 of the 285 plates in every arm, and 35 to 46 % of the items move by more than 2 %. Per-plate calorie error on the 98 plates with a calorie truth: 37.2 % then 37.2 %, 43.2 % then 43.7 %, 18.0 % then 20.0 %, 23.3 % then 22.3 %. On the 21 development plates the paired changes of the median volume error are +0.7, +1.2, +0.8 and +1.1 points (all intervals contain 0); the only development interval that excluded 0, a rise of the signed error of the shipped pipeline (+4.5 [+0.5, +14.2]), was not reproduced on the sealed set (+0.8 [-0.2, +1.8]). Real scans, 4 items, report only: towel scan, kiwi 78.6 to 90.3 mL and sweet potato 224.3 to 249.2 mL; plate scan, 101.7 to 100.6 mL and 262.2 to 259.5 mL.

**Label.** First sealed set: exploratory (a pre-registered sensitivity row, run once after the primary, without a label). Older development plates: development. Real scans: report only.

**What it means and what limits it.** The document's own reading: in the simulator the masks-first order does not change the median volume error detectably (-0.0 to +0.8 points) and the verdict of the primary is unchanged. What it cannot show: which order is right; anything about real captures, because the 5 to 6 % rate of changed refinement decisions is a property of the simulator's pose error, which is about twice the real rotation error; and a deployable masks-first chain, because the masks handed over were produced under the poses of the automatic order, whereas a chain that refines after SAM 3 would link its masks on refined poses. The development statement that no decision changes on the low-ring capture (0 of 21 plates) does not hold on the sealed set (15 to 16 of 285). The sealed rows are the primary run's own rows copied; the automatic rows on development are a re-run of the family's own.

**Sources:** `docs/FAMILY_M.md` (commit 6c41579a), `results/famm/sealed/famm_dev.md` (commit 6c41579a), `results/famm/sealed/famm_dev.json` (commit 6c41579a), `results/confirm/main/summary.md` (commit 8e9187b6).

### 2.4 Multi-view consensus of masks: the heat-map studies

**Question.** The 24 frames of the SAM 3 name prompts can be fused into a heat map of name evidence over the 3D points. Can that map replace the instance masks as the way to give volume to a food (phase 1), name the instances (part A) or feed a learned volume correction (part B)? (Internal label: heatmap consensus; its part A configuration is called A1.)

**Design.** Development: 25 single-dump scenes (79 scored items, 67 units of a scene and a name); test: 29 scenes (101 items, 84 units), run once per frozen arm; later a simulated set of 550 scenes (train 298, validation 127, held-out 125) for parts A and B. The ground-truth inputs are the food names and the count per name. Declared beforehand: phase 1 (arms H1 to H3, CPU only) on 2026-12-02 before any heat-map number was scored; part A before any A-arm number and part B before any H6 number. Metrics: per-name volume error (median, scene-clustered bootstrap with 2000 draws) and name-to-instance accuracy.

**Result.** Phase 1, the heat map used to allocate volume, does not beat the baseline: per-name volume error on the development scenes 29.5 % (H2) and 24.1 % (H3) against 18.8 % for the geometric refinement with its own naming and 13.8 % for the baseline with oracle item identity; on the test scenes 41.1 % and 40.2 % against 19.9 % and 12.9 %. Part A, the heat-map evidence with a count-constrained assignment of the names to the SAM instances (A1, frozen on the development scenes), raises the name-to-instance accuracy from 63.3 [53.0, 73.5] % to 93.7 [86.1, 100.0] % on the development scenes and from 60.4 [51.5, 68.9] % to 89.1 [78.8, 97.2] % on the test scenes, and lowers the per-name volume error from 96.5 % to 14.5 % and from 88.9 % to 13.9 % (oracle identity: 13.8 % and 12.9 %); against the geometric renaming alone the test difference is -5.5 [-18.3, -1.0] points. Added priors (A2) did no better. On the later simulated set, never used for selection, A1 reaches an accuracy of 99.5 [98.3, 100] % on the validation scenes and 85.5 [80.4, 90.4] % on the held-out scenes, with per-name volume errors of 10.9 % and 21.4 % against 10.9 % and 20.2 % for oracle identity. Part B, a learned correction of the instance volumes compared with the bar of A1 plus the frozen volumes, was first run with 39 training scenes (neutral on the development scenes, +0.5 [-6.8, +5.8] per name; worse than the bar on its validation scenes, +2.8 [-0.1, +6.1]; better on the held-out scenes, -10.8 [-14.8, -6.8]) and then with the full training set of 298 scenes: the gradient-boosting instance correction (H6-I) changes the per-name error by -0.7 [-3.0, +2.2] on the validation scenes, -8.1 [-11.8, -5.3] on the held-out scenes and -0.5 [-4.2, +4.5] on the 29 test scenes (run once, frozen); the per-food estimator (H6-F) is worse than the bar (+8.4, +5.4 and +1.8 points), and the neural variants stay above it (on the test scenes +3.5 [-2.6, +12.6]). The rule declared for part B (upper interval end below 0) is met on the held-out scenes only, so no H6 arm is selected. The document recommends adopting A1 and not adopting A2, H2 or H3; A1 is the multi-view naming step of frozen configuration 1.

**Label.** The selection of the configuration on the 25 development scenes is development (the leave-one-scene-out accuracy of A1 is 91.1 [83.3, 98.6] %). Phase 1 and part A on the 29 test scenes are **sealed test** (held-out, first use, not hash-sealed): this study was the first to score these 29 scenes as a held-out set (phase 1 on 2026-12-02, part A after its own pre-declaration), each configuration frozen on the development scenes and run once, with the selection rule declared beforehand and the freeze written down, according to the document, before any test scene was touched. No seal record exists: the freeze file is on the cluster scratch and is not in the repository, and the sentence about it was committed together with the results. The scenes were not unseen: the descriptive baseline of the shipped pipeline on all 69 plated scenes (the end-to-end baseline of section 4.5, no split applied, nothing tuned) had scored them before. Part B on the 29 test scenes (the learned correction, run once, frozen) is development, because phase 1 and part A of the same study had scored those scenes first, and so is every later use of them by another study (the prompting study, the crop-naming study and the 3D-context naming study below). The later simulated set (550 scenes, recipes v1 and v2; 298 training, 127 validation and 125 held-out scenes) was not used for selection.

**What it means and what limits it.** The document's own reading: used to name instances, the heat map is worth a lot (accuracy 63 % to 94 % on the development scenes, 60 % to 89 % on the test scenes); used to replace the instances it hurt; the remaining calorie error is density, calories per gram and volume, not naming. Limits it states: simulated scenes only; the selection is in-sample on 67 units; the assignment needs the names and the counts (frozen configuration 1 gets them from its naming step); mask logits are not in the stored detections, so the evidence is mask membership times score; the errors that remain are swaps between lookalike foods (gyoza and chicken nugget), duplicates and bowls; the held-out gain of part B is read by the document as a bias repair that does not transfer to the validation or test scenes.

**Sources:** `docs/HEATMAP_CONSENSUS.md` (commit 9e32d07d), `results/heat/names/dev.md` (commit e17c2869), `results/heat/names/test.md` (commit e0e77f6f), `results/heat/names/ng_full.md` (commit 9e32d07d), `results/heat/h6/dev.md` (commit 8ce5dc52), `docs/KCAL_E2E_BASELINE.md` (commit 45c38e3a), `docs/VOLUME_ORACLE_LABELS.md` (commit 42046ca8), `docs/MODEL_ZOO.md` (commit 23b1a2c5).

### 2.5 Masks on the real scans

**Question.** Why is the automatic chain's volume 11 to 13 % lower on the real towel scan than the earlier check with stored masks? (Internal label: realmask.)

**Design.** A diagnosis on 4 item measurements: two real scans, a kiwi and a sweet potato each, with the truth taken from the weighed mass and a handbook density (90.5 and 252 mL; not a displacement volume). Stored masks against the live masks of the frozen run, crossed with the stored volume path and the live path (a 2 by 2), twenty mask variants and one pixel of erosion or dilation; the same path difference was then tested on the 21 older development plates with ground-truth masks. Nothing was tuned and frozen configuration 1 was not changed. One SAM 3 dump was made (307 s wall time, about 0.09 GPU-hours of the 2 allowed).

**Result.** The masks are not the cause: the stored masks are reproduced pixel for pixel by today's SAM 3 (290 of 292 and 206 of 207 frames identical, at most 2 pixels differing), and the live masks have a per-frame overlap of 0.997 to 0.999 with them. The cause is the order of the stages: the live path refines the poses before any mask exists, with a depth-only accept rule (held-out gain at least 0.30); on the towel scan the gain is 0.268 and the refinement is refused, which gives 78.6 and 224.3 mL, 10 to 13 % lower; with the masks given first the refinement is accepted (gain 0.271) and the volumes are 90.0 to 90.3 and 248.7 to 249.2 mL. Switching the masks changes the towel volumes by 0.0 to 0.3 %, switching the path by -13.0 and -10.0 %. In simulation, with ground-truth masks held fixed, the live path moves the median development item volume by -1.1 % (standard capture) and -1.6 % (low-ring capture) and changes the refinement decision on 2 of 21 plates with the standard capture.

**Label.** A diagnosis on 4 measurements (report only); the simulated comparison is development.

**What it means and what limits it.** The document's own reading: the gap comes from the volume path through the pose-refinement decision, not from a mask. It cannot say which treatment is right: against the handbook-density truth the refined cells are closer (absolute errors 9.2, 2.4, 0.5 and 1.3 % against 7.2, 8.5, 13.2 and 11.0 % unrefined), but that truth is a quotient and N is 4; nor how often the gain lies near 0.30 on real captures, nor anything about other foods, plates or phones. The masks-first sensitivity family above is the study that this diagnosis motivated.

**Sources:** `docs/REAL_MASKS.md` (commit 55d39dba), `results/realmask/factor_table_compact.md` (commit 55d39dba), `results/realmask/factor_table.md` (commit 55d39dba).

### 2.6 The model survey and the model zoo

**Question.** Which published models could replace or upgrade a stage of the pipeline (depth, surface reconstruction, 2D segmentation, 2D to 3D fusion, 3D scene understanding, naming, volume, density), and do any of them improve the volume on the simulated scenes?

**Design.** The survey: a literature and code review compiled on 2026-09-28 from four sweeps, each claim checked against a primary page on that date unless marked unverified; it ends with a test matrix and a priority order, and contains no measurement of the project. The zoo: a zero-shot screen on 25 development scenes (79 scored items; 12 sparse pilot scenes and 13 crowded scenes), nothing tuned, with the volume path unchanged and the paired difference to the unmodified scan as the headline. Two families were run: depth upgrade (raw LiDAR as the baseline; a guided filter, a 3 by 3 median, Prompt Depth Anything, MoGe-2, Depth Anything V2 metric in two sizes) and feed-forward multi-view geometry for pose refinement (VGGT-1B). The families for 3D completion and 3D instance segmentation were not run.

**Result.** The survey's candidates for 2D segmentation were SAM 3 (with its multiplex release), MM-Grounding-DINO with SAM 3 box prompts, YOLOE-v8-L, APE-D, FoodSAM and FoodMem, and Semantic-SAM; it records that no SAM 2 or SAM 3 fine-tuned on food existed and plans a SAM 3 fine-tune. For naming it compares general vision-language models (Gemini 3 Flash and Pro, GPT-5, Qwen3-VL-30B-A3B and 8B, InternVL3.5, Gemma 3, Claude Sonnet 4.5) and the food-specialised Food-R1 on the benchmark numbers of their sources, and picks Gemini 3 Flash (closed), Qwen3-VL-8B (open, fine-tunable) and Qwen3-VL-30B-A3B (open, inference). In the zoo the raw simulated LiDAR has a depth error of 2.53 mm [2.05, 3.27]; every model-based replacement has a larger depth error than the raw sensor (the best, Prompt Depth Anything with its invalid prompt pixels filled, 8.43 mm), the classical filters change nothing, and no arm improves the median per-item volume error (every paired interval contains 0 except those of the Prompt Depth Anything runs with zeros left in the prompt, which are worse). VGGT-1B gives a camera-centre error of 17.78 [15.30, 20.45] mm against 18.24 [15.26, 21.29] mm for the drifting input poses (paired -0.46 [-1.77, +0.82]) and a worse rotation error (+0.71 [+0.16, +1.28] degrees). Nothing was adopted.

**Label.** Survey: a literature review, no label (its numbers are those of its sources). Zoo: development (25 scenes, 79 items).

**What it means and what limits it.** The zoo's own reading: on this test bed the simulated LiDAR is already accurate, so a gain from replacing it is not visible, and a real iPhone LiDAR, which is noisier, could give another verdict; 79 items cannot show a gain of 3 points. Limits it states: the scenes are synthetic renders, so image-based models see render-domain colours; the learned correction was trained on other renders and makes the baseline worse on these scenes (18.0 against 15.0); two models could not be run; the survey's numbers move fast and some are marked unverified. The volume side of this screen is in `docs/writeup/RESULTS_VOLUME.md`.

**Sources:** `docs/model_survey.md` (commit aade0ff2), `docs/MODEL_ZOO.md` (commit 23b1a2c5).

## 3. Naming studies

Same shape as section 2. The headline tables of the second naming study are in section 1.2; section 3.4 gives its reading.

### 3.1 Crop naming

**Question.** The adopted namer (Qwen3-VL-8B, naming at the level of the whole scan from 2 frames) names 23.3 % of the items exactly right on 69 simulated plated scenes (223 true items), and the per-scan calorie error is 39.4 % with its names, 28.6 % with the true names as SAM 3 prompts and 13.9 % when the true names also land on the right instance. Does naming each 3D instance from its own crops, with closed candidate lists or a food-tuned model, fix it?

**Design.** Data: 40 development scenes (122 true items) for tuning and 29 test scenes (101 items), run once with the frozen arms. Arms: the adopted scan-level naming (N0); per-instance naming with Qwen3-VL-8B from 4 views, open (N1) or from a closed list of the 30 nearest table labels retrieved from the model's own open names (N2); a larger model (Qwen3-VL-32B) and a food-tuned model (Food-R1); a second pass over the whole plate for consistency (N4); an oracle that gives every instance its true name; and ceilings. Declared beforehand (2026-12-03): the pre-declaration, committed before any scoring, with dated amendments written on the development scenes before any test generation. Intervals: scene-clustered bootstrap, 2000 draws.

**Result.** On the test scenes, paired with N0 (exact name 10.9 [5.7, 16.8] %, same price 24.8 [17.6, 32.3] %): the closed list of 30 labels with the 8B model (N2) gives 35.6 [25.0, 46.7] % exact (+24.8 [+15.8, +34.3] points) and 47.5 [37.1, 58.7] % at the same-price level (+22.8 [+13.6, +33.0]); the open 8B arm 22.8 % exact and 46.5 % same price; the 32B model has the highest same-price accuracy (51.5 [40.4, 62.9] %) and a lower exact accuracy than the closed 8B arm. The plate pass (N4) is not supported, and Food-R1 did not help (it is tuned for ingredient lists and calories, not names). The calorie error per scan changes by -2 to -10 points, with no deployable arm having a paired interval that excludes 0 (N1 -9.0 [-21.3, +0.7], N2 -8.6 [-24.2, +4.0]); the per-item calorie error does not move. The true-name oracle gives 18.2 [12.5, 26.3] % per scan and the 32B model over the 52-name benchmark label space (a ceiling that cannot be deployed) 67.3 [58.7, 75.9] % exact. The configuration recommended by the study (4 sharp views, 896 px, open name, shortlist of 30, closed choice; N2) costs 23 model calls per scan, about 1.9 s of GPU time with Qwen3-VL-8B on one RTX PRO 6000 Blackwell (vLLM), against one call and 0.17 s for N0.

**Label.** Development. The tuning scenes selected among about 30 near-tied arms on 122 items. The 29 test scenes were run once with the frozen arms, but they had already been scored by the heat-map consensus study (phase 1 and part A, 2026-12-02) and by the dish fit; the later 3D-context naming study lists these earlier scorings. This is a later use of a held-out set, so the kit counts it as development evidence.

**What it means and what limits it.** The document's own reading: per-instance multi-view crop naming roughly doubles to triples the exact accuracy and doubles the lenient accuracy, and the calorie gain is small and not significant, so it is a naming improvement and not a demonstrated calorie improvement. Where N0 fails (all 69 scenes): 64.1 % of its items are not even price-equivalent to the truth (recognition failures such as muffin called cupcake, chicken nugget called fried tofu), and about 15 % of the non-exact items are vocabulary near-misses. Gyoza (24 items), falafel (21) and crab cake (10) are wrong in every arm, including the controls with true-mask crops. Limits it states: simulated renders only; the selection among about 30 arms on 122 items has a winner's curse and the split shifts (N0 has 10.9 % exact on the test scenes against 35.2 % on the development scenes), so the paired differences to N0 are the transferable quantity; the same-price level is a mechanical rule, so gyoza called dumpling counts as wrong; the instances are those of a stored run whose SAM 3 prompts came from N0's names.

**Sources:** `docs/CROP_NAMING.md` (commit 1bc3345f), `results/cropname/test_frozen.md` (commit 61b11c42), `results/cropname/dev_frozen.md` (commit 61b11c42), `results/cropname/shortlist_recall_test.json` (commit 61b11c42), `docs/HEATMAP_CONSENSUS.md` (commit 9e32d07d), `docs/NAME_3D.md` (commit d98c990e).

### 3.2 Naming from the 3D context

**Question.** The owner's question: can a model that is given the 3D scene name the foods better, as a scene-understanding model would? Five ways of using the reconstruction were tested against the frozen crop-naming configuration of section 3.1 (B0): several views chosen by 3D visibility, metric size and shape as text, 2D image embeddings pooled over the views of one 3D instance and matched to the food vocabulary, a pure 3D model (a point-cloud encoder aligned with CLIP, a point-cloud language model, a whole-scene prompt with numbered markers), and a ceiling with a confusion diagnosis. Model size was an axis of its own. (Internal label: name3d.)

**Design.** Development scenes (122 items) for a grid of about 380 configurations, a freeze, then the 29 test scenes (101 items) once, with the 4 real scan cells and a second set of simulated validation scenes as checks. Declared beforehand (2026-12-03, before any naming score of a new arm): arms, prompts, statistics, multiplicity, freeze rule and hypotheses; five dated amendments, the last (A5) after the development grid and flagged as extending the freeze rule. Intervals: scene-clustered; paired tests where stated.

**Result.** On the 8B model, nothing in the pre-declared arms beats B0 (price 56.6 %, exact 41.0 % on the development items with true masks). A model handed the point cloud does not name the foods: the point-cloud encoder has a top-1 price accuracy of 0.8 to 5.7 %, the point-cloud language model 16 % with 0 % exact, and 0 of 4 on the real scans; a vision-language model given the whole plate with numbered markers is worse than naming each item from its crops (-10.7 [-20.9, -1.6] points without sizes). The reconstruction helps indirectly: pooling image-text features over the views of one instance raises the recall of the true name in the shortlist from 56.6 % exact and 73.8 % price-equivalent at 30 names (the text-based shortlist) to 91.8 % and 94.3 % (SigLIP 2 So400m, 5 views); with that shortlist small models (1.3 to 4 billion parameters) beat the 8B B0 on the development items by +11 to +19 points of price accuracy. The frozen configuration (MiniCPM-V 4.6 with a SigLIP 2 top-10 shortlist over 5 views, no size text) on the test scenes: price accuracy 53.5 [44.7, 61.6] % against 31.7 % for MiniCPM-V alone (+21.8 [+13.9, +30.3]) and +5.0 [-1.0, +12.2] points over the 8B B0 (48.5 [38.4, 58.8] %; not significant), with the exact level 5 to 7 points below the 8B's, at 4 instead of 23 model calls per scan. The development gain over B0 of +13.1 [+3.3, +23.4] points shrank to +5.0 on the test scenes. This configuration is the naming step of frozen configuration 1.

**Label.** Development. The configuration was the best of about 380 on the development items, and the test scenes had already been scored by the crop-naming study, the heat-map study (the first, 2026-12-02), the dish fit, the correction refit and a Gemini naming arm; the document states that nothing there is a fresh scene set. The four real cells are an anecdote, not an estimate.

**What it means and what limits it.** The document's own answer: handing the 3D scene to a model does not name foods; the reconstruction helps by letting the system pool 2D image-text features over the views of an instance, which raises the shortlist's recall; extra views, per-view voting and size text give no resolvable gain on the 8B. Limits it states: the development differences rest on 122 items (about +-8 points); the best of about 380 configurations lost most of its margin on the test scenes (the winner's curse); the freeze rule was extended after the development grid; re-running B0 changes 4 of 129 names; one model collapses to a single label on renders and another could not be made to work; everything is synthetic except 4 real cells.

**Sources:** `docs/NAME_3D.md` (commit d98c990e), `results/name3d/test/score_test.md` (commit fb64295e), `results/name3d/test/score_test_summary.json` (commit fb64295e), `docs/HEATMAP_CONSENSUS.md` (commit 9e32d07d).

### 3.3 The name judge and its validation

**Question.** The registered naming metric has two levels, exact and same price, and counts "gyoza" called "potstickers" as wrong. Can a quick language model decide whether two names are the same food, and could the similarity of text embeddings decide it instead? (Internal label: namejudge.)

**Design.** 1911 pairs of a true name and a predicted name, taken from the rows of the arms of the first sealed test, the validation plates and the 21 older development plates, judged on a five-way rubric (same, narrower, broader, group, different) by two models of different price: gpt-6-luna (J1, the cheapest of three that pass the controls) and gpt-6.2-sol (J2). Two levels derive from the rubric: judge_same and judge_ok (same, narrower or broader). Validation as declared beforehand (2026-12-04, before any pair was judged): 42 control pairs with a pass rule, a repeat of J1 with another shuffle, a reversal check, agreement between J1 and J2, a sheet of 60 pairs for the owner's own verdicts and a blind sample of 300 pairs for a model of another family. Similarity of text embeddings was tested as a replacement with a declared rule.

**Result.** Controls: J1 and J2 both pass 42 of 42 pairs at the binary and the five-way level. J1 and J2 agree on 96.7 % of the pairs at the binary level (kappa 0.830 [0.787, 0.868]); J1 against its own repeat has a binary kappa of 0.844 [0.804, 0.880]; the reversal check shows 7 violations of the asymmetric rule in 22 pairs. J1 is the more lenient: it accepts 54 pairs that J2 rejects, and J2 accepts 10 that J1 rejects. The blind verdicts of a model of another family on 300 pairs agree with J2 more than with J1 (kappa five-way 0.871 [0.823, 0.913] against 0.728 [0.667, 0.783]). Of the owner's sheet of 60 pairs, 0 verdicts are filled in. On the first sealed set frozen configuration 1 is right on 28.5 % of the items at the exact level, 39.0 % at the same-price level, 31.8 % at judge_same and 53.2 % at judge_ok (both judges: 48.3 %); the shipped pipeline on 14.7, 18.0, 15.4 and 24.6 %. Frozen configuration 1 minus the shipped pipeline at judge_ok: +28.5 [+24.4, +32.6] points on the first sealed set and +14.7 [+8.9, +20.4] on the validation plates. Re-pricing the items that are accepted but priced wrong at the true name's calories per millilitre moves the median per-plate calorie error by -0.4 [-5.7, +2.4] points (first sealed set; validation -1.4 [-7.2, +0.8]); perfect names for every item bring it from 23.3 to 14.6 % (first sealed set) and from 26.3 to 7.5 % (validation plates). The shortlist of the naming step holds a judge_ok name for 66.4 % of the validation items and 92.4 % of the older development items, against 48.0 % and 81.8 % for the name chosen. Text similarity does not replace the judge: the area under the ROC curve for J1's judge_ok is 0.870 (OpenAI embedding) and 0.828 (local embedding), and kappa with J1 on the held half is 0.555 and 0.637 against 0.849 between J2 and J1; the cosine of gyoza and potsticker is 0.214 and 0.182.

**Label.** The numbers on the first sealed set with the new levels are exploratory, post hoc, not pre-registered; the registered levels stand. Validation and older development rows: development; nothing was tuned on them.

**What it means and what limits it.** The document's own reading: the step from the exact to the lenient level comes from broader and narrower names, synonyms are rare; the calorie error that names can remove sits in the wrong foods that the judge also rejects, not in recognised foods priced from another table row. Limits it states: the judge reads names, not pictures; judge_ok is an upper reading of "the system knew what it was", not a calorie-ready name (fritter for falafel is accepted and priced differently); J1 is cheap and lenient; reliability is that of one prompt at one effort setting; nothing is validated against a human beyond a sheet that was not filled in; the blind check is one model of another family; all arms are scored on simulated plates.

**Sources:** `docs/NAME_JUDGE.md` (commit 8ea28072), `results/namejudge/T1_levels.md` (commit 8ea28072), `results/namejudge/agreement_claude.md` (commit a867ea27), `results/namejudge/human_check.csv` (commit 8ea28072).

### 3.4 The second naming study: the current naming stays

**Question.** Which naming stage gives the lowest median per-plate calorie error when only the names change (section 1.2)? (Internal label: namer2.)

**Design.** As in section 1.2: 167 plates for the choice (validation 55, older development 21, first sealed set without the held-out families 91), 71 plates of the held-out families scored once afterwards; the shipped naming of frozen configuration 1 (N0) against seven arms and three oracles. The rule, written in section 0 of the document before any new arm produced a name: the arm must have a pooled interval of its difference to N0 whose upper end is below 0 (condition a) and must not be worse than N0 by more than 2.0 points on any one set (the guard, condition b); seven arms were compared without a correction for multiplicity.

**Result.** No arm meets both conditions, so N0 stays. The two arms that meet condition (a) fail the guard (b) on the older development plates: N1, the open chooser (Qwen3-VL-32B over the shortlist and "none of these"), pooled -7.6 [-13.7, -2.3] points, worst set +5.75 (validation -8.72, older development +5.75, sealed -12.22); N2, the paid chooser (gpt-6.1-terra over the same list), pooled -5.4 [-11.2, -0.7], worst set +15.10. The arms that meet the guard fail condition (a): N3 (paid free naming) -4.0 [-11.9, +3.7], worst +0.82; N4 (paid chooser over the shortlist and the paid free names) -0.5 [-9.0, +7.5], worst +1.50; N5 (open chooser over the shortlist and the open free names) -1.5 [-7.7, +4.8], worst +1.45. X1 (open chooser over a shortlist of 30) is -1.5 [-9.3, +3.6] with worst +8.95, and X2 (open free naming alone) is worse than N0, +9.0 [+0.6, +16.9], worst +17.01. The older development plates, 21 of the 167, decide: N0's median there is 21.8 [5.7, 31.5] % and its naming is already good (80.3 % judged right against 63.6 % for N1). On the held-out families only N0 and the oracles were scored: N0 33.6 [23.6, 43.3] % on 71 plates (514 items), and the oracle with every item under its true name 12.4 [4.2, 23.5] points lower. What a paid model adds over the best open arm: N2 minus N1 +2.2 [-2.2, +5.8] points pooled, so every interval contains 0. Cost: N2 0.00198 USD per instance (about 0.0088 USD per plate); the open arm N1 took about 0.45 s per instance on one GPU (about 2.0 s per plate); the ledger of the study totals 7.200013 USD of a 15 USD cap.

**Label.** Development (section 1.2); held-out families: scored once after the selection was committed, only for N0 and the oracles.

**What it means and what limits it.** The document's own reading (sections 2.1, 2.4 and 2.8): name accuracy does not follow the calorie error, since N1 has the lowest calorie error and a lower name accuracy than N0 at every level, so its gain is not a gain in right names by any name metric of the study; N0's signed median error is -11.9 [-19.2, -3.8] % on the choice plates and +0.1 [-10.4, +16.3] % on the held-out plates, so a shift of a systematic under-estimate cannot be excluded as the cause of N1's gain; the median and the mean error rank the arms differently. For the next sealed set the rule's choice is N0; the arms whose pooled interval lies below 0 are N1 (open, no API cost) and N2 (paid, better judged names), and both break the guard on the older development plates. Thin evidence: 21 plates in one set, no out-of-family result for any arm but N0, no correction for seven comparisons, the train development set not yet available, the judged level resting on two single-run judges.

**Sources:** `docs/NAMER2.md` (commit f138e84b), `results/namer2/selection.json` (commit 313540ec), `results/namer2/hold.csv` (commit 7242afc0), `results/namer2/pairs.json` (commit f138e84b), `docs/writeup/tables/name_cal.csv`, `docs/writeup/tables/name_levels.csv`, `docs/writeup/tables/name_hold.csv`.

## 4. Density and calories

Same shape as section 2. The calorie arms of the first sealed test are in section 1; the two density and calorie lines of the parallel session have their own slot at the end of this section.

### 4.1 The density table and its sources

**Question.** Which bulk density converts the envelope volume of a food item (the visible top surface closed to the container, voids included) into a mass?

**Design.** A table of 163 rows of foods and food kinds (the file bulk_density.csv, with its provenance in sources.md). About 110 foods were chosen from the Nutrition5k ingredient list, the synthetic category lists and general plated-meal coverage, and about 50 more were added to cover the synonyms. For each food a USDA FoodData Central SR Legacy household measure was picked (cooked rice "1 cup = 158 g", raw spinach "1 cup = 30 g") and the bulk density is the gram weight divided by the volume of the measure: 131 rows come this way. 32 rows have no volume measure (bakery, fries, bacon, sushi, composite dishes, whole muscle pieces) and are estimates by the author from food-engineering tables, flagged as estimates. Each row has a kind (pile, pieces, leaf, puree, liquid, solid); a material density, for the solid-volume route, is filled for 144 rows from published food-engineering formulas. Medians of the bulk density by kind: pile 0.61, pieces 0.63, puree 1.01, liquid 1.02, solid 1.05, leaf 0.20 g/mL.

**Result.** The document measures no accuracy of the table. It compares the table with the densities of the synthetic scenes (not ground truth): of 66 synthetic categories 12 differ by more than 30 %; against the pooled mass over the true envelope volume of 101 categories, 51 differ by more than 30 %, the largest differences being leaves and toppings, where a small mass in a large container has an envelope tens of times its solid volume. The studies that motivated the table say that with an oracle volume the per-kind density table is the dominant mass error (32 % per item, 20 % per dish).

**Label.** Not a scored study: a construction document with descriptive comparisons (exploratory).

**What it means and what limits it.** The document's own limits: USDA cup weights are measuring-cup packing, not plate packing, so expect about +-25 % for piles, +-40 % for leaves and +-20 % for pieces; the rows assume the food as served (cooked) although the name rarely says raw or cooked; 32 rows are estimates and no interval is propagated to the pipeline; no real-meal check has been made, everything comes from reference tables. A recalibration with weighed real meals is described and was not done.

**Sources:** `docs/density.md` (commit bfa34c90), `data/density/bulk_density.csv` (commit f6e0bcf5), `pipeline/foodscan/density_table.py` (commit c004ad1c).

### 4.2 The density agent (a pre-registration; not run)

**Question.** The owner's thesis claim: an LLM agent armed with reference tables estimates a food item's bulk density and its nutrition per 100 g better than the standard path, in which a vision-language model names the food and a table lookup supplies the numbers.

**Design.** Pre-registered before any agent run. Four arms: the standard path computed offline (A0), the agent with tools, 5 crops and the geometry (A1), the agent told the name of a small vision model and given no images (A2), the agent with images and no tools (A3); every agent arm in two volume conditions, the pipeline's volume and the true volume (the primary one, which isolates the density and nutrition decision). Primary metric: median calorie error at true volume, A1 minus A0, paired on the same test items, category-clustered bootstrap with 2000 resamples, success if the upper bound is below 0. Four hypotheses (H1 to H4: calories, density, tools against vision, and H4, that the 80 % range is calibrated with coverage of the true density between 70 and 90 %). The prompt would be developed on a tuning split only, then the test split run once per arm. The document states the null expectation: the spread of density within a category alone puts a floor of about 10 % on the density error even with a perfect name, so H1 and H2 are expected to be small or null, and the experiment was built to detect a gain of roughly 5 points or more.

**Result.** None. The registered experiment with an agent was never run: `docs/AGENT_SYSTEM_DESIGN.md` records "packets only". The harness reproduces 10 of the 11 comparator quantities published earlier; the density-floor quantity does not (10.0 median and 24.0 mean here against 9.8 and 27.3 before, cause not identified). At registration the frames had not been fetched, so only the arm without images could have run.

**Label.** Pre-registration only; no result of any label.

**What it means and what limits it.** Nothing about the agent follows from this document. The path that was measured instead is the table-based chain of section 4.4; the same section reports that an LLM composite for names without a strict table row gave no gain by the registered rule.

**Sources:** `docs/DENSITY_AGENT.md` (commit 3b52bb8d), `docs/AGENT_SYSTEM_DESIGN.md` (commit b6f44ac6), `docs/KCAL_PATHS.md` (commit 86482920).

### 4.3 The fallback pricing through ingredients

**Question.** When the nutrition table cannot price a food name (orzo, farro, tzatziki), can an LLM's breakdown of the food into ingredients give a usable calorie density?

**Design.** For an item that has a mass but whose name matches no row (the local table, then FNDDS), the LLM lists the ingredients of the food as served with mass fractions; each ingredient is matched with the same table matcher (a head-noun check and one repair round) and kilocalories per 100 g is the mass-weighted mean; if that fails, a flagged generic median of about 143 kcal per 100 g is used. Only the name text is sent. Coverage was counted on name sets; accuracy was measured with a proxy: for 300 names that the table does price, the whole-name row is hidden, the chain is run and its value is compared with the hidden row (the reference is the table row, not truth), with name-level bootstrap intervals (2000 resamples). The second prompt version was written after the first sample was seen, so the sample of names disjoint from it is the clean one; two model sizes (8B and 32B).

**Result.** Names without a table match: 7 of 32 names (74 of 356 items, 20.8 %) for the held-out synthetic scenes, 3 of 87 names (11 of 556 items, 2.0 %) for the development scenes, 13 of 250 used names (1242 of 28455 items, 4.4 %) for the Nutrition5k vocabulary. On the clean sample the median error of kilocalories per 100 g is 0.302 [0.235, 0.340] for the accepted breakdowns of the 8B model (218 of 300 names, 39 % within 20 %), and 0.374 [0.327, 0.453] for the whole chain with rejected breakdowns replaced by the generic median, against 0.553 [0.521, 0.609] for the generic median alone; the 32B model gives 0.272 [0.215, 0.339] and 0.397 [0.318, 0.460], not distinguishable from the 8B. The second prompt raises the acceptance from 44 % to 68 to 73 %. For scale, a direct table match against the Nutrition5k values has a median error of 0.104 [0.071, 0.135] (256 names). In an offline end-to-end check on one stored plated result, renaming an item to orzo gives 335 kcal (212 g at 158 kcal per 100 g), to farro 260 kcal and to thyme 116 kcal (generic, flagged), against no value and a failed run with the fallback switched off; a full scan was not run again.

**Label.** Development: a proxy on names, not on scans.

**What it means and what limits it.** The document's reading: where the breakdown is accepted it halves the error of the generic median; the 8B and 32B models cannot be told apart. Limits it states: ingredient matching can land on a wrong row that shares only the head word (cooked cactus pad matched to Pad Thai); dry against cooked values were not audited row by row; about 25 % of the rejections in the second-prompt runs are artefacts of the test (an ingredient matches the hidden row itself); the proxy does not measure real unknown foods, for which no ground truth exists; no end-to-end calorie error on scans was measured; the answers behind the numbers are on the cluster scratch and not in the repository.

**Sources:** `docs/KCAL_FALLBACK.md` (commit f6cefe28).

### 4.4 The calorie paths compared

**Question.** Which route from a scan volume and a food identity to kilocalories is best, and does the answer change for a discrete item, a pile, a mixed dish or a plated scan?

**Design.** Pre-registered on 2026-12-02 before any test score of a new path. Paths: the adopted chain (mass = volume times bulk density, calories = mass times kilocalories per 100 g, P1); direct energy density in kilocalories per millilitre (P2); per-name aggregation (P3); top-down mixture energy density (P4); unit and count portions (P5); an LLM composite construction when there is no strict table match (P6); a portion-prior fusion (P7); a learned direct mass (P8, described and not built). Three test beds: scanned single items (a tuning split of 139 objects and a reused held-out split of 151, scored once), plated scenes (an offline re-pricing of the end-to-end run, 35 of its 69 scenes) and Nutrition5k text (dish kilocalories per gram, 400 dishes). The median calorie error with paired differences to P1.

**Result.** The document's answer in six lines. No alternative beats P1 on single items: test P1 27.1 [19.7, 34.5] %, P2 27.5 (+0.4 [-5.6, +6.8]), P5 29.3 (+2.1 [-1.9, +7.8]), P1 with P7 28.0 (+0.8 [-4.2, +6.5]). The only hint is the median of P1 and P2: 25.6 (-1.6 [-5.3, +2.7]), mass error 17.3 against 19.6, interval includes 0. P6 does not help where the registered rule applies it (names without a strict match only: +4.1 [-2.2, +14.0]); it helps where the name is right and the volume true (plated scenes, true volumes, oracle names: -4.7 [-7.8, -0.2], 35 scenes) and on text-only Nutrition5k dishes (15.5 against 18.4 %, -2.9 [-5.9, +0.7]). On plated scans the per-scan total error is 41.4 % with the vision model's names, 26.0 % with oracle names and 11.3 % with oracle names and true masks; with oracle names and the true volume shares of the foods it falls from 26.0 to 9.4 % (-16.6 [-24.1, +1.2]), so most of the scene error is the allocation of volume between foods. Disagreement between paths does not flag errors; a conformal 80 % range calibrated on the tuning split covers 80.1 % on the test split, with a half-width of about a factor of 2. A strict table match exists for 54 % of the test items with the vision model's names (82 of 151). By stratum: discrete items P1 22.1 %; piles P2 20.2 against P1 25.6 (39 objects; the tuning split did not show it); mixed dishes and purees no consistent winner.

**Label.** Development. The held-out split of 151 objects is a reused set: it is the held-out category half of the user-hint study (E1), whose key list was committed before any arm of that study was scored, and the document lists its later scorings (E1b, naming, matching, semantic, agentic-food, hybrid and the density agent; the food-matching study of 2026-11-30 states the same). The calorie-path rule was frozen and committed before the split was scored once (a lock file refuses a second run), so the protocol is that of a sealed test, but the objects were no longer unseen; the document says that a positive path would need a fresh split, and no path was positive.

**What it means and what limits it.** The document's reading: on plated scans the conversion changes are small next to the name and allocation errors. Limits it states: the calorie truth is the food-composition row of the true code, so the paths built from the same code are favoured for oracle names (and still did not win); the plated bed is a partial run; the single answer per name of the LLM composite at one effort setting has no repeats; the Qwen3-VL arm and the Claude-agent arm were not measured; P8 was not built; end-to-end on real scans is untested.

**Sources:** `docs/KCAL_PATHS.md` (commit 86482920), `results/kcalpath/TEST.md` (commit 4313b77a), `results/kcalpath/PLATED.md` (commit affc254e), `results/kcalpath/N5K_TEST.md` (commit 4313b77a), `results/food_matching/PREREG.md` (commit d7d85f0e), `results/user_hints/e1_heldout_keys.txt` (commit 946b8eb3).

### 4.5 The end-to-end baseline

**Question.** How large is the calorie error of the shipped pipeline end to end on plated scans, and which stage causes it?

**Design.** 69 simulated plated scenes built only from scanned food meshes (12 sparse pilot scenes and 57 crowded scenes; 223 true items): the shipped main path with the plated stack forced on, three arms (the vision model's names with a live SAM 3, the true names, the true masks and names) and offline swaps of the volume, the density and the kilocalories per gram for their true values. Nothing was tuned.

**Result.** Per-scan total calorie error 39.4 [31.6, 47.8] %, per item 48.3 [41.3, 55.0] %, signed median -30 % per scan (an under-estimate); 14.5 % of the scans and 11.2 % of the items are under 10 %. The volume error is 11.6 [9.2, 14.3] % per scan and 13.8 [11.0, 17.4] % per item. The names are exactly right for 23.3 % of the items (52 of 223); even with the true names SAM 3 with prompting gives the right name to the right instance for 64.4 % (143 of 222). The cumulative ladder of the per-scan error: 39.4 %, then 28.6 % with the true names, 13.9 % with true masks, 10.7 % with the true volume, 4.1 % with the true density, 0.0 % with the true kilocalories per gram; single swaps from the baseline: kilocalories per gram -14.6 points, true names -10.8, density -10.8, volume -6.0.

**Label.** Development: a baseline measurement on simulated scenes.

**What it means and what limits it.** The document's reading: to get under 10 % the assignment of names to instances must improve first, then density and volume; the table value of kilocalories per gram is already near-oracle for a correct name. Limits it states: the true kilocalories per 100 g equal the food-composition row of the sheet's own food code, which the pipeline's table is made from (circular, optimistic); with a perfect name the table lookup is a median 5.1 % from the sheet and 29 of the 223 true names find no table row; simulated scenes of one set of meshes only; the forced stack against the automatic gate was not compared; the run files are on the cluster scratch.

**Sources:** `docs/KCAL_E2E_BASELINE.md` (commit 45c38e3a).

### 4.6 The validation table

**Question.** What do the arms of frozen configuration 1 give on a development set larger than the 21 older scenes?

**Design.** 95 plate scenes that pass every gate in both captures (381 scored items; the standard capture of 24 frames and the low-ring capture of 32 frames; the iPhone LiDAR model only), the five automatic arms and the diagnostic arms, the frozen runner and scorer unchanged (the hashes of 810 files of the sealed deployment verified), scored in development mode. Intervals scene-clustered, 10 000 draws.

**Result.** Median per-item volume error: shipped pipeline 10.9 [9.9, 12.8] %, capture alone 10.2 [9.2, 11.5], new segmentation and naming 10.2 [8.9, 11.8], frozen configuration 1 9.6 [8.3, 10.5], the shipped 8B namer arm 9.6 [8.2, 10.5]. Right name on the right item at the same-price level: 33.3, 34.4, 40.9, 42.0 and 40.9 %. Per-plate calorie error (55 plates with a complete calorie truth): 53.0 [44.0, 56.2], 52.5 [47.7, 63.3], 27.4 [20.2, 34.8], 26.3 [22.7, 32.4] and 47.7 [31.0, 51.2] %. The document adds that falafel and crab cake make up 70 % of the true calories of that population, which holds five food families only.

**Label.** Development: "Nothing in this document is a test result"; the sealed test is a separate run that was not touched here.

**What it means and what limits it.** The document's reading: the set adds 4.5 times the scenes and 5.8 times the scored items of the older set, hence narrower intervals, recipe v2 scenes and the duplicate and look-alike strata; it adds no fresh food family, no food variety, no real scan and no other sensor. Limits it states: simulated scans only; the calorie truth is circular with the pipeline's table, so the calorie errors are lower bounds for real food; 46 items in 40 scenes carry a mass-suspect flag and are outside the calorie population; 95 plates are below the registered minimum of 100; anything tuned on these scenes is no longer independent of them.

**Sources:** `docs/VAL_DEV_TABLE.md` (commit 5e4fbb37), `results/frozen/val/summary.md` (commit a8683386), `results/frozen/val/kcal_by_family.md` (commit a8683386).

### 4.7 PENDING: provided by the parallel session

PENDING: provided by the parallel session. Two descriptive density and calorie lines of the parallel session are to be scored on the second sealed set; their results are not part of this file and nothing about them is summarised here. The interface as recorded in the coordination log of the two sessions (the entry that freezes the commit): the frozen commit is f005ee1e83021d3da461ba381d86057d3d578a92 on the parallel branch; the command is `pipeline/eval/par_kcal_lines.py price --line v2 --in items.csv --out priced.csv` (also `--line v1`), and `pipeline/eval/par_kcal_lines.py price --line loo --pack results/par_kcal/lines/pack_345.json --in items.csv --out priced.csv` for the leave-one-object-out table of the item's own object; the input columns are row_id, name, volume_ml and object_id (every sealed item needs its object id); the output columns are row_id, mass_g, kcal, kcal_lo, kcal_hi and rule. In the labels of this project, v2 equals the shipped rule for items whose category has no version-2 row, and loo is a measured category density, leave-one-object-out: a new object of a known category, not a new family, and not a frozen version.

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
