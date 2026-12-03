### post hoc: R0 aligned to the GT frame: lidar (29 scenes, 93 items present in every arm)

| arm | strict APE % | signed bias % | delta vs B | APE gap closed (B->P) | signed-bias gap closed (B->P) | pose t mm (final) | pose r deg (final) | pose t gap closed | depth med abs mm | refused | arm s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ident | 20.2 [13.0, 30.1] | 17.6 [6.7, 30.1] | n/a |  |  | 1.04 [0.80, 1.33] | 0.32 [0.30, 0.36] |  | 1.40 [1.36, 1.59] | 0 | 0 |
| oracle_pose | 14.6 [10.6, 20.9] | 13.0 [8.5, 20.3] | -5.5 [-12.2, 0.5] |  |  | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 | 1.40 [1.36, 1.59] | 0 | 0 |
| b_aligned | 17.0 [13.4, 22.1] | 15.7 [9.6, 21.7] | -3.2 [-9.9, 2.4] | 0.58 [-2.22, 1.77] | 0.40 [-4.97, 3.64] | 1.04 [0.80, 1.33] | 0.32 [0.30, 0.36] | 0.00 | 1.40 [1.36, 1.59] | 0 | 0 |

### post hoc: R0 aligned to the GT frame: v3b_nom (29 scenes, 93 items present in every arm)

| arm | strict APE % | signed bias % | delta vs B | APE gap closed (B->P) | signed-bias gap closed (B->P) | pose t mm (final) | pose r deg (final) | pose t gap closed | depth med abs mm | refused | arm s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ident | 17.1 [11.5, 26.5] | 13.5 [6.4, 19.8] | n/a |  |  | 1.87 [1.69, 2.52] | 0.64 [0.56, 0.73] |  | 1.64 [1.58, 1.89] | 0 | 1 |
| oracle_pose | 14.7 [10.6, 19.0] | 2.8 [-1.2, 9.4] | -2.3 [-9.3, 3.3] |  |  | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 | 1.64 [1.58, 1.89] | 0 | 0 |
| b_aligned | 15.7 [11.7, 23.2] | 11.4 [6.7, 18.5] | -1.3 [-5.8, 4.9] | 0.57 [-6.10, 7.68] | 0.19 [-1.27, 0.51] | 1.87 [1.69, 2.52] | 0.64 [0.56, 0.73] | -0.00 | 1.64 [1.58, 1.89] | 0 | 0 |

### post hoc: R0 aligned to the GT frame: lidclean (29 scenes, 93 items present in every arm)

| arm | strict APE % | signed bias % | delta vs B | APE gap closed (B->P) | signed-bias gap closed (B->P) | pose t mm (final) | pose r deg (final) | pose t gap closed | depth med abs mm | refused | arm s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ident | 13.5 [9.2, 20.9] | 9.2 [-1.0, 18.6] | n/a |  |  | 0.21 [0.17, 0.30] | 0.07 [0.05, 0.10] |  | 0.00 [0.00, 0.00] | 0 | 0 |
| oracle_pose | 10.6 [7.3, 13.7] | 2.5 [-2.9, 10.4] | -2.9 [-10.7, 2.7] |  |  | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 | 0.00 [0.00, 0.00] | 0 | 0 |
| b_aligned | 10.7 [7.8, 13.3] | 5.8 [-3.5, 11.5] | -2.8 [-10.4, 1.3] | 0.98 [-3.93, 5.35] | 0.51 [-1.95, 2.44] | 0.21 [0.17, 0.30] | 0.07 [0.05, 0.10] | 0.00 | 0.00 [0.00, 0.00] | 0 | 0 |
