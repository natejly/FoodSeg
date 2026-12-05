# E-sim: the volume estimators under a coverage gap (docs/COV_GAP.md sections 3 and 4)

Written by `python -m eval.covgap_sim_stats tables` from `results/covgap/sim/inputs/cvg_sim_items_slim.csv` (the collected items of batch `cvg_sim`), `subsets.tsv` and the committed split file; nothing is typed in. 46 DEV scenes of EASY-single at the standard capture T0 (24 frames), GT masks, both sensor models (ip, v3b), rung B unless a heading says NP; one row = (scene, sensor, nominal gap, placement); four placements per gap above 0, pooled. Intervals: 95 % category-clustered bootstrap, B = 10000, seed 20261206, the same draws everywhere; the category of a row is its scene's category in `results/voldial/easy_split_v2.tsv`. APE = 100 |V - truth| / truth, signed = 100 (V - truth) / truth; worse-sensor score = the larger of the two sensors' median APE (interval from the replicate-wise maximum); 'change' = the score at gap G minus the score of the gap-0 rows of the same (scene, sensor, placement) pairs (the paired reference), points; cells show value [95 % interval].

## Cells that cannot be scanned (rule of docs/COV_GAP.md 3.2)

14 error cells, all `ValueError('high <= 0')`, all subsets with at most 3 kept frames; every rung-B subset with at most 3 kept frames (12) is an error cell; 2392 of 2392 cells present, none missing. Count per gap:

| rung | gap G | sensor | not scannable | of cells |
|---|---|---|---|---|
| B | 0 | ip | 0 | 46 |
| B | 0 | v3b | 0 | 46 |
| B | 60 | ip | 0 | 184 |
| B | 60 | v3b | 0 | 184 |
| B | 90 | ip | 0 | 184 |
| B | 90 | v3b | 0 | 184 |
| B | 120 | ip | 0 | 184 |
| B | 120 | v3b | 0 | 184 |
| B | 150 | ip | 1 | 184 |
| B | 150 | v3b | 1 | 184 |
| B | 180 | ip | 5 | 184 |
| B | 180 | v3b | 5 | 184 |
| NP | 0 | ip | 0 | 46 |
| NP | 0 | v3b | 0 | 46 |
| NP | 150 | ip | 1 | 184 |
| NP | 150 | v3b | 1 | 184 |

| rung | sensor | gap G | placement | scene | kept frames |
|---|---|---|---|---|---|
| B | ip | 150 | 2 | s998047 | 3 |
| B | ip | 180 | 0 | s998040 | 3 |
| B | ip | 180 | 2 | s998045 | 3 |
| B | ip | 180 | 2 | s998046 | 1 |
| B | ip | 180 | 2 | s998047 | 2 |
| B | ip | 180 | 2 | s998055 | 3 |
| B | v3b | 150 | 2 | s998047 | 3 |
| B | v3b | 180 | 0 | s998040 | 3 |
| B | v3b | 180 | 2 | s998045 | 3 |
| B | v3b | 180 | 2 | s998046 | 1 |
| B | v3b | 180 | 2 | s998047 | 2 |
| B | v3b | 180 | 2 | s998055 | 3 |
| NP | ip | 150 | 2 | s998047 | 3 |
| NP | v3b | 150 | 2 | s998047 | 3 |

## Rung B: score per nominal gap and estimator

### shipped gate (rung B)

| gap G | n ip / v3b | not scannable ip / v3b | median signed ip | median signed v3b | median APE ip | median APE v3b | worse-sensor score | change against gap 0 (paired) | paired reference score |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 46 / 46 | 0 / 0 | +12.7 [+10.1, +19.1] | +10.5 [+5.9, +13.4] | 16.1 [10.7, 22.7] | 12.3 [10.4, 16.1] | 16.1 [10.9, 22.7] | - | - |
| 60 | 184 / 184 | 0 / 0 | +14.1 [+10.2, +19.6] | +10.4 [+5.9, +14.1] | 15.6 [11.5, 23.1] | 13.2 [9.7, 16.2] | 15.6 [11.8, 23.1] | -0.5 [-1.5, +3.0] | 16.1 |
| 90 | 184 / 184 | 0 / 0 | +13.9 [+9.9, +20.1] | +10.2 [+5.9, +13.9] | 16.2 [11.6, 23.3] | 13.3 [10.6, 16.9] | 16.2 [11.9, 23.3] | +0.1 [-1.3, +3.4] | 16.1 |
| 120 | 184 / 184 | 0 / 0 | +13.1 [+9.0, +18.6] | +6.6 [+0.2, +11.6] | 15.8 [11.4, 21.9] | 12.5 [9.0, 15.5] | 15.8 [11.4, 21.9] | -0.3 [-2.4, +3.0] | 16.1 |
| 150 | 183 / 183 | 1 / 1 | +12.3 [+7.2, +18.5] | +2.9 [-2.0, +8.1] | 16.2 [11.6, 21.5] | 13.4 [10.1, 17.4] | 16.2 [11.8, 21.5] | +0.4 [-2.7, +4.3] | 15.9 |
| 180 | 179 / 179 | 5 / 5 | +11.6 [+6.6, +16.4] | -0.5 [-5.7, +4.0] | 14.4 [10.5, 19.0] | 12.4 [9.9, 16.2] | 14.4 [10.9, 19.0] | -1.5 [-4.9, +2.6] | 15.9 |

