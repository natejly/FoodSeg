# H6 DEV pilot (65 scene-dump pairs, 40 distinct scenes)


## leave-scene-out, dump `food`

Per-name volume APE (A1 names for the instance model):

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs A1 + frozen pipeline volume | signed median % |
|---|---|---|---|---|---|
| A1 + frozen pipeline volume | 104 | 14.9 [12.2, 20.6] | 24.9 | ref | |
| oracle identity + frozen pipeline volume (ceiling, GT) | 104 | 14.7 [12.0, 20.3] | 22.3 | -0.2 [-2.5, 0.0] | |
| H2 soft allocation (phase 1) | 104 | 30.6 [23.9, 57.7] | 47.1 | 15.7 [9.6, 39.9] | |
| H6-I corrected (GBM) | 104 | 15.0 [11.9, 19.7] | 22.2 | 0.1 [-4.5, 3.1] | |
| bias-only correction | 104 | 14.0 [10.2, 19.4] | 23.2 | -0.9 [-4.1, 0.9] | |
| H6-F gbmf_full | 104 | 16.9 [11.7, 23.4] | 27.2 | 2.0 [-4.7, 8.0] | |
| H6-F gbmf_full + sum-to-total | 104 | 19.4 [12.0, 25.6] | 31.6 | 4.5 [-1.7, 9.0] | |
| H6-F gbmf_geom | 104 | 29.3 [20.4, 39.1] | 33.6 | 14.4 [4.2, 23.6] | |
| H6-F gbmf_geom + sum-to-total | 104 | 32.5 [24.6, 36.2] | 38.5 | 17.6 [9.7, 21.6] | |
| H6-F gbmf_hard | 104 | 28.8 [22.3, 33.7] | 33.5 | 13.9 [5.4, 18.0] | |
| H6-F gbmf_hard + sum-to-total | 104 | 30.5 [16.6, 37.6] | 35.7 | 15.7 [3.1, 20.5] | |
| H6-F gbmf_norb | 104 | 17.7 [12.4, 23.1] | 26.7 | 2.8 [-4.4, 6.6] | |
| H6-F gbmf_norb + sum-to-total | 104 | 15.6 [12.9, 25.4] | 30.9 | 0.7 [-3.1, 6.8] | |

signed median error %: A1 + frozen pipeline volume: +6.6; oracle identity + frozen pipeline volume (ceiling, GT): +7.2; H2 soft allocation (phase 1): +15.5; H6-I corrected (GBM): +1.6; bias-only correction: +1.1; H6-F gbmf_full: -1.5; H6-F gbmf_full + sum-to-total: +4.9; H6-F gbmf_geom: +1.1; H6-F gbmf_geom + sum-to-total: +8.4; H6-F gbmf_hard: +4.7; H6-F gbmf_hard + sum-to-total: +3.2; H6-F gbmf_norb: -2.0; H6-F gbmf_norb + sum-to-total: +4.3

Per scored GT item, strict (matched instance, missed = 100 %):

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs frozen pipeline | signed median % |
|---|---|---|---|---|---|
| frozen pipeline | 122 | 15.6 [12.5, 20.6] | 22.6 | ref | |
| H6-I corrected | 122 | 13.5 [10.0, 17.5] | 18.4 | -2.0 [-6.9, 1.2] | |
| bias-only | 122 | 14.9 [10.9, 19.3] | 21.0 | -0.7 [-4.3, 1.1] | |

Interval calibration:

| head | n | coverage of the nominal 80 % interval | median ln(hi/lo) |
|---|---|---|---|
| H6-I instance interval | 121 | 64 % | 0.36 |
| gbmf_full | 104 | 65 % | 0.79 |
| gbmf_geom | 104 | 70 % | 0.97 |
| gbmf_hard | 104 | 69 % | 0.88 |
| gbmf_norb | 104 | 66 % | 0.77 |

## leave-scene-out, dump `single`

