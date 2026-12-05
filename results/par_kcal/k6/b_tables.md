# Part (b), after the look: the development table of section 3 with the five restored DEV scenes

Every table of this file is AFTER THE LOOK: descriptive, computed after the held-out weights had been read by the scoring of section 5; nothing is tuned and nothing frozen is changed.  Rows: MAIN's `dev_arm_volumes.csv` (46 round-1 DEV scenes) and `dev_added_arm_volumes.csv` (the five DEV scenes restored after round 1: kiwi, mango, melons, onion, strawberry), rung B, capture T0, arms C1 (the owner's primary arm), C2 (plane closing) and R0 (the shipped gate).  Population: the weighed DEV objects that are pool meshes of split train or val (27), each priced with a table built without itself (as in stage K3); the volume is the arm's reported volume; the function is `par_kcal_price.price_modes` (modes dsh, d, s).  Mode s on R0 is the shipped rule on the shipped gate's volume.  Measures as section 0.4: APE = 100 |predicted / true - 1| in percent, signed = 100 (predicted / true - 1); intervals: 95 % percentile bootstrap over whole families (families by SPLIT_v2.json), 10000 resamples, numpy.random.default_rng(20261205), a fresh generator per cell, the draws of a cell shared by every line and both arms of a pair; a cell with fewer than 5 families is marked as not assessed.  Reading rule of amendment A3: a MASS table shows the line with all weighed objects and the declared primary line (no mass_suspect object), labelled; a KCAL table shows the declared primary line first and the all-objects line second.  kcal truth is the sheet kcal (FNDDS code times weight): every kcal figure is agreement with that table.

## Table B0, after the look: the population

| what | count |
|---|---|
| weighed DEV objects, pool meshes of split train or val | 27 |
| of them declared primary (no mass_suspect) | 24 |
| of them mass_suspect | 3 |
| objects of stage K3 (primary / with the two of suspect weight) | 20 / 22 |
| objects of the five restored scenes | 5 |
| families (all 27 / primary) | 12 / 11 |
| objects without a sheet kcal value | 1 |
| item rows (all masks, sensors) | 108 |
| item rows by masks and sensor | gt|ip: 27, gt|v3b: 27, sam|ip: 27, sam|v3b: 27 |
| item rows priced from a table row on C1 in mode dsh | 108 |

## Table B0b, after the look: the 27 objects

| object | category | family | mass_suspect | restored scene | in the 20 of stage K3 |
|---|---|---|---|---|---|
| metafood3d_Apple_apple_3 | apple | Apple | no | no | yes |
| metafood3d_Apple_apple_5 | apple | Apple | no | no | yes |
| metafood3d_Apple_apple_7 | apple | Apple | no | no | yes |
| metafood3d_Broccoli_broccoli_2 | broccoli | Broccoli | no | no | yes |
| metafood3d_Broccoli_broccoli_3 | broccoli | Broccoli | no | no | yes |
| metafood3d_Broccoli_broccoli_8 | broccoli | Broccoli | no | no | yes |
| metafood3d_Carrot_new_carrot_3 | carrot | Carrot | yes | no | suspect (K3) |
| metafood3d_Kiwi_new_kiwi_2 | kiwi | Kiwi | no | no | yes |
| metafood3d_Kiwi_new_kiwi_3 | kiwi | Kiwi | yes | yes | no |
| metafood3d_Lobster_new_lobster_2 | lobster | Lobster | no | no | yes |
| metafood3d_Mango_new_mango_3 | mango | Mango | no | yes | no |
| metafood3d_Melons_melon_12 | melons | Melons | no | no | yes |
| metafood3d_Melons_melon_5 | melons | Melons | no | no | yes |
| metafood3d_Melons_melon_9 | melons | Melons | no | yes | no |
| metafood3d_Onion_new_onion_2 | onion | Onion | no | yes | no |
| metafood3d_Onion_new_onion_4 | onion | Onion | yes | no | suspect (K3) |
| metafood3d_Strawberry_new_strawberry_1 | strawberry | Strawberry | no | yes | no |
| metafood3d_Strawberry_strawberry_1 | strawberry | Strawberry | no | no | yes |
| metafood3d_Strawberry_strawberry_2 | strawberry | Strawberry | no | no | yes |
| metafood3d_Sweet Potato_new_sweet_potato_1 | sweet potato | Sweet Potato | no | no | yes |
| metafood3d_Sweet Potato_new_sweet_potato_2 | sweet potato | Sweet Potato | no | no | yes |
| metafood3d_Tomato_slice_new_tomato_slice_1 | tomato slice | Tomato_slice | no | no | yes |
| metafood3d_Tomato_slice_new_tomato_slice_2 | tomato slice | Tomato_slice | no | no | yes |
| metafood3d_Tomato_slice_slice_1 | tomato slice | Tomato_slice | no | no | yes |
| metafood3d_Yeast_bread_yeast_bread_1 | yeast bread | Yeast_bread | no | no | yes |
| metafood3d_Yeast_bread_yeast_bread_7 | yeast bread | Yeast_bread | no | no | yes |
| metafood3d_Yeast_bread_yeast_bread_9 | yeast bread | Yeast_bread | no | no | yes |

## Table B1.1, after the look: volume and mass, masks gt (ground-truth masks, the primary source), sensor ip; both lines: all weighed objects and declared primary

