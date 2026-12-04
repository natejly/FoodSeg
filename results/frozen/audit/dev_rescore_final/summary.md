# FROZEN-1 scoring

Bootstrap: scene-clustered, B = 10000, seed 0 per statistic (docs/CONFIRM_PREREG.md 3.5). Arms: BASE, CAP, FROZEN1, GTM_T0, GTM_T2, NAM8, ORN_T0, ORN_T2, SEG.

## Absolute estimates (3.6)

| arm | scenes | items | median APE % | median signed % (found) | missed % (items) | APE<=10 % | p90 APE | per-scan vol APE | RNRI exact | RNRI price | name acc found (price) | per-plate kcal APE | per-plate kcal signed | extras / scene | extra vol share % | crashed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE | 21 | 66 | 13.3 [9.8, 18.9] | 4.7 [-6.0, 10.2] | 0.0 | 36 | 35.5 | 6.6 [5.0, 13.4] | 34.8 | 47.0 [31.1, 63.6] | 47.0 | 32.0 [18.6, 66.7] | -31.9 [-43.9, 4.9] | 0.29 | 2.4 | 0 |
| CAP | 21 | 66 | 9.5 [5.8, 13.5] | -0.4 [-5.8, 3.2] | 0.0 | 53 | 33.8 | 7.8 [3.9, 14.9] | 37.9 | 50.0 [37.3, 63.6] | 50.0 | 40.8 [23.3, 48.6] | -29.1 [-45.4, -8.2] | 0.52 | 2.2 | 0 |
| FROZEN1 | 21 | 66 | 10.0 [6.3, 15.3] | 0.1 [-5.4, 4.3] | 0.0 | 50 | 30.5 | 7.8 [3.1, 14.9] | 59.1 | 71.2 [56.3, 85.9] | 71.2 | 21.8 [5.7, 31.5] | -2.9 [-21.8, 1.5] | 0.19 | 1.3 | 0 |
| GTM_T0 | 21 | 66 | 13.6 [9.6, 19.3] | 10.6 [4.8, 18.8] | 0.0 | 36 | 41.2 | 11.0 [6.5, 17.6] | 100.0 | 100.0 [100.0, 100.0] | 100.0 | 13.9 [9.0, 19.8] | 9.0 [-4.1, 18.7] | 0.00 | 0.0 | 0 |
| GTM_T2 | 21 | 66 | 11.3 [6.9, 17.2] | 2.0 [-4.0, 8.3] | 0.0 | 47 | 33.1 | 5.2 [1.4, 11.7] | 100.0 | 100.0 [100.0, 100.0] | 100.0 | 9.6 [5.2, 13.7] | -0.0 [-5.1, 8.5] | 0.00 | 0.0 | 0 |
| NAM8 | 21 | 66 | 10.0 [6.3, 15.3] | 0.1 [-5.4, 4.3] | 0.0 | 50 | 30.0 | 7.8 [3.1, 14.9] | 42.4 | 56.1 [43.1, 70.3] | 56.1 | 29.8 [20.4, 49.3] | -26.5 [-49.3, -7.0] | 0.19 | 1.3 | 0 |
| ORN_T0 | 21 | 66 | 12.8 [8.6, 19.4] | 6.0 [-2.8, 12.2] | 0.0 | 41 | 35.5 | 7.7 [5.4, 13.4] | 97.0 | 97.0 [90.2, 100.0] | 97.0 | 12.8 [8.6, 17.6] | 4.9 [-4.0, 12.8] | 0.00 | 0.0 | 0 |
| ORN_T2 | 21 | 66 | 10.0 [6.3, 15.3] | 0.1 [-5.4, 4.3] | 0.0 | 50 | 30.0 | 7.8 [3.1, 14.9] | 100.0 | 100.0 [100.0, 100.0] | 100.0 | 9.4 [5.7, 16.7] | 0.3 [-8.0, 5.7] | 0.19 | 1.3 | 0 |
| SEG | 21 | 66 | 12.8 [8.6, 19.4] | 6.0 [-2.8, 12.2] | 0.0 | 41 | 35.5 | 7.7 [5.4, 13.4] | 60.6 | 71.2 [56.1, 86.2] | 71.2 | 18.2 [12.8, 28.5] | -8.6 [-18.4, 7.2] | 0.00 | 0.0 | 0 |

