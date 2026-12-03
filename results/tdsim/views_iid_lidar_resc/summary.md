All arms are summarised on the 6 scenes every arm has. Arms in --unpaired (none) use another pose source and are not sensor comparisons.

GT volume tertile cut points: 27.9 / 35.3 mL; crowded = scene number >= 903030. APE %, median [95 % scene-clustered bootstrap CI].

## raw: uncorrected pipeline volume

| arm | n items / scenes | strict item median APE | per-name median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|---|
| lidar_n12_resc_gt | 19 / 6 | 12.6 [5.4, 28.1] | 14.8 [8.4, 28.1] | 3.4 [-1.8, 28.1] | 17.7 [2.1, 27.8] | 12.9 [-7.0, 27.8] | 0.0 |
| lidar_n24_resc_gt | 19 / 6 | 22.4 [5.6, 61.6] | 23.7 [12.7, 63.4] | 16.9 [-8.5, 61.6] | 25.7 [7.7, 54.2] | 11.6 [-29.6, 46.5] | 0.0 |
| lidar_n48_resc_gt | 19 / 6 | 16.0 [2.4, 61.0] | 22.1 [12.0, 70.0] | 11.2 [-12.0, 61.0] | 21.7 [5.6, 66.1] | 6.6 [-37.5, 49.3] | 0.0 |
| lidar_n96_resc_gt | 19 / 6 | 24.2 [6.2, 60.0] | 26.1 [8.5, 67.0] | 9.6 [-7.4, 60.0] | 20.2 [6.8, 66.4] | 6.9 [-36.2, 50.3] | 0.0 |

Paired difference vs lidar_n24_resc_gt (arm - base; negative = arm better), strict item APE, by split:

| arm | split | n | median base -> arm | delta of medians | mean per-item delta |
|---|---|---|---|---|---|
| lidar_n12_resc_gt | all | 19 | 22.4 -> 12.6 | -9.8 [-49.0, 4.2] | -11.2 [-30.1, 3.0] |
| lidar_n12_resc_gt | plate | 10 | 10.6 -> 8.4 | -2.2 [-6.6, 4.2] | -0.9 [-1.3, -0.3] |
| lidar_n12_resc_gt | bowl | 9 | 61.6 -> 20.0 | -41.6 [-52.5, 6.0] | -22.5 [-44.8, 6.0] |
| lidar_n12_resc_gt | crowded | 19 | 22.4 -> 12.6 | -9.8 [-49.0, 4.2] | -11.2 [-30.1, 3.0] |
| lidar_n12_resc_gt | small (GT vol tertile 1) | 7 | 41.6 -> 26.2 | -15.5 [-49.0, 69.6] | -14.0 [-37.3, 51.2] |
| lidar_n12_resc_gt | medium (tertile 2) | 6 | 12.7 -> 7.0 | -5.7 [-63.3, 8.4] | -10.4 [-63.3, 3.7] |
| lidar_n12_resc_gt | large (tertile 3) | 6 | 22.2 -> 13.2 | -8.9 [-60.1, 5.7] | -8.6 [-36.8, 4.7] |
| lidar_n48_resc_gt | all | 19 | 22.4 -> 16.0 | -6.4 [-10.4, 14.6] | 1.9 [-4.0, 9.2] |
| lidar_n48_resc_gt | plate | 10 | 10.6 -> 8.9 | -1.7 [-6.2, 1.2] | -1.7 [-5.0, 1.2] |
| lidar_n48_resc_gt | bowl | 9 | 61.6 -> 61.0 | -0.6 [-9.6, 24.1] | 5.8 [-9.6, 24.1] |
| lidar_n48_resc_gt | crowded | 19 | 22.4 -> 16.0 | -6.4 [-10.4, 14.6] | 1.9 [-4.0, 9.2] |
| lidar_n48_resc_gt | small (GT vol tertile 1) | 7 | 41.6 -> 48.0 | 6.3 [-3.2, 36.8] | 7.6 [-0.9, 26.8] |
| lidar_n48_resc_gt | medium (tertile 2) | 6 | 12.7 -> 9.6 | -3.1 [-11.7, 4.9] | -1.7 [-7.2, 4.9] |
| lidar_n48_resc_gt | large (tertile 3) | 6 | 22.2 -> 13.0 | -9.2 [-10.8, 11.4] | -1.2 [-7.1, 6.8] |
| lidar_n96_resc_gt | all | 19 | 22.4 -> 24.2 | 1.8 [-12.4, 20.8] | 2.6 [-4.7, 10.4] |
| lidar_n96_resc_gt | plate | 10 | 10.6 -> 6.8 | -3.8 [-9.1, 7.3] | -0.9 [-7.0, 1.8] |
| lidar_n96_resc_gt | bowl | 9 | 61.6 -> 60.0 | -1.6 [-12.3, 24.9] | 6.6 [-12.3, 24.9] |
| lidar_n96_resc_gt | crowded | 19 | 22.4 -> 24.2 | 1.8 [-12.4, 20.8] | 2.6 [-4.7, 10.4] |
| lidar_n96_resc_gt | small (GT vol tertile 1) | 7 | 41.6 -> 53.2 | 11.6 [-1.6, 43.0] | 11.2 [1.7, 32.4] |
| lidar_n96_resc_gt | medium (tertile 2) | 6 | 12.7 -> 6.5 | -6.2 [-17.7, 7.3] | -1.7 [-10.3, 2.9] |
| lidar_n96_resc_gt | large (tertile 3) | 6 | 22.2 -> 11.2 | -11.0 [-12.4, 6.8] | -3.1 [-9.2, 3.9] |

