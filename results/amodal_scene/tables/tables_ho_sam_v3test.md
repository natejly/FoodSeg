# amodal_scene tables  (20 scenes from /home/cpsc4900_njl36/scratch_cpsc4900/cpsc4900_njl36/amodal2/ho_sam_v3test)

## Item volume by variant x rule x skin (all items with GT mesh; est vs gt_ml)

| variant | skin | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|---|
| best | skin0 | a | 54 | 33.2 | -2.6 | 63.9 | 143.8 | 9/15/24 |
| best | skin0 | c | 54 | 12.7 | -0.3 | 48.6 | 121.8 | 15/22/32 |
| best | skin0 | b | 54 | 15.2 | +4.5 | 37.1 | 100.1 | 10/21/31 |
| best | skin4 | a | 54 | 33.2 | -2.6 | 63.9 | 143.8 | 9/15/24 |
| best | skin4 | c | 54 | 12.7 | -0.3 | 48.6 | 121.8 | 15/22/32 |
| best | skin4 | b | 54 | 17.8 | +5.6 | 36.3 | 86.4 | 10/21/30 |
| best | skin10 | a | 54 | 33.2 | -2.6 | 63.9 | 143.8 | 9/15/24 |
| best | skin10 | c | 54 | 12.7 | -0.3 | 48.6 | 121.8 | 15/22/32 |
| best | skin10 | b | 54 | 14.3 | +2.9 | 36.7 | 81.6 | 12/20/32 |
| cons | skin0 | a | 54 | 33.2 | -2.6 | 63.9 | 143.8 | 9/15/24 |
| cons | skin0 | c | 54 | 12.7 | -0.3 | 48.6 | 121.8 | 15/22/32 |
| cons | skin0 | b | 54 | 19.7 | +5.2 | 38.4 | 114.6 | 10/22/27 |
| cons | skin4 | a | 54 | 33.2 | -2.6 | 63.9 | 143.8 | 9/15/24 |
| cons | skin4 | c | 54 | 12.7 | -0.3 | 48.6 | 121.8 | 15/22/32 |
| cons | skin4 | b | 54 | 19.6 | +4.8 | 37.7 | 94.1 | 11/22/28 |
| cons | skin10 | a | 54 | 33.2 | -2.6 | 63.9 | 143.8 | 9/15/24 |
| cons | skin10 | c | 54 | 12.7 | -0.3 | 48.6 | 121.8 | 15/22/32 |
| cons | skin10 | b | 54 | 12.2 | +3.4 | 38.5 | 110.0 | 12/24/32 |

## Same, CLEAN subset (GT mesh volume within 8 % of gt_ml and observed points within 4 mm median of the GT mesh at GT pose)

| variant | skin | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|---|
| best | skin0 | a | 47 | 36.1 | -2.1 | 69.7 | 220.5 | 9/14/20 |
| best | skin0 | c | 47 | 12.6 | +1.7 | 52.6 | 175.4 | 15/21/28 |
| best | skin0 | b | 47 | 13.8 | +8.5 | 38.0 | 112.3 | 9/19/28 |
| best | skin4 | a | 47 | 36.1 | -2.1 | 69.7 | 220.5 | 9/14/20 |
| best | skin4 | c | 47 | 12.6 | +1.7 | 52.6 | 175.4 | 15/21/28 |
| best | skin4 | b | 47 | 13.9 | +8.1 | 37.9 | 103.4 | 9/19/27 |
| best | skin10 | a | 47 | 36.1 | -2.1 | 69.7 | 220.5 | 9/14/20 |
| best | skin10 | c | 47 | 12.6 | +1.7 | 52.6 | 175.4 | 15/21/28 |
| best | skin10 | b | 47 | 12.8 | +4.6 | 39.2 | 102.3 | 11/18/28 |
| cons | skin0 | a | 47 | 36.1 | -2.1 | 69.7 | 220.5 | 9/14/20 |
| cons | skin0 | c | 47 | 12.6 | +1.7 | 52.6 | 175.4 | 15/21/28 |
| cons | skin0 | b | 47 | 17.0 | +6.8 | 39.5 | 124.2 | 9/20/25 |
| cons | skin4 | a | 47 | 36.1 | -2.1 | 69.7 | 220.5 | 9/14/20 |
| cons | skin4 | c | 47 | 12.6 | +1.7 | 52.6 | 175.4 | 15/21/28 |
| cons | skin4 | b | 47 | 18.3 | +8.2 | 39.5 | 109.9 | 10/21/26 |
| cons | skin10 | a | 47 | 36.1 | -2.1 | 69.7 | 220.5 | 9/14/20 |
| cons | skin10 | c | 47 | 12.6 | +1.7 | 52.6 | 175.4 | 15/21/28 |
| cons | skin10 | b | 47 | 11.4 | +4.7 | 41.1 | 122.3 | 11/22/28 |

