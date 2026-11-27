# samlift report: runs /tmp/sl/runs, variants ['default', 'mn', 'sp_mn', 'sp_mi', 'sp_mig', 'sp_msn'], sets ['gtrain', 'gval', 'v3train', 'v3val']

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


Scenes with a result per variant: default 174, mn 174, sp_mn 174, sp_mi 174, sp_mig 174, sp_msn 174. Paired tables use the scenes/items present in every variant.

## 1. Matching and failures (all scenes of each variant)

| variant | scenes | GT items scored | matched alone | in merged groups | merge-lost | matched (docs) | dropped | no lifted pts | other | split | kept items | orphans (n / mL) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| default | 174 | 552 | 329 | 214 (91 groups) | 123 | 420 | 2 | 7 | 0 | n/a | 449 | 29 / 326 |
| mn | 174 | 552 | 463 | 79 (38 groups) | 41 | 501 | 2 | 8 | 0 | n/a | 633 | 132 / 1075 |
| sp_mn | 174 | 552 | 508 | 35 (17 groups) | 18 | 525 | 1 | 8 | 0 | n/a | 1139 | 614 / 7367 |
| sp_mi | 174 | 552 | 349 | 195 (84 groups) | 111 | 433 | 1 | 7 | 0 | n/a | 529 | 96 / 1824 |
| sp_mig | 174 | 552 | 377 | 167 (74 groups) | 93 | 451 | 1 | 7 | 0 | n/a | 551 | 100 / 1855 |
| sp_msn | 174 | 552 | 342 | 201 (90 groups) | 111 | 432 | 2 | 7 | 0 | n/a | 522 | 90 / 1540 |

## 2. Per-item error (unpaired; each variant on its own items)

| variant | convention | n rows | median APE | median signed | mean APE | share APE < 10 % |
|---|---|---|---|---|---|---|
| default | D: matched items only | 420 | 23.8 | -3.7 | 57.1 | 24 |
| default | U100: unmatched = 100 % | 429 | 25.1 | -4.5 | 58.0 | 23 |
| mn | D: matched items only | 501 | 27.5 | -6.9 | 62.9 | 22 |
| mn | U100: unmatched = 100 % | 511 | 28.9 | -7.9 | 63.7 | 22 |
| sp_mn | D: matched items only | 525 | 44.2 | -29.8 | 72.8 | 13 |
| sp_mn | U100: unmatched = 100 % | 534 | 45.1 | -30.9 | 73.2 | 13 |
| sp_mi | D: matched items only | 433 | 27.5 | -4.8 | 68.3 | 20 |
| sp_mi | U100: unmatched = 100 % | 441 | 28.6 | -6.2 | 68.9 | 20 |
| sp_mig | D: matched items only | 451 | 28.9 | -6.9 | 74.6 | 19 |
| sp_mig | U100: unmatched = 100 % | 459 | 30.4 | -7.4 | 75.0 | 19 |
| sp_msn | D: matched items only | 432 | 27.5 | -4.9 | 82.4 | 21 |
| sp_msn | U100: unmatched = 100 % | 441 | 28.7 | -6.2 | 82.7 | 21 |

## 3. Paired per-GT-item error, convention D (unmatched dropped): 541 GT items in 174 scenes

### all (n = 541)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 541 | 23.5 | -1.9 | 52.4 | 25 |  |
| mn | 541 | 26.7 | -6.9 | 61.1 | 22 | +3.2 [+0.3, +7.2] |
| sp_mn | 541 | 43.9 | -29.4 | 71.9 | 14 | +20.5 [+15.8, +25.8] |
| sp_mi | 541 | 26.3 | -4.3 | 61.5 | 21 | +2.8 [+0.5, +6.0] |
| sp_mig | 541 | 27.5 | -4.8 | 68.3 | 19 | +4.0 [+1.1, +8.7] |
| sp_msn | 541 | 25.6 | -4.3 | 72.9 | 22 | +2.2 [-0.3, +5.8] |

### isolated (n = 147)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 147 | 22.9 | +4.3 | 83.8 | 28 |  |
| mn | 147 | 23.9 | +2.3 | 108.0 | 28 | +0.9 [-4.0, +4.0] |
| sp_mn | 147 | 38.6 | -12.8 | 108.4 | 18 | +15.7 [+5.2, +24.5] |
| sp_mi | 147 | 28.9 | +3.2 | 106.5 | 25 | +6.0 [-0.1, +11.4] |
| sp_mig | 147 | 28.9 | +2.3 | 109.6 | 24 | +6.0 [+0.3, +11.4] |
| sp_msn | 147 | 26.0 | +3.6 | 138.2 | 23 | +3.1 [+0.3, +10.8] |

