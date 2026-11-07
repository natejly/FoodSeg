# Nutrition5k baseline: full report

Scope: everything the repo does with Nutrition5k (N5k): the 2D RGB-D regression baseline, its pre-registration and test evaluation, the application to real iPad scans, and its use as a comparison against the volumetric pipeline. Citations are `file:line` against the working tree. Items marked [inferred] are my reading, not stated in the repo; items marked [external] come from general knowledge of the dataset, not from repo files.

## Summary table

| Item | Value | Source |
|---|---|---|
| Task | Predict dish mass, kcal, fat, carb, protein from one overhead RGB-D frame | `pipeline/eval/n5k_train.py:1,40` |
| Metric | MAE as % of the split mean (also raw MAE in g / kcal) | `docs/n5k_preregistration.md:38`, `results/n5k/phase3/metrics.json` |
| Splits | `depth_train_ids` (2,755 usable) / `depth_test_ids` (507) | `docs/n5k_preregistration.md:22,38` |
| Train/val inside train | 2,480 train / 275 val (10%, split-seed 0) for Phase 1/1b only | `docs/n5k_preregistration.md:7` |
| Input | 448x336 RGB + 3 extra channels (height above counter, food thickness above container, SAM 3 food mask) = 6 channels | `pipeline/eval/n5k_train.py:6-10,110-114` |
| Backbones in final ensemble | ConvNeXt-XL and ConvNeXt-L (ImageNet-22k pretrain, timm), 5-output regression head | `docs/n5k_preregistration.md:24-25,49` |
| Final ensemble | 15 full-data models: A1 ConvNeXt-XL log (5 seeds) + A2 ConvNeXt-L raw (5) + B1 ConvNeXt-XL log 80 ep (5), equal weight, 4-flip TTA | `docs/n5k_preregistration.md:64` |
| Test (Phase 3), mass / kcal / fat / carb / protein % | 9.51 / 12.82 / 20.61 / 19.40 / 19.69; mass+kcal 11.17; mean5 16.41 | `results/n5k/phase3/metrics.json` |
| Test, raw MAE | mass 18.9 g, kcal 32.8, fat 2.64 g, carb 3.82 g, protein 3.44 g | `results/n5k/phase3/metrics.json` |
| NuNet (published bar) | 8.72 / 12.80 / 19.67 / 18.66 / 18.42; mean5 15.65 | `docs/n5k_preregistration.md:39` |
| Pre-registered rule result | Behind NuNet on all five targets and on the mean (kcal by 0.02 pt) | `docs/midterm/RESULTS.md:149` |
| Val vs test | val mean5 11.19, test 16.41; at least 90% of the gap is capture-time sibling leakage | `results/n5k/phase3/val_test_gap.md:8-20` |
| Real iPad scans (truth 365 g meal) | 172 g and 142 g at 0.319 m (-53%, -61%); 142 g and 115 g at 0.359 m | `results/real_alt/n5k/summary.json` |
| Pipeline on same meals | 343 g (-6%) and 314 g (-14%) | `docs/midterm/RESULTS.md:240-243` |

## 1. Dataset

- Nutrition5k is the Google/Thames et al. 2021 (arXiv:2103.03375) dataset of cafeteria dishes with overhead RealSense RGB-D, side-angle video, and per-dish weighed mass, kcal and fat/carb/protein plus a per-ingredient gram list. The repo cites it as arXiv:2103.03375 (`docs/progress_report_2026-10-20.md:166`). Total dish count (about 5,000) is [external]; the repo only uses the depth-split subset below.
- What the repo downloads: only overhead `rgb.png` + `depth_raw.png` (1.9 GB, public GCS bucket, CC BY 4.0), into `data/datasets/Nutrition5k` (`results/n5k/README.md:12-14`). Side-angle imagery is not used by the regression baseline. The dataset is not present in the local repo tree (`data/datasets` does not exist locally); it lives on the Bouchet cluster.
- Per-dish record parsed by `read_metadata` (`pipeline/eval/nutrition5k.py:288-296`): from `metadata/dish_metadata_cafe*.csv`, dish_id, then kcal, mass, fat, carb, protein, then repeating 7-column ingredient groups from which (name, grams) is kept.
- Splits: `read_split` reads `dish_ids/splits/<name>.txt` (`pipeline/eval/nutrition5k.py:299-300`). The repo uses the official RGB-D splits `depth_train_ids` and `depth_test_ids`. Split-list files themselves are not in the local repo (no `depth_train_ids.txt` found anywhere on this machine).
- Counts: `depth_test_ids` = 507 dishes (`docs/n5k_preregistration.md:38`). Training: 2,755 dishes with cache entries (`docs/n5k_preregistration.md:22`); `results/n5k/README.md:12` says 2,754 used for the geometry benchmark because 3 listed dishes have no depth in the bucket. The cache covers 3,261-3,262 dishes (train+test) (`pipeline/eval/n5k_cache.py:14`, `results/n5k/README.md:47`). One depth PNG is unreadable and is kept with zero depth (`pipeline/eval/n5k_cache.py:54-55`).
- Camera: N5k gives no intrinsics; f = 0.359 / sqrt(5.957e-7) = about 464-465 px from the paper's 35.9 cm camera-to-plane distance and 5.957e-3 cm^2 per pixel, 640x480 pinhole (`pipeline/eval/nutrition5k.py:11-17`). Depth is 1e-4 m per unit, but early dishes are in mm and are auto-detected (`pipeline/eval/nutrition5k.py:19-23,41-44`).
- Training-set statistics (`results/n5k/phase3/val_test_gap.md:28-32`): mass mean/median/std 218/179/163 g (train), 199/161/152 (test); all depth dishes are cafe1; 27-32% single-ingredient dishes.

