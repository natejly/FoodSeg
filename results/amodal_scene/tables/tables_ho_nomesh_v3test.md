# amodal_scene tables  (20 scenes from /home/cpsc4900_njl36/scratch_cpsc4900/cpsc4900_njl36/amodal2/ho_nomesh_v3test)

## Item volume by variant x rule x skin (all items with GT mesh; est vs gt_ml)

| variant | skin | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|---|
| nomesh | skin0 | a | 60 | 37.4 | -0.8 | 164.4 | 338.7 | 9/15/24 |
| nomesh | skin0 | c | 60 | 16.8 | +1.7 | 142.0 | 293.8 | 15/22/32 |
| nomesh | skin0 | b | 60 | 16.8 | +1.7 | 142.0 | 293.8 | 15/22/32 |
| nomesh | skin0 | s | 60 | 27.7 | +8.2 | 62.3 | 199.2 | 9/17/26 |
| nomesh | skin4 | a | 60 | 37.4 | -0.8 | 164.4 | 338.7 | 9/15/24 |
| nomesh | skin4 | c | 60 | 16.8 | +1.7 | 142.0 | 293.8 | 15/22/32 |
| nomesh | skin4 | b | 60 | 16.0 | +1.7 | 142.5 | 293.5 | 15/23/31 |
| nomesh | skin4 | s | 60 | 27.7 | +8.2 | 62.3 | 199.2 | 9/17/26 |
| nomesh | skin10 | a | 60 | 37.4 | -0.8 | 164.4 | 338.7 | 9/15/24 |
| nomesh | skin10 | c | 60 | 16.8 | +1.7 | 142.0 | 293.8 | 15/22/32 |
| nomesh | skin10 | b | 60 | 17.8 | +1.5 | 147.8 | 294.4 | 11/25/31 |
| nomesh | skin10 | s | 60 | 27.7 | +8.2 | 62.3 | 199.2 | 9/17/26 |

## Same, CLEAN subset (GT mesh volume within 8 % of gt_ml and observed points within 4 mm median of the GT mesh at GT pose)

| variant | skin | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|---|
| nomesh | skin0 | a | 47 | 36.1 | -2.1 | 69.7 | 220.5 | 9/14/20 |
| nomesh | skin0 | c | 47 | 12.6 | +1.7 | 52.6 | 175.4 | 15/21/28 |
| nomesh | skin0 | b | 47 | 12.6 | +1.7 | 52.6 | 175.4 | 15/21/28 |
| nomesh | skin0 | s | 47 | 18.2 | +7.8 | 50.5 | 93.1 | 9/17/24 |
| nomesh | skin4 | a | 47 | 36.1 | -2.1 | 69.7 | 220.5 | 9/14/20 |
| nomesh | skin4 | c | 47 | 12.6 | +1.7 | 52.6 | 175.4 | 15/21/28 |
| nomesh | skin4 | b | 47 | 14.1 | +1.7 | 52.8 | 175.2 | 15/21/27 |
| nomesh | skin4 | s | 47 | 18.2 | +7.8 | 50.5 | 93.1 | 9/17/24 |
| nomesh | skin10 | a | 47 | 36.1 | -2.1 | 69.7 | 220.5 | 9/14/20 |
| nomesh | skin10 | c | 47 | 12.6 | +1.7 | 52.6 | 175.4 | 15/21/28 |
| nomesh | skin10 | b | 47 | 14.1 | +0.9 | 54.1 | 189.2 | 11/23/27 |
| nomesh | skin10 | s | 47 | 18.2 | +7.8 | 50.5 | 93.1 | 9/17/24 |

### clean subset: isolated (stack_frac<0.1)

| variant | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|
| nomesh | a | 22 | 41.1 | +41.1 | 104.9 | 334.9 | 4/6/8 |
| nomesh | c | 22 | 16.8 | +2.2 | 72.6 | 290.2 | 7/10/12 |
| nomesh | b | 22 | 16.0 | +2.7 | 72.6 | 290.4 | 7/10/12 |
| nomesh | s | 22 | 16.5 | +8.2 | 49.9 | 96.7 | 6/10/12 |
| baseline R4 stack | - | 22 | 9.3 | +9.3 | 75.5 | 320.3 | 2/12/13 |

### clean subset: stacked (>=0.1)

| variant | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|
| nomesh | a | 25 | 29.4 | -15.9 | 38.6 | 89.9 | 5/8/12 |
| nomesh | c | 25 | 10.7 | -2.3 | 35.0 | 90.3 | 8/11/16 |
| nomesh | b | 25 | 10.6 | -1.9 | 35.4 | 90.8 | 8/11/15 |
| nomesh | s | 25 | 27.7 | +7.2 | 51.0 | 79.2 | 3/7/12 |
| baseline R4 stack | - | 25 | 9.1 | -2.3 | 21.6 | 54.1 | 6/14/16 |

### clean subset: rigid

