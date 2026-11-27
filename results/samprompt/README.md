# SAM 3 prompting study: fewer multi-item 2D masks at the source (2026-11-12, dev only)

## Question
On plated scenes SAM 3 masks often span several touching foods (166 of 552 dev GT items end up merged with a differently named neighbour). Can prompting
(phrasing, thresholds, re-prompting inside oversized masks, a critic that triggers re-prompting) reduce multi-item masks before 3D?
Dev set: `lists/dev.txt`, 174 scenes, 552 scored items (sets gtrain, gval, v3train, v3val). 2D sweeps use a fixed random 40-scene subset
(`dev40.txt`, seed 0 shuffle of dev, first 40; 22 gtrain, 3 gval, 6 v3train, 9 v3val; 3194 (frame, item) pairs). Sealed v4 test/novel were never touched.

## Current prompt setup (baseline)
`foodscan.segment.segment_scan` image mode, per frame (resized to 1008 px), replayed from `eval.samlift_dump` (all detections kept at score >= 0.05):
- generic prompt `"food"`, kept at score >= 0.3 (`FOOD_THRESH`), up to 40 masks;
- one prompt per scene item name (the ORACLE names from gt instances.json, as in `runmeal_learned_run`), simplified to the last two words
  (`segment.simplify`, no table), kept at >= 0.2 (>= 0.3 for vague names such as meat/fruit/sauce);
- aux prompts plate/bowl/cup (class 254) and fork/knife/spoon/napkin/phone (class 253) at >= 0.3, prior -0.15 for containers;
- `refine_frame` carves name masks out of generic food masks and names the rest; the highest-scoring claimant owns each pixel (raw instance map).
Observed defect: dev names are hyphenated ("toast-with-strawberry-jam", "costco-salad-sushi-roll-2") and the last-two-words rule turns "mac and cheese" into
"and cheese". Name prompts alone find only 29 % of items (below), so the generic prompt does almost all the work.

## 2D metric (`pipeline/eval/samprompt_score.py`)
Per scene the raw per-frame instance maps `segment_scan` builds from a dump (before 3D linking; same maps as `samlift_rawcheck`) are compared with the GT 2D masks
(ids < 252). For every (frame, GT item with >= 300 visible px): dominant raw instance = the one holding most of the item.
- own: it holds >= 60 % of the item and >= 80 % of its GT-food pixels belong to the item; multi: covered but it also spans another item; missed: < 60 %.
- IoU of that instance with the item (0 if none); split = >= 2 instances each hold >= 25 % of the item (fragmentation guard).
- item level (`samlift_rawcheck.item_2d/class_2d`): clean_2d / merged_2d / partial / no_mask.
- CI: scene-clustered paired bootstrap (2000 resamples, seed 0) of the difference in the pooled own share vs the reference (`samprompt_table.py`).

## Step 2: variants, 2D metric on dev40 (all values %, IoU in 0-1)
Replay-level (no new SAM calls, `scripts/bouchet/samprompt_sweep.sh`):

| variant | own | multi | missed | IoU | split | own - base [95% CI] |
|---|---|---|---|---|---|---|
| base | 75.5 | 14.6 | 9.9 | 0.776 | 6.2 | - |
| food only (no name prompts) | 69.0 | 22.2 | 8.9 | 0.738 | 4.8 | -6.5 [-11.2, -2.9] |
| names only (no generic) | 29.3 | 2.3 | 68.4 | 0.291 | 1.3 | -46.2 [-54.3, -38.7] |
| food thr 0.2 | 76.5 | 14.9 | 8.7 | 0.787 | 6.9 | +0.9 [+0.3, +1.6] |
| food thr 0.5 | 71.8 | 13.8 | 14.4 | 0.736 | 4.1 | -3.7 [-5.7, -1.7] |
| name thr 0.4 | 72.5 | 18.0 | 9.5 | 0.758 | 5.6 | -3.0 [-5.4, -1.1] |
| food 0.5 + name 0.4 | 68.9 | 17.1 | 14.0 | 0.719 | 3.3 | -6.6 [-9.8, -3.8] |
| multi_name_cover 0.3 (existing refine_frame option) | 75.5 | 14.6 | 9.9 | 0.775 | 6.2 | -0.0 [-0.2, +0.1] |
| aux (plate/bowl/clutter) off | 75.5 | 14.6 | 9.9 | 0.776 | 6.2 | +0.0 (no effect on 2D) |

