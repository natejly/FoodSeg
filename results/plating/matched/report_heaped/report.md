# Tidy vs natural plating (docs/PLATING.md)

pairs kept 22 of 23; per-arm errors / missing: tidy: 0 / 0; heaped: 0 / 0

Matched pairs: 22 scenes, 68 natural / 68 tidy scored items; bootstrap 2000 scene-clustered draws.

## Headline: median APE % [95 % CI] (strict: a missed item is -100 %)

| arm | per-item | per-name total | per-scan total | item bias (signed median) | missed items |
|---|---|---|---|---|---|
| tidy | 13.2 [7.9, 17.7] (n=68) | 13.2 [8.8, 19.4] (n=52) | 9.4 [5.2, 17.6] (n=22) | 9.4 [3.2, 16.9] | 0 |
| heaped | 15.8 [11.3, 21.3] (n=68) | 15.0 [10.0, 19.1] (n=52) | 13.5 [9.9, 18.5] (n=22) | 12.0 [6.5, 17.5] | 0 |

Natural - tidy (points): per-item 2.7 [-2.4, 6.7]; per-item paired on the same item 2.5 [0.0, 6.3] (n=68); per-name 1.9 [-4.3, 6.3]; per-scan 4.1 [-1.1, 8.7].

## Touching penalty inside each arm (exact-mesh contact: any other item within 1.5 mm)

| arm | touching | isolated | touching - isolated | share of items touching |
|---|---|---|---|---|
| tidy | 14.8 [7.4, 19.4] (n=39) | 10.5 [5.9, 30.5] (n=29) | 4.3 [-16.5, 9.8] | 57 % |
| heaped | 16.8 [7.7, 24.2] (n=45) | 15.1 [9.8, 18.8] (n=23) | 1.7 [-7.5, 11.5] | 66 % |

## Natural arm by factor (median APE %, paired delta vs the same item in the tidy arm)

| stratum | n | natural APE | paired natural - tidy |
|---|---|---|---|
| all | 68 | 15.8 [11.3, 21.3] | 2.5 [0.0, 6.3] |
| isolated | 23 | 15.1 [9.8, 18.8] | 2.7 [-3.3, 6.3] |
| touching | 45 | 16.8 [7.7, 24.2] | 2.4 [-0.6, 6.9] |
| support: dish only | 55 | 12.4 [7.7, 23.5] | 2.4 [0.1, 5.8] |
| support: on an item | 13 | 17.6 [14.1, 24.2] | 5.2 [-11.8, 10.1] |
| leaning | 23 | 11.5 [5.2, 17.8] | -0.8 [-5.2, 5.0] |
| scan axis vertical (tilt < 10 deg, flips folded) | 10 | 16.2 [4.7, 28.0] | 5.1 [-2.2, 8.1] |
| tilted 10-30 deg | 17 | 17.3 [9.2, 39.0] | 0.5 [-7.7, 6.4] |
| tilted >= 30 deg | 41 | 15.0 [8.1, 19.7] | 2.7 [-1.7, 6.9] |
| flipped (scan up axis > 120 deg off) | 17 | 29.9 [17.1, 63.5] | 9.0 [6.3, 22.7] |
| underside not turned up (scan up axis <= 105 deg off) | 50 | 11.5 [7.7, 16.9] | 0.3 [-3.3, 3.7] |
| underside partly up (> 105 deg off) | 18 | 33.8 [17.6, 63.5] | 8.6 [5.6, 20.2] |
| hidden share <= 0.45 | 23 | 11.5 [7.0, 17.8] | 2.7 [0.1, 6.9] |
| hidden share 0.45-0.56 | 22 | 15.0 [7.1, 28.0] | 5.1 [0.0, 8.0] |
| hidden share > 0.56 | 23 | 23.0 [16.8, 53.6] | -2.2 [-8.0, 9.7] |
| occluded by neighbours > 10 % | 13 | 7.7 [2.2, 40.1] | 3.8 [-4.0, 21.5] |

## Which factor matters most (|ln est/gt| on standardised factors; scene-clustered bootstrap; both arms pooled and natural alone)

| factor | pooled coef per SD [95 % CI] | R^2 lost if dropped | natural-only coef [CI] |
|---|---|---|---|
| touching | -0.001 [-0.030, +0.033] | 0.000 | +0.010 [-0.027, +0.058] |
| on_item | +0.006 [-0.029, +0.039] | 0.001 | +0.005 [-0.049, +0.052] |
| tilt_axis | -0.003 [-0.037, +0.024] | 0.000 | -0.022 [-0.053, +0.017] |
| flipped | +0.041 [+0.022, +0.066] | 0.044 | +0.045 [+0.013, +0.090] |
| hidden | +0.052 [-0.002, +0.094] | 0.069 | +0.055 [-0.015, +0.094] |
| occluded | -0.009 [-0.064, +0.037] | 0.002 | -0.014 [-0.085, +0.051] |
| log_size | -0.029 [-0.059, +0.006] | 0.023 | -0.041 [-0.079, +0.007] |

R^2 pooled 0.143 (n=136, 22 scenes).
