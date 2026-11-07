# FoodSeg pipeline reference report

Reference for the thesis author, not thesis prose. Every claim was read from the working-tree code (some files have uncommitted changes: `run_meal.py`, `naming.py`, `segment.py`, `density_table.py`, `nutrition.py`; `underside.py` and `test_specific_beats_vague.py` are untracked). Paths are relative to `pipeline/foodscan/` unless they start with `scripts/`, `pipeline/eval/`, `data/` or `docs/`. "Truth" numbers quoted from docs are marked as doc-sourced, not re-derived.

## Summary table

| # | Stage | Key params (file:line) | Output |
|---|---|---|---|
| 1 | Scan load | LiDAR 256x192 `loader.py:48`; conf HIGH=2 `loader.py:23`; good frame = `trackingState == "normal"` `loader.py:194` | `Scan.frames` (`Frame` with `T_cw`, `K_depth`, `K_rgb`) |
| 2 | Poses | `auto`: runaway if `trackingFailure` or >=5 steps > 0.6 m/s `loader.py:89,93,99,121` | `scan.pose_source` = arkit / odometry / refined; `scan.bad_mask` |
| 3 | TSDF fusion | voxel 1.5 mm `run_meal.py:54`, stride 2 `run_meal.py:67`, max depth 0.8 m `fuse.py:66`, min conf 2 `fuse.py:65` | `mesh`, `pcd` (in memory only) |
| 4 | Support | plane RANSAC 2 mm, band 2 cm, tilt 2 deg `volume.py:68-70`; container ICP gate fitness >= 0.15, RMSE <= 3 mm `container.py:93-94` | `plane`, optional `support`, `reg_info` |
| 5 | VLM naming | `specific` prompt `naming.py:53`; 3 views `run_meal.py:65` / `demo_names.py`; 2 retries `naming.py:202` | `names.json` / names list |
| 6 | SAM 3 detect | food 0.3, name 0.2 (vague 0.3), aux 0.3 `segment.py:63-69`; image side 1008 `segment.py:448`; max 40 instances `segment.py:448` | raw per-frame maps (ids >= 1000) |
| 7 | Per-frame merge | split_iou 0.7, split_area 0.05, name_cover 0.5, add_thresh 0.5, min_px 30 `segment.py:218-220`; `SPECIFIC_SHARE` 0.1 `segment.py:65` | refined per-frame maps + name pixel counts |
| 8 | Cross-view link | co-vote, cosine, average linkage, cut 0.8 `segment.py:944`, `labels.py:369`; min_frames 2, max_ids 252 `segment.py:943` | `masks/NNNNNN.png`, `instances.json`, `concepts.json` |
| 9 | 3D lift | depth_tol 1 cm, min_conf 1, grazing 75 deg, min_nvotes 2 `labels.py:651-652`; weighting `cos+qual` `labels.py:685` | `lift.npz`; per-point `labels` |
| 10 | Volume | prism min_height 1 mm `volume.py:211`; label crop >= 2 of 3 vertices, min_faces 50 `volume.py:259,270`; ENVELOPE_RATIO `density_table.py:167` | `volume_envelope_ml`, `volume_solid_est_ml`, `kind`, footprint, height |
| 11 | Mass | RULE_BY_KIND `density_table.py:181`; thin layer < 4 mm `density_table.py:173`; RULE_CONFIDENCE `density_table.py:185` | `mass_g`, `mass_rule`, `density_*`, `mass_confidence` |
| 12 | Nutrition | local CSV first `run_meal.py:216`, FDC fallback `run_meal.py:218-225`; kcal = per100 x mass/100 `run_meal.py:231-232` | `kcal`, `protein_g`, `carb_g`, `fat_g`, `nutrition_source` |
| 13 | Outputs | `result.json` `run_meal.py:289-292`; `lift.npz`; masks; demo PNGs + `nutrition.{md,json}` `demo_report.py:6` | see stage 13 |

Optional / flagged paths: `--container`, `--masks`, `--names`, `--vlm-names`, `--segment`, `--seg-mode video`, `--linker repair`, `--weighting`, `--boundary-refine`, `--seg3d-ckpt`, `--smooth-radius`, `--no-id-repair`, `--mass-rule legacy`, `--poses`, `--depth depth_hr`, `--voxel`, `--up z`, `--no-nutrition` (`run_meal.py:244-278`). SAM 3D and `underside.py` are off the main path (see "Experimental paths").

## Orchestration: what actually runs

`scripts/bouchet/demo.sbatch` is the job; it wraps `run_meal` (`demo.sbatch:93`) and `demo_report.py` (`demo.sbatch:97`). Call chain inside `run_meal.run` (`run_meal.py:52`):

1. `Scan(scan_dir, poses, depth)` (`:62`)
2. optional `name_scan(pick_views(scan, 3))` if `vlm_names` and no `names` (`:63-66`; not used by the demo, which names in a separate process)
3. `fuse(scan, voxel, stride=2)` (`:67`)
4. `fit_support_plane_info(pts, up_hint)` (`:69`), optional `ContainerTemplate` (`:76-91`)
5. optional `segment_scan(...)` (`:109-113`) then `load_masks` and `lift_for_meal` (`:114-127`)
6. per-label crop, volume, geometry (`:157-177`)
7. `estimate_mass` (`:202-209`)
8. nutrition (`:213-236`), totals (`:238`), return dict (`:239-241`)

The demo uses defaults for everything except `--segment --names "<names>" --out`. So it runs: poses auto, voxel 0.0015, no container (plane support), seg-mode image, linker covote, weighting auto -> `cos+qual`, no boundary refine, no seg3d, mass rule envelope, nutrition on (`demo.sbatch:93`).

---

## 1. Scan capture and loading

**What it does.** An iPad Pro (ARKit `sceneDepth`) records RGB, LiDAR depth, depth confidence and a 4x4 camera-to-world pose per frame; `Scan` reads the directory and converts poses from ARKit camera convention (+Y up, -Z forward) to OpenCV (+Y down, +Z forward) by right-multiplying with `diag(1,-1,-1,1)` (`loader.py:21,178`). `Frame` lazily loads RGB, depth and confidence from disk.

**Key parameters.**
- Layout: `meta.json`, `frames.jsonl`, `rgb/NNNNNN.jpg`, `depth/NNNNNN.f32`, `smooth_depth/`, `conf/NNNNNN.u8` (`loader.py:1-9`). Depth is float32, 256x192 for plain LiDAR (`loader.py:48`, `lidar_size`); `K_depth = diag(dw/rw, dh/rh, 1) @ K` (`loader.py:165`).
- Half-pixel shift: `K_depth[0,2] -= 0.5`, `K_depth[1,2] -= 0.5` because ARKit pixel centres sit at +0.5 and Open3D indexes integers (`loader.py:166-171`). `K_rgb` keeps the ARKit convention for SAM 3 / PromptDA.
- Confidence codes `CONF_LOW, CONF_MEDIUM, CONF_HIGH = 0, 1, 2` (`loader.py:23`). `masked_depth(min_conf=CONF_HIGH)` zeros low-confidence pixels, optionally far pixels, and non-finite pixels (`loader.py:76-86`).
- `good_frames(stride)`: only frames with `tracking_state == "normal"`, every `stride`-th (`loader.py:192-194`).
- Capture-app guards (doc-sourced from `docs/midterm/METHODS.md` section 1, not re-read in Swift except these two): auto-stop when speed > 0.6 m/s sustained about 0.3 s (`capture-app/Sources/ScanRecorder.swift:68-69`) writes `trackingFailure` to `meta.json`; `savedFrames` counter (`ScanRecorder.swift:27,263`). Orbit protocol 20-40 s at 25-35 cm (METHODS.md).

**Inputs / outputs.** In: scan directory. Out: `Scan` with `.frames: list[Frame]`, `.meta`, `.pose_source`, `.bad_mask`. `Frame` fields: `index`, `timestamp`, `tracking_state`, `K_rgb`, `K_depth`, `T_cw`, `rgb_size`, `depth_size` (`loader.py:26-36`).

