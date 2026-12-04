# H6 transfer by recipe (252 scenes)


## `ngheld`, recipe all (125 scenes)

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs A1 + frozen pipeline volume | signed median % |
|---|---|---|---|---|---|
| A1 + frozen pipeline volume | 289 | 21.4 [19.7, 25.7] | 27.6 | ref | |
| oracle identity + frozen pipeline volume (ceiling, GT) | 289 | 20.2 [17.1, 21.5] | 23.3 | -1.3 [-4.8, -0.6] | |
| H2 soft allocation (phase 1) | 289 | 99.9 [99.8, 100.0] | 75.8 | 78.5 [74.2, 80.3] | |
| H6-I corrected (GBM) | 289 | 13.3 [11.1, 16.5] | 20.7 | -8.1 [-11.8, -5.3] | |
| bias-only correction | 289 | 15.8 [13.1, 17.7] | 22.5 | -5.7 [-8.3, -4.3] | |
| H6-F gbmf_full | 289 | 26.8 [23.2, 29.4] | 36.8 | 5.4 [0.6, 7.9] | |
| H6-F gbmf_full + sum-to-total | 289 | 25.5 [21.5, 27.9] | 31.0 | 4.0 [-1.4, 6.9] | |
| H6-F gbmf_geom | 289 | 47.4 [42.4, 52.8] | 53.0 | 26.0 [19.5, 31.5] | |
| H6-F gbmf_geom + sum-to-total | 289 | 28.2 [25.2, 31.6] | 37.7 | 6.8 [2.1, 10.2] | |
| H6-F gbmf_hard | 289 | 49.5 [42.0, 58.3] | 53.5 | 28.1 [19.7, 36.0] | |
| H6-F gbmf_hard + sum-to-total | 289 | 26.6 [22.8, 30.1] | 36.3 | 5.2 [-0.1, 8.0] | |
| H6-F gbmf_norb | 289 | 25.7 [21.9, 29.5] | 35.4 | 4.3 [-0.4, 7.1] | |
| H6-F gbmf_norb + sum-to-total | 289 | 24.1 [22.2, 27.0] | 30.5 | 2.7 [-1.7, 5.7] | |

Per scored GT item, strict:

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs frozen pipeline | signed median % |
|---|---|---|---|---|---|
| frozen pipeline | 339 | 20.5 [17.5, 23.9] | 24.5 | ref | |
| H6-I corrected | 339 | 12.3 [10.5, 15.2] | 16.6 | -8.2 [-11.1, -5.6] | |
| bias-only | 339 | 15.4 [12.6, 17.4] | 18.8 | -5.1 [-7.6, -3.5] | |

| head | n | coverage of the nominal 80 % interval | median ln(hi/lo) |
|---|---|---|---|
| H6-I instance interval | 339 | 77 % | 0.42 |
| gbmf_full | 289 | 73 % | 0.92 |
| gbmf_geom | 289 | 46 % | 0.72 |
| gbmf_hard | 289 | 63 % | 0.93 |
| gbmf_norb | 289 | 70 % | 0.88 |

Per-item strict APE by surfbias strata:

| arm | all | convex (>= 0.70) | concave / irregular | plate | bowl |
|---|---|---|---|---|---|
| frozen pipeline | 20.5 [17.5, 23.9] (n=339) | 11.9 [10.4, 14.4] (n=170) | 30.6 [27.1, 36.4] (n=169) | 20.8 [16.9, 26.9] (n=202) | 20.1 [16.2, 24.9] (n=137) |
| bias-only | 15.4 [12.6, 17.4] (n=339) | 9.9 [8.0, 11.2] (n=170) | 20.8 [17.8, 26.2] (n=169) | 16.5 [12.6, 18.0] (n=202) | 14.1 [10.9, 17.7] (n=137) |
| H6-I corrected | 12.3 [10.5, 15.2] (n=339) | 8.7 [7.5, 10.5] (n=170) | 18.4 [15.1, 23.9] (n=169) | 12.1 [10.5, 16.1] (n=202) | 12.6 [9.9, 17.0] (n=137) |

