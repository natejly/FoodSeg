# VAL DEV (development set, not a test result)

Bootstrap: scene-clustered, B = 10000, seed 0 per statistic (docs/CONFIRM_PREREG.md 3.5). Arms: BASE, CAP, FROZEN1, GTM_T0, GTM_T2, NAM8, ORN_T0, ORN_T2, SEG.

## Absolute estimates (3.6)

| arm | scenes | items | median APE % | median signed % (found) | missed % (items) | APE<=10 % | p90 APE | per-scan vol APE | RNRI exact | RNRI price | name acc found (price) | per-plate kcal APE | per-plate kcal signed | extras / scene | extra vol share % | crashed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE | 95 | 381 | 10.9 [9.9, 12.8] | 5.1 [2.2, 8.5] | 0.0 | 45 | 36.8 | 8.5 [6.6, 10.2] | 21.3 | 33.3 [27.6, 39.2] | 33.3 | 53.0 [44.0, 56.2] | -50.5 [-55.8, -39.1] | 0.24 | 2.2 | 0 |
| CAP | 95 | 381 | 10.2 [9.2, 11.5] | 0.3 [-2.9, 1.9] | 0.0 | 49 | 33.9 | 6.5 [4.7, 7.8] | 22.3 | 34.4 [29.3, 39.6] | 34.4 | 52.5 [47.7, 63.3] | -49.4 [-56.2, -36.8] | 0.41 | 2.5 | 0 |
| FROZEN1 | 95 | 381 | 9.6 [8.3, 10.5] | 0.9 [-1.6, 3.0] | 0.0 | 52 | 25.6 | 6.2 [4.4, 7.4] | 29.1 | 42.0 [37.2, 46.9] | 42.0 | 26.3 [22.7, 32.4] | -22.7 [-31.3, -13.6] | 0.11 | 0.0 | 0 |
| GTM_T0 | 95 | 381 | 11.0 [9.0, 12.8] | 7.5 [5.1, 11.1] | 0.0 | 47 | 29.9 | 9.0 [7.3, 10.9] | 100.0 | 100.0 [100.0, 100.0] | 100.0 | 9.8 [5.9, 11.5] | 5.4 [-0.1, 10.8] | 0.00 | 0.0 | 0 |
| GTM_T2 | 95 | 381 | 9.2 [7.6, 10.5] | 2.4 [-0.6, 4.1] | 0.0 | 54 | 24.7 | 6.5 [5.0, 7.9] | 100.0 | 100.0 [100.0, 100.0] | 100.0 | 7.6 [5.7, 9.4] | 2.3 [-0.5, 5.5] | 0.00 | 0.0 | 0 |
| NAM8 | 95 | 381 | 9.6 [8.2, 10.5] | 0.9 [-1.6, 3.0] | 0.0 | 52 | 25.6 | 6.2 [4.4, 7.4] | 24.7 | 40.9 [35.9, 45.9] | 40.9 | 47.7 [31.0, 51.2] | -45.2 [-50.7, -29.7] | 0.11 | 0.0 | 0 |
| ORN_T0 | 95 | 381 | 10.2 [8.9, 11.8] | 5.9 [2.7, 9.5] | 0.0 | 48 | 28.9 | 8.4 [6.6, 10.2] | 97.9 | 100.0 [100.0, 100.0] | 100.0 | 8.7 [5.7, 9.4] | 4.4 [0.1, 9.2] | 0.02 | 0.2 | 0 |
| ORN_T2 | 95 | 381 | 9.7 [8.3, 10.5] | 0.9 [-1.6, 3.0] | 0.0 | 52 | 25.6 | 6.2 [4.4, 7.4] | 97.9 | 100.0 [100.0, 100.0] | 100.0 | 7.5 [5.4, 9.0] | 1.2 [-2.4, 4.3] | 0.12 | 0.0 | 0 |
| SEG | 95 | 381 | 10.2 [8.9, 11.8] | 6.0 [2.7, 9.5] | 0.0 | 48 | 28.9 | 8.4 [6.6, 10.2] | 27.0 | 40.9 [36.2, 45.8] | 40.9 | 27.4 [20.2, 34.8] | -22.1 [-32.7, -17.6] | 0.01 | 0.2 | 0 |

## 2 x 2 (+ NAM8) against BASE: paired differences (arm minus BASE), scene-clustered 95 % CI

