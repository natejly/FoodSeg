# SAM 3 LoRA on synthetic plated meals: pre-registered benchmark, result and decision

**Result in one paragraph.** The pre-registered primary outcome did not improve. On the held-out v5 test set, strict per-item median APE is 33.6 % for stock SAM 3 and 36.1 % for the LoRA adapter (rank 16, vision encoder + DETR + mask head, trained on 589 synthetic plated-meal scenes); the paired difference (LoRA minus stock) is **+2.5 points, 95 % CI [-3.0, +5.8]**. The CI upper bound is not below zero, so under the pre-registered rule the adapter is **NOT ADOPTED**; the result is inconclusive on the sign of the effect (the CI covers a 3-point gain and a 6-point loss), not a demonstrated harm. Mask quality did improve: the merged and missed shares roughly halve (GT items inside merged blobs 16.7 % to 8.6 %, 2D multi-item masks 14.6 % to 7.6 %, GT items missed 9.2 % to 4.7 %) and the 2D own-mask share rises from 77.2 % to 91.5 %. Real-food validation (Task 5 step 2) is pending and was parked by the user.

## 1. Question and decision rule

Does fine-tuning SAM 3 with LoRA on synthetic plated meals reduce the per-item volume error of the main path (`run_meal`, image mode, merge `none`) on unseen scenes? Pre-registration: `PREREG.md` (sections 1 to 12, Amendments 1 to 10). Rule (section 8, as pinned by Amendments 8 and 9), quoted:

> Adopt the adapter only if, on v5, the paired strict-APE difference (LoRA minus baseline) is below 0 with the 95 % CI excluding 0, AND the merge share does not rise.

Amendment 9 makes this mechanical. The statistic is `paired_strict_lora_minus_stock` in `strict_lora.json`: the difference of strict median APE (LoRA minus stock) over all GT items, scene-clustered paired bootstrap, 10,000 resamples, seed 0. ADOPT iff all three hold: (1) upper CI bound < 0; (2) 2D multi share of LoRA <= stock (`s2d_*.json`, `summary.multi`); (3) GT merged-item share of LoRA <= stock (`strict_lora.json`). Equality counts as not rising. Anything else is DO NOT ADOPT.

## 2. Data and splits

Scene id = `tag/<scan dir>`. Built by `pipeline/eval/sam3_lora/split_check.py`; lists in `splits/`, details in `PREREG.md` section 2 and Amendment 1.

| split | scenes | use |
|---|---|---|
| train | 589 (24 frames each, 14,136 images) | LoRA training |
| val | 57 | checkpoint selection (every 4th frame, 342 frames) |
| dev | 174 (552 GT items) | exploratory iteration, never decides |
| test = v5 held-out | 150 (509 GT items) | confirmatory, run once |

Leakage check (`splits/check.json`, Amendment 1): test vs train+val share **0 mesh assets, 0 procedural generators, 0 meal templates**. Dev vs train share 70 mesh assets (297 of 300 mesh-item rows), 48 generators and 41 templates, so dev is asset-contaminated by design. v5 shares HDRIs, tables and dish kinds with training. Name strings (Amendment 3): of 37 distinct v5 prompt strings only 3 (`chicken-leg`, `meatloaf`, `salad-beef-strip`; 79 of 509 items, 15.5 %) occur in train; on dev 97 % of items carry a trained string. The v5 test therefore also tests transfer to unseen names.

## 3. Tooling

Community `Sompote/sam3_lora` model surgery and the official SAM 3 loss stack (the official repo ships no LoRA); own training loop (`pipeline/eval/sam3_lora/train.py`: gradient accumulation, warmup + cosine, clipping, resume, in-loop validation, early stopping); bf16 autocast for the forward pass only (checked against fp32 in R0). The adapter is merged into the weights at load time (`foodscan.segment.load_adapter`, `lora_ckpt`), fp16 backbone, TF32 policy identical for both arms. Eval harness: `scripts/bouchet/sam3_lora_eval.sbatch` (dump -> `run_meal` replay with merge none -> overlap -> `eval.sam3_lora.score` / `samprompt_score` / `samlift_report`). Safeguards: provenance gate (weights sha256, sam3 package fingerprints), freeze marker for v5, coverage assertions (identical scene and item sets, one commit, 150 scenes), `mask_source` guard. Details: `SMOKE.md`, `BASELINE.md`, `TRAINING.md`.