**Fallbacks / errors.**
- `depth="depth_hr"` (`depth_hr/NNNNNN.f32` from `depth_upsample.py`, PromptDA at RGB res): frames without an HR file are dropped (`loader.py:138-139`); `confidence()` nearest-neighbour upsamples the LiDAR confidence (`loader.py:62-74`). Not used by the demo (default `--depth depth`, `run_meal.py:273`).
- Missing confidence file: `confidence()` returns None, `masked_depth` then skips the confidence mask (`loader.py:62-65,81`).
- `fuse` raises `RuntimeError("no frames with normal tracking")` if no good frames (`fuse.py:69-70`).

**Caveats.**
- No loader check that the number of `rgb/` files equals `meta["savedFrames"]`; that check exists only in `demo.sbatch:35-37` (CHALLENGES.md B1 notes the loader assertion was not implemented).
- `Frame.depth_source` and `lidar_size` are dataclass defaults declared after `_dir` (`loader.py:47-48`); `_parse` sets them (`loader.py:182-183`).

---

## 2. Pose handling (auto / arkit / odometry / refined)

**What it does.** `Scan.__init__` chooses where `T_cw` comes from (`loader.py:114-143`). Options: `auto` (default; `None` also means auto, `loader.py:118`), `arkit`, `odometry` (force refinement), `refined` (read a `poses_refined.json`). `pose_source` records the outcome.

**What triggers each.**
- `auto` -> `odometry` if `arkit_runaway(self.dir)`, else `arkit` (`loader.py:120-121`).
- `arkit_runaway` (`loader.py:89-99`): True if `meta.json` has a truthy `trackingFailure`, or if >= `run=5` consecutive pose steps have speed > `max_speed=0.6` m/s (step = norm of position difference vs `max_speed * max(dt, 1e-6)`, 5-wide convolution). Docstring: handheld scans peak about 0.45 m/s, runaways sit at 1.9+ m/s.
- `refined`: loads `SCAN_DIR/poses_refined.json` (`{index: 4x4}`), frames without a pose are dropped (`loader.py:124-126,134-137`).
- `odometry` (`_use_odometry`, `loader.py:145-155`): uses the cache `frames_refined_features_drop.jsonl`; if absent, runs `depth_odometry.refine_scan(method="features", table="drop")` and writes it (`loader.py:147-149`). Asserts the cached indices match the loaded frames ("stale refined cache", `loader.py:151`). Sets `T_cw = transform @ _ARKIT_TO_CV`, `bad_mask` from `refined_bad`, `refined_why`.

**Key parameters (depth odometry, `depth_odometry.py`).** ICP voxel 1.5 cm (`:33`), colored-ICP scales 3 / 1.5 / 0.75 cm (`:34`), max depth 1.5 m (`:35`), `MIN_FITNESS 0.3`, `MAX_RMSE 0.02` (`:36`), local window 5 frames (`:38`), ARKit disagreement 2 cm / 3 deg triggers extra seeds (`:39`, docstring), bad-frame flags `MIN_SUPPORT 0.01`, max step 5 cm / 10 deg per frame, `MIN_INLIERS 30`, `KEY_GAP 4` (`:40-44`); table drop: `TABLE_MARGIN 0.01` m, `MIN_OBJ 300`, `MAX_TILT` 15 deg (`:154-157`). Frame i is registered to frame i-1 seeded with ARKit relative motion (docstring).

**Inputs / outputs.** In: `frames.jsonl` transforms (and depth for odometry). Out: `Frame.T_cw`, `scan.pose_source`, `scan.bad_mask` (all False unless odometry; "frames are never dropped, so indices stay stable", `loader.py:108-109`).

**Fallbacks / caveats.**
- The odometry path is a fallback only: on healthy scans it is worse than ARKit (METHODS.md section 2; docstring of `depth_odometry.py`: on a flat table in-plane translation is weakly constrained, ICP can slide). METHODS.md cites 374 cm to about 1.3-1.8 cm misalignment improvement on the worst scan (doc-sourced).
- `run_meal` passes `poses=None` by default -> auto (`run_meal.py:53,62`), but `segment.make_linker` builds its own `Scan(Path(scan_dir))` with default poses (`segment.py:1037`), so a `--poses` override reaches the fusion and lift but not the cross-view linker. The demo does not pass `--poses`, so both agree.
- `bad_mask` is stored but not read by `fuse`, `labels` or `run_meal` (grep of those files shows no use).

---

## 3. TSDF fusion

**What it does.** `fuse(scan, voxel, stride)` (`fuse.py:65-90`) integrates every `stride`-th normal-tracking frame into an Open3D tensor `VoxelBlockGrid` (attributes tsdf, weight, color; block resolution 8; `block_count=50000`; CPU by default) and extracts a triangle mesh (with vertex normals) and a point cloud. The legacy `ScalableTSDFVolume` is avoided because it returns an empty mesh on Open3D 0.20 / Apple Silicon (`fuse.py:12-14`).

**Key parameters.**
- `voxel`: function default 0.0015 m (`fuse.py:65`); `run_meal` default 0.0015 (`run_meal.py:54`), CLI `--voxel` default 0.0015 (`run_meal.py:274`). Rationale (METHODS.md, doc): TSDF fattens convex walls by 1-2 voxels; the `volume.py` docstring gives +1.3% at 1 mm vs +12% at 3 mm on a synthetic box (`volume.py:5-8`).
- `stride=2` in `run_meal` (`run_meal.py:67`); `fuse` default 2 (`fuse.py:65`).
- `min_conf=CONF_HIGH` (2), `max_depth=0.8` m (`fuse.py:65-66`); `smoothed=False`. Depth truncation passed to `compute_unique_block_coordinates` and `integrate` is `1.0` depth scale and `max_depth` (`fuse.py:85-86`).
- Colour is downsampled to depth resolution and is "only for visualisation; volume comes from depth alone" (`fuse.py:34-38`).
- The Linker path `make_linker` would fuse at `voxel=0.003` if no points were passed (`segment.py:1033-1040`), but `run_meal` supplies `pts` so this is not used in the demo.

**Inputs / outputs.** In: `Scan`. Out: `(legacy mesh, legacy point cloud)` returned to the caller; nothing is written by `run_meal` (the CLI `python -m foodscan.fuse` writes `OUT.ply` and `OUT_points.ply`, `fuse.py:111-115`). The fused cloud is "the whole room within max_depth" (`run_meal.py:182`).

**Fallbacks / caveats.**
- Pixel-centre convention fixed in the loader (stage 1).
- Pose errors directly blur the mesh; no per-frame weighting from `bad_mask`.
- `pcd.normals` may be absent (TSDF cloud extraction has none per comment `run_meal.py:117`); `run_meal` recomputes via `labels.estimate_normals` (radius 0.01, max_nn 30, `labels.py:641`) when `pcd.has_normals()` is False (`run_meal.py:111,118`).

---

## 4. Support surface (plane and container template)

**What it does.** The scene plane (table) is fitted robustly, then either used directly or replaced by a container-aware height field. Items are measured above this support.

### 4a. Plane (`volume.fit_support_plane_info`, `volume.py:68-173`)
1. Coarse Open3D RANSAC (`dist_thresh=0.002`, 2000 iterations, `volume.py:68-70,84-85`).
2. With `up_hint` (ARKit +Y; `ARKIT_UP`, `run_meal.py:38`): orient normal up; if the coarse normal is more than 15 deg from gravity (room scan dominated by a wall), re-run RANSAC on a 30,000-point subsample accepting only planes within 15 deg of horizontal (`volume.py:90-115`).
3. Lowest band: only points within `band=0.02` m above the coarse plane (`volume.py:70,124`), RANSAC (constrained to stay within about 25 deg of the coarse plane: `nn @ n < 0.9` skip, `volume.py:137`) then two least-squares passes on inliers (`volume.py:144-151`).
4. If the fitted normal disagrees with gravity by more than `max_tilt_deg=2.0`, replace with the gravity-aligned plane through the median height of the band inliers and set `info["gravity_fallback"]=True` (`volume.py:70,153-163`). `run_meal` prints a warning (`run_meal.py:70-72`). `info["tilt_deg"]` records the fit-vs-gravity angle.
5. Demo scans: tilt 0.83 and 0.35 deg (METHODS.md section 5, doc).

`up_hint` is `ARKIT_UP=[0,1,0]` by default; `--up z` sets `[0,0,1]` for synthetic scans (`run_meal.py:275-277,284`). The CLI help warns never to rely on the plane fitter's own guess because bowls have more points below than above (`run_meal.py:276-277`).