## 2. Model architecture

### 2a. Input channels (`rgbd_thick`)
Cache built by `pipeline/eval/n5k_cache.py` (448x336, memmapped .npy; depth maps computed at 640x480, resized nearest-neighbour; RGB resized INTER_AREA) (`n5k_cache.py:6-15,63-65`):

| Channel | Cache file | Meaning | Scaling in `Data` |
|---|---|---|---|
| RGB (3) | `rgb.npy` | overhead colour, ImageNet mean/std normalised | `n5k_train.py:42-43,118-119` |
| h_counter | `h_counter.npy` | height above the counter plane in metres (0 = no depth); depth minus the rig | x10 (per 0.1 m) `n5k_train.py:111` |
| thick | `thick.npy` | food height above its container: fitted dish surface for bowls, ring plane for plates; 0 off the food (same rule as `vol_container`) | x20 (per 0.05 m) `n5k_train.py:113` |
| mask | `mask.npy` | SAM 3 food mask, uint8 | x1 `n5k_train.py:114` |

- `thickness()` (`n5k_cache.py:32-46`): runs `dish_volume`; if a bowl is detected (rim >= on-scale rim and > BOWL_RIM) it takes the fitted dish-surface thickness map, otherwise fits a ring plane around the mask and clips food height to [0, MAX_FOOD_H].
- Masks: SAM 3 with generic text prompts only ("food", "plate", "bowl"), never the dish's ingredient names, so results are non-oracle. A food instance overlapping a plate/bowl instance with IoU > 0.6 is dropped; confidence threshold 0.4 (`pipeline/eval/n5k_masks_sam3.py:1-14,31-32,67-73`). Earlier rounds used Grounding DINO + SAM 2.1 masks (`pipeline/eval/n5k_masks.py`, `results/n5k/README.md:16-18`). SAM 3 cut empty masks from 3.6% to 0.2% of dishes (`results/n5k/README.md:135-136`). The Phase 3 cache is `n5k_448_sam3b` (`pipeline/eval/real_n5k.py:174`, `scripts/bouchet/n5k_phase3.sbatch`).
- Channel options: `rgb` (0 extra), `rgbd` (1), `rgbd_thick` (3) (`n5k_train.py:41`). Extra channels enter the stem through zero-initialised conv weights, so training starts exactly from the ImageNet RGB model (`n5k_train.py:10-11,51-64`). Final models all use `rgbd_thick`, 6 input channels (`pipeline/eval/n5k_predict.py:97,103`).