## `ngheld`, recipe v1 (82 scenes)

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs A1 + frozen pipeline volume | signed median % |
|---|---|---|---|---|---|
| A1 + frozen pipeline volume | 188 | 22.4 [19.4, 26.7] | 27.3 | ref | |
| oracle identity + frozen pipeline volume (ceiling, GT) | 188 | 20.3 [16.8, 22.5] | 22.9 | -2.1 [-5.8, -0.5] | |
| H2 soft allocation (phase 1) | 188 | 99.9 [99.8, 100.0] | 77.1 | 77.6 [73.3, 80.4] | |
| H6-I corrected (GBM) | 188 | 13.7 [10.9, 17.3] | 20.9 | -8.6 [-12.5, -5.3] | |
| bias-only correction | 188 | 16.2 [13.1, 18.5] | 22.3 | -6.2 [-9.2, -4.1] | |
| H6-F gbmf_full | 188 | 27.9 [22.1, 32.4] | 37.1 | 5.5 [0.1, 10.1] | |
| H6-F gbmf_full + sum-to-total | 188 | 23.0 [20.4, 28.0] | 30.3 | 0.7 [-4.4, 6.9] | |
| H6-F gbmf_geom | 188 | 48.0 [41.9, 55.5] | 52.5 | 25.6 [18.0, 32.8] | |
| H6-F gbmf_geom + sum-to-total | 188 | 29.5 [25.8, 34.2] | 37.2 | 7.1 [1.9, 11.5] | |
| H6-F gbmf_hard | 188 | 50.2 [42.0, 59.4] | 53.0 | 27.9 [18.7, 36.3] | |
| H6-F gbmf_hard + sum-to-total | 188 | 27.4 [22.9, 31.2] | 35.2 | 5.1 [-1.1, 9.3] | |
| H6-F gbmf_norb | 188 | 27.3 [22.5, 32.2] | 35.7 | 5.0 [-0.6, 10.3] | |
| H6-F gbmf_norb + sum-to-total | 188 | 23.5 [20.5, 26.7] | 29.9 | 1.1 [-3.9, 5.2] | |

Per scored GT item, strict:

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs frozen pipeline | signed median % |
|---|---|---|---|---|---|
| frozen pipeline | 223 | 20.5 [17.7, 25.7] | 23.8 | ref | |
| H6-I corrected | 223 | 12.5 [10.5, 16.0] | 17.1 | -8.0 [-11.7, -5.4] | |
| bias-only | 223 | 16.2 [11.6, 17.6] | 18.7 | -4.2 [-8.6, -3.3] | |

| head | n | coverage of the nominal 80 % interval | median ln(hi/lo) |
|---|---|---|---|
| H6-I instance interval | 223 | 79 % | 0.43 |
| gbmf_full | 188 | 73 % | 0.93 |
| gbmf_geom | 188 | 48 % | 0.72 |
| gbmf_hard | 188 | 64 % | 0.91 |
| gbmf_norb | 188 | 70 % | 0.90 |

Per-item strict APE by surfbias strata:

| arm | all | convex (>= 0.70) | concave / irregular | plate | bowl |
|---|---|---|---|---|---|
| frozen pipeline | 20.5 [17.7, 25.7] (n=223) | 13.6 [10.4, 19.5] (n=112) | 27.8 [25.3, 31.1] (n=111) | 20.6 [16.1, 26.9] (n=132) | 20.4 [16.2, 26.6] (n=91) |
| bias-only | 16.2 [11.6, 17.6] (n=223) | 10.9 [9.8, 13.0] (n=112) | 19.0 [17.0, 23.9] (n=111) | 16.5 [11.2, 17.7] (n=132) | 15.4 [10.9, 19.9] (n=91) |
| H6-I corrected | 12.5 [10.5, 16.0] (n=223) | 8.5 [6.9, 10.5] (n=112) | 20.4 [14.3, 25.0] (n=111) | 11.8 [9.6, 14.9] (n=132) | 14.1 [9.9, 17.8] (n=91) |

