# FROZEN-1 scoring

Bootstrap: scene-clustered, B = 10000, seed 0 per statistic (docs/CONFIRM_PREREG.md 3.5). Arms: BASE, CAP, FROZEN1, GTM_T0, GTM_T2, NAM8, ORN_T0, ORN_T2, SEG.

## Absolute estimates (3.6)

| arm | scenes | items | median APE % | median signed % (found) | missed % (items) | APE<=10 % | p90 APE | per-scan vol APE | RNRI exact | RNRI price | name acc found (price) | per-plate kcal APE | per-plate kcal signed | extras / scene | extra vol share % | crashed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE | 22 | 91 | 27.3 [21.3, 31.0] | 24.7 [13.0, 29.6] | 0.0 | 19 | 72.0 | 15.9 [8.5, 25.2] | 11.0 | 14.3 [8.5, 20.9] | 14.3 | 39.2 [12.3, 62.8] | 12.3 [-59.0, 62.8] | 0.59 | 2.1 | 0 |
| CAP | 22 | 91 | 24.1 [17.1, 37.3] | 13.0 [1.1, 22.2] | 1.1 | 21 | 91.7 | 10.5 [7.2, 21.2] | 9.9 | 16.5 [9.5, 24.4] | 16.7 | 30.5 [23.6, 73.6] | -23.6 [-39.4, 73.6] | 0.95 | 6.9 | 0 |
| FROZEN1 | 22 | 91 | 23.5 [17.4, 36.6] | 14.9 [4.0, 23.5] | 0.0 | 21 | 83.4 | 11.5 [6.2, 24.6] | 27.5 | 34.1 [25.6, 43.2] | 34.1 | 23.5 [13.5, 54.0] | 13.5 [-23.5, 54.0] | 0.55 | 2.2 | 0 |
| GTM_T0 | 22 | 91 | 28.1 [21.9, 36.5] | 26.6 [17.9, 36.1] | 0.0 | 21 | 68.1 | 17.3 [10.0, 30.6] | 100.0 | 100.0 [100.0, 100.0] | 100.0 | 10.0 [3.6, 65.2] | 3.6 [-10.0, 65.2] | 0.00 | 0.0 | 0 |
| GTM_T2 | 22 | 91 | 26.9 [19.1, 34.0] | 24.7 [17.6, 32.4] | 0.0 | 23 | 64.8 | 15.0 [9.6, 26.9] | 100.0 | 100.0 [100.0, 100.0] | 100.0 | 18.8 [5.6, 56.5] | 5.9 [-18.8, 56.5] | 0.00 | 0.0 | 0 |
| NAM8 | 22 | 91 | 24.0 [17.3, 36.6] | 14.5 [3.7, 23.4] | 2.2 | 20 | 91.7 | 9.0 [6.2, 24.6] | 16.5 | 20.9 [12.8, 30.2] | 21.3 | 34.1 [9.1, 93.0] | 9.1 [-34.1, 93.0] | 0.73 | 7.1 | 0 |
| ORN_T0 | 22 | 91 | 27.9 [22.0, 35.9] | 25.0 [13.2, 29.6] | 0.0 | 20 | 71.6 | 16.1 [8.5, 28.6] | 93.4 | 93.4 [85.4, 100.0] | 93.4 | 11.3 [0.9, 64.1] | 2.9 [-11.3, 64.1] | 0.36 | 1.1 | 0 |
| ORN_T2 | 22 | 91 | 23.5 [17.4, 36.6] | 14.9 [4.5, 23.5] | 0.0 | 21 | 83.4 | 11.5 [6.2, 24.6] | 94.5 | 94.5 [86.5, 100.0] | 94.5 | 14.4 [0.9, 53.3] | 5.3 [-14.4, 53.3] | 0.55 | 2.2 | 0 |
| SEG | 22 | 91 | 27.9 [22.0, 35.7] | 25.0 [13.2, 29.6] | 0.0 | 20 | 71.6 | 16.1 [8.5, 28.7] | 30.8 | 37.4 [27.8, 47.4] | 37.4 | 12.2 [5.3, 70.3] | 12.2 [-5.3, 70.3] | 0.41 | 1.2 | 0 |

## 2 x 2 (+ NAM8) against BASE: paired differences (arm minus BASE), scene-clustered 95 % CI

