# FoodScan methods (midterm draft)

Pipeline: iPad capture (RGB + LiDAR depth + ARKit poses) -> TSDF fusion -> per-item 3D segmentation (SAM 3 lifted to 3D) -> VLM food naming -> volume (TSDF envelope, and optionally SAM 3D meshes) -> mass via density -> kcal/macros via USDA. A Nutrition5k-trained 2D regression model is the baseline. Parameter values below are read from the code at the cited path; "TODO" marks values another worker fills after the end-to-end demo run.

![FoodScan pipeline from iPad scan to per-item nutrition table. Item names from the VLM also key the density and nutrition lookups.](figures/pipeline.png)
*FoodScan pipeline from iPad scan to per-item nutrition table. Item names from the VLM also key the density and nutrition lookups.*


Ground truth for the two real scans (kiwi + sweet potato, `data/demo_truth.json`): kiwi 95 g / 90.5 mL; sweet potato 270 g / 252 mL; meal 365 g. The 270 g was confirmed by Nate on 2026-10-18; the 280 g (meal 375 g) in the 2026-10-17 progress report was an error.

## 1. Capture (`capture-app/`)
- iPad Pro 11" (iPad14,3), iPadOS 26.6.1, ARKit `sceneDepth` (256x192 float32 LiDAR depth + confidence), 1920x1440 JPEG RGB, 4x4 camera-to-world pose per frame, about 15 fps (`README.md`, `scan format`).
- Why: LiDAR gives metric scale without markers (marker boards were rejected by the user; poses come from software only).
- Orbit protocol: 20-40 s at 25-35 cm, one circle at about 45 degrees plus a top-down pass (`docs/collection_protocol.md`).
- Guards added 2026-10-17 because ARKit tracking can "run away" (metres of fake motion while `trackingState` is normal): tracking reset per recording; readiness gate (tracking normal 1 s, at least 100 feature points, ambient light at least 400, centre depth 0.25-0.8 m); motion HUD (linear green up to 15 cm/s, yellow up to 25, red above); auto-stop when speed exceeds 0.6 m/s for 0.3 s (writes `trackingFailure` to `meta.json`). Thresholds are empirical.
- `meta.json` stores `savedFrames`; compare it against the number of files in `rgb/` before using a scan (see CHALLENGES.md).

## 2. Poses and TSDF fusion (`pipeline/foodscan/loader.py`, `fuse.py`, `depth_odometry.py`)
- Open3D `VoxelBlockGrid` TSDF. Defaults in `fuse.py`: voxel 1.5 mm (`--voxel 0.0015`), every 2nd good frame (`--stride 2`), depth confidence at least high (`--min-conf 2`), max depth 0.8 m. Why 1.5 mm: TSDF fattens convex walls by 1-2 voxels, so volume work needs voxels at or below 1.5 mm (the README example uses 3 mm for quick previews only).
- Pose source `poses="auto"`: `arkit_runaway()` flags a scan if `meta.json` has `trackingFailure` or at least 5 consecutive steps exceed 0.6 m/s. Runaway scans use depth-ICP/feature odometry with table points dropped (`features + table drop`); healthy scans keep ARKit poses. On the worst scan this cut first-vs-last misalignment from 374 cm to about 1.3-1.8 cm; on healthy scans the refinement is worse than ARKit, so it is a fallback only (`docs/progress_report_2026-10-17.md` 4.2).
- Pixel-centre convention: ARKit/COLMAP place pixel centres at +0.5, Open3D uses integer indices; `K_depth` is shifted by half a pixel in `loader.py`.

## 3. Per-item 3D segmentation (`segment.py`, `labels.py`)
- Model: SAM 3 (text-prompted), run per frame in `--mode image` (default for `run_meal --segment`), with co-vote cross-view instance linking (`--linker covote`) and vote weighting `cos+qual` (`DEFAULT_LINKED_WEIGHTING`).
- Prompts and thresholds (`segment.py`):
  - generic concept `"food"` at `FOOD_THRESH = 0.3` (generic food recalls 86% of synthetic items at 0.3 vs 59% at 0.5);
  - per-item name pass at `NAME_THRESH = 0.2`, raised to `VAGUE_NAME_THRESH = 0.3` for one-word category names (meat, fruit, vegetable, sauce, salad, grain, dip, fish);
  - names are simplified to 1-2 words via `SIMPLE_NAMES` (for example kiwi -> "fruit"); banned prompts: food, dish, meal as name prompts;
  - container prompts `plate, bowl, cup` and clutter prompts `fork, knife, spoon, napkin, phone`, both at 0.3, labelled as classes 254/253 so they do not become food.
