# Identity checks (registered values reproduced from the row files)

## Identity check: the registered levels reproduced from the row files

exact and price per arm recomputed from rows_items.csv (mean over scored items, scene-clustered bootstrap of the scorer's resamples) against the scorer's summary.json (point and interval) and against the numbers printed in the published tables of the documents. Tolerance 1e-9 on the point and 1e-6 on the interval ends.

| set | arm | level | recomputed % | published (summary.json) % | max |difference| point / interval | result |
|---|---|---|---|---|---|---|
| sealed | BASE | exact | 14.7 [12.3, 17.3] | 14.7 [12.3, 17.3] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| sealed | BASE | price | 18.0 [15.5, 20.7] | 18.0 [15.5, 20.7] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| sealed | CAP | exact | 14.4 [12.0, 16.9] | 14.4 [12.0, 16.9] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| sealed | CAP | price | 16.8 [14.4, 19.5] | 16.8 [14.4, 19.5] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| sealed | SEG | exact | 28.1 [25.4, 30.9] | 28.1 [25.4, 30.9] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| sealed | SEG | price | 38.6 [35.7, 41.7] | 38.6 [35.7, 41.7] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| sealed | FROZEN1 | exact | 28.5 [25.8, 31.1] | 28.5 [25.8, 31.1] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| sealed | FROZEN1 | price | 39.0 [36.1, 41.9] | 39.0 [36.1, 41.9] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| sealed | NAM8 | exact | 23.7 [20.8, 26.9] | 23.7 [20.8, 26.9] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| sealed | NAM8 | price | 27.0 [24.0, 30.2] | 27.0 [24.0, 30.2] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| sealed | GTM_T0 | exact | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| sealed | GTM_T0 | price | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| sealed | GTM_T2 | exact | 99.9 [99.7, 100.0] | 99.9 [99.7, 100.0] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| sealed | GTM_T2 | price | 99.9 [99.7, 100.0] | 99.9 [99.7, 100.0] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| sealed | ORN_T0 | exact | 93.5 [91.6, 95.4] | 93.5 [91.6, 95.4] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| sealed | ORN_T0 | price | 94.0 [92.1, 95.8] | 94.0 [92.1, 95.8] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| sealed | ORN_T2 | exact | 94.5 [92.7, 96.1] | 94.5 [92.7, 96.1] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| sealed | ORN_T2 | price | 95.1 [93.5, 96.6] | 95.1 [93.5, 96.6] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| val | BASE | exact | 21.3 [16.4, 26.4] | 21.3 [16.4, 26.4] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| val | BASE | price | 33.3 [27.6, 39.2] | 33.3 [27.6, 39.2] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| val | CAP | exact | 22.3 [17.6, 27.2] | 22.3 [17.6, 27.2] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| val | CAP | price | 34.4 [29.3, 39.6] | 34.4 [29.3, 39.6] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| val | SEG | exact | 27.0 [22.5, 31.5] | 27.0 [22.5, 31.5] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| val | SEG | price | 40.9 [36.2, 45.8] | 40.9 [36.2, 45.8] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| val | FROZEN1 | exact | 29.1 [24.6, 33.8] | 29.1 [24.6, 33.8] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| val | FROZEN1 | price | 42.0 [37.2, 46.9] | 42.0 [37.2, 46.9] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| val | NAM8 | exact | 24.7 [19.8, 29.6] | 24.7 [19.8, 29.6] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| val | NAM8 | price | 40.9 [35.9, 45.9] | 40.9 [35.9, 45.9] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| val | GTM_T0 | exact | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| val | GTM_T0 | price | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| val | GTM_T2 | exact | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| val | GTM_T2 | price | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| val | ORN_T0 | exact | 97.9 [95.7, 99.5] | 97.9 [95.7, 99.5] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| val | ORN_T0 | price | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| val | ORN_T2 | exact | 97.9 [95.8, 99.5] | 97.9 [95.8, 99.5] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| val | ORN_T2 | price | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| dev | BASE | exact | 34.8 [20.6, 50.8] | 34.8 [20.6, 50.8] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| dev | BASE | price | 47.0 [31.1, 63.6] | 47.0 [31.1, 63.6] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| dev | CAP | exact | 37.9 [25.3, 52.4] | 37.9 [25.3, 52.4] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| dev | CAP | price | 50.0 [37.3, 63.6] | 50.0 [37.3, 63.6] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| dev | SEG | exact | 60.6 [47.8, 74.6] | 60.6 [47.8, 74.6] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| dev | SEG | price | 71.2 [56.1, 86.2] | 71.2 [56.1, 86.2] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| dev | FROZEN1 | exact | 59.1 [45.7, 73.0] | 59.1 [45.7, 73.0] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| dev | FROZEN1 | price | 71.2 [56.3, 85.9] | 71.2 [56.3, 85.9] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| dev | NAM8 | exact | 42.4 [29.2, 57.4] | 42.4 [29.2, 57.4] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| dev | NAM8 | price | 56.1 [43.1, 70.3] | 56.1 [43.1, 70.3] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| dev | GTM_T0 | exact | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 0.0e+00 / 0.0e+00 | PASS (doc: no row) |
| dev | GTM_T0 | price | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 0.0e+00 / 0.0e+00 | PASS (doc: no row) |
| dev | GTM_T2 | exact | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 0.0e+00 / 0.0e+00 | PASS (doc: no row) |
| dev | GTM_T2 | price | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 0.0e+00 / 0.0e+00 | PASS (doc: no row) |
| dev | ORN_T0 | exact | 97.0 [90.2, 100.0] | 97.0 [90.2, 100.0] | 0.0e+00 / 0.0e+00 | PASS (doc: no row) |
| dev | ORN_T0 | price | 97.0 [90.2, 100.0] | 97.0 [90.2, 100.0] | 0.0e+00 / 0.0e+00 | PASS (doc: no row) |
| dev | ORN_T2 | exact | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |
| dev | ORN_T2 | price | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 0.0e+00 / 0.0e+00 | PASS (doc: match) |

## Identity check: per-plate kcal APE (T5)

Median of the published per-plate kcal APE over the kcal population per arm against the scorer's summary.json (point and interval); and, for val and dev, the fragment-plus-extras kcal recovered from the signed error against kcal_scenes.csv.

| set | arm | kcal-population scenes | recomputed median [CI] | published (summary.json) | max |difference| point / interval | max |other kcal difference| (kcal) | result |
|---|---|---|---|---|---|---|---|
| sealed | BASE | 98 | 37.2 [27.1, 46.4] | 37.2 [27.1, 46.4] | 0.0e+00 / 0.0e+00 | n/a (no kcal_scenes.csv) | PASS |
| sealed | CAP | 98 | 43.2 [35.4, 48.1] | 43.2 [35.4, 48.1] | 0.0e+00 / 0.0e+00 | n/a (no kcal_scenes.csv) | PASS |
| sealed | SEG | 98 | 18.0 [14.4, 27.7] | 18.0 [14.4, 27.7] | 0.0e+00 / 0.0e+00 | n/a (no kcal_scenes.csv) | PASS |
| sealed | FROZEN1 | 98 | 23.3 [20.7, 28.6] | 23.3 [20.7, 28.6] | 0.0e+00 / 0.0e+00 | n/a (no kcal_scenes.csv) | PASS |
| sealed | NAM8 | 98 | 37.5 [27.9, 43.3] | 37.5 [27.9, 43.3] | 0.0e+00 / 0.0e+00 | n/a (no kcal_scenes.csv) | PASS |
| val | BASE | 55 | 53.0 [44.0, 56.2] | 53.0 [44.0, 56.2] | 0.0e+00 / 0.0e+00 | 5.9e-14 | PASS |
| val | CAP | 55 | 52.5 [47.7, 63.3] | 52.5 [47.7, 63.3] | 0.0e+00 / 0.0e+00 | 6.8e-14 | PASS |
| val | SEG | 55 | 27.4 [20.2, 34.8] | 27.4 [20.2, 34.8] | 0.0e+00 / 0.0e+00 | 5.7e-14 | PASS |
| val | FROZEN1 | 55 | 26.3 [22.7, 32.4] | 26.3 [22.7, 32.4] | 0.0e+00 / 0.0e+00 | 1.1e-13 | PASS |
| val | NAM8 | 55 | 47.7 [31.0, 51.2] | 47.7 [31.0, 51.2] | 0.0e+00 / 0.0e+00 | 1.1e-13 | PASS |
| dev | BASE | 21 | 32.0 [18.6, 66.7] | 32.0 [18.6, 66.7] | 0.0e+00 / 0.0e+00 | 7.8e-14 | PASS |
| dev | CAP | 21 | 40.8 [23.3, 48.6] | 40.8 [23.3, 48.6] | 0.0e+00 / 0.0e+00 | 5.7e-14 | PASS |
| dev | SEG | 21 | 18.2 [12.8, 28.5] | 18.2 [12.8, 28.5] | 0.0e+00 / 0.0e+00 | 5.7e-14 | PASS |
| dev | FROZEN1 | 21 | 21.8 [5.7, 31.5] | 21.8 [5.7, 31.5] | 0.0e+00 / 0.0e+00 | 5.7e-14 | PASS |
| dev | NAM8 | 21 | 29.8 [20.4, 49.3] | 29.8 [20.4, 49.3] | 0.0e+00 / 0.0e+00 | 5.7e-14 | PASS |

## Identity check: shortlist flags (T6)

Raw-string equality of the candidate and the true name (judge form) against is_true_exact of a5_candidates.csv, and the per-item any-of-ten flags against a5_in_shortlist_exact / a5_in_shortlist_price of kcal_inputs.csv.

| set | capture | arm | items | is_true_exact disagreements (candidate rows) | kcal_inputs flag disagreements (items) | result |
|---|---|---|---|---|---|---|
| val | T0 | SEG | 381 | 0 | 0 | PASS |
| val | T2 | FROZEN1 | 381 | 0 | 0 | PASS |
| dev | T0 | SEG | 66 | 0 | 0 | PASS |
| dev | T2 | FROZEN1 | 66 | 0 | 0 | PASS |

