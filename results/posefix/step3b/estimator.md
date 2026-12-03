# g_level estimator stage (docs/POSE_DEPTH_REFINE.md section 6)

25 DEV scenes, medians with 95 % scene-bootstrap CI. Frame up error = angle between +Y and the true table normal in the (leveled) frame; plane = the support plane the pipeline fits (gate named in the row), height = above the true table at the dish centre (signed: positive = plane above truth).

## GT diagnostic: does averaging the pose-implied gravity over frames give an unbiased up? (implied up = R_i R_G,i^T Y)

| poses | angle of the mean to +Y (deg) | RMS per-frame angle (deg) | median per-frame (deg) | max per-frame (deg) |
|---|---|---|---|---|
| exported | 2.05 [1.26, 2.46] | 2.48 [1.64, 3.09] | 2.00 [1.54, 2.90] | 3.68 [3.43, 4.80] |
| shipped refined (R0) | 2.05 [1.26, 2.46] | 2.06 [1.28, 2.47] | 2.08 [1.25, 2.47] | 2.31 [1.54, 2.87] |
| GT | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |

Share of the per-frame RMS that is a coherent (mean) offset, median: exported 0.79 [0.74, 0.82], R0 0.99 [0.99, 1.00] (1 = the per-frame errors are all the same rotation, so averaging does not remove them).

## R0: what the pipeline's plane does with the gate (should the fallback fire?)

Frame up error of R0: 2.10 [1.32, 2.68] deg.

| gate | n | fallback fires | fit vs +Y (deg) | normal vs true (deg) | height abs (mm) | height signed (mm) |
|---|---|---|---|---|---|---|
| hard | 25 | 12 | 1.95 [1.18, 2.43] | 1.90 [0.14, 2.57] | 0.84 [0.57, 2.06] | 0.32 [-0.21, 1.49] |
| fit | 25 | 0 | 1.95 [1.18, 2.43] | 0.11 [0.07, 0.15] | 0.57 [0.32, 1.27] | 0.32 [0.25, 0.66] |
| shrink | 25 | 0 | 1.95 [1.18, 2.43] | 0.11 [0.07, 0.15] | 0.56 [0.30, 1.30] | 0.32 [0.24, 0.66] |

## Variants (R0 leveled by one global rotation)

| variant | refused | rotation applied (deg) | estimator error vs true up, R0 frame (deg) | frame up error after (deg) | paired up vs R0 | plane (hard gate): fallback fires | normal vs true (deg) | height abs (mm) | height signed (mm) | paired height abs vs R0 (mm) | height abs, gate off (mm) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| R0 (none) | 0 | 0 | | 2.10 [1.32, 2.68] | | 12 / 25 | 1.90 [0.14, 2.57] | 0.84 [0.57, 2.06] | 0.32 [-0.21, 1.49] | | 0.57 [0.32, 1.27] |
| g1 | 5 | 1.99 [1.17, 2.45] | 0.10 [0.05, 0.16] | 0.15 [0.06, 0.19] | -1.94 [-2.45, -1.20] | 5 / 25 | 0.14 [0.10, 0.21] | 0.64 [0.32, 1.84] | 0.32 [0.28, 1.25] | -0.20 [-1.30, 0.02] | 0.57 [0.32, 1.27] |
| g2 | 7 | 1.70 [1.05, 2.28] | 0.22 [0.14, 0.32] | 0.32 [0.17, 1.32] | -1.78 [-2.18, -0.87] | 5 / 25 | 0.14 [0.10, 0.21] | 0.64 [0.32, 1.84] | 0.32 [0.28, 1.25] | -0.20 [-1.30, 0.02] | 0.57 [0.32, 1.27] |
| g3 (oracle IMU) | 6 | 2.01 [1.25, 2.36] | 0.07 [0.04, 0.10] | 0.08 [0.06, 0.21] | -2.01 [-2.46, -1.24] | 6 / 25 | 0.15 [0.11, 0.22] | 0.66 [0.32, 1.94] | 0.35 [0.28, 1.49] | -0.18 [-1.14, 0.07] | 0.57 [0.32, 1.27] |
| g4 | 5 | 1.99 [1.17, 2.45] | 0.10 [0.05, 0.16] | 0.15 [0.06, 0.19] | -1.94 [-2.45, -1.20] | 5 / 25 | 0.14 [0.10, 0.21] | 0.64 [0.32, 1.84] | 0.32 [0.28, 1.25] | -0.20 [-1.30, 0.02] | 0.57 [0.32, 1.27] |
| g1_cap8 (post hoc: rotation cap 8 deg, no centre cap) | 1 | 1.99 [1.17, 2.45] | 0.10 [0.05, 0.16] | 0.10 [0.05, 0.16] | -2.00 [-2.56, -1.22] | 1 / 25 | 0.11 [0.07, 0.15] | 0.57 [0.32, 1.27] | 0.32 [0.25, 0.66] | -0.27 [-1.60, -0.00] | 0.57 [0.32, 1.27] |

Selection (lowest rank sum of median up error and median absolute dish-centre height error among g1, g2, g4; g3 is an oracle reference, not eligible): rank sums {'g1': 1, 'g2': 2, 'g4': 1} -> **g1**.
