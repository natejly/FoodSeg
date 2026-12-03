All arms are summarised on the 57 scenes every arm has. Arms in --unpaired (none) use another pose source and are not sensor comparisons.

GT volume tertile cut points: 30.3 / 46.6 mL; crowded = scene number >= 903030. APE %, median [95 % scene-clustered bootstrap CI].

## raw: uncorrected pipeline volume

| arm | n items / scenes | strict item median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|
| lidar_sam | 172 / 57 | 17.1 [12.9, 22.2] | 15.9 [10.2, 21.9] | 16.7 [8.4, 23.3] | 16.7 [8.4, 23.3] | 0.0 |
| td_sam | 172 / 57 | 16.3 [12.2, 22.7] | 14.1 [7.9, 21.9] | 15.6 [8.8, 21.8] | 14.9 [7.9, 21.8] | 0.0 |
| tdm_sam | 172 / 57 | 21.7 [15.0, 26.9] | 16.1 [8.9, 24.2] | 20.1 [12.6, 27.5] | 15.3 [10.1, 27.4] | 0.0 |
| tdclean_sam | 172 / 57 | 11.8 [8.5, 17.2] | 8.2 [3.0, 16.2] | 10.1 [5.9, 14.2] | 10.0 [2.0, 14.2] | 0.0 |
| lidclean_sam | 172 / 57 | 13.0 [10.8, 17.0] | 8.3 [-1.4, 15.5] | 9.3 [7.7, 13.7] | 4.3 [-0.1, 13.7] | 0.0 |

Paired difference vs lidar_sam (arm - base; negative = arm better), strict item APE, by split:

| arm | split | n | median base -> arm | delta of medians | mean per-item delta |
|---|---|---|---|---|---|
| td_sam | all | 172 | 17.1 -> 16.3 | -0.8 [-3.9, 4.0] | -0.4 [-2.9, 2.0] |
| td_sam | plate | 98 | 11.5 -> 9.6 | -1.9 [-4.6, 3.6] | -0.4 [-3.6, 2.6] |
| td_sam | bowl | 74 | 35.2 -> 30.8 | -4.4 [-10.6, 4.2] | -0.3 [-4.6, 3.4] |
| td_sam | sparse | 82 | 20.6 -> 19.6 | -1.0 [-5.6, 3.8] | -0.3 [-3.6, 2.7] |
| td_sam | crowded | 90 | 13.6 -> 14.5 | 0.9 [-5.3, 6.3] | -0.4 [-4.3, 3.1] |
| td_sam | small (GT vol tertile 1) | 58 | 20.2 -> 21.6 | 1.4 [-7.0, 6.2] | -1.1 [-6.2, 3.6] |
| td_sam | medium (tertile 2) | 57 | 13.2 -> 13.9 | 0.6 [-6.6, 5.0] | -1.2 [-4.5, 2.4] |
| td_sam | large (tertile 3) | 57 | 17.2 -> 15.2 | -2.0 [-7.5, 5.9] | 1.1 [-1.0, 3.0] |
| tdm_sam | all | 172 | 17.1 -> 21.7 | 4.6 [-0.4, 9.2] | 2.7 [-0.1, 5.7] |
| tdm_sam | plate | 98 | 11.5 -> 13.5 | 2.0 [-1.3, 8.2] | 3.9 [0.2, 8.0] |
| tdm_sam | bowl | 74 | 35.2 -> 33.6 | -1.5 [-6.0, 6.6] | 1.1 [-3.2, 5.1] |
| tdm_sam | sparse | 82 | 20.6 -> 22.2 | 1.5 [-3.1, 6.0] | 1.8 [-0.9, 4.2] |
| tdm_sam | crowded | 90 | 13.6 -> 19.0 | 5.3 [-3.5, 12.9] | 3.5 [-1.3, 8.7] |
| tdm_sam | small (GT vol tertile 1) | 58 | 20.2 -> 23.0 | 2.8 [-3.7, 8.0] | 0.9 [-3.8, 5.3] |
| tdm_sam | medium (tertile 2) | 57 | 13.2 -> 23.4 | 10.2 [-0.9, 14.6] | 5.6 [0.1, 11.9] |
| tdm_sam | large (tertile 3) | 57 | 17.2 -> 12.8 | -4.4 [-9.5, 10.3] | 1.6 [-1.6, 4.4] |
| tdclean_sam | all | 172 | 17.1 -> 11.8 | -5.3 [-9.5, -0.6] | -4.4 [-7.9, -0.9] |
| tdclean_sam | plate | 98 | 11.5 -> 7.4 | -4.1 [-7.3, 1.5] | -3.8 [-8.0, 0.2] |
| tdclean_sam | bowl | 74 | 35.2 -> 30.2 | -5.0 [-15.9, 3.5] | -5.1 [-11.1, 0.8] |
| tdclean_sam | sparse | 82 | 20.6 -> 12.4 | -8.2 [-12.9, 2.6] | -4.9 [-10.5, 0.2] |
| tdclean_sam | crowded | 90 | 13.6 -> 11.6 | -2.0 [-9.4, 3.0] | -3.8 [-8.4, 0.6] |
| tdclean_sam | small (GT vol tertile 1) | 58 | 20.2 -> 15.8 | -4.5 [-14.0, 1.6] | -4.7 [-10.6, 1.0] |
| tdclean_sam | medium (tertile 2) | 57 | 13.2 -> 10.8 | -2.4 [-8.7, 1.9] | -3.6 [-7.8, 0.9] |
| tdclean_sam | large (tertile 3) | 57 | 17.2 -> 9.8 | -7.4 [-14.0, 2.6] | -4.8 [-9.2, -0.7] |
| lidclean_sam | all | 172 | 17.1 -> 13.0 | -4.1 [-7.9, 0.1] | -4.0 [-6.9, -1.1] |
| lidclean_sam | plate | 98 | 11.5 -> 8.8 | -2.8 [-5.2, 2.9] | -3.3 [-7.4, 0.3] |
| lidclean_sam | bowl | 74 | 35.2 -> 26.5 | -8.7 [-13.9, 2.1] | -4.8 [-9.1, -0.4] |
| lidclean_sam | sparse | 82 | 20.6 -> 13.6 | -7.0 [-11.8, 1.1] | -4.1 [-8.5, 0.0] |
| lidclean_sam | crowded | 90 | 13.6 -> 12.7 | -0.9 [-7.4, 3.8] | -3.8 [-7.9, -0.1] |
| lidclean_sam | small (GT vol tertile 1) | 58 | 20.2 -> 16.6 | -3.6 [-11.9, 2.2] | -5.2 [-10.7, 0.1] |
| lidclean_sam | medium (tertile 2) | 57 | 13.2 -> 11.1 | -2.1 [-8.4, 2.2] | -3.5 [-7.6, 0.6] |
| lidclean_sam | large (tertile 3) | 57 | 17.2 -> 11.6 | -5.6 [-12.8, 2.9] | -3.2 [-6.3, 0.0] |

