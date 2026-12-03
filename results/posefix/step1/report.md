# Step 1: pose error of the exported poses, before / after the pipeline refinement, and relation to volume error

Scenes: 25 DEV scenes (c1 list, 79 items). Medians over scenes with 95 % scene-bootstrap CI. Pose error is per-frame, summarised per scene, then median over scenes.

## Pose error (rigid alignment over camera centres unless stated)

| quantity | exported | refined (shipped: refused scenes keep exported) | refined, accepted scenes only | exported, same scenes |
|---|---|---|---|---|
| raw translation med (mm) | 12.76 [10.97, 14.85] | 13.55 [8.89, 16.12] | 13.03 [8.89, 16.12] | 12.48 [9.85, 14.17] |
| raw translation p90 (mm) | 24.58 [18.33, 34.10] | 17.45 [13.79, 21.79] |  |  |
| raw translation max (mm) | 27.00 [19.92, 39.08] | 18.98 [15.14, 23.03] |  |  |
| raw rotation med (deg) | 2.67 [1.81, 3.62] | 2.45 [1.70, 3.38] | 2.45 [1.52, 3.23] | 2.67 [1.81, 3.62] |
| raw rotation p90 (deg) | 4.76 [3.23, 6.23] | 3.29 [2.15, 3.71] |  |  |
| raw rotation max (deg) | 4.98 [3.51, 6.61] | 3.51 [2.36, 4.29] |  |  |
| rigid translation med (mm) | 7.82 [6.46, 10.16] | 1.31 [1.19, 1.58] | 1.30 [1.19, 1.44] | 7.82 [6.46, 9.40] |
| rigid translation p90 (mm) | 13.34 [10.29, 19.25] | 2.24 [2.09, 3.05] |  |  |
| rigid translation max (mm) | 15.77 [14.05, 23.10] | 3.14 [2.80, 4.06] |  |  |
| rigid rotation med (deg) | 2.30 [1.67, 2.62] | 0.41 [0.34, 0.60] | 0.40 [0.34, 0.48] | 2.30 [1.67, 2.62] |
| rigid rotation p90 (deg) | 3.48 [2.64, 4.16] | 0.83 [0.76, 1.07] |  |  |
| rigid rotation max (deg) | 4.04 [2.97, 4.69] | 1.14 [1.03, 1.31] |  |  |
| rotonly translation med (mm) | 8.43 [6.64, 10.70] | 1.44 [1.17, 1.59] | 1.41 [1.17, 1.49] | 8.43 [6.64, 10.66] |
| rotonly translation p90 (mm) | 13.86 [10.54, 20.31] | 2.51 [2.16, 3.19] |  |  |
| rotonly translation max (mm) | 15.46 [14.66, 24.92] | 3.56 [2.93, 4.19] |  |  |
| rotonly rotation med (deg) | 1.48 [1.21, 2.16] | 0.41 [0.32, 0.45] | 0.41 [0.32, 0.44] | 1.48 [1.21, 2.04] |
| rotonly rotation p90 (deg) | 2.51 [1.81, 3.52] | 0.83 [0.74, 0.95] |  |  |
| rotonly rotation max (deg) | 3.03 [2.17, 3.74] | 1.07 [0.99, 1.28] |  |  |
| rigid_slope_mm_per_frame | 0.13 [0.03, 0.29] | -0.02 [-0.03, 0.00] | | |
| rigid_first_mm | 10.64 [7.81, 12.98] | 1.51 [1.17, 2.03] | | |
| rigid_last_mm | 14.00 [9.38, 19.77] | 1.13 [0.99, 1.51] | | |
| rigid_last_minus_first_mm | 3.80 [-0.42, 7.90] | -0.42 [-0.68, 0.04] | | |
| rigid_loop_gap_mm | 20.98 [16.44, 35.93] | 2.08 [1.35, 2.39] | | |
| n_jumps | 2.00 [2.00, 3.00] | 2.00 [1.00, 2.00] | | |
| jump_total_mm | 18.95 [15.48, 26.50] | 16.23 [7.99, 18.72] | | |

