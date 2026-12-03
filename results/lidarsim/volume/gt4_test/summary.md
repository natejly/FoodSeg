split=test (DEV = scene number % 4 in 0,1), 28 scenes common to all arms; GT-volume tertile cuts 30.2 / 51.9 mL; thin = vertical extent < 15 mm. APE %, median [95 % scene-clustered bootstrap CI].

| arm | n items / scenes | strict item median APE | per-name median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|---|
| lidar_gt | 79 / 28 | 15.4 [10.4, 26.0] | 15.5 [10.4, 29.7] | 13.9 [6.0, 23.1] | 11.6 [8.0, 25.8] | 11.6 [6.7, 25.8] | 0.0 |
| v3p_gt | 79 / 28 | 15.0 [11.9, 23.0] | 14.9 [10.3, 23.9] | 2.4 [-3.3, 16.3] | 13.3 [7.9, 21.1] | 6.8 [-0.9, 20.5] | 0.0 |
| v3a_gt | 79 / 28 | 21.6 [15.6, 24.4] | 21.6 [15.4, 23.9] | 14.5 [3.0, 23.9] | 15.5 [10.9, 23.7] | 11.5 [3.2, 22.7] | 0.0 |
| v3_gt | 79 / 28 | 12.3 [7.4, 18.7] | 12.3 [7.8, 19.8] | 6.0 [-1.6, 16.1] | 15.2 [6.5, 23.1] | 6.3 [-1.8, 19.9] | 0.0 |

Paired differences (A - B; negative = A better), strict item APE, same (scene, GT item) rows:

| A | B | split | n items / scenes | median B -> A | delta of medians | mean per-item delta |
|---|---|---|---|---|---|---|
| v3p_gt | lidar_gt | all | 79 / 28 | 15.4 -> 15.0 | -0.4 [-7.4, 5.5] | -3.1 [-8.0, 1.6] |
| v3p_gt | lidar_gt | plate | 48 / 15 | 9.2 -> 11.9 | 2.7 [-2.3, 7.6] | 1.0 [-2.4, 5.6] |
| v3p_gt | lidar_gt | bowl | 31 / 13 | 36.6 -> 23.9 | -12.7 [-21.4, -0.8] | -9.4 [-19.6, -0.7] |
| v3p_gt | lidar_gt | small (GT vol tertile 1) | 27 / 16 | 20.8 -> 19.0 | -1.8 [-13.7, 15.2] | -2.9 [-12.2, 5.9] |
| v3p_gt | lidar_gt | medium (tertile 2) | 26 / 20 | 14.7 -> 14.1 | -0.5 [-13.2, 4.7] | -4.1 [-9.9, 0.1] |
| v3p_gt | lidar_gt | large (tertile 3) | 26 / 20 | 12.8 -> 13.1 | 0.3 [-17.4, 10.6] | -2.3 [-9.9, 3.6] |
| v3p_gt | lidar_gt | thin (< 15 mm tall) | 3 / 3 | 12.2 -> 11.4 | -0.8 [-9.9, 5.1] | -2.8 [-9.9, 5.1] |
| v3p_gt | lidar_gt | thick (>= 15 mm) | 76 / 28 | 15.5 -> 15.5 | 0.0 [-8.5, 6.5] | -3.1 [-8.2, 2.0] |
| v3a_gt | lidar_gt | all | 79 / 28 | 15.4 -> 21.6 | 6.2 [-3.7, 10.0] | 7.3 [0.5, 13.9] |
| v3a_gt | lidar_gt | plate | 48 / 15 | 9.2 -> 16.6 | 7.4 [2.6, 12.7] | 6.1 [1.3, 10.1] |
| v3a_gt | lidar_gt | bowl | 31 / 13 | 36.6 -> 24.7 | -12.0 [-21.4, 27.2] | 9.2 [-7.0, 23.7] |
| v3a_gt | lidar_gt | small (GT vol tertile 1) | 27 / 16 | 20.8 -> 27.5 | 6.7 [-3.6, 17.5] | 11.0 [-0.6, 21.9] |
| v3a_gt | lidar_gt | medium (tertile 2) | 26 / 20 | 14.7 -> 18.5 | 3.8 [-7.9, 12.1] | 4.3 [-4.9, 12.0] |
| v3a_gt | lidar_gt | large (tertile 3) | 26 / 20 | 12.8 -> 17.4 | 4.6 [-14.2, 11.2] | 6.4 [-2.8, 16.0] |
| v3a_gt | lidar_gt | thin (< 15 mm tall) | 3 / 3 | 12.2 -> 22.0 | 9.7 [-7.3, 12.6] | 4.1 [-7.3, 12.6] |
| v3a_gt | lidar_gt | thick (>= 15 mm) | 76 / 28 | 15.5 -> 21.1 | 5.6 [-5.6, 9.8] | 7.4 [0.4, 14.3] |
| v3_gt | lidar_gt | all | 79 / 28 | 15.4 -> 12.3 | -3.1 [-11.4, 3.9] | -4.3 [-8.6, -0.0] |
| v3_gt | lidar_gt | plate | 48 / 15 | 9.2 -> 7.3 | -1.9 [-6.1, 3.3] | -2.7 [-5.6, 0.9] |
| v3_gt | lidar_gt | bowl | 31 / 13 | 36.6 -> 19.9 | -16.7 [-21.4, 1.0] | -6.8 [-15.9, 2.3] |
| v3_gt | lidar_gt | small (GT vol tertile 1) | 27 / 16 | 20.8 -> 15.1 | -5.7 [-21.7, 8.5] | -6.8 [-14.8, 0.7] |
| v3_gt | lidar_gt | medium (tertile 2) | 26 / 20 | 14.7 -> 10.9 | -3.8 [-13.1, 2.2] | -5.1 [-10.3, -0.7] |
| v3_gt | lidar_gt | large (tertile 3) | 26 / 20 | 12.8 -> 10.8 | -2.0 [-12.5, 8.2] | -0.9 [-9.0, 6.7] |
| v3_gt | lidar_gt | thin (< 15 mm tall) | 3 / 3 | 12.2 -> 19.8 | 7.6 [-11.2, 10.9] | 2.0 [-11.2, 10.9] |
| v3_gt | lidar_gt | thick (>= 15 mm) | 76 / 28 | 15.5 -> 12.0 | -3.5 [-12.8, 3.7] | -4.5 [-8.9, -0.0] |