### clean subset: isolated (stack_frac<0.1)

| variant | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|
| best | a | 22 | 41.1 | +41.1 | 104.9 | 334.9 | 4/6/8 |
| best | c | 22 | 16.8 | +2.2 | 72.6 | 290.2 | 7/10/12 |
| best | b | 22 | 15.5 | +2.2 | 41.0 | 139.5 | 5/10/13 |
| cons | a | 22 | 41.1 | +41.1 | 104.9 | 334.9 | 4/6/8 |
| cons | c | 22 | 16.8 | +2.2 | 72.6 | 290.2 | 7/10/12 |
| cons | b | 22 | 13.8 | -0.5 | 44.1 | 164.9 | 6/11/12 |
| baseline R4 stack | - | 22 | 9.3 | +9.3 | 75.5 | 320.3 | 2/12/13 |

### clean subset: stacked (>=0.1)

| variant | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|
| best | a | 25 | 29.4 | -15.9 | 38.6 | 89.9 | 5/8/12 |
| best | c | 25 | 10.7 | -2.3 | 35.0 | 90.3 | 8/11/16 |
| best | b | 25 | 13.6 | +8.5 | 35.2 | 86.2 | 4/9/14 |
| cons | a | 25 | 29.4 | -15.9 | 38.6 | 89.9 | 5/8/12 |
| cons | c | 25 | 10.7 | -2.3 | 35.0 | 90.3 | 8/11/16 |
| cons | b | 25 | 18.3 | +8.6 | 35.5 | 92.8 | 4/10/14 |
| baseline R4 stack | - | 25 | 9.1 | -2.3 | 21.6 | 54.1 | 6/14/16 |

### clean subset: rigid

| variant | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|
| best | a | 14 | 41.1 | +40.3 | 39.9 | 59.5 | 3/3/4 |
| best | c | 14 | 15.4 | +2.2 | 25.4 | 51.4 | 3/5/8 |
| best | b | 14 | 14.9 | +14.2 | 27.2 | 51.9 | 2/6/8 |
| cons | a | 14 | 41.1 | +40.3 | 39.9 | 59.5 | 3/3/4 |
| cons | c | 14 | 15.4 | +2.2 | 25.4 | 51.4 | 3/5/8 |
| cons | b | 14 | 7.9 | +7.6 | 24.5 | 48.9 | 3/8/8 |
| baseline R4 stack | - | 14 | 7.9 | +3.7 | 24.6 | 55.4 | 2/9/9 |

### clean subset: soft

| variant | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|
| best | a | 29 | 29.4 | -10.7 | 75.4 | 311.8 | 5/10/14 |
| best | c | 29 | 9.7 | -2.1 | 61.1 | 273.4 | 12/16/20 |
| best | b | 29 | 13.6 | +8.0 | 45.9 | 154.2 | 7/12/17 |
| cons | a | 29 | 29.4 | -10.7 | 75.4 | 311.8 | 5/10/14 |
| cons | c | 29 | 9.7 | -2.1 | 61.1 | 273.4 | 12/16/20 |
| cons | b | 29 | 16.9 | +8.2 | 47.8 | 182.0 | 7/13/17 |
| baseline R4 stack | - | 29 | 9.4 | +5.1 | 60.5 | 288.7 | 5/15/18 |

### clean subset: sauce/topping

| variant | rule | n | med APE | signed | mean | p90 | <5/10/20 |
|---|---|---|---|---|---|---|---|
| best | a | 4 | 85.9 | +79.3 | 132.0 | 296.0 | 1/1/2 |
| best | c | 4 | 85.1 | +85.1 | 85.9 | 100.8 | 0/0/0 |
| best | b | 4 | 18.9 | -4.5 | 17.5 | 23.2 | 0/1/2 |
| cons | a | 4 | 85.9 | +79.3 | 132.0 | 296.0 | 1/1/2 |
| cons | c | 4 | 85.1 | +85.1 | 85.9 | 100.8 | 0/0/0 |
| cons | b | 4 | 24.5 | +3.2 | 32.1 | 49.7 | 0/0/1 |
| baseline R4 stack | - | 4 | 20.5 | +15.0 | 25.7 | 50.5 | 1/2/2 |

Baselines on the same items: R4 stack 54 | 9.3 | +4.7 | 43.2 | 84.9 | 9/28/32

