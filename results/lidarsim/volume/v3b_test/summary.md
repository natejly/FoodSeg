split=test (DEV = scene number % 4 in 0,1), 28 scenes common to all arms; GT-volume tertile cuts 30.2 / 51.9 mL; thin = vertical extent < 15 mm. APE %, median [95 % scene-clustered bootstrap CI].

| arm | n items / scenes | strict item median APE | per-name median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|---|
| lidar_sam | 79 / 28 | 16.9 [11.4, 23.1] | 17.2 [11.7, 26.5] | 13.5 [6.7, 22.3] | 11.6 [6.5, 28.3] | 11.6 [5.3, 28.3] | 0.0 |
| v3_sam | 79 / 28 | 13.9 [8.2, 17.9] | 13.9 [8.1, 19.1] | 5.9 [-0.3, 16.8] | 15.6 [9.6, 20.3] | 10.4 [-1.3, 18.1] | 0.0 |
| v3b_low_sam | 79 / 28 | 16.1 [8.9, 25.2] | 15.9 [9.2, 24.6] | 10.2 [3.0, 18.3] | 12.1 [5.0, 24.5] | 6.5 [2.7, 22.0] | 0.0 |
| v3b_nom_sam | 79 / 28 | 16.2 [12.3, 23.1] | 17.8 [11.6, 24.2] | 11.2 [3.3, 17.8] | 14.5 [8.3, 22.9] | 9.8 [4.2, 19.5] | 0.0 |
| v3b_high_sam | 79 / 28 | 18.4 [13.0, 21.6] | 18.4 [13.8, 22.5] | 14.0 [7.7, 20.2] | 13.3 [7.4, 27.8] | 11.4 [5.2, 24.7] | 0.0 |
| v3b_nom_g36_sam | 79 / 28 | 16.7 [10.6, 22.8] | 17.2 [10.0, 25.4] | 10.9 [1.4, 21.4] | 14.4 [8.4, 26.1] | 12.1 [2.9, 26.1] | 0.0 |
| lidclean_sam | 79 / 28 | 13.6 [10.9, 17.9] | 13.6 [9.7, 18.9] | 8.3 [-4.5, 16.8] | 9.8 [7.5, 23.4] | 2.2 [-5.9, 23.4] | 0.0 |
| lidar_gt | 79 / 28 | 15.4 [10.4, 26.0] | 15.5 [10.4, 29.7] | 13.9 [6.0, 23.1] | 11.6 [8.0, 25.8] | 11.6 [6.7, 25.8] | 0.0 |
| v3_gt | 79 / 28 | 12.3 [7.4, 18.7] | 12.3 [7.8, 19.8] | 6.0 [-1.6, 16.1] | 15.2 [6.5, 23.1] | 6.3 [-1.8, 19.9] | 0.0 |
| v3b_low_gt | 79 / 28 | 17.8 [8.3, 23.3] | 17.8 [8.3, 23.8] | 6.0 [1.0, 18.5] | 13.5 [6.1, 26.3] | 6.1 [1.0, 24.8] | 0.0 |
| v3b_nom_gt | 79 / 28 | 17.4 [8.8, 22.6] | 17.8 [8.8, 23.5] | 8.6 [3.8, 18.8] | 12.0 [8.7, 22.8] | 9.6 [3.1, 19.8] | 0.0 |
| v3b_high_gt | 79 / 28 | 17.8 [12.8, 22.0] | 19.2 [13.6, 24.9] | 14.1 [8.9, 19.8] | 13.7 [7.9, 23.4] | 12.9 [6.5, 21.6] | 0.0 |
| v3b_nom_g36_gt | 79 / 28 | 19.0 [10.8, 25.8] | 18.4 [9.3, 25.8] | 14.0 [3.0, 24.7] | 21.4 [7.3, 30.4] | 11.3 [4.1, 30.4] | 0.0 |
| lidclean_gt | 79 / 28 | 13.2 [8.9, 19.3] | 13.1 [8.0, 20.5] | 9.1 [-0.4, 18.6] | 9.2 [6.6, 26.5] | 8.0 [-1.9, 26.5] | 0.0 |

Paired differences (A - B; negative = A better), strict item APE, same (scene, GT item) rows:

| A | B | split | n items / scenes | median B -> A | delta of medians | mean per-item delta |
|---|---|---|---|---|---|---|
| v3_sam | lidar_sam | all | 79 / 28 | 16.9 -> 13.9 | -3.0 [-10.4, 4.2] | -5.1 [-9.7, -0.8] |
| v3_sam | lidar_sam | plate | 48 / 15 | 8.9 -> 8.2 | -0.8 [-5.9, 6.8] | -1.6 [-5.2, 2.4] |
| v3_sam | lidar_sam | bowl | 31 / 13 | 37.0 -> 20.3 | -16.7 [-27.1, 0.4] | -10.4 [-18.5, -2.0] |
| v3_sam | lidar_sam | small (GT vol tertile 1) | 27 / 16 | 17.9 -> 15.2 | -2.7 [-19.9, 10.0] | -6.6 [-17.0, 2.3] |
| v3_sam | lidar_sam | medium (tertile 2) | 26 / 20 | 13.1 -> 12.6 | -0.5 [-10.7, 5.6] | -4.3 [-10.2, 0.6] |
| v3_sam | lidar_sam | large (tertile 3) | 26 / 20 | 13.2 -> 15.4 | 2.2 [-13.4, 5.6] | -4.2 [-12.2, 3.4] |
| v3_sam | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 20.3 | 6.3 [-13.9, 8.9] | -0.6 [-13.9, 8.9] |
| v3_sam | lidar_sam | thick (>= 15 mm) | 76 / 28 | 17.0 -> 13.7 | -3.3 [-11.5, 5.3] | -5.2 [-10.0, -0.7] |
| v3_sam | lidar_sam | flat (height tertile 1, <= 31 mm) | 27 / 18 | 22.3 -> 18.9 | -3.4 [-21.4, 2.3] | -9.4 [-17.1, -2.8] |
| v3_sam | lidar_sam | mid height (tertile 2) | 26 / 17 | 11.3 -> 16.2 | 4.9 [-16.3, 17.8] | -2.2 [-12.9, 7.7] |
| v3_sam | lidar_sam | tall (height tertile 3, > 43 mm) | 26 / 17 | 7.8 -> 8.1 | 0.3 [-7.0, 3.2] | -3.4 [-7.3, 0.0] |
| v3b_low_sam | lidar_sam | all | 79 / 28 | 16.9 -> 16.1 | -0.7 [-8.5, 6.6] | -2.5 [-8.2, 2.9] |
| v3b_low_sam | lidar_sam | plate | 48 / 15 | 8.9 -> 10.7 | 1.8 [-1.9, 8.6] | 3.4 [-0.7, 9.0] |
| v3b_low_sam | lidar_sam | bowl | 31 / 13 | 37.0 -> 26.1 | -11.0 [-28.3, 2.9] | -11.8 [-21.0, -2.8] |
| v3b_low_sam | lidar_sam | small (GT vol tertile 1) | 27 / 16 | 17.9 -> 18.4 | 0.5 [-14.7, 13.6] | -2.9 [-15.8, 8.6] |
| v3b_low_sam | lidar_sam | medium (tertile 2) | 26 / 20 | 13.1 -> 16.1 | 3.0 [-9.4, 13.1] | -1.7 [-7.3, 4.1] |
| v3b_low_sam | lidar_sam | large (tertile 3) | 26 / 20 | 13.2 -> 10.7 | -2.5 [-16.6, 4.8] | -3.0 [-10.9, 4.4] |
| v3b_low_sam | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 8.9 | -5.2 [-6.5, -2.8] | -5.2 [-6.5, -2.8] |
| v3b_low_sam | lidar_sam | thick (>= 15 mm) | 76 / 28 | 17.0 -> 16.5 | -0.5 [-8.7, 8.6] | -2.4 [-8.2, 3.4] |
| v3b_low_sam | lidar_sam | flat (height tertile 1, <= 31 mm) | 27 / 18 | 22.3 -> 19.8 | -2.5 [-17.0, 4.6] | -7.0 [-14.2, -0.3] |
| v3b_low_sam | lidar_sam | mid height (tertile 2) | 26 / 17 | 11.3 -> 15.8 | 4.4 [-16.9, 26.0] | 0.6 [-12.8, 14.3] |
| v3b_low_sam | lidar_sam | tall (height tertile 3, > 43 mm) | 26 / 17 | 7.8 -> 7.9 | 0.1 [-5.4, 5.8] | -1.1 [-6.6, 3.9] |
| v3b_nom_sam | lidar_sam | all | 79 / 28 | 16.9 -> 16.2 | -0.7 [-6.8, 7.7] | -1.7 [-7.4, 3.4] |
| v3b_nom_sam | lidar_sam | plate | 48 / 15 | 8.9 -> 13.1 | 4.2 [0.4, 10.3] | 4.2 [0.4, 9.0] |
| v3b_nom_sam | lidar_sam | bowl | 31 / 13 | 37.0 -> 24.2 | -12.8 [-29.5, 1.5] | -10.9 [-20.4, -1.8] |
| v3b_nom_sam | lidar_sam | small (GT vol tertile 1) | 27 / 16 | 17.9 -> 21.0 | 3.1 [-11.7, 13.4] | -2.6 [-14.4, 7.8] |
| v3b_nom_sam | lidar_sam | medium (tertile 2) | 26 / 20 | 13.1 -> 13.4 | 0.2 [-7.0, 9.9] | -1.9 [-7.8, 4.0] |
| v3b_nom_sam | lidar_sam | large (tertile 3) | 26 / 20 | 13.2 -> 11.9 | -1.3 [-14.8, 10.3] | -0.7 [-8.7, 6.8] |
| v3b_nom_sam | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 11.2 | -2.8 [-9.2, -0.9] | -4.3 [-9.2, -0.9] |
| v3b_nom_sam | lidar_sam | thick (>= 15 mm) | 76 / 28 | 17.0 -> 17.3 | 0.2 [-7.0, 9.1] | -1.6 [-7.4, 3.8] |
| v3b_nom_sam | lidar_sam | flat (height tertile 1, <= 31 mm) | 27 / 18 | 22.3 -> 21.3 | -1.0 [-17.7, 4.2] | -6.3 [-13.2, -0.0] |
| v3b_nom_sam | lidar_sam | mid height (tertile 2) | 26 / 17 | 11.3 -> 13.8 | 2.4 [-18.0, 25.2] | 1.2 [-12.0, 14.0] |
| v3b_nom_sam | lidar_sam | tall (height tertile 3, > 43 mm) | 26 / 17 | 7.8 -> 11.0 | 3.2 [-2.6, 7.1] | 0.1 [-5.3, 5.3] |
| v3b_high_sam | lidar_sam | all | 79 / 28 | 16.9 -> 18.4 | 1.5 [-5.2, 7.7] | 2.2 [-4.3, 8.2] |
| v3b_high_sam | lidar_sam | plate | 48 / 15 | 8.9 -> 16.9 | 8.0 [0.9, 13.7] | 8.1 [2.1, 14.2] |
| v3b_high_sam | lidar_sam | bowl | 31 / 13 | 37.0 -> 20.2 | -16.8 [-30.2, -1.4] | -6.7 [-17.6, 3.4] |
| v3b_high_sam | lidar_sam | small (GT vol tertile 1) | 27 / 16 | 17.9 -> 18.3 | 0.4 [-13.0, 10.1] | 0.1 [-10.5, 10.1] |
| v3b_high_sam | lidar_sam | medium (tertile 2) | 26 / 20 | 13.1 -> 20.8 | 7.7 [-4.4, 15.3] | 4.9 [-2.7, 11.7] |
| v3b_high_sam | lidar_sam | large (tertile 3) | 26 / 20 | 13.2 -> 14.1 | 0.9 [-13.7, 8.1] | 1.8 [-7.7, 10.8] |
| v3b_high_sam | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 7.6 | -6.5 [-10.7, 4.2] | -4.3 [-10.7, 4.2] |
| v3b_high_sam | lidar_sam | thick (>= 15 mm) | 76 / 28 | 17.0 -> 19.2 | 2.2 [-5.8, 9.5] | 2.5 [-4.3, 8.7] |
| v3b_high_sam | lidar_sam | flat (height tertile 1, <= 31 mm) | 27 / 18 | 22.3 -> 21.1 | -1.3 [-21.9, 9.2] | -0.7 [-11.3, 8.1] |
| v3b_high_sam | lidar_sam | mid height (tertile 2) | 26 / 17 | 11.3 -> 19.1 | 7.7 [-13.5, 15.0] | 3.0 [-8.3, 14.3] |
| v3b_high_sam | lidar_sam | tall (height tertile 3, > 43 mm) | 26 / 17 | 7.8 -> 13.5 | 5.7 [-4.7, 13.3] | 4.5 [-1.7, 11.0] |
| v3b_nom_g36_sam | lidar_sam | all | 79 / 28 | 16.9 -> 16.7 | -0.2 [-6.5, 7.7] | -2.4 [-6.9, 1.5] |
| v3b_nom_g36_sam | lidar_sam | plate | 48 / 15 | 8.9 -> 13.0 | 4.0 [-2.6, 8.4] | 0.8 [-1.8, 3.4] |
| v3b_nom_g36_sam | lidar_sam | bowl | 31 / 13 | 37.0 -> 29.3 | -7.7 [-20.6, 7.7] | -7.4 [-15.5, 1.3] |
| v3b_nom_g36_sam | lidar_sam | small (GT vol tertile 1) | 27 / 16 | 17.9 -> 18.7 | 0.8 [-14.2, 13.9] | -2.5 [-13.1, 6.8] |
| v3b_nom_g36_sam | lidar_sam | medium (tertile 2) | 26 / 20 | 13.1 -> 14.7 | 1.6 [-5.7, 9.9] | -1.4 [-4.7, 2.6] |
| v3b_nom_g36_sam | lidar_sam | large (tertile 3) | 26 / 20 | 13.2 -> 16.6 | 3.4 [-11.4, 9.3] | -3.3 [-8.8, 1.7] |
| v3b_nom_g36_sam | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 1.5 | -12.6 [-13.8, -7.3] | -10.5 [-13.8, -7.3] |
| v3b_nom_g36_sam | lidar_sam | thick (>= 15 mm) | 76 / 28 | 17.0 -> 17.1 | 0.1 [-6.6, 8.5] | -2.1 [-6.8, 2.0] |
| v3b_nom_g36_sam | lidar_sam | flat (height tertile 1, <= 31 mm) | 27 / 18 | 22.3 -> 28.9 | 6.5 [-10.9, 14.9] | -1.5 [-7.3, 4.8] |
| v3b_nom_g36_sam | lidar_sam | mid height (tertile 2) | 26 / 17 | 11.3 -> 15.9 | 4.6 [-13.8, 14.8] | -3.6 [-12.9, 4.6] |
| v3b_nom_g36_sam | lidar_sam | tall (height tertile 3, > 43 mm) | 26 / 17 | 7.8 -> 8.9 | 1.1 [-8.4, 6.3] | -2.2 [-8.0, 3.1] |
| lidclean_sam | lidar_sam | all | 79 / 28 | 16.9 -> 13.6 | -3.3 [-8.9, 2.3] | -3.3 [-7.4, 0.3] |
| lidclean_sam | lidar_sam | plate | 48 / 15 | 8.9 -> 10.9 | 2.0 [-4.9, 6.4] | -1.6 [-5.5, 1.8] |
| lidclean_sam | lidar_sam | bowl | 31 / 13 | 37.0 -> 27.0 | -10.0 [-20.1, 4.8] | -6.0 [-13.7, 1.6] |
| lidclean_sam | lidar_sam | small (GT vol tertile 1) | 27 / 16 | 17.9 -> 16.3 | -1.6 [-13.0, 6.2] | -4.4 [-11.4, 2.3] |
| lidclean_sam | lidar_sam | medium (tertile 2) | 26 / 20 | 13.1 -> 12.6 | -0.5 [-12.0, 5.2] | -3.2 [-10.1, 1.9] |
| lidclean_sam | lidar_sam | large (tertile 3) | 26 / 20 | 13.2 -> 10.6 | -2.5 [-14.6, 4.9] | -2.4 [-7.5, 2.6] |
| lidclean_sam | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 11.1 | -3.0 [-3.7, -3.0] | -3.4 [-3.7, -3.0] |
| lidclean_sam | lidar_sam | thick (>= 15 mm) | 76 / 28 | 17.0 -> 13.8 | -3.3 [-9.5, 4.2] | -3.3 [-7.5, 0.5] |
| lidclean_sam | lidar_sam | flat (height tertile 1, <= 31 mm) | 27 / 18 | 22.3 -> 18.8 | -3.6 [-13.3, 1.8] | -5.3 [-11.3, 0.2] |
| lidclean_sam | lidar_sam | mid height (tertile 2) | 26 / 17 | 11.3 -> 15.2 | 3.8 [-8.1, 11.0] | -0.3 [-7.7, 6.5] |
| lidclean_sam | lidar_sam | tall (height tertile 3, > 43 mm) | 26 / 17 | 7.8 -> 8.2 | 0.4 [-5.9, 5.7] | -4.3 [-10.2, 0.1] |
| lidar_gt | lidar_sam | all | 79 / 28 | 16.9 -> 15.4 | -1.5 [-3.1, 3.7] | -0.6 [-2.7, 1.1] |
| lidar_gt | lidar_sam | plate | 48 / 15 | 8.9 -> 9.2 | 0.3 [-2.5, 2.8] | 1.1 [-0.1, 2.5] |
| lidar_gt | lidar_sam | bowl | 31 / 13 | 37.0 -> 36.6 | -0.4 [-8.6, 7.5] | -3.4 [-7.4, 0.2] |
| lidar_gt | lidar_sam | small (GT vol tertile 1) | 27 / 16 | 17.9 -> 20.8 | 2.9 [-2.1, 9.8] | 0.2 [-1.5, 2.2] |
| lidar_gt | lidar_sam | medium (tertile 2) | 26 / 20 | 13.1 -> 14.7 | 1.5 [-3.1, 4.6] | 0.6 [-1.3, 2.3] |
| lidar_gt | lidar_sam | large (tertile 3) | 26 / 20 | 13.2 -> 12.8 | -0.4 [-12.2, 9.7] | -2.7 [-9.3, 2.7] |
| lidar_gt | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 12.2 | -1.8 [-2.8, -1.8] | -2.2 [-2.8, -1.8] |
| lidar_gt | lidar_sam | thick (>= 15 mm) | 76 / 28 | 17.0 -> 15.5 | -1.5 [-3.3, 4.7] | -0.6 [-2.8, 1.2] |
| lidar_gt | lidar_sam | flat (height tertile 1, <= 31 mm) | 27 / 18 | 22.3 -> 22.6 | 0.3 [-5.8, 4.4] | -1.2 [-4.7, 1.5] |
| lidar_gt | lidar_sam | mid height (tertile 2) | 26 / 17 | 11.3 -> 12.5 | 1.1 [-7.6, 7.9] | -2.7 [-6.7, 0.1] |
| lidar_gt | lidar_sam | tall (height tertile 3, > 43 mm) | 26 / 17 | 7.8 -> 9.0 | 1.2 [-3.4, 4.6] | 2.0 [0.1, 4.5] |
| v3_gt | lidar_sam | all | 79 / 28 | 16.9 -> 12.3 | -4.6 [-10.2, 3.4] | -4.9 [-9.3, -1.0] |
| v3_gt | lidar_sam | plate | 48 / 15 | 8.9 -> 7.3 | -1.6 [-5.7, 4.2] | -1.5 [-4.7, 1.9] |
| v3_gt | lidar_sam | bowl | 31 / 13 | 37.0 -> 19.9 | -17.1 [-26.6, 0.6] | -10.1 [-18.0, -2.3] |
| v3_gt | lidar_sam | small (GT vol tertile 1) | 27 / 16 | 17.9 -> 15.1 | -2.8 [-16.9, 8.3] | -6.6 [-15.4, 1.2] |
| v3_gt | lidar_sam | medium (tertile 2) | 26 / 20 | 13.1 -> 10.9 | -2.2 [-11.6, 3.8] | -4.5 [-10.0, 0.4] |
| v3_gt | lidar_sam | large (tertile 3) | 26 / 20 | 13.2 -> 10.8 | -2.4 [-12.5, 5.7] | -3.6 [-11.7, 3.8] |
| v3_gt | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 19.8 | 5.8 [-13.1, 8.1] | -0.2 [-13.1, 8.1] |
| v3_gt | lidar_sam | thick (>= 15 mm) | 76 / 28 | 17.0 -> 12.0 | -5.0 [-11.2, 3.9] | -5.1 [-9.6, -0.9] |
| v3_gt | lidar_sam | flat (height tertile 1, <= 31 mm) | 27 / 18 | 22.3 -> 18.1 | -4.2 [-22.1, 1.8] | -9.8 [-17.6, -3.2] |
| v3_gt | lidar_sam | mid height (tertile 2) | 26 / 17 | 11.3 -> 15.0 | 3.7 [-14.4, 16.4] | -1.9 [-11.9, 7.1] |
| v3_gt | lidar_sam | tall (height tertile 3, > 43 mm) | 26 / 17 | 7.8 -> 7.2 | -0.6 [-6.1, 2.1] | -2.8 [-6.4, 1.2] |
| v3b_low_gt | lidar_sam | all | 79 / 28 | 16.9 -> 17.8 | 0.9 [-6.5, 7.2] | -2.5 [-8.2, 3.0] |
| v3b_low_gt | lidar_sam | plate | 48 / 15 | 8.9 -> 11.0 | 2.1 [-3.5, 8.7] | 3.5 [-1.2, 9.5] |
| v3b_low_gt | lidar_sam | bowl | 31 / 13 | 37.0 -> 23.7 | -13.3 [-25.7, 0.9] | -11.9 [-20.9, -3.2] |
| v3b_low_gt | lidar_sam | small (GT vol tertile 1) | 27 / 16 | 17.9 -> 20.8 | 2.9 [-11.2, 13.6] | -2.1 [-14.4, 9.1] |
| v3b_low_gt | lidar_sam | medium (tertile 2) | 26 / 20 | 13.1 -> 11.3 | -1.8 [-10.6, 7.1] | -3.6 [-8.5, 1.5] |
| v3b_low_gt | lidar_sam | large (tertile 3) | 26 / 20 | 13.2 -> 13.6 | 0.4 [-14.1, 10.8] | -1.8 [-10.0, 5.4] |
| v3b_low_gt | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 10.8 | -3.3 [-12.9, -0.9] | -6.3 [-12.9, -0.9] |
| v3b_low_gt | lidar_sam | thick (>= 15 mm) | 76 / 28 | 17.0 -> 18.4 | 1.4 [-6.6, 9.3] | -2.4 [-8.4, 3.8] |
| v3b_low_gt | lidar_sam | flat (height tertile 1, <= 31 mm) | 27 / 18 | 22.3 -> 20.5 | -1.8 [-17.8, 3.7] | -8.8 [-16.8, -1.5] |
| v3b_low_gt | lidar_sam | mid height (tertile 2) | 26 / 17 | 11.3 -> 18.4 | 7.1 [-16.4, 28.8] | 0.6 [-12.9, 14.8] |
| v3b_low_gt | lidar_sam | tall (height tertile 3, > 43 mm) | 26 / 17 | 7.8 -> 8.8 | 1.0 [-3.1, 8.3] | 0.9 [-3.0, 5.3] |
| v3b_nom_gt | lidar_sam | all | 79 / 28 | 16.9 -> 17.4 | 0.5 [-8.9, 7.4] | -2.2 [-8.0, 3.1] |
| v3b_nom_gt | lidar_sam | plate | 48 / 15 | 8.9 -> 9.8 | 0.8 [-2.7, 9.3] | 3.9 [-0.1, 9.1] |
| v3b_nom_gt | lidar_sam | bowl | 31 / 13 | 37.0 -> 22.8 | -14.2 [-29.8, 0.1] | -11.7 [-21.3, -2.7] |
| v3b_nom_gt | lidar_sam | small (GT vol tertile 1) | 27 / 16 | 17.9 -> 20.7 | 2.9 [-12.1, 12.9] | -3.2 [-14.9, 7.4] |
| v3b_nom_gt | lidar_sam | medium (tertile 2) | 26 / 20 | 13.1 -> 10.5 | -2.6 [-9.1, 9.3] | -1.5 [-7.4, 4.4] |
| v3b_nom_gt | lidar_sam | large (tertile 3) | 26 / 20 | 13.2 -> 9.0 | -4.1 [-16.8, 7.6] | -1.9 [-9.9, 5.2] |
| v3b_nom_gt | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 3.8 | -10.3 [-10.3, -2.6] | -7.3 [-10.3, -2.6] |
| v3b_nom_gt | lidar_sam | thick (>= 15 mm) | 76 / 28 | 17.0 -> 17.9 | 0.9 [-9.2, 9.0] | -2.0 [-8.0, 3.9] |
| v3b_nom_gt | lidar_sam | flat (height tertile 1, <= 31 mm) | 27 / 18 | 22.3 -> 20.9 | -1.4 [-19.4, 3.7] | -8.2 [-15.7, -1.4] |
| v3b_nom_gt | lidar_sam | mid height (tertile 2) | 26 / 17 | 11.3 -> 12.1 | 0.8 [-19.5, 27.3] | 0.4 [-12.6, 13.8] |
| v3b_nom_gt | lidar_sam | tall (height tertile 3, > 43 mm) | 26 / 17 | 7.8 -> 8.8 | 1.0 [-4.1, 9.6] | 1.4 [-4.4, 6.9] |
| v3b_high_gt | lidar_sam | all | 79 / 28 | 16.9 -> 17.8 | 0.9 [-5.7, 8.4] | 1.7 [-4.9, 7.5] |
| v3b_high_gt | lidar_sam | plate | 48 / 15 | 8.9 -> 17.7 | 8.8 [2.0, 15.2] | 8.1 [2.9, 13.2] |
| v3b_high_gt | lidar_sam | bowl | 31 / 13 | 37.0 -> 20.4 | -16.7 [-32.1, -4.2] | -8.1 [-19.2, 2.6] |
| v3b_high_gt | lidar_sam | small (GT vol tertile 1) | 27 / 16 | 17.9 -> 20.4 | 2.5 [-12.8, 13.2] | 0.2 [-11.7, 10.7] |
| v3b_high_gt | lidar_sam | medium (tertile 2) | 26 / 20 | 13.1 -> 18.8 | 5.7 [-5.7, 11.5] | 1.3 [-6.5, 7.5] |
| v3b_high_gt | lidar_sam | large (tertile 3) | 26 / 20 | 13.2 -> 14.6 | 1.4 [-13.0, 9.5] | 3.8 [-5.0, 11.6] |
| v3b_high_gt | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 17.8 | 3.7 [-16.8, 10.9] | 0.0 [-16.8, 10.9] |
| v3b_high_gt | lidar_sam | thick (>= 15 mm) | 76 / 28 | 17.0 -> 17.8 | 0.7 [-6.8, 9.1] | 1.8 [-5.0, 7.7] |
| v3b_high_gt | lidar_sam | flat (height tertile 1, <= 31 mm) | 27 / 18 | 22.3 -> 22.0 | -0.3 [-20.0, 9.8] | -0.6 [-10.5, 7.8] |
| v3b_high_gt | lidar_sam | mid height (tertile 2) | 26 / 17 | 11.3 -> 12.9 | 1.6 [-18.5, 17.0] | 2.5 [-9.8, 14.8] |
| v3b_high_gt | lidar_sam | tall (height tertile 3, > 43 mm) | 26 / 17 | 7.8 -> 12.7 | 5.0 [-2.7, 12.0] | 3.4 [-3.5, 9.9] |
| v3b_nom_g36_gt | lidar_sam | all | 79 / 28 | 16.9 -> 19.0 | 2.1 [-4.1, 9.7] | -0.0 [-3.6, 3.2] |
| v3b_nom_g36_gt | lidar_sam | plate | 48 / 15 | 8.9 -> 10.8 | 1.9 [-3.3, 8.4] | 1.9 [-1.4, 5.2] |
| v3b_nom_g36_gt | lidar_sam | bowl | 31 / 13 | 37.0 -> 32.3 | -4.8 [-13.9, 10.5] | -2.9 [-10.6, 3.2] |
| v3b_nom_g36_gt | lidar_sam | small (GT vol tertile 1) | 27 / 16 | 17.9 -> 24.2 | 6.3 [-6.2, 17.9] | 1.7 [-6.2, 8.4] |
| v3b_nom_g36_gt | lidar_sam | medium (tertile 2) | 26 / 20 | 13.1 -> 14.6 | 1.4 [-7.9, 9.5] | -1.4 [-6.6, 3.3] |
| v3b_nom_g36_gt | lidar_sam | large (tertile 3) | 26 / 20 | 13.2 -> 18.3 | 5.1 [-7.9, 9.7] | -0.4 [-4.6, 3.6] |
| v3b_nom_g36_gt | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 9.2 | -4.8 [-10.0, -4.8] | -7.5 [-10.0, -4.8] |
| v3b_nom_g36_gt | lidar_sam | thick (>= 15 mm) | 76 / 28 | 17.0 -> 20.9 | 3.8 [-3.9, 10.7] | 0.3 [-3.5, 3.7] |
| v3b_nom_g36_gt | lidar_sam | flat (height tertile 1, <= 31 mm) | 27 / 18 | 22.3 -> 27.0 | 4.6 [-10.0, 14.2] | -0.9 [-6.5, 5.1] |
| v3b_nom_g36_gt | lidar_sam | mid height (tertile 2) | 26 / 17 | 11.3 -> 24.4 | 13.0 [-5.7, 18.4] | 3.2 [-1.4, 7.5] |
| v3b_nom_g36_gt | lidar_sam | tall (height tertile 3, > 43 mm) | 26 / 17 | 7.8 -> 6.9 | -0.8 [-8.0, 4.7] | -2.3 [-9.7, 4.2] |
| lidclean_gt | lidar_sam | all | 79 / 28 | 16.9 -> 13.2 | -3.7 [-8.8, 2.4] | -3.6 [-7.9, 0.2] |
| lidclean_gt | lidar_sam | plate | 48 / 15 | 8.9 -> 9.0 | 0.0 [-5.5, 5.1] | -2.0 [-5.8, 1.8] |
| lidclean_gt | lidar_sam | bowl | 31 / 13 | 37.0 -> 25.4 | -11.7 [-21.7, 4.4] | -6.2 [-14.4, 1.6] |
| lidclean_gt | lidar_sam | small (GT vol tertile 1) | 27 / 16 | 17.9 -> 17.1 | -0.8 [-12.7, 5.4] | -5.0 [-11.9, 1.3] |
| lidclean_gt | lidar_sam | medium (tertile 2) | 26 / 20 | 13.1 -> 12.6 | -0.5 [-13.0, 5.2] | -3.2 [-10.5, 2.2] |
| lidclean_gt | lidar_sam | large (tertile 3) | 26 / 20 | 13.2 -> 10.2 | -2.9 [-14.8, 8.1] | -2.6 [-8.0, 3.0] |
| lidclean_gt | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 10.3 | -3.7 [-4.3, -2.4] | -3.5 [-4.3, -2.4] |
| lidclean_gt | lidar_sam | thick (>= 15 mm) | 76 / 28 | 17.0 -> 13.2 | -3.8 [-9.5, 4.0] | -3.6 [-8.1, 0.3] |
| lidclean_gt | lidar_sam | flat (height tertile 1, <= 31 mm) | 27 / 18 | 22.3 -> 19.3 | -3.1 [-13.9, 3.1] | -5.2 [-11.1, 0.0] |
| lidclean_gt | lidar_sam | mid height (tertile 2) | 26 / 17 | 11.3 -> 17.1 | 5.8 [-9.3, 10.9] | -1.3 [-8.0, 5.0] |
| lidclean_gt | lidar_sam | tall (height tertile 3, > 43 mm) | 26 / 17 | 7.8 -> 7.5 | -0.3 [-9.0, 4.3] | -4.3 [-11.3, 1.5] |
| v3b_nom_gt | v3b_nom_sam | all | 79 / 28 | 16.2 -> 17.4 | 1.2 [-4.7, 3.0] | -0.5 [-1.5, 0.7] |
| v3b_nom_gt | v3b_nom_sam | plate | 48 / 15 | 13.1 -> 9.8 | -3.4 [-6.0, 1.9] | -0.2 [-1.4, 1.2] |
| v3b_nom_gt | v3b_nom_sam | bowl | 31 / 13 | 24.2 -> 22.8 | -1.3 [-4.8, 4.8] | -0.8 [-2.6, 1.3] |
| v3b_nom_gt | v3b_nom_sam | small (GT vol tertile 1) | 27 / 16 | 21.0 -> 20.7 | -0.2 [-4.0, 2.9] | -0.7 [-2.2, 0.6] |
| v3b_nom_gt | v3b_nom_sam | medium (tertile 2) | 26 / 20 | 13.4 -> 10.5 | -2.9 [-5.3, 6.1] | 0.4 [-1.3, 2.6] |
| v3b_nom_gt | v3b_nom_sam | large (tertile 3) | 26 / 20 | 11.9 -> 9.0 | -2.9 [-6.3, 4.4] | -1.2 [-3.2, 0.9] |
| v3b_nom_gt | v3b_nom_sam | thin (< 15 mm tall) | 3 / 3 | 11.2 -> 3.8 | -7.4 [-7.4, 0.1] | -3.0 [-7.4, 0.1] |
| v3b_nom_gt | v3b_nom_sam | thick (>= 15 mm) | 76 / 28 | 17.3 -> 17.9 | 0.7 [-4.7, 3.2] | -0.4 [-1.5, 0.9] |
| v3b_nom_gt | v3b_nom_sam | flat (height tertile 1, <= 31 mm) | 27 / 18 | 21.3 -> 20.9 | -0.4 [-4.0, 1.6] | -1.9 [-3.4, -0.6] |
| v3b_nom_gt | v3b_nom_sam | mid height (tertile 2) | 26 / 17 | 13.8 -> 12.1 | -1.6 [-11.4, 3.4] | -0.7 [-2.6, 0.9] |
| v3b_nom_gt | v3b_nom_sam | tall (height tertile 3, > 43 mm) | 26 / 17 | 11.0 -> 8.8 | -2.1 [-4.6, 7.1] | 1.2 [-1.0, 4.0] |
| v3b_low_gt | v3b_low_sam | all | 79 / 28 | 16.1 -> 17.8 | 1.6 [-2.0, 5.8] | 0.0 [-1.3, 1.4] |
| v3b_low_gt | v3b_low_sam | plate | 48 / 15 | 10.7 -> 11.0 | 0.3 [-3.1, 2.4] | 0.1 [-1.2, 1.6] |
| v3b_low_gt | v3b_low_sam | bowl | 31 / 13 | 26.1 -> 23.7 | -2.4 [-5.8, 8.4] | -0.1 [-2.5, 2.6] |
| v3b_low_gt | v3b_low_sam | small (GT vol tertile 1) | 27 / 16 | 18.4 -> 20.8 | 2.4 [-2.1, 8.7] | 0.8 [-1.1, 2.6] |
| v3b_low_gt | v3b_low_sam | medium (tertile 2) | 26 / 20 | 16.1 -> 11.3 | -4.8 [-11.7, 4.2] | -1.9 [-4.6, 0.8] |
| v3b_low_gt | v3b_low_sam | large (tertile 3) | 26 / 20 | 10.7 -> 13.6 | 2.9 [-2.9, 15.7] | 1.1 [-1.4, 4.0] |
| v3b_low_gt | v3b_low_sam | thin (< 15 mm tall) | 3 / 3 | 8.9 -> 10.8 | 1.9 [-6.4, 1.9] | -1.1 [-6.4, 1.9] |
| v3b_low_gt | v3b_low_sam | thick (>= 15 mm) | 76 / 28 | 16.5 -> 18.4 | 1.9 [-2.4, 5.9] | 0.1 [-1.3, 1.5] |
| v3b_low_gt | v3b_low_sam | flat (height tertile 1, <= 31 mm) | 27 / 18 | 19.8 -> 20.5 | 0.7 [-4.6, 2.6] | -1.8 [-3.6, -0.3] |
| v3b_low_gt | v3b_low_sam | mid height (tertile 2) | 26 / 17 | 15.8 -> 18.4 | 2.7 [-4.0, 6.1] | -0.0 [-1.5, 1.3] |
| v3b_low_gt | v3b_low_sam | tall (height tertile 3, > 43 mm) | 26 / 17 | 7.9 -> 8.8 | 0.9 [-2.1, 9.5] | 2.0 [-0.8, 5.4] |
| v3b_high_gt | v3b_high_sam | all | 79 / 28 | 18.4 -> 17.8 | -0.6 [-5.2, 4.7] | -0.5 [-3.7, 2.3] |
| v3b_high_gt | v3b_high_sam | plate | 48 / 15 | 16.9 -> 17.7 | 0.8 [-6.8, 8.0] | 0.0 [-5.0, 4.3] |
| v3b_high_gt | v3b_high_sam | bowl | 31 / 13 | 20.2 -> 20.4 | 0.1 [-7.2, 2.8] | -1.3 [-4.4, 1.2] |
| v3b_high_gt | v3b_high_sam | small (GT vol tertile 1) | 27 / 16 | 18.3 -> 20.4 | 2.1 [-4.4, 7.7] | 0.2 [-5.5, 5.2] |
| v3b_high_gt | v3b_high_sam | medium (tertile 2) | 26 / 20 | 20.8 -> 18.8 | -2.0 [-9.4, 1.2] | -3.6 [-8.5, -0.1] |
| v3b_high_gt | v3b_high_sam | large (tertile 3) | 26 / 20 | 14.1 -> 14.6 | 0.5 [-2.3, 8.8] | 2.0 [-0.5, 4.5] |
| v3b_high_gt | v3b_high_sam | thin (< 15 mm tall) | 3 / 3 | 7.6 -> 17.8 | 10.2 [-6.1, 17.4] | 4.4 [-6.1, 17.4] |
| v3b_high_gt | v3b_high_sam | thick (>= 15 mm) | 76 / 28 | 19.2 -> 17.8 | -1.5 [-5.7, 3.8] | -0.7 [-3.8, 2.0] |
| v3b_high_gt | v3b_high_sam | flat (height tertile 1, <= 31 mm) | 27 / 18 | 21.1 -> 22.0 | 1.0 [-1.0, 6.1] | 0.2 [-1.7, 2.7] |
| v3b_high_gt | v3b_high_sam | mid height (tertile 2) | 26 / 17 | 19.1 -> 12.9 | -6.1 [-10.9, 8.0] | -0.6 [-6.1, 4.5] |
| v3b_high_gt | v3b_high_sam | tall (height tertile 3, > 43 mm) | 26 / 17 | 13.5 -> 12.7 | -0.7 [-6.5, 8.5] | -1.1 [-6.0, 3.5] |
| lidar_gt | lidar_sam | all | 79 / 28 | 16.9 -> 15.4 | -1.5 [-3.1, 3.7] | -0.6 [-2.7, 1.1] |
| lidar_gt | lidar_sam | plate | 48 / 15 | 8.9 -> 9.2 | 0.3 [-2.5, 2.8] | 1.1 [-0.1, 2.5] |
| lidar_gt | lidar_sam | bowl | 31 / 13 | 37.0 -> 36.6 | -0.4 [-8.6, 7.5] | -3.4 [-7.4, 0.2] |
| lidar_gt | lidar_sam | small (GT vol tertile 1) | 27 / 16 | 17.9 -> 20.8 | 2.9 [-2.1, 9.8] | 0.2 [-1.5, 2.2] |
| lidar_gt | lidar_sam | medium (tertile 2) | 26 / 20 | 13.1 -> 14.7 | 1.5 [-3.1, 4.6] | 0.6 [-1.3, 2.3] |
| lidar_gt | lidar_sam | large (tertile 3) | 26 / 20 | 13.2 -> 12.8 | -0.4 [-12.2, 9.7] | -2.7 [-9.3, 2.7] |
| lidar_gt | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 12.2 | -1.8 [-2.8, -1.8] | -2.2 [-2.8, -1.8] |
| lidar_gt | lidar_sam | thick (>= 15 mm) | 76 / 28 | 17.0 -> 15.5 | -1.5 [-3.3, 4.7] | -0.6 [-2.8, 1.2] |
| lidar_gt | lidar_sam | flat (height tertile 1, <= 31 mm) | 27 / 18 | 22.3 -> 22.6 | 0.3 [-5.8, 4.4] | -1.2 [-4.7, 1.5] |
| lidar_gt | lidar_sam | mid height (tertile 2) | 26 / 17 | 11.3 -> 12.5 | 1.1 [-7.6, 7.9] | -2.7 [-6.7, 0.1] |
| lidar_gt | lidar_sam | tall (height tertile 3, > 43 mm) | 26 / 17 | 7.8 -> 9.0 | 1.2 [-3.4, 4.6] | 2.0 [0.1, 4.5] |
| v3b_nom_sam | lidclean_sam | all | 79 / 28 | 13.6 -> 16.2 | 2.6 [-1.5, 9.6] | 1.6 [-3.4, 6.5] |
| v3b_nom_sam | lidclean_sam | plate | 48 / 15 | 10.9 -> 13.1 | 2.2 [-2.3, 10.2] | 5.8 [0.6, 11.5] |
| v3b_nom_sam | lidclean_sam | bowl | 31 / 13 | 27.0 -> 24.2 | -2.9 [-14.5, 5.0] | -4.9 [-13.6, 3.2] |
| v3b_nom_sam | lidclean_sam | small (GT vol tertile 1) | 27 / 16 | 16.3 -> 21.0 | 4.7 [-3.0, 11.5] | 1.8 [-5.5, 8.2] |
| v3b_nom_sam | lidclean_sam | medium (tertile 2) | 26 / 20 | 12.6 -> 13.4 | 0.7 [-6.3, 13.3] | 1.3 [-4.9, 8.6] |
| v3b_nom_sam | lidclean_sam | large (tertile 3) | 26 / 20 | 10.6 -> 11.9 | 1.3 [-7.5, 16.9] | 1.7 [-7.2, 10.6] |
| v3b_nom_sam | lidclean_sam | thin (< 15 mm tall) | 3 / 3 | 11.1 -> 11.2 | 0.1 [-5.6, 2.6] | -0.9 [-5.6, 2.6] |
| v3b_nom_sam | lidclean_sam | thick (>= 15 mm) | 76 / 28 | 13.8 -> 17.3 | 3.5 [-1.9, 10.3] | 1.7 [-3.5, 6.9] |
| v3b_nom_sam | lidclean_sam | flat (height tertile 1, <= 31 mm) | 27 / 18 | 18.8 -> 21.3 | 2.5 [-8.8, 9.9] | -1.1 [-9.4, 6.4] |
| v3b_nom_sam | lidclean_sam | mid height (tertile 2) | 26 / 17 | 15.2 -> 13.8 | -1.4 [-11.2, 18.8] | 1.5 [-7.9, 11.7] |
| v3b_nom_sam | lidclean_sam | tall (height tertile 3, > 43 mm) | 26 / 17 | 8.2 -> 11.0 | 2.7 [-3.1, 9.7] | 4.4 [0.1, 9.2] |
| v3b_low_sam | lidclean_sam | all | 79 / 28 | 13.6 -> 16.1 | 2.5 [-4.7, 9.5] | 0.8 [-4.2, 5.8] |
| v3b_low_sam | lidclean_sam | plate | 48 / 15 | 10.9 -> 10.7 | -0.2 [-4.8, 8.8] | 5.0 [-0.5, 11.3] |
| v3b_low_sam | lidclean_sam | bowl | 31 / 13 | 27.0 -> 26.1 | -1.0 [-15.0, 5.2] | -5.8 [-14.1, 1.2] |
| v3b_low_sam | lidclean_sam | small (GT vol tertile 1) | 27 / 16 | 16.3 -> 18.4 | 2.1 [-7.3, 12.0] | 1.4 [-7.0, 8.9] |
| v3b_low_sam | lidclean_sam | medium (tertile 2) | 26 / 20 | 12.6 -> 16.1 | 3.4 [-6.7, 15.6] | 1.4 [-4.5, 8.6] |
| v3b_low_sam | lidclean_sam | large (tertile 3) | 26 / 20 | 10.6 -> 10.7 | 0.1 [-9.4, 9.8] | -0.6 [-8.8, 8.0] |
| v3b_low_sam | lidclean_sam | thin (< 15 mm tall) | 3 / 3 | 11.1 -> 8.9 | -2.2 [-3.5, 0.8] | -1.8 [-3.5, 0.8] |
| v3b_low_sam | lidclean_sam | thick (>= 15 mm) | 76 / 28 | 13.8 -> 16.5 | 2.8 [-4.7, 11.1] | 0.9 [-4.3, 6.2] |
| v3b_low_sam | lidclean_sam | flat (height tertile 1, <= 31 mm) | 27 / 18 | 18.8 -> 19.8 | 1.0 [-8.7, 9.1] | -1.7 [-9.9, 5.1] |
| v3b_low_sam | lidclean_sam | mid height (tertile 2) | 26 / 17 | 15.2 -> 15.8 | 0.6 [-15.0, 19.1] | 1.0 [-9.0, 11.9] |
| v3b_low_sam | lidclean_sam | tall (height tertile 3, > 43 mm) | 26 / 17 | 8.2 -> 7.9 | -0.3 [-4.9, 9.5] | 3.2 [-1.1, 8.0] |
| v3b_high_sam | lidclean_sam | all | 79 / 28 | 13.6 -> 18.4 | 4.8 [-1.3, 9.5] | 5.6 [-1.3, 12.3] |
| v3b_high_sam | lidclean_sam | plate | 48 / 15 | 10.9 -> 16.9 | 6.0 [-2.2, 13.7] | 9.7 [2.5, 17.5] |
| v3b_high_sam | lidclean_sam | bowl | 31 / 13 | 27.0 -> 20.2 | -6.8 [-22.9, 5.2] | -0.7 [-12.5, 11.2] |
| v3b_high_sam | lidclean_sam | small (GT vol tertile 1) | 27 / 16 | 16.3 -> 18.3 | 2.0 [-5.9, 11.2] | 4.5 [-3.8, 13.9] |
| v3b_high_sam | lidclean_sam | medium (tertile 2) | 26 / 20 | 12.6 -> 20.8 | 8.2 [-0.5, 18.6] | 8.1 [0.2, 16.4] |
| v3b_high_sam | lidclean_sam | large (tertile 3) | 26 / 20 | 10.6 -> 14.1 | 3.4 [-9.2, 13.1] | 4.2 [-7.2, 15.9] |
| v3b_high_sam | lidclean_sam | thin (< 15 mm tall) | 3 / 3 | 11.1 -> 7.6 | -3.5 [-7.3, 7.9] | -1.0 [-7.3, 7.9] |
| v3b_high_sam | lidclean_sam | thick (>= 15 mm) | 76 / 28 | 13.8 -> 19.2 | 5.5 [-1.5, 9.9] | 5.8 [-1.4, 12.8] |
| v3b_high_sam | lidclean_sam | flat (height tertile 1, <= 31 mm) | 27 / 18 | 18.8 -> 21.1 | 2.3 [-11.4, 15.5] | 4.6 [-7.7, 15.7] |
| v3b_high_sam | lidclean_sam | mid height (tertile 2) | 26 / 17 | 15.2 -> 19.1 | 3.9 [-11.6, 8.7] | 3.4 [-5.5, 13.5] |
| v3b_high_sam | lidclean_sam | tall (height tertile 3, > 43 mm) | 26 / 17 | 8.2 -> 13.5 | 5.2 [-4.4, 14.4] | 8.9 [1.9, 16.0] |
| lidar_sam | lidclean_sam | all | 79 / 28 | 13.6 -> 16.9 | 3.3 [-2.3, 8.9] | 3.3 [-0.3, 7.4] |
| lidar_sam | lidclean_sam | plate | 48 / 15 | 10.9 -> 8.9 | -2.0 [-6.4, 4.9] | 1.6 [-1.8, 5.5] |
| lidar_sam | lidclean_sam | bowl | 31 / 13 | 27.0 -> 37.0 | 10.0 [-4.8, 20.1] | 6.0 [-1.6, 13.7] |
| lidar_sam | lidclean_sam | small (GT vol tertile 1) | 27 / 16 | 16.3 -> 17.9 | 1.6 [-6.2, 13.0] | 4.4 [-2.3, 11.4] |
| lidar_sam | lidclean_sam | medium (tertile 2) | 26 / 20 | 12.6 -> 13.1 | 0.5 [-5.2, 12.0] | 3.2 [-1.9, 10.1] |
| lidar_sam | lidclean_sam | large (tertile 3) | 26 / 20 | 10.6 -> 13.2 | 2.5 [-4.9, 14.6] | 2.4 [-2.6, 7.5] |
| lidar_sam | lidclean_sam | thin (< 15 mm tall) | 3 / 3 | 11.1 -> 14.1 | 3.0 [3.0, 3.7] | 3.4 [3.0, 3.7] |
| lidar_sam | lidclean_sam | thick (>= 15 mm) | 76 / 28 | 13.8 -> 17.0 | 3.3 [-4.2, 9.5] | 3.3 [-0.5, 7.5] |
| lidar_sam | lidclean_sam | flat (height tertile 1, <= 31 mm) | 27 / 18 | 18.8 -> 22.3 | 3.6 [-1.8, 13.3] | 5.3 [-0.2, 11.3] |
| lidar_sam | lidclean_sam | mid height (tertile 2) | 26 / 17 | 15.2 -> 11.3 | -3.8 [-11.0, 8.1] | 0.3 [-6.5, 7.7] |
| lidar_sam | lidclean_sam | tall (height tertile 3, > 43 mm) | 26 / 17 | 8.2 -> 7.8 | -0.4 [-5.7, 5.9] | 4.3 [-0.1, 10.2] |
| v3b_nom_sam | v3_sam | all | 79 / 28 | 13.9 -> 16.2 | 2.3 [-1.6, 8.9] | 3.3 [-0.5, 6.8] |
| v3b_nom_sam | v3_sam | plate | 48 / 15 | 8.2 -> 13.1 | 4.9 [-1.3, 11.4] | 5.8 [2.1, 9.4] |
| v3b_nom_sam | v3_sam | bowl | 31 / 13 | 20.3 -> 24.2 | 3.9 [-15.1, 11.7] | -0.5 [-8.0, 6.3] |
| v3b_nom_sam | v3_sam | small (GT vol tertile 1) | 27 / 16 | 15.2 -> 21.0 | 5.8 [-2.1, 12.8] | 4.1 [-1.7, 8.5] |
| v3b_nom_sam | v3_sam | medium (tertile 2) | 26 / 20 | 12.6 -> 13.4 | 0.8 [-4.5, 12.5] | 2.4 [-2.5, 7.5] |
| v3b_nom_sam | v3_sam | large (tertile 3) | 26 / 20 | 15.4 -> 11.9 | -3.5 [-7.5, 10.4] | 3.5 [-4.8, 12.1] |
| v3b_nom_sam | v3_sam | thin (< 15 mm tall) | 3 / 3 | 20.3 -> 11.2 | -9.1 [-18.1, 11.1] | -3.7 [-18.1, 11.1] |
| v3b_nom_sam | v3_sam | thick (>= 15 mm) | 76 / 28 | 13.7 -> 17.3 | 3.6 [-0.8, 10.0] | 3.6 [-0.3, 7.1] |
| v3b_nom_sam | v3_sam | flat (height tertile 1, <= 31 mm) | 27 / 18 | 18.9 -> 21.3 | 2.3 [-4.4, 11.2] | 3.1 [-3.2, 9.3] |
| v3b_nom_sam | v3_sam | mid height (tertile 2) | 26 / 17 | 16.2 -> 13.8 | -2.4 [-8.2, 13.7] | 3.3 [-2.8, 9.0] |
| v3b_nom_sam | v3_sam | tall (height tertile 3, > 43 mm) | 26 / 17 | 8.1 -> 11.0 | 2.9 [-0.9, 9.8] | 3.5 [-0.4, 7.9] |
| v3b_low_sam | v3b_nom_sam | all | 79 / 28 | 16.2 -> 16.1 | -0.1 [-5.2, 2.4] | -0.8 [-2.1, 0.4] |
| v3b_low_sam | v3b_nom_sam | plate | 48 / 15 | 13.1 -> 10.7 | -2.4 [-5.8, 2.8] | -0.7 [-2.1, 0.6] |
| v3b_low_sam | v3b_nom_sam | bowl | 31 / 13 | 24.2 -> 26.1 | 1.9 [-5.0, 4.5] | -0.9 [-3.4, 1.5] |
| v3b_low_sam | v3b_nom_sam | small (GT vol tertile 1) | 27 / 16 | 21.0 -> 18.4 | -2.6 [-6.0, 3.5] | -0.4 [-3.4, 1.7] |
| v3b_low_sam | v3b_nom_sam | medium (tertile 2) | 26 / 20 | 13.4 -> 16.1 | 2.7 [-6.0, 9.2] | 0.2 [-1.8, 3.0] |
| v3b_low_sam | v3b_nom_sam | large (tertile 3) | 26 / 20 | 11.9 -> 10.7 | -1.2 [-11.3, 2.3] | -2.2 [-4.8, -0.1] |
| v3b_low_sam | v3b_nom_sam | thin (< 15 mm tall) | 3 / 3 | 11.2 -> 8.9 | -2.3 [-5.5, 6.4] | -0.9 [-5.5, 6.4] |
| v3b_low_sam | v3b_nom_sam | thick (>= 15 mm) | 76 / 28 | 17.3 -> 16.5 | -0.7 [-5.0, 2.7] | -0.8 [-2.1, 0.5] |
| v3b_low_sam | v3b_nom_sam | flat (height tertile 1, <= 31 mm) | 27 / 18 | 21.3 -> 19.8 | -1.5 [-5.4, 4.3] | -0.6 [-3.2, 1.6] |
| v3b_low_sam | v3b_nom_sam | mid height (tertile 2) | 26 / 17 | 13.8 -> 15.8 | 2.0 [-6.4, 3.0] | -0.5 [-3.2, 1.7] |
| v3b_low_sam | v3b_nom_sam | tall (height tertile 3, > 43 mm) | 26 / 17 | 11.0 -> 7.9 | -3.0 [-7.9, 1.0] | -1.2 [-2.7, 0.0] |
| v3b_high_sam | v3b_nom_sam | all | 79 / 28 | 16.2 -> 18.4 | 2.2 [-5.2, 6.6] | 4.0 [-0.8, 8.7] |
| v3b_high_sam | v3b_nom_sam | plate | 48 / 15 | 13.1 -> 16.9 | 3.8 [-5.5, 8.2] | 3.9 [-2.9, 10.3] |
| v3b_high_sam | v3b_nom_sam | bowl | 31 / 13 | 24.2 -> 20.2 | -3.9 [-12.0, 7.0] | 4.2 [-2.5, 11.5] |
| v3b_high_sam | v3b_nom_sam | small (GT vol tertile 1) | 27 / 16 | 21.0 -> 18.3 | -2.7 [-8.9, 5.9] | 2.6 [-5.6, 12.7] |
| v3b_high_sam | v3b_nom_sam | medium (tertile 2) | 26 / 20 | 13.4 -> 20.8 | 7.5 [-2.9, 13.5] | 6.8 [1.2, 11.8] |
| v3b_high_sam | v3b_nom_sam | large (tertile 3) | 26 / 20 | 11.9 -> 14.1 | 2.2 [-10.0, 5.8] | 2.5 [-2.9, 7.9] |
| v3b_high_sam | v3b_nom_sam | thin (< 15 mm tall) | 3 / 3 | 11.2 -> 7.6 | -3.7 [-9.8, 13.4] | -0.0 [-9.8, 13.4] |
| v3b_high_sam | v3b_nom_sam | thick (>= 15 mm) | 76 / 28 | 17.3 -> 19.2 | 2.0 [-5.5, 6.8] | 4.2 [-0.8, 8.9] |
| v3b_high_sam | v3b_nom_sam | flat (height tertile 1, <= 31 mm) | 27 / 18 | 21.3 -> 21.1 | -0.2 [-6.9, 9.7] | 5.6 [-2.2, 13.3] |
| v3b_high_sam | v3b_nom_sam | mid height (tertile 2) | 26 / 17 | 13.8 -> 19.1 | 5.3 [-15.2, 7.2] | 1.9 [-4.8, 8.0] |
| v3b_high_sam | v3b_nom_sam | tall (height tertile 3, > 43 mm) | 26 / 17 | 11.0 -> 13.5 | 2.5 [-4.8, 8.7] | 4.4 [-1.6, 10.1] |
| v3b_nom_gt | lidar_gt | all | 79 / 28 | 15.4 -> 17.4 | 2.0 [-9.6, 7.8] | -1.6 [-7.4, 4.0] |
| v3b_nom_gt | lidar_gt | plate | 48 / 15 | 9.2 -> 9.8 | 0.5 [-2.1, 9.6] | 2.8 [-1.4, 8.3] |
| v3b_nom_gt | lidar_gt | bowl | 31 / 13 | 36.6 -> 22.8 | -13.8 [-24.9, 2.0] | -8.4 [-19.8, 2.7] |
| v3b_nom_gt | lidar_gt | small (GT vol tertile 1) | 27 / 16 | 20.8 -> 20.7 | -0.1 [-19.6, 11.6] | -3.4 [-14.3, 6.9] |
| v3b_nom_gt | lidar_gt | medium (tertile 2) | 26 / 20 | 14.7 -> 10.5 | -4.2 [-9.7, 8.3] | -2.0 [-7.8, 3.7] |
| v3b_nom_gt | lidar_gt | large (tertile 3) | 26 / 20 | 12.8 -> 9.0 | -3.8 [-22.0, 10.0] | 0.8 [-7.8, 8.3] |
| v3b_nom_gt | lidar_gt | thin (< 15 mm tall) | 3 / 3 | 12.2 -> 3.8 | -8.4 [-8.4, -0.6] | -5.1 [-8.4, -0.6] |
| v3b_nom_gt | lidar_gt | thick (>= 15 mm) | 76 / 28 | 15.5 -> 17.9 | 2.4 [-10.2, 8.5] | -1.4 [-7.5, 4.6] |
| v3b_nom_gt | lidar_gt | flat (height tertile 1, <= 31 mm) | 27 / 18 | 22.6 -> 20.9 | -1.8 [-16.2, 2.7] | -7.0 [-13.7, -0.3] |
| v3b_nom_gt | lidar_gt | mid height (tertile 2) | 26 / 17 | 12.5 -> 12.1 | -0.4 [-22.0, 26.2] | 3.1 [-9.5, 16.4] |
| v3b_nom_gt | lidar_gt | tall (height tertile 3, > 43 mm) | 26 / 17 | 9.0 -> 8.8 | -0.2 [-5.1, 9.7] | -0.6 [-7.1, 4.8] |
| v3b_high_gt | lidar_gt | all | 79 / 28 | 15.4 -> 17.8 | 2.4 [-7.6, 9.1] | 2.4 [-4.4, 8.7] |
| v3b_high_gt | lidar_gt | plate | 48 / 15 | 9.2 -> 17.7 | 8.5 [1.1, 14.6] | 7.0 [1.4, 12.4] |
| v3b_high_gt | lidar_gt | bowl | 31 / 13 | 36.6 -> 20.4 | -16.3 [-25.1, -0.7] | -4.7 [-17.6, 8.6] |
| v3b_high_gt | lidar_gt | small (GT vol tertile 1) | 27 / 16 | 20.8 -> 20.4 | -0.5 [-16.3, 12.7] | 0.1 [-11.3, 10.3] |
| v3b_high_gt | lidar_gt | medium (tertile 2) | 26 / 20 | 14.7 -> 18.8 | 4.1 [-8.4, 11.4] | 0.7 [-6.9, 6.9] |
| v3b_high_gt | lidar_gt | large (tertile 3) | 26 / 20 | 12.8 -> 14.6 | 1.8 [-19.1, 13.3] | 6.5 [-5.2, 17.4] |
| v3b_high_gt | lidar_gt | thin (< 15 mm tall) | 3 / 3 | 12.2 -> 17.8 | 5.5 [-14.7, 12.7] | 2.3 [-14.7, 12.7] |
| v3b_high_gt | lidar_gt | thick (>= 15 mm) | 76 / 28 | 15.5 -> 17.8 | 2.3 [-8.8, 9.1] | 2.4 [-4.5, 8.9] |
| v3b_high_gt | lidar_gt | flat (height tertile 1, <= 31 mm) | 27 / 18 | 22.6 -> 22.0 | -0.6 [-18.4, 9.1] | 0.6 [-8.4, 8.7] |
| v3b_high_gt | lidar_gt | mid height (tertile 2) | 26 / 17 | 12.5 -> 12.9 | 0.4 [-21.0, 16.3] | 5.2 [-7.3, 18.7] |
| v3b_high_gt | lidar_gt | tall (height tertile 3, > 43 mm) | 26 / 17 | 9.0 -> 12.7 | 3.7 [-3.5, 12.7] | 1.4 [-6.5, 8.5] |
| v3b_low_gt | lidar_gt | all | 79 / 28 | 15.4 -> 17.8 | 2.4 [-7.4, 7.7] | -1.9 [-7.6, 3.8] |
| v3b_low_gt | lidar_gt | plate | 48 / 15 | 9.2 -> 11.0 | 1.8 [-3.8, 7.6] | 2.4 [-2.3, 8.6] |
| v3b_low_gt | lidar_gt | bowl | 31 / 13 | 36.6 -> 23.7 | -13.0 [-18.2, 4.6] | -8.5 [-19.2, 1.6] |
| v3b_low_gt | lidar_gt | small (GT vol tertile 1) | 27 / 16 | 20.8 -> 20.8 | -0.1 [-14.0, 12.6] | -2.3 [-14.2, 8.7] |
| v3b_low_gt | lidar_gt | medium (tertile 2) | 26 / 20 | 14.7 -> 11.3 | -3.4 [-10.5, 6.5] | -4.2 [-8.8, 0.6] |
| v3b_low_gt | lidar_gt | large (tertile 3) | 26 / 20 | 12.8 -> 13.6 | 0.8 [-16.8, 12.4] | 0.9 [-7.0, 7.4] |
| v3b_low_gt | lidar_gt | thin (< 15 mm tall) | 3 / 3 | 12.2 -> 10.8 | -1.4 [-11.1, 1.9] | -4.1 [-11.1, 1.9] |
| v3b_low_gt | lidar_gt | thick (>= 15 mm) | 76 / 28 | 15.5 -> 18.4 | 2.9 [-8.5, 8.8] | -1.8 [-7.7, 4.4] |
| v3b_low_gt | lidar_gt | flat (height tertile 1, <= 31 mm) | 27 / 18 | 22.6 -> 20.5 | -2.1 [-15.1, 1.8] | -7.6 [-14.9, -0.6] |
| v3b_low_gt | lidar_gt | mid height (tertile 2) | 26 / 17 | 12.5 -> 18.4 | 6.0 [-19.5, 28.3] | 3.3 [-9.6, 17.2] |
| v3b_low_gt | lidar_gt | tall (height tertile 3, > 43 mm) | 26 / 17 | 9.0 -> 8.8 | -0.2 [-3.2, 7.9] | -1.1 [-5.3, 2.9] |