## corr: frozen learned correction (trained on LiDAR-simulated scans; off-distribution for TrueDepth)

| arm | n items / scenes | strict item median APE | per-name median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|---|
| lidar_n12_resc_gt | 19 / 6 | 20.6 [11.7, 44.4] | 20.0 [10.8, 50.1] | 14.4 [9.3, 44.4] | 15.0 [7.2, 61.4] | 15.0 [1.3, 61.4] | 0.0 |
| lidar_n24_resc_gt | 19 / 6 | 17.1 [5.8, 41.1] | 22.7 [5.4, 41.1] | -2.2 [-12.3, 29.8] | 13.5 [4.1, 31.2] | -5.1 [-20.6, 23.1] | 0.0 |
| lidar_n48_resc_gt | 19 / 6 | 18.0 [8.5, 41.2] | 27.5 [8.5, 41.2] | -10.7 [-26.4, 28.6] | 24.3 [7.6, 54.0] | -16.4 [-45.9, 23.7] | 0.0 |
| lidar_n96_resc_gt | 19 / 6 | 19.0 [6.5, 41.4] | 22.3 [6.5, 51.1] | -4.5 [-22.3, 32.0] | 20.0 [6.0, 60.8] | -10.7 [-49.3, 26.7] | 0.0 |

Paired difference vs lidar_n24_resc_gt (arm - base; negative = arm better), strict item APE, by split:

| arm | split | n | median base -> arm | delta of medians | mean per-item delta |
|---|---|---|---|---|---|
| lidar_n12_resc_gt | all | 19 | 17.1 -> 20.6 | 3.5 [-9.8, 14.3] | 7.0 [-5.3, 29.4] |
| lidar_n12_resc_gt | plate | 10 | 11.0 -> 14.4 | 3.5 [1.4, 6.6] | 0.2 [-4.4, 4.2] |
| lidar_n12_resc_gt | bowl | 9 | 41.1 -> 39.0 | -2.1 [-7.4, 60.7] | 14.7 [-11.1, 60.7] |
| lidar_n12_resc_gt | crowded | 19 | 17.1 -> 20.6 | 3.5 [-9.8, 14.3] | 7.0 [-5.3, 29.4] |
| lidar_n12_resc_gt | small (GT vol tertile 1) | 7 | 42.5 -> 21.6 | -20.9 [-21.8, 112.2] | 7.8 [-16.5, 85.6] |
| lidar_n12_resc_gt | medium (tertile 2) | 6 | 12.5 -> 14.4 | 1.9 [-8.7, 20.0] | 1.2 [-8.7, 20.0] |
| lidar_n12_resc_gt | large (tertile 3) | 6 | 12.7 -> 20.0 | 7.3 [-9.8, 44.0] | 12.0 [-3.2, 25.8] |
| lidar_n48_resc_gt | all | 19 | 17.1 -> 18.0 | 0.9 [-8.1, 7.4] | 2.3 [1.0, 3.9] |
| lidar_n48_resc_gt | plate | 10 | 11.0 -> 14.2 | 3.2 [0.4, 7.4] | 1.9 [0.2, 3.4] |
| lidar_n48_resc_gt | bowl | 9 | 41.1 -> 41.2 | 0.1 [-1.0, 5.4] | 2.8 [0.9, 5.4] |
| lidar_n48_resc_gt | crowded | 19 | 17.1 -> 18.0 | 0.9 [-8.1, 7.4] | 2.3 [1.0, 3.9] |
| lidar_n48_resc_gt | small (GT vol tertile 1) | 7 | 42.5 -> 41.2 | -1.3 [-27.3, 1.1] | -2.8 [-20.2, 1.4] |
| lidar_n48_resc_gt | medium (tertile 2) | 6 | 12.5 -> 16.4 | 3.9 [-4.8, 5.2] | 0.2 [-4.8, 4.0] |
| lidar_n48_resc_gt | large (tertile 3) | 6 | 12.7 -> 20.2 | 7.5 [0.4, 36.8] | 10.3 [3.0, 24.2] |
| lidar_n96_resc_gt | all | 19 | 17.1 -> 19.0 | 1.9 [-5.3, 8.1] | 3.2 [-0.4, 8.0] |
| lidar_n96_resc_gt | plate | 10 | 11.0 -> 11.2 | 0.2 [-0.6, 5.4] | -0.3 [-1.6, 2.0] |
| lidar_n96_resc_gt | bowl | 9 | 41.1 -> 41.4 | 0.4 [-1.6, 21.9] | 7.0 [0.1, 17.4] |
| lidar_n96_resc_gt | crowded | 19 | 17.1 -> 19.0 | 1.9 [-5.3, 8.1] | 3.2 [-0.4, 8.0] |
| lidar_n96_resc_gt | small (GT vol tertile 1) | 7 | 42.5 -> 41.4 | -1.1 [-5.5, 8.1] | 2.7 [-4.3, 5.7] |
| lidar_n96_resc_gt | medium (tertile 2) | 6 | 12.5 -> 15.1 | 2.5 [-10.8, 5.9] | -1.3 [-6.2, 2.2] |
| lidar_n96_resc_gt | large (tertile 3) | 6 | 12.7 -> 16.7 | 4.0 [-1.6, 40.2] | 8.2 [0.1, 25.5] |
