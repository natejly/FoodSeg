# corrfit, recipe v2

rows {'train': 326, 'val': 134, 'test': 116}, scenes {'train': 116, 'val': 44, 'test': 43}, categories {'train': 17, 'val': 5, 'test': 9}

### Grouped CV by category on TRAIN (out-of-fold)

Percent; estimate [95 % scene-clustered bootstrap CI]; d = paired delta vs none (negative = better for APE).

| model | N items / names / scans / scenes | item_mape | item_medape | name_mape | scan_mape | item_signed_mean | scan_signed_mean |
|---|---|---|---|---|---|---|---|
| none | 326 / 282 / 116 / 116 | 23.7 [21.3, 26.2] | 18.4 [15.4, 20.4] | 22.5 [20.2, 24.9] | 19.4 [16.9, 22.3] | 20.6 [17.6, 23.6] | 18.0 [15.2, 21.0] |
| bias_global | 326 / 282 / 116 / 116 | 17.9 [16.4, 19.5] ; d -5.81 [-7.55, -4.07] | 15.3 [13.4, 17.3] | 17.2 [15.9, 18.7] ; d -5.28 [-7.10, -3.46] | 11.8 [10.1, 13.7] ; d -7.68 [-9.88, -5.43] | 3.3 [0.4, 6.1] | 0.3 [-2.3, 3.1] |
| bias_kind | 326 / 282 / 116 / 116 | 14.8 [13.6, 16.1] ; d -8.93 [-10.79, -7.11] | 11.7 [10.2, 13.4] | 14.2 [13.0, 15.5] ; d -8.33 [-10.15, -6.54] | 9.7 [8.3, 11.4] ; d -9.73 [-11.88, -7.62] | 3.3 [0.9, 5.7] | 0.6 [-1.6, 2.9] |
| bias_dish | 326 / 282 / 116 / 116 | 17.3 [15.9, 18.8] ; d -6.43 [-8.33, -4.54] | 14.9 [13.5, 16.4] | 16.8 [15.5, 18.2] ; d -5.70 [-7.62, -3.87] | 11.6 [9.9, 13.6] ; d -7.84 [-10.03, -5.58] | 2.0 [-0.7, 4.8] | -0.1 [-2.7, 2.7] |
| two_param | 326 / 282 / 116 / 116 | 17.2 [15.7, 18.8] ; d -6.49 [-8.36, -4.57] | 14.7 [12.7, 16.1] | 16.6 [15.3, 18.0] ; d -5.92 [-7.88, -3.97] | 11.1 [9.6, 12.9] ; d -8.30 [-10.65, -5.89] | 1.9 [-0.9, 4.6] | -1.4 [-3.9, 1.3] |
| small_ridge | 326 / 282 / 116 / 116 | 16.0 [14.6, 17.7] ; d -7.69 [-9.91, -5.55] | 12.2 [10.5, 13.7] | 15.7 [14.2, 17.3] ; d -6.79 [-8.73, -4.84] | 10.0 [8.3, 11.8] ; d -9.44 [-11.61, -7.24] | 2.9 [0.3, 5.4] | 1.2 [-1.1, 3.7] |
| small_gbm | 326 / 282 / 116 / 116 | 16.6 [14.8, 18.3] ; d -7.16 [-8.72, -5.63] | 11.7 [9.6, 13.9] | 15.6 [14.0, 17.2] ; d -6.92 [-8.57, -5.35] | 11.0 [9.1, 13.1] ; d -8.42 [-10.12, -6.64] | 7.1 [4.6, 9.9] | 4.2 [1.6, 7.0] |
| frozen_recipe_refit | 326 / 282 / 116 / 116 | 19.8 [18.3, 21.5] ; d -3.87 [-6.21, -1.54] | 18.8 [17.2, 20.6] | 19.5 [18.0, 21.0] ; d -3.06 [-5.27, -0.83] | 13.9 [11.9, 16.2] ; d -5.57 [-8.29, -2.82] | -2.1 [-5.2, 1.0] | -3.4 [-6.4, 0.0] |

### VAL (selection set)

Percent; estimate [95 % scene-clustered bootstrap CI]; d = paired delta vs none (negative = better for APE).

