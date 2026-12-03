# H6 transfer: 127 scenes


## `ngheld` (63 scenes)

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs A1 + frozen pipeline volume | signed median % |
|---|---|---|---|---|---|
| A1 + frozen pipeline volume | 143 | 24.0 [20.4, 27.1] | 28.4 | ref | |
| oracle identity + frozen pipeline volume (ceiling, GT) | 143 | 20.4 [18.4, 23.6] | 23.5 | -3.6 [-6.2, -0.5] | |
| H2 soft allocation (phase 1) | 143 | 99.9 [99.7, 100.0] | 77.4 | 75.9 [72.9, 79.5] | |
| H6-I corrected (GBM) | 143 | 11.6 [8.7, 13.9] | 18.0 | -12.4 [-15.6, -8.6] | |
| bias-only correction | 143 | 17.1 [12.7, 20.7] | 23.5 | -6.9 [-9.1, -4.2] | |
| H6-F gbmf_full | 143 | 18.5 [15.6, 21.9] | 25.8 | -5.5 [-9.8, -0.4] | |
| H6-F gbmf_full + sum-to-total | 143 | 22.5 [18.9, 27.6] | 26.9 | -1.6 [-4.9, 3.5] | |
| H6-F gbmf_geom | 143 | 59.2 [50.2, 74.3] | 61.0 | 35.2 [25.9, 50.5] | |
| H6-F gbmf_geom + sum-to-total | 143 | 31.5 [27.2, 36.8] | 39.8 | 7.5 [2.9, 14.5] | |
| H6-F gbmf_hard | 143 | 53.8 [46.6, 60.3] | 56.9 | 29.7 [21.4, 37.3] | |
| H6-F gbmf_hard + sum-to-total | 143 | 34.8 [29.9, 40.2] | 41.3 | 10.8 [5.0, 16.4] | |
| H6-F gbmf_norb | 143 | 19.5 [15.3, 25.4] | 26.6 | -4.5 [-9.8, 2.6] | |
| H6-F gbmf_norb + sum-to-total | 143 | 24.3 [21.2, 28.0] | 29.2 | 0.3 [-3.3, 4.3] | |
| H6-nnh_full | 143 | 28.4 [22.2, 36.6] | 35.7 | 4.4 [-3.0, 13.8] | |
| H6-nnh_full + sum-to-total | 143 | 29.3 [26.0, 35.2] | 38.4 | 5.2 [0.6, 12.5] | |
| H6-nnp_full | 143 | 32.9 [27.5, 36.9] | 39.6 | 8.9 [3.3, 14.2] | |
| H6-nnp_full + sum-to-total | 143 | 30.1 [25.7, 33.8] | 38.0 | 6.1 [1.8, 11.9] | |
| H6-nnp_geom | 143 | 31.7 [25.8, 39.1] | 39.3 | 7.7 [0.4, 16.7] | |
| H6-nnp_geom + sum-to-total | 143 | 33.2 [27.3, 39.6] | 41.6 | 9.2 [2.8, 16.6] | |
| H6-nnp_hard | 143 | 37.8 [30.2, 47.3] | 46.2 | 13.7 [5.1, 24.8] | |
| H6-nnp_hard + sum-to-total | 143 | 36.8 [31.9, 43.2] | 43.7 | 12.8 [6.9, 20.2] | |
| H6-nnp_norb | 143 | 34.3 [29.5, 36.9] | 43.4 | 10.2 [4.7, 15.0] | |
| H6-nnp_norb + sum-to-total | 143 | 31.5 [27.0, 38.0] | 39.8 | 7.5 [2.2, 15.8] | |

Per scored GT item, strict:

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs frozen pipeline | signed median % |
|---|---|---|---|---|---|
| frozen pipeline | 170 | 20.9 [19.0, 26.6] | 24.7 | ref | |
| H6-I corrected | 170 | 11.4 [8.7, 13.0] | 14.3 | -9.5 [-15.0, -7.3] | |
| bias-only | 170 | 16.9 [12.1, 18.2] | 19.6 | -4.1 [-9.1, -3.2] | |

| head | n | coverage of the nominal 80 % interval | median ln(hi/lo) |
|---|---|---|---|
| H6-I instance interval | 170 | 68 % | 0.38 |
| gbmf_full | 143 | 74 % | 1.06 |
| gbmf_geom | 143 | 57 % | 0.83 |
| gbmf_hard | 143 | 69 % | 1.00 |
| gbmf_norb | 143 | 78 % | 1.07 |
| nnh_full | 143 | 69 % | 0.92 |
| nnp_full | 143 | 57 % | 0.66 |
| nnp_geom | 143 | 71 % | 0.99 |
| nnp_hard | 143 | 47 % | 0.81 |
| nnp_norb | 143 | 64 % | 0.87 |

