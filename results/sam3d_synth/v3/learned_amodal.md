# Learned amodal completion (small U-Net in table-plane height-map space) vs the hand-made fills

Code: pipeline/amodal/ (features.py, train.py, report.py, sbatch files; nothing under pipeline/foodscan or mf3d_* touched). Cluster artefacts under data/amodal_v3/ (feat_*.npz, run3/, run3b/, so_B2*, mf3d/).
Baselines are produced by the unchanged eval.sam3d_synth_stack_oracle on the same drifted-pose roots (its "base" column reproduces the B2 auto k=1.0 volume to 0.000 mL on every item).

## Verdict

**Mixed, leaning null.** The pooled median APE on val+test drops from 28.1 (B2 auto) to 21.8 with the learned hybrid, against 26.5 for the p10 hull fill (val alone: 22.0 vs 26.6; test alone: 21.5 vs 26.1),
and it does so without a global bias shift (the val-fit scalar control, auto x 1.02, gives 24.8 val / 32.5 test). But the gain over p10 is not visible inside the subsets: stacked items 32.1 vs 29.7 (p10 better), not stacked 20.3 vs 20.2 (tie),
leafy-excluded stacked 24.9 vs 27.2 (hybrid better); mean APE is worse than B2 auto (107.7 vs 99.9, all items; leafy-dominated, 42.7 vs 42.5 excluding them). On the novel category set (n=17) it is worse than
B2 auto (median 17.5 vs 9.6). It matches the oracle stacked restore on the pooled median (21.8 vs 23.4) only because it also adds edge volume the oracle does not, and its volume on isolated items is NOT ~0: +5.7 mL mean (3.6% of the
156 mL mean item), about 2.5x what the oracle restore adds there (+2.3) and equal to p10 (+6.8). The "does not add volume on MF3D" constraint holds exactly (0.00 mL, 0 of 299 items) but only by construction (single-item scans have no neighbour cells to fill),
so it says nothing about the model; the un-gated variant raises MF3D median APE 10.1 -> 11.4 and signed median +9.9 -> +10.9. The model's own volume (not hybrid) is poor on MF3D (median APE 33.9, bias -32.8).
Not a result that justifies replacing the p10 fill in pipeline/foodscan; the stacked subset, where the headroom is, is not improved over p10.

## Setup

