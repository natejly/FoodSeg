# H6 transfer: 29 scenes


## `test` (29 scenes)

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs A1 + frozen pipeline volume | signed median % |
|---|---|---|---|---|---|
| A1 + frozen pipeline volume | 84 | 13.9 [10.2, 18.3] | 23.4 | ref | |
| oracle identity + frozen pipeline volume (ceiling, GT) | 84 | 12.9 [9.2, 17.6] | 19.1 | -1.1 [-6.2, 2.4] | |
| H2 soft allocation (phase 1) | 84 | 41.8 [27.0, 60.3] | 48.7 | 27.9 [12.3, 45.8] | |
| H6-I corrected (GBM) | 84 | 13.5 [11.2, 17.4] | 21.8 | -0.5 [-4.2, 4.5] | |
| bias-only correction | 84 | 13.7 [11.8, 18.5] | 21.1 | -0.2 [-3.9, 4.0] | |
| H6-F gbmf_full | 84 | 15.8 [10.4, 20.3] | 24.9 | 1.8 [-4.3, 6.3] | |
| H6-F gbmf_full + sum-to-total | 84 | 17.4 [12.2, 19.3] | 23.1 | 3.4 [-1.9, 7.3] | |
| H6-F gbmf_geom | 84 | 28.7 [21.1, 38.0] | 35.5 | 14.7 [5.5, 25.7] | |
| H6-F gbmf_geom + sum-to-total | 84 | 27.6 [18.7, 33.3] | 33.5 | 13.7 [3.6, 20.8] | |
| H6-F gbmf_hard | 84 | 27.6 [19.8, 36.1] | 35.2 | 13.7 [5.6, 22.1] | |
| H6-F gbmf_hard + sum-to-total | 84 | 25.2 [19.9, 32.5] | 33.4 | 11.2 [4.7, 19.8] | |
| H6-F gbmf_norb | 84 | 14.6 [11.5, 19.3] | 24.7 | 0.6 [-3.7, 5.6] | |
| H6-F gbmf_norb + sum-to-total | 84 | 16.6 [10.9, 20.4] | 22.8 | 2.7 [-3.1, 6.9] | |

Per scored GT item, strict:

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs frozen pipeline | signed median % |
|---|---|---|---|---|---|
| frozen pipeline | 101 | 11.3 [7.0, 15.7] | 17.9 | ref | |
| H6-I corrected | 101 | 10.4 [7.2, 13.4] | 13.9 | -0.9 [-6.7, 4.8] | |
| bias-only | 101 | 11.9 [8.6, 15.9] | 16.7 | 0.6 [-3.2, 3.4] | |

| head | n | coverage of the nominal 80 % interval | median ln(hi/lo) |
|---|---|---|---|
| H6-I instance interval | 101 | 80 % | 0.40 |
| gbmf_full | 84 | 65 % | 0.70 |
| gbmf_geom | 84 | 52 % | 0.72 |
| gbmf_hard | 84 | 58 % | 0.74 |
| gbmf_norb | 84 | 62 % | 0.62 |

Per-item strict APE by surfbias strata:

| arm | all | convex (>= 0.84) | concave / irregular | plate | bowl |
|---|---|---|---|---|---|
| frozen pipeline | 11.3 [7.0, 15.7] (n=101) | 8.1 [5.4, 13.0] (n=51) | 16.9 [10.0, 29.2] (n=50) | 9.4 [5.6, 16.1] (n=57) | 12.7 [8.3, 29.1] (n=44) |
| bias-only | 11.9 [8.6, 15.9] (n=101) | 10.0 [5.4, 14.7] (n=51) | 14.2 [9.7, 20.9] (n=50) | 10.0 [7.9, 13.2] (n=57) | 14.5 [5.4, 21.7] (n=44) |
| H6-I corrected | 10.4 [7.2, 13.4] (n=101) | 10.2 [6.2, 13.3] (n=51) | 11.4 [6.7, 16.4] (n=50) | 8.5 [6.0, 12.3] (n=57) | 13.8 [6.8, 16.7] (n=44) |
