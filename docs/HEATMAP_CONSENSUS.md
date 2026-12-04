# Heatmap / soft-evidence consensus for per-food volume: pre-declaration (2026-12-02)

Status: **PRE-DECLARATION, committed before any heatmap number was scored.** Results sections are appended below the line "RESULTS" as they are produced. Phase 1 = arms H1-H3 (CPU only, DEV only). Phase 2 (learned fusion H4/H5, H6) is declared here so it cannot be tuned against phase-1 outcomes, but is NOT implemented in phase 1.

Goal: lowest per-NAME volume APE on fully plated scenes, with oracle food names and per-name counts (manifest `items[].name`) as the only GT-derived input. GT point labels (`gt/points.npz`) and GT volumes are used for scoring and for diagnostics ("per-point top-1 accuracy") only, never at inference.

## What is different from the earlier point-level boundary CRF on hard labels (+0.001)
| earlier CRF (`foodscan.boundary_refine`) | here |
|---|---|
| input = one hard label per point from a winner-take-all co-vote (the evidence of every frame is collapsed to a vote) | input = per-point, per-name **soft evidence** aggregated over all 24 views down to the SAM score floor 0.05 (every mask, not the top one), plus explicit background / dish / clutter evidence |
| unary from hard votes, pairwise smoothing of labels | evidence is **normalised across names per point** (a point on which every name prompt fires carries no information; contrast and an explicit background class matter) and kept as probabilities with an entropy |
| output = relabelled points; volume = per-item carve | H2 never draws a boundary: the carved column volumes of the whole food region are **allocated** to names by p(name | column), so a column on a boundary contributes fractionally to both neighbours; H3 optimises a global labelling on a supervoxel graph with oracle constraints (every listed name gets volume, per-name count K) |

Honest expectation: the volume stage already carves with an owner rule, so allocation is the only thing a heatmap can change. If SAM name evidence is not discriminative between touching foods after normalisation, nothing here helps; the diagnostics in RESULTS measure exactly that.

## Data and the evidence limitation
The SAM 3 dumps (`eval.samlift_dump`, `$S/volseg/dump*/segbench/<scene>.npz`) store **binary masks (bit-packed) + scores** per frame and prompt, not mask logits. A true per-pixel heatmap (logit field) therefore does not exist; the per-pixel evidence used here is **mask membership weighted by the mask score** (per pixel: max over all masks of the prompt of score x membership). A re-dump with `return_logits` would give true heatmaps; that needs a GPU job and is out of scope for phase 1.

