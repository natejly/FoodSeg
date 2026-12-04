# Gate-fixed twins, offline part (PAR / posereal side task)

Script: `results/par_posereal/scripts/gate_fixed_offline.py` (all numbers below are its output, `gate_fixed_offline.json` holds them; statistics by import of `eval.lowring_agg`: 2000 scene resamples, seed 0).
Scope: plates only (21 scenes, 66 items), DEV, GT masks, correction off, simulated `iphone_v2`. Evidence labels: [C] committed file, [U] uncommitted read-only file (`/home/nate/data/foodseg_main/lowring/`), [S] committed copy of a local scratch run.

## Summary

* **Task 1: the table cannot be computed offline for T2, T6s, T6 at rung B.** Every item row holds one volume, the one of the estimator the gate chose; no file holds the other (section 1). Only T0 has both (committed dual-estimator run of the same scans): median strict APE / signed bias at rung B, shipped gate 13.6 / 10.6, always carve 18.8 / 18.7, always plane 9.4 / -4.7 % (66 items, section 1.4). At rungs P and NP every item of every arm is on the carve path, so always carve = shipped there and the published contrasts (T6 - T2: P -0.3 [-2.2, 1.2], NP -0.2 [-1.0, 0.4]) are the always-carve contrasts without pose error.
* The reproduction gate holds: the shipped-gate rows through `eval.lowring_agg` equal `summary.json` (max difference 0e+00) and the 9 rows of docs/LOW_RING.md section 1.1 as text.
* What the shipped rows already show at B (section 1.5, descriptive): the T2 scenes that flipped to plane gain (18.8 -> 4.0 median APE); at T6 / T6s the scenes that stay on carve change little (median Delta +2.9 / +3.9, intervals include 0), the flipped scenes swap a +20.7 % median bias for a -22.3 % one (T6) with little change of the median APE (20.8 -> 22.3), and the scenes that were already plane under T0 and stay plane lose most (median item APE change +15.5 at T6, +23.1 at T6s). The rows cannot say what carve would have done there.
* **Task 2, the gate** (`volume.py:585-598`): carve iff at least 8 views, largest azimuth gap about the food centre at most 210 deg, sigma in [0.3, 12] mm; one decision per scan; sigma (`volume.py:553-572`) = 1.4826 x median |observed - predicted table depth| about zero within +-20 mm of the fitted support plane, pooled over ALL frames after the in-run pose refinement, no elevation filter. Every gate-off scene (46 of the 252 runs, all at rung B) is off because of sigma.
* **Sigma per arm** (stored, median over 21 plate scenes): rung B 7.35 / 10.08 / 13.52 / 13.14 mm for T0 / T2 / T6s / T6 (6 / 9 / 15 / 16 scenes above 12 mm); rung P (GT poses) 3.97 / 3.73 / 3.80 / 3.80 mm, none above 12 mm. B - P: 0.2 / 8.0 / 9.5 / 9.4 mm. All 22 flipped scene-arm cases have sigma at P below 5.2 mm. So the low frames do not raise sigma with GT poses; the rise at B is the pose error acting on the estimate.
* On T0 (committed dual table) sigma follows the tilt of the fitted plane (Spearman 0.79); 6 of 6 gate-off scenes have the 2-deg gravity fallback (median sigma 12.81 mm with it, 5.45 without): the gate's sigma is mostly a pose-frame statistic.
* **Recompute for frame subsets**: possible without a render. A runtime hook on `foodscan.volume.depth_noise_sigma` reproduces the stored sigma (T2: to 3e-13 mm) and gives sigma for the stock 24, the low 8 or an elevation split; demonstrated on the local pilot plates (section 2.4).
* **Forcing the estimator**: `--kw '{"volume": "carve"}'` on `eval.lowring_run` / `surfbias_run` / `par_posereal_run`; the dual-estimator arm used `volume=carve` through `eval.corrfit_dual_run --force-all`. Never `volume=plane` for a plane twin (it turns off the pose refinement).
* **Cost**: the run that completes task 1 for the shipped scans (dual runner, T2 / T6s / T6) 3.3 task-hours; the twins of A2 7.4 task-hours (9.3 with the section 7 margin).

## 1. Task 1: can the shipped-gate / always-carve / always-plane table be computed offline?

**No, not for T2, T6s and T6 at rung B.** The rows hold ONE final volume per item, the one of the estimator the gate chose; the other estimator was never run for that item. What exists:

* `results/lowring/dev/items.csv` [C]: columns `arm, rung, scene, id, name, kind, path, convexity, gt_ml, total_ml, ape, signed, hidden, far, bottom_vis, hidden_model, shell, top, side, support, neighbour, deep` (`total_ml` = V_final - V_gt of the shipped path; `path` = carve | plane). The other per-item files under `results/lowring/` (aside_all_dishes, aside_all_dishes_variants, dev, dev_variants: `items.csv`) have the same columns (flags: True, True, True, True; columns naming plane / carve / env: []); `pilot/` holds QA json and contact sheets only.
* The 252 plate run JSONs [U] (4 arms x 3 rungs x 21 scenes) carry 76 fields per item; the volume fields are `v_final_ml` (= `total_ml` + `gt_ml` to 0.0e+00 mL), `carve_raw_ml`, `survivors_ml`, `removed_by_carve_ml`, `shell`, `hidden_model`, `mesh_closing`, and truth-side `true_grid_ml`, `hull_ml`, `true_prism_waste_ml` (+ shape features `ft_*`, camera features `v_minel, v_el5, v_frac40, v_n`).
  - on a carve-path item (639 rows): `v_final_ml` = the carved volume (`carve_raw_ml` + `shell` + `hidden_model`); `survivors_ml` + `removed_by_carve_ml` is the candidate prism. The plane-closing volume is NOT stored: no field `volume_plane_ml`, `volume_envelope_ml`, `v_plane` exists (`has_plane_volume_on_carve_rows` = False); `run_meal` computes the envelope for every item (`volume.py:896-920`) but `surfbias_run` keeps only `volume_ml` and the carve fields (`surfbias_run.py:359-361`).
  - on a plane-path item (152 rows): `v_final_ml` = underside-corrected plane-closing volume; `carve_raw_ml` = `survivors_ml` is the cell-max cap prism with EVERY candidate kept (`removed_by_carve_ml` = 0 on all of them; max |carve_raw - survivors| = 0), because the carve never ran: the gate sets `carve_views = None` (`run_meal.py:279, 298-300`) and `surfbias_run.score_scene` fills `carve_raw_ml` with the cap prism (`surfbias_run.py:305-308`). The envelope is `v_final_ml - hidden_model`; no carved volume exists.
  - `kw` is `{}` in all 252 runs: no run forced an estimator. The gate decides per scan: 0 of 252 scene runs have mixed paths.
