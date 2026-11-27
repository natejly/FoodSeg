# SAM 3 LoRA training and dev iterations (Task 4, started 2026-11-27)

Pre-registration: `PREREG.md` (Amendments 1 to 6). Tooling and what the community loop lacks: `SMOKE.md`. Stock dev baseline: `BASELINE.md` (strict median APE 31.3 [27.3, 36.1], 6.9 % missed).
Code: `pipeline/eval/sam3_lora/train.py` (+ `train_config.yaml`), `scripts/bouchet/sam3_lora_train.sbatch`, `sam3_lora_bf16check.sbatch`; eval harness unchanged in substance, `sam3_lora_eval.sbatch` now keeps one output root per eval commit / candidate.
Cluster root `$PROJ/sam3_lora/` (`PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36`): `traincode/` (training code, rsync), `code/` (DEPLOYED EVAL TREE, `git archive` of the eval commit, `COMMIT` file), `data/train_all` (COCO of all 589 train scenes, 24 frames each), `runs/<run>/` (adapters, logs, resume state), scratch `/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/sam3_lora/{e2,e2c}/` (eval outputs).
Budget: about 100 GPU-hours and 10 training runs in total (PREREG section 10); 0.6 GPU-h already used (stock dev dump of Task 3, which does not pair with anything from here on, PREREG Amendment 6).

## Fixed for all runs

- Eval commit (deployed tree `$PROJ/sam3_lora/code`, kept fixed across all dev iterations): **`60f38ba63b9f17324f88e740b724814ea0974f43`**. Tree = `git archive` of exactly that commit. Stock arm re-dumped at this commit (job below) and paired with every candidate. Eval-affecting files (everything except `eval/sam3_lora/train.py`, its config and test, the train/bf16check sbatch) must not change after this commit; if they must, stock is re-dumped.
- Data: `splits/train.txt` (589 scenes, 24 frames each = 14,136 images) through `convert.scene_to_records` (prompts exactly as inference sends them: generic "single food item", every oracle item name via `segment.prompt_names`, the container kind) and `write_coco`; community `COCOSegmentDataset` (one query per prompt, plus 2 sampled cross-prompt negatives and 3 generic out-of-domain negatives per image, as in SMOKE.md). Images are squashed to 1008 x 1008 by the loader, as SAM 3's processor does at inference.
- LoRA: rank 16, alpha 32, dropout 0, on vision encoder + DETR encoder + DETR decoder + mask head (10.96 M trainable parameters), text and geometry encoders frozen (the smoke config). SDPA patch of `MultiheadAttentionLoRA` always applied (the only patch state SMOKE.md validated).
- Optimiser: AdamW, weight decay 0.01, micro-batch 2 images, gradient accumulation (default 4, so 8 images per step), linear warmup 5 % then cosine to 5 % of the peak LR, gradient clipping 1.0.
- Selection: val fold of PREREG Amendment 6(4) only (57 scenes, every 4th frame, pooled own share, ties within 0.5 points broken by lower multi share, patience 3). Across runs, the config is chosen by the same rule on the runs' best-checkpoint val numbers; dev never selects.

## Changes to the community loop (all in `train.py`, none in the clone)

1. Own loop replacing the community one: gradient accumulation, LR warmup + cosine, gradient clipping, resume with exact data position (`resume.pt`: adapter, AdamW state, step / epoch / micro-batch position, best-so-far, patience counter).
2. Optional bf16 autocast around the model forward only; the matcher and all losses run in fp32 (output tensors cast in place). Enabled only after the bf16 check below.
3. Validation inside the loop with the Amendment 6(4) metric (adapter saved, loaded through the production `Sam3ImageBackend(lora_ckpt=...)`, dumped on shadow val scenes, `samprompt_score`), early stopping, best-adapter copy `adapter_best.pt`, adapter files `{"alpha","rank","state"}` loadable by `foodscan.segment.load_adapter`.
4. Data: `train.py prep` converts all train scenes once; each run filters that COCO to its scene / frame subset (symlinks), so subsets are deterministic (every n-th scene of `train.txt`).