## Pre-declared arms
All arms use the same fused cloud as the adopted volume stage (the `xyz` of the baseline `lift.npz`, checked point-for-point), the same refined poses (depth-only pose refinement exactly as `run_meal`'s default for a maskless scan), the same plane / dish surface / carve gate / carve margin / shell + hidden model code (imported from `foodscan`, not edited).

* **H0** (baseline, read not recomputed): hard co-vote lift + adopted volume stage, `$S/volseg/out/sam/B/segbench` ("single food item" dump, 25 scenes) and `$S/volseg/out/food_none/B/segbench` ("food" dump, 40 scenes); score variant `raw` (before the learned correction) is primary.
* **G0**: frozen geometric refinement (`seg_G0`), read.
* **H1** heatmap field. Per fused point i and prompt q (generic "food", every oracle name, plate, bowl, cup, fork, knife, spoon, napkin, phone, sauce): evidence a_q(i) = sum_f w_f(i) e_f(q,i) / sum_f w_f(i) over the frames f in which i is visible (depth gate 10 mm as the lift, grazing < 75 deg), e_f = max over every mask of the prompt (score floor 0.05) of score x [i in mask], view weight w = cos(incidence) x min(1, 0.35 m / distance). Classes: one per oracle name (a_k) + background (b = max(a_plate, a_bowl, clutter prompts, c_t (1 - a_food))). Posterior p(k|i) = softmax_k(beta log(r_k + eps)), r = (a_k, b). Default **beta = 1, eps = 0.02, c_t = 0.3, no per-name rescale**; entropy H(p). Ablations: raw (no cross-name normalisation: argmax / Brier of a_k alone), per-name rescale (a_k / 95th percentile of a_k over food points), beta in {0.5, 1, 2, 3, 5}, no generic evidence, no background evidence. Output `<scene>.heat.npz`.
* **H2** soft volume without boundaries. Food region R = {i : 1 - p_bg(i) >= tau_fg} (tau_fg in {0.3, 0.5, 0.7}) or the baseline's own foreground (lift labels > 0) ("H0-fg", isolates allocation from foreground). One carve of R through the adopted stage (`carve_item_volume` + shell model + hidden model, as run_meal does per item), voxel survivors allocated to names; V_k = (corrected region volume / carved region volume) x sum over survivors of q_k. Variants: **H2-hard** (survivor -> nearest baseline-labelled point = the owner rule; an emulation check, it must land near H0), **H2-raw** (q = column-mean of p renormalised over names, beta 1), **H2-vox** (q from the 3 nearest food points of the voxel), **H2-sharp** (beta tuned on DEV, grid above), **H2-smooth** (edge-aware diffusion of p along a kNN surface graph, weights from normal agreement, colour and height creases; iterations in {5, 15, 40}).
* **H3** consensus optimisation on a supervoxel graph (`foodscan.labels.compute_superpoints`, 400 patches): unary = -log of the patch-mean p(k), pairwise Potts weight = patch contact x exp(-crease / colour terms), solved by alpha-expansion (own implementation on `scipy.sparse.csgraph.maximum_flow`; PyMaxflow is not installed and cannot be pip-installed on compute nodes; label propagation / ICM is the fallback); oracle constraints: every listed name receives at least 15 % of its fair share of the food area (iterative unary bonus), per-name count K by connected components + watershed on the dish-relative height (`geom_stages.do_split`). Hard labels -> `<scene>.seg.npz` / `.seg.json` -> `volseg_run --masks seg` (the real `run_meal`), so per-item scoring works. lambda in {0.5, 1, 2, 4}; H3-nocount = names only.

## Tuning protocol
DEV only (pilot s901000-11 and crowded scenes with N % 4 in (0, 1)). Selection rule: lowest median per-name APE on the DEV scenes; the grid is the one above, nothing outside it is tried; the in-sample optimum is reported next to a leave-one-scene-out (LOSO) estimate (the choice made without the scene is applied to it). Order: beta (on H2-raw) -> tau_fg -> smoothing -> H3 lambda. TEST scenes: the volseg STATUS says no TEST scene has a SAM 3 dump; that was true when it was written, but the segbench chain finished afterwards (`$P/segbench/dump/{single_stock,food_stock}` hold all 57 scenes, 29 of them TEST), so TEST **was run on CPU** with the frozen configuration written to `$P/heat/STATUS.md` before any TEST scene was touched (see RESULTS).

## Metrics (reuse `eval.volseg_score`)
Per-name total volume APE (primary; GT name volume = sum over scored GT items of the name), per-scan total, strict per-item (H3 only; H0 / G0 for comparison), signed bias; strata touching / isolated, different-name vs same-name neighbours, sparse vs crowded, plate vs bowl. Scene-clustered bootstrap CIs (2000 draws), paired deltas vs H0 on the same scenes. Energy-relevant view: mis-allocated volume between *different* foods as a fraction of the plate volume = (1/2) sum_k |V_k - GT_k| / sum_k GT_k per scene. Calibration: Spearman correlation between a food's mean per-point entropy (and the spread of its allocation) and its per-name |error|.
Heatmap diagnostics vs GT point labels (nearest GT point within 5 mm; table / clutter / container = background class): per-point top-1 accuracy with and without cross-name normalisation, log-loss, Brier, confusion between touching foods, entropy calibration (accuracy per entropy bin).

## Phase 2 (declared now, NOT implemented in phase 1)
* **H4 / H5** learned fusion on the heat features (declared by the phase-2 owner).
* **H6 per-food heatmap-conditioned volume estimator**: a query-conditioned regressor with no hard segmentation. Input for target food k = the dish-centred, gravity-aligned plate cloud (fixed N, density-aware sampling) with channels [xyz, height above dish, normal, colour, p(k|pt), max rival p(j != k), background / dish probability, entropy, view count]; optional top-down 128x128 height-map branch with the same channels. Output = food k's log-volume or fraction of the measured total (both tried), quantile / heteroscedastic head, a consistency step so per-food volumes sum to the measured total (with and without). Models: gradient boosting on heatmap-weighted statistics (H2 soft column volume, soft footprint, height moments, rival contact length) as the bar; PointNet++ / DGCNN reusing the `volmodel_*` M4 code; a 2D CNN. Ablations: hard-mask channel instead of the heatmap; no rival / background channels; geometry only + name embedding. Validation: leave-food-category-out and leave-scene-out on DEV, then nightgen.
  How H6 differs from the earlier rejected learned attempts (PTv3 label refiner, learned hidden-volume head, amodal U-Net): it predicts the **volume of one food directly** (not labels, not a hidden-volume add-on, not a completed shape), its input is **soft evidence** (a probability field with explicit rival / background channels, not a hard mask), it has a **physical height channel** (height above the fitted dish) and the measured column volumes, the model is **small**, and validation is **category-disjoint** (a food category never appears in both train and test).
  Phase-1 contract for H6: `<scene>.heat.npz` is self-sufficient (see "Files").

## Files
`$S/heat/field/{single,food}/<scene>.heat.npz` (GT-free): `xyz` (world, = the volume stage cloud), `local` (dish-centred gravity-aligned xyz: origin = food centroid on the table plane, axes = plane basis, z = height above the table plane), `h_dish` (height above the fitted dish surface), `normals`, `rgb`, `nviews`, `wsum`, `ev` + `prompts` (per-prompt evidence a_q), `names`/`counts` (oracle, from the manifest), `p` (n, K+1; last column = background), `entropy`, `plane` (normal, d, e1, e2, origin), `col_id` / `col_vol_ml` / `col_uv0` / `vox` (the adopted stage's corrected carve volume per 2 mm column of the whole food region, per-point column index). `<scene>.gtlab.npz` (GT label per fused point by nearest GT point, **for training / diagnostics only**) is kept in a separate file so the heat file stays GT-free.

---
# RESULTS (2026-12-02)

All numbers come from files in `results/heat/` (produced by `eval.heat_report` / `eval.volseg_score` from cluster outputs under `$S/heat/`). Scene-clustered bootstrap, 2000 draws, 95 % intervals. DEV = pilot s901000-11 plus crowded N % 4 in (0, 1): **25 scenes with the "single food item" dump (primary, the adopted C1 dump; 67 (scene, name) units)** and 40 scenes with the "food" dump (secondary replicate; 104 units; H0 = `food_none`). **TEST** = the 29 QA-passing scenes with N % 4 in (2, 3) (84 units), frozen configuration, scored once.

## 0. Deviations from the pre-declaration (all made before the number they affect was seen, except 4)
1. The per-name rescale was declared as an H1 ablation; it became a step of the H2 tuning path (before beta) because the diagnostics showed it moves top-1 accuracy by 11 points. The `method` (column vs voxel) step was added to the path as well.
2. Eight of the 25 single-dump scenes (17 of the 40 food-dump scenes) have a depth-noise estimate above 12 mm, so the adopted stage does **not** carve them (plane closing: mesh prism + underside correction). H2/H3 therefore needed a plane-closing region path (per-triangle prism contributions, allocated like voxels; `eval.heat_field.VolCtx.plane_triangles`). It reproduces the baseline's per-item volumes to 4e-16 (see section 1).
3. H3's min-volume constraint was declared as an iterative unary bonus; the first implementation see-sawed between names, it was replaced (before any H3 volume was scored) by a deterministic repair (`heat_core.repair_min_share`: the name takes the cheapest connected region of patches until it holds `min_share` x its count-weighted fair share of the food area, donors never fall below their own share). PyMaxflow is not importable in the thesis env; alpha-expansion runs on `scipy.sparse.csgraph.maximum_flow` (checked against brute force on random Potts graphs in `tests/test_heat_core.py`).
4. **Post-hoc, flagged as such**: after seeing that names whose prompt never fires (gyoza, melons) received no volume, an "explain-away" variant (`resid`, a name that never fires strongly takes the generic-food evidence that no detected name explains) was evaluated. It is reported but was **not** frozen and not run on TEST.
5. H3's lambda was chosen with a fast stand-in (the owner rule of the adopted stage applied to H3's labels on the region carve, `heat_volume.alloc_labels`, ~0.3 s/scene) and then confirmed with the real `run_meal` volume stage for lambda 0.5 / 2 (the stand-in, `results/heat/single/extras.md`, predicted 26.4 / 27.6 median per-name APE for lambda 0.5 / 2, the real runs gave 24.1 / 32.4).

## 1. Replication checks (the arms are inserted at the right place of the adopted stage)
For all 65 DEV scenes and all 29 TEST scenes `eval.heat_field` (a) rebuilt the fused cloud (same depth-only pose refinement and fusion as `run_meal`) and it is **point-for-point identical** to the baseline `lift.npz` cloud (max deviation 0.0 m), (b) re-ran `run_meal`'s own item loop (plane, dish surface, carve gate, carve / plane-closing volume, shell model, hidden model) on the baseline labels and got the baseline's per-item volumes (`volume_pipeline_ml`) with max relative deviation 4.4e-16. The region carve used by H2 therefore sits on exactly the adopted stage; the only approximation is that the region's shell / hidden correction is spread proportionally over the survivors (instance level: the region emulation with the baseline labels deviates from the baseline item volume by a median 4.0 %, p90 19.2 % over 81 items, `results/heat/single/extras.md`; per-scan totals agree, section 3).

## 2. What the heatmaps look like (H1)
Evidence = SAM 3 score x mask membership, max over every mask down to 0.05, quality-weighted mean over the visible views, cross-name normalised. The dumps hold **binary masks and scores only, no logits**; a re-dump with logits (GPU) would give true heatmaps.

![s902016: GT, baseline lift, entropy, p(background), p(name)](figures/heatmap/s902016_heat.png)

(s902016, crowded plate: cauliflower is clean (p ~ 0.9), falafel is recognised, the three gyoza get p ~ 0 everywhere because the gyoza prompt does not fire on them, the other two foods carry high entropy. `figures/heatmap/s902004_heat.png`: a lookalike scene where the cookies and crab cake prompts fire equally on everything, p ~ 0.4 each, entropy ~ 1 nat: the heatmap says "I do not know", which is correct. `s901000_heat.png`: a sparse scene that works.)

**Are the name prompts discriminative after cross-name normalisation?** Partly. DEV single dump, GT point labels as the reference, 25 scenes (full table `results/heat/single/diag.md`):

| metric | scene mean | point-weighted | n scenes |
|---|---|---|---|
| acc_all_p | 0.896 | 0.891 | 25 |
| acc_food_p | 0.571 | 0.557 | 25 |
| acc_food_names_only_p | 0.658 | 0.644 | 25 |
| acc_food_raw | 0.571 | 0.557 | 25 |
| acc_food_names_only_raw | 0.658 | 0.644 | 25 |
| acc_food_rescale | 0.685 | 0.671 | 25 |
| acc_food_names_only_rescale | 0.772 | 0.758 | 25 |
| acc_food_h0 | 0.511 | 0.477 | 25 |
| acc_bg_p | 0.980 | 0.989 | 25 |
| acc_bg_h0 | 0.981 | 0.990 | 25 |
| acc_band_p | 0.538 | 0.530 | 20 |
| acc_interior_p | 0.663 | 0.648 | 25 |
| acc_band_h0 | 0.388 | 0.369 | 20 |
| acc_interior_h0 | 0.516 | 0.482 | 25 |
| nll_p | 0.374 | 0.396 | 25 |
| brier_p | 0.166 | 0.173 | 25 |
| brier_raw | 0.280 | 0.295 | 25 |

* Raw per-name evidence a_k separates "this food" from "another food" with a mean per-(scene, name) AUC of 0.781; after cross-name normalisation the AUC is **0.885** (median 0.817 -> 0.924; 61 % of names >= 0.9, 7 % < 0.7). The Brier score halves (0.295 -> 0.173): normalisation is what makes the evidence a probability; it **does not change the argmax** (softmax is monotone: top-1 is identical with and without it, 64.4 % names-only on GT food points).
* What changes the argmax is the per-name rescale (prompts have very different score levels): 64.4 % -> 75.8 %, and the post-hoc explain-away 79.7 %. The baseline's hard lifted labels, named by the pipeline, are right on 47.7 % of the GT food points (unnamed instances count as wrong).
* Touching foods: of the food points within 6 mm of another food 45.5 % take the neighbour's name (names-only argmax) vs 36 % overall error; top-1 is 53 % in the boundary band vs 65 % in the interior (baseline hard labels: 37 % vs 48 %).
* Entropy is a usable confidence: accuracy 74.9 % / 75.8 % / 42.6 % in the three entropy terciles (Spearman -0.29). On TEST the same pattern holds more weakly (72.0 / 61.8 / 57.7 %, Spearman -0.15).
* TEST (29 scenes, frozen posterior config unchanged, `results/heat/test/diag.md`): top-1 63.7 % (rescale 69.3 %), AUC raw 0.742 -> normalised 0.847, fewer names above 0.9 (46 %). Worse than DEV, as expected for a configuration chosen on DEV and for a TEST split with more lookalike scenes.

H1 ablations (point-weighted, DEV single / TEST):

| posterior variant | names-only top-1 on GT food points % | top-1 over names + background, all labelled points % | NLL (nats / point) |
|---|---|---|---|
| default (beta 1, eps .02, c_t .3) | 64.4 | 90.4 | 0.348 |
| per-name rescale | 75.8 | 92.5 | 0.337 |
| no generic-food evidence (c_t term off) | 64.4 | 76.9 | 0.562 |
| no background evidence (b = 0) | 64.4 | 12.2 | 1.299 |
| beta 0.5 | 64.4 | 90.4 | 0.557 |
| beta 2 | 64.4 | 90.4 | 0.425 |
| beta 3 + rescale | 75.8 | 92.5 | 0.544 |
| beta 5 + rescale | 75.8 | 92.5 | 0.776 |
| rescale + explain-away (POST-HOC) | 79.7 | 93.1 | 0.316 |

TEST:

| posterior variant | names-only top-1 on GT food points % | top-1 over names + background, all labelled points % | NLL (nats / point) |
|---|---|---|---|
| default (beta 1, eps .02, c_t .3) | 63.7 | 91.6 | 0.339 |
| per-name rescale | 69.3 | 92.6 | 0.329 |
| no generic-food evidence (c_t term off) | 63.7 | 76.4 | 0.602 |
| no background evidence (b = 0) | 63.7 | 11.1 | 1.327 |
| beta 0.5 | 63.7 | 91.6 | 0.568 |
| beta 2 | 63.7 | 91.6 | 0.397 |
| beta 3 + rescale | 69.3 | 92.6 | 0.514 |
| beta 5 + rescale | 69.3 | 92.6 | 0.709 |
| rescale + explain-away (POST-HOC) | 72.1 | 93.1 | 0.316 |

Without the generic-food term the background class collapses (76.9 % vs 90.4 % all-point accuracy); without any background evidence it cannot be predicted at all. Sharpening (beta) leaves the argmax unchanged and only trades calibration (NLL gets worse above beta 1) for the sharper allocation used by H2.

## 3. H2: soft volume without boundaries
Tuning path on the 25 DEV scenes (pooled median per-name APE %, in-sample; LOSO = the choice made without the scene):

| step | pooled median APE % |  |
|---|---|---|
| rescale=false | 60.09 |  |
| rescale=true | 35.62 | <- chosen |
| rescale: LOSO (selection without the scene) | 35.62 | picks: rescale=truex25 |
| beta=0.5 | 33.07 |  |
| beta=1.0 | 35.62 |  |
| beta=2.0 | 33.61 |  |
| beta=3.0 | 29.95 | <- chosen |
| beta=5.0 | 30.06 |  |
| beta: LOSO (selection without the scene) | 37.02 | picks: beta=0.5x1, beta=3.0x22, beta=5.0x2 |
| fg="h0" | 30.36 |  |
| fg="t0.3" | 29.50 | <- chosen |
| fg="t0.5" | 29.95 |  |
| fg="t0.7" | 30.04 |  |
| fg: LOSO (selection without the scene) | 30.27 | picks: fg="t0.3"x19, fg="t0.7"x6 |
| smooth=null | 29.50 | <- chosen |
| smooth={"iters": 5} | 29.85 |  |
| smooth={"iters": 15} | 29.83 |  |
| smooth={"iters": 40} | 29.83 |  |
| smooth: LOSO (selection without the scene) | 29.50 | picks: smooth=nullx22, smooth={"iters": 40}x3 |
| method="col" | 29.50 | <- chosen |
| method="vox" | 30.55 |  |
| method: LOSO (selection without the scene) | 29.50 | picks: method="col"x25 |

Chosen path: `{"rescale": true, "beta": 3.0, "fg": "t0.3", "method": "col", "smooth": null}`. The path chosen on the 40-scene food dump differs (beta 5, tau 0.7, voxel kNN, 40 diffusion iterations): the plateau is flat beyond the rescale step (30-31 % for every choice), edge-aware smoothing changed nothing, i.e. the allocation is limited by the evidence, not by its spatial noise.

**Table 1: per-name volume APE, DEV single dump, 25 scenes.** "Owner-named" credits every kept baseline item with the name of the GT item it overlaps most: an oracle on item identity, an upper bound for H0 / G0. "Pipeline names" credit items by the name the pipeline itself gave (the C1 single-item prompt gives unnamed items, hence H0's 96.5 %). H2 / H3 never use GT for naming. mis-allocated = (1/2) sum_k |V_k - GT_k| / plate volume.

| arm | n names | per-name median APE % | per-name mean APE % | paired delta vs H0 (owner-named items) | paired delta vs G0 (pipeline names) | paired delta vs H0 (pipeline item names) | name bias (median signed %) | mis-allocated % of plate vol |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H0 (owner-named items) | 67 | 13.8 [10.2, 21.2] | 23.3 [15.1, 34.3] | ref | -5.0 [-15.2, 0.1] | -82.7 [-89.8, -20.1] | 5.5 [-6.0, 11.0] | 5.7 [5.0, 11.4] |
| H0 (pipeline item names) | 67 | 96.5 [32.5, 100.0] | 84.2 [61.6, 109.8] | 82.7 [20.1, 89.8] | 77.7 [15.0, 85.5] | ref | -6.2 [-32.5, 4.2] | 35.2 [17.2, 51.4] |
| G0 (owner-named) | 67 | 15.2 [8.7, 21.6] | 24.3 [15.3, 35.6] | 1.4 [-3.1, 4.3] | -3.6 [-16.7, 0.0] | -81.3 [-89.2, -19.7] | 6.5 [-1.2, 13.1] | 6.3 [5.6, 15.8] |
| G0 (pipeline names) | 67 | 18.8 [11.1, 30.7] | 35.4 [23.4, 48.7] | 5.0 [-0.1, 15.2] | ref | -77.7 [-85.5, -15.0] | 7.3 [-2.5, 15.3] | 9.0 [5.9, 18.3] |
| H2-hard (owner rule on H0 labels; emulation check) | 67 | 96.2 [32.3, 100.0] | 86.5 [63.6, 112.4] | 82.4 [20.8, 89.8] | 77.4 [15.1, 86.6] | -0.4 [-11.8, 7.5] | -5.4 [-29.7, 9.5] | 34.1 [15.9, 54.4] |
| H2-raw (beta 1, column, tau 0.5) | 67 | 60.1 [35.4, 77.9] | 66.9 [51.8, 82.8] | 46.3 [22.9, 63.5] | 41.3 [17.5, 58.9] | -36.4 [-43.7, 15.7] | 0.0 [-19.7, 13.2] | 28.3 [13.5, 39.9] |
| H2-vox (beta 1, voxel kNN) | 67 | 61.0 [36.0, 78.4] | 65.2 [50.4, 80.0] | 47.2 [23.6, 63.1] | 42.2 [18.0, 57.6] | -35.5 [-44.3, 14.7] | -0.6 [-18.4, 11.6] | 28.0 [16.4, 38.6] |
| H2-raw, H0 foreground | 67 | 60.2 [35.8, 76.3] | 65.6 [51.0, 80.3] | 46.4 [23.2, 63.3] | 41.4 [17.9, 59.0] | -36.3 [-43.8, 14.7] | -3.7 [-20.5, 14.1] | 28.1 [13.5, 39.9] |
| H2-sharp (tuned beta) | 67 | 85.3 [46.9, 96.8] | 81.7 [63.6, 100.9] | 71.6 [36.6, 81.3] | 66.6 [29.6, 76.6] | -11.2 [-23.6, 29.6] | -3.8 [-46.7, 11.0] | 38.9 [26.1, 50.1] |
| H2-smooth (iters 15, beta 1) | 67 | 60.1 [35.3, 78.1] | 66.9 [51.8, 82.8] | 46.4 [22.8, 63.5] | 41.3 [17.4, 58.9] | -36.4 [-43.6, 15.7] | 0.0 [-19.8, 13.3] | 28.3 [13.5, 39.9] |
| H2-best (chosen path) | 67 | 29.5 [20.1, 60.2] | 52.4 [36.0, 69.9] | 15.7 [6.8, 43.4] | 10.7 [0.4, 35.6] | -67.0 [-74.5, -9.2] | 11.9 [2.5, 18.4] | 17.3 [10.0, 25.8] |
| H2-best, H0 foreground | 67 | 30.4 [19.8, 58.5] | 49.1 [33.6, 65.6] | 16.6 [6.0, 41.2] | 11.6 [-0.6, 31.7] | -66.1 [-73.3, -11.0] | 6.0 [-5.4, 15.7] | 17.2 [10.0, 22.2] |
| H2-best + explain-away (POST-HOC) | 67 | 29.5 [19.0, 43.4] | 44.0 [30.7, 58.7] | 15.7 [6.6, 26.6] | 10.7 [-0.5, 19.2] | -67.0 [-74.6, -10.0] | 14.3 [4.1, 22.5] | 17.3 [10.0, 20.5] |
| H2-oracle: GT point labels as p (DIAGNOSTIC, uses GT) | 67 | 24.1 [16.3, 33.2] | 32.6 [22.9, 43.5] | 10.3 [4.0, 17.4] | 5.3 [-3.8, 12.3] | -72.5 [-81.9, -9.9] | 8.0 [-0.3, 17.2] | 12.7 [6.8, 18.8] |
| H2-oracle-hard: GT labels + owner rule on the H0 region (DIAGNOSTIC, uses GT) | 67 | 19.0 [13.2, 27.6] | 28.5 [20.0, 38.9] | 5.2 [0.9, 11.2] | 0.2 [-7.5, 5.4] | -77.5 [-85.9, -14.2] | 7.2 [-2.4, 13.0] | 10.7 [5.9, 15.7] |

Reading: (i) H2-hard (the adopted owner rule on the baseline labels inside the region emulation) lands on H0's pipeline-named result (paired difference -0.4, CI covers 0): the machinery is faithful. (ii) Soft allocation with the pre-declared default (H2-raw, beta 1) is far worse (60 %); the rescale + sharpening path gets 29.5 % [20.1, 60.2]: **worse than G0's own naming (18.8 %, paired +10.7 [0.4, 35.6]) and than H0 with oracle item identity (13.8 %, paired +15.7 [6.8, 43.4])**. (iii) The baseline foreground does not matter (H2-best with the H0 foreground 30.4 %). (iv) The floor of the approach: with **GT surface labels** as the heatmap, the same machinery gets 24.1 % (soft columns) and 19.0 % (hard owner rule), so about 5-10 points of the 29.5 % are the evidence and the rest is the region/owner machinery and the volume stage itself (the per-scan total error alone is 10-13 %, and its signed bias propagates: foods the stage over-carves are over-allocated whatever the labels). (v) The post-hoc explain-away variant lowers the mean (52.4 -> 44.0) but not the median (29.5).

Food-dump replicate (40 scenes, 104 units, `results/heat/food/h2.md`): H0 owner-named 14.7 %, H0 pipeline names 48.0 %, H2-best (its own path on this dump) 29.1 % [19.7, 48.4] (with the single-dump config 30.6 %, `h3.md`), GT-label oracle 20.8-21.0 %.

Strata (single dump, `results/heat/single/h2.md`): H2-best plates 24.4 % vs bowls 51.5 %; names touching another food 29.5 %, isolated 29.5 %; crowded 30.0 %, sparse 29.5 % (the baselines: owner-named plates 11.8 %, bowls 16.8 %). The bowl scenes are the weak point: dish evidence overlaps food there, and the same prompts fire on the wrong foods.

**Calibration** (H2-best, 67 units): the quartiles of the mean entropy of the points a food's volume comes from have median APE 16.5 / 29.5 / 57.0 / 48.5 %; Spearman(entropy, APE) = 0.185, Spearman(ambiguous volume share, APE) = 0.230. Entropy flags the worst foods but only weakly (n = 67; TEST H3: Spearman 0.106, lowest-entropy half 38.0 % vs highest 48.8 %).

## 4. H3: consensus optimisation on a supervoxel graph
The solver runs on min(400, candidate points / 60) patches per scene (200-300 in practice, about 0.3 s), the labels go to the real `run_meal` volume stage (`volseg_run --masks seg`). Lambda 0.5 (smoothing nearly off) was the best of the declared grid; larger lambda is worse (the point-level CRF finding again: smoothing the label field does not help).

**Table 2: DEV single dump, 25 scenes** (`results/heat/single/h3.md`; for H3 the "owner-named" row is not meaningful, it measures whether H3's regions line up with GT items, not whether the names are right):

| arm | n names | per-name median APE % | per-name mean APE % | paired delta vs H0 (owner-named items) | paired delta vs G0 (pipeline names) | paired delta vs H0 (pipeline item names) | name bias (median signed %) | mis-allocated % of plate vol |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H0 (owner-named items) | 67 | 13.8 [10.2, 21.2] | 23.3 [15.1, 34.3] | ref | -5.0 [-15.2, 0.1] | -82.7 [-89.8, -20.1] | 5.5 [-6.0, 11.0] | 5.7 [5.0, 11.4] |
| H0 (pipeline item names) | 67 | 96.5 [32.5, 100.0] | 84.2 [61.6, 109.8] | 82.7 [20.1, 89.8] | 77.7 [15.0, 85.5] | ref | -6.2 [-32.5, 4.2] | 35.2 [17.2, 51.4] |
| G0 (owner-named) | 67 | 15.2 [8.7, 21.6] | 24.3 [15.3, 35.6] | 1.4 [-3.1, 4.3] | -3.6 [-16.7, 0.0] | -81.3 [-89.2, -19.7] | 6.5 [-1.2, 13.1] | 6.3 [5.6, 15.8] |
| G0 (pipeline names) | 67 | 18.8 [11.1, 30.7] | 35.4 [23.4, 48.7] | 5.0 [-0.1, 15.2] | ref | -77.7 [-85.5, -15.0] | 7.3 [-2.5, 15.3] | 9.0 [5.9, 18.3] |
| H2-best (region allocation, soft) | 67 | 29.5 [20.1, 60.2] | 52.4 [36.0, 69.9] | 15.7 [6.8, 43.4] | 10.7 [0.4, 35.6] | -67.0 [-74.5, -9.2] | 11.9 [2.5, 18.4] | 17.3 [10.0, 25.8] |
| H3_l05 (owner-named items) | 67 | 57.2 [38.1, 81.0] | 87.8 [62.3, 120.5] | 43.4 [24.8, 65.7] | 38.4 [18.7, 60.2] | -39.3 [-46.0, 19.0] | -4.5 [-22.7, 13.5] | 33.0 [14.0, 43.3] |
| H3_l05 (pipeline item names = H3 names) | 67 | 24.1 [15.6, 46.5] | 45.6 [32.5, 59.2] | 10.3 [1.9, 30.8] | 5.3 [-6.4, 24.0] | -72.5 [-79.3, -10.8] | 1.4 [-6.0, 11.2] | 11.6 [7.6, 27.6] |
| H3_l05_nocount (owner-named items) | 67 | 59.8 [34.6, 84.0] | 90.1 [64.3, 123.3] | 46.0 [23.6, 69.9] | 41.0 [17.4, 65.7] | -36.7 [-45.7, 21.3] | -4.5 [-22.6, 14.7] | 35.4 [14.0, 44.6] |
| H3_l05_nocount (pipeline item names = H3 names) | 67 | 24.1 [16.5, 46.5] | 45.3 [32.2, 58.8] | 10.3 [2.5, 30.8] | 5.3 [-6.3, 24.0] | -72.4 [-79.3, -10.8] | 1.4 [-6.0, 11.0] | 11.6 [7.6, 27.6] |
| H3_l2 (owner-named items) | 67 | 62.0 [51.8, 84.0] | 92.3 [66.4, 124.3] | 48.2 [37.4, 68.8] | 43.2 [29.2, 63.9] | -34.5 [-42.9, 28.1] | 6.4 [-36.8, 13.0] | 33.0 [20.5, 43.8] |
| H3_l2 (pipeline item names = H3 names) | 67 | 32.4 [17.3, 73.2] | 55.3 [40.3, 71.4] | 18.6 [2.6, 54.5] | 13.6 [-4.8, 48.0] | -64.2 [-80.4, -0.5] | 0.4 [-8.0, 12.5] | 20.5 [7.6, 36.1] |

Per-item (volseg scorer, `results/heat/single/items_report.md`): strict per-item median APE H0 15.0 %, G0 15.3 %, **H3 55.7 %** (paired +40.7 vs H0): H3's regions are name-pure but do not respect item boundaries (count split by watershed on a heatmap that cannot separate the items), so an item-level volume is not usable. H3 with the count step is better than without (81.2 %) but far from the SAM instance lift.

Food-dump replicate (40 scenes; no G0 exists for this dump):

| arm | n names | per-name median APE % | per-name mean APE % | paired delta vs H0 (owner-named items) | paired delta vs H0 (pipeline item names) | name bias (median signed %) | mis-allocated % of plate vol |
| --- | --- | --- | --- | --- | --- | --- | --- |
| H0 (owner-named items) | 104 | 14.7 [12.0, 20.3] | 22.5 [16.2, 30.2] | ref | -33.3 [-84.6, -8.7] | 7.2 [1.3, 13.4] | 7.8 [5.7, 9.7] |
| H0 (pipeline item names) | 104 | 48.0 [22.1, 100.0] | 69.5 [52.7, 88.9] | 33.3 [8.7, 84.6] | ref | 3.6 [-7.6, 10.8] | 26.6 [13.4, 36.1] |
| H2-best (region allocation, soft) | 104 | 30.6 [23.9, 57.7] | 54.3 [41.7, 68.4] | 15.9 [9.8, 41.1] | -17.4 [-63.0, 6.7] | 15.5 [3.7, 23.3] | 18.3 [11.4, 26.0] |
| H3_l05 (owner-named items) | 104 | 68.3 [53.2, 81.8] | 93.1 [72.9, 116.7] | 53.6 [38.2, 66.2] | 20.3 [-27.9, 43.1] | 2.6 [-11.6, 17.9] | 35.6 [28.7, 43.9] |
| H3_l05 (pipeline item names = H3 names) | 104 | 25.8 [19.2, 54.3] | 52.1 [39.8, 65.7] | 11.1 [5.0, 36.8] | -22.2 [-69.0, 3.7] | 6.5 [-4.2, 11.6] | 14.8 [9.4, 30.0] |

**TEST, frozen configuration (H2 and H3 as frozen in `$P/heat/STATUS.md`, G0 frozen by the geom agent; 29 scenes, 84 names, `results/heat/test/h3.md`):**

| arm | n names | per-name median APE % | per-name mean APE % | paired delta vs H0 (owner-named items) | paired delta vs G0 (pipeline names) | paired delta vs H0 (pipeline item names) | name bias (median signed %) | mis-allocated % of plate vol |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H0 (owner-named items) | 84 | 12.9 [9.2, 17.6] | 19.4 [14.4, 25.3] | ref | -7.0 [-15.0, -0.8] | -76.0 [-89.1, -23.4] | 6.0 [1.0, 13.9] | 6.8 [5.2, 8.8] |
| H0 (pipeline item names) | 84 | 88.9 [37.6, 100.0] | 90.2 [68.3, 115.4] | 76.0 [23.4, 89.1] | 68.9 [17.9, 84.2] | ref | -4.4 [-12.7, 5.6] | 34.0 [24.3, 47.5] |
| G0 (owner-named) | 84 | 13.8 [9.7, 20.0] | 22.3 [16.0, 30.0] | 0.9 [-1.9, 4.5] | -6.1 [-14.3, -0.6] | -75.0 [-89.3, -23.0] | 9.1 [2.4, 15.3] | 6.9 [5.6, 11.1] |
| G0 (pipeline names) | 84 | 19.9 [13.0, 29.1] | 41.0 [27.5, 56.8] | 7.0 [0.8, 15.0] | ref | -68.9 [-84.2, -17.9] | 8.5 [2.7, 17.2] | 11.1 [6.9, 22.7] |
| H2-best (region allocation, soft) | 83 | 41.1 [26.1, 59.0] | 60.2 [45.9, 76.8] | 28.6 [12.5, 44.9] | 22.8 [4.1, 37.5] | -47.6 [-63.0, -2.5] | 13.2 [1.8, 23.8] | 19.8 [12.4, 30.4] |
| H3_l05 (owner-named items) | 84 | 64.1 [49.6, 89.8] | 90.8 [69.0, 117.0] | 51.2 [36.0, 77.0] | 44.2 [26.9, 68.6] | -24.8 [-42.1, 26.9] | 2.9 [-6.0, 22.3] | 31.9 [24.0, 45.2] |
| H3_l05 (pipeline item names = H3 names) | 84 | 40.2 [25.1, 76.6] | 71.8 [51.7, 95.2] | 27.3 [11.1, 65.6] | 20.3 [4.5, 58.5] | -48.7 [-59.8, -4.2] | 5.1 [-7.9, 11.8] | 27.1 [20.7, 34.6] |

H2 has 83 units on TEST: in one scene the t0.3 foreground has no usable region, its unit is missing for H2 only (paired deltas use the common units). Per-item on TEST (volseg scorer, `results/heat/test/items_report.md`): H0 11.3 %, G0 11.6 %, H3 75.8 %.

## 5. Verdict
**The heatmap idea, as specified here, does not beat the baseline.** On DEV (single dump) the best soft allocation (H2, 29.5 %) and the consensus labelling (H3, 24.1 %) are both worse than G0 with its own naming (18.8 %) and than H0 with oracle item identity (13.8 %); on TEST the frozen H2 / H3 are at 41.1 % / 40.2 % against 19.9 % (G0) and 12.9 % (H0 owner-named), with paired deltas vs G0 of +22.8 [4.1, 37.5] and +20.3 [4.5, 58.5]. They are clearly better than the baseline's *own* naming on the single-item dump (H0 pipeline names 96.5 % DEV / 88.9 % TEST), but that only says the C1 pipeline does not name its items; G0 already fixes that cheaper and better. The tuned DEV result did not transfer to TEST (29.5 -> 41.1, 24.1 -> 40.2): the DEV selection is in-sample on 67 units.

Why: (1) the name evidence is informative but not decisive (top-1 64-76 %, 46-50 % wrong at touching boundaries, prompts that never fire on a food (gyoza) or fire on every lookalike); (2) the volume stage, not the allocation, carries most of the per-name error (GT-label oracle 19-24 % vs 13.8 % for the baseline with oracle item identity: the baseline's instance carves are tuned together with the stage); (3) allocating *columns* or regularising labels cannot recover instance structure: SAM's instance masks (H0 / G0) carry that and the heatmap does not.

Where it helps: scenes with discriminative prompts on plates (plate APE 24 % DEV, about the same level as the baseline's own naming), and as an uncertainty signal (entropy; weak). Where it fails: bowls (51-55 %), lookalikes, names without SAM evidence, items of the same name (instance count), item-level volumes (55.7 % per-item).

What this implies for phase 2: the heatmap is more useful as a feature than as a replacement: keep the SAM instances (or G0), and use p(k | point) / entropy / rival probabilities as inputs of a learned per-food volume model (H6) or a learned naming of instances (H4/H5). The cross-name normalisation and the per-name rescale are the parts that carry information (AUC 0.78 -> 0.89, top-1 +11 points).

## 6. Unverified / limits
* Mask logits are not in the dumps: the evidence is mask membership x score, not a pixel-wise probability.
* DEV selection is in-sample and the median is a jumpy statistic on 67 units: the leave-one-scene-out row after the beta step is **37.0 %** (before the step 35.6 %), i.e. leave-one-scene-out does not support the beta gain (the in-sample 29.5 % is optimistic by up to ~7 pp); the later steps (fg, smoothing, method) are conditional on that choice and flat. TEST (41.1 % H2) agrees with the pessimistic reading.
* Only the single-food-item dump was frozen and run on TEST; the food-dump replicate exists on DEV only. G0 on the food dump was not run.
* The region emulation spreads the shell / hidden correction proportionally (4.0 % median instance-level deviation from the baseline's own item volumes); H3 volumes come from the real stage.
* The GT-label oracle arms use GT by construction (diagnostics, labelled in the tables); GT point labels are the nearest GT point within 5 mm, 77.6 % of the foreground points have one.
* 'Owner-named' scoring favours item-structured methods (identity of the item is credited from GT overlap); the columns with the method's own names are the honest end-to-end ones, and they are what the verdict uses.
* Entropy-error calibration has n = 67 / 83 / 104 units and is weak; no claim beyond "flags some bad foods".
* The sparse pilot strata and the plate / bowl split are small (26 / 41 names).

## 7. Files, commands, phase-2 handoff
Code (this branch): `pipeline/eval/heat_core.py` (evidence, posterior, allocation, diffusion, alpha-expansion, min-share repair), `heat_field.py` (per-scene field + region carves, cluster), `heat_volume.py` (H2 allocation), `heat_h3.py` (H3 solver / writer), `heat_diag.py`, `heat_score.py`, `heat_report.py` (tables), `heat_viz.py` (PNG); tests `pipeline/tests/test_heat_{core,volume,h3}.py` (`cd pipeline && python -m pytest tests/test_heat_core.py tests/test_heat_volume.py tests/test_heat_h3.py`, 18 tests on toy data); Slurm `scripts/bouchet/heat_{deploy.sh,run.sbatch,h3.sh,test.sh}`; reports `results/heat/{single,food,test}/`; figures `docs/figures/heatmap/`.

Rerun (from the repo root, ssh as in CLAUDE.md; `P`, `S` as there):
```
CODE=$(bash scripts/bouchet/heat_deploy.sh HEAD)                                   # deploys pipeline + scripts + data to $P/heat/code_<sha8>
# H1 field + region carves (single dump; the food dump: --dump $S/volseg/dump_food --list $P/volseg/lists/all.txt --lift-root $S/volseg/out/food_none/B/segbench --out $S/heat/field/food)
export CODE MOD=eval.heat_field SHARDED=1 ARGS="--dump $S/volseg/dump --list $P/volseg/lists/c1.txt --manifest $P/heat/manifest.json --lift-root $S/volseg/out/sam/B/segbench --out $S/heat/field/single --cache $S/heat/cloud --validate --gtlab"
sbatch --export=ALL --array=0-7 --job-name=heat_fs $CODE/scripts/bouchet/heat_run.sbatch
# H3 (solve + real volume stage)
SET=single VARIANT=H3_l05 KW='{"rescale":true,"beta":3.0,"lam":0.5,"min_share":0.15,"count":true}' bash $CODE/scripts/bouchet/heat_h3.sh
# TEST, frozen
bash $CODE/scripts/bouchet/heat_test.sh
# reports (local, numpy; data pulled with rsync into /tmp/heat as in the STATUS file)
cd pipeline && python -m eval.heat_report diag --field /tmp/heat/single --gtinfo /tmp/heat/volseg/gtinfo.json --out OUT
python -m eval.heat_report h2 --field /tmp/heat/single --runs /tmp/heat/volseg/out --list /tmp/heat/volseg/c1.txt --h0 sam --g0 seg_G0 --gtinfo /tmp/heat/volseg/gtinfo.json --out OUT
python -m eval.heat_report h3 --field /tmp/heat/single --runs /tmp/heat/volseg/out --heat-runs /tmp/heat/out/single --list /tmp/heat/volseg/c1.txt --h0 sam --g0 seg_G0 --h3 H3_l05,H3_l05_nocount,H3_l2 --h2cfg '{"beta":3.0,"rescale":true,"fg":"t0.3","method":"col"}' --gtinfo /tmp/heat/volseg/gtinfo.json --out OUT
python3 -m eval.heat_viz --field /tmp/heat/single --scenes s902016 --out PNG_DIR
```
Cluster outputs (`S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36`, scratch is purged after 30 days: copy what phase 2 needs): `$S/heat/field/single/<scene>.{heat,vol,gtlab}.npz` + `.heat.json` (25 DEV scenes, single dump), `$S/heat/field/food/` (40 DEV scenes, food dump), `$S/heat/test/field/` (29 TEST scenes; **do not train on TEST**), `$S/heat/cloud/` (cached fused clouds + refined poses, `pts, normals, rgb, T`), `$S/heat/segs/{single,food}/<variant>/` (H3 `seg.npz/json`), `$S/heat/out/{single,food}/<variant>/B/segbench/` (H3 `run_meal` JSONs), `$S/heat/test/out/{sam,seg_G0,H3_l05}/` (TEST baseline, G0, H3), status log `$P/heat/STATUS.md`, merged manifest `$P/heat/manifest.json`, TEST list `$P/heat/lists/test_single.txt`, TEST gtinfo `$P/heat/test_gtinfo.json`.

`<scene>.heat.npz` content (all arrays are for the ROI = points within 18 cm of the food centre, -1 cm..15 cm above the table plane; `roi_idx` maps back to the full cloud of `full_n` points): `xyz`, `local` (dish-centred gravity-aligned xyz: plane coordinates minus the food centre, z = height above the table plane), `h_dish` (height above the carve's support = fitted dish surface / raised plane, the frame of the column volumes), `h_plane`, `uv` (plane coordinates), `plane` (normal, d), `plane_u/v`, `centre_uv`, `normals`, `rgb`, `nviews`, `wsum`, `ev` (float16, n x Q per-prompt evidence a_q) + `prompts`, `names` / `counts` (oracle, from the manifest), `p` (n x (K+1), the default beta-1 posterior, last column = background; any other posterior is recomputed from `ev` with `heat_volume.posterior_cfg`) and `entropy`, `h0_label` + `h0_names` (the baseline's hard labels: the hard-mask channel for the H6 ablation), `col_id` / `col_vol_ml` / `col_uv0` / `col_vox` / `col_shape` (per-point 2 mm column index and the corrected carve volume of every column of the whole food region, tau 0.5; in plane-closing scenes the table is empty and `vol.npz` holds per-triangle volumes). `<scene>.vol.npz` holds the region carves for the foreground variants `h0, t0.3, t0.5, t0.7` (`<key>__ij, h, uv0, vox, shape, corr_ml, carved_ml, n_vox, h_rel, fg_roi, mode`, plane mode: `tri_uvh, tri_ml, tri_vlab`). `<scene>.gtlab.npz` (GT label per ROI point, names, volumes) is **GT: training label / diagnostics only**, kept apart from the GT-free `heat.npz`. Per-name GT volumes and strata: `$P/volseg/gtinfo.json` (DEV), `$P/heat/test_gtinfo.json` (TEST).

---
# PHASE 2 (2026-12-02/03, Desktop session)
Phase 1 (above) said: SAM instances give the volume (H0 with oracle item identity: 13.8 % DEV / 12.9 % TEST per-name APE), what is broken is which NAME an instance gets (the baseline's own item names: 96.5 % / 88.9 %), and the heatmap IS informative for naming (per-point top-1 64-80 %, per-name AUC 0.78 -> 0.89). Part A uses the heatmap only to name the kept instances; Part B is H6.

## Part A pre-declaration (written before any A-arm number was scored)
Disclosure: while testing the scorer the COMPARATOR arms (own names, oracle identity, geometric Hungarian renaming) were printed once on the 25 DEV single-dump scenes (own names: name accuracy 63.3 %, per-name median APE 96.5 %; oracle identity 98.7 % / 13.8 %; Hungarian renaming alone 73.4 % / 17.1 %). No A1-A3 number had been computed.

**What stays fixed.** Instances and volumes are the baseline's (H0 = `volseg_run --masks sam` on the "single food item" dump, `$S/volseg/out/sam/B/segbench` DEV, `$S/heat/test/out/sam` TEST) or G0's (A3); volume = `volume_pipeline_ml` (raw, before the learned correction, as everywhere in this document). Only the name of each kept instance is decided. GT-derived inputs of the assignment: oracle names and per-name counts (heat.npz `names`, `counts`) only.

**A1 (heatmap evidence, count-constrained).** Per kept instance i and name k: S[i, k] = weighted aggregate over the instance's fused points (those with baseline label i inside the heat ROI) of the H1 posterior renormalised over the names (`heat_core.food_names`; eps 0.02, c_t 0.3, per-name rescale ON with the 95th percentile taken over the baseline-foreground points, beta in {1, 3}); aggregator `logp` = mean of log(q + 1e-3) or `p` = mean of q; point weight = min(views, 8)/8 x (1 - exp(-d / d0)) with d = distance to the nearest point of another kept instance (d0 in {off, 6 mm, 12 mm}: contaminated borders count less). Assignment = Hungarian on name slots (name k x its count); every required slot has a bonus M = 1000 so it is filled whenever instances suffice (n_inst >= n_slots: exactly the slots are filled by the best-fitting instances); every remaining instance (extra) joins its best-scoring name (same-name fragment) unless its weighted mean background probability exceeds tau_bg in {off, 0.5, 0.7}, then it is marked non-food (its volume leaves the totals); with n_inst < n_slots, each instance takes its best free slot, and one instance may carry two names (volume split in the ratio of the two shares) only when a name is left unfilled and the instance's per-point argmax shares of its own name and of the unfilled name are both >= f_bi in {off, 0.35} (bimodal evidence; these cases are listed). Grid = 2 x 2 x 3 x 3 x 2 = 72 configurations, nothing else is tried.

**A2 (A1 + priors that need no GT).** Added to S before the assignment, all weights tuned on DEV: (i) weak log-normal on the item MASS: -lam_v x 0.5 ((ln m_ik - ln u_k)/0.9)^2 where m_ik = the pipeline's own envelope-volume x density rule for name k (`foodscan.density_table.estimate_mass`) and u_k = typical mass of ONE item of name k from USDA FoodData Central SR Legacy household-portion rows (`food_portion.csv`; table in `eval.heat_name.UNIT_G`, sources in comments; not from the MetaFood3D sheets, written before any A number); (ii) relative size ordering: + lam_o z(ln v_i) z(ln u_k) (z-scores over the scene's instances / names); (iii) colour consistency: - lam_c |Lab_i - mu_k| / 20 where Lab_i is the instance's weighted mean colour and mu_k the heatmap's own colour model of name k (mean Lab of baseline-foreground points weighted by q_k^2); (iv) same-name coherence: after the Hungarian step, pairwise swaps that raise score - lam_s x sum over names with >= 2 holders of n_k (var(ln v)/0.25 + mean var(Lab)/100). Grid on top of the frozen A1 configuration: lam_v {0, .25, .5, 1} x lam_o {0, .25, .5} x lam_c {0, .25, .5} x lam_s {0, .5, 1} = 108.

**A3.** The frozen A1 configuration applied to the instances of G0 (frozen geometric refinement: split / merge to the total count, boundary refinement; `seg_G0` runs) instead of H0's.

**Comparators.** H0 own names; H0 oracle identity (GT ceiling, uses GT); G0 own names; geometric count-stage Hungarian renaming alone (`geom_count.assign_names`: Hungarian on the lift's 2D name-vote shares x name slots, leftovers keep their own names) applied to H0's instances; for A3 also G0 with its own names.

**Selection.** DEV single dump, 25 scenes / 67 (scene, name) units, tuned in two stages (A1 grid, then the A2 grid on top of the frozen A1); criterion = lowest pooled MEAN per-name APE capped at 100 % (smoother than the median the table reports), ties = higher name accuracy; every tuned configuration is reported next to its leave-one-scene-out (LOSO) estimate. The 40-scene food dump (same scenes plus 15, `food_none` instances) is a replicate that is NOT used for selection. Frozen configurations are written to `$P/heat/STATUS.md` before TEST; TEST (29 scenes, 84 units) is run once per arm.

**Metrics.** (1) name-to-instance accuracy = fraction of scored GT items whose strict-matched kept item carries the GT item's name (missed GT item = wrong); (2) per-name volume APE (primary, median, scene-clustered bootstrap, 2000 draws; GT name volume = sum of scored GT items of the name; the assigned volume of a name = sum of the raw volumes of the instances carrying it, non-oracle names / non-food are unassigned); (3) per-item strict APE with the name condition (an item with the wrong name counts 100 %; the unconditional per-item volume is unchanged by naming: H0 15.0 % DEV / 11.3 % TEST); (4) per-scan total volume; strata = scene stratum (lookalike / duplicates / mixed / sparse+pilot), plate vs bowl; (5) downstream kcal: instance kcal = kcal per gram of the assigned name (`foodscan.nutrition.local_per100g`, the pipeline's offline table; a name without a row takes `generic_per100g`, the pipeline's flagged median fallback, NOT the end-to-end vLLM fallback) x mass of the instance under the assigned name (`estimate_mass` on the instance's raw envelope volume, kind inferred from the name; reproduces the pipeline's own item mass to 2e-16), scored against `truth.json` per name, per GT item (strict match) and per scan, all arms under the same lookup so only the names differ. Adoption rule (pre-declared): an A arm is recommended over the geometric Hungarian renaming only if, on TEST, its paired per-name APE delta vs that comparator has an upper CI bound below 0 or its name accuracy is higher with a paired CI above 0.

## Part A results (2026-12-03; `results/heat/names/{dev,test}.md`, code `pipeline/eval/heat_name.py`, `heat_name_report.py`, tests `pipeline/tests/test_heat_name.py`)
Scene-clustered bootstrap (2000 draws, 95 % CI). DEV = 25 single-dump scenes (79 scored items, 67 (scene, name) units); TEST = 29 scenes (101 items, 84 units), frozen configuration run once (frozen on DEV and logged in `$P/heat/STATUS.md` before TEST). Volumes and instances are the baseline's (H0) or G0's, raw volume; only the names change. Name accuracy = fraction of scored GT items whose strict-matched kept item carries the right name.

| arm | DEV name acc % | DEV per-name APE % (median) | DEV per-name kcal APE % | TEST name acc % | TEST per-name APE % (median) | TEST per-name kcal APE % |
|---|---|---|---|---|---|---|
| H0 own names | 63.3 [53.0, 73.5] | 96.5 [32.5, 100.0] | 83.0 [35.6, 100.0] | 60.4 [51.5, 68.9] | 88.9 [37.6, 100.0] | 74.5 [38.9, 100.0] |
| G0 own names | 75.9 [62.0, 88.8] | 18.8 [11.1, 30.7] | 30.3 [22.7, 46.0] | 73.3 [60.6, 86.4] | 19.9 [13.0, 29.1] | 32.3 [27.9, 40.3] |
| H0 geometric Hungarian renaming alone | 73.4 [60.0, 85.7] | 17.1 [11.0, 30.6] | 34.0 [25.8, 46.6] | 71.3 [59.3, 83.8] | 19.5 [14.4, 35.1] | 35.7 [31.3, 42.6] |
| **A1** heatmap evidence + count-constrained assignment (frozen) | **93.7 [86.1, 100.0]** | **14.5 [10.2, 22.9]** | 29.1 [21.3, 36.5] | **89.1 [78.8, 97.2]** | **13.9 [10.2, 18.3]** | 32.5 [25.8, 36.3] |
| A2 A1 + priors (frozen) | 86.1 [73.8, 95.7] | 13.8 [10.2, 22.3] | 29.1 [22.6, 35.6] | 87.1 [75.5, 96.0] | 15.1 [11.3, 25.3] | 32.9 [23.1, 38.0] |
| A3 A1 on G0 instances (frozen) | 93.7 [86.6, 100.0] | 15.3 [8.7, 22.9] | 26.9 [20.7, 33.5] | 90.1 [80.2, 97.8] | 14.1 [10.6, 22.0] | 30.5 [25.3, 36.2] |
| H0 oracle identity (CEILING, uses GT) | 98.7 [96.1, 100.0] | 13.8 [10.2, 21.2] | 24.2 [20.1, 30.3] | 100.0 | 12.9 [9.2, 17.6] | 31.1 [21.9, 34.7] |
| (LOSO) A1 / A2 on DEV | 91.1 [83.3, 98.6] / 84.8 [75.3, 93.7] | 14.6 / 16.6 | 29.9 / 34.0 | | | |

Paired per-name APE deltas on TEST: A1 vs own names -74.9 [-87.7, -22.3]; **A1 vs the geometric Hungarian renaming -5.5 [-18.3, -1.0]**, name accuracy +17.8 pp [4.2, 30.3]; A2 vs Hungarian -4.4 [-17.4, 0.4] (accuracy +15.8 [1.1, 29.4]). DEV: A1 vs Hungarian -2.6 [-12.3, 0.2]. The mean per-name APE (capped at 100, `results/heat/names/*.md`) is 25.8 (A1) vs 33.0 (Hungarian) vs 23.0 (ceiling) on DEV and 23.4 / 35.5 / 19.1 on TEST.

Reading. (1) **The heatmap names the SAM instances almost as well as the oracle**: name-to-instance accuracy 63 % -> 94 % DEV and 60 % -> 89 % TEST (ceiling 98.7 / 100), per-name volume APE 96.5 -> 14.5 % DEV and 88.9 -> 13.9 % TEST, within 0.7-1.0 points of the oracle-identity ceiling (13.8 / 12.9). The TEST result is a clean confirmation of the frozen DEV configuration (accuracy 89 vs 94, APE 13.9 vs 14.5). (2) The earlier phase-1 verdict is therefore reversed in the way phase 1 predicted: a heatmap used to NAME instances is worth a lot (and beats every heatmap volume arm: H2 29.5 / 41.1, H3 24.1 / 40.2), whereas used to replace instances it hurt. (3) The count-constrained Hungarian is what does the work together with the soft evidence: the geometric count stage already renames by a Hungarian on hard 2D name votes (73 % / 71 %); A1 replaces the votes by the soft, cross-name-normalised, per-name-rescaled posterior over ALL mask scores and gets +18-20 points of accuracy, a paired per-name gain of -5.5 [-18.3, -1.0] on TEST (the pre-declared adoption rule is met: upper CI < 0, accuracy gain CI > 0). On DEV the gain over the Hungarian is not significant by itself (-2.6 [-12.3, 0.2]); accuracy gain +20 points. (4) A3 (A1 on G0's instances) is the same accuracy (94 / 90 %) and not better on volume (15.3 / 14.1 vs 14.5 / 13.9): G0's split / merge does not add anything once names are right (consistent with phase 1: G0 volume is H0's volume). (5) **The A2 priors do not help**: in-sample the tuned A2 is 13.8 / 15.1 (APE) at accuracy 86 / 87 %, below A1's accuracy on both splits; the A2 grid median is far above A1 (34.9 vs 25.8 capped mean) because strong priors override the evidence (mass prior, colour consistency) and the log-normal unit-mass table is too weak a model of MetaFood3D item sizes; LOSO of the two-stage procedure is worse than A1 (84.8 % accuracy, 16.6 % APE). The selection rule picked a minimal A2 (lam_o 0.25, lam_c 0.5, no mass prior, no coherence); the TEST gives no evidence for it. Not recommended. (6) The A1 grid was flat: among the 72 configurations the aggregator `p` with beta 3 won; d0 (border weighting), the non-food threshold and the bimodal split never changed a decision on DEV (no non-food instance was marked and no bimodal two-name instance occurred, DEV or TEST); configurations differ by <= 1 point of capped mean APE (spread 25.8-26.9). LOSO picks the frozen configuration for 24 of 25 scenes.
Where A1 fails (all 5 DEV and 11 TEST misnamed items, mixed / duplicates / lookalike scenes): swaps between **gyoza and chicken nugget** (the gyoza prompt rarely fires: 7 of the 16 misnamed items belong to such swaps), crab cake <-> chicken nugget in duplicate scenes, the lookalike scene s902034 (quickbread / tofu / cookies rotated), one chicken-wings item named cookies; a swap changes both names' volumes by the volume ratio of the two items, which is why the per-name APE of the affected scenes jumps; the median is robust to it, the mean (23.4 vs ceiling 19.1 on TEST) shows it. Strata (name accuracy, TEST): sparse+pilot 100 %, mixed 85.7, lookalike 87.5, duplicates 78.9; plate 91.2, bowl 86.4 (DEV: duplicates 100 %, mixed 82.8).
Calorie effect (same table lookup and the same pipeline mass rule for every arm, only the names differ; names without a table row take the pipeline's generic fallback, not the end-to-end vLLM fallback; per-GT-item and per-scan kcal in `results/heat/names/*.md`): per-name kcal APE 83.0 -> 29.1 % DEV and 74.5 -> 32.5 % TEST (ceiling 24.2 / 31.1; Hungarian alone 34.0 / 35.7); the remaining kcal error is density, kcal-per-gram and volume, not naming. Per-scan total kcal changes little (DEV 37.8 -> 15.4, TEST 19.2 -> 20.4 with the ceiling at 14.2 / 16.1): totals are insensitive to a swap between two foods of similar kcal per mL and the own-names arm drops its unassigned items from the sum, so do not read the per-scan kcal column as a naming metric.

**Recommendation: adopt A1** (count-constrained assignment of the oracle names to the kept SAM instances by the aggregated cross-name-normalised heatmap evidence) as the naming step on top of the SAM instance lift, in place of both the pipeline's item names and the hard-vote Hungarian renaming. It needs the oracle names and per-name counts (the setting of this task) and the 24-view SAM 3 dump with name prompts (already produced by the baseline; the heat field is CPU-only, about 4-6 minutes per scene on this code, not optimised). Not adopted: A2, the heatmap volume arms H2 / H3. Caveats: synthetic MetaFood3D scenes; the DEV selection is in-sample over 67 units (LOSO 91 % accuracy); the TEST gyoza / chicken-nugget swaps show the prompt failure mode, which a count-constrained assignment cannot fix when two lookalike names both have weak evidence; per-scene totals of volume do not change (naming does not touch the carve).

Deviations from the Part A pre-declaration: (a) the extras-vs-slot rule got a tie-breaking term (an instance whose background probability exceeds tau_bg is the first candidate for an extra), added before any A number was scored on TEST and without effect on the frozen configuration (tau_bg is off); (b) the A2 selection (capped mean APE) picked a configuration with LOWER accuracy than A1 because the APE criterion is dominated by a few units; reported as selected; (c) kcal fallback as described above (no vLLM). The comparator numbers shown in the disclosure were printed before the A arms existed.
Rerun: `cd pipeline && python -m eval.heat_name_report dev --root /tmp/heat --out ../results/heat/names` then `... test ...` (data layout as section 7; the TEST lift npz for H0 / G0 `$S/heat/test/out/{sam,seg_G0}/B/segbench` were rsynced next to the JSONs).

## Part B pre-declaration: H6 as instantiated here (written before any H6 number was computed)
Code: `pipeline/eval/heat_h6_data.py` (samples), `heat_h6_fit.py` (models; cluster, sklearn / torch), `heat_h6_report.py` (scoring, numpy). The heatmap is the FROZEN phase-1 H2 posterior (per-name rescale, beta 3, c_t 0.3, eps 0.02, foreground t0.3); names of the instance variant = the FROZEN Part-A A1 assignment (no GT); hyperparameters are fixed in the code (no tuning on DEV; gradient boosting: 120 trees, depth 2, learning rate 0.05, subsample 0.8, huber; neural models: 120 epochs Adam 3e-3, 3 seeds averaged in log space; a model family is not picked on TEST).
* **H6-I (instance level, the phase-1 recommendation).** One row per kept baseline instance (H0). Features (29, GT-free, `INST_FEATS`): the frozen pipeline volume / envelope / footprint / height / point count, the instance's share of the scene and of its name, the H2 soft volume of its name over the pipeline sum of the name, counts, region total, plane-closing / bowl flags, the instance's own heatmap statistics (mean p(k), mean rival max, mean background, mean entropy, argmax share, A1 margin), neighbouring-point statistics (mean p(k) and background on food points within 12 mm outside the instance, share of neighbours belonging to other instances, contact fractions at 6 / 12 mm), mean height above the dish. Target ln(GT volume of the GT item(s) the instance owns / frozen pipeline volume) (instances that own no GT item are not trained on, but are corrected at inference); corrected volume = pipeline x exp(prediction). Comparators on the SAME instances: zero correction (= the frozen pipeline volume, H0 / A1 volumes), a bias-only constant (training median), the quantile head's 10-90 % interval. Metrics: per-item strict APE (honest_metric rows, the instance matched to each scored GT item) and per-name APE with the A1 names.
* **H6-F (per-food, no instances).** One row per (scene, oracle name); the bar = gradient boosting on heatmap-weighted statistics (`NAME_FEATS`: H2 soft volume, soft footprint / height moments (mean, std, p90), rival contact, entropy, background overlap, pipeline volumes of the name, geometry and name prior); target ln(GT volume of the name / measured region total), V = total x exp(pred); quantile heads for an 80 % interval; sum-to-total consistency step (the names' volumes rescaled to rho x the measured total, rho = training median of GT total / measured total) reported with and without. Ablations: `hard` (the baseline's hard-label statistics instead of the heatmap), `norb` (no rival / background / entropy statistics), `geom` (geometry + name prior only).
* **H6-P (point branch) and H6-H (height-map CNN).** Whole-plate cloud (<= 1536 points of the heat ROI, 1024 food points), channels xyz / height above dish / normals / colour / views / entropy / p(k | pt) / rival max / background (full), per-point output a_i in (0, 2), V_k = sum of the per-point physical weights (the carved region volume spread over the food points) x a_i, Gaussian head; a 32 x 32 top-down map with the same channels for the CNN. Same ablations as H6-F. Scale caveat: with a few hundred (scene, name) rows these are PILOTS.
* **Validation, DEV pilot.** The 65 scene-dump pairs (25 single dump + 40 food dump) are 40 distinct scenes; groups = scene name, so both dumps of a scene are always held out together. Leave-scene-out (all models), leave-category-out (gradient boosting: train on the scenes that do not contain the category), 8-fold grouped cross-validation for the neural models. Everything is in-sample-free for the model but DEV-selected in its design (Part A's A1 names, H2 configuration): reported as a small pilot.
* **Bar.** The UNCORRECTED geometric volume with oracle identity (per-name median APE 13.8 % DEV / 12.9 % TEST) and, for naming-inclusive arms, Part A's A1 (14.5 / 13.9). A learned correction is worth reporting only if its paired per-name delta vs A1's own volumes has an upper CI bound below 0.
* **Nightgen.** Train on nightgen train (category-disjoint), select the model family on val, report on held-out; the selected, frozen model is run ONCE on the 29 TEST scenes. The chain (`heat_ng_dump.sbatch`, `heat_ng_cpu.sh`) is resumable; scenes accepted later are added by rerunning it.

## Part A on fresh data: nightgen val and held-out (snapshot of 2026-12-03, `results/heat/names/ng_snapshot1.md`)
The frozen A1 / A2 (no refit) on the nightgen scenes that had a SAM 3 dump + baseline lift + heat field at that time: val s92xxxx (60 scenes, 181 items, 156 units) and held-out s93xxxx (59 scenes, 157 items, 135 units); same baseline chain (H0 = `volseg_run --masks sam` on the "single food item" dump), never used for any selection. Name accuracy (own names / Hungarian renaming / **A1** / ceiling): val 72.4 / 78.5 / **100.0** [100, 100] / 100; held-out 41.4 / 66.2 / **87.3** [80.0, 93.6] / 100. Per-name median APE: val 17.7 / 14.6 / **11.8** / 11.8; held-out 100.0 / 27.1 / **24.2** [20.5, 27.5] / 20.7 (A1 vs Hungarian paired -2.8 [-5.2, -0.8] val, -2.9 [-10.9, 1.9] held-out; accuracy +21.5 pp [13.4, 29.7] val). A2 is again no better (val 96.1 % accuracy, held-out 83.4 %). The held-out set (chicken family, gyoza, peach, pork chop, quickbread, avocado) is the hard one: the oracle-identity ceiling itself is 20.7 % there because the frozen pipeline volume is biased on those foods (median ln(GT / pipeline) -0.18, i.e. +20 % over-estimate, against -0.04 on val and -0.05 on DEV). So Part A's verdict holds on 119 fresh scenes, with the same failure mode (lookalike / weakly prompted names).

## Part B results (H6; `results/heat/h6/`, code `pipeline/eval/heat_h6_{data,fit,report}.py`)
Scoring as pre-declared: per-name APE of the sum of an arm's volumes per oracle name against the scored GT items (A1 names for the instance model), per-item strict APE (the instance matched to each scored GT item), scene-clustered bootstrap, paired delta of medians against **A1 + the frozen pipeline volumes of the same instances** ("bar"). N = units.

**DEV pilot (40 distinct scenes, 65 scene-dump pairs; `results/heat/h6/dev.md`), single dump, leave-scene-out (67 names / 79 items):**

| arm | per-name APE median % [CI] | paired delta vs bar | per-item strict % |
|---|---|---|---|
| bar: A1 + frozen pipeline volume | 14.5 [10.2, 22.9] | ref | 15.0 [11.0, 22.9] |
| oracle identity + frozen volume (ceiling) | 13.8 [10.2, 21.2] | -0.7 [-4.5, 0.0] | |
| H2 soft allocation (phase 1) | 29.5 [20.1, 60.2] | +15.0 [6.5, 41.8] | |
| H6-I corrected (instance GBM) | 15.0 [10.7, 21.7] | +0.5 [-6.8, 5.8] | **13.3 [10.0, 17.5]** (paired -1.8 [-8.5, 2.0]) |
| bias-only (training median) | 12.4 [8.8, 20.8] | -2.1 [-5.1, 2.1] | 14.5 |
| H6-F full (per-food GBM) | 17.9 [12.6, 33.4] | +3.4 [-2.0, 14.5] | |
| H6-F full + sum-to-total | 23.5 [11.9, 41.3] | +9.0 [0.0, 18.7] | |
| H6-F, hard-mask statistics | 30.4 [22.7, 43.7] | +15.9 [6.3, 27.6] | |
| H6-F, no rival / bg / entropy | 18.8 [11.2, 29.0] | +4.3 [-2.6, 10.9] | |
| H6-F, geometry + name only | 32.5 [25.1, 40.7] | +18.0 [9.0, 25.3] | |
| H6-P (point branch, 8-fold CV) full / norb / hard / geom | 24.9 / 25.3 / 33.5 / 40.1 | +10.4 [4.3, 19.9] (full) | |
| H6-H (height-map CNN, 8-fold CV) | 32.3 [15.5, 40.5] | +17.8 [1.3, 25.0] | |

Food dump replicate (104 units): bar 14.9, H6-I 15.0, bias-only 14.0, H6-F full 16.9 (hard 28.8, geom 29.3, norb 17.7), per-item strict 15.6 -> 13.5 (-2.0 [-6.9, 1.2]). Leave-food-category-out (single): H6-I 13.3 [11.9, 21.3] (-1.2 [-6.9, 5.3]), H6-F full 23.1 (+8.6 [0.0, 15.0]), hard 37.9, geometry 40.3. Interval calibration: the nominal 80 % intervals cover 58-70 % (H6-I instances 64-67 %, per-food 60-65 %); the neural Gaussian heads are overconfident (15-31 % on nightgen).

**Nightgen chain (resumable) and the nightgen-trained model.** Chain: `scripts/bouchet/heat_ng_round.sh` (deploy; list the accepted scenes without a dump, order val, held-out, train; ONE GPU dump job `heat_ng_dump.sbatch`, stock SAM 3, "single food item" dump of the adopted baseline, `--nice=500`, `gpu_rtx6000,gpu_h100`; then the CPU chain `heat_ng_cpu.sh`: baseline lift = H0, heat field, gtinfo, H6 sample pickles per split). Five rounds were run (dump jobs 35532418, 35534223, 35536615, 35539866, 35543820; every GPU job started within minutes, no queue block); at the last round 168 scenes were complete (val 65, held-out 64, **train 39**: the generator's queue is val / held-out first, so train scenes arrive at roughly 20-40 per hour; the nightgen chain was still generating, `$P/nightgen/STATUS.md`). Rerun any time: `bash scripts/bouchet/heat_ng_round.sh` (skips finished scenes), then `heat_h6_fit xfer --train ngtrain=$S/heat/ng/h6/train.pkl --eval ngval=... ngheld=... --nn` and `heat_h6_report xfer`. Outputs `$S/heat/ng/{dump,out,field,h6,gtinfo.json}`. So the nightgen training set used here is small (39 scenes, 134 instances / 107 names; category-disjoint from val and held-out by construction): treat it as a second pilot, not as the "large" set.

| model -> data (nightgen, `results/heat/h6/xfer_*.md`) | val (65 scenes) per-name % / per-item % | held-out (64 scenes) per-name % / per-item % |
|---|---|---|
| bar: A1 + frozen pipeline | 11.7 / 12.5 | 23.8 / 20.8 |
| oracle identity + frozen volume | 11.7 | 20.4 |
| H6-I trained on nightgen train (39 scenes) | 14.6 (+2.8 [-0.1, 6.1]) / 14.5 (+2.0 [-0.8, 5.9]) | **13.0 (-10.8 [-14.8, -6.8]) / 12.9 (-7.9 [-13.1, -5.4])** |
| bias-only | 12.4 / 12.4 | 16.2 / 16.3 |
| H6-F full / norb / hard / geom (nightgen train) | 18.0 / 18.5 / 34.3 / 37.2 | 19.8 / 20.4 / 59.4 / 57.3 |
| H6-P full, H6-H (nightgen train) | 28.2, 34.4 | 29.3, 29.2 |
| H6-I trained on the DEV pilot (65 pairs; NOT category-disjoint from nightgen) | **9.0 (-2.8 [-4.6, -0.6]) / 8.2 (-4.3 [-6.1, -2.6])** | **12.9 (-11.1 [-14.6, -6.3]) / 11.1 (-9.8 [-14.9, -6.9])** |
| H6-F full, DEV-trained | 17.3 | 20.2 |

Reading. (1) **The bar is not robustly beaten.** The learned instance correction is neutral on DEV (leave-scene-out +0.5 [-6.8, 5.8] per name; per-item -1.8 [-8.5, 2.0], not significant), worse than doing nothing on nightgen val when trained on 39 nightgen scenes (+2.8 [-0.1, 6.1]) and clearly better on the held-out set (-10.8 [-14.8, -6.8] per name, -7.9 [-13.1, -5.4] per item); the DEV-trained model is better on both nightgen splits (val -2.8 [-4.6, -0.6], held-out -11.1) but DEV shares food categories with nightgen val and held-out, so that is a cross-generator transfer, not a category-disjoint test. The pre-declared rule (upper CI below 0 vs A1's own volumes) is met only on held-out and, for the DEV-trained model, val. (2) The held-out gain is the signature of a systematic, shape-dependent over-estimate of the frozen pipeline on thin chicken-family pieces (median ln(GT / pipeline) -0.18 vs -0.04 / -0.05 elsewhere): even the bias-only constant already removes part of it (23.8 -> 16.2), and the held-out set is 5 chicken-family categories out of 9, so it is a coarse check. Consistent with the earlier per-item-corrector study, a learned correction mostly re-estimates what the existing correction would; it is a bias repair, not new information. (3) **The heatmap statistics ARE what the per-food estimator needs** (that part of the H6 idea is confirmed): per-name APE with the heatmap statistics 17.9 % (DEV) / 18.0 (val) / 19.8 (held-out) against 30.4 / 34.3 / 59.4 with hard-mask statistics and 32.5 / 37.2 / 57.3 with geometry and the name prior only; the rival / background / entropy channels add only 1-2 points (norb 18.8 / 18.5 / 20.4). But the best H6-F is still 3-6 points worse than keeping SAM instances and naming them with A1, on every split except the chicken-heavy held-out (where the pipeline is biased); and sum-to-total consistency hurts on DEV (17.9 -> 23.5) and does nothing consistent on nightgen. (4) The neural models are pilots and behave like it (24.9-36 %, overconfident intervals); more data would be needed before they could compete with gradient boosting on 15 statistics. (5) Phase-1 prediction confirmed: use heatmap evidence to name instances (A1), not to allocate volume; the volume of an instance is better left to the geometric stage, with at most a bias-style correction learned on a larger, matched set.

**H6 on the 29 TEST scenes (once, frozen).** Two sets of models were frozen and submitted before TEST was touched (`$P/heat/STATUS.md`): trained on nightgen train (39 scenes, `train_r5_39scenes.pkl`) and trained on the DEV pilot, hyperparameters as in the code at commit 4806a5d2; jobs 35545603 (nightgen-trained) and 35545604 (DEV-trained), outputs `$S/heat/h6/preds_test_{ngtrain,dev}.json`. **RESULT STATUS: NOT RETRIEVED.** The jobs were submitted at the end of the session; the ssh control master then became unavailable (`Permission denied (keyboard-interactive)`, tested three times over ~30 minutes, not looped), so `preds_test_*.json` could not be copied and no H6 number on TEST exists in this document. To finish: copy both json files from `$S/heat/h6/`, then `cd pipeline && python -m eval.heat_h6_report xfer --pkl test=/tmp/heat/h6/test.pkl --preds preds_test_ngtrain.json --key xfer --key-nn xfer_nn --out ../results/heat/h6/test_ngtrain.md` (and the same for `preds_test_dev.json` -> `test_dev.md`); each arm has been run once, do not refit. Check job state with `squeue -u $USER -n h6_test_ng,h6_test_dev` and `$P/heat/STATUS.md`. Expectation (not a result): TEST's frozen pipeline per-name bias resembles DEV / val (about 0 to +6 %), where H6-I was neutral to slightly worse than the bar.

Deviations (Part B): (a) the neural folds run as an 8-way array with batched training (the first per-sample version was too slow and was killed before any result); (b) the nightgen training set is 39 scenes instead of a large set (generator throughput); (c) the DEV-trained arms on nightgen are not category-disjoint; (d) while building the samples an `id()`-keyed posterior cache in `heat_name.posterior` was found to return a stale posterior after garbage collection (only the sequential sample builder was affected; the Part A runs keep all scenes alive: rerunning the Part A DEV and TEST reports after the fix reproduces the frozen configuration and the committed TEST table exactly); (e) the commit of the Part B pre-declaration briefly included another agent's staged files (cropname_*); the commit was redone with explicit paths and their files left staged; (f) `pipe_oracle` was added to the sample records after the DEV pilot predictions were produced (scoring only, no model input).
Unverified: H6 on TEST (see status), models on a large nightgen train set, whether the held-out gain survives a non-chicken-heavy held-out set, the exact generator differences between segbench and nightgen (DEV and nightgen use the same MetaFood3D meshes and the same scanner simulation family but different layout / gap settings), the NN pilots with more data, any real-scan data.

## Part B addendum, pre-declared before any scoring (2026-12-03, requests of the 10:58 EST NATE entry in COORDINATION.md)
**Arm H6-I+S3D: SAM 3D outputs as extra input columns of the instance estimator.** Columns (`results/sam3d_plated/features/features_{gt,sam}.csv`, one row per kept item): `sam_single_flat_ml`, `sam_single_table_ml`, `sam_cons_flat_ml`, `sam_cons_table_ml`, `ratio_single_flat`, `ratio_cons_flat`, `ratio_cons_table`, `view_spread`, `sam_share`, `icp_resid_mm_med`, `ext_scale_med`, `n_views` (rows of arm `sam` for the baseline-lifted instances). Join key (set, scene, item_id) = the H6-I instance id of the kept SAM instance (same ids as the run JSON). The columns do not exist today for nightgen, DEV-40 or TEST-29 (they cover the older sam3_lora scenes only), and SAM 3D is NOT run by this session. Gate: corrfit's Stage A verdict (docs/CORRECTION_REFIT.md, COORDINATION.md). If Stage A is null the arm is recorded as "not run: no signal in Stage A" with a pointer to corrfit's numbers. If corrfit runs Stage B and writes the features for nightgen items, the arm is: H6-I (GBM, same hyperparameters, same 29 + 12 columns) with vs without the SAM 3D columns, fit on nightgen train, model family selected on val, scored ONCE on held-out (s93 + s97); metric = per-item strict APE (median) with scene-clustered bootstrap CI and the paired delta (with minus without), also per-name; decision rule: the columns are kept only if the paired per-item delta's upper CI bound is below 0 on held-out AND the val delta is not positive; missing columns (items without a row) get NaN-imputation by the training median plus an indicator column, and the share of covered items is reported.
**Strata added to every H6 table (docs/SURFACE_BIAS.md).** Error split by convex vs concave / irregular items (convexity = V_true / volume of the convex hull of the item's GT surface samples (`gt/points.npz`, whole surface incl. the underside, as `surfbias_run`); convex = convexity >= the median of the evaluated set, as surfbias; `eval.heat_h6_conv` computes it from the scans, scoring only) and by plate vs bowl, for the frozen pipeline, the bias-only constant and the H6 arms. Question answered: does a learned estimator fix the part the geometric path gets wrong (the hidden-underside term: concave 28 % vs convex 9 % in surfbias)?

## Full nightgen set (550 scenes, recipes v1 + v2): Part A by recipe, H6 retrained on 298 train scenes, learning curve, strata (2026-12-03)
Chain: `heat_ng_round.sh` (NDUMP=3 parallel dump jobs on `gpu_rtx6000,gpu_h100,gpu`, NSH=24 CPU shards): all 550 accepted scenes now have a SAM 3 dump (`$S/heat/ng/dump/ngen`), baseline lift (H0), heat field and H6 sample pickles (`$S/heat/ng/{out,field,h6}`, scratch; only 76 MB of pickles were copied locally). Recipe v1 = s91-s93 (347 scenes), v2 = s95 train / s96 val / s97 held-out (203 scenes), from the manifest `recipe` field; train 298 / val 127 / held-out 125 scenes (val 83 v1 + 44 v2; held-out 82 v1 + 43 v2). 1585 items.

**(a) Part A, frozen A1 (`results/heat/names/ng_full.md`, no refit, never used for selection).**

| set | recipe | n scenes / items | own names acc % | Hungarian renaming acc % | **A1 acc %** | A2 acc % | per-name APE %: own / Hungarian / **A1** / oracle ceiling | A1 vs Hungarian per-name paired |
|---|---|---|---|---|---|---|---|---|
| val | all | 127 / 383 | 65.5 | 71.5 | **99.5 [98.3, 100]** | 96.1 | 19.6 / 14.4 / **10.9 [8.5, 12.5]** / 10.9 | -3.5 [-5.8, -1.8] |
| val | v1 | 83 / 249 | 68.7 | 75.9 | 99.2 [97.5, 100] | 96.8 | 18.1 / 14.4 / 11.4 / 11.5 | -3.0 [-5.2, -1.5] |
| val | v2 | 44 / 134 | 59.7 | 63.4 | 100 [100, 100] | 94.8 | 20.4 / 14.7 / 8.5 / 8.3 | -6.2 [-10.1, -0.4] |
| held-out | all | 125 / 339 | 43.1 | 67.3 | **85.5 [80.4, 90.4]** | 86.4 | 100 / 27.8 / **21.4 [19.4, 25.9]** / 20.2 | -6.3 [-11.0, -1.9] |
| held-out | v1 | 82 / 223 | 45.3 | 69.5 | 88.3 [82.6, 93.5] | 86.5 | 100 / 26.9 / 22.4 / 20.3 | -4.5 [-9.0, 0.6] |
| held-out | v2 | 43 / 116 | 38.8 | 62.9 | 80.2 [69.7, 89.5] | 86.2 | 100 / 33.1 / 21.2 / 17.4 | -11.9 [-18.6, -2.8] |

Accuracy gain over the Hungarian renaming: +27.9 pp [21.3, 34.9] (val), +18.3 pp [11.5, 24.9] (held-out); per recipe +23.3 / +36.6 (val v1 / v2), +18.8 / +17.2 (held-out v1 / v2), all CIs above 0. A1 reaches the oracle-identity volume on val (10.9 vs 10.9) and is 1.2 points above it on held-out (21.4 vs 20.2). No recipe effect on A1 beyond sampling noise: held-out v2 is somewhat lower in accuracy (80.2 vs 88.3; the CIs overlap) and that is where the lookalike / weakly prompted names sit; A2 is again not better (held-out v2 86.2 is nominally higher than A1, but with a CI of [77.0, 94.6] and lower val accuracy 94.8-96.8), so the Part A verdict is unchanged: adopt A1, not A2. On fresh, much larger data than DEV / TEST the frozen A1 holds (DEV 93.7, TEST 89.1 -> 99.5 val, 85.5 held-out).

**(b) H6 retrained on the full train set (298 scenes, 21 categories; `results/heat/h6/full_gbm_by_recipe.md`, `lcurve.md`).** Same models and hyperparameters as the pilot (nothing was tuned). Per-name APE (A1 names), paired delta vs the bar (A1 + frozen pipeline volumes):

| arm | val (127 sc., 333 names) | held-out (125 sc., 289 names) | held-out v1 | held-out v2 | TEST-29 (84 names, once) |
|---|---|---|---|---|---|
| bar: A1 + frozen volume | 10.9 | 21.4 | 22.4 | 21.2 | 13.9 |
| oracle identity ceiling | 10.9 | 20.2 | 20.3 | 17.4 | 12.9 |
| H6-I (instance GBM) | 10.2 (-0.7 [-3.0, 2.2]) | **13.3 (-8.1 [-11.8, -5.3])** | 13.7 (-8.6 [-12.5, -5.3]) | 12.3 (-8.9 [-13.7, -2.5]) | 13.5 (-0.5 [-4.2, 4.5]) |
| bias-only | 10.3 (-0.6 [-2.4, 1.6]) | 15.8 (-5.7 [-8.3, -4.3]) | 16.2 | 14.4 | 13.7 |
| H6-F full | 19.4 (+8.4 [5.5, 11.7]) | 26.8 (+5.4 [0.6, 7.9]) | 27.9 | 24.4 | 15.8 (+1.8 [-4.3, 6.3]) |
| H6-F hard-mask / geometry only | 36.5 / 36.0 | 49.5 / 47.4 | 50.2 / 48.0 | 45.6 / 46.9 | 27.6 / 28.7 |

Per-item strict APE (frozen pipeline -> H6-I): val 11.6 -> 10.5 (-1.1 [-3.3, 1.2]; v1 -1.4, v2 +0.5 [-5.8, 5.9]); held-out 20.5 -> 12.3 (-8.2 [-11.1, -5.6]; v1 -8.0, v2 -9.0 [-15.2, -1.5]); TEST 11.3 -> 10.4 (-0.9 [-6.7, 4.8]). The pre-declared rule (per-name upper CI < 0 vs the bar): met on held-out (both recipes), not on val, not on TEST. Selection on val therefore picks no H6 arm; all arms were nevertheless run once on TEST (frozen at `$P/heat/STATUS.md`), and it is null (-0.5 per name). **Same answer at 298 scenes as at 39 (-0.7 vs +2.8 on val, -8.1 vs -10.8 on held-out): the held-out gain is a bias repair that does not transfer to val or TEST.**

**Learning curve (nested random subsets of the train scenes, 3 random orders per size, mean over orders; median per-item / per-name APE, GBM):**

| n train scenes | val per-item: frozen / H6-I | val per-name: bar / H6-I / bias-only / H6-F full | held-out per-item: frozen / H6-I | held-out per-name: bar / H6-I / bias-only / H6-F full |
|---|---|---|---|---|
| 10 | 11.6 / 17.4 | 10.9 / 17.2 / 12.9 / 25.5 | 20.5 / 17.9 | 21.4 / 19.1 / 15.5 / 37.1 |
| 20 | 11.6 / 14.8 | 10.9 / 14.6 / 12.2 / 20.0 | 20.5 / 13.8 | 21.4 / 15.2 / 15.8 / 28.3 |
| 39 | 11.6 / 10.4 | 10.9 / 10.1 / 10.4 / 18.7 | 20.5 / 14.1 | 21.4 / 15.8 / 16.7 / 27.6 |
| 75 | 11.6 / 10.2 | 10.9 / 9.8 / 10.1 / 19.7 | 20.5 / 13.4 | 21.4 / 15.5 / 16.8 / 24.4 |
| 150 | 11.6 / 10.3 | 10.9 / 9.8 / 10.1 / 18.2 | 20.5 / 12.8 | 21.4 / 13.5 / 15.7 / 24.7 |
| 298 | 11.6 / 10.5 | 10.9 / 10.2 / 10.3 / 19.4 | 20.5 / 12.3 | 21.4 / 13.3 / 15.8 / 26.8 |

(per-order ranges in `results/heat/h6/lcurve.md`; recipe splits there too.) **So the pilot's "training data is the limit" reading was right only for the instance-level correction below about 40 scenes** (at 10-20 scenes it is worse than doing nothing on val; from 39 on it is flat on val at -0.5 to -1 per name and creeps from 15.8 to 13.3 on held-out) **and wrong for the per-food estimator** (H6-F full 18-20 on val and 24-27 on held-out at every size from 39 to 298; hard-mask statistics get worse on held-out as scenes are added, 44 -> 50, i.e. they fit the training categories, and geometry-only statistics are noisy around 47-53). This agrees with the corrfit learning curves (flat beyond ~100 scenes, steep in the number of categories): the limit is categories, not scenes; 298 scenes cover 21 categories.

**Surfbias strata (docs/SURFACE_BIAS.md; convexity = V_true / hull volume of the GT surface samples, convex = >= the median of the evaluated set (0.84 on TEST); `eval.heat_h6_conv`; per-item strict APE).** Does a learned estimator fix the part the geometric path gets wrong?

| set | arm | all | convex | concave / irregular | plate | bowl |
|---|---|---|---|---|---|---|
| val (383 items) | frozen pipeline | 11.6 | 8.0 [6.9, 10.8] | 15.3 [13.0, 18.2] | 10.8 | 12.2 |
| | bias-only | 10.4 | 9.9 | 11.9 | 10.4 | 10.6 |
| | H6-I | 10.5 | 12.1 [10.5, 12.9] | 8.2 [6.9, 10.5] | 10.5 | 10.4 |
| held-out (339) | frozen pipeline | 20.5 | 11.9 [10.4, 14.4] | 30.6 [27.1, 36.4] | 20.8 | 20.1 |
| | bias-only | 15.4 | 9.9 | 20.8 | 16.5 | 14.1 |
| | H6-I | 12.3 | 8.7 [7.5, 10.5] | 18.4 [15.1, 23.9] | 12.1 | 12.6 |
| TEST (101) | frozen pipeline | 11.3 | 8.1 [5.4, 13.0] | 16.9 [10.0, 29.2] | 9.4 | 12.7 |
| | bias-only | 11.9 | 10.0 | 14.2 | 10.0 | 14.5 |
| | H6-I | 10.4 | 10.2 [6.2, 13.3] | 11.4 [6.7, 16.4] | 8.5 | 13.8 |

Reading: the frozen pipeline's error is concentrated in concave / irregular items (surfbias' hidden-underside finding reproduced on 339-383 nightgen items: 15-31 % vs 8-12 % for convex) and the learned correction does repair part of it (concave 15.3 -> 8.2 val, 30.6 -> 18.4 held-out, 16.9 -> 11.4 TEST) but, like the bias-only constant (20.8 held-out concave), it pays for it on convex items on val (8.0 -> 12.1) and TEST (8.1 -> 10.2): it re-centres a shape-dependent bias, it does not predict the hidden term item by item (consistent with surfbias' negative for shape-aware hidden models). Bowls: no repair beyond the constant (held-out bowl 20.1 -> 12.6 vs bias-only 14.1; val and TEST bowls unchanged). The CIs of the concave cells overlap the frozen-pipeline CIs on TEST (n = 50), so only the direction is supported there.

**SAM 3D columns arm (pre-declared above): not run, no signal in Stage A.** corrfit's Stage A (`docs/CORRECTION_REFIT.md` section C, recipe refit with vs without the 12 SAM 3D columns on 167 sam3_lora scenes, grouped CV x3) is null by its rule (GT arm -0.10 [-1.86, +1.76] pp, SAM arm -1.41 [-4.61, +1.39] pp); Stage B (SAM 3D on nightgen) was not run, so there are no SAM 3D columns for the H6 items and none was computed here.

**Neural H6 on the full train set (`results/heat/h6/full_nn_by_recipe.md`, `test_full_nn.md`; 2 seeds, same architecture).** Here more scenes do help: point network (full) per-name APE on val 28.2 (39 scenes) -> **15.4 [13.9, 18.1]** (298), held-out 29.3 -> 27.8, TEST (once) 17.4 [14.7, 25.0]; height-map CNN val 34.4 -> 19.6, held-out 26.3, TEST 17.9. Ablations keep their order (val: full 15.4 < no-rival/bg 18.0 < hard-mask 22.5 < geometry-only 33.0; TEST 17.4 / 20.5 / 28.5 / 36.4): the heatmap channels are worth 7-18 points. But they stay above the bar everywhere (val +4.5 [2.2, 8.0] for the point network, held-out +6.4 [0.4, 10.3], TEST +3.5 [-2.6, 12.6]) and above the gradient-boosting per-food model on held-out. So for the neural pilots "training data is the limit" was right (the val error nearly halves from 39 to 298 scenes) without reaching the bar; for gradient boosting on 15 statistics it is not.