| variant | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|
| nomesh | a | 14 | 41.1 | +40.3 | 39.9 | 59.5 | 3/3/4 |
| nomesh | c | 14 | 15.4 | +2.2 | 25.4 | 51.4 | 3/5/8 |
| nomesh | b | 14 | 14.7 | +2.7 | 25.4 | 51.5 | 3/5/8 |
| nomesh | s | 14 | 16.5 | +11.8 | 23.7 | 57.9 | 2/6/8 |
| baseline R4 stack | - | 14 | 7.9 | +3.7 | 24.6 | 55.4 | 2/9/9 |

### clean subset: soft

| variant | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|
| nomesh | a | 29 | 29.4 | -10.7 | 75.4 | 311.8 | 5/10/14 |
| nomesh | c | 29 | 9.7 | -2.1 | 61.1 | 273.4 | 12/16/20 |
| nomesh | b | 29 | 9.7 | -1.9 | 61.2 | 273.6 | 12/16/19 |
| nomesh | s | 29 | 16.8 | +7.2 | 61.6 | 220.2 | 7/11/16 |
| baseline R4 stack | - | 29 | 9.4 | +5.1 | 60.5 | 288.7 | 5/15/18 |

### clean subset: sauce/topping

| variant | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|
| nomesh | a | 4 | 85.9 | +79.3 | 132.0 | 296.0 | 1/1/2 |
| nomesh | c | 4 | 85.1 | +85.1 | 85.9 | 100.8 | 0/0/0 |
| nomesh | b | 4 | 83.2 | +83.2 | 88.0 | 107.1 | 0/0/0 |
| nomesh | s | 4 | 56.3 | -56.3 | 63.4 | 88.6 | 0/0/0 |
| baseline R4 stack | - | 4 | 20.5 | +15.0 | 25.7 | 50.5 | 1/2/2 |

Baselines on the same items: R4 stack 60 | 16.2 | +6.1 | 126.8 | 337.1 | 9/28/32

Clean-mesh subset (|mesh/gt-1|<8%): R4 stack 47 | 9.3 | +5.1 | 46.8 | 93.2 | 8/26/29

Learned model on the same items: 60 | 13.8 | -1.0 | 35.8 | 85.8 | 11/23/39

## Paired scene-clustered bootstrap of the change in median APE (skin4, all scored items; negative = better than the comparison)

| variant | rule | vs R4 stack: change [95 % CI] | vs learned model: change [95 % CI] (items with a learned prediction) |
|---|---|---|---|
| nomesh | a | +21.2 [+2.6, +31.7] | +23.6 [+2.3, +39.5] |
| nomesh | c | +0.6 [-9.3, +11.4] | +3.0 [-3.4, +12.7] |
| nomesh | b | -0.2 [-8.8, +12.0] | +2.2 [-3.3, +12.5] |
| nomesh | s | +11.5 [-5.9, +25.3] | +13.9 [-0.0, +28.5] |

## Scene-total error (sum over ALL items of a scene, rule volumes vs sum of gt_ml; median over scenes of |est/gt - 1| and signed)

| variant | rule | scenes | median abs | median signed |
|---|---|---|---|---|
| nomesh | a | 20 | 9.5 | +4.5 |
| nomesh | c | 20 | 9.5 | +4.5 |
| nomesh | b | 20 | 9.5 | +4.5 |
| nomesh | s | 20 | 7.7 | +4.1 |

## Decomposition (voxel-based; fractions of the item's GT mesh volume; median |.| over items)

| variant | skin | rule | n | |partition| med | |pile| med | |total| med | partition p90 | pile p90 |
|---|---|---|---|---|---|---|---|---|
| nomesh | skin0 | a | 54 | 25.3 | 11.0 | 35.2 | 157.1 | 46.9 |
| nomesh | skin0 | c | 54 | 13.1 | 11.0 | 14.8 | 129.6 | 55.8 |
| nomesh | skin0 | b | 54 | 13.1 | 11.0 | 14.8 | 129.6 | 55.8 |
| nomesh | skin0 | s | 54 | 4.0 | 13.4 | 21.3 | 42.6 | 74.0 |
| nomesh | skin4 | a | 54 | 25.3 | 11.0 | 35.2 | 157.1 | 46.9 |
| nomesh | skin4 | c | 54 | 13.1 | 11.0 | 14.8 | 129.6 | 55.8 |
| nomesh | skin4 | b | 54 | 13.1 | 11.1 | 14.8 | 127.6 | 56.0 |
| nomesh | skin4 | s | 54 | 4.0 | 13.4 | 21.3 | 42.6 | 74.0 |
| nomesh | skin10 | a | 54 | 25.3 | 11.0 | 35.2 | 157.1 | 46.9 |
| nomesh | skin10 | c | 54 | 13.1 | 11.0 | 14.8 | 129.6 | 55.8 |
| nomesh | skin10 | b | 54 | 14.9 | 11.1 | 14.5 | 138.3 | 56.5 |
| nomesh | skin10 | s | 54 | 4.0 | 13.4 | 21.3 | 42.6 | 74.0 |

