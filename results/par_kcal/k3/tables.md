# K3 part C: the candidate re-pricing function on MAIN's round-1 DEV rows (pipeline volumes; development data only)

Every priced object is priced with a table built WITHOUT that object (leave-own-object-out): the figures of the function are CROSS-VALIDATED AT OBJECT LEVEL, not held out. Population: the primary weighed DEV objects (pool split train or val), 20 objects in 9 families, kcal lines on the 19 with a kcal value; the second line adds the 2 objects of suspect weight. Volume path blend = exp(0.75 ln max(v_plane, 1) + 0.25 ln max(v_carve, 1)), the owner's primary arm. 'function dsh' = the shrunk measured row, 'd' = the unshrunk row, 's' = the shipped rule fed with the reported volume through the carve convention; 'shipped chain (gate path)' is stage K0b's own mass and kcal of the frozen chain, copied. A row named `food` (SAM masks) is priced with the true category of its object by the function; the shipped-chain lines keep the name `food`. kcal truth = the sheet kcal, the dataset's FNDDS code times the weight: every kcal figure is agreement with that table. APE and signed error in percent; intervals are percentile bootstraps over whole families (10 000 resamples, seed 20261205).

## T0. Primary cells: ground-truth masks, capture T0, path blend, primary population

### T0 ip: ground-truth masks, capture T0, path blend

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| volume (blend) | 20 | 9 | 5.7 [1.9, 28.4] | 10.9 [4.1, 20.1] | 35.5 [7.1, 38.4] | 1.9 [-1.5, 28.4] |
| mass, shipped chain (gate path) | 20 | 9 | 18.6 [6.3, 44.1] | 22.4 [12.0, 36.0] | 52.9 [24.3, 60.9] | 2.7 [-11.9, 44.1] |
| kcal, shipped chain (gate path) | 19 | 9 | 25.6 [14.5, 34.3] | 24.3 [16.5, 32.1] | 40.4 [34.1, 52.3] | -1.3 [-20.7, 34.0] |
| mass, function dsh | 20 | 9 | 11.3 [5.8, 22.3] | 15.5 [8.6, 24.3] | 32.8 [14.1, 57.7] | 2.8 [-6.2, 20.5] |
| mass, function d | 20 | 9 | 10.0 [5.1, 26.9] | 15.7 [7.9, 25.7] | 30.8 [17.4, 69.3] | 3.6 [-5.8, 19.0] |
| mass, function s | 20 | 9 | 14.1 [6.0, 33.8] | 20.5 [11.9, 30.4] | 45.3 [29.0, 48.1] | -5.9 [-15.6, 33.8] |
| kcal E0, function dsh | 19 | 9 | 15.3 [10.6, 19.7] | 15.9 [11.0, 23.6] | 24.3 [17.8, 57.7] | 0.4 [-16.1, 14.2] |
| kcal E0, function d | 19 | 9 | 13.5 [8.6, 19.7] | 15.5 [9.7, 25.0] | 22.3 [17.5, 69.3] | 2.2 [-8.6, 12.9] |
| kcal E0, function s | 19 | 9 | 20.9 [17.2, 35.1] | 23.3 [17.4, 29.1] | 38.2 [28.0, 45.2] | -12.6 [-24.0, 17.2] |
| kcal E1, function dsh | 19 | 9 | 13.5 [6.7, 32.7] | 20.1 [11.1, 31.2] | 46.6 [14.3, 57.7] | 5.4 [-6.0, 32.0] |
| kcal E1, function d | 19 | 9 | 14.4 [5.8, 30.7] | 20.3 [10.9, 32.1] | 45.0 [21.2, 69.3] | 11.1 [0.0, 30.4] |
| kcal E1, function s | 19 | 9 | 29.0 [9.9, 45.2] | 26.4 [16.4, 36.9] | 48.5 [30.3, 55.7] | -6.0 [-15.6, 42.4] |

### T0 v3b: ground-truth masks, capture T0, path blend

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| volume (blend) | 20 | 9 | 4.8 [2.3, 9.9] | 8.5 [3.7, 15.2] | 22.8 [6.4, 42.1] | 1.2 [-2.3, 9.9] |
| mass, shipped chain (gate path) | 20 | 9 | 21.0 [9.5, 25.9] | 20.6 [13.9, 28.4] | 39.0 [26.1, 56.7] | 5.4 [-23.8, 20.3] |
| kcal, shipped chain (gate path) | 19 | 9 | 19.9 [6.5, 36.1] | 21.5 [13.2, 31.7] | 42.5 [31.2, 56.7] | -1.6 [-30.4, 11.4] |
| mass, function dsh | 20 | 9 | 11.8 [6.2, 18.1] | 13.8 [8.4, 22.1] | 22.4 [17.0, 63.5] | 1.6 [-5.9, 9.3] |
| mass, function d | 20 | 9 | 8.4 [5.7, 17.4] | 13.5 [7.4, 23.3] | 25.2 [16.5, 75.5] | 1.6 [-3.3, 9.5] |
| mass, function s | 20 | 9 | 16.2 [7.2, 34.5] | 19.5 [11.9, 27.5] | 36.9 [28.6, 47.6] | -5.5 [-23.0, 18.4] |
| kcal E0, function dsh | 19 | 9 | 15.3 [8.3, 21.9] | 15.9 [10.4, 24.4] | 24.6 [18.7, 63.5] | -2.3 [-15.4, 10.4] |
| kcal E0, function d | 19 | 9 | 14.1 [8.8, 19.6] | 15.8 [10.2, 25.7] | 23.3 [15.3, 75.5] | -2.1 [-14.1, 11.2] |
| kcal E0, function s | 19 | 9 | 22.0 [11.9, 36.5] | 22.6 [15.8, 30.7] | 41.0 [25.8, 47.6] | -13.1 [-30.7, 10.7] |
| kcal E1, function dsh | 19 | 9 | 14.6 [5.8, 22.0] | 18.6 [9.9, 31.3] | 51.0 [18.1, 63.5] | 2.5 [-3.9, 15.3] |
| kcal E1, function d | 19 | 9 | 13.0 [4.9, 19.6] | 18.2 [9.1, 32.0] | 49.4 [18.5, 75.5] | 3.8 [-0.7, 19.6] |
| kcal E1, function s | 19 | 9 | 23.2 [9.2, 36.5] | 25.4 [15.7, 36.4] | 48.9 [35.6, 61.0] | -6.2 [-23.0, 27.0] |

## P. Paired comparisons (ground-truth masks, path blend, primary population; A minus B, same family draws for both arms)

### P0. Primary block: capture T0