### 4b. Points above support
- Plane only: `points_above_plane(pts, plane, min_height=0.003, max_height=0.25)` (`run_meal.py:89,91`, `volume.py:188-191`). Per-item food points use `min_height=0.001` (`run_meal.py:163`).
- Container: `support.points_above(pts, min_height=0.002)` for scene points and 0.001 per item (`run_meal.py:84,161`, `container.py:242-244`, max 0.25 m).

### 4c. Container template (optional `--container NPZ`, `container.py`)
- Build once from an empty-container scan: `ContainerTemplate.from_scan` fuses (voxel 1.5 mm, stride 2), fits the plane, keeps points within `band=0.15` m of the container centre that deviate from the plane by more than `min_dev=0.0015` m plus the surrounding table disc (`container.py:53-79`). Stored plane-relative (Z up, table at 0), centred in XY, so it registers onto another table (`container.py:15-16,66-67`).
- `register(scene_pts, scene_plane)` (`container.py:91-131`): coarse init from the centroid of off-plane scene points; 5 starts when `multi_start` (centroid, four +-`offset=0.02` m shifts, and the largest DBSCAN cluster centre, eps 8 mm, min 10, `container.py:112-117,172-183`); each start runs two-stage point-to-plane ICP (`max_dist=0.01`, voxel 0.002 m, 100 iterations; stage 2 drops template points where the scene is more than `food_min_height=0.0015` above them, i.e. covered by food, and reruns with `min(max_dist, 0.004)`, `container.py:133-165`). Best by `fitness - 20 x inlier_rmse`; a later start must beat the centroid start by `switch_margin=0.05` (`container.py:120-125`).
- Acceptance gate `last_ok = fitness >= 0.15 and 0 < inlier_rmse <= 0.003` (`container.py:93-94,129`).
- `Support` is a 2 mm height field (`cell=0.002`, mean height per cell, NaN gaps within 3 cells filled from nearest, others fall back to plane height 0; `container.py:167-169,211-237`). `relative_height = plane.height - height_at`.

**Inputs / outputs.** In: fused points `pts`, `up_hint`, optional template NPZ. Out: `plane`, `plane_info`, optional `support`, `above` (above-support points), and `reg_info` (`container`, `icp_fitness`, `icp_rmse_mm`, `covered_fraction`, `container_fit_ok`, `plane` info with `n_inliers`; `run_meal.py:77-93`).

**Fallbacks / errors.**
- Container registration fails its gate -> warning, `reg_info["warning"]="container fit failed; plane support used"`, falls back to plane support with `min_height 0.003` (`run_meal.py:86-89`).
- Fewer than 100 off-plane points when building a template -> `ValueError` (`container.py:61-62`).
- Empty RANSAC bands: `len(low) >= 3` guard (`volume.py:125`).

**Caveats.** The demo scans use plane support (no `--container`; paper towel and plate). The `Support.mesh_prism_volume` uses the same prism formula with vertex heights relative to the support (`container.py:246-258`). The container's rim/wall support is only as good as template coverage; sparse templates leave NaN cells -> plane height.

---

## 5. Naming (VLM)

**What it does.** A VLM lists the foods; the names become (a) the SAM 3 text prompts after simplification, (b) the item names that key density, kind inference and nutrition lookup. In the demo this is a separate pre-stage process run under vLLM (`demo.sbatch:42-69`), writing `names.json`.

**Demo flow.**
- `demo.sbatch:49-51`: `vllm serve Qwen/Qwen3-VL-8B-Instruct --port 8000 --max-model-len 16384 --gpu-memory-utilization 0.85 --limit-mm-per-prompt '{"image":5}' --max-num-seqs 64`. Env: `VLLM_USE_FLASHINFER_SAMPLER=0 VLLM_USE_DEEP_GEMM=0`, `OPENAI_BASE_URL=http://localhost:8000/v1`, `OPENAI_API_KEY=EMPTY` (`demo.sbatch:45`). Health-poll up to 240 x 5 s (`demo.sbatch:53-57`).
- Per scan: `pipeline/eval/demo_names.py SCAN OUT.json` runs `name_scan(pick_views(Scan(dir), 3))` and writes `{"names", "latency_s", "model"}` (`demo_names.py:1-11`).
- vLLM is killed and the job waits up to 24 x 5 s for GPU memory <= 2048 MiB (`demo.sbatch:66-69`).
- Names are validated in shell: non-empty and none in a 15-word generic set (food, foods, meal, dish, plate, item, items, object, objects, fruit, vegetable, snack, ingredient, unknown, empty) (`demo.sbatch:80-84`); otherwise `FALLBACK_NAMES="kiwi,sweet potato"` (`demo.sbatch:21,85-87`) with loud warning and `names_source: fallback` in `names.json`; success writes `names_source: vlm` (`demo.sbatch:89`). Note: this sbatch-level generic list differs from `naming.GENERIC`.

**`pick_views(scan, n=2)`** (`naming.py:187-199`): `down = [0,-1,0]`; the camera whose forward axis (`T_cw[:3,2]`) best aligns with down is `i0`; `i1 = (i0 + len//4) % len`, `i2 = (i0 + len//2) % len` over `scan.good_frames()`; returns `n` RGB images. Wrap-around is modular, so later frames are not guaranteed to be side views.

**`name_foods`** (`naming.py:96-112`): model from `$NAMING_MODEL`; backends `gemini` (default `gemini-3-flash-preview`, temp 0, `max_output_tokens=2000`, thinking minimal, `naming.py:122-135`), `responses` (OpenAI Responses API, effort none/low, `max_output_tokens=1200`, `naming.py:162-184`), `openai` (any OpenAI-compatible endpoint, default model `Qwen/Qwen3-VL-8B-Instruct`, temperature 0.0, `json_object` or strict `json_schema` when `constrained`, `naming.py:111,138-148`). Images are JPEG-encoded, long side <= 1024, quality 90 (`naming.py:70-75`). Multi-view prepends a note ("first is overhead, the others from the side, combine into ONE answer", `naming.py:102-105`).

**The three prompts.**
- `base` / `PROMPT` (`naming.py:28-35`): list distinct items, short common names, ingredients, container; JSON `{"items":[{"name","ingredients","container"}]}`.
- `atomic` / `PROMPT_ATOMIC` (`naming.py:38-50`): decompose composite dishes, 1-3 word names, `prep`, `area_fraction`, plus a `hidden` ingredient list; schema includes `dish`, `cuisine`, `container` (`naming.py:155-158`). Benchmark only.
- `specific` / `PROMPT_SPECIFIC` (`naming.py:53-62`): most specific common name, no category words ('fruit', 'vegetable', 'meat', 'food', 'side', 'snack', 'produce'), "name whole items as they are (a whole kiwi is 'kiwi', not 'kiwi slices')". Used by `name_scan` (`naming.py:207`).

**`GENERIC`** (`naming.py:63-64`): fruit(s), vegetable(s), veggies, meat, food(s), produce, snack, side, side dish, dish, meal, item, starch, protein, grain, dessert, mixed fruit.

**`name_scan(frames, backend="openai", model=None, retries=2)`** (`naming.py:202-217`): first call is `specific`, constrained decoding when `backend == "openai"`, multiview when >1 frame. While any returned name is in `GENERIC` (up to `retries=2`), re-ask with a prompt that names the forbidden words and says to name the exact kind (kiwi, apple, carrot, sweet potato). Retry prompt is stored in the module-global `PROMPTS["_retry"]` (`naming.py:215`; a mutable global, not thread-safe). Names still generic after retries are kept (docstring: caller may fall back).

**Parsing** (`_parse`, `naming.py:78-93`): strips code fences, parses the outermost `{...}`, lower-cases names, defaults container to "plate". A malformed answer raises from `json.loads`; no retry on parse failure (only on GENERIC).

**Alternative in-process path:** `run_meal --vlm-names` (needs `--segment` and no `--names`) calls `name_scan(pick_views(scan, 3))` inside `run_meal` (`run_meal.py:63-66`); not used by the demo.

**Inputs / outputs.** In: 3 RGB views. Out: list of `{"name","ingredients","container"}`; `names.json` with `names`, `latency_s`, `model`, `names_source`.

