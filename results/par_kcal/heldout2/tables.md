# PAR/kcal: one scoring of the frozen versions 1 and 2 on held-out pool meshes at true volume (amendment A5)

Mode: real.  Objects in the list: 102; scored: 102; left out (no weight or no volume): 0; categories 30, families 24.  Intervals: 95 % percentile bootstrap over whole families, 10000 resamples, seed 20261205; a cell with fewer than 5 families is printed and marked as not assessed (no word).

## Row status and populations

| status | n objects |
|---|---|
| R12 | 0 |
| R2 | 22 |
| R0 | 80 |
| R1 | 0 |

| population | n objects | n families | R12 | R2 | R0 | R1 |
|---|---|---|---|---|---|---|
| mass-ok objects (no cat_density flag) | 97 | 23 | 0 | 21 | 76 | 0 |
| all weighed objects | 102 | 24 | 0 | 22 | 80 | 0 |
| objects without mass_suspect | 89 | 20 | 0 | 15 | 74 | 0 |
| objects with the cat_density flag | 5 | 4 | 0 | 1 | 4 | 0 |
| objects with mass_suspect | 13 | 10 | 0 | 7 | 6 | 0 |

## Primary endpoints

| endpoint | what | value |
|---|---|---|
| Q1 | F2, median APE of the mass, mass-ok objects of R12 and R2 | 8.2 [2.4, 25.8] (n 21, 8 fam) |
| Q1 | S on the same objects | 12.3 [2.2, 24.6] (n 21, 8 fam) |
| Q1 | F2 minus S, same objects | median of per-object APE differences -2.11 [-9.21, 1.02]; difference of medians -4.11 [-13.89, 7.64] (n 21, 8 fam); word: NO RESOLVABLE DIFFERENCE |
| Q2 | F1, median APE of the mass, mass-ok objects of R12 | - |
| Q2 | S on the same objects | - |
| Q2 | F1 minus S, same objects | - |
| Q3 | F2, share of the mass-ok objects whose sheet weight lies inside the 80 % mass range | 69.1 % [54.6, 80.6] (67 of 97, 23 fam, h ) |
| Q3 | F1, the same | 67.0 % [51.8, 80.7] (65 of 97, 23 fam, h 0.260) |
| NEW FOOD | S on the R0 objects, mass-ok (primary) | 18.8 [11.4, 26.8] (n 76, 16 fam) |
| NEW FOOD | S on the R0 objects, all weighed | 19.4 [11.9, 28.0] (n 80, 17 fam) |

Declared before any value was read (A5 item 6): Counts: most of the 102 objects belong to categories that have a row (R12 or R2); the planner does not know the split. Q1: F2 between 5 and 9 %, S on the same objects between 9 and 14 %, the paired difference BETTER if at least 12 families are in the cell. Q2: F1 between 5 and 9 %, BETTER against S. Q3: between 68 and 82 % for F2. NEW FOOD by S: between 8 and 14 % if the cell has at least 10 objects. (A5 item 6, written before any value was read)

