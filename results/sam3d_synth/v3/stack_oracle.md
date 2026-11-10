# Stack / edge / cross-label repair headroom (nvpilot_v3 val+test, condition G, auto volume estimator)

Code: pipeline/eval/sam3d_synth_stack_oracle.py (run via scripts/bouchet/sam3d_synth_stack_oracle.sbatch, report via the `report` subcommand).
Estimator: auto carve (margin = max(1 mm, sigma_hat), auto gate), re-run on each item's points plus the repair; APE = |est / GT volume - 1|.
Oracle repairs add the GT top point of every lost 2 mm cell of that class (cross-label also relabels the mislabelled fused points).
Non-oracle amodal: convex hull of the item's visible footprint; hull cells with no item point but another food item's fused points get the item's
lowest observed top height (or its 10th percentile), column extended to the table. Soft = soft_items.json "soft": true, rigid = the rest.
Mean APE is dominated by about 23 leafy-green items (GT solid volume 4-12 mL vs a 50-200 mL carve), which no footprint repair touches; read the medians.

Items: 142 of 144 (gt_ml > 1 mL, on the dish); 71 soft, 71 rigid; auto gate on for 142 (others stay at the envelope in every column).
Baseline reproduction: max |recomputed base - result.json auto1.0| over carved items = 0.000 mL.

### all items (n=142)

| variant | median APE % | mean APE % | signed bias % (mean / median) | volume change vs base (mL, total) |
|---|---|---|---|---|
| baseline G | 21.0 | 106.4 | +78.3 / +0.4 | +0 |
| 1 stacked restored (oracle) | 15.8 | 112.6 | +106.5 / +12.5 | +2432 |
| 2 edge restored (oracle) | 19.7 | 106.9 | +82.3 / +2.5 | +536 |
| 3 cross-label restored (oracle) | 19.0 | 114.4 | +88.9 / +0.8 | +521 |
| 4 all three (oracle) | 19.4 | 121.1 | +116.5 / +13.7 | +3047 |
| amodal hull, lowest height (non-oracle) | 18.7 | 121.8 | +103.2 / +6.8 | +1412 |
| amodal hull, p10 height (non-oracle) | 17.5 | 123.8 | +106.8 / +5.9 | +1509 |

### soft (MPM-deformed) (n=71)

| variant | median APE % | mean APE % | signed bias % (mean / median) | volume change vs base (mL, total) |
|---|---|---|---|---|
| baseline G | 15.6 | 36.9 | +6.4 / -1.3 | +0 |
| 1 stacked restored (oracle) | 11.1 | 32.6 | +25.2 / +7.0 | +1462 |
| 2 edge restored (oracle) | 16.3 | 36.7 | +7.5 / +0.2 | +74 |
| 3 cross-label restored (oracle) | 15.1 | 37.3 | +9.1 / -1.3 | +376 |
| 4 all three (oracle) | 11.4 | 33.8 | +26.8 / +7.7 | +1552 |
| amodal hull, lowest height (non-oracle) | 12.6 | 40.2 | +17.4 / +2.0 | +672 |
| amodal hull, p10 height (non-oracle) | 12.8 | 39.0 | +18.4 / +3.0 | +841 |

### rigid (n=71)

| variant | median APE % | mean APE % | signed bias % (mean / median) | volume change vs base (mL, total) |
|---|---|---|---|---|
| baseline G | 31.5 | 176.0 | +150.2 / +2.0 | +0 |
| 1 stacked restored (oracle) | 32.5 | 192.6 | +187.8 / +30.8 | +969 |
| 2 edge restored (oracle) | 30.9 | 177.0 | +157.0 / +6.9 | +462 |
| 3 cross-label restored (oracle) | 31.7 | 191.4 | +168.7 / +3.4 | +145 |
| 4 all three (oracle) | 34.6 | 208.3 | +206.3 / +34.6 | +1495 |
| amodal hull, lowest height (non-oracle) | 29.9 | 203.5 | +189.0 / +15.7 | +741 |
| amodal hull, p10 height (non-oracle) | 24.7 | 208.7 | +195.2 / +12.5 | +667 |

Lost footprint volume (mL, 2 mm height-map cells) over the same items: stacked 2751, edge 810, cross 221, other 300, total 4083.
Amodal fill: 38242 cells added, of which 24545 are GT-stacked lost cells (of 34150 stacked lost cells).

