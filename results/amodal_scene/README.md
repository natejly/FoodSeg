# Amodal-first, scene-level volume partition with SAM 3D

Branch `resume-precrash`, 2026-11-11. Everything below is measured on the synthetic plated benchmark in the frozen error-budget harness (GT masks, GT dish support, 24 views, simulated depth noise and pose drift, refined poses). Median APE (%) unless stated. Tables: `tables/` (full), looks: `looks.log`, separator fit: `sep_train.json`. Items marked UNVERIFIED were not checked.

**A bug found and fixed on the way (read this first).** The first version scored every GT / SAM shape claim with `sd <= 0` of the filled-voxel SDF, which is dilated by about half a pitch: claims were 4.8 % too large (`vox` term of the ablation, now +0.0 / +0.6 %). Fixed in `shapes.Shifted` (zero level moved to the unbiased volume; unit test `tests/test_shifted.py`). Everything shape-based (ladder A, rung B, ablation, held-out SAM) was rerun after the fix; the first outputs are kept on the cluster as `*_dilated_bug` and were not used. The effect on the headline was small (GT-pose rule b 8.6 -> 8.4, L1 9.3 -> 9.7). Rules a / c / learned s use no shape claims and were not affected. The first v3-test attempt was cancelled and its outputs deleted unread (logged in `looks.log`).

## Verdict

1. **SAM 3D used this way does not beat the learned model.** v4 held-out (one look, n = 163 items with a GT mesh): SAM 3D 3-view consensus + composition 17.2 vs learned 14.4 (change +2.9 [-1.4, +9.9]) vs geometric full stack 21.5 (-4.3 [-8.0, +2.2]). v3 test: 19.6 vs learned 13.4 (+6.3 [-3.6, +12.7]). v3 dev: 11.9 vs 13.1 (-1.3 [-6.3, +5.9]; the dev advantage did not hold up out of sample).
2. **The approach is bounded, and now the bound is explained** (next section): with GT shapes at GT pose the composition gets 8.4 % on dev; with every input made perfect as well (GT camera poses, noise-free depth, GT envelope, GT dish, 1.5 mm voxels) it is still **5.1 %** (64 clean items), and the label is not the reason (gt_ml equals the mesh volume within 1 % for 62 / 75 items). 5 % is the floor of this carve-budget design, not a reachable operating point.
3. **A shape-free partition is the useful result.** Rule c (hidden voxel -> item with the nearest visible surface) and a learned per-voxel separator trained on 726 generated scenes are about equal to the learned volume model on dev, but not on held-out data: v4 (n = 177, all items) c 24.0, **s 20.8** vs full stack 23.7 and learned 14.7; c vs R4 +0.3 [-5.6, +5.3]; s vs R4 -2.9 [-8.5, +2.1], s vs learned +6.1 [-1.2, +11.9]. v3 test (n = 60): c 16.8, s 27.7 (bias +8.2), R4 16.2, learned 13.8. The separator did not generalise reliably (v3 test worse than c). Neither replaces the learned volume model.
4. **Where proximity should count as a pile** (directly from the pair geometry): a nearest-surface rule helps for stacked contact and hurts for side-by-side contact (section "Separating touching items").

## Why the ceiling is 8.4 % and not 0 (one switch at a time, v3 val, 64 clean items, GT shapes at GT pose, rule b)

Configuration `base` = refined poses, noisy depth, 3 mm voxels, envelope from fused depth, carve on, GT dish (the ladder-A configuration). Each row changes one thing (`tables/tables_budget_v3val.md`, code `amodal_scene/ablate.py`, `eval/amodalscene_budget.py`). Median APE / median signed error; terms are medians, % of the item's gt_ml; FN = GT voxels of the item missing from its volume, FP = voxels in its volume that are not its GT.

