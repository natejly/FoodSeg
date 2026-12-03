# Learned, probabilistic per-item volume model (2026-12-02)

CPU only; no GPU job was submitted. Everything here is simulated data; no real-scan accuracy claim is made or supportable (4 real weighed items exist). Numbers are strict per-item median APE in percent, `[95 % CI]` is a scene-clustered bootstrap (10 000 draws), paired deltas are on identical rows (negative = better). Result files: `$P/volmodel/results/out/*.json` (cluster) and `/tmp/volmodel/out` (local copy); status log `$P/volmodel/STATUS.md`.

**Bottom line.** A learned correction already exists and is the only thing that helps: the frozen `stack_sam_v2` takes plated per-item error from 30.9 to about 26 (asset-grouped CV, SAM masks) and, frozen, from 15.5 to 11.1 on MetaFood3D plated scenes (GT masks, 192 items, paired -4.4 [-8.1, -0.2]). Nothing new beats it: gradient-boosted quantile regression with extra height-field features (M2), PointNet / PointNet++-height / DGCNN point networks (M4) and Qwen name embeddings (M5b) are all within about +-1 pp of the stack's recipe under asset- and food-grouped CV and out of distribution (every paired CI contains 0). The point networks and the volume-free model show the geometric stage contributes real information (M3 +6.7 worse). Recommendation: **do not adopt a new model; keep `stack_sam_v2`**; the per-item < 10 % target is not reachable by learning on this data (floor about 26 % in-distribution with SAM masks). Probabilistic output is useful and works: 80 % intervals cover 80.6-80.8 % and the interval width ranks errors (Spearman 0.40-0.45; the 20 % widest-interval items have median APE 52 % against 22 % for the rest), so a scan can say "this item is uncertain".

## Disclosure of ordering (read first)
* The M0-M3 code (`pipeline/eval/volmodel_fit.py`) carries its model declarations and fixed hyper-parameters in its docstring and was committed before any held-out score existed, but the **first asset-grouped CV of M0-M3 on the pool was run (and its numbers seen) before this document was committed**. Nothing was tuned afterwards: the hyper-parameters below are the ones in that first run.
* M4 (point networks) and M5 (Qwen semantics) are declared here before any of their numbers exist. The M4 cluster jobs were submitted before this file was committed; their configuration is in `scripts/bouchet/volmodel_m4.sbatch` and `pipeline/eval/volmodel_m4.py` (committed first), and one bug (calibration split removed most of the training scenes, fit 499 rows) was found in the first launch from the log line alone, before any M4 prediction was scored, and fixed (commit "calibration split keeps scenes").

