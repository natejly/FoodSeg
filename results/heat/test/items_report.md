# TEST (frozen): H3 vs H0 / G0, volseg scorer

scenes with every arm: 29 (0 sparse pilot, 29 crowded); errors/missing per arm: sam_B_raw: 0/0; seg_G0_raw: 0/0; H3_l05_raw: 0/0; reference arm = sam_B_raw; bootstrap 2000 scene-clustered draws.

Item-size tertile cuts (GT mL, pooled): 31.0, 44.2.

## Headline (median APE %, [95 % CI]; signed bias = median of est/gt - 1, %)

| arm | n items | per-item strict | d item vs ref | n names | per-name total (owner-named) | d name vs ref | per-name total (pipeline item names) | d nameP vs ref | n scans | per-scan total | d scan vs ref | item bias | name bias | unassigned vol % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sam_B_raw | 101 | 11.3 [7.0, 15.7] | ref | 84 | 12.9 [9.2, 17.6] | ref | 88.9 [37.6, 100.0] | ref | 29 | 9.4 [6.5, 14.0] | ref | 4.3 [0.0, 6.7] | 6.0 [1.0, 13.9] | 0.0 |
| seg_G0_raw | 101 | 11.6 [8.3, 17.4] | 0.4 [-2.1, 3.6] | 84 | 13.8 [9.7, 20.0] | 0.9 [-1.9, 4.5] | 19.9 [13.0, 29.1] | -68.9 [-84.2, -17.9] | 29 | 11.2 [6.8, 16.6] | 1.8 [-0.0, 6.3] | 6.5 [2.7, 13.4] | 9.1 [2.4, 15.3] | 0.0 |
| H3_l05_raw | 101 | 75.8 [51.9, 89.8] | 64.5 [39.5, 79.0] | 84 | 64.1 [49.6, 89.8] | 51.2 [36.0, 77.0] | 40.2 [25.1, 76.6] | -48.7 [-59.8, -4.2] | 29 | 11.3 [5.2, 17.3] | 1.9 [-3.7, 7.0] | -0.6 [-7.4, 20.3] | 2.9 [-6.0, 22.3] | 0.0 |

## Per-item strict median APE by stratum

| arm | all | sparse | crowded | plate | bowl | touching | isolated | size <= 31 mL | size 31-44 | size > 44 |
|---|---|---|---|---|---|---|---|---|---|---|
| sam_B_raw | 11.3 [7.0, 15.7] (n=101) | n/a | 11.3 [7.0, 15.7] (n=101) | 9.4 [5.6, 16.1] (n=57) | 12.7 [8.3, 29.1] (n=44) | 12.7 [8.1, 18.0] (n=72) | 7.3 [6.2, 17.0] (n=29) | 17.7 [10.0, 35.1] (n=34) | 13.4 [6.8, 17.3] (n=33) | 5.7 [3.9, 13.9] (n=34) |
| seg_G0_raw | 11.6 [8.3, 17.4] (n=101) | n/a | 11.6 [8.3, 17.4] (n=101) | 10.0 [6.3, 19.5] (n=57) | 12.5 [7.5, 25.1] (n=44) | 13.5 [9.0, 21.8] (n=72) | 7.2 [6.2, 24.2] (n=29) | 22.1 [9.7, 45.4] (n=34) | 10.7 [6.3, 16.4] (n=33) | 8.5 [4.6, 15.8] (n=34) |
| H3_l05_raw | 75.8 [51.9, 89.8] (n=101) | n/a | 75.8 [51.9, 89.8] (n=101) | 52.3 [39.3, 82.6] (n=57) | 88.1 [75.8, 100.0] (n=44) | 80.7 [49.6, 91.5] (n=72) | 57.9 [24.0, 91.9] (n=29) | 100.2 [84.0, 130.4] (n=34) | 49.6 [28.4, 81.1] (n=33) | 49.6 [30.5, 85.9] (n=34) |

## Per-NAME total median APE by stratum

| arm | all | sparse | crowded | plate | bowl | name has >=2 instances | single-instance name |
|---|---|---|---|---|---|---|---|
| sam_B_raw | 12.9 [9.2, 17.6] (n=84) | n/a | 12.9 [9.2, 17.6] (n=84) | 13.3 [7.1, 16.1] (n=47) | 12.5 [7.2, 35.4] (n=37) | 6.5 [4.5, 11.5] (n=11) | 14.9 [10.0, 19.0] (n=73) |
| seg_G0_raw | 13.8 [9.7, 20.0] (n=84) | n/a | 13.8 [9.7, 20.0] (n=84) | 13.3 [7.5, 21.5] (n=47) | 15.1 [9.8, 29.2] (n=37) | 7.3 [4.8, 10.6] (n=11) | 14.4 [10.7, 22.0] (n=73) |
| H3_l05_raw | 64.1 [49.6, 89.8] (n=84) | n/a | 64.1 [49.6, 89.8] (n=84) | 56.8 [40.2, 90.1] (n=47) | 81.1 [49.6, 93.8] (n=37) | 46.7 [17.5, 58.2] (n=11) | 80.2 [52.6, 92.5] (n=73) |

## Per-NAME total median APE, pipeline's own item names, by stratum

| arm | all | sparse | crowded | name has >=2 instances | single-instance name |
|---|---|---|---|---|---|
| sam_B_raw | 88.9 [37.6, 100.0] (n=84) | n/a | 88.9 [37.6, 100.0] (n=84) | 53.0 [31.7, 97.4] (n=11) | 89.0 [36.3, 100.0] (n=73) |
| seg_G0_raw | 19.9 [13.0, 29.1] (n=84) | n/a | 19.9 [13.0, 29.1] (n=84) | 5.8 [4.8, 30.2] (n=11) | 22.7 [14.7, 31.9] (n=73) |
| H3_l05_raw | 40.2 [25.1, 76.6] (n=84) | n/a | 40.2 [25.1, 76.6] (n=84) | 40.2 [17.9, 76.5] (n=11) | 40.2 [24.3, 83.7] (n=73) |

## Touching GT pairs kept as two separate items (pair-separated rate, %)

| arm | different-name touching pairs | same-name touching pairs |
|---|---|---|
| sam_B_raw | 100.0 (n=72) | 100.0 (n=7) |
| seg_G0_raw | 100.0 (n=72) | 100.0 (n=7) |
| H3_l05_raw | 95.8 (n=72) | 42.9 (n=7) |
