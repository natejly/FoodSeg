# amodal_scene tables  (50 scenes from /home/cpsc4900_njl36/scratch_cpsc4900/cpsc4900_njl36/amodal2/ho_nomesh_v4)

## Item volume by variant x rule x skin (all items with GT mesh; est vs gt_ml)

| variant | skin | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|---|
| nomesh | skin0 | a | 177 | 43.0 | +3.1 | 181.7 | 281.1 | 12/29/55 |
| nomesh | skin0 | c | 177 | 24.0 | +5.8 | 128.1 | 374.6 | 31/47/81 |
| nomesh | skin0 | b | 177 | 24.0 | +5.8 | 128.1 | 374.6 | 31/47/81 |
| nomesh | skin0 | s | 177 | 20.8 | -0.5 | 47.4 | 83.7 | 41/62/85 |
| nomesh | skin4 | a | 177 | 43.0 | +3.1 | 181.7 | 281.1 | 12/29/55 |
| nomesh | skin4 | c | 177 | 24.0 | +5.8 | 128.1 | 374.6 | 31/47/81 |
| nomesh | skin4 | b | 177 | 24.3 | +6.3 | 128.3 | 374.6 | 33/47/81 |
| nomesh | skin4 | s | 177 | 20.8 | -0.5 | 47.4 | 83.7 | 41/62/85 |
| nomesh | skin10 | a | 177 | 43.0 | +3.1 | 181.7 | 281.1 | 12/29/55 |
| nomesh | skin10 | c | 177 | 24.0 | +5.8 | 128.1 | 374.6 | 31/47/81 |
| nomesh | skin10 | b | 177 | 24.4 | +9.5 | 131.6 | 371.7 | 25/41/83 |
| nomesh | skin10 | s | 177 | 20.8 | -0.5 | 47.4 | 83.7 | 41/62/85 |

## Same, CLEAN subset (GT mesh volume within 8 % of gt_ml and observed points within 4 mm median of the GT mesh at GT pose)

| variant | skin | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|---|
| nomesh | skin0 | a | 154 | 39.5 | +0.7 | 59.0 | 120.1 | 11/28/53 |
| nomesh | skin0 | c | 154 | 19.6 | +3.2 | 51.5 | 137.5 | 30/46/79 |
| nomesh | skin0 | b | 154 | 19.6 | +3.2 | 51.5 | 137.5 | 30/46/79 |
| nomesh | skin0 | s | 154 | 18.8 | -1.8 | 28.0 | 65.2 | 39/57/79 |
| nomesh | skin4 | a | 154 | 39.5 | +0.7 | 59.0 | 120.1 | 11/28/53 |
| nomesh | skin4 | c | 154 | 19.6 | +3.2 | 51.5 | 137.5 | 30/46/79 |
| nomesh | skin4 | b | 154 | 19.6 | +3.7 | 51.7 | 137.2 | 32/46/79 |
| nomesh | skin4 | s | 154 | 18.8 | -1.8 | 28.0 | 65.2 | 39/57/79 |
| nomesh | skin10 | a | 154 | 39.5 | +0.7 | 59.0 | 120.1 | 11/28/53 |
| nomesh | skin10 | c | 154 | 19.6 | +3.2 | 51.5 | 137.5 | 30/46/79 |
| nomesh | skin10 | b | 154 | 19.6 | +4.4 | 52.8 | 145.2 | 24/40/81 |
| nomesh | skin10 | s | 154 | 18.8 | -1.8 | 28.0 | 65.2 | 39/57/79 |

### clean subset: isolated (stack_frac<0.1)

| variant | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|
| nomesh | a | 63 | 30.6 | +30.6 | 71.8 | 218.7 | 9/18/27 |
| nomesh | c | 63 | 13.3 | +1.2 | 33.1 | 87.2 | 16/22/39 |
| nomesh | b | 63 | 13.3 | +1.2 | 33.4 | 88.9 | 16/22/39 |
| nomesh | s | 63 | 8.1 | -0.7 | 18.8 | 53.7 | 22/32/41 |
| baseline R4 stack | - | 63 | 16.5 | +7.9 | 28.4 | 56.0 | 13/23/35 |