## Run plan (written before any training run; GPU-hours are estimates, actuals below)

Step time: 3.02 s per micro-batch of 2 images in fp32 (SMOKE.md); bf16 assumed about 1.7x faster, to be measured. One epoch of all 14,136 images = 7,068 micro-batches: about 5.9 GPU-h in fp32, about 3.5 GPU-h in bf16. Validation: 342 frames x about 25 prompts, estimated 4 to 6 minutes per evaluation.

| run | purpose | subset / epochs | est. GPU-h |
|---|---|---|---|
| R0 | bf16 check: 40 identical steps fp32 vs bf16 (loss behaviour, speed, memory), validation path smoke test, SMOKE merged-adapter check on the bf16 adapter | 30 scenes, 40 steps x2 | 0.5 |
| R1 pilot | does the adapter move merge / missed shares the right way on val and dev | 150 scenes (3,600 images), 2 epochs, val every 225 steps | <= 3 |
| R2 | main config: all four LoRA groups, rank 16, lr 2e-4 | all 589 scenes, 2 epochs (about 7 GPU-h bf16) | 8 |
| R3 | LR / rank variant chosen from R1 and R2 curves (val only) | all scenes, 2 epochs | 8 |
| R4 | second variant (e.g. mask head + DETR only, no vision encoder, if R2 shows backbone drift) | all scenes, 2 epochs | 8 |
| R5 | longer schedule of the best config, if val still improving at the end | all scenes, 3 to 4 epochs | 14 |
| dev evals | stock re-dump (once) + one LoRA dump per candidate, 0.6 GPU-h each, CPU replay extra | 1 + 4 | 3 |
| reserve | reruns after a failure, one extra variant | | 20 |
| **total** | up to 6 runs of 10 allowed | | about 65 of 100 |

If a run would push the cumulative total past 100 GPU-h, or the pilot / bf16 estimates break this table by more than 25 %, work stops and is reported.

## Log (actuals; the plan above was overtaken by measured speeds: bf16 at micro-batch 1 costs about 0.5 s per image, so one epoch of all 14,136 images is about 2 GPU-h, not 3.5)

### Stock arm re-dump at the eval commit (PREREG Amendment 6, point 2)

Eval commit `60f38ba6`; dump job 34850635 (gpu_rtx6000, 32 min 23 s = **0.54 GPU-h**, 174 scenes), run replay 34853508 (CPU array, 174 ok), score 34855340 (CPU). Outputs `/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/sam3_lora/e2/` (`stock/dev/dump`, `dev/{runs,ov,out}`). Result in the dev table below.

### R0: bf16 check (jobs 34853131 and 34853506 failed, 34853858 completed; gpu_devel H200, about 0.45 GPU-h incl. the failures)

- 34853131: `train_config.yaml` had not been committed (config path missing). 34853506: fp32 at micro-batch 2 ran out of memory on the 140 GB H200 (133 GB in use, allocation of 8 GiB in the mask-head group norm): the real prompt sets (names of up to 10 items, plus generic, container and 5 negatives per image) make the mask head, which runs per prompt at high resolution, far larger than the smoke batch. All runs therefore use **micro-batch 1** and gradient accumulation 8.
- 34853858: 40 optimizer steps (micro-batch 1, accum 4, 30 scenes, seed 0, identical data order) in fp32 and in bf16 autocast (model forward only, losses in fp32):

