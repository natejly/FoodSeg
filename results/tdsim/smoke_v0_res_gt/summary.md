All arms are summarised on the 6 scenes every arm has. Arms in --unpaired (none) use another pose source and are not sensor comparisons.

GT volume tertile cut points: 32.3 / 45.4 mL; crowded = scene number >= 903030. APE %, median [95 % scene-clustered bootstrap CI].

## raw: uncorrected pipeline volume

| arm | n items / scenes | strict item median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|
| lidclean_gt | 19 / 6 | 7.6 [6.7, 14.3] | -5.2 [-7.1, 13.6] | 6.7 [3.8, 21.1] | -4.9 [-7.3, 19.4] | 0.0 |
| tdclean_gt | 19 / 6 | 6.9 [2.1, 13.5] | -1.7 [-6.8, 12.6] | 5.2 [2.6, 21.5] | -2.6 [-6.7, 20.0] | 0.0 |
| lidar_gt | 19 / 6 | 6.6 [4.1, 19.3] | 4.8 [4.1, 19.3] | 4.1 [2.1, 20.8] | 4.1 [2.1, 20.8] | 0.0 |
| td_gt | 19 / 6 | 7.2 [5.2, 23.7] | 7.2 [5.2, 23.7] | 7.3 [4.1, 25.6] | 7.3 [4.1, 25.6] | 0.0 |

Paired difference vs lidclean_gt (arm - base; negative = arm better), strict item APE, by split:

| arm | split | n | median base -> arm | delta of medians | mean per-item delta |
|---|---|---|---|---|---|
| tdclean_gt | all | 19 | 7.6 -> 6.9 | -0.8 [-5.4, 0.8] | -1.1 [-3.0, 0.3] |
| tdclean_gt | plate | 15 | 7.2 -> 5.1 | -2.1 [-5.1, -0.3] | -1.6 [-3.9, -0.1] |
| tdclean_gt | bowl | 4 | 22.2 -> 22.4 | 0.1 [0.0, 1.0] | 0.5 [0.0, 1.0] |
| tdclean_gt | sparse | 9 | 7.4 -> 6.9 | -0.5 [-0.5, 1.0] | 0.2 [-0.4, 1.0] |
| tdclean_gt | crowded | 10 | 8.4 -> 2.9 | -5.4 [-6.7, 0.0] | -2.3 [-4.9, 0.0] |
| tdclean_gt | small (GT vol tertile 1) | 7 | 11.8 -> 6.9 | -4.8 [-7.5, 0.6] | -2.0 [-4.0, 0.1] |
| tdclean_gt | medium (tertile 2) | 6 | 7.4 -> 6.8 | -0.6 [-7.4, 1.0] | -1.1 [-4.1, 0.7] |
| tdclean_gt | large (tertile 3) | 6 | 6.6 -> 6.6 | 0.0 [-2.7, 1.1] | -0.2 [-1.5, 0.7] |
| lidar_gt | all | 19 | 7.6 -> 6.6 | -1.1 [-7.0, 5.3] | -1.0 [-4.1, 2.2] |
| lidar_gt | plate | 15 | 7.2 -> 4.8 | -2.4 [-5.7, 1.2] | -0.3 [-4.0, 3.3] |
| lidar_gt | bowl | 4 | 22.2 -> 19.0 | -3.2 [-5.2, -2.1] | -3.6 [-5.2, -2.1] |
| lidar_gt | sparse | 9 | 7.4 -> 6.6 | -0.9 [-12.4, 1.5] | -3.7 [-5.2, 1.4] |
| lidar_gt | crowded | 10 | 8.4 -> 6.0 | -2.3 [-3.6, 0.6] | 1.5 [-2.1, 4.3] |
| lidar_gt | small (GT vol tertile 1) | 7 | 11.8 -> 8.9 | -2.8 [-14.1, 8.7] | 2.4 [-6.3, 6.0] |
| lidar_gt | medium (tertile 2) | 6 | 7.4 -> 7.4 | 0.0 [-7.7, 6.4] | -1.9 [-5.8, 2.6] |
| lidar_gt | large (tertile 3) | 6 | 6.6 -> 3.1 | -3.5 [-10.6, -0.7] | -4.1 [-7.1, -1.9] |
| td_gt | all | 19 | 7.6 -> 7.2 | -0.4 [-3.9, 7.4] | 0.8 [-2.1, 3.8] |
| td_gt | plate | 15 | 7.2 -> 5.4 | -1.8 [-3.5, 1.1] | 1.0 [-2.6, 4.7] |
| td_gt | bowl | 4 | 22.2 -> 24.0 | 1.8 [-2.5, 2.2] | -0.1 [-2.5, 2.2] |
| td_gt | sparse | 9 | 7.4 -> 8.8 | 1.4 [-1.6, 7.1] | 0.7 [-1.6, 2.2] |
| td_gt | crowded | 10 | 8.4 -> 5.3 | -3.1 [-4.8, 2.8] | 0.8 [-3.0, 6.3] |
| td_gt | small (GT vol tertile 1) | 7 | 11.8 -> 7.2 | -4.6 [-6.5, 10.1] | 2.7 [-3.8, 7.6] |
| td_gt | medium (tertile 2) | 6 | 7.4 -> 9.3 | 1.9 [-2.2, 9.1] | 1.5 [-1.1, 5.6] |
| td_gt | large (tertile 3) | 6 | 6.6 -> 3.5 | -3.1 [-14.1, 4.9] | -2.2 [-8.5, 2.3] |