### clean subset: stacked (>=0.1)

| variant | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|
| nomesh | a | 91 | 40.1 | -14.9 | 50.1 | 98.6 | 2/10/26 |
| nomesh | c | 91 | 24.3 | +5.1 | 64.3 | 211.0 | 14/24/40 |
| nomesh | b | 91 | 24.5 | +4.8 | 64.3 | 210.8 | 16/24/40 |
| nomesh | s | 91 | 23.7 | -2.6 | 34.3 | 79.3 | 17/25/38 |
| baseline R4 stack | - | 91 | 25.0 | -3.0 | 34.7 | 67.8 | 12/21/37 |

### clean subset: rigid

| variant | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|
| nomesh | a | 76 | 40.6 | +31.0 | 58.2 | 115.4 | 2/8/21 |
| nomesh | c | 76 | 16.4 | +1.1 | 31.6 | 83.1 | 13/22/43 |
| nomesh | b | 76 | 16.2 | +0.7 | 31.7 | 80.9 | 15/22/43 |
| nomesh | s | 76 | 20.7 | +1.7 | 31.3 | 80.1 | 16/29/37 |
| baseline R4 stack | - | 76 | 23.5 | +2.0 | 30.2 | 60.6 | 7/16/30 |

### clean subset: soft

| variant | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|
| nomesh | a | 64 | 25.3 | -16.3 | 44.0 | 94.2 | 9/19/30 |
| nomesh | c | 64 | 16.9 | +2.3 | 59.6 | 232.2 | 17/23/34 |
| nomesh | b | 64 | 16.7 | +2.6 | 59.6 | 232.6 | 17/23/34 |
| nomesh | s | 64 | 12.4 | -2.5 | 20.2 | 51.4 | 21/26/39 |
| baseline R4 stack | - | 64 | 14.3 | +1.6 | 33.6 | 64.4 | 17/26/38 |

### clean subset: sauce/topping

| variant | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|
| nomesh | a | 14 | 100.2 | +100.2 | 131.8 | 259.9 | 0/1/2 |
| nomesh | c | 14 | 90.3 | +90.3 | 122.7 | 306.3 | 0/1/2 |
| nomesh | b | 14 | 91.2 | +91.2 | 124.0 | 305.3 | 0/1/2 |
| nomesh | s | 14 | 51.0 | -51.0 | 45.7 | 71.0 | 2/2/3 |
| baseline R4 stack | - | 14 | 28.5 | +1.8 | 35.7 | 69.0 | 1/2/4 |

Baselines on the same items: R4 stack 177 | 23.7 | +2.9 | 116.2 | 174.3 | 26/46/76

Clean-mesh subset (|mesh/gt-1|<8%): R4 stack 154 | 21.5 | +1.6 | 32.1 | 66.2 | 25/44/72

Learned model on the same items: 177 | 14.7 | -1.8 | 25.8 | 67.6 | 37/64/106

## Paired scene-clustered bootstrap of the change in median APE (skin4, all scored items; negative = better than the comparison)

| variant | rule | vs R4 stack: change [95 % CI] | vs learned model: change [95 % CI] (items with a learned prediction) |
|---|---|---|---|
| nomesh | a | +19.3 [+11.2, +30.3] | +28.4 [+18.2, +40.3] |
| nomesh | c | +0.3 [-5.6, +5.3] | +9.3 [+1.5, +15.6] |
| nomesh | b | +0.5 [-5.5, +4.7] | +9.6 [+1.4, +15.0] |
| nomesh | s | -2.9 [-8.5, +2.1] | +6.1 [-1.2, +11.9] |

