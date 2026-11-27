# samlift report: runs /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/sam3_lora/e2c/r1_pilot/dev/runs, variants ['lora'], sets ['gtrain', 'gval', 'v3train', 'v3val']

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
| lora | 174 | 552 | 520 | 22 (11 groups) | 11 | 531 | 4 | 6 | 0 | n/a | 620 | 89 / 876 |

## 2. Per-item error (unpaired; each variant on its own items)

| variant | convention | n rows | median APE | median signed | mean APE | share APE < 10 % |
|---|---|---|---|---|---|---|
| lora | D: matched items only | 531 | 28.2 | -8.6 | 81.6 | 22 |
| lora | U100: unmatched = 100 % | 541 | 29.1 | -8.8 | 81.9 | 21 |

## 3. Paired per-GT-item error, convention D (unmatched dropped): 542 GT items in 174 scenes

### all (n = 542)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 542 | 28.8 | -8.7 | 84.3 | 21 |  |

### isolated (n = 147)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 147 | 24.1 | +1.2 | 155.9 | 27 |  |

### stacked (n = 395)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 395 | 30.8 | -11.5 | 57.6 | 19 |  |

### plate (n = 338)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 338 | 25.7 | -8.9 | 76.6 | 25 |  |

### bowl (n = 204)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 204 | 35.6 | -6.8 | 97.0 | 16 |  |

### size small (n = 179)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 179 | 43.6 | +2.0 | 182.7 | 14 |  |

### size mid (n = 231)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 231 | 20.8 | -4.1 | 35.9 | 26 |  |

### size large (n = 132)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 132 | 26.7 | -20.7 | 35.5 | 23 |  |

### source=nv3d (n = 296)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 296 | 25.1 | -9.8 | 32.4 | 21 |  |

### source=procedural_leaves (n = 23)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 23 | 934.0 | +934.0 | 1037.4 | 0 |  |

### source=procedural_piece (n = 191)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 191 | 21.3 | -14.0 | 43.4 | 27 |  |

### source=procedural_topping (n = 32)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 32 | 83.5 | +73.7 | 122.4 | 6 |  |


## 4. Per food class on the dish (scene x GT class name), convention D (unmatched dropped): 405 classes

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [CI] |
|---|---|---|---|---|---|---|
| lora | 405 | 26.1 | -4.6 | 103.9 | 23 |  |

GT classes with no same-name pipeline item: lora 41 of 446

## 5. Scene total volume (174 scenes; all pipeline items vs scored GT total)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [CI] |
|---|---|---|---|---|---|---|
| lora | 174 | 16.2 | -5.0 | 23.8 | 34 |  |

## 6. Strict per-item metric (no oracle allocation): each kept item scored in full against ONE GT item, the others it covers are missed (100 %); group-sum = per kept item vs the sum

| set | scored GT items | old: proportional share, median APE | strict, missed = 100 % | strict, predicted items only | group-sum (per kept item) | group-sum, unmatched = 100 % | % GT items missed |
|---|---|---|---|---|---|---|---|
| lora | 552 | 28.8 [24.4, 32.6] | 30.4 [25.1, 34.5] | 28.0 [23.3, 31.2] | 28.2 [23.7, 31.8] | 29.1 [24.4, 32.9] | 3.8 (2.0 blob) |
