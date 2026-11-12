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

## 3. Paired per-GT-item error, convention U100 (unmatched = 100 %): 552 GT items in 174 scenes

### all (n = 552)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 552 | 23.8 | -3.2 | 53.2 | 24 |  |
| mn | 552 | 27.8 | -8.0 | 61.8 | 22 | +4.0 [+0.4, +7.5] |
| sp_mn | 552 | 44.8 | -30.3 | 72.4 | 14 | +21.0 [+16.1, +26.5] |
| sp_mi | 552 | 27.0 | -4.4 | 62.0 | 20 | +3.2 [+0.4, +6.2] |
| sp_mig | 552 | 28.3 | -6.4 | 68.7 | 19 | +4.6 [+1.0, +8.9] |
| sp_msn | 552 | 26.2 | -4.5 | 73.3 | 21 | +2.4 [-0.5, +6.1] |

### isolated (n = 148)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 148 | 23.2 | +3.9 | 83.9 | 28 |  |
| mn | 148 | 24.3 | +2.2 | 108.0 | 28 | +1.1 [-3.9, +4.1] |
| sp_mn | 148 | 39.0 | -13.3 | 108.3 | 18 | +15.8 [+5.3, +24.7] |
| sp_mi | 148 | 29.4 | +3.2 | 106.4 | 25 | +6.2 [-0.1, +11.6] |
| sp_mig | 148 | 29.4 | +2.0 | 109.5 | 24 | +6.2 [+0.3, +11.6] |
| sp_msn | 148 | 26.1 | +2.9 | 137.9 | 23 | +2.9 [+0.3, +11.1] |

### stacked (n = 404)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 404 | 23.9 | -5.1 | 42.0 | 23 |  |
| mn | 404 | 29.8 | -11.2 | 44.9 | 19 | +5.9 [+1.3, +8.9] |
| sp_mn | 404 | 46.9 | -36.6 | 59.3 | 12 | +23.0 [+16.4, +29.1] |
| sp_mi | 404 | 26.9 | -6.8 | 45.8 | 19 | +3.0 [-0.5, +5.9] |
| sp_mig | 404 | 28.3 | -8.2 | 53.8 | 17 | +4.4 [+0.3, +9.2] |
| sp_msn | 404 | 26.3 | -6.6 | 49.6 | 21 | +2.3 [-1.7, +6.3] |

### plate (n = 344)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 344 | 23.0 | -3.2 | 50.3 | 26 |  |
| mn | 344 | 26.0 | -7.4 | 57.8 | 23 | +2.9 [+0.1, +8.1] |
| sp_mn | 344 | 43.9 | -35.0 | 68.7 | 13 | +20.9 [+15.0, +26.9] |
| sp_mi | 344 | 25.9 | -4.4 | 55.3 | 23 | +2.9 [+0.1, +7.4] |
| sp_mig | 344 | 27.4 | -6.8 | 58.4 | 19 | +4.3 [+1.1, +10.6] |
| sp_msn | 344 | 25.3 | -3.9 | 62.4 | 24 | +2.3 [-0.5, +6.8] |

### bowl (n = 208)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 208 | 26.6 | -3.1 | 58.0 | 22 |  |
| mn | 208 | 29.9 | -8.9 | 68.5 | 19 | +3.3 [-5.7, +9.5] |
| sp_mn | 208 | 48.9 | -22.2 | 78.6 | 14 | +22.3 [+10.7, +29.4] |
| sp_mi | 208 | 28.7 | -4.7 | 73.1 | 16 | +2.1 [-6.1, +8.4] |
| sp_mig | 208 | 28.7 | -5.3 | 85.8 | 18 | +2.1 [-6.7, +10.4] |
| sp_msn | 208 | 28.5 | -6.6 | 91.4 | 17 | +1.9 [-7.3, +10.6] |

### size small (n = 188)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 188 | 32.2 | +1.6 | 92.2 | 23 |  |
| mn | 188 | 39.5 | -3.4 | 112.2 | 18 | +7.3 [-0.1, +18.0] |
| sp_mn | 188 | 56.6 | -26.0 | 123.6 | 11 | +24.4 [+13.2, +34.0] |
| sp_mi | 188 | 36.2 | +7.8 | 114.4 | 19 | +4.1 [-1.5, +12.6] |
| sp_mig | 188 | 37.3 | +8.1 | 130.1 | 18 | +5.1 [-1.4, +15.8] |
| sp_msn | 188 | 33.6 | +1.5 | 143.9 | 19 | +1.4 [-6.2, +11.4] |

### size mid (n = 232)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 232 | 22.3 | +4.0 | 33.6 | 22 |  |
| mn | 232 | 23.1 | -0.4 | 36.7 | 21 | +0.8 [-2.2, +3.4] |
| sp_mn | 232 | 39.6 | -32.5 | 47.7 | 14 | +17.3 [+10.1, +24.6] |
| sp_mi | 232 | 23.8 | +0.7 | 35.2 | 19 | +1.5 [-0.7, +4.6] |
| sp_mig | 232 | 25.1 | -1.2 | 37.8 | 15 | +2.7 [+0.0, +6.8] |
| sp_msn | 232 | 23.7 | +3.1 | 37.1 | 22 | +1.3 [-1.3, +4.5] |