Name phrasing (new SAM calls via `samprompt_dump --variant phrase:MODE`; nat = hyphens/trailing digits cleaned, full = whole item name, sing = singular last word):
nat 76.6 / full 76.6 / sing 76.5 / fullsing 76.5 own, all about +1.1 [-0.1, +3.4] (not significant; nat and full coincide on these scenes).

Generic ("food") prompt replaced (key `food` := detections of TEXT; `alias` and `union` are CPU-only from the base dump):

| generic prompt | own | multi | missed | IoU | split | own - base [95% CI] |
|---|---|---|---|---|---|---|
| "food" (base) | 75.5 | 14.6 | 9.9 | 0.776 | 6.2 | - |
| "food item" (alias) | 79.7 | 12.3 | 8.0 | 0.803 | 6.2 | +4.2 [+2.0, +6.6] |
| "food" + "food item" union | 75.3 | 14.7 | 10.0 | 0.773 | 6.7 | -0.3 [-0.8, +0.2] |
| "food items" | 77.6 | 14.2 | 8.3 | 0.790 | 6.6 | +2.1 [+0.8, +3.5] |
| "piece of food" | 79.8 | 12.8 | 7.4 | 0.806 | 6.3 | +4.3 [+1.6, +7.2] |
| **"single food item"** | **81.6** | 11.7 | 6.8 | 0.817 | 6.4 | **+6.0 [+3.2, +9.2]** |
| "individual food item" | 79.2 | 14.1 | 6.7 | 0.802 | 5.6 | +3.7 [+1.6, +6.0] |
| "one food item" | 80.8 | 12.1 | 7.1 | 0.812 | 6.1 | +5.3 [+2.7, +8.2] |
| "single piece of food" | 81.3 | **9.0** | 9.6 | 0.815 | 6.2 | +5.8 [+2.4, +9.8] |
| "a single food" | 77.6 | 15.5 | 6.9 | 0.789 | 5.9 | +2.1 [+0.3, +4.1] |
| "different foods" | 70.4 | 18.4 | 11.3 | 0.725 | 5.4 | -5.2 [-8.7, -2.0] |

Thresholds on top of "single food item": food 0.15 / 0.2 / 0.4 / 0.5 give own 82.0 / 81.9 / 80.8 / 79.5 (+6.5 / +6.4 / +5.3 / +4.0 vs base); name 0.15 / 0.3: 81.6 / 80.7.
The low-threshold gains are small and were not carried into the replay (default flags only).

Re-prompting inside multi-item masks (`samprompt_dump --variant resplit`; accepted only if >= 2 pieces of >= 10 % of the mask cover >= 60 % of it): splitter `crop` =
the same text prompt on an upscaled bounding-box crop, clipped to the mask; `points_dt` / `points_col` = SAM 3 interactive point prompts at distance-transform peaks /
Lab 2-means seeds (other seeds as negatives). Trigger: `oracle` = GT multi label (an upper bound, not a result), `all`, or the learned critic.

| variant (base dump) | own | multi | missed | IoU | split | own - ref [95% CI] |
|---|---|---|---|---|---|---|
| oracle trigger, crop (base) | 77.5 | 10.7 | 11.8 | 0.783 | 7.6 | +2.0 [+0.5, +3.5] vs base |
| oracle, points_dt (base) | 76.6 | 12.6 | 10.8 | 0.780 | 6.6 | +1.1 [+0.1, +2.3] |
| oracle, points_col (base) | 77.8 | 11.8 | 10.4 | 0.784 | 6.5 | +2.3 [+0.7, +4.3] |
| all candidates, crop (base) | 76.9 | 10.1 | 13.1 | 0.780 | 7.9 | +1.4 [-0.5, +3.1] |
| critic trigger, crop (base) | 76.9 | 11.1 | 12.0 | 0.781 | 7.7 | +1.3 [-0.1, +2.9] |
| critic trigger, points_col (base) | 76.5 | 13.1 | 10.4 | 0.778 | 6.7 | +0.9 [+0.0, +2.0] |
| oracle, crop (on "single food item") | 81.6 | 9.6 | 8.8 | 0.816 | 8.0 | +6.1 vs base; +0.0 vs single |
| oracle, points_col (on "single food item") | 82.7 | 10.1 | 7.2 | 0.821 | 6.8 | +7.2 vs base; +1.1 vs single |
| critic, crop (on "single food item") | 80.8 | 10.3 | 8.9 | 0.812 | 8.0 | +5.3 (below "single food item" alone) |
| critic, points_col (on "single food item") | 81.5 | 11.0 | 7.5 | 0.816 | 6.9 | +6.0 (= "single food item" alone) |

