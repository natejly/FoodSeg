All arms are summarised on the 6 scenes every arm has. Arms in --unpaired (none) use another pose source and are not sensor comparisons.

GT volume tertile cut points: 27.9 / 35.3 mL; crowded = scene number >= 903030. APE %, median [95 % scene-clustered bootstrap CI].

## raw: uncorrected pipeline volume

| arm | n items / scenes | strict item median APE | per-name median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|---|
| lidclean_n12_resc_gt | 19 / 6 | 17.8 [4.4, 43.1] | 18.6 [5.7, 43.1] | 14.7 [0.6, 43.1] | 14.7 [0.4, 38.0] | 14.7 [-0.4, 38.0] | 0.0 |
| lidclean_n24_resc_gt | 19 / 6 | 15.4 [3.5, 24.8] | 15.6 [9.5, 26.0] | 9.5 [-3.4, 19.3] | 14.0 [3.3, 42.9] | 9.2 [-28.9, 22.2] | 0.0 |
| lidclean_n48_resc_gt | 19 / 6 | 14.9 [5.2, 42.8] | 17.4 [8.4, 42.8] | 0.1 [-13.2, 42.7] | 14.4 [5.3, 57.6] | 3.2 [-40.0, 32.1] | 0.0 |
| lidclean_n96_resc_gt | 19 / 6 | 13.3 [2.8, 48.1] | 13.8 [11.0, 48.1] | 1.4 [-11.1, 45.7] | 13.0 [4.7, 59.0] | 3.9 [-38.6, 33.4] | 0.0 |

Paired difference vs lidclean_n24_resc_gt (arm - base; negative = arm better), strict item APE, by split:

| arm | split | n | median base -> arm | delta of medians | mean per-item delta |
|---|---|---|---|---|---|
| lidclean_n12_resc_gt | all | 19 | 15.4 -> 17.8 | 2.4 [-7.0, 19.7] | 4.1 [-2.5, 11.9] |
| lidclean_n12_resc_gt | plate | 10 | 7.6 -> 7.5 | -0.1 [-1.5, 2.0] | -0.6 [-3.2, 1.5] |
| lidclean_n12_resc_gt | bowl | 9 | 24.8 -> 43.1 | 18.3 [-9.3, 20.2] | 9.4 [-6.0, 18.0] |
| lidclean_n12_resc_gt | crowded | 19 | 15.4 -> 17.8 | 2.4 [-7.0, 19.7] | 4.1 [-2.5, 11.9] |
| lidclean_n12_resc_gt | small (GT vol tertile 1) | 7 | 24.8 -> 45.2 | 20.4 [0.5, 54.1] | 16.1 [1.2, 40.7] |
| lidclean_n12_resc_gt | medium (tertile 2) | 6 | 9.6 -> 14.2 | 4.6 [-2.2, 33.6] | 5.1 [-2.2, 33.6] |
| lidclean_n12_resc_gt | large (tertile 3) | 6 | 11.4 -> 5.0 | -6.5 [-66.2, 1.1] | -10.8 [-40.5, 1.9] |
| lidclean_n48_resc_gt | all | 19 | 15.4 -> 14.9 | -0.5 [-4.1, 23.4] | 5.2 [-2.3, 12.6] |
| lidclean_n48_resc_gt | plate | 10 | 7.6 -> 6.8 | -0.7 [-2.5, 2.4] | -0.8 [-4.1, 2.4] |
| lidclean_n48_resc_gt | bowl | 9 | 24.8 -> 42.8 | 18.0 [-5.0, 27.9] | 11.8 [-5.0, 16.8] |
| lidclean_n48_resc_gt | crowded | 19 | 15.4 -> 14.9 | -0.5 [-4.1, 23.4] | 5.2 [-2.3, 12.6] |
| lidclean_n48_resc_gt | small (GT vol tertile 1) | 7 | 24.8 -> 42.7 | 17.9 [0.1, 27.9] | 11.7 [1.7, 20.9] |
| lidclean_n48_resc_gt | medium (tertile 2) | 6 | 9.6 -> 6.8 | -2.7 [-10.5, 33.3] | 2.1 [-10.0, 33.3] |
| lidclean_n48_resc_gt | large (tertile 3) | 6 | 11.4 -> 13.7 | 2.3 [-5.6, 7.8] | 0.6 [-3.0, 5.2] |
| lidclean_n96_resc_gt | all | 19 | 15.4 -> 13.3 | -2.1 [-6.5, 26.4] | 5.5 [-3.3, 14.7] |
| lidclean_n96_resc_gt | plate | 10 | 7.6 -> 7.3 | -0.3 [-4.7, 1.3] | -1.7 [-6.6, 0.9] |
| lidclean_n96_resc_gt | bowl | 9 | 24.8 -> 48.1 | 23.3 [-5.1, 28.1] | 13.6 [-5.1, 20.4] |
| lidclean_n96_resc_gt | crowded | 19 | 15.4 -> 13.3 | -2.1 [-6.5, 26.4] | 5.5 [-3.3, 14.7] |
| lidclean_n96_resc_gt | small (GT vol tertile 1) | 7 | 24.8 -> 48.1 | 23.3 [0.7, 28.1] | 13.7 [0.9, 21.4] |
| lidclean_n96_resc_gt | medium (tertile 2) | 6 | 9.6 -> 7.3 | -2.3 [-13.4, 36.2] | 1.6 [-13.4, 36.2] |
| lidclean_n96_resc_gt | large (tertile 3) | 6 | 11.4 -> 12.9 | 1.5 [-6.5, 7.1] | -0.1 [-3.4, 4.4] |

