# posefix arms

Scenes with every arm: 25 (scene-clustered bootstrap, 95 % CI). APE %, strict per-item (one row per scored GT item), per-name total, per-scan total. d = paired median difference (arm - reference; negative = better). gap closed = (B - arm) / (B - NP) on the per-item median.

| arm | per-item strict | d vs B | d vs NP | gap closed | per-name | d name vs B | per-scan | d scan vs B | item bias | s/scene |
|---|---|---|---|---|---|---|---|---|---|---|
| B_grav | 13.6 [8.9, 18.3] | -1.4 [-8.4, 1.7] | 6.2 [2.2, 9.8] | 0.19 [-0.48, 0.67] | 13.0 [8.6, 17.3] | -0.8 [-7.7, 2.3] | 9.4 [3.5, 19.5] | -0.6 [-8.8, 6.7] | 8.7 [1.5, 15.8] | 105 |
| g_level_grav | 15.6 [9.0, 19.7] | 0.6 [-6.6, 2.9] | 8.2 [3.1, 11.8] | -0.08 [-0.78, 0.56] | 13.0 [8.3, 17.5] | -0.8 [-7.7, 2.2] | 8.3 [4.2, 21.2] | -1.6 [-10.6, 7.8] | 8.2 [1.9, 17.5] | 34 |
| P | 11.0 [8.9, 16.4] | -4.1 [-11.3, 1.3] | 3.6 [-1.4, 8.4] | 0.53 [-0.26, 1.27] | 11.1 [9.7, 16.4] | -2.7 [-8.3, 2.7] | 10.2 [6.7, 14.7] | 0.2 [-8.5, 5.7] | 7.6 [2.1, 15.9] | 14 |
| B | 15.0 [11.0, 22.9] | n/a | 7.6 [2.7, 15.6] |  | 13.8 [10.2, 21.2] | n/a | 10.0 [5.0, 19.0] | n/a | 4.1 [-5.9, 12.2] | 86 |
| NP | 7.4 [5.3, 13.6] | -7.6 [-15.6, -2.7] | n/a |  | 5.7 [4.5, 9.9] | -8.1 [-13.9, -3.6] | 6.5 [3.5, 8.6] | -3.4 [-12.5, 1.6] | 0.1 [-2.8, 9.8] | 14 |

## Pose error (rigid-aligned vs GT, median over scenes) and depth error vs gt/depth_clean

| arm | pose in: t mm | pose in: r deg | pose used by fusion: t mm | r deg | depth med abs mm | depth bias mm | smooth_depth med abs mm |
|---|---|---|---|---|---|---|---|
| B_grav | 7.82 [6.46, 10.16] | 2.30 [1.67, 2.62] | 1.35 [1.08, 1.50] | 0.44 [0.36, 0.47] | 1.36 [1.26, 1.66] | -0.01 [-0.03, 0.01] | 1.36 [1.26, 1.66] |
| g_level_grav | 1.35 [1.08, 1.50] | 0.44 [0.36, 0.47] | 1.35 [1.08, 1.50] | 0.44 [0.36, 0.47] | 1.36 [1.26, 1.66] | -0.01 [-0.03, 0.01] | 1.36 [1.26, 1.66] |
