# Held-out scoring of track PAR/kcal (docs/KCAL_STAGE.md section 4.4)

APE = 100 |predicted / true - 1| in percent; signed = 100 (predicted / true - 1).  Intervals: 95 % percentile bootstrap over whole families (families by SPLIT_v2.json), 10000 resamples, numpy.random.default_rng(20261205), a fresh generator per cell.  A cell with fewer than 5 families is printed with its numbers and marked as not assessed (no word).  Primary lines leave out mass_suspect objects; the second line holds them.  kcal truth = the sheet kcal, the dataset's own FNDDS code times the weight: every kcal figure is agreement with that table.

## Primary endpoints (named in the freeze text, 4.4)

| endpoint | what | value | n | n fam |
|---|---|---|---|---|
| P1 | H1: median APE of the mass at true volume, G1+G2, primary line (no mass_suspect object) | 8.4 [5.5, 16.8] | 31 | 12 |
| P2 (ip) | H3: median APE of kcal E0 with arm C1 at T0, ground-truth masks, G1+G2, primary line, each sensor | 16.9 [4.1, 24.0] | 31 | 12 |
| P2 (v3b) | H3: median APE of kcal E0 with arm C1 at T0, ground-truth masks, G1+G2, primary line, each sensor | 14.2 [8.0, 33.5] | 31 | 12 |
| P3 | H4: coverage of the 80 % mass range at true volume, G1+G2, primary line | 77.4 % [61.1, 92.9] (24 of 31; h 0.260) | 31 | 12 |