| comparison | sensor | n obj | n fam | median APE A | median APE B | difference of the medians, points [95% CI] | median of per-object differences, points [95% CI] | word |
|---|---|---|---|---|---|---|---|---|
| 1a: mass: function dsh on the blend minus the shipped chain on its gate path | ip (T0) | 20 | 9 | 11.3 | 18.6 | -7.2 [-20.7, 3.3] | -7.5 [-16.7, 0.1] | NO RESOLVABLE DIFFERENCE |
| 1b: kcal E0: function dsh on the blend minus the shipped chain on its gate path | ip (T0) | 19 | 9 | 15.3 | 25.6 | -10.4 [-19.8, 4.1] | -10.0 [-18.0, 4.3] | NO RESOLVABLE DIFFERENCE |
| 2: mass: mode dsh minus mode s on the same blend volume | ip (T0) | 20 | 9 | 11.3 | 14.1 | -2.8 [-20.4, 5.7] | -5.6 [-13.5, 0.1] | NO RESOLVABLE DIFFERENCE |
| 3: kcal: E1 minus E0 with the dsh mass (the truth uses the FNDDS table) | ip (T0) | 19 | 9 | 13.5 | 15.3 | -1.7 [-10.6, 16.9] | 0.2 [-7.8, 15.4] | DISAGREE |
| x1: mass: mode s on the blend minus the shipped chain on its gate path (the volume arm and the interface alone; extra, not in the brief) | ip (T0) | 20 | 9 | 14.1 | 18.6 | -4.5 [-11.0, 5.2] | 0.4 [-10.7, 4.9] | DISAGREE |
| x2: kcal E0: mode s on the blend minus the shipped chain on its gate path (the volume arm and the interface alone; extra, not in the brief) | ip (T0) | 19 | 9 | 20.9 | 25.6 | -4.7 [-13.1, 5.3] | 3.4 [-9.8, 4.5] | DISAGREE |
| 1a: mass: function dsh on the blend minus the shipped chain on its gate path | v3b (T0) | 20 | 9 | 11.8 | 21.0 | -9.2 [-14.2, 1.8] | -8.8 [-14.2, -2.3] | NO RESOLVABLE DIFFERENCE |
| 1b: kcal E0: function dsh on the blend minus the shipped chain on its gate path | v3b (T0) | 19 | 9 | 15.3 | 19.9 | -4.6 [-17.2, 6.7] | -7.7 [-16.1, 6.7] | NO RESOLVABLE DIFFERENCE |
| 2: mass: mode dsh minus mode s on the same blend volume | v3b (T0) | 20 | 9 | 11.8 | 16.2 | -4.4 [-19.1, 3.2] | -5.5 [-14.5, -0.1] | NO RESOLVABLE DIFFERENCE |
| 3: kcal: E1 minus E0 with the dsh mass (the truth uses the FNDDS table) | v3b (T0) | 19 | 9 | 14.6 | 15.3 | -0.7 [-8.2, 6.7] | 0.0 [-7.3, 7.4] | NO RESOLVABLE DIFFERENCE |
| x1: mass: mode s on the blend minus the shipped chain on its gate path (the volume arm and the interface alone; extra, not in the brief) | v3b (T0) | 20 | 9 | 16.2 | 21.0 | -4.8 [-11.4, 10.6] | -0.9 [-9.1, 2.0] | NO RESOLVABLE DIFFERENCE |
| x2: kcal E0: mode s on the blend minus the shipped chain on its gate path (the volume arm and the interface alone; extra, not in the brief) | v3b (T0) | 19 | 9 | 22.0 | 19.9 | 2.2 [-10.3, 7.1] | 3.0 [-3.2, 6.8] | NO RESOLVABLE DIFFERENCE |

### P1. Second block: captures T2 and T6

| comparison | sensor | n obj | n fam | median APE A | median APE B | difference of the medians, points [95% CI] | median of per-object differences, points [95% CI] | word |
|---|---|---|---|---|---|---|---|---|
| 1a: mass: function dsh on the blend minus the shipped chain on its gate path | ip (T2) | 20 | 9 | 12.3 | 11.9 | 0.4 [-9.0, 3.2] | -3.8 [-8.9, 0.2] | DISAGREE |
| 1b: kcal E0: function dsh on the blend minus the shipped chain on its gate path | ip (T2) | 19 | 9 | 12.8 | 22.1 | -9.3 [-14.1, 1.3] | -8.0 [-15.0, 2.1] | NO RESOLVABLE DIFFERENCE |
| 2: mass: mode dsh minus mode s on the same blend volume | ip (T2) | 20 | 9 | 12.3 | 15.8 | -3.4 [-15.0, 1.4] | -5.8 [-13.2, 0.0] | NO RESOLVABLE DIFFERENCE |
| 3: kcal: E1 minus E0 with the dsh mass (the truth uses the FNDDS table) | ip (T2) | 19 | 9 | 13.8 | 12.8 | 1.0 [-9.6, 12.9] | 0.0 [-7.3, 10.2] | NO RESOLVABLE DIFFERENCE |
| x1: mass: mode s on the blend minus the shipped chain on its gate path (the volume arm and the interface alone; extra, not in the brief) | ip (T2) | 20 | 9 | 15.8 | 11.9 | 3.9 [-0.5, 14.7] | 0.2 [-1.7, 1.9] | NO RESOLVABLE DIFFERENCE |
| x2: kcal E0: mode s on the blend minus the shipped chain on its gate path (the volume arm and the interface alone; extra, not in the brief) | ip (T2) | 19 | 9 | 22.4 | 22.1 | 0.2 [-6.2, 10.2] | 2.0 [-1.1, 2.9] | NO RESOLVABLE DIFFERENCE |
| 1a: mass: function dsh on the blend minus the shipped chain on its gate path | v3b (T2) | 20 | 9 | 8.9 | 15.8 | -6.9 [-20.7, 1.7] | -10.8 [-19.6, 0.6] | NO RESOLVABLE DIFFERENCE |
| 1b: kcal E0: function dsh on the blend minus the shipped chain on its gate path | v3b (T2) | 19 | 9 | 17.4 | 29.2 | -11.7 [-21.2, 0.6] | -12.5 [-17.7, -1.3] | NO RESOLVABLE DIFFERENCE |
| 2: mass: mode dsh minus mode s on the same blend volume | v3b (T2) | 20 | 9 | 8.9 | 14.6 | -5.7 [-14.5, 4.2] | -6.7 [-15.2, -0.1] | NO RESOLVABLE DIFFERENCE |
| 3: kcal: E1 minus E0 with the dsh mass (the truth uses the FNDDS table) | v3b (T2) | 19 | 9 | 8.1 | 17.4 | -9.4 [-13.8, 8.7] | -4.9 [-9.2, 0.0] | NO RESOLVABLE DIFFERENCE |
| x1: mass: mode s on the blend minus the shipped chain on its gate path (the volume arm and the interface alone; extra, not in the brief) | v3b (T2) | 20 | 9 | 14.6 | 15.8 | -1.1 [-10.0, 4.1] | -1.7 [-8.6, 0.9] | NO RESOLVABLE DIFFERENCE |
| x2: kcal E0: mode s on the blend minus the shipped chain on its gate path (the volume arm and the interface alone; extra, not in the brief) | v3b (T2) | 19 | 9 | 18.6 | 29.2 | -10.6 [-13.3, 4.0] | -1.6 [-11.5, 0.6] | NO RESOLVABLE DIFFERENCE |
| 1a: mass: function dsh on the blend minus the shipped chain on its gate path | ip (T6) | 20 | 9 | 14.2 | 11.5 | 2.7 [-9.5, 7.3] | -1.0 [-11.1, 7.0] | DISAGREE |
| 1b: kcal E0: function dsh on the blend minus the shipped chain on its gate path | ip (T6) | 19 | 9 | 11.3 | 22.3 | -11.0 [-15.0, 3.2] | -3.9 [-13.2, 4.6] | NO RESOLVABLE DIFFERENCE |
| 2: mass: mode dsh minus mode s on the same blend volume | ip (T6) | 20 | 9 | 14.2 | 18.2 | -4.0 [-12.6, 0.6] | -4.4 [-12.7, 1.7] | NO RESOLVABLE DIFFERENCE |
| 3: kcal: E1 minus E0 with the dsh mass (the truth uses the FNDDS table) | ip (T6) | 19 | 9 | 13.6 | 11.3 | 2.3 [-9.2, 13.3] | -0.7 [-8.4, 0.0] | DISAGREE |
| x1: mass: mode s on the blend minus the shipped chain on its gate path (the volume arm and the interface alone; extra, not in the brief) | ip (T6) | 20 | 9 | 18.2 | 11.5 | 6.7 [1.6, 9.8] | 4.3 [0.5, 7.1] | WORSE |
| x2: kcal E0: mode s on the blend minus the shipped chain on its gate path (the volume arm and the interface alone; extra, not in the brief) | ip (T6) | 19 | 9 | 19.4 | 22.3 | -3.0 [-10.1, 7.2] | 4.2 [-2.3, 5.8] | DISAGREE |
| 1a: mass: function dsh on the blend minus the shipped chain on its gate path | v3b (T6) | 20 | 9 | 12.5 | 25.8 | -13.3 [-19.3, 1.9] | -9.5 [-13.4, 4.8] | NO RESOLVABLE DIFFERENCE |
| 1b: kcal E0: function dsh on the blend minus the shipped chain on its gate path | v3b (T6) | 19 | 9 | 16.0 | 26.8 | -10.8 [-19.5, 4.1] | -9.5 [-16.2, -1.2] | NO RESOLVABLE DIFFERENCE |
| 2: mass: mode dsh minus mode s on the same blend volume | v3b (T6) | 20 | 9 | 12.5 | 22.0 | -9.5 [-14.5, 1.1] | -4.9 [-14.0, 0.4] | NO RESOLVABLE DIFFERENCE |
| 3: kcal: E1 minus E0 with the dsh mass (the truth uses the FNDDS table) | v3b (T6) | 19 | 9 | 11.6 | 16.0 | -4.4 [-12.8, 10.2] | -1.8 [-8.9, 0.0] | NO RESOLVABLE DIFFERENCE |
| x1: mass: mode s on the blend minus the shipped chain on its gate path (the volume arm and the interface alone; extra, not in the brief) | v3b (T6) | 20 | 9 | 22.0 | 25.8 | -3.8 [-12.5, 6.6] | -1.0 [-7.6, 4.9] | NO RESOLVABLE DIFFERENCE |
| x2: kcal E0: mode s on the blend minus the shipped chain on its gate path (the volume arm and the interface alone; extra, not in the brief) | v3b (T6) | 19 | 9 | 24.5 | 26.8 | -2.4 [-8.5, 5.4] | -1.6 [-8.1, 4.2] | NO RESOLVABLE DIFFERENCE |

