# amodal_scene tables  (30 scenes from /home/cpsc4900_njl36/scratch_cpsc4900/cpsc4900_njl36/amodal2/sep_v3val)

## Item volume by variant x rule x skin (all items with GT mesh; est vs gt_ml)

| variant | skin | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|---|
| nomesh | skin0 | a | 82 | 29.8 | +0.1 | 103.2 | 268.8 | 11/26/37 |
| nomesh | skin0 | c | 82 | 13.5 | -0.8 | 83.9 | 258.5 | 21/34/49 |
| nomesh | skin0 | b | 82 | 13.5 | -0.8 | 83.9 | 258.5 | 21/34/49 |
| nomesh | skin0 | s | 82 | 13.5 | +0.2 | 45.4 | 90.2 | 19/34/50 |
| nomesh | skin4 | a | 82 | 29.8 | +0.1 | 103.2 | 268.8 | 11/26/37 |
| nomesh | skin4 | c | 82 | 13.5 | -0.8 | 83.9 | 258.5 | 21/34/49 |
| nomesh | skin4 | b | 82 | 13.6 | -0.8 | 84.2 | 259.9 | 21/34/50 |
| nomesh | skin4 | s | 82 | 13.5 | +0.2 | 45.4 | 90.2 | 19/34/50 |
| nomesh | skin10 | a | 82 | 29.8 | +0.1 | 103.2 | 268.8 | 11/26/37 |
| nomesh | skin10 | c | 82 | 13.5 | -0.8 | 83.9 | 258.5 | 21/34/49 |
| nomesh | skin10 | b | 82 | 14.6 | -1.1 | 85.2 | 262.1 | 20/34/50 |
| nomesh | skin10 | s | 82 | 13.5 | +0.2 | 45.4 | 90.2 | 19/34/50 |

## Same, CLEAN subset (GT mesh volume within 8 % of gt_ml and observed points within 4 mm median of the GT mesh at GT pose)

| variant | skin | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|---|
| nomesh | skin0 | a | 64 | 17.6 | -4.3 | 47.5 | 98.2 | 10/24/33 |
| nomesh | skin0 | c | 64 | 12.3 | -2.5 | 38.9 | 80.1 | 18/29/41 |
| nomesh | skin0 | b | 64 | 12.3 | -2.5 | 38.9 | 80.1 | 18/29/41 |
| nomesh | skin0 | s | 64 | 11.8 | -2.5 | 21.1 | 54.7 | 16/29/44 |
| nomesh | skin4 | a | 64 | 17.6 | -4.3 | 47.5 | 98.2 | 10/24/33 |
| nomesh | skin4 | c | 64 | 12.3 | -2.5 | 38.9 | 80.1 | 18/29/41 |
| nomesh | skin4 | b | 64 | 12.4 | -2.6 | 38.8 | 80.4 | 18/29/42 |
| nomesh | skin4 | s | 64 | 11.8 | -2.5 | 21.1 | 54.7 | 16/29/44 |
| nomesh | skin10 | a | 64 | 17.6 | -4.3 | 47.5 | 98.2 | 10/24/33 |
| nomesh | skin10 | c | 64 | 12.3 | -2.5 | 38.9 | 80.1 | 18/29/41 |
| nomesh | skin10 | b | 64 | 12.3 | -3.3 | 38.8 | 80.9 | 17/29/42 |
| nomesh | skin10 | s | 64 | 11.8 | -2.5 | 21.1 | 54.7 | 16/29/44 |

### clean subset: isolated (stack_frac<0.1)

| variant | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|
| nomesh | a | 31 | 9.1 | +7.7 | 57.6 | 138.2 | 6/18/21 |
| nomesh | c | 31 | 8.6 | -2.4 | 35.4 | 78.8 | 8/16/23 |
| nomesh | b | 31 | 8.6 | -2.5 | 35.3 | 78.8 | 8/16/23 |
| nomesh | s | 31 | 9.1 | -1.9 | 14.9 | 24.2 | 9/16/25 |
| baseline R4 stack | - | 31 | 9.5 | +5.3 | 39.9 | 81.3 | 10/17/22 |

### clean subset: stacked (>=0.1)

| variant | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|
| nomesh | a | 33 | 30.7 | -29.7 | 37.9 | 87.0 | 4/6/12 |
| nomesh | c | 33 | 14.3 | -3.4 | 42.1 | 77.4 | 10/13/18 |
| nomesh | b | 33 | 14.5 | -4.3 | 42.2 | 77.7 | 10/13/19 |
| nomesh | s | 33 | 17.7 | -5.1 | 27.0 | 63.3 | 7/13/19 |
| baseline R4 stack | - | 33 | 17.9 | -7.6 | 29.0 | 65.3 | 1/10/18 |

