# H6 transfer: 29 scenes


## `test` (29 scenes)

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs A1 + frozen pipeline volume | signed median % |
|---|---|---|---|---|---|
| A1 + frozen pipeline volume | 84 | 13.9 [10.2, 18.3] | 23.4 | ref | |
| oracle identity + frozen pipeline volume (ceiling, GT) | 84 | 12.9 [9.2, 17.6] | 19.1 | -1.1 [-6.2, 2.4] | |
| H2 soft allocation (phase 1) | 84 | 41.8 [27.0, 60.3] | 48.7 | 27.9 [12.3, 45.8] | |
| H6-I corrected (GBM) | 84 | 16.0 [11.9, 23.9] | 25.6 | 2.0 [-2.8, 8.4] | |
| bias-only correction | 84 | 13.7 [10.3, 18.1] | 21.5 | -0.3 [-4.1, 3.1] | |
| H6-F gbmf_full | 84 | 18.1 [14.8, 28.8] | 26.2 | 4.1 [0.1, 12.7] | |
| H6-F gbmf_full + sum-to-total | 84 | 16.7 [12.1, 21.5] | 23.5 | 2.8 [-2.4, 7.0] | |
| H6-F gbmf_geom | 84 | 32.8 [23.0, 47.0] | 40.7 | 18.9 [9.4, 31.0] | |
| H6-F gbmf_geom + sum-to-total | 84 | 22.8 [17.0, 29.6] | 30.6 | 8.9 [3.1, 16.0] | |
| H6-F gbmf_hard | 84 | 27.7 [22.8, 34.4] | 36.5 | 13.7 [7.5, 21.2] | |
| H6-F gbmf_hard + sum-to-total | 84 | 23.5 [19.2, 32.9] | 33.2 | 9.6 [4.5, 18.9] | |
| H6-F gbmf_norb | 84 | 18.8 [12.9, 30.1] | 26.0 | 4.8 [-1.0, 14.1] | |
| H6-F gbmf_norb + sum-to-total | 84 | 16.4 [13.5, 20.9] | 23.4 | 2.4 [-1.9, 6.9] | |
| H6-nnh_full | 84 | 19.6 [16.8, 26.1] | 24.8 | 5.6 [0.8, 11.7] | |
| H6-nnh_full + sum-to-total | 84 | 21.9 [14.5, 28.5] | 27.1 | 8.0 [0.2, 14.2] | |
| H6-nnp_full | 84 | 18.1 [13.5, 25.5] | 26.4 | 4.2 [-1.9, 10.6] | |
| H6-nnp_full + sum-to-total | 84 | 19.5 [16.1, 27.5] | 28.1 | 5.5 [1.2, 13.0] | |
| H6-nnp_geom | 84 | 31.6 [27.7, 36.0] | 35.6 | 17.6 [11.9, 22.9] | |
| H6-nnp_geom + sum-to-total | 84 | 30.2 [18.9, 39.7] | 37.4 | 16.3 [6.3, 25.7] | |
| H6-nnp_hard | 84 | 27.4 [21.0, 36.3] | 33.6 | 13.4 [5.4, 22.3] | |
| H6-nnp_hard + sum-to-total | 84 | 29.7 [19.8, 37.9] | 36.9 | 15.7 [5.2, 24.5] | |
| H6-nnp_norb | 84 | 24.5 [19.2, 31.1] | 29.5 | 10.6 [4.0, 15.8] | |
| H6-nnp_norb + sum-to-total | 84 | 21.5 [17.0, 28.4] | 29.0 | 7.6 [2.8, 13.7] | |

Per scored GT item, strict:

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs frozen pipeline | signed median % |
|---|---|---|---|---|---|
| frozen pipeline | 101 | 11.3 [7.0, 15.7] | 17.9 | ref | |
| H6-I corrected | 101 | 11.0 [9.0, 12.6] | 15.7 | -0.2 [-4.5, 3.8] | |
| bias-only | 101 | 10.6 [7.7, 15.5] | 16.6 | -0.7 [-3.8, 2.3] | |

| head | n | coverage of the nominal 80 % interval | median ln(hi/lo) |
|---|---|---|---|
| H6-I instance interval | 101 | 71 % | 0.33 |
| gbmf_full | 84 | 64 % | 0.77 |
| gbmf_geom | 84 | 68 % | 1.05 |
| gbmf_hard | 84 | 55 % | 0.93 |
| gbmf_norb | 84 | 63 % | 0.69 |
| nnh_full | 84 | 24 % | 0.17 |
| nnp_full | 84 | 32 % | 0.23 |
| nnp_geom | 84 | 56 % | 0.87 |
| nnp_hard | 84 | 30 % | 0.32 |
| nnp_norb | 84 | 19 % | 0.17 |
