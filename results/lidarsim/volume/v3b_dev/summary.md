split=dev (DEV = scene number % 4 in 0,1), 29 scenes common to all arms; GT-volume tertile cuts 30.3 / 41.7 mL; thin = vertical extent < 15 mm. APE %, median [95 % scene-clustered bootstrap CI].

| arm | n items / scenes | strict item median APE | per-name median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|---|
| lidar_sam | 93 / 29 | 17.3 [12.1, 27.0] | 21.2 [13.9, 32.6] | 17.2 [9.4, 27.0] | 18.4 [11.7, 30.8] | 18.4 [11.7, 30.8] | 0.0 |
| v3_sam | 93 / 29 | 15.6 [11.2, 20.6] | 17.6 [11.7, 25.2] | 8.8 [-0.1, 15.9] | 12.6 [5.7, 20.4] | 10.5 [1.1, 20.4] | 0.0 |
| v3b_low_sam | 93 / 29 | 18.8 [13.3, 32.3] | 25.2 [17.1, 33.0] | 11.2 [3.0, 22.0] | 26.1 [12.1, 29.2] | 14.2 [3.7, 27.3] | 0.0 |
| v3b_nom_sam | 93 / 29 | 21.4 [14.6, 31.8] | 26.3 [16.1, 35.7] | 13.9 [5.3, 21.6] | 23.3 [13.0, 26.4] | 21.9 [6.9, 25.2] | 0.0 |
| v3b_high_sam | 93 / 29 | 25.1 [16.8, 30.2] | 26.7 [18.1, 35.3] | 13.9 [6.4, 26.6] | 25.3 [16.3, 32.5] | 23.0 [10.5, 29.5] | 0.0 |
| v3b_nom_g36_sam | 93 / 29 | 15.6 [11.1, 25.0] | 17.7 [12.1, 29.2] | 12.2 [7.5, 23.3] | 17.4 [12.4, 26.7] | 14.6 [8.4, 26.7] | 0.0 |
| lidclean_sam | 93 / 29 | 12.5 [8.8, 21.6] | 13.2 [8.9, 24.4] | 8.3 [-2.5, 18.8] | 8.6 [4.5, 23.4] | 7.0 [0.2, 23.4] | 0.0 |
| lidar_gt | 93 / 29 | 20.2 [13.0, 30.0] | 22.9 [13.7, 33.4] | 17.6 [6.6, 30.0] | 20.1 [10.8, 30.9] | 20.1 [10.8, 30.9] | 0.0 |
| v3_gt | 93 / 29 | 13.9 [10.7, 20.7] | 16.6 [11.3, 27.2] | 10.0 [3.1, 19.3] | 12.4 [7.7, 20.5] | 11.2 [4.1, 20.5] | 0.0 |
| v3b_low_gt | 93 / 29 | 18.3 [11.5, 23.3] | 19.1 [13.1, 28.7] | 11.3 [4.4, 19.9] | 14.9 [9.0, 28.2] | 10.2 [6.6, 26.5] | 0.0 |
| v3b_nom_gt | 93 / 29 | 17.1 [11.5, 26.5] | 18.6 [13.7, 31.3] | 13.5 [6.4, 19.8] | 18.7 [9.4, 27.7] | 14.0 [7.2, 27.7] | 0.0 |
| v3b_high_gt | 93 / 29 | 20.9 [15.1, 31.0] | 22.9 [15.2, 36.5] | 13.9 [7.9, 23.8] | 17.2 [13.1, 27.2] | 16.8 [10.2, 26.1] | 0.0 |
| v3b_nom_g36_gt | 93 / 29 | 16.1 [10.2, 24.7] | 19.3 [12.5, 29.1] | 12.5 [6.8, 23.9] | 15.2 [12.6, 25.6] | 14.7 [7.7, 25.6] | 0.0 |
| lidclean_gt | 93 / 29 | 13.5 [9.2, 21.1] | 14.0 [9.3, 24.7] | 9.2 [-1.3, 18.8] | 9.0 [5.3, 18.7] | 7.5 [1.7, 18.7] | 0.0 |

Paired differences (A - B; negative = A better), strict item APE, same (scene, GT item) rows:

| A | B | split | n items / scenes | median B -> A | delta of medians | mean per-item delta |
|---|---|---|---|---|---|---|
| v3_sam | lidar_sam | all | 93 / 29 | 17.3 -> 15.6 | -1.6 [-9.0, 2.9] | -3.9 [-8.4, 0.8] |
| v3_sam | lidar_sam | plate | 50 / 15 | 12.3 -> 10.9 | -1.4 [-8.1, 5.7] | -2.0 [-7.6, 3.8] |
| v3_sam | lidar_sam | bowl | 43 / 14 | 34.5 -> 23.3 | -11.2 [-18.8, 4.9] | -6.0 [-13.1, 1.3] |
| v3_sam | lidar_sam | small (GT vol tertile 1) | 31 / 20 | 23.3 -> 19.3 | -4.0 [-17.2, 5.4] | -6.8 [-16.1, 1.5] |
| v3_sam | lidar_sam | medium (tertile 2) | 31 / 20 | 13.2 -> 13.0 | -0.3 [-9.6, 8.5] | -3.4 [-10.0, 4.7] |
| v3_sam | lidar_sam | large (tertile 3) | 31 / 20 | 18.9 -> 15.3 | -3.6 [-12.7, 7.3] | -1.5 [-7.6, 4.7] |
| v3_sam | lidar_sam | thick (>= 15 mm) | 93 / 29 | 17.3 -> 15.6 | -1.6 [-9.0, 2.9] | -3.9 [-8.4, 0.8] |
| v3_sam | lidar_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 34.5 -> 19.3 | -15.2 [-24.2, 4.5] | -7.9 [-13.1, -3.1] |
| v3_sam | lidar_sam | mid height (tertile 2) | 31 / 17 | 17.3 -> 11.3 | -6.0 [-13.5, 2.1] | -7.4 [-13.1, -1.4] |
| v3_sam | lidar_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 14.3 -> 15.9 | 1.6 [-5.4, 10.7] | 3.7 [-4.3, 11.2] |
| v3b_low_sam | lidar_sam | all | 93 / 29 | 17.3 -> 18.8 | 1.6 [-5.1, 10.8] | 1.8 [-4.2, 8.7] |
| v3b_low_sam | lidar_sam | plate | 50 / 15 | 12.3 -> 13.2 | 0.9 [-3.5, 10.1] | 3.3 [-1.3, 8.6] |
| v3b_low_sam | lidar_sam | bowl | 43 / 14 | 34.5 -> 32.3 | -2.2 [-14.7, 16.8] | 0.1 [-12.0, 14.0] |
| v3b_low_sam | lidar_sam | small (GT vol tertile 1) | 31 / 20 | 23.3 -> 26.4 | 3.1 [-19.9, 16.7] | -3.3 [-16.9, 10.2] |
| v3b_low_sam | lidar_sam | medium (tertile 2) | 31 / 20 | 13.2 -> 20.2 | 7.0 [-3.0, 21.0] | 3.6 [-4.5, 13.4] |
| v3b_low_sam | lidar_sam | large (tertile 3) | 31 / 20 | 18.9 -> 17.3 | -1.6 [-9.4, 14.4] | 5.1 [-2.7, 13.4] |
| v3b_low_sam | lidar_sam | thick (>= 15 mm) | 93 / 29 | 17.3 -> 18.8 | 1.6 [-5.1, 10.8] | 1.8 [-4.2, 8.7] |
| v3b_low_sam | lidar_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 34.5 -> 24.3 | -10.2 [-19.9, 8.6] | -2.6 [-12.5, 8.7] |
| v3b_low_sam | lidar_sam | mid height (tertile 2) | 31 / 17 | 17.3 -> 20.2 | 3.0 [-8.5, 23.5] | 0.9 [-7.8, 11.7] |
| v3b_low_sam | lidar_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 14.3 -> 18.7 | 4.4 [-2.2, 15.3] | 7.2 [-0.3, 15.6] |
| v3b_nom_sam | lidar_sam | all | 93 / 29 | 17.3 -> 21.4 | 4.1 [-5.3, 14.7] | 1.5 [-4.3, 7.2] |
| v3b_nom_sam | lidar_sam | plate | 50 / 15 | 12.3 -> 17.4 | 5.1 [-3.5, 17.4] | 6.3 [0.4, 12.9] |
| v3b_nom_sam | lidar_sam | bowl | 43 / 14 | 34.5 -> 28.8 | -5.7 [-19.3, 14.5] | -4.1 [-13.8, 5.0] |
| v3b_nom_sam | lidar_sam | small (GT vol tertile 1) | 31 / 20 | 23.3 -> 28.5 | 5.2 [-19.3, 17.2] | -3.8 [-16.1, 7.0] |
| v3b_nom_sam | lidar_sam | medium (tertile 2) | 31 / 20 | 13.2 -> 19.3 | 6.0 [-4.6, 22.4] | 2.6 [-4.5, 11.5] |
| v3b_nom_sam | lidar_sam | large (tertile 3) | 31 / 20 | 18.9 -> 21.4 | 2.5 [-6.5, 19.5] | 5.5 [-2.6, 12.2] |
| v3b_nom_sam | lidar_sam | thick (>= 15 mm) | 93 / 29 | 17.3 -> 21.4 | 4.1 [-5.3, 14.7] | 1.5 [-4.3, 7.2] |
| v3b_nom_sam | lidar_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 34.5 -> 26.3 | -8.2 [-20.6, 9.7] | -4.0 [-12.0, 3.4] |
| v3b_nom_sam | lidar_sam | mid height (tertile 2) | 31 / 17 | 17.3 -> 17.8 | 0.6 [-11.2, 26.6] | 0.1 [-8.4, 10.9] |
| v3b_nom_sam | lidar_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 14.3 -> 21.6 | 7.3 [-1.7, 21.7] | 8.2 [0.8, 14.5] |
| v3b_high_sam | lidar_sam | all | 93 / 29 | 17.3 -> 25.1 | 7.8 [-3.9, 13.1] | 3.8 [-2.1, 9.9] |
| v3b_high_sam | lidar_sam | plate | 50 / 15 | 12.3 -> 22.5 | 10.2 [2.5, 19.4] | 11.2 [4.8, 17.9] |
| v3b_high_sam | lidar_sam | bowl | 43 / 14 | 34.5 -> 25.8 | -8.7 [-18.5, 8.6] | -4.7 [-13.4, 3.7] |
| v3b_high_sam | lidar_sam | small (GT vol tertile 1) | 31 / 20 | 23.3 -> 20.1 | -3.2 [-18.7, 11.4] | -1.1 [-12.6, 11.5] |
| v3b_high_sam | lidar_sam | medium (tertile 2) | 31 / 20 | 13.2 -> 18.4 | 5.2 [-5.1, 15.6] | 3.1 [-3.4, 10.8] |
| v3b_high_sam | lidar_sam | large (tertile 3) | 31 / 20 | 18.9 -> 32.5 | 13.6 [-0.1, 27.0] | 9.4 [0.8, 16.0] |
| v3b_high_sam | lidar_sam | thick (>= 15 mm) | 93 / 29 | 17.3 -> 25.1 | 7.8 [-3.9, 13.1] | 3.8 [-2.1, 9.9] |
| v3b_high_sam | lidar_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 34.5 -> 20.0 | -14.5 [-22.3, 7.1] | -5.2 [-14.3, 3.0] |
| v3b_high_sam | lidar_sam | mid height (tertile 2) | 31 / 17 | 17.3 -> 25.6 | 8.3 [-7.0, 19.3] | 5.5 [-2.7, 16.1] |
| v3b_high_sam | lidar_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 14.3 -> 25.4 | 11.1 [0.6, 19.8] | 11.1 [4.0, 16.8] |
| v3b_nom_g36_sam | lidar_sam | all | 93 / 29 | 17.3 -> 15.6 | -1.6 [-7.6, 2.7] | -1.8 [-6.8, 3.2] |
| v3b_nom_g36_sam | lidar_sam | plate | 50 / 15 | 12.3 -> 10.8 | -1.6 [-7.6, 4.7] | 1.4 [-4.9, 8.2] |
| v3b_nom_g36_sam | lidar_sam | bowl | 43 / 14 | 34.5 -> 23.3 | -11.2 [-18.3, 2.3] | -5.4 [-13.6, 1.2] |
| v3b_nom_g36_sam | lidar_sam | small (GT vol tertile 1) | 31 / 20 | 23.3 -> 18.0 | -5.3 [-18.7, 4.2] | -4.1 [-15.7, 6.5] |
| v3b_nom_g36_sam | lidar_sam | medium (tertile 2) | 31 / 20 | 13.2 -> 11.1 | -2.2 [-7.9, 7.4] | -1.9 [-7.5, 4.1] |
| v3b_nom_g36_sam | lidar_sam | large (tertile 3) | 31 / 20 | 18.9 -> 14.4 | -4.5 [-11.7, 9.8] | 0.7 [-6.0, 6.1] |
| v3b_nom_g36_sam | lidar_sam | thick (>= 15 mm) | 93 / 29 | 17.3 -> 15.6 | -1.6 [-7.6, 2.7] | -1.8 [-6.8, 3.2] |
| v3b_nom_g36_sam | lidar_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 34.5 -> 26.7 | -7.8 [-18.0, 5.0] | -3.6 [-11.2, 3.2] |
| v3b_nom_g36_sam | lidar_sam | mid height (tertile 2) | 31 / 17 | 17.3 -> 14.5 | -2.8 [-10.7, 4.6] | -2.9 [-10.4, 5.3] |
| v3b_nom_g36_sam | lidar_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 14.3 -> 12.2 | -2.1 [-8.4, 6.2] | 1.2 [-5.4, 7.7] |
| lidclean_sam | lidar_sam | all | 93 / 29 | 17.3 -> 12.5 | -4.7 [-10.9, 0.3] | -4.5 [-8.8, -0.4] |
| lidclean_sam | lidar_sam | plate | 50 / 15 | 12.3 -> 8.4 | -3.9 [-10.6, 3.0] | -5.0 [-11.7, 1.2] |
| lidclean_sam | lidar_sam | bowl | 43 / 14 | 34.5 -> 26.3 | -8.2 [-15.2, 6.3] | -3.9 [-8.3, 1.0] |
| lidclean_sam | lidar_sam | small (GT vol tertile 1) | 31 / 20 | 23.3 -> 18.4 | -4.9 [-18.2, 5.6] | -5.9 [-14.4, 1.6] |
| lidclean_sam | lidar_sam | medium (tertile 2) | 31 / 20 | 13.2 -> 11.1 | -2.1 [-10.0, 4.3] | -3.0 [-8.6, 3.0] |
| lidclean_sam | lidar_sam | large (tertile 3) | 31 / 20 | 18.9 -> 8.7 | -10.2 [-16.1, 2.5] | -4.6 [-8.3, -0.9] |
| lidclean_sam | lidar_sam | thick (>= 15 mm) | 93 / 29 | 17.3 -> 12.5 | -4.7 [-10.9, 0.3] | -4.5 [-8.8, -0.4] |
| lidclean_sam | lidar_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 34.5 -> 18.4 | -16.1 [-25.1, 4.9] | -4.9 [-10.7, 0.3] |
| lidclean_sam | lidar_sam | mid height (tertile 2) | 31 / 17 | 17.3 -> 12.8 | -4.5 [-13.2, 3.2] | -8.5 [-14.9, -2.8] |
| lidclean_sam | lidar_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 14.3 -> 9.9 | -4.3 [-8.1, 5.2] | -0.1 [-5.9, 5.4] |
| lidar_gt | lidar_sam | all | 93 / 29 | 17.3 -> 20.2 | 2.9 [-0.6, 5.7] | -0.6 [-4.4, 1.9] |
| lidar_gt | lidar_sam | plate | 50 / 15 | 12.3 -> 13.5 | 1.2 [-0.7, 5.0] | 1.9 [0.5, 4.0] |
| lidar_gt | lidar_sam | bowl | 43 / 14 | 34.5 -> 34.2 | -0.4 [-11.4, 7.1] | -3.5 [-11.6, 1.2] |
| lidar_gt | lidar_sam | small (GT vol tertile 1) | 31 / 20 | 23.3 -> 22.0 | -1.3 [-11.2, 8.1] | -3.6 [-11.1, 2.2] |
| lidar_gt | lidar_sam | medium (tertile 2) | 31 / 20 | 13.2 -> 16.9 | 3.7 [-0.4, 9.9] | 0.9 [-4.0, 5.1] |
| lidar_gt | lidar_sam | large (tertile 3) | 31 / 20 | 18.9 -> 22.8 | 3.9 [-1.6, 8.5] | 0.9 [-0.3, 2.2] |
| lidar_gt | lidar_sam | thick (>= 15 mm) | 93 / 29 | 17.3 -> 20.2 | 2.9 [-0.6, 5.7] | -0.6 [-4.4, 1.9] |
| lidar_gt | lidar_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 34.5 -> 28.3 | -6.2 [-15.9, 4.7] | -3.3 [-10.7, 1.1] |
| lidar_gt | lidar_sam | mid height (tertile 2) | 31 / 17 | 17.3 -> 20.2 | 2.9 [-1.2, 7.9] | -0.7 [-6.0, 3.3] |
| lidar_gt | lidar_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 14.3 -> 17.6 | 3.3 [-1.3, 8.8] | 2.2 [0.0, 5.1] |
| v3_gt | lidar_sam | all | 93 / 29 | 17.3 -> 13.9 | -3.4 [-10.2, 2.3] | -2.3 [-7.1, 2.8] |
| v3_gt | lidar_sam | plate | 50 / 15 | 12.3 -> 10.0 | -2.3 [-9.0, 5.0] | -1.9 [-8.2, 4.9] |
| v3_gt | lidar_sam | bowl | 43 / 14 | 34.5 -> 27.5 | -7.0 [-17.9, 10.2] | -2.8 [-9.6, 4.4] |
| v3_gt | lidar_sam | small (GT vol tertile 1) | 31 / 20 | 23.3 -> 20.5 | -2.8 [-15.4, 8.6] | -4.3 [-12.7, 3.1] |
| v3_gt | lidar_sam | medium (tertile 2) | 31 / 20 | 13.2 -> 10.9 | -2.3 [-11.1, 5.3] | -3.2 [-9.8, 4.9] |
| v3_gt | lidar_sam | large (tertile 3) | 31 / 20 | 18.9 -> 14.1 | -4.8 [-13.1, 6.6] | 0.6 [-5.0, 6.3] |
| v3_gt | lidar_sam | thick (>= 15 mm) | 93 / 29 | 17.3 -> 13.9 | -3.4 [-10.2, 2.3] | -2.3 [-7.1, 2.8] |
| v3_gt | lidar_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 34.5 -> 19.3 | -15.2 [-23.8, 2.9] | -4.9 [-10.4, 0.0] |
| v3_gt | lidar_sam | mid height (tertile 2) | 31 / 17 | 17.3 -> 10.9 | -6.3 [-14.0, 4.3] | -6.0 [-11.8, 0.4] |
| v3_gt | lidar_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 14.3 -> 14.1 | -0.2 [-6.9, 10.1] | 4.0 [-4.3, 12.3] |
| v3b_low_gt | lidar_sam | all | 93 / 29 | 17.3 -> 18.3 | 1.0 [-7.3, 5.3] | -1.1 [-7.4, 5.9] |
| v3b_low_gt | lidar_sam | plate | 50 / 15 | 12.3 -> 10.4 | -1.9 [-7.0, 4.8] | -0.7 [-5.6, 4.5] |
| v3b_low_gt | lidar_sam | bowl | 43 / 14 | 34.5 -> 28.7 | -5.8 [-18.5, 14.1] | -1.7 [-14.5, 12.2] |
| v3b_low_gt | lidar_sam | small (GT vol tertile 1) | 31 / 20 | 23.3 -> 18.5 | -4.8 [-19.7, 11.1] | -5.0 [-17.7, 7.3] |
| v3b_low_gt | lidar_sam | medium (tertile 2) | 31 / 20 | 13.2 -> 18.3 | 5.1 [-5.3, 10.2] | -1.2 [-8.3, 7.4] |
| v3b_low_gt | lidar_sam | large (tertile 3) | 31 / 20 | 18.9 -> 15.6 | -3.3 [-12.1, 9.8] | 2.7 [-5.6, 11.6] |
| v3b_low_gt | lidar_sam | thick (>= 15 mm) | 93 / 29 | 17.3 -> 18.3 | 1.0 [-7.3, 5.3] | -1.1 [-7.4, 5.9] |
| v3b_low_gt | lidar_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 34.5 -> 18.9 | -15.6 [-20.7, 5.7] | -4.0 [-14.2, 6.9] |
| v3b_low_gt | lidar_sam | mid height (tertile 2) | 31 / 17 | 17.3 -> 18.4 | 1.1 [-8.4, 15.7] | -2.0 [-9.9, 7.5] |
| v3b_low_gt | lidar_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 14.3 -> 15.6 | 1.3 [-6.7, 7.7] | 2.5 [-5.3, 10.7] |
| v3b_nom_gt | lidar_sam | all | 93 / 29 | 17.3 -> 17.1 | -0.2 [-8.6, 5.7] | 0.4 [-6.2, 7.9] |
| v3b_nom_gt | lidar_sam | plate | 50 / 15 | 12.3 -> 11.5 | -0.8 [-5.8, 7.1] | 2.5 [-3.8, 9.6] |
| v3b_nom_gt | lidar_sam | bowl | 43 / 14 | 34.5 -> 26.7 | -7.8 [-21.3, 14.1] | -2.0 [-14.2, 11.8] |
| v3b_nom_gt | lidar_sam | small (GT vol tertile 1) | 31 / 20 | 23.3 -> 17.8 | -5.6 [-23.5, 9.4] | -3.8 [-17.6, 9.5] |
| v3b_nom_gt | lidar_sam | medium (tertile 2) | 31 / 20 | 13.2 -> 13.5 | 0.2 [-7.7, 8.8] | -1.0 [-7.7, 7.5] |
| v3b_nom_gt | lidar_sam | large (tertile 3) | 31 / 20 | 18.9 -> 18.6 | -0.3 [-8.6, 13.0] | 6.0 [-2.8, 15.2] |
| v3b_nom_gt | lidar_sam | thick (>= 15 mm) | 93 / 29 | 17.3 -> 17.1 | -0.2 [-8.6, 5.7] | 0.4 [-6.2, 7.9] |
| v3b_nom_gt | lidar_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 34.5 -> 18.1 | -16.4 [-22.3, 6.1] | -2.6 [-12.3, 8.0] |
| v3b_nom_gt | lidar_sam | mid height (tertile 2) | 31 / 17 | 17.3 -> 13.5 | -3.8 [-13.0, 18.1] | -1.4 [-10.2, 9.7] |
| v3b_nom_gt | lidar_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 14.3 -> 15.0 | 0.7 [-6.6, 10.7] | 5.2 [-3.3, 14.2] |
| v3b_high_gt | lidar_sam | all | 93 / 29 | 17.3 -> 20.9 | 3.6 [-5.4, 12.5] | 3.4 [-3.5, 11.0] |
| v3b_high_gt | lidar_sam | plate | 50 / 15 | 12.3 -> 16.1 | 3.8 [-2.0, 14.0] | 8.4 [1.4, 15.9] |
| v3b_high_gt | lidar_sam | bowl | 43 / 14 | 34.5 -> 23.8 | -10.8 [-17.8, 12.0] | -2.4 [-13.8, 10.9] |
| v3b_high_gt | lidar_sam | small (GT vol tertile 1) | 31 / 20 | 23.3 -> 18.3 | -5.0 [-19.4, 20.8] | 1.1 [-10.9, 15.5] |
| v3b_high_gt | lidar_sam | medium (tertile 2) | 31 / 20 | 13.2 -> 16.9 | 3.7 [-5.4, 13.6] | 1.5 [-5.7, 10.2] |
| v3b_high_gt | lidar_sam | large (tertile 3) | 31 / 20 | 18.9 -> 25.6 | 6.8 [-4.1, 20.0] | 7.6 [-1.3, 15.9] |
| v3b_high_gt | lidar_sam | thick (>= 15 mm) | 93 / 29 | 17.3 -> 20.9 | 3.6 [-5.4, 12.5] | 3.4 [-3.5, 11.0] |
| v3b_high_gt | lidar_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 34.5 -> 19.0 | -15.5 [-20.5, 9.7] | -1.5 [-11.6, 9.4] |
| v3b_high_gt | lidar_sam | mid height (tertile 2) | 31 / 17 | 17.3 -> 19.0 | 1.8 [-8.2, 16.7] | 1.9 [-6.1, 11.9] |
| v3b_high_gt | lidar_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 14.3 -> 21.5 | 7.2 [-1.4, 18.4] | 9.8 [0.8, 18.5] |
| v3b_nom_g36_gt | lidar_sam | all | 93 / 29 | 17.3 -> 16.1 | -1.2 [-7.8, 3.6] | -2.6 [-7.8, 2.6] |
| v3b_nom_g36_gt | lidar_sam | plate | 50 / 15 | 12.3 -> 10.0 | -2.3 [-8.3, 5.2] | 0.8 [-6.0, 8.5] |
| v3b_nom_g36_gt | lidar_sam | bowl | 43 / 14 | 34.5 -> 24.7 | -9.8 [-16.1, 2.6] | -6.5 [-14.7, -0.1] |
| v3b_nom_g36_gt | lidar_sam | small (GT vol tertile 1) | 31 / 20 | 23.3 -> 16.7 | -6.6 [-21.5, 2.9] | -7.7 [-18.7, 1.0] |
| v3b_nom_g36_gt | lidar_sam | medium (tertile 2) | 31 / 20 | 13.2 -> 10.2 | -3.0 [-9.8, 8.1] | -2.5 [-8.4, 5.2] |
| v3b_nom_g36_gt | lidar_sam | large (tertile 3) | 31 / 20 | 18.9 -> 19.7 | 0.8 [-8.7, 13.2] | 2.4 [-4.2, 7.8] |
| v3b_nom_g36_gt | lidar_sam | thick (>= 15 mm) | 93 / 29 | 17.3 -> 16.1 | -1.2 [-7.8, 3.6] | -2.6 [-7.8, 2.6] |
| v3b_nom_g36_gt | lidar_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 34.5 -> 24.8 | -9.7 [-20.1, 2.7] | -5.6 [-13.0, 0.1] |
| v3b_nom_g36_gt | lidar_sam | mid height (tertile 2) | 31 / 17 | 17.3 -> 16.1 | -1.2 [-11.3, 6.3] | -4.1 [-12.0, 4.4] |
| v3b_nom_g36_gt | lidar_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 14.3 -> 13.6 | -0.7 [-6.9, 9.1] | 2.0 [-4.9, 9.7] |
| lidclean_gt | lidar_sam | all | 93 / 29 | 17.3 -> 13.5 | -3.8 [-10.4, 0.4] | -4.3 [-8.8, -0.0] |
| lidclean_gt | lidar_sam | plate | 50 / 15 | 12.3 -> 7.9 | -4.4 [-11.0, 2.5] | -5.3 [-11.7, 0.7] |
| lidclean_gt | lidar_sam | bowl | 43 / 14 | 34.5 -> 26.3 | -8.2 [-16.4, 7.3] | -3.2 [-8.6, 2.7] |
| lidclean_gt | lidar_sam | small (GT vol tertile 1) | 31 / 20 | 23.3 -> 17.7 | -5.6 [-19.5, 6.9] | -5.7 [-15.1, 2.9] |
| lidclean_gt | lidar_sam | medium (tertile 2) | 31 / 20 | 13.2 -> 11.2 | -2.0 [-10.7, 4.0] | -3.1 [-8.5, 2.6] |
| lidclean_gt | lidar_sam | large (tertile 3) | 31 / 20 | 18.9 -> 8.5 | -10.3 [-14.4, 2.0] | -4.2 [-7.5, -0.9] |
| lidclean_gt | lidar_sam | thick (>= 15 mm) | 93 / 29 | 17.3 -> 13.5 | -3.8 [-10.4, 0.4] | -4.3 [-8.8, -0.0] |
| lidclean_gt | lidar_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 34.5 -> 17.9 | -16.6 [-24.8, 4.3] | -5.0 [-10.7, 0.4] |
| lidclean_gt | lidar_sam | mid height (tertile 2) | 31 / 17 | 17.3 -> 13.7 | -3.6 [-11.5, 3.5] | -8.0 [-14.6, -2.0] |
| lidclean_gt | lidar_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 14.3 -> 9.4 | -4.9 [-9.0, 6.0] | 0.0 [-6.2, 6.3] |
| v3b_nom_gt | v3b_nom_sam | all | 93 / 29 | 21.4 -> 17.1 | -4.3 [-15.0, 0.7] | -1.1 [-5.9, 4.3] |
| v3b_nom_gt | v3b_nom_sam | plate | 50 / 15 | 17.4 -> 11.5 | -5.8 [-17.0, 2.8] | -3.8 [-10.9, 3.4] |
| v3b_nom_gt | v3b_nom_sam | bowl | 43 / 14 | 28.8 -> 26.7 | -2.1 [-8.2, 5.8] | 2.1 [-2.0, 10.4] |
| v3b_nom_gt | v3b_nom_sam | small (GT vol tertile 1) | 31 / 20 | 28.5 -> 17.8 | -10.8 [-19.3, -0.2] | -0.1 [-6.2, 8.2] |
| v3b_nom_gt | v3b_nom_sam | medium (tertile 2) | 31 / 20 | 19.3 -> 13.5 | -5.8 [-21.0, 0.0] | -3.6 [-9.3, 0.4] |
| v3b_nom_gt | v3b_nom_sam | large (tertile 3) | 31 / 20 | 21.4 -> 18.6 | -2.8 [-15.8, 5.5] | 0.6 [-6.0, 7.5] |
| v3b_nom_gt | v3b_nom_sam | thick (>= 15 mm) | 93 / 29 | 21.4 -> 17.1 | -4.3 [-15.0, 0.7] | -1.1 [-5.9, 4.3] |
| v3b_nom_gt | v3b_nom_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 26.3 -> 18.1 | -8.2 [-12.9, 4.5] | 1.4 [-4.1, 8.9] |
| v3b_nom_gt | v3b_nom_sam | mid height (tertile 2) | 31 / 17 | 17.8 -> 13.5 | -4.4 [-24.3, 2.1] | -1.5 [-7.5, 3.6] |
| v3b_nom_gt | v3b_nom_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 21.6 -> 15.0 | -6.6 [-19.8, 2.2] | -3.0 [-9.5, 4.6] |
| v3b_low_gt | v3b_low_sam | all | 93 / 29 | 18.8 -> 18.3 | -0.5 [-10.4, 1.5] | -3.0 [-6.3, -0.7] |
| v3b_low_gt | v3b_low_sam | plate | 50 / 15 | 13.2 -> 10.4 | -2.8 [-12.8, 1.6] | -4.0 [-9.8, -0.2] |
| v3b_low_gt | v3b_low_sam | bowl | 43 / 14 | 32.3 -> 28.7 | -3.6 [-9.9, 0.9] | -1.8 [-3.6, 0.0] |
| v3b_low_gt | v3b_low_sam | small (GT vol tertile 1) | 31 / 20 | 26.4 -> 18.5 | -7.9 [-13.6, 3.4] | -1.7 [-5.2, 0.9] |
| v3b_low_gt | v3b_low_sam | medium (tertile 2) | 31 / 20 | 20.2 -> 18.3 | -1.9 [-15.9, 2.3] | -4.8 [-10.7, -0.9] |
| v3b_low_gt | v3b_low_sam | large (tertile 3) | 31 / 20 | 17.3 -> 15.6 | -1.6 [-12.7, 1.9] | -2.4 [-5.8, -0.1] |
| v3b_low_gt | v3b_low_sam | thick (>= 15 mm) | 93 / 29 | 18.8 -> 18.3 | -0.5 [-10.4, 1.5] | -3.0 [-6.3, -0.7] |
| v3b_low_gt | v3b_low_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 24.3 -> 18.9 | -5.5 [-7.6, 1.2] | -1.4 [-3.3, 0.5] |
| v3b_low_gt | v3b_low_sam | mid height (tertile 2) | 31 / 17 | 20.2 -> 18.4 | -1.8 [-19.9, 4.8] | -2.9 [-9.0, 0.5] |
| v3b_low_gt | v3b_low_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 18.7 -> 15.6 | -3.1 [-13.7, 1.4] | -4.7 [-9.0, -1.5] |
| v3b_high_gt | v3b_high_sam | all | 93 / 29 | 25.1 -> 20.9 | -4.2 [-7.1, 3.0] | -0.4 [-3.5, 4.2] |
| v3b_high_gt | v3b_high_sam | plate | 50 / 15 | 22.5 -> 16.1 | -6.4 [-11.9, 0.4] | -2.8 [-5.5, 0.0] |
| v3b_high_gt | v3b_high_sam | bowl | 43 / 14 | 25.8 -> 23.8 | -2.1 [-6.1, 9.7] | 2.3 [-2.6, 11.7] |
| v3b_high_gt | v3b_high_sam | small (GT vol tertile 1) | 31 / 20 | 20.1 -> 18.3 | -1.8 [-7.4, 18.7] | 2.2 [-3.5, 11.3] |
| v3b_high_gt | v3b_high_sam | medium (tertile 2) | 31 / 20 | 18.4 -> 16.9 | -1.5 [-9.8, 5.0] | -1.6 [-6.4, 2.9] |
| v3b_high_gt | v3b_high_sam | large (tertile 3) | 31 / 20 | 32.5 -> 25.6 | -6.8 [-13.5, 2.4] | -1.8 [-6.9, 4.5] |
| v3b_high_gt | v3b_high_sam | thick (>= 15 mm) | 93 / 29 | 25.1 -> 20.9 | -4.2 [-7.1, 3.0] | -0.4 [-3.5, 4.2] |
| v3b_high_gt | v3b_high_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 20.0 -> 19.0 | -1.0 [-7.2, 16.3] | 3.7 [-1.9, 12.6] |
| v3b_high_gt | v3b_high_sam | mid height (tertile 2) | 31 / 17 | 25.6 -> 19.0 | -6.6 [-11.9, 3.5] | -3.7 [-8.1, -0.6] |
| v3b_high_gt | v3b_high_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 25.4 -> 21.5 | -3.9 [-10.3, 3.7] | -1.2 [-6.4, 5.1] |
| lidar_gt | lidar_sam | all | 93 / 29 | 17.3 -> 20.2 | 2.9 [-0.6, 5.7] | -0.6 [-4.4, 1.9] |
| lidar_gt | lidar_sam | plate | 50 / 15 | 12.3 -> 13.5 | 1.2 [-0.7, 5.0] | 1.9 [0.5, 4.0] |
| lidar_gt | lidar_sam | bowl | 43 / 14 | 34.5 -> 34.2 | -0.4 [-11.4, 7.1] | -3.5 [-11.6, 1.2] |
| lidar_gt | lidar_sam | small (GT vol tertile 1) | 31 / 20 | 23.3 -> 22.0 | -1.3 [-11.2, 8.1] | -3.6 [-11.1, 2.2] |
| lidar_gt | lidar_sam | medium (tertile 2) | 31 / 20 | 13.2 -> 16.9 | 3.7 [-0.4, 9.9] | 0.9 [-4.0, 5.1] |
| lidar_gt | lidar_sam | large (tertile 3) | 31 / 20 | 18.9 -> 22.8 | 3.9 [-1.6, 8.5] | 0.9 [-0.3, 2.2] |
| lidar_gt | lidar_sam | thick (>= 15 mm) | 93 / 29 | 17.3 -> 20.2 | 2.9 [-0.6, 5.7] | -0.6 [-4.4, 1.9] |
| lidar_gt | lidar_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 34.5 -> 28.3 | -6.2 [-15.9, 4.7] | -3.3 [-10.7, 1.1] |
| lidar_gt | lidar_sam | mid height (tertile 2) | 31 / 17 | 17.3 -> 20.2 | 2.9 [-1.2, 7.9] | -0.7 [-6.0, 3.3] |
| lidar_gt | lidar_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 14.3 -> 17.6 | 3.3 [-1.3, 8.8] | 2.2 [0.0, 5.1] |
| v3b_nom_sam | lidclean_sam | all | 93 / 29 | 12.5 -> 21.4 | 8.9 [0.7, 19.5] | 6.0 [0.5, 11.3] |
| v3b_nom_sam | lidclean_sam | plate | 50 / 15 | 8.4 -> 17.4 | 9.0 [0.9, 21.9] | 11.3 [5.2, 17.6] |
| v3b_nom_sam | lidclean_sam | bowl | 43 / 14 | 26.3 -> 28.8 | 2.5 [-10.5, 15.1] | -0.2 [-9.3, 7.6] |
| v3b_nom_sam | lidclean_sam | small (GT vol tertile 1) | 31 / 20 | 18.4 -> 28.5 | 10.2 [-9.1, 19.2] | 2.1 [-7.0, 10.2] |
| v3b_nom_sam | lidclean_sam | medium (tertile 2) | 31 / 20 | 11.1 -> 19.3 | 8.2 [-2.5, 25.3] | 5.6 [-0.6, 13.2] |
| v3b_nom_sam | lidclean_sam | large (tertile 3) | 31 / 20 | 8.7 -> 21.4 | 12.7 [2.5, 24.4] | 10.1 [2.2, 16.5] |
| v3b_nom_sam | lidclean_sam | thick (>= 15 mm) | 93 / 29 | 12.5 -> 21.4 | 8.9 [0.7, 19.5] | 6.0 [0.5, 11.3] |
| v3b_nom_sam | lidclean_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 18.4 -> 26.3 | 7.9 [-19.0, 17.9] | 1.0 [-9.0, 9.7] |
| v3b_nom_sam | lidclean_sam | mid height (tertile 2) | 31 / 17 | 12.8 -> 17.8 | 5.1 [-7.2, 31.8] | 8.6 [1.0, 18.4] |
| v3b_nom_sam | lidclean_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 9.9 -> 21.6 | 11.6 [1.9, 21.7] | 8.3 [3.0, 13.2] |
| v3b_low_sam | lidclean_sam | all | 93 / 29 | 12.5 -> 18.8 | 6.3 [0.1, 16.3] | 6.3 [0.3, 13.0] |
| v3b_low_sam | lidclean_sam | plate | 50 / 15 | 8.4 -> 13.2 | 4.9 [0.2, 16.4] | 8.3 [2.8, 15.0] |
| v3b_low_sam | lidclean_sam | bowl | 43 / 14 | 26.3 -> 32.3 | 6.0 [-8.7, 18.0] | 4.0 [-7.2, 16.8] |
| v3b_low_sam | lidclean_sam | small (GT vol tertile 1) | 31 / 20 | 18.4 -> 26.4 | 8.0 [-10.3, 18.1] | 2.6 [-8.1, 14.2] |
| v3b_low_sam | lidclean_sam | medium (tertile 2) | 31 / 20 | 11.1 -> 20.2 | 9.1 [-0.2, 23.7] | 6.6 [0.8, 14.0] |
| v3b_low_sam | lidclean_sam | large (tertile 3) | 31 / 20 | 8.7 -> 17.3 | 8.5 [-0.2, 24.2] | 9.8 [1.4, 18.7] |
| v3b_low_sam | lidclean_sam | thick (>= 15 mm) | 93 / 29 | 12.5 -> 18.8 | 6.3 [0.1, 16.3] | 6.3 [0.3, 13.0] |
| v3b_low_sam | lidclean_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 18.4 -> 24.3 | 5.9 [-17.5, 16.9] | 2.3 [-9.1, 14.1] |
| v3b_low_sam | lidclean_sam | mid height (tertile 2) | 31 / 17 | 12.8 -> 20.2 | 7.4 [-3.6, 27.8] | 9.4 [2.0, 18.8] |
| v3b_low_sam | lidclean_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 9.9 -> 18.7 | 8.8 [-0.1, 15.8] | 7.3 [1.7, 15.0] |
| v3b_high_sam | lidclean_sam | all | 93 / 29 | 12.5 -> 25.1 | 12.5 [1.8, 17.9] | 8.3 [2.5, 14.1] |
| v3b_high_sam | lidclean_sam | plate | 50 / 15 | 8.4 -> 22.5 | 14.2 [5.8, 19.7] | 16.2 [10.3, 22.3] |
| v3b_high_sam | lidclean_sam | bowl | 43 / 14 | 26.3 -> 25.8 | -0.5 [-12.5, 10.1] | -0.8 [-9.7, 7.5] |
| v3b_high_sam | lidclean_sam | small (GT vol tertile 1) | 31 / 20 | 18.4 -> 20.1 | 1.7 [-8.5, 14.9] | 4.8 [-4.9, 15.5] |
| v3b_high_sam | lidclean_sam | medium (tertile 2) | 31 / 20 | 11.1 -> 18.4 | 7.3 [-2.7, 18.5] | 6.1 [-0.4, 13.6] |
| v3b_high_sam | lidclean_sam | large (tertile 3) | 31 / 20 | 8.7 -> 32.5 | 23.8 [9.2, 28.3] | 14.0 [5.9, 20.0] |
| v3b_high_sam | lidclean_sam | thick (>= 15 mm) | 93 / 29 | 12.5 -> 25.1 | 12.5 [1.8, 17.9] | 8.3 [2.5, 14.1] |
| v3b_high_sam | lidclean_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 18.4 -> 20.0 | 1.6 [-19.4, 16.6] | -0.2 [-10.6, 8.6] |
| v3b_high_sam | lidclean_sam | mid height (tertile 2) | 31 / 17 | 12.8 -> 25.6 | 12.8 [-1.6, 26.2] | 14.0 [5.2, 25.1] |
| v3b_high_sam | lidclean_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 9.9 -> 25.4 | 15.4 [2.3, 18.8] | 11.2 [5.6, 16.3] |
| lidar_sam | lidclean_sam | all | 93 / 29 | 12.5 -> 17.3 | 4.7 [-0.3, 10.9] | 4.5 [0.4, 8.8] |
| lidar_sam | lidclean_sam | plate | 50 / 15 | 8.4 -> 12.3 | 3.9 [-3.0, 10.6] | 5.0 [-1.2, 11.7] |
| lidar_sam | lidclean_sam | bowl | 43 / 14 | 26.3 -> 34.5 | 8.2 [-6.3, 15.2] | 3.9 [-1.0, 8.3] |
| lidar_sam | lidclean_sam | small (GT vol tertile 1) | 31 / 20 | 18.4 -> 23.3 | 4.9 [-5.6, 18.2] | 5.9 [-1.6, 14.4] |
| lidar_sam | lidclean_sam | medium (tertile 2) | 31 / 20 | 11.1 -> 13.2 | 2.1 [-4.3, 10.0] | 3.0 [-3.0, 8.6] |
| lidar_sam | lidclean_sam | large (tertile 3) | 31 / 20 | 8.7 -> 18.9 | 10.2 [-2.5, 16.1] | 4.6 [0.9, 8.3] |
| lidar_sam | lidclean_sam | thick (>= 15 mm) | 93 / 29 | 12.5 -> 17.3 | 4.7 [-0.3, 10.9] | 4.5 [0.4, 8.8] |
| lidar_sam | lidclean_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 18.4 -> 34.5 | 16.1 [-4.9, 25.1] | 4.9 [-0.3, 10.7] |
| lidar_sam | lidclean_sam | mid height (tertile 2) | 31 / 17 | 12.8 -> 17.3 | 4.5 [-3.2, 13.2] | 8.5 [2.8, 14.9] |
| lidar_sam | lidclean_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 9.9 -> 14.3 | 4.3 [-5.2, 8.1] | 0.1 [-5.4, 5.9] |
| v3b_nom_sam | v3_sam | all | 93 / 29 | 15.6 -> 21.4 | 5.8 [0.4, 15.6] | 5.3 [2.0, 8.9] |
| v3b_nom_sam | v3_sam | plate | 50 / 15 | 10.9 -> 17.4 | 6.5 [0.1, 18.5] | 8.3 [3.7, 13.6] |
| v3b_nom_sam | v3_sam | bowl | 43 / 14 | 23.3 -> 28.8 | 5.5 [-4.1, 13.5] | 1.9 [-2.5, 5.8] |
| v3b_nom_sam | v3_sam | small (GT vol tertile 1) | 31 / 20 | 19.3 -> 28.5 | 9.2 [-5.5, 18.1] | 3.0 [-1.8, 8.5] |
| v3b_nom_sam | v3_sam | medium (tertile 2) | 31 / 20 | 13.0 -> 19.3 | 6.3 [-3.0, 23.2] | 6.0 [0.2, 13.3] |
| v3b_nom_sam | v3_sam | large (tertile 3) | 31 / 20 | 15.3 -> 21.4 | 6.1 [-1.1, 17.7] | 7.0 [2.4, 11.2] |
| v3b_nom_sam | v3_sam | thick (>= 15 mm) | 93 / 29 | 15.6 -> 21.4 | 5.8 [0.4, 15.6] | 5.3 [2.0, 8.9] |
| v3b_nom_sam | v3_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 19.3 -> 26.3 | 7.0 [-5.7, 15.9] | 4.0 [-1.7, 9.5] |
| v3b_nom_sam | v3_sam | mid height (tertile 2) | 31 / 17 | 11.3 -> 17.8 | 6.6 [-4.7, 31.6] | 7.5 [0.7, 16.2] |
| v3b_nom_sam | v3_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 15.9 -> 21.6 | 5.7 [-1.4, 17.0] | 4.5 [-0.7, 9.4] |
| v3b_low_sam | v3b_nom_sam | all | 93 / 29 | 21.4 -> 18.8 | -2.6 [-10.0, 3.5] | 0.4 [-3.6, 5.1] |
| v3b_low_sam | v3b_nom_sam | plate | 50 / 15 | 17.4 -> 13.2 | -4.1 [-12.6, 3.4] | -2.9 [-8.1, 0.7] |
| v3b_low_sam | v3b_nom_sam | bowl | 43 / 14 | 28.8 -> 32.3 | 3.5 [-2.2, 8.0] | 4.2 [-0.4, 12.8] |
| v3b_low_sam | v3b_nom_sam | small (GT vol tertile 1) | 31 / 20 | 28.5 -> 26.4 | -2.1 [-13.3, 3.5] | 0.5 [-5.9, 9.0] |
| v3b_low_sam | v3b_nom_sam | medium (tertile 2) | 31 / 20 | 19.3 -> 20.2 | 1.0 [-8.2, 5.8] | 1.0 [-1.5, 3.4] |
| v3b_low_sam | v3b_nom_sam | large (tertile 3) | 31 / 20 | 21.4 -> 17.3 | -4.1 [-16.4, 3.5] | -0.3 [-5.6, 5.5] |
| v3b_low_sam | v3b_nom_sam | thick (>= 15 mm) | 93 / 29 | 21.4 -> 18.8 | -2.6 [-10.0, 3.5] | 0.4 [-3.6, 5.1] |
| v3b_low_sam | v3b_nom_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 26.3 -> 24.3 | -2.0 [-11.0, 7.8] | 1.4 [-4.8, 9.9] |
| v3b_low_sam | v3b_nom_sam | mid height (tertile 2) | 31 / 17 | 17.8 -> 20.2 | 2.4 [-4.7, 5.7] | 0.8 [-1.1, 2.3] |
| v3b_low_sam | v3b_nom_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 21.6 -> 18.7 | -2.9 [-14.5, 3.8] | -1.0 [-6.8, 5.4] |
| v3b_high_sam | v3b_nom_sam | all | 93 / 29 | 21.4 -> 25.1 | 3.7 [-7.2, 8.5] | 2.4 [-0.8, 5.9] |
| v3b_high_sam | v3b_nom_sam | plate | 50 / 15 | 17.4 -> 22.5 | 5.1 [-3.3, 12.3] | 4.9 [0.4, 10.0] |
| v3b_high_sam | v3b_nom_sam | bowl | 43 / 14 | 28.8 -> 25.8 | -3.0 [-13.3, 5.6] | -0.6 [-4.1, 4.0] |
| v3b_high_sam | v3b_nom_sam | small (GT vol tertile 1) | 31 / 20 | 28.5 -> 20.1 | -8.5 [-16.5, 9.1] | 2.7 [-4.1, 11.3] |
| v3b_high_sam | v3b_nom_sam | medium (tertile 2) | 31 / 20 | 19.3 -> 18.4 | -0.9 [-9.0, 7.8] | 0.5 [-3.0, 4.1] |
| v3b_high_sam | v3b_nom_sam | large (tertile 3) | 31 / 20 | 21.4 -> 32.5 | 11.1 [-3.8, 17.2] | 3.9 [0.2, 7.8] |
| v3b_high_sam | v3b_nom_sam | thick (>= 15 mm) | 93 / 29 | 21.4 -> 25.1 | 3.7 [-7.2, 8.5] | 2.4 [-0.8, 5.9] |
| v3b_high_sam | v3b_nom_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 26.3 -> 20.0 | -6.3 [-13.3, 7.3] | -1.2 [-5.0, 2.3] |
| v3b_high_sam | v3b_nom_sam | mid height (tertile 2) | 31 / 17 | 17.8 -> 25.6 | 7.8 [-13.4, 18.6] | 5.4 [-0.6, 13.0] |
| v3b_high_sam | v3b_nom_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 21.6 -> 25.4 | 3.8 [-8.2, 9.0] | 2.9 [-0.6, 6.8] |
| v3b_nom_gt | lidar_gt | all | 93 / 29 | 20.2 -> 17.1 | -3.1 [-10.9, 3.9] | 1.0 [-4.9, 7.7] |
| v3b_nom_gt | lidar_gt | plate | 50 / 15 | 13.5 -> 11.5 | -1.9 [-7.7, 5.6] | 0.6 [-5.2, 6.7] |
| v3b_nom_gt | lidar_gt | bowl | 43 / 14 | 34.2 -> 26.7 | -7.5 [-19.7, 14.4] | 1.5 [-9.3, 14.6] |
| v3b_nom_gt | lidar_gt | small (GT vol tertile 1) | 31 / 20 | 22.0 -> 17.8 | -4.2 [-24.2, 10.6] | -0.2 [-12.1, 11.8] |
| v3b_nom_gt | lidar_gt | medium (tertile 2) | 31 / 20 | 16.9 -> 13.5 | -3.4 [-11.5, 4.3] | -1.9 [-8.0, 5.2] |
| v3b_nom_gt | lidar_gt | large (tertile 3) | 31 / 20 | 22.8 -> 18.6 | -4.2 [-13.2, 12.1] | 5.1 [-3.7, 13.9] |
| v3b_nom_gt | lidar_gt | thick (>= 15 mm) | 93 / 29 | 20.2 -> 17.1 | -3.1 [-10.9, 3.9] | 1.0 [-4.9, 7.7] |
| v3b_nom_gt | lidar_gt | flat (height tertile 1, <= 35 mm) | 31 / 20 | 28.3 -> 18.1 | -10.1 [-20.7, 9.5] | 0.7 [-8.6, 12.1] |
| v3b_nom_gt | lidar_gt | mid height (tertile 2) | 31 / 17 | 20.2 -> 13.5 | -6.7 [-14.9, 15.8] | -0.6 [-7.6, 9.1] |
| v3b_nom_gt | lidar_gt | tall (height tertile 3, > 39 mm) | 31 / 19 | 17.6 -> 15.0 | -2.6 [-9.0, 8.4] | 3.0 [-4.8, 10.9] |
| v3b_high_gt | lidar_gt | all | 93 / 29 | 20.2 -> 20.9 | 0.7 [-7.2, 9.8] | 4.0 [-2.3, 10.9] |
| v3b_high_gt | lidar_gt | plate | 50 / 15 | 13.5 -> 16.1 | 2.6 [-3.8, 12.3] | 6.5 [-0.3, 13.3] |
| v3b_high_gt | lidar_gt | bowl | 43 / 14 | 34.2 -> 23.8 | -10.4 [-16.6, 9.4] | 1.1 [-9.0, 13.6] |
| v3b_high_gt | lidar_gt | small (GT vol tertile 1) | 31 / 20 | 22.0 -> 18.3 | -3.7 [-17.6, 20.8] | 4.8 [-5.2, 16.8] |
| v3b_high_gt | lidar_gt | medium (tertile 2) | 31 / 20 | 16.9 -> 16.9 | 0.0 [-8.9, 9.2] | 0.6 [-5.6, 7.8] |
| v3b_high_gt | lidar_gt | large (tertile 3) | 31 / 20 | 22.8 -> 25.6 | 2.9 [-7.0, 20.3] | 6.7 [-1.9, 14.5] |
| v3b_high_gt | lidar_gt | thick (>= 15 mm) | 93 / 29 | 20.2 -> 20.9 | 0.7 [-7.2, 9.8] | 4.0 [-2.3, 10.9] |
| v3b_high_gt | lidar_gt | flat (height tertile 1, <= 35 mm) | 31 / 20 | 28.3 -> 19.0 | -9.3 [-18.2, 13.4] | 1.8 [-7.1, 12.7] |
| v3b_high_gt | lidar_gt | mid height (tertile 2) | 31 / 17 | 20.2 -> 19.0 | -1.1 [-9.7, 16.2] | 2.6 [-4.8, 11.3] |
| v3b_high_gt | lidar_gt | tall (height tertile 3, > 39 mm) | 31 / 19 | 17.6 -> 21.5 | 3.9 [-4.3, 15.9] | 7.7 [-0.7, 15.2] |
| v3b_low_gt | lidar_gt | all | 93 / 29 | 20.2 -> 18.3 | -1.9 [-9.8, 3.4] | -0.5 [-6.0, 5.7] |
| v3b_low_gt | lidar_gt | plate | 50 / 15 | 13.5 -> 10.4 | -3.1 [-8.6, 2.8] | -2.6 [-7.1, 1.7] |
| v3b_low_gt | lidar_gt | bowl | 43 / 14 | 34.2 -> 28.7 | -5.4 [-16.7, 11.4] | 1.8 [-8.9, 14.3] |
| v3b_low_gt | lidar_gt | small (GT vol tertile 1) | 31 / 20 | 22.0 -> 18.5 | -3.5 [-20.0, 10.4] | -1.4 [-12.1, 9.5] |
| v3b_low_gt | lidar_gt | medium (tertile 2) | 31 / 20 | 16.9 -> 18.3 | 1.4 [-7.8, 6.0] | -2.1 [-8.0, 4.8] |
| v3b_low_gt | lidar_gt | large (tertile 3) | 31 / 20 | 22.8 -> 15.6 | -7.2 [-16.0, 7.7] | 1.9 [-6.4, 10.4] |
| v3b_low_gt | lidar_gt | thick (>= 15 mm) | 93 / 29 | 20.2 -> 18.3 | -1.9 [-9.8, 3.4] | -0.5 [-6.0, 5.7] |
| v3b_low_gt | lidar_gt | flat (height tertile 1, <= 35 mm) | 31 / 20 | 28.3 -> 18.9 | -9.4 [-19.6, 8.9] | -0.7 [-9.7, 10.4] |
| v3b_low_gt | lidar_gt | mid height (tertile 2) | 31 / 17 | 20.2 -> 18.4 | -1.8 [-9.9, 13.6] | -1.2 [-7.2, 7.3] |
| v3b_low_gt | lidar_gt | tall (height tertile 3, > 39 mm) | 31 / 19 | 17.6 -> 15.6 | -1.9 [-9.8, 5.2] | 0.3 [-6.7, 7.1] |