### 2b. Backbone, resolution, heads
- Backbone via `timm.create_model(arch, pretrained=True, num_classes=5, drop_path_rate=...)`; ConvNeXt stem conv replaced to accept 6 channels; ViT patch-embed variant also supported (`n5k_train.py:46-64`). Default arch `convnext_tiny.fb_in22k_ft_in1k` (`n5k_train.py:153`); the final ensemble uses `convnext_xlarge.fb_in22k_ft_in1k` and `convnext_large.fb_in22k_ft_in1k` (`scripts/bouchet/n5k_phase2.txt`, `n5k_phase2b.txt`).
- Resolution: 448x336 (W x H) (`n5k_cache.py:29`; `test_n5k_models.py:17` uses (336,448)). A 640x480 cache was tried and did not help (XL at 640x480 val mean5 12.19 vs 12.08, `docs/n5k_preregistration.md:47`).
- Output heads: a single linear head, 5 outputs (mass, kcal, fat, carb, protein) (`n5k_train.py:40,50`). Optional extras not used in the final 15: auxiliary ingredient-grams head (`--ingr-aux`, `n5k_train.py:174-177,226-244`), composition head (`--comp`, density x mass, `n5k_train.py:172-173,210-220`), dual-branch late fusion with a separate depth backbone (`DualBranch`, `n5k_train.py:82-99`, NuNet/IGSMNet style), learned per-target uncertainty weighting (`--uncertainty`), per-target loss weights, layer-wise LR decay for ViTs (`llrd_groups`, `n5k_train.py:67-79`). Rounds 12-14 tried these (`results/n5k/README.md:166-208`); none is in the pre-registered ensemble.
- Targets: `log1p` of each of the 5 quantities, standardised using train mean/std (`n5k_train.py:13,210-224`). Decode: `expm1(z*sd+mu)` clamped at 0 (`n5k_train.py:216-220,285`).

### 2c. Loss
- `--loss log` (default): L1 on the standardised log1p targets (`n5k_train.py:310-311`). Used for A1 and B1.
- `--loss raw`: L1 on raw values divided by the train mean, i.e. the MAE-% metric itself; log-scale L1 shrinks big dishes (`n5k_train.py:13-15,313-316`). Used for A2.
- `--loss mix`: mean of the two. Equal weight across targets by default (`n5k_train.py:319`).
- Auxiliary ingredient loss is smooth-L1 with weight `--ingr-aux`, when enabled (`n5k_train.py:336-337`).

## 3. Training

- Script: `pipeline/eval/n5k_train.py`; cluster job lists in `scripts/bouchet/n5k_phase1.txt`, `n5k_phase1b.txt`, `n5k_phase2.txt`, `n5k_phase2b.txt`, `n5k_sweep.sbatch`.
- Optimiser: AdamW, lr 2e-4, weight decay 0.05, drop-path 0.1, batch 16, 40 epochs default (80 for set B), 2-epoch linear warm-up then cosine decay, grad-clip 1.0, fp16 autocast (Turing has no bf16), channels-last (`n5k_train.py:154-159,261-268,341-343`). Optional EMA (`--ema`) and gradient accumulation / checkpointing for large backbones.
- Augmentation (metric-safe): per-sample random flips, any-angle rotation, small shifts (+-6%), brightness/contrast jitter on RGB only; never scaling, because pixel size carries portion size. Extra channels use nearest sampling with the same geometric transform (`n5k_train.py:14-17,124-141`).
- Splits (`n5k_train.py:197-206`): `depth_train_ids` filtered to dishes with cache and metadata; a permutation seeded by `--split-seed` (default 0) holds out `val_frac` = 10% (2,480 train / 275 val) to choose the epoch; `--full` trains on all 2,755 with no val and keeps the last epoch (`n5k_train.py:168-169,203,363`). `depth_test_ids` is scored once at the end with 4-flip TTA (`n5k_train.py:17-19,389-390`); `--no-test` skips the test forward entirely (`n5k_train.py:188-189`).
- Epoch selection (non-full): mean % MAE of mass and kcal on val (`--select masskcal`), or all five (`all5`) (`n5k_train.py:178-179,358-359`). For `--full` runs the last epoch is kept.
- Outputs per run: `best.pt`, `summary.json` (args, git commit, log, val/test scores), `val_predictions.csv`, `test_predictions.csv` (`n5k_train.py:371-406`).
- Ensemble logic: `pipeline/eval/n5k_predict.py` loads each run (`best.pt` + `summary.json` args), reconstructs the train mean/std from the run's own split (`train_ids`, `n5k_predict.py:35-39,54-55`), applies the same 4-flip TTA and decoding, and averages per-dish predictions with equal weight (arithmetic mean) (`n5k_predict.py:42-72,112`). `--split test` refuses to run without `--i-am-phase3` (`n5k_predict.py:93-94`); `--split val` is undefined for `--full` runs (`n5k_predict.py:29`). Dual-branch and ingredient-aux runs are not supported there (`n5k_predict.py:45`).
- Older ensemble script `pipeline/eval/n5k_ensemble.py` averages in log1p space (geometric mean) over saved `test_predictions.csv` (`n5k_ensemble.py:26`); this was used in rounds 1-14 (the 16/17-model averages, `results/n5k/README.md:178-208`). The Phase 3 ensemble uses the arithmetic mean in `n5k_predict.py`. [inferred difference; both are equal-weight]
- `pipeline/eval/n5k_collect.py`: tabulates val % MAE across `<config>_s<seed>/summary.json` runs as mean +- sd over seeds, sorted by mean5 (`n5k_collect.py:1-32`). Used to rank Phase 1 / 1b configs on validation only.
- `pipeline/eval/test_n5k_models.py`: CPU smoke test; builds each Phase 1 arch (no weights, no data) with 6 input channels at 336x448, checks the output is (1,5), and checks ViT LLRD groups are complete with sane learning-rate range (`test_n5k_models.py:1-34`). Archs listed: ConvNeXt-B/L/XL, DINOv3-L, SigLIP2-L (`test_n5k_models.py:12-13`).
- Other N5k-adjacent scripts (not part of the learned baseline): `n5k_features.py` / `n5k_regress.py` (frozen DINOv2-L + small head; image-only 15.5 mass / 20.1 kcal, `results/n5k/README.md:100-109`), `n5k_masks.py`, `n5k_cache.py`, `n5k_density_fit.py` (section 6c).
- Hardware: Phase 3 ran on a single GPU (job log shows an H100 80GB), `scripts/bouchet/n5k_phase3.sbatch`, 1 h limit.