Finding: splitting converts multi masks into misses/fragments (multi falls 14.6 to ~10-12, missed rises 9.9 to 10-13); even with the oracle trigger the net own gain
is 1-2 points on the base prompts and about 1 point on top of "single food item". Phrasing the generic prompt is the effective lever; re-prompting is not worth its complexity here.

## Step 3: critic for "this mask holds more than one food"
Label: a candidate detection (the ones `segment_scan` keeps) is multi if its mask holds >= 2 GT items (second >= 200 px and >= 15 % of the mask).
1. Learned (`samprompt_critic.py`): 24 hand-made features (area/shape, agreement of other detections, Lab 2-means bimodality and spatial coherence, interior edges,
   distance-transform peaks) + sklearn HistGradientBoosting. Trained on 150 synthetic TRAINING scenes not in dev/v4/fresh (`ctrain.txt`, new SAM dumps, 29,109
   candidates, 14 % multi); threshold 0.31 = best F1 of 5-fold scene-grouped out-of-fold predictions. Test = dev40 (6,318 candidates, 876 multi):
   AUC 0.934, AP 0.802, precision 0.82, recall 0.69, F1 0.75, accuracy 0.937 (food prompt: AUC 0.939 F1 0.80; name prompts: AUC 0.909 F1 0.53). CV on train: AUC 0.926, F1 0.71.
   Single-feature AUCs on dev40: area 0.68, distinct name masks inside 0.80, colour distance 0.72, DT peaks 0.58.
2. Open VLM (`samprompt_vlm.py`): Qwen2-VL-2B-Instruct, masked crop, "how many distinct foods", P(multi) = 1 - P("1") over digits 1-5; threshold 0.91 chosen on 30 training
   scenes. On 995 random dev40 candidates: AUC 0.824, F1 0.43 (precision 0.37, recall 0.51); the learned critic on the same candidates: AUC 0.952, F1 0.80.
   VLM not used as a trigger (clearly worse).
Caveat: the critic is trained on synthetic renders and tested on synthetic dev scenes; no real-photo check. Using it as the trigger did not improve 2D scores (above).

## Step 4: full dev replay through `run_meal` (default flags, same `code_dump` as the default run), 174 scenes, 552 items
Variants: `fs` = generic prompt "single food item"; `sp` = "single piece of food" (full dev dumps, `dump_dev_fs`, `dump_dev_sp`). Default = existing dump.

| | alone | merged, same name | merged, other name | unmatched | kept items | orphans |
|---|---|---|---|---|---|---|
| default | 329 | 48 | 166 | 9 | 449 | 29 |
| fs | 349 | 38 | 158 | 7 | 470 | 41 |
| sp | 344 | 38 | 161 | 9 | 469 | 42 |

Per-GT-item APE (paired, scene-clustered bootstrap difference of medians vs default, `samlift_report`):

| variant | convention D (matched only, n=542) median APE [change CI] | U100 (n=552) median APE [change CI] | isolated (n=147) | stacked (n=395) |
|---|---|---|---|---|
| default | 23.5 | 23.8 | 22.9 | 23.6 |
| fs | 23.1 [-0.4: -2.7, +1.5] | 23.6 [-0.2: -2.7, +1.5] | 20.3 [-2.6: -6.5, +0.6] | 23.6 [+0.0: -2.5, +2.7] |
| sp | 24.2 [+0.7: -1.6, +3.9] | 24.8 [+1.0: -1.6, +3.9] | 23.9 [+0.9: -3.8, +7.3] | 24.5 [+0.9: -1.9, +4.2] |