### clean subset: rigid

| variant | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|
| nomesh | a | 25 | 30.7 | +6.7 | 52.6 | 111.6 | 1/7/10 |
| nomesh | c | 25 | 12.4 | -3.4 | 20.6 | 64.2 | 8/12/17 |
| nomesh | b | 25 | 12.5 | -3.8 | 20.6 | 64.2 | 8/12/17 |
| nomesh | s | 25 | 14.6 | -5.1 | 24.3 | 68.4 | 6/8/16 |
| baseline R4 stack | - | 25 | 15.2 | -2.2 | 26.0 | 64.6 | 5/9/15 |

### clean subset: soft

| variant | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|
| nomesh | a | 37 | 10.2 | -7.1 | 43.8 | 93.9 | 9/17/22 |
| nomesh | c | 37 | 11.7 | -2.6 | 48.7 | 102.7 | 10/17/23 |
| nomesh | b | 37 | 11.9 | -2.6 | 48.6 | 101.6 | 10/17/24 |
| nomesh | s | 37 | 9.1 | -2.2 | 19.0 | 32.9 | 10/20/27 |
| baseline R4 stack | - | 37 | 11.4 | +5.3 | 41.1 | 93.8 | 6/17/23 |

### clean subset: sauce/topping

| variant | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|
| nomesh | a | 2 | 50.3 | +50.3 | 50.3 | 80.4 | 0/0/1 |
| nomesh | c | 2 | 86.5 | +86.5 | 86.5 | 144.3 | 0/0/1 |
| nomesh | b | 2 | 85.7 | +85.7 | 85.7 | 142.7 | 0/0/1 |
| nomesh | s | 2 | 19.7 | -12.6 | 19.7 | 29.8 | 0/1/1 |
| baseline R4 stack | - | 2 | 13.1 | -6.1 | 13.1 | 17.9 | 0/1/2 |

Baselines on the same items: R4 stack 82 | 18.5 | +5.1 | 84.0 | 185.0 | 13/29/44

Clean-mesh subset (|mesh/gt-1|<8%): R4 stack 64 | 12.2 | +1.8 | 34.3 | 76.7 | 11/27/40

Learned model on the same items: 82 | 13.8 | -0.0 | 27.2 | 58.0 | 18/29/48

## Paired scene-clustered bootstrap of the change in median APE (skin4, all scored items; negative = better than the comparison)

| variant | rule | vs R4 stack: change [95 % CI] | vs learned model: change [95 % CI] (items with a learned prediction) |
|---|---|---|---|
| nomesh | a | +11.3 [-4.2, +30.4] | +16.0 [-1.4, +34.6] |
| nomesh | c | -5.0 [-11.3, +1.6] | -0.4 [-6.8, +5.9] |
| nomesh | b | -4.9 [-11.4, +1.5] | -0.2 [-7.1, +5.9] |
| nomesh | s | -5.0 [-12.2, +0.7] | -0.3 [-7.3, +6.4] |

## Decomposition (voxel-based; fractions of the item's GT mesh volume; median |.| over items)

| variant | skin | rule | n | |partition| med | |pile| med | |total| med | partition p90 | pile p90 |
|---|---|---|---|---|---|---|---|---|
| nomesh | skin0 | a | 75 | 14.8 | 10.2 | 26.9 | 94.0 | 77.3 |
| nomesh | skin0 | c | 75 | 7.3 | 8.5 | 12.4 | 124.2 | 79.0 |
| nomesh | skin0 | b | 75 | 7.3 | 8.5 | 12.4 | 124.2 | 79.0 |
| nomesh | skin0 | s | 75 | 4.0 | 9.7 | 12.6 | 32.5 | 79.3 |
| nomesh | skin4 | a | 75 | 14.8 | 10.2 | 26.9 | 94.0 | 77.3 |
| nomesh | skin4 | c | 75 | 7.3 | 8.5 | 12.4 | 124.2 | 79.0 |
| nomesh | skin4 | b | 75 | 7.2 | 8.5 | 12.5 | 123.9 | 79.0 |
| nomesh | skin4 | s | 75 | 4.0 | 9.7 | 12.6 | 32.5 | 79.3 |
| nomesh | skin10 | a | 75 | 14.8 | 10.2 | 26.9 | 94.0 | 77.3 |
| nomesh | skin10 | c | 75 | 7.3 | 8.5 | 12.4 | 124.2 | 79.0 |
| nomesh | skin10 | b | 75 | 7.4 | 8.3 | 12.4 | 122.8 | 79.0 |
| nomesh | skin10 | s | 75 | 4.0 | 9.7 | 12.6 | 32.5 | 79.3 |

## Touching pairs: GT volume of an item assigned to its partner (fraction of the item's GT volume), by kind pair