| config | APE / signed | stacked (33) | isolated (31) | FN above envelope | FN carved | FP shell <= 1 voxel | FP 1-3 voxels |
|---|---|---|---|---|---|---|---|
| base | 7.1 / -2.5 | 11.0 | 6.7 | -6.5 | -2.7 | +8.1 | +3.4 |
| drifted exported poses (no refinement) | 13.2 / -12.7 | 20.2 | 11.5 | -7.4 | -7.1 | +6.3 | +2.4 |
| (a) GT camera poses | 8.5 / -0.1 | 11.8 | 6.6 | -2.2 | -1.7 | +9.7 | +1.7 |
| (b) noise-free depth (drifted poses) | 14.9 / -14.0 | 14.8 | 15.0 | -3.5 | -9.5 | +5.0 | +1.8 |
| (a)+(b) GT poses and clean depth | 9.4 / +5.4 | 13.2 | 5.5 | -0.1 | -0.5 | +8.0 | +1.4 |
| (c) 2 mm / 1.5 mm voxels | 8.4 / 8.2 | 10.7 / 11.4 | 5.8 / 5.9 | -7.1 / -7.7 | -2.1 / -1.6 | +6.4 / +5.3 | +3.6 / +4.0 |
| (d) envelope from GT geometry | 7.4 / -5.1 | 8.4 | 6.2 | 0.0 | -9.9 | +5.2 | +1.8 |
| (d) GT envelope and no carve at all | 8.2 / +4.8 | 10.8 | 4.9 | 0.0 | 0.0 | +6.3 | +2.1 |
| no carve, fused envelope | 12.2 / +5.7 | 12.6 | 9.8 | -6.5 | 0.0 | +10.3 | +4.9 |
| (e) GT dish (already in base) -> estimated flat dish | 30.3 / +16.4 | 31.1 | 28.3 | | | +15.8 | +16.4 |
| (e) -> table plane | 50.4 / +48.2 | 56.0 | 46.6 | | | +17.8 | +25.5 |
| (a)+(b)+(c 1.5 mm) | 7.0 / +4.2 | 12.6 | 5.0 | -0.7 | -0.4 | +5.1 | +1.9 |
| **all: (a)+(b)+(c)+(d)** | **5.1 / +2.6** | 8.8 | 3.4 | 0.0 | -0.7 | +2.7 | +1.4 |
| (f) gt_ml vs mesh volume | see below: 0.3 % | | | | | | |

(The (c) row lists the 2 mm / 1.5 mm values of each term where two numbers are given.) What the numbers say mechanically:

* The 7-8 % is the **net of two opposite errors, per item**: the visible-surface envelope sits below the true top (fused depth is smoothed / pose-blurred: -6.5 %) and the carve erodes the thin item under noise and pose drift (-2.7 %, -7 % with unrefined poses), while the carve margin leaves an outward shell on every surface (+8 % within one voxel, +3 % more within three) and unclaimed budget voxels (air under overhangs, voxels the views never saw through) are assigned to the nearest item. The medians nearly cancel (-2.5 %), the scatter does not: giving GT poses (a) removes the losses and leaves the shell (+9.7 %), so the median error goes to 0 but the APE rises to 8.5.
* **Pose drift + depth noise together** is the largest input term (drifted poses 13.2 -> refined 7.1 -> all-perfect 5.1); clean depth alone is worse (14.9) because with exact depth and drifted poses nothing averages out the drift.
* **Voxel pitch** is not a term (8.4 / 8.2 / 7.1 at 2 / 1.5 / 3 mm).
* **The dish** is by far the biggest single term when it is not oracle: estimated flat dish 30 %, table plane 50 % (consistent with `PLATED_RUNMEAL.md`); base already uses the GT dish.
* **The envelope** (d) removes the above-top loss but exposes the carve loss (-9.9 %); with no carve (GT envelope, columns to the dish) the error is +4.8 % (air under overhangs and shell) and the median APE 8.2: the **hidden-air / hidden-shape term is about 8 %** and is exactly what a shape prior is for, but with GT shapes at GT pose the *partition* error is 0.2 % and the claim of a GT shape clips the unclaimed budget only if the fallback is `void`.
* **(f) the label is not the floor.** gt_ml vs the filled GT mesh volume, all 75 items with a mesh: ratio median 1.003, p10 1.001, p90 1.010; within 2 %: 67 / 75, within 8 %: 69. By kind (median, range): liquid 1.004 (1.000-1.010), pile (npz) 1.003, pile (obj) 1.003 (one open mesh at 0.17), puree 1.006 (1.00-1.10), solid (obj) 1.008 (1.00-1.07), topping 1.005. Watertight meshes equal gt_ml exactly (ratio 1.0000, n = 38). So the physics-generated piles/purees/liquids are consistent with their own meshes; label noise is not the main term. Headline numbers restricted to the 67 items whose gt_ml agrees with the mesh within 2 % (v3 val; all-75 value in brackets): full stack R4 12.9 (15.2), learned 12.2 (13.1), columns a 17.7 (21.7), nearest-surface c 12.2 (12.4), learned separator s 10.9 (12.4), GT shapes at GT pose 7.1 (8.4), GT shapes registered L1 8.6 (9.7), SAM 3D consensus 10.1 (11.9), SAM best view 14.9 (15.4). Within 1 % (62 items): R4 11.4, learned 12.0, c 10.9, s 10.0, GT pose 6.9, SAM 9.0. The 8 items that do not agree are the hard ones (R4 31, learned 19.9). Same ranking, 1-2 points lower: restricting to agreeing items does not change any conclusion.