**Fallbacks / caveats.**
- If vLLM fails to start or naming fails, hard-coded fallback names (the two real-scan foods) are used: results from a fallback run are not a test of naming (`names.json` records it; METHODS.md says the reported demo runs used `names_source: vlm`).
- No naming accuracy has been measured on real plates beyond the two scans (RESULTS.md section 1, doc).
- Names are single strings per item; `ingredients` and `container` outputs are ignored downstream (`demo_names.py` keeps only `name`; `run_meal` receives only names).

---

## 6. Segmentation (SAM 3 prompting, per-frame detection)

**What it does.** `segment_scan(scan_dir, names, mode="image", ...)` (`segment.py:442`) runs SAM 3 per frame (image mode, the `run_meal` default via `seg_mode="image"`, `run_meal.py:58`) with three groups of text prompts: the generic concept `"food"`, the simplified item names, and container / clutter classes. Video mode (`--seg-mode video`, SAM 3 tracker) exists and is not used by the demo.

**Prompts and thresholds (`segment.py:57-70`).**
- Generic concept `FOOD="food"`, `FOOD_THRESH = 0.3` (generic food hits 86% of synthetic items at 0.3 vs 59% at 0.5, comment `:63`).
- Name pass `NAME_THRESH = 0.2` (`:64`); `VAGUE_NAME_THRESH = 0.3` and `VAGUE_NAMES = {meat, fruit, vegetable, sauce, salad, grain, dip, fish}` (`:66-67`); `name_thresholds` gives vague names `max(base, 0.3)` (`:114-117`).
- Aux classes: `CONTAINER_PROMPTS = (plate, bowl, cup)` -> label 254; `CLUTTER_PROMPTS = (fork, knife, spoon, napkin, phone)` -> label 253 (`:57-58`); `AUX_THRESH = {"container": 0.3, "clutter": 0.3}` (`:69`). Container score prior -0.15 (`KIND_PRIOR`, `:60`) so a plate mask that swallows food loses to food.
- `BANNED_PROMPTS = {"", "food", "dish", "meal"}` (`:68`).

**Prompt construction.**
- `simplify(name)` (`:85-91`): lowercase; table lookup in `SIMPLE_NAMES` (`:73-82`, 33 entries, e.g. kiwi -> "fruit", papaya -> "fruit", pork chop -> "meat", chicken breast -> "chicken"); otherwise last two words if more than two. Note: sweet potato is not in the table, so it stays "sweet potato"; kiwi becomes the vague "fruit" prompt.
- `prompt_names(names, cap=12)` (`:94-101`): simplified, deduplicated, banned words removed, at most 12.
- `prompt_origin` (`:104-111`): prompt -> original cleaned name, so the instance keeps the specific name ("kiwi") while SAM 3 got the simplified prompt ("fruit"); if two names share a prompt, the first wins. `_write_outputs` swaps `v["name"]` to the original and stores the prompt as `v["prompt"]` (`:607-609`). This is the c468b01 fix.

**Per-frame detection (image mode, `segment.py:532-567`).**
- Backend `Sam3ImageBackend(min_thresh=min(food_thresh, name thresholds, aux thresholds))` (`:498-499,627-653`): SAM 3 image model, backbone cast to fp16, `Sam3Processor(confidence_threshold=min_thresh)`, `cap=60` detections per prompt, autocast fp16.
- Each frame is opened, long side resized to `image_side=1008` (`:448,541-544`), `set_image` once, then `det(prompt, kind, thr)` per prompt: keeps the top `max_instances=40` (`:448,553`) by score with score >= that prompt's threshold; masks are fitted to the stored size (`max_side=960`, `:127,442`) with nearest-neighbour resize.
- Aux detections are written straight into the label accumulator under 253/254 with the container prior (`:560-561`). Food and name detections get unique per-frame raw ids from `FIRST_RAW_ID = 1000` (`:70,533-537,562-563`) and go through `refine_frame` (stage 7). Label maps are `uint16` in image mode (`:502`).
- Overlaps between concepts are resolved per pixel by score + prior; ties keep the earlier claimant (`LabelAccumulator.add`, `:120-155`).
- `_free_gpu()` every 6 frames (`:566-567`); on CUDA OOM the `_Session` rebuilds the predictor once and retries (`:338-366`, `rebuild=` argument; `run_meal` passes none, so on OOM the exception re-raises).

**Unlinked raw maps** are saved to `masks/raw/NNNNNN.png` + `raw.json` (name pixel counts and frame scores) so linking can be replayed on CPU (`:578-585`, `load_raw`, `:1024-1030`, `--from-masks`).

**Inputs / outputs.** In: `SCAN_DIR/rgb/*.jpg`, names. Out: `masks/` (stage 8), `masks/raw/`.

**Fallbacks / caveats.**
- `--names` empty: only `"food"` + aux prompts run; items are named "food" (`_choose_name` returns `FOOD`), and downstream kind falls to the density-table match or `pile`.
- Optional 2D post-processing (`PostOpts`, `segment.py:664-693`; depth-split, colour-split, merge-same, drop rules; `postprocess_raw` `:830`) is replay-only (`--from-masks`) and all rules default off; not part of the demo.
- Real SAM 3 votes initially left 55% of render points unvoted in video mode with oracle names (CHALLENGES.md D, doc); per-frame image inference with 3D linking reduced unvoted points to 0.4% and instance mIoU 0.66 (doc, synthetic).
- Needs a GPU and the gated `facebook/sam3` weights; the module docstring notes "fp16 patches on the 6 GB card" (`segment.py:43-45`).

---

## 7. Per-frame merge: `refine_frame`, specific vs vague, `_choose_name`

**What it does.** For each frame, `refine_frame(food, dets, ...)` (`segment.py:218-300`) reconciles the generic "food" instances with name detections.

**Rules and parameters.**
- Defaults: `split_iou=0.7`, `split_area=0.05`, `name_cover=0.5`, `add_thresh=0.5`, `min_px=30`, `multi_name_cover=None` (A1, off) (`:218-220`). `segment_scan` passes `split_iou=0.7`, `split_area=0.05` (`:449`).
- Ordering: `dets = sorted(dets, key=lambda d: (d[1] in VAGUE_NAMES, -d[2]))` so specific-name detections claim and name first; the vague "fruit" prompt also fires on a sweet potato (`:235`). This is the C9 fix.
- Split: a name mask n and food instance f with IoU(n, f) < 0.7, n mostly inside f (`|n&f|/|n| >= 0.5`), `|n&f| > 0.05 |f|`, and f not almost entirely covered (`fa - both > 0.05 fa`) carves `n&f` out of f as its own named instance (`:260-266`). The rest of f stays "food", or merges into the largest carved piece if it is <= 5% of f (`:268-273`).
- Naming: every remaining instance takes the name whose masks cover >= `name_cover` (0.5) of it, largest coverage wins; else None -> "food" (`:276-289`).
- Add: a name detection with score >= 0.5 that covers no existing instance (<50% overlap with the current cover) becomes its own named instance (`:290-299`).
- `_emit` accumulates, per instance, the per-name pixel counts `name_px[g][name or "food"] += mask.sum()` and scores (`:369-374`).

**`_choose_name(px, min_share=0.3)`** (`:303-312`): sums pixel counts; ignores "food"; among names that are not in `VAGUE_NAMES` and hold >= `SPECIFIC_SHARE=0.1` of the instance's total pixels, picks the largest ("a specific name beats a vague one that also fires on it"); else the largest named entry if it holds >= 0.3 of pixels; else `"food"`. Reason for `SPECIFIC_SHARE=0.1`: "sweet potato" fires on only 12-40% of its instance (`:65` comment).

**Inputs / outputs.** In: per-frame `food: {gid: (score, mask)}`, `dets: [(gid, name, score, mask)]`. Out: `{gid: (score, mask, name|None)}` -> label accumulator and `name_px`.

**Caveats.**
- Evidence quoted in CHALLENGES.md C9: raw name pixels on 212836 were fruit 13.4M vs sweet potato 6.3M; on 213105, fruit 10.0M vs sweet potato 1.4M (doc-sourced). The check test is `test_specific_beats_vague.py` (untracked).
- Names are decided by pixel counts across all frames, not by 3D evidence.
- In image mode the specific-vs-vague logic is applied twice: per frame (`refine_frame`) and per cluster (`_choose_name` in `link_instances`, `segment.py:1005`).

---

## 8. Cross-view linking (co-vote clustering, frame threshold)

