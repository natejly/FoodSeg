# Real-scan diagnosis, mask-evidence flags, and the carve-stack default

Scope: what changed in the defaults, why the two real phone scans over-count, what the mask-based fixes do on real and simulated data, and what is and is not established. All numbers below were read from the files named in each section (stats.csv, aux.csv, items.csv, decomposition.csv, the halo_diag JSONs, and the real-scan sweeps copied to `results/error_budget/real_defaults/mev/`). The cluster confirmation numbers in Part 1 come from jobs 32919112-15 and were supplied with the brief; the per-scan identity checks were made by `pipeline/eval/resume_default_compare.py` on the cluster and were not re-run locally.

## Decisions

1. No mask-evidence flag becomes a default. The default stays what Part 1 describes (all views, shell model, hidden-volume `frac`).
2. Mask carving (HS and ALL) fails the pre-stated criterion on MF3D held-out 63 (+0.32 and +0.36 pp median APE versus the default). The wording of that criterion is not in any file I read, so check it against the plan.
3. Silhouette carving alone gives no benefit on refined real poses (15.2% median versus 16.5% for the default), and ALL, which includes it, is fragile to eroded or noisy masks (Parts 4 and 5).
4. Support-local (S) passes the clean-set criterion: neutral on every clean set, bootstrap CIs include 0, 0 items worse by 2 pp against 1 better on the MF3D sets. It is not better than the default on clean data. It needs refined poses: with raw ARKit poses it over-corrects by 14-15% median on the real scans, and with refine off on the drifted simulations it also gets worse (NV-3D drifted 99: default 14.03, S 15.29). Making it default would therefore mean making pose refinement default.
5. Pose refinement default-on is not supported by the data. On the two real scans, refined poses plus support-local give 4.0% median over four items (one meal, ground truth not a measured volume). The existing default on raw ARKit poses gives 3.5%. These cannot be told apart, and the 3.5% is right partly by coincidence: pose erosion of the object cancels the support slab. With n = 1 meal and 4 items, a real-data benefit cannot be shown. A failure mode exists in simulation: an NV-3D drifted granola bar (GT 2.2 mL) goes from -3.6% under D to -41.8% under S, because the ring reports a 3.8 mm lift under a thin item. In that scan the refine step was refused, so the r1 and r0 rows are the same.
6. Recommended opt-in combination, for users who want it: `--pose-refine` with the `use_masks` kwargs, plus `--support-local`.
7. Because no default changes in Part 2, the no-flag numbers are the Part 1 numbers and the D rows of the Part 5 tables, which agree (3.18 / 2.93 / 1.98).

Note on simulated gains: the flags do help in two simulated settings. On MF3D non-watertight 165 ALL is 0.37 pp better (CI [-0.70, +0.20], 12 items better by 2 pp, 0 worse). On MF3D 5 mm-corr held-out 63 ALL is 1.83 pp better (CI [-4.26, -0.02], 27 better, 3 worse); S is 0.54 pp better, not significant. These do not change the decisions above because the clean-set criterion and the real-scan evidence govern, but they show the flags are not useless where the support lift or hull error is large.

## Part 1. Carve-stack default change

The default carve configuration of `run_meal` is now the shell model with every view and the hidden-volume `frac` estimate. Resolution of the defaults is at `pipeline/foodscan/run_meal.py:73-80`: stride 1 unless `carve_legacy`, `carve_shell_model` on unless `carve_legacy`, `carve_hidden_model` = `frac` unless `carve_legacy`, `none`, or the shell model is off. An explicitly passed value always overrides. `--carve-legacy` restores the earlier configuration (stride 2, constant 0.7 mm shell, no hidden model); it is declared at `run_meal.py:475` and in `pipeline/eval/mf3d_e2e_run.py:121`. `--carve-prevote` in `mf3d_e2e_run.py` takes over the old meaning of vote_frac 0.

Callers pinned to legacy because their tables predate the change (all pass `carve_legacy=True` or `--carve-legacy`):

- Python: `pipeline/eval/hull_real.py` (lines 24, 74), `errbudget_synth_runmeal.py:52`, `nondet_dump.py:78`, `real_rename_replay.py:42`, `carvefix_analytic.py:25-27`, `mf3d_adaptive_sweep.py:88`, `errbudget_real_run.py:96`, `errbudget_ladder.py:202`, `real_adaptive.py:21`, `hull_analytic.py:27-30`, `errbudget_floor_render.py:103`, `mf3d_geom_sweep.py:48`, `carve_decomp.py:126`, `real_geom_regress.py:47`, `carvefix_real.py:14-17`, `carve_sweep.py:44`.
- Shell and sbatch: `pipeline/eval/verify_run.sbatch:26`, `scripts/bouchet/hull_run.sbatch:38`, `scripts/bouchet/carvefix_run.sbatch:29`, `scripts/bouchet/mf3d_adaptive_e2e.sbatch:22`.
- Tests: `pipeline/tests/test_carve_fixes.py` (lines 13-34, 84) checks that the no-kwarg default equals the explicit new stack and `carve_legacy` equals the explicit old stack; `test_pose_correct.py:127` pins legacy.
- New cluster check: `scripts/bouchet/resume_default_run.sbatch` (VAR `new` with no carve flags, VAR `legacy` with `--carve-legacy`), compared by `pipeline/eval/resume_default_compare.py`.

Cluster confirmation (jobs 32919112-15), median APE:

| Set | New default, no flags | `--carve-legacy` |
|---|---|---|
| MF3D held-out 63 | 3.18% | 4.86% |
| MF3D watertight 125 | 2.93% | 4.07% |
| NV-3D clean 99 | 1.98% | 4.38% |

