split=all (DEV = scene number % 4 in 0,1), 57 scenes common to all arms; GT-volume tertile cuts 30.3 / 46.6 mL; thin = vertical extent < 15 mm. APE %, median [95 % scene-clustered bootstrap CI].

| arm | n items / scenes | strict item median APE | per-name median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|---|
| lidar_sam | 172 / 57 | 17.1 [12.9, 22.2] | 18.6 [13.5, 25.6] | 15.9 [10.2, 21.9] | 16.7 [8.4, 23.3] | 16.7 [8.4, 23.3] | 0.0 |
| v3_sam | 172 / 57 | 14.5 [10.9, 17.8] | 15.9 [11.4, 19.3] | 8.0 [1.8, 13.5] | 13.1 [10.3, 18.1] | 10.5 [2.6, 17.7] | 0.0 |
| v3b_low_sam | 172 / 57 | 17.6 [12.4, 24.7] | 18.7 [13.5, 26.4] | 10.5 [5.3, 17.6] | 14.9 [10.3, 26.1] | 10.3 [4.7, 20.4] | 0.0 |
| v3b_nom_sam | 172 / 57 | 19.1 [14.6, 25.1] | 21.3 [15.9, 26.3] | 12.1 [6.7, 16.5] | 18.8 [12.7, 24.3] | 13.0 [6.9, 22.5] | 0.0 |
| v3b_high_sam | 172 / 57 | 20.0 [15.9, 25.6] | 21.3 [17.3, 27.4] | 13.9 [9.4, 19.1] | 20.4 [12.3, 27.7] | 16.3 [8.4, 25.3] | 0.0 |
| v3b_nom_g36_sam | 172 / 57 | 15.8 [12.1, 21.7] | 17.4 [13.1, 25.4] | 12.1 [7.2, 21.2] | 15.4 [12.2, 24.3] | 13.1 [8.4, 24.3] | 0.0 |
| lidclean_sam | 172 / 57 | 13.0 [10.8, 17.0] | 13.6 [10.9, 18.5] | 8.3 [-1.4, 15.5] | 9.3 [7.7, 13.7] | 4.3 [-0.1, 13.7] | 0.0 |
| lidar_gt | 172 / 57 | 18.0 [13.2, 23.5] | 20.4 [14.2, 28.4] | 15.5 [8.5, 23.2] | 18.6 [10.3, 23.3] | 18.6 [9.5, 23.3] | 0.0 |
| v3_gt | 172 / 57 | 13.1 [10.5, 18.1] | 14.4 [10.5, 19.8] | 8.1 [3.7, 13.9] | 13.0 [7.7, 18.6] | 10.4 [4.1, 16.8] | 0.0 |
| v3b_low_gt | 172 / 57 | 18.0 [12.3, 20.8] | 18.5 [13.5, 22.0] | 8.7 [4.0, 17.4] | 14.9 [9.6, 24.9] | 9.6 [5.5, 22.0] | 0.0 |
| v3b_nom_gt | 172 / 57 | 17.2 [11.5, 20.6] | 18.2 [13.6, 22.8] | 9.9 [6.4, 17.5] | 14.0 [10.2, 22.9] | 10.2 [7.2, 20.2] | 0.0 |
| v3b_high_gt | 172 / 57 | 19.1 [15.1, 23.0] | 21.3 [17.1, 26.7] | 14.0 [10.7, 19.1] | 15.8 [12.8, 23.1] | 14.3 [10.4, 22.5] | 0.0 |
| v3b_nom_g36_gt | 172 / 57 | 17.4 [12.5, 23.5] | 18.7 [13.6, 25.4] | 13.6 [6.8, 22.8] | 20.8 [12.0, 25.6] | 13.2 [7.7, 25.6] | 0.0 |
| lidclean_gt | 172 / 57 | 13.2 [10.2, 17.7] | 13.5 [9.8, 18.9] | 9.1 [2.2, 17.1] | 9.0 [7.2, 13.9] | 7.9 [1.7, 13.9] | 0.0 |

Paired differences (A - B; negative = A better), strict item APE, same (scene, GT item) rows:

| A | B | split | n items / scenes | median B -> A | delta of medians | mean per-item delta |
|---|---|---|---|---|---|---|
| v3_sam | lidar_sam | all | 172 / 57 | 17.1 -> 14.5 | -2.6 [-7.1, 2.3] | -4.4 [-7.6, -1.2] |
| v3_sam | lidar_sam | plate | 98 / 30 | 11.5 -> 9.6 | -1.9 [-5.3, 4.0] | -1.8 [-5.2, 1.7] |
| v3_sam | lidar_sam | bowl | 74 / 27 | 35.2 -> 21.0 | -14.2 [-18.7, -1.5] | -7.9 [-13.5, -2.1] |
| v3_sam | lidar_sam | small (GT vol tertile 1) | 58 / 36 | 20.2 -> 17.3 | -3.0 [-14.6, 5.4] | -6.7 [-13.6, -0.4] |
| v3_sam | lidar_sam | medium (tertile 2) | 57 / 40 | 13.2 -> 12.7 | -0.5 [-7.1, 4.2] | -4.1 [-8.4, 0.7] |
| v3_sam | lidar_sam | large (tertile 3) | 57 / 42 | 17.2 -> 15.3 | -1.9 [-10.2, 4.3] | -2.5 [-7.4, 2.4] |
| v3_sam | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 20.3 | 6.3 [-13.9, 8.9] | -0.6 [-13.9, 8.9] |
| v3_sam | lidar_sam | thick (>= 15 mm) | 169 / 57 | 17.2 -> 14.0 | -3.2 [-7.6, 2.1] | -4.5 [-7.7, -1.2] |
| v3_sam | lidar_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 24.9 -> 20.5 | -4.4 [-17.2, 3.8] | -7.3 [-12.3, -2.8] |
| v3_sam | lidar_sam | mid height (tertile 2) | 57 / 31 | 18.4 -> 13.5 | -4.8 [-11.7, 2.3] | -5.9 [-11.3, -0.4] |
| v3_sam | lidar_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 8.9 -> 9.6 | 0.8 [-4.8, 5.4] | -0.1 [-4.4, 4.5] |
| v3b_low_sam | lidar_sam | all | 172 / 57 | 17.1 -> 17.6 | 0.5 [-4.3, 6.3] | -0.2 [-4.4, 4.3] |
| v3b_low_sam | lidar_sam | plate | 98 / 30 | 11.5 -> 12.0 | 0.5 [-1.9, 5.6] | 3.4 [0.1, 7.1] |
| v3b_low_sam | lidar_sam | bowl | 74 / 27 | 35.2 -> 27.2 | -8.0 [-16.3, 6.4] | -4.9 [-13.4, 4.4] |
| v3b_low_sam | lidar_sam | small (GT vol tertile 1) | 58 / 36 | 20.2 -> 19.3 | -0.9 [-12.7, 11.2] | -3.1 [-12.5, 6.0] |
| v3b_low_sam | lidar_sam | medium (tertile 2) | 57 / 40 | 13.2 -> 18.7 | 5.5 [-2.9, 11.3] | 1.8 [-3.3, 7.6] |
| v3b_low_sam | lidar_sam | large (tertile 3) | 57 / 42 | 17.2 -> 13.5 | -3.7 [-10.2, 5.2] | 0.8 [-4.7, 6.4] |
| v3b_low_sam | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 8.9 | -5.2 [-6.5, -2.8] | -5.2 [-6.5, -2.8] |
| v3b_low_sam | lidar_sam | thick (>= 15 mm) | 169 / 57 | 17.2 -> 17.9 | 0.7 [-4.4, 6.9] | -0.1 [-4.4, 4.5] |
| v3b_low_sam | lidar_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 24.9 -> 24.4 | -0.6 [-15.7, 10.2] | -2.3 [-10.1, 5.3] |
| v3b_low_sam | lidar_sam | mid height (tertile 2) | 57 / 31 | 18.4 -> 18.8 | 0.5 [-10.4, 15.5] | -0.6 [-8.0, 7.4] |
| v3b_low_sam | lidar_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 8.9 -> 11.7 | 2.9 [-2.2, 7.8] | 2.4 [-1.9, 7.0] |
| v3b_nom_sam | lidar_sam | all | 172 / 57 | 17.1 -> 19.1 | 2.0 [-3.8, 8.2] | -0.0 [-4.1, 4.0] |
| v3b_nom_sam | lidar_sam | plate | 98 / 30 | 11.5 -> 15.6 | 4.1 [-0.0, 10.4] | 5.2 [1.6, 9.4] |
| v3b_nom_sam | lidar_sam | bowl | 74 / 27 | 35.2 -> 26.6 | -8.6 [-18.3, 5.3] | -7.0 [-14.2, -0.1] |
| v3b_nom_sam | lidar_sam | small (GT vol tertile 1) | 58 / 36 | 20.2 -> 21.8 | 1.5 [-10.9, 12.4] | -3.2 [-11.6, 4.6] |
| v3b_nom_sam | lidar_sam | medium (tertile 2) | 57 / 40 | 13.2 -> 17.8 | 4.6 [-2.9, 11.9] | 1.7 [-3.3, 7.2] |
| v3b_nom_sam | lidar_sam | large (tertile 3) | 57 / 42 | 17.2 -> 16.2 | -1.0 [-8.4, 8.6] | 1.5 [-3.9, 6.6] |
| v3b_nom_sam | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 11.2 | -2.8 [-9.2, -0.9] | -4.3 [-9.2, -0.9] |
| v3b_nom_sam | lidar_sam | thick (>= 15 mm) | 169 / 57 | 17.2 -> 19.8 | 2.6 [-4.0, 8.7] | 0.1 [-4.0, 4.1] |
| v3b_nom_sam | lidar_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 24.9 -> 24.3 | -0.6 [-14.4, 10.3] | -2.5 [-9.3, 3.7] |
| v3b_nom_sam | lidar_sam | mid height (tertile 2) | 57 / 31 | 18.4 -> 17.8 | -0.5 [-9.9, 15.7] | -1.4 [-8.4, 6.0] |
| v3b_nom_sam | lidar_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 8.9 -> 14.4 | 5.5 [-0.4, 12.1] | 3.9 [-1.1, 8.9] |
| v3b_high_sam | lidar_sam | all | 172 / 57 | 17.1 -> 20.0 | 2.8 [-1.9, 8.0] | 3.1 [-1.4, 7.4] |
| v3b_high_sam | lidar_sam | plate | 98 / 30 | 11.5 -> 18.4 | 6.9 [2.7, 13.8] | 9.6 [5.2, 14.3] |
| v3b_high_sam | lidar_sam | bowl | 74 / 27 | 35.2 -> 20.8 | -14.4 [-20.7, -0.5] | -5.6 [-12.3, 0.9] |
| v3b_high_sam | lidar_sam | small (GT vol tertile 1) | 58 / 36 | 20.2 -> 19.2 | -1.0 [-12.6, 7.0] | -0.5 [-8.3, 7.6] |
| v3b_high_sam | lidar_sam | medium (tertile 2) | 57 / 40 | 13.2 -> 21.1 | 7.8 [1.0, 15.6] | 5.4 [0.2, 10.7] |
| v3b_high_sam | lidar_sam | large (tertile 3) | 57 / 42 | 17.2 -> 18.4 | 1.2 [-5.9, 10.6] | 4.5 [-1.5, 10.1] |
| v3b_high_sam | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 7.6 | -6.5 [-10.7, 4.2] | -4.3 [-10.7, 4.2] |
| v3b_high_sam | lidar_sam | thick (>= 15 mm) | 169 / 57 | 17.2 -> 20.1 | 2.9 [-2.1, 8.5] | 3.2 [-1.3, 7.6] |
| v3b_high_sam | lidar_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 24.9 -> 22.1 | -2.9 [-16.6, 9.1] | -0.3 [-8.0, 6.4] |
| v3b_high_sam | lidar_sam | mid height (tertile 2) | 57 / 31 | 18.4 -> 19.9 | 1.6 [-7.7, 10.3] | 1.7 [-4.7, 8.9] |
| v3b_high_sam | lidar_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 8.9 -> 18.1 | 9.2 [1.1, 13.9] | 7.9 [3.0, 12.5] |
| v3b_nom_g36_sam | lidar_sam | all | 172 / 57 | 17.1 -> 15.8 | -1.3 [-5.2, 3.6] | -2.1 [-5.3, 1.2] |
| v3b_nom_g36_sam | lidar_sam | plate | 98 / 30 | 11.5 -> 11.0 | -0.5 [-3.1, 4.5] | 1.1 [-2.3, 4.8] |
| v3b_nom_g36_sam | lidar_sam | bowl | 74 / 27 | 35.2 -> 27.1 | -8.0 [-15.5, 2.1] | -6.3 [-12.0, -0.6] |
| v3b_nom_g36_sam | lidar_sam | small (GT vol tertile 1) | 58 / 36 | 20.2 -> 18.3 | -1.9 [-10.7, 8.6] | -3.4 [-11.0, 4.0] |
| v3b_nom_g36_sam | lidar_sam | medium (tertile 2) | 57 / 40 | 13.2 -> 14.5 | 1.2 [-4.3, 8.0] | -0.8 [-4.3, 2.9] |
| v3b_nom_g36_sam | lidar_sam | large (tertile 3) | 57 / 42 | 17.2 -> 15.0 | -2.2 [-9.9, 5.4] | -2.0 [-6.2, 1.8] |
| v3b_nom_g36_sam | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 1.5 | -12.6 [-13.8, -7.3] | -10.5 [-13.8, -7.3] |
| v3b_nom_g36_sam | lidar_sam | thick (>= 15 mm) | 169 / 57 | 17.2 -> 16.0 | -1.2 [-5.3, 3.9] | -1.9 [-5.3, 1.4] |
| v3b_nom_g36_sam | lidar_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 24.9 -> 26.3 | 1.4 [-9.7, 8.7] | -2.2 [-7.2, 2.6] |
| v3b_nom_g36_sam | lidar_sam | mid height (tertile 2) | 57 / 31 | 18.4 -> 16.0 | -2.3 [-9.2, 4.2] | -3.1 [-9.1, 3.0] |
| v3b_nom_g36_sam | lidar_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 8.9 -> 8.8 | -0.1 [-5.5, 4.7] | -0.9 [-5.0, 3.4] |
| lidclean_sam | lidar_sam | all | 172 / 57 | 17.1 -> 13.0 | -4.1 [-7.9, 0.1] | -4.0 [-6.9, -1.1] |
| lidclean_sam | lidar_sam | plate | 98 / 30 | 11.5 -> 8.8 | -2.8 [-5.2, 2.9] | -3.3 [-7.4, 0.3] |
| lidclean_sam | lidar_sam | bowl | 74 / 27 | 35.2 -> 26.5 | -8.7 [-13.9, 2.1] | -4.8 [-9.1, -0.4] |
| lidclean_sam | lidar_sam | small (GT vol tertile 1) | 58 / 36 | 20.2 -> 16.6 | -3.6 [-11.9, 2.2] | -5.2 [-10.7, 0.1] |
| lidclean_sam | lidar_sam | medium (tertile 2) | 57 / 40 | 13.2 -> 11.1 | -2.1 [-8.4, 2.2] | -3.5 [-7.6, 0.6] |
| lidclean_sam | lidar_sam | large (tertile 3) | 57 / 42 | 17.2 -> 11.6 | -5.6 [-12.8, 2.9] | -3.2 [-6.3, 0.0] |
| lidclean_sam | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 11.1 | -3.0 [-3.7, -3.0] | -3.4 [-3.7, -3.0] |
| lidclean_sam | lidar_sam | thick (>= 15 mm) | 169 / 57 | 17.2 -> 13.1 | -4.1 [-8.2, 0.3] | -4.0 [-6.9, -1.1] |
| lidclean_sam | lidar_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 24.9 -> 18.7 | -6.2 [-15.8, 1.5] | -4.4 [-8.8, -0.4] |
| lidclean_sam | lidar_sam | mid height (tertile 2) | 57 / 31 | 18.4 -> 15.5 | -2.9 [-8.9, 2.4] | -5.3 [-10.2, -0.3] |
| lidclean_sam | lidar_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 8.9 -> 8.8 | -0.1 [-4.9, 3.8] | -2.1 [-6.1, 1.4] |
| lidar_gt | lidar_sam | all | 172 / 57 | 17.1 -> 18.0 | 0.9 [-1.3, 3.8] | -0.6 [-2.9, 1.0] |
| lidar_gt | lidar_sam | plate | 98 / 30 | 11.5 -> 11.3 | -0.2 [-1.0, 2.5] | 1.5 [0.5, 2.7] |
| lidar_gt | lidar_sam | bowl | 74 / 27 | 35.2 -> 34.6 | -0.6 [-8.0, 3.5] | -3.5 [-8.2, -0.1] |
| lidar_gt | lidar_sam | small (GT vol tertile 1) | 58 / 36 | 20.2 -> 21.5 | 1.3 [-3.7, 7.1] | -1.8 [-5.7, 1.4] |
| lidar_gt | lidar_sam | medium (tertile 2) | 57 / 40 | 13.2 -> 15.5 | 2.3 [-1.0, 5.7] | 0.7 [-2.0, 3.1] |
| lidar_gt | lidar_sam | large (tertile 3) | 57 / 42 | 17.2 -> 15.5 | -1.7 [-5.8, 8.9] | -0.7 [-4.0, 1.9] |
| lidar_gt | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 12.2 | -1.8 [-2.8, -1.8] | -2.2 [-2.8, -1.8] |
| lidar_gt | lidar_sam | thick (>= 15 mm) | 169 / 57 | 17.2 -> 18.8 | 1.6 [-1.0, 4.1] | -0.6 [-2.9, 1.1] |
| lidar_gt | lidar_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 24.9 -> 23.5 | -1.4 [-8.7, 4.4] | -2.2 [-6.3, 0.8] |
| lidar_gt | lidar_sam | mid height (tertile 2) | 57 / 31 | 18.4 -> 19.2 | 0.8 [-1.8, 5.5] | -1.5 [-4.3, 1.1] |
| lidar_gt | lidar_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 8.9 -> 9.7 | 0.9 [-1.8, 4.2] | 1.8 [0.3, 3.6] |
| v3_gt | lidar_sam | all | 172 / 57 | 17.1 -> 13.1 | -4.1 [-8.2, 1.0] | -3.5 [-6.7, -0.2] |
| v3_gt | lidar_sam | plate | 98 / 30 | 11.5 -> 9.1 | -2.4 [-5.8, 2.9] | -1.7 [-5.3, 2.2] |
| v3_gt | lidar_sam | bowl | 74 / 27 | 35.2 -> 27.1 | -8.1 [-18.0, 0.6] | -5.9 [-11.4, -0.2] |
| v3_gt | lidar_sam | small (GT vol tertile 1) | 58 / 36 | 20.2 -> 17.1 | -3.1 [-14.0, 5.1] | -5.4 [-11.5, 0.2] |
| v3_gt | lidar_sam | medium (tertile 2) | 57 / 40 | 13.2 -> 10.9 | -2.3 [-8.4, 2.3] | -3.9 [-8.3, 0.8] |
| v3_gt | lidar_sam | large (tertile 3) | 57 / 42 | 17.2 -> 12.3 | -4.9 [-10.0, 3.6] | -1.2 [-5.9, 3.4] |
| v3_gt | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 19.8 | 5.8 [-13.1, 8.1] | -0.2 [-13.1, 8.1] |
| v3_gt | lidar_sam | thick (>= 15 mm) | 169 / 57 | 17.2 -> 12.9 | -4.3 [-8.7, 0.9] | -3.6 [-6.8, -0.1] |
| v3_gt | lidar_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 24.9 -> 19.9 | -5.0 [-18.1, 4.1] | -6.2 [-11.4, -1.7] |
| v3_gt | lidar_sam | mid height (tertile 2) | 57 / 31 | 18.4 -> 12.4 | -6.0 [-12.0, 2.5] | -4.8 [-10.3, 0.6] |
| v3_gt | lidar_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 8.9 -> 9.4 | 0.5 [-5.4, 4.6] | 0.6 [-3.9, 5.7] |
| v3b_low_gt | lidar_sam | all | 172 / 57 | 17.1 -> 18.0 | 0.9 [-4.1, 5.0] | -1.8 [-6.2, 2.7] |
| v3b_low_gt | lidar_sam | plate | 98 / 30 | 11.5 -> 10.9 | -0.6 [-3.5, 4.6] | 1.4 [-2.1, 5.5] |
| v3b_low_gt | lidar_sam | bowl | 74 / 27 | 35.2 -> 25.8 | -9.3 [-17.3, 3.9] | -6.0 [-14.6, 3.2] |
| v3b_low_gt | lidar_sam | small (GT vol tertile 1) | 58 / 36 | 20.2 -> 20.3 | 0.0 [-12.8, 7.7] | -3.7 [-12.5, 4.8] |
| v3b_low_gt | lidar_sam | medium (tertile 2) | 57 / 40 | 13.2 -> 14.6 | 1.4 [-5.1, 6.6] | -1.7 [-6.2, 3.2] |
| v3b_low_gt | lidar_sam | large (tertile 3) | 57 / 42 | 17.2 -> 15.6 | -1.6 [-9.6, 5.8] | 0.0 [-5.7, 5.7] |
| v3b_low_gt | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 10.8 | -3.3 [-12.9, -0.9] | -6.3 [-12.9, -0.9] |
| v3b_low_gt | lidar_sam | thick (>= 15 mm) | 169 / 57 | 17.2 -> 18.3 | 1.1 [-4.2, 5.3] | -1.7 [-6.2, 3.0] |
| v3b_low_gt | lidar_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 24.9 -> 20.6 | -4.3 [-17.3, 8.2] | -3.6 [-11.8, 4.2] |
| v3b_low_gt | lidar_sam | mid height (tertile 2) | 57 / 31 | 18.4 -> 18.8 | 0.4 [-8.5, 11.1] | -2.5 [-9.7, 5.2] |
| v3b_low_gt | lidar_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 8.9 -> 9.3 | 0.4 [-3.6, 6.3] | 0.8 [-3.0, 4.8] |
| v3b_nom_gt | lidar_sam | all | 172 / 57 | 17.1 -> 17.2 | 0.1 [-6.2, 4.7] | -0.8 [-5.3, 3.9] |
| v3b_nom_gt | lidar_sam | plate | 98 / 30 | 11.5 -> 10.9 | -0.6 [-2.8, 6.0] | 3.2 [-0.6, 7.6] |
| v3b_nom_gt | lidar_sam | bowl | 74 / 27 | 35.2 -> 24.5 | -10.7 [-19.4, 3.0] | -6.1 [-14.6, 3.2] |
| v3b_nom_gt | lidar_sam | small (GT vol tertile 1) | 58 / 36 | 20.2 -> 18.9 | -1.3 [-14.5, 7.1] | -3.6 [-12.7, 5.1] |
| v3b_nom_gt | lidar_sam | medium (tertile 2) | 57 / 40 | 13.2 -> 13.5 | 0.2 [-6.3, 8.4] | -0.2 [-5.0, 5.0] |
| v3b_nom_gt | lidar_sam | large (tertile 3) | 57 / 42 | 17.2 -> 17.1 | -0.1 [-9.5, 6.7] | 1.4 [-4.5, 7.4] |
| v3b_nom_gt | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 3.8 | -10.3 [-10.3, -2.6] | -7.3 [-10.3, -2.6] |
| v3b_nom_gt | lidar_sam | thick (>= 15 mm) | 169 / 57 | 17.2 -> 17.5 | 0.3 [-6.6, 5.2] | -0.7 [-5.2, 4.2] |
| v3b_nom_gt | lidar_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 24.9 -> 21.0 | -3.9 [-17.7, 8.0] | -2.6 [-10.3, 4.7] |
| v3b_nom_gt | lidar_sam | mid height (tertile 2) | 57 / 31 | 18.4 -> 13.5 | -4.9 [-13.1, 8.2] | -2.1 [-9.4, 6.2] |
| v3b_nom_gt | lidar_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 8.9 -> 10.1 | 1.2 [-3.2, 7.9] | 2.3 [-2.2, 7.0] |
| v3b_high_gt | lidar_sam | all | 172 / 57 | 17.1 -> 19.1 | 2.0 [-2.9, 7.7] | 2.6 [-2.3, 7.6] |
| v3b_high_gt | lidar_sam | plate | 98 / 30 | 11.5 -> 17.4 | 5.9 [1.4, 11.8] | 8.3 [3.9, 12.8] |
| v3b_high_gt | lidar_sam | bowl | 74 / 27 | 35.2 -> 21.5 | -13.7 [-20.4, 0.6] | -4.8 [-13.1, 4.2] |
| v3b_high_gt | lidar_sam | small (GT vol tertile 1) | 58 / 36 | 20.2 -> 19.8 | -0.4 [-12.8, 9.4] | 0.7 [-7.8, 9.6] |
| v3b_high_gt | lidar_sam | medium (tertile 2) | 57 / 40 | 13.2 -> 19.8 | 6.6 [-0.3, 12.4] | 2.9 [-2.5, 8.5] |
| v3b_high_gt | lidar_sam | large (tertile 3) | 57 / 42 | 17.2 -> 17.8 | 0.6 [-6.8, 9.0] | 4.3 [-1.7, 10.2] |
| v3b_high_gt | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 17.8 | 3.7 [-16.8, 10.9] | 0.0 [-16.8, 10.9] |
| v3b_high_gt | lidar_sam | thick (>= 15 mm) | 169 / 57 | 17.2 -> 19.2 | 2.0 [-3.1, 7.9] | 2.7 [-2.3, 7.7] |
| v3b_high_gt | lidar_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 24.9 -> 24.7 | -0.2 [-15.9, 12.3] | 1.6 [-6.7, 9.3] |
| v3b_high_gt | lidar_sam | mid height (tertile 2) | 57 / 31 | 18.4 -> 18.0 | -0.4 [-9.6, 7.7] | 0.4 [-6.7, 8.2] |
| v3b_high_gt | lidar_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 8.9 -> 15.3 | 6.5 [-0.7, 12.5] | 6.0 [0.7, 11.1] |
| v3b_nom_g36_gt | lidar_sam | all | 172 / 57 | 17.1 -> 17.4 | 0.3 [-4.0, 5.4] | -1.4 [-4.7, 1.9] |
| v3b_nom_g36_gt | lidar_sam | plate | 98 / 30 | 11.5 -> 10.0 | -1.5 [-4.3, 4.7] | 1.3 [-2.5, 5.5] |
| v3b_nom_g36_gt | lidar_sam | bowl | 74 / 27 | 35.2 -> 28.1 | -7.1 [-12.0, 4.1] | -5.0 [-10.5, -0.2] |
| v3b_nom_g36_gt | lidar_sam | small (GT vol tertile 1) | 58 / 36 | 20.2 -> 20.9 | 0.7 [-9.7, 9.4] | -3.3 [-10.2, 2.7] |
| v3b_nom_g36_gt | lidar_sam | medium (tertile 2) | 57 / 40 | 13.2 -> 13.6 | 0.4 [-6.3, 7.1] | -1.2 [-5.2, 3.3] |
| v3b_nom_g36_gt | lidar_sam | large (tertile 3) | 57 / 42 | 17.2 -> 18.2 | 1.0 [-6.7, 8.0] | 0.3 [-3.4, 3.7] |
| v3b_nom_g36_gt | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 9.2 | -4.8 [-10.0, -4.8] | -7.5 [-10.0, -4.8] |
| v3b_nom_g36_gt | lidar_sam | thick (>= 15 mm) | 169 / 57 | 17.2 -> 18.2 | 1.0 [-3.9, 5.7] | -1.3 [-4.6, 2.1] |
| v3b_nom_g36_gt | lidar_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 24.9 -> 25.3 | 0.4 [-10.4, 8.2] | -2.0 [-7.3, 2.5] |
| v3b_nom_g36_gt | lidar_sam | mid height (tertile 2) | 57 / 31 | 18.4 -> 19.7 | 1.4 [-6.4, 6.6] | -2.1 [-7.0, 2.7] |
| v3b_nom_g36_gt | lidar_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 8.9 -> 8.6 | -0.3 [-5.5, 5.3] | -0.1 [-5.0, 5.2] |
| lidclean_gt | lidar_sam | all | 172 / 57 | 17.1 -> 13.2 | -3.9 [-7.7, -0.0] | -4.0 [-7.0, -1.1] |
| lidclean_gt | lidar_sam | plate | 98 / 30 | 11.5 -> 8.0 | -3.5 [-5.7, 1.9] | -3.7 [-7.5, -0.1] |
| lidclean_gt | lidar_sam | bowl | 74 / 27 | 35.2 -> 26.0 | -9.2 [-14.9, 2.0] | -4.5 [-9.3, 0.4] |
| lidclean_gt | lidar_sam | small (GT vol tertile 1) | 58 / 36 | 20.2 -> 17.3 | -2.9 [-12.2, 2.1] | -5.4 [-11.3, 0.3] |
| lidclean_gt | lidar_sam | medium (tertile 2) | 57 / 40 | 13.2 -> 10.9 | -2.3 [-8.4, 1.7] | -3.6 [-7.8, 0.5] |
| lidclean_gt | lidar_sam | large (tertile 3) | 57 / 42 | 17.2 -> 12.1 | -5.1 [-12.2, 2.3] | -3.1 [-6.2, 0.2] |
| lidclean_gt | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 10.3 | -3.7 [-4.3, -2.4] | -3.5 [-4.3, -2.4] |
| lidclean_gt | lidar_sam | thick (>= 15 mm) | 169 / 57 | 17.2 -> 13.3 | -3.9 [-8.0, 0.2] | -4.0 [-7.1, -1.0] |
| lidclean_gt | lidar_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 24.9 -> 19.1 | -5.8 [-14.8, 2.0] | -4.6 [-8.9, -0.6] |
| lidclean_gt | lidar_sam | mid height (tertile 2) | 57 / 31 | 18.4 -> 15.3 | -3.1 [-8.7, 2.3] | -5.4 [-10.1, -0.7] |
| lidclean_gt | lidar_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 8.9 -> 8.0 | -0.9 [-5.9, 2.9] | -2.0 [-6.5, 2.1] |
| v3b_nom_gt | v3b_nom_sam | all | 172 / 57 | 19.1 -> 17.2 | -1.9 [-7.5, 1.2] | -0.8 [-3.5, 2.0] |
| v3b_nom_gt | v3b_nom_sam | plate | 98 / 30 | 15.6 -> 10.9 | -4.7 [-8.2, 0.4] | -2.0 [-6.1, 1.6] |
| v3b_nom_gt | v3b_nom_sam | bowl | 74 / 27 | 26.6 -> 24.5 | -2.1 [-5.6, 1.5] | 0.9 [-1.8, 5.6] |
| v3b_nom_gt | v3b_nom_sam | small (GT vol tertile 1) | 58 / 36 | 21.8 -> 18.9 | -2.9 [-8.6, -0.1] | -0.4 [-3.7, 3.7] |
| v3b_nom_gt | v3b_nom_sam | medium (tertile 2) | 57 / 40 | 17.8 -> 13.5 | -4.4 [-10.6, 2.3] | -1.9 [-5.4, 0.9] |
| v3b_nom_gt | v3b_nom_sam | large (tertile 3) | 57 / 42 | 16.2 -> 17.1 | 0.9 [-7.4, 3.7] | -0.1 [-3.1, 3.2] |
| v3b_nom_gt | v3b_nom_sam | thin (< 15 mm tall) | 3 / 3 | 11.2 -> 3.8 | -7.4 [-7.4, 0.1] | -3.0 [-7.4, 0.1] |
| v3b_nom_gt | v3b_nom_sam | thick (>= 15 mm) | 169 / 57 | 19.8 -> 17.5 | -2.2 [-7.7, 1.1] | -0.7 [-3.5, 2.1] |
| v3b_nom_gt | v3b_nom_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 24.3 -> 21.0 | -3.2 [-7.5, 1.3] | -0.1 [-3.1, 3.7] |
| v3b_nom_gt | v3b_nom_sam | mid height (tertile 2) | 57 / 31 | 17.8 -> 13.5 | -4.4 [-13.4, 0.2] | -0.7 [-4.4, 3.1] |
| v3b_nom_gt | v3b_nom_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 14.4 -> 10.1 | -4.3 [-9.8, 2.7] | -1.6 [-5.1, 1.9] |
| v3b_low_gt | v3b_low_sam | all | 172 / 57 | 17.6 -> 18.0 | 0.5 [-4.6, 2.3] | -1.6 [-3.6, -0.1] |
| v3b_low_gt | v3b_low_sam | plate | 98 / 30 | 12.0 -> 10.9 | -1.0 [-5.2, 1.2] | -2.0 [-5.1, 0.2] |
| v3b_low_gt | v3b_low_sam | bowl | 74 / 27 | 27.2 -> 25.8 | -1.4 [-6.2, 1.8] | -1.1 [-2.6, 0.4] |
| v3b_low_gt | v3b_low_sam | small (GT vol tertile 1) | 58 / 36 | 19.3 -> 20.3 | 1.0 [-5.9, 4.9] | -0.5 [-2.6, 1.2] |
| v3b_low_gt | v3b_low_sam | medium (tertile 2) | 57 / 40 | 18.7 -> 14.6 | -4.1 [-9.7, 1.7] | -3.5 [-7.0, -0.9] |
| v3b_low_gt | v3b_low_sam | large (tertile 3) | 57 / 42 | 13.5 -> 15.6 | 2.1 [-3.9, 5.4] | -0.8 [-3.0, 1.2] |
| v3b_low_gt | v3b_low_sam | thin (< 15 mm tall) | 3 / 3 | 8.9 -> 10.8 | 1.9 [-6.4, 1.9] | -1.1 [-6.4, 1.9] |
| v3b_low_gt | v3b_low_sam | thick (>= 15 mm) | 169 / 57 | 17.9 -> 18.3 | 0.4 [-4.9, 2.2] | -1.6 [-3.6, -0.1] |
| v3b_low_gt | v3b_low_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 24.4 -> 20.6 | -3.7 [-6.1, 1.9] | -1.3 [-2.8, 0.0] |
| v3b_low_gt | v3b_low_sam | mid height (tertile 2) | 57 / 31 | 18.8 -> 18.8 | -0.0 [-9.9, 7.0] | -1.9 [-5.5, 0.4] |
| v3b_low_gt | v3b_low_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 11.7 -> 9.3 | -2.5 [-5.7, 2.8] | -1.6 [-4.2, 0.8] |
| v3b_high_gt | v3b_high_sam | all | 172 / 57 | 20.0 -> 19.1 | -0.9 [-3.9, 2.3] | -0.5 [-2.7, 2.3] |
| v3b_high_gt | v3b_high_sam | plate | 98 / 30 | 18.4 -> 17.4 | -1.0 [-7.4, 3.0] | -1.4 [-4.2, 1.2] |
| v3b_high_gt | v3b_high_sam | bowl | 74 / 27 | 20.8 -> 21.5 | 0.7 [-3.7, 4.3] | 0.8 [-2.5, 6.2] |
| v3b_high_gt | v3b_high_sam | small (GT vol tertile 1) | 58 / 36 | 19.2 -> 19.8 | 0.6 [-4.1, 6.7] | 1.3 [-2.9, 6.3] |
| v3b_high_gt | v3b_high_sam | medium (tertile 2) | 57 / 40 | 21.1 -> 19.8 | -1.2 [-7.1, 1.3] | -2.5 [-5.8, 0.6] |
| v3b_high_gt | v3b_high_sam | large (tertile 3) | 57 / 42 | 18.4 -> 17.8 | -0.6 [-5.5, 3.4] | -0.2 [-3.4, 3.5] |
| v3b_high_gt | v3b_high_sam | thin (< 15 mm tall) | 3 / 3 | 7.6 -> 17.8 | 10.2 [-6.1, 17.4] | 4.4 [-6.1, 17.4] |
| v3b_high_gt | v3b_high_sam | thick (>= 15 mm) | 169 / 57 | 20.1 -> 19.2 | -0.9 [-4.1, 1.8] | -0.5 [-2.8, 2.2] |
| v3b_high_gt | v3b_high_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 22.1 -> 24.7 | 2.6 [-5.5, 9.4] | 1.9 [-2.2, 6.7] |
| v3b_high_gt | v3b_high_sam | mid height (tertile 2) | 57 / 31 | 19.9 -> 18.0 | -2.0 [-7.1, 1.0] | -1.4 [-4.5, 2.3] |
| v3b_high_gt | v3b_high_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 18.1 -> 15.3 | -2.7 [-6.0, 3.8] | -1.9 [-5.0, 0.9] |
| lidar_gt | lidar_sam | all | 172 / 57 | 17.1 -> 18.0 | 0.9 [-1.3, 3.8] | -0.6 [-2.9, 1.0] |
| lidar_gt | lidar_sam | plate | 98 / 30 | 11.5 -> 11.3 | -0.2 [-1.0, 2.5] | 1.5 [0.5, 2.7] |
| lidar_gt | lidar_sam | bowl | 74 / 27 | 35.2 -> 34.6 | -0.6 [-8.0, 3.5] | -3.5 [-8.2, -0.1] |
| lidar_gt | lidar_sam | small (GT vol tertile 1) | 58 / 36 | 20.2 -> 21.5 | 1.3 [-3.7, 7.1] | -1.8 [-5.7, 1.4] |
| lidar_gt | lidar_sam | medium (tertile 2) | 57 / 40 | 13.2 -> 15.5 | 2.3 [-1.0, 5.7] | 0.7 [-2.0, 3.1] |
| lidar_gt | lidar_sam | large (tertile 3) | 57 / 42 | 17.2 -> 15.5 | -1.7 [-5.8, 8.9] | -0.7 [-4.0, 1.9] |
| lidar_gt | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 12.2 | -1.8 [-2.8, -1.8] | -2.2 [-2.8, -1.8] |
| lidar_gt | lidar_sam | thick (>= 15 mm) | 169 / 57 | 17.2 -> 18.8 | 1.6 [-1.0, 4.1] | -0.6 [-2.9, 1.1] |
| lidar_gt | lidar_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 24.9 -> 23.5 | -1.4 [-8.7, 4.4] | -2.2 [-6.3, 0.8] |
| lidar_gt | lidar_sam | mid height (tertile 2) | 57 / 31 | 18.4 -> 19.2 | 0.8 [-1.8, 5.5] | -1.5 [-4.3, 1.1] |
| lidar_gt | lidar_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 8.9 -> 9.7 | 0.9 [-1.8, 4.2] | 1.8 [0.3, 3.6] |
| v3b_nom_sam | lidclean_sam | all | 172 / 57 | 13.0 -> 19.1 | 6.1 [1.1, 11.6] | 3.9 [0.1, 7.7] |
| v3b_nom_sam | lidclean_sam | plate | 98 / 30 | 8.8 -> 15.6 | 6.9 [1.7, 12.5] | 8.6 [4.4, 13.1] |
| v3b_nom_sam | lidclean_sam | bowl | 74 / 27 | 26.5 -> 26.6 | 0.1 [-9.4, 7.9] | -2.2 [-8.6, 3.6] |
| v3b_nom_sam | lidclean_sam | small (GT vol tertile 1) | 58 / 36 | 16.6 -> 21.8 | 5.2 [-2.2, 14.2] | 2.0 [-3.9, 7.4] |
| v3b_nom_sam | lidclean_sam | medium (tertile 2) | 57 / 40 | 11.1 -> 17.8 | 6.8 [0.3, 16.0] | 5.2 [0.4, 10.5] |
| v3b_nom_sam | lidclean_sam | large (tertile 3) | 57 / 42 | 11.6 -> 16.2 | 4.6 [-1.5, 14.4] | 4.7 [-1.2, 10.4] |
| v3b_nom_sam | lidclean_sam | thin (< 15 mm tall) | 3 / 3 | 11.1 -> 11.2 | 0.1 [-5.6, 2.6] | -0.9 [-5.6, 2.6] |
| v3b_nom_sam | lidclean_sam | thick (>= 15 mm) | 169 / 57 | 13.1 -> 19.8 | 6.7 [1.0, 12.1] | 4.0 [0.1, 7.9] |
| v3b_nom_sam | lidclean_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 18.7 -> 24.3 | 5.6 [-11.1, 15.4] | 1.9 [-5.6, 8.6] |
| v3b_nom_sam | lidclean_sam | mid height (tertile 2) | 57 / 31 | 15.5 -> 17.8 | 2.3 [-5.1, 19.0] | 3.9 [-1.5, 10.0] |
| v3b_nom_sam | lidclean_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 8.8 -> 14.4 | 5.6 [-0.1, 12.7] | 6.1 [2.3, 9.9] |
| v3b_low_sam | lidclean_sam | all | 172 / 57 | 13.0 -> 17.6 | 4.6 [-0.6, 10.7] | 3.8 [-0.3, 8.0] |
| v3b_low_sam | lidclean_sam | plate | 98 / 30 | 8.8 -> 12.0 | 3.2 [-1.5, 9.1] | 6.7 [2.7, 11.3] |
| v3b_low_sam | lidclean_sam | bowl | 74 / 27 | 26.5 -> 27.2 | 0.7 [-7.5, 8.9] | -0.1 [-7.7, 8.0] |
| v3b_low_sam | lidclean_sam | small (GT vol tertile 1) | 58 / 36 | 16.6 -> 19.3 | 2.7 [-5.0, 12.5] | 2.1 [-4.8, 9.1] |
| v3b_low_sam | lidclean_sam | medium (tertile 2) | 57 / 40 | 11.1 -> 18.7 | 7.6 [-1.4, 14.5] | 5.3 [1.0, 10.3] |
| v3b_low_sam | lidclean_sam | large (tertile 3) | 57 / 42 | 11.6 -> 13.5 | 1.9 [-2.7, 11.2] | 4.0 [-2.1, 10.2] |
| v3b_low_sam | lidclean_sam | thin (< 15 mm tall) | 3 / 3 | 11.1 -> 8.9 | -2.2 [-3.5, 0.8] | -1.8 [-3.5, 0.8] |
| v3b_low_sam | lidclean_sam | thick (>= 15 mm) | 169 / 57 | 13.1 -> 17.9 | 4.9 [-0.3, 11.2] | 3.9 [-0.3, 8.3] |
| v3b_low_sam | lidclean_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 18.7 -> 24.4 | 5.6 [-12.7, 16.0] | 2.2 [-6.1, 9.9] |
| v3b_low_sam | lidclean_sam | mid height (tertile 2) | 57 / 31 | 15.5 -> 18.8 | 3.3 [-5.4, 18.7] | 4.7 [-1.3, 11.4] |
| v3b_low_sam | lidclean_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 8.8 -> 11.7 | 2.9 [-3.2, 8.9] | 4.5 [1.4, 7.9] |
| v3b_high_sam | lidclean_sam | all | 172 / 57 | 13.0 -> 20.0 | 7.0 [2.2, 12.4] | 7.1 [2.5, 11.5] |
| v3b_high_sam | lidclean_sam | plate | 98 / 30 | 8.8 -> 18.4 | 9.6 [4.1, 17.1] | 13.0 [8.2, 18.0] |
| v3b_high_sam | lidclean_sam | bowl | 74 / 27 | 26.5 -> 20.8 | -5.7 [-13.8, 3.0] | -0.8 [-8.0, 6.0] |
| v3b_high_sam | lidclean_sam | small (GT vol tertile 1) | 58 / 36 | 16.6 -> 19.2 | 2.6 [-3.8, 9.3] | 4.7 [-1.7, 11.8] |
| v3b_high_sam | lidclean_sam | medium (tertile 2) | 57 / 40 | 11.1 -> 21.1 | 10.0 [4.9, 18.9] | 8.9 [3.3, 14.7] |
| v3b_high_sam | lidclean_sam | large (tertile 3) | 57 / 42 | 11.6 -> 18.4 | 6.8 [0.6, 16.2] | 7.7 [0.8, 14.3] |
| v3b_high_sam | lidclean_sam | thin (< 15 mm tall) | 3 / 3 | 11.1 -> 7.6 | -3.5 [-7.3, 7.9] | -1.0 [-7.3, 7.9] |
| v3b_high_sam | lidclean_sam | thick (>= 15 mm) | 169 / 57 | 13.1 -> 20.1 | 7.0 [2.2, 12.9] | 7.2 [2.6, 11.7] |
| v3b_high_sam | lidclean_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 18.7 -> 22.1 | 3.3 [-14.0, 15.8] | 4.2 [-4.6, 12.1] |
| v3b_high_sam | lidclean_sam | mid height (tertile 2) | 57 / 31 | 15.5 -> 19.9 | 4.4 [-3.4, 14.2] | 7.0 [1.2, 13.8] |
| v3b_high_sam | lidclean_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 8.8 -> 18.1 | 9.3 [1.6, 13.4] | 10.0 [5.6, 14.5] |
| lidar_sam | lidclean_sam | all | 172 / 57 | 13.0 -> 17.1 | 4.1 [-0.1, 7.9] | 4.0 [1.1, 6.9] |
| lidar_sam | lidclean_sam | plate | 98 / 30 | 8.8 -> 11.5 | 2.8 [-2.9, 5.2] | 3.3 [-0.3, 7.4] |
| lidar_sam | lidclean_sam | bowl | 74 / 27 | 26.5 -> 35.2 | 8.7 [-2.1, 13.9] | 4.8 [0.4, 9.1] |
| lidar_sam | lidclean_sam | small (GT vol tertile 1) | 58 / 36 | 16.6 -> 20.2 | 3.6 [-2.2, 11.9] | 5.2 [-0.1, 10.7] |
| lidar_sam | lidclean_sam | medium (tertile 2) | 57 / 40 | 11.1 -> 13.2 | 2.1 [-2.2, 8.4] | 3.5 [-0.6, 7.6] |
| lidar_sam | lidclean_sam | large (tertile 3) | 57 / 42 | 11.6 -> 17.2 | 5.6 [-2.9, 12.8] | 3.2 [-0.0, 6.3] |
| lidar_sam | lidclean_sam | thin (< 15 mm tall) | 3 / 3 | 11.1 -> 14.1 | 3.0 [3.0, 3.7] | 3.4 [3.0, 3.7] |
| lidar_sam | lidclean_sam | thick (>= 15 mm) | 169 / 57 | 13.1 -> 17.2 | 4.1 [-0.3, 8.2] | 4.0 [1.1, 6.9] |
| lidar_sam | lidclean_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 18.7 -> 24.9 | 6.2 [-1.5, 15.8] | 4.4 [0.4, 8.8] |
| lidar_sam | lidclean_sam | mid height (tertile 2) | 57 / 31 | 15.5 -> 18.4 | 2.9 [-2.4, 8.9] | 5.3 [0.3, 10.2] |
| lidar_sam | lidclean_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 8.8 -> 8.9 | 0.1 [-3.8, 4.9] | 2.1 [-1.4, 6.1] |
| v3b_nom_sam | v3_sam | all | 172 / 57 | 14.5 -> 19.1 | 4.6 [0.4, 9.0] | 4.4 [1.9, 7.0] |
| v3b_nom_sam | v3_sam | plate | 98 / 30 | 9.6 -> 15.6 | 6.0 [1.4, 10.8] | 7.1 [4.1, 10.4] |
| v3b_nom_sam | v3_sam | bowl | 74 / 27 | 21.0 -> 26.6 | 5.6 [-4.4, 11.4] | 0.9 [-3.3, 4.5] |
| v3b_nom_sam | v3_sam | small (GT vol tertile 1) | 58 / 36 | 17.3 -> 21.8 | 4.5 [-1.0, 11.5] | 3.5 [-0.1, 7.0] |
| v3b_nom_sam | v3_sam | medium (tertile 2) | 57 / 40 | 12.7 -> 17.8 | 5.1 [-0.7, 13.3] | 5.7 [2.0, 10.2] |
| v3b_nom_sam | v3_sam | large (tertile 3) | 57 / 42 | 15.3 -> 16.2 | 0.9 [-3.5, 9.6] | 4.0 [-0.6, 8.8] |
| v3b_nom_sam | v3_sam | thin (< 15 mm tall) | 3 / 3 | 20.3 -> 11.2 | -9.1 [-18.1, 11.1] | -3.7 [-18.1, 11.1] |
| v3b_nom_sam | v3_sam | thick (>= 15 mm) | 169 / 57 | 14.0 -> 19.8 | 5.8 [0.9, 9.6] | 4.6 [2.0, 7.2] |
| v3b_nom_sam | v3_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 20.5 -> 24.3 | 3.8 [-1.9, 10.4] | 4.8 [0.4, 8.8] |
| v3b_nom_sam | v3_sam | mid height (tertile 2) | 57 / 31 | 13.5 -> 17.8 | 4.3 [-2.0, 18.8] | 4.5 [-0.3, 9.6] |
| v3b_nom_sam | v3_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 9.6 -> 14.4 | 4.7 [0.2, 10.1] | 4.0 [0.5, 7.4] |
| v3b_low_sam | v3b_nom_sam | all | 172 / 57 | 19.1 -> 17.6 | -1.5 [-5.1, 1.9] | -0.2 [-2.4, 2.4] |
| v3b_low_sam | v3b_nom_sam | plate | 98 / 30 | 15.6 -> 12.0 | -3.6 [-7.6, 1.0] | -1.8 [-4.7, 0.2] |
| v3b_low_sam | v3b_nom_sam | bowl | 74 / 27 | 26.6 -> 27.2 | 0.6 [-2.5, 5.1] | 2.1 [-1.0, 7.0] |
| v3b_low_sam | v3b_nom_sam | small (GT vol tertile 1) | 58 / 36 | 21.8 -> 19.3 | -2.5 [-7.5, 2.7] | 0.1 [-3.4, 4.4] |
| v3b_low_sam | v3b_nom_sam | medium (tertile 2) | 57 / 40 | 17.8 -> 18.7 | 0.9 [-5.6, 5.1] | 0.1 [-2.0, 2.2] |
| v3b_low_sam | v3b_nom_sam | large (tertile 3) | 57 / 42 | 16.2 -> 13.5 | -2.7 [-8.4, 1.3] | -0.7 [-3.3, 2.2] |
| v3b_low_sam | v3b_nom_sam | thin (< 15 mm tall) | 3 / 3 | 11.2 -> 8.9 | -2.3 [-5.5, 6.4] | -0.9 [-5.5, 6.4] |
| v3b_low_sam | v3b_nom_sam | thick (>= 15 mm) | 169 / 57 | 19.8 -> 17.9 | -1.8 [-5.1, 2.0] | -0.2 [-2.4, 2.4] |
| v3b_low_sam | v3b_nom_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 24.3 -> 24.4 | 0.1 [-5.8, 3.6] | 0.2 [-3.3, 4.7] |
| v3b_low_sam | v3b_nom_sam | mid height (tertile 2) | 57 / 31 | 17.8 -> 18.8 | 1.0 [-5.3, 4.5] | 0.8 [-1.4, 3.3] |
| v3b_low_sam | v3b_nom_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 14.4 -> 11.7 | -2.6 [-8.6, 2.4] | -1.5 [-4.6, 0.9] |
| v3b_high_sam | v3b_nom_sam | all | 172 / 57 | 19.1 -> 20.0 | 0.9 [-3.8, 5.3] | 3.1 [0.3, 6.1] |
| v3b_high_sam | v3b_nom_sam | plate | 98 / 30 | 15.6 -> 18.4 | 2.8 [-2.1, 8.9] | 4.4 [0.4, 8.5] |
| v3b_high_sam | v3b_nom_sam | bowl | 74 / 27 | 26.6 -> 20.8 | -5.8 [-11.0, 3.9] | 1.4 [-2.2, 5.4] |
| v3b_high_sam | v3b_nom_sam | small (GT vol tertile 1) | 58 / 36 | 21.8 -> 19.2 | -2.5 [-10.8, 4.4] | 2.7 [-2.8, 9.1] |
| v3b_high_sam | v3b_nom_sam | medium (tertile 2) | 57 / 40 | 17.8 -> 21.1 | 3.2 [-2.2, 10.7] | 3.7 [0.4, 7.1] |
| v3b_high_sam | v3b_nom_sam | large (tertile 3) | 57 / 42 | 16.2 -> 18.4 | 2.2 [-4.3, 7.5] | 2.9 [-0.2, 6.1] |
| v3b_high_sam | v3b_nom_sam | thin (< 15 mm tall) | 3 / 3 | 11.2 -> 7.6 | -3.7 [-9.8, 13.4] | -0.0 [-9.8, 13.4] |
| v3b_high_sam | v3b_nom_sam | thick (>= 15 mm) | 169 / 57 | 19.8 -> 20.1 | 0.3 [-4.1, 5.4] | 3.2 [0.3, 6.1] |
| v3b_high_sam | v3b_nom_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 24.3 -> 22.1 | -2.2 [-9.2, 9.1] | 2.3 [-2.6, 7.4] |
| v3b_high_sam | v3b_nom_sam | mid height (tertile 2) | 57 / 31 | 17.8 -> 19.9 | 2.1 [-11.0, 8.8] | 3.1 [-1.4, 8.1] |
| v3b_high_sam | v3b_nom_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 14.4 -> 18.1 | 3.7 [-3.2, 7.4] | 3.9 [0.5, 7.4] |
| v3b_nom_gt | lidar_gt | all | 172 / 57 | 18.0 -> 17.2 | -0.8 [-8.1, 4.1] | -0.2 [-4.4, 4.2] |
| v3b_nom_gt | lidar_gt | plate | 98 / 30 | 11.3 -> 10.9 | -0.3 [-3.6, 5.4] | 1.7 [-2.0, 5.7] |
| v3b_nom_gt | lidar_gt | bowl | 74 / 27 | 34.6 -> 24.5 | -10.1 [-17.6, 3.6] | -2.6 [-10.9, 6.4] |
| v3b_nom_gt | lidar_gt | small (GT vol tertile 1) | 58 / 36 | 21.5 -> 18.9 | -2.7 [-16.9, 7.6] | -1.7 [-9.9, 6.3] |
| v3b_nom_gt | lidar_gt | medium (tertile 2) | 57 / 40 | 15.5 -> 13.5 | -2.1 [-8.2, 6.0] | -0.9 [-5.3, 3.8] |
| v3b_nom_gt | lidar_gt | large (tertile 3) | 57 / 42 | 15.5 -> 17.1 | 1.6 [-14.4, 8.4] | 2.1 [-3.9, 8.0] |
| v3b_nom_gt | lidar_gt | thin (< 15 mm tall) | 3 / 3 | 12.2 -> 3.8 | -8.4 [-8.4, -0.6] | -5.1 [-8.4, -0.6] |
| v3b_nom_gt | lidar_gt | thick (>= 15 mm) | 169 / 57 | 18.8 -> 17.5 | -1.2 [-8.3, 4.1] | -0.1 [-4.4, 4.4] |
| v3b_nom_gt | lidar_gt | flat (height tertile 1, <= 34 mm) | 58 / 35 | 23.5 -> 21.0 | -2.5 [-16.9, 7.3] | -0.5 [-8.1, 7.2] |
| v3b_nom_gt | lidar_gt | mid height (tertile 2) | 57 / 31 | 19.2 -> 13.5 | -5.7 [-15.4, 7.2] | -0.6 [-7.2, 6.6] |
| v3b_nom_gt | lidar_gt | tall (height tertile 3, > 41 mm) | 57 / 34 | 9.7 -> 10.1 | 0.4 [-4.3, 6.8] | 0.6 [-3.9, 4.9] |
| v3b_high_gt | lidar_gt | all | 172 / 57 | 18.0 -> 19.1 | 1.1 [-4.4, 6.9] | 3.3 [-1.4, 7.9] |
| v3b_high_gt | lidar_gt | plate | 98 / 30 | 11.3 -> 17.4 | 6.1 [0.6, 10.8] | 6.7 [2.4, 11.1] |
| v3b_high_gt | lidar_gt | bowl | 74 / 27 | 34.6 -> 21.5 | -13.1 [-17.9, 1.1] | -1.3 [-9.7, 7.7] |
| v3b_high_gt | lidar_gt | small (GT vol tertile 1) | 58 / 36 | 21.5 -> 19.8 | -1.7 [-15.3, 9.1] | 2.6 [-5.0, 10.4] |
| v3b_high_gt | lidar_gt | medium (tertile 2) | 57 / 40 | 15.5 -> 19.8 | 4.3 [-2.7, 10.2] | 2.2 [-2.9, 7.3] |
| v3b_high_gt | lidar_gt | large (tertile 3) | 57 / 42 | 15.5 -> 17.8 | 2.3 [-11.4, 9.9] | 5.0 [-1.6, 11.9] |
| v3b_high_gt | lidar_gt | thin (< 15 mm tall) | 3 / 3 | 12.2 -> 17.8 | 5.5 [-14.7, 12.7] | 2.3 [-14.7, 12.7] |
| v3b_high_gt | lidar_gt | thick (>= 15 mm) | 169 / 57 | 18.8 -> 19.2 | 0.4 [-4.8, 6.7] | 3.3 [-1.4, 8.0] |
| v3b_high_gt | lidar_gt | flat (height tertile 1, <= 34 mm) | 58 / 35 | 23.5 -> 24.7 | 1.2 [-15.2, 11.9] | 3.8 [-4.3, 11.8] |
| v3b_high_gt | lidar_gt | mid height (tertile 2) | 57 / 31 | 19.2 -> 18.0 | -1.2 [-11.6, 6.7] | 1.8 [-4.7, 8.6] |
| v3b_high_gt | lidar_gt | tall (height tertile 3, > 41 mm) | 57 / 34 | 9.7 -> 15.3 | 5.6 [-1.5, 11.8] | 4.2 [-1.1, 9.0] |
| v3b_low_gt | lidar_gt | all | 172 / 57 | 18.0 -> 18.0 | 0.0 [-5.7, 4.1] | -1.2 [-5.1, 3.0] |
| v3b_low_gt | lidar_gt | plate | 98 / 30 | 11.3 -> 10.9 | -0.3 [-4.3, 3.8] | -0.1 [-3.5, 3.8] |
| v3b_low_gt | lidar_gt | bowl | 74 / 27 | 34.6 -> 25.8 | -8.8 [-15.1, 3.9] | -2.5 [-10.4, 6.1] |
| v3b_low_gt | lidar_gt | small (GT vol tertile 1) | 58 / 36 | 21.5 -> 20.3 | -1.3 [-14.9, 8.1] | -1.8 [-9.7, 6.1] |
| v3b_low_gt | lidar_gt | medium (tertile 2) | 57 / 40 | 15.5 -> 14.6 | -0.9 [-7.3, 4.3] | -2.4 [-6.3, 1.8] |
| v3b_low_gt | lidar_gt | large (tertile 3) | 57 / 42 | 15.5 -> 15.6 | 0.1 [-14.3, 6.2] | 0.7 [-4.9, 6.1] |
| v3b_low_gt | lidar_gt | thin (< 15 mm tall) | 3 / 3 | 12.2 -> 10.8 | -1.4 [-11.1, 1.9] | -4.1 [-11.1, 1.9] |
| v3b_low_gt | lidar_gt | thick (>= 15 mm) | 169 / 57 | 18.8 -> 18.3 | -0.4 [-5.9, 4.2] | -1.1 [-5.1, 3.2] |
| v3b_low_gt | lidar_gt | flat (height tertile 1, <= 34 mm) | 58 / 35 | 23.5 -> 20.6 | -2.9 [-16.3, 7.1] | -1.5 [-9.3, 6.3] |
| v3b_low_gt | lidar_gt | mid height (tertile 2) | 57 / 31 | 19.2 -> 18.8 | -0.4 [-10.3, 10.0] | -1.1 [-7.5, 5.7] |
| v3b_low_gt | lidar_gt | tall (height tertile 3, > 41 mm) | 57 / 34 | 9.7 -> 9.3 | -0.5 [-4.6, 4.9] | -0.9 [-4.5, 2.4] |