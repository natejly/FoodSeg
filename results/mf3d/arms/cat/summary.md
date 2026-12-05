# EASY-single DEV, clustered by food category (development set, not a test result)

Bootstrap: scene-clustered, B = 10000, seed 0 per statistic (docs/CONFIRM_PREREG.md 3.5). Arms: BASE, CAP, FROZEN1, GTM_T0, GTM_T2, NAM8, ORN_T0, ORN_T2, SEG.

## Absolute estimates (3.6)

| arm | scenes | items | median APE % | median signed % (found) | missed % (items) | APE<=10 % | p90 APE | per-scan vol APE | RNRI exact | RNRI price | name acc found (price) | per-plate kcal APE | per-plate kcal signed | extras / scene | extra vol share % | crashed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE | 22 | 51 | 16.7 [10.9, 23.6] | 12.7 [9.3, 18.8] | 0.0 | 27 | 47.5 | 15.7 [10.9, 21.7] | 43.1 | 56.9 [38.8, 73.8] | 56.9 | 32.3 [18.8, 62.1] | 2.9 [-17.7, 33.6] | 0.12 | 2.5 | 0 |
| CAP | 22 | 51 | 12.8 [8.4, 17.7] | 4.5 [-4.8, 11.2] | 0.0 | 41 | 37.6 | 12.7 [8.3, 15.2] | 51.0 | 68.6 [52.0, 83.6] | 68.6 | 20.8 [14.1, 28.7] | -5.7 [-20.2, 2.3] | 0.20 | 2.8 | 0 |
| FROZEN1 | 22 | 51 | 12.6 [8.1, 14.9] | 4.5 [-4.3, 11.2] | 0.0 | 45 | 37.6 | 12.4 [8.0, 14.0] | 49.0 | 64.7 [46.0, 82.2] | 64.7 | 26.7 [20.0, 68.0] | -0.6 [-22.0, 21.6] | 0.14 | 2.3 | 0 |
| GTM_T0 | 22 | 51 | 16.3 [10.9, 22.7] | 12.9 [10.2, 19.1] | 0.0 | 27 | 46.6 | 16.3 [10.9, 22.7] | 100.0 | 100.0 [100.0, 100.0] | 100.0 | 26.2 [14.5, 37.0] | 1.6 [-15.0, 26.7] | 0.00 | 0.0 | 0 |
| GTM_T2 | 22 | 51 | 9.8 [6.9, 15.6] | 4.7 [1.8, 13.5] | 0.0 | 51 | 30.8 | 9.8 [6.9, 15.6] | 100.0 | 100.0 [100.0, 100.0] | 100.0 | 21.7 [10.7, 27.0] | -2.4 [-22.1, 10.7] | 0.00 | 0.0 | 0 |
| NAM8 | 22 | 51 | 12.6 [8.1, 14.9] | 4.5 [-4.3, 11.2] | 0.0 | 45 | 37.6 | 12.6 [8.1, 14.9] | 51.0 | 70.6 [54.4, 85.2] | 70.6 | 20.1 [14.1, 28.7] | -5.7 [-20.2, 1.7] | 0.16 | 2.2 | 0 |
| ORN_T0 | 22 | 51 | 16.7 [11.2, 23.6] | 14.6 [10.2, 19.3] | 0.0 | 25 | 47.5 | 15.7 [11.2, 23.6] | 100.0 | 100.0 [100.0, 100.0] | 100.0 | 25.1 [15.4, 36.5] | 1.9 [-15.9, 26.2] | 0.10 | 1.5 | 0 |
| ORN_T2 | 22 | 51 | 12.6 [8.1, 14.9] | 4.5 [-4.3, 11.2] | 0.0 | 45 | 37.6 | 12.4 [8.0, 14.0] | 100.0 | 100.0 [100.0, 100.0] | 100.0 | 20.7 [8.6, 27.8] | -1.6 [-22.2, 8.0] | 0.14 | 2.3 | 0 |
| SEG | 22 | 51 | 16.7 [11.2, 23.6] | 14.6 [10.2, 19.3] | 0.0 | 25 | 47.5 | 15.7 [11.2, 23.6] | 45.1 | 64.7 [46.0, 82.0] | 64.7 | 30.3 [16.3, 55.0] | 2.4 [-16.3, 38.4] | 0.10 | 1.5 | 0 |

