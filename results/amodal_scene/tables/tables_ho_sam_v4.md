# amodal_scene tables  (50 scenes from /home/cpsc4900_njl36/scratch_cpsc4900/cpsc4900_njl36/amodal2/ho_sam_v4)

## Item volume by variant x rule x skin (all items with GT mesh; est vs gt_ml)

| variant | skin | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|---|
| best | skin0 | a | 163 | 39.8 | -0.8 | 59.4 | 120.5 | 12/29/55 |
| best | skin0 | c | 163 | 20.7 | +3.3 | 52.8 | 137.8 | 31/47/81 |
| best | skin0 | b | 163 | 18.9 | -0.2 | 42.4 | 98.6 | 28/46/87 |
| best | skin4 | a | 163 | 39.8 | -0.8 | 59.4 | 120.5 | 12/29/55 |
| best | skin4 | c | 163 | 20.7 | +3.3 | 52.8 | 137.8 | 31/47/81 |
| best | skin4 | b | 163 | 18.1 | +0.6 | 42.5 | 99.8 | 28/45/87 |
| best | skin10 | a | 163 | 39.8 | -0.8 | 59.4 | 120.5 | 12/29/55 |
| best | skin10 | c | 163 | 20.7 | +3.3 | 52.8 | 137.8 | 31/47/81 |
| best | skin10 | b | 163 | 19.0 | +2.1 | 43.8 | 103.5 | 25/43/84 |
| cons | skin0 | a | 163 | 39.8 | -0.8 | 59.4 | 120.5 | 12/29/55 |
| cons | skin0 | c | 163 | 20.7 | +3.3 | 52.8 | 137.8 | 31/47/81 |
| cons | skin0 | b | 163 | 17.4 | +0.6 | 38.8 | 96.8 | 25/51/85 |
| cons | skin4 | a | 163 | 39.8 | -0.8 | 59.4 | 120.5 | 12/29/55 |
| cons | skin4 | c | 163 | 20.7 | +3.3 | 52.8 | 137.8 | 31/47/81 |
| cons | skin4 | b | 163 | 17.2 | -0.3 | 38.9 | 94.4 | 26/53/88 |
| cons | skin10 | a | 163 | 39.8 | -0.8 | 59.4 | 120.5 | 12/29/55 |
| cons | skin10 | c | 163 | 20.7 | +3.3 | 52.8 | 137.8 | 31/47/81 |
| cons | skin10 | b | 163 | 18.8 | +2.5 | 40.6 | 98.1 | 29/53/82 |

## Same, CLEAN subset (GT mesh volume within 8 % of gt_ml and observed points within 4 mm median of the GT mesh at GT pose)

| variant | skin | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|---|
| best | skin0 | a | 154 | 39.5 | +0.7 | 59.0 | 120.1 | 11/28/53 |
| best | skin0 | c | 154 | 19.6 | +3.2 | 51.5 | 137.5 | 30/46/79 |
| best | skin0 | b | 154 | 18.9 | +0.5 | 42.4 | 98.6 | 27/45/83 |
| best | skin4 | a | 154 | 39.5 | +0.7 | 59.0 | 120.1 | 11/28/53 |
| best | skin4 | c | 154 | 19.6 | +3.2 | 51.5 | 137.5 | 30/46/79 |
| best | skin4 | b | 154 | 17.6 | +0.8 | 42.3 | 99.7 | 27/44/84 |
| best | skin10 | a | 154 | 39.5 | +0.7 | 59.0 | 120.1 | 11/28/53 |
| best | skin10 | c | 154 | 19.6 | +3.2 | 51.5 | 137.5 | 30/46/79 |
| best | skin10 | b | 154 | 18.6 | +2.5 | 43.9 | 119.0 | 24/42/81 |
| cons | skin0 | a | 154 | 39.5 | +0.7 | 59.0 | 120.1 | 11/28/53 |
| cons | skin0 | c | 154 | 19.6 | +3.2 | 51.5 | 137.5 | 30/46/79 |
| cons | skin0 | b | 154 | 17.2 | +1.5 | 38.4 | 96.5 | 23/49/81 |
| cons | skin4 | a | 154 | 39.5 | +0.7 | 59.0 | 120.1 | 11/28/53 |
| cons | skin4 | c | 154 | 19.6 | +3.2 | 51.5 | 137.5 | 30/46/79 |
| cons | skin4 | b | 154 | 16.4 | +0.6 | 38.4 | 94.4 | 25/51/84 |
| cons | skin10 | a | 154 | 39.5 | +0.7 | 59.0 | 120.1 | 11/28/53 |
| cons | skin10 | c | 154 | 19.6 | +3.2 | 51.5 | 137.5 | 30/46/79 |
| cons | skin10 | b | 154 | 18.6 | +2.5 | 40.5 | 109.0 | 28/51/78 |

