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

## Fix round 1 (review of Task 2)

Jobs on the adapter of 34837377 (`smoke/run/adapter.pt`), `gpu_devel` H200, script `scripts/bouchet/sam3_lora_smoke_checks.sbatch`, code `smoke.py sdpacheck` and `smoke.py eval`.
34838787 FAILED (IndexError, q/k/v arrive as kwargs, fixed), 34838807 cancelled by me after 16 min (replayed all 217 captured calls, too slow, now deduplicated to 66), **34839676 COMPLETED (1m10s)**, log `$PROJ/sam3_lora/logs/sl_chk-34839676.out`.

### 1. SDPA patch vs original on REAL activations (fp32, real model, trained adapter loaded)
Real inputs captured with forward pre-hooks on every `MultiheadAttentionLoRA` the community surgery creates (31 modules: DETR encoder, DETR decoder, one in the mask head), during real forwards: 3 frames x 2 prompts through `Sam3Processor`, plus one real training batch (2 images, 36 prompts incl. negatives). 217 calls captured, 66 replayed (first call of every module per source plus 3 of layer 0). Each call run through the original forward and the patched forward; relative diff = max abs diff / max abs of the reference output.

| layer type (calls) | mask / padding shapes seen | TF32 off: max abs / max rel | TF32 on (sam3 default): max abs / max rel |
|---|---|---|---|
| DETR decoder (38) | none; kpm (1,33),(36,33); float 3D attn_mask (8,201,5184) and (288,201,5184) | 3.0e-5 / 1.1e-5 | 9.3e-3 / 1.3e-3 |
| DETR encoder (26) | none; kpm (1,33),(36,33); q 5184 tokens, batch 1 and 36 | 6.0e-5 / 1.0e-5 | 1.4e-3 / 4.8e-4 |
| mask head `segmentation_head` (2) | kpm (1,33),(36,33) | 3.1e-6 / 5.9e-7 | 1.9e-3 / 3.6e-4 |

Outputs have max magnitude about 6, so relative error is about 1e-5 in strict fp32 for every type: the patch is equivalent, including the float 3D per-head masks of decoder cross-attention that the tiny self-check never covered. With TF32 on, original vs patched differ by 1e-3 relative, but that is TF32 rounding of two different kernels, not the patch (the same order as the TF32 effect in section 2). The vision backbone has no `nn.MultiheadAttention` (custom qkv attention, LoRA goes on its Linear layers directly), so it is not touched by the patch. Text and geometry encoders are not wrapped in this config. Memory/time: only the attention math changed, so Task 3 can train with the patch.

### 2. Merge-at-load check, extended
12 cases = 4 frames (first frame of each smoke scene) x 3 prompts (generic "single food item", one item name present in that frame, "plate"). Surgery model (train-time form, fp32) vs `load_adapter`-merged model (fp32), detections matched by mask IoU (greedy, threshold 0.99), not by index; `ok` requires every detection with score >= 0.3 on either side to be matched; order = number of matched pairs whose rank order is inverted.

| comparison (12 cases) | all dets >= 0.3 matched | matched / dets | min matched IoU | max score diff | rank inversions |
|---|---|---|---|---|---|
| a. surgery vs merged, TF32 on (sam3 turns it on at import) | yes | 178 / 181 vs 181 | 0.9929 | 2.1e-3 | 5 |
| b. surgery vs merged, TF32 off | yes | 180 / 180 vs 180 | 0.99963 | 6.6e-5 | 0 |
| c. surgery with LoRA zeroed vs stock, TF32 off (MHA replacement alone, no fold) | yes | 192 / 192 vs 192 | 0.99977 | 4.9e-6 | 0 |
| d. merged fp32 vs production path (fp16 backbone, `Sam3ImageBackend`) | yes | 142 / 180 vs 154 | 0.9913 | 4.0e-2 | 13 |

Explanation of the earlier 6.1e-4 (one frame, one prompt, index-aligned): it was TF32. `sam3.model_builder` sets `torch.backends.cuda.matmul.allow_tf32 = cudnn.allow_tf32 = True` on import, and TF32 has a 10-bit mantissa; switching it off drops the max score diff from 2.1e-3 to 6.6e-5 (about 30x) and the rank inversions from 5 to 0. The `.half()` cast is not involved in this comparison (both sides fp32); row d shows it is a far larger effect (4e-2) in the production path, which is separate from the fold. A slicing or scale error is ruled out: it would give O(1) differences, and row c (same surgery, LoRA off) is at 4.9e-6, the unit test pins every slice and the alpha/rank scale (torch.allclose), and with the adapter 180/180 detections match at IoU >= 0.9996. The remaining 6.6e-5 (not the 1e-6 hoped for) is fp32 re-association: the fold rounds W + dW to fp32 once, the surgery model adds the low-rank branch in a separate matmul, and this differs at about 1e-7 per layer through about 280 adapted layers and a sigmoid. I did not run an fp64 reference to prove that last step, so treat it as the likely cause, bounded by the numbers above.
Also asserted in the job: loading the adapter state into the surgery model gives 0 missing lora keys and 0 unexpected keys (556 tensors = 278 modules x 2), and `load_adapter` now raises KeyError for an unpaired A or B tensor or any non-LoRA key (tests `test_load_adapter_rejects_incomplete_or_foreign_keys`), in addition to unknown module paths.

### 2b. Stock vs adapter through `Sam3ImageBackend` (production path), 12 cases
All 12 differ from stock (detection count at 0.3 or top score). Examples: "single food item" s000000 12 -> 5 dets, top 0.919 -> 0.987; item prompt "white rice" s000176 top 0.183 -> 0.994; "plate" s002408 1 -> 0 dets. Training frames, so no accuracy claim.
