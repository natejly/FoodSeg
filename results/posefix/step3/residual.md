# Step 3a: residual error of the shipped refinement

**Summary (auto-generated from the tables below).** After the shipped refinement the rigid-aligned pose residual is small and mostly random per frame: largest components (mm, rotations converted at the median camera-to-surface depth): rotation about table normal (yaw), as displacement at median depth 1.77; rotation about optical axis (roll), as displacement 1.43; translation lateral (in the table plane) 1.26; rotation about horizontal axes (tilt), as displacement 0.75; translation along table normal 0.20. Share of the translation residual energy in the smooth (low-pass, 5 frames) part: 0.33; rotation 0.48; the mean rotation error vector over frames is 0.12 deg against 0.41 deg total, the mean signed yaw -0.03 deg (CI includes 0), so the rigid-aligned residual is NOT a consistent bias. What it does to the volume stage is larger than its size suggests: the support plane the pipeline fits on the fused cloud of these poses is off the GT-geometry plane at the dish centre by 4.39 mm (median absolute; GT poses with the same noisy depth: 0.54 mm), signed median 0.20 mm with 48% of scenes negative, i.e. large but with no consistent sign; its fit disagrees with gravity by 1.95 deg (GT poses 0.03) and the gravity fallback fires in 48% of scenes: the table of the fused cloud is tilted about 2.0 deg from true up while the rigid-aligned tilt of the same cloud is only 0.12 deg, i.e. mostly a global rotation of the refined frame (the raw, frame-0-anchored pose rotation error is not reduced by the refinement, `step1/report.md`), and the volume stage does use gravity (up hint, fallback plane).

25 DEV scenes (c1 list); the shipped refinement was accepted by its gate on 23.  Medians over scenes with 95 % scene-bootstrap CI.  Rigid alignment of the camera centres to GT, ARKit world frame (table normal = y).  Poses used = what the pipeline fused (refined when accepted, else exported).

## Pose residual after refinement (exported in the last column for reference)

| component | refined (used) | exported |
|---|---|---|
| translation, total, median (mm) | 1.31 [1.19, 1.58] | 7.82 [6.46, 10.16] |
| translation along table normal |.| (mm) | 0.20 [0.16, 0.26] | 2.44 [1.99, 3.27] |
| translation lateral (mm) | 1.26 [1.13, 1.52] | 6.95 [5.72, 8.66] |
| translation along optical axis |.| (mm) | 0.37 [0.29, 0.43] | 2.27 [1.44, 3.28] |
| translation in image plane (mm) | 1.19 [1.11, 1.40] | 7.35 [5.82, 8.40] |
| rotation, total (deg) | 0.41 [0.34, 0.60] | 2.30 [1.67, 2.62] |
| rotation about table normal |.| (deg) | 0.36 [0.30, 0.48] | 1.03 [0.80, 1.22] |
| rotation about horizontal axes (tilt) (deg) | 0.16 [0.14, 0.21] | 1.59 [1.13, 2.02] |
| rotation about optical axis |.| (deg) | 0.32 [0.21, 0.34] | 1.03 [0.69, 1.39] |
| rotation about image axes (deg) | 0.29 [0.26, 0.33] | 1.69 [1.37, 1.97] |
| translation RMS, smooth part (mm) | 0.87 [0.80, 1.09] | 7.96 [6.33, 11.78] |
| translation RMS, jitter part (mm) | 1.26 [1.13, 1.53] | 2.57 [2.28, 2.90] |
| translation: share of energy in the smooth part | 0.33 [0.26, 0.38] | 0.93 [0.85, 0.94] |
| rotation RMS, smooth part (deg) | 0.36 [0.30, 0.46] | 2.47 [1.73, 2.78] |
| rotation RMS, jitter part (deg) | 0.39 [0.33, 0.46] | 0.31 [0.27, 0.34] |
| rotation: share of energy in the smooth part | 0.48 [0.39, 0.60] | 0.98 [0.98, 0.99] |
| table-normal translation: smooth share | 0.33 [0.21, 0.47] | 0.81 [0.69, 0.89] |
| tilt vector: smooth share | 0.64 [0.55, 0.77] | 0.99 [0.98, 0.99] |
| mean rotation error vector over frames, norm (deg) (systematic global rotation) | 0.12 [0.10, 0.16] | 1.54 [1.25, 1.78] |
| mean tilt vector over frames, norm (deg) | 0.06 [0.04, 0.08] | 1.38 [0.87, 1.58] |
| mean table-normal translation, signed (mm) | -0.00 [-0.00, 0.00] | -0.00 [-0.00, 0.00] |
| mean yaw, signed (deg) | -0.03 [-0.09, 0.10] | -0.45 [-0.91, -0.01] |