## 2 x 2 (+ NAM8) against BASE: paired differences (arm minus BASE), scene-clustered 95 % CI

| arm | capture | segmentation + naming | median APE (points) | median signed error (points) | RNRI exact (pp) | RNRI price (pp) | per-plate kcal APE (points) |
|---|---|---|---|---|---|---|---|
| BASE | stock | shipped | 16.7 [10.9, 23.6] (abs.) | 12.7 [9.3, 18.8] (abs.) | 43.1 (abs.) | 56.9 (abs.) | 32.3 [18.8, 62.1] (abs.) |
| CAP | T2 | shipped | -3.9 [-9.6, +1.5] | -8.2 [-15.3, -5.2] | +7.8 [+1.8, +16.3] | +11.8 [+3.5, +22.7] | -11.5 [-32.6, +2.0] |
| SEG | stock | P8a + A1 + A5 | +0.0 [-2.7, +3.2] | +1.9 [+0.0, +4.3] | +2.0 [-8.2, +12.5] | +7.8 [-2.1, +18.9] | -2.0 [-18.4, +14.0] |
| FROZEN1 | T2 | P8a + A1 + A5 | -4.1 [-10.2, +0.6] | -8.2 [-14.8, -5.2] | +5.9 [-6.2, +18.9] | +7.8 [-4.0, +20.0] | -5.6 [-19.2, +21.2] |
| NAM8 | T2 | P8a + A1 + 8B names | -4.1 [-10.2, +0.6] | -8.2 [-14.8, -5.2] | +7.8 [+1.8, +16.3] | +13.7 [+4.0, +25.5] | -12.2 [-33.8, +1.7] |

## Paired contrasts (arm of the claim minus comparator; negative APE = better; RNRI in rate points)

| id | contrast | n items / scenes | median APE (points) | RNRI exact (pp) | RNRI price (pp) | per-scan volume APE | per-plate kcal APE | missed share (pp) | extras / scene |
|---|---|---|---|---|---|---|---|---|---|
| C1 | FROZEN1 - BASE | 51 / 22 | -4.1 [-10.2, +0.6] | +5.9 [-6.2, +18.9] | +7.8 [-4.0, +20.0] | -3.3 [-9.8, -0.1] | -5.6 [-19.2, +21.2] | +0.0 [+0.0, +0.0] | +0.02 [-0.06, +0.12] |
| C2 | CAP - BASE | 51 / 22 | -3.9 [-9.6, +1.5] | +7.8 [+1.8, +16.3] | +11.8 [+3.5, +22.7] | -3.0 [-8.5, +1.0] | -11.5 [-32.6, +2.0] | +0.0 [+0.0, +0.0] | +0.08 [+0.00, +0.18] |
| C3 | SEG - BASE | 51 / 22 | +0.0 [-2.7, +3.2] | +2.0 [-8.2, +12.5] | +7.8 [-2.1, +18.9] | +0.0 [+0.0, +2.5] | -2.0 [-18.4, +14.0] | +0.0 [+0.0, +0.0] | -0.02 [-0.06, +0.00] |
| C4 | FROZEN1 - CAP | 51 / 22 | -0.2 [-3.9, +0.0] | -2.0 [-14.6, +11.1] | -3.9 [-14.6, +7.0] | -0.3 [-3.5, +0.0] | +5.9 [-0.1, +40.5] | +0.0 [+0.0, +0.0] | -0.06 [-0.13, +0.00] |
| C5 | FROZEN1 - SEG | 51 / 22 | -4.1 [-10.1, -0.2] | +3.9 [+0.0, +9.6] | +0.0 [-5.7, +5.7] | -3.3 [-10.1, -0.8] | -3.6 [-14.5, +14.5] | +0.0 [+0.0, +0.0] | +0.04 [+0.00, +0.12] |
| C6 | GTM_T2 - GTM_T0 | 51 / 22 | -6.5 [-10.0, -1.4] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | -6.5 [-10.0, -1.4] | -4.4 [-15.5, +5.8] | +0.0 [+0.0, +0.0] | +0.00 [+0.00, +0.00] |
| C7 | FROZEN1 - NAM8 | 51 / 22 | +0.0 [+0.0, +0.0] | -2.0 [-14.6, +11.1] | -5.9 [-16.0, +4.0] | -0.2 [-2.7, +0.0] | +6.6 [+0.0, +40.6] | +0.0 [+0.0, +0.0] | -0.02 [-0.07, +0.00] |
| C8 | (FROZEN1 - SEG) - (CAP - BASE) | 51 | -0.2 [-4.6, +1.5] | | | | | | |