Accepted by the gate: 23 of 25 scenes. Orbit closes (GT first-last gap < 0.15 of orbit diameter): 0 scenes.

Paired change (refined - exported) of the per-scene median error, rigid: rigid_t_med_change -5.61 [-8.44, -4.81]; rigid_t_med_frac_scenes_improved 0.92; rigid_r_med_change -1.60 [-2.15, -1.07]; rigid_r_med_frac_scenes_improved 0.92

## Oracle decomposition of the exported error (replay of the simulator noise; component alone, rigid-aligned)

* comp_rotonly_t_med: 5.51 [4.46, 6.04]
* comp_rotonly_r_med: 1.78 [1.26, 2.49]
* comp_smoothonly_t_med: 2.62 [2.42, 5.19]
* comp_smoothonly_r_med: 0.99 [0.61, 1.26]
* comp_jumponly_t_med: 2.49 [0.67, 3.26]
* comp_jumponly_r_med: 0.51 [0.32, 0.73]
* true_jumps: 2.00 [1.00, 2.00]
* true_jump_total_mm: 13.84 [7.99, 17.24]
* jumpdet_precision: 0.58 [0.25, 1.00]
* jumpdet_recall: 1.00 [0.88, 1.00]
* recon_err_mm: 0.00 [0.00, 0.00]
* jump detection pooled (step-outlier rule vs recorded jumps): {'tp': 33, 'fp': 26, 'fn': 11}

## Volume arms (per-item strict APE %, raw volume)

B = shipped (refinement on); noref = exported poses, refinement off (stored volseg run); GT = GT poses, refinement off (stored); cf_* = rerun of rung B with refinement OFF on counterfactual poses: exp (exported, determinism check), gtrot / gttrans (hybrids, see variant_poses), nojump (rotation + smooth drift only), jumponly, rotonly (rotation drift only), smoothonly (smooth translation drift only).

| arm | items | median item APE | median scan-total APE | vs noref (paired) | vs B (paired) | median seconds/scene |
|---|---|---|---|---|---|---|
| B | 79 | 15.0 [11.0, 23.3] | 10.0 [5.0, 19.9] | -4.7 [-12.3, 1.3] | n/a | 86 |
| noref | 79 | 19.7 [13.9, 28.9] | 13.4 [6.8, 17.5] | n/a | 4.7 [-1.3, 12.3] | 10 |
| GT | 79 | 11.0 [8.8, 16.5] | 10.2 [6.7, 14.7] | -8.8 [-17.0, -2.4] | -4.1 [-11.5, 1.3] | 14 |
| cf_exp | 79 | 19.7 [13.9, 28.9] | 13.4 [6.8, 17.5] | 0.0 [0.0, 0.0] | 4.7 [-1.3, 12.3] | 17 |
| cf_gtrot | 79 | 38.3 [24.1, 61.3] | 17.9 [12.4, 32.8] | 18.6 [1.3, 40.5] | 23.3 [6.1, 46.6] | 18 |
| cf_gttrans | 79 | 21.3 [15.2, 31.4] | 14.7 [7.3, 25.7] | 1.6 [-7.7, 10.4] | 6.3 [-2.4, 16.0] | 15 |
| cf_nojump | 79 | 17.7 [13.4, 23.4] | 14.8 [9.6, 16.7] | -2.0 [-9.0, 2.1] | 2.7 [-3.6, 6.7] | 17 |
| cf_jumponly | 79 | 10.7 [8.9, 15.8] | 11.5 [6.2, 16.1] | -9.0 [-16.7, -2.9] | -4.3 [-11.0, 0.5] | 8 |
| cf_rotonly | 79 | 18.7 [9.9, 25.0] | 14.4 [7.6, 23.0] | -1.0 [-11.1, 5.7] | 3.7 [-3.7, 8.3] | 14 |
| cf_smoothonly | 79 | 18.9 [12.7, 24.9] | 10.2 [6.1, 22.7] | -0.8 [-9.9, 5.8] | 3.9 [-5.0, 10.9] | 17 |

## Spearman rank correlation of pose error with volume APE (scene-clustered bootstrap CI)

