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

## 3. Paired per-GT-item error, convention D (unmatched dropped): 541 GT items in 174 scenes

### all (n = 541)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 541 | 23.5 | -1.9 | 52.5 | 25 |  |
| fs | 541 | 23.2 | -1.7 | 50.4 | 24 | -0.3 [-2.7, +1.5] |
| mn | 541 | 26.7 | -6.9 | 61.1 | 22 | +3.2 [+0.3, +7.1] |
| msn | 541 | 25.1 | -4.3 | 67.8 | 24 | +1.6 [-1.0, +3.8] |
| fsmn | 541 | 26.4 | -8.3 | 51.3 | 21 | +3.0 [+0.2, +7.2] |
| fsmsn | 541 | 24.1 | -3.5 | 64.2 | 23 | +0.6 [-1.8, +4.1] |

### isolated (n = 147)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 147 | 22.9 | +4.3 | 83.8 | 28 |  |
| fs | 147 | 20.3 | +4.3 | 75.0 | 27 | -2.6 [-6.5, +0.6] |
| mn | 147 | 23.9 | +2.3 | 108.0 | 28 | +0.9 [-4.0, +4.0] |
| msn | 147 | 24.6 | +3.6 | 134.5 | 26 | +1.7 [-1.3, +3.9] |
| fsmn | 147 | 23.4 | +1.5 | 71.0 | 26 | +0.5 [-4.3, +4.3] |
| fsmsn | 147 | 24.1 | +2.2 | 116.6 | 24 | +1.1 [-2.8, +4.1] |

### stacked (n = 394)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 394 | 23.6 | -4.5 | 40.9 | 24 |  |
| fs | 394 | 23.6 | -4.2 | 41.3 | 23 | +0.0 [-2.5, +2.7] |
| mn | 394 | 29.1 | -10.5 | 43.7 | 20 | +5.5 [+1.0, +8.9] |
| msn | 394 | 25.3 | -6.6 | 42.9 | 23 | +1.7 [-1.6, +4.6] |
| fsmn | 394 | 28.8 | -11.9 | 44.0 | 20 | +5.2 [+1.0, +9.4] |
| fsmsn | 394 | 24.2 | -4.8 | 44.6 | 22 | +0.6 [-2.2, +5.4] |

### plate (n = 338)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 338 | 22.2 | -0.9 | 49.6 | 26 |  |
| fs | 338 | 21.6 | -0.6 | 39.5 | 28 | -0.6 [-2.9, +1.1] |
| mn | 338 | 25.5 | -6.8 | 57.0 | 24 | +3.3 [+0.0, +7.6] |
| msn | 338 | 23.5 | -3.7 | 58.7 | 26 | +1.3 [-1.2, +3.7] |
| fsmn | 338 | 25.8 | -8.7 | 43.5 | 23 | +3.6 [+0.0, +7.5] |
| fsmsn | 338 | 22.4 | -3.2 | 55.5 | 26 | +0.2 [-2.3, +3.1] |

### bowl (n = 203)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 203 | 25.3 | -1.9 | 57.3 | 22 |  |
| fs | 203 | 25.7 | -3.4 | 68.7 | 19 | +0.3 [-6.8, +5.4] |
| mn | 203 | 29.8 | -7.8 | 68.0 | 19 | +4.5 [-5.6, +9.4] |
| msn | 203 | 27.1 | -4.7 | 82.9 | 21 | +1.8 [-5.4, +8.1] |
| fsmn | 203 | 29.9 | -4.6 | 64.2 | 19 | +4.5 [-4.5, +14.9] |
| fsmsn | 203 | 28.9 | -3.7 | 78.6 | 17 | +3.6 [-3.5, +12.0] |

### size small (n = 178)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 178 | 28.9 | +4.1 | 92.6 | 24 |  |
| fs | 178 | 27.6 | +8.7 | 87.1 | 22 | -1.3 [-8.2, +3.9] |
| mn | 178 | 35.9 | -1.1 | 113.3 | 19 | +6.9 [-0.6, +16.8] |
| msn | 178 | 30.1 | +4.5 | 134.1 | 23 | +1.1 [-3.9, +6.6] |
| fsmn | 178 | 36.6 | -0.6 | 82.7 | 16 | +7.7 [-1.4, +17.7] |
| fsmsn | 178 | 31.8 | +9.1 | 124.6 | 18 | +2.8 [-3.2, +9.1] |

### size mid (n = 231)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 231 | 21.7 | +4.4 | 33.3 | 23 |  |
| fs | 231 | 21.6 | +2.2 | 33.1 | 23 | -0.2 [-2.7, +1.2] |
| mn | 231 | 23.1 | -0.1 | 36.4 | 21 | +1.4 [-2.2, +3.3] |
| msn | 231 | 23.0 | +2.3 | 36.0 | 22 | +1.2 [-1.8, +2.7] |
| fsmn | 231 | 22.9 | -3.5 | 36.9 | 23 | +1.2 [-2.2, +4.6] |
| fsmsn | 231 | 21.6 | +1.6 | 35.2 | 23 | -0.2 [-3.0, +1.9] |

### size large (n = 132)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 132 | 18.7 | -13.7 | 32.1 | 30 |  |
| fs | 132 | 19.2 | -14.1 | 31.3 | 30 | +0.4 [-3.5, +4.3] |
| mn | 132 | 22.2 | -16.9 | 34.2 | 28 | +3.5 [-0.7, +8.4] |
| msn | 132 | 20.7 | -16.1 | 34.0 | 29 | +2.0 [-1.0, +7.5] |
| fsmn | 132 | 25.1 | -19.5 | 34.1 | 27 | +6.4 [+0.1, +10.4] |
| fsmsn | 132 | 22.1 | -17.9 | 33.3 | 27 | +3.4 [-1.4, +8.7] |