* The rungs do not substitute: at P (GT poses) and NP (GT poses, clean depth, carve forced by the rung, `volseg_run.py:43`) every item is on the carve path in every arm (table 1.3), but those are other sensing conditions, not rung B.
* Only T0 has both estimators at rung B: the dual-estimator run of the 40 DEV scenes (`results/corrfit_dual/dual_dev_items.csv` [C]) was made on the stock scans, which are the T0 scans; section 1.4.

### 1.1 Reproduction gate: the shipped-gate rows through `eval.lowring_agg` reproduce docs/LOW_RING.md section 1.1

`paired_delta` / `boot_stat` on `items.csv` against `results/lowring/dev/summary.json`: max |difference| over every printed point and interval limit (arms vs T0 and the T6-T2, T6s-T6 contrasts, 3 rungs) = 0.0e+00; the 9 rows of the table of docs/LOW_RING.md:148-156 compared as text: 0 mismatches.

| arm | rung | n | APE arm (T0 on the same items) | Delta APE [CI] | signed arm (T0) | Delta signed [CI] |
|---|---|---|---|---|---|---|
| T2 | B | 66 | 11.3 (13.6) | **-2.3 [-9.9, 2.5]** | 2.0 (10.6) | -8.5 [-16.4, -2.2] |
| T2 | P | 66 | 7.7 (10.3) | **-2.6 [-6.2, -0.6]** | 3.5 (9.3) | -5.8 [-9.7, -3.1] |
| T2 | NP | 66 | 4.4 (5.6) | **-1.2 [-4.4, 1.2]** | -2.8 (2.3) | -5.1 [-7.6, -2.5] |
| T6s | B | 65 | 19.2 (13.6) | **5.6 [-2.9, 18.8]** | -11.7 (10.0) | -21.8 [-40.7, -14.8] |
| T6s | P | 66 | 7.2 (10.3) | **-3.0 [-8.2, -0.4]** | 1.0 (9.3) | -8.3 [-12.1, -4.6] |
| T6s | NP | 66 | 4.3 (5.6) | **-1.2 [-4.4, 1.2]** | -3.5 (2.3) | -5.8 [-8.8, -2.8] |
| T6 | B | 66 | 19.7 (13.6) | **6.1 [-3.9, 17.8]** | -13.1 (10.6) | -23.7 [-42.7, -10.8] |
| T6 | P | 66 | 7.3 (10.3) | **-2.9 [-7.4, -0.4]** | 1.5 (9.3) | -7.7 [-11.7, -4.0] |
| T6 | NP | 66 | 4.2 (5.6) | **-1.4 [-4.7, 0.8]** | -3.2 (2.3) | -5.6 [-7.8, -2.4] |

### 1.2 Table: arm x gate policy (median strict APE % / signed bias %, scene-clustered 95 % intervals)

Shipped gate = the rows of 1.1. Always carve and always plane need a second run per item; `NOT COMPUTABLE` means no file holds it.

| arm | rung | n | paths carve / plane | shipped gate | always carve | always plane |
|---|---|---|---|---|---|---|
| T0 | B | 66 | 47 / 19 | 13.6 [9.6, 19.2] / 10.6 [5.4, 17.2] | 18.8 [13.0, 24.7] / 18.7 [12.6, 24.7] [C] | 9.4 [7.1, 14.0] / -4.7 [-7.9, -0.6] [C] |
| T0 | P | 66 | 66 / 0 | 10.3 [8.8, 16.2] / 9.3 [3.6, 13.8] | = shipped (all items carve, no flip) | NOT COMPUTABLE |
| T0 | NP | 66 | 66 / 0 | 5.6 [3.7, 8.2] / 2.3 [-2.2, 5.9] | = shipped (all items carve, no flip) | NOT COMPUTABLE |
| T2 | B | 66 | 36 / 30 | 11.3 [6.8, 16.2] / 2.0 [-4.0, 8.6] | NOT COMPUTABLE | NOT COMPUTABLE |
| T2 | P | 66 | 66 / 0 | 7.7 [5.9, 10.1] / 3.5 [-1.2, 7.6] | = shipped (all items carve, no flip) | NOT COMPUTABLE |
| T2 | NP | 66 | 66 / 0 | 4.4 [3.3, 5.8] / -2.8 [-5.1, -0.6] | = shipped (all items carve, no flip) | NOT COMPUTABLE |
| T6s | B | 65 | 15 / 50 | 19.2 [11.7, 31.6] / -11.7 [-30.0, -5.5] | NOT COMPUTABLE | NOT COMPUTABLE |
| T6s | P | 66 | 66 / 0 | 7.2 [5.0, 10.2] / 1.0 [-2.8, 4.9] | = shipped (all items carve, no flip) | NOT COMPUTABLE |
| T6s | NP | 66 | 66 / 0 | 4.3 [3.2, 5.9] / -3.5 [-5.2, -1.8] | = shipped (all items carve, no flip) | NOT COMPUTABLE |
| T6 | B | 66 | 13 / 53 | 19.7 [11.5, 31.7] / -13.1 [-29.9, -4.7] | NOT COMPUTABLE | NOT COMPUTABLE |
| T6 | P | 66 | 66 / 0 | 7.3 [5.4, 9.8] / 1.5 [-3.0, 5.2] | = shipped (all items carve, no flip) | NOT COMPUTABLE |
| T6 | NP | 66 | 66 / 0 | 4.2 [2.7, 5.5] / -3.2 [-4.7, -0.9] | = shipped (all items carve, no flip) | NOT COMPUTABLE |

