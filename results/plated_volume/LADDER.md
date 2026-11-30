# Plated per-item volume: error-attribution ladder on the real `foodscan.run_meal` (2026-11-30)

Goal behind it: plated multi-item per-item volume, median APE < 10 % on held-out synthetic plated scenes (strict per item, own dish and pose estimates, GT and SAM 3 masks). This ladder says which terms stand between the current pipeline and that line.

**Status: exploratory dev, nothing frozen, nothing adopted, no pipeline default changed.** Dev = the 174 scenes of `results/sam3_lora/splits/dev.txt` (552 scored GT items; 549 in the GT-mask tables, because scene s002054 failed once in the noise-free-depth rungs). Dev shares assets with the adapter's training set (irrelevant here, no adapter is used). v5, v6, v7 not touched. Synthetic only.

## Method

* Driver `pipeline/eval/plated_ladder_run.py` (repo HEAD d754f278 deployed with a COMMIT file to `$PROJ/resume_ladder/code_d754f278`; run_meal itself is unmodified, the oracles are inputs or kwargs). Strata and GT groups `plated_ladder_gt.py`, tables `plated_ladder_report.py`, sbatch `scripts/bouchet/plated_ladder.sbatch`. CPU, partition `day`, jobs 35198967 (GT masks, 15 rungs x 174), 35198968 (SAM 3, 4 rungs x 174), 35200833 (overlaps), GT strata 35198201; all COMPLETED. Cluster outputs `$PROJ/resume_ladder/out/{main,gtinfo}`; the per-item tables are in `results/plated_volume/tables/`.
* Baseline B = shipped `run_meal` defaults (pose refinement on, derived shell + hidden `frac`, view policy, revolution bowl model), `poses="arkit"` (drifted), `volume="auto"`, oracle names, `merge="none"` (item = GT instance). GT-mask arm: GT instance masks. SAM arm: C1 of `eval/seg_upgrade/arms.py` ("single food item", stock SAM 3, merge none), replayed from the d98b8a25 dump (`single_stock`). **B on SAM reproduces the seg-upgrade C1 dev number exactly (31.3 [27.3, 36.1], 552 items).**
* Metric: strict per-item APE (`eval.honest_metric.scene_rows`): a scored GT item without its own kept item counts 100 %. Median with scene-clustered bootstrap CI (10000, seed 0); change vs reference = paired scene-clustered bootstrap of the median difference.
* Run-level oracle letters (each is a real input to `run_meal`): **D** GT dish top envelope as the curved floor (`dish_fn`, as `eval.dish_study` arm gtdish); **P** GT camera poses, pose refinement off; **N** noise-free depth (`gt/depth_clean`), carve forced (the auto gate rejects sigma < 0.3 mm; control Bc = B with carve forced: +0.2 [+0.0, +1.3]); **S** shell 0 (`carve_shell_model=False, carve_shell_mm=0`: raw carved volume, no derived hull-offset correction, no hidden `frac`). Non-oracle opt-ins on B: Mn `--partition nearest`, H0 no hidden-volume model, E fuse/carve confidence >= 1.
* Post-hoc GT oracles (algebra on the item estimates, NOT inside run_meal; GT group = items whose GT surfaces are within 4 mm, union-find; with 3.2 items per plated scene that is almost always the whole scene, 1.09 groups per scene): **+Part** keep the group's estimated total, split it in GT proportions (isolates the allocation between items); **+Tot** set the group total to GT, split in the estimated proportions (isolates the total, incl. hidden/stacked volume). +Part+Tot = exact by construction. The in-pipeline GT-partition and GT-hidden-volume hooks were not built (per-voxel GT ownership would have to be wired into the carve); the algebraic versions bound the same two terms.
* Strata (overlapping): bowl / plate (container), stacked (footprint share under a neighbour >= 0.10), touching (GT touch >= 0.184, top tertile), isolated (touch < 0.040), small (GT <= 33.8 mL, lowest tercile). Cells show median APE (n).

## 1. One input at a time, GT masks (each on top of B)