| model | N items / names / scans / scenes | item_mape | item_medape | name_mape | scan_mape | item_signed_mean | scan_signed_mean |
|---|---|---|---|---|---|---|---|
| none | 134 / 118 / 44 / 44 | 14.8 [11.9, 18.1] | 10.2 [6.7, 14.2] | 14.6 [11.9, 17.5] | 12.9 [10.0, 16.2] | 13.6 [10.5, 17.1] | 12.4 [9.3, 15.7] |
| bias_global | 134 / 118 / 44 / 44 | 11.3 [10.3, 12.3] ; d -3.49 [-6.60, -0.52] | 10.8 [9.1, 11.7] | 11.1 [10.1, 12.2] ; d -3.46 [-6.45, -0.55] | 9.1 [7.7, 10.6] ; d -3.76 [-7.36, -0.37] | -3.3 [-5.9, -0.3] | -4.3 [-6.9, -1.5] |
| bias_kind | 134 / 118 / 44 / 44 | 10.1 [8.8, 11.3] ; d -4.75 [-7.04, -2.57] | 8.5 [7.4, 9.4] | 9.9 [8.8, 11.1] ; d -4.68 [-6.85, -2.43] | 7.8 [6.2, 9.5] ; d -5.03 [-7.65, -2.41] | 1.1 [-1.6, 4.2] | 0.2 [-2.4, 3.2] |
| bias_dish | 134 / 118 / 44 / 44 | 11.6 [10.4, 12.6] ; d -3.26 [-6.58, -0.18] | 11.2 [9.4, 12.5] | 11.5 [10.2, 12.7] ; d -3.11 [-6.16, -0.20] | 9.3 [7.6, 11.0] ; d -3.57 [-7.22, -0.14] | -3.7 [-6.4, -0.6] | -4.3 [-7.0, -1.1] |
| two_param | 134 / 118 / 44 / 44 | 11.9 [10.9, 12.9] ; d -2.89 [-6.02, -0.03] | 10.7 [9.5, 11.6] | 11.8 [10.8, 12.8] ; d -2.80 [-5.80, -0.01] | 9.6 [8.0, 11.2] ; d -3.29 [-7.02, 0.20] | -3.2 [-5.8, -0.3] | -4.9 [-7.6, -1.8] |
| small_ridge | 134 / 118 / 44 / 44 | 10.0 [8.8, 11.4] ; d -4.76 [-8.10, -1.77] | 8.3 [6.6, 9.9] | 10.0 [8.8, 11.2] ; d -4.61 [-7.85, -1.75] | 7.8 [6.3, 9.3] ; d -5.12 [-8.84, -1.69] | -2.8 [-5.1, -0.5] | -3.7 [-6.2, -1.2] |
| small_gbm | 134 / 118 / 44 / 44 | 10.2 [9.0, 11.3] ; d -4.66 [-7.87, -1.78] | 9.0 [8.2, 10.1] | 10.1 [8.8, 11.4] ; d -4.54 [-7.59, -1.65] | 7.0 [5.5, 8.6] ; d -5.86 [-9.54, -2.45] | -2.2 [-4.8, 0.4] | -2.6 [-5.0, -0.1] |
| frozen_recipe_refit | 134 / 118 / 44 / 44 | 11.0 [9.5, 12.4] ; d -3.84 [-7.62, -0.26] | 10.1 [9.3, 11.8] | 10.6 [9.2, 12.1] ; d -3.96 [-7.42, -0.46] | 8.4 [6.7, 10.1] ; d -4.52 [-8.84, -0.42] | -7.9 [-10.0, -5.9] | -7.5 [-9.5, -5.5] |
| frozen_old | 134 / 118 / 44 / 44 | 14.3 [12.6, 16.0] ; d -0.48 [-3.38, 2.18] | 12.2 [10.0, 14.6] | 14.7 [13.0, 16.3] ; d 0.11 [-2.89, 2.97] | 8.9 [7.0, 11.0] ; d -3.92 [-7.50, -0.25] | 0.4 [-2.6, 3.5] | -4.0 [-7.1, -0.7] |