| | fp32 | bf16 autocast |
|---|---|---|
| total loss, mean of steps 1-10 / 31-40 | 34.4 / 19.0 | 34.7 / 19.8 |
| mask terms (mask + dice + o2m), steps 1-10 / 31-40 | 0.946 / 0.562 | 0.963 / 0.608 |
| median grad norm (before clipping 1.0) | 203 | 213 |
| seconds per optimizer step (4 images) | 15.4 | 4.9 (3.1x faster) |
| peak GPU memory | 62.6 GB | 49.5 GB |

  Per-step losses track each other, including the same outlier batches (step 19: 100.9 vs 91.2). Gradient norm is about 200 at every step, so the clip at 1.0 is always active (it acts as a per-step gradient normalisation under AdamW; kept for all runs).
- SMOKE merged-adapter check (`smoke eval`) on the bf16-trained adapter, production path: 278 modules merged; surgery vs merged, TF32 on and off: all detections >= 0.3 matched by IoU (min matched IoU 0.990 / 0.998, max score diff 2.1e-3 / 3.1e-5); LoRA-off surgery vs stock 2.7e-5. The fourth comparison of SMOKE (merged fp32 vs the production fp16 backbone) reports all_ok false here (max score diff 1.2e-2, min matched IoU 0.990): that row measures the fp16 cast of the production path, which is independent of the training dtype and was already the largest effect in SMOKE (4e-2), so it is noted, not a bf16 effect. **Decision: bf16 autocast allowed.**
- Validation path exercised: stock model on val `own` 0.728, `multi` 0.176, `missed` 0.096, iou 0.755 (967 frame-item pairs, 57 scenes); after 20 steps (80 images) 0.812 / 0.162 / 0.026; after 40 steps 0.829 / 0.098 / 0.072. One evaluation = about 200 s dump + 35 to 50 s scoring. (Val is not asset-disjoint from train, PREREG Amendment 2: such a quick gain is partly memorised assets.)

### Training runs (all bf16 autocast, micro-batch 1 x accum 8 = 8 images per step, lr 2e-4 warmup 5 % + cosine to 5 %, clip 1.0, rank 16 / alpha 32, seed 0 unless noted; H200, `gpu_h200`)

| run | job | purpose | data / schedule | steps (best) | wall = GPU-h | val own / multi / missed (best ckpt) |
|---|---|---|---|---|---|---|
| stock | | reference on the 57 val scenes, 342 frames | | | | 0.728 / 0.176 / 0.096 (iou 0.755) |
| R1 pilot | 34855339 | does the adapter move merge / missed the right way | 120 scenes (2,880 images), 2 epochs, val every 90 | 720 (720) | 1.34 | 0.9245 / 0.029 / 0.047 |
| R2 | 34859549 | main config, all four LoRA groups | 589 scenes, 2 epochs (3,532 steps), val every 450 | 3,532 (3,532) | 4.09 | 0.9514 / 0.020 / 0.029 |
| R3 | 34859550 | ablation: no LoRA on the vision encoder (1.9 M params) | as R2 | 3,532 (2,250) | 3.31 | 0.909 / 0.031 / 0.060 |
| R4 | 34867124 | longer schedule of R2 (val still improving at its end) | 589 scenes, 4 epochs (7,064 steps), val every 900 | 7,064 (4,500) | 7.69 | **0.9566** / 0.021 / 0.023 |
| R5 | 34873703 | seed replicate of R2 (variance of the recipe) | as R2, seed 1 | 3,532 (2,250) | 4.22 | 0.9504 / 0.012 / 0.037 |

Val curves (own share at each evaluation, `training/runs/*.result.json` holds own / multi / missed / iou / split for every one):
R1 .886 .889 .905 .917 .914 .919 .914 .925; R2 .921 .925 .920 .938 .946 .940 .940 .951; R3 .863 .898 .874 .889 .909 .902 .899 .910; R4 (every 900) .922 .926 .937 .948 .957 .952 .957 .952; R5 .928 .922 .942 .940 .950 .945 .954 .948.
R4's selection: improvements at 900 .. 4,500 (own .9566, multi .0207); 5,400 and 7,064 not better by more than 0.5 point, 6,300 tied on own (.9566) with a higher multi; early-stop counter reached 3 at the end of the schedule. Merge, missed and split shares on val all fall in every run; the vision-encoder LoRA matters (R3 is 4 points of own share behind R2).

