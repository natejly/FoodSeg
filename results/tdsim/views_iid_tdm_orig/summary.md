All arms are summarised on the 6 scenes every arm has. Arms in --unpaired (none) use another pose source and are not sensor comparisons.

GT volume tertile cut points: 27.9 / 35.3 mL; crowded = scene number >= 903030. APE %, median [95 % scene-clustered bootstrap CI].

## raw: uncorrected pipeline volume

| arm | n items / scenes | strict item median APE | per-name median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|---|
| tdm_n12_orig_gt | 19 / 6 | 36.4 [18.6, 96.1] | 39.8 [21.0, 96.1] | -24.4 [-79.6, 16.7] | 34.3 [10.7, 70.7] | -34.3 [-70.7, 10.7] | 10.5 |
| tdm_n24_orig_gt | 19 / 6 | 34.5 [10.2, 58.8] | 35.6 [11.5, 58.8] | -11.3 [-58.4, 17.3] | 47.0 [12.5, 60.6] | -21.4 [-59.7, 38.9] | 0.0 |
| tdm_n48_orig_gt | 19 / 6 | 26.0 [8.1, 66.2] | 34.2 [8.4, 68.1] | -12.1 [-50.9, 1.2] | 35.1 [14.0, 58.3] | -25.6 [-58.3, 23.5] | 0.0 |
| tdm_n96_orig_gt | 19 / 6 | 32.3 [21.0, 68.9] | 43.0 [21.0, 68.9] | -6.8 [-55.9, 27.2] | 41.2 [20.4, 62.0] | -5.8 [-62.0, 35.9] | 0.0 |

Paired difference vs tdm_n24_orig_gt (arm - base; negative = arm better), strict item APE, by split:

| arm | split | n | median base -> arm | delta of medians | mean per-item delta |
|---|---|---|---|---|---|
| tdm_n12_orig_gt | all | 19 | 34.5 -> 36.4 | 1.9 [-6.2, 41.1] | 6.8 [-9.1, 20.6] |
| tdm_n12_orig_gt | plate | 10 | 11.4 -> 19.8 | 8.4 [-3.8, 13.1] | 3.8 [-0.5, 10.1] |
| tdm_n12_orig_gt | bowl | 9 | 58.8 -> 79.6 | 20.8 [-29.1, 41.1] | 10.1 [-29.1, 31.5] |
| tdm_n12_orig_gt | crowded | 19 | 34.5 -> 36.4 | 1.9 [-6.2, 41.1] | 6.8 [-9.1, 20.6] |
| tdm_n12_orig_gt | small (GT vol tertile 1) | 7 | 35.9 -> 96.1 | 60.2 [-3.6, 60.8] | 23.5 [-2.0, 36.1] |
| tdm_n12_orig_gt | medium (tertile 2) | 6 | 11.4 -> 22.7 | 11.3 [1.0, 13.1] | 6.6 [1.0, 12.2] |
| tdm_n12_orig_gt | large (tertile 3) | 6 | 28.4 -> 28.8 | 0.4 [-20.2, 5.8] | -12.4 [-23.6, 1.8] |
| tdm_n48_orig_gt | all | 19 | 34.5 -> 26.0 | -8.5 [-26.2, 30.3] | -6.4 [-17.9, 7.1] |
| tdm_n48_orig_gt | plate | 10 | 11.4 -> 14.2 | 2.9 [-2.2, 14.7] | 1.5 [-1.2, 6.8] |
| tdm_n48_orig_gt | bowl | 9 | 58.8 -> 50.9 | -7.9 [-32.0, 21.3] | -15.1 [-32.0, 21.3] |
| tdm_n48_orig_gt | crowded | 19 | 34.5 -> 26.0 | -8.5 [-26.2, 30.3] | -6.4 [-17.9, 7.1] |
| tdm_n48_orig_gt | small (GT vol tertile 1) | 7 | 35.9 -> 36.5 | 0.6 [-33.2, 32.2] | -11.2 [-26.3, 24.5] |
| tdm_n48_orig_gt | medium (tertile 2) | 6 | 11.4 -> 19.1 | 7.7 [-5.0, 14.7] | 1.1 [-4.4, 9.6] |
| tdm_n48_orig_gt | large (tertile 3) | 6 | 28.4 -> 24.1 | -4.3 [-18.1, 10.3] | -8.2 [-23.4, 6.7] |
| tdm_n96_orig_gt | all | 19 | 34.5 -> 32.3 | -2.2 [-22.4, 33.0] | 0.3 [-10.6, 12.2] |
| tdm_n96_orig_gt | plate | 10 | 11.4 -> 19.7 | 8.3 [-9.6, 9.7] | 5.6 [-6.3, 15.2] |
| tdm_n96_orig_gt | bowl | 9 | 58.8 -> 55.9 | -2.9 [-8.1, 22.1] | -5.6 [-15.6, 22.1] |
| tdm_n96_orig_gt | crowded | 19 | 34.5 -> 32.3 | -2.2 [-22.4, 33.0] | 0.3 [-10.6, 12.2] |
| tdm_n96_orig_gt | small (GT vol tertile 1) | 7 | 35.9 -> 35.7 | -0.2 [-25.8, 33.0] | -4.8 [-17.3, 24.9] |
| tdm_n96_orig_gt | medium (tertile 2) | 6 | 11.4 -> 38.1 | 26.8 [-4.6, 38.8] | 6.8 [-4.6, 16.6] |
| tdm_n96_orig_gt | large (tertile 3) | 6 | 28.4 -> 24.7 | -3.8 [-9.6, 14.5] | -0.3 [-7.6, 9.4] |

