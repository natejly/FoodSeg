split=all (DEV = scene number % 4 in 0,1), 57 scenes common to all arms; GT-volume tertile cuts 30.3 / 46.6 mL; thin = vertical extent < 15 mm. APE %, median [95 % scene-clustered bootstrap CI].

| arm | n items / scenes | strict item median APE | per-name median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|---|
| lidar_gt | 172 / 57 | 18.0 [13.2, 23.5] | 20.4 [14.2, 28.4] | 15.5 [8.5, 23.2] | 18.6 [10.3, 23.3] | 18.6 [9.5, 23.3] | 0.0 |
| v3p_gt | 172 / 57 | 15.7 [12.7, 21.0] | 16.1 [12.6, 21.5] | 5.9 [-1.8, 14.7] | 16.6 [10.7, 20.9] | 8.5 [2.8, 18.6] | 0.0 |
| v3a_gt | 172 / 57 | 22.1 [18.2, 24.7] | 22.6 [18.2, 25.1] | 15.8 [7.6, 22.4] | 16.5 [14.1, 21.0] | 14.3 [7.4, 20.3] | 0.0 |
| v3_gt | 172 / 57 | 13.1 [10.5, 18.1] | 14.4 [10.5, 19.8] | 8.1 [3.7, 13.9] | 13.0 [7.7, 18.6] | 10.4 [4.1, 16.8] | 0.0 |

Paired differences (A - B; negative = A better), strict item APE, same (scene, GT item) rows:

| A | B | split | n items / scenes | median B -> A | delta of medians | mean per-item delta |
|---|---|---|---|---|---|---|
| v3p_gt | lidar_gt | all | 172 / 57 | 18.0 -> 15.7 | -2.4 [-7.6, 3.6] | -2.1 [-5.7, 1.6] |
| v3p_gt | lidar_gt | plate | 98 / 30 | 11.3 -> 11.6 | 0.3 [-4.3, 4.2] | -1.4 [-5.4, 2.6] |
| v3p_gt | lidar_gt | bowl | 74 / 27 | 34.6 -> 24.5 | -10.1 [-15.1, 2.8] | -3.0 [-9.7, 3.5] |
| v3p_gt | lidar_gt | small (GT vol tertile 1) | 58 / 36 | 21.5 -> 21.0 | -0.6 [-13.5, 10.3] | -1.9 [-9.3, 4.9] |
| v3p_gt | lidar_gt | medium (tertile 2) | 57 / 40 | 15.5 -> 14.8 | -0.7 [-7.0, 2.9] | -2.5 [-7.2, 2.7] |
| v3p_gt | lidar_gt | large (tertile 3) | 57 / 42 | 15.5 -> 13.5 | -1.9 [-15.8, 5.8] | -1.9 [-6.7, 2.6] |
| v3p_gt | lidar_gt | thin (< 15 mm tall) | 3 / 3 | 12.2 -> 11.4 | -0.8 [-9.9, 5.1] | -2.8 [-9.9, 5.1] |
| v3p_gt | lidar_gt | thick (>= 15 mm) | 169 / 57 | 18.8 -> 16.1 | -2.6 [-7.7, 3.7] | -2.1 [-5.8, 1.7] |
| v3a_gt | lidar_gt | all | 172 / 57 | 18.0 -> 22.1 | 4.1 [-1.4, 8.5] | 5.9 [1.5, 10.3] |
| v3a_gt | lidar_gt | plate | 98 / 30 | 11.3 -> 18.4 | 7.1 [2.8, 11.5] | 6.7 [1.5, 11.5] |
| v3a_gt | lidar_gt | bowl | 74 / 27 | 34.6 -> 26.2 | -8.4 [-13.2, 7.6] | 4.9 [-2.7, 13.0] |
| v3a_gt | lidar_gt | small (GT vol tertile 1) | 58 / 36 | 21.5 -> 24.7 | 3.2 [-7.7, 12.2] | 8.1 [-0.2, 16.3] |
| v3a_gt | lidar_gt | medium (tertile 2) | 57 / 40 | 15.5 -> 21.6 | 6.1 [-1.2, 10.6] | 4.4 [-0.7, 9.5] |
| v3a_gt | lidar_gt | large (tertile 3) | 57 / 42 | 15.5 -> 19.3 | 3.8 [-9.0, 11.5] | 5.2 [-0.2, 10.8] |
| v3a_gt | lidar_gt | thin (< 15 mm tall) | 3 / 3 | 12.2 -> 22.0 | 9.7 [-7.3, 12.6] | 4.1 [-7.3, 12.6] |
| v3a_gt | lidar_gt | thick (>= 15 mm) | 169 / 57 | 18.8 -> 22.3 | 3.5 [-2.1, 8.4] | 5.9 [1.4, 10.4] |
| v3_gt | lidar_gt | all | 172 / 57 | 18.0 -> 13.1 | -5.0 [-10.1, 0.5] | -2.9 [-6.3, 0.8] |
| v3_gt | lidar_gt | plate | 98 / 30 | 11.3 -> 9.1 | -2.1 [-7.1, 1.9] | -3.2 [-6.7, 0.2] |
| v3_gt | lidar_gt | bowl | 74 / 27 | 34.6 -> 27.1 | -7.5 [-17.3, 2.7] | -2.4 [-8.7, 4.5] |
| v3_gt | lidar_gt | small (GT vol tertile 1) | 58 / 36 | 21.5 -> 17.1 | -4.4 [-17.1, 5.8] | -3.5 [-9.8, 2.4] |
| v3_gt | lidar_gt | medium (tertile 2) | 57 / 40 | 15.5 -> 10.9 | -4.6 [-10.8, 0.0] | -4.6 [-9.3, 0.0] |
| v3_gt | lidar_gt | large (tertile 3) | 57 / 42 | 15.5 -> 12.3 | -3.2 [-13.9, 4.2] | -0.5 [-5.1, 4.0] |
| v3_gt | lidar_gt | thin (< 15 mm tall) | 3 / 3 | 12.2 -> 19.8 | 7.6 [-11.2, 10.9] | 2.0 [-11.2, 10.9] |
| v3_gt | lidar_gt | thick (>= 15 mm) | 169 / 57 | 18.8 -> 12.9 | -5.9 [-10.6, -0.1] | -3.0 [-6.4, 0.7] |