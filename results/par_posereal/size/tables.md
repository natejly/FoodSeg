# posereal size supplement (amendments A6 and A7): the dual-estimator item rows under RF and G, by recipe

Plates only; GT masks, oracle names, learned correction off, shipped sensing and refinement (`eval.corrfit_dual_run --paths --poses pipeline --depth pipeline --masks gt`).  Strict per-item APE = 100 |V - V_gt| / V_gt, signed error = 100 (V - V_gt) / V_gt (percent); medians over items; scene-clustered percentile bootstrap (2000 resamples, seed 0); bins of the TRUE volume, closed on the left: below 10 mL, 10 to 20 mL, 20 to 80 mL, 80 mL and above.  Descriptive tables for the recipe-v1 scenes, the recipe-v2 scenes and, where a cell holds both, all scenes (RF exists on the v1 scenes only, A7 item 2; a contrast between v1 and v2 scenes is descriptive and decides no word, A7 item 3); the words of A6 item 8 are for S285 only (RF read on its v1 scenes, G printed for v1, v2 and all scenes, A7 item 4).  D21 is the rehearsal set and the gate of G6, not a result.

## Gates

* G1 (par_sz_pre, every scan of S285 and V95; A7 item 2: per set, condition and recipe stratum):
  * S285: 142 v1 and 143 v2 scenes; the stock leg fails on 0 of 143 v2 scenes (0.0 %): no fallback; RF v1: 0 of 142 fail (0.0 %), run; G v1: 0 of 142 fail (0.0 %), run; G v2: 0 of 143 fail (0.0 %), run; C0 v1: 0 of 142 fail (0.0 %), run; C0 v2: 0 of 143 fail (0.0 %), run.
  * V95: 50 v1 and 45 v2 scenes; the stock leg fails on 0 of 45 v2 scenes (0.0 %): no fallback; RF v1: 0 of 50 fail (0.0 %), run; G v1: 0 of 50 fail (0.0 %), run; G v2: 0 of 45 fail (0.0 %), run.
* G6 (D21, graded as G2): **PASS**; largest |difference| 0 mL over the stock and forced-carve columns of 21 scenes x 2 captures x G, RF.
* G7 (reported, blocks nothing): GTM_T0: PASS (68 items, max |diff| 1.17e-12 mL); GTM_T2: PASS (68 items, max |diff| 5.12e-12 mL); MAIN/sizepolicy rows (raw volumes of the rows file (no floor at 1 mL, no imputation); columns dual_v_stock, dual_v_carve, dual_v_plane): PASS, largest |diff| 5.12e-12 mL; T0 68 items in both, 0 only ours, 0 only theirs, stock PASS, carve PASS, plane PASS; T2 68 items in both, 0 only ours, 0 only theirs, stock PASS, carve PASS, plane PASS.

## S285

### S285 T0 C0 (stock law), recipe-v1 scenes: 38 items in 9 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 13 / 9 | 33.4 [15.5, 48.2] / 33.4 [15.5, 48.2] | 35.2 [15.5, 49.5] / 35.2 [15.5, 49.5] | 21.0 [17.6, 46.2] / 21.0 [17.6, 46.2] | -10.3 [-14.3, 1.1] | -14.3 [-18.4, 3.1] | 69.2 [35.7, 100.0] |
| 10 to 20 mL | 12 / 5 | 35.0 [23.5, 51.7] / 35.0 [23.5, 51.7] | 44.8 [30.2, 54.2] / 44.8 [30.2, 54.2] | 22.5 [16.2, 38.2] / 22.5 [16.2, 38.2] | -16.5 [-27.2, -13.3] | -22.3 [-31.3, -6.7] | 33.3 [0.0, 88.9] |
| 20 to 80 mL | 6 / 4 | 14.1 [0.5, 27.5] / 16.7 [0.5, 27.5] | 26.8 [22.1, 28.3] / 26.8 [22.1, 28.3] | 1.3 [-2.6, 15.6] / 5.0 [0.5, 15.6] | -15.3 [-27.8, -10.5] | -21.8 [-27.8, -10.4] | 50.0 [0.0, 100.0] |
| 80 mL and above | 7 / 5 | 7.4 [-6.6, 18.7] / 7.9 [5.3, 18.7] | 9.6 [-1.7, 18.7] / 9.6 [5.3, 18.7] | -7.9 [-13.4, 3.5] / 9.3 [6.3, 13.4] | -1.1 [-12.9, 8.1] | -0.3 [-9.4, 8.1] | 85.7 [50.0, 100.0] |
| all | 38 / 9 | 24.6 [15.0, 32.1] / 24.6 [15.0, 32.1] | 28.6 [15.6, 35.2] / 28.6 [15.6, 35.2] | 16.8 [8.1, 21.5] / 16.8 [14.3, 21.5] | -11.4 [-14.6, -8.8] | -11.8 [-16.0, -1.2] | 57.9 [25.0, 100.0] |

Slope of log |error in mL| on log true volume, forced carve: 0.60 [0.36, 0.79] (38 items, 0 with a zero error left out).  Scans: 9; sigma (median, mm) 9.0 [3.6, 13.2]; refusal share (refinement mode other than `refine`) 0.0 [0.0, 0.0]; gate on 66.7 [33.3, 100.0].

### S285 T0 C0 (recipe-v2 law), recipe-v2 scenes: 30 items in 7 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 7 / 4 | 32.1 [13.7, 81.9] / 32.1 [13.7, 81.9] | 32.1 [13.7, 81.9] / 32.1 [13.7, 81.9] | 6.2 [-4.2, 51.7] / 12.7 [6.6, 51.7] | -25.9 [-30.2, -0.7] | -19.4 [-40.6, 11.0] | 100.0 [100.0, 100.0] |
| 10 to 20 mL | 13 / 5 | 34.0 [1.2, 45.1] / 34.0 [5.8, 45.1] | 34.0 [7.4, 45.1] / 34.0 [15.7, 45.1] | 15.6 [-2.5, 23.4] / 15.8 [5.8, 34.8] | -17.8 [-29.1, -4.1] | -18.2 [-29.1, 9.2] | 76.9 [33.3, 100.0] |
| 20 to 80 mL | 4 / 4 | 16.9 [-17.4, 35.7] / 18.5 [14.2, 35.7] | 16.9 [-17.4, 35.7] / 18.5 [14.2, 35.7] | -4.5 [-28.5, 24.2] / 17.2 [1.3, 28.5] | -7.7 [-18.2, 11.1] | -1.3 [-18.2, 11.1] | 100.0 [100.0, 100.0] |
| 80 mL and above | 6 / 4 | 13.8 [-2.4, 17.2] / 13.8 [2.4, 17.2] | 13.8 [4.4, 17.2] / 13.8 [4.4, 17.2] | -1.7 [-2.4, 0.5] / 2.6 [1.6, 2.9] | -9.6 [-14.2, -2.8] | -11.2 [-14.4, -2.8] | 83.3 [40.0, 100.0] |
| all | 30 / 7 | 18.6 [5.8, 34.0] / 22.3 [11.2, 34.0] | 18.6 [14.6, 34.0] / 22.3 [15.0, 34.0] | 5.3 [1.7, 12.7] / 11.5 [5.3, 15.8] | -12.8 [-24.7, -4.9] | -10.7 [-24.7, -2.8] | 86.7 [57.1, 100.0] |

Slope of log |error in mL| on log true volume, forced carve: 0.78 [0.48, 1.20] (30 items, 0 with a zero error left out).  Scans: 7; sigma (median, mm) 7.0 [6.0, 10.9]; refusal share (refinement mode other than `refine`) 0.0 [0.0, 0.0]; gate on 85.7 [57.1, 100.0].

### S285 T0 C0 (stock law on v1, recipe-v2 law on v2), all scenes: 68 items in 16 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 20 / 13 | 32.7 [16.6, 46.2] / 32.7 [16.6, 46.2] | 33.7 [16.7, 45.1] / 33.7 [16.7, 45.1] | 17.6 [6.6, 33.4] / 18.2 [12.7, 33.4] | -10.8 [-18.8, -4.9] | -15.4 [-23.2, 1.1] | 80.0 [55.0, 100.0] |
| 10 to 20 mL | 25 / 10 | 34.0 [8.1, 44.7] / 34.0 [21.1, 44.7] | 37.9 [18.0, 52.8] / 37.9 [25.4, 52.8] | 16.2 [6.0, 23.5] / 20.4 [13.7, 31.0] | -17.8 [-26.3, -10.8] | -17.5 [-28.2, -6.5] | 56.0 [22.2, 90.5] |
| 20 to 80 mL | 10 / 8 | 16.9 [0.5, 27.5] / 18.5 [7.4, 27.5] | 24.1 [14.2, 28.3] / 24.1 [17.4, 28.3] | 0.9 [-8.8, 15.6] / 8.8 [2.0, 24.2] | -11.0 [-22.5, -5.3] | -15.3 [-25.3, 0.2] | 70.0 [36.4, 100.0] |
| 80 mL and above | 13 / 9 | 9.6 [-2.1, 17.2] / 9.6 [4.9, 17.2] | 12.8 [4.4, 17.2] / 12.8 [5.3, 17.2] | -2.4 [-11.3, -1.6] / 6.3 [2.4, 11.3] | -6.5 [-13.7, 1.7] | -6.4 [-14.2, 4.9] | 84.6 [60.0, 100.0] |
| all | 68 / 16 | 23.3 [14.5, 32.1] / 24.2 [15.5, 32.5] | 26.8 [15.7, 32.8] / 27.9 [17.2, 33.0] | 8.7 [4.9, 16.2] / 15.3 [10.2, 18.6] | -11.5 [-16.3, -9.8] | -12.6 [-18.5, -3.8] | 70.6 [47.7, 93.7] |

Slope of log |error in mL| on log true volume, forced carve: 0.67 [0.49, 0.87] (68 items, 0 with a zero error left out).  Scans: 16; sigma (median, mm) 8.3 [6.5, 10.9]; refusal share (refinement mode other than `refine`) 0.0 [0.0, 0.0]; gate on 75.0 [56.2, 93.8].

### S285 T0 G, recipe-v1 scenes: 600 items in 142 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 143 / 82 | 41.3 [29.1, 56.6] / 41.3 [29.1, 56.6] | 41.3 [29.1, 56.6] / 41.3 [29.1, 56.6] | 41.6 [23.0, 59.0] / 41.6 [25.6, 59.0] | -2.5 [-5.7, -0.2] | 0.4 [-8.5, 8.8] | 100.0 [100.0, 100.0] |
| 10 to 20 mL | 188 / 98 | 28.3 [24.7, 33.6] / 28.9 [25.9, 33.6] | 28.3 [24.7, 33.6] / 28.9 [25.9, 33.6] | 15.0 [11.3, 18.1] / 16.3 [12.8, 18.3] | -12.2 [-14.8, -10.2] | -12.5 [-16.0, -9.9] | 100.0 [100.0, 100.0] |
| 20 to 80 mL | 178 / 106 | 17.3 [14.3, 20.9] / 17.7 [15.6, 21.1] | 17.3 [14.3, 20.9] / 17.7 [15.6, 21.1] | 1.9 [-0.4, 3.1] / 7.6 [5.6, 9.2] | -10.6 [-13.7, -8.9] | -10.1 [-14.2, -7.7] | 100.0 [100.0, 100.0] |
| 80 mL and above | 91 / 76 | 5.9 [4.4, 7.8] / 6.3 [4.7, 8.3] | 5.9 [4.4, 7.8] / 6.3 [4.7, 8.3] | -6.8 [-8.7, -5.5] / 7.6 [6.8, 10.5] | 1.8 [-1.2, 4.0] | 1.3 [-1.0, 5.1] | 100.0 [100.0, 100.0] |
| all | 600 / 142 | 21.4 [17.6, 23.8] / 21.9 [19.6, 24.4] | 21.4 [17.6, 23.8] / 21.9 [19.6, 24.4] | 8.1 [5.9, 10.3] / 12.6 [11.0, 13.6] | -8.3 [-10.2, -6.5] | -9.2 [-11.4, -7.8] | 100.0 [100.0, 100.0] |

Slope of log |error in mL| on log true volume, forced carve: 0.41 [0.29, 0.52] (600 items, 0 with a zero error left out).  Scans: 142; sigma (median, mm) 4.7 [4.2, 5.1]; refusal share (refinement mode other than `refine`) 100.0 [100.0, 100.0]; gate on 100.0 [100.0, 100.0].

### S285 T0 G, recipe-v2 scenes: 609 items in 143 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 167 / 91 | 42.3 [34.2, 52.6] / 42.5 [34.8, 52.6] | 42.3 [34.2, 53.9] / 42.5 [34.8, 53.9] | 26.6 [22.2, 37.9] / 31.6 [25.9, 41.7] | -12.4 [-17.4, -7.8] | -10.9 [-17.4, -5.2] | 99.4 [98.1, 100.0] |
| 10 to 20 mL | 148 / 86 | 39.2 [31.6, 42.3] / 39.2 [31.6, 42.3] | 39.2 [31.6, 42.3] / 39.2 [31.6, 42.3] | 20.4 [16.0, 27.4] / 21.1 [17.7, 27.9] | -15.1 [-17.8, -11.3] | -18.1 [-21.4, -12.0] | 97.3 [92.4, 100.0] |
| 20 to 80 mL | 202 / 112 | 23.5 [18.4, 27.5] / 23.7 [18.8, 27.5] | 23.8 [18.8, 28.4] / 24.1 [19.2, 28.4] | 6.8 [4.8, 9.9] / 9.9 [7.6, 12.9] | -14.3 [-15.6, -12.4] | -14.3 [-17.6, -10.3] | 98.0 [94.4, 100.0] |
| 80 mL and above | 92 / 77 | 5.9 [3.6, 9.8] / 7.2 [4.8, 10.8] | 7.0 [4.3, 10.6] / 7.2 [5.5, 11.5] | -6.3 [-7.5, -4.2] / 8.7 [7.3, 11.4] | -0.9 [-5.7, 2.8] | 1.5 [-3.4, 4.8] | 96.7 [92.9, 100.0] |
| all | 609 / 143 | 27.4 [23.6, 31.2] / 28.0 [23.9, 31.4] | 27.5 [23.6, 31.4] / 28.2 [24.4, 31.6] | 12.2 [9.0, 15.7] / 16.2 [14.2, 18.7] | -12.7 [-14.6, -10.6] | -12.0 [-14.3, -9.1] | 98.0 [95.4, 100.0] |

Slope of log |error in mL| on log true volume, forced carve: 0.49 [0.40, 0.58] (609 items, 0 with a zero error left out).  Scans: 143; sigma (median, mm) 5.0 [4.3, 5.4]; refusal share (refinement mode other than `refine`) 100.0 [100.0, 100.0]; gate on 97.9 [95.1, 100.0].

