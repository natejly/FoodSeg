# B on rotation-halved scans (Bhalf) vs B on the full-rotation scans (paired), ceiling NP

Scenes with every arm: 25 (scene-clustered bootstrap, 95 % CI). APE %, strict per-item (one row per scored GT item), per-name total, per-scan total. d = paired median difference (arm - reference; negative = better). gap closed = (B - arm) / (B - NP) on the per-item median.

| arm | per-item strict | d vs B | d vs NP | gap closed | per-name | d name vs B | per-scan | d scan vs B | item bias | s/scene |
|---|---|---|---|---|---|---|---|---|---|---|
| Bhalf | 13.4 [8.7, 17.1] | -1.6 [-8.3, 1.4] | 6.0 [-0.1, 10.6] | 0.22 [-0.23, 1.02] | 11.0 [8.4, 16.6] | -2.8 [-7.3, 0.9] | 8.5 [4.5, 16.1] | -1.4 [-7.7, 6.6] | 8.8 [2.9, 16.2] | 91 |
| B | 15.0 [11.0, 23.3] | n/a | 7.6 [2.9, 15.8] |  | 13.8 [10.0, 21.7] | n/a | 10.0 [5.0, 19.9] | n/a | 4.1 [-5.9, 12.2] | 86 |
| NP | 7.4 [5.3, 13.6] | -7.6 [-15.8, -2.9] | n/a |  | 5.7 [4.5, 9.9] | -8.1 [-14.1, -3.6] | 6.5 [3.5, 8.6] | -3.4 [-12.5, 1.6] | 0.1 [-2.8, 9.0] | 14 |

## Pose error (rigid-aligned vs GT, median over scenes) and depth error vs gt/depth_clean

| arm | pose in: t mm | pose in: r deg | pose used by fusion: t mm | r deg | depth med abs mm | depth bias mm | smooth_depth med abs mm |
|---|---|---|---|---|---|---|---|
| Bhalf | 5.25 [4.41, 6.97] | 1.59 [1.29, 1.89] | 1.27 [0.98, 1.39] | 0.43 [0.34, 0.50] | 1.36 [1.26, 1.66] | -0.01 [-0.03, 0.01] | 1.36 [1.26, 1.66] |
