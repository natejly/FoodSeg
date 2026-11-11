# combine_base

signed err % per item-scan; spread = (max-min)/median of per-frame volumes (mean over items, '-' for whole-item estimates)

| method | 213105/kiwi | 213105/sweet potato | 212836/kiwi | 212836/sweet potato | spread % | MAPE | median APE | bias | MAPE 95% CI |
|---|---|---|---|---|---|---|---|---|---|
| a_pm_ext_median | -9.6 | +0.6 | +8.4 | +0.5 | 10 | 4.8 | 4.5 | -0.0 | 0.6-9.0 |
| b_pm_ext_trim20 | -9.6 | +0.6 | +10.0 | +0.2 | 10 | 5.1 | 5.1 | +0.3 | 0.4-9.8 |
| c_mono_ext_mad | -6.6 | +4.0 | +12.8 | -8.4 | 25 | 7.9 | 7.5 | +0.4 | 5.1-11.2 |
| d_pm_ext_sdf_fusion | -1.7 | +6.3 | +21.0 | +6.4 | - | 8.8 | 6.3 | +8.0 | 2.9-17.3 |
| e_mono_ext_reseated | +5.0 | +13.0 | +25.9 | -1.3 | 26 | 11.3 | 9.0 | +10.6 | 3.2-20.6 |
| f_hull_f10_x_heightmap | +7.8 | +6.0 | +4.7 | +1.6 | - | 5.0 | 5.3 | +5.0 | 2.7-7.1 |
| g_pm_ext3_median | -3.3 | -8.5 | +8.3 | -4.5 | 3 | 6.2 | 6.4 | -2.0 | 3.9-8.4 |
| h_mean_d_f | +3.1 | +6.1 | +12.8 | +4.0 | - | 6.5 | 5.1 | +6.5 | 3.5-10.6 |
| x_mono_ext3_median | -12.5 | -6.4 | -4.7 | -4.4 | 16 | 7.0 | 5.6 | -7.0 | 4.6-10.5 |
| x_pm_raw_median | +47.5 | -7.8 | +39.2 | +9.7 | 20 | 26.1 | 24.5 | +22.2 | 8.8-43.4 |
