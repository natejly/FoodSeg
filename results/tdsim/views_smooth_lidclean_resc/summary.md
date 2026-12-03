All arms are summarised on the 11 scenes every arm has. Arms in --unpaired (none) use another pose source and are not sensor comparisons.

GT volume tertile cut points: 37.4 / 54.9 mL; crowded = scene number >= 903030. APE %, median [95 % scene-clustered bootstrap CI].

## raw: uncorrected pipeline volume

| arm | n items / scenes | strict item median APE | per-name median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|---|
| lidclean_n12_resc_gt | 31 / 11 | 12.4 [5.8, 24.8] | 14.4 [6.2, 24.8] | 6.1 [2.8, 17.4] | 8.7 [7.4, 26.6] | 8.1 [-3.9, 26.6] | 0.0 |
| lidclean_n24_resc_gt | 31 / 11 | 16.7 [9.8, 26.8] | 16.7 [9.8, 27.7] | 13.8 [-0.4, 25.7] | 12.1 [6.7, 33.3] | 9.1 [1.3, 33.3] | 0.0 |
| lidclean_n48_resc_gt | 31 / 11 | 23.9 [13.2, 38.2] | 25.0 [12.8, 42.1] | 16.6 [4.9, 32.4] | 14.0 [9.7, 40.2] | 12.7 [5.8, 38.3] | 0.0 |
| lidclean_n96_resc_gt | 31 / 11 | 21.2 [10.4, 41.1] | 24.5 [10.4, 43.9] | 18.2 [5.8, 33.7] | 14.3 [7.5, 42.0] | 11.5 [7.4, 42.0] | 0.0 |

Paired difference vs lidclean_n24_resc_gt (arm - base; negative = arm better), strict item APE, by split:

| arm | split | n | median base -> arm | delta of medians | mean per-item delta |
|---|---|---|---|---|---|
| lidclean_n12_resc_gt | all | 31 | 16.7 -> 12.4 | -4.3 [-13.4, 4.1] | -4.1 [-8.0, -0.0] |
| lidclean_n12_resc_gt | plate | 16 | 10.3 -> 11.0 | 0.7 [-14.4, 3.4] | -3.1 [-7.6, 1.2] |
| lidclean_n12_resc_gt | bowl | 15 | 25.7 -> 15.8 | -9.9 [-13.6, -0.7] | -5.1 [-11.0, 1.6] |
| lidclean_n12_resc_gt | crowded | 31 | 16.7 -> 12.4 | -4.3 [-13.4, 4.1] | -4.1 [-8.0, -0.0] |
| lidclean_n12_resc_gt | small (GT vol tertile 1) | 11 | 40.7 -> 29.2 | -11.5 [-26.3, 1.5] | -5.6 [-16.1, 1.5] |
| lidclean_n12_resc_gt | medium (tertile 2) | 10 | 14.5 -> 3.3 | -11.3 [-15.4, 0.7] | -5.7 [-10.3, -0.9] |
| lidclean_n12_resc_gt | large (tertile 3) | 10 | 9.2 -> 11.0 | 1.8 [-3.4, 9.2] | -0.7 [-3.8, 3.3] |
| lidclean_n48_resc_gt | all | 31 | 16.7 -> 23.9 | 7.2 [-1.4, 16.5] | 5.3 [0.6, 11.1] |
| lidclean_n48_resc_gt | plate | 16 | 10.3 -> 20.5 | 10.3 [-5.7, 22.0] | 5.7 [-1.1, 14.0] |
| lidclean_n48_resc_gt | bowl | 15 | 25.7 -> 32.4 | 6.7 [-3.9, 14.5] | 4.9 [-0.7, 13.9] |
| lidclean_n48_resc_gt | crowded | 31 | 16.7 -> 23.9 | 7.2 [-1.4, 16.5] | 5.3 [0.6, 11.1] |
| lidclean_n48_resc_gt | small (GT vol tertile 1) | 11 | 40.7 -> 42.1 | 1.4 [-6.9, 27.6] | 6.8 [0.9, 13.2] |
| lidclean_n48_resc_gt | medium (tertile 2) | 10 | 14.5 -> 11.3 | -3.3 [-4.4, 3.0] | -0.1 [-2.2, 2.4] |
| lidclean_n48_resc_gt | large (tertile 3) | 10 | 9.2 -> 13.3 | 4.1 [-5.4, 24.6] | 9.1 [-1.0, 19.9] |
| lidclean_n96_resc_gt | all | 31 | 16.7 -> 21.2 | 4.6 [-0.3, 17.6] | 5.8 [1.3, 11.8] |
| lidclean_n96_resc_gt | plate | 16 | 10.3 -> 17.2 | 6.9 [-4.7, 22.1] | 5.0 [0.1, 12.8] |
| lidclean_n96_resc_gt | bowl | 15 | 25.7 -> 33.7 | 8.0 [-1.0, 17.2] | 6.8 [0.9, 17.1] |
| lidclean_n96_resc_gt | crowded | 31 | 16.7 -> 21.2 | 4.6 [-0.3, 17.6] | 5.8 [1.3, 11.8] |
| lidclean_n96_resc_gt | small (GT vol tertile 1) | 11 | 40.7 -> 43.9 | 3.2 [-5.1, 27.7] | 6.5 [1.2, 12.9] |
| lidclean_n96_resc_gt | medium (tertile 2) | 10 | 14.5 -> 12.9 | -1.7 [-6.2, 3.7] | 1.0 [-0.6, 3.1] |
| lidclean_n96_resc_gt | large (tertile 3) | 10 | 9.2 -> 10.7 | 1.5 [-4.7, 25.1] | 9.9 [-0.9, 22.4] |