| rung | median APE [95 % CI] | change vs B [CI] | % items < 10 | bowl (208) | plate (341) | stacked (305) | touching (185) | isolated (180) | small (188) |
|---|---|---|---|---|---|---|---|---|---|
| **B** | **25.5** [22.1, 28.4] | | 22 | 27.3 | 24.5 | 27.6 | 42.5 | 21.0 | 36.2 |
| D GT dish | 25.7 [22.5, 28.7] | +0.2 [-2.1, +2.3] | 23 | 33.2 | 23.4 | 30.1 | 47.7 | 19.1 | 39.6 |
| P GT poses | 25.7 [22.7, 29.1] | +0.2 [-1.5, +2.1] | 24 | 29.0 | 23.8 | 28.2 | 39.2 | 21.0 | 37.3 |
| N noise-free depth | 21.8 [19.7, 25.4] | -3.7 [-6.4, -0.2] | 26 | 28.0 | 19.2 | 25.7 | 36.3 | 19.2 | 31.3 |
| S shell 0 | 23.3 [21.4, 26.8] | -2.3 [-3.0, -0.1] | 24 | 26.8 | 22.2 | 25.7 | 40.9 | 21.2 | 38.0 |
| B + GT partition (group total kept) | 18.9 [15.3, 21.9] | -6.6 [-10.4, -3.3] | 27 | 23.2 | 17.7 | 19.2 | 19.7 | 17.6 | 21.9 |
| B + GT group total | 24.8 [21.0, 29.2] | -0.7 [-4.0, +3.3] | 26 | 33.8 | 22.2 | 27.1 | 36.4 | 22.5 | 43.8 |
| Mn partition nearest (non-oracle) | 26.7 [24.1, 29.2] | +1.2 [-0.3, +3.1] | 20 | 28.6 | 25.3 | 28.4 | 37.3 | 22.6 | 39.4 |
| H0 no hidden-volume model (non-oracle) | 24.0 [21.4, 26.7] | -1.5 [-3.1, +0.2] | 25 | 27.0 | 22.0 | 24.2 | 40.5 | 22.3 | 38.0 |
| E conf >= 1 (non-oracle) | 25.4 [21.3, 28.1] | -0.1 [-3.2, +2.3] | 26 | 31.2 | 21.4 | 27.2 | 39.5 | 21.1 | 37.3 |

The GT dish does nothing on this run_meal (it did before the bowl revolution model and dish floor: PLATED_RUNMEAL, v3, 62 -> 26 % on bowls). The dish ceiling the other agent's `--dish-subtract` can reach on run_meal is therefore about 0 pp at the median (bowls even get worse, +5.9, the shipped bowl model is as good as the GT envelope in median terms; CI of the all-item change [-2.1, +2.3]).

## 2. Cumulative (order D, P, N, S, then the post-hoc oracles)

| rung | median APE [95 % CI] | change vs B [CI] | % < 10 | bowl | plate | stacked | touching | isolated | small |
|---|---|---|---|---|---|---|---|---|---|
| B | 25.5 [22.1, 28.4] | | 22 | 27.3 | 24.5 | 27.6 | 42.5 | 21.0 | 36.2 |
| + D | 25.7 [22.5, 28.7] | +0.2 [-2.1, +2.3] | 23 | 33.2 | 23.4 | 30.1 | 47.7 | 19.1 | 39.6 |
| + P (DP) | 23.5 [20.9, 25.8] | -2.0 [-4.2, +0.6] | 26 | 30.5 | 20.8 | 26.9 | 42.1 | 17.1 | 34.6 |
| + N (DPN) | 17.9 [14.9, 20.0] | -7.6 [-11.0, -4.8] | 33 | 24.6 | 14.4 | 24.0 | 36.6 | 7.4 | 28.0 |
| + S (DPNS) | **16.3** [14.1, 18.8] | -9.2 [-12.0, -6.3] | 37 | 20.8 | 14.0 | 21.2 | 35.6 | 8.7 | 27.5 |
| + GT partition | **10.3** [8.9, 13.3] | -15.2 [-18.7, -11.7] | 50 | 16.2 | 8.9 | 10.6 | 9.7 | 9.8 | 11.4 |
| + GT group total (instead of partition) | 14.8 [12.4, 17.2] | -10.7 [-13.5, -7.6] | 39 | 19.1 | 12.3 | 17.0 | 28.9 | 11.4 | 31.0 |
| + partition + total | 0.0 (exact by construction) | | 97 | | | | | | |