### S285 T0 G, all scenes: 1209 items in 285 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 310 / 173 | 41.8 [35.4, 50.2] / 42.1 [36.0, 50.2] | 41.8 [35.4, 50.8] / 42.1 [36.0, 50.8] | 31.7 [24.8, 42.6] / 33.7 [28.7, 42.8] | -7.1 [-9.7, -4.0] | -8.4 [-12.1, -2.6] | 99.7 [99.0, 100.0] |
| 10 to 20 mL | 336 / 184 | 32.7 [28.4, 37.0] / 32.7 [28.8, 37.0] | 32.7 [28.4, 37.0] / 32.7 [28.8, 37.0] | 17.3 [14.3, 19.4] / 18.1 [16.1, 20.3] | -13.3 [-15.3, -11.5] | -14.6 [-17.7, -11.1] | 98.8 [96.7, 100.0] |
| 20 to 80 mL | 380 / 218 | 20.6 [17.2, 23.3] / 20.8 [17.5, 23.5] | 20.7 [17.2, 23.6] / 20.9 [17.5, 23.6] | 4.1 [2.6, 6.3] / 8.6 [7.0, 9.8] | -13.2 [-14.3, -11.1] | -12.3 [-14.6, -9.3] | 98.9 [97.1, 100.0] |
| 80 mL and above | 183 / 153 | 5.9 [4.6, 7.4] / 6.8 [5.5, 7.8] | 6.3 [4.7, 7.7] / 7.0 [5.5, 8.5] | -6.6 [-7.4, -5.4] / 8.3 [7.2, 10.4] | 0.7 [-2.4, 2.7] | 1.3 [-0.8, 4.1] | 98.4 [96.2, 100.0] |
| all | 1209 / 285 | 23.6 [21.5, 26.2] / 24.3 [22.0, 26.6] | 23.7 [21.5, 26.4] / 24.4 [22.2, 26.7] | 9.6 [8.0, 11.5] / 13.9 [12.7, 15.4] | -10.4 [-11.7, -9.0] | -10.5 [-12.4, -8.8] | 99.0 [97.7, 100.0] |

Slope of log |error in mL| on log true volume, forced carve: 0.45 [0.38, 0.52] (1209 items, 0 with a zero error left out).  Scans: 285; sigma (median, mm) 4.7 [4.4, 5.1]; refusal share (refinement mode other than `refine`) 100.0 [100.0, 100.0]; gate on 98.9 [97.5, 100.0].

### S285 T0 RF, recipe-v1 scenes: 600 items in 142 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 143 / 82 | 44.0 [34.4, 59.3] / 45.6 [34.5, 59.3] | 44.0 [34.9, 61.9] / 45.6 [35.2, 61.9] | 36.0 [23.4, 61.5] / 39.5 [25.8, 63.3] | -7.7 [-10.8, -3.0] | -6.1 [-13.2, 6.0] | 88.1 [79.1, 95.9] |
| 10 to 20 mL | 188 / 98 | 34.3 [27.0, 37.6] / 34.3 [27.0, 37.6] | 34.8 [31.3, 38.8] / 34.8 [31.3, 38.8] | 18.5 [15.0, 22.7] / 18.7 [15.5, 23.3] | -13.7 [-15.9, -11.3] | -16.0 [-18.7, -12.7] | 91.5 [85.7, 96.3] |
| 20 to 80 mL | 178 / 106 | 19.9 [16.0, 23.4] / 20.3 [16.2, 23.6] | 22.5 [18.5, 25.9] / 22.5 [18.9, 26.0] | 4.5 [2.6, 6.3] / 7.6 [6.4, 9.1] | -13.6 [-16.0, -11.5] | -14.9 [-18.0, -11.4] | 93.3 [88.4, 97.4] |
| 80 mL and above | 91 / 76 | 8.1 [5.6, 9.9] / 8.7 [6.1, 11.3] | 8.8 [6.8, 11.6] / 8.8 [6.8, 11.6] | -4.9 [-6.9, -3.3] / 8.5 [6.6, 9.4] | -2.9 [-7.2, 2.5] | -0.3 [-4.1, 2.2] | 92.3 [85.4, 97.8] |
| all | 600 / 142 | 23.9 [21.0, 27.1] / 24.5 [21.5, 27.3] | 25.9 [22.7, 28.9] / 26.2 [22.8, 28.9] | 10.6 [8.5, 13.1] / 13.5 [11.6, 14.9] | -11.1 [-12.7, -9.2] | -12.8 [-14.8, -10.3] | 91.3 [86.0, 95.9] |

Slope of log |error in mL| on log true volume, forced carve: 0.44 [0.33, 0.53] (600 items, 0 with a zero error left out).  Scans: 142; sigma (median, mm) 5.2 [4.8, 6.0]; refusal share (refinement mode other than `refine`) 0.0 [0.0, 0.0]; gate on 91.5 [86.6, 95.8].

### S285 T2 C0 (stock law), recipe-v1 scenes: 38 items in 9 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 13 / 9 | 41.1 [4.2, 63.0] / 41.1 [4.2, 63.0] | 41.1 [4.2, 63.0] / 41.1 [4.2, 63.0] | 29.6 [10.5, 48.4] / 29.6 [10.5, 48.4] | -8.0 [-14.1, 2.4] | -11.4 [-31.7, 7.2] | 69.2 [36.4, 93.8] |
| 10 to 20 mL | 12 / 5 | 25.1 [15.8, 46.7] / 25.1 [15.8, 46.7] | 37.9 [18.5, 57.7] / 37.9 [18.5, 57.7] | 16.3 [8.1, 36.3] / 16.3 [10.7, 36.3] | -16.7 [-32.8, -11.3] | -21.6 [-37.3, -7.8] | 58.3 [0.0, 91.7] |
| 20 to 80 mL | 6 / 4 | 11.0 [-1.0, 48.1] / 14.4 [1.0, 48.1] | 24.3 [21.0, 48.1] / 24.3 [21.0, 48.1] | -0.0 [-7.0, 8.4] / 7.4 [1.0, 8.4] | -23.3 [-31.0, -14.0] | -16.9 [-39.7, -14.0] | 50.0 [0.0, 100.0] |
| 80 mL and above | 7 / 5 | 8.0 [-5.5, 15.1] / 8.1 [6.4, 15.1] | 8.1 [6.4, 15.3] / 8.1 [6.4, 15.3] | -10.0 [-13.6, -0.2] / 10.0 [7.8, 13.6] | 1.7 [-7.1, 5.5] | 1.8 [-7.1, 5.5] | 85.7 [50.0, 100.0] |
| all | 38 / 9 | 17.3 [6.4, 31.6] / 17.3 [7.9, 31.6] | 24.3 [12.3, 40.1] / 24.3 [12.3, 40.1] | 9.0 [-2.3, 16.0] / 11.6 [10.7, 16.0] | -10.3 [-14.1, -1.6] | -12.7 [-23.4, -1.0] | 65.8 [33.3, 92.9] |

Slope of log |error in mL| on log true volume, forced carve: 0.73 [0.49, 0.95] (38 items, 0 with a zero error left out).  Scans: 9; sigma (median, mm) 7.7 [5.5, 13.8]; refusal share (refinement mode other than `refine`) 0.0 [0.0, 0.0]; gate on 66.7 [33.3, 88.9].

### S285 T2 C0 (recipe-v2 law), recipe-v2 scenes: 30 items in 7 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 7 / 4 | 16.6 [15.6, 72.9] / 16.6 [15.6, 72.9] | 16.6 [15.6, 72.9] / 16.6 [15.6, 72.9] | 13.2 [3.6, 23.0] / 13.9 [9.9, 23.0] | -10.0 [-50.0, 4.2] | -2.7 [-50.0, 7.1] | 100.0 [100.0, 100.0] |
| 10 to 20 mL | 13 / 5 | 28.7 [5.8, 46.4] / 28.7 [16.7, 46.4] | 28.7 [5.8, 46.4] / 28.7 [16.7, 46.4] | 15.3 [-2.6, 26.5] / 19.5 [2.8, 31.9] | -13.7 [-31.1, -0.5] | -9.2 [-27.4, 1.0] | 100.0 [100.0, 100.0] |
| 20 to 80 mL | 4 / 4 | 12.1 [-17.9, 31.8] / 21.8 [1.5, 31.8] | 12.1 [-17.9, 31.8] / 21.8 [1.5, 31.8] | -7.1 [-24.9, 19.1] / 16.2 [0.9, 24.9] | -2.9 [-24.8, 11.9] | -5.5 [-24.8, 11.9] | 100.0 [100.0, 100.0] |
| 80 mL and above | 6 / 4 | 3.2 [-11.1, 5.6] / 5.6 [3.2, 11.1] | 3.2 [-11.1, 5.6] / 5.6 [3.2, 11.1] | -5.1 [-8.1, -3.8] / 5.2 [3.8, 8.1] | -1.2 [-3.0, 0.5] | -0.4 [-3.9, 1.9] | 100.0 [100.0, 100.0] |
| all | 30 / 7 | 16.2 [8.0, 31.8] / 17.5 [11.1, 31.8] | 16.2 [8.0, 31.8] / 17.5 [11.1, 31.8] | 1.7 [-2.6, 15.3] / 13.7 [3.8, 19.8] | -6.9 [-23.2, -0.0] | -3.8 [-21.2, 1.9] | 100.0 [100.0, 100.0] |

Slope of log |error in mL| on log true volume, forced carve: 0.51 [0.23, 0.90] (30 items, 0 with a zero error left out).  Scans: 7; sigma (median, mm) 5.6 [5.2, 6.5]; refusal share (refinement mode other than `refine`) 0.0 [0.0, 0.0]; gate on 100.0 [100.0, 100.0].

### S285 T2 C0 (stock law on v1, recipe-v2 law on v2), all scenes: 68 items in 16 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 20 / 13 | 29.5 [12.5, 51.8] / 29.5 [12.5, 51.8] | 29.4 [15.6, 51.8] / 29.4 [15.6, 51.8] | 13.6 [11.4, 31.8] / 14.9 [11.4, 31.8] | -8.6 [-22.1, 1.6] | -14.5 [-27.1, 6.3] | 80.0 [55.0, 100.0] |
| 10 to 20 mL | 25 / 10 | 28.7 [15.8, 42.7] / 28.7 [16.7, 42.7] | 35.7 [16.7, 54.0] / 35.7 [17.6, 54.0] | 16.0 [3.0, 19.8] / 18.1 [9.4, 26.6] | -15.6 [-23.8, -10.6] | -17.7 [-30.2, -4.6] | 80.0 [50.0, 100.0] |
| 20 to 80 mL | 10 / 8 | 11.0 [-1.5, 48.1] / 19.5 [1.5, 48.1] | 24.3 [7.6, 48.1] / 24.3 [17.9, 48.1] | -0.9 [-10.6, 8.4] / 8.0 [1.0, 18.8] | -18.7 [-31.0, -1.0] | -16.3 [-34.6, -3.3] | 70.0 [36.4, 100.0] |
| 80 mL and above | 13 / 9 | 6.4 [2.1, 8.1] / 8.0 [5.7, 10.0] | 8.0 [3.2, 10.2] / 8.0 [5.7, 11.1] | -8.0 [-10.0, -4.4] / 8.0 [5.3, 10.0] | 0.5 [-3.1, 2.2] | -0.0 [-3.5, 2.2] | 92.3 [72.7, 100.0] |
| all | 68 / 16 | 16.6 [8.6, 27.2] / 17.5 [11.1, 27.8] | 19.1 [12.3, 31.7] / 22.7 [15.9, 31.7] | 6.5 [-0.4, 14.6] / 13.3 [8.9, 18.1] | -10.2 [-14.1, -3.0] | -9.3 [-17.7, -2.0] | 80.9 [58.9, 100.0] |

Slope of log |error in mL| on log true volume, forced carve: 0.64 [0.43, 0.83] (68 items, 0 with a zero error left out).  Scans: 16; sigma (median, mm) 6.4 [5.5, 9.3]; refusal share (refinement mode other than `refine`) 0.0 [0.0, 0.0]; gate on 81.2 [62.5, 100.0].

### S285 T2 G, recipe-v1 scenes: 600 items in 142 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 143 / 82 | 30.0 [19.7, 40.1] / 31.1 [23.3, 40.1] | 30.0 [19.7, 40.1] / 31.1 [23.3, 40.1] | 38.2 [22.5, 57.5] / 38.2 [23.3, 57.5] | 0.6 [-1.8, 3.5] | 7.1 [-4.5, 20.3] | 100.0 [100.0, 100.0] |
| 10 to 20 mL | 188 / 98 | 22.3 [18.6, 26.9] / 23.0 [20.1, 27.1] | 22.3 [18.6, 26.9] / 23.0 [20.1, 27.1] | 12.2 [8.5, 14.5] / 14.2 [12.0, 17.0] | -7.0 [-10.2, -5.1] | -8.8 [-12.3, -6.1] | 100.0 [100.0, 100.0] |
| 20 to 80 mL | 178 / 106 | 13.8 [10.8, 16.3] / 14.8 [11.9, 16.8] | 13.8 [10.8, 16.3] / 14.8 [11.9, 16.8] | -0.8 [-2.6, 2.1] / 6.8 [4.8, 9.0] | -8.5 [-10.2, -6.6] | -8.0 [-10.7, -4.6] | 100.0 [100.0, 100.0] |
| 80 mL and above | 91 / 76 | 3.9 [2.1, 6.7] / 6.3 [4.8, 7.8] | 3.9 [2.1, 6.7] / 6.3 [4.8, 7.8] | -7.9 [-10.2, -6.2] / 9.1 [7.7, 11.9] | 2.2 [-0.4, 5.4] | 2.8 [0.1, 6.2] | 100.0 [100.0, 100.0] |
| all | 600 / 142 | 15.9 [12.4, 18.3] / 17.3 [15.1, 19.5] | 15.9 [12.4, 18.3] / 17.3 [15.1, 19.5] | 4.9 [3.2, 7.4] / 12.1 [10.7, 13.3] | -4.6 [-6.2, -2.8] | -5.2 [-7.0, -3.4] | 100.0 [100.0, 100.0] |

Slope of log |error in mL| on log true volume, forced carve: 0.47 [0.36, 0.57] (600 items, 0 with a zero error left out).  Scans: 142; sigma (median, mm) 4.2 [3.9, 4.6]; refusal share (refinement mode other than `refine`) 100.0 [100.0, 100.0]; gate on 100.0 [100.0, 100.0].

