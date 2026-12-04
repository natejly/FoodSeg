# Where the remaining volume error sits (low-ring study rows, plates, GT masks, learned correction off)

Items = the 66 scored plate items of the 21 development scenes; scene-clustered bootstrap. Arms T0 = stock 24 frames, T2 = stock + 8 low frames (the frozen capture). Sensing levels: B = shipped sensing (exported drifted poses + simulated noisy depth), P = ground-truth poses + noisy depth, NP = ground-truth poses + clean depth.

## Per-item volume APE by capture and sensing level

| arm | level | items | median APE % [CI] | median signed % [CI] | p90 APE % | share of items with APE <= 10 % |
|---|---|---|---|---|---|---|
| T0 | B | 66 | 13.6 [9.6, 19.3] | 10.6 [4.8, 18.8] | 41.2 | 36 |
| T0 | P | 66 | 10.3 [8.2, 16.2] | 9.3 [3.6, 14.6] | 38.0 | 47 |
| T0 | NP | 66 | 5.6 [3.9, 8.4] | 2.3 [-2.1, 6.4] | 22.8 | 76 |
| T2 | B | 66 | 11.3 [6.9, 17.2] | 2.0 [-4.0, 8.3] | 33.1 | 47 |
| T2 | P | 66 | 7.7 [5.9, 10.2] | 3.5 [-1.8, 7.7] | 25.2 | 61 |
| T2 | NP | 66 | 4.4 [3.3, 5.8] | -2.8 [-5.1, -0.6] | 10.5 | 86 |

## The automatic chain's own volumes (frozen development rows, SAM masks except GTM_T2)

| arm | items | median APE % [CI] | median signed % [CI] | p90 APE % | share APE <= 10 % |
|---|---|---|---|---|---|
| BASE | 66 | 13.3 [9.8, 18.9] | 4.7 [-6.0, 10.2] | 35.5 | 36 |
| CAP | 66 | 9.5 [5.8, 13.5] | -0.4 [-5.8, 3.2] | 33.8 | 53 |
| FROZEN1 | 66 | 10.0 [6.3, 15.3] | 0.1 [-5.4, 4.3] | 30.5 | 50 |
| GTM_T2 | 66 | 11.3 [6.9, 17.2] | 2.0 [-4.0, 8.3] | 33.1 | 47 |

## T2: where the error sits

| level | items with APE > 20 % | share of the summed squared error held by the worst 10 items % | median APE without those 10 % | items under 40 mL: n: median APE (signed) | items 40 mL and over: n: median APE (signed) | convex half: median APE (signed) | concave half: median APE (signed) |
|---|---|---|---|---|---|---|---|
| B | 21 of 66 | 62 | 8.9 | 32: 18.8 (+6.3) | 34: 8.9 (-0.4) | 9.8 (-2.2) | 13.3 (+4.6) |
| P | 11 of 66 | 72 | 6.8 | 32: 10.4 (+8.7) | 34: 6.8 (+1.3) | 6.8 (+2.9) | 9.9 (+5.9) |
| NP | 0 of 66 | 57 | 3.6 | 32: 5.3 (-2.6) | 34: 3.5 (-3.0) | 4.7 (-4.3) | 3.9 (-0.3) |

T2 at B by volume estimator path: {'carve': (36, 11.336, 10.11045), 'plane': (30, 10.965399999999999, -6.4889)} (n, median APE, median signed).

## T2 at B, foods with at least 2 items, largest median APE first

| food | items | median APE % | median signed % |
|---|---|---|---|
| tomato slice | 5 | 28.7 | +9.8 |
| gyoza | 6 | 27.2 | +27.2 |
| chicken wings | 2 | 25.8 | +25.8 |
| broccoli | 5 | 24.3 | +17.2 |
| chicken nugget | 4 | 21.7 | +16.8 |
| muffin | 2 | 17.6 | -17.6 |
| avocado | 3 | 11.3 | -4.1 |
| cookies | 4 | 9.1 | -4.8 |

## Do two captures of the same plate make the same error? (T2 versus the longer scans T6 / T6s of the same items)

| level | items | corr of signed errors T2-T6 | T2-T6s | median |signed T2 - signed T6| (points) | T2 median APE % | median APE of the mean volume of T2, T6s, T6 % |
|---|---|---|---|---|---|---|
| B | 65 | 0.01 | 0.12 | 22.8 | 11.3 | 14.7 |
| P | 66 | 0.97 | 0.97 | 2.7 | 7.7 | 7.5 |
| NP | 66 | 0.95 | 0.95 | 0.9 | 4.4 | 4.3 |

At level B the signed errors of the same item in two captures are uncorrelated and differ by about 23 points: in the simulator the shipped-sensing error is mostly a per-scan random effect (the drift walk and the carve / plane decision), not a property of the item; at P and NP the two captures agree (r 0.95-0.97). The mean of T2, T6s, T6 is not a fair consensus because the longer scans are biased low at B (signed -12 / -13 %, docs/LOW_RING.md 1.1); it only shows that averaging unlike scans does not help.

## Leave-one-scene-out bias corrections (volume divided by 1 + the median signed error of the same group in the other scenes), T2, median APE %

| level | as is | one global factor | per food name (oracle name) | small (< 40 mL) / big | share APE <= 10 %: as is / global / per name / small-big |
|---|---|---|---|---|---|
| B | 11.3 | 11.3 | 13.0 | 12.1 | 47 / 47 / 47 / 41 |
| P | 7.7 | 8.7 | 10.5 | 8.9 | 61 / 53 / 45 / 58 |
| NP | 4.4 | 4.2 | 4.5 | 4.4 | 86 / 88 / 86 / 88 |