Paired differences (points; negative = first arm better):

| contrast | rung | shipped gate: Delta APE [CI] | always carve | always plane |
|---|---|---|---|---|
| T2 - T0 | B | -2.3 [-9.9, 2.5] | NOT COMPUTABLE | NOT COMPUTABLE |
| T6 - T2 | B | 8.4 [0.7, 19.4] | NOT COMPUTABLE | NOT COMPUTABLE |
| T2 - T0 | P | -2.6 [-6.2, -0.6] | = shipped (no flip at this rung) | NOT COMPUTABLE |
| T6 - T2 | P | -0.3 [-2.2, 1.2] | = shipped (no flip at this rung) | NOT COMPUTABLE |
| T2 - T0 | NP | -1.2 [-4.4, 1.2] | = shipped (no flip at this rung) | NOT COMPUTABLE |
| T6 - T2 | NP | -0.2 [-1.0, 0.4] | = shipped (no flip at this rung) | NOT COMPUTABLE |

### 1.3 Path counts and flips against T0 (all flips are carve -> plane; they equal the audit `results/par_claims/lowring_recompute/01_main.json`)

| arm | B carve / plane | P carve / plane | NP carve / plane | flips vs T0 at B |
|---|---|---|---|---|
| T0 | 47 / 19 | 66 / 0 | 66 / 0 | - |
| T2 | 36 / 30 | 66 / 0 | 66 / 0 | 11 carve->plane, 0 plane->carve of 66 (equal to audit: True) |
| T6s | 15 / 50 | 66 / 0 | 66 / 0 | 31 carve->plane, 0 plane->carve of 65 (equal to audit: True) |
| T6 | 13 / 53 | 66 / 0 | 66 / 0 | 34 carve->plane, 0 plane->carve of 66 (equal to audit: True) |

### 1.4 T0 at rung B under the three policies (the only arm with both estimators; 66 plate items)

Source results/corrfit_dual/dual_dev_items.csv (columns dual_v_stock, dual_v_carve, dual_v_plane, true_vol_ml; rung B, GT masks, oracle names, correction off, pipeline_version ff8cacd5...). Reproduction: the dual run's stock volume equals the lowring T0 rung-B `v_final` to 4.9e-12 mL (max over 66 items), same item set (0 unmatched), same path (0 mismatches), same truth (max |diff| 0.0e+00 mL).

| policy | median APE [CI] | median signed [CI] | Delta APE vs shipped [CI] | Delta signed vs shipped [CI] | items better / worse |
|---|---|---|---|---|---|
| shipped | 13.6 [9.6, 19.2] | 10.6 [5.4, 17.2] | - | - | - |
| carve | 18.8 [13.0, 24.7] | 18.7 [12.6, 24.7] | 5.2 [0.0, 12.1] | 8.2 [1.3, 16.2] | 0.08 / 0.21 |
| plane | 9.4 [7.1, 14.0] | -4.7 [-7.9, -0.6] | -4.3 [-10.5, -0.0] | -15.3 [-21.2, -10.4] | 0.48 / 0.23 |

| T0 items where | items | scenes | shipped APE / signed | carve APE / signed | plane APE / signed |
|---|---|---|---|---|---|
| T0 gate chose carve | 47 | 15 | 17.2 / 16.9 | 17.2 / 16.9 | 9.3 / -3.2 |
| T0 gate chose plane | 19 | 6 | 9.7 / -7.0 | 25.7 / 25.7 | 9.7 / -7.0 |

On the stock scans the plane-closing estimator is not the worse one at rung B, and the gate sends plane-path scenes to it: forcing carve is not a neutral fix (it moves T0 itself); the twins isolate the gate, they do not repair it.

### 1.5 What the shipped rows already show at rung B (descriptive; groups are outcomes of the gate, so not the gate-fixed contrast)

Items grouped by (path under T0 -> path under the arm); the gate decides per scan, so every group is a set of whole scenes. APE medians with scene-clustered intervals (few scenes per group: wide); Delta = median APE arm - median APE T0 on the same items; volume change = 100 (V_arm - V_T0) / V_gt per item (median).

