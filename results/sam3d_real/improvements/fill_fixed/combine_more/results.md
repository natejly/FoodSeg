# combine_more

signed err % per item-scan; spread = (max-min)/median of per-frame volumes (mean over items, '-' for whole-item estimates)

| method | 213105/kiwi | 213105/sweet potato | 212836/kiwi | 212836/sweet potato | spread % | MAPE | median APE | bias | MAPE 95% CI |
|---|---|---|---|---|---|---|---|---|---|
| a_pm_ext_median | -13.7 | -2.7 | +5.5 | -6.3 | 35 | 7.0 | 5.9 | -4.3 | 3.6-11.6 |
| b_pm_ext_trim20 | -12.5 | -4.8 | +4.4 | -5.6 | 35 | 6.8 | 5.2 | -4.6 | 4.6-10.6 |
| c_mono_ext_mad | -13.9 | -10.6 | +0.0 | -6.4 | 45 | 7.7 | 8.5 | -7.7 | 2.7-12.3 |
| d_pm_ext_sdf_fusion | -2.6 | +0.1 | +13.5 | +0.1 | - | 4.1 | 1.3 | +2.8 | 0.1-10.2 |
| e_mono_ext_reseated | -3.0 | -2.1 | +12.1 | +0.9 | 45 | 4.5 | 2.6 | +2.0 | 1.4-9.6 |
| f_hull_f10_x_heightmap | +7.9 | +6.0 | +4.7 | +1.6 | - | 5.0 | 5.3 | +5.0 | 2.7-7.1 |
| g_pm_ext3_median | -4.6 | -13.9 | +5.0 | -6.0 | 16 | 7.4 | 5.5 | -4.9 | 4.8-11.7 |
| h_mean_d_f | +2.7 | +3.0 | +9.1 | +0.8 | - | 3.9 | 2.8 | +3.9 | 1.4-7.5 |
| x_mono_ext3_median | -11.8 | -14.0 | -2.3 | -8.4 | 25 | 9.1 | 10.1 | -9.1 | 4.7-12.9 |
| x_pm_raw_median | +55.1 | -11.4 | +47.3 | +17.6 | 43 | 32.8 | 32.4 | +27.2 | 14.5-51.2 |
