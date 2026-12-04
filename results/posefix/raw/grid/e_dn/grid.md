# Tuning grid e_dn (DEV, n = 25 scenes, errors vs GT; volume not used)

| config | depth med abs mm | depth bias mm | bias-removed med abs mm | refused | s/scene |
|---|---|---|---|---|---|
| none | 1.36 [1.26, 1.66] | -0.01 [-0.03, 0.01] | 1.36 [1.25, 1.66] | 0 | nan |
| K4_median | 1.22 [1.05, 1.45] | -0.06 [-0.09, -0.02] | 1.22 [1.04, 1.43] | 0 | 1 |
| K6_median | 1.19 [1.01, 1.40] | -0.06 [-0.08, -0.04] | 1.19 [1.00, 1.39] | 0 | 2 |
| K10_median | 1.15 [0.99, 1.37] | -0.06 [-0.09, -0.06] | 1.15 [0.98, 1.35] | 0 | 3 |
| tsdf **chosen** | 1.12 [1.01, 1.31] | -0.00 [-0.05, 0.04] | 1.11 [1.00, 1.29] | 0 | 2 |
