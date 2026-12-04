# Tuning grid e_bias (DEV, n = 25 scenes, errors vs GT; volume not used)

| config | depth med abs mm | depth bias mm | bias-removed med abs mm | refused | s/scene |
|---|---|---|---|---|---|
| none | 1.36 [1.26, 1.66] | -0.01 [-0.03, 0.01] | 1.36 [1.25, 1.66] | 0 | nan |
| grid16x12_smooth1 | 1.30 [1.17, 1.59] | 0.01 [-0.01, 0.04] | 1.30 [1.17, 1.57] | 1 | 158 |
| grid16x12_smooth10 | 1.33 [1.22, 1.62] | -0.00 [-0.02, 0.03] | 1.33 [1.22, 1.62] | 1 | 147 |
| grid32x24_smooth1 **chosen** | 1.22 [1.14, 1.49] | -0.01 [-0.02, 0.05] | 1.22 [1.13, 1.46] | 1 | 136 |
| grid32x24_smooth10 | 1.28 [1.17, 1.57] | -0.00 [-0.02, 0.03] | 1.27 [1.17, 1.54] | 1 | 146 |
