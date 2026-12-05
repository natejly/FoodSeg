# s3deasy real cells (kiwi and sweet potato in the two weighed scans; the midterm's views, meshes and code path)

Volume of every arm in mL, its signed error in % against the true volume (kiwi 90.5 mL, sweet potato 252.0 mL: `results/corrfit_real/real_cells.csv`, used for scoring only) and the midterm's own row for the same item-scan (`results/sam3d_real/improvements/fill_fixed/combine_<set>/results.json`: the midterm's rows re-scored with the corrected fill; d, f, h are unchanged by that fix). `match` = within 0.5 % or 0.2 mL of the midterm's row: the identity check of the port on real data. S_hid is not available (it needs a carve capture of the pipeline on the real scans).

## more (12 frames per item)

| arm (midterm row) | item-scan | volume mL | signed error % | midterm row mL | difference mL | match |
|---|---|---|---|---|---|---|
| S_raw (x_pm_raw_median) | 213105 kiwi | 140.4 | +55.1 | 140.4 | +0.00 | yes |
| S_raw (x_pm_raw_median) | 213105 sweet potato | 223.4 | -11.4 | 223.4 | +0.00 | yes |
| S_raw (x_pm_raw_median) | 212836 kiwi | 133.3 | +47.3 | 133.3 | +0.00 | yes |
| S_raw (x_pm_raw_median) | 212836 sweet potato | 296.4 | +17.6 | 296.4 | +0.00 | yes |
| S_ext (a_pm_ext_median) | 213105 kiwi | 78.1 | -13.7 | 78.1 | +0.00 | yes |
| S_ext (a_pm_ext_median) | 213105 sweet potato | 245.2 | -2.7 | 245.2 | +0.00 | yes |
| S_ext (a_pm_ext_median) | 212836 kiwi | 95.5 | +5.5 | 95.5 | -0.00 | yes |
| S_ext (a_pm_ext_median) | 212836 sweet potato | 236.1 | -6.3 | 236.1 | +0.00 | yes |
| S_fuse (d_pm_ext_sdf_fusion) | 213105 kiwi | 88.2 | -2.6 | 88.2 | +0.00 | yes |
| S_fuse (d_pm_ext_sdf_fusion) | 213105 sweet potato | 252.3 | +0.1 | 252.3 | +0.00 | yes |
| S_fuse (d_pm_ext_sdf_fusion) | 212836 kiwi | 102.7 | +13.5 | 102.7 | +0.00 | yes |
| S_fuse (d_pm_ext_sdf_fusion) | 212836 sweet potato | 252.2 | +0.1 | 252.2 | +0.00 | yes |
| f (f_hull_f10_x_heightmap) | 213105 kiwi | 97.6 | +7.9 | 97.6 | +0.00 | yes |
| f (f_hull_f10_x_heightmap) | 213105 sweet potato | 267.0 | +6.0 | 267.0 | +0.00 | yes |
| f (f_hull_f10_x_heightmap) | 212836 kiwi | 94.8 | +4.8 | 94.8 | +0.05 | yes |
| f (f_hull_f10_x_heightmap) | 212836 sweet potato | 256.0 | +1.6 | 256.1 | -0.03 | yes |
| S_mid (h_mean_d_f) | 213105 kiwi | 92.9 | +2.7 | 92.9 | +0.00 | yes |
| S_mid (h_mean_d_f) | 213105 sweet potato | 259.7 | +3.0 | 259.7 | +0.00 | yes |
| S_mid (h_mean_d_f) | 212836 kiwi | 98.8 | +9.2 | 98.8 | +0.02 | yes |
| S_mid (h_mean_d_f) | 212836 sweet potato | 254.1 | +0.8 | 254.1 | -0.02 | yes |

For information (no midterm row to compare with): the same cells under the code's later carve rule (`OTHER_TOL`):

| arm | item-scan | volume mL | signed error % |
|---|---|---|---|
| f_other_tol | 213105 kiwi | 92.6 | +2.4 |
| f_other_tol | 213105 sweet potato | 258.9 | +2.7 |
| f_other_tol | 212836 kiwi | 91.5 | +1.1 |
| f_other_tol | 212836 sweet potato | 252.3 | +0.1 |
| S_mid_other_tol | 213105 kiwi | 90.4 | -0.1 |
| S_mid_other_tol | 213105 sweet potato | 255.6 | +1.4 |
| S_mid_other_tol | 212836 kiwi | 97.1 | +7.3 |
| S_mid_other_tol | 212836 sweet potato | 252.2 | +0.1 |

