# Family M (masks-first) against the automatic order, 21 DEV plate scenes

Scene-clustered percentile bootstrap, B = 10000, seed 0 per statistic, paired by (scene, item); the statistics are the frozen scorer's. 21 scenes, 66 scored items. Exploratory (docs/CONFIRM_PREREG.md B15): no label, no adjustment.

## Absolute (automatic order | masks-first order M)

| arm | capture | order | median APE % | median signed % (found) | median signed % (all) | per-plate kcal APE % | per-plate kcal signed % | RNRI price % | extras / scene | crashed |
|---|---|---|---|---|---|---|---|---|---|---|
| BASE | stock | automatic | 13.3 [9.8, 18.9] | 4.7 [-6.0, 10.2] | 4.7 [-6.0, 10.2] | 32.0 [18.6, 66.7] | -31.9 [-43.9, 4.9] | 47.0 | 0.29 | 0 |
| BASE | stock | M | 14.0 [9.2, 20.3] | 9.2 [0.8, 15.1] | 9.2 [0.8, 15.1] | 32.1 [15.4, 45.2] | -18.5 [-42.6, 5.7] | 47.0 | 0.29 | 0 |
| CAP | T2 | automatic | 9.5 [5.8, 13.5] | -0.4 [-5.8, 3.2] | -0.4 [-5.8, 3.2] | 40.8 [23.3, 48.6] | -29.1 [-45.4, -8.2] | 50.0 | 0.52 | 0 |
| CAP | T2 | M | 10.7 [6.4, 15.0] | 0.2 [-6.0, 4.9] | 0.2 [-6.0, 4.9] | 39.4 [24.1, 47.7] | -28.3 [-44.1, -9.3] | 50.0 | 0.52 | 0 |
| SEG | stock | automatic | 12.8 [8.6, 19.4] | 6.0 [-2.8, 12.2] | 6.0 [-2.8, 12.2] | 18.2 [12.8, 28.5] | -8.6 [-18.4, 7.2] | 71.2 | 0.00 | 0 |
| SEG | stock | M | 13.6 [8.8, 18.2] | 8.9 [3.6, 15.4] | 8.9 [3.6, 15.4] | 18.1 [12.2, 30.9] | -7.0 [-18.1, 12.2] | 71.2 | 0.00 | 0 |
| FROZEN1 | T2 | automatic | 10.0 [6.3, 15.3] | 0.1 [-5.4, 4.3] | 0.1 [-5.4, 4.3] | 21.8 [5.7, 31.5] | -2.9 [-21.8, 1.5] | 71.2 | 0.19 | 0 |
| FROZEN1 | T2 | M | 11.1 [6.7, 15.5] | 2.3 [-4.5, 5.5] | 2.3 [-4.5, 5.5] | 17.9 [7.0, 32.6] | -5.7 [-17.9, 3.5] | 71.2 | 0.19 | 0 |

## M minus automatic, paired (scene-clustered 95 % CI; difference of medians)

| arm | median APE (points) | median signed error, all items (points) | per-scan volume APE (points) | per-plate kcal APE (points) | per-plate kcal signed (points) | RNRI price (pp) | items better / worse (APE) |
|---|---|---|---|---|---|---|---|
| BASE | +0.7 [-2.8, +3.6] | +4.5 [+0.5, +14.2] | +1.5 [-0.7, +3.7] | +0.0 [-21.5, +2.5] | +13.4 [-0.9, +16.5] | +0.0 [+0.0, +0.0] | 44 % / 56 % |
| CAP | +1.2 [-1.6, +3.5] | +0.7 [-1.5, +3.5] | -0.4 [-4.1, +2.9] | -1.4 [-2.7, +4.4] | +0.8 [-2.1, +2.7] | +0.0 [+0.0, +0.0] | 41 % / 56 % |
| SEG | +0.8 [-5.2, +3.7] | +2.9 [-0.7, +11.0] | +0.9 [-3.5, +3.3] | -0.1 [-9.1, +12.5] | +1.6 [-0.9, +23.2] | +0.0 [+0.0, +0.0] | 41 % / 59 % |
| FROZEN1 | +1.1 [-1.3, +3.3] | +2.2 [-1.3, +3.2] | -2.3 [-4.0, +2.0] | -3.9 [-3.9, +3.1] | -2.7 [-4.6, +3.9] | +0.0 [+0.0, +0.0] | 41 % / 56 % |

## Contrasts inside each family (arm of the claim minus comparator; negative APE = better); C1 = FROZEN1 - BASE is the pre-registered primary contrast