### S285 T2 G, recipe-v2 scenes: 609 items in 143 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 167 / 91 | 32.6 [23.9, 41.5] / 35.9 [26.5, 41.8] | 32.6 [23.9, 41.5] / 35.9 [26.5, 41.8] | 24.8 [21.1, 32.2] / 28.4 [23.1, 36.5] | -2.4 [-5.0, 0.8] | -7.6 [-12.0, 0.2] | 100.0 [100.0, 100.0] |
| 10 to 20 mL | 148 / 86 | 23.7 [18.1, 31.5] / 24.7 [19.2, 32.4] | 23.7 [18.1, 31.5] / 24.7 [19.2, 32.4] | 19.1 [12.2, 22.6] / 19.9 [15.4, 24.0] | -6.5 [-9.3, -3.5] | -4.9 [-10.6, -1.2] | 100.0 [100.0, 100.0] |
| 20 to 80 mL | 202 / 112 | 17.2 [13.0, 19.7] / 17.4 [14.1, 20.5] | 17.2 [13.0, 19.7] / 17.4 [14.1, 20.5] | 5.1 [2.7, 7.7] / 8.4 [7.0, 11.4] | -8.7 [-10.4, -6.8] | -9.0 [-11.2, -5.6] | 100.0 [100.0, 100.0] |
| 80 mL and above | 92 / 77 | 0.9 [-1.1, 3.7] / 6.3 [4.6, 7.8] | 0.9 [-1.1, 3.7] / 6.3 [4.6, 7.8] | -7.9 [-10.2, -5.8] / 10.1 [8.0, 10.9] | 3.1 [1.3, 6.1] | 3.8 [1.2, 5.8] | 100.0 [100.0, 100.0] |
| all | 609 / 143 | 18.0 [14.8, 20.9] / 19.3 [16.6, 22.1] | 18.0 [14.8, 20.9] / 19.3 [16.6, 22.1] | 9.7 [6.1, 12.1] / 14.1 [12.5, 16.0] | -4.3 [-6.3, -2.8] | -5.2 [-7.3, -3.0] | 100.0 [100.0, 100.0] |

Slope of log |error in mL| on log true volume, forced carve: 0.49 [0.40, 0.57] (609 items, 0 with a zero error left out).  Scans: 143; sigma (median, mm) 4.3 [3.9, 4.7]; refusal share (refinement mode other than `refine`) 100.0 [100.0, 100.0]; gate on 100.0 [100.0, 100.0].

### S285 T2 G, all scenes: 1209 items in 285 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 310 / 173 | 31.2 [24.6, 38.2] / 32.9 [27.8, 39.0] | 31.2 [24.6, 38.2] / 32.9 [27.8, 39.0] | 26.9 [22.7, 37.2] / 31.0 [25.3, 38.5] | -0.7 [-2.8, 1.5] | -1.9 [-8.3, 3.8] | 100.0 [100.0, 100.0] |
| 10 to 20 mL | 336 / 184 | 23.0 [20.3, 26.9] / 23.9 [21.1, 27.2] | 23.0 [20.3, 26.9] / 23.9 [21.1, 27.2] | 13.4 [11.1, 16.8] / 15.9 [13.4, 19.0] | -6.8 [-8.7, -5.0] | -8.1 [-10.6, -5.2] | 100.0 [100.0, 100.0] |
| 20 to 80 mL | 380 / 218 | 15.2 [12.4, 17.4] / 16.2 [13.8, 17.8] | 15.2 [12.4, 17.4] / 16.2 [13.8, 17.8] | 2.6 [0.5, 3.6] / 7.9 [6.6, 9.1] | -8.5 [-9.9, -7.5] | -8.3 [-9.8, -6.0] | 100.0 [100.0, 100.0] |
| 80 mL and above | 183 / 153 | 2.6 [0.9, 4.3] / 6.3 [5.2, 7.4] | 2.6 [0.9, 4.3] / 6.3 [5.2, 7.4] | -7.9 [-9.6, -6.7] / 9.7 [8.1, 10.9] | 2.9 [1.4, 5.1] | 3.3 [1.3, 5.2] | 100.0 [100.0, 100.0] |
| all | 1209 / 285 | 16.8 [14.3, 18.8] / 18.2 [16.5, 19.8] | 16.8 [14.3, 18.8] / 18.2 [16.5, 19.8] | 6.9 [5.0, 9.3] / 12.9 [12.1, 14.1] | -4.4 [-5.7, -3.3] | -5.3 [-6.6, -3.9] | 100.0 [100.0, 100.0] |

Slope of log |error in mL| on log true volume, forced carve: 0.48 [0.41, 0.55] (1209 items, 0 with a zero error left out).  Scans: 285; sigma (median, mm) 4.2 [4.0, 4.5]; refusal share (refinement mode other than `refine`) 100.0 [100.0, 100.0]; gate on 100.0 [100.0, 100.0].

### S285 T2 RF, recipe-v1 scenes: 600 items in 142 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 143 / 82 | 41.3 [32.0, 56.4] / 41.3 [32.0, 56.4] | 41.3 [32.0, 56.4] / 41.3 [32.0, 56.4] | 43.5 [27.0, 67.7] / 43.5 [28.2, 67.7] | -1.0 [-3.3, 2.3] | 2.1 [-9.9, 15.7] | 100.0 [100.0, 100.0] |
| 10 to 20 mL | 188 / 98 | 27.4 [22.3, 31.1] / 27.6 [23.3, 31.1] | 27.4 [22.3, 31.1] / 27.6 [23.3, 31.1] | 15.4 [12.4, 18.5] / 16.0 [13.9, 19.0] | -8.6 [-11.2, -6.8] | -11.6 [-13.9, -7.6] | 100.0 [100.0, 100.0] |
| 20 to 80 mL | 178 / 106 | 16.5 [14.4, 19.1] / 16.6 [14.6, 19.1] | 16.5 [14.4, 19.1] / 16.6 [14.6, 19.1] | 1.8 [0.1, 3.9] / 6.9 [5.7, 8.4] | -10.2 [-13.0, -8.7] | -9.8 [-12.1, -7.4] | 100.0 [100.0, 100.0] |
| 80 mL and above | 91 / 76 | 6.8 [4.5, 7.9] / 7.2 [6.1, 8.5] | 6.8 [4.5, 7.9] / 7.2 [6.1, 8.5] | -6.9 [-9.3, -4.8] / 9.0 [7.6, 10.1] | 1.2 [-3.2, 5.1] | 1.7 [-0.5, 3.9] | 100.0 [100.0, 100.0] |
| all | 600 / 142 | 19.2 [16.7, 21.8] / 19.3 [17.3, 22.1] | 19.2 [16.7, 21.8] / 19.3 [17.3, 22.1] | 8.4 [6.0, 10.6] / 12.4 [11.1, 13.7] | -6.4 [-7.9, -4.9] | -6.9 [-9.2, -5.1] | 100.0 [100.0, 100.0] |

Slope of log |error in mL| on log true volume, forced carve: 0.40 [0.29, 0.49] (600 items, 0 with a zero error left out).  Scans: 142; sigma (median, mm) 4.4 [4.0, 4.8]; refusal share (refinement mode other than `refine`) 0.7 [0.0, 2.1]; gate on 100.0 [100.0, 100.0].


## V95

### V95 T0 G, recipe-v1 scenes: 197 items in 50 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 0 | | | | | | |
| 10 to 20 mL | 20 / 19 | 18.1 [2.8, 35.3] / 18.1 [10.6, 35.3] | 18.1 [2.8, 35.3] / 18.1 [10.6, 35.3] | 10.9 [0.2, 21.3] / 14.3 [8.9, 21.3] | -8.3 [-10.8, -0.2] | -3.8 [-15.1, 3.3] | 100.0 [100.0, 100.0] |
| 20 to 80 mL | 141 / 50 | 6.5 [4.2, 9.0] / 7.3 [5.7, 9.9] | 6.5 [4.2, 9.0] / 7.3 [5.7, 9.9] | -7.7 [-10.0, -5.6] / 9.7 [7.8, 11.3] | 2.2 [-2.4, 4.5] | 2.4 [-1.1, 4.9] | 100.0 [100.0, 100.0] |
| 80 mL and above | 36 / 28 | 1.1 [-2.7, 5.3] / 4.8 [3.3, 6.7] | 1.1 [-2.7, 5.3] / 4.8 [3.3, 6.7] | -11.0 [-12.2, -8.7] / 11.0 [8.7, 12.2] | 7.8 [2.1, 8.7] | 6.2 [2.5, 8.2] | 100.0 [100.0, 100.0] |
| all | 197 / 50 | 5.4 [2.8, 7.8] / 7.2 [5.7, 8.7] | 5.4 [2.8, 7.8] / 7.2 [5.7, 8.7] | -7.7 [-9.8, -5.8] / 10.2 [9.2, 11.4] | 2.2 [-0.3, 4.5] | 3.0 [1.0, 5.4] | 100.0 [100.0, 100.0] |

Slope of log |error in mL| on log true volume, forced carve: 0.53 [0.22, 0.85] (197 items, 0 with a zero error left out).  Scans: 50; sigma (median, mm) 4.1 [3.5, 4.4]; refusal share (refinement mode other than `refine`) 100.0 [100.0, 100.0]; gate on 100.0 [100.0, 100.0].

### V95 T0 G, recipe-v2 scenes: 184 items in 45 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 0 | | | | | | |
| 10 to 20 mL | 26 / 22 | 21.3 [9.0, 30.2] / 21.3 [12.3, 30.2] | 21.3 [9.0, 30.2] / 21.3 [12.3, 30.2] | 7.6 [-3.1, 14.8] / 13.8 [12.6, 20.2] | -9.1 [-10.9, -4.4] | -7.4 [-11.5, 1.1] | 100.0 [100.0, 100.0] |
| 20 to 80 mL | 130 / 43 | 12.4 [8.2, 15.3] / 12.4 [8.9, 15.3] | 12.4 [8.2, 15.3] / 12.4 [8.9, 15.3] | -2.3 [-4.3, 0.0] / 6.6 [5.7, 9.5] | -7.6 [-12.1, -4.5] | -5.7 [-8.9, -1.0] | 100.0 [100.0, 100.0] |
| 80 mL and above | 28 / 23 | 5.9 [2.1, 9.8] / 7.2 [4.3, 10.3] | 5.9 [2.1, 9.8] / 7.2 [4.3, 10.3] | -7.2 [-10.9, -4.4] / 7.9 [5.9, 10.9] | -0.2 [-4.3, 5.9] | 0.7 [-4.1, 5.1] | 100.0 [100.0, 100.0] |
| all | 184 / 45 | 11.3 [8.4, 13.6] / 12.1 [9.9, 14.1] | 11.3 [8.4, 13.6] / 12.1 [9.9, 14.1] | -2.8 [-4.9, -1.2] / 8.0 [6.2, 10.5] | -6.8 [-9.2, -3.9] | -4.1 [-7.2, -0.5] | 100.0 [100.0, 100.0] |

Slope of log |error in mL| on log true volume, forced carve: 0.58 [0.37, 0.79] (184 items, 0 with a zero error left out).  Scans: 45; sigma (median, mm) 4.2 [3.7, 5.2]; refusal share (refinement mode other than `refine`) 100.0 [100.0, 100.0]; gate on 100.0 [100.0, 100.0].

### V95 T0 G, all scenes: 381 items in 95 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 0 | | | | | | |
| 10 to 20 mL | 46 / 41 | 19.6 [11.4, 27.0] / 19.6 [13.1, 27.0] | 19.6 [11.4, 27.0] / 19.6 [13.1, 27.0] | 10.9 [0.2, 15.3] / 13.8 [12.6, 19.4] | -8.9 [-9.8, -4.3] | -5.8 [-11.3, 0.2] | 100.0 [100.0, 100.0] |
| 20 to 80 mL | 271 / 93 | 8.4 [6.5, 11.3] / 9.3 [8.1, 11.6] | 8.4 [6.5, 11.3] / 9.3 [8.1, 11.6] | -5.6 [-7.4, -4.2] / 8.4 [7.3, 10.0] | -3.0 [-5.7, 1.4] | -0.9 [-3.7, 1.8] | 100.0 [100.0, 100.0] |
| 80 mL and above | 64 / 51 | 2.7 [0.9, 6.3] / 5.6 [4.3, 7.7] | 2.7 [0.9, 6.3] / 5.6 [4.3, 7.7] | -9.6 [-11.2, -7.4] / 9.6 [7.7, 11.2] | 5.7 [0.1, 7.8] | 4.0 [0.7, 6.5] | 100.0 [100.0, 100.0] |
| all | 381 / 95 | 8.1 [6.2, 9.9] / 9.2 [8.1, 10.9] | 8.1 [6.2, 9.9] / 9.2 [8.1, 10.9] | -5.6 [-7.0, -4.3] / 9.6 [8.1, 10.8] | -1.9 [-4.7, 0.9] | 0.5 [-2.1, 2.2] | 100.0 [100.0, 100.0] |

Slope of log |error in mL| on log true volume, forced carve: 0.54 [0.35, 0.74] (381 items, 0 with a zero error left out).  Scans: 95; sigma (median, mm) 4.2 [3.7, 4.4]; refusal share (refinement mode other than `refine`) 100.0 [100.0, 100.0]; gate on 100.0 [100.0, 100.0].

### V95 T0 RF, recipe-v1 scenes: 197 items in 50 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 0 | | | | | | |
| 10 to 20 mL | 20 / 19 | 24.1 [8.1, 34.1] / 24.1 [10.2, 34.1] | 24.1 [10.2, 34.1] / 24.1 [11.2, 34.1] | 13.3 [2.3, 19.1] / 16.2 [7.1, 21.1] | -8.3 [-10.0, -4.0] | -7.9 [-15.5, -2.3] | 95.0 [84.2, 100.0] |
| 20 to 80 mL | 141 / 50 | 6.4 [4.2, 9.4] / 8.6 [7.0, 11.0] | 8.6 [6.2, 13.0] / 9.7 [7.5, 13.1] | -6.4 [-8.5, -4.0] / 8.6 [6.9, 10.1] | -2.0 [-7.5, 2.6] | -1.1 [-5.2, 2.3] | 90.8 [79.7, 100.0] |
| 80 mL and above | 36 / 28 | 0.5 [-2.2, 6.6] / 4.8 [3.1, 7.4] | 2.6 [-2.1, 7.7] / 5.5 [3.3, 7.9] | -9.6 [-11.6, -8.4] / 9.6 [8.4, 11.6] | 5.3 [-0.7, 8.7] | 4.1 [0.7, 7.9] | 94.4 [82.9, 100.0] |
| all | 197 / 50 | 6.4 [3.3, 8.6] / 8.1 [6.7, 10.1] | 8.1 [6.2, 11.4] / 9.1 [7.4, 11.7] | -6.6 [-8.4, -4.3] / 9.4 [8.1, 10.4] | -1.5 [-5.2, 2.2] | 0.3 [-2.9, 2.7] | 91.9 [81.9, 100.0] |

Slope of log |error in mL| on log true volume, forced carve: 0.38 [0.11, 0.62] (197 items, 0 with a zero error left out).  Scans: 50; sigma (median, mm) 4.2 [3.8, 4.7]; refusal share (refinement mode other than `refine`) 0.0 [0.0, 0.0]; gate on 94.0 [86.0, 100.0].

