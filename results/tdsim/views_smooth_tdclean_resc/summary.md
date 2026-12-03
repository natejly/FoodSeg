All arms are summarised on the 11 scenes every arm has. Arms in --unpaired (none) use another pose source and are not sensor comparisons.

GT volume tertile cut points: 37.4 / 54.9 mL; crowded = scene number >= 903030. APE %, median [95 % scene-clustered bootstrap CI].

## raw: uncorrected pipeline volume

| arm | n items / scenes | strict item median APE | per-name median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|---|
| tdclean_n12_resc_gt | 31 / 11 | 14.1 [7.9, 26.5] | 15.6 [11.9, 26.5] | 7.9 [1.2, 17.4] | 9.6 [7.8, 28.2] | 9.6 [-2.9, 28.2] | 0.0 |
| tdclean_n24_resc_gt | 31 / 11 | 20.0 [11.8, 29.2] | 20.0 [11.8, 29.2] | 14.9 [-0.4, 26.5] | 13.3 [7.2, 35.0] | 11.1 [-3.2, 35.0] | 0.0 |
| tdclean_n48_resc_gt | 31 / 11 | 20.6 [13.6, 33.8] | 23.3 [13.9, 33.8] | 19.3 [4.7, 30.7] | 16.6 [9.9, 40.0] | 13.8 [3.6, 40.0] | 0.0 |
| tdclean_n96_resc_gt | 31 / 11 | 21.5 [12.8, 37.1] | 21.5 [12.1, 37.2] | 15.6 [6.1, 30.5] | 14.1 [9.2, 43.7] | 12.1 [7.7, 43.7] | 0.0 |

Paired difference vs tdclean_n24_resc_gt (arm - base; negative = arm better), strict item APE, by split:

| arm | split | n | median base -> arm | delta of medians | mean per-item delta |
|---|---|---|---|---|---|
| tdclean_n12_resc_gt | all | 31 | 20.0 -> 14.1 | -5.9 [-10.9, 3.3] | -4.0 [-8.1, -0.1] |
| tdclean_n12_resc_gt | plate | 16 | 13.2 -> 12.8 | -0.4 [-9.9, 2.4] | -2.4 [-6.0, 1.2] |
| tdclean_n12_resc_gt | bowl | 15 | 26.5 -> 15.6 | -10.9 [-13.5, -0.5] | -5.8 [-11.9, 1.1] |
| tdclean_n12_resc_gt | crowded | 31 | 20.0 -> 14.1 | -5.9 [-10.9, 3.3] | -4.0 [-8.1, -0.1] |
| tdclean_n12_resc_gt | small (GT vol tertile 1) | 11 | 43.0 -> 29.2 | -13.8 [-25.4, 2.6] | -5.4 [-15.4, 1.3] |
| tdclean_n12_resc_gt | medium (tertile 2) | 10 | 16.2 -> 4.1 | -12.1 [-15.8, 0.8] | -6.4 [-11.5, -1.0] |
| tdclean_n12_resc_gt | large (tertile 3) | 10 | 11.3 -> 12.6 | 1.3 [-3.6, 7.1] | -0.2 [-2.8, 3.0] |
| tdclean_n48_resc_gt | all | 31 | 20.0 -> 20.6 | 0.6 [-4.5, 12.6] | 2.6 [-1.0, 7.1] |
| tdclean_n48_resc_gt | plate | 16 | 13.2 -> 19.8 | 6.6 [-8.0, 9.3] | 0.9 [-2.7, 5.7] |
| tdclean_n48_resc_gt | bowl | 15 | 26.5 -> 30.7 | 4.3 [-5.4, 13.5] | 4.5 [-1.1, 13.8] |
| tdclean_n48_resc_gt | crowded | 31 | 20.0 -> 20.6 | 0.6 [-4.5, 12.6] | 2.6 [-1.0, 7.1] |
| tdclean_n48_resc_gt | small (GT vol tertile 1) | 11 | 43.0 -> 36.8 | -6.2 [-8.4, 12.7] | 2.7 [-2.7, 7.7] |
| tdclean_n48_resc_gt | medium (tertile 2) | 10 | 16.2 -> 13.1 | -3.1 [-4.6, 5.5] | -0.3 [-2.9, 2.8] |
| tdclean_n48_resc_gt | large (tertile 3) | 10 | 11.3 -> 12.7 | 1.4 [-7.2, 17.8] | 5.5 [-2.5, 17.9] |
| tdclean_n96_resc_gt | all | 31 | 20.0 -> 21.5 | 1.4 [-2.2, 10.5] | 3.5 [0.4, 7.6] |
| tdclean_n96_resc_gt | plate | 16 | 13.2 -> 14.6 | 1.4 [-5.5, 3.9] | 0.5 [-0.5, 1.4] |
| tdclean_n96_resc_gt | bowl | 15 | 26.5 -> 30.5 | 4.1 [-2.7, 17.0] | 6.7 [1.0, 15.4] |
| tdclean_n96_resc_gt | crowded | 31 | 20.0 -> 21.5 | 1.4 [-2.2, 10.5] | 3.5 [0.4, 7.6] |
| tdclean_n96_resc_gt | small (GT vol tertile 1) | 11 | 43.0 -> 38.8 | -4.1 [-5.7, 15.7] | 4.5 [-0.3, 9.0] |
| tdclean_n96_resc_gt | medium (tertile 2) | 10 | 16.2 -> 14.5 | -1.7 [-2.2, 5.5] | 0.7 [-1.0, 3.0] |
| tdclean_n96_resc_gt | large (tertile 3) | 10 | 11.3 -> 12.4 | 1.1 [-5.3, 17.5] | 5.2 [-1.9, 16.9] |