Per food class on the dish (n=230): default 41.0, fs 35.7 [-5.3: -14.0, +0.0], sp 39.0 [-2.0: -13.0, +5.0].
Full-dev 2D (174 scenes, 13,008 pairs): base own 76.8 / multi 15.7 / missed 7.5; fs 81.5 / 11.4 / 7.0 (+4.7 [+2.8, +6.7]); sp 81.0 / 9.5 / 9.5 (+4.2 [+1.9, +6.5]).

Reading: the 2D gain is real (own +4.7), the 3D gain is modest: 20 more items matched alone with "single food item" (329 to 349), cross-name merges 166 to 158, but no APE
difference is significant and orphans rise (29 to 41; more fragments). Cross-name merging is therefore mostly NOT fixed by prompting; 158 of 552 items remain merged with a
differently named neighbour, so the remaining cause is the 3D linker / lift and how touching masks are separated after SAM.

## Files
- code: `pipeline/eval/samprompt_{score,table,taxo,critic,dump,vlm}.py`, `pipeline/tests/test_samprompt.py` (8 tests); `scripts/bouchet/samprompt_{gpu,cpu}.sbatch`, `samprompt_sweep.sh`, `samprompt_variants.sh`.
  `samlift_dump.py` was NOT edited: the variant dumps live in the separate `samprompt_dump.py` (same dump format, same prompt keys, so `--sam-replay` and `samlift_run` replay them unchanged).
- cluster (not copied, see caveats): code `~/project_cpsc4900/cpsc4900_njl36/resume_samprompt/code`; dumps/scores/runs `/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/samprompt/`
  (`dump_*`, `s2d/*.json`, `s2d_dev/*.json`, `critic/{model.pkl,report.json,vlm.json}`, `runs/{default,fs,sp}`, `tables/{report.md,report_u100.md,taxo.md,lost_*}`).
  Lists: `resume_samprompt/lists/{dev,dev40,ctrain}.txt`. Qwen weights `resume_samprompt/hf`, extra libs (transformers) `resume_samprompt/pylib`.

## Commands (cluster; `R=resume_samprompt`, `S=scratch/.../samprompt`)
```
# critic training dumps (3 tasks, 1 h):   sbatch --array=0-2 --export=ALL,MOD=eval.samlift_dump,ARGS="--out $S/dump --list $R/lists/ctrain.txt --deadline-min 48 --seed ..." samprompt_gpu.sbatch   (job 33152849)
# 2D replay sweep:                         bash scripts/bouchet/samprompt_sweep.sh                      (jobs 33152190-33152198)
# variant dumps:                           bash scripts/bouchet/samprompt_variants.sh dev40.txt NAME "--variant food:single food item" ...
# 2D score:                                python -m eval.samprompt_score --dump D --list L --out J [--kw food_thresh=0.2]
# critic:                                  python -m eval.samprompt_critic build ... ; train --train X0+X1+X2 --test X_dev40.npz --out model.pkl   (builds 33155430-32, train 33157*)
# VLM:                                     python -m eval.samprompt_vlm --dump D --list dev40 --train-dump ... --model model.pkl   (job 33158639)
# full dev dumps:                          ARR=0-2 samprompt_variants.sh dev.txt dev_fs "--variant food:single food item" dev_sp "--variant food:single piece of food"  (33157570, 33157572)
# run_meal replay (default flags, code_dump): sbatch --array=0-15 --export=ALL,LIST=dev.txt,VARIANT=sp|fs,DUMP=...,OUT=$S/runs,CODE=$RS/code_dump samlift_run.sbatch   (33158681, 33162774)
# reports:  python -m eval.samlift_report --runs $S/runs --variants default,fs,sp --sets gtrain,gval,v3train,v3val [--unmatched100]; python -m eval.samprompt_taxo ...
```

## Caveats
- Dev set only, synthetic plated scenes with ORACLE item names; real phone scans and name prompts from a VLM were not tested. The 2D sweeps use 40 scenes (CIs shown).
- Variant choice ("single food item") was made on dev40 and then evaluated on all of dev (which includes dev40): the dev results are not an unbiased held-out estimate.
- sbatch `--export` splits on commas and mangles quotes; scoring jobs use space-separated `--kw key=value` and the critic trainer joins files with `+`.
- Oracle-trigger rows use GT and are bounds only.
- (Resolved) the scratch outputs listed above were later copied into this directory (716 KB, 58 files).