### V95 T2 G, recipe-v1 scenes: 197 items in 50 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 0 | | | | | | |
| 10 to 20 mL | 20 / 19 | 17.8 [0.9, 29.5] / 17.8 [6.6, 29.5] | 17.8 [0.9, 29.5] / 17.8 [6.6, 29.5] | 6.6 [-1.5, 18.3] / 12.0 [7.0, 19.4] | -3.5 [-9.4, 1.3] | -5.8 [-11.5, 3.3] | 100.0 [100.0, 100.0] |
| 20 to 80 mL | 141 / 50 | 2.7 [0.3, 5.3] / 6.4 [5.2, 7.9] | 2.7 [0.3, 5.3] / 6.4 [5.2, 7.9] | -9.9 [-11.3, -8.3] / 10.6 [9.7, 12.2] | 4.5 [2.7, 6.2] | 4.1 [2.3, 6.5] | 100.0 [100.0, 100.0] |
| 80 mL and above | 36 / 28 | -1.1 [-4.7, 0.3] / 4.7 [3.3, 6.0] | -1.1 [-4.7, 0.3] / 4.7 [3.3, 6.0] | -11.1 [-13.7, -8.6] / 11.1 [8.6, 13.7] | 7.2 [6.2, 8.8] | 6.4 [3.7, 8.9] | 100.0 [100.0, 100.0] |
| all | 197 / 50 | 1.3 [-0.1, 4.4] / 6.2 [5.3, 7.3] | 1.3 [-0.1, 4.4] / 6.2 [5.3, 7.3] | -9.7 [-10.9, -8.1] / 10.9 [9.9, 12.2] | 4.8 [3.2, 6.2] | 4.8 [3.3, 6.4] | 100.0 [100.0, 100.0] |

Slope of log |error in mL| on log true volume, forced carve: 0.33 [-0.02, 0.68] (197 items, 0 with a zero error left out).  Scans: 50; sigma (median, mm) 3.6 [3.3, 4.1]; refusal share (refinement mode other than `refine`) 100.0 [100.0, 100.0]; gate on 100.0 [100.0, 100.0].

### V95 T2 G, recipe-v2 scenes: 184 items in 45 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 0 | | | | | | |
| 10 to 20 mL | 26 / 22 | 14.8 [10.5, 23.4] / 14.8 [11.4, 23.4] | 14.8 [10.5, 23.4] / 14.8 [11.4, 23.4] | 6.1 [-3.3, 13.5] / 12.1 [9.2, 15.5] | -7.6 [-10.5, -4.9] | -2.7 [-10.1, 1.7] | 100.0 [100.0, 100.0] |
| 20 to 80 mL | 130 / 43 | 7.2 [2.1, 9.4] / 9.4 [8.2, 10.7] | 7.2 [2.1, 9.4] / 9.4 [8.2, 10.7] | -4.0 [-6.6, -1.2] / 7.3 [5.7, 8.8] | -2.9 [-6.1, 1.3] | -2.1 [-4.7, 0.3] | 100.0 [100.0, 100.0] |
| 80 mL and above | 28 / 23 | 1.0 [-3.5, 5.4] / 7.4 [3.8, 8.7] | 1.0 [-3.5, 5.4] / 7.4 [3.8, 8.7] | -7.3 [-10.7, -4.5] / 7.8 [4.8, 10.7] | 3.4 [-1.1, 5.8] | 0.4 [-3.6, 5.2] | 100.0 [100.0, 100.0] |
| all | 184 / 45 | 7.2 [2.7, 9.4] / 10.0 [8.7, 10.8] | 7.2 [2.7, 9.4] / 10.0 [8.7, 10.8] | -4.3 [-6.3, -2.2] / 8.4 [6.7, 9.6] | -2.9 [-5.4, 0.8] | -1.6 [-3.6, 0.1] | 100.0 [100.0, 100.0] |

Slope of log |error in mL| on log true volume, forced carve: 0.49 [0.28, 0.71] (184 items, 0 with a zero error left out).  Scans: 45; sigma (median, mm) 3.8 [3.6, 4.7]; refusal share (refinement mode other than `refine`) 100.0 [100.0, 100.0]; gate on 100.0 [100.0, 100.0].

### V95 T2 G, all scenes: 381 items in 95 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 0 | | | | | | |
| 10 to 20 mL | 46 / 41 | 15.2 [10.4, 22.3] / 15.6 [11.4, 22.3] | 15.2 [10.4, 22.3] / 15.6 [11.4, 22.3] | 6.6 [-0.0, 13.2] / 12.0 [9.4, 16.0] | -6.7 [-9.4, -3.5] | -3.6 [-9.1, 0.5] | 100.0 [100.0, 100.0] |
| 20 to 80 mL | 271 / 93 | 4.4 [1.5, 6.5] / 8.0 [6.8, 9.1] | 4.4 [1.5, 6.5] / 8.0 [6.8, 9.1] | -7.7 [-9.4, -6.2] / 9.4 [8.3, 10.4] | 1.7 [-0.1, 3.7] | 1.4 [-0.3, 3.0] | 100.0 [100.0, 100.0] |
| 80 mL and above | 64 / 51 | -0.8 [-3.3, 1.2] / 5.3 [4.0, 7.3] | -0.8 [-3.3, 1.2] / 5.3 [4.0, 7.3] | -9.6 [-11.8, -7.7] / 9.6 [7.8, 11.8] | 6.1 [3.9, 7.1] | 4.3 [1.9, 6.7] | 100.0 [100.0, 100.0] |
| all | 381 / 95 | 3.8 [1.3, 6.1] / 8.2 [7.3, 9.1] | 3.8 [1.3, 6.1] / 8.2 [7.3, 9.1] | -7.5 [-8.8, -5.9] / 9.7 [8.8, 10.8] | 1.7 [0.1, 3.4] | 1.5 [0.1, 3.0] | 100.0 [100.0, 100.0] |

Slope of log |error in mL| on log true volume, forced carve: 0.40 [0.19, 0.62] (381 items, 0 with a zero error left out).  Scans: 95; sigma (median, mm) 3.7 [3.5, 4.1]; refusal share (refinement mode other than `refine`) 100.0 [100.0, 100.0]; gate on 100.0 [100.0, 100.0].

### V95 T2 RF, recipe-v1 scenes: 197 items in 50 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 0 | | | | | | |
| 10 to 20 mL | 20 / 19 | 16.0 [6.7, 35.0] / 17.5 [7.3, 35.0] | 16.0 [6.7, 35.0] / 17.5 [7.3, 35.0] | 10.4 [-2.3, 22.0] / 15.1 [5.9, 22.0] | -6.0 [-9.6, -0.0] | -2.4 [-14.1, 3.0] | 100.0 [100.0, 100.0] |
| 20 to 80 mL | 141 / 50 | 3.0 [1.8, 6.1] / 5.7 [3.9, 7.4] | 3.0 [1.8, 6.1] / 5.7 [3.9, 7.4] | -8.5 [-9.8, -6.4] / 9.2 [8.4, 11.1] | 4.0 [1.0, 5.6] | 3.5 [1.5, 6.4] | 100.0 [100.0, 100.0] |
| 80 mL and above | 36 / 28 | -1.2 [-3.7, 0.9] / 5.1 [2.0, 6.2] | -1.2 [-3.7, 0.9] / 5.1 [2.0, 6.2] | -10.7 [-12.7, -9.0] / 10.7 [9.0, 12.7] | 7.2 [5.8, 8.1] | 5.5 [3.4, 9.3] | 100.0 [100.0, 100.0] |
| all | 197 / 50 | 3.0 [1.4, 5.1] / 6.0 [4.8, 7.2] | 3.0 [1.4, 5.1] / 6.0 [4.8, 7.2] | -8.4 [-9.3, -6.0] / 9.6 [9.0, 11.3] | 4.0 [1.6, 5.6] | 3.6 [2.2, 5.8] | 100.0 [100.0, 100.0] |

Slope of log |error in mL| on log true volume, forced carve: 0.41 [0.05, 0.80] (197 items, 0 with a zero error left out).  Scans: 50; sigma (median, mm) 3.9 [3.5, 4.1]; refusal share (refinement mode other than `refine`) 0.0 [0.0, 0.0]; gate on 100.0 [100.0, 100.0].


## D21 (rehearsal)

### D21 T0 G, recipe-v1 scenes: 66 items in 21 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 0 | | | | | | |
| 10 to 20 mL | 4 / 3 | 20.9 [-8.8, 50.2] / 26.5 [2.3, 50.2] | 20.9 [-8.8, 50.2] / 26.5 [2.3, 50.2] | 5.1 [-13.6, 24.6] / 17.7 [11.7, 24.6] | -9.7 [-25.5, 11.3] | -8.7 [-25.5, 11.3] | 100.0 [100.0, 100.0] |
| 20 to 80 mL | 45 / 20 | 10.3 [5.5, 17.3] / 13.0 [9.9, 17.3] | 10.3 [5.5, 17.3] / 13.0 [9.9, 17.3] | -5.5 [-9.6, 2.1] / 8.4 [5.5, 14.2] | -5.5 [-12.2, 5.8] | -4.7 [-11.1, 3.7] | 100.0 [100.0, 100.0] |
| 80 mL and above | 17 / 15 | 5.1 [-0.1, 9.2] / 5.1 [2.8, 9.2] | 5.1 [-0.1, 9.2] / 5.1 [2.8, 9.2] | -5.8 [-10.9, -4.4] / 8.0 [5.5, 12.9] | 2.0 [-3.6, 8.6] | 2.9 [-3.5, 8.9] | 100.0 [100.0, 100.0] |
| all | 66 / 21 | 9.3 [3.6, 13.8] / 10.3 [8.8, 16.2] | 9.3 [3.6, 13.8] / 10.3 [8.8, 16.2] | -5.8 [-8.4, -3.0] / 8.9 [5.9, 13.1] | -3.6 [-10.0, 4.4] | -1.4 [-6.9, 3.2] | 100.0 [100.0, 100.0] |

Slope of log |error in mL| on log true volume, forced carve: 0.27 [-0.10, 0.64] (66 items, 0 with a zero error left out).  Scans: 21; sigma (median, mm) 4.0 [3.5, 5.6]; refusal share (refinement mode other than `refine`) 100.0 [100.0, 100.0]; gate on 100.0 [100.0, 100.0].

### D21 T0 RF, recipe-v1 scenes: 66 items in 21 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 0 | | | | | | |
| 10 to 20 mL | 4 / 3 | 24.8 [-15.0, 45.8] / 29.6 [5.3, 45.8] | 24.8 [-15.0, 45.8] / 29.6 [5.3, 45.8] | 7.0 [-16.2, 21.3] / 18.5 [6.7, 21.3] | -10.6 [-24.5, 1.4] | -11.2 [-24.5, 1.4] | 100.0 [100.0, 100.0] |
| 20 to 80 mL | 45 / 20 | 13.4 [9.4, 24.6] / 13.6 [10.4, 24.6] | 13.4 [9.4, 24.6] / 13.6 [10.4, 24.6] | -0.9 [-8.2, 4.1] / 8.9 [6.6, 11.9] | -9.3 [-17.8, 2.4] | -4.7 [-17.4, 1.2] | 100.0 [100.0, 100.0] |
| 80 mL and above | 17 / 15 | 6.9 [5.3, 12.3] / 6.9 [5.6, 12.3] | 6.9 [5.3, 12.3] / 6.9 [5.6, 12.3] | -4.8 [-9.2, -1.7] / 7.5 [4.3, 10.9] | -2.8 [-10.3, 4.1] | 0.6 [-6.1, 4.6] | 100.0 [100.0, 100.0] |
| all | 66 / 21 | 11.4 [6.9, 20.5] / 12.5 [9.6, 20.5] | 11.4 [6.9, 20.5] / 12.5 [9.6, 20.5] | -2.1 [-7.5, 1.9] / 8.6 [6.7, 11.8] | -8.7 [-12.2, 1.2] | -3.9 [-12.7, 0.5] | 100.0 [100.0, 100.0] |

Slope of log |error in mL| on log true volume, forced carve: 0.24 [-0.21, 0.62] (66 items, 0 with a zero error left out).  Scans: 21; sigma (median, mm) 4.3 [3.4, 5.7]; refusal share (refinement mode other than `refine`) 0.0 [0.0, 0.0]; gate on 100.0 [100.0, 100.0].

### D21 T2 G, recipe-v1 scenes: 66 items in 21 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 0 | | | | | | |
| 10 to 20 mL | 4 / 3 | 14.0 [-10.5, 30.3] / 20.1 [1.9, 30.3] | 14.0 [-10.5, 30.3] / 20.1 [1.9, 30.3] | -1.3 [-13.0, 11.5] / 12.8 [11.5, 13.0] | -7.3 [-18.8, 11.1] | -7.3 [-18.8, 11.1] | 100.0 [100.0, 100.0] |
| 20 to 80 mL | 45 / 20 | 3.4 [-3.0, 9.6] / 9.6 [6.7, 12.8] | 3.4 [-3.0, 9.6] / 9.6 [6.7, 12.8] | -8.2 [-14.6, -3.2] / 11.3 [7.7, 16.2] | 2.8 [-4.9, 8.2] | 1.7 [-3.2, 7.0] | 100.0 [100.0, 100.0] |
| 80 mL and above | 17 / 15 | 3.5 [-2.6, 7.4] / 6.2 [3.7, 7.5] | 3.5 [-2.6, 7.4] / 6.2 [3.7, 7.5] | -8.2 [-13.2, -6.5] / 9.0 [7.3, 13.2] | 6.7 [0.0, 10.5] | 2.8 [0.1, 7.6] | 100.0 [100.0, 100.0] |
| all | 66 / 21 | 3.5 [-1.2, 7.6] / 7.7 [5.9, 10.1] | 3.5 [-1.2, 7.6] / 7.7 [5.9, 10.1] | -8.2 [-12.8, -6.8] / 11.2 [8.1, 14.7] | 2.5 [-2.6, 8.1] | 3.5 [-0.3, 7.1] | 100.0 [100.0, 100.0] |

Slope of log |error in mL| on log true volume, forced carve: 0.56 [0.16, 0.93] (66 items, 0 with a zero error left out).  Scans: 21; sigma (median, mm) 3.7 [3.5, 4.4]; refusal share (refinement mode other than `refine`) 100.0 [100.0, 100.0]; gate on 100.0 [100.0, 100.0].

### D21 T2 RF, recipe-v1 scenes: 66 items in 21 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 0 | | | | | | |
| 10 to 20 mL | 4 / 3 | 17.1 [-16.3, 31.7] / 23.5 [3.4, 31.7] | 17.1 [-16.3, 31.7] / 23.5 [3.4, 31.7] | -0.1 [-16.6, 9.8] / 9.9 [9.3, 16.6] | -10.0 [-21.8, 5.9] | -13.6 [-21.8, 5.9] | 100.0 [100.0, 100.0] |
| 20 to 80 mL | 45 / 20 | 6.9 [1.8, 13.4] / 9.9 [6.3, 14.6] | 6.9 [1.8, 13.4] / 9.9 [6.3, 14.6] | -5.7 [-11.1, 0.7] / 10.6 [5.7, 15.3] | 2.2 [-6.9, 7.1] | 0.7 [-6.6, 7.4] | 100.0 [100.0, 100.0] |
| 80 mL and above | 17 / 15 | 5.5 [-1.3, 8.8] / 5.6 [4.8, 9.8] | 5.5 [-1.3, 8.8] / 5.6 [4.8, 9.8] | -7.3 [-11.4, -3.6] / 7.3 [4.7, 11.4] | 2.6 [-4.5, 6.7] | 1.6 [-3.7, 5.8] | 100.0 [100.0, 100.0] |
| all | 66 / 21 | 5.5 [1.8, 10.0] / 8.7 [5.6, 11.1] | 5.5 [1.8, 10.0] / 8.7 [5.6, 11.1] | -6.2 [-10.9, -4.0] / 9.3 [5.7, 12.9] | 1.4 [-6.3, 6.0] | 0.6 [-3.9, 5.5] | 100.0 [100.0, 100.0] |