## Design as built (`pipeline/amodal_scene/`, `pipeline/eval/amodalscene_*`, `scripts/bouchet/amodalscene_*`)

* `scene.py`: scene context from a frozen harness output; 3 mm voxel grid in the table-plane frame; **scene-level carve** (observed free space as a distance field); **budget S** = voxels under the visible food, above the dish support, below the visible top, not seen past by >= min_votes views. Options for the ablation: dish (`gt|est|plane`), GT envelope, carve off. No per-item hull anywhere.
* `register.py`: visible-only similarity registration (copy of `sam3d_fuse.register`, changed): obs term, scene free-space penetration, dish height field support, exclusion of other items' observed points; `perturb` makes the GT-shape start (L1 = 15 deg / 10 mm / x0.85-1.15, L2 = 30 deg / 20 mm / x0.7-1.3).
* `shapes.py`: GT or SAM 3D mesh -> signed-distance claim (volume-calibrated, `Shifted`).
* `compose.py`: partition rules a (vertical columns), b (completed-shape claim, deepest wins, skin of 0 / 4 / 10 mm under the visible top, unclaimed -> rule c), c (3D nearest visible labelled point), extra (learned s); explicit 3D interface area per pair; confusion against GT per-voxel ownership; unclaimed / multiply-claimed fractions.
* `separator.py`: learned per-voxel separator, two gradient-boosted models (candidate owner among the 4 nearest visible items; void), features only from visible geometry and kinds (distance to each candidate's surface, height relative to it, depth below the column top and below the item's own top, plan distance to its footprint, own-top flag, kinds, item size, dish height, distance ranks). GT per-voxel ownership comes from each scene's own meshes: the generated scenes (scratch `synthlearn/main/{train,val}`) and v3 train carry the specs, so GT ownership is available wherever a mesh passes the placement check (4 mm) and agrees with gt_ml within 8 %; items failing it (mostly open nv3d meshes) are unlabeled and their voxels dropped, a bias of the training set.
* Separator training (`eval/amodalscene_sep_train.py`, job 33049906, `sep_train.json`): 726 train scenes (v3 train 240 + generated train 486), 5.9 M candidate rows / 2.6 M void rows (4000 random voxels per scene), fixed hyper-parameters (no search); 5-fold scene-grouped OOF: owner AUC 0.987, void AUC 0.874; val pool (v3 val + generated val, 94 scenes, never fit): owner AUC 0.987, void AUC 0.850. Model sha256 prefix 2e5fcb1d08c65759.
* Constants (all set on v3 val only): voxel 3 mm; skin 4 mm (0 / 10 gave within 1 pp); registration weights as in `register.py`; consensus = median signed distance of the best 3 of the top-4 views by visible mask area; calibration none. Nothing was tuned on v3 test / v4.
* Tests: `pipeline/amodal_scene/tests/` (2 pass; run once directly with the venv pytest, not through the suite wrapper).
* Snapshot: `$PROJ/resume_amodal2/snap/` = `resume_synthlearn/repo_fs` (volume.py md5 32147b9c = resume_synthstack fecafac1) + `sam3d_fuse` of `resume_s3dfuse/code`; harness outputs are the frozen `resume_synthstack/out/{refine,drift}_{v3,v4}`; ablation roots G / N / GN made with `errbudget_synth_ladder` of that snapshot.

## Ladder A: ceiling with GT shapes (v3 val = dev, 30 scenes; 75 items with a GT mesh, 64 clean = mesh within 8 % of gt_ml and observed points within 4 mm of the GT mesh)

| variant | rule | 75 items APE (signed) | 64 clean |
|---|---|---|---|
| GT shape at GT pose | b | 8.4 (-2.0) | 7.0 |
| GT shape, registered, start L0 / L1 / L2 | b | 9.4 / 9.7 / 9.8 | 8.7 / 9.0 / 9.0 |
| no shape | c | 12.4 (-2.3) | 12.3 |
| no shape | a | 21.7 (-1.8) | 17.6 |
| R4 geometric stack | | 15.2 (+1.9) | 12.2 |
| learned model | | 13.1 (-0.6) | |

