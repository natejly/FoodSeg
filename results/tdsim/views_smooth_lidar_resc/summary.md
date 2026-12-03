All arms are summarised on the 11 scenes every arm has. Arms in --unpaired (none) use another pose source and are not sensor comparisons.

GT volume tertile cut points: 37.4 / 54.9 mL; crowded = scene number >= 903030. APE %, median [95 % scene-clustered bootstrap CI].

## raw: uncorrected pipeline volume

| arm | n items / scenes | strict item median APE | per-name median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|---|
| lidar_n12_resc_gt | 31 / 11 | 21.4 [16.1, 26.8] | 21.4 [16.1, 26.8] | 20.2 [10.3, 26.7] | 24.8 [15.9, 29.4] | 16.3 [9.3, 29.4] | 0.0 |
| lidar_n24_resc_gt | 31 / 11 | 21.8 [16.6, 34.5] | 22.4 [16.2, 34.6] | 20.7 [12.7, 34.4] | 23.7 [9.4, 33.9] | 23.7 [9.4, 33.9] | 0.0 |
| lidar_n48_resc_gt | 31 / 11 | 25.0 [14.6, 39.4] | 25.8 [18.0, 39.4] | 22.5 [13.1, 38.4] | 25.2 [10.5, 36.8] | 24.7 [9.5, 36.8] | 0.0 |
| lidar_n96_resc_gt | 31 / 11 | 19.6 [11.8, 40.8] | 19.6 [10.4, 41.5] | 18.7 [6.1, 35.8] | 24.8 [9.1, 32.4] | 24.7 [1.3, 32.4] | 0.0 |

Paired difference vs lidar_n24_resc_gt (arm - base; negative = arm better), strict item APE, by split:

| arm | split | n | median base -> arm | delta of medians | mean per-item delta |
|---|---|---|---|---|---|
| lidar_n12_resc_gt | all | 31 | 21.8 -> 21.4 | -0.4 [-8.8, 3.3] | -1.3 [-4.0, 1.3] |
| lidar_n12_resc_gt | plate | 16 | 16.6 -> 15.3 | -1.3 [-6.7, 8.2] | -1.2 [-5.2, 3.5] |
| lidar_n12_resc_gt | bowl | 15 | 29.8 -> 26.5 | -3.4 [-9.5, 3.3] | -1.4 [-4.5, 0.5] |
| lidar_n12_resc_gt | crowded | 31 | 21.8 -> 21.4 | -0.4 [-8.8, 3.3] | -1.3 [-4.0, 1.3] |
| lidar_n12_resc_gt | small (GT vol tertile 1) | 11 | 47.7 -> 40.2 | -7.5 [-11.1, 9.8] | -1.4 [-5.4, 3.3] |
| lidar_n12_resc_gt | medium (tertile 2) | 10 | 17.0 -> 11.2 | -5.9 [-6.7, 1.7] | -2.7 [-5.6, -0.2] |
| lidar_n12_resc_gt | large (tertile 3) | 10 | 17.5 -> 18.0 | 0.5 [-4.6, 9.8] | 0.2 [-3.0, 3.6] |
| lidar_n48_resc_gt | all | 31 | 21.8 -> 25.0 | 3.1 [-5.4, 12.2] | 4.8 [0.8, 10.1] |
| lidar_n48_resc_gt | plate | 16 | 16.6 -> 23.2 | 6.6 [-0.8, 25.8] | 4.8 [0.2, 11.5] |
| lidar_n48_resc_gt | bowl | 15 | 29.8 -> 29.2 | -0.6 [-7.3, 8.6] | 4.8 [-0.9, 14.7] |
| lidar_n48_resc_gt | crowded | 31 | 21.8 -> 25.0 | 3.1 [-5.4, 12.2] | 4.8 [0.8, 10.1] |
| lidar_n48_resc_gt | small (GT vol tertile 1) | 11 | 47.7 -> 45.9 | -1.9 [-9.3, 14.7] | 8.2 [-0.5, 20.1] |
| lidar_n48_resc_gt | medium (tertile 2) | 10 | 17.0 -> 14.4 | -2.6 [-8.2, 5.9] | -1.9 [-5.3, 0.3] |
| lidar_n48_resc_gt | large (tertile 3) | 10 | 17.5 -> 16.8 | -0.6 [-2.3, 14.6] | 7.8 [0.4, 19.1] |
| lidar_n96_resc_gt | all | 31 | 21.8 -> 19.6 | -2.2 [-14.8, 12.4] | 3.1 [-5.5, 10.8] |
| lidar_n96_resc_gt | plate | 16 | 16.6 -> 14.4 | -2.2 [-16.9, 13.3] | -0.5 [-15.1, 11.3] |
| lidar_n96_resc_gt | bowl | 15 | 29.8 -> 34.2 | 4.4 [-6.1, 12.4] | 7.0 [1.0, 16.6] |
| lidar_n96_resc_gt | crowded | 31 | 21.8 -> 19.6 | -2.2 [-14.8, 12.4] | 3.1 [-5.5, 10.8] |
| lidar_n96_resc_gt | small (GT vol tertile 1) | 11 | 47.7 -> 42.2 | -5.5 [-15.9, 14.3] | 5.9 [-9.3, 18.4] |
| lidar_n96_resc_gt | medium (tertile 2) | 10 | 17.0 -> 17.8 | 0.7 [-6.6, 4.5] | -0.8 [-3.6, 1.5] |
| lidar_n96_resc_gt | large (tertile 3) | 10 | 17.5 -> 12.1 | -5.3 [-18.2, 5.6] | 4.0 [-9.0, 19.4] |