Leave one out from DPNS (what is lost when one oracle is given back):

| rung | median APE | change vs DPNS [CI] |
|---|---|---|
| DPNS | 16.3 [14.1, 18.8] | |
| PNS (no D) | 20.9 [18.7, 23.4] | +4.6 [+2.6, +6.7] |
| DNS (no P) | 17.2 [15.1, 19.6] | +0.8 [-0.4, +2.1] |
| DPS (no N) | 23.4 [20.3, 26.8] | +7.1 [+4.1, +10.0] |
| DPN (no S) | 17.9 [14.9, 20.0] | +1.6 [-0.3, +2.7] |

(Row labels name the oracles that are ON: PNS = poses, noise-free depth, shell 0, no GT dish.) Reading: with the other oracles on, **dropping the GT dish costs +4.6, GT poses +0.8 (n.s.), noise-free depth +7.1, shell 0 +1.6**. Pose and depth are strongly coupled (P alone +0.2, DP -2.0, N alone -3.7, DPN -7.6): exact depth with drifted poses averages nothing out (same finding as the amodal-scene ablation), exact poses with noisy depth fix little. The dish matters only after the sensor terms are fixed (it is +0.2 alone but +4.6 in the leave-one-out), because the shell/hidden bias cancelled it before. Sum of the single oracle gains (-6.3) is far from the cumulative -9.2 and the order matters; read the cumulative and leave-one-out tables, not a "share of the gap".

Shell 0 only for small items (gate on the estimate of DPN, no GT; thresholds explored on dev, not frozen): est <= 15 mL -0.2, <= 30 mL -0.5, <= 60 mL -1.2 [-2.4, +0.2], <= 120 mL -2.4 [-3.2, -0.5] (all vs DPN 17.9; full shell 0 = -1.6). The "small items only" form has no support: the gain tracks how many items get shell 0, and the small stratum itself stays at 27-28 % (n = 188).

## 3. SAM 3 masks (C1), same four run-level rungs, 552 items (549 paired with the GT arm)

| rung | SAM median APE [CI] | change vs B | % < 10 | bowl | plate | stacked | touching | isolated | small | GT-mask same rung | mask term (SAM - GT, paired) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B | 31.3 [27.3, 36.1] | | 19 | 42.1 | 29.7 | 35.8 | 34.1 | 17.2 | 50.1 | 25.5 | +5.7 [+2.8, +9.6] |
| D | 31.0 [27.2, 34.8] | -0.3 [-3.8, +2.6] | 19 | 39.2 | 27.5 | 37.5 | | | 50.7 | 25.7 | +5.3 [+2.9, +8.8] |
| DPN | 20.3 [17.2, 23.6] | -11.1 [-15.2, -7.6] | 32 | 29.6 | 15.9 | 27.6 | | | 41.8 | 17.9 | +2.7 [+0.1, +5.1] |
| **DPNS** | **20.0** [17.4, 23.4] | -11.3 [-15.2, -7.7] | 32 | 26.8 | 16.9 | 25.0 | | | 41.0 | 16.3 | **+3.7 [+1.9, +6.1]** |

Blank cells: see `tables/sam_masks_tables.md` for all strata. 6.7-6.9 % of scored GT items have no kept item of their own under C1 (missed or merged, strict 100 %). The mask term is +5.7 at the baseline and +3.7 at the best run-level rung: masks cost 4-6 points, half of them from the 6.7 % items counted 100 %, and the term does not vanish when the sensor terms are fixed. The SAM arm has no post-hoc oracles (merged / split items do not map one-to-one to GT groups).

## 4. What gets to < 10 %

| point | GT masks | SAM 3 masks |
|---|---|---|
| shipped B | 25.5 | 31.3 |
| every run-level oracle (D, P, N, S) | 16.3 | 20.0 |
| + GT partition of the scene total | 10.3 [8.9, 13.3] | not measured (about 14 if the mask term stays +3.7) |
| + GT total as well | 0 by construction | |

Under GT masks the only route under 10 % in this ladder is **sensor terms fixed (P+N) and the split of volume between items fixed**; no single oracle, and not all four run-level oracles together, gets there. With SAM 3 masks even that leaves roughly 4 points. By stratum (DPNS+Part, GT masks): plates 8.9, touching 9.7 are below 10; bowls 16.2 stay above (bowl rim/wall term, small n of structure), small 11.4. Isolated items are already at 7-9 % once P+N are given, so the run-level floor for an item with no neighbour is below 10 %.