## Scene-total error (sum over ALL items of a scene, rule volumes vs sum of gt_ml; median over scenes of |est/gt - 1| and signed)

| variant | rule | scenes | median abs | median signed |
|---|---|---|---|---|
| nomesh | a | 50 | 7.6 | +2.6 |
| nomesh | c | 50 | 7.6 | +2.6 |
| nomesh | b | 50 | 7.6 | +2.6 |
| nomesh | s | 50 | 6.7 | -1.4 |

## Decomposition (voxel-based; fractions of the item's GT mesh volume; median |.| over items)

| variant | skin | rule | n | |partition| med | |pile| med | |total| med | partition p90 | pile p90 |
|---|---|---|---|---|---|---|---|---|
| nomesh | skin0 | a | 163 | 23.4 | 13.9 | 39.9 | 137.1 | 52.2 |
| nomesh | skin0 | c | 163 | 10.2 | 12.7 | 19.7 | 118.8 | 73.7 |
| nomesh | skin0 | b | 163 | 10.2 | 12.7 | 19.7 | 118.8 | 73.7 |
| nomesh | skin0 | s | 163 | 5.9 | 14.6 | 18.8 | 34.7 | 66.5 |
| nomesh | skin4 | a | 163 | 23.4 | 13.9 | 39.9 | 137.1 | 52.2 |
| nomesh | skin4 | c | 163 | 10.2 | 12.7 | 19.7 | 118.8 | 73.7 |
| nomesh | skin4 | b | 163 | 10.2 | 12.7 | 19.7 | 119.5 | 73.7 |
| nomesh | skin4 | s | 163 | 5.9 | 14.6 | 18.8 | 34.7 | 66.5 |
| nomesh | skin10 | a | 163 | 23.4 | 13.9 | 39.9 | 137.1 | 52.2 |
| nomesh | skin10 | c | 163 | 10.2 | 12.7 | 19.7 | 118.8 | 73.7 |
| nomesh | skin10 | b | 163 | 11.5 | 12.9 | 19.7 | 132.9 | 70.9 |
| nomesh | skin10 | s | 163 | 5.9 | 14.6 | 18.8 | 34.7 | 66.5 |

## Touching pairs: GT volume of an item assigned to its partner (fraction of the item's GT volume), by kind pair

