# EASY-single DEV (development set, not a test result)

Bootstrap: scene-clustered, B = 10000, seed 0 per statistic (docs/CONFIRM_PREREG.md 3.5). Arms: BASE, CAP, FROZEN1, GTM_T0, GTM_T2, NAM8, ORN_T0, ORN_T2, SEG.

## Absolute estimates (3.6)

| arm | scenes | items | median APE % | median signed % (found) | missed % (items) | APE<=10 % | p90 APE | per-scan vol APE | RNRI exact | RNRI price | name acc found (price) | per-plate kcal APE | per-plate kcal signed | extras / scene | extra vol share % | crashed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE | 51 | 51 | 16.7 [11.2, 23.6] | 12.7 [9.3, 18.5] | 0.0 | 27 | 47.5 | 15.7 [11.2, 20.2] | 43.1 | 56.9 [43.1, 70.6] | 56.9 | 32.3 [21.1, 47.1] | 2.9 [-16.3, 24.8] | 0.12 | 2.5 | 0 |
| CAP | 51 | 51 | 12.8 [8.9, 15.5] | 4.5 [-4.1, 9.9] | 0.0 | 41 | 37.6 | 12.7 [8.4, 15.1] | 51.0 | 68.6 [56.9, 80.4] | 68.6 | 20.8 [14.1, 27.8] | -5.7 [-18.0, 5.4] | 0.20 | 2.8 | 0 |
| FROZEN1 | 51 | 51 | 12.6 [8.4, 14.6] | 4.5 [-1.5, 9.9] | 0.0 | 45 | 37.6 | 12.4 [8.1, 14.0] | 49.0 | 64.7 [51.0, 78.4] | 64.7 | 26.7 [18.5, 42.5] | -0.6 [-21.4, 8.6] | 0.14 | 2.3 | 0 |
| GTM_T0 | 51 | 51 | 16.3 [10.9, 21.5] | 12.9 [10.2, 19.0] | 0.0 | 27 | 46.6 | 16.3 [10.9, 21.5] | 100.0 | 100.0 [100.0, 100.0] | 100.0 | 26.2 [15.5, 34.9] | 1.6 [-12.4, 19.3] | 0.00 | 0.0 | 0 |
| GTM_T2 | 51 | 51 | 9.8 [6.9, 14.5] | 4.7 [2.6, 13.4] | 0.0 | 51 | 30.8 | 9.8 [6.9, 14.5] | 100.0 | 100.0 [100.0, 100.0] | 100.0 | 21.7 [12.7, 24.7] | -2.4 [-19.3, 6.4] | 0.00 | 0.0 | 0 |
| NAM8 | 51 | 51 | 12.6 [8.4, 14.6] | 4.5 [-1.5, 9.9] | 0.0 | 45 | 37.6 | 12.6 [8.4, 14.6] | 51.0 | 70.6 [58.8, 82.4] | 70.6 | 20.1 [14.1, 27.8] | -5.7 [-19.6, 2.2] | 0.16 | 2.2 | 0 |
| ORN_T0 | 51 | 51 | 16.7 [12.4, 23.6] | 14.6 [10.4, 18.8] | 0.0 | 25 | 47.5 | 15.7 [12.4, 21.5] | 100.0 | 100.0 [100.0, 100.0] | 100.0 | 25.1 [16.3, 34.7] | 1.9 [-14.0, 18.8] | 0.10 | 1.5 | 0 |
| ORN_T2 | 51 | 51 | 12.6 [8.4, 14.6] | 4.5 [-1.5, 9.9] | 0.0 | 45 | 37.6 | 12.4 [8.1, 14.0] | 100.0 | 100.0 [100.0, 100.0] | 100.0 | 20.7 [11.0, 23.8] | -1.6 [-21.4, 3.8] | 0.14 | 2.3 | 0 |
| SEG | 51 | 51 | 16.7 [12.4, 23.6] | 14.6 [10.4, 18.8] | 0.0 | 25 | 47.5 | 15.7 [12.4, 21.5] | 45.1 | 64.7 [51.0, 76.5] | 64.7 | 30.3 [17.7, 39.2] | 2.4 [-15.4, 25.3] | 0.10 | 1.5 | 0 |

## 2 x 2 (+ NAM8) against BASE: paired differences (arm minus BASE), scene-clustered 95 % CI

