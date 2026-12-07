# PAR/kcal: the leave-one-object-out endpoint Q2x (amendment A5.2)

Mode: loo-score.  Objects in the list: 102; scored: 102; left out (no weight or no volume): 0; with a leave-one-out row: 100; without (priced by S, listed in no_loo_row.csv): 2.  Training objects: 345 (323 mass-ok).  Q2x primary objects (mass-ok with a leave-one-out row): 96 in 28 categories and 23 families.  Intervals: 95 % percentile bootstrap over whole families, 10000 resamples, seed 20261205; a cell with fewer than 5 families is printed and marked as not assessed (no word).

L = the frozen recipe of version 2 (par_kcal_v2.build_table_v2, mode dsh, steps a and b, no alias map) with a table built WITHOUT the scored object; S = the shipped rule; F1 and F2 = versions 1 and 2 as frozen (their tables never hold a pool object that is not among the 243 development objects).

## Endpoint Q2x

| endpoint | what | value |
|---|---|---|
| Q2x | L, median APE of the mass | 9.6 [5.2, 14.1] (n 96, 23 fam) |
| Q2x | S on the same objects | 17.7 [11.1, 25.0] (n 96, 23 fam) |
| Q2x | F2 (version 2 as frozen) on the same objects | 17.5 [10.6, 25.6] (n 96, 23 fam) |
| Q2x | L minus S, same objects | median of per-object APE differences -7.16 [-14.09, -2.81]; difference of medians -8.13 [-16.51, -2.48] (n 96, 23 fam); word: BETTER |
| Q2x | L minus F2, same objects | median of per-object APE differences -5.75 [-10.84, -1.22]; difference of medians -7.97 [-16.49, -2.47] (n 96, 23 fam); word: BETTER |
| Q2x | coverage of the 80 % mass range of L (half-width of source row) | 67.7 % [54.9, 80.7] (65 of 96, 23 fam, h 0.164) |
| Q2x | coverage of the 80 % mass range of F2 | 68.8 % [53.9, 80.5] (66 of 96, 23 fam, h ) |

Declared before any value was read (A5.2 point 4): Q2x (amendment A5.2 point 4, written before any value of the 102 objects was read): S on the objects of Q2x between 10 and 18 %; the leave-one-out row between 5 and 10 %; the paired word BETTER if the cell holds at least 12 families; coverage of the 80 % range between 65 and 82 %.