## corr: frozen learned correction (trained on LiDAR-simulated scans; off-distribution for TrueDepth)

| arm | n items / scenes | strict item median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|
| lidclean_gt | 19 / 6 | 11.1 [6.8, 17.9] | -2.2 [-17.8, -0.7] | 9.1 [1.6, 18.3] | -6.1 [-18.3, 4.6] | 0.0 |
| tdclean_gt | 19 / 6 | 10.7 [9.5, 21.6] | -9.5 [-18.2, -5.5] | 10.2 [3.2, 19.8] | -10.2 [-19.8, 0.4] | 0.0 |
| lidar_gt | 19 / 6 | 6.2 [5.5, 9.1] | -5.8 [-9.1, -0.8] | 5.6 [1.4, 9.7] | -5.6 [-9.7, -1.4] | 0.0 |
| td_gt | 19 / 6 | 8.0 [4.6, 18.9] | -5.3 [-16.1, -2.9] | 9.6 [4.3, 20.0] | -5.4 [-18.6, 6.2] | 0.0 |

Paired difference vs lidclean_gt (arm - base; negative = arm better), strict item APE, by split:

| arm | split | n | median base -> arm | delta of medians | mean per-item delta |
|---|---|---|---|---|---|
| tdclean_gt | all | 19 | 11.1 -> 10.7 | -0.4 [-5.6, 4.2] | -0.1 [-1.7, 1.6] |
| tdclean_gt | plate | 15 | 11.5 -> 12.3 | 0.7 [-5.6, 4.2] | -0.1 [-2.2, 2.3] |
| tdclean_gt | bowl | 4 | 9.4 -> 9.1 | -0.3 [-0.3, 0.4] | 0.1 [-0.3, 0.4] |
| tdclean_gt | sparse | 9 | 11.1 -> 9.6 | -1.5 [-1.6, 4.2] | 1.0 [-0.3, 3.8] |
| tdclean_gt | crowded | 10 | 14.8 -> 12.8 | -2.0 [-4.0, 3.9] | -1.0 [-3.2, 0.4] |
| tdclean_gt | small (GT vol tertile 1) | 7 | 18.0 -> 14.5 | -3.6 [-8.8, 6.2] | -3.0 [-5.7, 2.9] |
| tdclean_gt | medium (tertile 2) | 6 | 11.1 -> 9.4 | -1.7 [-11.8, 1.5] | -1.7 [-6.5, 1.0] |
| tdclean_gt | large (tertile 3) | 6 | 4.5 -> 9.1 | 4.6 [-0.6, 20.5] | 5.0 [0.7, 12.4] |
| lidar_gt | all | 19 | 11.1 -> 6.2 | -4.9 [-12.2, 2.3] | -4.4 [-7.6, -1.8] |
| lidar_gt | plate | 15 | 11.5 -> 6.2 | -5.3 [-12.3, 2.3] | -5.2 [-9.2, -2.6] |
| lidar_gt | bowl | 4 | 9.4 -> 9.4 | -0.0 [-4.5, 1.8] | -1.4 [-4.5, 1.8] |
| lidar_gt | sparse | 9 | 11.1 -> 7.3 | -3.7 [-12.4, 2.3] | -3.8 [-12.4, 1.8] |
| lidar_gt | crowded | 10 | 14.8 -> 5.6 | -9.1 [-10.5, -1.5] | -5.0 [-7.6, -2.6] |
| lidar_gt | small (GT vol tertile 1) | 7 | 18.0 -> 5.5 | -12.5 [-33.5, -10.5] | -12.6 [-24.4, -8.2] |
| lidar_gt | medium (tertile 2) | 6 | 11.1 -> 8.8 | -2.3 [-14.3, 7.2] | -1.5 [-9.6, 4.2] |
| lidar_gt | large (tertile 3) | 6 | 4.5 -> 11.0 | 6.5 [-9.0, 12.4] | 2.3 [-4.9, 7.7] |
| td_gt | all | 19 | 11.1 -> 8.0 | -3.1 [-11.2, 8.6] | -1.1 [-5.9, 4.2] |
| td_gt | plate | 15 | 11.5 -> 6.7 | -4.8 [-12.3, 2.9] | -3.3 [-8.5, 1.9] |
| td_gt | bowl | 4 | 9.4 -> 21.4 | 12.0 [3.7, 12.0] | 7.0 [3.7, 10.3] |
| td_gt | sparse | 9 | 11.1 -> 9.7 | -1.4 [-8.1, 3.7] | -2.3 [-7.1, 3.7] |
| td_gt | crowded | 10 | 14.8 -> 6.7 | -8.1 [-11.3, 10.3] | -0.1 [-9.3, 10.3] |
| td_gt | small (GT vol tertile 1) | 7 | 18.0 -> 6.6 | -11.4 [-25.9, -9.8] | -8.7 [-20.1, -2.7] |
| td_gt | medium (tertile 2) | 6 | 11.1 -> 11.4 | 0.3 [-14.4, 18.5] | 0.3 [-9.9, 8.6] |
| td_gt | large (tertile 3) | 6 | 4.5 -> 14.0 | 9.5 [-0.1, 17.7] | 6.3 [0.9, 13.8] |