### forced carve (rung B)

| gap G | n ip / v3b | not scannable ip / v3b | median signed ip | median signed v3b | median APE ip | median APE v3b | worse-sensor score | change against gap 0 (paired) | paired reference score |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 46 / 46 | 0 / 0 | +12.9 [+10.2, +19.8] | +10.7 [+6.2, +14.8] | 16.5 [10.9, 23.5] | 12.8 [10.5, 16.3] | 16.5 [10.9, 23.5] | - | - |
| 60 | 184 / 184 | 0 / 0 | +14.7 [+11.2, +20.7] | +11.1 [+6.3, +14.7] | 17.0 [12.2, 23.4] | 13.8 [10.4, 16.4] | 17.0 [12.4, 23.4] | +0.5 [-1.1, +3.1] | 16.5 |
| 90 | 184 / 184 | 0 / 0 | +15.2 [+11.2, +20.7] | +10.9 [+6.1, +14.3] | 17.1 [12.3, 23.7] | 13.8 [11.0, 17.0] | 17.1 [12.4, 23.7] | +0.6 [-1.1, +3.2] | 16.5 |
| 120 | 184 / 184 | 0 / 0 | +15.8 [+11.4, +21.2] | +9.4 [+5.7, +13.3] | 17.8 [13.2, 23.7] | 13.3 [10.7, 16.4] | 17.8 [13.2, 23.7] | +1.3 [-0.7, +4.1] | 16.5 |
| 150 | 183 / 183 | 1 / 1 | +16.1 [+11.6, +21.8] | +6.9 [+3.3, +11.6] | 18.2 [13.8, 23.9] | 12.8 [10.1, 17.4] | 18.2 [13.8, 23.9] | +1.9 [-0.9, +5.1] | 16.3 |
| 180 | 179 / 179 | 5 / 5 | +17.0 [+12.8, +22.5] | +5.8 [-0.4, +9.6] | 18.2 [14.4, 24.2] | 12.2 [9.7, 16.2] | 18.2 [14.4, 24.2] | +1.9 [-1.2, +5.5] | 16.3 |

### plane closing (rung B)

| gap G | n ip / v3b | not scannable ip / v3b | median signed ip | median signed v3b | median APE ip | median APE v3b | worse-sensor score | change against gap 0 (paired) | paired reference score |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 46 / 46 | 0 / 0 | +0.7 [-2.8, +8.0] | -0.1 [-3.0, +3.4] | 7.7 [3.1, 12.1] | 5.8 [3.1, 8.9] | 7.7 [4.1, 12.1] | - | - |
| 60 | 184 / 184 | 0 / 0 | +0.4 [-2.8, +7.9] | -0.6 [-3.1, +3.5] | 7.1 [3.3, 12.4] | 6.2 [3.9, 8.9] | 7.1 [4.3, 12.4] | -0.6 [-1.6, +0.9] | 7.7 |
| 90 | 184 / 184 | 0 / 0 | +0.7 [-2.4, +7.9] | -1.2 [-3.7, +3.2] | 7.9 [4.3, 12.6] | 7.1 [4.8, 9.5] | 7.9 [5.0, 12.6] | +0.3 [-1.2, +1.9] | 7.7 |
| 120 | 184 / 184 | 0 / 0 | +0.6 [-2.5, +7.8] | -2.6 [-4.8, +1.2] | 8.1 [4.7, 13.2] | 8.0 [5.7, 11.0] | 8.1 [5.7, 13.2] | +0.4 [-1.0, +3.0] | 7.7 |
| 150 | 183 / 183 | 1 / 1 | +0.1 [-3.3, +7.6] | -4.3 [-8.3, -0.1] | 8.7 [5.4, 13.7] | 10.2 [6.8, 15.8] | 10.2 [6.9, 15.8] | +2.2 [-0.3, +7.2] | 8.0 |
| 180 | 179 / 179 | 5 / 5 | +0.2 [-4.2, +7.6] | -6.0 [-13.4, -2.7] | 9.4 [6.9, 12.9] | 11.5 [8.1, 16.2] | 11.5 [8.3, 16.5] | +3.5 [-0.2, +9.2] | 8.0 |