**What it does.** Per-frame ids are unique to each frame, so they must be given global ids. `make_linker(scan_dir, points, normals, method="covote")` (`segment.py:1033-1043`) returns a closure over `link_instances(scan, raw_maps, name_px, frame_scores, points, normals, ...)` (`segment.py:941-1021`). `run_meal` calls it with its own fused cloud and normals (`run_meal.py:111-113`).

**Procedure (`link_instances`).**
1. Temporarily map clutter/container raw ids to 65001/65002 and set `labels.CLUTTER` to 65001 so repair/cluster treat ids >= 65001 as aux (`:957-964`).
2. `labels.collect_votes(scan, work, points, normals)`: project every frame's raw map onto the cloud with visibility gating (stage 9) -> `_FrameVotes` (`:966`).
3. Co-vote clustering `labels.cluster_ids(fvs, n, thresh=0.8, sim="cosine", min_points=8, max_points=150000, aux_ids=...)` (`segment.py:944,968`): each raw id is the set of 3D points that voted for it; similarity is cosine `|A&B|/sqrt(|A||B|)`, distance `1 - sim`; ids co-occurring in the same frame in more than `cooccur_max=0.2` of the rarer id's frames, or with fewer than `min_points` points, or in different `groups`, get distance 2 (cannot-link); average-linkage (scipy) cut at distance 0.8 (`labels.py:369-441`). Subsampling: if more than `max_points` points, random subset (`seed=0`). Skipped if fewer than 2 or more than `max_ids=4000` raw ids (`labels.py:406-407`).
4. Pixel and frame bookkeeping, drop clusters seen in fewer than `min_frames=2` frames and keep at most `max_ids=252` clusters ordered by (frames desc, pixels desc) (`segment.py:943,990-991`). Dropped ids become background (0).
5. Final ids 1..K; each cluster's name is `_choose_name` on the merged name pixel counts (stage 7); `meta[f] = {name, concept_index 0, kind "food", n_frames, n_raw, mean_score}` where `mean_score` is the mean of per-frame scores (`:997-1018`). Stats `{"linker","raw_ids","clusters","dropped","repair"}` go to `concepts.json["link"]` (`:1019-1020`).
6. Alternative `--linker repair`: `labels.repair_ids` view-consensus linking (MaskClustering style): link nodes from different frames when overlap > `overlap_thresh=0.5` of the smaller node, `min_support=1`, `min_points=8`, union-find with co-occurrence cannot-link (`segment.py:944-945,970-972`, `labels.py:255-366`). Not the demo default.

**Key parameters.** `method="covote"`, `cluster_thresh=0.8` (`segment.py:944`; `run_meal` passes no `cluster_thresh` so default 0.8, `segment.py:1033-1043`), `min_frames=2`, `max_ids=252`, `min_points=8`, `max_points=150000` (`segment.py:943`), `cooccur_max=0.2` (`labels.py:371`).

**Outputs (`_write_outputs`, `segment.py:595-620`).**
- `masks/NNNNNN.png` uint8 label maps (0 bg, 1..K food, 253 clutter, 254 container) at <= 960 px (`:611-612`)
- `masks/NNNNNN.json` per-frame `{label: best_score}` (`:613`)
- `masks/instances.json` (`{id: {name, prompt, concept_index, mean_score, kind "food", n_frames, n_raw}}`) (`:614`)
- `masks/concepts.json` (clutter/container labels, mode, `food_thresh`, `link` stats, `oom_rebuilds`, concept table with `thresh` per prompt) (`:615-617`)
- `masks/raw/` from stage 6.

**Fallbacks / caveats.**
- If mask dir already has PNGs, `run_meal` reads them without re-segmenting (`run_meal.py:114-116`); with `--segment` it re-runs first (`:109-113`).
- A one-frame detection, a transient false positive, or a split instance seen in a single frame is silently dropped by the `min_frames=2` rule.
- Co-vote clustering depends on the fused cloud and poses; wrong poses merge or split instances. On 40 synthetic scans co-vote lift gets 0.63 pooled instance mIoU and no learned refiner beat it (METHODS.md, doc). Real-scan linking quality rests on two scans.

---

## 9. 3D lifting (visibility, weighting, min votes)

**What it does.** The linked masks are projected onto the fused cloud with a visibility test, each visible point receives weighted votes per label, and the winner (with at least 2 voting frames) becomes the point's label. `lift_for_meal` (`labels.py:688-698`) -> `lift_scan` (`labels.py:649-682`) -> `collect_votes` + `lift_from_votes` (`labels.py:227,701`). Result saved as `SCAN_DIR/lift.npz` (`run_meal.py:126`).

**Visibility test (`visible_indices`, `labels.py:60-108`).**
- Project points with `K_depth`, `T_wc` (`project`, `:45-52`); in-bounds and `z > 0.05` m (`:77`).
- Compare point camera depth `z` to the LiDAR depth `d` at that pixel (`masked_depth(min_conf)`): visible if `d > 0` and `|d - z| < tol` (`:82-89`). `depth_tol=0.01` m default (`:62`); `tol` is scaled by LiDAR confidence `CONF_TOL_SCALE = [2.0, 1.5, 1.0]` (`:56,88`).
- `lift_scan` uses `min_conf=1` (medium confidence admitted with 1.5x tolerance; the old pipeline dropped them), `max_grazing_deg=75`, `min_nvotes=2`, `repair=True` (`labels.py:651-653,661-663`). This is looser than fusion, which keeps only confidence 2 (`fuse.py:65`).
- Grazing gate with normals: `cos = |n . to_cam|`, kept if `cos > cos(75 deg)`; weight = cos (`:94-101`).
- Mask lookup uses sub-pixel position, not the depth cell (`:103-107`); masks of any resolution work.

**Vote weighting.**
- `weighting` token string; tokens `cos`, `score`, `edge`, `qual` (`WEIGHT_TOKENS`, `:201`; `vote_weights`, `:204-224`). `cos` is always the base weight.
- Default from `run_meal`: `weighting=None` -> read `masks/concepts.json["link"]["linker"]`; if `"covote"` use `DEFAULT_LINKED_WEIGHTING = "cos+qual"` else `"cos"` (`run_meal.py:119-124`; `labels.py:685`, comment: +0.03 instance mIoU on top of co-vote linking, `results/lift_sweep`).
- `qual` = per-mask solidity (area / convex-hull area, with pixel correction) x `min(1, area/qual_area)`, `qual_area=400` px (`frame_mask_features`, `:162-198`). `edge` (not in the default) is `edge_floor + (1-edge_floor) min(1, d/edge_px)`, `edge_px=6`, `edge_floor=0.1`; `score` multiplies by the SAM score (`:204-224`). `run_meal` passes no per-frame `scores`, so a `score` token would multiply by 1.0 (`lift_for_meal` has `scores=None` default, `labels.py:691`).
- Decision: `_decide_cols` argmax over columns, requires `nv >= min_nvotes` and positive total (`:463-480`); `lift_label`, `lift_share` (winner share of total vote), `lift_nvotes` (frames that voted), `lift_agree` (even vs odd mask frames decide the same label, `:745-751`).
- An extra id-repair pass runs inside the lift (`repair=True`) using `repair_ids` defaults: overlap 0.5, `min_points=20`, `min_support=2`, `cooccur_max=0.2`, `max_points=40000` (`labels.py:255-259,718-720`); merges are returned as `lift.merge_map` and logged in `reg_info["lift"]["merged_ids"]` (`run_meal.py:135`). Disable with `--no-id-repair`.

**Post-lift in `run_meal` (`run_meal.py:127-137,155-166`).**
- `labels = lift.lift_label.copy()`, `margin = lift.lift_share`.
- Optional (default off) `--boundary-refine` graph cut (`boundary_refine.refine_cloud`, `:129-134`; the 40-scan validation did not meet the default-on rule, help text `:262-263`), optional `--seg3d-ckpt` learned refiner via `pipeline.seg3d.eval.refine` (`:138-154`; on ImportError / ValueError logs and keeps the lift), optional `--smooth-radius` neighbour vote smoothing (default 0, 4 mm typical `:266`).
- Labels 253 and 254 are zeroed so clutter and container never become items (`:156`).
- `vertex_labels = label_mesh_vertices(mesh, pts, labels, radius=crop_radius=0.003)` assigns each mesh vertex the label of the nearest labelled point within 3 mm (`:157`, `volume.py:241-254`).
- Per label: `split_by_label` -> keep points above support (>= 1 mm); items with fewer than `min_item_points=50` points are dropped and listed in `dropped_items` with a printed warning (`:158-180`).
- Per-item stats: `mask_score` (mean SAM score from `meta`), `label_margin` (mean `lift_share`), `agree_fraction` (mean `lift_agree`) (`:169-174`). Reported lift stats in `reg_info["lift"]`: weighting, merged ids, frame count, mean agree fraction (`:135-137`).

