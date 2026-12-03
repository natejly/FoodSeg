# corrfit, recipe pooled

rows {'train': 863, 'val': 383, 'test': 339}, scenes {'train': 298, 'val': 127, 'test': 125}, categories {'train': 21, 'val': 6, 'test': 9}

### Grouped CV by category on TRAIN (out-of-fold)

Percent; estimate [95 % scene-clustered bootstrap CI]; d = paired delta vs none (negative = better for APE).

| model | N items / names / scans / scenes | item_mape | item_medape | name_mape | scan_mape | item_signed_mean | scan_signed_mean |
|---|---|---|---|---|---|---|---|
| none | 863 / 748 / 298 / 298 | 20.7 [19.1, 22.3] | 15.1 [13.7, 16.3] | 20.0 [18.5, 21.7] | 17.3 [15.7, 19.0] | 15.3 [13.2, 17.4] | 13.7 [11.7, 15.6] |
| bias_global | 863 / 748 / 298 / 298 | 16.6 [15.3, 17.8] ; d -4.12 [-4.97, -3.22] | 12.0 [11.1, 13.2] | 16.1 [14.9, 17.3] ; d -4.00 [-4.82, -3.17] | 12.0 [10.7, 13.2] ; d -5.37 [-6.38, -4.30] | 3.3 [1.4, 5.3] | 1.8 [-0.1, 3.5] |
| bias_kind | 863 / 748 / 298 / 298 | 15.5 [14.3, 16.8] ; d -5.13 [-6.02, -4.21] | 11.5 [10.2, 12.8] | 15.0 [13.8, 16.2] ; d -5.04 [-5.89, -4.15] | 11.2 [10.0, 12.5] ; d -6.10 [-7.09, -5.00] | 4.3 [2.5, 6.2] | 2.5 [0.6, 4.2] |
| bias_dish | 863 / 748 / 298 / 298 | 16.4 [15.2, 17.7] ; d -4.25 [-5.21, -3.24] | 12.4 [11.2, 13.6] | 16.0 [14.8, 17.2] ; d -4.08 [-4.98, -3.15] | 12.0 [10.7, 13.3] ; d -5.35 [-6.47, -4.22] | 1.9 [0.1, 3.9] | 0.7 [-1.1, 2.5] |
| two_param | 863 / 748 / 298 / 298 | 16.9 [15.8, 18.1] ; d -3.73 [-4.72, -2.71] | 13.1 [12.1, 14.2] | 16.4 [15.3, 17.6] ; d -3.62 [-4.61, -2.64] | 12.1 [10.9, 13.3] ; d -5.21 [-6.49, -3.89] | 2.5 [0.6, 4.3] | -0.9 [-2.8, 0.9] |
| small_ridge | 863 / 748 / 298 / 298 | 18.9 [17.6, 20.3] ; d -1.80 [-3.25, -0.41] | 13.7 [12.8, 14.8] | 18.5 [17.2, 20.1] ; d -1.55 [-2.90, -0.23] | 11.4 [9.8, 13.5] ; d -5.94 [-7.66, -3.86] | 5.8 [4.0, 7.8] | 3.5 [1.6, 6.0] |
| small_gbm | 863 / 748 / 298 / 298 | 17.0 [15.9, 18.1] ; d -3.68 [-4.60, -2.73] | 13.0 [11.6, 13.8] | 16.5 [15.4, 17.6] ; d -3.55 [-4.50, -2.58] | 10.0 [8.8, 11.2] ; d -7.31 [-8.46, -6.11] | 5.5 [3.9, 7.2] | 2.2 [0.6, 3.8] |
| frozen_recipe_refit | 863 / 748 / 298 / 298 | 17.5 [16.5, 18.4] ; d -3.20 [-4.49, -1.93] | 15.3 [14.4, 16.1] | 17.3 [16.4, 18.3] ; d -2.72 [-3.89, -1.55] | 10.9 [9.8, 12.0] ; d -6.47 [-8.01, -4.96] | 1.2 [-0.3, 2.7] | -1.0 [-2.6, 0.5] |

### VAL (selection set)

Percent; estimate [95 % scene-clustered bootstrap CI]; d = paired delta vs none (negative = better for APE).