## `ngval` (64 scenes)

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs A1 + frozen pipeline volume | signed median % |
|---|---|---|---|---|---|
| A1 + frozen pipeline volume | 166 | 11.7 [9.3, 13.2] | 14.6 | ref | |
| oracle identity + frozen pipeline volume (ceiling, GT) | 166 | 11.7 [9.3, 13.2] | 14.6 | 0.0 [-0.0, 0.0] | |
| H2 soft allocation (phase 1) | 166 | 20.1 [14.3, 25.7] | 29.4 | 8.4 [2.9, 13.8] | |
| H6-I corrected (GBM) | 166 | 15.5 [11.4, 17.1] | 15.5 | 3.7 [-0.9, 6.6] | |
| bias-only correction | 166 | 12.1 [9.8, 14.4] | 13.9 | 0.3 [-2.4, 2.8] | |
| H6-F gbmf_full | 166 | 15.9 [13.1, 20.0] | 20.0 | 4.2 [1.4, 8.8] | |
| H6-F gbmf_full + sum-to-total | 166 | 14.6 [12.3, 17.0] | 19.0 | 2.9 [0.5, 5.5] | |
| H6-F gbmf_geom | 166 | 41.5 [32.3, 45.6] | 41.4 | 29.8 [20.7, 34.4] | |
| H6-F gbmf_geom + sum-to-total | 166 | 28.3 [20.1, 35.7] | 35.9 | 16.6 [8.4, 24.0] | |
| H6-F gbmf_hard | 166 | 29.6 [23.2, 40.7] | 36.3 | 17.8 [11.4, 28.5] | |
| H6-F gbmf_hard + sum-to-total | 166 | 23.9 [18.7, 33.8] | 34.3 | 12.2 [6.8, 22.6] | |
| H6-F gbmf_norb | 166 | 14.9 [11.8, 18.3] | 18.1 | 3.2 [-0.2, 7.4] | |
| H6-F gbmf_norb + sum-to-total | 166 | 15.7 [13.1, 17.7] | 19.2 | 4.0 [1.3, 6.3] | |
| H6-nnh_full | 166 | 31.0 [27.3, 37.7] | 38.3 | 19.3 [15.3, 26.7] | |
| H6-nnh_full + sum-to-total | 166 | 29.5 [22.6, 37.2] | 38.9 | 17.7 [11.0, 25.3] | |
| H6-nnp_full | 166 | 36.1 [22.2, 44.4] | 35.9 | 24.4 [10.3, 33.0] | |
| H6-nnp_full + sum-to-total | 166 | 30.1 [22.9, 35.7] | 38.0 | 18.4 [11.1, 24.5] | |
| H6-nnp_geom | 166 | 31.0 [24.9, 40.1] | 39.0 | 19.3 [13.0, 28.6] | |
| H6-nnp_geom + sum-to-total | 166 | 28.9 [21.9, 36.8] | 39.5 | 17.2 [10.2, 25.3] | |
| H6-nnp_hard | 166 | 29.8 [24.9, 36.5] | 37.5 | 18.1 [13.0, 24.8] | |
| H6-nnp_hard + sum-to-total | 166 | 28.1 [22.5, 34.6] | 37.1 | 16.4 [10.7, 23.1] | |
| H6-nnp_norb | 166 | 32.4 [24.7, 40.3] | 38.7 | 20.7 [14.3, 28.4] | |
| H6-nnp_norb + sum-to-total | 166 | 28.4 [22.0, 34.1] | 36.7 | 16.6 [10.3, 23.1] | |

Per scored GT item, strict:

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs frozen pipeline | signed median % |
|---|---|---|---|---|---|
| frozen pipeline | 193 | 12.4 [11.0, 13.5] | 15.6 | ref | |
| H6-I corrected | 193 | 15.4 [11.7, 17.2] | 16.2 | 3.0 [-1.3, 5.5] | |
| bias-only | 193 | 12.1 [9.8, 14.6] | 14.5 | -0.3 [-3.0, 2.3] | |

| head | n | coverage of the nominal 80 % interval | median ln(hi/lo) |
|---|---|---|---|
| H6-I instance interval | 193 | 61 % | 0.36 |
| gbmf_full | 166 | 68 % | 0.82 |
| gbmf_geom | 166 | 47 % | 0.76 |
| gbmf_hard | 166 | 51 % | 0.83 |
| gbmf_norb | 166 | 66 % | 0.83 |
| nnh_full | 166 | 67 % | 0.94 |
| nnp_full | 166 | 74 % | 0.95 |
| nnp_geom | 166 | 74 % | 1.09 |
| nnp_hard | 166 | 59 % | 0.86 |
| nnp_norb | 166 | 73 % | 0.95 |