## S. Shipped kind: single against the rest (ground-truth masks, capture T0, path blend)

### S ip single

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| volume (blend) | 6 | 3 | 2.9 [1.1, 5.7] | 3.5 [1.1, 4.8] | 6.5 [1.5, 7.2] | -0.4 [-5.7, 4.3] |
| mass, shipped chain (gate path) | 6 | 3 | 11.1 [0.9, 18.6] | 10.1 [2.5, 18.6] | 18.6 [6.3, 18.7] | 11.1 [0.3, 18.6] |
| kcal, shipped chain (gate path) | 5 | 3 | 15.5 [10.4, 34.2] | 21.8 [10.4, 34.2] | 34.2 [10.4, 34.3] | 10.4 [-15.0, 34.2] |
| mass, function dsh | 6 | 3 | 5.8 [2.9, 6.0] | 4.9 [2.9, 6.1] | 6.2 [5.4, 6.4] | -2.8 [-6.0, 5.4] |
| mass, function d | 6 | 3 | 5.7 [3.1, 6.0] | 5.0 [3.1, 6.1] | 6.2 [5.1, 6.5] | -3.4 [-6.0, 5.6] |
| mass, function s | 6 | 3 | 5.7 [4.3, 5.9] | 5.5 [4.3, 5.8] | 6.7 [4.3, 7.5] | -1.0 [-5.9, 5.6] |
| kcal E0, function dsh | 5 | 3 | 19.6 [0.4, 19.8] | 14.6 [0.4, 19.8] | 19.8 [0.4, 19.9] | 0.4 [-19.8, 16.5] |
| kcal E0, function d | 5 | 3 | 18.9 [0.7, 19.8] | 14.2 [0.7, 19.8] | 19.8 [0.7, 19.9] | 0.7 [-19.8, 15.5] |
| kcal E0, function s | 5 | 3 | 19.8 [0.6, 19.8] | 15.8 [0.6, 19.8] | 20.9 [0.6, 21.7] | -0.6 [-19.8, 19.5] |
| kcal E1, function dsh | 5 | 3 | 6.0 [5.4, 49.0] | 23.0 [5.4, 49.0] | 49.8 [5.4, 53.0] | 5.4 [-5.9, 49.0] |
| kcal E1, function d | 5 | 3 | 6.0 [5.6, 47.7] | 22.6 [5.6, 47.7] | 48.6 [5.6, 52.1] | 5.6 [-5.9, 47.7] |
| kcal E1, function s | 5 | 3 | 6.0 [4.3, 52.8] | 24.3 [4.3, 52.8] | 53.4 [4.3, 55.7] | 4.3 [-5.9, 52.8] |

### S ip other

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| volume (blend) | 14 | 6 | 6.2 [2.6, 31.8] | 14.0 [4.7, 25.9] | 36.5 [11.1, 38.4] | 4.3 [-0.8, 31.8] |
| mass, shipped chain (gate path) | 14 | 6 | 24.6 [11.4, 48.2] | 27.7 [15.1, 44.5] | 56.8 [27.2, 60.9] | -2.8 [-24.0, 48.2] |
| kcal, shipped chain (gate path) | 14 | 6 | 28.1 [11.8, 38.4] | 25.2 [15.8, 35.1] | 40.9 [33.6, 52.3] | -6.6 [-30.6, 32.0] |
| mass, function dsh | 14 | 6 | 14.7 [9.2, 32.0] | 20.0 [12.2, 31.6] | 33.6 [14.9, 57.7] | 9.7 [-7.3, 27.1] |
| mass, function d | 14 | 6 | 18.2 [2.1, 30.4] | 20.2 [10.5, 34.4] | 31.9 [20.2, 69.3] | 14.2 [0.0, 28.7] |
| mass, function s | 14 | 6 | 29.6 [14.1, 42.4] | 26.9 [18.1, 37.2] | 45.6 [30.2, 48.1] | -12.3 [-29.0, 38.1] |
| kcal E0, function dsh | 14 | 6 | 15.2 [10.6, 16.9] | 16.4 [10.4, 27.8] | 29.5 [16.8, 57.7] | 1.5 [-15.3, 15.0] |
| kcal E0, function d | 14 | 6 | 12.5 [8.6, 20.2] | 15.9 [9.1, 30.1] | 27.5 [14.5, 69.3] | 3.0 [-6.7, 13.7] |
| kcal E0, function s | 14 | 6 | 25.6 [16.8, 36.3] | 25.9 [19.2, 33.4] | 40.8 [32.3, 45.2] | -16.7 [-35.1, 21.9] |
| kcal E1, function dsh | 14 | 6 | 13.8 [9.2, 32.0] | 19.1 [10.8, 30.9] | 33.6 [14.0, 57.7] | 8.4 [-7.3, 26.2] |
| kcal E1, function d | 14 | 6 | 16.7 [3.0, 30.4] | 19.6 [10.0, 33.7] | 31.9 [18.5, 69.3] | 12.7 [2.1, 25.3] |
| kcal E1, function s | 14 | 6 | 29.6 [14.1, 42.4] | 27.1 [17.7, 37.5] | 45.6 [30.2, 48.1] | -12.3 [-29.0, 38.1] |