| model | N items / names / scans / scenes | item_mape | item_medape | name_mape | scan_mape | item_signed_mean | scan_signed_mean |
|---|---|---|---|---|---|---|---|
| none | 383 / 333 / 127 / 127 | 14.8 [13.0, 16.7] | 11.3 [9.6, 12.8] | 14.4 [12.7, 16.1] | 12.5 [10.6, 14.4] | 9.9 [7.4, 12.3] | 8.4 [6.0, 10.9] |
| bias_global | 383 / 333 / 127 / 127 | 12.3 [11.0, 13.6] ; d -2.52 [-3.86, -1.21] | 9.9 [8.4, 11.1] | 12.3 [11.0, 13.5] ; d -2.11 [-3.41, -0.83] | 10.4 [9.0, 11.8] ; d -2.11 [-3.72, -0.55] | -1.1 [-3.3, 1.1] | -2.5 [-4.6, -0.2] |
| bias_kind | 383 / 333 / 127 / 127 | 11.4 [10.1, 12.7] ; d -3.45 [-4.42, -2.46] | 8.7 [7.3, 10.1] | 11.0 [9.8, 12.4] ; d -3.34 [-4.35, -2.35] | 9.7 [8.3, 11.1] ; d -2.80 [-4.04, -1.64] | 1.9 [-0.3, 4.1] | 0.9 [-1.2, 3.1] |
| bias_dish | 383 / 333 / 127 / 127 | 12.5 [11.2, 13.8] ; d -2.31 [-3.77, -0.85] | 10.3 [9.1, 11.8] | 12.6 [11.3, 13.8] ; d -1.83 [-3.27, -0.42] | 10.8 [9.4, 12.3] ; d -1.65 [-3.38, 0.05] | -2.4 [-4.6, -0.2] | -3.6 [-5.7, -1.3] |
| two_param | 383 / 333 / 127 / 127 | 13.2 [12.0, 14.4] ; d -1.65 [-3.03, -0.29] | 11.2 [9.7, 13.0] | 13.2 [12.0, 14.3] ; d -1.21 [-2.56, 0.12] | 11.2 [9.7, 12.6] ; d -1.32 [-3.12, 0.40] | -1.7 [-3.9, 0.5] | -3.8 [-6.1, -1.5] |
| small_ridge | 383 / 333 / 127 / 127 | 10.7 [9.8, 11.6] ; d -4.16 [-5.89, -2.39] | 8.8 [7.8, 10.0] | 10.6 [9.7, 11.5] ; d -3.79 [-5.54, -2.08] | 9.1 [8.0, 10.2] ; d -3.36 [-5.47, -1.29] | -3.6 [-5.4, -1.9] | -4.9 [-6.6, -3.2] |
| small_gbm | 383 / 333 / 127 / 127 | 9.7 [8.9, 10.4] ; d -5.18 [-6.95, -3.33] | 8.3 [7.5, 9.4] | 9.6 [8.7, 10.4] ; d -4.80 [-6.55, -2.98] | 7.5 [6.6, 8.4] ; d -4.94 [-7.10, -2.76] | -4.3 [-5.7, -2.9] | -4.9 [-6.2, -3.6] |
| frozen_recipe_refit | 383 / 333 / 127 / 127 | 11.0 [10.2, 11.8] ; d -3.88 [-5.93, -1.86] | 10.3 [9.3, 11.1] | 10.8 [9.9, 11.6] ; d -3.62 [-5.56, -1.68] | 8.5 [7.5, 9.5] ; d -4.01 [-6.42, -1.69] | -8.6 [-9.6, -7.6] | -8.1 [-9.2, -7.1] |
| frozen_old | 383 / 333 / 127 / 127 | 14.7 [13.6, 15.8] ; d -0.15 [-1.74, 1.42] | 12.5 [11.2, 13.8] | 15.1 [14.0, 16.1] ; d 0.71 [-0.91, 2.31] | 10.8 [9.4, 12.3] ; d -1.63 [-3.67, 0.40] | -0.8 [-2.6, 1.2] | -4.7 [-6.8, -2.4] |

