# Methods: the pipeline as it is frozen, and how its results are produced and protected

This file has two parts. Part 1 describes the pipeline stage by stage as it is frozen today, so that a reader who has never seen the project can follow what goes in and what comes out of each stage, which constants are used and where they live in the code, what was tried instead, and how each stage is known to fail. Part 2 describes the evaluation: the metrics, the statistics, and the measures that keep the results honest.

How to read it.

* **What the evidence is.** Everything in this project is simulated except two weighed real scans of two foods (a kiwi and a sweet potato, one meal). The scans are renders of scanned food meshes with a simulated LiDAR and simulated pose drift. Every statement about accuracy in this file is about those simulated scans unless it says otherwise. Nothing here is a claim about real meals.
* **Labels of evidence.** A result carries one of three labels: *sealed test* (pre-registered and scored once), *development* (plates that were looked at before; selection may have used them), *exploratory* (post hoc, no rule declared before). This file quotes only the definitions of the pipeline and of the evaluation; the results with their labels are in `RESULTS.md`.
* **Names.** Internal labels are opaque. A reader's name is used and the internal label is given once in brackets so that the files can be found; `GLOSSARY.md` lists all of them.
* **Where numbers come from.** A constant is quoted from the code (file and symbol); the document that discusses it is named next to it. Where the code and a document disagree, the disagreement is stated. Every section names its sources in a `Sources:` line, and `pipeline/tools/writeup_numcheck.py` checks that each number of the prose is found in a file that its block or section names (see section 2.3).
* **"Not recorded"** means that the documents and the code do not say. Such items are collected in the last section.

Sources: `docs/FROZEN_CONFIG.md`, `docs/CONFIRM_PREREG.md`.

## Part 1. The pipeline as it is frozen

### 1.0 Overview: frozen configuration 1

**Frozen configuration 1** [internal label FROZEN-1] is the one fully automatic, plates-only configuration that was frozen on 2026-12-03 and scored once on the first sealed set after the seal of 2026-12-04 (commit `c07844f3e667ebdb88c6596232248091287bf4a9`, `docs/CONFIRM_PREREG.md` appendix A). Nothing in it was tuned at freezing time: each component takes the setting that its own study chose (`docs/FROZEN_CONFIG.md`, first paragraph). Bowls are out of scope; the configuration is for plated meals.

| # | stage | what frozen configuration 1 uses | chosen by (document) |
|---|---|---|---|
| 1 | capture | the low-ring capture [T2]: the 24 frames of the standard capture [T0] plus 8 low frames at 20 degrees elevation | `docs/LOW_RING.md` sections 0.3 and 1.9 |
| 2 | poses and depth | exported (ARKit-like) poses, the shipped pose refinement, depth as exported [rung B of the pose ladder] | `docs/SURFACE_BIAS.md`, `docs/POSE_DEPTH_REFINE.md` |
| 3 | segmentation | SAM 3 with the generic phrase "single food item", then a filter that keeps the k best detections per frame and name [P8a], then a heat-map assignment of names to instances [A1] | `docs/SAM_PROMPTING.md` addenda 1 to 3, `docs/HEATMAP_CONSENSUS.md` part A |
| 4 | volume | the shipped estimator of the pipeline, with the hidden-volume term, the learned correction switched off | `docs/LOW_RING.md` section 1.5, `docs/SURFACE_BIAS.md` |
| 5 | naming | a closed choice of a vision-language model among the 10 best text matches of a pooled image embedding [A5, internal label `C2.R.k5.K10.T0`] | `docs/NAME_3D.md` amendment A5 |
| 6 | density and calories | the adopted density rule, the nutrition table, a language-model fallback for names the table does not know | `docs/KCAL_E2E_BASELINE.md` |

Two points need to be said at once. First, the volume stage of frozen configuration 1 is the **shipped gate** [R0]: space carving when the scan allows it, plane closing otherwise (section 1.5). The blend of the two estimators [C1] that the owner chose later for single foods is **not** part of frozen configuration 1; its status is described in section 1.5(d). Second, the pipeline works in metres inside the geometry code, then in millilitres (cubic centimetres) for volume, grams for mass and kilocalories for energy.

