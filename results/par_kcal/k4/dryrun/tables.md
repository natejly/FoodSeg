# development stand-ins, not held out

This is a dry run: development stand-ins, not held out.  It is not a result about any held-out object.

APE = 100 |predicted / true - 1| in percent; signed = 100 (predicted / true - 1).  Intervals: 95 % percentile bootstrap over whole families (families by SPLIT_v2.json), 10000 resamples, numpy.random.default_rng(20261205), a fresh generator per cell.  A cell with fewer than 5 families is printed with its numbers and marked as not assessed (no word).  Primary lines leave out mass_suspect objects; the second line holds them.  kcal truth = the sheet kcal, the dataset's own FNDDS code times the weight: every kcal figure is agreement with that table.

## Primary endpoints (named in the freeze text, 4.4)

| endpoint | what | value | n | n fam |
|---|---|---|---|---|
| P1 | H1: median APE of the mass at true volume, DEV, primary line (no mass_suspect object) | 10.6 [7.5, 13.9] | 166 | 36 |
| P2 (ip) | H3: median APE of kcal E0 with arm C1 at T0, ground-truth masks, DEV, primary line, each sensor | 20.9 [17.2, 35.1] | 19 | 9 |
| P2 (v3b) | H3: median APE of kcal E0 with arm C1 at T0, ground-truth masks, DEV, primary line, each sensor | 22.0 [11.9, 36.5] | 19 | 9 |
| P3 | H4: coverage of the 80 % mass range at true volume, DEV, primary line | 80.7 % [71.1, 88.9] (134 of 166; h 0.260) | 166 | 36 |