Selection: **bias_kind**.  min item_mape on VAL; ties (within 0.5 pp) go to the simpler model; order ['none', 'bias_global', 'bias_kind', 'bias_dish', 'two_param', 'small_ridge', 'small_gbm', 'frozen_recipe_refit'].  Ranking: ['small_ridge', 'bias_kind', 'small_gbm', 'frozen_recipe_refit', 'bias_global', 'bias_dish', 'two_param', 'none']

### TEST (selected model + references only unless --test-all)

Percent; estimate [95 % scene-clustered bootstrap CI]; d = paired delta vs none (negative = better for APE).

| model | N items / names / scans / scenes | item_mape | item_medape | name_mape | scan_mape | item_signed_mean | scan_signed_mean |
|---|---|---|---|---|---|---|---|
| none | 116 / 101 / 43 / 43 | 26.3 [21.8, 31.0] | 22.2 [15.1, 29.3] | 24.0 [20.4, 27.7] | 19.5 [15.8, 23.5] | 24.2 [19.1, 29.5] | 18.5 [14.1, 23.0] |
| bias_kind | 116 / 101 / 43 / 43 | 18.1 [14.9, 21.4] ; d -8.17 [-10.43, -5.86] | 14.7 [11.8, 19.2] | 16.5 [14.1, 18.8] ; d -7.54 [-9.94, -5.12] | 10.9 [8.8, 13.2] ; d -8.59 [-11.38, -5.52] | 9.8 [5.2, 14.7] | 4.7 [0.8, 8.7] |
| frozen_old | 116 / 101 / 43 / 43 | 20.3 [16.4, 24.6] ; d -5.99 [-9.32, -2.69] | 15.0 [13.1, 19.1] | 18.5 [15.6, 21.5] ; d -5.46 [-8.68, -2.10] | 9.8 [7.4, 12.4] ; d -9.71 [-14.00, -5.07] | 8.7 [3.4, 13.9] | -0.2 [-4.3, 3.9] |

### 80 % intervals on VAL (conformal / CQR calibrated on grouped-CV out-of-fold residuals of TRAIN)

| model | method | n | coverage [CI] | mean width (log) | median hi/lo |
|---|---|---|---|---|---|
| none | conformal | 134 | 93.3 [89.3, 97.0] | 0.69 | 1.99 |
| none | quantile | 134 | 91.0 [86.0, 95.7] | 0.46 | 1.59 |
| none | cqr | 134 | 97.0 [94.1, 99.3] | 0.56 | 1.76 |
| bias_global | conformal | 134 | 97.0 [93.9, 99.3] | 0.54 | 1.72 |
| bias_global | quantile | 134 | 91.0 [86.0, 95.7] | 0.46 | 1.59 |
| bias_global | cqr | 134 | 97.0 [94.1, 99.3] | 0.56 | 1.76 |
| bias_kind | conformal | 134 | 92.5 [88.1, 96.4] | 0.46 | 1.58 |
| bias_kind | quantile | 134 | 88.8 [83.6, 93.6] | 0.36 | 1.43 |
| bias_kind | cqr | 134 | 92.5 [88.1, 96.4] | 0.44 | 1.55 |
| bias_dish | conformal | 134 | 96.3 [92.7, 99.2] | 0.50 | 1.65 |
| bias_dish | quantile | 134 | 89.6 [84.0, 94.7] | 0.45 | 1.57 |
| bias_dish | cqr | 134 | 94.8 [90.9, 98.4] | 0.52 | 1.69 |
| two_param | conformal | 134 | 96.3 [93.1, 99.2] | 0.52 | 1.68 |
| two_param | quantile | 134 | 89.6 [84.2, 94.1] | 0.49 | 1.70 |
| two_param | cqr | 134 | 94.8 [91.0, 97.9] | 0.54 | 1.78 |
| small_ridge | conformal | 134 | 91.8 [86.7, 96.4] | 0.46 | 1.59 |
| small_ridge | quantile | 134 | 69.4 [60.3, 78.1] | 0.31 | 1.27 |
| small_ridge | cqr | 134 | 99.3 [97.6, 100.0] | 0.56 | 1.63 |
| small_gbm | conformal | 134 | 96.3 [92.6, 99.2] | 0.52 | 1.69 |
| small_gbm | quantile | 134 | 77.6 [70.2, 84.1] | 0.29 | 1.31 |
| small_gbm | cqr | 134 | 98.5 [96.1, 100.0] | 0.52 | 1.65 |
| frozen_recipe_refit | conformal | 134 | 100.0 [100.0, 100.0] | 0.58 | 1.79 |
| frozen_recipe_refit | quantile | 134 | 58.2 [49.2, 67.7] | 0.23 | 1.25 |
| frozen_recipe_refit | cqr | 134 | 100.0 [100.0, 100.0] | 0.57 | 1.74 |
| frozen_old | quantile | 134 | 94.8 [90.3, 98.4] | 0.59 | 1.77 |
| frozen_old | cqr | 134 | 99.3 [97.6, 100.0] | 0.83 | 2.26 |

