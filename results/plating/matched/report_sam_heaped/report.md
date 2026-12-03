# Tidy vs natural plating (docs/PLATING.md)

pairs kept 22 of 56; per-arm errors / missing: tidy: 0 / 3; heaped: 0 / 33

Matched pairs: 22 scenes, 68 natural / 68 tidy scored items; bootstrap 2000 scene-clustered draws.

## Headline: median APE % [95 % CI] (strict: a missed item is -100 %)

| arm | per-item | per-name total | per-scan total | item bias (signed median) | missed items |
|---|---|---|---|---|---|
| tidy | 13.4 [8.5, 17.3] (n=68) | 13.4 [10.0, 17.4] (n=52) | 8.4 [6.7, 12.7] (n=22) | 6.5 [-0.1, 15.0] | 0 |
| heaped | 14.6 [10.4, 19.9] (n=68) | 14.8 [11.3, 20.4] (n=52) | 9.3 [5.7, 14.9] (n=22) | 12.8 [2.9, 17.4] | 0 |

heaped - tidy (points): per-item 1.2 [-3.4, 6.3]; per-item paired on the same item 2.3 [0.9, 4.8] (n=68); per-name 1.4 [-3.1, 5.7]; per-scan 0.9 [-2.3, 4.7].

## Touching penalty inside each arm (exact-mesh contact: any other item within 1.5 mm)

| arm | touching | isolated | touching - isolated | share of items touching |
|---|---|---|---|---|
| tidy | 14.7 [6.0, 17.4] (n=39) | 12.8 [8.3, 30.5] (n=29) | 1.9 [-17.4, 7.2] | 57 % |
| heaped | 14.9 [7.1, 27.0] (n=45) | 14.3 [8.8, 17.5] (n=23) | 0.6 [-8.3, 12.7] | 66 % |

## heaped arm by factor (median APE %, paired delta vs the same item in the tidy arm)

| stratum | n | natural APE | paired natural - tidy |
|---|---|---|---|
| all | 68 | 14.6 [10.4, 19.9] | 2.3 [0.9, 4.8] |
| isolated | 23 | 14.3 [8.8, 17.5] | 1.7 [-3.4, 4.5] |
| touching | 45 | 14.9 [7.1, 27.0] | 3.6 [0.9, 8.1] |
| support: dish only | 55 | 13.9 [8.8, 18.9] | 2.1 [0.1, 4.5] |
| support: on an item | 13 | 19.8 [8.8, 26.6] | 4.5 [-13.5, 15.3] |
| leaning | 23 | 11.3 [6.1, 22.5] | 2.1 [-5.5, 7.8] |
| scan axis vertical (tilt < 10 deg, flips folded) | 10 | 11.5 [3.1, 19.8] | 2.0 [-3.2, 4.2] |
| tilted 10-30 deg | 17 | 18.9 [5.7, 50.8] | 1.4 [-7.4, 8.4] |
| tilted >= 30 deg | 41 | 11.8 [8.9, 21.3] | 4.5 [-1.2, 9.7] |
| flipped (scan up axis > 120 deg off) | 17 | 19.9 [16.2, 32.1] | 8.4 [4.2, 13.9] |
| underside not turned up (scan up axis <= 105 deg off) | 50 | 11.5 [8.7, 17.2] | 1.5 [-1.1, 4.3] |
| underside partly up (> 105 deg off) | 18 | 21.0 [16.2, 39.5] | 8.3 [-7.4, 13.9] |
| hidden share <= 0.45 | 23 | 10.4 [6.9, 19.8] | 2.4 [0.9, 8.1] |
| hidden share 0.45-0.56 | 22 | 15.2 [6.1, 35.6] | 4.7 [0.8, 8.4] |
| hidden share > 0.56 | 23 | 18.9 [11.3, 40.0] | 0.9 [-7.4, 6.3] |
| occluded by neighbours > 10 % | 13 | 10.4 [3.2, 21.3] | 5.3 [-16.3, 12.3] |

## Which factor matters most (|ln est/gt| on standardised factors; scene-clustered bootstrap; both arms pooled and the plated arm alone)

| factor | pooled coef per SD [95 % CI] | R^2 lost if dropped | plated-arm-only coef [CI] |
|---|---|---|---|
| touching | +0.061 [-0.027, +0.227] | 0.013 | +0.088 [-0.012, +0.268] |
| on_item | -0.021 [-0.094, +0.034] | 0.002 | -0.053 [-0.178, +0.029] |
| tilt_axis | -0.045 [-0.187, +0.036] | 0.008 | -0.081 [-0.235, +0.028] |
| flipped | +0.016 [-0.029, +0.049] | 0.001 | +0.000 [-0.076, +0.063] |
| hidden | +0.033 [-0.048, +0.085] | 0.004 | +0.034 [-0.057, +0.080] |
| occluded | -0.057 [-0.145, +0.002] | 0.010 | -0.092 [-0.192, -0.015] |
| log_size | -0.019 [-0.060, +0.081] | 0.001 | -0.045 [-0.095, +0.074] |

R^2 pooled 0.031 (n=136, 22 scenes).