## corr: frozen learned correction (trained on LiDAR-simulated scans; off-distribution for TrueDepth)

| arm | n items / scenes | strict item median APE | per-name median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|---|
| tdm_n12_orig_gt | 19 / 6 | 54.5 [23.0, 88.6] | 50.1 [23.0, 90.5] | 10.3 [-54.5, 53.8] | 37.0 [6.2, 77.2] | 6.2 [-60.4, 53.8] | 10.5 |
| tdm_n24_orig_gt | 19 / 6 | 31.6 [8.2, 37.1] | 33.2 [8.0, 38.3] | -8.2 [-35.9, 19.9] | 23.4 [0.8, 84.6] | -5.2 [-43.1, 60.6] | 0.0 |
| tdm_n48_orig_gt | 19 / 6 | 31.2 [9.6, 47.6] | 29.4 [5.9, 47.6] | -29.1 [-45.2, -3.6] | 37.4 [11.2, 50.1] | -34.4 [-50.1, 14.0] | 0.0 |
| tdm_n96_orig_gt | 19 / 6 | 23.3 [7.8, 61.6] | 36.6 [7.4, 67.9] | -17.2 [-61.6, 5.6] | 34.6 [0.2, 67.0] | -21.0 [-67.0, 13.8] | 0.0 |

Paired difference vs tdm_n24_orig_gt (arm - base; negative = arm better), strict item APE, by split:

| arm | split | n | median base -> arm | delta of medians | mean per-item delta |
|---|---|---|---|---|---|
| tdm_n12_orig_gt | all | 19 | 31.6 -> 54.5 | 22.9 [-9.8, 51.9] | 12.5 [-33.8, 37.3] |
| tdm_n12_orig_gt | plate | 10 | 10.1 -> 44.0 | 33.9 [-2.8, 47.5] | 28.9 [6.0, 51.0] |
| tdm_n12_orig_gt | bowl | 9 | 37.1 -> 86.7 | 49.6 [-98.9, 49.6] | -5.8 [-98.9, 37.0] |
| tdm_n12_orig_gt | crowded | 19 | 31.6 -> 54.5 | 22.9 [-9.8, 51.9] | 12.5 [-33.8, 37.3] |
| tdm_n12_orig_gt | small (GT vol tertile 1) | 7 | 34.8 -> 86.7 | 51.9 [-10.0, 55.7] | 34.3 [2.6, 47.0] |
| tdm_n12_orig_gt | medium (tertile 2) | 6 | 19.9 -> 54.2 | 34.3 [1.4, 34.8] | 25.8 [1.4, 42.9] |
| tdm_n12_orig_gt | large (tertile 3) | 6 | 30.9 -> 17.6 | -13.3 [-30.5, 74.7] | -26.4 [-74.9, 38.4] |
| tdm_n48_orig_gt | all | 19 | 31.6 -> 31.2 | -0.3 [-12.8, 13.4] | -7.0 [-39.0, 9.1] |
| tdm_n48_orig_gt | plate | 10 | 10.1 -> 20.8 | 10.7 [-3.6, 13.4] | 6.9 [-2.8, 9.6] |
| tdm_n48_orig_gt | bowl | 9 | 37.1 -> 47.6 | 10.5 [-102.8, 14.3] | -22.5 [-102.8, 14.3] |
| tdm_n48_orig_gt | crowded | 19 | 31.6 -> 31.2 | -0.3 [-12.8, 13.4] | -7.0 [-39.0, 9.1] |
| tdm_n48_orig_gt | small (GT vol tertile 1) | 7 | 34.8 -> 33.3 | -1.5 [-3.9, 21.0] | -4.7 [-11.0, 14.8] |
| tdm_n48_orig_gt | medium (tertile 2) | 6 | 19.9 -> 23.7 | 3.8 [-2.9, 20.6] | 7.2 [0.6, 20.6] |
| tdm_n48_orig_gt | large (tertile 3) | 6 | 30.9 -> 35.3 | 4.4 [-25.7, 32.5] | -24.0 [-73.3, 23.9] |
| tdm_n96_orig_gt | all | 19 | 31.6 -> 23.3 | -8.2 [-12.6, 26.8] | -7.3 [-43.0, 13.9] |
| tdm_n96_orig_gt | plate | 10 | 10.1 -> 8.9 | -1.1 [-7.3, 2.5] | -0.9 [-4.3, 5.2] |
| tdm_n96_orig_gt | bowl | 9 | 37.1 -> 58.8 | 21.7 [-117.0, 41.2] | -14.3 [-117.0, 41.2] |
| tdm_n96_orig_gt | crowded | 19 | 31.6 -> 23.3 | -8.2 [-12.6, 26.8] | -7.3 [-43.0, 13.9] |
| tdm_n96_orig_gt | small (GT vol tertile 1) | 7 | 34.8 -> 44.5 | 9.7 [-9.7, 30.8] | 4.7 [-1.4, 22.7] |
| tdm_n96_orig_gt | medium (tertile 2) | 6 | 19.9 -> 10.9 | -9.0 [-9.0, 27.9] | 1.9 [-9.9, 27.9] |
| tdm_n96_orig_gt | large (tertile 3) | 6 | 30.9 -> 29.2 | -1.6 [-12.6, 51.6] | -30.4 [-87.5, 30.7] |