## 2 x 2 (+ NAM8) against BASE: paired differences (arm minus BASE), scene-clustered 95 % CI

| arm | capture | segmentation + naming | median APE (points) | median signed error (points) | RNRI exact (pp) | RNRI price (pp) | per-plate kcal APE (points) |
|---|---|---|---|---|---|---|---|
| BASE | stock | shipped | 13.3 [9.8, 18.9] (abs.) | 4.7 [-6.0, 10.2] (abs.) | 34.8 (abs.) | 47.0 (abs.) | 32.0 [18.6, 66.7] (abs.) |
| CAP | T2 | shipped | -3.8 [-9.9, +0.6] | -5.1 [-10.8, +2.8] | +3.0 [-3.0, +8.9] | +3.0 [-4.6, +9.7] | +8.8 [-21.3, +15.0] |
| SEG | stock | P8a + A1 + A5 | -0.5 [-3.1, +2.1] | +1.3 [+0.0, +6.6] | +25.8 [+10.4, +41.7] | +24.2 [+9.2, +40.5] | -13.8 [-49.1, +0.0] |
| FROZEN1 | T2 | P8a + A1 + A5 | -3.3 [-9.3, +1.8] | -4.6 [-9.6, +4.6] | +24.2 [+9.7, +38.8] | +24.2 [+9.8, +39.7] | -10.2 [-44.9, +1.9] |
| NAM8 | T2 | P8a + A1 + 8B names | -3.3 [-9.2, +1.8] | -4.6 [-9.6, +4.6] | +7.6 [-1.4, +17.7] | +9.1 [+0.0, +19.1] | -2.2 [-21.3, +15.2] |

## Paired contrasts (arm of the claim minus comparator; negative APE = better; RNRI in rate points)

| id | contrast | n items / scenes | median APE (points) | RNRI exact (pp) | RNRI price (pp) | per-scan volume APE | per-plate kcal APE | missed share (pp) | extras / scene |
|---|---|---|---|---|---|---|---|---|---|
| C1 | FROZEN1 - BASE | 66 / 21 | -3.3 [-9.3, +1.8] | +24.2 [+9.7, +38.8] | +24.2 [+9.8, +39.7] | +1.2 [-6.2, +4.8] | -10.2 [-44.9, +1.9] | +0.0 [+0.0, +0.0] | -0.10 [-0.29, +0.10] |
| C2 | CAP - BASE | 66 / 21 | -3.8 [-9.9, +0.6] | +3.0 [-3.0, +8.9] | +3.0 [-4.6, +9.7] | +1.2 [-6.1, +6.0] | +8.8 [-21.3, +15.0] | +0.0 [+0.0, +0.0] | +0.24 [+0.05, +0.48] |
| C3 | SEG - BASE | 66 / 21 | -0.5 [-3.1, +2.1] | +25.8 [+10.4, +41.7] | +24.2 [+9.2, +40.5] | +1.0 [-0.6, +2.4] | -13.8 [-49.1, +0.0] | +0.0 [+0.0, +0.0] | -0.29 [-0.48, -0.10] |
| C4 | FROZEN1 - CAP | 66 / 21 | +0.5 [-1.4, +3.6] | +21.2 [+7.6, +35.2] | +21.2 [+7.1, +36.4] | +0.0 [-3.7, +2.9] | -19.0 [-36.4, +2.4] | +0.0 [+0.0, +0.0] | -0.33 [-0.57, -0.10] |
| C5 | FROZEN1 - SEG | 66 / 21 | -2.8 [-9.7, +3.4] | -1.5 [-10.0, +6.0] | +0.0 [-4.6, +4.2] | +0.2 [-6.2, +4.2] | +3.6 [-13.2, +13.3] | +0.0 [+0.0, +0.0] | +0.19 [+0.05, +0.38] |
| C6 | GTM_T2 - GTM_T0 | 66 / 21 | -2.3 [-10.0, +2.8] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | -5.9 [-11.8, +0.6] | -4.3 [-10.2, +0.8] | +0.0 [+0.0, +0.0] | +0.00 [+0.00, +0.00] |
| C7 | FROZEN1 - NAM8 | 66 / 21 | +0.0 [-0.2, +0.0] | +16.7 [+4.8, +28.1] | +15.2 [+3.0, +28.3] | +0.0 [+0.0, +0.0] | -8.0 [-38.3, +3.6] | +0.0 [+0.0, +0.0] | +0.00 [+0.00, +0.00] |
| C8 | (FROZEN1 - SEG) - (CAP - BASE) | 66 | +1.0 [-1.6, +5.3] | | | | | | |

