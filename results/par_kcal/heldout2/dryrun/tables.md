> **path test on stand-ins, not a result**

# PAR/kcal: one scoring of the frozen versions 1 and 2 on held-out pool meshes at true volume (amendment A5)

Mode: dry-run.  Objects in the list: 59; scored: 59; left out (no weight or no volume): 0; categories 18, families 16.  Intervals: 95 % percentile bootstrap over whole families, 10000 resamples, seed 20261205; a cell with fewer than 5 families is printed and marked as not assessed (no word).

## Row status and populations

| status | n objects |
|---|---|
| R12 | 0 |
| R2 | 59 |
| R0 | 0 |
| R1 | 0 |

| population | n objects | n families | R12 | R2 | R0 | R1 |
|---|---|---|---|---|---|---|
| mass-ok objects (no cat_density flag) | 56 | 16 | 0 | 56 | 0 | 0 |
| all weighed objects | 59 | 16 | 0 | 59 | 0 | 0 |
| objects without mass_suspect | 43 | 12 | 0 | 43 | 0 | 0 |
| objects with the cat_density flag | 3 | 3 | 0 | 3 | 0 | 0 |
| objects with mass_suspect | 16 | 7 | 0 | 16 | 0 | 0 |

## Primary endpoints

| endpoint | what | value |
|---|---|---|
| Q1 | F2, median APE of the mass, mass-ok objects of R12 and R2 | 6.4 [3.5, 7.3] (n 56, 16 fam) |
| Q1 | S on the same objects | 11.9 [6.7, 25.5] (n 56, 16 fam) |
| Q1 | F2 minus S, same objects | median of per-object APE differences -7.62 [-20.50, -2.09]; difference of medians -5.56 [-18.94, -0.88] (n 56, 16 fam); word: BETTER |
| Q2 | F1, median APE of the mass, mass-ok objects of R12 | - |
| Q2 | S on the same objects | - |
| Q2 | F1 minus S, same objects | - |
| Q3 | F2, share of the mass-ok objects whose sheet weight lies inside the 80 % mass range | 87.5 % [77.2, 97.9] (49 of 56, 16 fam, h 0.164) |
| Q3 | F1, the same | 69.6 % [52.1, 86.2] (39 of 56, 16 fam, h 0.260) |
| NEW FOOD | S on the R0 objects, mass-ok (primary) | - |
| NEW FOOD | S on the R0 objects, all weighed | - |

Declared before any value was read (A5 item 6): Counts: most of the 102 objects belong to categories that have a row (R12 or R2); the planner does not know the split. Q1: F2 between 5 and 9 %, S on the same objects between 9 and 14 %, the paired difference BETTER if at least 12 families are in the cell. Q2: F1 between 5 and 9 %, BETTER against S. Q3: between 68 and 82 % for F2. NEW FOOD by S: between 8 and 14 % if the cell has at least 10 objects. (A5 item 6, written before any value was read)