### size large (n = 132)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 132 | 18.7 | -13.7 | 32.1 | 30 |  |
| mn | 132 | 22.2 | -16.9 | 34.2 | 28 | +3.5 [-0.7, +8.4] |
| sp_mn | 132 | 43.0 | -35.1 | 43.0 | 17 | +24.3 [+11.4, +29.3] |
| sp_mi | 132 | 25.9 | -17.3 | 34.6 | 26 | +7.2 [+1.1, +11.0] |
| sp_mig | 132 | 27.3 | -18.6 | 35.7 | 27 | +8.6 [+1.8, +14.8] |
| sp_msn | 132 | 26.4 | -20.9 | 36.4 | 24 | +7.7 [+1.4, +14.1] |

### source=nv3d (n = 300)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 300 | 23.5 | +2.1 | 32.4 | 24 |  |
| mn | 300 | 25.3 | -4.7 | 32.7 | 21 | +1.8 [-2.4, +6.4] |
| sp_mn | 300 | 47.9 | -44.0 | 46.8 | 11 | +24.3 [+16.9, +30.9] |
| sp_mi | 300 | 25.9 | +0.1 | 34.6 | 19 | +2.3 [-0.8, +6.2] |
| sp_mig | 300 | 25.7 | +0.9 | 34.7 | 17 | +2.1 [-1.0, +7.6] |
| sp_msn | 300 | 24.1 | +1.8 | 34.3 | 22 | +0.5 [-3.1, +4.1] |

### source=procedural_leaves (n = 23)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 23 | 278.7 | +278.7 | 446.7 | 9 |  |
| mn | 23 | 357.4 | +357.4 | 594.7 | 0 | +78.6 [-169.5, +310.1] |
| sp_mn | 23 | 404.2 | +404.2 | 566.8 | 0 | +125.5 [-133.6, +371.2] |
| sp_mi | 23 | 484.2 | +484.2 | 580.7 | 4 | +205.5 [+0.0, +432.4] |
| sp_mig | 23 | 560.6 | +560.6 | 605.8 | 4 | +281.9 [+10.4, +468.8] |
| sp_msn | 23 | 670.8 | +670.8 | 796.7 | 0 | +392.1 [+39.0, +675.8] |

### source=procedural_piece (n = 193)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 193 | 19.4 | -11.4 | 39.4 | 27 |  |
| mn | 193 | 23.7 | -13.7 | 43.0 | 25 | +4.3 [+0.0, +7.8] |
| sp_mn | 193 | 30.8 | -20.9 | 46.1 | 20 | +11.5 [+4.5, +19.3] |
| sp_mi | 193 | 24.2 | -13.1 | 39.4 | 25 | +4.8 [+0.0, +8.5] |
| sp_mig | 193 | 26.0 | -15.0 | 42.6 | 24 | +6.6 [+1.1, +11.3] |
| sp_msn | 193 | 26.2 | -16.6 | 43.8 | 23 | +6.8 [+2.1, +11.4] |

### source=procedural_topping (n = 36)

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [95 % CI] |
|---|---|---|---|---|---|---|
| default | 36 | 30.1 | -1.9 | 49.1 | 22 |  |
| mn | 36 | 47.1 | -0.5 | 64.8 | 19 | +16.9 [+0.6, +36.8] |
| sp_mn | 36 | 66.2 | +15.8 | 111.0 | 14 | +36.0 [+7.1, +60.1] |
| sp_mi | 36 | 47.9 | +23.5 | 80.5 | 19 | +17.7 [+0.1, +47.7] |
| sp_mig | 36 | 55.9 | +18.2 | 149.3 | 17 | +25.8 [+7.1, +54.8] |
| sp_msn | 36 | 33.6 | -5.2 | 94.2 | 19 | +3.5 [-7.2, +35.2] |


## 4. Per food class on the dish (scene x GT class name), convention U100 (unmatched = 100 %): 446 classes

| variant | n | median APE | median signed | mean APE | <10 % | change vs default [CI] |
|---|---|---|---|---|---|---|
| default | 446 | 100.0 | -71.3 | 247.2 | 8 |  |
| mn | 446 | 100.0 | -77.7 | 190.4 | 9 | +0.0 [+0.0, +0.0] |
| sp_mn | 446 | 100.0 | -74.4 | 185.6 | 9 | +0.0 [+0.0, +0.0] |
| sp_mi | 446 | 100.0 | -69.1 | 241.6 | 8 | +0.0 [+0.0, +0.0] |
| sp_mig | 446 | 100.0 | -69.1 | 232.8 | 8 | +0.0 [+0.0, +0.0] |
| sp_msn | 446 | 100.0 | -71.9 | 196.7 | 10 | +0.0 [+0.0, +0.0] |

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
