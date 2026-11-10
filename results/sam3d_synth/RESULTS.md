# SAM 3D and the volume fits on the synthetic pilot (exact GT)

> **Two versions.** Everything below down to `## Caveats` is **v1** (kept for comparison). The red-team of v1 and the re-run are in the section **v2 (after adapter fix)** at the end; where v2 contradicts a v1 statement (the 1-5 % lift claim, 'oracle labelling needed', sigma_hat, sinking meshes) trust v2.

All tables are generated: `tables.md` (every table, incl. per split, plate/bowl, per visible_surface_frac tercile, per source, train sanity, auto gate, sigma). Rows: `rows_*.json`. Figures: `fig_*.png`.
Code: `pipeline/eval/sam3d_synth_{prep,eval,report}.py`, `scripts/bouchet/sam3d_synth.sbatch`; small edits to `sam3d_real/build_views.py` (--min-area, --nbr-px, --key-by-id) and `sam3d_test/run_sam3d.py` (--modes, --shard).

## Setup (what was and was not run)
- Data: NutritionVerse-3D pilot, 240 train / 30 val / 20 test scenes (10 novel not used). Eval set = **val+test, 50 scenes, 132 items** (130 with SAM 3D). Refit fitted on all 240 train scenes (envelope_refit definition, from gt.json). SAM 3D itself was run on val+test only (6 of the 12 views per item evaluated, pm mode, GPU jobs 32741719 / 32750311 on h100/h200); train is used for the refit and as an envelope sanity check.
- Adapter: GT instance masks (downscaled to 960x720) drive everything; SAM 3D inputs are the real-eval `build_views.py` views (12 per item, elev 15-85). SAM 3D scale = the real eval's `pm` + extent matching (`baseline_row`), then `analyze_real.icp`.
- **Deviation from run_meal (important):** the pipeline's own mask lift labelled only 1-5 % of an item's fused points on these 12-view, pose-noisy scans (envelope 0.1-6 mL for 60 mL items), so points are labelled by nearest GT surface point within 8 mm (4 mm lost ~20 % of the envelope; 8 and 12 mm agree) and all 12 views are fused at LiDAR confidence >= 1 (run_meal: every 2nd frame, conf 2 -> ~15 % of the visible surface). Fuse, plane fit, label crop and prism are run_meal's. Support = GT container top surface (oracle, removes container-registration error). The lift problem is a finding by itself: **the stock lift does not work on 12-view synth scans**.
- Variants. A = `git HEAD` foodscan (`$PROJ/s3d_repoA`). B1 = HEAD + pinned working-tree `fuse.py` md5 `a5c22b71c52f00fbb1ee02b718325932` (half-pixel fix) and `volume.py` md5 `fba158767b980c2baeab9c18512e22b9` (adaptive carve: min_votes max(2, 0.05 n), floor 1 mm). An earlier pin B0 (`volume.py` a962f01459b53e6447d7989eb95c9354, margin 2 mm, min_votes 1) was run at 4 mm labelling only; its rows were dropped as not comparable (at 4 mm, fixed margin 1-6 mm: median signed -36 to -19 %, i.e. worse than B1). auto = foodscan.volume.auto_carve gate + carve at margin max(1 mm, k sigma_hat), plane envelope on fallback; flat plane at the support height under each item (carving assumes a flat support; bowls are approximate).
- Noise: pilot LiDAR per-ray sigma (observed - clean render, conf >= 1) median **2.6 mm** (1.3-3.9 mm by scene, 'hard' preset) = already the realistic regime, so no extra noise was injected. foodscan's sigma_hat from plane residuals reads **5.3 mm median, 2.0x the true value** (Spearman 0.28, 290 scenes), so the adaptive margin is ~2x too wide for this noise model.
- Fitted plane vs exact gt plane: A median offset +0.72 mm (|offset| 2.1 mm), B1 -0.31 mm (|offset| 2.0 mm); tilt 0.4 deg. The half-pixel fix moves the offset by ~1 mm but the per-scene scatter (2 mm) dominates.

## Refit factor vs 1.28 (train, weighted GT envelope / true volume)
all **1.252** (median 1.209); single 1.435 (median 1.278), pile 1.498, piece 0.975, topping 4.93, leaves 17.2; plate 1.243, bowl 1.265. The global value is close to 1.28; per kind the table value 1.28 is right only as a median for `single` (weighted 1.44 because large ratios dominate).

