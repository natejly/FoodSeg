# FROZEN-1 scoring

Bootstrap: scene-clustered, B = 10000, seed 0 per statistic (docs/CONFIRM_PREREG.md 3.5). Arms: BASE, CAP, FROZEN1, GTM_T0, GTM_T2, NAM8, ORN_T0, ORN_T2, SEG.

## Absolute estimates (3.6)

| arm | scenes | items | median APE % | median signed % (found) | missed % (items) | APE<=10 % | p90 APE | per-scan vol APE | RNRI exact | RNRI price | name acc found (price) | per-plate kcal APE | per-plate kcal signed | extras / scene | extra vol share % | crashed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE | 285 | 1209 | 24.7 [22.6, 26.5] | 21.3 [18.8, 24.0] | 0.1 | 24 | 100.0 | 18.7 [16.8, 21.4] | 14.7 | 18.0 [15.5, 20.7] | 18.0 | 37.2 [27.1, 46.4] | -17.5 [-29.1, -9.3] | 0.46 | 3.5 | 0 |
| CAP | 285 | 1209 | 19.1 [17.6, 21.2] | 13.5 [11.3, 15.9] | 0.1 | 31 | 83.2 | 14.1 [11.9, 15.6] | 14.4 | 16.8 [14.4, 19.5] | 16.8 | 43.2 [35.4, 48.1] | -24.6 [-41.4, -19.9] | 0.68 | 4.1 | 0 |
| FROZEN1 | 285 | 1209 | 19.6 [17.8, 21.8] | 15.2 [13.0, 17.6] | 0.2 | 30 | 83.8 | 14.1 [12.2, 16.1] | 28.5 | 39.0 [36.1, 41.9] | 39.0 | 23.3 [20.7, 28.6] | -2.6 [-12.1, 7.6] | 0.40 | 2.2 | 0 |
| GTM_T0 | 285 | 1209 | 25.4 [23.0, 27.7] | 24.2 [21.9, 26.8] | 0.0 | 22 | 105.8 | 20.4 [19.0, 22.8] | 100.0 | 100.0 [100.0, 100.0] | 100.0 | 16.7 [10.2, 24.1] | 6.9 [1.3, 13.7] | 0.00 | 0.0 | 0 |
| GTM_T2 | 285 | 1209 | 19.7 [17.2, 22.0] | 16.8 [14.9, 19.7] | 0.1 | 28 | 85.0 | 15.1 [12.7, 17.1] | 99.9 | 99.9 [99.7, 100.0] | 100.0 | 16.9 [12.4, 22.7] | 1.8 [-3.6, 12.4] | 0.00 | 0.0 | 0 |
| NAM8 | 285 | 1209 | 19.5 [17.7, 21.8] | 15.2 [12.8, 17.5] | 0.2 | 30 | 84.2 | 14.5 [12.7, 16.2] | 23.7 | 27.0 [24.0, 30.2] | 27.1 | 37.5 [27.9, 43.3] | -21.0 [-33.9, -9.9] | 0.41 | 3.2 | 0 |
| ORN_T0 | 285 | 1209 | 24.9 [23.0, 27.2] | 22.9 [20.0, 24.8] | 0.1 | 24 | 100.1 | 18.7 [17.1, 21.7] | 93.5 | 94.0 [92.1, 95.8] | 94.1 | 15.5 [11.6, 22.9] | 6.0 [0.8, 12.2] | 0.29 | 2.0 | 0 |
| ORN_T2 | 285 | 1209 | 19.6 [17.8, 21.8] | 15.5 [13.2, 17.6] | 0.2 | 30 | 83.8 | 14.1 [12.4, 16.1] | 94.5 | 95.1 [93.5, 96.6] | 95.3 | 16.0 [12.4, 23.0] | 0.9 [-4.7, 8.2] | 0.39 | 2.2 | 0 |
| SEG | 285 | 1209 | 24.9 [23.2, 27.7] | 23.0 [20.1, 24.9] | 0.1 | 24 | 100.1 | 18.7 [16.9, 21.7] | 28.1 | 38.6 [35.7, 41.7] | 38.7 | 18.0 [14.4, 27.7] | 6.7 [-3.9, 11.6] | 0.29 | 2.0 | 0 |

## 2 x 2 (+ NAM8) against BASE: paired differences (arm minus BASE), scene-clustered 95 % CI