| arm | capture | segmentation + naming | median APE (points) | median signed error (points) | RNRI exact (pp) | RNRI price (pp) | per-plate kcal APE (points) |
|---|---|---|---|---|---|---|---|
| BASE | stock | shipped | 27.3 [21.3, 31.0] (abs.) | 24.7 [13.0, 29.6] (abs.) | 11.0 (abs.) | 14.3 (abs.) | 39.2 [12.3, 62.8] (abs.) |
| CAP | T2 | shipped | -3.2 [-8.8, +9.9] | -12.4 [-18.0, -5.2] | -1.1 [-7.3, +5.9] | +2.2 [-6.1, +11.1] | -8.7 [-32.5, +61.0] |
| SEG | stock | P8a + A1 + A5 | +0.7 [-0.5, +3.1] | +0.3 [-0.0, +4.2] | +19.8 [+11.0, +29.3] | +23.1 [+12.0, +33.3] | -27.0 [-57.5, +57.7] |
| FROZEN1 | T2 | P8a + A1 + A5 | -3.8 [-8.6, +9.2] | -9.8 [-14.2, -3.4] | +16.5 [+8.4, +25.0] | +19.8 [+9.3, +29.7] | -15.7 [-46.3, +41.4] |
| NAM8 | T2 | P8a + A1 + 8B names | -3.3 [-8.6, +8.9] | -11.1 [-17.9, -4.5] | +5.5 [-2.2, +14.5] | +6.6 [-1.3, +15.9] | -5.1 [-24.8, +80.4] |

## Paired contrasts (arm of the claim minus comparator; negative APE = better; RNRI in rate points)

| id | contrast | n items / scenes | median APE (points) | RNRI exact (pp) | RNRI price (pp) | per-scan volume APE | per-plate kcal APE | missed share (pp) | extras / scene |
|---|---|---|---|---|---|---|---|---|---|
| C1 | FROZEN1 - BASE | 91 / 22 | -3.8 [-8.6, +9.2] | +16.5 [+8.4, +25.0] | +19.8 [+9.3, +29.7] | -4.4 [-10.0, +5.8] | -15.7 [-46.3, +41.4] | +0.0 [+0.0, +0.0] | -0.05 [-0.23, +0.14] |
| C2 | CAP - BASE | 91 / 22 | -3.2 [-8.8, +9.9] | -1.1 [-7.3, +5.9] | +2.2 [-6.1, +11.1] | -5.5 [-10.8, +2.4] | -8.7 [-32.5, +61.0] | +2.3 [+0.0, +6.8] | +0.36 [+0.00, +0.73] |
| C3 | SEG - BASE | 91 / 22 | +0.7 [-0.5, +3.1] | +19.8 [+11.0, +29.3] | +23.1 [+12.0, +33.3] | +0.1 [-0.0, +4.2] | -27.0 [-57.5, +57.7] | +0.0 [+0.0, +0.0] | -0.18 [-0.36, -0.05] |
| C4 | FROZEN1 - CAP | 91 / 22 | -0.6 [-4.0, +4.5] | +17.6 [+7.5, +27.7] | +17.6 [+6.7, +28.3] | +1.1 [-3.1, +8.9] | -7.1 [-19.6, -3.9] | -2.3 [-6.8, +0.0] | -0.41 [-0.77, -0.14] |
| C5 | FROZEN1 - SEG | 91 / 22 | -4.4 [-8.8, +8.6] | -3.3 [-9.0, +2.2] | -3.3 [-9.0, +2.2] | -4.5 [-10.5, +5.4] | +11.3 [-16.3, +17.4] | +0.0 [+0.0, +0.0] | +0.14 [-0.05, +0.32] |
| C6 | GTM_T2 - GTM_T0 | 91 / 22 | -1.2 [-6.7, +2.1] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | -2.2 [-7.7, +2.2] | +8.8 [-9.0, +9.9] | +0.0 [+0.0, +0.0] | +0.00 [+0.00, +0.00] |
| C7 | FROZEN1 - NAM8 | 91 / 22 | -0.5 [-0.7, +1.0] | +11.0 [+1.3, +19.5] | +13.2 [+3.2, +22.6] | +2.6 [-0.1, +9.7] | -10.7 [-39.0, +8.8] | -4.5 [-13.6, +0.0] | -0.18 [-0.50, +0.00] |
| C8 | (FROZEN1 - SEG) - (CAP - BASE) | 91 | -1.3 [-4.9, +4.4] | | | | | | |

## Hypotheses and labels (sections 4, 7)

N scenes = 22 (UNDERPOWERED: N < 100)

