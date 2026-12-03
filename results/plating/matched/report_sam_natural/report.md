# Tidy vs natural plating (docs/PLATING.md)

pairs kept 51 of 56; per-arm errors / missing: tidy: 0 / 3; natural: 0 / 3

Matched pairs: 51 scenes, 156 natural / 156 tidy scored items; bootstrap 2000 scene-clustered draws.

## Headline: median APE % [95 % CI] (strict: a missed item is -100 %)

| arm | per-item | per-name total | per-scan total | item bias (signed median) | missed items |
|---|---|---|---|---|---|
| tidy | 13.0 [10.3, 16.3] (n=156) | 13.9 [10.5, 17.3] (n=125) | 11.9 [8.8, 16.4] (n=51) | 9.1 [3.0, 12.0] | 0 |
| natural | 16.6 [13.2, 21.0] (n=156) | 15.9 [12.6, 20.6] (n=125) | 14.4 [10.5, 21.0] (n=51) | 13.4 [8.0, 19.8] | 0 |

natural - tidy (points): per-item 3.6 [0.4, 7.2]; per-item paired on the same item 5.5 [3.3, 7.3] (n=156); per-name 2.0 [-1.0, 6.4]; per-scan 2.5 [-1.0, 9.0].

## Touching penalty inside each arm (exact-mesh contact: any other item within 1.5 mm)

| arm | touching | isolated | touching - isolated | share of items touching |
|---|---|---|---|---|
| tidy | 14.6 [9.4, 17.3] (n=82) | 12.5 [10.1, 20.9] (n=74) | 2.1 [-7.9, 6.0] | 53 % |
| natural | 16.6 [11.6, 21.3] (n=98) | 16.6 [13.0, 29.9] (n=58) | -0.0 [-13.9, 6.5] | 63 % |

## natural arm by factor (median APE %, paired delta vs the same item in the tidy arm)

| stratum | n | natural APE | paired natural - tidy |
|---|---|---|---|
| all | 156 | 16.6 [13.2, 21.0] | 5.5 [3.3, 7.3] |
| isolated | 58 | 16.6 [13.0, 29.9] | 6.7 [2.3, 11.4] |
| touching | 98 | 16.6 [11.6, 21.3] | 4.5 [1.7, 7.0] |
| support: dish only | 129 | 15.5 [12.5, 21.3] | 5.7 [2.3, 7.4] |
| support: on an item | 27 | 19.9 [9.9, 23.8] | 5.4 [-1.1, 12.1] |
| leaning | 51 | 19.0 [10.8, 24.0] | 6.0 [1.7, 10.9] |
| scan axis vertical (tilt < 10 deg, flips folded) | 24 | 12.9 [8.7, 19.8] | 0.9 [-4.1, 5.7] |
| tilted 10-30 deg | 59 | 19.4 [12.4, 28.6] | 7.0 [1.0, 11.1] |
| tilted >= 30 deg | 73 | 16.2 [12.3, 24.3] | 6.0 [2.6, 9.9] |
| flipped (scan up axis > 120 deg off) | 19 | 14.0 [7.6, 31.3] | 7.1 [-2.5, 13.6] |
| underside not turned up (scan up axis <= 105 deg off) | 127 | 19.0 [13.8, 23.2] | 6.0 [2.3, 8.3] |
| underside partly up (> 105 deg off) | 29 | 12.9 [8.2, 19.8] | 4.7 [1.7, 8.1] |
| hidden share <= 0.45 | 52 | 17.9 [12.2, 24.3] | 6.4 [4.4, 9.6] |
| hidden share 0.45-0.54 | 52 | 15.7 [9.5, 22.4] | 5.9 [1.0, 8.7] |
| hidden share > 0.54 | 52 | 18.1 [11.6, 33.7] | 2.8 [-1.1, 9.0] |
| occluded by neighbours > 10 % | 21 | 13.1 [5.4, 24.2] | 3.3 [-6.6, 10.3] |

## Which factor matters most (|ln est/gt| on standardised factors; scene-clustered bootstrap; both arms pooled and the plated arm alone)

| factor | pooled coef per SD [95 % CI] | R^2 lost if dropped | plated-arm-only coef [CI] |
|---|---|---|---|
| touching | +0.015 [-0.040, +0.098] | 0.002 | +0.010 [-0.055, +0.088] |
| on_item | -0.011 [-0.049, +0.020] | 0.001 | -0.025 [-0.076, +0.018] |
| tilt_axis | -0.005 [-0.069, +0.040] | 0.000 | -0.018 [-0.083, +0.032] |
| flipped | -0.006 [-0.028, +0.016] | 0.000 | -0.022 [-0.058, +0.016] |
| hidden | +0.021 [-0.013, +0.052] | 0.003 | +0.014 [-0.021, +0.051] |
| occluded | -0.032 [-0.071, -0.007] | 0.007 | -0.038 [-0.080, -0.003] |
| log_size | -0.036 [-0.059, -0.005] | 0.011 | -0.054 [-0.084, -0.017] |

R^2 pooled 0.017 (n=312, 51 scenes).
