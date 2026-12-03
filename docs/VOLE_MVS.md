# VolE and the plated-scan pipeline: what transfers (dense frames, SfM pose refinement, MVS geometry)

Status: written 2026-12-03 in stages. Section 1 (VolE as read from its code and paper) is final. Section 3 (pre-declared arms) was committed before any volume number of section 4 was scored; the only things run before it was frozen are code smoke tests on ONE scan (s903900, 24 views), which is part of the evaluation set and is not excluded. Every number in sections 2 and 4 is copied from a file under `results/mvsgeo/`; a number without such a file is marked "not measured".

Code: `pipeline/eval/mvsgeo_geom.py` (pose, COLMAP file and depth helpers, fusion rules), `mvsgeo_sfm.py` (COLMAP SfM + PatchMatch MVS), `mvsgeo_run.py` (volume of the unchanged pipeline on SfM / MVS variants), `mvsgeo_eval.py` (pose and depth error), `mvsgeo_foodkit.py` (Foodkit scoring). Slurm: `scripts/bouchet/mvsgeo_*`. Tests: `pipeline/tests/test_mvsgeo_geom.py`. Cluster: `P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36`, `S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36`, work under `$S/mvsgeo/`, state in `$P/mvsgeo/STATUS.md`. Nothing in `pipeline/foodscan/` was touched.

## 1. VolE, as released (code read at commit 9ada6795, paper PMC12979669)

**One paragraph.** VolE takes a phone video with per-frame ARKit/ARCore camera positions and one binary food mask per frame (FoodMem), runs COLMAP SfM, scales the model to metres from the AR camera positions, densifies with OpenMVS using the masks, closes the mesh and reads its volume with the divergence theorem. It targets ONE food item per scene, captured alone, in a full 360 degree orbit with 700 to 1,200 frames; it reports 1.22 % mean volume error on 21 Foodkit items (water displacement truth, +-5 mL) and 3.08 % on 13 MetaFood challenge scenes. Plates, bowls, several items, food-dish contact and the hidden underside are not addressed.

**What the released code actually does (`VolE_main.sh`, `src/`).** The repository holds no mask-intersection code and no pose-prior code; the paper's description is implemented as follows.

| step | paper | released script |
|---|---|---|
| features | SIFT (or variants) | `colmap feature_extractor`, one camera (`single_camera 1`), default model SIMPLE_RADIAL, `default_focal_length_factor 4.3`, `max_image_size 1000`, `max_num_features 4048`, GPU SIFT |
| matching | not stated | `exhaustive_matcher` (GPU) |
| SfM | "triangulation using the AR position priors, iterative BA" | `colmap mapper` from scratch, NO pose or position prior; flags `init_min_tri_angle 8`, focal ratio limits 0.1 to 10, local / global BA iterations 13 / 25, `ba_global_function_tolerance 1e-12`, global ratios 1.4, 2 refinements |
| metric scale | "AR 3D coordinates scale the output" | `colmap model_aligner --ref_images_path locations.txt --ref_is_gps 0 --alignment_type ecef --robust_alignment_max_error 3`: a similarity fit of the SfM camera centres to the AR camera positions (positions only, no AR rotations) |
| undistort, export | | `image_undistorter` (COLMAP format) then OpenMVS `InterfaceCOLMAP` |
| masking | "a point is kept only if it projects inside the food mask in ALL views" | `DensifyPointCloud --mask-path masks_omvs/ --ignore-mask-label 0 --filter-point-cloud 1 --max-resolution 512 --remove-dmaps 1`: pixels labelled 0 are skipped in the per-view depth-map estimation (mask files `<image>.mask.png`, 255 = food); no explicit all-views projection test exists |
| mesh | Delaunay + graph cut, watertight | `ReconstructMesh scene_dense.mvs --close-holes 50 --smooth 5` (holes up to 50 edges are filled) |
| refinement | simplify, smooth, denoise | `RefineMesh --resolution-level 1` and `TextureMesh` are run, but the volume is read on `scene_dense_mesh.ply`, the output of ReconstructMesh (pre-refinement), which matches the paper's second statement and contradicts its first |
| volume | divergence theorem | `measurements.py`: pymeshlab `get_geometric_measures`, `mesh_volume`, `scale_factor` default 1; no watertight check (a separate `trimesh_volume.py` only tests manifoldness); `measurements_2.py` has an optional `--GT_Volume` that rescales the mesh to a given truth (used for the DTU / MTF board scale; not evidence of use on Foodkit) |