### noref run vs exported-pose error

| feature | item level (rho [CI], n items/scenes) | scene median item APE (rho [CI], n scenes) | scan-total APE (rho [CI]) |
|---|---|---|---|
| rigid_t_med | 0.29 [-0.03, 0.53] (n=79/25) | 0.33 [-0.09, 0.65] (n=25) | 0.20 [-0.21, 0.56] |
| rigid_r_med | 0.40 [0.12, 0.63] (n=79/25) | 0.43 [0.05, 0.74] (n=25) | 0.25 [-0.21, 0.62] |
| rigid_t_p90 | 0.31 [-0.02, 0.57] (n=79/25) | 0.39 [-0.06, 0.71] (n=25) | 0.30 [-0.09, 0.60] |
| rigid_t_max | 0.31 [-0.00, 0.55] (n=79/25) | 0.38 [-0.04, 0.67] (n=25) | 0.25 [-0.16, 0.60] |
| rigid_end_err_mm | 0.16 [-0.15, 0.45] (n=79/25) | 0.25 [-0.17, 0.60] (n=25) | 0.23 [-0.19, 0.61] |
| rigid_slope_mm_per_frame | 0.06 [-0.31, 0.41] (n=79/25) | 0.13 [-0.32, 0.54] (n=25) | 0.10 [-0.36, 0.53] |
| rigid_loop_gap_mm | 0.18 [-0.12, 0.45] (n=79/25) | 0.23 [-0.18, 0.56] (n=25) | 0.24 [-0.15, 0.59] |
| rotonly_r_med | 0.36 [0.04, 0.61] (n=79/25) | 0.40 [0.01, 0.70] (n=25) | 0.19 [-0.26, 0.57] |
| rotonly_t_med | 0.27 [-0.02, 0.51] (n=79/25) | 0.32 [-0.08, 0.63] (n=25) | 0.20 [-0.21, 0.55] |
| raw_t_med | 0.31 [-0.01, 0.58] (n=79/25) | 0.26 [-0.15, 0.61] (n=25) | 0.22 [-0.20, 0.59] |
| raw_r_med | 0.34 [0.00, 0.60] (n=79/25) | 0.29 [-0.13, 0.65] (n=25) | 0.15 [-0.30, 0.58] |
| n_jumps | 0.02 [-0.28, 0.30] (n=79/25) | 0.13 [-0.24, 0.45] (n=25) | -0.04 [-0.41, 0.34] |
| jump_total_mm | 0.22 [-0.10, 0.50] (n=79/25) | 0.30 [-0.09, 0.62] (n=25) | 0.04 [-0.36, 0.45] |
| jump_max_mm | 0.32 [0.03, 0.56] (n=79/25) | 0.37 [-0.01, 0.64] (n=25) | 0.12 [-0.28, 0.46] |
| step_resid_med_mm | 0.30 [-0.05, 0.59] (n=79/25) | 0.31 [-0.11, 0.66] (n=25) | 0.12 [-0.33, 0.51] |
| comp_rotonly_t_med | 0.28 [-0.06, 0.56] (n=79/25) | 0.37 [0.00, 0.66] (n=25) | 0.25 [-0.14, 0.58] |
| comp_smoothonly_t_med | 0.23 [-0.14, 0.55] (n=79/25) | 0.26 [-0.20, 0.64] (n=25) | 0.12 [-0.30, 0.52] |
| comp_jumponly_t_med | 0.40 [0.09, 0.60] (n=79/25) | 0.37 [-0.06, 0.69] (n=25) | 0.27 [-0.16, 0.60] |
| comp_rotonly_r_med | 0.39 [0.08, 0.63] (n=79/25) | 0.46 [0.09, 0.75] (n=25) | 0.25 [-0.18, 0.61] |
| true_jump_total_mm | 0.29 [0.00, 0.54] (n=79/25) | 0.33 [-0.06, 0.63] (n=25) | 0.15 [-0.29, 0.57] |

### B run (pipeline refinement) vs poses it used

