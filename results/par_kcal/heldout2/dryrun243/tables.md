> **path test on development objects, not a result: both versions were fitted on these objects**

# PAR/kcal: one scoring of the frozen versions 1 and 2 on held-out pool meshes at true volume (amendment A5)

Mode: dry243.  Objects in the list: 243; scored: 243; left out (no weight or no volume): 0; categories 55, families 51.  Intervals: 95 % percentile bootstrap over whole families, 10000 resamples, seed 20261205; a cell with fewer than 5 families is printed and marked as not assessed (no word).

## Row status and populations

| status | n objects |
|---|---|
| R12 | 178 |
| R2 | 65 |
| R0 | 0 |
| R1 | 0 |

| population | n objects | n families | R12 | R2 | R0 | R1 |
|---|---|---|---|---|---|---|
| mass-ok objects (no cat_density flag) | 226 | 51 | 166 | 60 | 0 | 0 |
| all weighed objects | 243 | 51 | 178 | 65 | 0 | 0 |
| objects without mass_suspect | 209 | 46 | 166 | 43 | 0 | 0 |
| objects with the cat_density flag | 17 | 13 | 12 | 5 | 0 | 0 |
| objects with mass_suspect | 34 | 17 | 12 | 22 | 0 | 0 |

## Primary endpoints

| endpoint | what | value |
|---|---|---|
| Q1 | F2, median APE of the mass, mass-ok objects of R12 and R2 | 5.3 [4.1, 6.7] (n 226, 51 fam) |
| Q1 | S on the same objects | 11.3 [8.5, 14.4] (n 226, 51 fam) |
| Q1 | F2 minus S, same objects | median of per-object APE differences -5.30 [-8.89, -2.46]; difference of medians -5.96 [-8.67, -3.40] (n 226, 51 fam); word: BETTER |
| Q2 | F1, median APE of the mass, mass-ok objects of R12 | 4.9 [3.8, 7.5] (n 166, 36 fam) |
| Q2 | S on the same objects | 10.6 [7.5, 13.9] (n 166, 36 fam) |
| Q2 | F1 minus S, same objects | median of per-object APE differences -4.33 [-8.04, -2.16]; difference of medians -5.75 [-8.19, -2.87] (n 166, 36 fam); word: BETTER |
| Q3 | F2, share of the mass-ok objects whose sheet weight lies inside the 80 % mass range | 88.1 % [82.1, 93.5] (199 of 226, 51 fam, h 0.164) |
| Q3 | F1, the same | 81.4 % [73.6, 88.5] (184 of 226, 51 fam, h ) |
| NEW FOOD | S on the R0 objects, mass-ok (primary) | - |
| NEW FOOD | S on the R0 objects, all weighed | - |

Declared before any value was read (A5 item 6): Counts: most of the 102 objects belong to categories that have a row (R12 or R2); the planner does not know the split. Q1: F2 between 5 and 9 %, S on the same objects between 9 and 14 %, the paired difference BETTER if at least 12 families are in the cell. Q2: F1 between 5 and 9 %, BETTER against S. Q3: between 68 and 82 % for F2. NEW FOOD by S: between 8 and 14 % if the cell has at least 10 objects. (A5 item 6, written before any value was read)

