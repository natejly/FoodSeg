All arms are summarised on the 11 scenes every arm has. Arms in --unpaired (none) use another pose source and are not sensor comparisons.

GT volume tertile cut points: 37.4 / 54.9 mL; crowded = scene number >= 903030. APE %, median [95 % scene-clustered bootstrap CI].

## raw: uncorrected pipeline volume

| arm | n items / scenes | strict item median APE | per-name median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|---|
| tdm_n12_resc_gt | 31 / 11 | 24.9 [20.8, 34.9] | 24.9 [20.7, 34.9] | 24.9 [20.7, 34.9] | 21.7 [13.1, 33.6] | 21.7 [13.1, 33.6] | 0.0 |
| tdm_n24_resc_gt | 31 / 11 | 27.4 [13.8, 41.7] | 27.6 [18.6, 41.7] | 18.6 [3.6, 38.1] | 24.4 [16.0, 36.5] | 17.6 [6.1, 36.5] | 0.0 |
| tdm_n48_resc_gt | 31 / 11 | 25.0 [13.3, 40.2] | 25.0 [17.3, 40.2] | 17.3 [2.8, 40.2] | 18.3 [14.7, 38.7] | 18.3 [5.6, 38.7] | 0.0 |
| tdm_n96_resc_gt | 31 / 11 | 28.5 [20.8, 40.5] | 29.4 [20.4, 45.0] | 26.2 [15.9, 40.5] | 18.5 [16.8, 37.7] | 18.5 [16.8, 37.7] | 0.0 |

Paired difference vs tdm_n24_resc_gt (arm - base; negative = arm better), strict item APE, by split:

| arm | split | n | median base -> arm | delta of medians | mean per-item delta |
|---|---|---|---|---|---|
| tdm_n12_resc_gt | all | 31 | 27.4 -> 24.9 | -2.5 [-16.8, 11.2] | 1.7 [-5.8, 9.5] |
| tdm_n12_resc_gt | plate | 16 | 24.9 -> 21.8 | -3.1 [-18.3, 2.1] | -4.9 [-10.3, -0.4] |
| tdm_n12_resc_gt | bowl | 15 | 27.6 -> 33.5 | 5.9 [-8.7, 23.3] | 8.6 [-2.6, 18.0] |
| tdm_n12_resc_gt | crowded | 31 | 27.4 -> 24.9 | -2.5 [-16.8, 11.2] | 1.7 [-5.8, 9.5] |
| tdm_n12_resc_gt | small (GT vol tertile 1) | 11 | 47.3 -> 53.6 | 6.4 [-11.0, 15.7] | 3.8 [-7.0, 15.8] |
| tdm_n12_resc_gt | medium (tertile 2) | 10 | 14.1 -> 20.8 | 6.7 [-7.6, 20.9] | 5.8 [-4.6, 17.2] |
| tdm_n12_resc_gt | large (tertile 3) | 10 | 19.4 -> 14.0 | -5.5 [-14.7, 1.1] | -4.9 [-9.3, -0.3] |
| tdm_n48_resc_gt | all | 31 | 27.4 -> 25.0 | -2.4 [-11.3, 2.5] | 0.0 [-3.3, 2.2] |
| tdm_n48_resc_gt | plate | 16 | 24.9 -> 23.7 | -1.2 [-16.1, 1.7] | -1.7 [-6.9, 1.5] |
| tdm_n48_resc_gt | bowl | 15 | 27.6 -> 25.0 | -2.6 [-2.6, 4.5] | 1.9 [0.2, 4.0] |
| tdm_n48_resc_gt | crowded | 31 | 27.4 -> 25.0 | -2.4 [-11.3, 2.5] | 0.0 [-3.3, 2.2] |
| tdm_n48_resc_gt | small (GT vol tertile 1) | 11 | 47.3 -> 46.7 | -0.6 [-5.7, 15.6] | 0.8 [-5.0, 5.3] |
| tdm_n48_resc_gt | medium (tertile 2) | 10 | 14.1 -> 15.6 | 1.5 [-1.3, 2.8] | 0.9 [-0.6, 1.8] |
| tdm_n48_resc_gt | large (tertile 3) | 10 | 19.4 -> 19.5 | 0.1 [-4.1, 1.7] | -1.7 [-4.9, 0.8] |
| tdm_n96_resc_gt | all | 31 | 27.4 -> 28.5 | 1.1 [-11.7, 11.3] | 3.2 [-2.5, 8.6] |
| tdm_n96_resc_gt | plate | 16 | 24.9 -> 24.2 | -0.7 [-16.0, 3.1] | -1.7 [-7.2, 1.6] |
| tdm_n96_resc_gt | bowl | 15 | 27.6 -> 31.4 | 3.8 [0.9, 21.0] | 8.4 [1.7, 14.2] |
| tdm_n96_resc_gt | crowded | 31 | 27.4 -> 28.5 | 1.1 [-11.7, 11.3] | 3.2 [-2.5, 8.6] |
| tdm_n96_resc_gt | small (GT vol tertile 1) | 11 | 47.3 -> 50.1 | 2.8 [-0.9, 15.4] | 5.8 [-3.3, 16.0] |
| tdm_n96_resc_gt | medium (tertile 2) | 10 | 14.1 -> 21.7 | 7.6 [-1.1, 19.0] | 7.1 [0.5, 15.0] |
| tdm_n96_resc_gt | large (tertile 3) | 10 | 19.4 -> 12.9 | -6.5 [-17.4, 3.1] | -3.7 [-8.7, 1.2] |