### Dev evaluation, EXPLORATORY (five LoRA-vs-stock contrasts, unadjusted CIs, no multiplicity correction; v5 is the only confirmatory test) (174 scenes, 552 scored GT items, eval commit `60f38ba6`, scene-clustered bootstrap, 10,000 resamples, seed 0)

Stock arm re-dumped at the eval commit (this commit, job 34850635 and replay): strict median APE **31.3 [27.3, 36.1]**, identical to the Task 3 number (BASELINE.md), merged GT share 10.1 %, missed 6.9 %, dish-total 16.4, 2D own .816 / multi .115 / missed .069 / iou .824 / split .058. Each candidate: LoRA dump (gpu_rtx6000, 0.5 GPU-h), CPU replay, `score --arm stock --vs lora` (adapter sha recorded in every row, one commit for both arms).

| candidate | adapter sha256 (12) | strict median APE | paired strict: difference of strict medians (LoRA - stock), paired scene bootstrap [95 % CI] | paired group-sum [95 % CI] | merged GT share | % GT missed | dish-total median APE | 2D own / multi / missed / iou / split |
|---|---|---|---|---|---|---|---|---|
| stock | | 31.3 [27.3, 36.1] | | | 10.1 % | 6.9 % | 16.4 [14.2, 18.7] | .816 / .115 / .069 / .824 / .058 |
| R1 pilot | 715d2bda74f0 | 30.4 [25.0, 35.2] | -0.9 [-5.4, +1.7] | +1.9 [-1.8, +5.4] | 4.0 % | 3.8 % | 16.2 | .938 / .031 / .031 / .916 / .042 |
| R2 | 085322b5b7eb | 28.0 [23.7, 32.8] | -3.3 [-6.7, -0.3] | +0.3 [-2.8, +4.1] | 2.5 % | 3.1 % | 16.6 | .963 / .017 / .020 / .932 / n/a |
| R3 (no vision LoRA) | c8b4e9903fd1 | 31.2 [27.8, 36.4] | -0.1 [-3.2, +3.0] | +3.2 [+0.3, +6.7] | 2.5 % | 3.1 % | 16.9 | .915 / .027 / .059 / .895 / n/a |
| **R4** | **aa54f267c048** | **27.9 [23.7, 32.0]** | **-3.5 [-7.1, -0.5]** | -0.2 [-3.5, +3.3] | 2.9 % | 3.3 % | 16.3 | .958 / .025 / .017 / .929 / .023 |
| R5 (R2, seed 1) | 85a8f96764a9 | 28.0 [23.8, 32.3] | -3.3 [-6.8, -0.3] | +0.2 [-3.0, +3.9] | 2.9 % | 3.4 % | 16.6 | .950 / .016 / .034 / .924 / n/a |

R4 against stock, 2D, paired scene-clustered (13,008 frame-item pairs): own **+14.2 points [+11.6, +16.8]**, multi **-9.1 [-11.5, -6.7]**, missed **-5.1 [-6.9, -3.5]**, IoU .824 to .929. Items inside merged blobs (GT share) fall from 10.1 % to 2.9 %, GT items missed from 6.9 % to 3.3 %.
Dev never decides (PREREG section 8; 97 % of dev items carry a trained name string and dev shares assets with train, Amendments 1 and 3). The dev strict gain of about 3.4 points (CI just excluding zero, paired SE about 1.7) is smaller than the 2D gain suggests, see the failure analysis. R2 and R5 (same recipe, different seed) agree to 0.1 point on val and on dev, so recipe noise is small next to the R4 / R2 difference on val (0.5 point, thin).

### Freeze (PREREG sections 8 and 9: configuration chosen by the val rule only)

