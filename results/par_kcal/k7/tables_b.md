# Version 2, after the look: names, the pipeline as it runs, the development table with 46 objects and the ranges (stage K7b)

Every table of this file is a development figure of version 2, after the look: computed after the weights of the 59 objects of G1, G2 and G3 had been read, with tables that contain those objects. Nothing is held out. Measures as section 0.4: APE = 100 |predicted / true - 1| in percent, signed = 100 (predicted / true - 1); intervals: 95 % percentile bootstrap over whole families (the cluster labels of section 6), 10000 resamples, numpy.random.default_rng(20261205), a fresh generator per cell, the draws of a cell shared by every line and both arms of a pair; a cell with fewer than 5 families is marked as not assessed.

## Table N1 (version 2, after the look): where the chain's names go in the table of version 2, the five reference arms, the 51 DEV items

Each chain name is resolved against the 55 rows of the table of version 2 by step (a) alone (equality of the normalised strings) and by steps (a) + (c) (describing words, with the guard). `true row` = the row of the item's true category; `another row` = a row of a different category; `no row` = the shipped rule would price it. The last three columns are MAIN's own levels from its file `names_judged/levels.md` (items of 51, with MAIN's percentage and interval). Names only: no weight enters.

| arm | items | (a): true row | (a): another row | (a): no row | (a)+(c): true row | (a)+(c): another row | (a)+(c): no row | guard blocked | MAIN: exact | MAIN: price level | MAIN: both judges accept |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE | 51 | 21 (41.2 %) | 5 (9.8 %) | 25 (49.0 %) | 22 (43.1 %) | 7 (13.7 %) | 22 (43.1 %) | 0 | 22 (43.1 [25.5, 61.5]) | 29 (56.9 [38.8, 73.8]) | 28 (54.9 [37.7, 71.2]) |
| CAP | 51 | 24 (47.1 %) | 6 (11.8 %) | 21 (41.2 %) | 24 (47.1 %) | 9 (17.6 %) | 18 (35.3 %) | 0 | 26 (51.0 [32.1, 70.6]) | 35 (68.6 [52.0, 83.6]) | 31 (60.8 [42.3, 78.3]) |
| SEG | 51 | 21 (41.2 %) | 3 (5.9 %) | 27 (52.9 %) | 21 (41.2 %) | 3 (5.9 %) | 27 (52.9 %) | 0 | 23 (45.1 [28.0, 63.0]) | 33 (64.7 [46.0, 82.0]) | 32 (62.7 [45.5, 79.2]) |
| FROZEN1 | 51 | 23 (45.1 %) | 3 (5.9 %) | 25 (49.0 %) | 23 (45.1 %) | 3 (5.9 %) | 25 (49.0 %) | 0 | 25 (49.0 [30.4, 67.4]) | 33 (64.7 [46.0, 82.2]) | 32 (62.7 [45.5, 79.2]) |
| NAM8 | 51 | 24 (47.1 %) | 6 (11.8 %) | 21 (41.2 %) | 24 (47.1 %) | 9 (17.6 %) | 18 (35.3 %) | 0 | 26 (51.0 [32.1, 70.6]) | 36 (70.6 [54.4, 85.2]) | 32 (62.7 [44.2, 80.0]) |
| all five arms | 255 | 113 (44.3 %) | 23 (9.0 %) | 119 (46.7 %) | 114 (44.7 %) | 31 (12.2 %) | 110 (43.1 %) | 0 |  |  |  |

Step (c) changes the answer for 9 of 255 names (arm and item counted separately): 1 go to the row of the true category and 8 to a row of another category.

## Table N2 (version 2, after the look): every name that step (c) resolves, and every name the guard blocked

One line per distinct pair (true category, chain name); `items` = how many of the 255 items (five arms times 51) carry it, by arm in the order BASE / CAP / SEG / FROZEN1 / NAM8. `J1` and `J2` = MAIN's two judges on that pair (from `pair_verdicts.tsv`; empty = the pair is exact or was not judged).

Names resolved by step (c):

| name given | normalised | row (category) | true category | right or wrong | items | by arm | J1 | J2 |
|---|---|---|---|---|---|---|---|---|
| `grilled chicken breast` | `grilled chicken breast` | Chicken_breast | chicken breast | right | 1 | 1 / 0 / 0 / 0 / 0 | narrower | narrower |
| `grilled chicken breast` | `grilled chicken breast` | Chicken_breast | pork chop | wrong | 4 | 0 / 2 / 0 / 0 / 2 | different | different |
| `roasted sweet potato` | `roasted sweet potato` | Sweet Potato | pork chop | wrong | 1 | 1 / 0 / 0 / 0 / 0 | different | different |
| `grilled tomato` | `grilled tomato` | Tomato | tomato slice | wrong | 3 | 1 / 1 / 0 / 0 / 1 | different | narrower |

Names the guard blocked (step (b) or (c) found a row, but the shipped rule gives the name another kind than the row's own name):

No name was blocked by the guard.

For the reading, the names that reach a row of ANOTHER category under step (a) alone (the chain named another food that has a row):

| name given | row (category) | true category | items | by arm |
|---|---|---|---|---|
| `green bean` | Green_Bean | edamame | 5 | 1 / 1 / 1 / 1 / 1 |
| `cucumber` | Cucumber | green bean | 3 | 1 / 1 / 0 / 0 / 1 |
| `egg` | Egg | mango | 2 | 0 / 0 / 1 / 1 / 0 |
| `cake` | Cake | melons | 2 | 0 / 1 / 0 / 0 / 1 |
| `mango` | Mango | peach | 4 | 0 / 1 / 1 / 1 / 1 |
| `mango` | Mango | sweet potato | 1 | 1 / 0 / 0 / 0 / 0 |
| `tomato` | Tomato | tomato slice | 6 | 2 / 2 / 0 / 0 / 2 |

## Table L0 (version 2, after the look): how the function priced the name of the 46 weighed items, by a table row or by the shipped rule

Tables built without the scored object. V1L = version 1 (36 rows), V2La = version 2, steps in force (a). `row of the true food` = the row of the item's own category; `row of another food` = the chain named another food that has a row. Per item: `b_items.csv` (columns row_V1L_chain, row_V2La_chain, row_V1L_true, row_V2La_true).

| arm | weighed items | chain's name has a row (V1L / V2La) | row of the true food (V1L / V2La) | row of another food (V1L / V2La) | true name has a row (V1L / V2La) |
|---|---|---|---|---|---|
| BASE | 46 | 13 / 21 | 12 / 16 | 1 / 5 | 27 / 43 |
| FROZEN1 | 46 | 17 / 23 | 16 / 20 | 1 / 3 | 27 / 43 |
| CAP | 46 | 17 / 25 | 15 / 19 | 2 / 6 | 27 / 43 |
| SEG | 46 | 16 / 21 | 15 / 18 | 1 / 3 | 27 / 43 |
| NAM8 | 46 | 17 / 25 | 15 / 19 | 2 / 6 | 27 / 43 |
| GTM_T0 | 46 | 27 / 43 | 27 / 43 | 0 / 0 | 27 / 43 |
| GTM_T2 | 46 | 27 / 43 | 27 / 43 | 0 / 0 | 27 / 43 |
| ORN_T0 | 46 | 27 / 43 | 27 / 43 | 0 / 0 | 27 / 43 |
| ORN_T2 | 46 | 27 / 43 | 27 / 43 | 0 / 0 | 27 / 43 |

## Table L1a (version 2, after the look): the pipeline as it runs and the function with version 1 and version 2, all 46 weighed development objects, line: declared primary (no mass_suspect)

Mass and kcal on the declared line. V1L = version 1, table without the scored object (= V1F of section 6); V2La = V2Lac = version 2, table without the scored object, steps in force (a) (the steps in force are a, b; no alias is given, so only step (a) acts); extra, not in force: V2Lc = version 2 with steps (a) + (c). `owner's arm C1` = the owner's primary arm at T0 of the same scene (arms that read T0 only). kcal E0 primary, E1 secondary.

| arm | line | n obj | n fam | mass APE [95% CI] | mass signed | n kcal | kcal E0 APE [95% CI] | kcal E0 signed | kcal E1 APE [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| BASE | the pipeline as it runs | 37 | 17 | 21.1 [14.0, 28.7] | 3.4 | 36 | 32.3 [17.7, 54.5] | 2.9 |  |
| BASE | V1L: chain's name, the arm's own volume | 37 | 17 | 19.5 [7.8, 28.7] | 5.1 | 36 | 24.6 [16.0, 54.5] | 5.7 | 23.2 [17.3, 50.6] |
| BASE | V2La: chain's name, the arm's own volume | 37 | 17 | 19.2 [9.6, 28.7] | 6.5 | 36 | 25.3 [16.4, 52.5] | 6.6 | 23.2 [17.8, 43.4] |
| BASE | extra V2Lc (not in force): chain's name, the arm's own volume | 37 | 17 | 19.5 [9.6, 27.3] | 6.5 | 36 | 25.3 [16.4, 46.8] | 10.8 | 24.6 [18.8, 43.4] |
| BASE | V1L: chain's name, owner's arm C1 | 37 | 17 | 15.8 [8.0, 28.9] | -5.1 | 36 | 20.7 [15.7, 58.3] | -2.8 | 20.7 [9.2, 38.1] |
| BASE | V2La: chain's name, owner's arm C1 | 37 | 17 | 14.1 [7.0, 29.7] | -1.7 | 36 | 20.7 [14.5, 50.4] | -2.8 | 22.9 [7.7, 34.2] |
| BASE | V1L: true name, owner's arm C1 | 37 | 17 | 14.4 [6.7, 26.0] | -0.2 | 36 | 15.8 [10.4, 25.5] | -0.5 | 14.1 [8.5, 31.6] |
| BASE | V2La: true name, owner's arm C1 | 37 | 17 | 13.1 [6.5, 20.4] | 4.3 | 36 | 14.4 [12.7, 20.6] | 1.0 | 14.2 [7.7, 31.1] |
| FROZEN1 | the pipeline as it runs | 37 | 17 | 23.2 [19.0, 28.4] | -12.6 | 36 | 28.1 [21.4, 60.6] | -1.6 |  |
| FROZEN1 | V1L: chain's name, the arm's own volume | 37 | 17 | 18.0 [13.2, 24.5] | -3.2 | 36 | 22.3 [9.4, 59.3] | -1.1 | 24.0 [14.1, 64.4] |
| FROZEN1 | V2La: chain's name, the arm's own volume | 37 | 17 | 18.0 [13.1, 25.6] | -2.2 | 36 | 21.9 [9.2, 53.9] | -1.0 | 24.9 [13.3, 53.9] |
| FROZEN1 | extra V2Lc (not in force): chain's name, the arm's own volume | 37 | 17 | 18.0 [13.1, 25.6] | -2.2 | 36 | 21.9 [9.2, 53.9] | -1.0 | 24.9 [13.3, 53.9] |
| CAP | the pipeline as it runs | 37 | 17 | 20.0 [12.9, 32.5] | -8.5 | 36 | 20.8 [14.1, 28.9] | -5.7 |  |
| CAP | V1L: chain's name, the arm's own volume | 37 | 17 | 13.6 [12.4, 24.5] | -3.1 | 36 | 18.6 [9.2, 28.9] | -4.0 | 20.1 [12.9, 40.4] |
| CAP | V2La: chain's name, the arm's own volume | 37 | 17 | 18.1 [12.3, 25.6] | -1.0 | 36 | 18.5 [9.9, 28.9] | -3.2 | 21.5 [13.2, 37.6] |
| CAP | extra V2Lc (not in force): chain's name, the arm's own volume | 37 | 17 | 22.4 [12.6, 25.7] | -1.5 | 36 | 20.1 [10.9, 30.4] | -3.2 | 24.9 [18.1, 37.6] |
| SEG | the pipeline as it runs | 37 | 17 | 18.1 [10.0, 33.5] | -0.8 | 36 | 30.3 [16.3, 54.5] | 2.4 |  |
| SEG | V1L: chain's name, the arm's own volume | 37 | 17 | 16.9 [7.8, 29.5] | 5.1 | 36 | 23.3 [11.7, 54.5] | 7.5 | 29.5 [16.1, 58.3] |
| SEG | V2La: chain's name, the arm's own volume | 37 | 17 | 16.8 [9.6, 31.0] | 5.1 | 36 | 23.2 [11.7, 52.4] | 8.4 | 28.9 [16.2, 58.2] |
| SEG | extra V2Lc (not in force): chain's name, the arm's own volume | 37 | 17 | 16.8 [9.6, 31.0] | 5.1 | 36 | 23.2 [11.7, 52.4] | 8.4 | 28.9 [16.2, 58.2] |
| SEG | V1L: chain's name, owner's arm C1 | 37 | 17 | 14.3 [7.5, 26.3] | -5.2 | 36 | 21.3 [15.2, 55.5] | -3.3 | 31.4 [11.5, 56.8] |
| SEG | V2La: chain's name, owner's arm C1 | 37 | 17 | 15.4 [7.0, 31.1] | -4.8 | 36 | 21.3 [14.5, 37.7] | -3.3 | 31.2 [11.5, 50.5] |
| SEG | V1L: true name, owner's arm C1 | 37 | 17 | 14.4 [6.7, 26.0] | -0.2 | 36 | 15.8 [10.4, 25.5] | -0.5 | 14.1 [8.5, 31.6] |
| SEG | V2La: true name, owner's arm C1 | 37 | 17 | 13.1 [6.5, 20.4] | 4.3 | 36 | 14.4 [12.7, 20.6] | 1.0 | 14.2 [7.7, 31.1] |
| NAM8 | the pipeline as it runs | 37 | 17 | 19.1 [12.7, 30.9] | -5.2 | 36 | 20.8 [14.1, 28.9] | -5.7 |  |
| NAM8 | V1L: chain's name, the arm's own volume | 37 | 17 | 12.9 [11.4, 20.0] | -1.5 | 36 | 18.6 [9.2, 26.7] | -4.0 | 17.8 [12.6, 37.8] |
| NAM8 | V2La: chain's name, the arm's own volume | 37 | 17 | 13.6 [11.3, 21.4] | -0.5 | 36 | 18.5 [9.9, 26.1] | -3.2 | 19.1 [12.4, 36.1] |
| NAM8 | extra V2Lc (not in force): chain's name, the arm's own volume | 37 | 17 | 18.7 [12.6, 23.1] | -1.0 | 36 | 20.1 [10.9, 29.6] | -3.2 | 23.1 [14.1, 36.1] |
| GTM_T0 | the pipeline as it runs | 37 | 17 | 19.3 [10.4, 35.8] | 5.2 | 36 | 26.2 [14.3, 35.7] | 1.6 |  |
| GTM_T0 | V1L: chain's name, the arm's own volume | 37 | 17 | 17.1 [8.8, 29.5] | 10.9 | 36 | 18.7 [11.3, 29.9] | 11.3 | 19.3 [10.0, 40.9] |
| GTM_T0 | V2La: chain's name, the arm's own volume | 37 | 17 | 17.2 [10.7, 26.5] | 14.6 | 36 | 18.7 [12.7, 26.7] | 12.7 | 21.4 [11.5, 29.5] |
| GTM_T0 | extra V2Lc (not in force): chain's name, the arm's own volume | 37 | 17 | 17.2 [10.7, 26.5] | 14.6 | 36 | 18.7 [12.7, 26.7] | 12.7 | 21.4 [11.5, 29.5] |
| GTM_T0 | V1L: chain's name, owner's arm C1 | 37 | 17 | 14.4 [6.7, 26.0] | -0.2 | 36 | 15.8 [10.4, 25.5] | -0.5 | 14.1 [8.5, 31.6] |
| GTM_T0 | V2La: chain's name, owner's arm C1 | 37 | 17 | 13.1 [6.5, 20.4] | 4.3 | 36 | 14.4 [12.7, 20.6] | 1.0 | 14.2 [7.7, 31.1] |
| GTM_T0 | V1L: true name, owner's arm C1 | 37 | 17 | 14.4 [6.7, 26.0] | -0.2 | 36 | 15.8 [10.4, 25.5] | -0.5 | 14.1 [8.5, 31.6] |
| GTM_T0 | V2La: true name, owner's arm C1 | 37 | 17 | 13.1 [6.5, 20.4] | 4.3 | 36 | 14.4 [12.7, 20.6] | 1.0 | 14.2 [7.7, 31.1] |
| GTM_T2 | the pipeline as it runs | 37 | 17 | 19.4 [10.1, 25.0] | -2.0 | 36 | 21.7 [10.7, 24.7] | -2.4 |  |
| GTM_T2 | V1L: chain's name, the arm's own volume | 37 | 17 | 13.3 [6.8, 23.4] | 4.9 | 36 | 15.9 [6.4, 22.2] | 1.0 | 14.9 [8.2, 27.4] |
| GTM_T2 | V2La: chain's name, the arm's own volume | 37 | 17 | 13.0 [7.9, 20.1] | 6.6 | 36 | 16.0 [11.0, 21.2] | 2.7 | 14.0 [12.0, 26.5] |
| GTM_T2 | extra V2Lc (not in force): chain's name, the arm's own volume | 37 | 17 | 13.0 [7.9, 20.1] | 6.6 | 36 | 16.0 [11.0, 21.2] | 2.7 | 14.0 [12.0, 26.5] |
| ORN_T0 | the pipeline as it runs | 37 | 17 | 18.8 [9.6, 34.8] | 5.1 | 36 | 25.1 [14.7, 35.8] | 1.9 |  |
| ORN_T0 | V1L: chain's name, the arm's own volume | 37 | 17 | 17.3 [9.6, 29.2] | 14.2 | 36 | 18.6 [11.0, 29.2] | 10.0 | 19.4 [10.6, 40.0] |
| ORN_T0 | V2La: chain's name, the arm's own volume | 37 | 17 | 16.2 [11.1, 26.1] | 14.0 | 36 | 18.9 [12.0, 26.4] | 12.0 | 19.6 [11.4, 29.2] |
| ORN_T0 | extra V2Lc (not in force): chain's name, the arm's own volume | 37 | 17 | 16.2 [11.1, 26.1] | 14.0 | 36 | 18.9 [12.0, 26.4] | 12.0 | 19.6 [11.4, 29.2] |
| ORN_T0 | V1L: chain's name, owner's arm C1 | 37 | 17 | 14.4 [6.7, 26.0] | -0.2 | 36 | 15.8 [10.4, 25.5] | -0.5 | 14.1 [8.5, 31.6] |
| ORN_T0 | V2La: chain's name, owner's arm C1 | 37 | 17 | 13.1 [6.5, 20.4] | 4.3 | 36 | 14.4 [12.7, 20.6] | 1.0 | 14.2 [7.7, 31.1] |
| ORN_T0 | V1L: true name, owner's arm C1 | 37 | 17 | 14.4 [6.7, 26.0] | -0.2 | 36 | 15.8 [10.4, 25.5] | -0.5 | 14.1 [8.5, 31.6] |
| ORN_T0 | V2La: true name, owner's arm C1 | 37 | 17 | 13.1 [6.5, 20.4] | 4.3 | 36 | 14.4 [12.7, 20.6] | 1.0 | 14.2 [7.7, 31.1] |
| ORN_T2 | the pipeline as it runs | 37 | 17 | 19.1 [8.8, 23.8] | -3.2 | 36 | 21.7 [11.0, 25.6] | -3.2 |  |
| ORN_T2 | V1L: chain's name, the arm's own volume | 37 | 17 | 15.1 [7.9, 22.3] | 3.8 | 36 | 14.8 [8.5, 23.2] | -0.4 | 14.2 [9.4, 28.6] |
| ORN_T2 | V2La: chain's name, the arm's own volume | 37 | 17 | 13.3 [9.0, 20.0] | 5.0 | 36 | 15.7 [9.2, 21.9] | -1.1 | 14.5 [12.6, 25.6] |
| ORN_T2 | extra V2Lc (not in force): chain's name, the arm's own volume | 37 | 17 | 13.3 [9.0, 20.0] | 5.0 | 36 | 15.7 [9.2, 21.9] | -1.1 | 14.5 [12.6, 25.6] |

## Table L1b (version 2, after the look): the same on all weighed objects, mass only, all 46 weighed development objects, line: all weighed objects

Mass on all 46 weighed objects (the reading rule of amendment A3: mass is read on this line next to the declared line).

| arm | line | n obj | n fam | mass APE [95% CI] | mass signed |
|---|---|---|---|---|---|
| BASE | the pipeline as it runs | 46 | 19 | 22.2 [17.9, 35.1] | 5.5 |
| BASE | V1L: chain's name, the arm's own volume | 46 | 19 | 21.9 [15.0, 29.5] | 5.8 |
| BASE | V2La: chain's name, the arm's own volume | 46 | 19 | 21.6 [14.0, 33.2] | 8.0 |
| BASE | extra V2Lc (not in force): chain's name, the arm's own volume | 46 | 19 | 22.2 [14.0, 33.2] | 8.0 |
| BASE | V1L: chain's name, owner's arm C1 | 46 | 19 | 19.2 [10.4, 29.5] | -3.7 |
| BASE | V2La: chain's name, owner's arm C1 | 46 | 19 | 19.1 [9.8, 30.0] | -1.2 |
| BASE | V1L: true name, owner's arm C1 | 46 | 19 | 17.2 [8.0, 31.6] | -0.5 |
| BASE | V2La: true name, owner's arm C1 | 46 | 19 | 13.7 [7.0, 20.5] | 4.9 |
| FROZEN1 | the pipeline as it runs | 46 | 19 | 24.9 [18.0, 34.3] | -12.3 |
| FROZEN1 | V1L: chain's name, the arm's own volume | 46 | 19 | 20.4 [12.9, 29.2] | -8.9 |
| FROZEN1 | V2La: chain's name, the arm's own volume | 46 | 19 | 18.7 [12.9, 27.7] | -2.7 |
| FROZEN1 | extra V2Lc (not in force): chain's name, the arm's own volume | 46 | 19 | 18.7 [12.9, 27.7] | -2.7 |
| CAP | the pipeline as it runs | 46 | 19 | 21.7 [13.6, 33.7] | -6.9 |
| CAP | V1L: chain's name, the arm's own volume | 46 | 19 | 18.5 [12.6, 33.0] | -2.3 |
| CAP | V2La: chain's name, the arm's own volume | 46 | 19 | 19.4 [12.6, 30.3] | -0.9 |
| CAP | extra V2Lc (not in force): chain's name, the arm's own volume | 46 | 19 | 22.8 [12.9, 30.3] | -1.2 |
| SEG | the pipeline as it runs | 46 | 19 | 21.5 [14.0, 39.4] | -1.2 |
| SEG | V1L: chain's name, the arm's own volume | 46 | 19 | 21.5 [12.1, 32.9] | 3.8 |
| SEG | V2La: chain's name, the arm's own volume | 46 | 19 | 24.4 [12.1, 33.2] | 5.1 |
| SEG | extra V2Lc (not in force): chain's name, the arm's own volume | 46 | 19 | 24.4 [12.1, 33.2] | 5.1 |
| SEG | V1L: chain's name, owner's arm C1 | 46 | 19 | 21.0 [9.2, 32.1] | -5.9 |
| SEG | V2La: chain's name, owner's arm C1 | 46 | 19 | 22.0 [7.9, 33.4] | -5.0 |
| SEG | V1L: true name, owner's arm C1 | 46 | 19 | 17.2 [8.0, 31.6] | -0.5 |
| SEG | V2La: true name, owner's arm C1 | 46 | 19 | 13.7 [7.0, 20.5] | 4.9 |
| NAM8 | the pipeline as it runs | 46 | 19 | 20.5 [13.3, 34.1] | -4.7 |
| NAM8 | V1L: chain's name, the arm's own volume | 46 | 19 | 17.8 [12.3, 29.4] | -1.0 |
| NAM8 | V2La: chain's name, the arm's own volume | 46 | 19 | 18.2 [12.3, 28.1] | 0.1 |
| NAM8 | extra V2Lc (not in force): chain's name, the arm's own volume | 46 | 19 | 21.2 [12.7, 28.1] | -0.7 |
| GTM_T0 | the pipeline as it runs | 46 | 19 | 25.4 [14.1, 42.5] | 5.8 |
| GTM_T0 | V1L: chain's name, the arm's own volume | 46 | 19 | 24.1 [10.5, 36.2] | 12.9 |
| GTM_T0 | V2La: chain's name, the arm's own volume | 46 | 19 | 20.3 [12.2, 28.3] | 16.7 |
| GTM_T0 | extra V2Lc (not in force): chain's name, the arm's own volume | 46 | 19 | 20.3 [12.2, 28.3] | 16.7 |
| GTM_T0 | V1L: chain's name, owner's arm C1 | 46 | 19 | 17.2 [8.0, 31.6] | -0.5 |
| GTM_T0 | V2La: chain's name, owner's arm C1 | 46 | 19 | 13.7 [7.0, 20.5] | 4.9 |
| GTM_T0 | V1L: true name, owner's arm C1 | 46 | 19 | 17.2 [8.0, 31.6] | -0.5 |
| GTM_T0 | V2La: true name, owner's arm C1 | 46 | 19 | 13.7 [7.0, 20.5] | 4.9 |
| GTM_T2 | the pipeline as it runs | 46 | 19 | 21.0 [11.7, 30.3] | 0.3 |
| GTM_T2 | V1L: chain's name, the arm's own volume | 46 | 19 | 18.8 [11.7, 28.5] | 4.9 |
| GTM_T2 | V2La: chain's name, the arm's own volume | 46 | 19 | 13.7 [12.2, 21.0] | 7.2 |
| GTM_T2 | extra V2Lc (not in force): chain's name, the arm's own volume | 46 | 19 | 13.7 [12.2, 21.0] | 7.2 |
| ORN_T0 | the pipeline as it runs | 46 | 19 | 25.4 [12.9, 40.9] | 5.6 |
| ORN_T0 | V1L: chain's name, the arm's own volume | 46 | 19 | 24.3 [12.5, 34.0] | 12.1 |
| ORN_T0 | V2La: chain's name, the arm's own volume | 46 | 19 | 19.8 [13.3, 28.1] | 14.2 |
| ORN_T0 | extra V2Lc (not in force): chain's name, the arm's own volume | 46 | 19 | 19.8 [13.3, 28.1] | 14.2 |
| ORN_T0 | V1L: chain's name, owner's arm C1 | 46 | 19 | 17.2 [8.0, 31.6] | -0.5 |
| ORN_T0 | V2La: chain's name, owner's arm C1 | 46 | 19 | 13.7 [7.0, 20.5] | 4.9 |
| ORN_T0 | V1L: true name, owner's arm C1 | 46 | 19 | 17.2 [8.0, 31.6] | -0.5 |
| ORN_T0 | V2La: true name, owner's arm C1 | 46 | 19 | 13.7 [7.0, 20.5] | 4.9 |
| ORN_T2 | the pipeline as it runs | 46 | 19 | 20.9 [13.1, 29.2] | -3.7 |
| ORN_T2 | V1L: chain's name, the arm's own volume | 46 | 19 | 18.2 [11.9, 26.9] | 3.8 |
| ORN_T2 | V2La: chain's name, the arm's own volume | 46 | 19 | 17.1 [12.3, 24.2] | 5.3 |
| ORN_T2 | extra V2Lc (not in force): chain's name, the arm's own volume | 46 | 19 | 17.1 [12.3, 24.2] | 5.3 |

## Table L1c (version 2, after the look): the mass lines split into the 27 development objects and the 19 held-out meshes of G2, arms BASE and FROZEN1

For version 1 the 19 meshes of G2 are new foods (no row, the shipped rule); for version 2 they are seen foods (leave-one-object-out rows). Mass APE with the interval, on all weighed objects and on the declared line; kcal E0 on the declared line.

| arm | group | line | n obj / n fam (all weighed) | mass APE all weighed [95% CI] | n obj / n fam (declared) | mass APE declared [95% CI] | n kcal | kcal E0 APE declared [95% CI] |
|---|---|---|---|---|---|---|---|---|
| BASE | DEV27 | the pipeline as it runs | 27 / 12 | 18.3 [6.0, 37.6] | 24 / 11 | 18.0 [5.9, 28.7] | 23 | 25.0 [16.0, 52.5] |
| BASE | DEV27 | V1L: chain's name, the arm's own volume | 27 / 12 | 17.3 [5.1, 29.5] | 24 / 11 | 15.0 [4.9, 28.7] | 23 | 16.4 [10.0, 52.5] |
| BASE | DEV27 | V2La: chain's name, the arm's own volume | 27 / 12 | 19.2 [5.1, 29.2] | 24 / 11 | 14.9 [4.6, 28.7] | 23 | 17.8 [9.0, 52.5] |
| BASE | DEV27 | V1L: true name, owner's arm C1 | 27 / 12 | 14.3 [7.0, 28.8] | 24 / 11 | 14.1 [6.7, 26.0] | 23 | 15.7 [12.9, 20.7] |
| BASE | DEV27 | V2La: true name, owner's arm C1 | 27 / 12 | 14.9 [6.7, 28.5] | 24 / 11 | 14.0 [6.5, 25.6] | 23 | 14.5 [12.7, 20.7] |
| BASE | G2 | the pipeline as it runs | 19 / 7 | 28.9 [19.5, 61.7] | 13 / 6 | 21.8 [18.8, 46.6] | 13 | 54.5 [36.7, 82.7] |
| BASE | G2 | V1L: chain's name, the arm's own volume | 19 / 7 | 28.9 [19.5, 61.7] | 13 / 6 | 21.8 [18.8, 46.6] | 13 | 54.5 [36.7, 82.7] |
| BASE | G2 | V2La: chain's name, the arm's own volume | 19 / 7 | 33.2 [19.5, 38.2] | 13 / 6 | 21.1 [15.9, 36.3] | 13 | 46.8 [27.7, 70.5] |
| BASE | G2 | V1L: true name, owner's arm C1 | 19 / 7 | 28.9 [5.7, 58.0] | 13 / 6 | 17.5 [3.3, 38.2] | 13 | 17.5 [3.0, 58.6] |
| BASE | G2 | V2La: true name, owner's arm C1 | 19 / 7 | 13.5 [5.8, 34.4] | 13 / 6 | 11.5 [4.9, 14.4] | 13 | 14.3 [5.1, 34.2] |
| FROZEN1 | DEV27 | the pipeline as it runs | 27 / 12 | 22.7 [13.8, 28.4] | 24 / 11 | 23.0 [14.0, 28.4] | 23 | 23.1 [20.0, 42.2] |
| FROZEN1 | DEV27 | V1L: chain's name, the arm's own volume | 27 / 12 | 14.1 [10.8, 23.2] | 24 / 11 | 14.9 [12.3, 23.2] | 23 | 19.0 [8.5, 31.4] |
| FROZEN1 | DEV27 | V2La: chain's name, the arm's own volume | 27 / 12 | 13.6 [10.8, 23.5] | 24 / 11 | 14.6 [12.0, 23.5] | 23 | 18.8 [8.1, 30.8] |
| FROZEN1 | G2 | the pipeline as it runs | 19 / 7 | 32.9 [20.0, 63.0] | 13 / 6 | 25.2 [14.2, 45.5] | 13 | 56.5 [25.6, 73.7] |
| FROZEN1 | G2 | V1L: chain's name, the arm's own volume | 19 / 7 | 32.9 [18.0, 63.0] | 13 / 6 | 25.2 [14.2, 45.5] | 13 | 53.9 [25.6, 73.7] |
| FROZEN1 | G2 | V2La: chain's name, the arm's own volume | 19 / 7 | 32.9 [18.0, 40.2] | 13 / 6 | 27.5 [15.4, 45.5] | 13 | 43.4 [25.6, 71.8] |

## Table L2a (version 2, after the look): paired, version 2 minus version 1 and version 2 minus the pipeline as it runs, all 46 weighed development objects, line: declared primary (no mass_suspect)

A minus B on the items where both are valid, the same family draws for both; a negative difference means version 2 (or the function) has the lower error. V2Lac = the steps in force (a, b); with no alias given and step (c) out it is the same number as V2La. Mass and kcal E0 (the E1 pairs are in `b_paired.csv`). Words as in stage K1.

| arm | series | measure | pair A minus B | n | n fam | median APE A | median APE B | diff of medians [CI] | median of diffs [CI] | word |
|---|---|---|---|---|---|---|---|---|---|---|
| BASE | chain's name, the arm's own volume | mass | V2Lac minus V1L | 37 | 17 | 19.2 | 19.5 | -0.3 [-5.0, 1.9] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain's name, the arm's own volume | mass | V2Lac minus the pipeline as it runs | 37 | 17 | 19.2 | 21.1 | -1.9 [-6.4, 1.6] | 0.0 [-1.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain's name, the arm's own volume | kcal E0 | V2Lac minus V1L | 36 | 17 | 25.3 | 24.6 | 0.6 [-17.8, 6.9] | 0.0 [-0.1, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain's name, the arm's own volume | kcal E0 | V2Lac minus the pipeline as it runs | 36 | 17 | 25.3 | 32.3 | -7.1 [-17.8, 2.7] | 0.0 [-8.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain's name, owner's arm C1 | mass | V2Lac minus V1L | 37 | 17 | 14.1 | 15.8 | -1.7 [-5.3, 5.3] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain's name, owner's arm C1 | mass | V2Lac minus the pipeline as it runs | 37 | 17 | 14.1 | 21.1 | -7.0 [-11.5, 6.3] | -4.0 [-11.2, 2.6] | NO RESOLVABLE DIFFERENCE |
| BASE | chain's name, owner's arm C1 | kcal E0 | V2Lac minus V1L | 36 | 17 | 20.7 | 20.7 | 0.0 [-11.3, 0.0] | 0.0 [-0.2, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain's name, owner's arm C1 | kcal E0 | V2Lac minus the pipeline as it runs | 36 | 17 | 20.7 | 32.3 | -11.6 [-20.2, 3.7] | -8.6 [-18.8, -1.4] | NO RESOLVABLE DIFFERENCE |
| BASE | true name, owner's arm C1 | mass | V2Lac minus V1L | 37 | 17 | 13.1 | 14.4 | -1.3 [-10.1, 0.5] | -0.3 [-2.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | true name, owner's arm C1 | kcal E0 | V2Lac minus V1L | 36 | 17 | 14.4 | 15.8 | -1.4 [-6.2, 2.9] | -0.3 [-1.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | chain's name, the arm's own volume | mass | V2Lac minus V1L | 37 | 17 | 18.0 | 18.0 | -0.1 [-1.3, 1.3] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | chain's name, the arm's own volume | mass | V2Lac minus the pipeline as it runs | 37 | 17 | 18.0 | 23.2 | -5.2 [-11.4, 0.5] | 0.0 [-2.9, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | chain's name, the arm's own volume | kcal E0 | V2Lac minus V1L | 36 | 17 | 21.9 | 22.3 | -0.4 [-10.5, 1.8] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | chain's name, the arm's own volume | kcal E0 | V2Lac minus the pipeline as it runs | 36 | 17 | 21.9 | 28.1 | -6.2 [-15.6, 0.0] | 0.0 [-4.3, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | chain's name, the arm's own volume | mass | V2Lac minus V1L | 37 | 17 | 18.1 | 13.6 | 4.5 [-0.3, 6.4] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | chain's name, the arm's own volume | mass | V2Lac minus the pipeline as it runs | 37 | 17 | 18.1 | 20.0 | -1.9 [-11.8, 2.9] | 0.0 [-3.8, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | chain's name, the arm's own volume | kcal E0 | V2Lac minus V1L | 36 | 17 | 18.5 | 18.6 | -0.1 [-4.6, 1.2] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | chain's name, the arm's own volume | kcal E0 | V2Lac minus the pipeline as it runs | 36 | 17 | 18.5 | 20.8 | -2.4 [-10.1, 0.0] | 0.0 [-1.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain's name, the arm's own volume | mass | V2Lac minus V1L | 37 | 17 | 16.8 | 16.9 | -0.1 [-0.2, 6.6] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain's name, the arm's own volume | mass | V2Lac minus the pipeline as it runs | 37 | 17 | 16.8 | 18.1 | -1.3 [-6.5, 9.2] | 0.0 [-0.5, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain's name, the arm's own volume | kcal E0 | V2Lac minus V1L | 36 | 17 | 23.2 | 23.3 | -0.1 [-13.8, 1.2] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain's name, the arm's own volume | kcal E0 | V2Lac minus the pipeline as it runs | 36 | 17 | 23.2 | 30.3 | -7.1 [-16.0, 0.2] | 0.0 [-4.1, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain's name, owner's arm C1 | mass | V2Lac minus V1L | 37 | 17 | 15.4 | 14.3 | 1.2 [-1.5, 6.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain's name, owner's arm C1 | mass | V2Lac minus the pipeline as it runs | 37 | 17 | 15.4 | 18.1 | -2.7 [-11.4, 8.1] | 0.5 [-13.7, 3.6] | DISAGREE |
| SEG | chain's name, owner's arm C1 | kcal E0 | V2Lac minus V1L | 36 | 17 | 21.3 | 21.3 | 0.0 [-5.6, 0.0] | 0.0 [-0.2, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain's name, owner's arm C1 | kcal E0 | V2Lac minus the pipeline as it runs | 36 | 17 | 21.3 | 30.3 | -8.9 [-19.0, 6.6] | -7.8 [-20.3, 3.3] | NO RESOLVABLE DIFFERENCE |
| SEG | true name, owner's arm C1 | mass | V2Lac minus V1L | 37 | 17 | 13.1 | 14.4 | -1.3 [-10.1, 0.5] | -0.3 [-2.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | true name, owner's arm C1 | kcal E0 | V2Lac minus V1L | 36 | 17 | 14.4 | 15.8 | -1.4 [-6.2, 2.9] | -0.3 [-1.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | chain's name, the arm's own volume | mass | V2Lac minus V1L | 37 | 17 | 13.6 | 12.9 | 0.6 [-1.3, 4.5] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | chain's name, the arm's own volume | mass | V2Lac minus the pipeline as it runs | 37 | 17 | 13.6 | 19.1 | -5.5 [-12.3, 0.6] | 0.0 [-3.8, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | chain's name, the arm's own volume | kcal E0 | V2Lac minus V1L | 36 | 17 | 18.5 | 18.6 | -0.1 [-4.6, 1.1] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | chain's name, the arm's own volume | kcal E0 | V2Lac minus the pipeline as it runs | 36 | 17 | 18.5 | 20.8 | -2.4 [-10.6, 0.0] | 0.0 [-1.1, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | chain's name, the arm's own volume | mass | V2Lac minus V1L | 37 | 17 | 17.2 | 17.1 | 0.0 [-7.4, 4.2] | -0.2 [-2.3, 0.0] | DISAGREE |
| GTM_T0 | chain's name, the arm's own volume | mass | V2Lac minus the pipeline as it runs | 37 | 17 | 17.2 | 19.3 | -2.1 [-13.4, 3.8] | -3.4 [-11.2, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | chain's name, the arm's own volume | kcal E0 | V2Lac minus V1L | 36 | 17 | 18.7 | 18.7 | 0.0 [-7.1, 4.6] | -0.3 [-1.5, 0.0] | DISAGREE |
| GTM_T0 | chain's name, the arm's own volume | kcal E0 | V2Lac minus the pipeline as it runs | 36 | 17 | 18.7 | 26.2 | -7.4 [-15.0, 3.3] | -3.7 [-13.9, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | chain's name, owner's arm C1 | mass | V2Lac minus V1L | 37 | 17 | 13.1 | 14.4 | -1.3 [-10.1, 0.5] | -0.3 [-2.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | chain's name, owner's arm C1 | mass | V2Lac minus the pipeline as it runs | 37 | 17 | 13.1 | 19.3 | -6.2 [-18.5, 0.6] | -12.1 [-16.5, -0.6] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | chain's name, owner's arm C1 | kcal E0 | V2Lac minus V1L | 36 | 17 | 14.4 | 15.8 | -1.4 [-6.2, 2.9] | -0.3 [-1.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | chain's name, owner's arm C1 | kcal E0 | V2Lac minus the pipeline as it runs | 36 | 17 | 14.4 | 26.2 | -11.7 [-19.9, 0.1] | -12.2 [-16.0, -1.6] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | true name, owner's arm C1 | mass | V2Lac minus V1L | 37 | 17 | 13.1 | 14.4 | -1.3 [-10.1, 0.5] | -0.3 [-2.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | true name, owner's arm C1 | kcal E0 | V2Lac minus V1L | 36 | 17 | 14.4 | 15.8 | -1.4 [-6.2, 2.9] | -0.3 [-1.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | chain's name, the arm's own volume | mass | V2Lac minus V1L | 37 | 17 | 13.0 | 13.3 | -0.3 [-7.6, 3.6] | -0.1 [-1.3, 0.2] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | chain's name, the arm's own volume | mass | V2Lac minus the pipeline as it runs | 37 | 17 | 13.0 | 19.4 | -6.4 [-11.7, 1.9] | -3.8 [-11.8, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | chain's name, the arm's own volume | kcal E0 | V2Lac minus V1L | 36 | 17 | 16.0 | 15.9 | 0.1 [-4.4, 5.9] | -0.1 [-1.1, 0.2] | DISAGREE |
| GTM_T2 | chain's name, the arm's own volume | kcal E0 | V2Lac minus the pipeline as it runs | 36 | 17 | 16.0 | 21.7 | -5.7 [-10.2, 2.5] | -3.8 [-15.3, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | chain's name, the arm's own volume | mass | V2Lac minus V1L | 37 | 17 | 16.2 | 17.3 | -1.1 [-9.0, 3.7] | 0.0 [-1.2, 0.5] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | chain's name, the arm's own volume | mass | V2Lac minus the pipeline as it runs | 37 | 17 | 16.2 | 18.8 | -2.7 [-12.0, 3.9] | -3.4 [-11.1, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | chain's name, the arm's own volume | kcal E0 | V2Lac minus V1L | 36 | 17 | 18.9 | 18.6 | 0.3 [-6.4, 4.7] | -0.2 [-0.8, 0.0] | DISAGREE |
| ORN_T0 | chain's name, the arm's own volume | kcal E0 | V2Lac minus the pipeline as it runs | 36 | 17 | 18.9 | 25.1 | -6.3 [-13.6, 2.6] | -3.8 [-13.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | chain's name, owner's arm C1 | mass | V2Lac minus V1L | 37 | 17 | 13.1 | 14.4 | -1.3 [-10.1, 0.5] | -0.3 [-2.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | chain's name, owner's arm C1 | mass | V2Lac minus the pipeline as it runs | 37 | 17 | 13.1 | 18.8 | -5.8 [-17.2, 1.0] | -10.2 [-15.6, 0.3] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | chain's name, owner's arm C1 | kcal E0 | V2Lac minus V1L | 36 | 17 | 14.4 | 15.8 | -1.4 [-6.2, 2.9] | -0.3 [-1.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | chain's name, owner's arm C1 | kcal E0 | V2Lac minus the pipeline as it runs | 36 | 17 | 14.4 | 25.1 | -10.7 [-20.1, 0.0] | -10.6 [-16.1, -1.4] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | true name, owner's arm C1 | mass | V2Lac minus V1L | 37 | 17 | 13.1 | 14.4 | -1.3 [-10.1, 0.5] | -0.3 [-2.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | true name, owner's arm C1 | kcal E0 | V2Lac minus V1L | 36 | 17 | 14.4 | 15.8 | -1.4 [-6.2, 2.9] | -0.3 [-1.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | chain's name, the arm's own volume | mass | V2Lac minus V1L | 37 | 17 | 13.3 | 15.1 | -1.8 [-4.5, 3.4] | -0.2 [-1.3, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | chain's name, the arm's own volume | mass | V2Lac minus the pipeline as it runs | 37 | 17 | 13.3 | 19.1 | -5.8 [-9.2, 3.2] | -4.6 [-11.1, -0.1] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | chain's name, the arm's own volume | kcal E0 | V2Lac minus V1L | 36 | 17 | 15.7 | 14.8 | 0.9 [-3.4, 5.5] | -0.2 [-1.1, 0.0] | DISAGREE |
| ORN_T2 | chain's name, the arm's own volume | kcal E0 | V2Lac minus the pipeline as it runs | 36 | 17 | 15.7 | 21.7 | -6.1 [-11.6, 2.8] | -4.9 [-13.2, -0.1] | NO RESOLVABLE DIFFERENCE |

## Table L2b (version 2, after the look): the same pairs on all weighed objects, mass only, all 46 weighed development objects, line: all weighed objects

| arm | series | measure | pair A minus B | n | n fam | median APE A | median APE B | diff of medians [CI] | median of diffs [CI] | word |
|---|---|---|---|---|---|---|---|---|---|---|
| BASE | chain's name, the arm's own volume | mass | V2Lac minus V1L | 46 | 19 | 21.6 | 21.9 | -0.3 [-5.3, 5.6] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain's name, the arm's own volume | mass | V2Lac minus the pipeline as it runs | 46 | 19 | 21.6 | 22.2 | -0.7 [-6.1, 4.7] | 0.0 [-0.5, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain's name, owner's arm C1 | mass | V2Lac minus V1L | 46 | 19 | 19.1 | 19.2 | -0.1 [-4.7, 5.8] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain's name, owner's arm C1 | mass | V2Lac minus the pipeline as it runs | 46 | 19 | 19.1 | 22.2 | -3.1 [-10.5, 4.6] | -5.9 [-12.7, -1.7] | NO RESOLVABLE DIFFERENCE |
| BASE | true name, owner's arm C1 | mass | V2Lac minus V1L | 46 | 19 | 13.7 | 17.2 | -3.6 [-15.3, 0.5] | -0.3 [-3.2, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | chain's name, the arm's own volume | mass | V2Lac minus V1L | 46 | 19 | 18.7 | 20.4 | -1.7 [-4.6, 1.1] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | chain's name, the arm's own volume | mass | V2Lac minus the pipeline as it runs | 46 | 19 | 18.7 | 24.9 | -6.2 [-11.5, 0.0] | 0.0 [-4.1, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | chain's name, the arm's own volume | mass | V2Lac minus V1L | 46 | 19 | 19.4 | 18.5 | 0.9 [-2.5, 5.1] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | chain's name, the arm's own volume | mass | V2Lac minus the pipeline as it runs | 46 | 19 | 19.4 | 21.7 | -2.3 [-10.4, 2.8] | 0.0 [-3.8, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain's name, the arm's own volume | mass | V2Lac minus V1L | 46 | 19 | 24.4 | 21.5 | 2.9 [-0.3, 6.7] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain's name, the arm's own volume | mass | V2Lac minus the pipeline as it runs | 46 | 19 | 24.4 | 21.5 | 2.9 [-7.7, 8.6] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain's name, owner's arm C1 | mass | V2Lac minus V1L | 46 | 19 | 22.0 | 21.0 | 1.0 [-0.8, 6.9] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain's name, owner's arm C1 | mass | V2Lac minus the pipeline as it runs | 46 | 19 | 22.0 | 21.5 | 0.5 [-12.4, 8.5] | -2.5 [-13.7, 3.3] | DISAGREE |
| SEG | true name, owner's arm C1 | mass | V2Lac minus V1L | 46 | 19 | 13.7 | 17.2 | -3.6 [-15.3, 0.5] | -0.3 [-3.2, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | chain's name, the arm's own volume | mass | V2Lac minus V1L | 46 | 19 | 18.2 | 17.8 | 0.4 [-1.3, 4.6] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | chain's name, the arm's own volume | mass | V2Lac minus the pipeline as it runs | 46 | 19 | 18.2 | 20.5 | -2.3 [-11.8, 1.5] | 0.0 [-3.8, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | chain's name, the arm's own volume | mass | V2Lac minus V1L | 46 | 19 | 20.3 | 24.1 | -3.7 [-9.7, 4.1] | -0.2 [-3.2, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | chain's name, the arm's own volume | mass | V2Lac minus the pipeline as it runs | 46 | 19 | 20.3 | 25.4 | -5.0 [-16.0, 2.6] | -3.8 [-9.1, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | chain's name, owner's arm C1 | mass | V2Lac minus V1L | 46 | 19 | 13.7 | 17.2 | -3.6 [-15.3, 0.5] | -0.3 [-3.2, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | chain's name, owner's arm C1 | mass | V2Lac minus the pipeline as it runs | 46 | 19 | 13.7 | 25.4 | -11.7 [-25.5, -2.3] | -12.2 [-17.0, -1.5] | BETTER |
| GTM_T0 | true name, owner's arm C1 | mass | V2Lac minus V1L | 46 | 19 | 13.7 | 17.2 | -3.6 [-15.3, 0.5] | -0.3 [-3.2, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | chain's name, the arm's own volume | mass | V2Lac minus V1L | 46 | 19 | 13.7 | 18.8 | -5.1 [-9.5, 0.8] | -0.2 [-2.2, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | chain's name, the arm's own volume | mass | V2Lac minus the pipeline as it runs | 46 | 19 | 13.7 | 21.0 | -7.2 [-12.4, 1.2] | -4.3 [-10.8, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | chain's name, the arm's own volume | mass | V2Lac minus V1L | 46 | 19 | 19.8 | 24.3 | -4.5 [-9.6, 3.1] | -0.2 [-2.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | chain's name, the arm's own volume | mass | V2Lac minus the pipeline as it runs | 46 | 19 | 19.8 | 25.4 | -5.6 [-14.6, 2.3] | -3.5 [-9.7, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | chain's name, owner's arm C1 | mass | V2Lac minus V1L | 46 | 19 | 13.7 | 17.2 | -3.6 [-15.3, 0.5] | -0.3 [-3.2, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | chain's name, owner's arm C1 | mass | V2Lac minus the pipeline as it runs | 46 | 19 | 13.7 | 25.4 | -11.7 [-23.5, -1.8] | -11.0 [-16.0, -2.1] | BETTER |
| ORN_T0 | true name, owner's arm C1 | mass | V2Lac minus V1L | 46 | 19 | 13.7 | 17.2 | -3.6 [-15.3, 0.5] | -0.3 [-3.2, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | chain's name, the arm's own volume | mass | V2Lac minus V1L | 46 | 19 | 17.1 | 18.2 | -1.0 [-5.1, 0.6] | -0.2 [-2.1, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | chain's name, the arm's own volume | mass | V2Lac minus the pipeline as it runs | 46 | 19 | 17.1 | 20.9 | -3.8 [-9.4, 1.0] | -4.9 [-9.8, -0.1] | NO RESOLVABLE DIFFERENCE |

## Table L2c (version 2, after the look): extra, what step (c) would have done: V2Lc (steps (a) + (c), not in force) minus V2La, all 46 weighed development objects, line: declared primary (no mass_suspect)

Not part of the frozen version; shown because the rule of the freeze text removed step (c) and the reader may ask what it cost or gained on the pipeline's own names.

| arm | series | measure | pair A minus B | n | n fam | median APE A | median APE B | diff of medians [CI] | median of diffs [CI] | word |
|---|---|---|---|---|---|---|---|---|---|---|
| BASE | chain's name, the arm's own volume | mass | V2Lc minus V2La | 37 | 17 | 19.5 | 19.2 | 0.3 [-1.7, 4.2] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain's name, the arm's own volume | kcal E0 | V2Lc minus V2La | 36 | 17 | 25.3 | 25.3 | 0.0 [-2.2, 0.8] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain's name, owner's arm C1 | mass | V2Lc minus V2La | 37 | 17 | 14.1 | 14.1 | 0.0 [-5.6, 3.9] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain's name, owner's arm C1 | kcal E0 | V2Lc minus V2La | 36 | 17 | 20.7 | 20.7 | 0.0 [-11.3, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | true name, owner's arm C1 | mass | V2Lc minus V2La | 37 | 17 | 13.1 | 13.1 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | true name, owner's arm C1 | kcal E0 | V2Lc minus V2La | 36 | 17 | 14.4 | 14.4 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | chain's name, the arm's own volume | mass | V2Lc minus V2La | 37 | 17 | 18.0 | 18.0 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | chain's name, the arm's own volume | kcal E0 | V2Lc minus V2La | 36 | 17 | 21.9 | 21.9 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | chain's name, the arm's own volume | mass | V2Lc minus V2La | 37 | 17 | 22.4 | 18.1 | 4.3 [0.0, 9.8] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | chain's name, the arm's own volume | kcal E0 | V2Lc minus V2La | 36 | 17 | 20.1 | 18.5 | 1.6 [0.0, 10.4] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain's name, the arm's own volume | mass | V2Lc minus V2La | 37 | 17 | 16.8 | 16.8 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain's name, the arm's own volume | kcal E0 | V2Lc minus V2La | 36 | 17 | 23.2 | 23.2 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain's name, owner's arm C1 | mass | V2Lc minus V2La | 37 | 17 | 15.4 | 15.4 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain's name, owner's arm C1 | kcal E0 | V2Lc minus V2La | 36 | 17 | 21.3 | 21.3 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | true name, owner's arm C1 | mass | V2Lc minus V2La | 37 | 17 | 13.1 | 13.1 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | true name, owner's arm C1 | kcal E0 | V2Lc minus V2La | 36 | 17 | 14.4 | 14.4 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | chain's name, the arm's own volume | mass | V2Lc minus V2La | 37 | 17 | 18.7 | 13.6 | 5.1 [0.0, 9.8] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | chain's name, the arm's own volume | kcal E0 | V2Lc minus V2La | 36 | 17 | 20.1 | 18.5 | 1.6 [0.0, 9.3] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | chain's name, the arm's own volume | mass | V2Lc minus V2La | 37 | 17 | 17.2 | 17.2 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | chain's name, the arm's own volume | kcal E0 | V2Lc minus V2La | 36 | 17 | 18.7 | 18.7 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | chain's name, owner's arm C1 | mass | V2Lc minus V2La | 37 | 17 | 13.1 | 13.1 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | chain's name, owner's arm C1 | kcal E0 | V2Lc minus V2La | 36 | 17 | 14.4 | 14.4 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | true name, owner's arm C1 | mass | V2Lc minus V2La | 37 | 17 | 13.1 | 13.1 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | true name, owner's arm C1 | kcal E0 | V2Lc minus V2La | 36 | 17 | 14.4 | 14.4 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | chain's name, the arm's own volume | mass | V2Lc minus V2La | 37 | 17 | 13.0 | 13.0 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | chain's name, the arm's own volume | kcal E0 | V2Lc minus V2La | 36 | 17 | 16.0 | 16.0 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | chain's name, the arm's own volume | mass | V2Lc minus V2La | 37 | 17 | 16.2 | 16.2 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | chain's name, the arm's own volume | kcal E0 | V2Lc minus V2La | 36 | 17 | 18.9 | 18.9 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | chain's name, owner's arm C1 | mass | V2Lc minus V2La | 37 | 17 | 13.1 | 13.1 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | chain's name, owner's arm C1 | kcal E0 | V2Lc minus V2La | 36 | 17 | 14.4 | 14.4 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | true name, owner's arm C1 | mass | V2Lc minus V2La | 37 | 17 | 13.1 | 13.1 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | true name, owner's arm C1 | kcal E0 | V2Lc minus V2La | 36 | 17 | 14.4 | 14.4 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | chain's name, the arm's own volume | mass | V2Lc minus V2La | 37 | 17 | 13.3 | 13.3 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | chain's name, the arm's own volume | kcal E0 | V2Lc minus V2La | 36 | 17 | 15.7 | 15.7 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |

## Table B1 (version 2, after the look): the development table of section 6.3 with all 46 weighed objects, arm C1 at T0, ground-truth masks, true names, all 46 weighed development objects

Each object is priced with a table built without itself (V1L: version 1; V2La: version 2). The shipped rule on the shipped gate's volume is mode s on arm R0. `declared` = no mass_suspect object; `all` = all weighed objects. The same lines with the sam masks and for the 27 and 19 objects separately are in `b2_cells.csv`.

| sensor | line | series | n | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|---|---|
| ip | declared | volume, C1 (owner's primary arm) | 37 | 17 | 6.5 [2.9, 17.0] | 12.7 [7.1, 18.6] | 34.9 [16.2, 37.0] | 4.7 [-0.3, 14.4] |
| ip | declared | volume, R0 (shipped gate) | 37 | 17 | 16.3 [10.9, 23.9] | 20.4 [13.5, 27.6] | 47.3 [21.9, 49.3] | 15.9 [10.6, 21.7] |
| ip | declared | mass: V1L, function dsh on C1 | 37 | 17 | 14.3 [6.2, 24.0] | 21.5 [11.6, 31.6] | 43.5 [25.5, 67.6] | 1.5 [-6.0, 18.5] |
| ip | declared | mass: V2La, function dsh on C1 | 37 | 17 | 12.7 [6.4, 20.2] | 18.1 [11.1, 25.0] | 37.9 [18.3, 59.1] | 5.6 [-5.8, 14.6] |
| ip | declared | mass: the shipped rule on the shipped gate's volume (mode s on R0) | 37 | 17 | 19.3 [10.4, 35.8] | 29.0 [16.1, 42.1] | 61.4 [29.9, 65.5] | 5.2 [-11.9, 29.1] |
| ip | declared | kcal E0: V1L, function dsh on C1 | 36 | 17 | 16.3 [10.6, 19.9] | 24.5 [13.3, 36.7] | 57.9 [22.0, 70.1] | 1.0 [-15.3, 15.0] |
| ip | declared | kcal E0: V2La, function dsh on C1 | 36 | 17 | 14.7 [11.1, 19.7] | 20.3 [13.0, 27.7] | 37.3 [21.3, 59.1] | 2.6 [-13.9, 13.1] |
| ip | declared | kcal E0: the shipped rule on R0 | 36 | 17 | 26.2 [14.3, 35.7] | 32.8 [20.0, 46.2] | 62.9 [38.4, 85.9] | 1.6 [-16.3, 26.7] |
| ip | declared | kcal E1: V1L, function dsh on C1 | 36 | 17 | 13.8 [7.8, 32.0] | 27.5 [14.6, 41.0] | 57.9 [33.8, 78.4] | 4.5 [-6.0, 20.5] |
| ip | declared | kcal E1: V2La, function dsh on C1 | 36 | 17 | 13.8 [7.6, 27.5] | 23.1 [14.0, 31.7] | 48.4 [32.7, 59.1] | 6.6 [-5.8, 16.6] |
| ip | all | volume, C1 (owner's primary arm) | 46 | 19 | 7.5 [4.3, 16.4] | 13.2 [8.3, 18.2] | 34.9 [20.8, 37.7] | 4.5 [-0.3, 12.5] |
| ip | all | volume, R0 (shipped gate) | 46 | 19 | 16.6 [10.9, 23.8] | 21.0 [15.1, 27.0] | 47.5 [25.4, 53.2] | 15.9 [10.2, 21.5] |
| ip | all | mass: V1L, function dsh on C1 | 46 | 19 | 16.5 [7.3, 32.0] | 30.0 [18.7, 41.9] | 63.9 [36.4, 147.4] | 3.5 [-6.0, 18.5] |
| ip | all | mass: V2La, function dsh on C1 | 46 | 19 | 13.8 [7.3, 23.0] | 25.9 [17.1, 36.6] | 53.8 [35.6, 139.4] | 6.2 [-3.4, 14.5] |
| ip | all | mass: the shipped rule on the shipped gate's volume (mode s on R0) | 46 | 19 | 25.4 [14.1, 42.5] | 37.2 [23.7, 51.5] | 63.2 [52.7, 175.1] | 5.8 [-11.9, 29.1] |
| ip | all | kcal E0: V1L, function dsh on C1 | 45 | 19 | 16.9 [11.9, 28.9] | 31.5 [19.5, 43.8] | 69.3 [41.3, 127.0] | 1.5 [-14.1, 15.0] |
| ip | all | kcal E0: V2La, function dsh on C1 | 45 | 19 | 15.6 [12.8, 23.7] | 27.1 [18.6, 36.9] | 56.4 [32.9, 116.8] | 3.7 [-4.2, 13.1] |
| ip | all | kcal E0: the shipped rule on R0 | 45 | 19 | 30.6 [15.5, 38.4] | 39.2 [26.0, 53.3] | 68.1 [51.3, 152.9] | 3.7 [-15.5, 26.7] |
| ip | all | kcal E1: V1L, function dsh on C1 | 45 | 19 | 17.8 [9.8, 33.9] | 34.0 [21.4, 46.8] | 75.1 [52.2, 127.0] | 5.4 [-6.0, 20.5] |
| ip | all | kcal E1: V2La, function dsh on C1 | 45 | 19 | 15.3 [10.0, 31.7] | 29.5 [20.2, 39.8] | 56.6 [38.0, 121.0] | 10.0 [-3.6, 18.4] |
| v3b | declared | volume, C1 (owner's primary arm) | 37 | 17 | 6.2 [3.7, 9.9] | 11.1 [6.6, 16.1] | 34.2 [11.4, 41.6] | 1.7 [-2.3, 7.2] |
| v3b | declared | volume, R0 (shipped gate) | 37 | 17 | 11.8 [10.3, 16.3] | 18.5 [13.1, 25.0] | 48.3 [18.0, 61.8] | 10.5 [6.0, 15.7] |
| v3b | declared | mass: V1L, function dsh on C1 | 37 | 17 | 14.6 [10.2, 21.7] | 22.4 [13.7, 31.6] | 48.4 [26.4, 63.5] | 0.7 [-12.7, 14.2] |
| v3b | declared | mass: V2La, function dsh on C1 | 37 | 17 | 12.5 [7.7, 17.9] | 18.1 [11.4, 24.8] | 44.3 [21.5, 65.0] | 0.7 [-8.9, 10.5] |
| v3b | declared | mass: the shipped rule on the shipped gate's volume (mode s on R0) | 37 | 17 | 23.5 [11.8, 36.5] | 30.7 [20.0, 41.6] | 57.9 [41.4, 72.1] | 3.7 [-22.8, 22.9] |
| v3b | declared | kcal E0: V1L, function dsh on C1 | 36 | 17 | 15.8 [10.2, 26.1] | 25.9 [15.2, 37.5] | 55.9 [28.4, 77.0] | -3.7 [-15.8, 12.6] |
| v3b | declared | kcal E0: V2La, function dsh on C1 | 36 | 17 | 15.2 [10.1, 21.5] | 21.3 [13.5, 29.1] | 48.4 [25.2, 65.0] | -1.6 [-14.6, 10.1] |
| v3b | declared | kcal E0: the shipped rule on R0 | 36 | 17 | 27.1 [10.1, 41.9] | 33.3 [20.4, 46.3] | 70.2 [43.7, 82.6] | -1.2 [-30.4, 18.4] |
| v3b | declared | kcal E1: V1L, function dsh on C1 | 36 | 17 | 15.4 [9.4, 35.7] | 28.0 [15.7, 41.1] | 60.9 [35.7, 77.0] | 1.2 [-12.0, 14.2] |
| v3b | declared | kcal E1: V2La, function dsh on C1 | 36 | 17 | 14.1 [9.7, 21.5] | 23.0 [13.9, 32.3] | 53.5 [28.8, 65.0] | 2.0 [-3.3, 11.1] |
| v3b | all | volume, C1 (owner's primary arm) | 46 | 19 | 6.8 [4.4, 10.4] | 11.6 [7.7, 15.8] | 35.1 [13.8, 41.6] | 1.4 [-2.7, 6.4] |
| v3b | all | volume, R0 (shipped gate) | 46 | 19 | 11.8 [10.3, 16.1] | 18.9 [13.7, 24.9] | 50.2 [23.7, 61.8] | 10.4 [3.7, 12.7] |
| v3b | all | mass: V1L, function dsh on C1 | 46 | 19 | 16.9 [11.4, 26.6] | 29.6 [19.6, 40.4] | 64.5 [46.0, 124.0] | 0.0 [-12.0, 14.2] |
| v3b | all | mass: V2La, function dsh on C1 | 46 | 19 | 12.9 [9.2, 21.5] | 24.7 [16.8, 34.4] | 56.7 [36.2, 119.2] | 1.6 [-4.7, 10.8] |
| v3b | all | mass: the shipped rule on the shipped gate's volume (mode s on R0) | 46 | 19 | 23.9 [15.9, 39.0] | 37.3 [25.6, 49.9] | 73.4 [51.0, 153.6] | 2.7 [-21.7, 22.9] |
| v3b | all | kcal E0: V1L, function dsh on C1 | 45 | 19 | 21.9 [13.5, 30.2] | 31.6 [20.8, 42.9] | 67.2 [48.4, 109.9] | -2.3 [-15.4, 12.6] |
| v3b | all | kcal E0: V2La, function dsh on C1 | 45 | 19 | 16.0 [11.6, 23.6] | 26.9 [18.8, 36.2] | 64.3 [34.9, 105.6] | -1.1 [-14.1, 11.1] |
| v3b | all | kcal E0: the shipped rule on R0 | 45 | 19 | 31.2 [14.7, 42.5] | 38.6 [25.9, 52.0] | 75.6 [47.5, 128.3] | -0.8 [-24.6, 18.4] |
| v3b | all | kcal E1: V1L, function dsh on C1 | 45 | 19 | 19.2 [11.1, 38.4] | 33.2 [21.6, 45.4] | 71.7 [51.0, 109.9] | 0.7 [-11.0, 14.3] |
| v3b | all | kcal E1: V2La, function dsh on C1 | 45 | 19 | 15.3 [11.6, 29.0] | 28.2 [19.3, 38.2] | 64.3 [46.4, 105.6] | 2.1 [-2.5, 11.9] |

## Table B2 (version 2, after the look): paired lines of the development table with 46 objects, arm C1 at T0, ground-truth masks, all 46 weighed development objects

B1 = V2La minus V1L (function dsh on C1); B2 = V1L (dsh on C1) minus the shipped rule on the shipped gate's volume; B3 = V2La (dsh on C1) minus the shipped rule on the shipped gate's volume. A negative difference means the first has the lower error. Words as in stage K1.

| sensor | line | pair | measure | A minus B | n | n fam | median APE A | median APE B | diff of medians [CI] | median of diffs [CI] | word |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ip | declared | B1 | mass | V2La minus V1L, dsh on C1 | 37 | 17 | 12.7 | 14.3 | -1.7 [-7.8, 0.6] | -0.3 [-2.3, 0.0] | NO RESOLVABLE DIFFERENCE |
| ip | declared | B1 | kcal E0 | V2La minus V1L, dsh on C1 | 36 | 17 | 14.7 | 16.3 | -1.6 [-4.2, 1.6] | -0.2 [-1.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| ip | declared | B1 | kcal E1 | V2La minus V1L, dsh on C1 | 36 | 17 | 13.8 | 13.8 | 0.0 [-11.4, 1.9] | -0.3 [-1.5, 0.0] | NO RESOLVABLE DIFFERENCE |
| ip | declared | B2 | mass | V1L dsh on C1 minus the shipped rule on R0 | 37 | 17 | 14.3 | 19.3 | -4.9 [-15.0, 1.7] | -8.9 [-12.7, 0.0] | NO RESOLVABLE DIFFERENCE |
| ip | declared | B2 | kcal E0 | V1L dsh on C1 minus the shipped rule on R0 | 36 | 17 | 16.3 | 26.2 | -9.9 [-18.5, 0.3] | -9.0 [-14.3, -2.6] | NO RESOLVABLE DIFFERENCE |
| ip | declared | B3 | mass | V2La dsh on C1 minus the shipped rule on R0 | 37 | 17 | 12.7 | 19.3 | -6.6 [-19.9, -0.1] | -10.5 [-16.1, 0.0] | BETTER |
| ip | declared | B3 | kcal E0 | V2La dsh on C1 minus the shipped rule on R0 | 36 | 17 | 14.7 | 26.2 | -11.4 [-19.7, -0.2] | -11.4 [-16.4, -0.8] | BETTER |
| ip | all | B1 | mass | V2La minus V1L, dsh on C1 | 46 | 19 | 13.8 | 16.5 | -2.7 [-13.0, 0.4] | -0.3 [-3.2, 0.0] | NO RESOLVABLE DIFFERENCE |
| ip | all | B1 | kcal E0 | V2La minus V1L, dsh on C1 | 45 | 19 | 15.6 | 16.9 | -1.4 [-7.1, 1.1] | -0.3 [-1.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| ip | all | B1 | kcal E1 | V2La minus V1L, dsh on C1 | 45 | 19 | 15.3 | 17.8 | -2.6 [-11.7, 1.5] | -0.3 [-1.5, 0.0] | NO RESOLVABLE DIFFERENCE |
| ip | all | B2 | mass | V1L dsh on C1 minus the shipped rule on R0 | 46 | 19 | 16.5 | 25.4 | -8.9 [-15.0, 0.2] | -8.7 [-12.5, -0.1] | NO RESOLVABLE DIFFERENCE |
| ip | all | B2 | kcal E0 | V1L dsh on C1 minus the shipped rule on R0 | 45 | 19 | 16.9 | 30.6 | -13.6 [-18.4, -0.2] | -8.5 [-13.6, -1.1] | BETTER |
| ip | all | B3 | mass | V2La dsh on C1 minus the shipped rule on R0 | 46 | 19 | 13.8 | 25.4 | -11.6 [-25.4, -3.3] | -10.7 [-16.0, -3.1] | BETTER |
| ip | all | B3 | kcal E0 | V2La dsh on C1 minus the shipped rule on R0 | 45 | 19 | 15.6 | 30.6 | -15.0 [-20.3, -0.4] | -10.9 [-15.9, -4.4] | BETTER |
| v3b | declared | B1 | mass | V2La minus V1L, dsh on C1 | 37 | 17 | 12.5 | 14.6 | -2.0 [-7.0, 0.5] | -0.4 [-1.9, 0.0] | NO RESOLVABLE DIFFERENCE |
| v3b | declared | B1 | kcal E0 | V2La minus V1L, dsh on C1 | 36 | 17 | 15.2 | 15.8 | -0.6 [-8.5, 0.7] | -0.2 [-1.3, 0.0] | NO RESOLVABLE DIFFERENCE |
| v3b | declared | B1 | kcal E1 | V2La minus V1L, dsh on C1 | 36 | 17 | 14.1 | 15.4 | -1.3 [-14.3, 1.1] | -0.3 [-1.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| v3b | declared | B2 | mass | V1L dsh on C1 minus the shipped rule on R0 | 37 | 17 | 14.6 | 23.5 | -9.0 [-15.4, -0.3] | -9.3 [-13.7, -3.6] | BETTER |
| v3b | declared | B2 | kcal E0 | V1L dsh on C1 minus the shipped rule on R0 | 36 | 17 | 15.8 | 27.1 | -11.3 [-19.2, 2.0] | -8.5 [-14.2, -3.9] | NO RESOLVABLE DIFFERENCE |
| v3b | declared | B3 | mass | V2La dsh on C1 minus the shipped rule on R0 | 37 | 17 | 12.5 | 23.5 | -11.0 [-19.7, -2.6] | -11.9 [-16.4, -5.6] | BETTER |
| v3b | declared | B3 | kcal E0 | V2La dsh on C1 minus the shipped rule on R0 | 36 | 17 | 15.2 | 27.1 | -11.9 [-24.5, 1.7] | -12.7 [-17.1, -2.2] | NO RESOLVABLE DIFFERENCE |
| v3b | all | B1 | mass | V2La minus V1L, dsh on C1 | 46 | 19 | 12.9 | 16.9 | -4.0 [-14.3, -0.1] | -0.3 [-1.9, 0.0] | BETTER |
| v3b | all | B1 | kcal E0 | V2La minus V1L, dsh on C1 | 45 | 19 | 16.0 | 21.9 | -5.9 [-12.1, 0.5] | -0.2 [-1.7, 0.0] | NO RESOLVABLE DIFFERENCE |
| v3b | all | B1 | kcal E1 | V2La minus V1L, dsh on C1 | 45 | 19 | 15.3 | 19.2 | -3.8 [-14.3, 0.8] | -0.3 [-1.7, 0.0] | NO RESOLVABLE DIFFERENCE |
| v3b | all | B2 | mass | V1L dsh on C1 minus the shipped rule on R0 | 46 | 19 | 16.9 | 23.9 | -7.0 [-17.4, -1.9] | -8.8 [-13.1, -3.6] | BETTER |
| v3b | all | B2 | kcal E0 | V1L dsh on C1 minus the shipped rule on R0 | 45 | 19 | 21.9 | 31.2 | -9.3 [-17.1, -1.0] | -7.7 [-12.5, -3.9] | BETTER |
| v3b | all | B3 | mass | V2La dsh on C1 minus the shipped rule on R0 | 46 | 19 | 12.9 | 23.9 | -11.0 [-23.6, -4.7] | -12.3 [-19.0, -5.1] | BETTER |
| v3b | all | B3 | kcal E0 | V2La dsh on C1 minus the shipped rule on R0 | 45 | 19 | 16.0 | 31.2 | -15.3 [-22.3, -1.2] | -11.9 [-17.1, -3.4] | BETTER |

## Table R1 (version 2, after the look): the share of the weighed objects whose true value lies inside the 80 % range, arm C1 at T0, ground-truth masks, all 46 weighed development objects

The range of a value v is [v exp(-h), v exp(h)] with h the convolved half-width: the volume log-errors of the DEV items of the same arm, sensor and mask source (the file of version 1) combined with the residuals of the stage (version 1: `frozen/halfwidths.json`; version 2: `v2_candidate/halfwidths.json`), the half-width of the density source of the item (row or shipped rule). Each object is priced with a table built without itself. Interval: family bootstrap. These are development figures; no held-out check of the ranges of version 2 exists.

| line | sensor | measure | n obj | n fam | version 1 (V1L): inside the 80 % range | version 2 (V2La): inside the 80 % range | V1L: row / shipped rule | V2La: row / shipped rule |
|---|---|---|---|---|---|---|---|---|
| all | ip | mass | 46 | 19 | 29 of 46 (63.0 % [45.3, 80.4]) | 32 of 46 (69.6 % [55.6, 82.6]) | 27 / 19 | 43 / 3 |
| all | ip | kcal E0 | 45 | 19 | 33 of 45 (73.3 % [58.0, 86.7]) | 34 of 45 (75.6 % [60.0, 88.1]) | 26 / 19 | 42 / 3 |
| all | ip | kcal E1 | 45 | 19 | 34 of 45 (75.6 % [60.5, 88.9]) | 35 of 45 (77.8 % [63.9, 88.9]) | 26 / 19 | 42 / 3 |
| all | v3b | mass | 46 | 19 | 31 of 46 (67.4 % [48.9, 83.7]) | 34 of 46 (73.9 % [60.0, 86.0]) | 27 / 19 | 43 / 3 |
| all | v3b | kcal E0 | 45 | 19 | 31 of 45 (68.9 % [53.7, 82.2]) | 33 of 45 (73.3 % [58.3, 85.1]) | 26 / 19 | 42 / 3 |
| all | v3b | kcal E1 | 45 | 19 | 33 of 45 (73.3 % [57.5, 86.8]) | 33 of 45 (73.3 % [55.6, 86.4]) | 26 / 19 | 42 / 3 |
| declared | ip | mass | 37 | 17 | 26 of 37 (70.3 % [52.6, 87.5]) | 29 of 37 (78.4 % [63.6, 91.7]) | 24 / 13 | 35 / 2 |
| declared | ip | kcal E0 | 36 | 17 | 29 of 36 (80.6 % [66.7, 92.7]) | 30 of 36 (83.3 % [69.0, 93.9]) | 23 / 13 | 34 / 2 |
| declared | ip | kcal E1 | 36 | 17 | 30 of 36 (83.3 % [70.0, 94.7]) | 30 of 36 (83.3 % [70.4, 93.8]) | 23 / 13 | 34 / 2 |
| declared | v3b | mass | 37 | 17 | 28 of 37 (75.7 % [59.4, 90.5]) | 30 of 37 (81.1 % [66.7, 92.9]) | 24 / 13 | 35 / 2 |
| declared | v3b | kcal E0 | 36 | 17 | 27 of 36 (75.0 % [60.0, 87.9]) | 29 of 36 (80.6 % [66.7, 91.4]) | 23 / 13 | 34 / 2 |
| declared | v3b | kcal E1 | 36 | 17 | 29 of 36 (80.6 % [65.5, 93.0]) | 29 of 36 (80.6 % [62.1, 93.2]) | 23 / 13 | 34 / 2 |