## Combo test: "single food item" dump x merge setting (full dev, 174 scenes, 552 items, default flags otherwise)
Added after the first write-up. `fsmn` = "single food item" dump + `--merge none`, `fsmsn` = same dump + `--merge samename` (new run_meal replays with the same `code_dump` as the default run,
jobs 33185242 and 33185258, `KW='{"merge":"none"|"samename"}'`); `mn` / `msn` = the default dump with those merge settings (existing runs `samlift/runs/mn`, `msn`). Overlap files for the strict
metric: `samlift_freed overlap` per variant (jobs 33185274-7 and fsmn/fsmsn), `$S/ov/<variant>`. Reports: `samlift_report --strict --ov` (tables/combo.md), `--unmatched100` (combo_u100.md),
`samprompt_taxo` (combo_taxo.md), `samprompt_strict_paired.py` (combo_strict_paired.md, per-GT-item paired).

| variant | alone | merged same / other name | unmatched | kept items | orphans |
|---|---|---|---|---|---|
| default | 329 | 48 / 166 | 9 | 449 | 29 |
| fs | 349 | 38 / 158 | 7 | 470 | 41 |
| mn | 463 | 42 / 37 | 10 | 633 | 132 |
| msn | 375 | 56 / 112 | 9 | 489 | 38 |
| fs+mn | 487 | 22 / 34 | 9 | 709 | 195 |
| fs+msn | 398 | 44 / 102 | 8 | 519 | 57 |

Median APE (%), paired per scored GT item, scene-clustered bootstrap, change vs default [95 % CI]:

| variant | OLD metric (proportional share of blob, unmatched = 100 %) | STRICT (one GT item per kept item, absorbed/unmatched = 100 %) | group-sum (kept item vs sum of owned GT, unowned = 100 %) | % GT missed |
|---|---|---|---|---|
| default | 23.8 | 44.2 | 23.8 | 23.9 |
| fs | 23.6 (-0.2 [-2.7, +1.5]) | 42.3 (-1.9 [-8.8, +3.4]) | 23.6 (-0.2 [-2.7, +1.5]) | 22.3 |
| mn | 27.8 (+4.0 [+0.4, +7.5]) | 34.3 (-9.9 [-18.2, -5.6]) | 27.8 (+4.0 [+0.4, +7.5]) | 9.2 |
| msn | 25.3 (+1.6 [-0.9, +3.8]) | 40.5 (-3.7 [-8.3, -0.8]) | 25.3 (+1.6 [-0.9, +3.8]) | 18.3 |
| fs+mn | 27.7 (+3.9 [+0.3, +7.7]) | 31.4 (-12.7 [-21.1, -7.8]) | 27.7 (+3.9 [+0.3, +7.7]) | 6.9 |
| fs+msn | 25.3 (+1.5 [-1.7, +4.4]) | 38.2 (-6.0 [-12.5, -1.3]) | 25.3 (+1.5 [-1.7, +4.4]) | 16.3 |

(The old-metric and group-sum columns coincide per GT item here because the group-sum view gives every GT item its group's error.) Reading: under the old metric the blob error is shared
back to its members, so freeing items (merge none) looks worse (+4 points); under the strict metric a merged blob only scores one member and the absorbed ones count as 100 %, so freeing
items is clearly better (-10 points; share of GT missed 23.9 % to 9.2 %). The "single food item" dump adds to this: fs+mn is the best strict result (31.4 %, 6.9 % missed), at the cost of
more kept items and orphans (195, 1569 mL). The prompt change alone is not significant under either metric. Strict medians are the pooled values from `samlift_report --strict`;
strict "predicted items only" medians are 27.6 (default) to 29.7 (mn), i.e. the items that do get a prediction are not better with merge none, there are just more of them.

Name-prompt truncation ("mac and cheese" to "and cheese"): it lives in `pipeline/foodscan/segment.py:92` (`simplify`: `" ".join(w[-2:]) if len(w) > 2`), not in the samprompt files, so it is not edited here.
My `samprompt_dump --variant phrase:full` (whole item name) showed no significant 2D change (+1.1 own [-0.1, +3.4]).
Copied small outputs: `results/samprompt/{s2d,s2d_dev,tables}` and `report.json`, `vlm.json` (54+ files, under 1 MB).
