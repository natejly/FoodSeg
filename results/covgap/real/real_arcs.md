# E-real: scan A (20261017_212836) restricted to arcs, scan B as it is (docs/COV_GAP.md 0.3, 0.8)

Written by `python -m eval.covgap_real table` from `real_arcs.csv` (one row per cell and item) and the run files under `runs/`; nothing is typed in. Truth = weighed mass over a handbook density (not a measured volume). Signed error = 100 (V - V_true) / V_true; 'change' = signed error minus the signed error of the full scan (gap 0) of the same item, in percentage points; cells show mean [min, max] over the six placements of a gap. Gap 0 is the full scan (one cell, identical to the all-frame rows of `results/corrfit_real/real_cells.csv`: gate (a), `results/covgap/gates/identity_real.json`).

## Verdict on the prediction of docs/COV_GAP.md 0.2

H1 is rejected for these scans (rule of docs/COV_GAP.md 0.8.8, scan A, gap 150 degrees, change against the full scan): kiwi: plane closing +2.3 points (mean of 6 placements, min +0.4, max +5.2), forced carve mean |change| 1.8 points, noise estimate 2.18 mm against 2.30 mm; sweet potato: plane closing +2.7 points (mean of 6 placements, min +1.7, max +3.6), forced carve mean |change| 3.5 points, noise estimate 2.18 mm against 2.30 mm.

## Scan A, kiwi: signed error (%)

| estimator | G = 0 | G = 60 | G = 90 | G = 120 | G = 150 | G = 180 |
|---|---|---|---|---|---|---|
| shipped gate | +9.2 [+9.2, +9.2] | +10.9 [+9.2, +12.1] | +8.9 [+5.5, +12.1] | +10.6 [+6.9, +13.3] | +10.9 [+9.0, +12.5] | +13.6 [+9.1, +17.5] |
| forced carve | +9.2 [+9.2, +9.2] | +10.9 [+9.2, +12.1] | +8.9 [+5.5, +12.1] | +10.6 [+6.9, +13.3] | +10.9 [+9.0, +12.5] | +13.6 [+9.1, +17.5] |
| plane closing | +5.3 [+5.3, +5.3] | +5.7 [+5.0, +7.7] | +5.7 [+4.9, +7.3] | +7.1 [+4.9, +9.7] | +7.7 [+5.8, +10.5] | +9.6 [+6.3, +12.4] |
| BL w=0.75 | +6.3 [+6.3, +6.3] | +6.9 [+6.4, +8.1] | +6.5 [+5.5, +7.3] | +7.9 [+6.6, +9.7] | +8.5 [+7.0, +10.4] | +10.6 [+7.0, +12.8] |
| BL w=0.5 | +7.2 [+7.2, +7.2] | +8.2 [+7.7, +8.8] | +7.3 [+5.5, +8.6] | +8.8 [+7.2, +10.9] | +9.3 [+7.8, +10.8] | +11.6 [+7.7, +13.7] |

## Scan A, kiwi: change against the full scan (points)

| estimator | G = 0 | G = 60 | G = 90 | G = 120 | G = 150 | G = 180 |
|---|---|---|---|---|---|---|
| shipped gate | +0.0 [+0.0, +0.0] | +1.7 [+0.1, +2.9] | -0.3 [-3.7, +2.9] | +1.5 [-2.2, +4.1] | +1.7 [-0.2, +3.3] | +4.4 [-0.1, +8.3] |
| forced carve | +0.0 [+0.0, +0.0] | +1.7 [+0.1, +2.9] | -0.3 [-3.7, +2.9] | +1.5 [-2.2, +4.1] | +1.7 [-0.2, +3.3] | +4.4 [-0.1, +8.3] |
| plane closing | +0.0 [+0.0, +0.0] | +0.3 [-0.3, +2.4] | +0.4 [-0.5, +2.0] | +1.7 [-0.5, +4.4] | +2.3 [+0.4, +5.2] | +4.3 [+1.0, +7.1] |
| BL w=0.75 | +0.0 [+0.0, +0.0] | +0.7 [+0.1, +1.8] | +0.2 [-0.8, +1.0] | +1.7 [+0.3, +3.4] | +2.2 [+0.7, +4.1] | +4.3 [+0.7, +6.5] |
| BL w=0.5 | +0.0 [+0.0, +0.0] | +1.0 [+0.4, +1.6] | +0.0 [-1.8, +1.4] | +1.6 [-0.0, +3.7] | +2.0 [+0.6, +3.6] | +4.3 [+0.4, +6.5] |

