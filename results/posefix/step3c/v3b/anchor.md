### lidar: 29 scenes, 93 items (93 predicted in all three arms, used for signed)

| arm | median strict APE % | median signed bias % | raw (frame) pose err mm | raw deg | rigid mm | rigid deg | plane tilt vs true up deg | plane offset mm (signed) | plane |offset| mm | gravity fallback |
|---|---|---|---|---|---|---|---|---|---|---|
| B | 20.2 [13.0, 30.1] | 17.6 [6.7, 30.1] | 13.1 [11.3, 18.5] | 2.13 [2.04, 2.51] | 1.04 [0.80, 1.33] | 0.32 [0.30, 0.36] | 1.03 [0.00, 1.43] | 0.82 [-3.48, 4.32] | 4.55 [3.51, 7.61] | 0.34 |
| B_grav | 14.0 [9.9, 20.2] | 12.1 [6.6, 20.2] | 11.2 [9.3, 15.5] | 1.78 [1.43, 2.20] | 1.04 [0.79, 1.33] | 0.32 [0.30, 0.36] | 0.74 [0.26, 1.15] | 1.70 [-2.01, 4.34] | 4.35 [3.14, 7.46] | 0.21 |
| P | 14.6 [10.6, 20.9] | 13.0 [8.5, 20.3] | 0.0 [0.0, 0.0] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.07 [0.05, 0.09] | 0.19 [0.07, 0.33] | 0.26 [0.19, 0.36] | 0.00 |

| paired (scene-clustered 95 % CI) | difference of medians |
|---|---|
| APE B_grav - B | -6.2 [-13.1, 0.7] |
| APE B_grav - P | -0.6 [-4.1, 4.4] |
| APE B - P | 5.5 [-0.5, 12.2] |
| signed B_grav - B | -5.4 [-13.9, 2.0] |
| signed B_grav - P | -0.8 [-5.2, 4.9] |
| signed B - P | 4.6 [-3.1, 12.9] |

Fraction of the B -> P gap closed by the anchor alone: signed bias 1.19 [-2.73, 7.14]; strict APE 1.12 [-0.88, 3.88].

### v3b_low: 29 scenes, 93 items (93 predicted in all three arms, used for signed)

| arm | median strict APE % | median signed bias % | raw (frame) pose err mm | raw deg | rigid mm | rigid deg | plane tilt vs true up deg | plane offset mm (signed) | plane |offset| mm | gravity fallback |
|---|---|---|---|---|---|---|---|---|---|---|
| B | 18.3 [11.5, 23.3] | 11.3 [4.4, 20.3] | 13.5 [11.4, 18.2] | 2.29 [2.07, 2.53] | 1.76 [1.55, 2.60] | 0.58 [0.55, 0.78] | 1.10 [0.00, 1.44] | -0.04 [-4.01, 2.53] | 4.25 [2.53, 8.39] | 0.34 |
| B_grav | 15.1 [11.2, 19.8] | 7.8 [1.0, 18.4] | 10.8 [9.1, 15.3] | 1.78 [1.50, 2.23] | 1.76 [1.55, 2.60] | 0.58 [0.55, 0.79] | 0.94 [0.37, 1.17] | 0.14 [-3.65, 3.22] | 4.36 [3.22, 7.13] | 0.17 |
| P | 12.7 [10.8, 19.5] | 0.9 [-5.3, 8.4] | 0.0 [0.0, 0.0] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.03 [0.02, 0.04] | 0.48 [0.35, 0.68] | 0.49 [0.37, 0.69] | 0.00 |

| paired (scene-clustered 95 % CI) | difference of medians |
|---|---|
| APE B_grav - B | -3.2 [-7.6, 2.4] |
| APE B_grav - P | 2.4 [-3.3, 5.6] |
| APE B - P | 5.6 [-2.5, 9.2] |
| signed B_grav - B | -3.5 [-12.3, 2.5] |
| signed B_grav - P | 6.9 [-0.2, 12.7] |
| signed B - P | 10.4 [3.1, 20.0] |

Fraction of the B -> P gap closed by the anchor alone: signed bias 0.34 [-0.41, 1.03]; strict APE 0.57 [-2.30, 3.98].

### v3b_nom: 29 scenes, 93 items (93 predicted in all three arms, used for signed)

| arm | median strict APE % | median signed bias % | raw (frame) pose err mm | raw deg | rigid mm | rigid deg | plane tilt vs true up deg | plane offset mm (signed) | plane |offset| mm | gravity fallback |
|---|---|---|---|---|---|---|---|---|---|---|
| B | 17.1 [11.5, 26.5] | 13.5 [6.4, 19.8] | 13.6 [11.5, 18.3] | 2.30 [2.05, 2.53] | 1.87 [1.69, 2.52] | 0.64 [0.56, 0.73] | 0.97 [0.00, 1.43] | -0.25 [-4.07, 2.82] | 4.46 [2.82, 8.61] | 0.38 |
| B_grav | 15.1 [10.3, 20.3] | 8.3 [2.4, 19.2] | 10.7 [9.2, 15.2] | 1.77 [1.52, 2.27] | 1.88 [1.69, 2.51] | 0.64 [0.56, 0.73] | 0.97 [0.36, 1.20] | 0.03 [-3.56, 3.11] | 4.64 [3.11, 7.23] | 0.17 |
| P | 14.7 [10.6, 19.0] | 2.8 [-1.2, 9.4] | 0.0 [0.0, 0.0] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.05 [0.03, 0.07] | 0.46 [0.36, 0.64] | 0.50 [0.39, 0.68] | 0.00 |