Slope of log |error in mL| on log true volume, forced carve: 0.43 [0.07, 0.78] (66 items, 0 with a zero error left out).  Scans: 21; sigma (median, mm) 3.8 [3.5, 4.8]; refusal share (refinement mode other than `refine`) 0.0 [0.0, 0.0]; gate on 100.0 [100.0, 100.0].

## RF minus C0 and G minus C0, signed error of forced carve (items both conditions hold: the C0 subset), median of the per-item differences [CI], points

| set | capture | scenes | condition | below 10 mL | 10 to 20 mL | 20 to 80 mL | 80 mL and above | all |
|---|---|---|---|---|---|---|---|---|
| S285 | T0 | recipe-v1 scenes | RF - C0 (stock law) | 1.8 [-2.9, 3.7] (n 13) | -1.6 [-21.0, 0.3] (n 12) | -2.5 [-4.1, 1.4] (n 6) | -0.8 [-8.7, -0.2] (n 7) | -0.2 [-3.4, 1.4] (n 38) |
| S285 | T0 | recipe-v1 scenes | G - C0 (stock law) | -6.1 [-17.6, 4.2] (n 13) | -7.2 [-22.5, -4.8] (n 12) | -5.7 [-12.7, -0.4] (n 6) | -3.5 [-11.5, -2.8] (n 7) | -5.6 [-10.2, -2.8] (n 38) |
| S285 | T0 | recipe-v2 scenes | G - C0 (recipe-v2 law) | 6.3 [-7.2, 8.9] (n 7) | -0.7 [-3.5, 3.3] (n 13) | -1.6 [-2.9, 1.3] (n 4) | -2.4 [-5.7, -1.4] (n 6) | -1.1 [-3.5, 2.6] (n 30) |
| S285 | T0 | all scenes | G - C0 (stock law on v1, recipe-v2 law on v2) | -4.9 [-9.8, 6.3] (n 20) | -2.5 [-6.9, 0.6] (n 25) | -3.4 [-12.7, -1.0] (n 10) | -3.4 [-5.6, -1.4] (n 13) | -3.3 [-5.4, -0.7] (n 68) |
| S285 | T2 | recipe-v1 scenes | RF - C0 (stock law) | 2.3 [1.7, 6.1] (n 13) | 0.3 [-18.2, 1.2] (n 12) | -8.4 [-17.2, 0.0] (n 6) | -1.4 [-12.0, 1.5] (n 7) | 0.1 [-8.0, 1.2] (n 38) |
| S285 | T2 | recipe-v1 scenes | G - C0 (stock law) | -7.5 [-15.4, -5.4] (n 13) | -6.2 [-21.2, 9.9] (n 12) | -11.4 [-21.0, -4.4] (n 6) | -5.0 [-14.5, -0.5] (n 7) | -7.2 [-14.5, -1.8] (n 38) |
| S285 | T2 | recipe-v2 scenes | G - C0 (recipe-v2 law) | -5.5 [-13.4, 5.4] (n 7) | -2.8 [-8.4, -0.1] (n 13) | -4.5 [-6.2, 0.7] (n 4) | -1.4 [-2.0, -0.2] (n 6) | -2.0 [-6.8, -0.2] (n 30) |
| S285 | T2 | all scenes | G - C0 (stock law on v1, recipe-v2 law on v2) | -7.0 [-13.4, -4.5] (n 20) | -5.5 [-9.6, 7.8] (n 25) | -6.5 [-21.0, -4.2] (n 10) | -1.8 [-14.2, -0.4] (n 13) | -5.5 [-8.4, -1.5] (n 68) |

## C0 cells from MAIN's rows (sizepolicy items csv), per capture and recipe stratum

Source: `ACD_items.csv` (sha256 9f4c3b0e149e07a5499b4d1ed0305f0155558204c7a3880163064c25621afd10), read only, no row of it is copied; celltags A_T0_ip = S285 T0, A_T2_ip = S285 T2, D_T0_ip = D21 T0, D_T2_ip = D21 T2, C_T2_ip = V95 T2; ignored: A_T2_v3b (another sensor), C_R2_ip and C_R3_ip (repeat captures), every other celltag.  Columns read: celltag, set, capture, sensor, scene, item_id, scored, n_gt, true_vol_ml, dual_v_stock, dual_v_carve, dual_v_plane, dual_path_plane; raw volume columns dual_v_stock, dual_v_carve, dual_v_plane (no floor at 1 mL, no imputation), path column dual_path_plane, truth true_vol_ml.  The recipe stratum is our record (pre/scenes_sz.tsv; for D21 the sidecars): the recipe column of the file is empty.  Rows in the file 4880, of other celltags 1950, not eligible 0, duplicate keys 0, celltag mismatches 0, bad rows 0, without a stratum 0; largest |geom_vol_ml - dual_v_stock| 0 mL over 2930 rows.  Cells per set: S285_T0: 1209 items in 285 scenes; S285_T2: 1208 items in 285 scenes; D21_T0: 66 items in 21 scenes; D21_T2: 66 items in 21 scenes; V95_T2: 381 items in 95 scenes.

### S285 T0 C0 (stock law) [MAIN rows], recipe-v1 scenes: 600 items in 142 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 143 / 82 | 45.5 [30.7, 62.5] / 47.9 [34.6, 65.9] | 47.9 [35.6, 66.8] / 50.0 [37.2, 69.3] | 39.0 [24.5, 60.7] / 47.0 [27.7, 61.9] | -6.9 [-10.3, -3.1] | -3.0 [-12.2, 3.8] | 69.9 [58.5, 80.8] |
| 10 to 20 mL | 188 / 98 | 29.7 [24.9, 36.8] / 31.1 [25.8, 37.4] | 37.0 [31.7, 41.0] / 37.1 [32.4, 41.0] | 17.7 [14.7, 22.4] / 19.7 [16.2, 22.8] | -16.4 [-19.4, -13.7] | -17.3 [-20.1, -14.5] | 69.1 [58.3, 78.7] |
| 20 to 80 mL | 178 / 106 | 13.5 [11.3, 19.6] / 15.7 [12.8, 20.7] | 24.1 [20.9, 26.8] / 24.6 [21.6, 26.9] | 2.5 [1.2, 5.7] / 7.8 [6.7, 9.8] | -15.5 [-18.3, -13.1] | -16.7 [-19.0, -13.8] | 68.0 [57.9, 78.0] |
| 80 mL and above | 91 / 76 | 8.2 [6.4, 10.2] / 9.6 [7.9, 11.8] | 10.3 [8.3, 14.4] / 10.3 [8.3, 14.4] | -5.4 [-6.9, -2.9] / 7.5 [6.6, 9.5] | -5.8 [-9.6, -1.2] | -2.8 [-6.9, 0.7] | 78.0 [68.5, 87.1] |
| all | 600 / 142 | 21.2 [18.2, 24.5] / 22.1 [19.9, 25.4] | 26.9 [24.3, 30.1] / 27.6 [25.2, 30.7] | 10.2 [7.3, 12.6] / 13.7 [11.9, 15.3] | -12.5 [-14.3, -10.9] | -13.9 [-16.4, -12.1] | 70.3 [61.7, 77.9] |

Slope of log |error in mL| on log true volume, forced carve: 0.50 [0.41, 0.59] (600 items, 0 with a zero error left out).

### S285 T0 C0 (recipe-v2 law) [MAIN rows], recipe-v2 scenes: 609 items in 143 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 167 / 91 | 41.1 [33.8, 51.8] / 41.5 [34.7, 52.0] | 44.0 [34.4, 51.8] / 44.1 [34.8, 52.0] | 26.2 [22.5, 36.2] / 32.5 [26.5, 42.8] | -12.7 [-17.4, -7.6] | -11.6 [-16.2, -4.5] | 96.4 [91.6, 100.0] |
| 10 to 20 mL | 148 / 86 | 40.6 [34.7, 45.3] / 40.6 [34.7, 45.3] | 41.7 [35.1, 46.9] / 41.7 [35.1, 46.9] | 22.2 [18.4, 30.4] / 23.7 [19.7, 30.5] | -17.5 [-19.3, -12.6] | -18.0 [-20.9, -12.6] | 93.9 [87.8, 98.2] |
| 20 to 80 mL | 202 / 112 | 22.9 [19.3, 27.7] / 22.9 [19.5, 27.7] | 25.8 [20.4, 32.1] / 25.8 [20.4, 32.1] | 9.2 [6.9, 12.1] / 11.1 [9.2, 14.0] | -14.1 [-15.9, -13.1] | -14.6 [-19.6, -10.6] | 92.6 [86.1, 97.9] |
| 80 mL and above | 92 / 77 | 6.9 [5.0, 12.1] / 8.6 [6.4, 12.2] | 9.4 [6.1, 14.0] / 9.8 [6.7, 14.2] | -3.7 [-6.6, -1.9] / 8.7 [7.2, 10.2] | -4.7 [-8.3, -0.9] | -1.1 [-5.8, 2.4] | 93.5 [87.1, 98.9] |
| all | 609 / 143 | 28.0 [24.1, 32.4] / 28.8 [25.3, 32.7] | 31.0 [25.7, 33.6] / 31.1 [26.6, 33.8] | 13.0 [9.7, 16.9] / 17.6 [14.8, 19.8] | -13.4 [-14.7, -11.6] | -13.5 [-15.4, -9.9] | 94.1 [89.4, 97.9] |

Slope of log |error in mL| on log true volume, forced carve: 0.52 [0.43, 0.61] (609 items, 0 with a zero error left out).

### S285 T0 C0 (stock law on v1, recipe-v2 law on v2) [MAIN rows], all scenes: 1209 items in 285 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 310 / 173 | 41.3 [34.8, 51.6] / 44.5 [36.1, 53.9] | 44.7 [36.7, 52.4] / 45.4 [39.1, 56.3] | 30.4 [24.3, 44.2] / 37.2 [28.6, 48.6] | -9.8 [-12.1, -6.6] | -8.2 [-13.5, -3.6] | 84.2 [77.9, 90.2] |
| 10 to 20 mL | 336 / 184 | 35.1 [31.1, 38.8] / 35.9 [32.5, 39.2] | 38.4 [35.4, 42.4] / 38.7 [35.7, 42.7] | 20.0 [17.4, 22.7] / 21.5 [19.3, 23.8] | -17.3 [-18.9, -14.2] | -17.2 [-19.9, -14.8] | 80.1 [73.7, 86.0] |
| 20 to 80 mL | 380 / 218 | 19.3 [16.5, 22.7] / 19.6 [17.1, 22.9] | 24.8 [22.1, 27.1] / 24.9 [22.2, 27.3] | 6.4 [3.2, 8.3] / 9.3 [8.2, 11.0] | -14.7 [-16.0, -13.4] | -15.5 [-17.4, -13.1] | 81.1 [74.9, 86.6] |
| 80 mL and above | 183 / 153 | 7.6 [6.4, 10.1] / 9.3 [7.6, 10.8] | 10.1 [8.2, 12.8] / 10.1 [8.3, 12.9] | -4.6 [-5.9, -2.9] / 8.1 [6.9, 9.3] | -5.5 [-7.6, -2.8] | -2.0 [-5.3, 0.5] | 85.8 [79.6, 91.3] |
| all | 1209 / 285 | 24.2 [21.9, 26.8] / 25.4 [23.0, 27.7] | 28.2 [25.8, 31.1] / 28.9 [26.6, 31.8] | 11.2 [9.6, 13.5] / 15.2 [13.7, 17.0] | -13.1 [-14.1, -11.6] | -13.7 [-15.8, -11.9] | 82.3 [77.2, 86.9] |

Slope of log |error in mL| on log true volume, forced carve: 0.51 [0.45, 0.57] (1209 items, 0 with a zero error left out).

### S285 T2 C0 (stock law) [MAIN rows], recipe-v1 scenes: 599 items in 142 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 142 / 82 | 37.1 [26.9, 50.1] / 40.7 [32.0, 56.7] | 39.7 [32.0, 55.5] / 43.7 [33.4, 58.3] | 31.5 [22.8, 56.3] / 44.2 [28.3, 59.2] | -3.6 [-8.1, -1.6] | 0.5 [-11.2, 7.0] | 52.1 [40.1, 63.6] |
| 10 to 20 mL | 188 / 98 | 21.4 [16.0, 27.3] / 24.1 [19.2, 28.4] | 32.5 [29.4, 38.9] / 33.9 [29.7, 40.8] | 13.2 [9.5, 17.3] / 16.7 [14.8, 19.8] | -16.9 [-19.5, -12.6] | -17.3 [-21.7, -12.8] | 54.8 [44.1, 66.0] |
| 20 to 80 mL | 178 / 106 | 9.3 [4.2, 14.0] / 12.3 [10.1, 17.0] | 22.4 [19.2, 26.0] / 22.5 [19.5, 26.6] | -0.4 [-2.2, 2.4] / 8.2 [6.8, 9.8] | -14.8 [-17.1, -13.2] | -14.3 [-18.4, -11.0] | 55.1 [44.3, 66.1] |
| 80 mL and above | 91 / 76 | 5.8 [3.5, 7.9] / 8.9 [7.6, 10.6] | 10.7 [8.1, 12.9] / 10.7 [8.2, 12.9] | -6.4 [-8.6, -4.4] / 8.2 [6.7, 10.0] | -4.6 [-7.9, -1.8] | -2.5 [-5.1, 1.0] | 69.2 [58.4, 79.8] |
| all | 599 / 142 | 14.8 [11.3, 17.2] / 17.2 [15.5, 20.4] | 25.7 [21.8, 29.4] / 26.9 [23.9, 30.0] | 6.1 [3.7, 8.8] / 12.9 [11.5, 14.9] | -11.0 [-13.7, -9.0] | -14.0 [-16.7, -11.2] | 56.4 [47.9, 64.9] |

Slope of log |error in mL| on log true volume, forced carve: 0.54 [0.44, 0.63] (599 items, 0 with a zero error left out).

