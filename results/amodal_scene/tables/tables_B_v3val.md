# amodal_scene tables  (30 scenes from /home/cpsc4900_njl36/scratch_cpsc4900/cpsc4900_njl36/amodal2/sam_v3val)

## Item volume by variant x rule x skin (all items with GT mesh; est vs gt_ml)

| variant | skin | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|---|
| best | skin0 | a | 75 | 21.7 | -1.8 | 45.7 | 94.8 | 11/26/37 |
| best | skin0 | c | 75 | 12.4 | -2.3 | 37.0 | 80.1 | 21/34/49 |
| best | skin0 | b | 75 | 15.2 | -4.4 | 31.9 | 70.0 | 12/27/47 |
| best | skin4 | a | 75 | 21.7 | -1.8 | 45.7 | 94.8 | 11/26/37 |
| best | skin4 | c | 75 | 12.4 | -2.3 | 37.0 | 80.1 | 21/34/49 |
| best | skin4 | b | 75 | 15.4 | -4.4 | 31.3 | 70.0 | 11/26/47 |
| best | skin10 | a | 75 | 21.7 | -1.8 | 45.7 | 94.8 | 11/26/37 |
| best | skin10 | c | 75 | 12.4 | -2.3 | 37.0 | 80.1 | 21/34/49 |
| best | skin10 | b | 75 | 15.4 | -4.5 | 31.6 | 62.4 | 13/29/46 |
| cons | skin0 | a | 75 | 21.7 | -1.8 | 45.7 | 94.8 | 11/26/37 |
| cons | skin0 | c | 75 | 12.4 | -2.3 | 37.0 | 80.1 | 21/34/49 |
| cons | skin0 | b | 75 | 11.7 | -3.7 | 29.4 | 72.9 | 15/34/47 |
| cons | skin4 | a | 75 | 21.7 | -1.8 | 45.7 | 94.8 | 11/26/37 |
| cons | skin4 | c | 75 | 12.4 | -2.3 | 37.0 | 80.1 | 21/34/49 |
| cons | skin4 | b | 75 | 11.9 | -3.7 | 28.9 | 71.7 | 15/33/48 |
| cons | skin10 | a | 75 | 21.7 | -1.8 | 45.7 | 94.8 | 11/26/37 |
| cons | skin10 | c | 75 | 12.4 | -2.3 | 37.0 | 80.1 | 21/34/49 |
| cons | skin10 | b | 75 | 10.8 | -4.1 | 29.5 | 66.5 | 14/36/48 |

## Same, CLEAN subset (GT mesh volume within 8 % of gt_ml and observed points within 4 mm median of the GT mesh at GT pose)

| variant | skin | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|---|
| best | skin0 | a | 64 | 17.6 | -4.3 | 47.5 | 98.2 | 10/24/33 |
| best | skin0 | c | 64 | 12.3 | -2.5 | 38.9 | 80.1 | 18/29/41 |
| best | skin0 | b | 64 | 14.0 | -5.2 | 33.5 | 72.2 | 11/25/39 |
| best | skin4 | a | 64 | 17.6 | -4.3 | 47.5 | 98.2 | 10/24/33 |
| best | skin4 | c | 64 | 12.3 | -2.5 | 38.9 | 80.1 | 18/29/41 |
| best | skin4 | b | 64 | 15.2 | -5.3 | 32.8 | 72.2 | 10/24/39 |
| best | skin10 | a | 64 | 17.6 | -4.3 | 47.5 | 98.2 | 10/24/33 |
| best | skin10 | c | 64 | 12.3 | -2.5 | 38.9 | 80.1 | 18/29/41 |
| best | skin10 | b | 64 | 15.0 | -4.8 | 33.3 | 63.4 | 12/26/38 |
| cons | skin0 | a | 64 | 17.6 | -4.3 | 47.5 | 98.2 | 10/24/33 |
| cons | skin0 | c | 64 | 12.3 | -2.5 | 38.9 | 80.1 | 18/29/41 |
| cons | skin0 | b | 64 | 10.2 | -4.1 | 30.4 | 73.5 | 14/31/39 |
| cons | skin4 | a | 64 | 17.6 | -4.3 | 47.5 | 98.2 | 10/24/33 |
| cons | skin4 | c | 64 | 12.3 | -2.5 | 38.9 | 80.1 | 18/29/41 |
| cons | skin4 | b | 64 | 10.5 | -3.9 | 30.0 | 72.7 | 14/30/40 |
| cons | skin10 | a | 64 | 17.6 | -4.3 | 47.5 | 98.2 | 10/24/33 |
| cons | skin10 | c | 64 | 12.3 | -2.5 | 38.9 | 80.1 | 18/29/41 |
| cons | skin10 | b | 64 | 10.4 | -4.8 | 30.9 | 67.5 | 12/31/40 |