### stacked (n = 394)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 394 | 23.6 | -4.5 | 40.8 | 24 |  |
| mn | 394 | 29.1 | -10.5 | 43.6 | 20 | +5.5 [+1.0, +8.9] |
| sp_mn | 394 | 45.2 | -34.6 | 58.3 | 12 | +21.6 [+16.2, +28.6] |
| sp_mi | 394 | 26.3 | -6.4 | 44.7 | 19 | +2.6 [-0.2, +6.0] |
| sp_mig | 394 | 27.5 | -7.4 | 52.9 | 18 | +3.9 [+0.4, +9.1] |
| sp_msn | 394 | 25.6 | -6.2 | 48.5 | 21 | +1.9 [-1.3, +6.4] |

### plate (n = 337)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 337 | 22.2 | -0.7 | 49.6 | 26 |  |
| mn | 337 | 25.3 | -6.8 | 57.0 | 24 | +3.2 [+0.0, +7.6] |
| sp_mn | 337 | 43.0 | -33.6 | 68.1 | 14 | +20.8 [+14.6, +26.0] |
| sp_mi | 337 | 25.6 | -4.4 | 54.7 | 23 | +3.5 [+0.1, +7.1] |
| sp_mig | 337 | 26.8 | -5.0 | 57.9 | 20 | +4.6 [+1.1, +10.5] |
| sp_msn | 337 | 24.7 | -3.5 | 61.8 | 24 | +2.5 [-0.4, +6.6] |

### bowl (n = 204)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 204 | 26.0 | -1.9 | 57.2 | 22 |  |
| mn | 204 | 29.8 | -7.9 | 67.9 | 19 | +3.9 [-5.6, +9.4] |
| sp_mn | 204 | 48.3 | -20.9 | 78.2 | 15 | +22.3 [+10.5, +29.5] |
| sp_mi | 204 | 28.3 | -2.0 | 72.6 | 17 | +2.4 [-5.8, +8.3] |
| sp_mig | 204 | 28.3 | -3.5 | 85.5 | 18 | +2.4 [-6.0, +10.0] |
| sp_msn | 204 | 28.3 | -6.4 | 91.2 | 18 | +2.4 [-6.9, +10.2] |

### size small (n = 178)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 178 | 28.9 | +4.1 | 92.4 | 24 |  |
| mn | 178 | 35.9 | -1.1 | 113.0 | 19 | +6.9 [-0.5, +16.3] |
| sp_mn | 178 | 53.8 | -18.5 | 125.1 | 12 | +24.9 [+12.8, +33.6] |
| sp_mi | 178 | 34.4 | +8.8 | 115.8 | 20 | +5.5 [-1.5, +11.2] |
| sp_mig | 178 | 35.2 | +8.9 | 132.4 | 19 | +6.3 [-1.5, +13.3] |
| sp_msn | 178 | 30.8 | +8.8 | 146.9 | 20 | +1.9 [-6.0, +9.7] |

### size mid (n = 231)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 231 | 21.7 | +4.4 | 33.3 | 23 |  |
| mn | 231 | 23.1 | -0.1 | 36.4 | 21 | +1.4 [-2.2, +3.3] |
| sp_mn | 231 | 39.4 | -32.2 | 47.5 | 14 | +17.7 [+9.9, +24.6] |
| sp_mi | 231 | 23.8 | +1.1 | 34.9 | 19 | +2.0 [-0.7, +4.6] |
| sp_mig | 231 | 25.0 | -0.8 | 37.6 | 15 | +3.3 [+0.0, +6.7] |
| sp_msn | 231 | 23.7 | +3.2 | 36.8 | 22 | +1.9 [-1.3, +4.5] |

### size large (n = 132)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 132 | 18.7 | -13.7 | 32.1 | 30 |  |
| mn | 132 | 22.2 | -16.9 | 34.2 | 28 | +3.5 [-0.7, +8.4] |
| sp_mn | 132 | 43.0 | -35.1 | 43.0 | 17 | +24.3 [+11.4, +29.3] |
| sp_mi | 132 | 25.9 | -17.3 | 34.6 | 26 | +7.2 [+1.1, +11.0] |
| sp_mig | 132 | 27.3 | -18.6 | 35.7 | 27 | +8.6 [+1.8, +14.8] |
| sp_msn | 132 | 26.4 | -20.9 | 36.4 | 24 | +7.7 [+1.4, +14.1] |

