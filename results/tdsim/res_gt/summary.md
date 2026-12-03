All arms are summarised on the 57 scenes every arm has. Arms in --unpaired (none) use another pose source and are not sensor comparisons.

GT volume tertile cut points: 30.3 / 46.6 mL; crowded = scene number >= 903030. APE %, median [95 % scene-clustered bootstrap CI].

## raw: uncorrected pipeline volume

| arm | n items / scenes | strict item median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|
| lidclean_gt | 172 / 57 | 13.2 [10.2, 17.7] | 9.1 [2.2, 17.1] | 9.0 [7.2, 13.9] | 7.9 [1.7, 13.9] | 0.0 |
| tdclean_gt | 172 / 57 | 12.3 [9.3, 17.6] | 8.8 [3.4, 17.3] | 10.3 [6.7, 14.7] | 9.3 [3.6, 14.7] | 0.0 |

Paired difference vs lidclean_gt (arm - base; negative = arm better), strict item APE, by split:

| arm | split | n | median base -> arm | delta of medians | mean per-item delta |
|---|---|---|---|---|---|
| tdclean_gt | all | 172 | 13.2 -> 12.3 | -0.9 [-3.6, 1.9] | -0.3 [-2.5, 1.9] |
| tdclean_gt | plate | 98 | 8.0 -> 8.1 | 0.0 [-2.8, 1.8] | 0.2 [-1.3, 2.1] |
| tdclean_gt | bowl | 74 | 26.0 -> 29.1 | 3.1 [-6.2, 8.2] | -1.0 [-5.5, 3.3] |
| tdclean_gt | sparse | 82 | 13.7 -> 12.2 | -1.5 [-5.4, 3.4] | -1.3 [-4.4, 0.8] |
| tdclean_gt | crowded | 90 | 13.0 -> 12.3 | -0.7 [-4.2, 2.9] | 0.6 [-2.2, 4.3] |
| tdclean_gt | small (GT vol tertile 1) | 58 | 17.3 -> 16.0 | -1.3 [-6.2, 2.7] | 0.4 [-2.6, 4.0] |
| tdclean_gt | medium (tertile 2) | 57 | 10.9 -> 10.1 | -0.8 [-4.5, 2.7] | -0.6 [-3.1, 2.0] |
| tdclean_gt | large (tertile 3) | 57 | 12.1 -> 10.6 | -1.5 [-4.3, 4.3] | -0.8 [-3.9, 1.6] |

## corr: frozen learned correction (trained on LiDAR-simulated scans; off-distribution for TrueDepth)

| arm | n items / scenes | strict item median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|
| lidclean_gt | 172 / 57 | 12.0 [9.9, 13.7] | -1.0 [-5.5, 3.5] | 11.5 [7.8, 17.0] | -1.4 [-5.3, 2.4] | 0.0 |
| tdclean_gt | 172 / 57 | 11.7 [9.6, 14.6] | -1.8 [-6.3, 1.5] | 10.5 [9.0, 14.7] | -0.9 [-9.0, 2.8] | 0.0 |

Paired difference vs lidclean_gt (arm - base; negative = arm better), strict item APE, by split:

| arm | split | n | median base -> arm | delta of medians | mean per-item delta |
|---|---|---|---|---|---|
| tdclean_gt | all | 172 | 12.0 -> 11.7 | -0.3 [-1.9, 1.6] | -0.9 [-2.1, 0.2] |
| tdclean_gt | plate | 98 | 10.7 -> 11.3 | 0.7 [-1.3, 2.4] | -0.8 [-2.1, 0.5] |
| tdclean_gt | bowl | 74 | 13.6 -> 14.8 | 1.2 [-5.2, 3.5] | -1.1 [-3.2, 1.0] |
| tdclean_gt | sparse | 82 | 11.6 -> 11.3 | -0.2 [-2.8, 1.4] | -1.4 [-3.2, 0.3] |
| tdclean_gt | crowded | 90 | 12.4 -> 12.9 | 0.5 [-3.0, 3.4] | -0.5 [-1.9, 1.1] |
| tdclean_gt | small (GT vol tertile 1) | 58 | 12.4 -> 12.4 | 0.1 [-4.2, 4.6] | -1.3 [-4.4, 1.4] |
| tdclean_gt | medium (tertile 2) | 57 | 11.7 -> 11.2 | -0.5 [-3.6, 1.5] | -1.2 [-2.8, 0.4] |
| tdclean_gt | large (tertile 3) | 57 | 12.6 -> 13.1 | 0.4 [-2.9, 4.6] | -0.2 [-1.8, 1.3] |