Paired scene-clustered bootstrap (75 items), change in median APE: GT pose b vs R4 -6.8 [-11.5, -1.7], vs learned -4.7 [-10.1, +0.1]; L1 b vs R4 -5.5 [-9.7, -0.7], vs learned -3.5 [-7.6, +0.8]; c vs R4 -2.8 [-8.1, +2.4], vs learned -0.7 [-6.7, +4.2]. Registration cost is small (8.4 -> 9.7) and the start (up to 30 deg / 20 mm / +-30 % scale) does not matter for GT shapes. Subsets: `tables/tables_A_v3val.md` (clean stacked items: GT shapes ~13-17 %, i.e. no 5 % even for a perfect shape). **Go/no-go (decided before the SAM / learned steps): bounded**, since the ceiling is not clearly below the learned model (CI includes 0) and cannot reach 5 %.

## Rung B: SAM 3D shapes in the same composition (stored per-view meshes, top-4 views by visible mask area, visible-only registration)

v3 dev, 75 items / 64 clean: best view 15.4 / 15.2, **3-view consensus 11.9 / 10.5**, c 12.4 / 12.3, R4 15.2 / 12.2, learned 13.1. vs R4: consensus -3.4 [-8.9, +5.0]; vs learned -1.3 [-6.3, +5.9].

Held-out, frozen config = rule b, consensus, skin 4 mm (set on v3 val):

| set | items | SAM cons b | SAM best b | c (same items) | R4 | learned | cons vs R4 | cons vs learned |
|---|---|---|---|---|---|---|---|---|
| v3 test (look 1) | 54 | 19.6 (+4.8) | 17.8 | 12.7 | 9.3 | 13.4 | +10.3 [-4.1, +16.3] | +6.3 [-3.6, +12.7] |
| v4 (look 1; not pristine) | 163 | 17.2 (-0.3) | 18.1 | 20.7 | 21.5 | 14.4 | -4.3 [-8.0, +2.2] | +2.9 [-1.4, +9.9] |

v4 cons b: mean 38.9, p90 94.4, <5/10/20 % = 26/53/88 of 163; clean 154 items 16.4. Subsets (v4 clean, cons b / c / R4): isolated (63) 9.9 / 13.3 / 16.5 [item set of mesh items], stacked (91) 26.8 / 24.3 / 25.0, rigid (76) 14.9 / 16.4 / 23.5, soft (64) 16.7 / 16.9 / 14.3, sauce (14) 25.3 / 90.3 / 28.5. SAM 3D helps rigid items a little and nothing else; stacked items stay at ~25 %.

Failure analysis, worst 10 items of rung B on v3 dev (consensus; `tables` regenerated from the JSON, script not kept): 6 of 10 are dominated by the pile (budget) term, 4 by partition; median |partition| 0.61 and |pile| 0.79 of the item's volume; 9 of 10 are items of 5-40 mL (scrambled eggs, guacamole, cucumber pieces, a pork rib) where a few mm of boundary is 100 %. The SAM 3D volume itself (median registered volume / gt) is wrong by > 20 % in 5 of the 10 (1.51, 1.62, 4.59, 6.84, 0.10), one registration failed outright (s000244 pork rib: 59 mm residual, free-space violation 0.69) and one item (s000250 meatloaf) had no usable view. Over all 323 registered views: visible residual median 1.48 mm (p90 3.1), free-space violation median 0.16 (p90 0.40), scale median 0.95 (p10 0.76, p90 1.22), 12 of 323 at a scale bound. So: shape / registration is wrong for a minority of items, but the budget error is the larger term, as in ladder A. Masks: only the stored visible masks were used; the amodal-mask variant needs new GPU inference and was not run.

## Separating touching items

**Rules on v3 dev**, mis-assigned volume across the interface (fraction of an item's GT volume given to its partner; median / p90 %, all touching pairs): a columns 1.1 / 21.1; c 1.0 / 8.9; SAM consensus b 0.8 / 13.2; GT shapes at GT pose 0.0 / 0.7. Learned s: partition error (per item, median / p90 of the item's volume) 4.0 / 32.5 vs c 7.3 / 124 vs a 14.8 / 94 (v3 dev, 75 items). Wrong partition vs wrong pile (median |.|, % of the item): a 14.8 / 10.2, c 7.3 / 8.5, s 4.0 / 9.7, SAM consensus 5.9 / 8.4, GT shapes 0.2 / 8.5: the partition is a real share of the error only for rules a and c; the learned separator brings it below the pile term.

