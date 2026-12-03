All arms are summarised on the 11 scenes every arm has. Arms in --unpaired (none) use another pose source and are not sensor comparisons.

GT volume tertile cut points: 37.4 / 54.9 mL; crowded = scene number >= 903030. APE %, median [95 % scene-clustered bootstrap CI].

## raw: uncorrected pipeline volume

| arm | n items / scenes | strict item median APE | per-name median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|---|
| lidar_n12_orig_gt | 31 / 11 | 15.1 [14.4, 30.3] | 18.5 [14.4, 30.4] | 9.6 [-8.5, 14.6] | 15.2 [7.7, 35.1] | 7.7 [-19.9, 15.2] | 0.0 |
| lidar_n24_orig_gt | 31 / 11 | 13.5 [10.9, 19.7] | 13.5 [10.9, 20.3] | 10.6 [2.3, 11.9] | 14.4 [5.8, 20.3] | 8.5 [2.4, 16.5] | 0.0 |
| lidar_n48_orig_gt | 31 / 11 | 14.1 [11.3, 25.9] | 14.1 [11.3, 25.9] | 10.3 [-0.9, 13.9] | 9.5 [3.3, 24.9] | 4.3 [-1.8, 19.3] | 0.0 |
| lidar_n96_orig_gt | 31 / 11 | 14.4 [13.3, 33.0] | 14.5 [13.3, 35.4] | 9.9 [-7.7, 13.4] | 19.6 [6.7, 26.2] | 6.7 [-25.9, 19.6] | 0.0 |

Paired difference vs lidar_n24_orig_gt (arm - base; negative = arm better), strict item APE, by split:

| arm | split | n | median base -> arm | delta of medians | mean per-item delta |
|---|---|---|---|---|---|
| lidar_n12_orig_gt | all | 31 | 13.5 -> 15.1 | 1.6 [-2.6, 15.0] | 6.1 [-2.6, 19.9] |
| lidar_n12_orig_gt | plate | 16 | 13.0 -> 14.7 | 1.7 [-6.6, 2.6] | -3.8 [-9.2, 1.1] |
| lidar_n12_orig_gt | bowl | 15 | 16.3 -> 30.3 | 14.0 [-0.4, 65.1] | 16.8 [2.6, 45.9] |
| lidar_n12_orig_gt | crowded | 31 | 13.5 -> 15.1 | 1.6 [-2.6, 15.0] | 6.1 [-2.6, 19.9] |
| lidar_n12_orig_gt | small (GT vol tertile 1) | 11 | 28.3 -> 32.8 | 4.5 [-16.9, 31.6] | 4.9 [-9.3, 26.8] |
| lidar_n12_orig_gt | medium (tertile 2) | 10 | 10.7 -> 14.2 | 3.5 [-5.6, 11.1] | 1.9 [-1.0, 5.6] |
| lidar_n12_orig_gt | large (tertile 3) | 10 | 12.4 -> 15.0 | 2.6 [-4.2, 24.0] | 11.8 [-2.4, 32.0] |
| lidar_n48_orig_gt | all | 31 | 13.5 -> 14.1 | 0.6 [-4.8, 4.5] | -0.4 [-3.8, 3.0] |
| lidar_n48_orig_gt | plate | 16 | 13.0 -> 12.9 | -0.1 [-6.1, 10.0] | 0.1 [-6.2, 6.2] |
| lidar_n48_orig_gt | bowl | 15 | 16.3 -> 14.3 | -1.9 [-4.8, 2.8] | -1.0 [-3.0, 2.2] |
| lidar_n48_orig_gt | crowded | 31 | 13.5 -> 14.1 | 0.6 [-4.8, 4.5] | -0.4 [-3.8, 3.0] |
| lidar_n48_orig_gt | small (GT vol tertile 1) | 11 | 28.3 -> 25.9 | -2.5 [-27.2, 5.6] | -4.8 [-10.2, 0.6] |
| lidar_n48_orig_gt | medium (tertile 2) | 10 | 10.7 -> 10.8 | 0.0 [-2.6, 8.2] | 3.0 [-0.6, 7.9] |
| lidar_n48_orig_gt | large (tertile 3) | 10 | 12.4 -> 13.2 | 0.8 [-7.0, 6.9] | 0.9 [-3.1, 5.5] |
| lidar_n96_orig_gt | all | 31 | 13.5 -> 14.4 | 0.9 [-3.9, 17.7] | 3.9 [-1.1, 12.1] |
| lidar_n96_orig_gt | plate | 16 | 13.0 -> 18.7 | 5.8 [-2.6, 30.9] | 6.5 [-3.1, 22.5] |
| lidar_n96_orig_gt | bowl | 15 | 16.3 -> 14.1 | -2.2 [-5.2, 2.5] | 1.1 [0.0, 1.9] |
| lidar_n96_orig_gt | crowded | 31 | 13.5 -> 14.4 | 0.9 [-3.9, 17.7] | 3.9 [-1.1, 12.1] |
| lidar_n96_orig_gt | small (GT vol tertile 1) | 11 | 28.3 -> 31.0 | 2.6 [-17.1, 5.1] | -1.6 [-5.7, 1.6] |
| lidar_n96_orig_gt | medium (tertile 2) | 10 | 10.7 -> 14.2 | 3.5 [-3.2, 37.5] | 12.2 [0.9, 30.5] |
| lidar_n96_orig_gt | large (tertile 3) | 10 | 12.4 -> 13.1 | 0.6 [-5.4, 7.5] | 1.7 [-1.8, 5.9] |

