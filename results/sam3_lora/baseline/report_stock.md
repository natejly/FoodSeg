# samlift report: runs /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/sam3_lora/stock/dev/runs, variants ['stock'], sets ['gtrain', 'gval', 'v3train', 'v3val']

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


Scenes with a result per variant: stock 174. Paired tables use the scenes/items present in every variant.

## 1. Matching and failures (all scenes of each variant)

| variant | scenes | GT items scored | matched alone | in merged groups | merge-lost | matched (docs) | dropped | no lifted pts | other | split | kept items | orphans (n / mL) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| stock | 174 | 552 | 487 | 56 (27 groups) | 29 | 514 | 3 | 6 | 0 | n/a | 707 | 193 / 1568 |

## 2. Per-item error (unpaired; each variant on its own items)

| variant | convention | n rows | median APE | median signed | mean APE | share APE < 10 % |
|---|---|---|---|---|---|---|
| stock | D: matched items only | 514 | 27.1 | -8.4 | 52.6 | 21 |
| stock | U100: unmatched = 100 % | 523 | 28.2 | -8.9 | 53.4 | 20 |

## 3. Paired per-GT-item error, convention D (unmatched dropped): 543 GT items in 174 scenes

### all (n = 543)

| variant | n | median APE | median signed | mean APE | <10 % | change vs stock [95 % CI] |
|---|---|---|---|---|---|---|
| stock | 543 | 26.7 | -8.3 | 51.4 | 21 |  |

### isolated (n = 148)

| variant | n | median APE | median signed | mean APE | <10 % | change vs stock [95 % CI] |
|---|---|---|---|---|---|---|
| stock | 148 | 23.7 | +1.3 | 71.1 | 26 |  |

### stacked (n = 395)

| variant | n | median APE | median signed | mean APE | <10 % | change vs stock [95 % CI] |
|---|---|---|---|---|---|---|
| stock | 395 | 29.5 | -11.9 | 44.0 | 20 |  |

### plate (n = 340)

| variant | n | median APE | median signed | mean APE | <10 % | change vs stock [95 % CI] |
|---|---|---|---|---|---|---|
| stock | 340 | 25.8 | -8.7 | 43.8 | 23 |  |

### bowl (n = 203)

| variant | n | median APE | median signed | mean APE | <10 % | change vs stock [95 % CI] |
|---|---|---|---|---|---|---|
| stock | 203 | 29.9 | -4.6 | 64.1 | 19 |  |

### size small (n = 180)

| variant | n | median APE | median signed | mean APE | <10 % | change vs stock [95 % CI] |
|---|---|---|---|---|---|---|
| stock | 180 | 37.4 | -0.7 | 82.8 | 16 |  |

### size mid (n = 231)

| variant | n | median APE | median signed | mean APE | <10 % | change vs stock [95 % CI] |
|---|---|---|---|---|---|---|
| stock | 231 | 22.9 | -3.4 | 36.8 | 23 |  |

### size large (n = 132)

| variant | n | median APE | median signed | mean APE | <10 % | change vs stock [95 % CI] |
|---|---|---|---|---|---|---|
| stock | 132 | 24.9 | -19.3 | 34.1 | 27 |  |

### source=nv3d (n = 296)

| variant | n | median APE | median signed | mean APE | <10 % | change vs stock [95 % CI] |
|---|---|---|---|---|---|---|
| stock | 296 | 25.4 | -7.9 | 32.4 | 21 |  |

### source=procedural_leaves (n = 23)

| variant | n | median APE | median signed | mean APE | <10 % | change vs stock [95 % CI] |
|---|---|---|---|---|---|---|
| stock | 23 | 207.7 | +207.7 | 337.7 | 0 |  |

### source=procedural_piece (n = 192)

| variant | n | median APE | median signed | mean APE | <10 % | change vs stock [95 % CI] |
|---|---|---|---|---|---|---|
| stock | 192 | 24.2 | -13.9 | 42.8 | 25 |  |

### source=procedural_topping (n = 32)

| variant | n | median APE | median signed | mean APE | <10 % | change vs stock [95 % CI] |
|---|---|---|---|---|---|---|
| stock | 32 | 46.5 | +28.9 | 73.0 | 19 |  |


## 4. Per food class on the dish (scene x GT class name), convention D (unmatched dropped): 235 classes

| variant | n | median APE | median signed | mean APE | <10 % | change vs stock [CI] |
|---|---|---|---|---|---|---|
| stock | 235 | 35.8 | +0.2 | 266.1 | 18 |  |

GT classes with no same-name pipeline item: stock 211 of 446

## 5. Scene total volume (174 scenes; all pipeline items vs scored GT total)

| variant | n | median APE | median signed | mean APE | <10 % | change vs stock [CI] |
|---|---|---|---|---|---|---|
| stock | 174 | 16.4 | -4.5 | 23.2 | 32 |  |

## 6. Strict per-item metric (no oracle allocation): each kept item scored in full against ONE GT item, the others it covers are missed (100 %); group-sum = per kept item vs the sum

| set | scored GT items | old: proportional share, median APE | strict, missed = 100 % | strict, predicted items only | group-sum (per kept item) | group-sum, unmatched = 100 % | % GT items missed |
|---|---|---|---|---|---|---|---|
| stock | 552 | 26.7 [23.7, 30.9] | 31.3 [27.3, 36.1] | 28.4 [24.9, 31.6] | 27.1 [24.1, 30.9] | 28.2 [24.9, 31.2] | 6.9 (5.3 blob) |