**Contact type** (new; GT geometry of each touching pair: pile = the two items overlap in plan view, side = no shared columns; `tables/tables_pairtype.md`, v3 val, 28 pile / 15 side / 7 mixed pairs). Mis-assigned volume to the partner, median / p90 % of the item's GT volume:

| rule | pile pairs | side-by-side pairs |
|---|---|---|
| a columns | 6.4 / 28.5 | **0.2 / 6.0** |
| c nearest surface | 3.9 / 14.4 | 2.5 / 9.7 |
| s learned | 3.3 / 13.6 | 1.9 / 8.6 |
| b SAM consensus | 3.4 / 13.2 | 2.7 / 19.7 |
| b GT shapes registered (L1) | 2.0 / 6.0 | 0.7 / 7.5 |

Item-level, by the item's contact class (v3 dev, all 82 items with gt > 1 mL; median APE; R4 / learned / a / c / s): isolated (30) 20.2 / 9.4 / 17.4 / 17.1 / 13.6; side-by-side only (14) 17.2 / 15.7 / 8.8 / 13.6 / 7.4; pile (38) 17.8 / 15.9 / **51.7** / **11.1** / 15.4. **Reading**: when an item has vertical overlap with a neighbour (it is under / over it), proximity ownership is clearly better than columns (pile 11.1 vs 51.7 here; columns lose the space under an overhang). When two items merely touch side by side, columns are better (0.2 % vs 2.5 % mis-assigned) and the nearest-surface rule moves a little volume across a boundary that is already right, which matches the real-scan finding of `PARTITION.md`. A hybrid (nearest surface only where the visible geometry says one item is over the other, columns otherwise) would take the better of both columns; a visible-only classifier for the pair type (height step at the shared visible boundary) was NOT built (UNVERIFIED), the pair type above is from GT.

**Same-kind touching items.** The harness uses GT instance masks, so instances stay separate in all numbers. With the pipeline's own merged labels (two carrots as one label) rules a and c cannot split a merged label (one volume for the merged item, as `run_meal` does); rule b could split it only if two meshes are registered to the two halves of its observed points. Not run (UNVERIFIED).

**Learned separator, held-out** (rules share the budget, so scene totals are identical: scene-total error 7.6 % median |.|, +2.6 % signed on v4; 9.5 % / +4.5 % on v3 test). Item level, all items with gt > 1 mL:

| set | n | R4 | learned volume model | a | c | s |
|---|---|---|---|---|---|---|
| v3 val (dev) | 82 | 18.5 | 13.8 | 29.8 | 13.5 | 13.5 |
| v3 test | 60 | 16.2 | 13.8 | 37.4 | 16.8 | 27.7 (+8.2) |
| v4 (look 1) | 177 | 23.7 | 14.7 | 43.0 | 24.0 | 20.8 |
| v4, leafy scored vs envelope | 178 | 21.8 | 15.5 | 34.5 | 21.1 | 20.5 |

v4 detail: s mean APE 47.4 vs c 128 (the learned void model removes the heavy tail: p90 84 vs 375), <5/10/20 % = 41/62/85 of 177 for s vs 31/47/81 for c and 37/64/106 for the learned volume model. Partition on v4 (partition / pile median of the item, 163 mesh items): a 23.4 / 13.9, c 10.2 / 12.7, s 5.9 / 14.6; mis-assigned across interfaces p90: a 19.7, c 10.4, s 10.1. By kind pair (p90) s is best for rigid-soft (4.8 vs 7.8 c vs 23.7 a); for soft-soft columns are best (10.1 vs c 20.8, s 15.9). By subset on v4 (clean items, median APE c / s / R4): isolated 13.3 / 8.1 / 16.5; stacked 24.3 / 23.7 / 25.0; rigid 16.4 / 20.7 / 23.5; soft 16.9 / 12.4 / 14.3; sauce 90.3 / 51.0 / 28.5 (sauces are the layer the separator cannot place).

