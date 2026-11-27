# SAM 3 LoRA tooling smoke test (2026-11-26)

Task 2 of `docs/superpowers/plans/` (spec: `docs/superpowers/specs/2026-11-26-sam3-lora-design.md`, "Training"). Smoke tests are outside the 100 GPU-hour budget.
Code: `pipeline/eval/sam3_lora/{convert,smoke,name_overlap}.py`, `scripts/bouchet/sam3_lora_smoke.sbatch`, `foodscan/segment.py` (`load_adapter`, `lora_ckpt`).
Everything ran from `$PROJ/sam3_lora/` on Bouchet (`code/` rsynced, `tools/`, `env/`, `smoke/`, `logs/`); `sync.sh` and the shared envs were not touched.

## Tooling decision: community `Sompote/sam3_lora` (clone b0050de8)

- Official `facebookresearch/sam3` (clone 31cb7e62, `sam3/train/train.py`, Hydra): it ships a full-fine-tune recipe only. `grep -ril 'lora\|peft'` over `sam3/` finds nothing in the code; the
  only hits are two roboflow configs (the name "full_ft"). There is no adapter injection, so a LoRA run would need our own module surgery plus our own wiring of loss and data into the
  Hydra trainer. The rule was "official if its mask head trains with LoRA"; it has no LoRA, so it fails that test without further building.
- Community repo: LoRA surgery (`lora_layers.apply_lora_to_model`, flags for vision encoder / DETR encoder+decoder / mask head / text encoder), COCO-RLE loader with per-prompt queries and
  automatic hard negatives, and the OFFICIAL sam3 loss stack (`Sam3LossWrapper`, `Masks`, `Boxes`, `IABCEMdetr`, Hungarian + one-to-many matchers). Mask loss and the
  mask head (`segmentation_head`) are both live. Its model code is identical to the sam3 0.1.4 wheel (diff of the two trees: only tracker files, `sam3_image_dataset.py` and `__init__`).
- What we use from it: `SAM3TrainerNative` (model + LoRA + loss) and `build_dataset`. We do NOT use its loop (no grad accumulation, no LR schedule, no autocast, only total loss logged) or its
  `merge_lora_weights.py` (we merge at load time instead, see below). Fixes we had to make, all in our files, none in the clone:
  1. **Attention memory.** `MultiheadAttentionLoRA` builds the full score matrix with `matmul`: a 28.8 GiB allocation at batch 2 x ~15 prompts on the 5184-token DETR encoder. OOM on a 32 GB RTX 5000 Ada
     (job 34837150) and on a 140 GB H200 during backward (job 34837274). `smoke.patch_mha_sdpa` swaps in `F.scaled_dot_product_attention` (same projections and masks; self-check
     max abs diff vs the original forward 1.2e-7, printed at the top of the training log). Real training must apply it too (or reduce prompts per image).
  2. **Environment.** The wheel lacks `torchmetrics` and `decord` (needed by the trainer imports). They live in a venv `$PROJ/sam3_lora/env` (`--system-site-packages` over `envs/thesis`, shared env untouched).
     Training imports the sam3 WHEEL, not the clone's vendored copy (cwd without the clone on `sys.path`; `$PROJ/sam3_lora/cwd/sam3/assets` symlink for the trainer's relative BPE path).
- Adapter format and loading: the trainer's LoRA file holds only A/B tensors. `smoke.py train` saves `{"alpha","rank","state"}` and `foodscan.segment.load_adapter(model, ckpt)` folds
  `(A @ B).T * alpha/rank` into the stock model's weights in place (q/k/v into slices of `in_proj_weight`), BEFORE `Sam3ImageBackend`'s fp16 cast. No custom modules at inference, the builder
  call is the unchanged `build_sam3_image_model(device="cpu")`. `lora_ckpt=None` (default) leaves the path byte-identical (`test_lora_none_is_stock`).

## Data used

`smoke prep`: 4 train scenes (train.txt rows 0, 150, 300, 450: two v3train, two gtrain) x frames 0,5,10,15,20 = 20 frames. `convert.scene_to_records` gave 100 records
(20 generic "single food item", 60 name, 20 container), 180 annotations, 15 categories, written as COCO with compressed RLE (`convert.write_coco`). RLE encoder cross-checked against
pycocotools 2.0.11 on all 180 annotations: 0 mismatches (decoded mask and counts string). Prompts use `segment.prompt_names(sorted names, 12, simplify_names=False)`, so the
`segment.py:92` truncation ("mac and cheese" -> "and cheese", "cream of wheat" -> "of wheat") is in the training prompts exactly as in the benchmark; the fix arrives with the Task 3 rebase.
The table has no mask in the scenes; it is covered only by the community loader's generic negative "table" (plus "phone", "bottle", ...). Distractor objects (knife, shaker) are unlabelled in the scenes, so they are not trained.