## Iteration 2: precision-tuned amodal fill (tuned on nvpilot_v3 train, reported once on val+test)

Train scenes: 264 items. Train-selected config (lowest median APE, tie mean APE): `hmin_dNone_t0.2` (h = fill height, d = max mm from the visible footprint, t = hull-coverage gate; prec 0.70, rec 0.52 on train).
Rule: hull cells of the visible footprint with no item point are filled only if another food item's fused point lies above the fill height (a); optionally only within d mm of the visible footprint (b); height min/p10/p25 (c); gate: fill nothing unless (neighbour-covered candidate cells) / (hull cells) > t (d). The earlier fill is `old_p10` (any other-food point in the cell, any height). Fill precision = added cells that are GT stacked lost cells / added cells; recall = those cells / all GT stacked lost cells.

Leafy-green items excluded in the last block: 18 of 142 (name contains lettuce, greens, spinach, kale, arugula, radicchio, chard, cabbage, romaine, ...).

### all (n=142)

| variant | median APE % | mean APE % | signed bias % (mean / median) | fill precision | fill recall | cells added |
|---|---|---|---|---|---|---|
| baseline G | 21.0 | 106.4 | +78.3 / +0.4 | - | - | 0 |
| earlier p10 fill | 17.5 | 123.8 | +106.8 / +5.9 | 0.64 | 0.72 | 38242 |
| tuned `hmin_dNone_t0.2` | 18.0 | 113.9 | +91.5 / +2.0 | 0.69 | 0.59 | 29178 |

### soft (n=71)

| variant | median APE % | mean APE % | signed bias % (mean / median) | fill precision | fill recall | cells added |
|---|---|---|---|---|---|---|
| baseline G | 15.6 | 36.9 | +6.4 / -1.3 | - | - | 0 |
| earlier p10 fill | 12.8 | 39.0 | +18.4 / +3.0 | 0.70 | 0.78 | 29237 |
| tuned `hmin_dNone_t0.2` | 12.6 | 34.7 | +10.6 / +0.2 | 0.74 | 0.63 | 22010 |

### rigid (n=71)

| variant | median APE % | mean APE % | signed bias % (mean / median) | fill precision | fill recall | cells added |
|---|---|---|---|---|---|---|
| baseline G | 31.5 | 176.0 | +150.2 / +2.0 | - | - | 0 |
| earlier p10 fill | 24.7 | 208.7 | +195.2 / +12.5 | 0.47 | 0.52 | 9005 |
| tuned `hmin_dNone_t0.2` | 30.8 | 193.1 | +172.4 / +5.7 | 0.52 | 0.46 | 7168 |

### all, leafy greens excluded (n=124)

| variant | median APE % | mean APE % | signed bias % (mean / median) | fill precision | fill recall | cells added |
|---|---|---|---|---|---|---|
| baseline G | 17.4 | 37.9 | +7.5 / -2.2 | - | - | 0 |
| earlier p10 fill | 14.1 | 40.8 | +22.1 / +3.6 | 0.70 | 0.72 | 32797 |
| tuned `hmin_dNone_t0.2` | 15.4 | 37.4 | +13.2 / +0.4 | 0.76 | 0.59 | 24630 |

### soft, leafy excluded (n=71)

| variant | median APE % | mean APE % | signed bias % (mean / median) | fill precision | fill recall | cells added |
|---|---|---|---|---|---|---|
| baseline G | 15.6 | 36.9 | +6.4 / -1.3 | - | - | 0 |
| earlier p10 fill | 12.8 | 39.0 | +18.4 / +3.0 | 0.70 | 0.78 | 29237 |
| tuned `hmin_dNone_t0.2` | 12.6 | 34.7 | +10.6 / +0.2 | 0.74 | 0.63 | 22010 |

### rigid, leafy excluded (n=53)

| variant | median APE % | mean APE % | signed bias % (mean / median) | fill precision | fill recall | cells added |
|---|---|---|---|---|---|---|
| baseline G | 21.7 | 39.3 | +9.0 / -4.1 | - | - | 0 |
| earlier p10 fill | 15.4 | 43.2 | +27.1 / +5.8 | 0.74 | 0.46 | 3560 |
| tuned `hmin_dNone_t0.2` | 17.9 | 40.9 | +16.6 / +0.9 | 0.85 | 0.39 | 2620 |


