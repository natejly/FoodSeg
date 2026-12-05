# FROZEN-1 scoring

Bootstrap: scene-clustered, B = 10000, seed 0 per statistic (docs/CONFIRM_PREREG.md 3.5). Arms: BASE, FROZEN1.

## Absolute estimates (3.6)

| arm | scenes | items | median APE % | median signed % (found) | missed % (items) | APE<=10 % | p90 APE | per-scan vol APE | RNRI exact | RNRI price | name acc found (price) | per-plate kcal APE | per-plate kcal signed | extras / scene | extra vol share % | crashed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE | 285 | 1209 | 23.3 [20.9, 25.4] | 16.6 [13.3, 18.9] | 0.2 | 25 | 89.8 | 17.9 [15.3, 20.2] | 14.9 | 17.8 [15.2, 20.5] | 17.8 | 37.0 [27.3, 42.9] | -22.1 [-31.4, -12.4] | 0.45 | 3.7 | 0 |
| FROZEN1 | 285 | 1209 | 21.7 [19.9, 23.7] | 11.8 [8.8, 14.8] | 0.5 | 27 | 89.3 | 14.8 [12.8, 17.6] | 27.6 | 38.3 [35.5, 41.2] | 38.5 | 20.3 [16.6, 24.6] | -3.6 [-6.8, 7.0] | 0.37 | 2.5 | 0 |

## 2 x 2 (+ NAM8) against BASE: paired differences (arm minus BASE), scene-clustered 95 % CI

| arm | capture | segmentation + naming | median APE (points) | median signed error (points) | RNRI exact (pp) | RNRI price (pp) | per-plate kcal APE (points) |
|---|---|---|---|---|---|---|---|
| BASE | stock | shipped | 23.3 [20.9, 25.4] (abs.) | 16.5 [13.3, 18.9] (abs.) | 14.9 (abs.) | 17.8 (abs.) | 37.0 [27.3, 42.9] (abs.) |
| FROZEN1 | T2 | P8a + A1 + A5 | -1.6 [-3.3, +0.6] | -4.9 [-7.2, -2.6] | +12.7 [+9.5, +15.9] | +20.5 [+17.1, +23.9] | -16.7 [-24.6, -6.0] |

## Paired contrasts (arm of the claim minus comparator; negative APE = better; RNRI in rate points)

| id | contrast | n items / scenes | median APE (points) | RNRI exact (pp) | RNRI price (pp) | per-scan volume APE | per-plate kcal APE | missed share (pp) | extras / scene |
|---|---|---|---|---|---|---|---|---|---|
| C1 | FROZEN1 - BASE | 1209 / 285 | -1.6 [-3.3, +0.6] | +12.7 [+9.5, +15.9] | +20.5 [+17.1, +23.9] | -3.1 [-4.9, -0.3] | -16.7 [-24.6, -6.0] | +0.2 [-0.2, +0.7] | -0.08 [-0.17, +0.01] |

## Hypotheses and labels (sections 4, 7)

N scenes = 285

| id | label | estimate [95 % CI] | p (Holm-adjusted) |
|---|---|---|---|
| H1 | INCONCLUSIVE | -1.6 [-3.3, +0.6] |  |
| H2 | NOT TESTED |  |  |
| H3a | NOT TESTED |  |  |
| H4 | NOT TESTED |  |  |
| H5 | SUPPORTED | -16.7 [-24.6, -6.0] | 0.001 (0.004) |

Family-clustered sensitivity intervals (appendix B (b); exploratory, they decide no label): H1 -1.6 [-4.2, +1.5]

Harm flags (7.3; criteria numbers that hold): FROZEN1: none

Ships (7.4): **BASE**

## Sensitivity rows (section 5; exploratory)

| row | n | BASE median APE | FROZEN1 median APE | paired FROZEN1 - BASE |
|---|---|---|---|---|
| S3_fresh_families | 952 | 24.6 [21.4, 26.6] | 23.4 [20.7, 26.3] | -1.2 [-3.3, +1.6] |
| S3_seen_families | 257 | 20.5 [17.3, 22.9] | 17.3 [14.1, 20.8] | -3.2 [-6.1, +0.0] |
| S4_scenes_without_an_old_pool_mesh | 939 | 22.5 [19.7, 25.4] | 20.9 [18.7, 23.3] | -1.6 [-3.8, +0.9] |
| S5_convex | 271 | 10.2 [8.0, 11.3] | 10.5 [8.6, 12.9] | +0.3 [-1.7, +3.3] |
| S5_concave | 938 | 29.4 [27.0, 31.9] | 28.4 [24.5, 30.7] | -0.9 [-3.8, +1.1] |
| S6_recipe_v1 | 600 | 23.6 [20.3, 26.4] | 20.8 [18.7, 24.4] | -2.8 [-4.6, +0.7] |
| S6_recipe_v2 | 609 | 22.7 [20.0, 26.4] | 22.3 [19.9, 25.6] | -0.4 [-3.2, +1.8] |
| S8_volume_source_mesh_repaired_meshfix | 1074 | 22.3 [20.3, 25.1] | 21.7 [20.0, 24.1] | -0.5 [-2.6, +1.6] |
| S8_volume_source_mesh_weld | 135 | 26.6 [22.7, 33.0] | 19.0 [16.2, 26.8] | -7.6 [-11.2, -0.6] |
| S11_identity_bit_exact_scenes | 1050 | 23.6 [20.9, 25.6] | 21.7 [19.9, 23.9] | -1.8 [-3.5, +0.5] |
| S11_identity_roundoff_only_scenes | 159 | 21.2 [17.9, 26.8] | 21.3 [17.2, 26.4] | +0.1 [-5.2, +5.7] |
| S7_kcal_all_kcal_ok_scenes | 278 scenes | 38.3 [33.9, 41.2] | 26.5 [21.8, 31.4] | -11.8 [-17.6, -5.4] |

## Prereg mismatches

* M1: a run that has kept items but fewer than 50 lifted food points has no overlap file (samlift_freed.overlap skips it silently); the prereg says the scorer stops. Implemented as a pipeline-failure crash row ('no usable lift') so that one degenerate cell cannot block the whole scoring; the scorer prints the number of such cells.
* 3.4: the population flag any_mass_suspect is read from --meta (manifest); DEV scenes have no such flag, so every DEV scene counts as not suspect (S7 equals the main kcal row on DEV).
* 3.8: family / family_fresh / mesh_in_old_pool / volume_source / recipe come from --meta; for DEV the meta file holds recipe v1, family = the item's food name and no freshness flags (DEV has no manifest).
* M8: convexity is computed from gt/points.npz (+ underside samples) exactly as surfbias_run does; the DEV meta file also carries the table values and the scorer asserts that they agree.
* S1 / S2 (sensor variants) are run by scoring the variant roots separately (frz_confirm.sh runs the same chain per root); `frozen_score variants` joins their rows with the main rows; S9 needs confirmcap_summary.json and `ARMSET=base` runs (see docs/FROZEN_AUDIT.md).
