# corrfit, recipe v1

rows {'train': 537, 'val': 249, 'test': 223}, scenes {'train': 182, 'val': 83, 'test': 82}, categories {'train': 21, 'val': 6, 'test': 8}

### Grouped CV by category on TRAIN (out-of-fold)

Percent; estimate [95 % scene-clustered bootstrap CI]; d = paired delta vs none (negative = better for APE).

| model | N items / names / scans / scenes | item_mape | item_medape | name_mape | scan_mape | item_signed_mean | scan_signed_mean |
|---|---|---|---|---|---|---|---|
| none | 537 / 466 / 182 / 182 | 18.8 [16.8, 21.0] | 13.4 [11.8, 14.9] | 18.6 [16.5, 20.7] | 16.0 [14.0, 18.1] | 12.0 [9.2, 14.8] | 10.9 [8.1, 13.7] |
| bias_global | 537 / 466 / 182 / 182 | 16.4 [14.8, 18.2] ; d -2.41 [-3.29, -1.55] | 11.8 [10.5, 12.9] | 16.0 [14.3, 17.9] ; d -2.55 [-3.37, -1.70] | 12.5 [10.8, 14.3] ; d -3.52 [-4.60, -2.39] | 3.1 [0.5, 5.8] | 2.1 [-0.6, 4.7] |
| bias_kind | 537 / 466 / 182 / 182 | 16.0 [14.3, 17.8] ; d -2.83 [-3.56, -2.06] | 11.9 [10.4, 12.9] | 15.7 [14.0, 17.5] ; d -2.87 [-3.61, -2.10] | 12.1 [10.5, 13.9] ; d -3.91 [-4.88, -2.92] | 5.0 [2.5, 7.5] | 3.7 [1.3, 6.1] |
| bias_dish | 537 / 466 / 182 / 182 | 16.3 [14.7, 18.1] ; d -2.52 [-3.50, -1.53] | 11.8 [10.9, 13.0] | 15.9 [14.3, 17.8] ; d -2.63 [-3.57, -1.66] | 12.4 [10.8, 14.2] ; d -3.55 [-4.82, -2.25] | 1.8 [-0.8, 4.5] | 0.8 [-1.9, 3.3] |
| two_param | 537 / 466 / 182 / 182 | 16.9 [15.3, 18.6] ; d -1.92 [-2.95, -0.85] | 12.4 [11.0, 13.7] | 16.4 [14.8, 18.1] ; d -2.19 [-3.21, -1.11] | 12.2 [10.7, 13.9] ; d -3.74 [-5.17, -2.19] | 2.3 [-0.2, 4.9] | -0.8 [-3.3, 1.6] |
| small_ridge | 537 / 466 / 182 / 182 | 19.6 [18.0, 21.3] ; d 0.78 [-0.69, 2.30] | 14.6 [13.6, 15.9] | 19.1 [17.5, 20.9] ; d 0.57 [-0.93, 2.08] | 11.3 [9.5, 13.4] ; d -4.65 [-6.68, -2.45] | 5.2 [2.7, 7.6] | 2.7 [0.2, 5.1] |
| small_gbm | 537 / 466 / 182 / 182 | 17.1 [15.8, 18.6] ; d -1.73 [-2.84, -0.57] | 13.1 [12.5, 14.3] | 17.1 [15.7, 18.7] ; d -1.48 [-2.63, -0.32] | 10.1 [8.8, 11.6] ; d -5.85 [-7.39, -4.16] | 4.1 [2.0, 6.1] | 1.3 [-0.8, 3.2] |
| frozen_recipe_refit | 537 / 466 / 182 / 182 | 16.7 [15.3, 18.2] ; d -2.14 [-3.61, -0.62] | 14.1 [13.1, 15.4] | 16.8 [15.3, 18.3] ; d -1.80 [-3.08, -0.42] | 10.6 [9.3, 11.9] ; d -5.41 [-7.18, -3.51] | 0.8 [-1.3, 2.9] | -1.3 [-3.4, 0.6] |

### VAL (selection set)

Percent; estimate [95 % scene-clustered bootstrap CI]; d = paired delta vs none (negative = better for APE).