### clean subset: isolated (stack_frac<0.1)

| variant | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|
| best | a | 31 | 9.1 | +7.7 | 57.6 | 138.2 | 6/18/21 |
| best | c | 31 | 8.6 | -2.4 | 35.4 | 78.8 | 8/16/23 |
| best | b | 31 | 10.0 | -3.8 | 22.0 | 37.3 | 6/15/23 |
| cons | a | 31 | 9.1 | +7.7 | 57.6 | 138.2 | 6/18/21 |
| cons | c | 31 | 8.6 | -2.4 | 35.4 | 78.8 | 8/16/23 |
| cons | b | 31 | 8.6 | -3.7 | 22.9 | 37.8 | 6/17/23 |
| baseline R4 stack | - | 31 | 9.5 | +5.3 | 39.9 | 81.3 | 10/17/22 |

### clean subset: stacked (>=0.1)

| variant | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|
| best | a | 33 | 30.7 | -29.7 | 37.9 | 87.0 | 4/6/12 |
| best | c | 33 | 14.3 | -3.4 | 42.1 | 77.4 | 10/13/18 |
| best | b | 33 | 20.1 | -6.6 | 42.9 | 77.6 | 4/9/16 |
| cons | a | 33 | 30.7 | -29.7 | 37.9 | 87.0 | 4/6/12 |
| cons | c | 33 | 14.3 | -3.4 | 42.1 | 77.4 | 10/13/18 |
| cons | b | 33 | 19.8 | -4.0 | 36.8 | 73.7 | 8/13/17 |
| baseline R4 stack | - | 33 | 17.9 | -7.6 | 29.0 | 65.3 | 1/10/18 |

### clean subset: rigid

| variant | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|
| best | a | 25 | 30.7 | +6.7 | 52.6 | 111.6 | 1/7/10 |
| best | c | 25 | 12.4 | -3.4 | 20.6 | 64.2 | 8/12/17 |
| best | b | 25 | 10.8 | -4.9 | 24.5 | 70.0 | 3/11/17 |
| cons | a | 25 | 30.7 | +6.7 | 52.6 | 111.6 | 1/7/10 |
| cons | c | 25 | 12.4 | -3.4 | 20.6 | 64.2 | 8/12/17 |
| cons | b | 25 | 8.5 | -6.7 | 21.8 | 73.5 | 5/14/18 |
| baseline R4 stack | - | 25 | 15.2 | -2.2 | 26.0 | 64.6 | 5/9/15 |

### clean subset: soft

| variant | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|
| best | a | 37 | 10.2 | -7.1 | 43.8 | 93.9 | 9/17/22 |
| best | c | 37 | 11.7 | -2.6 | 48.7 | 102.7 | 10/17/23 |
| best | b | 37 | 15.6 | -7.1 | 39.1 | 63.6 | 7/13/21 |
| cons | a | 37 | 10.2 | -7.1 | 43.8 | 93.9 | 9/17/22 |
| cons | c | 37 | 11.7 | -2.6 | 48.7 | 102.7 | 10/17/23 |
| cons | b | 37 | 12.6 | -4.0 | 35.5 | 57.2 | 9/16/22 |
| baseline R4 stack | - | 37 | 11.4 | +5.3 | 41.1 | 93.8 | 6/17/23 |

### clean subset: sauce/topping

| variant | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|
| best | a | 2 | 50.3 | +50.3 | 50.3 | 80.4 | 0/0/1 |
| best | c | 2 | 86.5 | +86.5 | 86.5 | 144.3 | 0/0/1 |
| best | b | 2 | 20.6 | +20.6 | 20.6 | 22.2 | 0/0/1 |
| cons | a | 2 | 50.3 | +50.3 | 50.3 | 80.4 | 0/0/1 |
| cons | c | 2 | 86.5 | +86.5 | 86.5 | 144.3 | 0/0/1 |
| cons | b | 2 | 32.1 | +32.1 | 32.1 | 34.6 | 0/0/0 |
| baseline R4 stack | - | 2 | 13.1 | -6.1 | 13.1 | 17.9 | 0/1/2 |

