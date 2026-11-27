# samlift report: runs /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/sam3_lora/v5_9df159bb/v5/runs, variants ['stock'], sets ['v5h']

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


Scenes with a result per variant: stock 150. Paired tables use the scenes/items present in every variant.

## 1. Matching and failures (all scenes of each variant)

| variant | scenes | GT items scored | matched alone | in merged groups | merge-lost | matched (docs) | dropped | no lifted pts | other | split | kept items | orphans (n / mL) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| stock | 150 | 509 | 422 | 85 (40 groups) | 45 | 462 | 0 | 2 | 0 | n/a | 705 | 243 / 2268 |

## 2. Per-item error (unpaired; each variant on its own items)

| variant | convention | n rows | median APE | median signed | mean APE | share APE < 10 % |
|---|---|---|---|---|---|---|
| stock | D: matched items only | 462 | 27.8 | -4.0 | 74.9 | 20 |
| stock | U100: unmatched = 100 % | 464 | 27.9 | -4.2 | 75.0 | 20 |

## 3. Paired per-GT-item error, convention D (unmatched dropped): 507 GT items in 150 scenes

### all (n = 507)

| variant | n | median APE | median signed | mean APE | <10 % | change vs stock [95 % CI] |
|---|---|---|---|---|---|---|
| stock | 507 | 27.8 | -4.3 | 71.7 | 20 |  |

### isolated (n = 184)

| variant | n | median APE | median signed | mean APE | <10 % | change vs stock [95 % CI] |
|---|---|---|---|---|---|---|
| stock | 184 | 27.7 | +11.5 | 119.4 | 22 |  |

### stacked (n = 323)

| variant | n | median APE | median signed | mean APE | <10 % | change vs stock [95 % CI] |
|---|---|---|---|---|---|---|
| stock | 323 | 28.7 | -11.6 | 44.5 | 19 |  |

### plate (n = 370)

| variant | n | median APE | median signed | mean APE | <10 % | change vs stock [95 % CI] |
|---|---|---|---|---|---|---|
| stock | 370 | 23.8 | -4.4 | 65.8 | 24 |  |

### bowl (n = 137)

| variant | n | median APE | median signed | mean APE | <10 % | change vs stock [95 % CI] |
|---|---|---|---|---|---|---|
| stock | 137 | 49.7 | -3.1 | 87.7 | 9 |  |

### size small (n = 168)

| variant | n | median APE | median signed | mean APE | <10 % | change vs stock [95 % CI] |
|---|---|---|---|---|---|---|
| stock | 168 | 55.8 | +24.5 | 150.6 | 8 |  |

### size mid (n = 169)

| variant | n | median APE | median signed | mean APE | <10 % | change vs stock [95 % CI] |
|---|---|---|---|---|---|---|
| stock | 169 | 28.7 | -5.5 | 38.4 | 19 |  |

### size large (n = 170)

| variant | n | median APE | median signed | mean APE | <10 % | change vs stock [95 % CI] |
|---|---|---|---|---|---|---|
| stock | 170 | 16.7 | -11.5 | 26.9 | 32 |  |

### source=nv3d (n = 170)

| variant | n | median APE | median signed | mean APE | <10 % | change vs stock [95 % CI] |
|---|---|---|---|---|---|---|
| stock | 170 | 23.6 | +2.5 | 34.7 | 26 |  |

### source=procedural_leaves (n = 42)

| variant | n | median APE | median signed | mean APE | <10 % | change vs stock [95 % CI] |
|---|---|---|---|---|---|---|
| stock | 42 | 354.2 | +354.2 | 439.5 | 5 |  |

### source=procedural_piece (n = 229)

| variant | n | median APE | median signed | mean APE | <10 % | change vs stock [95 % CI] |
|---|---|---|---|---|---|---|
| stock | 229 | 21.4 | -15.2 | 33.0 | 21 |  |

### source=procedural_topping (n = 66)

| variant | n | median APE | median signed | mean APE | <10 % | change vs stock [95 % CI] |
|---|---|---|---|---|---|---|
| stock | 66 | 63.5 | +20.5 | 67.3 | 9 |  |


## 4. Per food class on the dish (scene x GT class name), convention D (unmatched dropped): 238 classes

| variant | n | median APE | median signed | mean APE | <10 % | change vs stock [CI] |
|---|---|---|---|---|---|---|
| stock | 238 | 27.6 | -0.4 | 161.3 | 25 |  |

GT classes with no same-name pipeline item: stock 211 of 449

## 5. Scene total volume (150 scenes; all pipeline items vs scored GT total)

| variant | n | median APE | median signed | mean APE | <10 % | change vs stock [CI] |
|---|---|---|---|---|---|---|
| stock | 150 | 11.0 | -3.2 | 22.6 | 47 |  |

## 6. Strict per-item metric (no oracle allocation): each kept item scored in full against ONE GT item, the others it covers are missed (100 %); group-sum = per kept item vs the sum

| set | scored GT items | old: proportional share, median APE | strict, missed = 100 % | strict, predicted items only | group-sum (per kept item) | group-sum, unmatched = 100 % | % GT items missed |
|---|---|---|---|---|---|---|---|
| stock | 509 | 27.8 [23.3, 32.8] | 33.6 [27.8, 41.2] | 28.4 [23.9, 34.8] | 27.8 [23.5, 32.9] | 27.9 [23.7, 33.2] | 9.2 (8.8 blob) |