| arm | capture | segmentation + naming | median APE (points) | median signed error (points) | RNRI exact (pp) | RNRI price (pp) | per-plate kcal APE (points) |
|---|---|---|---|---|---|---|---|
| BASE | stock | shipped | 16.7 [11.2, 23.6] (abs.) | 12.7 [9.3, 18.5] (abs.) | 43.1 (abs.) | 56.9 (abs.) | 32.3 [21.1, 47.1] (abs.) |
| CAP | T2 | shipped | -3.9 [-9.5, +1.1] | -8.2 [-14.3, -4.4] | +7.8 [+2.0, +15.7] | +11.8 [+2.0, +23.5] | -11.5 [-25.0, +0.5] |
| SEG | stock | P8a + A1 + A5 | +0.0 [-3.1, +3.2] | +1.9 [+0.0, +4.3] | +2.0 [-9.8, +13.7] | +7.8 [-2.0, +19.6] | -2.0 [-16.8, +9.3] |
| FROZEN1 | T2 | P8a + A1 + A5 | -4.1 [-10.1, +0.2] | -8.2 [-13.4, -4.4] | +5.9 [-5.9, +17.6] | +7.8 [-3.9, +19.6] | -5.6 [-19.2, +12.0] |
| NAM8 | T2 | P8a + A1 + 8B names | -4.1 [-10.1, +0.2] | -8.2 [-13.4, -4.4] | +7.8 [+2.0, +15.7] | +13.7 [+3.9, +25.5] | -12.2 [-26.0, +0.2] |

## Paired contrasts (arm of the claim minus comparator; negative APE = better; RNRI in rate points)

| id | contrast | n items / scenes | median APE (points) | RNRI exact (pp) | RNRI price (pp) | per-scan volume APE | per-plate kcal APE | missed share (pp) | extras / scene |
|---|---|---|---|---|---|---|---|---|---|
| C1 | FROZEN1 - BASE | 51 / 51 | -4.1 [-10.1, +0.2] | +5.9 [-5.9, +17.6] | +7.8 [-3.9, +19.6] | -3.3 [-9.6, -0.3] | -5.6 [-19.2, +12.0] | +0.0 [+0.0, +0.0] | +0.02 [-0.06, +0.12] |
| C2 | CAP - BASE | 51 / 51 | -3.9 [-9.5, +1.1] | +7.8 [+2.0, +15.7] | +11.8 [+2.0, +23.5] | -3.0 [-8.2, +0.4] | -11.5 [-25.0, +0.5] | +0.0 [+0.0, +0.0] | +0.08 [+0.00, +0.18] |
| C3 | SEG - BASE | 51 / 51 | +0.0 [-3.1, +3.2] | +2.0 [-9.8, +13.7] | +7.8 [-2.0, +19.6] | +0.0 [+0.0, +2.2] | -2.0 [-16.8, +9.3] | +0.0 [+0.0, +0.0] | -0.02 [-0.06, +0.00] |
| C4 | FROZEN1 - CAP | 51 / 51 | -0.2 [-4.0, +0.0] | -2.0 [-13.7, +9.8] | -3.9 [-15.7, +7.8] | -0.3 [-3.9, +0.0] | +5.9 [-0.6, +21.1] | +0.0 [+0.0, +0.0] | -0.06 [-0.14, +0.00] |
| C5 | FROZEN1 - SEG | 51 / 51 | -4.1 [-9.9, -0.6] | +3.9 [+0.0, +9.8] | +0.0 [-5.9, +5.9] | -3.3 [-9.9, -1.1] | -3.6 [-12.7, +9.4] | +0.0 [+0.0, +0.0] | +0.04 [+0.00, +0.12] |
| C6 | GTM_T2 - GTM_T0 | 51 / 51 | -6.5 [-10.1, -1.1] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | -6.5 [-10.1, -1.1] | -4.4 [-14.0, +4.7] | +0.0 [+0.0, +0.0] | +0.00 [+0.00, +0.00] |
| C7 | FROZEN1 - NAM8 | 51 / 51 | +0.0 [+0.0, +0.0] | -2.0 [-13.7, +9.8] | -5.9 [-17.6, +5.9] | -0.2 [-2.8, +0.0] | +6.6 [-0.0, +21.4] | +0.0 [+0.0, +0.0] | -0.02 [-0.06, +0.00] |
| C8 | (FROZEN1 - SEG) - (CAP - BASE) | 51 | -0.2 [-4.7, +1.9] | | | | | | |

