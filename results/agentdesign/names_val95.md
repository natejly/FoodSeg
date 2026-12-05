# Naming ceilings on the 95-scene validation table (DEVELOPMENT data: nothing here is a test result)

FROZEN1 = T2 capture, SAM 3 + A5 + A1. Shortlist = the A5 SigLIP 2 top-10 of the pass-A instance linked to the item by pixel overlap (`a5_*` columns of kcal_inputs.csv). The oracle-name kcal of an item is the ORN_T2 arm's kcal for the same item (as the design study); BASE has no oracle arm and no shortlist: re-priced true names. Intervals: scene-clustered, B = 10000, seed 0.

## Recall of the true name in the A5 shortlist of FROZEN1, by family (all 381 items)

| family | items | true name in top-10, exact % | true name in top-10, price % | true name is the top candidate, exact % | final name right, exact % | final name right, price % |
|---|---|---|---|---|---|---|
| Falafel | 95 | 52.6 [41.8, 63.0] | 52.6 [41.8, 63.0] | 1.1 [0.0, 3.6] | 2.1 [0.0, 5.6] | 2.1 [0.0, 5.6] |
| Crab cake | 78 | 6.4 [1.4, 12.0] | 15.4 [7.8, 23.5] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| Kiwi | 91 | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 76.9 [68.6, 84.8] | 78.0 [68.1, 86.7] | 91.2 [85.1, 96.4] |
| Tomato+Tomato_slice | 88 | 62.5 [54.3, 71.0] | 67.0 [58.7, 75.3] | 54.5 [47.2, 61.8] | 43.2 [34.4, 52.1] | 55.7 [48.1, 63.2] |
| Yeast_bread | 29 | 0.0 [0.0, 0.0] | 96.6 [88.5, 100.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 89.7 [76.9, 100.0] |
| all | 381 | 52.8 [48.2, 57.2] | 63.0 [58.3, 67.7] | 31.2 [26.8, 35.6] | 29.1 [24.6, 33.8] | 42.0 [37.2, 46.9] |

## The same for SEG (stock capture)

| family | items | true name in top-10, exact % | true name in top-10, price % | true name is the top candidate, exact % | final name right, exact % | final name right, price % |
|---|---|---|---|---|---|---|
| Falafel | 95 | 49.5 [39.0, 60.0] | 49.5 [39.0, 60.0] | 1.1 [0.0, 3.6] | 1.1 [0.0, 3.6] | 1.1 [0.0, 3.6] |
| Crab cake | 78 | 7.7 [2.5, 13.9] | 16.7 [8.9, 25.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| Kiwi | 91 | 98.9 [96.2, 100.0] | 98.9 [96.2, 100.0] | 79.1 [70.6, 87.4] | 75.8 [66.3, 84.5] | 90.1 [84.0, 95.5] |
| Tomato+Tomato_slice | 88 | 67.0 [58.8, 75.5] | 69.3 [61.0, 77.6] | 54.5 [47.2, 61.8] | 37.5 [28.4, 46.8] | 54.5 [46.3, 62.5] |
| Yeast_bread | 29 | 0.0 [0.0, 0.0] | 96.6 [88.5, 100.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 86.2 [72.4, 96.9] |
| all | 381 | 53.0 [48.3, 57.6] | 62.7 [57.9, 67.5] | 31.8 [27.4, 36.1] | 27.0 [22.5, 31.5] | 40.9 [36.2, 45.8] |

## BASE: does the shipped 8B namer's name set hold the true name? (no shortlist, no scores)

| family | items | true name in the 8B name set, exact % | true name in the 8B name set, price % | final name right, exact % | final name right, price % |
|---|---|---|---|---|---|
| Falafel | 95 | 3.2 [0.0, 8.6] | 8.4 [1.0, 18.6] | 3.2 [0.0, 8.6] | 8.4 [1.0, 18.6] |
| Crab cake | 78 | 0.0 [0.0, 0.0] | 1.3 [0.0, 4.3] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| Kiwi | 91 | 96.7 [92.4, 100.0] | 98.9 [96.2, 100.0] | 63.7 [50.6, 75.0] | 67.0 [54.3, 77.9] |
| Tomato+Tomato_slice | 88 | 31.8 [24.0, 39.7] | 86.4 [76.6, 94.5] | 22.7 [15.1, 31.0] | 59.1 [47.5, 71.3] |
| Yeast_bread | 29 | 0.0 [0.0, 0.0] | 27.6 [12.0, 44.8] | 0.0 [0.0, 0.0] | 20.7 [6.9, 36.7] |
| all | 381 | 31.2 [26.7, 35.9] | 48.0 [42.4, 53.7] | 21.3 [16.4, 26.4] | 33.3 [27.6, 39.2] |

## Plate kcal ceilings from naming, FROZEN1 (pop55: 55 plates)

| state | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | change in median APE (points) [CI] | change in mean APE (points) [CI] |
|---|---|---|---|---|---|
| FROZEN1 as built | 26.3 [22.7, 32.4] | -22.7 [-31.3, -13.6] | 30.4 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| perfect chooser, true name EXACT on the top-10 (others keep FROZEN1's name) | 22.7 [17.3, 26.3] | -16.0 [-23.2, -5.9] | 24.2 | -3.6 [-11.5, -0.0] | -6.2 [-10.4, -2.2] |
| perfect chooser, price-equivalent name on the top-10 | 21.1 [19.2, 26.1] | -19.6 [-23.2, -7.3] | 24.0 | -5.2 [-11.8, -0.9] | -6.4 [-10.7, -2.5] |
| oracle names and counts (ORN_T2) | 7.5 [5.4, 9.0] | 1.2 [-2.4, 4.3] | 9.7 | -18.8 [-26.0, -14.6] | -20.7 [-25.8, -15.6] |

## One or two user questions per plate, FROZEN1 (pop55); the user states the true name of the asked item; every trigger of the design study

| questions per plate | which item is asked | per-plate kcal APE median % [CI] | mean APE % | change in median APE (points) [CI] | change in mean APE (points) [CI] | share of the oracle's mean gain % | mean APE minus random's (points) [CI] |
|---|---|---|---|---|---|---|---|
| 0 | none | 26.3 [22.7, 32.4] | 30.4 |  |  |  |  |
| 1 | oracle | 10.9 [6.1, 13.1] | 12.3 | -15.4 [-23.8, -11.4] | -18.1 [-22.1, -14.3] | 100 |  |
| 1 | largest_pred_kcal | 28.0 [22.3, 32.4] | 28.1 | 1.7 [-6.0, 6.4] | -2.2 [-6.6, 1.9] | 12 | 3.2 [0.0, 6.4] |
| 1 | smallest_margin | 23.4 [20.6, 28.6] | 25.9 | -2.9 [-9.7, 0.7] | -4.4 [-8.8, -0.4] | 25 | 1.0 [-2.0, 3.9] |
| 1 | lowest_chosen_rank | 14.6 [12.2, 20.5] | 18.0 | -11.7 [-19.3, -5.5] | -12.4 [-17.9, -6.8] | 69 | -7.0 [-10.6, -3.1] |
| 1 | largest_expected_loss | 20.6 [13.6, 25.4] | 21.7 | -5.7 [-15.6, 0.5] | -8.6 [-14.1, -3.2] | 48 | -3.2 [-7.0, 0.7] |
| 1 | random | 23.6 [21.5, 26.6] | 24.9 | -2.7 [-8.4, -0.0] | -5.4 [-7.8, -3.0] | 30 |  |
| 2 | oracle | 5.9 [2.8, 8.9] | 8.5 | -20.4 [-27.8, -15.9] | -21.8 [-26.3, -17.3] | 100 |  |
| 2 | largest_pred_kcal | 13.6 [11.8, 19.0] | 18.0 | -12.7 [-20.1, -6.0] | -12.4 [-17.7, -7.0] | 57 | -1.7 [-5.0, 1.8] |
| 2 | smallest_margin | 14.6 [11.3, 20.6] | 18.1 | -11.7 [-19.5, -5.6] | -12.3 [-16.9, -7.8] | 56 | -1.6 [-4.4, 1.3] |
| 2 | lowest_chosen_rank | 11.9 [8.0, 16.1] | 14.4 | -14.4 [-23.3, -8.8] | -16.0 [-21.5, -10.4] | 73 | -5.3 [-7.9, -2.5] |
| 2 | largest_expected_loss | 10.9 [6.9, 14.6] | 12.8 | -15.4 [-24.0, -10.0] | -17.6 [-22.7, -12.3] | 81 | -6.9 [-9.4, -4.3] |
| 2 | random | 18.7 [17.8, 20.6] | 19.7 | -7.6 [-14.2, -3.8] | -10.7 [-15.0, -6.6] | 49 |  |

## BASE: ceiling of a perfect chooser over the 8B namer's own name set (pop55: 55 plates)

| state | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | change in median APE (points) [CI] | change in mean APE (points) [CI] |
|---|---|---|---|---|---|
| BASE as built | 53.0 [44.0, 56.2] | -50.5 [-55.8, -39.1] | 52.5 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| perfect chooser from the 8B name set, true name EXACT in it | 53.0 [42.0, 59.4] | -51.9 [-56.0, -37.9] | 51.9 | 0.0 [-4.9, 4.6] | -0.5 [-5.2, 2.7] |
| perfect chooser from the 8B name set, price-equivalent name in it | 52.9 [44.0, 56.9] | -51.9 [-56.2, -39.2] | 50.0 | -0.1 [-6.0, 4.0] | -2.5 [-10.8, 3.0] |
| true names (re-priced) | 8.9 [5.7, 9.4] | 4.4 [-0.1, 9.2] | 10.7 | -44.1 [-50.1, -34.7] | -41.7 [-51.0, -33.2] |

## The same for BASE (pop55): only the triggers that need no shortlist (BASE's namer returns a name set without scores)

| questions per plate | which item is asked | per-plate kcal APE median % [CI] | mean APE % | change in median APE (points) [CI] | change in mean APE (points) [CI] | share of the oracle's mean gain % | mean APE minus random's (points) [CI] |
|---|---|---|---|---|---|---|---|
| 0 | none | 53.0 [44.0, 56.2] | 52.5 |  |  |  |  |
| 1 | oracle | 13.7 [8.7, 18.8] | 18.5 | -39.3 [-43.8, -30.2] | -33.9 [-40.5, -27.8] | 100 |  |
| 1 | largest_pred_kcal | 47.0 [30.8, 55.8] | 43.5 | -6.0 [-19.6, 2.6] | -9.0 [-16.5, -2.6] | 26 | 3.3 [-3.5, 9.2] |
| 1 | random | 38.3 [32.7, 40.6] | 40.2 | -14.7 [-18.8, -9.7] | -12.2 [-14.8, -9.8] | 36 |  |
| 2 | oracle | 6.0 [4.4, 9.3] | 11.4 | -47.0 [-51.6, -37.3] | -41.0 [-49.9, -33.4] | 100 |  |
| 2 | largest_pred_kcal | 24.4 [21.2, 32.2] | 27.6 | -28.6 [-33.9, -18.3] | -24.8 [-34.0, -17.1] | 61 | -2.1 [-8.5, 3.0] |
| 2 | random | 26.5 [23.4, 30.6] | 29.8 | -26.5 [-30.5, -18.3] | -22.7 [-27.5, -18.0] | 55 |  |

## Expected-value pricing over the A5 shortlist scores, FROZEN1 (pop55)

| pricing | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % |
|---|---|---|---|
| chosen name (as built) | 26.3 [22.7, 32.4] | -22.7 [-31.3, -13.6] | 30.4 |
| SigLIP 2 top-1 name priced alone | 21.3 [13.6, 24.8] | -8.5 [-20.3, -3.5] | 22.5 |
| expected kcal over the raw top-5 distribution (softmax, tau 0.01) | 14.4 [12.6, 22.1] | -12.1 [-16.1, -1.0] | 20.1 |
| anchored: chosen name keeps q = 0.42 (= this arm's price-level accuracy on VAL, not tuned) | 19.8 [13.4, 26.9] | -11.3 [-23.6, -3.4] | 21.6 |
| anchored: chosen name keeps q = 0.5 | 20.4 [12.8, 26.3] | -12.8 [-25.4, -3.9] | 22.4 |
| anchored: chosen name keeps q = 0.71 | 22.3 [16.3, 27.5] | -17.9 [-26.0, -12.6] | 25.3 |
| anchored: chosen name keeps q = 0.85 | 23.6 [20.2, 30.1] | -20.2 [-28.0, -14.7] | 27.6 |

Paired change against the chosen name (median / mean of per-plate APE, points [CI]): SigLIP 2 top-1 name priced alone: -5.0 [-15.8, 0.2] / -7.9 [-14.1, -1.5]; expected kcal over the raw top-5 distribution (s: -11.8 [-18.0, -2.8] / -10.2 [-15.4, -5.0]; anchored: -6.5 [-16.1, -1.0] / -8.8 [-13.1, -4.6]; anchored: -5.9 [-14.9, 0.0] / -8.0 [-11.7, -4.3]; anchored: -4.0 [-9.9, 0.2] / -5.0 [-7.1, -2.9]; anchored: -2.7 [-7.5, 0.2] / -2.8 [-3.9, -1.7]

## Plate kcal ceilings from naming, FROZEN1 (pop95: 95 plates)

| state | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | change in median APE (points) [CI] | change in mean APE (points) [CI] |
|---|---|---|---|---|---|
| FROZEN1 as built | 31.1 [24.9, 37.0] | -26.2 [-32.5, -20.2] | 32.3 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| perfect chooser, true name EXACT on the top-10 (others keep FROZEN1's name) | 19.6 [15.0, 22.0] | -10.8 [-18.9, -3.7] | 21.9 | -11.5 [-18.3, -5.7] | -10.4 [-13.8, -7.1] |
| perfect chooser, price-equivalent name on the top-10 | 19.6 [16.5, 21.1] | -13.6 [-19.6, -6.1] | 21.3 | -11.5 [-18.0, -5.7] | -11.0 [-14.7, -7.4] |
| oracle names and counts (ORN_T2) | 7.8 [6.3, 8.8] | -0.4 [-2.4, 1.7] | 9.4 | -23.3 [-29.5, -17.0] | -22.9 [-27.1, -18.8] |

## One or two user questions per plate, FROZEN1 (pop95); the user states the true name of the asked item; every trigger of the design study

| questions per plate | which item is asked | per-plate kcal APE median % [CI] | mean APE % | change in median APE (points) [CI] | change in mean APE (points) [CI] | share of the oracle's mean gain % | mean APE minus random's (points) [CI] |
|---|---|---|---|---|---|---|---|
| 0 | none | 31.1 [24.9, 37.0] | 32.3 |  |  |  |  |
| 1 | oracle | 10.8 [6.8, 13.1] | 12.4 | -20.3 [-26.4, -14.1] | -19.9 [-23.0, -16.8] | 100 |  |
| 1 | largest_pred_kcal | 26.4 [22.3, 31.1] | 26.7 | -4.8 [-10.9, 1.6] | -5.6 [-9.3, -2.0] | 28 | 0.3 [-2.5, 2.9] |
| 1 | smallest_margin | 24.5 [20.2, 28.7] | 26.7 | -6.6 [-12.8, -1.4] | -5.6 [-9.0, -2.4] | 28 | 0.3 [-2.3, 2.8] |
| 1 | lowest_chosen_rank | 16.0 [14.0, 20.6] | 20.4 | -15.1 [-21.3, -7.2] | -11.9 [-15.7, -7.9] | 60 | -6.0 [-8.8, -3.1] |
| 1 | largest_expected_loss | 20.9 [16.0, 25.1] | 22.2 | -10.2 [-16.6, -2.7] | -10.1 [-14.2, -6.0] | 51 | -4.3 [-7.1, -1.3] |
| 1 | random | 26.2 [22.9, 29.0] | 26.5 | -4.9 [-9.2, -0.7] | -5.8 [-7.7, -4.0] | 29 |  |
| 2 | oracle | 6.2 [4.3, 7.5] | 8.3 | -24.9 [-31.0, -18.6] | -24.0 [-27.7, -20.4] | 100 |  |
| 2 | largest_pred_kcal | 14.6 [11.8, 16.5] | 18.1 | -16.5 [-23.2, -10.3] | -14.2 [-18.4, -10.0] | 59 | -2.4 [-4.9, 0.1] |
| 2 | smallest_margin | 15.5 [12.5, 20.6] | 19.2 | -15.6 [-21.7, -8.2] | -13.1 [-16.9, -9.4] | 54 | -1.3 [-3.7, 1.1] |
| 2 | lowest_chosen_rank | 12.2 [8.9, 15.1] | 15.4 | -19.0 [-25.2, -11.4] | -16.9 [-21.1, -12.5] | 70 | -5.1 [-7.3, -2.9] |
| 2 | largest_expected_loss | 11.5 [8.8, 14.0] | 13.8 | -19.6 [-26.2, -12.8] | -18.5 [-22.7, -14.2] | 77 | -6.7 [-8.8, -4.6] |
| 2 | random | 20.2 [18.2, 22.4] | 20.5 | -10.9 [-16.6, -5.2] | -11.8 [-15.0, -8.6] | 49 |  |

## BASE: ceiling of a perfect chooser over the 8B namer's own name set (pop95: 95 plates)

| state | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % | change in median APE (points) [CI] | change in mean APE (points) [CI] |
|---|---|---|---|---|---|
| BASE as built | 54.3 [49.8, 57.8] | -51.6 [-55.8, -44.0] | 51.9 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| perfect chooser from the 8B name set, true name EXACT in it | 54.6 [50.0, 60.2] | -53.1 [-59.3, -47.0] | 52.2 | 0.4 [-1.4, 5.1] | 0.4 [-2.5, 2.6] |
| perfect chooser from the 8B name set, price-equivalent name in it | 54.4 [48.8, 60.2] | -53.2 [-58.3, -47.0] | 50.5 | 0.1 [-3.1, 4.1] | -1.3 [-6.4, 2.6] |
| true names (re-priced) | 8.7 [6.0, 9.4] | 3.5 [-0.1, 6.4] | 10.2 | -45.5 [-50.8, -40.6] | -41.6 [-48.0, -35.6] |

## The same for BASE (pop95): only the triggers that need no shortlist (BASE's namer returns a name set without scores)

| questions per plate | which item is asked | per-plate kcal APE median % [CI] | mean APE % | change in median APE (points) [CI] | change in mean APE (points) [CI] | share of the oracle's mean gain % | mean APE minus random's (points) [CI] |
|---|---|---|---|---|---|---|---|
| 0 | none | 54.3 [49.8, 57.8] | 51.9 |  |  |  |  |
| 1 | oracle | 13.7 [11.1, 17.3] | 17.4 | -40.5 [-44.2, -35.4] | -34.5 [-39.0, -30.0] | 100 |  |
| 1 | largest_pred_kcal | 43.1 [29.4, 50.1] | 40.8 | -11.2 [-24.5, -3.7] | -11.1 [-16.9, -5.7] | 32 | 0.8 [-4.1, 5.4] |
| 1 | random | 38.1 [34.5, 41.7] | 40.0 | -16.2 [-18.2, -12.5] | -11.9 [-13.9, -9.8] | 35 |  |
| 2 | oracle | 6.5 [4.6, 9.3] | 10.2 | -47.8 [-51.6, -42.0] | -41.6 [-47.5, -36.1] | 100 |  |
| 2 | largest_pred_kcal | 22.6 [19.8, 26.5] | 26.8 | -31.6 [-36.4, -25.3] | -25.1 [-31.7, -18.9] | 60 | -2.0 [-6.4, 2.0] |
| 2 | random | 28.6 [24.8, 30.3] | 28.8 | -25.6 [-30.6, -21.4] | -23.1 [-26.9, -19.3] | 55 |  |

## Expected-value pricing over the A5 shortlist scores, FROZEN1 (pop95)

| pricing | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % |
|---|---|---|---|
| chosen name (as built) | 31.1 [24.9, 37.0] | -26.2 [-32.5, -20.2] | 32.3 |
| SigLIP 2 top-1 name priced alone | 24.8 [20.3, 28.5] | -9.6 [-21.3, -3.7] | 29.0 |
| expected kcal over the raw top-5 distribution (softmax, tau 0.01) | 17.9 [14.2, 25.2] | -12.1 [-16.1, -6.1] | 26.0 |
| anchored: chosen name keeps q = 0.42 (= this arm's price-level accuracy on VAL, not tuned) | 21.7 [16.4, 27.2] | -16.4 [-23.1, -10.3] | 26.8 |
| anchored: chosen name keeps q = 0.5 | 22.4 [18.2, 27.0] | -18.9 [-25.4, -12.1] | 27.1 |
| anchored: chosen name keeps q = 0.71 | 26.0 [21.8, 29.8] | -22.3 [-27.5, -16.3] | 28.9 |
| anchored: chosen name keeps q = 0.85 | 27.0 [22.6, 33.4] | -23.4 [-30.1, -19.4] | 30.4 |

Paired change against the chosen name (median / mean of per-plate APE, points [CI]): SigLIP 2 top-1 name priced alone: -6.4 [-13.0, 1.0] / -3.3 [-9.0, 3.3]; expected kcal over the raw top-5 distribution (s: -13.2 [-19.3, -3.4] / -6.3 [-11.4, -0.6]; anchored: -9.4 [-15.3, -2.3] / -5.5 [-9.6, -1.1]; anchored: -8.8 [-14.0, -0.9] / -5.2 [-8.8, -1.3]; anchored: -5.1 [-9.2, -0.3] / -3.4 [-5.5, -1.2]; anchored: -4.1 [-6.6, 0.0] / -1.9 [-3.0, -0.7]

## Do cheap signals flag the price-wrong names of FROZEN1?

| signal | AUROC for the price-wrong names (221 of 381 items) |
|---|---|
| small SigLIP 2 top-1 minus top-2 margin | 0.59 |
| chosen name sits low in the shortlist | 0.80 |
| chooser overrode the retrieval top-1 | 0.72 |
| expected absolute kcal loss under the shortlist distribution | 0.83 |