### clean subset: isolated (stack_frac<0.1)

| variant | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|
| best | a | 63 | 30.6 | +30.6 | 71.8 | 218.7 | 9/18/27 |
| best | c | 63 | 13.3 | +1.2 | 33.1 | 87.2 | 16/22/39 |
| best | b | 63 | 10.0 | -1.1 | 19.6 | 38.6 | 18/31/46 |
| cons | a | 63 | 30.6 | +30.6 | 71.8 | 218.7 | 9/18/27 |
| cons | c | 63 | 13.3 | +1.2 | 33.1 | 87.2 | 16/22/39 |
| cons | b | 63 | 9.9 | -1.2 | 18.9 | 37.8 | 17/32/45 |
| baseline R4 stack | - | 63 | 16.5 | +7.9 | 28.4 | 56.0 | 13/23/35 |

### clean subset: stacked (>=0.1)

| variant | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|
| best | a | 91 | 40.1 | -14.9 | 50.1 | 98.6 | 2/10/26 |
| best | c | 91 | 24.3 | +5.1 | 64.3 | 211.0 | 14/24/40 |
| best | b | 91 | 28.8 | +8.0 | 58.1 | 143.6 | 9/13/38 |
| cons | a | 91 | 40.1 | -14.9 | 50.1 | 98.6 | 2/10/26 |
| cons | c | 91 | 24.3 | +5.1 | 64.3 | 211.0 | 14/24/40 |
| cons | b | 91 | 26.8 | +8.1 | 51.9 | 123.6 | 8/19/39 |
| baseline R4 stack | - | 91 | 25.0 | -3.0 | 34.7 | 67.8 | 12/21/37 |

### clean subset: rigid

| variant | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|
| best | a | 76 | 40.6 | +31.0 | 58.2 | 115.4 | 2/8/21 |
| best | c | 76 | 16.4 | +1.1 | 31.6 | 83.1 | 13/22/43 |
| best | b | 76 | 18.6 | -1.8 | 30.7 | 80.9 | 11/18/41 |
| cons | a | 76 | 40.6 | +31.0 | 58.2 | 115.4 | 2/8/21 |
| cons | c | 76 | 16.4 | +1.1 | 31.6 | 83.1 | 13/22/43 |
| cons | b | 76 | 14.9 | -4.4 | 30.4 | 81.1 | 9/26/44 |
| baseline R4 stack | - | 76 | 23.5 | +2.0 | 30.2 | 60.6 | 7/16/30 |

### clean subset: soft

| variant | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|
| best | a | 64 | 25.3 | -16.3 | 44.0 | 94.2 | 9/19/30 |
| best | c | 64 | 16.9 | +2.3 | 59.6 | 232.2 | 17/23/34 |
| best | b | 64 | 15.6 | +2.7 | 52.7 | 146.8 | 15/23/38 |
| cons | a | 64 | 25.3 | -16.3 | 44.0 | 94.2 | 9/19/30 |
| cons | c | 64 | 16.9 | +2.3 | 59.6 | 232.2 | 17/23/34 |
| cons | b | 64 | 16.7 | +4.4 | 47.0 | 111.7 | 14/23/35 |
| baseline R4 stack | - | 64 | 14.3 | +1.6 | 33.6 | 64.4 | 17/26/38 |

### clean subset: sauce/topping

| variant | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|
| best | a | 14 | 100.2 | +100.2 | 131.8 | 259.9 | 0/1/2 |
| best | c | 14 | 90.3 | +90.3 | 122.7 | 306.3 | 0/1/2 |
| best | b | 14 | 42.3 | -3.8 | 57.7 | 138.7 | 1/3/5 |
| cons | a | 14 | 100.2 | +100.2 | 131.8 | 259.9 | 0/1/2 |
| cons | c | 14 | 90.3 | +90.3 | 122.7 | 306.3 | 0/1/2 |
| cons | b | 14 | 25.3 | +7.7 | 42.4 | 92.5 | 2/2/5 |
| baseline R4 stack | - | 14 | 28.5 | +1.8 | 35.7 | 69.0 | 1/2/4 |

Baselines on the same items: R4 stack 163 | 21.5 | +0.6 | 33.3 | 70.5 | 26/46/76

Clean-mesh subset (|mesh/gt-1|<8%): R4 stack 154 | 21.5 | +1.6 | 32.1 | 66.2 | 25/44/72

Learned model on the same items: 163 | 14.4 | -2.4 | 24.2 | 61.8 | 36/61/101

## Paired scene-clustered bootstrap of the change in median APE (skin4, all scored items; negative = better than the comparison)

