# Part (a), after the look: the held-out mass with the density flag alone as the restriction

All tables of this file are AFTER THE LOOK: they are descriptive, were computed after the held-out weights of G1 and G2 had been read by the scoring of section 5, and replace nothing declared there (the primary endpoints of section 4.4 stay as computed).  Nothing frozen is changed: the statistics are the scorer's own functions run on its item files (`results/par_kcal/heldout/h1_objects.csv`, `h3_items.csv`); only the restriction of the objects differs.

Populations: **all weighed objects** (46 objects of G1 and G2); **declared primary** = without the 15 `mass_suspect` objects (the restriction of section 0.3, the line of every primary endpoint of section 5); **no cat_density flag** = only the objects with the `cat_density` flag are left out (the `atwater` flag questions the sheet's kcal, not its weight), so objects with the `atwater` flag alone are kept.  APE = 100 |predicted / true - 1| in percent; signed = 100 (predicted / true - 1).  Intervals: 95 % percentile bootstrap over whole families (families by SPLIT_v2.json), 10000 resamples, numpy.random.default_rng(20261205), a fresh generator per cell; a cell with fewer than 5 families is marked as not assessed.

## Table A0, after the look: objects and families in each population

| group | population | n objects | n families | of them mass_suspect | of them with cat_density | of them atwater only |
|---|---|---|---|---|---|---|
| G1 | all weighed objects | 27 | 10 | 9 | 1 | 8 |
| G1 | declared primary (no mass_suspect) | 18 | 7 | 0 | 0 | 0 |
| G1 | no cat_density flag (atwater-only kept) | 26 | 10 | 8 | 0 | 8 |
| G2 | all weighed objects | 19 | 7 | 6 | 2 | 4 |
| G2 | declared primary (no mass_suspect) | 13 | 6 | 0 | 0 | 0 |
| G2 | no cat_density flag (atwater-only kept) | 17 | 7 | 4 | 0 | 4 |
| G1+G2 | all weighed objects | 46 | 16 | 15 | 3 | 12 |
| G1+G2 | declared primary (no mass_suspect) | 31 | 12 | 0 | 0 | 0 |
| G1+G2 | no cat_density flag (atwater-only kept) | 43 | 16 | 12 | 0 | 12 |

Flags of the 15 `mass_suspect` objects (read from the pool records of the 46 objects): only atwater 12, both 2, only cat_density 1; amendment A3 states 12, 2 and 1.  `mass_suspect` equals the union of the two flags for 46 of 46 objects.  Objects with the `cat_density` flag: 3; with the `atwater` flag: 14.  Another audit flag of the pool records, `fill` on 1 object, does not enter `mass_suspect` and is not used here.

## Table A1, after the look: H1, mass at true volume (the function = the shipped rule S), all objects of the group

| group | population | n | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|---|
| G1 | all weighed objects | 27 | 10 | 8.4 [2.9, 32.4] | 14.5 [8.0, 22.2] | 35.0 [16.2, 38.7] | -7.4 [-22.2, 0.5] |
| G1 | declared primary (no mass_suspect) | 18 | 7 | 7.4 [1.7, 19.1] | 10.0 [5.2, 17.1] | 27.4 [10.2, 32.9] | -2.1 [-10.5, 1.4] |
| G1 | no cat_density flag (atwater-only kept) | 26 | 10 | 7.9 [2.9, 22.2] | 13.6 [7.8, 20.8] | 34.2 [15.4, 38.0] | -5.1 [-19.1, 0.7] |
| G2 | all weighed objects | 19 | 7 | 16.8 [6.7, 42.3] | 30.3 [19.8, 45.1] | 56.7 [36.2, 123.2] | -3.3 [-42.3, 6.5] |
| G2 | declared primary (no mass_suspect) | 13 | 6 | 11.4 [6.5, 32.6] | 21.1 [13.4, 31.3] | 47.2 [16.8, 76.8] | 1.2 [-32.6, 6.5] |
| G2 | no cat_density flag (atwater-only kept) | 17 | 7 | 14.2 [6.5, 42.3] | 24.6 [13.9, 36.0] | 50.7 [20.8, 66.7] | -9.8 [-42.3, 5.9] |
| G1+G2 | all weighed objects | 46 | 16 | 10.4 [6.7, 32.7] | 21.0 [13.9, 29.3] | 45.1 [33.7, 51.7] | -5.3 [-19.1, 1.6] |
| G1+G2 | declared primary (no mass_suspect) | 31 | 12 | 8.4 [5.5, 16.8] | 14.6 [8.6, 20.5] | 32.9 [16.1, 50.0] | -1.4 [-11.4, 2.1] |
| G1+G2 | no cat_density flag (atwater-only kept) | 43 | 16 | 10.2 [6.5, 32.4] | 18.0 [11.5, 25.0] | 42.0 [32.5, 50.0] | -7.4 [-19.1, 1.4] |

## Table A2, after the look: H1, mass at true volume by shipped kind

| group | kind | population | n | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|---|---|
| G1 | pieces | all weighed objects | 12 | 5 | 32.7 [10.5, 35.0] | 24.7 [14.7, 33.2] | 36.9 [32.4, 40.9] | -25.8 [-35.0, 6.3] |
| G1 | pieces | declared primary (no mass_suspect) | 3 | 2 (not assessed (fewer than 5 families)) | 32.4 [25.8, 32.9] | 28.1 [25.8, 32.9] | 32.8 [32.4, 32.9] | -19.1 [-25.8, 32.9] |
| G1 | pieces | no cat_density flag (atwater-only kept) | 11 | 5 | 32.4 [10.5, 35.0] | 23.5 [14.7, 32.2] | 35.1 [32.4, 40.9] | -19.1 [-35.0, 6.3] |
| G1 | single | all weighed objects | 12 | 4 (not assessed (fewer than 5 families)) | 4.2 [1.4, 7.9] | 4.8 [2.1, 7.6] | 10.1 [5.1, 10.4] | -0.9 [-7.9, 1.4] |
| G1 | single | declared primary (no mass_suspect) | 12 | 4 (not assessed (fewer than 5 families)) | 4.2 [1.4, 7.9] | 4.8 [2.1, 7.6] | 10.1 [5.1, 10.4] | -0.9 [-7.9, 1.4] |
| G1 | single | no cat_density flag (atwater-only kept) | 12 | 4 (not assessed (fewer than 5 families)) | 4.2 [1.4, 7.9] | 4.8 [2.1, 7.6] | 10.1 [5.1, 10.4] | -0.9 [-7.9, 1.4] |
| G1 | solid | all weighed objects | 3 | 1 (not assessed (fewer than 5 families)) | 10.5 [10.5, 10.5] | 12.6 [12.6, 12.6] | 22.3 [22.3, 22.3] | -10.5 [-10.5, -10.5] |
| G1 | solid | declared primary (no mass_suspect) | 3 | 1 (not assessed (fewer than 5 families)) | 10.5 [10.5, 10.5] | 12.6 [12.6, 12.6] | 22.3 [22.3, 22.3] | -10.5 [-10.5, -10.5] |
| G1 | solid | no cat_density flag (atwater-only kept) | 3 | 1 (not assessed (fewer than 5 families)) | 10.5 [10.5, 10.5] | 12.6 [12.6, 12.6] | 22.3 [22.3, 22.3] | -10.5 [-10.5, -10.5] |
| G2 | pieces | all weighed objects | 5 | 2 (not assessed (fewer than 5 families)) | 48.0 [42.1, 48.0] | 44.9 [42.1, 46.8] | 51.0 [50.0, 51.7] | -48.0 [-48.0, -42.1] |
| G2 | pieces | declared primary (no mass_suspect) | 2 | 2 (not assessed (fewer than 5 families)) | 41.3 [32.6, 50.0] | 41.3 [32.6, 50.0] | 48.3 [32.6, 50.0] | -41.3 [-50.0, -32.6] |
| G2 | pieces | no cat_density flag (atwater-only kept) | 5 | 2 (not assessed (fewer than 5 families)) | 48.0 [42.1, 48.0] | 44.9 [42.1, 46.8] | 51.0 [50.0, 51.7] | -48.0 [-48.0, -42.1] |
| G2 | pile | all weighed objects | 1 | 1 (not assessed (fewer than 5 families)) | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | -16.8 [-16.8, -16.8] |
| G2 | pile | declared primary (no mass_suspect) | 1 | 1 (not assessed (fewer than 5 families)) | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | -16.8 [-16.8, -16.8] |
| G2 | pile | no cat_density flag (atwater-only kept) | 1 | 1 (not assessed (fewer than 5 families)) | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | -16.8 [-16.8, -16.8] |
| G2 | single | all weighed objects | 4 | 2 (not assessed (fewer than 5 families)) | 20.0 [18.8, 64.5] | 41.6 [18.8, 64.5] | 96.5 [34.3, 123.2] | 20.0 [15.5, 64.5] |
| G2 | single | declared primary (no mass_suspect) | 1 | 1 (not assessed (fewer than 5 families)) | 5.7 [5.7, 5.7] | 5.7 [5.7, 5.7] | 5.7 [5.7, 5.7] | 5.7 [5.7, 5.7] |
| G2 | single | no cat_density flag (atwater-only kept) | 2 | 2 (not assessed (fewer than 5 families)) | 4.5 [3.3, 5.7] | 4.5 [3.3, 5.7] | 5.5 [3.3, 5.7] | 1.2 [-3.3, 5.7] |
| G2 | solid | all weighed objects | 9 | 2 (not assessed (fewer than 5 families)) | 9.8 [6.6, 11.4] | 18.7 [11.8, 22.2] | 44.3 [14.2, 72.7] | 5.9 [-11.4, 6.6] |
| G2 | solid | declared primary (no mass_suspect) | 9 | 2 (not assessed (fewer than 5 families)) | 9.8 [6.6, 11.4] | 18.7 [11.8, 22.2] | 44.3 [14.2, 72.7] | 5.9 [-11.4, 6.6] |
| G2 | solid | no cat_density flag (atwater-only kept) | 9 | 2 (not assessed (fewer than 5 families)) | 9.8 [6.6, 11.4] | 18.7 [11.8, 22.2] | 44.3 [14.2, 72.7] | 5.9 [-11.4, 6.6] |
| G1+G2 | pieces | all weighed objects | 17 | 7 | 33.5 [14.4, 42.3] | 30.6 [20.4, 40.1] | 48.8 [35.5, 51.7] | -33.5 [-42.3, -14.4] |
| G1+G2 | pieces | declared primary (no mass_suspect) | 5 | 4 (not assessed (fewer than 5 families)) | 32.6 [32.4, 50.0] | 33.4 [26.8, 45.6] | 43.2 [32.6, 50.0] | -32.4 [-50.0, 32.9] |
| G1+G2 | pieces | no cat_density flag (atwater-only kept) | 16 | 7 | 33.2 [14.4, 42.3] | 30.2 [20.0, 40.3] | 49.0 [35.0, 51.7] | -33.0 [-42.3, -8.1] |
| G1+G2 | pile | all weighed objects | 1 | 1 (not assessed (fewer than 5 families)) | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | -16.8 [-16.8, -16.8] |
| G1+G2 | pile | declared primary (no mass_suspect) | 1 | 1 (not assessed (fewer than 5 families)) | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | -16.8 [-16.8, -16.8] |
| G1+G2 | pile | no cat_density flag (atwater-only kept) | 1 | 1 (not assessed (fewer than 5 families)) | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | 16.8 [16.8, 16.8] | -16.8 [-16.8, -16.8] |
| G1+G2 | single | all weighed objects | 16 | 6 | 5.6 [1.7, 8.4] | 14.0 [4.1, 32.3] | 22.3 [8.5, 123.2] | -0.2 [-7.4, 5.7] |
| G1+G2 | single | declared primary (no mass_suspect) | 13 | 5 | 5.5 [1.4, 7.4] | 4.8 [2.5, 7.2] | 9.9 [5.7, 10.4] | -0.4 [-7.4, 1.7] |
| G1+G2 | single | no cat_density flag (atwater-only kept) | 14 | 6 | 4.4 [1.6, 7.4] | 4.7 [2.6, 7.0] | 9.7 [5.7, 10.4] | -0.9 [-7.4, 1.6] |
| G1+G2 | solid | all weighed objects | 12 | 2 (not assessed (fewer than 5 families)) | 10.1 [6.7, 11.4] | 17.2 [11.8, 19.0] | 35.1 [14.2, 48.4] | 1.6 [-11.4, 5.9] |
| G1+G2 | solid | declared primary (no mass_suspect) | 12 | 2 (not assessed (fewer than 5 families)) | 10.1 [6.7, 11.4] | 17.2 [11.8, 19.0] | 35.1 [14.2, 48.4] | 1.6 [-11.4, 5.9] |
| G1+G2 | solid | no cat_density flag (atwater-only kept) | 12 | 2 (not assessed (fewer than 5 families)) | 10.1 [6.7, 11.4] | 17.2 [11.8, 19.0] | 35.1 [14.2, 48.4] | 1.6 [-11.4, 5.9] |

## Table A3, after the look: H3, mass by the function fed with arm C1 (T0, rung B, ground-truth masks), each sensor

| group | sensor | population | n | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |
|---|---|---|---|---|---|---|---|---|
| G1 | ip | all weighed objects | 27 | 10 | 10.9 [4.7, 22.5] | 13.9 [9.2, 18.7] | 28.4 [21.2, 31.3] | -2.9 [-14.1, 7.2] |
| G1 | ip | declared primary (no mass_suspect) | 18 | 7 | 7.8 [4.3, 15.6] | 10.8 [6.2, 16.0] | 24.5 [12.1, 30.0] | -2.9 [-14.1, 3.6] |
| G1 | ip | no cat_density flag (atwater-only kept) | 26 | 10 | 10.8 [4.7, 19.1] | 13.5 [9.1, 18.2] | 28.5 [20.8, 31.5] | -1.6 [-12.5, 7.7] |
| G1 | v3b | all weighed objects | 27 | 10 | 16.0 [6.4, 20.5] | 14.9 [10.1, 19.4] | 27.6 [20.6, 32.3] | -3.6 [-18.7, 7.5] |
| G1 | v3b | declared primary (no mass_suspect) | 18 | 7 | 10.5 [6.3, 16.8] | 11.9 [7.1, 17.3] | 22.7 [12.3, 30.3] | -4.4 [-16.8, 6.4] |
| G1 | v3b | no cat_density flag (atwater-only kept) | 26 | 10 | 14.7 [6.4, 21.3] | 14.6 [10.0, 19.4] | 28.0 [20.6, 32.8] | -2.7 [-16.8, 8.6] |
| G2 | ip | all weighed objects | 19 | 7 | 27.5 [5.8, 43.2] | 39.7 [20.4, 55.0] | 81.4 [45.2, 154.9] | 1.5 [-33.7, 27.5] |
| G2 | ip | declared primary (no mass_suspect) | 13 | 6 | 18.5 [4.1, 39.7] | 31.5 [7.7, 46.8] | 63.4 [15.1, 136.7] | 6.7 [-26.7, 27.5] |
| G2 | ip | no cat_density flag (atwater-only kept) | 17 | 7 | 26.7 [4.1, 39.7] | 33.3 [11.2, 45.7] | 63.1 [23.2, 109.0] | -0.3 [-33.7, 18.5] |
| G2 | v3b | all weighed objects | 19 | 7 | 36.3 [12.7, 48.4] | 41.0 [24.3, 55.6] | 79.1 [48.4, 140.7] | -1.9 [-46.0, 18.1] |
| G2 | v3b | declared primary (no mass_suspect) | 13 | 6 | 18.1 [11.4, 48.4] | 34.8 [16.2, 46.8] | 51.6 [43.5, 133.2] | 11.1 [-48.4, 18.1] |
| G2 | v3b | no cat_density flag (atwater-only kept) | 17 | 7 | 36.3 [11.2, 48.4] | 36.1 [17.4, 46.9] | 60.5 [45.9, 106.1] | -3.4 [-48.4, 15.8] |
| G1+G2 | ip | all weighed objects | 46 | 16 | 16.6 [6.7, 26.7] | 24.6 [14.0, 34.1] | 53.1 [27.7, 67.6] | -0.3 [-14.1, 13.5] |
| G1+G2 | ip | declared primary (no mass_suspect) | 31 | 12 | 14.1 [4.4, 18.5] | 19.5 [7.9, 29.9] | 39.7 [15.6, 67.6] | -0.3 [-10.7, 17.8] |
| G1+G2 | ip | no cat_density flag (atwater-only kept) | 43 | 16 | 15.6 [4.8, 25.8] | 21.4 [11.0, 29.9] | 45.4 [26.8, 60.1] | -0.4 [-14.1, 9.3] |
| G1+G2 | v3b | all weighed objects | 46 | 16 | 17.3 [11.4, 24.2] | 25.7 [16.3, 34.4] | 50.4 [29.2, 65.5] | -2.6 [-18.7, 10.1] |
| G1+G2 | v3b | declared primary (no mass_suspect) | 31 | 12 | 14.2 [8.6, 19.6] | 21.5 [11.1, 30.2] | 45.9 [19.6, 52.3] | -3.4 [-16.4, 10.5] |
| G1+G2 | v3b | no cat_density flag (atwater-only kept) | 43 | 16 | 16.4 [11.1, 23.5] | 23.1 [14.0, 30.8] | 47.9 [26.1, 57.1] | -3.4 [-19.1, 8.9] |

## Table A4, after the look: H4, coverage of the 80 % mass range at true volume (half-width of the shipped rule)

| group | population | n | n fam | covered | share % [95% CI] | h |
|---|---|---|---|---|---|---|
| G1 | all weighed objects | 27 | 10 | 19 of 27 | 70.4 [45.8, 90.0] | 0.260 |
| G1 | declared primary (no mass_suspect) | 18 | 7 | 15 of 18 | 83.3 [62.5, 95.2] | 0.260 |
| G1 | no cat_density flag (atwater-only kept) | 26 | 10 | 19 of 26 | 73.1 [50.0, 90.0] | 0.260 |
| G2 | all weighed objects | 19 | 7 | 10 of 19 | 52.6 [21.4, 77.8] | 0.260 |
| G2 | declared primary (no mass_suspect) | 13 | 6 | 9 of 13 | 69.2 [33.3, 91.7] | 0.260 |
| G2 | no cat_density flag (atwater-only kept) | 17 | 7 | 10 of 17 | 58.8 [25.0, 88.9] | 0.260 |
| G1+G2 | all weighed objects | 46 | 16 | 29 of 46 | 63.0 [43.6, 80.6] | 0.260 |
| G1+G2 | declared primary (no mass_suspect) | 31 | 12 | 24 of 31 | 77.4 [61.1, 92.9] | 0.260 |
| G1+G2 | no cat_density flag (atwater-only kept) | 43 | 16 | 29 of 43 | 67.4 [47.7, 85.5] | 0.260 |

## Table A5, after the look: the objects the declared restriction removes (mass at true volume, the function = S)

Flags: A = atwater, C = cat_density.  d true and d S are densities in g/mL.

| group | category | object | flags | kind | d true | d S | mass APE | mass signed |
|---|---|---|---|---|---|---|---|---|
| G1 | Bell Pepper | metafood3d_Bell Pepper_new_bell_pepper_2 | A | pieces | 0.614 | 0.630 | 2.7 | 2.7 |
| G1 | Bell Pepper | metafood3d_Bell Pepper_new_bell_pepper_3 | A | pieces | 0.947 | 0.630 | 33.5 | -33.5 |
| G1 | Bell Pepper | metafood3d_Bell Pepper_new_bell_pepper_5 | A | pieces | 1.067 | 0.630 | 40.9 | -40.9 |
| G1 | Cabbage | metafood3d_Cabbage_cabbage_1 | A | pieces | 0.595 | 0.634 | 6.6 | 6.6 |
| G1 | Cabbage | metafood3d_Cabbage_cabbage_2 | A | pieces | 0.740 | 0.634 | 14.4 | -14.4 |
| G1 | Cabbage | metafood3d_Cabbage_cabbage_3 | A | pieces | 0.597 | 0.634 | 6.3 | 6.3 |
| G1 | Cauliflower | metafood3d_Cauliflower_new_cauliflower_3 | A + C | pieces | 0.833 | 0.524 | 37.1 | -37.1 |
| G1 | Cauliflower | metafood3d_Cauliflower_new_cauliflower_4 | A | pieces | 0.807 | 0.524 | 35.1 | -35.1 |
| G1 | Cauliflower | metafood3d_Cauliflower_new_cauliflower_5 | A | pieces | 0.806 | 0.524 | 35.0 | -35.0 |
| G2 | Asparagus | metafood3d_Asparagus_new_asparagus_2 | A | pieces | 1.093 | 0.528 | 51.7 | -51.7 |
| G2 | Cucumber | metafood3d_Cucumber_new_cucumber_2 | A | single | 1.034 | 1.000 | 3.3 | -3.3 |
| G2 | Cucumber | metafood3d_Cucumber_new_cucumber_5 | A + C | single | 0.745 | 1.000 | 34.3 | 34.3 |
| G2 | Green_Bean | metafood3d_Green_Bean_new_green_bean_1 | A | pieces | 0.915 | 0.528 | 42.3 | -42.3 |
| G2 | Green_Bean | metafood3d_Green_Bean_new_green_bean_2 | A | pieces | 1.015 | 0.528 | 48.0 | -48.0 |
| G2 | Peach | metafood3d_Peach_new_peach_5 | C | single | 0.448 | 1.000 | 123.2 | 123.2 |

The 15 objects together: median APE 35.0, median signed error -33.5; 10 of 15 have a negative signed error (the shipped rule's mass is too low); shipped kinds: pieces 12, single 3.  In categories: atwater only: Asparagus 1, Bell Pepper 3, Cabbage 3, Cauliflower 2, Cucumber 1, Green_Bean 2; with the cat_density flag: Cauliflower 1, Cucumber 1, Peach 1.

## Gate of part (a)

- gate_h1_cells: 140 rows compared with the file of the scoring, 0 not found, largest scaled difference 2.0e-10, exact mismatches 0, word mismatches 0: PASS
- gate_h3_cells: 384 rows compared with the file of the scoring, 0 not found, largest scaled difference 3.8e-10, exact mismatches 0, word mismatches 0: PASS
- gate_h3_paired: 48 rows compared with the file of the scoring, 0 not found, largest scaled difference 3.6e-10, exact mismatches 0, word mismatches 0: PASS
- gate_h4_true_volume: 18 rows compared with the file of the scoring, 0 not found, largest scaled difference 4.5e-13, exact mismatches 0, word mismatches 0: PASS
- flags: PASS (the statement of amendment A3 on the flag counts and the union rule).
