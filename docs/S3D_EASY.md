# SAM 3D shape completion on the EASY single-food set (track MAIN/s3deasy)

## 0. Declared before any SAM 3D volume of an EASY-single item is read (planner, 2026-12-05)

**0.1 Question.** The owner asked what became of the SAM 3D reconstruction. Its record in this project: 3.9 % / 5.2 % mean error on four real item-scans at the midterm, with design choices made while looking at those scans (`results/sam3d_real/improvements/REPORT.md`); then rejected on held-out simulated data in every use: as the volume on plated scenes it was 11.8 [4.9, 18.6] points worse than the shipped estimate (`results/sam3d_plated/RESULTS.md`), as features of the learned correction it had no effect (`docs/CORRECTION_REFIT.md` A), as the completion of the unseen underside it gained on bowls only (`docs/SPLAT_FUSION.md` stage C). It has never been measured on single compact foods alone on a plate with the present pipeline, which is the case the model is built for and the case of the midterm scans. Questions: (Q1) on the EASY-single DEV objects at the standard capture, does a SAM 3D arm, alone or blended with plane closing, give a lower volume error than plane closing (the best simple estimator there: 7.7 % / 5.8 % median error under the two sensor models)? (Q2) how much could ANY completion prior gain there (an oracle ceiling)?

**0.2 The planner's expectation, stated before the result.** No gain over plane closing: (a) an oracle test of November found that even the true mesh as the prior for the hidden region did not beat the carve with its hidden-volume model on single MetaFood3D objects (3.47 against 3.18; `RESEARCH_HISTORY.md`, sam3d_fuse); (b) SAM 3D's shape error on synthetic renders was large (extent-scaled median signed error -39.7 % on the NV-3D pilot); (c) the simulator's renders are not photographs. A result against this expectation needs the checks of 0.7 before it is believed.

