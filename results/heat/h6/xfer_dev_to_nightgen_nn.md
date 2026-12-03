# H6 transfer: 129 scenes


## `ngheld` (64 scenes)

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs A1 + frozen pipeline volume | signed median % |
|---|---|---|---|---|---|
| A1 + frozen pipeline volume | 146 | 23.8 [20.4, 27.1] | 28.2 | ref | |
| oracle identity + frozen pipeline volume (ceiling, GT) | 146 | 20.4 [18.3, 23.3] | 23.2 | -3.4 [-6.2, -0.5] | |
| H2 soft allocation (phase 1) | 146 | 99.9 [99.7, 100.0] | 77.2 | 76.1 [72.9, 79.6] | |
| H6-I corrected (GBM) | 143 | 12.9 [9.6, 16.2] | 20.2 | -11.1 [-14.6, -6.3] | |
| bias-only correction | 143 | 18.7 [14.4, 21.9] | 24.7 | -5.3 [-6.8, -2.9] | |
| H6-F gbmf_full | 143 | 20.2 [16.1, 24.3] | 25.6 | -3.8 [-8.6, 1.8] | |
| H6-F gbmf_full + sum-to-total | 143 | 25.5 [22.7, 28.7] | 30.1 | 1.5 [-2.0, 5.2] | |
| H6-F gbmf_geom | 143 | 24.3 [18.6, 29.8] | 31.0 | 0.3 [-5.9, 7.3] | |
| H6-F gbmf_geom + sum-to-total | 143 | 29.9 [24.6, 32.1] | 36.0 | 5.8 [0.5, 9.8] | |
| H6-F gbmf_hard | 143 | 23.8 [18.4, 33.9] | 34.5 | -0.2 [-5.4, 9.9] | |
| H6-F gbmf_hard + sum-to-total | 143 | 29.8 [23.2, 35.8] | 36.9 | 5.8 [-0.4, 11.6] | |
| H6-F gbmf_norb | 143 | 22.4 [17.4, 26.5] | 27.6 | -1.6 [-6.6, 2.9] | |
| H6-F gbmf_norb + sum-to-total | 143 | 24.7 [20.9, 28.5] | 30.0 | 0.7 [-4.0, 4.5] | |
| H6-nnh_full | 143 | 22.9 [18.6, 27.6] | 26.9 | -1.1 [-6.5, 6.1] | |
| H6-nnh_full + sum-to-total | 143 | 24.9 [20.9, 29.0] | 32.1 | 0.9 [-4.7, 6.6] | |
| H6-nnp_full | 143 | 28.7 [23.7, 32.0] | 30.1 | 4.6 [-1.4, 9.5] | |
| H6-nnp_full + sum-to-total | 143 | 27.8 [22.0, 31.9] | 33.8 | 3.8 [-3.2, 10.0] | |
| H6-nnp_geom | 143 | 26.5 [18.9, 33.6] | 33.5 | 2.5 [-5.3, 10.4] | |
| H6-nnp_geom + sum-to-total | 143 | 30.1 [25.0, 35.7] | 38.5 | 6.1 [0.9, 12.9] | |
| H6-nnp_hard | 143 | 26.6 [19.7, 36.6] | 35.0 | 2.6 [-5.3, 12.5] | |
| H6-nnp_hard + sum-to-total | 143 | 28.9 [23.4, 34.7] | 37.4 | 4.9 [-1.7, 13.0] | |
| H6-nnp_norb | 143 | 25.3 [16.3, 30.4] | 29.7 | 1.3 [-9.3, 8.5] | |
| H6-nnp_norb + sum-to-total | 143 | 24.4 [21.2, 30.0] | 34.8 | 0.4 [-4.0, 7.5] | |

Per scored GT item, strict:

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs frozen pipeline | signed median % |
|---|---|---|---|---|---|
| frozen pipeline | 170 | 20.9 [19.0, 26.6] | 24.7 | ref | |
| H6-I corrected | 170 | 11.1 [8.6, 14.5] | 15.3 | -9.8 [-14.9, -6.9] | |
| bias-only | 170 | 16.6 [13.9, 19.9] | 20.8 | -4.3 [-6.8, -2.1] | |

| head | n | coverage of the nominal 80 % interval | median ln(hi/lo) |
|---|---|---|---|
| H6-I instance interval | 170 | 71 % | 0.43 |
| gbmf_full | 143 | 65 % | 0.98 |
| gbmf_geom | 143 | 71 % | 0.87 |
| gbmf_hard | 143 | 69 % | 0.96 |
| gbmf_norb | 143 | 62 % | 0.93 |
| nnh_full | 143 | 15 % | 0.15 |
| nnp_full | 143 | 27 % | 0.26 |
| nnp_geom | 143 | 69 % | 0.86 |
| nnp_hard | 143 | 31 % | 0.33 |
| nnp_norb | 143 | 26 % | 0.17 |