## base (2-3 frames per item)

| arm (midterm row) | item-scan | volume mL | signed error % | midterm row mL | difference mL | match |
|---|---|---|---|---|---|---|
| S_raw (x_pm_raw_median) | 213105 kiwi | 133.5 | +47.5 | 133.5 | +0.00 | yes |
| S_raw (x_pm_raw_median) | 213105 sweet potato | 231.9 | -8.0 | 231.9 | +0.00 | yes |
| S_raw (x_pm_raw_median) | 212836 kiwi | 125.9 | +39.1 | 125.9 | +0.00 | yes |
| S_raw (x_pm_raw_median) | 212836 sweet potato | 276.1 | +9.6 | 276.1 | +0.00 | yes |
| S_ext (a_pm_ext_median) | 213105 kiwi | 81.7 | -9.7 | 81.7 | +0.00 | yes |
| S_ext (a_pm_ext_median) | 213105 sweet potato | 253.3 | +0.5 | 253.3 | -0.00 | yes |
| S_ext (a_pm_ext_median) | 212836 kiwi | 98.0 | +8.3 | 98.0 | +0.00 | yes |
| S_ext (a_pm_ext_median) | 212836 sweet potato | 253.0 | +0.4 | 253.0 | -0.00 | yes |
| S_fuse (d_pm_ext_sdf_fusion) | 213105 kiwi | 89.0 | -1.7 | 89.0 | +0.00 | yes |
| S_fuse (d_pm_ext_sdf_fusion) | 213105 sweet potato | 267.8 | +6.3 | 267.8 | +0.00 | yes |
| S_fuse (d_pm_ext_sdf_fusion) | 212836 kiwi | 109.5 | +21.0 | 109.5 | +0.00 | yes |
| S_fuse (d_pm_ext_sdf_fusion) | 212836 sweet potato | 268.2 | +6.4 | 268.2 | +0.00 | yes |
| f (f_hull_f10_x_heightmap) | 213105 kiwi | 97.6 | +7.8 | 97.6 | +0.00 | yes |
| f (f_hull_f10_x_heightmap) | 213105 sweet potato | 267.0 | +6.0 | 267.0 | +0.00 | yes |
| f (f_hull_f10_x_heightmap) | 212836 kiwi | 94.8 | +4.8 | 94.8 | +0.05 | yes |
| f (f_hull_f10_x_heightmap) | 212836 sweet potato | 256.0 | +1.6 | 256.1 | -0.03 | yes |
| S_mid (h_mean_d_f) | 213105 kiwi | 93.3 | +3.1 | 93.3 | +0.00 | yes |
| S_mid (h_mean_d_f) | 213105 sweet potato | 267.4 | +6.1 | 267.4 | +0.00 | yes |
| S_mid (h_mean_d_f) | 212836 kiwi | 102.1 | +12.9 | 102.1 | +0.02 | yes |
| S_mid (h_mean_d_f) | 212836 sweet potato | 262.1 | +4.0 | 262.1 | -0.01 | yes |

For information (no midterm row to compare with): the same cells under the code's later carve rule (`OTHER_TOL`):

| arm | item-scan | volume mL | signed error % |
|---|---|---|---|
| f_other_tol | 213105 kiwi | 92.6 | +2.3 |
| f_other_tol | 213105 sweet potato | 258.9 | +2.7 |
| f_other_tol | 212836 kiwi | 91.4 | +1.0 |
| f_other_tol | 212836 sweet potato | 252.3 | +0.1 |
| S_mid_other_tol | 213105 kiwi | 90.8 | +0.3 |
| S_mid_other_tol | 213105 sweet potato | 263.3 | +4.5 |
| S_mid_other_tol | 212836 kiwi | 100.5 | +11.0 |
| S_mid_other_tol | 212836 sweet potato | 260.2 | +3.3 |

For information: the per-frame raw volumes of the 2-3 frame set against the committed `results/sam3d_real/<scan>/volumes.json` (the OLD fill) have a median ratio 0.961 (min 0.953, max 0.972, 10 meshes); FILL_FIX.md reports a median of 0.968 for the corrected fill against the old one.