| arm | capture | segmentation + naming | median APE (points) | median signed error (points) | RNRI exact (pp) | RNRI price (pp) | per-plate kcal APE (points) |
|---|---|---|---|---|---|---|---|
| BASE | stock | shipped | 10.9 [9.9, 12.8] (abs.) | 5.1 [2.2, 8.5] (abs.) | 21.3 (abs.) | 33.3 (abs.) | 53.0 [44.0, 56.2] (abs.) |
| CAP | T2 | shipped | -0.7 [-2.3, +0.3] | -4.9 [-7.9, -2.5] | +1.0 [-1.8, +3.9] | +1.0 [-3.2, +5.0] | -0.5 [-5.8, +9.7] |
| SEG | stock | P8a + A1 + A5 | -0.7 [-1.8, -0.2] | +0.9 [+0.1, +2.4] | +5.8 [+1.1, +10.3] | +7.6 [+1.6, +13.4] | -25.6 [-34.8, -14.5] |
| FROZEN1 | T2 | P8a + A1 + A5 | -1.3 [-3.0, -0.4] | -4.2 [-6.9, -1.8] | +7.9 [+3.4, +12.3] | +8.7 [+3.0, +14.0] | -26.7 [-32.3, -15.6] |
| NAM8 | T2 | P8a + A1 + 8B names | -1.3 [-3.0, -0.4] | -4.2 [-6.9, -1.8] | +3.4 [-0.5, +7.5] | +7.6 [+2.3, +13.0] | -5.3 [-21.0, +1.3] |

## Paired contrasts (arm of the claim minus comparator; negative APE = better; RNRI in rate points)

| id | contrast | n items / scenes | median APE (points) | RNRI exact (pp) | RNRI price (pp) | per-scan volume APE | per-plate kcal APE | missed share (pp) | extras / scene |
|---|---|---|---|---|---|---|---|---|---|
| C1 | FROZEN1 - BASE | 381 / 95 | -1.3 [-3.0, -0.4] | +7.9 [+3.4, +12.3] | +8.7 [+3.0, +14.0] | -2.3 [-4.2, -0.4] | -26.7 [-32.3, -15.6] | +0.0 [+0.0, +0.0] | -0.14 [-0.32, +0.12] |
| C2 | CAP - BASE | 381 / 95 | -0.7 [-2.3, +0.3] | +1.0 [-1.8, +3.9] | +1.0 [-3.2, +5.0] | -2.0 [-4.1, +0.1] | -0.5 [-5.8, +9.7] | +0.0 [+0.0, +0.0] | +0.17 [+0.03, +0.40] |
| C3 | SEG - BASE | 381 / 95 | -0.7 [-1.8, -0.2] | +5.8 [+1.1, +10.3] | +7.6 [+1.6, +13.4] | -0.1 [-0.9, +0.9] | -25.6 [-34.8, -14.5] | +0.0 [+0.0, +0.0] | -0.23 [-0.34, -0.13] |
| C4 | FROZEN1 - CAP | 381 / 95 | -0.6 [-1.4, -0.1] | +6.8 [+2.4, +11.3] | +7.6 [+2.9, +12.5] | -0.3 [-1.7, +0.9] | -26.2 [-37.3, -17.1] | +0.0 [+0.0, +0.0] | -0.31 [-0.42, -0.20] |
| C5 | FROZEN1 - SEG | 381 / 95 | -0.6 [-2.0, +0.4] | +2.1 [+0.5, +3.7] | +1.0 [-0.5, +2.7] | -2.2 [-4.4, -0.5] | -1.1 [-6.1, +6.4] | +0.0 [+0.0, +0.0] | +0.09 [-0.02, +0.31] |
| C6 | GTM_T2 - GTM_T0 | 381 / 95 | -1.8 [-3.4, -0.2] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | -2.5 [-4.5, -0.8] | -2.1 [-4.1, +1.9] | +0.0 [+0.0, +0.0] | +0.00 [+0.00, +0.00] |
| C7 | FROZEN1 - NAM8 | 381 / 95 | +0.0 [+0.0, +0.1] | +4.5 [-0.5, +9.3] | +1.0 [-2.9, +4.9] | +0.0 [+0.0, +0.0] | -21.4 [-25.8, -4.2] | +0.0 [+0.0, +0.0] | +0.00 [+0.00, +0.00] |
| C8 | (FROZEN1 - SEG) - (CAP - BASE) | 381 | +0.1 [-0.8, +1.2] | | | | | | |

## Hypotheses and labels (sections 4, 7)