| arm | path T0 -> arm | items / scenes | APE arm (T0) [CI] | Delta APE [CI] | signed arm (T0) | item volume change % of V_gt [CI] | item APE change [CI] | share items worse | sum of item APE changes (share of the arm's total) |
|---|---|---|---|---|---|---|---|---|---|
| T2 | carve -> carve | 36 / 12 | 11.3 [4.7, 21.7] (13.0 [8.6, 24.7]) | -1.6 [-13.7, 7.8] | 10.1 (13.0) | -6.8 [-8.5, -1.7] | -4.3 [-7.7, -0.6] | 0.28 | -127 (37 %) |
| T2 | carve -> plane | 11 / 3 | 4.0 [1.3, 12.7] (18.8 [17.2, 24.0]) | -14.9 [-20.3, -4.4] | -4.0 (18.8) | -27.8 [-32.0, -25.6] | -13.7 [-20.3, -6.2] | 0.09 | -276 (81 %) |
| T2 | plane -> plane | 19 / 6 | 13.3 [7.2, 19.5] (9.6 [7.0, 14.0]) | 3.7 [-1.9, 9.1] | -7.2 (-7.0) | -1.4 [-3.9, 3.9] | 3.6 [1.2, 4.3] | 0.84 | +63 (-19 %) |
| T6s | carve -> carve | 15 / 6 | 11.7 [10.4, 19.2] (7.8 [6.1, 18.9]) | 3.9 [-3.4, 11.5] | 11.7 (7.8) | -4.7 [-15.9, 9.6] | 1.2 [-5.2, 9.6] | 0.53 | -15 (-3 %) |
| T6s | carve -> plane | 31 / 9 | 16.2 [8.6, 41.9] (18.9 [13.6, 24.5]) | -2.7 [-15.0, 27.4] | -15.9 (18.8) | -36.4 [-76.5, -28.7] | 3.9 [-13.3, 24.6] | 0.55 | +67 (14 %) |
| T6s | plane -> plane | 19 / 6 | 35.6 [21.6, 38.5] (9.6 [7.0, 14.0]) | 26.0 [10.5, 31.3] | -31.6 (-7.0) | -23.1 [-42.1, 12.0] | 23.1 [16.0, 31.5] | 0.95 | +419 (89 %) |
| T6 | carve -> carve | 13 / 5 | 10.7 [8.0, 19.7] (7.8 [6.1, 20.5]) | 2.9 [-5.2, 10.9] | 10.7 (7.8) | -3.7 [-19.4, 6.3] | -0.1 [-6.8, 6.1] | 0.46 | -33 (-6 %) |
| T6 | carve -> plane | 34 / 10 | 22.3 [11.3, 64.5] (20.8 [13.6, 24.7]) | 1.6 [-12.5, 39.3] | -22.3 (20.7) | -40.8 [-81.4, -32.8] | 4.7 [-7.7, 37.1] | 0.62 | +283 (48 %) |
| T6 | plane -> plane | 19 / 6 | 28.1 [7.8, 39.1] (9.6 [7.0, 14.0]) | 18.5 [-3.3, 31.0] | -22.5 (-7.0) | -13.6 [-31.7, 23.0] | 15.5 [2.1, 31.6] | 0.79 | +346 (58 %) |

Reading (descriptive, not a test; the groups are outcomes of the gate and differ in exported-pose tilt, section 2.3):
* T2: the 3 scenes whose gate flipped GAIN (median APE 18.8 -> 4.0 on those 11 items, signed +18.8 -> -4.0), as 1.4 predicts for a switch to the plane estimator on stock-like frames; the scenes that were plane under T0 and stay plane lose a little (+3.7).
* T6s and T6: the scenes that stay on the carve path change little (median Delta APE +3.9 / +2.9 with intervals that include 0, mean item APE change -1.0 / -2.5 points); the flipped scenes change the sign of the bias (carve over-estimates, plane under-estimates; volume change -41 % of V_gt at T6) with a small median APE change (+3.9 / +4.7) but a positive mean (+2.2 / +8.3 per item); the scenes that were already plane under T0 and stay plane lose the most per item (median +23.1 / +15.5, mean +22.1 / +18.2). Shares of the summed item APE change (T6s / T6): flipped 14 / 48 %, plane to plane 89 / 58 %, carve to carve -3 / -6 % (19 of 65 / 19 of 66 items are plane to plane).
* So the plane-closing estimator is worse on the long scans than on T0 for the very scenes it already served under T0 (no flip involved: Delta APE 26.0 [10.5, 31.3] at T6s, 18.5 [-3.3, 31.0] at T6, 6 scenes), and a flip is not harmful in itself (T2). The rows cannot say whether always-carve would remove the T6 loss: that needs the second estimator's volume (1.6) or the twins.

### 1.6 What run completes task 1

One CPU run on the shipped scans of T2, T6s, T6 at rung B (T0 is done, 1.4): `eval.corrfit_dual_run --paths --list <set TAB scan dir, plates21> --out <one dir per arm> --poses pipeline --depth pipeline --masks gt` on `$S/lowring/arms/<arm>/scans/<scene>` (the output file is `<out>/<tag>/<scene>.json`, so one `--out` per arm). It runs the stock stage with `volume=auto` while recording `volume_plane_ml` (the plane-closing volume of every item, `corrfit_dual_run.py:27-49`) and a second run with `volume=carve` on every scene whose gate said plane (`--force-all`: on every scene), giving per item `v_stock`, `v_carve`, `v_plane`, `v_env` and the gate record (`corrfit_dual_run.py:96-108`); it reproduced the stock volume bit for bit on the 40 DEV scenes (`docs/CORRECTION_REFIT.md` D.3). The table of 1.2 and the flipped-item changes then follow from these rows with the same `eval.lowring_agg` calls. Cost: 3.3 task-hours (4.2 with the 25 % margin of section 7), from the stored run seconds (stored run.seconds (plates) of the shipped rung-B runs: sum over scenes of the auto run, plus the gate-off scenes again with the carve time (section 7 P-rung times) added).

## 2. Task 2: how the gate decides, and what is stored

| item | fact | source (checked against the source at run time: `line_checks`) |
|---|---|---|
| decision | carve is used only if (a) at least 8 views, (b) the largest azimuth gap of the camera positions about the item centre is at most 210 deg, (c) sigma lies in [0.0003, 0.012] m; any failure -> plane closing. The checks run in this order and the reason string says which failed. | `pipeline/foodscan/volume.py:585-598` (`auto_carve`; 585 min_views = 8, 586 210.0 and (0.0003, 0.012), 588, 594, 596) all lines verified |
| scope | one decision per SCAN: `carve_plan` decides once (`run_meal.py:277`), then `regate` re-evaluates it with the centre moved to the mean of the food points (`carve_gate_centre = food`, default), the sigma unchanged (`run_meal.py:284-294`, called at `:407`); all items of a scan share the path. | `pipeline/foodscan/run_meal.py:277, 284-294, 407` all lines verified |
| sigma | 1.4826 x median |observed - predicted depth| (about ZERO, so pose jitter and tilt inflate it like noise) over table pixels within +-20 mm of the fitted support plane, every 3rd pixel, all views pooled, None below 2001 pixels. Predicted depth = where the ray meets the plane. | `pipeline/foodscan/volume.py:553-572` all lines verified |
| use of sigma | also the carve margin: max(1 mm, 1.0 x sigma), so a large sigma that still passes the gate widens the margin. | `pipeline/foodscan/volume.py:547-548, 575-582` all lines verified |
| frames that enter | ALL frames with tracking state normal (stride 1), pixels with confidence >= 2 (kept unless fewer than 25 % of the returns are, `view_policy`), depth <= 0.8 m, with the poses after the in-run refinement (the exported poses where the refinement refuses); no elevation / steepness filter: a low frame counts like any other. The plane is fitted to the fused cloud of all frames. | `pipeline/foodscan/run_meal.py:143, 274` (stride 1), `loader.py:203-205`, `pipeline/foodscan/volume.py:497-500`, `pipeline/foodscan/run_meal.py:81, 161-182` all lines verified |
| plane | a fit more than 2 deg off gravity is replaced by the gravity-aligned plane through the lowest band (flag `gravity_fallback`); on tilted exported poses this mismatches the table and inflates sigma (section 2.3). | `pipeline/foodscan/volume.py:157-160` all lines verified |
| forcing | `volume='carve'` -> `carve_plan` returns forced (True); no gate, `regate` is a no-op. `--kw '{"volume": "carve"}'` reaches it from `eval.lowring_run` / `surfbias_run` / `par_posereal_run`; rung N already sets it (`volseg_run.py:43`). | `pipeline/foodscan/volume.py:610`, `pipeline/foodscan/run_meal.py:288`, `pipeline/eval/surfbias_run.py:376, 392, 348`, `pipeline/eval/volseg_run.py:43, 148, 167`, `pipeline/eval/lowring_run.py:105`, `pipeline/eval/par_posereal_run.py:157` all lines verified |
| dual runner | `eval.corrfit_dual_run`: run 1 `volume=auto` with the `volume_plane_ml` wrapper, run 2 `volume=carve` on gate-off scenes, flag `--force-all` for every scene. | `pipeline/eval/corrfit_dual_run.py:27-49, 88, 96-108, 133` all lines verified |
| what is stored | per scene, every arm x rung run JSON: `run.carve` = {mode, used, why, sigma_mm, margin_mm, gate_centre}; per item `sigma_mm`, `margin_mm`, `path`. NOT stored: the azimuth gap (only inside `why` when the gate passes or fails on it), per-view residuals, the plane's tilt and gravity-fallback flag (`run.support` keeps only the dish block; `par_posereal_run` adds them in its sidecar for new runs). | `pipeline/eval/surfbias_run.py:321, 357-361` |

### 2.1 The gate's noise estimate per arm and rung (stored: `run.carve.sigma_mm` of every run JSON [U]; median over the 21 plate scenes with a scene-clustered interval; gate off = sigma above 12 mm)

| arm | rung | sigma median [CI] mm | IQR | min - max | scenes above 12 mm | gate on (carve) | carve margin mm (median) |
|---|---|---|---|---|---|---|---|
| T0 | B | 7.35 [5.51, 11.76] | 5.38 - 12.61 | 1.92 - 16.11 | 6 of 21 | 15 | 7.35 |
| T0 | P | 3.97 [3.55, 5.59] | 3.10 - 5.81 | 1.95 - 8.17 | 0 of 21 | 21 | 3.97 |
| T0 | NP | 0.45 [0.27, 1.43] | 0.25 - 1.67 | 0.09 - 6.32 | 0 of 21 | 21 | 1.00 |
| T2 | B | 10.08 [4.97, 13.52] | 4.95 - 13.55 | 2.93 - 16.75 | 9 of 21 | 12 | 10.08 |
| T2 | P | 3.73 [3.50, 4.38] | 3.18 - 4.74 | 1.91 - 7.23 | 0 of 21 | 21 | 3.73 |
| T2 | NP | 0.41 [0.29, 1.49] | 0.29 - 1.51 | 0.07 - 2.34 | 0 of 21 | 21 | 1.00 |
| T6s | B | 13.52 [12.38, 14.48] | 11.88 - 14.50 | 3.67 - 15.98 | 15 of 21 | 6 | 13.52 |
| T6s | P | 3.80 [3.42, 4.04] | 3.27 - 4.20 | 1.94 - 6.31 | 0 of 21 | 21 | 3.80 |
| T6s | NP | 0.42 [0.26, 1.42] | 0.24 - 1.59 | 0.08 - 2.29 | 0 of 21 | 21 | 1.00 |
| T6 | B | 13.14 [12.16, 14.26] | 12.14 - 14.31 | 3.57 - 15.48 | 16 of 21 | 5 | 13.14 |
| T6 | P | 3.80 [3.40, 4.06] | 3.32 - 4.34 | 1.93 - 6.28 | 0 of 21 | 21 | 3.80 |
| T6 | NP | 0.36 [0.24, 1.48] | 0.24 - 1.60 | 0.08 - 2.31 | 0 of 21 | 21 | 1.00 |

Paired per-scene differences (mm; median over scenes [scene-clustered CI]); B - P is the part of sigma that exported poses add to the same scan:

| contrast | B | P | NP |
|---|---|---|---|
| T2 - T0 | 0.01 [-0.14, 1.21] (12 of 21 higher) | -0.23 [-0.80, -0.06] (2 of 21 higher) | 0.00 [-0.02, 0.04] (11 of 21 higher) |
| T6s - T0 | 3.37 [2.38, 7.20] (20 of 21 higher) | -0.22 [-1.03, -0.13] (4 of 21 higher) | -0.01 [-0.06, 0.02] (9 of 21 higher) |
| T6 - T0 | 3.59 [1.99, 6.83] (17 of 21 higher) | -0.20 [-1.06, -0.13] (4 of 21 higher) | -0.01 [-0.07, 0.01] (9 of 21 higher) |

| arm | sigma_B - sigma_P, median [CI] mm | scenes where B is higher |
|---|---|---|
| T0 | 0.22 [-0.03, 7.19] | 14 of 21 |
| T2 | 8.01 [0.21, 9.51] | 17 of 21 |
| T6s | 9.50 [8.80, 11.09] | 21 of 21 |
| T6 | 9.37 [8.25, 10.72] | 21 of 21 |

Why the gate said plane (reason strings of `run.carve.why`): T0/B: {'sigma outside range': 6}; T2/B: {'sigma outside range': 9}; T6s/B: {'sigma outside range': 15}; T6/B: {'sigma outside range': 16}. Every gate-off scene is off because sigma is above 12 mm, never the view count or the azimuth gap.

Scenes whose gate flipped carve (T0) -> plane (arm) at rung B, with sigma at B and P (mm):

| arm | scene | sigma T0 B | sigma arm B | sigma T0 P | sigma arm P |
|---|---|---|---|---|---|
| T2 | s902008 | 9.55 | 15.17 | 3.1 | 3.18 |
| T2 | s902040 | 11.76 | 12.52 | 4.57 | 4.09 |
| T2 | s902048 | 7.35 | 13.16 | 7.21 | 3.65 |
| T6s | s901010 | 7.1 | 13.52 | 6.58 | 4.02 |
| T6s | s902008 | 9.55 | 14.48 | 3.1 | 3.27 |
| T6s | s902016 | 6.46 | 14.19 | 6.36 | 5.02 |
| T6s | s902020 | 5.73 | 13.27 | 5.51 | 4.48 |
| T6s | s902032 | 3.67 | 13.1 | 3.88 | 3.79 |
| T6s | s902040 | 11.76 | 12.38 | 4.57 | 3.94 |
| T6s | s902048 | 7.35 | 14.55 | 7.21 | 3.45 |
| T6s | s902052 | 10.65 | 13.13 | 2.49 | 2.35 |
| T6s | s902056 | 1.92 | 13.89 | 1.95 | 1.94 |
| T6 | s901002 | 2.94 | 12.14 | 2.89 | 2.71 |
| T6 | s901010 | 7.1 | 13.35 | 6.58 | 4.01 |
| T6 | s902008 | 9.55 | 14.31 | 3.1 | 3.32 |
| T6 | s902016 | 6.46 | 13.68 | 6.36 | 5.14 |
| T6 | s902020 | 5.73 | 12.55 | 5.51 | 4.45 |
| T6 | s902032 | 3.67 | 13.49 | 3.88 | 3.8 |
| T6 | s902040 | 11.76 | 12.31 | 4.57 | 4.06 |
| T6 | s902048 | 7.35 | 14.63 | 7.21 | 3.49 |
| T6 | s902052 | 10.65 | 13.08 | 2.49 | 2.36 |
| T6 | s902056 | 1.92 | 14.26 | 1.95 | 1.93 |

### 2.2 Sigma at rung B against the exported-pose drift of the scan (`gtcheck/<arm>.json` [U], raw frame-0-anchored error; Spearman over the 21 scenes of each arm)

| arm | median drift translation mm | median drift rotation deg | rho(sigma_B, translation) | rho(sigma_B, rotation) |
|---|---|---|---|---|
| T0 | 12.76 | 3.22 | 0.59 | 0.68 |
| T2 | 16.63 | 3.89 | 0.74 | 0.73 |
| T6s | 24.2 | 5.25 | 0.59 | 0.72 |
| T6 | 24.46 | 5.28 | 0.62 | 0.65 |
| pooled (84 scans) |  |  | 0.75 | 0.76 |

### 2.3 What sigma measures at rung B (T0, committed dual table)

Of the 21 plate scenes, 9 have a fitted support plane more than 2 deg off gravity, so `fit_support_plane_info` replaces it by the gravity-aligned plane through the lowest band (`volume.py:157-160`, `max_tilt_deg = 2.0`); median sigma 12.81 mm with that fallback against 5.45 mm without; Spearman(sigma, tilt) = 0.79; the 6 gate-off scenes all have the fallback (6 of 6); 3 fallback scenes still passed the gate (sigma below 12 mm). The residual that sigma measures is the table pixels' distance to a plane that no longer matches the tilted fused table: a pose-frame artefact (the simulator's poses have no gravity anchor; `docs/POSE_REALISTIC.md:27, 131`), not sensor noise (sigma at P is 3-4 mm). Source: results/corrfit_dual/dual_dev_items.csv columns f_s_plane_tilt_deg, f_s_plane_gravity_fallback, f_s_carve_sigma_mm, f_s_carve_used.