### S285 T2 C0 (recipe-v2 law) [MAIN rows], recipe-v2 scenes: 609 items in 143 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 167 / 91 | 35.8 [28.2, 48.0] / 39.2 [31.1, 50.2] | 36.7 [29.4, 48.0] / 39.8 [32.1, 50.2] | 28.4 [23.0, 36.8] / 33.8 [28.1, 41.1] | -0.2 [-5.1, 2.4] | -6.0 [-12.8, 0.1] | 95.2 [89.7, 99.4] |
| 10 to 20 mL | 148 / 86 | 30.6 [22.4, 36.5] / 31.0 [25.0, 37.2] | 31.0 [24.4, 37.3] / 31.5 [25.4, 37.3] | 19.4 [15.8, 24.9] / 20.2 [17.0, 25.4] | -9.7 [-11.9, -6.0] | -11.3 [-16.3, -5.2] | 96.6 [92.4, 99.4] |
| 20 to 80 mL | 202 / 112 | 17.7 [13.9, 22.5] / 17.9 [14.1, 22.5] | 20.9 [14.3, 26.4] / 20.9 [14.7, 26.4] | 6.7 [4.6, 9.3] / 10.2 [8.2, 13.4] | -9.8 [-11.8, -7.7] | -10.7 [-15.4, -5.7] | 94.1 [89.3, 98.1] |
| 80 mL and above | 92 / 77 | 2.6 [0.4, 5.3] / 6.4 [4.6, 8.6] | 3.0 [1.6, 6.1] / 6.4 [4.4, 8.6] | -5.8 [-8.3, -4.1] / 8.5 [6.9, 10.1] | 2.0 [-1.5, 4.2] | 2.1 [-0.8, 4.8] | 93.5 [86.7, 98.9] |
| all | 609 / 143 | 20.7 [16.4, 24.0] / 22.0 [18.9, 25.6] | 21.6 [17.9, 26.0] / 22.6 [20.1, 26.9] | 11.1 [7.5, 14.7] / 15.7 [14.7, 18.0] | -6.0 [-8.5, -4.8] | -7.0 [-10.6, -4.5] | 94.9 [90.7, 98.4] |

Slope of log |error in mL| on log true volume, forced carve: 0.46 [0.38, 0.55] (609 items, 0 with a zero error left out).

### S285 T2 C0 (stock law on v1, recipe-v2 law on v2) [MAIN rows], all scenes: 1208 items in 285 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 309 / 173 | 36.5 [29.9, 45.7] / 39.8 [33.8, 48.9] | 38.8 [32.6, 47.2] / 40.5 [34.3, 50.2] | 29.5 [23.9, 37.8] / 34.4 [29.6, 44.8] | -2.7 [-5.1, -0.1] | -6.1 [-10.9, -0.4] | 75.4 [68.1, 82.2] |
| 10 to 20 mL | 336 / 184 | 24.8 [19.7, 29.4] / 26.7 [23.1, 30.3] | 31.4 [28.7, 36.6] / 32.9 [29.3, 37.2] | 16.2 [14.6, 18.8] / 18.5 [16.4, 20.5] | -12.6 [-15.3, -10.2] | -14.4 [-17.9, -10.9] | 73.2 [65.6, 80.1] |
| 20 to 80 mL | 380 / 218 | 13.7 [11.1, 16.8] / 15.0 [13.2, 17.9] | 21.6 [19.0, 25.0] / 21.6 [19.1, 25.6] | 3.7 [1.0, 5.7] / 9.0 [7.8, 10.5] | -12.0 [-14.3, -10.2] | -12.6 [-15.7, -10.1] | 75.8 [69.4, 82.0] |
| 80 mL and above | 183 / 153 | 4.4 [2.3, 6.0] / 8.0 [6.5, 9.2] | 7.5 [5.7, 10.2] / 8.2 [7.0, 10.4] | -6.3 [-7.6, -5.0] / 8.4 [7.4, 9.6] | -1.8 [-4.1, 1.2] | 0.2 [-2.2, 2.0] | 81.4 [74.7, 87.8] |
| all | 1208 / 285 | 16.8 [14.9, 19.7] / 19.6 [17.2, 22.0] | 23.9 [21.2, 26.6] / 25.2 [22.4, 27.7] | 8.3 [6.3, 10.1] / 14.7 [13.6, 15.6] | -8.7 [-10.1, -6.9] | -10.5 [-12.6, -8.0] | 75.8 [70.4, 81.0] |

Slope of log |error in mL| on log true volume, forced carve: 0.50 [0.44, 0.57] (1208 items, 0 with a zero error left out).

### D21 T0 C0 (stock law) [MAIN rows], recipe-v1 scenes: 66 items in 21 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 0 | | | | | | |
| 10 to 20 mL | 4 / 3 | 45.9 [5.2, 137.8] / 45.9 [5.2, 137.8] | 45.9 [5.2, 137.8] / 45.9 [5.2, 137.8] | 22.5 [-7.3, 96.2] / 22.5 [7.3, 96.2] | -23.3 [-41.5, 2.1] | -23.3 [-41.5, 2.1] | 100.0 [100.0, 100.0] |
| 20 to 80 mL | 45 / 20 | 12.6 [1.5, 18.8] / 14.0 [11.5, 21.5] | 18.8 [14.0, 24.7] / 18.8 [14.0, 24.7] | -4.5 [-9.6, 1.5] / 9.4 [6.4, 14.0] | -12.0 [-18.3, -5.4] | -9.4 [-16.9, -2.6] | 64.4 [40.4, 86.4] |
| 80 mL and above | 17 / 15 | 6.1 [-0.1, 12.0] / 8.6 [6.1, 18.9] | 8.6 [4.3, 28.0] / 10.0 [6.1, 28.0] | -6.3 [-10.5, -2.4] / 8.6 [4.9, 12.0] | -3.7 [-18.7, 4.5] | -1.5 [-20.7, 4.6] | 82.4 [60.0, 100.0] |
| all | 66 / 21 | 10.6 [5.4, 17.2] / 13.6 [9.6, 19.2] | 18.7 [12.6, 24.7] / 18.8 [13.0, 24.7] | -4.7 [-7.9, -0.6] / 9.4 [7.1, 14.0] | -10.6 [-17.8, -4.7] | -9.4 [-16.3, -2.9] | 71.2 [52.2, 90.9] |

Slope of log |error in mL| on log true volume, forced carve: 0.09 [-0.46, 0.54] (66 items, 0 with a zero error left out).

### D21 T2 C0 (stock law) [MAIN rows], recipe-v1 scenes: 66 items in 21 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 0 | | | | | | |
| 10 to 20 mL | 4 / 3 | 17.7 [-4.0, 33.1] / 17.7 [4.0, 33.1] | 17.7 [4.3, 33.1] / 17.7 [4.3, 33.1] | 3.6 [-8.2, 13.0] / 9.7 [4.0, 13.0] | -9.9 [-20.1, 3.6] | -8.0 [-20.1, 3.6] | 75.0 [0.0, 100.0] |
| 20 to 80 mL | 45 / 20 | 0.5 [-3.9, 10.4] / 12.2 [6.5, 19.5] | 22.1 [11.0, 29.2] / 22.1 [11.7, 29.2] | -7.2 [-14.2, -1.2] / 13.3 [7.0, 15.7] | -16.8 [-21.2, 5.3] | -8.8 [-20.9, 2.4] | 46.7 [23.1, 70.7] |
| 80 mL and above | 17 / 15 | 2.0 [-7.3, 18.0] / 9.7 [4.9, 18.0] | 8.7 [3.2, 21.7] / 9.1 [4.9, 21.7] | -8.5 [-12.9, -7.7] / 8.5 [7.7, 12.9] | 1.7 [-17.4, 7.3] | -0.6 [-13.1, 6.1] | 70.6 [46.7, 89.5] |
| all | 66 / 21 | 2.0 [-4.0, 8.6] / 11.3 [6.8, 16.2] | 18.8 [8.7, 27.3] / 19.0 [11.3, 27.3] | -8.1 [-11.8, -4.0] / 11.1 [8.1, 14.2] | -11.0 [-20.1, 3.8] | -8.0 [-18.4, 2.3] | 54.5 [32.4, 76.6] |

Slope of log |error in mL| on log true volume, forced carve: 0.34 [-0.05, 0.69] (66 items, 0 with a zero error left out).

### V95 T2 C0 (stock law) [MAIN rows], recipe-v1 scenes: 197 items in 50 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 0 | | | | | | |
| 10 to 20 mL | 20 / 19 | 15.7 [5.2, 33.4] / 19.2 [7.5, 37.7] | 17.6 [8.4, 37.9] / 21.9 [14.3, 38.0] | 6.7 [-2.5, 20.4] / 17.6 [5.9, 21.6] | -7.8 [-14.0, -1.7] | -4.3 [-18.8, 2.1] | 70.0 [47.6, 89.5] |
| 20 to 80 mL | 141 / 50 | 0.2 [-3.3, 3.4] / 8.5 [7.0, 11.1] | 7.8 [5.1, 13.6] / 10.1 [7.0, 13.6] | -8.8 [-10.8, -7.4] / 10.1 [8.7, 12.4] | -0.8 [-4.0, 2.5] | -0.0 [-3.8, 3.6] | 67.4 [52.3, 81.1] |
| 80 mL and above | 36 / 28 | -3.7 [-7.0, -0.4] / 7.1 [4.9, 9.4] | 4.5 [0.2, 9.1] / 6.8 [3.7, 9.1] | -11.0 [-12.1, -9.2] / 11.0 [9.2, 12.1] | 5.3 [-0.4, 7.3] | 4.2 [1.3, 7.8] | 63.9 [43.6, 81.6] |
| all | 197 / 50 | 0.2 [-3.2, 3.0] / 8.5 [7.4, 10.5] | 7.5 [5.4, 12.8] / 9.8 [7.3, 13.2] | -8.7 [-10.4, -7.4] / 10.6 [9.3, 11.8] | -0.4 [-3.2, 2.3] | 0.8 [-2.5, 3.6] | 67.0 [53.0, 80.3] |

Slope of log |error in mL| on log true volume, forced carve: 0.56 [0.29, 0.81] (197 items, 0 with a zero error left out).

### V95 T2 C0 (recipe-v2 law) [MAIN rows], recipe-v2 scenes: 184 items in 45 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 0 | | | | | | |
| 10 to 20 mL | 26 / 22 | 18.5 [7.7, 31.8] / 19.1 [13.5, 32.6] | 19.5 [12.7, 36.0] / 25.1 [16.7, 36.5] | 8.4 [0.1, 17.4] / 15.2 [9.1, 20.5] | -10.4 [-12.4, -0.6] | -10.0 [-21.4, 0.5] | 76.9 [53.8, 96.0] |
| 20 to 80 mL | 130 / 43 | 3.6 [-0.6, 9.5] / 9.4 [6.5, 11.2] | 8.9 [3.5, 11.4] / 10.5 [7.6, 11.5] | -3.7 [-5.7, -0.4] / 7.1 [4.9, 9.3] | -1.8 [-6.7, 1.5] | -3.3 [-6.0, 0.4] | 84.6 [71.8, 95.1] |
| 80 mL and above | 28 / 23 | 1.3 [-4.3, 6.2] / 6.8 [4.2, 8.3] | 3.0 [-4.2, 7.1] / 7.3 [4.2, 8.7] | -6.6 [-9.9, -4.3] / 7.5 [4.9, 10.0] | 1.9 [-1.8, 4.1] | 0.2 [-3.5, 3.5] | 96.4 [88.5, 100.0] |
| all | 184 / 45 | 4.1 [0.5, 8.8] / 9.8 [7.4, 11.5] | 8.3 [3.8, 11.1] / 10.8 [8.4, 12.7] | -3.7 [-5.2, -2.2] / 7.9 [6.0, 10.0] | -1.6 [-5.9, 1.1] | -3.0 [-5.4, 0.2] | 85.3 [73.7, 95.4] |

Slope of log |error in mL| on log true volume, forced carve: 0.59 [0.29, 0.88] (184 items, 0 with a zero error left out).

### V95 T2 C0 (stock law on v1, recipe-v2 law on v2) [MAIN rows], all scenes: 381 items in 95 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 0 | | | | | | |
| 10 to 20 mL | 46 / 41 | 18.3 [7.7, 25.6] / 19.1 [13.5, 30.0] | 19.1 [13.2, 34.0] / 24.8 [17.4, 36.5] | 7.6 [0.1, 15.9] / 15.5 [9.0, 20.4] | -8.8 [-11.8, -4.2] | -9.4 [-19.1, 0.6] | 73.9 [58.0, 88.4] |
| 20 to 80 mL | 271 / 93 | 2.3 [-0.9, 4.2] / 9.2 [7.4, 11.0] | 7.8 [5.7, 11.4] / 10.5 [7.9, 11.9] | -7.1 [-8.3, -5.2] / 8.8 [7.8, 10.5] | -1.4 [-4.1, 1.5] | -1.7 [-3.4, 1.3] | 75.6 [65.9, 84.3] |
| 80 mL and above | 64 / 51 | -2.4 [-4.9, 1.1] / 7.1 [5.7, 8.1] | 3.8 [0.1, 7.1] / 7.0 [5.4, 8.1] | -9.8 [-11.1, -7.3] / 9.9 [7.6, 11.1] | 3.7 [0.2, 5.4] | 2.9 [0.5, 4.8] | 78.1 [66.1, 89.7] |
| all | 381 / 95 | 2.4 [-0.6, 4.1] / 9.2 [7.7, 10.5] | 7.8 [5.8, 10.8] / 10.5 [8.1, 11.9] | -6.7 [-7.9, -5.0] / 9.4 [8.3, 10.6] | -0.8 [-3.2, 1.1] | -1.0 [-2.7, 1.4] | 75.9 [66.2, 84.6] |

Slope of log |error in mL| on log true volume, forced carve: 0.57 [0.37, 0.76] (381 items, 0 with a zero error left out).

## RF minus C0 and G minus C0 on the items both hold (C0 from MAIN's rows), forced carve, points of percent

