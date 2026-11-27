# samlift report: runs /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/samprompt/runs, variants ['default', 'fs', 'sp'], sets ['gtrain', 'gval', 'v3train', 'v3val']

Conventions (also printed in the output header)
 * scored GT item = volume > 1 mL, on the dish (rm_match 'scored').
 * rm_match: a scored GT item is OWNED by the pipeline label with the highest point IoU.  Owner = kept item -> matched; owner = dropped item (< min_item_points) -> dropped;
   no owner -> no lifted points; anything else -> other.  A kept item that owns >= 2 scored GT items is a MERGED item: it is scored once against the SUM of the covered GT
   volumes (target = sum, as rm_match).  Those GT items are reported as 'merged' (matched = owner alone).  'merge-lost' = GT items in merged groups minus the number of groups
   (= the 'merged into neighbour' count of eval.merge_report); 'matched (docs)' = alone + one per merged group.
 * orphan = kept pipeline item that owns no scored GT item (fragment / false positive / unscored GT item such as a leaf < 1 mL).
 * split GT item (carried by >= 2 pipeline items) cannot be read from gt_match (one owner per GT item); it is shown only if gt_match has a `split` list (gt ids), else n/a.
 * per-item rows (unpaired tables): one row per kept item with n_gt >= 1, est = volume_ml, target = target_ml; convention U100 adds one row per unmatched GT item (est 0 =
   100 % error).  Paired tables are per scored GT item (key scene:set + gt id): a merged item's volume is shared in proportion to the GT volumes (relative error identical for each
   covered GT item, so a merged item counts n_gt times there); unmatched GT items are dropped (convention D) or counted as est 0 (U100).
 * class on the dish = (scene, GT name): sum of volume_ml of all pipeline items with that (normalised) name vs sum of the scored GT volumes of that name; classes without a pipeline item
   are dropped (D) or est 0 (U100).  Scene total = sum of all pipeline items vs scored_total_ml.
 * APE in %, signed = 100*(est/gt - 1).  CI = scene-clustered paired bootstrap, 10000 resamples, seed 0 (eval.synthstack_report.boot: difference of medians of APE, vs the first variant).


Scenes with a result per variant: default 174, fs 174, sp 174. Paired tables use the scenes/items present in every variant.

## 1. Matching and failures (all scenes of each variant)

| variant | scenes | GT items scored | matched alone | in merged groups | merge-lost | matched (docs) | dropped | no lifted pts | other | split | kept items | orphans (n / mL) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| default | 174 | 552 | 329 | 214 (91 groups) | 123 | 420 | 2 | 7 | 0 | n/a | 449 | 29 / 326 |
| fs | 174 | 552 | 349 | 196 (80 groups) | 116 | 429 | 1 | 6 | 0 | n/a | 470 | 41 / 452 |
| sp | 174 | 552 | 344 | 199 (83 groups) | 116 | 427 | 1 | 8 | 0 | n/a | 469 | 42 / 453 |

## 2. Per-item error (unpaired; each variant on its own items)

| variant | convention | n rows | median APE | median signed | mean APE | share APE < 10 % |
|---|---|---|---|---|---|---|
| default | D: matched items only | 420 | 23.8 | -3.7 | 57.1 | 24 |
| default | U100: unmatched = 100 % | 429 | 25.1 | -4.5 | 58.0 | 23 |
| fs | D: matched items only | 429 | 23.8 | -3.8 | 54.6 | 22 |
| fs | U100: unmatched = 100 % | 436 | 24.3 | -4.5 | 55.3 | 22 |
| sp | D: matched items only | 427 | 24.6 | -3.4 | 52.8 | 23 |
| sp | U100: unmatched = 100 % | 436 | 25.7 | -4.3 | 53.8 | 22 |

## 3. Paired per-GT-item error, convention D (unmatched dropped): 542 GT items in 174 scenes

### all (n = 542)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 542 | 23.5 | -1.9 | 52.4 | 25 |  |
| fs | 542 | 23.1 | -1.7 | 50.3 | 24 | -0.4 [-2.7, +1.5] |
| sp | 542 | 24.2 | -2.9 | 48.5 | 24 | +0.7 [-1.6, +3.9] |

### isolated (n = 147)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 147 | 22.9 | +4.3 | 83.8 | 28 |  |
| fs | 147 | 20.3 | +4.3 | 75.0 | 27 | -2.6 [-6.5, +0.6] |
| sp | 147 | 23.9 | +4.3 | 72.7 | 27 | +0.9 [-3.8, +7.3] |