### Development history before pre-registration (rounds 1-14, 2026-10-05 to 10-17)
Source: `results/n5k/README.md:94-208`, `results/n5k/EXPERIMENTS.md` (953 lines, not read in full).
- Geometry-only baselines (single overhead frame volume x density) are poor: 41.9% mass MAE with one density, 25.8% mask-area with true ingredient fractions; mask area beats volume on one frame (`results/n5k/README.md:29-39,60-92`).
- Fine-tuned ConvNeXt-T: rgb 12.2% mass, rgbd 11.3%, rgbd_thick 10.7%; backbone size the steadiest gain (`results/n5k/README.md:116-136`). SAM 3 masks: ConvNeXt-S full-data 9.6% mass / 13.8% kcal (`results/n5k/README.md:140-156`).
- Rounds 12-14: ingredient auxiliary head, composition head, dual-branch depth encoder, 100/150 epochs, target weighting; 16-model average mass 9.0 / kcal 13.1 / fat 21.2 / carb 19.7 / protein 20.4 (mean 16.7); 17-model average 9.0 / 13.0 / 21.1 / 19.6 / 20.3 (mean 16.6) (`results/n5k/README.md:166-208`). Rounds 7-11 selected ensembles using test numbers, so only fixed-rule averages are quoted (`docs/midterm/RESULTS.md:162`, `docs/progress_report_2026-10-20.md:28`, `:155`). This is a known hygiene problem and is the reason for the pre-registration.

## 4. Pre-registration and the phase system

Source: `docs/n5k_preregistration.md` (written 2026-10-17 16:58 EDT, before any Phase 2/1b result and before any evaluation on `depth_test_ids`, lines 3-5).

