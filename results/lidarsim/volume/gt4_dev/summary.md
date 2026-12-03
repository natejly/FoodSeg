split=dev (DEV = scene number % 4 in 0,1), 29 scenes common to all arms; GT-volume tertile cuts 30.3 / 41.7 mL; thin = vertical extent < 15 mm. APE %, median [95 % scene-clustered bootstrap CI].

| arm | n items / scenes | strict item median APE | per-name median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|---|
| lidar_gt | 93 / 29 | 20.2 [13.0, 30.0] | 22.9 [13.7, 33.4] | 17.6 [6.6, 30.0] | 20.1 [10.8, 30.9] | 20.1 [10.8, 30.9] | 0.0 |
| v3p_gt | 93 / 29 | 17.6 [12.3, 23.3] | 19.6 [12.3, 24.0] | 7.2 [-2.4, 16.7] | 19.9 [10.7, 27.0] | 10.7 [1.4, 20.4] | 0.0 |
| v3a_gt | 93 / 29 | 23.5 [18.2, 29.4] | 24.6 [18.3, 36.9] | 18.3 [7.9, 25.9] | 16.6 [10.3, 24.4] | 16.5 [5.9, 24.4] | 0.0 |
| v3_gt | 93 / 29 | 13.9 [10.7, 20.7] | 16.6 [11.3, 27.2] | 10.0 [3.1, 19.3] | 12.4 [7.7, 20.5] | 11.2 [4.1, 20.5] | 0.0 |

Paired differences (A - B; negative = A better), strict item APE, same (scene, GT item) rows:

| A | B | split | n items / scenes | median B -> A | delta of medians | mean per-item delta |
|---|---|---|---|---|---|---|
| v3p_gt | lidar_gt | all | 93 / 29 | 20.2 -> 17.6 | -2.6 [-11.3, 5.8] | -1.2 [-6.8, 4.3] |
| v3p_gt | lidar_gt | plate | 50 / 15 | 13.5 -> 10.8 | -2.7 [-10.5, 4.8] | -3.7 [-10.3, 2.9] |
| v3p_gt | lidar_gt | bowl | 43 / 14 | 34.2 -> 25.3 | -8.8 [-15.6, 11.4] | 1.7 [-7.1, 10.7] |
| v3p_gt | lidar_gt | small (GT vol tertile 1) | 31 / 20 | 22.0 -> 23.0 | 1.1 [-21.4, 11.1] | -1.0 [-12.6, 8.5] |
| v3p_gt | lidar_gt | medium (tertile 2) | 31 / 20 | 16.9 -> 15.6 | -1.3 [-10.1, 5.9] | -1.6 [-9.2, 7.2] |
| v3p_gt | lidar_gt | large (tertile 3) | 31 / 20 | 22.8 -> 13.9 | -8.9 [-17.5, 7.5] | -1.0 [-7.9, 5.4] |
| v3p_gt | lidar_gt | thick (>= 15 mm) | 93 / 29 | 20.2 -> 17.6 | -2.6 [-11.3, 5.8] | -1.2 [-6.8, 4.3] |
| v3a_gt | lidar_gt | all | 93 / 29 | 20.2 -> 23.5 | 3.4 [-4.4, 10.5] | 4.7 [-1.2, 10.7] |
| v3a_gt | lidar_gt | plate | 50 / 15 | 13.5 -> 18.5 | 5.0 [-2.0, 14.6] | 7.2 [-1.9, 16.1] |
| v3a_gt | lidar_gt | bowl | 43 / 14 | 34.2 -> 27.6 | -6.6 [-11.4, 10.3] | 1.8 [-4.4, 9.4] |
| v3a_gt | lidar_gt | small (GT vol tertile 1) | 31 / 20 | 22.0 -> 21.7 | -0.3 [-17.3, 13.8] | 5.6 [-6.3, 17.8] |
| v3a_gt | lidar_gt | medium (tertile 2) | 31 / 20 | 16.9 -> 23.5 | 6.6 [-2.3, 11.2] | 3.9 [-1.9, 10.0] |
| v3a_gt | lidar_gt | large (tertile 3) | 31 / 20 | 22.8 -> 26.8 | 4.0 [-7.3, 21.1] | 4.7 [-2.6, 11.7] |
| v3a_gt | lidar_gt | thick (>= 15 mm) | 93 / 29 | 20.2 -> 23.5 | 3.4 [-4.4, 10.5] | 4.7 [-1.2, 10.7] |
| v3_gt | lidar_gt | all | 93 / 29 | 20.2 -> 13.9 | -6.3 [-12.4, 0.5] | -1.7 [-7.0, 3.9] |
| v3_gt | lidar_gt | plate | 50 / 15 | 13.5 -> 10.0 | -3.5 [-11.2, 3.6] | -3.8 [-9.9, 2.2] |
| v3_gt | lidar_gt | bowl | 43 / 14 | 34.2 -> 27.5 | -6.7 [-17.2, 8.0] | 0.8 [-7.8, 10.6] |
| v3_gt | lidar_gt | small (GT vol tertile 1) | 31 / 20 | 22.0 -> 20.5 | -1.5 [-16.3, 10.4] | -0.7 [-9.8, 7.8] |
| v3_gt | lidar_gt | medium (tertile 2) | 31 / 20 | 16.9 -> 10.9 | -6.0 [-13.9, 1.3] | -4.0 [-11.2, 3.9] |
| v3_gt | lidar_gt | large (tertile 3) | 31 / 20 | 22.8 -> 14.1 | -8.7 [-16.9, 6.0] | -0.3 [-5.9, 5.1] |
| v3_gt | lidar_gt | thick (>= 15 mm) | 93 / 29 | 20.2 -> 13.9 | -6.3 [-12.4, 0.5] | -1.7 [-7.0, 3.9] |