## Pre-declared models
All predict per kept run_meal item; "geometric" = run_meal `volume_ml` (`v_pipe`). Gate = scenes with >= 2 kept items (the frozen stack's gate); every model returns the geometric volume elsewhere.

| id | model | target | inputs | uncertainty |
|---|---|---|---|---|
| M0 | geometric, uncorrected | | | none |
| M1 | frozen `stack_sam_v2.pkl` as is | log(true/geo) | 119 pipeline columns | CQR 80 % |
| M1cv | the stack's recipe refit inside every fold (`rm_model.Spec()` defaults, no 54-config grid) | log(true/geo) | pipeline columns only | CQR |
| M2 | HistGradientBoosting, depth 3, 200 iterations, lr 0.05, leaf 20, l2 1, heads q10/q50/q90 | log(true/geo) | pipeline columns + height-field columns (`eval/volmodel_pts.py`: footprint, hull ratio, solidity, height stats, perimeter contact with neighbours / dish, noise proxy, ...) | split-conformal (CQR) from inner group-OOF |
| M3 | same learner, direct | log(true) | same, with every volume-valued column removed (`volmodel_data.VOLUME_LIKE`) | CQR |
| M4 | PointNet, PointNet++-lite (+/- height embedding), DGCNN (EdgeConv, k = 12, 0.14 M params) | log(true/geo) (residual) or log(true) (direct) | per item: 256 item points + 128 neighbour-item points + 128 dish points within 25 mm, channels (x, y, h_dish, h_table, item/nbr/dish flags, abs nz) + scalars (log geo volume [residual only], item count, kind) | quantile (pinball) head, CQR on held-out calibration groups |
| M5 | M2 / M4 + Qwen3-VL-8B semantics: (a) structured shape attributes, (b) frozen name embedding (FiLM / concat, heavy dropout) | as M2 / M4 | + semantics | as M2 / M4 |
| allocation arm | predict each item's share of the scene total, keep the geometric scene total | log[(t_i/sum t)/(v_i/sum v)] | as M2 | none |

Validation: 5 folds disjoint in **group and scene** (group = NV-3D mesh asset, else `proc:<name>`; `volmodel_data.group_folds`). M5 additionally holds out by **food name** (`group_food`) so a food never appears in train and test. Metrics: strict per-item median APE (matched items + 100 % for every unmatched scored GT item of the gated scenes; close to, not identical with, `eval.honest_metric`), per-scan total APE (sum of the kept items' volumes vs the GT scored total), signed bias, scene-clustered bootstrap CIs (10 000 draws, seed 0), paired deltas on identical rows.


## 1. What already exists (Step 1)

**The learned piece: `results/plated_volume/frozen/stack_sam_v2.pkl`** (sha256 `f190d385...`, `ADOPTED_STACK.md`, `FROZEN_STACK.md`, `LADDER.md`; code `pipeline/synth_learn/rm_*.py`).

| aspect | fact | source |
|---|---|---|
| inputs | per kept run_meal item, `rm_features.item_table` columns: item geometry (footprint, heights, carved / envelope / shell / hidden-volume terms, `hull_feat_*` convexity / fullness / view fractions), scene block (`s_*`: carve, views, plane, pose-refine, dish surface), contact extras from `lift.npz` (`x_*`: neighbour count and volume, contact fraction, view votes), kind and name-derived columns. **119 columns** (name-aware item model; 108 without names). Wall-clock columns removed in v2. | `rm_features.py`, checkpoint `cols` |
| model class | sklearn HistGradientBoosting: squared-error point head + q10 / q90 quantile heads, 80 % interval recalibrated by split-conformal CQR on out-of-fold predictions; also scene / class level models (the item-sum is the one used). 54-config grid chosen by min out-of-fold median APE. | `rm_model.py`, `rm_pipeline.py` |
| target | `y = log(target / max(v_pipe, 1 mL))`, clipped to +-3; target = sum of the shipped GT volumes of the scored GT items the pipeline item owns (`rm_match`). Ratio to the geometric estimate, not log-volume. Gate: scenes with >= 2 kept items. | `rm_model.target_of`, `rm_match.py` |
| training set | the 820-scene pool (sam3_lora train 589 + val 57 + dev 174), run_meal with SAM 3 "single food item" masks, merge none, oracle names: 656 scenes with >= 2 kept items, **2354 rows, 142 groups = 83 NV-3D mesh assets + 59 procedural names (66 distinct foods)**; rows by source: NV-3D 1317, procedural piece 762, leaves 141, topping 134; plate 1551, bowl 803; median 6 kept items per scene. No MetaFood3D mesh. | `stack/split.json`, this study's pool table |
| validation | strict scene+mesh 5-fold CV inside TUNE (433 scenes) for selection; TEST fold (29 groups, 387 scenes) one look; sealed v7h (120 scenes, 8 novel meshes) one look. | `FROZEN_STACK.md`, `STACK_PREREG.md` |
| gains | dev TEST per item 30.7 -> 24.2 (v1) / 25.2 (v2), dish total 16.3 -> 11.1 / 12.3; pooled OOF 30.9 -> 23.2; GT masks 29.6 -> 19.4 / 20.2. v6 (C1 alone vs C0) 73.8 -> 34.8. v7h strict 39.5 -> 32.0 (paired -7.6 [-13.5, -1.2]; v2 31.8), dish totals tied 15.9 vs 16.5. Earlier harness-learned correction: fresh held-out 25.2 -> 17.2. | `FROZEN_STACK.md`, `ADOPTED_STACK.md`, RESEARCH_HISTORY.md |
| limits | oracle names; synthetic; the dev prediction (24 %) was not met on v7h (32.0); the < 10 % per-item claim failed; no real-scan validation. | same |

**Learned approaches already REJECTED (do not re-run unknowingly)** (RESEARCH_HISTORY.md):

| approach | decisive number | stated reason |
|---|---|---|
| learned hidden-volume head (volume_head) | within distribution 51 -> 17-18 %; across batches test v12 51 -> 41 %, CI -21..+6 pp | does not generalise across batches; replaced by the carve `frac` model |
| PTv3 + Sonata 3D instance refiner (seg3d) | equals the lift in R2 within CIs, below it in R1 (-0.16 to -0.22 mIoU) | val power low (11 scans, 22 items); replaced by SAM 3 + carve |
| learned amodal U-Net | -4.0 [-11.0, +0.4]; sam3d_synth pooled median 28.1 -> 21.8 vs 26.5 for p10 hull fill | mixed, leaning null |
| SAM 3D (all variants) | oracle fusion with the GT mesh 3.47 vs 3.18 carve+frac; plated +11.8 [+4.9, +18.6] | even a perfect hidden-region prior does not beat carve + frac |
| learned density / mass model | out-of-fold 23.4 vs 19.9 table (+3.5 [-0.7, +7.7]); floor 14 % at perfect name and volume | density table + name dominate; not learnable from the labels available |
| learned separator (amodal_scene) | v4 n = 177: 20.8 vs full stack 23.7 but did not hold on v3 test (27.7 vs 16.8) | failed to generalise once |
| SAM 3 LoRA | strict median +2.5 [-3.0, +5.8] | masks improve, volume does not |
| N5k-trained regressors on real scans | -52.8 % / -61.2 % | do not transfer to phone captures |
| learned correction on top of C1 (this stack) | ADOPTED, not rejected: the one non-null learned result | |

**Would the PTv3 reasons apply to a much smaller DGCNN?** The PTv3 refiner failed on: (1) data / asset count (11 validation scans, 22 items; the history does not state the training-set size), (2) task framing (relabel SAM-lifted instance labels, where the 2D mask is the error and 3D geometry cannot fix it), (3) sim noise (trained and tested on one simulated noise model), (4) compute (PTv3 + Sonata). For a 0.14 M-parameter DGCNN regressing a per-item volume: (1) applies in full (the limiting resource is distinct foods / meshes, not parameters; a smaller net is less hungry but the same 142 groups bound it), (2) does not apply (scalar regression on the item's own points, not relabelling), (3) applies in full, (4) does not apply (30 epochs per fold take 226 s on 8 CPUs, `m4out_*` seconds field). The measured outcome below agrees with this reading: DGCNN matches the gradient-boosted model and the stack's recipe, it does not beat them.

**What would have to be different for a learned volume model to succeed where these failed:** (a) many more distinct meshes and food categories than 142 groups / 66 foods, including the target distribution (MetaFood3D-like compact rigid objects, whose geometric bias has the opposite sign to the pool's, see section 5); (b) a target the geometry cannot already produce (hidden volume of piled and stacked items), with the cause of the remaining error visible in the input (the point sets see only the visible surface, 78 % of pool rows have a touching neighbour); (c) label noise below the signal (the strict target for merged items is a sum of GT volumes, and 1.2 % of the strict rows are unmatched GT items); (d) evaluation grouped by mesh and by food, as here.

## 2. Data inventory (Step 2)

| record set | N | assets | per-item features | ground-truth volume | where | mesh identity | use here |
|---|---|---|---|---|---|---|---|
| pool, SAM masks (v3train, v3val, gtrain, gval) | 820 scenes, 3761 kept items, 2518 scored, **2354 gated usable** | 83 NV-3D + 59 procedural names | stored in the run JSON (`extras`, items) + `lift.npz` (fused cloud) | `gt_match.items[*].target_ml` | `$S/stack/runs/sam/<set>/*.json,*.lift.npz` | `gt_match.items[*].asset` (NV-3D asset id) or `proc:<name>` | training / CV (M0-M5) |
| pool, GT masks | 820 scenes, 2711 items, 2693 scored, 2537 usable | 131 groups | JSON only (no `lift.npz` kept) | same | `$S/stack/runs/gt/<set>/*.json` | same | GT-mask CV, GT-trained arms |
| dev 174 scenes | subset of the pool (dev.txt) | shares assets with training | same | same | inside the pool | | not separate |
| v5 / v6 / v7 / v8 | 150 / 150 / 120 / 150 scenes | v7: 8 novel NV-3D meshes + generators; v8: fresh generator seed 9 | v7 SAM A1 runs exist (`$S/headrun_c1a97dab/runs/A1/v7h`); v5, v6: only older runs, not re-scored; v8: scans only, run_meal GT-mask arm computed here (150 scenes, 28 s each, CPU) | | `$S/synthv*/heldout/scans` | v8 `gt.json` assets | v7h (SAM) and v8 (GT masks) used as held-out sets; v5, v6 not used (older run formats, spent) |
| MetaFood3D plated pilot_v2 | 12 scenes, 33 items (30 scored) | 19 MF3D meshes | SAM C1 runs exist (`$S/segbench/pilot/runs/C1`); GT-mask arm computed here | | `$S/mf3dplate/pilot_v2` | manifest `asset_id` | OOD test |
| segbench (QA-passing list `qa/passed.txt` at run time, 57 scenes) | 57 scenes, 192 scored gated items | MF3D meshes | GT-mask arm computed here; SAM dumps are a pending GPU job of another agent (`segb_dump`), so **no SAM-mask segbench run exists** | | `$S/segbench/scans` (regeneration of failed ids was still in progress) | manifest | OOD test (GT masks only) |
| MetaFood3D single-item simulated scans | 299 objects | 299 MF3D meshes | run outputs only in git tag `pre-jsoncut-backup`; scans in `$P/data/metafood3d/e2e_scans` | mesh volume | | | not used: single-item scenes are below the plated gate and a different regime |

Leakage facts (computed): the pool has **0 MetaFood3D meshes**; pilot shares 0 of its 15 foods with the pool; v7h shares 1 of 28 groups and 2 of 22 foods. All CV is by group (mesh asset, else procedural name) and scene (`volmodel_data.group_folds`, tested in `pipeline/tests/test_volmodel_data.py`); the M5 arm additionally by food name. Only 66 distinct foods exist, which caps what a food-held-out experiment can show.

## 3. Results on the pool: asset-grouped CV, SAM masks (Step 3)

2382 strict rows (2354 matched usable items + 28 unmatched counted 100 %), 656 scenes, 142 groups, 5 folds disjoint in group and scene (the training side of each fold keeps about 40 % of the rows because every scene holding a test-group item is dropped). M1 frozen is **in-sample here** (trained on all 820 scenes): shown for reference, never as evidence.

| model | strict median APE [CI] | paired vs M1cv | bias (median signed) | per-scan total APE |
|---|---|---|---|---|
| M0 geometric | 30.9 [29.4, 33.2] | +4.9 [+3.3, +6.7] | -7.4 | 15.6 [14.4, 17.2] |
| M1 frozen (in-sample) | 15.2 [14.4, 16.0] | | -0.8 | 9.0 |
| M1cv (stack recipe refit in CV) | 26.0 [24.7, 27.7] | | -0.3 | 13.6 [12.6, 14.7] |
| M2 GBM quantile + height-field features | 26.4 [24.9, 28.3] | +0.5 [-0.8, +1.6] | +2.0 | 13.9 [12.6, 15.3] |
| M2 on pipeline columns only | 26.3 [24.8, 28.2] | +0.3 [-0.9, +1.4] | +1.4 | 12.9 [11.7, 14.2] |
| M3 volume-free (features only) | 32.7 [31.2, 34.6] | +6.7 [+5.1, +8.2] | +2.3 | 17.1 [15.5, 18.7] |
| M4 PointNet, residual | 25.9 [24.6, 27.8] | 0.0 [-1.6, +1.5] | | 12.7 |
| M4 PointNet++-lite + height embedding, residual | 25.8 [24.4, 27.3] | -0.2 [-1.7, +1.1] | | 12.7 |
| M4 DGCNN (k 12, 0.14 M params), residual | 26.3 [24.9, 27.6] | +0.3 [-1.2, +1.5] | | 12.4 |
| M4 PointNet, direct (no geometric volume input) | 31.4 [29.7, 32.9] | +5.4 [+3.5, +6.9] | | 14.7 |
| M4 PointNet++-lite + height, direct | 29.9 [28.5, 31.5] | +3.9 [+2.1, +5.5] | | 15.4 |
| M4 DGCNN, direct | 31.0 [29.5, 33.0] | +5.0 [+3.1, +7.0] | | 15.2 |

Readings. (1) The learned correction is worth about 5 pp per item (M0 vs M1cv), 2 pp per scan. (2) The new features (M2) and every point network are statistically indistinguishable from the stack's recipe: the information in the visible geometry is saturated at about 26 %. (3) The point networks that never see the geometric volume (direct) reach 30-31 %, equal to M0 (30.9) and better than the volume-free GBM (32.7): the raw visible points carry about as much volume information as the carve + shell pipeline, but the pipeline's own estimate remains a necessary input (M3 and direct nets +4 to +7 worse than M1cv). (4) PointNet++ with the height embedding is the best direct net (29.9 vs 31.0-31.4), the PointRAFT ordering (height embedding helps) holds in direction, but with a CI that overlaps DGCNN's. No ordering claim is supported (single seed per fold). (5) Cost: PointNet 45 s, PN2h 72 s, DGCNN 226 s per fold (30 epochs, 8 CPUs); GPU not needed.

By stratum (asset CV, matched items; `cv_pool_sam_group_asset.json`): M0 / M1cv / M2 touching 29.7 / 25.7 / 25.6, isolated 35.1 / 25.8 / 28.1, sparse (<= 3 kept) 26.0 / 25.1 / 24.1, crowded (>= 5 kept) 32.9 / 26.3 / 27.2, size tertile small 41.0 / 35.8 / 36.0, mid 27.8 / 22.1 / 23.3, large 25.9 / 24.5 / 22.1, bowl 38.4 / 33.0 / 33.7, plate 28.6 / 22.9 / 23.5. Small items and bowls stay worst; signed bias of small items is +24 % (overestimated) after correction.

**Food-held-out CV** (a food never in train and test; 66 foods, 5 folds, `cv_pool_sam_group_food.json`, `m4_group_food.json`): M0 30.9; M1cv 25.2 [24.0, 27.0]; M2 24.4 [23.0, 26.0] (vs M1cv -0.8 [-2.0, +0.1]); M3 31.0; PointNet 25.8 [24.3, 27.6] (+0.6 [-0.8, +2.0]); PN2h 26.3 (+1.1 [-0.4, +2.4]); DGCNN 26.4 (+1.2 [-0.4, +2.5]). Holding out whole foods does not change the picture.

**Allocation arm** (predict each item's share of the scene total, total kept from the geometric pipeline; scenes with >= 2 scored items, 637 scenes, 2362 rows): asset-held-out 28.1 [26.6, 29.9] vs M0 30.9 (-2.8 [-4.3, -1.5]), but worse than M2 per item (+1.7 [+0.1, +3.2]); food-held-out 27.8 vs M2 24.4 (+3.4 [+2.0, +4.8]). Reallocating volume between items with the total fixed is worth about 3 pp; the per-item correction (which also moves the total) is worth more. On touching items 29.7 -> 27.5 (allocation) vs 25.6 (M2). The geometric total is not good enough to hold fixed.

**Calibration and uncertainty** (asset CV, `cv_pool_sam_group_asset.json`, `m4_group_asset.json`): coverage of the 80 % interval M1cv 80.6 %, M2 80.8 %, M3 82.1 %, point networks (residual) 81.0-82.6 %, direct nets 77.2-79.8 %; median interval ratio hi/lo 3.0 (M2), 3.5 (nets), 4.0 (M3). Does the width rank the error? Spearman(width, |log error|): M2 0.45, M1cv 0.40, M3 0.31, residual nets 0.29, direct nets 0.05-0.13. Flag the 20 % widest: M2 median APE 52 % flagged vs 22 % rest; M1cv 50 % vs 22 %. Food-held-out: GBM intervals over-cover (83.3-83.4 %, the inner CQR folds are group-grouped by mesh, not by food), point-net intervals under-cover (74.0-76.8 %, a 15 % calibration group split). Sharpness: an 80 % interval is a factor 3 wide; that is the honest uncertainty at 26 % median error.

**Learning curve** (M2, mean of 3 random group subsets of each training fold, asset-grouped, `cv_pool_sam_group_asset.json`, label = approximate number of training groups): 9 groups 34.7, 18 groups 30.4, 36 groups 26.2, 64 groups 27.2, 91 groups 26.4 (M0 = 30.9). The curve falls until about 36 groups and is flat beyond (food-held-out: 8 foods 32.0, 17 foods 27.3, 30 foods 25.6, 42 foods 24.4, still falling slowly, about 1 pp per 12 foods). Reading: with the same generator and asset type, more renders would not help the in-distribution number; what limits it is the information in the features (the point nets agree) and label noise, not the training size. More foods may still help slightly (food curve), and a different distribution (MetaFood3D) needs its own coverage (section 5).

## 4. The test that matters: frozen models on held-out sets (Step 4)

Models fitted on the whole pool, frozen, scored on sets that share no mesh with it (v7h: 1 of 28 groups shared; pilot, segbench: 0 of MetaFood3D). Same masks and names for all models. The stack checkpoint M1 was fitted on the **SAM-mask** rows; the models of this study are fitted on the arm named.

**MetaFood3D plated, GT masks, oracle names** (run_meal on `gt/masks`, merge none; the stack's own gate; strict rows; the pool arm the models are fitted on is stated):

| model (fit arm) | segbench 192 items / 56 scenes | vs M0 (paired) | pilot 30 / 12 | v8 458 / 119 (synthetic, fresh) |
|---|---|---|---|---|
| M0 geometric | 15.5 [11.9, 19.2] | | 18.5 [13.3, 27.3] | 26.2 [22.1, 31.2] |
| **M1 frozen stack_sam_v2** | **11.1 [9.4, 14.8]** | **-4.4 [-8.1, -0.2]** | 16.0 [6.1, 23.1] | 25.8 [22.8, 27.7] |
| M1cv (SAM arm) | 11.1 [8.5, 14.7] | -4.4 [-7.2, -0.9] | 17.2 | 25.2 |
| M2 pipeline columns (SAM arm) | 11.8 [10.2, 14.9] | -3.7 [-6.4, -0.1] | 16.4 | 24.4 [21.6, 27.6] |
| M1cv (GT arm) | 19.6 [14.8, 22.4] | +4.0 [-1.1, +7.6] | 21.9 | 23.9 [21.1, 28.3] |
| M2 (GT arm) | 22.0 [17.3, 27.4] | +6.5 [+2.5, +10.9] | 27.3 | 24.9 [20.6, 29.1] |
| M3 volume-free (SAM / GT arm) | 18.9 / 33.8 | +3.4 [-1.8, +10.4] / +18.3 | 23.7 / 32.3 | 36.4 / 46.8 |

Per-scan total APE on segbench: M0 12.5, M1 8.7, M2 (SAM arm) 9.8, M2 (GT arm) 26.3; v8: M0 12.0, M1 14.5, M2 14.1 (the learned models do worse on totals than the geometric sum on v8, where totals are unbiased already). Bias: on segbench M0 overestimates (+9 % median signed; small items +20 %), M1 -0.5 %, GT-arm-trained M2 +21 %.

Reading. (1) On MetaFood3D the frozen stack improves per item by 4.4 pp (CI just excludes 0) and per scan by 3.8 pp. (2) The new models are no better than M1 (paired M2 vs M1 +0.7 [-1.3, +3.2]; M1cv +0.0 [-2.6, +2.7]) when fitted on the same SAM-mask rows. (3) **Fitted on the GT-mask rows they are worse than not correcting at all on MetaFood3D** (M2 +6.5 [+2.5, +10.9] vs M0, bias +21 %): the pool's GT-mask rows teach "volume is under-estimated" (pool M0 bias -7 %), MetaFood3D meshes are over-estimated by the geometric stage (+9 %), so the correction pushes the wrong way. The SAM-mask rows give a correction with the right sign on MetaFood3D; why the two arms differ (merge handling, fewer fragments, different row mix) is **not diagnosed here**. Disclosure: the SAM-arm refit on MetaFood3D was run after the GT-arm result was seen; it is a second look at segbench, not an independent confirmation. (4) The direct, volume-free model is the worst everywhere (M3 +3 to +18 vs M0): the deterministic stage is doing most of the work.

**Synthetic held-out v7h, SAM masks, oracle names** (278 gated items, 84 scenes; v7 is spent and was never in the pool): M0 32.0 [26.4, 38.1]; M1 frozen 29.0 [23.7, 33.9]; M1cv 29.1 [25.5, 33.5]; M2 26.2 [19.6, 33.8] (vs M1 -2.8 [-6.7, +2.8]); M3 32.1; M4 (3-seed ensembles) PointNet 28.6, PN2h 28.5, DGCNN 28.7 (each vs M1 -0.3 to -0.5, CIs about +-5). 80 % interval coverage M2 79.9 %, M4 71.9-73.7 %; Spearman(width, error) M2 0.59, M4 0.44-0.46. Scan totals: M0 15.0, M1 16.1, M2 14.8, PointNet 13.5. These rows are gated matched items only, so they are not the repo's v7 strict table (39.5 / 32.0, which counts unmatched GT items as 100 % and every GT row in single-item scenes).

**MetaFood3D plated with SAM masks** exists only for the 12-scene pilot (30 items; segbench SAM dumps are pending on another agent's GPU job): M0 19.5 [11.6, 29.1], M1 19.9 [16.0, 26.2], M2 17.5 [14.4, 23.9], M3 27.6, point nets 18.9-25.1; nothing is distinguishable at n = 30.

**Diagnosis.** The learned models do not beat M1 out of distribution because (i) the features are saturated: five different learners (GBM, PointNet, PointNet++-height, DGCNN, name-augmented GBM) all land at 26 +- 1 on the same folds, so the limit is information and labels, not model class; (ii) too few assets is not the cause in-distribution (learning curve flat beyond 36 groups) but is the cause of the sign error on MetaFood3D (no MetaFood3D mesh in training); (iii) label noise: the strict target for a merged item is a sum, 1.2 % of the strict rows are unmatched GT items counted 100 %, and the per-item median is dominated by the small-item stratum (41 % median APE for the smallest tertile) where the hidden fraction cannot be seen; (iv) the target is not what the cluster of errors is made of: the ladder (`LADDER.md`) puts the largest remaining term in the split between touching items, and the allocation arm shows that this cannot be fixed by reallocation alone.

## 5. M5: Qwen3-VL semantics (a, b, c)

Guardrails as requested: validation by food as well as by mesh; the name-only control (embedding only, no geometry, no geometric volume, direct log-volume target) reported next to every semantic arm; semantics are expected to help only through shape priors, not magnitudes (the VLM's density / kcal numbers were noise, RESEARCH_HISTORY "agentic_food").

**(b) frozen Qwen name embedding, tabular version, measured.** Qwen3-VL-8B language tower (fp32, CPU, text only, prompt "A photo of {name} served on a plate.", mean over tokens), 127 oracle names, 4096-d, PCA-whitened to 8 components fitted on the training names of each fold (`eval/volmodel_m5.py`, `scripts/bouchet/volmodel_qwen_embed.sbatch`). Two earlier embedding runs had NaN rows (bf16 and an empty pooling slice for short prompts); the numbers below are from the fixed run `name_emb_v2.npz` (0 NaN rows).

| fold type | M2 | M2 + Qwen name embedding | paired | name-only control | M3 volume-free |
|---|---|---|---|---|---|
| held out by food (66 foods) | 24.4 [23.0, 26.0] | 25.1 [23.7, 26.9] | +0.7 [0.0, +1.5] | 62.4 [56.7, 65.4] | 31.0 |
| held out by mesh (142 groups) | 26.4 [24.9, 28.3] | 26.0 [24.1, 27.4] | -0.5 [-1.7, +0.2] | 59.8 [54.3, 65.1] | 32.7 |

The embedding adds nothing (food-held-out slightly worse, mesh-held-out slightly better, both CIs contain 0). The name-only control predicts volume from the food name alone with 60-62 % median error, 2.6 pp better when the same food may appear in training through another mesh than when it cannot: memorisation exists but is small and carries no per-item information (the item volume varies far more within a food than between foods). This is consistent with the expectation that names do not supply magnitudes. The point-network version (FiLM on the global feature) was not run: the tabular result shows no signal for it to exploit; **not measured**.

**(a) structured shape attributes from Qwen3-VL-8B: written, not run (needs a GPU).** `eval/volmodel_qwen.py attrs` asks, with strict JSON-schema decoding and temperature 0, per name and per item with its best-view crop (largest GT-mask frame, bbox +25 %): kind, hollow or porous, rigidity, typical single-piece length / width / height, sits flat / mounds / stacks / spreads, expected hidden fraction, confidence; never weight, density or volume. Cached to jsonl, resumable. Request for `scripts/bouchet/volmodel_qwen_attrs.sbatch` (NOT submitted): 1 GPU (H100 or H200, 80 GB), 6 CPUs, 64 GB RAM, 1.5 h limit, about 20-40 min wall (model load 3 min; about 127 name requests and about 2,900 item requests of about 100 output tokens at batch 64), partition `gpu_devel,gpu_h100,gpu_h200`. Ablation to run afterwards, same folds as above: M2 and M4 with and without the attribute columns, held out by food, with the name-only control. Prior: no gain (the kind column is already an input and the names are oracle).

**(c) point tokens projected into the LLM (PointLLM-style): description only, not built.** A point encoder (DGCNN or PointNet++ with the height channel) produces about 64 tokens per item, a linear projector maps them into Qwen3-VL's embedding space, the LLM is LoRA-tuned to emit a log-volume (or a quantile triple) from "item name + point tokens + best crop". It needs: at least 20-50 k labelled (item, view crop, point set, true volume) records over several hundred distinct meshes with a food-category-held-out split (the pool has 2,354 rows, 142 groups: far below what a 8B backbone can use without memorising), and GPU-hours of the order of 50-100 on H100 for projector + LoRA training. Not justified by the M5(b) null.

**Second use of DGCNN (segmentation track, not built).** Per-point instance embeddings or boundary prediction on the plate cloud (EdgeConv features, a contrastive instance-embedding loss or a per-point "boundary with another item" logit) to split touching items before the carve. This belongs to the segmentation work: the allocation term is the largest remaining one in `LADDER.md` (touching items 42.5 vs isolated 21.0 with GT masks), the allocation arm above shows reallocation alone is worth about 3 pp, and the earlier DGCNN touching-food segmentation (mIoU 0.9453, 9.82 % volume MAPE on clean sampled MetaFood3D clouds, RESEARCH_HISTORY phase 1) has never been tested on sensor-noise fused clouds.

## 6. What a larger effort would need (Step 5)

Facts that set the design: asset-grouped learning curve flat beyond about 36 groups of the same kind; the sign of the geometric bias changes with the asset family (pool M0 -7 %, MetaFood3D plated +9 %); only 4 real weighed items exist.

Proposal: **one purpose-built training set** with the existing generator `pipeline/synth` (about 5-8 GPU-minutes per 24-view scene on a rtx6000/H100), plated scenes with 3-8 items (the pool's mix of plate / bowl, touching rate 78 %), oracle names.
* Scenes: 1,200 with LiDAR `iphone_v2` (100-160 GPU-h) plus 600 with `truedepth_v1` (`pipeline/synth/truedepth.py`, 50-80 GPU-h): **150-240 GPU-h in total**, about 25 scenes per hour per GPU. CPU: run_meal about 28 s per scene (GT masks), about 60 s per SAM replay: about 50 core-hours; SAM 3 dump about 15 s per scene, about 8 GPU-h. Both the SAM-mask and the GT-mask arm are needed (the arm decides the sign on MetaFood3D, section 4).
* Asset pools: MetaFood3D (about 750 meshes, categories with weights) as the main pool, split by **food category**: about 600 meshes (about 80 % of categories) train, about 150 meshes in held-out categories test, never rendered into training scenes; keep the 83 NV-3D training meshes and the 8 novel ones as a second family; keep the procedural piles / purees for the amorphous kinds. The MetaFood3D plated evaluation (segbench, pilot) must stay out of the training meshes.
* Expected effect, honestly bounded: the in-distribution curve says no gain from more of the same, so the gain must come from (i) covering the MetaFood3D-like family so the bias sign is learned (unmeasured), (ii) the foods curve (about 1 pp per 12 new foods at 40 foods, shrinking). The < 10 % per-item target is not expected: the features saturate at about 26 % on SAM masks and about 22 % on GT masks, and kcal additionally carries the density and naming floors (mass floor 14 % at perfect name and volume, N5k database floor 11.1 %, RESEARCH_HISTORY), so no volume model alone can bring median calorie error below 10 %.
* Sim-to-real risk: the only real evidence is 4 weighed items (2 scans), the sensor profiles are fitted on 7 real iPad scans and an independent check did not confirm the `iphone_v2` tilt / edge tuning (RESEARCH_HISTORY, synth_v5); the learned correction was never validated on a real scan, and its correction sign depends on the asset family. A literature value (tree-volume study, not measured here) reports up to a 20 % aggregate sim-to-real gap without adaptation. Any claim from the larger set must be reported as simulated, and at least 100 real weighed plated items (about 30 scans) are needed before a real-scan claim.

## 7. Literature (as supplied by the literature agent, NOT measured here)
PointRAFT (potato tuber weight from partial top-view RGB-D clouds, 859 tubers, arXiv 2512.24193): per-cloud MAE PointNet 16.5, PointNet++ 15.8, PointMLP 14.7, compact PTv3 14.3, DGCNN 13.4 g; a height-above-support embedding on PointNet++ cut MAE 26 % (11.7 g). Used: every point carries height-above-dish and height-above-table channels (`volmodel_pts.py`), PointNet++-lite with and without the embedding (`volmodel_net.PN2Height`), DGCNN first. ModelNet-C remarks (DGCNN mid-pack, PointNet++ weakest under local dropout) motivated the DGCNN arm and the rotation-about-gravity and point-subsampling augmentation. Small-data scalar regression studies (livestock, tubers, trees) use 1-3 M parameter networks; a synthetic-to-real tree-volume study saw up to 20 % aggregate gap. In this study the height embedding gave the best direct net (29.9 vs 31.0-31.4) but with overlapping CIs and one seed.

## 8. Not verified / caveats
* All simulated; no real scan. Oracle names; the stack's gate (>= 2 kept items).
* "Strict" here = matched usable items plus 100 % per unmatched scored GT item of the gated scenes (`volmodel_data.strict_rows`); it is close to, not identical with, `eval.honest_metric`; v7h rows are gated matched items only, so they differ from the repo's v7 numbers.
* M1 frozen is in-sample on the pool; its out-of-pool numbers (section 4) are the evidence.
* The SAM-arm refit on MetaFood3D is a second look at segbench after the GT-arm failure; the cause of the arm difference is not diagnosed.
* M4: one seed per CV fold (3-seed ensembles only for the OOD scoring); hyper-parameters fixed, no tuning; 30 epochs; fold training sets are small (about 960 fit rows after the strict split and the calibration hold-out).
* Bugs found and fixed after seeing numbers (disclosed): direct-mode nets first trained on a target clipped to +-3 (capped at 20 mL; 74-77 % error, artefact), then with target centring (still 74 %), fixed by removing the clip; M4 CV calibration split first dropped whole scenes (fit 499 rows) and was fixed before scoring; Qwen embeddings NaN twice. Nets in sections 3-4 are the fixed runs; the first-run json files are kept (`m4_group_asset_firstrun.json`, `m4_group_asset_direct_clipbug.json`).
* The segbench list was the 57 QA-passing scenes at run time; regeneration of failed ids was still running, so the benchmark may change. The SAM-mask segbench run needs the pending `segb_dump` GPU job (not mine). The M5(a) attribute run and the M5(b) FiLM version are not measured. The calorie target was not evaluated end to end.
* Pre-declaration order: see "Disclosure of ordering" near the top.

---
