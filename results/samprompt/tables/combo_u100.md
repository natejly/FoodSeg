# samlift report: runs /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/samprompt/runs, variants ['default', 'fs', 'mn', 'msn', 'fsmn', 'fsmsn'], sets ['gtrain', 'gval', 'v3train', 'v3val']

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


Scenes with a result per variant: default 174, fs 174, mn 174, msn 174, fsmn 174, fsmsn 174. Paired tables use the scenes/items present in every variant.

## 1. Matching and failures (all scenes of each variant)

| variant | scenes | GT items scored | matched alone | in merged groups | merge-lost | matched (docs) | dropped | no lifted pts | other | split | kept items | orphans (n / mL) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| default | 174 | 552 | 329 | 214 (91 groups) | 123 | 420 | 2 | 7 | 0 | n/a | 449 | 29 / 326 |
| fs | 174 | 552 | 349 | 196 (80 groups) | 116 | 429 | 1 | 6 | 0 | n/a | 470 | 41 / 452 |
| mn | 174 | 552 | 463 | 79 (38 groups) | 41 | 501 | 2 | 8 | 0 | n/a | 633 | 132 / 1075 |
| msn | 174 | 552 | 375 | 168 (76 groups) | 92 | 451 | 2 | 7 | 0 | n/a | 489 | 38 / 467 |
| fsmn | 174 | 552 | 487 | 56 (27 groups) | 29 | 514 | 3 | 6 | 0 | n/a | 709 | 195 / 1569 |
| fsmsn | 174 | 552 | 398 | 146 (64 groups) | 82 | 462 | 2 | 6 | 0 | n/a | 519 | 57 / 647 |

## 2. Per-item error (unpaired; each variant on its own items)

| variant | convention | n rows | median APE | median signed | mean APE | share APE < 10 % |
|---|---|---|---|---|---|---|
| default | D: matched items only | 420 | 23.8 | -3.7 | 57.1 | 24 |
| default | U100: unmatched = 100 % | 429 | 25.1 | -4.5 | 58.0 | 23 |
| fs | D: matched items only | 429 | 23.8 | -3.8 | 54.6 | 22 |
| fs | U100: unmatched = 100 % | 436 | 24.3 | -4.5 | 55.3 | 22 |
| mn | D: matched items only | 501 | 27.5 | -6.9 | 62.9 | 22 |
| mn | U100: unmatched = 100 % | 511 | 28.9 | -7.9 | 63.7 | 22 |
| msn | D: matched items only | 451 | 25.6 | -4.8 | 73.8 | 23 |
| msn | U100: unmatched = 100 % | 460 | 26.0 | -5.1 | 74.3 | 22 |
| fsmn | D: matched items only | 514 | 26.8 | -8.6 | 52.6 | 21 |
| fsmn | U100: unmatched = 100 % | 523 | 28.0 | -8.9 | 53.5 | 20 |
| fsmsn | D: matched items only | 462 | 25.5 | -4.7 | 68.5 | 22 |
| fsmsn | U100: unmatched = 100 % | 470 | 25.9 | -4.9 | 69.0 | 21 |

## 3. Paired per-GT-item error, convention U100 (unmatched = 100 %): 552 GT items in 174 scenes

### all (n = 552)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 552 | 23.8 | -3.2 | 53.2 | 24 |  |
| fs | 552 | 23.6 | -2.3 | 51.1 | 24 | -0.2 [-2.7, +1.5] |
| mn | 552 | 27.8 | -8.0 | 61.8 | 22 | +4.0 [+0.4, +7.5] |
| msn | 552 | 25.3 | -4.6 | 68.2 | 24 | +1.6 [-0.9, +3.8] |
| fsmn | 552 | 27.7 | -8.8 | 52.2 | 21 | +3.9 [+0.3, +7.7] |
| fsmsn | 552 | 25.3 | -3.7 | 64.8 | 22 | +1.5 [-1.7, +4.4] |

### isolated (n = 148)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 148 | 23.2 | +3.9 | 83.9 | 28 |  |
| fs | 148 | 20.8 | +3.6 | 75.1 | 26 | -2.4 [-6.5, +0.6] |
| mn | 148 | 24.3 | +2.2 | 108.0 | 28 | +1.1 [-3.9, +4.1] |
| msn | 148 | 24.9 | +2.9 | 134.3 | 26 | +1.7 [-1.4, +4.0] |
| fsmn | 148 | 23.7 | +1.3 | 71.1 | 26 | +0.5 [-4.3, +4.4] |
| fsmsn | 148 | 24.4 | +2.1 | 116.5 | 24 | +1.2 [-2.8, +4.3] |