| feature | item level (rho [CI], n items/scenes) | scene median item APE (rho [CI], n scenes) | scan-total APE (rho [CI]) |
|---|---|---|---|
| rigid_t_med | 0.21 [-0.18, 0.55] (n=79/25) | 0.24 [-0.25, 0.63] (n=25) | 0.31 [-0.11, 0.65] |
| rigid_r_med | 0.19 [-0.17, 0.52] (n=79/25) | 0.08 [-0.34, 0.46] (n=25) | 0.09 [-0.32, 0.48] |
| rigid_t_p90 | 0.17 [-0.21, 0.51] (n=79/25) | 0.14 [-0.34, 0.55] (n=25) | 0.19 [-0.24, 0.58] |
| rigid_t_max | 0.21 [-0.17, 0.55] (n=79/25) | 0.25 [-0.20, 0.63] (n=25) | 0.27 [-0.15, 0.63] |
| rigid_end_err_mm | 0.22 [-0.18, 0.57] (n=79/25) | 0.21 [-0.26, 0.62] (n=25) | 0.37 [-0.02, 0.68] |
| rigid_slope_mm_per_frame | 0.01 [-0.36, 0.35] (n=79/25) | 0.10 [-0.31, 0.50] (n=25) | 0.04 [-0.40, 0.49] |
| rigid_loop_gap_mm | 0.22 [-0.19, 0.57] (n=79/25) | 0.27 [-0.24, 0.67] (n=25) | 0.38 [-0.09, 0.74] |
| rotonly_r_med | 0.29 [-0.04, 0.57] (n=79/25) | 0.27 [-0.13, 0.60] (n=25) | 0.31 [-0.06, 0.61] |
| rotonly_t_med | 0.15 [-0.25, 0.50] (n=79/25) | 0.14 [-0.36, 0.56] (n=25) | 0.27 [-0.16, 0.63] |
| raw_t_med | 0.15 [-0.18, 0.47] (n=79/25) | 0.10 [-0.33, 0.48] (n=25) | 0.18 [-0.25, 0.55] |
| raw_r_med | 0.12 [-0.25, 0.46] (n=79/25) | 0.02 [-0.40, 0.42] (n=25) | 0.13 [-0.30, 0.53] |
| n_jumps | 0.33 [0.09, 0.51] (n=79/25) | 0.39 [0.01, 0.69] (n=25) | 0.31 [-0.10, 0.67] |
| jump_total_mm | 0.36 [0.04, 0.62] (n=79/25) | 0.43 [0.01, 0.74] (n=25) | 0.43 [-0.00, 0.77] |
| jump_max_mm | 0.22 [-0.15, 0.53] (n=79/25) | 0.20 [-0.25, 0.58] (n=25) | 0.25 [-0.19, 0.63] |
| step_resid_med_mm | 0.20 [-0.19, 0.53] (n=79/25) | 0.18 [-0.30, 0.59] (n=25) | 0.28 [-0.15, 0.64] |
| comp_rotonly_t_med | 0.21 [-0.15, 0.52] (n=79/25) | 0.17 [-0.24, 0.53] (n=25) | 0.30 [-0.11, 0.63] |
| comp_smoothonly_t_med | -0.01 [-0.35, 0.32] (n=79/25) | 0.13 [-0.29, 0.48] (n=25) | 0.13 [-0.31, 0.52] |
| comp_jumponly_t_med | 0.15 [-0.20, 0.43] (n=79/25) | 0.14 [-0.28, 0.52] (n=25) | -0.02 [-0.46, 0.41] |
| comp_rotonly_r_med | 0.33 [-0.01, 0.60] (n=79/25) | 0.33 [-0.10, 0.65] (n=25) | 0.46 [0.08, 0.75] |
| true_jump_total_mm | 0.16 [-0.17, 0.42] (n=79/25) | 0.14 [-0.27, 0.50] (n=25) | -0.09 [-0.48, 0.31] |

Per-scene change by refinement vs change in scene median item APE (B - noref): d_trans_vs_d_scene_median_ape 0.25 [-0.17, 0.58] (n=25); d_rot_vs_d_scene_median_ape 0.21 [-0.21, 0.56] (n=25)