## Scan A, sweet potato: signed error (%)

| estimator | G = 0 | G = 60 | G = 90 | G = 120 | G = 150 | G = 180 |
|---|---|---|---|---|---|---|
| shipped gate | +2.4 [+2.4, +2.4] | +4.0 [+2.4, +8.0] | +4.0 [-0.0, +9.0] | +5.0 [+1.7, +8.7] | +5.7 [+2.1, +9.0] | +5.9 [+1.4, +8.2] |
| forced carve | +2.4 [+2.4, +2.4] | +4.0 [+2.4, +8.0] | +4.0 [-0.0, +9.0] | +5.0 [+1.7, +8.7] | +5.7 [+2.1, +9.0] | +5.9 [+1.4, +8.2] |
| plane closing | -1.7 [-1.7, -1.7] | -0.9 [-1.9, +0.2] | -0.5 [-1.6, +1.0] | +0.1 [-1.5, +1.8] | +1.0 [-0.0, +1.9] | +1.3 [+0.4, +3.0] |
| BL w=0.75 | -0.7 [-0.7, -0.7] | +0.3 [-0.7, +2.1] | +0.6 [-0.8, +2.9] | +1.3 [-0.7, +3.4] | +2.1 [+0.5, +3.5] | +2.5 [+1.1, +4.3] |
| BL w=0.5 | +0.3 [+0.3, +0.3] | +1.5 [+0.4, +4.0] | +1.7 [-0.3, +4.9] | +2.5 [+0.1, +5.2] | +3.3 [+1.0, +5.1] | +3.6 [+1.2, +5.6] |

## Scan A, sweet potato: change against the full scan (points)

| estimator | G = 0 | G = 60 | G = 90 | G = 120 | G = 150 | G = 180 |
|---|---|---|---|---|---|---|
| shipped gate | +0.0 [+0.0, +0.0] | +1.6 [+0.0, +5.6] | +1.6 [-2.4, +6.6] | +2.6 [-0.7, +6.3] | +3.3 [-0.3, +6.7] | +3.6 [-1.0, +5.8] |
| forced carve | +0.0 [+0.0, +0.0] | +1.6 [+0.0, +5.6] | +1.6 [-2.4, +6.6] | +2.6 [-0.7, +6.3] | +3.3 [-0.3, +6.7] | +3.6 [-1.0, +5.8] |
| plane closing | +0.0 [+0.0, +0.0] | +0.8 [-0.2, +1.9] | +1.2 [+0.2, +2.7] | +1.8 [+0.3, +3.5] | +2.7 [+1.7, +3.6] | +3.1 [+2.2, +4.7] |
| BL w=0.75 | +0.0 [+0.0, +0.0] | +1.0 [-0.0, +2.8] | +1.3 [-0.1, +3.7] | +2.0 [+0.0, +4.2] | +2.8 [+1.2, +4.2] | +3.2 [+1.8, +5.0] |
| BL w=0.5 | +0.0 [+0.0, +0.0] | +1.2 [+0.1, +3.7] | +1.4 [-0.6, +4.6] | +2.2 [-0.2, +4.9] | +3.0 [+0.7, +4.8] | +3.3 [+0.9, +5.2] |

## Scan A: frames, gaps and noise estimate per gap (mean [min, max] over the six placements)