Train tuning (72 train scenes, 264 items, baseline median APE 20.2 / mean 65.1; grid h in min,p10,p25 x d in none,3,6,10 mm x t in 0,.1,.2,.4; selection by train median APE):

| config | median APE % | mean APE % | precision | recall | cells |
|---|---|---|---|---|---|
| old_p10 | 22.8 | 86.0 | 0.69 | 0.67 | 61122 |
| hp10_dNone_t0 | 23.2 | 85.3 | 0.71 | 0.66 | 58454 |
| hmin_dNone_t0.2 | 17.6 | 76.3 | 0.70 | 0.52 | 46792 |
| hp10_d3_t0.2 | 18.9 | 69.3 | 0.70 | 0.10 | 8867 |
| hp25_d10_t0.4 | 19.6 | 67.2 | 0.72 | 0.11 | 9951 |
| hp25_d3_t0.4 | 20.2 | 65.9 | 0.71 | 0.04 | 3178 |
| hmin_d3_t0.4 | 19.8 | 70.3 | 0.58 | 0.04 | 4286 |

Reading: on train, precision rises only from 0.69 (old) to 0.70-0.77 across the whole grid, at the price of recall (e.g. hp25_d10_t0.4: 0.72 / 0.11); the (a) rule alone (hp10_dNone_t0) is 0.71 / 0.66 and is not better in APE than the old fill. The (d) coverage gate is the only component that helps median APE on train (t=0.2); the dilation cap (b) and the height choice (c) trade recall for precision without a median gain. On val+test the tuned fill raises precision 0.64 -> 0.69 (0.70 -> 0.74 soft, 0.74 -> 0.85 on non-leafy rigid) and lowers the over-estimate (mean bias +106.8 -> +91.5), but gives back some of the median gain: all 17.5 -> 18.0, rigid 24.7 -> 30.8 (rigid-leafy 15.4 -> 17.9), soft unchanged (12.8 -> 12.6). Precision measured against GT stacked lost cells is a lower bound on usefulness: false adds are not always empty cells. All 18 leafy items are rigid, so the soft rows are unchanged by the exclusion.

## SAM 3D stacked prior

Code: pipeline/eval/sam3d_synth_stack_sam.py (+ .sbatch), carve code = repoB2 (12 mm auto gate). Condition G poses; val+test report; every threshold chosen on train only (264 train items; SAM 3D was run on train views for this experiment).
Stacked cells S: hull cells of the item's visible footprint with no item point where another food item's fused points lie above the support (non-GT, the `p10 fill` rule); sf = |S| / hull cells.
A = auto carve + SAM 3D mesh thickness (registered mesh top - bottom, support-relative) in the S cells, p10 fill where SAM has no ray hit; B = p10 fill + per-cell max(0, SAM thickness - p10 height) over S; C = A if sf > 0.275 else p10 fill (rule and tau from train: median APE 20.7 / mean 91.9). `gated` rows apply the variant only when sf >= t (else the baseline volume), t per variant from train: p10 0.250, A 0.300, B 0.250, C 0.250.
SAM mesh: the item's median-volume view of up to 6 even views, extent-scaled and ICP-registered to the fused item points (sam3d_synth_eval), with the frame's GT camera pose.

### all (n=140)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| baseline auto (k=1.0, B2 gate) | 19.4 | 95.5 | +67.7 / +0.4 |
| p10 fill | 16.1 | 106.8 | +90.0 / +5.9 |
| A SAM stacked | 15.4 | 102.1 | +87.6 / +5.5 |
| B max(A, p10) | 14.6 | 107.7 | +93.5 / +6.9 |
| C selection | 15.4 | 107.0 | +91.7 / +6.0 |
| p10 fill, gated sf>=0.250 | 17.7 | 96.4 | +75.5 / +1.9 |
| A SAM stacked, gated sf>=0.300 | 17.2 | 96.7 | +76.8 / +2.5 |
| B max(A, p10), gated sf>=0.250 | 17.2 | 97.2 | +78.1 / +2.0 |
| C selection, gated sf>=0.250 | 16.3 | 96.6 | +77.3 / +2.9 |

