# Protocol: learned per-item volume estimator on synthetic plated scenes

Written before any training and before any new scene had finished rendering (only generator timing tests had been submitted). Later sections marked MEASURED are filled in afterwards; the rules are not edited after the first model is trained. Anything changed afterwards goes into a dated "Amendments" list at the end, never in place.

## 1. Data and splits

Splits are by mesh asset (`pipeline/synth_learn/assets.py`, source `data/synth/splits_nv.json`, rule `synth/manifest.split_pool`):

| pool | meshes | used by |
|---|---|---|
| TRAIN_ASSETS | 77 (v3 train scenes use 60) | new train-fold scenes, v3 train |
| VAL_ASSETS | 10 (v3 val scenes use 8) | new val-fold scenes, v3 val |
| TEST_POOL_ASSETS | 10 (v3 test uses 7, v4 test all 10) | v3 test, v4 test. Never generated for training |
| NOVEL_POOL_ASSETS | 8 meshes of 5 held-out categories | v3 novel (4 used), v4 novel (7 used). Never generated for training |

`assert_disjoint()` enforces pairwise disjointness; `synth_learn/check_scenes.py` reads the `gt.json` asset ids of every generated scene root and fails on any test / novel / wrong-fold mesh. It must pass on every training root before a model is fit (result recorded in GEN.md). Containers and clutter assets are shared by all splits (not food, not scored).

New scenes (GEN.md): same generator and scan simulation as v3/v4 (`synth.batch --preset hard --physics mpm`, 24 views, spp 64, hard drift / lidar noise preset), seed 2, scene indices from 2000 (v3 uses seed 0 / indices 0-299, v4 seed 1 / 1000-1079; rng stream is `[seed, index]`, so no overlap).

Train / val folds inside the new pool, fixed rule (`synth_learn/fold.py`): scenes come in blocks of 10 consecutive indices; block b is val iff `sha1("synthlearn-fold-v1:<b>") mod 8 == 0`. Val-fold scenes draw food meshes only from VAL_ASSETS (`--split val`), train-fold scenes only from TRAIN_ASSETS (`--split train`); procedural pieces / toppings / leaves are unrestricted in both. So the val fold is mesh-disjoint from the train fold; it is NOT generator-disjoint (procedural kinds share generators and parameter ranges). Existing v3 train / val scenes (240 / 30) may be added to the train / val folds respectively (same pools); the fold rule above applies only to new blocks. The fold of a scene is never changed after generation. Model selection (epochs, architecture, hyperparameters, thresholds, class gate) uses the val fold only; cross-validation inside the train fold is by block, grouped by scene.

## 2. Evaluation sets (one-shot)

1. **v4 test** (`$PROJ/data/synth/nvpilot_v4_test/test`, 50 scenes, 175 scored items, 10 test-pool meshes): one-shot test of the frozen model. Scored once, after the model, features, class gate and all hyperparameters are frozen (checkpoint sha256 and config hash written to a file first).
2. **v3 test** (`nvpilot_v3/test`, 20 scenes) and v3 val+test as used in earlier reports: optional second one-shot, reported separately; v3 test is contaminated by earlier design decisions of other agents (SYNTH_HIDDEN s.1), so it never decides anything.
3. **v4 novel** (`$PROJ/data/synth/nvpilot_v4_test/novel`, 30 scenes, 7 meshes, 5 held-out categories: costco cucumber sushi roll, costco salad sushi roll, tuna rice ball, half shrimp salad roll, pork feet): category-disjoint one-shot. Same freeze rule.
4. No tuning on any test set. Test numbers are not used to choose between variants; if several variants are trained, the one reported on test is the one with the best val-fold score under the rule fixed beforehand (median APE on val fold, ties broken by the simpler model), and all variants are listed with val scores.
5. Contamination rule: if a frozen model is evaluated on v4 test (or novel) more than once for any reason (bug fix, re-run after a code change), the second look is declared a view: the report states how many looks happened and the first-look number is the headline; if any model change follows a look, v4 test is labelled contaminated for that model and the claim moves to a freshly generated test set (seed 3, indices 3000+, TEST_POOL meshes) generated before looking again.

## 3. Targets, metrics, what the model sees

* GT = shipped `volume_ml` of `gt.json` (solid volume). Leafy items (`source == procedural_leaves`) are additionally reported against `volume_envelope_ml` as a labelled alternative (the shipped solid is a 0.6 mm cloth sheet, envelope / solid median 11.3x). No headline is redefined. The model may be trained on log volume; training target choice is made on val fold.
* Metric: median APE = median |est / GT - 1| per item, plus median signed error, mean APE, share within 5 / 10 %. CIs: paired scene-clustered bootstrap (10000 resamples, seed 0) of the change versus the shipped default pipeline estimate on the same items. Item set = items the harness scores (GT volume > 1 mL, on the dish, survives the 50-point filter).
* Baselines in every table: shipped default (harness: drift poses, GT dish support, GT masks, shell 0.7), the full stack of SYNTH_STACK.md (23.9 % on v4 solid GT, as reported, not re-run for selection), and the frozen v3-trained amodal U-Net (28.4 %).
* Inputs: only quantities available to the real pipeline from a scan and its masks (fused depth / height map, item footprint, neighbour heights, pipeline base volume estimate). GT surfaces, GT poses and clean depth are never inputs. Harness oracles already inside the 32 % default (GT dish support, GT instance masks, GT names, 24-view stride 1) remain, and are stated next to every number.
* Class information: item `kind` (rigid mesh / soft pile or piece / leaf / topping-sauce / in-container fill) is derived from the item name or the generator source (name-level information the real pipeline has from the VLM). Primary model gets kind; a **no-class ablation** is trained and scored the same way. If kind is derived from the generator `source` field, that is oracle class information and is labelled as such; a name-derived version is reported next to it.
* Training data comes only from scans rendered with the same simulation as v4, so reported performance is for that simulation. No claim is made about real scans from these numbers.

## 4. Residual leakage (stated, not removable)

* Meshes are disjoint (train 77 / val 10 / test 10 / novel 8), but procedural kinds carry no asset id and share generators and parameter ranges across all splits: 374 of 816 (46 %) of v3 train items and 103 of 185 (56 %) of v4 test items are procedural pieces / toppings / leaves (soft pieces, toppings, leaves from the same MPM / cloth generators). A model can learn the generator's shape statistics and these transfer to v4 for free. Held-out generalisation to new generators is measured only by v4 novel (category-disjoint meshes; its procedural items still share generators).
* v4 test shares its 10-model test pool with v3 test (7 of 10 were seen by earlier design decisions) and the old harness diagnostics already looked at v4; the new model's design must not use them. Dish / container assets, HDRIs, tabletop textures, Nutrition5k meal compositions, the camera / drift / lidar simulation are shared by all splits.
* Fold leakage: val-fold scenes share procedural generators with train-fold scenes, so val scores are optimistic with respect to new generators.

## 5. Order of work (fixed)

1. Generate scenes (GEN.md); run `check_scenes.py` on every training root.
2. Fit features / models on the train fold; select on the val fold; write the frozen config (hash, checkpoint sha256) to `results/error_budget/synth_learn/FROZEN.md`.
3. Score v4 test once, then v4 novel once, then optionally v3 test; write the numbers verbatim.

## 6. Measured specifics

(To be filled: number of scenes / items per fold, kind counts, per-scene cost, check_scenes results, frozen model hash. See GEN.md.)

## Amendments

(none yet)
