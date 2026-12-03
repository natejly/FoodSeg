All arms are summarised on the 6 scenes every arm has. Arms in --unpaired (none) use another pose source and are not sensor comparisons.

GT volume tertile cut points: 27.9 / 35.3 mL; crowded = scene number >= 903030. APE %, median [95 % scene-clustered bootstrap CI].

## raw: uncorrected pipeline volume

| arm | n items / scenes | strict item median APE | per-name median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|---|
| lidar_n12_orig_gt | 19 / 6 | 36.8 [15.2, 96.5] | 37.1 [27.1, 86.3] | 3.5 [-83.0, 27.1] | 32.3 [9.9, 66.3] | -13.1 [-66.3, 19.8] | 10.5 |
| lidar_n24_orig_gt | 19 / 6 | 27.3 [16.3, 43.7] | 33.5 [15.3, 43.7] | -16.9 [-43.7, 26.7] | 35.2 [20.9, 70.7] | -21.7 [-47.9, 57.2] | 0.0 |
| lidar_n48_orig_gt | 19 / 6 | 38.9 [15.0, 69.9] | 48.3 [14.9, 60.7] | -18.0 [-64.8, 5.2] | 41.5 [21.6, 68.9] | -25.2 [-68.9, 37.9] | 0.0 |
| lidar_n96_orig_gt | 19 / 6 | 57.9 [14.9, 72.3] | 61.1 [17.4, 72.3] | -49.1 [-72.2, 6.9] | 54.9 [22.5, 71.2] | -41.5 [-71.2, 35.9] | 0.0 |

Paired difference vs lidar_n24_orig_gt (arm - base; negative = arm better), strict item APE, by split:

| arm | split | n | median base -> arm | delta of medians | mean per-item delta |
|---|---|---|---|---|---|
| lidar_n12_orig_gt | all | 19 | 27.3 -> 36.8 | 9.4 [-1.4, 52.8] | 6.1 [-16.4, 25.7] |
| lidar_n12_orig_gt | plate | 10 | 17.5 -> 21.4 | 3.8 [-3.1, 10.2] | -0.5 [-2.3, 0.6] |
| lidar_n12_orig_gt | bowl | 9 | 43.7 -> 83.0 | 39.4 [-42.9, 51.1] | 13.4 [-42.9, 40.7] |
| lidar_n12_orig_gt | crowded | 19 | 27.3 -> 36.8 | 9.4 [-1.4, 52.8] | 6.1 [-16.4, 25.7] |
| lidar_n12_orig_gt | small (GT vol tertile 1) | 7 | 38.0 -> 96.5 | 58.5 [-1.2, 70.2] | 33.7 [0.9, 46.8] |
| lidar_n12_orig_gt | medium (tertile 2) | 6 | 17.5 -> 24.3 | 6.8 [-6.9, 16.0] | 1.1 [-2.7, 5.3] |
| lidar_n12_orig_gt | large (tertile 3) | 6 | 28.1 -> 27.3 | -0.8 [-33.0, 10.2] | -21.1 [-36.2, -1.8] |
| lidar_n48_orig_gt | all | 19 | 27.3 -> 38.9 | 11.6 [-9.4, 31.8] | 3.4 [-13.8, 17.7] |
| lidar_n48_orig_gt | plate | 10 | 17.5 -> 16.8 | -0.7 [-4.3, 2.2] | -0.6 [-2.4, 0.5] |
| lidar_n48_orig_gt | bowl | 9 | 43.7 -> 69.9 | 26.2 [-43.7, 39.8] | 7.9 [-43.7, 39.8] |
| lidar_n48_orig_gt | crowded | 19 | 27.3 -> 38.9 | 11.6 [-9.4, 31.8] | 3.4 [-13.8, 17.7] |
| lidar_n48_orig_gt | small (GT vol tertile 1) | 7 | 38.0 -> 57.7 | 19.7 [-1.2, 48.8] | 17.9 [-0.1, 36.3] |
| lidar_n48_orig_gt | medium (tertile 2) | 6 | 17.5 -> 16.8 | -0.7 [-2.6, 2.5] | -0.3 [-1.4, 2.5] |
| lidar_n48_orig_gt | large (tertile 3) | 6 | 28.1 -> 25.7 | -2.4 [-12.6, 30.8] | -9.8 [-32.5, 17.7] |
| lidar_n96_orig_gt | all | 19 | 27.3 -> 57.9 | 30.6 [-2.0, 43.1] | 9.2 [-11.3, 26.0] |
| lidar_n96_orig_gt | plate | 10 | 17.5 -> 25.0 | 7.5 [-1.4, 43.4] | 10.9 [2.2, 31.2] |
| lidar_n96_orig_gt | bowl | 9 | 43.7 -> 72.0 | 28.4 [-51.0, 41.1] | 7.4 [-51.0, 41.1] |
| lidar_n96_orig_gt | crowded | 19 | 27.3 -> 57.9 | 30.6 [-2.0, 43.1] | 9.2 [-11.3, 26.0] |
| lidar_n96_orig_gt | small (GT vol tertile 1) | 7 | 38.0 -> 61.0 | 23.0 [2.8, 49.3] | 19.8 [3.1, 37.7] |
| lidar_n96_orig_gt | medium (tertile 2) | 6 | 17.5 -> 47.4 | 29.8 [-1.9, 54.1] | 12.5 [2.3, 32.4] |
| lidar_n96_orig_gt | large (tertile 3) | 6 | 28.1 -> 42.8 | 14.6 [-13.5, 33.0] | -6.3 [-34.4, 25.8] |

