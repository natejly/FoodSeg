All arms are summarised on the 6 scenes every arm has. Arms in --unpaired (tdmnp_n12_gt, tdmnp_n24_gt, tdmnp_n48_gt, tdmnp_n96_gt) use another pose source and are not sensor comparisons.

GT volume tertile cut points: 27.9 / 35.3 mL; crowded = scene number >= 903030. APE %, median [95 % scene-clustered bootstrap CI].

## raw: uncorrected pipeline volume

| arm | n items / scenes | strict item median APE | per-name median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|---|
| tdmnp_n12_gt | 19 / 6 | 86.0 [47.6, 99.1] | 80.5 [47.6, 100.0] | -74.5 [-93.9, -32.4] | 56.1 [25.0, 98.6] | -56.1 [-98.6, -25.0] | 10.5 |
| tdmnp_n24_gt | 19 / 6 | 65.0 [36.4, 84.7] | 59.4 [36.4, 67.0] | -59.6 [-77.3, 11.0] | 42.2 [16.3, 62.0] | -42.2 [-62.0, 16.3] | 0.0 |
| tdmnp_n48_gt | 19 / 6 | 58.2 [21.7, 100.0] | 54.3 [21.8, 100.0] | -40.2 [-94.5, 21.6] | 85.9 [12.4, 99.4] | -11.2 [-90.3, 95.0] | 0.0 |
| tdmnp_n96_gt | 19 / 6 | 66.9 [44.5, 96.5] | 66.9 [44.5, 100.0] | -61.8 [-68.2, -5.8] | 64.8 [38.1, 183.2] | -54.2 [-70.4, 161.5] | 0.0 |
| tdm_n24_resc_gt | 19 / 6 | 23.5 [5.7, 70.6] | 24.2 [14.4, 66.6] | 14.4 [0.1, 70.6] | 17.8 [3.7, 67.7] | 9.2 [-27.7, 49.1] | 0.0 |

Paired difference vs tdm_n24_resc_gt (arm - base; negative = arm better), strict item APE, by split:

| arm | split | n | median base -> arm | delta of medians | mean per-item delta |
|---|---|---|---|---|---|

## corr: frozen learned correction (trained on LiDAR-simulated scans; off-distribution for TrueDepth)

| arm | n items / scenes | strict item median APE | per-name median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|---|
| tdmnp_n12_gt | 19 / 6 | 70.0 [49.9, 100.0] | 70.2 [45.3, 100.0] | -32.1 [-67.9, 69.5] | 30.5 [17.6, 90.6] | 17.6 [-90.6, 30.5] | 10.5 |
| tdmnp_n24_gt | 19 / 6 | 69.7 [31.3, 139.6] | 60.1 [31.3, 139.6] | -6.0 [-48.0, 139.6] | 23.8 [3.6, 142.8] | 17.1 [-10.4, 142.8] | 0.0 |
| tdmnp_n48_gt | 19 / 6 | 55.5 [26.3, 116.1] | 71.4 [26.3, 159.7] | 20.2 [-86.7, 116.1] | 64.0 [10.3, 195.5] | 15.1 [-55.3, 195.5] | 0.0 |
| tdmnp_n96_gt | 19 / 6 | 50.3 [43.2, 93.8] | 52.6 [44.7, 94.4] | -43.1 [-54.9, 4.7] | 54.4 [34.1, 210.4] | -40.4 [-57.3, 201.2] | 0.0 |
| tdm_n24_resc_gt | 19 / 6 | 17.3 [6.4, 37.6] | 13.9 [6.4, 37.6] | -1.4 [-12.4, 37.6] | 13.9 [2.6, 41.6] | -6.4 [-26.3, 25.4] | 0.0 |

Paired difference vs tdm_n24_resc_gt (arm - base; negative = arm better), strict item APE, by split:

| arm | split | n | median base -> arm | delta of medians | mean per-item delta |
|---|---|---|---|---|---|