## corr: frozen learned correction (trained on LiDAR-simulated scans; off-distribution for TrueDepth)

| arm | n items / scenes | strict item median APE | per-name median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|---|
| lidclean_n12_resc_gt | 19 / 6 | 28.5 [4.4, 47.7] | 26.8 [4.4, 53.1] | 28.5 [2.2, 47.7] | 22.5 [1.8, 70.3] | 22.5 [-1.8, 70.3] | 0.0 |
| lidclean_n24_resc_gt | 19 / 6 | 13.3 [7.5, 20.4] | 13.0 [7.5, 22.5] | -3.5 [-12.6, 12.8] | 12.5 [4.2, 23.5] | -5.5 [-23.5, 7.8] | 0.0 |
| lidclean_n48_resc_gt | 19 / 6 | 21.5 [8.9, 35.2] | 20.3 [8.9, 36.3] | -16.2 [-34.5, 9.2] | 26.6 [8.0, 51.1] | -20.8 [-51.1, 10.6] | 0.0 |
| lidclean_n96_resc_gt | 19 / 6 | 18.9 [9.6, 34.2] | 20.8 [9.6, 39.1] | -11.5 [-28.1, 18.9] | 25.5 [8.5, 55.5] | -18.7 [-52.6, 13.8] | 0.0 |

Paired difference vs lidclean_n24_resc_gt (arm - base; negative = arm better), strict item APE, by split:

| arm | split | n | median base -> arm | delta of medians | mean per-item delta |
|---|---|---|---|---|---|
| lidclean_n12_resc_gt | all | 19 | 13.3 -> 28.5 | 15.3 [-6.0, 29.9] | 19.7 [4.1, 44.1] |
| lidclean_n12_resc_gt | plate | 10 | 12.9 -> 7.9 | -5.0 [-6.8, -1.7] | 0.4 [-1.7, 2.8] |
| lidclean_n12_resc_gt | bowl | 9 | 13.3 -> 42.2 | 28.9 [23.9, 82.0] | 41.2 [25.6, 82.0] |
| lidclean_n12_resc_gt | crowded | 19 | 13.3 -> 28.5 | 15.3 [-6.0, 29.9] | 19.7 [4.1, 44.1] |
| lidclean_n12_resc_gt | small (GT vol tertile 1) | 7 | 13.7 -> 41.4 | 27.7 [-5.3, 163.2] | 38.7 [7.1, 121.1] |
| lidclean_n12_resc_gt | medium (tertile 2) | 6 | 12.5 -> 15.1 | 2.6 [-1.2, 34.6] | 8.1 [-2.7, 34.6] |
| lidclean_n12_resc_gt | large (tertile 3) | 6 | 12.1 -> 6.9 | -5.2 [-13.2, 42.3] | 9.3 [-10.2, 28.3] |
| lidclean_n48_resc_gt | all | 19 | 13.3 -> 21.5 | 8.3 [-1.6, 20.8] | 9.6 [4.5, 17.2] |
| lidclean_n48_resc_gt | plate | 10 | 12.9 -> 19.7 | 6.7 [-4.4, 20.8] | 7.9 [-1.1, 19.7] |
| lidclean_n48_resc_gt | bowl | 9 | 13.3 -> 22.8 | 9.5 [7.7, 28.1] | 11.4 [6.8, 26.6] |
| lidclean_n48_resc_gt | crowded | 19 | 13.3 -> 21.5 | 8.3 [-1.6, 20.8] | 9.6 [4.5, 17.2] |
| lidclean_n48_resc_gt | small (GT vol tertile 1) | 7 | 13.7 -> 22.8 | 9.0 [-2.6, 28.1] | 8.7 [-0.1, 20.4] |
| lidclean_n48_resc_gt | medium (tertile 2) | 6 | 12.5 -> 19.7 | 7.2 [-4.4, 18.8] | 7.4 [1.1, 18.8] |
| lidclean_n48_resc_gt | large (tertile 3) | 6 | 12.1 -> 26.9 | 14.9 [0.4, 25.2] | 12.8 [6.4, 21.5] |
| lidclean_n96_resc_gt | all | 19 | 13.3 -> 18.9 | 5.6 [1.4, 15.8] | 10.7 [4.1, 20.3] |
| lidclean_n96_resc_gt | plate | 10 | 12.9 -> 15.8 | 2.8 [-4.7, 13.6] | 5.0 [0.6, 12.1] |
| lidclean_n96_resc_gt | bowl | 9 | 13.3 -> 29.1 | 15.8 [6.2, 41.0] | 17.0 [7.0, 36.4] |
| lidclean_n96_resc_gt | crowded | 19 | 13.3 -> 18.9 | 5.6 [1.4, 15.8] | 10.7 [4.1, 20.3] |
| lidclean_n96_resc_gt | small (GT vol tertile 1) | 7 | 13.7 -> 29.1 | 15.3 [-6.1, 41.0] | 13.4 [-3.1, 29.3] |
| lidclean_n96_resc_gt | medium (tertile 2) | 6 | 12.5 -> 15.8 | 3.3 [1.7, 10.1] | 5.9 [2.8, 10.1] |
| lidclean_n96_resc_gt | large (tertile 3) | 6 | 12.1 -> 23.2 | 11.1 [1.5, 31.7] | 12.3 [5.7, 22.5] |
