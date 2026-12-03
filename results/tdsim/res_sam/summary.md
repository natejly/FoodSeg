All arms are summarised on the 57 scenes every arm has. Arms in --unpaired (none) use another pose source and are not sensor comparisons.

GT volume tertile cut points: 30.3 / 46.6 mL; crowded = scene number >= 903030. APE %, median [95 % scene-clustered bootstrap CI].

## raw: uncorrected pipeline volume

| arm | n items / scenes | strict item median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|
| lidclean_sam | 172 / 57 | 13.0 [10.8, 17.0] | 8.3 [-1.4, 15.5] | 9.3 [7.7, 13.7] | 4.3 [-0.1, 13.7] | 0.0 |
| tdclean_sam | 172 / 57 | 11.8 [8.5, 17.2] | 8.2 [3.0, 16.2] | 10.1 [5.9, 14.2] | 10.0 [2.0, 14.2] | 0.0 |

Paired difference vs lidclean_sam (arm - base; negative = arm better), strict item APE, by split:

| arm | split | n | median base -> arm | delta of medians | mean per-item delta |
|---|---|---|---|---|---|
| tdclean_sam | all | 172 | 13.0 -> 11.8 | -1.2 [-3.4, 1.7] | -0.4 [-2.5, 1.7] |
| tdclean_sam | plate | 98 | 8.8 -> 7.4 | -1.3 [-3.9, 0.7] | -0.5 [-2.1, 1.4] |
| tdclean_sam | bowl | 74 | 26.5 -> 30.2 | 3.7 [-6.3, 7.9] | -0.3 [-4.6, 3.9] |
| tdclean_sam | sparse | 82 | 13.6 -> 12.4 | -1.2 [-4.7, 3.9] | -0.8 [-4.1, 1.5] |
| tdclean_sam | crowded | 90 | 12.7 -> 11.6 | -1.1 [-4.1, 2.0] | -0.0 [-2.6, 3.4] |
| tdclean_sam | small (GT vol tertile 1) | 58 | 16.6 -> 15.8 | -0.8 [-5.9, 2.5] | 0.5 [-2.6, 4.3] |
| tdclean_sam | medium (tertile 2) | 57 | 11.1 -> 10.8 | -0.3 [-3.8, 3.2] | -0.1 [-2.6, 2.4] |
| tdclean_sam | large (tertile 3) | 57 | 11.6 -> 9.8 | -1.8 [-4.8, 3.7] | -1.6 [-4.6, 0.7] |

## corr: frozen learned correction (trained on LiDAR-simulated scans; off-distribution for TrueDepth)

| arm | n items / scenes | strict item median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|
| lidclean_sam | 172 / 57 | 11.8 [10.0, 13.7] | -2.1 [-5.5, 1.3] | 11.9 [8.5, 14.5] | -3.2 [-6.2, 4.4] | 0.0 |
| tdclean_sam | 172 / 57 | 11.9 [9.9, 14.1] | -2.5 [-6.7, 0.8] | 9.7 [7.5, 14.5] | -2.9 [-7.2, 2.6] | 0.0 |

Paired difference vs lidclean_sam (arm - base; negative = arm better), strict item APE, by split:

| arm | split | n | median base -> arm | delta of medians | mean per-item delta |
|---|---|---|---|---|---|
| tdclean_sam | all | 172 | 11.8 -> 11.9 | 0.1 [-1.6, 2.1] | -0.3 [-1.8, 1.1] |
| tdclean_sam | plate | 98 | 10.9 -> 11.5 | 0.6 [-1.0, 3.0] | -0.9 [-2.6, 0.9] |
| tdclean_sam | bowl | 74 | 14.0 -> 12.5 | -1.5 [-5.3, 2.9] | 0.4 [-2.0, 2.6] |
| tdclean_sam | sparse | 82 | 12.4 -> 11.4 | -1.0 [-4.3, 1.3] | -0.4 [-2.6, 1.6] |
| tdclean_sam | crowded | 90 | 10.9 -> 13.3 | 2.4 [-1.0, 4.8] | -0.2 [-2.1, 1.6] |
| tdclean_sam | small (GT vol tertile 1) | 58 | 11.5 -> 13.2 | 1.7 [-6.0, 5.5] | 0.3 [-3.0, 3.2] |
| tdclean_sam | medium (tertile 2) | 57 | 11.4 -> 11.5 | 0.0 [-4.6, 2.3] | -1.2 [-3.1, 1.0] |
| tdclean_sam | large (tertile 3) | 57 | 12.2 -> 12.2 | 0.1 [-3.1, 3.5] | -0.0 [-1.9, 1.7] |
