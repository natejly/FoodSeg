All arms are summarised on the 6 scenes every arm has. Arms in --unpaired (none) use another pose source and are not sensor comparisons.

GT volume tertile cut points: 27.9 / 35.3 mL; crowded = scene number >= 903030. APE %, median [95 % scene-clustered bootstrap CI].

## raw: uncorrected pipeline volume

| arm | n items / scenes | strict item median APE | per-name median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|---|
| tdclean_n12_resc_gt | 19 / 6 | 16.5 [2.6, 44.2] | 16.6 [9.1, 44.2] | 14.2 [1.4, 44.2] | 6.2 [0.7, 34.0] | 3.4 [-3.1, 34.0] | 0.0 |
| tdclean_n24_resc_gt | 19 / 6 | 15.1 [3.6, 44.8] | 18.2 [13.6, 45.4] | 13.6 [-0.5, 43.8] | 14.7 [4.2, 56.8] | 10.0 [-30.7, 33.4] | 0.0 |
| tdclean_n48_resc_gt | 19 / 6 | 15.0 [2.2, 46.9] | 18.5 [11.8, 46.8] | 3.2 [-13.6, 45.7] | 15.0 [5.1, 61.6] | 5.1 [-42.7, 33.8] | 0.0 |
| tdclean_n96_resc_gt | 19 / 6 | 14.2 [4.0, 51.0] | 14.6 [11.6, 51.0] | 4.0 [-11.6, 49.9] | 13.3 [4.5, 61.4] | 4.5 [-39.4, 35.3] | 0.0 |

Paired difference vs tdclean_n24_resc_gt (arm - base; negative = arm better), strict item APE, by split:

| arm | split | n | median base -> arm | delta of medians | mean per-item delta |
|---|---|---|---|---|---|
| tdclean_n12_resc_gt | all | 19 | 15.1 -> 16.5 | 1.3 [-21.3, 2.1] | -4.6 [-15.3, 0.3] |
| tdclean_n12_resc_gt | plate | 10 | 10.8 -> 8.4 | -2.4 [-4.7, 1.6] | -1.2 [-4.5, 0.8] |
| tdclean_n12_resc_gt | bowl | 9 | 44.8 -> 35.4 | -9.4 [-38.3, 2.4] | -8.3 [-38.3, 0.5] |
| tdclean_n12_resc_gt | crowded | 19 | 15.1 -> 16.5 | 1.3 [-21.3, 2.1] | -4.6 [-15.3, 0.3] |
| tdclean_n12_resc_gt | small (GT vol tertile 1) | 7 | 44.8 -> 35.4 | -9.4 [-15.5, 1.3] | -2.4 [-11.3, 0.4] |
| tdclean_n12_resc_gt | medium (tertile 2) | 6 | 14.7 -> 15.5 | 0.7 [-9.0, 3.4] | -0.6 [-3.7, 3.4] |
| tdclean_n12_resc_gt | large (tertile 3) | 6 | 13.2 -> 8.3 | -5.0 [-61.0, 1.6] | -11.2 [-37.7, 0.1] |
| tdclean_n48_resc_gt | all | 19 | 15.1 -> 15.0 | -0.1 [-9.7, 3.1] | 0.3 [-2.5, 4.3] |
| tdclean_n48_resc_gt | plate | 10 | 10.8 -> 7.5 | -3.4 [-4.2, 1.3] | -1.2 [-3.7, 1.3] |
| tdclean_n48_resc_gt | bowl | 9 | 44.8 -> 46.8 | 2.0 [-4.8, 20.8] | 1.8 [-4.8, 13.0] |
| tdclean_n48_resc_gt | crowded | 19 | 15.1 -> 15.0 | -0.1 [-9.7, 3.1] | 0.3 [-2.5, 4.3] |
| tdclean_n48_resc_gt | small (GT vol tertile 1) | 7 | 44.8 -> 45.7 | 0.9 [-1.4, 22.9] | 3.0 [-0.9, 16.8] |
| tdclean_n48_resc_gt | medium (tertile 2) | 6 | 14.7 -> 7.5 | -7.3 [-12.1, 2.9] | -2.8 [-8.8, 2.9] |
| tdclean_n48_resc_gt | large (tertile 3) | 6 | 13.2 -> 13.6 | 0.4 [-9.7, 6.3] | 0.1 [-3.2, 4.0] |
| tdclean_n96_resc_gt | all | 19 | 15.1 -> 14.2 | -0.9 [-13.4, 6.5] | -0.0 [-4.2, 3.3] |
| tdclean_n96_resc_gt | plate | 10 | 10.8 -> 8.0 | -2.8 [-3.6, 0.6] | -2.1 [-7.3, 0.2] |
| tdclean_n96_resc_gt | bowl | 9 | 44.8 -> 51.0 | 6.2 [-6.7, 15.0] | 2.2 [-6.7, 8.1] |
| tdclean_n96_resc_gt | crowded | 19 | 15.1 -> 14.2 | -0.9 [-13.4, 6.5] | -0.0 [-4.2, 3.3] |
| tdclean_n96_resc_gt | small (GT vol tertile 1) | 7 | 44.8 -> 51.0 | 6.2 [0.0, 15.0] | 3.8 [0.2, 11.2] |
| tdclean_n96_resc_gt | medium (tertile 2) | 6 | 14.7 -> 8.0 | -6.7 [-16.0, 6.0] | -3.4 [-13.3, 6.0] |
| tdclean_n96_resc_gt | large (tertile 3) | 6 | 13.2 -> 11.8 | -1.5 [-11.4, 4.7] | -1.1 [-4.9, 3.0] |

