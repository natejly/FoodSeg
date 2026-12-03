# H6 transfer: 129 scenes


## `ngheld` (64 scenes)

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs A1 + frozen pipeline volume | signed median % |
|---|---|---|---|---|---|
| A1 + frozen pipeline volume | 146 | 23.8 [20.4, 27.1] | 28.2 | ref | |
| oracle identity + frozen pipeline volume (ceiling, GT) | 146 | 20.4 [18.3, 23.3] | 23.2 | -3.4 [-6.2, -0.5] | |
| H2 soft allocation (phase 1) | 146 | 99.9 [99.7, 100.0] | 77.2 | 76.1 [72.9, 79.6] | |
| H6-I corrected (GBM) | 146 | 13.0 [9.5, 15.5] | 18.9 | -10.8 [-14.8, -6.8] | |
| bias-only correction | 146 | 16.2 [12.8, 20.0] | 23.0 | -7.6 [-9.4, -4.7] | |
| H6-F gbmf_full | 146 | 19.8 [17.1, 26.6] | 27.2 | -4.0 [-8.0, 3.2] | |
| H6-F gbmf_full + sum-to-total | 146 | 19.6 [17.8, 25.2] | 25.6 | -4.2 [-7.1, 0.8] | |
| H6-F gbmf_geom | 146 | 57.3 [48.3, 66.9] | 59.4 | 33.5 [24.8, 43.1] | |
| H6-F gbmf_geom + sum-to-total | 146 | 32.0 [25.5, 39.0] | 39.1 | 8.1 [1.1, 15.6] | |
| H6-F gbmf_hard | 146 | 59.4 [50.5, 64.1] | 57.2 | 35.6 [25.7, 41.6] | |
| H6-F gbmf_hard + sum-to-total | 146 | 33.5 [28.1, 39.8] | 40.5 | 9.7 [3.1, 16.1] | |
| H6-F gbmf_norb | 146 | 20.4 [17.4, 24.9] | 26.6 | -3.4 [-7.2, 1.8] | |
| H6-F gbmf_norb + sum-to-total | 146 | 22.1 [19.0, 24.6] | 25.5 | -1.7 [-5.4, 2.0] | |
| H6-nnh_full | 146 | 29.2 [22.7, 34.5] | 35.5 | 5.4 [-2.0, 12.5] | |
| H6-nnh_full + sum-to-total | 146 | 29.7 [24.6, 33.5] | 35.4 | 5.9 [0.2, 10.8] | |
| H6-nnp_full | 146 | 29.3 [25.2, 34.5] | 37.1 | 5.5 [-0.3, 11.8] | |
| H6-nnp_full + sum-to-total | 146 | 29.2 [23.4, 34.6] | 36.4 | 5.4 [-0.9, 12.5] | |
| H6-nnp_geom | 146 | 32.7 [28.4, 40.0] | 41.0 | 8.9 [3.0, 16.1] | |
| H6-nnp_geom + sum-to-total | 146 | 33.7 [26.7, 38.7] | 41.1 | 9.9 [2.9, 16.4] | |
| H6-nnp_hard | 146 | 39.8 [30.4, 51.8] | 46.8 | 16.0 [5.1, 29.0] | |
| H6-nnp_hard + sum-to-total | 146 | 33.5 [30.2, 40.3] | 42.4 | 9.7 [5.3, 17.6] | |
| H6-nnp_norb | 146 | 29.3 [24.0, 37.7] | 39.5 | 5.4 [-0.6, 16.0] | |
| H6-nnp_norb + sum-to-total | 146 | 30.1 [26.5, 36.4] | 37.4 | 6.3 [1.6, 12.8] | |

Per scored GT item, strict:

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs frozen pipeline | signed median % |
|---|---|---|---|---|---|
| frozen pipeline | 173 | 20.8 [19.0, 26.5] | 24.5 | ref | |
| H6-I corrected | 173 | 12.9 [9.7, 15.6] | 15.1 | -7.9 [-13.1, -5.4] | |
| bias-only | 173 | 16.3 [11.5, 17.7] | 19.2 | -4.5 [-9.1, -3.5] | |

| head | n | coverage of the nominal 80 % interval | median ln(hi/lo) |
|---|---|---|---|
| H6-I instance interval | 173 | 75 % | 0.46 |
| gbmf_full | 146 | 73 % | 1.14 |
| gbmf_geom | 146 | 59 % | 0.81 |
| gbmf_hard | 146 | 66 % | 0.92 |
| gbmf_norb | 146 | 73 % | 1.10 |
| nnh_full | 146 | 58 % | 0.68 |
| nnp_full | 146 | 27 % | 0.29 |
| nnp_geom | 146 | 58 % | 0.73 |
| nnp_hard | 146 | 16 % | 0.31 |
| nnp_norb | 146 | 22 % | 0.25 |