Mechanical comparison (the reading is the planner's):

- Q2x_S_between_10_and_18: {"value": 17.689470217785605, "holds": true}
- Q2x_L_between_5_and_10: {"value": 9.559976798816505, "holds": true}
- Q2x_paired_BETTER_if_12_families: {"n_fam": 23, "word": "BETTER", "word_md": "BETTER", "applies": true, "holds": true}
- Q2x_coverage_L_between_65_and_82_percent: {"value_percent": 67.70833333333334, "holds": true}

## Line `mass_primary`: mass, mass-ok objects (primary line); objects with a leave-one-out row only

Measure mass:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 96 | 23 | 17.7 [11.1, 25.0] | 23.9 [16.9, 32.9] | 64.2 [32.5, 78.3] | -2.4 [-15.9, 4.9] |
| all, L | 96 | 23 | 9.6 [5.2, 14.1] | 14.5 [10.5, 18.9] | 37.6 [24.6, 45.0] | 0.0 [-2.2, 1.4] |
| all, F2 | 96 | 23 | 17.5 [10.6, 25.6] | 23.1 [16.2, 32.3] | 62.3 [31.5, 78.3] | -1.7 [-10.0, 5.8] |
| R2, S | 21 | 8 | 12.3 [2.2, 24.6] | 18.2 [6.7, 27.6] | 42.2 [17.8, 63.8] | 1.4 [-20.0, 9.8] |
| R2, L | 21 | 8 | 6.4 [1.8, 19.0] | 14.1 [5.1, 21.8] | 39.3 [12.6, 53.1] | 2.1 [0.0, 18.9] |
| R2, F2 | 21 | 8 | 8.2 [2.4, 25.8] | 14.9 [5.6, 23.9] | 30.8 [15.6, 60.4] | 2.7 [-1.7, 18.8] |
| R0, S | 75 | 16 | 19.0 [11.6, 26.8] | 25.4 [16.8, 37.0] | 65.2 [29.9, 85.8] | -6.2 [-18.1, 9.1] |
| R0, L | 75 | 16 | 10.1 [5.5, 14.3] | 14.7 [10.1, 20.0] | 36.7 [22.9, 45.0] | -2.1 [-3.1, -0.9] |


## Line `mass_all`: mass, all weighed objects (second line); objects with a leave-one-out row only

Measure mass:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 100 | 23 | 17.8 [11.4, 25.0] | 24.4 [17.7, 33.2] | 64.9 [33.4, 78.3] | -1.7 [-14.2, 5.5] |
| all, L | 100 | 23 | 10.0 [5.5, 14.4] | 15.4 [11.5, 19.6] | 39.7 [27.7, 47.3] | 0.2 [-2.1, 1.4] |
| all, F2 | 100 | 23 | 17.7 [10.9, 25.8] | 23.7 [17.0, 32.6] | 63.7 [33.2, 78.3] | -0.8 [-9.8, 5.9] |
| R2, S | 22 | 8 | 12.8 [2.2, 25.0] | 18.6 [6.7, 27.6] | 40.7 [18.0, 56.5] | 2.2 [-20.0, 9.8] |
| R2, L | 22 | 8 | 6.4 [1.8, 19.0] | 14.3 [5.1, 21.7] | 38.2 [12.6, 53.1] | 2.7 [0.1, 18.8] |
| R2, F2 | 22 | 8 | 9.1 [2.4, 24.8] | 15.2 [5.6, 23.8] | 30.5 [16.2, 60.4] | 2.8 [-1.7, 18.8] |
| R0, S | 78 | 16 | 19.4 [11.7, 28.0] | 26.0 [17.8, 37.1] | 65.6 [33.3, 84.6] | -5.3 [-17.5, 9.6] |
| R0, L | 78 | 16 | 10.3 [6.0, 14.7] | 15.7 [11.4, 20.8] | 39.8 [25.1, 48.2] | -2.0 [-2.7, -0.1] |


## Line `kcal_primary`: kcal, objects without mass_suspect (primary line); objects with a leave-one-out row only

Measure kcal_e0:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 87 | 20 | 20.0 [16.1, 34.5] | 28.6 [20.9, 39.4] | 65.1 [42.8, 80.9] | -12.2 [-23.3, 1.6] |
| all, L | 87 | 20 | 11.6 [6.8, 22.6] | 19.2 [14.0, 26.1] | 48.8 [30.7, 58.2] | -1.9 [-9.3, 1.2] |
| all, F2 | 87 | 20 | 19.9 [15.9, 34.5] | 27.6 [19.5, 38.9] | 65.1 [42.8, 80.9] | -8.3 [-22.8, 1.9] |
| R2, S | 15 | 5 | 6.8 [1.7, 18.1] | 16.6 [4.9, 26.4] | 23.2 [6.8, 111.5] | 0.8 [-18.1, 5.5] |
| R2, L | 15 | 5 | 3.6 [1.8, 11.1] | 10.4 [1.9, 18.0] | 25.7 [3.4, 61.2] | 1.8 [0.0, 6.5] |
| R2, F2 | 15 | 5 | 5.2 [2.4, 10.0] | 10.9 [2.8, 17.9] | 22.2 [3.0, 64.5] | 2.7 [-5.8, 8.2] |
| R0, S | 72 | 16 | 24.2 [17.9, 42.2] | 31.1 [21.8, 43.4] | 65.4 [42.8, 80.9] | -15.9 [-30.3, 2.2] |
| R0, L | 72 | 16 | 13.0 [10.7, 25.6] | 21.0 [15.3, 29.2] | 49.6 [29.8, 59.0] | -3.7 [-12.5, 0.6] |

Measure kcal_e1:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 87 | 20 | 20.0 [16.1, 34.5] | 28.7 [21.0, 39.4] | 65.1 [42.8, 80.9] | -12.2 [-23.3, 1.6] |
| all, L | 87 | 20 | 11.6 [6.8, 22.6] | 19.3 [14.1, 26.1] | 48.8 [30.7, 58.2] | -1.9 [-9.3, 1.2] |
| all, F2 | 87 | 20 | 19.9 [15.9, 34.5] | 27.7 [19.7, 38.9] | 65.1 [42.8, 80.9] | -8.3 [-22.8, 1.9] |
| R2, S | 15 | 5 | 6.8 [1.7, 18.1] | 17.5 [4.9, 28.1] | 23.2 [6.8, 123.5] | 0.8 [-18.1, 5.5] |
| R2, L | 15 | 5 | 3.6 [1.8, 11.1] | 11.1 [1.9, 19.6] | 25.7 [3.4, 70.2] | 1.8 [0.0, 6.5] |
| R2, F2 | 15 | 5 | 5.2 [2.4, 10.0] | 11.6 [2.8, 19.2] | 22.2 [3.0, 73.8] | 2.7 [-5.8, 8.2] |
| R0, S | 72 | 16 | 24.2 [17.9, 42.2] | 31.1 [21.8, 43.4] | 65.4 [42.8, 80.9] | -15.9 [-30.3, 2.2] |
| R0, L | 72 | 16 | 13.0 [10.7, 25.6] | 21.0 [15.3, 29.2] | 49.6 [29.8, 59.0] | -3.7 [-12.5, 0.6] |


## Line `kcal_all`: kcal, all weighed objects (second line); objects with a leave-one-out row only

Measure kcal_e0:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 98 | 23 | 19.9 [15.9, 34.4] | 27.8 [20.9, 37.3] | 64.0 [44.2, 80.9] | -9.7 [-21.2, 0.9] |
| all, L | 98 | 23 | 11.6 [8.0, 24.8] | 20.0 [15.0, 26.5] | 50.2 [32.9, 58.4] | -1.4 [-6.2, 1.3] |
| all, F2 | 98 | 23 | 21.2 [15.9, 34.5] | 27.3 [20.0, 37.2] | 64.0 [43.9, 80.8] | -5.5 [-18.3, 2.0] |
| R2, S | 22 | 8 | 6.5 [2.8, 20.0] | 16.4 [5.1, 24.6] | 27.2 [11.3, 57.8] | -1.4 [-20.0, 5.3] |
| R2, L | 22 | 8 | 5.2 [1.8, 29.4] | 13.4 [3.2, 21.7] | 31.8 [6.4, 35.0] | 1.1 [0.0, 16.4] |
| R2, F2 | 22 | 8 | 5.8 [2.4, 25.5] | 13.9 [5.1, 22.1] | 34.9 [8.8, 43.9] | 2.2 [-4.2, 14.8] |
| R0, S | 76 | 16 | 24.2 [17.9, 42.2] | 31.2 [22.5, 42.7] | 65.2 [45.3, 80.9] | -14.5 [-25.0, 2.8] |
| R0, L | 76 | 16 | 13.6 [10.7, 25.6] | 21.9 [16.1, 29.8] | 54.4 [36.8, 60.7] | -3.6 [-11.9, 1.2] |

Measure kcal_e1:

| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all, S | 98 | 23 | 19.9 [15.9, 34.4] | 28.0 [21.1, 37.3] | 64.0 [44.2, 80.9] | -9.7 [-21.2, 0.9] |
| all, L | 98 | 23 | 11.6 [8.0, 24.8] | 20.1 [15.1, 26.5] | 50.2 [32.9, 58.4] | -1.4 [-6.2, 1.3] |
| all, F2 | 98 | 23 | 21.2 [15.9, 34.5] | 27.4 [20.2, 37.2] | 64.0 [43.9, 80.8] | -5.5 [-18.3, 2.0] |
| R2, S | 22 | 8 | 6.5 [2.8, 20.0] | 17.0 [5.1, 25.4] | 27.2 [11.3, 57.8] | -1.4 [-20.0, 5.3] |
| R2, L | 22 | 8 | 5.2 [1.8, 29.4] | 13.8 [3.2, 22.0] | 31.8 [6.4, 35.0] | 1.1 [0.0, 16.4] |
| R2, F2 | 22 | 8 | 5.8 [2.4, 25.5] | 14.3 [5.1, 22.5] | 34.9 [8.8, 43.9] | 2.2 [-4.2, 14.8] |
| R0, S | 76 | 16 | 24.2 [17.9, 42.2] | 31.2 [22.5, 42.7] | 65.2 [45.3, 80.9] | -14.5 [-25.0, 2.8] |
| R0, L | 76 | 16 | 13.6 [10.7, 25.6] | 21.9 [16.1, 29.8] | 54.4 [36.8, 60.7] | -3.6 [-11.9, 1.2] |

## Paired differences (A minus B; per-object APE; negative favours A) and the words of the rule of 0.6

| line | measure | stratum | A minus B | n | n fam | median APE A | median APE B | difference of medians [CI] | median of differences [CI] | word | literal A5 word |
|---|---|---|---|---|---|---|---|---|---|---|---|
| mass_primary | mass | all | L - S | 96 | 23 | 9.6 | 17.7 | -8.13 [-16.51, -2.48] | -7.16 [-14.09, -2.81] | BETTER | BETTER |
| mass_primary | mass | all | L - F2 | 96 | 23 | 9.6 | 17.5 | -7.97 [-16.49, -2.47] | -5.75 [-10.84, -1.22] | BETTER | BETTER |
| mass_primary | mass | R2 | L - S | 21 | 8 | 6.4 | 12.3 | -5.91 [-15.20, 6.61] | -1.79 [-9.90, 1.10] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_primary | mass | R2 | L - F2 | 21 | 8 | 6.4 | 8.2 | -1.80 [-6.76, 1.80] | 0.06 [-3.62, 0.57] | DISAGREE | NO RESOLVABLE DIFFERENCE |
| mass_primary | mass | R0 | L - S | 75 | 16 | 10.1 | 19.0 | -8.87 [-17.51, -2.76] | -8.26 [-16.39, -4.59] | BETTER | BETTER |
| mass_all | mass | all | L - S | 100 | 23 | 10.0 | 17.8 | -7.87 [-16.14, -2.62] | -7.16 [-13.86, -2.87] | BETTER | BETTER |
| mass_all | mass | all | L - F2 | 100 | 23 | 10.0 | 17.7 | -7.77 [-16.00, -2.56] | -5.64 [-10.11, -1.22] | BETTER | BETTER |
| mass_all | mass | R2 | L - S | 22 | 8 | 6.4 | 12.8 | -6.36 [-15.52, 6.47] | -2.51 [-9.52, 1.00] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_all | mass | R2 | L - F2 | 22 | 8 | 6.4 | 9.1 | -2.64 [-5.15, 1.65] | -0.15 [-3.62, 0.57] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| mass_all | mass | R0 | L - S | 78 | 16 | 10.3 | 19.4 | -9.09 [-17.34, -2.88] | -8.16 [-15.08, -3.86] | BETTER | BETTER |
| kcal_primary | kcal_e0 | all | L - S | 87 | 20 | 11.6 | 20.0 | -8.43 [-20.72, -3.86] | -5.54 [-14.94, -0.52] | BETTER | BETTER |
| kcal_primary | kcal_e0 | all | L - F2 | 87 | 20 | 11.6 | 19.9 | -8.38 [-20.81, -3.40] | -3.79 [-14.09, 0.06] | BETTER | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e1 | all | L - S | 87 | 20 | 11.6 | 20.0 | -8.43 [-20.72, -3.86] | -5.54 [-14.94, -0.52] | BETTER | BETTER |
| kcal_primary | kcal_e1 | all | L - F2 | 87 | 20 | 11.6 | 19.9 | -8.38 [-20.81, -3.40] | -3.79 [-14.09, 0.06] | BETTER | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e0 | R2 | L - S | 15 | 5 | 3.6 | 6.8 | -3.12 [-14.04, 0.55] | -3.71 [-13.62, 0.80] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e0 | R2 | L - F2 | 15 | 5 | 3.6 | 5.2 | -1.52 [-3.81, 1.82] | -0.32 [-3.62, 0.23] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e1 | R2 | L - S | 15 | 5 | 3.6 | 6.8 | -3.12 [-14.04, 0.55] | -3.71 [-13.62, 0.80] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e1 | R2 | L - F2 | 15 | 5 | 3.6 | 5.2 | -1.52 [-3.81, 1.82] | -0.32 [-3.62, 0.23] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e0 | R0 | L - S | 72 | 16 | 13.0 | 24.2 | -11.25 [-22.96, -1.82] | -6.53 [-17.23, 0.61] | BETTER | NO RESOLVABLE DIFFERENCE |
| kcal_primary | kcal_e1 | R0 | L - S | 72 | 16 | 13.0 | 24.2 | -11.25 [-22.96, -1.82] | -6.53 [-17.23, 0.61] | BETTER | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e0 | all | L - S | 98 | 23 | 11.6 | 19.9 | -8.27 [-17.78, 0.11] | -4.78 [-11.44, -0.02] | NO RESOLVABLE DIFFERENCE | BETTER |
| kcal_all | kcal_e0 | all | L - F2 | 98 | 23 | 11.6 | 21.2 | -9.60 [-18.40, -1.28] | -2.18 [-9.85, 0.19] | BETTER | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e1 | all | L - S | 98 | 23 | 11.6 | 19.9 | -8.27 [-17.78, 0.11] | -4.78 [-11.44, -0.02] | NO RESOLVABLE DIFFERENCE | BETTER |
| kcal_all | kcal_e1 | all | L - F2 | 98 | 23 | 11.6 | 21.2 | -9.60 [-18.40, -1.28] | -2.18 [-9.85, 0.19] | BETTER | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e0 | R2 | L - S | 22 | 8 | 5.2 | 6.5 | -1.20 [-9.88, 18.05] | -1.34 [-5.42, 6.09] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e0 | R2 | L - F2 | 22 | 8 | 5.2 | 5.8 | -0.54 [-3.62, 5.56] | 0.00 [-3.62, 1.21] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e1 | R2 | L - S | 22 | 8 | 5.2 | 6.5 | -1.20 [-9.88, 18.05] | -1.34 [-5.42, 6.09] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e1 | R2 | L - F2 | 22 | 8 | 5.2 | 5.8 | -0.54 [-3.62, 5.56] | 0.00 [-3.62, 1.21] | NO RESOLVABLE DIFFERENCE | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e0 | R0 | L - S | 76 | 16 | 13.6 | 24.2 | -10.62 [-21.95, -0.65] | -5.94 [-15.88, 1.29] | BETTER | NO RESOLVABLE DIFFERENCE |
| kcal_all | kcal_e1 | R0 | L - S | 76 | 16 | 13.6 | 24.2 | -10.62 [-21.95, -0.65] | -5.94 [-15.88, 1.29] | BETTER | NO RESOLVABLE DIFFERENCE |

## Coverage of the 80 % ranges at true volume (the half-width of the function's own density source; L: source row of version 2's half-widths)

| line | quantity | stratum | function | source | n | n fam | covered | share [CI] |
|---|---|---|---|---|---|---|---|---|
| mass_primary | mass | all | L | row | 96 | 23 | 65 | 67.7 % [54.9, 80.7] |
| mass_primary | mass | all | F2 | row+shipped rule | 96 | 23 | 66 | 68.8 % [53.9, 80.5] |
| mass_primary | mass | R2 | L | row | 21 | 8 | 13 | 61.9 % [37.5, 88.2] |
| mass_primary | mass | R2 | F2 | row | 21 | 8 | 13 | 61.9 % [37.5, 88.2] |
| mass_primary | mass | R0 | L | row | 75 | 16 | 52 | 69.3 % [54.7, 83.8] |
| mass_primary | mass | R0 | F2 | shipped rule | 75 | 16 | 53 | 70.7 % [52.1, 85.1] |
| mass_all | mass | all | L | row | 100 | 23 | 66 | 66.0 % [53.8, 78.8] |
| mass_all | mass | all | F2 | row+shipped rule | 100 | 23 | 67 | 67.0 % [53.1, 78.2] |
| mass_all | mass | R2 | L | row | 22 | 8 | 13 | 59.1 % [35.7, 88.0] |
| mass_all | mass | R2 | F2 | row | 22 | 8 | 13 | 59.1 % [35.7, 88.0] |
| mass_all | mass | R0 | L | row | 78 | 16 | 53 | 67.9 % [53.9, 81.4] |
| mass_all | mass | R0 | F2 | shipped rule | 78 | 16 | 54 | 69.2 % [51.5, 82.9] |
| kcal_primary | kcal_e0 | all | L | row | 87 | 20 | 62 | 71.3 % [55.4, 82.6] |
| kcal_primary | kcal_e0 | all | F2 | row+shipped rule | 87 | 20 | 62 | 71.3 % [50.7, 85.8] |
| kcal_primary | kcal_e1 | all | L | row | 87 | 20 | 64 | 73.6 % [58.3, 84.9] |
| kcal_primary | kcal_e1 | all | F2 | row+shipped rule | 87 | 20 | 62 | 71.3 % [50.7, 85.8] |
| kcal_primary | kcal_e0 | R2 | L | row | 15 | 5 | 13 | 86.7 % [63.6, 100.0] |
| kcal_primary | kcal_e0 | R2 | F2 | row | 15 | 5 | 14 | 93.3 % [86.4, 100.0] |
| kcal_primary | kcal_e1 | R2 | L | row | 15 | 5 | 14 | 93.3 % [86.4, 100.0] |
| kcal_primary | kcal_e1 | R2 | F2 | row | 15 | 5 | 14 | 93.3 % [86.4, 100.0] |
| kcal_primary | kcal_e0 | R0 | L | row | 72 | 16 | 49 | 68.1 % [50.0, 81.0] |
| kcal_primary | kcal_e0 | R0 | F2 | shipped rule | 72 | 16 | 48 | 66.7 % [42.5, 84.1] |
| kcal_primary | kcal_e1 | R0 | L | row | 72 | 16 | 50 | 69.4 % [51.6, 82.3] |
| kcal_primary | kcal_e1 | R0 | F2 | shipped rule | 72 | 16 | 48 | 66.7 % [42.5, 84.1] |
| kcal_all | kcal_e0 | all | L | row | 98 | 23 | 67 | 68.4 % [51.9, 80.4] |
| kcal_all | kcal_e0 | all | F2 | row+shipped rule | 98 | 23 | 68 | 69.4 % [50.5, 82.8] |
| kcal_all | kcal_e1 | all | L | row | 98 | 23 | 71 | 72.4 % [58.2, 83.2] |
| kcal_all | kcal_e1 | all | F2 | row+shipped rule | 98 | 23 | 68 | 69.4 % [50.5, 82.8] |
| kcal_all | kcal_e0 | R2 | L | row | 22 | 8 | 17 | 77.3 % [47.1, 100.0] |
| kcal_all | kcal_e0 | R2 | F2 | row | 22 | 8 | 18 | 81.8 % [59.1, 100.0] |
| kcal_all | kcal_e1 | R2 | L | row | 22 | 8 | 19 | 86.4 % [68.2, 100.0] |
| kcal_all | kcal_e1 | R2 | F2 | row | 22 | 8 | 18 | 81.8 % [59.1, 100.0] |
| kcal_all | kcal_e0 | R0 | L | row | 76 | 16 | 50 | 65.8 % [47.5, 79.1] |
| kcal_all | kcal_e0 | R0 | F2 | shipped rule | 76 | 16 | 50 | 65.8 % [43.3, 82.2] |
| kcal_all | kcal_e1 | R0 | L | row | 76 | 16 | 52 | 68.4 % [51.6, 80.9] |
| kcal_all | kcal_e1 | R0 | F2 | shipped rule | 76 | 16 | 50 | 65.8 % [43.3, 82.2] |

## By shipped kind (primary lines, all objects with a leave-one-out row)

| line, kind, function, measure | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| mass_primary, pieces, S, mass | 60 | 15 | 17.7 [10.6, 25.0] | 22.6 [14.3, 31.6] | 56.9 [24.7, 65.5] | -5.3 [-18.1, 10.6] |
| mass_primary, pieces, L, mass | 60 | 15 | 7.7 [5.2, 12.3] | 12.9 [8.6, 17.4] | 34.6 [18.8, 48.2] | -2.0 [-2.3, 1.4] |
| mass_primary, pieces, F2, mass | 60 | 15 | 18.1 [10.6, 26.2] | 22.6 [14.5, 31.4] | 60.4 [25.8, 65.5] | -2.7 [-15.9, 11.4] |
| mass_primary, pile, S, mass | 9 | 3 (not assessed (fewer than 5 families)) | 34.4 [18.1, 82.8] | 50.9 [18.1, 82.1] | 87.4 [20.0, 87.6] | -34.4 [-82.8, -18.1] |
| mass_primary, pile, L, mass | 9 | 3 (not assessed (fewer than 5 families)) | 29.8 [3.2, 40.8] | 31.7 [3.2, 45.6] | 52.1 [6.4, 80.4] | -6.4 [-26.5, -3.2] |
| mass_primary, pile, F2, mass | 9 | 3 (not assessed (fewer than 5 families)) | 34.4 [7.9, 82.8] | 48.6 [7.9, 82.1] | 87.4 [10.0, 87.6] | -34.4 [-82.8, -7.9] |
| mass_primary, single, S, mass | 7 | 3 (not assessed (fewer than 5 families)) | 2.2 [1.4, 6.1] | 3.1 [1.8, 6.1] | 6.0 [2.2, 6.8] | 0.8 [-2.2, 6.1] |
| mass_primary, single, L, mass | 7 | 3 (not assessed (fewer than 5 families)) | 1.8 [0.4, 2.2] | 1.5 [0.4, 2.0] | 2.9 [0.4, 3.4] | 0.2 [-0.8, 0.9] |
| mass_primary, single, F2, mass | 7 | 3 (not assessed (fewer than 5 families)) | 1.8 [0.1, 2.4] | 1.7 [0.1, 2.4] | 2.8 [0.1, 3.0] | 0.0 [-0.9, 2.4] |
| mass_primary, solid, S, mass | 20 | 2 (not assessed (fewer than 5 families)) | 16.9 [14.6, 62.6] | 22.7 [18.3, 62.6] | 44.1 [25.4, 85.8] | 2.7 [1.9, 62.6] |
| mass_primary, solid, L, mass | 20 | 2 (not assessed (fewer than 5 families)) | 14.0 [13.0, 28.7] | 16.5 [15.1, 28.7] | 30.9 [28.8, 43.9] | 2.5 [2.5, 15.1] |
| mass_primary, solid, F2, mass | 20 | 2 (not assessed (fewer than 5 families)) | 17.5 [16.5, 62.6] | 20.9 [16.2, 62.6] | 40.3 [25.7, 85.8] | 4.0 [1.9, 62.6] |
| kcal_primary, pieces, S, kcal_e0 | 52 | 13 | 25.2 [17.5, 39.7] | 29.1 [20.2, 38.8] | 60.4 [35.4, 65.5] | -16.0 [-31.3, 6.2] |
| kcal_primary, pieces, L, kcal_e0 | 52 | 13 | 13.0 [9.6, 25.1] | 20.7 [13.9, 29.6] | 51.1 [28.6, 58.7] | -4.1 [-16.6, 1.4] |
| kcal_primary, pieces, F2, kcal_e0 | 52 | 13 | 25.7 [17.5, 39.7] | 29.1 [20.3, 38.8] | 60.4 [35.4, 65.5] | -15.1 [-31.3, 10.5] |
| kcal_primary, pieces, S, kcal_e1 | 52 | 13 | 25.2 [17.5, 39.7] | 29.1 [20.2, 38.8] | 60.4 [35.4, 65.5] | -16.0 [-31.3, 6.2] |
| kcal_primary, pieces, L, kcal_e1 | 52 | 13 | 13.0 [9.6, 25.1] | 20.7 [13.9, 29.6] | 51.1 [28.6, 58.7] | -4.1 [-16.6, 1.4] |
| kcal_primary, pieces, F2, kcal_e1 | 52 | 13 | 25.7 [17.5, 39.7] | 29.1 [20.3, 38.8] | 60.4 [35.4, 65.5] | -15.1 [-31.3, 10.5] |
| kcal_primary, pile, S, kcal_e0 | 9 | 3 (not assessed (fewer than 5 families)) | 42.8 [18.1, 84.1] | 53.5 [18.1, 83.3] | 87.4 [20.0, 87.6] | -34.5 [-84.1, -18.1] |
| kcal_primary, pile, L, kcal_e0 | 9 | 3 (not assessed (fewer than 5 families)) | 28.9 [3.2, 34.5] | 31.7 [3.2, 54.1] | 56.8 [6.4, 103.7] | -6.4 [-28.9, -3.2] |
| kcal_primary, pile, F2, kcal_e0 | 9 | 3 (not assessed (fewer than 5 families)) | 42.8 [7.9, 84.1] | 51.2 [7.9, 83.3] | 87.4 [10.0, 87.6] | -34.5 [-84.1, -7.9] |
| kcal_primary, pile, S, kcal_e1 | 9 | 3 (not assessed (fewer than 5 families)) | 42.8 [18.1, 84.1] | 53.5 [18.1, 83.3] | 87.4 [20.0, 87.6] | -34.5 [-84.1, -18.1] |
| kcal_primary, pile, L, kcal_e1 | 9 | 3 (not assessed (fewer than 5 families)) | 28.9 [3.2, 34.5] | 31.7 [3.2, 54.1] | 56.8 [6.4, 103.7] | -6.4 [-28.9, -3.2] |
| kcal_primary, pile, F2, kcal_e1 | 9 | 3 (not assessed (fewer than 5 families)) | 42.8 [7.9, 84.1] | 51.2 [7.9, 83.3] | 87.4 [10.0, 87.6] | -34.5 [-84.1, -7.9] |
| kcal_primary, single, S, kcal_e0 | 6 | 2 (not assessed (fewer than 5 families)) | 2.6 [1.4, 6.1] | 3.2 [1.8, 6.1] | 6.1 [3.5, 6.8] | 2.1 [-0.2, 6.1] |
| kcal_primary, single, L, kcal_e0 | 6 | 2 (not assessed (fewer than 5 families)) | 1.8 [0.9, 2.2] | 1.7 [0.9, 2.0] | 3.0 [1.8, 3.4] | 0.2 [-0.8, 0.9] |
| kcal_primary, single, F2, kcal_e0 | 6 | 2 (not assessed (fewer than 5 families)) | 2.1 [2.1, 2.4] | 2.0 [1.7, 2.4] | 2.8 [2.7, 3.0] | 0.9 [-0.9, 2.4] |
| kcal_primary, single, S, kcal_e1 | 6 | 2 (not assessed (fewer than 5 families)) | 2.6 [1.4, 6.1] | 3.2 [1.8, 6.1] | 6.1 [3.5, 6.8] | 2.1 [-0.2, 6.1] |
| kcal_primary, single, L, kcal_e1 | 6 | 2 (not assessed (fewer than 5 families)) | 1.8 [0.9, 2.2] | 1.7 [0.9, 2.0] | 3.0 [1.8, 3.4] | 0.2 [-0.8, 0.9] |
| kcal_primary, single, F2, kcal_e1 | 6 | 2 (not assessed (fewer than 5 families)) | 2.1 [2.1, 2.4] | 2.0 [1.7, 2.4] | 2.8 [2.7, 3.0] | 0.9 [-0.9, 2.4] |
| kcal_primary, solid, S, kcal_e0 | 20 | 2 (not assessed (fewer than 5 families)) | 15.4 [13.5, 68.1] | 23.7 [18.7, 68.1] | 58.0 [24.4, 80.8] | 1.9 [1.3, 68.1] |
| kcal_primary, solid, L, kcal_e0 | 20 | 2 (not assessed (fewer than 5 families)) | 11.3 [11.3, 21.8] | 15.1 [14.3, 21.8] | 30.5 [27.4, 39.9] | 2.5 [2.5, 18.1] |
| kcal_primary, solid, F2, kcal_e0 | 20 | 2 (not assessed (fewer than 5 families)) | 15.4 [12.9, 68.1] | 20.7 [15.4, 68.1] | 56.9 [24.4, 80.8] | 3.3 [1.9, 68.1] |
| kcal_primary, solid, S, kcal_e1 | 20 | 2 (not assessed (fewer than 5 families)) | 15.4 [13.5, 68.1] | 24.3 [19.5, 68.1] | 58.0 [24.4, 80.8] | 1.9 [1.3, 68.1] |
| kcal_primary, solid, L, kcal_e1 | 20 | 2 (not assessed (fewer than 5 families)) | 11.3 [11.3, 21.8] | 15.6 [14.9, 21.8] | 30.5 [27.4, 39.9] | 2.5 [2.5, 18.1] |
| kcal_primary, solid, F2, kcal_e1 | 20 | 2 (not assessed (fewer than 5 families)) | 15.4 [12.9, 68.1] | 21.2 [16.0, 68.1] | 57.9 [24.4, 80.8] | 3.3 [1.9, 68.1] |

## Per category (Q2x objects: mass-ok with a leave-one-out row; the density each function used, bias in percent)

| category | family | status | n all | n mass-ok | n Q2x | n no row | d true | d S | d L | d F2 | bias S % | bias L % | bias F2 % | median APE S | L | F2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Avocado | Avocado | R2 | 4 | 4 | 4 | 0 | 0.997 | 1.000 | 0.994 | 0.992 | 0.3 | -0.2 | -0.4 | 1.4 | 2.2 | 2.1 |
| Bell Pepper | Bell Pepper | R2 | 2 | 2 | 2 | 0 | 0.561 | 0.630 | 0.758 | 0.813 | 12.2 | 35.0 | 44.8 | 12.8 | 36.1 | 45.6 |
| Biscuits | Biscuits | R0 | 7 | 7 | 7 | 0 | 0.448 | 0.400 | 0.446 | 0.400 | -10.8 | -0.5 | -10.8 | 9.3 | 9.3 | 9.3 |
| Brownies | Brownies | R0 | 3 | 3 | 3 | 0 | 0.929 | 0.740 | 0.902 | 0.740 | -20.4 | -2.9 | -20.4 | 19.9 | 5.0 | 19.9 |
| Burrito | Burrito | R0 | 3 | 3 | 3 | 0 | 0.887 | 0.800 | 0.875 | 0.800 | -9.8 | -1.3 | -9.8 | 10.2 | 5.5 | 10.2 |
| Cabbage | Cabbage | R2 | 1 | 1 | 1 | 0 | 0.538 | 0.634 | 0.640 | 0.639 | 17.8 | 18.9 | 18.8 | 17.8 | 18.9 | 18.8 |
| Cereal bars | Cereal bars+Nutrition bars | R0 | 3 | 3 | 3 | 0 | 0.625 | 0.516 | 0.610 | 0.516 | -17.5 | -2.4 | -17.5 | 32.3 | 29.8 | 32.3 |
| Chicken_Nugget | Chicken_Nugget+Chicken_breast+Chicken_tender+Chicken_thighs+Chicken_wings | R0 | 7 | 7 | 7 | 0 | 0.732 | 0.739 | 0.732 | 0.739 | 1.0 | 0.0 | 1.0 | 12.0 | 14.7 | 12.0 |
| Chicken_breast | Chicken_Nugget+Chicken_breast+Chicken_tender+Chicken_thighs+Chicken_wings | R2 | 1 | 1 | 1 | 0 | 0.472 | 0.913 | 0.685 | 0.701 | 93.4 | 45.0 | 48.4 | 93.4 | 45.0 | 48.4 |
| Chicken_tender | Chicken_Nugget+Chicken_breast+Chicken_tender+Chicken_thighs+Chicken_wings | R0 | 5 | 5 | 5 | 0 | 0.882 | 0.739 | 0.872 | 0.739 | -16.2 | -1.2 | -16.2 | 17.9 | 10.9 | 17.9 |
| Chicken_thighs | Chicken_Nugget+Chicken_breast+Chicken_tender+Chicken_thighs+Chicken_wings | R2 | 3 | 2 | 2 | 0 | 0.823 | 0.913 | 0.864 | 0.880 | 11.0 | 5.1 | 7.0 | 11.0 | 5.1 | 7.0 |
| Chicken_wings | Chicken_Nugget+Chicken_breast+Chicken_tender+Chicken_thighs+Chicken_wings | R2 | 3 | 3 | 3 | 0 | 0.775 | 0.739 | 0.809 | 0.823 | -4.5 | 4.4 | 6.3 | 13.3 | 22.3 | 17.1 |
| Chocolate | Chocolate | R0 | 2 | 2 | 2 | 0 | 0.703 | 1.131 | 0.783 | 1.131 | 61.0 | 11.5 | 61.0 | 62.6 | 28.7 | 62.6 |
| Cucumber | Cucumber | R2 | 1 | 1 | 1 | 0 | 1.022 | 1.000 | 1.026 | 1.022 | -2.2 | 0.4 | -0.1 | 2.2 | 0.4 | 0.1 |
| Edamame | Edamame | R2 | 2 | 2 | 2 | 0 | 0.826 | 0.676 | 0.799 | 0.760 | -18.1 | -3.2 | -7.9 | 18.1 | 3.2 | 7.9 |
| Frankfurter_Sandwich | Frankfurter_Sandwich | R0 | 4 | 2 | 2 | 0 | 0.555 | 0.500 | 0.542 | 0.500 | -9.9 | -2.3 | -9.9 | 9.9 | 2.3 | 9.9 |
| French_Fry | French_Fry | R0 | 1 | 0 | 0 | 1 |  |  |  |  |  |  |  |  |  |  |
| French_toast | French_toast | R0 | 4 | 4 | 4 | 0 | 0.452 | 0.433 | 0.450 | 0.433 | -4.2 | -0.4 | -4.2 | 14.2 | 14.6 | 14.2 |
| Fried mushrooms | Fried mushrooms | R0 | 4 | 4 | 4 | 0 | 0.833 | 0.296 | 0.757 | 0.296 | -64.5 | -9.1 | -64.5 | 64.5 | 9.4 | 64.5 |
| Green_Bean | Green_Bean | R2 | 3 | 3 | 3 | 0 | 0.920 | 0.528 | 0.932 | 0.900 | -42.6 | 1.2 | -2.3 | 42.2 | 27.1 | 25.8 |
| Gyoza | Gyoza | R0 | 4 | 3 | 3 | 0 | 0.698 | 0.800 | 0.711 | 0.800 | 14.6 | 1.8 | 14.6 | 11.4 | 5.2 | 11.4 |
| Nutrition bars | Cereal bars+Nutrition bars | R0 | 1 | 1 | 0 | 1 |  |  |  |  |  |  |  |  |  |  |
| Peach | Peach | R2 | 2 | 2 | 2 | 0 | 0.942 | 1.000 | 0.951 | 0.965 | 6.1 | 0.9 | 2.4 | 6.1 | 0.9 | 2.4 |
| Peanut butter and jelly sandwiches | Peanut butter and jelly sandwiches+Sandwich | R0 | 5 | 5 | 5 | 0 | 0.368 | 0.500 | 0.376 | 0.500 | 35.9 | 2.1 | 35.9 | 32.6 | 5.0 | 32.6 |
| Quesadilla | Quesadilla | R0 | 5 | 5 | 5 | 0 | 0.805 | 0.600 | 0.789 | 0.600 | -25.5 | -2.0 | -25.5 | 23.5 | 3.2 | 23.5 |
| Quickbread | Quickbread | R0 | 4 | 4 | 4 | 0 | 0.532 | 0.610 | 0.538 | 0.610 | 14.7 | 1.2 | 14.7 | 11.2 | 6.6 | 11.2 |
| Sandwich | Peanut butter and jelly sandwiches+Sandwich | R0 | 4 | 4 | 4 | 0 | 0.404 | 0.500 | 0.412 | 0.500 | 23.7 | 1.9 | 23.7 | 39.6 | 42.5 | 39.6 |
| Sushi | Sushi | R0 | 6 | 6 | 6 | 0 | 0.870 | 0.950 | 0.874 | 0.950 | 9.2 | 0.5 | 9.2 | 8.0 | 3.7 | 8.0 |
| Taco | Taco | R0 | 4 | 4 | 4 | 0 | 0.741 | 0.800 | 0.746 | 0.800 | 8.0 | 0.7 | 8.0 | 12.3 | 17.5 | 12.3 |
| Tortilla_Chips | Tortilla_Chips | R0 | 4 | 4 | 4 | 0 | 0.645 | 0.110 | 0.543 | 0.110 | -83.0 | -15.9 | -83.0 | 82.8 | 40.8 | 82.8 |

## Objects without a leave-one-out row (priced by S; not in any Q2x cell)

| id | category | status | mass-ok | reason | mass g | mass S | APE S % |
|---|---|---|---|---|---|---|---|
| metafood3d_French_Fry_new_waffle_fry_1 | French_Fry | R0 | 0 | single-object category | 10.0 | 5.8 | 42.5 |
| metafood3d_Nutrition bars_new_nutrition_bar_1 | Nutrition bars | R0 | 1 | single-object category | 69.0 | 66.3 | 3.9 |
