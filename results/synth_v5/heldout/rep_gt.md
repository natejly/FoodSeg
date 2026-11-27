| config | scenes ok | kept items | matched items (items w/ owner) | scored GT items matched | median item APE % [95% CI] | mean APE % | signed bias % | unmatched = 100 %: median % | dish total median APE % [95% CI] | sec/scene |
|---|---|---|---|---|---|---|---|---|---|---|
| default_gt | 150 (0 errors) | 476 | 476 | 508 / 509 | 29.5 [25.1, 34.7] | 132.9 | -1.8 | 29.7 | 10.3 [8.4, 13.7] | 84 |
| adapt_gt | 150 (0 errors) | 474 | 474 | 508 / 509 | 32.6 [27.6, 39.6] | 138.3 | -1.0 | 32.7 | 13.2 [10.9, 15.5] | 60 |
| shrink_gt | 150 (0 errors) | 476 | 476 | 508 / 509 | 26.9 [23.3, 31.1] | 122.5 | -0.4 | 27.0 | 12.3 [9.3, 14.9] | 52 |
| rml_gt | 150 (0 errors) | 474 | 474 | 508 / 509 | 30.3 [24.0, 34.5] | 131.6 | -0.6 | 30.6 | 10.6 [8.5, 14.2] | 42 |
| learned_gt | 150 (0 errors) | 474 | 474 | 508 / 509 | 21.1 [18.3, 25.1] | 60.0 | +9.9 | 21.2 | 10.1 [7.7, 14.0] | 42 |

Paired differences vs `default_gt` (negative = better), on rows both configs have; scene-clustered bootstrap:

| config | paired items | median item APE change, points [95% CI] | mean APE change | paired scenes | dish total median APE change, points [95% CI] |
|---|---|---|---|---|---|
| adapt_gt | 470 | +2.6 [-0.0, +6.8] | +4.9 | 150 | +2.9 [+0.5, +5.3] |
| shrink_gt | 476 | -2.6 [-5.7, +0.1] | -10.4 | 150 | +2.1 [-0.5, +4.1] |
| rml_gt | 472 | +0.6 [-2.4, +2.7] | -1.7 | 150 | +0.4 [-1.2, +2.6] |
| learned_gt | 472 | -8.8 [-12.9, -3.7] | -73.6 | 150 | -0.1 [-3.2, +3.8] |

## Strict metric (eval.honest_metric; pick = largest-GT proxy, a kept item that covers several GT items is scored against its largest only, the others count as missed = 100 %)

| config | scored GT items | old: proportional share, median APE | strict, missed = 100 % | strict, predicted items only | group-sum (per kept item) | group-sum, unmatched = 100 % | % GT items missed |
|---|---|---|---|---|---|---|---|
| default_gt | 509 | 29.8 [25.3, 34.7] | 36.0 [30.2, 43.1] | 32.0 [27.0, 38.1] | 29.5 [25.1, 34.7] | 29.7 [25.2, 34.9] | 6.5 (6.3 blob) |
| adapt_gt | 509 | 32.3 [27.0, 39.5] | 42.5 [34.2, 47.5] | 36.0 [30.9, 43.5] | 32.6 [27.6, 39.6] | 32.7 [27.6, 40.0] | 6.9 (6.7 blob) |
| shrink_gt | 509 | 27.1 [23.3, 31.6] | 32.8 [27.9, 38.9] | 28.6 [25.4, 33.7] | 26.9 [23.3, 31.1] | 27.0 [23.4, 31.3] | 6.5 (6.3 blob) |
| rml_gt | 509 | 30.3 [24.2, 34.6] | 36.7 [31.6, 42.8] | 32.3 [27.7, 37.3] | 30.3 [24.0, 34.5] | 30.6 [24.2, 34.6] | 6.9 (6.7 blob) |
| learned_gt | 509 | 21.1 [18.1, 25.4] | 27.0 [23.8, 30.4] | 24.4 [20.4, 27.6] | 21.1 [18.3, 25.1] | 21.2 [18.5, 25.4] | 6.9 (6.7 blob) |

Strict paired difference vs `default_gt` (per scored GT item, strict APE with missed = 100 %; change in median, points, scene-clustered bootstrap):

| config | paired GT items | change [95% CI] |
|---|---|---|
| adapt_gt | 509 | +6.4 [+1.0, +9.9] |
| shrink_gt | 509 | -3.2 [-7.9, +0.4] |
| rml_gt | 509 | +0.7 [-3.8, +3.5] |
| learned_gt | 509 | -9.0 [-15.5, -4.0] |