### 2.4 Recompute for subsets of frames: demonstrated locally (CPU, no new render)

A runtime hook on `foodscan.volume.depth_noise_sigma` inside an otherwise unmodified rung-B / rung-P run of the local pilot plate scans records the per-view residuals of the very views and plane the gate used. results/par_posereal/gate_sigma_pilot_demo/*.json (made by results/par_posereal/scripts/gate_sigma_pilot_demo.py on the local pilot plate scans). Local sigma (all frames) against the stored cluster run: 

| arm | scene | rung | views | sigma local mm | sigma stored mm | diff mm | all | stock 24 | low 8 | elev >= 35 | elev < 35 | plane tilt deg | gravity fallback | gate on |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T0 | s902000 | B | 24 | 13.474 | 13.474 | +0.0005 | 13.47 | - | - | 14.12 | 11.53 | 3.23 | True | False |
| T0 | s902000 | P | 24 | 2.998 | 3.000 | -0.0026 | 3.0 | - | - | 2.99 | 3.02 | 0.09 | False | True |
| T0 | s902004 | B | 24 | 8.087 | 8.092 | -0.0045 | 8.09 | - | - | 8.09 | - | 0.87 | False | True |
| T0 | s902004 | P | 24 | 8.173 | 8.168 | +0.0060 | 8.17 | - | - | 8.17 | - | 0.08 | False | True |
| T2 | s902000 | B | 32 | 16.044 | 16.044 | -0.0000 | 16.04 | 15.75 | 18.32 | 16.33 | 15.53 | 4.03 | True | False |
| T2 | s902000 | P | 32 | 3.041 | 3.041 | +0.0000 | 3.04 | 3.04 | 3.04 | 3.04 | 3.05 | 0.09 | False | True |
| T2 | s902004 | B | 32 | 7.437 | 7.437 | +0.0000 | 7.44 | 8.37 | 4.94 | 8.37 | 4.94 | 1.2 | False | True |
| T2 | s902004 | P | 32 | 7.231 | 7.231 | +0.0000 | 7.23 | 8.29 | 4.5 | 8.29 | 4.5 | 0.06 | False | True |

T2 rows reproduce the stored cluster value to 3e-13 mm, so the local environment is faithful to the cluster run; the T0 rows differ by up to 6e-03 mm, which then comes from the scan files (the local T0 pilot scan is the re-render of the stock scan the cluster run used, `docs/LOW_RING.md:115-122`). The gate verdict equals the stored one in all 8 runs: True.

## 3. Cost of the twins and the draft amendment A2

* Twins of C0, G, RF (refinement on) on T0, T2, T6s, T6 at rung B: 12 runs per scene, 252 runs. Section 7 basis (`docs/POSE_REALISTIC.md:228`): 396 s per scene and condition over the four arms -> 3 x 396 s x 21 scenes = **6.93 task-hours**; plus the carve itself on the scenes whose shipped gate chose plane (section 7 rung-P times 8 / 8 / 13 / 18 s x the C0 gate-off scene counts 6 / 9 / 15 / 16 (T0 / T2 / T6s / T6) x 3 conditions) 0.5 h (upper bound if every scene paid it 0.82 h) = **7.43 task-hours** (7.75 upper bound); with the 25 % margin of section 7: **9.29** (9.69). Tier 1 is 7.5 task-hours, so the twins about double it. Cross-check with the measured sums of the stored runs: 7.05 task-hours for the same 12 runs per scene without the surcharge.
* Option A2b (not in A2; needs a code change in `par_posereal_run.py`): one forced-carve run per condition that records `volume_plane_ml` through the `item_volume_result` wrapper (`corrfit_dual_run.py:27-49`) and the gate's would-be decision gives shipped, always-carve and always-plane for every item with no second run: only the carve surcharge, 0.5 task-hours (0.63 with margin), on top of tier 1 replaced by these runs.

### Draft amendment A2 (text only; `docs/POSE_REALISTIC.md` is not edited)

**A2 (2026-12-04, planner request; written before any twin scan, job or number of this study exists: planner to confirm at commit).** Descriptive supplement; sections 4 and 5 and the labels are unchanged.

1. **Why.** At rung B the plane-closing path holds 19 of 66 items under T0, 30 under T2, 50 of 65 under T6s and 53 of 66 under T6; the flips against T0 (11 for T2, 31 for T6s, 34 for T6) are all carve -> plane (`results/par_claims/lowring_recompute/01_main.json`, `path_flips_B`; claim C08 of `results/par_claims/lowring.md`). The rows do not say whether the estimator switch or the pose error carries the loss: they hold one volume per item (`results/par_posereal/gate_fixed_offline.md` section 1). A2 adds the runs that can.
2. **Twins.** `C0c`, `Gc`, `RFc` = the conditions C0, G, RF of section 2.3 with the estimator fixed to carve, on T0, T2, T6s, T6, rung B, refinement on, same scans / variants / GT masks / oracle names / correction off / plates (12 runs per scene, 252 in total). Tag `<arm>__<cond>c`; results `$S/par/out/<arm>__<cond>c/B/...`.
3. **Exact runner option.** `--kw '{"volume": "carve"}'` on `eval.par_posereal_run` (in `par_vol.sbatch` the line `KW='{}'; [ "$REFINE" = off ] && ...` gets `KW='{"volume": "carve"}'` for a twin; refinement-off twins would be `{"pose_refine": false, "volume": "carve"}`). Path: `par_posereal_run.main` -> `lowring_run.main` -> `surfbias_run.main --kw` (`surfbias_run.py:376, 392`) -> `volseg_run.run_one`, `kw = {**rung_spec(rung), **kw_extra}` (`volseg_run.py:148`) -> `run(..., **{"volume": "auto", **kw})` (`:167`) -> `carve_plan` returns `(True, "forced")` (`volume.py:610`) and `regate()` returns at once (`run_meal.py:288`). The dual-estimator arm of `CORRECTION_REFIT.md` D used the same `volume=carve` (`corrfit_dual_run.py:88`, flag `--force-all`, `:102, :133`); `--force-all` belongs to that runner, not to this one. **Do not use `volume=plane` for a plane twin**: it also switches off pose refinement and support-local (`run_meal.py:161, 193-196`), so it is not the plane path of the shipped run. Code to touch: `eval.par_posereal plan` must emit the twin rows (a `c` suffix of the condition, `KW` chosen from it) and `par_vol.sbatch` read it; nothing in `foodscan/`, `eval.lowring_run`, `eval.surfbias_run` or `eval.volseg_run` changes.
4. **Gate G4 (graded like G2 / G3, no label).** On every scene whose shipped C0 / G / RF run chose carve, the twin's `total_ml` equals the shipped run's per item to 1e-6 mL (bit for bit on DEV-40, `CORRECTION_REFIT.md` D.3), every twin item has `path` carve, and the twin's `run.carve.sigma_mm` equals the shipped one. A failure stops the twin table (no number is read).
5. **Reported, descriptive only** (`eval.lowring_agg` by import, 2000 scene resamples, seed 0; no threshold, no label, no flag): per arm and condition the median APE and signed bias of the twin next to the shipped condition, with the paired difference twin - shipped on the same items; the share of items whose shipped path is plane (the only items a twin changes) and, for those items only, the per-item change of volume (mL, % of V_gt) and of APE; the contrasts T2 - T0, T6 - T2 and T6s - T6 within C0c, Gc, RFc next to the same contrasts under the shipped gate. The reading rule of section 5 reads the shipped conditions only.
6. **Gate noise estimate, steep frames against all frames (new table).** For every run (twins included) a runtime hook on `foodscan.volume.depth_noise_sigma` (module global read at call time inside `carve_plan`; no file of `foodscan/` edited; value returned unchanged; demonstrated in `results/par_posereal/scripts/gate_sigma_pilot_demo.py`) writes into the sidecar the residual histogram per view (|observed - predicted| table depth, 200 bins of 0.1 mm over 0-20 mm, pixel count) of the views and plane the gate used, the camera elevation of every view about the least-squares look-at point, and the plane's tilt against gravity and fallback flag. Per arm and condition the table gives, as median [scene-clustered CI] over the 21 scenes: sigma(all frames) (= the gate's value; checked against `run.carve.sigma_mm` to 0.05 mm), sigma(steep), sigma(low), the number of scenes above 12 mm with all frames and with steep frames only, and the paired difference sigma(all) - sigma(steep). Steep = T0 all 24 frames, T2 the stock 24 (frames 0-23, by construction of the arm), T6 and T6s (no stock frame) the frames at true elevation >= 35 deg (spec GT, `gsr_common.spec_gt_poses`; the 15 and 30 deg rings are below, the floor of the stock ring is `docs/LOW_RING.md:17`); low = the rest (T2: the 8 appended frames). For every arm the elevation split at 35 deg is reported as well (on the pilot plates it does not coincide with the stock 24 in every scene). No render is needed (scans under `$S/lowring/arms/<arm>/scans`, open item O10); the hook adds under 1 s per scan. Already known without any run (column all frames, C0 = stored rung B, `run.carve.sigma_mm`, 21 plate scenes): median sigma T0 7.35 mm (6 scenes above 12 mm), T2 10.08 mm (9 scenes above 12 mm), T6s 13.52 mm (15 scenes above 12 mm), T6 13.14 mm (16 scenes above 12 mm); with GT poses (rung P) T0 3.97, T2 3.73, T6s 3.80, T6 3.80 mm and no scene above 12 mm in any arm.
7. **Extra task-hours (runtimes of section 7).** Twins: 3 conditions x (86+81+86+143 = 396 s) x 21 scenes = 6.93 task-hours, plus 0.5 h for the carve on scenes the shipped gate sends to plane closing (rung-P times 8 / 8 / 13 / 18 s, C0 gate-off scene counts 6 / 9 / 15 / 16 for T0 / T2 / T6s / T6) = **7.43 task-hours** (7.75 if every scene paid the carve), 9.29 with the 25 % margin of section 7: about the cost of tier 1 again (7.5). Same wall time as tier 1 (21 tasks, 16 concurrent, about 45 minutes), same `par_` job names with a `c` suffix, `--nice=2000`. The sigma table costs nothing extra (the hook rides on these runs; without them the steep / low split of the C0 scans would need its own pass over the original scans).
8. **What the twins can and cannot say.** Fixing carve is not a repair: on the stock scans at rung B the plane-closing estimator is not the worse one (T0 plates, shipped / always carve / always plane median APE 13.6 / 18.8 / 9.4 %, signed 10.6 / 18.7 / -4.7 %, `results/corrfit_dual/dual_dev_items.csv`), and a forced carve on a scene the shipped gate refuses is a pipeline output that no user gets. The twins say what the carve estimator does on the same drifted frames. How the numbers bear on the question, in words and not as a rule: if the T6 - T2 contrast of C0c keeps the sign and size of the shipped +8.4, the switch is not what carries the loss; if it shrinks toward 0, the gate is. Expected, not a result: G and RF should differ little from Gc and RFc (with GT poses no scan flipped at rung P in any arm, 66 of 66 items carve; on T0 every gate-off scene has the gravity fallback, which the anchor of RF should remove: section 2.3 of the offline note), so the twins matter mostly at C0.
9. **Option A2b (planner decision, not part of A2).** A forced-carve run that also records `volume_plane_ml` through the `item_volume_result` wrapper (`corrfit_dual_run.py:27-49`) and the gate's would-be decision (`auto_carve` called with the same arguments) gives shipped, always-carve and always-plane for every item from one run per condition; tier 1 could then be replaced by it at only the carve surcharge on top of tier 1 (0.5 task-hours). It needs a hook in `par_posereal_run.py` and its own gate (shipped value reproduced from the recorded decision).

## 4. What was not checked

* Always carve and always plane at rung B for T2, T6s, T6: no file holds them; the run of 1.6 would.
* The steep-only sigma for the 21 plate scenes: demonstrated on 2 local pilot plate scenes (T0, T2; rung B and P), not on the cluster scans (they are not in this checkout); T6 / T6s have no pilot plate scan.
* Nothing was run on the cluster; the scratch runs are local CPU runs of the shipped stage on the pilot scans (same pipeline fingerprint ff8cacd5..., T2 sigma reproduced to the 12th decimal).
* The gate-fixed twins' own numbers, and whether the plane-closing estimator degrades under drift for a reason other than the tilt (section 1.5 is selection-affected).
* Section 2.3's tilt table is T0 only (the committed dual table); tilt / fallback of the T2, T6s, T6 scans at rung B is not stored.
