> **path test on development objects, not a result: both versions were fitted on these objects**

# PAR/kcal: the leave-one-object-out endpoint Q2x (amendment A5.2)

Mode: loo-dry.  Objects in the list: 243; scored: 243; left out (no weight or no volume): 0; with a leave-one-out row: 239; without (priced by S, listed in no_loo_row.csv): 4.  Training objects: 243 (226 mass-ok).  Q2x primary objects (mass-ok with a leave-one-out row): 222 in 51 categories and 47 families.  Intervals: 95 % percentile bootstrap over whole families, 10000 resamples, seed 20261205; a cell with fewer than 5 families is printed and marked as not assessed (no word).

L = the frozen recipe of version 2 (par_kcal_v2.build_table_v2, mode dsh, steps a and b, no alias map) with a table built WITHOUT the scored object; S = the shipped rule; F1 and F2 = versions 1 and 2 as frozen (their tables never hold a pool object that is not among the 243 development objects).

## Endpoint Q2x

| endpoint | what | value |
|---|---|---|
| Q2x | L, median APE of the mass | 6.4 [4.9, 9.0] (n 222, 47 fam) |
| Q2x | S on the same objects | 11.3 [8.5, 14.5] (n 222, 47 fam) |
| Q2x | F2 (version 2 as frozen) on the same objects | 5.4 [4.1, 6.8] (n 222, 47 fam) |
| Q2x | L minus S, same objects | median of per-object APE differences -3.46 [-7.77, -1.49]; difference of medians -4.85 [-7.29, -1.73] (n 222, 47 fam); word: BETTER |
| Q2x | L minus F2, same objects | median of per-object APE differences 1.27 [0.85, 1.80]; difference of medians 1.03 [0.80, 2.26] (n 222, 47 fam); word: WORSE |
| Q2x | coverage of the 80 % mass range of L (half-width of source row) | 80.6 % [72.7, 87.7] (179 of 222, 47 fam, h 0.164) |
| Q2x | coverage of the 80 % mass range of F2 | 87.8 % [81.7, 93.4] (195 of 222, 47 fam, h 0.164) |

Declared before any value was read (A5.2 point 4): Q2x (amendment A5.2 point 4, written before any value of the 102 objects was read): S on the objects of Q2x between 10 and 18 %; the leave-one-out row between 5 and 10 %; the paired word BETTER if the cell holds at least 12 families; coverage of the 80 % range between 65 and 82 %.

