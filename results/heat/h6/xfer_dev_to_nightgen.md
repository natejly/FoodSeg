# H6 transfer: 119 scenes


## `ngheld` (59 scenes)

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs A1 + frozen pipeline volume | signed median % |
|---|---|---|---|---|---|
| A1 + frozen pipeline volume | 135 | 24.2 [20.5, 27.3] | 28.2 | ref | |
| oracle identity + frozen pipeline volume (ceiling, GT) | 135 | 20.7 [18.4, 26.5] | 23.8 | -3.4 [-5.9, -0.3] | |
| H2 soft allocation (phase 1) | 135 | 99.9 [99.7, 100.0] | 77.4 | 75.8 [72.6, 79.4] | |
| H6-I corrected (GBM) | 135 | 12.9 [9.2, 16.1] | 19.9 | -11.2 [-15.1, -6.6] | |
| bias-only correction | 135 | 18.7 [15.4, 22.9] | 24.3 | -5.4 [-7.0, -3.0] | |
| H6-F gbmf_full | 135 | 20.7 [16.2, 24.3] | 26.0 | -3.5 [-8.7, 2.2] | |
| H6-F gbmf_full + sum-to-total | 135 | 25.7 [22.8, 29.0] | 30.5 | 1.6 [-1.9, 5.7] | |
| H6-F gbmf_geom | 135 | 25.5 [19.6, 31.6] | 31.8 | 1.3 [-5.3, 8.6] | |
| H6-F gbmf_geom + sum-to-total | 135 | 30.6 [24.9, 34.3] | 36.9 | 6.5 [0.9, 10.1] | |
| H6-F gbmf_hard | 135 | 25.9 [19.6, 35.4] | 35.9 | 1.8 [-4.4, 12.1] | |
| H6-F gbmf_hard + sum-to-total | 135 | 31.1 [24.0, 36.4] | 38.0 | 6.9 [-0.1, 12.8] | |
| H6-F gbmf_norb | 135 | 22.4 [17.7, 26.5] | 28.0 | -1.7 [-6.7, 3.5] | |
| H6-F gbmf_norb + sum-to-total | 135 | 24.9 [21.1, 28.5] | 30.2 | 0.7 [-4.3, 4.8] | |

Per scored GT item, strict:

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs frozen pipeline | signed median % |
|---|---|---|---|---|---|
| frozen pipeline | 157 | 21.3 [19.0, 26.8] | 24.9 | ref | |
| H6-I corrected | 157 | 11.7 [8.6, 14.8] | 15.7 | -9.6 [-15.4, -6.5] | |
| bias-only | 157 | 18.3 [14.1, 20.0] | 21.1 | -3.0 [-6.9, -1.9] | |

| head | n | coverage of the nominal 80 % interval | median ln(hi/lo) |
|---|---|---|---|
| H6-I instance interval | 157 | 71 % | 0.43 |
| gbmf_full | 135 | 64 % | 0.99 |
| gbmf_geom | 135 | 70 % | 0.87 |
| gbmf_hard | 135 | 67 % | 0.96 |
| gbmf_norb | 135 | 61 % | 0.93 |

## `ngval` (60 scenes)

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs A1 + frozen pipeline volume | signed median % |
|---|---|---|---|---|---|
| A1 + frozen pipeline volume | 156 | 11.8 [9.9, 13.4] | 15.0 | ref | |
| oracle identity + frozen pipeline volume (ceiling, GT) | 156 | 11.8 [9.9, 13.4] | 15.0 | 0.0 [-0.0, 0.0] | |
| H2 soft allocation (phase 1) | 156 | 20.1 [14.3, 27.6] | 30.2 | 8.3 [2.6, 15.3] | |
| H6-I corrected (GBM) | 156 | 9.1 [7.5, 10.7] | 12.4 | -2.8 [-4.9, -0.7] | |
| bias-only correction | 156 | 12.2 [10.1, 14.2] | 14.0 | 0.4 [-1.9, 2.2] | |
| H6-F gbmf_full | 156 | 17.4 [15.6, 20.5] | 21.6 | 5.6 [3.1, 9.2] | |
| H6-F gbmf_full + sum-to-total | 156 | 15.2 [12.7, 19.4] | 23.5 | 3.4 [0.8, 7.1] | |
| H6-F gbmf_geom | 156 | 25.5 [21.7, 30.7] | 35.8 | 13.6 [10.1, 18.8] | |
| H6-F gbmf_geom + sum-to-total | 156 | 21.4 [18.3, 26.6] | 32.9 | 9.6 [6.4, 14.7] | |
| H6-F gbmf_hard | 156 | 22.1 [18.5, 29.9] | 33.4 | 10.3 [6.5, 18.3] | |
| H6-F gbmf_hard + sum-to-total | 156 | 24.6 [19.2, 29.1] | 32.9 | 12.8 [7.3, 17.9] | |
| H6-F gbmf_norb | 156 | 19.5 [13.9, 22.0] | 21.4 | 7.7 [2.2, 10.4] | |
| H6-F gbmf_norb + sum-to-total | 156 | 16.0 [12.3, 20.3] | 23.5 | 4.2 [0.6, 8.3] | |

Per scored GT item, strict:

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs frozen pipeline | signed median % |
|---|---|---|---|---|---|
| frozen pipeline | 181 | 12.6 [11.5, 14.0] | 16.0 | ref | |
| H6-I corrected | 181 | 8.2 [6.6, 10.0] | 11.0 | -4.3 [-6.2, -2.6] | |
| bias-only | 181 | 12.4 [10.2, 14.5] | 14.9 | -0.1 [-2.4, 1.7] | |

| head | n | coverage of the nominal 80 % interval | median ln(hi/lo) |
|---|---|---|---|
| H6-I instance interval | 181 | 75 % | 0.32 |
| gbmf_full | 156 | 55 % | 0.76 |
| gbmf_geom | 156 | 67 % | 1.01 |
| gbmf_hard | 156 | 55 % | 0.84 |
| gbmf_norb | 156 | 53 % | 0.72 |