| nominal gap G | frames kept | actual gap of the kept frames (deg) | gap the pipeline reports (deg) | noise estimate (mm) | stock gate on carve |
|---|---|---|---|---|---|
| 0 | 292 [292, 292] | 5.1 [5.1, 5.1] | 6.0 [6.0, 6.0] | 2.30 [2.30, 2.30] | 1 / 1 |
| 60 | 243 [223, 270] | 62.1 [60.9, 64.2] | 60.5 [52.0, 66.0] | 2.28 [2.13, 2.36] | 6 / 6 |
| 90 | 220 [199, 247] | 92.1 [90.7, 94.4] | 90.8 [79.0, 99.0] | 2.22 [2.06, 2.31] | 6 / 6 |
| 120 | 195 [170, 233] | 122.1 [120.3, 123.7] | 122.0 [109.0, 132.0] | 2.22 [2.09, 2.43] | 6 / 6 |
| 150 | 172 [148, 207] | 152.1 [150.2, 153.6] | 151.5 [138.0, 158.0] | 2.18 [2.00, 2.34] | 6 / 6 |
| 180 | 146 [127, 165] | 182.1 [180.1, 183.9] | 181.2 [176.0, 188.0] | 2.18 [2.01, 2.57] | 6 / 6 |

## Scan A: plane-closing envelope and underside term by gap, mL (mean [min, max] over the six placements; scan B as it is is in the reference rows below)

| food | quantity | G = 0 | G = 60 | G = 90 | G = 120 | G = 150 | G = 180 |
|---|---|---|---|---|---|---|---|
| kiwi | envelope | 114.4 [114.4, 114.4] | 114.8 [114.1, 116.2] | 114.7 [113.7, 115.9] | 116.2 [114.2, 118.8] | 116.5 [114.8, 119.5] | 118.3 [115.3, 121.7] |
| kiwi | underside | 19.0 [19.0, 19.0] | 19.2 [18.7, 19.6] | 19.1 [18.8, 19.5] | 19.3 [18.7, 19.6] | 19.1 [18.5, 19.6] | 19.1 [17.8, 20.4] |
| sweet potato | envelope | 293.3 [293.3, 293.3] | 295.5 [292.0, 298.9] | 297.0 [295.1, 300.3] | 298.7 [293.9, 302.2] | 300.8 [297.4, 302.5] | 302.2 [299.1, 306.6] |
| sweet potato | underside | 45.6 [45.6, 45.6] | 45.8 [43.7, 47.6] | 46.2 [44.0, 48.5] | 46.4 [45.6, 47.9] | 46.3 [45.2, 48.5] | 46.8 [45.6, 49.0] |

## Scan B (20261017_213105), as it is (reference rows)

| item | frames | gap printed (deg) | noise estimate (mm) | shipped gate err % | forced carve err % | plane closing err % | BL w=0.75 err % | BL w=0.5 err % | envelope mL | underside mL |
|---|---|---|---|---|---|---|---|---|---|---|
| sweet potato | 207 | 147 | 4.49 | -1.3 | -1.3 | -12.2 | -9.6 | -6.9 | 258.6 | 37.3 |
| kiwi | 207 | 147 | 4.49 | -0.5 | -0.5 | -11.3 | -8.7 | -6.1 | 95.6 | 15.3 |

## Scan A, full scan (gap 0) rows

| item | frames | gap printed (deg) | noise estimate (mm) | shipped gate err % | forced carve err % | plane closing err % | BL w=0.75 err % | BL w=0.5 err % | envelope mL | underside mL |
|---|---|---|---|---|---|---|---|---|---|---|
| kiwi | 292 | 6 | 2.30 | +9.2 | +9.2 | +5.3 | +6.3 | +7.2 | 114.4 | 19.0 |
| sweet potato | 292 | 6 | 2.30 | +2.4 | +2.4 | -1.7 | -0.7 | +0.3 | 293.3 | 45.6 |