**Inputs / outputs.** In: `scan`, `masks` dict `{frame_index: label_map}` from `segment.load_masks` (`segment.py:1046-1054`), `pts`, `normals`, `meta`. Out: `LiftResult` (`lift_label`, `lift_share`, `lift_nvotes`, `lift_agree`, `votes`, `ids`, `merge_map`, `stats`) and `lift.npz` with `xyz`, `normals`, `meta_json`.

**Fallbacks.** If a normals array is missing, `estimate_normals` is called (`run_meal.py:118`); without normals the grazing gate and cos weighting would be disabled (comment `:117`). No masks at all: stage falls back to geometric clustering (see stage 10).

**Caveats.**
- Points seen by fewer than 2 frames are background (0): thin or rarely visible regions can be lost.
- Fusion (conf >= 2) and lift (conf >= 1) use different depth confidence cutoffs.
- A point's label is the label of the visible surface, so the food underside is never labelled (visibility-gated).

---

## 10. Volume (mesh prism, kind, envelope ratio, solid estimate)

**What it does.** For each labelled item, take the sub-mesh of the fused TSDF belonging to that label, integrate the volume between its upward-facing triangles and the support (an envelope: visible top surface closed straight down to the support), and attach geometry used by the mass step.

**Mesh crop (`run_meal.item_volume`, `run_meal.py:97-104`; `volume.crop_mesh_by_label`, `volume.py:257-276`).**
- Keep faces with at least 2 of 3 vertices labelled `item_id` (majority rule; strict all-three would drop a seam strip, -12% on a 3 cm block with 4 mm faces, `volume.py:258-261,270`).
- If the label crop has fewer than `min_faces=50` (`min_label_faces`, `run_meal.py:57`), fall back to the padded (`pad=0.004` m) bbox crop of the item points (`volume.py:273-276`). Crop info is reported (`crop`, `crop_faces`, `crop_label_faces`, `run_meal.py:173`).
- No labels (no masks): bbox crop only (`run_meal.py:100-102`).

**Prism (`volume.mesh_prism_volume`, `volume.py:210-231`; container variant `container.py:246-258`).** Per triangle: (signed projected area on the plane normal) x (mean vertex height). Upward faces add, downward faces subtract; triangles with mean height <= `min_height=0.001` m are skipped. Output cm^3 (= mL) via `M3_TO_CM3 = 1e6`. A negative total flags an overhang crop; `run_meal` sets `warning: "non-positive volume"` for `volume_ml <= 0` (`run_meal.py:194-196`).

**Item result (`volume.item_volume_result`, `volume.py:434-448`).** Fields: `kind`, `kind_source`, `volume_envelope_ml`, `volume_ml` (alias), `envelope_ratio = ENVELOPE_RATIO[kind]`, `volume_solid_est_ml = envelope / ratio`, plus `item_geometry`: `footprint_cm2` (2 mm cell occupancy of the plan view, closed with a 3x3 kernel and hole-filled, `volume.py:413-431`), `height_mm` (95th percentile of height above support), `height_max_mm`. Unpacks `name` and `kind` hint from the instance meta: `meta.get(lid).get("kind")` is `"food"` which is not a valid kind, so inference runs on the name (`run_meal.py:175-177`).

**Kind inference (`density_table.infer_kind`, `density_table.py:211-229`).** Order:
1. Valid hint (`normalise_kind`; `"food"` is not valid) -> `(kind, "hint")`.
2. Name head noun in `SAUCE_HEAD_WORDS` (sauce, gravy, dressing, salsa, pesto, syrup, ketchup, mustard, mayo, aioli, vinaigrette, drizzle, topping, glaze, dip, cheese melted, melted cheese) or starts with "melted " -> `topping` (`density_table.py:190-192,222-223`).
3. Head noun in `WHOLE_HEADS` (kiwi, kiwifruit, apple, banana, orange, pear, peach, plum, nectarine, mango, avocado, lemon, lime, potato, egg, roll, bun, bagel, muffin, cupcake, sausage, tomato, cucumber, carrot) and no word from `PILE_WORDS` (chopped, diced, sliced, shredded, grated, mashed, minced, cubed, cube, slice, scrambled, omelet, salad, fries, fry, chip, rice, pasta, cereal, puree, juice, sauce, soup, mixed, wedge, segment) -> `single` (`:203-208,224-225`).
4. Else the kind of the matched density row (`table:<method>`), normalised; else `pile` ("default") (`:226-229`).
`KIND_NORMALISE`: leaves -> leaf, piece -> pieces, scan -> pile (`:189`).

**Envelope ratios (`ENVELOPE_RATIO`, `density_table.py:167-168`).** pieces 1.08, pile 1.18, single 1.28, solid 1.08, puree 1.0, liquid 1.0, topping 3.5, leaf 15.0. Source: medians of GT envelope / GT solid volume on synthetic `hard_v12` (`results/rq1/envelope.md`, comment `:161-166`); puree and liquid 1.0 is an assumption.

**Inputs / outputs.** In: `ipts` (item points above support), `support` or `plane`, `mesh`, `vertex_labels`. Out: the fields above merged into the item dict (`run_meal.py:168-177`).

**Fallbacks / no-mask path (`run_meal.py:181-192`).** Without a `masks/` directory containing PNGs: DBSCAN clusters (`volume.cluster_objects`, eps 6 mm, min_points 10, min_cluster 50, `volume.py:194`) of the above-support points; keep `len(names)` clusters (or 1 "item_1") sorted by distance of their plan-view mean from the orbit's look-at point (`look_at`, `run_meal.py:41-49`); volume from the bbox crop. DEMO.md notes this gives meaningless numbers (0.2 mL on 212836).

**Caveats.**
- Envelope overshoots the real body because the unseen underside is closed straight to the support: demo envelopes are +8% to +35% over truth (RESULTS.md section 7, doc). The fixed per-kind ratio cannot fit both a round kiwi and a flat-bottomed sweet potato (`underside.py:3-6`).
- TSDF at 1.5 mm still fattens thin features; touching items split a seam strip between labels.
- `item_geometry` p95 height is relative to the support surface, plane or container.

---

## 11. Mass (density lookup chain, kind-specific rules)

**What it does.** `estimate_mass(name, kind, volume_envelope_ml, footprint_cm2, height_mm)` (`density_table.py:251-291`) picks a rule per kind and returns a mass with provenance. Called per item at `run_meal.py:202-209` when `mass_rule == "envelope"` (default).

**Density table (`DensityTable`, `density_table.py:71-143`).** CSV `data/density/bulk_density.csv` (163 rows plus header per `wc`; columns food, kind, bulk_density_g_ml, material_density_g_ml, synonyms, source, basis, is_estimate, uncertainty). Provenance per METHODS.md (doc): 131 USDA SR Legacy household-measure rows, 32 flagged author estimates; material density for 144 rows (Rahman / Choi-Okos). Kinds in the table: pile, pieces, leaf, puree, liquid, solid, scan (`:36`).

**Lookup chain (`DensityTable.match`, `density_table.py:94-126`; `lookup` `:128-135`).**
1. Normalise (`norm`: lowercase, strip parentheses/punctuation, crude singularisation, `:54-68`).
2. Exact name -> `confidence 1.0`.
3. Synonym -> `0.9`.
4. Fuzzy: for each key, (a) every key word in the query and the head noun (last word) agrees -> score `0.6 + 0.2 len(key)/len(q)`; (b) query is a more generic form of the key (`len(q) >= 4`, last query word in key) -> `0.5 + 0.1 len(q)/len(key)`; (c) difflib ratio >= 0.88 -> `ratio x 0.8`. A key whose kind differs from the requested one is penalised by 0.1. Accepted when best score >= 0.5; confidence = `min(score, 0.8)` rounded.
5. Median of the requested kind -> confidence `0.35`.
6. Global median of the table -> `0.2`.
An empty query is guarded: `(q.split() or [""])[-1]` (`:107`).

