Stage D sanity: splat export vs fused LiDAR cloud, 40 scenes (median over scenes [scene bootstrap CI]; paired difference splat - LiDAR)

| metric | splat | LiDAR | paired splat - LiDAR |
|---|---|---|---|
| n_points | 32262.000 [27770.500, 35059.000] | 56454.000 [53058.000, 59931.000] | -26373.000 [-28460.000, -21617.000] |
| points_per_cm2 | 39.067 [33.485, 43.169] | 72.832 [67.412, 78.438] | -32.041 [-35.146, -29.177] |
| nn_spacing_med_mm | 0.709 [0.637, 0.753] | 0.647 [0.603, 0.675] | 0.059 [-0.001, 0.156] |
| err_med_mm | 1.445 [1.362, 1.576] | 1.615 [1.323, 1.730] | -0.024 [-0.197, 0.071] |
| err_mean_mm | 1.850 [1.615, 1.971] | 2.410 [2.174, 2.700] | -0.586 [-0.897, -0.324] |
| err_p95_mm | 3.850 [3.233, 4.891] | 8.002 [7.182, 8.474] | -3.961 [-4.503, -2.732] |
| within2_mm | 0.672 [0.638, 0.740] | 0.629 [0.586, 0.723] | 0.019 [-0.014, 0.085] |
| cov2_vis | 0.500 [0.401, 0.609] | 0.723 [0.567, 0.789] | -0.166 [-0.228, -0.115] |
| cov4_vis | 0.826 [0.789, 0.879] | 0.927 [0.889, 0.948] | -0.048 [-0.139, -0.010] |
| cov2_vis_food | 0.475 [0.384, 0.532] | 0.779 [0.723, 0.817] | -0.275 [-0.313, -0.177] |
| cov2_vis_dish | 0.525 [0.363, 0.635] | 0.644 [0.499, 0.745] | -0.084 [-0.138, -0.050] |
| cov2_hidden | 0.165 [0.148, 0.186] | 0.114 [0.079, 0.146] | 0.058 [0.009, 0.097] |
| cov4_hidden | 0.502 [0.458, 0.544] | 0.285 [0.235, 0.316] | 0.209 [0.171, 0.279] |
| vis_share_of_gt | 0.587 [0.563, 0.595] | 0.587 [0.563, 0.595] | 0.000 [0.000, 0.000] |
| colour_share | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] |

## Export v2 (opacity >= 0.2, 3 points per surfel; added after the declared export was scored, amendment A4)

Same 40 scenes, same scorer (`eval.splat_export_eval`, run locally; the cluster job 35642536 failed in 2 s on a wrong cloud-cache path), same LiDAR cloud (its column is identical per scene to the table above).  Raw v2-only table: `results/splat/D_v2/D_export_eval.md`.  Three-way table and criterion (`eval.splat_export_compare`):

Stage D export v2 vs v1 vs fused LiDAR cloud, 40 scenes (median over scenes [scene bootstrap CI]; paired differences per scene)

| metric | v1 splat (opacity >= 0.5, x1) | v2 splat (opacity >= 0.2, x3) | LiDAR | v2 - LiDAR | v2 - v1 |
|---|---|---|---|---|---|
| n_points | 32262.000 [27770.500, 35059.000] | 134056.000 [124973.000, 147137.500] | 56454.000 [53058.000, 59931.000] | 75001.500 [69998.500, 85967.000] | 103316.000 [94378.000, 112169.500] |
| points_per_cm2 | 39.067 [33.485, 43.169] | 167.443 [157.370, 191.352] | 72.832 [67.412, 78.438] | 94.906 [81.094, 110.831] | 127.846 [117.619, 147.420] |
| nn_spacing_med_mm | 0.709 [0.637, 0.753] | 0.477 [0.461, 0.497] | 0.647 [0.603, 0.675] | -0.159 [-0.208, -0.119] | -0.225 [-0.266, -0.161] |
| err_med_mm | 1.445 [1.362, 1.576] | 1.487 [1.345, 1.635] | 1.615 [1.323, 1.730] | -0.040 [-0.237, 0.083] | 0.014 [0.006, 0.030] |
| err_mean_mm | 1.850 [1.615, 1.971] | 1.836 [1.586, 2.015] | 2.410 [2.174, 2.700] | -0.643 [-0.899, -0.456] | 0.026 [-0.006, 0.046] |
| err_p95_mm | 3.850 [3.233, 4.891] | 3.681 [3.232, 4.668] | 8.002 [7.182, 8.474] | -4.068 [-4.833, -2.972] | -0.047 [-0.101, 0.009] |
| within2_mm | 0.672 [0.638, 0.740] | 0.656 [0.622, 0.747] | 0.629 [0.586, 0.723] | 0.060 [-0.017, 0.096] | -0.009 [-0.016, -0.002] |
| cov2_vis | 0.500 [0.401, 0.609] | 0.727 [0.656, 0.805] | 0.723 [0.567, 0.789] | 0.045 [-0.023, 0.091] | 0.197 [0.176, 0.211] |
| cov4_vis | 0.826 [0.789, 0.879] | 0.932 [0.901, 0.968] | 0.927 [0.889, 0.948] | 0.012 [-0.022, 0.030] | 0.087 [0.060, 0.131] |
| cov2_vis_food | 0.475 [0.384, 0.532] | 0.725 [0.648, 0.793] | 0.779 [0.723, 0.817] | -0.030 [-0.080, 0.027] | 0.207 [0.174, 0.238] |
| cov2_vis_dish | 0.525 [0.363, 0.635] | 0.727 [0.635, 0.842] | 0.644 [0.499, 0.745] | 0.098 [0.069, 0.141] | 0.191 [0.149, 0.207] |
| cov2_hidden | 0.165 [0.148, 0.186] | 0.287 [0.246, 0.316] | 0.114 [0.079, 0.146] | 0.162 [0.132, 0.204] | 0.114 [0.101, 0.129] |
| cov4_hidden | 0.502 [0.458, 0.544] | 0.608 [0.556, 0.648] | 0.285 [0.235, 0.316] | 0.335 [0.284, 0.361] | 0.092 [0.082, 0.106] |
| colour_share | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |

LiDAR column consistency between the two evaluation runs (same cloud, ICP re-run): max |per-scene difference| in points_per_cm2 0.000, in err_med_mm 0.000.

Declared criterion (fit for use = median surface error not above the LiDAR cloud's by more than 0.5 mm AND colour completeness >= 99 % AND density not below the LiDAR cloud's), on the median over scenes and paired:

* v1: surface error paired diff -0.024 [-0.197, 0.071] mm (PASS); colour completeness median 1.000 (PASS); density median 39.1 vs 72.8 points/cm2, paired diff -32.041 [-35.146, -29.177] (FAIL) => NOT fit for use
* v2: surface error paired diff -0.040 [-0.237, 0.083] mm (PASS); colour completeness median 1.000 (PASS); density median 167.4 vs 72.8 points/cm2, paired diff 94.906 [81.094, 110.831] (PASS) => FIT FOR USE
