# gravity-anchored condition, DEV (d vs B = vs the standard un-anchored B)

Scenes with every arm: 25 (scene-clustered bootstrap, 95 % CI). APE %, strict per-item (one row per scored GT item), per-name total, per-scan total. d = paired median difference (arm - reference; negative = better). gap closed = (B - arm) / (B - NP) on the per-item median.

| arm | per-item strict | d vs B | d vs NP | gap closed | per-name | d name vs B | per-scan | d scan vs B | item bias | s/scene |
|---|---|---|---|---|---|---|---|---|---|---|
| ident_grav | 13.6 [9.1, 18.3] | -1.4 [-8.3, 1.8] | 6.2 [2.2, 9.9] | 0.19 [-0.46, 0.67] | 13.0 [8.6, 17.6] | -0.8 [-7.5, 2.3] | 9.4 [3.5, 19.5] | -0.6 [-8.2, 7.0] | 8.7 [1.3, 15.8] | 105 |
| e_dn_grav | 12.1 [9.3, 15.8] | -2.9 [-9.6, 0.8] | 4.7 [0.5, 8.0] | 0.38 [-0.17, 0.90] | 12.4 [9.1, 16.8] | -1.4 [-7.4, 2.3] | 11.3 [4.7, 16.2] | 1.3 [-7.7, 6.5] | 8.2 [1.1, 13.7] | 21 |
| b_pg_grav | 14.5 [8.9, 19.5] | -0.5 [-8.2, 3.3] | 7.1 [2.0, 10.9] | 0.07 [-0.84, 0.69] | 14.5 [8.9, 19.2] | 0.7 [-6.3, 4.4] | 10.8 [7.0, 21.0] | 0.9 [-6.2, 9.6] | 8.9 [2.0, 17.6] | 24 |
| g_level_grav | 15.6 [9.0, 19.7] | 0.6 [-6.8, 2.9] | 8.2 [3.1, 11.8] | -0.08 [-0.76, 0.58] | 13.0 [8.4, 17.5] | -0.8 [-7.7, 2.3] | 8.3 [4.2, 21.2] | -1.6 [-9.6, 7.8] | 8.2 [1.6, 17.5] | 34 |
| P | 11.0 [8.8, 16.5] | -4.1 [-11.5, 1.3] | 3.6 [-1.3, 8.5] | 0.53 [-0.28, 1.25] | 11.1 [9.7, 16.4] | -2.7 [-8.3, 2.7] | 10.2 [6.7, 14.7] | 0.2 [-8.5, 5.5] | 7.6 [2.1, 15.9] | 14 |
| B | 15.0 [11.0, 23.3] | n/a | 7.6 [2.9, 15.8] |  | 13.8 [10.0, 21.7] | n/a | 10.0 [5.0, 19.9] | n/a | 4.1 [-5.9, 12.2] | 86 |
| NP | 7.4 [5.3, 13.6] | -7.6 [-15.8, -2.9] | n/a |  | 5.7 [4.5, 9.9] | -8.1 [-14.1, -3.6] | 6.5 [3.5, 8.6] | -3.4 [-12.5, 1.6] | 0.1 [-2.8, 9.0] | 14 |

## Pose error (rigid-aligned vs GT, median over scenes) and depth error vs gt/depth_clean

| arm | pose in: t mm | pose in: r deg | pose used by fusion: t mm | r deg | depth med abs mm | depth bias mm | smooth_depth med abs mm |
|---|---|---|---|---|---|---|---|
| ident_grav | 7.82 [6.46, 10.16] | 2.30 [1.67, 2.62] | 1.35 [1.08, 1.50] | 0.44 [0.35, 0.50] | 1.36 [1.26, 1.66] | -0.01 [-0.03, 0.01] | 1.36 [1.26, 1.66] |
| e_dn_grav | 1.35 [1.08, 1.50] | 0.44 [0.35, 0.50] | 1.35 [1.08, 1.50] | 0.44 [0.35, 0.50] | 1.11 [0.97, 1.26] | -0.02 [-0.05, 0.02] | 1.11 [0.97, 1.26] |
| b_pg_grav | 1.43 [1.25, 1.58] | 0.46 [0.39, 0.62] | 1.43 [1.25, 1.58] | 0.46 [0.39, 0.62] | 1.36 [1.26, 1.66] | -0.01 [-0.03, 0.01] | 1.36 [1.26, 1.66] |
| g_level_grav | 1.35 [1.08, 1.50] | 0.44 [0.35, 0.50] | 1.35 [1.08, 1.50] | 0.44 [0.35, 0.50] | 1.36 [1.26, 1.66] | -0.01 [-0.03, 0.01] | 1.36 [1.26, 1.66] |

## Runtime (median s per scene, arm + volume run + cached component seconds of combinations) and refused scenes

| arm | runtime s | refused scenes | scenes |
|---|---|---|---|
| ident_grav | 105 | 0 | 25 |
| e_dn_grav | 21 | 0 | 25 |
| b_pg_grav | 24 | 21 | 25 |
| g_level_grav | 34 | 1 | 25 |