Selection: **small_gbm**.  min item_mape on VAL; ties (within 0.5 pp) go to the simpler model; order ['none', 'bias_global', 'bias_kind', 'bias_dish', 'two_param', 'small_ridge', 'small_gbm', 'frozen_recipe_refit'].  Ranking: ['small_gbm', 'small_ridge', 'frozen_recipe_refit', 'bias_kind', 'bias_global', 'bias_dish', 'two_param', 'none']

### TEST (selected model + references only unless --test-all)

Percent; estimate [95 % scene-clustered bootstrap CI]; d = paired delta vs none (negative = better for APE).

| model | N items / names / scans / scenes | item_mape | item_medape | name_mape | scan_mape | item_signed_mean | scan_signed_mean |
|---|---|---|---|---|---|---|---|
| none | 339 / 289 / 125 / 125 | 24.7 [22.2, 27.3] | 20.7 [17.0, 24.5] | 23.5 [21.3, 25.8] | 19.9 [17.6, 22.4] | 21.5 [18.3, 24.6] | 17.4 [14.4, 20.3] |
| small_gbm | 339 / 289 / 125 / 125 | 17.2 [15.9, 18.6] ; d -7.48 [-9.75, -5.33] | 15.1 [13.3, 17.0] | 16.6 [15.5, 17.7] ; d -6.99 [-9.14, -4.92] | 8.9 [7.8, 10.1] ; d -11.06 [-13.45, -8.71] | 6.2 [4.1, 8.4] | 3.0 [1.2, 5.0] |
| frozen_old | 339 / 289 / 125 / 125 | 20.3 [18.0, 22.6] ; d -4.39 [-6.53, -2.25] | 16.4 [14.1, 18.9] | 18.9 [17.2, 20.7] ; d -4.61 [-6.60, -2.67] | 12.6 [10.8, 14.4] ; d -7.39 [-9.81, -5.09] | 9.2 [6.0, 12.4] | 1.8 [-1.0, 4.8] |

### 80 % intervals on VAL (conformal / CQR calibrated on grouped-CV out-of-fold residuals of TRAIN)

| model | method | n | coverage [CI] | mean width (log) | median hi/lo |
|---|---|---|---|---|---|
| none | conformal | 383 | 91.4 [88.1, 94.4] | 0.60 | 1.82 |
| none | quantile | 383 | 85.4 [80.6, 89.7] | 0.48 | 1.62 |
| none | cqr | 383 | 87.2 [82.9, 91.1] | 0.52 | 1.68 |
| bias_global | conformal | 383 | 90.6 [87.2, 93.7] | 0.51 | 1.67 |
| bias_global | quantile | 383 | 85.4 [80.6, 89.7] | 0.48 | 1.62 |
| bias_global | cqr | 383 | 87.2 [82.9, 91.1] | 0.52 | 1.68 |
| bias_kind | conformal | 383 | 90.9 [87.4, 94.1] | 0.48 | 1.61 |
| bias_kind | quantile | 383 | 87.7 [83.5, 91.7] | 0.43 | 1.53 |
| bias_kind | cqr | 383 | 91.6 [88.4, 94.6] | 0.48 | 1.62 |
| bias_dish | conformal | 383 | 89.0 [85.1, 92.5] | 0.51 | 1.66 |
| bias_dish | quantile | 383 | 84.9 [79.9, 89.2] | 0.48 | 1.61 |
| bias_dish | cqr | 383 | 88.3 [84.1, 91.8] | 0.52 | 1.68 |
| two_param | conformal | 383 | 89.6 [85.6, 93.1] | 0.52 | 1.69 |
| two_param | quantile | 383 | 86.7 [82.3, 90.9] | 0.50 | 1.69 |
| two_param | cqr | 383 | 89.3 [85.0, 93.2] | 0.55 | 1.77 |
| small_ridge | conformal | 383 | 92.4 [89.3, 95.3] | 0.51 | 1.67 |
| small_ridge | quantile | 383 | 67.1 [62.5, 71.8] | 0.34 | 1.36 |
| small_ridge | cqr | 383 | 99.7 [99.2, 100.0] | 0.75 | 2.04 |
| small_gbm | conformal | 383 | 95.6 [93.3, 97.5] | 0.51 | 1.67 |
| small_gbm | quantile | 383 | 74.2 [69.8, 78.6] | 0.29 | 1.32 |
| small_gbm | cqr | 383 | 95.6 [93.4, 97.6] | 0.47 | 1.59 |
| frozen_recipe_refit | conformal | 383 | 93.7 [91.1, 96.1] | 0.52 | 1.68 |
| frozen_recipe_refit | quantile | 383 | 70.8 [65.8, 75.6] | 0.24 | 1.28 |
| frozen_recipe_refit | cqr | 383 | 95.8 [93.7, 97.7] | 0.47 | 1.60 |
| frozen_old | quantile | 382 | 94.5 [92.1, 96.6] | 0.63 | 1.78 |
| frozen_old | cqr | 382 | 98.4 [97.1, 99.5] | 0.88 | 2.27 |