Rule applied across the runs' best checkpoints with the Amendment 6(4) criterion (higher own share by more than 0.5 points, or within 0.5 with lower multi): R4 (own .9566) beats R2 (.9514) by 0.52 points, R5 by 0.62, R3 by 4.8, R1 by 3.2. The margin over R2 is just over the threshold and about the size of the R2 / R5 spread (0.1) plus checkpoint noise; the rule is followed as written. Dev is reported, not used: dev numbers of R2, R4 and R5 are indistinguishable (strict 28.0 / 27.9 / 28.0).

- **Frozen candidate: R4, `adapter_best.pt` = step 4,500 of the 4-epoch run** (config `training/runs/r4_4ep.config.yaml`: rank 16, alpha 32, all four LoRA groups, lr 2e-4, 8 images per step, 4 epochs, bf16 autocast, seed 0, SDPA patch).
- Adapter: `/nfs/roberts/project/cpsc4900/cpsc4900_njl36/sam3_lora/frozen/adapter_r4_4ep_step4500.pt` (copy of `runs/r4_4ep/adapter_best.pt`), 44,038,207 bytes, **sha256 `aa54f267c0482b5acae3deb5fc7a08d90ae7de9751e518be288981ccca5abb3f`**.
- Code commit: the commit that contains this file (its parent is the last code change); the eval path is byte-identical to eval commit `60f38ba63b9f17324f88e740b724814ea0974f43` (`git diff 60f38ba6 HEAD -- pipeline scripts` adds only `failure.py`, `train_config.yaml` and `sam3_lora_bf16check.sbatch`). `FREEZE.json` is NOT created here and v5 was not touched; the next task writes it for the commit it deploys.
- Honest summary: on dev the frozen adapter improves segmentation a lot (2D own +14 points, merges and misses roughly halved or better) and the strict volume APE by a smaller but, on dev, CI-excluding-zero 3.5 points; group-sum APE and dish-total APE are unchanged. Whether it transfers to v5 (unseen names: 34 of 37 prompts never trained on, new assets) is exactly what the registered v5 run decides.

### Failure analysis of the frozen candidate on dev (R4 vs stock; `training/dev/r4_4ep_failure_r4_4ep.md`, tool `pipeline/eval/sam3_lora/failure.py`)

Per scored GT item, strata by the stock arm's status (a kept item that owns >= 2 GT items = "merged"; 56 of 552 items under the harness definition, not the 166 of the earlier analysis. Provenance of the 166, as far as verified (2026-11-27): `results/samprompt/README.md:4` states "166 of 552 dev GT items end up merged with a differently named neighbour" in the prompting study, whose starting point is the `default` config (generic prompt "food", simplified names). `results/samprompt/tables/lost_default/lost_taxonomy.md` is titled "SAM 3 masks (default) vs GT masks"; its stacked / touching row (line 45, n = 404) holds 166 in the column "lost but matched alone in GT-mask run" (190 merged in that row) and its default-run summary gives 214 GT items inside merged groups. I could not confirm which exact definition yields 166 as a merged count. The fs+mn baseline used here (generic "single food item", full names, merge none) gives 56 merged GT items (10.1 %) under the harness definition; the two numbers belong to different configs and are not comparable. Likewise the "33 % of v5 items in merged blobs" figure (`BEST_RESULTS.md`) is from the default config, not fs+mn). Paired difference = difference of strict medians (LoRA - stock) within the stratum, scene-clustered paired bootstrap CI (the same `boot` as the scorer; the failure-analysis JSON key is `median_gap`):

