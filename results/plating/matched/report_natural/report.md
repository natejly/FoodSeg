# Tidy vs natural plating (docs/PLATING.md)

pairs kept 51 of 53; per-arm errors / missing: tidy: 0 / 0; natural: 0 / 0

Matched pairs: 51 scenes, 156 natural / 156 tidy scored items; bootstrap 2000 scene-clustered draws.

## Headline: median APE % [95 % CI] (strict: a missed item is -100 %)

| arm | per-item | per-name total | per-scan total | item bias (signed median) | missed items |
|---|---|---|---|---|---|
| tidy | 14.7 [10.5, 16.6] (n=156) | 14.7 [10.7, 17.4] (n=125) | 12.7 [10.6, 16.6] (n=51) | 10.9 [5.4, 15.7] | 0 |
| natural | 18.6 [13.0, 24.3] (n=156) | 16.9 [12.8, 24.5] (n=125) | 19.3 [13.1, 24.6] (n=51) | 16.4 [11.4, 22.0] | 0 |

Natural - tidy (points): per-item 3.9 [0.4, 8.3]; per-item paired on the same item 4.8 [3.2, 7.3] (n=156); per-name 2.2 [-1.3, 8.6]; per-scan 6.6 [0.9, 9.6].

## Touching penalty inside each arm (exact-mesh contact: any other item within 1.5 mm)

| arm | touching | isolated | touching - isolated | share of items touching |
|---|---|---|---|---|
| tidy | 15.4 [11.3, 17.7] (n=82) | 12.1 [9.6, 19.2] (n=74) | 3.2 [-5.2, 6.8] | 53 % |
| natural | 18.3 [12.3, 24.3] (n=98) | 19.6 [12.3, 30.8] (n=58) | -1.3 [-13.5, 6.7] | 63 % |

## Natural arm by factor (median APE %, paired delta vs the same item in the tidy arm)

| stratum | n | natural APE | paired natural - tidy |
|---|---|---|---|
| all | 156 | 18.6 [13.0, 24.3] | 4.8 [3.2, 7.3] |
| isolated | 58 | 19.6 [12.3, 30.8] | 6.2 [3.2, 10.6] |
| touching | 98 | 18.3 [12.3, 24.3] | 4.1 [1.7, 6.7] |
| support: dish only | 129 | 18.0 [12.8, 24.3] | 4.3 [2.2, 7.1] |
| support: on an item | 27 | 21.0 [12.8, 32.6] | 5.8 [2.1, 16.2] |
| leaning | 51 | 17.7 [12.2, 22.5] | 4.6 [-0.0, 7.5] |
| scan axis vertical (tilt < 10 deg, flips folded) | 24 | 19.1 [10.6, 30.2] | 2.2 [-5.2, 19.7] |
| tilted 10-30 deg | 59 | 18.6 [11.4, 27.1] | 5.7 [1.1, 9.5] |
| tilted >= 30 deg | 73 | 18.6 [13.2, 26.9] | 5.6 [3.0, 7.6] |
| flipped (scan up axis > 120 deg off) | 19 | 20.2 [11.1, 36.8] | 7.6 [1.7, 19.0] |
| underside not turned up (scan up axis <= 105 deg off) | 127 | 18.8 [13.6, 24.6] | 4.6 [2.4, 7.3] |
| underside partly up (> 105 deg off) | 29 | 17.0 [11.1, 28.0] | 6.1 [1.7, 8.4] |
| hidden share <= 0.45 | 52 | 17.0 [12.1, 24.9] | 6.0 [3.2, 8.4] |
| hidden share 0.45-0.54 | 52 | 16.4 [10.5, 21.2] | 3.7 [-1.7, 7.6] |
| hidden share > 0.54 | 52 | 27.2 [13.8, 42.8] | 4.8 [0.3, 11.8] |
| occluded by neighbours > 10 % | 21 | 13.5 [5.2, 29.1] | -1.7 [-5.2, 12.8] |

## Which factor matters most (|ln est/gt| on standardised factors; scene-clustered bootstrap; both arms pooled and natural alone)

| factor | pooled coef per SD [95 % CI] | R^2 lost if dropped | natural-only coef [CI] |
|---|---|---|---|
| touching | -0.012 [-0.040, +0.011] | 0.004 | -0.024 [-0.060, +0.005] |
| on_item | +0.001 [-0.018, +0.021] | 0.000 | +0.003 [-0.024, +0.029] |
| tilt_axis | +0.016 [-0.005, +0.038] | 0.009 | +0.002 [-0.022, +0.032] |
| flipped | +0.007 [-0.012, +0.026] | 0.001 | -0.001 [-0.031, +0.031] |
| hidden | +0.034 [+0.009, +0.060] | 0.034 | +0.031 [+0.003, +0.059] |
| occluded | -0.019 [-0.039, +0.002] | 0.010 | -0.015 [-0.047, +0.019] |
| log_size | -0.043 [-0.064, -0.021] | 0.061 | -0.057 [-0.088, -0.028] |

R^2 pooled 0.102 (n=312, 51 scenes).
