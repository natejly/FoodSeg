# samlift report: runs /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/sam3_lora/e2c/r3_novision/dev/runs, variants ['lora'], sets ['gtrain', 'gval', 'v3train', 'v3val']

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
| lora | 174 | 552 | 528 | 14 (7 groups) | 7 | 535 | 4 | 6 | 0 | n/a | 659 | 124 / 1036 |

## 2. Per-item error (unpaired; each variant on its own items)

| variant | convention | n rows | median APE | median signed | mean APE | share APE < 10 % |
|---|---|---|---|---|---|---|
| lora | D: matched items only | 535 | 30.0 | -10.9 | 81.1 | 19 |
| lora | U100: unmatched = 100 % | 545 | 30.8 | -11.4 | 81.5 | 19 |

## 3. Paired per-GT-item error, convention D (unmatched dropped): 542 GT items in 174 scenes

### all (n = 542)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 542 | 30.6 | -10.9 | 84.0 | 19 |  |

### isolated (n = 147)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 147 | 25.1 | -0.6 | 157.0 | 24 |  |

### stacked (n = 395)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 395 | 31.2 | -14.4 | 56.8 | 16 |  |

### plate (n = 338)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 338 | 28.4 | -10.6 | 77.4 | 21 |  |

### bowl (n = 204)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 204 | 34.5 | -11.7 | 94.9 | 15 |  |

### size small (n = 179)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 179 | 47.1 | +2.4 | 178.4 | 12 |  |

### size mid (n = 231)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 231 | 22.2 | -7.7 | 37.9 | 22 |  |

### size large (n = 132)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 132 | 28.0 | -23.0 | 36.6 | 23 |  |

### source=nv3d (n = 296)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 296 | 29.9 | -12.5 | 34.7 | 18 |  |

### source=procedural_leaves (n = 23)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 23 | 911.6 | +911.6 | 1002.1 | 0 |  |

### source=procedural_piece (n = 191)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 191 | 23.7 | -16.4 | 44.1 | 24 |  |

### source=procedural_topping (n = 32)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [95 % CI] |
|---|---|---|---|---|---|---|
| lora | 32 | 83.8 | +71.7 | 117.7 | 9 |  |


## 4. Per food class on the dish (scene x GT class name), convention D (unmatched dropped): 428 classes

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [CI] |
|---|---|---|---|---|---|---|
| lora | 428 | 27.4 | -5.1 | 112.4 | 21 |  |

GT classes with no same-name pipeline item: lora 18 of 446

## 5. Scene total volume (174 scenes; all pipeline items vs scored GT total)

| variant | n | median APE | median signed | mean APE | <10 % | change vs lora [CI] |
|---|---|---|---|---|---|---|
| lora | 174 | 16.9 | -5.3 | 24.5 | 31 |  |

## 6. Strict per-item metric (no oracle allocation): each kept item scored in full against ONE GT item, the others it covers are missed (100 %); group-sum = per kept item vs the sum

| set | scored GT items | old: proportional share, median APE | strict, missed = 100 % | strict, predicted items only | group-sum (per kept item) | group-sum, unmatched = 100 % | % GT items missed |
|---|---|---|---|---|---|---|---|
| lora | 552 | 30.6 [26.3, 34.2] | 31.2 [27.8, 36.4] | 30.0 [26.2, 33.5] | 30.0 [26.1, 33.5] | 30.8 [27.1, 34.9] | 3.1 (1.3 blob) |