## 4. Training (R1 to R5)

| run | what | wall = GPU-h | val own share (best ckpt) |
|---|---|---|---|
| stock | reference on val | | 0.728 |
| R1 pilot | 120 scenes, 2 epochs | 1.34 | 0.925 |
| R2 | 589 scenes, 2 epochs | 4.09 | 0.951 |
| R3 | no LoRA on vision encoder (ablation) | 3.31 | 0.909 |
| **R4** | 4 epochs, best at step 4,500 (frozen) | 7.69 | **0.957** |
| R5 | R2 with seed 1 | 4.22 | 0.950 |

Frozen: R4 step 4,500, adapter sha256 `aa54f267c0482b5acae3deb5fc7a08d90ae7de9751e518be288981ccca5abb3f`, chosen by the val rule only (margin over R2 0.52 points against a 0.5 threshold; R2, R4 and R5 are indistinguishable on dev, see Amendment 8 for the disclosures). Training used 5 of 10 allowed runs and 24.8 of about 100 GPU-hours before this test.

## 5. Dev results (EXPLORATORY)

Five LoRA-vs-stock contrasts with unadjusted CIs, 174 dev scenes, 97 % of items with trained names, assets shared with train. These never decide. Stock dev strict median APE 31.3 [27.3, 36.1].

| candidate | strict median APE | paired strict (LoRA - stock) | merged GT share | 2D own / multi / missed |
|---|---|---|---|---|
| R1 pilot | 30.4 | -0.9 [-5.4, +1.7] | 4.0 % | .938 / .031 / .031 |
| R2 | 28.0 | -3.3 [-6.7, -0.3] | 2.5 % | .963 / .017 / .020 |
| R3 | 31.2 | -0.1 [-3.2, +3.0] | 2.5 % | .915 / .027 / .059 |
| R4 (frozen) | 27.9 | -3.5 [-7.1, -0.5] | 2.9 % | .958 / .025 / .017 |
| R5 | 28.0 | -3.3 [-6.8, -0.3] | 2.9 % | .950 / .016 / .034 |

(stock: merged 10.1 %, 2D .816 / .115 / .069.) Dev showed a small strict gain with a CI just excluding zero. It did not transfer to v5.

## 6. v5 confirmatory result (run once)

150 scenes, 509 scored GT items, 0 errored scenes, both arms on identical scene and item sets, one eval commit `9df159bbcd7beca9d1863621fa0e616cf17b2b78` (eval path byte-identical to `60f38ba6`), same weights sha256 and numerics. Missed items count as strict APE 100. Scene-clustered bootstrap, 10,000 resamples, seed 0. Files: `v5/strict_lora.json` (both arms and the paired statistics), `v5/s2d_{stock,lora}.json`, `v5/report_{stock,lora}.md`.

| metric | stock | LoRA (R4) | LoRA minus stock |
|---|---|---|---|
| **strict median APE (primary)** | 33.6 [27.8, 41.2] | 36.1 [28.7, 41.8] | **+2.5 [-3.0, +5.8]** |
| group-sum median APE | 27.8 [23.5, 32.9] | 31.4 [25.4, 38.3] | +3.7 [-1.1, +8.0] |
| strict, predicted-side variant | 28.4 [23.9, 34.1] | 32.7 [26.4, 39.0] | n/a |
| old proportional metric | 27.8 [23.3, 32.8] | 31.5 [25.5, 38.4] | n/a |
| dish-total median APE | 11.0 [8.7, 15.1] | 10.7 [8.9, 14.7] | n/a |
| GT items missed (strict harness) | 9.2 % | 4.7 % | -4.5 pp |
| GT items inside merged blobs | 16.7 % | 8.6 % | -8.1 pp |
| 2D multi (merge) share | 14.6 % | 7.6 % | -7.0 pp |
| 2D own-mask share | 77.2 % | 91.5 % | +14.3 pp |
| 2D missed share | 8.2 % | 0.9 % | -7.3 pp |
| 2D mask IoU | 0.803 | 0.912 | +0.109 |
| 2D split share | 5.0 % | 1.2 % | -3.8 pp |
| kept items / orphan items | 705 / 243 | 519 / 34 | |