### 80 % intervals on TEST (cvcal = calibrated on TRAIN CV; valcal = calibrated on VAL)

| model | method | n | coverage [CI] | mean width (log) | median hi/lo |
|---|---|---|---|---|---|
| none | conformal_cvcal | 116 | 75.0 [65.0, 84.8] | 0.69 | 1.99 |
| none | quantile_cvcal | 116 | 75.9 [66.4, 85.2] | 0.46 | 1.59 |
| none | cqr_cvcal | 116 | 88.8 [81.4, 95.4] | 0.56 | 1.76 |
| none | conformal_valcal | 116 | 56.9 [46.3, 67.3] | 0.47 | 1.60 |
| none | cqr_valcal | 116 | 65.5 [55.1, 75.9] | 0.38 | 1.46 |
| bias_kind | conformal_cvcal | 116 | 70.7 [61.3, 80.0] | 0.46 | 1.58 |
| bias_kind | quantile_cvcal | 116 | 58.6 [49.2, 69.1] | 0.36 | 1.43 |
| bias_kind | cqr_cvcal | 116 | 69.8 [59.8, 79.4] | 0.44 | 1.55 |
| bias_kind | conformal_valcal | 116 | 51.7 [41.0, 62.2] | 0.31 | 1.37 |
| bias_kind | cqr_valcal | 116 | 51.7 [41.0, 62.2] | 0.31 | 1.36 |
| frozen_old | quantile_cvcal | 115 | 80.9 [72.1, 89.0] | 0.63 | 1.90 |
| frozen_old | cqr_cvcal | 115 | 95.7 [90.0, 100.0] | 0.88 | 2.44 |
| frozen_old | conformal_valcal | 116 | 69.0 [58.5, 78.9] | 0.44 | 1.56 |

### Learning curves (mean per-item APE % on VAL, mean over repeats)

| axis | model | frac | n units | rows | item_mape | sd |
|---|---|---|---|---|---|---|
| groups | bias_global | 0.10 | 2 | 38 | 13.5 | 2.8 |
| groups | bias_global | 0.20 | 3 | 46 | 12.5 | 2.2 |
| groups | bias_global | 0.40 | 7 | 129 | 11.7 | 1.9 |
| groups | bias_global | 0.70 | 12 | 245 | 11.4 | 0.6 |
| groups | bias_global | 1.00 | 17 | 326 | 11.3 | nan |
| groups | frozen_recipe_refit | 0.10 | 2 | 38 | 16.0 | 4.2 |
| groups | frozen_recipe_refit | 0.20 | 3 | 46 | 13.0 | 2.6 |
| groups | frozen_recipe_refit | 0.40 | 7 | 129 | 13.5 | 2.9 |
| groups | frozen_recipe_refit | 0.70 | 12 | 245 | 11.6 | 2.0 |
| groups | frozen_recipe_refit | 1.00 | 17 | 326 | 11.0 | nan |
| groups | small_gbm | 0.10 | 2 | 38 | 14.8 | 3.5 |
| groups | small_gbm | 0.20 | 3 | 46 | 13.3 | 2.4 |
| groups | small_gbm | 0.40 | 7 | 129 | 13.3 | 2.8 |
| groups | small_gbm | 0.70 | 12 | 245 | 11.1 | 0.7 |
| groups | small_gbm | 1.00 | 17 | 326 | 10.2 | nan |
| scenes | bias_global | 0.10 | 12 | 35 | 11.9 | 1.3 |
| scenes | bias_global | 0.20 | 23 | 64 | 11.7 | 0.9 |
| scenes | bias_global | 0.40 | 46 | 129 | 11.6 | 0.8 |
| scenes | bias_global | 0.70 | 81 | 227 | 11.2 | 0.1 |
| scenes | bias_global | 1.00 | 116 | 326 | 11.3 | nan |
| scenes | frozen_recipe_refit | 0.10 | 12 | 35 | 13.3 | 2.2 |
| scenes | frozen_recipe_refit | 0.20 | 23 | 64 | 9.7 | 0.9 |
| scenes | frozen_recipe_refit | 0.40 | 46 | 129 | 10.0 | 0.6 |
| scenes | frozen_recipe_refit | 0.70 | 81 | 227 | 10.6 | 1.2 |
| scenes | frozen_recipe_refit | 1.00 | 116 | 326 | 11.0 | nan |
| scenes | small_gbm | 0.10 | 12 | 35 | 12.6 | 1.1 |
| scenes | small_gbm | 0.20 | 23 | 64 | 11.3 | 0.9 |
| scenes | small_gbm | 0.40 | 46 | 129 | 10.6 | 0.5 |
| scenes | small_gbm | 0.70 | 81 | 227 | 9.9 | 0.3 |
| scenes | small_gbm | 1.00 | 116 | 326 | 10.2 | nan |