| paired (scene-clustered 95 % CI) | difference of medians |
|---|---|
| APE B_grav - B | -1.9 [-7.1, 3.7] |
| APE B_grav - P | 0.4 [-4.1, 4.6] |
| APE B - P | 2.3 [-3.3, 9.3] |
| signed B_grav - B | -5.2 [-9.9, 2.2] |
| signed B_grav - P | 5.5 [0.0, 11.0] |
| signed B - P | 10.7 [3.0, 16.5] |

Fraction of the B -> P gap closed by the anchor alone: signed bias 0.48 [-0.45, 1.00]; strict APE 0.84 [-9.60, 8.40].

### v3b_high: 29 scenes, 93 items (93 predicted in all three arms, used for signed)

| arm | median strict APE % | median signed bias % | raw (frame) pose err mm | raw deg | rigid mm | rigid deg | plane tilt vs true up deg | plane offset mm (signed) | plane |offset| mm | gravity fallback |
|---|---|---|---|---|---|---|---|---|---|---|
| B | 20.9 [15.1, 31.0] | 13.9 [7.9, 24.3] | 13.4 [11.6, 18.5] | 2.21 [2.00, 2.55] | 1.83 [1.66, 2.48] | 0.74 [0.53, 0.87] | 0.85 [0.00, 1.29] | -1.44 [-2.65, 3.45] | 5.02 [2.65, 7.32] | 0.45 |
| B_grav | 19.9 [15.0, 30.9] | 12.0 [4.3, 23.6] | 10.3 [9.3, 15.2] | 1.77 [1.52, 2.33] | 1.83 [1.66, 2.48] | 0.74 [0.53, 0.87] | 0.91 [0.40, 1.28] | 1.17 [-2.41, 2.94] | 5.71 [2.70, 7.67] | 0.14 |
| P | 20.2 [14.6, 27.8] | 13.4 [2.8, 24.1] | 0.0 [0.0, 0.0] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.13 [0.08, 0.22] | 0.64 [0.26, 1.30] | 0.72 [0.59, 1.30] | 0.00 |

| paired (scene-clustered 95 % CI) | difference of medians |
|---|---|
| APE B_grav - B | -0.9 [-5.7, 7.0] |
| APE B_grav - P | -0.3 [-5.1, 7.0] |
| APE B - P | 0.6 [-7.3, 7.0] |
| signed B_grav - B | -1.9 [-10.5, 4.8] |
| signed B_grav - P | -1.4 [-6.2, 6.9] |
| signed B - P | 0.5 [-6.5, 11.5] |

Fraction of the B -> P gap closed by the anchor alone: signed bias 3.69 [-8.83, 9.79]; strict APE 1.50 [-11.69, 8.15].

### lidclean: 29 scenes, 93 items (93 predicted in all three arms, used for signed)

| arm | median strict APE % | median signed bias % | raw (frame) pose err mm | raw deg | rigid mm | rigid deg | plane tilt vs true up deg | plane offset mm (signed) | plane |offset| mm | gravity fallback |
|---|---|---|---|---|---|---|---|---|---|---|
| B | 13.5 [9.2, 20.9] | 9.2 [-1.0, 18.6] | 13.4 [11.1, 18.3] | 2.09 [1.99, 2.52] | 0.21 [0.17, 0.30] | 0.07 [0.05, 0.10] | 1.00 [0.00, 1.44] | 0.94 [-2.06, 3.62] | 4.39 [2.98, 7.26] | 0.34 |
| B_grav | 10.8 [7.9, 14.5] | 7.1 [-3.2, 14.4] | 10.8 [9.3, 15.3] | 1.71 [1.41, 2.21] | 0.21 [0.17, 0.30] | 0.07 [0.05, 0.10] | 0.89 [0.31, 1.14] | 1.45 [-1.71, 3.80] | 4.43 [2.87, 6.64] | 0.17 |
| P | 10.6 [7.3, 13.7] | 2.5 [-2.9, 10.4] | 0.0 [0.0, 0.0] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.01] | 0.14 [0.07, 0.21] | 0.14 [0.07, 0.21] | 0.00 |

| paired (scene-clustered 95 % CI) | difference of medians |
|---|---|
| APE B_grav - B | -2.7 [-9.3, 1.2] |
| APE B_grav - P | 0.2 [-3.1, 3.8] |
| APE B - P | 2.9 [-2.7, 10.7] |
| signed B_grav - B | -2.1 [-13.9, 3.6] |
| signed B_grav - P | 4.6 [-2.4, 7.7] |
| signed B - P | 6.7 [-0.7, 16.1] |

Fraction of the B -> P gap closed by the anchor alone: signed bias 0.31 [-2.17, 2.57]; strict APE 0.95 [-4.48, 5.13].