Mechanical comparison (the reading is the planner's):

- counts_most_have_a_row: {"n_objects": 59, "n_R12_or_R2": 59, "holds": true}
- Q1_F2_between_5_and_9: {"value": 6.370578713016567, "holds": true}
- Q1_S_between_9_and_14: {"value": 11.93188275985434, "holds": true}
- Q1_paired_BETTER_if_12_families: {"n_fam": 16, "word": "BETTER", "applies": true, "holds": true}
- Q2_F1_between_5_and_9: {"value": null, "holds": null}
- Q2_paired_BETTER: {"word": null, "holds": null}
- Q3_F2_between_68_and_82_percent: {"value_percent": 87.5, "holds": false}
- NEW_FOOD_S_between_8_and_14_if_10_objects: {"n": null, "value": null, "applies": false, "holds": null}

## Line `mass_primary`: mass, mass-ok objects (primary line)

Measure mass:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 56 | 16 | 11.9 [6.7, 25.5] | 18.3 [12.2, 24.4] | 39.2 [32.5, 49.6] | -0.9 [-14.4, 5.7] |
| all, F1 | 56 | 16 | 11.9 [6.7, 25.5] | 18.3 [12.2, 24.4] | 39.2 [32.5, 49.6] | -0.9 [-14.4, 5.7] |
| all, F2 | 56 | 16 | 6.4 [3.5, 7.3] | 8.0 [5.5, 10.5] | 16.8 [12.1, 24.8] | -0.4 [-4.6, 1.9] |
| seen, S | 56 | 16 | 11.9 [6.7, 25.5] | 18.3 [12.2, 24.4] | 39.2 [32.5, 49.6] | -0.9 [-14.4, 5.7] |
| seen, F1 | 56 | 16 | 11.9 [6.7, 25.5] | 18.3 [12.2, 24.4] | 39.2 [32.5, 49.6] | -0.9 [-14.4, 5.7] |
| seen, F2 | 56 | 16 | 6.4 [3.5, 7.3] | 8.0 [5.5, 10.5] | 16.8 [12.1, 24.8] | -0.4 [-4.6, 1.9] |
| R2, S | 56 | 16 | 11.9 [6.7, 25.5] | 18.3 [12.2, 24.4] | 39.2 [32.5, 49.6] | -0.9 [-14.4, 5.7] |
| R2, F2 | 56 | 16 | 6.4 [3.5, 7.3] | 8.0 [5.5, 10.5] | 16.8 [12.1, 24.8] | -0.4 [-4.6, 1.9] |


## Line `mass_all`: mass, all weighed objects (second line)

Measure mass:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 59 | 16 | 12.8 [7.4, 32.4] | 20.6 [14.2, 27.9] | 41.2 [34.3, 50.8] | -0.4 [-14.4, 5.9] |
| all, F1 | 59 | 16 | 12.8 [7.4, 32.4] | 20.6 [14.2, 27.9] | 41.2 [34.3, 50.8] | -0.4 [-14.4, 5.9] |
| all, F2 | 59 | 16 | 6.5 [4.5, 7.8] | 10.3 [6.8, 15.3] | 19.3 [13.3, 34.6] | -0.3 [-5.3, 2.0] |
| seen, S | 59 | 16 | 12.8 [7.4, 32.4] | 20.6 [14.2, 27.9] | 41.2 [34.3, 50.8] | -0.4 [-14.4, 5.9] |
| seen, F1 | 59 | 16 | 12.8 [7.4, 32.4] | 20.6 [14.2, 27.9] | 41.2 [34.3, 50.8] | -0.4 [-14.4, 5.9] |
| seen, F2 | 59 | 16 | 6.5 [4.5, 7.8] | 10.3 [6.8, 15.3] | 19.3 [13.3, 34.6] | -0.3 [-5.3, 2.0] |
| R2, S | 59 | 16 | 12.8 [7.4, 32.4] | 20.6 [14.2, 27.9] | 41.2 [34.3, 50.8] | -0.4 [-14.4, 5.9] |
| R2, F2 | 59 | 16 | 6.5 [4.5, 7.8] | 10.3 [6.8, 15.3] | 19.3 [13.3, 34.6] | -0.3 [-5.3, 2.0] |


## Line `mass_v1def`: mass, objects without mass_suspect (the definition of section 5, for comparison)

Measure mass:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 43 | 12 | 10.4 [6.2, 22.0] | 15.5 [9.6, 21.0] | 35.5 [18.5, 47.2] | 1.2 [-9.8, 10.2] |
| all, F1 | 43 | 12 | 10.4 [6.2, 22.0] | 15.5 [9.6, 21.0] | 35.5 [18.5, 47.2] | 1.2 [-9.8, 10.2] |
| all, F2 | 43 | 12 | 4.7 [2.5, 6.4] | 6.7 [4.1, 8.6] | 14.8 [7.2, 18.1] | 0.6 [-0.9, 2.0] |
| seen, S | 43 | 12 | 10.4 [6.2, 22.0] | 15.5 [9.6, 21.0] | 35.5 [18.5, 47.2] | 1.2 [-9.8, 10.2] |
| seen, F1 | 43 | 12 | 10.4 [6.2, 22.0] | 15.5 [9.6, 21.0] | 35.5 [18.5, 47.2] | 1.2 [-9.8, 10.2] |
| seen, F2 | 43 | 12 | 4.7 [2.5, 6.4] | 6.7 [4.1, 8.6] | 14.8 [7.2, 18.1] | 0.6 [-0.9, 2.0] |
| R2, S | 43 | 12 | 10.4 [6.2, 22.0] | 15.5 [9.6, 21.0] | 35.5 [18.5, 47.2] | 1.2 [-9.8, 10.2] |
| R2, F2 | 43 | 12 | 4.7 [2.5, 6.4] | 6.7 [4.1, 8.6] | 14.8 [7.2, 18.1] | 0.6 [-0.9, 2.0] |


## Line `mass_flagged`: mass, objects with the cat_density flag

Measure mass:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 3 | 3 (not assessed (fewer than 5 families)) | 37.1 [34.3, 123.2] | 64.9 [34.3, 123.2] | 106.0 [34.3, 123.2] | 34.3 [-37.1, 123.2] |
| all, F1 | 3 | 3 (not assessed (fewer than 5 families)) | 37.1 [34.3, 123.2] | 64.9 [34.3, 123.2] | 106.0 [34.3, 123.2] | 34.3 [-37.1, 123.2] |
| all, F2 | 3 | 3 (not assessed (fewer than 5 families)) | 37.2 [9.5, 115.3] | 54.0 [9.5, 115.3] | 99.7 [9.5, 115.3] | 37.2 [-9.5, 115.3] |
| seen, S | 3 | 3 (not assessed (fewer than 5 families)) | 37.1 [34.3, 123.2] | 64.9 [34.3, 123.2] | 106.0 [34.3, 123.2] | 34.3 [-37.1, 123.2] |
| seen, F1 | 3 | 3 (not assessed (fewer than 5 families)) | 37.1 [34.3, 123.2] | 64.9 [34.3, 123.2] | 106.0 [34.3, 123.2] | 34.3 [-37.1, 123.2] |
| seen, F2 | 3 | 3 (not assessed (fewer than 5 families)) | 37.2 [9.5, 115.3] | 54.0 [9.5, 115.3] | 99.7 [9.5, 115.3] | 37.2 [-9.5, 115.3] |
| R2, S | 3 | 3 (not assessed (fewer than 5 families)) | 37.1 [34.3, 123.2] | 64.9 [34.3, 123.2] | 106.0 [34.3, 123.2] | 34.3 [-37.1, 123.2] |
| R2, F2 | 3 | 3 (not assessed (fewer than 5 families)) | 37.2 [9.5, 115.3] | 54.0 [9.5, 115.3] | 99.7 [9.5, 115.3] | 37.2 [-9.5, 115.3] |


## Line `kcal_primary`: kcal, objects without mass_suspect (primary line)

Measure kcal_e0:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 43 | 12 | 14.3 [7.5, 24.9] | 19.9 [12.4, 27.1] | 44.1 [22.3, 69.2] | -0.3 [-16.7, 12.8] |
| all, F1 | 43 | 12 | 14.3 [7.5, 24.9] | 19.9 [12.4, 27.1] | 44.1 [22.3, 69.2] | -0.3 [-16.7, 12.8] |
| all, F2 | 43 | 12 | 7.8 [4.1, 10.0] | 11.2 [7.1, 16.6] | 24.0 [12.7, 52.4] | 1.0 [-6.4, 2.3] |
| seen, S | 43 | 12 | 14.3 [7.5, 24.9] | 19.9 [12.4, 27.1] | 44.1 [22.3, 69.2] | -0.3 [-16.7, 12.8] |
| seen, F1 | 43 | 12 | 14.3 [7.5, 24.9] | 19.9 [12.4, 27.1] | 44.1 [22.3, 69.2] | -0.3 [-16.7, 12.8] |
| seen, F2 | 43 | 12 | 7.8 [4.1, 10.0] | 11.2 [7.1, 16.6] | 24.0 [12.7, 52.4] | 1.0 [-6.4, 2.3] |
| R2, S | 43 | 12 | 14.3 [7.5, 24.9] | 19.9 [12.4, 27.1] | 44.1 [22.3, 69.2] | -0.3 [-16.7, 12.8] |
| R2, F2 | 43 | 12 | 7.8 [4.1, 10.0] | 11.2 [7.1, 16.6] | 24.0 [12.7, 52.4] | 1.0 [-6.4, 2.3] |

Measure kcal_e1:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 43 | 12 | 10.4 [6.4, 24.9] | 19.3 [10.6, 27.2] | 44.1 [18.7, 70.7] | -0.4 [-8.0, 11.4] |
| all, F1 | 43 | 12 | 10.4 [6.4, 24.9] | 19.3 [10.6, 27.2] | 44.1 [18.7, 70.7] | -0.4 [-8.0, 11.4] |
| all, F2 | 43 | 12 | 6.1 [2.5, 8.0] | 10.3 [5.6, 16.1] | 26.6 [10.0, 53.0] | 0.7 [-1.2, 2.2] |
| seen, S | 43 | 12 | 10.4 [6.4, 24.9] | 19.3 [10.6, 27.2] | 44.1 [18.7, 70.7] | -0.4 [-8.0, 11.4] |
| seen, F1 | 43 | 12 | 10.4 [6.4, 24.9] | 19.3 [10.6, 27.2] | 44.1 [18.7, 70.7] | -0.4 [-8.0, 11.4] |
| seen, F2 | 43 | 12 | 6.1 [2.5, 8.0] | 10.3 [5.6, 16.1] | 26.6 [10.0, 53.0] | 0.7 [-1.2, 2.2] |
| R2, S | 43 | 12 | 10.4 [6.4, 24.9] | 19.3 [10.6, 27.2] | 44.1 [18.7, 70.7] | -0.4 [-8.0, 11.4] |
| R2, F2 | 43 | 12 | 6.1 [2.5, 8.0] | 10.3 [5.6, 16.1] | 26.6 [10.0, 53.0] | 0.7 [-1.2, 2.2] |


## Line `kcal_all`: kcal, all weighed objects (second line)

Measure kcal_e0:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 59 | 16 | 18.7 [11.7, 33.6] | 23.9 [17.4, 30.6] | 50.8 [36.1, 67.2] | -2.9 [-19.4, 5.7] |
| all, F1 | 59 | 16 | 18.7 [11.7, 33.6] | 23.9 [17.4, 30.6] | 50.8 [36.1, 67.2] | -2.9 [-19.4, 5.7] |
| all, F2 | 59 | 16 | 8.1 [6.4, 11.5] | 13.8 [9.6, 19.4] | 35.8 [16.5, 52.5] | -1.2 [-6.6, 2.0] |
| seen, S | 59 | 16 | 18.7 [11.7, 33.6] | 23.9 [17.4, 30.6] | 50.8 [36.1, 67.2] | -2.9 [-19.4, 5.7] |
| seen, F1 | 59 | 16 | 18.7 [11.7, 33.6] | 23.9 [17.4, 30.6] | 50.8 [36.1, 67.2] | -2.9 [-19.4, 5.7] |
| seen, F2 | 59 | 16 | 8.1 [6.4, 11.5] | 13.8 [9.6, 19.4] | 35.8 [16.5, 52.5] | -1.2 [-6.6, 2.0] |
| R2, S | 59 | 16 | 18.7 [11.7, 33.6] | 23.9 [17.4, 30.6] | 50.8 [36.1, 67.2] | -2.9 [-19.4, 5.7] |
| R2, F2 | 59 | 16 | 8.1 [6.4, 11.5] | 13.8 [9.6, 19.4] | 35.8 [16.5, 52.5] | -1.2 [-6.6, 2.0] |

Measure kcal_e1:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 59 | 16 | 14.6 [8.4, 33.6] | 23.4 [16.1, 30.7] | 50.8 [36.1, 69.7] | -3.1 [-16.8, 3.7] |
| all, F1 | 59 | 16 | 14.6 [8.4, 33.6] | 23.4 [16.1, 30.7] | 50.8 [36.1, 69.7] | -3.1 [-16.8, 3.7] |
| all, F2 | 59 | 16 | 6.6 [5.3, 9.5] | 13.2 [8.6, 19.0] | 35.8 [14.5, 53.3] | -0.5 [-6.4, 2.0] |
| seen, S | 59 | 16 | 14.6 [8.4, 33.6] | 23.4 [16.1, 30.7] | 50.8 [36.1, 69.7] | -3.1 [-16.8, 3.7] |
| seen, F1 | 59 | 16 | 14.6 [8.4, 33.6] | 23.4 [16.1, 30.7] | 50.8 [36.1, 69.7] | -3.1 [-16.8, 3.7] |
| seen, F2 | 59 | 16 | 6.6 [5.3, 9.5] | 13.2 [8.6, 19.0] | 35.8 [14.5, 53.3] | -0.5 [-6.4, 2.0] |
| R2, S | 59 | 16 | 14.6 [8.4, 33.6] | 23.4 [16.1, 30.7] | 50.8 [36.1, 69.7] | -3.1 [-16.8, 3.7] |
| R2, F2 | 59 | 16 | 6.6 [5.3, 9.5] | 13.2 [8.6, 19.0] | 35.8 [14.5, 53.3] | -0.5 [-6.4, 2.0] |


## Line `kcal_flagged`: kcal, objects with mass_suspect

Measure kcal_e0:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 16 | 7 | 35.0 [26.8, 42.4] | 34.5 [25.8, 48.2] | 52.0 [37.1, 90.1] | -33.0 [-36.1, -3.3] |
| all, F1 | 16 | 7 | 35.0 [26.8, 42.4] | 34.5 [25.8, 48.2] | 52.0 [37.1, 90.1] | -33.0 [-36.1, -3.3] |
| all, F2 | 16 | 7 | 11.4 [6.6, 35.5] | 20.9 [11.5, 36.2] | 41.5 [28.7, 83.4] | -6.5 [-13.4, 3.8] |
| seen, S | 16 | 7 | 35.0 [26.8, 42.4] | 34.5 [25.8, 48.2] | 52.0 [37.1, 90.1] | -33.0 [-36.1, -3.3] |
| seen, F1 | 16 | 7 | 35.0 [26.8, 42.4] | 34.5 [25.8, 48.2] | 52.0 [37.1, 90.1] | -33.0 [-36.1, -3.3] |
| seen, F2 | 16 | 7 | 11.4 [6.6, 35.5] | 20.9 [11.5, 36.2] | 41.5 [28.7, 83.4] | -6.5 [-13.4, 3.8] |
| R2, S | 16 | 7 | 35.0 [26.8, 42.4] | 34.5 [25.8, 48.2] | 52.0 [37.1, 90.1] | -33.0 [-36.1, -3.3] |
| R2, F2 | 16 | 7 | 11.4 [6.6, 35.5] | 20.9 [11.5, 36.2] | 41.5 [28.7, 83.4] | -6.5 [-13.4, 3.8] |

Measure kcal_e1:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 16 | 7 | 35.0 [26.8, 42.4] | 34.5 [25.8, 48.2] | 52.0 [37.1, 90.1] | -33.0 [-36.1, -3.3] |
| all, F1 | 16 | 7 | 35.0 [26.8, 42.4] | 34.5 [25.8, 48.2] | 52.0 [37.1, 90.1] | -33.0 [-36.1, -3.3] |
| all, F2 | 16 | 7 | 11.4 [6.6, 35.5] | 20.9 [11.5, 36.2] | 41.5 [28.7, 83.4] | -6.5 [-13.4, 3.8] |
| seen, S | 16 | 7 | 35.0 [26.8, 42.4] | 34.5 [25.8, 48.2] | 52.0 [37.1, 90.1] | -33.0 [-36.1, -3.3] |
| seen, F1 | 16 | 7 | 35.0 [26.8, 42.4] | 34.5 [25.8, 48.2] | 52.0 [37.1, 90.1] | -33.0 [-36.1, -3.3] |
| seen, F2 | 16 | 7 | 11.4 [6.6, 35.5] | 20.9 [11.5, 36.2] | 41.5 [28.7, 83.4] | -6.5 [-13.4, 3.8] |
| R2, S | 16 | 7 | 35.0 [26.8, 42.4] | 34.5 [25.8, 48.2] | 52.0 [37.1, 90.1] | -33.0 [-36.1, -3.3] |
| R2, F2 | 16 | 7 | 11.4 [6.6, 35.5] | 20.9 [11.5, 36.2] | 41.5 [28.7, 83.4] | -6.5 [-13.4, 3.8] |

## Paired differences (A minus B; per-object APE; negative favours A) and the words of the rule of 0.6

| line | measure | stratum | A minus B | n | n fam | median APE A | median APE B | difference of medians [CI] | median of differences [CI] | word | literal A5 word |
|---|---|---|---|---|---|---|---|---|---|---|---|
| mass_primary | mass | all | F2 - S | 56 | 16 | 6.4 | 11.9 | -5.56 [-18.94, -0.88] | -7.62 [-20.50, -2.09] | BETTER | BETTER |
| mass_primary | mass | all | F1 - S | 56 | 16 | 11.9 | 11.9 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_primary | mass | all | F2 - F1 | 56 | 16 | 6.4 | 11.9 | -5.56 [-18.94, -0.88] | -7.62 [-20.50, -2.09] | BETTER | BETTER |
| mass_primary | mass | seen | F2 - S | 56 | 16 | 6.4 | 11.9 | -5.56 [-18.94, -0.88] | -7.62 [-20.50, -2.09] | BETTER | BETTER |
| mass_primary | mass | seen | F1 - S | 56 | 16 | 11.9 | 11.9 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_primary | mass | seen | F2 - F1 | 56 | 16 | 6.4 | 11.9 | -5.56 [-18.94, -0.88] | -7.62 [-20.50, -2.09] | BETTER | BETTER |
| mass_primary | mass | R2 | F2 - S | 56 | 16 | 6.4 | 11.9 | -5.56 [-18.94, -0.88] | -7.62 [-20.50, -2.09] | BETTER | BETTER |
| mass_all | mass | all | F2 - S | 59 | 16 | 6.5 | 12.8 | -6.35 [-23.36, -1.24] | -7.80 [-21.17, -2.09] | BETTER | BETTER |
| mass_all | mass | all | F1 - S | 59 | 16 | 12.8 | 12.8 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_all | mass | all | F2 - F1 | 59 | 16 | 6.5 | 12.8 | -6.35 [-23.36, -1.24] | -7.80 [-21.17, -2.09] | BETTER | BETTER |
| mass_all | mass | seen | F2 - S | 59 | 16 | 6.5 | 12.8 | -6.35 [-23.36, -1.24] | -7.80 [-21.17, -2.09] | BETTER | BETTER |
| mass_all | mass | seen | F1 - S | 59 | 16 | 12.8 | 12.8 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_all | mass | seen | F2 - F1 | 59 | 16 | 6.5 | 12.8 | -6.35 [-23.36, -1.24] | -7.80 [-21.17, -2.09] | BETTER | BETTER |
| mass_all | mass | R2 | F2 - S | 59 | 16 | 6.5 | 12.8 | -6.35 [-23.36, -1.24] | -7.80 [-21.17, -2.09] | BETTER | BETTER |
| mass_v1def | mass | all | F2 - S | 43 | 12 | 4.7 | 10.4 | -5.72 [-15.57, -1.24] | -6.77 [-16.64, -0.76] | BETTER | BETTER |
| mass_v1def | mass | all | F1 - S | 43 | 12 | 10.4 | 10.4 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_v1def | mass | all | F2 - F1 | 43 | 12 | 4.7 | 10.4 | -5.72 [-15.57, -1.24] | -6.77 [-16.64, -0.76] | BETTER | BETTER |
| mass_v1def | mass | seen | F2 - S | 43 | 12 | 4.7 | 10.4 | -5.72 [-15.57, -1.24] | -6.77 [-16.64, -0.76] | BETTER | BETTER |
| mass_v1def | mass | seen | F1 - S | 43 | 12 | 10.4 | 10.4 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_v1def | mass | seen | F2 - F1 | 43 | 12 | 4.7 | 10.4 | -5.72 [-15.57, -1.24] | -6.77 [-16.64, -0.76] | BETTER | BETTER |
| mass_v1def | mass | R2 | F2 - S | 43 | 12 | 4.7 | 10.4 | -5.72 [-15.57, -1.24] | -6.77 [-16.64, -0.76] | BETTER | BETTER |
| mass_flagged | mass | all | F2 - S | 3 | 3 | 37.2 | 37.1 | 0.04 [-27.59, 2.90] | -7.84 [-27.59, 2.90] | not assessed (fewer than 5 families) | not assessed (fewer than 5 families) |
| mass_flagged | mass | all | F1 - S | 3 | 3 | 37.1 | 37.1 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | not assessed (fewer than 5 families) | not assessed (fewer than 5 families) |
| mass_flagged | mass | all | F2 - F1 | 3 | 3 | 37.2 | 37.1 | 0.04 [-27.59, 2.90] | -7.84 [-27.59, 2.90] | not assessed (fewer than 5 families) | not assessed (fewer than 5 families) |
| mass_flagged | mass | seen | F2 - S | 3 | 3 | 37.2 | 37.1 | 0.04 [-27.59, 2.90] | -7.84 [-27.59, 2.90] | not assessed (fewer than 5 families) | not assessed (fewer than 5 families) |
| mass_flagged | mass | seen | F1 - S | 3 | 3 | 37.1 | 37.1 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | not assessed (fewer than 5 families) | not assessed (fewer than 5 families) |
| mass_flagged | mass | seen | F2 - F1 | 3 | 3 | 37.2 | 37.1 | 0.04 [-27.59, 2.90] | -7.84 [-27.59, 2.90] | not assessed (fewer than 5 families) | not assessed (fewer than 5 families) |
| mass_flagged | mass | R2 | F2 - S | 3 | 3 | 37.2 | 37.1 | 0.04 [-27.59, 2.90] | -7.84 [-27.59, 2.90] | not assessed (fewer than 5 families) | not assessed (fewer than 5 families) |
| kcal_primary | kcal_e0 | all | F2 - S | 43 | 12 | 7.8 | 14.3 | -6.52 [-16.18, -1.78] | -6.00 [-13.23, -0.76] | BETTER | BETTER |
| kcal_primary | kcal_e0 | all | F1 - S | 43 | 12 | 14.3 | 14.3 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e0 | all | F2 - F1 | 43 | 12 | 7.8 | 14.3 | -6.52 [-16.18, -1.78] | -6.00 [-13.23, -0.76] | BETTER | BETTER |
| kcal_primary | kcal_e1 | all | F2 - S | 43 | 12 | 6.1 | 10.4 | -4.26 [-16.93, -0.98] | -5.69 [-13.23, -0.76] | BETTER | BETTER |
| kcal_primary | kcal_e1 | all | F1 - S | 43 | 12 | 10.4 | 10.4 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e1 | all | F2 - F1 | 43 | 12 | 6.1 | 10.4 | -4.26 [-16.93, -0.98] | -5.69 [-13.23, -0.76] | BETTER | BETTER |
| kcal_primary | kcal_e0 | seen | F2 - S | 43 | 12 | 7.8 | 14.3 | -6.52 [-16.18, -1.78] | -6.00 [-13.23, -0.76] | BETTER | BETTER |
| kcal_primary | kcal_e0 | seen | F1 - S | 43 | 12 | 14.3 | 14.3 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e0 | seen | F2 - F1 | 43 | 12 | 7.8 | 14.3 | -6.52 [-16.18, -1.78] | -6.00 [-13.23, -0.76] | BETTER | BETTER |
| kcal_primary | kcal_e1 | seen | F2 - S | 43 | 12 | 6.1 | 10.4 | -4.26 [-16.93, -0.98] | -5.69 [-13.23, -0.76] | BETTER | BETTER |
| kcal_primary | kcal_e1 | seen | F1 - S | 43 | 12 | 10.4 | 10.4 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e1 | seen | F2 - F1 | 43 | 12 | 6.1 | 10.4 | -4.26 [-16.93, -0.98] | -5.69 [-13.23, -0.76] | BETTER | BETTER |
| kcal_primary | kcal_e0 | R2 | F2 - S | 43 | 12 | 7.8 | 14.3 | -6.52 [-16.18, -1.78] | -6.00 [-13.23, -0.76] | BETTER | BETTER |
| kcal_primary | kcal_e1 | R2 | F2 - S | 43 | 12 | 6.1 | 10.4 | -4.26 [-16.93, -0.98] | -5.69 [-13.23, -0.76] | BETTER | BETTER |
| kcal_all | kcal_e0 | all | F2 - S | 59 | 16 | 8.1 | 18.7 | -10.54 [-24.49, -4.47] | -6.69 [-16.09, -2.09] | BETTER | BETTER |
| kcal_all | kcal_e0 | all | F1 - S | 59 | 16 | 18.7 | 18.7 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e0 | all | F2 - F1 | 59 | 16 | 8.1 | 18.7 | -10.54 [-24.49, -4.47] | -6.69 [-16.09, -2.09] | BETTER | BETTER |
| kcal_all | kcal_e1 | all | F2 - S | 59 | 16 | 6.6 | 14.6 | -8.02 [-25.31, -2.74] | -6.68 [-18.19, -2.09] | BETTER | BETTER |
| kcal_all | kcal_e1 | all | F1 - S | 59 | 16 | 14.6 | 14.6 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e1 | all | F2 - F1 | 59 | 16 | 6.6 | 14.6 | -8.02 [-25.31, -2.74] | -6.68 [-18.19, -2.09] | BETTER | BETTER |
| kcal_all | kcal_e0 | seen | F2 - S | 59 | 16 | 8.1 | 18.7 | -10.54 [-24.49, -4.47] | -6.69 [-16.09, -2.09] | BETTER | BETTER |
| kcal_all | kcal_e0 | seen | F1 - S | 59 | 16 | 18.7 | 18.7 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e0 | seen | F2 - F1 | 59 | 16 | 8.1 | 18.7 | -10.54 [-24.49, -4.47] | -6.69 [-16.09, -2.09] | BETTER | BETTER |
| kcal_all | kcal_e1 | seen | F2 - S | 59 | 16 | 6.6 | 14.6 | -8.02 [-25.31, -2.74] | -6.68 [-18.19, -2.09] | BETTER | BETTER |
| kcal_all | kcal_e1 | seen | F1 - S | 59 | 16 | 14.6 | 14.6 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e1 | seen | F2 - F1 | 59 | 16 | 6.6 | 14.6 | -8.02 [-25.31, -2.74] | -6.68 [-18.19, -2.09] | BETTER | BETTER |
| kcal_all | kcal_e0 | R2 | F2 - S | 59 | 16 | 8.1 | 18.7 | -10.54 [-24.49, -4.47] | -6.69 [-16.09, -2.09] | BETTER | BETTER |
| kcal_all | kcal_e1 | R2 | F2 - S | 59 | 16 | 6.6 | 14.6 | -8.02 [-25.31, -2.74] | -6.68 [-18.19, -2.09] | BETTER | BETTER |
| kcal_flagged | kcal_e0 | all | F2 - S | 16 | 7 | 11.4 | 35.0 | -23.62 [-28.99, 3.50] | -17.89 [-28.49, -0.74] | NO RESOLVABLE DIFFERENCE | BETTER |
| kcal_flagged | kcal_e0 | all | F1 - S | 16 | 7 | 35.0 | 35.0 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e0 | all | F2 - F1 | 16 | 7 | 11.4 | 35.0 | -23.62 [-28.99, 3.50] | -17.89 [-28.49, -0.74] | NO RESOLVABLE DIFFERENCE | BETTER |
| kcal_flagged | kcal_e1 | all | F2 - S | 16 | 7 | 11.4 | 35.0 | -23.62 [-28.99, 3.50] | -17.89 [-28.49, -0.74] | NO RESOLVABLE DIFFERENCE | BETTER |
| kcal_flagged | kcal_e1 | all | F1 - S | 16 | 7 | 35.0 | 35.0 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e1 | all | F2 - F1 | 16 | 7 | 11.4 | 35.0 | -23.62 [-28.99, 3.50] | -17.89 [-28.49, -0.74] | NO RESOLVABLE DIFFERENCE | BETTER |
| kcal_flagged | kcal_e0 | seen | F2 - S | 16 | 7 | 11.4 | 35.0 | -23.62 [-28.99, 3.50] | -17.89 [-28.49, -0.74] | NO RESOLVABLE DIFFERENCE | BETTER |
| kcal_flagged | kcal_e0 | seen | F1 - S | 16 | 7 | 35.0 | 35.0 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e0 | seen | F2 - F1 | 16 | 7 | 11.4 | 35.0 | -23.62 [-28.99, 3.50] | -17.89 [-28.49, -0.74] | NO RESOLVABLE DIFFERENCE | BETTER |
| kcal_flagged | kcal_e1 | seen | F2 - S | 16 | 7 | 11.4 | 35.0 | -23.62 [-28.99, 3.50] | -17.89 [-28.49, -0.74] | NO RESOLVABLE DIFFERENCE | BETTER |
| kcal_flagged | kcal_e1 | seen | F1 - S | 16 | 7 | 35.0 | 35.0 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_flagged | kcal_e1 | seen | F2 - F1 | 16 | 7 | 11.4 | 35.0 | -23.62 [-28.99, 3.50] | -17.89 [-28.49, -0.74] | NO RESOLVABLE DIFFERENCE | BETTER |
| kcal_flagged | kcal_e0 | R2 | F2 - S | 16 | 7 | 11.4 | 35.0 | -23.62 [-28.99, 3.50] | -17.89 [-28.49, -0.74] | NO RESOLVABLE DIFFERENCE | BETTER |
| kcal_flagged | kcal_e1 | R2 | F2 - S | 16 | 7 | 11.4 | 35.0 | -23.62 [-28.99, 3.50] | -17.89 [-28.49, -0.74] | NO RESOLVABLE DIFFERENCE | BETTER |

## Coverage of the 80 % ranges at true volume (the half-width of the function's own density source)

| line | quantity | stratum | function | source | n | n fam | covered | share [CI] |
|---|---|---|---|---|---|---|---|---|
| mass_primary | mass | all | F1 | shipped rule | 56 | 16 | 39 | 69.6 % [52.1, 86.2] |
| mass_primary | mass | all | F2 | row | 56 | 16 | 49 | 87.5 % [77.2, 97.9] |
| mass_primary | mass | seen | F1 | shipped rule | 56 | 16 | 39 | 69.6 % [52.1, 86.2] |
| mass_primary | mass | seen | F2 | row | 56 | 16 | 49 | 87.5 % [77.2, 97.9] |
| mass_primary | mass | R2 | F1 | shipped rule | 56 | 16 | 39 | 69.6 % [52.1, 86.2] |
| mass_primary | mass | R2 | F2 | row | 56 | 16 | 49 | 87.5 % [77.2, 97.9] |
| mass_all | mass | all | F1 | shipped rule | 59 | 16 | 39 | 66.1 % [48.1, 82.8] |
| mass_all | mass | all | F2 | row | 59 | 16 | 50 | 84.7 % [74.1, 94.6] |
| mass_all | mass | seen | F1 | shipped rule | 59 | 16 | 39 | 66.1 % [48.1, 82.8] |
| mass_all | mass | seen | F2 | row | 59 | 16 | 50 | 84.7 % [74.1, 94.6] |
| mass_all | mass | R2 | F1 | shipped rule | 59 | 16 | 39 | 66.1 % [48.1, 82.8] |
| mass_all | mass | R2 | F2 | row | 59 | 16 | 50 | 84.7 % [74.1, 94.6] |
| mass_v1def | mass | all | F1 | shipped rule | 43 | 12 | 34 | 79.1 % [65.9, 93.3] |
| mass_v1def | mass | all | F2 | row | 43 | 12 | 39 | 90.7 % [80.8, 100.0] |
| mass_v1def | mass | seen | F1 | shipped rule | 43 | 12 | 34 | 79.1 % [65.9, 93.3] |
| mass_v1def | mass | seen | F2 | row | 43 | 12 | 39 | 90.7 % [80.8, 100.0] |
| mass_v1def | mass | R2 | F1 | shipped rule | 43 | 12 | 34 | 79.1 % [65.9, 93.3] |
| mass_v1def | mass | R2 | F2 | row | 43 | 12 | 39 | 90.7 % [80.8, 100.0] |
| mass_flagged | mass | all | F1 | shipped rule | 3 | 3 (not assessed (fewer than 5 families)) | 0 | 0.0 % [0.0, 0.0] |
| mass_flagged | mass | all | F2 | row | 3 | 3 (not assessed (fewer than 5 families)) | 1 | 33.3 % [0.0, 100.0] |
| mass_flagged | mass | seen | F1 | shipped rule | 3 | 3 (not assessed (fewer than 5 families)) | 0 | 0.0 % [0.0, 0.0] |
| mass_flagged | mass | seen | F2 | row | 3 | 3 (not assessed (fewer than 5 families)) | 1 | 33.3 % [0.0, 100.0] |
| mass_flagged | mass | R2 | F1 | shipped rule | 3 | 3 (not assessed (fewer than 5 families)) | 0 | 0.0 % [0.0, 0.0] |
| mass_flagged | mass | R2 | F2 | row | 3 | 3 (not assessed (fewer than 5 families)) | 1 | 33.3 % [0.0, 100.0] |
| kcal_primary | kcal_e0 | all | F1 | shipped rule | 43 | 12 | 37 | 86.0 % [69.2, 97.1] |
| kcal_primary | kcal_e0 | all | F2 | row | 43 | 12 | 38 | 88.4 % [73.3, 100.0] |
| kcal_primary | kcal_e1 | all | F1 | shipped rule | 43 | 12 | 37 | 86.0 % [69.2, 97.1] |
| kcal_primary | kcal_e1 | all | F2 | row | 43 | 12 | 38 | 88.4 % [73.3, 100.0] |
| kcal_primary | kcal_e0 | seen | F1 | shipped rule | 43 | 12 | 37 | 86.0 % [69.2, 97.1] |
| kcal_primary | kcal_e0 | seen | F2 | row | 43 | 12 | 38 | 88.4 % [73.3, 100.0] |
| kcal_primary | kcal_e1 | seen | F1 | shipped rule | 43 | 12 | 37 | 86.0 % [69.2, 97.1] |
| kcal_primary | kcal_e1 | seen | F2 | row | 43 | 12 | 38 | 88.4 % [73.3, 100.0] |
| kcal_primary | kcal_e0 | R2 | F1 | shipped rule | 43 | 12 | 37 | 86.0 % [69.2, 97.1] |
| kcal_primary | kcal_e0 | R2 | F2 | row | 43 | 12 | 38 | 88.4 % [73.3, 100.0] |
| kcal_primary | kcal_e1 | R2 | F1 | shipped rule | 43 | 12 | 37 | 86.0 % [69.2, 97.1] |
| kcal_primary | kcal_e1 | R2 | F2 | row | 43 | 12 | 38 | 88.4 % [73.3, 100.0] |
| kcal_all | kcal_e0 | all | F1 | shipped rule | 59 | 16 | 44 | 74.6 % [53.7, 90.3] |
| kcal_all | kcal_e0 | all | F2 | row | 59 | 16 | 48 | 81.4 % [66.0, 92.5] |
| kcal_all | kcal_e1 | all | F1 | shipped rule | 59 | 16 | 44 | 74.6 % [53.7, 90.3] |
| kcal_all | kcal_e1 | all | F2 | row | 59 | 16 | 48 | 81.4 % [66.0, 92.5] |
| kcal_all | kcal_e0 | seen | F1 | shipped rule | 59 | 16 | 44 | 74.6 % [53.7, 90.3] |
| kcal_all | kcal_e0 | seen | F2 | row | 59 | 16 | 48 | 81.4 % [66.0, 92.5] |
| kcal_all | kcal_e1 | seen | F1 | shipped rule | 59 | 16 | 44 | 74.6 % [53.7, 90.3] |
| kcal_all | kcal_e1 | seen | F2 | row | 59 | 16 | 48 | 81.4 % [66.0, 92.5] |
| kcal_all | kcal_e0 | R2 | F1 | shipped rule | 59 | 16 | 44 | 74.6 % [53.7, 90.3] |
| kcal_all | kcal_e0 | R2 | F2 | row | 59 | 16 | 48 | 81.4 % [66.0, 92.5] |
| kcal_all | kcal_e1 | R2 | F1 | shipped rule | 59 | 16 | 44 | 74.6 % [53.7, 90.3] |
| kcal_all | kcal_e1 | R2 | F2 | row | 59 | 16 | 48 | 81.4 % [66.0, 92.5] |
| kcal_flagged | kcal_e0 | all | F1 | shipped rule | 16 | 7 | 7 | 43.8 % [10.5, 78.6] |
| kcal_flagged | kcal_e0 | all | F2 | row | 16 | 7 | 10 | 62.5 % [33.3, 85.0] |
| kcal_flagged | kcal_e1 | all | F1 | shipped rule | 16 | 7 | 7 | 43.8 % [10.5, 78.6] |
| kcal_flagged | kcal_e1 | all | F2 | row | 16 | 7 | 10 | 62.5 % [33.3, 85.0] |
| kcal_flagged | kcal_e0 | seen | F1 | shipped rule | 16 | 7 | 7 | 43.8 % [10.5, 78.6] |
| kcal_flagged | kcal_e0 | seen | F2 | row | 16 | 7 | 10 | 62.5 % [33.3, 85.0] |
| kcal_flagged | kcal_e1 | seen | F1 | shipped rule | 16 | 7 | 7 | 43.8 % [10.5, 78.6] |
| kcal_flagged | kcal_e1 | seen | F2 | row | 16 | 7 | 10 | 62.5 % [33.3, 85.0] |
| kcal_flagged | kcal_e0 | R2 | F1 | shipped rule | 16 | 7 | 7 | 43.8 % [10.5, 78.6] |
| kcal_flagged | kcal_e0 | R2 | F2 | row | 16 | 7 | 10 | 62.5 % [33.3, 85.0] |
| kcal_flagged | kcal_e1 | R2 | F1 | shipped rule | 16 | 7 | 7 | 43.8 % [10.5, 78.6] |
| kcal_flagged | kcal_e1 | R2 | F2 | row | 16 | 7 | 10 | 62.5 % [33.3, 85.0] |

## By shipped kind (primary lines, all objects)

| line, kind, function, measure | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| mass_primary, pieces, S, mass | 24 | 7 | 32.7 [16.7, 41.6] | 28.5 [21.2, 37.8] | 46.3 [35.6, 51.7] | -16.7 [-41.6, 24.9] |
| mass_primary, pieces, F1, mass | 24 | 7 | 32.7 [16.7, 41.6] | 28.5 [21.2, 37.8] | 46.3 [35.6, 51.7] | -16.7 [-41.6, 24.9] |
| mass_primary, pieces, F2, mass | 24 | 7 | 8.2 [6.6, 14.2] | 10.7 [8.1, 15.8] | 21.7 [14.1, 32.5] | -4.1 [-12.5, 2.5] |
| mass_primary, pile, S, mass | 1 | 1 (not assessed (fewer than 5 families)) | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | -16.8 [-16.8, -16.8] |
| mass_primary, pile, F1, mass | 1 | 1 (not assessed (fewer than 5 families)) | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | -16.8 [-16.8, -16.8] |
| mass_primary, pile, F2, mass | 1 | 1 (not assessed (fewer than 5 families)) | 6.4 [6.4, 6.4] | 6.4 [6.4, 6.4] | 6.4 [6.4, 6.4] | -6.4 [-6.4, -6.4] |
| mass_primary, single, S, mass | 19 | 6 | 5.5 [1.7, 7.9] | 6.1 [2.8, 7.9] | 12.9 [5.7, 17.0] | -0.4 [-7.4, 2.8] |
| mass_primary, single, F1, mass | 19 | 6 | 5.5 [1.7, 7.9] | 6.1 [2.8, 7.9] | 12.9 [5.7, 17.0] | -0.4 [-7.4, 2.8] |
| mass_primary, single, F2, mass | 19 | 6 | 4.7 [1.1, 6.4] | 4.2 [1.8, 6.0] | 7.3 [4.5, 10.7] | 0.6 [-1.2, 1.4] |
| mass_primary, solid, S, mass | 12 | 2 (not assessed (fewer than 5 families)) | 10.1 [6.7, 11.4] | 17.2 [11.8, 19.0] | 35.1 [14.2, 48.4] | 1.6 [-11.4, 5.9] |
| mass_primary, solid, F1, mass | 12 | 2 (not assessed (fewer than 5 families)) | 10.1 [6.7, 11.4] | 17.2 [11.8, 19.0] | 35.1 [14.2, 48.4] | 1.6 [-11.4, 5.9] |
| mass_primary, solid, F2, mass | 12 | 2 (not assessed (fewer than 5 families)) | 3.5 [1.5, 4.5] | 8.5 [2.1, 10.7] | 18.0 [4.6, 23.4] | 0.0 [-1.5, 2.0] |
| kcal_primary, pieces, S, kcal_e0 | 12 | 4 (not assessed (fewer than 5 families)) | 34.2 [25.5, 72.5] | 33.8 [25.9, 63.2] | 53.9 [36.9, 72.5] | 18.9 [-72.5, 25.0] |
| kcal_primary, pieces, F1, kcal_e0 | 12 | 4 (not assessed (fewer than 5 families)) | 34.2 [25.5, 72.5] | 33.8 [25.9, 63.2] | 53.9 [36.9, 72.5] | 18.9 [-72.5, 25.0] |
| kcal_primary, pieces, F2, kcal_e0 | 12 | 4 (not assessed (fewer than 5 families)) | 10.8 [8.4, 57.3] | 17.0 [8.1, 45.5] | 41.6 [13.5, 57.3] | 1.9 [-57.3, 10.0] |
| kcal_primary, pieces, S, kcal_e1 | 12 | 4 (not assessed (fewer than 5 families)) | 34.2 [25.5, 72.5] | 33.8 [25.9, 63.2] | 53.9 [36.9, 72.5] | 18.9 [-72.5, 25.0] |
| kcal_primary, pieces, F1, kcal_e1 | 12 | 4 (not assessed (fewer than 5 families)) | 34.2 [25.5, 72.5] | 33.8 [25.9, 63.2] | 53.9 [36.9, 72.5] | 18.9 [-72.5, 25.0] |
| kcal_primary, pieces, F2, kcal_e1 | 12 | 4 (not assessed (fewer than 5 families)) | 10.8 [8.4, 57.3] | 17.0 [8.1, 45.5] | 41.6 [13.5, 57.3] | 1.9 [-57.3, 10.0] |
| kcal_primary, pile, S, kcal_e0 | 1 | 1 (not assessed (fewer than 5 families)) | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | -16.8 [-16.8, -16.8] |
| kcal_primary, pile, F1, kcal_e0 | 1 | 1 (not assessed (fewer than 5 families)) | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | -16.8 [-16.8, -16.8] |
| kcal_primary, pile, F2, kcal_e0 | 1 | 1 (not assessed (fewer than 5 families)) | 6.4 [6.4, 6.4] | 6.4 [6.4, 6.4] | 6.4 [6.4, 6.4] | -6.4 [-6.4, -6.4] |
| kcal_primary, pile, S, kcal_e1 | 1 | 1 (not assessed (fewer than 5 families)) | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | -16.8 [-16.8, -16.8] |
| kcal_primary, pile, F1, kcal_e1 | 1 | 1 (not assessed (fewer than 5 families)) | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | -16.8 [-16.8, -16.8] |
| kcal_primary, pile, F2, kcal_e1 | 1 | 1 (not assessed (fewer than 5 families)) | 6.4 [6.4, 6.4] | 6.4 [6.4, 6.4] | 6.4 [6.4, 6.4] | -6.4 [-6.4, -6.4] |
| kcal_primary, single, S, kcal_e0 | 18 | 5 | 9.4 [1.6, 16.7] | 9.3 [3.8, 14.6] | 18.9 [8.5, 23.2] | 0.1 [-16.7, 8.5] |
| kcal_primary, single, F1, kcal_e0 | 18 | 5 | 9.4 [1.6, 16.7] | 9.3 [3.8, 14.6] | 18.9 [8.5, 23.2] | 0.1 [-16.7, 8.5] |
| kcal_primary, single, F2, kcal_e0 | 18 | 5 | 6.6 [1.2, 9.4] | 7.1 [3.2, 9.6] | 13.4 [7.5, 16.5] | -0.3 [-9.4, 4.7] |
| kcal_primary, single, S, kcal_e1 | 18 | 5 | 5.6 [1.6, 8.4] | 6.2 [2.9, 8.1] | 13.1 [5.7, 17.4] | -0.4 [-7.4, 5.5] |
| kcal_primary, single, F1, kcal_e1 | 18 | 5 | 5.6 [1.6, 8.4] | 6.2 [2.9, 8.1] | 13.1 [5.7, 17.4] | -0.4 [-7.4, 5.5] |
| kcal_primary, single, F2, kcal_e1 | 18 | 5 | 5.0 [1.0, 6.4] | 4.3 [1.8, 6.2] | 7.4 [4.7, 11.2] | 0.6 [-0.4, 2.0] |
| kcal_primary, solid, S, kcal_e0 | 12 | 2 (not assessed (fewer than 5 families)) | 9.4 [8.0, 20.4] | 22.2 [8.4, 26.8] | 52.7 [10.9, 70.0] | -4.6 [-8.0, -1.5] |
| kcal_primary, solid, F1, kcal_e0 | 12 | 2 (not assessed (fewer than 5 families)) | 9.4 [8.0, 20.4] | 22.2 [8.4, 26.8] | 52.7 [10.9, 70.0] | -4.6 [-8.0, -1.5] |
| kcal_primary, solid, F2, kcal_e0 | 12 | 2 (not assessed (fewer than 5 families)) | 5.6 [2.3, 8.1] | 12.0 [2.4, 15.2] | 24.5 [4.1, 34.1] | 2.5 [2.3, 2.6] |
| kcal_primary, solid, S, kcal_e1 | 12 | 2 (not assessed (fewer than 5 families)) | 9.4 [8.0, 20.4] | 24.6 [8.4, 30.1] | 61.9 [10.9, 80.3] | -4.6 [-8.0, -1.5] |
| kcal_primary, solid, F1, kcal_e1 | 12 | 2 (not assessed (fewer than 5 families)) | 9.4 [8.0, 20.4] | 24.6 [8.4, 30.1] | 61.9 [10.9, 80.3] | -4.6 [-8.0, -1.5] |
| kcal_primary, solid, F2, kcal_e1 | 12 | 2 (not assessed (fewer than 5 families)) | 4.6 [2.3, 8.1] | 12.9 [2.4, 16.4] | 26.8 [4.1, 38.3] | 2.5 [2.3, 2.6] |

## Per category (mass-ok objects: n, geometric-mean true density, the density each function used, bias in percent)

| category | family | status | n all | n mass-ok | d true | d S | d F1 | d F2 | bias S % | bias F1 % | bias F2 % | median APE S | F1 | F2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Asparagus | Asparagus | R2 | 2 | 2 | 0.925 | 0.528 | 0.528 | 0.818 | -42.9 | -42.9 | -11.5 | 42.1 | 42.1 | 14.8 |
| Avocado | Avocado | R2 | 3 | 3 | 0.991 | 1.000 | 1.000 | 0.992 | 0.9 | 0.9 | 0.1 | 1.4 | 1.4 | 1.0 |
| Bagel | Bagel | R2 | 8 | 8 | 0.362 | 0.450 | 0.450 | 0.367 | 24.4 | 24.4 | 1.4 | 26.2 | 26.2 | 8.2 |
| Baked_Potato | Baked_Potato | R2 | 6 | 6 | 1.020 | 1.080 | 1.080 | 1.025 | 5.8 | 5.8 | 0.5 | 6.6 | 6.6 | 6.6 |
| Bell Pepper | Bell Pepper | R2 | 3 | 3 | 0.853 | 0.630 | 0.630 | 0.813 | -26.1 | -26.1 | -4.6 | 33.5 | 33.5 | 23.8 |
| Cabbage | Cabbage | R2 | 3 | 3 | 0.640 | 0.634 | 0.634 | 0.639 | -1.0 | -1.0 | -0.2 | 6.6 | 6.6 | 7.5 |
| Cauliflower | Cauliflower | R2 | 4 | 3 | 0.807 | 0.524 | 0.524 | 0.754 | -35.1 | -35.1 | -6.6 | 35.1 | 35.1 | 6.6 |
| Chicken_breast | Chicken_breast+Chicken_thighs+Chicken_wings | R2 | 3 | 3 | 0.667 | 0.913 | 0.913 | 0.701 | 37.0 | 37.0 | 5.1 | 36.2 | 36.2 | 18.1 |
| Chicken_thighs | Chicken_breast+Chicken_thighs+Chicken_wings | R2 | 3 | 3 | 0.874 | 0.913 | 0.913 | 0.880 | 4.5 | 4.5 | 0.7 | 5.9 | 5.9 | 2.5 |
| Chicken_wings | Chicken_breast+Chicken_thighs+Chicken_wings | R2 | 3 | 3 | 0.840 | 0.739 | 0.739 | 0.823 | -11.9 | -11.9 | -2.0 | 10.5 | 10.5 | 13.6 |
| Cucumber | Cucumber | R2 | 2 | 1 | 1.034 | 1.000 | 1.000 | 1.022 | -3.3 | -3.3 | -1.2 | 3.3 | 3.3 | 1.2 |
| Edamame | Edamame | R2 | 1 | 1 | 0.812 | 0.676 | 0.676 | 0.760 | -16.8 | -16.8 | -6.4 | 16.8 | 16.8 | 6.4 |
| Egg | Egg | R2 | 3 | 3 | 1.038 | 1.030 | 1.030 | 1.037 | -0.8 | -0.8 | -0.1 | 5.5 | 5.5 | 6.1 |
| Green_Bean | Green_Bean | R2 | 3 | 3 | 0.994 | 0.528 | 0.528 | 0.900 | -46.9 | -46.9 | -9.5 | 48.0 | 48.0 | 11.4 |
| Peach | Peach | R2 | 2 | 1 | 0.946 | 1.000 | 1.000 | 0.965 | 5.7 | 5.7 | 2.0 | 5.7 | 5.7 | 2.0 |
| Pork_Chop | Pork_Chop | R2 | 3 | 3 | 1.046 | 0.922 | 0.922 | 1.025 | -11.8 | -11.8 | -2.0 | 11.4 | 11.4 | 1.5 |
| Shrimp | Shrimp | R2 | 2 | 2 | 0.732 | 0.541 | 0.541 | 0.685 | -26.1 | -26.1 | -6.4 | 25.8 | 25.8 | 8.5 |
| Tomato | Tomato | R2 | 5 | 5 | 1.097 | 1.000 | 1.000 | 1.087 | -8.9 | -8.9 | -0.9 | 8.4 | 8.4 | 2.6 |
