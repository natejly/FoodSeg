# posereal size supplement (amendments A6 and A7): the dual-estimator item rows under RF and G, by recipe

Plates only; GT masks, oracle names, learned correction off, shipped sensing and refinement (`eval.corrfit_dual_run --paths --poses pipeline --depth pipeline --masks gt`).  Strict per-item APE = 100 |V - V_gt| / V_gt, signed error = 100 (V - V_gt) / V_gt (percent); medians over items; scene-clustered percentile bootstrap (2000 resamples, seed 0); bins of the TRUE volume, closed on the left: below 10 mL, 10 to 20 mL, 20 to 80 mL, 80 mL and above.  Descriptive tables for the recipe-v1 scenes, the recipe-v2 scenes and, where a cell holds both, all scenes (RF exists on the v1 scenes only, A7 item 2; a contrast between v1 and v2 scenes is descriptive and decides no word, A7 item 3); the words of A6 item 8 are for S285 only (RF read on its v1 scenes, G printed for v1, v2 and all scenes, A7 item 4).  D21 is the rehearsal set and the gate of G6, not a result.

## Gates

* G1 (par_sz_pre, every scan of S285 and V95; A7 item 2: per set, condition and recipe stratum):
  * S285: 142 v1 and 143 v2 scenes; the stock leg fails on 0 of 143 v2 scenes (0.0 %): no fallback; RF v1: 0 of 142 fail (0.0 %), run; G v1: 0 of 142 fail (0.0 %), run; G v2: 0 of 143 fail (0.0 %), run; C0 v1: 0 of 142 fail (0.0 %), run; C0 v2: 0 of 143 fail (0.0 %), run.
  * V95: 50 v1 and 45 v2 scenes; the stock leg fails on 0 of 45 v2 scenes (0.0 %): no fallback; RF v1: 0 of 50 fail (0.0 %), run; G v1: 0 of 50 fail (0.0 %), run; G v2: 0 of 45 fail (0.0 %), run.
* G6 (D21, graded as G2): **PASS**; largest |difference| 0 mL over the stock and forced-carve columns of 21 scenes x 2 captures x G, RF.
* G7 (reported, blocks nothing): GTM_T0: NA (0 items, max |diff| n/a mL); GTM_T2: NA (0 items, max |diff| n/a mL); not compared: no MAIN/sizepolicy items table was given (--szp-rows).

## S285

### S285 T0 RF, recipe-v1 scenes: 600 items in 142 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 143 / 82 | 44.0 [34.4, 59.3] / 45.6 [34.5, 59.3] | 44.0 [34.9, 61.9] / 45.6 [35.2, 61.9] | 36.0 [23.4, 61.5] / 39.5 [25.8, 63.3] | -7.7 [-10.8, -3.0] | -6.1 [-13.2, 6.0] | 88.1 [79.1, 95.9] |
| 10 to 20 mL | 188 / 98 | 34.3 [27.0, 37.6] / 34.3 [27.0, 37.6] | 34.8 [31.3, 38.8] / 34.8 [31.3, 38.8] | 18.5 [15.0, 22.7] / 18.7 [15.5, 23.3] | -13.7 [-15.9, -11.3] | -16.0 [-18.7, -12.7] | 91.5 [85.7, 96.3] |
| 20 to 80 mL | 178 / 106 | 19.9 [16.0, 23.4] / 20.3 [16.2, 23.6] | 22.5 [18.5, 25.9] / 22.5 [18.9, 26.0] | 4.5 [2.6, 6.3] / 7.6 [6.4, 9.1] | -13.6 [-16.0, -11.5] | -14.9 [-18.0, -11.4] | 93.3 [88.4, 97.4] |
| 80 mL and above | 91 / 76 | 8.1 [5.6, 9.9] / 8.7 [6.1, 11.3] | 8.8 [6.8, 11.6] / 8.8 [6.8, 11.6] | -4.9 [-6.9, -3.3] / 8.5 [6.6, 9.4] | -2.9 [-7.2, 2.5] | -0.3 [-4.1, 2.2] | 92.3 [85.4, 97.8] |
| all | 600 / 142 | 23.9 [21.0, 27.1] / 24.5 [21.5, 27.3] | 25.9 [22.7, 28.9] / 26.2 [22.8, 28.9] | 10.6 [8.5, 13.1] / 13.5 [11.6, 14.9] | -11.1 [-12.7, -9.2] | -12.8 [-14.8, -10.3] | 91.3 [86.0, 95.9] |

