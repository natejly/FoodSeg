# combine_base

signed err % per item-scan; spread = (max-min)/median of per-frame volumes (mean over items, '-' for whole-item estimates)

| method | 213105/kiwi | 213105/sweet potato | 212836/kiwi | 212836/sweet potato | spread % | MAPE | median APE | bias | MAPE 95% CI |
|---|---|---|---|---|---|---|---|---|---|
| a_pm_ext_median | -6.9 | +5.5 | +11.4 | +5.1 | 10 | 7.2 | 6.2 | +3.8 | 5.3-9.9 |
| b_pm_ext_trim20 | -6.9 | +5.5 | +13.3 | +4.8 | 10 | 7.6 | 6.2 | +4.2 | 5.1-11.3 |
| c_mono_ext_mad | -3.8 | +9.0 | +16.5 | -4.2 | 25 | 8.4 | 6.6 | +4.4 | 4.0-13.4 |
| d_pm_ext_sdf_fusion | -1.7 | +6.3 | +21.0 | +6.4 | - | 8.8 | 6.3 | +8.0 | 2.9-17.3 |
| e_mono_ext_reseated | +5.0 | +13.0 | +25.9 | -1.3 | 26 | 11.3 | 9.0 | +10.6 | 3.2-20.6 |
| f_hull_f10_x_heightmap | +7.8 | +6.0 | +4.8 | +1.6 | - | 5.0 | 5.4 | +5.0 | 2.7-7.1 |
| g_pm_ext3_median | -0.4 | -4.1 | +11.4 | -0.2 | 3 | 4.0 | 2.3 | +1.7 | 0.3-8.6 |
| h_mean_d_f | +3.1 | +6.1 | +12.9 | +4.0 | - | 6.5 | 5.1 | +6.5 | 3.5-10.7 |
| x_mono_ext3_median | -9.8 | -1.9 | -2.0 | -0.0 | 16 | 3.4 | 2.0 | -3.4 | 0.5-7.8 |
| x_pm_raw_median | +52.1 | -3.4 | +43.2 | +14.8 | 20 | 28.4 | 29.0 | +26.6 | 9.1-47.6 |