Per-name volume APE (A1 names for the instance model):

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs A1 + frozen pipeline volume | signed median % |
|---|---|---|---|---|---|
| A1 + frozen pipeline volume | 67 | 14.5 [10.2, 22.9] | 25.8 | ref | |
| oracle identity + frozen pipeline volume (ceiling, GT) | 67 | 13.8 [10.2, 21.2] | 23.0 | -0.7 [-4.5, 0.0] | |
| H2 soft allocation (phase 1) | 67 | 29.5 [20.1, 60.2] | 44.9 | 15.0 [6.5, 41.8] | |
| H6-I corrected (GBM) | 67 | 15.0 [10.7, 21.7] | 22.8 | 0.5 [-6.8, 5.8] | |
| bias-only correction | 67 | 12.4 [8.8, 20.8] | 24.4 | -2.1 [-5.1, 2.1] | |
| H6-F gbmf_full | 67 | 17.9 [12.6, 33.4] | 32.3 | 3.4 [-2.0, 14.5] | |
| H6-F gbmf_full + sum-to-total | 67 | 23.5 [11.9, 41.3] | 35.4 | 9.0 [0.0, 18.7] | |
| H6-F gbmf_geom | 67 | 32.5 [25.1, 40.7] | 37.3 | 18.0 [9.0, 25.3] | |
| H6-F gbmf_geom + sum-to-total | 67 | 29.5 [18.4, 38.4] | 37.6 | 15.0 [5.7, 23.2] | |
| H6-F gbmf_hard | 67 | 30.4 [22.7, 43.7] | 38.6 | 15.9 [6.3, 27.6] | |
| H6-F gbmf_hard + sum-to-total | 67 | 29.6 [16.6, 42.8] | 37.8 | 15.1 [3.6, 26.8] | |
| H6-F gbmf_norb | 67 | 18.8 [11.2, 29.0] | 30.8 | 4.3 [-2.6, 10.9] | |
| H6-F gbmf_norb + sum-to-total | 67 | 19.2 [10.9, 37.9] | 33.5 | 4.7 [-2.2, 17.7] | |

signed median error %: A1 + frozen pipeline volume: +5.5; oracle identity + frozen pipeline volume (ceiling, GT): +5.5; H2 soft allocation (phase 1): +11.9; H6-I corrected (GBM): -2.0; bias-only correction: -1.5; H6-F gbmf_full: -2.1; H6-F gbmf_full + sum-to-total: +2.1; H6-F gbmf_geom: -0.2; H6-F gbmf_geom + sum-to-total: +4.1; H6-F gbmf_hard: +4.4; H6-F gbmf_hard + sum-to-total: +0.5; H6-F gbmf_norb: +0.0; H6-F gbmf_norb + sum-to-total: +1.0

Per scored GT item, strict (matched instance, missed = 100 %):

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs frozen pipeline | signed median % |
|---|---|---|---|---|---|
| frozen pipeline | 79 | 15.0 [11.0, 22.9] | 23.7 | ref | |
| H6-I corrected | 79 | 13.3 [10.0, 17.5] | 19.3 | -1.8 [-8.5, 2.0] | |
| bias-only | 79 | 14.5 [10.8, 23.3] | 22.6 | -0.5 [-4.9, 2.5] | |

Interval calibration:

| head | n | coverage of the nominal 80 % interval | median ln(hi/lo) |
|---|---|---|---|
| H6-I instance interval | 78 | 64 % | 0.37 |
| gbmf_full | 67 | 60 % | 0.78 |
| gbmf_geom | 67 | 64 % | 0.93 |
| gbmf_hard | 67 | 63 % | 0.88 |
| gbmf_norb | 67 | 63 % | 0.77 |

## leave-food-category-out, dump `food`

Per-name volume APE (A1 names for the instance model):

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs A1 + frozen pipeline volume | signed median % |
|---|---|---|---|---|---|
| A1 + frozen pipeline volume | 104 | 14.9 [12.2, 20.6] | 24.9 | ref | |
| oracle identity + frozen pipeline volume (ceiling, GT) | 104 | 14.7 [12.0, 20.3] | 22.3 | -0.2 [-2.5, 0.0] | |
| H2 soft allocation (phase 1) | 104 | 30.6 [23.9, 57.7] | 47.1 | 15.7 [9.6, 39.9] | |
| H6-I corrected (GBM) | 104 | 14.5 [11.8, 19.4] | 23.7 | -0.4 [-4.9, 4.4] | |
| bias-only correction | 104 | 13.6 [10.4, 20.2] | 23.2 | -1.3 [-5.0, 0.8] | |
| H6-F gbmf_full | 104 | 20.2 [15.8, 26.1] | 29.4 | 5.3 [-0.5, 10.2] | |
| H6-F gbmf_full + sum-to-total | 104 | 25.6 [21.0, 40.2] | 38.3 | 10.7 [5.9, 19.9] | |
| H6-F gbmf_geom | 104 | 38.6 [31.0, 45.5] | 42.5 | 23.7 [15.6, 30.2] | |
| H6-F gbmf_geom + sum-to-total | 104 | 38.2 [32.0, 45.9] | 46.7 | 23.3 [16.4, 29.9] | |
| H6-F gbmf_hard | 104 | 35.5 [26.9, 43.1] | 40.7 | 20.6 [12.9, 26.5] | |
| H6-F gbmf_hard + sum-to-total | 104 | 34.5 [26.7, 44.3] | 44.8 | 19.6 [11.6, 26.5] | |
| H6-F gbmf_norb | 104 | 18.5 [14.8, 24.5] | 28.7 | 3.6 [-1.9, 8.8] | |
| H6-F gbmf_norb + sum-to-total | 104 | 24.9 [20.5, 33.4] | 37.7 | 10.0 [5.8, 15.9] | |