| model | N items / names / scans / scenes | item_mape | item_medape | name_mape | scan_mape | item_signed_mean | scan_signed_mean |
|---|---|---|---|---|---|---|---|
| none | 249 / 215 / 83 / 83 | 14.9 [12.7, 17.1] | 12.1 [10.0, 13.1] | 14.3 [12.2, 16.4] | 12.3 [9.9, 14.7] | 7.8 [4.5, 11.2] | 6.3 [3.0, 9.7] |
| bias_global | 249 / 215 / 83 / 83 | 13.1 [11.5, 14.9] ; d -1.72 [-3.07, -0.33] | 10.9 [8.8, 12.5] | 13.0 [11.3, 14.7] ; d -1.29 [-2.56, 0.03] | 11.1 [9.3, 13.2] ; d -1.13 [-2.68, 0.51] | -0.3 [-3.4, 2.8] | -1.7 [-4.8, 1.4] |
| bias_kind | 249 / 215 / 83 / 83 | 12.3 [10.7, 14.1] ; d -2.56 [-3.58, -1.50] | 10.3 [9.0, 12.1] | 11.7 [10.1, 13.5] ; d -2.54 [-3.58, -1.49] | 10.5 [8.8, 12.4] ; d -1.77 [-3.02, -0.44] | 1.7 [-1.3, 4.8] | 0.5 [-2.4, 3.5] |
| bias_dish | 249 / 215 / 83 / 83 | 13.1 [11.5, 14.9] ; d -1.75 [-3.28, -0.17] | 10.3 [9.2, 12.6] | 13.0 [11.4, 14.8] ; d -1.25 [-2.73, 0.25] | 11.3 [9.6, 13.3] ; d -0.96 [-2.71, 0.89] | -1.5 [-4.5, 1.6] | -2.9 [-5.9, 0.2] |
| two_param | 249 / 215 / 83 / 83 | 14.0 [12.5, 15.7] ; d -0.82 [-2.22, 0.64] | 12.0 [10.8, 13.6] | 13.9 [12.5, 15.5] ; d -0.31 [-1.67, 1.02] | 11.9 [10.2, 13.9] ; d -0.35 [-2.17, 1.59] | -0.8 [-3.8, 2.3] | -3.1 [-6.3, 0.1] |
| small_ridge | 249 / 215 / 83 / 83 | 11.4 [10.3, 12.6] ; d -3.42 [-5.57, -1.25] | 10.0 [8.4, 11.9] | 11.3 [10.3, 12.5] ; d -2.92 [-5.03, -0.80] | 9.5 [8.1, 10.9] ; d -2.79 [-5.34, -0.20] | -3.1 [-5.4, -0.8] | -4.8 [-7.1, -2.5] |
| small_gbm | 249 / 215 / 83 / 83 | 10.0 [9.1, 10.9] ; d -4.85 [-7.29, -2.51] | 8.8 [7.1, 9.9] | 10.0 [9.1, 11.0] ; d -4.23 [-6.63, -1.86] | 8.1 [6.9, 9.4] ; d -4.17 [-7.12, -1.34] | -5.8 [-7.5, -4.0] | -6.5 [-8.2, -5.0] |
| frozen_recipe_refit | 249 / 215 / 83 / 83 | 11.7 [10.7, 12.8] ; d -3.14 [-5.70, -0.82] | 10.3 [9.0, 11.7] | 11.5 [10.4, 12.6] ; d -2.77 [-5.17, -0.44] | 9.3 [8.0, 10.6] ; d -3.00 [-5.92, -0.24] | -9.4 [-10.8, -8.0] | -8.8 [-10.3, -7.4] |
| frozen_old | 249 / 215 / 83 / 83 | 14.9 [13.6, 16.2] ; d 0.02 [-1.85, 1.97] | 12.7 [11.2, 14.0] | 15.3 [14.0, 16.6] ; d 1.04 [-0.85, 2.99] | 11.9 [10.0, 13.8] ; d -0.41 [-2.89, 2.14] | -1.4 [-3.9, 1.0] | -5.0 [-7.9, -2.1] |