Mechanical comparison (the reading is the planner's):

- counts_most_have_a_row: {"n_objects": 102, "n_R12_or_R2": 22, "holds": false}
- Q1_F2_between_5_and_9: {"value": 8.165350165272711, "holds": true}
- Q1_S_between_9_and_14: {"value": 12.276695114379944, "holds": true}
- Q1_paired_BETTER_if_12_families: {"n_fam": 8, "word": "NO RESOLVABLE DIFFERENCE", "applies": false, "holds": null}
- Q2_F1_between_5_and_9: {"value": null, "holds": null}
- Q2_paired_BETTER: {"word": null, "holds": null}
- Q3_F2_between_68_and_82_percent: {"value_percent": 69.0721649484536, "holds": true}
- NEW_FOOD_S_between_8_and_14_if_10_objects: {"n": 76, "value": 18.774526859185876, "applies": true, "holds": false}

## Line `mass_primary`: mass, mass-ok objects (primary line)

Measure mass:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 97 | 23 | 17.6 [10.9, 24.4] | 23.7 [16.8, 32.5] | 64.1 [32.4, 78.3] | -2.6 [-15.9, 4.9] |
| all, F1 | 97 | 23 | 17.6 [10.9, 24.4] | 23.7 [16.8, 32.5] | 64.1 [32.4, 78.3] | -2.6 [-15.9, 4.9] |
| all, F2 | 97 | 23 | 17.5 [10.6, 25.0] | 22.9 [16.0, 32.0] | 62.0 [31.4, 78.3] | -1.8 [-10.0, 5.4] |
| seen, S | 21 | 8 | 12.3 [2.2, 24.6] | 18.2 [6.7, 27.6] | 42.2 [17.8, 63.8] | 1.4 [-20.0, 9.8] |
| seen, F1 | 21 | 8 | 12.3 [2.2, 24.6] | 18.2 [6.7, 27.6] | 42.2 [17.8, 63.8] | 1.4 [-20.0, 9.8] |
| seen, F2 | 21 | 8 | 8.2 [2.4, 25.8] | 14.9 [5.6, 23.9] | 30.8 [15.6, 60.4] | 2.7 [-1.7, 18.8] |
| R2, S | 21 | 8 | 12.3 [2.2, 24.6] | 18.2 [6.7, 27.6] | 42.2 [17.8, 63.8] | 1.4 [-20.0, 9.8] |
| R2, F2 | 21 | 8 | 8.2 [2.4, 25.8] | 14.9 [5.6, 23.9] | 30.8 [15.6, 60.4] | 2.7 [-1.7, 18.8] |
| R0, S | 76 | 16 | 18.8 [11.4, 26.8] | 25.2 [16.6, 36.4] | 65.2 [29.4, 85.8] | -5.9 [-17.6, 8.0] |


## Line `mass_all`: mass, all weighed objects (second line)

Measure mass:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 102 | 24 | 17.8 [11.4, 25.0] | 24.4 [17.8, 33.1] | 64.8 [33.9, 78.3] | -1.9 [-15.9, 5.1] |
| all, F1 | 102 | 24 | 17.8 [11.4, 25.0] | 24.4 [17.8, 33.1] | 64.8 [33.9, 78.3] | -1.9 [-15.9, 5.1] |
| all, F2 | 102 | 24 | 17.7 [10.9, 25.8] | 23.6 [17.0, 32.7] | 63.3 [33.4, 78.3] | -1.6 [-9.9, 5.9] |
| seen, S | 22 | 8 | 12.8 [2.2, 25.0] | 18.6 [6.7, 27.6] | 40.7 [18.0, 56.5] | 2.2 [-20.0, 9.8] |
| seen, F1 | 22 | 8 | 12.8 [2.2, 25.0] | 18.6 [6.7, 27.6] | 40.7 [18.0, 56.5] | 2.2 [-20.0, 9.8] |
| seen, F2 | 22 | 8 | 9.1 [2.4, 24.8] | 15.2 [5.6, 23.8] | 30.5 [16.2, 60.4] | 2.8 [-1.7, 18.8] |
| R2, S | 22 | 8 | 12.8 [2.2, 25.0] | 18.6 [6.7, 27.6] | 40.7 [18.0, 56.5] | 2.2 [-20.0, 9.8] |
| R2, F2 | 22 | 8 | 9.1 [2.4, 24.8] | 15.2 [5.6, 23.8] | 30.5 [16.2, 60.4] | 2.8 [-1.7, 18.8] |
| R0, S | 80 | 17 | 19.4 [11.9, 28.0] | 26.0 [17.9, 36.7] | 65.5 [33.4, 82.8] | -5.3 [-17.6, 9.1] |


## Line `mass_v1def`: mass, objects without mass_suspect (the definition of section 5, for comparison)

Measure mass:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 89 | 20 | 17.5 [10.9, 25.0] | 23.8 [16.3, 33.7] | 65.0 [29.2, 82.8] | -2.7 [-16.2, 5.2] |
| all, F1 | 89 | 20 | 17.5 [10.9, 25.0] | 23.8 [16.3, 33.7] | 65.0 [29.2, 82.8] | -2.7 [-16.2, 5.2] |
| all, F2 | 89 | 20 | 16.3 [10.0, 23.8] | 22.6 [15.0, 32.6] | 63.9 [26.2, 79.2] | -2.6 [-13.5, 4.8] |
| seen, S | 15 | 5 | 9.8 [1.7, 20.0] | 17.0 [5.3, 27.2] | 35.5 [6.8, 86.6] | 3.1 [-18.1, 9.8] |
| seen, F1 | 15 | 5 | 9.8 [1.7, 20.0] | 17.0 [5.3, 27.2] | 35.5 [6.8, 86.6] | 3.1 [-18.1, 9.8] |
| seen, F2 | 15 | 5 | 5.8 [1.8, 14.8] | 10.0 [1.8, 17.4] | 22.5 [2.7, 46.2] | 1.8 [-5.8, 8.2] |
| R2, S | 15 | 5 | 9.8 [1.7, 20.0] | 17.0 [5.3, 27.2] | 35.5 [6.8, 86.6] | 3.1 [-18.1, 9.8] |
| R2, F2 | 15 | 5 | 5.8 [1.8, 14.8] | 10.0 [1.8, 17.4] | 22.5 [2.7, 46.2] | 1.8 [-5.8, 8.2] |
| R0, S | 74 | 16 | 18.8 [11.4, 26.8] | 25.2 [16.4, 36.8] | 65.3 [26.4, 85.8] | -5.9 [-18.1, 7.5] |


## Line `mass_flagged`: mass, objects with the cat_density flag

Measure mass:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 5 | 4 (not assessed (fewer than 5 families)) | 42.5 [26.7, 66.0] | 38.3 [27.6, 56.2] | 61.4 [42.5, 66.0] | 26.7 [-42.5, 66.0] |
| all, F1 | 5 | 4 (not assessed (fewer than 5 families)) | 42.5 [26.7, 66.0] | 38.3 [27.6, 56.2] | 61.4 [42.5, 66.0] | 26.7 [-42.5, 66.0] |
| all, F2 | 5 | 4 (not assessed (fewer than 5 families)) | 42.5 [22.0, 66.0] | 37.3 [26.0, 55.0] | 61.4 [41.5, 66.0] | 22.0 [-42.5, 66.0] |
| seen, S | 1 | 1 (not assessed (fewer than 5 families)) | 26.7 [26.7, 26.7] | 26.7 [26.7, 26.7] | 26.7 [26.7, 26.7] | 26.7 [26.7, 26.7] |
| seen, F1 | 1 | 1 (not assessed (fewer than 5 families)) | 26.7 [26.7, 26.7] | 26.7 [26.7, 26.7] | 26.7 [26.7, 26.7] | 26.7 [26.7, 26.7] |
| seen, F2 | 1 | 1 (not assessed (fewer than 5 families)) | 22.0 [22.0, 22.0] | 22.0 [22.0, 22.0] | 22.0 [22.0, 22.0] | 22.0 [22.0, 22.0] |
| R2, S | 1 | 1 (not assessed (fewer than 5 families)) | 26.7 [26.7, 26.7] | 26.7 [26.7, 26.7] | 26.7 [26.7, 26.7] | 26.7 [26.7, 26.7] |
| R2, F2 | 1 | 1 (not assessed (fewer than 5 families)) | 22.0 [22.0, 22.0] | 22.0 [22.0, 22.0] | 22.0 [22.0, 22.0] | 22.0 [22.0, 22.0] |
| R0, S | 4 | 3 (not assessed (fewer than 5 families)) | 48.4 [28.1, 66.0] | 41.1 [28.1, 66.0] | 62.5 [42.5, 66.0] | 26.4 [-42.5, 66.0] |


## Line `kcal_primary`: kcal, objects without mass_suspect (primary line)

Measure kcal_e0:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 88 | 20 | 20.0 [16.1, 34.5] | 28.4 [20.8, 39.0] | 65.1 [42.7, 80.9] | -11.1 [-23.1, 1.6] |
| all, F1 | 88 | 20 | 20.0 [16.1, 34.5] | 28.4 [20.8, 39.0] | 65.1 [42.7, 80.9] | -11.1 [-23.1, 1.6] |
| all, F2 | 88 | 20 | 19.9 [15.9, 34.5] | 27.5 [19.4, 38.6] | 65.1 [42.7, 80.9] | -7.0 [-22.5, 2.2] |
| seen, S | 15 | 5 | 6.8 [1.7, 18.1] | 16.6 [4.9, 26.4] | 23.2 [6.8, 111.5] | 0.8 [-18.1, 5.5] |
| seen, F1 | 15 | 5 | 6.8 [1.7, 18.1] | 16.6 [4.9, 26.4] | 23.2 [6.8, 111.5] | 0.8 [-18.1, 5.5] |
| seen, F2 | 15 | 5 | 5.2 [2.4, 10.0] | 10.9 [2.8, 17.9] | 22.2 [3.0, 64.5] | 2.7 [-5.8, 8.2] |
| R2, S | 15 | 5 | 6.8 [1.7, 18.1] | 16.6 [4.9, 26.4] | 23.2 [6.8, 111.5] | 0.8 [-18.1, 5.5] |
| R2, F2 | 15 | 5 | 5.2 [2.4, 10.0] | 10.9 [2.8, 17.9] | 22.2 [3.0, 64.5] | 2.7 [-5.8, 8.2] |
| R0, S | 73 | 16 | 23.5 [17.9, 42.2] | 30.9 [21.7, 43.0] | 65.4 [42.8, 80.9] | -15.9 [-29.1, 3.5] |

Measure kcal_e1:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 88 | 20 | 20.0 [16.1, 34.5] | 28.6 [21.0, 39.0] | 65.1 [42.7, 80.9] | -11.1 [-23.1, 1.6] |
| all, F1 | 88 | 20 | 20.0 [16.1, 34.5] | 28.6 [21.0, 39.0] | 65.1 [42.7, 80.9] | -11.1 [-23.1, 1.6] |
| all, F2 | 88 | 20 | 19.9 [15.9, 34.5] | 27.6 [19.6, 38.6] | 65.1 [42.7, 80.9] | -7.0 [-22.5, 2.2] |
| seen, S | 15 | 5 | 6.8 [1.7, 18.1] | 17.5 [4.9, 28.1] | 23.2 [6.8, 123.5] | 0.8 [-18.1, 5.5] |
| seen, F1 | 15 | 5 | 6.8 [1.7, 18.1] | 17.5 [4.9, 28.1] | 23.2 [6.8, 123.5] | 0.8 [-18.1, 5.5] |
| seen, F2 | 15 | 5 | 5.2 [2.4, 10.0] | 11.6 [2.8, 19.2] | 22.2 [3.0, 73.8] | 2.7 [-5.8, 8.2] |
| R2, S | 15 | 5 | 6.8 [1.7, 18.1] | 17.5 [4.9, 28.1] | 23.2 [6.8, 123.5] | 0.8 [-18.1, 5.5] |
| R2, F2 | 15 | 5 | 5.2 [2.4, 10.0] | 11.6 [2.8, 19.2] | 22.2 [3.0, 73.8] | 2.7 [-5.8, 8.2] |
| R0, S | 73 | 16 | 23.5 [17.9, 42.2] | 30.9 [21.7, 43.0] | 65.4 [42.8, 80.9] | -15.9 [-29.1, 3.5] |


## Line `kcal_all`: kcal, all weighed objects (second line)

Measure kcal_e0:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 100 | 24 | 19.9 [15.9, 34.4] | 28.0 [21.0, 37.1] | 63.7 [47.4, 80.9] | -9.7 [-21.2, 0.9] |
| all, F1 | 100 | 24 | 19.9 [15.9, 34.4] | 28.0 [21.0, 37.1] | 63.7 [47.4, 80.9] | -9.7 [-21.2, 0.9] |
| all, F2 | 100 | 24 | 21.2 [15.9, 34.5] | 27.4 [20.2, 37.2] | 63.7 [43.9, 80.8] | -5.5 [-18.3, 2.0] |
| seen, S | 22 | 8 | 6.5 [2.8, 20.0] | 16.4 [5.1, 24.6] | 27.2 [11.3, 57.8] | -1.4 [-20.0, 5.3] |
| seen, F1 | 22 | 8 | 6.5 [2.8, 20.0] | 16.4 [5.1, 24.6] | 27.2 [11.3, 57.8] | -1.4 [-20.0, 5.3] |
| seen, F2 | 22 | 8 | 5.8 [2.4, 25.5] | 13.9 [5.1, 22.1] | 34.9 [8.8, 43.9] | 2.2 [-4.2, 14.8] |
| R2, S | 22 | 8 | 6.5 [2.8, 20.0] | 16.4 [5.1, 24.6] | 27.2 [11.3, 57.8] | -1.4 [-20.0, 5.3] |
| R2, F2 | 22 | 8 | 5.8 [2.4, 25.5] | 13.9 [5.1, 22.1] | 34.9 [8.8, 43.9] | 2.2 [-4.2, 14.8] |
| R0, S | 78 | 17 | 24.2 [17.9, 42.2] | 31.3 [22.8, 42.4] | 65.1 [47.4, 80.9] | -14.5 [-25.0, 2.2] |

Measure kcal_e1:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 100 | 24 | 19.9 [15.9, 34.4] | 28.1 [21.2, 37.2] | 63.7 [47.4, 80.9] | -9.7 [-21.2, 0.9] |
| all, F1 | 100 | 24 | 19.9 [15.9, 34.4] | 28.1 [21.2, 37.2] | 63.7 [47.4, 80.9] | -9.7 [-21.2, 0.9] |
| all, F2 | 100 | 24 | 21.2 [15.9, 34.5] | 27.5 [20.4, 37.2] | 63.7 [43.9, 80.8] | -5.5 [-18.3, 2.0] |
| seen, S | 22 | 8 | 6.5 [2.8, 20.0] | 17.0 [5.1, 25.4] | 27.2 [11.3, 57.8] | -1.4 [-20.0, 5.3] |
| seen, F1 | 22 | 8 | 6.5 [2.8, 20.0] | 17.0 [5.1, 25.4] | 27.2 [11.3, 57.8] | -1.4 [-20.0, 5.3] |
| seen, F2 | 22 | 8 | 5.8 [2.4, 25.5] | 14.3 [5.1, 22.5] | 34.9 [8.8, 43.9] | 2.2 [-4.2, 14.8] |
| R2, S | 22 | 8 | 6.5 [2.8, 20.0] | 17.0 [5.1, 25.4] | 27.2 [11.3, 57.8] | -1.4 [-20.0, 5.3] |
| R2, F2 | 22 | 8 | 5.8 [2.4, 25.5] | 14.3 [5.1, 22.5] | 34.9 [8.8, 43.9] | 2.2 [-4.2, 14.8] |
| R0, S | 78 | 17 | 24.2 [17.9, 42.2] | 31.3 [22.8, 42.4] | 65.1 [47.4, 80.9] | -14.5 [-25.0, 2.2] |


## Line `kcal_flagged`: kcal, objects with mass_suspect

Measure kcal_e0:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 12 | 10 | 13.0 [5.0, 51.3] | 24.7 [11.8, 38.2] | 57.3 [14.6, 57.8] | -3.8 [-27.3, 11.5] |
| all, F1 | 12 | 10 | 13.0 [5.0, 51.3] | 24.7 [11.8, 38.2] | 57.3 [14.6, 57.8] | -3.8 [-27.3, 11.5] |
| all, F2 | 12 | 10 | 26.0 [6.2, 47.4] | 27.2 [15.4, 38.9] | 54.4 [28.1, 57.6] | -2.1 [-12.4, 39.8] |
| seen, S | 7 | 5 | 5.1 [2.4, 27.3] | 15.9 [2.9, 32.6] | 39.5 [4.1, 57.8] | -2.6 [-27.3, 5.1] |
| seen, F1 | 7 | 5 | 5.1 [2.4, 27.3] | 15.9 [2.9, 32.6] | 39.5 [4.1, 57.8] | -2.6 [-27.3, 5.1] |
| seen, F2 | 7 | 5 | 23.8 [2.1, 35.7] | 20.3 [2.9, 32.3] | 39.0 [5.4, 43.9] | -0.1 [-6.2, 35.7] |
| R2, S | 7 | 5 | 5.1 [2.4, 27.3] | 15.9 [2.9, 32.6] | 39.5 [4.1, 57.8] | -2.6 [-27.3, 5.1] |
| R2, F2 | 7 | 5 | 23.8 [2.1, 35.7] | 20.3 [2.9, 32.3] | 39.0 [5.4, 43.9] | -0.1 [-6.2, 35.7] |
| R0, S | 5 | 5 | 47.4 [10.2, 57.6] | 37.0 [19.4, 54.6] | 56.6 [34.3, 57.6] | -10.2 [-55.2, 57.6] |

Measure kcal_e1:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 12 | 10 | 13.0 [5.0, 51.3] | 24.7 [11.8, 38.2] | 57.3 [14.6, 57.8] | -3.8 [-27.3, 11.5] |
| all, F1 | 12 | 10 | 13.0 [5.0, 51.3] | 24.7 [11.8, 38.2] | 57.3 [14.6, 57.8] | -3.8 [-27.3, 11.5] |
| all, F2 | 12 | 10 | 26.0 [6.2, 47.4] | 27.2 [15.4, 38.9] | 54.4 [28.1, 57.6] | -2.1 [-12.4, 39.8] |
| seen, S | 7 | 5 | 5.1 [2.4, 27.3] | 15.9 [2.9, 32.6] | 39.5 [4.1, 57.8] | -2.6 [-27.3, 5.1] |
| seen, F1 | 7 | 5 | 5.1 [2.4, 27.3] | 15.9 [2.9, 32.6] | 39.5 [4.1, 57.8] | -2.6 [-27.3, 5.1] |
| seen, F2 | 7 | 5 | 23.8 [2.1, 35.7] | 20.3 [2.9, 32.3] | 39.0 [5.4, 43.9] | -0.1 [-6.2, 35.7] |
| R2, S | 7 | 5 | 5.1 [2.4, 27.3] | 15.9 [2.9, 32.6] | 39.5 [4.1, 57.8] | -2.6 [-27.3, 5.1] |
| R2, F2 | 7 | 5 | 23.8 [2.1, 35.7] | 20.3 [2.9, 32.3] | 39.0 [5.4, 43.9] | -0.1 [-6.2, 35.7] |
| R0, S | 5 | 5 | 47.4 [10.2, 57.6] | 37.0 [19.4, 54.6] | 56.6 [34.3, 57.6] | -10.2 [-55.2, 57.6] |

## Paired differences (A minus B; per-object APE; negative favours A) and the words of the rule of 0.6

| line | measure | stratum | A minus B | n | n fam | median APE A | median APE B | difference of medians [CI] | median of differences [CI] | word | literal A5 word |
|---|---|---|---|---|---|---|---|---|---|---|---|
| mass_primary | mass | all | F2 - S | 97 | 23 | 17.5 | 17.6 | -0.13 [-4.17, 2.41] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_primary | mass | all | F1 - S | 97 | 23 | 17.6 | 17.6 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_primary | mass | all | F2 - F1 | 97 | 23 | 17.5 | 17.6 | -0.13 [-4.17, 2.41] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_primary | mass | seen | F2 - S | 21 | 8 | 8.2 | 12.3 | -4.11 [-13.89, 7.64] | -2.11 [-9.21, 1.02] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_primary | mass | seen | F1 - S | 21 | 8 | 12.3 | 12.3 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_primary | mass | seen | F2 - F1 | 21 | 8 | 8.2 | 12.3 | -4.11 [-13.89, 7.64] | -2.11 [-9.21, 1.02] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_primary | mass | R2 | F2 - S | 21 | 8 | 8.2 | 12.3 | -4.11 [-13.89, 7.64] | -2.11 [-9.21, 1.02] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_all | mass | all | F2 - S | 102 | 24 | 17.7 | 17.8 | -0.10 [-3.85, 2.32] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_all | mass | all | F1 - S | 102 | 24 | 17.8 | 17.8 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_all | mass | all | F2 - F1 | 102 | 24 | 17.7 | 17.8 | -0.10 [-3.85, 2.32] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_all | mass | seen | F2 - S | 22 | 8 | 9.1 | 12.8 | -3.73 [-14.01, 7.28] | -2.91 [-8.42, 0.88] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_all | mass | seen | F1 - S | 22 | 8 | 12.8 | 12.8 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_all | mass | seen | F2 - F1 | 22 | 8 | 9.1 | 12.8 | -3.73 [-14.01, 7.28] | -2.91 [-8.42, 0.88] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_all | mass | R2 | F2 - S | 22 | 8 | 9.1 | 12.8 | -3.73 [-14.01, 7.28] | -2.91 [-8.42, 0.88] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_v1def | mass | all | F2 - S | 89 | 20 | 16.3 | 17.5 | -1.20 [-5.07, 1.21] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_v1def | mass | all | F1 - S | 89 | 20 | 17.5 | 17.5 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_v1def | mass | all | F2 - F1 | 89 | 20 | 16.3 | 17.5 | -1.20 [-5.07, 1.21] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_v1def | mass | seen | F2 - S | 15 | 5 | 5.8 | 9.8 | -4.03 [-14.21, 1.43] | -3.75 [-10.23, -0.76] | NO RESOLVABLE DIFFERENCE | BETTER |
| mass_v1def | mass | seen | F1 - S | 15 | 5 | 9.8 | 9.8 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_v1def | mass | seen | F2 - F1 | 15 | 5 | 5.8 | 9.8 | -4.03 [-14.21, 1.43] | -3.75 [-10.23, -0.76] | NO RESOLVABLE DIFFERENCE | BETTER |
| mass_v1def | mass | R2 | F2 - S | 15 | 5 | 5.8 | 9.8 | -4.03 [-14.21, 1.43] | -3.75 [-10.23, -0.76] | NO RESOLVABLE DIFFERENCE | BETTER |
| mass_flagged | mass | all | F2 - S | 5 | 4 | 42.5 | 42.5 | 0.00 [-4.64, 0.00] | 0.00 [-4.64, 0.00] | not assessed (fewer than 5 families) | not assessed (fewer than 5 families) |
| mass_flagged | mass | all | F1 - S | 5 | 4 | 42.5 | 42.5 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | not assessed (fewer than 5 families) | not assessed (fewer than 5 families) |
| mass_flagged | mass | all | F2 - F1 | 5 | 4 | 42.5 | 42.5 | 0.00 [-4.64, 0.00] | 0.00 [-4.64, 0.00] | not assessed (fewer than 5 families) | not assessed (fewer than 5 families) |
| mass_flagged | mass | seen | F2 - S | 1 | 1 | 22.0 | 26.7 | -4.64 [-4.64, -4.64] | -4.64 [-4.64, -4.64] | not assessed (fewer than 5 families) | not assessed (fewer than 5 families) |
| mass_flagged | mass | seen | F1 - S | 1 | 1 | 26.7 | 26.7 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | not assessed (fewer than 5 families) | not assessed (fewer than 5 families) |
| mass_flagged | mass | seen | F2 - F1 | 1 | 1 | 22.0 | 26.7 | -4.64 [-4.64, -4.64] | -4.64 [-4.64, -4.64] | not assessed (fewer than 5 families) | not assessed (fewer than 5 families) |
| mass_flagged | mass | R2 | F2 - S | 1 | 1 | 22.0 | 26.7 | -4.64 [-4.64, -4.64] | -4.64 [-4.64, -4.64] | not assessed (fewer than 5 families) | not assessed (fewer than 5 families) |
| kcal_primary | kcal_e0 | all | F2 - S | 88 | 20 | 19.9 | 20.0 | -0.08 [-1.55, 0.91] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e0 | all | F1 - S | 88 | 20 | 20.0 | 20.0 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e0 | all | F2 - F1 | 88 | 20 | 19.9 | 20.0 | -0.08 [-1.55, 0.91] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e1 | all | F2 - S | 88 | 20 | 19.9 | 20.0 | -0.08 [-1.55, 0.91] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e1 | all | F1 - S | 88 | 20 | 20.0 | 20.0 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e1 | all | F2 - F1 | 88 | 20 | 19.9 | 20.0 | -0.08 [-1.55, 0.91] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e0 | seen | F2 - S | 15 | 5 | 5.2 | 6.8 | -1.60 [-10.46, 0.74] | -3.71 [-10.00, 0.74] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e0 | seen | F1 - S | 15 | 5 | 6.8 | 6.8 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e0 | seen | F2 - F1 | 15 | 5 | 5.2 | 6.8 | -1.60 [-10.46, 0.74] | -3.71 [-10.00, 0.74] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e1 | seen | F2 - S | 15 | 5 | 5.2 | 6.8 | -1.60 [-10.46, 0.74] | -3.71 [-10.00, 0.74] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e1 | seen | F1 - S | 15 | 5 | 6.8 | 6.8 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e1 | seen | F2 - F1 | 15 | 5 | 5.2 | 6.8 | -1.60 [-10.46, 0.74] | -3.71 [-10.00, 0.74] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e0 | R2 | F2 - S | 15 | 5 | 5.2 | 6.8 | -1.60 [-10.46, 0.74] | -3.71 [-10.00, 0.74] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e1 | R2 | F2 - S | 15 | 5 | 5.2 | 6.8 | -1.60 [-10.46, 0.74] | -3.71 [-10.00, 0.74] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e0 | all | F2 - S | 100 | 24 | 21.2 | 19.9 | 1.33 [-1.48, 5.04] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e0 | all | F1 - S | 100 | 24 | 19.9 | 19.9 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e0 | all | F2 - F1 | 100 | 24 | 21.2 | 19.9 | 1.33 [-1.48, 5.04] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e1 | all | F2 - S | 100 | 24 | 21.2 | 19.9 | 1.33 [-1.48, 5.04] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e1 | all | F1 - S | 100 | 24 | 19.9 | 19.9 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e1 | all | F2 - F1 | 100 | 24 | 21.2 | 19.9 | 1.33 [-1.48, 5.04] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e0 | seen | F2 - S | 22 | 8 | 5.8 | 6.5 | -0.67 [-9.06, 14.80] | -1.90 [-4.02, 0.06] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e0 | seen | F1 - S | 22 | 8 | 6.5 | 6.5 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e0 | seen | F2 - F1 | 22 | 8 | 5.8 | 6.5 | -0.67 [-9.06, 14.80] | -1.90 [-4.02, 0.06] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e1 | seen | F2 - S | 22 | 8 | 5.8 | 6.5 | -0.67 [-9.06, 14.80] | -1.90 [-4.02, 0.06] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e1 | seen | F1 - S | 22 | 8 | 6.5 | 6.5 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e1 | seen | F2 - F1 | 22 | 8 | 5.8 | 6.5 | -0.67 [-9.06, 14.80] | -1.90 [-4.02, 0.06] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e0 | R2 | F2 - S | 22 | 8 | 5.8 | 6.5 | -0.67 [-9.06, 14.80] | -1.90 [-4.02, 0.06] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e1 | R2 | F2 - S | 22 | 8 | 5.8 | 6.5 | -0.67 [-9.06, 14.80] | -1.90 [-4.02, 0.06] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e0 | all | F2 - S | 12 | 10 | 26.0 | 13.0 | 12.90 [-19.31, 30.55] | 0.00 [-2.11, 3.57] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e0 | all | F1 - S | 12 | 10 | 13.0 | 13.0 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e0 | all | F2 - F1 | 12 | 10 | 26.0 | 13.0 | 12.90 [-19.31, 30.55] | 0.00 [-2.11, 3.57] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e1 | all | F2 - S | 12 | 10 | 26.0 | 13.0 | 12.90 [-19.31, 30.55] | 0.00 [-2.11, 3.57] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e1 | all | F1 - S | 12 | 10 | 13.0 | 13.0 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e1 | all | F2 - F1 | 12 | 10 | 26.0 | 13.0 | 12.90 [-19.31, 30.55] | 0.00 [-2.11, 3.57] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e0 | seen | F2 - S | 7 | 5 | 23.8 | 5.1 | 18.63 [-3.57, 30.55] | -0.82 [-3.57, 30.55] | DISAGREE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e0 | seen | F1 - S | 7 | 5 | 5.1 | 5.1 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e0 | seen | F2 - F1 | 7 | 5 | 23.8 | 5.1 | 18.63 [-3.57, 30.55] | -0.82 [-3.57, 30.55] | DISAGREE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e1 | seen | F2 - S | 7 | 5 | 23.8 | 5.1 | 18.63 [-3.57, 30.55] | -0.82 [-3.57, 30.55] | DISAGREE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e1 | seen | F1 - S | 7 | 5 | 5.1 | 5.1 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e1 | seen | F2 - F1 | 7 | 5 | 23.8 | 5.1 | 18.63 [-3.57, 30.55] | -0.82 [-3.57, 30.55] | DISAGREE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e0 | R2 | F2 - S | 7 | 5 | 23.8 | 5.1 | 18.63 [-3.57, 30.55] | -0.82 [-3.57, 30.55] | DISAGREE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e1 | R2 | F2 - S | 7 | 5 | 23.8 | 5.1 | 18.63 [-3.57, 30.55] | -0.82 [-3.57, 30.55] | DISAGREE | NO RESOLVABLE DIFFERENCE |

## Coverage of the 80 % ranges at true volume (the half-width of the function's own density source)

| line | quantity | stratum | function | source | n | n fam | covered | share [CI] |
|---|---|---|---|---|---|---|---|---|
| mass_primary | mass | all | F1 | shipped rule | 97 | 23 | 65 | 67.0 % [51.8, 80.7] |
| mass_primary | mass | all | F2 | row+shipped rule | 97 | 23 | 67 | 69.1 % [54.6, 80.6] |
| mass_primary | mass | seen | F1 | shipped rule | 21 | 8 | 16 | 76.2 % [50.0, 100.0] |
| mass_primary | mass | seen | F2 | row | 21 | 8 | 13 | 61.9 % [37.5, 88.2] |
| mass_primary | mass | R2 | F1 | shipped rule | 21 | 8 | 16 | 76.2 % [50.0, 100.0] |
| mass_primary | mass | R2 | F2 | row | 21 | 8 | 13 | 61.9 % [37.5, 88.2] |
| mass_primary | mass | R0 | F1 | shipped rule | 76 | 16 | 49 | 64.5 % [46.5, 80.6] |
| mass_primary | mass | R0 | F2 | shipped rule | 76 | 16 | 54 | 71.1 % [52.9, 85.2] |
| mass_all | mass | all | F1 | shipped rule | 102 | 24 | 67 | 65.7 % [50.6, 78.2] |
| mass_all | mass | all | F2 | row+shipped rule | 102 | 24 | 68 | 66.7 % [52.6, 77.8] |
| mass_all | mass | seen | F1 | shipped rule | 22 | 8 | 17 | 77.3 % [50.0, 100.0] |
| mass_all | mass | seen | F2 | row | 22 | 8 | 13 | 59.1 % [35.7, 88.0] |
| mass_all | mass | R2 | F1 | shipped rule | 22 | 8 | 17 | 77.3 % [50.0, 100.0] |
| mass_all | mass | R2 | F2 | row | 22 | 8 | 13 | 59.1 % [35.7, 88.0] |
| mass_all | mass | R0 | F1 | shipped rule | 80 | 17 | 50 | 62.5 % [45.1, 76.7] |
| mass_all | mass | R0 | F2 | shipped rule | 80 | 17 | 55 | 68.8 % [51.3, 82.1] |
| mass_v1def | mass | all | F1 | shipped rule | 89 | 20 | 60 | 67.4 % [51.2, 81.7] |
| mass_v1def | mass | all | F2 | row+shipped rule | 89 | 20 | 65 | 73.0 % [58.3, 85.5] |
| mass_v1def | mass | seen | F1 | shipped rule | 15 | 5 | 12 | 80.0 % [57.1, 100.0] |
| mass_v1def | mass | seen | F2 | row | 15 | 5 | 12 | 80.0 % [59.1, 100.0] |
| mass_v1def | mass | R2 | F1 | shipped rule | 15 | 5 | 12 | 80.0 % [57.1, 100.0] |
| mass_v1def | mass | R2 | F2 | row | 15 | 5 | 12 | 80.0 % [59.1, 100.0] |
| mass_v1def | mass | R0 | F1 | shipped rule | 74 | 16 | 48 | 64.9 % [46.4, 81.5] |
| mass_v1def | mass | R0 | F2 | shipped rule | 74 | 16 | 53 | 71.6 % [53.0, 86.1] |
| mass_flagged | mass | all | F1 | shipped rule | 5 | 4 (not assessed (fewer than 5 families)) | 2 | 40.0 % [0.0, 75.0] |
| mass_flagged | mass | all | F2 | row+shipped rule | 5 | 4 (not assessed (fewer than 5 families)) | 1 | 20.0 % [0.0, 42.9] |
| mass_flagged | mass | seen | F1 | shipped rule | 1 | 1 (not assessed (fewer than 5 families)) | 1 | 100.0 % [100.0, 100.0] |
| mass_flagged | mass | seen | F2 | row | 1 | 1 (not assessed (fewer than 5 families)) | 0 | 0.0 % [0.0, 0.0] |
| mass_flagged | mass | R2 | F1 | shipped rule | 1 | 1 (not assessed (fewer than 5 families)) | 1 | 100.0 % [100.0, 100.0] |
| mass_flagged | mass | R2 | F2 | row | 1 | 1 (not assessed (fewer than 5 families)) | 0 | 0.0 % [0.0, 0.0] |
| mass_flagged | mass | R0 | F1 | shipped rule | 4 | 3 (not assessed (fewer than 5 families)) | 1 | 25.0 % [0.0, 50.0] |
| mass_flagged | mass | R0 | F2 | shipped rule | 4 | 3 (not assessed (fewer than 5 families)) | 1 | 25.0 % [0.0, 50.0] |
| kcal_primary | kcal_e0 | all | F1 | shipped rule | 88 | 20 | 64 | 72.7 % [52.3, 87.3] |
| kcal_primary | kcal_e0 | all | F2 | row+shipped rule | 88 | 20 | 63 | 71.6 % [51.4, 86.0] |
| kcal_primary | kcal_e1 | all | F1 | shipped rule | 88 | 20 | 64 | 72.7 % [52.3, 87.3] |
| kcal_primary | kcal_e1 | all | F2 | row+shipped rule | 88 | 20 | 63 | 71.6 % [51.4, 86.0] |
| kcal_primary | kcal_e0 | seen | F1 | shipped rule | 15 | 5 | 14 | 93.3 % [86.4, 100.0] |
| kcal_primary | kcal_e0 | seen | F2 | row | 15 | 5 | 14 | 93.3 % [86.4, 100.0] |
| kcal_primary | kcal_e1 | seen | F1 | shipped rule | 15 | 5 | 14 | 93.3 % [86.4, 100.0] |
| kcal_primary | kcal_e1 | seen | F2 | row | 15 | 5 | 14 | 93.3 % [86.4, 100.0] |
| kcal_primary | kcal_e0 | R2 | F1 | shipped rule | 15 | 5 | 14 | 93.3 % [86.4, 100.0] |
| kcal_primary | kcal_e0 | R2 | F2 | row | 15 | 5 | 14 | 93.3 % [86.4, 100.0] |
| kcal_primary | kcal_e1 | R2 | F1 | shipped rule | 15 | 5 | 14 | 93.3 % [86.4, 100.0] |
| kcal_primary | kcal_e1 | R2 | F2 | row | 15 | 5 | 14 | 93.3 % [86.4, 100.0] |
| kcal_primary | kcal_e0 | R0 | F1 | shipped rule | 73 | 16 | 50 | 68.5 % [44.9, 85.9] |
| kcal_primary | kcal_e0 | R0 | F2 | shipped rule | 73 | 16 | 49 | 67.1 % [43.7, 84.3] |
| kcal_primary | kcal_e1 | R0 | F1 | shipped rule | 73 | 16 | 50 | 68.5 % [44.9, 85.9] |
| kcal_primary | kcal_e1 | R0 | F2 | shipped rule | 73 | 16 | 49 | 67.1 % [43.7, 84.3] |
| kcal_all | kcal_e0 | all | F1 | shipped rule | 100 | 24 | 73 | 73.0 % [55.5, 85.9] |
| kcal_all | kcal_e0 | all | F2 | row+shipped rule | 100 | 24 | 69 | 69.0 % [50.5, 82.3] |
| kcal_all | kcal_e1 | all | F1 | shipped rule | 100 | 24 | 73 | 73.0 % [55.5, 85.9] |
| kcal_all | kcal_e1 | all | F2 | row+shipped rule | 100 | 24 | 69 | 69.0 % [50.5, 82.3] |
| kcal_all | kcal_e0 | seen | F1 | shipped rule | 22 | 8 | 20 | 90.9 % [82.4, 100.0] |
| kcal_all | kcal_e0 | seen | F2 | row | 22 | 8 | 18 | 81.8 % [59.1, 100.0] |
| kcal_all | kcal_e1 | seen | F1 | shipped rule | 22 | 8 | 20 | 90.9 % [82.4, 100.0] |
| kcal_all | kcal_e1 | seen | F2 | row | 22 | 8 | 18 | 81.8 % [59.1, 100.0] |
| kcal_all | kcal_e0 | R2 | F1 | shipped rule | 22 | 8 | 20 | 90.9 % [82.4, 100.0] |
| kcal_all | kcal_e0 | R2 | F2 | row | 22 | 8 | 18 | 81.8 % [59.1, 100.0] |
| kcal_all | kcal_e1 | R2 | F1 | shipped rule | 22 | 8 | 20 | 90.9 % [82.4, 100.0] |
| kcal_all | kcal_e1 | R2 | F2 | row | 22 | 8 | 18 | 81.8 % [59.1, 100.0] |
| kcal_all | kcal_e0 | R0 | F1 | shipped rule | 78 | 17 | 53 | 67.9 % [46.5, 84.3] |
| kcal_all | kcal_e0 | R0 | F2 | shipped rule | 78 | 17 | 51 | 65.4 % [43.8, 81.7] |
| kcal_all | kcal_e1 | R0 | F1 | shipped rule | 78 | 17 | 53 | 67.9 % [46.5, 84.3] |
| kcal_all | kcal_e1 | R0 | F2 | shipped rule | 78 | 17 | 51 | 65.4 % [43.8, 81.7] |
| kcal_flagged | kcal_e0 | all | F1 | shipped rule | 12 | 10 | 9 | 75.0 % [50.0, 100.0] |
| kcal_flagged | kcal_e0 | all | F2 | row+shipped rule | 12 | 10 | 6 | 50.0 % [23.1, 80.0] |
| kcal_flagged | kcal_e1 | all | F1 | shipped rule | 12 | 10 | 9 | 75.0 % [50.0, 100.0] |
| kcal_flagged | kcal_e1 | all | F2 | row+shipped rule | 12 | 10 | 6 | 50.0 % [23.1, 80.0] |
| kcal_flagged | kcal_e0 | seen | F1 | shipped rule | 7 | 5 | 6 | 85.7 % [62.5, 100.0] |
| kcal_flagged | kcal_e0 | seen | F2 | row | 7 | 5 | 4 | 57.1 % [22.2, 100.0] |
| kcal_flagged | kcal_e1 | seen | F1 | shipped rule | 7 | 5 | 6 | 85.7 % [62.5, 100.0] |
| kcal_flagged | kcal_e1 | seen | F2 | row | 7 | 5 | 4 | 57.1 % [22.2, 100.0] |
| kcal_flagged | kcal_e0 | R2 | F1 | shipped rule | 7 | 5 | 6 | 85.7 % [62.5, 100.0] |
| kcal_flagged | kcal_e0 | R2 | F2 | row | 7 | 5 | 4 | 57.1 % [22.2, 100.0] |
| kcal_flagged | kcal_e1 | R2 | F1 | shipped rule | 7 | 5 | 6 | 85.7 % [62.5, 100.0] |
| kcal_flagged | kcal_e1 | R2 | F2 | row | 7 | 5 | 4 | 57.1 % [22.2, 100.0] |
| kcal_flagged | kcal_e0 | R0 | F1 | shipped rule | 5 | 5 | 3 | 60.0 % [20.0, 100.0] |
| kcal_flagged | kcal_e0 | R0 | F2 | shipped rule | 5 | 5 | 2 | 40.0 % [0.0, 80.0] |
| kcal_flagged | kcal_e1 | R0 | F1 | shipped rule | 5 | 5 | 3 | 60.0 % [20.0, 100.0] |
| kcal_flagged | kcal_e1 | R0 | F2 | shipped rule | 5 | 5 | 2 | 40.0 % [0.0, 80.0] |

## By shipped kind (primary lines, all objects)

| line, kind, function, measure | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| mass_primary, pieces, S, mass | 60 | 15 | 17.7 [10.6, 25.0] | 22.6 [14.3, 31.6] | 56.9 [24.7, 65.5] | -5.3 [-18.1, 10.6] |
| mass_primary, pieces, F1, mass | 60 | 15 | 17.7 [10.6, 25.0] | 22.6 [14.3, 31.6] | 56.9 [24.7, 65.5] | -5.3 [-18.1, 10.6] |
| mass_primary, pieces, F2, mass | 60 | 15 | 18.1 [10.6, 26.2] | 22.6 [14.5, 31.4] | 60.4 [25.8, 65.5] | -2.7 [-15.9, 11.4] |
| mass_primary, pile, S, mass | 9 | 3 (not assessed (fewer than 5 families)) | 34.4 [18.1, 82.8] | 50.9 [18.1, 82.1] | 87.4 [20.0, 87.6] | -34.4 [-82.8, -18.1] |
| mass_primary, pile, F1, mass | 9 | 3 (not assessed (fewer than 5 families)) | 34.4 [18.1, 82.8] | 50.9 [18.1, 82.1] | 87.4 [20.0, 87.6] | -34.4 [-82.8, -18.1] |
| mass_primary, pile, F2, mass | 9 | 3 (not assessed (fewer than 5 families)) | 34.4 [7.9, 82.8] | 48.6 [7.9, 82.1] | 87.4 [10.0, 87.6] | -34.4 [-82.8, -7.9] |
| mass_primary, single, S, mass | 7 | 3 (not assessed (fewer than 5 families)) | 2.2 [1.4, 6.1] | 3.1 [1.8, 6.1] | 6.0 [2.2, 6.8] | 0.8 [-2.2, 6.1] |
| mass_primary, single, F1, mass | 7 | 3 (not assessed (fewer than 5 families)) | 2.2 [1.4, 6.1] | 3.1 [1.8, 6.1] | 6.0 [2.2, 6.8] | 0.8 [-2.2, 6.1] |
| mass_primary, single, F2, mass | 7 | 3 (not assessed (fewer than 5 families)) | 1.8 [0.1, 2.4] | 1.7 [0.1, 2.4] | 2.8 [0.1, 3.0] | 0.0 [-0.9, 2.4] |
| mass_primary, solid, S, mass | 21 | 3 (not assessed (fewer than 5 families)) | 16.0 [3.9, 62.6] | 21.8 [3.9, 62.6] | 39.4 [3.9, 85.8] | 2.2 [-3.9, 62.6] |
| mass_primary, solid, F1, mass | 21 | 3 (not assessed (fewer than 5 families)) | 16.0 [3.9, 62.6] | 21.8 [3.9, 62.6] | 39.4 [3.9, 85.8] | 2.2 [-3.9, 62.6] |
| mass_primary, solid, F2, mass | 21 | 3 (not assessed (fewer than 5 families)) | 17.1 [3.9, 62.6] | 20.1 [3.9, 62.6] | 39.4 [3.9, 85.8] | 2.2 [-3.9, 62.6] |
| kcal_primary, pieces, S, kcal_e0 | 52 | 13 | 25.2 [17.5, 39.7] | 29.1 [20.2, 38.8] | 60.4 [35.4, 65.5] | -16.0 [-31.3, 6.2] |
| kcal_primary, pieces, F1, kcal_e0 | 52 | 13 | 25.2 [17.5, 39.7] | 29.1 [20.2, 38.8] | 60.4 [35.4, 65.5] | -16.0 [-31.3, 6.2] |
| kcal_primary, pieces, F2, kcal_e0 | 52 | 13 | 25.7 [17.5, 39.7] | 29.1 [20.3, 38.8] | 60.4 [35.4, 65.5] | -15.1 [-31.3, 10.5] |
| kcal_primary, pieces, S, kcal_e1 | 52 | 13 | 25.2 [17.5, 39.7] | 29.1 [20.2, 38.8] | 60.4 [35.4, 65.5] | -16.0 [-31.3, 6.2] |
| kcal_primary, pieces, F1, kcal_e1 | 52 | 13 | 25.2 [17.5, 39.7] | 29.1 [20.2, 38.8] | 60.4 [35.4, 65.5] | -16.0 [-31.3, 6.2] |
| kcal_primary, pieces, F2, kcal_e1 | 52 | 13 | 25.7 [17.5, 39.7] | 29.1 [20.3, 38.8] | 60.4 [35.4, 65.5] | -15.1 [-31.3, 10.5] |
| kcal_primary, pile, S, kcal_e0 | 9 | 3 (not assessed (fewer than 5 families)) | 42.8 [18.1, 84.1] | 53.5 [18.1, 83.3] | 87.4 [20.0, 87.6] | -34.5 [-84.1, -18.1] |
| kcal_primary, pile, F1, kcal_e0 | 9 | 3 (not assessed (fewer than 5 families)) | 42.8 [18.1, 84.1] | 53.5 [18.1, 83.3] | 87.4 [20.0, 87.6] | -34.5 [-84.1, -18.1] |
| kcal_primary, pile, F2, kcal_e0 | 9 | 3 (not assessed (fewer than 5 families)) | 42.8 [7.9, 84.1] | 51.2 [7.9, 83.3] | 87.4 [10.0, 87.6] | -34.5 [-84.1, -7.9] |
| kcal_primary, pile, S, kcal_e1 | 9 | 3 (not assessed (fewer than 5 families)) | 42.8 [18.1, 84.1] | 53.5 [18.1, 83.3] | 87.4 [20.0, 87.6] | -34.5 [-84.1, -18.1] |
| kcal_primary, pile, F1, kcal_e1 | 9 | 3 (not assessed (fewer than 5 families)) | 42.8 [18.1, 84.1] | 53.5 [18.1, 83.3] | 87.4 [20.0, 87.6] | -34.5 [-84.1, -18.1] |
| kcal_primary, pile, F2, kcal_e1 | 9 | 3 (not assessed (fewer than 5 families)) | 42.8 [7.9, 84.1] | 51.2 [7.9, 83.3] | 87.4 [10.0, 87.6] | -34.5 [-84.1, -7.9] |
| kcal_primary, single, S, kcal_e0 | 6 | 2 (not assessed (fewer than 5 families)) | 2.6 [1.4, 6.1] | 3.2 [1.8, 6.1] | 6.1 [3.5, 6.8] | 2.1 [-0.2, 6.1] |
| kcal_primary, single, F1, kcal_e0 | 6 | 2 (not assessed (fewer than 5 families)) | 2.6 [1.4, 6.1] | 3.2 [1.8, 6.1] | 6.1 [3.5, 6.8] | 2.1 [-0.2, 6.1] |
| kcal_primary, single, F2, kcal_e0 | 6 | 2 (not assessed (fewer than 5 families)) | 2.1 [2.1, 2.4] | 2.0 [1.7, 2.4] | 2.8 [2.7, 3.0] | 0.9 [-0.9, 2.4] |
| kcal_primary, single, S, kcal_e1 | 6 | 2 (not assessed (fewer than 5 families)) | 2.6 [1.4, 6.1] | 3.2 [1.8, 6.1] | 6.1 [3.5, 6.8] | 2.1 [-0.2, 6.1] |
| kcal_primary, single, F1, kcal_e1 | 6 | 2 (not assessed (fewer than 5 families)) | 2.6 [1.4, 6.1] | 3.2 [1.8, 6.1] | 6.1 [3.5, 6.8] | 2.1 [-0.2, 6.1] |
| kcal_primary, single, F2, kcal_e1 | 6 | 2 (not assessed (fewer than 5 families)) | 2.1 [2.1, 2.4] | 2.0 [1.7, 2.4] | 2.8 [2.7, 3.0] | 0.9 [-0.9, 2.4] |
| kcal_primary, solid, S, kcal_e0 | 21 | 3 (not assessed (fewer than 5 families)) | 15.2 [13.5, 68.1] | 23.3 [15.2, 68.1] | 55.4 [15.2, 80.8] | 2.2 [1.3, 68.1] |
| kcal_primary, solid, F1, kcal_e0 | 21 | 3 (not assessed (fewer than 5 families)) | 15.2 [13.5, 68.1] | 23.3 [15.2, 68.1] | 55.4 [15.2, 80.8] | 2.2 [1.3, 68.1] |
| kcal_primary, solid, F2, kcal_e0 | 21 | 3 (not assessed (fewer than 5 families)) | 15.2 [12.9, 68.1] | 20.4 [15.2, 68.1] | 55.4 [15.2, 80.8] | 4.5 [1.9, 68.1] |
| kcal_primary, solid, S, kcal_e1 | 21 | 3 (not assessed (fewer than 5 families)) | 15.2 [13.5, 68.1] | 23.9 [15.2, 68.1] | 55.4 [15.2, 80.8] | 2.2 [1.3, 68.1] |
| kcal_primary, solid, F1, kcal_e1 | 21 | 3 (not assessed (fewer than 5 families)) | 15.2 [13.5, 68.1] | 23.9 [15.2, 68.1] | 55.4 [15.2, 80.8] | 2.2 [1.3, 68.1] |
| kcal_primary, solid, F2, kcal_e1 | 21 | 3 (not assessed (fewer than 5 families)) | 15.2 [12.9, 68.1] | 20.9 [15.2, 68.1] | 55.4 [15.2, 80.8] | 4.5 [1.9, 68.1] |

## Per category (mass-ok objects: n, geometric-mean true density, the density each function used, bias in percent)

| category | family | status | n all | n mass-ok | d true | d S | d F1 | d F2 | bias S % | bias F1 % | bias F2 % | median APE S | F1 | F2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Avocado | Avocado | R2 | 4 | 4 | 0.997 | 1.000 | 1.000 | 0.992 | 0.3 | 0.3 | -0.4 | 1.4 | 1.4 | 2.1 |
| Bell Pepper | Bell Pepper | R2 | 2 | 2 | 0.561 | 0.630 | 0.630 | 0.813 | 12.2 | 12.2 | 44.8 | 12.8 | 12.8 | 45.6 |
| Biscuits | Biscuits | R0 | 7 | 7 | 0.448 | 0.400 | 0.400 | 0.400 | -10.8 | -10.8 | -10.8 | 9.3 | 9.3 | 9.3 |
| Brownies | Brownies | R0 | 3 | 3 | 0.929 | 0.740 | 0.740 | 0.740 | -20.4 | -20.4 | -20.4 | 19.9 | 19.9 | 19.9 |
| Burrito | Burrito | R0 | 3 | 3 | 0.887 | 0.800 | 0.800 | 0.800 | -9.8 | -9.8 | -9.8 | 10.2 | 10.2 | 10.2 |
| Cabbage | Cabbage | R2 | 1 | 1 | 0.538 | 0.634 | 0.634 | 0.639 | 17.8 | 17.8 | 18.8 | 17.8 | 17.8 | 18.8 |
| Cereal bars | Cereal bars+Nutrition bars | R0 | 3 | 3 | 0.625 | 0.516 | 0.516 | 0.516 | -17.5 | -17.5 | -17.5 | 32.3 | 32.3 | 32.3 |
| Chicken_Nugget | Chicken_Nugget+Chicken_breast+Chicken_tender+Chicken_thighs+Chicken_wings | R0 | 7 | 7 | 0.732 | 0.739 | 0.739 | 0.739 | 1.0 | 1.0 | 1.0 | 12.0 | 12.0 | 12.0 |
| Chicken_breast | Chicken_Nugget+Chicken_breast+Chicken_tender+Chicken_thighs+Chicken_wings | R2 | 1 | 1 | 0.472 | 0.913 | 0.913 | 0.701 | 93.4 | 93.4 | 48.4 | 93.4 | 93.4 | 48.4 |
| Chicken_tender | Chicken_Nugget+Chicken_breast+Chicken_tender+Chicken_thighs+Chicken_wings | R0 | 5 | 5 | 0.882 | 0.739 | 0.739 | 0.739 | -16.2 | -16.2 | -16.2 | 17.9 | 17.9 | 17.9 |
| Chicken_thighs | Chicken_Nugget+Chicken_breast+Chicken_tender+Chicken_thighs+Chicken_wings | R2 | 3 | 2 | 0.823 | 0.913 | 0.913 | 0.880 | 11.0 | 11.0 | 7.0 | 11.0 | 11.0 | 7.0 |
| Chicken_wings | Chicken_Nugget+Chicken_breast+Chicken_tender+Chicken_thighs+Chicken_wings | R2 | 3 | 3 | 0.775 | 0.739 | 0.739 | 0.823 | -4.5 | -4.5 | 6.3 | 13.3 | 13.3 | 17.1 |
| Chocolate | Chocolate | R0 | 2 | 2 | 0.703 | 1.131 | 1.131 | 1.131 | 61.0 | 61.0 | 61.0 | 62.6 | 62.6 | 62.6 |
| Cucumber | Cucumber | R2 | 1 | 1 | 1.022 | 1.000 | 1.000 | 1.022 | -2.2 | -2.2 | -0.1 | 2.2 | 2.2 | 0.1 |
| Edamame | Edamame | R2 | 2 | 2 | 0.826 | 0.676 | 0.676 | 0.760 | -18.1 | -18.1 | -7.9 | 18.1 | 18.1 | 7.9 |
| Frankfurter_Sandwich | Frankfurter_Sandwich | R0 | 4 | 2 | 0.555 | 0.500 | 0.500 | 0.500 | -9.9 | -9.9 | -9.9 | 9.9 | 9.9 | 9.9 |
| French_Fry | French_Fry | R0 | 1 | 0 |  |  |  |  |  |  |  |  |  |  |
| French_toast | French_toast | R0 | 4 | 4 | 0.452 | 0.433 | 0.433 | 0.433 | -4.2 | -4.2 | -4.2 | 14.2 | 14.2 | 14.2 |
| Fried mushrooms | Fried mushrooms | R0 | 4 | 4 | 0.833 | 0.296 | 0.296 | 0.296 | -64.5 | -64.5 | -64.5 | 64.5 | 64.5 | 64.5 |
| Green_Bean | Green_Bean | R2 | 3 | 3 | 0.920 | 0.528 | 0.528 | 0.900 | -42.6 | -42.6 | -2.3 | 42.2 | 42.2 | 25.8 |
| Gyoza | Gyoza | R0 | 4 | 3 | 0.698 | 0.800 | 0.800 | 0.800 | 14.6 | 14.6 | 14.6 | 11.4 | 11.4 | 11.4 |
| Nutrition bars | Cereal bars+Nutrition bars | R0 | 1 | 1 | 1.177 | 1.131 | 1.131 | 1.131 | -3.9 | -3.9 | -3.9 | 3.9 | 3.9 | 3.9 |
| Peach | Peach | R2 | 2 | 2 | 0.942 | 1.000 | 1.000 | 0.965 | 6.1 | 6.1 | 2.4 | 6.1 | 6.1 | 2.4 |
| Peanut butter and jelly sandwiches | Peanut butter and jelly sandwiches+Sandwich | R0 | 5 | 5 | 0.368 | 0.500 | 0.500 | 0.500 | 35.9 | 35.9 | 35.9 | 32.6 | 32.6 | 32.6 |
| Quesadilla | Quesadilla | R0 | 5 | 5 | 0.805 | 0.600 | 0.600 | 0.600 | -25.5 | -25.5 | -25.5 | 23.5 | 23.5 | 23.5 |
| Quickbread | Quickbread | R0 | 4 | 4 | 0.532 | 0.610 | 0.610 | 0.610 | 14.7 | 14.7 | 14.7 | 11.2 | 11.2 | 11.2 |
| Sandwich | Peanut butter and jelly sandwiches+Sandwich | R0 | 4 | 4 | 0.404 | 0.500 | 0.500 | 0.500 | 23.7 | 23.7 | 23.7 | 39.6 | 39.6 | 39.6 |
| Sushi | Sushi | R0 | 6 | 6 | 0.870 | 0.950 | 0.950 | 0.950 | 9.2 | 9.2 | 9.2 | 8.0 | 8.0 | 8.0 |
| Taco | Taco | R0 | 4 | 4 | 0.741 | 0.800 | 0.800 | 0.800 | 8.0 | 8.0 | 8.0 | 12.3 | 12.3 | 12.3 |
| Tortilla_Chips | Tortilla_Chips | R0 | 4 | 4 | 0.645 | 0.110 | 0.110 | 0.110 | -83.0 | -83.0 | -83.0 | 82.8 | 82.8 | 82.8 |
