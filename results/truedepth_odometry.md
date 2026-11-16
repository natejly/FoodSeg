# TrueDepth (front camera) scans: depth odometry and the volume path

Date 2026-11-15, branch `nov-checkpoint`. Question: do the depth odometry and the downstream fuse / volume path work on scans from the app's new TrueDepth mode (640x480 float32 metres, range 0.15-0.5 m, no `conf/`, identity transforms, `poseSource "none"`), and what assumes LiDAR resolution or range?

## Setup

- Generator: `pipeline/tests/make_truedepth_scan.py` (exact app format: `depth/` and identical `smooth_depth/`, no `conf/`, identity `transform` in every row, trackingState "normal", meta `depthSource "truedepth"`, `poseSource "none"`; GT trajectory in `gt_poses.npy`, volumes in `gt.json`).
- Scene: textured table, flat textured plate disc, a 6x4x3 cm box (72.0 mL) and a 3 cm radius, 3 cm tall cylinder (84.8 mL), orbit radius 0.20 m at height 0.22 m (0.30 m from the item), 4:3 RGB (1280x960, or 640x480 in one run), 96 frames over 360 deg (3.75 deg per frame) unless stated.
- Depth noise: Gaussian, sigma 1.5 mm at 30 cm growing with z^2 (4.2 mm at 50 cm), 1 % random dropouts, values outside 0.15-0.5 m zeroed. The measured sigma of the pipeline's own estimator was 1.49 mm.
- Pose metric: trajectory rigidly aligned to GT (the odometry world is arbitrary), then per-frame camera-centre error and rotation error (`pose_error` in the generator).
- Volume path: `run_meal._run(scan, names=["box","cyl"], nutrition=False, volume=...)`, no masks or models (clusters nearest the look-at point).

## Assumptions in the code (LiDAR or ARKit specific)

Broke the TrueDepth path (fixed):
1. World frame. With identity poses the world is camera 0, so gravity is unknown. `refine_scan` `table="drop"` (`_plane`, needs a horizontal plane in world, MAX_TILT 15 deg), `run_meal` (`up_hint=ARKIT_UP`, +Y) and `fit_support_plane_info` all assume ARKit's gravity-aligned world. Before: support plane fitted 36 deg off gravity, gravity fallback to a wrong plane, one item of 12.9 L.
2. The ARKit prior. Seeds are `[ARKit relative, identity, constant velocity]` and the ICP result is overridden by the ARKit seed unless it fits clearly worse (`MARGIN_RMSE`, `MARGIN_FIT`). With identity "ARKit" poses that seed means "no motion", and on a flat table it fits as well as anything, so the geometry-only path never moves.

Scale- or range-tied constants checked, no change needed (all metric, none depend on pixel count; the textured run is accurate with them):
- `MAX_DEPTH = 1.5` (odometry), `max_depth = 0.8` (fuse, depth_views, `_frame_plane`): both above the 0.5 m TrueDepth range, harmless.
- `VOXEL 0.015`, `SCALES (0.03, 0.015, 0.0075)`, ICP gate 0.05 m, `MAX_RMSE 0.02`, `MIN_FITNESS 0.3`: metric. Coarse for 3 cm items, still accurate with features.
- `fuse` voxel 1.5 mm, stride 2, `block_count 50000`: 640x480 x 48 frames integrates in 3 s, no block overflow.
- Confidence: `masked_depth` skips the mask when `conf/` is absent (loader.py `confidence()` returns None), so TrueDepth runs unmasked. Flying pixels at depth edges are therefore not filtered (not exercised by the synthetic scan).
- `depth_noise_sigma` needs more than 2000 table pixels (34k per view at stride 3 at this resolution) and `auto_carve` accepts sigma 0.3-12 mm: fine at 1.5 mm.
- `ANCHOR_MIN_PTS 1500` (3 % of a 256x192 frame, 0.5 % of 640x480) only loosens; `ANCHOR_DIST 0.004` is about 2x LiDAR noise, 2.7x TrueDepth noise at 30 cm. Anchor only applies to `poses="anchor"` (ARKit poses), not reachable usefully for TrueDepth.
- Features: SIFT runs on half-resolution RGB, 3000 features. A 640x480 RGB run gave 0.4 mm, so a small RGB is still enough on this texture.
- `MAX_STEP_T 0.05 m`, `MAX_STEP_R 10 deg` per frame are written for 15 fps; they depend on the TrueDepth depth rate (not measured here).
- `MIN_OBJ 300` object points at the 15 mm voxel: items of 3 cm never reach it, so the table-drop step always falls back to "keep" on single items (also true for small LiDAR items).

## Changes

