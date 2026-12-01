> 2026-11-30 update: the adopted checkpoint is now the timing-free `stack_sam_v2.pkl` (see ADOPTED_STACK.md). This file documents the v1 freeze that v7 was run on.

# Frozen plated-volume stack (candidate for the ONE v7h look) 2026-11-30

Protocol: `STACK_PREREG.md` (committed before any run, 8764833e). Nothing was tuned after a TEST number. v7 was not opened; only metadata checks ran. Synthetic only.

## The stack (R1 = ADOPT the learned correction)
C1 segmentation + learned correction, oracle names, poses `arkit`, `volume=auto`, every other run_meal default, WITHOUT `--dish-subtract` (no adoption reported by the dish track at freeze; a checkpoint trained without it must not be run with it) and without `--partition nearest` / shell tweaks (excluded in the prereg).

```
python -m foodscan.run_meal SCAN --names <oracle names> --poses arkit --segment --generic-prompt "single food item" --merge none \
    --learned-correction results/plated_volume/frozen/stack_sam.pkl --out result.json
# main path: foodscan.main with SETTINGS["plated_stack"]=True or --plated-stack (same settings; PLATED_STACK)
```
(Cluster replay equivalent used for all numbers: `eval.samlift_run --variant sam --kw '{"seg_mode":"image","linker":"covote","merge":"none","partition":"columns"}'` on the `single_stock` dump. Live vs replay checked on 3 scenes, `stack/smoke.json`: item volumes identical to 0.1 mL.)

| item | value |
|---|---|
| checkpoint | `results/plated_volume/frozen/stack_sam.pkl`, sha256 `3c4b7ecd96396b9d09ac527d1ca7c2b3107bf2a5d823d584d32235fc171e25f4` (6.3 MB; trained on all 820 pool scenes, 656 with >= 2 kept items, 2354 rows, C1 SAM masks) |
| code that produced the training runs and the checkpoint | commit `8764833e1e98b2718d97a3fa31e0ad71715723c1` (deployed `$PROJ/stack/code_8764833e`, COMMIT file) |
| pipeline fingerprint in the checkpoint | `ab7f57618149e1c5e6cdc796c086734dd60e01ce404fd2e6d925c2ae37f72698` (`synth_learn.rm_features.pipeline_fingerprint`, hashes `foodscan/*.py` less FINGERPRINT_SKIP) |
| no-name variant | inside the same pickle (`item_noname`), not used by the flag |

**RESOLVED 2026-11-30 (see `ADOPTED_STACK.md`: skip list + verified alias, no --force).** Original caveat: At repo HEAD `4f835ca7` the fingerprint is `57c9bd42...`, not `ab7f5761...`: another track added `foodscan/multisource.py` and edited `density_table.py` / `matching.py` (opt-in multi-source density levels, default path unchanged by reading). `apply_learned` therefore REFUSES (VersionMismatch) on a HEAD deployment. Deploy the v7 run from a tree whose foodscan fingerprint equals `ab7f5761...` (the foodscan files of 8764833e), or add `multisource.py` to `FINGERPRINT_SKIP` after confirming the default path does not use it, in the freeze commit and say so. Do not pass `--force` silently. The sha256 and fingerprint are recorded in `stack/final_frozen_pkl/FROZEN.json`.

## Data checks
- Pool: 820 scenes (train 589 + val 57 + dev 174), both mask arms 820/820, 0 errors. Split (`stack/split.json`): TUNE 433 scenes, TEST 387 scenes (fold 4 of 5, groups = mesh asset or procedural name; 131 groups, 29 in the TEST fold); 35 % of the TEST scored items have a group unseen in TUNE, the rest are items of groups that also occur in TUNE (TEST is NOT fully group-disjoint; it is scene-disjoint and disjoint in the 29 fold groups).
- **v7 overlap (`stack/overlap.json`, metadata only): clean.** 83 pool assets; 0 overlap with the 8 v7 novel meshes (nv3d 36, 37, 52, 66, 82, 83, 84, 85) and 0 with the v5/v6 test-pool meshes; pool seeds {0, 2} (v7 seed 7 absent); scene indices 0-2599, none in v7 8000-8119, v6 7000-7149, v5 5000-5149. The old `model_sam.pkl` (8c968861...) is not used.