Slope of log |error in mL| on log true volume, forced carve: 0.44 [0.33, 0.53] (600 items, 0 with a zero error left out).  Scans: 142; sigma (median, mm) 5.2 [4.8, 6.0]; refusal share (refinement mode other than `refine`) 0.0 [0.0, 0.0]; gate on 91.5 [86.6, 95.8].

### S285 T2 RF, recipe-v1 scenes: 600 items in 142 scenes

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 143 / 82 | 41.3 [32.0, 56.4] / 41.3 [32.0, 56.4] | 41.3 [32.0, 56.4] / 41.3 [32.0, 56.4] | 43.5 [27.0, 67.7] / 43.5 [28.2, 67.7] | -1.0 [-3.3, 2.3] | 2.1 [-9.9, 15.7] | 100.0 [100.0, 100.0] |
| 10 to 20 mL | 188 / 98 | 27.4 [22.3, 31.1] / 27.6 [23.3, 31.1] | 27.4 [22.3, 31.1] / 27.6 [23.3, 31.1] | 15.4 [12.4, 18.5] / 16.0 [13.9, 19.0] | -8.6 [-11.2, -6.8] | -11.6 [-13.9, -7.6] | 100.0 [100.0, 100.0] |
| 20 to 80 mL | 178 / 106 | 16.5 [14.4, 19.1] / 16.6 [14.6, 19.1] | 16.5 [14.4, 19.1] / 16.6 [14.6, 19.1] | 1.8 [0.1, 3.9] / 6.9 [5.7, 8.4] | -10.2 [-13.0, -8.7] | -9.8 [-12.1, -7.4] | 100.0 [100.0, 100.0] |
| 80 mL and above | 91 / 76 | 6.8 [4.5, 7.9] / 7.2 [6.1, 8.5] | 6.8 [4.5, 7.9] / 7.2 [6.1, 8.5] | -6.9 [-9.3, -4.8] / 9.0 [7.6, 10.1] | 1.2 [-3.2, 5.1] | 1.7 [-0.5, 3.9] | 100.0 [100.0, 100.0] |
| all | 600 / 142 | 19.2 [16.7, 21.8] / 19.3 [17.3, 22.1] | 19.2 [16.7, 21.8] / 19.3 [17.3, 22.1] | 8.4 [6.0, 10.6] / 12.4 [11.1, 13.7] | -6.4 [-7.9, -4.9] | -6.9 [-9.2, -5.1] | 100.0 [100.0, 100.0] |

Slope of log |error in mL| on log true volume, forced carve: 0.40 [0.29, 0.49] (600 items, 0 with a zero error left out).  Scans: 142; sigma (median, mm) 4.4 [4.0, 4.8]; refusal share (refinement mode other than `refine`) 0.7 [0.0, 2.1]; gate on 100.0 [100.0, 100.0].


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

## Words of A6 item 8 (S285, per capture, T2 first; A7 item 4: RF read on the recipe-v1 scenes, G printed for v1, v2 and all scenes)

S = median signed error of forced carve [95 % interval]: PERSISTS if lo > +10 %; WITHIN 10 % if lo > -10 % and hi < +10 %; REVERSED if hi < -10 %; otherwise UNCLEAR.  D = median over items of the per-item difference APE(plane closing) - APE(forced carve) with its scene-clustered interval: PLANE BETTER if its interval lies below 0, CARVE BETTER if above 0, otherwise NO RESOLVABLE DIFFERENCE; the difference of the two medians on the same items is printed beside it with its own word, and a cell where the two words differ is flagged DISAGREE (the premise is then not called supported).  G on the v2 and on all scenes is printed next to the v1 rows and decides no word; a contrast between v1 and v2 scenes is descriptive.

### S285 T2