P1 near the development figure of 10.6 with a wide interval; P3 between 65 and 90 % (planner's expectation, freeze text 4.4, for the record)

Reference from development, next to P1: NEW FOOD, S, 10.6 [7.5, 13.9] (stage K1, 166 primary objects, 36 families).

## H1 New food at true volume (truth only)

### DEV: mass by the function at true volume and true name

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 166 | 36 | 10.6 [7.5, 13.9] | 13.6 [11.0, 16.4] | 29.7 [27.1, 33.5] | -1.8 [-9.1, 1.6] |
| all objects (with suspect) | 184 | 37 | 11.7 [8.9, 14.8] | 16.2 [12.8, 20.6] | 31.4 [27.6, 35.4] | -2.4 [-10.0, 1.3] |
| shipped kind pieces | 99 | 21 | 14.7 [11.1, 20.4] | 17.2 [14.6, 20.3] | 32.0 [27.5, 36.1] | -2.4 [-12.6, 6.9] |
| shipped kind pieces (with suspect) | 105 | 21 | 14.7 [11.7, 19.4] | 18.1 [15.9, 20.6] | 34.5 [29.0, 40.4] | -3.1 [-12.3, 6.9] |
| shipped kind pile | 8 | 4 (not assessed (fewer than 5 families)) | 18.8 [11.9, 31.0] | 19.3 [10.6, 27.8] | 31.0 [15.9, 31.1] | -18.8 [-31.0, 11.9] |
| shipped kind pile (with suspect) | 14 | 5 | 25.7 [11.9, 31.2] | 22.3 [11.8, 27.3] | 31.6 [17.6, 33.4] | -25.7 [-31.2, -2.6] |
| shipped kind puree | 7 | 1 (not assessed (fewer than 5 families)) | 4.8 [4.8, 4.8] | 7.8 [7.8, 7.8] | 14.4 [14.4, 14.4] | 2.8 [2.8, 2.8] |
| shipped kind single | 32 | 7 | 2.0 [0.8, 4.1] | 3.5 [2.0, 5.9] | 6.4 [4.8, 14.7] | 0.3 [-0.7, 2.0] |
| shipped kind single (with suspect) | 36 | 7 | 2.5 [1.4, 4.8] | 13.0 [2.6, 32.8] | 10.4 [6.4, 163.8] | 0.6 [-0.7, 2.1] |
| shipped kind solid | 20 | 3 (not assessed (fewer than 5 families)) | 11.1 [4.9, 15.5] | 11.1 [5.2, 14.9] | 18.2 [10.2, 19.6] | -11.1 [-15.5, -4.6] |
| shipped kind solid (with suspect) | 22 | 3 (not assessed (fewer than 5 families)) | 11.7 [5.3, 15.5] | 11.6 [7.7, 14.9] | 18.7 [16.0, 19.6] | -11.1 [-15.5, -4.6] |

### DEV: kcal per 100 g, shipped lookup E0

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 164 | 36 | 8.2 [3.2, 12.8] | 11.0 [7.2, 15.3] | 24.8 [18.3, 48.5] | 0.0 [-8.2, 0.0] |
| all objects (with suspect) | 182 | 37 | 7.0 [2.3, 11.5] | 10.3 [6.6, 14.5] | 24.6 [14.8, 48.5] | 0.0 [-8.2, 0.0] |
| shipped kind pieces | 98 | 21 | 5.1 [0.0, 10.3] | 7.7 [4.7, 10.8] | 21.5 [12.8, 21.7] | 0.0 [-3.0, 0.0] |
| shipped kind pieces (with suspect) | 104 | 21 | 4.2 [0.0, 10.0] | 7.5 [4.5, 10.7] | 21.5 [12.8, 21.7] | 0.0 [-1.5, 0.0] |
| shipped kind pile | 8 | 4 (not assessed (fewer than 5 families)) | 8.6 [0.0, 11.2] | 8.5 [2.9, 14.1] | 14.6 [8.6, 22.5] | -8.6 [-11.2, 8.6] |
| shipped kind pile (with suspect) | 14 | 5 | 0.0 [0.0, 11.2] | 4.9 [0.5, 12.3] | 10.5 [0.0, 22.5] | 0.0 [-11.2, 0.0] |
| shipped kind puree | 7 | 1 (not assessed (fewer than 5 families)) | 53.5 [53.5, 53.5] | 50.7 [50.7, 50.7] | 57.5 [57.5, 57.5] | -53.5 [-53.5, -53.5] |
| shipped kind single | 31 | 7 | 8.2 [0.0, 14.8] | 8.6 [3.9, 14.5] | 14.8 [8.2, 41.6] | -4.7 [-8.2, 0.0] |
| shipped kind single (with suspect) | 35 | 7 | 5.1 [0.0, 14.8] | 8.2 [3.6, 14.0] | 14.8 [8.2, 25.5] | -4.7 [-11.5, 0.0] |
| shipped kind solid | 20 | 3 (not assessed (fewer than 5 families)) | 20.5 [11.5, 27.0] | 17.3 [11.5, 22.6] | 27.0 [11.5, 27.0] | -11.5 [-22.6, 27.0] |
| shipped kind solid (with suspect) | 22 | 3 (not assessed (fewer than 5 families)) | 17.3 [11.5, 27.0] | 16.9 [11.8, 22.6] | 26.8 [12.5, 27.0] | -11.5 [-22.6, 27.0] |

### DEV: kcal per 100 g, FNDDS-only lookup E1 (secondary)

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 164 | 36 | 2.4 [0.0, 8.1] | 12.8 [6.1, 21.0] | 47.4 [19.5, 76.8] | 0.0 [0.0, 0.0] |
| all objects (with suspect) | 182 | 37 | 1.2 [0.0, 7.0] | 11.8 [5.5, 19.7] | 44.7 [18.8, 76.8] | 0.0 [0.0, 0.0] |
| shipped kind pieces | 98 | 21 | 1.5 [0.0, 5.3] | 6.4 [3.4, 9.8] | 21.5 [11.3, 21.7] | 0.0 [0.0, 0.0] |
| shipped kind pieces (with suspect) | 104 | 21 | 1.2 [0.0, 5.3] | 6.3 [3.2, 9.7] | 21.5 [10.3, 21.7] | 0.0 [0.0, 0.0] |
| shipped kind pile | 8 | 4 (not assessed (fewer than 5 families)) | 0.0 [0.0, 52.2] | 14.9 [0.0, 41.5] | 54.1 [0.0, 58.3] | 0.0 [-52.2, 8.6] |
| shipped kind pile (with suspect) | 14 | 5 | 0.0 [0.0, 52.2] | 8.5 [0.0, 33.2] | 39.2 [0.0, 58.3] | 0.0 [-52.2, 0.0] |
| shipped kind puree | 7 | 1 (not assessed (fewer than 5 families)) | 53.5 [53.5, 53.5] | 50.7 [50.7, 50.7] | 57.5 [57.5, 57.5] | -53.5 [-53.5, -53.5] |
| shipped kind single | 31 | 7 | 0.0 [0.0, 2.4] | 6.9 [0.1, 19.2] | 44.7 [0.0, 56.6] | 0.0 [0.0, 0.0] |
| shipped kind single (with suspect) | 35 | 7 | 0.0 [0.0, 0.0] | 6.1 [0.1, 17.6] | 28.9 [0.0, 49.5] | 0.0 [0.0, 0.0] |
| shipped kind solid | 20 | 3 (not assessed (fewer than 5 families)) | 27.0 [11.5, 77.5] | 39.2 [11.5, 77.5] | 78.1 [11.5, 78.1] | -11.5 [-77.5, 27.0] |
| shipped kind solid (with suspect) | 22 | 3 (not assessed (fewer than 5 families)) | 20.6 [11.5, 77.5] | 36.8 [11.8, 77.5] | 78.1 [12.5, 78.1] | -11.5 [-77.5, 27.0] |

### DEV: kcal at true volume, E0

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 164 | 36 | 16.0 [11.9, 22.8] | 20.2 [16.2, 24.5] | 40.1 [34.9, 50.3] | -7.6 [-15.4, -2.7] |
| all objects (with suspect) | 182 | 37 | 16.1 [13.0, 23.7] | 22.2 [17.7, 27.0] | 40.9 [35.2, 53.3] | -7.8 [-15.2, -3.6] |
| shipped kind pieces | 98 | 21 | 17.9 [11.1, 25.0] | 20.7 [16.6, 25.0] | 39.3 [33.6, 43.8] | -6.8 [-12.5, 8.9] |
| shipped kind pieces (with suspect) | 104 | 21 | 17.9 [11.5, 25.2] | 21.2 [17.3, 25.2] | 40.8 [34.5, 48.7] | -6.8 [-11.9, 6.9] |
| shipped kind pile | 8 | 4 (not assessed (fewer than 5 families)) | 28.7 [15.9, 36.9] | 26.2 [13.8, 35.0] | 37.7 [21.6, 39.3] | -27.5 [-36.9, 21.6] |
| shipped kind pile (with suspect) | 14 | 5 | 31.4 [15.9, 36.9] | 26.3 [17.7, 32.6] | 37.0 [26.9, 39.3] | -31.4 [-36.9, -6.0] |
| shipped kind puree | 7 | 1 (not assessed (fewer than 5 families)) | 53.1 [53.1, 53.1] | 49.2 [49.2, 49.2] | 56.9 [56.9, 56.9] | -53.1 [-53.1, -53.1] |
| shipped kind single | 31 | 7 | 7.0 [3.9, 13.6] | 9.8 [5.9, 14.7] | 16.1 [8.2, 41.1] | -4.7 [-8.4, 0.8] |
| shipped kind single (with suspect) | 35 | 7 | 7.1 [5.3, 14.4] | 18.8 [6.8, 37.9] | 29.6 [13.6, 163.8] | -4.7 [-7.3, 3.3] |
| shipped kind solid | 20 | 3 (not assessed (fewer than 5 families)) | 17.9 [14.3, 33.6] | 21.7 [13.6, 33.5] | 33.9 [18.2, 35.4] | -17.9 [-33.6, 7.3] |
| shipped kind solid (with suspect) | 22 | 3 (not assessed (fewer than 5 families)) | 17.9 [14.3, 33.6] | 21.1 [14.0, 33.5] | 33.8 [18.4, 35.4] | -17.9 [-33.6, 7.3] |

### DEV: kcal at true volume, E1 (secondary)

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| all objects | 164 | 36 | 17.0 [10.7, 25.1] | 22.8 [16.5, 30.3] | 53.7 [35.4, 80.6] | -4.0 [-14.7, 1.6] |
| all objects (with suspect) | 182 | 37 | 17.4 [11.7, 25.3] | 24.5 [18.1, 31.9] | 54.4 [36.9, 80.6] | -4.6 [-14.9, 1.3] |
| shipped kind pieces | 98 | 21 | 18.2 [12.6, 24.7] | 20.6 [16.9, 24.7] | 39.3 [30.9, 43.8] | -4.2 [-12.2, 9.0] |
| shipped kind pieces (with suspect) | 104 | 21 | 18.2 [12.6, 24.9] | 21.1 [17.6, 24.9] | 40.8 [33.5, 48.7] | -4.2 [-11.7, 8.7] |
| shipped kind pile | 8 | 4 (not assessed (fewer than 5 families)) | 30.3 [15.9, 56.6] | 32.1 [13.8, 51.5] | 59.8 [21.6, 67.4] | -30.3 [-56.6, 21.6] |
| shipped kind pile (with suspect) | 14 | 5 | 31.0 [15.9, 56.6] | 29.7 [18.4, 45.9] | 49.7 [31.0, 67.4] | -31.0 [-56.6, -6.0] |
| shipped kind puree | 7 | 1 (not assessed (fewer than 5 families)) | 53.1 [53.1, 53.1] | 49.2 [49.2, 49.2] | 56.9 [56.9, 56.9] | -53.1 [-53.1, -53.1] |
| shipped kind single | 31 | 7 | 2.0 [0.8, 6.5] | 9.6 [2.6, 22.6] | 47.7 [5.6, 52.0] | 0.8 [-0.5, 4.7] |
| shipped kind single (with suspect) | 35 | 7 | 3.1 [1.3, 8.1] | 18.6 [3.9, 40.3] | 49.1 [6.8, 163.8] | 0.9 [-0.5, 5.7] |
| shipped kind solid | 20 | 3 (not assessed (fewer than 5 families)) | 17.9 [14.3, 80.7] | 40.6 [13.6, 80.6] | 80.7 [18.2, 81.2] | -17.9 [-80.7, 7.3] |
| shipped kind solid (with suspect) | 22 | 3 (not assessed (fewer than 5 families)) | 17.9 [14.3, 80.7] | 38.3 [14.0, 80.6] | 80.7 [18.4, 81.2] | -17.9 [-80.7, 7.3] |

### Per category (primary objects; bias = geometric-mean ratio predicted / true minus 1, percent)

| group | category | n | n suspect | kinds | true density (gmean) | S density (gmean) | mass bias % | median mass APE | kcal/100 g bias E0 % | kcal/100 g bias E1 % |
|---|---|---|---|---|---|---|---|---|---|---|
| DEV | Apple | 6 | 1 | single | 0.849 | 0.850 | 0.1 | 1.6 | -14.8 | 0.0 |
| DEV | Banana | 7 | 0 | single | 0.954 | 0.980 | 2.7 | 1.4 | -8.2 | 0.0 |
| DEV | Breaded_Fish | 7 | 2 | solid | 0.758 | 0.739 | -2.5 | 4.9 | -11.5 | -11.5 |
| DEV | Broccoli | 7 | 0 | pieces | 0.593 | 0.659 | 11.2 | 7.0 | -12.8 | 0.0 |
| DEV | Burger | 5 | 1 | pieces | 0.519 | 0.571 | 10.0 | 9.0 | 3.6 | 3.6 |
| DEV | Cake | 4 | 0 | pieces | 0.676 | 0.415 | -38.6 | 38.9 | -18.8 | -18.8 |
| DEV | Carrot | 4 | 2 | single | 1.008 | 1.050 | 4.1 | 4.3 | 1.3 | 1.3 |
| DEV | Cinnamon_Roll | 6 | 1 | pieces | 0.391 | 0.433 | 10.7 | 10.6 | 21.5 | 21.5 |
| DEV | Cookies | 5 | 0 | pieces | 0.765 | 0.600 | -21.5 | 21.0 | 4.8 | 4.8 |
| DEV | Corn dog | 5 | 0 | pieces | 0.687 | 0.800 | 16.5 | 14.5 | 0.0 | 0.0 |
| DEV | Corn_Stick | 0 | 6 | pile |  |  |  |  |  |  |
| DEV | Crab cake | 4 | 0 | pieces | 0.797 | 1.000 | 25.5 | 28.5 | -1.9 | -1.9 |
| DEV | Croissant | 4 | 1 | pieces | 0.267 | 0.250 | -6.5 | 5.8 | 0.0 | 0.0 |
| DEV | Doughnut | 6 | 0 | pieces | 0.434 | 0.433 | -0.2 | 14.1 | 3.5 | 3.5 |
| DEV | Falafel | 4 | 1 | pieces | 0.884 | 0.800 | -9.5 | 9.2 | 0.0 | 0.0 |
| DEV | Kiwi | 4 | 1 | single | 1.010 | 1.000 | -1.0 | 0.7 | -4.7 | 0.0 |
| DEV | Lasagna | 1 | 0 | pile | 0.853 | 0.955 | 11.9 | 11.9 | 8.6 | 8.6 |
| DEV | Lobster | 2 | 0 | pile | 0.611 | 0.571 | -6.5 | 9.9 | 0.0 | 0.0 |
| DEV | Mango | 5 | 0 | single | 0.981 | 1.000 | 1.9 | 0.8 | 0.0 | 0.0 |
| DEV | Meatloaf | 5 | 0 | solid | 1.085 | 0.922 | -15.0 | 15.5 | 16.1 | 16.1 |
| DEV | Melons | 6 | 0 | pieces | 0.884 | 0.676 | -23.6 | 27.6 | -0.6 | -0.6 |
| DEV | Muffin | 5 | 0 | pieces | 0.539 | 0.400 | -25.8 | 31.7 | -4.1 | -4.1 |
| DEV | Omelet | 7 | 0 | puree | 0.904 | 0.930 | 2.9 | 4.8 | -51.3 | -51.3 |
| DEV | Onion | 3 | 2 | pieces | 0.919 | 0.676 | -26.4 | 27.0 | 0.0 | 0.0 |
| DEV | Pancake | 5 | 0 | pieces | 0.521 | 0.433 | -16.9 | 14.8 | 6.7 | 6.7 |
| DEV | Pasta_mixed_dishes | 2 | 0 | pile | 0.800 | 0.675 | -15.6 | 15.4 | -17.1 | -55.4 |
| DEV | Pie | 6 | 0 | pieces | 0.810 | 0.790 | -2.5 | 11.0 | -5.3 | -5.3 |
| DEV | Pizza | 3 | 0 | pieces | 0.523 | 0.550 | 5.2 | 23.7 | 5.8 | 5.8 |
| DEV | Salmon_Grill | 8 | 0 | solid | 1.062 | 0.913 | -14.0 | 13.8 | -22.7 | -77.5 |
| DEV | Sausages | 3 | 0 | single | 1.073 | 1.000 | -6.8 | 4.9 | 17.1 | 17.1 |
| DEV | Strawberry | 3 | 0 | pile | 0.878 | 0.609 | -30.6 | 31.0 | -8.6 | 0.0 |
| DEV | Sweet Potato | 3 | 0 | single | 1.060 | 1.100 | 3.8 | 2.6 | 13.2 | 44.7 |
| DEV | Tofu | 4 | 0 | pieces | 0.892 | 1.048 | 17.5 | 15.6 | 0.0 | 0.0 |
| DEV | Tomato_slice | 4 | 0 | pieces | 1.013 | 0.761 | -24.9 | 26.3 | -10.0 | 0.0 |
| DEV | Tortilla | 2 | 0 | pieces | 0.442 | 0.500 | 13.2 | 14.0 | -7.5 | -7.5 |
| DEV | Waffle | 6 | 0 | pieces | 0.464 | 0.433 | -6.7 | 12.3 | -2.3 | -2.3 |
| DEV | Yeast_bread | 5 | 0 | pieces | 0.324 | 0.280 | -13.5 | 13.3 | 0.0 | 0.8 |

## H2 Seen-food confirmation (descriptive only)

Development stand-ins (the last three primary objects of the four largest categories are scored; the others build the rows).  descriptive only: four categories cannot carry a family interval (no interval, no word).  Frozen t2 0.0216, s2 0.0152.

| key | n (rows) | d_row | d_S | m | w | d_shrunk |
|---|---|---|---|---|---|---|
| Banana | 4 | 0.9399 | 0.9800 | -0.0418 | 0.8506 | 0.9458 |
| Breaded_Fish | 4 | 0.7444 | 0.7395 | 0.0066 | 0.8506 | 0.7436 |
| Broccoli | 4 | 0.6207 | 0.6590 | -0.0599 | 0.8506 | 0.6263 |
| Salmon_Grill | 5 | 1.0778 | 0.9135 | 0.1653 | 0.8768 | 1.0560 |

| line | n objects | median APE dsh | median APE d | median APE s | n improve dsh / equal / worse | n improve d / equal / worse | median of diffs dsh-s | median of diffs d-s |
|---|---|---|---|---|---|---|---|---|
| primary | 12 | 3.1 | 4.1 | 7.3 | 9 / 0 / 3 | 9 / 0 / 3 | -2.3 | -1.3 |
| with_suspect | 12 | 3.1 | 4.1 | 7.3 | 9 / 0 / 3 | 9 / 0 / 3 | -2.3 | -1.3 |

## H3 Pipeline volumes (rung B, capture T0; primary line shown, the line with suspect objects is in h3_cells.csv)

### DEV, masks gt, sensor ip

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| C1 volume | 20 | 9 | 5.7 [1.9, 28.4] | 10.9 [4.1, 20.1] | 35.5 [7.1, 38.4] | 1.9 [-1.5, 28.4] |
| C1 mass | 20 | 9 | 14.1 [6.0, 33.8] | 20.5 [11.9, 30.4] | 45.3 [29.0, 48.1] | -5.9 [-15.6, 33.8] |
| C1 kcal_e0 | 19 | 9 | 20.9 [17.2, 35.1] | 23.3 [17.4, 29.1] | 38.2 [28.0, 45.2] | -12.6 [-24.0, 17.2] |
| C1 kcal_e1 | 19 | 9 | 29.0 [9.9, 45.2] | 26.4 [16.4, 36.9] | 48.5 [30.3, 55.7] | -6.0 [-15.6, 42.4] |
| C2 volume | 20 | 9 | 4.2 [1.8, 25.2] | 10.4 [4.1, 18.6] | 31.2 [9.1, 35.2] | -0.3 [-5.3, 25.2] |
| C2 mass | 20 | 9 | 16.1 [7.7, 30.7] | 20.7 [12.4, 29.5] | 41.4 [30.0, 46.5] | -8.6 [-16.8, 30.5] |
| C2 kcal_e0 | 19 | 9 | 22.1 [17.9, 36.5] | 23.5 [17.9, 29.5] | 38.1 [26.2, 46.5] | -17.9 [-25.1, 13.8] |
| C2 kcal_e1 | 19 | 9 | 30.5 [12.8, 41.0] | 26.1 [17.3, 34.8] | 45.1 [32.0, 50.7] | -7.9 [-17.9, 39.2] |
| R0 volume | 20 | 9 | 11.7 [9.3, 38.3] | 17.5 [9.6, 28.8] | 46.7 [16.3, 49.3] | 11.7 [8.7, 38.3] |
| R0 mass | 20 | 9 | 18.6 [6.3, 44.1] | 22.4 [12.0, 36.0] | 52.9 [24.3, 60.9] | 2.7 [-11.9, 44.1] |
| R0 kcal_e0 | 19 | 9 | 25.6 [14.5, 34.3] | 24.3 [16.5, 32.1] | 40.4 [34.1, 52.3] | -1.3 [-20.7, 34.0] |
| R0 kcal_e1 | 19 | 9 | 24.0 [3.8, 52.3] | 28.1 [13.3, 44.6] | 63.0 [28.6, 71.8] | 0.3 [-11.9, 52.3] |
| R1 volume | 20 | 9 | 11.7 [9.3, 38.3] | 17.5 [9.6, 28.8] | 46.7 [16.3, 49.3] | 11.7 [8.7, 38.3] |
| R1 mass | 20 | 9 | 18.6 [6.3, 44.1] | 22.4 [12.0, 36.0] | 52.9 [24.3, 60.9] | 2.7 [-11.9, 44.1] |
| R1 kcal_e0 | 19 | 9 | 25.6 [14.5, 34.3] | 24.3 [16.5, 32.1] | 40.4 [34.1, 52.3] | -1.3 [-20.7, 34.0] |
| R1 kcal_e1 | 19 | 9 | 24.0 [3.8, 52.3] | 28.1 [13.3, 44.6] | 63.0 [28.6, 71.8] | 0.3 [-11.9, 52.3] |

### DEV, masks gt, sensor v3b

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| C1 volume | 20 | 9 | 4.8 [2.3, 9.9] | 8.5 [3.7, 15.2] | 22.8 [6.4, 42.1] | 1.2 [-2.3, 9.9] |
| C1 mass | 20 | 9 | 16.2 [7.2, 34.5] | 19.5 [11.9, 27.5] | 36.9 [28.6, 47.6] | -5.5 [-23.0, 18.4] |
| C1 kcal_e0 | 19 | 9 | 22.0 [11.9, 36.5] | 22.6 [15.8, 30.7] | 41.0 [25.8, 47.6] | -13.1 [-30.7, 10.7] |
| C1 kcal_e1 | 19 | 9 | 23.2 [9.2, 36.5] | 25.4 [15.7, 36.4] | 48.9 [35.6, 61.0] | -6.2 [-23.0, 27.0] |
| C2 volume | 20 | 9 | 4.6 [2.8, 11.1] | 8.7 [4.0, 15.2] | 22.5 [7.1, 39.3] | -1.9 [-4.6, 11.1] |
| C2 mass | 20 | 9 | 18.1 [7.4, 33.8] | 20.1 [12.6, 27.9] | 38.6 [29.1, 44.7] | -8.0 [-22.7, 19.7] |
| C2 kcal_e0 | 19 | 9 | 21.4 [14.4, 38.2] | 23.2 [16.7, 31.0] | 41.8 [25.1, 44.7] | -16.5 [-30.4, 10.5] |
| C2 kcal_e1 | 19 | 9 | 24.5 [12.3, 38.6] | 25.7 [17.0, 35.1] | 45.4 [35.4, 55.4] | -7.9 [-22.7, 26.7] |
| R0 volume | 20 | 9 | 10.5 [8.2, 15.7] | 13.6 [9.4, 20.0] | 23.7 [12.9, 50.8] | 10.4 [6.0, 15.7] |
| R0 mass | 20 | 9 | 21.0 [9.5, 25.9] | 20.6 [13.9, 28.4] | 39.0 [26.1, 56.7] | 5.4 [-23.8, 20.3] |
| R0 kcal_e0 | 19 | 9 | 19.9 [6.5, 36.1] | 21.5 [13.2, 31.7] | 42.5 [31.2, 56.7] | -1.6 [-30.4, 11.4] |
| R0 kcal_e1 | 19 | 9 | 23.8 [10.2, 38.6] | 26.7 [15.5, 42.1] | 60.2 [34.4, 78.8] | 3.1 [-23.8, 27.8] |
| R1 volume | 20 | 9 | 10.5 [8.2, 15.7] | 13.6 [9.4, 20.0] | 23.7 [12.9, 50.8] | 10.4 [6.0, 15.7] |
| R1 mass | 20 | 9 | 21.0 [9.5, 25.9] | 20.6 [13.9, 28.4] | 39.0 [26.1, 56.7] | 5.4 [-23.8, 20.3] |
| R1 kcal_e0 | 19 | 9 | 19.9 [6.5, 36.1] | 21.5 [13.2, 31.7] | 42.5 [31.2, 56.7] | -1.6 [-30.4, 11.4] |
| R1 kcal_e1 | 19 | 9 | 23.8 [10.2, 38.6] | 26.7 [15.5, 42.1] | 60.2 [34.4, 78.8] | 3.1 [-23.8, 27.8] |

### DEV, masks sam, sensor ip

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| C1 volume | 20 | 9 | 6.2 [1.6, 28.4] | 12.2 [5.2, 21.6] | 34.9 [9.0, 37.1] | 1.0 [-6.5, 28.4] |
| C1 mass | 20 | 9 | 19.8 [6.8, 33.8] | 21.8 [13.7, 31.4] | 44.8 [29.5, 46.7] | -8.4 [-27.0, 33.8] |
| C1 kcal_e0 | 19 | 9 | 22.0 [20.1, 34.2] | 25.0 [20.1, 30.3] | 38.0 [28.6, 44.7] | -20.4 [-33.3, 16.8] |
| C1 kcal_e1 | 19 | 9 | 29.5 [13.1, 44.7] | 27.7 [18.5, 37.5] | 47.2 [31.9, 53.7] | -11.5 [-27.0, 40.4] |
| C2 volume | 20 | 9 | 6.7 [2.2, 25.4] | 12.0 [5.2, 20.5] | 32.9 [13.4, 33.8] | -1.7 [-8.0, 25.4] |
| C2 mass | 20 | 9 | 20.9 [9.2, 32.4] | 22.5 [14.7, 31.1] | 41.1 [31.1, 45.9] | -12.1 [-31.1, 30.7] |
| C2 kcal_e0 | 19 | 9 | 22.9 [18.1, 37.0] | 25.3 [20.1, 31.3] | 38.1 [26.0, 45.9] | -21.7 [-36.0, 13.9] |
| C2 kcal_e1 | 19 | 9 | 31.1 [16.1, 40.9] | 27.9 [20.0, 36.1] | 43.7 [32.8, 49.0] | -14.5 [-31.1, 38.4] |
| R0 volume | 20 | 9 | 13.2 [9.1, 37.9] | 18.5 [10.6, 29.4] | 41.5 [18.3, 48.2] | 10.9 [6.6, 37.9] |
| R0 mass | 20 | 9 | 17.3 [6.0, 43.8] | 21.9 [12.1, 35.2] | 47.5 [24.9, 59.7] | -1.3 [-11.0, 43.8] |
| R0 kcal_e0 | 19 | 9 | 25.3 [16.3, 33.6] | 24.4 [17.5, 31.2] | 39.5 [33.0, 46.4] | -11.7 [-19.3, 31.8] |
| R0 kcal_e1 | 19 | 9 | 24.5 [3.1, 46.4] | 27.5 [13.5, 43.6] | 61.4 [28.7, 70.9] | -1.7 [-11.9, 46.4] |
| R1 volume | 20 | 9 | 13.2 [9.1, 37.9] | 18.5 [10.6, 29.4] | 41.5 [18.3, 48.2] | 10.9 [6.6, 37.9] |
| R1 mass | 20 | 9 | 17.3 [6.0, 43.8] | 21.9 [12.1, 35.2] | 47.5 [24.9, 59.7] | -1.3 [-11.0, 43.8] |
| R1 kcal_e0 | 19 | 9 | 25.3 [16.3, 33.6] | 24.4 [17.5, 31.2] | 39.5 [33.0, 46.4] | -11.7 [-19.3, 31.8] |
| R1 kcal_e1 | 19 | 9 | 24.5 [3.1, 46.4] | 27.5 [13.5, 43.6] | 61.4 [28.7, 70.9] | -1.7 [-11.9, 46.4] |

### DEV, masks sam, sensor v3b

| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|
| C1 volume | 20 | 9 | 5.0 [2.0, 10.8] | 9.4 [3.9, 17.0] | 29.7 [6.6, 39.6] | 1.3 [-0.9, 10.8] |
| C1 mass | 20 | 9 | 21.0 [6.7, 30.7] | 20.3 [13.0, 28.2] | 36.0 [32.4, 45.0] | -7.7 [-29.0, 19.4] |
| C1 kcal_e0 | 19 | 9 | 21.3 [14.2, 35.4] | 23.5 [17.3, 31.2] | 40.2 [29.6, 45.0] | -14.2 [-35.1, 11.6] |
| C1 kcal_e1 | 19 | 9 | 28.1 [14.1, 35.7] | 26.2 [17.4, 36.6] | 46.9 [34.7, 56.0] | -10.3 [-29.0, 28.1] |
| C2 volume | 20 | 9 | 4.3 [3.3, 12.6] | 9.7 [4.3, 17.1] | 29.3 [6.5, 37.8] | -2.0 [-3.3, 12.2] |
| C2 mass | 20 | 9 | 21.6 [7.9, 32.7] | 21.1 [13.7, 28.8] | 37.3 [33.0, 43.1] | -11.8 [-32.3, 20.9] |
| C2 kcal_e0 | 19 | 9 | 20.2 [16.7, 37.3] | 24.2 [18.1, 31.6] | 39.6 [29.5, 43.1] | -16.8 [-36.1, 12.1] |
| C2 kcal_e1 | 19 | 9 | 28.6 [17.2, 37.3] | 26.7 [18.7, 35.5] | 44.4 [34.1, 50.1] | -13.5 [-32.3, 28.6] |
| R0 volume | 20 | 9 | 10.4 [8.5, 18.6] | 14.5 [10.5, 20.6] | 30.8 [17.1, 45.1] | 8.9 [6.6, 15.9] |
| R0 mass | 20 | 9 | 18.5 [9.6, 28.6] | 20.5 [14.4, 27.6] | 37.3 [30.7, 50.8] | 3.3 [-18.9, 18.1] |
| R0 kcal_e0 | 19 | 9 | 22.3 [7.0, 33.6] | 21.6 [13.6, 31.3] | 42.2 [31.5, 50.8] | -6.1 [-25.2, 10.2] |
| R0 kcal_e1 | 19 | 9 | 23.9 [10.2, 36.9] | 26.3 [15.7, 41.0] | 54.8 [33.9, 75.1] | -0.1 [-20.2, 26.4] |
| R1 volume | 20 | 9 | 10.4 [8.5, 18.6] | 14.5 [10.5, 20.6] | 30.8 [17.1, 45.1] | 8.9 [6.6, 15.9] |
| R1 mass | 20 | 9 | 18.5 [9.6, 28.6] | 20.5 [14.4, 27.6] | 37.3 [30.7, 50.8] | 3.3 [-18.9, 18.1] |
| R1 kcal_e0 | 19 | 9 | 22.3 [7.0, 33.6] | 21.6 [13.6, 31.3] | 42.2 [31.5, 50.8] | -6.1 [-25.2, 10.2] |
| R1 kcal_e1 | 19 | 9 | 23.9 [10.2, 36.9] | 26.3 [15.7, 41.0] | 54.8 [33.9, 75.1] | -0.1 [-20.2, 26.4] |

### H3 paired: the function on C1 minus the function on R0 (negative = C1 better; words as in stage K1)

| group | masks | sensor | quantity | line | n obj | n fam | median APE C1 | median APE R0 | diff of medians [CI] | median of diffs [CI] | word |
|---|---|---|---|---|---|---|---|---|---|---|---|
| DEV | gt | ip | mass | primary | 20 | 9 | 14.1 | 18.6 | -4.5 [-11.0, 5.2] | 0.4 [-10.7, 4.9] | DISAGREE |
| DEV | gt | ip | kcal_e0 | primary | 19 | 9 | 20.9 | 25.6 | -4.7 [-13.1, 5.3] | 3.4 [-9.8, 4.5] | DISAGREE |
| DEV | gt | v3b | mass | primary | 20 | 9 | 16.2 | 21.0 | -4.8 [-11.4, 10.6] | -0.9 [-9.1, 2.0] | NO RESOLVABLE DIFFERENCE |
| DEV | gt | v3b | kcal_e0 | primary | 19 | 9 | 22.0 | 19.9 | 2.2 [-10.3, 7.1] | 3.0 [-3.2, 6.8] | NO RESOLVABLE DIFFERENCE |
| DEV | sam | ip | mass | primary | 20 | 9 | 19.8 | 17.3 | 2.6 [-9.9, 13.7] | 2.2 [-9.9, 4.8] | NO RESOLVABLE DIFFERENCE |
| DEV | sam | ip | kcal_e0 | primary | 19 | 9 | 22.0 | 25.3 | -3.3 [-11.6, 8.8] | 3.3 [-8.6, 4.6] | DISAGREE |
| DEV | sam | v3b | mass | primary | 20 | 9 | 21.0 | 18.5 | 2.5 [-10.3, 9.5] | 1.5 [-5.8, 2.5] | NO RESOLVABLE DIFFERENCE |
| DEV | sam | v3b | kcal_e0 | primary | 19 | 9 | 21.3 | 22.3 | -1.0 [-11.7, 7.6] | 3.9 [-1.9, 7.2] | DISAGREE |

## H4 Ranges (80 % nominal; covered = the true value lies inside [v exp(-h), v exp(h)])

| group | line | basis | quantity | source | h | n obj | n fam | covered | share % [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| DEV | primary | true volume | mass | shipped rule | 0.260 | 166 | 36 | 134 | 80.7 [71.1, 88.9] |
| DEV | primary | true volume | kcal_e0 | shipped rule | 0.395 | 164 | 36 | 132 | 80.5 [68.6, 91.1] |
| DEV | primary | true volume | kcal_e1 | shipped rule | 0.390 | 164 | 36 | 132 | 80.5 [67.3, 92.0] |
| DEV | with_suspect | true volume | mass | shipped rule | 0.260 | 184 | 37 | 143 | 77.7 [68.4, 85.7] |
| DEV | with_suspect | true volume | kcal_e0 | shipped rule | 0.395 | 182 | 37 | 144 | 79.1 [68.5, 88.6] |
| DEV | with_suspect | true volume | kcal_e1 | shipped rule | 0.390 | 182 | 37 | 144 | 79.1 [67.4, 89.6] |
| DEV | primary | C1 T0 gt ip | mass | shipped rule | 0.310 | 20 | 9 | 13 | 65.0 [38.9, 87.0] |
| DEV | primary | C1 T0 gt ip | kcal_e0 | shipped rule | 0.403 | 19 | 9 | 15 | 78.9 [55.6, 95.7] |
| DEV | primary | C1 T0 gt ip | kcal_e1 | shipped rule | 0.442 | 19 | 9 | 17 | 89.5 [75.0, 100.0] |
| DEV | primary | C1 T0 gt v3b | mass | shipped rule | 0.307 | 20 | 9 | 14 | 70.0 [45.0, 89.5] |
| DEV | primary | C1 T0 gt v3b | kcal_e0 | shipped rule | 0.407 | 19 | 9 | 15 | 78.9 [55.6, 95.7] |
| DEV | primary | C1 T0 gt v3b | kcal_e1 | shipped rule | 0.442 | 19 | 9 | 17 | 89.5 [75.0, 100.0] |
| DEV | with_suspect | C1 T0 gt ip | mass | shipped rule | 0.310 | 22 | 11 | 13 | 59.1 [33.3, 81.0] |
| DEV | with_suspect | C1 T0 gt ip | kcal_e0 | shipped rule | 0.403 | 21 | 11 | 16 | 76.2 [52.9, 95.0] |
| DEV | with_suspect | C1 T0 gt ip | kcal_e1 | shipped rule | 0.442 | 21 | 11 | 18 | 85.7 [68.4, 100.0] |
| DEV | with_suspect | C1 T0 gt v3b | mass | shipped rule | 0.307 | 22 | 11 | 15 | 68.2 [45.0, 87.0] |
| DEV | with_suspect | C1 T0 gt v3b | kcal_e0 | shipped rule | 0.407 | 21 | 11 | 16 | 76.2 [52.9, 95.0] |
| DEV | with_suspect | C1 T0 gt v3b | kcal_e1 | shipped rule | 0.442 | 21 | 11 | 18 | 85.7 [68.4, 100.0] |

run.json carries the time of the run and is the only file that is not byte-identical between two runs.
