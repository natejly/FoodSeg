# samlift report: runs /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/sam3_lora/e2c/r4_4ep/dev/runs, variants ['lora'], sets ['gtrain', 'gval', 'v3train', 'v3val']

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
| lora | 174 | 552 | 526 | 16 (8 groups) | 8 | 534 | 4 | 6 | 0 | n/a | 580 | 46 / 351 |

## 2. Per-item error (unpaired; each variant on its own items)

| variant | convention | n rows | median APE | median signed | mean APE | share APE < 10 % |
|---|---|---|---|---|---|---|
| lora | D: matched items only | 534 | 26.4 | -7.3 | 83.3 | 22 |
| lora | U100: unmatched = 100 % | 544 | 27.5 | -8.1 | 83.6 | 21 |

## 3. Paired per-GT-item error, convention D (unmatched dropped): 542 GT items in 174 scenes

### all (n = 542)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 542 | 27.0 | -7.7 | 84.0 | 21 |  |

### isolated (n = 147)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 147 | 23.9 | +1.2 | 160.5 | 27 |  |

### stacked (n = 395)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 395 | 27.9 | -11.2 | 55.5 | 19 |  |

### plate (n = 338)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 338 | 23.9 | -7.7 | 75.2 | 23 |  |

### bowl (n = 204)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 204 | 32.9 | -7.9 | 98.6 | 18 |  |

### size small (n = 179)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 179 | 41.0 | +5.0 | 183.4 | 15 |  |

### size mid (n = 231)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 231 | 20.7 | -4.9 | 35.3 | 25 |  |

### size large (n = 132)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 132 | 24.6 | -18.8 | 34.4 | 24 |  |

### source=nv3d (n = 296)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 296 | 24.8 | -8.4 | 31.6 | 23 |  |

### source=procedural_leaves (n = 23)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 23 | 921.4 | +921.4 | 1040.6 | 0 |  |

### source=procedural_piece (n = 191)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 191 | 20.6 | -14.0 | 43.5 | 25 |  |

### source=procedural_topping (n = 32)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 32 | 76.4 | +66.9 | 123.2 | 6 |  |


## 4. Per food class on the dish (scene x GT class name), convention D (unmatched dropped): 430 classes

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [CI] |
|---|---|---|---|---|---|---|
| lora | 430 | 25.4 | -4.7 | 98.5 | 22 |  |

GT classes with no same-name pipeline item: lora 16 of 446

## 5. Scene total volume (174 scenes; all pipeline items vs scored GT total)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [CI] |
|---|---|---|---|---|---|---|
| lora | 174 | 16.3 | -4.9 | 23.2 | 33 |  |

## 6. Strict per-item metric (no oracle allocation): each kept item scored in full against ONE GT item, the others it covers are missed (100 %); group-sum = per kept item vs the sum

| set | scored GT items | old: proportional share, median APE | strict, missed = 100 % | strict, predicted items only | group-sum (per kept item) | group-sum, unmatched = 100 % | % GT items missed |
|---|---|---|---|---|---|---|---|
| lora | 552 | 27.0 [23.3, 30.8] | 27.9 [23.7, 31.7] | 26.0 [22.5, 30.4] | 26.4 [22.7, 30.4] | 27.5 [23.4, 31.3] | 3.3 (1.4 blob) |