## corr: frozen learned correction (trained on LiDAR-simulated scans; off-distribution for TrueDepth)

| arm | n items / scenes | strict item median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|
| lidar_sam | 172 / 57 | 14.2 [10.1, 16.7] | 1.6 [-2.9, 7.4] | 11.3 [8.4, 15.0] | -0.6 [-4.4, 3.0] | 0.0 |
| td_sam | 172 / 57 | 13.1 [11.1, 16.3] | -0.4 [-5.1, 7.4] | 15.4 [11.0, 18.2] | -3.8 [-9.0, 6.8] | 0.0 |
| tdm_sam | 172 / 57 | 14.2 [11.9, 16.9] | 1.3 [-3.1, 8.1] | 13.5 [10.7, 17.2] | -1.0 [-5.3, 7.4] | 0.0 |
| tdclean_sam | 172 / 57 | 11.9 [9.9, 14.1] | -2.5 [-6.7, 0.8] | 9.7 [7.5, 14.5] | -2.9 [-7.2, 2.6] | 0.0 |
| lidclean_sam | 172 / 57 | 11.8 [10.0, 13.7] | -2.1 [-5.5, 1.3] | 11.9 [8.5, 14.5] | -3.2 [-6.2, 4.4] | 0.0 |

Paired difference vs lidar_sam (arm - base; negative = arm better), strict item APE, by split:

