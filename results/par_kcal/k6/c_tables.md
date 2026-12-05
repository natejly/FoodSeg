# Part (c), after the look: the pipeline as it runs on the 51 DEV scenes

Every table of this file is AFTER THE LOOK: descriptive, computed after the held-out weights of G2 had been read by the scoring of section 5, nothing tuned, nothing frozen changed.  Rows: MAIN's reference-arm table of the chain (`results/mf3d/arms/dev_items_for_par.csv`: the chain's own name, reported volume, mass and kcal per item; no truth).  Arms: BASE and CAP (the shipped chain at capture T0 and T2), SEG and FROZEN1 (the segmentation changes of MAIN at T0 and T2), NAM8 (T2, 8B names), GTM_T0 and GTM_T2 (ground-truth masks and names), ORN_T0 and ORN_T2 (oracle names).  Truth joined by `object`: the 27 weighed development objects and the 19 held-out meshes of group G2 (46 weighed objects, W46); the 5 open-licence objects have no weight and enter only the name counts.  Measures as section 0.4: APE = 100 |predicted / true - 1| in percent, signed = 100 (predicted / true - 1); intervals: 95 % percentile bootstrap over whole families (families by SPLIT_v2.json), 10000 resamples, numpy.random.default_rng(20261205), a fresh generator per cell, the draws of a cell shared by every line and both arms of a pair; a cell with fewer than 5 families is marked as not assessed.  Reading rule of amendment A3: mass is read on the line with all weighed objects and on the declared primary line (no mass_suspect object); a kcal line keeps the declared restriction first and shows the all-objects line second.  kcal truth is the sheet kcal (FNDDS code times weight): every kcal figure is agreement with that table.

