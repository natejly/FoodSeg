| config | scenes ok | kept items | matched items (items w/ owner) | scored GT items matched | median item APE % [95% CI] | mean APE % | signed bias % | unmatched = 100 %: median % | dish total median APE % [95% CI] | sec/scene |
|---|---|---|---|---|---|---|---|---|---|---|
| rml_gt | 150 (0 errors) | 474 | 474 | 508 / 509 | 30.3 [24.0, 34.5] | 131.6 | -0.6 | 30.6 | 10.6 [8.5, 14.2] | 42 |
| learned_gt | 150 (0 errors) | 474 | 474 | 508 / 509 | 21.1 [18.3, 25.1] | 60.0 | +9.9 | 21.2 | 10.1 [7.7, 14.0] | 42 |

Paired differences vs `rml_gt` (negative = better), on rows both configs have; scene-clustered bootstrap:

| config | paired items | median item APE change, points [95% CI] | mean APE change | paired scenes | dish total median APE change, points [95% CI] |
|---|---|---|---|---|---|
| learned_gt | 474 | -9.2 [-12.6, -3.7] | -71.6 | 150 | -0.5 [-3.8, +3.2] |

## Strict metric (eval.honest_metric; pick = largest-GT proxy, a kept item that covers several GT items is scored against its largest only, the others count as missed = 100 %)

| config | scored GT items | old: proportional share, median APE | strict, missed = 100 % | strict, predicted items only | group-sum (per kept item) | group-sum, unmatched = 100 % | % GT items missed |
|---|---|---|---|---|---|---|---|
| rml_gt | 509 | 30.3 [24.2, 34.6] | 36.7 [31.6, 42.8] | 32.3 [27.7, 37.3] | 30.3 [24.0, 34.5] | 30.6 [24.2, 34.6] | 6.9 (6.7 blob) |
| learned_gt | 509 | 21.1 [18.1, 25.4] | 27.0 [23.8, 30.4] | 24.4 [20.4, 27.6] | 21.1 [18.3, 25.1] | 21.2 [18.5, 25.4] | 6.9 (6.7 blob) |

Strict paired difference vs `rml_gt` (per scored GT item, strict APE with missed = 100 %; change in median, points, scene-clustered bootstrap):

| config | paired GT items | change [95% CI] |
|---|---|---|
| learned_gt | 509 | -9.7 [-14.7, -5.3] |