Config: rank 16, alpha 32, dropout 0, LoRA on vision encoder + DETR encoder + DETR decoder + mask head (segmentation_head), text and geometry encoders frozen, 10,960,896 trainable parameters
(556 tensors), AdamW lr 2e-4, batch 2, fp32, 3 negatives/image. These are smoke settings, not the real-run hyperparameters.

## Jobs

| job | partition / GPU | result |
|---|---|---|
| 34836988 | gpu_devel, RTX 5000 Ada | FAILED at import: `decord` missing (clone's vendored sam3 shadowed the wheel). `prep` had run (20 frames, 100 records) |
| 34837059 | gpu_devel, RTX 5000 Ada | FAILED at import: `torchmetrics` missing (wheel sam3) |
| 34837150 | gpu_devel, RTX 5000 Ada 32 GB | FAILED: OOM, 28.8 GiB attention allocation |
| 34837274 | gpu_devel, H200 | FAILED: OOM in the second (mask-only) backward, 125 GB in use |
| **34837377** | gpu_devel, H200 (a1122u02n01), 3 min 43 s | COMPLETED: all three checks below |

## Results (job 34837377, log `$PROJ/sam3_lora/logs/sl_smoke-34837377.out`, adapter `$PROJ/sam3_lora/smoke/run/adapter.pt`, per-step log `smoke/run/train_log.json`)

1. **Mask-loss gradient reaches the adapted layers.** Gradient of `loss_mask + loss_dice + o2m variants` alone, w.r.t. the LoRA tensors:
   - step 0 (lora_A has zero gradient by construction, lora_B starts at 0): lora_B nonzero in 276/276 tensors of every adapted group that sees the mask loss, norms detr_decoder 9.12, detr_encoder 10.28, segmentation_head 1.84, vision_backbone 25.44.
   - step 3 (A now also trains): A nonzero in 84/84 decoder, 60/60 encoder, 4/4 mask head, 126/128 backbone; B 84/84, 60/60, 4/4, 126/128 (norms 3.54, 2.52, 0.44, 8.49).
   - The only tensors with zero mask-loss gradient are 2 adapted modules (4 tensors) outside those four groups ("other"); the total-loss gradient norm was 434 to 630 over steps 0 to 4.
2. **Loss decreases over 50 steps.** Mask terms (`loss_mask + loss_dice + _o2m`), mean per 10 steps: 0.483, 0.352, 0.403, 0.289, 0.257; first 5 steps 0.725, last 5 steps 0.234. Total loss first 5 / last 5: 55.4 / 14.9. The decrease is real
   but noisy (batches differ in prompt count; `loss_mask` alone, the focal term, is tiny and non-monotone: 0.0024, 0.0012, 0.0025, 0.0013, 0.0055 with a spike at step 40; `loss_dice` falls 0.071 -> 0.050). 20 frames, 50 steps: this shows
   the loop learns, not that it generalises.
3. **Adapter loads through the real builder and changes outputs.** `foodscan.segment.Sam3ImageBackend(lora_ckpt=...)` (sam3 0.1.4 wheel, default HF weights = snapshot 3c879f39, blob 9999e234..., the Amendment 2 file; not re-hashed here,
   Task 3 must) merged 278 modules and gave outputs different from stock on all 4 fixed frames (frames 0 of the 4 scenes; training frames, so a changed output is expected, not an improvement claim). Examples, `single food item` detections >= 0.3: stock 11 vs LoRA 5 (s000000), 7 vs 11 (s002177), 1 vs 1 (s000176);
   top score 0.916 -> 0.987, 0.906 -> 0.962, 0.972 -> 0.993; max per-detection score difference up to 0.68; `plate` top score 0.976 -> 0.994.
   **Merge equivalence:** train-time LoRA-surgery model vs `load_adapter`-merged model, fp32, same frame: 20 vs 20 detections, max abs score diff 6.1e-4, top mask IoU 0.99999. So load-time merging reproduces what was trained.

## Cost

Median step 3.02 s (batch 2, 1008 px, fp32, H200, SDPA attention; first steps about 4.2 s), peak GPU memory 53.2 GB (so a real run needs >= 80 GB or bf16 / smaller batch; `gpu_h100` 80 GB is borderline at batch 2 with this prompt count).
Smoke total about 0.07 H200-hours across the five jobs (excluded from the 100 h budget).

## Open items for the next tasks

- Apply `patch_mha_sdpa` in the real trainer, and add bf16 autocast, LR schedule and gradient clipping (the community loop has none), or reduce negatives/prompts per image.
- Real-run memory: 53 GB at batch 2 in fp32; check bf16 before picking `gpu_h100` vs `gpu_rtx6000`.
- The loader folds the adapter in fp32 before `.half()`; the benchmark harness (Task 3) must route the dump through `Sam3ImageBackend(lora_ckpt=...)`.