### source=nv3d (n = 295)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 295 | 23.5 | +2.3 | 31.8 | 24 |  |
| fs | 295 | 22.4 | +5.6 | 31.0 | 23 | -1.1 [-3.7, +1.5] |
| mn | 295 | 24.4 | -3.6 | 31.8 | 22 | +0.9 [-2.5, +5.8] |
| msn | 295 | 22.2 | +2.1 | 31.4 | 24 | -1.3 [-3.5, +1.8] |
| fsmn | 295 | 25.1 | -7.5 | 32.2 | 21 | +1.7 [-2.3, +7.1] |
| fsmsn | 295 | 22.3 | +2.8 | 30.9 | 23 | -1.2 [-4.1, +1.9] |

### source=procedural_leaves (n = 23)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 23 | 278.7 | +278.7 | 446.7 | 9 |  |
| fs | 23 | 195.9 | +195.9 | 375.3 | 13 | -82.8 [-348.0, +22.4] |
| mn | 23 | 357.4 | +357.4 | 594.7 | 0 | +78.6 [-169.5, +310.1] |
| msn | 23 | 560.9 | +560.9 | 776.2 | 0 | +282.2 [+27.5, +621.9] |
| fsmn | 23 | 207.5 | +207.5 | 337.3 | 0 | -71.3 [-308.8, +150.1] |
| fsmsn | 23 | 622.2 | +622.2 | 656.4 | 0 | +343.5 [-108.2, +573.9] |

### source=procedural_piece (n = 191)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 191 | 19.3 | -10.6 | 38.7 | 27 |  |
| fs | 191 | 19.0 | -11.7 | 39.3 | 28 | -0.3 [-3.2, +3.3] |
| mn | 191 | 23.1 | -13.5 | 42.4 | 25 | +3.8 [+0.0, +7.8] |
| msn | 191 | 23.0 | -12.9 | 42.4 | 26 | +3.7 [-0.2, +7.8] |
| fsmn | 191 | 24.7 | -13.9 | 42.8 | 25 | +5.4 [-0.6, +8.5] |
| fsmsn | 191 | 22.4 | -13.4 | 42.5 | 25 | +3.1 [-1.5, +8.1] |

### source=procedural_topping (n = 32)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 32 | 27.3 | +0.2 | 42.7 | 25 |  |
| fs | 32 | 30.2 | +1.3 | 63.1 | 22 | +2.8 [-8.7, +31.0] |
| mn | 32 | 39.0 | +4.6 | 60.4 | 22 | +11.7 [+1.1, +33.2] |
| msn | 32 | 28.4 | +0.2 | 45.2 | 28 | +1.1 [-6.7, +12.0] |
| fsmn | 32 | 46.5 | +28.9 | 72.9 | 19 | +19.1 [-0.3, +42.4] |
| fsmsn | 32 | 35.0 | +5.1 | 74.6 | 16 | +7.7 [-5.4, +36.9] |


## 4. Per food class on the dish (scene x GT class name), convention D (unmatched dropped): 230 classes

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [CI] |
|---|---|---|---|---|---|---|
| default | 230 | 41.0 | +11.7 | 386.6 | 14 |  |
| fs | 230 | 35.7 | +10.3 | 383.7 | 17 | -5.3 [-14.0, +0.0] |
| mn | 230 | 36.0 | +5.0 | 276.5 | 17 | -5.0 [-15.7, +0.0] |
| msn | 230 | 37.1 | +5.2 | 287.5 | 16 | -3.9 [-13.9, +0.1] |
| fsmn | 230 | 35.2 | +1.0 | 270.7 | 19 | -5.8 [-19.2, +0.7] |
| fsmsn | 230 | 35.0 | +2.1 | 283.1 | 18 | -5.9 [-20.0, +0.1] |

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

## 6. Strict per-item metric (no oracle allocation): each kept item scored in full against ONE GT item, the others it covers are missed (100 %); group-sum = per kept item vs the sum

| set | scored GT items | old: proportional share, median APE | strict, missed = 100 % | strict, predicted items only | group-sum (per kept item) | group-sum, unmatched = 100 % | % GT items missed |
|---|---|---|---|---|---|---|---|
| default | 552 | 23.5 [20.0, 27.5] | 44.2 [38.0, 54.9] | 27.6 [23.9, 34.5] | 23.8 [21.2, 27.4] | 25.1 [21.5, 27.8] | 23.9 (22.3 blob) |
| fs | 552 | 23.4 [19.4, 26.3] | 42.3 [34.6, 50.6] | 27.6 [23.6, 31.6] | 23.8 [20.8, 27.2] | 24.3 [21.5, 27.8] | 22.3 (21.0 blob) |
| mn | 552 | 26.8 [23.6, 30.1] | 34.3 [29.8, 37.9] | 29.7 [25.6, 33.5] | 27.5 [23.8, 30.5] | 28.9 [24.6, 31.2] | 9.2 (7.4 blob) |
| msn | 552 | 25.1 [21.0, 27.8] | 40.5 [35.4, 48.3] | 29.6 [25.1, 34.6] | 25.6 [22.0, 29.0] | 26.0 [23.3, 29.9] | 18.3 (16.7 blob) |
| fsmn | 552 | 26.6 [23.7, 30.9] | 31.4 [26.7, 35.8] | 28.1 [25.0, 31.6] | 26.8 [24.4, 30.9] | 28.0 [25.1, 31.4] | 6.9 (5.3 blob) |
| fsmsn | 552 | 24.7 [21.5, 28.8] | 38.2 [32.2, 45.3] | 29.1 [24.8, 33.5] | 25.5 [22.0, 29.3] | 25.9 [22.4, 30.6] | 16.3 (14.9 blob) |