## `ngheld`, recipe v2 (43 scenes)

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs A1 + frozen pipeline volume | signed median % |
|---|---|---|---|---|---|
| A1 + frozen pipeline volume | 101 | 21.2 [16.2, 27.9] | 28.3 | ref | |
| oracle identity + frozen pipeline volume (ceiling, GT) | 101 | 17.4 [14.0, 25.9] | 23.9 | -3.8 [-6.4, 0.8] | |
| H2 soft allocation (phase 1) | 101 | 99.9 [97.6, 100.0] | 73.4 | 78.7 [70.4, 83.7] | |
| H6-I corrected (GBM) | 101 | 12.3 [9.6, 18.4] | 20.2 | -8.9 [-13.7, -2.5] | |
| bias-only correction | 101 | 14.4 [11.2, 21.7] | 22.8 | -6.8 [-8.9, -0.6] | |
| H6-F gbmf_full | 101 | 24.4 [19.9, 29.1] | 36.4 | 3.2 [-2.9, 9.2] | |
| H6-F gbmf_full + sum-to-total | 101 | 26.9 [22.7, 29.1] | 32.4 | 5.7 [-1.4, 10.7] | |
| H6-F gbmf_geom | 101 | 46.9 [37.6, 60.2] | 53.8 | 25.7 [15.7, 38.1] | |
| H6-F gbmf_geom + sum-to-total | 101 | 24.9 [18.0, 34.3] | 38.6 | 3.7 [-5.0, 15.2] | |
| H6-F gbmf_hard | 101 | 45.6 [37.8, 64.3] | 54.6 | 24.4 [14.5, 42.9] | |
| H6-F gbmf_hard + sum-to-total | 101 | 24.1 [18.8, 32.9] | 38.2 | 2.9 [-4.1, 12.6] | |
| H6-F gbmf_norb | 101 | 23.1 [18.7, 28.6] | 34.7 | 1.9 [-3.6, 7.8] | |
| H6-F gbmf_norb + sum-to-total | 101 | 25.6 [21.0, 29.9] | 31.6 | 4.4 [-1.9, 10.4] | |

Per scored GT item, strict:

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs frozen pipeline | signed median % |
|---|---|---|---|---|---|
| frozen pipeline | 116 | 20.9 [15.0, 30.6] | 25.8 | ref | |
| H6-I corrected | 116 | 11.9 [9.4, 17.0] | 15.7 | -9.0 [-15.2, -1.5] | |
| bias-only | 116 | 14.4 [11.2, 21.0] | 18.9 | -6.5 [-9.8, -1.3] | |

| head | n | coverage of the nominal 80 % interval | median ln(hi/lo) |
|---|---|---|---|
| H6-I instance interval | 116 | 72 % | 0.40 |
| gbmf_full | 101 | 72 % | 0.92 |
| gbmf_geom | 101 | 43 % | 0.77 |
| gbmf_hard | 101 | 61 % | 0.96 |
| gbmf_norb | 101 | 70 % | 0.83 |

Per-item strict APE by surfbias strata:

| arm | all | convex (>= 0.70) | concave / irregular | plate | bowl |
|---|---|---|---|---|---|
| frozen pipeline | 20.9 [15.0, 30.6] (n=116) | 11.1 [8.8, 14.0] (n=58) | 37.2 [31.1, 46.0] (n=58) | 23.1 [14.1, 34.4] (n=70) | 17.3 [12.8, 25.7] (n=46) |
| bias-only | 14.4 [11.2, 21.0] (n=116) | 6.6 [4.9, 9.7] (n=58) | 26.3 [20.7, 36.5] (n=58) | 16.5 [11.2, 23.7] (n=70) | 13.3 [5.9, 20.3] (n=46) |
| H6-I corrected | 11.9 [9.4, 17.0] (n=116) | 9.4 [6.3, 12.0] (n=58) | 17.6 [11.0, 26.3] (n=58) | 13.5 [9.2, 21.2] (n=70) | 10.3 [7.9, 17.1] (n=46) |

