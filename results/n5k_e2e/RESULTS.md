# Nutrition5k end-to-end plated calorie benchmark: results

2026-11-30 / 12-01, branch nov-checkpoint. Pre-registration `PREREG.md` (committed before any scoring, with amendments listed there; split lists frozen by sha256). Code `pipeline/eval/n5k_e2e.py`, `n5k_e2e_report.py`, `scripts/bouchet/n5k_e2e_gpu.sbatch`. Raw per-item geometry and per-dish scores in `test/`, `tune/`. Cluster code dir `~/project_cpsc4900/cpsc4900_njl36/n5k_e2e` (COMMIT file).

## Verdict

**The current zero-shot pipeline, run on one overhead RGB-D frame of real Nutrition5k dishes, has a median dish kcal error of 46.9 % (95 % CI 41.5 to 51.6; mean 75.2 %; n = 506 test dishes). The goal is < 10 %: the pipeline is 4.7x above it, and only 14 % of dishes land within 10 %.** On the literature's metric (MAE / mean GT) dish mass is 38.9 % and kcal 60.2 %, against 10.6-18.8 % mass for models trained in-domain on N5k (not comparable in kind: those models learn from thousands of N5k dishes, this is zero-shot).

The error is not mainly naming: correct ingredient names (oracle) do not help, GPT naming does not help significantly, and GPT kcal/g does not help. Mass (volume + segmentation + density) is the largest component, and a kcal/g floor of about 20 % remains even with true mass.

## Setup (see PREREG for the full spec)
N5k overhead RGB-D, official `depth_test_ids` = TEST (507 dishes, 506 scored), 100 TUNE dishes from `depth_train_ids`, TEST-G = 250-dish subset of TEST for the GPT arms. Single-view variant: Qwen3-VL-8B names (B0) -> SAM 3 C1 config ("single food item", merge none) -> per item height-map volume above a ring plane (envelope, hidden undersides included) -> `estimate_mass` kind rules + bulk density table -> L1 kcal/g -> sum per dish. B1 = gpt-6.2-sol names; B2 = B1 + gpt_assist kcal/g (3 largest items per dish, rest L1). ON = true N5k ingredient names as SAM prompts and lookup. V2 = container-aware volume (bowl surface; N5k-rig-specific). No training on N5k.

## Main table, TEST (506 dishes; kcal APE %, dish level; V1 = ring-plane envelope = primary)

| arm | kcal APE median [95 % CI] | kcal APE mean [CI] | kcal MAE/mean % | mass APE median | mass APE mean | mass MAE/mean % | kcal bias % | within 10 % | within 20 % | O-mass kcal med | O-kcalg kcal med |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **B0** | **46.9 [41.5, 51.6]** | 75.2 [65.5, 85.5] | 60.2 | 35.0 | 51.0 | 38.9 | +14.3 | 14 % | 26 % | 20.8 | 35.0 |
| ON (true names) | 51.0 [45.3, 58.3] | 84.3 [72.0, 99.7] | 63.2 | 35.6 | 53.8 | 40.6 | +25.7 | 13 % | 24 % | 20.6 | 35.6 |
| B0, V2 (container volume) | 47.8 [42.0, 53.1] | 74.4 [65.7, 84.1] | 59.7 | 37.3 | 51.8 | 40.2 | +19.7 | 14 % | 26 % | 20.8 | 37.3 |

Paired (dish bootstrap): ON minus B0 mean APE +9.1 [-0.7, +22.6], median +4.1 [-0.5, +10.2] (not better, if anything worse); V2 minus V1 mean -0.8 [-5.6, +2.4].

## GPT arms, TEST-G (249 dishes, B0 on the same dishes)

| arm | kcal APE median [CI] | kcal APE mean [CI] | kcal MAE/mean % | mass APE median | mass MAE/mean % | kcal bias % | within 10 % | O-mass | O-kcalg |
|---|---|---|---|---|---|---|---|---|---|
| B0 | 44.4 [38.5, 56.8] | 75.3 [63.0, 90.7] | 59.6 | 33.0 | 37.3 | +16.8 | 14 % | 20.3 | 33.0 |
| B1 (GPT names) | 45.8 [38.4, 53.9] | 67.4 [57.4, 78.9] | 58.4 | 32.2 | 39.6 | +9.2 | 16 % | 22.4 | 32.2 |
| B2 (B1 + GPT kcal/g) | 49.0 [42.2, 56.4] | 67.1 [58.5, 77.4] | 56.9 | 32.2 | 39.6 | +9.6 | 12 % | 21.9 | 32.2 |
| ON (true names) | 48.1 [40.1, 58.8] | 73.6 [62.3, 87.4] | 58.4 | 33.3 | 39.6 | +21.6 | 14 % | 20.2 | 33.3 |

Paired differences in kcal APE (dish bootstrap, decision rule = mean-APE CI excludes 0): B1 minus B0 mean -7.8 [-20.2, +2.8], median +1.4 [-8.5, +7.2]; B2 minus B1 mean -0.3 [-5.5, +5.1], median +3.2 [-1.9, +8.7]; B2 minus B0 mean -8.2 [-20.2, +2.0]. **No GPT arm improves on its predecessor by the pre-registered rule.** B1 and B2 lower the mean (fewer huge errors, bias +17 -> +9 %) but not the median, and the CIs include 0. B2 assist: 667 of 680 requested items returned (594 with a usable pick, 73 fell back to L1).

## Stage decomposition (the oracle arms, median dish kcal APE, TEST)