**0.3 Data and discipline.** DEV objects only: the 46 DEV scenes of rounds 1 to 2b of `docs/VOL_DIAL.md` (the five DEV scenes restored later, s998044, s998050, s998053, s998054, s998064, may be run as "added later"; no choice uses them). Capture T0 only (the owner's standard capture). Rung B is primary; rungs P and NP are read-outs for the steps that use poses or depth. Sensors iphone_v2 and lidar_v3b nominal: the RGB frames are shared, so SAM 3D runs once per view and mask source and the metric scale is computed per sensor. GT masks are primary; the chain's masks (the SAM 3 dump of round 1) second. No TEST scene, list or row is opened. Nothing under `pipeline/foodscan/` is edited. One GPU job at a time, logged before submission. No dataset render, mesh or SAM 3D output mesh in git.

**0.4 Arms** (each defined exactly in the worker's reading before any score; settings are taken from the earlier studies and are not tuned here, except the blend weight):
- **S_ext**: SAM 3D (`pm` mode of the existing runner) on K = 8 frames of the T0 scan, chosen without truth by a rule the worker fixes before running (spread in azimuth, the item's mask large and not cut by the image border); each output mesh is scaled to the item's fused LiDAR extent (the extent matching of the midterm report, method a); the volume is the median over the K frames.
- **S_fuse**: SDF fusion of the K extent-scaled meshes in the world frame (midterm method d).
- **S_mid**: the mean of S_fuse and the hull x LiDAR height-map estimate (midterm method h, the midterm's reported best); the hull x height-map estimate alone is reported too (midterm method f; it uses no SAM 3D).
- **S_hid**: the pipeline's observed volume with the unseen part taken from the SAM 3D shape instead of the hidden-volume model (the primary completion rule of `docs/SPLAT_FUSION.md` stage C with raw-crop inputs).
- **Blends**: the log-blend of each S arm with plane closing of the same scan, w in {0.25, 0.5, 0.75} (convention of `docs/VOL_DIAL.md` A5 item 3).
- **O_hid** (no GPU; the ceiling): the carve volume with its hidden-volume model replaced by the TRUE unseen volume from the round-1 budget rows (the components that model stands for), and a second version with the shell term also replaced by its true value; reported at T0, T2 and T6. It bounds what any completion prior can reach on the carve path. If the budget rows allow the same for plane closing (its underside term replaced by the true volume under the height field), report it as O_plane.
- **Baselines** from the round-1 rows on the same items: plane|stock, BL|w0.75 (the owner's frozen primary of `docs/VOL_DIAL.md` A7), stock|stock (the shipped gate), carve|stock. Where the harness recomputes one of them it must reproduce the round-1 volume to 1e-6 mL.

**0.5 Metrics.** As `docs/VOL_DIAL.md` 0.4 and 0.7: median APE per sensor, the score = the worse sensor's median, signed median, p90; populations all and 20 mL and above; category-clustered bootstrap intervals (B = 10 000); leave-one-category-out with the rule of 0.7 for anything chosen from a grid (the arm among the S arms, the blend weight).

**0.6 Verdict rule, fixed now.** Primary comparison: the best S arm or blend (chosen by the rule of 0.7 under leave-one-category-out) minus plane|stock, paired on the same items, GT masks, rung B, T0: the score difference with its interval. CANDIDATE if the interval excludes 0 on the improving side AND the signed median is within +-2 % under both sensors AND with the chain's masks the arm is not worse than plane closing by more than 1.0 point. NULL if the interval includes 0. WORSE if it excludes 0 on the wrong side. A CANDIDATE is not adopted by this track: the planner would freeze it by a dated amendment of `docs/VOL_DIAL.md` for a second, labelled TEST scoring. The four real cells (kiwi and sweet potato in two weighed scans, the scans of the midterm study) are run under every S arm as a check and reported; they select nothing. For Q2 no verdict rule: the ceiling is reported next to plane closing with intervals, and the planner reads it.

**0.7 Checks before a positive result is believed.** (1) The scale step uses no truth (the extent comes from the LiDAR only): a unit test with a mesh of known volume. (2) Leak check: no GT mesh, GT volume or GT mask enters an arm run with the chain's masks; no true volume enters any S arm at all. (3) The result holds at rungs P and NP and under both sensors. (4) A per-category table and the convex / concave split of round 2b. (5) An independent re-derivation of the headline numbers from the item rows by a second agent.

**0.8 Cost cap.** 3 GPU-hours for the DEV run (expected about 1 hour: 46 scenes x 8 frames x 2 mask sources at about 5 s per view, plus model loads); the real cells in addition (about 0.2 h, or none if the midterm outputs can be reused).

## A. Amendments (dated; planner's text, verbatim)

**A1 (2026-12-05, planner, before any SAM 3D output of an EASY-single item exists).** The owner asked whether this test repeats the reconstruction and the fit of the midterm report for each food. To make it the same: (1) K = 12 frames per item instead of 8 (the midterm's headline numbers are its 12-frame column); the frames are chosen by the same truth-free rule among the 24 frames of the standard capture. (2) One more arm as a read-out, **S_raw**: the median over the K frames of the SAM 3D mesh volume at SAM 3D's own scale, with no extent matching (the midterm's baseline `pm/raw`). (3) The arms keep the midterm's settings exactly where the midterm code states them (extent matching as in method a; the SDF fusion of method d with its grid; the hull of method f with its frame count and dilation; the mean of d and f for method h); every place where the simulated standard capture forces a different setting (for example fewer frames available for the hull than the midterm used) is listed in the worker's reading with the reason, before any score. (4) The cost cap of 0.8 becomes 4 GPU-hours (expected about 1.5 hours: 46 scenes x 12 frames x 2 mask sources at about 5 s per view, plus model loads). Everything else in section 0 stands.

## 0.9 Worker's reading (not part of the planner's text; written and committed before any SAM 3D volume of an EASY-single item was read)

Written 2026-12-05 by the stage-1 worker of MAIN/s3deasy, after section 0 and amendment A1 were committed (commit 0720badf, 07:36 CST). When this was written no SAM 3D had run on any view of an EASY-single scene, no view had been built, and no ceiling number (O_hid, O_plane) had been computed. What I had read: the midterm report and code (git tag `archive/pre-cleanup-2026-12-01`: `common.py`, `baseline.py`, `frame_select.py`, `fusion.py`, `combine.py`, `build_views.py`, `sam3d_real_more.sbatch`), `results/sam3d_plated/RESULTS.md`, `docs/SPLAT_FUSION.md` section 4 with the code `splat_c_raw.py`, `splat_c_fit.py` and `results/splat/frozen_C.json`, `docs/VOL_DIAL.md` 0.2 to 0.7, the code of `eval.voldial_stats`, `voldial_r2a`, `voldial_score`, `voldial_run`, `volseg_run`, `surfbias_budget`, the column names and row counts of `results/voldial/round1/r1_items.csv` (no error number of it), one round-1 cell JSON (the SAM cell of s998000 at T0, to see the row layout), and `frames.jsonl` of three DEV scans (s998000, s998016, s998041: camera elevations only). Everything below is fixed by this commit; a later change is a dated amendment, not an edit of this text.

### 0.9.1 Items, populations, sensors, rungs
* **Items**: the scored single-owner rows (`scored`, `n_gt` = 1, `eval.voldial_score.prepare`) of the 46 DEV scenes of `results/voldial/round1/inputs/dev_sids.txt` at T0, rung B, stock knob set, both sensors (`ip` = iphone_v2, `v3b` = lidar_v3b nominal): 46 items per sensor with GT masks. With the chain's masks the items are the scored rows of round 1's SAM cells (T0, rung B). The category of a row (`r1_items.csv` column `category`) is the cluster of every interval and the fold of every leave-one-category-out run. Populations: all, and true volume of 20 mL and above (`voldial_r2a.SMALL_ML`). The six flagged scenes (s998000, s998025, s998048, s998057, s998059, s998061) are in every table and, for the ceiling (whose component split they make suspect), also excluded in a second version of every table.
* **The five scenes restored later** (s998044, s998050, s998053, s998054, s998064): their T0 views are built from GT masks and run in the same GPU job as the LAST list (after every view of the 46 scenes); the chain's masks do not exist for them (the SAM dump covers the 46 scenes only). They have no round-1 rows, so no table of this track scores them unless a harness run is added later; no choice uses them.
* **Rungs**: B is primary. P (ground-truth poses, no refinement) and NP (ground-truth poses, clean depth) are read-outs: the CPU fits are repeated on the P and NP runs (pose, lift, carve capture of that rung) with the SAME SAM 3D meshes (the RGB views are the same at every rung; only B's own poses and lifts differ).
* **Sensors**: the views (RGB) are shared, so SAM 3D runs once per view and mask source. Its `pm` pointmap needs one depth map: it is the **iphone_v2 depth of the same frame** (the scan's own `depth/` and `conf/`, the sensor of the standard scan), for both sensors. The metric scale, the item's LiDAR points, the plane, the poses and the carve capture are per sensor (each sensor's own stock run). Stated limitation: the meshes used for the lidar_v3b arms were generated with an iphone_v2 pointmap (a third runs-per-view option, one run per sensor, would double the GPU time).

### 0.9.2 Mask sources and item identity (what enters an arm, and where truth is allowed)
* **GT masks**: the scan's `gt/masks/<frame>.png` (1920 x 1440 instance labels) resized to 960 x 720 with nearest neighbour; the item = the one true item id of the scene (`gt/masks/instances.json`).
* **Chain masks**: the SAM 3 "single food item" dump `$S/voldial/sam_dump/T0/EASY/<scene>.npz` replayed through `run_meal` exactly as round 1's SAM cells did (`eval.volseg_run.run_one`, masks `sam`, rung B, stock knob set, volume auto; one run of the iphone_v2 scan per scene gives the per-frame instance label maps `masks_sam/<frame>.png`, `lift.npz` and the item match). The item = every pipeline instance that round 1's matching (`synth_learn.rm_match.match_scene`, the `gt_match` of the run) scores as one true item (`scored`); phantom instances that match no true item are not items of this study (planner's text). The mask pixels of the item in every frame are the pixels of that instance's label.
* **Leak rule (0.7 check 2), my reading**: truth enters the SAM arm in exactly one place, the item matching that decides WHICH SAM instance is "the item" and which instances are phantoms (the convention of round 1's rows, fixed by the planner); no GT mask pixel, GT mesh, GT volume or GT pose enters a view, a frame choice, a scale, a fit or a volume of an arm run with the chain's masks, and no true volume enters any S arm at all. The same instance mask is used for both sensors' views (one SAM 3D run per view); the v3b item rows are joined to the ip views by (scene, true item id), while the v3b arm's own item points, lift, silhouettes and carve capture come from the replay of the v3b scan (made by the fit stage with the same wrapper, rung B).
* The replay is checked against round 1: the item volumes and the match of my replay of the iphone_v2 scan must equal round 1's SAM row of that scan (`v_stock`, `item_id`, `gt_id`) to 1e-6 mL, otherwise the instance ids (and so the masks) are not round 1's.

### 0.9.3 Frame selection: K = 12 of the 24 frames of T0, the midterm's rule (A1 (1) and (3))
The rule is the midterm's 12-frame rule, taken from the code that produced its 12-frame column (`sam3d_real_more.sbatch`: `build_views.py --n 12 --even --elev 15 80`, other options at their defaults), applied to the mask source of the arm:
1. Candidates: frames with tracking state normal in which the item has a non-empty mask; mask area (pixels at 960 x 720) at least `A_min`; the mask does not touch the border (`xs.min() >= 12`, `ys.min() >= 12`, `xs.max() <= 947`, `ys.max() <= 707`, as `build_views.py`); camera elevation above the horizontal in [15, 80] degrees (`elev = arcsin(-fwd . up)`, `fwd` = third column of the OpenCV camera-to-world rotation of the scan's own exported pose, up = +y, the gravity axis of the session frame); the neighbour filter of `build_views.py` is not applicable (one item per scene, as with `--nbr-px` large in the plated study).
2. `A_min` = 8000 px (the midterm's default); if fewer than K = 12 frames qualify, the next of the tiers 2500 (the plated study's value), 1000, 400, 100 px is used, the first tier that gives K candidates (if none does, the lowest tier's candidates, fewer than K frames, recorded).
3. Pick K frames evenly spaced in frame index over the candidates, `byi = sorted(candidates by index); pick = [byi[int(round(j))] for j in np.linspace(0, len(byi) - 1, K)]` (the `--even` code, verbatim).
4. Diagnostics only (no effect on the choice): per item the picked indices, elevations, azimuths about the item centre (median of the masked depth points of the candidate frames) and the largest azimuth gap, and the tier used.
No truth, no SAM 3D output and no volume enters the rule. In the three DEV scans I looked at the camera elevation is 49 to 71 degrees for the ring frames and 77 to 85 degrees for the last two frames (s998000, s998041), or 66 to 83 degrees throughout (s998016), so the window of 80 degrees removes between one and three near-overhead frames (21 to 23 of the 24 frames pass it).

### 0.9.4 Views and the runner
View = `build_views.py`'s format with exactly its conversions: `rgb` = the 1920 x 1440 JPEG resized to 960 x 720 (bilinear); `mask` = the item mask at 960 x 720 (a label map of another size is resized with nearest neighbour); `depth` = the iphone_v2 depth map of the frame with pixels of confidence below 1 and non-positive values set to NaN, resized to 960 x 720 (nearest); `K` = the RGB intrinsics x (960 / 1920); `T_cw` = the scan's exported (raw ARKit) pose in the OpenCV convention (kept for reference; the fits place meshes with the pose of the run, 0.9.5); frame index, item id, name, scene and mask source. File names `gt__<scene>__i<item>__f<frame>.npz`, `sam__...`, and `zadd_gt__...` for the five late scenes (sorted last). Runner: `pipeline/eval/splat_s3d/run_sam3d.py <views> <out> --modes pm` UNMODIFIED (SAM 3D Objects checkpoint `$P/src/sam-3d-objects/checkpoints/hf/pipeline.yaml`, env `$P/envs/sam3d`, seed 42, `mono` not run), the call of `scripts/bouchet/splat_s3d_gpu.sbatch`. One GPU job at a time: a short smoke job (2 scenes, both mask sources) and then the full run depending on it.

### 0.9.5 Scale: S_raw and S_ext (method a, `pm/raw` and `pm/ext`); the item's points, plane and poses
* Per sensor, per mask source, the arms are computed in the frame of that sensor's own stock run at the rung (the run of `eval.voldial_run.run_cell`, with the captures of `eval.s3deasy_stock`): poses = the run's fused poses (rung B: the in-run refined poses, the ones the TSDF and the carve use; P, NP: ground-truth poses); item points `P` = the points of `lift.npz` with the item's lift label, selected by `eval.splat_c_fit.item_points` (the rule of `s3d_common.load_items`: more than 2 mm above the item plane, within 15 cm of their median); plane = the pipeline's own plane of the run (`cloud.npz` n, d) **raised by the item's own support offset**, `d_item = d - dz`, `dz` from `splat_c_fit.dz_of` (the item's `support_local` record: `dish_dz_mm`, else `dz_mm`, else 0) exactly as stage C does, because the foods stand on a plate.
* Per frame: `eval.splat_s3d.s3d_baseline.baseline_row(frame, item, "pm")` (the midterm's `baseline.py`, verbatim): `raw` = (SAM 3D pose scale)^3 x local filled mesh volume; `extent_matched` = (s_ext x pose scale)^3 x local volume, `s_ext = sqrt((h_P / h_M) (L_P / L_M))` with `h_P` the 99th percentile of the item points' height above the plane and `L_P` their long horizontal extent (2nd to 98th percentile / 0.96), `h_M`, `L_M` the same quantities of the mesh samples placed in the world with the quaternion convention that fits the points (`best_conv`). The volume is the FULL scaled mesh (no plane clip), as the midterm.
* **S_ext** = `np.median` over the K frames of `extent_matched` (the midterm's `aggregate(..., "median")`); **S_raw** (A1 (2), read-out) = the median of `raw`. S_raw is reported with the same metrics and is not a candidate of any rule; no blend of it is formed.
* A view with no mesh or a failed `baseline_row` is dropped; an item with fewer than 3 usable meshes has no SAM 3D arm value of any arm (it is listed, counted, and left out of every comparison: the comparisons are paired on the items every compared arm has).

### 0.9.6 S_fuse (method d, `pm/ext/fused_sdf`)
The midterm's `fusion.py` ported with its constants: shared grid in the plane frame of the item plane (`Grid`: pitch 1.5 mm, margin 3 cm around the item points, heights from 0 to the highest item point + 2 cm); each mesh placed in the world (`place_mesh(frame, item, "pm", "ext")`: the pose of the run, the quaternion convention of `best_conv`, extent scaling about the vertex mean by `ext_scale_rel`), then `voxelise_mesh` (re-seated: its xy-centroid on the xy-centroid of the item points, its lowest point on the plane; surface voxelisation at the grid pitch, `fill()`), then the mean of the signed distance fields (`ndimage.distance_transform_edt(occ) - distance_transform_edt(~occ)`) > 0 (`fuse(..., "sdf")`); volume = occupied voxels x pitch^3. At least 2 meshes are needed (the midterm's rule), 3 by 0.9.5.

### 0.9.7 The hull x height-map estimate (method f) and S_mid (method h)
`fusion.py`'s `hull_f10_x_heightmap`, ported with its constants: silhouette carving on the same grid from the frames of the item's mask source with the pose of the run: a voxel centre is projected into every valid frame (`project`, K scaled to 960 px, `z > 0.05`, inside the image); a view carves it when its projection is more than `d = 2` pixels (960-px units) outside the item mask (euclidean distance transform of the complement of the mask); the voxel is removed when carved in at least 2 views and in more than `FRAC = 0.10` of the views that see it (`hull_occ(..., frac=0.10)`); largest connected component; intersected with the extrusion of the LiDAR height map of the item points (`heightmap` with fill radius 1 cm, voxels with height up to the local top + half a voxel, unconstrained where there is no top within 1 cm: `extrude_occ`); volume = occupied voxels x pitch^3. "Valid" frames: normal tracking, non-empty item mask, mask area at least 0.2 x the median mask area over the frames with a non-empty mask (relative part of the midterm's `max(1500, 0.2 x median)`, see 0.9.8). **S_mid** = (S_fuse + f) / 2 in mL (`combine.py`, `h_mean_d_f`); f alone is a no-SAM reference row (with its three blends with plane closing as reference rows); neither is a candidate of the rule.

### 0.9.8 Where the simulated standard capture forces a different setting than the midterm (A1 (3)), each with its reason
1. **Frames**: the midterm's hull used every tracked frame of its two real scans (292 and 207 frames) and its fusion 12 views; the standard capture T0 has 24 frames (K = 12 of them for SAM 3D, all 24 for the hull). `viol >= 2` and `> 0.10 x seen` are kept, so with 24 seen views a voxel needs three carving views. Reason: T0 is the capture under test.
2. **Elevation coverage**: the midterm's views were 51 to 82 degrees ("nothing carves the top", its report 3); T0's are about 50 to 71 degrees plus two near-overhead frames in two of the three scans looked at, and 66 to 83 degrees in the third. Kept as it comes; the height map caps the top as in the midterm.
3. **`A_min`**: the midterm's 8000 px (items filling a real frame) leaves too few frames for most EASY items (an apple is about 8000 px at 960 x 720, a kiwi about 3000); the tiers of 0.9.3 (first value the midterm's, then the plated study's 2500) are my addition. The relative part (0.2 x median) of the hull's valid-frame rule is kept, its absolute floor of 1500 px is dropped for the same reason (items below 1500 px exist).
4. **Support**: the midterm's items stood on the table, ours on a plate: the plane of an item is the pipeline's own item plane (0.9.5). Elevation for frame selection uses +y because the frames are chosen before any pipeline run (the window is 65 degrees wide; the plane tilt of simulated scans is a fraction of a degree).
5. **Poses and points**: the midterm's lift and poses were the raw ARKit frame of a real scan; the pipeline now refines the poses in-run (rung B) and its lift is in that refined frame, so meshes and silhouettes are placed with the run's poses (stage C's "Rref" placement; its effect on the completion was nil), and `P` is the run's own lift of the arm's mask source, per sensor.
6. **Sensor and pointmap**: real LiDAR in the midterm; here the iphone_v2 depth for the pointmap of both sensors (0.9.1), the sensor's own fused points for the scale.
7. **Single item per scene**: the midterm's code excludes the other item (hard-coded ids 1 and 2 and the LiDAR points of the other item); here there is none.
8. **Masks**: the midterm's SAM 3 masks of a real scan are replaced by the two sources of 0.9.2.
9. **Standard capture, not the midterm's 12 evenly spaced frames of a free-hand orbit**: the 12 frames are the `--even` picks over at most 24 frames (21 to 23 passed the elevation window in the scans looked at), so about every second frame.

### 0.9.9 S_hid (stage C completion, raw-crop inputs) and what "unseen volume" means
* **Unseen volume** (the target of the hidden-volume model, in terms of the round-1 budget): U = `hidden + far` of the component budget of the forced-carve run (columns `b2_hidden + b2_far`; the group `unseen` of `eval.voldial_score.GROUPS`, target T1 of `docs/SURFACE_BIAS.md` 0.8): the survivors that lie in the part no camera saw, plus the far-cavity beyond the 4 mm reach of the `hidden` band, signed (carve voxels the truth lacks minus truth voxels the carve removed there), in mL. The hidden-volume model `frac` (`hidden_ml` = `-b2_hidden_model`) stands for it.
* **S_hid** per item and sensor: V_hid = `v_carve` + `hidden_ml` - X, where `v_carve` is the forced-carve volume of the item (round-1 column `v_carve`) and X the SAM 3D estimate of U: for each of the K meshes, extent-scaled as in 0.9.5, rigidly aligned by `s3d_icp.icp` (60 iterations, trim 0.85, scale fixed) to the observed item points of the run, filled (`fill_voxels`), and `eval.splat_c_fit.unseen_x` applied to the item's carve capture (`caps.npz` of the run that produced `v_carve`: run 1 when the stock gate chose the carve, the forced run 2 otherwise): X_view = volume of the carve survivors that lie in a column the shape occupies, below the shape's lowest voxel of that column minus 2 mm, and farther than 4 mm from every observed item point; X = median over the views, clipped to [0, 0.5 x survivors volume] (C.3 of `docs/SPLAT_FUSION.md`, constants 2 mm and 4 mm fixed there). **Do-no-harm fallback** (C.4), thresholds as frozen for the raw-crop condition `R` in `results/splat/frozen_C.json` (not re-fitted here): if the median alignment residual of the item's meshes exceeds 4 mm, or fewer than 2 meshes exist, X := `hidden_ml` (V_hid = `v_carve`); the fallback rate is reported. The inputs are the K = 12 raw frames of the arm (stage C used 3 per item).
* **O_hid for comparison with S_hid**: the like-for-like oracle clips U to [0, 0.5 x survivors], the same clip as X (variant O_hid1c below).

### 0.9.10 Blends, candidates, the selection, and how the verdict is computed
* Blend of an S arm with plane closing of the same scan and sensor: `voldial_r2a.log_blend(plane, S, w)` = exp(w log F(plane) + (1 - w) log F(S)), F(v) = max(v, 1 mL), w the weight on plane closing, w in {0.25, 0.5, 0.75}; plane closing = column `v_plane` ("plane|stock").
* **Candidates of the rule** (16): S_ext, S_fuse, S_mid, S_hid and their blends at the three weights. Not candidates (rows for reference): S_raw, f, the blends of f, the baselines, the ceilings. Changed constants for the rule: 1 for a pure arm, 2 for a blend; distance 0; plan order = S_ext, S_fuse, S_mid, S_hid, then the blends in the same arm order with w = 0.75, 0.5, 0.25.
* **Rule**: `voldial_r2a.loco` with `voldial_score.pick` (tolerance 0.3 points, fewest changed constants), guards G1 and G2 on, as `docs/VOL_DIAL.md` 0.7; G3 (real cells) and G4 are not rejections here (0.6: the real cells select nothing); `stock|stock` is the reference of G2.
* **Verdict (0.6)**: the LOCO-pooled predictions of the procedure minus plane|stock on the same rows (GT masks, rung B, T0): the paired difference of the scores with the category-clustered interval, from the same bootstrap draws (`voldial_r2a.Stats.rep_pred`, `delta`); "signed median within +-2 % under both sensors" read on the pooled LOCO predictions; "with the chain's masks not worse than plane closing by more than 1.0 point": the arm chosen on GT masks (its candidate and weight fixed) applied to the SAM-mask rows, score minus the score of plane|stock on the same rows, point estimate at most 1.0.

### 0.9.11 The ceilings (Q2) as the code will compute them
Rows: `results/voldial/round1/r1_items.csv`, GT masks, stock knob set, the scored DEV rows, both sensors, captures T0, T2, T6, rungs B (primary) and NP (read-out); the budget columns of the FORCED-CARVE run (`b2_*`; for gate-on rows `b2` is run 1). Per item, in mL (budget identity: `b2_total_ml` = `v_carve` - truth = support + top + side + bottom_vis + hidden + neighbour + far + deep + shell + mesh_closing + hidden_model + residual):
* **O_hid1** = `v_carve` - `b2_hidden_model` - (`b2_hidden` + `b2_far`): the carve volume with the hidden-volume model's subtraction replaced by the true unseen volume U (no clip; its error is the sum of the other components).
* **O_hid2** = O_hid1 - `b2_shell` - (`b2_top` + `b2_side` + `b2_bottom_vis`): in addition the shell term replaced by its true value, the net offset of the carved surface on the seen faces; the error that remains is support + neighbour + deep + mesh_closing + residual.
* **O_hid1c**, **O_hid2c**: the same with U clipped to [0, 0.5 x `b2_survivors_ml`] (the clip of S_hid's X).
* **O_plane** = `v_env` - `b2_true_prism_waste_ml`: plane closing with its underside correction (k x footprint x rim height, clamped at 0.5 x envelope) replaced by the true volume under the height field, i.e. the true prism waste of the budget rows (the prism under the true top surface minus the true volume); unclamped. The plane-path budget itself exists only for the one or two items per sensor and capture whose stock gate chose plane closing, so the prism-waste form is used for every item.
* The headline version is O_hid1 / O_hid2 / O_plane without clips; the clipped versions are labelled variants.
* Baselines of the same tables, recomputed from the rows with `voldial_r2a` (`gen_f2`, `gen_blend`): plane|stock, carve|stock, stock|stock, blend|w0.75 (log-blend, weight 0.75 on plane closing, 0.25 on the forced carve; "BL|w0.75" of the planner's text; amendment A7 of `docs/VOL_DIAL.md` is not in the committed file at the time of writing, so the name of the committed table `results/voldial/round2a/tables/grids.csv` defines it). The T0 rows of these four baselines must reproduce the committed `grids.csv` medians (`masks` gt, context T0, populations all and ge20) to 1e-9; a mismatch stops the ceiling.
* Statistics: `voldial_r2a.Cfgs`, `Matrix2`, `Stats` (B = 10 000, seed 20261206, category clusters, same draws for every configuration), `score_summary`, `delta` (paired difference of the score against plane|stock). Tables with and without the six flagged scenes.

### 0.9.12 Every setting and its source (none tuned here; the blend weight is the only fitted quantity, by the rule of 0.7)
| setting | value | source |
|---|---|---|
| K | 12 | A1 (1) |
| frame rule, elevation window, border, view format | `--even` over candidates, 15 to 80 degrees, 12 px, 960 x 720 | `sam3d_real_more.sbatch`, `build_views.py` (tag `archive/pre-cleanup-2026-12-01`) |
| `A_min` tiers | 8000, 2500, 1000, 400, 100 px | midterm default, plated study, my addition (0.9.8 item 3) |
| runner, mode, seed, pointmap | `run_sam3d.py --modes pm`, seed 42, iphone_v2 depth | `splat_s3d_gpu.sbatch`; 0.9.1 |
| scale, aggregation | `baseline_row` extent matching, median over frames | `s3d_baseline.py`, `frame_select.aggregate` |
| fusion grid and rule | 1.5 mm pitch, 3 cm margin, mean-SDF > 0 | `fusion.py` |
| hull | d = 2 px, votes >= 2 and > 0.10 of seen, largest component | `fusion.py` (`DEF_D`, `FRAC`) |
| height map | fill radius 1 cm, extrusion to local top + half a voxel | `fusion.py` |
| method h | (d + f) / 2 | `combine.py` |
| S_hid | 2 mm, 4 mm, clip [0, 0.5 surv], fallback (4 mm, inf, fewer than 2 meshes), ICP 60 iterations trim 0.85 | `docs/SPLAT_FUSION.md` C.3 / C.4, `frozen_C.json` condition R, `splat_c_fit.py`, `s3d_icp.py` |
| blend | w in {0.25, 0.5, 0.75}, log blend, floor 1 mL | planner 0.4, `voldial_r2a.log_blend` |
| selection | tolerance 0.3 points, guards G1 and G2, leave-one-category-out | `docs/VOL_DIAL.md` 0.7 |
| statistics | B = 10 000, seed 20261206, category clusters | `docs/VOL_DIAL.md` 0.4, `eval.voldial_stats` |

### 0.9.13 Cost and plan of the run
Views: 46 scenes x 12 frames x 2 mask sources = 1104, plus 60 for the five late scenes (GT only); at the measured 5.1 s per view and 29 s model load of the plated study (`results/sam3d_plated/RESULTS.md`) that is about 1.7 GPU hours, inside the cap of 4 (A1 (4)); the real cells are in addition and only if the midterm outputs cannot be reused. The four real cells (0.6) belong to the fit stage: the midterm's own 12-frame outputs and the midterm's code path (ported in the same files) are used for the arms that exist on them; whatever cannot be reproduced there is reported as not available; they select nothing. The order: local ceiling (no GPU), CPU view building and the SAM replay on the cluster (job prefix `s3e_`, outputs `$S/s3deasy`), one short GPU smoke job, then the full job depending on it (`--nice=500`, logged in `/home/nate/Thesis/COORDINATION.md` before submission).

## 1. The ceiling (Q2; written by the stage-1 worker, numbers only, no verdict)

Files: `results/s3deasy/ceiling/ceiling.md` (every table: rungs B and NP, T0 / T2 / T6, the 46 DEV scenes and without the six flagged scenes, populations all and 20 mL and above), `ceiling.csv` (the rows behind it), `checks.json` (the exactness checks); code `pipeline/eval/s3deasy_ceiling.py` (reuses `eval.voldial_r2a` and `eval.voldial_stats`: category-clustered percentile intervals, B = 10 000, seed 20261206, the same draws for every configuration), tests `pipeline/tests/test_s3deasy_ceiling.py`. The definitions are those of 0.9.11 (committed before the numbers were computed). Median APE in %, [95 % interval], the score = the worse sensor's median, signed medians in %, `diff` = the paired difference of the scores against plane|stock with its interval. Rows: the scored DEV items of `results/voldial/round1/r1_items.csv`, GT masks, stock knob set.

Checks: the four baselines at T0, rung B, all46, populations all and ge20 reproduce the committed `results/voldial/round2a/tables/grids.csv` (13 columns each) with a maximum absolute difference of 7.1e-15; the budget identity holds in every context (maximum deviation of the error of O_hid1 / O_hid2 from the remaining components 1.2e-13 / 1.1e-13 mL; of the forced-carve run's final volume from `v_carve` 0 mL).

### 1.1 T0 (the standard capture), rung B

**all46, population all: 46 items per sensor (ip, v3b), 46 scenes, 21 categories.**

| config | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | p90 ip / v3b | score minus plane/stock [95 %] | score minus blend/w0.75 [95 %] |
|---|---|---|---|---|---|---|---|
| plane/stock | 7.7 [3.1, 12.1] | 5.8 [3.1, 8.9] | 7.7 [4.1, 12.1] | 0.7 / -0.1 | 30.0 / 27.1 | 0.0 [0.0, 0.0] | 0.7 [-3.3, 2.5] |
| blend/w0.75 | 7.0 [4.4, 14.8] | 6.0 [4.4, 9.9] | 7.0 [4.9, 14.8] | 3.6 / 2.3 | 34.5 / 32.8 | -0.7 [-2.5, 3.3] | 0.0 [0.0, 0.0] |
| stock/stock | 16.1 [10.7, 22.7] | 12.3 [10.4, 16.1] | 16.1 [10.9, 22.7] | 12.7 / 10.5 | 43.4 / 49.5 | 8.4 [3.5, 12.1] | 9.1 [4.4, 11.3] |
| carve/stock | 16.5 [10.9, 23.5] | 12.8 [10.5, 16.3] | 16.5 [10.9, 23.5] | 12.9 / 10.7 | 43.4 / 49.5 | 8.8 [3.8, 13.2] | 9.5 [4.9, 12.2] |
| O_hid1 | 6.0 [4.5, 11.5] | 5.8 [4.1, 8.0] | 6.0 [4.8, 11.5] | 1.4 / -2.0 | 26.0 / 38.3 | -1.6 [-5.5, 3.1] | -0.9 [-8.0, 2.8] |
| O_hid2 | 1.2 [0.4, 2.4] | 2.5 [1.3, 3.8] | 2.5 [1.3, 3.8] | 0.0 / -0.4 | 11.3 / 11.8 | -5.2 [-9.8, -1.4] | -4.5 [-12.5, -2.1] |
| O_plane | 9.2 [6.0, 15.4] | 9.0 [4.0, 11.6] | 9.2 [6.1, 15.4] | -5.8 / -6.7 | 46.0 / 53.1 | 1.5 [-3.1, 6.5] | 2.2 [-4.6, 6.7] |
| O_hid1c | 6.0 [4.5, 11.5] | 5.8 [4.1, 8.0] | 6.0 [4.8, 11.5] | 1.4 / -2.0 | 26.0 / 38.3 | -1.6 [-5.5, 3.1] | -0.9 [-8.0, 2.8] |
| O_hid2c | 1.2 [0.4, 2.4] | 2.5 [1.3, 3.8] | 2.5 [1.3, 3.8] | 0.0 / -0.4 | 11.3 / 11.8 | -5.2 [-9.8, -1.4] | -4.5 [-12.5, -2.1] |

**all46, population ge20: 37 items per sensor (ip, v3b), 37 scenes, 18 categories.**

| config | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | p90 ip / v3b | score minus plane/stock [95 %] | score minus blend/w0.75 [95 %] |
|---|---|---|---|---|---|---|---|
| plane/stock | 5.9 [3.0, 11.2] | 4.7 [2.0, 6.6] | 5.9 [3.1, 11.2] | 0.7 / 0.5 | 29.1 / 23.8 | 0.0 [0.0, 0.0] | 0.0 [-2.6, 2.3] |
| blend/w0.75 | 5.9 [4.3, 10.6] | 4.9 [3.2, 7.2] | 5.9 [4.4, 10.6] | 4.3 / 4.2 | 32.7 / 25.9 | -0.0 [-2.3, 2.6] | 0.0 [0.0, 0.0] |
| stock/stock | 12.9 [10.5, 19.1] | 11.3 [8.2, 15.3] | 12.9 [10.5, 19.1] | 12.9 / 11.3 | 42.8 / 32.5 | 7.0 [3.6, 12.8] | 7.1 [4.6, 11.8] |
| carve/stock | 15.9 [10.9, 20.3] | 11.8 [8.2, 15.9] | 15.9 [10.9, 20.3] | 15.9 / 11.8 | 42.8 / 32.9 | 10.0 [3.8, 13.7] | 10.0 [5.2, 12.4] |
| O_hid1 | 5.0 [3.4, 7.0] | 5.2 [3.8, 7.5] | 5.2 [4.1, 8.0] | 0.9 / -1.9 | 24.5 / 28.7 | -0.7 [-5.1, 2.9] | -0.6 [-5.3, 1.9] |
| O_hid2 | 1.0 [0.2, 1.9] | 1.9 [0.7, 3.2] | 1.9 [0.8, 3.2] | 0.0 / -0.2 | 11.3 / 9.5 | -4.0 [-9.2, -0.7] | -3.9 [-9.7, -1.8] |
| O_plane | 6.8 [5.0, 10.1] | 6.1 [3.6, 10.2] | 6.8 [5.1, 10.6] | -5.5 / -6.1 | 45.6 / 48.4 | 0.9 [-4.2, 5.7] | 0.9 [-4.2, 5.0] |
| O_hid1c | 5.0 [3.4, 7.0] | 5.2 [3.8, 7.5] | 5.2 [4.1, 8.0] | 0.9 / -1.9 | 24.5 / 28.7 | -0.7 [-5.1, 2.9] | -0.6 [-5.3, 1.9] |
| O_hid2c | 1.0 [0.2, 1.9] | 1.9 [0.7, 3.2] | 1.9 [0.8, 3.2] | 0.0 / -0.2 | 11.3 / 9.5 | -4.0 [-9.2, -0.7] | -3.9 [-9.7, -1.8] |

**without6, population all: 40 items per sensor (ip, v3b), 40 scenes, 20 categories.**

| config | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | p90 ip / v3b | score minus plane/stock [95 %] | score minus blend/w0.75 [95 %] |
|---|---|---|---|---|---|---|---|
| plane/stock | 8.1 [3.0, 13.7] | 6.4 [4.1, 9.7] | 8.1 [4.1, 13.7] | 0.5 / -0.7 | 29.3 / 27.1 | 0.0 [0.0, 0.0] | 1.2 [-3.3, 3.4] |
| blend/w0.75 | 7.0 [3.6, 16.1] | 6.3 [4.4, 10.4] | 7.0 [4.5, 16.1] | 2.6 / 1.6 | 34.0 / 32.1 | -1.2 [-3.4, 3.3] | 0.0 [0.0, 0.0] |
| stock/stock | 16.1 [10.2, 23.5] | 12.3 [10.3, 16.1] | 16.1 [10.5, 23.5] | 11.1 / 10.4 | 41.1 / 49.3 | 8.0 [2.0, 11.8] | 9.1 [3.6, 11.3] |
| carve/stock | 16.5 [10.5, 23.8] | 12.9 [10.3, 16.6] | 16.5 [10.9, 23.8] | 11.9 / 10.5 | 41.1 / 49.3 | 8.3 [2.8, 12.8] | 9.5 [4.4, 12.5] |
| O_hid1 | 5.4 [3.9, 7.1] | 4.9 [3.5, 7.1] | 5.4 [4.2, 7.1] | 2.2 / -1.0 | 19.7 / 27.0 | -2.7 [-7.4, 1.2] | -1.6 [-9.8, 0.8] |
| O_hid2 | 0.7 [0.2, 1.9] | 1.8 [0.8, 3.5] | 1.8 [0.8, 3.5] | 0.0 / -0.2 | 9.8 / 11.2 | -6.3 [-11.8, -2.0] | -5.2 [-14.2, -2.4] |
| O_plane | 7.0 [5.1, 11.2] | 6.1 [3.8, 10.4] | 7.0 [5.5, 11.2] | -4.9 / -4.7 | 27.1 / 35.0 | -1.1 [-6.0, 4.2] | 0.1 [-8.1, 4.3] |
| O_hid1c | 5.4 [3.9, 7.1] | 4.9 [3.5, 7.1] | 5.4 [4.2, 7.1] | 2.2 / -1.0 | 19.7 / 27.0 | -2.7 [-7.4, 1.2] | -1.6 [-9.8, 0.8] |
| O_hid2c | 0.7 [0.2, 1.9] | 1.8 [0.8, 3.5] | 1.8 [0.8, 3.5] | 0.0 / -0.2 | 9.8 / 11.2 | -6.3 [-11.8, -2.0] | -5.2 [-14.2, -2.4] |

**without6, population ge20: 31 items per sensor (ip, v3b), 31 scenes, 17 categories.**

| config | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | p90 ip / v3b | score minus plane/stock [95 %] | score minus blend/w0.75 [95 %] |
|---|---|---|---|---|---|---|---|
| plane/stock | 5.9 [2.9, 12.1] | 5.3 [1.9, 8.0] | 5.9 [3.0, 12.1] | 0.6 / 0.3 | 29.1 / 21.6 | 0.0 [0.0, 0.0] | 0.0 [-2.6, 3.6] |
| blend/w0.75 | 5.9 [2.4, 14.2] | 4.9 [3.2, 7.5] | 5.9 [4.2, 14.2] | 2.9 / 3.5 | 31.8 / 21.9 | -0.0 [-3.6, 2.6] | 0.0 [0.0, 0.0] |
| stock/stock | 12.6 [10.1, 19.8] | 11.3 [6.2, 15.7] | 12.6 [10.1, 19.8] | 12.6 / 11.3 | 40.3 / 22.6 | 6.7 [2.0, 12.4] | 6.7 [3.9, 11.8] |
| carve/stock | 15.9 [10.5, 22.7] | 11.8 [8.0, 16.1] | 15.9 [10.5, 22.7] | 15.9 / 11.8 | 40.3 / 23.2 | 10.0 [2.7, 13.7] | 10.0 [4.7, 13.0] |
| O_hid1 | 4.5 [2.3, 5.7] | 4.6 [3.2, 6.2] | 4.6 [3.5, 6.2] | 2.0 / -0.2 | 12.5 / 12.0 | -1.3 [-6.9, 1.5] | -1.2 [-8.7, 0.6] |
| O_hid2 | 0.3 [0.2, 1.3] | 1.3 [0.5, 2.5] | 1.3 [0.5, 2.5] | 0.0 / -0.0 | 4.1 / 7.5 | -4.6 [-11.0, -1.4] | -4.6 [-13.1, -2.0] |
| O_plane | 6.0 [4.0, 7.5] | 3.9 [3.0, 7.7] | 6.0 [4.0, 8.8] | -4.8 / -3.8 | 14.0 / 17.6 | 0.1 [-6.9, 3.2] | 0.2 [-8.1, 3.4] |
| O_hid1c | 4.5 [2.3, 5.7] | 4.6 [3.2, 6.2] | 4.6 [3.5, 6.2] | 2.0 / -0.2 | 12.5 / 12.0 | -1.3 [-6.9, 1.5] | -1.2 [-8.7, 0.6] |
| O_hid2c | 0.3 [0.2, 1.3] | 1.3 [0.5, 2.5] | 1.3 [0.5, 2.5] | 0.0 / -0.0 | 4.1 / 7.5 | -4.6 [-11.0, -1.4] | -4.6 [-13.1, -2.0] |

### 1.2 Score [95 %] of every configuration at every capture and rung (population all)

**all46: 46 items per sensor.** The rows O_* use the truth of the budget rows; rung NP has the same depth for both sensors.

| config | B T0 | B T2 | B T6 | NP T0 | NP T2 | NP T6 |
|---|---|---|---|---|---|---|
| plane/stock | 7.7 [4.1, 12.1] | 7.7 [6.0, 12.0] | 9.5 [7.9, 14.1] | 5.7 [3.3, 8.8] | 6.3 [4.7, 8.7] | 10.0 [4.8, 14.0] |
| blend/w0.75 | 7.0 [4.9, 14.8] | 9.7 [6.6, 13.2] | 9.1 [7.3, 12.6] | 4.7 [2.9, 9.5] | 5.8 [3.9, 8.0] | 8.3 [4.7, 10.9] |
| stock/stock | 16.1 [10.9, 22.7] | 13.2 [8.9, 21.7] | 10.7 [7.9, 16.9] | 9.4 [6.7, 17.4] | 6.6 [5.2, 7.9] | 6.6 [5.4, 8.3] |
| carve/stock | 16.5 [10.9, 23.5] | 13.6 [9.6, 21.7] | 15.3 [10.2, 21.1] | 9.4 [6.7, 17.4] | 6.6 [5.2, 7.9] | 6.6 [5.4, 8.3] |
| O_hid1 | 6.0 [4.8, 11.5] | 14.1 [8.1, 23.9] | 17.5 [12.6, 31.3] | 2.4 [1.8, 4.2] | 3.8 [2.6, 8.2] | 4.3 [2.9, 8.3] |
| O_hid2 | 2.5 [1.3, 3.8] | 5.3 [3.1, 7.8] | 7.6 [5.3, 12.3] | 0.7 [0.4, 1.4] | 0.9 [0.4, 1.9] | 0.9 [0.3, 1.9] |
| O_plane | 9.2 [6.1, 15.4] | 12.3 [10.2, 19.3] | 21.5 [15.7, 25.8] | 6.1 [5.0, 7.8] | 11.5 [7.3, 14.2] | 19.5 [17.4, 23.0] |
| O_hid1c | 6.0 [4.8, 11.5] | 14.1 [8.1, 23.9] | 18.2 [12.6, 31.3] | 2.4 [1.8, 4.2] | 3.8 [2.6, 8.2] | 4.3 [2.9, 8.3] |
| O_hid2c | 2.5 [1.3, 3.8] | 5.3 [3.1, 7.8] | 8.2 [5.3, 13.8] | 0.7 [0.4, 1.4] | 0.9 [0.4, 1.9] | 0.9 [0.3, 1.9] |

**without6: 40 items per sensor.** The rows O_* use the truth of the budget rows; rung NP has the same depth for both sensors.

| config | B T0 | B T2 | B T6 | NP T0 | NP T2 | NP T6 |
|---|---|---|---|---|---|---|
| plane/stock | 8.1 [4.1, 13.7] | 7.7 [6.0, 12.1] | 9.5 [7.9, 13.9] | 6.8 [3.3, 11.0] | 6.3 [4.8, 8.8] | 10.0 [6.1, 13.8] |
| blend/w0.75 | 7.0 [4.5, 16.1] | 10.6 [6.8, 13.7] | 9.1 [7.6, 12.6] | 4.8 [3.5, 11.3] | 6.1 [3.5, 8.2] | 8.3 [4.7, 10.8] |
| stock/stock | 16.1 [10.5, 23.5] | 14.0 [11.3, 22.2] | 11.9 [8.1, 19.3] | 9.3 [6.6, 18.8] | 6.6 [5.0, 10.0] | 6.9 [5.4, 9.2] |
| carve/stock | 16.5 [10.9, 23.8] | 14.0 [11.3, 22.2] | 15.3 [9.8, 27.2] | 9.3 [6.6, 18.8] | 6.6 [5.0, 10.0] | 6.9 [5.4, 9.2] |
| O_hid1 | 5.4 [4.2, 7.1] | 9.1 [7.6, 21.0] | 15.4 [10.2, 33.1] | 2.2 [1.6, 3.3] | 3.5 [2.2, 4.5] | 3.6 [2.8, 4.8] |
| O_hid2 | 1.8 [0.8, 3.5] | 4.5 [3.0, 7.2] | 7.1 [3.7, 8.9] | 0.6 [0.3, 1.1] | 0.6 [0.2, 1.9] | 0.7 [0.2, 1.7] |
| O_plane | 7.0 [5.5, 11.2] | 11.5 [9.6, 14.4] | 19.1 [14.5, 22.2] | 5.7 [3.9, 6.8] | 10.7 [6.5, 13.6] | 18.6 [13.5, 21.4] |
| O_hid1c | 5.4 [4.2, 7.1] | 9.1 [7.6, 21.0] | 16.4 [10.2, 33.1] | 2.2 [1.6, 3.3] | 3.5 [2.2, 4.5] | 3.6 [2.8, 4.8] |
| O_hid2c | 1.8 [0.8, 3.5] | 5.0 [3.0, 7.2] | 7.2 [4.1, 12.3] | 0.6 [0.3, 1.1] | 0.6 [0.2, 1.9] | 0.7 [0.2, 1.7] |

### 1.3 What the numbers are (read off the tables above; no verdict)

* all46, all, T0: at rung B plane|stock scores 7.7 [4.1, 12.1], blend|w0.75 7.0 [4.9, 14.8], carve|stock 16.5 [10.9, 23.5]; O_hid1 6.0 [4.8, 11.5] (diff -1.6 [-5.5, 3.1]), O_hid2 2.5 [1.3, 3.8] (diff -5.2 [-9.8, -1.4]), O_plane 9.2 [6.1, 15.4] (diff 1.5 [-3.1, 6.5]); at rung NP plane|stock 5.7 [3.3, 8.8], O_hid1 2.4 [1.8, 4.2] (diff -3.2 [-6.7, 0.1]), O_hid2 0.7 [0.4, 1.4] (diff -5.0 [-8.3, -2.1]); n = 46 items per sensor.
* all46, ge20, T0: at rung B plane|stock scores 5.9 [3.1, 11.2], blend|w0.75 5.9 [4.4, 10.6], carve|stock 15.9 [10.9, 20.3]; O_hid1 5.2 [4.1, 8.0] (diff -0.7 [-5.1, 2.9]), O_hid2 1.9 [0.8, 3.2] (diff -4.0 [-9.2, -0.7]), O_plane 6.8 [5.1, 10.6] (diff 0.9 [-4.2, 5.7]); at rung NP plane|stock 5.1 [2.7, 8.8], O_hid1 2.3 [1.7, 2.7] (diff -2.8 [-6.9, -0.3]), O_hid2 0.6 [0.3, 1.8] (diff -4.5 [-8.5, -1.8]); n = 37 items per sensor.
* without6, all, T0: at rung B plane|stock scores 8.1 [4.1, 13.7], blend|w0.75 7.0 [4.5, 16.1], carve|stock 16.5 [10.9, 23.8]; O_hid1 5.4 [4.2, 7.1] (diff -2.7 [-7.4, 1.2]), O_hid2 1.8 [0.8, 3.5] (diff -6.3 [-11.8, -2.0]), O_plane 7.0 [5.5, 11.2] (diff -1.1 [-6.0, 4.2]); at rung NP plane|stock 6.8 [3.3, 11.0], O_hid1 2.2 [1.6, 3.3] (diff -4.6 [-8.8, -0.9]), O_hid2 0.6 [0.3, 1.1] (diff -6.2 [-10.4, -2.6]); n = 40 items per sensor.
* without6, ge20, T0: at rung B plane|stock scores 5.9 [3.0, 12.1], blend|w0.75 5.9 [4.2, 14.2], carve|stock 15.9 [10.5, 22.7]; O_hid1 4.6 [3.5, 6.2] (diff -1.3 [-6.9, 1.5]), O_hid2 1.3 [0.5, 2.5] (diff -4.6 [-11.0, -1.4]), O_plane 6.0 [4.0, 8.8] (diff 0.1 [-6.9, 3.2]); at rung NP plane|stock 6.8 [2.7, 10.7], O_hid1 2.1 [1.5, 2.5] (diff -4.7 [-8.9, -0.9]), O_hid2 0.4 [0.2, 0.9] (diff -6.4 [-10.4, -2.2]); n = 31 items per sensor.