### BL w=0.75 (rung B)

| gap G | n ip / v3b | not scannable ip / v3b | median signed ip | median signed v3b | median APE ip | median APE v3b | worse-sensor score | change against gap 0 (paired) | paired reference score |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 46 / 46 | 0 / 0 | +3.6 [-0.1, +9.7] | +2.3 [-2.1, +5.0] | 7.0 [4.4, 14.8] | 6.0 [4.4, 9.9] | 7.0 [4.9, 14.8] | - | - |
| 60 | 184 / 184 | 0 / 0 | +4.2 [+1.1, +10.6] | +2.0 [-1.7, +5.1] | 6.6 [5.2, 13.1] | 5.8 [4.2, 8.0] | 6.6 [5.2, 13.1] | -0.4 [-2.5, +1.0] | 7.0 |
| 90 | 184 / 184 | 0 / 0 | +4.1 [+0.4, +10.4] | +1.1 [-1.7, +4.7] | 7.0 [5.1, 13.5] | 6.4 [4.3, 9.6] | 7.0 [5.2, 13.5] | +0.1 [-2.1, +1.7] | 7.0 |
| 120 | 184 / 184 | 0 / 0 | +5.1 [+1.1, +10.2] | -0.4 [-2.2, +3.3] | 7.6 [5.3, 14.3] | 7.1 [4.7, 9.9] | 7.6 [5.4, 14.3] | +0.7 [-1.7, +2.2] | 7.0 |
| 150 | 183 / 183 | 1 / 1 | +4.7 [+0.6, +10.4] | -1.4 [-5.5, +2.5] | 8.3 [5.4, 15.7] | 8.6 [6.9, 13.1] | 8.6 [6.9, 15.7] | +1.4 [-1.9, +4.8] | 7.2 |
| 180 | 179 / 179 | 5 / 5 | +3.4 [+0.3, +10.5] | -4.4 [-9.7, -0.3] | 8.1 [5.5, 13.1] | 10.1 [8.1, 14.7] | 10.1 [8.1, 15.2] | +3.4 [-2.0, +7.8] | 6.8 |

### BL w=0.5 (rung B)

| gap G | n ip / v3b | not scannable ip / v3b | median signed ip | median signed v3b | median APE ip | median APE v3b | worse-sensor score | change against gap 0 (paired) | paired reference score |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 46 / 46 | 0 / 0 | +7.1 [+2.5, +13.3] | +5.4 [+0.5, +8.6] | 9.4 [5.2, 18.1] | 8.4 [5.1, 9.9] | 9.4 [5.7, 18.1] | - | - |
| 60 | 184 / 184 | 0 / 0 | +7.5 [+4.0, +13.4] | +4.7 [+0.8, +8.3] | 9.6 [5.4, 16.9] | 8.0 [4.9, 9.9] | 9.6 [5.6, 16.9] | +0.2 [-2.3, +1.8] | 9.4 |
| 90 | 184 / 184 | 0 / 0 | +7.7 [+3.3, +13.5] | +4.4 [+1.0, +8.1] | 10.0 [5.5, 17.1] | 8.4 [5.2, 10.6] | 10.0 [5.7, 17.1] | +0.6 [-2.1, +2.4] | 9.4 |
| 120 | 184 / 184 | 0 / 0 | +7.9 [+3.6, +13.5] | +3.1 [-0.5, +6.3] | 10.3 [6.7, 17.5] | 8.2 [5.7, 11.0] | 10.3 [6.8, 17.5] | +0.9 [-1.7, +2.4] | 9.4 |
| 150 | 183 / 183 | 1 / 1 | +8.8 [+4.0, +13.2] | +0.7 [-2.4, +4.8] | 10.7 [6.9, 18.3] | 8.8 [5.9, 12.7] | 10.7 [7.3, 18.3] | +1.4 [-2.1, +3.2] | 9.2 |
| 180 | 179 / 179 | 5 / 5 | +8.3 [+3.5, +13.8] | -1.7 [-7.4, +2.0] | 10.4 [6.6, 15.8] | 10.8 [7.6, 13.4] | 10.8 [8.0, 15.9] | +1.6 [-2.5, +4.6] | 9.2 |