| variant | skin | rule | pair kind | n item-sides | median | p90 |
|---|---|---|---|---|---|---|
| nomesh | skin4 | a | all | 130 | 1.1 | 21.1 |
| nomesh | skin4 | a | rigid-rigid | 54 | 1.1 | 21.7 |
| nomesh | skin4 | a | rigid-sauce | 2 | 12.8 | 23.1 |
| nomesh | skin4 | a | rigid-soft | 44 | 0.8 | 25.0 |
| nomesh | skin4 | a | sauce-soft | 4 | 11.0 | 15.1 |
| nomesh | skin4 | a | soft-soft | 26 | 1.6 | 11.1 |
| nomesh | skin4 | c | all | 156 | 1.0 | 8.9 |
| nomesh | skin4 | c | rigid-rigid | 58 | 1.0 | 6.3 |
| nomesh | skin4 | c | rigid-sauce | 2 | 1.6 | 1.7 |
| nomesh | skin4 | c | rigid-soft | 58 | 0.1 | 6.4 |
| nomesh | skin4 | c | sauce-soft | 4 | 10.1 | 14.4 |
| nomesh | skin4 | c | soft-soft | 34 | 2.9 | 15.7 |
| nomesh | skin4 | b | all | 156 | 1.0 | 9.0 |
| nomesh | skin4 | b | rigid-rigid | 58 | 1.0 | 6.9 |
| nomesh | skin4 | b | rigid-sauce | 2 | 1.6 | 1.7 |
| nomesh | skin4 | b | rigid-soft | 58 | 0.1 | 6.4 |
| nomesh | skin4 | b | sauce-soft | 4 | 10.8 | 14.8 |
| nomesh | skin4 | b | soft-soft | 34 | 3.0 | 15.6 |
| nomesh | skin4 | s | all | 164 | 0.4 | 8.4 |
| nomesh | skin4 | s | rigid-rigid | 56 | 1.0 | 7.8 |
| nomesh | skin4 | s | rigid-sauce | 2 | 5.3 | 9.2 |
| nomesh | skin4 | s | rigid-soft | 62 | 0.0 | 5.9 |
| nomesh | skin4 | s | sauce-soft | 6 | 2.9 | 19.9 |
| nomesh | skin4 | s | soft-soft | 38 | 1.7 | 8.6 |
| nomesh | skin4 | a | all | 130 | 1.1 | 21.1 |
| nomesh | skin4 | a | rigid-rigid | 54 | 1.1 | 21.7 |
| nomesh | skin4 | a | rigid-sauce | 2 | 12.8 | 23.1 |
| nomesh | skin4 | a | rigid-soft | 44 | 0.8 | 25.0 |
| nomesh | skin4 | a | sauce-soft | 4 | 11.0 | 15.1 |
| nomesh | skin4 | a | soft-soft | 26 | 1.6 | 11.1 |
| nomesh | skin4 | c | all | 156 | 1.0 | 8.9 |
| nomesh | skin4 | c | rigid-rigid | 58 | 1.0 | 6.3 |
| nomesh | skin4 | c | rigid-sauce | 2 | 1.6 | 1.7 |
| nomesh | skin4 | c | rigid-soft | 58 | 0.1 | 6.4 |
| nomesh | skin4 | c | sauce-soft | 4 | 10.1 | 14.4 |
| nomesh | skin4 | c | soft-soft | 34 | 2.9 | 15.7 |
| nomesh | skin4 | b | all | 156 | 1.0 | 9.0 |
| nomesh | skin4 | b | rigid-rigid | 58 | 1.0 | 6.9 |
| nomesh | skin4 | b | rigid-sauce | 2 | 1.6 | 1.7 |
| nomesh | skin4 | b | rigid-soft | 58 | 0.1 | 6.4 |
| nomesh | skin4 | b | sauce-soft | 4 | 10.8 | 14.8 |
| nomesh | skin4 | b | soft-soft | 34 | 3.0 | 15.6 |
| nomesh | skin4 | s | all | 164 | 0.4 | 8.4 |
| nomesh | skin4 | s | rigid-rigid | 56 | 1.0 | 7.8 |
| nomesh | skin4 | s | rigid-sauce | 2 | 5.3 | 9.2 |
| nomesh | skin4 | s | rigid-soft | 62 | 0.0 | 5.9 |
| nomesh | skin4 | s | sauce-soft | 6 | 2.9 | 19.9 |
| nomesh | skin4 | s | soft-soft | 38 | 1.7 | 8.6 |

## Registration (items with a fit): median centre error mm / residual mm / scale vs mesh


Scene budget: S volume vs sum GT per scene (median ratio) = 0.992
Unclaimed fraction of S (b, skin4, L1) median: 0.858