| id | contrast | family | median APE (points) | median signed error (points) | RNRI price (pp) | per-plate kcal APE (points) | per-scan volume APE (points) |
|---|---|---|---|---|---|---|---|
| C1 | FROZEN1 - BASE | automatic | -3.3 [-9.3, +1.8] | -4.6 [-9.6, +4.6] | +24.2 [+9.8, +39.7] | -10.2 [-44.9, +1.9] | +1.2 [-6.2, +4.8] |
| C1 | FROZEN1-M - BASE-M | M | -2.9 [-9.8, +2.2] | -6.9 [-15.4, -1.4] | +24.2 [+9.8, +39.7] | -14.1 [-35.6, +4.1] | -2.6 [-10.9, +4.0] |
| C2 | CAP - BASE | automatic | -3.8 [-9.9, +0.6] | -5.1 [-10.8, +2.8] | +3.0 [-4.6, +9.7] | +8.8 [-21.3, +15.0] | +1.2 [-6.1, +6.0] |
| C2 | CAP-M - BASE-M | M | -3.3 [-11.0, +1.9] | -9.0 [-16.4, -3.1] | +3.0 [-4.6, +9.7] | +7.4 [-4.5, +15.7] | -0.7 [-10.5, +6.8] |
| C3 | SEG - BASE | automatic | -0.5 [-3.1, +2.1] | +1.3 [+0.0, +6.6] | +24.2 [+9.2, +40.5] | -13.8 [-49.1, +0.0] | +1.0 [-0.6, +2.4] |
| C3 | SEG-M - BASE-M | M | -0.4 [-5.1, +1.3] | -0.3 [-3.6, +3.7] | +24.2 [+9.2, +40.5] | -14.0 [-30.4, +3.4] | +0.4 [-5.9, +2.9] |
| C4 | FROZEN1 - CAP | automatic | +0.5 [-1.4, +3.6] | +0.5 [-0.0, +3.6] | +21.2 [+7.1, +36.4] | -19.0 [-36.4, +2.4] | +0.0 [-3.7, +2.9] |
| C4 | FROZEN1-M - CAP-M | M | +0.4 [-1.0, +3.5] | +2.1 [-0.2, +5.4] | +21.2 [+7.1, +36.4] | -21.5 [-36.0, +4.2] | -1.9 [-4.6, +1.2] |
| C5 | FROZEN1 - SEG | automatic | -2.8 [-9.7, +3.4] | -6.0 [-11.8, +1.0] | +0.0 [-4.6, +4.2] | +3.6 [-13.2, +13.3] | +0.2 [-6.2, +4.2] |
| C5 | FROZEN1-M - SEG-M | M | -2.5 [-8.1, +3.3] | -6.6 [-15.7, -2.3] | +0.0 [-4.6, +4.2] | -0.2 [-12.4, +13.8] | -3.0 [-8.9, +3.5] |

Difference of the two primary contrasts, (FROZEN1-M - BASE-M) - (FROZEN1 - BASE), median APE: +0.4 [-3.5, +4.6] points (66 items, 21 scenes).

## Refinement decision and carve gate: automatic order against M (per arm, scenes)

| arm | capture | scenes | automatic refine_mode | M refine_mode | decisions that differ (share) | refused -> refined | refined -> refused | carve gate agrees | items with abs change > 2 % | item change median (p10, p90; min, max) % |
|---|---|---|---|---|---|---|---|---|---|---|
| BASE | stock | 21 | refine 20, refused 1 | refine 20, refused 1 | 2 (10 %) | 1 | 1 | 20 / 21 | 27 of 66 | +0.97 (-0.9, +29.1; -4.2, +210.1) |
| CAP | T2 | 21 | refine 20, refused 1 | refine 20, refused 1 | 0 (0 %) | 0 | 0 | 21 / 21 | 30 of 66 | +0.85 (-2.5, +4.3; -5.9, +20.7) |
| SEG | stock | 21 | refine 20, refused 1 | refine 19, refused 2 | 3 (14 %) | 1 | 2 | 20 / 21 | 26 of 66 | +0.92 (-1.5, +19.4; -14.4, +210.1) |
| FROZEN1 | T2 | 21 | refine 20, refused 1 | refine 20, refused 1 | 0 (0 %) | 0 | 0 | 21 / 21 | 28 of 66 | +0.91 (-1.3, +3.6; -5.9, +20.7) |

Scenes whose decision differs (automatic [mode, gain_all, gain_obj] -> M [mode, gain_all, gain_obj]; per-item volume change %):

* BASE s901010: ['refused', 0.6745806612816464, 0.7282719156372741] -> ['refine', 0.6790717605064056, 0.7234545151485564]; items [54.15, 81.56, 210.1, 28.69]
* BASE s902008: ['refine', 0.5802500196576224, 0.6279866678682913] -> ['refused', 0.5845297836517206, 0.6298066896908897]; items [10.18, -4.24, 29.44, 55.89, 160.99]
* SEG s901010: ['refused', 0.6745806612816464, 0.7282719156372741] -> ['refine', 0.6790717605064056, 0.7234545151485564]; items [54.15, 81.56, 210.1, 28.69]
* SEG s902008: ['refine', 0.5802500196576224, 0.6279866678682913] -> ['refused', 0.5845297836517206, 0.6298066896908897]; items [10.18, -4.24, 29.44, 55.89, 160.99]
* SEG s902052: ['refine', 0.48289376278453855, 0.5865587841163982] -> ['refused', 0.47983194558266573, 0.5458393920859959]; items [-14.42, -11.48]

Carve gate (estimator chosen per scene; True = space carving, False = plane closing): BASE automatic {'False': 7, 'True': 14}, M {'False': 6, 'True': 15}; CAP automatic {'False': 9, 'True': 12}, M {'False': 9, 'True': 12}; SEG automatic {'False': 7, 'True': 14}, M {'False': 6, 'True': 15}; FROZEN1 automatic {'False': 9, 'True': 12}, M {'False': 9, 'True': 12}