### source=nv3d (n = 295)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 295 | 23.5 | +2.3 | 31.6 | 24 |  |
| mn | 295 | 24.4 | -3.6 | 31.6 | 22 | +0.9 [-2.5, +5.9] |
| sp_mn | 295 | 46.8 | -43.0 | 46.0 | 11 | +23.3 [+16.8, +29.9] |
| sp_mi | 295 | 25.5 | +1.1 | 33.8 | 19 | +2.0 [-0.6, +6.0] |
| sp_mig | 295 | 25.5 | +1.7 | 33.9 | 17 | +2.0 [-1.0, +7.4] |
| sp_msn | 295 | 24.1 | +2.7 | 33.5 | 23 | +0.6 [-2.8, +4.0] |

### source=procedural_leaves (n = 23)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 23 | 278.7 | +278.7 | 446.7 | 9 |  |
| mn | 23 | 357.4 | +357.4 | 594.7 | 0 | +78.6 [-169.5, +310.1] |
| sp_mn | 23 | 404.2 | +404.2 | 566.8 | 0 | +125.5 [-133.6, +371.2] |
| sp_mi | 23 | 484.2 | +484.2 | 580.7 | 4 | +205.5 [+0.0, +432.4] |
| sp_mig | 23 | 560.6 | +560.6 | 605.8 | 4 | +281.9 [+10.4, +468.8] |
| sp_msn | 23 | 670.8 | +670.8 | 796.7 | 0 | +392.1 [+39.0, +675.8] |

### source=procedural_piece (n = 191)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 191 | 19.3 | -10.6 | 38.7 | 27 |  |
| mn | 191 | 23.1 | -13.5 | 42.4 | 25 | +3.8 [+0.0, +7.8] |
| sp_mn | 191 | 30.8 | -20.1 | 45.6 | 20 | +11.5 [+4.3, +18.9] |
| sp_mi | 191 | 23.7 | -12.8 | 38.8 | 26 | +4.4 [+0.0, +8.5] |
| sp_mig | 191 | 26.0 | -14.8 | 42.0 | 25 | +6.7 [+1.1, +11.3] |
| sp_msn | 191 | 26.0 | -15.4 | 43.2 | 23 | +6.7 [+2.1, +11.4] |

### source=procedural_topping (n = 32)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 32 | 27.3 | +0.2 | 42.7 | 25 |  |
| mn | 32 | 39.0 | +4.6 | 60.4 | 22 | +11.7 [+1.1, +33.2] |
| sp_mn | 32 | 57.5 | +34.0 | 112.4 | 16 | +30.2 [+6.7, +55.1] |
| sp_mi | 32 | 39.8 | +28.0 | 78.1 | 22 | +12.5 [-0.5, +36.3] |
| sp_mig | 32 | 46.6 | +34.4 | 155.5 | 19 | +19.3 [+7.0, +44.6] |
| sp_msn | 32 | 32.1 | +1.5 | 93.5 | 22 | +4.8 [-6.9, +24.8] |


## 4. Per food class on the dish (scene x GT class name), convention D (unmatched dropped): 232 classes

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [CI] |
|---|---|---|---|---|---|---|
| default | 232 | 39.4 | +11.1 | 383.3 | 15 |  |
| mn | 232 | 35.3 | +5.0 | 274.1 | 17 | -4.2 [-15.5, +0.1] |
| sp_mn | 232 | 40.7 | -5.0 | 265.4 | 17 | +1.3 [-10.5, +7.9] |
| sp_mi | 232 | 47.9 | +12.9 | 373.1 | 15 | +8.5 [-1.3, +14.8] |
| sp_mig | 232 | 40.3 | +6.9 | 356.3 | 16 | +0.9 [-8.1, +8.7] |
| sp_msn | 232 | 39.0 | +4.4 | 286.8 | 19 | -0.4 [-10.3, +7.9] |

GT classes with no same-name pipeline item: default 213 of 446, mn 213 of 446, sp_mn 209 of 446, sp_mi 209 of 446, sp_mig 209 of 446, sp_msn 209 of 446

## 5. Scene total volume (174 scenes; all pipeline items vs scored GT total)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [CI] |
|---|---|---|---|---|---|---|
| default | 174 | 15.2 | -3.5 | 25.7 | 35 |  |
| mn | 174 | 16.2 | -4.8 | 24.8 | 33 | +0.9 [-0.5, +2.7] |
| sp_mn | 174 | 18.2 | -12.5 | 25.8 | 28 | +3.0 [-0.0, +6.3] |
| sp_mi | 174 | 15.8 | -4.0 | 25.7 | 33 | +0.5 [-0.8, +2.2] |
| sp_mig | 174 | 15.9 | -4.0 | 25.6 | 32 | +0.7 [-0.5, +2.6] |
| sp_msn | 174 | 16.8 | -4.4 | 26.5 | 30 | +1.6 [+0.1, +4.0] |