## `ngval`, recipe all (127 scenes)

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs A1 + frozen pipeline volume | signed median % |
|---|---|---|---|---|---|
| A1 + frozen pipeline volume | 333 | 10.9 [8.5, 12.5] | 13.9 | ref | |
| oracle identity + frozen pipeline volume (ceiling, GT) | 333 | 10.9 [8.5, 12.3] | 14.0 | 0.0 [-0.5, 0.4] | |
| H2 soft allocation (phase 1) | 333 | 19.5 [15.7, 22.9] | 27.9 | 8.6 [4.6, 12.6] | |
| H6-I corrected (GBM) | 333 | 10.2 [9.0, 11.3] | 11.3 | -0.7 [-3.0, 2.2] | |
| bias-only correction | 333 | 10.3 [8.9, 11.5] | 12.6 | -0.6 [-2.4, 1.6] | |
| H6-F gbmf_full | 333 | 19.4 [16.7, 22.1] | 23.9 | 8.4 [5.5, 11.7] | |
| H6-F gbmf_full + sum-to-total | 333 | 17.1 [15.7, 18.9] | 21.6 | 6.2 [4.2, 9.0] | |
| H6-F gbmf_geom | 333 | 36.0 [31.5, 38.0] | 43.0 | 25.1 [20.2, 28.5] | |
| H6-F gbmf_geom + sum-to-total | 333 | 28.3 [24.6, 33.6] | 37.0 | 17.4 [13.8, 23.0] | |
| H6-F gbmf_hard | 333 | 36.5 [33.0, 39.5] | 42.8 | 25.5 [21.9, 29.5] | |
| H6-F gbmf_hard + sum-to-total | 333 | 26.4 [23.6, 32.7] | 36.1 | 15.5 [12.4, 22.2] | |
| H6-F gbmf_norb | 333 | 18.6 [15.8, 20.8] | 22.9 | 7.6 [4.6, 10.8] | |
| H6-F gbmf_norb + sum-to-total | 333 | 16.5 [15.0, 18.9] | 21.4 | 5.6 [3.6, 8.8] | |

Per scored GT item, strict:

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs frozen pipeline | signed median % |
|---|---|---|---|---|---|
| frozen pipeline | 383 | 11.6 [10.0, 13.0] | 14.9 | ref | |
| H6-I corrected | 383 | 10.5 [9.1, 11.9] | 11.6 | -1.1 [-3.3, 1.2] | |
| bias-only | 383 | 10.4 [9.1, 11.9] | 13.4 | -1.2 [-2.7, 0.4] | |

| head | n | coverage of the nominal 80 % interval | median ln(hi/lo) |
|---|---|---|---|
| H6-I instance interval | 383 | 86 % | 0.43 |
| gbmf_full | 333 | 72 % | 0.69 |
| gbmf_geom | 333 | 48 % | 0.74 |
| gbmf_hard | 333 | 50 % | 0.74 |
| gbmf_norb | 333 | 62 % | 0.56 |

Per-item strict APE by surfbias strata:

| arm | all | convex (>= 0.94) | concave / irregular | plate | bowl |
|---|---|---|---|---|---|
| frozen pipeline | 11.6 [10.0, 13.0] (n=383) | 8.0 [6.9, 10.8] (n=192) | 15.3 [13.0, 18.2] (n=191) | 10.8 [7.9, 12.9] (n=227) | 12.2 [10.9, 14.3] (n=156) |
| bias-only | 10.4 [9.1, 11.9] (n=383) | 9.9 [7.8, 11.4] (n=192) | 11.9 [9.4, 14.4] (n=191) | 10.4 [8.7, 13.0] (n=227) | 10.6 [8.9, 12.7] (n=156) |
| H6-I corrected | 10.5 [9.1, 11.9] (n=383) | 12.1 [10.5, 12.9] (n=192) | 8.2 [6.9, 10.5] (n=191) | 10.5 [8.9, 12.3] (n=227) | 10.4 [7.7, 12.2] (n=156) |