## Hypotheses and labels (sections 4, 7)

N scenes = 51 (UNDERPOWERED: N < 100)

| id | label | estimate [95 % CI] | p (Holm-adjusted) |
|---|---|---|---|
| H1 | INCONCLUSIVE | -4.1 [-10.1, +0.2] |  |
| H2 | NOT SHOWN | -6.5 [-10.1, -1.1] | 0.020 (0.080) |
| H3a | NOT SHOWN | +7.8 [-2.0, +19.6] pp | 0.202 (0.607) |
| H3b | HARM POSSIBLE | upper +3.17 |  |
| H4 | NOT SHOWN | -5.9 [-17.6, +5.9] pp | 0.395 (0.790) |
| H5 | NOT SHOWN | -5.6 [-19.2, +12.0] | 0.572 (0.790) |

Family-clustered sensitivity intervals (appendix B (b); exploratory, they decide no label): H1 -4.1 [-10.2, +0.6]; H2 -6.5 [-10.0, -1.4]; H3a +7.8 [-2.1, +18.9]; H4 -5.9 [-16.0, +4.0]; H3b upper +3.16

Harm flags (7.3; criteria numbers that hold): FROZEN1: none; CAP: none; SEG: none

Ships (7.4): **BASE**

## Sensitivity rows (section 5; exploratory)

| row | n | BASE median APE | FROZEN1 median APE | paired FROZEN1 - BASE |
|---|---|---|---|---|
| S4_scenes_without_an_old_pool_mesh | 13 | 12.4 [6.7, 19.9] | 8.0 [4.3, 13.7] | -4.4 [-14.2, +4.2] |
| S5_convex | 24 | 10.6 [8.0, 15.7] | 7.4 [4.6, 10.9] | -3.1 [-8.9, +1.1] |
| S5_concave | 27 | 23.7 [18.5, 29.8] | 17.7 [13.7, 25.3] | -6.0 [-12.9, +1.1] |
| S6_recipe_v2:rot,traj | 51 | 16.7 [11.2, 23.6] | 12.6 [8.4, 14.6] | -4.1 [-10.1, +0.2] |
| S8_volume_source_mesh_filled | 5 | 4.4 [2.4, 19.9] | 6.9 [4.1, 10.9] | +2.5 [-15.6, +7.3] |
| S8_volume_source_mesh_repaired_meshfix | 16 | 22.6 [12.4, 35.6] | 13.6 [8.9, 24.6] | -9.0 [-16.3, +0.5] |
| S8_volume_source_mesh_weld | 30 | 16.2 [10.6, 23.7] | 12.7 [7.5, 16.9] | -3.5 [-10.5, +2.4] |
| S7_kcal_all_kcal_ok_scenes | 45 scenes | 36.7 [24.8, 55.3] | 28.4 [21.6, 56.5] | -8.3 [-21.2, +16.9] |

## Prereg mismatches

* M1: a run that has kept items but fewer than 50 lifted food points has no overlap file (samlift_freed.overlap skips it silently); the prereg says the scorer stops. Implemented as a pipeline-failure crash row ('no usable lift') so that one degenerate cell cannot block the whole scoring; the scorer prints the number of such cells.
* 3.4: the population flag any_mass_suspect is read from --meta (manifest); DEV scenes have no such flag, so every DEV scene counts as not suspect (S7 equals the main kcal row on DEV).
* 3.8: family / family_fresh / mesh_in_old_pool / volume_source / recipe come from --meta; for DEV the meta file holds recipe v1, family = the item's food name and no freshness flags (DEV has no manifest).
* M8: convexity is computed from gt/points.npz (+ underside samples) exactly as surfbias_run does; the DEV meta file also carries the table values and the scorer asserts that they agree.
* S1 / S2 (sensor variants) are run by scoring the variant roots separately (frz_confirm.sh runs the same chain per root); `frozen_score variants` joins their rows with the main rows; S9 needs confirmcap_summary.json and `ARMSET=base` runs (see docs/FROZEN_AUDIT.md).