The frozen function = `par_kcal_price.price_modes` (mode dsh unless stated, mode s = the shipped rule), fed with a name and a volume.  A development object is priced with a table built without itself (as in stage K3); a held-out (G2) object with the frozen table; a name without a row is priced by the shipped rule.  `own volume` = the chain's reported volume of that arm; `owner's arm C1` = the owner's primary arm at T0 of the same scene (masks sam, sensor ip, rung B), joined for all 51 scenes.  No arm missed an item (every arm found 51 of 51), so the second line in which a missed item counts as 100 % equals the first and is not printed.

## Table C0, after the look: counts of the reference arms (51 scenes; names only, no weight)

| arm | capture | scenes | items found | items missed | extras | exact (51) | price level (51) | exact (46 weighed) | price level (46 weighed) | exact (27 dev) | exact (19 G2) | gate path of the chain |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE | T0 | 51 | 51 | 0 | 6 | 22 of 51 (43.1 %) | 29 of 51 (56.9 %) | 18 of 46 (39.1 %) | 25 of 46 (54.3 %) | 12 of 27 (44.4 %) | 6 of 19 (31.6 %) | carve 50, plane_closing 1 |
| CAP | T2 | 51 | 51 | 0 | 10 | 26 of 51 (51.0 %) | 35 of 51 (68.6 %) | 21 of 46 (45.7 %) | 30 of 46 (65.2 %) | 15 of 27 (55.6 %) | 6 of 19 (31.6 %) | carve 50, plane_closing 1 |
| SEG | T0 | 51 | 51 | 0 | 5 | 23 of 51 (45.1 %) | 33 of 51 (64.7 %) | 19 of 46 (41.3 %) | 28 of 46 (60.9 %) | 15 of 27 (55.6 %) | 4 of 19 (21.1 %) | carve 50, plane_closing 1 |
| FROZEN1 | T2 | 51 | 51 | 0 | 7 | 25 of 51 (49.0 %) | 33 of 51 (64.7 %) | 21 of 46 (45.7 %) | 28 of 46 (60.9 %) | 16 of 27 (59.3 %) | 5 of 19 (26.3 %) | carve 50, plane_closing 1 |
| NAM8 | T2 | 51 | 51 | 0 | 8 | 26 of 51 (51.0 %) | 36 of 51 (70.6 %) | 21 of 46 (45.7 %) | 31 of 46 (67.4 %) | 15 of 27 (55.6 %) | 6 of 19 (31.6 %) | carve 50, plane_closing 1 |
| GTM_T0 | T0 | 51 | 51 | 0 | 0 | 51 of 51 (100.0 %) | 51 of 51 (100.0 %) | 46 of 46 (100.0 %) | 46 of 46 (100.0 %) | 27 of 27 (100.0 %) | 19 of 19 (100.0 %) | carve 50, plane_closing 1 |
| GTM_T2 | T2 | 51 | 51 | 0 | 0 | 51 of 51 (100.0 %) | 51 of 51 (100.0 %) | 46 of 46 (100.0 %) | 46 of 46 (100.0 %) | 27 of 27 (100.0 %) | 19 of 19 (100.0 %) | carve 50, plane_closing 1 |
| ORN_T0 | T0 | 51 | 51 | 0 | 5 | 51 of 51 (100.0 %) | 51 of 51 (100.0 %) | 46 of 46 (100.0 %) | 46 of 46 (100.0 %) | 27 of 27 (100.0 %) | 19 of 19 (100.0 %) | carve 50, plane_closing 1 |
| ORN_T2 | T2 | 51 | 51 | 0 | 7 | 51 of 51 (100.0 %) | 51 of 51 (100.0 %) | 46 of 46 (100.0 %) | 46 of 46 (100.0 %) | 27 of 27 (100.0 %) | 19 of 19 (100.0 %) | carve 50, plane_closing 1 |

exact = the chain's name equals the true name after normalisation; price level = the names are equal, match the same nutrition-table row, or kcal per g and density of the two names agree within 15 % (a function of the two names and the tables; no weight).  extras = chain items matched to no ground-truth item.

## Table C0b, after the look: how the function priced the name (a measured table row or the shipped rule), weighed items

| arm | weighed items | chain's name has a table row | row of the true food | row of another food | of them development objects | of them held-out (G2) | true name has a row |
|---|---|---|---|---|---|---|---|
| BASE | 46 | 13 | 12 | 1 | 13 | 0 | 27 |
| CAP | 46 | 17 | 15 | 2 | 16 | 1 | 27 |
| SEG | 46 | 16 | 15 | 1 | 15 | 1 | 27 |
| FROZEN1 | 46 | 17 | 16 | 1 | 16 | 1 | 27 |
| NAM8 | 46 | 17 | 15 | 2 | 16 | 1 | 27 |
| GTM_T0 | 46 | 27 | 27 | 0 | 27 | 0 | 27 |
| GTM_T2 | 46 | 27 | 27 | 0 | 27 | 0 | 27 |
| ORN_T0 | 46 | 27 | 27 | 0 | 27 | 0 | 27 |
| ORN_T2 | 46 | 27 | 27 | 0 | 27 | 0 | 27 |

A development object is priced with a table built without itself, so its true name finds the row of its category when the category has other objects; a held-out (G2) food has no row of its own, so any row its chain name finds is the row of another food.  A name with no row is priced by the shipped rule.  Per item: `c_items.csv` (columns row_used_chain, row_cat_chain, row_used_true, row_cat_true).

## Table C1.1, after the look: the chain as it runs and the frozen function, all 46 weighed development objects, line: declared primary (no mass_suspect)

Mass and volume on the objects of the line; kcal on those with a sheet kcal value.  function = mode dsh.

| arm | line | n obj | n fam | volume APE [95% CI] | mass APE [95% CI] | mass signed | n kcal | kcal E0 APE [95% CI] | kcal E0 signed |
|---|---|---|---|---|---|---|---|---|---|
| BASE | chain as it runs | 37 | 17 | 15.7 [10.6, 25.0] | 21.1 [14.0, 28.7] | 3.4 | 36 | 32.3 [17.7, 54.5] | 2.9 |
| BASE | function: chain's name, the arm's own volume | 37 | 17 |  | 19.5 [7.8, 28.7] | 5.1 | 36 | 24.6 [16.0, 54.5] | 5.7 |
| BASE | function: true name, the arm's own volume | 37 | 17 |  | 17.3 [8.9, 28.4] | 9.6 | 36 | 18.6 [11.3, 29.2] | 8.2 |
| BASE | function: chain's name, owner's arm C1 | 37 | 17 | 8.0 [3.8, 16.8] | 15.8 [8.0, 28.9] | -5.1 | 36 | 20.7 [15.7, 58.3] | -2.8 |
| BASE | function: true name, owner's arm C1 | 37 | 17 |  | 14.4 [6.7, 26.0] | -0.2 | 36 | 15.8 [10.4, 25.5] | -0.5 |
| CAP | chain as it runs | 37 | 17 | 13.5 [8.4, 15.5] | 20.0 [12.9, 32.5] | -8.5 | 36 | 20.8 [14.1, 28.9] | -5.7 |
| CAP | function: chain's name, the arm's own volume | 37 | 17 |  | 13.6 [12.4, 24.5] | -3.1 | 36 | 18.6 [9.2, 28.9] | -4.0 |
| CAP | function: true name, the arm's own volume | 37 | 17 |  | 15.6 [9.4, 24.5] | 3.8 | 36 | 16.7 [9.0, 27.2] | -0.9 |
| SEG | chain as it runs | 37 | 17 | 15.7 [10.9, 23.9] | 18.1 [10.0, 33.5] | -0.8 | 36 | 30.3 [16.3, 54.5] | 2.4 |
| SEG | function: chain's name, the arm's own volume | 37 | 17 |  | 16.9 [7.8, 29.5] | 5.1 | 36 | 23.3 [11.7, 54.5] | 7.5 |
| SEG | function: true name, the arm's own volume | 37 | 17 |  | 17.3 [9.6, 29.2] | 14.2 | 36 | 18.6 [11.0, 29.2] | 10.0 |
| SEG | function: chain's name, owner's arm C1 | 37 | 17 | 8.0 [3.8, 16.8] | 14.3 [7.5, 26.3] | -5.2 | 36 | 21.3 [15.2, 55.5] | -3.3 |
| SEG | function: true name, owner's arm C1 | 37 | 17 |  | 14.4 [6.7, 26.0] | -0.2 | 36 | 15.8 [10.4, 25.5] | -0.5 |
| FROZEN1 | chain as it runs | 37 | 17 | 12.7 [8.1, 14.0] | 23.2 [19.0, 28.4] | -12.6 | 36 | 28.1 [21.4, 60.6] | -1.6 |
| FROZEN1 | function: chain's name, the arm's own volume | 37 | 17 |  | 18.0 [13.2, 24.5] | -3.2 | 36 | 22.3 [9.4, 59.3] | -1.1 |
| FROZEN1 | function: true name, the arm's own volume | 37 | 17 |  | 15.1 [7.9, 22.3] | 3.8 | 36 | 14.8 [8.5, 23.2] | -0.4 |
| NAM8 | chain as it runs | 37 | 17 | 12.7 [8.1, 14.0] | 19.1 [12.7, 30.9] | -5.2 | 36 | 20.8 [14.1, 28.9] | -5.7 |
| NAM8 | function: chain's name, the arm's own volume | 37 | 17 |  | 12.9 [11.4, 20.0] | -1.5 | 36 | 18.6 [9.2, 26.7] | -4.0 |
| NAM8 | function: true name, the arm's own volume | 37 | 17 |  | 15.1 [7.9, 22.3] | 3.8 | 36 | 14.8 [8.5, 23.2] | -0.4 |
| GTM_T0 | chain as it runs | 37 | 17 | 16.3 [10.9, 23.9] | 19.3 [10.4, 35.8] | 5.2 | 36 | 26.2 [14.3, 35.7] | 1.6 |
| GTM_T0 | function: chain's name, the arm's own volume | 37 | 17 |  | 17.1 [8.8, 29.5] | 10.9 | 36 | 18.7 [11.3, 29.9] | 11.3 |
| GTM_T0 | function: true name, the arm's own volume | 37 | 17 |  | 17.1 [8.8, 29.5] | 10.9 | 36 | 18.7 [11.3, 29.9] | 11.3 |
| GTM_T0 | function: chain's name, owner's arm C1 | 37 | 17 | 8.0 [3.8, 16.8] | 14.4 [6.7, 26.0] | -0.2 | 36 | 15.8 [10.4, 25.5] | -0.5 |
| GTM_T0 | function: true name, owner's arm C1 | 37 | 17 |  | 14.4 [6.7, 26.0] | -0.2 | 36 | 15.8 [10.4, 25.5] | -0.5 |
| GTM_T2 | chain as it runs | 37 | 17 | 11.5 [6.8, 16.9] | 19.4 [10.1, 25.0] | -2.0 | 36 | 21.7 [10.7, 24.7] | -2.4 |
| GTM_T2 | function: chain's name, the arm's own volume | 37 | 17 |  | 13.3 [6.8, 23.4] | 4.9 | 36 | 15.9 [6.4, 22.2] | 1.0 |
| GTM_T2 | function: true name, the arm's own volume | 37 | 17 |  | 13.3 [6.8, 23.4] | 4.9 | 36 | 15.9 [6.4, 22.2] | 1.0 |
| ORN_T0 | chain as it runs | 37 | 17 | 15.7 [10.9, 23.9] | 18.8 [9.6, 34.8] | 5.1 | 36 | 25.1 [14.7, 35.8] | 1.9 |
| ORN_T0 | function: chain's name, the arm's own volume | 37 | 17 |  | 17.3 [9.6, 29.2] | 14.2 | 36 | 18.6 [11.0, 29.2] | 10.0 |
| ORN_T0 | function: true name, the arm's own volume | 37 | 17 |  | 17.3 [9.6, 29.2] | 14.2 | 36 | 18.6 [11.0, 29.2] | 10.0 |
| ORN_T0 | function: chain's name, owner's arm C1 | 37 | 17 | 8.0 [3.8, 16.8] | 14.4 [6.7, 26.0] | -0.2 | 36 | 15.8 [10.4, 25.5] | -0.5 |
| ORN_T0 | function: true name, owner's arm C1 | 37 | 17 |  | 14.4 [6.7, 26.0] | -0.2 | 36 | 15.8 [10.4, 25.5] | -0.5 |
| ORN_T2 | chain as it runs | 37 | 17 | 12.7 [8.1, 14.0] | 19.1 [8.8, 23.8] | -3.2 | 36 | 21.7 [11.0, 25.6] | -3.2 |
| ORN_T2 | function: chain's name, the arm's own volume | 37 | 17 |  | 15.1 [7.9, 22.3] | 3.8 | 36 | 14.8 [8.5, 23.2] | -0.4 |
| ORN_T2 | function: true name, the arm's own volume | 37 | 17 |  | 15.1 [7.9, 22.3] | 3.8 | 36 | 14.8 [8.5, 23.2] | -0.4 |

## Table C1.2, after the look: the chain as it runs and the frozen function, all 46 weighed development objects, line: all weighed objects

Mass and volume on the objects of the line; kcal on those with a sheet kcal value.  function = mode dsh.

| arm | line | n obj | n fam | volume APE [95% CI] | mass APE [95% CI] | mass signed | n kcal | kcal E0 APE [95% CI] | kcal E0 signed |
|---|---|---|---|---|---|---|---|---|---|
| BASE | chain as it runs | 46 | 19 | 18.2 [11.2, 26.2] | 22.2 [17.9, 35.1] | 5.5 | 45 | 37.7 [23.4, 56.5] | 4.2 |
| BASE | function: chain's name, the arm's own volume | 46 | 19 |  | 21.9 [15.0, 29.5] | 5.8 | 45 | 27.6 [16.4, 56.5] | 6.4 |
| BASE | function: true name, the arm's own volume | 46 | 19 |  | 24.3 [10.8, 29.5] | 9.3 | 45 | 20.5 [13.7, 29.6] | 7.4 |
| BASE | function: chain's name, owner's arm C1 | 46 | 19 | 9.4 [5.1, 16.8] | 19.2 [10.4, 29.5] | -3.7 | 45 | 27.8 [17.0, 58.3] | -1.9 |
| BASE | function: true name, owner's arm C1 | 46 | 19 |  | 17.2 [8.0, 31.6] | -0.5 | 45 | 17.5 [13.0, 29.9] | -1.5 |
| CAP | chain as it runs | 46 | 19 | 13.9 [9.7, 22.3] | 21.7 [13.6, 33.7] | -6.9 | 45 | 23.1 [18.0, 44.4] | -8.5 |
| CAP | function: chain's name, the arm's own volume | 46 | 19 |  | 18.5 [12.6, 33.0] | -2.3 | 45 | 20.2 [12.7, 39.1] | -5.1 |
| CAP | function: true name, the arm's own volume | 46 | 19 |  | 19.6 [12.3, 29.4] | 2.7 | 45 | 20.0 [12.3, 29.2] | -2.1 |
| SEG | chain as it runs | 46 | 19 | 18.2 [12.4, 26.2] | 21.5 [14.0, 39.4] | -1.2 | 45 | 33.6 [19.2, 58.2] | 3.2 |
| SEG | function: chain's name, the arm's own volume | 46 | 19 |  | 21.5 [12.1, 32.9] | 3.8 | 45 | 29.2 [14.3, 60.1] | 7.3 |
| SEG | function: true name, the arm's own volume | 46 | 19 |  | 24.3 [12.5, 34.0] | 12.1 | 45 | 20.5 [13.6, 33.4] | 9.4 |
| SEG | function: chain's name, owner's arm C1 | 46 | 19 | 9.4 [5.1, 16.8] | 21.0 [9.2, 32.1] | -5.9 | 45 | 34.0 [16.5, 58.4] | -1.9 |
| SEG | function: true name, owner's arm C1 | 46 | 19 |  | 17.2 [8.0, 31.6] | -0.5 | 45 | 17.5 [13.0, 29.9] | -1.5 |
| FROZEN1 | chain as it runs | 46 | 19 | 13.1 [8.5, 16.9] | 24.9 [18.0, 34.3] | -12.3 | 45 | 29.9 [21.6, 71.7] | -2.9 |
| FROZEN1 | function: chain's name, the arm's own volume | 46 | 19 |  | 20.4 [12.9, 29.2] | -8.9 | 45 | 24.5 [15.0, 71.7] | -2.1 |
| FROZEN1 | function: true name, the arm's own volume | 46 | 19 |  | 18.2 [11.9, 26.9] | 3.8 | 45 | 19.0 [11.5, 28.6] | -1.1 |
| NAM8 | chain as it runs | 46 | 19 | 13.1 [8.5, 16.9] | 20.5 [13.3, 34.1] | -4.7 | 45 | 23.1 [16.1, 46.6] | -8.5 |
| NAM8 | function: chain's name, the arm's own volume | 46 | 19 |  | 17.8 [12.3, 29.4] | -1.0 | 45 | 20.2 [12.7, 46.6] | -5.1 |
| NAM8 | function: true name, the arm's own volume | 46 | 19 |  | 18.2 [11.9, 26.9] | 3.8 | 45 | 19.0 [11.5, 28.6] | -1.1 |
| GTM_T0 | chain as it runs | 46 | 19 | 16.6 [10.9, 23.8] | 25.4 [14.1, 42.5] | 5.8 | 45 | 30.6 [15.5, 38.4] | 3.7 |
| GTM_T0 | function: chain's name, the arm's own volume | 46 | 19 |  | 24.1 [10.5, 36.2] | 12.9 | 45 | 20.0 [13.2, 35.0] | 11.6 |
| GTM_T0 | function: true name, the arm's own volume | 46 | 19 |  | 24.1 [10.5, 36.2] | 12.9 | 45 | 20.0 [13.2, 35.0] | 11.6 |
| GTM_T0 | function: chain's name, owner's arm C1 | 46 | 19 | 9.4 [5.1, 16.8] | 17.2 [8.0, 31.6] | -0.5 | 45 | 17.5 [13.0, 29.9] | -1.5 |
| GTM_T0 | function: true name, owner's arm C1 | 46 | 19 |  | 17.2 [8.0, 31.6] | -0.5 | 45 | 17.5 [13.0, 29.9] | -1.5 |
| GTM_T2 | chain as it runs | 46 | 19 | 11.9 [8.3, 17.7] | 21.0 [11.7, 30.3] | 0.3 | 45 | 22.3 [16.0, 27.0] | -2.2 |
| GTM_T2 | function: chain's name, the arm's own volume | 46 | 19 |  | 18.8 [11.7, 28.5] | 4.9 | 45 | 19.9 [11.3, 27.4] | 1.0 |
| GTM_T2 | function: true name, the arm's own volume | 46 | 19 |  | 18.8 [11.7, 28.5] | 4.9 | 45 | 19.9 [11.3, 27.4] | 1.0 |
| ORN_T0 | chain as it runs | 46 | 19 | 18.2 [12.4, 26.2] | 25.4 [12.9, 40.9] | 5.6 | 45 | 26.2 [16.3, 37.7] | 2.1 |
| ORN_T0 | function: chain's name, the arm's own volume | 46 | 19 |  | 24.3 [12.5, 34.0] | 12.1 | 45 | 20.5 [13.6, 33.4] | 9.4 |
| ORN_T0 | function: true name, the arm's own volume | 46 | 19 |  | 24.3 [12.5, 34.0] | 12.1 | 45 | 20.5 [13.6, 33.4] | 9.4 |
| ORN_T0 | function: chain's name, owner's arm C1 | 46 | 19 | 9.4 [5.1, 16.8] | 17.2 [8.0, 31.6] | -0.5 | 45 | 17.5 [13.0, 29.9] | -1.5 |
| ORN_T0 | function: true name, owner's arm C1 | 46 | 19 |  | 17.2 [8.0, 31.6] | -0.5 | 45 | 17.5 [13.0, 29.9] | -1.5 |
| ORN_T2 | chain as it runs | 46 | 19 | 13.1 [8.5, 16.9] | 20.9 [13.1, 29.2] | -3.7 | 45 | 22.0 [14.4, 27.8] | -4.2 |
| ORN_T2 | function: chain's name, the arm's own volume | 46 | 19 |  | 18.2 [11.9, 26.9] | 3.8 | 45 | 19.0 [11.5, 28.6] | -1.1 |
| ORN_T2 | function: true name, the arm's own volume | 46 | 19 |  | 18.2 [11.9, 26.9] | 3.8 | 45 | 19.0 [11.5, 28.6] | -1.1 |

## Table C1.3, after the look: the chain as it runs and the frozen function, the 27 development objects (pool meshes of split train or val), line: declared primary (no mass_suspect)

Mass and volume on the objects of the line; kcal on those with a sheet kcal value.  function = mode dsh.

| arm | line | n obj | n fam | volume APE [95% CI] | mass APE [95% CI] | mass signed | n kcal | kcal E0 APE [95% CI] | kcal E0 signed |
|---|---|---|---|---|---|---|---|---|---|
| BASE | chain as it runs | 24 | 11 | 12.5 [8.9, 28.8] | 18.0 [5.9, 28.7] | 1.3 | 23 | 25.0 [16.0, 52.5] | 4.2 |
| BASE | function: chain's name, the arm's own volume | 24 | 11 |  | 15.0 [4.9, 28.7] | 4.6 | 23 | 16.4 [10.0, 52.5] | 7.3 |
| BASE | function: true name, the arm's own volume | 24 | 11 |  | 14.3 [7.6, 28.0] | 8.4 | 23 | 16.4 [10.0, 27.4] | 7.4 |
| BASE | function: chain's name, owner's arm C1 | 24 | 11 | 6.2 [2.1, 28.4] | 12.1 [7.0, 30.0] | -5.8 | 23 | 17.8 [14.7, 39.1] | -0.6 |
| BASE | function: true name, owner's arm C1 | 24 | 11 |  | 14.1 [6.7, 26.0] | -2.7 | 23 | 15.7 [12.9, 20.7] | -1.6 |
| CAP | chain as it runs | 24 | 11 | 11.2 [6.5, 19.6] | 20.1 [12.9, 33.4] | -9.7 | 23 | 20.2 [8.6, 27.8] | -1.0 |
| CAP | function: chain's name, the arm's own volume | 24 | 11 |  | 13.3 [12.2, 25.3] | -3.6 | 23 | 18.0 [8.5, 21.9] | -2.1 |
| CAP | function: true name, the arm's own volume | 24 | 11 |  | 14.9 [10.4, 24.7] | 2.0 | 23 | 18.1 [9.0, 28.6] | -5.1 |
| SEG | chain as it runs | 24 | 11 | 14.4 [9.1, 30.6] | 18.0 [6.0, 43.8] | -1.3 | 23 | 25.0 [14.0, 42.9] | 4.2 |
| SEG | function: chain's name, the arm's own volume | 24 | 11 |  | 16.7 [5.1, 32.9] | 8.4 | 23 | 15.3 [9.5, 49.3] | 8.9 |
| SEG | function: true name, the arm's own volume | 24 | 11 |  | 14.8 [8.4, 29.5] | 12.1 | 23 | 16.4 [10.0, 27.4] | 9.4 |
| SEG | function: chain's name, owner's arm C1 | 24 | 11 | 6.2 [2.1, 28.4] | 15.8 [7.0, 31.2] | -5.7 | 23 | 15.9 [12.5, 46.7] | -1.6 |
| SEG | function: true name, owner's arm C1 | 24 | 11 |  | 14.1 [6.7, 26.0] | -2.7 | 23 | 15.7 [12.9, 20.7] | -1.6 |
| FROZEN1 | chain as it runs | 24 | 11 | 9.0 [5.3, 12.6] | 23.0 [14.0, 28.4] | -10.6 | 23 | 23.1 [20.0, 42.2] | -1.0 |
| FROZEN1 | function: chain's name, the arm's own volume | 24 | 11 |  | 14.9 [12.3, 23.2] | 3.0 | 23 | 19.0 [8.5, 31.4] | -1.0 |
| FROZEN1 | function: true name, the arm's own volume | 24 | 11 |  | 13.5 [8.6, 23.6] | 3.8 | 23 | 15.2 [9.0, 24.5] | -2.9 |
| NAM8 | chain as it runs | 24 | 11 | 9.0 [5.3, 12.6] | 18.9 [12.7, 33.4] | -8.7 | 23 | 20.2 [8.6, 27.8] | -2.1 |
| NAM8 | function: chain's name, the arm's own volume | 24 | 11 |  | 12.9 [10.6, 18.1] | 1.7 | 23 | 18.0 [8.5, 21.9] | -2.1 |
| NAM8 | function: true name, the arm's own volume | 24 | 11 |  | 13.5 [8.6, 23.6] | 3.8 | 23 | 15.2 [9.0, 24.5] | -2.9 |
| GTM_T0 | chain as it runs | 24 | 11 | 14.2 [10.1, 27.3] | 18.6 [8.7, 41.2] | -0.3 | 23 | 25.6 [15.0, 34.3] | -11.8 |
| GTM_T0 | function: chain's name, the arm's own volume | 24 | 11 |  | 14.6 [7.7, 29.8] | 10.5 | 23 | 15.6 [10.7, 27.7] | 10.9 |
| GTM_T0 | function: true name, the arm's own volume | 24 | 11 |  | 14.6 [7.7, 29.8] | 10.5 | 23 | 15.6 [10.7, 27.7] | 10.9 |
| GTM_T0 | function: chain's name, owner's arm C1 | 24 | 11 | 6.2 [2.1, 28.4] | 14.1 [6.7, 26.0] | -2.7 | 23 | 15.7 [12.9, 20.7] | -1.6 |
| GTM_T0 | function: true name, owner's arm C1 | 24 | 11 |  | 14.1 [6.7, 26.0] | -2.7 | 23 | 15.7 [12.9, 20.7] | -1.6 |
| GTM_T2 | chain as it runs | 24 | 11 | 8.5 [4.4, 13.5] | 13.6 [10.1, 25.3] | -8.9 | 23 | 22.2 [19.3, 25.3] | -12.7 |
| GTM_T2 | function: chain's name, the arm's own volume | 24 | 11 |  | 13.0 [6.8, 21.7] | 4.3 | 23 | 15.8 [9.7, 23.2] | -1.1 |
| GTM_T2 | function: true name, the arm's own volume | 24 | 11 |  | 13.0 [6.8, 21.7] | 4.3 | 23 | 15.8 [9.7, 23.2] | -1.1 |
| ORN_T0 | chain as it runs | 24 | 11 | 14.4 [9.1, 30.6] | 17.2 [7.8, 40.9] | -1.3 | 23 | 25.0 [15.9, 34.7] | -11.7 |
| ORN_T0 | function: chain's name, the arm's own volume | 24 | 11 |  | 14.8 [8.4, 29.5] | 12.1 | 23 | 16.4 [10.0, 27.4] | 9.4 |
| ORN_T0 | function: true name, the arm's own volume | 24 | 11 |  | 14.8 [8.4, 29.5] | 12.1 | 23 | 16.4 [10.0, 27.4] | 9.4 |
| ORN_T0 | function: chain's name, owner's arm C1 | 24 | 11 | 6.2 [2.1, 28.4] | 14.1 [6.7, 26.0] | -2.7 | 23 | 15.7 [12.9, 20.7] | -1.6 |
| ORN_T0 | function: true name, owner's arm C1 | 24 | 11 |  | 14.1 [6.7, 26.0] | -2.7 | 23 | 15.7 [12.9, 20.7] | -1.6 |
| ORN_T2 | chain as it runs | 24 | 11 | 9.0 [5.3, 12.6] | 17.2 [10.6, 24.7] | -11.7 | 23 | 22.1 [19.1, 27.8] | -21.4 |
| ORN_T2 | function: chain's name, the arm's own volume | 24 | 11 |  | 13.5 [8.6, 23.6] | 3.8 | 23 | 15.2 [9.0, 24.5] | -2.9 |
| ORN_T2 | function: true name, the arm's own volume | 24 | 11 |  | 13.5 [8.6, 23.6] | 3.8 | 23 | 15.2 [9.0, 24.5] | -2.9 |

## Table C1.4, after the look: the chain as it runs and the frozen function, the 27 development objects (pool meshes of split train or val), line: all weighed objects

Mass and volume on the objects of the line; kcal on those with a sheet kcal value.  function = mode dsh.

| arm | line | n obj | n fam | volume APE [95% CI] | mass APE [95% CI] | mass signed | n kcal | kcal E0 APE [95% CI] | kcal E0 signed |
|---|---|---|---|---|---|---|---|---|---|
| BASE | chain as it runs | 27 | 12 | 13.8 [9.1, 28.8] | 18.3 [6.0, 37.6] | 5.1 | 26 | 25.1 [16.0, 67.7] | 14.3 |
| BASE | function: chain's name, the arm's own volume | 27 | 12 |  | 17.3 [5.1, 29.5] | 5.1 | 26 | 17.1 [13.6, 67.7] | 13.3 |
| BASE | function: true name, the arm's own volume | 27 | 12 |  | 15.1 [8.4, 28.7] | 10.0 | 26 | 17.4 [11.3, 27.6] | 9.1 |
| BASE | function: chain's name, owner's arm C1 | 27 | 12 | 6.5 [2.7, 28.4] | 13.8 [7.0, 30.0] | -4.8 | 26 | 19.1 [15.2, 69.1] | 4.7 |
| BASE | function: true name, owner's arm C1 | 27 | 12 |  | 14.3 [7.0, 28.8] | -0.2 | 26 | 15.8 [13.6, 23.5] | 0.7 |
| CAP | chain as it runs | 27 | 12 | 12.4 [6.6, 22.1] | 19.1 [13.3, 33.4] | -8.5 | 26 | 20.8 [13.3, 28.4] | 0.0 |
| CAP | function: chain's name, the arm's own volume | 27 | 12 |  | 13.6 [10.6, 24.5] | 2.3 | 26 | 18.1 [8.8, 21.9] | -0.7 |
| CAP | function: true name, the arm's own volume | 27 | 12 |  | 18.1 [12.1, 24.7] | 4.3 | 26 | 18.6 [9.4, 28.6] | -2.5 |
| SEG | chain as it runs | 27 | 12 | 14.9 [10.6, 30.9] | 18.1 [10.0, 43.8] | -0.8 | 26 | 25.1 [14.2, 46.4] | 6.0 |
| SEG | function: chain's name, the arm's own volume | 27 | 12 |  | 17.3 [7.8, 37.6] | 8.9 | 26 | 15.9 [10.0, 62.1] | 9.8 |
| SEG | function: true name, the arm's own volume | 27 | 12 |  | 16.1 [10.0, 29.5] | 14.5 | 26 | 17.4 [11.3, 28.3] | 11.8 |
| SEG | function: chain's name, owner's arm C1 | 27 | 12 | 6.5 [2.7, 28.4] | 17.2 [8.0, 31.2] | -4.8 | 26 | 18.7 [12.9, 55.5] | -1.1 |
| SEG | function: true name, owner's arm C1 | 27 | 12 |  | 14.3 [7.0, 28.8] | -0.2 | 26 | 15.8 [13.6, 23.5] | 0.7 |
| FROZEN1 | chain as it runs | 27 | 12 | 9.7 [5.8, 12.7] | 22.7 [13.8, 28.4] | -8.5 | 26 | 24.4 [20.0, 82.5] | -0.6 |
| FROZEN1 | function: chain's name, the arm's own volume | 27 | 12 |  | 14.1 [10.8, 23.2] | 3.8 | 26 | 20.2 [9.0, 82.5] | -0.6 |
| FROZEN1 | function: true name, the arm's own volume | 27 | 12 |  | 15.6 [11.4, 24.6] | 4.3 | 26 | 16.7 [9.0, 25.7] | -1.6 |
| NAM8 | chain as it runs | 27 | 12 | 9.7 [5.8, 12.7] | 18.7 [12.9, 33.4] | -5.2 | 26 | 20.8 [11.7, 28.4] | -0.3 |
| NAM8 | function: chain's name, the arm's own volume | 27 | 12 |  | 12.9 [10.6, 18.2] | 3.8 | 26 | 18.1 [9.0, 23.8] | -1.1 |
| NAM8 | function: true name, the arm's own volume | 27 | 12 |  | 15.6 [11.4, 24.6] | 4.3 | 26 | 16.7 [9.0, 25.7] | -1.6 |
| GTM_T0 | chain as it runs | 27 | 12 | 15.9 [10.5, 30.0] | 18.7 [11.9, 44.1] | 5.2 | 26 | 28.1 [15.0, 35.7] | 0.2 |
| GTM_T0 | function: chain's name, the arm's own volume | 27 | 12 |  | 16.4 [8.1, 29.8] | 14.8 | 26 | 17.0 [11.6, 28.8] | 12.3 |
| GTM_T0 | function: true name, the arm's own volume | 27 | 12 |  | 16.4 [8.1, 29.8] | 14.8 | 26 | 17.0 [11.6, 28.8] | 12.3 |
| GTM_T0 | function: chain's name, owner's arm C1 | 27 | 12 | 6.5 [2.7, 28.4] | 14.3 [7.0, 28.8] | -0.2 | 26 | 15.8 [13.6, 23.5] | 0.7 |
| GTM_T0 | function: true name, owner's arm C1 | 27 | 12 |  | 14.3 [7.0, 28.8] | -0.2 | 26 | 15.8 [13.6, 23.5] | 0.7 |
| GTM_T2 | chain as it runs | 27 | 12 | 8.7 [6.2, 13.5] | 17.3 [11.6, 26.3] | -4.5 | 26 | 22.2 [16.0, 26.1] | -5.3 |
| GTM_T2 | function: chain's name, the arm's own volume | 27 | 12 |  | 13.3 [11.7, 23.4] | 4.9 | 26 | 17.2 [11.6, 24.8] | 0.1 |
| GTM_T2 | function: true name, the arm's own volume | 27 | 12 |  | 13.3 [11.7, 23.4] | 4.9 | 26 | 17.2 [11.6, 24.8] | 0.1 |
| ORN_T0 | chain as it runs | 27 | 12 | 14.9 [10.6, 30.9] | 18.1 [11.0, 43.8] | 5.1 | 26 | 25.1 [15.9, 35.8] | -0.4 |
| ORN_T0 | function: chain's name, the arm's own volume | 27 | 12 |  | 16.1 [10.0, 29.5] | 14.5 | 26 | 17.4 [11.3, 28.3] | 11.8 |
| ORN_T0 | function: true name, the arm's own volume | 27 | 12 |  | 16.1 [10.0, 29.5] | 14.5 | 26 | 17.4 [11.3, 28.3] | 11.8 |
| ORN_T0 | function: chain's name, owner's arm C1 | 27 | 12 | 6.5 [2.7, 28.4] | 14.3 [7.0, 28.8] | -0.2 | 26 | 15.8 [13.6, 23.5] | 0.7 |
| ORN_T0 | function: true name, owner's arm C1 | 27 | 12 |  | 14.3 [7.0, 28.8] | -0.2 | 26 | 15.8 [13.6, 23.5] | 0.7 |
| ORN_T2 | chain as it runs | 27 | 12 | 9.7 [5.8, 12.7] | 19.1 [12.7, 24.6] | -8.5 | 26 | 22.0 [16.2, 26.7] | -10.9 |
| ORN_T2 | function: chain's name, the arm's own volume | 27 | 12 |  | 15.6 [11.4, 24.6] | 4.3 | 26 | 16.7 [9.0, 25.7] | -1.6 |
| ORN_T2 | function: true name, the arm's own volume | 27 | 12 |  | 15.6 [11.4, 24.6] | 4.3 | 26 | 16.7 [9.0, 25.7] | -1.6 |

## Table C1.5, after the look: the chain as it runs and the frozen function, the 19 held-out meshes of G2 (new foods), line: declared primary (no mass_suspect)

Mass and volume on the objects of the line; kcal on those with a sheet kcal value.  function = mode dsh.

| arm | line | n obj | n fam | volume APE [95% CI] | mass APE [95% CI] | mass signed | n kcal | kcal E0 APE [95% CI] | kcal E0 signed |
|---|---|---|---|---|---|---|---|---|---|
| BASE | chain as it runs | 13 | 6 | 20.2 [12.4, 29.6] | 21.8 [18.8, 46.6] | 6.5 | 13 | 54.5 [36.7, 82.7] | -21.1 |
| BASE | function: chain's name, the arm's own volume | 13 | 6 |  | 21.8 [18.8, 46.6] | 6.5 | 13 | 54.5 [36.7, 82.7] | -21.1 |
| BASE | function: true name, the arm's own volume | 13 | 6 |  | 27.8 [1.7, 47.6] | 18.8 | 13 | 26.2 [5.5, 58.7] | 13.8 |
| BASE | function: chain's name, owner's arm C1 | 13 | 6 | 11.9 [3.6, 20.8] | 21.6 [11.9, 48.4] | -2.6 | 13 | 58.3 [32.4, 71.0] | -27.8 |
| BASE | function: true name, owner's arm C1 | 13 | 6 |  | 17.5 [3.3, 38.2] | 6.1 | 13 | 17.5 [3.0, 58.6] | 3.0 |
| CAP | chain as it runs | 13 | 6 | 14.6 [13.5, 33.8] | 20.0 [4.1, 55.4] | -3.1 | 13 | 28.9 [13.4, 81.8] | -9.2 |
| CAP | function: chain's name, the arm's own volume | 13 | 6 |  | 20.0 [4.1, 55.4] | -3.1 | 13 | 28.9 [13.4, 81.8] | -9.2 |
| CAP | function: true name, the arm's own volume | 13 | 6 |  | 20.0 [2.7, 55.4] | 8.0 | 13 | 13.8 [3.5, 64.4] | 5.5 |
| SEG | chain as it runs | 13 | 6 | 20.2 [12.4, 29.6] | 18.8 [2.2, 39.4] | 1.6 | 13 | 54.5 [21.4, 82.7] | -11.7 |
| SEG | function: chain's name, the arm's own volume | 13 | 6 |  | 16.9 [2.2, 39.4] | 1.6 | 13 | 52.4 [21.4, 82.7] | -11.7 |
| SEG | function: true name, the arm's own volume | 13 | 6 |  | 27.8 [1.7, 47.6] | 18.8 | 13 | 26.2 [5.5, 58.7] | 13.8 |
| SEG | function: chain's name, owner's arm C1 | 13 | 6 | 11.9 [3.6, 20.8] | 12.3 [4.4, 44.6] | -5.2 | 13 | 37.7 [27.7, 75.9] | -17.6 |
| SEG | function: true name, owner's arm C1 | 13 | 6 |  | 17.5 [3.3, 38.2] | 6.1 | 13 | 17.5 [3.0, 58.6] | 3.0 |
| FROZEN1 | chain as it runs | 13 | 6 | 14.6 [13.5, 33.8] | 25.2 [14.2, 45.5] | -12.6 | 13 | 56.5 [25.6, 73.7] | -2.9 |
| FROZEN1 | function: chain's name, the arm's own volume | 13 | 6 |  | 25.2 [14.2, 45.5] | -12.6 | 13 | 53.9 [25.6, 73.7] | -2.9 |
| FROZEN1 | function: true name, the arm's own volume | 13 | 6 |  | 20.0 [2.7, 55.4] | 8.0 | 13 | 14.4 [3.5, 64.4] | 5.5 |
| NAM8 | chain as it runs | 13 | 6 | 14.6 [13.5, 33.8] | 20.0 [4.1, 55.4] | -3.1 | 13 | 28.9 [13.4, 81.8] | -9.2 |
| NAM8 | function: chain's name, the arm's own volume | 13 | 6 |  | 20.0 [4.1, 55.4] | -3.1 | 13 | 28.9 [13.4, 81.8] | -9.2 |
| NAM8 | function: true name, the arm's own volume | 13 | 6 |  | 20.0 [2.7, 55.4] | 8.0 | 13 | 14.4 [3.5, 64.4] | 5.5 |
| GTM_T0 | chain as it runs | 13 | 6 | 22.0 [11.6, 31.0] | 26.7 [5.8, 48.6] | 19.3 | 13 | 26.7 [5.7, 63.3] | 14.1 |
| GTM_T0 | function: chain's name, the arm's own volume | 13 | 6 |  | 26.7 [5.8, 48.6] | 19.3 | 13 | 26.7 [5.7, 63.3] | 14.1 |
| GTM_T0 | function: true name, the arm's own volume | 13 | 6 |  | 26.7 [5.8, 48.6] | 19.3 | 13 | 26.7 [5.7, 63.3] | 14.1 |
| GTM_T0 | function: chain's name, owner's arm C1 | 13 | 6 | 11.9 [3.6, 20.8] | 17.5 [3.3, 38.2] | 6.1 | 13 | 17.5 [3.0, 58.6] | 3.0 |
| GTM_T0 | function: true name, owner's arm C1 | 13 | 6 |  | 17.5 [3.3, 38.2] | 6.1 | 13 | 17.5 [3.0, 58.6] | 3.0 |
| GTM_T2 | chain as it runs | 13 | 6 | 16.9 [11.0, 18.3] | 21.0 [2.6, 37.2] | 10.7 | 13 | 16.0 [2.7, 63.5] | 6.4 |
| GTM_T2 | function: chain's name, the arm's own volume | 13 | 6 |  | 21.0 [2.6, 37.2] | 10.7 | 13 | 16.0 [2.7, 63.5] | 6.4 |
| GTM_T2 | function: true name, the arm's own volume | 13 | 6 |  | 21.0 [2.6, 37.2] | 10.7 | 13 | 16.0 [2.7, 63.5] | 6.4 |
| ORN_T0 | chain as it runs | 13 | 6 | 20.2 [12.4, 29.6] | 27.8 [1.7, 47.6] | 18.8 | 13 | 26.2 [5.5, 58.7] | 13.8 |
| ORN_T0 | function: chain's name, the arm's own volume | 13 | 6 |  | 27.8 [1.7, 47.6] | 18.8 | 13 | 26.2 [5.5, 58.7] | 13.8 |
| ORN_T0 | function: true name, the arm's own volume | 13 | 6 |  | 27.8 [1.7, 47.6] | 18.8 | 13 | 26.2 [5.5, 58.7] | 13.8 |
| ORN_T0 | function: chain's name, owner's arm C1 | 13 | 6 | 11.9 [3.6, 20.8] | 17.5 [3.3, 38.2] | 6.1 | 13 | 17.5 [3.0, 58.6] | 3.0 |
| ORN_T0 | function: true name, owner's arm C1 | 13 | 6 |  | 17.5 [3.3, 38.2] | 6.1 | 13 | 17.5 [3.0, 58.6] | 3.0 |
| ORN_T2 | chain as it runs | 13 | 6 | 14.6 [13.5, 33.8] | 20.0 [2.7, 55.4] | 8.0 | 13 | 14.4 [3.5, 64.4] | 5.5 |
| ORN_T2 | function: chain's name, the arm's own volume | 13 | 6 |  | 20.0 [2.7, 55.4] | 8.0 | 13 | 14.4 [3.5, 64.4] | 5.5 |
| ORN_T2 | function: true name, the arm's own volume | 13 | 6 |  | 20.0 [2.7, 55.4] | 8.0 | 13 | 14.4 [3.5, 64.4] | 5.5 |

## Table C1.6, after the look: the chain as it runs and the frozen function, the 19 held-out meshes of G2 (new foods), line: all weighed objects

Mass and volume on the objects of the line; kcal on those with a sheet kcal value.  function = mode dsh.

| arm | line | n obj | n fam | volume APE [95% CI] | mass APE [95% CI] | mass signed | n kcal | kcal E0 APE [95% CI] | kcal E0 signed |
|---|---|---|---|---|---|---|---|---|---|
| BASE | chain as it runs | 19 | 7 | 23.7 [14.6, 26.4] | 28.9 [19.5, 61.7] | 6.4 | 19 | 54.5 [43.1, 70.2] | -27.6 |
| BASE | function: chain's name, the arm's own volume | 19 | 7 |  | 28.9 [19.5, 61.7] | 6.4 | 19 | 54.5 [43.1, 70.2] | -27.6 |
| BASE | function: true name, the arm's own volume | 19 | 7 |  | 28.9 [6.4, 61.7] | 6.4 | 19 | 37.3 [9.7, 66.9] | 5.5 |
| BASE | function: chain's name, owner's arm C1 | 19 | 7 | 14.5 [5.4, 20.8] | 28.9 [21.5, 55.6] | -2.6 | 19 | 55.1 [40.3, 65.5] | -32.4 |
| BASE | function: true name, owner's arm C1 | 19 | 7 |  | 28.9 [5.7, 58.0] | -0.8 | 19 | 28.5 [4.6, 60.0] | -1.6 |
| CAP | chain as it runs | 19 | 7 | 15.1 [13.5, 31.3] | 25.2 [12.3, 63.0] | -4.1 | 19 | 49.1 [14.1, 77.2] | -12.7 |
| CAP | function: chain's name, the arm's own volume | 19 | 7 |  | 25.2 [12.3, 63.0] | -4.1 | 19 | 49.1 [14.1, 77.2] | -12.7 |
| CAP | function: true name, the arm's own volume | 19 | 7 |  | 22.4 [3.2, 63.0] | -2.2 | 19 | 21.9 [5.5, 74.3] | 0.5 |
| SEG | chain as it runs | 19 | 7 | 23.7 [14.6, 26.4] | 27.6 [12.1, 61.7] | -1.6 | 19 | 57.6 [30.4, 82.7] | -11.7 |
| SEG | function: chain's name, the arm's own volume | 19 | 7 |  | 27.6 [12.1, 61.7] | -1.6 | 19 | 57.6 [30.4, 82.7] | -11.7 |
| SEG | function: true name, the arm's own volume | 19 | 7 |  | 28.9 [6.4, 61.7] | 6.4 | 19 | 37.3 [9.7, 66.9] | 5.5 |
| SEG | function: chain's name, owner's arm C1 | 19 | 7 | 14.5 [5.4, 20.8] | 33.4 [12.3, 58.0] | -7.9 | 19 | 58.2 [35.9, 75.9] | -17.6 |
| SEG | function: true name, owner's arm C1 | 19 | 7 |  | 28.9 [5.7, 58.0] | -0.8 | 19 | 28.5 [4.6, 60.0] | -1.6 |
| FROZEN1 | chain as it runs | 19 | 7 | 15.1 [13.5, 31.3] | 32.9 [20.0, 63.0] | -18.0 | 19 | 59.0 [29.9, 77.2] | -15.0 |
| FROZEN1 | function: chain's name, the arm's own volume | 19 | 7 |  | 32.9 [18.0, 63.0] | -18.0 | 19 | 59.0 [29.9, 77.2] | -15.0 |
| FROZEN1 | function: true name, the arm's own volume | 19 | 7 |  | 23.0 [3.2, 63.0] | -2.2 | 19 | 21.6 [5.5, 74.3] | 0.5 |
| NAM8 | chain as it runs | 19 | 7 | 15.1 [13.5, 31.3] | 25.2 [12.3, 63.0] | -4.1 | 19 | 49.2 [14.1, 77.2] | -12.7 |
| NAM8 | function: chain's name, the arm's own volume | 19 | 7 |  | 25.2 [12.3, 63.0] | -4.1 | 19 | 49.2 [14.1, 77.2] | -12.7 |
| NAM8 | function: true name, the arm's own volume | 19 | 7 |  | 23.0 [3.2, 63.0] | -2.2 | 19 | 21.6 [5.5, 74.3] | 0.5 |
| GTM_T0 | chain as it runs | 19 | 7 | 23.5 [10.2, 25.4] | 29.1 [7.8, 48.6] | 9.9 | 19 | 38.2 [9.9, 64.5] | 5.7 |
| GTM_T0 | function: chain's name, the arm's own volume | 19 | 7 |  | 29.1 [7.8, 48.6] | 9.9 | 19 | 38.2 [9.9, 64.5] | 5.7 |
| GTM_T0 | function: true name, the arm's own volume | 19 | 7 |  | 29.1 [7.8, 48.6] | 9.9 | 19 | 38.2 [9.9, 64.5] | 5.7 |
| GTM_T0 | function: chain's name, owner's arm C1 | 19 | 7 | 14.5 [5.4, 20.8] | 28.9 [5.7, 58.0] | -0.8 | 19 | 28.5 [4.6, 60.0] | -1.6 |
| GTM_T0 | function: true name, owner's arm C1 | 19 | 7 |  | 28.9 [5.7, 58.0] | -0.8 | 19 | 28.5 [4.6, 60.0] | -1.6 |
| GTM_T2 | chain as it runs | 19 | 7 | 16.9 [7.0, 20.8] | 30.3 [2.7, 48.8] | 2.5 | 19 | 22.8 [6.4, 63.5] | 1.8 |
| GTM_T2 | function: chain's name, the arm's own volume | 19 | 7 |  | 30.3 [2.7, 48.8] | 2.5 | 19 | 22.8 [6.4, 63.5] | 1.8 |
| GTM_T2 | function: true name, the arm's own volume | 19 | 7 |  | 30.3 [2.7, 48.8] | 2.5 | 19 | 22.8 [6.4, 63.5] | 1.8 |
| ORN_T0 | chain as it runs | 19 | 7 | 23.7 [14.6, 26.4] | 28.9 [6.4, 61.7] | 6.4 | 19 | 37.3 [9.7, 66.9] | 5.5 |
| ORN_T0 | function: chain's name, the arm's own volume | 19 | 7 |  | 28.9 [6.4, 61.7] | 6.4 | 19 | 37.3 [9.7, 66.9] | 5.5 |
| ORN_T0 | function: true name, the arm's own volume | 19 | 7 |  | 28.9 [6.4, 61.7] | 6.4 | 19 | 37.3 [9.7, 66.9] | 5.5 |
| ORN_T0 | function: chain's name, owner's arm C1 | 19 | 7 | 14.5 [5.4, 20.8] | 28.9 [5.7, 58.0] | -0.8 | 19 | 28.5 [4.6, 60.0] | -1.6 |
| ORN_T0 | function: true name, owner's arm C1 | 19 | 7 |  | 28.9 [5.7, 58.0] | -0.8 | 19 | 28.5 [4.6, 60.0] | -1.6 |
| ORN_T2 | chain as it runs | 19 | 7 | 15.1 [13.5, 31.3] | 23.0 [3.2, 63.0] | -2.2 | 19 | 21.6 [5.5, 74.3] | 0.5 |
| ORN_T2 | function: chain's name, the arm's own volume | 19 | 7 |  | 23.0 [3.2, 63.0] | -2.2 | 19 | 21.6 [5.5, 74.3] | 0.5 |
| ORN_T2 | function: true name, the arm's own volume | 19 | 7 |  | 23.0 [3.2, 63.0] | -2.2 | 19 | 21.6 [5.5, 74.3] | 0.5 |

## Table C2.1, after the look: the function with the chain's name on the arm's own volume, modes dsh and s, kcal E0 and E1, all 46 weighed development objects, line: declared primary (no mass_suspect)

| arm | n obj | n fam | mass dsh APE [95% CI] | mass s APE [95% CI] | kcal E0 dsh APE [95% CI] | kcal E0 s APE [95% CI] | kcal E1 dsh APE [95% CI] | kcal E1 s APE [95% CI] |
|---|---|---|---|---|---|---|---|---|
| BASE | 37 | 17 | 19.5 [7.8, 28.7] | 21.1 [14.0, 28.7] | 24.6 [16.0, 54.5] | 32.3 [17.7, 54.5] | 23.2 [17.3, 50.6] | 24.0 [17.9, 54.5] |
| CAP | 37 | 17 | 13.6 [12.4, 24.5] | 20.0 [12.9, 32.5] | 18.6 [9.2, 28.9] | 20.8 [14.1, 28.9] | 20.1 [12.9, 40.4] | 22.8 [13.6, 47.8] |
| SEG | 37 | 17 | 16.9 [7.8, 29.5] | 18.1 [10.0, 33.5] | 23.3 [11.7, 54.5] | 30.3 [16.3, 54.5] | 29.5 [16.1, 58.3] | 30.4 [16.3, 58.2] |
| FROZEN1 | 37 | 17 | 18.0 [13.2, 24.5] | 23.2 [19.0, 28.4] | 22.3 [9.4, 59.3] | 28.1 [21.4, 60.6] | 24.0 [14.1, 64.4] | 33.4 [20.9, 64.4] |
| NAM8 | 37 | 17 | 12.9 [11.4, 20.0] | 19.1 [12.7, 30.9] | 18.6 [9.2, 26.7] | 20.8 [14.1, 28.9] | 17.8 [12.6, 37.8] | 20.6 [13.6, 39.1] |
| GTM_T0 | 37 | 17 | 17.1 [8.8, 29.5] | 19.3 [10.4, 35.8] | 18.7 [11.3, 29.9] | 26.2 [14.3, 35.7] | 19.3 [10.0, 40.9] | 24.6 [12.4, 48.2] |
| GTM_T2 | 37 | 17 | 13.3 [6.8, 23.4] | 19.4 [10.1, 25.0] | 15.9 [6.4, 22.2] | 21.7 [10.7, 24.7] | 14.9 [8.2, 27.4] | 19.5 [10.7, 31.1] |
| ORN_T0 | 37 | 17 | 17.3 [9.6, 29.2] | 18.8 [9.6, 34.8] | 18.6 [11.0, 29.2] | 25.1 [14.7, 35.8] | 19.4 [10.6, 40.0] | 21.7 [12.9, 45.1] |
| ORN_T2 | 37 | 17 | 15.1 [7.9, 22.3] | 19.1 [8.8, 23.8] | 14.8 [8.5, 23.2] | 21.7 [11.0, 25.6] | 14.2 [9.4, 28.6] | 19.6 [11.5, 32.6] |

The same on the owner's arm C1 (arms that read T0), all 46 weighed development objects, line: declared primary (no mass_suspect)

| arm | n obj | n fam | mass dsh APE [95% CI] | mass s APE [95% CI] | kcal E0 dsh APE [95% CI] | kcal E0 s APE [95% CI] | kcal E1 dsh APE [95% CI] | kcal E1 s APE [95% CI] |
|---|---|---|---|---|---|---|---|---|
| BASE | 37 | 17 | 15.8 [8.0, 28.9] | 21.5 [10.5, 30.9] | 20.7 [15.7, 58.3] | 30.6 [20.7, 58.3] | 20.7 [9.2, 38.1] | 28.7 [15.7, 45.4] |
| SEG | 37 | 17 | 14.3 [7.5, 26.3] | 23.7 [11.9, 32.9] | 21.3 [15.2, 55.5] | 33.7 [20.8, 40.4] | 31.4 [11.5, 56.8] | 33.9 [22.3, 53.8] |
| GTM_T0 | 37 | 17 | 14.4 [6.7, 26.0] | 23.7 [9.5, 32.2] | 15.8 [10.4, 25.5] | 23.3 [18.5, 35.3] | 14.1 [8.5, 31.6] | 29.0 [11.9, 41.5] |
| ORN_T0 | 37 | 17 | 14.4 [6.7, 26.0] | 23.7 [9.5, 32.2] | 15.8 [10.4, 25.5] | 23.3 [18.5, 35.3] | 14.1 [8.5, 31.6] | 29.0 [11.9, 41.5] |

## Table C2.2, after the look: the function with the chain's name on the arm's own volume, modes dsh and s, kcal E0 and E1, all 46 weighed development objects, line: all weighed objects

| arm | n obj | n fam | mass dsh APE [95% CI] | mass s APE [95% CI] | kcal E0 dsh APE [95% CI] | kcal E0 s APE [95% CI] | kcal E1 dsh APE [95% CI] | kcal E1 s APE [95% CI] |
|---|---|---|---|---|---|---|---|---|
| BASE | 46 | 19 | 21.9 [15.0, 29.5] | 22.2 [17.9, 35.1] | 27.6 [16.4, 56.5] | 37.7 [23.4, 56.5] | 28.9 [18.3, 53.7] | 28.9 [20.0, 57.6] |
| CAP | 46 | 19 | 18.5 [12.6, 33.0] | 21.7 [13.6, 33.7] | 20.2 [12.7, 39.1] | 23.1 [18.0, 44.4] | 24.5 [13.6, 50.7] | 28.4 [15.3, 53.3] |
| SEG | 46 | 19 | 21.5 [12.1, 32.9] | 21.5 [14.0, 39.4] | 29.2 [14.3, 60.1] | 33.6 [19.2, 58.2] | 42.8 [17.3, 65.3] | 46.4 [18.7, 66.9] |
| FROZEN1 | 46 | 19 | 20.4 [12.9, 29.2] | 24.9 [18.0, 34.3] | 24.5 [15.0, 71.7] | 29.9 [21.6, 71.7] | 29.9 [15.0, 72.7] | 36.8 [21.3, 72.7] |
| NAM8 | 46 | 19 | 17.8 [12.3, 29.4] | 20.5 [13.3, 34.1] | 20.2 [12.7, 46.6] | 23.1 [16.1, 46.6] | 20.2 [13.6, 50.7] | 28.2 [14.1, 53.3] |
| GTM_T0 | 46 | 19 | 24.1 [10.5, 36.2] | 25.4 [14.1, 42.5] | 20.0 [13.2, 35.0] | 30.6 [15.5, 38.4] | 26.7 [11.6, 45.7] | 26.7 [15.9, 52.6] |
| GTM_T2 | 46 | 19 | 18.8 [11.7, 28.5] | 21.0 [11.7, 30.3] | 19.9 [11.3, 27.4] | 22.3 [16.0, 27.0] | 18.3 [11.7, 31.7] | 21.0 [13.6, 36.0] |
| ORN_T0 | 46 | 19 | 24.3 [12.5, 34.0] | 25.4 [12.9, 40.9] | 20.5 [13.6, 33.4] | 26.2 [16.3, 37.7] | 26.2 [13.8, 54.5] | 26.2 [14.4, 53.6] |
| ORN_T2 | 46 | 19 | 18.2 [11.9, 26.9] | 20.9 [13.1, 29.2] | 19.0 [11.5, 28.6] | 22.0 [14.4, 27.8] | 18.1 [12.6, 31.4] | 20.8 [14.0, 37.6] |

The same on the owner's arm C1 (arms that read T0), all 46 weighed development objects, line: all weighed objects

| arm | n obj | n fam | mass dsh APE [95% CI] | mass s APE [95% CI] | kcal E0 dsh APE [95% CI] | kcal E0 s APE [95% CI] | kcal E1 dsh APE [95% CI] | kcal E1 s APE [95% CI] |
|---|---|---|---|---|---|---|---|---|
| BASE | 46 | 19 | 19.2 [10.4, 29.5] | 25.5 [13.8, 31.4] | 27.8 [17.0, 58.3] | 35.6 [20.8, 58.3] | 27.8 [11.5, 42.4] | 30.9 [15.8, 46.7] |
| SEG | 46 | 19 | 21.0 [9.2, 32.1] | 26.0 [15.3, 33.8] | 34.0 [16.5, 58.4] | 35.6 [22.0, 58.4] | 34.0 [21.0, 58.6] | 38.4 [28.8, 58.6] |
| GTM_T0 | 46 | 19 | 17.2 [8.0, 31.6] | 28.0 [12.3, 33.8] | 17.5 [13.0, 29.9] | 26.7 [20.4, 37.4] | 20.6 [9.2, 40.3] | 30.5 [15.9, 43.1] |
| ORN_T0 | 46 | 19 | 17.2 [8.0, 31.6] | 28.0 [12.3, 33.8] | 17.5 [13.0, 29.9] | 26.7 [20.4, 37.4] | 20.6 [9.2, 40.3] | 30.5 [15.9, 43.1] |

## Table C3.1, after the look: paired, the function minus the chain as it runs (negative = the function has the lower error), all 46 weighed development objects, line: declared primary (no mass_suspect)

P1 / P2: chain name, the arm's own volume, mass / kcal E0.  P3 / P4: chain name, owner's arm C1 (arms BASE and SEG).  Extras, not in the brief: X1 / X2 = function with the TRUE name minus function with the chain's name on the own volume (the cost of the name); X3 / X4 = function on C1 minus function on the own volume (the volume arm alone).  Words as in stage K1.

| arm | pair | n | n fam | median APE A | median APE B | diff of medians [CI] | median of diffs [CI] | word |
|---|---|---|---|---|---|---|---|---|
| BASE | P1 | 37 | 17 | 19.5 | 21.1 | -1.7 [-5.2, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | P2 | 36 | 17 | 24.6 | 32.3 | -7.7 [-13.2, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | P3 | 37 | 17 | 15.8 | 21.1 | -5.3 [-10.7, 3.7] | -3.4 [-8.2, 2.8] | NO RESOLVABLE DIFFERENCE |
| BASE | P4 | 36 | 17 | 20.7 | 32.3 | -11.6 [-18.5, 5.7] | -4.4 [-15.4, 2.4] | NO RESOLVABLE DIFFERENCE |
| BASE | X1 | 37 | 17 | 17.3 | 19.5 | -2.2 [-12.2, 10.3] | 0.0 [-0.8, 2.3] | NO RESOLVABLE DIFFERENCE |
| BASE | X2 | 36 | 17 | 18.6 | 24.6 | -6.1 [-33.8, 1.5] | 0.0 [-20.6, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | X3 | 37 | 17 | 15.8 | 19.5 | -3.7 [-8.4, 5.5] | 0.0 [-7.6, 3.1] | DISAGREE |
| BASE | X4 | 36 | 17 | 20.7 | 24.6 | -3.9 [-8.8, 5.7] | 0.0 [-8.8, 4.1] | NO RESOLVABLE DIFFERENCE |
| CAP | P1 | 37 | 17 | 13.6 | 20.0 | -6.4 [-12.3, 0.0] | 0.0 [-0.1, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | P2 | 36 | 17 | 18.6 | 20.8 | -2.2 [-10.1, 0.0] | 0.0 [-0.1, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | X1 | 37 | 17 | 15.6 | 13.6 | 2.0 [-8.9, 8.8] | 0.0 [-0.9, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | X2 | 36 | 17 | 16.7 | 18.6 | -1.9 [-8.6, 4.8] | 0.0 [-3.7, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | P1 | 37 | 17 | 16.9 | 18.1 | -1.2 [-7.4, 6.0] | 0.0 [-0.1, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | P2 | 36 | 17 | 23.3 | 30.3 | -7.0 [-14.6, 4.1] | 0.0 [-1.3, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | P3 | 37 | 17 | 14.3 | 18.1 | -3.8 [-11.4, 5.3] | 0.5 [-10.5, 3.6] | DISAGREE |
| SEG | P4 | 36 | 17 | 21.3 | 30.3 | -8.9 [-18.0, 8.0] | -5.4 [-19.5, 4.1] | NO RESOLVABLE DIFFERENCE |
| SEG | X1 | 37 | 17 | 17.3 | 16.9 | 0.4 [-9.9, 12.2] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | X2 | 36 | 17 | 18.6 | 23.3 | -4.7 [-32.5, 2.4] | 0.0 [-17.3, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | X3 | 37 | 17 | 14.3 | 16.9 | -2.6 [-8.5, 5.4] | 1.4 [-7.3, 3.2] | DISAGREE |
| SEG | X4 | 36 | 17 | 21.3 | 23.3 | -2.0 [-11.6, 11.1] | -1.9 [-8.8, 4.5] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | P1 | 37 | 17 | 18.0 | 23.2 | -5.2 [-11.0, 0.0] | 0.0 [-2.3, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | P2 | 36 | 17 | 22.3 | 28.1 | -5.8 [-14.8, 0.0] | 0.0 [-1.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | X1 | 37 | 17 | 15.1 | 18.0 | -2.9 [-10.7, 2.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | X2 | 36 | 17 | 14.8 | 22.3 | -7.5 [-39.2, 0.0] | 0.0 [-18.3, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | P1 | 37 | 17 | 12.9 | 19.1 | -6.2 [-12.4, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | P2 | 36 | 17 | 18.6 | 20.8 | -2.2 [-10.4, 0.0] | 0.0 [-0.1, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | X1 | 37 | 17 | 15.1 | 12.9 | 2.1 [-7.3, 7.6] | 0.0 [-0.9, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | X2 | 36 | 17 | 14.8 | 18.6 | -3.8 [-8.8, 2.2] | 0.0 [-3.7, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | P1 | 37 | 17 | 17.1 | 19.3 | -2.2 [-11.6, 3.2] | 0.0 [-3.9, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | P2 | 36 | 17 | 18.7 | 26.2 | -7.5 [-16.0, 1.3] | 0.0 [-12.5, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | X1 | 37 | 17 | 17.1 | 17.1 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | X2 | 36 | 17 | 18.7 | 18.7 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | P1 | 37 | 17 | 13.3 | 19.4 | -6.1 [-8.0, 2.4] | 0.0 [-7.9, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | P2 | 36 | 17 | 15.9 | 21.7 | -5.9 [-11.6, 0.6] | 0.0 [-8.7, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | X1 | 37 | 17 | 13.3 | 13.3 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | X2 | 36 | 17 | 15.9 | 15.9 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | P1 | 37 | 17 | 17.3 | 18.8 | -1.5 [-7.2, 1.8] | 0.0 [-2.9, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | P2 | 36 | 17 | 18.6 | 25.1 | -6.6 [-12.2, 0.1] | 0.0 [-10.5, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | X1 | 37 | 17 | 17.3 | 17.3 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | X2 | 36 | 17 | 18.6 | 18.6 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | P1 | 37 | 17 | 15.1 | 19.1 | -4.1 [-8.4, 2.8] | -0.1 [-7.6, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | P2 | 36 | 17 | 14.8 | 21.7 | -6.9 [-12.8, 0.6] | -0.7 [-6.7, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | X1 | 37 | 17 | 15.1 | 15.1 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | X2 | 36 | 17 | 14.8 | 14.8 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |

## Table C3.2, after the look: paired, the function minus the chain as it runs (negative = the function has the lower error), all 46 weighed development objects, line: all weighed objects

P1 / P2: chain name, the arm's own volume, mass / kcal E0.  P3 / P4: chain name, owner's arm C1 (arms BASE and SEG).  Extras, not in the brief: X1 / X2 = function with the TRUE name minus function with the chain's name on the own volume (the cost of the name); X3 / X4 = function on C1 minus function on the own volume (the volume arm alone).  Words as in stage K1.

| arm | pair | n | n fam | median APE A | median APE B | diff of medians [CI] | median of diffs [CI] | word |
|---|---|---|---|---|---|---|---|---|
| BASE | P1 | 46 | 19 | 21.9 | 22.2 | -0.3 [-5.6, 0.2] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | P2 | 45 | 19 | 27.6 | 37.7 | -10.0 [-13.2, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | P3 | 46 | 19 | 19.2 | 22.2 | -3.0 [-9.9, 2.4] | -4.3 [-8.7, -0.2] | NO RESOLVABLE DIFFERENCE |
| BASE | P4 | 45 | 19 | 27.8 | 37.7 | -9.9 [-17.6, 4.8] | -6.2 [-15.1, -0.1] | NO RESOLVABLE DIFFERENCE |
| BASE | X1 | 46 | 19 | 24.3 | 21.9 | 2.4 [-11.1, 9.6] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | X2 | 45 | 19 | 20.5 | 27.6 | -7.1 [-33.9, 0.9] | 0.0 [-16.6, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | X3 | 46 | 19 | 19.2 | 21.9 | -2.7 [-8.2, 2.7] | -3.6 [-8.6, 1.4] | NO RESOLVABLE DIFFERENCE |
| BASE | X4 | 45 | 19 | 27.8 | 27.6 | 0.1 [-9.0, 4.8] | -4.1 [-8.8, 3.0] | DISAGREE |
| CAP | P1 | 46 | 19 | 18.5 | 21.7 | -3.2 [-11.6, 0.6] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | P2 | 45 | 19 | 20.2 | 23.1 | -3.0 [-8.8, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | X1 | 46 | 19 | 19.6 | 18.5 | 1.1 [-6.7, 8.8] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | X2 | 45 | 19 | 20.0 | 20.2 | -0.2 [-14.6, 3.9] | 0.0 [-1.3, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | P1 | 46 | 19 | 21.5 | 21.5 | 0.0 [-8.1, 6.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | P2 | 45 | 19 | 29.2 | 33.6 | -4.4 [-13.2, 7.1] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | P3 | 46 | 19 | 21.0 | 21.5 | -0.5 [-12.7, 5.2] | -0.9 [-10.0, 3.1] | NO RESOLVABLE DIFFERENCE |
| SEG | P4 | 45 | 19 | 34.0 | 33.6 | 0.4 [-17.8, 8.7] | -6.0 [-19.5, 2.7] | DISAGREE |
| SEG | X1 | 46 | 19 | 24.3 | 21.5 | 2.8 [-10.0, 10.7] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | X2 | 45 | 19 | 20.5 | 29.2 | -8.7 [-35.9, 0.9] | 0.0 [-16.8, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | X3 | 46 | 19 | 21.0 | 21.5 | -0.5 [-8.6, 5.4] | -0.9 [-7.3, 2.9] | NO RESOLVABLE DIFFERENCE |
| SEG | X4 | 45 | 19 | 34.0 | 29.2 | 4.8 [-15.0, 9.4] | -4.5 [-8.8, 3.7] | DISAGREE |
| FROZEN1 | P1 | 46 | 19 | 20.4 | 24.9 | -4.5 [-11.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | P2 | 45 | 19 | 24.5 | 29.9 | -5.3 [-14.0, 0.0] | 0.0 [-0.1, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | X1 | 46 | 19 | 18.2 | 20.4 | -2.2 [-9.1, 4.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | X2 | 45 | 19 | 19.0 | 24.5 | -5.5 [-44.4, -0.3] | 0.0 [-16.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | P1 | 46 | 19 | 17.8 | 20.5 | -2.7 [-12.5, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | P2 | 45 | 19 | 20.2 | 23.1 | -3.0 [-9.4, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | X1 | 46 | 19 | 18.2 | 17.8 | 0.4 [-6.1, 8.3] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | X2 | 45 | 19 | 19.0 | 20.2 | -1.1 [-18.0, 1.5] | 0.0 [-3.7, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | P1 | 46 | 19 | 24.1 | 25.4 | -1.3 [-12.3, 2.2] | 0.0 [-1.8, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | P2 | 45 | 19 | 20.0 | 30.6 | -10.6 [-14.9, 0.1] | 0.0 [-2.3, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | X1 | 46 | 19 | 24.1 | 24.1 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | X2 | 45 | 19 | 20.0 | 20.0 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | P1 | 46 | 19 | 18.8 | 21.0 | -2.1 [-8.3, 1.6] | 0.0 [-2.7, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | P2 | 45 | 19 | 19.9 | 22.3 | -2.4 [-10.0, 1.1] | 0.0 [-4.1, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | X1 | 46 | 19 | 18.8 | 18.8 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | X2 | 45 | 19 | 19.9 | 19.9 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | P1 | 46 | 19 | 24.3 | 25.4 | -1.1 [-9.0, 1.2] | 0.0 [-1.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | P2 | 45 | 19 | 20.5 | 26.2 | -5.7 [-12.2, 0.0] | 0.0 [-4.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | X1 | 46 | 19 | 24.3 | 24.3 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | X2 | 45 | 19 | 20.5 | 20.5 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | P1 | 46 | 19 | 18.2 | 20.9 | -2.7 [-7.4, 1.6] | 0.0 [-4.6, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | P2 | 45 | 19 | 19.0 | 22.0 | -3.0 [-9.4, 2.5] | 0.0 [-6.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | X1 | 46 | 19 | 18.2 | 18.2 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | X2 | 45 | 19 | 19.0 | 19.0 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |

## Table C3.3, after the look: paired, the function minus the chain as it runs (negative = the function has the lower error), the 27 development objects (pool meshes of split train or val), line: declared primary (no mass_suspect)

P1 / P2: chain name, the arm's own volume, mass / kcal E0.  P3 / P4: chain name, owner's arm C1 (arms BASE and SEG).  Extras, not in the brief: X1 / X2 = function with the TRUE name minus function with the chain's name on the own volume (the cost of the name); X3 / X4 = function on C1 minus function on the own volume (the volume arm alone).  Words as in stage K1.

| arm | pair | n | n fam | median APE A | median APE B | diff of medians [CI] | median of diffs [CI] | word |
|---|---|---|---|---|---|---|---|---|
| BASE | P1 | 24 | 11 | 15.0 | 18.0 | -3.0 [-10.1, 0.0] | 0.0 [-2.9, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | P2 | 23 | 11 | 16.4 | 25.0 | -8.5 [-15.0, 0.7] | 0.0 [-10.5, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | P3 | 24 | 11 | 12.1 | 18.0 | -5.9 [-13.3, 8.1] | -2.1 [-12.6, 4.9] | NO RESOLVABLE DIFFERENCE |
| BASE | P4 | 23 | 11 | 17.8 | 25.0 | -7.2 [-20.7, 4.4] | -4.8 [-21.1, 3.3] | NO RESOLVABLE DIFFERENCE |
| BASE | X1 | 24 | 11 | 14.3 | 15.0 | -0.7 [-8.3, 9.4] | 0.0 [-0.8, 1.1] | NO RESOLVABLE DIFFERENCE |
| BASE | X2 | 23 | 11 | 16.4 | 16.4 | 0.0 [-28.0, 4.5] | 0.0 [-31.1, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | X3 | 24 | 11 | 12.1 | 15.0 | -2.9 [-9.8, 9.0] | 1.4 [-7.2, 4.8] | DISAGREE |
| BASE | X4 | 23 | 11 | 17.8 | 16.4 | 1.3 [-9.4, 5.9] | 1.4 [-10.0, 5.7] | NO RESOLVABLE DIFFERENCE |
| CAP | P1 | 24 | 11 | 13.3 | 20.1 | -6.8 [-16.2, 0.0] | 0.0 [-10.9, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | P2 | 23 | 11 | 18.0 | 20.2 | -2.2 [-11.5, 0.0] | 0.0 [-1.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | X1 | 24 | 11 | 14.9 | 13.3 | 1.6 [-5.9, 6.5] | 0.0 [-1.5, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | X2 | 23 | 11 | 18.1 | 18.0 | 0.1 [-2.9, 9.4] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | P1 | 24 | 11 | 16.7 | 18.0 | -1.3 [-14.3, 9.1] | 0.0 [-5.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | P2 | 23 | 11 | 15.3 | 25.0 | -9.6 [-16.4, 2.7] | 0.0 [-10.5, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | P3 | 24 | 11 | 15.8 | 18.0 | -2.3 [-19.4, 8.1] | -1.4 [-17.2, 4.9] | NO RESOLVABLE DIFFERENCE |
| SEG | P4 | 23 | 11 | 15.9 | 25.0 | -9.1 [-22.0, 8.8] | -8.0 [-22.0, 3.3] | NO RESOLVABLE DIFFERENCE |
| SEG | X1 | 24 | 11 | 14.8 | 16.7 | -1.9 [-13.5, 6.2] | 0.0 [-2.8, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | X2 | 23 | 11 | 16.4 | 15.3 | 1.1 [-29.4, 7.8] | 0.0 [-8.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | X3 | 24 | 11 | 15.8 | 16.7 | -1.0 [-11.6, 7.7] | -1.0 [-8.9, 3.1] | NO RESOLVABLE DIFFERENCE |
| SEG | X4 | 23 | 11 | 15.9 | 15.3 | 0.6 [-11.3, 9.9] | -6.0 [-11.8, 5.4] | DISAGREE |
| FROZEN1 | P1 | 24 | 11 | 14.9 | 23.0 | -8.0 [-12.7, 0.0] | 0.0 [-10.9, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | P2 | 23 | 11 | 19.0 | 23.1 | -4.1 [-16.4, 0.0] | -0.1 [-6.7, 0.0] | BETTER |
| FROZEN1 | X1 | 24 | 11 | 13.5 | 14.9 | -1.4 [-8.1, 2.4] | 0.0 [-2.3, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | X2 | 23 | 11 | 15.2 | 19.0 | -3.8 [-12.9, 6.5] | 0.0 [-7.8, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | P1 | 24 | 11 | 12.9 | 18.9 | -6.0 [-17.8, 0.0] | 0.0 [-10.9, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | P2 | 23 | 11 | 18.0 | 20.2 | -2.2 [-11.5, 0.0] | 0.0 [-1.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | X1 | 24 | 11 | 13.5 | 12.9 | 0.6 [-4.5, 6.2] | 0.0 [-1.6, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | X2 | 23 | 11 | 15.2 | 18.0 | -2.8 [-3.5, 4.6] | 0.0 [-1.3, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | P1 | 24 | 11 | 14.6 | 18.6 | -3.9 [-14.2, 3.4] | -1.9 [-14.3, 0.1] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | P2 | 23 | 11 | 15.6 | 25.6 | -10.0 [-18.9, 1.3] | -4.4 [-14.3, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | X1 | 24 | 11 | 14.6 | 14.6 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | X2 | 23 | 11 | 15.6 | 15.6 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | P1 | 24 | 11 | 13.0 | 13.6 | -0.6 [-10.8, 2.8] | -4.7 [-12.5, -0.1] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | P2 | 23 | 11 | 15.8 | 22.2 | -6.4 [-12.8, 0.4] | -5.0 [-15.1, -0.6] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | X1 | 24 | 11 | 13.0 | 13.0 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | X2 | 23 | 11 | 15.8 | 15.8 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | P1 | 24 | 11 | 14.8 | 17.2 | -2.4 [-11.4, 3.2] | -1.9 [-13.5, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | P2 | 23 | 11 | 16.4 | 25.0 | -8.5 [-15.0, 0.1] | -5.0 [-13.2, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | X1 | 24 | 11 | 14.8 | 14.8 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | X2 | 23 | 11 | 16.4 | 16.4 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | P1 | 24 | 11 | 13.5 | 17.2 | -3.7 [-11.8, 3.9] | -6.2 [-12.4, -0.1] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | P2 | 23 | 11 | 15.2 | 22.1 | -6.9 [-13.3, 0.5] | -6.5 [-14.9, -1.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | X1 | 24 | 11 | 13.5 | 13.5 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | X2 | 23 | 11 | 15.2 | 15.2 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |

## Table C3.4, after the look: paired, the function minus the chain as it runs (negative = the function has the lower error), the 27 development objects (pool meshes of split train or val), line: all weighed objects

P1 / P2: chain name, the arm's own volume, mass / kcal E0.  P3 / P4: chain name, owner's arm C1 (arms BASE and SEG).  Extras, not in the brief: X1 / X2 = function with the TRUE name minus function with the chain's name on the own volume (the cost of the name); X3 / X4 = function on C1 minus function on the own volume (the volume arm alone).  Words as in stage K1.

| arm | pair | n | n fam | median APE A | median APE B | diff of medians [CI] | median of diffs [CI] | word |
|---|---|---|---|---|---|---|---|---|
| BASE | P1 | 27 | 12 | 17.3 | 18.3 | -0.9 [-10.1, 1.0] | 0.0 [-3.9, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | P2 | 26 | 12 | 17.1 | 25.1 | -8.0 [-14.6, 0.7] | 0.0 [-10.5, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | P3 | 27 | 12 | 13.8 | 18.3 | -4.4 [-12.9, 7.6] | -4.0 [-13.1, 3.1] | NO RESOLVABLE DIFFERENCE |
| BASE | P4 | 26 | 12 | 19.1 | 25.1 | -6.0 [-22.0, 4.5] | -7.6 [-23.2, 2.2] | NO RESOLVABLE DIFFERENCE |
| BASE | X1 | 27 | 12 | 15.1 | 17.3 | -2.2 [-7.5, 9.1] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | X2 | 26 | 12 | 17.4 | 17.1 | 0.3 [-40.3, 4.3] | 0.0 [-31.1, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | X3 | 27 | 12 | 13.8 | 17.3 | -3.5 [-10.0, 8.3] | 1.0 [-8.9, 3.9] | DISAGREE |
| BASE | X4 | 26 | 12 | 19.1 | 17.1 | 2.0 [-13.4, 5.9] | -3.9 [-16.3, 5.4] | DISAGREE |
| CAP | P1 | 27 | 12 | 13.6 | 19.1 | -5.5 [-15.6, 0.5] | 0.0 [-9.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | P2 | 26 | 12 | 18.1 | 20.8 | -2.8 [-11.0, 0.0] | 0.0 [-1.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | X1 | 27 | 12 | 18.1 | 13.6 | 4.5 [-4.0, 10.7] | 0.0 [-0.7, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | X2 | 26 | 12 | 18.6 | 18.1 | 0.5 [-2.9, 9.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | P1 | 27 | 12 | 17.3 | 18.1 | -0.8 [-10.9, 9.1] | 0.0 [-5.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | P2 | 26 | 12 | 15.9 | 25.1 | -9.3 [-15.7, 2.9] | 0.0 [-10.5, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | P3 | 27 | 12 | 17.2 | 18.1 | -0.9 [-19.4, 6.6] | -3.4 [-17.9, 4.9] | NO RESOLVABLE DIFFERENCE |
| SEG | P4 | 26 | 12 | 18.7 | 25.1 | -6.4 [-22.1, 9.1] | -8.4 [-24.4, 3.3] | NO RESOLVABLE DIFFERENCE |
| SEG | X1 | 27 | 12 | 16.1 | 17.3 | -1.2 [-13.3, 6.1] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | X2 | 26 | 12 | 17.4 | 15.9 | 1.5 [-42.5, 7.4] | 0.0 [-4.3, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | X3 | 27 | 12 | 17.2 | 17.3 | -0.1 [-12.7, 7.2] | -3.4 [-9.5, 3.1] | NO RESOLVABLE DIFFERENCE |
| SEG | X4 | 26 | 12 | 18.7 | 15.9 | 2.8 [-13.6, 9.7] | -6.3 [-16.3, 5.4] | DISAGREE |
| FROZEN1 | P1 | 27 | 12 | 14.1 | 22.7 | -8.6 [-12.7, 0.0] | 0.0 [-9.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | P2 | 26 | 12 | 20.2 | 24.4 | -4.1 [-14.9, 0.0] | 0.0 [-6.6, 0.0] | BETTER |
| FROZEN1 | X1 | 27 | 12 | 15.6 | 14.1 | 1.4 [-7.1, 7.4] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | X2 | 26 | 12 | 16.7 | 20.2 | -3.6 [-65.8, 4.3] | 0.0 [-7.8, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | P1 | 27 | 12 | 12.9 | 18.7 | -5.8 [-16.0, 0.0] | 0.0 [-9.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | P2 | 26 | 12 | 18.1 | 20.8 | -2.8 [-11.0, 0.0] | 0.0 [-1.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | X1 | 27 | 12 | 15.6 | 12.9 | 2.6 [-3.0, 8.5] | 0.0 [-0.7, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | X2 | 26 | 12 | 16.7 | 18.1 | -1.4 [-3.8, 4.4] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | P1 | 27 | 12 | 16.4 | 18.7 | -2.3 [-14.2, 3.4] | -1.8 [-13.5, 0.1] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | P2 | 26 | 12 | 17.0 | 28.1 | -11.1 [-17.6, 1.3] | -3.4 [-13.5, 0.9] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | X1 | 27 | 12 | 16.4 | 16.4 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | X2 | 26 | 12 | 17.0 | 17.0 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | P1 | 27 | 12 | 13.3 | 17.3 | -4.0 [-11.6, 2.5] | -3.6 [-10.6, 0.1] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | P2 | 26 | 12 | 17.2 | 22.2 | -5.0 [-10.8, 0.9] | -4.5 [-13.4, -0.1] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | X1 | 27 | 12 | 13.3 | 13.3 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | X2 | 26 | 12 | 17.2 | 17.2 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | P1 | 27 | 12 | 16.1 | 18.1 | -2.0 [-11.4, 1.5] | -1.9 [-10.1, 1.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | P2 | 26 | 12 | 17.4 | 25.1 | -7.8 [-14.6, 0.1] | -4.7 [-12.4, 0.9] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | X1 | 27 | 12 | 16.1 | 16.1 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | X2 | 26 | 12 | 17.4 | 17.4 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | P1 | 27 | 12 | 15.6 | 19.1 | -3.6 [-8.5, 3.0] | -5.6 [-10.9, -0.1] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | P2 | 26 | 12 | 16.7 | 22.0 | -5.4 [-11.4, 2.5] | -6.2 [-13.1, -1.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | X1 | 27 | 12 | 15.6 | 15.6 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | X2 | 26 | 12 | 16.7 | 16.7 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |

## Table C3.5, after the look: paired, the function minus the chain as it runs (negative = the function has the lower error), the 19 held-out meshes of G2 (new foods), line: declared primary (no mass_suspect)

P1 / P2: chain name, the arm's own volume, mass / kcal E0.  P3 / P4: chain name, owner's arm C1 (arms BASE and SEG).  Extras, not in the brief: X1 / X2 = function with the TRUE name minus function with the chain's name on the own volume (the cost of the name); X3 / X4 = function on C1 minus function on the own volume (the volume arm alone).  Words as in stage K1.

| arm | pair | n | n fam | median APE A | median APE B | diff of medians [CI] | median of diffs [CI] | word |
|---|---|---|---|---|---|---|---|---|
| BASE | P1 | 13 | 6 | 21.8 | 21.8 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | P2 | 13 | 6 | 54.5 | 54.5 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | P3 | 13 | 6 | 21.6 | 21.8 | -0.2 [-7.0, 2.2] | -3.9 [-11.2, 2.1] | NO RESOLVABLE DIFFERENCE |
| BASE | P4 | 13 | 6 | 58.3 | 54.5 | 3.8 [-11.7, 5.7] | -0.1 [-12.7, 3.0] | DISAGREE |
| BASE | X1 | 13 | 6 | 27.8 | 21.8 | 6.0 [-26.7, 22.4] | 0.0 [-19.5, 21.3] | NO RESOLVABLE DIFFERENCE |
| BASE | X2 | 13 | 6 | 26.2 | 54.5 | -28.3 [-57.1, 0.0] | -19.3 [-37.8, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | X3 | 13 | 6 | 21.6 | 21.8 | -0.2 [-7.0, 2.2] | -3.9 [-11.2, 2.1] | NO RESOLVABLE DIFFERENCE |
| BASE | X4 | 13 | 6 | 58.3 | 54.5 | 3.8 [-11.7, 5.7] | -0.1 [-12.7, 3.0] | DISAGREE |
| CAP | P1 | 13 | 6 | 20.0 | 20.0 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | P2 | 13 | 6 | 28.9 | 28.9 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | X1 | 13 | 6 | 20.0 | 20.0 | 0.0 [-19.6, 15.8] | 0.0 [-10.0, 11.0] | NO RESOLVABLE DIFFERENCE |
| CAP | X2 | 13 | 6 | 13.8 | 28.9 | -15.1 [-63.7, 0.0] | -3.7 [-15.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | P1 | 13 | 6 | 16.9 | 18.8 | -2.0 [-2.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | P2 | 13 | 6 | 52.4 | 54.5 | -2.1 [-2.6, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | P3 | 13 | 6 | 12.3 | 18.8 | -6.5 [-14.1, 9.9] | 2.7 [-11.2, 5.2] | DISAGREE |
| SEG | P4 | 13 | 6 | 37.7 | 54.5 | -16.8 [-18.9, 6.5] | 0.0 [-18.9, 5.4] | DISAGREE |
| SEG | X1 | 13 | 6 | 27.8 | 16.9 | 10.9 [-17.7, 26.4] | 0.0 [-9.0, 26.4] | NO RESOLVABLE DIFFERENCE |
| SEG | X2 | 13 | 6 | 26.2 | 52.4 | -26.3 [-54.4, 6.1] | -17.3 [-36.7, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | X3 | 13 | 6 | 12.3 | 16.9 | -4.6 [-12.1, 9.9] | 2.7 [-11.2, 5.2] | DISAGREE |
| SEG | X4 | 13 | 6 | 37.7 | 52.4 | -14.8 [-16.3, 6.5] | 0.0 [-16.3, 5.4] | DISAGREE |
| FROZEN1 | P1 | 13 | 6 | 25.2 | 25.2 | 0.0 [-2.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | P2 | 13 | 6 | 53.9 | 56.5 | -2.6 [-2.6, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | X1 | 13 | 6 | 20.0 | 25.2 | -5.2 [-24.8, 19.7] | 0.0 [-10.5, 4.9] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | X2 | 13 | 6 | 14.4 | 53.9 | -39.6 [-63.7, 0.0] | -18.3 [-33.9, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | P1 | 13 | 6 | 20.0 | 20.0 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | P2 | 13 | 6 | 28.9 | 28.9 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | X1 | 13 | 6 | 20.0 | 20.0 | 0.0 [-19.6, 16.1] | 0.0 [-10.0, 11.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | X2 | 13 | 6 | 14.4 | 28.9 | -14.6 [-63.7, 0.0] | -3.7 [-15.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | P1 | 13 | 6 | 26.7 | 26.7 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | P2 | 13 | 6 | 26.7 | 26.7 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | X1 | 13 | 6 | 26.7 | 26.7 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | X2 | 13 | 6 | 26.7 | 26.7 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | P1 | 13 | 6 | 21.0 | 21.0 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | P2 | 13 | 6 | 16.0 | 16.0 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | X1 | 13 | 6 | 21.0 | 21.0 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | X2 | 13 | 6 | 16.0 | 16.0 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | P1 | 13 | 6 | 27.8 | 27.8 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | P2 | 13 | 6 | 26.2 | 26.2 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | X1 | 13 | 6 | 27.8 | 27.8 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | X2 | 13 | 6 | 26.2 | 26.2 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | P1 | 13 | 6 | 20.0 | 20.0 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | P2 | 13 | 6 | 14.4 | 14.4 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | X1 | 13 | 6 | 20.0 | 20.0 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | X2 | 13 | 6 | 14.4 | 14.4 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |

## Table C3.6, after the look: paired, the function minus the chain as it runs (negative = the function has the lower error), the 19 held-out meshes of G2 (new foods), line: all weighed objects

P1 / P2: chain name, the arm's own volume, mass / kcal E0.  P3 / P4: chain name, owner's arm C1 (arms BASE and SEG).  Extras, not in the brief: X1 / X2 = function with the TRUE name minus function with the chain's name on the own volume (the cost of the name); X3 / X4 = function on C1 minus function on the own volume (the volume arm alone).  Words as in stage K1.

| arm | pair | n | n fam | median APE A | median APE B | diff of medians [CI] | median of diffs [CI] | word |
|---|---|---|---|---|---|---|---|---|
| BASE | P1 | 19 | 7 | 28.9 | 28.9 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | P2 | 19 | 7 | 54.5 | 54.5 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | P3 | 19 | 7 | 28.9 | 28.9 | 0.0 [-10.6, 2.2] | -4.5 [-11.2, -0.3] | DISAGREE |
| BASE | P4 | 19 | 7 | 55.1 | 54.5 | 0.5 [-6.8, 3.7] | -4.5 [-12.6, 3.0] | DISAGREE |
| BASE | X1 | 19 | 7 | 28.9 | 28.9 | 0.0 [-26.7, 20.3] | 0.0 [-18.8, 15.8] | NO RESOLVABLE DIFFERENCE |
| BASE | X2 | 19 | 7 | 37.3 | 54.5 | -17.3 [-45.2, 11.1] | -6.6 [-25.8, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | X3 | 19 | 7 | 28.9 | 28.9 | 0.0 [-10.6, 2.2] | -4.5 [-11.2, -0.3] | DISAGREE |
| BASE | X4 | 19 | 7 | 55.1 | 54.5 | 0.5 [-6.8, 3.7] | -4.5 [-12.6, 3.0] | DISAGREE |
| CAP | P1 | 19 | 7 | 25.2 | 25.2 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | P2 | 19 | 7 | 49.1 | 49.1 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | X1 | 19 | 7 | 22.4 | 25.2 | -2.8 [-18.2, 21.7] | 0.0 [-0.9, 2.4] | NO RESOLVABLE DIFFERENCE |
| CAP | X2 | 19 | 7 | 21.9 | 49.1 | -27.3 [-55.3, 9.9] | 0.0 [-11.1, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | P1 | 19 | 7 | 27.6 | 27.6 | 0.0 [-2.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | P2 | 19 | 7 | 57.6 | 57.6 | 0.0 [-2.6, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | P3 | 19 | 7 | 33.4 | 27.6 | 5.8 [-6.5, 5.8] | -0.3 [-9.5, 3.6] | DISAGREE |
| SEG | P4 | 19 | 7 | 58.2 | 57.6 | 0.6 [-17.3, 6.5] | -2.6 [-18.9, 4.8] | DISAGREE |
| SEG | X1 | 19 | 7 | 28.9 | 27.6 | 1.3 [-15.2, 19.1] | 0.0 [0.0, 12.0] | NO RESOLVABLE DIFFERENCE |
| SEG | X2 | 19 | 7 | 37.3 | 57.6 | -20.4 [-51.0, 6.1] | -16.8 [-33.6, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | X3 | 19 | 7 | 33.4 | 27.6 | 5.8 [-5.3, 5.8] | -0.3 [-9.2, 3.6] | DISAGREE |
| SEG | X4 | 19 | 7 | 58.2 | 57.6 | 0.6 [-14.8, 6.5] | -2.6 [-16.3, 4.8] | DISAGREE |
| FROZEN1 | P1 | 19 | 7 | 32.9 | 32.9 | 0.0 [-2.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | P2 | 19 | 7 | 59.0 | 59.0 | 0.0 [-2.6, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | X1 | 19 | 7 | 23.0 | 32.9 | -9.9 [-22.5, 19.7] | 0.0 [-4.7, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | X2 | 19 | 7 | 21.6 | 59.0 | -37.4 [-59.4, 0.0] | -13.5 [-33.9, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | P1 | 19 | 7 | 25.2 | 25.2 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | P2 | 19 | 7 | 49.2 | 49.2 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | X1 | 19 | 7 | 23.0 | 25.2 | -2.2 [-18.2, 21.3] | 0.0 [-0.9, 2.4] | NO RESOLVABLE DIFFERENCE |
| NAM8 | X2 | 19 | 7 | 21.6 | 49.2 | -27.6 [-55.5, 9.8] | 0.0 [-11.1, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | P1 | 19 | 7 | 29.1 | 29.1 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | P2 | 19 | 7 | 38.2 | 38.2 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | X1 | 19 | 7 | 29.1 | 29.1 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | X2 | 19 | 7 | 38.2 | 38.2 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | P1 | 19 | 7 | 30.3 | 30.3 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | P2 | 19 | 7 | 22.8 | 22.8 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | X1 | 19 | 7 | 30.3 | 30.3 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | X2 | 19 | 7 | 22.8 | 22.8 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | P1 | 19 | 7 | 28.9 | 28.9 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | P2 | 19 | 7 | 37.3 | 37.3 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | X1 | 19 | 7 | 28.9 | 28.9 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | X2 | 19 | 7 | 37.3 | 37.3 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | P1 | 19 | 7 | 23.0 | 23.0 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | P2 | 19 | 7 | 21.6 | 21.6 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | X1 | 19 | 7 | 23.0 | 23.0 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | X2 | 19 | 7 | 21.6 | 21.6 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |

## Table C4.1, after the look: errors split by whether the chain's name is exact, all 46 weighed development objects, line: declared primary (no mass_suspect)

function = mode dsh on the arm's own volume.  `name not at the price level` is the part of the not exact items whose name has a different price (price 0).

| arm | subset | n obj | n fam | chain mass APE [95% CI] | chain mass signed | function (chain's name) mass APE [95% CI] | function (true name) mass APE [95% CI] | chain kcal APE [95% CI] | chain kcal signed | function (chain's name) kcal E0 APE [95% CI] | function (true name) kcal E0 APE [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE | chain name = true name | 13 | 7 | 18.8 [6.0, 57.9] | -0.8 | 17.3 [5.1, 42.8] | 17.3 [5.1, 42.8] | 28.2 [17.0, 44.1] | -15.9 | 17.6 [10.0, 41.9] | 17.6 [10.0, 41.9] |
| BASE | chain name differs | 24 | 11 | 21.5 [6.2, 25.9] | 4.3 | 21.5 [6.2, 25.9] | 18.7 [8.9, 28.0] | 43.2 [16.0, 68.9] | 10.1 | 43.2 [16.0, 68.9] | 18.9 [8.9, 31.4] |
| BASE | name not at the price level | 17 | 9 | 21.8 [5.9, 28.4] | -1.6 | 21.8 [4.1, 28.4] | 26.2 [7.4, 28.0] | 55.3 [39.7, 82.7] | 15.9 | 55.3 [39.7, 82.7] | 26.2 [7.4, 31.4] |
| CAP | chain name = true name | 16 | 10 | 22.8 [17.2, 37.0] | -10.6 | 19.1 [11.1, 34.6] | 19.1 [11.1, 34.6] | 23.1 [20.0, 39.8] | -22.0 | 19.0 [9.0, 38.7] | 19.0 [9.0, 38.7] |
| CAP | chain name differs | 21 | 8 | 13.6 [10.6, 33.4] | -4.1 | 12.9 [10.6, 32.5] | 15.1 [3.7, 24.7] | 18.0 [8.5, 64.0] | -1.0 | 18.0 [8.5, 64.0] | 13.8 [4.2, 29.2] |
| CAP | name not at the price level | 12 | 6 | 28.8 [8.4, 38.0] | -23.8 | 23.8 [8.4, 37.5] | 22.0 [4.2, 29.9] | 46.4 [10.3, 180.7] | -1.7 | 46.4 [10.3, 180.7] | 24.3 [4.2, 30.7] |
| SEG | chain name = true name | 15 | 9 | 17.9 [6.0, 46.4] | -0.8 | 16.1 [5.1, 42.8] | 16.1 [5.1, 42.8] | 25.1 [14.0, 37.7] | -12.9 | 14.9 [10.0, 29.2] | 14.9 [10.0, 29.2] |
| SEG | chain name differs | 22 | 10 | 20.0 [5.1, 32.9] | 0.0 | 19.0 [5.1, 32.9] | 20.6 [9.6, 28.9] | 33.5 [11.7, 269.9] | 3.7 | 33.5 [11.7, 269.9] | 20.0 [11.3, 37.3] |
| SEG | name not at the price level | 15 | 7 | 27.6 [18.8, 51.0] | 1.6 | 27.6 [16.9, 51.0] | 27.4 [9.6, 41.9] | 82.7 [29.5, 398.5] | 55.0 | 82.7 [29.5, 398.5] | 27.4 [13.8, 37.5] |
| FROZEN1 | chain name = true name | 16 | 9 | 22.8 [12.7, 33.7] | -13.4 | 12.6 [8.9, 20.5] | 12.6 [8.9, 20.5] | 23.1 [20.0, 33.0] | -22.6 | 13.0 [8.5, 23.8] | 13.0 [8.5, 23.8] |
| FROZEN1 | chain name differs | 21 | 10 | 23.2 [18.0, 35.7] | -3.2 | 23.2 [18.0, 35.7] | 18.1 [3.7, 24.7] | 56.5 [15.0, 226.4] | 2.2 | 53.9 [15.0, 217.0] | 15.2 [4.9, 28.6] |
| FROZEN1 | name not at the price level | 16 | 8 | 26.5 [21.4, 37.8] | -7.4 | 26.5 [20.4, 37.8] | 19.1 [2.2, 24.7] | 77.1 [33.0, 370.4] | 64.1 | 77.1 [33.0, 370.4] | 19.1 [4.2, 28.6] |
| NAM8 | chain name = true name | 16 | 10 | 20.5 [12.7, 31.1] | -6.9 | 15.2 [9.4, 20.9] | 15.2 [9.4, 20.9] | 22.0 [19.1, 28.4] | -13.4 | 18.1 [9.0, 23.2] | 18.1 [9.0, 23.2] |
| NAM8 | chain name differs | 21 | 8 | 13.6 [10.6, 34.8] | -4.1 | 12.9 [10.6, 33.6] | 15.1 [3.7, 24.7] | 20.2 [11.0, 65.1] | -2.9 | 20.2 [11.0, 65.1] | 14.4 [4.2, 30.0] |
| NAM8 | name not at the price level | 11 | 5 | 25.2 [4.1, 42.5] | -22.4 | 22.4 [4.1, 42.5] | 21.7 [4.2, 31.5] | 63.9 [14.1, 297.6] | -2.9 | 63.9 [14.1, 297.6] | 20.0 [4.2, 31.5] |
| GTM_T0 | chain name = true name | 37 | 17 | 19.3 [10.4, 35.8] | 5.2 | 17.1 [8.8, 29.5] | 17.1 [8.8, 29.5] | 26.2 [14.3, 35.7] | 1.6 | 18.7 [11.3, 29.9] | 18.7 [11.3, 29.9] |
| GTM_T2 | chain name = true name | 37 | 17 | 19.4 [10.1, 25.0] | -2.0 | 13.3 [6.8, 23.4] | 13.3 [6.8, 23.4] | 21.7 [10.7, 24.7] | -2.4 | 15.9 [6.4, 22.2] | 15.9 [6.4, 22.2] |
| ORN_T0 | chain name = true name | 37 | 17 | 18.8 [9.6, 34.8] | 5.1 | 17.3 [9.6, 29.2] | 17.3 [9.6, 29.2] | 25.1 [14.7, 35.8] | 1.9 | 18.6 [11.0, 29.2] | 18.6 [11.0, 29.2] |
| ORN_T2 | chain name = true name | 37 | 17 | 19.1 [8.8, 23.8] | -3.2 | 15.1 [7.9, 22.3] | 15.1 [7.9, 22.3] | 21.7 [11.0, 25.6] | -3.2 | 14.8 [8.5, 23.2] | 14.8 [8.5, 23.2] |

Paired inside the subsets, all 46 weighed development objects, line: declared primary (no mass_suspect): P1 / P2 (function with the chain's name minus the chain) and X1 / X2 (function with the true name minus function with the chain's name; extra).

| arm | subset | pair | n | n fam | median APE A | median APE B | diff of medians [CI] | median of diffs [CI] | word |
|---|---|---|---|---|---|---|---|---|---|
| BASE | chain name = true name | P1 | 13 | 7 | 17.3 | 18.8 | -1.5 [-15.1, 0.0] | -0.9 [-14.3, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain name = true name | P2 | 12 | 7 | 17.6 | 28.2 | -10.5 [-21.0, 0.0] | -7.5 [-13.2, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain name differs | P1 | 24 | 11 | 21.5 | 21.5 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain name differs | P2 | 24 | 11 | 43.2 | 43.2 | 0.0 [0.0, 1.4] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain name differs | X1 | 24 | 11 | 18.7 | 21.5 | -2.8 [-13.7, 12.0] | 1.1 [-13.7, 10.4] | DISAGREE |
| BASE | chain name differs | X2 | 24 | 11 | 18.9 | 43.2 | -24.3 [-52.2, 2.2] | -19.9 [-45.1, -2.4] | NO RESOLVABLE DIFFERENCE |
| BASE | name not at the price level | P1 | 17 | 9 | 21.8 | 21.8 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | name not at the price level | P2 | 17 | 9 | 55.3 | 55.3 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | name not at the price level | X1 | 17 | 9 | 26.2 | 21.8 | 4.4 [-18.8, 15.9] | 4.0 [-18.8, 21.3] | NO RESOLVABLE DIFFERENCE |
| BASE | name not at the price level | X2 | 17 | 9 | 26.2 | 55.3 | -29.1 [-73.8, -17.2] | -36.3 [-74.3, -20.6] | BETTER |
| CAP | chain name = true name | P1 | 16 | 10 | 19.1 | 22.8 | -3.7 [-14.0, 1.3] | -0.8 [-12.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | chain name = true name | P2 | 15 | 10 | 19.0 | 23.1 | -4.1 [-14.8, 0.0] | -0.6 [-6.5, 0.0] | BETTER |
| CAP | chain name differs | P1 | 21 | 8 | 12.9 | 13.6 | -0.6 [-14.7, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | chain name differs | P2 | 21 | 8 | 18.0 | 18.0 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | chain name differs | X1 | 21 | 8 | 15.1 | 12.9 | 2.1 [-16.9, 9.6] | -2.6 [-11.0, 5.3] | DISAGREE |
| CAP | chain name differs | X2 | 21 | 8 | 13.8 | 18.0 | -4.2 [-43.9, 8.6] | -6.0 [-28.7, 0.6] | NO RESOLVABLE DIFFERENCE |
| CAP | name not at the price level | P1 | 12 | 6 | 23.8 | 28.8 | -5.0 [-14.8, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | name not at the price level | P2 | 12 | 6 | 46.4 | 46.4 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | name not at the price level | X1 | 12 | 6 | 22.0 | 23.8 | -1.7 [-26.4, 13.3] | -3.6 [-24.6, 15.6] | NO RESOLVABLE DIFFERENCE |
| CAP | name not at the price level | X2 | 12 | 6 | 24.3 | 46.4 | -22.1 [-150.7, 13.3] | -15.5 [-156.4, 5.9] | NO RESOLVABLE DIFFERENCE |
| SEG | chain name = true name | P1 | 15 | 9 | 16.1 | 17.9 | -1.8 [-14.3, 12.2] | -0.9 [-14.3, 1.2] | NO RESOLVABLE DIFFERENCE |
| SEG | chain name = true name | P2 | 14 | 9 | 14.9 | 25.1 | -10.3 [-18.1, 0.5] | -4.7 [-12.8, 1.2] | NO RESOLVABLE DIFFERENCE |
| SEG | chain name differs | P1 | 22 | 10 | 19.0 | 20.0 | -1.0 [-2.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain name differs | P2 | 22 | 10 | 33.5 | 33.5 | 0.0 [-2.6, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain name differs | X1 | 22 | 10 | 20.6 | 19.0 | 1.6 [-13.7, 15.7] | 0.0 [-6.8, 10.1] | NO RESOLVABLE DIFFERENCE |
| SEG | chain name differs | X2 | 22 | 10 | 20.0 | 33.5 | -13.4 [-242.5, 4.1] | -16.3 [-176.1, -1.1] | NO RESOLVABLE DIFFERENCE |
| SEG | name not at the price level | P1 | 15 | 7 | 27.6 | 27.6 | 0.0 [-2.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | name not at the price level | P2 | 15 | 7 | 82.7 | 82.7 | 0.0 [-2.6, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | name not at the price level | X1 | 15 | 7 | 27.4 | 27.6 | -0.2 [-23.6, 16.7] | 0.0 [-18.4, 24.0] | NO RESOLVABLE DIFFERENCE |
| SEG | name not at the price level | X2 | 15 | 7 | 27.4 | 82.7 | -55.3 [-371.1, 4.1] | -36.7 [-371.1, -17.3] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | chain name = true name | P1 | 16 | 9 | 12.6 | 22.8 | -10.3 [-17.0, -0.5] | -5.1 [-13.2, 0.0] | BETTER |
| FROZEN1 | chain name = true name | P2 | 15 | 9 | 13.0 | 23.1 | -10.1 [-18.4, -0.7] | -6.5 [-16.2, -0.1] | BETTER |
| FROZEN1 | chain name differs | P1 | 21 | 10 | 23.2 | 23.2 | 0.0 [-2.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | chain name differs | P2 | 21 | 10 | 53.9 | 56.5 | -2.6 [-2.6, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | chain name differs | X1 | 21 | 10 | 18.1 | 23.2 | -5.1 [-20.0, 1.9] | -4.6 [-7.6, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | chain name differs | X2 | 21 | 10 | 15.2 | 53.9 | -38.7 [-194.3, -7.0] | -30.7 [-198.9, -1.1] | BETTER |
| FROZEN1 | name not at the price level | P1 | 16 | 8 | 26.5 | 26.5 | 0.0 [-1.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | name not at the price level | P2 | 16 | 8 | 77.1 | 77.1 | 0.0 [-19.3, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | name not at the price level | X1 | 16 | 8 | 19.1 | 26.5 | -7.4 [-26.3, -0.4] | -4.6 [-27.5, 0.0] | BETTER |
| FROZEN1 | name not at the price level | X2 | 16 | 8 | 19.1 | 77.1 | -58.0 [-341.8, -16.2] | -46.3 [-338.9, -24.5] | BETTER |
| NAM8 | chain name = true name | P1 | 16 | 10 | 15.2 | 20.5 | -5.3 [-14.3, 0.0] | -0.5 [-12.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | chain name = true name | P2 | 15 | 10 | 18.1 | 22.0 | -3.9 [-14.8, 0.0] | -1.0 [-6.5, 0.0] | BETTER |
| NAM8 | chain name differs | P1 | 21 | 8 | 12.9 | 13.6 | -0.6 [-14.7, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | chain name differs | P2 | 21 | 8 | 20.2 | 20.2 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | chain name differs | X1 | 21 | 8 | 15.1 | 12.9 | 2.1 [-17.2, 10.1] | -3.2 [-11.0, 5.3] | DISAGREE |
| NAM8 | chain name differs | X2 | 21 | 8 | 14.4 | 20.2 | -5.8 [-43.9, 2.7] | -6.0 [-28.7, -1.3] | NO RESOLVABLE DIFFERENCE |
| NAM8 | name not at the price level | P1 | 11 | 5 | 22.4 | 25.2 | -2.8 [-11.1, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | name not at the price level | P2 | 11 | 5 | 63.9 | 63.9 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | name not at the price level | X1 | 11 | 5 | 21.7 | 22.4 | -0.7 [-30.1, 17.6] | -4.7 [-30.1, 20.2] | NO RESOLVABLE DIFFERENCE |
| NAM8 | name not at the price level | X2 | 11 | 5 | 20.0 | 63.9 | -43.9 [-266.1, -0.3] | -17.4 [-269.0, 5.0] | BETTER |
| GTM_T0 | chain name = true name | P1 | 37 | 17 | 17.1 | 19.3 | -2.2 [-11.6, 3.2] | 0.0 [-3.9, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | chain name = true name | P2 | 36 | 17 | 18.7 | 26.2 | -7.5 [-16.0, 1.3] | 0.0 [-12.5, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | chain name = true name | P1 | 37 | 17 | 13.3 | 19.4 | -6.1 [-8.0, 2.4] | 0.0 [-7.9, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | chain name = true name | P2 | 36 | 17 | 15.9 | 21.7 | -5.9 [-11.6, 0.6] | 0.0 [-8.7, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | chain name = true name | P1 | 37 | 17 | 17.3 | 18.8 | -1.5 [-7.2, 1.8] | 0.0 [-2.9, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | chain name = true name | P2 | 36 | 17 | 18.6 | 25.1 | -6.6 [-12.2, 0.1] | 0.0 [-10.5, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | chain name = true name | P1 | 37 | 17 | 15.1 | 19.1 | -4.1 [-8.4, 2.8] | -0.1 [-7.6, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | chain name = true name | P2 | 36 | 17 | 14.8 | 21.7 | -6.9 [-12.8, 0.6] | -0.7 [-6.7, 0.0] | NO RESOLVABLE DIFFERENCE |

## Table C4.2, after the look: errors split by whether the chain's name is exact, all 46 weighed development objects, line: all weighed objects

function = mode dsh on the arm's own volume.  `name not at the price level` is the part of the not exact items whose name has a different price (price 0).

| arm | subset | n obj | n fam | chain mass APE [95% CI] | chain mass signed | function (chain's name) mass APE [95% CI] | function (true name) mass APE [95% CI] | chain kcal APE [95% CI] | chain kcal signed | function (chain's name) kcal E0 APE [95% CI] | function (true name) kcal E0 APE [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE | chain name = true name | 18 | 10 | 21.7 [6.4, 60.7] | 2.6 | 19.0 [5.8, 53.1] | 19.0 [5.8, 53.1] | 31.0 [16.3, 57.6] | -15.4 | 18.8 [10.0, 57.6] | 18.8 [10.0, 57.6] |
| BASE | chain name differs | 28 | 14 | 22.2 [15.8, 31.7] | 5.5 | 22.2 [15.8, 31.7] | 26.7 [9.8, 38.5] | 46.7 [16.4, 82.7] | 10.1 | 46.7 [17.8, 82.7] | 20.8 [12.6, 37.3] |
| BASE | name not at the price level | 21 | 12 | 23.4 [15.9, 36.5] | 3.4 | 23.4 [15.9, 36.5] | 27.8 [9.6, 44.4] | 55.3 [43.2, 133.9] | 15.9 | 55.3 [43.2, 133.9] | 27.4 [13.8, 44.8] |
| CAP | chain name = true name | 21 | 12 | 24.6 [17.2, 55.4] | -11.9 | 20.0 [12.3, 55.4] | 20.0 [12.3, 55.4] | 24.4 [19.6, 59.0] | -17.7 | 19.5 [9.4, 59.0] | 19.5 [9.4, 59.0] |
| CAP | chain name differs | 25 | 12 | 18.7 [10.8, 33.7] | -3.1 | 13.6 [10.6, 33.7] | 19.1 [6.1, 29.9] | 21.5 [12.7, 71.7] | -1.0 | 21.5 [12.7, 71.7] | 20.0 [5.5, 31.5] |
| CAP | name not at the price level | 16 | 10 | 33.0 [12.6, 42.5] | -17.5 | 28.8 [10.7, 42.5] | 27.0 [11.5, 49.3] | 56.5 [24.5, 159.2] | -1.7 | 56.5 [24.5, 154.9] | 29.2 [13.8, 47.1] |
| SEG | chain name = true name | 19 | 12 | 18.1 [6.2, 59.7] | -0.8 | 17.3 [6.4, 61.7] | 17.3 [6.4, 61.7] | 28.2 [15.4, 50.4] | -12.9 | 15.9 [10.0, 54.5] | 15.9 [10.0, 54.5] |
| SEG | chain name differs | 27 | 14 | 21.8 [12.1, 37.6] | -1.6 | 21.8 [12.1, 37.6] | 26.2 [11.7, 38.5] | 55.0 [19.3, 322.8] | 4.2 | 52.4 [19.3, 322.8] | 21.0 [13.7, 37.7] |
| SEG | name not at the price level | 18 | 9 | 30.8 [24.7, 45.2] | 1.9 | 30.8 [24.7, 45.2] | 28.2 [12.1, 47.6] | 165.0 [31.2, 560.3] | 165.0 | 165.0 [31.2, 560.3] | 28.5 [16.3, 58.7] |
| FROZEN1 | chain name = true name | 21 | 12 | 28.4 [12.7, 37.9] | -14.0 | 14.1 [11.4, 31.4] | 14.1 [11.4, 31.4] | 24.4 [20.0, 38.1] | -22.3 | 20.3 [9.0, 27.1] | 20.3 [9.0, 27.1] |
| FROZEN1 | chain name differs | 25 | 13 | 23.2 [15.7, 35.7] | -3.2 | 23.2 [15.7, 35.7] | 19.1 [6.1, 31.5] | 71.7 [21.4, 203.1] | 2.2 | 71.7 [21.4, 203.1] | 18.1 [5.5, 31.5] |
| FROZEN1 | name not at the price level | 18 | 9 | 26.5 [21.4, 37.8] | -1.9 | 26.5 [20.4, 37.8] | 20.8 [3.2, 28.1] | 83.0 [36.2, 370.4] | 77.1 | 83.0 [36.2, 370.4] | 20.0 [5.5, 31.5] |
| NAM8 | chain name = true name | 21 | 12 | 21.0 [15.3, 55.4] | -8.5 | 18.1 [12.1, 55.4] | 18.1 [12.1, 55.4] | 22.6 [13.4, 59.0] | -12.6 | 18.6 [9.4, 59.0] | 18.6 [9.4, 59.0] |
| NAM8 | chain name differs | 25 | 12 | 18.7 [10.8, 36.2] | -3.1 | 13.6 [10.6, 36.2] | 19.1 [6.1, 35.0] | 28.2 [14.1, 71.7] | -2.9 | 28.2 [14.1, 71.7] | 20.0 [5.5, 37.8] |
| NAM8 | name not at the price level | 15 | 9 | 33.4 [12.6, 42.5] | -12.6 | 25.2 [8.8, 42.5] | 24.7 [6.1, 54.8] | 63.9 [28.2, 159.2] | -2.9 | 63.9 [28.2, 154.9] | 28.6 [14.4, 54.8] |
| GTM_T0 | chain name = true name | 46 | 19 | 25.4 [14.1, 42.5] | 5.8 | 24.1 [10.5, 36.2] | 24.1 [10.5, 36.2] | 30.6 [15.5, 38.4] | 3.7 | 20.0 [13.2, 35.0] | 20.0 [13.2, 35.0] |
| GTM_T2 | chain name = true name | 46 | 19 | 21.0 [11.7, 30.3] | 0.3 | 18.8 [11.7, 28.5] | 18.8 [11.7, 28.5] | 22.3 [16.0, 27.0] | -2.2 | 19.9 [11.3, 27.4] | 19.9 [11.3, 27.4] |
| ORN_T0 | chain name = true name | 46 | 19 | 25.4 [12.9, 40.9] | 5.6 | 24.3 [12.5, 34.0] | 24.3 [12.5, 34.0] | 26.2 [16.3, 37.7] | 2.1 | 20.5 [13.6, 33.4] | 20.5 [13.6, 33.4] |
| ORN_T2 | chain name = true name | 46 | 19 | 20.9 [13.1, 29.2] | -3.7 | 18.2 [11.9, 26.9] | 18.2 [11.9, 26.9] | 22.0 [14.4, 27.8] | -4.2 | 19.0 [11.5, 28.6] | 19.0 [11.5, 28.6] |

Paired inside the subsets, all 46 weighed development objects, line: all weighed objects: P1 / P2 (function with the chain's name minus the chain) and X1 / X2 (function with the true name minus function with the chain's name; extra).

| arm | subset | pair | n | n fam | median APE A | median APE B | diff of medians [CI] | median of diffs [CI] | word |
|---|---|---|---|---|---|---|---|---|---|
| BASE | chain name = true name | P1 | 18 | 10 | 19.0 | 21.7 | -2.7 [-15.1, 0.8] | -0.1 [-12.2, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain name = true name | P2 | 17 | 10 | 18.8 | 31.0 | -12.2 [-17.4, 0.0] | -0.1 [-12.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain name differs | P1 | 28 | 14 | 22.2 | 22.2 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain name differs | P2 | 28 | 14 | 46.7 | 46.7 | 0.0 [0.0, 0.7] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | chain name differs | X1 | 28 | 14 | 26.7 | 22.2 | 4.4 [-15.3, 15.5] | 1.1 [-10.4, 13.8] | NO RESOLVABLE DIFFERENCE |
| BASE | chain name differs | X2 | 28 | 14 | 20.8 | 46.7 | -25.9 [-53.2, -0.5] | -19.9 [-47.4, -3.2] | BETTER |
| BASE | name not at the price level | P1 | 21 | 12 | 23.4 | 23.4 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | name not at the price level | P2 | 21 | 12 | 55.3 | 55.3 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| BASE | name not at the price level | X1 | 21 | 12 | 27.8 | 23.4 | 4.4 [-18.8, 22.0] | 4.0 [-18.8, 23.9] | NO RESOLVABLE DIFFERENCE |
| BASE | name not at the price level | X2 | 21 | 12 | 27.4 | 55.3 | -27.9 [-86.2, -12.4] | -36.3 [-82.6, -19.9] | BETTER |
| CAP | chain name = true name | P1 | 21 | 12 | 20.0 | 24.6 | -4.6 [-13.2, 2.6] | -0.1 [-10.9, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | chain name = true name | P2 | 20 | 12 | 19.5 | 24.4 | -4.8 [-14.8, 0.0] | -0.2 [-6.5, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | chain name differs | P1 | 25 | 12 | 13.6 | 18.7 | -5.1 [-13.7, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | chain name differs | P2 | 25 | 12 | 21.5 | 21.5 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | chain name differs | X1 | 25 | 12 | 19.1 | 13.6 | 5.5 [-14.4, 11.7] | -2.6 [-6.8, 3.9] | DISAGREE |
| CAP | chain name differs | X2 | 25 | 12 | 20.0 | 21.5 | -1.5 [-43.9, 7.6] | -6.5 [-32.3, 0.6] | NO RESOLVABLE DIFFERENCE |
| CAP | name not at the price level | P1 | 16 | 10 | 28.8 | 33.0 | -4.1 [-10.9, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | name not at the price level | P2 | 16 | 10 | 56.5 | 56.5 | 0.0 [-2.1, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| CAP | name not at the price level | X1 | 16 | 10 | 27.0 | 28.8 | -1.8 [-17.3, 15.8] | -3.4 [-19.2, 15.6] | NO RESOLVABLE DIFFERENCE |
| CAP | name not at the price level | X2 | 16 | 10 | 29.2 | 56.5 | -27.2 [-121.0, 1.5] | -15.5 [-79.2, 5.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain name = true name | P1 | 19 | 12 | 17.3 | 18.1 | -0.8 [-15.1, 14.2] | -0.1 [-10.1, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain name = true name | P2 | 18 | 12 | 15.9 | 28.2 | -12.3 [-18.1, 8.2] | -2.3 [-12.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain name differs | P1 | 27 | 14 | 21.8 | 21.8 | 0.0 [-2.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain name differs | P2 | 27 | 14 | 52.4 | 55.0 | -2.6 [-2.6, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | chain name differs | X1 | 27 | 14 | 26.2 | 21.8 | 4.4 [-13.5, 12.0] | 0.0 [-6.2, 9.2] | NO RESOLVABLE DIFFERENCE |
| SEG | chain name differs | X2 | 27 | 14 | 21.0 | 52.4 | -31.4 [-301.8, 0.1] | -17.3 [-269.6, -4.7] | NO RESOLVABLE DIFFERENCE |
| SEG | name not at the price level | P1 | 18 | 9 | 30.8 | 30.8 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | name not at the price level | P2 | 18 | 9 | 165.0 | 165.0 | 0.0 [-2.6, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| SEG | name not at the price level | X1 | 18 | 9 | 28.2 | 30.8 | -2.5 [-18.0, 10.9] | 0.0 [-18.0, 24.0] | NO RESOLVABLE DIFFERENCE |
| SEG | name not at the price level | X2 | 18 | 9 | 28.5 | 165.0 | -136.6 [-531.8, -1.6] | -76.1 [-498.7, -17.3] | BETTER |
| FROZEN1 | chain name = true name | P1 | 21 | 12 | 14.1 | 28.4 | -14.3 [-16.5, 0.0] | -2.6 [-11.6, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | chain name = true name | P2 | 20 | 12 | 20.3 | 24.4 | -4.0 [-15.4, -0.4] | -2.6 [-12.1, 0.0] | BETTER |
| FROZEN1 | chain name differs | P1 | 25 | 13 | 23.2 | 23.2 | 0.0 [-2.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | chain name differs | P2 | 25 | 13 | 71.7 | 71.7 | 0.0 [-2.6, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | chain name differs | X1 | 25 | 13 | 19.1 | 23.2 | -4.1 [-17.2, 5.4] | -4.6 [-10.3, 2.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | chain name differs | X2 | 25 | 13 | 18.1 | 71.7 | -53.6 [-174.5, -7.8] | -30.7 [-134.3, -5.1] | BETTER |
| FROZEN1 | name not at the price level | P1 | 18 | 9 | 26.5 | 26.5 | 0.0 [-1.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | name not at the price level | P2 | 18 | 9 | 83.0 | 83.0 | 0.0 [-14.8, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | name not at the price level | X1 | 18 | 9 | 20.8 | 26.5 | -5.6 [-24.9, 3.7] | -4.6 [-27.5, 0.0] | NO RESOLVABLE DIFFERENCE |
| FROZEN1 | name not at the price level | X2 | 18 | 9 | 20.0 | 83.0 | -62.9 [-341.8, -19.9] | -69.0 [-338.9, -30.7] | BETTER |
| NAM8 | chain name = true name | P1 | 21 | 12 | 18.1 | 21.0 | -2.9 [-13.2, 0.5] | 0.0 [-10.9, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | chain name = true name | P2 | 20 | 12 | 18.6 | 22.6 | -4.0 [-15.1, 0.0] | -0.2 [-6.5, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | chain name differs | P1 | 25 | 12 | 13.6 | 18.7 | -5.1 [-14.7, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | chain name differs | P2 | 25 | 12 | 28.2 | 28.2 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | chain name differs | X1 | 25 | 12 | 19.1 | 13.6 | 5.5 [-14.5, 12.0] | -3.2 [-6.8, 3.9] | DISAGREE |
| NAM8 | chain name differs | X2 | 25 | 12 | 20.0 | 28.2 | -8.2 [-43.9, 2.0] | -6.6 [-32.3, -1.3] | NO RESOLVABLE DIFFERENCE |
| NAM8 | name not at the price level | P1 | 15 | 9 | 25.2 | 33.4 | -8.3 [-12.6, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | name not at the price level | P2 | 15 | 9 | 63.9 | 63.9 | 0.0 [-4.3, 0.0] | 0.0 [0.0, 0.0] | NO RESOLVABLE DIFFERENCE |
| NAM8 | name not at the price level | X1 | 15 | 9 | 24.7 | 25.2 | -0.5 [-21.0, 21.3] | -4.7 [-19.2, 20.2] | NO RESOLVABLE DIFFERENCE |
| NAM8 | name not at the price level | X2 | 15 | 9 | 28.6 | 63.9 | -35.3 [-123.4, -0.3] | -17.4 [-79.2, 5.0] | BETTER |
| GTM_T0 | chain name = true name | P1 | 46 | 19 | 24.1 | 25.4 | -1.3 [-12.3, 2.2] | 0.0 [-1.8, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T0 | chain name = true name | P2 | 45 | 19 | 20.0 | 30.6 | -10.6 [-14.9, 0.1] | 0.0 [-2.3, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | chain name = true name | P1 | 46 | 19 | 18.8 | 21.0 | -2.1 [-8.3, 1.6] | 0.0 [-2.7, 0.0] | NO RESOLVABLE DIFFERENCE |
| GTM_T2 | chain name = true name | P2 | 45 | 19 | 19.9 | 22.3 | -2.4 [-10.0, 1.1] | 0.0 [-4.1, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | chain name = true name | P1 | 46 | 19 | 24.3 | 25.4 | -1.1 [-9.0, 1.2] | 0.0 [-1.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T0 | chain name = true name | P2 | 45 | 19 | 20.5 | 26.2 | -5.7 [-12.2, 0.0] | 0.0 [-4.4, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | chain name = true name | P1 | 46 | 19 | 18.2 | 20.9 | -2.7 [-7.4, 1.6] | 0.0 [-4.6, 0.0] | NO RESOLVABLE DIFFERENCE |
| ORN_T2 | chain name = true name | P2 | 45 | 19 | 19.0 | 22.0 | -3.0 [-9.4, 2.5] | 0.0 [-6.0, 0.0] | NO RESOLVABLE DIFFERENCE |

## Gate of part (c)

- truth join: 51 scenes, 27 development objects, 19 held-out objects of G2, 5 open-licence objects counted only; 0 rows whose true name differs from the pool name; largest relative difference of the true volume against the pool 2.5e-12: PASS.
- tables: 27 tables built without the object; the object is absent from its own table: True; G2 objects in the frozen table: 0: PASS.
- owner's arm C1 joined for 51 of 51 scenes (not joined: 0); largest relative difference of the true volume between the arm files and the reference-arm table 1.8e-16: PASS.
- no missed item: 0 missed items in all arms: PASS.
- pricing: 414 weighed rows priced, 45 open-licence rows not priced; chain's name found a table row in 188 rows ({'DEV27': 184, 'G2': 4}); the true name found a row in 243 rows ({'DEV27': 243}); the file's vol_ape equals the recomputed one to 0.0e+00: PASS.
- re-pricing the chain's own mass by the frozen shipped call (name = pred_name, mass volume = mass_volume_ml; rows with derive_ok 1 and a table-priced nutrition row): 452 of 452 rows agree to 1e-6 relative; with the row's footprint and height also passed, 452 agree (not forced; informational).  Rows outside the gate: 7 (generic nutrition 7, LLM fallback 0, crash rows 0, derive_ok 0 0).
- the function in mode s fed with the chain's name and reported volume equals the chain's own mass on 409 of 409 carve-path rows to 1e-6 relative (not forced; informational).