### stacked (n = 404)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 404 | 23.9 | -5.1 | 42.0 | 23 |  |
| fs | 404 | 23.7 | -4.9 | 42.3 | 23 | -0.2 [-2.7, +2.8] |
| mn | 404 | 29.8 | -11.2 | 44.9 | 19 | +5.9 [+1.3, +8.9] |
| msn | 404 | 25.8 | -6.8 | 43.9 | 23 | +1.8 [-1.5, +4.6] |
| fsmn | 404 | 30.2 | -13.4 | 45.3 | 19 | +6.3 [+1.2, +9.8] |
| fsmsn | 404 | 25.8 | -5.2 | 45.9 | 22 | +1.9 [-2.2, +5.9] |

### plate (n = 344)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 344 | 23.0 | -3.2 | 50.3 | 26 |  |
| fs | 344 | 22.0 | -0.9 | 40.2 | 27 | -1.0 [-2.8, +1.0] |
| mn | 344 | 26.0 | -7.4 | 57.8 | 23 | +2.9 [+0.1, +8.1] |
| msn | 344 | 23.6 | -4.2 | 59.1 | 25 | +0.6 [-1.2, +3.8] |
| fsmn | 344 | 26.1 | -9.0 | 44.5 | 23 | +3.1 [+0.1, +8.1] |
| fsmsn | 344 | 23.3 | -3.5 | 56.2 | 26 | +0.3 [-2.3, +3.3] |

### bowl (n = 208)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 208 | 26.6 | -3.1 | 58.0 | 22 |  |
| fs | 208 | 27.3 | -4.3 | 69.1 | 18 | +0.7 [-7.2, +5.3] |
| mn | 208 | 29.9 | -8.9 | 68.5 | 19 | +3.3 [-5.7, +9.5] |
| msn | 208 | 28.9 | -5.4 | 83.1 | 21 | +2.2 [-5.4, +8.3] |
| fsmn | 208 | 32.3 | -8.2 | 65.1 | 18 | +5.7 [-4.5, +15.4] |
| fsmsn | 208 | 31.9 | -4.3 | 79.1 | 16 | +5.2 [-3.8, +12.2] |

### size small (n = 188)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 188 | 32.2 | +1.6 | 92.2 | 23 |  |
| fs | 188 | 28.9 | +6.3 | 86.9 | 21 | -3.3 [-8.4, +3.0] |
| mn | 188 | 39.5 | -3.4 | 112.2 | 18 | +7.3 [-0.1, +18.0] |
| msn | 188 | 33.1 | +1.1 | 131.5 | 22 | +1.0 [-3.8, +7.6] |
| fsmn | 188 | 40.7 | -2.1 | 83.5 | 15 | +8.6 [-0.9, +19.4] |
| fsmsn | 188 | 34.4 | +7.2 | 123.1 | 17 | +2.3 [-2.9, +10.9] |

### size mid (n = 232)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 232 | 22.3 | +4.0 | 33.6 | 22 |  |
| fs | 232 | 21.6 | +2.0 | 33.4 | 23 | -0.8 [-2.7, +1.2] |
| mn | 232 | 23.1 | -0.4 | 36.7 | 21 | +0.8 [-2.2, +3.4] |
| msn | 232 | 23.1 | +2.2 | 36.2 | 22 | +0.7 [-1.8, +2.8] |
| fsmn | 232 | 23.0 | -3.6 | 37.2 | 22 | +0.7 [-2.2, +4.8] |
| fsmsn | 232 | 21.6 | +1.5 | 35.5 | 23 | -0.8 [-3.0, +1.9] |

### size large (n = 132)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 132 | 18.7 | -13.7 | 32.1 | 30 |  |
| fs | 132 | 19.2 | -14.1 | 31.3 | 30 | +0.4 [-3.5, +4.3] |
| mn | 132 | 22.2 | -16.9 | 34.2 | 28 | +3.5 [-0.7, +8.4] |
| msn | 132 | 20.7 | -16.1 | 34.0 | 29 | +2.0 [-1.0, +7.5] |
| fsmn | 132 | 25.1 | -19.5 | 34.1 | 27 | +6.4 [+0.1, +10.4] |
| fsmsn | 132 | 22.1 | -17.9 | 33.3 | 27 | +3.4 [-1.4, +8.7] |