**Rules per kind (`RULE_BY_KIND`, `density_table.py:181-182`).**
- `bulk` (pile, pieces, solid, puree, liquid): `mass = volume_envelope_ml x bulk density` (`envelope_bulk`, `:270-275`).
- `solid` (single, leaf, topping): `mass = volume_envelope_ml / ENVELOPE_RATIO[kind] x material density` (`solid_material`, `:276-285`). Material density from `material_lookup` (`:236-248`): matched row's material column, else median material density of the row's / requested kind with confidence capped at 0.35, else 1.0 g/mL with confidence 0.2.
- Thin-layer rule (`:268-269,281-282`): only for kinds in `THIN_THICKNESS_MM = {topping: 1.5, leaf: 2.0}` with rule `solid`, when `height_mm < THIN_HEIGHT_MM = 4.0` and footprint is known: `mass = footprint_cm2 x thickness_mm/10 x material density` (`thin_layer`). Thicknesses are assumptions, not measurements (`:170-172`).
- "single" (a whole kiwi, potato, egg) uses the solid rule because a whole item's envelope overshoots by 1.28 and the bulk column is a cut-up density (`:176-180`). Worked example from METHODS.md (doc): kiwi 121.2 mL / 1.28 x 1.0 g/mL = 94.7 g.

**Confidence.** `mass_confidence = round(density_conf x RULE_CONFIDENCE[label], 3)` with `RULE_CONFIDENCE = {envelope_bulk 1.0, solid_material 0.6, thin_layer 0.4}` (`:185,288`). `run_meal` zeroes `mass_confidence` when `volume_envelope_ml <= 0` (`run_meal.py:208-209`). Mass is clamped `>= 0` (`:286`).

**Fields recorded per item (`run_meal.py:204-207`).** `mass_g`, `mass_rule`, `density_used_g_ml`, `density_kind` (bulk / material), `density_source`, `density_conf`, `mass_confidence`, `thickness_mm` (thin layer only), `density_g_per_ml` (alias of `density_used_g_ml`). `kind`, `kind_source`, `envelope_ratio`, `volume_solid_est_ml` are not overwritten (they come from stage 10).

**Oracle hooks.** `bulk_oracle` / `material_oracle` arguments exist for synthetic validation (`:253,272,278`); not used by `run_meal`.

**Fallbacks / caveats.**
- Unknown whole item with no material row -> 1.0 g/mL (METHODS.md, matches `:248`).
- A food named `kiwi` matches the table via `kiwi sliced` synonym `kiwi;kiwifruit` (`data/density/bulk_density.csv:78`: bulk 0.761, material 1.0), but as kind `single` the material 1.0 is used.
- With the earlier pile default of 0.613 g/mL the two real scans came out 33-39% low in total (METHODS.md, doc). Remaining demo errors: kiwi 0% and -15%, sweet potato -8% and -14% (RESULTS.md section 7, doc); the 1.28 ratio is calibrated on synthetic shapes and probably over-corrects.
- `--mass-rule legacy`: `run_meal` does not compute any mass (comment `run_meal.py:212`), so `mass_g` is missing and the nutrition math below gives kcal/macros of `0.0` (not `None`) for items with a nutrition row. The demo uses the envelope rule.
- Nutrition5k-fitted per-ingredient densities (`eval/n5k_density_fit.py`) are not wired in (METHODS.md section 6, doc).

---

## 12. Nutrition (local table, FDC, per-100 g math)

**What it does.** Maps the item name to per-100 g kcal/protein/carb/fat, then scales by mass.

**Order (`run_meal.py:210-236`).**
1. `local_per100g(name)` (`nutrition.py:246-258`): offline lookup in `data/nutrition_local.csv` (21 foods; columns name, kcal, protein_g, carb_g, fat_g, source). Exact normalised name (`_norm`: lowercase, commas to spaces, whitespace squeeze, `:238-239`), else the longest table name contained as whole words in the query (`f" {k} " in f" {key} "`). Returns `{kcal, protein_g, carb_g, fat_g, source: "local:nutrition_local.csv - <source>", matched}`.
2. If no local hit and nutrition is enabled (`not --no-nutrition` and items exist): `Nutrition(api_key=os.environ.get("FDC_API_KEY","DEMO_KEY"))` then `nut.lookup(name)` (`run_meal.py:214,218-225`). `lookup` POSTs to `https://api.nal.usda.gov/fdc/v1/foods/search` for `Survey (FNDDS)`, pageSize 10, 3 attempts with backoff, 429 raises a rate-limit error (`nutrition.py:31,146-171`); picks the plainest description via `_rank` (word coverage x 10 - 0.5 per comma qualifier - 0.3 per extra word - 2 per penalty phrase like "with sauce", "frozen", "canned", `nutrition.py:202-224`); optional `data/name_overrides.csv` pins an fdcId (`nutrition.py:85-91`); results cached in `data/fdc_cache.json` (`nutrition.py:76,187-189`). Nutrient ids: kcal 1008, protein 1003, carb 1005, fat 1004 (`nutrition.py:32`).
3. If neither works: all of `kcal, protein_g, carb_g, fat_g, nutrition_source` set to `None`, `nutrition_warning` set and printed to stderr (`run_meal.py:226-229`). Exceptions from FDC are caught and stored in `nutrition_error` (`:224-225`).

**Math (`run_meal.py:231-236`).** `f = (mass_g or 0.0) / 100`; `kcal = per100.kcal x f`, same for protein, carb, fat; `nutrition_source` and `nutrition_per_100g` recorded; `fdc_id`, `fdc_description` added for FDC hits. Meal totals (`run_meal.py:238`): sums `volume_ml, volume_envelope_ml, volume_solid_est_ml, mass_g, kcal, protein_g, carb_g, fat_g` with `it.get(k) or 0.0`, so a `None` nutrition item contributes 0 to the total (the per-item `None` and the warning are the only signal).

**Demo-relevant rows (`data/nutrition_local.csv:2-4`).** kiwi 61 kcal / 1.14 P / 14.66 C / 0.52 F (SR Legacy 168153, raw); sweet potato 86 / 1.57 / 20.12 / 0.05 (SR Legacy 168482, raw); baked sweet potato 90 / 2.01 / 20.71 / 0.15 (SR Legacy 168483). Note "sweet potato" (exact) matches the raw row, not baked.

**Fallbacks / caveats.**
- Compute nodes have no internet, so on Bouchet the FDC branch fails and is caught; offline correctness depends on the 21-row local table (CHALLENGES.md C3 documents the "0 kcal" bug that motivated this; fixed in the working tree, commit hash TODO in METHODS.md).
- The demo job does not pass `--no-nutrition`; items missing from the local table would trigger a failing FDC call per item and then `None`.
- The `Nutrition.estimate` and `estimate_from_mass` methods and `densities.csv` path (`nutrition.py:102-142`) belong to the legacy mass route and are not called by `run_meal` in envelope mode.

---

## 13. Output files

**`run_meal` writes / returns.**
- `result.json` (via `--out`, `run_meal.py:289-292`): `scan`, `mass_rule`, `frames` (good-frame count), `support` (`reg_info`: container info, plane info incl. tilt / gravity fallback / `n_inliers`, lift stats), `plane_normal`, `container_fit_ok`, `dropped_items`, `items`, `totals`. Per item: `id`, `name`, `mask_score`, `label_margin`, `agree_fraction`, `n_points`, `crop`, `crop_faces`, `crop_label_faces`, `kind`, `kind_source`, `volume_envelope_ml`, `volume_ml`, `envelope_ratio`, `volume_solid_est_ml`, `footprint_cm2`, `height_mm`, `height_max_mm`, mass fields (stage 11), nutrition fields (stage 12), optional `warning`, `nutrition_warning`, `nutrition_error`, `fdc_*` (`run_meal.py:168-241`). Also prints the JSON to stdout.
- `SCAN_DIR/lift.npz` (`run_meal.py:126`): `lift_label`, `lift_share`, `lift_nvotes`, `lift_agree`, `xyz`, `normals`, `meta_json`.
- `SCAN_DIR/masks/` (`--segment`): see stage 8; plus `masks/raw/`.
- Not written: the fused mesh and cloud (in-memory only).