## Rung B: the worst case for the gaps with not-scannable cells (every such cell counted as a row of infinite error)

| gap G | estimator | scored ip / v3b | not scannable ip / v3b | worst-case median APE ip | worst-case median APE v3b | worst-case worse-sensor score | scannable-only median APE ip / v3b |
|---|---|---|---|---|---|---|---|
| 150 | shipped gate | 183 / 183 | 1 / 1 | 16.3 [11.7, 21.6] | 13.4 [10.1, 17.5] | 16.3 [11.9, 21.6] | 16.2 / 13.4 |
| 150 | forced carve | 183 / 183 | 1 / 1 | 18.3 [14.1, 24.1] | 12.8 [10.1, 17.6] | 18.3 [14.1, 24.1] | 18.2 / 12.8 |
| 150 | plane closing | 183 / 183 | 1 / 1 | 8.8 [5.4, 13.9] | 10.5 [6.9, 15.8] | 10.5 [6.9, 15.8] | 8.7 / 10.2 |
| 150 | BL w=0.75 | 183 / 183 | 1 / 1 | 8.5 [5.4, 15.7] | 8.7 [6.9, 13.2] | 8.7 [6.9, 15.7] | 8.3 / 8.6 |
| 150 | BL w=0.5 | 183 / 183 | 1 / 1 | 10.7 [6.9, 18.3] | 8.9 [6.1, 12.7] | 10.7 [7.3, 18.3] | 10.7 / 8.8 |
| 180 | shipped gate | 179 / 179 | 5 / 5 | 15.4 [11.0, 19.6] | 12.8 [10.2, 16.3] | 15.4 [11.3, 19.7] | 14.4 / 12.4 |
| 180 | forced carve | 179 / 179 | 5 / 5 | 18.5 [15.1, 24.5] | 12.6 [10.0, 16.4] | 18.5 [15.1, 24.5] | 18.2 / 12.2 |
| 180 | plane closing | 179 / 179 | 5 / 5 | 9.9 [7.3, 13.4] | 12.8 [8.2, 17.3] | 12.8 [8.5, 17.3] | 9.4 / 11.5 |
| 180 | BL w=0.75 | 179 / 179 | 5 / 5 | 8.4 [5.6, 14.4] | 10.6 [8.3, 15.3] | 10.6 [8.3, 15.9] | 8.1 / 10.1 |
| 180 | BL w=0.5 | 179 / 179 | 5 / 5 | 10.7 [6.9, 16.9] | 11.0 [7.8, 14.1] | 11.0 [8.6, 16.9] | 10.4 / 10.8 |

## G* (docs/COV_GAP.md 3.4; reported, not used: A1 item 1)

Worse-sensor scores of the two arms on the same rows, per nominal gap, the difference BL w=0.75 minus the forced carve (negative = the blend is better), and the pooled leave-one-category-out score of the procedure 'the rule of 0.7 applied to {carve, BL w=0.75}' (sensitivity ii).

| gap G | forced carve | BL w=0.75 | BL minus carve | not worse (rule) | not worse (0.3 band) | LOCO procedure score | folds won by carve / BL (of categories) |
|---|---|---|---|---|---|---|---|
| 0 | 16.45 | 6.97 | -9.48 | yes | yes | 6.97 | 0 / 21 (of 21) |
| 60 | 16.99 | 6.59 | -10.40 | yes | yes | 6.59 | 0 / 21 (of 21) |
| 90 | 17.10 | 7.03 | -10.07 | yes | yes | 7.03 | 0 / 21 (of 21) |
| 120 | 17.78 | 7.64 | -10.14 | yes | yes | 7.64 | 0 / 21 (of 21) |
| 150 | 18.20 | 8.62 | -9.58 | yes | yes | 8.62 | 0 / 21 (of 21) |
| 180 | 18.20 | 10.15 | -8.05 | yes | yes | 10.15 | 0 / 21 (of 21) |

**G* by the rule of 3.4 = none**; with the 0.3-point band (sensitivity i): none.

Sensitivity iii: the same comparison on the reported-gap bins (all gaps and placements pooled):

