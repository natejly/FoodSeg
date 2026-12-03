All arms are summarised on the 6 scenes every arm has. Arms in --unpaired (none) use another pose source and are not sensor comparisons.

GT volume tertile cut points: 27.9 / 35.3 mL; crowded = scene number >= 903030. APE %, median [95 % scene-clustered bootstrap CI].

## raw: uncorrected pipeline volume

| arm | n items / scenes | strict item median APE | per-name median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|---|
| tdm_n12_resc_gt | 19 / 6 | 15.6 [5.2, 66.4] | 19.5 [7.0, 58.0] | 10.6 [-0.0, 66.4] | 7.4 [2.6, 43.7] | 5.1 [-4.9, 43.7] | 0.0 |
| tdm_n24_resc_gt | 19 / 6 | 23.5 [5.7, 70.6] | 24.2 [14.4, 66.6] | 14.4 [0.1, 70.6] | 17.8 [3.7, 67.7] | 9.2 [-27.7, 49.1] | 0.0 |
| tdm_n48_resc_gt | 19 / 6 | 25.1 [4.5, 72.8] | 25.9 [12.7, 73.0] | 12.7 [0.1, 72.8] | 14.6 [5.2, 75.4] | 8.1 [-33.8, 50.4] | 0.0 |
| tdm_n96_resc_gt | 19 / 6 | 16.6 [7.4, 71.2] | 22.7 [12.2, 72.6] | 7.4 [-13.1, 71.2] | 16.2 [6.5, 75.7] | 6.5 [-41.3, 50.6] | 0.0 |

Paired difference vs tdm_n24_resc_gt (arm - base; negative = arm better), strict item APE, by split:

| arm | split | n | median base -> arm | delta of medians | mean per-item delta |
|---|---|---|---|---|---|
| tdm_n12_resc_gt | all | 19 | 23.5 -> 15.6 | -7.8 [-19.5, 1.2] | -6.2 [-17.0, -1.4] |
| tdm_n12_resc_gt | plate | 10 | 11.7 -> 7.9 | -3.8 [-9.2, 0.3] | -2.5 [-9.2, -0.2] |
| tdm_n12_resc_gt | bowl | 9 | 66.6 -> 49.3 | -17.3 [-36.6, -0.2] | -10.2 [-36.6, -2.6] |
| tdm_n12_resc_gt | crowded | 19 | 23.5 -> 15.6 | -7.8 [-19.5, 1.2] | -6.2 [-17.0, -1.4] |
| tdm_n12_resc_gt | small (GT vol tertile 1) | 7 | 49.5 -> 49.3 | -0.2 [-11.3, -0.2] | -4.1 [-10.3, -1.6] |
| tdm_n12_resc_gt | medium (tertile 2) | 6 | 21.2 -> 18.8 | -2.4 [-5.7, 4.1] | -1.1 [-5.7, -0.0] |
| tdm_n12_resc_gt | large (tertile 3) | 6 | 14.2 -> 4.9 | -9.3 [-63.9, -0.2] | -13.8 [-39.8, -2.4] |
| tdm_n48_resc_gt | all | 19 | 23.5 -> 25.1 | 1.6 [-5.6, 19.9] | 1.7 [-1.9, 6.2] |
| tdm_n48_resc_gt | plate | 10 | 11.7 -> 11.5 | -0.2 [-4.3, 2.7] | -0.2 [-0.9, 0.6] |
| tdm_n48_resc_gt | bowl | 9 | 66.6 -> 72.8 | 6.2 [-6.6, 24.2] | 3.8 [-6.6, 15.3] |
| tdm_n48_resc_gt | crowded | 19 | 23.5 -> 25.1 | 1.6 [-5.6, 19.9] | 1.7 [-1.9, 6.2] |
| tdm_n48_resc_gt | small (GT vol tertile 1) | 7 | 49.5 -> 65.1 | 15.7 [-1.2, 24.2] | 4.8 [-1.1, 17.8] |
| tdm_n48_resc_gt | medium (tertile 2) | 6 | 21.2 -> 19.9 | -1.3 [-4.3, 4.8] | 0.5 [-0.5, 4.8] |
| tdm_n48_resc_gt | large (tertile 3) | 6 | 14.2 -> 10.5 | -3.6 [-11.5, 6.4] | -0.8 [-4.6, 4.2] |
| tdm_n96_resc_gt | all | 19 | 23.5 -> 16.6 | -6.8 [-8.5, 20.9] | 1.6 [-2.9, 6.2] |
| tdm_n96_resc_gt | plate | 10 | 11.7 -> 10.2 | -1.5 [-5.9, 2.0] | -0.6 [-4.6, 2.0] |
| tdm_n96_resc_gt | bowl | 9 | 66.6 -> 71.2 | 4.6 [-6.8, 25.2] | 4.1 [-6.8, 15.6] |
| tdm_n96_resc_gt | crowded | 19 | 23.5 -> 16.6 | -6.8 [-8.5, 20.9] | 1.6 [-2.9, 6.2] |
| tdm_n96_resc_gt | small (GT vol tertile 1) | 7 | 49.5 -> 66.1 | 16.7 [-0.8, 25.2] | 5.2 [0.4, 18.7] |
| tdm_n96_resc_gt | medium (tertile 2) | 6 | 21.2 -> 10.7 | -10.5 [-12.6, 8.4] | -0.8 [-10.5, 8.4] |
| tdm_n96_resc_gt | large (tertile 3) | 6 | 14.2 -> 12.6 | -1.6 [-11.3, 7.4] | -0.1 [-4.5, 5.4] |