Clean-mesh subset (|mesh/gt-1|<8%): R4 stack 47 | 9.3 | +5.1 | 46.8 | 93.2 | 8/26/29

Learned model on the same items: 54 | 13.4 | -2.3 | 34.3 | 79.5 | 11/21/37

## Paired scene-clustered bootstrap of the change in median APE (skin4, all scored items; negative = better than the comparison)

| variant | rule | vs R4 stack: change [95 % CI] | vs learned model: change [95 % CI] (items with a learned prediction) |
|---|---|---|---|
| best | a | +23.9 [+1.9, +31.3] | +19.9 [+0.8, +27.3] |
| best | c | +3.4 [-8.3, +10.7] | -0.7 [-4.0, +7.4] |
| best | b | +8.5 [-5.8, +14.2] | +4.5 [-2.7, +10.9] |
| cons | a | +23.9 [+1.9, +31.3] | +19.9 [+0.8, +27.3] |
| cons | c | +3.4 [-8.3, +10.7] | -0.7 [-4.0, +7.4] |
| cons | b | +10.3 [-4.1, +16.3] | +6.3 [-3.6, +12.7] |

## Scene-total error (sum over ALL items of a scene, rule volumes vs sum of gt_ml; median over scenes of |est/gt - 1| and signed)

| variant | rule | scenes | median abs | median signed |
|---|---|---|---|---|
| best | a | 20 | 9.5 | +4.5 |
| best | c | 20 | 9.5 | +4.5 |
| best | b | 20 | 9.5 | +4.5 |
| cons | a | 20 | 9.5 | +4.5 |
| cons | c | 20 | 9.5 | +4.5 |
| cons | b | 20 | 9.5 | +4.5 |

## Decomposition (voxel-based; fractions of the item's GT mesh volume; median |.| over items)

| variant | skin | rule | n | |partition| med | |pile| med | |total| med | partition p90 | pile p90 |
|---|---|---|---|---|---|---|---|---|
| best | skin0 | a | 54 | 25.3 | 11.0 | 35.2 | 157.1 | 46.9 |
| best | skin0 | c | 54 | 13.1 | 11.0 | 14.8 | 129.6 | 55.8 |
| best | skin0 | b | 54 | 7.3 | 11.6 | 17.1 | 71.8 | 74.5 |
| best | skin4 | a | 54 | 25.3 | 11.0 | 35.2 | 157.1 | 46.9 |
| best | skin4 | c | 54 | 13.1 | 11.0 | 14.8 | 129.6 | 55.8 |
| best | skin4 | b | 54 | 7.7 | 11.4 | 18.4 | 71.4 | 74.6 |
| best | skin10 | a | 54 | 25.3 | 11.0 | 35.2 | 157.1 | 46.9 |
| best | skin10 | c | 54 | 13.1 | 11.0 | 14.8 | 129.6 | 55.8 |
| best | skin10 | b | 54 | 10.8 | 11.1 | 16.4 | 76.9 | 57.6 |
| cons | skin0 | a | 54 | 25.3 | 11.0 | 35.2 | 157.1 | 46.9 |
| cons | skin0 | c | 54 | 13.1 | 11.0 | 14.8 | 129.6 | 55.8 |
| cons | skin0 | b | 54 | 7.3 | 12.0 | 20.1 | 72.3 | 74.6 |
| cons | skin4 | a | 54 | 25.3 | 11.0 | 35.2 | 157.1 | 46.9 |
| cons | skin4 | c | 54 | 13.1 | 11.0 | 14.8 | 129.6 | 55.8 |
| cons | skin4 | b | 54 | 7.8 | 11.9 | 19.8 | 71.9 | 74.7 |
| cons | skin10 | a | 54 | 25.3 | 11.0 | 35.2 | 157.1 | 46.9 |
| cons | skin10 | c | 54 | 13.1 | 11.0 | 14.8 | 129.6 | 55.8 |
| cons | skin10 | b | 54 | 11.6 | 11.1 | 13.4 | 77.7 | 56.7 |

## Touching pairs: GT volume of an item assigned to its partner (fraction of the item's GT volume), by kind pair