2D shares are over 11,896 frame/item pairs (150 scenes, 509 items); the harness gives no CI for them. "Missed" in the strict harness = items dropped or without lifted points plus items absorbed into a merged blob (blob groups minus one owner each); the 2D "missed" is per frame.

## 7. Decision

Mechanical read-off (Amendment 9):

| condition | value | holds? |
|---|---|---|
| (1) paired strict CI upper bound < 0 | point +2.54, 95 % CI [-2.95, +5.80], upper bound +5.80 | **NO** |
| (2) 2D multi share LoRA <= stock | 0.0758 vs 0.1464 | yes |
| (3) GT merged share LoRA <= stock | 8.64 % vs 16.70 % | yes |

**DO NOT ADOPT.** Condition (1) failed: the point estimate of the primary statistic is positive (LoRA slightly worse) and the CI includes zero. Both merge criteria were met. Bootstrap seed 0 and 10,000 resamples confirmed in `strict_lora.json`. The pre-registered outcome for an inconclusive CI is the same as for a negative one (Amendment 9, point 5).

Reading, without changing the verdict: the adapter does what it was trained to do at the mask level (merges, misses, fragments and orphans fall sharply, in line with dev) but this does not become a volume gain on v5. See the failure analysis for where the strict error goes.

## 8. Failure analysis on v5 (descriptive, after the verdict; `v5/failure_v5.md`, `v5/failure_seen_v5.md`)

Median gap = difference of strict medians (LoRA minus stock) in the stratum, same paired scene bootstrap. Tools: `pipeline/eval/sam3_lora/failure.py`; the seen/unseen split is `failure_seen.py` (added after the run, same data path; "missed" there means dropped or no lifted points only).

| stratum | n | stock / LoRA median APE | median gap [95 % CI] |
|---|---|---|---|
| all | 509 | 33.6 / 36.1 | +2.5 [-3.0, +5.8] |
| stock status clean | 422 | 27.7 / 28.7 | +1.0 [-1.8, +4.8] |
| stock status merged (blob) | 85 | 100 / 86.8 | -13.2 [-32.5, 0.0] |
| of these, now clean | 54 | 100 / 63.9 | -36.1 [-53.8, -21.8] |
| of these, still merged | 30 | 100 / 100 | 0 |
| stock clean, now merged (new merges) | 14 | 51.2 / 100 | +48.8 [+19.9, +262.1] |
| stock missed | 2 | 100 / 70.3 | -29.7 [-59.5, 0.0] |
| container bowl | 138 | 54.5 / 53.1 | -1.4 [-13.6, +4.9] |
| container plate | 371 | 27.9 / 31.6 | +3.7 [-0.8, +7.1] |
| stacked on another item | 325 | 38.5 / 38.9 | +0.4 [-7.3, +6.7] |
| seen name string | 79 | 23.0 / 25.7 | +2.7 [-2.0, +9.6] |
| unseen name string | 430 | 37.8 / 38.6 | +0.8 [-4.4, +5.9] |

What the data support: among the 54 items freed from a stock blob the median APE falls from 100 to 63.9; among the 14 stock-clean items that became merged under LoRA it rises from 51.2 to 100; among all 422 stock-clean items LoRA is about +1.0 worse (median gap, CI [-1.8, +4.8], spanning zero). Merged GT items fall from 85 to 44. Seen and unseen name strings give similar gaps, neither distinguishable from zero. For comparison, the dev analysis (`training/dev/r4_4ep_failure_r4_4ep.md`) had stock-clean items at -2.5 [-5.0, +0.8] (487 items); on v5 that clean-item gain is absent. This is descriptive and post hoc; a mechanism for the new merges was not investigated.

## 9. Caveats

