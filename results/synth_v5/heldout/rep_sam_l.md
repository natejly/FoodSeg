| config | scenes ok | kept items | matched items (items w/ owner) | scored GT items matched | median item APE % [95% CI] | mean APE % | signed bias % | unmatched = 100 %: median % | dish total median APE % [95% CI] | sec/scene |
|---|---|---|---|---|---|---|---|---|---|---|
| rml_sam | 150 (0 errors) | 472 | 472 | 508 / 509 | 28.9 [23.9, 33.7] | 135.3 | -1.6 | 29.0 | 11.0 [8.8, 14.2] | 47 |
| learned_sam | 150 (0 errors) | 472 | 472 | 508 / 509 | 21.9 [19.1, 24.9] | 59.6 | +7.3 | 21.9 | 13.9 [11.8, 17.6] | 47 |

Paired differences vs `rml_sam` (negative = better), on rows both configs have; scene-clustered bootstrap:

| config | paired items | median item APE change, points [95% CI] | mean APE change | paired scenes | dish total median APE change, points [95% CI] |
|---|---|---|---|---|---|
| learned_sam | 472 | -7.0 [-11.5, -2.7] | -75.7 | 150 | +2.8 [-0.3, +6.7] |

## Strict metric (eval.honest_metric; pick = largest-GT proxy, a kept item that covers several GT items is scored against its largest only, the others count as missed = 100 %)

| config | scored GT items | old: proportional share, median APE | strict, missed = 100 % | strict, predicted items only | group-sum (per kept item) | group-sum, unmatched = 100 % | % GT items missed |
|---|---|---|---|---|---|---|---|
| rml_sam | 509 | 29.5 [23.8, 33.4] | 36.8 [30.7, 42.1] | 32.3 [26.2, 37.6] | 28.9 [23.9, 33.7] | 29.0 [23.9, 33.8] | 7.3 (7.1 blob) |
| learned_sam | 509 | 22.3 [19.3, 26.3] | 27.6 [22.3, 30.6] | 22.6 [20.4, 28.0] | 21.9 [19.1, 24.9] | 21.9 [19.1, 25.0] | 7.3 (7.1 blob) |

Strict paired difference vs `rml_sam` (per scored GT item, strict APE with missed = 100 %; change in median, points, scene-clustered bootstrap):

| config | paired GT items | change [95% CI] |
|---|---|---|
| learned_sam | 509 | -9.1 [-14.9, -4.3] |