| reported gap bin | forced carve | BL w=0.75 | BL minus carve |
|---|---|---|---|
| 0-60 | 16.85 | 6.52 | -10.33 |
| 61-90 | 13.57 | 6.68 | -6.90 |
| 91-120 | 15.60 | 7.46 | -8.15 |
| 121-150 | 16.43 | 6.52 | -9.91 |
| 151-180 | 19.29 | 9.74 | -9.54 |
| 181-210 | 19.35 | 10.45 | -8.90 |
| 211-360 | 20.92 | 7.88 | -13.04 |

The guard on E-real (docs/COV_GAP.md 0.5; mean absolute signed error over the 64 item rows of the real ablation, % of the weighed truth):

| arm | mean absolute error (%) |
|---|---|
| shipped gate | 7.65 |
| forced carve | 7.65 |
| plane closing | 4.30 |
| BL w=0.75 | 4.92 |
| BL w=0.5 | 5.75 |
| guarded arm | not defined: G* = none |

## What the shipped gate did in rung B (the branch each stock run took)

| gap G | sensor | rows | on the carve | plane: fewer than 8 views | plane: gap above 210 | plane: noise estimate outside its range |
|---|---|---|---|---|---|---|
| 0 | ip | 46 | 45 | 0 | 1 | 0 |
| 0 | v3b | 46 | 45 | 0 | 1 | 0 |
| 60 | ip | 184 | 176 | 0 | 7 | 1 |
| 60 | v3b | 184 | 176 | 0 | 7 | 1 |
| 90 | ip | 184 | 173 | 2 | 7 | 2 |
| 90 | v3b | 184 | 174 | 2 | 7 | 1 |
| 120 | ip | 184 | 156 | 2 | 24 | 2 |
| 120 | v3b | 184 | 155 | 2 | 25 | 2 |
| 150 | ip | 183 | 140 | 7 | 33 | 3 |
| 150 | v3b | 183 | 142 | 7 | 33 | 1 |
| 180 | ip | 179 | 117 | 12 | 48 | 2 |
| 180 | v3b | 179 | 108 | 12 | 58 | 1 |

## The cells with 4 to 7 kept frames (the `<n> views < 8` branch; both sensors pooled, descriptive)

| gap G | estimator | rows | kept frames min / max | median APE | median signed error |
|---|---|---|---|---|---|
| 90 | shipped gate | 4 | 5 / 6 | 33.2 [21.1, 40.5] | -33.2 [-40.5, -21.1] |
| 90 | forced carve | 4 | 5 / 6 | 9.0 [9.0, 11.1] | +4.5 [-0.8, +11.1] |
| 90 | plane closing | 4 | 5 / 6 | 33.2 [21.1, 40.5] | -33.2 [-40.5, -21.1] |
| 90 | BL w=0.75 | 4 | 5 / 6 | 25.3 [14.1, 32.4] | -25.3 [-32.4, -14.1] |
| 120 | shipped gate | 4 | 4 / 5 | 43.4 [31.1, 61.8] | -43.4 [-61.8, -31.1] |
| 120 | forced carve | 4 | 4 / 5 | 10.6 [10.6, 11.8] | -4.6 [-11.8, +5.8] |
| 120 | plane closing | 4 | 4 / 5 | 43.4 [31.1, 61.8] | -43.4 [-61.8, -31.1] |
| 120 | BL w=0.75 | 4 | 4 / 5 | 36.8 [23.3, 53.6] | -36.8 [-53.6, -23.3] |
| 150 | shipped gate | 14 | 4 / 7 | 30.7 [10.0, 49.7] | -30.2 [-49.3, -0.7] |
| 150 | forced carve | 14 | 4 / 7 | 12.0 [4.6, 36.9] | +2.9 [-19.9, +23.1] |
| 150 | plane closing | 14 | 4 / 7 | 30.7 [10.0, 49.7] | -30.2 [-49.3, -0.7] |
| 150 | BL w=0.75 | 14 | 4 / 7 | 23.8 [5.5, 46.7] | -23.5 [-45.3, +5.0] |
| 180 | shipped gate | 24 | 4 / 7 | 22.5 [12.9, 38.2] | -22.5 [-38.2, -7.1] |
| 180 | forced carve | 24 | 4 / 7 | 13.0 [9.6, 27.5] | +9.6 [-1.7, +27.5] |
| 180 | plane closing | 24 | 4 / 7 | 22.5 [12.9, 38.2] | -22.5 [-38.2, -7.1] |
| 180 | BL w=0.75 | 24 | 4 / 7 | 19.0 [12.6, 30.9] | -14.9 [-30.9, +1.6] |

## The reported and the actual gap as the axis (all gaps and placements of rung B pooled; docs/COV_GAP.md 3.3)

### By the gap the pipeline reported (fallback: the actual gap where none is printed)

