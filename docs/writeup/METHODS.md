# Methods: the pipeline as it is frozen, and how its results are produced and protected

This file has two parts. Part 1 describes the pipeline stage by stage as it is frozen today, so that a reader who has never seen the project can follow what goes in and what comes out of each stage, which constants are used and where they live in the code, what was tried instead, and how each stage is known to fail. Part 2 describes the evaluation: the metrics, the statistics, and the measures that keep the results honest.

How to read it.

* **What the evidence is.** Everything in this project is simulated except two weighed real scans of two foods (a kiwi and a sweet potato, one meal). The scans are renders of scanned food meshes with a simulated LiDAR and simulated pose drift. Every statement about accuracy in this file is about those simulated scans unless it says otherwise. Nothing here is a claim about real meals.
* **Labels of evidence.** A result carries one of three labels: *sealed test* (pre-registered and scored once), *development* (plates that were looked at before; selection may have used them), *exploratory* (post hoc, no rule declared before). This file quotes only the definitions of the pipeline and of the evaluation; the results with their labels are in the results files of the kit (`docs/writeup/RESULTS_VOLUME.md`, `docs/writeup/RESULTS_SEG_NAME_KCAL.md`).
* **Names.** Internal labels are opaque. A reader's name is used and the internal label is given once in brackets so that the files can be found; `docs/writeup/GLOSSARY.md` lists them.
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

**How a person is asked to capture.** `docs/collection_protocol.md` asks for a distance of 25 to 35 cm (the LiDAR bias grows quickly below 20 cm), tracking in the state `normal` before recording, and a slow orbit of 20 to 40 seconds: one full circle at about 45 degrees elevation, then one pass nearly top-down, with the whole plate in frame, and no strong backlight. The design of the live coverage guide of the app (colour from green to red by point density, a hint to scan from low angles because the unseen lower sides of rounded foods are the largest remaining volume error) is in `docs/COVERAGE_UI.md`. **Limit stated there:** the Apple-side code of the guide was written without Xcode, has never been compiled and has never run on a phone; "do not read anything here as 'the app builds' or 'the app works on a phone'". The first-build checklist is `capture-app/FIRST_BUILD.md`. A weighed real session with this protocol was designed (`docs/REAL_SESSION.md`, `docs/REAL_SESSION_PREREG.md`), but the owner decided on 2026-12-06 that no further real data are collected (`docs/FULL_PLATES.md` section 0.6), so no real capture with this protocol exists beyond the two scans below.

**What the evidence uses.** Two kinds of scan directories:

* *Simulated captures* (all of the evidence): renders at 1920 x 1440 with a simulated sensor and simulated pose drift (the generator is described in `docs/writeup/DATASET.md`). Four capture designs appear in the result files (`docs/LOW_RING.md` section 0.3, `docs/VOL_DIAL.md` section 0.2): the **standard capture** [T0] with 24 frames (a ring at 35 to 65 degrees elevation plus a near-overhead pass); the **low-ring capture** [T2] with 32 frames (the 24 standard frames plus 8 low frames at 20 degrees elevation, each aimed at the dish centre at the orbit's own distance, raised in 5 mm steps until the nearest dish rim is at least 0.20 m away); a 64-frame full-coverage capture [T6] (rings at 15, 30, 50 and 70 degrees plus a near-overhead pass); and repeat captures of the same plate. Frozen configuration 1 uses the low-ring capture.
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

**Tried instead and dropped.**

* A photogrammetric reconstruction with Apple Object Capture on one scan of a box gave sharper texture and a metric mesh after alignment to the ARKit frame, but it cannot take ARKit poses as input and was not carried into the pipeline (`docs/reconstruction.md`).
* A reconstruction-based geometry source with a joint pose fit (Gaussian-splat fitting): "do not adopt a reconstruction-based geometry source. The pose refinement is real but volume-neutral and unsafe on real scans; the rendered depth hurts" (`docs/GS_RECON.md`, section 0 item 7). A splat plus LiDAR for depth, segmentation and shape completion gave metric depth cleaner than the raw LiDAR on simulated scans, but no arm was adopted (no primary metric improved with the interval excluding 0) and the study says to adopt nothing until a real-scan check exists (`docs/SPLAT_FUSION.md`).
* Structure from motion and multi-view stereo in the style of a published volume method: stereo depth is less accurate than LiDAR on surfaces (2.7 to 4.1 mm against 1.3 mm median) and covers about half the image; "do not adopt"; structure-from-motion pose refinement is a very good relative-pose estimator but gives no volume gain (`docs/VOLE_MVS.md` section 5).
* The ARKit smoothed depth is stored but the pipeline reads the raw depth (`Frame.depth(smoothed=False)`).
* The front TrueDepth camera as a depth source: in simulation it has no measurable benefit (the paired difference to LiDAR is -0.8 to +4.6 points depending on the noise structure assumed; `docs/TRUEDEPTH_SIM.md`), and its capture mode in the app was written without Xcode and never run (`docs/TRUEDEPTH_CAPTURE.md`).
* A Bayesian occupancy belief with information gain, as a fusion and as a rule for when to stop scanning: "yes as a fusion, no as a way to make the volume better or to say when to stop" (`docs/BAYES_FUSION.md`, section 3).

**Known failure modes.** `LiDAR bias explodes below 20 cm` (the protocol's own words). A grazing view is noisier: in the simulator the axial error is multiplied by about 1.9 at 70 degrees incidence, which is why the low frames are deliberately noisier on horizontal surfaces (`docs/LOW_RING.md` section 0.3). Real LiDAR depth reads 5 to 11 mm too high one pixel outside an object edge (a halo, `results/CARVE_PIPELINE.md` section 6, item 8). ARKit tracking can run away (`arkit_runaway`). Real depth noise is larger than simulated: the scan's own estimate is 4.4 to 5.5 mm on the real scans against 2.0 mm in the simulator (`results/CARVE_PIPELINE.md` section 6, item 14).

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

with the truncation mu equal to 8 voxels (8 x 1.5 mm), the default of the library (`trunc_voxel_multiplier`). The surface is extracted as a mesh and a point cloud. Two details matter for volume. The depth intrinsics are shifted by half a pixel before integration, because ARKit's pixel index refers to the pixel corner while the loader puts pixel centres on integers; without the shift every surface sits about 0.6 mm low (the support plane 0.87 mm below the table on the scanned-object benchmark, 0.00 mm with the shift). `canonical_order` sorts the points and vertices lexicographically, because the library returned the same points in thread-timing order, which changed the random draws of the plane fit and moved the plane by 0.1 to 4 mm on drifted scans. In carve mode the TSDF enters the volume only through the footprint, the cap (the per-cell maximum height) and the labels of the points; the TSDF mesh volume is reported but is not the reported volume (`docs/SURFACE_BIAS.md` section 1).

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

**Tried instead and dropped.** The documents report: (i) a noise-adaptive version of the refinement (`noise_adapt`, constants scaled by the measured depth noise) is optional and off, because it was worse on a real scan and on the second synthetic benchmark (`pipeline/foodscan/main.py`, comment above `SETTINGS`, quoting `results/BEST_RESULTS.md` sections 8 and 10a); (ii) a feature-based pose correction (`pose_correct`) and a depth-odometry refinement (`pipeline/foodscan/depth_odometry.py`, for TrueDepth scans) exist as options and are not used (`pipeline/foodscan/run_meal.py`); (iii) the pre-registered pose and depth arms of `docs/POSE_DEPTH_REFINE.md` sections 3 to 8: leave-one-out TSDF registration, a pose graph, coloured registration, multi-frame depth denoising (the arm that the selection rule picked, not better than the shipped refinement: -1.8 [-6.4, 0.6] points), a depth-bias field, their combinations, a levelling of the global frame after the refinement, and gravity-anchored poses in the simulator; the document's verdict is that every arm's paired interval against the shipped pipeline includes 0 (79 items, 25 scenes), so nothing replaces the shipped refinement; (iv) a fusion stride of 2 for the 24-view orbits (the earlier default) cost accuracy: on the third synthetic benchmark the median error went from 53 to 34 when frames were no longer dropped (comment above `view_policy` in `pipeline/foodscan/run_meal.py`).

**Known failure modes.** The refinement can be refused (2 of 25 development scenes); a refusal near the threshold can change every item of the scan by 10 % or more; in the automatic order the depth-only rule accepts less than the mask-aware rule (on the real towel scan the volumes moved from -0.5 and -1.3 % to -13 and -11 %; on 21 development scenes with true masks held fixed the median signed error moved from +10.6 % to +5.7 %; `docs/CONFIRM_PREREG.md` amendment B14). The simulated exported poses have no gravity anchor, so the up direction of the frame is on average 2.05 degrees from the true one and the refinement keeps it (`docs/POSE_DEPTH_REFINE.md` section 6.4); real ARKit poses are gravity-anchored. With few views or one-sided orbits the later carving gate refuses carving (stage 5). The simulator's pose drift is not the real one: its rotation inconsistency is about twice the real one and its global tilt is 3 to 10 times the real deviation of the up direction, from two real scans (`docs/CONFIRM_PREREG.md` section 9 and amendment B7).

Sources: `pipeline/foodscan/run_meal.py`, `pipeline/foodscan/pose_refine.py`, `pipeline/foodscan/fuse.py`, `pipeline/foodscan/main.py`, `docs/POSE_DEPTH_REFINE.md`, `docs/CONFIRM_PREREG.md`, `docs/SURFACE_BIAS.md`, `docs/REAL_MASKS.md`, `docs/FAMILY_M.md`, `results/nv3d/e2e/POSE_REFINE.md`.

### 1.3 Stage 3: support surface

**Goes in.** The fused cloud and, later in the chain, the item labels of stage 4. **Comes out.** The global table plane, and for every item a flat support plane raised to the dish under it (the "dish offset"), against which the item's height and volume are measured.

**Table plane** (`pipeline/foodscan/volume.py`, `fit_support_plane_info`). (1) A coarse plane by seeded RANSAC (`ransac_plane`, 2000 iterations, inlier threshold 2 mm). With gravity known (ARKit +Y), only planes within 15 degrees of horizontal are accepted, so that a wall in a room scan cannot win. (2) Only points at most `band` (0.02 m) above the coarse plane are kept, so that food piles and plate rims cannot pull the plane up. (3) RANSAC on that band, then two least-squares passes on the inliers. (4) The gravity gate, mode "hard" (`GRAVITY_GATE_MODE`): a fit whose normal differs from gravity by more than `max_tilt_deg` (2.0 degrees) is replaced by the gravity-aligned plane through the robust lowest band, and the event is flagged (`gravity_fallback`). The height of a point above the plane is `h(x) = n . x + d`.

**Dish surface and dish offset** (`pipeline/foodscan/dish_surface.py`, function `dish_surface`; used with the setting `dish_surface = "flat"`). Food on a plate rests above the fitted table plane, and volume integrated from the table counts the slab under the food (about 11.8 percentage points on the synthetic plated benchmark, `pipeline/foodscan/dish_surface.py` docstring). The module fits one smooth height field f(u, v), the height of the dish above the table plane in plan coordinates, from all non-food points near the food: points between `INNER_M` (0.004 m) and `NEAR_M` (0.03 m) of the food footprint in plan distance and between `H_LO` (0.002 m) and `H_HI` (0.06 m) above the table. A constant, a plane or a quadratic polynomial is fitted by a one-sided robust loop (residuals kept between -3 and +1 robust scales, so that rim, sauce and halo bleed above the surface are discarded), and the order is raised only if the robust scale falls to 0.8 of its value (`GAIN`). The fit is refused if too few points exist (`MIN_PTS`, 500), if fewer than `MIN_FRAC` (0.5) of the non-food points in the band are dish, or if the scale stays above `MAX_SCALE` (0.004 m). The surface is never below `DISH_MIN_M` (0.005 m), the base thickness of a plate (measured table plates have a 4 to 6 mm floor). In mode "flat" each item's support is the flat plane through the **median height of f under the item's footprint** (the dish offset, recorded as `dish_dz_mm`); it replaces the table plane for that item when the offset exceeds 1 mm:

```
Pi_i : n . x + d - delta_i = 0 ,   delta_i = median over the footprint of max( f(u,v) , 0.005 m )          # DISH_MIN_M = 0.005
```

The item's height, footprint and carving columns are then measured from `Pi_i`. The mask-ring estimate of the support (`support_local`, `pipeline/foodscan/mask_evidence.py`) is the older alternative; it needs the masks before the refinement and is skipped in the automatic order.

**Constants.**

| constant | value | where | discussed in |
|---|---|---|---|
| RANSAC iterations, inlier threshold, lowest-band height, gravity gate | 2000, 0.002 m, 0.02 m, 2.0 degrees | `pipeline/foodscan/volume.py`, `fit_support_plane_info` arguments and `GRAVITY_GATE_MODE` | `docs/STATE_OF_WORK.md` section 3 |
| smallest coarse-plane agreement with gravity | 15 degrees | `pipeline/foodscan/volume.py`, `fit_support_plane_info` body (`np.radians(15)`) | same |
| dish surface: plan band around the food, height band, minimum share, minimum points, scale limit, order gain, one-sided band, floor | 0.004 to 0.03 m, 0.002 to 0.06 m, 0.5, 500, 0.004 m, 0.8, 1.0 and 3.0, 0.005 m | `pipeline/foodscan/dish_surface.py` (`INNER_M`, `NEAR_M`, `H_LO`, `H_HI`, `MIN_FRAC`, `MIN_PTS`, `MAX_SCALE`, `GAIN`, `UP_S`, `DOWN_S`, `DISH_MIN_M`) | `docs/DISH_SURFACE.md`, `docs/FULL_PLATES.md` section 0.6 |
| dish mode of frozen configuration 1 | "flat" | `pipeline/foodscan/main.py`, `SETTINGS["dish_surface"]` | `docs/FROZEN_CONFIG.md` section 1.1 |

**Tried instead and dropped.** (i) A fitted container template (an empty plate or bowl scanned once and registered by ICP) or an axisymmetric bowl model was the recommended design for bowls (`docs/container_geometry.md`), is implemented as an option (`pipeline/foodscan/container.py`) and is not used; bowls are out of scope for the thesis. (ii) The pre-declared dish-surface arms of `docs/DISH_SURFACE.md` (a surface of revolution fitted to the visible dish, arm `a_p70`) lowered the error on bowls by 9.4 points (interval excludes 0) and changed nothing on plates, because the plate path falls back to the stock fit; a post hoc constant raise of the support by 2 mm (`s_off2`) is a bias knob tied to the sensing condition and is not recommended (section 5 there). (iii) The levelling of the global frame after the refinement (arm `g_level` of `docs/POSE_DEPTH_REFINE.md` section 6) does not improve the volume, as the first-order estimate had predicted. (iv) The continuous "shrink" and "soft" gravity gates are options; they change the median error by at most 0.4 points in either direction and the sign depends on the data set (`docs/STATE_OF_WORK.md` section 4.1), so the hard gate stays.

**Known failure modes.** The gravity fallback fires on 12 of 25 development scenes because the up axis of the refined frame is about 2 degrees off the true one, so the 2-degree gate rejects a table fit that is only 0.6 degrees off and installs a gravity plane that is 1.8 degrees off (`docs/DISH_SURFACE.md` section 5). The study of the gate then found that on these simulated scans the fallback should not fire: the fit is right and the frame's up axis is wrong, because the simulator's exported poses have no gravity anchor; with the gate off the plane normal is 0.11 degrees from the truth and the dish-centre height error 0.57 mm, against 1.90 degrees and 0.84 mm with the hard gate. An earlier figure of 4.39 mm for the height error was measured in the raw frame and includes a translation offset of the frame that does not matter for volume; it was corrected to 0.84 mm in the aligned frame (`docs/POSE_DEPTH_REFINE.md` section 6.4, `docs/REAL_CHECK.md`). To first order a plane-height error of 1 mm changes an item of median size by 5.49 % of its volume (`docs/POSE_DEPTH_REFINE.md` section 2). On real scans food on a plate or a towel rests 4 to 11 mm above the fitted table plane, and each mm costs 3.1 mL for the kiwi and 5.5 to 6.8 mL for the sweet potato (`docs/STATE_OF_WORK.md` section 4.1). The dish surface assumes one dish per scene; a bowl filled to the rim shows only its rim; clutter within 3 cm of the food is taken as dish (`pipeline/foodscan/dish_surface.py` docstring).

Sources: `pipeline/foodscan/volume.py`, `pipeline/foodscan/dish_surface.py`, `pipeline/foodscan/main.py`, `docs/DISH_SURFACE.md`, `docs/POSE_DEPTH_REFINE.md`, `docs/container_geometry.md`, `docs/STATE_OF_WORK.md`, `docs/FULL_PLATES.md`, `docs/FROZEN_CONFIG.md`.

### 1.4 Stage 4: segmentation

**Goes in.** The RGB frames, the poses and the fused cloud of stages 1 to 3. **Comes out.** A set of 3D food instances ("items"), each with a mask in every view that sees it, a set of fused points, and a name decided by the heat-map assignment A1; and a name set with counts that stage 6 produced and that steered the segmentation.

**Why two passes of the segmenter.** The naming of stage 6 names instances, so instances must exist before the names. The name-driven steps (the filter P8a and the assignment A1) take a name set with counts, so the names must exist before them. Frozen configuration 1 therefore runs the same SAM 3 model twice on the same frames, with the detections of both passes stored and replayed on CPU (`docs/FROZEN_CONFIG.md` section 1.2). In order:

1. *Pass A.* SAM 3 in image mode on every frame, with the generic phrase "single food item" and the auxiliary prompts (plate, bowl, cup, fork, knife, spoon, napkin, phone, sauce, food item), and no food names. Output: per frame and prompt up to 60 binary masks with scores, kept down to a score floor of 0.05 (the "dump").
2. *Instances.* The shipped path (pose refinement, fusion, lift, no merging) is replayed on dump A with an empty name list. The kept items are the instance set, with their masks.
3. *Name bundle and naming* (stage 6): for each instance 5 views chosen by visibility, then one name per instance.
4. *Name set and counts.* The distinct names, in order of first appearance; the count of a name is the number of pass-A instances that received it.
5. *Pass B.* SAM 3 on the names that dump A does not hold, as text prompts.
6. *Filter P8a.* For every name prompt, keep per frame only the `k` best detections, `k` = the count of that name (`{"topk": "count"}`); the generic and auxiliary prompts are untouched.
7. *Shipped path again* on the filtered dump with the names as prompts: lift, instances, volume (stage 5), mass, calories.
8. *Assignment A1.* Heat-map evidence for the name set over the filtered dump, then a count-constrained assignment of the names to the kept instances of step 7 gives the final name of every item.
9. *Re-pricing* of the items under their final names (stage 7).

**From masks to instances** (`pipeline/foodscan/segment.py`, `pipeline/foodscan/labels.py`).

* *Thresholds on the stored scores.* A generic detection counts at score 0.3 (`FOOD_THRESH`), a name detection at 0.2 (`NAME_THRESH`), a one-word category name such as "fruit" or "meat" at 0.3 (`VAGUE_NAME_THRESH`, set `VAGUE_NAMES`), an auxiliary detection (container or clutter) at 0.3 (`AUX_THRESH`). If no usable food is found, `run_meal.run` repeats the run once with the relaxed threshold 0.1 (`RELAX_THRESH`).
* *Per-frame refinement* (`refine_frame`). A name mask that covers at least half of a generic instance (`name_cover` 0.5), with IoU below `split_iou` (0.7) and area above `split_area` (0.05) of the instance, is carved out of it as its own named instance; every other instance takes the name whose masks cover at least half of it; a name mask with score at least `add_thresh` (0.5) that covers no instance becomes an instance of its own. Specific names claim before vague ones, because "fruit" also fires on a sweet potato.
* *Association across views* (`link_instances`, method "covote"). Every frame's masks get ids that are unique to the frame (from `FIRST_RAW_ID`, 1000, up). The ids are lifted onto the fused points, and ids are merged by average-linkage clustering of the id-by-id co-vote cosine matrix, cut at distance `cluster_thresh` (0.8); two ids of the same frame never merge (cannot-link). A cluster seen in fewer than `min_frames` (2) frames is dropped as noise, and at most `max_ids` (252) clusters are kept.
* *Lift to 3D* (`lift_for_meal`, `lift_scan`). For each frame, each fused point that projects inside the image and is not occluded (its camera depth agrees with the LiDAR depth within `depth_tol` 0.01 m, with 1.5 times that tolerance for medium-confidence pixels) casts a vote for the label under its pixel. Votes are weighted by cosine of the viewing angle and by a mask-quality factor (weighting "cos+qual", chosen when the masks were co-vote linked, `DEFAULT_LINKED_WEIGHTING`); grazing views above 75 degrees are dropped (`max_grazing_deg`); a point needs at least `min_nvotes` (2) votes; the label is the vote winner, and its vote share is kept as a confidence.
* *Merging and fragments.* Frozen configuration 1 does **not** merge: the plated stack sets the merge mode to "none", so instances stay as lifted. (The shipped default for single items, `merge="name"`, merges touching instances of one name by the rules `merge_contiguous` and `MERGE_*` in `pipeline/foodscan/labels.py`; it is not used here.) A fragment is therefore a separate item. Fragments are dealt with in three places: A1 lets an instance beyond the name slots join its best-scoring name; the volume stage treats every item separately; and the scorer absorbs fragments into the one row with the largest overlap while keeping their volume in the plate total (section 2.1, M2 and M3).

**The filter P8a.** SAM 3 text prompts fire on neighbouring foods: on the development scenes 34.8 % of the area of name-prompt detections (score at least 0.2) lies on a food of another name, although the top-scoring detection per frame and name is on the right food in 98.7 % of the cases; the wrong-name mass is in the lower-scoring detections. Keeping only the best `k` detections removed most of it (own-name accuracy 66.4 % to 83.6 % on the development scenes and 60.4 % to 79.2 % on the 29 test scenes of that study, which earlier studies had already scored; `docs/SAM_PROMPTING.md`). The study used the true name counts for `k`; frozen configuration 1 takes them from the naming stage. The same study's frozen recipe also contained an exemplar refinement before the filter (P3fg, a full-frame second pass with positive and negative box exemplars); it was **not** adopted into frozen configuration 1, because it exists only in a form coupled to the ground truth and an automatic version would have been new, unrehearsed code (`docs/CONFIRM_PREREG.md` amendment B16; the study's own numbers for the pair do not transfer exactly).

**The assignment A1** (`pipeline/eval/frozen_a1.py` calling `pipeline/eval/heat_field.py`, `pipeline/eval/heat_core.py`, `pipeline/eval/heat_name.py`; `docs/HEATMAP_CONSENSUS.md` part A).

* *Evidence.* For every fused point in a region around the plate (radius `roi_r` 0.18 m, heights `h_lo` -0.01 m to `h_hi` 0.15 m) and every prompt of the dump, the evidence in one view is the largest, over the masks of that prompt with score at least `floor` (0.05), of the mask's score at the point's pixel (zero outside every mask). A view counts only if the point is visible in it (depth difference below `depth_tol`, 0.01 m); its weight is the cosine of the viewing angle times `min(1, dist_ref / camera depth)` with `dist_ref` 0.35 m. The evidence of a point is the weighted mean over the views.
* *Posterior.* For each name `k` the evidence `a_k` is divided by its 95th percentile over the foreground points and capped at 1, which gives `r_k`; a background class is the largest of the plate, bowl and clutter evidence and `c_t` (0.3) times one minus the generic-food evidence. The posterior is `p_k = (r_k + eps)^beta / sum_j (r_j + eps)^beta` with `eps` 0.02 and `beta` 3.0 for A1 (the default of the field itself, `HEAT_CFG`, is 1.0); renormalised over the names only it is `q(k | point)`.
* *Score and assignment.* The score of name `k` on instance `i` is the weighted mean of `q(k | point)` over the instance's points, `S[i, k]` (aggregate `agg` = "p"; each point weighted by `min(views, 8) / 8`; no border down-weighting, `d0` 0.0; no bimodal split `f_bi`; no non-food threshold `tau_bg`). The assignment is a Hungarian matching of the name slots (a name with count `c` has `c` slots) to the instances, with a large bonus on every required slot so that all slots are filled when enough instances exist; every remaining instance joins the name with the best score (a same-name fragment); when there are fewer instances than slots, an instance takes its best free slot. A1 is therefore a permutation of the name multiset when instances and slots are equal in number: it fixes placement, not naming (`docs/FROZEN_CONFIG.md` section 3).

**Constants.**

| constant | value | where | discussed in |
|---|---|---|---|
| SAM 3 checkpoint, mode | `facebook/sam3`, image mode | `docs/FROZEN_CONFIG.md` section 2 (row 3a and its hash), `pipeline/eval/frozen_config.py` | `docs/FROZEN_CONFIG.md` section 5 |
| image side, score floor, detections per prompt | 1008, 0.05, 60 | `pipeline/eval/frozen_config.py`, `SAM_IMAGE_SIDE`, `SAM_MIN_THRESH`, `SAM_CAP` | `docs/SAM_PROMPTING.md` (fixed protocol) |
| generic phrase | "single food item" | `pipeline/eval/frozen_config.py`, `GENERIC_PHRASE` | same |
| thresholds: generic, name, vague one-word name, auxiliary, relaxed fallback | 0.3, 0.2, 0.3, 0.3, 0.1 | `pipeline/foodscan/segment.py`, `FOOD_THRESH`, `NAME_THRESH`, `VAGUE_NAME_THRESH`, `AUX_THRESH`, `RELAX_THRESH` | `docs/SAM_PROMPTING.md` |
| share of an instance's pixels a name prompt must own to name a generic instance | 0.02 | `pipeline/foodscan/segment.py`, `NAME_EVIDENCE` | comment in `pipeline/foodscan/segment.py` |
| per-frame refinement: split IoU, split area, name cover, add threshold, minimum pixels | 0.7, 0.05, 0.5, 0.5, 30 | `pipeline/foodscan/segment.py`, `refine_frame` | docstring there |
| linking: cluster cut, minimum frames, maximum ids, first raw id | 0.8, 2, 252, 1000 | `pipeline/foodscan/segment.py`, `link_instances` arguments `cluster_thresh`, `min_frames`, `max_ids`, and `FIRST_RAW_ID` | `results/lift_sweep/summary.md` |
| lift: depth tolerance, medium-confidence tolerance factor, grazing limit, minimum votes | 0.01 m, 1.5, 75 degrees, 2 | `pipeline/foodscan/labels.py`, `lift_scan` arguments `depth_tol`, `max_grazing_deg`, `min_nvotes`, and `CONF_TOL_SCALE` | `results/lift_sweep/summary.md` |
| P8a | top-k with k = name count | `pipeline/eval/frozen_config.py`, `P8_CFG` | `docs/SAM_PROMPTING.md` addenda 1 to 3 |
| A1 | agg "p", beta 3.0, d0 0.0, no f_bi, no tau_bg | `results/heat/names/frozen.json`, `pipeline/eval/frozen_config.py` (`A1_CFG_DEFAULT`) | `docs/HEATMAP_CONSENSUS.md` part A |
| heat field | depth tolerance 0.01, dist_ref 0.35, floor 0.05, beta 1.0, eps 0.02, c_t 0.3, roi_r 0.18, h_lo -0.01, h_hi 0.15 | `pipeline/eval/frozen_config.py`, `HEAT_CFG` | `docs/HEATMAP_CONSENSUS.md` |
| per-cell time limit | 3600 s (CPU stage), 7200 s (GPU stage) | `pipeline/eval/frozen_config.py`, `SCENE_LIMIT_S` | `docs/CONFIRM_PREREG.md` section 8.4 |

**Tried instead and dropped.** `docs/SAM_PROMPTING.md` (development scenes, then held-out scenes, one run of the frozen recipe) reports each of these as not adopted: a native-resolution crop of the dish (P1, no effect, twice the run time), tiles with merging (P2, harms), exemplar refinement on a crop (P3, adopted by that study but not by frozen configuration 1, see above), negative box exemplars for the generic prompt (P4, drops items), post-hoc suppression (P4b, no effect), rendered views of the fused cloud (P5, own-name accuracy 21.3 points lower), 3D-consistent box prompts (P6, harms 3D mask quality), score floors and mask non-maximum suppression (P7, no resolvable gain). `docs/HEATMAP_CONSENSUS.md` reports that using the heat map to replace the instances or to allocate volume (arms H2 and H3) was worse than using it only to name instances, and that priors added to A1 (arm A2) did not help. A learned 3D refiner of the labels (`pipeline/seg3d`, a point-transformer model) was rejected and a fine-tuned SAM 3 (LoRA) was not adopted (36.1 % against 33.6 % for the stock model on the study's metric; `docs/STATE_OF_WORK.md` sections 3 and 4.1, quoting `RESEARCH_HISTORY.md` and `results/sam3_lora/README.md`).

**Known failure modes.**

* *Name prompts fire on the neighbour.* See the filter P8a. A1 still swaps look-alikes whose prompts both fire weakly: on the development and held-out scenes of its study 7 of the 16 misnamed items were gyoza and chicken-nugget swaps (`docs/HEATMAP_CONSENSUS.md` part A, "Where A1 fails").
* *The components were validated with the true names and counts as inputs.* P8a and A1 were measured with the true name set and counts (A1: 93.7 % and 89.1 % name-to-instance accuracy, conditional on a correct set); frozen configuration 1 chains the naming stage's names and counts into both. A wrong name has no prompt that fires on its food; a count that is too small truncates the detections and one that is too large leaves them (`docs/FROZEN_CONFIG.md` section 3, "ORACLE-INPUT AUDIT").
* *Merged and fragmented instances.* With the generic phrase, one mask can span two touching foods: 0.1 % of the frame-items on the plated development scenes, but 44 % on older procedural scenes (`docs/SAM_PROMPTING.md`, premise check), and 33.2 % of the true items were covered by merged blobs in an earlier benchmark (`docs/STATE_OF_WORK.md` section 4.1). With no merging step a fragment is a separate item.
* *Buried and draped foods.* An item buried under another has a median volume error of about -50 % and a sauce draped over a neighbour about +56 % in the earlier plated benchmark (`results/CARVE_PIPELINE.md` section 6, item 10).
* *No 2D mask score on real food.* The 2D agreement of SAM 3 masks with the true masks is known only on simulated plates (`mean best mask IoU 0.973` on the development scenes, `docs/SAM_PROMPTING.md`); on real food it is not measured (two scans, four items).

Sources: `pipeline/foodscan/segment.py`, `pipeline/foodscan/labels.py`, `pipeline/eval/frozen_config.py`, `pipeline/eval/frozen_a1.py`, `pipeline/eval/heat_field.py`, `pipeline/eval/heat_core.py`, `docs/FROZEN_CONFIG.md`, `docs/SAM_PROMPTING.md`, `docs/HEATMAP_CONSENSUS.md`, `docs/CONFIRM_PREREG.md`, `docs/STATE_OF_WORK.md`, `results/lift_sweep/summary.md`, `results/heat/names/frozen.json`, `results/CARVE_PIPELINE.md`.

### 1.5 Stage 5: volume per item

**Goes in.** For every kept item: its labelled points of the fused cloud, the support surface of stage 3 (the flat plane raised to the dish under the item), and every depth view of the scan (poses of stage 2). **Comes out.** A volume in mL per item (`volume_pipeline_ml`, equal to `volume_ml` when the learned correction is off) and, for the mass step, `mass_volume_ml`.

The shipped stage has two estimators and a gate between them. The item volume of the pipeline as run is not a TSDF volume: the TSDF only supplies the footprint, the cap and the point labels (stage 2).

Sources: `pipeline/foodscan/volume.py`, `pipeline/foodscan/hull_excess.py`, `pipeline/foodscan/hull_excess_model.json`, `pipeline/foodscan/density_table.py`, `pipeline/eval/voldial_r2a.py`, `pipeline/eval/size_policy.py`, `results/CARVE_PIPELINE.md`, `docs/SURFACE_BIAS.md`, `docs/VOL_DIAL.md`, `docs/FULL_PLATES.md`, `docs/FULL_PLATES_CHAIN.md`, `docs/FULL_PLATES_THIN.md`, `docs/SIZE_POLICY.md`, `docs/VOLUME_ORACLE_LABELS.md`.

Notation: `n` views, each with depth intrinsics `K_c`, pose `T_c` and masked depth map `D_c` in metres (a value of 0 or NaN means no return); `Pi_i` the item's support plane; `v` the voxel pitch; `Phi` the standard normal distribution function.

#### (a) Space carving [CV], with the shell model and the hidden-volume term

*Candidates.* The item's points are projected onto the support plane and rasterised on a grid of `v` = 2 mm cells; the footprint `F` is that occupancy closed by one cell (3 x 3 binary closing) and hole-filled, so that LiDAR dropouts inside the item count and the table next to the item is never a candidate. Every column of `F` is filled with voxel centres at heights `(k + 1/2) v` up to `top(i, j)`, the per-cell maximum height of the item's points above `Pi_i` (holes inside the footprint filled from their neighbours). Candidates therefore lie inside the plane-closed solid: carving can only remove volume.

*Vote rule* (`pipeline/foodscan/volume.py`, `carve_survivors`, `carve_item_volume`). A view `c` "sees past" a voxel `x` if `x` projects into the image of `c`, the depth map has a return there, and the voxel is nearer to the camera than the observed surface by more than the margin `m`. A voxel is removed when `n_min` views see past it; one flying pixel or one noisy view cannot carve.

```
m       = max( 0.001 m , 1.0 * sigma_hat )                    # CARVE_MARGIN_FLOOR, CARVE_MARGIN_K     margin
n_min   = max( 2 , ceil( 0.05 * n ) )                         # CARVE_MIN_VOTES, CARVE_VOTE_FRAC       votes needed
vote_c(x) = 1   if  pi_c(x) is inside the image,  D_c(pi_c(x)) > 0,  and  z_c(x) < D_c(pi_c(x)) - m
x survives   <=>   sum_c vote_c(x) < n_min      (and the nearest food-labelled point of the cloud belongs to this item)
V_raw   = (number of surviving voxels) * v^3
```

*The scan's own noise estimate `sigma_hat`* (`pipeline/foodscan/volume.py`, `depth_noise_sigma`). For every pixel of every view (every third pixel), the depth at which its ray meets the support plane is predicted, `z_p`; pixels with `|D - z_p| < 0.02 m` (argument `band`) are table, and

```
sigma_hat = 1.4826 * median over table pixels of |D - z_p|          (spread about ZERO, not about the median)
```

computed from more than 2000 pixels (`len(r) > 2000`), else undefined (the floor of the margin is then used). Centring on zero is deliberate: a per-view depth offset or pose jitter also makes carving cut the object, so it should inflate `sigma_hat` like random noise does.

*Shell model* (`pipeline/foodscan/volume.py`, `hull_shell_offset`, `carve_shell_model_ml`; no fitted constant). Where the carve cuts the hull, the surviving voxels keep a shell of up to the margin in front of the true surface, and noise erodes part of the inside. For a face of the cut interface with outward normal `n_f`, a camera `i` at distance `d_fi` with focal length `f_i` sees it at cosine `c_fi` (seen if the cosine exceeds `1e-3`). A voxel at signed normal distance `x` from the true surface (positive outside) lies `x / c_fi` in front of the surface along that ray; with a depth reading noise of standard deviation `s_fi` the camera votes to remove it with probability `p_fi(x)`:

```
cc_fi   = clip( c_fi , 0.15 , 1 )                        # `cc = np.clip(cos, 0.15, 1.0)`
s_fi^2  = sigma_hat^2 + ( d_fi / f_i )^2 * ( 1 - cc_fi^2 ) / cc_fi^2 / 12       # `sig = np.sqrt(sigma ** 2 + (dist / f[None, :]) ** 2 * (1 - cc ** 2) / cc ** 2 / 12)`
p_fi(x) = Phi( ( x / c_fi - m ) / s_fi )
P_keep(x) = P( number of removing cameras < n_min )                              (Poisson-binomial, exact by dynamic programming)
t_f     = integral over x of ( P_keep(x) - [x < 0] ) dx                          # n_x: 160 points on [-X, X], X = margin + 6 * max sigma
V_shell = max( V_raw - t_bar * A_cut , 0.5 * V_raw )          # CARVE_SHELL_MIN_FRAC = 0.5
```

`t_bar` is the mean of `t_f` over the faces seen by at least `n_min` cameras (weights from the staircase correction `1 / (|n_x| + |n_y| + |n_z|)`), and `A_cut` is the area of the cut interface (survivor voxels next to a candidate that a camera carved). Faces seen by fewer than `n_min` cameras are not carved at all; they are hidden volume, not shell. The model assumes white, independent noise per view.

*Hidden-volume term `frac`* (`pipeline/foodscan/hull_excess.py`, `excess_ml`; constants in `pipeline/foodscan/hull_excess_model.json`). A survivor that no camera has a free line of sight to (under overhangs, in undercuts near the table, in concavities) is not food; its volume cannot be seen and is subtracted on average. With `A_fp` the plan-view area of the surviving hull in cm^2 and `V_raw` its raw volume in mL:

```
y     = clip( phi * A_fp * 0.1 / V_raw , 0 , 0.3 )        # `footprint_cm2 * 0.1 / V_ml`; phi = 1.1891 (every view used), 1.5585 (other strides); `"cap": 0.3`
x_h   = clip( V_shell * y / (1 + y) , 0 , 0.5 * V_shell )      # `np.clip(x, 0.0, 0.5 * carved_ml)`
V_CV  = V_shell - x_h                                       (= volume_pipeline_ml of a carved item)
```

`phi` is an empirical clearance of about 1.2 mm of unseen underside over the contact footprint, fitted on 62 watertight scanned meshes of the public MetaFood3D set and 35 analytic shapes (`pipeline/foodscan/hull_excess_model.json`); it is not derived. A hull with fewer than 30 voxels is not corrected: `the item gets ok = 0 and no correction` (`results/CARVE_PIPELINE.md` step 9).

#### (b) Plane closing [C2], with its underside constant

The visible surface is closed straight down to the support. The envelope `V_env` is read from the TSDF mesh cropped to the item (faces with at least 2 of 3 vertices labelled with the item; a box of 4 mm padding if fewer than 50 faces): over every upward-facing triangle whose mean height is above 1 mm, the signed projected area times the mean vertex height, downward faces subtracting (`mesh_prism_volume`). Plane closing counts the air under rounded items, so the shipped code subtracts an underside waste (`pipeline/foodscan/volume.py`, `underside_corrected_ml`):

```
h_rim  = median height of the 2 mm cell-mean top surface in the band 2 to 6 mm inside the footprint edge
V_C2   = max( V_env - k * A_fp * h_rim , 0.5 * V_env ),         # UNDERSIDE_K = 0.20, UNDERSIDE_MIN_FRAC = 0.5
```

with `A_fp` the footprint area. `k` = 0.20 was fitted on development categories of the MetaFood3D set only (plane closing over-counted isolated items by 21 to 26 % there). The correction is applied to the plane-closing path only, never to a carved volume. The mass step is fed the raw envelope, not the corrected volume, when plane closing is used.

#### (c) The shipped gate [R0] between them

The gate is decided once per scan (the whole plate), not per item. Carving is used when all three conditions hold (`pipeline/foodscan/volume.py`, `auto_carve`, `carve_plan`):

```
n_views >= 8   and   largest azimuth gap about the food centre <= 210 degrees   and   0.0003 m <= sigma_hat <= 0.012 m    # min_views: int = 8, max_gap_deg: float = 210.0, sigma_range=(0.0003, 0.012)
```

otherwise every item of the plate is plane-closed. It is evaluated first about the mean of all points above the table and then again about the mean of the food points (`regate`, setting `carve_gate_centre` = "food"), because the first centre was 10 cm off the food on a real scan. The upper limit of `sigma_hat` is the "limit of the scan's own noise estimate": a plate whose estimate is above 12 mm is plane-closed (2 of 99 drifted single-object scans hit it, with envelopes of 30 to 40 mL against carved volumes of about 7 mL). The carve path versus the plane path of a plate is recorded in the rows as the "gate path". The origin of the numbers 8, 210 and 0.0003 is not documented; the limit 12 mm is listed among the constants fitted on the MetaFood3D development categories (`results/CARVE_PIPELINE.md` step 3 and section 9).

#### (d) The blend [C1] of plane closing and carving in log volume

The blend is defined by `log_blend` in `pipeline/eval/voldial_r2a.py` and the floor `FLOOR_ML` in `pipeline/eval/size_policy.py`:

```
F(v)   = max( v , 1 mL )
V_C1   = exp( 0.75 * ln F(V_C2) + 0.25 * ln F(V_CV) )          (eval.voldial_r2a.log_blend with w = 0.75; V_CV = the FORCED carve, even where the gate chose plane closing)
```

It is the geometric mean of the two estimators with weights 0.75 and 0.25. The owner chose the family (a blend of plane closing and carving) and the standard capture on 2026-12-05 after the dial-in study of single foods; the weight 0.75 is the pick, among the grid 0.25, 0.5 and 0.75, of the rule of `docs/VOL_DIAL.md` section 0.7 on all development categories, in-sample. The pre-declared guards on the leave-one-category-out predictions and on the four real cells were overridden by that decision; every guard is still computed and printed (`docs/VOL_DIAL.md` amendment A7). **Status in this thesis.** The blend is not part of frozen configuration 1, which uses the shipped gate. Scored on plates with the true masks, it passed the registered rule (`docs/FULL_PLATES.md` section 3); scored with the chain's own masks it did not (condition 1, the family-clustered interval of its score difference to the shipped gate has an upper end above 0), and plane closing alone failed conditions 3 and 5 (`docs/FULL_PLATES_CHAIN.md` section 3.1). The limit that every report of the blend must state: on the four real item-scan cells (two scans, kiwi and sweet potato) the blend reads worse than the shipped gate by more than 2 points on two cells, so the only weighed real foods do not support the blend over the shipped gate (`docs/FULL_PLATES.md` section 0.6). These plate and real-cell numbers are development evidence.

**Constants.**

| constant | value | where | discussed in |
|---|---|---|---|
| voxel pitch of the carve | 0.002 m | `pipeline/foodscan/volume.py`, `carve_item_volume` (argument `vox`) | `results/CARVE_PIPELINE.md` step 4 |
| margin factor, margin floor | 1.0, 0.001 m | `pipeline/foodscan/volume.py`, `CARVE_MARGIN_K`, `CARVE_MARGIN_FLOOR` | `results/metafood3d/e2e/runs/geom_adaptive/adaptive.md` |
| vote fraction, minimum votes | 0.05, 2 | `pipeline/foodscan/volume.py`, `CARVE_VOTE_FRAC`, `CARVE_MIN_VOTES` | same |
| noise estimate: pixel stride, table band, factor, minimum pixels | 3, 0.02 m, 1.4826, 2000 | `pipeline/foodscan/volume.py`, `depth_noise_sigma` (`1.4826 * np.median(np.abs(r))`, `len(r) > 2000`) | `results/CARVE_PIPELINE.md` step 2 |
| gate: minimum views, largest azimuth gap, noise range | 8, 210 degrees, 0.0003 to 0.012 m | `pipeline/foodscan/volume.py`, `auto_carve` | `docs/SIZE_POLICY.md` section 0.1 |
| shell model: grid points in x, tail in units of s, cosine clip, pixel-spread divisor, volume floor fraction | 160, 6, 0.15, 12, 0.5 | `pipeline/foodscan/volume.py`, `hull_shell_offset`, `carve_shell_model_ml`, `CARVE_SHELL_MIN_FRAC` | `results/CARVE_PIPELINE.md` step 8 |
| largest number of sampled interface faces | 600 | `pipeline/foodscan/volume.py`, `carve_interface` | same |
| hidden volume: clearance for every view, for other strides, cap on y, cap on the share removed, fewest voxels | 1.1891, 1.5585, 0.3, 0.5, 30 | `pipeline/foodscan/hull_excess_model.json` (`phi`, `cap`), `pipeline/foodscan/hull_excess.py` (`excess_ml`, `hull_features`) | `results/CARVE_PIPELINE.md` step 9 |
| underside correction: k, rim band, volume floor fraction | 0.20, 2 to 6 mm, 0.5 | `pipeline/foodscan/volume.py`, `UNDERSIDE_K`, `UNDERSIDE_RIM_MM`, `UNDERSIDE_MIN_FRAC` | `results/metafood3d/e2e/runs/underside_v1/README.md` |
| blend weights, floor | 0.75 and 0.25, 1 mL | `pipeline/eval/voldial_r2a.py` (`log_blend`), `pipeline/eval/size_policy.py` (`FLOOR_ML`) | `docs/VOL_DIAL.md` amendment A7 |
| mass factor for whole items (carved volume times this, divided out again in the mass rule) | 1.28 | `pipeline/foodscan/density_table.py`, `ENVELOPE_RATIO["single"]` | `pipeline/foodscan/volume.py`, `carved_mass_volume` |
| older constant shell, switch margin | 0.7 mm, 4.5 mm (replaced by the shell model; used only by the legacy option) | `pipeline/foodscan/volume.py`, `CARVE_SHELL_MM`, `CARVE_SHELL_MAX_MARGIN_MM` | `results/metafood3d/e2e/runs/carve_residual_v1/README.md` |

**Tried instead and dropped.**

* The constant shell of 0.7 mm with a hard switch at a margin of 4.5 mm (the older default): it removed hidden volume that is really the hull's over-count and over-corrected small items; across a margin of 4.48 to 4.52 mm the corrected volume jumped by 12.7 % (median) on 105 drifted scans. Replaced by the derived shell model (`results/CARVE_PIPELINE.md` steps 8 and 10).
* Other hidden-volume estimators: a geometric one (`geom`, zero parameters; measured no-op because the carve's own faces are exposed by construction) and a ridge regression on hull features (`reg`; harmful on synthetic shapes and not better than `frac`) (`results/CARVE_PIPELINE.md` step 9).
* A 1 mm voxel grid instead of 2 mm: `a 1 mm grid was 1.1 pp worse on synth`, so resolution is not the limit (`results/CARVE_PIPELINE.md` step 4). Capping the margin when the noise estimate is inflated by pose drift: made the bias worse (section 6, item 4 there).
* Opt-in switches that exist and are off in the shipped stack: a depth-halo fix, carving from silhouettes (`mask_carve`, fragile when masks are shrunk), mask evidence for the support, amodal fill, and a nearest-item partition of the hidden space (`results/CARVE_PIPELINE.md` step 12 and section 6).
* The learned volume correction (a stored model that rescales the volume): off in every arm; neutral on average on the plated scenes, and harmful once the sensor terms are fixed (+7.5 points); it was trained on older, non-MetaFood3D renders (`docs/VOLUME_ORACLE_LABELS.md` section 0, item 4).
* Size-dependent rules between the two estimators (policies P1 to P6, among them plane closing for small items and log-space blends as a function of size): the pre-declared selection procedure examined each and every one broke a guard; the shipped gate stays (`docs/SIZE_POLICY.md` section 3.1).
* A subtractive thickness layer fitted on plates (candidates L1 to L5): none passed the selection rule (`docs/FULL_PLATES.md` section 10).
* The silhouette-vote carving (`docs/VOL_DIAL.md` section 3) was scored as secondary arms of the single-food test and not adopted as the primary.
* A dial-in of the carve constants (margin factor, vote fraction, hidden-volume and shell scales) and of blends and size rules on 46 development scenes (`docs/VOL_DIAL_R2A.md`): the document "chooses nothing"; the stock constants stay, and the blend was the owner's choice (section (d) above).
* A learned, probabilistic per-item volume model (`docs/VOLUME_MODEL.md`): nothing new beat the frozen learned correction (every paired interval contains 0), though its 80 % intervals cover about 80.6 to 80.8 % of the truths. The frozen correction itself was then found to hurt with SAM masks on the plated development scenes (14.8 to 17.9 median error) and is off in frozen configuration 1 (`docs/CORRECTION_REFIT.md` section B.8; `docs/FROZEN_CONFIG.md` section 2, row 4).

**Known failure modes.**

* *Volume no camera can carve.* A voxel is removed only if views see past it, so undercuts, hollow undersides and concavities stay filled. The ideal visual hull (exact plane, noise-free depth, 26 views at 30 to 50 degrees elevation) is already +5.72 % over truth on the scanned-object benchmark and +5.98 % on the second one; the floor is limited by elevation, not by the number of views (`results/CARVE_PIPELINE.md` section 5). Low-elevation views (the low-ring capture) address it.
* *Flat-bottomed items are over-corrected by `frac`* (it assumes about 1.2 mm of clearance): -7.7 % for analytic shapes under 60 mL (`results/CARVE_PIPELINE.md` section 6, item 2).
* *Thin and small items.* On the first sealed set 53 % of the items are under 20 mL; the carve over-estimates them by about 32 % below 10 mL, and five thin families (27 % of the items) hold 60 % of the over-estimate; the error in mL grows like volume^0.5, the signature of a fixed surface layer (`docs/SIZE_POLICY.md` section 0.1, quoting an exploratory note). A thin curved sheet such as a tortilla chip is over-estimated by about 170 % because the space under it cannot be told from food (`docs/FULL_PLATES_THIN.md` section 0.1).
* *Noise.* The shell model assumes white noise; real LiDAR noise is correlated (autocorrelation 0.97 against 0.05 in the simulator). Pose drift inflates `sigma_hat` and the margin (single-object scans: 5.7 mm median estimate against 2.8 mm true noise). An estimate above the gate limit sends a scan to plane closing, which over-counts (`results/CARVE_PIPELINE.md` section 6, items 3 to 5).
* *Support.* A support plane at the table instead of the dish adds a slab under the item (stage 3).
* *Dependence on masks.* Candidate columns, the cap and the ownership test come from the item's labelled points; shrinking real masks by 3 pixels costs a silhouette variant about 3 points; buried and draped items fail (`results/CARVE_PIPELINE.md` section 6, items 9 and 10).
* *The two estimators disagree on which one is biased.* In the simulator the forced carve is high (signed median +12.9 % and +10.7 % for the two sensor models at the standard capture) and plane closing is unbiased; on the two real scans plane closing is the closer one on one scan and the carve on the other (`docs/VOL_DIAL.md` amendment A7, item 3). Two scans of two foods with a density-derived truth cannot settle it.

### 1.6 Stage 6: naming

**Goes in.** The instances of pass A (stage 4), the frames, the exported poses and the LiDAR depth. **Comes out.** One food name per instance; from these the name set with counts that steers pass B, the filter P8a and the assignment A1 (stage 4), and, after A1, the final name of every item.

**The frozen naming chain** [A5; internal label `C2.R.k5.K10.T0`] (`pipeline/eval/frozen_gpu.py`, `stage_a5_embed` and `stage_a5_vlm`; `docs/NAME_3D.md` amendment A5 and section D8). For every instance:

1. *Five views chosen with the 3D geometry* (`pipeline/eval/name3d_geom.py`, `pick_views`; `pipeline/eval/name3d_prep.py`). The score of a view is the visible mask area in pixels of the full-resolution image, times the unoccluded fraction, times 0.5 if the mask touches the frame border. The unoccluded fraction is the share of the instance's 3D points (1500 sampled, all views pooled) that the camera sees inside the image and not behind other geometry (z-buffer test against that view's LiDAR depth, tolerance `tol: float = 0.012`). Views are picked greedily, best score first, each at least 40 degrees of azimuth (around the instance, in the table plane) away from every view already chosen; the separation is relaxed to 20 and then 0 degrees when fewer than five qualify.
2. *Crops* (`pipeline/eval/cropname_crops.py`). A square crop around the instance's mask with a margin of 25 %, with everything outside the dilated mask blurred (Gaussian, radius 14: `GaussianBlur(14)`) and darkened to 35 % of its brightness (`int(v * 0.35)`) (the rendering called `dim`), resized to 896 pixels.
3. *Retrieval of a shortlist.* The image-text embedding model SigLIP 2 So400m embeds the five crops; the embeddings are L2-normalised, averaged over the views and normalised again; the cosine to the text embedding of each name of the vocabulary V1 (template "a photo of {}, a type of food.") ranks the 2404 names; the top 10 are the shortlist. V1 is the list of food names of the density table, their synonyms and the first segment of each FNDDS description (`docs/CROP_NAMING.md`).
4. *Closed choice.* The vision-language model MiniCPM-V 4.6 (served through vLLM, temperature 0, answer constrained by a JSON schema to the 10 shortlist names) sees the five crops and chooses one name. No size text is given.

The pooled retrieval of step 3, in symbols (`pipeline/eval/frozen_gpu.py`, `stage_a5_embed`; 2404 names in V1, 10 in the shortlist):

```
q_v   = SigLIP2_image(crop_v) / ||SigLIP2_image(crop_v)||                                v = 1..5
u     = mean_v q_v / ||mean_v q_v||
score(name) = cos( u , SigLIP2_text("a photo of " + name + ", a type of food.") )          name in V1
shortlist = the 10 names of largest score ;   name(instance) = MiniCPM-V choice among the shortlist (constrained decoding)
```

The configuration was picked among 363 (model, arm) configurations on the development scenes, so its development gain over the shipped namer (+13.1 points of the lenient accuracy) is a winner's-curse estimate; on the 29 test scenes of its study it was +5.0 [-1.0, +12.2] points (condition with true instance masks, interval including 0) and its exact-match accuracy was lower by 5.0 points (`docs/NAME_3D.md` section D8 and the results of the test). The pre-registration of the sealed run therefore tests it again on unseen scenes (hypothesis H4, `docs/CONFIRM_PREREG.md` section 4.1).

**The comparison namer** (arms BASE and CAP, and the arm NAM8). The namer that the shipped pipeline runs: Qwen3-VL-8B-Instruct, `foodscan.naming.name_scan` on 3 crops around the 3D food footprint, with a vote, lists the foods of the plate (`pipeline/foodscan/naming.py`; `pipeline/eval/frozen_config.py`, `B0_8B`). It returns a set without multiplicities; its names are the SAM 3 prompts of the shipped chain.

**What a name does downstream.** The name decides the SAM prompt (pass B), the filter and the assignment slots, the kind and density of the item, and the calories per gram. It does not touch the carved volume (`docs/FROZEN_CONFIG.md` section 1.2).

**A measuring tool, not a pipeline stage: the name judge** (`pipeline/eval/name_judge.py`, `docs/NAME_JUDGE.md`). The registered naming metric has two levels, exact (same string after normalisation) and price (the same nutrition-table row, or calories per gram and density both within 15 % of the true name's). The owner found these too hard on synonyms ("gyoza" called "potsticker"). The judge asks a small language model, for each ordered pair (true name, predicted name) given as names only, whether the predicted name is the same food (labels same, narrower, broader, group, different, each with a confidence). Two derived levels are reported: `judge_same` (exact, or the judge says same) and `judge_ok` (exact, or same, narrower or broader). The first judge (J1, `gpt-6-luna`, reasoning effort low) passed 42 of 42 control pairs and judged 1911 unique pairs for 0.028 USD; the second (J2, `gpt-6.2-sol`) is the sensitivity check; they agree on 96.7 % of the pairs. Every number computed with the judge on the sealed rows is labelled exploratory, post hoc, not pre-registered; the registered levels stand. The judge reads names, not pictures, and `judge_ok` is an upper reading of "the system knew what it was", not a calorie-ready name (`docs/NAME_JUDGE.md` section 1.11).

**Constants.**

| constant | value | where | discussed in |
|---|---|---|---|
| views per instance, crop side, shortlist size, size text, temperature | 5, 896 px, 10, off, 0.0 | `pipeline/eval/frozen_config.py`, `A5` | `docs/NAME_3D.md` section D8 |
| vision-language model, embedding model | `openbmb/MiniCPM-V-4_6`, SigLIP 2 So400m | `pipeline/eval/frozen_config.py`, `A5` | `docs/FROZEN_CONFIG.md` section 5 |
| text template, vocabulary size | "a photo of {}, a type of food.", 2404 names | `pipeline/eval/frozen_config.py`, `A5`; `docs/FROZEN_CONFIG.md` section 2 (row 5) | `docs/CROP_NAMING.md` |
| view separations, depth tolerance of the unoccluded test, points sampled | 40, 20 and 0 degrees; 0.012 m; 1500 | `pipeline/eval/name3d_geom.py` (`seps=(40.0, 20.0, 0.0)`, `tol: float = 0.012`), `pipeline/eval/name3d_prep.py` (`[:1500]`) | `docs/NAME_3D.md` section 2 |
| crop margin, blur radius, darkening factor | 0.25, 14, 0.35 | `pipeline/eval/cropname_crops.py` (`square_box(box, w, h, 0.25)`, `GaussianBlur(14)`, `int(v * 0.35)`) | `docs/CROP_NAMING.md` |
| comparison namer | Qwen3-VL-8B-Instruct, 3 crops, vote | `pipeline/eval/frozen_config.py`, `B0_8B` | `docs/FROZEN_CONFIG.md` section 1.1 |
| price level: tolerance on calories per gram and on density | 15 % | `docs/CONFIRM_PREREG.md` section 3.3 (M9) | `pipeline/eval/cropname_core.py` |

**Tried instead and dropped.**

* *Naming each instance from crops with the shipped model* (`docs/CROP_NAMING.md`): per-instance multi-view crops raised exact accuracy from 10.9 % to 35.6 % and lenient accuracy from 24.8 % to 47.5 % on the test scenes of that study, with a closed list of the 30 nearest table labels; the calorie gain was small and not significant, so it was a naming improvement, not a demonstrated calorie improvement. It is the baseline B0 of the 3D naming study. A plate-level consistency pass, a food-tuned model (Food-R1), the model `Qwen3-VL-32B-FP8` and the "mark" crop rendering were not recommended.
* *Using the 3D scene for naming* (`docs/NAME_3D.md`, summary): a point-cloud model alone does not name foods (price accuracy 0.8 to 5.7 % against 56.6 % for B0, PointLLM 16 % with 0 % exact); a vision-language model given the whole plate with numbered markers is worse than naming each item from its own crops (-10.7 [-20.9, -1.6]); size and shape text and per-view voting gave no resolvable gain on the 8-billion-parameter model; sequential Bayesian fusion of views is calibrated and allows stopping after about 2.3 views without loss, but its gain does not hold on scenes not used for fitting. What did help is the pooled-embedding shortlist (the chain above): it raises the recall of the true name in the shortlist from 56.6 % (exact, top 30 of the text-based list) to 91.8 % (top 30 of the pooled image list).
* *Replacing the chooser or the format* (`docs/NAMER2.md` sections 0 and 2, development evidence on 167 plates with a calorie truth): eight arms were declared and scored against the shipped naming (N0): an open chooser (Qwen3-VL-32B-FP8) over the same ten names plus "none of these" (N1), a paid chooser (`gpt-6.1-terra`, N2), paid free naming (N3), the union of the shortlist and the free names with a paid chooser (N4) or an open chooser (N5), an open chooser over the top 30 (X1) and open free naming alone (X2). By the declared rule none qualified: N1 had the lowest median per-plate calorie error (19.1 % against 26.6 % for N0, difference -7.6 [-13.7, -2.3] points) but broke the guard on the 21 older plates (+5.8 points) and its names were worse than N0's at every name metric, so its gain is not a gain in right names. **Decision: the shipped naming stays** (`results/namer2/selection.json`, quoted in `docs/NAMER2.md` section 2.1).

**Known failure modes.** Names that no arm gets are the texture-limited ones on renders (gyoza, falafel, crab cake, quickbread, melons, tomato); foods whose true name is a synonym that the table prices differently (gyoza against dumpling) count as wrong at the exact and price levels. The vocabulary V1 already contains 27 of the 28 true names of the study's foods, so closed lists are measured under favourable overlap; foods absent from V1 cannot be named exactly. The models are not deterministic: re-running the 8-billion-parameter namer changes about 3 % of the names (4 of 129). A name set with a wrong name has no SAM prompt that fires on its food, and a count that is wrong truncates the P8a filter (stage 4). Everything is measured on renders; whether real photographs name better is untested apart from 4 real item cells and 34 items of a small real-food bundle (`docs/NAME_3D.md`).

Sources: `pipeline/eval/frozen_config.py`, `pipeline/eval/frozen_gpu.py`, `pipeline/eval/name3d_geom.py`, `pipeline/eval/name3d_prep.py`, `pipeline/eval/cropname_crops.py`, `pipeline/foodscan/naming.py`, `docs/NAME_3D.md`, `docs/CROP_NAMING.md`, `docs/NAME_JUDGE.md`, `docs/NAMER2.md`, `docs/FROZEN_CONFIG.md`, `docs/CONFIRM_PREREG.md`, `results/namer2/selection.json`.

### 1.7 Stage 7: density and calories

**Goes in.** For each item: its final name (stage 4, assignment A1), its volume (stage 5), and its footprint and height. **Comes out.** Mass in grams, energy in kilocalories (and protein, carbohydrate and fat), with the provenance of each number.

**Algorithm** (`pipeline/foodscan/density_table.py`, `estimate_mass`; `pipeline/foodscan/nutrition.py`; `pipeline/foodscan/kcal_fallback.py`; `pipeline/foodscan/main.py`, `_price`).

1. *Kind from the name* (`infer_kind`). The name sets the kind of the item: pile, pieces, leaf, puree, liquid, solid, or a whole single item (kiwi, apple, banana, potato, egg), decided by the head word and by words such as chopped, diced, mashed; sauces and toppings are recognised by their head word.
2. *Density by name* (`DensityTable`, `data/density/bulk_density.csv`). The table holds the bulk density of foods and food kinds: most rows come from USDA FoodData Central household measures (the weight of a cup divided by its volume, recorded in the column `basis`), the others are author estimates flagged in the column `is_estimate`. The file has grown: `hand table 175 rows` (`docs/DENSITY_AGENT.md`) against `bulk_density.csv` (163 rows) in the first description (`docs/density.md`, 2026-10-16). The name is matched by normalisation, then synonyms, then head-noun containment (the last word must agree: "almond milk" is milk, not almonds), then a string similarity of at least 0.88 (`ratio * 0.8 if ratio >= 0.88`), with confidence 1.0, 0.9, 0.5 to 0.8, then the kind median (`return None, "kind", 0.35`) or the global median (`return None, "global", 0.2`). The pipeline runs the matching at level L1b (`pipeline/foodscan/matching.py`: common-food synonyms, filtered substitute and dish entries, function words never the head noun).
3. *From volume to mass* (`estimate_mass`). The rule depends on the kind (`RULE_BY_KIND`): for piles, pieces, solids, purees, liquids and leaves, `mass = V * rho_bulk * scale`, with `scale` 0.87 for kind "solid" only (`BULK_KIND_SCALE`); for a whole single item the mass is `V / 1.28 * rho_material` (the solid rule with the material density), where 1.28 (`ENVELOPE_RATIO`) is the median ratio of the plane-closed envelope to the solid body; a thin topping below 4 mm height gets `mass = footprint * 1.5 mm * rho_material`. The volume passed in is `mass_volume_ml`: for a carved item of kind "single" the carved volume times 1.28 (so that the mass rule divides it out again and the mass is carved volume times material density), for every other kind the carved volume; a plane-closed item keeps its envelope.
4. *Energy per 100 g by name* (`nutrition.local_per100g`, level L1b): first a small local table (`nutrition_local.csv` has 21 rows), then the USDA FNDDS table (`the bundled FNDDS table (5624 rows)`). Energy is `kcal = per100g * mass / 100`. The online FoodData Central lookup is disabled in every arm of the sealed run, because the compute nodes have no internet (`docs/FROZEN_CONFIG.md` section 4.2, item 7).
5. *Fallback for names the table cannot price* (`kcal_fallback.py`, `docs/KCAL_FALLBACK.md`). The language model Qwen3-VL-8B (through the naming stage's endpoint) lists the food's ingredients as served with mass fractions (prompt version v2, at most 8 ingredients); each ingredient is matched in the same table by the same matcher (head-noun check, one repair round for unmatched ingredients) and the energy per 100 g is the mass-weighted mean. The answer is rejected if the fractions sum outside 0.8 to 1.2, if less than 80 % of the mass matches a row, or if the result is outside 5 to 900 kcal per 100 g; a rejected or unavailable answer gives the flagged generic median (the median FNDDS value over the foods of the density table, about 143 kcal per 100 g). Mass and density are not changed by the fallback. In the sealed run the fallback is a separate stage with one cache for all arms, so that the same unknown name gets the same value in every arm.

The mass and energy rules (`pipeline/foodscan/density_table.py`, `estimate_mass`, `RULE_BY_KIND`, `ENVELOPE_RATIO`):

```
mass   = V_mass * rho_bulk * 0.87            (kind solid)         # BULK_KIND_SCALE = {"solid": 0.87}
mass   = V_mass * rho_bulk                   (pile, pieces, puree, liquid, leaf)
mass   = V_mass / 1.28 * rho_material        (kind single)        # ENVELOPE_RATIO single 1.28
mass   = A_fp * 1.5 mm * rho_material        (topping lower than 4 mm)   # THIN_THICKNESS_MM topping 1.5
kcal   = k100(name) * mass / 100 ,   k100 from the FNDDS table, else the ingredient breakdown, else the generic median
```

**Constants.**

| constant | value | where | discussed in |
|---|---|---|---|
| envelope ratio by kind: pieces, pile, single, solid, puree, liquid, topping, leaf | 1.08, 1.18, 1.28, 1.08, 1.0, 1.0, 3.5, 15.0 | `pipeline/foodscan/density_table.py`, `ENVELOPE_RATIO` | `results/rq1/envelope.md` |
| thin-layer rule: height below, thickness of topping and of leaf | 4.0 mm, 1.5 mm and 2.0 mm | `pipeline/foodscan/density_table.py`, `THIN_HEIGHT_MM`, `THIN_THICKNESS_MM` | same |
| bulk-density scale by kind | 0.87 for solid | `pipeline/foodscan/density_table.py`, `BULK_KIND_SCALE` | `results/error_budget/MASS_BUDGET.md` |
| match confidences and fuzzy threshold | 1.0, 0.9, 0.5 to 0.8, 0.35, 0.2; 0.88 | `pipeline/foodscan/density_table.py`, `DensityTable._match` (`ratio * 0.8 if ratio >= 0.88`, `return None, "kind", 0.35`) | `docs/density.md` |
| density table: rows now, rows in the first description | 175, 163 | `data/density/bulk_density.csv` (`hand table 175 rows` in `docs/DENSITY_AGENT.md`) | `bulk_density.csv` (163 rows) in `docs/density.md` |
| fallback: prompt version, timeout, tokens, ingredients, fraction sum range, matched share, energy range | v2, 20 s, 400, 8, 0.8 to 1.2, 0.8, 5 to 900 kcal per 100 g | `pipeline/foodscan/kcal_fallback.py` (`PROMPT_VERSION`, `TIMEOUT_S`, `MAX_TOKENS`, `MAX_INGREDIENTS`, `SUM_RANGE`, `MIN_MATCHED`, `KCAL_RANGE`) | `docs/KCAL_FALLBACK.md` |
| FNDDS rows, local rows | 5624, 21 | `docs/KCAL_FALLBACK.md` (`the bundled FNDDS table (5624 rows)`, `nutrition_local.csv` has 21 rows) | `pipeline/foodscan/nutrition.py` |

**Tried instead and dropped.** (i) Direct energy density per millilitre, a unit-portion rule, a portion-prior fusion, per-name aggregation and a language-model construction of composite foods were compared with the adopted chain (mass = volume times density, energy = mass times energy per gram) on single scanned foods: no alternative beat it (test median energy error 27.1 % for the chain, 27.5 for direct energy density, 29.3 for the unit rule); the one direction with a hint, the median of two paths, was not significant (`docs/KCAL_PATHS.md`, answer in six lines). (ii) A language-model agent with search tools over all density tables, images and measured geometry, which was to estimate density and nutrition better than the table lookup, was pre-registered (`docs/DENSITY_AGENT.md`); no result is committed (section 1.10). (iii) Giving a language model the top 3 candidates per name gave better names but no end-to-end gain (`docs/DENSITY_AGENT.md`, "What is different from the earlier GPT study").

**Known failure modes.** The cup-weight densities are measuring-cup packing, not plate packing: about +-25 % for piles, +-40 % for leaves and +-20 % for pieces; the table assumes cooked, as served, and a name rarely says raw or cooked (`docs/density.md`, limits). A wrong name changes the density and the energy per gram together. The truth of the calorie benchmarks is the dataset's own sheet whose energy per 100 g equals the FNDDS row that the table is built from, so with a correct name the energy-per-gram stage is optimistic (circular), and 29 of 223 true names have no table row (`docs/FROZEN_CONFIG.md` section 3). The fallback halves the error of the generic median where it is accepted (median absolute error of kcal per 100 g 0.27 to 0.30 against 0.55 to 0.61 on a leave-one-name-out proxy) but can match an ingredient to a wrong row that shares only the head word, and it is not a measurement of real unknown foods (`docs/KCAL_FALLBACK.md`). On the older plated baseline the per-scan energy error fell from 39.4 % to 28.6 % with true names, 13.9 % with true masks, 10.7 % with true volume, 4.1 % with true density and 0.0 % with true energy per gram, so names and the allocation of volume between foods come first and density second (`docs/KCAL_E2E_BASELINE.md`).

Sources: `pipeline/foodscan/density_table.py`, `pipeline/foodscan/nutrition.py`, `pipeline/foodscan/kcal_fallback.py`, `pipeline/foodscan/main.py`, `pipeline/foodscan/matching.py`, `docs/density.md`, `docs/KCAL_FALLBACK.md`, `docs/KCAL_PATHS.md`, `docs/KCAL_E2E_BASELINE.md`, `docs/DENSITY_AGENT.md`, `docs/FROZEN_CONFIG.md`.

### 1.8 The data flow and the stage table

**Description of the data-flow figure** (boxes and arrows, so that the figure can be drawn from it). Title: "Frozen configuration 1: from a scan to names, volumes and calories". Layout: left to right, five horizontal lanes from top to bottom: *Capture and geometry*, *Segmentation*, *Naming*, *Volume*, *Pricing*. Solid arrows carry data; dashed arrows carry a decision that crosses lanes.

Boxes (identifier: text; lane):

* B1: "Scan directory: 32 frames of RGB, depth 256 x 192 (`lidar_size: tuple[int, int] = (256, 192)`), confidence, ARKit poses and intrinsics" (Capture and geometry).
* B2: "Pose refinement, self-checked (accepted or refused)" (Capture and geometry).
* B3: "View policy and TSDF fusion (`voxel: float = 0.0015`): fused cloud and mesh" (Capture and geometry).
* B4: "Table plane (RANSAC and gravity gate) and flat dish surface under each item" (Capture and geometry).
* B5: "SAM 3, pass A: generic phrase and auxiliary prompts, no names: detections with scores" (Segmentation).
* B6: "Link masks across views and lift to 3D: instances" (Segmentation).
* B10: "SAM 3, pass B: the name prompts that pass A does not hold" (Segmentation).
* B11: "Filter P8a: the k best detections per frame and name, k = count of the name" (Segmentation).
* B12: "Lift again: items with masks and points" (Segmentation).
* B13: "Assignment A1: heat-map evidence, count-constrained matching: final name of each item" (Segmentation).
* B7: "Five views per instance, dimmed crops of 896 px" (Naming).
* B8: "Naming A5: image-text shortlist of 10, closed choice of a vision-language model: one name per instance" (Naming).
* B9: "Name set with counts" (Naming).
* B14: "Volume per item: the shipped gate chooses space carving (shell model, hidden-volume term) or plane closing (underside correction)" (Volume).
* B15: "Kind from the name, density table, mass" (Pricing).
* B16: "Energy per 100 g: FNDDS table, else ingredient breakdown by a language model, else generic median; energy" (Pricing).
* B17: "Output: name, volume in mL, mass in g, energy in kcal per item; plate totals" (Pricing).

Arrows (from to: what travels):

* B1 to B2: frames, exported poses. B2 to B3: poses (refined, or the exported ones if refused). B3 to B4: fused cloud.
* B1 to B5: RGB frames. B5 to B6: masks with scores. B3 to B6: fused cloud and poses (visibility and lift).
* B6 to B7: instances with their masks. B3 to B7: depth and poses (which views see an instance). B7 to B8: crops. B8 to B9: one name per instance.
* B9 to B10 (dashed): the names become text prompts. B1 to B10: RGB frames. B10 to B11: detections for the names. B9 to B11 (dashed): the counts set `k`.
* B11 to B12: the filtered detections. B3 to B12: fused cloud. B12 to B13: items and their points. B9 to B13: name set and counts. B11 to B13: the filtered dump from which the heat-map evidence is computed.
* B12 to B14: points of each item. B4 to B14: the support of each item. B3 to B14: depth views and poses for the carving.
* B13 to B15 (dashed): final names decide the kind and the density. B14 to B15: volume of each item. B15 to B16: mass. B13 to B16: names for the energy lookup. B16 to B17: energy and totals.
* A failure arrow from B8 to the end of the run: if the naming gives no specific name the scan stops and counts as a crash row of the scorer (`docs/FROZEN_CONFIG.md` section 4.2, item 6).

Cost per cell in the development dry run: 80 to 300 s of CPU for the volume stage and 13 to 25 s per scan for the SAM 3 passes on one GPU (`docs/FROZEN_CONFIG.md` section 6).

**The stage table.** "Frozen since" is the date of the last change of the module before the seal (the table `docs/writeup/tables/methods_module_dates.csv`, produced by `pipeline/tools/writeup_module_dates.py`); none of these files changed between the sealed commit and the commit of this document. Where a choice was frozen by a decision, the date of that decision is added.

Sources: `docs/writeup/tables/methods_module_dates.csv`, `docs/FROZEN_CONFIG.md`, `docs/NAME_3D.md`, `docs/LOW_RING.md`.

| stage | module | key constants | frozen since |
|---|---|---|---|
| 1 capture | `capture-app/Sources/ScanRecorder.swift`, `pipeline/eval/frozen_config.py` | 32 frames = 24 + 8 low frames at 20 degrees; every 4th ARFrame saved | recorder 2026-12-03; capture design (`docs/LOW_RING.md`) decided 2026-12-03 |
| 2 poses and fusion | `pipeline/foodscan/pose_refine.py`, `pipeline/foodscan/fuse.py`, `pipeline/foodscan/run_meal.py` | `min_gain` 0.30, `holdout` 0.25, `voxel` 0.0015 m, `STEP_MAX_DEG` 3.0 | 2026-11-11, 2026-11-10, 2026-11-30 |
| 3 support | `pipeline/foodscan/volume.py`, `pipeline/foodscan/dish_surface.py` | `n_iter` 2000, `dist_thresh` 0.002 m, `max_tilt_deg` 2.0, `DISH_MIN_M` 0.005 | 2026-11-12, 2026-11-30 |
| 4 segmentation | `pipeline/foodscan/segment.py`, `pipeline/foodscan/labels.py`, `pipeline/eval/sp2_filter.py`, `pipeline/eval/frozen_a1.py`, `results/heat/names/frozen.json` | thresholds 0.3 and 0.2, link cut 0.8, P8a top-k, A1 beta 3.0 | 2026-11-30, 2026-11-12, 2026-12-03, 2026-12-03, 2026-12-02 |
| 5 volume | `pipeline/foodscan/volume.py`, `pipeline/foodscan/hull_excess.py`, `pipeline/foodscan/hull_excess_model.json` | `CARVE_MARGIN_FLOOR` 0.001, `CARVE_VOTE_FRAC` 0.05, `max_gap_deg` 210, upper limit of `sigma_range` 0.012, `phi` 1.1891, `UNDERSIDE_K` 0.20 | 2026-11-12, 2026-11-11, 2026-11-11 |
| 6 naming | `pipeline/eval/frozen_gpu.py`, `pipeline/eval/frozen_config.py`, `pipeline/foodscan/naming.py` | 5 views, 896 px, shortlist 10, temperature 0.0 | 2026-12-03, 2026-12-03, 2026-11-26; naming configuration frozen 2026-12-03 (`docs/NAME_3D.md`, commit 61566951) |
| 7 density and energy | `pipeline/foodscan/density_table.py`, `pipeline/foodscan/nutrition.py`, `pipeline/foodscan/kcal_fallback.py` | `ENVELOPE_RATIO` single 1.28, `BULK_KIND_SCALE` 0.87, `PROMPT_VERSION` v2 | 2026-11-30, 2026-12-01, 2026-12-02 |
| whole configuration | `pipeline/eval/frozen_config.py`, `pipeline/eval/frozen_run.py` | arms, time limits 3600 s and 7200 s | 2026-12-03 and 2026-12-04; sealed commit of 2026-12-04 |

### 1.9 Under evaluation: candidate stages that are not part of the pipeline

Two candidates were declared before any number existed and are still being scored. They are **not** part of frozen configuration 1 and they are not described as results.

**The thin-sheet prior [T].** *Declared in `docs/FULL_PLATES_THIN.md` section 0 (2026-12-06).* One family of foods, tortilla chips, carries about half of the summed per-item error of every volume arm on the items of the first sealed set outside the held-out families: a chip is a thin curved sheet, and an estimator that closes the visible surface down to the plate counts the air under it. The prior asks two language models, once per food name and with a fixed prompt, whether the food is a thin sheet with air under it and what its thickness, largest dimension and height are. A name is in class S when both models say so, with numbers that agree. For a base arm `X` (the blend C1 or plane closing C2) and an item with name `n`, footprint `A` (cm^2) and median height `h` (mm), the arm is

```
T(X) = min( V_X , A * t / 10 )     if n is in S, h <= H and A <= L^2 / 100 ;   otherwise T(X) = V_X
```

with `t`, `H`, `L` the geometric means of the two models' typical thickness, piece height and piece length. It never raises a volume; no number is fitted. The prior table was frozen (names, the 542 raw answers of two models for 271 names, prompt hash, table hash) before any volume of the arm was computed (`docs/FULL_PLATES_THIN.md` section 1; `results/fullplates/thin/prior_table.csv`, `results/fullplates/thin/prior_meta.json`). The declared rule (section 0.6 there) requires the arm to help where it acts in each of four cells, not to harm the whole, and to keep wrong names rare, and then scores the held-out families once. PENDING: result from `docs/FULL_PLATES_THIN.md` (the section that scores the arm) and the files under `results/fullplates/thin/`.

**The SAM 3D fit [S3D fit].** *Declared in `docs/S3D_FIT.md` section 0 (2026-12-06).* The owner's question: can a single-image shape completion (SAM 3D) be fitted to the scan, as in the midterm, and the part the scan misses closed with it? The track asks five questions: the accuracy of "the scan where it saw the food, the shape where it did not" if the shape were true and exactly placed (Q1); the accuracy of SAM 3D's shape at its best placement (Q2); the accuracy of a fit from the scan alone (Q3); the deployable arm against plane closing, the blend and the ceilings (Q4); and which quantity of the midterm's extent step is off, at the standard and at the complete-coverage capture (Q5). A placed shape `M` composes with the carve `C` and the observed points `P` as `V_close = v_carve + hidden_ml - X_M` (`X_M` = the volume of the survivors farther than 4 mm from every point of `P` and outside `M`), `V_tight` = the volume of `C` intersected with `M`, and `V_mesh` = the volume of `M` above the plane; the fits are the midterm's extent step (E0), E0 followed by a rigid alignment (E0i), and a similarity fit from the scan alone (R1, with an 8-parameter variant R2). The fits are validated on synthetic scenes of known volume before any development item is fitted. The verdict is declared (CANDIDATE, WORSE or NULL, section 0.8 there); a candidate is a reason to freeze at most two arms and test them on held-out foods, not a result. PENDING: result from `docs/S3D_FIT.md` (sections 2 and later) and the files under `results/s3dfit/stage2/`.

**The second sealed test.** The second sealed set of plates (`a primary list of 200`, `docs/CONFIRM2_CAPTURE.md`; captured, sealed and not scored) will test one pre-registered configuration once; its pre-registration is not written yet. PENDING: result from the pre-registration and result files of the second sealed set (not yet created).

### 1.10 Open questions (not recorded)

* The origin of these constants is not documented in the code or in the documents: the minimum of 8 views, the azimuth limit of 210 degrees and the lower noise limit 0.0003 m of the gate; the pixel stride 3 and the band 0.02 m of the noise estimate; the switch margin 4.5 mm of the older shell; the volume floor 0.5; the cap 0.3 of the hidden-volume term; the band of 3 voxels, the grid of 160 points, the cosine clip 0.15 and the 600 faces of the shell model (`results/CARVE_PIPELINE.md` section 9).
* How much of the real depth-noise estimate (4.4 to 5.5 mm on the two real scans) is plate lift and pose jitter and how much is sensor noise (`results/CARVE_PIPELINE.md` section 9).
* The effect on the comparator arms of forcing the plated stack on (the shipped automatic gate would have run the single-item path on 3 cells) was not measured (`docs/FROZEN_CONFIG.md` section 4.2, item 3).
* A pre-registered language-model agent for density and nutrition (`docs/DENSITY_AGENT.md`): no result file is committed.
* The capture app's Apple-side code (coverage guide, free-scan switch) has never been compiled or run on a phone (`docs/COVERAGE_UI.md`); no real capture with the protocol of section 1.1 exists beyond the two real scans.
* The documents disagree on the size of the density table: `bulk_density.csv` (163 rows) in `docs/density.md`, `hand table 175 rows` in `docs/DENSITY_AGENT.md`; the file `data/density/bulk_density.csv` is the current one.
* The planned corruption-robustness study of SAM 3 (`docs/segmentation_robustness.md`) is a plan, not a result.

## Part 2. How results are produced and protected: the evaluation methodology

### 2.1 The metrics of the frozen scorer (M0 to M10)

The scorer of the first sealed set (`pipeline/eval/frozen_score.py`) implements the definitions of `docs/CONFIRM_PREREG.md` section 3, written and sealed before any score existed. Volumes are in mL and errors in percent. A "cell" is one (arm, scene) pair; a "run" is its record. The definitions in plain words, each with its formula:

**M0, scored items.** The scored ground-truth items of a scene are those with `GT volume_ml > 1 mL and not off_container`. The truth per item is the mesh volume times the serving scale, the mass and the calories of the dataset sheet, and the name of the ground-truth file. The set is a property of the scene and must be identical in the files of the two captures; a mismatch is an error found before sealing.

**M1, matching predicted items to true items.** The matching never uses a predicted name. First, every lifted point is registered to the ground-truth frame by a rigid trimmed ICP (`30 iterations, trim 0.8, at most 8000 points, np.random.default_rng(0)`); a lifted point takes the ground-truth instance of the nearest ground-truth food surface point within 5 mm (`MATCH_MM`); a true item is owned by the pipeline label with the highest IoU between the two point sets, with at least 20 shared points (`MIN_OWN_PTS`). Second, a kept item that owns several scored true items is assigned to the one with the best overlap IoU (tie: the larger true volume), and when several kept items are assigned to the same true item (fragments) the row is the one with the largest overlap and the others are absorbed fragments. If a scene has no overlap file the scorer stops.

**M2, rows, missed and extra items.** A scored true item with a row is *found*; one without a row is *missed* (merged into another item, dropped, never lifted, or the whole run failed). A kept item that is neither a row nor an absorbed fragment is an *extra*. A missed item counts in every per-item denominator with an error of 100, an estimate of 0 (signed error -100), a wrong name and no calories. An extra is not a per-item row, but it is counted in the extras per scene, in the extra volume share, and in the per-scan totals of volume and calories; absorbed fragments stay in the scan totals.

**M3, the strict row convention.** One row per scored true item, missed = 100: the same matcher then serves volume, name and calories, so the three metrics are computed on the same item pairs.

**M4, the volume estimate.** `V_hat` is `volume_pipeline_ml` of the row item when present, else `volume_ml`; with the learned correction off, both coincide.

**M5, strict absolute percentage error, and M6, signed error.** The formulas (`docs/CONFIRM_PREREG.md` section 3.2):

```
APE_g = 100 * | V_hat_g / V_g - 1 |            missed item: V_hat = 0, APE = 100
e_g   = 100 * ( V_hat_g / V_g - 1 )            headline signed error = the median of e_g over FOUND items only
```

The unit of analysis is the scored true item and the cluster is the scene. The headline accuracy of the thesis is the median of `APE_g` over all scored items. The secondary signed median counts missed items as -100.

**M7, per-scan volume error.** The formula (`docs/CONFIRM_PREREG.md` section 3.2):

```
APE_scan = 100 * | sum of V_hat over every kept item (rows, absorbed fragments, extras) / sum of V_g over scored true items - 1 |     failed run: total 0, APE 100
```

**M8, convex and concave items.** The convexity of a true item is its volume divided by the volume of the convex hull of its surface samples. The cut is **0.8411**, the median convexity of the 66 development plate items, fixed before scoring and not recomputed on the sealed set; convex means at least the cut.

**M9, right name on the right item.** For a scored true item with a row, the name is the final name of the row item (the one that feeds density and calories). Two levels: *exact* (the same string after lower-casing, `_` and `-` to a space, dropping punctuation and a trailing plural s except ss) and *price* (exact, or the same FNDDS or table row, or `kcal per gram within 15 % AND density within 15 % of the true name's`). Both are shares of all scored true items, a missed item being wrong; the accuracy among found items is reported next to it to separate recall from naming. Three conventions for naming accuracy existed in the earlier studies; the scorer uses the one of the naming study and the calorie chain (the matcher M1, missed = wrong), because it reads the name that is priced; numbers of the three conventions are not interchangeable.

**M10, per-plate calorie error.** The formula (`docs/CONFIRM_PREREG.md` section 3.4):

```
APE_plate = 100 * | sum of predicted kcal over every kept item (kcal None counts 0) / sum of k_g over scored true items - 1 |     failed run: APE 100
```

Pricing is the pipeline's own; all arms share one fallback cache so that the same name gets the same value in every arm. The population for calorie metrics is the scenes in which every scored true item carries a mass and calories and the scene is not flagged `any_mass_suspect` (suspect weights of the dataset); the same metrics on all scenes with a calorie truth are a sensitivity row.

*Reported for every arm whatever happens* (`docs/CONFIRM_PREREG.md` section 3.6): the median strict error with its interval, the median signed error of found items, the missed share, the extras per scene, the share of items with an error of at most 10 %, the mean error capped at 100, the 90th percentile, the per-scan volume error, both naming levels, the per-plate calorie error and its signed version, the number of crashed scenes and the run time per scene. Every row is published, including crash rows (`rows_items.csv`, `rows_scenes.csv`, `crash_rows.csv`), so that anyone can recompute every number.

Sources: `docs/CONFIRM_PREREG.md`, `pipeline/eval/frozen_score.py`.

### 2.2 Statistics

*Intervals.* The sealed scorer's interval for one arm is a scene-clustered percentile bootstrap of the statistic: `B = 10 000 resamples, np.random.default_rng(0) created afresh for each statistic`, scenes drawn with replacement with all their items, the 2.5 and 97.5 percentiles. A **paired difference of medians** (arm B minus arm A) is the median over the common units of B minus the median of A, both arms resampled jointly by scene: a difference of medians, not a median of differences. Rates and means (naming accuracy, missed share, extras per scene, crash share) use the difference of means with the same bootstrap. A confidence interval "excludes 0" when both bounds are on the same side of 0.

*Family clusters.* The same meshes and food families repeat across scenes, so a scene-clustered interval can be too narrow. Next to every scene-clustered interval of an item-level statistic the scorer reports an interval with the same point estimate, the same B and seed 0, but with the cluster equal to the food family (one cluster holds every scored item of that family in every scene; both arms are resampled jointly). It is a sensitivity: it decides no label, but if the two intervals disagree about the sign of the primary contrast the report says so first (`docs/CONFIRM_PREREG.md` amendment B2). The plate studies after the sealed run use both cluster kinds with fixed seeds, `seed 20261204 for family clusters and 20261205 for scene clusters`, with the same draws for every arm so that differences are paired (`docs/SIZE_POLICY.md` section 0.7); the single-food studies cluster by food category with `numpy default_rng(20261206)` (`docs/VOL_DIAL.md` section 0.4).

*Multiplicity.* One primary hypothesis (H1: the frozen configuration has a lower median per-item volume error than the shipped pipeline on the same scenes) is tested at the 5 % level without adjustment. The four secondary tests (H2, H3a, H4, H5) form one Holm family, with bootstrap p-values (`docs/CONFIRM_PREREG.md` section 3.5):

```
p = min( 1 , 2 * ( 1 + min( #{ d* <= 0 } , #{ d* >= 0 } ) ) / ( B + 1 ) )          d* = the B resampled differences
```

adjusted by Holm over the four; an unadjusted interval is reported next to each adjusted p, and a secondary is called supported only by the adjusted rule. The no-harm check H3b, every contrast marked exploratory and every sensitivity row carry unadjusted intervals and no label. The label of H1 follows from its interval `[L, U]` (negative is better): SUPPORTED if `U < 0`; NOT SUPPORTED if `L > -2.0`, which also covers a significantly worse result; INCONCLUSIVE otherwise (`docs/CONFIRM_PREREG.md` section 7.1).

*The 100-seed read-outs.* For every paired interval that decides something in the later plate studies the declaration also asks at how many of `100 other seeds (20270001 to 20270100)` the interval excludes 0, so that a decision does not rest on one random draw (`docs/FULL_PLATES.md` section 0.4). The example that shows why the family-clustered interval decides: for the blend scored with the chain's own masks, condition 1 has an upper end below 0 at 0 of 100 seeds for family clusters (upper ends between +0.25 and +0.45) and at 100 of 100 seeds for scene clusters (`docs/FULL_PLATES_CHAIN.md` section 3.1). The scene-clustered reading would have passed it.

*Choosing without peeking.* Constants and weights are chosen on development groups by leave-one-group-out: for each held-out category or family the rule is applied to the other groups, its winner is applied to the held-out one, and the pooled held-out predictions are scored. The rule picks, among the configurations within 0.3 points of the best in-sample score, the one that changes the fewest constants (`docs/VOL_DIAL.md` section 0.7).

Sources: `docs/CONFIRM_PREREG.md`, `docs/FULL_PLATES.md`, `docs/FULL_PLATES_CHAIN.md`, `docs/SIZE_POLICY.md`, `docs/VOL_DIAL.md`.

### 2.3 Protection against self-deception

Each measure below is stated with one concrete example from the repository.

**(a) Declarations written before the numbers, and dated amendments.** Every study starts with a section 0 that declares the question, the arms, the metrics, the rule and the expectations before any number exists, and that is never edited afterwards. Example: the study of the volume estimators on full plates opens with a declaration `written before any blend volume of a plate item was computed` and inserted verbatim with its hash (`docs/FULL_PLATES.md` section 0), including `Expectations, written down so that they can fail`; the table of expectations against outcomes in its section 3 shows four held, one failed (the bound at 80 mL and above) and one mixed, so the surprise is measurable. A change after the freeze is a dated amendment, never an edit: the pre-registration of the sealed run has an appendix `dated, append-only; none may change sections 3, 4 or 7` with 22 amendments, numbered B1 to B23 (there is no B13; `docs/CONFIRM_PREREG.md` appendix B); one of them (B16) records that the segmentation setting was fixed to the filter P8a alone, decided before any sealed data existed and not from an arm comparison.

**(b) Sealed sets and the sealing record.** The first sealed set of plates was generated and quality-checked without any method being run on it and without anyone opening an image of it (attestations C1 and C2 in `docs/CONFIRM_PREREG.md` appendix A). Before the one run, `results/confirm/sealed/SEAL.json` recorded the sha256 of 810 files (the scene list, the scene metadata, the scan trees, the runner, the scorer, the configuration, the pipeline fingerprint, the model weights, the quality-check code, the pre-registration) with the commit of the sealed tree, for 285 scenes. One command runs every arm, verifies every hash, refuses to start if the output folder holds a run marker, and creates that marker atomically. While it runs only exit status, wall time and counts may be read; afterwards the run tree is hashed, the scorer refuses to run unless that hash matches, the first printed table is the result, and a crashed cell stays in the denominator (`docs/CONFIRM_PREREG.md` sections 8.2 to 8.4). The second sealed set (`a primary list of 200`) is held under the same rules and not scored; of its files only the capture records are used (`docs/CONFIRM2_CAPTURE.md`).

**(c) Held-out food families.** Eleven of the 27 family units of the first sealed set are held out of every fit and selection of the later studies; they are chosen by a hash rule, the 11 families with the smallest `sha256(family + "frozen2-hold-v1")`, so that nobody chose them (`docs/SIZE_POLICY.md` section 0.4). They hold 514 of the 1209 scored items. Their rows are scored once per study, after that study's decision record has been committed, under the label "families not used for fitting" (the thin-sheet declaration counts `their fifth use; labelled so`, `docs/FULL_PLATES_THIN.md` section 0.6). The same document calls it **a weakened hold-out**: an exploratory note had already looked at every sealed row before the rule existed. The single-food studies hold out whole food categories (28 objects in 11 categories scored once, `docs/VOL_DIAL.md` amendment A7).

**(d) Labels: sealed test, development, exploratory.** Every result carries one. A set that has been scored is development from then on: the first sealed set is `spent` in the later studies, and `every number of this stage is development evidence, to be confirmed or refuted on CONFIRM-2` (`docs/FULL_PLATES.md` sections 0.1 and 0.2). A measure invented after the sealed scoring is labelled so in every table: the name judge's levels on the sealed rows are `exploratory, post hoc, not pre-registered` (`docs/NAME_JUDGE.md` section 0.1).

**(e) Identity gates: a stage must first reproduce the published numbers.** Before any new number of a stage is computed, its script must reproduce, from the same rows, numbers that are already published. The rule of `docs/SIZE_POLICY.md` section 0.10: every compared volume within 1e-6 mL is a pass, within 0.1 % a pass with the drift noted, `anything else = STOP and report`. Example: the stage that re-scored the volume estimators with the chain's own masks required that every found item's volume equal the published one to 1e-6 relative, that the median error and signed median of the shipped gate equal the published values to 1e-9 and the printed `19.6 and +15.2`, and that the per-plate totals equal the published ones; a plate that failed was left out of every arm, and if more than 2 % were left out or a check failed the stage had to stop and report (`docs/FULL_PLATES_CHAIN.md` section 0.3).

**(f) Deliberate-defect (mutation) checks of the scoring code.** A mutant is a copy of the module with one operator or constant changed; the unit tests, which use hand-made numbers, must fail on it (it is "killed"). Examples: the scoring module of the chain stage was tested against 79 unit tests that pass on the unchanged module (`unit_tests_passing_on_the_unchanged_module`), and `mutants` 80, `killed` 80 (`results/fullplates/stage2/mutants_chain.json`); the prior-table module of the thin-sheet study, `n_mutants` 79, `n_caught` 79 (`results/fullplates/thin/mutants_prior.json`); an independent check of the single-food study, `mutants` 54, `caught` 54 (`code_mutants` 42 and `data_mutants` 12; `results/s3deasy/indep_dev/mutation_check.json`). The sealed scorer's own tests exercise every definition of section 2.1 on synthetic rows, among them missed = 100 in every denominator, an extra that is not a row, a crashed scene in both arms, an absent file as a crash and absorbed fragments (`docs/CONFIRM_PREREG.md` section 3.7).

**(g) Independent re-derivation by separate code.** A second implementation recomputes the headline from the published rows without importing the first. Example: the check of the layer study (`results/fullplates/indep_stage3/report.md`) used numpy and pandas only, installed an import hook that refuses the study's own modules, wrote its outputs before opening the first committed result file, and compared 72261 numbers: 72191 agree to 1e-9 and 70 disagree, none by an arithmetic error but by two read-outs where the declaration leaves a convention open; the verdict does not change under any single one of 19 alternative readings. For the sealed run the declaration requires a second implementation (numpy and csv only) of H1 to H5 and the absolute estimate, with any disagreement published (`docs/CONFIRM_PREREG.md` section 8.2, item 6, implemented in `pipeline/tools/audit_recompute.py`).

**(h) Number checks of documents.** The result documents of this repository carry generated blocks (`<!-- block: rows -->` ... `<!-- end: rows -->`) that a tool rewrites and a test compares with the committed text, and number-check tools that require every decimal of a results section to appear, as written, in a named file (for example `pipeline/tools/voldial_r2b_numcheck.py`). The kit uses `pipeline/tools/writeup_numcheck.py` for its prose: every number of a block must be found in a file that the block or its section names, at the printed precision (a rounded value of a more precise number counts and is listed apart), and must stand together with an identifier, other numbers or distinctive words of its own sentence on one line of that file, so that a number copied from the wrong row of a large document is caught. **Limit, measured:** in three runs of 80 random single-number errors inserted into this very document, the check caught 44, 36 and 46 of the 80 (126 of 240; the table `docs/writeup/tables/methods_numcheck_power.csv`, made with `pipeline/tools/writeup_numcheck_power.py`), so about half of single-number mistakes pass it: a wrong number that happens to stand next to the sentence's own identifier or numbers in a named file is not found. The check is a safety net for transcription slips, not a substitute for reading each number against its source.

### 2.4 Diagnostic instruments: the pose ladder and the surface-bias budget

**The pose ladder.** To separate the error that comes from the sensing from the error of the estimator, the same scenes are run under three conditions (`docs/VOLUME_ORACLE_LABELS.md`, `docs/SURFACE_BIAS.md` section 0.1): **shipped poses** [rung B]: the scan's exported poses with the shipped in-run refinement and the scan's own depth, which is what the pipeline has; **true poses** [rung P]: the ground-truth poses with the refinement off and the same noisy depth; **true poses and clean depth** [rung NP]: ground-truth poses and noise-free depth. The surface-bias study adds two rungs with synthetic pose jitter of the size left by the refinement (PJ and NPJ). Rung B is the rung of every selection; P and NP are read-outs. Example on 25 development scenes (strict per-item median error, 79 items): B 15.0, true poses alone 11.0, true poses with noise-free depth 7.4 (`docs/POSE_DEPTH_REFINE.md`, header); giving noise-free depth and true poses together removes 7.6 [-15.8, -2.9] points, and either alone does not (poses -4.1 [-11.5, 1.3], depth +4.8 [-7.8, 11.1]) (`docs/VOLUME_ORACLE_LABELS.md` section 0, item 1).

**The surface-bias budget** (`docs/SURFACE_BIAS.md`, `pipeline/eval/surfbias_budget.py`). The error of an item is decomposed exactly. The truth is a solid rebuilt from dense surface samples whose volume equals the true volume; the pipeline's own carve grid (2 mm voxels) is the evaluation grid, and with `S` the survivors and `f` the true occupancy fraction of a voxel, `e = S - f`, so that the sum of `e` times the voxel volume equals the survivors' volume minus the true volume on the grid exactly. Every voxel with `e != 0` is assigned to exactly one component (`docs/SURFACE_BIAS.md` section 0.2):

```
V_final - V_gt = support + top + side + bottom_vis + hidden + neighbour + far + deep + shell + hidden_model + residual
```

The components are: support (between the pipeline's support surface and the true dish surface); top, side and bottom_vis (the nearest true surface sample is seen and faces up, sideways or down); hidden (the nearest sample is seen in no frame); neighbour (it belongs to another item); far and deep (no true surface within 4 mm, the pipeline has a voxel there or is missing one inside the truth); shell and hidden_model (the shipped shell and hidden-volume corrections); residual (truth discretisation and clamps). The sum is checked per item (`check_sum`, 0 to 1e-6 in the tests). The budget is reported by stratum (plate or bowl, size tertile, thin or thick, convex or concave) with the share of the mean squared error that each component carries; the shares sum to 1 and a negative share means the component compensates the others (`docs/VOL_DIAL.md` section 0.4). It is a diagnostic: it says where the error sits, not what to fix.

Sources: `docs/SURFACE_BIAS.md`, `docs/VOLUME_ORACLE_LABELS.md`, `docs/POSE_DEPTH_REFINE.md`, `docs/VOL_DIAL.md`, `pipeline/eval/surfbias_budget.py`.

### 2.5 What "accuracy" means here, and what it does not mean

*What it means.* The accuracy of a volume is the median over scored true items of the strict absolute percentage error (M5), with missed items counted as 100 and extras charged to the plate totals; the signed median says whether the estimate is high or low. Medians are used because errors are heavy-tailed: the mean error, the 90th percentile, the share of items within 10 % and the missed share are reported next to it. Names are right or wrong at two registered levels (exact and price) and the calorie accuracy is per plate. All of it is measured against the dataset's own truth: the mesh volume times the serving scale, and masses and calories from the dataset sheet.

*What it does not mean.* The limits that the documents state:

* `Simulated everything.` The renders are BlenderProc images of scanned MetaFood3D meshes, the depth is a simulator (`iphone_v2`, and `lidar_v3b` in the sensor sensitivity rows), the poses carry the simulator's drift; the simulator's rotation inconsistency is about twice the real one and its global tilt 3 to 10 times the real deviation of the up direction (from N = 2 real scans, an upper bound); `docs/LIDAR_SIM_V3.md` states that the calibration of `lidar_v3b` is calibration and not validation (`docs/CONFIRM_PREREG.md` section 9).
* `No real scan, no real food.` Whether the low ring is accepted by users, whether real grazing-angle behaviour matches the simulator's, and whether naming works on real photographs of real meals are not tested; "nothing in this run's result may be quoted as a real-world accuracy" (`docs/CONFIRM_PREREG.md` section 9).
* The only real evidence is two scans of one meal, 4 item cells, with a truth derived from weighed mass and handbook density rather than a measured volume; the project's own summary calls it "not a claimable result" (`docs/STATE_OF_WORK.md` section 1). On those cells the blend of the two volume estimators does not beat the shipped gate (`docs/FULL_PLATES.md` section 0.6), and the real sensor's noise (4.4 to 5.5 mm, autocorrelation 0.97) is larger and more correlated than the simulator's (2.0 mm, 0.05) (`results/CARVE_PIPELINE.md` section 5).
* `One generator, one set.` The sealed scenes come from the same generator, renderer and sensor model as the development scenes: unseen families test the food, not the generator. `Plates only.` No statement about bowls.
* The calorie truth is circular for the energy per gram: the dataset's energy per 100 g equals the table row the pipeline is built from, so with a correct name the energy-per-gram stage is optimistic; 29 of 223 true names have no table row (`docs/FROZEN_CONFIG.md` section 3).
* The sealed test can support `a simulated-sensor estimate of the median per-item volume error, name accuracy and per-plate kcal error of FROZEN-1 on plated scenes of held-out foods; the paired difference against the shipped pipeline; which half-arm carries it` and the choice of what to take into a real session; at N = 100 to 200 a true effect below about 3 points may be inconclusive (`docs/CONFIRM_PREREG.md` section 9).
* The single-food test of the volume estimators "cannot show which estimator is right on real food at the owner's real standard capture" (`docs/VOL_DIAL.md` amendment A7, item 9).

Sources: `docs/CONFIRM_PREREG.md`, `docs/STATE_OF_WORK.md`, `docs/FULL_PLATES.md`, `docs/FROZEN_CONFIG.md`, `docs/VOL_DIAL.md`, `results/CARVE_PIPELINE.md`.

### 2.6 Open questions (not recorded)

* How the sealed scorer's unit tests and mutation checks are recorded: the pre-registration requires tests of every definition (section 3.7, item 6), but a mutation record of `pipeline/eval/frozen_score.py` itself was not found among the committed result files; the mutation records listed in 2.3 (f) are those of the later studies.
* The run's compute accounting is in `results/confirm/accounting.md` and is not repeated here.
* Real-world validity of every number in this file: not measured.

