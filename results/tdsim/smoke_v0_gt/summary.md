All arms are summarised on the 6 scenes every arm has. Arms in --unpaired (td_nopose_gt) use another pose source and are not sensor comparisons.

GT volume tertile cut points: 32.3 / 45.4 mL; crowded = scene number >= 903030. APE %, median [95 % scene-clustered bootstrap CI].

## raw: uncorrected pipeline volume

| arm | n items / scenes | strict item median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|
| lidar_gt | 19 / 6 | 6.6 [4.1, 19.3] | 4.8 [4.1, 19.3] | 4.1 [2.1, 20.8] | 4.1 [2.1, 20.8] | 0.0 |
| td_gt | 19 / 6 | 7.2 [5.2, 23.7] | 7.2 [5.2, 23.7] | 7.3 [4.1, 25.6] | 7.3 [4.1, 25.6] | 0.0 |
| lidclean_gt | 19 / 6 | 7.6 [6.7, 14.3] | -5.2 [-7.1, 13.6] | 6.7 [3.8, 21.1] | -4.9 [-7.3, 19.4] | 0.0 |
| td_nopose_gt | 19 / 6 | 58.7 [39.6, 91.5] | -40.3 [-90.2, -32.3] | 65.6 [32.5, 84.6] | -48.5 [-84.6, 26.3] | 0.0 |

Paired difference vs lidar_gt (arm - base; negative = arm better), strict item APE, by split:

| arm | split | n | median base -> arm | delta of medians | mean per-item delta |
|---|---|---|---|---|---|
| td_gt | all | 19 | 6.6 -> 7.2 | 0.6 [-4.5, 7.2] | 1.7 [-1.9, 4.9] |
| td_gt | plate | 15 | 4.8 -> 5.4 | 0.6 [-4.5, 4.2] | 1.3 [-3.3, 5.1] |
| td_gt | bowl | 4 | 19.0 -> 24.0 | 5.0 [-0.4, 7.4] | 3.5 [-0.4, 7.4] |
| td_gt | sparse | 9 | 6.6 -> 8.8 | 2.3 [-3.0, 19.5] | 4.4 [-3.0, 7.4] |
| td_gt | crowded | 10 | 6.0 -> 5.3 | -0.7 [-2.2, 2.8] | -0.7 [-3.5, 2.0] |
| td_gt | small (GT vol tertile 1) | 7 | 8.9 -> 7.2 | -1.7 [-9.1, 21.2] | 0.3 [-8.3, 11.5] |
| td_gt | medium (tertile 2) | 6 | 7.4 -> 9.3 | 1.9 [1.8, 7.2] | 3.4 [1.8, 5.6] |
| td_gt | large (tertile 3) | 6 | 3.1 -> 3.5 | 0.4 [-3.6, 7.6] | 1.9 [-1.8, 4.6] |
| lidclean_gt | all | 19 | 6.6 -> 7.6 | 1.1 [-5.3, 7.0] | 1.0 [-2.2, 4.1] |
| lidclean_gt | plate | 15 | 4.8 -> 7.2 | 2.4 [-1.2, 5.7] | 0.3 [-3.3, 4.0] |
| lidclean_gt | bowl | 4 | 19.0 -> 22.2 | 3.2 [2.1, 5.2] | 3.6 [2.1, 5.2] |
| lidclean_gt | sparse | 9 | 6.6 -> 7.4 | 0.9 [-1.5, 12.4] | 3.7 [-1.4, 5.2] |
| lidclean_gt | crowded | 10 | 6.0 -> 8.4 | 2.3 [-0.6, 3.6] | -1.5 [-4.3, 2.1] |
| lidclean_gt | small (GT vol tertile 1) | 7 | 8.9 -> 11.8 | 2.8 [-8.7, 14.1] | -2.4 [-6.0, 6.3] |
| lidclean_gt | medium (tertile 2) | 6 | 7.4 -> 7.4 | -0.0 [-6.4, 7.7] | 1.9 [-2.6, 5.8] |
| lidclean_gt | large (tertile 3) | 6 | 3.1 -> 6.6 | 3.5 [0.7, 10.6] | 4.1 [1.9, 7.1] |