### source=nv3d (n = 300)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 300 | 23.5 | +2.1 | 32.4 | 24 |  |
| fs | 300 | 22.7 | +3.4 | 31.6 | 23 | -0.9 [-3.9, +1.5] |
| mn | 300 | 25.3 | -4.7 | 32.7 | 21 | +1.8 [-2.4, +6.4] |
| msn | 300 | 23.3 | +1.1 | 32.1 | 24 | -0.2 [-3.6, +1.9] |
| fsmn | 300 | 25.8 | -8.8 | 33.3 | 21 | +2.2 [-2.2, +7.7] |
| fsmsn | 300 | 22.7 | +2.1 | 32.0 | 23 | -0.9 [-4.1, +2.2] |

### source=procedural_leaves (n = 23)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 23 | 278.7 | +278.7 | 446.7 | 9 |  |
| fs | 23 | 195.9 | +195.9 | 375.3 | 13 | -82.8 [-348.0, +22.4] |
| mn | 23 | 357.4 | +357.4 | 594.7 | 0 | +78.6 [-169.5, +310.1] |
| msn | 23 | 560.9 | +560.9 | 776.2 | 0 | +282.2 [+27.5, +621.9] |
| fsmn | 23 | 207.5 | +207.5 | 337.3 | 0 | -71.3 [-308.8, +150.1] |
| fsmsn | 23 | 622.2 | +622.2 | 656.4 | 0 | +343.5 [-108.2, +573.9] |

### source=procedural_piece (n = 193)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 193 | 19.4 | -11.4 | 39.4 | 27 |  |
| fs | 193 | 19.1 | -11.9 | 39.9 | 27 | -0.3 [-3.2, +3.5] |
| mn | 193 | 23.7 | -13.7 | 43.0 | 25 | +4.3 [+0.0, +7.8] |
| msn | 193 | 23.1 | -13.1 | 43.0 | 26 | +3.7 [-0.1, +7.8] |
| fsmn | 193 | 24.8 | -14.0 | 43.3 | 25 | +5.4 [-0.7, +8.5] |
| fsmsn | 193 | 23.7 | -13.5 | 43.0 | 25 | +4.3 [-1.6, +8.2] |

### source=procedural_topping (n = 36)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 36 | 30.1 | -1.9 | 49.1 | 22 |  |
| fs | 36 | 38.9 | -2.6 | 67.0 | 19 | +8.8 [-8.8, +42.1] |
| mn | 36 | 47.1 | -0.5 | 64.8 | 19 | +16.9 [+0.6, +36.8] |
| msn | 36 | 31.6 | -2.4 | 51.3 | 25 | +1.5 [-8.4, +13.2] |
| fsmn | 36 | 50.4 | +13.4 | 75.9 | 17 | +20.3 [+1.9, +50.4] |
| fsmsn | 36 | 45.2 | -2.6 | 77.2 | 14 | +15.0 [-5.6, +48.0] |


## 4. Per food class on the dish (scene x GT class name), convention U100 (unmatched = 100 %): 446 classes

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [CI] |
|---|---|---|---|---|---|---|
| default | 446 | 100.0 | -71.3 | 247.2 | 8 |  |
| fs | 446 | 100.0 | -66.6 | 246.1 | 9 | +0.0 [+0.0, +0.0] |
| mn | 446 | 100.0 | -77.7 | 190.4 | 9 | +0.0 [+0.0, +0.0] |
| msn | 446 | 100.0 | -77.7 | 196.1 | 8 | +0.0 [+0.0, +0.0] |
| fsmn | 446 | 100.0 | -68.7 | 187.8 | 10 | +0.0 [+0.0, +0.0] |
| fsmsn | 446 | 100.0 | -68.7 | 194.2 | 9 | +0.0 [+0.0, +0.0] |

GT classes with no same-name pipeline item: default 213 of 446, fs 209 of 446, mn 213 of 446, msn 213 of 446, fsmn 209 of 446, fsmsn 209 of 446

## 5. Scene total volume (174 scenes; all pipeline items vs scored GT total)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [CI] |
|---|---|---|---|---|---|---|
| default | 174 | 15.2 | -3.5 | 25.7 | 35 |  |
| fs | 174 | 15.0 | -3.8 | 23.7 | 36 | -0.2 [-1.7, +1.1] |
| mn | 174 | 16.2 | -4.8 | 24.8 | 33 | +0.9 [-0.5, +2.7] |
| msn | 174 | 15.8 | -3.7 | 25.9 | 34 | +0.5 [-0.2, +2.3] |
| fsmn | 174 | 16.4 | -4.5 | 23.1 | 33 | +1.2 [-0.8, +3.0] |
| fsmsn | 174 | 16.3 | -3.8 | 24.1 | 33 | +1.1 [-0.4, +2.8] |
