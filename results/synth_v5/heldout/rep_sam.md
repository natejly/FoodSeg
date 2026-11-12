| config | scenes ok | kept items | matched items (items w/ owner) | scored GT items matched | median item APE % [95% CI] | mean APE % | signed bias % | unmatched = 100 %: median % | dish total median APE % [95% CI] | sec/scene |
|---|---|---|---|---|---|---|---|---|---|---|
| default_sam | 150 (0 errors) | 340 | 340 | 507 / 509 | 25.3 [18.9, 30.8] | 76.4 | -0.4 | 25.4 | 11.4 [9.2, 15.7] | 44 |
| adapt_sam | 150 (0 errors) | 332 | 332 | 506 / 509 | 27.8 [23.4, 33.4] | 75.8 | +1.6 | 28.0 | 16.3 [12.4, 21.2] | 48 |
| shrink_sam | 150 (0 errors) | 339 | 339 | 506 / 509 | 23.6 [18.4, 28.7] | 74.3 | +1.5 | 23.9 | 11.7 [9.5, 14.2] | 43 |
| rml_sam | 150 (0 errors) | 472 | 472 | 508 / 509 | 28.9 [23.9, 33.7] | 135.3 | -1.6 | 29.0 | 11.0 [8.8, 14.2] | 47 |
| learned_sam | 150 (0 errors) | 472 | 472 | 508 / 509 | 21.9 [19.1, 24.9] | 59.6 | +7.3 | 21.9 | 13.9 [11.8, 17.6] | 47 |

Paired differences vs `default_sam` (negative = better), on rows both configs have; scene-clustered bootstrap:

| config | paired items | median item APE change, points [95% CI] | mean APE change | paired scenes | dish total median APE change, points [95% CI] |
|---|---|---|---|---|---|
| adapt_sam | 274 | +2.4 [-0.8, +5.9] | +2.0 | 150 | +4.8 [+1.4, +8.3] |
| shrink_sam | 298 | -2.6 [-5.7, +1.8] | +2.4 | 150 | +0.3 [-3.1, +1.7] |
| rml_sam | 105 | -2.6 [-7.2, +3.1] | +17.3 | 150 | -0.4 [-4.1, +2.0] |
| learned_sam | 105 | -0.7 [-9.8, +5.0] | -38.8 | 150 | +2.4 [-1.8, +6.0] |

## Strict metric (eval.honest_metric; pick = largest-GT proxy, a kept item that covers several GT items is scored against its largest only, the others count as missed = 100 %)

| config | scored GT items | old: proportional share, median APE | strict, missed = 100 % | strict, predicted items only | group-sum (per kept item) | group-sum, unmatched = 100 % | % GT items missed |
|---|---|---|---|---|---|---|---|
| default_sam | 509 | 25.4 [18.2, 31.0] | 80.0 [59.8, 98.2] | 31.1 [23.9, 37.3] | 25.3 [18.9, 30.8] | 25.4 [19.0, 31.0] | 33.2 (32.8 blob) |
| adapt_sam | 509 | 28.2 [24.2, 34.9] | 81.6 [66.5, 100.0] | 33.5 [27.6, 42.2] | 27.8 [23.4, 33.4] | 28.0 [23.8, 33.9] | 34.8 (34.2 blob) |
| shrink_sam | 509 | 24.0 [18.3, 29.3] | 77.6 [58.1, 99.3] | 29.8 [24.6, 36.5] | 23.6 [18.4, 28.7] | 23.9 [18.4, 29.2] | 33.4 (32.8 blob) |
| rml_sam | 509 | 29.5 [23.8, 33.4] | 36.8 [30.7, 42.1] | 32.3 [26.2, 37.6] | 28.9 [23.9, 33.7] | 29.0 [23.9, 33.8] | 7.3 (7.1 blob) |
| learned_sam | 509 | 22.3 [19.3, 26.3] | 27.6 [22.3, 30.6] | 22.6 [20.4, 28.0] | 21.9 [19.1, 24.9] | 21.9 [19.1, 25.0] | 7.3 (7.1 blob) |

Strict paired difference vs `default_sam` (per scored GT item, strict APE with missed = 100 %; change in median, points, scene-clustered bootstrap):

| config | paired GT items | change [95% CI] |
|---|---|---|
| adapt_sam | 509 | +1.6 [-3.7, +14.7] |
| shrink_sam | 509 | -2.5 [-11.3, +5.8] |
| rml_sam | 509 | -43.3 [-60.6, -25.4] |
| learned_sam | 509 | -52.4 [-69.7, -34.5] |