### S v3b single

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| volume (blend) | 6 | 3 | 2.7 [1.4, 4.3] | 2.7 [1.4, 4.3] | 4.3 [1.4, 4.4] | 1.2 [-2.1, 4.3] |
| mass, shipped chain (gate path) | 6 | 3 | 11.0 [7.1, 21.9] | 12.8 [7.0, 21.9] | 21.9 [10.2, 23.5] | 11.0 [7.1, 21.9] |
| kcal, shipped chain (gate path) | 5 | 3 | 8.7 [6.5, 38.0] | 19.4 [6.5, 38.0] | 38.3 [6.5, 39.8] | 6.5 [-7.4, 38.0] |
| mass, function dsh | 6 | 3 | 2.8 [0.7, 6.2] | 4.0 [2.5, 6.2] | 8.7 [2.5, 9.3] | 1.6 [-0.7, 6.2] |
| mass, function d | 6 | 3 | 2.3 [0.7, 5.3] | 3.8 [2.7, 5.3] | 8.4 [2.7, 8.7] | 1.3 [-0.7, 5.3] |
| mass, function s | 6 | 3 | 4.0 [0.9, 8.9] | 4.7 [1.4, 8.9] | 9.2 [1.4, 11.2] | 1.1 [-0.8, 8.9] |
| kcal E0, function dsh | 5 | 3 | 15.4 [2.3, 20.2] | 14.4 [2.3, 20.2] | 20.9 [2.3, 23.7] | -2.3 [-14.7, 20.2] |
| kcal E0, function d | 5 | 3 | 15.3 [2.1, 19.1] | 14.0 [2.1, 19.1] | 19.9 [2.1, 23.0] | -2.1 [-14.7, 19.1] |
| kcal E0, function s | 5 | 3 | 15.5 [3.4, 23.2] | 15.9 [3.4, 23.2] | 23.7 [3.4, 25.8] | -3.4 [-14.7, 23.2] |
| kcal E1, function dsh | 5 | 3 | 2.5 [0.7, 53.7] | 22.3 [0.7, 53.7] | 54.6 [0.7, 58.2] | 2.5 [0.0, 53.7] |
| kcal E1, function d | 5 | 3 | 2.7 [0.7, 52.3] | 21.8 [0.7, 52.3] | 53.3 [0.7, 57.3] | 2.7 [0.0, 52.3] |
| kcal E1, function s | 5 | 3 | 1.4 [0.9, 57.6] | 23.7 [0.9, 57.6] | 58.3 [0.9, 61.0] | 1.4 [0.0, 57.6] |

### S v3b other

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| volume (blend) | 14 | 6 | 6.3 [4.3, 15.9] | 10.9 [4.5, 19.8] | 28.1 [6.8, 42.1] | 1.0 [-5.1, 15.9] |
| mass, shipped chain (gate path) | 14 | 6 | 23.9 [13.9, 33.9] | 24.0 [16.2, 33.9] | 41.1 [33.9, 56.7] | -4.2 [-24.0, 21.1] |
| kcal, shipped chain (gate path) | 14 | 6 | 21.9 [7.2, 31.6] | 22.3 [12.9, 34.9] | 43.9 [28.3, 56.7] | -8.6 [-31.2, 7.2] |
| mass, function dsh | 14 | 6 | 15.0 [12.0, 21.7] | 18.0 [12.5, 29.6] | 25.2 [19.3, 63.5] | 2.9 [-14.6, 14.4] |
| mass, function d | 14 | 6 | 15.6 [6.9, 19.6] | 17.6 [10.7, 31.8] | 25.9 [17.6, 75.5] | 3.6 [-5.9, 18.5] |
| mass, function s | 14 | 6 | 26.3 [18.4, 35.2] | 25.8 [19.4, 33.6] | 38.9 [35.2, 47.6] | -13.0 [-34.5, 22.7] |
| kcal E0, function dsh | 14 | 6 | 14.4 [8.3, 22.0] | 16.5 [9.7, 29.1] | 26.7 [18.5, 63.5] | -3.4 [-21.9, 5.1] |
| kcal E0, function d | 14 | 6 | 12.6 [8.8, 19.6] | 16.5 [9.6, 31.3] | 23.1 [14.9, 75.5] | -4.6 [-14.0, 7.1] |
| kcal E0, function s | 14 | 6 | 23.2 [10.7, 40.1] | 25.0 [16.4, 35.9] | 41.7 [31.4, 47.6] | -17.8 [-40.1, 7.0] |
| kcal E1, function dsh | 14 | 6 | 14.9 [11.5, 18.6] | 17.2 [11.7, 28.4] | 25.2 [17.5, 63.5] | 4.4 [-14.6, 14.4] |
| kcal E1, function d | 14 | 6 | 13.6 [6.9, 19.6] | 17.0 [10.3, 30.9] | 23.5 [17.4, 75.5] | 4.8 [-5.9, 16.3] |
| kcal E1, function s | 14 | 6 | 25.1 [18.2, 35.2] | 26.0 [19.3, 33.7] | 38.9 [35.2, 47.6] | -13.5 [-34.5, 22.7] |

## V. Other volume paths (ground-truth masks, capture T0)

### V plane ip

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| volume (plane) | 20 | 9 | 4.2 [1.8, 25.2] | 10.4 [4.1, 18.6] | 31.2 [9.1, 35.2] | -0.3 [-5.3, 25.2] |
| mass, shipped chain (gate path) | 20 | 9 | 18.6 [6.3, 44.1] | 22.4 [12.0, 36.0] | 52.9 [24.3, 60.9] | 2.7 [-11.9, 44.1] |
| kcal, shipped chain (gate path) | 19 | 9 | 25.6 [14.5, 34.3] | 24.3 [16.5, 32.1] | 40.4 [34.1, 52.3] | -1.3 [-20.7, 34.0] |
| mass, function dsh | 20 | 9 | 10.7 [7.3, 17.6] | 14.8 [8.9, 22.5] | 31.2 [14.2, 54.2] | -1.3 [-8.6, 17.6] |
| mass, function d | 20 | 9 | 9.9 [3.3, 19.3] | 14.8 [8.0, 23.7] | 29.6 [14.9, 65.5] | 0.8 [-7.6, 16.1] |
| mass, function s | 20 | 9 | 16.1 [7.7, 30.7] | 20.7 [12.4, 29.5] | 41.4 [30.0, 46.5] | -8.6 [-16.8, 30.5] |
| kcal E0, function dsh | 19 | 9 | 14.1 [8.1, 21.2] | 15.1 [10.5, 22.4] | 25.0 [17.7, 54.2] | -3.0 [-18.0, 8.6] |
| kcal E0, function d | 19 | 9 | 11.0 [8.5, 18.7] | 14.3 [9.0, 23.5] | 23.6 [13.8, 65.5] | -1.1 [-10.7, 9.0] |
| kcal E0, function s | 19 | 9 | 22.1 [17.9, 36.5] | 23.5 [17.9, 29.5] | 38.1 [26.2, 46.5] | -17.9 [-25.1, 13.8] |
| kcal E1, function dsh | 19 | 9 | 11.3 [8.4, 30.9] | 18.5 [10.7, 28.3] | 40.5 [14.2, 54.2] | 3.9 [-7.8, 27.7] |
| kcal E1, function d | 19 | 9 | 12.3 [7.6, 29.3] | 18.3 [9.8, 29.0] | 39.0 [17.0, 65.5] | 9.5 [-2.4, 26.2] |
| kcal E1, function s | 19 | 9 | 30.5 [12.8, 41.0] | 26.1 [17.3, 34.8] | 45.1 [32.0, 50.7] | -7.9 [-17.9, 39.2] |