## Hypotheses and labels (sections 4, 7)

N scenes = 22 (UNDERPOWERED: N < 100)

| id | label | estimate [95 % CI] | p (Holm-adjusted) |
|---|---|---|---|
| H1 | INCONCLUSIVE | -4.1 [-10.2, +0.6] |  |
| H2 | SUPPORTED | -6.5 [-10.0, -1.4] | 0.008 (0.031) |
| H3a | NOT SHOWN | +7.8 [-2.1, +18.9] pp | 0.185 (0.555) |
| H3b | HARM POSSIBLE | upper +3.16 |  |
| H4 | NOT SHOWN | -5.9 [-16.0, +4.0] pp | 0.326 (0.652) |
| H5 | NOT SHOWN | -5.6 [-19.2, +21.2] | 0.637 (0.652) |

Family-clustered sensitivity intervals (appendix B (b); exploratory, they decide no label): H1 -4.1 [-10.2, +0.6]; H2 -6.5 [-10.0, -1.4]; H3a +7.8 [-2.1, +18.9]; H4 -5.9 [-16.0, +4.0]; H3b upper +3.16

Harm flags (7.3; criteria numbers that hold): FROZEN1: none; CAP: none; SEG: none

Ships (7.4): **BASE**

## Sensitivity rows (section 5; exploratory)

| row | n | BASE median APE | FROZEN1 median APE | paired FROZEN1 - BASE |
|---|---|---|---|---|
| S4_scenes_without_an_old_pool_mesh | 3 | 6.7 [2.4, 19.9] | 6.9 [4.3, 40.4] | +0.2 [-15.6, +33.8] |
| S5_convex | 24 | 10.6 [8.9, 16.7] | 7.4 [4.6, 10.3] | -3.1 [-10.4, +0.8] |
| S5_concave | 27 | 23.7 [15.3, 33.7] | 17.7 [13.7, 28.6] | -6.0 [-14.3, +3.7] |
| S6_recipe_v2:rot,traj | 51 | 16.7 [10.9, 23.6] | 12.6 [8.1, 14.9] | -4.1 [-10.2, +0.6] |
| S8_volume_source_mesh_filled | 5 | 4.4 [2.4, 19.9] | 6.9 [4.1, 10.9] | +2.5 [-15.6, +7.3] |
| S8_volume_source_mesh_repaired_meshfix | 16 | 22.6 [11.2, 36.9] | 13.6 [9.9, 24.6] | -9.0 [-16.3, +1.1] |
| S8_volume_source_mesh_weld | 30 | 16.2 [10.6, 23.9] | 12.7 [6.6, 19.6] | -3.5 [-10.9, +2.2] |
| S7_kcal_all_kcal_ok_scenes | 45 scenes | 36.7 [23.4, 68.9] | 28.4 [21.0, 71.7] | -8.3 [-21.2, +17.8] |

## Prereg mismatches

* M1: a run that has kept items but fewer than 50 lifted food points has no overlap file (samlift_freed.overlap skips it silently); the prereg says the scorer stops. Implemented as a pipeline-failure crash row ('no usable lift') so that one degenerate cell cannot block the whole scoring; the scorer prints the number of such cells.
* 3.4: the population flag any_mass_suspect is read from --meta (manifest); DEV scenes have no such flag, so every DEV scene counts as not suspect (S7 equals the main kcal row on DEV).
* 3.8: family / family_fresh / mesh_in_old_pool / volume_source / recipe come from --meta; for DEV the meta file holds recipe v1, family = the item's food name and no freshness flags (DEV has no manifest).
* M8: convexity is computed from gt/points.npz (+ underside samples) exactly as surfbias_run does; the DEV meta file also carries the table values and the scorer asserts that they agree.
* S1 / S2 (sensor variants) are run by scoring the variant roots separately (frz_confirm.sh runs the same chain per root); `frozen_score variants` joins their rows with the main rows; S9 needs confirmcap_summary.json and `ARMSET=base` runs (see docs/FROZEN_AUDIT.md).