## corr: frozen learned correction (trained on LiDAR-simulated scans; off-distribution for TrueDepth)

| arm | n items / scenes | strict item median APE | per-name median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|---|
| lidclean_n12_resc_gt | 31 / 11 | 23.0 [9.6, 43.7] | 17.3 [9.2, 34.1] | 17.3 [3.9, 43.7] | 15.7 [5.0, 37.8] | 15.7 [-1.9, 37.8] | 0.0 |
| lidclean_n24_resc_gt | 31 / 11 | 13.2 [11.6, 21.8] | 13.2 [11.6, 27.1] | 0.3 [-7.3, 10.9] | 9.5 [1.0, 16.5] | -1.0 [-9.7, 7.9] | 0.0 |
| lidclean_n48_resc_gt | 31 / 11 | 16.0 [8.9, 28.3] | 18.9 [8.9, 28.6] | -8.1 [-16.0, 3.4] | 8.9 [2.7, 13.7] | -8.2 [-13.7, -0.7] | 0.0 |
| lidclean_n96_resc_gt | 31 / 11 | 12.5 [8.6, 21.9] | 10.5 [8.3, 27.1] | -4.4 [-12.5, 0.9] | 6.9 [4.6, 14.9] | -5.3 [-14.9, -0.0] | 0.0 |

Paired difference vs lidclean_n24_resc_gt (arm - base; negative = arm better), strict item APE, by split:

| arm | split | n | median base -> arm | delta of medians | mean per-item delta |
|---|---|---|---|---|---|
| lidclean_n12_resc_gt | all | 31 | 13.2 -> 23.0 | 9.8 [-7.6, 30.7] | 12.2 [-0.5, 23.1] |
| lidclean_n12_resc_gt | plate | 16 | 13.5 -> 10.7 | -2.8 [-14.8, 17.2] | 1.9 [-9.1, 16.0] |
| lidclean_n12_resc_gt | bowl | 15 | 11.7 -> 42.9 | 31.2 [2.8, 45.4] | 23.2 [4.8, 32.6] |
| lidclean_n12_resc_gt | crowded | 31 | 13.2 -> 23.0 | 9.8 [-7.6, 30.7] | 12.2 [-0.5, 23.1] |
| lidclean_n12_resc_gt | small (GT vol tertile 1) | 11 | 37.3 -> 42.9 | 5.6 [-20.5, 51.4] | 19.0 [0.4, 32.6] |
| lidclean_n12_resc_gt | medium (tertile 2) | 10 | 10.9 -> 9.5 | -1.4 [-8.3, 48.0] | 16.4 [-5.9, 35.9] |
| lidclean_n12_resc_gt | large (tertile 3) | 10 | 14.5 -> 13.2 | -1.3 [-18.3, 15.2] | 0.5 [-9.0, 11.7] |
| lidclean_n48_resc_gt | all | 31 | 13.2 -> 16.0 | 2.8 [-3.0, 8.8] | 1.7 [-2.7, 6.9] |
| lidclean_n48_resc_gt | plate | 16 | 13.5 -> 18.3 | 4.8 [-5.0, 17.7] | 4.1 [-4.4, 12.5] |
| lidclean_n48_resc_gt | bowl | 15 | 11.7 -> 14.5 | 2.8 [-7.8, 9.8] | -0.9 [-1.7, 0.4] |
| lidclean_n48_resc_gt | crowded | 31 | 13.2 -> 16.0 | 2.8 [-3.0, 8.8] | 1.7 [-2.7, 6.9] |
| lidclean_n48_resc_gt | small (GT vol tertile 1) | 11 | 37.3 -> 28.6 | -8.7 [-19.2, 16.7] | -1.2 [-8.0, 8.5] |
| lidclean_n48_resc_gt | medium (tertile 2) | 10 | 10.9 -> 11.5 | 0.6 [-4.9, 6.8] | 0.8 [-1.8, 3.3] |
| lidclean_n48_resc_gt | large (tertile 3) | 10 | 14.5 -> 20.8 | 6.3 [-6.0, 14.1] | 5.8 [-0.9, 11.7] |
| lidclean_n96_resc_gt | all | 31 | 13.2 -> 12.5 | -0.8 [-4.9, 5.9] | 0.3 [-4.4, 6.6] |
| lidclean_n96_resc_gt | plate | 16 | 13.5 -> 10.7 | -2.8 [-8.2, 24.2] | 2.3 [-6.5, 13.6] |
| lidclean_n96_resc_gt | bowl | 15 | 11.7 -> 14.4 | 2.8 [-10.4, 8.7] | -1.8 [-4.8, -0.2] |
| lidclean_n96_resc_gt | crowded | 31 | 13.2 -> 12.5 | -0.8 [-4.9, 5.9] | 0.3 [-4.4, 6.6] |
| lidclean_n96_resc_gt | small (GT vol tertile 1) | 11 | 37.3 -> 32.8 | -4.5 [-14.6, 3.0] | -2.5 [-8.6, 5.9] |
| lidclean_n96_resc_gt | medium (tertile 2) | 10 | 10.9 -> 7.2 | -3.8 [-7.8, 7.0] | -1.2 [-5.3, 1.8] |
| lidclean_n96_resc_gt | large (tertile 3) | 10 | 14.5 -> 18.6 | 4.1 [-8.7, 13.3] | 4.9 [-2.4, 12.5] |
