# TEST (29 scenes, run once, frozen e_dn)

Scenes with every arm: 29 (scene-clustered bootstrap, 95 % CI). APE %, strict per-item (one row per scored GT item), per-name total, per-scan total. d = paired median difference (arm - reference; negative = better). gap closed = (B - arm) / (B - NP) on the per-item median.

| arm | per-item strict | d vs B | d vs NP | gap closed | per-name | d name vs B | per-scan | d scan vs B | item bias | s/scene |
|---|---|---|---|---|---|---|---|---|---|---|
| e_dn | 11.1 [7.2, 16.1] | -0.2 [-3.3, 4.6] | n/a |  | 12.5 [9.2, 16.4] | -0.4 [-4.2, 4.2] | 10.9 [5.8, 18.8] | 1.5 [-2.4, 8.4] | 5.5 [2.2, 12.9] | 22 |
| B | 11.3 [7.0, 15.8] | n/a | n/a |  | 12.9 [9.2, 18.0] | n/a | 9.4 [6.5, 14.0] | n/a | 4.3 [0.0, 6.7] | 151 |
| Bstored | 11.3 [7.0, 15.8] | -0.0 [-0.0, 0.0] | n/a |  | 12.9 [9.2, 18.0] | -0.0 [-0.0, 0.0] | 9.4 [6.5, 14.0] | 0.0 [0.0, 0.0] | 4.3 [0.0, 6.7] | 87 |

## Pose error (rigid-aligned vs GT, median over scenes) and depth error vs gt/depth_clean

| arm | pose in: t mm | pose in: r deg | pose used by fusion: t mm | r deg | depth med abs mm | depth bias mm | smooth_depth med abs mm |
|---|---|---|---|---|---|---|---|
| e_dn | 1.10 [0.96, 1.54] | 0.38 [0.33, 0.50] | 1.10 [0.96, 1.54] | 0.38 [0.33, 0.50] | 1.17 [1.02, 1.37] | 0.01 [-0.02, 0.04] | 1.17 [1.02, 1.37] |
| B | 7.40 [5.74, 9.88] | 2.08 [1.52, 3.21] | 1.10 [0.96, 1.54] | 0.38 [0.33, 0.50] | 1.47 [1.26, 1.68] | 0.02 [-0.01, 0.03] | 1.47 [1.26, 1.67] |

## Runtime (median s per scene, arm + volume run + cached component seconds of combinations) and refused scenes

| arm | runtime s | refused scenes | scenes |
|---|---|---|---|
| e_dn | 22 | 0 | 29 |