| arm | split | n | median base -> arm | delta of medians | mean per-item delta |
|---|---|---|---|---|---|
| td_sam | all | 172 | 14.2 -> 13.1 | -1.2 [-3.4, 3.5] | 0.0 [-1.7, 1.7] |
| td_sam | plate | 98 | 8.8 -> 11.6 | 2.7 [-0.1, 5.4] | 0.6 [-1.4, 2.5] |
| td_sam | bowl | 74 | 20.5 -> 19.5 | -1.0 [-8.4, 4.7] | -0.8 [-3.6, 2.4] |
| td_sam | sparse | 82 | 14.8 -> 12.9 | -1.9 [-4.8, 3.8] | -0.7 [-2.8, 1.4] |
| td_sam | crowded | 90 | 13.8 -> 13.9 | 0.0 [-4.1, 6.1] | 0.7 [-1.9, 3.3] |
| td_sam | small (GT vol tertile 1) | 58 | 15.4 -> 11.2 | -4.2 [-8.9, 4.1] | -0.7 [-3.9, 2.8] |
| td_sam | medium (tertile 2) | 57 | 10.3 -> 11.8 | 1.5 [-4.1, 4.8] | -0.5 [-3.2, 2.2] |
| td_sam | large (tertile 3) | 57 | 14.0 -> 16.9 | 2.9 [-1.8, 9.4] | 1.3 [-1.4, 4.1] |
| tdm_sam | all | 172 | 14.2 -> 14.2 | 0.0 [-2.4, 4.1] | 0.1 [-2.5, 2.7] |
| tdm_sam | plate | 98 | 8.8 -> 11.8 | 2.9 [-1.4, 6.4] | 1.5 [-1.3, 4.7] |
| tdm_sam | bowl | 74 | 20.5 -> 17.7 | -2.8 [-9.3, 4.5] | -1.7 [-6.2, 2.6] |
| tdm_sam | sparse | 82 | 14.8 -> 14.3 | -0.5 [-3.0, 5.3] | -0.2 [-2.1, 1.8] |
| tdm_sam | crowded | 90 | 13.8 -> 14.2 | 0.4 [-4.6, 6.0] | 0.3 [-4.4, 5.0] |
| tdm_sam | small (GT vol tertile 1) | 58 | 15.4 -> 14.9 | -0.5 [-5.9, 4.5] | -0.0 [-3.1, 3.2] |
| tdm_sam | medium (tertile 2) | 57 | 10.3 -> 13.6 | 3.2 [-2.6, 7.3] | 1.7 [-2.5, 7.0] |
| tdm_sam | large (tertile 3) | 57 | 14.0 -> 16.1 | 2.1 [-4.1, 7.5] | -1.4 [-6.5, 2.6] |
| tdclean_sam | all | 172 | 14.2 -> 11.9 | -2.3 [-5.3, 2.5] | -3.1 [-6.4, 0.1] |
| tdclean_sam | plate | 98 | 8.8 -> 11.5 | 2.7 [-0.7, 5.5] | -1.0 [-3.8, 1.4] |
| tdclean_sam | bowl | 74 | 20.5 -> 12.5 | -8.1 [-16.8, 0.6] | -5.9 [-12.5, 0.7] |
| tdclean_sam | sparse | 82 | 14.8 -> 11.4 | -3.4 [-8.1, 3.1] | -2.6 [-6.7, 1.5] |
| tdclean_sam | crowded | 90 | 13.8 -> 13.3 | -0.6 [-5.9, 4.8] | -3.7 [-9.0, 1.1] |
| tdclean_sam | small (GT vol tertile 1) | 58 | 15.4 -> 13.2 | -2.1 [-11.0, 2.4] | -3.2 [-9.6, 2.6] |
| tdclean_sam | medium (tertile 2) | 57 | 10.3 -> 11.5 | 1.1 [-7.0, 5.1] | -2.8 [-6.3, 0.6] |
| tdclean_sam | large (tertile 3) | 57 | 14.0 -> 12.2 | -1.8 [-7.7, 4.6] | -3.5 [-8.8, 1.0] |
| lidclean_sam | all | 172 | 14.2 -> 11.8 | -2.4 [-5.1, 1.8] | -2.8 [-6.0, 0.1] |
| lidclean_sam | plate | 98 | 8.8 -> 10.9 | 2.1 [-2.0, 4.4] | -0.2 [-2.9, 2.3] |
| lidclean_sam | bowl | 74 | 20.5 -> 14.0 | -6.6 [-16.0, 0.1] | -6.3 [-12.6, -0.4] |
| lidclean_sam | sparse | 82 | 14.8 -> 12.4 | -2.3 [-5.6, 3.3] | -2.2 [-5.4, 1.1] |
| lidclean_sam | crowded | 90 | 13.8 -> 10.9 | -2.9 [-7.0, 2.9] | -3.4 [-9.0, 1.3] |
| lidclean_sam | small (GT vol tertile 1) | 58 | 15.4 -> 11.5 | -3.8 [-11.7, 3.3] | -3.4 [-9.7, 2.2] |
| lidclean_sam | medium (tertile 2) | 57 | 10.3 -> 11.4 | 1.1 [-4.3, 5.4] | -1.6 [-4.6, 1.3] |
| lidclean_sam | large (tertile 3) | 57 | 14.0 -> 12.2 | -1.8 [-7.1, 3.6] | -3.4 [-9.1, 1.0] |
