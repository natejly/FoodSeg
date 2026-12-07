# Results: volume and reconstruction

Part of the writeup kit (`docs/writeup/README.md`). Written for a reader who has not followed the project: every benchmark and result of the project about the volume of food items and the reconstruction of a plated meal, with its tables, its label and its limits. Segmentation, naming and calorie results are in `docs/writeup/RESULTS_SEG_NAME_KCAL.md`. The headline tables of section 1 are written by `pipeline/tools/writeup_results_volume.py` into marked blocks (a test compares them with the committed result files); their CSV and booktabs files are in `docs/writeup/tables/` (`volume_*.csv`, `volume_*.tex`, source commits in `volume_sources.csv`). To reproduce, run from the repository root with `PYTHONPATH=pipeline:.`: `python3 pipeline/tools/writeup_results_volume.py write` rewrites the tables and the generated blocks from the committed result files, `python3 pipeline/tools/writeup_results_volume.py check` compares them with the files on disk (exit code 1 on a difference) and `python3 pipeline/tools/writeup_numcheck.py --doc docs/writeup/RESULTS_VOLUME.md` finds every number of the prose in a file named in a Sources line.

**Status: complete in this version.** Sections 1 to 8 are written. Section 7 holds the slots that wait for results (the results sections and the held-out step of the thin-sheet prior, the fitted single-image 3D candidates, the second sealed test) and two results that now exist; section 6 is the table of negative and null results.

**What the evidence is.** Every number below comes from simulated scenes: renders of scanned food meshes on a plate, a simulated LiDAR depth channel and simulated camera pose drift. Exactly two weighed real scans of two foods exist (section 5); they are the only real data of the project and no result of sections 1 to 4 says anything about real meals.

## Contents

1. Headline tables and the studies behind them
   1. T-V1: the four estimators on plates with the true masks
   2. T-V2: the same with the chain's own masks
   3. T-V3: by true-volume band and by food family
   4. T-V4: the first sealed test
   5. T-V5: the pose ladder and the error budget
   6. T-V6: the single-food benchmark
2. Estimator studies
   1. The volume dial and the blend's weights
   2. The size policy
   3. Full plates, stage 1: read-outs without a decision
   4. Full plates, stage 3: the layer correction (no arm)
   5. The noise read-out
   6. The volume model, its fitted corrections and why they did not transfer
   7. Bayesian fusion
   8. The dish surface
3. Capture and sensing studies
   1. The low-ring capture
   2. Repeat captures and the three-capture consensus
   3. The coverage gap and the support surface
   4. The simulated front depth sensor
   5. Pose and depth refinement arms
   6. Gaussian-splat reconstruction and splat fusion
   7. Multi-view stereo geometry
4. Shape priors from a single-image 3D model
   1. The earlier SAM 3D methods on single foods
   2. The fit: ceilings with the true shape and with SAM 3D's shape, and the environment gate
   3. The synthetic validation of the fit and the freeze
   4. The two fit runs on the development items and the double wall
5. Real scans
   1. The two weighed real scans
   2. The weighed session that was designed and not held
6. Negative and null results
7. Pending results
   1. The thin-sheet prior (stage 4 of the full plates)
   2. The independent check of stage 2 (written as a result)
   3. The fitted single-image 3D candidates
   4. The second sealed test
8. Open questions and what is not recorded

## Conventions

Sources: `docs/FULL_PLATES.md` (`e6ea0968`) section 0.4; `docs/CONFIRM_PREREG.md` (`c84cc05f`) sections 3 and 3.5.

**Labels.** Each result carries the label its own document gives. **Sealed test**: pre-registered, scored once. **Development**: the plates were looked at before, selection may have used them. **Exploratory**: post hoc, no rule declared beforehand. Intervals are always named with their kind: "scene-clustered" = 95 % percentile bootstrap that resamples plates (scenes), "family-clustered" = the same with food-family units as clusters, B = 10 000 draws unless stated.

**Errors.** Per item, error = 100 |V / V_true - 1| in percent ("median error" is the median over items); signed error = 100 (V / V_true - 1), positive = over-estimate. Per plate, total error = 100 |sum V / sum V_true - 1| over the items of the plate. "Strict" error counts a missed item as 100 %.

## Names used in this file

Sources: `docs/FULL_PLATES.md` (`e6ea0968`) section 0.3; `docs/FULL_PLATES_CHAIN.md` (`42f7682d`) section 0.4; `docs/CONFIRM_PREREG.md` (`c84cc05f`) section 2.1; `docs/SIZE_POLICY.md` (`a1b748fc`) section 0.1; `docs/MADIMA23.md` (`e23e8916`).

| reader's name | internal label | meaning |
|---|---|---|
| shipped gate | R0 | one choice per scan: space carving when the scan has at least 8 views, an azimuth gap of at most 210 degrees between cameras and a noise estimate of at most 12 mm, plane closing otherwise |
| space carving | CV | the forced carve: the volume left after carving away what the depth views saw as empty |
| plane closing | C2 | the item's visible surface closed by the support plane, with a correction for the underside |
| the blend | C1 | 0.75 plane closing and 0.25 space carving, in log volume (each floored at 1 mL) |
| standard capture / low-ring capture | T0 / T2 | the 24 stock frames; the stock frames plus 8 frames at 20 degrees elevation |
| iPhone LiDAR model / second sensor model | `iphone_v2` / `lidar_v3b` | the two simulated depth sensors (the second one nominal or with a persistent bias) |
| first sealed set | A, CONFIRM-1 | 285 plates, scored once by the sealed test; development evidence since then |
| train development plates / validation plates / older development plates | B / C / D | the three other plate sets |
| held-out families | HOLD | 11 food families of the first sealed set that were never used to fit or select |
| decision cells | FIT | the first sealed set outside the held-out families and the train development plates |
| frozen configuration 1 | FROZEN-1 | the configuration scored on the first sealed set |

## 1. Headline tables and the studies behind them

Each subsection holds one table family in the shape Question, Design, Result, Label, What it means and what limits it, Sources. The tables are generated; the prose around them quotes the study's own documents.

### 1.1 T-V1: the four estimators on plates with the true masks

**Question.** When the masks are the true ones, so that only the volume estimator is tested, does the blend of plane closing and space carving, chosen on single foods, also beat the shipped gate on full plates?

**Design.** The rows are per-item volumes of the estimators computed by an earlier study on simulated plates (true masks, shipped camera poses with the shipped in-run refinement, learned correction off); nothing was re-run and nothing was fitted on plates. Sets: the first sealed set outside its 11 held-out families, the train development plates, the validation plates (95 plates) and the older development plates (21 plates), under two sensor models. The low-ring capture is the capture of the frozen configuration; the standard capture is a read-out. Before any blend volume of a plate item was computed, a rule of four conditions and six expectations were written down (declaration of 2026-12-06); the held-out families were scored once, after the decision was recorded.

**Result.** The rule applied mechanically returns "C1 carries over to plates": all four conditions pass (table T-V1c). The score (the larger of the two median errors on the decision cells) is 14.10 for the blend against 16.90 for the shipped gate; the difference is -2.80 [-4.10, -1.31] points with a family-clustered interval, and its upper end is below 0 at 100 of 100 other seeds. Plane closing alone has the lowest score, 12.70. On the validation plates the blend's median error is 7.55 % against 9.19 % for the gate. Of the six expectations four held, one (the reading of the layer) was mixed and one failed: expectation (d), "within 1 point of the gate at 80 mL and above", failed because the blend is better, by 1.99 points (iPhone model) and 2.10 points (second sensor model). Below 10 mL no estimator works: the gate's median error is 140.8 % and the blend's 157.0 % (iPhone model; 101.7 % and 134.2 % under the second sensor model). Every estimator over-estimates on the decision cells; the signed median of the blend is +7.54 % against +12.95 % for the gate (iPhone model). With the standard capture instead of the low-ring capture the gate's median error on the first sealed set outside the held-out families (iPhone model) is 28.6 % on 695 items. With the low-ring capture it is 20.9 % on the same 695 items (intervals in tables T-V1a and T-V1b). The 11 held-out families, scored once afterwards, give scores of 18.85 [12.74, 32.03] (gate), 13.69 [8.38, 26.48] (plane closing) and 13.86 [8.02, 27.01] (blend), family-clustered intervals; blend minus gate is -4.99 [-7.01, -1.87] points (family-clustered).

<!-- block: volume_t1 -->
**T-V1a. Volume error of the four estimators on plates with the true masks, low-ring capture [T2] (development rows)**

| set | sensor model | plates | items | estimator | median error, % [95 % interval] | signed median, % | per-plate total error, % [95 % interval] | per-plate total, signed median, % |
|---|---|---|---:|---|---:|---:|---:|---:|
| first sealed set, items outside the 11 held-out families [A] | iPhone LiDAR model | 270 | 695 | shipped gate | 20.9 [18.0, 23.3] | +19.1 | 17.1 [14.7, 19.5] | +16.8 |
|  |  |  |  | space carving | 27.1 | +26.8 | 21.5 [19.6, 24.5] | +21.4 |
|  |  |  |  | plane closing | 15.1 [13.9, 16.1] | +11.0 | 12.0 [10.2, 13.1] | +7.5 |
|  |  |  |  | the blend | 16.9 [14.3, 18.5] | +14.6 | 12.5 [11.3, 14.2] | +11.9 |
| first sealed set, items outside the 11 held-out families [A] | second sensor model, nominal | 270 | 695 | shipped gate | 20.6 [17.8, 22.9] | +15.1 | 15.5 [12.3, 17.5] | +12.3 |
|  |  |  |  | space carving | 26.5 | +22.5 | 20.8 [17.4, 25.3] | +19.7 |
|  |  |  |  | plane closing | 16.0 [14.7, 18.0] | +13.7 | 13.1 [11.3, 15.5] | +11.8 |
|  |  |  |  | the blend | 18.9 [16.8, 20.8] | +15.7 | 15.1 [12.7, 16.9] | +14.0 |
| train development plates [B] | iPhone LiDAR model | 118 | 397 | shipped gate | 10.7 [9.1, 12.2] | +5.0 | 7.7 [6.2, 9.4] | +4.0 |
|  |  |  |  | space carving | 13.2 | +12.6 | 11.3 [9.2, 13.8] | +10.7 |
|  |  |  |  | plane closing | 9.3 [8.6, 10.4] | -4.6 | 6.5 [5.4, 7.9] | -4.8 |
|  |  |  |  | the blend | 8.4 [7.1, 9.3] | -0.7 | 4.7 [3.6, 6.0] | -0.8 |
| train development plates [B] | second sensor model, nominal | 118 | 397 | shipped gate | 13.1 [11.3, 14.6] | +1.6 | 8.9 [7.5, 10.3] | +1.6 |
|  |  |  |  | space carving | 17.0 | +8.4 | 12.7 [10.3, 16.8] | +9.1 |
|  |  |  |  | plane closing | 8.9 [7.2, 9.4] | -1.4 | 5.0 [4.1, 6.6] | -1.5 |
|  |  |  |  | the blend | 9.0 [7.5, 10.7] | +0.8 | 5.4 [4.3, 6.4] | +1.6 |
| A and B pooled, the cells of the decision [FIT] | iPhone LiDAR model | 388 | 1092 | shipped gate | 15.1 [13.8, 16.7] | +12.9 | 13.1 [10.7, 14.9] | +10.6 |
|  |  |  |  | space carving | 20.7 | +19.8 | 18.0 [16.1, 20.5] | +17.7 |
|  |  |  |  | plane closing | 12.5 [11.3, 13.6] | +4.1 | 9.7 [8.6, 11.0] | +1.8 |
|  |  |  |  | the blend | 12.2 [10.9, 13.6] | +7.5 | 9.4 [7.9, 11.2] | +5.1 |
| A and B pooled, the cells of the decision [FIT] | second sensor model, nominal | 388 | 1092 | shipped gate | 16.9 [15.6, 18.7] | +9.5 | 12.0 [10.9, 14.1] | +9.3 |
|  |  |  |  | space carving | 22.0 | +17.2 | 17.6 [15.9, 20.3] | +16.1 |
|  |  |  |  | plane closing | 12.7 [11.6, 14.1] | +6.9 | 9.2 [7.8, 11.3] | +4.7 |
|  |  |  |  | the blend | 14.1 [12.9, 15.7] | +8.9 | 10.4 [8.6, 12.6] | +7.3 |
| validation plates [C] | iPhone LiDAR model | 95 | 381 | shipped gate | 9.2 [7.7, 10.5] | +2.4 | 6.5 [5.0, 7.9] | +2.5 |
|  |  |  |  | space carving | 10.5 | +7.8 | 7.1 [5.5, 11.1] | +7.0 |
|  |  |  |  | plane closing | 9.4 [8.2, 10.6] | -6.7 | 6.9 [5.9, 8.5] | -6.5 |
|  |  |  |  | the blend | 7.5 [6.4, 8.2] | -2.8 | 4.7 [3.9, 5.7] | -3.6 |
| older development plates [D] | iPhone LiDAR model | 21 | 65 | shipped gate | 11.3 [6.9, 18.0] | +2.1 | 5.8 [1.6, 11.7] | +0.2 |
|  |  |  |  | space carving | 19.4 | +19.4 | 20.6 [5.9, 24.6] | +20.6 |
|  |  |  |  | plane closing | 11.0 [8.1, 14.2] | -8.1 | 7.3 [5.8, 11.7] | -7.3 |
|  |  |  |  | the blend | 8.9 [7.4, 11.9] | -2.0 | 6.7 [5.0, 9.0] | -2.1 |

Median error = median over items of 100 |V / V_true - 1|, in percent; signed median = median of 100 (V / V_true - 1) (positive = over-estimate). Interval = 95 % percentile bootstrap with plates (scenes) as clusters, B = 10 000 (a study of the same arm set published no interval for space carving: n/a). Per-plate total error = 100 |sum V / sum V_true - 1| over the scored items of a plate, median over plates. Masks are the true ones, shipped poses and shipped in-run refinement, no learned correction. The older development plates hold 66 collected items; 1 of them is in a held-out family and is counted, not scored, so 65 items are scored (`results/fullplates/stage1/TABLES.md`, block rows). Arms: shipped gate [R0] (space carving or plane closing, chosen once per scan by the conditions given in the table of names of this file), space carving [CV], plane closing [C2], the blend [C1] (0.75 plane closing and 0.25 carving, in log volume).

Source files: `results/fullplates/stage1/cells.csv` (commit `5203abe6`), `results/fullplates/stage1/plates.csv` (commit `5203abe6`), `results/fullplates/stage1/TABLES.md` (commit `fa924a3f`).

**T-V1b. The same with the standard capture [T0] (read-out)**

| set | sensor model | plates | items | estimator | median error, % [95 % interval] | signed median, % | per-plate total error, % [95 % interval] | per-plate total, signed median, % |
|---|---|---|---:|---|---:|---:|---:|---:|
| first sealed set, items outside the 11 held-out families [A] | iPhone LiDAR model | 270 | 695 | shipped gate | 28.6 [25.7, 32.5] | +28.2 | 24.2 [20.7, 28.6] | +23.6 |
|  |  |  |  | space carving | 33.0 | +32.9 | 28.6 [26.1, 32.3] | +28.6 |
|  |  |  |  | plane closing | 16.9 [14.9, 18.6] | +14.8 | 13.7 [11.2, 15.2] | +12.3 |
|  |  |  |  | the blend | 19.8 [17.9, 21.7] | +19.0 | 16.3 [13.8, 19.1] | +15.7 |
| train development plates [B] | iPhone LiDAR model | 118 | 397 | shipped gate | 13.4 [12.4, 15.2] | +12.7 | 12.1 [10.1, 14.0] | +11.8 |
|  |  |  |  | space carving | 16.1 | +15.3 | 14.2 [12.9, 17.0] | +14.2 |
|  |  |  |  | plane closing | 8.5 [7.8, 9.3] | -2.2 | 6.0 [4.7, 7.3] | -3.2 |
|  |  |  |  | the blend | 6.9 [6.1, 8.1] | +1.7 | 4.0 [3.1, 4.9] | +0.5 |
| train development plates [B] | second sensor model, nominal | 118 | 397 | shipped gate | 13.7 [11.9, 15.2] | +9.6 | 10.9 [8.6, 12.7] | +8.9 |
|  |  |  |  | space carving | 16.3 | +12.9 | 13.9 [11.4, 15.5] | +13.5 |
|  |  |  |  | plane closing | 7.8 [6.7, 8.5] | +0.4 | 4.8 [3.6, 6.1] | +1.0 |
|  |  |  |  | the blend | 8.2 [7.3, 9.2] | +3.3 | 6.0 [4.6, 7.0] | +3.4 |
| A and B pooled, the cells of the decision [FIT] | iPhone LiDAR model | 388 | 1092 | shipped gate | 21.1 [19.3, 23.0] | +20.2 | 18.8 [16.9, 20.7] | +18.7 |
|  |  |  |  | space carving | 24.8 | +24.4 | 22.7 [19.7, 25.7] | +22.7 |
|  |  |  |  | plane closing | 11.9 [10.9, 13.1] | +7.9 | 9.3 [8.3, 10.7] | +5.3 |
|  |  |  |  | the blend | 13.3 [12.3, 15.1] | +11.6 | 11.3 [8.7, 13.3] | +9.2 |
| older development plates [D] | iPhone LiDAR model | 21 | 65 | shipped gate | 13.6 [9.6, 19.6] | +11.1 | 11.2 [7.1, 18.8] | +7.6 |
|  |  |  |  | space carving | 18.8 | +18.8 | 18.8 [11.0, 27.9] | +18.8 |
|  |  |  |  | plane closing | 9.3 [7.0, 14.0] | -4.5 | 7.3 [5.0, 10.4] | -5.0 |
|  |  |  |  | the blend | 9.1 [5.4, 11.7] | +0.8 | 4.8 [3.3, 8.6] | -1.9 |

Same columns and conventions as T-V1a; the first sealed set has no standard-capture cell under the second sensor model, so the decision cells have no pooled row there: the train development plates are the only cell of that sensor model at the standard capture and are shown once. The older development plates hold 66 collected items; 1 of them is in a held-out family and is counted, not scored, so 65 items are scored (`results/fullplates/stage1/TABLES.md`, block rows).

Source files: `results/fullplates/stage1/cells.csv` (commit `5203abe6`), `results/fullplates/stage1/plates.csv` (commit `5203abe6`), `results/fullplates/stage1/TABLES.md` (commit `fa924a3f`).

**T-V1c. The registered rule for the blend on plates with the true masks (four conditions; development rows)**

| condition | what is compared | numbers (points) | verdict |
|---|---|---|---|
| 1 | score of the blend minus score of the shipped gate (score = the larger of the two median errors on the decision cells, low-ring capture, both sensor models); family-clustered interval, upper end below 0 | 14.10 - 16.90 = -2.80 [-4.10, -1.31] | pass |
| 2 | validation plates: median error of the blend minus that of the shipped gate at most 1.0 point | -1.64 (blend 7.55, gate 9.19) | pass |
| 3 | items of 80 mL and above, decision cells: median error of the blend minus gate at most 1.0 point, iPhone model | -1.99 (blend 6.61, gate 8.59) | pass |
| 3 | the same, second sensor model | -2.10 (blend 6.00, gate 8.09) | pass |
| 4 | bias: absolute signed median of the blend not larger than that of the gate, iPhone model | 7.54 against 12.95 | pass |
| 4 | the same, second sensor model | 8.89 against 9.52 | pass |
| all | the rule as the document states it | the blend carries over to plates. | carries over |

Condition 1 at 100 other seeds (family clusters): the upper end is below 0 at 100 of 100. The absolute bound of an earlier rule (signed median within +-5 percent) fails for the blend under both sensor models and also for the shipped gate. Limit stated by the document with every report of the blend: the only weighed real foods do not support the blend over the shipped gate.

Source files: `results/fullplates/stage1/decision.json` (commit `5203abe6`), `results/fullplates/stage1/core.json` (commit `5203abe6`).

**T-V1d. Expectations written before the run, against what came out (stage-1 declaration)**

