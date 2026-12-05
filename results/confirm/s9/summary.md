# FROZEN-1 scoring

Bootstrap: scene-clustered, B = 10000, seed 0 per statistic (docs/CONFIRM_PREREG.md 3.5). Arms: BASE.

## Absolute estimates (3.6)

| arm | scenes | items | median APE % | median signed % (found) | missed % (items) | APE<=10 % | p90 APE | per-scan vol APE | RNRI exact | RNRI price | name acc found (price) | per-plate kcal APE | per-plate kcal signed | extras / scene | extra vol share % | crashed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE | 23 | 95 | 27.9 [21.7, 31.2] | 24.7 [12.9, 29.6] | 0.0 | 18 | 76.5 | 17.8 [9.0, 21.7] | 11.6 | 14.7 [9.1, 20.9] | 14.7 | 44.5 [33.7, 59.4] | -28.6 [-43.3, 14.1] | 0.87 | 3.9 | 0 |

## 2 x 2 (+ NAM8) against BASE: paired differences (arm minus BASE), scene-clustered 95 % CI

| arm | capture | segmentation + naming | median APE (points) | median signed error (points) | RNRI exact (pp) | RNRI price (pp) | per-plate kcal APE (points) |
|---|---|---|---|---|---|---|---|
| BASE | stock | shipped | 27.9 [21.7, 31.2] (abs.) | 24.7 [12.9, 29.6] (abs.) | 11.6 (abs.) | 14.7 (abs.) | 44.5 [33.7, 59.4] (abs.) |

## Paired contrasts (arm of the claim minus comparator; negative APE = better; RNRI in rate points)

| id | contrast | n items / scenes | median APE (points) | RNRI exact (pp) | RNRI price (pp) | per-scan volume APE | per-plate kcal APE | missed share (pp) | extras / scene |
|---|---|---|---|---|---|---|---|---|---|

## Hypotheses and labels (sections 4, 7)

N scenes = 23 (UNDERPOWERED: N < 100)

| id | label | estimate [95 % CI] | p (Holm-adjusted) |
|---|---|---|---|
| H2 | NOT TESTED |  |  |
| H3a | NOT TESTED |  |  |
| H4 | NOT TESTED |  |  |
| H5 | NOT TESTED |  |  |

Harm flags (7.3; criteria numbers that hold): 

Ships (7.4): **BASE**


## Prereg mismatches

* M1: a run that has kept items but fewer than 50 lifted food points has no overlap file (samlift_freed.overlap skips it silently); the prereg says the scorer stops. Implemented as a pipeline-failure crash row ('no usable lift') so that one degenerate cell cannot block the whole scoring; the scorer prints the number of such cells.
* 3.4: the population flag any_mass_suspect is read from --meta (manifest); DEV scenes have no such flag, so every DEV scene counts as not suspect (S7 equals the main kcal row on DEV).
* 3.8: family / family_fresh / mesh_in_old_pool / volume_source / recipe come from --meta; for DEV the meta file holds recipe v1, family = the item's food name and no freshness flags (DEV has no manifest).
* M8: convexity is computed from gt/points.npz (+ underside samples) exactly as surfbias_run does; the DEV meta file also carries the table values and the scorer asserts that they agree.
* S1 / S2 (sensor variants) are run by scoring the variant roots separately (frz_confirm.sh runs the same chain per root); `frozen_score variants` joins their rows with the main rows; S9 needs confirmcap_summary.json and `ARMSET=base` runs (see docs/FROZEN_AUDIT.md).