### 80 % intervals on TEST (cvcal = calibrated on TRAIN CV; valcal = calibrated on VAL)

| model | method | n | coverage [CI] | mean width (log) | median hi/lo |
|---|---|---|---|---|---|
| none | conformal_cvcal | 339 | 70.8 [64.5, 77.2] | 0.60 | 1.82 |
| none | quantile_cvcal | 339 | 78.2 [73.1, 83.2] | 0.48 | 1.62 |
| none | cqr_cvcal | 339 | 81.7 [76.5, 86.6] | 0.52 | 1.68 |
| none | conformal_valcal | 339 | 54.3 [48.1, 60.6] | 0.42 | 1.53 |
| none | cqr_valcal | 339 | 72.9 [67.5, 78.1] | 0.43 | 1.54 |
| small_gbm | conformal_cvcal | 339 | 78.5 [73.6, 83.0] | 0.51 | 1.67 |
| small_gbm | quantile_cvcal | 339 | 57.2 [52.2, 62.5] | 0.34 | 1.38 |
| small_gbm | cqr_cvcal | 339 | 76.4 [71.5, 81.2] | 0.53 | 1.66 |
| small_gbm | conformal_valcal | 339 | 52.2 [47.1, 57.4] | 0.33 | 1.39 |
| small_gbm | cqr_valcal | 339 | 60.5 [55.5, 65.5] | 0.38 | 1.43 |
| frozen_old | quantile_cvcal | 338 | 79.0 [74.6, 83.7] | 0.65 | 1.83 |
| frozen_old | cqr_cvcal | 338 | 94.7 [91.6, 97.5] | 0.89 | 2.34 |
| frozen_old | conformal_valcal | 339 | 65.2 [58.7, 71.7] | 0.45 | 1.57 |

### Learning curves (mean per-item APE % on VAL, mean over repeats)

| axis | model | frac | n units | rows | item_mape | sd |
|---|---|---|---|---|---|---|
| groups | bias_global | 0.10 | 2 | 106 | 13.6 | 1.4 |
| groups | bias_global | 0.20 | 4 | 167 | 12.5 | 0.1 |
| groups | bias_global | 0.40 | 8 | 314 | 12.6 | 0.2 |
| groups | bias_global | 0.70 | 15 | 649 | 12.6 | 0.5 |
| groups | bias_global | 1.00 | 21 | 863 | 12.3 | nan |
| groups | frozen_recipe_refit | 0.10 | 2 | 106 | 22.6 | 9.4 |
| groups | frozen_recipe_refit | 0.20 | 4 | 167 | 13.2 | 2.5 |
| groups | frozen_recipe_refit | 0.40 | 8 | 314 | 14.2 | 5.2 |
| groups | frozen_recipe_refit | 0.70 | 15 | 649 | 12.1 | 2.8 |
| groups | frozen_recipe_refit | 1.00 | 21 | 863 | 11.0 | nan |
| groups | small_gbm | 0.10 | 2 | 106 | 21.0 | 7.6 |
| groups | small_gbm | 0.20 | 4 | 167 | 13.7 | 1.6 |
| groups | small_gbm | 0.40 | 8 | 314 | 15.5 | 2.0 |
| groups | small_gbm | 0.70 | 15 | 649 | 11.3 | 1.0 |
| groups | small_gbm | 1.00 | 21 | 863 | 9.7 | nan |
| scenes | bias_global | 0.10 | 30 | 94 | 12.6 | 0.4 |
| scenes | bias_global | 0.20 | 60 | 171 | 12.7 | 0.2 |
| scenes | bias_global | 0.40 | 119 | 338 | 12.4 | 0.1 |
| scenes | bias_global | 0.70 | 209 | 602 | 12.3 | 0.0 |
| scenes | bias_global | 1.00 | 298 | 863 | 12.3 | nan |
| scenes | frozen_recipe_refit | 0.10 | 30 | 94 | 10.8 | 0.6 |
| scenes | frozen_recipe_refit | 0.20 | 60 | 171 | 10.7 | 1.2 |
| scenes | frozen_recipe_refit | 0.40 | 119 | 338 | 10.6 | 0.8 |
| scenes | frozen_recipe_refit | 0.70 | 209 | 602 | 10.9 | 0.6 |
| scenes | frozen_recipe_refit | 1.00 | 298 | 863 | 11.0 | nan |
| scenes | small_gbm | 0.10 | 30 | 94 | 10.6 | 0.7 |
| scenes | small_gbm | 0.20 | 60 | 171 | 10.2 | 1.1 |
| scenes | small_gbm | 0.40 | 119 | 338 | 9.7 | 0.4 |
| scenes | small_gbm | 0.70 | 209 | 602 | 9.7 | 0.6 |
| scenes | small_gbm | 1.00 | 298 | 863 | 9.7 | nan |