signed median error %: A1 + frozen pipeline volume: +6.6; oracle identity + frozen pipeline volume (ceiling, GT): +7.2; H2 soft allocation (phase 1): +15.5; H6-I corrected (GBM): +2.7; bias-only correction: -0.3; H6-F gbmf_full: -1.3; H6-F gbmf_full + sum-to-total: +16.8; H6-F gbmf_geom: +2.4; H6-F gbmf_geom + sum-to-total: +20.5; H6-F gbmf_hard: +9.9; H6-F gbmf_hard + sum-to-total: +15.3; H6-F gbmf_norb: -1.1; H6-F gbmf_norb + sum-to-total: +18.0

Per scored GT item, strict (matched instance, missed = 100 %):

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs frozen pipeline | signed median % |
|---|---|---|---|---|---|
| frozen pipeline | 122 | 15.6 [12.5, 20.6] | 22.6 | ref | |
| H6-I corrected | 122 | 13.1 [10.5, 18.3] | 19.8 | -2.5 [-7.0, 1.6] | |
| bias-only | 122 | 14.3 [11.3, 20.1] | 21.0 | -1.3 [-4.8, 1.2] | |

Interval calibration:

| head | n | coverage of the nominal 80 % interval | median ln(hi/lo) |
|---|---|---|---|
| H6-I instance interval | 121 | 65 % | 0.36 |
| gbmf_full | 104 | 69 % | 0.77 |
| gbmf_geom | 104 | 65 % | 0.96 |
| gbmf_hard | 104 | 66 % | 0.91 |
| gbmf_norb | 104 | 66 % | 0.83 |

## leave-food-category-out, dump `single`

Per-name volume APE (A1 names for the instance model):

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs A1 + frozen pipeline volume | signed median % |
|---|---|---|---|---|---|
| A1 + frozen pipeline volume | 67 | 14.5 [10.2, 22.9] | 25.8 | ref | |
| oracle identity + frozen pipeline volume (ceiling, GT) | 67 | 13.8 [10.2, 21.2] | 23.0 | -0.7 [-4.5, 0.0] | |
| H2 soft allocation (phase 1) | 67 | 29.5 [20.1, 60.2] | 44.9 | 15.0 [6.5, 41.8] | |
| H6-I corrected (GBM) | 67 | 13.3 [11.9, 21.3] | 24.2 | -1.2 [-6.9, 5.3] | |
| bias-only correction | 67 | 12.4 [9.3, 20.7] | 24.4 | -2.1 [-5.2, 2.2] | |
| H6-F gbmf_full | 67 | 23.1 [13.9, 33.4] | 32.8 | 8.6 [-0.0, 15.0] | |
| H6-F gbmf_full + sum-to-total | 67 | 27.7 [22.1, 43.0] | 40.3 | 13.2 [8.3, 25.5] | |
| H6-F gbmf_geom | 67 | 40.3 [30.8, 55.2] | 46.6 | 25.8 [15.7, 39.9] | |
| H6-F gbmf_geom + sum-to-total | 67 | 37.3 [27.7, 45.7] | 45.7 | 22.8 [12.5, 29.9] | |
| H6-F gbmf_hard | 67 | 37.9 [26.2, 51.2] | 45.4 | 23.4 [13.5, 34.9] | |
| H6-F gbmf_hard + sum-to-total | 67 | 38.1 [28.8, 50.7] | 46.4 | 23.6 [13.7, 31.8] | |
| H6-F gbmf_norb | 67 | 22.7 [15.1, 33.4] | 31.6 | 8.2 [0.2, 13.8] | |
| H6-F gbmf_norb + sum-to-total | 67 | 28.2 [21.8, 46.5] | 39.9 | 13.7 [8.3, 28.4] | |