## 5. Achievable fixes without oracles, ranked (expected gains are judgement, bounded by the oracle rows, not measured)

1. **Allocation between touching items (largest remaining term, oracle -6.0 on top of DPNS, -6.6 on B).** `--partition nearest` as shipped does nothing at the median (Mn +1.2 [-0.3, +3.1]; bias closer, per-item neutral, PARTITION.md 9.8), so a rule is not enough. Concrete: the per-voxel learned separator of `pipeline/amodal_scene/separator.py` (partition error 4.0 vs 7.3 nearest-surface on v3 dev, AUC 0.99, but it did not hold on v3 test, 27.7 vs 16.8), retrained on `run_meal` output (cluster reruns of the 726 train scenes are in `rmlearn`) and gated by a visible-only classifier of the pair type (pile = overlap in plan view: nearest surface; side by side: columns, `results/amodal_scene/README.md` "Contact type"). Expected: capture 30-50 % of the oracle gap, -2 to -3 pp on GT masks; risk: it failed to generalize once.
2. **Sensor terms: noise and drift together (oracle DPN -7.6 on B, -7.1 for depth alone in the leave-one-out).** Concrete options, cheapest first: (a) make the carve margin and shell noise-aware per view instead of one sigma (the derived shell already has `sigma_hat`; add per-region sigma from view angle and range, `volume.carve_shell_model_ml` `pixel_spread` path); (b) temporal depth denoising before fusion (per-pixel multi-frame median after pose refinement; the synthetic noise is simulated, so the gain is only credible on the 5 mm / real noise sets); (c) PromptDA-style depth refinement (PLATED_RESEARCH proposal 2), 5-10 GPU-hours, untested here. Note the coupling: poses alone gave 0, so improve depth averaging and pose refinement together (the refiner's hold-out RMS 3.1 -> 1.9 mm leaves the drift term). Expected on GT masks: 3-4 pp of the 7.6 (half the oracle).
3. **Learned correction trained on `run_meal` output (PLATED_RESEARCH proposal 1, already built: RUNMEAL_LEARNED.md, SAM masks, 25.2 -> 17.2 % fresh held-out, -8 pp).** It is the only measured non-oracle fix of this size and absorbs part of items 1 and 2 (it learns the hidden-volume and shell biases), so the gains do not add. Use it as the last stage, trained on ladder-style rungs, and re-measure the ladder with it on. It needs the item name for most of the gain and is not validated on real scans.
4. **Smaller:** H0 (drop the `frac` hidden model) -1.5 [-3.1, +0.2] and shell 0 -2.3 [-3.0, -0.1] alone are not additive with the learned correction, are tuned on dev, and shell-0-for-small-only has no support (section 2): do not adopt. The GT dish term is about 0 (the other agent's dish work has ceiling ~0 pp at the median here; it matters again only after item 2). Masks: a +3.7 pp / 6.7 % missed term remains under SAM; the merge/split study (`--merge instance`) and the v6 verdict (C0 adopted, no mask change) are the place to attack it, not this study.

Honest conclusion: **< 10 % per-item median is not reachable with the realistic fixes listed.** Bounded estimate for the best non-oracle stack on GT masks: 25.5 -> about 14-17 (items 1 + 2 + 3, partly overlapping), and SAM 3 masks add 3-6 more. The < 10 % claim needs a hidden-shape model or a changed target (dish total or per class, PLATED_RESEARCH proposal 3) on top.

## Caveats and unverified

* Post-hoc oracles are algebra on estimates, with GT groups that are nearly whole scenes; the "touching" stratum is the one that moves most under +Part. They are not the in-pipeline oracle the brief named (GT partition / GT hidden volume inside the carve).
* The gate-based small-item shell numbers are explored on the evaluation scenes (selection optimism).
* One scene (s002054) failed N-rungs (numpy gradient error on a tiny cloud); 3 items dropped from the GT-arm common set. Item counts differ by 3 between the SAM (552) and GT (549) tables except where stated.
* The learned-correction and partition gains in section 5 are not measured on this ladder.
