# samlift report: runs /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/sam3_lora/e2c/r5_seed1/dev/runs, variants ['lora'], sets ['gtrain', 'gval', 'v3train', 'v3val']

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


Scenes with a result per variant: lora 174. Paired tables use the scenes/items present in every variant.

## 1. Matching and failures (all scenes of each variant)

| variant | scenes | GT items scored | matched alone | in merged groups | merge-lost | matched (docs) | dropped | no lifted pts | other | split | kept items | orphans (n / mL) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| lora | 174 | 552 | 525 | 16 (8 groups) | 8 | 533 | 5 | 6 | 0 | n/a | 612 | 79 / 552 |

## 2. Per-item error (unpaired; each variant on its own items)

| variant | convention | n rows | median APE | median signed | mean APE | share APE < 10 % |
|---|---|---|---|---|---|---|
| lora | D: matched items only | 533 | 27.1 | -8.0 | 82.7 | 22 |
| lora | U100: unmatched = 100 % | 544 | 28.0 | -9.1 | 83.1 | 21 |

## 3. Paired per-GT-item error, convention D (unmatched dropped): 541 GT items in 174 scenes

### all (n = 541)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 541 | 27.7 | -8.5 | 83.3 | 21 |  |

### isolated (n = 147)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 147 | 24.2 | +1.2 | 158.2 | 27 |  |

### stacked (n = 394)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 394 | 28.1 | -12.0 | 55.3 | 19 |  |

### plate (n = 338)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 338 | 24.8 | -8.5 | 76.4 | 25 |  |

### bowl (n = 203)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 203 | 31.4 | -9.9 | 94.7 | 16 |  |

### size small (n = 178)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 178 | 46.6 | +3.7 | 181.6 | 13 |  |

### size mid (n = 231)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 231 | 20.3 | -4.9 | 35.4 | 26 |  |

### size large (n = 132)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 132 | 24.4 | -19.1 | 34.4 | 24 |  |

### source=nv3d (n = 295)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 295 | 25.1 | -9.9 | 32.6 | 22 |  |

### source=procedural_leaves (n = 23)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 23 | 904.2 | +904.2 | 1020.4 | 0 |  |

### source=procedural_piece (n = 191)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 191 | 19.2 | -14.2 | 41.6 | 26 |  |

### source=procedural_topping (n = 32)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 32 | 73.1 | +63.7 | 125.5 | 6 |  |


## 4. Per food class on the dish (scene x GT class name), convention D (unmatched dropped): 428 classes

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [CI] |
|---|---|---|---|---|---|---|
| lora | 428 | 24.9 | -5.8 | 98.8 | 23 |  |

GT classes with no same-name pipeline item: lora 18 of 446

## 5. Scene total volume (174 scenes; all pipeline items vs scored GT total)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [CI] |
|---|---|---|---|---|---|---|
| lora | 174 | 16.6 | -5.5 | 23.3 | 33 |  |

## 6. Strict per-item metric (no oracle allocation): each kept item scored in full against ONE GT item, the others it covers are missed (100 %); group-sum = per kept item vs the sum

| set | scored GT items | old: proportional share, median APE | strict, missed = 100 % | strict, predicted items only | group-sum (per kept item) | group-sum, unmatched = 100 % | % GT items missed |
|---|---|---|---|---|---|---|---|
| lora | 552 | 27.7 [23.2, 30.9] | 28.0 [23.8, 32.2] | 26.3 [22.5, 30.5] | 27.1 [23.1, 30.7] | 28.0 [23.7, 31.8] | 3.4 (1.4 blob) |