The entry point of the pipeline is `foodscan.main.run`, which calls `run_meal.run`; the main settings are fixed in `SETTINGS` of `pipeline/foodscan/main.py` and passed to `run_meal` explicitly, so that a later change of the defaults of `run_meal` cannot move the main path silently. Frozen configuration 1 itself is wired by `pipeline/eval/frozen_run.py` and `pipeline/eval/frozen_gpu.py`; its constants are collected in `pipeline/eval/frozen_config.py`.

Sources: `docs/FROZEN_CONFIG.md`, `docs/CONFIRM_PREREG.md`, `pipeline/foodscan/main.py`, `pipeline/eval/frozen_config.py`.

### 1.1 Stage 1: capture input

**Goes in.** A person holding an iPhone (or iPad) with a LiDAR sensor walks around the plate. **Comes out.** A scan directory with, for every saved frame, an RGB image, a LiDAR depth map, a confidence map and the ARKit camera pose and intrinsics.

**What the capture app records.** The recorder of the capture app (`capture-app/Sources/ScanRecorder.swift`, layout quoted in the loader `pipeline/foodscan/loader.py`) writes one directory per scan:

| file | content |
|---|---|
| `meta.json` | device, resolutions, conventions; for plate scans the field `scanMode` (the value `plated`) and the guide mode (guided, free, off) |
| `frames.jsonl` | one line per saved frame: timestamp, tracking state, 4 x 4 camera-to-world transform, 3 x 3 intrinsics of the full-resolution RGB image |
| `rgb/NNNNNN.jpg` | colour image, 1920 x 1440, sensor (landscape) orientation |
| `depth/NNNNNN.f32` | LiDAR depth, 256 x 192, float32 little-endian metres |
| `smooth_depth/NNNNNN.f32` | the same grid, ARKit's temporally smoothed depth |
| `conf/NNNNNN.u8` | confidence per depth pixel: 0 low, 1 medium, 2 high |

The camera convention is ARKit's (+X right, +Y up, -Z forward); the loader converts to the OpenCV convention. The app saves every fourth ARFrame (`stride = 4` in `ScanRecorder`), which is 15 frames per second at ARKit's 60. The depth intrinsics are derived by scaling the RGB intrinsics to the depth grid.

**How a person is asked to capture.** `docs/collection_protocol.md` asks for a distance of 25 to 35 cm (the LiDAR bias grows quickly below 20 cm), tracking in the state `normal` before recording, and a slow orbit of 20 to 40 seconds: one full circle at about 45 degrees elevation, then one pass nearly top-down, with the whole plate in frame, and no strong backlight. The design of the live coverage guide of the app (colour from green to red by point density, a hint to scan from low angles because the unseen lower sides of rounded foods are the largest remaining volume error) is in `docs/COVERAGE_UI.md`. **Limit stated there:** the Apple-side code of the guide was written without Xcode, has never been compiled and has never run on a phone; "do not read anything here as 'the app builds' or 'the app works on a phone'". The first-build checklist is `capture-app/FIRST_BUILD.md`. A weighed real session with this protocol was designed (`docs/REAL_SESSION.md`, `docs/REAL_SESSION_PREREG.md`), but the owner decided on 2026-12-06 that no further real data are collected (`docs/FULL_PLATES.md` section 0.3), so no real capture with this protocol exists beyond the two scans below.

**What the evidence uses.** Two kinds of scan directories:

* *Simulated captures* (all of the evidence): renders at 1920 x 1440 with a simulated sensor and simulated pose drift (the generator is described in `DATASET.md`). Four capture designs appear in the result files (`docs/LOW_RING.md` section 0.3, `docs/VOL_DIAL.md` section 0.2): the **standard capture** [T0] with 24 frames (a ring at 35 to 65 degrees elevation plus a near-overhead pass); the **low-ring capture** [T2] with 32 frames (the 24 standard frames plus 8 low frames at 20 degrees elevation, each aimed at the dish centre at the orbit's own distance, raised in 5 mm steps until the nearest dish rim is at least 0.20 m away); a 64-frame full-coverage capture [T6] (rings at 15, 30, 50 and 70 degrees plus a near-overhead pass); and repeat captures of the same plate. Frozen configuration 1 uses the low-ring capture.
* *Two real scans* of one meal (a kiwi and a sweet potato, 4 items): the only real data with weighed masses (`docs/REAL_CHECK.md`, `docs/STATE_OF_WORK.md` section 4.1). They are reported, never used for a decision.

**Constants.**

| constant | value | where | discussed in |
|---|---|---|---|
| frames of the low-ring capture, low frames, elevation of the low frames | 32, 8, 20 degrees | `pipeline/eval/frozen_config.py`, symbol `T2_SPEC` | `docs/LOW_RING.md` |
| depth grid of the sensor | 256 x 192 | `capture-app/Sources/ScanRecorder.swift` (layout comment), `pipeline/foodscan/loader.py` (`lidar_size`) | `docs/collection_protocol.md` |
| frames saved per ARFrame | every 4th | `capture-app/Sources/ScanRecorder.swift`, `stride` | `docs/COVERAGE_UI.md` |
| depth beyond which a return is ignored | 0.8 m | `pipeline/foodscan/loader.py` and `pipeline/foodscan/fuse.py`, `max_depth` | `results/CARVE_PIPELINE.md` step 1 |
| confidence level kept by default | 2 (high) | `pipeline/foodscan/loader.py`, `CONF_HIGH` | `results/CARVE_PIPELINE.md` |
| tracking runaway test: speed limit, consecutive steps | 0.6 m/s, 5 | `pipeline/foodscan/loader.py`, `arkit_runaway` | `docs/STATE_OF_WORK.md` section 3 |

**Tried instead and dropped.** (i) A photogrammetric reconstruction with Apple Object Capture on one scan of a box gave sharper texture and a metric mesh after alignment to the ARKit frame, but it cannot take ARKit poses as input and was not carried into the pipeline (`docs/reconstruction.md`). (ii) The ARKit smoothed depth is stored but the pipeline reads the raw depth (`Frame.depth(smoothed=False)`). (iii) The front TrueDepth camera as a depth source: not measured (`pipeline/foodscan/main.py`, `TRUEDEPTH_WARNING`; `docs/TRUEDEPTH_CAPTURE.md`).

**Known failure modes.** LiDAR returns carry a bias that grows below 20 cm. A grazing view is noisier: in the simulator the axial error is multiplied by about 1.9 at 70 degrees incidence, which is why the low frames are deliberately noisier on horizontal surfaces (`docs/LOW_RING.md` section 0.3). Real LiDAR depth reads 5 to 11 mm too high one pixel outside an object edge (a halo, `results/CARVE_PIPELINE.md` section 6, item 8). ARKit tracking can run away (`arkit_runaway`). Real depth noise is larger than simulated: the scan's own estimate is 4.4 to 5.5 mm on the real scans against 2.0 mm in the simulator (`results/CARVE_PIPELINE.md` section 6, item 14).

Sources: `capture-app/Sources/ScanRecorder.swift`, `pipeline/foodscan/loader.py`, `docs/collection_protocol.md`, `docs/COVERAGE_UI.md`, `docs/LOW_RING.md`, `docs/VOL_DIAL.md`, `docs/reconstruction.md`, `results/CARVE_PIPELINE.md`, `pipeline/eval/frozen_config.py`, `pipeline/foodscan/fuse.py`.

### 1.2 Stage 2: pose refinement, TSDF fusion, view selection

**Goes in.** The scan directory of stage 1. **Comes out.** (i) the camera poses used for everything downstream (the exported poses, or refined ones when the self-check accepts the refinement), (ii) a fused point cloud and mesh (TSDF, 1.5 mm voxels), (iii) the list of depth views that the carving of stage 5 will use.

**Order inside `run_meal`** (`pipeline/foodscan/run_meal.py`, function `_run`): load the scan with the exported poses (frozen runs force `poses = arkit`) -> pose refinement (only when the scan has at least 8 frames) -> view policy -> TSDF fusion -> support-plane fit (stage 3).

**Pose refinement** (`pipeline/foodscan/pose_refine.py`, functions `pose_refine` and `refine_arrays`; module docstring). The refinement uses no texture. Up to 36 frames, evenly subsampled, are registered to each other at once in a pose graph solved by Gauss-Newton. Every pair of views contributes point-to-plane correspondences between denoised depth points (a local plane is fitted over a window of pixels, so that the pixel noise averages out), with a robust kernel and a correspondence gate that shrinks over the iterations. Table points fix height and tilt; points above the table plane, that is the food, get the weight factor `w_obj` (1.0) so that the food's own surfaces, seen from several sides, fix the in-plane translation and the yaw. Consecutive frames are tied by a smoothness prior on the world-frame pose change (ARKit drift is a smooth walk), and every frame has a weak absolute prior, so frames that see only table stay where they were. When food masks exist, a silhouette term (weight `w_sil`, 1) adds a visual-hull constraint: food points of one view must project inside the food mask of the other.

*Self-check.* A fraction (`holdout`, 0.25) of the view pairs is held out of the fit. The refined poses are kept only if the held-out residuals improve enough; otherwise the original poses come back (mode "refused"). Two accept rules exist. Rule "depth" (used when no masks exist): the held-out whole-cloud residual gain must be at least `min_gain` (0.30) and the residual on object points must not rise. Rule "object" (used when masks exist): the held-out food-point gain must be at least `min_gain_food` (0.10), the silhouette gain at least `min_gain_sil` (0.0), and the whole-cloud gain at least `min_gain_all` (0.03). In both rules no frame may move more than `max_shift` (0.05 m) or `max_rot_deg` (8 degrees). The value 0.30 was set on the clean development half of NutritionVerse-3D (a public set of scanned foods), where refining correct poses gives gains of at most 0.23 and drifted scans 0.3 to 0.9. The refinement is deterministic (fixed pair folds). The free global rigid transform of the solution is removed at the end (`_anchor`): relative poses are untouched, and the mean camera pose and the gravity direction stay those of the input.

*What it does, measured.* On 25 development scenes the rigid translation error of the exported poses (median over scenes, after the best rigid alignment, which is the error that volume sees) falls from 7.82 mm to 1.31 mm and the rotation error from 2.30 degrees to 0.41 degrees; the gate accepted the refinement on 23 of 25 scenes. The error with respect to the world frame (anchored on frame 0) is not reduced (12.76 mm before, 13.55 mm after), because the frame as a whole stays offset, which volume does not see (`docs/POSE_DEPTH_REFINE.md` section 1).

*The order of the stages in the automatic chain.* `run_meal.run(segment=True)` refines before SAM 3 has produced any mask, so the refinement falls back to the depth-only rule (a note "no masks" is written into every run record) and the per-item support from the mask ring (`support_local`) is skipped. The component studies that supplied masks first ran the mask-aware path. The effect on volume is described in `docs/REAL_MASKS.md`; a sensitivity family that supplies the chain's own masks first ("masks-first order" [family M]) is in `docs/FAMILY_M.md`.

**View policy** (`pipeline/foodscan/run_meal.py`, function `view_policy`). The fusion stride is 2 only if the median angular step between consecutive good frames about the look-at point (the least-squares point closest to all optical axes) is below `STEP_MAX_DEG` (3.0 degrees); this is the case for hand-held phone scans (100 to 300 frames, median step 0.2 to 1.5 degrees on the 9 real scans of the project). The simulated orbits of 24 to 32 views step 12 to 17 degrees, so every view is used. The confidence gate stays at level 2 unless fewer than `CONF_MIN_KEEP` (0.25) of the depth returns would survive; then the highest level that keeps that share is used. The depth views of the carving (stage 5) use every frame (`carve_view_stride` 1).

**TSDF fusion** (`pipeline/foodscan/fuse.py`, function `fuse`). The depth of every good frame, masked by confidence and by `max_depth` (0.8 m), is integrated into an Open3D `VoxelBlockGrid` with voxel size `voxel` (0.0015 m) and block resolution 8. Each voxel keeps a truncated signed distance D and a weight W, updated per frame by the standard weighted running average

```
d_k(x) = clamp( z_obs(x) - z(x), -mu, +mu ) / mu            (signed distance along the ray, truncated)
D_k(x) = ( W_{k-1}(x) D_{k-1}(x) + w d_k(x) ) / ( W_{k-1}(x) + w ),     W_k = W_{k-1} + w,   w = 1
```

with the truncation mu equal to 8 voxels, the default of the library (`trunc_voxel_multiplier`), that is 12 mm. The surface is extracted as a mesh and a point cloud. Two details matter for volume. The depth intrinsics are shifted by half a pixel before integration, because ARKit's pixel index refers to the pixel corner while the loader puts pixel centres on integers; without the shift every surface sits about 0.6 mm low (the support plane 0.87 mm below the table on the scanned-object benchmark, 0.00 mm with the shift). `canonical_order` sorts the points and vertices lexicographically, because the library returned the same points in thread-timing order, which changed the random draws of the plane fit and moved the plane by 0.1 to 4 mm on drifted scans. In carve mode the TSDF enters the volume only through the footprint, the cap (the per-cell maximum height) and the labels of the points; the TSDF mesh volume is reported but is not the reported volume (`docs/SURFACE_BIAS.md` section 1).

**Constants.**

| constant | value | where | discussed in |
|---|---|---|---|
| shipped refinement keywords: masks used, raw points, stride, window, silhouette weight, object weight, accept rule | True, True, 2, 5, 1, 1.0, "object" | `pipeline/foodscan/run_meal.py`, `POSE_REFINE_DEFAULT_KW` (same in `pipeline/foodscan/main.py`, `SETTINGS["pose_refine_kw"]`) | `results/nv3d/e2e/POSE_REFINE.md` |
| maximum number of frames in the solve, stride and window of the function defaults, minimum confidence level of the depth used | 36, 4, 9, 1 | `pipeline/foodscan/pose_refine.py`, `pose_refine` | `results/nv3d/e2e/POSE_REFINE.md` |
| held-out fraction, whole-cloud gain, largest shift, largest rotation | 0.25, 0.30, 0.05 m, 8.0 degrees | `pipeline/foodscan/pose_refine.py`, `refine_arrays` | same |
| object-rule gains: food points, silhouette, whole cloud | 0.10, 0.0, 0.03 | `pipeline/foodscan/pose_refine.py`, `refine_arrays` | same |
| depth noise the millimetre constants of the solver were designed for (used only by the optional noise adaptation, which is off) | 0.0028 m | `pipeline/foodscan/pose_refine.py`, `SIGMA_REF` | `results/nv3d/e2e/POSE_REFINE.md` |
| largest median step for fusion stride 2, smallest share of returns kept by the confidence gate, frames probed for that share | 3.0 degrees, 0.25, 8 | `pipeline/foodscan/run_meal.py`, `STEP_MAX_DEG`, `CONF_MIN_KEEP`, `view_policy` | comment above `view_policy` |
| TSDF voxel size, block resolution, depth limit | 0.0015 m, 8, 0.8 m | `pipeline/foodscan/main.py` (`SETTINGS["voxel"]`), `pipeline/foodscan/fuse.py` (`fuse`) | `docs/SURFACE_BIAS.md` section 1 |

**Tried instead and dropped.** The documents report: (i) a noise-adaptive version of the refinement (`noise_adapt`, constants scaled by the measured depth noise) is optional and off, because it was worse on a real scan and on the second synthetic benchmark (`pipeline/foodscan/main.py`, comment above `SETTINGS`, quoting `results/BEST_RESULTS.md` sections 8 and 10a); (ii) a feature-based pose correction (`pose_correct`) and a depth-odometry refinement (`pipeline/foodscan/depth_odometry.py`, for TrueDepth scans) exist as options and are not used (`pipeline/foodscan/run_meal.py`); (iii) the pre-registered pose and depth arms of `docs/POSE_DEPTH_REFINE.md` sections 3 to 8 (see the entry of the verdicts below); (iv) a fusion stride of 2 for the 24-view orbits (the earlier default) cost accuracy: on the third synthetic benchmark the median error went from 53 to 34 when frames were no longer dropped (comment above `view_policy` in `pipeline/foodscan/run_meal.py`).

**Known failure modes.** The refinement can be refused (2 of 25 development scenes); a refusal near the threshold can change every item of the scan by 10 % or more; in the automatic order the depth-only rule accepts less than the mask-aware rule (on the real towel scan the volumes moved from -0.5 and -1.3 % to -13 and -11 %; on 21 development scenes with true masks held fixed the median signed error moved from +10.6 % to +5.7 %; `docs/CONFIRM_PREREG.md` amendment B14). The refined frame stays about 2 degrees off gravity, so the plane fit of stage 3 can be tilted (`docs/POSE_DEPTH_REFINE.md` section 2). With few views or one-sided orbits the later carving gate refuses carving (stage 5). The simulator's pose drift is not the real one: its rotation inconsistency is about twice the real one and its global tilt is 3 to 10 times the real deviation of the up direction, from two real scans (`docs/CONFIRM_PREREG.md` section 9 and amendment B7).

Sources: `pipeline/foodscan/run_meal.py`, `pipeline/foodscan/pose_refine.py`, `pipeline/foodscan/fuse.py`, `pipeline/foodscan/main.py`, `docs/POSE_DEPTH_REFINE.md`, `docs/CONFIRM_PREREG.md`, `docs/SURFACE_BIAS.md`, `docs/REAL_MASKS.md`, `docs/FAMILY_M.md`, `results/nv3d/e2e/POSE_REFINE.md`.

### 1.3 Stage 3: support surface

**Goes in.** The fused cloud and, later in the chain, the item labels of stage 4. **Comes out.** The global table plane, and for every item a flat support plane raised to the dish under it (the "dish offset"), against which the item's height and volume are measured.

**Table plane** (`pipeline/foodscan/volume.py`, `fit_support_plane_info`). (1) A coarse plane by seeded RANSAC (`ransac_plane`, 2000 iterations, inlier threshold 2 mm). With gravity known (ARKit +Y), only planes within 15 degrees of horizontal are accepted, so that a wall in a room scan cannot win. (2) Only points at most `band` (0.02 m) above the coarse plane are kept, so that food piles and plate rims cannot pull the plane up. (3) RANSAC on that band, then two least-squares passes on the inliers. (4) The gravity gate, mode "hard" (`GRAVITY_GATE_MODE`): a fit whose normal differs from gravity by more than `max_tilt_deg` (2.0 degrees) is replaced by the gravity-aligned plane through the robust lowest band, and the event is flagged (`gravity_fallback`). The height of a point above the plane is `h(x) = n . x + d`.

**Dish surface and dish offset** (`pipeline/foodscan/dish_surface.py`, function `dish_surface`; used with the setting `dish_surface = "flat"`). Food on a plate rests above the fitted table plane, and volume integrated from the table counts the slab under the food (about 11.8 percentage points on the synthetic plated benchmark, `pipeline/foodscan/dish_surface.py` docstring). The module fits one smooth height field f(u, v), the height of the dish above the table plane in plan coordinates, from all non-food points near the food: points between `INNER_M` (0.004 m) and `NEAR_M` (0.03 m) of the food footprint in plan distance and between `H_LO` (0.002 m) and `H_HI` (0.06 m) above the table. A constant, a plane or a quadratic polynomial is fitted by a one-sided robust loop (residuals kept between -3 and +1 robust scales, so that rim, sauce and halo bleed above the surface are discarded), and the order is raised only if the robust scale falls to 0.8 of its value. The fit is refused if too few points exist (`MIN_PTS`, 500), if fewer than `MIN_FRAC` (0.5) of the non-food points in the band are dish, or if the scale stays above `MAX_SCALE` (0.004 m). The surface is never below `DISH_MIN_M` (0.005 m), the base thickness of a plate (measured table plates have a 4 to 6 mm floor). In mode "flat" each item's support is the flat plane through the **median height of f under the item's footprint** (the dish offset, recorded as `dish_dz_mm`); it replaces the table plane for that item when the offset exceeds 1 mm:

```
Pi_i : n . x + d - delta_i = 0 ,   delta_i = median over the footprint of max( f(u,v) , 0.005 m )
```

The item's height, footprint and carving columns are then measured from `Pi_i`. The mask-ring estimate of the support (`support_local`, `pipeline/foodscan/mask_evidence.py`) is the older alternative; it needs the masks before the refinement and is skipped in the automatic order.

**Constants.**

| constant | value | where | discussed in |
|---|---|---|---|
| RANSAC iterations, inlier threshold, lowest-band height, gravity gate | 2000, 0.002 m, 0.02 m, 2.0 degrees | `pipeline/foodscan/volume.py`, `fit_support_plane_info` arguments and `GRAVITY_GATE_MODE` | `docs/STATE_OF_WORK.md` section 3 |
| smallest coarse-plane agreement with gravity | 15 degrees | `pipeline/foodscan/volume.py`, `fit_support_plane_info` body | same |
| dish surface: plan band around the food, height band, minimum share, minimum points, scale limit, order gain, one-sided band, floor | 0.004 to 0.03 m, 0.002 to 0.06 m, 0.5, 500, 0.004 m, 0.8, 1.0 and 3.0, 0.005 m | `pipeline/foodscan/dish_surface.py` (`INNER_M`, `NEAR_M`, `H_LO`, `H_HI`, `MIN_FRAC`, `MIN_PTS`, `MAX_SCALE`, `GAIN`, `UP_S`, `DOWN_S`, `DISH_MIN_M`) | `docs/DISH_SURFACE.md`, `docs/FULL_PLATES.md` section 0.6 |
| dish mode of frozen configuration 1 | "flat" | `pipeline/foodscan/main.py`, `SETTINGS["dish_surface"]` | `docs/FROZEN_CONFIG.md` section 1.1 |

**Tried instead and dropped.** (i) A fitted container template (an empty plate or bowl scanned once and registered by ICP) or an axisymmetric bowl model was the recommended design for bowls (`docs/container_geometry.md`), is implemented as an option (`pipeline/foodscan/container.py`) and is not used; bowls are out of scope for the thesis. (ii) The pre-declared dish-surface arms of `docs/DISH_SURFACE.md` (a surface of revolution fitted to the visible dish, arm `a_p70`) lowered the error on bowls by 9.4 points (interval excludes 0) and changed nothing on plates, because the plate path falls back to the stock fit; a post hoc constant raise of the support by 2 mm (`s_off2`) is a bias knob tied to the sensing condition and is not recommended (section 5 there). (iii) The continuous "shrink" and "soft" gravity gates are options; they change the median error by at most 0.4 points in either direction and the sign depends on the data set (`docs/STATE_OF_WORK.md` section 4.1), so the hard gate stays.

**Known failure modes.** The gravity fallback fires on 12 of 25 development scenes because the refined frame's own up axis is about 2 degrees off the true one, so the 2-degree gate rejects a table fit that is only 0.6 degrees off and installs a gravity plane that is 1.8 degrees off (`docs/DISH_SURFACE.md` section 5, `docs/POSE_DEPTH_REFINE.md` section 2); the height of the plane at the dish centre then differs from the true one by 4.39 mm (median, absolute) with no consistent sign. To first order a plane-height error of 1 mm changes an item of median size by 5.49 % of its volume (`docs/POSE_DEPTH_REFINE.md` section 2), but the item-local support makes the propagation partial (observed slope 0.41, interval including 0). On real scans food on a plate or a towel rests 4 to 11 mm above the fitted table plane, and each mm costs 3.1 mL for the kiwi and 5.5 to 6.8 mL for the sweet potato (`docs/STATE_OF_WORK.md` section 4.1). The dish surface assumes one dish per scene; a bowl filled to the rim shows only its rim; clutter within 3 cm of the food is taken as dish (`pipeline/foodscan/dish_surface.py` docstring).

Sources: `pipeline/foodscan/volume.py`, `pipeline/foodscan/dish_surface.py`, `pipeline/foodscan/main.py`, `docs/DISH_SURFACE.md`, `docs/POSE_DEPTH_REFINE.md`, `docs/container_geometry.md`, `docs/STATE_OF_WORK.md`, `docs/FULL_PLATES.md`, `docs/FROZEN_CONFIG.md`.

<!-- next: stage 1.4 -->