### V plane v3b

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| volume (plane) | 20 | 9 | 4.6 [2.8, 11.1] | 8.7 [4.0, 15.2] | 22.5 [7.1, 39.3] | -1.9 [-4.6, 11.1] |
| mass, shipped chain (gate path) | 20 | 9 | 21.0 [9.5, 25.9] | 20.6 [13.9, 28.4] | 39.0 [26.1, 56.7] | 5.4 [-23.8, 20.3] |
| kcal, shipped chain (gate path) | 19 | 9 | 19.9 [6.5, 36.1] | 21.5 [13.2, 31.7] | 42.5 [31.2, 56.7] | -1.6 [-30.4, 11.4] |
| mass, function dsh | 20 | 9 | 10.7 [5.6, 15.0] | 13.5 [8.4, 21.1] | 24.2 [19.2, 60.3] | -1.6 [-8.0, 8.4] |
| mass, function d | 20 | 9 | 11.6 [4.9, 15.5] | 13.2 [7.6, 22.3] | 22.0 [15.0, 72.0] | -1.4 [-4.1, 9.9] |
| mass, function s | 20 | 9 | 18.1 [7.4, 33.8] | 20.1 [12.6, 27.9] | 38.6 [29.1, 44.7] | -8.0 [-22.7, 19.7] |
| kcal E0, function dsh | 19 | 9 | 13.1 [6.4, 21.1] | 15.6 [10.4, 23.8] | 26.9 [18.9, 60.3] | -5.5 [-17.5, 8.9] |
| kcal E0, function d | 19 | 9 | 13.0 [8.4, 17.1] | 15.1 [9.8, 24.6] | 22.1 [17.6, 72.0] | -5.2 [-16.2, 9.2] |
| kcal E0, function s | 19 | 9 | 21.4 [14.4, 38.2] | 23.2 [16.7, 31.0] | 41.8 [25.1, 44.7] | -16.5 [-30.4, 10.5] |
| kcal E1, function dsh | 19 | 9 | 13.7 [5.3, 24.0] | 17.6 [9.7, 29.1] | 45.2 [19.5, 60.3] | -0.8 [-3.5, 14.2] |
| kcal E1, function d | 19 | 9 | 12.8 [4.1, 21.8] | 17.1 [8.8, 29.4] | 43.6 [15.5, 72.0] | 1.8 [-3.2, 15.1] |
| kcal E1, function s | 19 | 9 | 24.5 [12.3, 38.6] | 25.7 [17.0, 35.1] | 45.4 [35.4, 55.4] | -7.9 [-22.7, 26.7] |

### V stock ip

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| volume (stock) | 20 | 9 | 11.7 [9.3, 38.3] | 17.5 [9.6, 28.8] | 46.7 [16.3, 49.3] | 11.7 [8.7, 38.3] |
| mass, shipped chain (gate path) | 20 | 9 | 18.6 [6.3, 44.1] | 22.4 [12.0, 36.0] | 52.9 [24.3, 60.9] | 2.7 [-11.9, 44.1] |
| kcal, shipped chain (gate path) | 19 | 9 | 25.6 [14.5, 34.3] | 24.3 [16.5, 32.1] | 40.4 [34.1, 52.3] | -1.3 [-20.7, 34.0] |
| mass, function dsh | 20 | 9 | 15.6 [5.4, 29.8] | 20.6 [10.7, 32.3] | 45.8 [22.5, 68.7] | 12.4 [-0.2, 29.8] |
| mass, function d | 20 | 9 | 15.9 [7.5, 28.2] | 22.3 [12.5, 34.8] | 44.8 [25.6, 81.0] | 14.6 [5.3, 28.2] |
| mass, function s | 20 | 9 | 18.6 [6.3, 44.1] | 22.4 [12.0, 36.0] | 52.9 [24.3, 60.9] | 2.7 [-11.9, 44.1] |
| kcal E0, function dsh | 19 | 9 | 15.6 [11.2, 28.4] | 21.0 [14.4, 30.3] | 33.3 [20.4, 68.7] | 11.6 [-10.0, 27.0] |
| kcal E0, function d | 19 | 9 | 16.2 [11.9, 26.9] | 21.0 [13.1, 32.1] | 33.7 [21.6, 81.0] | 11.9 [-1.7, 25.5] |
| kcal E0, function s | 19 | 9 | 25.6 [14.5, 34.3] | 24.3 [16.5, 32.1] | 40.4 [34.1, 52.3] | -1.3 [-20.7, 34.0] |
| kcal E1, function dsh | 19 | 9 | 19.3 [2.3, 43.6] | 26.3 [13.3, 41.3] | 66.6 [27.0, 68.7] | 17.1 [-0.9, 43.6] |
| kcal E1, function d | 19 | 9 | 22.5 [9.1, 44.0] | 28.1 [15.9, 43.4] | 64.9 [35.0, 81.0] | 17.4 [7.5, 44.0] |
| kcal E1, function s | 19 | 9 | 24.0 [3.8, 52.3] | 28.1 [13.3, 44.6] | 63.0 [28.6, 71.8] | 0.3 [-11.9, 52.3] |

### V stock v3b

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| volume (stock) | 20 | 9 | 10.5 [8.2, 15.7] | 13.6 [9.4, 20.0] | 23.7 [12.9, 50.8] | 10.4 [6.0, 15.7] |
| mass, shipped chain (gate path) | 20 | 9 | 21.0 [9.5, 25.9] | 20.6 [13.9, 28.4] | 39.0 [26.1, 56.7] | 5.4 [-23.8, 20.3] |
| kcal, shipped chain (gate path) | 19 | 9 | 19.9 [6.5, 36.1] | 21.5 [13.2, 31.7] | 42.5 [31.2, 56.7] | -1.6 [-30.4, 11.4] |
| mass, function dsh | 20 | 9 | 15.3 [10.1, 19.9] | 18.1 [12.3, 27.5] | 30.1 [20.2, 73.6] | 9.8 [-0.7, 16.3] |
| mass, function d | 20 | 9 | 13.1 [9.3, 20.0] | 18.7 [12.2, 30.0] | 31.4 [21.0, 86.3] | 10.9 [7.3, 14.9] |
| mass, function s | 20 | 9 | 21.0 [9.5, 25.9] | 20.6 [13.9, 28.4] | 39.0 [26.1, 56.7] | 5.4 [-23.8, 20.3] |
| kcal E0, function dsh | 19 | 9 | 12.1 [9.2, 31.6] | 19.3 [12.4, 29.7] | 36.8 [19.4, 73.6] | 0.4 [-9.2, 20.6] |
| kcal E0, function d | 19 | 9 | 13.0 [8.6, 28.0] | 19.3 [11.5, 31.3] | 37.7 [17.5, 86.3] | 0.0 [-7.4, 20.4] |
| kcal E0, function s | 19 | 9 | 19.9 [6.5, 36.1] | 21.5 [13.2, 31.7] | 42.5 [31.2, 56.7] | -1.6 [-30.4, 11.4] |
| kcal E1, function dsh | 19 | 9 | 15.4 [11.5, 28.5] | 24.0 [13.7, 40.3] | 69.4 [22.9, 75.8] | 12.9 [-0.7, 28.5] |
| kcal E1, function d | 19 | 9 | 13.7 [9.7, 30.1] | 24.6 [13.7, 41.4] | 68.0 [23.7, 86.3] | 13.3 [8.3, 30.1] |
| kcal E1, function s | 19 | 9 | 23.8 [10.2, 38.6] | 26.7 [15.5, 42.1] | 60.2 [34.4, 78.8] | 3.1 [-23.8, 27.8] |