- Data: nvpilot_v3 train, 232 scenes / 772 items (all train scenes present on 2026-11-10, ~11:00; fuse + lift rebuilt with the pinned repoB2 code on the exported (drifted) poses, eval.sam3d_synth_prep --no-views, GT masks, as for data/sam3d_synth_v3_B2). Val 82 items (30 scenes), test 60 (20 scenes) from data/sam3d_synth_v3_B2 (so 142 items, the same set as the 28.1 / 99.9 / -13.3 baseline), novel 17 items (10 scenes, built the same way with --carve). Drifted-pose inputs everywhere (condition G was not used for any number here).
- Input per item (3 mm cells, 128 x 128 crop = 38 cm, plane frame of the fitted table plane): fused top-surface height (all points) + validity, the item's observed label mask and top height, other food items' observed mask and top height (stacking evidence), dish/table height (max height of background-labelled fused points, nearest-filled; non-GT). Item class not used.
- Target: GT amodal footprint (cells with any GT point of the item), per-cell GT top and bottom height, from gt/points.npz registered into the pipeline frame with the scene's reg_R/reg_t (same registration as the oracle). The per-cell max/min column model over-counts GT volume (median GT column volume / gt_ml = 1.16), so one scalar kcal = median(gt_ml / column) = 0.852, fit on train, scales every model volume. gt/amodal image-space masks and underside.npz were not used (footprint and bottom come directly from the registered points).
- Model: 4-level U-Net, 1.10 M parameters, outputs footprint logit + top + bottom. Loss: BCE + Dice (footprint), L1 on top/bottom in mm over the GT footprint, relative volume loss against exact gt_ml. Flip/rot90 augmentation, AdamW + one-cycle, 80 epochs, 3 seeds averaged (logit average). Config chosen on val: neighbour-weight 4 on neighbour-covered unobserved cells (run3) over weight 1 (run2; val 22.4 at its best threshold vs 22.0). Epoch per seed and hidden-cell threshold (0.3) chosen on val only.
- Volumes. **model volume**: kcal * sum over (predicted footprint or observed item cells) of (top - bottom), top = observed item top where seen else predicted. **learned hybrid (headline, declared before test of the final model)**: B2 auto volume + kcal * sum of (top_pred - bottom_pred) over predicted-footprint cells that are not observed and lie within one cell of another food item's observed cells, so an item with no neighbour in the crop gets +0 by construction. Also reported: the same restricted to cells where the observed neighbour surface is above the predicted item top ("occluded only"), and an ungated ablation.
- Stacked = GT: at least 10% of the item's GT footprint cells have another item's GT top > 1 mm higher (the oracle's definition). Soft = procedural_piece source (matches soft_items.json exactly), rigid = the rest. Leafy greens use the name list of stack_oracle.

## Caveats (read before trusting the numbers)

- Test / novel were not scored strictly once. A first model (run1: un-gated hybrid, single seed) was scored on test and novel, and its isolated-item add (+7 mL on val already) is what led to the neighbour gate, the 3-seed ensemble and the neighbour weight. The final model's val-selected choices were then fixed, but the design iterated after seeing run1's test table. Treat val as optimistic (epoch/threshold/config selected on it) and test as lightly contaminated.
- Novel is 17 items, 6 stacked (4 without leafy): its numbers are anecdotal.
- Medians over 142 items move several points between epochs and seeds (val median APE of single epochs ranged 21-25); 2-3 pp differences between columns are within that noise.
- B2 baseline per item is the repoB2 auto carve; train items have no carve baseline (not needed for training).
- "p10 hull fill" and "oracle stacked restore" columns are the stack_oracle script's amodal_p10 and stacked variants on the drifted roots, not tuned versions.

# Tables

Columns: median APE % | mean APE % | signed bias % (mean / median). APE = |est / GT volume - 1|.

## val

n = 82 items (40 soft, 42 rigid, 42 stacked >= 10%, 11 leafy). Baseline reproduction max |oracle-script base - feature auto| = 0.000 mL.

**all** (n=82)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 26.0 | 85.5 | +36.6 / -16.6 |
| p10 hull fill | 26.6 | 94.3 | +57.1 / -6.6 |
| oracle stacked restore | 23.4 | 85.3 | +57.8 / -0.1 |
| learned (model volume) | 26.6 | 82.1 | +48.6 / -2.6 |
| learned hybrid (auto + hidden columns next to neighbours) | 22.0 | 92.3 | +58.7 / -6.6 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 22.6 | 89.2 | +53.4 / -7.0 |
| ablation: hybrid without neighbour gate | 21.9 | 93.2 | +61.7 / -5.9 |

**soft** (n=40)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 23.8 | 36.3 | -16.3 / -21.5 |
| p10 hull fill | 24.0 | 36.3 | -7.8 / -10.9 |
| oracle stacked restore | 19.4 | 29.5 | -3.4 / -9.0 |
| learned (model volume) | 13.4 | 27.5 | +3.0 / -2.6 |
| learned hybrid (auto + hidden columns next to neighbours) | 16.1 | 32.8 | -1.3 / -7.3 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 17.8 | 33.0 | -2.2 / -7.3 |
| ablation: hybrid without neighbour gate | 16.3 | 32.4 | +0.3 / -6.9 |

**rigid** (n=42)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 36.4 | 132.4 | +87.1 / -7.7 |
| p10 hull fill | 28.3 | 149.5 | +118.9 / +5.0 |
| oracle stacked restore | 36.9 | 138.3 | +116.2 / +8.1 |
| learned (model volume) | 44.4 | 134.0 | +91.9 / -6.1 |
| learned hybrid (auto + hidden columns next to neighbours) | 29.2 | 149.0 | +115.8 / -6.3 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 31.4 | 142.8 | +106.4 / -6.6 |
| ablation: hybrid without neighbour gate | 26.1 | 151.2 | +120.2 / -3.5 |

**stacked (>= 10% footprint)** (n=42)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 36.9 | 56.6 | -12.5 / -31.5 |
| p10 hull fill | 34.0 | 63.7 | +12.9 / -19.4 |
| oracle stacked restore | 30.1 | 56.2 | +26.9 / +6.6 |
| learned (model volume) | 34.3 | 69.8 | +26.0 / -12.4 |
| learned hybrid (auto + hidden columns next to neighbours) | 32.1 | 62.0 | +17.7 / -9.0 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 32.1 | 57.9 | +10.8 / -11.5 |
| ablation: hybrid without neighbour gate | 28.1 | 63.1 | +20.9 / -8.4 |

**not stacked (< 10%)** (n=40)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 22.2 | 115.9 | +88.2 / -7.1 |
| p10 hull fill | 19.3 | 126.4 | +103.5 / -1.5 |
| oracle stacked restore | 18.9 | 115.8 | +90.3 / -6.1 |
| learned (model volume) | 22.9 | 94.9 | +72.3 / +2.2 |
| learned hybrid (auto + hidden columns next to neighbours) | 17.9 | 124.2 | +101.7 / -1.8 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 19.1 | 122.1 | +98.2 / -2.2 |
| ablation: hybrid without neighbour gate | 17.3 | 124.9 | +104.5 / -0.5 |

**all, leafy excluded** (n=71)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 23.8 | 36.5 | -14.2 / -19.3 |
| p10 hull fill | 23.1 | 38.2 | -0.2 / -7.0 |
| oracle stacked restore | 20.2 | 34.0 | +6.4 / -1.2 |
| learned (model volume) | 25.6 | 37.9 | +2.2 / -8.2 |
| learned hybrid (auto + hidden columns next to neighbours) | 19.0 | 36.9 | +2.0 / -7.2 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 20.6 | 36.6 | -0.5 / -7.2 |
| ablation: hybrid without neighbour gate | 20.3 | 36.8 | +3.8 / -6.6 |

**stacked, leafy excluded** (n=36)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 31.5 | 39.4 | -31.9 / -31.5 |
| p10 hull fill | 31.0 | 39.2 | -13.2 / -19.4 |
| oracle stacked restore | 29.3 | 34.8 | +6.4 / +6.6 |
| learned (model volume) | 34.3 | 39.1 | -6.2 / -17.2 |
| learned hybrid (auto + hidden columns next to neighbours) | 29.3 | 37.6 | -8.0 / -11.0 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 30.0 | 37.5 | -10.8 / -13.5 |
| ablation: hybrid without neighbour gate | 27.5 | 37.5 | -5.7 / -10.5 |

**not stacked, leafy excluded** (n=35)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 16.0 | 33.6 | +4.0 / -8.6 |
| p10 hull fill | 16.5 | 37.1 | +13.1 / -5.6 |
| oracle stacked restore | 14.3 | 33.3 | +6.4 / -7.5 |
| learned (model volume) | 20.0 | 36.7 | +10.9 / -2.5 |
| learned hybrid (auto + hidden columns next to neighbours) | 16.5 | 36.2 | +12.2 / -6.1 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 15.0 | 35.7 | +10.2 / -6.3 |
| ablation: hybrid without neighbour gate | 16.4 | 36.0 | +13.5 / -1.8 |

Control (not learned): B2 auto x 1.02, the single scalar that minimises val median APE; all items: 24.8 | 86.6 | +39.4 / -15.0 (APE median | mean | signed mean / median); not stacked: 21.3 | 118.0 | +92.0 / -5.2; stacked: 35.6 | 56.7 | -10.7 / -30.1.

Mean mL added vs B2 auto: isolated (n=40): hybrid +5.79, occluded-only hybrid +4.80, ungated hybrid +8.52, model volume -1.74, p10 hull +5.85, oracle stacked restore +2.23; mean GT volume of isolated items 180 mL; stacked (n=42): hybrid +13.58, model volume +15.33, p10 hull +10.58, oracle +21.83. Isolated: items with added > 0.5 mL (hybrid): 30 of 40 (occluded-only: 21; ungated: 40).

## test

n = 60 items (31 soft, 29 rigid, 32 stacked >= 10%, 7 leafy). Baseline reproduction max |oracle-script base - feature auto| = 0.000 mL.

**all** (n=60)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 32.7 | 119.4 | +74.6 / -10.9 |
| p10 hull fill | 26.1 | 139.6 | +107.0 / -5.6 |
| oracle stacked restore | 24.4 | 122.7 | +99.7 / -2.0 |
| learned (model volume) | 24.0 | 107.2 | +84.4 / +5.5 |
| learned hybrid (auto + hidden columns next to neighbours) | 21.6 | 128.6 | +100.5 / -0.1 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 20.8 | 123.3 | +92.9 / -4.4 |
| ablation: hybrid without neighbour gate | 25.1 | 128.9 | +102.9 / +1.9 |

**soft** (n=31)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 32.5 | 59.8 | -5.0 / -27.2 |
| p10 hull fill | 23.8 | 58.4 | +9.6 / -15.8 |
| oracle stacked restore | 15.4 | 49.5 | +18.2 / -6.0 |
| learned (model volume) | 18.8 | 32.8 | +3.4 / -3.6 |
| learned hybrid (auto + hidden columns next to neighbours) | 15.8 | 51.8 | +11.3 / -11.5 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 15.8 | 51.9 | +10.3 / -11.9 |
| ablation: hybrid without neighbour gate | 15.8 | 50.5 | +13.9 / -9.7 |

**rigid** (n=29)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 35.4 | 183.2 | +159.7 / -0.2 |
| p10 hull fill | 26.9 | 226.5 | +211.1 / +13.8 |
| oracle stacked restore | 53.0 | 201.0 | +186.8 / +35.4 |
| learned (model volume) | 41.0 | 186.8 | +171.1 / +21.5 |
| learned hybrid (auto + hidden columns next to neighbours) | 51.8 | 210.7 | +195.8 / +21.0 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 54.0 | 199.7 | +181.3 / +15.5 |
| ablation: hybrid without neighbour gate | 51.9 | 212.7 | +198.1 / +24.9 |

**stacked (>= 10% footprint)** (n=32)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 34.8 | 76.6 | +5.9 / -29.4 |
| p10 hull fill | 26.1 | 76.0 | +26.0 / -17.9 |
| oracle stacked restore | 19.8 | 76.3 | +45.6 / -3.4 |
| learned (model volume) | 28.0 | 65.7 | +27.1 / -12.3 |
| learned hybrid (auto + hidden columns next to neighbours) | 29.8 | 77.5 | +33.0 / -11.2 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 29.8 | 74.1 | +26.8 / -11.4 |
| ablation: hybrid without neighbour gate | 25.3 | 77.0 | +36.2 / -9.3 |

**not stacked (< 10%)** (n=28)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 29.0 | 168.3 | +153.1 / +7.1 |
| p10 hull fill | 29.2 | 212.3 | +199.4 / +11.9 |
| oracle stacked restore | 30.5 | 175.7 | +161.6 / +8.1 |
| learned (model volume) | 20.8 | 154.7 | +150.0 / +14.5 |
| learned hybrid (auto + hidden columns next to neighbours) | 21.6 | 187.0 | +177.6 / +18.4 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 18.7 | 179.6 | +168.6 / +15.7 |
| ablation: hybrid without neighbour gate | 25.1 | 188.3 | +179.2 / +20.3 |

**all, leafy excluded** (n=53)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 28.8 | 50.6 | -0.2 / -15.9 |
| p10 hull fill | 21.9 | 52.1 | +15.1 / -8.3 |
| oracle stacked restore | 15.7 | 47.2 | +21.1 / -3.6 |
| learned (model volume) | 20.3 | 39.9 | +14.1 / -3.2 |
| learned hybrid (auto + hidden columns next to neighbours) | 15.8 | 50.4 | +18.6 / -5.4 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 17.8 | 48.9 | +14.5 / -7.2 |
| ablation: hybrid without neighbour gate | 15.8 | 49.9 | +20.5 / -3.3 |

**stacked, leafy excluded** (n=29)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 32.5 | 39.0 | -39.0 / -32.5 |
| p10 hull fill | 23.8 | 28.7 | -26.5 / -22.1 |
| oracle stacked restore | 16.2 | 26.0 | -8.0 / -3.7 |
| learned (model volume) | 22.3 | 28.5 | -14.1 / -15.9 |
| learned hybrid (auto + hidden columns next to neighbours) | 15.0 | 28.6 | -20.5 / -11.7 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 20.7 | 29.4 | -22.8 / -17.9 |
| ablation: hybrid without neighbour gate | 15.3 | 27.4 | -17.7 / -11.2 |

**not stacked, leafy excluded** (n=24)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 16.3 | 64.6 | +46.8 / -2.3 |
| p10 hull fill | 15.5 | 80.4 | +65.4 / +7.7 |
| oracle stacked restore | 14.7 | 72.8 | +56.4 / +2.6 |
| learned (model volume) | 14.2 | 53.6 | +48.1 / +9.6 |
| learned hybrid (auto + hidden columns next to neighbours) | 17.7 | 76.7 | +65.8 / +9.6 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 15.7 | 72.5 | +59.6 / +3.4 |
| ablation: hybrid without neighbour gate | 17.1 | 77.2 | +66.7 / +12.0 |

Control (not learned): B2 auto x 1.02, the single scalar that minimises val median APE; all items: 32.5 | 121.1 | +78.1 / -9.1 (APE median | mean | signed mean / median); not stacked: 29.6 | 171.9 | +158.2 / +9.3; stacked: 33.5 | 76.7 | +8.0 / -28.0.

Mean mL added vs B2 auto: isolated (n=28): hybrid +5.53, occluded-only hybrid +4.14, ungated hybrid +6.12, model volume +3.61, p10 hull +8.16, oracle stacked restore +2.33; mean GT volume of isolated items 122 mL; stacked (n=32): hybrid +16.61, model volume +20.02, p10 hull +15.05, oracle +29.05. Isolated: items with added > 0.5 mL (hybrid): 24 of 28 (occluded-only: 17; ungated: 26).

## novel

n = 17 items (9 soft, 8 rigid, 6 stacked >= 10%, 3 leafy). Baseline reproduction max |oracle-script base - feature auto| = 0.000 mL.

**all** (n=17)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 9.6 | 206.8 | +186.2 / +5.7 |
| p10 hull fill | 13.5 | 257.0 | +241.5 / +9.2 |
| oracle stacked restore | 15.8 | 220.5 | +208.1 / +9.5 |
| learned (model volume) | 26.8 | 232.2 | +213.7 / +16.3 |
| learned hybrid (auto + hidden columns next to neighbours) | 17.5 | 235.5 | +219.9 / +9.5 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 17.5 | 229.3 | +213.4 / +9.5 |
| ablation: hybrid without neighbour gate | 19.0 | 238.5 | +223.6 / +11.0 |

**soft** (n=9)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 9.5 | 21.1 | -16.9 / -6.8 |
| p10 hull fill | 11.9 | 17.0 | -11.7 / -6.6 |
| oracle stacked restore | 9.5 | 13.4 | -9.2 / -6.5 |
| learned (model volume) | 16.3 | 17.0 | -8.8 / -5.5 |
| learned hybrid (auto + hidden columns next to neighbours) | 11.9 | 16.9 | -11.9 / -6.1 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 11.9 | 17.1 | -12.1 / -6.3 |
| ablation: hybrid without neighbour gate | 11.9 | 16.6 | -11.0 / -5.6 |

**rigid** (n=8)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 20.8 | 415.6 | +414.7 / +20.8 |
| p10 hull fill | 35.3 | 527.1 | +526.2 / +35.3 |
| oracle stacked restore | 73.8 | 453.4 | +452.5 / +73.8 |
| learned (model volume) | 41.2 | 474.2 | +464.1 / +40.4 |
| learned hybrid (auto + hidden columns next to neighbours) | 44.0 | 481.5 | +480.6 / +44.0 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 42.1 | 468.1 | +467.2 / +42.1 |
| ablation: hybrid without neighbour gate | 45.2 | 488.2 | +487.6 / +45.2 |

**stacked (>= 10% footprint)** (n=6)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 51.3 | 513.4 | +479.2 / +5.9 |
| p10 hull fill | 42.4 | 655.8 | +631.9 / +22.6 |
| oracle stacked restore | 70.2 | 553.4 | +539.1 / +65.6 |
| learned (model volume) | 48.3 | 556.2 | +516.0 / +8.3 |
| learned hybrid (auto + hidden columns next to neighbours) | 56.1 | 594.6 | +567.3 / +33.3 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 54.5 | 577.3 | +549.5 / +30.9 |
| ablation: hybrid without neighbour gate | 55.3 | 599.8 | +573.4 / +34.9 |

**not stacked (< 10%)** (n=11)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 9.5 | 39.5 | +26.4 / -3.7 |
| p10 hull fill | 11.9 | 39.5 | +28.5 / +2.1 |
| oracle stacked restore | 9.5 | 38.8 | +27.5 / -3.7 |
| learned (model volume) | 18.6 | 55.5 | +48.9 / +16.3 |
| learned hybrid (auto + hidden columns next to neighbours) | 11.9 | 39.6 | +30.4 / -3.4 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 11.9 | 39.5 | +30.1 / -3.7 |
| ablation: hybrid without neighbour gate | 11.9 | 41.5 | +32.8 / -2.6 |

**all, leafy excluded** (n=14)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 9.5 | 17.7 | -7.3 / -4.9 |
| p10 hull fill | 12.2 | 17.8 | -1.1 / -0.7 |
| oracle stacked restore | 11.7 | 21.4 | +6.3 / -4.9 |
| learned (model volume) | 22.8 | 24.1 | +1.7 / +0.1 |
| learned hybrid (auto + hidden columns next to neighbours) | 14.5 | 20.2 | +1.2 / -4.5 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 13.7 | 19.9 | +0.6 / -4.9 |
| ablation: hybrid without neighbour gate | 15.7 | 20.6 | +2.5 / -3.7 |

**stacked, leafy excluded** (n=4)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 19.1 | 28.6 | -22.7 / -13.2 |
| p10 hull fill | 29.7 | 29.3 | -6.6 / -7.0 |
| oracle stacked restore | 21.4 | 43.5 | +22.1 / -1.1 |
| learned (model volume) | 41.2 | 40.6 | -19.7 / -32.8 |
| learned hybrid (auto + hidden columns next to neighbours) | 35.7 | 37.2 | -3.8 / -2.4 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 34.5 | 36.4 | -5.4 / -3.6 |
| ablation: hybrid without neighbour gate | 35.0 | 37.2 | -2.3 / -0.1 |

**not stacked, leafy excluded** (n=10)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 9.5 | 13.3 | -1.1 / -4.9 |
| p10 hull fill | 10.7 | 13.3 | +1.1 / -0.7 |
| oracle stacked restore | 9.5 | 12.5 | +0.0 / -4.9 |
| learned (model volume) | 17.5 | 17.5 | +10.2 / +8.3 |
| learned hybrid (auto + hidden columns next to neighbours) | 10.7 | 13.4 | +3.3 / -4.5 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 10.7 | 13.3 | +3.0 / -4.9 |
| ablation: hybrid without neighbour gate | 11.5 | 14.0 | +4.4 / -3.7 |

Control (not learned): B2 auto x 1.02, the single scalar that minimises val median APE; all items: 11.7 | 211.0 | +191.9 / +7.8 (APE median | mean | signed mean / median); not stacked: 11.7 | 40.2 | +28.9 / -1.7; stacked: 50.3 | 524.3 | +490.8 / +8.0.

Mean mL added vs B2 auto: isolated (n=11): hybrid +5.16, occluded-only hybrid +4.62, ungated hybrid +7.10, model volume +14.73, p10 hull +6.53, oracle stacked restore +1.44; mean GT volume of isolated items 279 mL; stacked (n=6): hybrid +12.83, model volume +7.42, p10 hull +24.32, oracle +33.50. Isolated: items with added > 0.5 mL (hybrid): 6 of 11 (occluded-only: 6; ungated: 10).

## val+test

n = 142 items (71 soft, 71 rigid, 74 stacked >= 10%, 18 leafy). Baseline reproduction max |oracle-script base - feature auto| = 0.000 mL.

**all** (n=142)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 28.1 | 99.9 | +52.7 / -13.3 |
| p10 hull fill | 26.5 | 113.4 | +78.2 / -6.3 |
| oracle stacked restore | 23.4 | 101.1 | +75.5 / -1.3 |
| learned (model volume) | 26.3 | 92.7 | +63.7 / -0.5 |
| learned hybrid (auto + hidden columns next to neighbours) | 21.8 | 107.7 | +76.3 / -5.2 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 22.2 | 103.6 | +70.1 / -5.9 |
| ablation: hybrid without neighbour gate | 23.2 | 108.3 | +79.1 / -1.5 |

**soft** (n=71)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 26.7 | 46.6 | -11.4 / -23.8 |
| p10 hull fill | 23.8 | 45.9 | -0.2 / -14.3 |
| oracle stacked restore | 15.7 | 38.2 | +6.0 / -7.7 |
| learned (model volume) | 16.1 | 29.8 | +3.2 / -3.2 |
| learned hybrid (auto + hidden columns next to neighbours) | 15.8 | 41.1 | +4.2 / -8.5 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 17.3 | 41.3 | +3.2 / -8.7 |
| ablation: hybrid without neighbour gate | 16.2 | 40.3 | +6.2 / -8.2 |

**rigid** (n=71)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 35.7 | 153.1 | +116.7 / -4.7 |
| p10 hull fill | 27.2 | 180.9 | +156.5 / +6.2 |
| oracle stacked restore | 37.7 | 163.9 | +145.0 / +13.1 |
| learned (model volume) | 44.3 | 155.6 | +124.3 / +11.4 |
| learned hybrid (auto + hidden columns next to neighbours) | 32.4 | 174.2 | +148.5 / +6.1 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 32.3 | 166.0 | +137.0 / +3.4 |
| ablation: hybrid without neighbour gate | 32.4 | 176.3 | +152.0 / +9.4 |

**stacked (>= 10% footprint)** (n=74)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 36.2 | 65.2 | -4.5 / -30.7 |
| p10 hull fill | 29.7 | 69.0 | +18.6 / -18.1 |
| oracle stacked restore | 29.3 | 64.9 | +35.0 / -2.0 |
| learned (model volume) | 32.1 | 68.0 | +26.5 / -12.3 |
| learned hybrid (auto + hidden columns next to neighbours) | 32.1 | 68.7 | +24.3 / -10.2 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 32.1 | 64.9 | +17.7 / -11.4 |
| ablation: hybrid without neighbour gate | 28.1 | 69.1 | +27.5 / -8.8 |

**not stacked (< 10%)** (n=68)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 23.1 | 137.5 | +114.9 / -1.5 |
| p10 hull fill | 20.2 | 161.8 | +143.0 / +0.3 |
| oracle stacked restore | 19.4 | 140.5 | +119.7 / -0.8 |
| learned (model volume) | 22.9 | 119.5 | +104.3 / +8.7 |
| learned hybrid (auto + hidden columns next to neighbours) | 20.3 | 150.0 | +133.0 / +1.1 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 19.1 | 145.8 | +127.2 / +0.4 |
| ablation: hybrid without neighbour gate | 18.5 | 151.0 | +135.3 / +2.0 |

**all, leafy excluded** (n=124)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 25.1 | 42.5 | -8.2 / -17.2 |
| p10 hull fill | 22.4 | 44.1 | +6.3 / -7.7 |
| oracle stacked restore | 19.4 | 39.6 | +12.7 / -3.4 |
| learned (model volume) | 22.8 | 38.8 | +7.3 / -4.3 |
| learned hybrid (auto + hidden columns next to neighbours) | 18.9 | 42.7 | +9.1 / -6.5 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 19.1 | 41.9 | +5.9 / -7.2 |
| ablation: hybrid without neighbour gate | 18.5 | 42.4 | +10.9 / -5.7 |

**stacked, leafy excluded** (n=65)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 31.5 | 39.2 | -35.1 / -31.5 |
| p10 hull fill | 27.2 | 34.5 | -19.1 / -22.1 |
| oracle stacked restore | 26.1 | 30.8 | -0.0 / -2.6 |
| learned (model volume) | 29.8 | 34.4 | -9.7 / -15.9 |
| learned hybrid (auto + hidden columns next to neighbours) | 24.9 | 33.6 | -13.6 / -11.7 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 22.9 | 33.9 | -16.2 / -17.9 |
| ablation: hybrid without neighbour gate | 26.7 | 33.0 | -11.0 / -11.2 |

**not stacked, leafy excluded** (n=59)

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 16.0 | 46.2 | +21.4 / -6.0 |
| p10 hull fill | 15.7 | 54.7 | +34.4 / -1.2 |
| oracle stacked restore | 14.3 | 49.4 | +26.7 / -5.8 |
| learned (model volume) | 17.6 | 43.6 | +26.0 / +5.8 |
| learned hybrid (auto + hidden columns next to neighbours) | 16.5 | 52.7 | +34.0 / -0.4 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 15.7 | 50.6 | +30.3 / -1.2 |
| ablation: hybrid without neighbour gate | 16.4 | 52.8 | +35.1 / +1.1 |

Control (not learned): B2 auto x 1.02, the single scalar that minimises val median APE; all items: 27.8 | 101.2 | +55.7 / -11.6 (APE median | mean | signed mean / median); not stacked: 22.4 | 140.2 | +119.2 / +0.5; stacked: 34.9 | 65.4 | -2.6 / -29.4.

Mean mL added vs B2 auto: isolated (n=68): hybrid +5.68, occluded-only hybrid +4.53, ungated hybrid +7.53, model volume +0.46, p10 hull +6.80, oracle stacked restore +2.27; mean GT volume of isolated items 156 mL; stacked (n=74): hybrid +14.89, model volume +17.36, p10 hull +12.51, oracle +24.95. Isolated: items with added > 0.5 mL (hybrid): 54 of 68 (occluded-only: 38; ungated: 66).

## MF3D orbit (mode A, oracle names + GT masks, --volume auto; read-only; GT = mesh volume)

n = 299 items.

| variant | median APE % | mean APE % | signed bias % (mean / median) |
|---|---|---|---|
| B2 auto k=1.0 | 10.1 | 23.8 | +23.3 / +9.9 |
| learned (model volume) | 33.9 | 34.9 | -23.6 / -32.8 |
| learned hybrid (auto + hidden columns next to neighbours) | 10.1 | 23.8 | +23.3 / +9.9 |
| learned hybrid, occluded cells only (neighbour above predicted top) | 10.1 | 23.8 | +23.3 / +9.9 |
| ablation: hybrid without neighbour gate | 11.4 | 25.0 | +24.5 / +10.9 |

Hybrid: mean added +0.00 mL (median +0.00, p95 +0.00, max +0.00); items with added > 0.5 mL: 0 of 299; paired APE change median +0.00 pp, mean +0.00 pp. Model volume vs auto: mean -87.85 mL.