| Phase | What | Test touched? | Source |
|---|---|---|---|
| 1 | Validation-only sweep, 275-dish val, 2 seeds, 40 epochs, SAM 3 cache: ConvNeXt-XL log 12.08, ConvNeXt-L raw 12.64, ConvNeXt-L log 12.77, ConvNeXt-B log 13.57, SigLIP2-L 14.43, DINOv3-L 15.03 (val mean5) | No (`--no-test`) | prereg:7-18 |
| 1b | Validation-only: ConvNeXt-XXL, XL at 640x480, XL at 80 epochs, ViT lr retune. Results: XL 80 ep 11.34, XL 640x480 12.19, SigLIP2-L llrd 0.9 13.34, DINOv3-L llrd 0.9 13.61, XXL 16.18 | No | prereg:29-32,47 |
| 2 set A | Full-data (2,755 dishes, no val, last epoch), seeds 0-4: A1 ConvNeXt-XL log, A2 ConvNeXt-L raw; 10 models | No (`--full --no-test` does no test inference) | prereg:20-27, `n5k_phase2.txt` |
| 2 set B | B1 = ConvNeXt-XL log, 80 epochs, `--full --no-test`, seeds 0-4; 5 models. B2: none (no candidate improved the 80-epoch pair's val-ensemble by the preset 0.1 mean5; best was DINOv3-L at -0.07 from one model) | No | prereg:45-62, `n5k_phase2b.txt` |
| 3 | Single test evaluation on 507 `depth_test_ids` with `eval.n5k_predict --split test --i-am-phase3`, user approval required, nothing retuned afterwards | Once | prereg:41-43, `n5k_phase3.sbatch` |

Locked before test:
- Primary ensemble: equal-weight average of per-dish predictions of all Phase 2 full-data models (A + B, all seeds) = 15 models (prereg:36,64).
- Primary single-model result: config with best val mean5, mean +- sd over its 5 seeds (prereg:37).
- Metrics: MAE as % of test mean for mass, kcal, fat, carb, protein, plus mass+kcal mean and five-target mean (prereg:38).
- Bar: NuNet (arXiv:2406.01938) 8.72 / 12.80 / 19.67 / 18.66 / 18.42 (mean 15.65), and the rule "beat all five targets or their mean" (prereg:39; the rule is restated at `docs/progress_report_2026-10-20.md:145`).
- Safeguards in code: the Phase 3 job aborts if `metrics.json` already exists (`scripts/bouchet/n5k_phase3.sbatch`: `ABORT ... test already evaluated`); `n5k_predict` refuses `--split test` without the flag (`n5k_predict.py:93-94`).
- Caveat on the process: the prereg's Phase 1 val results and Set B decision rest on 1-2 models and a 275-dish val set that later proved leaky (section 7); the prereg itself notes differences of a few hundredths are noise (prereg:62).

## 5. Results

### 5a. Phase 3 test (507 dishes, single evaluation, job 29911924)
Source: `results/n5k/phase3/metrics.json`; job log `results/n5k/phase3/job_29911924.log`. MAE as % of test mean (test mean: mass 198.5 g, kcal 255.5, fat 12.8 g, carb 19.7 g, protein 17.5 g).

| System | n models | mass % | kcal % | fat % | carb % | protein % | mass+kcal | mean5 |
|---|---|---|---|---|---|---|---|---|
| PRIMARY ensemble | 15 | 9.51 | 12.82 | 20.61 | 19.40 | 19.69 | 11.17 | 16.41 |
| Group A1 (ConvNeXt-XL log) | 5 | 9.63 | 12.86 | 21.05 | 19.48 | 20.16 | 11.24 | 16.63 |
| Group A2 (ConvNeXt-L raw) | 5 | 9.56 | 13.18 | 20.78 | 20.03 | 19.61 | 11.37 | 16.63 |
| Group B1 (ConvNeXt-XL 80 ep) | 5 | 9.62 | 12.83 | 20.64 | 19.21 | 19.87 | 11.23 | 16.43 |
| Single models (15) | 1 | 9.37-10.07 | 12.68-13.50 | 20.32-21.89 | 19.12-20.55 | 19.43-21.10 | 11.22-11.76 | mean 16.77, sd 0.20 (range 16.34-17.20) |
| NuNet (published) | - | 8.72 | 12.80 | 19.67 | 18.66 | 18.42 | - | 15.65 |
| Nutrition5k paper | - | 13.7 | 16.5 | - | - | - | - | - |

Raw MAE of the primary ensemble: mass 18.88 g, kcal 32.76, fat 2.64 g, carb 3.82 g, protein 3.44 g.

Reading:
- The ensemble is behind NuNet on every target (kcal 12.82 vs 12.80 is the closest, 0.02 pt) and on mean5 (16.41 vs 15.65). The pre-registered rule "beat all five or the mean" is not met (`docs/midterm/RESULTS.md:149`, `docs/progress_report_2026-10-17.md:187`).
- It does beat the original Nutrition5k baseline (13.7 / 16.5) and, from the README, DPF-Nutrition (10.6 / 14.7) on mass and kcal (`results/n5k/README.md:158-160`).
- Ensembling helps only a little: single-model mean5 16.77 +- 0.20 vs ensemble 16.41; the three groups (16.63, 16.63, 16.43) are within noise, so config choice mattered little (`docs/progress_report_2026-10-17.md:187`). Of the three, ConvNeXt-L raw loss is best on mass for single seeds (9.37) and worst on kcal.
- Primary single-model result as defined in the prereg (best-val config, mean +- sd over 5 seeds) is cnx80_log (B1) by val; its test per-seed mean5 values are 16.34-16.69 (mean 16.60) from `metrics.json` [computed from the five `SECONDARY_single_cnx80_log_full_s*` entries].

### 5b. Earlier (non-pre-registered) numbers, for context
- Earlier 16-model average (rounds 1-14): mass 9.0, kcal 13.1, fat 21.2, carb 19.7, protein 20.4 (mean 16.7) (`results/n5k/README.md:178-186`, `docs/progress_report_2026-10-20.md:28-36`). `docs/progress_report_2026-10-17.md:172-174` quotes a 17-model average (9.0 / 13.0 / 21.1 / 19.6 / 20.3) and README line ~205 matches; the 10-20 report quotes 16 models. The two are consistent with each other except for model count. Mass is nominally better here (9.0 vs 9.51), but the earlier numbers come from models and ensemble rules developed while looking at test (rounds 7-11 picked ensembles on test), so only the Phase 3 result is a clean test number.
- Frozen DINOv2-L + head: image only 15.5 mass / 20.1 kcal (much worse than fine-tuned) (`results/n5k/README.md:100-108`).
- Phase 1 val ranking (ConvNeXt-XL > L > B > SigLIP2-L > DINOv3-L): the 40 to 80 epoch change (12.08 to 11.34) is why B1 was added.

### 5c. Geometry-only (non-learned) N5k results
`results/n5k/summary.json`, `README.md:29-39`: with fitted density the volume-from-single-frame mass MAE is 41.9% (container), 36.7% (mask area, no depth); with oracle ingredient names 25.8% (area) / 30.5% (container). Published N5k volume-scalar learned model is 13.7%. This showed a single overhead frame's plane-based volume is worse than mask area, motivating the multi-view scan (`results/n5k/README.md:74-75,85-89`).

### 5d. Per-ingredient density fit on N5k
`pipeline/eval/n5k_density_fit.py` (330 lines): volume-additive mixture, V_d = sum m_di * s_i (s = 1/rho), fitted by bounded least squares with ridge toward the USDA prior, Huber IRLS, lambda by 5-fold CV on train, test scored once, bootstrap CIs; `--selfcheck` synthetic recovery test (`n5k_density_fit.py:1-23`). Results (cluster-only, `docs/midterm/RESULTS.md:164-176`): test mass MAE with true fractions: one global density 69.7 g / 35.1%; USDA prior 86.1 g / 43.4%; USDA x scalar 60.4 g / 30.4%; fitted 48.2 g / 24.3%; repo `eval.density` 46.1 g / 23.2%. These are effective top-view densities, not reused in the 3D pipeline (`docs/midterm/METHODS.md:57`).

## 6. Application to real iPad scans

### 6a. How `pipeline/eval/real_n5k.py` works
Two stages (`real_n5k.py:1-11`): `render` (CPU) and `predict` (GPU).

1. Pick frame (`pick_frame`, lines 32-41): among ARKit frames with tracking "normal", the one whose optical axis is closest to gravity (world -y). Tilt from vertical reported (6.2 and 9.8 degrees for the two scans, `docs/progress_report_2026-10-17.md:191`).
2. Back-project (`world_points`, 44-62): upsample the 256x192 LiDAR depth to RGB resolution, drop low-confidence and depth-edge flying pixels, build world points.
3. Table plane: gravity-aligned support-plane fit (`fit_support_plane`, 6 mm threshold) on 60k sampled points; table height = median y of near-plane points (72-75).
4. Dish centre: centroid of points 1-15 cm above the table within 0.30 m of the principal-ray hit (77-81).
5. Virtual camera (82-102): looks straight down (-y), placed `--cam-h` above the table, with N5k intrinsics (F_PX about 464 px, 640x480). Points are splatted far-to-near to make a virtual RGB and depth image; small pinholes (1-3 px) are inpainted (103-107).
6. Camera height: default 0.319 m = 0.359 (N5k camera height) - 0.04 (N5k dishes sit on a ~4 cm scale, so the table plays the scale top and food gets N5k pixel size) (`real_n5k.py:7-10`). 0.359 m is run as a sensitivity check.
7. `predict` (124-214): SAM 3 on the virtual RGB with generic prompts "food", "plate", "bowl" (threshold 0.4, IoU > 0.6 dish drop; same rule as `n5k_masks_sam3`) (133-156); channels built exactly as `n5k_cache.one` via `thickness()` (161-169; resize to 448x336, scales 10 / 20 / 1); then loads all 15 Phase 2 checkpoints from `results/n5k/phase2/{cnx_log_full,cnl_raw_full,cnx80_log_full}_s0-4/best.pt`, recomputes each run's train mean/std via `n5k_predict.train_ids`, runs 4-flip TTA, and averages with equal weight (171-192).
8. Outputs per scan: `prediction.json` (ensemble pred for mass/kcal/fat/carb/protein, per-model SD, per-group means, per-model predictions, render info, SAM counts), `overhead_frame.jpg`, `virtual_rgb.png`, `virtual_depth.npy`, `render_info.json`, `model_input_rgb.png`, `model_input_mask_overlay.png`, `model_input_panels.png` (rgb, depth, h_counter, thick, mask panels) (110-114,193-214).
- Output is dish-level only (no per-item mass). Cluster wrapper `scripts/bouchet/real_n5k.sbatch`, job 29917459 on `gpu_devel`, 8:49 (`docs/progress_report_2026-10-17.md:191`).

### 6b. Results on the real scans
Source: `results/real_alt/n5k/summary.json`, `docs/midterm/RESULTS.md:207-221`. Two scans (20261017_212836 on a plate, 20261017_213105 on a paper towel), same meal: one kiwi (95 g) + sweet potato (270 g after correction) = 365 g (`docs/midterm/RESULTS.md:208`). The 10-17 progress report quotes 375 g (kiwi 95 + sweet potato 280) (`docs/progress_report_2026-10-17.md:196-197`); the later RESULTS.md uses the confirmed 270 g / 365 g. Use 365 g.

| Scan | cam_h | Mass g | kcal | Error vs 365 g | Per-model SD g |
|---|---|---|---|---|---|
| 212836 plate | 0.319 | 172.3 | 251.1 | -52.8% | 9.5 |
| 212836 plate | 0.359 | 141.7 | 209.7 | -61.2% | 9.2 |
| 213105 paper towel | 0.319 | 142.0 | 247.9 | -61.1% | 10.1 |
| 213105 paper towel | 0.359 | 115.3 | 212.6 | -68.4% | 7.9 |

Assessment (`docs/midterm/RESULTS.md:219-221`, `docs/progress_report_2026-10-17.md:200-206`):
- The error is a shared bias (per-model SD about 10 g), not noise.
- Camera height moves the estimate by about 18-19% and is unknown for an iPad scan, so any single number is soft.
- Training dishes average about 199 g, so a 365 g meal is outside the range the models saw, which alone pushes predictions down.
- Domain gap: iPad 256x192 LiDAR depth vs RealSense, no-data strips, bare table, different lighting. SAM 3 masks looked clean by visual check only.
- Two scans of one meal is an anecdote, not a benchmark.
- The progress report says "2.2x (plate) to 2.6x (paper towel)" underprediction, consistent with 375 g truth; vs 365 g it is 2.1x and 2.6x [inferred arithmetic].

### 6c. Comparison against the pipeline's estimates
Source: `docs/midterm/RESULTS.md:236-253` (demo job 29970341; figure `figures/results_demo_vs_baseline.png`).

| Scan | Method | Mass g | Mass err vs 365 g | kcal | kcal err vs 290 |
|---|---|---|---|---|---|
| 212836 | FoodScan pipeline | 343 | -6.0% | 271 | -6.6% |
| 212836 | N5k ensemble (0.319 m) | 172 | -52.9% | 251 | -13.5% |
| 213105 | FoodScan pipeline | 314 | -14.0% | 250 | -13.8% |
| 213105 | N5k ensemble (0.319 m) | 142 | -61.1% | 248 | -14.5% |

- Mass: the pipeline is 6% and 14% low; the N5k ensemble is 53% and 61% low. Pipeline errors are all under-estimates (`RESULTS.md:251`).
- kcal: both are 6-15% low, but the N5k kcal is close only because its kcal/mass relation differs from the USDA table; this was not investigated and "should not be read as skill" (`RESULTS.md:252`). Truth kcal 290 comes from the CSV per-100 g rows applied to the true masses (`RESULTS.md:226`), not a weighed kcal.
- Role in the thesis: it is the RQ1 baseline "single overhead frame vs scan" on real data and supports the claim that image-only N5k models do not transfer to iPad meals (`docs/progress_report_2026-10-17.md:206,231`; `docs/progress_report_2026-10-20.md:17,145`). It is also positioned as a side claim: beat NuNet only if the model average wins on all five targets or the mean (`progress_report_2026-10-20.md:145`), which Phase 3 did not do.

## 7. Known limitations, val-test gap, flags

1. Val-test gap (`results/n5k/phase3/val_test_gap.md`, post-hoc, nothing retrained): val mean5 11.19 vs test 16.41. N5k dishes were scanned incrementally, so the same plate appears in several dish_ids seconds apart (dish_id = unix timestamp). The random 10% val carve-out keeps siblings in train; the official test split does not (lines 8-9). Nearest-train gap: val median 36 s (82% within 60 s), test median 255 s (4% within 60 s) (lines 10-11). Within a gap bin val and test agree (<60 s: 9.7 vs 8.0; 60-600 s: 17.4 vs 17.6) (lines 13-19). Reweighting val to test's gap distribution gives 17.4 (5 bins) / 17.9 (3 bins), so at least 90% of the gap is sibling leakage (line 20). Other factors: ingredient novelty about 0.5 pt, denominator effect at most 0.5 pt, outliers, input pipeline and selection optimism about 0 (lines 26-55). Macros show a bigger gap (carb 10.7 to 19.4) because a sibling gives away composition (line 22).
2. Consequence for the prereg: Phase 1/1b/Set B decisions were made on this leaky val, so absolute val numbers are meaningless and only the ranking is usable ("rankings held across rounds") (lines 61-62, `results/n5k/README.md:135-136`). Recommendation: group val by capture session (gaps > 10-15 min), pre-register a leak diagnostic (share of val dishes with a train sibling within 60 s, expect about 4% not 82%), and use grouped k-fold if sub-0.3-point differences matter (`val_test_gap.md:57-62`). Scheduled for early Nov (`docs/progress_report_2026-10-17.md:244`, risk 8 at `:230`).
3. Behind NuNet on every target. NuNet's test set may not be exactly `depth_test_ids` (it is "the split of [9] minus three test images duplicated in training"), so the comparison is close but not guaranteed identical (`results/n5k/README.md:174-176`, `docs/midterm/RESULTS.md:149`, tagged [verify] / [unc]).
4. Test hygiene: rounds 7-11 selected ensembles on test; only fixed-rule averages and the Phase 3 result are quoted (`docs/progress_report_2026-10-20.md:155`). The "Phase 1 results" in the prereg are cited, not re-read from the Phase 1 summaries (`docs/midterm/RESULTS.md:2b` heading, line ~151).
5. Fat/carb/protein are weak (about 19-21% MAE) because they depend on composition that a single overhead view cannot see; naming accuracy is flagged as the largest unmeasured lever (`docs/progress_report_2026-10-20.md:36`).
6. Model-count inconsistencies across docs: 15 (prereg, Phase 3), 16 and 17 (rounds 1-14 averages). Only 15 is the pre-registered, clean-test ensemble.
7. Meal truth mismatch: 375 g vs 365 g in different documents (sweet potato 280 g vs 270 g). The later RESULTS.md and `summary.json` (`err_vs_365_pct`) use 365 g.
8. Real-scan limits: only 2 scans of one meal; camera height assumed (0.319 vs 0.359 swings the answer about 19%); meal mass above the training range; LiDAR vs RealSense domain gap (`docs/midterm/RESULTS.md:219-221`).
9. Data availability: Nutrition5k data, cache (`data/cache/n5k_448_sam3b`), Phase 2 checkpoints and `results/n5k/phase2/` are on Bouchet, not in the local repo. Locally present: `results/n5k/README.md`, `EXPERIMENTS.md`, `summary.json`, `per_dish.jsonl`, per-estimator test CSVs, `train/` logs, `regress/`, and `phase3/` (`metrics.json`, four prediction CSVs, job log, `val_test_gap.md`). `results/n5k/phase3/val_test_gap.md` is untracked in git (git status at session start). The N5k density fit result is cluster-only (`docs/midterm/RESULTS.md:165`).
10. Git state: `n5k_predict.py`, `n5k_collect.py`, `n5k_density_fit.py`, `test_n5k_models.py` are untracked; `n5k_train.py` and `real_n5k.py` are modified in the working tree at session start (git status). The 10-17 report plans to commit them in early Nov (`docs/progress_report_2026-10-17.md:244`). This report reads working-tree versions.

## File index

- Code: `pipeline/eval/{nutrition5k,n5k_masks,n5k_masks_sam3,n5k_cache,n5k_train,n5k_predict,n5k_ensemble,n5k_collect,n5k_features,n5k_regress,n5k_density_fit,test_n5k_models,real_n5k}.py`
- Cluster: `scripts/bouchet/n5k_{phase1,phase1b,phase2,phase2b}.txt`, `n5k_phase3.sbatch`, `n5k_sweep.sbatch`, `n5k_density_fit.sbatch`, `real_n5k.sbatch`
- Docs: `docs/n5k_preregistration.md`, `docs/midterm/{RESULTS,METHODS}.md`, `docs/progress_report_2026-10-17.md` (4.6), `docs/progress_report_2026-10-20.md` (3a)
- Results: `results/n5k/{README,EXPERIMENTS}.md`, `results/n5k/phase3/{metrics.json,val_test_gap.md,job_29911924.log}`, `results/real_alt/n5k/summary.json`