signed median error %: A1 + frozen pipeline volume: +5.5; oracle identity + frozen pipeline volume (ceiling, GT): +5.5; H2 soft allocation (phase 1): +11.9; H6-I corrected (GBM): -1.6; bias-only correction: -1.5; H6-F gbmf_full: -1.5; H6-F gbmf_full + sum-to-total: +14.0; H6-F gbmf_geom: +6.3; H6-F gbmf_geom + sum-to-total: +16.7; H6-F gbmf_hard: +7.8; H6-F gbmf_hard + sum-to-total: +12.9; H6-F gbmf_norb: +0.6; H6-F gbmf_norb + sum-to-total: +11.7

Per scored GT item, strict (matched instance, missed = 100 %):

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs frozen pipeline | signed median % |
|---|---|---|---|---|---|
| frozen pipeline | 79 | 15.0 [11.0, 22.9] | 23.7 | ref | |
| H6-I corrected | 79 | 13.3 [11.1, 17.5] | 21.1 | -1.7 [-8.0, 2.9] | |
| bias-only | 79 | 14.3 [11.2, 20.6] | 22.4 | -0.8 [-5.7, 2.3] | |

Interval calibration:

| head | n | coverage of the nominal 80 % interval | median ln(hi/lo) |
|---|---|---|---|
| H6-I instance interval | 78 | 67 % | 0.39 |
| gbmf_full | 67 | 64 % | 0.80 |
| gbmf_geom | 67 | 58 % | 0.94 |
| gbmf_hard | 67 | 58 % | 0.95 |
| gbmf_norb | 67 | 64 % | 0.84 |

## 8-fold grouped CV (neural models; gradient boosting rows = leave-scene-out), dump `food`

Per-name volume APE (A1 names for the instance model):

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs A1 + frozen pipeline volume | signed median % |
|---|---|---|---|---|---|
| A1 + frozen pipeline volume | 104 | 14.9 [12.2, 20.6] | 24.9 | ref | |
| oracle identity + frozen pipeline volume (ceiling, GT) | 104 | 14.7 [12.0, 20.3] | 22.3 | -0.2 [-2.5, 0.0] | |
| H2 soft allocation (phase 1) | 104 | 30.6 [23.9, 57.7] | 47.1 | 15.7 [9.6, 39.9] | |
| H6-I corrected (GBM) | 104 | 15.0 [11.9, 19.7] | 22.2 | 0.1 [-4.5, 3.1] | |
| H6-nnh_full | 104 | 21.6 [16.1, 30.0] | 30.8 | 6.7 [1.1, 13.7] | |
| H6-nnh_full + sum-to-total | 104 | 24.0 [17.5, 29.6] | 32.3 | 9.1 [2.1, 14.6] | |
| H6-nnp_full | 104 | 31.0 [21.3, 35.8] | 34.3 | 16.2 [5.6, 20.5] | |
| H6-nnp_full + sum-to-total | 104 | 26.6 [18.2, 34.9] | 36.1 | 11.8 [3.2, 19.3] | |
| H6-nnp_geom | 104 | 38.9 [29.1, 42.5] | 39.7 | 24.0 [13.1, 28.0] | |
| H6-nnp_geom + sum-to-total | 104 | 31.7 [23.1, 42.0] | 40.2 | 16.8 [8.2, 25.3] | |
| H6-nnp_hard | 104 | 34.5 [27.2, 41.4] | 40.8 | 19.6 [10.2, 25.2] | |
| H6-nnp_hard + sum-to-total | 104 | 31.7 [25.5, 44.5] | 41.7 | 16.8 [9.9, 27.4] | |
| H6-nnp_norb | 104 | 26.8 [21.8, 33.1] | 32.7 | 11.9 [5.0, 18.2] | |
| H6-nnp_norb + sum-to-total | 104 | 26.2 [19.1, 33.6] | 35.7 | 11.3 [4.2, 17.9] | |

signed median error %: A1 + frozen pipeline volume: +6.6; oracle identity + frozen pipeline volume (ceiling, GT): +7.2; H2 soft allocation (phase 1): +15.5; H6-I corrected (GBM): +1.6; H6-nnh_full: -1.8; H6-nnh_full + sum-to-total: +0.3; H6-nnp_full: +0.4; H6-nnp_full + sum-to-total: +7.2; H6-nnp_geom: +4.6; H6-nnp_geom + sum-to-total: +5.3; H6-nnp_hard: +1.9; H6-nnp_hard + sum-to-total: +1.4; H6-nnp_norb: +2.0; H6-nnp_norb + sum-to-total: +8.5