## corr: frozen learned correction (trained on LiDAR-simulated scans; off-distribution for TrueDepth)

| arm | n items / scenes | strict item median APE | per-name median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|---|
| tdclean_n12_resc_gt | 19 / 6 | 24.8 [5.6, 35.3] | 24.3 [4.6, 38.5] | 24.8 [0.1, 35.3] | 12.2 [2.5, 49.9] | 12.2 [-1.9, 49.9] | 0.0 |
| tdclean_n24_resc_gt | 19 / 6 | 13.7 [10.6, 17.1] | 13.8 [10.6, 18.1] | -10.3 [-13.9, 13.2] | 15.4 [5.2, 32.4] | -7.8 [-29.2, 10.9] | 0.0 |
| tdclean_n48_resc_gt | 19 / 6 | 21.7 [6.5, 35.8] | 21.9 [4.9, 35.9] | -15.6 [-35.7, 17.6] | 25.6 [6.5, 52.4] | -17.4 [-52.4, 11.1] | 0.0 |
| tdclean_n96_resc_gt | 19 / 6 | 19.3 [8.3, 35.7] | 21.7 [7.8, 41.8] | -10.9 [-28.8, 18.7] | 25.6 [7.8, 55.9] | -18.5 [-52.1, 14.9] | 0.0 |

Paired difference vs tdclean_n24_resc_gt (arm - base; negative = arm better), strict item APE, by split:

| arm | split | n | median base -> arm | delta of medians | mean per-item delta |
|---|---|---|---|---|---|
| tdclean_n12_resc_gt | all | 19 | 13.7 -> 24.8 | 11.1 [-6.4, 18.5] | 10.6 [2.1, 24.7] |
| tdclean_n12_resc_gt | plate | 10 | 12.6 -> 7.5 | -5.2 [-7.7, 2.2] | -0.6 [-3.2, 0.9] |
| tdclean_n12_resc_gt | bowl | 9 | 17.1 -> 38.5 | 21.4 [15.6, 45.2] | 23.1 [11.5, 45.2] |
| tdclean_n12_resc_gt | crowded | 19 | 13.7 -> 24.8 | 11.1 [-6.4, 18.5] | 10.6 [2.1, 24.7] |
| tdclean_n12_resc_gt | small (GT vol tertile 1) | 7 | 13.7 -> 30.5 | 16.8 [-7.0, 106.8] | 19.0 [-0.1, 78.3] |
| tdclean_n12_resc_gt | medium (tertile 2) | 6 | 13.7 -> 20.3 | 6.6 [1.4, 37.2] | 7.9 [1.4, 37.2] |
| tdclean_n12_resc_gt | large (tertile 3) | 6 | 13.7 -> 12.2 | -1.5 [-16.4, 15.0] | 3.6 [-14.3, 20.5] |
| tdclean_n48_resc_gt | all | 19 | 13.7 -> 21.7 | 8.0 [-2.4, 22.2] | 7.9 [0.5, 19.6] |
| tdclean_n48_resc_gt | plate | 10 | 12.6 -> 19.4 | 6.7 [-6.7, 22.5] | 6.8 [-3.6, 18.1] |
| tdclean_n48_resc_gt | bowl | 9 | 17.1 -> 24.4 | 7.2 [-0.6, 50.6] | 9.1 [0.1, 39.1] |
| tdclean_n48_resc_gt | crowded | 19 | 13.7 -> 21.7 | 8.0 [-2.4, 22.2] | 7.9 [0.5, 19.6] |
| tdclean_n48_resc_gt | small (GT vol tertile 1) | 7 | 13.7 -> 24.4 | 10.6 [-6.7, 52.3] | 7.5 [-2.7, 37.6] |
| tdclean_n48_resc_gt | medium (tertile 2) | 6 | 13.7 -> 18.7 | 5.0 [-1.4, 14.5] | 6.2 [-1.4, 14.5] |
| tdclean_n48_resc_gt | large (tertile 3) | 6 | 13.7 -> 23.9 | 10.1 [-0.6, 26.0] | 10.0 [1.7, 21.7] |
| tdclean_n96_resc_gt | all | 19 | 13.7 -> 19.3 | 5.6 [-1.9, 18.9] | 9.0 [2.6, 21.0] |
| tdclean_n96_resc_gt | plate | 10 | 12.6 -> 17.2 | 4.5 [-5.7, 14.8] | 4.1 [-3.1, 10.8] |
| tdclean_n96_resc_gt | bowl | 9 | 17.1 -> 27.7 | 10.5 [0.9, 53.8] | 14.3 [4.0, 44.5] |
| tdclean_n96_resc_gt | crowded | 19 | 13.7 -> 19.3 | 5.6 [-1.9, 18.9] | 9.0 [2.6, 21.0] |
| tdclean_n96_resc_gt | small (GT vol tertile 1) | 7 | 13.7 -> 27.7 | 14.0 [-5.7, 55.5] | 9.9 [-5.1, 40.2] |
| tdclean_n96_resc_gt | medium (tertile 2) | 6 | 13.7 -> 17.2 | 3.5 [1.7, 8.0] | 5.8 [4.5, 8.0] |
| tdclean_n96_resc_gt | large (tertile 3) | 6 | 13.7 -> 23.8 | 10.1 [-0.4, 33.5] | 11.0 [3.0, 23.9] |