| variant | rule | vs R4 stack: change [95 % CI] | vs learned model: change [95 % CI] (items with a learned prediction) |
|---|---|---|---|
| best | a | +18.3 [+7.3, +26.1] | +25.4 [+13.8, +32.8] |
| best | c | -0.8 [-5.9, +3.7] | +6.3 [-0.0, +12.3] |
| best | b | -3.4 [-6.5, +2.2] | +3.7 [-0.4, +10.3] |
| cons | a | +18.3 [+7.3, +26.1] | +25.4 [+13.8, +32.8] |
| cons | c | -0.8 [-5.9, +3.7] | +6.3 [-0.0, +12.3] |
| cons | b | -4.3 [-8.0, +2.2] | +2.9 [-1.4, +9.9] |

## Scene-total error (sum over ALL items of a scene, rule volumes vs sum of gt_ml; median over scenes of |est/gt - 1| and signed)

| variant | rule | scenes | median abs | median signed |
|---|---|---|---|---|
| best | a | 50 | 7.6 | +2.6 |
| best | c | 50 | 7.6 | +2.6 |
| best | b | 50 | 7.6 | +2.6 |
| cons | a | 50 | 7.6 | +2.6 |
| cons | c | 50 | 7.6 | +2.6 |
| cons | b | 50 | 7.6 | +2.6 |

## Decomposition (voxel-based; fractions of the item's GT mesh volume; median |.| over items)

| variant | skin | rule | n | |partition| med | |pile| med | |total| med | partition p90 | pile p90 |
|---|---|---|---|---|---|---|---|---|
| best | skin0 | a | 163 | 23.4 | 13.9 | 39.9 | 137.1 | 52.2 |
| best | skin0 | c | 163 | 10.2 | 12.7 | 19.7 | 118.8 | 73.7 |
| best | skin0 | b | 163 | 9.3 | 13.4 | 19.2 | 63.4 | 72.9 |
| best | skin4 | a | 163 | 23.4 | 13.9 | 39.9 | 137.1 | 52.2 |
| best | skin4 | c | 163 | 10.2 | 12.7 | 19.7 | 118.8 | 73.7 |
| best | skin4 | b | 163 | 9.3 | 13.4 | 18.3 | 65.6 | 73.5 |
| best | skin10 | a | 163 | 23.4 | 13.9 | 39.9 | 137.1 | 52.2 |
| best | skin10 | c | 163 | 10.2 | 12.7 | 19.7 | 118.8 | 73.7 |
| best | skin10 | b | 163 | 11.7 | 13.6 | 19.2 | 80.6 | 70.9 |
| cons | skin0 | a | 163 | 23.4 | 13.9 | 39.9 | 137.1 | 52.2 |
| cons | skin0 | c | 163 | 10.2 | 12.7 | 19.7 | 118.8 | 73.7 |
| cons | skin0 | b | 163 | 9.3 | 13.8 | 17.4 | 57.2 | 73.6 |
| cons | skin4 | a | 163 | 23.4 | 13.9 | 39.9 | 137.1 | 52.2 |
| cons | skin4 | c | 163 | 10.2 | 12.7 | 19.7 | 118.8 | 73.7 |
| cons | skin4 | b | 163 | 9.2 | 13.9 | 17.5 | 57.0 | 73.7 |
| cons | skin10 | a | 163 | 23.4 | 13.9 | 39.9 | 137.1 | 52.2 |
| cons | skin10 | c | 163 | 10.2 | 12.7 | 19.7 | 118.8 | 73.7 |
| cons | skin10 | b | 163 | 9.5 | 14.2 | 19.5 | 82.0 | 70.9 |

## Touching pairs: GT volume of an item assigned to its partner (fraction of the item's GT volume), by kind pair