| condition | scenes | size bin | items | S [CI] % | over-estimate of carving | D = median of per-item differences [CI] points | plane closing against carving | for information: difference of the two medians [CI] | its word | flag |
|---|---|---|---|---|---|---|---|---|---|---|
| RF | recipe-v1 scenes | below 10 mL | 143 | 41.3 [32.0, 56.4] | **PERSISTS** | -1.0 [-3.3, 2.3] | **NO RESOLVABLE DIFFERENCE** | 2.1 [-9.9, 15.7] | NO RESOLVABLE DIFFERENCE |  |
| RF | recipe-v1 scenes | 10 to 20 mL | 188 | 27.4 [22.3, 31.1] | **PERSISTS** | -8.6 [-11.2, -6.8] | **PLANE BETTER** | -11.6 [-13.9, -7.6] | PLANE BETTER |  |
| G (bound) | recipe-v1 scenes | below 10 mL | 0 | n/a | **NO DATA** | n/a | **NO DATA** | n/a | NO DATA |  |
| G (bound) | recipe-v1 scenes | 10 to 20 mL | 0 | n/a | **NO DATA** | n/a | **NO DATA** | n/a | NO DATA |  |
| G | recipe-v2 scenes | below 10 mL | 0 | n/a | **NO DATA** | n/a | **NO DATA** | n/a | NO DATA |  |
| G | recipe-v2 scenes | 10 to 20 mL | 0 | n/a | **NO DATA** | n/a | **NO DATA** | n/a | NO DATA |  |
| G | all scenes | below 10 mL | 0 | n/a | **NO DATA** | n/a | **NO DATA** | n/a | NO DATA |  |
| G | all scenes | 10 to 20 mL | 0 | n/a | **NO DATA** | n/a | **NO DATA** | n/a | NO DATA |  |

Premise of a size rule (plane closing for small items), T2: **not supported under matched poses** (RF on the v1 scenes, D in the bin below 10 mL: NO RESOLVABLE DIFFERENCE).  Under G on the same v1 scenes the same words give: NO DATA in that bin.  G on the v2 scenes: NO DATA; on all scenes: NO DATA (printed beside it, they change neither sentence).

### S285 T0

| condition | scenes | size bin | items | S [CI] % | over-estimate of carving | D = median of per-item differences [CI] points | plane closing against carving | for information: difference of the two medians [CI] | its word | flag |
|---|---|---|---|---|---|---|---|---|---|---|
| RF | recipe-v1 scenes | below 10 mL | 143 | 44.0 [34.9, 61.9] | **PERSISTS** | -7.7 [-10.8, -3.0] | **PLANE BETTER** | -6.1 [-13.2, 6.0] | NO RESOLVABLE DIFFERENCE | **DISAGREE** |
| RF | recipe-v1 scenes | 10 to 20 mL | 188 | 34.8 [31.3, 38.8] | **PERSISTS** | -13.7 [-15.9, -11.3] | **PLANE BETTER** | -16.0 [-18.7, -12.7] | PLANE BETTER |  |
| G (bound) | recipe-v1 scenes | below 10 mL | 0 | n/a | **NO DATA** | n/a | **NO DATA** | n/a | NO DATA |  |
| G (bound) | recipe-v1 scenes | 10 to 20 mL | 0 | n/a | **NO DATA** | n/a | **NO DATA** | n/a | NO DATA |  |
| G | recipe-v2 scenes | below 10 mL | 0 | n/a | **NO DATA** | n/a | **NO DATA** | n/a | NO DATA |  |
| G | recipe-v2 scenes | 10 to 20 mL | 0 | n/a | **NO DATA** | n/a | **NO DATA** | n/a | NO DATA |  |
| G | all scenes | below 10 mL | 0 | n/a | **NO DATA** | n/a | **NO DATA** | n/a | NO DATA |  |
| G | all scenes | 10 to 20 mL | 0 | n/a | **NO DATA** | n/a | **NO DATA** | n/a | NO DATA |  |

Premise of a size rule (plane closing for small items), T0: **not supported under matched poses (DISAGREE: the two readings of D give different words)** (RF on the v1 scenes, D in the bin below 10 mL: PLANE BETTER).  Under G on the same v1 scenes the same words give: NO DATA in that bin.  G on the v2 scenes: NO DATA; on all scenes: NO DATA (printed beside it, they change neither sentence).  Cells flagged DISAGREE: RF v1 below 10 mL.

