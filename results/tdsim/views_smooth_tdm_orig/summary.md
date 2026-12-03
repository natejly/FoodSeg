All arms are summarised on the 11 scenes every arm has. Arms in --unpaired (none) use another pose source and are not sensor comparisons.

GT volume tertile cut points: 37.4 / 54.9 mL; crowded = scene number >= 903030. APE %, median [95 % scene-clustered bootstrap CI].

## raw: uncorrected pipeline volume

| arm | n items / scenes | strict item median APE | per-name median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|---|
| tdm_n12_orig_gt | 31 / 11 | 24.3 [11.9, 80.7] | 25.5 [12.0, 81.4] | -1.6 [-80.7, 12.2] | 15.8 [2.7, 75.5] | -1.8 [-75.5, 15.8] | 0.0 |
| tdm_n24_orig_gt | 31 / 11 | 25.7 [18.5, 39.1] | 26.8 [20.3, 39.1] | 3.8 [-35.1, 15.3] | 22.0 [9.1, 26.1] | 0.5 [-26.1, 17.6] | 0.0 |
| tdm_n48_orig_gt | 31 / 11 | 26.3 [14.3, 41.1] | 30.8 [14.8, 43.3] | 3.3 [-40.8, 14.1] | 17.6 [6.3, 46.9] | 3.3 [-46.9, 15.6] | 0.0 |
| tdm_n96_orig_gt | 31 / 11 | 30.9 [15.5, 41.4] | 31.2 [15.5, 43.6] | 4.6 [-40.7, 14.9] | 17.4 [7.4, 46.5] | 7.0 [-46.5, 16.7] | 0.0 |

Paired difference vs tdm_n24_orig_gt (arm - base; negative = arm better), strict item APE, by split:

| arm | split | n | median base -> arm | delta of medians | mean per-item delta |
|---|---|---|---|---|---|
| tdm_n12_orig_gt | all | 31 | 25.7 -> 24.3 | -1.3 [-13.7, 43.1] | 6.3 [-7.4, 21.7] |
| tdm_n12_orig_gt | plate | 16 | 25.9 -> 21.0 | -4.9 [-23.5, 10.3] | -2.4 [-12.9, 5.8] |
| tdm_n12_orig_gt | bowl | 15 | 25.7 -> 25.5 | -0.1 [-9.6, 63.6] | 15.6 [-10.5, 45.7] |
| tdm_n12_orig_gt | crowded | 31 | 25.7 -> 24.3 | -1.3 [-13.7, 43.1] | 6.3 [-7.4, 21.7] |
| tdm_n12_orig_gt | small (GT vol tertile 1) | 11 | 36.8 -> 54.5 | 17.8 [-21.1, 57.1] | 17.6 [-7.4, 37.7] |
| tdm_n12_orig_gt | medium (tertile 2) | 10 | 14.9 -> 8.1 | -6.8 [-14.8, 1.5] | -10.4 [-17.2, -2.0] |
| tdm_n12_orig_gt | large (tertile 3) | 10 | 25.9 -> 26.0 | 0.0 [-12.3, 52.3] | 10.5 [-0.7, 26.0] |
| tdm_n48_orig_gt | all | 31 | 25.7 -> 26.3 | 0.6 [-10.2, 11.1] | 0.8 [-2.4, 5.4] |
| tdm_n48_orig_gt | plate | 16 | 25.9 -> 33.8 | 7.9 [-14.7, 20.7] | 2.8 [-1.7, 10.5] |
| tdm_n48_orig_gt | bowl | 15 | 25.7 -> 14.8 | -10.9 [-11.4, 7.4] | -1.4 [-4.8, 2.8] |
| tdm_n48_orig_gt | crowded | 31 | 25.7 -> 26.3 | 0.6 [-10.2, 11.1] | 0.8 [-2.4, 5.4] |
| tdm_n48_orig_gt | small (GT vol tertile 1) | 11 | 36.8 -> 36.7 | -0.0 [-14.7, 1.7] | -3.4 [-8.4, 0.1] |
| tdm_n48_orig_gt | medium (tertile 2) | 10 | 14.9 -> 14.6 | -0.3 [-5.4, 7.8] | 2.4 [-3.5, 11.9] |
| tdm_n48_orig_gt | large (tertile 3) | 10 | 25.9 -> 36.0 | 10.1 [-8.5, 21.0] | 3.7 [-1.1, 9.0] |
| tdm_n96_orig_gt | all | 31 | 25.7 -> 30.9 | 5.2 [-8.6, 11.5] | 1.7 [-1.1, 6.0] |
| tdm_n96_orig_gt | plate | 16 | 25.9 -> 34.0 | 8.1 [-13.7, 21.3] | 3.1 [-1.5, 10.8] |
| tdm_n96_orig_gt | bowl | 15 | 25.7 -> 20.2 | -5.5 [-10.3, 6.5] | 0.3 [-2.5, 3.7] |
| tdm_n96_orig_gt | crowded | 31 | 25.7 -> 30.9 | 5.2 [-8.6, 11.5] | 1.7 [-1.1, 6.0] |
| tdm_n96_orig_gt | small (GT vol tertile 1) | 11 | 36.8 -> 37.2 | 0.4 [-14.9, 2.3] | -1.8 [-6.5, 1.4] |
| tdm_n96_orig_gt | medium (tertile 2) | 10 | 14.9 -> 14.8 | -0.1 [-2.0, 11.1] | 3.7 [-0.8, 12.2] |
| tdm_n96_orig_gt | large (tertile 3) | 10 | 25.9 -> 35.8 | 9.9 [-7.8, 21.0] | 3.6 [-1.1, 8.8] |

