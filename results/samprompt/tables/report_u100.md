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

## 3. Paired per-GT-item error, convention U100 (unmatched = 100 %): 552 GT items in 174 scenes

### all (n = 552)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 552 | 23.8 | -3.2 | 53.2 | 24 |  |
| fs | 552 | 23.6 | -2.3 | 51.1 | 24 | -0.2 [-2.7, +1.5] |
| sp | 552 | 24.8 | -3.4 | 49.4 | 24 | +1.0 [-1.6, +3.9] |

### isolated (n = 148)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 148 | 23.2 | +3.9 | 83.9 | 28 |  |
| fs | 148 | 20.8 | +3.6 | 75.1 | 26 | -2.4 [-6.5, +0.6] |
| sp | 148 | 24.0 | +4.2 | 72.8 | 26 | +0.8 [-3.9, +7.6] |

### stacked (n = 404)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 404 | 23.9 | -5.1 | 42.0 | 23 |  |
| fs | 404 | 23.7 | -4.9 | 42.3 | 23 | -0.2 [-2.7, +2.8] |
| sp | 404 | 25.3 | -5.0 | 40.8 | 23 | +1.4 [-2.1, +4.2] |

### plate (n = 344)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 344 | 23.0 | -3.2 | 50.3 | 26 |  |
| fs | 344 | 22.0 | -0.9 | 40.2 | 27 | -1.0 [-2.8, +1.0] |
| sp | 344 | 23.5 | -2.8 | 41.2 | 27 | +0.4 [-2.6, +3.9] |

### bowl (n = 208)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 208 | 26.6 | -3.1 | 58.0 | 22 |  |
| fs | 208 | 27.3 | -4.3 | 69.1 | 18 | +0.7 [-7.2, +5.3] |
| sp | 208 | 29.0 | -3.8 | 62.9 | 19 | +2.3 [-6.5, +10.3] |

### size small (n = 188)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 188 | 32.2 | +1.6 | 92.2 | 23 |  |
| fs | 188 | 28.9 | +6.3 | 86.9 | 21 | -3.3 [-8.4, +3.0] |
| sp | 188 | 30.2 | +1.6 | 81.3 | 17 | -1.9 [-6.8, +8.1] |

### size mid (n = 232)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 232 | 22.3 | +4.0 | 33.6 | 22 |  |
| fs | 232 | 21.6 | +2.0 | 33.4 | 23 | -0.8 [-2.7, +1.2] |
| sp | 232 | 21.8 | +1.8 | 32.8 | 26 | -0.5 [-2.8, +2.0] |

### size large (n = 132)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 132 | 18.7 | -13.7 | 32.1 | 30 |  |
| fs | 132 | 19.2 | -14.1 | 31.3 | 30 | +0.4 [-3.5, +4.3] |
| sp | 132 | 21.7 | -14.7 | 33.1 | 30 | +3.0 [-1.1, +8.2] |

### source=nv3d (n = 300)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 300 | 23.5 | +2.1 | 32.4 | 24 |  |
| fs | 300 | 22.7 | +3.4 | 31.6 | 23 | -0.9 [-3.9, +1.5] |
| sp | 300 | 24.1 | +0.9 | 31.4 | 23 | +0.6 [-2.4, +4.0] |

### source=procedural_leaves (n = 23)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 23 | 278.7 | +278.7 | 446.7 | 9 |  |
| fs | 23 | 195.9 | +195.9 | 375.3 | 13 | -82.8 [-348.0, +22.4] |
| sp | 23 | 222.3 | +222.3 | 334.9 | 13 | -56.4 [-335.9, +81.5] |

### source=procedural_piece (n = 193)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 193 | 19.4 | -11.4 | 39.4 | 27 |  |
| fs | 193 | 19.1 | -11.9 | 39.9 | 27 | -0.3 [-3.2, +3.5] |
| sp | 193 | 21.6 | -11.9 | 40.3 | 28 | +2.2 [-2.3, +5.2] |

### source=procedural_topping (n = 36)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 36 | 30.1 | -1.9 | 49.1 | 22 |  |
| fs | 36 | 38.9 | -2.6 | 67.0 | 19 | +8.8 [-8.8, +42.1] |
| sp | 36 | 40.8 | -4.6 | 66.0 | 14 | +10.7 [+0.4, +31.4] |


## 4. Per food class on the dish (scene x GT class name), convention U100 (unmatched = 100 %): 446 classes

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [CI] |
|---|---|---|---|---|---|---|
| default | 446 | 100.0 | -71.3 | 247.2 | 8 |  |
| fs | 446 | 100.0 | -66.6 | 246.1 | 9 | +0.0 [+0.0, +0.0] |
| sp | 446 | 100.0 | -67.4 | 267.2 | 9 | +0.0 [+0.0, +0.0] |

GT classes with no same-name pipeline item: default 213 of 446, fs 209 of 446, sp 207 of 446

## 5. Scene total volume (174 scenes; all pipeline items vs scored GT total)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [CI] |
|---|---|---|---|---|---|---|
| default | 174 | 15.2 | -3.5 | 25.7 | 35 |  |
| fs | 174 | 15.0 | -3.8 | 23.7 | 36 | -0.2 [-1.7, +1.1] |
| sp | 174 | 15.1 | -3.8 | 24.6 | 36 | -0.2 [-1.3, +1.4] |