Selection: **small_gbm**.  min item_mape on VAL; ties (within 0.5 pp) go to the simpler model; order ['none', 'bias_global', 'bias_kind', 'bias_dish', 'two_param', 'small_ridge', 'small_gbm', 'frozen_recipe_refit'].  Ranking: ['small_gbm', 'small_ridge', 'frozen_recipe_refit', 'bias_kind', 'bias_dish', 'bias_global', 'two_param', 'none']

### TEST (selected model + references only unless --test-all)

Percent; estimate [95 % scene-clustered bootstrap CI]; d = paired delta vs none (negative = better for APE).

| model | N items / names / scans / scenes | item_mape | item_medape | name_mape | scan_mape | item_signed_mean | scan_signed_mean |
|---|---|---|---|---|---|---|---|
| none | 223 / 188 / 82 / 82 | 23.9 [21.1, 26.8] | 20.3 [16.6, 23.7] | 23.3 [20.7, 26.1] | 20.2 [17.3, 23.2] | 20.0 [16.4, 23.8] | 16.8 [13.0, 20.6] |
| small_gbm | 223 / 188 / 82 / 82 | 16.9 [15.4, 18.5] ; d -7.01 [-9.44, -4.66] | 13.5 [12.5, 15.9] | 16.7 [15.4, 18.1] ; d -6.59 [-9.13, -4.14] | 8.1 [6.9, 9.3] ; d -12.11 [-14.99, -9.32] | 6.2 [4.0, 8.5] | 3.1 [1.2, 5.1] |
| frozen_old | 223 / 188 / 82 / 82 | 20.3 [17.7, 23.0] ; d -3.56 [-6.31, -0.87] | 17.0 [14.3, 19.7] | 19.2 [17.1, 21.4] ; d -4.16 [-6.71, -1.69] | 14.0 [11.8, 16.3] ; d -6.17 [-8.98, -3.43] | 9.5 [5.8, 13.5] | 2.9 [-0.9, 6.6] |

### 80 % intervals on VAL (conformal / CQR calibrated on grouped-CV out-of-fold residuals of TRAIN)

| model | method | n | coverage [CI] | mean width (log) | median hi/lo |
|---|---|---|---|---|---|
| none | conformal | 249 | 88.8 [83.7, 93.1] | 0.52 | 1.68 |
| none | quantile | 249 | 85.9 [81.1, 90.5] | 0.48 | 1.62 |
| none | cqr | 249 | 87.1 [82.4, 91.6] | 0.50 | 1.65 |
| bias_global | conformal | 249 | 88.0 [83.3, 92.2] | 0.50 | 1.65 |
| bias_global | quantile | 249 | 85.9 [81.1, 90.5] | 0.48 | 1.62 |
| bias_global | cqr | 249 | 87.1 [82.4, 91.6] | 0.50 | 1.65 |
| bias_kind | conformal | 249 | 90.8 [85.8, 94.7] | 0.47 | 1.61 |
| bias_kind | quantile | 249 | 86.7 [80.9, 91.8] | 0.44 | 1.55 |
| bias_kind | cqr | 249 | 89.2 [83.7, 93.6] | 0.47 | 1.61 |
| bias_dish | conformal | 249 | 88.4 [83.5, 92.7] | 0.51 | 1.67 |
| bias_dish | quantile | 249 | 85.9 [81.1, 90.5] | 0.48 | 1.62 |
| bias_dish | cqr | 249 | 87.1 [82.4, 91.4] | 0.50 | 1.64 |
| two_param | conformal | 249 | 85.9 [81.0, 90.8] | 0.52 | 1.69 |
| two_param | quantile | 249 | 81.9 [75.7, 87.6] | 0.47 | 1.63 |
| two_param | cqr | 249 | 85.5 [80.4, 90.5] | 0.52 | 1.70 |
| small_ridge | conformal | 249 | 93.2 [89.9, 96.2] | 0.53 | 1.71 |
| small_ridge | quantile | 249 | 59.8 [53.4, 66.3] | 0.30 | 1.32 |
| small_ridge | cqr | 249 | 90.0 [85.5, 94.1] | 0.76 | 2.10 |
| small_gbm | conformal | 249 | 94.8 [91.5, 97.3] | 0.49 | 1.63 |
| small_gbm | quantile | 249 | 78.7 [73.3, 83.8] | 0.32 | 1.37 |
| small_gbm | cqr | 249 | 93.6 [90.2, 96.6] | 0.46 | 1.58 |
| frozen_recipe_refit | conformal | 249 | 85.9 [81.6, 90.0] | 0.46 | 1.58 |
| frozen_recipe_refit | quantile | 249 | 73.9 [68.0, 79.4] | 0.27 | 1.29 |
| frozen_recipe_refit | cqr | 249 | 95.6 [92.9, 98.0] | 0.49 | 1.61 |
| frozen_old | quantile | 248 | 94.4 [91.4, 96.8] | 0.66 | 1.78 |
| frozen_old | cqr | 248 | 98.0 [96.1, 99.6] | 0.90 | 2.28 |