## corr: frozen learned correction (trained on LiDAR-simulated scans; off-distribution for TrueDepth)

| arm | n items / scenes | strict item median APE | per-name median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|---|
| tdm_n12_orig_gt | 31 / 11 | 49.3 [22.6, 66.0] | 48.1 [16.2, 69.2] | 7.2 [-46.8, 49.3] | 36.2 [11.9, 63.9] | 11.9 [-47.3, 36.2] | 0.0 |
| tdm_n24_orig_gt | 31 / 11 | 21.5 [8.0, 29.8] | 21.9 [8.0, 29.8] | -2.8 [-17.9, 5.0] | 13.3 [2.4, 23.3] | -1.9 [-23.3, 13.3] | 0.0 |
| tdm_n48_orig_gt | 31 / 11 | 20.0 [10.6, 45.0] | 27.8 [10.6, 45.0] | -15.5 [-45.0, -5.7] | 16.4 [9.0, 51.1] | -16.4 [-51.1, -9.0] | 0.0 |
| tdm_n96_orig_gt | 31 / 11 | 24.3 [11.0, 50.3] | 33.4 [10.9, 50.3] | -13.1 [-50.3, -6.4] | 18.0 [6.2, 57.5] | -18.0 [-57.5, -6.2] | 0.0 |

Paired difference vs tdm_n24_orig_gt (arm - base; negative = arm better), strict item APE, by split:

| arm | split | n | median base -> arm | delta of medians | mean per-item delta |
|---|---|---|---|---|---|
| tdm_n12_orig_gt | all | 31 | 21.5 -> 49.3 | 27.8 [2.2, 45.4] | 25.3 [13.0, 35.9] |
| tdm_n12_orig_gt | plate | 16 | 22.0 -> 23.4 | 1.4 [-14.8, 29.8] | 10.4 [-2.0, 20.8] |
| tdm_n12_orig_gt | bowl | 15 | 20.5 -> 62.9 | 42.3 [37.7, 65.0] | 41.2 [33.0, 53.1] |
| tdm_n12_orig_gt | crowded | 31 | 21.5 -> 49.3 | 27.8 [2.2, 45.4] | 25.3 [13.0, 35.9] |
| tdm_n12_orig_gt | small (GT vol tertile 1) | 11 | 30.1 -> 73.5 | 43.4 [11.7, 56.6] | 42.7 [31.5, 50.2] |
| tdm_n12_orig_gt | medium (tertile 2) | 10 | 14.3 -> 34.3 | 20.0 [-15.9, 41.2] | 13.9 [-7.7, 32.1] |
| tdm_n12_orig_gt | large (tertile 3) | 10 | 14.8 -> 19.4 | 4.6 [-14.3, 61.2] | 17.4 [0.6, 37.5] |
| tdm_n48_orig_gt | all | 31 | 21.5 -> 20.0 | -1.5 [-9.1, 22.5] | 6.8 [-2.8, 15.9] |
| tdm_n48_orig_gt | plate | 16 | 22.0 -> 16.1 | -5.9 [-17.6, 31.7] | 6.5 [-9.4, 21.7] |
| tdm_n48_orig_gt | bowl | 15 | 20.5 -> 27.8 | 7.3 [-3.9, 21.9] | 7.1 [1.5, 15.9] |
| tdm_n48_orig_gt | crowded | 31 | 21.5 -> 20.0 | -1.5 [-9.1, 22.5] | 6.8 [-2.8, 15.9] |
| tdm_n48_orig_gt | small (GT vol tertile 1) | 11 | 30.1 -> 33.5 | 3.4 [-35.3, 13.0] | -3.8 [-26.4, 11.9] |
| tdm_n48_orig_gt | medium (tertile 2) | 10 | 14.3 -> 16.1 | 1.7 [-9.8, 9.0] | 7.5 [1.8, 17.0] |
| tdm_n48_orig_gt | large (tertile 3) | 10 | 14.8 -> 44.3 | 29.5 [-15.8, 48.7] | 17.8 [3.3, 30.4] |
| tdm_n96_orig_gt | all | 31 | 21.5 -> 24.3 | 2.7 [-9.6, 27.1] | 10.0 [-0.8, 21.8] |
| tdm_n96_orig_gt | plate | 16 | 22.0 -> 28.7 | 6.7 [-17.2, 42.2] | 11.1 [-6.2, 30.5] |
| tdm_n96_orig_gt | bowl | 15 | 20.5 -> 24.3 | 3.7 [-7.5, 22.6] | 8.9 [0.5, 20.1] |
| tdm_n96_orig_gt | crowded | 31 | 21.5 -> 24.3 | 2.7 [-9.6, 27.1] | 10.0 [-0.8, 21.8] |
| tdm_n96_orig_gt | small (GT vol tertile 1) | 11 | 30.1 -> 33.4 | 3.3 [-33.7, 14.9] | -0.2 [-24.2, 16.9] |
| tdm_n96_orig_gt | medium (tertile 2) | 10 | 14.3 -> 13.0 | -1.3 [-12.2, 16.8] | 9.0 [3.2, 20.7] |
| tdm_n96_orig_gt | large (tertile 3) | 10 | 14.8 -> 47.9 | 33.1 [-15.1, 58.0] | 22.3 [4.8, 37.5] |