| bin (degrees) | n ip / v3b (fallback) | shipped gate, worse-sensor score | forced carve, worse-sensor score | plane closing, worse-sensor score | BL w=0.75, worse-sensor score | BL w=0.5, worse-sensor score |
|---|---|---|---|---|---|---|
| 0-60 | 26 / 28 (0 / 0) | 16.8 [10.5, 23.8] | 16.8 [10.5, 23.8] | 6.3 [3.2, 14.7] | 6.5 [5.1, 17.8] | 9.5 [4.5, 19.9] |
| 61-90 | 106 / 101 (1 / 0) | 13.6 [9.3, 25.4] | 13.6 [9.3, 25.4] | 8.5 [4.9, 13.8] | 6.7 [4.8, 17.5] | 7.5 [4.7, 20.2] |
| 91-120 | 155 / 160 (1 / 1) | 15.6 [11.5, 24.1] | 15.6 [11.5, 24.1] | 8.6 [5.3, 15.4] | 7.5 [4.9, 17.1] | 9.5 [5.5, 20.4] |
| 121-150 | 164 / 163 (3 / 2) | 15.9 [11.9, 19.2] | 16.4 [12.4, 19.6] | 6.7 [4.2, 9.8] | 6.5 [4.4, 11.4] | 9.2 [5.6, 13.4] |
| 151-180 | 202 / 195 (7 / 6) | 19.3 [14.4, 25.2] | 19.3 [15.0, 25.2] | 10.9 [6.2, 17.5] | 9.7 [6.9, 17.9] | 11.4 [8.5, 20.0] |
| 181-210 | 173 / 173 (7 / 7) | 18.2 [12.0, 24.1] | 19.3 [12.0, 25.2] | 10.8 [7.4, 17.1] | 10.5 [6.9, 17.6] | 9.9 [7.0, 21.1] |
| 211-360 | 134 / 140 (14 / 13) | 8.3 [5.8, 15.5] | 20.9 [16.0, 25.7] | 8.3 [5.8, 15.5] | 7.9 [5.6, 15.5] | 12.0 [7.6, 15.4] |

### By the actual gap of the kept frames

| bin (degrees) | n ip / v3b (fallback) | shipped gate, worse-sensor score | forced carve, worse-sensor score | plane closing, worse-sensor score | BL w=0.75, worse-sensor score | BL w=0.5, worse-sensor score |
|---|---|---|---|---|---|---|
| 0-60 | 21 / 21 | 15.9 [10.4, 25.4] | 15.9 [10.4, 25.4] | 8.3 [4.4, 14.9] | 6.5 [5.1, 17.9] | 9.2 [4.7, 22.0] |
| 61-90 | 92 / 92 | 14.4 [10.2, 25.6] | 14.4 [10.2, 25.6] | 8.2 [5.1, 13.8] | 6.8 [4.9, 17.5] | 8.6 [4.5, 20.4] |
| 91-120 | 154 / 154 | 17.1 [11.3, 24.4] | 17.1 [11.3, 24.4] | 9.4 [6.0, 16.0] | 8.3 [5.4, 18.3] | 10.3 [5.5, 20.8] |
| 121-150 | 156 / 156 | 16.3 [12.5, 19.6] | 16.6 [12.8, 19.6] | 6.2 [3.7, 10.3] | 6.7 [4.9, 11.5] | 9.4 [6.4, 14.0] |
| 151-180 | 179 / 179 | 17.1 [13.7, 22.9] | 17.2 [13.8, 22.8] | 8.7 [5.9, 14.6] | 7.9 [5.5, 14.8] | 9.9 [8.0, 18.2] |
| 181-210 | 214 / 214 | 18.2 [13.5, 25.3] | 19.3 [13.9, 25.3] | 12.7 [7.4, 17.1] | 10.5 [7.0, 16.8] | 10.3 [7.3, 19.8] |
| 211-360 | 144 / 144 | 8.9 [5.8, 15.5] | 19.6 [14.9, 25.7] | 8.9 [5.8, 16.1] | 7.5 [5.7, 14.6] | 11.5 [7.1, 14.9] |

## The reported gaps of the T0 scans at gap 0 (the check of 0.6)