| variant | skin | rule | pair kind | n item-sides | median | p90 |
|---|---|---|---|---|---|---|
| best | skin4 | a | all | 336 | 0.5 | 19.7 |
| best | skin4 | a | rigid-rigid | 96 | 0.8 | 14.9 |
| best | skin4 | a | rigid-sauce | 20 | 0.0 | 46.8 |
| best | skin4 | a | rigid-soft | 140 | 0.0 | 23.7 |
| best | skin4 | a | sauce-sauce | 2 | 9.5 | 12.9 |
| best | skin4 | a | sauce-soft | 26 | 3.3 | 21.1 |
| best | skin4 | a | soft-soft | 52 | 0.8 | 10.1 |
| best | skin4 | c | all | 392 | 1.0 | 10.4 |
| best | skin4 | c | rigid-rigid | 100 | 1.1 | 8.5 |
| best | skin4 | c | rigid-sauce | 22 | 0.0 | 11.7 |
| best | skin4 | c | rigid-soft | 162 | 0.5 | 7.8 |
| best | skin4 | c | sauce-sauce | 2 | 8.6 | 12.4 |
| best | skin4 | c | sauce-soft | 30 | 4.6 | 15.4 |
| best | skin4 | c | soft-soft | 76 | 1.6 | 20.8 |
| best | skin4 | b | all | 406 | 0.5 | 12.4 |
| best | skin4 | b | rigid-rigid | 102 | 0.6 | 10.3 |
| best | skin4 | b | rigid-sauce | 22 | 0.2 | 9.8 |
| best | skin4 | b | rigid-soft | 170 | 0.1 | 7.7 |
| best | skin4 | b | sauce-sauce | 2 | 4.7 | 4.9 |
| best | skin4 | b | sauce-soft | 32 | 4.1 | 33.1 |
| best | skin4 | b | soft-soft | 78 | 1.7 | 20.5 |
| cons | skin4 | a | all | 336 | 0.5 | 19.7 |
| cons | skin4 | a | rigid-rigid | 96 | 0.8 | 14.9 |
| cons | skin4 | a | rigid-sauce | 20 | 0.0 | 46.8 |
| cons | skin4 | a | rigid-soft | 140 | 0.0 | 23.7 |
| cons | skin4 | a | sauce-sauce | 2 | 9.5 | 12.9 |
| cons | skin4 | a | sauce-soft | 26 | 3.3 | 21.1 |
| cons | skin4 | a | soft-soft | 52 | 0.8 | 10.1 |
| cons | skin4 | c | all | 392 | 1.0 | 10.4 |
| cons | skin4 | c | rigid-rigid | 100 | 1.1 | 8.5 |
| cons | skin4 | c | rigid-sauce | 22 | 0.0 | 11.7 |
| cons | skin4 | c | rigid-soft | 162 | 0.5 | 7.8 |
| cons | skin4 | c | sauce-sauce | 2 | 8.6 | 12.4 |
| cons | skin4 | c | sauce-soft | 30 | 4.6 | 15.4 |
| cons | skin4 | c | soft-soft | 76 | 1.6 | 20.8 |
| cons | skin4 | b | all | 402 | 0.6 | 13.0 |
| cons | skin4 | b | rigid-rigid | 100 | 0.7 | 8.5 |
| cons | skin4 | b | rigid-sauce | 20 | 0.2 | 12.2 |
| cons | skin4 | b | rigid-soft | 170 | 0.2 | 8.1 |
| cons | skin4 | b | sauce-sauce | 2 | 4.7 | 4.9 |
| cons | skin4 | b | sauce-soft | 32 | 4.0 | 16.5 |
| cons | skin4 | b | soft-soft | 78 | 2.1 | 19.4 |
| cons | skin4 | a | all | 336 | 0.5 | 19.7 |
| cons | skin4 | a | rigid-rigid | 96 | 0.8 | 14.9 |
| cons | skin4 | a | rigid-sauce | 20 | 0.0 | 46.8 |
| cons | skin4 | a | rigid-soft | 140 | 0.0 | 23.7 |
| cons | skin4 | a | sauce-sauce | 2 | 9.5 | 12.9 |
| cons | skin4 | a | sauce-soft | 26 | 3.3 | 21.1 |
| cons | skin4 | a | soft-soft | 52 | 0.8 | 10.1 |
| cons | skin4 | c | all | 392 | 1.0 | 10.4 |
| cons | skin4 | c | rigid-rigid | 100 | 1.1 | 8.5 |
| cons | skin4 | c | rigid-sauce | 22 | 0.0 | 11.7 |
| cons | skin4 | c | rigid-soft | 162 | 0.5 | 7.8 |
| cons | skin4 | c | sauce-sauce | 2 | 8.6 | 12.4 |
| cons | skin4 | c | sauce-soft | 30 | 4.6 | 15.4 |
| cons | skin4 | c | soft-soft | 76 | 1.6 | 20.8 |
| cons | skin4 | b | all | 402 | 0.6 | 13.0 |
| cons | skin4 | b | rigid-rigid | 100 | 0.7 | 8.5 |
| cons | skin4 | b | rigid-sauce | 20 | 0.2 | 12.2 |
| cons | skin4 | b | rigid-soft | 170 | 0.2 | 8.1 |
| cons | skin4 | b | sauce-sauce | 2 | 4.7 | 4.9 |
| cons | skin4 | b | sauce-soft | 32 | 4.0 | 16.5 |
| cons | skin4 | b | soft-soft | 78 | 2.1 | 19.4 |

## Registration (items with a fit): median centre error mm / residual mm / scale vs mesh


Scene budget: S volume vs sum GT per scene (median ratio) = 1.026
Unclaimed fraction of S (b, skin4, L1) median: 0.294