## corr: frozen learned correction (trained on LiDAR-simulated scans; off-distribution for TrueDepth)

| arm | n items / scenes | strict item median APE | per-name median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|---|
| tdclean_n12_resc_gt | 31 / 11 | 25.0 [12.4, 43.2] | 17.3 [10.7, 36.2] | 17.3 [3.2, 43.2] | 18.8 [4.5, 34.5] | 18.8 [0.6, 34.5] | 0.0 |
| tdclean_n24_resc_gt | 31 / 11 | 12.1 [11.6, 16.2] | 12.1 [11.6, 16.2] | 0.5 [-9.3, 11.0] | 10.3 [4.7, 15.5] | -4.7 [-11.9, 9.1] | 0.0 |
| tdclean_n48_resc_gt | 31 / 11 | 15.8 [8.0, 28.3] | 18.1 [7.6, 28.5] | -4.8 [-15.7, 0.4] | 8.1 [3.8, 10.8] | -8.1 [-10.8, 1.8] | 0.0 |
| tdclean_n96_resc_gt | 31 / 11 | 12.1 [8.3, 26.5] | 12.2 [8.3, 29.4] | -6.7 [-10.8, 3.0] | 9.3 [1.8, 17.5] | -5.6 [-17.5, 1.2] | 0.0 |

Paired difference vs tdclean_n24_resc_gt (arm - base; negative = arm better), strict item APE, by split:

| arm | split | n | median base -> arm | delta of medians | mean per-item delta |
|---|---|---|---|---|---|
| tdclean_n12_resc_gt | all | 31 | 12.1 -> 25.0 | 12.9 [-2.2, 31.3] | 13.5 [2.3, 24.1] |
| tdclean_n12_resc_gt | plate | 16 | 12.6 -> 13.4 | 0.7 [-9.9, 22.9] | 4.7 [-4.5, 17.8] |
| tdclean_n12_resc_gt | bowl | 15 | 11.6 -> 43.2 | 31.5 [8.4, 42.0] | 23.0 [6.5, 32.6] |
| tdclean_n12_resc_gt | crowded | 31 | 12.1 -> 25.0 | 12.9 [-2.2, 31.3] | 13.5 [2.3, 24.1] |
| tdclean_n12_resc_gt | small (GT vol tertile 1) | 11 | 27.2 -> 43.2 | 16.0 [-1.2, 34.5] | 21.9 [11.3, 29.8] |
| tdclean_n12_resc_gt | medium (tertile 2) | 10 | 10.3 -> 9.8 | -0.4 [-9.9, 52.3] | 17.4 [-6.6, 37.4] |
| tdclean_n12_resc_gt | large (tertile 3) | 10 | 13.5 -> 14.7 | 1.2 [-12.3, 12.1] | 0.3 [-9.0, 10.9] |
| tdclean_n48_resc_gt | all | 31 | 12.1 -> 15.8 | 3.7 [-4.0, 14.1] | 1.3 [-3.5, 6.2] |
| tdclean_n48_resc_gt | plate | 16 | 12.6 -> 16.9 | 4.3 [-7.3, 19.1] | 3.0 [-5.4, 11.4] |
| tdclean_n48_resc_gt | bowl | 15 | 11.6 -> 15.7 | 4.1 [-2.2, 10.0] | -0.4 [-3.8, 2.0] |
| tdclean_n48_resc_gt | crowded | 31 | 12.1 -> 15.8 | 3.7 [-4.0, 14.1] | 1.3 [-3.5, 6.2] |
| tdclean_n48_resc_gt | small (GT vol tertile 1) | 11 | 27.2 -> 28.8 | 1.6 [-14.7, 29.7] | -1.6 [-9.7, 9.8] |
| tdclean_n48_resc_gt | medium (tertile 2) | 10 | 10.3 -> 10.0 | -0.3 [-4.9, 8.3] | 1.4 [-2.0, 3.8] |
| tdclean_n48_resc_gt | large (tertile 3) | 10 | 13.5 -> 18.7 | 5.2 [-8.3, 14.1] | 4.5 [-2.0, 9.9] |
| tdclean_n96_resc_gt | all | 31 | 12.1 -> 12.1 | 0.0 [-4.6, 11.5] | 2.1 [-1.9, 6.7] |
| tdclean_n96_resc_gt | plate | 16 | 12.6 -> 10.4 | -2.3 [-5.0, 15.9] | 2.1 [-4.5, 10.5] |
| tdclean_n96_resc_gt | bowl | 15 | 11.6 -> 12.1 | 0.5 [-4.6, 6.2] | 2.1 [-0.9, 3.6] |
| tdclean_n96_resc_gt | crowded | 31 | 12.1 -> 12.1 | 0.0 [-4.6, 11.5] | 2.1 [-1.9, 6.7] |
| tdclean_n96_resc_gt | small (GT vol tertile 1) | 11 | 27.2 -> 33.4 | 6.2 [-10.0, 34.2] | 2.2 [-4.2, 11.9] |
| tdclean_n96_resc_gt | medium (tertile 2) | 10 | 10.3 -> 8.2 | -2.1 [-5.2, 6.3] | -0.3 [-2.0, 0.9] |
| tdclean_n96_resc_gt | large (tertile 3) | 10 | 13.5 -> 18.6 | 5.2 [-4.6, 15.6] | 4.4 [-0.9, 9.3] |