Mechanical comparison (the reading is the planner's):

- Q2x_S_between_10_and_18: {"value": 11.26765907437971, "holds": true}
- Q2x_L_between_5_and_10: {"value": 6.416329391459608, "holds": true}
- Q2x_paired_BETTER_if_12_families: {"n_fam": 47, "word": "BETTER", "word_md": "BETTER", "applies": true, "holds": true}
- Q2x_coverage_L_between_65_and_82_percent: {"value_percent": 80.63063063063063, "holds": true}

## Line `mass_primary`: mass, mass-ok objects (primary line); objects with a leave-one-out row only

Measure mass:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 222 | 47 | 11.3 [8.5, 14.5] | 15.2 [12.6, 17.9] | 33.5 [29.6, 36.2] | -2.0 [-9.1, 1.3] |
| all, L | 222 | 47 | 6.4 [4.9, 9.0] | 9.9 [8.0, 12.1] | 22.5 [18.4, 31.1] | -1.2 [-2.5, 0.0] |
| all, F2 | 222 | 47 | 5.4 [4.1, 6.8] | 7.8 [6.3, 9.4] | 16.8 [14.4, 23.8] | -1.0 [-1.9, 0.0] |
| R12, S | 165 | 35 | 10.6 [7.5, 14.0] | 13.6 [11.0, 16.4] | 29.7 [27.1, 33.6] | -1.8 [-9.3, 1.4] |
| R12, L | 165 | 35 | 6.2 [4.6, 9.3] | 9.6 [7.3, 12.2] | 21.7 [16.7, 31.2] | -1.1 [-2.4, 0.0] |
| R12, F1 | 165 | 35 | 5.0 [3.8, 7.5] | 7.8 [5.9, 9.8] | 17.3 [13.6, 24.7] | -1.0 [-2.1, 0.1] |
| R12, F2 | 165 | 35 | 4.6 [3.8, 7.2] | 7.7 [5.8, 9.8] | 17.0 [13.3, 24.8] | -0.9 [-1.9, 0.0] |
| R2, S | 57 | 14 | 14.2 [7.4, 31.6] | 19.7 [13.8, 26.3] | 38.9 [33.3, 49.6] | -2.9 [-31.2, 4.5] |
| R2, L | 57 | 14 | 8.1 [5.3, 9.4] | 10.7 [7.4, 14.6] | 22.6 [14.9, 36.7] | -1.6 [-5.8, 2.1] |
| R2, F2 | 57 | 14 | 6.4 [4.1, 7.5] | 8.0 [5.7, 10.5] | 16.8 [12.1, 24.9] | -1.2 [-4.6, 1.9] |


## Line `mass_all`: mass, all weighed objects (second line); objects with a leave-one-out row only

Measure mass:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 239 | 49 | 11.9 [9.2, 14.8] | 17.4 [14.2, 21.3] | 35.1 [31.2, 40.4] | -2.2 [-9.2, 1.3] |
| all, L | 239 | 49 | 7.6 [5.3, 9.2] | 12.5 [9.7, 16.2] | 26.7 [19.9, 35.5] | -0.8 [-2.1, 0.1] |
| all, F2 | 239 | 49 | 6.0 [4.4, 7.2] | 10.5 [7.9, 14.1] | 22.5 [16.8, 27.1] | -0.6 [-1.7, 0.1] |
| R12, S | 177 | 35 | 11.1 [8.8, 14.2] | 15.9 [12.5, 20.4] | 30.9 [27.2, 35.6] | -1.8 [-9.1, 1.4] |
| R12, L | 177 | 35 | 7.0 [4.8, 10.0] | 12.3 [8.8, 17.0] | 26.8 [18.8, 35.5] | -1.0 [-2.2, 0.1] |
| R12, F1 | 177 | 35 | 6.0 [4.0, 8.0] | 10.6 [7.4, 15.0] | 23.2 [16.2, 27.1] | -0.8 [-1.7, 0.1] |
| R12, F2 | 177 | 35 | 5.7 [4.0, 8.3] | 10.5 [7.3, 14.9] | 22.8 [16.2, 27.2] | -0.8 [-1.8, 0.1] |
| R2, S | 62 | 16 | 14.7 [8.4, 32.4] | 21.8 [15.5, 29.4] | 40.6 [33.7, 50.7] | -3.0 [-19.1, 5.7] |
| R2, L | 62 | 16 | 8.7 [6.3, 10.1] | 13.1 [9.1, 19.1] | 24.1 [18.5, 44.2] | -0.4 [-5.3, 2.4] |
| R2, F2 | 62 | 16 | 6.6 [4.5, 8.0] | 10.6 [7.2, 16.0] | 19.3 [14.3, 35.3] | -0.4 [-4.1, 2.0] |


## Line `kcal_primary`: kcal, objects without mass_suspect (primary line); objects with a leave-one-out row only

Measure kcal_e0:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 204 | 43 | 15.9 [12.3, 22.2] | 20.3 [16.6, 24.2] | 40.6 [35.4, 53.1] | -6.9 [-13.1, -0.5] |
| all, L | 204 | 43 | 11.4 [9.2, 15.0] | 15.8 [12.6, 19.5] | 36.3 [25.9, 49.1] | -4.4 [-9.1, -1.2] |
| all, F2 | 204 | 43 | 10.5 [8.0, 13.2] | 14.3 [11.3, 18.0] | 32.0 [24.9, 48.7] | -4.1 [-7.9, -1.0] |
| R12, S | 163 | 35 | 15.9 [11.8, 23.8] | 20.2 [16.1, 24.7] | 40.2 [34.9, 50.6] | -7.7 [-15.6, -3.1] |
| R12, L | 163 | 35 | 12.9 [9.3, 16.4] | 16.4 [12.8, 20.6] | 37.2 [26.1, 50.1] | -5.0 [-10.2, -1.6] |
| R12, F1 | 163 | 35 | 12.1 [8.1, 15.1] | 15.1 [11.5, 19.2] | 32.2 [25.1, 48.6] | -4.6 [-9.6, -1.5] |
| R12, F2 | 163 | 35 | 11.8 [8.2, 15.0] | 15.0 [11.5, 19.1] | 32.3 [25.0, 48.7] | -4.6 [-9.7, -1.5] |
| R2, S | 41 | 10 | 14.3 [8.0, 24.9] | 20.4 [12.5, 27.9] | 45.8 [22.9, 70.8] | -0.3 [-16.7, 12.8] |
| R2, L | 41 | 10 | 9.0 [4.2, 12.8] | 13.0 [7.9, 19.1] | 25.8 [15.1, 55.2] | 0.9 [-9.1, 2.7] |
| R2, F2 | 41 | 10 | 8.0 [4.1, 10.3] | 11.6 [7.3, 17.4] | 25.0 [12.7, 55.4] | 1.0 [-7.8, 2.5] |

Measure kcal_e1:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 204 | 43 | 15.7 [10.4, 22.6] | 22.2 [16.8, 28.7] | 53.7 [36.8, 80.1] | -2.7 [-9.9, 1.4] |
| all, L | 204 | 43 | 9.1 [6.5, 13.9] | 17.6 [12.3, 24.2] | 49.2 [32.4, 77.0] | -1.6 [-4.7, 0.6] |
| all, F2 | 204 | 43 | 7.7 [5.3, 11.4] | 16.1 [10.8, 22.8] | 48.2 [29.6, 77.1] | -1.2 [-3.8, 0.2] |
| R12, S | 163 | 35 | 16.9 [10.6, 25.8] | 22.8 [16.4, 30.6] | 53.8 [35.4, 80.6] | -4.0 [-15.6, 1.4] |
| R12, L | 163 | 35 | 10.2 [7.1, 16.8] | 18.9 [12.6, 26.8] | 51.4 [33.0, 77.7] | -2.4 [-6.3, 0.1] |
| R12, F1 | 163 | 35 | 8.8 [5.3, 13.7] | 17.5 [11.2, 25.4] | 49.7 [30.3, 77.8] | -1.8 [-5.4, -0.2] |
| R12, F2 | 163 | 35 | 8.9 [5.1, 13.6] | 17.4 [11.1, 25.3] | 49.5 [30.3, 77.7] | -1.9 [-4.5, -0.2] |
| R2, S | 41 | 10 | 10.4 [6.4, 25.0] | 19.7 [10.7, 28.4] | 45.8 [18.7, 71.8] | -0.4 [-8.0, 12.8] |
| R2, L | 41 | 10 | 7.9 [2.8, 9.0] | 12.2 [6.4, 18.9] | 29.1 [9.5, 55.2] | 1.0 [-2.8, 2.5] |
| R2, F2 | 41 | 10 | 6.1 [2.6, 8.1] | 10.6 [5.7, 16.8] | 27.0 [10.0, 55.9] | 0.7 [-1.2, 2.3] |


## Line `kcal_all`: kcal, all weighed objects (second line); objects with a leave-one-out row only

Measure kcal_e0:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 237 | 49 | 17.1 [13.5, 24.0] | 22.8 [19.0, 27.0] | 42.9 [36.7, 54.0] | -7.5 [-14.9, -2.7] |
| all, L | 237 | 49 | 11.4 [9.4, 15.0] | 17.9 [14.4, 22.1] | 41.4 [32.2, 50.7] | -4.8 [-9.0, -1.6] |
| all, F2 | 237 | 49 | 11.1 [8.4, 13.3] | 16.4 [13.1, 20.5] | 38.1 [28.8, 48.7] | -4.1 [-6.8, -1.2] |
| R12, S | 175 | 35 | 15.9 [12.3, 24.1] | 22.1 [17.5, 27.1] | 41.6 [35.4, 53.6] | -7.5 [-14.8, -3.1] |
| R12, L | 175 | 35 | 13.6 [9.9, 17.1] | 18.6 [14.3, 23.6] | 41.5 [31.2, 54.1] | -5.0 [-9.5, -1.6] |
| R12, F1 | 175 | 35 | 12.2 [8.5, 15.3] | 17.4 [13.1, 22.3] | 39.1 [27.8, 50.7] | -4.5 [-9.2, -1.5] |
| R12, F2 | 175 | 35 | 11.9 [8.6, 15.2] | 17.3 [13.1, 22.2] | 39.8 [27.7, 50.7] | -4.5 [-9.1, -1.5] |
| R2, S | 62 | 16 | 21.3 [12.8, 33.5] | 24.9 [18.5, 31.6] | 49.6 [35.5, 65.9] | -7.5 [-28.9, 2.0] |
| R2, L | 62 | 16 | 9.2 [7.7, 12.0] | 15.8 [10.9, 22.5] | 40.6 [18.8, 59.9] | -4.2 [-9.2, 2.2] |
| R2, F2 | 62 | 16 | 8.3 [6.5, 12.1] | 13.9 [9.8, 19.8] | 35.1 [17.1, 51.5] | -2.7 [-6.6, 2.0] |

Measure kcal_e1:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 237 | 49 | 17.1 [12.6, 25.0] | 24.4 [19.4, 30.4] | 54.2 [39.8, 80.3] | -4.4 [-12.6, 0.6] |
| all, L | 237 | 49 | 9.3 [8.0, 14.0] | 19.5 [14.4, 25.7] | 50.3 [37.3, 77.2] | -2.1 [-5.1, 0.1] |
| all, F2 | 237 | 49 | 8.4 [6.3, 11.8] | 17.9 [12.9, 24.1] | 48.7 [32.3, 77.1] | -1.5 [-4.0, -0.2] |
| R12, S | 175 | 35 | 16.9 [10.9, 26.3] | 24.4 [17.9, 32.1] | 54.7 [38.1, 80.6] | -4.0 [-13.3, 1.4] |
| R12, L | 175 | 35 | 10.4 [7.5, 17.5] | 20.9 [14.4, 28.6] | 53.2 [37.4, 77.7] | -2.1 [-5.9, 0.1] |
| R12, F1 | 175 | 35 | 9.1 [5.9, 14.7] | 19.6 [13.0, 27.4] | 50.8 [32.2, 77.8] | -1.7 [-4.5, -0.2] |
| R12, F2 | 175 | 35 | 9.4 [5.6, 15.1] | 19.5 [13.0, 27.3] | 50.6 [32.3, 77.7] | -1.9 [-4.2, -0.2] |
| R2, S | 62 | 16 | 19.5 [10.3, 33.5] | 24.4 [17.3, 31.8] | 49.6 [35.5, 69.0] | -7.2 [-28.9, 2.0] |
| R2, L | 62 | 16 | 8.7 [6.5, 10.8] | 15.3 [10.0, 22.1] | 40.6 [18.8, 59.9] | -2.2 [-8.7, 2.1] |
| R2, F2 | 62 | 16 | 6.8 [5.3, 10.0] | 13.3 [8.8, 19.4] | 35.1 [17.1, 51.6] | -0.7 [-6.4, 1.9] |

## Paired differences (A minus B; per-object APE; negative favours A) and the words of the rule of 0.6

| line | measure | stratum | A minus B | n | n fam | median APE A | median APE B | difference of medians [CI] | median of differences [CI] | word | literal A5 word |
|---|---|---|---|---|---|---|---|---|---|---|---|
| mass_primary | mass | all | L - S | 222 | 47 | 6.4 | 11.3 | -4.85 [-7.29, -1.73] | -3.46 [-7.77, -1.49] | BETTER | BETTER |
| mass_primary | mass | all | L - F2 | 222 | 47 | 6.4 | 5.4 | 1.03 [0.80, 2.26] | 1.27 [0.85, 1.80] | WORSE | WORSE |
| mass_primary | mass | R12 | L - S | 165 | 35 | 6.2 | 10.6 | -4.38 [-7.12, -1.39] | -2.24 [-7.18, -0.91] | BETTER | BETTER |
| mass_primary | mass | R12 | L - F1 | 165 | 35 | 6.2 | 5.0 | 1.26 [0.55, 2.04] | 1.13 [0.64, 1.59] | WORSE | WORSE |
| mass_primary | mass | R12 | L - F2 | 165 | 35 | 6.2 | 4.6 | 1.59 [0.70, 2.19] | 1.12 [0.69, 1.88] | WORSE | WORSE |
| mass_primary | mass | R2 | L - S | 57 | 14 | 8.1 | 14.2 | -6.09 [-23.52, 0.20] | -7.84 [-22.84, -2.72] | NO RESOLVABLE DIFFERENCE | BETTER |
| mass_primary | mass | R2 | L - F2 | 57 | 14 | 8.1 | 6.4 | 1.72 [1.07, 2.63] | 1.51 [1.13, 2.61] | WORSE | WORSE |
| mass_all | mass | all | L - S | 239 | 49 | 7.6 | 11.9 | -4.22 [-6.93, -1.81] | -3.32 [-7.49, -1.49] | BETTER | BETTER |
| mass_all | mass | all | L - F2 | 239 | 49 | 7.6 | 6.0 | 1.63 [0.87, 2.32] | 1.10 [0.74, 1.69] | WORSE | WORSE |
| mass_all | mass | R12 | L - S | 177 | 35 | 7.0 | 11.1 | -4.19 [-6.71, -1.23] | -2.13 [-6.46, -0.91] | BETTER | BETTER |
| mass_all | mass | R12 | L - F1 | 177 | 35 | 7.0 | 6.0 | 0.98 [0.60, 2.09] | 0.99 [0.56, 1.51] | WORSE | WORSE |
| mass_all | mass | R12 | L - F2 | 177 | 35 | 7.0 | 5.7 | 1.22 [0.74, 2.22] | 0.93 [0.61, 1.75] | WORSE | WORSE |
| mass_all | mass | R2 | L - S | 62 | 16 | 8.7 | 14.7 | -6.04 [-23.03, -0.75] | -7.54 [-22.74, -1.32] | BETTER | BETTER |
| mass_all | mass | R2 | L - F2 | 62 | 16 | 8.7 | 6.6 | 2.11 [1.13, 2.63] | 1.24 [1.02, 2.52] | WORSE | WORSE |
| kcal_primary | kcal_e0 | all | L - S | 204 | 43 | 11.4 | 15.9 | -4.45 [-8.77, -0.77] | -3.34 [-7.74, -0.45] | BETTER | BETTER |
| kcal_primary | kcal_e0 | all | L - F2 | 204 | 43 | 11.4 | 10.5 | 0.90 [-0.06, 2.53] | 0.73 [0.43, 1.19] | NO RESOLVABLE DIFFERENCE | WORSE |
| kcal_primary | kcal_e1 | all | L - S | 204 | 43 | 9.1 | 15.7 | -6.67 [-11.70, -2.53] | -2.88 [-6.50, -1.05] | BETTER | BETTER |
| kcal_primary | kcal_e1 | all | L - F2 | 204 | 43 | 9.1 | 7.7 | 1.41 [0.25, 2.53] | 0.86 [0.46, 1.29] | WORSE | WORSE |
| kcal_primary | kcal_e0 | R12 | L - S | 163 | 35 | 12.9 | 15.9 | -2.96 [-8.90, 0.16] | -2.08 [-8.33, -0.11] | NO RESOLVABLE DIFFERENCE | BETTER |
| kcal_primary | kcal_e0 | R12 | L - F1 | 163 | 35 | 12.9 | 12.1 | 0.85 [-0.47, 2.56] | 0.63 [0.33, 1.21] | NO RESOLVABLE DIFFERENCE | WORSE |
| kcal_primary | kcal_e0 | R12 | L - F2 | 163 | 35 | 12.9 | 11.8 | 1.15 [-0.28, 2.78] | 0.71 [0.40, 1.49] | NO RESOLVABLE DIFFERENCE | WORSE |
| kcal_primary | kcal_e1 | R12 | L - S | 163 | 35 | 10.2 | 16.9 | -6.64 [-12.31, -2.31] | -2.76 [-7.18, -0.58] | BETTER | BETTER |
| kcal_primary | kcal_e1 | R12 | L - F1 | 163 | 35 | 10.2 | 8.8 | 1.42 [0.06, 3.39] | 0.68 [0.37, 1.28] | WORSE | WORSE |
| kcal_primary | kcal_e1 | R12 | L - F2 | 163 | 35 | 10.2 | 8.9 | 1.36 [0.07, 3.35] | 0.78 [0.41, 1.60] | WORSE | WORSE |
| kcal_primary | kcal_e0 | R2 | L - S | 41 | 10 | 9.0 | 14.3 | -5.34 [-15.92, -0.22] | -4.71 [-15.52, -0.38] | BETTER | BETTER |
| kcal_primary | kcal_e0 | R2 | L - F2 | 41 | 10 | 9.0 | 8.0 | 1.00 [-1.60, 2.49] | 0.87 [0.30, 1.10] | NO RESOLVABLE DIFFERENCE | WORSE |
| kcal_primary | kcal_e1 | R2 | L - S | 41 | 10 | 7.9 | 10.4 | -2.44 [-16.24, 0.99] | -4.42 [-15.52, -0.38] | NO RESOLVABLE DIFFERENCE | BETTER |
| kcal_primary | kcal_e1 | R2 | L - F2 | 41 | 10 | 7.9 | 6.1 | 1.82 [-1.33, 2.85] | 1.00 [0.38, 1.21] | NO RESOLVABLE DIFFERENCE | WORSE |
| kcal_all | kcal_e0 | all | L - S | 237 | 49 | 11.4 | 17.1 | -5.70 [-11.00, -1.72] | -3.56 [-7.99, -0.87] | BETTER | BETTER |
| kcal_all | kcal_e0 | all | L - F2 | 237 | 49 | 11.4 | 11.1 | 0.29 [-0.32, 2.34] | 0.69 [0.38, 1.10] | NO RESOLVABLE DIFFERENCE | WORSE |
| kcal_all | kcal_e1 | all | L - S | 237 | 49 | 9.3 | 17.1 | -7.83 [-13.73, -3.79] | -3.04 [-6.68, -1.52] | BETTER | BETTER |
| kcal_all | kcal_e1 | all | L - F2 | 237 | 49 | 9.3 | 8.4 | 0.91 [0.03, 2.38] | 0.76 [0.42, 1.19] | WORSE | WORSE |
| kcal_all | kcal_e0 | R12 | L - S | 175 | 35 | 13.6 | 15.9 | -2.27 [-8.38, 0.25] | -2.03 [-8.06, -0.20] | NO RESOLVABLE DIFFERENCE | BETTER |
| kcal_all | kcal_e0 | R12 | L - F1 | 175 | 35 | 13.6 | 12.2 | 1.39 [-0.44, 2.55] | 0.52 [0.25, 1.15] | NO RESOLVABLE DIFFERENCE | WORSE |
| kcal_all | kcal_e0 | R12 | L - F2 | 175 | 35 | 13.6 | 11.9 | 1.68 [-0.25, 2.79] | 0.52 [0.30, 1.19] | NO RESOLVABLE DIFFERENCE | WORSE |
| kcal_all | kcal_e1 | R12 | L - S | 175 | 35 | 10.4 | 16.9 | -6.42 [-11.39, -2.03] | -2.69 [-6.40, -0.59] | BETTER | BETTER |
| kcal_all | kcal_e1 | R12 | L - F1 | 175 | 35 | 10.4 | 9.1 | 1.36 [0.00, 3.67] | 0.63 [0.33, 1.22] | NO RESOLVABLE DIFFERENCE | WORSE |
| kcal_all | kcal_e1 | R12 | L - F2 | 175 | 35 | 10.4 | 9.4 | 1.00 [0.06, 3.59] | 0.68 [0.33, 1.29] | WORSE | WORSE |
| kcal_all | kcal_e0 | R2 | L - S | 62 | 16 | 9.2 | 21.3 | -12.03 [-23.81, -3.80] | -6.54 [-19.49, -2.90] | BETTER | BETTER |
| kcal_all | kcal_e0 | R2 | L - F2 | 62 | 16 | 9.2 | 8.3 | 0.99 [-0.70, 2.61] | 1.02 [0.38, 1.31] | NO RESOLVABLE DIFFERENCE | WORSE |
| kcal_all | kcal_e1 | R2 | L - S | 62 | 16 | 8.7 | 19.5 | -10.81 [-24.25, -2.26] | -6.40 [-22.15, -2.87] | BETTER | BETTER |
| kcal_all | kcal_e1 | R2 | L - F2 | 62 | 16 | 8.7 | 6.8 | 1.92 [-0.21, 2.61] | 1.08 [0.46, 1.65] | NO RESOLVABLE DIFFERENCE | WORSE |

## Coverage of the 80 % ranges at true volume (the half-width of the function's own density source; L: source row of version 2's half-widths)

| line | quantity | stratum | function | source | n | n fam | covered | share [CI] |
|---|---|---|---|---|---|---|---|---|
| mass_primary | mass | all | L | row | 222 | 47 | 179 | 80.6 % [72.7, 87.7] |
| mass_primary | mass | all | F2 | row | 222 | 47 | 195 | 87.8 % [81.7, 93.4] |
| mass_primary | mass | R12 | L | row | 165 | 35 | 135 | 81.8 % [72.8, 89.7] |
| mass_primary | mass | R12 | F2 | row | 165 | 35 | 145 | 87.9 % [80.5, 94.4] |
| mass_primary | mass | R2 | L | row | 57 | 14 | 44 | 77.2 % [61.5, 91.2] |
| mass_primary | mass | R2 | F2 | row | 57 | 14 | 50 | 87.7 % [77.2, 98.0] |
| mass_all | mass | all | L | row | 239 | 49 | 184 | 77.0 % [69.4, 83.7] |
| mass_all | mass | all | F2 | row | 239 | 49 | 200 | 83.7 % [77.6, 89.3] |
| mass_all | mass | R12 | L | row | 177 | 35 | 139 | 78.5 % [69.9, 86.3] |
| mass_all | mass | R12 | F2 | row | 177 | 35 | 149 | 84.2 % [77.0, 90.8] |
| mass_all | mass | R2 | L | row | 62 | 16 | 45 | 72.6 % [57.1, 85.9] |
| mass_all | mass | R2 | F2 | row | 62 | 16 | 51 | 82.3 % [71.2, 92.5] |
| kcal_primary | kcal_e0 | all | L | row | 204 | 43 | 164 | 80.4 % [70.5, 88.7] |
| kcal_primary | kcal_e0 | all | F2 | row | 204 | 43 | 167 | 81.9 % [71.6, 90.5] |
| kcal_primary | kcal_e1 | all | L | row | 204 | 43 | 164 | 80.4 % [69.4, 89.7] |
| kcal_primary | kcal_e1 | all | F2 | row | 204 | 43 | 167 | 81.9 % [70.6, 91.3] |
| kcal_primary | kcal_e0 | R12 | L | row | 163 | 35 | 128 | 78.5 % [67.9, 88.2] |
| kcal_primary | kcal_e0 | R12 | F2 | row | 163 | 35 | 131 | 80.4 % [69.0, 90.4] |
| kcal_primary | kcal_e1 | R12 | L | row | 163 | 35 | 128 | 78.5 % [65.7, 89.6] |
| kcal_primary | kcal_e1 | R12 | F2 | row | 163 | 35 | 131 | 80.4 % [67.3, 91.6] |
| kcal_primary | kcal_e0 | R2 | L | row | 41 | 10 | 36 | 87.8 % [71.4, 100.0] |
| kcal_primary | kcal_e0 | R2 | F2 | row | 41 | 10 | 36 | 87.8 % [71.4, 100.0] |
| kcal_primary | kcal_e1 | R2 | L | row | 41 | 10 | 36 | 87.8 % [71.4, 100.0] |
| kcal_primary | kcal_e1 | R2 | F2 | row | 41 | 10 | 36 | 87.8 % [71.4, 100.0] |
| kcal_all | kcal_e0 | all | L | row | 237 | 49 | 184 | 77.6 % [69.0, 85.3] |
| kcal_all | kcal_e0 | all | F2 | row | 237 | 49 | 187 | 78.9 % [70.0, 86.7] |
| kcal_all | kcal_e1 | all | L | row | 237 | 49 | 184 | 77.6 % [68.0, 85.8] |
| kcal_all | kcal_e1 | all | F2 | row | 237 | 49 | 187 | 78.9 % [69.2, 87.2] |
| kcal_all | kcal_e0 | R12 | L | row | 175 | 35 | 133 | 76.0 % [66.1, 85.2] |
| kcal_all | kcal_e0 | R12 | F2 | row | 175 | 35 | 136 | 77.7 % [67.2, 87.3] |
| kcal_all | kcal_e1 | R12 | L | row | 175 | 35 | 133 | 76.0 % [64.0, 86.2] |
| kcal_all | kcal_e1 | R12 | F2 | row | 175 | 35 | 136 | 77.7 % [65.7, 88.1] |
| kcal_all | kcal_e0 | R2 | L | row | 62 | 16 | 51 | 82.3 % [66.7, 93.2] |
| kcal_all | kcal_e0 | R2 | F2 | row | 62 | 16 | 51 | 82.3 % [66.7, 93.2] |
| kcal_all | kcal_e1 | R2 | L | row | 62 | 16 | 51 | 82.3 % [66.7, 93.2] |
| kcal_all | kcal_e1 | R2 | F2 | row | 62 | 16 | 51 | 82.3 % [66.7, 93.2] |

## By shipped kind (primary lines, all objects with a leave-one-out row)

| line, kind, function, measure | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| mass_primary, pieces, S, mass | 123 | 28 | 17.6 [12.9, 24.7] | 19.4 [16.5, 22.8] | 35.5 [32.4, 42.3] | -4.0 [-14.4, 6.6] |
| mass_primary, pieces, L, mass | 123 | 28 | 10.0 [8.6, 12.9] | 13.0 [10.3, 15.9] | 28.2 [20.7, 35.5] | -2.1 [-3.4, 1.3] |
| mass_primary, pieces, F2, mass | 123 | 28 | 7.9 [6.5, 10.6] | 10.2 [8.2, 12.5] | 23.4 [16.3, 27.1] | -1.7 [-3.0, 1.1] |
| mass_primary, pile, S, mass | 11 | 4 (not assessed (fewer than 5 families)) | 31.0 [12.5, 31.5] | 24.6 [12.6, 31.4] | 31.6 [21.7, 33.5] | -31.0 [-31.5, -12.5] |
| mass_primary, pile, L, mass | 11 | 4 (not assessed (fewer than 5 families)) | 8.5 [5.3, 16.4] | 9.5 [6.7, 14.3] | 16.7 [8.7, 17.9] | -6.1 [-8.5, -5.2] |
| mass_primary, pile, F2, mass | 11 | 4 (not assessed (fewer than 5 families)) | 6.1 [4.0, 10.0] | 6.4 [5.0, 8.8] | 10.5 [6.3, 11.3] | -4.4 [-6.1, -3.4] |
| mass_primary, puree, S, mass | 7 | 1 (not assessed (fewer than 5 families)) | 4.8 [4.8, 4.8] | 7.8 [7.8, 7.8] | 14.4 [14.4, 14.4] | 2.8 [2.8, 2.8] |
| mass_primary, puree, L, mass | 7 | 1 (not assessed (fewer than 5 families)) | 5.0 [5.0, 5.0] | 7.6 [7.6, 7.6] | 15.8 [15.8, 15.8] | 0.1 [0.1, 0.1] |
| mass_primary, puree, F2, mass | 7 | 1 (not assessed (fewer than 5 families)) | 4.3 [4.3, 4.3] | 6.6 [6.6, 6.6] | 13.7 [13.7, 13.7] | 0.1 [0.1, 0.1] |
| mass_primary, single, S, mass | 49 | 10 | 2.6 [1.4, 4.9] | 4.5 [2.7, 6.4] | 10.6 [5.8, 14.6] | 0.0 [-3.1, 1.4] |
| mass_primary, single, L, mass | 49 | 10 | 2.5 [1.6, 4.9] | 4.4 [2.5, 6.6] | 8.8 [5.0, 11.1] | -0.3 [-1.3, 0.9] |
| mass_primary, single, F2, mass | 49 | 10 | 2.2 [1.2, 4.1] | 3.5 [2.0, 5.2] | 6.9 [4.2, 8.8] | -0.2 [-1.1, 0.6] |
| mass_primary, solid, S, mass | 32 | 5 | 10.5 [5.9, 14.2] | 13.4 [8.4, 17.4] | 19.6 [14.4, 36.2] | -9.9 [-14.2, 1.2] |
| mass_primary, solid, L, mass | 32 | 5 | 4.0 [2.8, 5.1] | 7.1 [3.5, 12.0] | 18.9 [6.4, 24.3] | -1.1 [-2.7, 0.2] |
| mass_primary, solid, F2, mass | 32 | 5 | 3.3 [2.4, 4.2] | 5.5 [3.0, 8.7] | 13.5 [5.5, 18.1] | -0.9 [-2.2, 0.1] |
| kcal_primary, pieces, S, kcal_e0 | 110 | 25 | 20.3 [12.6, 25.9] | 22.1 [18.3, 26.5] | 41.1 [35.6, 49.4] | -6.3 [-12.5, 9.5] |
| kcal_primary, pieces, L, kcal_e0 | 110 | 25 | 11.3 [8.9, 16.0] | 15.6 [12.2, 19.5] | 33.9 [26.2, 44.0] | -1.5 [-5.3, 2.3] |
| kcal_primary, pieces, F2, kcal_e0 | 110 | 25 | 10.2 [7.2, 15.0] | 13.9 [10.7, 17.3] | 31.5 [23.9, 40.0] | -1.5 [-4.1, 1.9] |
| kcal_primary, pieces, S, kcal_e1 | 110 | 25 | 21.1 [14.5, 25.5] | 22.1 [18.5, 26.2] | 41.1 [35.2, 49.4] | -2.7 [-12.2, 9.8] |
| kcal_primary, pieces, L, kcal_e1 | 110 | 25 | 9.8 [7.5, 14.2] | 15.1 [11.6, 19.1] | 33.9 [26.2, 44.0] | -0.9 [-3.3, 2.5] |
| kcal_primary, pieces, F2, kcal_e1 | 110 | 25 | 9.0 [6.5, 11.9] | 13.3 [10.0, 16.9] | 31.5 [23.9, 40.0] | -1.0 [-2.8, 2.0] |
| kcal_primary, pile, S, kcal_e0 | 7 | 3 (not assessed (fewer than 5 families)) | 35.7 [9.9, 36.9] | 26.9 [9.9, 36.5] | 37.9 [15.9, 39.3] | -35.7 [-36.9, -6.0] |
| kcal_primary, pile, L, kcal_e0 | 7 | 3 (not assessed (fewer than 5 families)) | 16.3 [16.3, 20.6] | 17.5 [15.7, 20.6] | 25.0 [16.5, 35.5] | -16.3 [-20.6, -0.9] |
| kcal_primary, pile, F2, kcal_e0 | 7 | 3 (not assessed (fewer than 5 families)) | 12.6 [10.4, 19.3] | 14.4 [10.4, 19.3] | 20.9 [11.3, 30.7] | -12.6 [-19.3, -0.9] |
| kcal_primary, pile, S, kcal_e1 | 7 | 3 (not assessed (fewer than 5 families)) | 31.0 [9.9, 62.0] | 33.6 [9.9, 62.0] | 60.9 [15.9, 67.4] | -31.0 [-62.0, -6.0] |
| kcal_primary, pile, L, kcal_e1 | 7 | 3 (not assessed (fewer than 5 families)) | 16.1 [8.5, 57.3] | 24.6 [7.8, 57.3] | 55.7 [8.7, 65.3] | -8.7 [-57.3, -0.9] |
| kcal_primary, pile, F2, kcal_e1 | 7 | 3 (not assessed (fewer than 5 families)) | 9.5 [6.1, 56.6] | 21.5 [5.6, 56.6] | 55.4 [6.3, 62.7] | -6.3 [-56.6, -0.9] |
| kcal_primary, puree, S, kcal_e0 | 7 | 1 (not assessed (fewer than 5 families)) | 53.1 [53.1, 53.1] | 49.2 [49.2, 49.2] | 56.9 [56.9, 56.9] | -53.1 [-53.1, -53.1] |
| kcal_primary, puree, L, kcal_e0 | 7 | 1 (not assessed (fewer than 5 families)) | 54.1 [54.1, 54.1] | 50.5 [50.5, 50.5] | 58.5 [58.5, 58.5] | -54.1 [-54.1, -54.1] |
| kcal_primary, puree, F2, kcal_e0 | 7 | 1 (not assessed (fewer than 5 families)) | 54.3 [54.3, 54.3] | 50.5 [50.5, 50.5] | 58.1 [58.1, 58.1] | -54.3 [-54.3, -54.3] |
| kcal_primary, puree, S, kcal_e1 | 7 | 1 (not assessed (fewer than 5 families)) | 53.1 [53.1, 53.1] | 49.2 [49.2, 49.2] | 56.9 [56.9, 56.9] | -53.1 [-53.1, -53.1] |
| kcal_primary, puree, L, kcal_e1 | 7 | 1 (not assessed (fewer than 5 families)) | 54.1 [54.1, 54.1] | 50.5 [50.5, 50.5] | 58.5 [58.5, 58.5] | -54.1 [-54.1, -54.1] |
| kcal_primary, puree, F2, kcal_e1 | 7 | 1 (not assessed (fewer than 5 families)) | 54.3 [54.3, 54.3] | 50.5 [50.5, 50.5] | 58.1 [58.1, 58.1] | -54.3 [-54.3, -54.3] |
| kcal_primary, single, S, kcal_e0 | 48 | 10 | 7.1 [3.9, 13.1] | 9.7 [6.4, 13.1] | 18.9 [13.6, 30.5] | -3.0 [-10.0, 0.8] |
| kcal_primary, single, L, kcal_e0 | 48 | 10 | 8.2 [4.4, 11.1] | 9.5 [6.8, 12.3] | 15.9 [11.6, 32.6] | -4.3 [-9.4, 0.0] |
| kcal_primary, single, F2, kcal_e0 | 48 | 10 | 6.7 [4.0, 11.1] | 9.0 [6.3, 11.8] | 15.0 [11.3, 26.6] | -4.5 [-9.4, 0.6] |
| kcal_primary, single, S, kcal_e1 | 48 | 10 | 3.0 [1.4, 7.2] | 8.4 [3.2, 14.2] | 23.7 [6.4, 48.5] | 0.2 [-1.4, 1.4] |
| kcal_primary, single, L, kcal_e1 | 48 | 10 | 2.6 [1.5, 7.5] | 8.2 [3.0, 13.8] | 22.2 [4.8, 43.6] | 0.2 [-1.1, 1.5] |
| kcal_primary, single, F2, kcal_e1 | 48 | 10 | 2.2 [1.2, 6.2] | 7.5 [2.5, 12.9] | 18.1 [4.0, 43.9] | 0.2 [-0.9, 1.2] |
| kcal_primary, solid, S, kcal_e0 | 32 | 5 | 16.9 [10.9, 33.5] | 21.9 [12.5, 29.3] | 34.8 [18.0, 56.0] | -14.5 [-33.5, -1.5] |
| kcal_primary, solid, L, kcal_e0 | 32 | 5 | 15.8 [7.1, 23.6] | 17.5 [11.5, 21.7] | 26.1 [18.3, 33.5] | -11.2 [-23.3, 3.6] |
| kcal_primary, solid, F2, kcal_e0 | 32 | 5 | 14.1 [5.1, 23.5] | 16.0 [9.6, 20.9] | 25.9 [17.0, 32.3] | -8.7 [-23.5, 2.6] |
| kcal_primary, solid, S, kcal_e1 | 32 | 5 | 16.9 [10.9, 80.6] | 34.6 [12.5, 61.1] | 80.7 [18.0, 81.1] | -14.5 [-80.6, -1.5] |
| kcal_primary, solid, L, kcal_e1 | 32 | 5 | 15.8 [7.1, 77.7] | 31.5 [11.5, 57.6] | 77.9 [18.3, 78.4] | -9.5 [-77.7, 3.6] |
| kcal_primary, solid, F2, kcal_e1 | 32 | 5 | 14.1 [4.6, 77.7] | 29.9 [10.0, 57.4] | 77.8 [17.9, 78.2] | -8.4 [-77.7, 2.6] |

## Per category (Q2x objects: mass-ok with a leave-one-out row; the density each function used, bias in percent)

| category | family | status | n all | n mass-ok | n Q2x | n no row | d true | d S | d L | d F2 | bias S % | bias L % | bias F2 % | median APE S | L | F2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Apple | Apple | R12 | 7 | 6 | 6 | 0 | 0.849 | 0.850 | 0.849 | 0.849 | 0.1 | 0.0 | 0.0 | 1.6 | 1.8 | 1.5 |
| Asparagus | Asparagus | R2 | 2 | 2 | 2 | 0 | 0.925 | 0.528 | 0.756 | 0.818 | -42.9 | -18.3 | -11.5 | 42.1 | 22.9 | 14.8 |
| Avocado | Avocado | R2 | 3 | 3 | 3 | 0 | 0.991 | 1.000 | 0.993 | 0.992 | 0.9 | 0.2 | 0.1 | 1.4 | 1.3 | 1.0 |
| Bagel | Bagel | R2 | 8 | 8 | 8 | 0 | 0.362 | 0.450 | 0.368 | 0.367 | 24.4 | 1.6 | 1.4 | 26.2 | 9.3 | 8.2 |
| Baked_Potato | Baked_Potato+Sweet Potato | R2 | 6 | 6 | 6 | 0 | 1.020 | 1.080 | 1.026 | 1.025 | 5.8 | 0.6 | 0.5 | 6.6 | 7.8 | 6.6 |
| Banana | Banana | R12 | 7 | 7 | 7 | 0 | 0.954 | 0.980 | 0.956 | 0.956 | 2.7 | 0.2 | 0.2 | 1.4 | 2.5 | 2.2 |
| Bell Pepper | Bell Pepper | R2 | 3 | 3 | 3 | 0 | 0.853 | 0.630 | 0.800 | 0.813 | -26.1 | -6.2 | -4.6 | 33.5 | 31.4 | 23.8 |
| Breaded_Fish | Breaded_Fish | R12 | 9 | 7 | 7 | 0 | 0.758 | 0.739 | 0.756 | 0.757 | -2.5 | -0.2 | -0.2 | 4.9 | 3.1 | 2.7 |
| Broccoli | Broccoli | R12 | 7 | 7 | 7 | 0 | 0.593 | 0.659 | 0.598 | 0.597 | 11.2 | 0.9 | 0.8 | 7.0 | 4.6 | 4.0 |
| Burger | Burger | R12 | 6 | 5 | 5 | 0 | 0.519 | 0.571 | 0.525 | 0.524 | 10.0 | 1.2 | 1.0 | 9.0 | 6.3 | 5.2 |
| Cabbage | Cabbage | R2 | 3 | 3 | 3 | 0 | 0.640 | 0.634 | 0.639 | 0.639 | -1.0 | -0.2 | -0.2 | 6.6 | 10.6 | 7.5 |
| Cake | Cake | R12 | 4 | 4 | 4 | 0 | 0.676 | 0.415 | 0.627 | 0.636 | -38.6 | -7.3 | -5.8 | 38.9 | 33.0 | 26.8 |
| Carrot | Carrot | R12 | 6 | 4 | 4 | 0 | 1.008 | 1.050 | 1.015 | 1.013 | 4.1 | 0.6 | 0.5 | 4.3 | 9.7 | 7.6 |
| Cauliflower | Cauliflower | R2 | 4 | 3 | 3 | 0 | 0.807 | 0.524 | 0.733 | 0.754 | -35.1 | -9.2 | -6.6 | 35.1 | 9.2 | 6.6 |
| Chicken_breast | Chicken_breast+Chicken_thighs+Chicken_wings | R2 | 3 | 3 | 3 | 0 | 0.667 | 0.913 | 0.714 | 0.701 | 37.0 | 7.0 | 5.1 | 36.2 | 24.3 | 18.1 |
| Chicken_thighs | Chicken_breast+Chicken_thighs+Chicken_wings | R2 | 3 | 3 | 3 | 0 | 0.874 | 0.913 | 0.882 | 0.880 | 4.5 | 1.0 | 0.7 | 5.9 | 3.4 | 2.5 |
| Chicken_wings | Chicken_breast+Chicken_thighs+Chicken_wings | R2 | 3 | 3 | 3 | 0 | 0.840 | 0.739 | 0.817 | 0.823 | -11.9 | -2.7 | -2.0 | 10.5 | 19.4 | 13.6 |
| Cinnamon_Roll | Cinnamon_Roll | R12 | 7 | 6 | 6 | 0 | 0.391 | 0.433 | 0.395 | 0.395 | 10.7 | 1.0 | 0.9 | 10.6 | 6.0 | 5.0 |
| Cookies | Cookies | R12 | 5 | 5 | 5 | 0 | 0.765 | 0.600 | 0.742 | 0.746 | -21.5 | -2.9 | -2.4 | 21.0 | 10.0 | 8.3 |
| Corn dog | Corn dog | R12 | 5 | 5 | 5 | 0 | 0.687 | 0.800 | 0.700 | 0.698 | 16.5 | 1.9 | 1.5 | 14.5 | 5.4 | 4.4 |
| Corn_Stick | Corn_Stick | R2 | 6 | 4 | 4 | 0 | 0.926 | 0.630 | 0.871 | 0.884 | -32.0 | -6.0 | -4.6 | 31.6 | 5.2 | 4.0 |
| Crab cake | Crab cake | R12 | 4 | 4 | 4 | 0 | 0.797 | 1.000 | 0.826 | 0.820 | 25.5 | 3.7 | 2.8 | 28.5 | 8.3 | 6.4 |
| Croissant | Croissant | R12 | 5 | 4 | 4 | 0 | 0.267 | 0.250 | 0.264 | 0.265 | -6.5 | -1.0 | -0.8 | 5.8 | 4.2 | 3.2 |
| Cucumber | Cucumber | R2 | 2 | 1 | 0 | 1 |  |  |  |  |  |  |  |  |  |  |
| Doughnut | Doughnut | R12 | 6 | 6 | 6 | 0 | 0.434 | 0.433 | 0.434 | 0.434 | -0.2 | 0.0 | 0.0 | 14.1 | 16.8 | 14.2 |
| Edamame | Edamame | R2 | 1 | 1 | 0 | 1 |  |  |  |  |  |  |  |  |  |  |
| Egg | Egg | R2 | 3 | 3 | 3 | 0 | 1.038 | 1.030 | 1.036 | 1.037 | -0.8 | -0.2 | -0.1 | 5.5 | 8.6 | 6.1 |
| Falafel | Falafel | R12 | 5 | 4 | 4 | 0 | 0.884 | 0.800 | 0.870 | 0.873 | -9.5 | -1.6 | -1.2 | 9.2 | 1.2 | 0.9 |
| Green_Bean | Green_Bean | R2 | 3 | 3 | 3 | 0 | 0.994 | 0.528 | 0.861 | 0.900 | -46.9 | -13.4 | -9.5 | 48.0 | 16.0 | 11.4 |
| Kiwi | Kiwi | R12 | 5 | 4 | 4 | 0 | 1.010 | 1.000 | 1.008 | 1.009 | -1.0 | -0.2 | -0.1 | 0.7 | 0.7 | 0.5 |
| Lasagna | Lasagna | R12 | 1 | 1 | 0 | 1 |  |  |  |  |  |  |  |  |  |  |
| Lobster | Lobster | R12 | 2 | 2 | 2 | 0 | 0.611 | 0.571 | 0.596 | 0.602 | -6.5 | -2.4 | -1.5 | 9.9 | 17.0 | 10.4 |
| Mango | Mango | R12 | 5 | 5 | 5 | 0 | 0.981 | 1.000 | 0.983 | 0.983 | 1.9 | 0.2 | 0.2 | 0.8 | 1.9 | 1.5 |
| Meatloaf | Meatloaf | R12 | 5 | 5 | 5 | 0 | 1.085 | 0.922 | 1.064 | 1.068 | -15.0 | -2.0 | -1.6 | 15.5 | 5.1 | 4.2 |
| Melons | Melons | R12 | 6 | 6 | 6 | 0 | 0.884 | 0.676 | 0.861 | 0.864 | -23.6 | -2.7 | -2.3 | 27.6 | 19.5 | 16.5 |
| Muffin | Muffin | R12 | 5 | 5 | 5 | 0 | 0.539 | 0.400 | 0.520 | 0.523 | -25.8 | -3.6 | -3.0 | 31.7 | 20.3 | 16.3 |
| Omelet | Omelet | R12 | 7 | 7 | 7 | 0 | 0.904 | 0.930 | 0.906 | 0.906 | 2.9 | 0.2 | 0.2 | 4.8 | 5.0 | 4.3 |
| Onion | Onion | R12 | 5 | 3 | 3 | 0 | 0.919 | 0.676 | 0.859 | 0.876 | -26.4 | -6.5 | -4.7 | 27.0 | 7.5 | 5.4 |
| Pancake | Pancake | R12 | 5 | 5 | 5 | 0 | 0.521 | 0.433 | 0.509 | 0.511 | -16.9 | -2.2 | -1.8 | 14.8 | 15.6 | 12.6 |
| Pasta_mixed_dishes | Pasta_mixed_dishes | R12 | 2 | 2 | 2 | 0 | 0.800 | 0.675 | 0.753 | 0.771 | -15.6 | -5.9 | -3.6 | 15.4 | 11.5 | 7.2 |
| Peach | Peach | R2 | 2 | 1 | 0 | 1 |  |  |  |  |  |  |  |  |  |  |
| Pie | Pie | R12 | 6 | 6 | 6 | 0 | 0.810 | 0.790 | 0.808 | 0.809 | -2.5 | -0.3 | -0.2 | 11.0 | 13.3 | 11.2 |
| Pizza | Pizza | R12 | 3 | 3 | 3 | 0 | 0.523 | 0.550 | 0.528 | 0.527 | 5.2 | 1.0 | 0.8 | 23.7 | 35.5 | 26.9 |
| Pork_Chop | Pork_Chop | R2 | 3 | 3 | 3 | 0 | 1.046 | 0.922 | 1.017 | 1.025 | -11.8 | -2.7 | -2.0 | 11.4 | 2.0 | 1.5 |
| Salmon_Grill | Salmon_Grill | R12 | 8 | 8 | 8 | 0 | 1.062 | 0.913 | 1.050 | 1.052 | -14.0 | -1.1 | -1.0 | 13.8 | 3.2 | 2.8 |
| Sausages | Sausages | R12 | 3 | 3 | 3 | 0 | 1.073 | 1.000 | 1.056 | 1.061 | -6.8 | -1.5 | -1.1 | 4.9 | 2.4 | 1.8 |
| Shrimp | Shrimp | R2 | 2 | 2 | 2 | 0 | 0.732 | 0.541 | 0.657 | 0.685 | -26.1 | -10.3 | -6.4 | 25.8 | 13.4 | 8.5 |
| Strawberry | Strawberry | R12 | 3 | 3 | 3 | 0 | 0.878 | 0.609 | 0.809 | 0.829 | -30.6 | -7.8 | -5.6 | 31.0 | 8.5 | 6.1 |
| Sweet Potato | Baked_Potato+Sweet Potato | R12 | 3 | 3 | 3 | 0 | 1.060 | 1.100 | 1.069 | 1.066 | 3.8 | 0.8 | 0.6 | 2.6 | 1.5 | 1.1 |
| Tofu | Tofu | R12 | 4 | 4 | 4 | 0 | 0.892 | 1.048 | 0.915 | 0.910 | 17.5 | 2.6 | 2.0 | 15.6 | 6.3 | 4.9 |
| Tomato | Tomato+Tomato_slice | R2 | 5 | 5 | 5 | 0 | 1.097 | 1.000 | 1.085 | 1.087 | -8.9 | -1.1 | -0.9 | 8.4 | 3.2 | 2.6 |
| Tomato_slice | Tomato+Tomato_slice | R12 | 4 | 4 | 4 | 0 | 1.013 | 0.761 | 0.969 | 0.978 | -24.9 | -4.4 | -3.5 | 26.3 | 8.7 | 6.8 |
| Tortilla | Tortilla | R12 | 2 | 2 | 2 | 0 | 0.442 | 0.500 | 0.462 | 0.454 | 13.2 | 4.5 | 2.8 | 14.0 | 20.1 | 11.9 |
| Waffle | Waffle | R12 | 6 | 6 | 6 | 0 | 0.464 | 0.433 | 0.461 | 0.461 | -6.7 | -0.7 | -0.6 | 12.3 | 15.5 | 13.1 |
| Yeast_bread | Yeast_bread | R12 | 5 | 5 | 5 | 0 | 0.324 | 0.280 | 0.318 | 0.319 | -13.5 | -1.8 | -1.5 | 13.3 | 7.0 | 5.7 |

## Objects without a leave-one-out row (priced by S; not in any Q2x cell)

| id | category | status | mass-ok | reason | mass g | mass S | APE S % |
|---|---|---|---|---|---|---|---|
| metafood3d_Lasagna_new_lasagna_2 | Lasagna | R12 | 1 | single-object category | 292.0 | 326.8 | 11.9 |
| metafood3d_Cucumber_new_cucumber_2 | Cucumber | R2 | 1 | no other mass-ok object | 68.0 | 65.8 | 3.3 |
| metafood3d_Edamame_new_edamame_2 | Edamame | R2 | 1 | single-object category | 4.0 | 3.3 | 16.8 |
| metafood3d_Peach_new_peach_4 | Peach | R2 | 1 | no other mass-ok object | 167.0 | 176.6 | 5.7 |