- Name/prompt split (commit c468b01): SAM 3 gets the simplified prompt but each instance keeps its specific name in `instances.json` (`name` = "kiwi", `prompt` = "fruit"). Reason: the density lookup keys on the name, and the old code lost it.
- Instance naming and claim order (`refine_frame`, `_choose_name`, `SPECIFIC_SHARE = 0.1`): the vague category prompts (fruit, meat, ...) are used for recall and fire on unrelated items, so they must not decide names. Detections are claimed in order of `(vague, -score)`, so specific prompts claim pixels first. `_choose_name` counts name pixels across frames; a non-vague name holding at least 10% of the instance's pixels wins over a vague one, even if the vague name has more pixels, because a specific prompt such as "sweet potato" fires on only 12-40% of its instance (CHALLENGES.md C9). Check: `pipeline/foodscan/test_specific_beats_vague.py`.
- Lift: each frame's mask is projected onto the fused cloud with visibility checking (`depth_tol` 0.01 m, `min_conf` 1, grazing angle under 75 degrees), votes are weighted, and a point needs at least 2 votes (`min_nvotes`). Result is stored in `lift.npz`.
- Why this design: on 40 synthetic scans the co-vote lift scores 0.63 pooled instance mIoU and no tested refiner (PTv3, CRF, fragment merge, SAM 3.1, 3D-guided prompting) beat it, so the learned refiner is paused (`docs/progress_report_2026-10-20.md` 3(d)).

## 4. VLM naming (`naming.py`, `eval/naming_bench.py`)
- Model used in the end-to-end demo: Qwen3-VL-8B-Instruct served by vLLM (`vllm serve`, `--max-model-len 16384`, `--gpu-memory-utilization 0.85`, at most 5 images per prompt), weights loaded offline from the local Hugging Face cache (compute nodes have no internet). Entry point `naming.name_scan()` via `eval/demo_names.py`.
- Input: 3 views (`pick_views(scan, 3)`: the most overhead frame, the frame 1/4 of the scan later and the frame 1/2 of the scan later). The benchmark code defaults to 2 views, and multi-view mode there uses an overhead frame plus K=4 side frames.
- Decoding: OpenAI-compatible endpoint with JSON-schema constrained decoding (`strict`), `specific` prompt (most specific common name, no category words such as fruit/meat/produce). If any returned name is in the `GENERIC` set, `name_scan()` re-asks with those words listed as forbidden, up to 2 retries (`retries=2`); names still generic after that are dropped.
- Other backends exist for the benchmark: `gemini` (default `gemini-3-flash-preview`, temperature 0, thinking level minimal, max 2000 output tokens), `responses` (OpenAI Responses API, reasoning effort none for gpt-6-luna and low for gpt-6.1-sol), `openai` (any compatible endpoint, here Qwen3-VL on vLLM).
- Prompts: `base` (item list), `atomic` (decompose composite dishes, 1-3 word segmentation-ready names, prep, area fraction, plus a `hidden` ingredient list), `specific` (used by `name_scan()` and the demo). Why `atomic` in the benchmark: it raised F1 for every model tested (RESULTS.md section 1); model choice mattered less than the prompt.
- Pipeline order in the demo: vLLM starts first, names both scans, then is killed to free the GPU for SAM 3 (`scripts/bouchet/demo.sbatch`). `run_meal --vlm-names` runs the same step inside one process. If vLLM fails, `demo.sbatch` falls back to `FALLBACK_NAMES="kiwi,sweet potato"` with a WARNING and records `names_source: fallback`; the demo runs reported here used `names_source: vlm`.
- Measured in the demo: 1.6-3.6 s per scan (RESULTS.md section 7). Naming accuracy on real plates is still only these two scans.

## 5. Volume (`volume.py`, `container.py`)
- Support surface: robust RANSAC plane through the table (tilt on the two real scans 0.83 and 0.35 degrees), or a pre-scanned empty-container template registered by occlusion-aware ICP.
- Per-item volume: mesh-prism volume of the item's labelled mesh crop above the support surface. This is an envelope volume (visible top surface closed down to the support), which includes unseen-underside overshoot.
- Envelope-to-solid ratios (`density_table.ENVELOPE_RATIO`, medians of GT envelope/solid on synthetic hard_v12): single 1.28, pile 1.18, pieces 1.08, solid 1.08, puree/liquid 1.0, topping 3.5, leaf 15.
- SAM 3D alternative (RQ3; `pipeline/eval/sam3d_real/`, `scripts/bouchet/sam3d_real*.sbatch`): SAM 3D Objects generates a mesh per item from one RGB view + mask, with either the LiDAR pointmap (`pm`) or its own MoGe monocular depth (`mono`). The mesh is placed in the world by ICP against the masked LiDAR points, clipped at the support plane and voxel-filled for volume. Reported modes: `raw` (ICP scale), `extent_matched` (mesh rescaled to the LiDAR extent), `aligned`. Runs on H100 with the `envs/sam3d` environment (Python 3.11, torch 2.5.1+cu121). The motivation is that the iPad orbit never sees the underside, so round items such as the kiwi are over-counted by the envelope.
- Underside heuristics (`underside.py`: ellipsoid, mirror, slice) are an experimental alternative; see `docs/research_shape_completion.md`.