| arm | capture | segmentation + naming | median APE (points) | median signed error (points) | RNRI exact (pp) | RNRI price (pp) | per-plate kcal APE (points) |
|---|---|---|---|---|---|---|---|
| BASE | stock | shipped | 24.7 [22.6, 26.5] (abs.) | 21.2 [18.8, 24.0] (abs.) | 14.7 (abs.) | 18.0 (abs.) | 37.2 [27.1, 46.4] (abs.) |
| CAP | T2 | shipped | -5.5 [-7.1, -3.7] | -7.7 [-10.0, -5.7] | -0.3 [-2.0, +1.3] | -1.2 [-3.0, +0.6] | +5.9 [-1.9, +15.8] |
| SEG | stock | P8a + A1 + A5 | +0.2 [-0.2, +1.3] | +1.7 [+0.6, +2.4] | +13.4 [+10.2, +16.6] | +20.6 [+17.2, +23.9] | -19.3 [-28.6, -4.4] |
| FROZEN1 | T2 | P8a + A1 + A5 | -5.1 [-6.7, -3.2] | -6.1 [-8.4, -4.1] | +13.7 [+10.6, +16.8] | +20.9 [+17.6, +24.3] | -13.9 [-23.2, -1.6] |
| NAM8 | T2 | P8a + A1 + 8B names | -5.2 [-6.8, -3.4] | -6.2 [-8.5, -4.1] | +9.0 [+6.6, +11.5] | +9.0 [+6.4, +11.7] | +0.2 [-9.8, +10.1] |

## Paired contrasts (arm of the claim minus comparator; negative APE = better; RNRI in rate points)

| id | contrast | n items / scenes | median APE (points) | RNRI exact (pp) | RNRI price (pp) | per-scan volume APE | per-plate kcal APE | missed share (pp) | extras / scene |
|---|---|---|---|---|---|---|---|---|---|
| C1 | FROZEN1 - BASE | 1209 / 285 | -5.1 [-6.7, -3.2] | +13.7 [+10.6, +16.8] | +20.9 [+17.6, +24.3] | -4.6 [-7.0, -2.9] | -13.9 [-23.2, -1.6] | +0.1 [+0.0, +0.2] | -0.07 [-0.16, +0.03] |
| C2 | CAP - BASE | 1209 / 285 | -5.5 [-7.1, -3.7] | -0.3 [-2.0, +1.3] | -1.2 [-3.0, +0.6] | -4.6 [-7.0, -2.8] | +5.9 [-1.9, +15.8] | -0.0 [-0.3, +0.2] | +0.21 [+0.12, +0.32] |
| C3 | SEG - BASE | 1209 / 285 | +0.2 [-0.2, +1.3] | +13.4 [+10.2, +16.6] | +20.6 [+17.2, +23.9] | +0.0 [-0.2, +0.7] | -19.3 [-28.6, -4.4] | +0.0 [+0.0, +0.0] | -0.17 [-0.24, -0.12] |
| C4 | FROZEN1 - CAP | 1209 / 285 | +0.5 [-0.2, +1.4] | +14.1 [+10.8, +17.2] | +22.2 [+18.8, +25.4] | -0.1 [-0.9, +0.8] | -19.8 [-26.3, -10.8] | +0.1 [+0.0, +0.3] | -0.28 [-0.37, -0.21] |
| C5 | FROZEN1 - SEG | 1209 / 285 | -5.3 [-7.2, -3.7] | +0.3 [-1.4, +2.0] | +0.3 [-1.4, +2.1] | -4.6 [-7.3, -3.1] | +5.4 [-3.0, +10.3] | +0.1 [+0.0, +0.2] | +0.11 [+0.03, +0.19] |
| C6 | GTM_T2 - GTM_T0 | 1209 / 285 | -5.7 [-7.4, -4.0] | -0.1 [-0.3, +0.0] | -0.1 [-0.3, +0.0] | -5.3 [-7.6, -3.8] | +0.2 [-2.8, +5.0] | +0.1 [+0.0, +0.2] | +0.00 [+0.00, +0.00] |
| C7 | FROZEN1 - NAM8 | 1209 / 285 | +0.1 [-0.4, +0.8] | +4.7 [+1.7, +7.7] | +11.9 [+8.8, +15.0] | -0.4 [-1.2, +0.0] | -14.1 [-20.1, -3.5] | +0.0 [+0.0, +0.0] | -0.01 [-0.04, +0.01] |
| C8 | (FROZEN1 - SEG) - (CAP - BASE) | 1209 | +0.2 [-1.0, +1.1] | | | | | | |

## Hypotheses and labels (sections 4, 7)

N scenes = 285

