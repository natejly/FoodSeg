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

## Log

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