New default against `verify/out/<set>/fAC`: bit-identical per scan on MF3D in 298 of 299 scans and on NV-3D in 105 of 105. The one MF3D scan that differs is an asparagus scan, at 1.9e-6 relative volume difference. The probable cause is nondeterminism in the old RANSAC plane fit (the seeded numpy RANSAC came in later, commit fecafac1), but this is not confirmed. Legacy against the earlier `detfix` runs: bit-identical in 299 of 299 (MF3D) and 105 of 105 (NV-3D).

## Part 2. Why the real scans over-count

Data: two real scans of one meal (20261017_212836 and 20261017_213105), kiwi and sweet potato on a plate and a towel, masks available, ground truth 90.5 mL and 252 mL. Those values are mass (95 g, 270 g) divided by a handbook density (`data/demo_truth.json`), not measured volumes.

### Depth halo

LiDAR depth bleeds outward from the object edge. With refined poses, the median over frames of the mean height above the support, by native depth pixel outside the mask edge (`halo_diag/*.halo.json`, ref, conf 2):

| Item (scan) | 0 px | 1 px | 2 px | 3 px |
|---|---|---|---|---|
| kiwi (212836) | 16.6 | 5.1 | -1.1 | -2.7 |
| sweet potato (212836) | 25.9 | 11.3 | 2.5 | 0.1 |
| sweet potato (213105) | 24.5 | 10.3 | 2.5 | 0.5 |
| kiwi (213105) | 16.5 | 6.2 | 0.7 | -0.4 |

Values are mm. The halo is therefore about 5-11 mm high at 1 px, 1-3 mm at 2 px (the kiwi in 212836 goes slightly negative; the reason was not investigated), and under 1 mm at 3 px. The comment at `mask_evidence.py:25-26` quotes 7-12 mm at 1 px; the kiwi rows above are lower than that range, so I use the table. The depth footprint is 1.3-1.5 mm per native pixel at a median camera distance of 0.28-0.33 m, so the halo is a 1-2 pixel effect, not a fixed metric one. The bleed-width statistic `w5_c2_px` in scan 213105 is 1.4-1.6 px (IQR 1.0-3.0), the same in native pixels for both items although their distances differ (0.31 and 0.33 m). In scan 212836 that statistic is negative (-10 to -11 px), which I read as the plate floor sitting above the reference plane there, so the constant-width-in-native-pixels statement rests on scan 213105 only.

ARKit confidence maps are stored but carry no information: more than 99.9% of the halo-region pixels are confidence 2 (the 5 px-and-beyond far bin is 97.4-99.6%). The AUC of low confidence as a detector of bleed pixels is 0.50. Edge strength does detect bleed (AUC 0.95-1.0) but that is the mask edge itself, not new information.

### No depth scale or offset error

Table-plane residuals per view (`halo_diag/*.halo.json`, `table`):

| Scan | Poses | Mean of per-view median residual (mm) | SD between views (mm) | Within-view SD, median (mm) | Offset vs camera height (mm per m) |
|---|---|---|---|---|---|
| 212836 | raw | -5.61 | 8.04 | 2.56 | -159 |
| 212836 | refined | -0.71 | 0.60 | 1.76 | -5.0 |
| 213105 | raw | -0.23 | 0.90 | 2.14 | +22 |
| 213105 | refined | +0.23 | 0.53 | 1.99 | -10.5 |

With refined poses the residual is under 1 mm and has no dependence on camera height, so there is no systematic depth scale or offset. The raw 212836 poses drift (-5.6 mm, 8 mm between views). Object heights above local support agree between scans (kiwi 40.4 and 41.0 mm; sweet potato 53.9 and 53.8 mm).

### Main cause: the support is not at the table plane

The food sits on a plate floor (scan 212836) or a paper towel (scan 213105) that is 4-11 mm above the globally fitted table plane, and volume is integrated from that plane, so a slab under each item is counted. Median height of the non-food pixels in a 4-8 px ring around each item (`*.support.json`, ref): kiwi 8.95 mm and sweet potato 11.0 mm in 212836, kiwi 4.3 and sweet potato 5.3 mm in 213105. The plate region (label 254) lies 9.5-18.6 mm above the plane in 212836, rising with distance from the items (a dished or sloped plate); the towel region (label 253) is a flat 4.2-5.2 mm. Each millimetre of unaccounted lift costs about 3.1 mL for the kiwi and 5.5-6.8 mL for the sweet potato (`mL_per_mm_support` in decomposition.csv).

Decomposition (`halo_diag/decomposition.csv`, refined poses, volumes in mL):

| Scan | Item | GT | Default | Over-count | Support slab removed | Halo removed | After both | Error after both | Shell margin added | Hidden removed |
|---|---|---|---|---|---|---|---|---|---|---|
| 212836 | kiwi | 90.5 | 121.37 | +30.87 | 28.79 | 16.55 | 88.75 | -1.9% | +4.32 | -3.95 |
| 212836 | sweet potato | 252.0 | 290.82 | +38.82 | 59.08 | 10.49 | 230.84 | -8.4% | +8.72 | -7.78 |
| 213105 | kiwi | 90.5 | 106.44 | +15.94 | 13.88 | 5.92 | 89.65 | -0.9% | +4.33 | -3.90 |
| 213105 | sweet potato | 252.0 | 283.06 | +31.06 | 36.01 | 12.40 | 240.11 | -4.7% | +7.30 | -8.13 |