## corr: frozen learned correction (trained on LiDAR-simulated scans; off-distribution for TrueDepth)

| arm | n items / scenes | strict item median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|
| lidar_gt | 19 / 6 | 6.2 [5.5, 9.1] | -5.8 [-9.1, -0.8] | 5.6 [1.4, 9.7] | -5.6 [-9.7, -1.4] | 0.0 |
| td_gt | 19 / 6 | 8.0 [4.6, 18.9] | -5.3 [-16.1, -2.9] | 9.6 [4.3, 20.0] | -5.4 [-18.6, 6.2] | 0.0 |
| lidclean_gt | 19 / 6 | 11.1 [6.8, 17.9] | -2.2 [-17.8, -0.7] | 9.1 [1.6, 18.3] | -6.1 [-18.3, 4.6] | 0.0 |
| td_nopose_gt | 19 / 6 | 67.6 [25.1, 75.9] | -7.1 [-67.8, 59.7] | 86.1 [24.0, 249.0] | 54.3 [-55.8, 249.0] | 0.0 |

Paired difference vs lidar_gt (arm - base; negative = arm better), strict item APE, by split:

| arm | split | n | median base -> arm | delta of medians | mean per-item delta |
|---|---|---|---|---|---|
| td_gt | all | 19 | 6.2 -> 8.0 | 1.8 [-0.9, 11.9] | 3.3 [-0.0, 8.2] |
| td_gt | plate | 15 | 6.2 -> 6.7 | 0.5 [-0.9, 5.3] | 1.9 [-0.8, 6.0] |
| td_gt | bowl | 4 | 9.4 -> 21.4 | 12.1 [1.9, 14.9] | 8.4 [1.9, 14.9] |
| td_gt | sparse | 9 | 7.3 -> 9.7 | 2.4 [0.6, 5.3] | 1.5 [-0.1, 5.3] |
| td_gt | crowded | 10 | 5.6 -> 6.7 | 1.1 [-0.9, 14.9] | 4.9 [-1.7, 14.9] |
| td_gt | small (GT vol tertile 1) | 7 | 5.5 -> 6.6 | 1.1 [-0.9, 7.6] | 3.9 [-0.2, 7.0] |
| td_gt | medium (tertile 2) | 6 | 8.8 -> 11.4 | 2.6 [-15.5, 18.5] | 1.8 [-6.5, 11.3] |
| td_gt | large (tertile 3) | 6 | 11.0 -> 14.0 | 3.0 [-6.9, 19.4] | 4.0 [-2.8, 13.3] |
| lidclean_gt | all | 19 | 6.2 -> 11.1 | 4.9 [-2.3, 12.2] | 4.4 [1.8, 7.6] |
| lidclean_gt | plate | 15 | 6.2 -> 11.5 | 5.3 [-2.3, 12.3] | 5.2 [2.6, 9.2] |
| lidclean_gt | bowl | 4 | 9.4 -> 9.4 | 0.0 [-1.8, 4.5] | 1.4 [-1.8, 4.5] |
| lidclean_gt | sparse | 9 | 7.3 -> 11.1 | 3.7 [-2.3, 12.4] | 3.8 [-1.8, 12.4] |
| lidclean_gt | crowded | 10 | 5.6 -> 14.8 | 9.1 [1.5, 10.5] | 5.0 [2.6, 7.6] |
| lidclean_gt | small (GT vol tertile 1) | 7 | 5.5 -> 18.0 | 12.5 [10.5, 33.5] | 12.6 [8.2, 24.4] |
| lidclean_gt | medium (tertile 2) | 6 | 8.8 -> 11.1 | 2.3 [-7.2, 14.3] | 1.5 [-4.2, 9.6] |
| lidclean_gt | large (tertile 3) | 6 | 11.0 -> 4.5 | -6.5 [-12.4, 9.0] | -2.3 [-7.7, 4.9] |