| rows | rows without a printed gap | min | p25 | median | p75 | max | above 60 | above 90 | above 120 | above 150 | above 180 | above 210 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pooled | 92 (0 none) | 26 | 36.0 | 68.0 | 114.0 | 241 | 48 (52 %) | 34 (37 %) | 22 (24 %) | 12 (13 %) | 3 (3 %) | 2 (2 %) |
| ip | 46 (0 none) | 26 | 36.8 | 68.0 | 113.0 | 241 | 24 (52 %) | 17 (37 %) | 11 (24 %) | 6 (13 %) | 1 (2 %) | 1 (2 %) |
| v3b | 46 (0 none) | 27 | 35.2 | 68.5 | 113.8 | 236 | 24 (52 %) | 17 (37 %) | 11 (24 %) | 6 (13 %) | 2 (4 %) | 1 (2 %) |

Round-1 errors (gap 0, rung B) split at the median reported gap of the pooled rows, 68.0 degrees:

| half | estimator | n ip / v3b | median signed ip | median signed v3b | median APE ip | median APE v3b | worse-sensor score |
|---|---|---|---|---|---|---|---|
| at or below the median | shipped gate | 24 / 23 | +11.1 [+7.3, +19.7] | +8.2 [+3.2, +11.3] | 12.7 [10.1, 22.9] | 10.5 [8.0, 13.4] | 12.7 [10.1, 22.9] |
| at or below the median | forced carve | 24 / 23 | +11.1 [+7.3, +19.7] | +8.2 [+3.2, +11.3] | 12.7 [10.1, 22.9] | 10.5 [8.0, 13.4] | 12.7 [10.1, 22.9] |
| at or below the median | plane closing | 24 / 23 | -0.3 [-5.3, +8.3] | -1.9 [-4.7, +3.5] | 7.3 [3.1, 12.7] | 6.1 [4.1, 8.5] | 7.3 [4.4, 12.7] |
| at or below the median | BL w=0.75 | 24 / 23 | +2.0 [-1.5, +10.0] | -0.0 [-5.1, +3.5] | 5.8 [2.9, 16.1] | 5.9 [2.8, 9.9] | 5.9 [4.3, 16.1] |
| at or below the median | BL w=0.5 | 24 / 23 | +4.4 [+2.1, +12.9] | +2.0 [-1.5, +5.7] | 8.0 [2.4, 18.1] | 5.7 [4.1, 9.7] | 8.0 [4.1, 18.1] |
| above the median | shipped gate | 22 / 23 | +16.5 [+7.3, +27.6] | +15.7 [+6.0, +18.1] | 17.8 [10.5, 27.6] | 16.3 [10.9, 21.6] | 17.8 [12.8, 27.6] |
| above the median | forced carve | 22 / 23 | +17.8 [+10.5, +27.6] | +16.3 [+10.5, +21.6] | 19.0 [10.9, 27.6] | 16.3 [12.8, 22.6] | 19.0 [14.8, 27.6] |
| above the median | plane closing | 22 / 23 | +1.5 [-2.7, +13.7] | +0.8 [-3.0, +10.4] | 8.6 [2.7, 17.5] | 5.7 [1.5, 15.2] | 8.6 [3.0, 17.5] |
| above the median | BL w=0.75 | 22 / 23 | +5.3 [+0.7, +17.0] | +4.6 [-0.5, +10.8] | 8.0 [4.9, 17.8] | 6.4 [4.4, 14.4] | 8.0 [4.9, 17.8] |
| above the median | BL w=0.5 | 22 / 23 | +9.4 [+4.0, +20.5] | +8.5 [+5.1, +12.7] | 12.4 [5.2, 20.6] | 8.9 [7.9, 16.7] | 12.4 [8.3, 20.6] |

## The depth-noise estimate of the stock run by nominal gap (post hoc: not declared in docs/COV_GAP.md section 3, added after the tables were read; descriptive)

Median of `sigma_mm` (mm) with the category-clustered interval; the estimate is made by the pipeline from the depth residuals of the views that remain.

| rung | gap G | n ip / v3b | noise estimate ip (mm) | noise estimate v3b (mm) |
|---|---|---|---|---|
| B | 0 | 46 / 46 | 3.12 [2.74, 3.58] | 2.83 [2.31, 3.60] |
| B | 60 | 184 / 184 | 3.16 [2.75, 3.42] | 2.95 [2.42, 3.72] |
| B | 90 | 184 / 184 | 3.17 [2.76, 3.50] | 3.08 [2.58, 3.91] |
| B | 120 | 184 / 184 | 3.15 [2.75, 3.42] | 3.39 [2.91, 4.11] |
| B | 150 | 183 / 183 | 3.22 [2.80, 3.55] | 3.94 [3.24, 4.49] |
| B | 180 | 179 / 179 | 3.21 [2.84, 3.57] | 4.41 [3.84, 4.97] |
| NP | 0 | 46 / 46 | 0.23 [0.12, 0.34] | 0.23 [0.12, 0.34] |
| NP | 150 | 183 / 183 | 0.22 [0.15, 0.36] | 0.22 [0.15, 0.36] |