- Synthetic only. The real-food check (PREREG section 11, Task 5 step 2: hand-labelled keyframes of the 7 real iPad scans, 2D IoU and merge counts) is **pending**; the user parked it. No claim about real phone scans follows from this report.
- Power. Amendment 7 estimated a minimum detectable paired difference of about 5 points on v5 from the dev paired SE; v5 is out of distribution (34 of 37 names unseen, wider stock CI), so the real MDD is likely larger. The observed CI width on v5 is 8.7 points (SE about 2.2), so an effect of the dev size (-3.5) would not have been detectable. The result is inconclusive on the sign of the strict effect, not evidence of no effect and not of harm.
- The v5 baseline numbers in this report (strict 33.6 %) differ from the older v5 figures in `BEST_RESULTS.md` (strict 80.0 %, 33.2 % in merged blobs) because those were the `default` config (generic prompt "food", default merge, largest-GT proxy); the baseline here is the pre-registered `fsmn` config (generic "single food item", oracle names, merge none) rerun under the harness.
- Oracle item names are used as prompts in both arms (as registered); the main path with live naming is not tested.
- The decision statistic is a difference of medians over items with missed = 100 %; it is insensitive to tails (LoRA's mean APE on the strict-D table is higher than stock's, `report_*.md`).
- Dev used for exploration only; see Amendment 8 for the disclosed post-hoc choices in training (which runs to do, R4 margin 0.518 against 0.5).
- The merge-none benchmark config differs from the production main path (`main.py` uses merge `name`).
- v5 is now spent (Amendment 10): any further v5 evaluation would no longer be a held-out test.

## 10. Commands and jobs

Cluster root `PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36`, `W=$PROJ/sam3_lora`, deployed tree `$W/code_v5_9df159bb` (a `git archive` of commit `9df159bb`: `pipeline/`, `scripts/`, `data/density/`, plus a `COMMIT` file with the 40-hex sha). The sbatch hard-codes `CODE=$W/code`, so a copy `$W/eval_v5_9df159bb.sbatch` differing only in that one line (`CODE=$W/code_v5_9df159bb`) was submitted. Freeze marker `$W/FREEZE_v5_9df159bb.json` = `v5/FREEZE.json`, untracked until the run ended. `SROOT=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/sam3_lora/v5_9df159bb`.

```
export FREEZE_MARKER=$W/FREEZE_v5_9df159bb.json SROOT=...v5_9df159bb ADAPTER=$W/frozen/adapter_r4_4ep_step4500.pt
sbatch --array=0-3 --export=ALL,ARM=stock,SET=v5,STAGE=dump eval_v5_9df159bb.sbatch      # 34893599
sbatch --array=0-3 --export=ALL,ARM=lora,SET=v5,STAGE=dump,ADAPTER=$ADAPTER ...           # 34893600
sbatch -p day --gpus=0 --cpus-per-task=2 --mem=16G --array=0-15 --export=ALL,ARM=stock,SET=v5,STAGE=run ...   # 34894249
sbatch -p day --gpus=0 --cpus-per-task=2 --mem=16G --array=0-15 --export=ALL,ARM=lora,SET=v5,STAGE=run,ADAPTER=$ADAPTER ...  # 34895529
sbatch -p day --gpus=0 --cpus-per-task=4 --mem=16G --export=ALL,ARM=stock,SET=v5,STAGE=score ...             # 34895607
sbatch -p day --gpus=0 --cpus-per-task=4 --mem=16G --export=ALL,ARM=lora,BASE=stock,VS=lora,SET=v5,STAGE=score,ADAPTER=$ADAPTER ...  # 34896154
python -m eval.sam3_lora.failure --runs R/runs --ov R/ov --list splits/test.txt --sets v5h --arm stock --vs lora   # 34896691
python -m eval.sam3_lora.failure_seen ... --seen chicken-leg,meatloaf,salad-beef-strip
```

Dump array tasks beyond the ones that got a GPU were cancelled while pending (the dump is work-stealing; task 0 and 1 shared the stock dump, task 0 did the whole lora dump). No job failed or was rerun; no v5 output was inspected before scoring.

GPU-hours: stock dump 25.3 min (14:03 + 11:12) = 0.42 GPU-h, LoRA dump 24:21 = 0.41 GPU-h; this task 0.83 GPU-h (CPU stages not counted). Cumulative with training and dev: 24.8 + 0.83 = **25.6 of about 100 GPU-h**, 5 of 10 training runs.

Files in `v5/`: `FREEZE.json`, `strict_{stock,lora}.json`, `s2d_{stock,lora}.json`, `report_{stock,lora}.md`, `failure_v5.{md,json}`, `failure_seen_v5.{md,json}`.