### soft (n=70)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| baseline auto (k=1.0, B2 gate) | 15.4 | 36.7 | +7.1 / -1.2 |
| p10 fill | 12.6 | 39.1 | +19.1 / +3.1 |
| A SAM stacked | 12.5 | 35.9 | +20.3 / +4.3 |
| B max(A, p10) | 11.4 | 38.8 | +23.8 / +5.1 |
| C selection | 13.4 | 39.3 | +21.4 / +3.8 |
| p10 fill, gated sf>=0.250 | 13.0 | 34.3 | +12.1 / +0.4 |
| A SAM stacked, gated sf>=0.300 | 13.8 | 34.6 | +14.3 / +1.6 |
| B max(A, p10), gated sf>=0.250 | 12.2 | 34.0 | +15.0 / +1.8 |
| C selection, gated sf>=0.250 | 13.8 | 34.5 | +14.4 / +1.6 |

### rigid (n=70)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| baseline auto (k=1.0, B2 gate) | 31.2 | 154.4 | +128.2 / +2.0 |
| p10 fill | 23.9 | 174.5 | +160.8 / +10.1 |
| A SAM stacked | 26.7 | 168.4 | +154.9 / +10.7 |
| B max(A, p10) | 26.0 | 176.5 | +163.1 / +10.1 |
| C selection | 26.0 | 174.8 | +162.0 / +12.3 |
| p10 fill, gated sf>=0.250 | 27.4 | 158.5 | +138.9 / +4.0 |
| A SAM stacked, gated sf>=0.300 | 27.9 | 158.8 | +139.4 / +4.0 |
| B max(A, p10), gated sf>=0.250 | 27.9 | 160.4 | +141.1 / +4.0 |
| C selection, gated sf>=0.250 | 27.9 | 158.8 | +140.1 / +5.1 |

### all, leafy greens excluded (n=123)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| baseline auto (k=1.0, B2 gate) | 17.4 | 37.8 | +7.9 / -1.7 |
| p10 fill | 14.1 | 40.8 | +22.6 / +3.7 |
| A SAM stacked | 12.7 | 36.5 | +20.7 / +4.5 |
| B max(A, p10) | 12.5 | 40.8 | +25.6 / +5.6 |
| C selection | 14.1 | 40.4 | +23.8 / +5.1 |
| p10 fill, gated sf>=0.250 | 14.9 | 36.0 | +13.4 / +0.2 |
| A SAM stacked, gated sf>=0.300 | 14.9 | 35.6 | +14.1 / +0.9 |
| B max(A, p10), gated sf>=0.250 | 14.2 | 35.9 | +15.3 / +1.2 |
| C selection, gated sf>=0.250 | 14.4 | 35.5 | +14.6 / +1.2 |

### soft, leafy excluded (n=70)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| baseline auto (k=1.0, B2 gate) | 15.4 | 36.7 | +7.1 / -1.2 |
| p10 fill | 12.6 | 39.1 | +19.1 / +3.1 |
| A SAM stacked | 12.5 | 35.9 | +20.3 / +4.3 |
| B max(A, p10) | 11.4 | 38.8 | +23.8 / +5.1 |
| C selection | 13.4 | 39.3 | +21.4 / +3.8 |
| p10 fill, gated sf>=0.250 | 13.0 | 34.3 | +12.1 / +0.4 |
| A SAM stacked, gated sf>=0.300 | 13.8 | 34.6 | +14.3 / +1.6 |
| B max(A, p10), gated sf>=0.250 | 12.2 | 34.0 | +15.0 / +1.8 |
| C selection, gated sf>=0.250 | 13.8 | 34.5 | +14.4 / +1.6 |

### rigid, leafy excluded (n=53)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| baseline auto (k=1.0, B2 gate) | 21.7 | 39.3 | +9.0 / -4.1 |
| p10 fill | 15.4 | 43.2 | +27.1 / +5.8 |
| A SAM stacked | 14.4 | 37.4 | +21.3 / +5.0 |
| B max(A, p10) | 15.4 | 43.5 | +27.9 / +5.8 |
| C selection | 14.4 | 41.9 | +27.0 / +5.8 |
| p10 fill, gated sf>=0.250 | 17.5 | 38.2 | +15.0 / -1.1 |
| A SAM stacked, gated sf>=0.300 | 17.5 | 36.9 | +13.9 / +0.5 |
| B max(A, p10), gated sf>=0.250 | 17.5 | 38.4 | +15.7 / +0.9 |
| C selection, gated sf>=0.250 | 15.4 | 36.9 | +14.9 / +0.9 |