## `ngval` (65 scenes)

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs A1 + frozen pipeline volume | signed median % |
|---|---|---|---|---|---|
| A1 + frozen pipeline volume | 169 | 11.7 [9.1, 13.2] | 14.6 | ref | |
| oracle identity + frozen pipeline volume (ceiling, GT) | 169 | 11.7 [9.1, 13.2] | 14.6 | 0.0 [-0.0, 0.0] | |
| H2 soft allocation (phase 1) | 169 | 19.5 [14.4, 25.4] | 29.2 | 7.7 [2.8, 13.5] | |
| H6-I corrected (GBM) | 166 | 9.0 [7.7, 10.3] | 12.3 | -2.8 [-4.6, -0.6] | |
| bias-only correction | 166 | 11.6 [9.4, 13.7] | 13.8 | -0.2 [-2.1, 2.0] | |
| H6-F gbmf_full | 166 | 17.3 [15.6, 20.4] | 21.2 | 5.6 [3.2, 9.2] | |
| H6-F gbmf_full + sum-to-total | 166 | 15.1 [12.7, 18.8] | 22.9 | 3.3 [0.8, 6.8] | |
| H6-F gbmf_geom | 166 | 25.4 [21.3, 29.7] | 35.1 | 13.7 [9.7, 17.8] | |
| H6-F gbmf_geom + sum-to-total | 166 | 20.7 [18.0, 24.8] | 32.1 | 9.0 [6.2, 13.3] | |
| H6-F gbmf_hard | 166 | 23.7 [19.7, 30.0] | 33.4 | 12.0 [7.5, 18.7] | |
| H6-F gbmf_hard + sum-to-total | 166 | 23.8 [19.4, 29.0] | 32.6 | 12.1 [7.5, 17.5] | |
| H6-F gbmf_norb | 166 | 19.2 [13.9, 21.5] | 21.1 | 7.5 [2.3, 10.3] | |
| H6-F gbmf_norb + sum-to-total | 166 | 15.6 [12.3, 20.3] | 23.1 | 3.9 [0.6, 8.0] | |
| H6-nnh_full | 166 | 23.3 [21.0, 26.4] | 26.7 | 11.6 [8.9, 15.2] | |
| H6-nnh_full + sum-to-total | 166 | 17.9 [15.9, 23.8] | 26.5 | 6.2 [4.2, 11.8] | |
| H6-nnp_full | 166 | 22.5 [18.2, 25.2] | 24.4 | 10.7 [6.5, 14.4] | |
| H6-nnp_full + sum-to-total | 166 | 18.9 [15.3, 22.4] | 24.5 | 7.1 [3.9, 10.4] | |
| H6-nnp_geom | 166 | 30.4 [25.0, 35.5] | 35.9 | 18.7 [13.1, 24.9] | |
| H6-nnp_geom + sum-to-total | 166 | 29.3 [20.8, 33.6] | 36.3 | 17.6 [9.0, 22.1] | |
| H6-nnp_hard | 166 | 27.4 [22.2, 30.4] | 32.7 | 15.6 [9.7, 19.5] | |
| H6-nnp_hard + sum-to-total | 166 | 27.4 [22.0, 32.7] | 34.2 | 15.7 [10.2, 21.0] | |
| H6-nnp_norb | 166 | 19.0 [16.1, 21.5] | 23.0 | 7.3 [4.3, 9.9] | |
| H6-nnp_norb + sum-to-total | 166 | 17.3 [14.8, 20.6] | 24.5 | 5.6 [3.1, 8.5] | |

Per scored GT item, strict:

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs frozen pipeline | signed median % |
|---|---|---|---|---|---|
| frozen pipeline | 193 | 12.4 [11.0, 13.5] | 15.6 | ref | |
| H6-I corrected | 193 | 8.2 [6.7, 9.6] | 10.9 | -4.3 [-6.1, -2.6] | |
| bias-only | 193 | 12.2 [9.9, 13.9] | 14.5 | -0.2 [-2.6, 1.3] | |

| head | n | coverage of the nominal 80 % interval | median ln(hi/lo) |
|---|---|---|---|
| H6-I instance interval | 193 | 76 % | 0.32 |
| gbmf_full | 166 | 57 % | 0.76 |
| gbmf_geom | 166 | 66 % | 1.01 |
| gbmf_hard | 166 | 57 % | 0.84 |
| gbmf_norb | 166 | 55 % | 0.72 |
| nnh_full | 166 | 20 % | 0.15 |
| nnp_full | 166 | 30 % | 0.22 |
| nnp_geom | 166 | 57 % | 0.74 |
| nnp_hard | 166 | 32 % | 0.34 |
| nnp_norb | 166 | 22 % | 0.15 |