Baselines on the same items: R4 stack 75 | 15.2 | +1.9 | 33.2 | 69.1 | 13/29/44

Clean-mesh subset (|mesh/gt-1|<8%): R4 stack 64 | 12.2 | +1.8 | 34.3 | 76.7 | 11/27/40

Learned model on the same items: 75 | 13.1 | -0.6 | 27.1 | 55.9 | 16/27/45

## Paired scene-clustered bootstrap of the change in median APE (skin4, all scored items; negative = better than the comparison)

| variant | rule | vs R4 stack: change [95 % CI] | vs learned model: change [95 % CI] (items with a learned prediction) |
|---|---|---|---|
| best | a | +6.5 [-4.1, +22.3] | +8.6 [-2.4, +24.9] |
| best | c | -2.8 [-8.1, +2.4] | -0.7 [-6.7, +4.2] |
| best | b | +0.1 [-6.4, +6.3] | +2.2 [-4.2, +6.6] |
| cons | a | +6.5 [-4.1, +22.3] | +8.6 [-2.4, +24.9] |
| cons | c | -2.8 [-8.1, +2.4] | -0.7 [-6.7, +4.2] |
| cons | b | -3.4 [-8.9, +5.0] | -1.3 [-6.3, +5.9] |

## Decomposition (voxel-based; fractions of the item's GT mesh volume; median |.| over items)

| variant | skin | rule | n | |partition| med | |pile| med | |total| med | partition p90 | pile p90 |
|---|---|---|---|---|---|---|---|---|
| best | skin0 | a | 75 | 11.6 | 11.1 | 26.9 | 91.4 | 71.0 |
| best | skin0 | c | 75 | 6.6 | 8.4 | 12.4 | 121.3 | 76.1 |
| best | skin0 | b | 75 | 5.3 | 9.4 | 15.5 | 61.4 | 76.4 |
| best | skin4 | a | 75 | 11.6 | 11.1 | 26.9 | 91.4 | 71.0 |
| best | skin4 | c | 75 | 6.6 | 8.4 | 12.4 | 121.3 | 76.1 |
| best | skin4 | b | 75 | 5.5 | 9.3 | 16.0 | 55.0 | 76.1 |
| best | skin10 | a | 75 | 11.6 | 11.1 | 26.9 | 91.4 | 71.0 |
| best | skin10 | c | 75 | 6.6 | 8.4 | 12.4 | 121.3 | 76.1 |
| best | skin10 | b | 75 | 7.5 | 9.5 | 15.5 | 73.9 | 76.1 |
| cons | skin0 | a | 75 | 11.6 | 11.1 | 26.9 | 91.4 | 71.0 |
| cons | skin0 | c | 75 | 6.6 | 8.4 | 12.4 | 121.3 | 76.1 |
| cons | skin0 | b | 75 | 5.1 | 8.1 | 10.7 | 46.6 | 76.0 |
| cons | skin4 | a | 75 | 11.6 | 11.1 | 26.9 | 91.4 | 71.0 |
| cons | skin4 | c | 75 | 6.6 | 8.4 | 12.4 | 121.3 | 76.1 |
| cons | skin4 | b | 75 | 5.3 | 8.4 | 10.5 | 45.4 | 76.0 |
| cons | skin10 | a | 75 | 11.6 | 11.1 | 26.9 | 91.4 | 71.0 |
| cons | skin10 | c | 75 | 6.6 | 8.4 | 12.4 | 121.3 | 76.1 |
| cons | skin10 | b | 75 | 7.3 | 8.1 | 10.9 | 48.3 | 76.0 |

## Touching pairs: GT volume of an item assigned to its partner (fraction of the item's GT volume), by kind pair

