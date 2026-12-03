# H6 transfer: 29 scenes


## `test` (29 scenes)

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs A1 + frozen pipeline volume | signed median % |
|---|---|---|---|---|---|
| A1 + frozen pipeline volume | 84 | 13.9 [10.2, 18.3] | 23.4 | ref | |
| oracle identity + frozen pipeline volume (ceiling, GT) | 84 | 12.9 [9.2, 17.6] | 19.1 | -1.1 [-6.2, 2.4] | |
| H2 soft allocation (phase 1) | 84 | 41.8 [27.0, 60.3] | 48.7 | 27.9 [12.3, 45.8] | |
| H6-I corrected (GBM) | 84 | 16.1 [10.5, 20.3] | 20.8 | 2.1 [-4.1, 6.0] | |
| bias-only correction | 84 | 13.7 [11.8, 18.5] | 21.1 | -0.2 [-3.9, 4.0] | |
| H6-F gbmf_full | 84 | 17.9 [16.0, 19.9] | 20.7 | 4.0 [-0.6, 7.8] | |
| H6-F gbmf_full + sum-to-total | 84 | 14.0 [10.6, 18.6] | 20.3 | 0.0 [-4.4, 4.2] | |
| H6-F gbmf_geom | 84 | 26.8 [21.3, 36.1] | 34.7 | 12.8 [5.2, 23.1] | |
| H6-F gbmf_geom + sum-to-total | 84 | 24.5 [19.5, 31.3] | 33.6 | 10.5 [4.0, 17.9] | |
| H6-F gbmf_hard | 84 | 28.7 [22.1, 36.0] | 35.1 | 14.7 [6.2, 23.0] | |
| H6-F gbmf_hard + sum-to-total | 84 | 25.1 [18.8, 35.1] | 34.1 | 11.1 [4.7, 22.2] | |
| H6-F gbmf_norb | 84 | 16.6 [14.1, 19.7] | 21.6 | 2.7 [-1.6, 6.2] | |
| H6-F gbmf_norb + sum-to-total | 84 | 15.0 [10.2, 19.3] | 20.8 | 1.1 [-3.1, 4.4] | |
| H6-nnh_full | 84 | 27.3 [20.1, 30.9] | 31.9 | 13.4 [5.2, 17.9] | |
| H6-nnh_full + sum-to-total | 84 | 24.4 [17.5, 29.9] | 32.0 | 10.4 [3.0, 15.9] | |
| H6-nnp_full | 84 | 27.7 [20.1, 37.3] | 34.0 | 13.8 [4.9, 22.8] | |
| H6-nnp_full + sum-to-total | 84 | 25.4 [19.6, 32.0] | 32.9 | 11.4 [4.6, 18.8] | |
| H6-nnp_geom | 84 | 29.7 [26.1, 38.6] | 37.6 | 15.7 [10.1, 24.7] | |
| H6-nnp_geom + sum-to-total | 84 | 29.7 [22.9, 37.4] | 36.6 | 15.7 [8.6, 23.4] | |
| H6-nnp_hard | 84 | 28.3 [21.8, 36.0] | 40.9 | 14.4 [6.2, 23.0] | |
| H6-nnp_hard + sum-to-total | 84 | 29.6 [21.2, 34.2] | 36.3 | 15.6 [5.9, 21.5] | |
| H6-nnp_norb | 84 | 28.8 [18.9, 33.4] | 32.7 | 14.8 [4.1, 20.9] | |
| H6-nnp_norb + sum-to-total | 84 | 22.1 [16.7, 31.0] | 31.1 | 8.1 [1.9, 17.4] | |

Per scored GT item, strict:

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs frozen pipeline | signed median % |
|---|---|---|---|---|---|
| frozen pipeline | 101 | 11.3 [7.0, 15.7] | 17.9 | ref | |
| H6-I corrected | 101 | 12.7 [9.2, 15.6] | 16.0 | 1.5 [-4.4, 5.5] | |
| bias-only | 101 | 11.8 [8.6, 15.9] | 16.7 | 0.6 [-3.2, 3.4] | |

| head | n | coverage of the nominal 80 % interval | median ln(hi/lo) |
|---|---|---|---|
| H6-I instance interval | 101 | 72 % | 0.40 |
| gbmf_full | 84 | 69 % | 0.86 |
| gbmf_geom | 84 | 52 % | 0.73 |
| gbmf_hard | 84 | 54 % | 0.71 |
| gbmf_norb | 84 | 68 % | 0.82 |
| nnh_full | 84 | 57 % | 0.68 |
| nnp_full | 84 | 36 % | 0.30 |
| nnp_geom | 84 | 56 % | 0.69 |
| nnp_hard | 84 | 27 % | 0.29 |
| nnp_norb | 84 | 39 % | 0.27 |