| id | declared expectation (written before the numbers) | what came out | outcome |
|---|---|---|---|
| a | the validation-plate guard [G4] passes: the blend between 7.5 and 9.5 on the validation plates, signed median between -6 and -2. | the validation-plate guard [G4] passes (the blend minus the shipped gate -1.645); the blend 7.55 on the validation plates, signed median -2.80 | held |
| b | score(the blend) between 12.0 and 14.5; the difference to the shipped gate between -4.9 and -2.4, with an interval that excludes 0. | score(the blend) 14.10; difference to the shipped gate -2.80 [-4.10, -1.31] (family clusters) | held |
| c | Below 10 mL the blend is no better than the shipped gate (both above 100 %). | median error below 10 mL, decision-cell items, low-ring capture: iPhone model: the shipped gate 140.8, the blend 157.0; second sensor model: the shipped gate 101.7, the blend 134.2 | held |
| d | At 80 mL and above the blend is within 1 point of the shipped gate. | median error at 80 mL and above, decision-cell items, low-ring capture: iPhone model: the shipped gate 8.59, the blend 6.61 (difference -1.99); second sensor model: the shipped gate 8.09, the blend 6.00 (difference -2.10) | failed |
| e | Condition 4 holds (the signed median of the blend is nearer 0 than the shipped gate's), while the absolute +-5 bound fails under at least one sensor model. | signed medians the blend / the shipped gate: iPhone model: +7.54 / +12.95; second sensor model: +8.89 / +9.52; condition 4 holds; the absolute bound of 5 percent fails for the blend under iPhone LiDAR model, second sensor model | held |
| f | H-layer: no number is predicted for d; the declaration expects it to be roughly constant between 10 and 80 mL. | d in 10-20 / 20-40 / 40-80 mL, decision-cell items, low-ring capture (iPhone model, plane closing: d 1.29 / 0.73 / -0.56 mm, max/min not defined (a band median is not positive); iPhone model, space carving: d 2.50 / 3.13 / 2.60 mm, max/min 1.25; second sensor model, plane closing: d 1.46 / 1.22 / 0.25 mm, max/min 5.79; second sensor model, space carving: d 2.14 / 2.24 / 2.38 mm, max/min 1.11); flat in 2 of 4 arm and sensor cases | mixed |

The words of the study with the internal labels replaced by the reader's names. d = equivalent thickness of the error in mm (volume error divided by footprint area); H-layer = the hypothesis that the over-estimate of small items is a layer of about constant thickness; decision-cell items = items of A and B outside the held-out families, low-ring capture. Row f depends on a ratio limit of 1.5 (largest over smallest band median of d) that the study's worker took as the reading of 'about constant'; the declaration gives no number (`results/fullplates/stage1/TABLES.md`).

Source files: `results/fullplates/stage1/decision.json` (commit `5203abe6`), `results/fullplates/stage1/TABLES.md` (commit `fa924a3f`).

**T-V1e. The 11 held-out families, scored once after the decision was recorded, plates with the true masks (development: families not used for the decision, on plates the first sealed test had already scored)**

| set | sensor model | capture | plates | items | estimator | median error, % [95 % interval] | signed median, % | per-plate total error, % [95 % interval] | per-plate total, signed median, % |
|---|---|---|---|---:|---|---:|---:|---:|---:|
| first sealed set, the 11 held-out families [HOLD] | iPhone LiDAR model | low-ring capture [T2] | 243 | 513 | shipped gate | 17.9 [15.4, 21.6] | +14.1 | 16.2 [14.2, 18.9] | +14.3 |
|  |  |  |  |  | space carving | 22.5 | +20.1 | 19.4 [17.7, 22.9] | +18.9 |
|  |  |  |  |  | plane closing | 13.7 [11.6, 15.7] | +4.7 | 10.4 [8.8, 13.3] | +3.1 |
|  |  |  |  |  | the blend | 13.9 [11.5, 17.2] | +7.7 | 11.0 [9.4, 12.5] | +6.3 |
| first sealed set, the 11 held-out families [HOLD] | second sensor model, nominal | low-ring capture [T2] | 243 | 512 | shipped gate | 18.8 [16.3, 21.9] | +2.0 | 16.4 [13.5, 18.7] | +5.1 |
|  |  |  |  |  | space carving | 22.9 | +8.8 | 20.4 [17.0, 23.2] | +11.7 |
|  |  |  |  |  | plane closing | 13.1 [11.9, 15.1] | +2.5 | 10.2 [7.7, 12.5] | +1.8 |
|  |  |  |  |  | the blend | 13.7 [12.1, 15.8] | +3.3 | 10.9 [8.7, 12.6] | +4.8 |
| first sealed set, the 11 held-out families [HOLD] | iPhone LiDAR model | standard capture [T0] | 243 | 514 | shipped gate | 21.5 [17.9, 24.9] | +18.8 | 19.4 [15.5, 21.9] | +18.7 |
|  |  |  |  |  | space carving | 24.2 | +22.5 | 21.7 [19.5, 25.3] | +21.5 |
|  |  |  |  |  | plane closing | 12.9 [11.0, 15.6] | +6.6 | 10.7 [8.7, 12.6] | +5.2 |
|  |  |  |  |  | the blend | 14.5 [12.1, 16.9] | +10.3 | 12.1 [9.2, 14.8] | +8.3 |

Committed table of the held-out stage, quoted; nothing is computed on these rows here. Per-plate total error is over the held-out items of a plate. The cells hold 514 items at the standard capture and 513 (iPhone model) and 512 (second sensor model) at the low-ring capture: the source lists 1209, 1208 and 1207 collected rows for these three cells of the first sealed set and 695 usable rows outside the held-out families in each, so the cells differ only in held-out-family items; why a collected row is missing in two cells is not recorded in the source (`results/fullplates/stage1/TABLES.md`, block rows). Arms: shipped gate [R0] (space carving or plane closing, chosen once per scan by the conditions given in the table of names of this file), space carving [CV], plane closing [C2], the blend [C1] (0.75 plane closing and 0.25 carving, in log volume).

Source files: `results/fullplates/stage1/hold_cells.csv` (commit `fa924a3f`), `results/fullplates/stage1/hold_plates.csv` (commit `fa924a3f`), `results/fullplates/stage1/TABLES.md` (commit `fa924a3f`).
<!-- end: volume_t1 -->

**Label.** Development: every plate set had been looked at by earlier studies, so every number of the stage is development evidence, to be confirmed or refuted on the second sealed set. The rows of the 11 held-out families are development as well: the stage scored them once after the decision was recorded ("families not used for the decision"), but the plates had already been scored by the first sealed test, so this is a later use of the set. No part of this stage is a sealed test.

**What it means and what limits it.** The numbers are the ceiling of the estimator on plates, not the pipeline as it runs: the masks are the true ones (the next subsection uses the chain's own). The only weighed real foods do not support the blend over the shipped gate: on the four real item-scan cells the blend reads 6.3 / 0.7 / 9.6 / 8.7 % against the gate's 9.2 / 2.4 / 1.3 / 0.5 %; the owner chose the blend knowing this, and the study states it with every report of the blend. The validation plates hold no item in the smallest band, so the validation guard does not test the small-item regime, and three of the five thin families are held-out families. Condition 4 (bias) is the thinnest: under the second sensor model the absolute signed median is 8.89 for the blend against 9.52 for the gate, a margin of 0.63 points, and in a paired bootstrap the condition fails in 15.7 % of the family replicates. An independent re-derivation with separate code reproduced 18800 of 18800 compared numbers and the verdict.

**Sources:** `docs/FULL_PLATES.md` (`e6ea0968`) sections 0, 3, 4, 6, 6A; `results/fullplates/stage1/decision.json` (`5203abe6`); `results/fullplates/stage1/core.json` (`5203abe6`); `results/fullplates/stage1/cells.csv` (`5203abe6`); `results/fullplates/stage1/plates.csv` (`5203abe6`); `results/fullplates/stage1/hold_cells.csv` (`fa924a3f`); `results/fullplates/stage1/hold_plates.csv` (`fa924a3f`); `results/fullplates/stage1/hold.json` (`fa924a3f`); `results/fullplates/stage1/TABLES.md` (`fa924a3f`); `results/fullplates/indep_stage1/report.md` (`76f28737`).

### 1.2 T-V2: the same with the chain's own masks

**Question.** Do the results of the previous subsection hold when the masks are the ones the pipeline itself produces (the frozen chain: SAM 3 with improved prompts and names, low-ring capture)?

**Design.** The volume stage was re-run on the chain's cells, giving the four estimators' volumes for the chain's items; an identity gate first required that the shipped gate's numbers equal the published ones (it passed with no plate left out). A missed item counts 100 % and items the chain invents ("extras") enter the per-plate totals. The rule of the previous subsection was applied to the blend and to plane closing separately, with a fifth condition added before the numbers (validation plates, per-plate total over all kept items: not worse than the gate by more than 1.0 point). The population is the first sealed set outside the held-out families (695 items per sensor model) and the validation plates; the train development plates have no chain run. The held-out families were scored once after the decision was recorded ("fourth use of these rows").

**Result.** Neither arm holds. The blend fails condition 1: score difference to the gate -2.05 [-5.24, +0.38] (family-clustered; the upper end is below 0 at 0 of 100 other seeds, while the scene-clustered interval [-4.53, -0.18] excludes 0). Plane closing fails conditions 3 and 5: on items of 80 mL and above the iPhone-model median error is 9.534 against 8.533 for the gate, +1.001 against a limit of 1.0 (margin -0.001), and on the validation plates the median per-plate total is 7.401 against 6.182. Scores: 23.31 gate, 19.01 plane closing, 21.26 blend. On the 381 validation items on 95 plates the median error is 9.622 % (gate), 10.243 % (plane closing), 7.782 % (blend). The masks cost little on the iPhone model and on the validation plates (chain minus true masks on the validation plates: +0.43, -0.16, +0.83, +0.23 points for gate, carving, plane closing, blend) and 2 to 5 points more on the second sensor model in strict error, a missed item counting 100 % (+2.72, +5.00, +2.97, +2.34; the differences on the found items alone are in table T-V2d). Of five expectations two held (a, e) and three failed (b, c, d). On the held-out families the median error of the gate is 18.49 under the iPhone model and 19.80 under the second sensor model. Plane closing has 14.08 and 14.82. The blend has 13.87 and 15.29.

<!-- block: volume_t2 -->
**T-V2a. Volume error of the four estimators with the chain's own masks, low-ring capture (development rows)**

| set | sensor model | plates | items | estimator | median error, % [scene-clustered 95 % interval] | [family-clustered 95 % interval] | signed median of found items, % | per-plate total error, % [95 % interval] |
|---|---|---|---:|---|---:|---:|---:|---:|
| first sealed set, items outside the 11 held-out families | iPhone LiDAR model | 270 | 695 (694 found, 1 missed) | shipped gate | 20.8 [17.9, 24.3] | [13.8, 32.3] | +16.7 | n/a |
|  |  |  |  | space carving | 26.8 | n/a | +24.3 | n/a |
|  |  |  |  | plane closing | 15.1 [13.8, 16.3] | [12.2, 25.2] | +9.2 | n/a |
|  |  |  |  | the blend | 17.0 [15.1, 18.6] | [11.6, 26.2] | +12.6 | n/a |
| first sealed set, items outside the 11 held-out families | second sensor model, nominal | 270 | 695 (691 found, 4 missed) | shipped gate | 23.3 [20.5, 26.4] | [17.2, 34.2] | +18.1 | n/a |
|  |  |  |  | space carving | 31.5 | n/a | +26.4 | n/a |
|  |  |  |  | plane closing | 19.0 [16.9, 21.4] | [12.1, 31.6] | +15.2 | n/a |
|  |  |  |  | the blend | 21.3 [19.3, 23.4] | [13.7, 33.3] | +17.6 | n/a |
| validation plates | iPhone LiDAR model | 95 | 381 (381 found, 0 missed) | shipped gate | 9.6 [8.3, 10.5] | [8.3, 10.4] | +0.9 | 6.2 [4.4, 7.4] |
|  |  |  |  | space carving | 10.3 | n/a | +7.0 | 7.3 [5.2, 10.8] |
|  |  |  |  | plane closing | 10.2 [8.8, 11.4] | [8.5, 11.8] | -7.3 | 7.4 [6.3, 8.9] |
|  |  |  |  | the blend | 7.8 [6.8, 9.0] | [6.3, 8.5] | -4.0 | 5.3 [4.2, 6.5] |

Chain masks = the masks of the frozen chain as it runs (SAM 3 with the improved prompts and names, low-ring capture); strict error: a missed item counts as 100 %; signed median over found items. Scene-clustered and family-clustered intervals = 95 % percentile bootstrap with plates (scenes) as clusters, B = 10 000 and 95 % percentile bootstrap with food-family units as clusters, B = 10 000; space carving has no interval in the study's tables (n/a). Per-plate total error over all kept items of the plate, available for the validation plates only. Arms: shipped gate [R0] (space carving or plane closing, chosen once per scan by the conditions given in the table of names of this file), space carving [CV], plane closing [C2], the blend [C1] (0.75 plane closing and 0.25 carving, in log volume).

Source files: `results/fullplates/stage2/cells2.csv` (commit `98605fab`), `results/fullplates/stage2/plates2_val.csv` (commit `98605fab`).

**T-V2b. The registered rule with the chain's masks (five conditions, applied to the blend and to plane closing separately; development rows)**

| condition | what is compared | blend: numbers (points) | blend: margin | blend: verdict | plane closing: numbers (points) | plane closing: margin | plane closing: verdict |
|---|---|---|---|---|---|---|---|
| 1 | score of the arm minus score of the shipped gate (score = larger of the two median errors on the first sealed set outside the held-out families, both sensor models); family-clustered interval, upper end below 0 | -2.05 [-5.24, +0.38] | -0.381 | fail | -4.30 [-7.10, -1.24] | +1.241 | pass |
| 2 | validation plates: median error of the arm minus gate at most 1.0 point | -1.84 (arm 7.78, gate 9.62) | +2.840 | pass | +0.62 (arm 10.24, gate 9.62) | +0.379 | pass |
| 3 | items of 80 mL and above, first sealed set outside the held-out families: median error of the arm minus gate at most 1.0 point, iPhone model | +0.17 (arm 8.70, gate 8.53) | +0.829 | pass | +1.00 (arm 9.53, gate 8.53) | -0.001 | fail |
| 3 | the same, second sensor model | -1.31 (arm 7.38, gate 8.69) | +2.311 | pass | -2.09 (arm 6.60, gate 8.69) | +3.086 | pass |
| 4 | bias: absolute signed median of the arm not larger than that of the gate, found items, iPhone model | 12.61 against 16.71 | +4.103 | pass | 9.16 against 16.71 | +7.554 | pass |
| 4 | the same, second sensor model | 17.60 against 18.09 | +0.491 | pass | 15.15 against 18.09 | +2.937 | pass |
| 5 | validation plates: median per-plate total error over all kept items, arm minus gate at most 1.0 point | -0.93 (arm 5.26, gate 6.18) | +1.926 | pass | +1.22 (arm 7.40, gate 6.18) | -0.219 | fail |
| all | the rule as the document states it | the blend does not hold with the chain's masks; failing: condition 1. |  | does not hold | plane closing does not hold with the chain's masks; failing: condition 3, condition 5. |  | does not hold |

Margin = distance from the limit in the passing direction, in points (negative = failing). Condition 1 at 100 other seeds, family clusters: the upper end is below 0 at 0 of 100 seeds for the blend and at 100 of 100 for plane closing; with scene clusters (read-out, decides nothing) at 100 and 100 of 100. The layer-correction study (stage 3) named no layer arm, so none is scored here. Consequence stated by the document, for each arm: By the registered rule an arm that does not hold here is not named primary for the chain's masks: the blend is not. plane closing is not.

Source files: `results/fullplates/stage2/decision2.json` (commit `98605fab`).

**T-V2c. Expectations written before the run, against what came out (stage-2 declaration)**

| id | declared expectation (written before the numbers) | what came out | outcome |
|---|---|---|---|
| a | The identity gate passes with at most 1 % of the plates of any root left out. | identity gate passed; plates left out: validation 0 of 95, iPhone model 0 of 285, second sensor model (nominal) 0 of 285 | held |
| b | The masks cost little: for every arm the median error with the chain's masks is within 1.5 points of the true-mask value on the iPhone model and validation, and 1 to 3.5 points worse on the second sensor model (nominal). | chain minus true masks, median error (points): validation plates: the shipped gate +0.43, space carving -0.16, plane closing +0.83, the blend +0.23; iPhone model: the shipped gate -0.17, space carving -0.32, plane closing -0.03, the blend +0.07; second sensor model (nominal): the shipped gate +2.72, space carving +5.00, plane closing +2.97, the blend +2.34 | failed |
| c | score(the blend) - score(the shipped gate) is between -3.5 and -0.5 and its interval excludes 0; score(plane closing) - score(the shipped gate) is between -6.5 and -2.5 and its interval excludes 0. | score(the blend) minus score(the shipped gate) -2.05 [-5.24, +0.38], the interval does not exclude 0; score(plane closing) minus score(the shipped gate) -4.30 [-7.10, -1.24], the interval excludes 0 (family clusters) | failed |
| d | the blend fails condition 4 under the second sensor model and passes conditions 1, 2, 3 and 5. plane closing passes all five; its validation margin is the thinnest (true masks: 9.42 against 9.19). | the blend: condition 4 under second sensor model passes; conditions 1, 2, 3, 5 do not all pass (failing: condition 1). plane closing: failing conditions 3, 5. Margins of plane closing (points): condition 1 1.24, 2 0.38, 3 -0.00, 4 2.94, 5 -0.22; margin of the blend on condition 2 2.84 | failed |
| e | plane closing is better than the blend on the decision-cell items (by 1 to 3.5 points) and worse on validation (by 1 to 2.5 points). | score(the blend) minus score(plane closing) +2.25 (plane closing better by that many points on the decision-cell items); median error on the validation plates plane closing minus the blend +2.46 | held |

The words of the study with the internal labels replaced by the reader's names. Row b compares medians of strict error (a missed item counts 100 %); table T-V2d compares the same found items only, so for a cell with missed items its numbers differ: under the second sensor model the found-item differences are +2.55, +4.86, +2.80, +2.03 for the shipped gate, space carving, plane closing and the blend.

Source files: `results/fullplates/stage2/decision2.json` (commit `98605fab`), `results/fullplates/stage2/cost2.csv` (commit `98605fab`).

**T-V2d. Cost of the masks: median error with the chain's masks minus with the true masks, same found items**

| set / sensor model | true-volume band, mL | items | estimator | median error, true masks, % | median error, chain masks, % | cost (difference of medians, points) [family-clustered interval] | [scene-clustered interval] | median of paired differences | share of pairs with the chain worse |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|
| validation plates, iPhone model | all items | 381 | shipped gate | 9.19 | 9.62 | +0.43 [+0.08, +0.98] | +0.43 [-0.36, +1.30] | +0.04 | 0.51 |
| validation plates, iPhone model | all items | 381 | space carving | 10.45 | 10.29 | -0.16 [-0.68, +1.17] | -0.16 [-0.94, +1.02] | -0.21 | 0.48 |
| validation plates, iPhone model | all items | 381 | plane closing | 9.42 | 10.24 | +0.83 [+0.16, +1.24] | +0.83 [+0.07, +1.48] | +0.50 | 0.63 |
| validation plates, iPhone model | all items | 381 | the blend | 7.55 | 7.78 | +0.23 [-0.19, +0.94] | +0.23 [-0.28, +1.11] | +0.48 | 0.62 |
| first sealed set outside held-out families, iPhone model | all items | 694 | shipped gate | 20.91 | 20.73 | -0.19 [-1.88, +3.11] | -0.19 [-1.59, +1.66] | -0.76 | 0.38 |
| first sealed set outside held-out families, iPhone model | all items | 694 | space carving | 27.06 | 26.75 | -0.31 [-2.75, +1.57] | -0.31 [-1.98, +1.16] | -1.21 | 0.33 |
| first sealed set outside held-out families, iPhone model | all items | 694 | plane closing | 15.10 | 15.07 | -0.03 [-0.83, +2.99] | -0.03 [-0.80, +0.60] | 0.00 | 0.50 |
| first sealed set outside held-out families, iPhone model | all items | 694 | the blend | 16.89 | 16.96 | +0.07 [-1.16, +2.73] | +0.07 [-0.78, +1.57] | -0.42 | 0.43 |
| first sealed set outside held-out families, second sensor model | all items | 691 | shipped gate | 20.55 | 23.10 | +2.55 [+0.83, +6.33] | +2.55 [+0.75, +4.91] | +1.46 | 0.59 |
| first sealed set outside held-out families, second sensor model | all items | 691 | space carving | 26.24 | 31.10 | +4.86 [+1.90, +7.55] | +4.86 [+2.22, +7.36] | +1.91 | 0.62 |
| first sealed set outside held-out families, second sensor model | all items | 691 | plane closing | 16.14 | 18.95 | +2.80 [+0.65, +5.47] | +2.80 [+1.25, +4.44] | +1.13 | 0.61 |
| first sealed set outside held-out families, second sensor model | all items | 691 | the blend | 18.87 | 20.90 | +2.03 [+0.57, +5.59] | +2.03 [+0.81, +3.95] | +1.42 | 0.61 |

All items of each root (the CSV file holds every size band). Intervals: 95 % percentile bootstrap with food-family units as clusters, B = 10 000 and 95 % percentile bootstrap with plates (scenes) as clusters, B = 10 000. Arms: shipped gate [R0] (space carving or plane closing, chosen once per scan by the conditions given in the table of names of this file), space carving [CV], plane closing [C2], the blend [C1] (0.75 plane closing and 0.25 carving, in log volume).

Source files: `results/fullplates/stage2/cost2.csv` (commit `98605fab`).

**T-V2e. Missed items and extra items (kept chain items that are no ground-truth item), validation plates, chain masks**

| estimator | scored items | missed items | missed share, % | extra items | extras per plate | plates with an extra | share of plate volume in extras (pooled), % |
|---|---:|---:|---:|---:|---:|---:|---:|
| shipped gate | 381 | 0 | 0.00 | 10 | 0.11 | 2 | 0.00 |
| space carving | 381 | 0 | 0.00 | 10 | 0.11 | 2 | 0.10 |
| plane closing | 381 | 0 | 0.00 | 10 | 0.11 | 2 | 0.00 |
| the blend | 381 | 0 | 0.00 | 10 | 0.11 | 2 | 0.07 |

Plates: 95. Arms: shipped gate [R0] (space carving or plane closing, chosen once per scan by the conditions given in the table of names of this file), space carving [CV], plane closing [C2], the blend [C1] (0.75 plane closing and 0.25 carving, in log volume).

Source files: `results/fullplates/stage2/extras2_val.csv` (commit `98605fab`).

**T-V2f. The 11 held-out families with the chain's masks (development: families not used for the decision; fourth use of these rows)**

| set | sensor model | plates | items | estimator | median error, % [scene-clustered 95 % interval] | [family-clustered 95 % interval] | signed median of found items, % | per-plate total error, % [95 % interval] |
|---|---|---|---:|---|---:|---:|---:|---:|
| first sealed set, the 11 held-out families [HOLD] | iPhone LiDAR model | 243 | 514 (513 found, 1 missed) | shipped gate | 18.5 [16.7, 21.4] | [11.4, 28.6] | +13.1 | n/a |
|  |  |  |  | space carving | 21.3 | n/a | +16.9 | n/a |
|  |  |  |  | plane closing | 14.1 [12.3, 16.8] | [8.7, 27.8] | +3.9 | n/a |
|  |  |  |  | the blend | 13.9 [11.9, 16.4] | [8.1, 27.4] | +6.4 | n/a |
| first sealed set, the 11 held-out families [HOLD] | second sensor model, nominal | 243 | 514 (512 found, 2 missed) | shipped gate | 19.8 [17.6, 22.4] | [13.5, 31.3] | +3.1 | n/a |
|  |  |  |  | space carving | 23.9 | n/a | +9.8 | n/a |
|  |  |  |  | plane closing | 14.8 [12.7, 17.0] | [8.5, 24.4] | +2.4 | n/a |
|  |  |  |  | the blend | 15.3 [13.0, 17.2] | [9.6, 26.7] | +3.5 | n/a |

Committed table of the held-out stage, quoted; nothing is computed on these rows here. Chain masks = the masks of the frozen chain as it runs (SAM 3 with the improved prompts and names, low-ring capture); strict error: a missed item counts as 100 %; signed median over found items. Scene-clustered and family-clustered intervals = 95 % percentile bootstrap with plates (scenes) as clusters, B = 10 000 and 95 % percentile bootstrap with food-family units as clusters, B = 10 000; space carving has no interval in the study's tables (n/a).. Arms: shipped gate [R0] (space carving or plane closing, chosen once per scan by the conditions given in the table of names of this file), space carving [CV], plane closing [C2], the blend [C1] (0.75 plane closing and 0.25 carving, in log volume).

Source files: `results/fullplates/stage2/hold2_cells.csv` (commit `f04d2510`).
<!-- end: volume_t2 -->

**Label.** Development: every plate had been looked at before. The held-out families are development too ("families not used for the decision; fourth use of these rows"): a later use of plates the first sealed test had already scored.

**What it means and what limits it.** By the registered rule an arm that does not hold with the chain's masks is not named primary for the chain's masks: neither the blend nor plane closing is. The study's limits: one chain, one capture, simulated scenes only; the only weighed real foods do not support the blend over the shipped gate; the decision population is smaller than in the previous subsection and tilted to small and thin items; the family-clustered and scene-clustered intervals of condition 1 disagree for the blend; the margin of plane closing on condition 3 under the iPhone model is smaller than a hundredth of a point, so the verdict follows the rule as written (tolerance 1e-9) and a looser tolerance would give another verdict; the identity gate ties the shipped gate only. The status line at the top of the study's document still reads "declaration only" although its sections 3 to 7 hold the results. An independent re-derivation of this stage reproduces its verdict (section 7).

**Sources:** `docs/FULL_PLATES_CHAIN.md` (`42f7682d`) sections 0, 3, 4, 5, 7; `results/fullplates/stage2/decision2.json` (`98605fab`); `results/fullplates/stage2/cells2.csv` (`98605fab`); `results/fullplates/stage2/plates2_val.csv` (`98605fab`); `results/fullplates/stage2/cost2.csv` (`98605fab`); `results/fullplates/stage2/extras2_val.csv` (`98605fab`); `results/fullplates/stage2/hold2_cells.csv` (`f04d2510`); `results/fullplates/stage2/hold2.json` (`f04d2510`); `results/fullplates/stage2/score2.json` (`98605fab`); `results/fullplates/stage2/TABLES_CHAIN.md` (`42f7682d`).

### 1.3 T-V3: by true-volume band and by food family

**Question.** Where in the range of item sizes, and for which foods, does the volume error sit?

**Design.** Three sources. (a) The strata of the stage-1 study: items grouped by true volume (below 10, 10 to 20, 20 to 40, 40 to 80, 80 mL and above), true masks, decision cells, validation and older plates; the same with the chain's masks from the stage-2 study. (b) A read-out of the noise study: the items below 20 mL of the decision cells by food family. (c) The anatomy of the first sealed set as published: the shipped pipeline and the frozen configuration by size bin and by family, from the sealed test's committed rows.

**Result.** Tables T-V3a and T-V3b give each estimator's median and signed median error per band. Under the iPhone model the gate's median error falls from 140.8 % below 10 mL to 8.59 % at 80 mL and above, where the blend reaches 6.61 %. Table T-V3c: of the 88 items below 10 mL in the decision cells, 75 are tortilla chips (85.2 %); their median error is 161.5 %, 180.9 %, 168.4 % and 168.9 % for gate, carving, plane closing and blend (iPhone model), while the 9 tofu items have 17.2 %, 17.2 %, 7.4 % and 9.1 %. Tables T-V3d and T-V3e: 53 % of the first sealed set's items are below 20 mL (validation plates 12 %, older plates 6 %) and 78 % are concave (17 % and 50 %); convex items err alike in all three sets (shipped pipeline 10.6 / 10.3 / 10.2 %). Five thin families, 27 % of the items, carry 50 % of the frozen configuration's summed error and 60 % of its over-estimate; items below 20 mL carry 73 % and 81 %. At the validation set's mix of sizes and convexity the sealed errors of shipped pipeline and frozen configuration would be 15.5 and 11.4 % (validation: 10.9 and 9.6 %), which accounts for 67 % and 83 % of the gap.

<!-- block: volume_t3 -->
**T-V3a. Median error by true-volume band, plates with the true masks, low-ring capture (development rows)**

| set | sensor model | true volume, mL | items | plates | shipped gate | space carving | plane closing | the blend |
|---|---|---|---:|---:|---:|---:|---:|---:|
| A and B pooled [FIT] | iPhone LiDAR model | <10 | 88 | 77 | 140.8 [107.5, 172.0] | 157.3 | 160.2 [137.9, 181.5] | 157.0 [131.0, 186.9] |
|  |  | 10-20 | 325 | 200 | 23.1 [19.7, 26.1] | 28.7 | 16.2 [14.7, 18.5] | 19.4 [17.3, 21.5] |
|  |  | 20-40 | 220 | 167 | 17.3 [14.3, 20.9] | 24.9 | 12.7 [11.1, 15.0] | 14.4 [11.8, 18.4] |
|  |  | 40-80 | 206 | 147 | 10.5 [8.0, 12.5] | 14.6 | 9.5 [8.5, 10.5] | 8.7 [7.7, 9.9] |
|  |  | >=80 | 253 | 207 | 8.6 [7.6, 10.1] | 10.5 | 8.4 [7.6, 9.4] | 6.6 [5.8, 7.8] |
| A and B pooled [FIT] | second sensor model, nominal | <10 | 88 | 77 | 101.7 [68.7, 152.7] | 120.8 | 143.2 [103.9, 193.8] | 134.2 [94.2, 169.3] |
|  |  | 10-20 | 325 | 200 | 24.9 [21.2, 29.1] | 30.7 | 19.1 [16.4, 22.2] | 21.1 [18.6, 23.2] |
|  |  | 20-40 | 220 | 167 | 19.0 [15.7, 21.9] | 24.2 | 14.2 [12.2, 15.9] | 16.4 [14.2, 19.3] |
|  |  | 40-80 | 206 | 147 | 13.1 [11.1, 16.4] | 17.7 | 10.3 [8.3, 11.7] | 11.5 [9.2, 13.2] |
|  |  | >=80 | 253 | 207 | 8.1 [7.1, 9.1] | 10.5 | 6.2 [5.4, 7.3] | 6.0 [4.8, 6.7] |
| validation plates [C] | iPhone LiDAR model | 10-20 | 46 | 41 | 19.1 [14.7, 28.7] | 24.8 | 15.5 [9.0, 20.5] | 18.4 [10.5, 24.1] |
|  |  | 20-40 | 201 | 86 | 9.4 [7.6, 11.3] | 10.5 | 9.2 [7.9, 11.3] | 7.5 [6.4, 8.8] |
|  |  | 40-80 | 70 | 51 | 7.7 [4.9, 11.0] | 10.0 | 8.3 [6.6, 9.9] | 5.4 [4.4, 7.3] |
|  |  | >=80 | 64 | 51 | 7.1 [5.7, 8.1] | 7.0 | 9.9 [7.6, 11.1] | 6.3 [5.2, 8.6] |
| older development plates [D] | iPhone LiDAR model | 10-20 | 4 | 3 | 17.7 [4.0, 33.1] | 17.7 | 9.7 [4.0, 13.0] | 10.4 [2.0, 17.7] |
|  |  | 20-40 | 28 | 14 | 18.8 [6.9, 24.3] | 29.6 | 10.5 [5.1, 18.5] | 10.7 [7.4, 17.7] |
|  |  | 40-80 | 17 | 12 | 7.2 [3.9, 13.3] | 11.3 | 14.2 [7.2, 16.7] | 10.7 [7.7, 12.1] |
|  |  | >=80 | 16 | 14 | 9.7 [4.7, 18.0] | 9.4 | 8.4 [7.7, 12.7] | 6.0 [3.8, 9.2] |

Decision cells, true masks, low-ring capture; items per true-volume band in mL. Median error in percent with the 95 % percentile bootstrap with plates (scenes) as clusters, B = 10 000 interval (space carving: no interval in the study's tables, n/a). The older and validation plates hold few or no items in the smallest bands (validation plates: none below 10 mL). The older development plates hold 66 collected items; 1 of them is in a held-out family and is counted, not scored, so 65 items are scored (`results/fullplates/stage1/TABLES.md`, block rows). Arms: shipped gate [R0] (space carving or plane closing, chosen once per scan by the conditions given in the table of names of this file), space carving [CV], plane closing [C2], the blend [C1] (0.75 plane closing and 0.25 carving, in log volume).

Source files: `results/fullplates/stage1/strata_band.csv` (commit `5203abe6`), `results/fullplates/stage1/TABLES.md` (commit `fa924a3f`).

**T-V3b. Signed median error by true-volume band (positive = over-estimate), same rows as T-V3a**

| set | sensor model | true volume, mL | items | plates | shipped gate | space carving | plane closing | the blend |
|---|---|---|---:|---:|---:|---:|---:|---:|
| A and B pooled [FIT] | iPhone LiDAR model | <10 | 88 | 77 | +140.8 | +157.3 | +160.2 | +157.0 |
|  |  | 10-20 | 325 | 200 | +20.0 | +28.4 | +14.5 | +17.3 |
|  |  | 20-40 | 220 | 167 | +16.0 | +24.9 | +6.8 | +11.2 |
|  |  | 40-80 | 206 | 147 | +6.7 | +14.1 | -3.0 | +2.4 |
|  |  | >=80 | 253 | 207 | +3.7 | +10.1 | -6.0 | -2.4 |
| A and B pooled [FIT] | second sensor model, nominal | <10 | 88 | 77 | +101.7 | +120.8 | +143.2 | +134.2 |
|  |  | 10-20 | 325 | 200 | +16.2 | +23.6 | +15.2 | +17.3 |
|  |  | 20-40 | 220 | 167 | +12.9 | +20.4 | +10.4 | +12.9 |
|  |  | 40-80 | 206 | 147 | +4.5 | +13.8 | +1.5 | +4.2 |
|  |  | >=80 | 253 | 207 | +2.7 | +8.6 | -1.1 | +0.8 |
| validation plates [C] | iPhone LiDAR model | 10-20 | 46 | 41 | +18.3 | +19.1 | +7.6 | +10.9 |
|  |  | 20-40 | 201 | 86 | +2.8 | +7.9 | -7.0 | -2.7 |
|  |  | 40-80 | 70 | 51 | -0.2 | +7.6 | -7.5 | -3.2 |
|  |  | >=80 | 64 | 51 | -2.4 | +3.8 | -9.8 | -5.9 |
| older development plates [D] | iPhone LiDAR model | 10-20 | 4 | 3 | +17.7 | +17.7 | +3.6 | +6.9 |
|  |  | 20-40 | 28 | 14 | +6.3 | +29.6 | -2.4 | +6.1 |
|  |  | 40-80 | 17 | 12 | -1.3 | +3.7 | -14.2 | -9.3 |
|  |  | >=80 | 16 | 14 | +2.0 | +8.9 | -8.4 | -4.7 |

Same rows as T-V3a; signed median of the items in the band, percent.

Source files: `results/fullplates/stage1/strata_band.csv` (commit `5203abe6`).

**T-V3c. Who the small items are: median error of the four estimators for items below 20 mL, by food family**

| sensor model | true volume, mL | family | items | plates | median true volume, mL | shipped gate | space carving | plane closing | the blend | plane closing, signed median |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| iPhone LiDAR model | <10 | Tortilla Chips | 75 | 64 | 3.9 | 161.5 | 180.9 | 168.4 | 168.9 | +168.4 |
| iPhone LiDAR model | <10 | Tofu | 9 | 9 | 8.7 | 17.2 | 17.2 | 7.4 | 9.1 | +2.0 |
| iPhone LiDAR model | <10 | Chicken Nugget+Chicken breast+Chicken tender+Chicken thighs+Chicken wings (fewer than 5 items) | 4 | 4 | 9.5 | 25.0 | 28.6 | 16.5 | 16.2 | +4.5 |
| iPhone LiDAR model | <10 | all items of the band | 88 | 77 | 3.9 | 140.8 | 157.3 | 160.2 | 157.0 | +160.2 |
| iPhone LiDAR model | 10-20 | Fried mushrooms | 87 | 69 | 14.1 | 20.0 | 30.8 | 14.6 | 17.1 | +12.0 |
| iPhone LiDAR model | 10-20 | Shrimp | 68 | 58 | 14.6 | 24.2 | 27.3 | 16.9 | 19.2 | +15.4 |
| iPhone LiDAR model | 10-20 | Chocolate | 39 | 29 | 17.6 | 18.5 | 20.9 | 14.4 | 15.7 | +8.1 |
| iPhone LiDAR model | 10-20 | Bell Pepper | 38 | 34 | 13.3 | 67.6 | 73.1 | 60.6 | 62.5 | +60.6 |
| iPhone LiDAR model | 10-20 | Gyoza | 25 | 23 | 18.8 | 22.0 | 38.2 | 19.5 | 23.5 | +19.5 |
| iPhone LiDAR model | 10-20 | Cookies | 17 | 13 | 16.0 | 14.6 | 23.8 | 12.5 | 15.5 | +4.0 |
| iPhone LiDAR model | 10-20 | Chicken Nugget+Chicken breast+Chicken tender+Chicken thighs+Chicken wings | 16 | 16 | 18.7 | 16.2 | 28.9 | 14.4 | 10.5 | +3.3 |
| iPhone LiDAR model | 10-20 | Strawberry | 16 | 16 | 13.4 | 19.7 | 19.7 | 8.0 | 11.8 | +5.3 |
| iPhone LiDAR model | 10-20 | Broccoli | 6 | 6 | 14.2 | 29.3 | 35.1 | 23.6 | 29.7 | +23.6 |
| iPhone LiDAR model | 10-20 | Sausages | 6 | 6 | 18.1 | 15.4 | 23.5 | 10.1 | 13.1 | +8.2 |
| iPhone LiDAR model | 10-20 | Carrot | 5 | 4 | 19.8 | 15.3 | 22.5 | 13.0 | 13.7 | -7.8 |
| iPhone LiDAR model | 10-20 | Tofu (fewer than 5 items) | 2 | 1 | 14.1 | 25.3 | 25.3 | 20.6 | 21.7 | +6.0 |
| iPhone LiDAR model | 10-20 | all items of the band | 325 | 200 | 15.0 | 23.1 | 28.7 | 16.2 | 19.4 | +14.5 |
| second sensor model, nominal | <10 | Tortilla Chips | 75 | 64 | 3.9 | 145.7 | 145.7 | 186.7 | 156.8 | +186.7 |
| second sensor model, nominal | <10 | Tofu | 9 | 9 | 8.7 | 24.7 | 16.6 | 8.0 | 18.2 | +0.2 |
| second sensor model, nominal | <10 | Chicken Nugget+Chicken breast+Chicken tender+Chicken thighs+Chicken wings (fewer than 5 items) | 4 | 4 | 9.5 | 17.4 | 24.7 | 9.4 | 11.8 | +7.8 |
| second sensor model, nominal | <10 | all items of the band | 88 | 77 | 3.9 | 101.7 | 120.8 | 143.2 | 134.2 | +143.2 |
| second sensor model, nominal | 10-20 | Fried mushrooms | 87 | 69 | 14.1 | 22.1 | 29.1 | 15.1 | 18.3 | +12.5 |
| second sensor model, nominal | 10-20 | Shrimp | 68 | 58 | 14.6 | 19.2 | 21.6 | 19.2 | 20.9 | +18.2 |
| second sensor model, nominal | 10-20 | Chocolate | 39 | 29 | 17.6 | 18.7 | 29.7 | 12.4 | 16.7 | +4.3 |
| second sensor model, nominal | 10-20 | Bell Pepper | 38 | 34 | 13.3 | 64.3 | 79.8 | 79.1 | 78.6 | +79.1 |
| second sensor model, nominal | 10-20 | Gyoza | 25 | 23 | 18.8 | 30.7 | 45.7 | 29.9 | 32.3 | +29.9 |
| second sensor model, nominal | 10-20 | Cookies | 17 | 13 | 16.0 | 19.1 | 18.3 | 18.1 | 17.0 | -11.0 |
| second sensor model, nominal | 10-20 | Chicken Nugget+Chicken breast+Chicken tender+Chicken thighs+Chicken wings | 16 | 16 | 18.7 | 31.9 | 36.7 | 31.9 | 35.8 | +27.4 |
| second sensor model, nominal | 10-20 | Strawberry | 16 | 16 | 13.4 | 24.0 | 24.0 | 12.1 | 13.0 | +10.5 |
| second sensor model, nominal | 10-20 | Broccoli | 6 | 6 | 14.2 | 30.5 | 33.4 | 16.1 | 20.0 | +15.1 |
| second sensor model, nominal | 10-20 | Sausages | 6 | 6 | 18.1 | 23.9 | 38.7 | 12.6 | 17.6 | +11.9 |
| second sensor model, nominal | 10-20 | Carrot | 5 | 4 | 19.8 | 47.7 | 47.7 | 5.8 | 15.0 | -2.8 |
| second sensor model, nominal | 10-20 | Tofu (fewer than 5 items) | 2 | 1 | 14.1 | 20.4 | 27.4 | 20.4 | 22.0 | -6.1 |
| second sensor model, nominal | 10-20 | all items of the band | 325 | 200 | 15.0 | 24.9 | 30.7 | 19.1 | 21.1 | +15.2 |

Items below 20 mL in the decision cells, low-ring capture, true masks. Median errors in percent (no intervals in the source table); signed median is that of plane closing. A family marked 'fewer than 5 items' holds fewer than 5 items in the band; the source also lists those families pooled, and that row is left out here where it repeats the one family it pools, so the rows of a band add up to the row 'all items of the band'. Label: exploratory, post hoc (read-out of the noise study, `docs/FULL_PLATES_NOISE.md` section 3).

Source files: `results/fullplates/noise/t1_small_items.csv` (commit `6e3544b4`).

**T-V3d. The first sealed set by true-volume bin: shipped pipeline and frozen configuration (exploratory, post hoc)**

| true volume | items | share of items, % | plates | convex items, % | shipped pipeline: median error, % [95 % interval] | shipped pipeline: signed median, % | frozen configuration: median error, % [95 % interval] | frozen configuration: signed median, % | share of the frozen configuration's summed error, % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| <10 mL | 310 | 25.6 | 173 | 0.0 | 42.8 [35.8, 49.6] | +37.7 [+31.9, +46.1] | 38.1 [32.5, 47.8] | +32.2 [+26.4, +38.2] | 41.4 |
| 10-20 mL | 336 | 27.8 | 184 | 18.2 | 34.0 [29.6, 38.4] | +30.7 [+26.5, +35.6] | 26.9 [22.8, 30.0] | +24.1 [+18.6, +28.4] | 31.3 |
| 20-40 mL | 234 | 19.4 | 152 | 14.1 | 20.2 [17.2, 24.7] | +19.7 [+15.1, +24.4] | 16.9 [13.7, 19.4] | +13.2 [+9.5, +17.5] | 13.6 |
| 40-80 mL | 146 | 12.1 | 106 | 34.9 | 18.0 [15.0, 22.7] | +14.6 [+11.8, +17.3] | 14.7 [12.4, 17.5] | +12.0 [+8.7, +14.7] | 8.6 |
| >=80 mL | 183 | 15.1 | 153 | 68.9 | 8.6 [7.0, 9.8] | +5.1 [+3.2, +6.8] | 7.8 [6.5, 8.7] | +2.2 [-0.2, +4.4] | 5.1 |

First sealed set as published (285 plates, 1209 items, the chain's own masks, iPhone LiDAR model); BASE = shipped pipeline on the standard capture, FROZEN-1 = the frozen configuration. Intervals: 95 % percentile bootstrap with plates as clusters, B = 10 000. Label of the source table: exploratory, post hoc, not pre-registered (`docs/CONFIRM_ANATOMY.md` section 1). The first sealed set is development evidence since it was scored. Slope of log absolute error (mL) on log true volume, all found items, shipped pipeline: 0.51 [0.44, 0.57]. Slope of log absolute error (mL) on log true volume, all found items, frozen configuration: 0.50 [0.43, 0.57].

Source files: `results/confirm_anatomy/q1_size_contribution.csv` (commit `7d74837c`).

**T-V3e. The first sealed set by food family: shipped pipeline and frozen configuration (exploratory, post hoc)**

| family | items | plates | median true volume, mL | convex items, % | shipped pipeline: median error, % [95 % interval] | frozen configuration: median error, % [95 % interval] | frozen configuration: signed median, % | share of the frozen configuration's summed error, % | rank |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Tortilla Chips | 75 | 64 | 3.9 | 0.0 | 174.3 [151.8, 225.0] | 151.0 [125.7, 187.0] | +154.0 | 17.7 | 1 |
| Asparagus | 72 | 65 | 6.4 | 0.0 | 44.7 [33.2, 62.8] | 34.3 [27.7, 48.6] | +29.4 | 9.0 | 2 |
| French Fry | 33 | 33 | 16.5 | 0.0 | 143.7 [127.3, 184.3] | 128.5 [105.4, 139.9] | +128.5 | 7.9 | 3 |
| Green Bean / Green beans | 84 | 77 | 6.0 | 0.0 | 28.4 [23.3, 35.8] | 29.0 [21.9, 34.3] | +19.6 | 7.8 | 4 |
| Bell Pepper | 58 | 49 | 14.1 | 0.0 | 53.7 [43.0, 64.6] | 41.9 [28.6, 53.8] | +41.9 | 7.7 | 5 |
| Edamame | 80 | 65 | 4.4 | 0.0 | 26.1 [18.8, 32.5] | 23.3 [17.5, 32.5] | +16.9 | 6.8 | 6 |
| Gyoza | 76 | 61 | 21.4 | 0.0 | 42.2 [35.8, 46.7] | 29.0 [22.5, 39.2] | +27.0 | 6.6 | 7 |
| Fried mushrooms | 90 | 72 | 14.2 | 0.0 | 27.3 [22.0, 31.5] | 18.5 [15.5, 27.8] | +18.0 | 6.0 | 8 |
| Shrimp | 68 | 58 | 14.6 | 0.0 | 28.9 [23.7, 36.1] | 23.8 [14.4, 27.4] | +22.0 | 4.3 | 9 |
| Chicken Nugget / Chicken breast / Chicken tender / Chicken thighs / Chicken wings | 67 | 54 | 23.9 | 20.9 | 23.2 [15.8, 29.4] | 17.9 [12.3, 25.1] | +12.3 | 4.2 | 10 |
| Sushi | 83 | 72 | 29.9 | 0.0 | 15.3 [13.2, 20.9] | 14.8 [10.4, 19.0] | +10.2 | 3.9 | 11 |
| Chocolate | 69 | 52 | 19.4 | 56.5 | 14.7 [7.7, 21.8] | 15.3 [10.8, 18.1] | +10.8 | 3.4 | 12 |
| Cereal bars / Nutrition bars | 59 | 44 | 51.6 | 59.3 | 14.3 [11.6, 17.3] | 12.6 [10.5, 15.2] | +11.9 | 2.7 | 13 |
| Cabbage | 45 | 35 | 52.5 | 0.0 | 24.0 [18.5, 32.8] | 20.1 [13.8, 28.1] | +20.1 | 2.7 | 14 |
| Cucumber | 32 | 32 | 64.8 | 68.8 | 14.2 [11.4, 40.8] | 12.3 [6.4, 34.6] | -5.2 | 2.6 | 15 |
| Peach | 49 | 45 | 20.9 | 100.0 | 14.5 [11.4, 16.6] | 9.8 [7.0, 13.4] | +6.1 | 1.9 | 16 |
| French toast | 13 | 13 | 117.7 | 0.0 | 22.4 [18.1, 31.0] | 18.1 [8.2, 25.2] | +11.3 | 0.8 | 17 |
| Avocado | 29 | 29 | 120.3 | 69.0 | 14.0 [10.7, 23.4] | 8.5 [6.5, 11.8] | -6.5 | 0.7 | 18 |
| Biscuits | 30 | 30 | 94.9 | 100.0 | 8.9 [6.6, 10.2] | 7.8 [5.5, 10.0] | +2.2 | 0.7 | 19 |
| Quickbread | 32 | 32 | 109.2 | 96.9 | 5.5 [3.6, 6.7] | 5.1 [3.5, 9.5] | +1.5 | 0.7 | 20 |
| Peanut butter and jelly sandwiches / Sandwich | 18 | 18 | 153.2 | 22.2 | 13.2 [6.9, 18.3] | 9.9 [7.3, 13.7] | +8.0 | 0.6 | 21 |
| Taco | 6 | 6 | 146.8 | 0.0 | 30.2 [20.2, 48.2] | 22.2 [12.9, 42.3] | +22.2 | 0.4 | 22 |
| Quesadilla | 10 | 10 | 140.4 | 0.0 | 13.8 [9.8, 20.8] | 9.2 [5.7, 17.0] | +9.2 | 0.3 | 23 |
| Brownies | 11 | 11 | 111.3 | 100.0 | 3.6 [2.2, 7.0] | 5.0 [3.7, 9.8] | -0.8 | 0.2 | 24 |
| Burrito | 9 | 9 | 164.1 | 100.0 | 4.2 [1.1, 13.6] | 3.2 [0.9, 7.0] | -2.2 | 0.1 | 25 |
| Frankfurter Sandwich | 7 | 7 | 174.4 | 100.0 | 3.2 [0.5, 6.2] | 3.4 [2.1, 11.3] | -2.1 | 0.1 | 26 |
| Pork Chop | 4 | 4 | 209.0 | 0.0 | 5.6 [1.0, 22.4] | 5.6 [0.1, 12.5] | +5.6 | 0.1 | 27 |

First sealed set as published, all 27 family units (this committed table includes the 11 held-out families; rows are quoted unchanged and nothing is computed on them here); chain masks; sorted by the share of the frozen configuration's summed error. Intervals: 95 % percentile bootstrap with plates as clusters, B = 10 000. Label: exploratory, post hoc, not pre-registered (`docs/CONFIRM_ANATOMY.md` section 1).

Source files: `results/confirm_anatomy/q1_family_contribution.csv` (commit `7d74837c`).

**T-V3f. Median error by true-volume band with the chain's own masks, low-ring capture (development rows)**

| set | sensor model | true volume, mL | items | plates | shipped gate | space carving | plane closing | the blend |
|---|---|---|---:|---:|---:|---:|---:|---:|
| first sealed set outside held-out families | iPhone LiDAR model | <10 | 79 | 68 | 146.4 [118.3, 176.3] | 158.9 | 157.1 [142.3, 187.0] | 157.6 [136.2, 187.0] |
|  |  | 10-20 | 273 | 159 | 25.1 [20.7, 28.6] | 29.2 | 16.8 [15.1, 21.0] | 20.4 [17.4, 23.8] |
|  |  | 20-40 | 131 | 102 | 19.4 [15.9, 25.6] | 25.7 | 11.7 [9.0, 15.2] | 13.4 [11.5, 18.5] |
|  |  | 40-80 | 88 | 74 | 17.1 [12.4, 24.6] | 28.3 | 13.1 [9.6, 14.3] | 13.6 [11.2, 17.1] |
|  |  | >=80 | 124 | 113 | 8.5 [7.5, 10.7] | 9.1 | 9.5 [7.9, 11.8] | 8.7 [6.9, 10.6] |
| first sealed set outside held-out families | second sensor model, nominal | <10 | 79 | 68 | 133.5 [86.2, 179.1] | 139.0 | 163.5 [124.8, 201.6] | 159.3 [120.5, 188.4] |
|  |  | 10-20 | 273 | 159 | 27.2 [22.3, 33.6] | 36.9 | 22.7 [19.9, 28.0] | 24.4 [22.2, 28.8] |
|  |  | 20-40 | 131 | 102 | 22.3 [19.8, 29.7] | 31.3 | 18.9 [14.3, 22.5] | 20.1 [17.4, 24.2] |
|  |  | 40-80 | 88 | 74 | 20.4 [16.9, 26.1] | 30.3 | 15.9 [13.8, 18.8] | 19.6 [14.7, 21.7] |
|  |  | >=80 | 124 | 113 | 8.7 [7.0, 12.0] | 11.8 | 6.6 [5.0, 8.7] | 7.4 [5.9, 9.4] |
| validation plates | iPhone LiDAR model | 10-20 | 46 | 41 | 21.1 [13.5, 31.7] | 25.4 | 15.9 [9.2, 21.6] | 18.9 [10.2, 22.9] |
|  |  | 20-40 | 201 | 86 | 9.9 [8.0, 11.0] | 10.4 | 9.9 [8.2, 11.8] | 8.1 [6.6, 9.9] |
|  |  | 40-80 | 70 | 51 | 8.5 [5.4, 11.4] | 10.7 | 9.1 [6.8, 10.7] | 6.0 [5.0, 7.2] |
|  |  | >=80 | 64 | 51 | 6.9 [5.1, 8.3] | 6.4 | 10.7 [8.4, 12.5] | 7.7 [6.2, 10.1] |

Strict error (a missed item counts 100 %). Interval: 95 % percentile bootstrap with plates (scenes) as clusters, B = 10 000; space carving: no interval (n/a). Arms: shipped gate [R0] (space carving or plane closing, chosen once per scan by the conditions given in the table of names of this file), space carving [CV], plane closing [C2], the blend [C1] (0.75 plane closing and 0.25 carving, in log volume).

Source files: `results/fullplates/stage2/strata2_band.csv` (commit `98605fab`).
<!-- end: volume_t3 -->

**Label.** The strata of the stage-1 and stage-2 studies: development. The small-items-by-family table: exploratory, post hoc, not pre-registered (the noise study's own label). The anatomy of the first sealed set: exploratory, post hoc, not pre-registered; it did not change a verdict of the sealed test.

**What it means and what limits it.** The anatomy document reads the doubled error of the sealed set against the development sets as "mostly who the items are" (a mix of small, thin and concave items), and the stage-1 study finds the small items over-estimated by a large factor under every estimator. Limits stated by the studies: the anatomy looked at 411 cells with an interval in 17 tables over 12 slicing variables without multiplicity adjustment, plus a few unlogged first looks, so every difference is a hypothesis; the validation plates hold no item below 10 mL; the decision cells hold few thin items because three of the five thin families are held-out families; the family table of the anatomy includes the held-out families and is quoted unchanged.

**Sources:** `docs/FULL_PLATES.md` (`e6ea0968`) sections 3 and 6; `docs/FULL_PLATES_NOISE.md` (`44fbf990`) section 3; `docs/CONFIRM_ANATOMY.md` (`7d74837c`) conclusions and sections 1, 2; `results/fullplates/stage1/strata_band.csv` (`5203abe6`); `results/fullplates/stage2/strata2_band.csv` (`98605fab`); `results/fullplates/noise/t1_small_items.csv` (`6e3544b4`); `results/confirm_anatomy/q1_size_contribution.csv` (`7d74837c`); `results/confirm_anatomy/q1_family_contribution.csv` (`7d74837c`).

### 1.4 T-V4: the first sealed test

**Question.** Does the frozen configuration lower the typical volume error against the shipped pipeline on a sealed set of plates whose food meshes were held out of development?

**Design.** The pre-registration (`docs/CONFIRM_PREREG.md`, sealed in a commit, amendments dated 2026-12-03 and 2026-12-04, none changing the hypotheses, the metrics or the decision rule) fixed the arms, six hypotheses, the metrics, the multiplicity rule (one primary test without adjustment, four secondary tests in one Holm family) and what ships. The frozen configuration was scored once on 285 simulated plate scenes (1209 scored items) of foods whose meshes were held out of development, against the shipped pipeline, with the learned correction off in every arm. Nothing was re-run, re-scored or excluded after the first unblinding. The primary hypothesis H1 is the difference of median per-item volume error of frozen configuration and shipped pipeline (strict error, iPhone LiDAR model, fully automatic chain); H2 repeats the capture effect with ground-truth masks; H3b is a no-harm check for the segmentation and naming package; H3a, H4 and H5 concern naming and calories (their detail is in the segmentation, naming and calorie results file).

**Result.** H1 is SUPPORTED: median per-item error 19.6 [17.8, 21.8] % for the frozen configuration against 24.7 [22.6, 26.5] % for the shipped pipeline, difference -5.08 points, scene-clustered interval [-6.69, -3.19], family-clustered [-7.62, -2.51]. H2 is SUPPORTED (-5.70 [-7.35, -4.02] points), H3b is NO HARM (upper bound +1.34 against +2.0), H3a, H4 and H5 are SUPPORTED, no harm flag fired, and the registered rule ships the frozen configuration. The volume effect is carried by the capture change: capture only against shipped pipeline -5.5 [-7.1, -3.7] points, segmentation and naming package only +0.2 [-0.2, +1.3], no detectable effect of the package on volume (the interval allows 0.2 points of gain and 1.3 of harm). The absolute error stays large: the frozen configuration's signed median is +15.2 [+13.0, +17.6] % (over-estimate), items within 10 % rise from 23.8 % to 29.8 %, and the per-scan volume error falls from 18.7 [16.8, 21.4] % to 14.1 [12.2, 16.1] %. Two pre-registered sensitivity rows with the other simulated sensor models give differences of -1.6 [-3.3, +0.6] and -0.5 [-2.7, +1.7] points against -5.1 [-6.7, -3.2] on the iPhone model, intervals that include 0 (exploratory, unadjusted).

<!-- block: volume_t4 -->
**T-V4a. First sealed test: every registered hypothesis with its outcome (sealed test)**

| id | what it tests | unit | estimate [scene-clustered 95 % interval] | [family-clustered 95 % interval] | adjusted p | rule for SUPPORTED | outcome |
|---|---|---|---:|---:|---:|---|---|
| H1 | primary: the frozen configuration has a lower median per-item volume error than the shipped pipeline (all items, strict, fully automatic chain) | points of median error | -5.08 [-6.69, -3.19] | -5.08 [-7.62, -2.51] | not a Holm test | interval upper end below 0 | SUPPORTED |
| H2 | capture effect with ground-truth masks: low-ring capture against standard capture | points of median error | -5.70 [-7.35, -4.02] | -5.70 [-8.86, -3.50] | 0.0008 | adjusted p < 0.05 and estimate < 0 | SUPPORTED |
| H3a | segmentation and naming package raises right-name-on-right-item (price-weighted) at the standard capture | percentage points | +20.60 [+17.24, +23.92] | +20.60 [+11.44, +29.97] | 0.0008 | adjusted p < 0.05 and estimate > 0 | SUPPORTED |
| H3b | no-harm check: the package does not worsen the median volume error by 2.0 points or more | points of median error (upper bound) | upper bound +1.34 | upper bound +1.56 | not a Holm test | upper bound of the interval below +2.0 | NO HARM |
| H4 | the newly named items beat the shipped namer inside the same chain (right-name-on-right-item, price-weighted) | percentage points | +11.91 [+8.75, +15.05] | +11.91 [+3.09, +21.10] | 0.0008 | adjusted p < 0.05 and estimate > 0 | SUPPORTED |
| H5 | per-plate calorie error of the frozen configuration below that of the shipped pipeline (98 plates) | points of median calorie error | -13.87 [-23.18, -1.55] | none defined (per-plate quantity) | 0.0294 | adjusted p < 0.05 and estimate < 0 | SUPPORTED |

Estimate = second arm minus first arm as registered; intervals: 95 % percentile bootstrap with plates (scenes) as clusters, B = 10 000 (scene-clustered, the registered one) and, where defined, 95 % percentile bootstrap with food-family units as clusters, B = 10 000 (sensitivity). Holm adjustment over H2, H3a, H4, H5. Harm flags: frozen configuration 0, capture-only arm 0, package-only arm 0 (none fired); what ships by the registered rule: frozen configuration 1 [FROZEN1]. N = 285 plate scenes. H3a, H4 and H5 concern naming and calories; their detail is in the segmentation, naming and calorie results file.

Source files: `results/confirm/main/summary.json` (commit `8e9187b6`).

**T-V4b. First sealed test: volume error of every arm (iPhone LiDAR model; sealed test)**

| arm | capture | segmentation and naming | role | median error, % [scene-clustered 95 % interval] | [family-clustered 95 % interval] | signed median, found items, % | missed items, % | items within 10 %, % | per-scan volume error, % [95 % interval] |
|---|---|---|---|---:|---:|---:|---:|---:|---:|
| shipped pipeline [BASE] | standard | shipped segmentation and naming | comparator | 24.7 [22.6, 26.5] | [18.2, 33.5] | +21.3 [+18.8, +24.0] | 0.08 | 23.8 | 18.7 [16.8, 21.4] |
| capture only [CAP] | low-ring | shipped segmentation and naming | capture half-arm | 19.1 [17.6, 21.2] | [14.2, 26.8] | +13.5 [+11.3, +15.9] | 0.08 | 30.9 | 14.1 [11.9, 15.6] |
| package only [SEG] | standard | improved segmentation and naming package [P8a + A1 + A5] | segmentation and naming half-arm | 24.9 [23.2, 27.7] | [18.2, 34.0] | +23.0 [+20.1, +24.9] | 0.08 | 23.7 | 18.7 [16.9, 21.7] |
| frozen configuration 1 [FROZEN1] | low-ring | improved segmentation and naming package [P8a + A1 + A5] | the configuration under test | 19.6 [17.8, 21.8] | [14.5, 27.3] | +15.2 [+13.0, +17.6] | 0.17 | 29.8 | 14.1 [12.2, 16.1] |
| package with the shipped namer [NAM8] | low-ring | improved segmentation, names of the shipped 8B namer | isolates naming (H4) | 19.5 [17.7, 21.8] | [14.6, 27.1] | +15.2 [+12.8, +17.5] | 0.17 | 30.2 | 14.5 [12.7, 16.2] |
| ground-truth masks and names, standard capture [GTM_T0] | standard | ground-truth masks and names | diagnostic | 25.4 [23.0, 27.7] | [18.5, 34.6] | +24.2 [+21.9, +26.8] | 0.00 | 22.2 | 20.4 [19.0, 22.8] |
| ground-truth masks and names, low-ring capture [GTM_T2] | low-ring | ground-truth masks and names | diagnostic | 19.7 [17.2, 22.0] | [14.4, 27.0] | +16.8 [+14.9, +19.7] | 0.08 | 28.4 | 15.1 [12.7, 17.1] |
| oracle names, standard capture [ORN_T0] | standard | improved segmentation, oracle names | diagnostic | 24.9 [23.0, 27.2] | [18.2, 33.9] | +22.9 [+20.0, +24.8] | 0.08 | 23.7 | 18.7 [17.1, 21.7] |
| oracle names, low-ring capture [ORN_T2] | low-ring | improved segmentation, oracle names | diagnostic | 19.6 [17.8, 21.8] | [14.8, 27.3] | +15.5 [+13.2, +17.6] | 0.17 | 29.8 | 14.1 [12.4, 16.1] |

285 plates, 1209 scored items, iPhone LiDAR model, strict error (a missed item counts 100 %); signed median over found items (positive = over-estimate). Intervals: 95 % percentile bootstrap with plates (scenes) as clusters, B = 10 000; the family interval (27 family clusters) is a sensitivity. Per-scan volume error = error of the summed volume of a plate. Diagnostic arms use ground-truth information by construction and no decision depends on them. Learned correction is off in every arm. Label: sealed test for the registered arms; the diagnostic arms are not decisions.

Source files: `results/confirm/main/summary.json` (commit `8e9187b6`).

**T-V4c. First sealed test: the paired volume contrasts of the registered structure (sealed test; exploratory where marked)**

| contrast [registered id] | meaning | kind | difference of median errors, points [95 % interval] | unadjusted p | items improved, % | items worse, % |
|---|---|---|---:|---:|---:|---:|
| 1 [C1] | frozen configuration minus shipped pipeline (the full effect; H1) | registered | -5.08 [-6.69, -3.19] | 0.0002 | 65.2 | 34.7 |
| 2 [C2] | capture only minus shipped pipeline (capture effect, shipped segmentation and naming) | registered | -5.54 [-7.08, -3.70] | 0.0002 | 65.8 | 34.2 |
| 3 [C3] | package only minus shipped pipeline (segmentation and naming, standard capture) | registered | +0.23 [-0.17, +1.34] | 0.2064 | 13.9 | 17.3 |
| 4 [C4] | frozen configuration minus capture only (package effect at the low-ring capture) | exploratory | +0.46 [-0.24, +1.44] | 0.2454 | 22.9 | 24.4 |
| 5 [C5] | frozen configuration minus package only (capture effect with the new package) | exploratory | -5.30 [-7.18, -3.72] | 0.0002 | 65.8 | 34.1 |
| 6 [C6] | ground-truth masks, low-ring minus standard capture (H2) | registered | -5.70 [-7.35, -4.02] | 0.0002 | 67.7 | 32.3 |
| 7 [C7] | frozen configuration minus the same chain with the shipped namer (H4) | registered | +0.13 [-0.35, +0.80] | 0.7971 | 6.9 | 7.3 |
| 8 [C8] | interaction: (frozen configuration - package only) - (capture only - shipped pipeline) | exploratory | +0.24 [-1.04, +1.13] | n/a | n/a | n/a |
| 9 [C9] | shipped namer chain minus shipped pipeline | exploratory | -5.21 [-6.79, -3.36] | 0.0002 | 64.8 | 35.2 |

Paired differences of the median volume error (points; negative = better), same scenes and items, 95 % percentile bootstrap with plates (scenes) as clusters, B = 10 000. Unadjusted p-values are floored at 2 / (B + 1) = 0.0002. Share improved / worse = share of items whose error is lower / higher in the first-named arm. The kind column is the one the pre-registration and the results document give.

Source files: `results/confirm/main/summary.json` (commit `8e9187b6`).

**T-V4d. First sealed test: pre-registered sensitivity rows (exploratory)**

| row | subset | plates | items | shipped pipeline: median error, % [95 % interval] | frozen configuration: median error, % [95 % interval] | paired difference, points [95 % interval] |
|---|---|---:|---:|---:|---:|---:|
| S1 | second sensor model, nominal (variant sensor) | 285 | 1209 | 23.3 [20.9, 25.4] | 21.7 [19.9, 23.7] | -1.58 [-3.27, +0.58] |
| S2 | second sensor model, high bias 4.8 mm (variant sensor) | 285 | 1209 | 26.5 [24.5, 29.1] | 26.0 [24.3, 28.5] | -0.52 [-2.68, +1.73] |
| S1/S2 | iPhone LiDAR model, the same 285 scenes (reference) | 285 | 1209 | 24.7 [22.6, 26.5] | 19.6 [17.8, 21.8] | -5.08 [-6.69, -3.19] |
| S3 | items of families with no mesh in the old pool (fresh families) | 282 | 952 | 25.9 [24.0, 28.7] | 21.8 [19.1, 24.3] | -4.16 [-6.42, -2.22] |
| S3 | items of families already seen in development | 179 | 257 | 19.8 [15.9, 23.6] | 13.3 [11.0, 16.4] | -6.54 [-9.39, -2.98] |
| S4 | scenes without any mesh seen in development | 224 | 939 | 23.6 [20.6, 26.0] | 19.2 [17.3, 22.0] | -4.31 [-5.94, -1.88] |
| S5 | convex items | 181 | 271 | 10.6 [8.8, 11.8] | 9.0 [7.8, 10.5] | -1.62 [-2.93, +0.24] |
| S5 | concave items | 277 | 938 | 31.1 [28.1, 33.6] | 25.7 [22.8, 28.1] | -5.41 [-7.72, -2.81] |
| S6 | scenes with the first camera-orbit recipe | 142 | 600 | 21.3 [18.8, 24.6] | 18.3 [16.0, 21.3] | -2.93 [-5.47, -0.58] |
| S6 | scenes with the second (steeper) orbit recipe | 143 | 609 | 27.9 [24.7, 32.6] | 21.1 [18.1, 24.9] | -6.87 [-10.22, -4.02] |
| S8 | scenes with a repaired-mesh item (truth volume from the repaired mesh) | 248 | 1074 | 24.6 [22.4, 26.4] | 19.6 [17.7, 21.9] | -5.01 [-6.47, -3.01] |
| S8 | scenes with welded-mesh truth only | 37 | 135 | 27.9 [18.3, 35.4] | 17.9 [13.7, 27.1] | -10.03 [-17.20, -0.13] |
| S11 | scenes whose food identity is bit-exact | 248 | 1050 | 24.3 [21.8, 26.3] | 19.7 [17.8, 22.0] | -4.68 [-6.10, -2.45] |
| S11 | scenes whose food identity differs by round-off only | 37 | 159 | 27.1 [22.4, 35.2] | 18.5 [14.2, 26.5] | -8.67 [-15.63, -1.96] |

Pre-registered sensitivity rows of the first sealed test; all exploratory: unadjusted intervals (95 % percentile bootstrap with plates (scenes) as clusters, B = 10 000), no label, no decision depends on them. Median per-item volume error in percent of the shipped pipeline and of the frozen configuration on the subset, and their paired difference (points; negative = the frozen configuration is better). Row S7 (calories) and S9 (selection check) belong to other results files. The first sealed set is development evidence since it was scored.

Source files: `results/confirm/main/summary.json` (commit `8e9187b6`), `results/confirm/variants/variants.json` (commit `8dcc0932`).
<!-- end: volume_t4 -->

**Label.** Sealed test for H1 to H5 and the harm flags as registered (scored once). Contrasts marked exploratory, the sensitivity rows (unadjusted intervals, no label) and the diagnostic arms are not decisions. The set is development evidence from the moment it was scored.

**What it means and what limits it.** The results document licenses one claim: the frozen configuration improves on the shipped pipeline in median per-item volume error on simulated iPhone-model plate scans of held-out foods (N = 285, -5.1 [-6.7, -3.2] points, no harm flag); nothing else follows from it. Limits stated there: everything is simulated and the result depends on the sensor model (the gain shrinks on the two other models); the size of the capture effect depends on the simulator's pose-drift model, and the pre-registration and a separate development finding say the benefit of the extra frames is probably understated, but whether it holds under real drift is open; the automatic chain refines poses before masks exist (a pre-registered check with masks first changed the median error by -0.0 [-0.9, +1.2] points); no real scan or real food was tested; one generator and one set, plates only; the shipped pipeline is a weak namer, so the naming hypotheses are easy against it; the set is held out in its meshes, not in its families: of the 285 plates 106 hold only items of fresh families (families with no mesh in the development pool), 176 are mixed and 3 hold only items of families already seen in development, and 257 of the 1209 items sit in families seen in development (78.7 % of the items are held-out ("fresh") family items, the others sit in six seen families), so the claim is about held-out meshes and not about unseen foods; the development dry run on 21 scenes (median errors of 13.31 % and 10.00 %) is, in the document's words, not compared with these numbers one to one.

**Sources:** `docs/CONFIRM_PREREG.md` (`c84cc05f`) sections 2, 4, 7 and appendix B; `docs/CONFIRM_RESULTS.md` (`00af5dab`) summary and sections 1, 3, 4, 5, 6.1, 6.2, 8; `docs/CONFIRM_ANATOMY.md` (`7d74837c`) table 1; `results/confirm/main/summary.json` (`8e9187b6`); `results/confirm/main/summary.md` (`8e9187b6`); `results/confirm/variants/variants.json` (`8dcc0932`).

### 1.5 T-V5: the pose ladder and the error budget

**Question.** With perfect names and perfect masks, where does the volume error of the shipped geometry stage come from: the camera poses, the depth noise, or the way a volume is formed from the surface?

**Design.** Two development studies on the same development scenes (true masks, oracle names, learned correction off; plates and bowls), both at the standard capture [T0] (24 frames): the surface-bias study's rows are the stock-capture rows that the low-ring study uses as its cross-check (`docs/LOW_RING.md`), and its plate rows (13.6, 10.3 and 5.6 % at the three rungs, `docs/SURFACE_BIAS.md`) equal the standard-capture medians of the low-ring study (section 3.1, which gives the ladder at both captures on the 21 plates). The ladder gives the stage inputs of increasing quality: the scan's own poses and depth with the shipped in-run pose refinement (rung B), the ground-truth poses (rung P), and ground-truth poses with noise-free depth and a forced carve (rung NP). The budget splits the volume error of every item exactly into components (support height, top, side, hidden underside, contamination, shell, and the hidden-volume subtraction the pipeline applies) on the pipeline's own carve grid, against a solid rebuilt from the generator's ground-truth surface samples. The design, five predictions and the fix arms of the budget study were written before any item was scored.

**Result.** Table T-V5a: the strict median error is 16.6 [12.6, 22.6] % with shipped poses, 10.9 [9.2, 16.7] % with true poses and 7.1 [5.3, 9.3] % with true poses and clean depth; the signed median falls from +12.0 [+5.2, +18.8] % to +9.6 [+5.1, +16.6] % and +3.0 [-0.6, +8.5] %. In the oracle-labels study (25 scenes with SAM masks, 79 items) the per-item strict median error is 15.0 [11.0, 23.3] %, the per-scan total 10.0 [5.0, 19.9] %; replacing the SAM masks by ground-truth instance masks changes nothing (+0.7 [-4.5, 2.8] points), and noise-free depth together with true poses changes the median error by -7.6 [-15.8, -2.9] points (to 7.4 %) while either alone does not (poses -4.1 [-11.5, 1.3], depth +4.8 [-7.8, 11.1]). Setting the total of the contact component to the truth brings the median to 3.1 %, setting only the split between touching items to the truth leaves 11.9 %: the total, not the split, is the large term. Table T-V5b: at rung B the largest components are the hidden underside (7.5 [5.9, 10.3] % of the true volume), contamination by far pixels (5.1 [3.0, 8.8] %) and the side (3.2 [0.8, 4.9] %), partly cancelled by the pipeline's own hidden-volume subtraction (-8.8 [-11.3, -6.4] %); by group, surface +9.5 [4.0, 14.6] %, hidden -0.2 [-3.3, 1.7] %, contamination +5.1 [3.3, 8.2] %. Table T-V5c: going to true poses shrinks the surface group by 4.2 [-15.0, -1.3] points and the clean depth then removes about 1 point each from surface, hidden and contamination. Of the five predictions two were confirmed (the hidden term flips sign with convexity at rung NP; pose jitter moves top and side, not support), one partly, one half wrong and one wrong as stated (the side term is not the main source of the small-item bias at rung B).

<!-- block: volume_t5 -->
**T-V5a. The pose ladder at the standard capture [T0]: volume error with shipped poses, true poses, and true poses with clean depth (development)**

| rung | what is true | items | scenes | strict median error, % [95 % interval] | signed median, % [95 % interval] | signed total, mL [95 % interval] |
|---|---|---:|---:|---:|---:|---:|
| shipped poses [rung B] | the scan's exported poses with the shipped in-run pose refinement, the scan's own depth | 121 | 40 | 16.6 [12.6, 22.6] | +12.0 [+5.2, +18.8] | +5.05 [+2.20, +7.12] |
| true poses [rung P] | ground-truth poses, pose refinement off, the scan's own depth | 122 | 40 | 10.9 [9.2, 16.7] | +9.6 [+5.1, +16.6] | +3.75 [+1.37, +7.45] |
| true poses and clean depth [rung NP] | ground-truth poses and noise-free depth, carve forced | 122 | 40 | 7.1 [5.3, 9.3] | +3.0 [-0.6, +8.5] | +1.31 [-0.30, +3.76] |

Development scenes (40 scenes of the development set) as scanned, the standard capture [T0] (24 frames), true masks, oracle names, learned correction off; median over items with the 95 % percentile bootstrap with plates (scenes) as clusters, B = 10 000 interval. Strict error counts a missed item as 100 %; signed total = pipeline volume minus true volume in mL, median over items. The items include bowls (55 of the 121 items at rung B) as well as plates (66).

Source files: `results/surfbias/dev/budget.json` (commit `8bb04ca7`).

**T-V5b. The error budget at rung B, standard capture [T0]: where the volume error of the shipped geometry stage comes from (development)**

| component | meaning | median, mL [95 % interval] | median, % of true volume [95 % interval] | mean, % of true volume | share of items above 0 |
|---|---|---:|---:|---:|---:|
| support | error of the support surface height (dish or plane height) | -0.02 [-0.18, +0.26] | 0.0 [-0.5, +0.6] | -0.4 | 0.43 |
| top | visible, up-facing surface: carve margin, depth noise, fusion fattening | -0.22 [-1.00, +0.38] | -0.7 [-2.0, +0.8] | +0.5 | 0.45 |
| side | visible, sideways-facing surface: lateral extent, mask edge | +1.16 [+0.23, +1.90] | +3.2 [+0.8, +4.9] | +3.3 | 0.67 |
| bottom_vis | visible, down-facing surface (overhangs a low camera sees) | +0.59 [+0.39, +0.75] | +1.6 [+1.0, +2.1] | +2.1 | 0.85 |
| hidden | hidden underside and occluded sides left in the hull | +3.32 [+2.25, +4.31] | +7.5 [+5.9, +10.3] | +9.9 | 0.92 |
| neighbour | volume that belongs to a touching neighbour | +0.01 [0.00, +0.06] | 0.0 [0.0, +0.1] | +1.0 | 0.59 |
| far | pipeline volume with no true surface within 4 mm (flying pixels, mask contamination) | +2.54 [+1.29, +3.91] | +5.1 [+3.0, +8.8] | +11.0 | 0.99 |
| deep | carved too deep | 0.00 [0.00, 0.00] | 0.0 [0.0, 0.0] | -0.6 | 0.00 |
| shell | derived shell correction | +1.29 [+0.31, +1.89] | +2.8 [+1.1, +4.3] | +3.6 | 0.69 |
| mesh_closing | mesh closing | 0.00 [0.00, 0.00] | 0.0 [0.0, 0.0] | -6.0 | 0.00 |
| hidden_model | the hidden-volume subtraction the pipeline applies (negative) | -3.76 [-5.04, -2.50] | -8.8 [-11.3, -6.4] | -10.9 | 0.00 |
| residual | truth discretisation and clamps | 0.00 [-0.01, +0.01] | 0.0 [0.0, 0.0] | -0.1 | 0.47 |
| TOTAL | pipeline volume minus true volume | +5.05 [+2.20, +7.12] | +12.0 [+5.2, +18.8] | n/a | n/a |
| surface (top, side, bottom_vis, shell) | component group | n/a | +9.5 [+4.0, +14.6] | n/a | n/a |
| hidden (hidden, hidden_model) | component group | n/a | -0.2 [-3.3, +1.7] | n/a | n/a |
| contamination (far, neighbour, deep) | component group | n/a | +5.1 [+3.3, +8.2] | n/a | n/a |
| support | component group | n/a | 0.0 [-0.5, +0.6] | n/a | n/a |
| mesh_closing and residual | component group | n/a | -0.2 [-0.8, -0.1] | n/a | n/a |

Rung B (shipped poses), standard capture [T0], 121 items in 40 development scenes, true masks, oracle names, learned correction off. The components add up exactly, per item, to the volume error (the decomposition is exact on the pipeline's own carve grid, checked per item); the table gives the median of each component over items, so medians do not add to the median of the total. Positive = the pipeline has volume the truth lacks. Intervals: 95 % percentile bootstrap with plates (scenes) as clusters, B = 10 000. At rung B the support / top / side split inherits the registration uncertainty of the pose alignment used to place the truth.

Source files: `results/surfbias/dev/budget.json` (commit `8bb04ca7`).

**T-V5c. Paired change of the error budget along the pose ladder, standard capture [T0] (development)**

| component group | shipped to true poses, change in % of true volume [95 % interval] | true poses to true poses and clean depth, change [95 % interval] |
|---|---:|---:|
| surface (top, side, bottom_vis, shell) | -4.2 [-15.0, -1.3] | -1.2 [-2.9, +0.1] |
| hidden (hidden, hidden_model) | +1.6 [+0.7, +6.8] | -1.1 [-1.8, -0.8] |
| contamination (far, neighbour, deep) | -0.8 [-2.0, -0.2] | -1.4 [-2.2, -0.7] |
| support | +0.2 [0.0, +0.9] | 0.0 [0.0, +0.1] |
| mesh_closing and residual | +0.4 [+0.1, +1.1] | 0.0 [-0.1, +0.1] |
| total (signed volume error) | +1.2 [-0.8, +3.6] | -5.0 [-6.9, -1.1] |

Paired change of each component group when the poses become true (rung B to P, 121 items) and then the depth noise-free (rung P to NP, same scenes); median over items of the change in percent of the true volume, 95 % percentile bootstrap with plates (scenes) as clusters, B = 10 000 interval. Negative = the group shrinks.

Source files: `results/surfbias/dev/budget.json` (commit `8bb04ca7`).
<!-- end: volume_t5 -->

**Label.** Development (both documents say DEV): small samples, no held-out data; the predictions were declared beforehand but the scenes were looked at by earlier studies.

**What it means and what limits it.** The oracle-labels study concludes that nothing near the 10 % target is reached without fixing poses and depth noise together, and that perfect sensing gives a per-item median of 7.1 to 7.4 %. Its limits: 79 items in 25 scenes (SAM arms) and 122 in 40 (ground-truth arms; table T-V5a counts 121 items at shipped poses and 122 at true poses, because one item is not scored at the shipped-poses rung after a merge of two ground-truth items, `docs/SURFACE_BIAS.md`), many intervals span 10 points, the held-out scenes were not run, the oracle algebra is arithmetic on the pipeline's estimates and not a partition inside the pipeline, the learned correction was trained on older renders and is neutral on average here, and the per-scan total of 10.0 % is not a claim that an end-to-end calorie target is met. The budget study did not run its held-out check or its robustness check on the other recipe and the second sensor model for lack of local scenes; at rung B the support, top and side split inherits the registration uncertainty of the alignment that places the truth. A scoring bug (plane-path rows scored on the corrected volume when a learned correction is on) was found and audited: no run that used the code had a correction on, so no published number changed.

**Sources:** `docs/VOLUME_ORACLE_LABELS.md` (`42046ca8`); `docs/SURFACE_BIAS.md` (`c7689426`); `results/surfbias/dev/budget.json` (`8bb04ca7`); `results/surfbias/dev/budget.md` (`8bb04ca7`); `docs/LOW_RING.md` (`290a220f`); sections 0, 2 and 9 of the first document, 0.2, 2, 3, 6 and 8 of the second.

### 1.6 T-V6: the single-food benchmark

**Question.** On single foods alone on a plate, where nothing else can disturb the volume stage, how large is the volume error of the shipped gate, of space carving, of plane closing and of the blend, and can any setting reach the 5 % target?

**Design.** A set of simulated scans of single foods (every scanned object of a category that is easy to identify, alone on a plate, one scene per object) was declared before any scan of it existed (`docs/MF3D_SINGLE.md` section 0). Each scene is captured three ways from the same settled scene, the standard capture (24 frames), the low-ring capture (32 frames) and a complete-coverage capture (64 frames), under the iPhone LiDAR model and the second sensor model; the truth is the generator's own volume. The categories are split into development categories and held-out categories (28 objects in 11 categories). The volume-dial track declared its rules before reading any single-food volume, ran round 1 (reference arms), round 2a (constants, blends and size rules on the development scenes; it chooses nothing) and round 2b (silhouette-vote carving), then froze its arms, populations and statements (amendment A7) before the held-out categories were scored once. The score of an arm is the larger of the two sensor models' median errors; intervals have food categories as clusters. The rounds used 46 development scenes in 21 categories; five development scenes were added after the freeze, and the pipeline benchmark of the set uses 51 scenes in 22 categories.

**Result.** Development, table T-V6a (46 scenes): at the standard capture the shipped gate scores 16.1 [10.9, 22.7] % and plane closing 7.7 [4.1, 12.1] %, a paired difference of -8.4 [-12.1, -3.5] points; the blend with weight 0.75, the owner's choice, scores 7.0 [4.9, 14.8] % in-sample and 8.5 [5.1, 14.8] % under leave-one-category-out. At the low-ring capture the gate scores 13.2 [8.9, 21.7] % against 7.7 [6.0, 12.0] % for plane closing (-5.5 [-12.0, -0.7]); at the complete-coverage capture 10.7 [7.9, 16.9] % against 9.5 [7.9, 14.1] % (-1.2 [-6.8, +5.1], the interval includes 0). No configuration reaches the 5 % target: the lowest in-sample scores are 6.8 [5.4, 15.6] % for all items and 5.6 [3.8, 10.0] % for items of 20 mL and above, the lowest leave-one-category-out scores 7.3 [5.2, 11.6] % and 5.9 [3.1, 11.2] %, and no configuration is below plain plane closing outside the noise. Silhouette-vote carving (round 2b) does not beat plane closing with an interval that excludes zero at any capture: at the standard capture 13.5 [10.0, 20.9] % against 7.7 [4.1, 12.1] % (+5.8 [1.1, 11.9], worse), and 0 of 72 paired intervals lie below 0 against 26 above. On the four real cells plane closing and every blend fail the real-cell guard (no cell worse than the shipped gate by more than 2 points), the worst excess being 10.9 points (plane closing), 8.3 (blend, weight 0.75) and 5.6 (blend, weight 0.5), and the two real scans point in opposite directions. Table T-V6b (51 scenes in 22 categories, the pipeline as it runs): median error 16.7 [10.9, 23.6] % for the shipped pipeline, 12.8 [8.4, 17.7] % with the low-ring capture only and 12.6 [8.1, 14.9] % for frozen configuration 1.

**Held-out event, as the volume-dial document reports it** (not generated here; the held-out result files are not read by this kit). The 28 held-out objects were scored once at the standard capture with the frozen arms: the blend scores 10.2 [6.7, 20.3] % with true masks over all items and 7.5 [6.7, 17.9] % for 20 mL and above (24 items in 10 categories), with the pipeline's masks 9.3 [7.1, 19.6] % and 8.0 [7.0, 18.9] %; the shipped gate scores 17.1 [8.9, 30.1] % and 16.6 [7.4, 25.8] % with true masks. The registered statements: the target is not met in any of the four rows; "the blend is better than the shipped gate" does not hold with true masks (blend minus gate -6.8 [-10.3, +0.1] points over all items, -9.1 [-10.3, +1.0] for 20 mL and above) and holds with the pipeline's masks over all items only (-6.7 [-10.3, -0.1]); no statement of blend against plane closing (+0.2 [-3.4, +3.7]). The all-items rows are one borderline case: the exact bootstrap probability that the difference is at or above 0 is 0.02513 with true masks and 0.02501 with the pipeline's masks, against the tail of 0.025.

<!-- block: volume_t6 -->
**T-V6a. Single-food benchmark, development categories: shipped gate, space carving, plane closing and the blend (development)**

| population | capture | estimator | items / categories | score, in-sample, % [95 % interval] | score, leave-one-category-out, % [95 % interval] | difference to the shipped gate, points [95 % interval] | signed median, iPhone / second sensor model, % |
|---|---|---|---:|---:|---:|---:|---:|
| all items | standard capture [T0] | shipped gate | 46 / 21 | 16.1 [10.9, 22.7] | 16.1 [10.9, 22.7] | 0 | +12.7 / +10.5 |
| all items | standard capture [T0] | space carving | 46 / 21 | 16.5 [10.9, 23.5] | 16.5 [10.9, 23.5] | +0.4 [0.0, +4.0] | +12.9 / +10.7 |
| all items | standard capture [T0] | plane closing | 46 / 21 | 7.7 [4.1, 12.1] | 7.7 [4.1, 12.1] | -8.4 [-12.1, -3.5] | +0.7 / -0.1 |
| all items | standard capture [T0] | the blend (weight 0.75, [C1]) | 46 / 21 | 7.0 [4.9, 14.8] | 8.5 [5.1, 14.8] | -7.6 [-10.9, -2.4] | +3.6 / +2.3 |
| all items | low-ring capture [T2] | shipped gate | 46 / 21 | 13.2 [8.9, 21.7] | 13.2 [8.9, 21.7] | 0 | +4.5 / -3.6 |
| all items | low-ring capture [T2] | space carving | 46 / 21 | 13.6 [9.6, 21.7] | 13.6 [9.6, 21.7] | +0.4 [0.0, +3.9] | +4.5 / -3.6 |
| all items | low-ring capture [T2] | plane closing | 46 / 21 | 7.7 [6.0, 12.0] | 7.7 [6.0, 12.0] | -5.5 [-12.0, -0.7] | -0.6 / -3.0 |
| all items | complete-coverage capture [T6] | shipped gate | 46 / 21 | 10.7 [7.9, 16.9] | 10.7 [7.9, 16.9] | 0 | -0.1 / -1.2 |
| all items | complete-coverage capture [T6] | space carving | 46 / 21 | 15.3 [10.2, 21.1] | 15.3 [10.2, 21.1] | +4.6 [-0.4, +10.4] | +4.2 / +5.0 |
| all items | complete-coverage capture [T6] | plane closing | 46 / 21 | 9.5 [7.9, 14.1] | 9.5 [7.9, 14.1] | -1.2 [-6.8, +5.1] | -4.8 / -3.3 |
| 20 mL and above | standard capture [T0] | shipped gate | 37 / 18 | 12.9 [10.5, 19.1] | 12.9 [10.5, 19.1] | 0 | +12.9 / +11.3 |
| 20 mL and above | standard capture [T0] | space carving | 37 / 18 | 15.9 [10.9, 20.3] | 15.9 [10.9, 20.3] | +2.9 [0.0, +4.1] | +15.9 / +11.8 |
| 20 mL and above | standard capture [T0] | plane closing | 37 / 18 | 5.9 [3.1, 11.2] | 5.9 [3.1, 11.2] | -7.0 [-12.8, -3.6] | +0.7 / +0.5 |
| 20 mL and above | low-ring capture [T2] | shipped gate | 37 / 18 | 11.3 [8.3, 13.6] | 11.3 [8.3, 13.6] | 0 | +4.7 / +2.3 |
| 20 mL and above | low-ring capture [T2] | space carving | 37 / 18 | 11.8 [8.4, 13.7] | 11.8 [8.4, 13.7] | +0.5 [0.0, +2.4] | +4.7 / +2.9 |
| 20 mL and above | low-ring capture [T2] | plane closing | 37 / 18 | 6.9 [5.2, 12.0] | 6.9 [5.2, 12.0] | -4.4 [-7.1, +0.9] | -0.6 / -2.9 |
| 20 mL and above | complete-coverage capture [T6] | shipped gate | 37 / 18 | 9.8 [5.8, 16.9] | 9.8 [5.8, 16.9] | 0 | +1.2 / +1.5 |
| 20 mL and above | complete-coverage capture [T6] | space carving | 37 / 18 | 12.7 [9.8, 19.3] | 12.7 [9.8, 19.3] | +2.9 [0.0, +9.7] | +4.7 / +5.4 |
| 20 mL and above | complete-coverage capture [T6] | plane closing | 37 / 18 | 8.8 [7.0, 14.6] | 8.8 [7.0, 14.6] | -1.0 [-6.4, +6.3] | -6.1 / -3.4 |

Single food items alone on a plate, simulated scans, development categories only (46 scenes in 21 categories; 37 scenes in 18 categories for 20 mL and above), true masks, shipped poses with the shipped in-run refinement (rung B). Score = the larger of the two sensor models' median errors, in percent; interval = percentile interval of the per-replicate larger median, 95 % percentile bootstrap with food categories as clusters, B = 10 000. In-sample = no fitting involved or the best setting of the family chosen on the same scenes; leave-one-category-out = every category predicted from a setting chosen on the other categories. Difference to the shipped gate: paired, leave-one-category-out, points (negative = better than the gate). Signed median, iPhone model / second sensor model, in percent. The blend is the arm the owner chose after this round (weight 0.75 from a grid of weights); the other families of the round are not shown here (they were not below plane closing outside the noise).

Source files: `results/voldial/round2a/tables/ranked_all.csv` (commit `ad512479`).

**T-V6b. Single-food benchmark, development categories: the pipeline as it runs, per arm (development; benchmark report, nothing tuned or selected)**

| arm | capture | segmentation and naming | items / categories | median error, % [95 % interval] | signed median, found items, % [95 % interval] | items within 10 %, % | 90th percentile error, % | extras per scene |
|---|---|---|---:|---:|---:|---:|---:|---:|
| shipped pipeline [BASE] | standard | shipped segmentation and naming | 51 / 22 | 16.7 [10.9, 23.6] | +12.7 [+9.3, +18.8] | 27 | 47.5 | 0.12 |
| capture only [CAP] | low-ring | shipped segmentation and naming | 51 / 22 | 12.8 [8.4, 17.7] | +4.5 [-4.8, +11.2] | 41 | 37.6 | 0.20 |
| package only [SEG] | standard | improved segmentation and naming package [P8a + A1 + A5] | 51 / 22 | 16.7 [11.2, 23.6] | +14.6 [+10.2, +19.3] | 25 | 47.5 | 0.10 |
| frozen configuration 1 [FROZEN1] | low-ring | improved segmentation and naming package [P8a + A1 + A5] | 51 / 22 | 12.6 [8.1, 14.9] | +4.5 [-4.3, +11.2] | 45 | 37.6 | 0.14 |
| package with the shipped namer [NAM8] | low-ring | improved segmentation, names of the shipped 8B namer | 51 / 22 | 12.6 [8.1, 14.9] | +4.5 [-4.3, +11.2] | 45 | 37.6 | 0.16 |
| ground-truth masks and names, standard capture [GTM_T0] | standard | ground-truth masks and names | 51 / 22 | 16.3 [10.9, 22.7] | +12.9 [+10.2, +19.1] | 27 | 46.6 | 0.00 |
| ground-truth masks and names, low-ring capture [GTM_T2] | low-ring | ground-truth masks and names | 51 / 22 | 9.8 [6.9, 15.6] | +4.7 [+1.8, +13.5] | 51 | 30.8 | 0.00 |
| oracle names, standard capture [ORN_T0] | standard | improved segmentation, oracle names | 51 / 22 | 16.7 [11.2, 23.6] | +14.6 [+10.2, +19.3] | 25 | 47.5 | 0.10 |
| oracle names, low-ring capture [ORN_T2] | low-ring | improved segmentation, oracle names | 51 / 22 | 12.6 [8.1, 14.9] | +4.5 [-4.3, +11.2] | 45 | 37.6 | 0.14 |

The single-food set on the development categories: 51 scenes, one scored item each, in 22 development categories (six categories have one scene), iPhone LiDAR model, strict error. The nine arms are those of the first sealed test (the pipeline as it runs: shipped, capture only, package only, frozen configuration 1, shipped-namer chain; diagnostic arms with true masks and names or oracle names). Interval: 95 % percentile bootstrap with food categories as clusters, B = 10 000. The study calls this a benchmark report on development-exposed assets: nothing was tuned or selected on it. The hypothesis labels the scorer prints for this set are the mechanical output of rules written for another set and are not reported here.

Source files: `results/mf3d/arms/cat/summary.json` (commit `c5c3eea1`).

**T-V6c. Single-food benchmark, development categories: paired volume contrasts between the arms (development)**

| contrast [registered id] | meaning | kind in the first sealed test | difference of median errors, points [95 % interval] | unadjusted p | items improved, % | items worse, % |
|---|---|---|---:|---:|---:|---:|
| 1 [C1] | frozen configuration minus shipped pipeline (the full effect; H1) | registered | -4.12 [-10.22, +0.57] | 0.0752 | 66.7 | 33.3 |
| 2 [C2] | capture only minus shipped pipeline (capture effect, shipped segmentation and naming) | registered | -3.94 [-9.56, +1.48] | 0.1426 | 62.7 | 37.3 |
| 3 [C3] | package only minus shipped pipeline (segmentation and naming, standard capture) | registered | 0.00 [-2.73, +3.16] | 1.0000 | 2.0 | 2.0 |
| 4 [C4] | frozen configuration minus capture only (package effect at the low-ring capture) | exploratory | -0.18 [-3.86, 0.00] | 0.3946 | 3.9 | 7.8 |
| 5 [C5] | frozen configuration minus package only (capture effect with the new package) | exploratory | -4.12 [-10.06, -0.18] | 0.0376 | 68.6 | 31.4 |
| 6 [C6] | ground-truth masks, low-ring minus standard capture (H2) | registered | -6.47 [-10.04, -1.44] | 0.0078 | 76.5 | 23.5 |
| 7 [C7] | frozen configuration minus the same chain with the shipped namer (H4) | registered | 0.00 [0.00, 0.00] | 1.0000 | 2.0 | 0.0 |
| 8 [C8] | interaction: (frozen configuration - package only) - (capture only - shipped pipeline) | exploratory | -0.18 [-4.57, +1.50] | n/a | n/a | n/a |
| 9 [C9] | shipped namer chain minus shipped pipeline | exploratory | -4.12 [-10.22, +0.57] | 0.0752 | 66.7 | 33.3 |

Paired differences of the median volume error (points; negative = better), same scenes and items, 95 % percentile bootstrap with food categories as clusters, B = 10 000. Unadjusted p-values are floored at 2 / (B + 1) = 0.0002. Share improved / worse = share of items whose error is lower / higher in the first-named arm. Nothing was registered on this set: the kind column is the status the contrast has in the first sealed test; the hypothesis labels the scorer prints here are not reported.

Source files: `results/mf3d/arms/cat/summary.json` (commit `c5c3eea1`).
<!-- end: volume_t6 -->

**Label.** Development for tables T-V6a to T-V6c and for the rounds of the volume-dial track (nothing was tuned on the benchmark of T-V6b, which the document calls a benchmark report on development-exposed assets). The held-out event (28 objects, 11 categories) is a sealed test (held-out, first use, not hash-sealed): one scoring on 2026-12-05 of arms frozen beforehand in a committed amendment, and no earlier scoring of these single-food scenes is recorded (the development benchmark of the set covers the development categories only, and the SAM 3D study that used the objects again came later, section 4.1). The document stresses that "held-out" means held out at the level of food categories and of the track's choices, not unseen assets: 27 of the 28 held-out objects are listed in the mesh-exposure file, and 18 of those 27 were used as an item in at least one of the three earlier plate sets.

**What it means and what limits it.** The document states that the held-out scoring can confirm, on categories never used for a choice, the size of each arm's error and its difference to the shipped gate under the simulator's capture and noise model, and that it cannot show which estimator is right on real food (that is the question of the weighed session, which was designed and not held, section 5). Limits: simulated scans only; small samples (28 held-out objects, six development categories with one scene); the truth of the real cells is a weighed mass over a handbook density, not a measured volume; the constants of the shared pipeline were fitted on development data of the same generator; every held-out row has been read, so an arm chosen afterwards is not tested by these rows.

**Sources:** `docs/MF3D_SINGLE.md` (`6e9b4dc3`); `docs/VOL_DIAL.md` (`18e56698`); `docs/VOL_DIAL_R2A.md` (`d1642849`); `docs/VOL_DIAL_F7.md` (`4e976bf1`); `results/voldial/round2a/tables/ranked_all.csv` (`ad512479`); `results/mf3d/arms/cat/summary.json` (`c5c3eea1`); sections 0 and 3 of the first, 0, 5.1, 5.4, 5.6 and 5.8 of the second, 1 of the third and 2 of the fourth.

## 2. Estimator studies

Each subsection has the shape Question, Design, Result, Label, What it means and what limits it, Sources. Numbers are quoted from the study's documents and result files; the headline tables that belong to a study are in section 1.

### 2.1 The volume dial and the blend's weights

**Question.** Can the volume stage be improved, on single foods, by changing the constants of the shipped gate, adding a size rule, blending plane closing with carving, using a second scan, or adding silhouette votes to the carve, and what weight should the blend have?

**Design.** The volume-dial track (single foods alone on a plate, development categories only, simulated scans; the set is described in section 1.6). Before any single-food volume was read it declared its families (the hidden-volume and shell scales of the shipped gate, the carve margin and vote fraction, size rules, blends of plane closing and carving over a grid of weights, two-scan blends, silhouette-vote carving), a selection rule and four guards: G1 and G2 on leave-one-category-out predictions, G3 on the four real cells (no real cell worse than the shipped gate by more than 2 points of error against the weighed truth) and G4 on the validation plates. Rounds 2a and 2b computed every setting of every family and ranked them; both documents state that they choose nothing. The freeze was a separate decision (amendment A7), in which the owner chose the blend with weight 0.75.

**Result.** No configuration reaches the 5 % target: none of the 3600 configuration rows has an in-sample score of 5 or below, the lowest in-sample scores are 6.8 [5.4, 15.6] % for all items and 5.6 [3.8, 10.0] % for 20 mL and above, and the lowest leave-one-category-out scores are 7.3 [5.2, 11.6] % (a two-scan blend of plane closing at the standard capture with the shipped gate at the complete-coverage capture, weight 0.5) and 5.9 [3.1, 11.2] % (plain plane closing at the standard capture; the interval of the last includes 5, its point estimate does not reach it). Plain plane closing against the shipped gate with the pipeline's own masks, all items: -10.3 [-14.3, -3.2] points at the standard capture, -6.1 [-16.7, -1.7] at the low-ring capture and -6.5 [-14.1, +4.2] at the complete-coverage capture. In neither ranked list does a paired interval to plain plane closing lie below 0. Several constants sit at the edge of their grid; the one look beyond (a wider grid of hidden and shell scales) moves the in-sample score of the shipped gate from 11.8 to 8.5, still above plain plane closing (7.7). On the leave-one-category-out predictions only four complete-coverage rows pass both G1 and G2 for all items (the shipped gate, the carve-margin family at its stock set, size rule P3 with tau 15, size rule P5 with h 20), and plain plane closing fails G2 at all three captures and G3. On the four real cells plane closing and every blend fail G3, the worst excess of a real cell over the shipped gate being 10.9 points (plane closing), 8.3 (blend, weight 0.75) and 5.6 (blend, weight 0.5) against the limit of 2 points, and the two real scans point in opposite directions. The whole selection procedure falls back to the shipped gate in 20 of 21 folds at the standard capture when G1 and G2 are required (16.1 [10.7, 22.7] %); without the guards its score is 8.5 [5.1, 14.8] % at the standard capture, 9.9 [6.4, 12.5] % at the low-ring capture and 11.5 [9.3, 16.1] % at the complete-coverage capture, none below plain plane closing outside the noise. Lowering the carve margin factor raises the second sensor model's median (low-ring capture: 13.2, 15.0, 17.4, 19.8 for the factors 1, 0.75, 0.5, 0.25); seven carves removed the whole item (volume 0, error 100 %). With the pipeline's masks plane closing scores 7.9 [3.8, 13.4] % at the standard capture, 8.4 [7.1, 14.3] % at the low-ring capture and 13.5 [8.7, 18.3] % at the complete-coverage capture. Silhouette-vote carving (round 2b) does not beat plane closing at any capture (section 1.6); the best of its numbers are blends that are plane closing with a small correction (same-scan blend at the standard capture 6.7 [4.2, 13.5] % against 7.7 %, difference -1.0 [-2.9, +2.6]), the only scores below 5 % of the round are at true poses and clean depth (4.4 [2.4, 11.7] % for the deep-hull variant at the complete-coverage capture), and the hull's interval excludes zero in its favour only for convex objects at true poses (10 of the 36 convex-class rows, none at the shipped poses; a post hoc subgroup).

**Label.** Development: development categories only, no held-out object read in these rounds (the held-out event is in section 1.6).

**What it means and what limits it.** The study's own reading: nothing is chosen, and no setting is below plain plane closing outside the noise. Statistical power: 46 items in 21 categories (37 in 18 for 20 mL and above), one to a few items per category, so differences of a few points are not resolved; G3 rests on four real cells of two weighed scans (truth = mass over a handbook density); G1 is evaluated on predictions for 46 items and G2 on category medians of one to three items (amendment A7 gives that as the reason for overriding G2). A constant tuned here is a simulator-fitted constant until a real weighed session confirms it. For the silhouette votes: raw volumes only, the pose-error compensation seen at the shipped poses is a property of the simulated pose noise, and the grid does not bracket the optimum (8 of 12 picks sit at the first dilation level).

**Sources:** `docs/VOL_DIAL.md` (`18e56698`); `docs/VOL_DIAL_R2A.md` (`d1642849`); `docs/VOL_DIAL_F7.md` (`4e976bf1`); `results/voldial/round2a/tables/ranked_all.csv` (`ad512479`); sections 0.6, 0.7 and A7 of the first, 1 and 8 of the second, 2 and 12 of the third.

### 2.2 The size policy

**Question.** The shipped gate chooses carving or plane closing once per plate; can a policy that uses no label and chooses or blends the two estimators per item, by the item's size or height, beat the shipped gate on plates?

**Design.** Declared before any dual-estimator row of the plate sets was produced (section 0 of the study was committed together with the list of held-out families): seven policies, P0 the shipped gate (reference), P1 plane closing always, P2 one global log-bias, P3 a size switch (plane closing below a threshold of the forced-carve volume), P4 a smooth blend with a size-dependent weight, P5 a height switch, P6 P4 plus a global log-bias. Fitted by leave-one-family-out over the decision rows (the first sealed set outside the held-out families plus the train development plates), scored on the low-ring capture as the larger of the two sensor models' median errors, with a selection rule and four guards (items of 80 mL and above, the validation plates, the four real cells, the signed bias); a selected policy that broke a guard was removed and the rule applied again.

**Result.** The decision record reads "the stock gate stays" and "candidate: none". The rule examined P1 (score 12.70), P6 (12.50), P3 (14.20), P5 (14.66), P2 (15.36) and P4 (15.45) in that order; each broke at least one guard (P1: real cells and signed bias; P6: validation plates and real cells; P3 and P5: signed bias; P2: large items, validation plates and real cells; P4: real cells and signed bias), and after the last removal the rule returned the shipped gate, whose score is 16.90. The held-out families were scored once afterwards for the shipped gate and the global log-bias only, since no candidate existed.

**Label.** Development: the plate sets had been looked at, and the first sealed set by an exploratory note, so nothing is a confirmation.

**What it means and what limits it.** The study's own reading: no candidate; a rule that survived would be a candidate for a later frozen configuration, to be confirmed once on a new sealed set and checked on real small foods in a weighed session. Limits stated beforehand: simulated scans with true masks and oracle names; real evidence is four cells of two weighed scans; the fit has few thin items outside the held-out families. The later study of section 1.1 states two departures from this study's guards, written before its numbers existed: its bias condition asks that the blend be no more biased than the shipped gate instead of within a fixed bound (the fixed bound rejected plane closing although the gate itself is further from 0 on the same rows), and the real-cell guard is not a condition (it is stated as a limit instead).

**Sources:** `docs/SIZE_POLICY.md` (`a1b748fc`); `results/sizepolicy/decision.txt` (`96ec332d`); `docs/FULL_PLATES.md` (`e6ea0968`); sections 0.1, 0.5, 0.11 and 3.1 of the first, 0.6 of the third.

### 2.3 Full plates, stage 1: read-outs without a decision

**Question.** Besides the decision of section 1.1, where does the blend gain and lose against the shipped gate and plane closing on full plates, how far do the estimates move between repeat scans, and is the over-estimate of small items a layer of constant thickness or a factor?

**Design.** The same rows and arms as section 1.1; the read-outs were declared as read-outs (by size band, gate path and neighbours, per-plate totals, standard against low-ring capture, the validation and older plates, the repeat captures of the validation plates, and the equivalent thickness of the error of each carve and plane volume in mm, per size band and sensor model); nothing is decided by them.

**Result.** Score of the blend minus score of plane closing alone: +1.40 [-0.58, +2.58] points under family clusters and +1.40 [+0.42, +2.27] under scene clusters, the lower score being plane closing's (12.70 against the blend's 14.10). Repeat captures, median largest log-ratio between two captures of the same item: shipped gate 0.0817, space carving 0.0770, plane closing 0.0342, the blend 0.0408. Equivalent thickness: the reading by the declared rule is that space carving carries a layer of about constant thickness (2.1 to 3.1 mm per size band under the iPhone model; "about constant" is read with a ratio limit of 1.5 between the largest and the smallest band value, which the study's worker chose, the declaration giving no number) while its relative error falls from about +157 % below 10 mL to about +10 % at 80 mL and above; for plane closing neither reading applies (it carries the same layer on the smallest items, 2.95 mm, and loses volume on the large ones, -1.59 mm). With the per-plate totals over all items of a plate rather than the decision items, the medians are lower for every arm (first sealed set: gate 17.14 against 15.12, plane closing 11.95 against 8.81, blend 12.53 against 9.35).

**Label.** Read-outs of a development stage (no decision, no label beyond development); the independent re-derivation of the stage (18800 of 18800 numbers equal, verdict reproduced) is in section 1.1.

**What it means and what limits it.** The declaration of stage 3 reads the stage-1 result as: the forced carve's error is an added layer and not a factor; what came of that reading is in the next two subsections. The limits are those of section 1.1.

**Sources:** `docs/FULL_PLATES.md` (`e6ea0968`); `results/fullplates/stage1/TABLES.md` (`fa924a3f`); `results/fullplates/stage1/thickness.csv` (`5203abe6`); `results/fullplates/indep_stage1/report.md` (`76f28737`); sections 0.6, 2, 3, 6A and 7.1.

### 2.4 Full plates, stage 3: the layer correction (no arm)

**Question.** Does removing a layer, estimated without labels from the item's own footprint, beat the best estimators of stage 1 on plates?

**Design.** Declared before any corrected volume of a plate item was computed: a layer of thickness t over the footprint is removed from the carve or plane volume (never more than four fifths of the volume), with t constant (L1), proportional to the scan's noise estimate (L2), combined with a plane-closing volume or a blend (L3 to L5), and three candidates that need the carve boundary area (L6 to L8); one to four numbers fitted by leave-one-family-out on the decision cells, a selection rule, a success condition against plane closing and against a global log-bias fit (P2), and four guards (large items, validation plates, bias, small items). At most three candidates were examined; if none passed the result was to be "no layer arm".

**Result.** The rule returned "No layer arm": three candidates were examined (L3, L4, L5) and none passed; the blend and plane closing stand as stage 1 left them, and no layer arm enters the pre-registration of the second sealed test. The best three tie plane closing on the decision cells (L3 12.44, L4 12.66, L5 12.45 against 12.70 for plane closing; L3 minus plane closing -0.27 [-1.50, +1.08]) and cost on the validation plates (L3 9.41, L4 9.69, L5 10.09 against the blend's 7.55). A layer does help the smallest items (below 10 mL, iPhone model: L1 64.3 and L2 48.2 against 160.2 for plane closing); the constant layer scored 17.55 against 12.70 for plane closing, the noise-scaled layer 15.36. A re-derivation with separate code reproduced the verdict: of 72261 committed numbers 72191 agree to 1e-9, the other 70 come from two places where the text left a reading open, and 19 single alternative readings, each run as a full chain, left the verdict unchanged; one joint reading, two readings given up together that each contradict the words of the declaration, makes one layer arm (L3) pass, so the verdict rests on two independent failures (the success condition against plane closing and the guard on the validation plates). Of the ten expectations written beforehand four held, five failed and one had no case.

**Label.** Development (declared beforehand, scored on plates looked at before; the held-out families were read out for the third time, with L3, the first candidate examined, which was not selected).

**What it means and what limits it.** The study's recorded reading: the layer is two different things. The carve keeps a shell that grows with the scan's noise estimate (section 2.5), and the band below 10 mL of the decision cells is one food, tortilla chips (75 of 88 items), where a layer removes the air under a thin curved sheet, a property of the food that a layer fitted to it gets wrong for every food that lies flat; so no correction computed from the scan alone can serve both, and the name can say what the scan cannot see (the thin-sheet prior, section 7). On the four real cells the carve's layer has a median of 0.38 mm against 2.13 mm for the simulated band of 80 mL and above, but the comparison was not matched for noise level, so those cells neither show the simulated layer nor its absence. Limits: everything except the four real cells is simulated; several fitted numbers sit at an edge of their grid; the fits pool the two sensor models; the older plates share five family units with the decision cells. The limits list of the study's document still says that the stage has not been re-derived by an independent worker; its sections 14 and 15 and the independent report record that it was.

**Sources:** `docs/FULL_PLATES.md` (`e6ea0968`); `results/fullplates/indep_stage3/report.md` (`52140fbe`); sections 7.1, 7.3, 7.5, 10, 13, 14 and 15.

### 2.5 The noise read-out

**Question.** What does the scan's own noise estimate say about the errors of space carving and plane closing, and who are the small items?

**Design.** An exploratory read-out of the rows that stages 1 and 3 had scored (true masks, decision cells, low-ring capture, both sensor models): who the small items are by food family (noise table 1), the error and the equivalent thickness of each estimator by bins of the noise estimate (noise tables 2 and 3b) and of the item's height against the noise (noise table 3), the headroom of choosing the estimator by noise or height (noise table 4), the slope of the carve's layer on the noise estimate (noise table 5), and the two real scans against simulated plates matched on noise alone (noise table 6); these are the tables of the noise study, not the captures T0, T2 and T6 of the other sections. It proposes no arm, rule or parameter.

**Result.** In the decision cells 75 of the 88 items below 10 mL are tortilla chips and every estimator over-estimates them by 145.7 to 186.7 % in the median. The carve's layer grows with the noise estimate (it rises from 1.20 mm to 4.23 mm over the noise bins, and to 5.06 mm with deciles) while plane closing's stays between -0.39 and 1.45 mm; the slope of the carve's layer on the noise estimate is 0.231 to 0.696 mm per mm in the six sets, every interval above 0, and the slopes for plane closing all include 0. Recombining the two estimators by noise or height has little left to give: -0.1 to +0.8 points on the decision cells under the iPhone model (the negative end is worse than the lowest fixed arm), 0.0 to +0.1 under the second sensor model, +0.9 to +1.3 on the validation plates, in sample. On the two real scans the gap between the estimators lies inside the simulated quartiles, while each scan as a whole is shifted in both estimators together (+1.45 and +1.70 mm in the first scan, -1.73 and -2.47 mm in the second, the towel scan).

**Label.** Exploratory, post hoc, not pre-registered (the document's own label): the bins of two tables were chosen by hand after looking at the rows with other bins.

**What it means and what limits it.** The study's recorded reading: the small-item problem of the development families is a thin-sheet problem; the carve's layer follows the margin rule that grows with the noise estimate, which is why the layer scaled by the noise estimate scored better than the constant one and why the gate refuses to carve above 12 mm; the real scans cannot rank the estimators in either direction, but at a given noise level the simulator's carve-minus-plane gap is the size real scans show. The limit of section 1.1 stays: the weighed real foods do not support the blend over the shipped gate, and this read-out adds that they do not speak against it either. Limits: in sample (nothing is fitted on one set and scored on another); most tables have no interval and items of one plate share the noise estimate; two real scans of two foods carry the real-scan table and the sigma of the real cells is assumed to be the same quantity as the simulated one; the held-out families and the older plates were not read.

**Sources:** `docs/FULL_PLATES_NOISE.md` (`44fbf990`); `results/fullplates/noise/t1_small_items.csv` (`6e3544b4`); `results/fullplates/noise/t2_sigma_bins.csv` (`6e3544b4`); `results/fullplates/noise/t5_slopes.csv` (`6e3544b4`); `results/fullplates/noise/t4_headroom.csv` (`6e3544b4`); `results/fullplates/noise/t6_real_shift.csv` (`6e3544b4`); sections 11 and 12.

### 2.6 The volume model, its fitted corrections and why they did not transfer

**Question.** Can a model fitted on simulated scans correct the geometric volume of an item (the learned correction that ships with the pipeline, a refit of it on newly generated scenes, a single global bias, a correction that sees both estimators, extra features from the single-image 3D model), and does such a correction hold on categories it was not fitted on, with the pipeline's own masks, with other sensing and on the two real scans?

**Design.** Four studies in this order, all on simulated scenes, with the stage run with the learned correction off before any correction is applied; each document states its own rule.
* The learned-volume-model study (2026-12-02) compared the geometric volume (M0), the shipped frozen correction [`stack_sam_v2`] (M1), a gradient-boosted quantile regression with extra height-field features (M2), a volume-free model (M3), point networks (M4) and name embeddings (M5) by asset-grouped cross-validation on a pool and by frozen scoring on sets that share no mesh with it (paired scene-clustered bootstrap, 10 000 draws). Its disclosure: the first cross-validation of M0 to M3 was seen before the document was committed, and nothing was tuned afterwards.
* The correction refit (2026-12-03) ran the stage on 550 of 550 accepted generated scenes (1585 kept items) with a category-disjoint split: train 298 scenes / 863 items / 21 categories, validation 127 / 383 / 6, held-out 125 / 339 / 9. The selection rule was fixed in code before any of these rows existed: grouped cross-validation by category on train, selection on validation by the lowest mean per-item error, a model replaces a simpler one only if it is better by more than 0.5 pp; held-out was scored once for the selected model and the references. An independent audit of the refit the same day re-derived its numbers and tested leakage, split integrity, selection and multiplicity, a leave-one-category-out re-estimate over 27 categories, mean against median, subgroups and mask dependence.
* A pre-registered follow-up written after the audit (declared 2026-12-03): a correction that sees both estimators (space carving and plane closing), scored by leave-one-family-out over train and validation (1246 items, 425 scenes, 26 families) with family-clustered intervals, no generator labels as inputs, a permuted-label control and a do-no-harm guard; then the same policies under other simulated sensors and on the two real scans.
* A pre-registered test of the single-image 3D model's output as extra columns of the correction (stage A of the refit document: the primary family with all 12 SAM 3D columns on 167 older scenes, scene-grouped 5-fold cross-validation, 3 repeats).

**Result.**
* Learned volume model. The frozen shipped correction takes the per-item error of plated meals from 30.9 to about 26 (asset-grouped cross-validation, SAM masks) and, frozen, from 15.5 to 11.1 on plated MetaFood3D scenes with true masks (192 items, paired -4.4 [-8.1, -0.2]). No new model beats it: the gradient-boosted, point-network and name-embedding variants are all within about 1 point of it, every paired interval contains 0. Fitted on the true-mask rows the new models are worse than no correction on the plated meshes (M2 +6.5 [+2.5, +10.9] against the geometric volume, signed bias +21 %): the pool's true-mask rows teach that volume is under-estimated (pool bias -7 %) while the geometric stage over-estimates these meshes (+9 %); the SAM-mask rows give the right sign and the document does not diagnose why the two arms differ. The floor of the per-item error that learning on this data can reach, in distribution with SAM masks, is about 26 %, so the target of 10 % per item is not reachable by learning on this data.
* Refit, held-out unseen categories. The correction selected by the rule (the gradient-boosted one with 18 physical features [`small_gbm`]) gives a mean / median per-item error of 17.2 / 15.1 % against 24.7 / 20.7 % with no correction (mean difference -7.5 points; intervals by scene [-9.8, -5.3], by category [-11.3, -3.2], by family [-9.4, -0.4]); a single global bias gives 17.2 / 14.2. The refit's own 9.7 % held-out headline is withdrawn: it is the best of six model families looked at on held-out after the rule had picked another model, 99 % of its gain comes from two of the six held-out families (one food, gyoza, 62 %), and its family-clustered interval against no correction is -14.9 [-21.4, +0.3].
* Refit, leave-one-category-out over 27 train and validation categories (audit). The refit is no better than one global bias (mean 14.2 against 15.3, difference -1.1 [-3.1, +1.1]; median 12.0 against 11.2); the selected gradient-boosted correction is best there (12.7 / 9.4, difference to the global bias -2.6 [-3.6, -1.6]) but about half of its edge over the global bias comes from generator labels (shape kind, container) that are not available at inference. The refit worsens 9 of 27 categories (elongated items +3.7 [+0.5, +6.4]).
* Both estimators, leave-one-family-out over 1246 items in 425 scenes and 26 families. The global bias is the baseline: mean 15.3 [12.0, 18.9] and median 11.2 [9.4, 13.8], against 18.9 [13.9, 24.4] and 13.5 with no correction; plane closing alone with no parameters (post hoc) gives 13.9 [10.8, 18.1] and 10.8. The dual models improve on their stock-only versions (blend -1.26 [-1.86, -0.52], refit -0.44 [-0.91, -0.01], gradient-boosted correction with predicted labels -0.04 [-0.43, +0.38]) but none beats the global bias with a family interval that excludes 0 (dual refit -1.57 [-3.39, +0.64], dual blend -1.12 [-2.25, +0.05]); the pre-registered hypothesis that seeing both estimators helps is "NOT supported", and the document's reading is that nothing learned beats a single global bias on the median once generator labels are removed.
* Sensing. Models fitted under the shipped sensing do not carry over to better sensing: with true poses and clean depth the shipped volume is already the best (signed +4.2 % against +9.9 % under the shipped sensing on the same validation scenes), every fitted correction and the plane-only policy make it worse (global bias +2.40 [+1.20, +3.59] points) and the global bias over-corrects (signed -6.2 %). Under every simulated sensor of the policy table the unchanged volume carries a signed median over-estimate of +7 to +18 %, and plane closing, the gradient-boosted correction and the global bias lower the mean error by about 3 to 12 points; forced carving and the shipped gate are the two worst policies in five of six sensors.
* Real scans. On the four weighed item-scan cells the ranking is reversed: the shipped gate (which carved in all four) has a mean signed error of +2.4 % and a median absolute error of 1.8 %, plane closing -5.0 % and 8.3 %, the global bias -6.9 % and 8.3 %; the simulated +7 to +18 % over-estimate is not seen on the real cells (section 5).
* Single-image 3D features (stage A). Null by the declared rule: in the primary family the paired change in mean per-item error is -0.10 [-1.86, +1.76], +0.07 [-1.71, +1.92] and -1.68 [-3.51, +0.26] points in the three repeats with true masks and -1.41 [-4.61, +1.39], -1.53 [-4.22, +1.12] and -2.19 [-6.05, +1.24] with SAM masks; no GPU job was run and stage B was not run.

**Label.** Mixed, as the documents give it. The held-out result of the selected gradient-boosted correction (17.2 / 15.1 against 24.7 / 20.7) is the audit's "quotable, pre-registered" result (the rule was fixed in code before any generated row existed and held-out was scored once for it); by the kit's rule it is development, because 59 of the 125 held-out scenes had already been scored by the heat-map study (its frozen naming arms on the fresh scenes, committed earlier the same day), so this is not the first scoring of the set. The 9.7 % headline of the refit is withdrawn (exploratory: looked at after the rule had picked another model). The leave-one-category-out and leave-one-family-out tables, the sensing table and the policy table are development (train and validation categories only; the policies were fitted on generated scenes under the shipped sensing and scored on development scenes). The learned-volume-model study carries no label of its own and is development (its sets were scored more than once; the SAM-mask refit on the plated meshes is, in its own words, a second look at the benchmark scenes). The four real cells are an anecdote (truth is a weighed mass over a handbook density).

**What it means and what limits it.** The documents' own readings, in order. The learned-volume-model study (2026-12-02) recommends keeping the shipped correction and adopting no new model, and gives the reasons for the lack of transfer: five different learners land at 26 +- 1 on the same folds, so "the limit is information and labels, not model class"; too few assets is not the cause in distribution but is the cause of the sign error on the plated meshes (no MetaFood3D mesh in training). The refit and its audit (2026-12-03) read the gain of a correction as mostly a bias shift: a single global bias does as well on held-out, so the baseline to beat is the global bias and not "no correction", and a correction fitted for noisy sensing "must therefore be switched off or refit when the sensing improves". The follow-up says not to ship plane closing, the gate-threshold variant, the global bias or the gradient-boosted correction on simulated evidence alone, because the real cells contradict the policies that move volumes down, and that more weighed scans are the decisive evidence. In the plate studies of section 1 the learned correction is off (section 1.5 reports it neutral or harmful there once the sensor terms are fixed). The two documents disagree on the shipped correction: the earlier says to keep it (15.5 to 11.1 on the plated meshes with true masks), the later says not to ship it for plated scenes because with SAM masks it hurts (median 14.8 to 17.9 on 25 development scenes); the sets and the masks differ and neither number is revised by the other document. Limits: simulated renders only; true masks and oracle names (a replay with SAM masks shows a loss of at most 1 point in the follow-up; an older-scene proxy shows about 2 points); the held-out set is effectively about 3 families (two families hold 84 % of its items), so scene-level intervals are too narrow for a claim about new categories; 26 families of which 4 are elongated; half of the gradient-boosted correction's edge needs labels that do not exist at inference; the second sensor model's check in the sensing table of that study is marked "not run" there (its three levels are in the later policy table); a decision between the candidates needs one pre-registered scoring on at least 20 unseen families, which has not been run; real evidence is four cells.

**Sources:** `docs/VOLUME_MODEL.md` (`7d317682`); `docs/CORRECTION_REFIT.md` (`5a3ee908`); `docs/CORRECTION_REFIT_AUDIT.md` (`4d56cec1`); `results/corrfit_audit/heldout.md` (`4d56cec1`); `results/corrfit_audit/loco.md` (`4d56cec1`); `results/corrfit_dual/study/study.md` (`524722d4`); `results/corrfit_dual/study/study_cond.md` (`524722d4`); `results/corrfit_policy/policy.md` (`17dc8fb4`); `results/corrfit_real/real_table.md` (`0c11e451`); `results/corrfit/s3d/s3d.md` (`683f936f`); `results/corrfit/extra/extra.md` (`683f936f`); the bottom line, sections 4 and 8 of the first document; the audit box and sections B.1, B.8, C, E.2, E.3, E.7, E.8, F.3 and F.5 of the second; the summary of the third; `docs/HEATMAP_CONSENSUS.md` (`9e32d07d`), the section on fresh data.

### 2.7 Bayesian fusion

**Question.** A scan holds many views of the same food. Could a sequential Bayesian fusion of them (a Kalman-like belief over a 3D occupancy grid, with an uncertainty) improve the volume estimate, say how uncertain an item's volume is, say which views matter and which view to take next, and say when a scan is complete?

**Design.** Section 0 of the study's document (model forms, fits, metrics, paired design, strata and decision rules) was committed on 2026-12-03 before any development item was scored with the belief; the results were appended afterwards, and amendments carry their own dates. The belief is a per-voxel log-odds occupancy over the carving grid with a correction for the correlation between views (an effective number of views instead of the frame count) and a prior for the volume that no camera saw. It was fitted on the train development scenes and scored on 40 development scenes with true masks at three rungs of the pose ladder (shipped poses, true poses, true poses and clean depth), on 29 scenes of the sensor-simulation set under the second sensor model, on 7 dense scenes (correlation, information gain), on a pool of 39 scenes with the 8 low-ring frames (completeness and stop rules) and on the two real scans. Part A compares the belief's expected volume with the shipped volume and checks the calibration of its interval; part B asks whether its uncertainty predicts the error; part C covers information gain (frame selection), next-best-view maps and stop rules. Written before any data: the belief was not expected to beat the shipped estimators as a volume estimator, parts B and C had the best odds, and nulls were to be reported as nulls.

**Result.**
* Volume estimate (A1, 40 scenes, true masks). Median per-item error of the belief against the shipped volume: 17.6 [13.4, 20.7] against 16.6 [12.6, 22.6] at shipped poses (paired difference +1.0 [-6.9, 5.2]). With true poses it is 12.8 against 10.9 (+1.9 [-4.8, 3.9]), and with true poses and clean depth 12.1 against 7.1 (+5.1 [2.1, 6.7], worse). By the declared rule the verdict is "mixed" and the declared expectation is confirmed. The belief is biased low where the shipped volume is biased high (signed error -13.2 [-18.3, -6.0] against +12.0 [5.0, 18.8] at shipped poses), and the difference depends on shape: concave items 12.3 against 23.3 at shipped poses (paired -11.0 [-18.3, -1.5]), convex items 20.0 against 12.0 (+8.0 [2.4, 14.0]). With the shipped gate's own hidden-volume clearance as the prior for the blind zone the error is 13.0 [10.1, 16.2] (paired -3.5 [-9.0, 0.4]); a post hoc average of the belief and the shipped volume gives 13.0 [10.1, 17.2] (paired -3.5 [-7.6, 1.2]).
* Calibration of the interval (A2). At shipped poses the 50 / 80 / 95 % intervals cover 43.0 / 63.6 / 79.3 % ("overconfident"); with true poses 48.4 / 73.8 / 88.5 % ("mixed"); with true poses and clean depth 55.7 / 84.4 / 94.3 % ("calibrated"). The belief's interval score is lower (better) than that of the trivial interval around the shipped volume at every rung (53.8, 35.3 and 33.6 against 56.5, 42.4 and 36.5). Under the second sensor model the coverage at shipped poses is 39.8 / 62.4 / 81.7 % and the document finds the model "not robust to the assumed sensor".
* Correlation between views and the real scans. Treating 96 frames as independent gives a per-voxel log-loss of 0.85 against 0.50 with the correlation correction (7 dense scenes); on the real scans, whose 207 and 292 frames are at video rate, the belief that treats frames as independent removes 30 to 43 % of the volume. On the four weighed cells (an anecdote) the median absolute error is 1.8 % for the shipped volume and 9.1 % for the belief, and the 80 % intervals cover 2 of 4 cells (95 %: 3 of 4).
* Uncertainty as an error predictor (B). The belief's relative uncertainty has a rank correlation with the error of 0.10 [-0.11, 0.29] at shipped poses, with an AUROC for the worst 20 % of 0.50 [0.38, 0.64]; at true poses 0.22 [0.04, 0.39] and 0.67 [0.54, 0.79]. The declared bar "predicts error" is not met (one rung of three, and not the shipped one).
* Frame selection (C1). On the dense pool of 7 scenes the information-gain choice of 24 frames beats uniform spacing with the shipped volume stage at shipped poses (paired -11.7 [-15.8, -3.1]), but no frame of that orbit is below 30 degrees of elevation. On the pool of 39 scenes (34 with the shipped volume stage) "information gain beats uniform spacing" is not met at any number of frames, and at true poses with 12 frames it is worse (+4.0 [0.1, 8.0]); the greedy choice picks fewer low frames than chance (2.04 frames below 30 degrees among 24 against 5.52 for uniform spacing and 6.35 for random choice).
* Next-best view (C2). The all-voxel gain is highest at 60 to 70 degrees of elevation (0.87, 1.00, 1.12, 1.21, 1.24, 1.26, 1.26, 1.24 at 10 to 80 degrees), and only 12 of 121 items have their best elevation at or below 30 degrees. Adding the 8 low-ring frames lowers the unseen volume by a median 0.92 mL, 2.2 % of the true volume [1.5, 3.3], with 85 % of items improving; the error at shipped poses changes by +1.5 [-1.8, 4.2] points (not resolved). The belief's predicted gain of those 8 frames tracks the actual drop (Spearman 0.51 [0.34, 0.64]; the decision rule is met).
* Completeness and stop rules (C3). The true unseen empty volume has a median of 12.3 % of the true volume at the 24 stock frames and 7.1 % with the 8 low frames (41.3 % at 6 frames), and the heavy tail does not close. "No rule qualified" (none fires on at least 80 % of the selection scenes with a median gap of at most 1 % and a 90th percentile of at most 3 %); the density rule leaves a blind spot for 28 of 51 items on the check scenes; at its stop the shipped volume stage has a median error of 28.0 [12.0, 35.9] against 19.2 at the 24 stock frames (paired +8.8 [-11.3, 17.2], shipped poses), so reaching the stop buys no accuracy; the spread of the belief's volume over the three priors is still 13.2 % of the true volume at the stop. A pool covering the whole upper hemisphere (4 scenes, 15 items, partial) brings the unseen volume to a median 0.1 % and lets the density rule stop within 0.34 % of the floor, but the shipped volume stage does not turn that coverage into accuracy.

**Label.** Development. Every number is on development scenes (TEST was not touched), with the rules of section 0 declared before the belief was scored; amendments 3, 6 and 7, the gain over unobserved voxels only and the average of belief and shipped volume are post hoc and labelled so in the document (exploratory); the stop rules were chosen on 21 selection scenes and checked on 18 others of the same pool.

**What it means and what limits it.** The document's answer to the owner's question: "Yes as a fusion, no as a way to make the volume better or to say when to stop." The fusion is sound and cheap (log-odds updates add, so the order of views does not matter) and the correlation correction is the part that matters (6 to 8 effective views at any frame count, which the document gives as the explanation of the earlier finding that more views add almost nothing); the uncertainty is honest with true poses and clean depth and overconfident at the shipped poses (the miss is the systematic part of the error, which an occupancy belief does not contain); as a volume estimator it is not better than the shipped estimators and errs in the opposite direction by shape; as an error predictor it is null at the shipped rung; information gain does not choose frames better than uniform spacing and prefers 60 to 70 degrees over low views, while its predicted gain does rank which items a low sweep helps; and "scan until complete" has no validated stopping rule on the 32-frame pool, where the blind spots (bowl interiors below the rim's line of sight, pockets, contact) remain in more than half of the items. Limits: simulated scans only, one generator and one dish set; 7 dense scenes for the first frame-selection test (intervals of 10 to 30 points); the pool of 39 scenes has 24 stock frames plus 8 at one low elevation; the unseen volume is measured on the grid (a proxy for the shipped hidden and far volume, rank correlation 0.6 to 0.8); real-scan numbers are 4 items; nothing was run on a phone. Not run: the second sensor model's high-bias level, the older recipe's scenes, two arms rendered for 10 scenes only, and the test scenes; the document's own hand-off lists the complete-coverage pool as unfinished.

**Sources:** `docs/BAYES_FUSION.md` (`5c3307be`); `results/bayes/dev_a/part_a_mc.md` (`cfad7719`); `results/bayes/dev_b/part_b.md` (`cfad7719`); `results/bayes/c1_dense/c1.md` (`cfad7719`); `results/bayes/c1_lrT2/c1.md` (`cfad7719`); `results/bayes/c1_lrT2sel/c1.md` (`ba777ad9`); `results/bayes/c3/c3_report.md` (`cfad7719`); `results/bayes/lowring/lowring_c2.md` (`cfad7719`); `results/bayes/nbv/nbv_report.md` (`cfad7719`); `results/bayes/corr/corr.md` (`cfad7719`); `results/bayes/c3/t6_summary.json` (`008cff50`); sections 0, 1.0 to 1.11, 3 and 4 of the document.

### 2.8 The dish surface

**Question.** The shipped pipeline integrates the food's volume against a support surface that it estimates (a flat band for a plate, a curved model for a bowl). How large is the support's error, how much of the volume error does it explain, and does a better fit of the dish surface lower the volume error?

**Design.** Section 0 was committed before any arm was scored on volume. Development: 40 scenes with 122 scored items (true masks, oracle names, the learned correction off), 25 of them with SAM masks; test: 29 other scenes, run once with the frozen arm. Step 1 measured the support height error against the true inner dish surface, the share of the volume error that it explains, and oracle re-runs in which only the support is replaced. Step 2 scored arms: a surface of revolution fitted to the visible wall and rim with an isotonic profile at the percentile 30 to 70 of the points [`a_p30` to `a_p70`], a family selection, a symmetry completion, and local offsets for thin foods. Before the test, the best pre-declared arm (`a_p70`) was frozen on 2026-12-03 with a post hoc candidate (the shipped fit raised by 2 mm [`s_off2`]) and two controls (the true shape matched to the sensed cloud, and the true dish).

**Result.**
* Diagnosis (development, shipped poses). The support error explains about half of the variance of the per-item volume error in bowls and almost none in plates (1 - Var(E - dV)/Var(E) is 0.43 for all items, 0.10 for plates and 0.51 for bowls). Replacing only the support by the true dish shape, vertically matched to the cloud's own dish, changes the median per-item error from 16.7 to 14.5, -2.2 [-5.5, +1.4] points, and 0.0 with true poses and clean depth: "the ceiling of this whole track is small and not significant". The literally true dish makes the error worse (+3.5 [-2.0, +10.8] at shipped poses, +9.4 [+4.9, +16.5] with true poses), because the carve and shell constants are calibrated against the sensed surfaces, whose dish sits 1.5 mm above the true one.
* Development arms. The best pre-declared arm `a_p70` gives 13.8 [11.1, 19.6] against 16.7 [12.6, 22.6] for the shipped pipeline (change -2.9 [-5.2, +0.1]); its upper bound is above 0, so by the pre-declared rule nothing was adopted. The trend over the percentile is monotone and ends at the grid boundary: the arm works by raising the support, not by a better shape. A post hoc global support offset of +2 mm gives 12.5 [9.8, 17.0] (paired -4.2 [-8.6, -0.8]).
* Test (29 scenes with 101 scored items, shipped poses, true masks and oracle names, each arm run once). Shipped pipeline 13.6 [9.3, 20.4], `a_p70` 11.0 [7.8, 17.8] (paired -2.6 [-6.9, -0.1]), `s_off2` 11.6 [8.6, 14.8] (-2.0 [-8.1, +1.7]), the true shape matched to the cloud 12.8 [8.4, 18.6] (-0.8 [-5.6, +1.8]) and the literally true dish 18.1 [12.0, 28.2] (+4.5 [+0.8, +8.7]). By stratum, plates are unchanged (10.3 to 9.9, 57 items) and bowls improve (22.1 [12.4, 34.8] to 12.7 [6.5, 25.9], 44 items, paired -9.4 [-18.0, -0.7]); thin items do not (7.0 to 7.0, 5 items). With SAM masks (101 items) the change is -1.8 [-4.2, +0.7].
* Why it works. Not through a more accurate dish: the mean absolute height error against the true dish is 3.70 [2.38, 5.66] mm for the shipped fit and 3.82 [2.28, 6.35] mm for `a_p70`, and the bowl error is +3.4 against +5.2 mm (the arm sits higher). It lowers the over-estimate (item bias +9.3 to +6.3 % on the test scenes) by raising the support in bowls and by fitting a bowl surface where the shipped model declines (35 of 55 development bowl items fell back to the band fit, the ring or the table plane).

**Label.** Development for the diagnosis and the arms. The test rows are those of a pre-declared arm frozen before this study scored any test scene, and scored once by it; but the 29 test scenes of the segmentation benchmark had been scored before by other studies (section 8), so by the kit's rule that a later use of a set is development they are development, not a first-use sealed test (the document calls them "TEST"); `s_off2` is a post hoc candidate (exploratory).

**What it means and what limits it.** The document's reading: the support error is a real but modest part of the volume error and the ceiling of dish-surface work is small ("Is the remaining error mostly dish surface? No"); the sensing terms are worth 9.6 points against 2.2 for a perfect dish shape; the frozen arm gives "a modest gain, concentrated in bowls", on the development scenes it did not clear the pre-declared bar and the test agrees in direction and size, and its test interval touches 0 with true masks and includes 0 with SAM masks. The arms enter through a hook of the pipeline and nothing of the shipped code was changed (the document's header). Limits: simulated renders with a handful of ideal symmetric dish models and no real dish with a ground truth; bowls are exact surfaces of revolution (with the axis deliberately wrong the change is -2.5 [-5.1, +0.1] at 2 mm and -2.2 [-4.6, +0.2] for a 1 degree tilt, but non-axisymmetric bowls were not simulated); no arm changes plates, whose rims are superelliptic so the circle fit declines; pizza and waffle, the headline thin failures, are not in the true-mask development or test sets; the registration of the true dish to the cloud has a 1 to 2 mm residual; the learned correction was off throughout; the post hoc sweeps at +3 and +4 mm were cancelled before completion and are not reported.

**Sources:** `docs/DISH_SURFACE.md` (`ca8cca95`); `results/surfbias/dish/dish.md` (`289be0da`); `results/surfbias/dish/dish.json` (`289be0da`); sections 0 to 6 of the document.

## 3. Capture and sensing studies

Each subsection has the shape Question, Design, Result, Label, What it means and what limits it, Sources. Everything is simulated unless a subsection says otherwise; the sensor, pose and capture models are described in `docs/writeup/DATASET.md`.

### 3.1 The low-ring capture

**Question.** Does adding a low ring of views (8 frames at 20 degrees of elevation to the 24 stock frames) remove the volume error that comes from volume no camera saw, and does more coverage than that help?

**Design.** Section 0 of the study's document (hypotheses, arms with exact parameters, metrics, decision rule) was committed on 2026-12-03 before any arm was rendered. The scene of an arm is the stock scene re-rendered from its settled specification, only the camera path changes. Arms scored: the stock capture (24 frames), the stock frames plus 8 low frames (32 frames, the low-ring capture) and two captures with complete coverage (48 and 64 frames). Set: the 21 plate scenes of the 40 development scenes (66 scored items), true masks, the learned correction off, three rungs of the pose ladder (shipped poses, true poses, true poses and clean depth), paired against the stock capture with scene-clustered intervals. The decision rule asks for an interval that excludes 0 on the improving side at two of the three rungs and not significantly worse at the third, a change of at most -2.0 points at shipped poses, a mechanism metric (unseen volume at true poses and clean depth) that moves the right way, and a signed bias that does not move away from 0 by more than 3 points.

**Result.** Median per-item error of the low-ring capture against the stock capture on the same items: at shipped poses 11.3 against 13.6, change -2.3 [-9.9, 2.5]; at true poses 7.7 against 10.3, -2.6 [-6.2, -0.6]; at true poses and clean depth 4.4 against 5.6, -1.2 [-4.4, 1.2]. The mechanism moves as intended: the volume that no camera saw falls from 9.6 to 4.7 % of the true volume at true poses and clean depth (-4.9 [-7.4, -2.5]) against an oracle ceiling of 3.1 %, and the coverage of the visible surface rises from 0.928 to 0.990; the gain is carried by concave plates (-5.0 [-8.0, -0.2] at true poses and clean depth) while convex plates do not move. The captures with complete coverage add nothing measurable over the low ring (64 frames against 32 at true poses -0.3 [-2.2, 1.2]) and are worse at shipped poses (+5.6 [-2.9, 18.8] for 48 frames, +6.1 [-3.9, 17.8] for 64, signed bias -11.7 and -13.1 %), where the simulated pose drift grows with the number of frames (the median translation of a scan is 14.1 mm with 24 frames and 29.1 mm with the complete-coverage capture). The shipped gate flips between carving and plane closing for 11 of 66 items (32 frames), 31 (48) and 34 (64). By the declared rule all three added-view arms are "INCONCLUSIVE": the mechanism interval is below 0 for each, but only the true-pose rung has an error interval below 0.

**Label.** Development (rule declared beforehand, scored on development scenes, plates only; the test scenes were not touched).

**What it means and what limits it.** The document's reading: the low ring observes the blind spot (the cavity is removed to within about one point of the oracle ceiling), but the gain at the shipped stack is not demonstrated at 21 scenes; its recommendation for plates is to scan the usual steep ring and add a low ring of about 8 frames at about 20 degrees, and to stop there. The frozen configuration of section 1.1 uses this capture; the pose ladder at the standard capture on all 40 development scenes is in section 1.5, and the ladder at both captures on the 21 plates is in the Result above. Limits: 21 plate scenes give intervals of about 8 points at shipped poses; plate error at shipped poses is dominated by two independent noise realisations (pose drift and the carving or plane-closing gate); the simulated pose drift is per frame, whereas real ARKit drift accrues per unit time and is gravity-anchored, so the penalty of long scans at shipped poses is not a property of real phones and could not be separated without a drift-per-time model (not built); the simulated sensor is deliberately noisier on grazing views and the low frames see about 28 % of their pixels without a LiDAR return; bowls were out of scope after the scope change (an aside on all dishes is in the document); not run: the steep-orbit arms, a 96-frame capture, the swap arm and the 30-degree add, the SAM-mask replay (the hypothesis about mask lifting is untested), TrueDepth and real scans.

**Sources:** `docs/LOW_RING.md` (`290a220f`); `results/lowring/dev/summary.md` (`d6d766d6`); `results/lowring/dev/summary.json` (`d6d766d6`); sections 0.2, 0.3, 0.9, 1.1, 1.2, 1.4, 1.6 and 1.9 of the document.

### 3.2 Repeat captures and the three-capture consensus

**Question.** If the same plate is scanned three times with the low-ring capture, how much does an item's estimated volume vary between scans, and does the median of three captures lower the error of the frozen configuration, in particular below 10 %?

**Design.** Two more low-ring captures of each of the 95 validation plate scenes were rendered in the simulator, varying the modelled independent sources (pose drift, per-frame sensor noise, hand-held path, exposure) while the scene, the device and the person's scan-wide habits are held (section 1 of the document, committed before any repeat was rendered): 92 scenes have three valid captures and 94 at least two, 4 of the 190 repeats failed. The consensus rule (section 8 of the document) was committed on 2026-12-04 before the pipeline was run on any repeat: for each scored item the consensus volume is the median of its volume over the valid captures. The primary comparison is the frozen configuration in the automatic order, per-item volume error, 366 items of the 92 scenes, the three-capture consensus against the existing capture alone, paired, scene-clustered intervals (B = 10 000). The question is declared as "does the median per-item error go below 10 %", read as "yes" when the consensus median and the upper limit of its interval are both below 10.0 %, "below in the point estimate only" when only the point estimate is, "no" otherwise; the same comparison for three other rows (the capture alone, and both with the masks first) is secondary.

**Result.** The frozen configuration in the automatic order has a median per-item error of 9.32 [8.03, 10.38] % for the existing capture, 9.52 [8.62, 11.13] and 9.46 [8.33, 10.64] for the two repeats, and 8.55 [7.37, 9.37] for the consensus; the consensus minus the existing capture is -0.77 [-1.66, +0.04], p = 0.0680, with 134 items improved (36.6 %), 101 worse (27.6 %) and 131 tied (35.8 %). In the declared words the answer is "yes" (8.55 %, upper limit 9.37 %), and the document adds that the single capture is already below 10 % in the point estimate (9.32 %, its interval reaches above 10 %), so the paired contrast is the answer that carries weight. The other three rows read: the capture alone in the automatic order 9.96 [8.74, 11.39] to 9.35 [8.33, 10.64] (-0.61 [-1.57, +0.06], "below in the point estimate only"); the frozen configuration with the masks first 9.57 [7.99, 10.98] to 8.56 [7.72, 9.92] (-1.01 [-2.08, +0.21], "yes"); the capture alone with the masks first 10.29 [8.72, 11.58] to 9.17 [8.01, 10.77] (-1.12 [-2.07, -0.05], "below in the point estimate only"). The consensus does not remove the small common over-estimate: the median signed error of the frozen configuration moves from +0.88 % (existing capture) to +2.32 %. Between scans the standard deviation of an item's volume is 5.31 % of the true volume for the median item (1.96 mL) and 15.56 % pooled (root mean square); the distribution has a heavy tail: 41 of 366 items vary by more than 20 %, and the top 5 % of items carry 65.0 % of the between-scan variance. The signed errors of the same item in two captures correlate at 0.40, 0.45 and 0.25 (Pearson, 366 items).

**Label.** Development: the document states that no number is a test result and that the sealed set is a different set. The consensus rule and the primary comparison were pre-declared; the other rows are secondary and unadjusted, the tail statistics of the spread are exploratory (added after the first run).

**What it means and what limits it.** The median of three captures lowers the median error by 0.77 points in the estimate, but the interval includes 0 (it reaches +0.04 at its upper end; p = 0.0680). The document's limits: the repeats share the scene, the device and the person's scan-wide habits by design, so the gain is the one the modelled independent sources allow and a consensus cannot remove an error that all captures share; the consensus is formed over items matched to the ground truth, whereas a real session must first match the predicted items of three scans to each other by name and position (the errors of that step are not measured); three captures only; 92 scenes of five food families, scene-clustered intervals only (a family-clustered interval was not computed, five clusters); the render hardware differs between captures in part of the scenes and its effect on the spread was not examined. The spread is the number a real weighed session would need for its sizing; that session was designed and not held (section 5).

**Sources:** `docs/VAL_REPEAT.md` (`18059c63`); `results/valrep/consensus/consensus.md` (`18059c63`); `results/valrep/consensus/consensus.json` (`18059c63`); sections 1, 8 and 10 of the document.

### 3.3 The coverage gap and the support surface

**Question.** Does plane closing lose volume when part of the circle around the food was not scanned (hypothesis H1), or does the loss follow the scan's noise estimate (H2); and does a different support surface explain why the two weighed real scans disagree about plane closing (hypothesis H3, an amendment)?

**Design.** The track was declared on 2026-12-05 before any run. It starts from the two weighed real scans, which disagree about plane closing: scan A (292 frames, largest azimuth gap 6 degrees, noise estimate 2.3 mm) gives plane closing +5.3 % and -1.7 % and the carve +9.2 % and +2.4 %; scan B (207 frames, largest gap 147 degrees, noise estimate 4.5 mm) gives plane closing -11.3 % and -12.2 % and the carve -0.5 % and -1.3 % (kiwi and sweet potato, signed error against the weighed, density-derived truth). The gap and the noise are confounded in these two scans. Experiments: scan A with its frames restricted to arcs that leave a gap of 0, 60, 90, 120, 150 or 180 degrees (six placements of the missing sector per gap); the same gaps on 46 development scenes of the single-food set at the standard capture, both sensor models, shipped poses (the clean-depth rung as a read-out). H1 predicted that a 150 degree gap lowers plane closing by about 10 points and moves the carve by less than 3. A guard was defined before the data: use the blend when the scan's reported largest azimuth gap is at most G*, otherwise the forced carve, with G* chosen on the simulated scenes only. The amendment A1 (written before any cell of it ran) added H3, that the towel scan's support surface (the base height) differs from the plate scan's.

**Result.**
* H1 is rejected on the real scans: with a 150 degree sector removed from the plate scan, plane closing moves by +2.3 points (kiwi) and +2.7 points (sweet potato) against the predicted -10, the forced carve by 1.8 and 3.5 points (mean absolute change), and the noise estimate from 2.30 to 2.18 mm.
* H3 is not rejected by its prediction: the towel-scan envelope equals the plate-scan envelope at a base lowered by 5.89 mm (kiwi) and 5.45 mm (sweet potato), inside 1 to 9 mm and 0.44 mm apart. At that base the towel plane closing reads +5.0 and -1.3 %, but the forced carve reads +20.8 and +13.3 % (it read -0.5 and -1.3 at the shipped base), so a lowered base closes the plane-closing gap between the scans and widens the disagreement between the two estimators. A base that is wrong by one millimetre moves plane closing by 1.8 to 2.8 % and the forced carve by 2.1 to 3.6 % of the weighed truth.
* In simulation (standard capture, 46 development scenes, shipped poses) no paired change of the worse-sensor score has an interval that excludes 0 (the largest, plane closing at 180 degrees, is +3.5 [-0.2, +9.2]). The plane-closing loss appears for the second sensor model (signed median change -5.4 [-12.6, -2.3] points at 180 degrees) and not for the iPhone model (-0.5 [-2.4, +2.4]), together with a rising noise estimate for the second model (2.83 mm at gap 0, 4.41 mm at gap 180; iPhone 3.12 and 3.21), and not at clean depth (-0.3 [-1.2, +1.7] at 150 degrees). With 4 to 7 kept frames the shipped gate falls back to plane closing, which then under-estimates (signed median -22.5 [-38.2, -7.1] at gap 180, 24 rows of 12 scenes).
* No guard is needed in simulation and none is registered: the blend with weight 0.75 has a lower worse-sensor score than the forced carve at every nominal gap (7.0 against 16.5 at gap 0, 10.1 against 18.2 at gap 180). The reported largest gaps of the standard-capture scans at gap 0 run from 26 to 241 degrees with a median of 68.0, 12 of the 92 rows above 150 degrees.

**Label.** Development: declared before the runs, scored on development scenes only (nothing of the held-out categories was opened); the real-scan rows are an anecdote (two scans, two foods).

**What it means and what limits it.** The track's own reading: coverage and noise are confounded in every data set of the track (scan B has both a 147 degree gap and the larger noise estimate, the second model's noise estimate rises with the gap, and only the clean-depth rung is free of noise, where a gap costs plane closing nothing), so the two causes are not separated. The towel scan is not a plated scene but a support-surface case, and the plate scan remains the only real plated evidence (two foods). The true contact surface was not measured, so the data cannot say which estimator is wrong on the towel scan. Limits stated beforehand: two real scans of two foods; density-derived truth; removing frames from a scan taken as a full circle is not the same as a scan taken from one side (the pose tracking differs); the pose noise of the simulated scenes is the simulator's.

**Sources:** `docs/COV_GAP.md` (`e26bb23f`); `results/covgap/real/verdict.json` (`60e58858`); `results/covgap/support/verdict.json` (`ebc44765`); `results/covgap/sim/sim_gap_changes.csv` (`8b44b0d4`); `results/covgap/sim/sim_gstar.json` (`050b0e4b`); `results/covgap/sim/sim_t0_gaps.json` (`050b0e4b`); sections 0, 1, 5 and 6 and amendment A1 of the document.

### 3.4 The simulated front depth sensor

**Question.** Would the iPhone's front TrueDepth sensor, simulated, give a better volume than the rear LiDAR on the same scenes; would more views help; and can it be used without camera poses from ARKit?

**Design.** A second depth model [`truedepth_v1`] was applied to the same renders as the LiDAR model, so that a scene gives two scans that differ only in the depth channel (same RGB, same exported drifting poses, same ground truth). 60 new plated scenes were rendered, 57 passed the quality gate, all scored (172 items: 98 plate, 74 bowl). Arms: the rear LiDAR [`iphone_v2`]; the front sensor with independent noise (td); the front sensor with the magnitude and error structure of the LiDAR (tdm); noise-free depth at both resolutions (tdclean, lidclean). SAM 3 masks replayed from one dump or true masks, oracle names, strict per-item median error, paired differences, scene-clustered bootstrap (10 000 draws). Further runs: a grid over the sensor's parameters, an arm without poses (odometry from depth) and a study of the number of views (12, 24, 48 and 96 frames) on 11 dense scenes. Every parameter of the sensor model comes from the literature or is assumed; there is no real TrueDepth data.

**Result.**
* Sensor comparison (57 scenes, raw strict per-item median error). With SAM masks the LiDAR gives 17.1 [12.9, 22.2], td 16.3 [12.2, 22.7] (paired -0.8 [-3.9, 4.0]) and tdm 21.7 [15.0, 26.9] (+4.6 [-0.4, 9.2]); with true masks the paired differences are -0.7 [-4.8, 4.4] and +1.0 [-3.2, 4.8]. The document's reading: across the two noise structures the paired difference is -0.8 to +4.6 points with SAM masks and -0.7 to +1.0 with true masks, every interval includes 0, there is no measurable benefit of the simulated front sensor, and the matched-structure arm is nominally worse.
* Resolution alone: noise-free front minus noise-free rear is -1.2 [-3.4, 1.7] points with SAM masks and -0.9 [-3.6, 1.9] with true masks; a 6 times larger depth image without noise buys at most about 1 point. Headroom: with noise-free depth the error is still 11.8 to 13.2 %; depth noise accounts for about 4 to 5 of the 17 points (17.1 to 13.0), and the remaining about 12 % is not sensor-limited.
* Poses: the front scans have no ARKit poses. With odometry from depth on a 24-frame orbit the arm without poses reaches 63.6 [53.1, 77.5] % against 18.0 for the LiDAR with ARKit poses, and 20 to 23 of 24 frames are flagged bad on all 6 smoke scenes; with 96 frames the error is 23.4 [16.1, 30.6] (31 items, very wide intervals), so the sensor is usable without poses only with a video-rate capture.
* More views: no measurable gain for either sensor and none for the noise-free arms (paired change against 24 views for the LiDAR: 12 frames -0.4 [-8.8, 3.3], 48 frames +3.1 [-5.4, 12.2], 96 frames -2.2 [-14.8, 12.4]). The document's explanation: only per-frame independent noise averages down (30 % of the LiDAR-structure variance), the error here is not noise, and the per-frame pose drift of the generator grows with the frame count.
* Cost: a 640x480 scan costs about 4 to 6 times the LiDAR runtime at equal frame count.

**Label.** Exploratory: the document records no rule declared before the runs and gives no label of its own; it states which numbers are measured and which are not.

**What it means and what limits it.** The document's reading: a perfect depth sensor could remove at most about 4 to 5 of 17 points on this set, and the rest of the error lies in the shell and hidden-volume model, the support surface, contact between items and bowl geometry. The 24-view simulated scans are a sparse-orbit regime (view steps of 12 to 17 degrees against 0.2 to 1.5 degrees in the real scans), so the simulated frame-count conclusions do not transfer to video-rate scans, where per-frame noise averages down far more. Limits: no real TrueDepth data; real front scans have no ARKit poses and the main comparison gives both sensors the same poses, which flatters TrueDepth; front-camera RGB, temporal filtering and rolling shutter are not simulated; the pipeline's constants were tuned on LiDAR scans and its pixel-unit constants are not rescaled for the larger image; the paired set resolves effects of about 4 points and more; the views study has 11 dense scenes (31 items) with intervals far wider than any effect.

**Sources:** `docs/TRUEDEPTH_SIM.md` (`9e5bcb60`); `results/tdsim/main_sam` (`f38bdcee`); `results/tdsim/main_gt` (`f38bdcee`); sections "Results", "Pose realism", "More views" and "Limitations" of the document.

### 3.5 Pose and depth refinement arms

**Question.** The shipped pose refinement leaves a residual pose error and the simulated depth is noisy; do better camera poses, or a less noisy depth map, lower the volume error?

**Design.** The arms were pre-registered on 2026-12-02 before any arm was scored (section 3 of the document is frozen: arm names, methods, fixed hyper-parameters, the small grids that may be tuned on development scenes by pose or depth error against the ground truth and not by volume, the metric and the selection rule). Pose arms: an ICP refinement [`a_icp`], a pose-graph refinement [`b_pg`], a colour-geometric one [`c_col`]; depth arms: a depth rendered from a TSDF [`e_dn`] and a bias removal on a grid [`e_bias`]; four combinations [`f1` to `f4`]. Data: 25 development scenes (79 scored items; SAM 3 masks replayed from one dump, oracle names), the learned correction off. The baseline B is the shipped pipeline; the ceilings are true poses and true poses with clean depth. Primary metric: per-item strict median error, paired difference against B with a scene-clustered bootstrap (5000 draws). Selection rule: the lowest primary median on the development scenes, and an arm counts as better than B only if its paired interval excludes 0, otherwise the finding is "no detectable difference". Afterwards the frozen `e_dn` was run once on the 29 test scenes of the segmentation benchmark, and a pre-declared check re-scored the frozen arms on 29 scenes (93 items) of the sensor-simulation set under the second sensor model's three levels and noise-free depth.

**Result.** The exported poses have a rigid translation error of 7.82 [6.46, 10.16] mm and a rigid rotation error of 2.30 [1.67, 2.62] degrees; after the shipped refinement 1.31 [1.19, 1.58] mm and 0.41 [0.34, 0.60] degrees (the gate accepted it on 23 of 25 scenes); the world frame as a whole stays offset (raw translation 13.55 mm), which volume does not see. On the development scenes every arm's paired interval against B includes 0: B 15.0, `a_icp` 14.4 [10.2, 21.7] (-0.7 [-4.9, 1.1]), `b_pg` 13.2 [9.5, 21.5] (-1.8 [-6.0, 0.1]), `e_dn` 13.2 [9.5, 19.4] (-1.8 [-6.4, 0.6]), `f1` 13.2 [9.6, 17.8] (-1.9 [-7.2, 0.5]); the ICP variant started from the exported poses is worse, 18.9 (+3.9 [-2.1, 8.1]). The ceilings are 11.0 [8.8, 16.5] with true poses and 7.4 [5.3, 13.6] with true poses and clean depth (-7.6 [-15.8, -2.9]). No pose arm lowers the pose error that the fusion used (1.31 mm and 0.43 degrees for `a_icp`, 1.32 and 0.43 for `c_col`, 1.37 and 0.43 for `e_bias`, 1.44 and 0.48 for `b_pg`, against 1.31 and 0.41 for the shipped refinement), and the depth arms lower the depth error (1.12 [1.01, 1.31] mm for `e_dn` against 1.36) without lowering the volume error. Test, frozen `e_dn` run once: 11.1 [7.2, 16.1] against 11.3 [7.0, 15.8] for B, paired -0.2 [-3.3, 4.6]. Under the second sensor model at its nominal level no arm closes a real part of the gap between the shipped and the true poses: the largest fraction of the signed-bias gap closed is 0.25 (`a_icp`, `f4`), every interval contains 0, and the only paired interval of the whole table that excludes 0 on the good side is `f4` under the iPhone model (-4.0 [-6.8, -0.2]), one of 45 comparisons, so about two such intervals are expected by chance. A post hoc diagnostic moved the refined poses rigidly onto the true frame and removed only 2.1 points of the 10.7-point gap in signed bias on the calibrated sensor.

**Label.** Development for the arms and the sensor-shift check (pre-registered, scored on development scenes). The test row is the frozen arm scored once by this study on the 29 test scenes of the segmentation benchmark, which earlier studies had scored (section 8): development, a null result. The diagnostic that aligns the poses is exploratory (the document labels it as not pre-declared).

**What it means and what limits it.** The document's reading: no detectable difference at 79 items in 25 scenes; the registration noise floor of the LiDAR depth lies at the residual that the arms are meant to remove; the depth arms do lower the depth error and not the volume error. Limits: intervals of 5 to 15 points at this sample size (the reconstruction study's statement for the same 25 scenes and 79 items, `docs/GS_RECON.md`); the learned correction was not switched on for any arm and one arm (a dish-surface pose arm) was not implemented; the simulator's exported poses carry a global up error of about 2 degrees, which a real-scan check found to be a simulator artefact (the real fused table normal lies 0.2 to 0.3 degrees from the ARKit up axis), so the simulated frame-error story does not carry over to real scans, and there is no pose ground truth for real scans.

**Sources:** `docs/POSE_DEPTH_REFINE.md` (`1ba24bbb`); `results/posefix/step1/report.md` (`34149863`); `results/posefix/step3c/report_dev.md` (`b7056ea5`); `results/posefix/step3c/report_test_e_dn.md` (`58593b03`); `results/posefix/step3c/v3b/score_frozen_arms.md` (`6a3d3ac9`); `docs/GS_RECON.md` (`0e216178`); sections 1, 3, 7 and 8 of the document.

### 3.6 Gaussian-splat reconstruction and splat fusion

**Question.** Two related questions from the owner. Can an optimisation-based reconstruction that refines the poses jointly with the geometry (a fitted RGB-D reconstruction) replace the raw depth as the geometry source for volume? And can a Gaussian splat be fused with the LiDAR so that a scan has both metric depth and photoreal renders, and does that help SAM 3, SAM 3D or point models?

**Design.** The reconstruction track (closed 2026-12-03): the 25 development scenes, the learned correction off, SAM 3 masks and oracle names, volume as strict per-item error with paired differences; a joint photometric and depth fit that refines the shipped poses; arms with the fitted poses and the raw or the rendered depth, with true poses and the rendered depth, with clean depth, and two ablations (an SDF fusion of the depth alone, a depth-only pose fit); a frame-count curve on 11 dense scenes; the two real scans (no ground truth); a pilot with 2D Gaussian surfels on 6 scenes; and a pre-declared sensor-shift check. The splat track was pre-registered on 2026-12-03 before any scored run; stage A tests whether the fused representation is metric and photoreal (40 development scenes, held-out frames), stage B SAM 3 on splat renders, stage C SAM 3D on isolated item renders used only to fill the unseen volume (122 development items; thresholds frozen on the even half of the scenes and scored on the odd half), stage D a point export. Poses are fixed to the shipped refined poses, the LiDAR metric scale is kept, and the splat depth is never fed to the volume stage as a replacement for the raw depth.

**Result.**
* Reconstruction, poses. The fit improves the pose residual in every development scene in rotation (25 of 25) and in 23 of 25 in translation (1.31 to 0.84 mm, 0.41 to 0.21 degrees), but the per-item volume error goes from 15.0 [11.0, 23.0] to 14.2 [10.4, 20.7] (paired -0.8 [-5.0, +1.8]); on the dense scenes with 12, 24, 48 and 96 frames every paired interval includes 0.
* Reconstruction, depth. Depth rendered from the reconstruction has a lower depth error (food 1.39 to 1.04 mm) and makes the volume worse: 17.2 [12.8, 25.5], paired +2.2 [-3.3, +6.4], bowls +12.1 [+1.2, +17.4]; true poses with the same rendered depth give 16.0, and the poses with clean depth 9.9 [6.4, 20.7] (true poses and clean depth 7.4).
* Reconstruction, real scans and sensor shift. On the two real scans the unconstrained fit moved the poses by 4 to 5 mm and 0.75 to 3.9 degrees, changed the camera-centre scale by -0.5 % and -3.3 % and rotated the up direction by 3.5 and 0.9 degrees: not safe as configured. The surfel pilot was no better than the voxel method and 14x slower. Under the second sensor model the fit still improves the rigid pose residual (1.9 to 1.1 mm) and leaves the signed over-estimate at +13.4 % (B +13.5 %, true poses +2.8 %), paired +1.1 [-2.2, +9.6]. The test scenes were not run (no configuration gained on the development scenes).
* Splat, stage A. A splat fitted with fixed poses and a LiDAR depth loss keeps the metric scale (within 0.28 % of the LiDAR depth on every development scene) and renders held-out views at 26.01 [22.57, 27.52] dB (the fused coloured point cloud 20.41; paired +3.92 [+2.88, +4.86]) with a depth error below the raw LiDAR (1.07 against 1.33 mm).
* Splat, stages B to D. SAM 3 on splat renders of the original viewpoints is a null on aligned mask overlap and per-item volume; on novel splat views it is clearly harmful (aligned overlap -0.16 and -0.06, per-item volume +14 and +21 points). In stage C the declared rule labels three SAM 3D arms "ADOPT" at both rungs, but the improvement at shipped poses equals what one global scale of the hidden-volume term gives (isolated item with dish context minus the global scale: -2.9 [-9.8, +1.1] on the odd half, +2.0 [-1.5, +4.7] on the even half), and the document reads the completion as "a better-behaved compensation on bowls and concave items, untested on real scans". Stage D: the denser point export is coloured, metric and cleaner than the fused LiDAR cloud (95th percentile error 3.7 against 8.0 mm), synthetic scans only.

**Label.** Development: both tracks were scored on development scenes with their arms declared beforehand; no test scene was read or scored in either (the splat document: "TEST scenes (never read, rendered or scored)"; the reconstruction track did not run its test).

**What it means and what limits it.** The reconstruction document's reading: better poses do not move the volume measurably; the lever is the depth noise structure and not the pose (fusion can denoise per-pixel noise but not the sensor's structured error, and the support-plane and dish-surface fits are calibrated on raw LiDAR statistics); recommendation: adopt no reconstruction-based geometry source. The splat document's answer to the owner: fusion works as a representation, SAM 3 should stay on the real frames, the splat is not what helps SAM 3D, and point models can use the denser export. Limits: 25 scenes and 79 items give intervals 5 to 15 points wide, so effects below that cannot be excluded either way; the noise conclusions are conditional on the simulator's noise model; the real-scan fit is unstable and only two real scans exist (stage A metrics only for the splat); not measured: TrueDepth input, the learned correction switched on, a scale-constrained fit, a mesh-based direct volume from the reconstruction, SAM 3 or SAM 3D or volume on real scans with a splat, a point transformer; the cause of the 2D mask loss on renders of the original views was not found.

**Sources:** `docs/GS_RECON.md` (`0e216178`); `docs/SPLAT_FUSION.md` (`4363de0a`); `results/gsr/dev25/score_S1/score.md` (`12698220`); `results/splat/A/A_scores.md` (`b5a0042b`); `results/splat/C/C_scores.md` (`b5a0042b`); sections 0, 3, 6, 7, 8 and 10 of the first document and stages A to D and the answer of the second.

### 3.7 Multi-view stereo geometry

**Question.** What of VolE (a published method for food volume from dense frames, with SfM pose refinement and MVS geometry) transfers to the plated-scan pipeline: SfM poses, MVS depth, fusion with the LiDAR, or the direct volume from silhouettes?

**Design.** Three parts. The method was read from its code and paper. A reproduction was attempted on 21 real scenes of the Foodkit data (715 to 1209 images each, measured volumes transcribed from the paper's table, not verified against the source). The synthetic transfer was pre-declared before any volume number was scored (section 3 of the document, nothing tuned): 6 dense scenes with 96 renders and subsets of 12, 24, 48 and 96 views, true masks, 19 scored items; arms: the baseline (exported poses, shipped refinement, LiDAR depth), true poses, free SfM poses with the scale from the ARKit centres or from the LiDAR, SfM plus ICP, MVS only, MVS fused with the LiDAR, and a VolE-style direct path (visibility-aware or all-views intersection).

**Result.** Foodkit: the paper's 1.2 % is not reproduced; the median error of the adapted pipeline is 14.5 % on 20 scenes with a mesh (the pipeline was changed in five ways and the SfM fragmented). Synthetic transfer at 24 views: baseline 22.4 [5.6, 61.6]; true poses 26.6 (paired +4.3 [-10.5, +16.7]); SfM with LiDAR scale 23.3; MVS only 49.4 [23.1, 70.6] (+27.1 [+0.5, +44.9]); the VolE-style direct path 41.6 [19.9, 76.1]. MVS fused with the LiDAR gives 23.0 and 22.1 (paired -2.1 [-13.3, 17.9] and -2.9 [-10.6, 28.4]). SfM removes the relative rotation error almost completely (0.027 against 0.40 degrees for the shipped refinement). MVS depth has a median absolute error of 2.93 / 2.72 / 6.58 / 6.69 mm (all pixels, item pixels, table, depth edges) at a completeness of 0.49, which is less accurate than the simulated LiDAR on flat and item pixels (1.35 / 1.33 / 1.51 / 9.11 mm at 0.97). With more views SfM improves slightly (rotation 0.044 to 0.022 degrees), MVS gets worse (2.68 to 4.06 mm) at a cost of 166 to 1608 seconds per scan, and the volume error shows no trend; with true poses MVS only is still +18.6 [-4.4, +43.6] against the baseline.

**Label.** Development: the arms were declared before scoring and nothing was tuned; the Foodkit reproduction is a check of the published method on external data and not a test of this project's pipeline.

**What it means and what limits it.** The document's recommendation: do not adopt MVS depth, MVS fusion or VolE-style meshing (less accurate than the LiDAR on surfaces, about half the image covered, 4 to 16 times the runtime, and no arm beats the baseline at any number of views); SfM pose refinement gives no volume gain and is not adopted as a stage (true poses do not lower the error either); denser frames show no benefit. A later check on two real scans found that COLMAP registered 48 of 48 frames and matched ARKit to a few millimetres and about 0.5 degrees. Limits: 6 scenes and 19 items detect only large effects ("no gain" means "not detectable here"); the dense scenes have independent orbit jitter, the simulated LiDAR is cleaner than a real one, and the rendered table and plate are almost textureless, which handicaps SfM relative to real food; the faithful Foodkit run was not completed, so the 14.5 % cannot be attributed to the method; the design with 25 development scenes and SAM masks was not run.

**Sources:** `docs/VOLE_MVS.md` (`cd59d354`); `results/mvsgeo/synthetic_A/report.md` (`cd59d354`); sections 1 to 6 of the document.

## 4. Shape priors from a single-image 3D model

SAM 3D is a single-image 3D reconstruction model. This section covers its use as a shape prior for the volume of single foods: the earlier methods and their outcome (section 4.1), the ceilings with the true shape and with the model's shape and the environment gate of the fit study (section 4.2), the synthetic validation of the fit and its freeze (section 4.3) and the two fit runs on the development items with the double-wall finding (section 4.4). The scoring of the fitted candidates is a slot (section 7).

### 4.1 The earlier SAM 3D methods on single foods

**Question.** What became of the SAM 3D reconstruction? Its record before this study: 3.9 % / 5.2 % mean error on four real item-scans at the midterm, with design choices made while looking at those scans; then rejected on held-out simulated data in every use (as the volume on plated scenes it was 11.8 [4.9, 18.6] points worse than the shipped estimate; as features of the learned correction it had no effect, section 2.6; as the completion of the unseen underside it gained on bowls only, section 3.6). It had never been measured on single compact foods alone on a plate with the present pipeline, which is the case the model is built for. Does a SAM 3D arm, alone or blended with plane closing, give a lower volume error than plane closing there, and how much could any completion prior gain (an oracle ceiling)?

**Design.** Declared on 2026-12-05 before any SAM 3D volume of an item of the 46 development scenes was read, with the expectation written beforehand: no gain over plane closing. Standard capture, true masks primary and the chain's masks second, shipped poses primary, both sensor models. Arms: SAM 3D meshes scaled to the item's LiDAR extent [S_ext], an SDF fusion of the scaled meshes [S_fuse], the mean of that fusion and a hull times height-map estimate (the midterm's reported best) [S_mid], SAM 3D as the completion of the unseen volume [S_hid], and log-blends of each with plane closing at weights 0.25, 0.5 and 0.75; oracle ceilings (the true unseen volume in place of the hidden-volume model); baselines plane closing, the owner's blend and the shipped gate; arms and weights chosen by leave-one-category-out; a verdict rule fixed beforehand (CANDIDATE, NULL or WORSE) with five checks before a positive result is believed. Later, by amendment A3 (written after the first held-out event of the geometric arms was known, with the arms fixed from the development scenes only), three frozen arms (the blend of S_mid with plane closing at weight 0.75, S_hid alone, S_mid alone) were scored once more on the 28 held-out objects.

**Result.**
* Development. No gain was found. Alone, S_ext and S_fuse are worse than plane closing by 12.7 [2.0, 25.0] and 14.4 [3.2, 26.7], S_mid is higher but not distinguishable (2.8 [-1.0, 7.5]) and S_hid is level (-0.5 [-4.4, 4.5]). The best blended configuration in sample (S_mid at weight 0.75) scores 5.8 [3.9, 11.1] against 7.7 [4.1, 12.1] for plane closing, paired -1.8 [-3.2, 1.0]. The verdict of the rule as committed is WORSE: 11.5 [7.1, 22.5] against 7.7, paired difference 3.8 [0.0, 10.9], mostly because the guards sent 10 of 21 folds to the shipped gate; with the chain's masks nothing is better either.
* Ceilings. The oracle with the true unseen volume reaches 6.0 [4.8, 11.5], difference to plane closing -1.6 [-5.5, 3.1]. The true mesh through the same scale step scores 19.8 [17.1, 31.2] against 20.4 [10.0, 32.0] for the SAM 3D mesh, so SAM 3D's shape is not what limits the arms that use its extent.
* Second use of the held-out objects (28 objects in 11 categories, one object per scene). None of the three frozen arms is better than the owner's blend: in the deciding context (true masks, all items) the difference arm minus blend is -1.5 [-6.8, +2.2] for the blend with S_mid, +1.4 [-4.6, +5.4] for S_hid alone and +5.4 [-5.1, +10.0] for S_mid alone, and in all twelve combinations of arm and context the interval includes 0.

**Label.** Development: the rule was declared beforehand and the numbers are on the development scenes. The held-out rows are a second use of objects that the first event had scored: the document states that this is "not the registered held-out result and is labelled apart from it", so by the kit's labels they are development.

**What it means and what limits it.** The expectation written beforehand (no gain over plane closing) stands on the development scenes: nothing is a candidate. Limits stated in the document: the registered verdict is dominated by the guard rule (the SAM 3D arms carry a bias, so the guarded procedure is mostly a statement about the shipped gate; the read-outs with the guards off are labelled and decide nothing); 46 items in 21 categories, one to three per category, with wide category-clustered intervals; the best in-sample configuration is the minimum over 16 configurations on the same items and is not evidence for the held-out event; the standard capture does not circle most items (median largest azimuth gap of the candidate frames 82.0 degrees), so the hull and the fusion see one side; the scans are simulated and SAM 3D sees renders, not photographs, whereas the midterm figures were real scans; the SAM 3D meshes of both sensor models come from the iPhone-model depth; the intervals of the held-out event are category-clustered with 11 clusters. Disclosed in the document: the worker of the held-out stage printed, before the scoring, the first lines of the first event's per-item file (the true volumes of two held-out items) and the head of a mesh-check report; no arm uses an un-scaled mesh volume and nothing was built on either print.

**Sources:** `docs/S3D_EASY.md` (`6278c965`); `results/s3deasy/score/summary.json` (`046f465a`); `results/s3deasy/score/tables.csv` (`046f465a`); `results/s3deasy/frozen_s3d.json` (`1ec66a28`); sections 0, 3.2, 3.5, 3.7, 4, 7.2 and 7.8 of the document (the held-out numbers are quoted from the document, the held-out files were not opened).

### 4.2 The fit: ceilings with the true shape and with SAM 3D's shape, and the environment gate

**Question.** The question put to the track (2026-12-06) was whether the fitting of the midterm could be reused, with the part of the shape that the scan did not see closed by the shape model. The track asked five questions: (1) if a shape were the true one, exactly placed, how accurate is "the scan where it saw the food, the shape where it did not"; (2) how accurate is SAM 3D's shape placed as well as the truth allows; (3) how accurately does a fit place a shape from the scan alone; (4) how does SAM 3D's shape through the fit and the composition compare with plane closing, the owner's blend and the ceilings; (5) which quantity of the midterm's extent step is off at the standard capture.

**Design.** Section 0 of the document was declared on 2026-12-06 before any number of the track was computed. Stage 1a computed ceilings on the 46 development items at the standard capture, shipped poses, true masks; every row labelled oracle uses the truth and is an upper bound, never a candidate, and no verdict is given. Before any fit ran on the cluster, an environment gate required that the code that had computed stage 1a reproduce its committed values for all 276 development cells to within 1e-9 relative.

**Result.** With the exact true shape placed at its true pose, the composition of the scan with the shape scores 7.0 [4.3, 12.3] against 7.7 [4.1, 12.1] for plane closing and 7.0 [4.9, 14.8] for the owner's blend; the paired difference is -0.7 [-4.8, 3.9] to plane closing and 0.0 [-7.2, 4.1] to the blend, both intervals include 0 (the oracle with the true unseen volume scores 6.0 [4.8, 11.5]). At true poses and clean depth the same composition scores 2.4 [1.3, 5.8] against 5.7 [3.3, 8.8] for plane closing. SAM 3D's mesh at its best placement for the truth has a volume error of 6.8 [4.6, 10.2] (median over views) and 2.7 [1.6, 6.0] (best view by overlap); composed with the scan it scores 7.3 [4.6, 13.8], paired -0.4 [-4.9, 7.8] to plane closing. The midterm's extent step costs 13 to 20 %: the true shape through it scores 19.8 [17.1, 31.2], about what SAM 3D's own mesh scores (20.4 [10.0, 32.0]), and the synthetic study of section 4.3 finds that the loss is not made by noise, band or gap at the true placement and follows the start and a raised item plane. The environment gate passed.

**Label.** Development: ceilings and read-outs on the 46 development items, with oracle rows as upper bounds and no verdict.

**What it means and what limits it.** The document quotes the numbers next to the expectations written beforehand and does not grade them; the second question, for example, was open ("if SAM 3D's shape at its best placement is within a few per cent in volume the owner's arm can beat plane closing, if it is near 10 per cent it cannot"). Limits stated in the document: simulated renders, not photographs; 46 items in 21 categories, so intervals are wide and a category table is descriptive; the oracle placement maximises the overlap of voxel solids with the true solid rebuilt from dense samples and has a lattice noise floor, so a different placement may give a smaller volume error; at shipped poses the true shape is carried into the run's frame by a registration with a residual of 1 to 2 mm. At the time of the environment gate no fit of the new library had been run on any food.

**Sources:** `docs/S3D_FIT.md` (`841814bd`); `results/s3dfit/stage2/gate_summary.json` (`60be4fc8`); sections 0, 1.2, 1.3, 1.7, 2.0.2 and 2.0.8 of the document.

### 4.3 The synthetic validation of the fit and the freeze

**Question.** Do the fits recover the volume of a known shape from a simulated scan, which rule detects a wrong shape, and what is frozen before anything is scored on the development items?

**Design.** The fit library (the midterm's extent fit with and without the ICP, two objective fits with a signed-distance function, a fit that follows the survey's recipe) and a synthetic bench of exact analytic shapes with simulated cameras, depth noise, an outline band and a camera-ring gap; 70 scenes (7 families, 10 seeds, 10 size classes), paired comparisons inside a scene. The rules for the freeze (sections 3.6 and 3.7 of the document) were written before the numbers; the freeze was made on this block alone, and a second block confirmed the eight decisions with the rules unchanged.

**Result.** The extent step's loss of 13 to 20 % is not made by noise, band or gap at the true placement (at most 4.38 % at 1 mm); it follows the start and a raised item plane. With the true shape the two objective fits recover the shape's volume to within 0.75 % at 1 mm of depth noise in every cell and are limited by the noise at 3 mm (2.01 to 8.19 %). A wrong shape of the right volume is not repaired by either fit (25.18 to 27.97 % volume error) and is separated by the silhouette agreement (0.63 to 0.73 against 0.96 for the true shape). The do-no-harm rule as frozen detects the wrong shape and the noise level; the fallback to the midterm's fit does not help on the flagged fits. On the confirmation block the rules give the same output as on the freeze for all eight decisions (32 of 32 comparisons) and the freeze stands.

**Label.** Development: a synthetic bench with the freeze made on it, nothing real.

**What it means and what limits it.** The document's reading: the bench shows what the fits do on exact shapes and says nothing about real foods (exact analytic shapes, independent Gaussian depth noise, no flying pixels or systematic depth bias, no plane error, no mask error, exact intrinsics, an emulated carve, a start that is the midterm's fit applied to a perturbed pose and not SAM 3D's own error, seven smooth compact families, a camera-ring gap as the only coverage loss). The margins of three decisions are narrow (the silhouette term in the first objective fit at 3 px, R3f minus R1 +0.441 [0.008, 0.978], an interval that barely excludes 0; the term in the second at 1 px, +0.163 [-0.110, 0.583]; the silhouette score in the rule, an increase of 0.1027 against 0.05), and the confirmation block leaves them narrow. The two software environments do not give the same fits cell by cell. The document prints an unrendered placeholder where the firing rate of the do-no-harm rule over the test half should stand (section 7); the number is in `results/s3dfit/synth/tables_A/dnh_fire_input.csv`.

**Sources:** `docs/S3D_FIT_METHODS.md` (`de3a8266`); sections 4.1, 4.2, 5, 7 and 8.5 of the document.

### 4.4 The two fit runs on the development items and the double wall

**Question.** What do the frozen fits do when given SAM 3D's meshes on the 276 development cells, and is the input what the fit library expects?

**Design.** Stage 2 ran on the cluster. Run 1 fitted the midterm's fit, the midterm's fit with ICP and two objective fits [E0, E0i, R7, R8] on SAM 3D's meshes; its truth-free gates were checked before any fitted volume was compared with truth. Amendment A4 (2026-12-06, written after run 1 was fetched and gated without truth and before any fitted volume was compared with truth) changed the shape input of the fits for SAM 3D's meshes to the single-wall surface of the same filled solid and ran run 2 (SAM x fit only, same frozen library and specifications) with truth-free gates declared beforehand. The note A4.2 (2026-12-06, after run 2 was fetched and gated) defines one scoring event with two runs of the same scorer, three added read-outs and the expectation written beforehand.

**Result.**
* The double-wall finding. SAM 3D's meshes are two walls a fraction of a millimetre apart (wall gap 0.82 % of the longest extent in the median, 0.77 mm). Of the 1101 meshes of the 46 development scenes the fit library reads 843 (76.6 %) as a solid that is 11 % too small (median ratio of the library's volume to the filled solid 0.887) and 207 (18.8 %) as a thin shell (median ratio 0.182). On 70 synthetic scenes a closed double wall shifts a fit's volume by +2.9 [2.6, 3.2] (first objective fit) and +3.6 [3.1, 4.5] (second) points at 1 mm of depth noise and by +4.6 at 3 mm, above +1 point in 94 to 100 % of the scenes. It was decided on 2026-12-06 that run 1 is not the candidates' run; it is scored once as a read-out labelled "first run, double-wall input".
* The corrected input. Library volume over solid volume is 1.0004 in the median and 98.3 % of the meshes are within 1 %. Every truth-free gate of run 2 holds, but both truth-free expectations written beforehand failed: the placed solid of the two objective fits is 7.90 and 7.77 % lower than in run 1 in the median over cells (expected 2 to 6 %), and the do-no-harm flag fires on 96.06 and 94.36 % of the views (expected fewer than half); the median silhouette agreement of the fits is 0.816 and 0.863, and the two fits place a solid of more than 3 times the midterm fit's on 230 and 207 of 3296 views, 94.8 and 92.8 % of them in five categories (green bean, yeast bread, asparagus, melons, edamame). By the freeze the flag changes no volume (the fallback is "none").
* The scoring of the fitted candidates: PENDING (section 7).

**Label.** Development (the development cells). The gates are truth-free; no fitted volume has been scored against truth in a committed result file.

**What it means and what limits it.** The expectation for the scoring, recorded before any fitted volume was compared with truth so that it can fail: the verdict is NULL or WORSE; the pure fitted arms that take the shape's own volume score above 15 %; the compositions that keep the scan where it saw the food land within 1.5 points of the owner's blend; the blended candidates land within 1 point of plane closing. Limits: 22 of the meshes have a filled solid that is itself hollow (the fill leaked), and every SAM arm scores those views low; three views (thin bread slabs) are expected to be not valid; the fits inflate on thin foods in five categories; everything is simulated.

**Sources:** `docs/S3D_FIT.md` (`841814bd`); `results/s3dfit/stage2/fit_gates_run1.json` (`c7986952`); `results/s3dfit/stage2/fit_gates_run2.json` (`4baf8c9a`); `results/s3dfit/stage2/run2_readouts.json` (`a381d471`); `results/s3dfit/stage2/dw_meshes_tables.md` (`e7260895`); `results/s3dfit/stage2/dw_synth_tables.md` (`78c3f927`); sections A4 and A4.2 of the document.

## 5. Real scans

The only real data of the project are two scans of one meal, a kiwi and a sweet potato, first on a white plate and then on a paper towel, taken with an iPad's rear LiDAR (device iPad14,3) with ARKit poses: four item-scan cells. The truth of a cell is the weighed mass divided by a handbook density (kiwi 90.5 mL from 95 g, sweet potato 252 mL from 270 g; `docs/REAL_CHECK.md`), not a measured volume. Nothing in this section is an accuracy claim. The weighed session that was designed to replace these scans with a proper real test was not held (section 5.2).

### 5.1 The two weighed real scans

**Question.** Do the findings of the simulated studies (pose drift and its up-direction error, the support lift, the learned correction, the dish-fit arm, the pose and depth arms, COLMAP poses, more views) show up on real captures, and how do the shipped estimators and their alternatives do on the four weighed cells?

**Design.** One meal, two items, scanned twice: the plate scan has 292 frames and the paper-towel scan 207 frames; N = 2 scans, 2 items, 4 scan-item pairs. The real-scan check (2026-12-03) ran the adopted pipeline and each simulated mechanism on them (label-free consistency and a first look). The correction refit (section 2.6) ran the shipped gate, the forced carve and plane closing on the four cells against the weighed truth. The noise study (section 2.5) placed the two scans beside simulated plates matched on noise alone, and also with the chain's own masks in both orders. The coverage study (section 3.3) removed arcs of frames from the plate scan.

**Result.** The four cells, in mL with the signed error against the weighed truth in brackets (the shipped gate carved in all four):

| scan | item | weighed truth | shipped gate | forced carve | plane closing | noise estimate, mm |
|---|---|---|---|---|---|---|
| plate | kiwi | 90.5 | 98.8 (+9.2) | 98.8 (+9.2) | 95.3 (+5.3) | 2.30 |
| plate | sweet potato | 252.0 | 258.0 (+2.4) | 258.0 (+2.4) | 247.7 (-1.7) | 2.30 |
| towel | sweet potato | 252.0 | 248.7 (-1.3) | 248.7 (-1.3) | 221.3 (-12.2) | 4.49 |
| towel | kiwi | 90.5 | 90.0 (-0.5) | 90.0 (-0.5) | 80.2 (-11.3) | 4.49 |

* Over the four cells the shipped gate (equal to the forced carve here) has a mean signed error of +2.4 % and a median absolute error of 1.8 %, plane closing -5.0 % and 8.3 %, a single global bias -6.9 % and 8.3 %: the ranking of the simulation is reversed, and the simulated over-estimate of +7 to +18 % is not seen.
* The up direction: the fused table normal lies 0.18 degrees (plate scan) and 0.28 degrees (towel scan) from the ARKit up axis after the shipped refinement, and the 2-degree gravity gate fired in 0 of 70 pipeline runs, so the simulator's 2-degree up error is an artefact of the simulator as far as two scans can say. The ring support under the items lies 8.5 and 10.2 mm (plate scan, kiwi and sweet potato) and 4.4 and 5.3 mm (towel scan) above the fused plane, and the shipped flat-dish lift is 6.3 and 5.4 mm (plate) and 5.0 and 5.0 mm (towel): the simulated 4 to 11 mm is reproduced in size.
* The learned correction does not transfer: on the weighed items it lowers every volume to 21 to 31 % below the truth, a median absolute volume error of 24.2 % corrected against 1.8 % raw (four cells). The dish-fit arm declined on the plate scan and fitted a rim to the paper towel (rim height 17.9 mm), lowering the volumes by 7.8 and 6.3 %. The pose and depth arms move the volumes by -1.3 to +4.2 % (kiwi) and -0.8 to +1.6 % (sweet potato) against the shipped refinement (one subset of 48 frames per scan, run-to-run CV about 1 %): no detectable benefit or harm. COLMAP registered 48 of 48 frames in both arms of both scans and matched ARKit to 0.9 to 3.2 mm and 0.34 to 0.76 degrees; gains from more frames saturate at about 48 frames.
* Against simulated plates matched on noise alone, in the scan with noise estimate 2.30 mm the carve-minus-plane gap of the two items (1.05 and 1.54 mm) lies inside the simulated quartiles [0.86, 2.49] around the median 1.71 mm, and in the scan with 4.49 mm the gap (2.99 and 4.07 mm) lies inside [1.77, 4.29] around 2.79 mm. Each scan as a whole is shifted in both estimators together: the first scan sits above the simulated median by 1.45 mm in the carve's layer and 1.70 mm in plane closing's, the second below it by 1.73 and 2.47 mm. With the chain's own masks, in both orders, the gap of the eight rows lies between 1.55 and 4.05 mm and inside the simulated quartiles of its window in all eight.
* The coverage study removed arcs of frames from the plate scan: with a 150 degree sector removed, plane closing moves by +2.3 and +2.7 points against a predicted -10, and the paper-towel scan is a support-surface case and not a plated scene (section 3.3).

**Label.** Exploratory (the scans were looked at when the rules of the later studies were written, and no rule declared before the data applies to them); an anecdote of four cells, not a test.

**What it means and what limits it.** The real-scan check's own list. It supports: the absence of the gravity-gate mechanism on the real ARKit scans, the size of the real support lift, that the shipped pipeline is within a few per cent of the handbook-density volumes on this one meal, that more than about 48 frames do not reduce the spread between frame subsets, that SfM runs on real food frames, and that the learned correction is harmful on these items. It does not support: any accuracy claim (two scans, four scan-item pairs, handbook-density truth, volume not measured); any claim about other foods, plates, bowls, lighting or phones; any claim about the gain of an arm smaller than about 4 % (the run-to-run CV is about 1 % but the between-scan standard deviation about 5 %). The noise study's reading is that the real scans cannot rank the estimators in either direction, and the simulated estimators agree with them in the size of the carve-minus-plane gap at a given noise level; the blend of section 1.1 is neither supported nor contradicted by them. The refit study lists possible reasons for the missing simulated over-estimate, none tested: two compact solid items against 150 or more varied simulated objects, a towel that is not a dish, real depth noise and pose drift smaller than the simulated ones, the handbook-density truth. The real-scan check also lists what cannot be concluded: whether the simulated pose-drift model is quantitatively right; whether the gate would fire on longer, hand-held, lower or less textured scans (these scans have 14 to 19 s and 51 to 86 degrees of elevation, one device); the real accuracy of the pipeline, including the +9.2 % of the kiwi on the plate (a kiwi's density can be 0.95 to 1.05 g/mL, which is +-5 % of the truth by itself); and whether the 5 to 8 % difference between the two scans of the same items comes from the support, the coverage or the noise.

**Sources:** `docs/REAL_CHECK.md` (`60b1a7c6`); `docs/CORRECTION_REFIT.md` (`5a3ee908`); `results/corrfit_real/real_table.md` (`0c11e451`); `docs/FULL_PLATES_NOISE.md` (`44fbf990`); `results/fullplates/noise/t6_real_cells.csv` (`6e3544b4`); `results/fullplates/noise/t6_real_shift.csv` (`6e3544b4`); `results/fullplates/noise/t6_chain_masks.csv` (`6e3544b4`); `docs/COV_GAP.md` (`e26bb23f`); sections 0 and 4 to 5 of the first document, F.3 and F.5 of the second, sections 9 and 12 of the fourth.

### 5.2 The weighed session that was designed and not held

**Question.** The session was designed to answer whether the pipeline's volume is unbiased on real plated meals: its primary claim was "average volume bias within +-5 %", with "within +-3 %" a secondary claim decided by the same rule.

**Design.** A protocol and a pre-registration were written before any new real scan existed (2026-12-03, amended 2026-12-04): plates only, 12 plates with 2 items each (24 items), 2 empty-plate controls and 1 calibration object, per plate 3 guided scans and 1 free scan (56 scans, about 6.6 hours), volume by water displacement, no packaged foods (so the session had no independent calorie truth), and a one-command analysis that was rehearsed.

**Result.** None. On 2026-12-06 the owner decided that real data would not be used; the note of that date in the pre-registration records that the weighed session of the pre-registration will not be held and that the thesis is evaluated on simulated data only. No number of the session exists, and none of this file's results is a real-world accuracy.

**Label.** Not applicable (no data).

**What it means and what limits it.** The claim that the volume stage is unbiased on real meals is not tested by the project: the real evidence is the four cells of section 5.1, whose truth is a mass over a handbook density. The design, the pre-registration and the analysis code are kept as a record (`docs/REAL_SESSION.md`, `docs/REAL_SESSION_PREREG.md`, `docs/REAL_SESSION_RUN.md`).

**Sources:** `docs/REAL_SESSION.md` (`c3ffc393`); `docs/REAL_SESSION_PREREG.md` (`dbfec3e9`); the status line and the decisions of 2026-12-04 of the first, the note of 2026-12-06 of the second.

## 6. Negative and null results

Every study of this file whose outcome was "no gain", "not confirmed" or "rule not met", with what was hoped, what came out and where it is written. The numbers are those of the subsection named in the first column; the label of each result is the one given there.

| study | what was hoped | what came out |
|---|---|---|
| The blend with the chain's own masks (section 1.2) | the blend, which beat the shipped gate with true masks, carries over to the chain's masks | neither arm holds: the blend fails condition 1 (score difference -2.055 [-5.240, +0.381], upper end not below 0) and plane closing fails conditions 3 and 5; an independent re-derivation reproduces the verdict (section 7) |
| The blend on the two weighed real scans (sections 1.1, 5.1) | the blend improves on the shipped gate on real food | not supported: over the four cells the shipped gate has +2.4 % mean signed error and 1.8 % median absolute error, plane closing -5.0 % and 8.3 % |
| The volume dial on single foods (sections 1.6, 2.1) | a configuration at or below the 5 % target, and one that beats plane closing | none of the 3600 configuration rows has an in-sample score of 5 or below (lowest 6.8 [5.4, 15.6] % for all items), and none is below plane closing outside the noise |
| Silhouette-vote carving (sections 1.6, 2.1) | silhouette votes added to the carve beat plane closing | no: the best are blends that are plane closing with a small correction, 6.7 [4.2, 13.5] % against 7.7 %, difference -1.0 [-2.9, +2.6] |
| The size policy (section 2.2) | a label-free policy per item beats the shipped gate | none: each of six policies broke a guard and the rule returned the shipped gate |
| Full plates, stage 3: a layer correction (section 2.4) | removing a layer estimated from the item's footprint beats the best estimators | no layer arm: the best three score L3 12.44, L4 12.66 and L5 12.45 against 12.70 for plane closing |
| Recombining by noise or height (section 2.5) | choosing the estimator by the scan's noise estimate or the item's height gains | little headroom, in sample: -0.1 to +0.8 points on the decision cells under the iPhone model, 0.0 to +0.1 under the second sensor model |
| The segmentation and naming package (section 1.4) | the better segmentation and naming lowers the volume error | no detectable effect on volume: segmentation and naming package only +0.2 [-0.2, +1.3] points (the interval allows 0.2 points of gain and 1.3 of harm); the volume effect is carried by the capture change |
| The gain on the second sensor model (section 1.4) | the first sealed test's gain holds on the other simulated sensor | it shrinks to -1.6 [-3.3, +0.6] and -0.5 [-2.7, +1.7] points against -5.1 [-6.7, -3.2] on the iPhone model, intervals that include 0 |
| True masks instead of SAM masks (section 1.5) | better masks lower the volume error | replacing the SAM masks by ground-truth instance masks changes nothing (+0.7 [-4.5, 2.8] points) |
| The single-food benchmark (section 1.6) | a configuration reaches the 5 % target on held-out single foods, and the benchmark establishes an arm with true masks | the target is not met and the statement is not established with true masks (the held-out numbers are quoted in section 1.6) |
| Learned volume models (section 2.6) | a new model beats the frozen correction | no: all within about 1 point of it, and the floor is about 26 % in distribution against the 10 % target |
| The refit's held-out headline (section 2.6) | 9.7 % on unseen categories | withdrawn: the best of six model families looked at after the rule had picked another, family-clustered interval against no correction -14.9 [-21.4, +0.3] |
| Seeing both estimators in a learned correction (section 2.6) | the dual correction beats a single global bias | "NOT supported": dual refit -1.57 [-3.39, +0.64] against the global bias |
| Single-image 3D features in the correction (section 2.6) | extra columns lower the error | null by the declared rule: -0.10 [-1.86, +1.76] with true masks, -1.41 [-4.61, +1.39] with SAM masks in the first repeat |
| Bayesian fusion (section 2.7) | a lower volume error, an uncertainty that predicts the error, better frames, a stop rule | volume 17.6 [13.4, 20.7] against 16.6 [12.6, 22.6] at shipped poses; rank correlation with the error 0.10 [-0.11, 0.29]; information gain not better than uniform spacing; "No rule qualified" |
| The dish surface (section 2.8) | a better dish fit lowers the volume error | the best pre-declared arm -2.9 [-5.2, +0.1] on development (nothing adopted by the rule), -2.6 [-6.9, -0.1] on the test and -1.8 [-4.2, +0.7] with SAM masks |
| The low-ring capture (section 3.1) | the added ring lowers the error at shipped poses | "INCONCLUSIVE": -2.3 [-9.9, 2.5]; complete coverage is worse at shipped poses (+5.6 [-2.9, 18.8] and +6.1 [-3.9, 17.8]) |
| Three-capture consensus (section 3.2) | the median of three captures clearly lowers the error | -0.77 [-1.66, +0.04], p = 0.0680, and the small common over-estimate stays |
| The coverage gap (section 3.3) | plane closing loses volume when a sector is not scanned | rejected on the real scans: +2.3 and +2.7 points against the predicted -10 |
| The simulated front depth sensor (section 3.4) | TrueDepth gives a better volume than the rear LiDAR | -0.8 to +4.6 points with SAM masks and -0.7 to +1.0 with true masks, every interval includes 0 |
| Pose and depth refinement arms (section 3.5) | better poses or smoother depth lower the volume error | every paired interval includes 0 (the best, f1, -1.9 [-7.2, 0.5]; the frozen depth arm on the test scenes -0.2 [-3.3, 4.6]) |
| Gaussian-splat reconstruction (section 3.6) | poses and depth from a reconstruction lower the error | poses -0.8 [-5.0, +1.8]; rendered depth +2.2 [-3.3, +6.4], worse; SAM 3 on novel splat views +14 and +21 points |
| Multi-view stereo geometry (section 3.7) | MVS depth and the VolE method transfer | MVS only +27.1 [+0.5, +44.9] worse; the published 1.2 % was not reproduced (14.5 % on the real Foodkit scenes) |
| The earlier SAM 3D methods (section 4.1) | a SAM 3D arm beats plane closing on single foods | verdict WORSE: 11.5 [7.1, 22.5] against 7.7, difference 3.8 [0.0, 10.9]; on the held-out objects none of three frozen arms beats the blend (-1.5 [-6.8, +2.2], +1.4 [-4.6, +5.4], +5.4 [-5.1, +10.0]) |
| The true shape through the composition (section 4.2) | the true shape composed with the scan beats plane closing | -0.7 [-4.8, 3.9] against plane closing; the midterm's extent step costs 13 to 20 % |
| The thin-sheet prior, first class (section 7.1) | the class as first declared captures the target food | it holds four names, none of them "tortilla chips"; the rule fails conditions 1 and 3 (development: the class was amended after the prior table was read and the amended class holds; PENDING: the record is being written) |
| A learned density or mass model (results of the mass study) | the learned model beats the density table | no: table 19.9 % against learned 23.4 %, difference +3.5 [-0.7, +7.7] |

**Sources:** `docs/FULL_PLATES.md` (`e6ea0968`); `results/fullplates/stage1/decision.json` (`5203abe6`); `results/fullplates/stage1/core.json` (`5203abe6`); `results/fullplates/stage1/cells.csv` (`5203abe6`); `results/fullplates/stage1/plates.csv` (`5203abe6`); `results/fullplates/stage1/hold_cells.csv` (`fa924a3f`); `results/fullplates/stage1/hold_plates.csv` (`fa924a3f`); `results/fullplates/stage1/hold.json` (`fa924a3f`); `results/fullplates/stage1/TABLES.md` (`fa924a3f`); `results/fullplates/indep_stage1/report.md` (`76f28737`); `docs/FULL_PLATES_CHAIN.md` (`42f7682d`); `results/fullplates/stage2/decision2.json` (`98605fab`); `results/fullplates/stage2/cells2.csv` (`98605fab`); `results/fullplates/stage2/plates2_val.csv` (`98605fab`); `results/fullplates/stage2/cost2.csv` (`98605fab`); `results/fullplates/stage2/extras2_val.csv` (`98605fab`); `results/fullplates/stage2/hold2_cells.csv` (`f04d2510`); `results/fullplates/stage2/hold2.json` (`f04d2510`); `results/fullplates/stage2/score2.json` (`98605fab`); `results/fullplates/stage2/TABLES_CHAIN.md` (`42f7682d`); `docs/FULL_PLATES_NOISE.md` (`44fbf990`); `docs/CONFIRM_ANATOMY.md` (`7d74837c`); `results/fullplates/stage1/strata_band.csv` (`5203abe6`); `results/fullplates/stage2/strata2_band.csv` (`98605fab`); `results/fullplates/noise/t1_small_items.csv` (`6e3544b4`); `results/confirm_anatomy/q1_size_contribution.csv` (`7d74837c`); `results/confirm_anatomy/q1_family_contribution.csv` (`7d74837c`); `docs/CONFIRM_PREREG.md` (`c84cc05f`); `docs/CONFIRM_RESULTS.md` (`00af5dab`); `results/confirm/main/summary.json` (`8e9187b6`); `results/confirm/main/summary.md` (`8e9187b6`); `results/confirm/variants/variants.json` (`8dcc0932`); `docs/VOLUME_ORACLE_LABELS.md` (`42046ca8`); `docs/SURFACE_BIAS.md` (`c7689426`); `results/surfbias/dev/budget.json` (`8bb04ca7`); `results/surfbias/dev/budget.md` (`8bb04ca7`); `docs/MF3D_SINGLE.md` (`6e9b4dc3`); `docs/VOL_DIAL.md` (`18e56698`); `docs/VOL_DIAL_R2A.md` (`d1642849`); `docs/VOL_DIAL_F7.md` (`4e976bf1`); `results/voldial/round2a/tables/ranked_all.csv` (`ad512479`); `results/mf3d/arms/cat/summary.json` (`c5c3eea1`); `docs/SIZE_POLICY.md` (`a1b748fc`); `results/sizepolicy/decision.txt` (`96ec332d`); `results/fullplates/stage1/thickness.csv` (`5203abe6`); `results/fullplates/indep_stage3/report.md` (`52140fbe`); `results/fullplates/noise/t2_sigma_bins.csv` (`6e3544b4`); `results/fullplates/noise/t5_slopes.csv` (`6e3544b4`); `results/fullplates/noise/t4_headroom.csv` (`6e3544b4`); `results/fullplates/noise/t6_real_shift.csv` (`6e3544b4`); `docs/VOLUME_MODEL.md` (`7d317682`); `docs/CORRECTION_REFIT.md` (`5a3ee908`); `docs/CORRECTION_REFIT_AUDIT.md` (`4d56cec1`); `results/corrfit_audit/heldout.md` (`4d56cec1`); `results/corrfit_audit/loco.md` (`4d56cec1`); `results/corrfit_dual/study/study.md` (`524722d4`); `results/corrfit_dual/study/study_cond.md` (`524722d4`); `results/corrfit_policy/policy.md` (`17dc8fb4`); `results/corrfit_real/real_table.md` (`0c11e451`); `results/corrfit/s3d/s3d.md` (`683f936f`); `results/corrfit/extra/extra.md` (`683f936f`); `docs/BAYES_FUSION.md` (`5c3307be`); `results/bayes/dev_a/part_a_mc.md` (`cfad7719`); `results/bayes/dev_b/part_b.md` (`cfad7719`); `results/bayes/c1_dense/c1.md` (`cfad7719`); `results/bayes/c1_lrT2/c1.md` (`cfad7719`); `results/bayes/c1_lrT2sel/c1.md` (`ba777ad9`); `results/bayes/c3/c3_report.md` (`cfad7719`); `results/bayes/lowring/lowring_c2.md` (`cfad7719`); `results/bayes/nbv/nbv_report.md` (`cfad7719`); `results/bayes/corr/corr.md` (`cfad7719`); `results/bayes/c3/t6_summary.json` (`008cff50`); `docs/DISH_SURFACE.md` (`ca8cca95`); `results/surfbias/dish/dish.md` (`289be0da`); `results/surfbias/dish/dish.json` (`289be0da`); `docs/LOW_RING.md` (`290a220f`); `results/lowring/dev/summary.md` (`d6d766d6`); `results/lowring/dev/summary.json` (`d6d766d6`); `docs/VAL_REPEAT.md` (`18059c63`); `results/valrep/consensus/consensus.md` (`18059c63`); `results/valrep/consensus/consensus.json` (`18059c63`); `docs/COV_GAP.md` (`e26bb23f`); `results/covgap/real/verdict.json` (`60e58858`); `results/covgap/support/verdict.json` (`ebc44765`); `results/covgap/sim/sim_gap_changes.csv` (`8b44b0d4`); `results/covgap/sim/sim_gstar.json` (`050b0e4b`); `results/covgap/sim/sim_t0_gaps.json` (`050b0e4b`); `docs/TRUEDEPTH_SIM.md` (`9e5bcb60`); `docs/POSE_DEPTH_REFINE.md` (`1ba24bbb`); `results/posefix/step1/report.md` (`34149863`); `results/posefix/step3c/report_dev.md` (`b7056ea5`); `results/posefix/step3c/report_test_e_dn.md` (`58593b03`); `results/posefix/step3c/v3b/score_frozen_arms.md` (`6a3d3ac9`); `docs/GS_RECON.md` (`0e216178`); `docs/SPLAT_FUSION.md` (`4363de0a`); `results/gsr/dev25/score_S1/score.md` (`12698220`); `results/splat/A/A_scores.md` (`b5a0042b`); `results/splat/C/C_scores.md` (`b5a0042b`); `docs/VOLE_MVS.md` (`cd59d354`); `results/mvsgeo/synthetic_A/report.md` (`cd59d354`); `docs/S3D_EASY.md` (`6278c965`); `results/s3deasy/score/summary.json` (`046f465a`); `results/s3deasy/score/tables.csv` (`046f465a`); `results/s3deasy/frozen_s3d.json` (`1ec66a28`); `docs/S3D_FIT.md` (`841814bd`); `results/s3dfit/stage2/gate_summary.json` (`60be4fc8`); `docs/S3D_FIT_METHODS.md` (`de3a8266`); `results/s3dfit/stage2/fit_gates_run1.json` (`c7986952`); `results/s3dfit/stage2/fit_gates_run2.json` (`4baf8c9a`); `results/s3dfit/stage2/run2_readouts.json` (`a381d471`); `results/s3dfit/stage2/dw_meshes_tables.md` (`e7260895`); `results/s3dfit/stage2/dw_synth_tables.md` (`78c3f927`); `docs/REAL_CHECK.md` (`60b1a7c6`); `results/fullplates/noise/t6_real_cells.csv` (`6e3544b4`); `results/fullplates/noise/t6_chain_masks.csv` (`6e3544b4`); `docs/REAL_SESSION.md` (`c3ffc393`); `docs/REAL_SESSION_PREREG.md` (`dbfec3e9`); `results/mass_model/RESULTS.md` (`08f38f0d`); `results/fullplates/indep_stage2/report.md` (`6ec62cc3`); `results/fullplates/thin/decision4.json` (`f725f671`); `docs/FULL_PLATES_THIN.md` (`50990f58`); `results/s3dfit/synth/tables_A/dnh_fire_input.csv` (`cb673ce4`).

## 7. Pending results

A slot names the file its numbers will come from. It is replaced by a result in the shape of the other subsections once the file exists and the document section is written; where a file already exists, the result is written here.

### 7.1 The thin-sheet prior (stage 4 of the full plates)

**Status.** The decision record exists (`results/fullplates/thin/decision4.json`). PENDING: the record is being written (section 3 onward of `docs/FULL_PLATES_THIN.md`); the document's status line still reads "declaration only".

**Question.** Does a thickness prior taken from general knowledge by the item's name, applied only to foods that are thin sheets with air under them, lower the volume error on plates without harming the other foods, with the true names and with the chain's names? The prior comes from two language models given the name and nothing else; no number is fitted.

**Result so far (from the decision record).** As first declared (the arm T) the class S holds four names, all given only by the chain (crisps, potato chips, potato crisps, taco shell); "tortilla chips", the food the stage was declared for, is not in it: both models call it a sheet (confidence 0.94 and 0.99) with a typical thickness of 1.5 and 1.4 mm, but one says a chip lies flat. Expectation (a), written beforehand, failed and (b) held. By amendment A3 (2026-12-06, after the prior table was read and before any volume of the arm was computed) the class S2 adds tortilla chips (the arm T2). The record says: the class as first declared does not hold by the stage's rule (conditions 1 and 3 fail: no item of the decision cells G is affected, and more of the affected items of the cells K get an error worse by more than 10 points than the limit of a quarter allows); the changed class T2 holds by the rule for both base arms, affects items of the cell G and meets the five conditions of stage 2 for the blend only (plane closing fails conditions 3 and 5), so only T2 on the blend is "offered as primary before the HOLD step" (`docs/FULL_PLATES_THIN.md` sections 0, 1.3 and A3; `results/fullplates/thin/decision4.json`).

**Label.** Development: the document states that all plates used there have been looked at before. The class change after the prior table was read is declared as such by the amendment.

PENDING: the record is being written (`docs/FULL_PLATES_THIN.md` section 3 onward: the results written out with their tables, the HOLD step on the held-out families with its second gate, expectation (g)).

### 7.2 The independent check of stage 2 (written as a result)

The report exists (`results/fullplates/indep_stage2/report.md`). A second hand re-derived stage 2 (section 1.2) with its own code, using numpy and pandas only and without opening the first worker's module. The verdict of the rule is reproduced: the blend does not hold (it fails condition 1 only, upper end of the family-clustered interval 0.3809, not below 0) and plane closing does not hold (it fails conditions 3 and 5, condition 3 by 0.00131 points on the iPhone model at 80 mL and above, condition 5 by 0.2187 points); neither arm is named primary for the chain's masks. Of 69237 pairs compared with stage 2's committed files, 58768 numeric pairs agree to 1e-9 and 10469 text or flag pairs are equal, 0 are different. Label: independent re-derivation of development rows (not a new test). The report's discipline log lists what was opened and what was not; two readings of the checker that first disagreed with the first worker's (intervals of strata, a tie rule) are the checker's own slips.

**Sources:** `results/fullplates/indep_stage2/report.md` (`6ec62cc3`); `results/fullplates/thin/decision4.json` (`f725f671`); `docs/FULL_PLATES_THIN.md` (`50990f58`).

### 7.3 The fitted single-image 3D candidates

PENDING: the record is being written (`results/s3dfit/stage2/fit_verdict.json` and section 2.1 of `docs/S3D_FIT.md`). What this file holds is in section 4.4 (the gates of both runs and the double-wall finding); the expectation recorded before the scoring is that the verdict is NULL or WORSE.

### 7.4 The second sealed test

PENDING, always a slot: the second sealed test (CONFIRM-2) has not been scored. Only its capture records exist (`results/confirm2cap/`: counts and file names), and nothing of the set is read for this file. Its numbers will come from the sealed scoring record of that test, which does not exist yet; the pre-registration, the frozen configuration and its sealed scoring are to be written there.

## 8. Open questions and what is not recorded

**Not recorded in the tables of this file.** No confidence interval was computed for space carving in the cell tables of the studies, so the tables of section 1 print "n/a". No per-plate totals of the decision items with the chain's masks are recorded outside the validation plates. The family-clustered and scene-clustered intervals of strata are drawn over the clusters of the whole unit, not inside the stratum.

**Not recorded or not done in the source studies.**
* The cause of the difference between the correction fitted on SAM-mask rows and the one fitted on true-mask rows (section 2.6) is "not diagnosed" by the document; the single confirmation on at least 20 unseen families that the audit asks for has not been run; the learned-volume-model study and the front-sensor study carry no label of their own, so the labels of sections 2.6 and 3.4 are assigned by the kit's rule.
* The drift-per-time model that would separate the pose-drift penalty of long scans from coverage (section 3.1) was not built, and the SAM-mask replay of the low-ring study was not run; the true contact surface of the paper-towel scan (section 3.3) was not measured; there is no real TrueDepth data (section 3.4) and no pose ground truth for real scans (section 3.5).
* The complete-coverage pool of the Bayesian fusion study and the high-bias level of the second sensor model are listed as not run (section 2.7); the faithful Foodkit run of the multi-view study was not completed (section 3.7).
* The 29 test scenes of the segmentation benchmark (101 items) were scored by several studies before and after the two reported in sections 2.8 and 3.5, and no scoring of them carries the label "sealed test (held-out, first use, not hash-sealed)" in this file. The end-to-end baseline (`docs/KCAL_E2E_BASELINE.md`: the 57 crowded scenes, with the development and test split "not applied") and the learned-volume-model study (`docs/VOLUME_MODEL.md`: the same 57 scenes as a held-out set) were committed on 2026-12-02 before the heat-map study's frozen test of the same evening; neither had a rule fixed beforehand for these scenes as a test (the baseline did not apply the split and tuned nothing; the volume-model study declared its models and metrics beforehand but states no decision rule and no held-out set), and `docs/NAME_3D.md` lists five later uses. Every use of these scenes is therefore development (the author of each study may have called its own run a test).
* The scoring of the fitted single-image 3D candidates, the results sections of the thin-sheet document and the second sealed test are pending (section 7).
* The real evidence is four cells whose truth is a weighed mass over a handbook density; the weighed session that was designed to replace it was not held (section 5).

**Disagreements between documents** (each with both places; the kit quotes both and decides nothing).
* `docs/FULL_PLATES_CHAIN.md` has a status line that reads "declaration only" while its sections 3 to 7 hold the results (2026-12-06); sections 3 to 7 supersede the status line (section 1.2).
* `docs/FULL_PLATES.md` section 13 says that stage 3 has not been re-derived by an independent worker, while its sections 14 and 15 and `results/fullplates/indep_stage3/report.md` record that it was; sections 14 and 15 supersede section 13 (section 2.4).
* `docs/FULL_PLATES_THIN.md` has a status line that reads "declaration only" and says no volume of the arm has been computed, while the decision record `results/fullplates/thin/decision4.json` was committed afterwards (2026-12-06); the record is the later source (section 7.1; PENDING: the record is being written).
* The mask cost in stage 2: expectation (b) quotes chain minus true masks on the iPhone model as -0.17 for the shipped gate (score medians over all items with missed counted), while `cost2.csv` gives -0.19 (found items that have a stage-1 row, "all" band): different populations, both stated, and the same holds under the second sensor model (note of table T-V2c, section 1.2).
* The development scenes of the single-food set are 46 scenes in 21 categories in the volume-dial rounds and 51 in 22 in the pipeline benchmark after five scenes were added (section 1.6).
* The size-policy study rejected plane closing by an absolute bias bound, while the stage-1 study replaced that guard by "no more biased than the gate" before its numbers (section 2.2); the `reason` line of the size-policy decision record says that no other policy is better by more than 0.5 points, a statement that the study's own note limits to the policies still in the list at that point.
* On the shipped learned correction: `docs/VOLUME_MODEL.md` (2026-12-02) recommends keeping it, while `docs/CORRECTION_REFIT.md` section B.8 (2026-12-03) recommends not shipping it for plated scenes; the sets and the masks differ (section 2.6).
* `docs/CORRECTION_REFIT.md` section F.4 gives the development set of the policy table as 29 scenes and 93 items, while its section F.5 speaks of 57 scenes and 93 items; the document does not say how the two relate (section 2.6).
* `docs/S3D_FIT_METHODS.md` section 7 prints an unrendered placeholder where the firing rate of the do-no-harm rule should stand; the number is in a table file of the study (section 4.3).

**Open questions the evidence does not settle.** Which estimator is right on real food: the two real scans point in opposite directions and the weighed session was not held. Whether a coverage gap or the noise explains the paper-towel scan's loss of plane closing (the two are confounded in every data set). Whether the thin-sheet prior holds on the held-out families (PENDING: the record is being written). Whether the fitted single-image 3D shapes beat the blend (pending). How the frozen configuration performs on the second sealed set (pending).

**Sources:** `docs/FULL_PLATES.md` (`e6ea0968`); `docs/FULL_PLATES_CHAIN.md` (`42f7682d`); `docs/FULL_PLATES_NOISE.md` (`44fbf990`); `docs/CONFIRM_ANATOMY.md` (`7d74837c`); `docs/CONFIRM_PREREG.md` (`c84cc05f`); `docs/KCAL_E2E_BASELINE.md` (`45c38e3a`); `docs/NAME_3D.md` (`d98c990e`); `docs/HEATMAP_CONSENSUS.md` (`9e32d07d`); `docs/CONFIRM_RESULTS.md` (`00af5dab`); `docs/VOLUME_ORACLE_LABELS.md` (`42046ca8`); `docs/SURFACE_BIAS.md` (`c7689426`); `docs/MF3D_SINGLE.md` (`6e9b4dc3`); `docs/VOL_DIAL.md` (`18e56698`); `docs/VOL_DIAL_R2A.md` (`d1642849`); `docs/VOL_DIAL_F7.md` (`4e976bf1`); `docs/SIZE_POLICY.md` (`a1b748fc`); `docs/VOLUME_MODEL.md` (`7d317682`); `docs/CORRECTION_REFIT.md` (`5a3ee908`); `docs/CORRECTION_REFIT_AUDIT.md` (`4d56cec1`); `docs/BAYES_FUSION.md` (`5c3307be`); `docs/DISH_SURFACE.md` (`ca8cca95`); `docs/LOW_RING.md` (`290a220f`); `docs/VAL_REPEAT.md` (`18059c63`); `docs/COV_GAP.md` (`e26bb23f`); `docs/TRUEDEPTH_SIM.md` (`9e5bcb60`); `docs/POSE_DEPTH_REFINE.md` (`1ba24bbb`); `docs/GS_RECON.md` (`0e216178`); `docs/SPLAT_FUSION.md` (`4363de0a`); `docs/VOLE_MVS.md` (`cd59d354`); `docs/S3D_EASY.md` (`6278c965`); `docs/S3D_FIT.md` (`841814bd`); `docs/S3D_FIT_METHODS.md` (`de3a8266`); `docs/REAL_CHECK.md` (`60b1a7c6`); `docs/REAL_SESSION.md` (`c3ffc393`); `docs/REAL_SESSION_PREREG.md` (`dbfec3e9`); `docs/FULL_PLATES_THIN.md` (`50990f58`); `results/fullplates/thin/decision4.json` (`f725f671`); `results/fullplates/indep_stage3/report.md` (`52140fbe`); `results/fullplates/stage2/cost2.csv` (`98605fab`); `results/sizepolicy/decision.txt` (`96ec332d`).