## C. Other captures (ground-truth masks, path blend)

### C T2 ip

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| volume (blend) | 20 | 9 | 6.7 [2.6, 13.2] | 9.4 [4.8, 14.9] | 22.6 [9.1, 31.2] | -0.4 [-7.4, 13.2] |
| mass, shipped chain (gate path) | 20 | 9 | 11.9 [8.6, 23.7] | 17.5 [12.4, 22.8] | 36.4 [23.3, 42.4] | -6.1 [-13.5, 11.7] |
| kcal, shipped chain (gate path) | 19 | 9 | 22.1 [10.1, 22.9] | 19.7 [14.1, 25.4] | 37.7 [23.1, 42.4] | -8.1 [-22.1, 10.1] |
| mass, function dsh | 20 | 9 | 12.3 [4.7, 15.3] | 13.4 [8.6, 19.6] | 27.0 [14.3, 48.1] | -0.9 [-11.2, 10.5] |
| mass, function d | 20 | 9 | 11.6 [5.3, 15.8] | 13.8 [8.4, 21.4] | 25.4 [15.3, 59.0] | 0.7 [-11.2, 11.1] |
| mass, function s | 20 | 9 | 15.8 [9.4, 27.0] | 18.8 [12.4, 25.3] | 35.0 [26.9, 41.1] | -11.3 [-16.9, 21.9] |
| kcal E0, function dsh | 19 | 9 | 12.8 [6.6, 21.7] | 14.3 [9.2, 21.5] | 26.9 [16.7, 48.1] | -3.8 [-17.3, 9.8] |
| kcal E0, function d | 19 | 9 | 11.9 [5.3, 20.9] | 14.0 [8.5, 22.5] | 25.7 [13.9, 59.0] | -1.6 [-13.1, 8.5] |
| kcal E0, function s | 19 | 9 | 22.4 [12.2, 33.2] | 21.7 [16.0, 28.0] | 37.4 [25.8, 41.1] | -14.2 [-25.9, 10.8] |
| kcal E1, function dsh | 19 | 9 | 13.8 [10.5, 27.0] | 17.1 [10.5, 26.4] | 41.7 [14.4, 48.1] | 3.7 [-11.2, 14.5] |
| kcal E1, function d | 19 | 9 | 12.8 [8.5, 25.4] | 17.6 [10.7, 27.6] | 40.2 [17.5, 59.0] | 9.1 [-5.7, 18.1] |
| kcal E1, function s | 19 | 9 | 21.9 [14.0, 33.7] | 24.1 [16.9, 32.0] | 41.9 [30.5, 49.1] | -11.3 [-16.9, 27.1] |

### C T2 v3b

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| volume (blend) | 20 | 9 | 8.4 [4.3, 11.0] | 9.3 [6.6, 13.0] | 16.1 [12.3, 25.0] | -4.6 [-10.2, 1.8] |
| mass, shipped chain (gate path) | 20 | 9 | 15.8 [6.6, 36.4] | 21.9 [13.9, 31.1] | 42.7 [29.3, 61.7] | -13.5 [-36.4, 2.8] |
| kcal, shipped chain (gate path) | 19 | 9 | 29.2 [12.4, 42.8] | 28.6 [20.6, 36.6] | 47.9 [37.3, 61.7] | -17.6 [-42.8, -3.2] |
| mass, function dsh | 20 | 9 | 8.9 [4.3, 20.9] | 12.7 [7.6, 20.5] | 32.4 [15.4, 43.7] | -4.2 [-10.3, 0.5] |
| mass, function d | 20 | 9 | 7.6 [4.2, 17.5] | 12.4 [7.0, 20.8] | 28.8 [12.8, 54.3] | -3.8 [-9.3, -0.7] |
| mass, function s | 20 | 9 | 14.6 [7.8, 29.8] | 18.5 [11.4, 27.1] | 39.2 [18.9, 48.3] | -8.4 [-28.2, 3.9] |
| kcal E0, function dsh | 19 | 9 | 17.4 [8.7, 26.8] | 19.2 [13.5, 25.8] | 33.5 [25.5, 43.7] | -9.5 [-18.5, 3.1] |
| kcal E0, function d | 19 | 9 | 18.2 [7.3, 21.9] | 18.1 [12.1, 25.5] | 30.7 [23.7, 54.3] | -10.3 [-18.5, 2.5] |
| kcal E0, function s | 19 | 9 | 18.6 [16.4, 35.3] | 23.8 [16.2, 32.7] | 44.1 [26.0, 52.7] | -17.0 [-35.3, -6.0] |
| kcal E1, function dsh | 19 | 9 | 8.1 [4.3, 32.3] | 17.3 [8.7, 29.3] | 44.1 [20.2, 58.5] | -4.0 [-8.1, 7.7] |
| kcal E1, function d | 19 | 9 | 6.5 [3.6, 26.1] | 16.6 [7.9, 29.2] | 45.8 [17.4, 57.5] | -3.6 [-6.5, 11.2] |
| kcal E1, function s | 19 | 9 | 16.4 [7.8, 38.6] | 24.2 [14.7, 35.6] | 48.7 [29.8, 61.2] | -11.4 [-28.2, 7.8] |

### C T6 ip

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| volume (blend) | 20 | 9 | 9.5 [4.4, 14.4] | 10.4 [6.8, 14.3] | 20.1 [11.9, 22.2] | -5.2 [-12.1, 3.0] |
| mass, shipped chain (gate path) | 20 | 9 | 11.5 [8.1, 17.2] | 16.8 [11.8, 22.1] | 35.6 [17.3, 57.1] | -6.3 [-16.0, 5.9] |
| kcal, shipped chain (gate path) | 19 | 9 | 22.3 [11.1, 25.5] | 21.3 [15.6, 26.8] | 37.5 [27.5, 42.0] | -12.5 [-24.3, 2.2] |
| mass, function dsh | 20 | 9 | 14.2 [6.4, 18.4] | 13.8 [9.9, 18.8] | 23.4 [18.4, 38.1] | -5.9 [-18.3, 1.3] |
| mass, function d | 20 | 9 | 12.8 [8.3, 18.7] | 14.7 [10.3, 20.8] | 23.2 [16.4, 48.2] | -5.3 [-15.1, 6.8] |
| mass, function s | 20 | 9 | 18.2 [10.5, 24.5] | 18.9 [13.6, 24.1] | 35.3 [23.1, 44.4] | -17.7 [-20.0, 3.3] |
| kcal E0, function dsh | 19 | 9 | 11.3 [9.1, 27.5] | 15.9 [11.2, 22.4] | 32.1 [21.1, 38.1] | -9.6 [-18.8, 1.0] |
| kcal E0, function d | 19 | 9 | 12.7 [8.5, 24.5] | 15.1 [9.8, 22.7] | 31.0 [19.8, 48.2] | -3.9 [-19.4, -0.2] |
| kcal E0, function s | 19 | 9 | 19.4 [11.0, 30.7] | 21.6 [13.9, 29.6] | 42.0 [26.0, 44.4] | -17.9 [-30.7, -1.9] |
| kcal E1, function dsh | 19 | 9 | 13.6 [6.4, 24.3] | 15.6 [10.5, 22.9] | 33.0 [19.6, 39.6] | -1.6 [-11.7, 13.6] |
| kcal E1, function d | 19 | 9 | 13.0 [8.8, 22.5] | 16.4 [11.0, 24.2] | 31.5 [16.7, 48.2] | 0.1 [-10.0, 16.4] |
| kcal E1, function s | 19 | 9 | 18.9 [16.4, 30.2] | 22.5 [16.8, 28.9] | 39.8 [29.1, 44.4] | -17.9 [-20.6, 12.6] |