## Hypotheses and labels (sections 4, 7)

N scenes = 21 (UNDERPOWERED: N < 100)

| id | label | estimate [95 % CI] | p (Holm-adjusted) |
|---|---|---|---|
| H1 | INCONCLUSIVE | -3.3 [-9.3, +1.8] |  |
| H2 | NOT SHOWN | -2.3 [-10.0, +2.8] | 0.281 (0.281) |
| H3a | SUPPORTED | +24.2 [+9.2, +40.5] pp | 0.004 (0.017) |
| H3b | HARM POSSIBLE | upper +2.07 |  |
| H4 | NOT SHOWN | +15.2 [+3.0, +28.3] pp | 0.021 (0.063) |
| H5 | NOT SHOWN | -10.2 [-44.9, +1.9] | 0.087 (0.175) |

Family-clustered sensitivity intervals (appendix B (b); exploratory, they decide no label): H1 -3.3 [-8.0, +0.3]; H2 -2.3 [-7.3, +0.5]; H3a +24.2 [+11.6, +37.1]; H4 +15.2 [+0.0, +31.0]; H3b upper +0.55

Harm flags (7.3; criteria numbers that hold): FROZEN1: none; CAP: none; SEG: none

Ships (7.4): **BASE**

## Sensitivity rows (section 5; exploratory)

| row | n | BASE median APE | FROZEN1 median APE | paired FROZEN1 - BASE |
|---|---|---|---|---|
| S4_scenes_without_an_old_pool_mesh | 66 | 13.3 [9.8, 18.9] | 10.0 [6.3, 15.3] | -3.3 [-9.3, +1.8] |
| S5_convex | 33 | 10.2 [6.0, 14.6] | 9.8 [4.9, 14.7] | -0.5 [-5.4, +3.8] |
| S5_concave | 33 | 20.2 [11.8, 30.7] | 12.3 [5.6, 16.7] | -7.9 [-18.1, +2.2] |
| S6_recipe_v1 | 66 | 13.3 [9.8, 18.9] | 10.0 [6.3, 15.3] | -3.3 [-9.3, +1.8] |
| S7_kcal_all_kcal_ok_scenes | 21 scenes | 32.0 [18.6, 66.7] | 21.8 [5.7, 31.5] | -10.2 [-44.9, +1.9] |

## Prereg mismatches

* M1: a run that has kept items but fewer than 50 lifted food points has no overlap file (samlift_freed.overlap skips it silently); the prereg says the scorer stops. Implemented as a pipeline-failure crash row ('no usable lift') so that one degenerate cell cannot block the whole scoring; the scorer prints the number of such cells.
* 3.4: the population flag any_mass_suspect is read from --meta (manifest); DEV scenes have no such flag, so every DEV scene counts as not suspect (S7 equals the main kcal row on DEV).
* 3.8: family / family_fresh / mesh_in_old_pool / volume_source / recipe come from --meta; for DEV the meta file holds recipe v1, family = the item's food name and no freshness flags (DEV has no manifest).
* M8: convexity is computed from gt/points.npz (+ underside samples) exactly as surfbias_run does; the DEV meta file also carries the table values and the scorer asserts that they agree.
* S1 / S2 (sensor variants) are run by scoring the variant roots separately (frz_confirm.sh runs the same chain per root); `frozen_score variants` joins their rows with the main rows; S9 needs confirmcap_summary.json and `ARMSET=base` runs (see docs/FROZEN_AUDIT.md).
