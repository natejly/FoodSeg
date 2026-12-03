All arms are summarised on the 11 scenes every arm has. Arms in --unpaired (tdmnp_n12_gt, tdmnp_n24_gt, tdmnp_n48_gt, tdmnp_n96_gt) use another pose source and are not sensor comparisons.

GT volume tertile cut points: 37.4 / 54.9 mL; crowded = scene number >= 903030. APE %, median [95 % scene-clustered bootstrap CI].

## raw: uncorrected pipeline volume

| arm | n items / scenes | strict item median APE | per-name median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|---|
| tdmnp_n12_gt | 31 / 11 | 60.8 [29.3, 81.8] | 66.0 [41.7, 81.8] | -48.5 [-70.6, -5.4] | 45.7 [28.9, 65.0] | -45.7 [-65.0, -8.3] | 6.5 |
| tdmnp_n24_gt | 31 / 11 | 42.4 [28.9, 60.2] | 53.3 [33.3, 60.2] | 11.5 [-36.9, 54.3] | 53.4 [22.0, 106.2] | -0.3 [-41.7, 106.2] | 0.0 |
| tdmnp_n48_gt | 31 / 11 | 27.9 [17.7, 46.1] | 36.2 [17.7, 47.3] | -7.6 [-36.2, 2.8] | 29.0 [2.2, 90.5] | 2.2 [-25.4, 30.8] | 0.0 |
| tdmnp_n96_gt | 31 / 11 | 23.4 [16.1, 30.6] | 21.4 [16.1, 34.0] | 11.4 [3.6, 23.4] | 22.1 [3.4, 30.2] | 18.7 [-3.4, 24.1] | 0.0 |
| tdm_n24_resc_gt | 31 / 11 | 27.4 [13.8, 41.7] | 27.6 [18.6, 41.7] | 18.6 [3.6, 38.1] | 24.4 [16.0, 36.5] | 17.6 [6.1, 36.5] | 0.0 |

Paired difference vs tdm_n24_resc_gt (arm - base; negative = arm better), strict item APE, by split:

| arm | split | n | median base -> arm | delta of medians | mean per-item delta |
|---|---|---|---|---|---|

## corr: frozen learned correction (trained on LiDAR-simulated scans; off-distribution for TrueDepth)

| arm | n items / scenes | strict item median APE | per-name median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|---|
| tdmnp_n12_gt | 31 / 11 | 36.8 [29.6, 56.0] | 39.1 [34.2, 56.3] | -3.4 [-34.4, 28.4] | 25.8 [14.3, 100.0] | 14.3 [-31.7, 25.8] | 6.5 |
| tdmnp_n24_gt | 31 / 11 | 77.5 [34.2, 189.7] | 99.7 [34.2, 196.6] | 77.5 [34.2, 189.7] | 80.8 [18.1, 188.7] | 80.8 [18.1, 188.7] | 0.0 |
| tdmnp_n48_gt | 31 / 11 | 25.9 [12.0, 41.8] | 25.9 [12.0, 41.8] | -0.6 [-16.4, 23.8] | 27.9 [3.3, 88.3] | -1.1 [-25.2, 28.4] | 0.0 |
| tdmnp_n96_gt | 31 / 11 | 16.1 [10.8, 21.0] | 16.1 [10.8, 22.5] | -6.2 [-15.9, 8.5] | 15.3 [6.5, 22.6] | -10.7 [-22.6, 6.5] | 0.0 |
| tdm_n24_resc_gt | 31 / 11 | 12.4 [5.8, 23.6] | 12.4 [5.8, 23.8] | 4.2 [-1.6, 11.6] | 6.6 [2.2, 15.7] | 1.7 [-6.6, 10.1] | 0.0 |

Paired difference vs tdm_n24_resc_gt (arm - base; negative = arm better), strict item APE, by split:

| arm | split | n | median base -> arm | delta of medians | mean per-item delta |
|---|---|---|---|---|---|