| variant | skin | rule | pair kind | n item-sides | median | p90 |
|---|---|---|---|---|---|---|
| nomesh | skin4 | a | all | 336 | 0.5 | 19.7 |
| nomesh | skin4 | a | rigid-rigid | 96 | 0.8 | 14.9 |
| nomesh | skin4 | a | rigid-sauce | 20 | 0.0 | 46.8 |
| nomesh | skin4 | a | rigid-soft | 140 | 0.0 | 23.7 |
| nomesh | skin4 | a | sauce-sauce | 2 | 9.5 | 12.9 |
| nomesh | skin4 | a | sauce-soft | 26 | 3.3 | 21.1 |
| nomesh | skin4 | a | soft-soft | 52 | 0.8 | 10.1 |
| nomesh | skin4 | c | all | 392 | 1.0 | 10.4 |
| nomesh | skin4 | c | rigid-rigid | 100 | 1.1 | 8.5 |
| nomesh | skin4 | c | rigid-sauce | 22 | 0.0 | 11.7 |
| nomesh | skin4 | c | rigid-soft | 162 | 0.5 | 7.8 |
| nomesh | skin4 | c | sauce-sauce | 2 | 8.6 | 12.4 |
| nomesh | skin4 | c | sauce-soft | 30 | 4.6 | 15.4 |
| nomesh | skin4 | c | soft-soft | 76 | 1.6 | 20.8 |
| nomesh | skin4 | b | all | 392 | 0.9 | 10.4 |
| nomesh | skin4 | b | rigid-rigid | 100 | 1.2 | 8.9 |
| nomesh | skin4 | b | rigid-sauce | 22 | 0.0 | 11.7 |
| nomesh | skin4 | b | rigid-soft | 162 | 0.5 | 7.3 |
| nomesh | skin4 | b | sauce-sauce | 2 | 9.3 | 12.6 |
| nomesh | skin4 | b | sauce-soft | 30 | 4.4 | 16.0 |
| nomesh | skin4 | b | soft-soft | 76 | 1.6 | 20.7 |
| nomesh | skin4 | s | all | 390 | 0.5 | 10.1 |
| nomesh | skin4 | s | rigid-rigid | 100 | 0.5 | 9.6 |
| nomesh | skin4 | s | rigid-sauce | 20 | 0.3 | 13.4 |
| nomesh | skin4 | s | rigid-soft | 166 | 0.3 | 4.8 |
| nomesh | skin4 | s | sauce-sauce | 2 | 5.6 | 9.0 |
| nomesh | skin4 | s | sauce-soft | 30 | 3.3 | 17.5 |
| nomesh | skin4 | s | soft-soft | 72 | 1.1 | 15.9 |
| nomesh | skin4 | a | all | 336 | 0.5 | 19.7 |
| nomesh | skin4 | a | rigid-rigid | 96 | 0.8 | 14.9 |
| nomesh | skin4 | a | rigid-sauce | 20 | 0.0 | 46.8 |
| nomesh | skin4 | a | rigid-soft | 140 | 0.0 | 23.7 |
| nomesh | skin4 | a | sauce-sauce | 2 | 9.5 | 12.9 |
| nomesh | skin4 | a | sauce-soft | 26 | 3.3 | 21.1 |
| nomesh | skin4 | a | soft-soft | 52 | 0.8 | 10.1 |
| nomesh | skin4 | c | all | 392 | 1.0 | 10.4 |
| nomesh | skin4 | c | rigid-rigid | 100 | 1.1 | 8.5 |
| nomesh | skin4 | c | rigid-sauce | 22 | 0.0 | 11.7 |
| nomesh | skin4 | c | rigid-soft | 162 | 0.5 | 7.8 |
| nomesh | skin4 | c | sauce-sauce | 2 | 8.6 | 12.4 |
| nomesh | skin4 | c | sauce-soft | 30 | 4.6 | 15.4 |
| nomesh | skin4 | c | soft-soft | 76 | 1.6 | 20.8 |
| nomesh | skin4 | b | all | 392 | 0.9 | 10.4 |
| nomesh | skin4 | b | rigid-rigid | 100 | 1.2 | 8.9 |
| nomesh | skin4 | b | rigid-sauce | 22 | 0.0 | 11.7 |
| nomesh | skin4 | b | rigid-soft | 162 | 0.5 | 7.3 |
| nomesh | skin4 | b | sauce-sauce | 2 | 9.3 | 12.6 |
| nomesh | skin4 | b | sauce-soft | 30 | 4.4 | 16.0 |
| nomesh | skin4 | b | soft-soft | 76 | 1.6 | 20.7 |
| nomesh | skin4 | s | all | 390 | 0.5 | 10.1 |
| nomesh | skin4 | s | rigid-rigid | 100 | 0.5 | 9.6 |
| nomesh | skin4 | s | rigid-sauce | 20 | 0.3 | 13.4 |
| nomesh | skin4 | s | rigid-soft | 166 | 0.3 | 4.8 |
| nomesh | skin4 | s | sauce-sauce | 2 | 5.6 | 9.0 |
| nomesh | skin4 | s | sauce-soft | 30 | 3.3 | 17.5 |
| nomesh | skin4 | s | soft-soft | 72 | 1.1 | 15.9 |

## Registration (items with a fit): median centre error mm / residual mm / scale vs mesh


Scene budget: S volume vs sum GT per scene (median ratio) = 1.026
Unclaimed fraction of S (b, skin4, L1) median: 0.846
