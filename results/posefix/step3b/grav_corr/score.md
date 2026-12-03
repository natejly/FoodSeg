# gravity anchor (corr)

Scenes with every arm: 25 (scene-clustered bootstrap, 95 % CI). APE %, strict per-item (one row per scored GT item), per-name total, per-scan total. d = paired median difference (arm - reference; negative = better). gap closed = (B - arm) / (B - NP) on the per-item median.

| arm | per-item strict | d vs B | d vs NP | gap closed | per-name | d name vs B | per-scan | d scan vs B | item bias | s/scene |
|---|---|---|---|---|---|---|---|---|---|---|
| P | 13.7 [10.7, 16.1] | -4.3 [-8.6, 1.7] | -1.2 [-5.9, 1.9] | 1.38 [-6.24, 15.64] | 13.7 [11.1, 15.5] | -3.6 [-9.3, 2.1] | 11.4 [7.6, 15.0] | -2.9 [-6.7, 4.4] | 0.7 [-5.2, 6.0] | 14 |
| B_grav | 13.6 [9.1, 18.3] | -4.4 [-9.0, 2.2] | -1.3 [-6.9, 3.7] | 1.42 [-6.29, 14.94] | 13.0 [8.6, 17.6] | -4.3 [-10.3, 2.2] | 9.4 [3.5, 19.5] | -4.9 [-10.9, 4.2] | 8.7 [1.3, 15.8] | 90 |
| g_level_grav | 15.6 [9.0, 19.7] | -2.4 [-8.5, 3.6] | 0.8 [-5.9, 4.9] | 0.76 [-4.57, 9.28] | 13.0 [8.4, 17.5] | -4.3 [-10.6, 1.9] | 8.3 [4.2, 21.2] | -5.9 [-10.1, 4.4] | 8.2 [1.6, 17.5] | 25 |
| B | 18.0 [11.4, 21.8] | n/a | 3.1 [-2.7, 6.7] |  | 17.3 [11.9, 23.3] | n/a | 14.2 [8.2, 17.2] | n/a | -3.8 [-9.5, 3.5] | 86 |
| NP | 14.9 [12.0, 18.9] | -3.1 [-6.7, 2.7] | n/a |  | 14.5 [10.8, 16.4] | -2.8 [-8.9, 2.4] | 13.6 [7.9, 16.3] | -0.6 [-6.2, 6.6] | -9.2 [-14.4, -3.2] | 14 |

## Pose error (rigid-aligned vs GT, median over scenes) and depth error vs gt/depth_clean

| arm | pose in: t mm | pose in: r deg | pose used by fusion: t mm | r deg | depth med abs mm | depth bias mm | smooth_depth med abs mm |
|---|---|---|---|---|---|---|---|
| B_grav | 7.82 [6.46, 10.16] | 2.30 [1.67, 2.62] | 1.35 [1.08, 1.50] | 0.44 [0.35, 0.50] | 1.36 [1.26, 1.66] | -0.01 [-0.03, 0.01] | 1.36 [1.26, 1.66] |
| g_level_grav | 1.35 [1.08, 1.50] | 0.44 [0.35, 0.50] | 1.35 [1.08, 1.50] | 0.44 [0.35, 0.50] | 1.36 [1.26, 1.66] | -0.01 [-0.03, 0.01] | 1.36 [1.26, 1.66] |