| line | population | n | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|---|
| volume, C1 (owner's primary arm) | all weighed objects | 27 | 12 | 5.6 [2.4, 21.3] | 12.3 [6.3, 20.1] | 36.0 [15.6, 42.0] | 2.4 [-1.6, 21.3] |
| volume, C1 (owner's primary arm) | declared primary (no mass_suspect) | 24 | 11 | 5.6 [2.4, 17.0] | 11.0 [4.8, 19.4] | 35.1 [7.2, 38.0] | 1.9 [-1.6, 16.5] |
| volume, C2 (plane closing) | all weighed objects | 27 | 12 | 7.0 [2.4, 18.5] | 11.8 [6.7, 18.5] | 32.1 [15.1, 38.1] | 0.6 [-5.6, 18.5] |
| volume, C2 (plane closing) | declared primary (no mass_suspect) | 24 | 11 | 6.2 [2.1, 17.5] | 10.6 [4.9, 17.8] | 30.3 [9.1, 34.8] | -0.3 [-6.1, 14.7] |
| volume, R0 (shipped gate) | all weighed objects | 27 | 12 | 15.9 [10.5, 30.0] | 20.1 [12.6, 29.9] | 48.8 [18.6, 56.1] | 15.9 [10.5, 30.0] |
| volume, R0 (shipped gate) | declared primary (no mass_suspect) | 24 | 11 | 14.2 [10.1, 27.3] | 18.4 [10.9, 29.0] | 47.8 [16.6, 53.6] | 14.2 [9.4, 27.3] |
| mass: function dsh on C1 | all weighed objects | 27 | 12 | 13.5 [6.4, 24.0] | 23.1 [13.0, 38.8] | 47.9 [23.8, 135.9] | 5.4 [-6.0, 20.5] |
| mass: function dsh on C1 | declared primary (no mass_suspect) | 24 | 11 | 11.3 [5.8, 22.3] | 16.0 [9.3, 24.1] | 33.6 [14.5, 57.7] | 0.2 [-7.3, 20.5] |
| mass: function d on C1 | all weighed objects | 27 | 12 | 11.1 [5.6, 26.9] | 23.5 [12.5, 39.9] | 52.4 [26.9, 136.8] | 5.6 [-1.0, 20.1] |
| mass: function d on C1 | declared primary (no mass_suspect) | 24 | 11 | 10.1 [5.1, 21.7] | 16.1 [8.5, 25.3] | 31.9 [17.4, 69.3] | 3.6 [-5.8, 19.0] |
| mass: function s on C1 | all weighed objects | 27 | 12 | 22.7 [7.5, 38.2] | 27.8 [16.9, 43.3] | 45.4 [34.4, 136.7] | -5.9 [-18.4, 33.8] |
| mass: function s on C1 | declared primary (no mass_suspect) | 24 | 11 | 21.8 [6.0, 33.8] | 22.6 [14.3, 31.1] | 44.4 [30.3, 47.6] | -6.9 [-24.9, 20.7] |
| mass: function dsh on C2 | all weighed objects | 27 | 12 | 11.7 [7.9, 26.9] | 22.1 [13.0, 36.4] | 42.9 [23.9, 126.6] | 1.7 [-7.9, 17.6] |
| mass: function dsh on C2 | declared primary (no mass_suspect) | 24 | 11 | 11.5 [7.6, 17.6] | 15.6 [9.8, 22.6] | 33.2 [14.4, 54.2] | -3.7 [-9.4, 15.0] |
| mass: the shipped rule on the shipped gate's volume (mode s on R0) | all weighed objects | 27 | 12 | 18.7 [11.9, 44.1] | 30.9 [17.7, 50.8] | 59.6 [31.6, 167.4] | 5.2 [-12.1, 44.1] |
| mass: the shipped rule on the shipped gate's volume (mode s on R0) | declared primary (no mass_suspect) | 24 | 11 | 18.6 [8.7, 41.2] | 23.8 [13.8, 35.9] | 56.8 [25.1, 62.4] | -0.3 [-18.0, 31.4] |

## Table B2.1, after the look: kcal, masks gt (ground-truth masks, the primary source), sensor ip; the declared primary line first, all weighed objects second

| line | population | n | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|---|
| kcal E0: function dsh on C1 | declared primary (no mass_suspect) | 23 | 11 | 15.9 [10.6, 19.7] | 16.9 [11.5, 23.9] | 31.7 [19.6, 57.7] | 0.2 [-16.9, 13.3] |
| kcal E0: function dsh on C1 | all weighed objects | 26 | 12 | 16.3 [10.6, 19.9] | 24.0 [14.5, 40.0] | 49.5 [20.6, 143.0] | 1.6 [-15.3, 15.0] |
| kcal E0: function d on C1 | declared primary (no mass_suspect) | 23 | 11 | 13.5 [8.6, 20.1] | 16.4 [10.6, 25.0] | 29.7 [18.1, 69.3] | 2.2 [-8.3, 12.8] |
| kcal E0: function d on C1 | all weighed objects | 26 | 12 | 13.6 [8.6, 20.2] | 23.9 [13.6, 40.8] | 55.2 [19.8, 142.7] | 4.6 [-7.5, 13.7] |
| kcal E0: function s on C1 | declared primary (no mass_suspect) | 23 | 11 | 21.7 [19.8, 36.3] | 25.4 [19.2, 31.1] | 42.2 [31.5, 44.7] | -19.8 [-29.7, 17.2] |
| kcal E0: function s on C1 | all weighed objects | 26 | 12 | 22.9 [19.8, 36.5] | 30.3 [20.7, 45.1] | 42.4 [36.8, 147.5] | -11.6 [-24.0, 19.5] |
| kcal E0: function dsh on C2 | declared primary (no mass_suspect) | 23 | 11 | 14.4 [8.1, 21.3] | 16.4 [11.2, 23.1] | 33.6 [21.4, 54.2] | -3.0 [-18.9, 8.3] |
| kcal E0: function dsh on C2 | all weighed objects | 26 | 12 | 15.1 [8.1, 21.5] | 22.8 [14.0, 37.5] | 44.7 [21.9, 133.2] | -2.0 [-17.1, 9.8] |
| kcal E0: the shipped rule on the shipped gate's volume (mode s on R0) | declared primary (no mass_suspect) | 23 | 11 | 25.6 [15.0, 34.3] | 25.9 [18.4, 33.6] | 41.0 [34.3, 62.4] | -11.8 [-22.9, 34.0] |
| kcal E0: the shipped rule on the shipped gate's volume (mode s on R0) | all weighed objects | 26 | 12 | 28.1 [15.0, 35.7] | 32.9 [21.4, 51.9] | 52.6 [36.8, 180.5] | 0.2 [-20.7, 34.0] |
| kcal E1: function dsh on C1 | declared primary (no mass_suspect) | 23 | 11 | 13.5 [6.7, 32.0] | 20.0 [11.7, 29.9] | 44.2 [23.1, 57.7] | 5.4 [-7.3, 32.0] |
| kcal E1: function dsh on C1 | all weighed objects | 26 | 12 | 13.8 [9.1, 33.9] | 26.9 [16.0, 43.4] | 55.4 [32.7, 143.0] | 7.9 [-6.0, 32.9] |
| kcal E1: function d on C1 | declared primary (no mass_suspect) | 23 | 11 | 14.4 [5.8, 30.5] | 20.1 [11.2, 30.9] | 42.8 [24.4, 69.3] | 9.0 [0.2, 30.4] |
| kcal E1: function d on C1 | all weighed objects | 26 | 12 | 16.7 [6.0, 32.4] | 27.4 [15.6, 44.7] | 60.7 [30.7, 142.7] | 10.9 [1.2, 31.4] |
| kcal E1: function s on C1 | declared primary (no mass_suspect) | 23 | 11 | 30.2 [12.6, 42.4] | 27.7 [18.5, 36.4] | 47.6 [36.1, 55.7] | -9.9 [-25.0, 42.4] |
| kcal E1: function s on C1 | all weighed objects | 26 | 12 | 30.2 [12.3, 42.4] | 32.5 [21.5, 48.5] | 49.0 [41.8, 148.5] | -5.9 [-20.3, 42.4] |
| kcal E1: function dsh on C2 | declared primary (no mass_suspect) | 23 | 11 | 13.7 [8.4, 30.7] | 18.9 [11.7, 27.4] | 37.9 [21.6, 54.2] | 1.7 [-9.4, 27.7] |
| kcal E1: function dsh on C2 | all weighed objects | 26 | 12 | 13.9 [8.9, 32.6] | 25.2 [15.3, 40.3] | 51.2 [30.9, 133.2] | 5.9 [-7.8, 29.3] |
| kcal E1: the shipped rule on the shipped gate's volume (mode s on R0) | declared primary (no mass_suspect) | 23 | 11 | 24.0 [11.9, 52.3] | 28.7 [15.9, 43.3] | 62.1 [33.6, 71.8] | -0.6 [-17.3, 52.3] |
| kcal E1: the shipped rule on the shipped gate's volume (mode s on R0) | all weighed objects | 26 | 12 | 24.6 [13.9, 52.9] | 35.6 [20.6, 56.7] | 66.9 [44.5, 181.4] | 1.4 [-12.4, 52.9] |

## Table B1.2, after the look: volume and mass, masks gt (ground-truth masks, the primary source), sensor v3b; both lines: all weighed objects and declared primary

| line | population | n | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|---|
| volume, C1 (owner's primary arm) | all weighed objects | 27 | 12 | 5.9 [2.8, 9.9] | 10.5 [5.9, 16.7] | 33.1 [9.1, 42.0] | -0.7 [-3.7, 6.4] |
| volume, C1 (owner's primary arm) | declared primary (no mass_suspect) | 24 | 11 | 5.5 [2.3, 9.9] | 9.7 [4.8, 16.4] | 28.1 [8.2, 42.1] | 0.1 [-3.7, 7.1] |
| volume, C2 (plane closing) | all weighed objects | 27 | 12 | 6.6 [3.7, 11.1] | 10.5 [6.1, 16.2] | 31.1 [11.0, 38.8] | -3.0 [-4.7, 6.6] |
| volume, C2 (plane closing) | declared primary (no mass_suspect) | 24 | 11 | 5.6 [3.0, 11.1] | 9.7 [5.1, 15.8] | 27.6 [8.4, 39.3] | -2.5 [-4.7, 6.6] |
| volume, R0 (shipped gate) | all weighed objects | 27 | 12 | 10.4 [8.4, 15.7] | 15.7 [10.6, 23.2] | 39.4 [16.7, 60.4] | 9.4 [4.8, 15.7] |
| volume, R0 (shipped gate) | declared primary (no mass_suspect) | 24 | 11 | 10.5 [8.7, 16.2] | 15.4 [10.4, 23.4] | 29.7 [16.4, 62.7] | 9.8 [6.0, 15.7] |
| mass: function dsh on C1 | all weighed objects | 27 | 12 | 14.4 [8.0, 21.7] | 21.5 [12.9, 34.8] | 54.5 [21.0, 113.1] | 0.7 [-10.7, 11.5] |
| mass: function dsh on C1 | declared primary (no mass_suspect) | 24 | 11 | 13.2 [6.5, 21.7] | 15.7 [9.7, 23.6] | 26.5 [19.2, 63.5] | 0.0 [-14.6, 9.3] |
| mass: function d on C1 | all weighed objects | 27 | 12 | 10.8 [7.5, 19.6] | 21.1 [12.0, 35.3] | 59.2 [19.2, 114.1] | 1.9 [-5.9, 13.0] |
| mass: function d on C1 | declared primary (no mass_suspect) | 24 | 11 | 9.7 [5.7, 19.6] | 14.8 [8.4, 24.2] | 25.9 [16.7, 75.5] | 1.6 [-5.9, 8.7] |
| mass: function s on C1 | all weighed objects | 27 | 12 | 25.0 [11.2, 35.2] | 26.6 [17.1, 39.6] | 43.1 [36.0, 115.4] | -7.2 [-24.0, 18.4] |
| mass: function s on C1 | declared primary (no mass_suspect) | 24 | 11 | 24.0 [7.2, 35.2] | 22.6 [14.7, 30.6] | 40.1 [35.7, 49.7] | -7.7 [-29.7, 14.8] |
| mass: function dsh on C2 | all weighed objects | 27 | 12 | 13.7 [8.3, 19.5] | 20.6 [12.7, 33.0] | 49.2 [20.1, 105.9] | -2.2 [-12.2, 9.2] |
| mass: function dsh on C2 | declared primary (no mass_suspect) | 24 | 11 | 12.5 [5.6, 17.8] | 15.2 [9.7, 22.3] | 26.2 [19.5, 60.3] | -2.7 [-13.7, 8.4] |
| mass: the shipped rule on the shipped gate's volume (mode s on R0) | all weighed objects | 27 | 12 | 23.5 [10.2, 36.5] | 29.4 [19.0, 45.3] | 49.5 [40.3, 140.7] | 3.7 [-22.8, 20.3] |
| mass: the shipped rule on the shipped gate's volume (mode s on R0) | declared primary (no mass_suspect) | 24 | 11 | 22.6 [10.2, 31.2] | 24.3 [16.6, 33.3] | 41.9 [36.4, 72.1] | 2.7 [-23.8, 20.3] |

## Table B2.2, after the look: kcal, masks gt (ground-truth masks, the primary source), sensor v3b; the declared primary line first, all weighed objects second

| line | population | n | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|---|
| kcal E0: function dsh on C1 | declared primary (no mass_suspect) | 23 | 11 | 15.4 [8.3, 22.3] | 17.9 [11.9, 26.1] | 29.9 [23.5, 63.5] | -5.0 [-19.1, 8.3] |
| kcal E0: function dsh on C1 | all weighed objects | 26 | 12 | 15.8 [10.4, 22.7] | 23.9 [15.2, 37.5] | 56.0 [26.1, 118.5] | -3.7 [-15.4, 12.8] |
| kcal E0: function d on C1 | declared primary (no mass_suspect) | 23 | 11 | 14.8 [8.8, 19.6] | 17.3 [11.3, 26.4] | 27.4 [18.4, 75.5] | -2.1 [-14.1, 10.1] |
| kcal E0: function d on C1 | all weighed objects | 26 | 12 | 14.9 [9.1, 19.6] | 23.7 [14.9, 37.9] | 61.9 [23.0, 118.3] | -1.8 [-14.1, 13.2] |
| kcal E0: function s on C1 | declared primary (no mass_suspect) | 23 | 11 | 23.8 [14.7, 40.1] | 25.7 [18.5, 33.6] | 43.7 [32.2, 49.7] | -14.0 [-35.4, 10.7] |
| kcal E0: function s on C1 | all weighed objects | 26 | 12 | 24.4 [15.5, 40.1] | 29.6 [20.5, 42.5] | 45.7 [37.6, 123.6] | -13.5 [-30.7, 15.7] |
| kcal E0: function dsh on C2 | declared primary (no mass_suspect) | 23 | 11 | 16.6 [8.0, 24.0] | 17.5 [11.9, 24.9] | 29.6 [21.7, 60.3] | -5.5 [-19.4, 6.4] |
| kcal E0: function dsh on C2 | all weighed objects | 26 | 12 | 17.1 [9.8, 24.4] | 23.0 [15.0, 35.7] | 51.0 [26.8, 111.0] | -5.5 [-17.5, 9.8] |
| kcal E0: the shipped rule on the shipped gate's volume (mode s on R0) | declared primary (no mass_suspect) | 23 | 11 | 23.9 [8.7, 38.0] | 25.6 [16.6, 35.8] | 46.1 [39.8, 72.1] | -6.0 [-30.4, 11.4] |
| kcal E0: the shipped rule on the shipped gate's volume (mode s on R0) | all weighed objects | 26 | 12 | 27.1 [11.0, 39.8] | 30.9 [19.4, 47.3] | 51.6 [43.4, 149.2] | -3.8 [-25.1, 21.3] |
| kcal E1: function dsh on C1 | declared primary (no mass_suspect) | 23 | 11 | 15.3 [6.5, 24.3] | 19.8 [11.8, 30.6] | 49.0 [20.4, 63.5] | 1.7 [-14.6, 14.8] |
| kcal E1: function dsh on C1 | all weighed objects | 26 | 12 | 15.4 [10.3, 30.2] | 25.4 [15.5, 40.1] | 60.9 [26.6, 118.5] | 2.1 [-10.7, 26.6] |
| kcal E1: function d on C1 | declared primary (no mass_suspect) | 23 | 11 | 13.0 [4.9, 22.4] | 19.0 [10.4, 30.9] | 48.1 [18.5, 75.5] | 3.4 [-5.9, 19.1] |
| kcal E1: function d on C1 | all weighed objects | 26 | 12 | 13.6 [6.9, 28.1] | 25.0 [14.6, 40.6] | 66.4 [25.1, 118.3] | 3.6 [-5.9, 25.1] |
| kcal E1: function s on C1 | declared primary (no mass_suspect) | 23 | 11 | 27.0 [13.5, 39.2] | 27.8 [18.7, 37.0] | 49.3 [38.3, 61.0] | -9.2 [-29.9, 27.0] |
| kcal E1: function s on C1 | all weighed objects | 26 | 12 | 29.6 [13.5, 38.5] | 31.3 [21.1, 44.7] | 52.0 [38.8, 124.8] | -7.7 [-24.0, 32.3] |
| kcal E1: function dsh on C2 | declared primary (no mass_suspect) | 23 | 11 | 14.2 [7.6, 25.0] | 18.8 [11.6, 28.3] | 43.0 [19.9, 60.3] | -1.7 [-13.7, 14.2] |
| kcal E1: function dsh on C2 | all weighed objects | 26 | 12 | 15.6 [8.3, 30.2] | 24.0 [15.0, 37.7] | 56.5 [26.0, 111.0] | -1.3 [-12.2, 25.3] |
| kcal E1: the shipped rule on the shipped gate's volume (mode s on R0) | declared primary (no mass_suspect) | 23 | 11 | 24.0 [11.8, 41.4] | 29.6 [19.1, 43.4] | 69.0 [41.1, 78.8] | 0.7 [-23.8, 27.8] |
| kcal E1: the shipped rule on the shipped gate's volume (mode s on R0) | all weighed objects | 26 | 12 | 25.9 [11.8, 43.4] | 34.3 [21.8, 51.9] | 73.1 [42.1, 149.9] | 1.9 [-21.6, 35.0] |

## Table B1.3, after the look: volume and mass, masks sam (the chain's SAM masks, the second source), sensor ip; both lines: all weighed objects and declared primary

| line | population | n | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|---|
| volume, C1 (owner's primary arm) | all weighed objects | 27 | 12 | 6.5 [2.7, 28.4] | 13.3 [7.0, 21.0] | 35.0 [15.9, 40.7] | 1.1 [-2.8, 21.4] |
| volume, C1 (owner's primary arm) | declared primary (no mass_suspect) | 24 | 11 | 6.2 [2.1, 28.4] | 12.1 [5.8, 20.7] | 34.6 [12.8, 36.6] | 1.0 [-6.5, 15.9] |
| volume, C2 (plane closing) | all weighed objects | 27 | 12 | 8.0 [2.4, 25.4] | 13.0 [7.4, 19.8] | 33.0 [16.3, 36.9] | -1.2 [-6.9, 18.5] |
| volume, C2 (plane closing) | declared primary (no mass_suspect) | 24 | 11 | 7.6 [2.3, 25.4] | 12.0 [6.1, 19.6] | 32.3 [14.1, 33.6] | -1.7 [-8.0, 14.1] |
| volume, R0 (shipped gate) | all weighed objects | 27 | 12 | 15.3 [10.6, 30.9] | 20.6 [13.1, 30.1] | 47.8 [26.9, 55.7] | 13.8 [9.1, 30.9] |
| volume, R0 (shipped gate) | declared primary (no mass_suspect) | 24 | 11 | 14.5 [9.1, 30.6] | 19.1 [11.5, 29.3] | 45.5 [20.8, 52.7] | 12.5 [6.7, 30.6] |
| mass: function dsh on C1 | all weighed objects | 27 | 12 | 14.3 [7.0, 28.8] | 23.8 [13.9, 38.8] | 46.4 [31.2, 133.7] | -0.2 [-6.5, 20.6] |
| mass: function dsh on C1 | declared primary (no mass_suspect) | 24 | 11 | 14.1 [6.7, 26.0] | 16.9 [10.3, 25.0] | 32.5 [16.2, 55.5] | -2.7 [-6.7, 19.8] |
| mass: function d on C1 | all weighed objects | 27 | 12 | 14.7 [6.7, 27.2] | 24.3 [13.7, 40.1] | 50.8 [30.0, 134.6] | 4.8 [-6.6, 20.2] |
| mass: function d on C1 | declared primary (no mass_suspect) | 24 | 11 | 12.7 [4.8, 24.3] | 17.1 [10.0, 26.1] | 31.1 [21.4, 66.9] | 2.5 [-6.6, 19.1] |
| mass: function s on C1 | all weighed objects | 27 | 12 | 27.0 [9.7, 38.7] | 28.7 [18.3, 43.6] | 45.0 [34.6, 134.4] | -7.1 [-23.7, 33.8] |
| mass: function s on C1 | declared primary (no mass_suspect) | 24 | 11 | 25.4 [7.1, 33.8] | 23.8 [15.9, 32.1] | 43.7 [30.9, 46.4] | -10.8 [-27.0, 20.0] |
| mass: function dsh on C2 | all weighed objects | 27 | 12 | 12.3 [10.1, 28.5] | 23.1 [14.4, 36.9] | 41.9 [29.4, 124.2] | -4.6 [-10.1, 17.7] |
| mass: function dsh on C2 | declared primary (no mass_suspect) | 24 | 11 | 12.1 [9.0, 27.6] | 17.0 [11.4, 24.0] | 33.1 [17.1, 53.3] | -6.0 [-10.1, 12.3] |
| mass: the shipped rule on the shipped gate's volume (mode s on R0) | all weighed objects | 27 | 12 | 18.3 [11.0, 43.8] | 30.6 [17.6, 50.1] | 58.6 [32.0, 165.6] | -0.8 [-11.0, 43.8] |
| mass: the shipped rule on the shipped gate's volume (mode s on R0) | declared primary (no mass_suspect) | 24 | 11 | 18.0 [7.8, 40.9] | 23.4 [13.9, 35.3] | 54.4 [28.7, 61.5] | -1.9 [-14.0, 30.9] |

## Table B2.3, after the look: kcal, masks sam (the chain's SAM masks, the second source), sensor ip; the declared primary line first, all weighed objects second

| line | population | n | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|---|
| kcal E0: function dsh on C1 | declared primary (no mass_suspect) | 23 | 11 | 15.7 [12.9, 20.7] | 18.2 [13.1, 25.3] | 33.9 [20.6, 55.5] | -1.6 [-17.0, 12.9] |
| kcal E0: function dsh on C1 | all weighed objects | 26 | 12 | 15.8 [13.6, 23.5] | 25.0 [16.1, 40.4] | 47.9 [24.8, 140.7] | 0.7 [-15.1, 13.8] |
| kcal E0: function d on C1 | declared primary (no mass_suspect) | 23 | 11 | 13.6 [8.4, 20.7] | 17.4 [11.6, 26.3] | 33.4 [18.4, 66.9] | 0.5 [-12.8, 12.5] |
| kcal E0: function d on C1 | all weighed objects | 26 | 12 | 13.9 [8.8, 22.8] | 24.6 [14.7, 41.0] | 53.5 [22.8, 140.4] | 4.7 [-7.4, 13.4] |
| kcal E0: function s on C1 | declared primary (no mass_suspect) | 23 | 11 | 24.4 [20.5, 35.6] | 26.9 [21.5, 32.2] | 41.3 [35.1, 44.4] | -20.7 [-33.3, 16.8] |
| kcal E0: function s on C1 | all weighed objects | 26 | 12 | 25.5 [20.6, 36.2] | 31.4 [23.0, 45.5] | 42.3 [37.0, 145.2] | -17.4 [-28.8, 18.5] |
| kcal E0: function dsh on C2 | declared primary (no mass_suspect) | 23 | 11 | 15.2 [8.2, 22.4] | 17.9 [12.8, 24.9] | 34.1 [22.2, 53.3] | -4.9 [-21.6, 7.9] |
| kcal E0: function dsh on C2 | all weighed objects | 26 | 12 | 16.5 [11.2, 23.8] | 24.0 [15.6, 38.3] | 44.3 [25.4, 130.7] | -2.8 [-18.3, 9.6] |
| kcal E0: the shipped rule on the shipped gate's volume (mode s on R0) | declared primary (no mass_suspect) | 23 | 11 | 25.3 [16.3, 34.7] | 26.0 [19.3, 33.2] | 40.6 [33.6, 61.5] | -14.0 [-20.7, 31.8] |
| kcal E0: the shipped rule on the shipped gate's volume (mode s on R0) | all weighed objects | 26 | 12 | 28.2 [17.7, 35.8] | 32.9 [22.1, 51.5] | 49.6 [36.5, 178.7] | -7.1 [-17.7, 31.8] |
| kcal E1: function dsh on C1 | declared primary (no mass_suspect) | 23 | 11 | 13.9 [8.0, 31.8] | 20.8 [12.9, 30.6] | 43.6 [31.2, 55.5] | -0.8 [-7.0, 31.6] |
| kcal E1: function dsh on C1 | all weighed objects | 26 | 12 | 14.1 [9.2, 32.7] | 27.5 [17.0, 43.6] | 53.3 [32.0, 140.7] | 7.8 [-6.7, 32.1] |
| kcal E1: function d on C1 | declared primary (no mass_suspect) | 23 | 11 | 17.8 [7.0, 31.0] | 21.0 [12.6, 31.6] | 42.2 [30.0, 66.9] | 7.0 [-6.7, 30.1] |
| kcal E1: function d on C1 | all weighed objects | 26 | 12 | 18.4 [7.0, 31.1] | 28.0 [16.8, 44.7] | 58.5 [31.0, 140.4] | 10.7 [1.2, 30.8] |
| kcal E1: function s on C1 | declared primary (no mass_suspect) | 23 | 11 | 30.5 [15.9, 41.5] | 28.9 [20.4, 37.2] | 46.4 [35.7, 53.7] | -11.9 [-27.0, 40.4] |
| kcal E1: function s on C1 | all weighed objects | 26 | 12 | 30.7 [15.9, 42.3] | 33.4 [23.1, 48.6] | 48.0 [40.4, 146.1] | -9.3 [-24.7, 40.4] |
| kcal E1: function dsh on C2 | declared primary (no mass_suspect) | 23 | 11 | 14.5 [9.0, 33.1] | 20.3 [13.6, 28.6] | 37.3 [29.3, 53.3] | -4.2 [-10.1, 27.6] |
| kcal E1: function dsh on C2 | all weighed objects | 26 | 12 | 14.6 [10.1, 33.3] | 26.3 [16.9, 40.8] | 49.9 [33.1, 130.7] | 4.8 [-10.1, 28.5] |
| kcal E1: the shipped rule on the shipped gate's volume (mode s on R0) | declared primary (no mass_suspect) | 23 | 11 | 24.5 [11.0, 46.4] | 28.3 [16.1, 42.5] | 61.1 [34.1, 70.9] | -1.8 [-14.0, 46.4] |
| kcal E1: the shipped rule on the shipped gate's volume (mode s on R0) | all weighed objects | 26 | 12 | 26.6 [14.0, 52.8] | 35.1 [20.5, 56.0] | 65.0 [43.3, 179.6] | -1.2 [-11.0, 52.8] |

## Table B1.4, after the look: volume and mass, masks sam (the chain's SAM masks, the second source), sensor v3b; both lines: all weighed objects and declared primary

| line | population | n | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|---|
| volume, C1 (owner's primary arm) | all weighed objects | 27 | 12 | 5.6 [2.5, 10.8] | 11.1 [6.4, 17.4] | 33.9 [9.2, 41.1] | -0.1 [-2.1, 6.6] |
| volume, C1 (owner's primary arm) | declared primary (no mass_suspect) | 24 | 11 | 5.4 [2.3, 10.8] | 10.4 [5.2, 17.7] | 31.5 [8.4, 41.5] | 0.3 [-2.3, 8.2] |
| volume, C2 (plane closing) | all weighed objects | 27 | 12 | 6.3 [3.4, 13.0] | 11.3 [6.8, 17.3] | 32.4 [13.0, 37.5] | -3.2 [-3.8, 6.9] |
| volume, C2 (plane closing) | declared primary (no mass_suspect) | 24 | 11 | 5.9 [3.4, 12.2] | 10.7 [5.8, 17.5] | 31.8 [10.6, 37.8] | -2.8 [-4.5, 7.1] |
| volume, R0 (shipped gate) | all weighed objects | 27 | 12 | 10.3 [8.3, 17.1] | 15.9 [11.0, 23.0] | 36.7 [18.5, 60.1] | 8.5 [4.9, 13.3] |
| volume, R0 (shipped gate) | declared primary (no mass_suspect) | 24 | 11 | 10.4 [8.5, 18.5] | 15.6 [10.8, 23.4] | 31.0 [17.7, 62.8] | 8.9 [6.6, 13.9] |
| mass: function dsh on C1 | all weighed objects | 27 | 12 | 14.3 [6.9, 20.6] | 21.8 [13.0, 35.3] | 53.3 [24.8, 114.1] | 0.5 [-8.7, 11.4] |
| mass: function dsh on C1 | declared primary (no mass_suspect) | 24 | 11 | 12.9 [6.4, 20.3] | 15.9 [10.2, 24.1] | 30.3 [18.2, 60.6] | -1.0 [-7.5, 8.1] |
| mass: function d on C1 | all weighed objects | 27 | 12 | 13.9 [5.6, 21.7] | 21.3 [12.0, 35.7] | 57.8 [23.8, 115.1] | 1.8 [-5.6, 13.9] |
| mass: function d on C1 | declared primary (no mass_suspect) | 24 | 11 | 10.5 [4.2, 18.6] | 15.0 [8.5, 24.6] | 29.5 [17.4, 72.4] | 1.8 [-2.6, 6.8] |
| mass: function s on C1 | all weighed objects | 27 | 12 | 26.1 [9.6, 34.3] | 27.2 [17.8, 40.1] | 42.4 [34.9, 116.5] | -9.3 [-26.1, 19.4] |
| mass: function s on C1 | declared primary (no mass_suspect) | 24 | 11 | 24.6 [7.8, 34.3] | 23.2 [15.6, 30.9] | 40.0 [34.8, 49.6] | -11.2 [-29.0, 13.6] |
| mass: function dsh on C2 | all weighed objects | 27 | 12 | 13.3 [9.1, 20.8] | 21.2 [13.0, 33.7] | 48.4 [24.6, 106.7] | -2.5 [-11.8, 9.4] |
| mass: function dsh on C2 | declared primary (no mass_suspect) | 24 | 11 | 12.6 [8.0, 18.7] | 15.7 [10.3, 23.3] | 30.7 [18.6, 58.5] | -2.8 [-11.8, 9.4] |
| mass: the shipped rule on the shipped gate's volume (mode s on R0) | all weighed objects | 27 | 12 | 21.0 [10.2, 30.9] | 28.8 [19.0, 44.6] | 47.2 [36.9, 142.3] | 1.8 [-18.2, 18.1] |
| mass: the shipped rule on the shipped gate's volume (mode s on R0) | declared primary (no mass_suspect) | 24 | 11 | 19.9 [10.2, 30.7] | 23.6 [16.7, 32.1] | 40.7 [33.6, 72.2] | -0.7 [-23.9, 18.1] |

## Table B2.4, after the look: kcal, masks sam (the chain's SAM masks, the second source), sensor v3b; the declared primary line first, all weighed objects second

| line | population | n | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|---|
| kcal E0: function dsh on C1 | declared primary (no mass_suspect) | 23 | 11 | 14.4 [9.2, 21.7] | 18.2 [12.4, 26.5] | 34.1 [22.4, 60.6] | -6.4 [-15.4, 7.7] |
| kcal E0: function dsh on C1 | all weighed objects | 26 | 12 | 15.1 [11.3, 21.7] | 24.2 [15.5, 37.8] | 54.5 [27.4, 119.7] | -6.1 [-15.1, 12.8] |
| kcal E0: function d on C1 | declared primary (no mass_suspect) | 23 | 11 | 14.1 [7.9, 18.5] | 17.4 [11.2, 26.7] | 33.6 [17.8, 72.4] | -6.9 [-14.1, 9.3] |
| kcal E0: function d on C1 | all weighed objects | 26 | 12 | 14.5 [8.4, 18.6] | 23.7 [14.8, 38.2] | 60.3 [23.6, 119.5] | -3.8 [-14.1, 13.6] |
| kcal E0: function s on C1 | declared primary (no mass_suspect) | 23 | 11 | 22.7 [14.2, 35.7] | 26.4 [19.7, 33.9] | 43.3 [35.7, 49.6] | -14.2 [-35.1, 11.6] |
| kcal E0: function s on C1 | all weighed objects | 26 | 12 | 24.4 [17.5, 35.7] | 30.3 [21.7, 43.0] | 44.4 [37.4, 124.9] | -14.2 [-32.8, 16.2] |
| kcal E0: function dsh on C2 | declared primary (no mass_suspect) | 23 | 11 | 14.9 [8.7, 22.9] | 18.0 [12.5, 25.7] | 34.5 [23.7, 58.5] | -10.3 [-19.3, 5.5] |
| kcal E0: function dsh on C2 | all weighed objects | 26 | 12 | 16.4 [10.3, 22.9] | 23.6 [15.4, 36.4] | 50.1 [26.6, 112.1] | -7.4 [-17.9, 8.7] |
| kcal E0: the shipped rule on the shipped gate's volume (mode s on R0) | declared primary (no mass_suspect) | 23 | 11 | 25.2 [10.2, 34.1] | 25.1 [16.7, 35.0] | 43.8 [36.6, 72.2] | -7.0 [-30.9, 10.2] |
| kcal E0: the shipped rule on the shipped gate's volume (mode s on R0) | all weighed objects | 26 | 12 | 28.0 [12.0, 34.3] | 30.4 [19.4, 46.8] | 47.8 [42.0, 151.0] | -6.5 [-25.2, 17.5] |
| kcal E1: function dsh on C1 | declared primary (no mass_suspect) | 23 | 11 | 14.3 [8.5, 31.3] | 19.9 [12.1, 30.8] | 50.3 [23.1, 60.6] | 0.5 [-7.5, 15.4] |
| kcal E1: function dsh on C1 | all weighed objects | 26 | 12 | 14.8 [10.6, 31.7] | 25.5 [15.7, 40.5] | 56.2 [30.8, 119.7] | 0.6 [-9.0, 25.3] |
| kcal E1: function d on C1 | declared primary (no mass_suspect) | 23 | 11 | 13.9 [5.6, 29.8] | 19.1 [10.7, 31.1] | 48.9 [21.6, 72.4] | 1.9 [0.5, 18.3] |
| kcal E1: function d on C1 | all weighed objects | 26 | 12 | 14.5 [6.8, 31.6] | 25.1 [14.8, 40.6] | 61.6 [28.7, 119.5] | 2.2 [-2.6, 23.8] |
| kcal E1: function s on C1 | declared primary (no mass_suspect) | 23 | 11 | 29.0 [20.0, 37.1] | 28.4 [20.1, 37.2] | 48.7 [35.8, 56.0] | -14.1 [-29.0, 28.1] |
| kcal E1: function s on C1 | all weighed objects | 26 | 12 | 30.5 [20.7, 37.1] | 31.9 [22.2, 45.1] | 52.0 [36.6, 125.6] | -10.8 [-27.6, 31.9] |
| kcal E1: function dsh on C2 | declared primary (no mass_suspect) | 23 | 11 | 14.3 [8.0, 30.8] | 19.5 [12.6, 29.1] | 44.4 [23.6, 58.5] | -2.5 [-11.8, 15.9] |
| kcal E1: function dsh on C2 | all weighed objects | 26 | 12 | 15.1 [9.9, 32.3] | 24.7 [15.6, 38.3] | 52.6 [30.8, 112.1] | -2.2 [-12.0, 24.7] |
| kcal E1: the shipped rule on the shipped gate's volume (mode s on R0) | declared primary (no mass_suspect) | 23 | 11 | 26.4 [15.7, 38.4] | 28.7 [18.7, 41.9] | 66.9 [36.9, 75.1] | -0.8 [-23.9, 26.4] |
| kcal E1: the shipped rule on the shipped gate's volume (mode s on R0) | all weighed objects | 26 | 12 | 27.2 [16.2, 42.5] | 33.5 [21.6, 51.0] | 71.6 [40.2, 151.3] | -0.5 [-18.2, 33.3] |

## Table B3.1, after the look: paired, masks gt (ground-truth masks, the primary source); negative = the first has the lower error

M1 / M2: the function in mode dsh on C1 minus mode s on R0 (the shipped rule on the shipped gate's volume), mass / kcal E0.  Extras, not in the brief: X1 / X2 = mode s on C1 minus mode s on R0 (the volume arm alone); X3 / X4 = mode dsh minus mode s on C1 (the measured rows alone).  Words as in stage K1.  Mass pairs: all weighed objects first, then declared primary; kcal pairs: declared primary first.

| sensor | pair | quantity | population | n | n fam | median APE A | median APE B | diff of medians [CI] | median of diffs [CI] | word |
|---|---|---|---|---|---|---|---|---|---|---|
| ip | M1 | mass | all weighed objects | 27 | 12 | 13.5 | 18.7 | -5.2 [-20.3, 1.8] | -8.5 [-16.7, -0.7] | NO RESOLVABLE DIFFERENCE |
| ip | M1 | mass | declared primary (no mass_suspect) | 24 | 11 | 11.3 | 18.6 | -7.2 [-18.9, 2.3] | -8.7 [-16.7, 0.0] | NO RESOLVABLE DIFFERENCE |
| ip | M2 | kcal E0 | declared primary (no mass_suspect) | 23 | 11 | 15.9 | 25.6 | -9.8 [-19.0, 2.5] | -10.0 [-17.5, -2.6] | NO RESOLVABLE DIFFERENCE |
| ip | M2 | kcal E0 | all weighed objects | 26 | 12 | 16.3 | 28.1 | -11.8 [-19.6, 2.0] | -9.6 [-17.5, -4.1] | NO RESOLVABLE DIFFERENCE |
| ip | X1 | mass | all weighed objects | 27 | 12 | 22.7 | 18.7 | 4.0 [-10.3, 10.2] | -0.8 [-10.7, 4.9] | DISAGREE |
| ip | X1 | mass | declared primary (no mass_suspect) | 24 | 11 | 21.8 | 18.6 | 3.2 [-10.7, 10.4] | 2.6 [-10.7, 5.0] | NO RESOLVABLE DIFFERENCE |
| ip | X2 | kcal E0 | declared primary (no mass_suspect) | 23 | 11 | 21.7 | 25.6 | -4.0 [-12.8, 7.4] | 3.8 [-9.8, 4.8] | DISAGREE |
| ip | X2 | kcal E0 | all weighed objects | 26 | 12 | 22.9 | 28.1 | -5.2 [-12.8, 7.9] | 3.3 [-9.9, 4.5] | DISAGREE |
| ip | X3 | mass | all weighed objects | 27 | 12 | 13.5 | 22.7 | -9.2 [-21.1, 1.7] | -7.7 [-13.5, 0.1] | NO RESOLVABLE DIFFERENCE |
| ip | X3 | mass | declared primary (no mass_suspect) | 24 | 11 | 11.3 | 21.8 | -10.5 [-21.2, 1.7] | -9.0 [-14.2, -0.1] | NO RESOLVABLE DIFFERENCE |
| ip | X4 | kcal E0 | declared primary (no mass_suspect) | 23 | 11 | 15.9 | 21.7 | -5.8 [-19.4, -1.1] | -11.6 [-18.1, -0.7] | BETTER |
| ip | X4 | kcal E0 | all weighed objects | 26 | 12 | 16.3 | 22.9 | -6.6 [-19.4, -1.1] | -9.6 [-15.0, -0.2] | BETTER |
| v3b | M1 | mass | all weighed objects | 27 | 12 | 14.4 | 23.5 | -9.1 [-16.6, -0.1] | -9.3 [-14.5, -3.6] | BETTER |
| v3b | M1 | mass | declared primary (no mass_suspect) | 24 | 11 | 13.2 | 22.6 | -9.4 [-14.2, -0.1] | -9.4 [-14.9, -3.6] | BETTER |
| v3b | M2 | kcal E0 | declared primary (no mass_suspect) | 23 | 11 | 15.4 | 23.9 | -8.5 [-18.2, 5.4] | -11.2 [-16.1, 0.9] | NO RESOLVABLE DIFFERENCE |
| v3b | M2 | kcal E0 | all weighed objects | 26 | 12 | 15.8 | 27.1 | -11.3 [-19.3, 3.9] | -10.2 [-16.1, 0.9] | NO RESOLVABLE DIFFERENCE |
| v3b | X1 | mass | all weighed objects | 27 | 12 | 25.0 | 23.5 | 1.4 [-9.2, 10.6] | -1.0 [-9.1, 2.0] | DISAGREE |
| v3b | X1 | mass | declared primary (no mass_suspect) | 24 | 11 | 24.0 | 22.6 | 1.4 [-9.6, 10.6] | -0.9 [-9.1, 2.0] | DISAGREE |
| v3b | X2 | kcal E0 | declared primary (no mass_suspect) | 23 | 11 | 23.8 | 23.9 | -0.1 [-10.3, 8.6] | -0.1 [-3.0, 6.0] | NO RESOLVABLE DIFFERENCE |
| v3b | X2 | kcal E0 | all weighed objects | 26 | 12 | 24.4 | 27.1 | -2.7 [-10.3, 7.1] | -0.4 [-3.2, 5.3] | NO RESOLVABLE DIFFERENCE |
| v3b | X3 | mass | all weighed objects | 27 | 12 | 14.4 | 25.0 | -10.6 [-19.5, 0.4] | -7.4 [-13.8, -0.1] | NO RESOLVABLE DIFFERENCE |
| v3b | X3 | mass | declared primary (no mass_suspect) | 24 | 11 | 13.2 | 24.0 | -10.8 [-20.0, 0.8] | -9.0 [-15.3, -0.1] | NO RESOLVABLE DIFFERENCE |
| v3b | X4 | kcal E0 | declared primary (no mass_suspect) | 23 | 11 | 15.4 | 23.8 | -8.4 [-18.2, -0.6] | -9.0 [-17.2, -1.0] | BETTER |
| v3b | X4 | kcal E0 | all weighed objects | 26 | 12 | 15.8 | 24.4 | -8.6 [-18.0, -0.5] | -7.7 [-14.2, -0.9] | BETTER |

## Table B3.2, after the look: paired, masks sam (the chain's SAM masks, the second source); negative = the first has the lower error

M1 / M2: the function in mode dsh on C1 minus mode s on R0 (the shipped rule on the shipped gate's volume), mass / kcal E0.  Extras, not in the brief: X1 / X2 = mode s on C1 minus mode s on R0 (the volume arm alone); X3 / X4 = mode dsh minus mode s on C1 (the measured rows alone).  Words as in stage K1.  Mass pairs: all weighed objects first, then declared primary; kcal pairs: declared primary first.

| sensor | pair | quantity | population | n | n fam | median APE A | median APE B | diff of medians [CI] | median of diffs [CI] | word |
|---|---|---|---|---|---|---|---|---|---|---|
| ip | M1 | mass | all weighed objects | 27 | 12 | 14.3 | 18.3 | -4.0 [-17.7, 1.5] | -6.9 [-16.5, 0.5] | NO RESOLVABLE DIFFERENCE |
| ip | M1 | mass | declared primary (no mass_suspect) | 24 | 11 | 14.1 | 18.0 | -3.9 [-15.3, 2.4] | -6.1 [-16.5, 0.5] | NO RESOLVABLE DIFFERENCE |
| ip | M2 | kcal E0 | declared primary (no mass_suspect) | 23 | 11 | 15.7 | 25.3 | -9.7 [-18.6, 1.3] | -8.9 [-16.9, 0.7] | NO RESOLVABLE DIFFERENCE |
| ip | M2 | kcal E0 | all weighed objects | 26 | 12 | 15.8 | 28.2 | -12.4 [-19.0, 0.6] | -8.4 [-16.9, -0.9] | NO RESOLVABLE DIFFERENCE |
| ip | X1 | mass | all weighed objects | 27 | 12 | 27.0 | 18.3 | 8.8 [-9.4, 11.4] | 1.8 [-10.1, 4.8] | NO RESOLVABLE DIFFERENCE |
| ip | X1 | mass | declared primary (no mass_suspect) | 24 | 11 | 25.4 | 18.0 | 7.4 [-8.4, 11.8] | 2.9 [-9.9, 5.0] | NO RESOLVABLE DIFFERENCE |
| ip | X2 | kcal E0 | declared primary (no mass_suspect) | 23 | 11 | 24.4 | 25.3 | -1.0 [-11.1, 10.6] | 3.7 [-8.6, 5.4] | DISAGREE |
| ip | X2 | kcal E0 | all weighed objects | 26 | 12 | 25.5 | 28.2 | -2.6 [-11.2, 10.6] | 3.1 [-9.8, 4.6] | DISAGREE |
| ip | X3 | mass | all weighed objects | 27 | 12 | 14.3 | 27.0 | -12.7 [-20.3, 0.3] | -7.6 [-13.8, -0.1] | NO RESOLVABLE DIFFERENCE |
| ip | X3 | mass | declared primary (no mass_suspect) | 24 | 11 | 14.1 | 25.4 | -11.3 [-20.8, 0.3] | -9.0 [-13.9, -0.1] | NO RESOLVABLE DIFFERENCE |
| ip | X4 | kcal E0 | declared primary (no mass_suspect) | 23 | 11 | 15.7 | 24.4 | -8.7 [-19.1, -0.9] | -11.6 [-17.8, -1.1] | BETTER |
| ip | X4 | kcal E0 | all weighed objects | 26 | 12 | 15.8 | 25.5 | -9.8 [-19.1, -1.3] | -9.7 [-14.9, -0.7] | BETTER |
| v3b | M1 | mass | all weighed objects | 27 | 12 | 14.3 | 21.0 | -6.6 [-13.8, -0.8] | -9.8 [-13.2, -0.6] | BETTER |
| v3b | M1 | mass | declared primary (no mass_suspect) | 24 | 11 | 12.9 | 19.9 | -7.1 [-13.8, -0.9] | -9.8 [-13.2, -3.5] | BETTER |
| v3b | M2 | kcal E0 | declared primary (no mass_suspect) | 23 | 11 | 14.4 | 25.2 | -10.8 [-17.2, 1.4] | -9.8 [-14.9, 1.0] | NO RESOLVABLE DIFFERENCE |
| v3b | M2 | kcal E0 | all weighed objects | 26 | 12 | 15.1 | 28.0 | -12.9 [-16.8, 1.1] | -9.8 [-14.9, 2.6] | NO RESOLVABLE DIFFERENCE |
| v3b | X1 | mass | all weighed objects | 27 | 12 | 26.1 | 21.0 | 5.2 [-6.9, 9.1] | 1.3 [-7.1, 2.5] | NO RESOLVABLE DIFFERENCE |
| v3b | X1 | mass | declared primary (no mass_suspect) | 24 | 11 | 24.6 | 19.9 | 4.6 [-8.8, 9.9] | 1.5 [-5.8, 3.3] | NO RESOLVABLE DIFFERENCE |
| v3b | X2 | kcal E0 | declared primary (no mass_suspect) | 23 | 11 | 22.7 | 25.2 | -2.5 [-11.7, 9.9] | 3.9 [-1.5, 7.0] | DISAGREE |
| v3b | X2 | kcal E0 | all weighed objects | 26 | 12 | 24.4 | 28.0 | -3.6 [-11.7, 7.3] | 2.8 [-2.0, 5.9] | DISAGREE |
| v3b | X3 | mass | all weighed objects | 27 | 12 | 14.3 | 26.1 | -11.8 [-18.4, -0.9] | -7.7 [-13.7, -0.7] | BETTER |
| v3b | X3 | mass | declared primary (no mass_suspect) | 24 | 11 | 12.9 | 24.6 | -11.7 [-19.0, -0.9] | -9.1 [-15.5, -0.4] | BETTER |
| v3b | X4 | kcal E0 | declared primary (no mass_suspect) | 23 | 11 | 14.4 | 22.7 | -8.3 [-19.7, -2.9] | -10.8 [-17.3, -0.7] | BETTER |
| v3b | X4 | kcal E0 | all weighed objects | 26 | 12 | 15.1 | 24.4 | -9.3 [-18.1, -2.1] | -7.9 [-14.3, -0.7] | BETTER |

## Gate of part (b)

- population: 27 objects, 5 restored scenes, 108 rows selected (20 from the restored scenes), the objects of stage K3 all among the 27: True, category spelling differs for 0 objects: PASS.
- tables without the object: 27 built, the object is absent from its own table: True.
- the C1 / T0 cells of stage K3 (blend, T0, kind all; modes dsh, d, s; volume, mass, kcal E0, kcal E1; 20 and 22 objects): 80 cells compared, 0 not found, largest scaled difference 1.0e-14, exact mismatches 0: PASS.