## corr: frozen learned correction (trained on LiDAR-simulated scans; off-distribution for TrueDepth)

| arm | n items / scenes | strict item median APE | per-name median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|---|
| lidar_n12_orig_gt | 31 / 11 | 28.5 [15.5, 51.6] | 25.1 [15.5, 51.6] | 15.8 [-1.1, 48.3] | 30.3 [10.2, 46.9] | 10.2 [-13.4, 46.4] | 0.0 |
| lidar_n24_orig_gt | 31 / 11 | 8.7 [4.6, 14.9] | 9.2 [4.6, 17.0] | -1.4 [-5.0, 6.9] | 6.0 [1.4, 12.5] | 0.2 [-6.0, 9.5] | 0.0 |
| lidar_n48_orig_gt | 31 / 11 | 16.4 [15.3, 24.9] | 16.4 [15.2, 26.1] | -14.6 [-16.4, -10.8] | 15.4 [2.2, 22.1] | -15.4 [-22.1, -2.2] | 0.0 |
| lidar_n96_orig_gt | 31 / 11 | 13.9 [8.6, 34.6] | 14.7 [9.8, 34.6] | -8.6 [-15.6, -3.5] | 10.1 [2.9, 38.5] | -10.1 [-38.5, 0.8] | 0.0 |

Paired difference vs lidar_n24_orig_gt (arm - base; negative = arm better), strict item APE, by split:

| arm | split | n | median base -> arm | delta of medians | mean per-item delta |
|---|---|---|---|---|---|
| lidar_n12_orig_gt | all | 31 | 8.7 -> 28.5 | 19.8 [5.0, 44.7] | 20.1 [5.8, 34.8] |
| lidar_n12_orig_gt | plate | 16 | 6.4 -> 15.8 | 9.4 [-1.8, 42.7] | 13.6 [-3.1, 33.7] |
| lidar_n12_orig_gt | bowl | 15 | 10.7 -> 48.3 | 37.6 [-2.0, 72.1] | 27.0 [6.5, 47.8] |
| lidar_n12_orig_gt | crowded | 31 | 8.7 -> 28.5 | 19.8 [5.0, 44.7] | 20.1 [5.8, 34.8] |
| lidar_n12_orig_gt | small (GT vol tertile 1) | 11 | 33.0 -> 50.9 | 17.9 [-8.1, 70.7] | 21.7 [0.9, 49.9] |
| lidar_n12_orig_gt | medium (tertile 2) | 10 | 7.2 -> 36.1 | 28.9 [-2.1, 44.4] | 23.6 [-0.4, 38.2] |
| lidar_n12_orig_gt | large (tertile 3) | 10 | 5.1 -> 14.2 | 9.1 [-5.2, 33.3] | 14.7 [-0.2, 34.1] |
| lidar_n48_orig_gt | all | 31 | 8.7 -> 16.4 | 7.8 [4.1, 13.8] | 7.9 [0.5, 16.3] |
| lidar_n48_orig_gt | plate | 16 | 6.4 -> 16.2 | 9.8 [2.7, 19.6] | 14.4 [4.8, 25.2] |
| lidar_n48_orig_gt | bowl | 15 | 10.7 -> 18.1 | 7.4 [-3.0, 11.8] | 1.0 [-10.4, 9.0] |
| lidar_n48_orig_gt | crowded | 31 | 8.7 -> 16.4 | 7.8 [4.1, 13.8] | 7.9 [0.5, 16.3] |
| lidar_n48_orig_gt | small (GT vol tertile 1) | 11 | 33.0 -> 18.1 | -15.0 [-23.8, 9.4] | 0.9 [-15.6, 23.8] |
| lidar_n48_orig_gt | medium (tertile 2) | 10 | 7.2 -> 18.0 | 10.8 [4.4, 15.4] | 10.8 [6.9, 14.6] |
| lidar_n48_orig_gt | large (tertile 3) | 10 | 5.1 -> 15.9 | 10.8 [7.5, 22.9] | 12.8 [8.2, 18.0] |
| lidar_n96_orig_gt | all | 31 | 8.7 -> 13.9 | 5.3 [0.6, 23.9] | 7.3 [-0.1, 17.2] |
| lidar_n96_orig_gt | plate | 16 | 6.4 -> 15.2 | 8.8 [1.9, 30.4] | 15.1 [4.9, 30.4] |
| lidar_n96_orig_gt | bowl | 15 | 10.7 -> 13.9 | 3.2 [-5.7, 7.7] | -1.0 [-11.4, 5.1] |
| lidar_n96_orig_gt | crowded | 31 | 8.7 -> 13.9 | 5.3 [0.6, 23.9] | 7.3 [-0.1, 17.2] |
| lidar_n96_orig_gt | small (GT vol tertile 1) | 11 | 33.0 -> 13.9 | -19.1 [-24.9, 5.3] | -5.2 [-17.4, 5.6] |
| lidar_n96_orig_gt | medium (tertile 2) | 10 | 7.2 -> 20.0 | 12.9 [0.2, 43.1] | 18.1 [4.9, 36.4] |
| lidar_n96_orig_gt | large (tertile 3) | 10 | 5.1 -> 11.0 | 5.9 [2.7, 17.1] | 10.4 [5.0, 18.1] |