**Food-plate contact and the underside.** Neither is handled explicitly. Plate and table pixels are outside the masks, so the OpenMVS masking drops them. Where the item rests on its support the base is never observed; it is filled by `--close-holes 50` and the Delaunay graph cut (an interior / exterior labelling of tetrahedra), with no model of the support surface. Every Foodkit item sits alone on a flat surface with no plate. On a plate the mask excludes the dish but the closure at the contact is whatever the graph cut gives.

**Inconsistencies and gaps in the paper (read from the PMC text, numbers re-added by me from its tables).** (1) Abstract MAPE 2.22 %, text 2.22 % once and 3.08 % once, Table 5 mean 3.08 % (recomputed from the 13 rows: 3.08). (2) Table 5 has 13 scenes and no row 12 although the easy and medium sets total 15. (3) Table 4 mean of the 21 Foodkit errors recomputes to 1.22 %, but 8 of 21 errors are below the +-5 mL truth uncertainty (2.9 % of the 175 mL apple), e.g. Yellow Can 0.30 %, Chocolate cake 0.38 %. (4) Volume is said to be computed on the refined mesh in one place and before smoothing in another. (5) "Reference-free", but the MTF evaluation scales every method with the reference board. (6) "Point cloud masking" is described as an intersection of masks over all views; the code uses OpenMVS per-view masking. (7) "0.5 mm target resolution" has no counterpart in the commands; the depth maps are capped by `--max-resolution 512`. (8) Hamming-distance frame selection is called superior, but at matched image counts (83 vs 82 images) skipping gives 97.93 % and Hamming 95.29 %. (9) Frame counts 715 to 1,209 (Table 4) vs 700 to 1,200 (Table 3). (10) Runtime ratio to NeuS2 is stated 3.5x, Table 6 gives 3.5 vs 5 min (1.4x). (11) The text's "triangulation using AR priors" is not in the released mapper call. The paper's own ablation: 201 frames (every 5th) 99.77 %, 100 frames 98.41 %, 68 frames 96.12 %, 50 frames 80.19 % (one apple, 5 repeats).

## 2. Foodkit reproduction (real food, measured volume)

**Not measured yet; the full chain is queued (state in `$P/mvsgeo/STATUS.md`).** What exists:

* Data (`$S/realval/foodkit/`, inventory by the open-assets task): 21 scenes, 715 to 1,209 images each at 960 x 720 (all `images/`, masks `masks_omvs/` at 960 x 720 with 0 / 255; one mask file of yellow_cane is 640 x 480, napolitanas has 1,071 masks for 1,072 images), `locations.txt` = camera centres only (no rotations, no intrinsics, units unverified: metres or centimetres), no depth, and NO truth file: the 21 volumes in `results/mvsgeo/foodkit_gt.csv` are the paper's Table 4 values (water displacement, +-5 mL), transcribed, not independently verified. Five items (lemon, banana, pear, avocado, falafel) have implausible measured densities (lemon mass looks like a typo): the scorer reports all 21 and the 16 without them.
* Tooling: COLMAP 4.3.0.dev (CUDA) and OpenMVS images pulled to `$S/mvsgeo/containers/` (Apptainer; VolE's Docker image used COLMAP 3.8, so flag names differ, e.g. `ba_global_frames_ratio` for `ba_global_images_ratio`). `scripts/bouchet/mvsgeo_vole.sh` runs the released commands stage by stage (features + matching, mapper + model_aligner + undistorter, OpenMVS densify + mesh); `eval/mvsgeo_foodkit.py` scores the meshes (divergence-theorem volume, closedness, SfM scale residual against `locations.txt` before alignment, unit decided from the orbit diameter, runtime).
* Measured so far (apple, 1,005 images): SIFT on a GPU 35 to 74 s; exhaustive matching is the bottleneck: about 35 s per block of 2,500 pairs on 8 to 32 CPU threads, 231 blocks, i.e. more than 3 hours per scene (the paper reports 4 to 5 minutes for COLMAP on a 3090; I cannot reconcile that with the released exhaustive-matcher call, perhaps they subsample frames or use more CPU). Matching of apple was still running at the time of writing; no mesh, no volume, no failure case exists yet. The 20 other scenes are queued as a CPU array (10 at a time), then the SfM + OpenMVS stages, then the scoring job writing `$S/mvsgeo/foodkit_report/report.md`.
* Consequence: there is NO real-food number in this document.

## 3. PRE-DECLARED design for the synthetic transfer (frozen before scoring)

### 3.0 Data and common rules

* **A, dense views (primary for the frame-count curve).** The 6 scenes s903900 to s903905 of the TrueDepth / views study (`$S/tdsim/gen96/scans`, 96 renders at 1920 x 1440; subsets of 12 / 24 / 48 / 96 views by stride 8 / 4 / 2 / 1, nested, built by `eval.tdsim_views`; lists `$P/tdsim/lists_views96/lidar_n{N}_resc.txt`). Poses: the drifting exported ARKit poses of the `resc` variant (the drift regenerated so that the total drift over the orbit equals that of the 24-view scan; the `orig` variant drifts 2x further at 96 frames and is not used). Masks: GT instance masks (these scenes have no SAM 3 dump; segmentation error is therefore NOT in the numbers of A). Caveat inherited from the generator: the orbit has i.i.d. per-frame jitter (about 9.5 degrees median step at 96 views; the smooth-path scenes of `gen96s` were still being generated and are not used).
* **B, standard DEV scenes.** The 25 DEV scenes (24 views, `$P/volseg/lists/c1.txt`, 79 scored items), SAM 3 replay of `$S/volseg/dump`, raw (uncorrected) volume, through the posefix harness conventions (strict per-item median APE as `eval.honest_metric`). Only if A works end to end.
* **Amendment A1 (made after the one-scene smoke test and before any volume number was scored).** On the smoke scan the prior-triangulation arm left 0.5 degrees of rotation error (few short tracks survive the wrong prior poses) while the free mapper reached 0.04 degrees, so the volume arms use the FREE model (`sfm*`, `mvs*` names; `prior` kept only in the pose-error tables of the smoke test); MVS is run on the free model. The metric scale and the alignment variants are unchanged.
* **No tuning.** Every hyper-parameter below is fixed in advance (COLMAP / PatchMatch defaults except where listed); no DEV / TEST split is needed because nothing is tuned. The pipeline is the shipped one (`run_meal`, C1 keyword set of `eval.tdsim_run`, volume auto), unchanged.
* **Metrics.** Pose: median over frames per scan, then median over scans with scene-clustered bootstrap CI (10,000 draws): rigid translation (mm), rigid rotation (deg), global up error (angle between the true table normal expressed in the pose set's frame and its +y; best chordal rotation of the poses onto GT), scale error (Sim(3) scale of the pose centres onto GT), and the support plane the pipeline itself fits on the TSDF fused with those poses (`eval.posefix_resid.pipeline_plane`: tilt to the true plane, height offset at the dish centre in mm, whether the gravity fallback fired). Depth: against the generator's render-resolution truth depth (`gen96/raw/<scene>/frame_NNNNNN.npz`), on pixels valid in both: median |error| and signed median (mm) overall, on food-item pixels, container pixels, table pixels and within 2 px of a depth step above 10 mm; completeness = share of truth-valid pixels with a value. Volume: strict per-item APE (missed item = 100 %) with scene-clustered bootstrap CIs, per-scan total APE, paired deltas against the baseline on the same (scene, item) rows (`eval.tdsim_score`). N for A is 6 scenes (about 20 items): the CIs are wide and only large effects can be detected.
* **Baseline.** `base`: exported poses, shipped LiDAR depth, shipped ICP pose refinement ON (what the product does). Oracle `gt_pose`: GT poses, LiDAR depth, refinement off.

### 3.1 Arms (names as in `mvsgeo_run.ARMS`)

SfM (COLMAP 4.3 in an Apptainer image, `eval.mvsgeo_sfm`): SIFT on the full 1920 x 1440 RGB (`max_num_features 8192`), ONE PINHOLE camera with the known intrinsics (fixed everywhere), exhaustive matching.
* **prior**: `point_triangulator` with the exported ARKit poses as fixed input and the database matches, then `bundle_adjuster` with poses and points free, intrinsics fixed; the result is similarity-aligned back to the exported frame. Pose sets from the same model: `centres` (Umeyama of the camera centres: scale, frame and gravity from the priors; the requested primary), `rotations` (rotation = chordal mean of the per-frame prior rotations), `ls` (scale from LiDAR: median over images and visible sparse points of LiDAR depth / model depth; rotation and translation as `centres`), `lsl` (`ls` plus a level-table prior: the dominant near-horizontal plane of the sparse points is rotated to horizontal).
* **free**: `mapper` from scratch with fixed intrinsics (VolE's way), largest model, same alignments. Pose error only (no volume run).
MVS: `image_undistorter` + `patch_match_stereo` (geometric consistency, built-in filter, defaults except `max_image_size 960`), run on the BA model of arm prior; depth maps resampled by nearest neighbour to the 1920 x 1440 grid, multiplied by the alignment scale (centres; for the `_lsl` arms by the LiDAR scale), 0 = hole. `mvs_gt` is the same with GT poses and a triangulation from them without BA (oracle for the MVS part).
Fusion with LiDAR (LiDAR resampled to the RGB grid by nearest neighbour; LiDAR valid where confidence >= 2): `mvs_fill` = MVS where it agrees with LiDAR within 10 mm or LiDAR is a hole, LiDAR where MVS is a hole or disagrees; `mvs_ivw` = where both agree within 10 mm, inverse-variance mean with sigma_LiDAR = 2.8 mm (1.25 x the 2.25 mm item-pixel MAE of `docs/MODEL_ZOO.md`) and sigma_MVS = 1.2 mm (declared a priori, not tuned); one valid: that one; disagreement above 10 mm: LiDAR.
Volume arms (pipeline unchanged; pose refinement off unless named; depth read through `Scan(depth="depth_hr")`, no confidence map): `base`, `gt_pose`, `sfm` (prior centres), `sfm_icp` (prior centres + shipped ICP on top), `sfm_ls`, `sfm_lsl`, `lidarhr` (control: LiDAR through the same HR code path), `mvs`, `mvs_fill`, `mvs_ivw` (on prior centres), `mvs_lsl`, `mvs_fill_lsl`, `mvs_ivw_lsl` (on lsl), `mvsgt`.
**VolE-style direct path (c)**: from the MVS depth maps of arm prior, per GT instance: back-project, keep a point only if in every view where the point is visible (consistent with that view's MVS depth within max(4 mm, 1 %)) it falls in the item's mask (`vis`), and the literal version with every view that sees the pixel inside the image (`strict`); cut at the pipeline's support (its fitted plane raised by the item's `dish_dz_mm` from the `mvs` run); closed mesh by `foodscan.volume.poisson_volume` (Poisson with a synthesised base on the plane, divergence theorem); per-item APE as above. Defined in `eval/mvsgeo_vole.py`.

### 3.2 Frame-count curve

All arms of A at N = 12 / 24 / 48 / 96 where cost allows (the volume arms at N = 12 and 24 first; N = 48 / 96 for `base`, `sfm`, `mvs` and `mvs_fill_lsl` only), same scenes.

## 4. Synthetic transfer results (design A, GT masks; N = 12 and 24 views measured, 48 and 96 queued)

Source files: `results/mvsgeo/synthetic_A/report.md` and `report.json` (produced by `eval.mvsgeo_report` from `$S/mvsgeo/{sfm_A,eval_A,runs_A}`). Medians over the 6 scenes with scene bootstrap CIs, 19 scored items. Everything below is copied from that report; read the full tables there.

**SfM facts (SIFT on the RGB).** 2,555 keypoints per image (24 views), 97 % of the 276 pairs verified, 116 inlier matches per pair (median); all 24 frames registered by the free mapper in all 6 scenes. At 12 views the free mapper produced a broken model in at least one scene (rotation error CI up to 12.9 degrees, translation up to 74 mm), so SfM is not safe at 12 views here.

**Pose (24 views; 12 views in the report).**

| pose set | rigid t mm | rigid rot deg | up error deg | scale vs GT | plane offset mm | fallback |
|---|---|---|---|---|---|---|
| exported (ARKit-sim) | 9.84 [5.09, 14.19] | 2.42 [1.75, 8.41] | 2.66 [0.91, 4.96] | 0.9840 | 4.14 | 3/6 |
| shipped ICP refinement | 1.17 [0.93, 6.52] | 0.40 [0.21, 7.19] | 2.66 | 0.9998 | 3.99 | 3/6 |
| free SfM, scale from ARKit centres | 2.10 [1.62, 5.23] | 0.027 [0.018, 0.039] | 2.56 | 0.9890 | 4.58 | 3/6 |
| free SfM, scale from LiDAR (`ls`) | 0.20 [0.12, 0.67] | 0.027 | 2.56 | 0.9997 | 4.60 | 3/6 |
| `ls` + level-table prior (`lsl`, 5 of 6 scenes) | 0.16 | 0.027 | 0.05 [0.03, 0.98] | 0.9993 | 8.06 [2.07, 26.3] | 0/5 |

Reading: SfM removes the relative rotation error almost completely (0.027 vs 0.40 degrees for the shipped refinement, 2.4 for the exported poses); the metric scale taken from the drifting ARKit centres is off by 1.1 % (3.3 % in volume) whereas LiDAR gives 0.03 %; the shipped refinement also fixes scale. The global up-direction error (2.6 degrees) is NOT touched by SfM aligned back to the ARKit frame, as expected: the frame error is inherited from the priors, and the support-plane height error (about 4 mm, gravity fallback in 3 of 6 scenes) stays. A level-table prior (rotate the dominant horizontal plane of the sparse points outside the item and container masks to horizontal) removes the up error (0.05 degrees) but needs a table with texture: 39 to 766 sparse table points survive per scene (one scene had none, hence n = 5) because the rendered table is nearly textureless, and the pipeline's plane height offset did not improve (8.1 mm, 5 scenes). Caveat for the gravity story: the simulator's frame rotation is arbitrary; real ARKit keeps gravity from the IMU, so the up error here is probably pessimistic (see `docs/POSE_DEPTH_REFINE.md`, N = 2 real scans show about half the simulated table-normal spread).

**Depth against the render-resolution truth (24 views).**

| source | completeness (all pixels) | median abs err mm: all / item / table / depth edge | item completeness |
|---|---|---|---|
| LiDAR nearest-resampled to 1920 x 1440 | 0.97 | 1.35 / 1.33 / 1.51 / 9.11 | 0.95 |
| MVS (PatchMatch, 960 px, free model) | 0.49 | 2.93 / 2.72 / 6.58 / 6.69 | 0.98 |
| fused `mvs_fill` | 0.98 | 2.46 / 2.72 / 2.78 / 8.43 | 1.00 |
| fused `mvs_ivw` | 0.98 | 2.28 / 2.39 / 2.59 / 8.41 | 1.00 |

MVS is NOT more accurate than the simulated LiDAR on flat or item pixels (2.7 vs 1.3 mm) and covers only half the image (the plate interior and the table are nearly textureless in the renders; item completeness is 98 %). It is sharper at depth edges (6.7 vs 9.1 mm), and fusion loses most of that gain. The simulated LiDAR is clean at the median (the generator's bias and noise are small against 1.3 mm) so this comparison favours LiDAR; real LiDAR is noisier and real surfaces carry more texture than these renders, both of which would favour MVS; neither is measured here.

**Volume (24 views; strict per-item median APE, GT masks, 6 scenes / 19 items; paired difference to `base`).**

| arm | APE % | paired median diff vs base |
|---|---|---|
| base (exported poses, shipped refinement) | 22.4 [5.6, 61.6] | - |
| gt_pose (oracle poses, LiDAR) | 26.6 [3.8, 62.4] | +4.3 [-10.5, +16.7] |
| sfm / sfm_ls / sfm_lsl (5) | 35.5 / 23.3 / 22.7 | +13.1 [-2.2, 26.2] / +0.9 [-4.0, 22.4] / -2.3 [-16.8, 23.4] |
| sfm_icp | 25.6 | +3.2 [-1.8, 23.0] |
| mvs (MVS only, centres scale) | 49.4 [23.1, 70.6] | +27.1 [+0.5, +44.9] |
| mvs_lsl (5) | 42.4 | +17.3 [-7.0, +27.8] |
| mvs_fill_lsl / mvs_ivw_lsl (5) | 23.0 / 22.1 | -2.1 [-13.3, 17.9] / -2.9 [-10.6, 28.4] |
| VolE-style direct path, visibility-aware intersection (5) | 41.6 [19.9, 76.1] | +16.6 [-5.7, +50.4] |
| VolE-style, literal all-views intersection (5) | 48.8 [17.0, 83.0] | +23.7 [-9.3, +72.3] |

Reading: with 19 items in 6 scenes the CIs are as wide as the effects; the only differences whose paired CI excludes 0 are for the worse (MVS-only depth: holes in the table and plate break the support-plane and dish estimation). Oracle GT poses do not beat the shipped poses on these scenes (26.6 vs 22.4), i.e. pose error is not what limits the volume here, so a pose refinement that reaches ground truth cannot be expected to help; this matches `docs/POSE_DEPTH_REFINE.md` (rank correlation of pose error with item APE weak). Fusion with LiDAR returns to the baseline (22 to 23 %), it does not beat it. The VolE-style direct path is clearly worse than the pipeline's carve-based volume on plated scenes (41.6 and 48.8 vs 22.4 %), mainly because mask intersection plus a closure at the support plane has no model of the hidden underside and the dish contact, and a literal all-views intersection removes food that other items or the rim occlude. The base error itself varies with N (12.6, 22.4, 16.0, 24.2 % at 12 / 24 / 48 / 96 views, 6 scenes): this is scene noise, not a trend.

**Frame-count curve.** Measured so far for N = 12 and 24 only (table above and `report.md`). N = 48 and 96: SfM + MVS is queued (GPU job 35536897), followed automatically by `mvsgeo_post` (35542828), which computes the pose sets and submits eval + the arms `sfm, sfm_ls, sfm_lsl, sfm_icp, mvs, mvs_fill_lsl, mvs_ivw_lsl` for both; regenerate the report with `python -m eval.mvsgeo_report`. Runtime (Blackwell GPU, 8 CPUs, 24 views): SIFT 2 s, exhaustive matching 26 s, free mapper 9 s, PatchMatch at 960 px 336 to 370 s (about 14 s per frame, constant per frame), so 160 s at 12 views and 384 s at 24 views per scan against about 100 s for the whole shipped volume run.

## 5. Recommendation (preliminary; Foodkit and N = 48 / 96 still queued)

* **MVS depth, MVS + LiDAR fusion, VolE-style meshing: do not adopt.** On these scenes MVS is less accurate than LiDAR on surfaces, incomplete on textureless table and plate, 4x the compute of the whole pipeline, and no arm improves on the baseline beyond noise; the direct VolE path is 19 to 26 points worse. This says nothing about real textured food, where MVS may do better; it needs the Foodkit measurement and real plated scans with a measured volume.
* **SfM pose refinement: no volume gain detectable; not worth adopting for volume.** It is excellent as a pose estimator (0.027 vs 0.40 degrees, 0.2 mm with a LiDAR scale) but the oracle GT poses do not lower the volume error here. The one idea worth keeping: take the metric scale from LiDAR instead of the drifting ARKit centres (1.1 % scale error = 3.3 % volume, 0.03 % with LiDAR); the shipped refinement already achieves the same scale (0.9998), so no change is needed.
* **Denser frames:** not tested beyond the baseline (volume error shows no trend with N); SfM is unreliable at 12 views and costs time linear in N. The real scans already have 200 to 290 frames, so frame count is not the constraint.
* **What would change the verdict:** real-data evidence that MVS beats the real LiDAR on glossy or noisy surfaces; a plate / table with texture; a capture with a full orbit (the simulator and the app orbit are partial); VolE's own scope (single item, no plate) is a different problem from this pipeline's multi-item plates, which VolE does not address.

## 6. Not verified, not run

* No Foodkit result (queued, see section 2); no real-data number of any kind.
* N = 48 and 96 (queued); the design-B run on the 25 DEV scenes with SAM masks (not run: it needs ~2.4 GPU hours of PatchMatch and a harness driver); the oracle MVS from GT poses (`mvsgt`, queued: GPU job 35542781, then `mvsgeo_run --arm mvsgt` with `--sfm $S/mvsgeo/sfm_Agt`); no SAM-mask condition on the dense scenes (no dump exists).
* 6 scenes / 19 items: only large effects are detectable. The orbit has i.i.d. jitter; the smooth-path scenes were not used.
* The `lsl` arms use the GT item and container masks to exclude non-table points, as a stand-in for SAM masks.
* PatchMatch was run at 960 px, not the full 1,920 px, and with one fixed setting; the paper's 0.5 mm target is not reproduced.
* The Foodkit truth is transcribed from the paper by another task and was not checked against the source.

## 7. Rerun

```
export CODE=$P/mvsgeo/code     # deploy: tar of pipeline/eval/mvsgeo_*.py + posefix_*.py over a copy of a tdsim code dir (see scripts/bouchet/)
# SfM + MVS (GPU, one job):  LIST=$P/mvsgeo/lists/A_all.txt OUT=$S/mvsgeo/sfm_A ARMS=free MVSFROM=free sbatch --partition=gpu_rtx6000,gpu_h100 --gpus=1 --nice=300 --export=ALL scripts/bouchet/mvsgeo_sfm.sbatch
# eval / volume (CPU): MOD=eval.mvsgeo_eval ARGS='pose --list LIST --sfm $S/mvsgeo/sfm_A --out $S/mvsgeo/eval_A --runs $S/mvsgeo/runs_A' sbatch --export=ALL scripts/bouchet/mvsgeo_py.sbatch   (also depth)
#                      MOD=eval.mvsgeo_run ARGS='--list LIST --sfm $S/mvsgeo/sfm_A --out $S/mvsgeo/runs_A --arm mvs_fill_lsl --cond gt' ...        (arms: eval/mvsgeo_run.py ARMS)
# report: MOD=eval.mvsgeo_report ARGS='--runs $S/mvsgeo/runs_A --eval $S/mvsgeo/eval_A --sfm $S/mvsgeo/sfm_A --out $S/mvsgeo/report_A'
```