## Dev numbers
Metric: per-item strict median APE (unmatched GT items = 100 %, `rm_pipeline` convention, 95 % CI scene-clustered bootstrap, 10 000 draws) and dish-total median APE over scenes (sum of the item volumes; the corrected arm sums the corrected items). Source tables: `stack/test/fresh/model_*__runmeal_*/{items,scene_total}.csv`, `stack/tune/sel/`, `stack/final/sel/`.

**TEST (one look, `stack/test/looks.log`), models trained on TUNE only (433 scenes):**

| run_meal masks | arm | per item strict | change vs uncorrected | dish total (387 scenes) | change |
|---|---|---|---|---|---|
| C1 SAM (n 1495 items) | C1 | 30.7 [28.3, 33.8] | | 16.3 [14.3, 17.9] | |
| C1 SAM | C1 + learned (SAM-trained, name-aware) | **24.2 [22.1, 25.8]** | -6.5 [-9.3, -4.6] | **11.1 [10.0, 13.4]** | -5.1 [-6.7, -2.6] |
| C1 SAM | C1 + learned, no name | 24.3 [22.5, 26.4] | -6.4 [-9.0, -4.3] | | |
| C1 SAM | C1 + learned (GT-mask-trained) | 25.1 [22.7, 27.2] | -5.6 [-8.4, -3.7] | 12.2 [10.5, 13.6] | -4.1 [-6.0, -1.9] |
| GT masks (n 1618) | uncorrected | 29.6 [27.1, 31.5] | | 16.6 [14.6, 18.1] | |
| GT masks | + learned (GT-mask-trained) | **19.4 [17.9, 21.0]** | -10.2 [-11.9, -8.0] | **9.7 [8.8, 10.9]** | -6.9 [-8.4, -4.8] |
| GT masks | + learned (SAM-trained) | 24.0 [21.9, 25.5] | -5.6 [-7.8, -3.6] | 10.5 [9.2, 11.6] | -6.1 [-7.8, -3.9] |
| GT masks | + learned, GT-trained, no name | 25.1 [23.5, 27.2] | -4.5 [-6.2, -2.2] | | |

The dish-total alternative models (scene-level GBM) are worse than the sum of corrected items on TEST in every arm (e.g. SAM masks 13.0 against 11.1): the sum is the one used.

**TUNE, out-of-fold (strict scene + asset folds inside TUNE, `stack/decision.json`), rule R1 on C1 SAM masks:** per item 29.4 -> 25.4, change -4.1 [-7.0, -1.4] (CI upper < 0: pass); dish total (scenes with >= 2 items, 323) 19.0 -> 16.0, -3.0 pp (not worse by > 1.0: pass). GT masks, GT-trained: 28.5 -> 20.4 per item (-8.1 [-11.1, -4.7]); dish 18.3 -> 13.4.

**Final retrain on all 820, pooled out-of-fold (strict folds; secondary view, the checkpoint is the frozen one):** C1 SAM per item 30.9 [29.4, 33.1] -> 23.2 [22.0, 24.8] (-7.8 [-9.6, -6.2]), no-name 25.5; dish total (656 scenes with >= 2 items) 18.0 -> 13.9 [12.7, 15.1]. GT masks GT-trained: 29.8 -> 19.5 per item, dish 17.9 -> 10.4.

## Predicted v7 numbers (SAM C1 masks, this stack, oracle names)
Per-item strict median **about 24 % (TEST 24.2 [22.1, 25.8]; pooled OOF 23.2 [22.0, 24.8])** against 30.7 uncorrected C1; dish-total median **about 11-14 % (TEST 11.1 [10.0, 13.4]; pooled OOF 13.9 [12.7, 15.1])** against 16.3-18.0. The < 10 % per-item claim is NOT expected to hold (CI lower ends are above 20 %). Direction of the biases on v7: v7 uses 8 novel meshes (4 pork feet, sushi / rice rolls) and generators unseen in training, so the correction may help less than on TEST (earlier novel-pool result: 20.8 -> 17.2, not significant); TEST models used half the pool, so the frozen checkpoint may be slightly better. These are dev estimates with the stated grouping optimism, not a forecast with guaranteed coverage; the v7 CI at N = 120 is about +-5 points.

## Caveats
Oracle names (no-name arm costs about 0.1 pp here on SAM masks: the gain is not mainly the name on this set, unlike RUNMEAL_LEARNED); strict-metric convention is `rm_match` (close to, not identical with, `eval.honest_metric`); correction needs >= 2 kept items; `volume_envelope_ml` unchanged; no real-scan validation; dish-subtract slot empty (frozen without).