## Touching pairs: GT volume of an item assigned to its partner (fraction of the item's GT volume), by kind pair

| variant | skin | rule | pair kind | n item-sides | median | p90 |
|---|---|---|---|---|---|---|
| nomesh | skin4 | a | all | 78 | 1.1 | 23.8 |
| nomesh | skin4 | a | rigid-rigid | 16 | 0.2 | 19.1 |
| nomesh | skin4 | a | rigid-sauce | 2 | 20.4 | 36.6 |
| nomesh | skin4 | a | rigid-soft | 34 | 0.1 | 8.0 |
| nomesh | skin4 | a | sauce-soft | 10 | 3.6 | 23.5 |
| nomesh | skin4 | a | soft-soft | 16 | 1.7 | 35.4 |
| nomesh | skin4 | c | all | 92 | 1.4 | 11.2 |
| nomesh | skin4 | c | rigid-rigid | 16 | 2.7 | 6.6 |
| nomesh | skin4 | c | rigid-sauce | 2 | 2.1 | 2.9 |
| nomesh | skin4 | c | rigid-soft | 38 | 0.2 | 5.7 |
| nomesh | skin4 | c | sauce-soft | 10 | 6.7 | 12.1 |
| nomesh | skin4 | c | soft-soft | 26 | 1.1 | 26.0 |
| nomesh | skin4 | b | all | 92 | 1.4 | 10.9 |
| nomesh | skin4 | b | rigid-rigid | 16 | 2.6 | 7.0 |
| nomesh | skin4 | b | rigid-sauce | 2 | 2.1 | 2.9 |
| nomesh | skin4 | b | rigid-soft | 38 | 0.2 | 5.7 |
| nomesh | skin4 | b | sauce-soft | 10 | 6.9 | 13.5 |
| nomesh | skin4 | b | soft-soft | 26 | 1.1 | 26.1 |
| nomesh | skin4 | s | all | 102 | 0.4 | 13.8 |
| nomesh | skin4 | s | rigid-rigid | 18 | 1.0 | 9.7 |
| nomesh | skin4 | s | rigid-sauce | 2 | 5.6 | 10.1 |
| nomesh | skin4 | s | rigid-soft | 40 | 0.1 | 3.0 |
| nomesh | skin4 | s | sauce-soft | 10 | 0.4 | 33.9 |
| nomesh | skin4 | s | soft-soft | 32 | 0.5 | 19.2 |
| nomesh | skin4 | a | all | 78 | 1.1 | 23.8 |
| nomesh | skin4 | a | rigid-rigid | 16 | 0.2 | 19.1 |
| nomesh | skin4 | a | rigid-sauce | 2 | 20.4 | 36.6 |
| nomesh | skin4 | a | rigid-soft | 34 | 0.1 | 8.0 |
| nomesh | skin4 | a | sauce-soft | 10 | 3.6 | 23.5 |
| nomesh | skin4 | a | soft-soft | 16 | 1.7 | 35.4 |
| nomesh | skin4 | c | all | 92 | 1.4 | 11.2 |
| nomesh | skin4 | c | rigid-rigid | 16 | 2.7 | 6.6 |
| nomesh | skin4 | c | rigid-sauce | 2 | 2.1 | 2.9 |
| nomesh | skin4 | c | rigid-soft | 38 | 0.2 | 5.7 |
| nomesh | skin4 | c | sauce-soft | 10 | 6.7 | 12.1 |
| nomesh | skin4 | c | soft-soft | 26 | 1.1 | 26.0 |
| nomesh | skin4 | b | all | 92 | 1.4 | 10.9 |
| nomesh | skin4 | b | rigid-rigid | 16 | 2.6 | 7.0 |
| nomesh | skin4 | b | rigid-sauce | 2 | 2.1 | 2.9 |
| nomesh | skin4 | b | rigid-soft | 38 | 0.2 | 5.7 |
| nomesh | skin4 | b | sauce-soft | 10 | 6.9 | 13.5 |
| nomesh | skin4 | b | soft-soft | 26 | 1.1 | 26.1 |
| nomesh | skin4 | s | all | 102 | 0.4 | 13.8 |
| nomesh | skin4 | s | rigid-rigid | 18 | 1.0 | 9.7 |
| nomesh | skin4 | s | rigid-sauce | 2 | 5.6 | 10.1 |
| nomesh | skin4 | s | rigid-soft | 40 | 0.1 | 3.0 |
| nomesh | skin4 | s | sauce-soft | 10 | 0.4 | 33.9 |
| nomesh | skin4 | s | soft-soft | 32 | 0.5 | 19.2 |

## Registration (items with a fit): median centre error mm / residual mm / scale vs mesh


Scene budget: S volume vs sum GT per scene (median ratio) = 1.045
Unclaimed fraction of S (b, skin4, L1) median: 0.809