Equivalent displacement of the rotation residual at the median camera-to-surface depth (0.27 [0.26, 0.28] m), after refinement:

| rotation component | displacement (mm) |
|---|---|
| r_yaw_equiv_mm | 1.77 [1.45, 2.24] |
| r_tilt_equiv_mm | 0.75 [0.69, 0.99] |
| r_roll_equiv_mm | 1.43 [0.96, 1.73] |
| r_pan_equiv_mm | 1.44 [1.20, 1.61] |

## Fused-cloud support plane and scale vs the true table plane / GT geometry

Poses = shipped-refinement output (used) or exported; depth = noisy (as scanned) or clean (gt/depth_clean); gt_clean = GT poses + clean depth = the floor of the plane fit itself (the nominal plane of gt.json differs from the rendered table by a fraction of a mm). 'rel' columns are measured against that GT-geometry plane. Offset at the dish centre, signed: negative = fitted plane BELOW the GT plane (food looks taller). Scale: Sim(3) fit of the cloud to the GT-pose clean cloud on the same pixels, > 0 = cloud too large.

| cloud | n | tilt vs nominal plane (deg) | tilt rel to GT-geometry plane (deg) | height offset rel, abs (mm) | height offset rel, signed (mm) | share of scenes with negative offset | scale error abs (%) | scale error signed (%) | share negative |
|---|---|---|---|---|---|---|---|---|---|
| cloud_used/used_noisy | 25 | 0.12 [0.06, 0.14] | 0.12 [0.06, 0.14] | 0.43 [0.25, 0.84] | 0.30 [-0.04, 0.71] | 0.32 | 0.145 [0.079, 0.199] | 0.040 [-0.079, 0.155] | 0.40 |
| cloud_used/used_clean | 25 | 0.06 [0.04, 0.08] | 0.07 [0.05, 0.09] | 0.48 [0.16, 0.78] | 0.19 [0.00, 0.62] | 0.28 | 0.029 [0.013, 0.051] | 0.013 [-0.005, 0.031] | 0.40 |
| cloud_used/gt_noisy | 25 | 0.06 [0.04, 0.09] | 0.05 [0.04, 0.09] | 0.21 [0.10, 0.29] | 0.07 [-0.10, 0.25] | 0.44 | 0.122 [0.085, 0.203] | 0.030 [-0.104, 0.089] | 0.44 |
| cloud_used/gt_clean | 25 | 0.01 [0.01, 0.01] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 | 0.000 [0.000, 0.000] | 0.000 [-0.000, 0.000] | 0.48 |
| cloud_exported/used_noisy | 25 | 1.31 [1.05, 1.68] | 1.31 [1.04, 1.68] | 1.24 [0.63, 2.34] | 1.01 [-0.04, 2.06] | 0.32 | 0.259 [0.187, 0.509] | 0.213 [0.013, 0.509] | 0.28 |
| cloud_exported/used_clean | 25 | 1.31 [0.94, 1.81] | 1.32 [0.93, 1.79] | 1.11 [0.71, 2.11] | 0.79 [-0.22, 1.94] | 0.36 | 0.176 [0.089, 0.359] | 0.166 [0.018, 0.359] | 0.20 |
| cloud_exported/gt_noisy | 25 | 0.06 [0.04, 0.09] | 0.05 [0.04, 0.09] | 0.21 [0.10, 0.29] | 0.07 [-0.10, 0.25] | 0.44 | 0.122 [0.085, 0.203] | 0.030 [-0.104, 0.089] | 0.44 |
| cloud_exported/gt_clean | 25 | 0.01 [0.01, 0.01] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 | 0.000 [0.000, 0.000] | 0.000 [-0.000, 0.000] | 0.48 |

## The support plane the PIPELINE fits (foodscan.volume.fit_support_plane_info on the TSDF cloud of the used poses, raw ARKit frame; true up = ARKit y)