| stratum | n | stock / LoRA median APE | median gap (LoRA - stock) [95 % CI] | worse / better by > 10 pts |
|---|---|---|---|---|
| all | 552 | 31.3 / 27.9 | -3.5 [-7.1, -0.5] | 13 % / 15 % |
| stock merged (blob) | 56 | 100 / 50.1 | **-49.9 [-71.3, -33.1]** | 16 % / 50 % |
| of these, now clean | 47 | 100 / 39.4 | -60.6 [-79.1, -37.1] | 15 % / 60 % |
| of these, still merged | 8 | 100 / 100 | 0 | |
| stock clean | 487 | 27.4 / 24.9 | -2.5 [-5.0, +0.8] | 13 % / 12 % |
| stock clean, now merged (new merges) | 6 | 69.6 / 90.5 | +20.9 [-43.2, +48.7] | 33 % / 33 % |
| stock clean, now dropped | 2 | 75.6 / 100 | +24.4 [+7.6, +41.2] | |
| stock missed (dropped, no lifted points) | 9 | 100 / 100 | 0: not recovered (3 dropped + 6 "no lifted points" stay) | |
| container bowl | 208 | 42.1 / 36.3 | -5.8 [-11.6, +1.2] | 14 % / 16 % |
| container plate | 344 | 29.7 / 24.1 | -5.7 [-7.9, -0.9] | 13 % / 15 % |
| stacked on another item | 404 | 34.4 / 30.1 | -4.3 [-9.1, -0.6] | 13 % / 19 % |

- Merged neighbours: where the gain is. GT items inside merged blobs go from 56 to 16 (items with status merged), 47 of 56 become cleanly matched and their median APE falls from the 100 % floor to 39 %.
- Clean items barely move (27.4 to 24.9 median, CI includes 0): the volume error of a correctly segmented item is dominated by geometry and density, not by the mask. That is why a large 2D gain gives a small strict gain.
- Missed items: not recovered. All 9 stock-missed items stay at 100 %; 2 clean items are lost and 6 clean items become merged (small groups, wide CIs). The frame-level 2D missed share does fall (6.9 to 1.7 %), so per-frame recovery does not reach the 3D item level.
- Over-splitting: the 2D split share (>= 2 raw instances each holding >= 25 % of an item) falls from 5.8 % to 2.3 %; no GT item is flagged split in either arm's 3D result. Kept items per scene drop from 707 to 580 over 174 scenes.
- Containers and fragments: kept items that own no GT item (container pieces, food fragments, clutter) fall from 193 to 46. Strict APE improves on both container kinds (bowl scenes -5.8, plate scenes -5.7), bowls remain the harder case (median APE 36 against 24).

### GPU-hours

| item | GPU-h |
|---|---|
| Task 3 stock baseline (not re-counted) | 0.60 |
| stock re-dump at the eval commit | 0.54 |
| R0 bf16 check (34853131, 34853506, 34853858) | 0.46 |
| R1 | 1.34 |
| R2 | 4.09 |
| R3 | 3.31 |
| R4 | 7.69 |
| R5 | 4.22 |
| dev LoRA dumps (R1 0.54, R3 0.54, R2 0.49, R5 0.51, R4 0.45) | 2.53 |
| **total** | **24.8** of about 100; training runs R1 to R5 (5 of 10, R0 is a check) |

Not used: an extra rank / LR variant. R2 and R5 agree, R4's longer schedule gained 0.5 point on val and nothing on dev, so further tuning on a val fold that shares assets with train would mostly fit that fold.

### Notes added in fix round 1 (2026-11-27)

- Training data: every prompt record of every selected image is trained on (generic "single food item", every oracle name prompt, the container prompt, plus the loader's sampled negatives); none are filtered or dropped. The only discarded data is each epoch's leftover micro-batches (`n_batches % accum`, at most 7 micro-batches per epoch, whose gradients are zeroed at the epoch start).
- Stopping after R4 (no further rank / LR variants, "nothing on dev" above) was informed by dev results: R2, R4 and R5 were indistinguishable on dev when that decision was made. The choice of which runs to do (R3 ablation, R4 longer schedule, R5 seed) was likewise made after dev results of earlier runs were visible. See PREREG Amendment 8.