## corr: frozen learned correction (trained on LiDAR-simulated scans; off-distribution for TrueDepth)

| arm | n items / scenes | strict item median APE | per-name median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|---|
| lidar_n12_resc_gt | 31 / 11 | 16.4 [13.6, 26.1] | 18.1 [13.6, 26.1] | 15.5 [11.4, 25.2] | 15.8 [10.9, 23.3] | 15.8 [5.3, 23.3] | 0.0 |
| lidar_n24_resc_gt | 31 / 11 | 13.4 [7.4, 22.3] | 13.4 [7.4, 24.5] | 6.0 [0.7, 11.5] | 9.6 [3.6, 11.9] | 5.9 [-1.9, 9.8] | 0.0 |
| lidar_n48_resc_gt | 31 / 11 | 15.0 [8.2, 23.4] | 15.5 [6.7, 23.8] | 0.8 [-11.0, 16.4] | 6.2 [1.9, 12.2] | 1.7 [-9.8, 6.2] | 0.0 |
| lidar_n96_resc_gt | 31 / 11 | 14.0 [9.9, 20.8] | 14.8 [9.9, 21.9] | 0.3 [-9.6, 11.5] | 8.2 [4.1, 12.7] | 2.1 [-11.5, 8.2] | 0.0 |

Paired difference vs lidar_n24_resc_gt (arm - base; negative = arm better), strict item APE, by split:

| arm | split | n | median base -> arm | delta of medians | mean per-item delta |
|---|---|---|---|---|---|
| lidar_n12_resc_gt | all | 31 | 13.4 -> 16.4 | 3.1 [-5.5, 14.3] | 7.8 [3.2, 13.1] |
| lidar_n12_resc_gt | plate | 16 | 11.2 -> 14.6 | 3.4 [-4.0, 19.1] | 9.2 [3.3, 16.0] |
| lidar_n12_resc_gt | bowl | 15 | 22.3 -> 21.7 | -0.6 [-5.9, 11.3] | 6.4 [-0.2, 14.4] |
| lidar_n12_resc_gt | crowded | 31 | 13.4 -> 16.4 | 3.1 [-5.5, 14.3] | 7.8 [3.2, 13.1] |
| lidar_n12_resc_gt | small (GT vol tertile 1) | 11 | 34.0 -> 57.7 | 23.7 [7.5, 26.5] | 12.7 [4.2, 24.2] |
| lidar_n12_resc_gt | medium (tertile 2) | 10 | 4.3 -> 14.6 | 10.2 [4.9, 17.7] | 12.2 [7.8, 16.6] |
| lidar_n12_resc_gt | large (tertile 3) | 10 | 11.6 -> 11.9 | 0.3 [-12.0, 12.6] | -1.9 [-9.1, 5.9] |
| lidar_n48_resc_gt | all | 31 | 13.4 -> 15.0 | 1.6 [-5.4, 7.3] | 1.5 [-1.1, 4.9] |
| lidar_n48_resc_gt | plate | 16 | 11.2 -> 11.0 | -0.2 [-7.1, 4.8] | 0.2 [-2.7, 4.3] |
| lidar_n48_resc_gt | bowl | 15 | 22.3 -> 18.5 | -3.8 [-8.2, 8.3] | 2.8 [-0.2, 9.7] |
| lidar_n48_resc_gt | crowded | 31 | 13.4 -> 15.0 | 1.6 [-5.4, 7.3] | 1.5 [-1.1, 4.9] |
| lidar_n48_resc_gt | small (GT vol tertile 1) | 11 | 34.0 -> 28.3 | -5.7 [-9.6, 16.9] | -1.3 [-6.8, 4.6] |
| lidar_n48_resc_gt | medium (tertile 2) | 10 | 4.3 -> 7.5 | 3.2 [-2.5, 11.7] | 1.2 [-1.9, 5.6] |
| lidar_n48_resc_gt | large (tertile 3) | 10 | 11.6 -> 15.1 | 3.5 [-6.4, 14.3] | 4.7 [-0.1, 9.0] |
| lidar_n96_resc_gt | all | 31 | 13.4 -> 14.0 | 0.7 [-6.5, 4.7] | 0.3 [-2.6, 4.0] |
| lidar_n96_resc_gt | plate | 16 | 11.2 -> 11.8 | 0.7 [-1.4, 6.1] | 2.0 [-0.8, 5.6] |
| lidar_n96_resc_gt | bowl | 15 | 22.3 -> 18.0 | -4.3 [-8.3, -1.4] | -1.5 [-6.1, 5.1] |
| lidar_n96_resc_gt | crowded | 31 | 13.4 -> 14.0 | 0.7 [-6.5, 4.7] | 0.3 [-2.6, 4.0] |
| lidar_n96_resc_gt | small (GT vol tertile 1) | 11 | 34.0 -> 28.9 | -5.1 [-21.8, 14.9] | -5.5 [-12.7, 2.6] |
| lidar_n96_resc_gt | medium (tertile 2) | 10 | 4.3 -> 8.2 | 3.9 [-0.6, 8.9] | 2.8 [-1.1, 10.0] |
| lidar_n96_resc_gt | large (tertile 3) | 10 | 11.6 -> 14.2 | 2.5 [-1.2, 7.1] | 4.3 [0.9, 7.5] |