## Rung NP (clean depth, ground-truth poses) at gap 0 and gap 150

### shipped gate (rung NP)

| gap G | n ip / v3b | not scannable ip / v3b | median signed ip | median signed v3b | median APE ip | median APE v3b | worse-sensor score | change against gap 0 (paired) | paired reference score |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 46 / 46 | 0 / 0 | +9.2 [+6.6, +17.4] | +9.2 [+6.6, +17.4] | 9.4 [6.7, 17.4] | 9.4 [6.7, 17.4] | 9.4 [6.7, 17.4] | - | - |
| 150 | 183 / 183 | 1 / 1 | +12.5 [+8.9, +17.7] | +12.5 [+8.9, +17.7] | 12.5 [9.1, 17.7] | 12.5 [9.1, 17.7] | 12.5 [9.1, 17.7] | +3.1 [+0.2, +4.4] | 9.4 |

### forced carve (rung NP)

| gap G | n ip / v3b | not scannable ip / v3b | median signed ip | median signed v3b | median APE ip | median APE v3b | worse-sensor score | change against gap 0 (paired) | paired reference score |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 46 / 46 | 0 / 0 | +9.2 [+6.6, +17.4] | +9.2 [+6.6, +17.4] | 9.4 [6.7, 17.4] | 9.4 [6.7, 17.4] | 9.4 [6.7, 17.4] | - | - |
| 150 | 183 / 183 | 1 / 1 | +12.5 [+8.9, +17.7] | +12.5 [+8.9, +17.7] | 12.5 [9.1, 17.7] | 12.5 [9.1, 17.7] | 12.5 [9.1, 17.7] | +3.1 [+0.2, +4.4] | 9.4 |

### plane closing (rung NP)

| gap G | n ip / v3b | not scannable ip / v3b | median signed ip | median signed v3b | median APE ip | median APE v3b | worse-sensor score | change against gap 0 (paired) | paired reference score |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 46 / 46 | 0 / 0 | +0.4 [-2.3, +7.2] | +0.4 [-2.3, +7.2] | 5.7 [3.3, 8.8] | 5.7 [3.3, 8.8] | 5.7 [3.3, 8.8] | - | - |
| 150 | 183 / 183 | 1 / 1 | +0.6 [-2.2, +6.4] | +0.6 [-2.2, +6.4] | 5.9 [3.4, 8.9] | 5.9 [3.4, 8.9] | 5.9 [3.4, 8.9] | -0.3 [-1.2, +1.7] | 6.2 |

### BL w=0.75 (rung NP)

| gap G | n ip / v3b | not scannable ip / v3b | median signed ip | median signed v3b | median APE ip | median APE v3b | worse-sensor score | change against gap 0 (paired) | paired reference score |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 46 / 46 | 0 / 0 | +2.7 [+0.2, +5.5] | +2.7 [+0.2, +5.5] | 4.7 [2.9, 9.5] | 4.7 [2.9, 9.5] | 4.7 [2.9, 9.5] | - | - |
| 150 | 183 / 183 | 1 / 1 | +3.0 [+0.5, +7.9] | +3.0 [+0.5, +7.9] | 4.6 [3.4, 9.6] | 4.6 [3.4, 9.6] | 4.6 [3.4, 9.6] | -0.1 [-0.9, +1.6] | 4.8 |

### BL w=0.5 (rung NP)

| gap G | n ip / v3b | not scannable ip / v3b | median signed ip | median signed v3b | median APE ip | median APE v3b | worse-sensor score | change against gap 0 (paired) | paired reference score |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 46 / 46 | 0 / 0 | +4.4 [+1.1, +9.1] | +4.4 [+1.1, +9.1] | 5.1 [3.4, 9.1] | 5.1 [3.4, 9.1] | 5.1 [3.4, 9.1] | - | - |
| 150 | 183 / 183 | 1 / 1 | +5.5 [+2.8, +9.4] | +5.5 [+2.8, +9.4] | 6.0 [4.0, 9.4] | 6.0 [4.0, 9.4] | 6.0 [4.0, 9.4] | +1.4 [-0.3, +2.3] | 4.7 |

The `ip` and `v3b` NP volumes of the same (scene, gap, placement) differ by at most 0 mL over all arms.