## `ngval`, recipe v1 (83 scenes)

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs A1 + frozen pipeline volume | signed median % |
|---|---|---|---|---|---|
| A1 + frozen pipeline volume | 215 | 11.4 [8.6, 12.8] | 14.2 | ref | |
| oracle identity + frozen pipeline volume (ceiling, GT) | 215 | 11.5 [9.0, 12.8] | 14.2 | 0.2 [-0.2, 0.6] | |
| H2 soft allocation (phase 1) | 215 | 21.4 [15.5, 24.7] | 29.1 | 10.0 [4.0, 13.9] | |
| H6-I corrected (GBM) | 215 | 10.1 [8.5, 11.3] | 11.2 | -1.3 [-3.4, 1.4] | |
| bias-only correction | 215 | 11.5 [9.3, 13.6] | 13.6 | 0.1 [-2.3, 2.7] | |
| H6-F gbmf_full | 215 | 19.4 [16.2, 22.3] | 24.1 | 8.0 [4.7, 11.6] | |
| H6-F gbmf_full + sum-to-total | 215 | 18.2 [16.3, 21.0] | 22.9 | 6.8 [4.9, 10.4] | |
| H6-F gbmf_geom | 215 | 36.9 [31.5, 40.0] | 43.8 | 25.5 [20.1, 29.2] | |
| H6-F gbmf_geom + sum-to-total | 215 | 31.9 [25.8, 35.6] | 37.8 | 20.6 [14.1, 25.0] | |
| H6-F gbmf_hard | 215 | 37.4 [34.2, 40.9] | 44.0 | 26.0 [22.7, 30.2] | |
| H6-F gbmf_hard + sum-to-total | 215 | 28.7 [23.9, 36.7] | 37.0 | 17.3 [12.5, 26.1] | |
| H6-F gbmf_norb | 215 | 19.2 [15.4, 22.2] | 23.3 | 7.8 [4.1, 11.3] | |
| H6-F gbmf_norb + sum-to-total | 215 | 18.1 [15.4, 21.5] | 22.8 | 6.7 [4.2, 10.2] | |

Per scored GT item, strict:

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs frozen pipeline | signed median % |
|---|---|---|---|---|---|
| frozen pipeline | 249 | 11.7 [10.0, 13.0] | 15.0 | ref | |
| H6-I corrected | 249 | 10.4 [8.5, 11.7] | 11.5 | -1.4 [-3.8, 0.7] | |
| bias-only | 249 | 11.6 [9.5, 14.0] | 14.1 | -0.1 [-2.6, 2.1] | |

| head | n | coverage of the nominal 80 % interval | median ln(hi/lo) |
|---|---|---|---|
| H6-I instance interval | 249 | 84 % | 0.43 |
| gbmf_full | 215 | 70 % | 0.70 |
| gbmf_geom | 215 | 47 % | 0.75 |
| gbmf_hard | 215 | 48 % | 0.74 |
| gbmf_norb | 215 | 61 % | 0.59 |

Per-item strict APE by surfbias strata:

| arm | all | convex (>= 0.94) | concave / irregular | plate | bowl |
|---|---|---|---|---|---|
| frozen pipeline | 11.7 [10.0, 13.0] (n=249) | 9.3 [7.3, 11.7] (n=125) | 14.7 [11.9, 16.7] (n=124) | 11.3 [8.4, 12.9] (n=148) | 12.3 [10.1, 16.0] (n=101) |
| bias-only | 11.6 [9.5, 14.0] (n=249) | 11.6 [8.9, 14.7] (n=125) | 10.9 [8.6, 14.4] (n=124) | 11.3 [8.7, 13.7] (n=148) | 12.5 [8.9, 16.5] (n=101) |
| H6-I corrected | 10.4 [8.5, 11.7] (n=249) | 11.3 [10.2, 12.9] (n=125) | 8.1 [6.9, 10.4] (n=124) | 9.8 [8.1, 11.8] (n=148) | 10.5 [7.7, 12.9] (n=101) |