### Variance of y explained

| stage | OOF train r2_vs_none | OOF train r2_centered | VAL r2_vs_none | VAL r2_centered |
|---|---|---|---|---|
| bias_global | 0.209 | -0.054 | 0.195 | -0.024 |
| bias_kind | 0.285 | 0.048 | 0.336 | 0.155 |
| kind_logvol | -0.189 | -0.583 | 0.404 | 0.242 |
| two_param | 0.223 | -0.034 | 0.113 | -0.129 |
| full | 0.233 | -0.022 | 0.322 | 0.138 |

two_param coefficients (y = a + b log geom): {'a': 0.24374837126848192, 'b': -0.09258452141276709}

two_param minus full (item_mape, paired): {"val": {"stat": "item_mape", "delta": 2.227944318188406, "lo": 0.7568354133041779, "hi": 3.5984547944051006, "p_better": 0.001}, "test": {"stat": "item_mape", "delta": 8.780569177748035, "lo": 6.932594292218169, "hi": 10.679066349821596, "p_better": 0.0}}

### Permutation importance of the full model (MSE increase of y on VAL)

| feature | mse increase | sd |
|---|---|---|
| f_d_hidden_frac | 0.0035 | 0.0004 |
| f_carve_raw_ml | 0.0013 | 0.0002 |
| f_hf_G_ml | 0.0011 | 0.0002 |
| f_carve_model_ml | 0.0010 | 0.0001 |
| f_height_max_mm | 0.0010 | 0.0001 |
| f_footprint_cm2 | 0.0010 | 0.0001 |
| f_volume_envelope_ml | 0.0009 | 0.0002 |
| f_hf_contact_ratio | 0.0009 | 0.0004 |
| f_hf_fG | 0.0008 | 0.0001 |
| f_d_mean_h_mm | 0.0008 | 0.0001 |
| f_hf_footprint_cm2 | 0.0007 | 0.0001 |
| f_hidden_ml | 0.0007 | 0.0001 |
| f_x_scene_vol_ml | 0.0006 | 0.0001 |
| f_volume_solid_est_ml | 0.0006 | 0.0001 |
| f_x_ext_mm | 0.0006 | 0.0001 |
| f_hf_area_cm2 | 0.0005 | 0.0001 |
| f_hf_elev_hi | 0.0004 | 0.0002 |
| f_s_n_items | 0.0004 | 0.0001 |
| f_hf_elev_lo | 0.0004 | 0.0001 |
| f_hf_convexity | 0.0003 | 0.0001 |
| f_x_h_minus_nbr_mm | 0.0003 | 0.0001 |
| f_hf_aspect | 0.0002 | 0.0001 |
| f_n_points | 0.0002 | 0.0002 |
| f_hf_height_cm | 0.0002 | 0.0000 |
| f_d_carve_over_env | 0.0002 | 0.0001 |