**Is training the separator justified?** Step 1 says the partition error is of the same size as the pile error only for visible-only rules (c: 7.3 vs 8.5 on dev); the separator cuts the partition error by half on dev and v4 (c 10.2 -> s 5.9) and the item tail, and gains 3 points over c on v4, but it does not beat the learned volume model anywhere, its v3-test result is worse than c, and the remaining error is the budget, which no partition touches.

## Single-item safety (E) for the recommended use

Recommended use: apply the partition only to items that have a contact neighbour; leave every no-contact item on its existing estimate. Measured on the synthetic scenes: for items with no contact pair in the budget (v3 val 10, v3 test 2, v4 13 items) the volume under rule c equals the column volume exactly (max |c / a - 1| = 0.0000), by construction (one label owns the whole column) and not by tuning. For contact items the rule changes the volume by a median 16 % (v3 val), 23 % (v3 test), 37 % (v4). **Not run:** MF3D held-out 63 and NV-3D clean 99 (real single-item scans have no harness lift here; with one label per scan the rule is the identity by the same argument, UNVERIFIED on those sets, and it is `foodscan/partition.py`'s implementation, not mine, that would have to be checked). Note that my composition is NOT identical to the shipped single-item estimate (raw carve budget without the derived shell model: it measures +5 % bias on clean inputs), so only the partition step, not the whole composition, is safe to switch on for single items.

## Looks (see `looks.log`)

* v3 test: first look at the final code (one earlier launch cancelled and deleted unread, before the SDF dilation fix). Frozen configs: rules a / c, separator `sep.pkl` (sha256 prefix 2e5fcb1d08c65759), SAM rung B best / consensus (rule b, skin 4 mm). v3 test was already contaminated by earlier agents.
* v4: first look of this work, same frozen configs, one run per config. **v4 is not pristine** (the learned volume model has looked once; several earlier diagnostics); this is the second set of eyes on it, not a first test.
* Nothing was tuned on v3 test or v4.

## Cost

GT-shape ladder: scene setup ~20 s (3 mm carve + distance field), registration 3-4 s per fit, 4 variants x 3 skins of partition; 100-300 s per scene on 2 cores, ~1 h CPU total for 30 scenes. SAM rung: per registered view SDF fill ~4 s + fit 3-6 s (4 views per item), 40 s for a one-item scene, several minutes for 5 items; no new SAM 3D GPU time (stored meshes, 4.9 s / view when generated). Separator rows: 90-145 s per scene (harness + features), 820 scenes in ~40 min on 70 array tasks; training: one 8-core job (~30 min); inference per scene ~20 s extra. Ablation: 14 configs x 30 scenes, ~1 min per scene-config (1.5 mm: several minutes, 8 x voxels).

## Not done

* Step C (SAM 3D features in the learned volume model): skipped (the ceiling and rung B say SAM 3D adds nothing beyond the geometric partition); would need SAM 3D inference on training scenes.
* Visible-only classifier of the pair type (pile vs side) and the hybrid rule: not built or scored.
* Amodal-mask SAM 3D variant, per-kind / bowl subset tables for ladder A (bowl flag not extracted), real single-item scans for E, same-kind merged labels with the pipeline's own labels.
* Dish ablation (e) used `eval/synthstack_gap.dish_support` (flat floor, clutter-free synthetic table) and the plain table plane; a bowl-aware GT-free dish was not tried (`foodscan/dish_surface.py` is being edited by another agent).

## Reproduce

`scripts/bouchet/amodalscene_{ceiling,sam,prep,septrain,ladder,budget,py}.sbatch` (see headers), `eval/amodalscene_report.py DIR [--all-items] [--env-leaf] --pred preds.csv`, `eval/amodalscene_budget_report.py BUDGET CEIL`, `eval/amodalscene_pairtype.py`. Jobs: ladder A 33051582 (v3 val, rerun), rung B 33051583, ablation 33051584 (+ roots 33050302 / 04 / 05, earlier configs 33050359 / 33050917 cancelled for the SDF fix), no-shape rules 33051585, separator rows 33009447-50, separator fit 33049906, separator dev 33050382, pair geometry 33050447, held-out 33053014 / 33053015 (v3 test), 33053016 / 33053017 (v4). Outputs under `~/scratch_cpsc4900/cpsc4900_njl36/amodal2/` (`ceilA_v3val`, `sam_v3val`, `budget`, `nomesh_v3val`, `sep_v3val`, `pairs_v3val`, `ho_*`), tables in `$PROJ/resume_amodal2/tables_*.md` (copied to `tables/`).