| id | label | estimate [95 % CI] | p (Holm-adjusted) |
|---|---|---|---|
| H1 | SUPPORTED | -5.1 [-6.7, -3.2] |  |
| H2 | SUPPORTED | -5.7 [-7.4, -4.0] | 0.000 (0.001) |
| H3a | SUPPORTED | +20.6 [+17.2, +23.9] pp | 0.000 (0.001) |
| H3b | NO HARM | upper +1.34 |  |
| H4 | SUPPORTED | +11.9 [+8.8, +15.0] pp | 0.000 (0.001) |
| H5 | SUPPORTED | -13.9 [-23.2, -1.6] | 0.029 (0.029) |

Family-clustered sensitivity intervals (appendix B (b); exploratory, they decide no label): H1 -5.1 [-7.6, -2.5]; H2 -5.7 [-8.9, -3.5]; H3a +20.6 [+11.4, +30.0]; H4 +11.9 [+3.1, +21.1]; H3b upper +1.56

Harm flags (7.3; criteria numbers that hold): FROZEN1: none; CAP: none; SEG: none

Ships (7.4): **FROZEN1**

## Sensitivity rows (section 5; exploratory)

| row | n | BASE median APE | FROZEN1 median APE | paired FROZEN1 - BASE |
|---|---|---|---|---|
| S3_fresh_families | 952 | 25.9 [24.0, 28.7] | 21.8 [19.1, 24.3] | -4.2 [-6.4, -2.2] |
| S3_seen_families | 257 | 19.8 [15.9, 23.6] | 13.3 [11.0, 16.4] | -6.5 [-9.4, -3.0] |
| S4_scenes_without_an_old_pool_mesh | 939 | 23.6 [20.6, 26.0] | 19.2 [17.3, 22.0] | -4.3 [-5.9, -1.9] |
| S5_convex | 271 | 10.6 [8.8, 11.8] | 9.0 [7.8, 10.5] | -1.6 [-2.9, +0.2] |
| S5_concave | 938 | 31.1 [28.1, 33.6] | 25.7 [22.8, 28.1] | -5.4 [-7.7, -2.8] |
| S6_recipe_v1 | 600 | 21.3 [18.8, 24.6] | 18.3 [16.0, 21.3] | -2.9 [-5.5, -0.6] |
| S6_recipe_v2 | 609 | 27.9 [24.7, 32.6] | 21.1 [18.1, 24.9] | -6.9 [-10.2, -4.0] |
| S8_volume_source_mesh_repaired_meshfix | 1074 | 24.6 [22.4, 26.4] | 19.6 [17.7, 21.9] | -5.0 [-6.5, -3.0] |
| S8_volume_source_mesh_weld | 135 | 27.9 [18.3, 35.4] | 17.9 [13.7, 27.1] | -10.0 [-17.2, -0.1] |
| S11_identity_bit_exact_scenes | 1050 | 24.3 [21.8, 26.3] | 19.7 [17.8, 22.0] | -4.7 [-6.1, -2.5] |
| S11_identity_roundoff_only_scenes | 159 | 27.1 [22.4, 35.2] | 18.5 [14.2, 26.5] | -8.7 [-15.6, -2.0] |
| S7_kcal_all_kcal_ok_scenes | 278 scenes | 32.8 [28.7, 37.4] | 24.8 [21.2, 28.9] | -8.0 [-14.0, -2.4] |

## Prereg mismatches

* M1: a run that has kept items but fewer than 50 lifted food points has no overlap file (samlift_freed.overlap skips it silently); the prereg says the scorer stops. Implemented as a pipeline-failure crash row ('no usable lift') so that one degenerate cell cannot block the whole scoring; the scorer prints the number of such cells.
* 3.4: the population flag any_mass_suspect is read from --meta (manifest); DEV scenes have no such flag, so every DEV scene counts as not suspect (S7 equals the main kcal row on DEV).
* 3.8: family / family_fresh / mesh_in_old_pool / volume_source / recipe come from --meta; for DEV the meta file holds recipe v1, family = the item's food name and no freshness flags (DEV has no manifest).
* M8: convexity is computed from gt/points.npz (+ underside samples) exactly as surfbias_run does; the DEV meta file also carries the table values and the scorer asserts that they agree.
* S1 / S2 (sensor variants) are run by scoring the variant roots separately (frz_confirm.sh runs the same chain per root); `frozen_score variants` joins their rows with the main rows; S9 needs confirmcap_summary.json and `ARMSET=base` runs (see docs/FROZEN_AUDIT.md).
