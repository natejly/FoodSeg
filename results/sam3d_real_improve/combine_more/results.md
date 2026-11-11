# combine_more

signed err % per item-scan; spread = (max-min)/median of per-frame volumes (mean over items, '-' for whole-item estimates)

| method | 213105/kiwi | 213105/sweet potato | 212836/kiwi | 212836/sweet potato | spread % | MAPE | median APE | bias | MAPE 95% CI |
|---|---|---|---|---|---|---|---|---|---|
| a_pm_ext_median | -11.2 | +2.2 | +8.6 | -4.0 | 69 | 6.5 | 6.3 | -1.1 | 3.1-9.9 |
| b_pm_ext_trim20 | -10.0 | -0.9 | +7.5 | -3.0 | 69 | 5.3 | 5.3 | -1.6 | 1.9-8.7 |
| c_mono_ext_mad | -11.3 | -6.0 | +3.0 | -1.8 | 76 | 5.5 | 4.5 | -4.0 | 2.4-9.2 |
| d_pm_ext_sdf_fusion | -2.6 | +0.1 | +13.5 | +0.1 | - | 4.1 | 1.3 | +2.8 | 0.1-10.2 |
| e_mono_ext_reseated | -3.0 | -2.1 | +12.1 | +0.9 | 45 | 4.5 | 2.6 | +2.0 | 1.4-9.6 |
| f_hull_f10_x_heightmap | +7.9 | +6.0 | +4.7 | +1.6 | - | 5.0 | 5.3 | +5.0 | 2.7-7.1 |
| g_pm_ext3_median | -1.8 | -9.7 | +8.1 | -2.8 | 56 | 5.6 | 5.5 | -1.6 | 2.3-8.9 |
| h_mean_d_f | +2.7 | +3.0 | +9.1 | +0.8 | - | 3.9 | 2.8 | +3.9 | 1.4-7.5 |
| x_mono_ext3_median | -8.8 | -11.2 | +0.9 | -4.5 | 55 | 6.4 | 6.7 | -5.9 | 2.7-10.0 |
| x_pm_raw_median | +59.7 | -12.0 | +51.8 | +23.3 | 74 | 36.7 | 37.5 | +30.7 | 17.7-55.7 |