### Variance of y explained

| stage | OOF train r2_vs_none | OOF train r2_centered | VAL r2_vs_none | VAL r2_centered |
|---|---|---|---|---|
| bias_global | 0.279 | -0.270 | 0.408 | -0.106 |
| bias_kind | 0.453 | 0.038 | 0.518 | 0.099 |
| kind_logvol | 0.439 | 0.013 | 0.517 | 0.097 |
| two_param | 0.310 | -0.214 | 0.353 | -0.208 |
| full | 0.139 | -0.515 | 0.385 | -0.148 |

two_param coefficients (y = a + b log geom): {'a': 0.12308627713000184, 'b': -0.07327367324071625}

two_param minus full (item_mape, paired): {"val": {"stat": "item_mape", "delta": 0.942879340027039, "lo": -0.8649020862069393, "hi": 2.8288156623835183, "p_better": 0.173}, "test": {"stat": "item_mape", "delta": 6.221924926190841, "lo": 2.903981764342036, "hi": 10.174025209861071, "p_better": 0.0}}

### Permutation importance of the full model (MSE increase of y on VAL)

| feature | mse increase | sd |
|---|---|---|
| f_hf_convexity | 0.0015 | 0.0003 |
| f_hf_contact_ratio | 0.0012 | 0.0002 |
| f_hidden_ml | 0.0011 | 0.0001 |
| f_hf_fG | 0.0009 | 0.0002 |
| f_height_max_mm | 0.0008 | 0.0002 |
| f_carve_model_ml | 0.0008 | 0.0004 |
| f_height_mm | 0.0006 | 0.0003 |
| f_footprint_cm2 | 0.0004 | 0.0001 |
| f_hf_G_ml | 0.0004 | 0.0002 |
| f_s_ds_food_edge_r_mm | 0.0003 | 0.0002 |
| f_n_points | 0.0003 | 0.0001 |
| f_d_carve_over_env | 0.0002 | 0.0001 |
| f_hf_footprint_cm2 | 0.0002 | 0.0000 |
| f_hf_au_side_cm2 | 0.0002 | 0.0001 |
| f_kind_pieces | 0.0001 | 0.0002 |
| f_x_vol_rank | 0.0001 | 0.0001 |
| f_x_lift_pts | 0.0001 | 0.0000 |
| f_hf_area_cm2 | 0.0001 | 0.0000 |
| f_s_rf_rot_rel_deg_max | 0.0001 | 0.0000 |
| f_s_ds_q | 0.0001 | 0.0002 |
| f_x_contact_frac | 0.0001 | 0.0000 |
| f_hf_height_cm | 0.0001 | 0.0000 |
| f_x_vol_share | 0.0001 | 0.0001 |
| f_s_ds_h_med_mm | 0.0001 | 0.0001 |
| f_s_ds_scale_mm | 0.0001 | 0.0001 |