### hidden-point distance (mm), items with S non-empty and hidden GT points (n=127)

| reconstruction | mean of item means | median of item means | item-median of per-point medians |
|---|---|---|---|
| visible cells only (stand-in for the carve baseline) | 5.29 | 4.10 | 3.13 |
| p10 fill | 4.53 | 3.59 | 2.81 |
| A | 4.52 | 3.77 | 2.88 |
| B | 4.47 | 3.56 | 2.81 |

Items with the carve gate on: 140 of 140; with S non-empty: 127; with SAM covering at least one S cell: 119; S cells 33522, of which SAM-covered 22941.
Summed over those items: p10 fill volume over S 1072 mL vs SAM thickness over S 1087 mL.

### volume added on weakly stacked items (sf < 0.10; n=82 of 140 gate-on items; base total 11945 mL)

| variant | total added (mL) | added as % of base total | median per-item change % | items changed (> 0.5 mL) |
|---|---|---|---|---|
| p10 fill | +336.4 | +2.82 | +1.74 | 50 |
| A SAM stacked | +191.0 | +1.60 | +1.24 | 46 |
| B max(A, p10) | +342.7 | +2.87 | +1.99 | 50 |
| C selection | +336.4 | +2.82 | +1.74 | 50 |
| p10 fill, gated sf>=0.250 | +0.0 | +0.00 | +0.00 | 0 |
| A SAM stacked, gated sf>=0.300 | +0.0 | +0.00 | +0.00 | 0 |
| B max(A, p10), gated sf>=0.250 | +0.0 | +0.00 | +0.00 | 0 |
| C selection, gated sf>=0.250 | +0.0 | +0.00 | +0.00 | 0 |


### Reading

- Baseline here is the B2 auto carve on the G root (median APE 19.4, mean 95.5, signed +67.7 on n=140; 2 of the 142 oracle items are not scored here). It is not the coordinator's 28.1 / 99.9 figure, which is a different condition/root.
- Does SAM 3D add value over the simple fill? Marginally at best, not reliably. Ungated, A beats p10 on median APE for all (15.4 vs 16.1) and leafy-excluded (12.7 vs 14.1, rigid 14.4 vs 15.4) and has lower mean APE (102.1 vs 106.8), but is worse on rigid overall (26.7 vs 23.9) and equal on soft (12.5 vs 12.6). B (per-cell max) gets the best all/soft medians (14.6 / 11.4) but the highest mean and bias, i.e. it is just a larger fill. C with the train-chosen rule is no better than A. Differences of 1 to 2 points on 53-140 items are inside the noise of the split. Hidden-point distance is identical to p10 within 0.05 mm (4.53 / 4.52 / 4.47 mm vs 5.29 mm for visible cells only); the SAM thickness over S sums to 1087 mL vs 1072 mL for the p10 fill, so the mesh mostly re-derives the same volume. Verdict: a null result; the amodal p10 hull fill carries almost all of the gain over the baseline, SAM 3D shape adds little on top.
- Gating (apply only if sf >= t, t chosen on train): this removes the fill on unstacked items exactly (volume added on v3 items with sf < 0.10: p10 +336 mL = +2.8 % of base total over 82 items, 50 items changed; all gated variants +0.0 mL, 0 items changed), and lowers mean APE / bias to near baseline levels (mean 96.4 vs 95.5; bias +75.5 vs +67.7), but gives back median APE (17.7 vs 16.1 ungated, baseline 19.4). The ungated fills' median gain comes from many small additions on weakly stacked items, which is the same population the gate protects.
- MF3D (e2e_scans top1 + orbit, 576 items, scans of one item each): the stacked evidence needs another food item's fused points over the hull; the max sf is 0.0, S is empty for all 576, so the gate fires on 0 % of scans and the APE change is exactly 0 for every variant (by construction, volumes unchanged; no re-run of mf3d_e2e_run needed). Lift clouds read from the existing scans (their last-run labelling), nothing in pipeline/foodscan or mf3d_* touched. Caveat: only verifies no-op on single-item scans, not a test of stacked MF3D meals.
- "Plane" numbers: none reported here; baseline is the carve (frozen repoB2).