| variant | skin | rule | pair kind | n item-sides | median | p90 |
|---|---|---|---|---|---|---|
| best | skin4 | a | all | 130 | 1.0 | 19.4 |
| best | skin4 | a | rigid-rigid | 54 | 1.0 | 15.9 |
| best | skin4 | a | rigid-sauce | 2 | 12.8 | 23.1 |
| best | skin4 | a | rigid-soft | 44 | 0.7 | 20.5 |
| best | skin4 | a | sauce-soft | 4 | 10.8 | 14.7 |
| best | skin4 | a | soft-soft | 26 | 1.6 | 10.7 |
| best | skin4 | c | all | 156 | 0.9 | 8.1 |
| best | skin4 | c | rigid-rigid | 58 | 1.0 | 5.4 |
| best | skin4 | c | rigid-sauce | 2 | 1.6 | 1.7 |
| best | skin4 | c | rigid-soft | 58 | 0.0 | 6.2 |
| best | skin4 | c | sauce-soft | 4 | 10.0 | 13.7 |
| best | skin4 | c | soft-soft | 34 | 2.7 | 15.4 |
| best | skin4 | b | all | 172 | 0.7 | 15.2 |
| best | skin4 | b | rigid-rigid | 60 | 0.9 | 7.5 |
| best | skin4 | b | rigid-sauce | 2 | 0.1 | 0.2 |
| best | skin4 | b | rigid-soft | 66 | 0.0 | 8.1 |
| best | skin4 | b | sauce-sauce | 2 | 0.0 | 0.0 |
| best | skin4 | b | sauce-soft | 8 | 11.1 | 33.2 |
| best | skin4 | b | soft-soft | 34 | 3.2 | 19.3 |
| cons | skin4 | a | all | 130 | 1.0 | 19.4 |
| cons | skin4 | a | rigid-rigid | 54 | 1.0 | 15.9 |
| cons | skin4 | a | rigid-sauce | 2 | 12.8 | 23.1 |
| cons | skin4 | a | rigid-soft | 44 | 0.7 | 20.5 |
| cons | skin4 | a | sauce-soft | 4 | 10.8 | 14.7 |
| cons | skin4 | a | soft-soft | 26 | 1.6 | 10.7 |
| cons | skin4 | c | all | 156 | 0.9 | 8.1 |
| cons | skin4 | c | rigid-rigid | 58 | 1.0 | 5.4 |
| cons | skin4 | c | rigid-sauce | 2 | 1.6 | 1.7 |
| cons | skin4 | c | rigid-soft | 58 | 0.0 | 6.2 |
| cons | skin4 | c | sauce-soft | 4 | 10.0 | 13.7 |
| cons | skin4 | c | soft-soft | 34 | 2.7 | 15.4 |
| cons | skin4 | b | all | 172 | 0.6 | 10.9 |
| cons | skin4 | b | rigid-rigid | 58 | 0.7 | 7.4 |
| cons | skin4 | b | rigid-sauce | 2 | 0.5 | 1.0 |
| cons | skin4 | b | rigid-soft | 68 | 0.0 | 6.4 |
| cons | skin4 | b | sauce-sauce | 2 | 0.0 | 0.0 |
| cons | skin4 | b | sauce-soft | 8 | 6.1 | 31.4 |
| cons | skin4 | b | soft-soft | 34 | 3.2 | 19.9 |
| cons | skin4 | a | all | 130 | 1.0 | 19.4 |
| cons | skin4 | a | rigid-rigid | 54 | 1.0 | 15.9 |
| cons | skin4 | a | rigid-sauce | 2 | 12.8 | 23.1 |
| cons | skin4 | a | rigid-soft | 44 | 0.7 | 20.5 |
| cons | skin4 | a | sauce-soft | 4 | 10.8 | 14.7 |
| cons | skin4 | a | soft-soft | 26 | 1.6 | 10.7 |
| cons | skin4 | c | all | 156 | 0.9 | 8.1 |
| cons | skin4 | c | rigid-rigid | 58 | 1.0 | 5.4 |
| cons | skin4 | c | rigid-sauce | 2 | 1.6 | 1.7 |
| cons | skin4 | c | rigid-soft | 58 | 0.0 | 6.2 |
| cons | skin4 | c | sauce-soft | 4 | 10.0 | 13.7 |
| cons | skin4 | c | soft-soft | 34 | 2.7 | 15.4 |
| cons | skin4 | b | all | 172 | 0.6 | 10.9 |
| cons | skin4 | b | rigid-rigid | 58 | 0.7 | 7.4 |
| cons | skin4 | b | rigid-sauce | 2 | 0.5 | 1.0 |
| cons | skin4 | b | rigid-soft | 68 | 0.0 | 6.4 |
| cons | skin4 | b | sauce-sauce | 2 | 0.0 | 0.0 |
| cons | skin4 | b | sauce-soft | 8 | 6.1 | 31.4 |
| cons | skin4 | b | soft-soft | 34 | 3.2 | 19.9 |

## Registration (items with a fit): median centre error mm / residual mm / scale vs mesh


Scene budget: S volume vs sum GT per scene (median ratio) = 0.992
Unclaimed fraction of S (b, skin4, L1) median: 0.251