| id | label | estimate [95 % CI] | p (Holm-adjusted) |
|---|---|---|---|
| H1 | INCONCLUSIVE | -3.8 [-8.6, +9.2] |  |
| H2 | NOT SHOWN | -1.2 [-6.7, +2.1] | 0.314 (0.629) |
| H3a | SUPPORTED | +23.1 [+12.0, +33.3] pp | 0.000 (0.001) |
| H3b | HARM POSSIBLE | upper +3.14 |  |
| H4 | NOT SHOWN | +13.2 [+3.2, +22.6] pp | 0.020 (0.059) |
| H5 | NOT SHOWN | -15.7 [-46.3, +41.4] | 0.628 (0.629) |

Family-clustered sensitivity intervals (appendix B (b); exploratory, they decide no label): H1 -3.8 [-6.6, +3.9]; H2 -1.2 [-6.3, +2.8]; H3a +23.1 [+9.0, +36.8]; H4 +13.2 [+2.9, +23.5]; H3b upper +3.01

Harm flags (7.3; criteria numbers that hold): FROZEN1: none; CAP: none; SEG: none

Ships (7.4): **BASE**

## Sensitivity rows (section 5; exploratory)

| row | n | BASE median APE | FROZEN1 median APE | paired FROZEN1 - BASE |
|---|---|---|---|---|
| S3_fresh_families | 76 | 28.6 [22.0, 37.1] | 28.4 [18.4, 41.1] | -0.2 [-8.5, +12.2] |
| S3_seen_families | 15 | 21.3 [10.8, 27.9] | 17.5 [7.7, 25.6] | -3.9 [-13.4, +5.4] |
| S4_scenes_without_an_old_pool_mesh | 66 | 26.0 [21.7, 30.3] | 23.4 [18.2, 42.6] | -2.7 [-7.9, +18.6] |
| S5_convex | 19 | 10.8 [7.2, 18.0] | 9.1 [4.9, 17.3] | -1.8 [-5.0, +5.9] |
| S5_concave | 72 | 30.5 [27.3, 42.2] | 29.9 [22.0, 43.6] | -0.7 [-11.3, +12.4] |
| S6_recipe_v1 | 49 | 28.0 [15.1, 42.3] | 31.0 [14.4, 54.6] | +3.0 [-11.8, +29.9] |
| S6_recipe_v2 | 42 | 26.5 [17.3, 28.8] | 18.5 [15.1, 22.2] | -8.0 [-11.2, -0.3] |
| S8_volume_source_mesh_repaired_meshfix | 86 | 26.0 [19.7, 30.3] | 23.0 [17.3, 37.4] | -3.0 [-8.6, +11.0] |
| S8_volume_source_mesh_weld | 5 | 42.2 [42.2, 42.2] | 30.2 [30.2, 30.2] | -12.0 [-12.0, -12.0] |
| S11_identity_bit_exact_scenes | 72 | 24.8 [15.1, 37.1] | 26.0 [15.9, 41.9] | +1.1 [-7.1, +18.6] |
| S11_identity_roundoff_only_scenes | 19 | 28.9 [28.5, 38.1] | 22.8 [19.4, 33.1] | -6.2 [-10.1, +4.6] |
| S7_kcal_all_kcal_ok_scenes | 21 scenes | 51.7 [39.1, 62.8] | 25.3 [18.1, 40.2] | -26.4 [-40.4, -9.0] |

## Prereg mismatches

* M1: a run that has kept items but fewer than 50 lifted food points has no overlap file (samlift_freed.overlap skips it silently); the prereg says the scorer stops. Implemented as a pipeline-failure crash row ('no usable lift') so that one degenerate cell cannot block the whole scoring; the scorer prints the number of such cells.
* 3.4: the population flag any_mass_suspect is read from --meta (manifest); DEV scenes have no such flag, so every DEV scene counts as not suspect (S7 equals the main kcal row on DEV).
* 3.8: family / family_fresh / mesh_in_old_pool / volume_source / recipe come from --meta; for DEV the meta file holds recipe v1, family = the item's food name and no freshness flags (DEV has no manifest).
* M8: convexity is computed from gt/points.npz (+ underside samples) exactly as surfbias_run does; the DEV meta file also carries the table values and the scorer asserts that they agree.
* S1 / S2 (sensor variants) are run by scoring the variant roots separately (frz_confirm.sh runs the same chain per root); `frozen_score variants` joins their rows with the main rows; S9 needs confirmcap_summary.json and `ARMSET=base` runs (see docs/FROZEN_AUDIT.md).