## Volume (val+test, signed % vs true volume; n = 132; plane = envelope)
| estimator | median APE | mean APE | median signed | total bias | median signed vs GT height map |
|---|---|---|---|---|---|
| GT ideal height map (the plane closing itself) | 17.0 | 188 | +15.4 | +17.9 | 0 |
| plane envelope (A) | 41.5 | 125 | -13.3 | -11.2 | -30.0 |
| plane / 1.28 (A) | 47.0 | 105 | -32.3 | -30.6 | -45.3 |
| plane / refit 1.25 (A) | 45.8 | 106 | -30.7 | -29.1 | -44.1 |
| auto k=0.5 (B1) | 27.3 | 104 | -10.9 | -11.0 | -34.9 |
| auto k=0.75 | 26.3 | 106 | -8.5 | -8.4 | -31.0 |
| auto k=1.0 | 27.4 | 108 | -7.1 | -6.8 | -30.1 |
| auto k=1.5 | 25.9 | 109 | -5.6 | -5.4 | -28.2 |
| carve fixed 1 / 2 / 4 / 6 mm (B1) | 30.1 / 27.8 / 26.0 / 25.6 | 96-105 | -19.1 / -15.6 / -9.0 / -7.0 | -16 ... -5.5 | -40 ... -30 |
| SAM 3D extent-scaled (130) | 49.3 | 75 | -36.6 | -44.9 | -63.0 |
| hybrid TSDF top + SAM underside (130) | 40.7 | 87 | -21.6 | -25.4 | -39.5 |

The mean APEs of 100+ % are the `leaves` (15x) and `topping` (3.5x) kinds, where dividing by 1.28 is wrong. Excluding them (n = 114): plane 31.9 / 47.9 (median APE / mean APE), plane/1.28 43.4 / 49.1, plane/refit 42.1 / 48.6, **auto k=1.0 21.2 / 32.9 (signed -13.8, total -11.1)**, k=1.5 21.6 / 32.7 (-11.4), SAM 3D 46.6 / 48.0 (-42.7), hybrid 37.6 / 43.7. Plate vs bowl, val vs test, and train sanity (849 items, auto k=1.0: median APE 32.4 vs plane/1.28 46.6) are in `tables.md`.
My own hull + free-space carving (`own carving`) is a naive implementation and overshoots +100 %; ignore it. The ellipsoid completion volume is unusable on fused data of mixed quality (median +110 %).

## Where the error sits (visible top vs hidden underside)
- Underside closing alone (GT height map vs truth): median +16 %, total +18 % (mean +185 % from leaves/topping). This is what 1.28 / refit tries to remove, and it is right on average (refit 1.25).
- But the plane envelope measured by the pipeline is median **-30 % below the exact GT height map** of the same item (visible-side error: TSDF coverage of 12 pilot views, pose noise, fattening/dropout, items partly below the container surface). Dividing by 1.28 on top gives -32 % median signed. So here the 1.28 / refit correction makes the typical item worse (median APE 41.5 -> 47.0), because the underestimate from the top surface is larger than the closing overshoot; it only helps items whose envelope is complete.
- Adaptive carving fixes about half of this on median APE (41.5 -> 26-27) because it removes the undercut on the items whose top is well observed; its signed bias is still -6 to -14 % (not the +6 to +10 % seen on MF3D), the mean APE is similar to plane/1.28 because leaves/topping items inflate both. Bias shrinks monotonically with larger margin (k 0.5 -> 1.5: -10.9 -> -5.6) because carving does not over-erode here; sigma_hat is 2x the true sigma, so the effective margin is ~2k.
- Auto gate: 18 % of items (14 % of scenes) fell back to plane (too few views / azimuth gap / sigma outside 0.3-8 mm).
- Number of views: with 4 views the envelope is -72 % signed (87 items), 1 view leaves no labelled item points (nearest-GT labelling needs overlap), so the 1-vs-4-vs-12 question can only be answered as "4 -> 12 views: -72 % -> -13 %" on this pilot.