Height offset at the dish centre against the GT-geometry plane (signed: negative = plane below truth, food looks taller). gravity fallback = the fit was more than 2 deg off gravity and was replaced by the horizontal plane through the lowest band.

| poses | n | normal vs true normal (deg) | fit vs gravity (deg) | share gravity fallback | height offset abs (mm) | height offset signed (mm) | share negative | signed, fallback scenes (mm) | signed, fitted-plane scenes (mm) | abs, fallback scenes (mm) | abs, fitted-plane scenes (mm) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| pipe_used | 25 | 0.45 [0.00, 0.90] | 1.95 [1.18, 2.43] | 0.48 | 4.39 [2.59, 5.57] | 0.20 [-2.58, 2.77] | 0.48 | 2.68 [-3.22, 5.48] | -0.34 [-5.40, 2.45] | 4.84 [2.68, 6.36] (n=12) | 2.74 [1.29, 6.45] (n=13) |
| pipe_gt | 25 | 0.03 [0.02, 0.06] | 0.03 [0.02, 0.06] | 0.00 | 0.54 [0.43, 0.68] | -0.54 [-0.68, -0.43] | 1.00 | n/a | -0.54 [-0.68, -0.43] | n/a (n=0) | 0.54 [0.43, 0.68] (n=25) |
| pipe_exported | 25 | 1.00 [0.00, 1.29] | 1.58 [1.18, 2.68] | 0.32 | 2.92 [1.80, 7.28] | -0.66 [-3.68, 1.97] | 0.56 | 0.58 [-4.76, 8.35] | -0.84 [-5.33, 1.97] | 4.00 [1.64, 8.35] (n=8) | 2.28 [1.74, 7.46] (n=17) |

Reproduction check: angle between this refit's plane normal (used poses) and the normal stored in the rung-B run json, over 25 scenes: median 0.0, max 0.0 deg.

Plane the shipped run itself fitted (stored in the rung-B run json): tilt vs gravity 1.95 [1.18, 2.43] deg; angle of its normal to ARKit y 0.45 [0.00, 0.90] deg (raw frame: includes any global rotation of the refined frame, which does not change volume).

## Does the support-plane error reach the volume? (first order, per item)

Plane error at an item = height of the pipeline's fitted plane above the GT-geometry plane at the item centroid (the plane B used). First-order prediction of its effect on the item's volume: (estimate - truth) contribution X = - A err (A = footprint). Per mm of plane height offset an item of median size changes by 5.49 % of its GT volume (median item mean height 18.7 mm); per degree of tilt at the median distance from the dish centre (42 mm) by 4.11 %. Median |X| = 9.5 mL against a median |estimate - GT| of 6.3 mL (78 items, 25 scenes).

Observed (estimate - GT) regressed on X, through the origin: slope 0.41 [-0.06, 0.86] (1 would be full first-order propagation, 0 none); Spearman 0.36 [0.04, 0.58].

What-if: V' = V + lam A (err_B - err_new) (lam = 1 undamped first order; lam = the fitted slope, in-sample, exploratory). Per-item strict median APE (%):

| plane used | lam | APE (%) | paired d vs B |
|---|---|---|---|
| B (as run) | | 15.0 [11.0, 23.3] | ref |
| true plane (GT geometry) | 1 | 26.6 [23.7, 36.9] | 11.6 [4.5, 18.7] |
| true plane (GT geometry) | 0.41 | 16.3 [11.3, 24.0] | 1.3 [-4.7, 5.8] |
| plane from GT poses, noisy depth | 1 | 28.1 [21.3, 38.0] | 13.1 [3.5, 20.8] |
| plane from GT poses, noisy depth | 0.41 | 16.6 [9.7, 24.2] | 1.5 [-5.1, 6.1] |
| true height offset, own tilt | 1 | 26.3 [22.1, 37.1] | 11.3 [3.7, 20.2] |
| true height offset, own tilt | 0.41 | 16.2 [10.9, 24.8] | 1.2 [-4.8, 5.9] |
| own height offset, true tilt | 1 | 15.0 [10.5, 23.9] | 0.0 [-2.0, 1.6] |
| own height offset, true tilt | 0.41 | 14.6 [11.0, 23.3] | -0.4 [-2.0, 0.7] |