### 80 % intervals on TEST (cvcal = calibrated on TRAIN CV; valcal = calibrated on VAL)

| model | method | n | coverage [CI] | mean width (log) | median hi/lo |
|---|---|---|---|---|---|
| none | conformal_cvcal | 223 | 65.9 [58.3, 73.6] | 0.52 | 1.68 |
| none | quantile_cvcal | 223 | 76.7 [70.6, 82.7] | 0.48 | 1.62 |
| none | cqr_cvcal | 223 | 77.6 [71.4, 83.6] | 0.50 | 1.65 |
| none | conformal_valcal | 223 | 53.4 [45.3, 61.2] | 0.40 | 1.49 |
| none | cqr_valcal | 223 | 72.2 [65.4, 78.6] | 0.44 | 1.55 |
| small_gbm | conformal_cvcal | 223 | 76.7 [70.8, 81.9] | 0.49 | 1.63 |
| small_gbm | quantile_cvcal | 223 | 57.8 [51.7, 64.4] | 0.34 | 1.38 |
| small_gbm | cqr_cvcal | 223 | 75.3 [70.2, 80.3] | 0.48 | 1.59 |
| small_gbm | conformal_valcal | 223 | 57.0 [50.9, 62.9] | 0.34 | 1.41 |
| small_gbm | cqr_valcal | 223 | 59.6 [53.4, 66.1] | 0.36 | 1.41 |
| frozen_old | quantile_cvcal | 223 | 78.0 [72.5, 83.5] | 0.65 | 1.79 |
| frozen_old | cqr_cvcal | 223 | 94.2 [90.1, 97.4] | 0.90 | 2.29 |
| frozen_old | conformal_valcal | 223 | 63.7 [55.7, 71.5] | 0.45 | 1.58 |

### Learning curves (mean per-item APE % on VAL, mean over repeats)

| axis | model | frac | n units | rows | item_mape | sd |
|---|---|---|---|---|---|---|
| groups | bias_global | 0.10 | 2 | 70 | 14.4 | 1.3 |
| groups | bias_global | 0.20 | 4 | 104 | 13.4 | 0.3 |
| groups | bias_global | 0.40 | 8 | 197 | 13.5 | 0.4 |
| groups | bias_global | 0.70 | 15 | 406 | 13.3 | 0.2 |
| groups | bias_global | 1.00 | 21 | 537 | 13.1 | nan |
| groups | frozen_recipe_refit | 0.10 | 2 | 70 | 18.8 | 5.5 |
| groups | frozen_recipe_refit | 0.20 | 4 | 104 | 13.6 | 2.0 |
| groups | frozen_recipe_refit | 0.40 | 8 | 197 | 14.1 | 4.8 |
| groups | frozen_recipe_refit | 0.70 | 15 | 406 | 11.6 | 2.3 |
| groups | frozen_recipe_refit | 1.00 | 21 | 537 | 11.7 | nan |
| groups | small_gbm | 0.10 | 2 | 70 | 19.5 | 6.5 |
| groups | small_gbm | 0.20 | 4 | 104 | 14.1 | 1.1 |
| groups | small_gbm | 0.40 | 8 | 197 | 16.2 | 2.5 |
| groups | small_gbm | 0.70 | 15 | 406 | 11.9 | 1.2 |
| groups | small_gbm | 1.00 | 21 | 537 | 10.0 | nan |
| scenes | bias_global | 0.10 | 18 | 52 | 13.5 | 0.5 |
| scenes | bias_global | 0.20 | 36 | 106 | 13.3 | 0.2 |
| scenes | bias_global | 0.40 | 73 | 218 | 13.2 | 0.1 |
| scenes | bias_global | 0.70 | 127 | 374 | 13.1 | 0.0 |
| scenes | bias_global | 1.00 | 182 | 537 | 13.1 | nan |
| scenes | frozen_recipe_refit | 0.10 | 18 | 52 | 12.3 | 1.3 |
| scenes | frozen_recipe_refit | 0.20 | 36 | 106 | 11.2 | 1.0 |
| scenes | frozen_recipe_refit | 0.40 | 73 | 218 | 11.1 | 0.7 |
| scenes | frozen_recipe_refit | 0.70 | 127 | 374 | 10.8 | 1.5 |
| scenes | frozen_recipe_refit | 1.00 | 182 | 537 | 11.7 | nan |
| scenes | small_gbm | 0.10 | 18 | 52 | 12.3 | 1.5 |
| scenes | small_gbm | 0.20 | 36 | 106 | 11.0 | 0.9 |
| scenes | small_gbm | 0.40 | 73 | 218 | 9.5 | 0.8 |
| scenes | small_gbm | 0.70 | 127 | 374 | 10.6 | 0.9 |
| scenes | small_gbm | 1.00 | 182 | 537 | 10.0 | nan |