- `pipeline/foodscan/depth_odometry.py`
  - `_level_pose` (line 205): RANSAC the dominant plane of frame 0, return the camera pose with that plane at y = 0, +Y up, camera at (0, height, 0).
  - `refine_scan` (lines 250-256): when meta `poseSource == "none"`, replace the identity initial poses with that levelled pose.
  - `refine_scan` (lines 295 and 311): for `poseSource == "none"` seed with constant velocity first and do not prefer the ARKit seed.
  - Everything is gated on `poseSource == "none"`; LiDAR scans take the old path unchanged (same code, same arguments).
- `pipeline/tests/make_truedepth_scan.py` (new): the generator and `pose_error`.
- `pipeline/tests/test_truedepth_odometry.py` (new): 24 frames over 150 deg, 640x480, through `Scan(poses="auto")`; asserts odometry, translation RMSE < 5 mm, max rotation error < 1 deg, camera height within 1 cm of GT (levelled world).

## Numbers

Pose recovery through `Scan(poses="auto")` (translation RMSE / max in mm, rotation mean / max in deg):

| Scene | Before | After |
|---|---|---|
| Textured, 96 frames, sigma 1.5 mm | 0.14 / 0.31 mm, 0.08 / 0.12 deg, but world not levelled | 0.15 / 0.33 mm, 0.08 / 0.13 deg, world levelled |
| Textured, 48 frames (7.5 deg per frame), sigma 2.5 mm | not run | 0.22 / 0.36 mm, 0.09 / 0.13 deg |
| Textured, 640x480 RGB, 96 frames | not run | 0.40 / 0.69 mm, 0.19 / 0.25 deg |
| Untextured (plain colours, geometry-only ICP), 96 frames | 200 mm RMSE, 174 deg (stays at frame 0) | 15.8 / 36.1 mm, 4.7 / 10.5 deg, 95 of 96 frames flagged bad |

The textured pose numbers are the same before and after because the relative motion came from SIFT + PnP either way; what the fix changes is the world frame (next table) and the untextured case.

Volume path, textured 96-frame scan (GT box 72.0 mL, cylinder 84.8 mL):

| Stage | Before | After |
|---|---|---|
| Support plane tilt vs gravity | 36.4 deg, gravity fallback | 0.07 deg, no fallback |
| Items found | 1 cluster, 12.9 L envelope | 2 items |
| Plane-closed envelope (box, cylinder) | none | 74.7 (+3.8 %), 86.5 (+2.0 %) |
| Carved volume, raw (`CARVE_SHELL_MM = 0`) | none | 70.9 (-1.5 %), 84.4 (-0.5 %) |
| Carved, as shipped (shell correction 0.7 mm) | none | 65.3 (-9.3 %), 77.9 (-8.1 %) |
| Plane path `volume_ml` (underside correction) | none | 59.6 (-17 %), 71.4 (-16 %) |
| `auto` volume mode | plane closing (gap test failed on tilted frame) | carve (48 views, azimuth gap 8 deg, sigma 1.5 mm) |

The last two corrections (carve shell 0.7 mm, underside k = 0.20) were fitted on MF3D sim data with LiDAR-like noise and sharp-sided primitives are not what they were fitted to, so the -8 to -17 % is the existing heuristics over-correcting a box and a cylinder, not a TrueDepth fault. The raw carve and the raw envelope are the geometry check.

Tests: 116 passed, 13 skipped before (26 test files touching loader, fuse, volume, odometry, labels, density); 117 passed, 13 skipped after (the new test).

## Not validated

- No real TrueDepth scan was available. Real depth has IR speckle, edge flying pixels (no confidence mask to remove them), mirror-image RGB handling, rolling shutter and a depth rate below the video rate. None is in the synthetic scan.
- The synthetic texture is a clean sum of sinusoids (strong SIFT response). Poor texture (plain table, uniform plate) is the weak case: 15.8 mm RMSE and 95 of 96 frames flagged bad. Raising the geometry-only path (finer voxels for the 0.3 m range, engaging table-drop) was tried by monkeypatching `VOXEL`/`SCALES`/`MIN_OBJ` and made it worse; not pursued.
- Levelling assumes the dominant plane in frame 0 is the table (at least 30 % of valid pixels). A scan that starts on a wall or a large bowl would level wrongly; the fallback is identity, which reproduces the old behaviour.
- Explicit `poses="arkit"` or `"anchor"` on a TrueDepth scan still returns identity poses; only `"auto"` and `"odometry"` route through odometry.
- Per-frame step limits (5 cm, 10 deg) and the stale-cache check were not stress-tested at the TrueDepth frame rate.
- Orbit radius 0.2 m only, one scene, one seed.