## corr: frozen learned correction (trained on LiDAR-simulated scans; off-distribution for TrueDepth)

| arm | n items / scenes | strict item median APE | per-name median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|---|
| tdm_n12_resc_gt | 19 / 6 | 21.4 [6.9, 59.3] | 20.8 [6.9, 73.0] | 21.4 [6.7, 59.3] | 11.3 [2.1, 72.7] | 11.3 [1.4, 72.7] | 0.0 |
| tdm_n24_resc_gt | 19 / 6 | 17.3 [6.4, 37.6] | 13.9 [6.4, 37.6] | -1.4 [-12.4, 37.6] | 13.9 [2.6, 41.6] | -6.4 [-26.3, 25.4] | 0.0 |
| tdm_n48_resc_gt | 19 / 6 | 17.5 [11.2, 43.7] | 18.1 [9.3, 55.5] | -11.2 [-17.6, 40.4] | 21.3 [7.6, 60.7] | -15.4 [-49.2, 25.0] | 0.0 |
| tdm_n96_resc_gt | 19 / 6 | 26.9 [9.8, 43.8] | 28.3 [9.8, 54.8] | -10.1 [-29.7, 42.2] | 24.2 [6.3, 65.4] | -16.6 [-53.4, 25.8] | 0.0 |

Paired difference vs tdm_n24_resc_gt (arm - base; negative = arm better), strict item APE, by split:

| arm | split | n | median base -> arm | delta of medians | mean per-item delta |
|---|---|---|---|---|---|
| tdm_n12_resc_gt | all | 19 | 17.3 -> 21.4 | 4.0 [-5.5, 39.6] | 15.2 [0.5, 34.5] |
| tdm_n12_resc_gt | plate | 10 | 11.0 -> 6.9 | -4.1 [-10.6, 8.7] | -1.5 [-4.9, 8.7] |
| tdm_n12_resc_gt | bowl | 9 | 37.6 -> 59.5 | 21.9 [21.9, 63.9] | 33.7 [23.6, 63.9] |
| tdm_n12_resc_gt | crowded | 19 | 17.3 -> 21.4 | 4.0 [-5.5, 39.6] | 15.2 [0.5, 34.5] |
| tdm_n12_resc_gt | small (GT vol tertile 1) | 7 | 27.7 -> 59.1 | 31.4 [4.0, 134.4] | 33.3 [7.9, 101.8] |
| tdm_n12_resc_gt | medium (tertile 2) | 6 | 15.7 -> 11.9 | -3.8 [-5.6, 35.4] | 4.0 [-4.1, 35.4] |
| tdm_n12_resc_gt | large (tertile 3) | 6 | 10.5 -> 11.5 | 1.0 [-16.3, 28.7] | 5.3 [-11.3, 20.3] |
| tdm_n48_resc_gt | all | 19 | 17.3 -> 17.5 | 0.2 [-4.4, 27.8] | 5.2 [-1.2, 20.1] |
| tdm_n48_resc_gt | plate | 10 | 11.0 -> 12.0 | 1.0 [-4.6, 7.3] | -0.1 [-0.7, 0.1] |
| tdm_n48_resc_gt | bowl | 9 | 37.6 -> 43.7 | 6.1 [-7.4, 57.5] | 11.1 [-2.4, 47.5] |
| tdm_n48_resc_gt | crowded | 19 | 17.3 -> 17.5 | 0.2 [-4.4, 27.8] | 5.2 [-1.2, 20.1] |
| tdm_n48_resc_gt | small (GT vol tertile 1) | 7 | 27.7 -> 43.7 | 16.0 [-7.4, 65.9] | 7.3 [-3.3, 49.0] |
| tdm_n48_resc_gt | medium (tertile 2) | 6 | 15.7 -> 12.0 | -3.7 [-6.3, 2.9] | -2.4 [-4.7, 2.9] |
| tdm_n48_resc_gt | large (tertile 3) | 6 | 10.5 -> 17.5 | 6.9 [-1.3, 29.1] | 10.4 [3.4, 19.2] |
| tdm_n96_resc_gt | all | 19 | 17.3 -> 26.9 | 9.6 [-4.7, 27.1] | 7.9 [-0.5, 23.1] |
| tdm_n96_resc_gt | plate | 10 | 11.0 -> 12.7 | 1.7 [-5.0, 20.4] | 2.9 [-2.2, 13.8] |
| tdm_n96_resc_gt | bowl | 9 | 37.6 -> 42.4 | 4.8 [1.8, 62.6] | 13.4 [1.1, 53.4] |
| tdm_n96_resc_gt | crowded | 19 | 17.3 -> 26.9 | 9.6 [-4.7, 27.1] | 7.9 [-0.5, 23.1] |
| tdm_n96_resc_gt | small (GT vol tertile 1) | 7 | 27.7 -> 42.4 | 14.7 [-7.3, 71.0] | 9.1 [-4.1, 51.5] |
| tdm_n96_resc_gt | medium (tertile 2) | 6 | 15.7 -> 16.0 | 0.3 [-6.0, 10.5] | 3.0 [-2.5, 10.5] |
| tdm_n96_resc_gt | large (tertile 3) | 6 | 10.5 -> 21.5 | 11.0 [-0.3, 35.9] | 11.3 [2.5, 25.5] |