## `ngval` (65 scenes)

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs A1 + frozen pipeline volume | signed median % |
|---|---|---|---|---|---|
| A1 + frozen pipeline volume | 169 | 11.7 [9.1, 13.2] | 14.6 | ref | |
| oracle identity + frozen pipeline volume (ceiling, GT) | 169 | 11.7 [9.1, 13.2] | 14.6 | 0.0 [-0.0, 0.0] | |
| H2 soft allocation (phase 1) | 169 | 19.5 [14.4, 25.4] | 29.2 | 7.7 [2.8, 13.5] | |
| H6-I corrected (GBM) | 169 | 14.6 [12.3, 17.4] | 15.3 | 2.8 [-0.1, 6.1] | |
| bias-only correction | 169 | 12.4 [9.7, 15.0] | 14.1 | 0.6 [-2.3, 3.2] | |
| H6-F gbmf_full | 169 | 18.0 [14.1, 21.3] | 21.3 | 6.2 [2.4, 10.0] | |
| H6-F gbmf_full + sum-to-total | 169 | 17.3 [13.8, 20.4] | 20.8 | 5.6 [2.4, 8.3] | |
| H6-F gbmf_geom | 169 | 37.2 [32.2, 42.4] | 39.0 | 25.4 [20.6, 30.5] | |
| H6-F gbmf_geom + sum-to-total | 169 | 26.0 [21.1, 38.6] | 35.8 | 14.2 [9.2, 26.9] | |
| H6-F gbmf_hard | 169 | 34.3 [27.2, 40.0] | 37.2 | 22.5 [15.6, 28.8] | |
| H6-F gbmf_hard + sum-to-total | 169 | 25.2 [19.6, 36.3] | 34.9 | 13.5 [7.8, 24.5] | |
| H6-F gbmf_norb | 169 | 18.5 [15.3, 21.5] | 21.7 | 6.8 [3.4, 10.3] | |
| H6-F gbmf_norb + sum-to-total | 169 | 16.8 [14.7, 19.7] | 20.7 | 5.0 [2.8, 8.1] | |
| H6-nnh_full | 169 | 34.4 [28.9, 38.8] | 35.8 | 22.7 [16.7, 27.3] | |
| H6-nnh_full + sum-to-total | 169 | 29.1 [25.3, 35.5] | 36.7 | 17.3 [13.3, 24.2] | |
| H6-nnp_full | 169 | 28.2 [23.9, 34.2] | 32.8 | 16.4 [12.0, 22.9] | |
| H6-nnp_full + sum-to-total | 169 | 28.9 [23.2, 34.0] | 34.2 | 17.1 [11.5, 22.6] | |
| H6-nnp_geom | 169 | 34.6 [27.2, 44.2] | 40.3 | 22.9 [15.3, 32.9] | |
| H6-nnp_geom + sum-to-total | 169 | 29.7 [22.7, 39.0] | 40.0 | 17.9 [11.0, 27.3] | |
| H6-nnp_hard | 169 | 30.3 [24.6, 37.5] | 36.8 | 18.6 [13.1, 26.3] | |
| H6-nnp_hard + sum-to-total | 169 | 29.9 [23.3, 34.7] | 36.2 | 18.1 [11.7, 23.2] | |
| H6-nnp_norb | 169 | 29.0 [22.1, 34.5] | 34.2 | 17.2 [10.4, 23.0] | |
| H6-nnp_norb + sum-to-total | 169 | 29.6 [23.1, 33.9] | 34.5 | 17.9 [11.3, 22.5] | |

Per scored GT item, strict:

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs frozen pipeline | signed median % |
|---|---|---|---|---|---|
| frozen pipeline | 196 | 12.5 [10.8, 13.6] | 15.6 | ref | |
| H6-I corrected | 196 | 14.5 [12.3, 17.9] | 15.5 | 2.0 [-0.8, 5.9] | |
| bias-only | 196 | 12.4 [9.7, 15.1] | 14.7 | -0.1 [-3.0, 2.6] | |

| head | n | coverage of the nominal 80 % interval | median ln(hi/lo) |
|---|---|---|---|
| H6-I instance interval | 196 | 68 % | 0.41 |
| gbmf_full | 169 | 66 % | 0.91 |
| gbmf_geom | 169 | 51 % | 0.83 |
| gbmf_hard | 169 | 48 % | 0.86 |
| gbmf_norb | 169 | 63 % | 0.87 |
| nnh_full | 169 | 54 % | 0.72 |
| nnp_full | 169 | 31 % | 0.35 |
| nnp_geom | 169 | 59 % | 0.82 |
| nnp_hard | 169 | 24 % | 0.34 |
| nnp_norb | 169 | 24 % | 0.29 |