| what is made perfect | median kcal APE | reading |
|---|---|---|
| nothing (B0) | 46.9 | |
| mass (true dish mass x our mass-weighted kcal/g) | 20.8 | remaining error = kcal/g and composition |
| kcal/g (our mass x true dish kcal/g) | 35.0 | remaining error = mass (volume, segmentation, density); equals mass APE by construction |
| names (ON), nothing else | 51.0 | no gain |
| names + true mass (ON O-mass) | 20.6 | the kcal/g floor does not go away with correct names |
| names + true kcal/g (ON O-kcalg) | 35.6 | the mass floor does not go away with correct names |

Mass is the larger share (making it perfect removes 26 points, making kcal/g perfect removes 12), and neither alone gets near 10 %. Perfect names change neither floor, so naming as such is not the bottleneck on this data. The kcal/g floor of about 20 % with correct names most likely comes from assigning one kcal/g per segment on mixed dishes (the segments do not align with the ingredient mix, and the oracle's mass fractions come from the predicted segments), not from the lookup table; this is an inference, not separately measured.

Where the mass error sits (diagnostics, B0 TEST): mass is overestimated on average (+10 % total, mass ratio pred/true mean 1.23 bowls, 1.31 plates; median APE 35.5 % bowls, 34.1 % plates, 225 bowl dishes of 506). SAM 3 with the generic prompt gives 18.6 items per dish (N5k dishes have about 3 ingredients), 574 items have zero volume (no points above the ring plane), and 17 % of the predicted mass sits in unnamed "food" items priced with the generic density and kcal/g. Over-segmentation and unnamed items are therefore a visible mass-side problem. Volume versus density cannot be separated here (no ground-truth masks or per-item mass), but since ON (correct names, hence correct density kinds) does not reduce mass error (35.0 -> 35.6), density-by-name is unlikely to be the main part.

## Sanity check (TUNE, 100 dishes)
B0 kcal APE median 52.5 %, mass MAE/mean 37.5 %; the earlier README (`results/n5k`) had 43-50 % for plane-based single-frame volume with one density and 26-37 % with oracle names and 2D area, so this is consistent and a trained in-domain model (10.6-18.8 %) is 2-3x better on mass. B2 on the first 30 TUNE dishes (5 items per dish): median kcal APE 41.1 vs B1 48.0 and B0 56.2 (n = 30, noisy; it did not carry over to TEST-G, where B2 is 49.0 vs B1 45.8). No pipeline constant was changed on TUNE.

## Distance from < 10 % and the top 3 levers (by measured contribution)

Median dish kcal error is 46.9 %; < 10 % needs a 4.7x reduction. Even with perfect mass the median is 20.8 %, and with perfect kcal/g 35.0 %, so both stages must improve; no single oracle gets under 10 %.
1. **Mass from one view (volume + segmentation + density): worth up to 26 points** (46.9 -> 20.8 with true mass). Concretely: fewer, correct instances (18.6 items per dish, 17 % of mass unnamed), no zero-volume items, and a volume that sees under food and into bowls (the orbit pipeline's carving, which a single frame cannot do). Container-aware volume (V2) did not help (-0.8, CI includes 0), so bowl handling by itself is not the fix.
2. **kcal/g and dish composition: worth up to 12 points** (46.9 -> 35.0 with true kcal/g), and about 20 % remains with true mass even when names are correct. The kcal/g error is about how the dish's segments are priced, not the name lookup. GPT's FNDDS pick (B2) did not reduce it (B2 minus B1 -0.3 mean, +3.2 median, CIs include 0).
3. **Naming: no measurable lever here.** GPT names (B1) -7.8 mean [-20.2, +2.8], oracle names +9.1 [-0.7, +22.6]. The oracle result says that even perfect naming does not reduce the error in this pipeline; fixing mass and composition comes first.

## What this does NOT show
- One overhead RGB-D frame from a fixed rig, not the iPhone orbit scan the product uses. Volume here is an envelope from a height map: hidden undersides and bowl interiors are guesses, and the orbit steps (TSDF fusion, carving, pose refinement, the learned plated-volume correction) are not applied. The orbit pipeline's results on plated scenes (BEST_RESULTS) cannot be inferred from these numbers.
- The N5k cafeteria domain (trays and bowls on a scale, ingredient-level kcal ground truth derived from a table, not calorimetry); camera intrinsics derived from the paper (f = 465 px), not published.
- No ground-truth masks: mask error is entangled with volume error; the V1 / V2 volume methods and the item filter (150 px) are my adapter, not tuned pipeline constants.
- GPT arms on 249 of 506 dishes only (cost), 3 items per dish for B2; TEST-G B0 differs slightly from full-TEST B0. CIs on the GPT differences are wide (about +/- 10 points); small GPT effects cannot be excluded, large ones can.
- Zero-shot on N5k, but gpt-6.x may know public datasets (possible contamination, not controlled). One prompt, once, effort medium.
- One dish excluded (GT kcal 0).

## Cost and resources
GPU: three H200 jobs, 35278829 (failed on a missing open3d import in the vLLM env, 1:28), 35280242 (TUNE, 7:47), 35282362 (TEST, 15:07): 0.41 GPU-h total (cap 2). OpenAI (gpt-6.2-sol, assumed $10 / $40 per MTok in / out, true prices unknown): names $4.54 (TUNE 100 + TEST-G 250), TUNE assist $2.69 (132 items), TEST-G assist $14.16 (667 items) = about $21.4 of the $25 cap. Sent from the laptop (the key on the cluster has expired); frames (28 MB JPEG) and item crops (about 3 MB each stage) were exported on the cluster and removed locally afterwards. Data: overhead RGB-D already on Bouchet (3.0 GB, 3,489 dishes with both rgb and depth); the earlier download failure noted in memory was already resolved, no download was run this session.