N scenes = 95 (UNDERPOWERED: N < 100)

| id | label | estimate [95 % CI] | p (Holm-adjusted) |
|---|---|---|---|
| H1 | SUPPORTED | -1.3 [-3.0, -0.4] |  |
| H2 | NOT SHOWN | -1.8 [-3.4, -0.2] | 0.032 (0.063) |
| H3a | SUPPORTED | +7.6 [+1.6, +13.4] pp | 0.016 (0.047) |
| H3b | NO HARM | upper -0.18 |  |
| H4 | NOT SHOWN | +1.0 [-2.9, +4.9] pp | 0.635 (0.635) |
| H5 | SUPPORTED | -26.7 [-32.3, -15.6] | 0.000 (0.001) |

Family-clustered sensitivity intervals (appendix B (b); exploratory, they decide no label): H1 -1.3 [-5.2, -0.2]; H2 -1.8 [-3.2, -0.5]; H3a +7.6 [-5.0, +26.2]; H4 +1.0 [-6.6, +17.2]; H3b upper +0.00

Harm flags (7.3; criteria numbers that hold): FROZEN1: none; CAP: none; SEG: none

Ships (7.4): **FROZEN1**

## Sensitivity rows (section 5; exploratory)

| row | n | BASE median APE | FROZEN1 median APE | paired FROZEN1 - BASE |
|---|---|---|---|---|
| S3_seen_families | 381 | 10.9 [9.9, 12.8] | 9.6 [8.3, 10.5] | -1.3 [-3.0, -0.4] |
| S4_scenes_without_an_old_pool_mesh | 140 | 13.0 [10.9, 14.5] | 10.4 [8.5, 11.9] | -2.6 [-4.4, -0.7] |
| S5_convex | 315 | 10.3 [8.9, 11.9] | 8.6 [7.2, 10.1] | -1.8 [-3.1, -0.5] |
| S5_concave | 66 | 17.3 [12.2, 22.0] | 14.5 [10.6, 20.3] | -2.8 [-6.4, +2.5] |
| S6_recipe_v1 | 197 | 10.2 [8.8, 12.3] | 8.7 [7.3, 10.2] | -1.5 [-2.8, -0.3] |
| S6_recipe_v2 | 184 | 12.8 [9.9, 15.3] | 10.4 [8.4, 12.2] | -2.4 [-4.3, +0.0] |
| S8_volume_source_mesh_repaired_meshfix | 359 | 11.2 [10.0, 13.1] | 9.4 [8.2, 10.6] | -1.8 [-3.3, -0.4] |
| S8_volume_source_mesh_weld | 22 | 9.9 [7.3, 17.2] | 9.8 [5.9, 19.7] | -0.1 [-6.7, +10.5] |
| S11_identity_bit_exact_scenes | 317 | 10.9 [9.7, 12.7] | 9.4 [8.0, 10.5] | -1.5 [-3.2, -0.5] |
| S11_identity_roundoff_only_scenes | 64 | 11.9 [7.8, 15.4] | 10.4 [7.4, 12.5] | -1.5 [-4.5, +2.0] |
| S7_kcal_all_kcal_ok_scenes | 95 scenes | 54.3 [49.8, 57.8] | 31.1 [24.9, 37.0] | -23.2 [-29.9, -15.9] |

## Prereg mismatches

* M1: a run that has kept items but fewer than 50 lifted food points has no overlap file (samlift_freed.overlap skips it silently); the prereg says the scorer stops. Implemented as a pipeline-failure crash row ('no usable lift') so that one degenerate cell cannot block the whole scoring; the scorer prints the number of such cells.
* 3.4: the population flag any_mass_suspect is read from --meta (manifest); DEV scenes have no such flag, so every DEV scene counts as not suspect (S7 equals the main kcal row on DEV).
* 3.8: family / family_fresh / mesh_in_old_pool / volume_source / recipe come from --meta; for DEV the meta file holds recipe v1, family = the item's food name and no freshness flags (DEV has no manifest).
* M8: convexity is computed from gt/points.npz (+ underside samples) exactly as surfbias_run does; the DEV meta file also carries the table values and the scorer asserts that they agree.
* S1 / S2 (sensor variants) are run by scoring the variant roots separately (frz_confirm.sh runs the same chain per root); `frozen_score variants` joins their rows with the main rows; S9 needs confirmcap_summary.json and `ARMSET=base` runs (see docs/FROZEN_AUDIT.md).
