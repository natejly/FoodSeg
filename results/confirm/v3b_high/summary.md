# FROZEN-1 scoring

Bootstrap: scene-clustered, B = 10000, seed 0 per statistic (docs/CONFIRM_PREREG.md 3.5). Arms: BASE, FROZEN1.

## Absolute estimates (3.6)

| arm | scenes | items | median APE % | median signed % (found) | missed % (items) | APE<=10 % | p90 APE | per-scan vol APE | RNRI exact | RNRI price | name acc found (price) | per-plate kcal APE | per-plate kcal signed | extras / scene | extra vol share % | crashed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE | 285 | 1209 | 26.5 [24.5, 29.1] | 14.2 [11.8, 17.4] | 0.7 | 21 | 96.5 | 18.4 [15.4, 21.5] | 15.0 | 17.8 [15.2, 20.5] | 17.9 | 34.0 [25.6, 42.7] | -20.9 [-30.6, -13.0] | 0.48 | 3.8 | 0 |
| FROZEN1 | 285 | 1209 | 26.0 [24.3, 28.5] | 13.9 [10.8, 16.0] | 0.5 | 22 | 95.4 | 17.7 [14.5, 20.5] | 28.1 | 38.4 [35.5, 41.3] | 38.6 | 18.1 [13.4, 24.4] | -4.7 [-9.6, -0.3] | 0.46 | 2.4 | 0 |

## 2 x 2 (+ NAM8) against BASE: paired differences (arm minus BASE), scene-clustered 95 % CI

| arm | capture | segmentation + naming | median APE (points) | median signed error (points) | RNRI exact (pp) | RNRI price (pp) | per-plate kcal APE (points) |
|---|---|---|---|---|---|---|---|
| BASE | stock | shipped | 26.5 [24.5, 29.1] (abs.) | 13.8 [11.6, 16.6] (abs.) | 15.0 (abs.) | 17.8 (abs.) | 34.0 [25.6, 42.7] (abs.) |
| FROZEN1 | T2 | P8a + A1 + A5 | -0.5 [-2.7, +1.7] | +0.1 [-3.0, +1.9] | +13.2 [+10.0, +16.3] | +20.6 [+17.3, +23.8] | -16.0 [-26.1, -6.0] |

## Paired contrasts (arm of the claim minus comparator; negative APE = better; RNRI in rate points)

| id | contrast | n items / scenes | median APE (points) | RNRI exact (pp) | RNRI price (pp) | per-scan volume APE | per-plate kcal APE | missed share (pp) | extras / scene |
|---|---|---|---|---|---|---|---|---|---|
| C1 | FROZEN1 - BASE | 1209 / 285 | -0.5 [-2.7, +1.7] | +13.2 [+10.0, +16.3] | +20.6 [+17.3, +23.8] | -0.7 [-3.7, +2.7] | -16.0 [-26.1, -6.0] | -0.3 [-0.6, +0.1] | -0.03 [-0.13, +0.08] |

## Hypotheses and labels (sections 4, 7)

N scenes = 285

| id | label | estimate [95 % CI] | p (Holm-adjusted) |
|---|---|---|---|
| H1 | INCONCLUSIVE | -0.5 [-2.7, +1.7] |  |
| H2 | NOT TESTED |  |  |
| H3a | NOT TESTED |  |  |
| H4 | NOT TESTED |  |  |
| H5 | SUPPORTED | -16.0 [-26.1, -6.0] | 0.000 (0.002) |

Family-clustered sensitivity intervals (appendix B (b); exploratory, they decide no label): H1 -0.5 [-2.5, +1.2]

Harm flags (7.3; criteria numbers that hold): FROZEN1: none

Ships (7.4): **BASE**

## Sensitivity rows (section 5; exploratory)

| row | n | BASE median APE | FROZEN1 median APE | paired FROZEN1 - BASE |
|---|---|---|---|---|
| S3_fresh_families | 952 | 27.9 [25.5, 30.0] | 27.9 [25.6, 30.6] | +0.1 [-2.2, +2.8] |
| S3_seen_families | 257 | 23.8 [19.5, 27.3] | 22.4 [18.9, 25.2] | -1.4 [-4.5, +1.9] |
| S4_scenes_without_an_old_pool_mesh | 939 | 25.7 [23.8, 28.4] | 25.2 [22.9, 27.5] | -0.5 [-3.1, +1.7] |
| S5_convex | 271 | 12.9 [11.6, 14.3] | 13.3 [11.8, 15.0] | +0.4 [-1.3, +2.4] |
| S5_concave | 938 | 33.3 [30.4, 37.3] | 33.4 [30.4, 36.0] | +0.1 [-3.6, +2.8] |
| S6_recipe_v1 | 600 | 26.2 [23.2, 30.1] | 27.4 [24.2, 30.5] | +1.2 [-2.8, +4.3] |
| S6_recipe_v2 | 609 | 26.8 [23.9, 29.9] | 25.2 [22.7, 28.2] | -1.6 [-4.1, +0.7] |
| S8_volume_source_mesh_repaired_meshfix | 1074 | 25.9 [23.8, 28.2] | 25.8 [24.0, 28.6] | -0.1 [-2.0, +2.5] |
| S8_volume_source_mesh_weld | 135 | 32.1 [27.3, 42.7] | 27.3 [23.8, 31.8] | -4.8 [-15.4, +1.6] |
| S11_identity_bit_exact_scenes | 1050 | 26.9 [24.5, 29.6] | 26.5 [24.3, 29.2] | -0.4 [-2.8, +2.3] |
| S11_identity_roundoff_only_scenes | 159 | 25.5 [18.2, 30.0] | 23.1 [19.7, 27.9] | -2.4 [-5.6, +3.4] |
| S7_kcal_all_kcal_ok_scenes | 278 scenes | 36.9 [32.5, 42.2] | 28.9 [24.8, 32.2] | -8.0 [-14.5, -2.7] |

## Prereg mismatches

* M1: a run that has kept items but fewer than 50 lifted food points has no overlap file (samlift_freed.overlap skips it silently); the prereg says the scorer stops. Implemented as a pipeline-failure crash row ('no usable lift') so that one degenerate cell cannot block the whole scoring; the scorer prints the number of such cells.
* 3.4: the population flag any_mass_suspect is read from --meta (manifest); DEV scenes have no such flag, so every DEV scene counts as not suspect (S7 equals the main kcal row on DEV).
* 3.8: family / family_fresh / mesh_in_old_pool / volume_source / recipe come from --meta; for DEV the meta file holds recipe v1, family = the item's food name and no freshness flags (DEV has no manifest).
* M8: convexity is computed from gt/points.npz (+ underside samples) exactly as surfbias_run does; the DEV meta file also carries the table values and the scorer asserts that they agree.
* S1 / S2 (sensor variants) are run by scoring the variant roots separately (frz_confirm.sh runs the same chain per root); `frozen_score variants` joins their rows with the main rows; S9 needs confirmcap_summary.json and `ARMSET=base` runs (see docs/FROZEN_AUDIT.md).