### stacked (n = 395)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 395 | 23.6 | -4.5 | 40.7 | 24 |  |
| fs | 395 | 23.6 | -4.2 | 41.0 | 23 | +0.0 [-2.5, +2.7] |
| sp | 395 | 24.5 | -4.8 | 39.5 | 24 | +0.9 [-1.9, +4.2] |

### plate (n = 338)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 338 | 22.0 | -0.9 | 49.4 | 26 |  |
| fs | 338 | 21.5 | -0.6 | 39.3 | 28 | -0.5 [-2.8, +1.1] |
| sp | 338 | 22.4 | -1.9 | 40.2 | 27 | +0.4 [-2.7, +3.9] |

### bowl (n = 204)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 204 | 26.0 | -1.9 | 57.2 | 22 |  |
| fs | 204 | 26.4 | -3.9 | 68.5 | 19 | +0.4 [-7.0, +5.2] |
| sp | 204 | 28.3 | -3.4 | 62.2 | 20 | +2.3 [-6.1, +10.0] |

### size small (n = 179)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 179 | 28.9 | +3.2 | 91.9 | 24 |  |
| fs | 179 | 27.4 | +8.7 | 86.4 | 22 | -1.5 [-8.2, +3.8] |
| sp | 179 | 29.6 | +6.8 | 80.4 | 18 | +0.8 [-6.3, +8.0] |

### size mid (n = 231)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 231 | 21.7 | +4.4 | 33.3 | 23 |  |
| fs | 231 | 21.6 | +2.2 | 33.1 | 23 | -0.2 [-2.7, +1.2] |
| sp | 231 | 21.8 | +1.8 | 32.5 | 26 | +0.1 [-2.9, +2.0] |

### size large (n = 132)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 132 | 18.7 | -13.7 | 32.1 | 30 |  |
| fs | 132 | 19.2 | -14.1 | 31.3 | 30 | +0.4 [-3.5, +4.3] |
| sp | 132 | 21.7 | -14.7 | 33.1 | 30 | +3.0 [-1.1, +8.2] |

### source=nv3d (n = 297)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 297 | 23.5 | +2.1 | 31.7 | 24 |  |
| fs | 297 | 22.4 | +4.8 | 30.9 | 23 | -1.1 [-3.8, +1.5] |
| sp | 297 | 23.9 | +1.7 | 30.7 | 23 | +0.4 [-2.4, +4.1] |

### source=procedural_leaves (n = 23)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 23 | 278.7 | +278.7 | 446.7 | 9 |  |
| fs | 23 | 195.9 | +195.9 | 375.3 | 13 | -82.8 [-348.0, +22.4] |
| sp | 23 | 222.3 | +222.3 | 334.9 | 13 | -56.4 [-335.9, +81.5] |

### source=procedural_piece (n = 190)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 190 | 19.1 | -10.6 | 38.5 | 27 |  |
| fs | 190 | 19.0 | -11.6 | 39.0 | 28 | -0.1 [-3.2, +3.2] |
| sp | 190 | 20.3 | -11.7 | 39.4 | 29 | +1.1 [-2.3, +5.2] |

### source=procedural_topping (n = 32)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 32 | 27.3 | +0.2 | 42.7 | 25 |  |
| fs | 32 | 30.2 | +1.3 | 63.1 | 22 | +2.8 [-8.7, +31.0] |
| sp | 32 | 36.1 | +0.5 | 61.7 | 16 | +8.8 [-0.1, +25.1] |


## 4. Per food class on the dish (scene x GT class name), convention D (unmatched dropped): 230 classes

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [CI] |
|---|---|---|---|---|---|---|
| default | 230 | 41.0 | +11.7 | 386.6 | 14 |  |
| fs | 230 | 35.7 | +10.3 | 383.7 | 17 | -5.3 [-14.0, +0.0] |
| sp | 230 | 39.0 | +10.1 | 425.2 | 17 | -2.0 [-13.0, +5.0] |

GT classes with no same-name pipeline item: default 213 of 446, fs 209 of 446, sp 207 of 446

## 5. Scene total volume (174 scenes; all pipeline items vs scored GT total)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [CI] |
|---|---|---|---|---|---|---|
| default | 174 | 15.2 | -3.5 | 25.7 | 35 |  |
| fs | 174 | 15.0 | -3.8 | 23.7 | 36 | -0.2 [-1.7, +1.1] |
| sp | 174 | 15.1 | -3.8 | 24.6 | 36 | -0.2 [-1.3, +1.4] |