Mechanical comparison (the reading is the planner's):

- counts_most_have_a_row: {"n_objects": 243, "n_R12_or_R2": 243, "holds": true}
- Q1_F2_between_5_and_9: {"value": 5.312149088420287, "holds": true}
- Q1_S_between_9_and_14: {"value": 11.26765907437971, "holds": true}
- Q1_paired_BETTER_if_12_families: {"n_fam": 51, "word": "BETTER", "applies": true, "holds": true}
- Q2_F1_between_5_and_9: {"value": 4.857452249200173, "holds": false}
- Q2_paired_BETTER: {"word": "BETTER", "holds": true}
- Q3_F2_between_68_and_82_percent: {"value_percent": 88.05309734513274, "holds": false}
- NEW_FOOD_S_between_8_and_14_if_10_objects: {"n": null, "value": null, "applies": false, "holds": null}

## Line `mass_primary`: mass, mass-ok objects (primary line)

Measure mass:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 226 | 51 | 11.3 [8.5, 14.4] | 15.1 [12.5, 17.8] | 33.5 [29.5, 36.2] | -2.0 [-9.1, 1.3] |
| all, F1 | 226 | 51 | 6.5 [4.4, 8.7] | 10.8 [8.3, 13.5] | 31.1 [19.1, 35.0] | -1.1 [-2.8, 0.2] |
| all, F2 | 226 | 51 | 5.3 [4.1, 6.7] | 7.7 [6.2, 9.3] | 16.8 [14.2, 23.8] | -1.0 [-1.8, 0.0] |
| seen, S | 226 | 51 | 11.3 [8.5, 14.4] | 15.1 [12.5, 17.8] | 33.5 [29.5, 36.2] | -2.0 [-9.1, 1.3] |
| seen, F1 | 226 | 51 | 6.5 [4.4, 8.7] | 10.8 [8.3, 13.5] | 31.1 [19.1, 35.0] | -1.1 [-2.8, 0.2] |
| seen, F2 | 226 | 51 | 5.3 [4.1, 6.7] | 7.7 [6.2, 9.3] | 16.8 [14.2, 23.8] | -1.0 [-1.8, 0.0] |
| R12, S | 166 | 36 | 10.6 [7.5, 13.9] | 13.6 [11.0, 16.3] | 29.7 [27.0, 33.5] | -1.8 [-9.1, 1.6] |
| R12, F1 | 166 | 36 | 4.9 [3.8, 7.5] | 7.7 [5.9, 9.8] | 17.3 [13.6, 24.4] | -0.9 [-2.0, 0.1] |
| R12, F2 | 166 | 36 | 4.6 [3.8, 7.1] | 7.7 [5.9, 9.7] | 16.9 [13.5, 24.3] | -0.8 [-1.9, 0.0] |
| R2, S | 60 | 17 | 13.5 [7.4, 31.4] | 19.2 [13.3, 25.3] | 37.8 [32.9, 49.0] | -3.0 [-25.2, 3.8] |
| R2, F2 | 60 | 17 | 6.2 [4.0, 7.2] | 7.7 [5.4, 10.2] | 16.8 [11.8, 24.3] | -1.2 [-4.1, 1.9] |


## Line `mass_all`: mass, all weighed objects (second line)

Measure mass:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 243 | 51 | 11.9 [9.3, 14.8] | 17.3 [14.2, 21.0] | 35.1 [31.1, 39.9] | -2.2 [-9.1, 1.4] |
| all, F1 | 243 | 51 | 7.3 [5.3, 9.8] | 13.4 [10.2, 17.1] | 33.1 [24.9, 36.8] | -1.1 [-2.7, 0.2] |
| all, F2 | 243 | 51 | 6.0 [4.3, 7.1] | 10.4 [7.9, 13.8] | 22.2 [16.7, 27.0] | -0.6 [-1.7, 0.1] |
| seen, S | 243 | 51 | 11.9 [9.3, 14.8] | 17.3 [14.2, 21.0] | 35.1 [31.1, 39.9] | -2.2 [-9.1, 1.4] |
| seen, F1 | 243 | 51 | 7.3 [5.3, 9.8] | 13.4 [10.2, 17.1] | 33.1 [24.9, 36.8] | -1.1 [-2.7, 0.2] |
| seen, F2 | 243 | 51 | 6.0 [4.3, 7.1] | 10.4 [7.9, 13.8] | 22.2 [16.7, 27.0] | -0.6 [-1.7, 0.1] |
| R12, S | 178 | 36 | 11.2 [8.8, 14.0] | 15.9 [12.4, 20.3] | 30.8 [27.2, 35.6] | -1.8 [-9.1, 1.9] |
| R12, F1 | 178 | 36 | 5.7 [4.0, 8.0] | 10.5 [7.4, 14.9] | 23.2 [16.2, 27.0] | -0.8 [-1.6, 0.2] |
| R12, F2 | 178 | 36 | 5.6 [4.0, 7.9] | 10.5 [7.3, 14.8] | 22.7 [16.1, 27.2] | -0.7 [-1.8, 0.1] |
| R2, S | 65 | 17 | 14.6 [8.4, 31.5] | 21.2 [15.3, 27.9] | 39.6 [33.7, 50.0] | -3.1 [-16.8, 5.5] |
| R2, F2 | 65 | 17 | 6.5 [4.5, 7.5] | 10.2 [7.1, 14.9] | 19.0 [14.0, 32.5] | -0.4 [-4.1, 1.9] |


## Line `mass_v1def`: mass, objects without mass_suspect (the definition of section 5, for comparison)

Measure mass:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 209 | 46 | 10.5 [7.7, 13.2] | 14.0 [11.6, 16.5] | 30.8 [27.2, 34.6] | -1.4 [-8.4, 1.9] |
| all, F1 | 209 | 46 | 6.0 [4.2, 8.0] | 9.3 [7.2, 11.7] | 24.5 [16.2, 29.4] | -0.4 [-2.1, 0.6] |
| all, F2 | 209 | 46 | 4.6 [3.9, 6.7] | 7.5 [5.9, 9.2] | 16.8 [13.9, 22.2] | -0.3 [-1.4, 0.2] |
| seen, S | 209 | 46 | 10.5 [7.7, 13.2] | 14.0 [11.6, 16.5] | 30.8 [27.2, 34.6] | -1.4 [-8.4, 1.9] |
| seen, F1 | 209 | 46 | 6.0 [4.2, 8.0] | 9.3 [7.2, 11.7] | 24.5 [16.2, 29.4] | -0.4 [-2.1, 0.6] |
| seen, F2 | 209 | 46 | 4.6 [3.9, 6.7] | 7.5 [5.9, 9.2] | 16.8 [13.9, 22.2] | -0.3 [-1.4, 0.2] |
| R12, S | 166 | 36 | 10.6 [7.5, 13.9] | 13.6 [11.0, 16.3] | 29.7 [27.0, 33.5] | -1.8 [-9.1, 1.6] |
| R12, F1 | 166 | 36 | 4.9 [3.8, 7.5] | 7.7 [5.9, 9.8] | 17.3 [13.6, 24.4] | -0.9 [-2.0, 0.1] |
| R12, F2 | 166 | 36 | 4.6 [3.8, 7.1] | 7.7 [5.9, 9.7] | 16.9 [13.5, 24.3] | -0.8 [-1.9, 0.0] |
| R2, S | 43 | 12 | 10.4 [6.2, 22.0] | 15.5 [9.6, 21.0] | 35.5 [18.5, 47.2] | 1.2 [-9.8, 10.2] |
| R2, F2 | 43 | 12 | 4.7 [2.5, 6.4] | 6.7 [4.1, 8.6] | 14.8 [7.2, 18.1] | 0.6 [-0.9, 2.0] |


## Line `mass_flagged`: mass, objects with the cat_density flag

Measure mass:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 17 | 13 | 19.0 [11.3, 59.6] | 47.2 [21.1, 83.0] | 139.4 [41.2, 170.7] | -3.1 [-15.2, 50.0] |
| all, F1 | 17 | 13 | 34.3 [15.5, 52.1] | 48.1 [23.9, 80.7] | 135.8 [44.8, 161.5] | 8.8 [-15.2, 43.3] |
| all, F2 | 17 | 13 | 25.5 [16.8, 52.0] | 46.7 [22.6, 78.7] | 131.0 [45.7, 161.3] | 18.5 [-8.9, 44.6] |
| seen, S | 17 | 13 | 19.0 [11.3, 59.6] | 47.2 [21.1, 83.0] | 139.4 [41.2, 170.7] | -3.1 [-15.2, 50.0] |
| seen, F1 | 17 | 13 | 34.3 [15.5, 52.1] | 48.1 [23.9, 80.7] | 135.8 [44.8, 161.5] | 8.8 [-15.2, 43.3] |
| seen, F2 | 17 | 13 | 25.5 [16.8, 52.0] | 46.7 [22.6, 78.7] | 131.0 [45.7, 161.3] | 18.5 [-8.9, 44.6] |
| R12, S | 12 | 9 | 16.5 [9.9, 65.8] | 48.2 [15.4, 95.3] | 154.0 [19.0, 170.7] | 2.9 [-19.0, 65.8] |
| R12, F1 | 12 | 9 | 33.2 [8.9, 52.4] | 49.4 [19.3, 91.2] | 144.6 [42.1, 161.5] | 12.8 [-17.1, 52.4] |
| R12, F2 | 12 | 9 | 34.5 [8.9, 52.1] | 49.6 [19.4, 91.2] | 144.3 [43.5, 161.3] | 12.8 [-17.1, 52.1] |
| R2, S | 5 | 4 (not assessed (fewer than 5 families)) | 34.3 [15.5, 123.2] | 45.0 [18.3, 100.9] | 88.8 [24.1, 123.2] | -14.9 [-37.1, 123.2] |
| R2, F2 | 5 | 4 (not assessed (fewer than 5 families)) | 19.4 [9.5, 115.3] | 40.0 [15.8, 88.9] | 84.1 [19.4, 115.3] | 19.4 [-9.5, 115.3] |


## Line `kcal_primary`: kcal, objects without mass_suspect (primary line)

Measure kcal_e0:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 207 | 46 | 15.9 [12.3, 21.6] | 20.2 [16.6, 23.9] | 40.5 [35.4, 53.1] | -6.8 [-13.1, -0.5] |
| all, F1 | 207 | 46 | 12.3 [8.7, 15.3] | 16.1 [12.8, 19.7] | 36.4 [26.1, 48.9] | -3.9 [-8.5, -0.8] |
| all, F2 | 207 | 46 | 10.4 [7.8, 13.1] | 14.2 [11.3, 17.8] | 31.7 [24.8, 48.7] | -4.1 [-7.3, -0.9] |
| seen, S | 207 | 46 | 15.9 [12.3, 21.6] | 20.2 [16.6, 23.9] | 40.5 [35.4, 53.1] | -6.8 [-13.1, -0.5] |
| seen, F1 | 207 | 46 | 12.3 [8.7, 15.3] | 16.1 [12.8, 19.7] | 36.4 [26.1, 48.9] | -3.9 [-8.5, -0.8] |
| seen, F2 | 207 | 46 | 10.4 [7.8, 13.1] | 14.2 [11.3, 17.8] | 31.7 [24.8, 48.7] | -4.1 [-7.3, -0.9] |
| R12, S | 164 | 36 | 16.0 [11.9, 23.1] | 20.2 [16.2, 24.7] | 40.1 [34.8, 50.6] | -7.6 [-15.5, -3.1] |
| R12, F1 | 164 | 36 | 12.1 [8.2, 15.0] | 15.1 [11.5, 19.3] | 32.1 [24.8, 48.7] | -4.6 [-9.6, -1.4] |
| R12, F2 | 164 | 36 | 11.8 [8.3, 14.9] | 15.0 [11.4, 19.2] | 32.3 [24.9, 48.7] | -4.5 [-9.7, -1.4] |
| R2, S | 43 | 12 | 14.3 [7.5, 24.9] | 19.9 [12.4, 27.1] | 44.1 [22.3, 69.2] | -0.3 [-16.7, 12.8] |
| R2, F2 | 43 | 12 | 7.8 [4.1, 10.0] | 11.2 [7.1, 16.6] | 24.0 [12.7, 52.4] | 1.0 [-6.4, 2.3] |

Measure kcal_e1:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 207 | 46 | 15.9 [10.4, 22.1] | 22.0 [16.7, 28.3] | 53.4 [36.7, 80.1] | -2.5 [-9.9, 1.4] |
| all, F1 | 207 | 46 | 9.1 [6.4, 13.4] | 17.9 [12.5, 24.2] | 49.3 [31.7, 77.1] | -1.5 [-4.5, 0.1] |
| all, F2 | 207 | 46 | 7.6 [5.3, 11.4] | 15.9 [10.8, 22.4] | 47.6 [29.4, 77.1] | -1.2 [-3.7, 0.3] |
| seen, S | 207 | 46 | 15.9 [10.4, 22.1] | 22.0 [16.7, 28.3] | 53.4 [36.7, 80.1] | -2.5 [-9.9, 1.4] |
| seen, F1 | 207 | 46 | 9.1 [6.4, 13.4] | 17.9 [12.5, 24.2] | 49.3 [31.7, 77.1] | -1.5 [-4.5, 0.1] |
| seen, F2 | 207 | 46 | 7.6 [5.3, 11.4] | 15.9 [10.8, 22.4] | 47.6 [29.4, 77.1] | -1.2 [-3.7, 0.3] |
| R12, S | 164 | 36 | 17.0 [10.7, 25.1] | 22.8 [16.4, 30.6] | 53.7 [35.4, 80.6] | -4.0 [-15.2, 1.4] |
| R12, F1 | 164 | 36 | 8.9 [5.4, 13.7] | 17.5 [11.1, 25.5] | 49.6 [30.3, 77.8] | -1.7 [-5.3, -0.2] |
| R12, F2 | 164 | 36 | 9.0 [5.4, 13.4] | 17.4 [11.1, 25.4] | 49.4 [30.2, 77.7] | -1.9 [-4.5, -0.2] |
| R2, S | 43 | 12 | 10.4 [6.4, 24.9] | 19.3 [10.6, 27.2] | 44.1 [18.7, 70.7] | -0.4 [-8.0, 11.4] |
| R2, F2 | 43 | 12 | 6.1 [2.5, 8.0] | 10.3 [5.6, 16.1] | 26.6 [10.0, 53.0] | 0.7 [-1.2, 2.2] |


## Line `kcal_all`: kcal, all weighed objects (second line)

Measure kcal_e0:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 241 | 51 | 16.8 [13.6, 22.9] | 22.6 [18.9, 26.7] | 42.4 [36.7, 54.0] | -7.4 [-14.3, -2.5] |
| all, F1 | 241 | 51 | 13.7 [10.8, 16.7] | 19.2 [15.7, 23.2] | 42.1 [33.7, 52.9] | -4.6 [-10.6, -1.4] |
| all, F2 | 241 | 51 | 11.1 [8.3, 13.3] | 16.2 [12.9, 20.3] | 37.2 [28.8, 48.7] | -4.1 [-6.6, -1.2] |
| seen, S | 241 | 51 | 16.8 [13.6, 22.9] | 22.6 [18.9, 26.7] | 42.4 [36.7, 54.0] | -7.4 [-14.3, -2.5] |
| seen, F1 | 241 | 51 | 13.7 [10.8, 16.7] | 19.2 [15.7, 23.2] | 42.1 [33.7, 52.9] | -4.6 [-10.6, -1.4] |
| seen, F2 | 241 | 51 | 11.1 [8.3, 13.3] | 16.2 [12.9, 20.3] | 37.2 [28.8, 48.7] | -4.1 [-6.6, -1.2] |
| R12, S | 176 | 36 | 16.0 [12.4, 23.6] | 22.0 [17.6, 27.1] | 41.5 [35.4, 53.5] | -7.4 [-14.2, -3.1] |
| R12, F1 | 176 | 36 | 12.2 [8.7, 15.3] | 17.4 [13.1, 22.3] | 39.1 [28.0, 51.9] | -4.5 [-9.2, -1.5] |
| R12, F2 | 176 | 36 | 11.9 [8.6, 15.1] | 17.3 [13.0, 22.3] | 39.7 [27.8, 52.0] | -4.5 [-9.0, -1.5] |
| R2, S | 65 | 17 | 19.4 [12.8, 31.6] | 24.1 [18.2, 30.3] | 48.3 [35.2, 61.0] | -7.1 [-26.6, 2.0] |
| R2, F2 | 65 | 17 | 8.0 [6.4, 10.9] | 13.4 [9.7, 18.6] | 33.9 [16.8, 47.7] | -1.9 [-6.5, 2.0] |

Measure kcal_e1:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 241 | 51 | 16.9 [12.6, 24.9] | 24.2 [19.2, 30.1] | 54.0 [39.0, 80.1] | -4.0 [-12.6, 0.8] |
| all, F1 | 241 | 51 | 11.6 [7.7, 16.2] | 20.7 [15.6, 26.7] | 50.7 [37.5, 77.1] | -2.2 [-6.4, -0.3] |
| all, F2 | 241 | 51 | 8.3 [6.3, 11.7] | 17.7 [12.7, 23.8] | 48.7 [32.3, 77.1] | -1.5 [-3.9, -0.2] |
| seen, S | 241 | 51 | 16.9 [12.6, 24.9] | 24.2 [19.2, 30.1] | 54.0 [39.0, 80.1] | -4.0 [-12.6, 0.8] |
| seen, F1 | 241 | 51 | 11.6 [7.7, 16.2] | 20.7 [15.6, 26.7] | 50.7 [37.5, 77.1] | -2.2 [-6.4, -0.3] |
| seen, F2 | 241 | 51 | 8.3 [6.3, 11.7] | 17.7 [12.7, 23.8] | 48.7 [32.3, 77.1] | -1.5 [-3.9, -0.2] |
| R12, S | 176 | 36 | 17.0 [11.1, 25.2] | 24.4 [17.9, 32.1] | 54.7 [38.1, 80.6] | -3.5 [-13.2, 1.4] |
| R12, F1 | 176 | 36 | 9.1 [6.0, 14.5] | 19.6 [12.9, 27.4] | 50.8 [32.2, 77.8] | -1.7 [-4.5, -0.2] |
| R12, F2 | 176 | 36 | 9.5 [5.8, 14.2] | 19.5 [12.9, 27.4] | 50.5 [32.3, 77.7] | -1.8 [-4.2, -0.1] |
| R2, S | 65 | 17 | 16.8 [10.3, 31.6] | 23.7 [17.1, 30.4] | 48.3 [35.2, 66.9] | -7.1 [-26.6, 2.0] |
| R2, F2 | 65 | 17 | 6.6 [5.3, 8.9] | 12.8 [8.7, 18.2] | 33.9 [16.8, 48.1] | -0.9 [-6.0, 1.9] |


## Line `kcal_flagged`: kcal, objects with mass_suspect

Measure kcal_e0:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 34 | 17 | 31.6 [14.6, 36.1] | 37.4 [24.5, 59.7] | 58.3 [37.1, 165.8] | -21.2 [-35.0, -3.2] |
| all, F1 | 34 | 17 | 32.6 [26.8, 41.5] | 37.9 [26.2, 58.7] | 53.0 [41.8, 156.8] | -21.2 [-35.0, 0.0] |
| all, F2 | 34 | 17 | 13.4 [6.8, 35.5] | 28.6 [15.5, 52.5] | 49.6 [36.8, 156.6] | -4.0 [-11.3, 8.9] |
| seen, S | 34 | 17 | 31.6 [14.6, 36.1] | 37.4 [24.5, 59.7] | 58.3 [37.1, 165.8] | -21.2 [-35.0, -3.2] |
| seen, F1 | 34 | 17 | 32.6 [26.8, 41.5] | 37.9 [26.2, 58.7] | 53.0 [41.8, 156.8] | -21.2 [-35.0, 0.0] |
| seen, F2 | 34 | 17 | 13.4 [6.8, 35.5] | 28.6 [15.5, 52.5] | 49.6 [36.8, 156.6] | -4.0 [-11.3, 8.9] |
| R12, S | 12 | 9 | 22.1 [10.8, 60.2] | 46.8 [14.7, 94.0] | 153.4 [30.4, 170.7] | -5.1 [-24.9, 60.2] |
| R12, F1 | 12 | 9 | 35.1 [10.2, 50.7] | 48.2 [18.8, 90.2] | 144.4 [41.6, 161.5] | -0.3 [-27.3, 47.3] |
| R12, F2 | 12 | 9 | 35.2 [10.2, 50.7] | 48.3 [19.0, 90.2] | 144.1 [42.0, 161.3] | -0.2 [-27.4, 47.0] |
| R2, S | 22 | 8 | 32.6 [28.9, 36.1] | 32.3 [25.9, 43.7] | 49.3 [35.1, 90.1] | -31.4 [-35.6, -14.1] |
| R2, F2 | 22 | 8 | 9.2 [6.6, 29.5] | 17.8 [10.8, 31.1] | 37.0 [19.4, 83.4] | -4.9 [-13.3, -1.2] |

Measure kcal_e1:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 34 | 17 | 31.6 [14.6, 36.1] | 37.3 [24.4, 59.7] | 58.3 [37.1, 165.8] | -21.2 [-35.0, -3.1] |
| all, F1 | 34 | 17 | 32.6 [26.8, 41.5] | 37.8 [26.1, 58.6] | 53.0 [41.8, 156.8] | -21.2 [-35.0, 6.0] |
| all, F2 | 34 | 17 | 13.4 [6.8, 35.5] | 28.5 [15.4, 52.4] | 49.6 [36.8, 156.6] | -3.8 [-8.9, 8.9] |
| seen, S | 34 | 17 | 31.6 [14.6, 36.1] | 37.3 [24.4, 59.7] | 58.3 [37.1, 165.8] | -21.2 [-35.0, -3.1] |
| seen, F1 | 34 | 17 | 32.6 [26.8, 41.5] | 37.8 [26.1, 58.6] | 53.0 [41.8, 156.8] | -21.2 [-35.0, 6.0] |
| seen, F2 | 34 | 17 | 13.4 [6.8, 35.5] | 28.5 [15.4, 52.4] | 49.6 [36.8, 156.6] | -3.8 [-8.9, 8.9] |
| R12, S | 12 | 9 | 21.0 [9.6, 60.2] | 46.6 [14.4, 93.9] | 153.4 [30.4, 170.7] | -1.1 [-23.8, 60.2] |
| R12, F1 | 12 | 9 | 35.1 [8.9, 50.7] | 48.0 [18.4, 90.1] | 144.4 [41.6, 161.5] | 6.0 [-25.2, 47.3] |
| R12, F2 | 12 | 9 | 35.2 [8.9, 50.7] | 48.1 [18.6, 89.9] | 144.1 [42.0, 161.3] | 6.1 [-25.2, 47.0] |
| R2, S | 22 | 8 | 32.6 [28.9, 36.1] | 32.3 [25.9, 43.7] | 49.3 [35.1, 90.1] | -31.4 [-35.6, -14.1] |
| R2, F2 | 22 | 8 | 9.2 [6.6, 29.5] | 17.8 [10.8, 31.1] | 37.0 [19.4, 83.4] | -4.9 [-13.3, -1.2] |

## Paired differences (A minus B; per-object APE; negative favours A) and the words of the rule of 0.6

| line | measure | stratum | A minus B | n | n fam | median APE A | median APE B | difference of medians [CI] | median of differences [CI] | word | literal A5 word |
|---|---|---|---|---|---|---|---|---|---|---|---|
| mass_primary | mass | all | F2 - S | 226 | 51 | 5.3 | 11.3 | -5.96 [-8.67, -3.40] | -5.30 [-8.89, -2.46] | BETTER | BETTER |
| mass_primary | mass | all | F1 - S | 226 | 51 | 6.5 | 11.3 | -4.81 [-7.17, -2.31] | -0.97 [-4.21, 0.00] | BETTER | NO RESOLVABLE DIFFERENCE |
| mass_primary | mass | all | F2 - F1 | 226 | 51 | 5.3 | 6.5 | -1.14 [-2.73, -0.15] | -0.06 [-0.26, -0.03] | BETTER | BETTER |
| mass_primary | mass | seen | F2 - S | 226 | 51 | 5.3 | 11.3 | -5.96 [-8.67, -3.40] | -5.30 [-8.89, -2.46] | BETTER | BETTER |
| mass_primary | mass | seen | F1 - S | 226 | 51 | 6.5 | 11.3 | -4.81 [-7.17, -2.31] | -0.97 [-4.21, 0.00] | BETTER | NO RESOLVABLE DIFFERENCE |
| mass_primary | mass | seen | F2 - F1 | 226 | 51 | 5.3 | 6.5 | -1.14 [-2.73, -0.15] | -0.06 [-0.26, -0.03] | BETTER | BETTER |
| mass_primary | mass | R12 | F2 - S | 166 | 36 | 4.6 | 10.6 | -5.99 [-8.37, -2.95] | -4.26 [-8.30, -2.15] | BETTER | BETTER |
| mass_primary | mass | R12 | F1 - S | 166 | 36 | 4.9 | 10.6 | -5.75 [-8.19, -2.87] | -4.33 [-8.04, -2.16] | BETTER | BETTER |
| mass_primary | mass | R12 | F2 - F1 | 166 | 36 | 4.6 | 4.9 | -0.24 [-0.71, 0.27] | -0.03 [-0.10, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_primary | mass | R2 | F2 - S | 60 | 17 | 6.2 | 13.5 | -7.26 [-25.09, -1.34] | -8.21 [-23.26, -3.71] | BETTER | BETTER |
| mass_all | mass | all | F2 - S | 243 | 51 | 6.0 | 11.9 | -5.90 [-8.53, -3.67] | -5.07 [-8.29, -2.22] | BETTER | BETTER |
| mass_all | mass | all | F1 - S | 243 | 51 | 7.3 | 11.9 | -4.55 [-7.02, -2.43] | -0.65 [-3.06, 0.00] | BETTER | NO RESOLVABLE DIFFERENCE |
| mass_all | mass | all | F2 - F1 | 243 | 51 | 6.0 | 7.3 | -1.35 [-3.09, -0.26] | -0.05 [-0.26, -0.02] | BETTER | BETTER |
| mass_all | mass | seen | F2 - S | 243 | 51 | 6.0 | 11.9 | -5.90 [-8.53, -3.67] | -5.07 [-8.29, -2.22] | BETTER | BETTER |
| mass_all | mass | seen | F1 - S | 243 | 51 | 7.3 | 11.9 | -4.55 [-7.02, -2.43] | -0.65 [-3.06, 0.00] | BETTER | NO RESOLVABLE DIFFERENCE |
| mass_all | mass | seen | F2 - F1 | 243 | 51 | 6.0 | 7.3 | -1.35 [-3.09, -0.26] | -0.05 [-0.26, -0.02] | BETTER | BETTER |
| mass_all | mass | R12 | F2 - S | 178 | 36 | 5.6 | 11.2 | -5.53 [-8.01, -2.98] | -3.96 [-8.17, -2.06] | BETTER | BETTER |
| mass_all | mass | R12 | F1 - S | 178 | 36 | 5.7 | 11.2 | -5.43 [-7.80, -2.88] | -4.24 [-7.91, -2.11] | BETTER | BETTER |
| mass_all | mass | R12 | F2 - F1 | 178 | 36 | 5.6 | 5.7 | -0.10 [-0.75, 0.30] | -0.03 [-0.09, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_all | mass | R2 | F2 - S | 65 | 17 | 6.5 | 14.6 | -8.13 [-24.87, -2.23] | -7.84 [-23.02, -2.09] | BETTER | BETTER |
| mass_v1def | mass | all | F2 - S | 209 | 46 | 4.6 | 10.5 | -5.82 [-8.11, -3.20] | -4.88 [-8.17, -2.22] | BETTER | BETTER |
| mass_v1def | mass | all | F1 - S | 209 | 46 | 6.0 | 10.5 | -4.41 [-7.01, -2.29] | -2.10 [-4.80, 0.00] | BETTER | NO RESOLVABLE DIFFERENCE |
| mass_v1def | mass | all | F2 - F1 | 209 | 46 | 4.6 | 6.0 | -1.41 [-2.23, 0.00] | -0.05 [-0.22, 0.00] | NO RESOLVABLE DIFFERENCE | BETTER |
| mass_v1def | mass | seen | F2 - S | 209 | 46 | 4.6 | 10.5 | -5.82 [-8.11, -3.20] | -4.88 [-8.17, -2.22] | BETTER | BETTER |
| mass_v1def | mass | seen | F1 - S | 209 | 46 | 6.0 | 10.5 | -4.41 [-7.01, -2.29] | -2.10 [-4.80, 0.00] | BETTER | NO RESOLVABLE DIFFERENCE |
| mass_v1def | mass | seen | F2 - F1 | 209 | 46 | 4.6 | 6.0 | -1.41 [-2.23, 0.00] | -0.05 [-0.22, 0.00] | NO RESOLVABLE DIFFERENCE | BETTER |
| mass_v1def | mass | R12 | F2 - S | 166 | 36 | 4.6 | 10.6 | -5.99 [-8.37, -2.95] | -4.26 [-8.30, -2.15] | BETTER | BETTER |
| mass_v1def | mass | R12 | F1 - S | 166 | 36 | 4.9 | 10.6 | -5.75 [-8.19, -2.87] | -4.33 [-8.04, -2.16] | BETTER | BETTER |
| mass_v1def | mass | R12 | F2 - F1 | 166 | 36 | 4.6 | 4.9 | -0.24 [-0.71, 0.27] | -0.03 [-0.10, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_v1def | mass | R2 | F2 - S | 43 | 12 | 4.7 | 10.4 | -5.72 [-15.57, -1.24] | -6.77 [-16.64, -0.76] | BETTER | BETTER |
| mass_flagged | mass | all | F2 - S | 17 | 13 | 25.5 | 19.0 | 6.56 [-17.75, 24.53] | -0.77 [-8.64, 3.07] | DISAGREE | NO RESOLVABLE DIFFERENCE |
| mass_flagged | mass | all | F1 - S | 17 | 13 | 34.3 | 19.0 | 15.29 [-2.82, 24.08] | 0.00 [-5.27, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_flagged | mass | all | F2 - F1 | 17 | 13 | 25.5 | 34.3 | -8.73 [-17.75, 3.40] | -0.02 [-0.28, 1.25] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_flagged | mass | seen | F2 - S | 17 | 13 | 25.5 | 19.0 | 6.56 [-17.75, 24.53] | -0.77 [-8.64, 3.07] | DISAGREE | NO RESOLVABLE DIFFERENCE |
| mass_flagged | mass | seen | F1 - S | 17 | 13 | 34.3 | 19.0 | 15.29 [-2.82, 24.08] | 0.00 [-5.27, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_flagged | mass | seen | F2 - F1 | 17 | 13 | 25.5 | 34.3 | -8.73 [-17.75, 3.40] | -0.02 [-0.28, 1.25] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_flagged | mass | R12 | F2 - S | 12 | 9 | 34.5 | 16.5 | 17.99 [-13.68, 32.70] | -1.33 [-9.22, 4.68] | DISAGREE | NO RESOLVABLE DIFFERENCE |
| mass_flagged | mass | R12 | F1 - S | 12 | 9 | 33.2 | 16.5 | 16.65 [-13.35, 31.28] | -1.30 [-8.95, 4.58] | DISAGREE | NO RESOLVABLE DIFFERENCE |
| mass_flagged | mass | R12 | F2 - F1 | 12 | 9 | 34.5 | 33.2 | 1.34 [-0.33, 1.43] | -0.03 [-0.28, 0.10] | DISAGREE | NO RESOLVABLE DIFFERENCE |
| mass_flagged | mass | R2 | F2 - S | 5 | 4 | 19.4 | 34.3 | -14.89 [-27.59, 3.91] | 2.90 [-27.59, 3.07] | not assessed (fewer than 5 families) | not assessed (fewer than 5 families) |
| kcal_primary | kcal_e0 | all | F2 - S | 207 | 46 | 10.4 | 15.9 | -5.51 [-10.01, -2.15] | -5.07 [-8.61, -1.80] | BETTER | BETTER |
| kcal_primary | kcal_e0 | all | F1 - S | 207 | 46 | 12.3 | 15.9 | -3.63 [-7.90, -0.88] | -0.79 [-5.33, 0.00] | BETTER | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e0 | all | F2 - F1 | 207 | 46 | 10.4 | 12.3 | -1.88 [-3.62, -0.24] | -0.13 [-0.25, 0.00] | BETTER | BETTER |
| kcal_primary | kcal_e1 | all | F2 - S | 207 | 46 | 7.6 | 15.9 | -8.30 [-12.80, -4.33] | -4.56 [-7.43, -2.25] | BETTER | BETTER |
| kcal_primary | kcal_e1 | all | F1 - S | 207 | 46 | 9.1 | 15.9 | -6.78 [-10.64, -3.18] | -1.92 [-4.37, 0.00] | BETTER | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e1 | all | F2 - F1 | 207 | 46 | 7.6 | 9.1 | -1.52 [-3.43, -0.25] | -0.05 [-0.24, 0.00] | BETTER | BETTER |
| kcal_primary | kcal_e0 | seen | F2 - S | 207 | 46 | 10.4 | 15.9 | -5.51 [-10.01, -2.15] | -5.07 [-8.61, -1.80] | BETTER | BETTER |
| kcal_primary | kcal_e0 | seen | F1 - S | 207 | 46 | 12.3 | 15.9 | -3.63 [-7.90, -0.88] | -0.79 [-5.33, 0.00] | BETTER | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e0 | seen | F2 - F1 | 207 | 46 | 10.4 | 12.3 | -1.88 [-3.62, -0.24] | -0.13 [-0.25, 0.00] | BETTER | BETTER |
| kcal_primary | kcal_e1 | seen | F2 - S | 207 | 46 | 7.6 | 15.9 | -8.30 [-12.80, -4.33] | -4.56 [-7.43, -2.25] | BETTER | BETTER |
| kcal_primary | kcal_e1 | seen | F1 - S | 207 | 46 | 9.1 | 15.9 | -6.78 [-10.64, -3.18] | -1.92 [-4.37, 0.00] | BETTER | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e1 | seen | F2 - F1 | 207 | 46 | 7.6 | 9.1 | -1.52 [-3.43, -0.25] | -0.05 [-0.24, 0.00] | BETTER | BETTER |
| kcal_primary | kcal_e0 | R12 | F2 - S | 164 | 36 | 11.8 | 16.0 | -4.21 [-10.59, -1.19] | -4.63 [-9.72, -0.81] | BETTER | BETTER |
| kcal_primary | kcal_e0 | R12 | F1 - S | 164 | 36 | 12.1 | 16.0 | -3.90 [-10.36, -1.04] | -4.47 [-9.55, -0.79] | BETTER | BETTER |
| kcal_primary | kcal_e0 | R12 | F2 - F1 | 164 | 36 | 11.8 | 12.1 | -0.32 [-0.65, 0.46] | -0.04 [-0.18, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e1 | R12 | F2 - S | 164 | 36 | 9.0 | 17.0 | -7.99 [-13.79, -4.30] | -4.10 [-8.08, -1.96] | BETTER | BETTER |
| kcal_primary | kcal_e1 | R12 | F1 - S | 164 | 36 | 8.9 | 17.0 | -8.12 [-13.62, -4.21] | -4.14 [-7.91, -1.93] | BETTER | BETTER |
| kcal_primary | kcal_e1 | R12 | F2 - F1 | 164 | 36 | 9.0 | 8.9 | 0.13 [-0.78, 0.56] | -0.04 [-0.17, 0.00] | DISAGREE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e0 | R2 | F2 - S | 43 | 12 | 7.8 | 14.3 | -6.52 [-16.18, -1.78] | -6.00 [-13.23, -0.76] | BETTER | BETTER |
| kcal_primary | kcal_e1 | R2 | F2 - S | 43 | 12 | 6.1 | 10.4 | -4.26 [-16.93, -0.98] | -5.69 [-13.23, -0.76] | BETTER | BETTER |
| kcal_all | kcal_e0 | all | F2 - S | 241 | 51 | 11.1 | 16.8 | -5.66 [-11.68, -2.93] | -5.27 [-8.78, -1.95] | BETTER | BETTER |
| kcal_all | kcal_e0 | all | F1 - S | 241 | 51 | 13.7 | 16.8 | -3.09 [-7.60, -0.83] | 0.00 [-2.72, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e0 | all | F2 - F1 | 241 | 51 | 11.1 | 13.7 | -2.57 [-5.43, -0.93] | -0.17 [-0.26, -0.02] | BETTER | BETTER |
| kcal_all | kcal_e1 | all | F2 - S | 241 | 51 | 8.3 | 16.9 | -8.57 [-14.49, -5.32] | -4.58 [-7.80, -2.25] | BETTER | BETTER |
| kcal_all | kcal_e1 | all | F1 - S | 241 | 51 | 11.6 | 16.9 | -5.29 [-9.99, -2.95] | -0.14 [-2.84, 0.00] | BETTER | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e1 | all | F2 - F1 | 241 | 51 | 8.3 | 11.6 | -3.27 [-6.30, -0.88] | -0.09 [-0.26, -0.04] | BETTER | BETTER |
| kcal_all | kcal_e0 | seen | F2 - S | 241 | 51 | 11.1 | 16.8 | -5.66 [-11.68, -2.93] | -5.27 [-8.78, -1.95] | BETTER | BETTER |
| kcal_all | kcal_e0 | seen | F1 - S | 241 | 51 | 13.7 | 16.8 | -3.09 [-7.60, -0.83] | 0.00 [-2.72, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e0 | seen | F2 - F1 | 241 | 51 | 11.1 | 13.7 | -2.57 [-5.43, -0.93] | -0.17 [-0.26, -0.02] | BETTER | BETTER |
| kcal_all | kcal_e1 | seen | F2 - S | 241 | 51 | 8.3 | 16.9 | -8.57 [-14.49, -5.32] | -4.58 [-7.80, -2.25] | BETTER | BETTER |
| kcal_all | kcal_e1 | seen | F1 - S | 241 | 51 | 11.6 | 16.9 | -5.29 [-9.99, -2.95] | -0.14 [-2.84, 0.00] | BETTER | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e1 | seen | F2 - F1 | 241 | 51 | 8.3 | 11.6 | -3.27 [-6.30, -0.88] | -0.09 [-0.26, -0.04] | BETTER | BETTER |
| kcal_all | kcal_e0 | R12 | F2 - S | 176 | 36 | 11.9 | 16.0 | -4.05 [-9.85, -1.06] | -4.33 [-9.17, -0.81] | BETTER | BETTER |
| kcal_all | kcal_e0 | R12 | F1 - S | 176 | 36 | 12.2 | 16.0 | -3.75 [-9.59, -0.92] | -4.18 [-8.95, -0.79] | BETTER | BETTER |
| kcal_all | kcal_e0 | R12 | F2 - F1 | 176 | 36 | 11.9 | 12.2 | -0.30 [-0.66, 0.36] | -0.04 [-0.18, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e1 | R12 | F2 - S | 176 | 36 | 9.5 | 17.0 | -7.54 [-13.14, -3.92] | -3.42 [-7.08, -1.93] | BETTER | BETTER |
| kcal_all | kcal_e1 | R12 | F1 - S | 176 | 36 | 9.1 | 17.0 | -7.85 [-12.90, -3.80] | -3.48 [-7.02, -1.91] | BETTER | BETTER |
| kcal_all | kcal_e1 | R12 | F2 - F1 | 176 | 36 | 9.5 | 9.1 | 0.31 [-0.69, 0.52] | -0.04 [-0.12, 0.00] | DISAGREE | BETTER |
| kcal_all | kcal_e0 | R2 | F2 - S | 65 | 17 | 8.0 | 19.4 | -11.40 [-24.64, -5.14] | -7.02 [-21.28, -2.28] | BETTER | BETTER |
| kcal_all | kcal_e1 | R2 | F2 - S | 65 | 17 | 6.6 | 16.8 | -10.17 [-24.77, -4.03] | -6.77 [-23.02, -2.09] | BETTER | BETTER |
| kcal_flagged | kcal_e0 | all | F2 - S | 34 | 17 | 13.4 | 31.6 | -18.13 [-26.97, 5.68] | -7.37 [-26.74, -0.74] | NO RESOLVABLE DIFFERENCE | BETTER |
| kcal_flagged | kcal_e0 | all | F1 - S | 34 | 17 | 32.6 | 31.6 | 1.02 [-1.59, 12.53] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e0 | all | F2 - F1 | 34 | 17 | 13.4 | 32.6 | -19.15 [-27.21, 0.32] | -0.67 [-26.74, -0.03] | NO RESOLVABLE DIFFERENCE | BETTER |
| kcal_flagged | kcal_e1 | all | F2 - S | 34 | 17 | 13.4 | 31.6 | -18.13 [-26.57, 6.09] | -7.37 [-26.74, -0.74] | NO RESOLVABLE DIFFERENCE | BETTER |
| kcal_flagged | kcal_e1 | all | F1 - S | 34 | 17 | 32.6 | 31.6 | 1.02 [-1.59, 12.65] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e1 | all | F2 - F1 | 34 | 17 | 13.4 | 32.6 | -19.15 [-26.90, 0.32] | -0.67 [-26.74, -0.03] | NO RESOLVABLE DIFFERENCE | BETTER |
| kcal_flagged | kcal_e0 | seen | F2 - S | 34 | 17 | 13.4 | 31.6 | -18.13 [-26.97, 5.68] | -7.37 [-26.74, -0.74] | NO RESOLVABLE DIFFERENCE | BETTER |
| kcal_flagged | kcal_e0 | seen | F1 - S | 34 | 17 | 32.6 | 31.6 | 1.02 [-1.59, 12.53] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e0 | seen | F2 - F1 | 34 | 17 | 13.4 | 32.6 | -19.15 [-27.21, 0.32] | -0.67 [-26.74, -0.03] | NO RESOLVABLE DIFFERENCE | BETTER |
| kcal_flagged | kcal_e1 | seen | F2 - S | 34 | 17 | 13.4 | 31.6 | -18.13 [-26.57, 6.09] | -7.37 [-26.74, -0.74] | NO RESOLVABLE DIFFERENCE | BETTER |
| kcal_flagged | kcal_e1 | seen | F1 - S | 34 | 17 | 32.6 | 31.6 | 1.02 [-1.59, 12.65] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e1 | seen | F2 - F1 | 34 | 17 | 13.4 | 32.6 | -19.15 [-26.90, 0.32] | -0.67 [-26.74, -0.03] | NO RESOLVABLE DIFFERENCE | BETTER |
| kcal_flagged | kcal_e0 | R12 | F2 - S | 12 | 9 | 35.2 | 22.1 | 13.06 [-13.22, 31.30] | -1.18 [-9.22, 5.68] | DISAGREE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e0 | R12 | F1 - S | 12 | 9 | 35.1 | 22.1 | 13.01 [-12.90, 30.37] | -1.15 [-8.95, 5.56] | DISAGREE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e0 | R12 | F2 - F1 | 12 | 9 | 35.2 | 35.1 | 0.04 [-0.32, 1.43] | -0.03 [-0.28, 0.12] | DISAGREE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e1 | R12 | F2 - S | 12 | 9 | 35.2 | 21.0 | 14.14 [-13.22, 31.80] | -1.20 [-9.22, 5.68] | DISAGREE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e1 | R12 | F1 - S | 12 | 9 | 35.1 | 21.0 | 14.10 [-12.90, 30.98] | -1.17 [-8.95, 5.56] | DISAGREE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e1 | R12 | F2 - F1 | 12 | 9 | 35.2 | 35.1 | 0.04 [-0.32, 1.43] | -0.03 [-0.28, 0.12] | DISAGREE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e0 | R2 | F2 - S | 22 | 8 | 9.2 | 32.6 | -23.39 [-28.49, -2.18] | -23.27 [-27.59, -0.74] | BETTER | BETTER |
| kcal_flagged | kcal_e1 | R2 | F2 - S | 22 | 8 | 9.2 | 32.6 | -23.39 [-28.49, -2.18] | -23.27 [-27.59, -0.74] | BETTER | BETTER |

## Coverage of the 80 % ranges at true volume (the half-width of the function's own density source)

| line | quantity | stratum | function | source | n | n fam | covered | share [CI] |
|---|---|---|---|---|---|---|---|---|
| mass_primary | mass | all | F1 | row+shipped rule | 226 | 51 | 184 | 81.4 % [73.6, 88.5] |
| mass_primary | mass | all | F2 | row | 226 | 51 | 199 | 88.1 % [82.1, 93.5] |
| mass_primary | mass | seen | F1 | row+shipped rule | 226 | 51 | 184 | 81.4 % [73.6, 88.5] |
| mass_primary | mass | seen | F2 | row | 226 | 51 | 199 | 88.1 % [82.1, 93.5] |
| mass_primary | mass | R12 | F1 | row | 166 | 36 | 145 | 87.3 % [80.1, 93.7] |
| mass_primary | mass | R12 | F2 | row | 166 | 36 | 146 | 88.0 % [80.7, 94.3] |
| mass_primary | mass | R2 | F1 | shipped rule | 60 | 17 | 39 | 65.0 % [45.3, 82.2] |
| mass_primary | mass | R2 | F2 | row | 60 | 17 | 53 | 88.3 % [78.6, 98.0] |
| mass_all | mass | all | F1 | row+shipped rule | 243 | 51 | 189 | 77.8 % [70.3, 84.8] |
| mass_all | mass | all | F2 | row | 243 | 51 | 204 | 84.0 % [78.0, 89.4] |
| mass_all | mass | seen | F1 | row+shipped rule | 243 | 51 | 189 | 77.8 % [70.3, 84.8] |
| mass_all | mass | seen | F2 | row | 243 | 51 | 204 | 84.0 % [78.0, 89.4] |
| mass_all | mass | R12 | F1 | row | 178 | 36 | 148 | 83.1 % [76.1, 89.9] |
| mass_all | mass | R12 | F2 | row | 178 | 36 | 150 | 84.3 % [77.2, 90.8] |
| mass_all | mass | R2 | F1 | shipped rule | 65 | 17 | 41 | 63.1 % [45.6, 79.0] |
| mass_all | mass | R2 | F2 | row | 65 | 17 | 54 | 83.1 % [73.1, 92.9] |
| mass_v1def | mass | all | F1 | row+shipped rule | 209 | 46 | 179 | 85.6 % [79.0, 91.6] |
| mass_v1def | mass | all | F2 | row | 209 | 46 | 185 | 88.5 % [82.2, 94.2] |
| mass_v1def | mass | seen | F1 | row+shipped rule | 209 | 46 | 179 | 85.6 % [79.0, 91.6] |
| mass_v1def | mass | seen | F2 | row | 209 | 46 | 185 | 88.5 % [82.2, 94.2] |
| mass_v1def | mass | R12 | F1 | row | 166 | 36 | 145 | 87.3 % [80.1, 93.7] |
| mass_v1def | mass | R12 | F2 | row | 166 | 36 | 146 | 88.0 % [80.7, 94.3] |
| mass_v1def | mass | R2 | F1 | shipped rule | 43 | 12 | 34 | 79.1 % [65.9, 93.3] |
| mass_v1def | mass | R2 | F2 | row | 43 | 12 | 39 | 90.7 % [80.8, 100.0] |
| mass_flagged | mass | all | F1 | row+shipped rule | 17 | 13 | 5 | 29.4 % [5.9, 56.2] |
| mass_flagged | mass | all | F2 | row | 17 | 13 | 5 | 29.4 % [10.5, 53.3] |
| mass_flagged | mass | seen | F1 | row+shipped rule | 17 | 13 | 5 | 29.4 % [5.9, 56.2] |
| mass_flagged | mass | seen | F2 | row | 17 | 13 | 5 | 29.4 % [10.5, 53.3] |
| mass_flagged | mass | R12 | F1 | row | 12 | 9 | 3 | 25.0 % [0.0, 55.6] |
| mass_flagged | mass | R12 | F2 | row | 12 | 9 | 4 | 33.3 % [7.7, 63.6] |
| mass_flagged | mass | R2 | F1 | shipped rule | 5 | 4 (not assessed (fewer than 5 families)) | 2 | 40.0 % [0.0, 85.7] |
| mass_flagged | mass | R2 | F2 | row | 5 | 4 (not assessed (fewer than 5 families)) | 1 | 20.0 % [0.0, 75.0] |
| kcal_primary | kcal_e0 | all | F1 | row+shipped rule | 207 | 46 | 176 | 85.0 % [76.5, 92.1] |
| kcal_primary | kcal_e0 | all | F2 | row | 207 | 46 | 170 | 82.1 % [72.3, 90.4] |
| kcal_primary | kcal_e1 | all | F1 | row+shipped rule | 207 | 46 | 172 | 83.1 % [72.5, 92.1] |
| kcal_primary | kcal_e1 | all | F2 | row | 207 | 46 | 170 | 82.1 % [71.4, 91.3] |
| kcal_primary | kcal_e0 | seen | F1 | row+shipped rule | 207 | 46 | 176 | 85.0 % [76.5, 92.1] |
| kcal_primary | kcal_e0 | seen | F2 | row | 207 | 46 | 170 | 82.1 % [72.3, 90.4] |
| kcal_primary | kcal_e1 | seen | F1 | row+shipped rule | 207 | 46 | 172 | 83.1 % [72.5, 92.1] |
| kcal_primary | kcal_e1 | seen | F2 | row | 207 | 46 | 170 | 82.1 % [71.4, 91.3] |
| kcal_primary | kcal_e0 | R12 | F1 | row | 164 | 36 | 139 | 84.8 % [74.5, 93.1] |
| kcal_primary | kcal_e0 | R12 | F2 | row | 164 | 36 | 132 | 80.5 % [68.8, 90.6] |
| kcal_primary | kcal_e1 | R12 | F1 | row | 164 | 36 | 135 | 82.3 % [68.9, 93.3] |
| kcal_primary | kcal_e1 | R12 | F2 | row | 164 | 36 | 132 | 80.5 % [67.2, 91.7] |
| kcal_primary | kcal_e0 | R2 | F1 | shipped rule | 43 | 12 | 37 | 86.0 % [69.2, 97.1] |
| kcal_primary | kcal_e0 | R2 | F2 | row | 43 | 12 | 38 | 88.4 % [73.3, 100.0] |
| kcal_primary | kcal_e1 | R2 | F1 | shipped rule | 43 | 12 | 37 | 86.0 % [69.2, 97.1] |
| kcal_primary | kcal_e1 | R2 | F2 | row | 43 | 12 | 38 | 88.4 % [73.3, 100.0] |
| kcal_all | kcal_e0 | all | F1 | row+shipped rule | 241 | 51 | 193 | 80.1 % [71.9, 87.0] |
| kcal_all | kcal_e0 | all | F2 | row | 241 | 51 | 191 | 79.3 % [70.3, 86.9] |
| kcal_all | kcal_e1 | all | F1 | row+shipped rule | 241 | 51 | 189 | 78.4 % [68.3, 86.7] |
| kcal_all | kcal_e1 | all | F2 | row | 241 | 51 | 191 | 79.3 % [69.6, 87.2] |
| kcal_all | kcal_e0 | seen | F1 | row+shipped rule | 241 | 51 | 193 | 80.1 % [71.9, 87.0] |
| kcal_all | kcal_e0 | seen | F2 | row | 241 | 51 | 191 | 79.3 % [70.3, 86.9] |
| kcal_all | kcal_e1 | seen | F1 | row+shipped rule | 241 | 51 | 189 | 78.4 % [68.3, 86.7] |
| kcal_all | kcal_e1 | seen | F2 | row | 241 | 51 | 191 | 79.3 % [69.6, 87.2] |
| kcal_all | kcal_e0 | R12 | F1 | row | 176 | 36 | 144 | 81.8 % [72.5, 89.6] |
| kcal_all | kcal_e0 | R12 | F2 | row | 176 | 36 | 137 | 77.8 % [67.0, 87.5] |
| kcal_all | kcal_e1 | R12 | F1 | row | 176 | 36 | 140 | 79.5 % [67.1, 89.7] |
| kcal_all | kcal_e1 | R12 | F2 | row | 176 | 36 | 137 | 77.8 % [65.5, 88.2] |
| kcal_all | kcal_e0 | R2 | F1 | shipped rule | 65 | 17 | 49 | 75.4 % [55.8, 89.6] |
| kcal_all | kcal_e0 | R2 | F2 | row | 65 | 17 | 54 | 83.1 % [68.5, 93.4] |
| kcal_all | kcal_e1 | R2 | F1 | shipped rule | 65 | 17 | 49 | 75.4 % [55.8, 89.6] |
| kcal_all | kcal_e1 | R2 | F2 | row | 65 | 17 | 54 | 83.1 % [68.5, 93.4] |
| kcal_flagged | kcal_e0 | all | F1 | row+shipped rule | 34 | 17 | 17 | 50.0 % [25.9, 70.6] |
| kcal_flagged | kcal_e0 | all | F2 | row | 34 | 17 | 21 | 61.8 % [37.5, 79.6] |
| kcal_flagged | kcal_e1 | all | F1 | row+shipped rule | 34 | 17 | 17 | 50.0 % [25.9, 70.6] |
| kcal_flagged | kcal_e1 | all | F2 | row | 34 | 17 | 21 | 61.8 % [37.5, 79.6] |
| kcal_flagged | kcal_e0 | seen | F1 | row+shipped rule | 34 | 17 | 17 | 50.0 % [25.9, 70.6] |
| kcal_flagged | kcal_e0 | seen | F2 | row | 34 | 17 | 21 | 61.8 % [37.5, 79.6] |
| kcal_flagged | kcal_e1 | seen | F1 | row+shipped rule | 34 | 17 | 17 | 50.0 % [25.9, 70.6] |
| kcal_flagged | kcal_e1 | seen | F2 | row | 34 | 17 | 21 | 61.8 % [37.5, 79.6] |
| kcal_flagged | kcal_e0 | R12 | F1 | row | 12 | 9 | 5 | 41.7 % [16.7, 66.7] |
| kcal_flagged | kcal_e0 | R12 | F2 | row | 12 | 9 | 5 | 41.7 % [16.7, 66.7] |
| kcal_flagged | kcal_e1 | R12 | F1 | row | 12 | 9 | 5 | 41.7 % [16.7, 66.7] |
| kcal_flagged | kcal_e1 | R12 | F2 | row | 12 | 9 | 5 | 41.7 % [16.7, 66.7] |
| kcal_flagged | kcal_e0 | R2 | F1 | shipped rule | 22 | 8 | 12 | 54.5 % [18.8, 81.0] |
| kcal_flagged | kcal_e0 | R2 | F2 | row | 22 | 8 | 16 | 72.7 % [41.7, 90.9] |
| kcal_flagged | kcal_e1 | R2 | F1 | shipped rule | 22 | 8 | 12 | 54.5 % [18.8, 81.0] |
| kcal_flagged | kcal_e1 | R2 | F2 | row | 22 | 8 | 16 | 72.7 % [41.7, 90.9] |

## By shipped kind (primary lines, all objects)

| line, kind, function, measure | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| mass_primary, pieces, S, mass | 123 | 28 | 17.6 [12.9, 24.7] | 19.4 [16.5, 22.8] | 35.5 [32.4, 42.3] | -4.0 [-14.4, 6.6] |
| mass_primary, pieces, F1, mass | 123 | 28 | 9.8 [6.9, 13.9] | 13.8 [10.4, 17.5] | 33.1 [24.8, 40.1] | -1.6 [-4.2, 2.0] |
| mass_primary, pieces, F2, mass | 123 | 28 | 7.9 [6.5, 10.6] | 10.2 [8.2, 12.5] | 23.4 [16.3, 27.1] | -1.7 [-3.0, 1.1] |
| mass_primary, pile, S, mass | 13 | 6 | 29.7 [11.9, 31.5] | 23.0 [12.5, 29.3] | 31.6 [17.7, 33.5] | -29.7 [-31.5, -9.1] |
| mass_primary, pile, F1, mass | 13 | 6 | 11.2 [6.4, 31.5] | 15.7 [7.1, 25.6] | 31.6 [10.9, 33.5] | -11.2 [-31.5, 3.1] |
| mass_primary, pile, F2, mass | 13 | 6 | 6.1 [4.1, 9.5] | 6.2 [4.9, 8.3] | 10.3 [6.4, 11.3] | -4.4 [-6.4, 3.8] |
| mass_primary, puree, S, mass | 7 | 1 (not assessed (fewer than 5 families)) | 4.8 [4.8, 4.8] | 7.8 [7.8, 7.8] | 14.4 [14.4, 14.4] | 2.8 [2.8, 2.8] |
| mass_primary, puree, F1, mass | 7 | 1 (not assessed (fewer than 5 families)) | 4.3 [4.3, 4.3] | 6.6 [6.6, 6.6] | 13.8 [13.8, 13.8] | 0.2 [0.2, 0.2] |
| mass_primary, puree, F2, mass | 7 | 1 (not assessed (fewer than 5 families)) | 4.3 [4.3, 4.3] | 6.6 [6.6, 6.6] | 13.7 [13.7, 13.7] | 0.1 [0.1, 0.1] |
| mass_primary, single, S, mass | 51 | 12 | 2.9 [1.4, 4.9] | 4.5 [2.8, 6.2] | 10.4 [5.7, 14.2] | 0.0 [-3.1, 1.4] |
| mass_primary, single, F1, mass | 51 | 12 | 2.2 [1.6, 4.0] | 4.1 [2.4, 6.1] | 10.2 [4.7, 14.2] | -0.3 [-2.6, 0.2] |
| mass_primary, single, F2, mass | 51 | 12 | 2.0 [1.2, 3.8] | 3.4 [2.0, 5.1] | 6.8 [4.1, 8.8] | -0.2 [-1.1, 0.6] |
| mass_primary, solid, S, mass | 32 | 5 | 10.5 [5.9, 14.2] | 13.4 [8.4, 17.4] | 19.6 [14.4, 36.2] | -9.9 [-14.2, 1.2] |
| mass_primary, solid, F1, mass | 32 | 5 | 4.4 [3.1, 9.8] | 8.7 [3.5, 15.6] | 14.0 [6.2, 36.2] | -1.0 [-6.4, 2.1] |
| mass_primary, solid, F2, mass | 32 | 5 | 3.3 [2.4, 4.2] | 5.5 [3.0, 8.7] | 13.5 [5.5, 18.1] | -0.9 [-2.2, 0.1] |
| kcal_primary, pieces, S, kcal_e0 | 110 | 25 | 20.3 [12.6, 25.9] | 22.1 [18.3, 26.5] | 41.1 [35.6, 49.4] | -6.3 [-12.5, 9.5] |
| kcal_primary, pieces, F1, kcal_e0 | 110 | 25 | 12.2 [7.5, 16.2] | 15.8 [12.1, 19.5] | 36.8 [28.9, 45.8] | -1.2 [-4.5, 2.3] |
| kcal_primary, pieces, F2, kcal_e0 | 110 | 25 | 10.2 [7.2, 15.0] | 13.9 [10.7, 17.3] | 31.5 [23.9, 40.0] | -1.5 [-4.1, 1.9] |
| kcal_primary, pieces, S, kcal_e1 | 110 | 25 | 21.1 [14.5, 25.5] | 22.1 [18.5, 26.2] | 41.1 [35.2, 49.4] | -2.7 [-12.2, 9.8] |
| kcal_primary, pieces, F1, kcal_e1 | 110 | 25 | 9.8 [6.8, 15.7] | 15.2 [11.4, 19.1] | 36.8 [28.9, 45.8] | -0.8 [-3.1, 3.7] |
| kcal_primary, pieces, F2, kcal_e1 | 110 | 25 | 9.0 [6.5, 11.9] | 13.3 [10.0, 16.9] | 31.5 [23.9, 40.0] | -1.0 [-2.8, 2.0] |
| kcal_primary, pile, S, kcal_e0 | 9 | 5 | 21.6 [15.9, 36.9] | 25.2 [13.5, 33.4] | 37.5 [18.7, 39.3] | -19.3 [-36.9, 3.9] |
| kcal_primary, pile, F1, kcal_e0 | 9 | 5 | 13.8 [11.6, 16.8] | 15.0 [12.0, 18.1] | 19.7 [15.0, 31.2] | -13.6 [-16.8, 9.2] |
| kcal_primary, pile, F2, kcal_e0 | 9 | 5 | 12.6 [7.9, 14.2] | 13.3 [9.7, 16.6] | 17.6 [12.1, 30.7] | -11.3 [-14.2, 9.5] |
| kcal_primary, pile, S, kcal_e1 | 9 | 5 | 29.7 [15.9, 56.6] | 30.4 [13.5, 48.5] | 58.7 [18.7, 67.4] | -29.7 [-56.6, 3.9] |
| kcal_primary, pile, F1, kcal_e1 | 9 | 5 | 11.6 [7.3, 50.8] | 20.6 [8.2, 42.1] | 53.2 [11.6, 63.0] | -7.4 [-50.8, 9.2] |
| kcal_primary, pile, F2, kcal_e1 | 9 | 5 | 9.5 [6.2, 50.4] | 18.9 [6.5, 41.5] | 52.9 [7.7, 62.7] | -6.3 [-50.4, 9.5] |
| kcal_primary, puree, S, kcal_e0 | 7 | 1 (not assessed (fewer than 5 families)) | 53.1 [53.1, 53.1] | 49.2 [49.2, 49.2] | 56.9 [56.9, 56.9] | -53.1 [-53.1, -53.1] |
| kcal_primary, puree, F1, kcal_e0 | 7 | 1 (not assessed (fewer than 5 families)) | 54.3 [54.3, 54.3] | 50.5 [50.5, 50.5] | 58.0 [58.0, 58.0] | -54.3 [-54.3, -54.3] |
| kcal_primary, puree, F2, kcal_e0 | 7 | 1 (not assessed (fewer than 5 families)) | 54.3 [54.3, 54.3] | 50.5 [50.5, 50.5] | 58.1 [58.1, 58.1] | -54.3 [-54.3, -54.3] |
| kcal_primary, puree, S, kcal_e1 | 7 | 1 (not assessed (fewer than 5 families)) | 53.1 [53.1, 53.1] | 49.2 [49.2, 49.2] | 56.9 [56.9, 56.9] | -53.1 [-53.1, -53.1] |
| kcal_primary, puree, F1, kcal_e1 | 7 | 1 (not assessed (fewer than 5 families)) | 54.3 [54.3, 54.3] | 50.5 [50.5, 50.5] | 58.0 [58.0, 58.0] | -54.3 [-54.3, -54.3] |
| kcal_primary, puree, F2, kcal_e1 | 7 | 1 (not assessed (fewer than 5 families)) | 54.3 [54.3, 54.3] | 50.5 [50.5, 50.5] | 58.1 [58.1, 58.1] | -54.3 [-54.3, -54.3] |
| kcal_primary, single, S, kcal_e0 | 49 | 11 | 7.1 [3.9, 13.1] | 9.6 [6.3, 13.1] | 18.8 [13.2, 29.3] | -2.9 [-10.6, 1.1] |
| kcal_primary, single, F1, kcal_e0 | 49 | 11 | 8.5 [3.9, 13.1] | 9.7 [6.6, 13.0] | 17.8 [12.6, 27.0] | -2.9 [-11.7, 0.9] |
| kcal_primary, single, F2, kcal_e0 | 49 | 11 | 6.5 [3.9, 10.3] | 8.9 [6.2, 11.6] | 15.0 [10.7, 24.4] | -4.5 [-9.3, 1.0] |
| kcal_primary, single, S, kcal_e1 | 49 | 11 | 3.1 [1.4, 6.8] | 8.4 [3.2, 14.1] | 22.0 [6.3, 48.5] | 0.3 [-1.4, 1.7] |
| kcal_primary, single, F1, kcal_e1 | 49 | 11 | 2.2 [1.6, 6.4] | 8.1 [3.1, 13.4] | 21.1 [5.6, 44.1] | -0.2 [-1.8, 1.6] |
| kcal_primary, single, F2, kcal_e1 | 49 | 11 | 2.2 [1.2, 6.1] | 7.4 [2.5, 12.8] | 16.3 [4.0, 43.9] | 0.2 [-0.9, 1.4] |
| kcal_primary, solid, S, kcal_e0 | 32 | 5 | 16.9 [10.9, 33.5] | 21.9 [12.5, 29.3] | 34.8 [18.0, 56.0] | -14.5 [-33.5, -1.5] |
| kcal_primary, solid, F1, kcal_e0 | 32 | 5 | 18.4 [10.9, 23.7] | 19.8 [12.4, 24.7] | 30.5 [20.8, 56.0] | -11.0 [-23.7, -1.5] |
| kcal_primary, solid, F2, kcal_e0 | 32 | 5 | 14.1 [5.1, 23.5] | 16.0 [9.6, 20.9] | 25.9 [17.0, 32.3] | -8.7 [-23.5, 2.6] |
| kcal_primary, solid, S, kcal_e1 | 32 | 5 | 16.9 [10.9, 80.6] | 34.6 [12.5, 61.1] | 80.7 [18.0, 81.1] | -14.5 [-80.6, -1.5] |
| kcal_primary, solid, F1, kcal_e1 | 32 | 5 | 18.4 [10.9, 77.8] | 34.3 [12.4, 60.0] | 77.8 [20.8, 78.3] | -11.0 [-77.8, -1.5] |
| kcal_primary, solid, F2, kcal_e1 | 32 | 5 | 14.1 [4.6, 77.7] | 29.9 [10.0, 57.4] | 77.8 [17.9, 78.2] | -8.4 [-77.7, 2.6] |

## Per category (mass-ok objects: n, geometric-mean true density, the density each function used, bias in percent)

| category | family | status | n all | n mass-ok | d true | d S | d F1 | d F2 | bias S % | bias F1 % | bias F2 % | median APE S | F1 | F2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Apple | Apple | R12 | 7 | 6 | 0.849 | 0.850 | 0.849 | 0.849 | 0.1 | 0.0 | 0.0 | 1.6 | 1.5 | 1.5 |
| Asparagus | Asparagus | R2 | 2 | 2 | 0.925 | 0.528 | 0.528 | 0.818 | -42.9 | -42.9 | -11.5 | 42.1 | 42.1 | 14.8 |
| Avocado | Avocado | R2 | 3 | 3 | 0.991 | 1.000 | 1.000 | 0.992 | 0.9 | 0.9 | 0.1 | 1.4 | 1.4 | 1.0 |
| Bagel | Bagel | R2 | 8 | 8 | 0.362 | 0.450 | 0.450 | 0.367 | 24.4 | 24.4 | 1.4 | 26.2 | 26.2 | 8.2 |
| Baked_Potato | Baked_Potato+Sweet Potato | R2 | 6 | 6 | 1.020 | 1.080 | 1.080 | 1.025 | 5.8 | 5.8 | 0.5 | 6.6 | 6.6 | 6.6 |
| Banana | Banana | R12 | 7 | 7 | 0.954 | 0.980 | 0.956 | 0.956 | 2.7 | 0.2 | 0.2 | 1.4 | 2.2 | 2.2 |
| Bell Pepper | Bell Pepper | R2 | 3 | 3 | 0.853 | 0.630 | 0.630 | 0.813 | -26.1 | -26.1 | -4.6 | 33.5 | 33.5 | 23.8 |
| Breaded_Fish | Breaded_Fish | R12 | 9 | 7 | 0.758 | 0.739 | 0.756 | 0.757 | -2.5 | -0.2 | -0.2 | 4.9 | 2.7 | 2.7 |
| Broccoli | Broccoli | R12 | 7 | 7 | 0.593 | 0.659 | 0.598 | 0.597 | 11.2 | 1.0 | 0.8 | 7.0 | 3.9 | 4.0 |
| Burger | Burger | R12 | 6 | 5 | 0.519 | 0.571 | 0.525 | 0.524 | 10.0 | 1.2 | 1.0 | 9.0 | 5.0 | 5.2 |
| Cabbage | Cabbage | R2 | 3 | 3 | 0.640 | 0.634 | 0.634 | 0.639 | -1.0 | -1.0 | -0.2 | 6.6 | 6.6 | 7.5 |
| Cake | Cake | R12 | 4 | 4 | 0.676 | 0.415 | 0.628 | 0.636 | -38.6 | -7.0 | -5.8 | 38.9 | 27.8 | 26.8 |
| Carrot | Carrot | R12 | 6 | 4 | 1.008 | 1.050 | 1.014 | 1.013 | 4.1 | 0.6 | 0.5 | 4.3 | 7.5 | 7.6 |
| Cauliflower | Cauliflower | R2 | 4 | 3 | 0.807 | 0.524 | 0.524 | 0.754 | -35.1 | -35.1 | -6.6 | 35.1 | 35.1 | 6.6 |
| Chicken_breast | Chicken_breast+Chicken_thighs+Chicken_wings | R2 | 3 | 3 | 0.667 | 0.913 | 0.913 | 0.701 | 37.0 | 37.0 | 5.1 | 36.2 | 36.2 | 18.1 |
| Chicken_thighs | Chicken_breast+Chicken_thighs+Chicken_wings | R2 | 3 | 3 | 0.874 | 0.913 | 0.913 | 0.880 | 4.5 | 4.5 | 0.7 | 5.9 | 5.9 | 2.5 |
| Chicken_wings | Chicken_breast+Chicken_thighs+Chicken_wings | R2 | 3 | 3 | 0.840 | 0.739 | 0.739 | 0.823 | -11.9 | -11.9 | -2.0 | 10.5 | 10.5 | 13.6 |
| Cinnamon_Roll | Cinnamon_Roll | R12 | 7 | 6 | 0.391 | 0.433 | 0.395 | 0.395 | 10.7 | 1.1 | 0.9 | 10.6 | 5.2 | 5.0 |
| Cookies | Cookies | R12 | 5 | 5 | 0.765 | 0.600 | 0.742 | 0.746 | -21.5 | -2.9 | -2.4 | 21.0 | 8.2 | 8.3 |
| Corn dog | Corn dog | R12 | 5 | 5 | 0.687 | 0.800 | 0.700 | 0.698 | 16.5 | 1.9 | 1.5 | 14.5 | 4.1 | 4.4 |
| Corn_Stick | Corn_Stick | R2 | 6 | 4 | 0.926 | 0.630 | 0.630 | 0.884 | -32.0 | -32.0 | -4.6 | 31.6 | 31.6 | 4.0 |
| Crab cake | Crab cake | R12 | 4 | 4 | 0.797 | 1.000 | 0.825 | 0.820 | 25.5 | 3.4 | 2.8 | 28.5 | 6.5 | 6.4 |
| Croissant | Croissant | R12 | 5 | 4 | 0.267 | 0.250 | 0.265 | 0.265 | -6.5 | -1.0 | -0.8 | 5.8 | 3.2 | 3.2 |
| Cucumber | Cucumber | R2 | 2 | 1 | 1.034 | 1.000 | 1.000 | 1.022 | -3.3 | -3.3 | -1.2 | 3.3 | 3.3 | 1.2 |
| Doughnut | Doughnut | R12 | 6 | 6 | 0.434 | 0.433 | 0.434 | 0.434 | -0.2 | 0.0 | 0.0 | 14.1 | 14.2 | 14.2 |
| Edamame | Edamame | R2 | 1 | 1 | 0.812 | 0.676 | 0.676 | 0.760 | -16.8 | -16.8 | -6.4 | 16.8 | 16.8 | 6.4 |
| Egg | Egg | R2 | 3 | 3 | 1.038 | 1.030 | 1.030 | 1.037 | -0.8 | -0.8 | -0.1 | 5.5 | 5.5 | 6.1 |
| Falafel | Falafel | R12 | 5 | 4 | 0.884 | 0.800 | 0.871 | 0.873 | -9.5 | -1.5 | -1.2 | 9.2 | 1.2 | 0.9 |
| Green_Bean | Green_Bean | R2 | 3 | 3 | 0.994 | 0.528 | 0.528 | 0.900 | -46.9 | -46.9 | -9.5 | 48.0 | 48.0 | 11.4 |
| Kiwi | Kiwi | R12 | 5 | 4 | 1.010 | 1.000 | 1.008 | 1.009 | -1.0 | -0.1 | -0.1 | 0.7 | 0.5 | 0.5 |
| Lasagna | Lasagna | R12 | 1 | 1 | 0.853 | 0.955 | 0.894 | 0.889 | 11.9 | 4.8 | 4.1 | 11.9 | 4.8 | 4.1 |
| Lobster | Lobster | R12 | 2 | 2 | 0.611 | 0.571 | 0.600 | 0.602 | -6.5 | -1.7 | -1.5 | 9.9 | 10.4 | 10.4 |
| Mango | Mango | R12 | 5 | 5 | 0.981 | 1.000 | 0.983 | 0.983 | 1.9 | 0.2 | 0.2 | 0.8 | 1.6 | 1.5 |
| Meatloaf | Meatloaf | R12 | 5 | 5 | 1.085 | 0.922 | 1.064 | 1.068 | -15.0 | -2.0 | -1.6 | 15.5 | 3.8 | 4.2 |
| Melons | Melons | R12 | 6 | 6 | 0.884 | 0.676 | 0.860 | 0.864 | -23.6 | -2.8 | -2.3 | 27.6 | 16.4 | 16.5 |
| Muffin | Muffin | R12 | 5 | 5 | 0.539 | 0.400 | 0.520 | 0.523 | -25.8 | -3.6 | -3.0 | 31.7 | 16.2 | 16.3 |
| Omelet | Omelet | R12 | 7 | 7 | 0.904 | 0.930 | 0.906 | 0.906 | 2.9 | 0.3 | 0.2 | 4.8 | 4.3 | 4.3 |
| Onion | Onion | R12 | 5 | 3 | 0.919 | 0.676 | 0.867 | 0.876 | -26.4 | -5.7 | -4.7 | 27.0 | 6.4 | 5.4 |
| Pancake | Pancake | R12 | 5 | 5 | 0.521 | 0.433 | 0.509 | 0.511 | -16.9 | -2.3 | -1.8 | 14.8 | 12.1 | 12.6 |
| Pasta_mixed_dishes | Pasta_mixed_dishes | R12 | 2 | 2 | 0.800 | 0.675 | 0.765 | 0.771 | -15.6 | -4.3 | -3.6 | 15.4 | 7.1 | 7.2 |
| Peach | Peach | R2 | 2 | 1 | 0.946 | 1.000 | 1.000 | 0.965 | 5.7 | 5.7 | 2.0 | 5.7 | 5.7 | 2.0 |
| Pie | Pie | R12 | 6 | 6 | 0.810 | 0.790 | 0.808 | 0.809 | -2.5 | -0.3 | -0.2 | 11.0 | 11.2 | 11.2 |
| Pizza | Pizza | R12 | 3 | 3 | 0.523 | 0.550 | 0.528 | 0.527 | 5.2 | 1.0 | 0.8 | 23.7 | 26.7 | 26.9 |
| Pork_Chop | Pork_Chop | R2 | 3 | 3 | 1.046 | 0.922 | 0.922 | 1.025 | -11.8 | -11.8 | -2.0 | 11.4 | 11.4 | 1.5 |
| Salmon_Grill | Salmon_Grill | R12 | 8 | 8 | 1.062 | 0.913 | 1.049 | 1.052 | -14.0 | -1.2 | -1.0 | 13.8 | 2.9 | 2.8 |
| Sausages | Sausages | R12 | 3 | 3 | 1.073 | 1.000 | 1.059 | 1.061 | -6.8 | -1.3 | -1.1 | 4.9 | 1.5 | 1.8 |
| Shrimp | Shrimp | R2 | 2 | 2 | 0.732 | 0.541 | 0.541 | 0.685 | -26.1 | -26.1 | -6.4 | 25.8 | 25.8 | 8.5 |
| Strawberry | Strawberry | R12 | 3 | 3 | 0.878 | 0.609 | 0.819 | 0.829 | -30.6 | -6.7 | -5.6 | 31.0 | 7.2 | 6.1 |
| Sweet Potato | Baked_Potato+Sweet Potato | R12 | 3 | 3 | 1.060 | 1.100 | 1.067 | 1.066 | 3.8 | 0.7 | 0.6 | 2.6 | 1.0 | 1.1 |
| Tofu | Tofu | R12 | 4 | 4 | 0.892 | 1.048 | 0.914 | 0.910 | 17.5 | 2.4 | 2.0 | 15.6 | 5.0 | 4.9 |
| Tomato | Tomato+Tomato_slice | R2 | 5 | 5 | 1.097 | 1.000 | 1.000 | 1.087 | -8.9 | -8.9 | -0.9 | 8.4 | 8.4 | 2.6 |
| Tomato_slice | Tomato+Tomato_slice | R12 | 4 | 4 | 1.013 | 0.761 | 0.971 | 0.978 | -24.9 | -4.2 | -3.5 | 26.3 | 6.8 | 6.8 |
| Tortilla | Tortilla | R12 | 2 | 2 | 0.442 | 0.500 | 0.456 | 0.454 | 13.2 | 3.3 | 2.8 | 14.0 | 12.0 | 11.9 |
| Waffle | Waffle | R12 | 6 | 6 | 0.464 | 0.433 | 0.461 | 0.461 | -6.7 | -0.7 | -0.6 | 12.3 | 13.1 | 13.1 |
| Yeast_bread | Yeast_bread | R12 | 5 | 5 | 0.324 | 0.280 | 0.318 | 0.319 | -13.5 | -1.8 | -1.5 | 13.3 | 6.0 | 5.7 |