Per item: the signed error (or the APE) of forced carve under the condition minus the same under C0 (the scan's own poses); `median of differences` is the median of those per-item differences, `difference of medians` the median under the condition minus the median under C0 on the same items; intervals are scene-clustered (2000 resamples, seed 0); descriptive, no word.  C0 is the stock law on the v1 scenes and the recipe-v2 law on the v2 scenes.

| set | capture | scenes | contrast | statistic | below 10 mL | 10 to 20 mL | 20 to 80 mL | 80 mL and above | all |
|---|---|---|---|---|---|---|---|---|---|
| S285 | T0 | recipe-v1 scenes | RF - C0 (stock law) | signed error: median of differences | -0.6 [-1.7, 1.4] (n 143) | -0.4 [-1.6, 0.3] (n 188) | -0.0 [-0.7, 0.4] (n 178) | -0.4 [-1.0, -0.0] (n 91) | -0.3 [-0.9, 0.1] (n 600) |
| S285 | T0 | recipe-v1 scenes | RF - C0 (stock law) | signed error: difference of medians | -4.0 [-13.8, 6.6] (n 143) | -2.2 [-5.2, 2.0] (n 188) | -1.6 [-4.5, 0.9] (n 178) | -1.6 [-4.8, 0.4] (n 91) | -1.0 [-3.2, 0.8] (n 600) |
| S285 | T0 | recipe-v1 scenes | RF - C0 (stock law) | APE: median of differences | -0.6 [-1.9, 1.4] (n 143) | -0.6 [-2.0, 0.2] (n 188) | -0.0 [-0.7, 0.4] (n 178) | -0.4 [-1.2, 0.1] (n 91) | -0.4 [-1.0, 0.1] (n 600) |
| S285 | T0 | recipe-v1 scenes | RF - C0 (stock law) | APE: difference of medians | -4.3 [-14.5, 6.0] (n 143) | -2.3 [-5.5, 1.3] (n 188) | -2.1 [-4.5, 0.7] (n 178) | -1.6 [-4.8, 0.4] (n 91) | -1.3 [-4.0, 0.2] (n 600) |
| S285 | T0 | recipe-v1 scenes | G - C0 (stock law) | signed error: median of differences | -12.0 [-16.2, -5.9] (n 143) | -6.2 [-8.2, -4.4] (n 188) | -4.7 [-5.9, -2.9] (n 178) | -2.9 [-4.8, -2.2] (n 91) | -5.4 [-6.6, -4.3] (n 600) |
| S285 | T0 | recipe-v1 scenes | G - C0 (stock law) | signed error: difference of medians | -6.7 [-17.5, 1.9] (n 143) | -8.7 [-11.5, -4.1] (n 188) | -6.8 [-8.9, -3.5] (n 178) | -4.5 [-7.4, -2.5] (n 91) | -5.5 [-7.8, -3.6] (n 600) |
| S285 | T0 | recipe-v1 scenes | G - C0 (stock law) | APE: median of differences | -11.2 [-15.7, -5.7] (n 143) | -6.2 [-8.2, -4.4] (n 188) | -4.4 [-5.6, -2.1] (n 178) | -2.5 [-4.1, -1.6] (n 91) | -5.0 [-6.2, -3.9] (n 600) |
| S285 | T0 | recipe-v1 scenes | G - C0 (stock law) | APE: difference of medians | -8.7 [-18.9, -0.0] (n 143) | -8.2 [-11.5, -4.6] (n 188) | -6.9 [-8.6, -3.3] (n 178) | -4.0 [-7.2, -2.1] (n 91) | -5.7 [-8.0, -3.9] (n 600) |
| S285 | T0 | recipe-v2 scenes | G - C0 (recipe-v2 law) | signed error: median of differences | -2.0 [-3.6, -0.7] (n 167) | -2.1 [-3.6, -0.9] (n 148) | -2.1 [-2.8, -1.6] (n 202) | -2.0 [-2.8, -1.4] (n 92) | -2.1 [-2.6, -1.6] (n 609) |
| S285 | T0 | recipe-v2 scenes | G - C0 (recipe-v2 law) | signed error: difference of medians | -1.7 [-5.1, 4.3] (n 167) | -2.5 [-7.4, 0.5] (n 148) | -2.0 [-4.8, 0.9] (n 202) | -2.4 [-5.6, -0.2] (n 92) | -3.5 [-4.4, -0.3] (n 609) |
| S285 | T0 | recipe-v2 scenes | G - C0 (recipe-v2 law) | APE: median of differences | -1.6 [-3.1, -0.5] (n 167) | -2.2 [-3.6, -0.9] (n 148) | -1.9 [-2.6, -1.4] (n 202) | -1.3 [-1.9, -0.6] (n 92) | -1.8 [-2.2, -1.4] (n 609) |
| S285 | T0 | recipe-v2 scenes | G - C0 (recipe-v2 law) | APE: difference of medians | -1.6 [-5.1, 3.6] (n 167) | -2.5 [-7.4, 0.5] (n 148) | -1.6 [-4.7, 1.0] (n 202) | -2.6 [-5.1, -0.1] (n 92) | -2.9 [-4.4, -0.4] (n 609) |
| S285 | T0 | all scenes | G - C0 (stock law on v1, recipe-v2 law on v2) | signed error: median of differences | -4.6 [-6.8, -2.3] (n 310) | -4.0 [-5.1, -3.1] (n 336) | -2.9 [-3.6, -2.1] (n 380) | -2.5 [-2.9, -1.9] (n 183) | -3.2 [-3.9, -2.7] (n 1209) |
| S285 | T0 | all scenes | G - C0 (stock law on v1, recipe-v2 law on v2) | signed error: difference of medians | -2.9 [-7.0, 1.6] (n 310) | -5.7 [-9.2, -3.2] (n 336) | -4.2 [-6.1, -2.5] (n 380) | -3.8 [-5.6, -2.3] (n 183) | -4.5 [-6.3, -2.9] (n 1209) |
| S285 | T0 | all scenes | G - C0 (stock law on v1, recipe-v2 law on v2) | APE: median of differences | -3.8 [-5.9, -2.0] (n 310) | -3.9 [-5.0, -3.0] (n 336) | -2.5 [-3.1, -1.8] (n 380) | -1.8 [-2.3, -1.2] (n 183) | -2.9 [-3.4, -2.2] (n 1209) |
| S285 | T0 | all scenes | G - C0 (stock law on v1, recipe-v2 law on v2) | APE: difference of medians | -3.3 [-8.6, 0.6] (n 310) | -6.0 [-9.3, -3.4] (n 336) | -4.0 [-5.9, -2.4] (n 380) | -3.1 [-5.4, -2.0] (n 183) | -4.5 [-6.4, -3.0] (n 1209) |
| S285 | T2 | recipe-v1 scenes | RF - C0 (stock law) | signed error: median of differences | -0.8 [-3.5, 0.0] (n 142) | -2.1 [-5.8, -0.8] (n 188) | -1.6 [-5.7, -0.5] (n 178) | -0.9 [-3.6, -0.2] (n 91) | -1.5 [-3.2, -0.6] (n 599) |
| S285 | T2 | recipe-v1 scenes | RF - C0 (stock law) | signed error: difference of medians | 2.6 [-6.2, 10.5] (n 142) | -5.1 [-11.7, -1.8] (n 188) | -5.8 [-9.5, -2.8] (n 178) | -3.9 [-6.8, -1.3] (n 91) | -6.4 [-9.5, -3.6] (n 599) |
| S285 | T2 | recipe-v1 scenes | RF - C0 (stock law) | APE: median of differences | -2.0 [-4.2, -0.1] (n 142) | -2.3 [-6.1, -1.0] (n 188) | -1.6 [-5.6, -0.5] (n 178) | -1.0 [-3.3, -0.4] (n 91) | -1.8 [-3.5, -0.9] (n 599) |
| S285 | T2 | recipe-v1 scenes | RF - C0 (stock law) | APE: difference of medians | -1.5 [-10.4, 6.8] (n 142) | -6.3 [-12.6, -2.1] (n 188) | -5.9 [-9.8, -2.9] (n 178) | -3.4 [-5.9, -1.3] (n 91) | -7.6 [-10.1, -4.8] (n 599) |
| S285 | T2 | recipe-v1 scenes | G - C0 (stock law) | signed error: median of differences | -13.2 [-19.4, -7.8] (n 142) | -8.9 [-11.8, -6.8] (n 188) | -7.5 [-10.2, -4.9] (n 178) | -4.7 [-6.6, -2.7] (n 91) | -8.5 [-10.2, -5.9] (n 599) |
| S285 | T2 | recipe-v1 scenes | G - C0 (stock law) | signed error: difference of medians | -9.5 [-20.0, -2.2] (n 142) | -10.2 [-15.8, -5.8] (n 188) | -8.6 [-12.5, -5.5] (n 178) | -6.8 [-9.6, -3.7] (n 91) | -9.7 [-13.0, -7.2] (n 599) |
| S285 | T2 | recipe-v1 scenes | G - C0 (stock law) | APE: median of differences | -11.5 [-19.0, -5.7] (n 142) | -8.0 [-10.7, -5.2] (n 188) | -6.4 [-9.0, -3.4] (n 178) | -3.1 [-5.1, -1.8] (n 91) | -6.6 [-8.8, -4.8] (n 599) |
| S285 | T2 | recipe-v1 scenes | G - C0 (stock law) | APE: difference of medians | -12.5 [-22.3, -3.4] (n 142) | -10.9 [-15.9, -6.1] (n 188) | -7.7 [-11.8, -4.6] (n 178) | -4.4 [-6.7, -2.1] (n 91) | -9.6 [-12.1, -7.1] (n 599) |
| S285 | T2 | recipe-v2 scenes | G - C0 (recipe-v2 law) | signed error: median of differences | -7.0 [-9.7, -4.6] (n 167) | -3.9 [-4.9, -2.6] (n 148) | -2.4 [-3.1, -1.9] (n 202) | -1.9 [-2.8, -1.3] (n 92) | -3.2 [-3.9, -2.5] (n 609) |
| S285 | T2 | recipe-v2 scenes | G - C0 (recipe-v2 law) | signed error: difference of medians | -4.1 [-10.4, -0.1] (n 167) | -7.3 [-12.4, -2.1] (n 148) | -3.7 [-7.4, -0.6] (n 202) | -2.2 [-4.3, -0.9] (n 92) | -3.6 [-6.3, -1.8] (n 609) |
| S285 | T2 | recipe-v2 scenes | G - C0 (recipe-v2 law) | APE: median of differences | -5.6 [-9.0, -3.3] (n 167) | -3.5 [-4.8, -2.1] (n 148) | -1.8 [-2.5, -1.3] (n 202) | -0.4 [-1.2, 0.1] (n 92) | -2.4 [-3.1, -1.7] (n 609) |
| S285 | T2 | recipe-v2 scenes | G - C0 (recipe-v2 law) | APE: difference of medians | -3.8 [-11.7, 0.7] (n 167) | -6.7 [-11.0, -2.1] (n 148) | -3.5 [-7.0, -0.1] (n 202) | -0.1 [-1.8, 1.3] (n 92) | -3.3 [-6.2, -2.0] (n 609) |
| S285 | T2 | all scenes | G - C0 (stock law on v1, recipe-v2 law on v2) | signed error: median of differences | -9.4 [-12.0, -6.6] (n 309) | -5.5 [-7.3, -4.8] (n 336) | -3.8 [-4.7, -2.9] (n 380) | -2.8 [-3.3, -2.0] (n 183) | -4.8 [-5.5, -4.0] (n 1208) |
| S285 | T2 | all scenes | G - C0 (stock law on v1, recipe-v2 law on v2) | signed error: difference of medians | -7.6 [-11.9, -2.2] (n 309) | -8.4 [-12.8, -5.9] (n 336) | -6.4 [-9.0, -4.4] (n 380) | -5.0 [-7.1, -3.3] (n 183) | -7.1 [-9.0, -5.0] (n 1208) |
| S285 | T2 | all scenes | G - C0 (stock law on v1, recipe-v2 law on v2) | APE: median of differences | -7.0 [-11.0, -5.1] (n 309) | -5.0 [-6.7, -4.0] (n 336) | -2.9 [-4.1, -2.0] (n 380) | -1.5 [-2.5, -0.9] (n 183) | -3.7 [-4.8, -3.1] (n 1208) |
| S285 | T2 | all scenes | G - C0 (stock law on v1, recipe-v2 law on v2) | APE: difference of medians | -7.6 [-13.7, -2.6] (n 309) | -8.9 [-12.5, -5.8] (n 336) | -5.4 [-8.4, -3.6] (n 380) | -1.9 [-3.9, -0.9] (n 183) | -7.0 [-8.6, -4.8] (n 1208) |
| D21 | T0 | recipe-v1 scenes | RF - C0 (stock law) | signed error: median of differences | n/a | -0.1 [-152.8, 0.1] (n 4) | -0.4 [-5.7, 0.6] (n 45) | 0.3 [-0.0, 1.1] (n 17) | 0.0 [-1.6, 0.4] (n 66) |
| D21 | T0 | recipe-v1 scenes | RF - C0 (stock law) | signed error: difference of medians | n/a | -21.1 [-152.8, 0.1] (n 4) | -5.5 [-13.2, 1.5] (n 45) | -1.7 [-21.2, 4.4] (n 17) | -7.3 [-13.9, -0.9] (n 66) |
| D21 | T0 | recipe-v1 scenes | RF - C0 (stock law) | APE: median of differences | n/a | -0.1 [-122.8, 0.1] (n 4) | -0.4 [-2.8, 0.5] (n 45) | 0.3 [0.1, 1.1] (n 17) | 0.0 [-1.4, 0.3] (n 66) |
| D21 | T0 | recipe-v1 scenes | RF - C0 (stock law) | APE: difference of medians | n/a | -16.2 [-122.8, 0.1] (n 4) | -5.2 [-11.5, 1.5] (n 45) | -3.1 [-21.2, 2.6] (n 17) | -6.3 [-13.4, -0.9] (n 66) |
| D21 | T0 | recipe-v1 scenes | G - C0 (stock law) | signed error: median of differences | n/a | -4.0 [-146.6, 4.3] (n 4) | -6.1 [-11.7, -2.5] (n 45) | -0.5 [-5.0, 0.4] (n 17) | -4.8 [-8.8, -2.0] (n 66) |
| D21 | T0 | recipe-v1 scenes | G - C0 (stock law) | signed error: difference of medians | n/a | -25.0 [-146.6, 4.3] (n 4) | -8.5 [-16.3, -2.1] (n 45) | -3.6 [-24.9, 2.5] (n 17) | -9.4 [-17.3, -3.3] (n 66) |
| D21 | T0 | recipe-v1 scenes | G - C0 (stock law) | APE: median of differences | n/a | -1.7 [-128.9, 4.3] (n 4) | -4.5 [-8.4, -2.1] (n 45) | -2.0 [-7.7, 0.2] (n 17) | -3.8 [-6.8, -1.2] (n 66) |
| D21 | T0 | recipe-v1 scenes | G - C0 (stock law) | APE: difference of medians | n/a | -19.4 [-128.9, 4.3] (n 4) | -5.8 [-13.5, -1.0] (n 45) | -5.0 [-23.3, 0.7] (n 17) | -8.5 [-14.9, -2.6] (n 66) |
| D21 | T2 | recipe-v1 scenes | RF - C0 (stock law) | signed error: median of differences | n/a | -2.9 [-20.6, -1.2] (n 4) | -11.4 [-17.3, -0.2] (n 45) | -0.1 [-12.4, 0.3] (n 17) | -3.1 [-15.6, -0.1] (n 66) |
| D21 | T2 | recipe-v1 scenes | RF - C0 (stock law) | signed error: difference of medians | n/a | -0.6 [-20.6, -0.0] (n 4) | -15.2 [-25.1, -5.7] (n 45) | -3.1 [-19.1, 0.8] (n 17) | -13.2 [-21.7, -3.3] (n 66) |
| D21 | T2 | recipe-v1 scenes | RF - C0 (stock law) | APE: median of differences | n/a | 0.3 [-1.4, 12.1] (n 4) | -8.0 [-15.7, -1.0] (n 45) | 0.0 [-4.3, 0.3] (n 17) | -2.5 [-12.0, -0.3] (n 66) |
| D21 | T2 | recipe-v1 scenes | RF - C0 (stock law) | APE: difference of medians | n/a | 5.9 [-1.4, 12.1] (n 4) | -12.2 [-20.5, -4.6] (n 45) | -3.5 [-14.5, 0.6] (n 17) | -10.4 [-18.5, -2.5] (n 66) |
| D21 | T2 | recipe-v1 scenes | G - C0 (stock law) | signed error: median of differences | n/a | -6.0 [-14.7, -2.7] (n 4) | -14.6 [-18.7, -4.3] (n 45) | -1.7 [-11.3, 0.6] (n 17) | -8.2 [-16.7, -2.6] (n 66) |
| D21 | T2 | recipe-v1 scenes | G - C0 (stock law) | signed error: difference of medians | n/a | -3.7 [-14.7, -0.9] (n 4) | -18.7 [-26.9, -8.1] (n 45) | -5.1 [-19.9, -0.8] (n 17) | -15.3 [-23.6, -5.2] (n 66) |
| D21 | T2 | recipe-v1 scenes | G - C0 (stock law) | APE: median of differences | n/a | -1.3 [-2.7, 6.2] (n 4) | -6.7 [-17.9, -1.8] (n 45) | -1.7 [-6.0, -0.6] (n 17) | -3.9 [-13.9, -0.9] (n 66) |
| D21 | T2 | recipe-v1 scenes | G - C0 (stock law) | APE: difference of medians | n/a | 2.5 [-2.7, 6.2] (n 4) | -12.5 [-21.6, -2.5] (n 45) | -2.9 [-14.5, 0.8] (n 17) | -11.4 [-20.2, -2.5] (n 66) |
| V95 | T2 | recipe-v1 scenes | RF - C0 (stock law) | signed error: median of differences | n/a | -0.5 [-3.1, 1.1] (n 20) | -0.9 [-4.6, -0.3] (n 141) | -1.5 [-9.2, -0.3] (n 36) | -1.0 [-3.2, -0.4] (n 197) |
| V95 | T2 | recipe-v1 scenes | RF - C0 (stock law) | signed error: difference of medians | n/a | -1.6 [-13.9, 9.6] (n 20) | -4.7 [-10.2, -2.2] (n 141) | -5.7 [-10.0, -1.6] (n 36) | -4.6 [-9.3, -2.6] (n 197) |
| V95 | T2 | recipe-v1 scenes | RF - C0 (stock law) | APE: median of differences | n/a | -1.4 [-3.3, 0.4] (n 20) | -0.6 [-2.1, -0.1] (n 141) | -0.5 [-1.4, 0.1] (n 36) | -0.7 [-1.6, -0.2] (n 197) |
| V95 | T2 | recipe-v1 scenes | RF - C0 (stock law) | APE: difference of medians | n/a | -4.4 [-21.0, 8.0] (n 20) | -4.5 [-8.5, -1.6] (n 141) | -1.7 [-5.5, 1.5] (n 36) | -3.8 [-7.1, -1.4] (n 197) |
| V95 | T2 | recipe-v1 scenes | G - C0 (stock law) | signed error: median of differences | n/a | -4.2 [-8.8, -1.3] (n 20) | -3.6 [-5.9, -1.8] (n 141) | -2.0 [-9.9, -0.9] (n 36) | -3.2 [-5.5, -1.9] (n 197) |
| V95 | T2 | recipe-v1 scenes | G - C0 (stock law) | signed error: difference of medians | n/a | 0.2 [-22.9, 7.1] (n 20) | -5.1 [-11.1, -2.8] (n 141) | -5.6 [-11.2, -1.8] (n 36) | -6.2 [-10.6, -3.6] (n 197) |
| V95 | T2 | recipe-v1 scenes | G - C0 (stock law) | APE: median of differences | n/a | -3.0 [-10.1, -0.7] (n 20) | -1.4 [-4.1, 0.0] (n 141) | -0.8 [-1.6, 0.1] (n 36) | -1.4 [-2.8, -0.4] (n 197) |
| V95 | T2 | recipe-v1 scenes | G - C0 (stock law) | APE: difference of medians | n/a | -4.1 [-24.3, 5.1] (n 20) | -3.7 [-7.8, -0.4] (n 141) | -2.0 [-5.0, 1.0] (n 36) | -3.7 [-7.1, -1.0] (n 197) |
| V95 | T2 | recipe-v2 scenes | G - C0 (recipe-v2 law) | signed error: median of differences | n/a | -2.0 [-6.2, 0.4] (n 26) | -1.4 [-2.6, -0.3] (n 130) | -1.3 [-2.5, 0.1] (n 28) | -1.4 [-2.5, -0.4] (n 184) |
| V95 | T2 | recipe-v2 scenes | G - C0 (recipe-v2 law) | signed error: difference of medians | n/a | -4.7 [-18.4, 1.1] (n 26) | -1.7 [-4.9, 1.5] (n 130) | -2.1 [-3.7, 1.3] (n 28) | -1.2 [-3.9, 1.3] (n 184) |
| V95 | T2 | recipe-v2 scenes | G - C0 (recipe-v2 law) | APE: median of differences | n/a | -3.0 [-6.4, 0.2] (n 26) | 0.1 [-0.6, 1.0] (n 130) | -0.4 [-1.8, 1.1] (n 28) | -0.1 [-1.0, 0.7] (n 184) |
| V95 | T2 | recipe-v2 scenes | G - C0 (recipe-v2 law) | APE: difference of medians | n/a | -10.3 [-20.2, -2.8] (n 26) | -1.0 [-2.4, 1.3] (n 130) | 0.1 [-2.6, 1.9] (n 28) | -0.8 [-2.5, 1.0] (n 184) |
| V95 | T2 | all scenes | G - C0 (stock law on v1, recipe-v2 law on v2) | signed error: median of differences | n/a | -3.0 [-6.0, -0.7] (n 46) | -2.4 [-3.6, -1.5] (n 271) | -1.9 [-2.5, -0.8] (n 64) | -2.2 [-3.2, -1.5] (n 381) |
| V95 | T2 | all scenes | G - C0 (stock law on v1, recipe-v2 law on v2) | signed error: difference of medians | n/a | -3.9 [-15.1, 1.1] (n 46) | -3.5 [-7.0, -2.1] (n 271) | -4.6 [-7.6, -1.2] (n 64) | -4.0 [-6.8, -2.4] (n 381) |
| V95 | T2 | all scenes | G - C0 (stock law on v1, recipe-v2 law on v2) | APE: median of differences | n/a | -3.0 [-6.3, -0.7] (n 46) | -0.4 [-1.4, 0.2] (n 271) | -0.7 [-1.4, 0.0] (n 64) | -0.6 [-1.4, -0.1] (n 381) |
| V95 | T2 | all scenes | G - C0 (stock law on v1, recipe-v2 law on v2) | APE: difference of medians | n/a | -9.2 [-19.1, -1.2] (n 46) | -2.5 [-4.0, -0.4] (n 271) | -1.7 [-3.0, 0.2] (n 64) | -2.2 [-3.7, -0.3] (n 381) |

Items of the two files that could not be paired: S285 T0 recipe-v1 scenes RF: 600 in both, 0 only ours, 0 only C0, 0 with another true volume; S285 T0 recipe-v1 scenes G: 600 in both, 0 only ours, 0 only C0, 0 with another true volume; S285 T0 recipe-v2 scenes G: 609 in both, 0 only ours, 0 only C0, 0 with another true volume; S285 T0 all scenes G: 1209 in both, 0 only ours, 0 only C0, 0 with another true volume; S285 T2 recipe-v1 scenes RF: 599 in both, 1 only ours, 0 only C0, 0 with another true volume; S285 T2 recipe-v1 scenes G: 599 in both, 1 only ours, 0 only C0, 0 with another true volume; S285 T2 recipe-v2 scenes G: 609 in both, 0 only ours, 0 only C0, 0 with another true volume; S285 T2 all scenes G: 1208 in both, 1 only ours, 0 only C0, 0 with another true volume; D21 T0 recipe-v1 scenes RF: 66 in both, 0 only ours, 0 only C0, 0 with another true volume; D21 T0 recipe-v1 scenes G: 66 in both, 0 only ours, 0 only C0, 0 with another true volume; D21 T2 recipe-v1 scenes RF: 66 in both, 0 only ours, 0 only C0, 0 with another true volume; D21 T2 recipe-v1 scenes G: 66 in both, 0 only ours, 0 only C0, 0 with another true volume; V95 T2 recipe-v1 scenes RF: 197 in both, 0 only ours, 0 only C0, 0 with another true volume; V95 T2 recipe-v1 scenes G: 197 in both, 0 only ours, 0 only C0, 0 with another true volume; V95 T2 recipe-v2 scenes G: 184 in both, 0 only ours, 0 only C0, 0 with another true volume; V95 T2 all scenes G: 381 in both, 0 only ours, 0 only C0, 0 with another true volume.

## Words of A6 item 8 (S285, per capture, T2 first; A7 item 4: RF read on the recipe-v1 scenes, G printed for v1, v2 and all scenes)

S = median signed error of forced carve [95 % interval]: PERSISTS if lo > +10 %; WITHIN 10 % if lo > -10 % and hi < +10 %; REVERSED if hi < -10 %; otherwise UNCLEAR.  D = median over items of the per-item difference APE(plane closing) - APE(forced carve) with its scene-clustered interval: PLANE BETTER if its interval lies below 0, CARVE BETTER if above 0, otherwise NO RESOLVABLE DIFFERENCE; the difference of the two medians on the same items is printed beside it with its own word, and a cell where the two words differ is flagged DISAGREE (the premise is then not called supported).  G on the v2 and on all scenes is printed next to the v1 rows and decides no word; a contrast between v1 and v2 scenes is descriptive.

### S285 T2

| condition | scenes | size bin | items | S [CI] % | over-estimate of carving | D = median of per-item differences [CI] points | plane closing against carving | for information: difference of the two medians [CI] | its word | flag |
|---|---|---|---|---|---|---|---|---|---|---|
| RF | recipe-v1 scenes | below 10 mL | 143 | 41.3 [32.0, 56.4] | **PERSISTS** | -1.0 [-3.3, 2.3] | **NO RESOLVABLE DIFFERENCE** | 2.1 [-9.9, 15.7] | NO RESOLVABLE DIFFERENCE |  |
| RF | recipe-v1 scenes | 10 to 20 mL | 188 | 27.4 [22.3, 31.1] | **PERSISTS** | -8.6 [-11.2, -6.8] | **PLANE BETTER** | -11.6 [-13.9, -7.6] | PLANE BETTER |  |
| G (bound) | recipe-v1 scenes | below 10 mL | 143 | 30.0 [19.7, 40.1] | **PERSISTS** | 0.6 [-1.8, 3.5] | **NO RESOLVABLE DIFFERENCE** | 7.1 [-4.5, 20.3] | NO RESOLVABLE DIFFERENCE |  |
| G (bound) | recipe-v1 scenes | 10 to 20 mL | 188 | 22.3 [18.6, 26.9] | **PERSISTS** | -7.0 [-10.2, -5.1] | **PLANE BETTER** | -8.8 [-12.3, -6.1] | PLANE BETTER |  |
| G | recipe-v2 scenes | below 10 mL | 167 | 32.6 [23.9, 41.5] | **PERSISTS** | -2.4 [-5.0, 0.8] | **NO RESOLVABLE DIFFERENCE** | -7.6 [-12.0, 0.2] | NO RESOLVABLE DIFFERENCE |  |
| G | recipe-v2 scenes | 10 to 20 mL | 148 | 23.7 [18.1, 31.5] | **PERSISTS** | -6.5 [-9.3, -3.5] | **PLANE BETTER** | -4.9 [-10.6, -1.2] | PLANE BETTER |  |
| G | all scenes | below 10 mL | 310 | 31.2 [24.6, 38.2] | **PERSISTS** | -0.7 [-2.8, 1.5] | **NO RESOLVABLE DIFFERENCE** | -1.9 [-8.3, 3.8] | NO RESOLVABLE DIFFERENCE |  |
| G | all scenes | 10 to 20 mL | 336 | 23.0 [20.3, 26.9] | **PERSISTS** | -6.8 [-8.7, -5.0] | **PLANE BETTER** | -8.1 [-10.6, -5.2] | PLANE BETTER |  |

Premise of a size rule (plane closing for small items), T2: **not supported under matched poses** (RF on the v1 scenes, D in the bin below 10 mL: NO RESOLVABLE DIFFERENCE).  Under G on the same v1 scenes the same words give: NO RESOLVABLE DIFFERENCE in that bin.  G on the v2 scenes: NO RESOLVABLE DIFFERENCE; on all scenes: NO RESOLVABLE DIFFERENCE (printed beside it, they change neither sentence).

### S285 T0

| condition | scenes | size bin | items | S [CI] % | over-estimate of carving | D = median of per-item differences [CI] points | plane closing against carving | for information: difference of the two medians [CI] | its word | flag |
|---|---|---|---|---|---|---|---|---|---|---|
| RF | recipe-v1 scenes | below 10 mL | 143 | 44.0 [34.9, 61.9] | **PERSISTS** | -7.7 [-10.8, -3.0] | **PLANE BETTER** | -6.1 [-13.2, 6.0] | NO RESOLVABLE DIFFERENCE | **DISAGREE** |
| RF | recipe-v1 scenes | 10 to 20 mL | 188 | 34.8 [31.3, 38.8] | **PERSISTS** | -13.7 [-15.9, -11.3] | **PLANE BETTER** | -16.0 [-18.7, -12.7] | PLANE BETTER |  |
| G (bound) | recipe-v1 scenes | below 10 mL | 143 | 41.3 [29.1, 56.6] | **PERSISTS** | -2.5 [-5.7, -0.2] | **PLANE BETTER** | 0.4 [-8.5, 8.8] | NO RESOLVABLE DIFFERENCE | **DISAGREE** |
| G (bound) | recipe-v1 scenes | 10 to 20 mL | 188 | 28.3 [24.7, 33.6] | **PERSISTS** | -12.2 [-14.8, -10.2] | **PLANE BETTER** | -12.5 [-16.0, -9.9] | PLANE BETTER |  |
| G | recipe-v2 scenes | below 10 mL | 167 | 42.3 [34.2, 53.9] | **PERSISTS** | -12.4 [-17.4, -7.8] | **PLANE BETTER** | -10.9 [-17.4, -5.2] | PLANE BETTER |  |
| G | recipe-v2 scenes | 10 to 20 mL | 148 | 39.2 [31.6, 42.3] | **PERSISTS** | -15.1 [-17.8, -11.3] | **PLANE BETTER** | -18.1 [-21.4, -12.0] | PLANE BETTER |  |
| G | all scenes | below 10 mL | 310 | 41.8 [35.4, 50.8] | **PERSISTS** | -7.1 [-9.7, -4.0] | **PLANE BETTER** | -8.4 [-12.1, -2.6] | PLANE BETTER |  |
| G | all scenes | 10 to 20 mL | 336 | 32.7 [28.4, 37.0] | **PERSISTS** | -13.3 [-15.3, -11.5] | **PLANE BETTER** | -14.6 [-17.7, -11.1] | PLANE BETTER |  |

Premise of a size rule (plane closing for small items), T0: **not supported under matched poses (DISAGREE: the two readings of D give different words)** (RF on the v1 scenes, D in the bin below 10 mL: PLANE BETTER).  Under G on the same v1 scenes the same words give: PLANE BETTER in that bin.  G on the v2 scenes: PLANE BETTER; on all scenes: PLANE BETTER (printed beside it, they change neither sentence).  Cells flagged DISAGREE: RF v1 below 10 mL, G v1 below 10 mL.