## SAM 3D vs GT geometry (median [mean] over items, n = 131)
| reconstruction | Chamfer mm | F@3mm | hidden-pt dist mm | hidden within 3 mm | contact-pt mm | visible-rest mm |
|---|---|---|---|---|---|---|
| TSDF envelope (no completion) | 4.05 [4.64] | 0.54 | **3.85** [4.79] | 0.44 | 3.44 | 2.10 |
| envelope + ellipsoid completion | 10.15 [15.55] | 0.22 | 5.23 [6.25] | 0.28 | 4.70 | 3.06 |
| SAM 3D (ext, ICP) | 5.99 [6.16] | 0.37 | 8.75 [9.50] | 0.17 | 11.26 | 3.61 |
| hybrid (TSDF top + SAM underside) | 4.35 [4.68] | 0.53 | 5.95 [6.74] | 0.31 | 6.66 | 2.14 |
- SAM 3D is **not better than the flat envelope on the underside** (8.8 vs 3.9 mm to the hidden GT points): its bottoms are shrunk/misplaced (see `fig_*bowl.png`, rice disc: SAM 3D mesh floats and is too small), contact points 11 mm away. The envelope's flat bottom is a good underside for the mostly flat-bottomed pilot items (rice, toast, cucumber slices). The hybrid (SAM underside) is worse than the envelope's, so completion with SAM 3D does not pay here; the ellipsoid completion is worse than no completion.
- SAM 3D volume (extent-scaled) is biased -37 % median (total -45 %): ICP/extent scale uses the labelled item points, which under-cover the item (see above) and in plates the plate floor inflates heights. Raw pose scale: -44 % median. Mean signed ~0 hides a wide spread (mean APE 75 %).
- visible_surface_frac: SAM 3D hidden-point error falls as the visible fraction rises (Spearman -0.31, p < 0.001); envelope hidden error and both volume APEs are flat (|rho| <= 0.16). The env/1.28 signed error goes from -41 % (low tercile) to -6 % (high tercile): the less is visible, the more the top-only envelope under-counts, while the 1.28 closing is unrelated to it.
- Plate vs bowl: plate env/1.28 median APE 42 vs bowl 60; SAM 3D 46 vs 55; SAM 3D hidden error 7.7 vs 10.3 mm. Bowls are worse for everything (flat-plane approximation of a curved floor, deeper occlusion).

## Figures
`fig_s000253_i2_bowl.png`, `fig_s000274_i1_bowl.png`, `fig_s000279_i1_bowl.png`, `fig_s000261_i1_plate.png`, `fig_s000273_i1_plate.png`, `fig_s000278_i2_plate.png`: top row side slice (GT grey vs SAM 3D / envelope / envelope+ellipsoid / hybrid), bottom row plan view of the hidden GT points coloured by distance to each reconstruction (0-10 mm). `fig_summary.png`: signed volume error vs visible_surface_frac and the hidden-point error histograms.

## Caveats
n = 132 items / 50 scenes (val+test), many from few asset types (white rice, cucumber, toast, steak); SAM 3D on 6 views per item. Several NV3D meshes (cucumber, steak) interpenetrate the container/table in the pilot (volume_above_container < volume; truth includes the buried part), which no surface method can see. Pose noise of the hard preset, GT labels (not the lift), oracle support and conf >= 1 all favour the pipeline relative to real use, yet the visible-side error is still -30 %; synthetic-to-real transfer is unproven (real scans have 100+ frames; the real-scan sweet potato / kiwi envelopes were +8 to +35 % over, not under). The carve/fuse numbers refer to pinned snapshots that mf3d may have changed since. Jobs: prep 32739160 (S root, views), 32749545, 32754251 (A8), 32754337/8 (B1); SAM 3D GPU 32741719, 32750311; evals 32751740-57 (superseded 4 mm), A8/B18 eval arrays 3275425x-3275434x.


---

## v2 (after adapter fix)