"Support slab removed" is Default minus the volume with the ring-estimated lift (`V_at_ring_dz_base`); "Halo removed" is Default minus the halo-only column (`halo_only_omt3`); "After both" is `V_at_ring_dz_omt3`. These are the diagnosis script's numbers, which differ slightly from the pipeline's own estimate (for example sweet potato 212836 lift is 11.0 mm here and 9.5 mm from `item_support`). Ring lift against the lift that would give the GT volume with the default: kiwi 212836 8.95 vs 9.67 mm; sweet potato 212836 11.01 vs 7.62; kiwi 213105 4.27 vs 4.90; sweet potato 213105 5.28 vs 4.56. The ring over-estimates the support under the sloped plate item (sweet potato 212836), which is why that item ends 8% low. The shell-model margin added and the hidden volume removed nearly cancel (+4.3/-4.0, +8.7/-7.8, +4.3/-3.9, +7.3/-8.1 mL), so neither explains the error.

Repeats: the same two items in the two scans give, with the refined default, kiwi 121.4 and 106.4 mL and sweet potato 290.8 and 283.1 mL. The kiwi differs by 15 mL (16% of GT) between scans because the support lift is 9 mm on the plate and 4 mm on the towel.

Other scans. The directory `data/scans` holds ten scans. Only 20261017_212836 and 20261017_213105 have masks and a ground-truth entry. Of the other eight, five were run without masks (`halo_diag/*.other.json`): 201428 and 201507 fail in TSDF integration ("No block is touched"), and 202343, 202402 and 203105 return kiwi volumes of 34.0, 60.0 and 50.7 mL with no ground truth to compare. Three more (20261002_210342, 20261017_201530, 20261017_203137) have no saved result. The no-mask fallback is unusable for this question.

## Part 3. The fix

Implementation is `pipeline/foodscan/mask_evidence.py`, wired in `run_meal.py` as three independent opt-in switches. Pixel distances are in native LiDAR pixels (256x192) and scaled by `depth_size / lidar_size`. Masks are box-downsampled to the depth grid, 0.5 coverage counting as food (`mask_evidence.py:39`).

| Switch | Code | What it does |
|---|---|---|
| `--support-local` | `ring_points` (:66), `assign_ring` (:82), `item_support` (:105); applied at `run_meal.py:292-305` | For each item, the height above the table plane of non-food depth pixels in a ring 3-7 native px outside the food-mask union, pooled over views in world coordinates, assigned to the nearest item. Gives a flat support offset `dz`; the item is re-based on the raised plane. A tilt-tolerant plane fit evaluated at the item centroid is used when the ring surrounds the item (6 azimuth sectors with at least 2% of points) and the tilt is at most 0.2; otherwise the median (`--support-local-fit const`). |
| `--halo-fix` | `halo_field` (:132), `halo_fix` (:150); `run_meal.py:125-128` | Depth pixels at most 2 px outside the food union that read more than 3 mm above the local support are set to the support depth along the ray, then the depth is re-fused. Local support comes from `halo_field` when `--support-local` is on, otherwise the table plane. |
| `--mask-carve` | `outside_maps` (:187), `volume.carve_survivors(outside=...)` (`volume.py:445`); `run_meal.py:179-181` | A voxel that projects onto a pixel more than 3 px outside the food union, with a depth return that the voxel is not behind (within the carve margin), receives one extra carve vote from that view. Pixels of another food item are inside the union, so a neighbour never carves this item. Views without a usable mask give no vote. |

`--mask-evidence` is shorthand for all three. In the evaluation tables S = support-local, HS = halo-fix plus support-local, ALL = all three.

Parameters and their origin (`mask_evidence.py:27-36`):

