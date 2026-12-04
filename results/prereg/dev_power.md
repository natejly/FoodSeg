# DEV recomputation of the LOW_RING plate headline (T2 vs T0) and resampling power (docs/CONFIRM_PREREG.md section 6)

Source: `../results/lowring/dev/items.csv` (791 rows, plates only, 21 scenes). Bootstrap: 2000 scene-clustered resamples, seed 0, percentile CI; independent code (no import of eval.lowring_agg).

## A. Recomputed vs documented (docs/LOW_RING.md 1.1; results/lowring/dev/summary.md)

| rung | n items / scenes | APE T2 | APE T0 | delta APE T2 - T0 | signed T2 | signed T0 | delta signed | items improved / worse |
|---|---|---|---|---|---|---|---|---|
| B | 66 / 21 | 11.3 [6.8, 16.2] | 13.6 [9.6, 19.2] | **-2.3 [-9.9, 2.5]** | 2.0 [-4.0, 8.6] | 10.6 [5.4, 17.2] | -8.5 [-16.4, -2.2] | 0.59 / 0.41 |
| P | 66 / 21 | 7.7 [5.9, 10.1] | 10.3 [8.8, 16.2] | **-2.6 [-6.2, -0.6]** | 3.5 [-1.2, 7.6] | 9.3 [3.6, 13.8] | -5.8 [-9.7, -3.1] | 0.70 / 0.30 |
| NP | 66 / 21 | 4.4 [3.3, 5.8] | 5.6 [3.7, 8.2] | **-1.2 [-4.4, 1.2]** | -2.8 [-5.1, -0.6] | 2.3 [-2.2, 5.9] | -5.1 [-7.6, -2.5] | 0.53 / 0.47 |

Quantity-by-quantity comparison with the documented one-decimal numbers: 33 quantities, disagreements: 0.

| rung | quantity | recomputed | documented | agree |
|---|---|---|---|---|
| B | n items | 66 | 66 | yes |
| B | median APE T2 | 11.3 | 11.3 | yes |
| B | median APE T0 | 13.6 | 13.6 | yes |
| B | delta APE point | -2.3 | -2.3 | yes |
| B | delta APE lo | -9.9 | -9.9 | yes |
| B | delta APE hi | 2.5 | 2.5 | yes |
| B | median signed T2 | 2.0 | 2.0 | yes |
| B | median signed T0 | 10.6 | 10.6 | yes |
| B | delta signed point | -8.5 | -8.5 | yes |
| B | delta signed lo | -16.4 | -16.4 | yes |
| B | delta signed hi | -2.2 | -2.2 | yes |
| P | n items | 66 | 66 | yes |
| P | median APE T2 | 7.7 | 7.7 | yes |
| P | median APE T0 | 10.3 | 10.3 | yes |
| P | delta APE point | -2.6 | -2.6 | yes |
| P | delta APE lo | -6.2 | -6.2 | yes |
| P | delta APE hi | -0.6 | -0.6 | yes |
| P | median signed T2 | 3.5 | 3.5 | yes |
| P | median signed T0 | 9.3 | 9.3 | yes |
| P | delta signed point | -5.8 | -5.8 | yes |
| P | delta signed lo | -9.7 | -9.7 | yes |
| P | delta signed hi | -3.1 | -3.1 | yes |
| NP | n items | 66 | 66 | yes |
| NP | median APE T2 | 4.4 | 4.4 | yes |
| NP | median APE T0 | 5.6 | 5.6 | yes |
| NP | delta APE point | -1.2 | -1.2 | yes |
| NP | delta APE lo | -4.4 | -4.4 | yes |
| NP | delta APE hi | 1.2 | 1.2 | yes |
| NP | median signed T2 | -2.8 | -2.8 | yes |
| NP | median signed T0 | 2.3 | 2.3 | yes |
| NP | delta signed point | -5.1 | -5.1 | yes |
| NP | delta signed lo | -7.6 | -7.6 | yes |
| NP | delta signed hi | -2.5 | -2.5 | yes |

Convexity (V_true / hull volume) median over the T0 plate items (B and NP rows, 66 items): 0.8411 (docs/LOW_RING.md prints 0.84).

## B. Resampling power of the paired difference of medians (T2 - T0, GT masks, DEV plate scenes as the population)

Rung B: DEV point estimate -2.28 points on 66 items / 21 scenes. Replicates 200 per N, 400 bootstrap resamples each.

| N scenes | mean CI half-width | 10-90 % of half-width | share CI < 0 (DEV effect) | share CI < 0 (effect halved) |
|---|---|---|---|---|
| 21 | 6.21 | 4.50 - 8.18 | 0.20 | 0.08 |
| 50 | 4.10 | 2.93 - 5.31 | 0.35 | 0.16 |
| 100 | 2.89 | 2.08 - 3.80 | 0.68 | 0.23 |
| 150 | 2.26 | 1.61 - 3.06 | 0.88 | 0.26 |
| 200 | 2.01 | 1.44 - 2.72 | 0.92 | 0.42 |

Rung P: DEV point estimate -2.62 points on 66 items / 21 scenes. Replicates 200 per N, 400 bootstrap resamples each.

| N scenes | mean CI half-width | 10-90 % of half-width | share CI < 0 (DEV effect) | share CI < 0 (effect halved) |
|---|---|---|---|---|
| 21 | 2.95 | 1.77 - 4.15 | 0.56 | 0.20 |
| 50 | 1.79 | 1.09 - 2.74 | 0.90 | 0.40 |
| 100 | 1.15 | 0.74 - 1.64 | 0.99 | 0.73 |
| 150 | 0.90 | 0.61 - 1.39 | 1.00 | 0.89 |
| 200 | 0.74 | 0.47 - 1.28 | 1.00 | 0.97 |

## C. Projection for H1 (capture part: resampling study at rung B; segmentation part: P8a paired CI [-3.7, +0.4] on 40 DEV scenes scaled by sqrt(40 / N); quadrature)

| N scenes | half-width capture | half-width segmentation | half-width H1 | minimum detectable effect (80 % power) | power at -1 / -2 / -3 / -3.9 / -5 points |
|---|---|---|---|---|---|
| 100 | 2.89 | 1.30 | 3.17 | 4.52 | 0.09 / 0.24 / 0.46 / 0.67 / 0.87 |
| 150 | 2.26 | 1.06 | 2.50 | 3.57 | 0.12 / 0.35 / 0.65 / 0.86 / 0.98 |
| 200 | 2.01 | 0.92 | 2.21 | 3.16 | 0.14 / 0.43 / 0.76 / 0.93 / 0.99 |