### C T6 v3b

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| volume (blend) | 20 | 9 | 9.5 [7.8, 15.2] | 14.1 [8.9, 23.3] | 18.3 [13.7, 85.3] | -7.4 [-8.6, -1.0] |
| mass, shipped chain (gate path) | 20 | 9 | 25.8 [10.1, 34.6] | 25.4 [15.6, 35.0] | 49.1 [28.9, 75.1] | -15.0 [-27.8, 0.7] |
| kcal, shipped chain (gate path) | 19 | 9 | 26.8 [18.6, 34.3] | 31.8 [23.6, 39.1] | 57.4 [32.7, 78.3] | -22.6 [-33.3, -13.0] |
| mass, function dsh | 20 | 9 | 12.5 [8.5, 21.7] | 17.5 [11.2, 26.2] | 28.1 [19.7, 86.2] | -8.4 [-13.5, -2.3] |
| mass, function d | 20 | 9 | 11.1 [9.4, 23.6] | 17.7 [10.7, 26.9] | 26.6 [19.3, 86.4] | -8.3 [-11.1, -1.6] |
| mass, function s | 20 | 9 | 22.0 [11.4, 23.8] | 23.6 [16.2, 30.7] | 39.8 [24.3, 84.7] | -17.4 [-23.8, -8.4] |
| kcal E0, function dsh | 19 | 9 | 16.0 [11.8, 25.9] | 22.9 [16.4, 30.6] | 35.5 [25.9, 88.0] | -11.8 [-22.7, 0.7] |
| kcal E0, function d | 19 | 9 | 17.3 [10.8, 24.6] | 21.6 [14.0, 30.7] | 38.9 [24.6, 88.1] | -10.8 [-22.7, 2.1] |
| kcal E0, function s | 19 | 9 | 24.5 [21.0, 31.0] | 29.3 [23.4, 34.4] | 43.4 [34.5, 86.7] | -22.8 [-31.0, -12.7] |
| kcal E1, function dsh | 19 | 9 | 11.6 [9.4, 27.4] | 22.3 [11.9, 34.5] | 48.5 [24.0, 86.2] | -8.3 [-11.1, 10.3] |
| kcal E1, function d | 19 | 9 | 10.1 [9.0, 24.6] | 22.3 [11.5, 34.8] | 50.9 [23.1, 86.4] | -7.2 [-9.4, 11.7] |
| kcal E1, function s | 19 | 9 | 21.9 [15.7, 37.0] | 29.8 [20.6, 39.4] | 53.0 [32.5, 84.7] | -19.6 [-23.8, -8.4] |

## M. SAM masks (second line; rows named `food` are priced with the true category by the function)

### M sam T0 ip blend

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| volume (blend) | 20 | 9 | 6.2 [1.6, 28.4] | 12.2 [5.2, 21.6] | 34.9 [9.0, 37.1] | 1.0 [-6.5, 28.4] |
| mass, shipped chain (gate path) | 20 | 9 | 21.3 [5.6, 43.8] | 25.2 [15.1, 37.2] | 58.1 [32.2, 71.5] | -1.5 [-11.9, 43.8] |
| kcal, shipped chain (gate path) | 19 | 9 | 25.3 [13.6, 37.7] | 40.9 [16.9, 82.5] | 59.4 [33.6, 271.6] | -2.4 [-17.7, 37.7] |
| mass, function dsh | 20 | 9 | 14.1 [6.6, 25.9] | 16.4 [9.8, 25.3] | 32.1 [16.0, 55.5] | -2.0 [-6.7, 20.6] |
| mass, function d | 20 | 9 | 12.7 [4.8, 27.2] | 17.0 [9.7, 26.7] | 31.0 [20.5, 66.9] | 2.5 [-6.6, 19.1] |
| mass, function s | 20 | 9 | 19.8 [6.8, 33.8] | 21.8 [13.7, 31.4] | 44.8 [29.5, 46.7] | -8.4 [-27.0, 33.8] |
| kcal E0, function dsh | 19 | 9 | 14.7 [13.0, 20.6] | 17.3 [12.6, 25.3] | 32.5 [18.6, 55.5] | -1.5 [-20.5, 13.2] |
| kcal E0, function d | 19 | 9 | 13.6 [9.3, 20.5] | 16.7 [11.0, 26.4] | 30.8 [17.8, 66.9] | 0.5 [-18.4, 12.6] |
| kcal E0, function s | 19 | 9 | 22.0 [20.1, 34.2] | 25.0 [20.1, 30.3] | 38.0 [28.6, 44.7] | -20.4 [-33.3, 16.8] |
| kcal E1, function dsh | 19 | 9 | 13.9 [8.0, 32.0] | 20.9 [12.4, 31.7] | 45.7 [28.0, 55.5] | 4.9 [-6.7, 31.6] |
| kcal E1, function d | 19 | 9 | 17.8 [7.0, 31.0] | 21.5 [12.8, 32.8] | 44.2 [27.5, 66.9] | 10.6 [-6.7, 30.1] |
| kcal E1, function s | 19 | 9 | 29.5 [13.1, 44.7] | 27.7 [18.5, 37.5] | 47.2 [31.9, 53.7] | -11.5 [-27.0, 40.4] |

### M sam T0 v3b blend

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| volume (blend) | 20 | 9 | 5.0 [2.0, 10.8] | 9.4 [3.9, 17.0] | 29.7 [6.6, 39.6] | 1.3 [-0.9, 10.8] |
| mass, shipped chain (gate path) | 20 | 9 | 22.4 [9.6, 30.7] | 24.3 [18.6, 30.2] | 41.3 [36.7, 76.3] | -0.7 [-23.9, 14.9] |
| kcal, shipped chain (gate path) | 19 | 9 | 23.0 [6.1, 42.0] | 40.1 [13.9, 86.1] | 70.1 [35.4, 262.8] | -1.5 [-25.2, 23.0] |
| mass, function dsh | 20 | 9 | 11.4 [4.9, 20.3] | 14.2 [8.7, 22.9] | 25.9 [15.4, 60.6] | 0.6 [-7.5, 9.7] |
| mass, function d | 20 | 9 | 10.5 [4.2, 18.6] | 13.9 [7.6, 24.2] | 25.5 [15.1, 72.4] | 1.8 [-0.5, 10.4] |
| mass, function s | 20 | 9 | 21.0 [6.7, 30.7] | 20.3 [13.0, 28.2] | 36.0 [32.4, 45.0] | -7.7 [-29.0, 19.4] |
| kcal E0, function dsh | 19 | 9 | 14.1 [9.2, 18.7] | 16.3 [10.9, 25.3] | 28.9 [18.7, 60.6] | -5.8 [-15.4, 9.2] |
| kcal E0, function d | 19 | 9 | 13.7 [7.9, 18.3] | 16.1 [10.3, 26.5] | 25.8 [16.7, 72.4] | -6.9 [-14.1, 11.5] |
| kcal E0, function s | 19 | 9 | 21.3 [14.2, 35.4] | 23.5 [17.3, 31.2] | 40.2 [29.6, 45.0] | -14.2 [-35.1, 11.6] |
| kcal E1, function dsh | 19 | 9 | 14.0 [8.1, 31.7] | 18.8 [10.5, 31.2] | 51.0 [19.3, 60.6] | 0.8 [-7.5, 15.4] |
| kcal E1, function d | 19 | 9 | 13.9 [5.6, 31.6] | 18.7 [9.8, 32.1] | 49.4 [18.4, 72.4] | 2.5 [0.8, 18.4] |
| kcal E1, function s | 19 | 9 | 28.1 [14.1, 35.7] | 26.2 [17.4, 36.6] | 46.9 [34.7, 56.0] | -10.3 [-29.0, 28.1] |