| Parameter | Value | Origin |
|---|---|---|
| `HALO_PX` | 2 px | From the halo profile above: 5-11 mm at 1 px, 1-3 mm at 2 px, under 1 mm at 3 px. |
| `RING_PX` | (3, 7] px | Halo 2 px + 1 px slack (mask-edge and box-downsampling quantisation up to 0.5 px plus pose slack) + 4 px width (about 6 mm at 0.3 m, at least 100 ring pixels per view for a kiwi, still local). |
| `MASK_TOL_PX` | 3 px | Halo + the same 1 px slack. Silhouette tolerance. |
| `HALO_THR` | 3 mm | A stated choice: roughly 2-3 sigma of LiDAR noise (1-1.5 mm). Not fitted. |
| `MIN_RING_PTS`, `MIN_RING_VIEWS` | 300, 5 | Minimum evidence for a ring estimate; otherwise fall back to the global plane and record the reason. |
| `MAX_DZ` | 25 mm | Physical limit of a dinner-plate well depth. |
| `MAX_SPREAD` | 4 mm (or twice the scan's own table depth noise if larger) | Depth noise plus inter-view pose jitter; a wider ring is judged inconsistent and falls back. |
| `ASSIGN_RADIUS`, `HALO_FIELD_RADIUS` | 25 mm | Plan-view radius for assigning ring pixels to an item and for the local support field. |

The halo band (2 px, 3 mm) was chosen by the diagnosis agent from these two scans; it was not validated on any third scan.

Shell model and double counting. The shell-model correction (`volume.hull_shell_offset`, `volume.carve_shell_model_ml`) subtracts the expected outward offset of a depth-only carve, derived from the margin and the depth noise, and the hidden-volume `frac` term subtracts the visual-hull excess. Neither contains a term for depth bleed or for a plate-floor slab, so removing the halo and the slab does not repeat anything those two corrections subtract. In the decomposition above the margin and hidden terms nearly cancel and are left untouched. The silhouette vote is different: it adds a carve source the shell model's derivation does not include (it assumes depth votes only), and `hull_features` reads the carved grid after those votes. I did not test this interaction in isolation, and it is a candidate explanation for the small loss from ALL on clean data; the evidence for it is only the sign of the HS-to-ALL changes in Part 5.

## Part 4. Real-scan results

Signed volume error in percent against 90.5 and 252 mL, per item, from `results/error_budget/real_defaults/mev/r212836.json` and `r213105.json` (reproduced by `mev/table.py`). "Raw" = ARKit poses, "Refined" = poses after `--pose-refine` with the `use_masks` kwargs. S plane = support-local with the tilt-tolerant fit, S const = median fit, halo = halo-fix alone, sil = silhouette carve alone, HS = halo-fix + S plane, all = all three.

| Poses | Variant | Kiwi 212836 | Sweet potato 212836 | Sweet potato 213105 | Kiwi 213105 | Median APE |
|---|---|---|---|---|---|---|
| Raw | default | +3.1 | +12.0 | +2.0 | +3.9 | 3.5 |
| Raw | S plane | -20.4 | -21.1 | -10.2 | -9.6 | 15.3 |
| Raw | S const | -18.2 | -21.1 | -10.2 | -9.6 | 14.2 |
| Raw | halo | -8.0 | +0.9 | -3.4 | -3.9 | 3.7 |
| Raw | sil | -3.2 | +6.1 | -0.1 | +0.8 | 2.0 |
| Raw | HS | -19.9 | -21.6 | -13.0 | -12.9 | 16.5 |
| Raw | all | -22.2 | -23.3 | -13.8 | -14.0 | 18.1 |
| Refined | default | +34.1 | +15.4 | +12.3 | +17.6 | 16.5 |
| Refined | S plane | +6.3 | -6.0 | -1.8 | +2.1 | 4.0 |
| Refined | S const | +3.6 | +15.4 | -2.1 | +2.2 | 2.9 |
| Refined | halo | +15.8 | +11.8 | +6.7 | +10.1 | 10.9 |
| Refined | sil | +32.1 | +13.8 | +10.9 | +16.7 | 15.2 |
| Refined | HS | -1.0 | -6.6 | -4.8 | -1.4 | 3.1 |
| Refined | all | -0.9 | -6.5 | -5.0 | -1.5 | 3.3 |

Notes on reading this table. Raw poses erode the object (the pose error shrinks the fused surface), and the erosion happens to cancel the support slab, which is why the raw default is already at 3.5%. Adding the support correction on raw poses removes volume that was never over-counted, hence 14-18%. Refining the poses removes the erosion and the default jumps to 16.5%, so refined poses need the support correction. S const at +15.4 for sweet potato 212836 is a fallback to the global plane (ring check failed), so its 2.9% median describes three working items and one unchanged default. Median of four items with one meal is not a distribution; the gap between 2.9, 3.1, 3.3 and 4.0 is within what one item moves it.

Repeat means over the two scans of the meal (mean of the two per-scan volumes; difference between the scans in parentheses):

| Poses | Variant | Kiwi mean (mL) | Error | Scan difference | Sweet potato mean (mL) | Error | Scan difference |
|---|---|---|---|---|---|---|---|
| Raw | default | 93.7 | +3.5% | 0.8 | 269.7 | +7.0% | 25.2 |
| Refined | default | 113.9 | +25.9% | 14.9 | 286.9 | +13.9% | 7.8 |
| Refined | S plane | 94.3 | +4.2% | 3.8 | 242.2 | -3.9% | 10.4 |
| Refined | HS | 89.4 | -1.2% | 0.4 | 237.7 | -5.7% | 4.5 |
| Refined | all | 89.4 | -1.2% | 0.6 | 237.4 | -5.8% | 3.9 |

Between-scan differences of the refined HS and all results (0.4-4.5 mL) are smaller than those of the refined default (7.8 and 14.9 mL); the raw default differs by 25.2 mL for the sweet potato.

Real-mask perturbation (refined poses, `mev/pert_*.json`, mask pixels at the stored 960 px long side; perturbation by `pipeline/eval/mask_perturb.py`; dilate k grows the food labels by k pixels, negative k shrinks them). Signed error in percent per item in the order kiwi 212836, sweet potato 212836, sweet potato 213105, kiwi 213105:

| Perturbation | Variant | Kiwi 212836 | Sweet potato 212836 | Sweet potato 213105 | Kiwi 213105 | Median APE |
|---|---|---|---|---|---|---|
| dilate -8 | default | +29.7 | +19.9 | +7.1 | +10.6 | 15.3 |
| dilate -8 | S | +29.7 | +19.9 | -11.4 | -4.6 | 15.7 |
| dilate -8 | all | -17.7 | +3.4 | -16.4 | -14.7 | 15.5 |
| dilate -3 | default | +32.8 | +16.3 | +11.2 | +16.6 | 16.4 |
| dilate -3 | S | +4.9 | +16.3 | -2.7 | +1.3 | 3.8 |
| dilate -3 | all | -5.0 | +11.6 | -8.0 | -5.2 | 6.6 |
| dilate +3 | default | +33.6 | +15.5 | +13.1 | +18.6 | 17.1 |
| dilate +3 | S | +5.9 | -5.5 | -1.5 | +2.1 | 3.8 |
| dilate +3 | all | +2.4 | -4.7 | -2.9 | +0.5 | 2.7 |
| dilate +8 | default | +35.7 | +15.8 | +15.4 | +22.1 | 19.0 |
| dilate +8 | S | +6.8 | -5.8 | -1.0 | +3.0 | 4.4 |
| dilate +8 | all | +6.0 | -5.0 | -1.5 | +2.2 | 3.6 |
| noise sigma 2 | default | +33.6 | +15.9 | +12.5 | +17.5 | 16.7 |
| noise sigma 2 | S | +6.1 | -5.7 | -1.8 | +2.0 | 3.9 |
| noise sigma 2 | all | -2.4 | -7.8 | -6.0 | -2.4 | 4.2 |

Growing the masks by up to 8 px changes S and `all` by less than 1 pp in median. Shrinking by 3 px costs `all` about 3 pp (6.6%), and shrinking by 8 px breaks both (15-16%; S returns exactly the default values for both 212836 items, consistent with a fallback to the global plane). Refine stays on and the poses stay the unperturbed refined ones in these runs.

## Part 5. Simulated evaluation

Cluster evaluation of the new default (D) against S, HS and ALL, run through `mf3d_e2e_run` / `run_meal` on the cluster; statistics by `pipeline/eval/real_defaults_stats.py` into `results/error_budget/real_defaults/stats.csv` (rows below are copied from it; fraction under 5% is the `frac_u5` column). Paired bootstrap, 10000 resamples over items, 95% CI of the median-APE difference against D (positive = worse than D). "Worse / better" counts items whose APE differs from D by more than 2 pp. Truth: MF3D watertight mesh volume else `vol_gt`; NV-3D `vol_gt`. The synthetic r1 rows were already complete in stats.csv, so it was not regenerated. Refine r0 = off, r1 = on with `{"use_masks":true,"raw":true,"stride":2,"win":5,"w_sil":1,"w_obj":1.0,"rule":"object"}`.

### Refine off (r0)

| Set | Refine | Var | n | Median APE % | Median signed % | Mean signed % | Frac < 5% | Delta median APE (pp) [95% CI] | Worse / better by 2 pp | Refine accepted |
|---|---|---|---|---|---|---|---|---|---|---|
| MF3D non-watertight | r0 | D | 165 | 5.70 | +4.96 | +19.37 | 47.3% | - | - | - |
| MF3D non-watertight | r0 | S | 165 | 5.49 | +4.61 | +19.22 | 47.9% | -0.21 [-0.57, +0.17] | 0 / 1 | - |
| MF3D non-watertight | r0 | HS | 165 | 5.44 | +4.76 | +19.11 | 47.9% | -0.27 [-0.45, +0.27] | 0 / 1 | - |
| MF3D non-watertight | r0 | ALL | 165 | 5.34 | +4.36 | +18.77 | 47.3% | -0.37 [-0.70, +0.20] | 0 / 12 | - |
| MF3D watertight 125 | r0 | D | 125 | 2.93 | +0.68 | +6.00 | 68.0% | - | - | - |
| MF3D watertight 125 | r0 | S | 125 | 3.01 | +0.54 | +5.84 | 66.4% | +0.08 [-0.14, +0.31] | 0 / 1 | - |
| MF3D watertight 125 | r0 | HS | 125 | 3.06 | +0.41 | +5.70 | 67.2% | +0.12 [-0.11, +0.42] | 0 / 1 | - |
| MF3D watertight 125 | r0 | ALL | 125 | 3.07 | +0.37 | +5.50 | 68.0% | +0.14 [-0.13, +0.36] | 0 / 1 | - |
| MF3D held-out 63 | r0 | D | 63 | 3.18 | +1.08 | +5.81 | 65.1% | - | - | - |
| MF3D held-out 63 | r0 | S | 63 | 3.40 | +0.89 | +5.59 | 61.9% | +0.22 [-0.28, +0.58] | 0 / 1 | - |
| MF3D held-out 63 | r0 | HS | 63 | 3.50 | +0.79 | +5.48 | 63.5% | +0.32 [-0.23, +0.56] | 0 / 1 | - |
| MF3D held-out 63 | r0 | ALL | 63 | 3.54 | +0.67 | +5.26 | 63.5% | +0.36 [-0.30, +0.78] | 0 / 1 | - |
| NV-3D clean 99 | r0 | D | 99 | 1.98 | -0.44 | +0.48 | 78.8% | - | - | - |
| NV-3D clean 99 | r0 | S | 99 | 2.04 | -0.52 | +0.40 | 78.8% | +0.06 [-0.15, +0.21] | 0 / 0 | - |
| NV-3D clean 99 | r0 | HS | 99 | 2.12 | -0.67 | +0.21 | 78.8% | +0.14 [-0.19, +0.39] | 1 / 0 | - |
| NV-3D clean 99 | r0 | ALL | 99 | 2.13 | -0.83 | +0.11 | 77.8% | +0.15 [-0.22, +0.38] | 1 / 0 | - |
| NV-3D drifted 99 | r0 | D | 99 | 14.03 | -11.43 | -17.56 | 20.2% | - | - | - |
| NV-3D drifted 99 | r0 | S | 99 | 15.29 | -14.84 | -22.91 | 19.2% | +1.26 [-1.40, +5.02] | 26 / 10 | - |
| NV-3D drifted 99 | r0 | HS | 99 | 17.26 | -15.77 | -24.33 | 19.2% | +3.23 [-1.01, +7.17] | 41 / 12 | - |
| NV-3D drifted 99 | r0 | ALL | 99 | 21.55 | -21.10 | -30.02 | 12.1% | +7.52 [+2.58, +14.42] | 62 / 13 | - |
| NV-3D drifted TEST half | r0 | D | 41 | 13.39 | -7.61 | -14.11 | 17.1% | - | - | - |
| NV-3D drifted TEST half | r0 | S | 41 | 13.37 | -13.37 | -19.85 | 17.1% | -0.02 [-4.24, +4.20] | 13 / 5 | - |
| NV-3D drifted TEST half | r0 | HS | 41 | 13.89 | -13.89 | -21.27 | 19.5% | +0.50 [-3.66, +6.63] | 16 / 7 | - |
| NV-3D drifted TEST half | r0 | ALL | 41 | 19.19 | -19.19 | -27.60 | 17.1% | +5.80 [-0.38, +16.92] | 23 / 8 | - |
| NV-3D drifted dev half | r0 | D | 58 | 15.43 | -13.23 | -19.99 | 22.4% | - | - | - |
| NV-3D drifted dev half | r0 | S | 58 | 19.42 | -18.45 | -25.07 | 20.7% | +3.99 [-1.00, +8.19] | 13 / 5 | - |
| NV-3D drifted dev half | r0 | HS | 58 | 20.80 | -19.91 | -26.49 | 19.0% | +5.37 [-0.33, +9.90] | 25 / 5 | - |
| NV-3D drifted dev half | r0 | ALL | 58 | 22.07 | -21.57 | -31.73 | 8.6% | +6.64 [+2.51, +16.20] | 39 / 5 | - |
| MF3D drift held-out 63 | r0 | D | 63 | 12.31 | -1.29 | -0.67 | 30.2% | - | - | - |
| MF3D drift held-out 63 | r0 | S | 63 | 11.71 | -2.93 | -5.99 | 27.0% | -0.60 [-5.16, +4.70] | 14 / 10 | - |
| MF3D drift held-out 63 | r0 | HS | 63 | 11.29 | -4.60 | -6.90 | 25.4% | -1.02 [-5.69, +5.43] | 17 / 12 | - |
| MF3D drift held-out 63 | r0 | ALL | 63 | 12.76 | -7.40 | -11.47 | 22.2% | +0.45 [-3.26, +5.19] | 27 / 20 | - |
| MF3D 5mm-corr held-out 63 | r0 | D | 63 | 5.90 | +5.07 | +11.38 | 46.0% | - | - | - |
| MF3D 5mm-corr held-out 63 | r0 | S | 63 | 5.36 | +4.18 | +9.52 | 49.2% | -0.54 [-2.84, +0.55] | 2 / 18 | - |
| MF3D 5mm-corr held-out 63 | r0 | HS | 63 | 5.02 | +4.17 | +9.15 | 49.2% | -0.88 [-3.47, +0.60] | 2 / 21 | - |
| MF3D 5mm-corr held-out 63 | r0 | ALL | 63 | 4.07 | +3.10 | +8.17 | 52.4% | -1.83 [-4.26, -0.02] | 3 / 27 | - |

### Refine on (r1)

Refine acceptance is the share of scans in which the multi-view pose refinement passed its self-check: 0% on clean sets (the poses are already right, so refined output equals unrefined, hence r1 = r0 on MF3D held-out and NV-3D clean) and 96-100% on the drifted sets.

| Set | Refine | Var | n | Median APE % | Median signed % | Mean signed % | Frac < 5% | Delta median APE (pp) [95% CI] | Worse / better by 2 pp | Refine accepted |
|---|---|---|---|---|---|---|---|---|---|---|
| MF3D held-out 63 | r1 | D | 63 | 3.18 | +1.08 | +5.81 | 65.1% | - | - | 0% |
| MF3D held-out 63 | r1 | S | 63 | 3.40 | +0.89 | +5.59 | 61.9% | +0.22 [-0.28, +0.58] | 0 / 1 | 0% |
| MF3D held-out 63 | r1 | HS | 63 | 3.50 | +0.79 | +5.48 | 63.5% | +0.32 [-0.23, +0.56] | 0 / 1 | 0% |
| MF3D held-out 63 | r1 | ALL | 63 | 3.54 | +0.67 | +5.26 | 63.5% | +0.36 [-0.30, +0.78] | 0 / 1 | 0% |
| NV-3D clean 99 | r1 | D | 99 | 1.98 | -0.44 | +0.48 | 78.8% | - | - | 0% |
| NV-3D clean 99 | r1 | S | 99 | 2.04 | -0.52 | +0.40 | 78.8% | +0.06 [-0.15, +0.21] | 0 / 0 | 0% |
| NV-3D clean 99 | r1 | HS | 99 | 2.12 | -0.67 | +0.21 | 78.8% | +0.14 [-0.19, +0.39] | 1 / 0 | 0% |
| NV-3D clean 99 | r1 | ALL | 99 | 2.13 | -0.83 | +0.11 | 77.8% | +0.15 [-0.22, +0.38] | 1 / 0 | 0% |
| NV-3D drifted 99 | r1 | D | 99 | 4.09 | -0.45 | -2.98 | 56.6% | - | - | 96% |
| NV-3D drifted 99 | r1 | S | 99 | 4.23 | -0.59 | -3.54 | 55.6% | +0.14 [-0.34, +0.62] | 2 / 0 | 96% |
| NV-3D drifted 99 | r1 | HS | 99 | 4.22 | -0.69 | -3.83 | 60.6% | +0.14 [-0.64, +0.43] | 2 / 2 | 96% |
| NV-3D drifted 99 | r1 | ALL | 99 | 4.20 | -1.39 | -4.41 | 61.6% | +0.11 [-0.86, +0.43] | 3 / 4 | 96% |
| NV-3D drifted TEST half | r1 | D | 41 | 4.51 | -0.44 | -1.59 | 51.2% | - | - | 98% |
| NV-3D drifted TEST half | r1 | S | 41 | 4.14 | -0.45 | -1.74 | 53.7% | -0.38 [-0.60, +0.27] | 0 / 0 | 98% |
| NV-3D drifted TEST half | r1 | HS | 41 | 4.22 | -0.69 | -2.05 | 56.1% | -0.29 [-1.01, +0.77] | 0 / 1 | 98% |
| NV-3D drifted TEST half | r1 | ALL | 41 | 4.58 | -1.39 | -2.45 | 56.1% | +0.06 [-1.03, +0.91] | 0 / 2 | 98% |
| NV-3D drifted dev half | r1 | D | 58 | 3.93 | -0.70 | -3.97 | 60.3% | - | - | 95% |
| NV-3D drifted dev half | r1 | S | 58 | 4.24 | -0.75 | -4.81 | 56.9% | +0.31 [-0.22, +0.92] | 2 / 0 | 95% |
| NV-3D drifted dev half | r1 | HS | 58 | 4.23 | -0.78 | -5.09 | 63.8% | +0.29 [-0.62, +0.60] | 2 / 1 | 95% |
| NV-3D drifted dev half | r1 | ALL | 58 | 4.14 | -1.18 | -5.79 | 65.5% | +0.21 [-0.96, +0.53] | 3 / 2 | 95% |
| MF3D drift held-out 63 | r1 | D | 63 | 4.42 | +0.83 | +7.67 | 54.0% | - | - | 100% |
| MF3D drift held-out 63 | r1 | S | 63 | 4.78 | +0.83 | +7.49 | 54.0% | +0.36 [-0.28, +0.53] | 0 / 1 | 100% |
| MF3D drift held-out 63 | r1 | HS | 63 | 4.60 | +0.88 | +7.32 | 54.0% | +0.18 [-0.58, +0.34] | 0 / 1 | 100% |
| MF3D drift held-out 63 | r1 | ALL | 63 | 4.70 | +0.93 | +6.06 | 50.8% | +0.28 [-0.58, +0.98] | 0 / 2 | 100% |

Observations. On the clean sets (MF3D 165, 125 and 63, NV-3D clean) S is neutral: +0.08 to +0.22 pp worse on the verified subsets, -0.21 pp on the non-watertight set, all CIs include 0, 0 items worse by 2 pp. HS and ALL are a little worse than D on the held-out, watertight and clean sets (+0.12 to +0.36 pp). On the drifted sets without refine every flag is worse or unchanged (NV-3D drifted 99: D 14.03, S 15.29, HS 17.26, ALL 21.55; the ALL difference is significant). With refine on, the drifted sets return to 4-5% median and the flags change the median by -0.4 to +0.4 pp, all CIs spanning 0; the one sub-case where S is notably better is NV-3D TEST half r1 (4.14 against 4.51, CI [-0.60, +0.27]). The granola bar failure (GT 2.2 mL; D -3.6%, S -41.8%, HS -46.1%, ALL -61.6%, lift 3.8 mm) is in the per-item rows of `items.csv` and `worse.csv`; the median hides it. Refine was refused for that scan, so it appears identically in r0 and r1.

### Mask-perturbation sensitivity, MF3D held-out 63, refine off

Perturbation units are mask pixels of the stored 480x360 ground-truth masks. D median APE 3.18.

| Perturbation | Var | Median APE % | Delta vs D (pp) [95% CI] | Median signed % | Worse / better by 2 pp | Support-local fallback |
|---|---|---|---|---|---|---|
| dilate -3 px | S | 3.75 | +0.57 [-0.34, +0.86] | +0.94 | 1 / 2 | 7.9% |
| dilate -3 px | ALL | 13.28 | +10.10 [+7.24, +13.27] | -11.93 | 46 / 16 | 7.9% |
| dilate -2 | S | 3.53 | +0.35 [-0.24, +0.58] | +0.75 | 0 / 1 | 6.3% |
| dilate -2 | ALL | 8.68 | +5.50 [+2.77, +6.91] | -5.33 | 37 / 21 | 6.3% |
| dilate -1 | S | 3.31 | +0.13 [-0.29, +0.44] | +0.65 | 0 / 1 | 6.3% |
| dilate -1 | ALL | 5.29 | +2.11 [+0.54, +3.83] | -1.36 | 22 / 22 | 6.3% |
| dilate +1 | S | 3.58 | +0.39 [-0.12, +0.56] | +0.85 | 0 / 0 | 1.6% |
| dilate +1 | ALL | 3.50 | +0.32 [-0.20, +0.57] | +0.61 | 0 / 1 | 1.6% |
| dilate +2 | S | 3.36 | +0.18 [-0.20, +0.40] | +1.01 | 0 / 0 | 0.0% |
| dilate +2 | ALL | 3.35 | +0.16 [-0.13, +0.57] | +0.69 | 0 / 0 | 0.0% |
| dilate +3 | S | 3.59 | +0.40 [+0.00, +0.61] | +1.08 | 0 / 0 | 0.0% |
| dilate +3 | ALL | 3.64 | +0.46 [-0.01, +0.69] | +0.88 | 0 / 0 | 0.0% |
| noise sigma 1 | S | 3.34 | +0.16 [-0.05, +0.42] | +0.89 | 0 / 1 | 3.2% |
| noise sigma 1 | ALL | 4.92 | +1.74 [+0.04, +2.89] | -0.61 | 19 / 19 | 3.2% |
| noise sigma 2 | S | 3.27 | +0.09 [-0.13, +0.44] | +0.72 | 0 / 0 | 0.0% |
| noise sigma 2 | ALL | 6.25 | +3.06 [+1.02, +6.27] | -3.37 | 31 / 24 | 0.0% |

S stays within +0.6 pp of D at every setting and its CIs include 0 apart from dilate +3 (lower bound +0.00). ALL is fragile when masks shrink or jitter: dilate -3 gives 13.28% (+10.10 pp, CI [+7.24, +13.27], 46 items worse and 16 better), noise sigma 2 gives 6.25%, and ALL is fine only for dilated masks. This agrees with the real-scan perturbation in Part 4.

### Analytic shapes (flat table, no plate)

`pipeline/eval/real_defaults_analytic.py`, 18 stock shapes, two noise settings as named by the script argument (2 and 5c). The support-local estimate should be about 0 here.

| Noise | Var | n | Median APE % | Delta vs D (pp) [95% CI] | Worse / better by 2 pp |
|---|---|---|---|---|---|
| 2 | D | 18 | 3.62 | - | - |
| 2 | S | 18 | 3.66 | +0.04 [-0.00, +0.31] | 0 / 0 |
| 2 | HS | 18 | 3.64 | +0.03 [+0.00, +0.47] | 0 / 0 |
| 2 | ALL | 18 | 3.76 | +0.14 [+0.00, +0.66] | 0 / 0 |
| 5c | D | 18 | 2.05 | - | - |
| 5c | S | 18 | 2.59 | +0.54 [+0.01, +1.21] | 2 / 0 |
| 5c | HS | 18 | 2.94 | +0.89 [+0.25, +1.45] | 2 / 0 |
| 5c | ALL | 18 | 3.07 | +1.02 [+0.30, +2.13] | 4 / 0 |

On flat tables with no plate the flags cost accuracy, and the cost is larger with the 5c noise setting (the cause was not diagnosed; support-local fell back for 5.6% of shapes).

### Synthetic v4 (uninformative)

`pipeline/eval/real_defaults_synth.py`, 150 items. No container templates are passed, so a plate is a plain table-plane support, and the default's median APE is 52.6% (45.5% with refine). The support-local fallback fires for 59% of items (63% with refine). The flag differences (S +3.6 pp, CI [-2.8, +10.7]) are far below the noise of a baseline that is already wrong by half. Do not draw conclusions from this set in either direction.

## Part 6. What is and is not established on real data

Established:

- The default over-counts the real scans by 12-34% with refined poses; the main cause is the support slab (4-11 mm lift times footprint, 3.1 mL/mm for the kiwi and 5.5-6.8 mL/mm for the sweet potato), with the depth halo second (6-17 mL per item).
- No systematic depth scale or offset exists in these scans once poses are refined (table residual under 1 mm, no dependence on camera height; object heights repeat to 0.6 mm).
- ARKit confidence cannot be used to find bleed pixels (AUC 0.50).
- With refined poses the four items reach 4.0% median under S, 3.1% under HS and 3.3% under all; support-local on raw poses over-corrects by 14-15%.

Not established:

- Any claim that sub-5% volume error holds on real phone data. The data are one meal, two scans of it (repeats, not independent samples), four items. The ground truth is mass divided by a handbook density (itself uncertain by a few percent), not a measured volume. A median of 3-4% over four items with a few percent of reference uncertainty cannot support or refute a 5% claim.
- That any flag helps on real data. The refined-plus-S result (4.0%) is statistically indistinguishable from the existing default on raw poses (3.5%).
- Generality of the halo band (2 px, 3 mm) and ring (3-7 px): chosen by the diagnosis agent from these two scans.
- Support under a sloped plate: the ring over-estimates the lift for the sweet potato on the plate in 212836 (11.0 against 7.6 mm for GT), ending 6-8% low. Plate-sloped supports need a better surface model, and the support lift needs about 1 mm accuracy because each mm is 3-7 mL on these items, which is 3-7% of the item volume.

## Part 7. Not done

- The simulated mask-perturbation sweep is refine-off only; no refine-on perturbation run exists. The real-scan perturbation runs reuse the stored refined poses.
- No MF3D two-item occlusion check of the silhouette carve (a neighbour's mask inside the union is the intended protection and is untested on real data).
- Synthetic v4 is uninformative as run (no container templates).
- The drifted NV-3D no-refine reference was not re-run for this comparison; the r0 drifted rows above are from the cluster run listed below.
- The other sbatch scripts pinned to legacy in Part 1 were not re-run after the change; only the pinned flag was checked.
- The needed next step is a real ground truth that is a measured volume (water displacement) on more than one meal.

## Jobs

| Purpose | Job IDs |
|---|---|
| Part 1, default-change confirmation | 32919112-15 |
| Part 2c main grid | 32926757-32926783 and 32926833-32926841 |
| Mask perturbation | 32926842-32926857 |
| Analytic shapes | 32926917 |
| Synthetic v4 | 32926918 |

## Files

- Diagnosis: `results/error_budget/halo_diag/` (`decomposition.csv`, `*.halo.json`, `*.support.json`, `*.carve.json`, `*.other.json`, `halo_profile.png`, `vol_vs_dz.png`; scripts `pipeline/eval/halo_report.py`, `mask_evidence_real.py`).
- Cluster evaluation: `results/error_budget/real_defaults/{stats,aux,items,worse}.csv`.
- Real-scan sweeps: `results/error_budget/real_defaults/mev/` (`r212836.json`, `r213105.json`, `pert_*.json`, `table.py`, `table2.py`).
- Code: `pipeline/foodscan/mask_evidence.py`, edits in `run_meal.py`, `volume.py`, `loader.py`, `pipeline/eval/mf3d_e2e_run.py`; tests `pipeline/tests/test_mask_evidence.py`, `test_mask_perturb.py`, `test_real_defaults_stats.py`.

## Verification

Test suite (`cd pipeline && python -m pytest tests -q`), run twice: 252 passed, 22 skipped, 2 warnings both times (231.9 s and 230.3 s). No code was changed for this write-up.