## `ngval`, recipe v2 (44 scenes)

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs A1 + frozen pipeline volume | signed median % |
|---|---|---|---|---|---|
| A1 + frozen pipeline volume | 118 | 8.5 [6.0, 13.7] | 13.5 | ref | |
| oracle identity + frozen pipeline volume (ceiling, GT) | 118 | 8.3 [5.7, 13.5] | 13.6 | -0.3 [-2.2, 0.0] | |
| H2 soft allocation (phase 1) | 118 | 18.6 [13.4, 22.7] | 25.8 | 10.1 [3.5, 14.9] | |
| H6-I corrected (GBM) | 118 | 10.7 [7.3, 13.5] | 11.5 | 2.2 [-5.8, 6.7] | |
| bias-only correction | 118 | 8.8 [7.3, 10.4] | 10.9 | 0.3 [-4.6, 3.0] | |
| H6-F gbmf_full | 118 | 19.6 [15.3, 24.3] | 23.7 | 11.1 [3.3, 15.9] | |
| H6-F gbmf_full + sum-to-total | 118 | 15.7 [11.8, 17.0] | 19.2 | 7.1 [-0.5, 9.9] | |
| H6-F gbmf_geom | 118 | 32.4 [26.7, 39.1] | 41.4 | 23.9 [15.1, 30.8] | |
| H6-F gbmf_geom + sum-to-total | 118 | 26.1 [18.3, 32.7] | 35.6 | 17.6 [7.9, 24.2] | |
| H6-F gbmf_hard | 118 | 32.0 [27.0, 40.0] | 40.5 | 23.5 [16.1, 32.5] | |
| H6-F gbmf_hard + sum-to-total | 118 | 24.7 [17.5, 32.6] | 34.4 | 16.2 [6.3, 23.8] | |
| H6-F gbmf_norb | 118 | 18.4 [13.4, 20.8] | 22.0 | 9.9 [2.3, 13.3] | |
| H6-F gbmf_norb + sum-to-total | 118 | 14.8 [11.8, 17.0] | 19.0 | 6.3 [-0.3, 9.9] | |

Per scored GT item, strict:

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs frozen pipeline | signed median % |
|---|---|---|---|---|---|
| frozen pipeline | 134 | 11.1 [7.1, 14.7] | 14.8 | ref | |
| H6-I corrected | 134 | 11.5 [8.2, 14.0] | 11.8 | 0.5 [-5.8, 5.9] | |
| bias-only | 134 | 9.0 [7.6, 10.7] | 12.1 | -2.0 [-5.0, 1.9] | |

| head | n | coverage of the nominal 80 % interval | median ln(hi/lo) |
|---|---|---|---|
| H6-I instance interval | 134 | 90 % | 0.44 |
| gbmf_full | 118 | 75 % | 0.67 |
| gbmf_geom | 118 | 50 % | 0.70 |
| gbmf_hard | 118 | 53 % | 0.73 |
| gbmf_norb | 118 | 64 % | 0.54 |

Per-item strict APE by surfbias strata:

| arm | all | convex (>= 0.94) | concave / irregular | plate | bowl |
|---|---|---|---|---|---|
| frozen pipeline | 11.1 [7.1, 14.7] (n=134) | 6.7 [4.4, 10.0] (n=67) | 19.6 [12.7, 25.4] (n=67) | 8.3 [6.8, 17.7] (n=79) | 11.4 [6.1, 15.8] (n=55) |
| bias-only | 9.0 [7.6, 10.7] (n=134) | 6.8 [5.6, 8.8] (n=67) | 13.1 [8.9, 15.8] (n=67) | 8.8 [7.4, 13.4] (n=79) | 9.1 [6.7, 10.7] (n=55) |
| H6-I corrected | 11.5 [8.2, 14.0] (n=134) | 12.2 [9.6, 14.0] (n=67) | 9.5 [5.9, 14.7] (n=67) | 12.2 [8.5, 15.0] (n=79) | 9.5 [6.3, 12.9] (n=55) |