## corr: frozen learned correction (trained on LiDAR-simulated scans; off-distribution for TrueDepth)

| arm | n items / scenes | strict item median APE | per-name median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|---|
| tdm_n12_resc_gt | 31 / 11 | 18.3 [10.8, 34.4] | 18.3 [10.8, 35.3] | 18.3 [9.1, 34.4] | 14.4 [5.5, 25.5] | 14.4 [5.5, 25.5] | 0.0 |
| tdm_n24_resc_gt | 31 / 11 | 12.4 [5.8, 23.6] | 12.4 [5.8, 23.8] | 4.2 [-1.6, 11.6] | 6.6 [2.2, 15.7] | 1.7 [-6.6, 10.1] | 0.0 |
| tdm_n48_resc_gt | 31 / 11 | 11.6 [6.8, 19.0] | 11.6 [6.6, 19.0] | -4.8 [-11.1, 3.4] | 6.9 [4.7, 13.2] | -6.2 [-13.2, 4.7] | 0.0 |
| tdm_n96_resc_gt | 31 / 11 | 11.7 [6.9, 21.9] | 11.7 [6.8, 21.9] | -1.1 [-7.5, 6.4] | 4.0 [2.5, 13.2] | -1.0 [-3.3, 9.9] | 0.0 |

Paired difference vs tdm_n24_resc_gt (arm - base; negative = arm better), strict item APE, by split:

| arm | split | n | median base -> arm | delta of medians | mean per-item delta |
|---|---|---|---|---|---|
| tdm_n12_resc_gt | all | 31 | 12.4 -> 18.3 | 5.9 [-7.0, 21.8] | 6.1 [-2.0, 12.3] |
| tdm_n12_resc_gt | plate | 16 | 11.8 -> 12.1 | 0.4 [-14.7, 12.8] | 0.2 [-11.9, 9.6] |
| tdm_n12_resc_gt | bowl | 15 | 12.4 -> 33.2 | 20.8 [2.4, 34.7] | 12.5 [9.1, 19.0] |
| tdm_n12_resc_gt | crowded | 31 | 12.4 -> 18.3 | 5.9 [-7.0, 21.8] | 6.1 [-2.0, 12.3] |
| tdm_n12_resc_gt | small (GT vol tertile 1) | 11 | 37.2 -> 57.9 | 20.7 [-7.8, 36.1] | 14.4 [-1.0, 27.5] |
| tdm_n12_resc_gt | medium (tertile 2) | 10 | 4.9 -> 11.2 | 6.3 [0.3, 14.7] | 8.3 [3.8, 11.0] |
| tdm_n12_resc_gt | large (tertile 3) | 10 | 15.1 -> 6.1 | -9.1 [-17.5, 1.8] | -5.1 [-11.6, 2.9] |
| tdm_n48_resc_gt | all | 31 | 12.4 -> 11.6 | -0.8 [-8.9, 3.6] | -3.9 [-7.4, -0.2] |
| tdm_n48_resc_gt | plate | 16 | 11.8 -> 12.2 | 0.4 [-11.2, 8.2] | -4.2 [-10.3, 1.8] |
| tdm_n48_resc_gt | bowl | 15 | 12.4 -> 11.6 | -0.8 [-10.0, 2.4] | -3.7 [-6.1, 1.3] |
| tdm_n48_resc_gt | crowded | 31 | 12.4 -> 11.6 | -0.8 [-8.9, 3.6] | -3.9 [-7.4, -0.2] |
| tdm_n48_resc_gt | small (GT vol tertile 1) | 11 | 37.2 -> 29.2 | -8.0 [-33.7, 1.6] | -14.3 [-29.4, -4.9] |
| tdm_n48_resc_gt | medium (tertile 2) | 10 | 4.9 -> 6.7 | 1.7 [-0.5, 5.9] | 1.1 [-1.3, 5.2] |
| tdm_n48_resc_gt | large (tertile 3) | 10 | 15.1 -> 12.7 | -2.4 [-9.0, 8.0] | 2.5 [-3.3, 7.1] |
| tdm_n96_resc_gt | all | 31 | 12.4 -> 11.7 | -0.8 [-9.0, 2.4] | -2.5 [-6.4, 1.2] |
| tdm_n96_resc_gt | plate | 16 | 11.8 -> 9.3 | -2.5 [-11.4, 6.5] | -4.2 [-10.4, 1.7] |
| tdm_n96_resc_gt | bowl | 15 | 12.4 -> 13.5 | 1.1 [-6.6, 2.0] | -0.7 [-3.4, 4.5] |
| tdm_n96_resc_gt | crowded | 31 | 12.4 -> 11.7 | -0.8 [-9.0, 2.4] | -2.5 [-6.4, 1.2] |
| tdm_n96_resc_gt | small (GT vol tertile 1) | 11 | 37.2 -> 38.3 | 1.1 [-24.0, 8.1] | -6.2 [-20.6, 3.4] |
| tdm_n96_resc_gt | medium (tertile 2) | 10 | 4.9 -> 5.3 | 0.3 [-2.8, 3.8] | -0.6 [-2.9, 3.3] |
| tdm_n96_resc_gt | large (tertile 3) | 10 | 15.1 -> 8.2 | -6.9 [-11.1, 1.9] | -0.3 [-4.5, 3.3] |