## corr: frozen learned correction (trained on LiDAR-simulated scans; off-distribution for TrueDepth)

| arm | n items / scenes | strict item median APE | per-name median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|---|
| lidar_n12_orig_gt | 19 / 6 | 54.7 [20.7, 88.3] | 52.1 [10.8, 90.0] | 8.4 [-61.2, 58.6] | 19.4 [8.0, 86.0] | 8.0 [-53.1, 52.4] | 10.5 |
| lidar_n24_orig_gt | 19 / 6 | 21.4 [9.0, 36.2] | 22.3 [9.0, 36.2] | -12.4 [-30.1, 18.4] | 37.5 [8.2, 93.2] | -3.0 [-39.4, 91.3] | 0.0 |
| lidar_n48_orig_gt | 19 / 6 | 38.1 [6.4, 59.8] | 35.5 [6.4, 65.4] | -33.0 [-58.5, -0.6] | 42.6 [15.4, 61.6] | -32.3 [-61.6, 25.8] | 0.0 |
| lidar_n96_orig_gt | 19 / 6 | 64.0 [11.6, 70.4] | 65.0 [8.1, 66.0] | -54.9 [-70.4, 1.6] | 49.6 [16.3, 74.2] | -49.4 [-74.2, 16.4] | 0.0 |

Paired difference vs lidar_n24_orig_gt (arm - base; negative = arm better), strict item APE, by split:

| arm | split | n | median base -> arm | delta of medians | mean per-item delta |
|---|---|---|---|---|---|
| lidar_n12_orig_gt | all | 19 | 21.4 -> 54.7 | 33.2 [4.8, 61.7] | 11.2 [-30.5, 36.9] |
| lidar_n12_orig_gt | plate | 10 | 10.7 -> 27.1 | 16.4 [-12.6, 23.7] | 7.1 [-14.5, 21.3] |
| lidar_n12_orig_gt | bowl | 9 | 35.2 -> 90.0 | 54.8 [-93.8, 54.8] | 15.8 [-93.8, 50.7] |
| lidar_n12_orig_gt | crowded | 19 | 21.4 -> 54.7 | 33.2 [4.8, 61.7] | 11.2 [-30.5, 36.9] |
| lidar_n12_orig_gt | small (GT vol tertile 1) | 7 | 25.0 -> 90.0 | 65.0 [4.8, 65.2] | 46.6 [17.9, 57.2] |
| lidar_n12_orig_gt | medium (tertile 2) | 6 | 14.8 -> 38.9 | 24.2 [-19.6, 31.4] | 8.2 [-15.5, 26.7] |
| lidar_n12_orig_gt | large (tertile 3) | 6 | 20.8 -> 41.3 | 20.5 [-12.6, 44.1] | -27.0 [-71.1, 23.0] |
| lidar_n48_orig_gt | all | 19 | 21.4 -> 38.1 | 16.6 [-2.6, 34.8] | -1.8 [-42.3, 19.9] |
| lidar_n48_orig_gt | plate | 10 | 10.7 -> 24.6 | 13.9 [-2.5, 16.1] | 4.8 [-1.0, 10.4] |
| lidar_n48_orig_gt | bowl | 9 | 35.2 -> 59.8 | 24.6 [-112.8, 39.7] | -9.1 [-112.8, 30.4] |
| lidar_n48_orig_gt | crowded | 19 | 21.4 -> 38.1 | 16.6 [-2.6, 34.8] | -1.8 [-42.3, 19.9] |
| lidar_n48_orig_gt | small (GT vol tertile 1) | 7 | 25.0 -> 56.2 | 31.2 [-49.6, 34.8] | 12.5 [-36.9, 31.2] |
| lidar_n48_orig_gt | medium (tertile 2) | 6 | 14.8 -> 33.8 | 19.0 [-2.5, 19.4] | 7.7 [-2.5, 16.5] |
| lidar_n48_orig_gt | large (tertile 3) | 6 | 20.8 -> 33.3 | 12.5 [-18.6, 41.4] | -27.9 [-82.4, 25.6] |
| lidar_n96_orig_gt | all | 19 | 21.4 -> 64.0 | 42.5 [2.1, 45.6] | 3.8 [-46.9, 29.7] |
| lidar_n96_orig_gt | plate | 10 | 10.7 -> 28.9 | 18.2 [-0.8, 45.8] | 15.8 [1.2, 36.9] |
| lidar_n96_orig_gt | bowl | 9 | 35.2 -> 67.1 | 31.9 [-145.6, 39.8] | -9.5 [-145.6, 32.9] |
| lidar_n96_orig_gt | crowded | 19 | 21.4 -> 64.0 | 42.5 [2.1, 45.6] | 3.8 [-46.9, 29.7] |
| lidar_n96_orig_gt | small (GT vol tertile 1) | 7 | 25.0 -> 64.0 | 39.0 [-18.6, 40.7] | 19.2 [-11.9, 33.1] |
| lidar_n96_orig_gt | medium (tertile 2) | 6 | 14.8 -> 51.5 | 36.7 [6.0, 57.0] | 20.5 [6.4, 40.8] |
| lidar_n96_orig_gt | large (tertile 3) | 6 | 20.8 -> 47.6 | 26.8 [-17.9, 59.4] | -30.8 [-103.4, 41.5] |