### Variance of y explained

| stage | OOF train r2_vs_none | OOF train r2_centered | VAL r2_vs_none | VAL r2_centered |
|---|---|---|---|---|
| bias_global | 0.111 | -0.050 | 0.110 | -0.011 |
| bias_kind | 0.163 | 0.011 | 0.256 | 0.155 |
| kind_logvol | -0.948 | -1.303 | 0.380 | 0.296 |
| two_param | 0.115 | -0.046 | 0.028 | -0.104 |
| full | 0.164 | 0.012 | 0.207 | 0.099 |

two_param coefficients (y = a + b log geom): {'a': 0.2845419941893776, 'b': -0.09625753562383971}

two_param minus full (item_mape, paired): {"val": {"stat": "item_mape", "delta": 2.318024101646044, "lo": 0.4910728264912373, "hi": 4.19334665813198, "p_better": 0.0065}, "test": {"stat": "item_mape", "delta": 9.411332198857574, "lo": 7.287778582752286, "hi": 11.676569805922199, "p_better": 0.0}}

### Permutation importance of the full model (MSE increase of y on VAL)

| feature | mse increase | sd |
|---|---|---|
| f_d_hidden_frac | 0.0091 | 0.0008 |
| f_volume_envelope_ml | 0.0033 | 0.0003 |
| f_x_scene_vol_ml | 0.0017 | 0.0002 |
| f_volume_solid_est_ml | 0.0016 | 0.0002 |
| f_d_carve_over_env | 0.0010 | 0.0003 |
| f_hf_s_over_v_cm | 0.0010 | 0.0003 |
| f_hf_area_cm2 | 0.0010 | 0.0000 |
| f_s_n_items | 0.0010 | 0.0001 |
| f_hf_contact_ratio | 0.0008 | 0.0003 |
| f_d_mean_h_mm | 0.0006 | 0.0001 |
| f_s_lift_agree_fraction | 0.0005 | 0.0003 |
| f_x_h_minus_nbr_mm | 0.0004 | 0.0001 |
| f_label_margin | 0.0004 | 0.0001 |
| f_hf_au_frac | 0.0004 | 0.0001 |
| f_hf_elev_hi | 0.0004 | 0.0003 |
| f_sl_dish_dz_mm | 0.0004 | 0.0001 |
| f_height_max_mm | 0.0003 | 0.0001 |
| f_carve_raw_ml | 0.0003 | 0.0001 |
| f_s_ds_floor_mm | 0.0002 | 0.0000 |
| f_hf_fU_tot | 0.0002 | 0.0001 |
| f_x_vol_share | 0.0002 | 0.0001 |
| f_x_nv_mean | 0.0002 | 0.0002 |
| f_footprint_cm2 | 0.0002 | 0.0001 |
| f_hf_fU_low | 0.0002 | 0.0001 |
| f_hf_elev_lo | 0.0001 | 0.0000 |
