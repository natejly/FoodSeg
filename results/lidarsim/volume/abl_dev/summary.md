split=dev (DEV = scene number % 4 in 0,1), 29 scenes common to all arms; GT-volume tertile cuts 30.3 / 41.7 mL; thin = vertical extent < 15 mm. APE %, median [95 % scene-clustered bootstrap CI].

| arm | n items / scenes | strict item median APE | per-name median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|---|
| lidar_sam | 93 / 29 | 17.3 [12.1, 27.0] | 21.2 [13.9, 32.6] | 17.2 [9.4, 27.0] | 18.4 [11.7, 30.8] | 18.4 [11.7, 30.8] | 0.0 |
| v3p_sam | 93 / 29 | 18.4 [11.3, 25.8] | 20.6 [12.2, 27.2] | 8.7 [-1.1, 18.4] | 19.5 [10.0, 26.3] | 10.0 [1.2, 22.3] | 0.0 |
| v3p_g16_sam | 93 / 29 | 17.4 [13.7, 32.2] | 23.2 [14.5, 34.9] | 6.1 [-5.5, 11.1] | 16.4 [12.0, 32.9] | 9.7 [1.8, 16.4] | 0.0 |
| v3p_g36_sam | 93 / 29 | 15.7 [11.9, 20.4] | 15.6 [11.8, 23.9] | 8.5 [-3.7, 18.9] | 12.7 [6.9, 24.9] | 6.9 [2.1, 24.3] | 0.0 |
| v3p_noleak_sam | 93 / 29 | 17.3 [10.5, 25.5] | 18.6 [12.3, 26.1] | 8.8 [-0.7, 17.8] | 19.7 [10.4, 25.3] | 10.4 [1.0, 22.0] | 0.0 |
| v3p_noanchornoise_sam | 93 / 29 | 17.5 [13.0, 24.4] | 18.8 [13.2, 24.9] | 9.1 [-1.5, 18.0] | 17.2 [9.3, 26.3] | 10.3 [1.2, 19.6] | 0.0 |
| lidclean_sam | 93 / 29 | 12.5 [8.8, 21.6] | 13.2 [8.9, 24.4] | 8.3 [-2.5, 18.8] | 8.6 [4.5, 23.4] | 7.0 [0.2, 23.4] | 0.0 |
| td_sam | 93 / 29 | 16.0 [9.1, 28.8] | 19.2 [12.0, 35.7] | 15.0 [7.6, 28.8] | 15.6 [8.4, 30.2] | 15.6 [7.8, 30.2] | 0.0 |
| lidar_gt | 93 / 29 | 20.2 [13.0, 30.0] | 22.9 [13.7, 33.4] | 17.6 [6.6, 30.0] | 20.1 [10.8, 30.9] | 20.1 [10.8, 30.9] | 0.0 |
| v3p_gt | 93 / 29 | 17.6 [12.3, 23.3] | 19.6 [12.3, 24.0] | 7.2 [-2.4, 16.7] | 19.9 [10.7, 27.0] | 10.7 [1.4, 20.4] | 0.0 |
| v3p_g16_gt | 93 / 29 | 16.7 [12.7, 22.8] | 16.6 [13.8, 22.0] | -1.0 [-8.3, 9.3] | 15.2 [10.3, 19.5] | 8.3 [-2.6, 14.0] | 0.0 |
| v3p_g36_gt | 93 / 29 | 15.1 [10.5, 20.4] | 15.1 [10.8, 24.2] | 8.6 [-2.5, 19.8] | 13.3 [5.8, 22.3] | 7.9 [3.2, 22.3] | 0.0 |
| v3p_noleak_gt | 93 / 29 | 17.9 [12.1, 23.2] | 19.3 [13.0, 23.9] | 6.7 [-2.8, 15.4] | 19.8 [10.9, 26.4] | 10.9 [1.1, 20.3] | 0.0 |
| v3p_noanchornoise_gt | 93 / 29 | 17.1 [12.1, 23.5] | 17.9 [12.0, 24.1] | 9.0 [-2.1, 17.4] | 18.6 [8.4, 23.5] | 10.5 [-0.2, 20.4] | 0.0 |
| lidclean_gt | 93 / 29 | 13.5 [9.2, 21.1] | 14.0 [9.3, 24.7] | 9.2 [-1.3, 18.8] | 9.0 [5.3, 18.7] | 7.5 [1.7, 18.7] | 0.0 |
| td_gt | 93 / 29 | 16.3 [8.7, 30.2] | 19.7 [11.2, 36.4] | 16.1 [7.8, 30.2] | 17.7 [8.7, 29.3] | 17.7 [8.7, 29.3] | 0.0 |

Paired differences (A - B; negative = A better), strict item APE, same (scene, GT item) rows:

| A | B | split | n items / scenes | median B -> A | delta of medians | mean per-item delta |
|---|---|---|---|---|---|---|
| v3p_sam | lidar_sam | all | 93 / 29 | 17.3 -> 18.4 | 1.2 [-7.5, 8.8] | -1.0 [-7.4, 5.9] |
| v3p_sam | lidar_sam | plate | 50 / 15 | 12.3 -> 10.2 | -2.1 [-8.6, 5.1] | -1.6 [-7.5, 4.1] |
| v3p_sam | lidar_sam | bowl | 43 / 14 | 34.5 -> 29.1 | -5.4 [-16.2, 17.1] | -0.2 [-12.5, 12.9] |
| v3p_sam | lidar_sam | small (GT vol tertile 1) | 31 / 20 | 23.3 -> 27.5 | 4.2 [-18.9, 17.1] | -1.3 [-16.2, 12.5] |
| v3p_sam | lidar_sam | medium (tertile 2) | 31 / 20 | 13.2 -> 16.8 | 3.5 [-5.6, 12.6] | -1.5 [-8.1, 6.3] |
| v3p_sam | lidar_sam | large (tertile 3) | 31 / 20 | 18.9 -> 14.2 | -4.7 [-14.5, 6.8] | -0.2 [-7.2, 6.8] |
| v3p_sam | lidar_sam | thick (>= 15 mm) | 93 / 29 | 17.3 -> 18.4 | 1.2 [-7.5, 8.8] | -1.0 [-7.4, 5.9] |
| v3p_sam | lidar_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 34.5 -> 27.5 | -7.0 [-18.0, 14.8] | -0.3 [-9.6, 9.5] |
| v3p_sam | lidar_sam | mid height (tertile 2) | 31 / 17 | 17.3 -> 16.7 | -0.5 [-11.0, 12.0] | -5.0 [-14.0, 4.8] |
| v3p_sam | lidar_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 14.3 -> 14.8 | 0.5 [-6.3, 10.8] | 2.3 [-5.5, 9.3] |
| v3p_g16_sam | lidar_sam | all | 93 / 29 | 17.3 -> 17.4 | 0.1 [-10.3, 14.8] | 0.2 [-7.8, 8.0] |
| v3p_g16_sam | lidar_sam | plate | 50 / 15 | 12.3 -> 15.4 | 3.1 [-4.1, 16.6] | 6.5 [-2.1, 14.7] |
| v3p_g16_sam | lidar_sam | bowl | 43 / 14 | 34.5 -> 22.3 | -12.2 [-24.7, 21.4] | -7.0 [-20.1, 6.3] |
| v3p_g16_sam | lidar_sam | small (GT vol tertile 1) | 31 / 20 | 23.3 -> 24.1 | 0.8 [-20.5, 21.3] | -2.8 [-17.6, 9.7] |
| v3p_g16_sam | lidar_sam | medium (tertile 2) | 31 / 20 | 13.2 -> 15.1 | 1.9 [-14.0, 27.4] | 2.9 [-10.1, 17.2] |
| v3p_g16_sam | lidar_sam | large (tertile 3) | 31 / 20 | 18.9 -> 16.5 | -2.4 [-12.8, 9.8] | 0.7 [-7.9, 9.4] |
| v3p_g16_sam | lidar_sam | thick (>= 15 mm) | 93 / 29 | 17.3 -> 17.4 | 0.1 [-10.3, 14.8] | 0.2 [-7.8, 8.0] |
| v3p_g16_sam | lidar_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 34.5 -> 24.1 | -10.3 [-19.8, 13.3] | -5.3 [-15.0, 4.3] |
| v3p_g16_sam | lidar_sam | mid height (tertile 2) | 31 / 17 | 17.3 -> 13.7 | -3.6 [-16.4, 12.5] | -4.5 [-15.2, 8.2] |
| v3p_g16_sam | lidar_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 14.3 -> 22.1 | 7.8 [-5.4, 26.7] | 10.5 [-0.2, 20.5] |
| v3p_g36_sam | lidar_sam | all | 93 / 29 | 17.3 -> 15.7 | -1.6 [-8.8, 4.2] | -3.9 [-8.9, 0.6] |
| v3p_g36_sam | lidar_sam | plate | 50 / 15 | 12.3 -> 8.8 | -3.5 [-9.7, 3.7] | -4.2 [-10.2, 1.3] |
| v3p_g36_sam | lidar_sam | bowl | 43 / 14 | 34.5 -> 25.1 | -9.4 [-15.1, 7.3] | -3.6 [-12.0, 3.5] |
| v3p_g36_sam | lidar_sam | small (GT vol tertile 1) | 31 / 20 | 23.3 -> 20.4 | -2.9 [-14.5, 11.0] | -2.7 [-12.9, 5.9] |
| v3p_g36_sam | lidar_sam | medium (tertile 2) | 31 / 20 | 13.2 -> 12.5 | -0.8 [-8.9, 5.6] | -5.3 [-11.7, 0.6] |
| v3p_g36_sam | lidar_sam | large (tertile 3) | 31 / 20 | 18.9 -> 11.3 | -7.6 [-16.9, 3.9] | -3.8 [-8.4, 0.0] |
| v3p_g36_sam | lidar_sam | thick (>= 15 mm) | 93 / 29 | 17.3 -> 15.7 | -1.6 [-8.8, 4.2] | -3.9 [-8.9, 0.6] |
| v3p_g36_sam | lidar_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 34.5 -> 23.5 | -11.0 [-22.2, 9.7] | -4.1 [-12.2, 2.7] |
| v3p_g36_sam | lidar_sam | mid height (tertile 2) | 31 / 17 | 17.3 -> 18.7 | 1.5 [-8.6, 8.4] | -5.6 [-12.4, 1.2] |
| v3p_g36_sam | lidar_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 14.3 -> 11.8 | -2.5 [-8.6, 5.6] | -2.1 [-7.6, 2.6] |
| v3p_noleak_sam | lidar_sam | all | 93 / 29 | 17.3 -> 17.3 | 0.0 [-8.1, 8.2] | -1.2 [-7.5, 5.8] |
| v3p_noleak_sam | lidar_sam | plate | 50 / 15 | 12.3 -> 10.1 | -2.2 [-8.7, 5.0] | -2.0 [-7.8, 3.7] |
| v3p_noleak_sam | lidar_sam | bowl | 43 / 14 | 34.5 -> 30.4 | -4.2 [-15.9, 17.6] | -0.3 [-12.3, 12.7] |
| v3p_noleak_sam | lidar_sam | small (GT vol tertile 1) | 31 / 20 | 23.3 -> 25.9 | 2.6 [-19.5, 17.1] | -1.6 [-16.3, 12.3] |
| v3p_noleak_sam | lidar_sam | medium (tertile 2) | 31 / 20 | 13.2 -> 16.8 | 3.6 [-7.2, 11.2] | -1.9 [-8.6, 6.1] |
| v3p_noleak_sam | lidar_sam | large (tertile 3) | 31 / 20 | 18.9 -> 14.4 | -4.5 [-14.8, 6.9] | -0.1 [-7.1, 6.9] |
| v3p_noleak_sam | lidar_sam | thick (>= 15 mm) | 93 / 29 | 17.3 -> 17.3 | 0.0 [-8.1, 8.2] | -1.2 [-7.5, 5.8] |
| v3p_noleak_sam | lidar_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 34.5 -> 25.9 | -8.5 [-18.8, 16.1] | -0.7 [-9.8, 9.0] |
| v3p_noleak_sam | lidar_sam | mid height (tertile 2) | 31 / 17 | 17.3 -> 16.8 | -0.5 [-11.2, 12.0] | -4.5 [-12.9, 5.0] |
| v3p_noleak_sam | lidar_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 14.3 -> 14.4 | 0.1 [-7.9, 9.5] | 1.6 [-6.5, 8.9] |
| v3p_noanchornoise_sam | lidar_sam | all | 93 / 29 | 17.3 -> 17.5 | 0.3 [-8.3, 7.7] | -1.9 [-8.2, 5.0] |
| v3p_noanchornoise_sam | lidar_sam | plate | 50 / 15 | 12.3 -> 10.8 | -1.5 [-7.7, 6.0] | -1.5 [-7.7, 4.9] |
| v3p_noanchornoise_sam | lidar_sam | bowl | 43 / 14 | 34.5 -> 26.6 | -7.9 [-17.5, 13.2] | -2.4 [-14.2, 10.1] |
| v3p_noanchornoise_sam | lidar_sam | small (GT vol tertile 1) | 31 / 20 | 23.3 -> 24.5 | 1.2 [-19.6, 12.9] | -4.1 [-17.9, 8.6] |
| v3p_noanchornoise_sam | lidar_sam | medium (tertile 2) | 31 / 20 | 13.2 -> 14.6 | 1.3 [-7.3, 12.0] | -1.4 [-8.6, 7.5] |
| v3p_noanchornoise_sam | lidar_sam | large (tertile 3) | 31 / 20 | 18.9 -> 13.3 | -5.6 [-14.1, 6.7] | -0.3 [-7.2, 6.7] |
| v3p_noanchornoise_sam | lidar_sam | thick (>= 15 mm) | 93 / 29 | 17.3 -> 17.5 | 0.3 [-8.3, 7.7] | -1.9 [-8.2, 5.0] |
| v3p_noanchornoise_sam | lidar_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 34.5 -> 24.5 | -10.0 [-18.7, 12.9] | -2.6 [-11.4, 7.4] |
| v3p_noanchornoise_sam | lidar_sam | mid height (tertile 2) | 31 / 17 | 17.3 -> 17.5 | 0.3 [-10.8, 10.6] | -5.4 [-14.1, 4.2] |
| v3p_noanchornoise_sam | lidar_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 14.3 -> 13.3 | -1.0 [-7.4, 10.0] | 2.3 [-6.4, 10.1] |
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
| td_sam | lidar_sam | all | 93 / 29 | 17.3 -> 16.0 | -1.2 [-6.4, 4.5] | -0.2 [-3.7, 3.1] |
| td_sam | lidar_sam | plate | 50 / 15 | 12.3 -> 8.0 | -4.3 [-9.6, 3.6] | -2.1 [-7.7, 3.2] |
| td_sam | lidar_sam | bowl | 43 / 14 | 34.5 -> 34.0 | -0.5 [-4.5, 10.5] | 2.0 [-1.4, 5.2] |
| td_sam | lidar_sam | small (GT vol tertile 1) | 31 / 20 | 23.3 -> 23.1 | -0.2 [-10.5, 12.8] | -0.2 [-7.1, 5.8] |
| td_sam | lidar_sam | medium (tertile 2) | 31 / 20 | 13.2 -> 7.5 | -5.8 [-10.5, 7.6] | -0.9 [-5.2, 4.5] |
| td_sam | lidar_sam | large (tertile 3) | 31 / 20 | 18.9 -> 16.0 | -2.8 [-10.0, 6.1] | 0.5 [-2.2, 2.8] |
| td_sam | lidar_sam | thick (>= 15 mm) | 93 / 29 | 17.3 -> 16.0 | -1.2 [-6.4, 4.5] | -0.2 [-3.7, 3.1] |
| td_sam | lidar_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 34.5 -> 24.7 | -9.8 [-17.1, 14.1] | 1.1 [-4.5, 6.3] |
| td_sam | lidar_sam | mid height (tertile 2) | 31 / 17 | 17.3 -> 15.0 | -2.3 [-9.9, 5.0] | -3.2 [-7.6, 1.1] |
| td_sam | lidar_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 14.3 -> 14.2 | -0.1 [-7.2, 7.0] | 1.6 [-3.0, 6.3] |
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
| v3p_gt | lidar_sam | all | 93 / 29 | 17.3 -> 17.6 | 0.3 [-9.2, 7.4] | -1.8 [-7.9, 4.3] |
| v3p_gt | lidar_sam | plate | 50 / 15 | 12.3 -> 10.8 | -1.5 [-8.5, 6.5] | -1.8 [-8.6, 5.1] |
| v3p_gt | lidar_sam | bowl | 43 / 14 | 34.5 -> 25.3 | -9.2 [-18.0, 12.1] | -1.9 [-12.1, 8.2] |
| v3p_gt | lidar_sam | small (GT vol tertile 1) | 31 / 20 | 23.3 -> 23.0 | -0.3 [-21.5, 11.4] | -4.6 [-18.1, 6.7] |
| v3p_gt | lidar_sam | medium (tertile 2) | 31 / 20 | 13.2 -> 15.6 | 2.4 [-7.0, 9.9] | -0.8 [-8.9, 9.1] |
| v3p_gt | lidar_sam | large (tertile 3) | 31 / 20 | 18.9 -> 13.9 | -5.0 [-14.2, 8.2] | -0.1 [-6.8, 6.3] |
| v3p_gt | lidar_sam | thick (>= 15 mm) | 93 / 29 | 17.3 -> 17.6 | 0.3 [-9.2, 7.4] | -1.8 [-7.9, 4.3] |
| v3p_gt | lidar_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 34.5 -> 22.3 | -12.1 [-23.1, 10.0] | -3.8 [-12.7, 3.8] |
| v3p_gt | lidar_sam | mid height (tertile 2) | 31 / 17 | 17.3 -> 15.7 | -1.6 [-10.4, 11.5] | -3.7 [-10.8, 5.1] |
| v3p_gt | lidar_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 14.3 -> 14.1 | -0.2 [-7.5, 10.5] | 2.0 [-6.7, 9.6] |
| v3p_g16_gt | lidar_sam | all | 93 / 29 | 17.3 -> 16.7 | -0.5 [-10.2, 8.0] | -3.2 [-10.4, 3.6] |
| v3p_g16_gt | lidar_sam | plate | 50 / 15 | 12.3 -> 14.2 | 1.9 [-7.9, 11.1] | 2.0 [-5.9, 9.9] |
| v3p_g16_gt | lidar_sam | bowl | 43 / 14 | 34.5 -> 21.2 | -13.3 [-23.0, 10.4] | -9.4 [-21.0, 2.2] |
| v3p_g16_gt | lidar_sam | small (GT vol tertile 1) | 31 / 20 | 23.3 -> 21.2 | -2.1 [-21.1, 10.8] | -6.4 [-18.6, 4.1] |
| v3p_g16_gt | lidar_sam | medium (tertile 2) | 31 / 20 | 13.2 -> 10.6 | -2.7 [-13.9, 19.7] | -0.8 [-12.1, 11.7] |
| v3p_g16_gt | lidar_sam | large (tertile 3) | 31 / 20 | 18.9 -> 19.2 | 0.4 [-13.4, 11.0] | -2.5 [-11.3, 5.4] |
| v3p_g16_gt | lidar_sam | thick (>= 15 mm) | 93 / 29 | 17.3 -> 16.7 | -0.5 [-10.2, 8.0] | -3.2 [-10.4, 3.6] |
| v3p_g16_gt | lidar_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 34.5 -> 21.8 | -12.7 [-22.1, 11.0] | -9.0 [-19.6, 1.5] |
| v3p_g16_gt | lidar_sam | mid height (tertile 2) | 31 / 17 | 17.3 -> 16.4 | -0.9 [-12.9, 15.3] | -4.3 [-13.3, 6.4] |
| v3p_g16_gt | lidar_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 14.3 -> 13.9 | -0.4 [-8.1, 11.8] | 3.6 [-5.9, 12.0] |
| v3p_g36_gt | lidar_sam | all | 93 / 29 | 17.3 -> 15.1 | -2.1 [-8.8, 3.0] | -3.7 [-8.6, 0.8] |
| v3p_g36_gt | lidar_sam | plate | 50 / 15 | 12.3 -> 9.3 | -3.1 [-8.9, 3.9] | -3.4 [-9.3, 2.5] |
| v3p_g36_gt | lidar_sam | bowl | 43 / 14 | 34.5 -> 24.9 | -9.6 [-15.7, 6.4] | -4.0 [-12.4, 2.6] |
| v3p_g36_gt | lidar_sam | small (GT vol tertile 1) | 31 / 20 | 23.3 -> 20.1 | -3.2 [-15.6, 8.5] | -3.9 [-13.7, 4.4] |
| v3p_g36_gt | lidar_sam | medium (tertile 2) | 31 / 20 | 13.2 -> 13.8 | 0.6 [-10.0, 5.8] | -4.1 [-11.0, 3.1] |
| v3p_g36_gt | lidar_sam | large (tertile 3) | 31 / 20 | 18.9 -> 10.5 | -8.4 [-15.3, 3.9] | -3.1 [-7.5, 0.6] |
| v3p_g36_gt | lidar_sam | thick (>= 15 mm) | 93 / 29 | 17.3 -> 15.1 | -2.1 [-8.8, 3.0] | -3.7 [-8.6, 0.8] |
| v3p_g36_gt | lidar_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 34.5 -> 22.5 | -12.0 [-22.0, 8.7] | -4.0 [-11.8, 2.5] |
| v3p_g36_gt | lidar_sam | mid height (tertile 2) | 31 / 17 | 17.3 -> 17.8 | 0.5 [-9.1, 7.9] | -5.6 [-12.6, 1.2] |
| v3p_g36_gt | lidar_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 14.3 -> 10.5 | -3.8 [-9.2, 4.9] | -1.4 [-7.3, 4.5] |
| v3p_noleak_gt | lidar_sam | all | 93 / 29 | 17.3 -> 17.9 | 0.6 [-9.3, 7.3] | -1.9 [-7.9, 4.3] |
| v3p_noleak_gt | lidar_sam | plate | 50 / 15 | 12.3 -> 10.8 | -1.5 [-8.4, 6.4] | -1.7 [-8.6, 5.2] |
| v3p_noleak_gt | lidar_sam | bowl | 43 / 14 | 34.5 -> 25.2 | -9.3 [-18.4, 11.7] | -2.0 [-12.3, 8.1] |
| v3p_noleak_gt | lidar_sam | small (GT vol tertile 1) | 31 / 20 | 23.3 -> 22.6 | -0.7 [-21.5, 11.5] | -4.6 [-18.2, 6.8] |
| v3p_noleak_gt | lidar_sam | medium (tertile 2) | 31 / 20 | 13.2 -> 15.2 | 2.0 [-7.5, 10.2] | -0.7 [-8.9, 9.3] |
| v3p_noleak_gt | lidar_sam | large (tertile 3) | 31 / 20 | 18.9 -> 13.9 | -5.0 [-13.9, 8.1] | -0.3 [-6.9, 5.9] |
| v3p_noleak_gt | lidar_sam | thick (>= 15 mm) | 93 / 29 | 17.3 -> 17.9 | 0.6 [-9.3, 7.3] | -1.9 [-7.9, 4.3] |
| v3p_noleak_gt | lidar_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 34.5 -> 22.4 | -12.1 [-22.8, 9.9] | -3.8 [-12.7, 3.8] |
| v3p_noleak_gt | lidar_sam | mid height (tertile 2) | 31 / 17 | 17.3 -> 15.4 | -1.9 [-10.8, 11.3] | -3.8 [-11.0, 5.0] |
| v3p_noleak_gt | lidar_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 14.3 -> 14.0 | -0.3 [-7.5, 10.4] | 2.0 [-6.8, 9.5] |
| v3p_noanchornoise_gt | lidar_sam | all | 93 / 29 | 17.3 -> 17.1 | -0.2 [-9.3, 7.2] | -2.4 [-8.8, 4.6] |
| v3p_noanchornoise_gt | lidar_sam | plate | 50 / 15 | 12.3 -> 11.1 | -1.2 [-8.2, 7.3] | -1.8 [-8.7, 5.2] |
| v3p_noanchornoise_gt | lidar_sam | bowl | 43 / 14 | 34.5 -> 26.0 | -8.5 [-18.9, 12.9] | -3.0 [-14.5, 9.0] |
| v3p_noanchornoise_gt | lidar_sam | small (GT vol tertile 1) | 31 / 20 | 23.3 -> 20.4 | -2.9 [-23.4, 12.8] | -5.3 [-19.0, 6.8] |
| v3p_noanchornoise_gt | lidar_sam | medium (tertile 2) | 31 / 20 | 13.2 -> 14.5 | 1.3 [-7.2, 11.2] | -1.5 [-9.3, 7.6] |
| v3p_noanchornoise_gt | lidar_sam | large (tertile 3) | 31 / 20 | 18.9 -> 14.6 | -4.3 [-13.4, 8.5] | -0.2 [-7.3, 6.8] |
| v3p_noanchornoise_gt | lidar_sam | thick (>= 15 mm) | 93 / 29 | 17.3 -> 17.1 | -0.2 [-9.3, 7.2] | -2.4 [-8.8, 4.6] |
| v3p_noanchornoise_gt | lidar_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 34.5 -> 20.4 | -14.1 [-21.7, 10.9] | -4.1 [-13.5, 5.9] |
| v3p_noanchornoise_gt | lidar_sam | mid height (tertile 2) | 31 / 17 | 17.3 -> 17.1 | -0.2 [-10.1, 10.5] | -5.4 [-13.6, 3.9] |
| v3p_noanchornoise_gt | lidar_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 14.3 -> 14.5 | 0.2 [-7.9, 10.8] | 2.4 [-6.4, 10.2] |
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
| td_gt | lidar_sam | all | 93 / 29 | 17.3 -> 16.3 | -1.0 [-6.4, 6.3] | -0.0 [-3.9, 3.7] |
| td_gt | lidar_sam | plate | 50 / 15 | 12.3 -> 8.4 | -3.9 [-10.1, 3.3] | -2.1 [-7.9, 3.8] |
| td_gt | lidar_sam | bowl | 43 / 14 | 34.5 -> 36.5 | 2.0 [-4.9, 12.4] | 2.3 [-2.1, 6.2] |
| td_gt | lidar_sam | small (GT vol tertile 1) | 31 / 20 | 23.3 -> 24.6 | 1.3 [-12.6, 9.4] | -1.4 [-9.4, 4.8] |
| td_gt | lidar_sam | medium (tertile 2) | 31 / 20 | 13.2 -> 8.7 | -4.5 [-10.5, 8.7] | -0.4 [-5.2, 5.5] |
| td_gt | lidar_sam | large (tertile 3) | 31 / 20 | 18.9 -> 14.2 | -4.7 [-10.1, 9.8] | 1.8 [-1.1, 4.2] |
| td_gt | lidar_sam | thick (>= 15 mm) | 93 / 29 | 17.3 -> 16.3 | -1.0 [-6.4, 6.3] | -0.0 [-3.9, 3.7] |
| td_gt | lidar_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 34.5 -> 25.3 | -9.2 [-19.6, 13.7] | 0.5 [-5.5, 6.5] |
| td_gt | lidar_sam | mid height (tertile 2) | 31 / 17 | 17.3 -> 16.1 | -1.2 [-10.4, 5.2] | -3.3 [-8.2, 1.4] |
| td_gt | lidar_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 14.3 -> 14.9 | 0.6 [-5.6, 8.2] | 2.7 [-2.1, 7.9] |
| td_sam | lidar_sam | all | 93 / 29 | 17.3 -> 16.0 | -1.2 [-6.4, 4.5] | -0.2 [-3.7, 3.1] |
| td_sam | lidar_sam | plate | 50 / 15 | 12.3 -> 8.0 | -4.3 [-9.6, 3.6] | -2.1 [-7.7, 3.2] |
| td_sam | lidar_sam | bowl | 43 / 14 | 34.5 -> 34.0 | -0.5 [-4.5, 10.5] | 2.0 [-1.4, 5.2] |
| td_sam | lidar_sam | small (GT vol tertile 1) | 31 / 20 | 23.3 -> 23.1 | -0.2 [-10.5, 12.8] | -0.2 [-7.1, 5.8] |
| td_sam | lidar_sam | medium (tertile 2) | 31 / 20 | 13.2 -> 7.5 | -5.8 [-10.5, 7.6] | -0.9 [-5.2, 4.5] |
| td_sam | lidar_sam | large (tertile 3) | 31 / 20 | 18.9 -> 16.0 | -2.8 [-10.0, 6.1] | 0.5 [-2.2, 2.8] |
| td_sam | lidar_sam | thick (>= 15 mm) | 93 / 29 | 17.3 -> 16.0 | -1.2 [-6.4, 4.5] | -0.2 [-3.7, 3.1] |
| td_sam | lidar_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 34.5 -> 24.7 | -9.8 [-17.1, 14.1] | 1.1 [-4.5, 6.3] |
| td_sam | lidar_sam | mid height (tertile 2) | 31 / 17 | 17.3 -> 15.0 | -2.3 [-9.9, 5.0] | -3.2 [-7.6, 1.1] |
| td_sam | lidar_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 14.3 -> 14.2 | -0.1 [-7.2, 7.0] | 1.6 [-3.0, 6.3] |
| td_sam | v3p_sam | all | 93 / 29 | 18.4 -> 16.0 | -2.4 [-10.0, 7.5] | 0.8 [-5.7, 6.8] |
| td_sam | v3p_sam | plate | 50 / 15 | 10.2 -> 8.0 | -2.2 [-6.4, 4.0] | -0.4 [-3.1, 2.3] |
| td_sam | v3p_sam | bowl | 43 / 14 | 29.1 -> 34.0 | 4.9 [-16.0, 17.7] | 2.2 [-11.2, 14.8] |
| td_sam | v3p_sam | small (GT vol tertile 1) | 31 / 20 | 27.5 -> 23.1 | -4.4 [-16.3, 18.7] | 1.1 [-12.3, 14.2] |
| td_sam | v3p_sam | medium (tertile 2) | 31 / 20 | 16.8 -> 7.5 | -9.3 [-15.7, 7.0] | 0.6 [-5.8, 6.9] |
| td_sam | v3p_sam | large (tertile 3) | 31 / 20 | 14.2 -> 16.0 | 1.8 [-6.7, 16.0] | 0.7 [-6.7, 8.1] |
| td_sam | v3p_sam | thick (>= 15 mm) | 93 / 29 | 18.4 -> 16.0 | -2.4 [-10.0, 7.5] | 0.8 [-5.7, 6.8] |
| td_sam | v3p_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 27.5 -> 24.7 | -2.8 [-18.3, 20.3] | 1.4 [-9.3, 12.3] |
| td_sam | v3p_sam | mid height (tertile 2) | 31 / 17 | 16.7 -> 15.0 | -1.8 [-15.4, 9.9] | 1.7 [-6.5, 8.5] |
| td_sam | v3p_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 14.8 -> 14.2 | -0.6 [-10.7, 5.8] | -0.7 [-7.7, 6.4] |
| td_gt | lidar_gt | all | 93 / 29 | 20.2 -> 16.3 | -3.9 [-8.6, 3.7] | 0.6 [-4.0, 5.7] |
| td_gt | lidar_gt | plate | 50 / 15 | 13.5 -> 8.4 | -5.1 [-11.9, 1.6] | -4.0 [-9.4, 1.0] |
| td_gt | lidar_gt | bowl | 43 / 14 | 34.2 -> 36.5 | 2.4 [-4.9, 14.8] | 5.9 [-0.5, 14.8] |
| td_gt | lidar_gt | small (GT vol tertile 1) | 31 / 20 | 22.0 -> 24.6 | 2.6 [-11.9, 12.3] | 2.2 [-6.9, 11.6] |
| td_gt | lidar_gt | medium (tertile 2) | 31 / 20 | 16.9 -> 8.7 | -8.2 [-14.6, 4.3] | -1.3 [-6.9, 5.3] |
| td_gt | lidar_gt | large (tertile 3) | 31 / 20 | 22.8 -> 14.2 | -8.6 [-13.5, 6.0] | 0.9 [-2.3, 3.3] |
| td_gt | lidar_gt | thick (>= 15 mm) | 93 / 29 | 20.2 -> 16.3 | -3.9 [-8.6, 3.7] | 0.6 [-4.0, 5.7] |
| td_gt | lidar_gt | flat (height tertile 1, <= 35 mm) | 31 / 20 | 28.3 -> 25.3 | -3.0 [-17.0, 22.1] | 3.8 [-4.6, 14.3] |
| td_gt | lidar_gt | mid height (tertile 2) | 31 / 17 | 20.2 -> 16.1 | -4.1 [-11.0, 4.0] | -2.6 [-7.2, 3.5] |
| td_gt | lidar_gt | tall (height tertile 3, > 39 mm) | 31 / 19 | 17.6 -> 14.9 | -2.7 [-8.7, 4.1] | 0.5 [-3.3, 3.7] |
| td_gt | v3p_gt | all | 93 / 29 | 17.6 -> 16.3 | -1.3 [-7.7, 10.1] | 1.8 [-3.6, 7.3] |
| td_gt | v3p_gt | plate | 50 / 15 | 10.8 -> 8.4 | -2.4 [-5.4, 3.2] | -0.3 [-3.0, 2.5] |
| td_gt | v3p_gt | bowl | 43 / 14 | 25.3 -> 36.5 | 11.2 [-7.7, 20.9] | 4.2 [-6.8, 15.7] |
| td_gt | v3p_gt | small (GT vol tertile 1) | 31 / 20 | 23.0 -> 24.6 | 1.6 [-8.0, 18.6] | 3.2 [-7.1, 14.4] |
| td_gt | v3p_gt | medium (tertile 2) | 31 / 20 | 15.6 -> 8.7 | -6.9 [-12.7, 9.3] | 0.3 [-7.0, 7.2] |
| td_gt | v3p_gt | large (tertile 3) | 31 / 20 | 13.9 -> 14.2 | 0.3 [-7.7, 20.8] | 1.9 [-5.0, 9.1] |
| td_gt | v3p_gt | thick (>= 15 mm) | 93 / 29 | 17.6 -> 16.3 | -1.3 [-7.7, 10.1] | 1.8 [-3.6, 7.3] |
| td_gt | v3p_gt | flat (height tertile 1, <= 35 mm) | 31 / 20 | 22.3 -> 25.3 | 3.0 [-12.8, 26.0] | 4.4 [-5.1, 15.1] |
| td_gt | v3p_gt | mid height (tertile 2) | 31 / 17 | 15.7 -> 16.1 | 0.4 [-16.4, 11.1] | 0.4 [-6.8, 6.1] |
| td_gt | v3p_gt | tall (height tertile 3, > 39 mm) | 31 / 19 | 14.1 -> 14.9 | 0.8 [-8.6, 7.9] | 0.6 [-5.8, 7.8] |
| v3p_noanchornoise_sam | v3p_sam | all | 93 / 29 | 18.4 -> 17.5 | -0.9 [-3.6, 1.5] | -0.9 [-3.0, 0.6] |
| v3p_noanchornoise_sam | v3p_sam | plate | 50 / 15 | 10.2 -> 10.8 | 0.6 [-2.6, 2.3] | 0.1 [-1.0, 1.6] |
| v3p_noanchornoise_sam | v3p_sam | bowl | 43 / 14 | 29.1 -> 26.6 | -2.4 [-7.0, 1.0] | -2.2 [-6.6, 0.3] |
| v3p_noanchornoise_sam | v3p_sam | small (GT vol tertile 1) | 31 / 20 | 27.5 -> 24.5 | -3.0 [-8.7, 1.8] | -2.8 [-9.2, 0.7] |
| v3p_noanchornoise_sam | v3p_sam | medium (tertile 2) | 31 / 20 | 16.8 -> 14.6 | -2.2 [-5.7, 1.8] | 0.1 [-1.5, 2.5] |
| v3p_noanchornoise_sam | v3p_sam | large (tertile 3) | 31 / 20 | 14.2 -> 13.3 | -0.9 [-2.1, 1.9] | -0.1 [-1.1, 0.9] |
| v3p_noanchornoise_sam | v3p_sam | thick (>= 15 mm) | 93 / 29 | 18.4 -> 17.5 | -0.9 [-3.6, 1.5] | -0.9 [-3.0, 0.6] |
| v3p_noanchornoise_sam | v3p_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 27.5 -> 24.5 | -3.0 [-10.7, 2.7] | -2.3 [-7.7, 1.0] |
| v3p_noanchornoise_sam | v3p_sam | mid height (tertile 2) | 31 / 17 | 16.7 -> 17.5 | 0.8 [-2.3, 2.1] | -0.5 [-1.4, 0.3] |
| v3p_noanchornoise_sam | v3p_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 14.8 -> 13.3 | -1.5 [-8.1, 2.3] | 0.0 [-1.9, 2.0] |
| v3p_g16_sam | v3p_sam | all | 93 / 29 | 18.4 -> 17.4 | -1.0 [-6.8, 12.1] | 1.2 [-4.4, 7.2] |
| v3p_g16_sam | v3p_sam | plate | 50 / 15 | 10.2 -> 15.4 | 5.2 [-2.9, 19.3] | 8.1 [1.5, 16.1] |
| v3p_g16_sam | v3p_sam | bowl | 43 / 14 | 29.1 -> 22.3 | -6.7 [-15.7, 9.5] | -6.8 [-15.0, 0.4] |
| v3p_g16_sam | v3p_sam | small (GT vol tertile 1) | 31 / 20 | 27.5 -> 24.1 | -3.4 [-11.5, 13.2] | -1.6 [-12.1, 6.6] |
| v3p_g16_sam | v3p_sam | medium (tertile 2) | 31 / 20 | 16.8 -> 15.1 | -1.7 [-11.1, 21.0] | 4.4 [-4.2, 14.1] |
| v3p_g16_sam | v3p_sam | large (tertile 3) | 31 / 20 | 14.2 -> 16.5 | 2.3 [-5.6, 14.9] | 0.9 [-4.4, 7.6] |
| v3p_g16_sam | v3p_sam | thick (>= 15 mm) | 93 / 29 | 18.4 -> 17.4 | -1.0 [-6.8, 12.1] | 1.2 [-4.4, 7.2] |
| v3p_g16_sam | v3p_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 27.5 -> 24.1 | -3.4 [-18.4, 11.2] | -5.0 [-14.3, 3.8] |
| v3p_g16_sam | v3p_sam | mid height (tertile 2) | 31 / 17 | 16.7 -> 13.7 | -3.1 [-11.1, 9.9] | 0.4 [-6.3, 8.6] |
| v3p_g16_sam | v3p_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 14.8 -> 22.1 | 7.3 [-5.2, 25.0] | 8.2 [0.3, 16.9] |
| v3p_g36_sam | v3p_sam | all | 93 / 29 | 18.4 -> 15.7 | -2.8 [-7.6, 1.8] | -2.9 [-7.5, 0.7] |
| v3p_g36_sam | v3p_sam | plate | 50 / 15 | 10.2 -> 8.8 | -1.4 [-5.9, 1.7] | -2.6 [-4.8, -0.5] |
| v3p_g36_sam | v3p_sam | bowl | 43 / 14 | 29.1 -> 25.1 | -4.0 [-14.1, 9.1] | -3.3 [-13.6, 4.2] |
| v3p_g36_sam | v3p_sam | small (GT vol tertile 1) | 31 / 20 | 27.5 -> 20.4 | -7.1 [-11.3, 13.9] | -1.4 [-10.7, 7.6] |
| v3p_g36_sam | v3p_sam | medium (tertile 2) | 31 / 20 | 16.8 -> 12.5 | -4.3 [-11.2, 2.1] | -3.8 [-8.6, 0.2] |
| v3p_g36_sam | v3p_sam | large (tertile 3) | 31 / 20 | 14.2 -> 11.3 | -2.9 [-9.8, 2.0] | -3.6 [-9.5, 0.7] |
| v3p_g36_sam | v3p_sam | thick (>= 15 mm) | 93 / 29 | 18.4 -> 15.7 | -2.8 [-7.6, 1.8] | -2.9 [-7.5, 0.7] |
| v3p_g36_sam | v3p_sam | flat (height tertile 1, <= 35 mm) | 31 / 20 | 27.5 -> 23.5 | -4.0 [-13.0, 9.1] | -3.8 [-11.9, 2.3] |
| v3p_g36_sam | v3p_sam | mid height (tertile 2) | 31 / 17 | 16.7 -> 18.7 | 2.0 [-8.2, 7.5] | -0.6 [-6.1, 4.5] |
| v3p_g36_sam | v3p_sam | tall (height tertile 3, > 39 mm) | 31 / 19 | 14.8 -> 11.8 | -3.0 [-11.1, 2.0] | -4.4 [-10.1, 0.4] |