| variant | skin | rule | pair kind | n item-sides | median | p90 |
|---|---|---|---|---|---|---|
| best | skin4 | a | all | 78 | 1.1 | 23.8 |
| best | skin4 | a | rigid-rigid | 16 | 0.2 | 19.1 |
| best | skin4 | a | rigid-sauce | 2 | 20.4 | 36.6 |
| best | skin4 | a | rigid-soft | 34 | 0.1 | 8.0 |
| best | skin4 | a | sauce-soft | 10 | 3.6 | 23.5 |
| best | skin4 | a | soft-soft | 16 | 1.7 | 35.4 |
| best | skin4 | c | all | 92 | 1.4 | 11.2 |
| best | skin4 | c | rigid-rigid | 16 | 2.7 | 6.6 |
| best | skin4 | c | rigid-sauce | 2 | 2.1 | 2.9 |
| best | skin4 | c | rigid-soft | 38 | 0.2 | 5.7 |
| best | skin4 | c | sauce-soft | 10 | 6.7 | 12.1 |
| best | skin4 | c | soft-soft | 26 | 1.1 | 26.0 |
| best | skin4 | b | all | 92 | 1.0 | 16.7 |
| best | skin4 | b | rigid-rigid | 16 | 1.7 | 4.9 |
| best | skin4 | b | rigid-sauce | 2 | 8.8 | 15.8 |
| best | skin4 | b | rigid-soft | 38 | 0.3 | 3.2 |
| best | skin4 | b | sauce-soft | 10 | 3.5 | 19.4 |
| best | skin4 | b | soft-soft | 26 | 2.0 | 25.6 |
| cons | skin4 | a | all | 78 | 1.1 | 23.8 |
| cons | skin4 | a | rigid-rigid | 16 | 0.2 | 19.1 |
| cons | skin4 | a | rigid-sauce | 2 | 20.4 | 36.6 |
| cons | skin4 | a | rigid-soft | 34 | 0.1 | 8.0 |
| cons | skin4 | a | sauce-soft | 10 | 3.6 | 23.5 |
| cons | skin4 | a | soft-soft | 16 | 1.7 | 35.4 |
| cons | skin4 | c | all | 92 | 1.4 | 11.2 |
| cons | skin4 | c | rigid-rigid | 16 | 2.7 | 6.6 |
| cons | skin4 | c | rigid-sauce | 2 | 2.1 | 2.9 |
| cons | skin4 | c | rigid-soft | 38 | 0.2 | 5.7 |
| cons | skin4 | c | sauce-soft | 10 | 6.7 | 12.1 |
| cons | skin4 | c | soft-soft | 26 | 1.1 | 26.0 |
| cons | skin4 | b | all | 92 | 1.1 | 9.8 |
| cons | skin4 | b | rigid-rigid | 16 | 1.7 | 6.2 |
| cons | skin4 | b | rigid-sauce | 2 | 1.3 | 1.4 |
| cons | skin4 | b | rigid-soft | 38 | 0.2 | 3.2 |
| cons | skin4 | b | sauce-soft | 10 | 3.4 | 19.8 |
| cons | skin4 | b | soft-soft | 26 | 2.0 | 27.0 |
| cons | skin4 | a | all | 78 | 1.1 | 23.8 |
| cons | skin4 | a | rigid-rigid | 16 | 0.2 | 19.1 |
| cons | skin4 | a | rigid-sauce | 2 | 20.4 | 36.6 |
| cons | skin4 | a | rigid-soft | 34 | 0.1 | 8.0 |
| cons | skin4 | a | sauce-soft | 10 | 3.6 | 23.5 |
| cons | skin4 | a | soft-soft | 16 | 1.7 | 35.4 |
| cons | skin4 | c | all | 92 | 1.4 | 11.2 |
| cons | skin4 | c | rigid-rigid | 16 | 2.7 | 6.6 |
| cons | skin4 | c | rigid-sauce | 2 | 2.1 | 2.9 |
| cons | skin4 | c | rigid-soft | 38 | 0.2 | 5.7 |
| cons | skin4 | c | sauce-soft | 10 | 6.7 | 12.1 |
| cons | skin4 | c | soft-soft | 26 | 1.1 | 26.0 |
| cons | skin4 | b | all | 92 | 1.1 | 9.8 |
| cons | skin4 | b | rigid-rigid | 16 | 1.7 | 6.2 |
| cons | skin4 | b | rigid-sauce | 2 | 1.3 | 1.4 |
| cons | skin4 | b | rigid-soft | 38 | 0.2 | 3.2 |
| cons | skin4 | b | sauce-soft | 10 | 3.4 | 19.8 |
| cons | skin4 | b | soft-soft | 26 | 2.0 | 27.0 |

## Registration (items with a fit): median centre error mm / residual mm / scale vs mesh


Scene budget: S volume vs sum GT per scene (median ratio) = 1.045
Unclaimed fraction of S (b, skin4, L1) median: 0.316