**`demo.sbatch` additions beyond `run_meal`.**
- Layout: scans in `$SCR/scans/<scan>` (`SCR=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/real_alt`, `demo.sbatch:20,33`); meal outputs in `$SCR/meal/<scan>`; demo outputs in `$SCR/demo/<scan>`.
- Preflight (`demo.sbatch:24-39`): at least 20 GB free on scratch; `data/demo_truth.json`, `data/nutrition_local.csv`, `results/real_alt/n5k/summary.json` exist under `$PROJ`; SAM 3 weights present in offline HF cache (`HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1`, `demo.sbatch:30-31`); each scan has `meta.json` and `savedFrames` equal to the count of `rgb/` files.
- `names.json` per scan (names, latency, model, `names_source`).
- `$M/run.log` (tee of `run_meal` stdout/stderr) and `$M/result.json` (`demo.sbatch:93`).
- `rsync -a --exclude raw` of `masks/` and `lift.npz` into `$M` (`demo.sbatch:95`) to avoid the scratch quota spike (CHALLENGES.md A6).
- `eval/demo_report.py SCAN M O --sam3d ... --truth ... --n5k ... --names-json ...` writes `01_rgb_keyframe.png`, `02_segmentation.png`, `03_items_3d.png` (via `real_meal_viz.py`, needs open3d, `demo_report.py:55-60`), `04_nutrition_table.png`, `00_demo_summary.png`, `nutrition.md`, `nutrition.json` (docstring `demo_report.py:6`). It sorts items reverse-alphabetically for stable colours and rewrites `result.json` in place (`demo_report.py:41-43`).
- `TIMING` lines for stage 1 (VLM incl. vLLM startup), per-scan `run_meal`, per-scan report, and totals (`demo.sbatch:71,94,98,100`).
- Job settings: partitions `gpu_h100,gpu_h200`, 1 GPU, 8 CPUs, 64 GB, 1 h, mail on END/FAIL, node `a1127u05n01` excluded (`demo.sbatch:2-11`). Stage 2 env: `module load miniconda CUDA/12.8.0`, `envs/thesis`, `OMP_NUM_THREADS=2`, `MKL_NUM_THREADS=2` (`demo.sbatch:73-76`).
- Default scans: `20261017_213105_scan 20261017_212836_scan` (`demo.sbatch:22`).

---

## Experimental and side paths (not in `run_meal`)

**SAM 3D Objects.** An off-pipeline experiment: a generative single-image-to-3D model gives a full mesh for each item to avoid the envelope's unseen-underside overshoot. Where it lives and where it touches the main path:
- Runners: `pipeline/eval/sam3d_test/run_sam3d.py` (SAM 3D Objects on rendered views, modes `pm` = metric pointmap from depth, `mono` = built-in MoGe depth; saves per-view meshes and pose, `run_sam3d.py:1-10`), `pipeline/eval/sam3d_real/` (`build_views.py`, `analyze_real.py`: watertight local volume by voxel fill, `raw` = SAM 3D scale, `icp`, `extent_matched`, `analyze_real.py:1-8`), and sbatch files `scripts/bouchet/sam3d_*.sbatch`. Environment `envs/sam3d` (Python 3.11, torch 2.5.1+cu121; METHODS.md).
- `pipeline/eval/sam3d_refine.py` (1031 lines): consistency refinement of SAM 3D volumes against SAM 3 masks and LiDAR in the support-plane frame of `underside_eval.load_real` (`sam3d_refine.py:1-18`). Methods: carve (drop voxels outside the item's mask in >= k views), silfit (scale/translation/yaw maximising mask IoU), fuse (voxel intersection/majority of aligned meshes), local support-surface fit, combos. Truth constants `kiwi 90, sweet potato 252` mL (`:36`). Outputs to `results/underside/refine/` (`:34`).
- The only branch into the main report: `demo_report.py:49-51` reads `results/sam3d_real/<scan>/volumes.json` if present and takes the `<name>/pm` entry's `extent_matched.median` as an extra table column; its mass is `volume x density_used_g_ml` (`demo_report.py:82`). It never feeds `run_meal` mass or kcal. Demo sbatch comment: "SAM 3D column is picked up automatically if ... exists" (`demo.sbatch:96`).
- Doc-sourced results (RESULTS.md section 7): SAM 3D `pm` extent-matched volumes were closer than the TSDF envelope on all four items.

**`underside.py` (prototype, not wired into `run_meal`).** Docstring says so explicitly (`underside.py:7`). Estimators of hidden-underside volume from visible points + plane: `envelope_ratio_volume` (baseline env/ratio), `adaptive_envelope` (envelope minus a power-law undercut wedge fitted to the lowest observed ring), `mirror_volume`, `slice_volume`, `ellipsoid_volume` (robust ellipsoid fit with vertical axis, modes `rest` / `clip`, optional `shrink` for TSDF fattening), `hull_projection_volume`; `all_methods` runs all (`underside.py:1-16,228-244`). Constants: `CELL 0.002`, `DZ 0.002`, `SLAB 0.002`, `MIN_PTS 25`, 72 azimuth sectors, `SEC_FILL 0.6` (`:26-38`); `CHOSEN_SHRINK = 0.00075` m is the recommended default (`:255`). Self-check `demo()` asserts the clipped-ellipsoid recovers an analytic sphere and a flat-bottomed half-ellipsoid within 5% (`:258-270`). See `docs/research_shape_completion.md` (not read in this pass).

**Nutrition5k regression baseline (`pipeline/eval/n5k_train.py`, plus `n5k_predict.py`, `real_n5k.py`).** A 2D regression model, not the volumetric pipeline: fine-tunes an ImageNet-22k CNN (default `convnext_tiny.fb_in22k_ft_in1k`, `n5k_train.py:153`) on Nutrition5k overhead RGB-D to predict mass, kcal, fat, carb, protein (log1p targets standardised on train; `--loss log|raw|mix`). Channels: `rgb`, `rgbd`, `rgbd_thick` (extra channels via zero-initialised stem weights; `rgbd_thick` adds height-above-counter, food thickness above container, and a food mask; `n5k_train.py:1-23`). Defaults: 40 epochs, batch 16, lr 2e-4, wd 0.05, drop-path 0.1, val fraction 0.1 (`:154-160`); flips / rotations / small shifts, no scaling because pixel size carries portion size (`:14-18`); `depth_test_ids` scored once with 4-flip TTA (`:19-21`). Pre-registered ensemble of 15 full-data models, test result in `results/n5k/phase3` (METHODS.md section 8, doc). Applied to iPad scans through `eval/real_n5k.py` (renders the most gravity-aligned frame to a virtual N5k camera at `--cam-h 0.319` m, masks food with SAM 3, runs the ensemble; `real_n5k.py:1-13`). On the demo scans it predicts 172 g and 142 g for the 365 g meal (RESULTS.md 7b, doc). The demo report reads its dish-level numbers from `results/real_alt/n5k/summary.json` for the caption/baseline (`demo_report.py:34,45`). Known val leakage: val mean 11.19 vs test 16.41 MAE (CHALLENGES.md C6, doc).

---

## Cross-cutting limitations (collected)

1. Only two real scans (kiwi + sweet potato on a plate and on a paper towel); the weighed truth is `data/demo_truth.json`. No real-scan benchmark; the numbers are an anecdote (RESULTS.md section 7, doc).
2. Envelope volumes are all above truth (+8% to +35%); the fixed `ENVELOPE_RATIO` (1.28 for single) is calibrated on synthetic shapes and probably over-corrects the sweet potato (doc).
3. `--poses` override does not reach the linker's `Scan` (`segment.py:1037`).
4. `loader.py` has no frame-count vs `savedFrames` check (only `demo.sbatch`).
5. Totals treat missing nutrition as 0 (`run_meal.py:238`); `--mass-rule legacy` yields kcal 0.0 rather than `None`.
6. `naming.PROMPTS["_retry"]` is mutated globally (`naming.py:215`).
7. The sbatch-level generic-name list differs from `naming.GENERIC`; the 1.0 g/mL fallback for unknown whole items hides missing density data (confidence 0.2 flags it).
8. Names come from VLM or a hard-coded fallback; `ingredients` and `container` from the VLM are discarded.
9. `underside.py` and the SAM 3D path are experiments; the shipped mass uses the TSDF envelope.
10. Uncommitted working-tree edits at time of writing (git status): `run_meal.py`, `naming.py`, `segment.py`, `density_table.py`, `nutrition.py`; commit hash for the nutrition change is still a TODO in METHODS.md.