Interval calibration:

| head | n | coverage of the nominal 80 % interval | median ln(hi/lo) |
|---|---|---|---|
| H6-I instance interval | 121 | 64 % | 0.36 |
| gbmf_full | 104 | 65 % | 0.79 |
| gbmf_geom | 104 | 70 % | 0.97 |
| gbmf_hard | 104 | 69 % | 0.88 |
| gbmf_norb | 104 | 66 % | 0.77 |
| nnh_full | 104 | 28 % | 0.19 |
| nnp_full | 104 | 20 % | 0.23 |
| nnp_geom | 104 | 55 % | 0.80 |
| nnp_hard | 104 | 16 % | 0.28 |
| nnp_norb | 104 | 28 % | 0.26 |

## 8-fold grouped CV (neural models; gradient boosting rows = leave-scene-out), dump `single`

Per-name volume APE (A1 names for the instance model):

| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs A1 + frozen pipeline volume | signed median % |
|---|---|---|---|---|---|
| A1 + frozen pipeline volume | 67 | 14.5 [10.2, 22.9] | 25.8 | ref | |
| oracle identity + frozen pipeline volume (ceiling, GT) | 67 | 13.8 [10.2, 21.2] | 23.0 | -0.7 [-4.5, 0.0] | |
| H2 soft allocation (phase 1) | 67 | 29.5 [20.1, 60.2] | 44.9 | 15.0 [6.5, 41.8] | |
| H6-I corrected (GBM) | 67 | 15.0 [10.7, 21.7] | 22.8 | 0.5 [-6.8, 5.8] | |
| H6-nnh_full | 67 | 32.3 [15.5, 40.5] | 35.4 | 17.8 [1.3, 25.0] | |
| H6-nnh_full + sum-to-total | 67 | 27.7 [17.2, 33.0] | 34.4 | 13.2 [2.5, 18.0] | |
| H6-nnp_full | 67 | 24.9 [19.0, 35.3] | 34.1 | 10.4 [4.3, 19.9] | |
| H6-nnp_full + sum-to-total | 67 | 23.9 [13.1, 36.4] | 33.1 | 9.4 [-2.6, 20.7] | |
| H6-nnp_geom | 67 | 40.1 [28.3, 44.8] | 41.7 | 25.6 [15.3, 30.7] | |
| H6-nnp_geom + sum-to-total | 67 | 28.2 [19.3, 40.1] | 38.0 | 13.7 [3.8, 24.6] | |
| H6-nnp_hard | 67 | 33.5 [25.8, 43.2] | 43.2 | 19.0 [11.9, 28.7] | |
| H6-nnp_hard + sum-to-total | 67 | 30.0 [24.5, 47.9] | 42.0 | 15.6 [8.6, 31.2] | |
| H6-nnp_norb | 67 | 25.3 [20.1, 30.4] | 31.2 | 10.8 [3.0, 17.4] | |
| H6-nnp_norb + sum-to-total | 67 | 22.1 [15.9, 37.5] | 32.8 | 7.6 [-0.0, 21.5] | |

signed median error %: A1 + frozen pipeline volume: +5.5; oracle identity + frozen pipeline volume (ceiling, GT): +5.5; H2 soft allocation (phase 1): +11.9; H6-I corrected (GBM): -2.0; H6-nnh_full: -0.7; H6-nnh_full + sum-to-total: +1.8; H6-nnp_full: -5.2; H6-nnp_full + sum-to-total: +4.5; H6-nnp_geom: +1.9; H6-nnp_geom + sum-to-total: +2.5; H6-nnp_hard: -2.7; H6-nnp_hard + sum-to-total: -2.8; H6-nnp_norb: -0.1; H6-nnp_norb + sum-to-total: +4.8

Interval calibration:

| head | n | coverage of the nominal 80 % interval | median ln(hi/lo) |
|---|---|---|---|
| H6-I instance interval | 78 | 64 % | 0.37 |
| gbmf_full | 67 | 60 % | 0.78 |
| gbmf_geom | 67 | 64 % | 0.93 |
| gbmf_hard | 67 | 63 % | 0.88 |
| gbmf_norb | 67 | 63 % | 0.77 |
| nnh_full | 67 | 30 % | 0.19 |
| nnp_full | 67 | 24 % | 0.25 |
| nnp_geom | 67 | 61 % | 0.84 |
| nnp_hard | 67 | 13 % | 0.27 |
| nnp_norb | 67 | 34 % | 0.26 |
