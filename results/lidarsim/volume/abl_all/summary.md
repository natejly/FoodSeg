split=all (DEV = scene number % 4 in 0,1), 57 scenes common to all arms; GT-volume tertile cuts 30.3 / 46.6 mL; thin = vertical extent < 15 mm. APE %, median [95 % scene-clustered bootstrap CI].

| arm | n items / scenes | strict item median APE | per-name median APE | signed bias median % | dish median APE | dish signed median % | missed % |
|---|---|---|---|---|---|---|---|
| lidar_sam | 172 / 57 | 17.1 [12.9, 22.2] | 18.6 [13.5, 25.6] | 15.9 [10.2, 21.9] | 16.7 [8.4, 23.3] | 16.7 [8.4, 23.3] | 0.0 |
| v3p_sam | 172 / 57 | 16.6 [12.0, 22.5] | 17.0 [11.8, 23.0] | 7.3 [1.4, 15.5] | 15.8 [9.8, 22.3] | 9.0 [3.3, 21.0] | 0.0 |
| v3p_g16_sam | 172 / 57 | 17.5 [14.1, 23.6] | 19.8 [14.4, 24.6] | 1.7 [-5.4, 8.0] | 15.4 [12.7, 22.1] | 2.3 [-2.8, 12.2] | 0.0 |
| v3p_g36_sam | 172 / 57 | 14.7 [12.2, 19.6] | 14.3 [12.0, 20.3] | 5.7 [-0.4, 13.7] | 12.7 [9.8, 20.5] | 6.8 [1.3, 16.4] | 0.0 |
| v3p_noleak_sam | 172 / 57 | 16.7 [12.4, 22.6] | 17.3 [12.5, 23.2] | 8.4 [1.9, 15.9] | 15.9 [9.9, 22.4] | 9.0 [1.9, 21.1] | 0.0 |
| v3p_noanchornoise_sam | 172 / 57 | 17.7 [13.1, 22.3] | 17.9 [13.2, 22.7] | 7.2 [0.8, 14.8] | 17.2 [10.2, 21.6] | 9.5 [2.2, 19.5] | 0.0 |
| lidclean_sam | 172 / 57 | 13.0 [10.8, 17.0] | 13.6 [10.9, 18.5] | 8.3 [-1.4, 15.5] | 9.3 [7.7, 13.7] | 4.3 [-0.1, 13.7] | 0.0 |
| td_sam | 172 / 57 | 16.3 [12.2, 22.7] | 19.7 [14.0, 25.2] | 14.1 [7.9, 21.9] | 15.6 [8.8, 21.8] | 14.9 [7.9, 21.8] | 0.0 |
| lidar_gt | 172 / 57 | 18.0 [13.2, 23.5] | 20.4 [14.2, 28.4] | 15.5 [8.5, 23.2] | 18.6 [10.3, 23.3] | 18.6 [9.5, 23.3] | 0.0 |
| v3p_gt | 172 / 57 | 15.7 [12.7, 21.0] | 16.1 [12.6, 21.5] | 5.9 [-1.8, 14.7] | 16.6 [10.7, 20.9] | 8.5 [2.8, 18.6] | 0.0 |
| v3p_g16_gt | 172 / 57 | 17.1 [13.7, 21.7] | 16.7 [13.8, 21.5] | -0.9 [-7.8, 6.0] | 15.4 [13.7, 19.5] | 1.6 [-2.6, 10.3] | 0.0 |
| v3p_g36_gt | 172 / 57 | 14.6 [11.7, 18.6] | 14.4 [11.2, 20.4] | 6.7 [-0.3, 13.9] | 13.9 [9.4, 20.3] | 5.8 [2.5, 16.8] | 0.0 |
| v3p_noleak_gt | 172 / 57 | 15.4 [12.6, 20.7] | 15.5 [12.6, 21.9] | 5.8 [-1.7, 13.5] | 15.5 [10.9, 21.1] | 8.6 [3.2, 18.4] | 0.0 |
| v3p_noanchornoise_gt | 172 / 57 | 16.3 [13.8, 20.4] | 16.2 [13.5, 20.4] | 8.2 [-1.0, 14.6] | 15.1 [8.9, 20.5] | 8.4 [1.7, 16.9] | 0.0 |
| lidclean_gt | 172 / 57 | 13.2 [10.2, 17.7] | 13.5 [9.8, 18.9] | 9.1 [2.2, 17.1] | 9.0 [7.2, 13.9] | 7.9 [1.7, 13.9] | 0.0 |
| td_gt | 172 / 57 | 17.3 [12.2, 24.6] | 20.6 [14.4, 26.5] | 16.2 [8.8, 24.1] | 17.7 [12.4, 20.2] | 16.1 [9.5, 20.2] | 0.0 |

Paired differences (A - B; negative = A better), strict item APE, same (scene, GT item) rows:

| A | B | split | n items / scenes | median B -> A | delta of medians | mean per-item delta |
|---|---|---|---|---|---|---|
| v3p_sam | lidar_sam | all | 172 / 57 | 17.1 -> 16.6 | -0.5 [-5.1, 6.4] | -2.0 [-6.1, 2.1] |
| v3p_sam | lidar_sam | plate | 98 / 30 | 11.5 -> 10.1 | -1.4 [-4.6, 4.4] | -0.5 [-4.2, 3.1] |
| v3p_sam | lidar_sam | bowl | 74 / 27 | 35.2 -> 27.1 | -8.1 [-15.7, 6.2] | -4.1 [-12.1, 4.6] |
| v3p_sam | lidar_sam | small (GT vol tertile 1) | 58 / 36 | 20.2 -> 23.4 | 3.2 [-10.3, 14.6] | -1.6 [-10.7, 6.9] |
| v3p_sam | lidar_sam | medium (tertile 2) | 57 / 40 | 13.2 -> 13.6 | 0.4 [-5.0, 7.9] | -1.2 [-5.7, 3.4] |
| v3p_sam | lidar_sam | large (tertile 3) | 57 / 42 | 17.2 -> 12.7 | -4.5 [-11.9, 3.6] | -3.3 [-8.1, 1.3] |
| v3p_sam | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 10.7 | -3.4 [-12.8, 3.0] | -5.4 [-12.8, 3.0] |
| v3p_sam | lidar_sam | thick (>= 15 mm) | 169 / 57 | 17.2 -> 16.8 | -0.4 [-5.3, 7.0] | -2.0 [-6.1, 2.3] |
| v3p_sam | lidar_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 24.9 -> 25.3 | 0.3 [-13.0, 8.9] | -2.6 [-9.2, 4.0] |
| v3p_sam | lidar_sam | mid height (tertile 2) | 57 / 31 | 18.4 -> 16.7 | -1.6 [-9.0, 9.8] | -3.8 [-10.9, 3.7] |
| v3p_sam | lidar_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 8.9 -> 10.2 | 1.3 [-3.5, 5.7] | 0.3 [-3.3, 3.9] |
| v3p_g16_sam | lidar_sam | all | 172 / 57 | 17.1 -> 17.5 | 0.4 [-5.4, 8.3] | -0.3 [-5.5, 4.8] |
| v3p_g16_sam | lidar_sam | plate | 98 / 30 | 11.5 -> 15.1 | 3.6 [-1.7, 11.1] | 6.7 [1.6, 11.8] |
| v3p_g16_sam | lidar_sam | bowl | 74 / 27 | 35.2 -> 22.5 | -12.7 [-22.4, 4.0] | -9.6 [-18.3, -0.8] |
| v3p_g16_sam | lidar_sam | small (GT vol tertile 1) | 58 / 36 | 20.2 -> 23.1 | 2.8 [-11.0, 10.4] | -1.7 [-11.3, 6.9] |
| v3p_g16_sam | lidar_sam | medium (tertile 2) | 57 / 40 | 13.2 -> 15.7 | 2.4 [-7.7, 11.3] | 1.1 [-6.5, 9.1] |
| v3p_g16_sam | lidar_sam | large (tertile 3) | 57 / 42 | 17.2 -> 16.4 | -0.8 [-11.5, 7.9] | -0.4 [-6.9, 6.1] |
| v3p_g16_sam | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 8.4 | -5.7 [-11.6, 9.7] | -2.5 [-11.6, 9.7] |
| v3p_g16_sam | lidar_sam | thick (>= 15 mm) | 169 / 57 | 17.2 -> 17.6 | 0.4 [-5.8, 8.7] | -0.3 [-5.5, 4.9] |
| v3p_g16_sam | lidar_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 24.9 -> 21.5 | -3.4 [-18.5, 7.0] | -6.1 [-13.7, 1.5] |
| v3p_g16_sam | lidar_sam | mid height (tertile 2) | 57 / 31 | 18.4 -> 16.0 | -2.4 [-13.0, 11.4] | -1.6 [-10.3, 7.2] |
| v3p_g16_sam | lidar_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 8.9 -> 14.0 | 5.2 [-2.5, 14.2] | 6.8 [0.3, 13.3] |
| v3p_g36_sam | lidar_sam | all | 172 / 57 | 17.1 -> 14.7 | -2.4 [-6.2, 2.6] | -3.6 [-6.6, -0.8] |
| v3p_g36_sam | lidar_sam | plate | 98 / 30 | 11.5 -> 10.0 | -1.5 [-4.2, 3.4] | -2.4 [-5.9, 0.9] |
| v3p_g36_sam | lidar_sam | bowl | 74 / 27 | 35.2 -> 26.7 | -8.4 [-13.8, 1.9] | -5.2 [-10.4, -0.4] |
| v3p_g36_sam | lidar_sam | small (GT vol tertile 1) | 58 / 36 | 20.2 -> 20.0 | -0.3 [-9.2, 6.6] | -2.8 [-9.0, 3.1] |
| v3p_g36_sam | lidar_sam | medium (tertile 2) | 57 / 40 | 13.2 -> 12.3 | -0.9 [-6.7, 3.2] | -4.0 [-8.2, 0.0] |
| v3p_g36_sam | lidar_sam | large (tertile 3) | 57 / 42 | 17.2 -> 12.4 | -4.8 [-12.4, 3.2] | -4.1 [-7.3, -1.1] |
| v3p_g36_sam | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 10.4 | -3.7 [-5.8, -1.3] | -3.8 [-5.8, -1.3] |
| v3p_g36_sam | lidar_sam | thick (>= 15 mm) | 169 / 57 | 17.2 -> 15.5 | -1.7 [-6.3, 3.0] | -3.6 [-6.6, -0.7] |
| v3p_g36_sam | lidar_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 24.9 -> 22.2 | -2.7 [-13.9, 5.1] | -3.9 [-9.0, 0.8] |
| v3p_g36_sam | lidar_sam | mid height (tertile 2) | 57 / 31 | 18.4 -> 19.6 | 1.3 [-5.8, 7.2] | -3.4 [-7.9, 1.1] |
| v3p_g36_sam | lidar_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 8.9 -> 8.8 | -0.1 [-5.8, 3.1] | -3.5 [-7.4, -0.2] |
| v3p_noleak_sam | lidar_sam | all | 172 / 57 | 17.1 -> 16.7 | -0.5 [-5.0, 6.8] | -2.1 [-6.1, 2.1] |
| v3p_noleak_sam | lidar_sam | plate | 98 / 30 | 11.5 -> 10.3 | -1.2 [-4.0, 4.6] | -0.2 [-3.8, 3.5] |
| v3p_noleak_sam | lidar_sam | bowl | 74 / 27 | 35.2 -> 27.0 | -8.1 [-15.3, 6.9] | -4.5 [-12.3, 4.0] |
| v3p_noleak_sam | lidar_sam | small (GT vol tertile 1) | 58 / 36 | 20.2 -> 23.2 | 3.0 [-9.7, 14.6] | -1.1 [-9.9, 7.2] |
| v3p_noleak_sam | lidar_sam | medium (tertile 2) | 57 / 40 | 13.2 -> 13.1 | -0.1 [-6.1, 7.1] | -2.3 [-6.6, 2.3] |
| v3p_noleak_sam | lidar_sam | large (tertile 3) | 57 / 42 | 17.2 -> 14.0 | -3.2 [-11.4, 4.1] | -2.8 [-7.7, 1.9] |
| v3p_noleak_sam | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 10.9 | -3.2 [-13.9, 3.1] | -5.7 [-13.9, 3.1] |
| v3p_noleak_sam | lidar_sam | thick (>= 15 mm) | 169 / 57 | 17.2 -> 17.0 | -0.2 [-5.1, 7.4] | -2.0 [-6.1, 2.3] |
| v3p_noleak_sam | lidar_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 24.9 -> 26.0 | 1.1 [-12.7, 9.3] | -2.4 [-8.8, 4.2] |
| v3p_noleak_sam | lidar_sam | mid height (tertile 2) | 57 / 31 | 18.4 -> 16.8 | -1.6 [-9.1, 10.4] | -3.3 [-10.1, 4.1] |
| v3p_noleak_sam | lidar_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 8.9 -> 10.3 | 1.4 [-3.9, 5.5] | -0.6 [-4.5, 3.2] |
| v3p_noanchornoise_sam | lidar_sam | all | 172 / 57 | 17.1 -> 17.7 | 0.6 [-5.2, 6.2] | -2.4 [-6.7, 1.9] |
| v3p_noanchornoise_sam | lidar_sam | plate | 98 / 30 | 11.5 -> 10.9 | -0.6 [-4.0, 5.5] | 0.2 [-3.7, 4.2] |
| v3p_noanchornoise_sam | lidar_sam | bowl | 74 / 27 | 35.2 -> 26.3 | -8.9 [-16.6, 5.0] | -5.9 [-14.0, 2.9] |
| v3p_noanchornoise_sam | lidar_sam | small (GT vol tertile 1) | 58 / 36 | 20.2 -> 21.5 | 1.3 [-10.9, 11.7] | -3.2 [-12.4, 5.2] |
| v3p_noanchornoise_sam | lidar_sam | medium (tertile 2) | 57 / 40 | 13.2 -> 13.6 | 0.4 [-5.9, 8.1] | -0.8 [-5.6, 4.5] |
| v3p_noanchornoise_sam | lidar_sam | large (tertile 3) | 57 / 42 | 17.2 -> 13.2 | -4.0 [-11.4, 4.8] | -3.3 [-8.2, 1.4] |
| v3p_noanchornoise_sam | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 10.1 | -4.0 [-11.7, 5.9] | -4.3 [-11.7, 5.9] |
| v3p_noanchornoise_sam | lidar_sam | thick (>= 15 mm) | 169 / 57 | 17.2 -> 17.9 | 0.7 [-5.5, 6.6] | -2.4 [-6.7, 2.0] |
| v3p_noanchornoise_sam | lidar_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 24.9 -> 25.2 | 0.3 [-14.2, 9.0] | -3.8 [-10.5, 2.9] |
| v3p_noanchornoise_sam | lidar_sam | mid height (tertile 2) | 57 / 31 | 18.4 -> 17.8 | -0.5 [-10.1, 9.9] | -4.5 [-11.9, 3.3] |
| v3p_noanchornoise_sam | lidar_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 8.9 -> 10.9 | 2.0 [-3.4, 6.3] | 1.0 [-3.2, 5.0] |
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
| td_sam | lidar_sam | all | 172 / 57 | 17.1 -> 16.3 | -0.8 [-3.9, 4.0] | -0.4 [-2.9, 2.0] |
| td_sam | lidar_sam | plate | 98 / 30 | 11.5 -> 9.6 | -1.9 [-4.6, 3.6] | -0.4 [-3.6, 2.6] |
| td_sam | lidar_sam | bowl | 74 / 27 | 35.2 -> 30.8 | -4.4 [-10.6, 4.2] | -0.3 [-4.6, 3.4] |
| td_sam | lidar_sam | small (GT vol tertile 1) | 58 / 36 | 20.2 -> 21.6 | 1.4 [-7.0, 6.2] | -1.1 [-6.2, 3.6] |
| td_sam | lidar_sam | medium (tertile 2) | 57 / 40 | 13.2 -> 13.9 | 0.6 [-6.6, 5.0] | -1.2 [-4.5, 2.4] |
| td_sam | lidar_sam | large (tertile 3) | 57 / 42 | 17.2 -> 15.2 | -2.0 [-7.5, 5.9] | 1.1 [-1.0, 3.0] |
| td_sam | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 8.6 | -5.5 [-10.4, 4.5] | -3.8 [-10.4, 4.5] |
| td_sam | lidar_sam | thick (>= 15 mm) | 169 / 57 | 17.2 -> 16.5 | -0.7 [-4.1, 4.0] | -0.3 [-2.9, 2.2] |
| td_sam | lidar_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 24.9 -> 25.0 | 0.1 [-9.9, 8.1] | 1.4 [-2.5, 5.0] |
| td_sam | lidar_sam | mid height (tertile 2) | 57 / 31 | 18.4 -> 15.0 | -3.4 [-8.2, 2.9] | -2.6 [-6.5, 1.0] |
| td_sam | lidar_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 8.9 -> 10.3 | 1.4 [-4.4, 5.8] | 0.0 [-4.1, 3.7] |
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
| v3p_gt | lidar_sam | all | 172 / 57 | 17.1 -> 15.7 | -1.5 [-5.9, 4.3] | -2.7 [-6.6, 1.2] |
| v3p_gt | lidar_sam | plate | 98 / 30 | 11.5 -> 11.6 | 0.0 [-3.2, 5.4] | 0.1 [-3.9, 4.3] |
| v3p_gt | lidar_sam | bowl | 74 / 27 | 35.2 -> 24.5 | -10.7 [-17.9, 3.3] | -6.4 [-13.6, 0.7] |
| v3p_gt | lidar_sam | small (GT vol tertile 1) | 58 / 36 | 20.2 -> 21.0 | 0.7 [-11.6, 9.7] | -3.7 [-12.0, 3.9] |
| v3p_gt | lidar_sam | medium (tertile 2) | 57 / 40 | 13.2 -> 14.8 | 1.6 [-4.8, 5.4] | -1.8 [-6.9, 3.9] |
| v3p_gt | lidar_sam | large (tertile 3) | 57 / 42 | 17.2 -> 13.5 | -3.7 [-11.2, 5.7] | -2.6 [-7.6, 2.1] |
| v3p_gt | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 11.4 | -2.6 [-11.8, 2.3] | -5.0 [-11.8, 2.3] |
| v3p_gt | lidar_sam | thick (>= 15 mm) | 169 / 57 | 17.2 -> 16.1 | -1.1 [-6.0, 4.8] | -2.7 [-6.6, 1.4] |
| v3p_gt | lidar_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 24.9 -> 23.5 | -1.4 [-14.8, 8.2] | -4.4 [-10.7, 1.6] |
| v3p_gt | lidar_sam | mid height (tertile 2) | 57 / 31 | 18.4 -> 17.6 | -0.8 [-9.0, 8.3] | -3.4 [-9.7, 3.4] |
| v3p_gt | lidar_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 8.9 -> 11.1 | 2.3 [-3.5, 6.6] | -0.3 [-5.3, 4.5] |
| v3p_g16_gt | lidar_sam | all | 172 / 57 | 17.1 -> 17.1 | -0.1 [-5.5, 6.8] | -2.4 [-7.2, 2.3] |
| v3p_g16_gt | lidar_sam | plate | 98 / 30 | 11.5 -> 13.6 | 2.1 [-3.5, 8.4] | 3.9 [-1.2, 8.9] |
| v3p_g16_gt | lidar_sam | bowl | 74 / 27 | 35.2 -> 22.8 | -12.3 [-20.8, 1.9] | -10.8 [-18.7, -2.9] |
| v3p_g16_gt | lidar_sam | small (GT vol tertile 1) | 58 / 36 | 20.2 -> 20.8 | 0.6 [-12.7, 9.0] | -5.0 [-13.6, 2.8] |
| v3p_g16_gt | lidar_sam | medium (tertile 2) | 57 / 40 | 13.2 -> 17.4 | 4.1 [-6.9, 12.8] | 0.4 [-6.4, 7.3] |
| v3p_g16_gt | lidar_sam | large (tertile 3) | 57 / 42 | 17.2 -> 16.4 | -0.8 [-10.7, 8.4] | -2.5 [-8.9, 3.8] |
| v3p_g16_gt | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 8.0 | -6.0 [-13.0, 11.7] | -2.4 [-13.0, 11.7] |
| v3p_g16_gt | lidar_sam | thick (>= 15 mm) | 169 / 57 | 17.2 -> 17.4 | 0.2 [-5.9, 7.1] | -2.4 [-7.3, 2.4] |
| v3p_g16_gt | lidar_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 24.9 -> 18.0 | -6.9 [-22.4, 4.8] | -9.6 [-17.8, -1.3] |
| v3p_g16_gt | lidar_sam | mid height (tertile 2) | 57 / 31 | 18.4 -> 20.4 | 2.0 [-10.1, 12.2] | -2.1 [-9.9, 5.9] |
| v3p_g16_gt | lidar_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 8.9 -> 13.9 | 5.1 [-0.5, 11.6] | 4.6 [-0.4, 9.5] |
| v3p_g36_gt | lidar_sam | all | 172 / 57 | 17.1 -> 14.6 | -2.5 [-6.1, 1.8] | -3.5 [-6.4, -0.6] |
| v3p_g36_gt | lidar_sam | plate | 98 / 30 | 11.5 -> 9.5 | -2.0 [-4.0, 2.9] | -1.9 [-5.4, 1.6] |
| v3p_g36_gt | lidar_sam | bowl | 74 / 27 | 35.2 -> 26.5 | -8.7 [-14.9, 0.7] | -5.6 [-10.6, -1.0] |
| v3p_g36_gt | lidar_sam | small (GT vol tertile 1) | 58 / 36 | 20.2 -> 18.6 | -1.6 [-11.1, 5.5] | -3.9 [-10.0, 1.9] |
| v3p_g36_gt | lidar_sam | medium (tertile 2) | 57 / 40 | 13.2 -> 10.5 | -2.7 [-7.5, 2.4] | -3.4 [-7.6, 0.8] |
| v3p_g36_gt | lidar_sam | large (tertile 3) | 57 / 42 | 17.2 -> 13.2 | -4.0 [-10.8, 3.1] | -3.2 [-6.4, -0.1] |
| v3p_g36_gt | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 10.2 | -3.8 [-5.7, -1.5] | -3.9 [-5.7, -1.5] |
| v3p_g36_gt | lidar_sam | thick (>= 15 mm) | 169 / 57 | 17.2 -> 15.0 | -2.2 [-6.2, 2.2] | -3.5 [-6.5, -0.5] |
| v3p_g36_gt | lidar_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 24.9 -> 22.3 | -2.6 [-13.4, 4.8] | -3.6 [-8.5, 0.9] |
| v3p_g36_gt | lidar_sam | mid height (tertile 2) | 57 / 31 | 18.4 -> 18.5 | 0.1 [-6.7, 6.0] | -4.1 [-8.6, 0.6] |
| v3p_g36_gt | lidar_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 8.9 -> 8.9 | 0.1 [-5.1, 3.0] | -2.9 [-6.9, 1.1] |
| v3p_noleak_gt | lidar_sam | all | 172 / 57 | 17.1 -> 15.4 | -1.8 [-6.2, 4.4] | -2.7 [-6.6, 1.2] |
| v3p_noleak_gt | lidar_sam | plate | 98 / 30 | 11.5 -> 11.6 | 0.1 [-3.2, 5.3] | 0.2 [-3.9, 4.4] |
| v3p_noleak_gt | lidar_sam | bowl | 74 / 27 | 35.2 -> 24.6 | -10.5 [-18.1, 3.3] | -6.6 [-13.7, 0.6] |
| v3p_noleak_gt | lidar_sam | small (GT vol tertile 1) | 58 / 36 | 20.2 -> 20.2 | -0.0 [-12.1, 10.0] | -3.7 [-12.0, 4.0] |
| v3p_noleak_gt | lidar_sam | medium (tertile 2) | 57 / 40 | 13.2 -> 13.2 | 0.0 [-5.1, 5.0] | -1.8 [-6.9, 3.9] |
| v3p_noleak_gt | lidar_sam | large (tertile 3) | 57 / 42 | 17.2 -> 12.8 | -4.4 [-11.3, 5.5] | -2.7 [-7.5, 1.9] |
| v3p_noleak_gt | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 11.3 | -2.8 [-11.7, 2.2] | -5.1 [-11.7, 2.2] |
| v3p_noleak_gt | lidar_sam | thick (>= 15 mm) | 169 / 57 | 17.2 -> 15.5 | -1.7 [-6.3, 4.8] | -2.7 [-6.6, 1.3] |
| v3p_noleak_gt | lidar_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 24.9 -> 23.4 | -1.5 [-14.8, 8.4] | -4.3 [-10.5, 1.7] |
| v3p_noleak_gt | lidar_sam | mid height (tertile 2) | 57 / 31 | 18.4 -> 18.0 | -0.3 [-9.0, 8.1] | -3.4 [-9.7, 3.4] |
| v3p_noleak_gt | lidar_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 8.9 -> 11.5 | 2.7 [-3.7, 6.0] | -0.4 [-5.4, 4.4] |
| v3p_noanchornoise_gt | lidar_sam | all | 172 / 57 | 17.1 -> 16.3 | -0.8 [-5.4, 4.4] | -3.0 [-7.2, 1.3] |
| v3p_noanchornoise_gt | lidar_sam | plate | 98 / 30 | 11.5 -> 11.8 | 0.3 [-2.9, 6.5] | 0.3 [-3.8, 4.5] |
| v3p_noanchornoise_gt | lidar_sam | bowl | 74 / 27 | 35.2 -> 24.2 | -11.0 [-18.1, 3.7] | -7.4 [-15.2, 0.8] |
| v3p_noanchornoise_gt | lidar_sam | small (GT vol tertile 1) | 58 / 36 | 20.2 -> 20.1 | -0.1 [-11.9, 11.4] | -3.9 [-12.4, 4.0] |
| v3p_noanchornoise_gt | lidar_sam | medium (tertile 2) | 57 / 40 | 13.2 -> 15.2 | 1.9 [-4.2, 6.3] | -1.9 [-6.8, 3.3] |
| v3p_noanchornoise_gt | lidar_sam | large (tertile 3) | 57 / 42 | 17.2 -> 13.8 | -3.4 [-11.4, 5.5] | -3.2 [-8.3, 1.7] |
| v3p_noanchornoise_gt | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 10.2 | -3.9 [-11.2, 5.7] | -4.1 [-11.2, 5.7] |
| v3p_noanchornoise_gt | lidar_sam | thick (>= 15 mm) | 169 / 57 | 17.2 -> 16.5 | -0.7 [-5.6, 4.8] | -3.0 [-7.3, 1.4] |
| v3p_noanchornoise_gt | lidar_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 24.9 -> 22.5 | -2.4 [-16.1, 7.6] | -4.8 [-11.6, 2.0] |
| v3p_noanchornoise_gt | lidar_sam | mid height (tertile 2) | 57 / 31 | 18.4 -> 17.4 | -1.0 [-8.3, 8.4] | -4.1 [-10.8, 3.0] |
| v3p_noanchornoise_gt | lidar_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 8.9 -> 11.5 | 2.6 [-3.5, 7.0] | -0.1 [-5.0, 4.7] |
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
| td_gt | lidar_sam | all | 172 / 57 | 17.1 -> 17.3 | 0.2 [-3.2, 5.0] | -0.1 [-2.7, 2.5] |
| td_gt | lidar_sam | plate | 98 / 30 | 11.5 -> 9.6 | -1.9 [-4.7, 3.3] | -0.1 [-3.5, 3.2] |
| td_gt | lidar_sam | bowl | 74 / 27 | 35.2 -> 31.1 | -4.1 [-10.2, 5.1] | 0.0 [-4.4, 3.9] |
| td_gt | lidar_sam | small (GT vol tertile 1) | 58 / 36 | 20.2 -> 20.7 | 0.5 [-7.1, 6.5] | -2.0 [-7.4, 2.8] |
| td_gt | lidar_sam | medium (tertile 2) | 57 / 40 | 13.2 -> 13.8 | 0.6 [-5.4, 6.3] | -0.6 [-4.1, 3.2] |
| td_gt | lidar_sam | large (tertile 3) | 57 / 42 | 17.2 -> 14.2 | -3.0 [-7.3, 9.1] | 2.4 [0.0, 4.6] |
| td_gt | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 5.6 | -8.5 [-10.4, 4.1] | -4.9 [-10.4, 4.1] |
| td_gt | lidar_sam | thick (>= 15 mm) | 169 / 57 | 17.2 -> 17.3 | 0.1 [-3.4, 5.2] | 0.0 [-2.6, 2.7] |
| td_gt | lidar_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 24.9 -> 25.5 | 0.6 [-9.1, 8.1] | 1.0 [-3.0, 4.7] |
| td_gt | lidar_sam | mid height (tertile 2) | 57 / 31 | 18.4 -> 16.1 | -2.3 [-8.6, 3.1] | -3.0 [-6.7, 0.7] |
| td_gt | lidar_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 8.9 -> 11.0 | 2.2 [-2.6, 6.6] | 1.8 [-2.4, 5.8] |
| td_sam | lidar_sam | all | 172 / 57 | 17.1 -> 16.3 | -0.8 [-3.9, 4.0] | -0.4 [-2.9, 2.0] |
| td_sam | lidar_sam | plate | 98 / 30 | 11.5 -> 9.6 | -1.9 [-4.6, 3.6] | -0.4 [-3.6, 2.6] |
| td_sam | lidar_sam | bowl | 74 / 27 | 35.2 -> 30.8 | -4.4 [-10.6, 4.2] | -0.3 [-4.6, 3.4] |
| td_sam | lidar_sam | small (GT vol tertile 1) | 58 / 36 | 20.2 -> 21.6 | 1.4 [-7.0, 6.2] | -1.1 [-6.2, 3.6] |
| td_sam | lidar_sam | medium (tertile 2) | 57 / 40 | 13.2 -> 13.9 | 0.6 [-6.6, 5.0] | -1.2 [-4.5, 2.4] |
| td_sam | lidar_sam | large (tertile 3) | 57 / 42 | 17.2 -> 15.2 | -2.0 [-7.5, 5.9] | 1.1 [-1.0, 3.0] |
| td_sam | lidar_sam | thin (< 15 mm tall) | 3 / 3 | 14.1 -> 8.6 | -5.5 [-10.4, 4.5] | -3.8 [-10.4, 4.5] |
| td_sam | lidar_sam | thick (>= 15 mm) | 169 / 57 | 17.2 -> 16.5 | -0.7 [-4.1, 4.0] | -0.3 [-2.9, 2.2] |
| td_sam | lidar_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 24.9 -> 25.0 | 0.1 [-9.9, 8.1] | 1.4 [-2.5, 5.0] |
| td_sam | lidar_sam | mid height (tertile 2) | 57 / 31 | 18.4 -> 15.0 | -3.4 [-8.2, 2.9] | -2.6 [-6.5, 1.0] |
| td_sam | lidar_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 8.9 -> 10.3 | 1.4 [-4.4, 5.8] | 0.0 [-4.1, 3.7] |
| td_sam | v3p_sam | all | 172 / 57 | 16.6 -> 16.3 | -0.3 [-5.7, 5.5] | 1.7 [-2.5, 5.7] |
| td_sam | v3p_sam | plate | 98 / 30 | 10.1 -> 9.6 | -0.4 [-4.2, 4.5] | 0.1 [-2.9, 2.8] |
| td_sam | v3p_sam | bowl | 74 / 27 | 27.1 -> 30.8 | 3.7 [-7.1, 15.2] | 3.7 [-5.3, 12.3] |
| td_sam | v3p_sam | small (GT vol tertile 1) | 58 / 36 | 23.4 -> 21.6 | -1.8 [-13.0, 7.4] | 0.5 [-7.5, 8.7] |
| td_sam | v3p_sam | medium (tertile 2) | 57 / 40 | 13.6 -> 13.9 | 0.2 [-8.3, 4.3] | 0.0 [-4.9, 4.7] |
| td_sam | v3p_sam | large (tertile 3) | 57 / 42 | 12.7 -> 15.2 | 2.5 [-3.9, 12.2] | 4.5 [-0.7, 9.6] |
| td_sam | v3p_sam | thin (< 15 mm tall) | 3 / 3 | 10.7 -> 8.6 | -2.1 [-13.4, 10.9] | 1.6 [-13.4, 10.9] |
| td_sam | v3p_sam | thick (>= 15 mm) | 169 / 57 | 16.8 -> 16.5 | -0.2 [-6.0, 5.2] | 1.7 [-2.6, 5.8] |
| td_sam | v3p_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 25.3 -> 25.0 | -0.3 [-6.2, 17.5] | 4.1 [-3.0, 11.4] |
| td_sam | v3p_sam | mid height (tertile 2) | 57 / 31 | 16.7 -> 15.0 | -1.8 [-12.1, 7.8] | 1.2 [-5.6, 7.5] |
| td_sam | v3p_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 10.2 -> 10.3 | 0.1 [-5.0, 4.9] | -0.3 [-5.0, 3.8] |
| td_gt | lidar_gt | all | 172 / 57 | 18.0 -> 17.3 | -0.7 [-4.8, 4.4] | 0.5 [-2.5, 3.8] |
| td_gt | lidar_gt | plate | 98 / 30 | 11.3 -> 9.6 | -1.6 [-5.7, 2.5] | -1.7 [-4.8, 1.1] |
| td_gt | lidar_gt | bowl | 74 / 27 | 34.6 -> 31.1 | -3.5 [-9.7, 7.8] | 3.5 [-2.2, 9.5] |
| td_gt | lidar_gt | small (GT vol tertile 1) | 58 / 36 | 21.5 -> 20.7 | -0.8 [-10.0, 6.1] | -0.2 [-6.0, 5.9] |
| td_gt | lidar_gt | medium (tertile 2) | 57 / 40 | 15.5 -> 13.8 | -1.7 [-7.8, 3.7] | -1.3 [-5.1, 2.9] |
| td_gt | lidar_gt | large (tertile 3) | 57 / 42 | 15.5 -> 14.2 | -1.3 [-10.2, 9.2] | 3.1 [-0.2, 6.5] |
| td_gt | lidar_gt | thin (< 15 mm tall) | 3 / 3 | 12.2 -> 5.6 | -6.6 [-7.6, 6.2] | -2.7 [-7.6, 6.2] |
| td_gt | lidar_gt | thick (>= 15 mm) | 169 / 57 | 18.8 -> 17.3 | -1.4 [-5.1, 4.2] | 0.6 [-2.5, 3.9] |
| td_gt | lidar_gt | flat (height tertile 1, <= 34 mm) | 58 / 35 | 23.5 -> 25.5 | 2.0 [-9.0, 10.0] | 3.1 [-2.2, 9.0] |
| td_gt | lidar_gt | mid height (tertile 2) | 57 / 31 | 19.2 -> 16.1 | -3.1 [-10.1, 2.8] | -1.5 [-5.4, 2.8] |
| td_gt | lidar_gt | tall (height tertile 3, > 41 mm) | 57 / 34 | 9.7 -> 11.0 | 1.3 [-3.9, 5.7] | 0.0 [-4.2, 3.3] |
| td_gt | v3p_gt | all | 172 / 57 | 15.7 -> 17.3 | 1.7 [-3.3, 7.1] | 2.6 [-0.9, 6.4] |
| td_gt | v3p_gt | plate | 98 / 30 | 11.6 -> 9.6 | -1.9 [-5.2, 2.6] | -0.3 [-3.3, 2.3] |
| td_gt | v3p_gt | bowl | 74 / 27 | 24.5 -> 31.1 | 6.6 [-1.7, 17.5] | 6.4 [-0.9, 14.1] |
| td_gt | v3p_gt | small (GT vol tertile 1) | 58 / 36 | 21.0 -> 20.7 | -0.2 [-7.6, 8.5] | 1.7 [-5.3, 8.8] |
| td_gt | v3p_gt | medium (tertile 2) | 57 / 40 | 14.8 -> 13.8 | -1.0 [-6.0, 6.1] | 1.2 [-3.0, 5.6] |
| td_gt | v3p_gt | large (tertile 3) | 57 / 42 | 13.5 -> 14.2 | 0.6 [-4.4, 15.1] | 5.0 [0.0, 10.0] |
| td_gt | v3p_gt | thin (< 15 mm tall) | 3 / 3 | 11.4 -> 5.6 | -5.8 [-12.7, 9.7] | 0.1 [-12.7, 9.7] |
| td_gt | v3p_gt | thick (>= 15 mm) | 169 / 57 | 16.1 -> 17.3 | 1.2 [-3.5, 7.3] | 2.7 [-0.9, 6.5] |
| td_gt | v3p_gt | flat (height tertile 1, <= 34 mm) | 58 / 35 | 23.5 -> 25.5 | 2.0 [-5.2, 19.1] | 5.4 [-1.7, 12.6] |
| td_gt | v3p_gt | mid height (tertile 2) | 57 / 31 | 17.6 -> 16.1 | -1.5 [-11.6, 9.0] | 0.4 [-5.5, 6.2] |
| td_gt | v3p_gt | tall (height tertile 3, > 41 mm) | 57 / 34 | 11.1 -> 11.0 | -0.1 [-4.1, 5.6] | 2.1 [-1.4, 5.5] |
| v3p_noanchornoise_sam | v3p_sam | all | 172 / 57 | 16.6 -> 17.7 | 1.1 [-1.7, 3.0] | -0.4 [-1.6, 0.7] |
| v3p_noanchornoise_sam | v3p_sam | plate | 98 / 30 | 10.1 -> 10.9 | 0.8 [-1.0, 3.2] | 0.7 [-0.3, 1.9] |
| v3p_noanchornoise_sam | v3p_sam | bowl | 74 / 27 | 27.1 -> 26.3 | -0.8 [-3.8, 0.8] | -1.9 [-4.4, -0.1] |
| v3p_noanchornoise_sam | v3p_sam | small (GT vol tertile 1) | 58 / 36 | 23.4 -> 21.5 | -1.9 [-4.4, 1.7] | -1.6 [-5.2, 0.6] |
| v3p_noanchornoise_sam | v3p_sam | medium (tertile 2) | 57 / 40 | 13.6 -> 13.6 | -0.0 [-3.1, 3.5] | 0.4 [-0.8, 2.0] |
| v3p_noanchornoise_sam | v3p_sam | large (tertile 3) | 57 / 42 | 12.7 -> 13.2 | 0.5 [-1.4, 3.8] | 0.0 [-0.7, 0.8] |
| v3p_noanchornoise_sam | v3p_sam | thin (< 15 mm tall) | 3 / 3 | 10.7 -> 10.1 | -0.6 [-0.6, 2.8] | 1.1 [-0.6, 2.8] |
| v3p_noanchornoise_sam | v3p_sam | thick (>= 15 mm) | 169 / 57 | 16.8 -> 17.9 | 1.2 [-1.8, 2.9] | -0.4 [-1.7, 0.7] |
| v3p_noanchornoise_sam | v3p_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 25.3 -> 25.2 | -0.1 [-3.0, 1.7] | -1.1 [-4.2, 0.9] |
| v3p_noanchornoise_sam | v3p_sam | mid height (tertile 2) | 57 / 31 | 16.7 -> 17.8 | 1.1 [-2.8, 3.9] | -0.7 [-2.0, 0.4] |
| v3p_noanchornoise_sam | v3p_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 10.2 -> 10.9 | 0.7 [-1.8, 2.9] | 0.6 [-0.6, 1.9] |
| v3p_g16_sam | v3p_sam | all | 172 / 57 | 16.6 -> 17.5 | 0.9 [-4.4, 7.1] | 1.7 [-2.0, 5.5] |
| v3p_g16_sam | v3p_sam | plate | 98 / 30 | 10.1 -> 15.1 | 5.0 [-1.1, 12.0] | 7.2 [3.0, 11.9] |
| v3p_g16_sam | v3p_sam | bowl | 74 / 27 | 27.1 -> 22.5 | -4.6 [-11.3, 0.7] | -5.6 [-10.9, -0.7] |
| v3p_g16_sam | v3p_sam | small (GT vol tertile 1) | 58 / 36 | 23.4 -> 23.1 | -0.4 [-7.0, 5.1] | -0.1 [-6.5, 5.0] |
| v3p_g16_sam | v3p_sam | medium (tertile 2) | 57 / 40 | 13.6 -> 15.7 | 2.0 [-7.2, 10.2] | 2.3 [-3.7, 8.6] |
| v3p_g16_sam | v3p_sam | large (tertile 3) | 57 / 42 | 12.7 -> 16.4 | 3.7 [-3.5, 9.5] | 3.0 [-1.2, 7.5] |
| v3p_g16_sam | v3p_sam | thin (< 15 mm tall) | 3 / 3 | 10.7 -> 8.4 | -2.3 [-5.2, 7.2] | 2.9 [-5.2, 7.2] |
| v3p_g16_sam | v3p_sam | thick (>= 15 mm) | 169 / 57 | 16.8 -> 17.6 | 0.8 [-4.6, 7.1] | 1.7 [-2.1, 5.5] |
| v3p_g16_sam | v3p_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 25.3 -> 21.5 | -3.7 [-9.7, 2.9] | -3.5 [-9.3, 2.0] |
| v3p_g16_sam | v3p_sam | mid height (tertile 2) | 57 / 31 | 16.7 -> 16.0 | -0.8 [-8.3, 8.6] | 2.2 [-2.7, 7.0] |
| v3p_g16_sam | v3p_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 10.2 -> 14.0 | 3.8 [-2.4, 13.3] | 6.5 [0.4, 12.7] |
| v3p_g36_sam | v3p_sam | all | 172 / 57 | 16.6 -> 14.7 | -1.9 [-6.0, 1.5] | -1.6 [-4.5, 1.2] |
| v3p_g36_sam | v3p_sam | plate | 98 / 30 | 10.1 -> 10.0 | -0.1 [-3.4, 2.3] | -1.9 [-3.5, -0.3] |
| v3p_g36_sam | v3p_sam | bowl | 74 / 27 | 27.1 -> 26.7 | -0.4 [-7.2, 9.0] | -1.1 [-7.8, 4.8] |
| v3p_g36_sam | v3p_sam | small (GT vol tertile 1) | 58 / 36 | 23.4 -> 20.0 | -3.4 [-9.4, 3.9] | -1.2 [-6.3, 4.2] |
| v3p_g36_sam | v3p_sam | medium (tertile 2) | 57 / 40 | 13.6 -> 12.3 | -1.3 [-8.6, 2.1] | -2.8 [-7.1, 0.9] |
| v3p_g36_sam | v3p_sam | large (tertile 3) | 57 / 42 | 12.7 -> 12.4 | -0.2 [-6.2, 2.5] | -0.7 [-4.3, 2.7] |
| v3p_g36_sam | v3p_sam | thin (< 15 mm tall) | 3 / 3 | 10.7 -> 10.4 | -0.3 [-4.4, 8.6] | 1.6 [-4.4, 8.6] |
| v3p_g36_sam | v3p_sam | thick (>= 15 mm) | 169 / 57 | 16.8 -> 15.5 | -1.2 [-6.1, 1.6] | -1.6 [-4.6, 1.2] |
| v3p_g36_sam | v3p_sam | flat (height tertile 1, <= 34 mm) | 58 / 35 | 25.3 -> 22.2 | -3.0 [-7.6, 8.2] | -1.2 [-6.0, 3.0] |
| v3p_g36_sam | v3p_sam | mid height (tertile 2) | 57 / 31 | 16.7 -> 19.6 | 2.9 [-5.8, 7.7] | 0.4 [-4.4, 5.0] |
| v3p_g36_sam | v3p_sam | tall (height tertile 3, > 41 mm) | 57 / 34 | 10.2 -> 8.8 | -1.4 [-6.0, 1.1] | -3.8 [-7.5, -0.8] |