P1 near the development figure of 10.6 with a wide interval; P3 between 65 and 90 % (planner's expectation, freeze text 4.4, for the record)

Reference from development, next to P1: NEW FOOD, S, 10.6 [7.5, 13.9] (stage K1, 166 primary objects, 36 families).

## H1 New food at true volume (truth only)

### G1: mass by the function at true volume and true name

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 18 | 7 | 7.4 [1.7, 19.1] | 10.0 [5.2, 17.1] | 27.4 [10.2, 32.9] | -2.1 [-10.5, 1.4] |
| all objects (with suspect) | 27 | 10 | 8.4 [2.9, 32.4] | 14.5 [8.0, 22.2] | 35.0 [16.2, 38.7] | -7.4 [-22.2, 0.5] |
| shipped kind pieces | 3 | 2 (not assessed (fewer than 5 families)) | 32.4 [25.8, 32.9] | 28.1 [25.8, 32.9] | 32.8 [32.4, 32.9] | -19.1 [-25.8, 32.9] |
| shipped kind pieces (with suspect) | 12 | 5 | 32.7 [10.5, 35.0] | 24.7 [14.7, 33.2] | 36.9 [32.4, 40.9] | -25.8 [-35.0, 6.3] |
| shipped kind single | 12 | 4 (not assessed (fewer than 5 families)) | 4.2 [1.4, 7.9] | 4.8 [2.1, 7.6] | 10.1 [5.1, 10.4] | -0.9 [-7.9, 1.4] |
| shipped kind solid | 3 | 1 (not assessed (fewer than 5 families)) | 10.5 [10.5, 10.5] | 12.6 [12.6, 12.6] | 22.3 [22.3, 22.3] | -10.5 [-10.5, -10.5] |

### G1: kcal per 100 g, shipped lookup E0

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 18 | 7 | 8.4 [0.0, 10.0] | 8.1 [2.5, 15.9] | 16.9 [8.4, 33.0] | 0.0 [-10.0, 8.4] |
| all objects (with suspect) | 27 | 10 | 8.4 [0.0, 10.0] | 8.8 [3.8, 14.8] | 19.4 [9.3, 33.0] | 0.0 [-10.0, 6.5] |
| shipped kind pieces | 3 | 2 (not assessed (fewer than 5 families)) | 33.0 [0.0, 33.0] | 22.0 [0.0, 33.0] | 33.0 [0.0, 33.0] | -33.0 [-33.0, 0.0] |
| shipped kind pieces (with suspect) | 12 | 5 | 12.7 [0.0, 33.0] | 13.3 [3.2, 24.0] | 31.7 [10.0, 33.0] | -7.7 [-33.0, 0.0] |
| shipped kind single | 12 | 4 (not assessed (fewer than 5 families)) | 4.2 [0.0, 10.0] | 4.6 [0.0, 9.2] | 10.0 [0.0, 10.0] | 0.0 [-10.0, 8.4] |
| shipped kind solid | 3 | 1 (not assessed (fewer than 5 families)) | 8.5 [8.5, 8.5] | 8.0 [8.0, 8.0] | 8.9 [8.9, 8.9] | 6.5 [6.5, 6.5] |

### G1: kcal per 100 g, FNDDS-only lookup E1 (secondary)

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 18 | 7 | 0.0 [0.0, 8.5] | 5.0 [0.0, 13.9] | 16.2 [0.0, 33.0] | 0.0 [0.0, 0.0] |
| all objects (with suspect) | 27 | 10 | 0.0 [0.0, 10.0] | 6.8 [1.6, 13.5] | 19.4 [3.0, 33.0] | 0.0 [-9.0, 0.0] |
| shipped kind pieces | 3 | 2 (not assessed (fewer than 5 families)) | 33.0 [0.0, 33.0] | 22.0 [0.0, 33.0] | 33.0 [0.0, 33.0] | -33.0 [-33.0, 0.0] |
| shipped kind pieces (with suspect) | 12 | 5 | 12.7 [0.0, 33.0] | 13.3 [3.2, 24.0] | 31.7 [10.0, 33.0] | -7.7 [-33.0, 0.0] |
| shipped kind single | 12 | 4 (not assessed (fewer than 5 families)) | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| shipped kind solid | 3 | 1 (not assessed (fewer than 5 families)) | 8.5 [8.5, 8.5] | 8.0 [8.0, 8.0] | 8.9 [8.9, 8.9] | 6.5 [6.5, 6.5] |

### G1: kcal at true volume, E0

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 18 | 7 | 9.4 [1.7, 20.4] | 14.4 [6.4, 27.2] | 36.8 [15.5, 54.8] | -2.1 [-17.5, 1.7] |
| all objects (with suspect) | 27 | 10 | 14.3 [6.6, 32.9] | 19.1 [11.1, 28.4] | 40.6 [22.3, 52.9] | -14.1 [-30.9, 0.4] |
| shipped kind pieces | 3 | 2 (not assessed (fewer than 5 families)) | 45.8 [32.9, 50.3] | 44.5 [32.9, 50.3] | 53.0 [32.9, 54.8] | -45.8 [-50.3, 32.9] |
| shipped kind pieces (with suspect) | 12 | 5 | 33.9 [20.6, 45.8] | 32.5 [24.5, 42.4] | 49.6 [32.9, 54.8] | -33.0 [-45.8, -14.2] |
| shipped kind single | 12 | 4 (not assessed (fewer than 5 families)) | 5.7 [1.4, 17.1] | 7.9 [2.8, 14.6] | 17.4 [7.8, 19.4] | 0.0 [-17.1, 5.1] |
| shipped kind solid | 3 | 1 (not assessed (fewer than 5 families)) | 7.1 [7.1, 7.1] | 10.1 [10.1, 10.1] | 17.7 [17.7, 17.7] | -7.1 [-7.1, -7.1] |

### G1: kcal at true volume, E1 (secondary)

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 18 | 7 | 7.2 [1.7, 20.4] | 12.3 [5.0, 25.3] | 36.8 [10.2, 54.8] | -2.9 [-9.4, 0.7] |
| all objects (with suspect) | 27 | 10 | 10.4 [5.1, 32.9] | 17.7 [9.4, 27.4] | 40.6 [22.3, 52.9] | -7.4 [-30.9, -0.4] |
| shipped kind pieces | 3 | 2 (not assessed (fewer than 5 families)) | 45.8 [32.9, 50.3] | 44.5 [32.9, 50.3] | 53.0 [32.9, 54.8] | -45.8 [-50.3, 32.9] |
| shipped kind pieces (with suspect) | 12 | 5 | 33.9 [20.6, 45.8] | 32.5 [24.5, 42.4] | 49.6 [32.9, 54.8] | -33.0 [-45.8, -14.2] |
| shipped kind single | 12 | 4 (not assessed (fewer than 5 families)) | 4.2 [1.4, 7.9] | 4.8 [2.1, 7.6] | 10.1 [5.1, 10.4] | -0.9 [-7.9, 1.4] |
| shipped kind solid | 3 | 1 (not assessed (fewer than 5 families)) | 7.1 [7.1, 7.1] | 10.1 [10.1, 10.1] | 17.7 [17.7, 17.7] | -7.1 [-7.1, -7.1] |

### G2: mass by the function at true volume and true name

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 13 | 6 | 11.4 [6.5, 32.6] | 21.1 [13.4, 31.3] | 47.2 [16.8, 76.8] | 1.2 [-32.6, 6.5] |
| all objects (with suspect) | 19 | 7 | 16.8 [6.7, 42.3] | 30.3 [19.8, 45.1] | 56.7 [36.2, 123.2] | -3.3 [-42.3, 6.5] |
| shipped kind pieces | 2 | 2 (not assessed (fewer than 5 families)) | 41.3 [32.6, 50.0] | 41.3 [32.6, 50.0] | 48.3 [32.6, 50.0] | -41.3 [-50.0, -32.6] |
| shipped kind pieces (with suspect) | 5 | 2 (not assessed (fewer than 5 families)) | 48.0 [42.1, 48.0] | 44.9 [42.1, 46.8] | 51.0 [50.0, 51.7] | -48.0 [-48.0, -42.1] |
| shipped kind pile | 1 | 1 (not assessed (fewer than 5 families)) | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | -16.8 [-16.8, -16.8] |
| shipped kind single | 1 | 1 (not assessed (fewer than 5 families)) | 5.7 [5.7, 5.7] | 5.7 [5.7, 5.7] | 5.7 [5.7, 5.7] | 5.7 [5.7, 5.7] |
| shipped kind single (with suspect) | 4 | 2 (not assessed (fewer than 5 families)) | 20.0 [18.8, 64.5] | 41.6 [18.8, 64.5] | 96.5 [34.3, 123.2] | 20.0 [15.5, 64.5] |
| shipped kind solid | 9 | 2 (not assessed (fewer than 5 families)) | 9.8 [6.6, 11.4] | 18.7 [11.8, 22.2] | 44.3 [14.2, 72.7] | 5.9 [-11.4, 6.6] |

### G2: kcal per 100 g, shipped lookup E0

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 13 | 6 | 7.0 [0.0, 29.2] | 13.4 [5.1, 29.5] | 28.0 [3.8, 59.2] | 3.8 [0.0, 14.6] |
| all objects (with suspect) | 19 | 7 | 7.0 [0.0, 14.6] | 11.3 [4.8, 17.9] | 24.3 [10.7, 59.2] | 0.0 [-2.4, 10.7] |
| shipped kind pieces | 2 | 2 (not assessed (fewer than 5 families)) | 44.2 [29.2, 59.2] | 44.2 [29.2, 59.2] | 56.2 [29.2, 59.2] | -15.0 [-59.2, 29.2] |
| shipped kind pieces (with suspect) | 5 | 2 (not assessed (fewer than 5 families)) | 10.7 [10.7, 32.0] | 22.9 [16.9, 32.0] | 47.2 [29.2, 59.2] | 10.7 [-32.0, 10.7] |
| shipped kind pile | 1 | 1 (not assessed (fewer than 5 families)) | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| shipped kind single | 1 | 1 (not assessed (fewer than 5 families)) | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| shipped kind single (with suspect) | 4 | 2 (not assessed (fewer than 5 families)) | 0.0 [0.0, 7.4] | 3.7 [0.0, 7.4] | 10.4 [0.0, 14.8] | 0.0 [-7.4, 0.0] |
| shipped kind solid | 9 | 2 (not assessed (fewer than 5 families)) | 7.0 [3.8, 14.6] | 9.5 [3.8, 12.3] | 16.3 [3.8, 22.3] | 3.8 [3.8, 7.3] |

### G2: kcal per 100 g, FNDDS-only lookup E1 (secondary)

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 13 | 6 | 7.0 [0.0, 29.2] | 15.0 [5.1, 29.5] | 28.0 [3.8, 59.2] | 3.8 [0.0, 21.5] |
| all objects (with suspect) | 19 | 7 | 7.0 [0.0, 21.5] | 12.4 [4.9, 18.7] | 24.3 [10.7, 59.2] | 0.0 [-2.4, 10.7] |
| shipped kind pieces | 2 | 2 (not assessed (fewer than 5 families)) | 44.2 [29.2, 59.2] | 44.2 [29.2, 59.2] | 56.2 [29.2, 59.2] | -15.0 [-59.2, 29.2] |
| shipped kind pieces (with suspect) | 5 | 2 (not assessed (fewer than 5 families)) | 10.7 [10.7, 32.0] | 22.9 [16.9, 32.0] | 47.2 [29.2, 59.2] | 10.7 [-32.0, 10.7] |
| shipped kind pile | 1 | 1 (not assessed (fewer than 5 families)) | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| shipped kind single | 1 | 1 (not assessed (fewer than 5 families)) | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| shipped kind single (with suspect) | 4 | 2 (not assessed (fewer than 5 families)) | 0.0 [0.0, 7.4] | 3.7 [0.0, 7.4] | 10.4 [0.0, 14.8] | 0.0 [-7.4, 0.0] |
| shipped kind solid | 9 | 2 (not assessed (fewer than 5 families)) | 7.0 [3.8, 21.5] | 11.8 [3.8, 15.8] | 21.8 [3.8, 23.0] | 3.8 [3.8, 10.8] |

### G2: kcal at true volume, E0

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 13 | 6 | 16.8 [8.0, 35.4] | 28.2 [11.4, 42.2] | 69.2 [16.8, 102.5] | -6.4 [-35.4, 6.5] |
| all objects (with suspect) | 19 | 7 | 22.3 [9.4, 44.1] | 33.0 [20.4, 44.2] | 76.0 [38.6, 95.1] | -6.4 [-36.1, 6.5] |
| shipped kind pieces | 2 | 2 (not assessed (fewer than 5 families)) | 54.0 [35.4, 72.5] | 54.0 [35.4, 72.5] | 68.8 [35.4, 72.5] | -54.0 [-72.5, -35.4] |
| shipped kind pieces (with suspect) | 5 | 2 (not assessed (fewer than 5 families)) | 42.4 [36.1, 63.2] | 48.1 [38.0, 63.2] | 65.1 [42.4, 72.5] | -42.4 [-63.2, -36.1] |
| shipped kind pile | 1 | 1 (not assessed (fewer than 5 families)) | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | -16.8 [-16.8, -16.8] |
| shipped kind single | 1 | 1 (not assessed (fewer than 5 families)) | 5.7 [5.7, 5.7] | 5.7 [5.7, 5.7] | 5.7 [5.7, 5.7] | 5.7 [5.7, 5.7] |
| shipped kind single (with suspect) | 4 | 2 (not assessed (fewer than 5 families)) | 20.0 [18.8, 47.9] | 33.3 [18.8, 47.9] | 73.4 [34.3, 90.1] | 20.0 [15.5, 47.9] |
| shipped kind solid | 9 | 2 (not assessed (fewer than 5 families)) | 10.9 [8.0, 22.2] | 26.3 [8.4, 35.2] | 65.3 [10.9, 97.9] | -1.5 [-8.0, 14.4] |

### G2: kcal at true volume, E1 (secondary)

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 13 | 6 | 16.8 [8.0, 35.4] | 30.4 [11.4, 44.1] | 71.1 [16.8, 114.8] | -6.4 [-35.4, 6.5] |
| all objects (with suspect) | 19 | 7 | 29.7 [9.4, 44.1] | 34.5 [20.4, 45.6] | 76.0 [39.3, 100.0] | -6.4 [-36.1, 6.5] |
| shipped kind pieces | 2 | 2 (not assessed (fewer than 5 families)) | 54.0 [35.4, 72.5] | 54.0 [35.4, 72.5] | 68.8 [35.4, 72.5] | -54.0 [-72.5, -35.4] |
| shipped kind pieces (with suspect) | 5 | 2 (not assessed (fewer than 5 families)) | 42.4 [36.1, 63.2] | 48.1 [38.0, 63.2] | 65.1 [42.4, 72.5] | -42.4 [-63.2, -36.1] |
| shipped kind pile | 1 | 1 (not assessed (fewer than 5 families)) | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | -16.8 [-16.8, -16.8] |
| shipped kind single | 1 | 1 (not assessed (fewer than 5 families)) | 5.7 [5.7, 5.7] | 5.7 [5.7, 5.7] | 5.7 [5.7, 5.7] | 5.7 [5.7, 5.7] |
| shipped kind single (with suspect) | 4 | 2 (not assessed (fewer than 5 families)) | 20.0 [18.8, 47.9] | 33.3 [18.8, 47.9] | 73.4 [34.3, 90.1] | 20.0 [15.5, 47.9] |
| shipped kind solid | 9 | 2 (not assessed (fewer than 5 families)) | 10.9 [8.0, 25.9] | 29.5 [8.4, 40.0] | 75.4 [10.9, 109.9] | -1.5 [-8.0, 18.1] |

### G1+G2: mass by the function at true volume and true name

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 31 | 12 | 8.4 [5.5, 16.8] | 14.6 [8.6, 20.5] | 32.9 [16.1, 50.0] | -1.4 [-11.4, 2.1] |
| all objects (with suspect) | 46 | 16 | 10.4 [6.7, 32.7] | 21.0 [13.9, 29.3] | 45.1 [33.7, 51.7] | -5.3 [-19.1, 1.6] |
| shipped kind pieces | 5 | 4 (not assessed (fewer than 5 families)) | 32.6 [32.4, 50.0] | 33.4 [26.8, 45.6] | 43.2 [32.6, 50.0] | -32.4 [-50.0, 32.9] |
| shipped kind pieces (with suspect) | 17 | 7 | 33.5 [14.4, 42.3] | 30.6 [20.4, 40.1] | 48.8 [35.5, 51.7] | -33.5 [-42.3, -14.4] |
| shipped kind pile | 1 | 1 (not assessed (fewer than 5 families)) | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | -16.8 [-16.8, -16.8] |
| shipped kind single | 13 | 5 | 5.5 [1.4, 7.4] | 4.8 [2.5, 7.2] | 9.9 [5.7, 10.4] | -0.4 [-7.4, 1.7] |
| shipped kind single (with suspect) | 16 | 6 | 5.6 [1.7, 8.4] | 14.0 [4.1, 32.3] | 22.3 [8.5, 123.2] | -0.2 [-7.4, 5.7] |
| shipped kind solid | 12 | 2 (not assessed (fewer than 5 families)) | 10.1 [6.7, 11.4] | 17.2 [11.8, 19.0] | 35.1 [14.2, 48.4] | 1.6 [-11.4, 5.9] |

### G1+G2: kcal per 100 g, shipped lookup E0

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 31 | 12 | 8.4 [0.0, 10.0] | 10.3 [5.1, 17.2] | 29.2 [10.0, 56.2] | 0.0 [-9.0, 5.2] |
| all objects (with suspect) | 46 | 16 | 8.4 [0.0, 10.7] | 9.9 [5.6, 14.1] | 21.2 [13.8, 33.0] | 0.0 [-5.0, 3.8] |
| shipped kind pieces | 5 | 4 (not assessed (fewer than 5 families)) | 33.0 [0.0, 59.2] | 30.9 [13.2, 48.7] | 48.7 [29.2, 59.2] | -33.0 [-59.2, 29.2] |
| shipped kind pieces (with suspect) | 17 | 7 | 10.7 [0.0, 29.2] | 16.1 [8.0, 24.5] | 33.0 [19.4, 59.2] | 0.0 [-19.4, 10.7] |
| shipped kind pile | 1 | 1 (not assessed (fewer than 5 families)) | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| shipped kind single | 13 | 5 | 0.0 [0.0, 10.0] | 4.2 [0.0, 8.5] | 10.0 [0.0, 10.0] | 0.0 [-10.0, 8.4] |
| shipped kind single (with suspect) | 16 | 6 | 0.0 [0.0, 10.0] | 4.4 [0.9, 8.0] | 10.0 [0.0, 14.8] | 0.0 [-10.0, 8.4] |
| shipped kind solid | 12 | 2 (not assessed (fewer than 5 families)) | 7.7 [3.8, 9.0] | 9.1 [3.8, 10.9] | 14.6 [3.8, 17.1] | 3.8 [3.8, 6.5] |

### G1+G2: kcal per 100 g, FNDDS-only lookup E1 (secondary)

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 31 | 12 | 0.0 [0.0, 8.7] | 9.2 [2.5, 16.2] | 29.2 [3.8, 56.2] | 0.0 [0.0, 1.9] |
| all objects (with suspect) | 46 | 16 | 3.8 [0.0, 10.7] | 9.1 [4.2, 13.7] | 22.3 [13.9, 33.0] | 0.0 [0.0, 0.0] |
| shipped kind pieces | 5 | 4 (not assessed (fewer than 5 families)) | 33.0 [0.0, 59.2] | 30.9 [13.2, 48.7] | 48.7 [29.2, 59.2] | -33.0 [-59.2, 29.2] |
| shipped kind pieces (with suspect) | 17 | 7 | 10.7 [0.0, 29.2] | 16.1 [8.0, 24.5] | 33.0 [19.4, 59.2] | 0.0 [-19.4, 10.7] |
| shipped kind pile | 1 | 1 (not assessed (fewer than 5 families)) | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| shipped kind single | 13 | 5 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| shipped kind single (with suspect) | 16 | 6 | 0.0 [0.0, 0.0] | 0.9 [0.0, 3.2] | 0.0 [0.0, 14.8] | 0.0 [0.0, 0.0] |
| shipped kind solid | 12 | 2 (not assessed (fewer than 5 families)) | 7.7 [3.8, 9.0] | 10.8 [3.8, 13.2] | 21.5 [3.8, 22.0] | 3.8 [3.8, 6.5] |

### G1+G2: kcal at true volume, E0

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 31 | 12 | 10.9 [5.7, 21.3] | 20.2 [10.9, 29.0] | 54.8 [19.4, 72.5] | -2.9 [-16.8, 1.4] |
| all objects (with suspect) | 46 | 16 | 17.1 [10.2, 35.0] | 24.8 [17.2, 32.4] | 54.4 [35.8, 72.5] | -7.5 [-26.8, -0.4] |
| shipped kind pieces | 5 | 4 (not assessed (fewer than 5 families)) | 45.8 [32.9, 72.5] | 48.3 [34.2, 63.2] | 65.4 [35.4, 72.5] | -45.8 [-72.5, 32.9] |
| shipped kind pieces (with suspect) | 17 | 7 | 35.4 [28.9, 49.9] | 37.1 [28.6, 47.6] | 54.3 [39.2, 72.5] | -35.4 [-49.9, -26.8] |
| shipped kind pile | 1 | 1 (not assessed (fewer than 5 families)) | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | -16.8 [-16.8, -16.8] |
| shipped kind single | 13 | 5 | 5.7 [1.4, 16.7] | 7.7 [3.0, 13.8] | 17.4 [5.7, 19.4] | 0.4 [-16.7, 5.7] |
| shipped kind single (with suspect) | 16 | 6 | 7.1 [1.7, 17.1] | 14.3 [5.7, 27.3] | 26.8 [11.9, 90.1] | 0.9 [-16.7, 8.5] |
| shipped kind solid | 12 | 2 (not assessed (fewer than 5 families)) | 9.4 [8.0, 20.4] | 22.2 [8.4, 26.8] | 52.7 [10.9, 70.0] | -4.6 [-8.0, -1.5] |

### G1+G2: kcal at true volume, E1 (secondary)

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 31 | 12 | 8.0 [5.5, 21.3] | 19.9 [9.3, 29.4] | 54.8 [16.8, 72.5] | -2.9 [-9.4, 0.1] |
| all objects (with suspect) | 46 | 16 | 14.2 [7.4, 35.0] | 24.6 [16.1, 32.4] | 54.4 [35.8, 72.5] | -7.4 [-26.8, -1.4] |
| shipped kind pieces | 5 | 4 (not assessed (fewer than 5 families)) | 45.8 [32.9, 72.5] | 48.3 [34.2, 63.2] | 65.4 [35.4, 72.5] | -45.8 [-72.5, 32.9] |
| shipped kind pieces (with suspect) | 17 | 7 | 35.4 [28.9, 49.9] | 37.1 [28.6, 47.6] | 54.3 [39.2, 72.5] | -35.4 [-49.9, -26.8] |
| shipped kind pile | 1 | 1 (not assessed (fewer than 5 families)) | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | -16.8 [-16.8, -16.8] |
| shipped kind single | 13 | 5 | 5.5 [1.4, 7.4] | 4.8 [2.5, 7.2] | 9.9 [5.7, 10.4] | -0.4 [-7.4, 1.7] |
| shipped kind single (with suspect) | 16 | 6 | 5.6 [1.7, 8.4] | 11.9 [4.1, 25.3] | 22.3 [8.5, 90.1] | -0.2 [-7.4, 5.7] |
| shipped kind solid | 12 | 2 (not assessed (fewer than 5 families)) | 9.4 [8.0, 20.4] | 24.6 [8.4, 30.1] | 61.9 [10.9, 80.3] | -4.6 [-8.0, -1.5] |

### G3: mass by the function at true volume and true name

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 12 | 3 (not assessed (fewer than 5 families)) | 16.6 [8.9, 25.5] | 18.0 [8.9, 23.8] | 35.7 [14.6, 37.5] | 15.7 [-8.9, 25.5] |
| all objects (with suspect) | 13 | 4 (not assessed (fewer than 5 families)) | 18.7 [12.5, 31.0] | 19.3 [9.8, 25.2] | 36.4 [18.7, 37.3] | 12.8 [-17.7, 25.5] |
| shipped kind pieces | 7 | 1 (not assessed (fewer than 5 families)) | 25.5 [25.5, 25.5] | 23.8 [23.8, 23.8] | 37.0 [37.0, 37.0] | 25.5 [25.5, 25.5] |
| shipped kind pieces (with suspect) | 8 | 2 (not assessed (fewer than 5 families)) | 26.2 [25.5, 35.1] | 25.2 [23.8, 35.1] | 36.9 [35.1, 37.3] | 25.2 [-35.1, 25.5] |
| shipped kind single | 5 | 2 (not assessed (fewer than 5 families)) | 12.5 [8.9, 12.5] | 9.8 [8.9, 10.5] | 17.0 [14.6, 18.7] | -0.3 [-8.9, 12.5] |

### G3: kcal per 100 g, shipped lookup E0

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 12 | 3 (not assessed (fewer than 5 families)) | 0.0 [0.0, 10.0] | 1.8 [0.0, 10.0] | 9.1 [0.0, 10.0] | 0.0 [-10.0, 0.0] |
| all objects (with suspect) | 13 | 4 (not assessed (fewer than 5 families)) | 0.0 [0.0, 10.0] | 1.7 [0.0, 6.7] | 8.3 [0.0, 10.0] | 0.0 [-10.0, 0.0] |
| shipped kind pieces | 7 | 1 (not assessed (fewer than 5 families)) | 0.0 [0.0, 0.0] | 0.2 [0.2, 0.2] | 0.6 [0.6, 0.6] | 0.0 [0.0, 0.0] |
| shipped kind pieces (with suspect) | 8 | 2 (not assessed (fewer than 5 families)) | 0.0 [0.0, 0.0] | 0.2 [0.0, 0.2] | 0.4 [0.0, 1.0] | 0.0 [0.0, 0.0] |
| shipped kind single | 5 | 2 (not assessed (fewer than 5 families)) | 0.0 [0.0, 10.0] | 4.0 [0.0, 10.0] | 10.0 [0.0, 10.0] | 0.0 [-10.0, 0.0] |

### G3: kcal per 100 g, FNDDS-only lookup E1 (secondary)

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 12 | 3 (not assessed (fewer than 5 families)) | 0.0 [0.0, 0.0] | 0.1 [0.0, 0.2] | 0.0 [0.0, 1.5] | 0.0 [0.0, 0.0] |
| all objects (with suspect) | 13 | 4 (not assessed (fewer than 5 families)) | 0.0 [0.0, 0.0] | 0.1 [0.0, 0.2] | 0.0 [0.0, 1.2] | 0.0 [0.0, 0.0] |
| shipped kind pieces | 7 | 1 (not assessed (fewer than 5 families)) | 0.0 [0.0, 0.0] | 0.2 [0.2, 0.2] | 0.6 [0.6, 0.6] | 0.0 [0.0, 0.0] |
| shipped kind pieces (with suspect) | 8 | 2 (not assessed (fewer than 5 families)) | 0.0 [0.0, 0.0] | 0.2 [0.0, 0.2] | 0.4 [0.0, 1.0] | 0.0 [0.0, 0.0] |
| shipped kind single | 5 | 2 (not assessed (fewer than 5 families)) | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |

### G3: kcal at true volume, E0

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 12 | 3 (not assessed (fewer than 5 families)) | 20.9 [12.5, 25.0] | 19.3 [10.5, 23.5] | 35.6 [18.7, 37.5] | 15.7 [-18.0, 25.0] |
| all objects (with suspect) | 13 | 4 (not assessed (fewer than 5 families)) | 23.2 [12.5, 30.3] | 20.5 [12.9, 27.0] | 36.4 [20.3, 37.3] | 12.8 [-23.2, 25.0] |
| shipped kind pieces | 7 | 1 (not assessed (fewer than 5 families)) | 25.0 [25.0, 25.0] | 23.5 [23.5, 23.5] | 37.0 [37.0, 37.0] | 25.0 [25.0, 25.0] |
| shipped kind pieces (with suspect) | 8 | 2 (not assessed (fewer than 5 families)) | 25.3 [25.0, 35.1] | 24.9 [23.5, 35.1] | 36.9 [35.1, 37.3] | 25.0 [-35.1, 25.0] |
| shipped kind single | 5 | 2 (not assessed (fewer than 5 families)) | 12.8 [12.5, 18.0] | 13.5 [10.5, 18.0] | 21.4 [18.7, 23.2] | -0.3 [-18.0, 12.5] |

### G3: kcal at true volume, E1 (secondary)

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 12 | 3 (not assessed (fewer than 5 families)) | 16.6 [8.9, 25.0] | 17.8 [8.9, 23.5] | 35.6 [14.6, 37.5] | 15.7 [-8.9, 25.0] |
| all objects (with suspect) | 13 | 4 (not assessed (fewer than 5 families)) | 18.7 [12.5, 30.3] | 19.1 [9.8, 24.9] | 36.4 [18.7, 37.3] | 12.8 [-17.7, 25.0] |
| shipped kind pieces | 7 | 1 (not assessed (fewer than 5 families)) | 25.0 [25.0, 25.0] | 23.5 [23.5, 23.5] | 37.0 [37.0, 37.0] | 25.0 [25.0, 25.0] |
| shipped kind pieces (with suspect) | 8 | 2 (not assessed (fewer than 5 families)) | 25.3 [25.0, 35.1] | 24.9 [23.5, 35.1] | 36.9 [35.1, 37.3] | 25.0 [-35.1, 25.0] |
| shipped kind single | 5 | 2 (not assessed (fewer than 5 families)) | 12.5 [8.9, 12.5] | 9.8 [8.9, 10.5] | 17.0 [14.6, 18.7] | -0.3 [-8.9, 12.5] |

### Per category (primary objects; bias = geometric-mean ratio predicted / true minus 1, percent)

| group | category | n | n suspect | kinds | true density (gmean) | S density (gmean) | mass bias % | median mass APE | kcal/100 g bias E0 % | kcal/100 g bias E1 % |
|---|---|---|---|---|---|---|---|---|---|---|
| G1 | Avocado | 3 | 0 | single | 0.991 | 1.000 | 0.9 | 1.4 | 0.0 | 0.0 |
| G1 | Bagel | 1 | 0 | pieces | 0.339 | 0.450 | 32.9 | 32.9 | 0.0 | 0.0 |
| G1 | Baked_Potato | 3 | 0 | single | 1.061 | 1.080 | 1.8 | 2.9 | 0.0 | 0.0 |
| G1 | Bell Pepper | 0 | 3 | pieces |  |  |  |  |  |  |
| G1 | Cabbage | 0 | 3 | pieces |  |  |  |  |  |  |
| G1 | Cauliflower | 0 | 3 | pieces |  |  |  |  |  |  |
| G1 | Chicken_wings | 3 | 0 | solid | 0.840 | 0.739 | -11.9 | 10.5 | 1.7 | 1.7 |
| G1 | Egg | 3 | 0 | single | 1.038 | 1.030 | -0.8 | 5.5 | 8.4 | 0.0 |
| G1 | Shrimp | 2 | 0 | pieces | 0.732 | 0.541 | -26.1 | 25.8 | -33.0 | -33.0 |
| G1 | Tomato | 3 | 0 | single | 1.096 | 1.000 | -8.7 | 8.4 | -10.0 | 0.0 |
| G2 | Asparagus | 1 | 1 | pieces | 0.783 | 0.528 | -32.6 | 32.6 | -59.2 | -59.2 |
| G2 | Chicken_breast | 3 | 0 | solid | 0.667 | 0.913 | 37.0 | 36.2 | 14.6 | 21.5 |
| G2 | Chicken_thighs | 3 | 0 | solid | 0.874 | 0.913 | 4.5 | 5.9 | -10.6 | -10.6 |
| G2 | Cucumber | 0 | 2 | single |  |  |  |  |  |  |
| G2 | Edamame | 1 | 0 | pile | 0.812 | 0.676 | -16.8 | 16.8 | 0.0 | 0.0 |
| G2 | Green_Bean | 1 | 2 | pieces | 1.056 | 0.528 | -50.0 | 50.0 | 29.2 | 29.2 |
| G2 | Peach | 1 | 1 | single | 0.946 | 1.000 | 5.7 | 5.7 | 0.0 | 0.0 |
| G2 | Pork_Chop | 3 | 0 | solid | 1.046 | 0.922 | -11.8 | 11.4 | 3.8 | 3.8 |
| G3 | Bagel | 7 | 0 | pieces | 0.365 | 0.450 | 23.2 | 25.5 | -0.2 | -0.2 |
| G3 | Baked_Potato | 3 | 0 | single | 0.982 | 1.080 | 10.0 | 12.5 | 0.0 | 0.0 |
| G3 | Cauliflower | 0 | 1 | pieces |  |  |  |  |  |  |
| G3 | Tomato | 2 | 0 | single | 1.100 | 1.000 | -9.1 | 8.9 | -10.0 | 0.0 |

## H2 Seen-food confirmation (descriptive only)

Rows built from the G3 objects only (non-suspect) with the frozen t2 and s2, applied to the G1 objects of the same categories at true volume.  descriptive only: four categories cannot carry a family interval (no interval, no word).  Frozen t2 0.0216, s2 0.0152.

| key | n (rows) | d_row | d_S | m | w | d_shrunk |
|---|---|---|---|---|---|---|
| Bagel | 7 | 0.3653 | 0.4500 | -0.2085 | 0.9088 | 0.3723 |
| Baked_Potato | 3 | 0.9818 | 1.0800 | -0.0953 | 0.8102 | 0.9997 |
| Tomato | 2 | 1.0997 | 1.0000 | 0.0950 | 0.7400 | 1.0728 |

| line | n objects | median APE dsh | median APE d | median APE s | n improve dsh / equal / worse | n improve d / equal / worse | median of diffs dsh-s | median of diffs d-s |
|---|---|---|---|---|---|---|---|---|
| primary | 7 | 3.9 | 1.8 | 8.4 | 5 / 0 / 2 | 5 / 0 / 2 | -6.7 | -7.6 |
| with_suspect | 7 | 3.9 | 1.8 | 8.4 | 5 / 0 / 2 | 5 / 0 / 2 | -6.7 | -7.6 |

## H3 Pipeline volumes (rung B, capture T0; primary line shown, the line with suspect objects is in h3_cells.csv)

### G1, masks gt, sensor ip

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| C1 volume | 18 | 7 | 5.5 [4.3, 10.3] | 10.3 [5.2, 16.8] | 22.3 [7.5, 43.7] | -0.6 [-5.3, 10.3] |
| C1 mass | 18 | 7 | 7.8 [4.3, 15.6] | 10.8 [6.2, 16.0] | 24.5 [12.1, 30.0] | -2.9 [-14.1, 3.6] |
| C1 kcal_e0 | 18 | 7 | 14.6 [4.1, 24.0] | 15.5 [8.7, 24.7] | 31.5 [18.7, 40.2] | 1.2 [-24.0, 6.3] |
| C1 kcal_e1 | 18 | 7 | 13.2 [4.3, 22.5] | 13.7 [7.7, 22.8] | 31.5 [15.6, 40.2] | -3.6 [-15.6, 3.6] |
| C2 volume | 18 | 7 | 8.4 [7.3, 9.9] | 10.8 [6.9, 15.9] | 19.3 [10.3, 40.9] | -3.9 [-8.6, 9.4] |
| C2 mass | 18 | 7 | 9.8 [5.7, 17.8] | 11.5 [7.7, 16.0] | 21.3 [13.9, 26.7] | -5.3 [-16.5, 0.0] |
| C2 kcal_e0 | 18 | 7 | 14.1 [4.3, 26.0] | 15.1 [7.7, 24.9] | 29.3 [15.9, 40.7] | -2.5 [-26.0, 2.7] |
| C2 kcal_e1 | 18 | 7 | 14.1 [6.6, 18.1] | 14.4 [8.8, 23.2] | 28.7 [15.9, 40.7] | -6.6 [-17.8, 0.0] |
| R0 volume | 18 | 7 | 11.9 [3.5, 18.2] | 15.1 [7.7, 23.2] | 34.8 [13.8, 52.3] | 11.9 [3.5, 18.2] |
| R0 mass | 18 | 7 | 9.5 [7.3, 16.2] | 14.5 [9.3, 21.0] | 37.2 [12.1, 44.8] | 7.7 [-6.4, 16.2] |
| R0 kcal_e0 | 18 | 7 | 16.4 [14.0, 31.1] | 20.3 [15.8, 26.9] | 37.5 [21.0, 44.8] | 12.0 [-16.6, 18.6] |
| R0 kcal_e1 | 18 | 7 | 10.8 [7.3, 31.1] | 17.3 [11.2, 25.3] | 37.5 [15.7, 44.8] | 7.7 [-7.3, 16.2] |
| R1 volume | 18 | 7 | 11.9 [3.5, 18.2] | 15.1 [7.7, 23.2] | 34.8 [13.8, 52.3] | 11.9 [3.5, 18.2] |
| R1 mass | 18 | 7 | 9.5 [7.3, 16.2] | 14.5 [9.3, 21.0] | 37.2 [12.1, 44.8] | 7.7 [-6.4, 16.2] |
| R1 kcal_e0 | 18 | 7 | 16.4 [14.0, 31.1] | 20.3 [15.8, 26.9] | 37.5 [21.0, 44.8] | 12.0 [-16.6, 18.6] |
| R1 kcal_e1 | 18 | 7 | 10.8 [7.3, 31.1] | 17.3 [11.2, 25.3] | 37.5 [15.7, 44.8] | 7.7 [-7.3, 16.2] |

### G1, masks gt, sensor v3b

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| C1 volume | 18 | 7 | 6.8 [6.4, 10.0] | 8.8 [6.5, 11.7] | 16.3 [10.0, 24.4] | -2.0 [-7.2, 4.7] |
| C1 mass | 18 | 7 | 10.5 [6.3, 16.8] | 11.9 [7.1, 17.3] | 22.7 [12.3, 30.3] | -4.4 [-16.8, 6.4] |
| C1 kcal_e0 | 18 | 7 | 10.5 [6.5, 29.2] | 16.6 [8.2, 27.4] | 36.6 [15.0, 44.0] | 0.5 [-29.2, 6.6] |
| C1 kcal_e1 | 18 | 7 | 10.5 [6.3, 23.0] | 15.0 [7.7, 25.3] | 31.4 [15.0, 44.0] | -2.7 [-23.0, 6.4] |
| C2 volume | 18 | 7 | 7.6 [5.1, 12.7] | 9.3 [5.9, 13.4] | 19.0 [8.7, 25.0] | -4.1 [-10.2, 3.7] |
| C2 mass | 18 | 7 | 9.0 [5.5, 19.5] | 12.1 [7.0, 18.3] | 25.1 [12.0, 29.6] | -5.6 [-19.5, 2.2] |
| C2 kcal_e0 | 18 | 7 | 7.8 [4.7, 31.1] | 16.0 [6.8, 27.2] | 38.4 [12.7, 43.4] | -2.6 [-31.1, 3.7] |
| C2 kcal_e1 | 18 | 7 | 9.0 [5.5, 23.6] | 15.3 [7.6, 25.5] | 33.5 [12.7, 43.4] | -5.6 [-23.6, 2.4] |
| R0 volume | 18 | 7 | 7.4 [2.9, 13.4] | 9.8 [7.0, 12.7] | 21.3 [12.6, 25.9] | 1.8 [-4.0, 13.4] |
| R0 mass | 18 | 7 | 14.7 [6.2, 19.3] | 14.3 [10.5, 18.5] | 24.9 [19.9, 33.8] | 1.7 [-14.7, 16.3] |
| R0 kcal_e0 | 18 | 7 | 19.6 [12.2, 29.5] | 20.4 [15.2, 29.3] | 34.9 [23.0, 48.0] | 6.6 [-23.2, 17.8] |
| R0 kcal_e1 | 18 | 7 | 14.7 [11.9, 29.5] | 17.5 [11.1, 27.4] | 34.9 [20.0, 48.0] | 3.0 [-14.7, 16.3] |
| R1 volume | 18 | 7 | 7.4 [2.9, 13.4] | 9.8 [7.0, 12.7] | 21.3 [12.6, 25.9] | 1.8 [-4.0, 13.4] |
| R1 mass | 18 | 7 | 14.7 [6.2, 19.3] | 14.3 [10.5, 18.5] | 24.9 [19.9, 33.8] | 1.7 [-14.7, 16.3] |
| R1 kcal_e0 | 18 | 7 | 19.6 [12.2, 29.5] | 20.4 [15.2, 29.3] | 34.9 [23.0, 48.0] | 6.6 [-23.2, 17.8] |
| R1 kcal_e1 | 18 | 7 | 14.7 [11.9, 29.5] | 17.5 [11.1, 27.4] | 34.9 [20.0, 48.0] | 3.0 [-14.7, 16.3] |

### G1, masks sam, sensor ip

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| C1 volume | 18 | 7 | 6.7 [4.9, 10.3] | 10.3 [5.6, 16.5] | 21.6 [7.8, 42.8] | -1.1 [-6.5, 10.3] |
| C1 mass | 18 | 7 | 8.0 [3.1, 15.8] | 10.5 [6.0, 15.5] | 22.4 [12.3, 28.7] | -2.6 [-14.5, 2.3] |
| C1 kcal_e0 | 18 | 7 | 14.7 [3.1, 24.6] | 15.1 [8.1, 24.4] | 29.4 [17.9, 40.2] | 0.7 [-24.3, 5.5] |
| C1 kcal_e1 | 18 | 7 | 13.8 [3.6, 20.6] | 13.4 [7.3, 22.5] | 29.4 [16.3, 40.2] | -3.2 [-15.8, 2.3] |
| C2 volume | 18 | 7 | 9.6 [8.4, 10.4] | 11.1 [7.5, 15.9] | 18.6 [10.6, 40.4] | -4.3 [-9.7, 9.6] |
| C2 mass | 18 | 7 | 9.8 [5.0, 18.1] | 11.4 [7.6, 15.9] | 20.7 [14.1, 25.9] | -5.1 [-17.0, -1.3] |
| C2 kcal_e0 | 18 | 7 | 14.1 [3.6, 26.3] | 14.8 [7.2, 24.6] | 29.9 [15.3, 40.6] | -2.9 [-26.3, 1.7] |
| C2 kcal_e1 | 18 | 7 | 14.1 [6.6, 19.0] | 14.3 [8.7, 22.7] | 26.1 [15.3, 40.6] | -6.6 [-18.1, -1.3] |
| R0 volume | 18 | 7 | 10.4 [3.5, 16.5] | 14.6 [7.2, 22.6] | 33.7 [12.8, 50.6] | 10.4 [3.5, 16.5] |
| R0 mass | 18 | 7 | 9.2 [7.3, 15.4] | 14.2 [9.1, 20.8] | 36.1 [11.3, 43.8] | 8.0 [-6.4, 15.4] |
| R0 kcal_e0 | 18 | 7 | 16.2 [12.2, 31.9] | 20.1 [15.1, 27.1] | 36.5 [20.3, 43.8] | 10.8 [-16.6, 18.1] |
| R0 kcal_e1 | 18 | 7 | 10.2 [7.3, 31.9] | 17.1 [11.0, 25.1] | 36.5 [14.2, 43.8] | 8.0 [-7.3, 15.4] |
| R1 volume | 18 | 7 | 10.4 [3.5, 16.5] | 14.6 [7.2, 22.6] | 33.7 [12.8, 50.6] | 10.4 [3.5, 16.5] |
| R1 mass | 18 | 7 | 9.2 [7.3, 15.4] | 14.2 [9.1, 20.8] | 36.1 [11.3, 43.8] | 8.0 [-6.4, 15.4] |
| R1 kcal_e0 | 18 | 7 | 16.2 [12.2, 31.9] | 20.1 [15.1, 27.1] | 36.5 [20.3, 43.8] | 10.8 [-16.6, 18.1] |
| R1 kcal_e1 | 18 | 7 | 10.2 [7.3, 31.9] | 17.1 [11.0, 25.1] | 36.5 [14.2, 43.8] | 8.0 [-7.3, 15.4] |

### G1, masks sam, sensor v3b

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| C1 volume | 18 | 7 | 7.0 [5.3, 8.5] | 9.0 [6.8, 11.7] | 16.7 [12.0, 25.5] | -2.0 [-7.1, 4.5] |
| C1 mass | 18 | 7 | 10.6 [7.0, 16.0] | 11.6 [6.8, 17.0] | 21.0 [13.2, 31.0] | -4.9 [-16.0, 7.0] |
| C1 kcal_e0 | 18 | 7 | 10.9 [7.0, 24.5] | 16.3 [7.9, 27.0] | 39.7 [15.3, 44.5] | 0.4 [-24.5, 7.1] |
| C1 kcal_e1 | 18 | 7 | 10.9 [7.0, 22.9] | 14.7 [7.3, 25.0] | 34.8 [15.3, 44.5] | -2.9 [-22.9, 7.0] |
| C2 volume | 18 | 7 | 7.6 [4.7, 9.7] | 9.2 [5.9, 13.1] | 18.9 [9.6, 28.3] | -3.8 [-9.3, 3.4] |
| C2 mass | 18 | 7 | 10.0 [4.8, 17.3] | 11.8 [6.7, 17.5] | 21.6 [10.9, 33.7] | -6.1 [-17.3, 2.9] |
| C2 kcal_e0 | 18 | 7 | 8.3 [4.4, 26.5] | 15.6 [6.5, 26.6] | 40.9 [11.2, 44.1] | -2.8 [-26.5, 4.0] |
| C2 kcal_e1 | 18 | 7 | 10.0 [4.7, 23.6] | 14.8 [7.2, 24.8] | 36.2 [11.2, 44.1] | -5.2 [-23.6, 2.9] |
| R0 volume | 18 | 7 | 7.9 [3.8, 12.2] | 10.0 [7.6, 12.7] | 21.5 [16.1, 25.3] | 1.9 [-4.3, 12.2] |
| R0 mass | 18 | 7 | 13.3 [6.2, 20.4] | 14.6 [10.9, 18.6] | 24.4 [21.7, 33.2] | 1.5 [-12.5, 14.1] |
| R0 kcal_e0 | 18 | 7 | 20.7 [12.5, 28.6] | 20.6 [15.2, 29.6] | 34.7 [22.0, 48.2] | 6.4 [-21.2, 17.2] |
| R0 kcal_e1 | 18 | 7 | 13.3 [12.1, 28.6] | 17.7 [11.4, 27.7] | 33.8 [21.7, 48.2] | 3.0 [-17.4, 14.1] |
| R1 volume | 18 | 7 | 7.9 [3.8, 12.2] | 10.0 [7.6, 12.7] | 21.5 [16.1, 25.3] | 1.9 [-4.3, 12.2] |
| R1 mass | 18 | 7 | 13.3 [6.2, 20.4] | 14.6 [10.9, 18.6] | 24.4 [21.7, 33.2] | 1.5 [-12.5, 14.1] |
| R1 kcal_e0 | 18 | 7 | 20.7 [12.5, 28.6] | 20.6 [15.2, 29.6] | 34.7 [22.0, 48.2] | 6.4 [-21.2, 17.2] |
| R1 kcal_e1 | 18 | 7 | 13.3 [12.1, 28.6] | 17.7 [11.4, 27.7] | 33.8 [21.7, 48.2] | 3.0 [-17.4, 14.1] |

### G2, masks gt, sensor ip

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| C1 volume | 13 | 6 | 12.5 [4.8, 22.0] | 15.9 [7.3, 22.6] | 33.5 [12.5, 35.1] | 10.6 [0.9, 19.5] |
| C1 mass | 13 | 6 | 18.5 [4.1, 39.7] | 31.5 [7.7, 46.8] | 63.4 [15.1, 136.7] | 6.7 [-26.7, 27.5] |
| C1 kcal_e0 | 13 | 6 | 17.8 [3.5, 58.1] | 38.1 [10.1, 55.9] | 69.7 [11.9, 171.2] | 3.5 [-58.1, 29.9] |
| C1 kcal_e1 | 13 | 6 | 17.8 [3.5, 58.1] | 40.8 [10.1, 60.4] | 76.8 [11.9, 187.6] | 3.5 [-58.1, 29.9] |
| C2 volume | 13 | 6 | 8.9 [4.4, 22.0] | 14.3 [6.9, 21.7] | 29.1 [8.9, 36.5] | 8.3 [-2.7, 15.2] |
| C2 mass | 13 | 6 | 18.0 [2.8, 36.8] | 29.9 [8.0, 43.4] | 63.0 [18.0, 128.2] | 2.8 [-27.0, 22.9] |
| C2 kcal_e0 | 13 | 6 | 15.0 [2.5, 59.0] | 36.2 [10.2, 53.4] | 68.7 [14.9, 161.5] | 1.5 [-59.0, 27.2] |
| C2 kcal_e1 | 13 | 6 | 15.0 [2.5, 59.0] | 38.9 [10.2, 56.9] | 72.1 [14.9, 177.3] | 1.5 [-59.0, 27.2] |
| R0 volume | 13 | 6 | 22.0 [11.6, 31.0] | 24.0 [14.6, 29.7] | 39.0 [22.6, 49.3] | 19.1 [10.2, 27.6] |
| R0 mass | 13 | 6 | 26.7 [5.8, 48.6] | 38.7 [8.4, 57.7] | 64.9 [19.3, 164.0] | 19.3 [-25.7, 42.5] |
| R0 kcal_e0 | 13 | 6 | 26.7 [5.7, 63.3] | 45.0 [11.9, 65.6] | 82.6 [19.3, 202.5] | 14.1 [-55.5, 38.2] |
| R0 kcal_e1 | 13 | 6 | 26.7 [5.7, 69.7] | 48.1 [11.9, 70.6] | 92.3 [19.3, 220.8] | 14.1 [-55.5, 38.2] |
| R1 volume | 13 | 6 | 22.0 [11.6, 31.0] | 24.0 [14.6, 29.7] | 39.0 [22.6, 49.3] | 19.1 [10.2, 27.6] |
| R1 mass | 13 | 6 | 26.7 [5.8, 48.6] | 38.7 [8.4, 57.7] | 64.9 [19.3, 164.0] | 19.3 [-25.7, 42.5] |
| R1 kcal_e0 | 13 | 6 | 26.7 [5.7, 63.3] | 45.0 [11.9, 65.6] | 82.6 [19.3, 202.5] | 14.1 [-55.5, 38.2] |
| R1 kcal_e1 | 13 | 6 | 26.7 [5.7, 69.7] | 48.1 [11.9, 70.6] | 92.3 [19.3, 220.8] | 14.1 [-55.5, 38.2] |

### G2, masks gt, sensor v3b

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| C1 volume | 13 | 6 | 7.2 [3.4, 16.3] | 13.8 [4.8, 21.5] | 36.6 [7.1, 38.0] | 5.0 [-16.3, 10.7] |
| C1 mass | 13 | 6 | 18.1 [11.4, 48.4] | 34.8 [16.2, 46.8] | 51.6 [43.5, 133.2] | 11.1 [-48.4, 18.1] |
| C1 kcal_e0 | 13 | 6 | 35.3 [8.7, 48.4] | 39.9 [14.4, 56.1] | 74.2 [38.4, 167.2] | 0.3 [-48.4, 35.3] |
| C1 kcal_e1 | 13 | 6 | 35.7 [8.7, 48.4] | 42.6 [14.4, 60.0] | 76.2 [38.4, 183.4] | 0.3 [-48.4, 35.7] |
| C2 volume | 13 | 6 | 5.9 [1.8, 12.1] | 10.6 [3.0, 15.9] | 27.1 [5.3, 33.9] | 2.6 [-8.0, 8.9] |
| C2 mass | 13 | 6 | 16.3 [13.1, 39.7] | 32.2 [15.9, 42.5] | 49.2 [36.9, 124.7] | 7.4 [-39.3, 16.3] |
| C2 kcal_e0 | 13 | 6 | 31.9 [9.8, 39.3] | 37.7 [14.0, 52.6] | 71.8 [36.6, 157.5] | -1.4 [-39.3, 31.9] |
| C2 kcal_e1 | 13 | 6 | 31.9 [9.8, 41.3] | 40.2 [14.0, 56.8] | 73.7 [36.6, 173.1] | -1.4 [-39.3, 31.9] |
| R0 volume | 13 | 6 | 16.1 [11.6, 36.9] | 24.1 [13.7, 37.6] | 49.2 [16.3, 61.8] | 11.3 [-36.9, 16.3] |
| R0 mass | 13 | 6 | 23.9 [5.2, 57.5] | 42.5 [16.1, 58.4] | 66.3 [54.0, 160.5] | 18.4 [-57.5, 23.9] |
| R0 kcal_e0 | 13 | 6 | 41.9 [3.9, 68.2] | 46.9 [15.4, 66.3] | 80.7 [43.1, 198.5] | 5.5 [-68.2, 41.9] |
| R0 kcal_e1 | 13 | 6 | 43.1 [3.9, 68.2] | 49.8 [15.4, 70.0] | 83.3 [43.1, 216.6] | 5.5 [-68.2, 47.5] |
| R1 volume | 13 | 6 | 16.1 [11.6, 36.9] | 24.1 [13.7, 37.6] | 49.2 [16.3, 61.8] | 11.3 [-36.9, 16.3] |
| R1 mass | 13 | 6 | 23.9 [5.2, 57.5] | 42.5 [16.1, 58.4] | 66.3 [54.0, 160.5] | 18.4 [-57.5, 23.9] |
| R1 kcal_e0 | 13 | 6 | 41.9 [3.9, 68.2] | 46.9 [15.4, 66.3] | 80.7 [43.1, 198.5] | 5.5 [-68.2, 41.9] |
| R1 kcal_e1 | 13 | 6 | 43.1 [3.9, 68.2] | 49.8 [15.4, 70.0] | 83.3 [43.1, 216.6] | 5.5 [-68.2, 47.5] |

### G2, masks sam, sensor ip

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| C1 volume | 13 | 6 | 11.9 [3.6, 20.8] | 15.0 [6.5, 22.0] | 32.1 [11.9, 35.9] | 10.4 [0.4, 16.8] |
| C1 mass | 13 | 6 | 17.5 [3.3, 38.2] | 30.7 [7.3, 45.6] | 63.6 [12.3, 134.3] | 6.1 [-28.9, 24.7] |
| C1 kcal_e0 | 13 | 6 | 17.5 [3.0, 58.6] | 37.3 [9.3, 55.2] | 70.2 [9.0, 168.5] | 3.0 [-58.6, 28.5] |
| C1 kcal_e1 | 13 | 6 | 17.5 [3.0, 58.6] | 40.0 [9.3, 59.3] | 76.1 [9.0, 184.8] | 3.0 [-58.6, 28.5] |
| C2 volume | 13 | 6 | 8.3 [3.4, 20.9] | 13.2 [5.8, 21.1] | 27.7 [8.3, 37.9] | 7.8 [-3.4, 12.8] |
| C2 mass | 13 | 6 | 15.6 [2.2, 35.2] | 29.1 [7.7, 42.6] | 63.4 [15.6, 125.7] | 2.2 [-28.9, 20.4] |
| C2 kcal_e0 | 13 | 6 | 14.8 [2.2, 59.9] | 35.5 [9.6, 53.2] | 69.1 [12.4, 158.6] | 0.7 [-59.9, 25.8] |
| C2 kcal_e1 | 13 | 6 | 14.8 [2.2, 59.9] | 38.1 [9.6, 56.3] | 71.3 [12.4, 174.3] | 0.7 [-59.9, 25.8] |
| R0 volume | 13 | 6 | 20.2 [12.4, 29.6] | 23.0 [13.1, 28.4] | 37.4 [21.3, 48.3] | 18.8 [5.4, 26.2] |
| R0 mass | 13 | 6 | 27.8 [1.7, 47.6] | 37.7 [7.6, 56.6] | 64.2 [18.8, 162.1] | 18.8 [-28.9, 38.5] |
| R0 kcal_e0 | 13 | 6 | 26.2 [5.5, 58.7] | 44.3 [11.5, 64.7] | 82.4 [18.8, 200.4] | 13.8 [-54.5, 37.3] |
| R0 kcal_e1 | 13 | 6 | 26.2 [5.5, 68.3] | 47.3 [11.5, 69.7] | 91.4 [18.8, 218.6] | 13.8 [-54.5, 37.3] |
| R1 volume | 13 | 6 | 20.2 [12.4, 29.6] | 23.0 [13.1, 28.4] | 37.4 [21.3, 48.3] | 18.8 [5.4, 26.2] |
| R1 mass | 13 | 6 | 27.8 [1.7, 47.6] | 37.7 [7.6, 56.6] | 64.2 [18.8, 162.1] | 18.8 [-28.9, 38.5] |
| R1 kcal_e0 | 13 | 6 | 26.2 [5.5, 58.7] | 44.3 [11.5, 64.7] | 82.4 [18.8, 200.4] | 13.8 [-54.5, 37.3] |
| R1 kcal_e1 | 13 | 6 | 26.2 [5.5, 68.3] | 47.3 [11.5, 69.7] | 91.4 [18.8, 218.6] | 13.8 [-54.5, 37.3] |

### G2, masks sam, sensor v3b

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| C1 volume | 13 | 6 | 7.5 [3.1, 15.2] | 12.9 [3.8, 20.8] | 36.1 [6.6, 38.3] | 6.2 [-5.5, 10.1] |
| C1 mass | 13 | 6 | 17.5 [12.3, 47.8] | 34.2 [15.9, 45.9] | 51.7 [35.3, 132.3] | 12.3 [-47.8, 17.5] |
| C1 kcal_e0 | 13 | 6 | 34.7 [9.0, 47.8] | 39.6 [14.9, 55.1] | 71.2 [39.0, 166.2] | 0.6 [-47.8, 34.7] |
| C1 kcal_e1 | 13 | 6 | 36.3 [9.0, 47.8] | 42.3 [14.9, 59.2] | 73.2 [39.0, 182.3] | 0.6 [-47.8, 36.3] |
| C2 volume | 13 | 6 | 6.3 [2.6, 13.0] | 10.5 [3.4, 15.4] | 26.3 [5.6, 34.5] | 5.6 [-2.8, 8.0] |
| C2 mass | 13 | 6 | 16.3 [12.9, 38.3] | 31.3 [15.1, 41.5] | 49.6 [28.3, 123.9] | 8.7 [-37.7, 15.2] |
| C2 kcal_e0 | 13 | 6 | 32.0 [9.6, 37.7] | 37.1 [14.0, 51.6] | 68.3 [35.2, 156.5] | -1.1 [-37.7, 32.0] |
| C2 kcal_e1 | 13 | 6 | 32.5 [9.6, 40.0] | 39.7 [14.0, 55.7] | 70.2 [35.2, 172.1] | -1.1 [-37.7, 32.5] |
| R0 volume | 13 | 6 | 17.0 [11.9, 29.5] | 24.1 [13.5, 37.1] | 49.9 [17.3, 63.0] | 12.6 [-29.5, 17.3] |
| R0 mass | 13 | 6 | 24.8 [5.1, 56.6] | 42.5 [16.5, 58.4] | 67.3 [52.5, 159.6] | 19.9 [-56.6, 24.8] |
| R0 kcal_e0 | 13 | 6 | 43.0 [3.8, 69.2] | 47.1 [15.9, 66.1] | 79.0 [43.9, 197.4] | 6.0 [-69.2, 43.0] |
| R0 kcal_e1 | 13 | 6 | 43.9 [3.8, 69.2] | 50.0 [15.9, 70.0] | 82.4 [43.9, 215.5] | 6.0 [-69.2, 48.4] |
| R1 volume | 13 | 6 | 17.0 [11.9, 29.5] | 24.1 [13.5, 37.1] | 49.9 [17.3, 63.0] | 12.6 [-29.5, 17.3] |
| R1 mass | 13 | 6 | 24.8 [5.1, 56.6] | 42.5 [16.5, 58.4] | 67.3 [52.5, 159.6] | 19.9 [-56.6, 24.8] |
| R1 kcal_e0 | 13 | 6 | 43.0 [3.8, 69.2] | 47.1 [15.9, 66.1] | 79.0 [43.9, 197.4] | 6.0 [-69.2, 43.0] |
| R1 kcal_e1 | 13 | 6 | 43.9 [3.8, 69.2] | 50.0 [15.9, 70.0] | 82.4 [43.9, 215.5] | 6.0 [-69.2, 48.4] |

### G1+G2, masks gt, sensor ip

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| C1 volume | 31 | 12 | 7.8 [4.6, 17.0] | 12.7 [6.7, 17.5] | 31.8 [12.1, 40.3] | 5.5 [-4.8, 13.8] |
| C1 mass | 31 | 12 | 14.1 [4.4, 18.5] | 19.5 [7.9, 29.9] | 39.7 [15.6, 67.6] | -0.3 [-10.7, 17.8] |
| C1 kcal_e0 | 31 | 12 | 16.9 [4.1, 24.0] | 25.0 [11.4, 36.1] | 58.1 [24.0, 70.1] | 2.8 [-22.7, 16.9] |
| C1 kcal_e1 | 31 | 12 | 14.1 [4.3, 22.5] | 25.1 [10.3, 37.9] | 58.1 [22.5, 78.4] | -0.4 [-14.1, 16.9] |
| C2 volume | 31 | 12 | 8.6 [7.3, 13.7] | 12.3 [7.8, 16.1] | 29.1 [10.3, 39.1] | 3.2 [-8.1, 10.9] |
| C2 mass | 31 | 12 | 15.0 [5.7, 19.5] | 19.2 [9.0, 28.1] | 36.8 [18.0, 68.2] | -3.4 [-12.9, 15.0] |
| C2 kcal_e0 | 31 | 12 | 14.9 [3.5, 26.0] | 24.0 [10.9, 34.4] | 59.0 [26.0, 70.2] | -0.5 [-24.9, 13.9] |
| C2 kcal_e1 | 31 | 12 | 14.9 [4.6, 20.4] | 24.7 [11.0, 36.2] | 59.0 [18.1, 72.6] | -3.4 [-16.5, 13.9] |
| R0 volume | 31 | 12 | 15.0 [8.9, 23.9] | 18.8 [10.3, 25.4] | 34.8 [20.4, 49.9] | 13.2 [5.8, 22.0] |
| R0 mass | 31 | 12 | 11.7 [7.3, 27.9] | 24.6 [10.4, 37.8] | 48.6 [17.2, 65.5] | 9.9 [-5.8, 26.7] |
| R0 kcal_e0 | 31 | 12 | 17.7 [14.0, 31.1] | 30.7 [16.5, 43.1] | 63.3 [32.6, 85.9] | 14.0 [-15.8, 25.3] |
| R0 kcal_e1 | 31 | 12 | 14.1 [7.9, 31.1] | 30.2 [13.6, 45.0] | 69.7 [32.3, 97.1] | 8.9 [-6.4, 25.3] |
| R1 volume | 31 | 12 | 15.0 [8.9, 23.9] | 18.8 [10.3, 25.4] | 34.8 [20.4, 49.9] | 13.2 [5.8, 22.0] |
| R1 mass | 31 | 12 | 11.7 [7.3, 27.9] | 24.6 [10.4, 37.8] | 48.6 [17.2, 65.5] | 9.9 [-5.8, 26.7] |
| R1 kcal_e0 | 31 | 12 | 17.7 [14.0, 31.1] | 30.7 [16.5, 43.1] | 63.3 [32.6, 85.9] | 14.0 [-15.8, 25.3] |
| R1 kcal_e1 | 31 | 12 | 14.1 [7.9, 31.1] | 30.2 [13.6, 45.0] | 69.7 [32.3, 97.1] | 8.9 [-6.4, 25.3] |

### G1+G2, masks gt, sensor v3b

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| C1 volume | 31 | 12 | 6.8 [5.5, 10.7] | 10.9 [6.8, 14.3] | 24.4 [12.4, 37.8] | 1.7 [-7.0, 6.0] |
| C1 mass | 31 | 12 | 14.2 [8.6, 19.6] | 21.5 [11.1, 30.2] | 45.9 [19.6, 52.3] | -3.4 [-16.4, 10.5] |
| C1 kcal_e0 | 31 | 12 | 14.2 [8.0, 33.5] | 26.4 [13.3, 37.0] | 48.4 [33.5, 77.0] | 0.3 [-29.2, 6.7] |
| C1 kcal_e1 | 31 | 12 | 14.2 [8.0, 26.1] | 26.6 [12.3, 38.4] | 48.4 [26.1, 77.0] | -1.7 [-21.3, 6.4] |
| C2 volume | 31 | 12 | 6.9 [3.7, 10.2] | 9.8 [5.9, 12.9] | 25.0 [8.7, 27.1] | -0.8 [-8.4, 5.5] |
| C2 mass | 31 | 12 | 14.3 [6.1, 19.5] | 20.5 [10.9, 28.5] | 39.7 [16.0, 51.1] | -5.4 [-17.4, 7.3] |
| C2 kcal_e0 | 31 | 12 | 12.8 [5.5, 31.9] | 25.1 [12.2, 35.4] | 43.4 [33.8, 74.7] | -1.4 [-31.1, 4.4] |
| C2 kcal_e1 | 31 | 12 | 12.8 [6.1, 29.6] | 25.7 [12.3, 36.8] | 43.4 [29.6, 74.7] | -5.5 [-23.4, 3.9] |
| R0 volume | 31 | 12 | 11.4 [7.8, 14.3] | 15.8 [10.5, 21.1] | 36.9 [20.8, 58.3] | 8.2 [-1.6, 12.3] |
| R0 mass | 31 | 12 | 18.4 [11.4, 23.5] | 26.1 [14.3, 36.6] | 57.5 [22.6, 68.2] | 2.4 [-14.7, 18.8] |
| R0 kcal_e0 | 31 | 12 | 21.4 [14.2, 30.8] | 31.5 [18.3, 42.8] | 68.2 [30.8, 82.6] | 5.5 [-23.2, 17.8] |
| R0 kcal_e1 | 31 | 12 | 18.4 [11.4, 30.8] | 31.0 [15.6, 44.3] | 68.2 [30.8, 83.5] | 3.5 [-14.7, 16.3] |
| R1 volume | 31 | 12 | 11.4 [7.8, 14.3] | 15.8 [10.5, 21.1] | 36.9 [20.8, 58.3] | 8.2 [-1.6, 12.3] |
| R1 mass | 31 | 12 | 18.4 [11.4, 23.5] | 26.1 [14.3, 36.6] | 57.5 [22.6, 68.2] | 2.4 [-14.7, 18.8] |
| R1 kcal_e0 | 31 | 12 | 21.4 [14.2, 30.8] | 31.5 [18.3, 42.8] | 68.2 [30.8, 82.6] | 5.5 [-23.2, 17.8] |
| R1 kcal_e1 | 31 | 12 | 18.4 [11.4, 30.8] | 31.0 [15.6, 44.3] | 68.2 [30.8, 83.5] | 3.5 [-14.7, 16.3] |

### G1+G2, masks sam, sensor ip

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| C1 volume | 31 | 12 | 7.6 [5.2, 15.5] | 12.2 [6.7, 16.8] | 30.5 [11.6, 40.1] | 5.1 [-5.8, 12.9] |
| C1 mass | 31 | 12 | 12.3 [4.6, 18.5] | 19.0 [7.6, 29.1] | 38.2 [16.1, 68.0] | -0.6 [-10.7, 16.9] |
| C1 kcal_e0 | 31 | 12 | 16.2 [3.2, 24.6] | 24.4 [10.8, 35.5] | 58.6 [24.6, 71.0] | 1.9 [-23.0, 16.2] |
| C1 kcal_e1 | 31 | 12 | 14.5 [3.8, 21.5] | 24.6 [9.8, 37.2] | 58.6 [20.6, 77.3] | -0.6 [-14.5, 16.2] |
| C2 volume | 31 | 12 | 9.6 [6.8, 12.1] | 12.0 [7.7, 15.8] | 27.7 [11.0, 39.4] | 2.7 [-9.2, 9.9] |
| C2 mass | 31 | 12 | 13.7 [5.2, 20.3] | 18.8 [8.8, 27.5] | 35.2 [16.0, 69.0] | -4.0 [-13.7, 13.5] |
| C2 kcal_e0 | 31 | 12 | 14.6 [3.6, 25.8] | 23.5 [10.4, 33.9] | 59.9 [25.8, 71.0] | -0.7 [-25.3, 13.2] |
| C2 kcal_e1 | 31 | 12 | 14.6 [4.6, 19.0] | 24.3 [10.7, 35.6] | 59.9 [19.0, 71.4] | -3.8 [-17.0, 13.2] |
| R0 volume | 31 | 12 | 15.4 [6.6, 23.7] | 18.1 [9.8, 24.4] | 34.9 [19.3, 48.7] | 14.6 [5.3, 20.2] |
| R0 mass | 31 | 12 | 12.2 [7.3, 27.8] | 24.0 [9.9, 37.0] | 47.6 [16.8, 64.8] | 9.4 [-2.4, 26.2] |
| R0 kcal_e0 | 31 | 12 | 17.9 [13.0, 31.9] | 30.2 [16.0, 42.6] | 58.7 [32.6, 85.3] | 12.2 [-15.8, 25.3] |
| R0 kcal_e1 | 31 | 12 | 13.8 [8.0, 31.9] | 29.7 [13.2, 44.5] | 68.3 [32.6, 96.5] | 8.7 [-6.4, 25.3] |
| R1 volume | 31 | 12 | 15.4 [6.6, 23.7] | 18.1 [9.8, 24.4] | 34.9 [19.3, 48.7] | 14.6 [5.3, 20.2] |
| R1 mass | 31 | 12 | 12.2 [7.3, 27.8] | 24.0 [9.9, 37.0] | 47.6 [16.8, 64.8] | 9.4 [-2.4, 26.2] |
| R1 kcal_e0 | 31 | 12 | 17.9 [13.0, 31.9] | 30.2 [16.0, 42.6] | 58.7 [32.6, 85.3] | 12.2 [-15.8, 25.3] |
| R1 kcal_e1 | 31 | 12 | 13.8 [8.0, 31.9] | 29.7 [13.2, 44.5] | 68.3 [32.6, 96.5] | 8.7 [-6.4, 25.3] |

### G1+G2, masks sam, sensor v3b

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| C1 volume | 31 | 12 | 7.1 [5.3, 8.5] | 10.6 [6.6, 13.9] | 25.5 [11.0, 37.2] | 2.4 [-6.1, 5.2] |
| C1 mass | 31 | 12 | 14.9 [7.2, 16.8] | 21.1 [10.8, 29.8] | 46.5 [16.7, 52.7] | -3.1 [-16.0, 10.9] |
| C1 kcal_e0 | 31 | 12 | 14.9 [7.6, 34.7] | 26.1 [13.2, 36.5] | 47.8 [35.5, 73.6] | 0.6 [-24.5, 7.1] |
| C1 kcal_e1 | 31 | 12 | 14.9 [7.2, 31.0] | 26.2 [12.2, 37.9] | 47.8 [31.0, 73.6] | -1.9 [-16.1, 7.0] |
| C2 volume | 31 | 12 | 6.7 [3.3, 8.9] | 9.8 [6.0, 12.7] | 25.1 [9.6, 28.3] | 1.5 [-8.7, 4.7] |
| C2 mass | 31 | 12 | 13.7 [6.0, 17.3] | 20.0 [10.5, 27.9] | 38.3 [16.6, 51.4] | -4.7 [-16.8, 7.7] |
| C2 kcal_e0 | 31 | 12 | 13.1 [4.8, 32.0] | 24.7 [12.0, 34.7] | 44.1 [32.4, 70.7] | -1.9 [-26.5, 4.0] |
| C2 kcal_e1 | 31 | 12 | 13.1 [6.0, 32.5] | 25.2 [11.9, 36.1] | 44.1 [32.4, 70.7] | -4.4 [-18.4, 3.3] |
| R0 volume | 31 | 12 | 12.6 [9.2, 15.3] | 15.9 [10.8, 21.0] | 29.5 [21.1, 59.3] | 9.2 [-3.2, 12.6] |
| R0 mass | 31 | 12 | 20.4 [10.2, 24.2] | 26.3 [14.5, 36.7] | 56.6 [23.0, 69.2] | 2.3 [-12.5, 20.1] |
| R0 kcal_e0 | 31 | 12 | 21.2 [13.3, 30.1] | 31.7 [18.5, 42.9] | 69.2 [30.1, 80.6] | 6.0 [-21.2, 17.2] |
| R0 kcal_e1 | 31 | 12 | 20.4 [10.2, 28.8] | 31.2 [15.9, 44.4] | 69.2 [28.6, 82.8] | 3.6 [-12.5, 16.0] |
| R1 volume | 31 | 12 | 12.6 [9.2, 15.3] | 15.9 [10.8, 21.0] | 29.5 [21.1, 59.3] | 9.2 [-3.2, 12.6] |
| R1 mass | 31 | 12 | 20.4 [10.2, 24.2] | 26.3 [14.5, 36.7] | 56.6 [23.0, 69.2] | 2.3 [-12.5, 20.1] |
| R1 kcal_e0 | 31 | 12 | 21.2 [13.3, 30.1] | 31.7 [18.5, 42.9] | 69.2 [30.1, 80.6] | 6.0 [-21.2, 17.2] |
| R1 kcal_e1 | 31 | 12 | 20.4 [10.2, 28.8] | 31.2 [15.9, 44.4] | 69.2 [28.6, 82.8] | 3.6 [-12.5, 16.0] |

### OL, masks gt, sensor ip

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| C1 volume | 1 | 1 (not assessed (fewer than 5 families)) | 6.1 [6.1, 6.1] | 6.1 [6.1, 6.1] | 6.1 [6.1, 6.1] | 6.1 [6.1, 6.1] |
| C2 volume | 1 | 1 (not assessed (fewer than 5 families)) | 2.6 [2.6, 2.6] | 2.6 [2.6, 2.6] | 2.6 [2.6, 2.6] | 2.6 [2.6, 2.6] |
| R0 volume | 1 | 1 (not assessed (fewer than 5 families)) | 17.5 [17.5, 17.5] | 17.5 [17.5, 17.5] | 17.5 [17.5, 17.5] | 17.5 [17.5, 17.5] |
| R1 volume | 1 | 1 (not assessed (fewer than 5 families)) | 17.5 [17.5, 17.5] | 17.5 [17.5, 17.5] | 17.5 [17.5, 17.5] | 17.5 [17.5, 17.5] |

### OL, masks gt, sensor v3b

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| C1 volume | 1 | 1 (not assessed (fewer than 5 families)) | 6.7 [6.7, 6.7] | 6.7 [6.7, 6.7] | 6.7 [6.7, 6.7] | -6.7 [-6.7, -6.7] |
| C2 volume | 1 | 1 (not assessed (fewer than 5 families)) | 11.2 [11.2, 11.2] | 11.2 [11.2, 11.2] | 11.2 [11.2, 11.2] | -11.2 [-11.2, -11.2] |
| R0 volume | 1 | 1 (not assessed (fewer than 5 families)) | 8.5 [8.5, 8.5] | 8.5 [8.5, 8.5] | 8.5 [8.5, 8.5] | 8.5 [8.5, 8.5] |
| R1 volume | 1 | 1 (not assessed (fewer than 5 families)) | 8.5 [8.5, 8.5] | 8.5 [8.5, 8.5] | 8.5 [8.5, 8.5] | 8.5 [8.5, 8.5] |

### OL, masks sam, sensor ip

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| C1 volume | 1 | 1 (not assessed (fewer than 5 families)) | 4.6 [4.6, 4.6] | 4.6 [4.6, 4.6] | 4.6 [4.6, 4.6] | 4.6 [4.6, 4.6] |
| C2 volume | 1 | 1 (not assessed (fewer than 5 families)) | 1.0 [1.0, 1.0] | 1.0 [1.0, 1.0] | 1.0 [1.0, 1.0] | 1.0 [1.0, 1.0] |
| R0 volume | 1 | 1 (not assessed (fewer than 5 families)) | 16.0 [16.0, 16.0] | 16.0 [16.0, 16.0] | 16.0 [16.0, 16.0] | 16.0 [16.0, 16.0] |
| R1 volume | 1 | 1 (not assessed (fewer than 5 families)) | 16.0 [16.0, 16.0] | 16.0 [16.0, 16.0] | 16.0 [16.0, 16.0] | 16.0 [16.0, 16.0] |

### OL, masks sam, sensor v3b

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| C1 volume | 1 | 1 (not assessed (fewer than 5 families)) | 10.1 [10.1, 10.1] | 10.1 [10.1, 10.1] | 10.1 [10.1, 10.1] | -10.1 [-10.1, -10.1] |
| C2 volume | 1 | 1 (not assessed (fewer than 5 families)) | 14.4 [14.4, 14.4] | 14.4 [14.4, 14.4] | 14.4 [14.4, 14.4] | -14.4 [-14.4, -14.4] |
| R0 volume | 1 | 1 (not assessed (fewer than 5 families)) | 4.5 [4.5, 4.5] | 4.5 [4.5, 4.5] | 4.5 [4.5, 4.5] | 4.5 [4.5, 4.5] |
| R1 volume | 1 | 1 (not assessed (fewer than 5 families)) | 4.5 [4.5, 4.5] | 4.5 [4.5, 4.5] | 4.5 [4.5, 4.5] | 4.5 [4.5, 4.5] |

### H3 paired: the function on C1 minus the function on R0 (negative = C1 better; words as in stage K1)

| group | masks | sensor | quantity | line | n obj | n fam | median APE C1 | median APE R0 | diff of medians [CI] | median of diffs [CI] | word |
|---|---|---|---|---|---|---|---|---|---|---|---|
| G1 | gt | ip | mass | primary | 18 | 7 | 7.8 | 9.5 | -1.7 [-8.4, 7.0] | -2.5 [-9.7, 6.0] | NO RESOLVABLE DIFFERENCE |
| G1 | gt | ip | kcal_e0 | primary | 18 | 7 | 14.6 | 16.4 | -1.8 [-12.1, 6.8] | -8.5 [-12.1, 6.3] | NO RESOLVABLE DIFFERENCE |
| G1 | gt | v3b | mass | primary | 18 | 7 | 10.5 | 14.7 | -4.2 [-9.9, 4.6] | -2.6 [-9.4, 6.6] | NO RESOLVABLE DIFFERENCE |
| G1 | gt | v3b | kcal_e0 | primary | 18 | 7 | 10.5 | 19.6 | -9.1 [-12.6, 5.9] | -4.8 [-9.5, 6.0] | NO RESOLVABLE DIFFERENCE |
| G1 | sam | ip | mass | primary | 18 | 7 | 8.0 | 9.2 | -1.2 [-8.3, 7.1] | -4.6 [-9.6, 5.6] | NO RESOLVABLE DIFFERENCE |
| G1 | sam | ip | kcal_e0 | primary | 18 | 7 | 14.7 | 16.2 | -1.5 [-12.4, 7.1] | -8.6 [-12.4, 6.0] | NO RESOLVABLE DIFFERENCE |
| G1 | sam | v3b | mass | primary | 18 | 7 | 10.6 | 13.3 | -2.8 [-11.6, 3.4] | -2.5 [-9.8, 3.6] | NO RESOLVABLE DIFFERENCE |
| G1 | sam | v3b | kcal_e0 | primary | 18 | 7 | 10.9 | 20.7 | -9.8 [-13.5, 3.3] | -5.3 [-10.3, 3.3] | NO RESOLVABLE DIFFERENCE |
| G2 | gt | ip | mass | primary | 13 | 6 | 18.5 | 26.7 | -8.2 [-15.0, 5.2] | -9.0 [-12.5, 2.0] | NO RESOLVABLE DIFFERENCE |
| G2 | gt | ip | kcal_e0 | primary | 13 | 6 | 17.8 | 26.7 | -8.9 [-12.8, 2.6] | -8.4 [-12.5, 1.3] | NO RESOLVABLE DIFFERENCE |
| G2 | gt | v3b | mass | primary | 13 | 6 | 18.1 | 23.9 | -5.7 [-13.9, 6.8] | -7.3 [-13.9, 3.6] | NO RESOLVABLE DIFFERENCE |
| G2 | gt | v3b | kcal_e0 | primary | 13 | 6 | 35.3 | 41.9 | -6.6 [-19.9, 4.8] | -5.7 [-11.9, 0.2] | NO RESOLVABLE DIFFERENCE |
| G2 | sam | ip | mass | primary | 13 | 6 | 17.5 | 27.8 | -10.3 [-13.8, 3.5] | -8.9 [-12.7, 3.2] | NO RESOLVABLE DIFFERENCE |
| G2 | sam | ip | kcal_e0 | primary | 13 | 6 | 17.5 | 26.2 | -8.7 [-12.7, 4.1] | -8.7 [-12.7, 2.1] | NO RESOLVABLE DIFFERENCE |
| G2 | sam | v3b | mass | primary | 13 | 6 | 17.5 | 24.8 | -7.3 [-17.2, 8.4] | -7.3 [-17.2, 3.4] | NO RESOLVABLE DIFFERENCE |
| G2 | sam | v3b | kcal_e0 | primary | 13 | 6 | 34.7 | 43.0 | -8.3 [-21.5, 5.2] | -7.0 [-11.7, 0.4] | NO RESOLVABLE DIFFERENCE |
| G1+G2 | gt | ip | mass | primary | 31 | 12 | 14.1 | 11.7 | 2.5 [-9.8, 6.3] | -8.3 [-9.6, 2.0] | DISAGREE |
| G1+G2 | gt | ip | kcal_e0 | primary | 31 | 12 | 16.9 | 17.7 | -0.8 [-11.4, 6.3] | -8.4 [-11.1, 1.6] | NO RESOLVABLE DIFFERENCE |
| G1+G2 | gt | v3b | mass | primary | 31 | 12 | 14.2 | 18.4 | -4.2 [-10.1, 3.3] | -5.7 [-10.4, 1.8] | NO RESOLVABLE DIFFERENCE |
| G1+G2 | gt | v3b | kcal_e0 | primary | 31 | 12 | 14.2 | 21.4 | -7.2 [-12.0, 5.9] | -5.7 [-7.8, -0.9] | NO RESOLVABLE DIFFERENCE |
| G1+G2 | sam | ip | mass | primary | 31 | 12 | 12.3 | 12.2 | 0.1 [-9.3, 6.2] | -8.6 [-9.4, 1.8] | DISAGREE |
| G1+G2 | sam | ip | kcal_e0 | primary | 31 | 12 | 16.2 | 17.9 | -1.7 [-11.9, 6.4] | -8.7 [-11.3, 1.4] | NO RESOLVABLE DIFFERENCE |
| G1+G2 | sam | v3b | mass | primary | 31 | 12 | 14.9 | 20.4 | -5.5 [-10.7, 3.3] | -6.6 [-11.7, 1.3] | NO RESOLVABLE DIFFERENCE |
| G1+G2 | sam | v3b | kcal_e0 | primary | 31 | 12 | 14.9 | 21.2 | -6.4 [-13.2, 3.1] | -6.1 [-8.4, -1.0] | NO RESOLVABLE DIFFERENCE |

## H4 Ranges (80 % nominal; covered = the true value lies inside [v exp(-h), v exp(h)])

| group | line | basis | quantity | source | h | n obj | n fam | covered | share % [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| G1 | primary | true volume | mass | shipped rule | 0.260 | 18 | 7 | 15 | 83.3 [62.5, 95.2] |
| G1 | primary | true volume | kcal_e0 | shipped rule | 0.395 | 18 | 7 | 16 | 88.9 [62.5, 100.0] |
| G1 | primary | true volume | kcal_e1 | shipped rule | 0.390 | 18 | 7 | 16 | 88.9 [62.5, 100.0] |
| G1 | with_suspect | true volume | mass | shipped rule | 0.260 | 27 | 10 | 19 | 70.4 [45.8, 90.0] |
| G1 | with_suspect | true volume | kcal_e0 | shipped rule | 0.395 | 27 | 10 | 21 | 77.8 [50.0, 96.7] |
| G1 | with_suspect | true volume | kcal_e1 | shipped rule | 0.390 | 27 | 10 | 21 | 77.8 [50.0, 96.7] |
| G2 | primary | true volume | mass | shipped rule | 0.260 | 13 | 6 | 9 | 69.2 [33.3, 91.7] |
| G2 | primary | true volume | kcal_e0 | shipped rule | 0.395 | 13 | 6 | 9 | 69.2 [33.3, 91.7] |
| G2 | primary | true volume | kcal_e1 | shipped rule | 0.390 | 13 | 6 | 9 | 69.2 [33.3, 91.7] |
| G2 | with_suspect | true volume | mass | shipped rule | 0.260 | 19 | 7 | 10 | 52.6 [21.4, 77.8] |
| G2 | with_suspect | true volume | kcal_e0 | shipped rule | 0.395 | 19 | 7 | 11 | 57.9 [26.7, 85.7] |
| G2 | with_suspect | true volume | kcal_e1 | shipped rule | 0.390 | 19 | 7 | 11 | 57.9 [26.7, 85.7] |
| G1+G2 | primary | true volume | mass | shipped rule | 0.260 | 31 | 12 | 24 | 77.4 [61.1, 92.9] |
| G1+G2 | primary | true volume | kcal_e0 | shipped rule | 0.395 | 31 | 12 | 25 | 80.6 [61.5, 95.5] |
| G1+G2 | primary | true volume | kcal_e1 | shipped rule | 0.390 | 31 | 12 | 25 | 80.6 [61.5, 95.5] |
| G1+G2 | with_suspect | true volume | mass | shipped rule | 0.260 | 46 | 16 | 29 | 63.0 [43.6, 80.6] |
| G1+G2 | with_suspect | true volume | kcal_e0 | shipped rule | 0.395 | 46 | 16 | 32 | 69.6 [48.8, 87.0] |
| G1+G2 | with_suspect | true volume | kcal_e1 | shipped rule | 0.390 | 46 | 16 | 32 | 69.6 [48.8, 87.0] |
| G1 | primary | C1 T0 gt ip | mass | shipped rule | 0.310 | 18 | 7 | 18 | 100.0 [100.0, 100.0] |
| G1 | primary | C1 T0 gt ip | kcal_e0 | shipped rule | 0.403 | 18 | 7 | 16 | 88.9 [62.5, 100.0] |
| G1 | primary | C1 T0 gt ip | kcal_e1 | shipped rule | 0.442 | 18 | 7 | 17 | 94.4 [81.2, 100.0] |
| G1 | primary | C1 T0 gt v3b | mass | shipped rule | 0.307 | 18 | 7 | 17 | 94.4 [83.3, 100.0] |
| G1 | primary | C1 T0 gt v3b | kcal_e0 | shipped rule | 0.407 | 18 | 7 | 15 | 83.3 [56.2, 100.0] |
| G1 | primary | C1 T0 gt v3b | kcal_e1 | shipped rule | 0.442 | 18 | 7 | 16 | 88.9 [62.5, 100.0] |
| G1 | with_suspect | C1 T0 gt ip | mass | shipped rule | 0.310 | 27 | 10 | 26 | 96.3 [88.5, 100.0] |
| G1 | with_suspect | C1 T0 gt ip | kcal_e0 | shipped rule | 0.403 | 27 | 10 | 25 | 92.6 [76.0, 100.0] |
| G1 | with_suspect | C1 T0 gt ip | kcal_e1 | shipped rule | 0.442 | 27 | 10 | 26 | 96.3 [88.0, 100.0] |
| G1 | with_suspect | C1 T0 gt v3b | mass | shipped rule | 0.307 | 27 | 10 | 25 | 92.6 [82.8, 100.0] |
| G1 | with_suspect | C1 T0 gt v3b | kcal_e0 | shipped rule | 0.407 | 27 | 10 | 24 | 88.9 [70.4, 100.0] |
| G1 | with_suspect | C1 T0 gt v3b | kcal_e1 | shipped rule | 0.442 | 27 | 10 | 25 | 92.6 [76.0, 100.0] |
| G2 | primary | C1 T0 gt ip | mass | shipped rule | 0.310 | 13 | 6 | 8 | 61.5 [33.3, 91.7] |
| G2 | primary | C1 T0 gt ip | kcal_e0 | shipped rule | 0.403 | 13 | 6 | 9 | 69.2 [33.3, 91.7] |
| G2 | primary | C1 T0 gt ip | kcal_e1 | shipped rule | 0.442 | 13 | 6 | 9 | 69.2 [33.3, 91.7] |
| G2 | primary | C1 T0 gt v3b | mass | shipped rule | 0.307 | 13 | 6 | 7 | 53.8 [16.7, 83.3] |
| G2 | primary | C1 T0 gt v3b | kcal_e0 | shipped rule | 0.407 | 13 | 6 | 8 | 61.5 [16.7, 83.3] |
| G2 | primary | C1 T0 gt v3b | kcal_e1 | shipped rule | 0.442 | 13 | 6 | 8 | 61.5 [16.7, 83.3] |
| G2 | with_suspect | C1 T0 gt ip | mass | shipped rule | 0.310 | 19 | 7 | 10 | 52.6 [25.0, 83.3] |
| G2 | with_suspect | C1 T0 gt ip | kcal_e0 | shipped rule | 0.403 | 19 | 7 | 12 | 63.2 [38.9, 86.7] |
| G2 | with_suspect | C1 T0 gt ip | kcal_e1 | shipped rule | 0.442 | 19 | 7 | 12 | 63.2 [38.9, 86.7] |
| G2 | with_suspect | C1 T0 gt v3b | mass | shipped rule | 0.307 | 19 | 7 | 9 | 47.4 [17.6, 76.0] |
| G2 | with_suspect | C1 T0 gt v3b | kcal_e0 | shipped rule | 0.407 | 19 | 7 | 11 | 57.9 [30.8, 80.0] |
| G2 | with_suspect | C1 T0 gt v3b | kcal_e1 | shipped rule | 0.442 | 19 | 7 | 11 | 57.9 [30.8, 80.0] |
| G1+G2 | primary | C1 T0 gt ip | mass | shipped rule | 0.310 | 31 | 12 | 26 | 83.9 [70.6, 100.0] |
| G1+G2 | primary | C1 T0 gt ip | kcal_e0 | shipped rule | 0.403 | 31 | 12 | 25 | 80.6 [61.5, 95.5] |
| G1+G2 | primary | C1 T0 gt ip | kcal_e1 | shipped rule | 0.442 | 31 | 12 | 26 | 83.9 [70.4, 96.2] |
| G1+G2 | primary | C1 T0 gt v3b | mass | shipped rule | 0.307 | 31 | 12 | 24 | 77.4 [60.6, 96.3] |
| G1+G2 | primary | C1 T0 gt v3b | kcal_e0 | shipped rule | 0.407 | 31 | 12 | 23 | 74.2 [52.4, 88.6] |
| G1+G2 | primary | C1 T0 gt v3b | kcal_e1 | shipped rule | 0.442 | 31 | 12 | 24 | 77.4 [55.6, 92.3] |
| G1+G2 | with_suspect | C1 T0 gt ip | mass | shipped rule | 0.310 | 46 | 16 | 36 | 78.3 [62.3, 94.3] |
| G1+G2 | with_suspect | C1 T0 gt ip | kcal_e0 | shipped rule | 0.403 | 46 | 16 | 37 | 80.4 [64.7, 94.0] |
| G1+G2 | with_suspect | C1 T0 gt ip | kcal_e1 | shipped rule | 0.442 | 46 | 16 | 38 | 82.6 [69.0, 95.0] |
| G1+G2 | with_suspect | C1 T0 gt v3b | mass | shipped rule | 0.307 | 46 | 16 | 34 | 73.9 [57.1, 91.9] |
| G1+G2 | with_suspect | C1 T0 gt v3b | kcal_e0 | shipped rule | 0.407 | 46 | 16 | 35 | 76.1 [59.5, 89.6] |
| G1+G2 | with_suspect | C1 T0 gt v3b | kcal_e1 | shipped rule | 0.442 | 46 | 16 | 36 | 78.3 [61.8, 91.8] |

run.json carries the time of the run and is the only file that is not byte-identical between two runs.