## X. Second line with the 2 objects of suspect weight (ground-truth masks, capture T0, path blend)

### X incl. suspect ip

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| volume (blend) | 22 | 11 | 5.7 [1.9, 28.4] | 12.0 [4.9, 21.2] | 36.9 [7.2, 44.2] | 1.9 [-1.5, 28.4] |
| mass, shipped chain (gate path) | 22 | 11 | 18.9 [6.3, 44.1] | 31.6 [15.7, 55.8] | 58.2 [28.6, 193.6] | 5.8 [-3.6, 44.1] |
| kcal, shipped chain (gate path) | 21 | 11 | 30.6 [15.5, 38.4] | 33.8 [20.2, 57.3] | 52.3 [35.7, 193.6] | 1.7 [-15.5, 34.3] |
| mass, function dsh | 22 | 11 | 13.8 [6.0, 32.0] | 24.5 [12.0, 45.0] | 55.3 [15.0, 150.1] | 5.4 [-6.0, 22.3] |
| mass, function d | 22 | 11 | 12.3 [5.6, 30.4] | 25.1 [11.8, 46.3] | 65.6 [21.2, 148.6] | 5.4 [-3.4, 26.9] |
| mass, function s | 22 | 11 | 19.1 [6.0, 39.8] | 27.7 [15.1, 46.7] | 45.7 [30.3, 158.8] | -5.7 [-12.6, 33.8] |
| kcal E0, function dsh | 21 | 11 | 15.9 [13.0, 19.9] | 25.3 [13.6, 46.3] | 57.7 [19.8, 150.1] | 2.7 [-15.3, 15.9] |
| kcal E0, function d | 21 | 11 | 13.7 [9.1, 20.2] | 25.4 [12.8, 47.7] | 69.3 [18.9, 148.6] | 3.8 [-6.7, 15.4] |
| kcal E0, function s | 21 | 11 | 21.7 [19.8, 35.7] | 30.5 [19.9, 49.0] | 42.4 [35.1, 158.8] | -10.6 [-20.8, 21.7] |
| kcal E1, function dsh | 21 | 11 | 14.1 [8.2, 45.0] | 29.1 [15.7, 50.3] | 57.7 [32.7, 150.1] | 11.4 [-5.8, 45.0] |
| kcal E1, function d | 21 | 11 | 19.0 [6.0, 43.3] | 29.8 [15.8, 51.7] | 69.3 [30.7, 148.6] | 14.4 [2.1, 43.3] |
| kcal E1, function s | 21 | 11 | 30.2 [11.0, 45.2] | 33.3 [19.9, 52.5] | 49.9 [40.0, 158.8] | -5.9 [-14.1, 42.4] |

### X incl. suspect v3b

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| volume (blend) | 22 | 11 | 5.5 [3.2, 9.9] | 9.9 [4.9, 16.9] | 29.9 [7.0, 42.1] | 1.2 [-2.3, 9.9] |
| mass, shipped chain (gate path) | 22 | 11 | 22.6 [10.2, 31.2] | 28.0 [16.6, 47.2] | 44.4 [34.0, 157.8] | 7.9 [-6.1, 23.5] |
| kcal, shipped chain (gate path) | 21 | 11 | 23.9 [8.7, 38.1] | 29.1 [16.6, 49.6] | 44.8 [38.7, 157.8] | -0.2 [-17.7, 36.1] |
| mass, function dsh | 22 | 11 | 13.2 [8.0, 21.7] | 21.4 [11.1, 39.1] | 59.8 [20.0, 124.0] | 2.8 [-3.9, 14.4] |
| mass, function d | 22 | 11 | 10.8 [6.4, 19.6] | 21.5 [10.3, 40.1] | 70.6 [18.2, 122.6] | 2.3 [-0.7, 15.0] |
| mass, function s | 22 | 11 | 20.7 [7.2, 34.5] | 25.2 [14.6, 40.8] | 39.6 [34.8, 131.8] | -2.3 [-14.0, 18.4] |
| kcal E0, function dsh | 21 | 11 | 15.4 [10.4, 22.7] | 23.6 [13.2, 41.7] | 63.5 [22.6, 124.0] | -0.3 [-14.1, 16.6] |
| kcal E0, function d | 21 | 11 | 14.8 [9.1, 19.6] | 24.0 [13.1, 43.2] | 75.5 [19.6, 122.6] | -1.5 [-14.0, 15.3] |
| kcal E0, function s | 21 | 11 | 22.6 [14.0, 36.5] | 28.3 [18.1, 44.5] | 42.2 [32.3, 131.8] | -9.9 [-23.2, 20.6] |
| kcal E1, function dsh | 21 | 11 | 15.3 [9.2, 49.2] | 26.0 [14.0, 45.1] | 63.5 [22.0, 124.0] | 7.1 [-1.1, 49.2] |
| kcal E1, function d | 21 | 11 | 14.2 [5.9, 47.4] | 26.1 [13.4, 46.3] | 75.5 [19.6, 122.6] | 5.9 [0.7, 47.4] |
| kcal E1, function s | 21 | 11 | 27.0 [11.2, 37.9] | 30.8 [19.0, 47.4] | 54.3 [35.7, 131.8] | -0.8 [-18.5, 33.5] |

## R. Range coverage on these rows (ground-truth masks, capture T0, path blend)

The half-width combines the volume log-errors of all scored DEV items of the cell (volume truth only, no weight) with the residuals of the row's source by convolution (independence assumed); the 20 items cannot resolve a coverage to better than about 10 points.

| sensor | quantity | residual source | n items | h volume only | h of this stage | h combined | range of a value v | covered | share % |
|---|---|---|---|---|---|---|---|---|---|
| ip | kcal | row | 19 | 0.250 | 0.273 | 0.335 | [0.72 v, 1.40 v] | 17 | 89.5 |
| ip | mass | row | 20 | 0.250 | 0.154 | 0.272 | [0.76 v, 1.31 v] | 16 | 80.0 |
| v3b | kcal | row | 19 | 0.178 | 0.273 | 0.330 | [0.72 v, 1.39 v] | 17 | 89.5 |
| v3b | mass | row | 20 | 0.178 | 0.154 | 0.254 | [0.78 v, 1.29 v] | 19 | 95.0 |
