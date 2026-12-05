# 21-plate design study against the 95-scene validation table (both DEVELOPMENT data)

Left: `results/agentdesign/{ladder_dev21,names_dev21,density_ceilings}.json` (21 plates, 66 items, 25 foods; the plates helped choose FROZEN-1's parts); middle: the 55 plates of the kcal population of the validation table (226 items, five families); right: all 95 validation scenes (sensitivity, mass-suspect items included). Intervals scene-clustered, B = 10000, seed 0. Rows marked 'change' are paired against the same table's as-built state. Triggers of the 21-plate study were looked at on those plates; on the validation table they are applied unchanged.

| quantity | 21 development plates | VAL: 55 plates (kcal population) | VAL: all 95 scenes |
|---|---|---|---|
| FROZEN1 as built: per-plate APE median [CI]; mean | 21.8 [5.7, 31.5]; mean 20.2 | 26.3 [22.7, 32.4]; mean 30.4 | 31.1 [24.9, 37.0]; mean 32.3 |
| FROZEN1 as built: signed median [CI] | -2.9 [-21.8, 1.5] | -22.7 [-31.3, -13.6] | -26.2 [-32.5, -20.2] |
| + true names and counts (ORN_T2 / re-priced) | 9.4 [5.7, 16.7]; mean 13.4 | 7.5 [5.3, 9.0]; mean 9.7 | 7.9 [6.3, 8.8]; mean 9.4 |
|    ORN_T2 itself | see above | 7.5 [5.4, 9.0]; mean 9.7 | 7.8 [6.3, 8.8]; mean 9.4 |
| + true volume as well | 4.5 [3.4, 10.0]; mean 8.9 | 6.9 [3.5, 9.0]; mean 7.0 | 6.6 [4.8, 9.0]; mean 7.6 |
| from FROZEN1, true volume only | 11.3 [4.2, 21.4] | 27.8 [21.8, 35.2] | 33.8 [27.8, 38.2] |
| from FROZEN1, true kcal per mL only (density x kcal/g) | 10.1 [5.7, 15.7] | 7.5 [4.7, 9.3] | 7.7 [5.9, 9.3] |
| from true names: only the volume error left | 9.4 [2.7, 13.7] (16 plates) | 7.5 [4.7, 9.3] | 7.7 [5.9, 9.3] |
| from true names: only the density error left | 3.3 [2.3, 11.0] (16 plates) | 7.6 [2.9, 9.6] | 6.9 [4.3, 8.9] |
| from true names: only the kcal-per-gram error left | 2.9 [1.7, 11.6] (16 plates) | 1.3 [0.7, 1.4] | 1.1 [0.9, 1.3] |
| bias share of the mean square, FROZEN1 as built (%) | 6 | 30 | 33 |
| APE after one LOO global factor, FROZEN1 (median) | 20.2 | 27.6 (gain -1.3 [-12.0, 10.6]) | 25.6 (gain 5.5 [-2.0, 13.1]) |
| BASE as built: per-plate APE median [CI]; signed | 32.0 [18.6, 66.7]; -31.9 | 53.0 [44.0, 56.2]; -50.5 | 54.3 [49.8, 57.8]; -51.6 |
| APE after one LOO global factor, BASE (median) | 55.9 | 36.7 | 36.6 |
| FROZEN1 names exact / price-equivalent (items) | 39 / 47 of 66 | 111 / 160 of 381 |  |
| FROZEN1 true name absent from the plate's names / on the wrong item (exact, items) | 26 / 1 | 269 / 1 |  |
| extra item kcal APE of a price-wrong name against the oracle name (median; mean, points) | 36.0; 77.7 | 53.5; 48.3 |  |
| top-10 recall of the true name, exact (items) | 86.4 % | 52.8 [48.2, 57.2] % |  |
| perfect chooser on the top-10: per-plate APE median [CI]; mean | 13.6 [5.2, 30.1]; mean 17.3 | 22.7 [17.3, 26.3]; mean 24.2 | 19.6 [15.0, 22.0]; mean 21.9 |
|    change in median / mean APE (points) | -8.2 / -2.8 | -3.6 [-11.5, -0.0] / -6.2 [-10.4, -2.2] | -11.5 [-18.3, -5.7] / -10.4 [-13.8, -7.1] |
| perfect names (ORN_T2): change in median / mean APE (points) | -12.3 / -6.8 | -18.8 [-26.0, -14.6] / -20.7 [-25.8, -15.6] | -23.3 [-29.5, -17.0] / -22.9 [-27.1, -18.8] |
| 1 question(s), oracle: median APE [CI]; mean; change in mean [CI]; share of the oracle's mean gain | 10.0 [5.7, 21.8]; 13.8; -6.4; 100 % | 10.9 [6.1, 13.1]; 12.3; -18.1 [-22.1, -14.3]; 100 % | 10.8 [6.8, 13.1]; 12.4; -19.9 [-23.0, -16.8]; 100 % |
| 1 question(s), largest_pred_kcal: median APE [CI]; mean; change in mean [CI]; share of the oracle's mean gain | 23.3 [10.0, 29.3]; 20.5; +0.4; -6 % | 28.0 [22.3, 32.4]; 28.1; -2.2 [-6.6, 1.9]; 12 % | 26.4 [22.3, 31.1]; 26.7; -5.6 [-9.3, -2.0]; 28 % |
| 1 question(s), smallest_margin: median APE [CI]; mean; change in mean [CI]; share of the oracle's mean gain | 21.9 [8.0, 29.3]; 20.2; +0.1; -1 % | 23.4 [20.6, 28.6]; 25.9; -4.4 [-8.8, -0.4]; 25 % | 24.5 [20.2, 28.7]; 26.7; -5.6 [-9.0, -2.4]; 28 % |
| 1 question(s), lowest_chosen_rank: median APE [CI]; mean; change in mean [CI]; share of the oracle's mean gain | 21.9 [12.0, 25.2]; 19.6; -0.5; 8 % | 14.6 [12.2, 20.5]; 18.0; -12.4 [-17.9, -6.8]; 69 % | 16.0 [14.0, 20.6]; 20.4; -11.9 [-15.7, -7.9]; 60 % |
| 1 question(s), largest_expected_loss: median APE [CI]; mean; change in mean [CI]; share of the oracle's mean gain | 23.3 [8.0, 30.5]; 21.4; +1.2; -19 % | 20.6 [13.6, 25.4]; 21.7; -8.6 [-14.1, -3.2]; 48 % | 20.9 [16.0, 25.1]; 22.2; -10.1 [-14.2, -6.0]; 51 % |
| 1 question(s), random: median APE [CI]; mean; change in mean [CI]; share of the oracle's mean gain | 21.8 [8.0, 30.2]; 19.4; -0.7; 11 % | 23.6 [21.5, 26.6]; 24.9; -5.4 [-7.8, -3.0]; 30 % | 26.2 [22.9, 29.0]; 26.5; -5.8 [-7.7, -4.0]; 29 % |
| 2 question(s), oracle: median APE [CI]; mean; change in mean [CI]; share of the oracle's mean gain | 9.4 [5.2, 16.7]; 12.6; -7.6; 100 % | 5.9 [2.8, 8.9]; 8.5; -21.8 [-26.3, -17.3]; 100 % | 6.2 [4.3, 7.5]; 8.3; -24.0 [-27.7, -20.4]; 100 % |
| 2 question(s), largest_pred_kcal: median APE [CI]; mean; change in mean [CI]; share of the oracle's mean gain | 21.9 [8.0, 25.2]; 18.9; -1.2; 16 % | 13.6 [11.8, 19.0]; 18.0; -12.4 [-17.7, -7.0]; 57 % | 14.6 [11.8, 16.5]; 18.1; -14.2 [-18.4, -10.0]; 59 % |
| 2 question(s), smallest_margin: median APE [CI]; mean; change in mean [CI]; share of the oracle's mean gain | 16.7 [8.0, 23.3]; 17.6; -2.5; 34 % | 14.6 [11.3, 20.6]; 18.1; -12.3 [-16.9, -7.8]; 56 % | 15.5 [12.5, 20.6]; 19.2; -13.1 [-16.9, -9.4]; 54 % |
| 2 question(s), lowest_chosen_rank: median APE [CI]; mean; change in mean [CI]; share of the oracle's mean gain | 11.7 [5.7, 21.9]; 14.4; -5.8; 76 % | 11.9 [8.0, 16.1]; 14.4; -16.0 [-21.5, -10.4]; 73 % | 12.2 [8.9, 15.1]; 15.4; -16.9 [-21.1, -12.5]; 70 % |
| 2 question(s), largest_expected_loss: median APE [CI]; mean; change in mean [CI]; share of the oracle's mean gain | 13.6 [7.0, 22.1]; 15.4; -4.7; 63 % | 10.9 [6.9, 14.6]; 12.8; -17.6 [-22.7, -12.3]; 81 % | 11.5 [8.8, 14.0]; 13.8; -18.5 [-22.7, -14.2]; 77 % |
| 2 question(s), random: median APE [CI]; mean; change in mean [CI]; share of the oracle's mean gain | 17.5 [13.6, 23.6]; 17.7; -2.4; 32 % | 18.7 [17.8, 20.6]; 19.7; -10.7 [-15.0, -6.6]; 49 % | 20.2 [18.2, 22.4]; 20.5; -11.8 [-15.0, -8.6]; 49 % |
| trigger AUROC for price-wrong names: margin / chosen rank / overrode top-1 / expected loss | 0.70 / 0.75 / 0.60 / 0.64 | 0.59 / 0.80 / 0.72 / 0.83 |  |
| density rule at oracle names: true density of the item (D swap) (mean APE; change vs table, points) | 11.5 (-3.6) | 8.2 (-1.4 [-3.5, 0.5]) | 8.6 (-0.8 [-2.4, 0.8]) |
| density rule at oracle names: leave-one-asset-out mean true density of the same name (a pe (mean APE; change vs table, points) | 15.8 (+0.6) | 9.0 (-0.6 [-2.6, 1.2]) | 9.0 (-0.4 [-1.9, 1.2]) |
| density rule at oracle names: median over the sources' top rows (no choice made) (mean APE; change vs table, points) | 23.4 (+8.2) | 20.4 (10.8 [7.2, 14.2]) | 20.3 (11.0 [8.5, 13.4]) |
| density rule at oracle names: oracle best SOURCE per item (optimistic) (mean APE; change vs table, points) | 16.9 (+1.7) | 11.1 (1.5 [-1.2, 4.1]) | 11.2 (1.9 [0.1, 3.6]) |
| density rule at oracle names: oracle best ROW among every returned row (very optimistic) (mean APE; change vs table, points) | 15.5 (+0.3) | 9.5 (-0.2 [-2.8, 2.4]) | 9.9 (0.5 [-1.3, 2.3]) |
| scale: one total mass reading per plate at oracle names (mean APE; median APE) | 9.5; 6.0 | 6.1; 4.7 | 6.0; 4.2 |
| scale: per-item reading at oracle names (mean APE; median APE) | 5.6; 2.9 | 1.3; 1.3 | 1.5; 1.1 |
| scale on the automatic arm: FROZEN1 as built + one total-mass reading per plate (median APE [CI]; mean) | not computed in the 21-plate study | 23.4 [14.2, 30.0]; 25.4 | 23.6 [21.1, 28.8]; 26.9 |
| scale on the automatic arm: FROZEN1 as built + per-item scale reading (true mass, table kcal per gram as built) (median APE [CI]; mean) | not computed in the 21-plate study | 22.5 [11.6, 26.3]; 22.1 | 20.8 [15.6, 26.2]; 24.3 |
| scale on the automatic arm: BASE as built + one total-mass reading per plate (median APE [CI]; mean) | not computed in the 21-plate study | 55.8 [46.5, 59.7]; 57.8 | 53.1 [47.0, 57.5]; 54.8 |
| scale on the automatic arm: BASE as built + per-item scale reading (true mass, table kcal per gram as built) (median APE [CI]; mean) | not computed in the 21-plate study | 51.3 [43.0, 56.3]; 59.8 | 50.0 [43.0, 56.0]; 53.8 |
| expected-value pricing, raw top-5 softmax: per-plate APE median [CI]; mean | 30.0 [14.0, 39.0]; mean 27.9 | 14.4 [12.6, 22.1]; mean 20.1 | 17.9 [14.2, 25.2]; mean 26.0 |
| expected-value pricing, chosen name as built (reference) | 21.8 [5.7, 31.5]; mean 20.2 | 26.3 [22.7, 32.4]; mean 30.4 | 31.1 [24.9, 37.0]; mean 32.3 |