Red-team of v1 (what was wrong, what was not) and a re-run of val+test (50 scenes, 132 items) with the **stock lift** (`foodscan.labels.lift_for_meal` on the GT masks, exactly run_meal's call: repair, cos weights) and the **oracle support registered into the pipeline frame**. Tables: `v2/tables_v2.md` (v2 and v1 side by side on the same 132 items, plus plate/bowl, excluding leaves/topping), rows `v2/rows_{A,B1}_*.json`; code `sam3d_synth_report_v2.py`, `--lift stock|gt`, `--no-register` flags in `sam3d_synth_prep.py`. Variants as in v1 (A = `s3d_repoA` git HEAD, B1 = `s3d_repoB1`, pinned fuse/volume md5 unchanged). Jobs: prep 32756667-76 (A), 32756677-81 (B1), evals 32756750-69 (A with SAM 3D, 6 views; B1 no SAM). Not re-run: train-set sanity table (refit factor is GT-only, unchanged: 1.25), SAM 3D inference (v1 outputs reused; they do not depend on the lift).

### 1. The "stock lift labels 1-5 %" claim: not reproducible, not a camera bug
- Conventions are right. Unprojecting the clean depth (z-depth, K_depth, exported c2w with the ARKit->OpenCV flip) lands 0.8-1.5 mm (median NN) from the GT surface in the first frames (reading the depth as ray distance instead gives 11-28 mm, so z-depth is right); GT surface points visible in a frame fall on their own mask id 85-99 % of the time for the big items (K_rgb, native 1920x1440 mask; the 960x720 NEAREST downscale is consistent).
- The exported poses drift by design (`pose_noise`: 2.7 mm/step, momentum 0.75, 5-10 mm jumps with p 0.05): later frames sit 5-8 mm off the GT frame, the fused cloud sits median 13 mm (up to 21 mm, 1.6 deg) from the GT frame, and the fused points are median 4-5 mm from the GT surface.
- Stock lift on those clouds: recall of fused points near each GT item 93-99 % (tiny items 40-85 %), precision 67-93 % (lower where touching wedge items share a boundary), for depth_tol 1-4 cm and conf >= 1 or 2. `run_meal.run` end to end on 6 val scenes: recall 0.93-0.99. I could not find the run that produced 1-5 %; it was not this lift.
- Real adapter defects, both fixed: (a) the oracle label (nearest GT point within 4-8 mm) throws away the ~14 % of fused points that the pose drift put > 8 mm from GT, so it under-labelled instead of replacing a broken lift; (b) `gt_support` put the GT container surface in the GT frame while the fused cloud is in the drifted frame (median 13 mm off), so support heights were read at the wrong xy (worst for bowls). On 12 scenes the envelope / GT height map went 0.76 (v1) -> 0.79 (register) -> 0.81 (stock lift) -> 0.84 (both); oatmeal in a bowl went 37 -> 199 mL against a GT 200.
- **But on all 132 items v1 and v2 agree**: plane envelope median signed -13.3 % (v1) vs -11.1 % (v2), envelope / GT height map 0.70 vs 0.70. The adapter was not what made the pipeline low.

### 2. Where the -30 % vs the GT height map goes (133 items, v2 A, summed volumes)
Pipeline prism = 67.5 % of the GT height map (23.7 L). **-21.2 %**: GT footprint cells (2 mm) without a fused point labelled as that item; of that volume 39 % have a fused point at the right height that the lift labelled background/another item (touching wedge items: corn 165 of 167 mL lost, scrambled eggs 175 of 182), 47 % were seen by the clean depth in >= 1 view but have no fused point in that cell (TSDF fusion of drifting poses), 7 % never visible, 7 % LiDAR no-return. **-3.3 %**: height bias on covered cells (median -0.8 mm). +1.5 % fused-only cells. About -8 %: mesh-prism closing/holes vs the raster. Where the footprint is covered the envelope is within 1-5 % of the GT height map (white rice 277 vs 280, cereal 298 vs 303, brown rice 273 vs 284). GT volume is sound: 523 of 526 NV3D meshes are watertight with volume = mesh volume (3 non-watertight use the reference mass/density volume); procedural items are exact. Sinking does not enter the envelope gap (GT envelope is clipped at the support) but it hides volume from every surface method (see 3).

### 3. Meshes sinking into the container (pilot, 999 items, GT surface points vs the GT container top surface, exact frame)
43 % of items have p99 depth > 3 mm below the container top; 20 % have >= 20 % of their surface points below it; max depth median 3.8 mm, p90 28 mm, max 114 mm (lasagna). 256 items (26 %) have points > 1 mm below the *table plane*, up to 68 mm. By source: nv3d 75 % (> 3 mm), procedural_piece 12 %, leaves 2 %, toppings 0 %. Worst assets (p99 below the container): rib 60 mm, steak 53, lamb-shank 51, plain-toast 39, lasagna 38, cucumber-piece (n 73) 27, chicken-leg 22, chicken-wing 16, toast-with-jam (n 123) 9. val+test: 29 % of items have >= 5 % of points below, 9 % >= 20 %.
**Cause (root, with evidence): the CoACD collision hulls of Y-up OBJ assets are stored in raw OBJ axes but used as if they were in Blender's Z-up frame.** `pipeline/synth/collision.py:25-31` `to_blender` converts only `fmt == "gltf"` (docstring :27 says OBJ is imported 1:1, true only for Z-up sources); `decompose` (:34-44) and `ensure` (:47-55) do not know `up_axis`. All NV3D OBJs have `up_axis` None -> "Y" (`spec.py:172`, `spec_hard.py:1292`), so `render.py:218-220` imports them Y-up -> Z-up (x, -z, y) and `mpm.load_local` (`mpm.py:133`) agrees, but `mpm.settle` (`mpm.py:620-624`, hull particles from `it["collision"]`) and the Bullet path (`render.py:2242-2250`, `compound_collider`) use the raw hull. The settled pose therefore rests a 90-degree-rotated body; the rendered mesh hangs through the dish/table. Check on the 54 val/test NV3D items with a collision file and a settled `matrix_world`: min-z of the rendered mesh minus min-z of the hull converted with (x, -z, y) = 0.001 mm median (|diff| > 3 mm: 0 %); against the raw hull: median -2.0 mm, p10 -15.7, p90 +3.9, 44 % lower by > 3 mm. Not the MPM/Bullet fallback, not a mass rescale (the scale is read at run time). **Fix (not applied):** pass `asset.get("up_axis", "Y")` into `decompose`/`ensure` (also `batch.py:227`) and make `to_blender` convert when `fmt == "gltf" or (fmt == "obj" and up_axis != "Z")`; the cache is keyed by asset id only, so version the cache path (or delete `data/synth/collision/nv3d_*`), regenerate the ~105 NV3D collision files, then re-render. Until then NV3D items in nvpilot are mis-seated by up to 5-10 cm; the GT (mesh, volume, masks) stays internally exact.

### 4. sigma_hat 5.1 mm vs true 2.8 mm (50 scenes; 1.9x): expected, not an estimator bug
`depth_noise_sigma` takes the spread about ZERO of (observed - predicted depth to the fitted plane), so any per-view misregistration counts. On 12 scenes: sigma_hat 5.9 mm; the same estimator on the **noise-free clean depth** with the same poses and plane already gives 4.8 mm (5.5 mm with the exact table plane), i.e. the drifting exported poses alone explain it (4.8^2 + 2.3^2 ~ 5.3^2); removing the per-view median offset gives 3.3 mm (true 2.3). Band is +-2 cm of the plane, so plate-rim/food leakage is not needed to get 2x. Matches the mf3d note that the estimator is a misregistration estimate and k was calibrated against it.

### v2 volume table (val+test, n = 132, signed % vs true volume; full tables in `v2/tables_v2.md`)
| estimator | v2 median APE | v1 | v2 median signed | v1 | v2 total bias | v1 | v2 signed vs GT height map |
|---|---|---|---|---|---|---|---|
| plane envelope (A) | 41.4 | 41.5 | -11.1 | -13.3 | -11.2 | -11.2 | -29.8 |
| plane / 1.28 (A) | 48.7 | 47.0 | -30.5 | -32.3 | -30.6 | -30.6 | -45.2 |
| plane / refit 1.25 (A) | 48.0 | 45.8 | -29.0 | -30.7 | -29.1 | -29.1 | -44.0 |
| auto k=0.5 (B1) | 28.8 | 27.3 | -15.4 | -10.9 | -13.3 | -11.0 | -35.8 |
| auto k=1.0 (B1) | 26.1 | 27.4 | -11.9 | -7.1 | -9.1 | -6.8 | -34.7 |
| auto k=1.5 (B1) | 25.8 | 25.9 | -9.6 | -5.6 | -7.7 | -5.4 | -33.1 |
| SAM 3D extent-scaled (130) | 54.0 | 49.3 | -44.4 | -36.6 | -48.0 | -44.9 | -64.4 |
| hybrid TSDF top + SAM underside (130) | 40.5 | 40.7 | -25.6 | -21.6 | -28.4 | -25.4 | -43.5 |
Excluding leaves/topping (n = 114): plane 32.7 / plane/1.28 44.4 / auto k=1.0 18.9 (signed -16.0, v1 21.2 / -13.8) median APE. Auto gate fell back on 13 % of items (v1 18 %).

### Do the v1 conclusions survive?
- "1.28 makes typical items worse": **survives** (median APE 41.4 -> 48.7; excluding leaves/topping 32.7 -> 44.4; signed -11 -> -31 %). It is the top-surface under-count (above), not the adapter, and the oracle-vs-stock choice does not change it. The -30 % is a pipeline/sensor-sim property on 12 drifting views (lift label loss at touching items, TSDF loss under drift), not a synth-only artifact of oracle labelling, but it is unproven on real scans (v1 caveat stands).
- "SAM 3D underside worse than the envelope": **survives** (hidden-point distance median env 4.0 mm vs SAM 9.2 mm, hybrid 6.1, ellipsoid 5.1; v1 3.9 / 8.8 / 6.0 / 5.2; SAM volume median APE 54 %). SAM inputs are unchanged, so this is a check of the evaluation, not new evidence about SAM.
- "auto carve best median": **survives** (median APE 25.8-28.8 vs 41-49 for plane variants; 18.9 excluding leaves/topping), but its signed bias is more negative than v1 stated (-9.6 to -15.4 % vs -5.6 to -10.9 %): the registered support removes a small positive offset v1 had.
- Withdrawn from v1: "the stock lift does not work on 12-view synth scans" and "sigma_hat is 2x too wide for this noise model" (it is the pose drift, which the estimator is meant to see); the sinking-mesh caveat is much larger than "some cucumber/steak" and is a synth-pipeline bug (3).


---

## v3 (fixed physics, nvpilot_v3)

Same 50 val+test scene ids re-rendered with the physics fixes (rigid bodies lifted out of the dish/table heightfield in MPM). Same harness and estimators as v2 (repoA = git-HEAD foodscan with SAM 3D; repoB1 = pinned fuse/volume with auto carve; SAM 3D re-run on 1655 of 1706 v3 views, so 111 of 116 items have SAM columns). Items are matched on (scene id, item id) and kept when both v2 and v3 pass the filter (true volume > 1 mL, on the container): **n = 116** (v2's own 132-item table is not directly comparable). Full tables: `v3/tables_v3.md`; rows `v3/rows_*`; script `pipeline/eval/sam3d_synth_report_v3.py`; footprint diag `v3/diag_{A,B1,G}.json`; leakage `v3/leakage/`.
**Refit factor (final, all 240 train scenes, 816 items, gt.json envelope definition): all 1.360 weighted (median 1.497); provisional 1.403 was 245 items of 64 scenes; v2 was 1.252 (440 items).** Per kind (weighted / median): single 1.737 / 1.693 (n 301), pile 1.625 / 1.569 (141), piece 0.970 / 0.941 (269), topping 4.531 / 4.372 (61), leaves 14.203 / 11.355 (44); plate 1.414, bowl 1.281. Render 32768214 finished 240/240, no failed tasks; refit is GT-only so no train envelopes were needed (`v3/refit_train.json`). Applied to val+test, pre-underside-v1 (B2) plane envelope (`rows_B2_*`, n = 142 items, gt > 1 mL, on container; not the 116-item v2-matched set): plane/1.360 median APE 44.5, mean 97.7, median signed -30.2, total -31.7 (plain plane 36.8 / 117.9 / -5.1 / -7.2; /1.28 41.0 / -25.9; /1.252 39.7 / -24.2; /1.403 45.8 / -32.4). Excluding leaves/topping (n = 120): /1.360 38.1 / -35.1 vs plain plane 29.0 / -11.8. The larger factor makes typical items worse, same conclusion as before.

### v3 volume table (n = 116, signed % vs true volume) and delta vs v2 (same items)
| estimator | v3 median APE | v3 mean APE | v3 median signed | v3 total bias | v2 median APE | v2 median signed | d median APE | d median signed |
|---|---|---|---|---|---|---|---|---|
| plane envelope (A) | 36.9 | 120.9 | -8.2 | -10.7 | 43.1 | -14.3 | -6.2 | +6.1 |
| plane / 1.28 (A) | 43.5 | 103.8 | -28.3 | -30.2 | 51.7 | -33.1 | -8.2 | +4.8 |
| plane / refit 1.403 (A, provisional) | 48.5 | 99.5 | -34.6 | -36.3 | 50.6 (1.252) | -31.6 | -2.1 | -3.0 |
| auto k=0.5 (B1) | 37.1 | 102.2 | -21.7 | -19.7 | 31.2 | -17.0 | +5.9 | -4.7 |
| auto k=1.0 (B1) | 30.9 | 108.0 | -13.1 | -14.4 | 27.7 | -12.6 | +3.1 | -0.5 |
| auto k=1.5 (B1) | 28.0 | 110.2 | -9.3 | -11.4 | 27.2 | -11.1 | +0.7 | +1.7 |
| SAM 3D extent-scaled (111) | 47.9 | 61.0 | -39.7 | -35.9 | 55.0 | -43.8 | -7.1 | +4.1 |
| hybrid TSDF top + SAM underside (111) | 40.7 | 65.9 | -15.7 | -19.0 | 41.5 | -25.2 | -0.8 | +9.5 |
| GT ideal height map | 12.8 | 147.1 | +0.2 | +16.7 | 12.8 | +4.9 | -0.1 | -4.7 |

Excluding leaves/topping (n = 100): plane 28.1 / plane/1.28 38.1 / auto k=1.0 24.8 / k=1.5 24.6 median APE (v2: 34.9 / 47.1 / 23.2 / 22.5). The plane-based estimators improve (the sunk-mesh bug no longer hides items, plane/GT height map 0.72 -> 0.74), the auto carve does not (+1 to +6 points) and its signed bias stays at -9 to -22 %. **The auto gate fell back to plane on 35 % of v3 items (v2: 13 %)**, not yet investigated. "1.28 and the refit make typical items worse" survives (43.5-48.5 vs 36.9 for the plain plane).

### v3 with 12 mm gate (repoB2)
Re-run of the B1 auto-carve eval with the mf3d session's working-tree `pipeline/foodscan/` (whole directory) and `data/density/bulk_density.csv` copied over `s3d_repoB1` -> `$PROJ/s3d_repoB2` (B1 untouched). Code delta that matters here: `auto_carve` sigma_range upper bound 0.008 -> 0.012 (volume.py md5 fee22ff4e2118e5dba8d36f58d571a17; B1 fba158767b980c2baeab9c18512e22b9; the only other volume.py change is an occupancy-grid padding refactor). `git diff --stat` of foodscan + bulk_density.csv vs HEAD: 11 files, 1063 insertions, 225 deletions. fuse.py is identical to B1's pin. Other B2 files differ from B1 (labels, naming, nutrition, run_meal, segment, loader, depth_odometry, density_table) but are not on this eval's path (the eval only imports `ENVELOPE_RATIO`, `infer_kind`; no mass or nutrition number, no bulk_density.csv read, so nothing to re-score). Control `s3d_repoB2g` = B1 + the sigma_range edit only. Output roots `data/sam3d_synth_v3_B2` and `_B2g` (`rows_B2_{val,test}.json` copied to `v3/`); jobs 32789244-47, prep `--no-views --carve`, eval `--no-sam`, 50 scenes, 142 items.

Same n = 116 matched set (median APE / mean APE / median signed / total bias, %), B1 -> B2:
| estimator | B1 | B2 |
|---|---|---|
| plane (B fuse) | 37.2 / 120.4 / -8.0 / -11.1 | 37.1 / 120.6 / -8.0 / -10.9 |
| auto k=0.5 | 37.1 / 102.2 / -21.7 / -19.7 | 36.7 / 96.6 / -25.4 / -23.1 |
| auto k=1.0 | 30.9 / 108.0 / -13.1 / -14.4 | 30.9 / 103.8 / -16.7 / -15.1 |
| auto k=1.5 | 28.0 / 110.2 / -9.3 / -11.4 | 27.0 / 106.8 / -12.0 / -10.9 |

All 142 items: k=0.5 36.3 / 97.2 / -16.9 / -16.8 -> 35.3 / 91.5 / -22.8 / -22.1; k=1.0 30.3 / 104.2 / -11.2 / -11.8 -> 28.1 / 99.9 / -13.3 / -14.3; k=1.5 28.0 / 106.9 / -6.3 / -9.0 -> 27.0 / 103.4 / -8.2 / -10.3.

**Gate fallback to plane: 35.3 % -> 0.9 % of matched items (all items 38.0 % -> 1.4 %; scenes 17/50 -> 1/50).** B2g (gate edit only): 4.3 % matched, 4.2 % all, 2/50 scenes; k=1.0 matched 30.9 / 103.9 / -16.7 / -15.2. Items already carving under B1 move by a median 0.2-0.3 % (noise); the 40 matched items (16 scenes) that flip from plane to carve: k=1.0 median APE 44.0 -> 37.8, median signed -24.0 -> -32.0 (k=1.5: 35.0, -23.9; k=0.5 gets worse, 49.3, -43.1). Conclusion: widening the gate removes nearly all fallbacks and trims mean APE by 4-6 points, but the median APE barely moves (k=1.0 unchanged at 30.9, k=1.5 -1.0) and the negative bias deepens by 3-4 points, because the newly carved items inherit the carve's underestimate (items with sigma-hat 8-12 mm were being protected from it by the plane's overshoot). The auto carve (median 27-31 %) still beats the plain plane (37 %) in median APE, as in B1.

### Hidden-point distance (median [mean] mm to the GT hidden points, n = 116; SAM n = 111)
| reconstruction | v3 | v2 |
|---|---|---|
| TSDF envelope | 3.49 [4.80] | 3.85 [4.76] |
| envelope + ellipsoid | 4.35 [5.06] | 4.99 [5.84] |
| SAM 3D (ext, ICP) | 6.57 [7.30] | 9.45 [10.00] |
| hybrid | 4.31 [5.35] | 6.17 [6.78] |
SAM 3D remains worse than the flat envelope on the underside, but the gap shrank (6.6 vs 3.5 mm; v2 9.5 vs 3.9). On rigid items only (n = 41, valid underside GT) SAM 3D is on par with or better than the envelope (4.36 vs 4.51 mm median; hybrid 3.94); on soft items it is clearly worse (7.96 vs 2.96 mm).

### Footprint loss (diag9, 2 mm cells of the GT height map not covered by a fused point labelled as the item; repoA, D poses)
Lost 4830 of 23426 mL (**20.6 %, coverage 79.4 % by volume, 74.5 % of cells**; repoB1 20.5 %; GT poses G 17.5 %, 80.3 % cells). Buckets of the lost volume (A / G): never visible 13 / 17 %, visible in clean depth but never returned 9 / 10 %, returned but label not the item 44 / 42 %, returned but no fused point in the cell 34 / 32 %.

### Soft (MPM) items: what the GT is, and how many
- `gt.json` volume, `gt/points.npz`, underside / contact / hidden are taken from the **deformed particle surface**, not from the rest mesh. `synth/mpm.py settle()` replaces each soft item's mesh with a marching-cubes surface of its settled particles (`mpm_<id>.npz`, volume = that mesh), and `finalize.py` samples the GT from the rendered mesh. So the soft-item underside GT is the true deformed shape, not wrong by construction. The 5.7-7.8 mm container penetration seen in the smoke test is a property of that surface (`surface_mesh` only presses down-facing vertices within 2.5 h of the dish heightfield onto it, and the baked relief displacement can push vertices below it), so contact/hidden GT near the dish is shifted by up to a few mm for soft items: treat their contact-point metric as less reliable. No fix applied (pipeline/synth not edited); candidate fix: clamp soft-mesh vertices to the container top after the relief displacement.
- Counts (val+test specs, 147 items): **71 soft, 9 toppings re-laid on the soft surface, 52 rigid items dropped by MPM (rigid pose), 15 others.** Flags in `v3/soft_items.json` (key scene:id); they are not stored in gt.json (only in spec.json).
- Report split above-style: rigid items only (n = 41): plane median APE 47.3 (signed +12.0), plane/1.28 43.8, auto k=1.0 39.8, hybrid 35.0; soft + topping (n = 75): plane 27.4 (-14.1), plane/1.28 43.3, auto k=1.0 28.6, hybrid 42.4. Hidden-point medians for soft + topping: envelope 2.96, SAM 7.96, hybrid 4.97 mm; for rigid: 4.51 / 4.36 / 3.94 mm.

### Lift leakage (condition G = exact GT poses; 2D masks = GT instance masks, downscaled to 960x720, so segmentation error is excluded by construction)
Per item (143 items with >= 150 matched points): fraction of fused points whose nearest GT point (<= 3 mm) is item i but whose lift label is another food item: **median 1.6 %, mean 5.9 %, p90 16 %, worst 63 %**; pooled 2.3 % (plus 1.6 % labelled background/container). The reverse (labels on i that belong to another item): median 1.7 %, mean 4.9 %, worst 62 %. 38 of 143 items exceed 5 %. 51 % of items have a neighbour above them over > 10 % of their footprint.
Lost volume on G (4084 mL) split: **stacked (neighbour above the victim, no visible top) 2751 mL (67 %)**, edge sampling 810 (20 %), other (dropout, background-labelled) 295 (7 %), **true cross-labelling 222 mL (5 %)**, never visible and not stacked 6. diag9's "returned_label_not_item" bucket (1697 mL on G) is mostly stacking: 1452 mL of it has another item's GT surface above the victim in that cell and only 27 mL is background/unlabelled, so the bucket name over-states labelling errors; it is correctly a "no visible top" volume-model loss.
Worst 3 (figures in `v3/leakage/`): s000272 item 2 (sauce blob inside a noodle pile, 63 % of points labelled noodles; seen in 20 views, only 0.6 % under a neighbour by the 2 mm cell test: thin noodle strands interleave over the sauce, visible mask tiny vs amodal, so it is interleaving, cell test undercounts); s000258 item 3 (57 % of leaked points under the neighbour = stacking); s000260 item 5 (stacked under 4 neighbours over 83 % of its footprint, 93 % of leaked points under them = stacking). None is sparse-view (leaked points seen in >= 9 clean views) and none is 2D segmentation. Conclusion: leakage is real on synth but heavy-tailed (median 1.6 %, matching MF3D's 0.4-1.3 % order), and the large volume loss is stacking/interleaving from physics settling (soft food heaped over and around other items), not label confusion of separated items.