## 6. Mass via density (`density_table.py`, `data/density/bulk_density.csv`)
- Table: 163 foods (`docs/density.md`); 131 rows from USDA FoodData Central SR Legacy household measures (gram weight / measure volume), 32 flagged author estimates; material density for 144 rows from Rahman / Choi-Okos. Kinds: pile, pieces, leaf, puree, liquid, solid.
- Matching: normalise case/plural, synonyms, head-noun containment (last word must agree), then difflib at least 0.88. An empty query is guarded (see CHALLENGES.md).
- Kind inference (`infer_kind`): countable whole items (head noun in `WHOLE_HEADS` such as kiwi, apple, potato, egg, with no cut-up word such as sliced, mashed, salad, fries, rice) are kind `single`. The generic SAM 3 name "food" is treated as no hint.
- Mass rules (`RULE_BY_KIND`): pile, pieces, puree, liquid and solid use `envelope x bulk density`; `single` and `leaf` use `envelope / ratio x material density` (for example kiwi: 121.2 mL / 1.28 x 1.0 g/mL = 94.7 g); thin layers below 4 mm height use `footprint x thickness (topping 1.5 mm, leaf 2.0 mm) x material density`. Unknown whole items fall back to 1.0 g/mL.
- Why: a bulk density includes air between cut or loose pieces and is wrong for a whole fruit. With the pile default 0.613 g/mL the two real scans came out 33-39% low in total (progress report 4.3).
- Nutrition5k-fitted densities (`eval/n5k_density_fit.py`): per-ingredient effective top-view densities fitted as a correction to the USDA table. They apply to the 2D overhead setting, not to the 3D envelope pipeline, so they are not wired into `run_meal`.

## 7. Nutrition (`nutrition.py`, `data/nutrition_local.csv`)
- Local first: `nutrition.local_per100g(name)` reads `data/nutrition_local.csv` (21 foods, USDA FDC per 100 g: kcal, protein, carb, fat, with a `source` column). Lookup is an exact match on the item name, then the longest whole-word match. Rows used by the demo: kiwi 61 kcal, 1.14 P, 14.66 C, 0.52 F (SR Legacy 168153, raw); sweet potato 86 kcal, 1.57 P, 20.12 C, 0.05 F (SR Legacy 168482, raw). The online USDA FoodData Central search (`DEMO_KEY` or `FDC_API_KEY`, cached in `fdc_cache.json`) is only a fallback because compute nodes have no internet. Each item records `nutrition_source` (local table row or FDC).
- A missing food yields `None` plus a warning, not 0 (see CHALLENGES.md, "0 kcal").
- kcal = mass_g / 100 x kcal_per_100g, and likewise for macros. The per-item kcal and macros are summed for the meal total.
- Status note: these edits to `nutrition.py` and `run_meal.py` were uncommitted when this draft was written; TODO confirm the commit hash.

## 8. Nutrition5k regression baseline (`eval/n5k_train.py`, `eval/n5k_predict.py`, `docs/n5k_preregistration.md`)
- Task: predict dish mass, kcal, fat, carb, protein from the overhead RGB-D frame; metric is MAE as a percentage of the split mean; official `depth_test_ids` (507 dishes).
- Input: 448x336 RGB plus height-above-counter, thickness and SAM 3 food-mask channels (`rgbd_thick`).
- Recipe: lr 2e-4, weight decay 0.05, drop-path 0.1, 40 epochs (80 for set B), batch 16, log loss or raw loss; ConvNeXt-L and XL (ImageNet-22k) backbones; ViT-L (DINOv3, SigLIP2) tried in Phase 1 and worse. Validation split: 2480 train / 275 val, split-seed 0.
- Pre-registered ensemble: 15 full-data models (ConvNeXt-XL log, ConvNeXt-L raw, ConvNeXt-XL 80-epoch, 5 seeds each), equal weight, 4-flip test-time augmentation. Test evaluated once (Phase 3, job 29911924).
- On real iPad scans (`eval/real_n5k.py`): choose the most overhead frame, re-render depth from a gravity-aligned virtual camera with Nutrition5k intrinsics at 0.319 m, mask food with SAM 3, run the ensemble. A 0.359 m run tests sensitivity to the assumed height.

## 9. End-to-end driver (`foodscan/run_meal.py`)
`python -m foodscan.run_meal SCAN --segment --names "kiwi,sweet potato" --out result.json` runs fuse -> support -> names -> SAM 3 lift -> volume -> mass -> nutrition and writes per-item JSON (volume, kind, density, density source, confidence, mass, kcal, macros). Cluster wrapper: `scripts/bouchet/real_meal.sbatch` (partitions gpu_devel,gpu_rtx6000, 1 GPU, 48 GB, 30 min).
One-command demo: `sbatch scripts/bouchet/demo.sbatch` (see DEMO.md). It runs naming (vLLM), then `run_meal --segment --names`, then `eval/demo_report.py`, on 1 GPU of `gpu_h100,gpu_h200`.
TODO(final run): final job ID, per-stage timings and hardware once the demo worker's last run finishes.
