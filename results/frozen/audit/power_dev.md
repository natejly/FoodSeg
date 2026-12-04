# Projected interval width of the H1 contrast from the DEV dry run (FROZEN1 - BASE; DEV only)

Observed at N = 21 (66 items): -3.31 [-9.27, +1.84], half-width 5.56 points (B = 10000, seed 0).  Resampling: 200 replicates per N, 400 inner resamples, seed 1.

| N scenes | mean CI half-width (10-90 %) | minimum detectable effect (80 % power) | power if the true effect is -1.0 / -2.0 / -3.0 / -3.3 / -5.0 |
|---|---|---|---|
| 21 | 5.41 (4.02-6.84) | 7.73 | 0.06 / 0.11 / 0.19 / 0.22 / 0.44 |
| 50 | 3.63 (2.73-4.51) | 5.18 | 0.08 / 0.19 / 0.37 / 0.43 / 0.77 |
| 100 | 2.66 (1.96-3.46) | 3.80 | 0.11 / 0.31 / 0.60 / 0.68 / 0.96 |
| 150 | 2.06 (1.50-2.68) | 2.94 | 0.16 / 0.48 / 0.81 / 0.88 / 1.00 |
| 200 | 1.76 (1.27-2.32) | 2.51 | 0.20 / 0.61 / 0.92 / 0.96 / 1.00 |
| 255 | 1.51 (0.83-2.08) | 2.16 | 0.25 / 0.74 / 0.97 / 0.99 / 1.00 |
| 300 | 1.36 (0.73-1.88) | 1.94 | 0.30 / 0.82 / 0.99 / 1.00 / 1.00 |

DEV (21 plate scenes, fully automatic chain): a lower bound on the width a held-out set will show.  Power = normal approximation with SE = half-width / 1.96; it is not a prediction of the CONFIRM effect (winner's curse, section 10 threat 10).
