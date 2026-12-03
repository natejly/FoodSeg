# Simulated iPhone front TrueDepth sensor and the paired TrueDepth-vs-LiDAR volume comparison

Status: measured on 57 QA-passing paired scenes (172 scored items), plus a number-of-views / no-pose study on 11 smooth-path (and 6 legacy-jitter) dense scenes. Every number below comes from a file under `results/tdsim/` (cluster copies under `$P/tdsim/results/`). Anything marked "not measured" has no file behind it.

## What this is

The thesis generator (`pipeline/synth`) renders RGB and clean depth at 1920x1440 and degrades the depth into a simulated rear-LiDAR scan (`lidar.py`, profile `iphone_v2`, 256x192). This work adds a second depth sensor model, `truedepth_v1` (`pipeline/synth/truedepth.py`), applied to the SAME renders, so a scene gives two scans that differ only in the depth channel: same RGB, same exported (drifting) ARKit poses, same GT. The LiDAR code (`lidar.py`, `finalize.py`) is not modified; a regression test pins the `iphone_v2` output arrays by sha256 (`pipeline/tests/test_synth_truedepth.py::test_iphone_v2_lidar_bit_identical`, hashes taken before the TrueDepth work, numpy 1.26.4 / scipy 1.14.1). Nothing in `pipeline/foodscan/` was touched (the frozen correction's fingerprint is unaffected).

## Sensor model (`truedepth_v1`)

Per frame, at 640x480, from the render-resolution clean depth:

1. Sampling onto the 640x480 grid (factor 3 from 1920x1440): default `downsample="median"` = median of the valid render pixels in each 3x3 footprint, so depths are NOT mixed across a discontinuity (structured light does not average across edges). The old area mean (`sens_area_edge`) mixed depths and then the blend band below mixed them again (double edge handling); it is kept only as a sensitivity arm.
2. Edge blending: one declared model, a Gaussian blend across depth discontinuities (3x3 jump > 1 cm), sigma 1 px (forum evidence only; `sens_noedge` removes it, giving sharp edges).
3. Axial noise: sigma(z) = sigma0 (z / z0)^p x (1 + sat_gain x colour saturation), white noise with 0.8 px correlation, plus a smooth persistent bias field in the world frame (same machinery as the LiDAR bias, so multi-view fusion cannot average it away) with the same z law, plus a translucent-food depth bias for parity with the LiDAR model.
4. Holes (value 0; NOT smeared into neighbours as the ARKit LiDAR model does): dark pixels, specular highlights, grazing incidence, random speckle, range outside 0.14-1.0 m, and projector shadows.
5. Projector shadows: the dot projector sits `baseline_m` to the +x side of the IR camera. A surface point at column u, depth z lights projector column u - fx b / z; per row the nearest point in a projector bin wins, pixels more than 3 mm behind it are shadowed (holes). A step from z_f to z_b leaves a shadow of fx b (1/z_f - 1/z_b) px on the -x side of the near object (unit-tested).
6. Optional Apple-style spatial filter written to `smooth_depth/` (depth-aware Gaussian, sigma 1.5 px, 4 mm tolerance, small-hole fill); `td_filtered` puts it into `depth/` instead.

Confidence output: none. Real TrueDepth (AVDepthData / ARKit front camera) has no confidence map, so `conf/` is not written. The loader then returns no confidence and `masked_depth` skips confidence masking (`foodscan/loader.py`), exactly the situation of the earlier TrueDepth study (`results/truedepth_odometry.md`); consequence: flying pixels and edge-blended pixels are not filtered. A synthetic confidence map would give the pipeline information the real sensor does not provide.

Intrinsics: the render's camera intrinsics (scaled to 640x480) are reused; the real front camera's FOV is not sourced. RGB is the rear-camera-style render, not a mirrored front image.

## Parameters and provenance

S = sourced (literature review in the task brief), A = assumed / swept as a sensitivity parameter.

| parameter | default | provenance |
|---|---|---|
| depth map size | 640x480 | S (TrueDepth depth map) |
| range | 0.14-1.0 m | S (specified 140-1000 mm) |
| sigma0 at z0 = 0.30 m | 1.0 mm | A, swept {0.3, 1.0, 1.5} mm. Sourced bracket: run-to-run SD ~1-1.5 mm; small-object form error SD 0.05-0.27 mm at 300 mm; face RMS 0.35-1.5 mm |
| noise exponent p | 1.5 | A, swept {1, 2}. Source says error grows faster than linearly with distance; no published law |
| white-noise correlation | 0.8 px | A |
| persistent bias amplitude at z0 | 0.5 mm, mix (0.3, 0.7) of 6 mm / 30 mm scales | A (sourced: form errors 0.16-1.2 mm at 300 mm) |
| saturation gain | 0.3 | A ("saturated colours slightly worse") |
| translucent bias | 1.5 mm | A (parity with LiDAR model, 1-3 mm there) |
| baseline | 25 mm | A, swept (50 mm in the grid); unsourced |
| shadows on/off | on | A, swept |
| edge blend sigma | 1.0 px, on/off swept | A (forum evidence of smoothed edges on newer iPhones only) |
| dark dropout | lum < 0.06, p 0.7 | S qualitative (black surfaces fail); threshold and p A |
| specular dropout | lum > 0.95, p 0.3 | A |
| grazing dropout | > 78 deg, p 0.5 | A |
| speckle | 0.3 % | A |
| filter | sigma 1.5 px, tol 4 mm | A |
| depth frame rate, FOV | not modelled | unsourced |

Dropout luminance: `truedepth_scan` replays `finalize`'s rng draws to rebuild the same pre-ISP developed RGB that the LiDAR simulator saw (not the saved JPEG), so both sensors drop out on identical luminance.

Per-scan randomness: `field_seed` and every noise draw come from `default_rng([seed, scene number, 4242])`, independent of the LiDAR stream; the sensitivity variants reuse the same draws (common random numbers).

## Paired scenes and variants

`scripts/bouchet/tdsim_gen.sbatch` renders new MetaFood3D plated scenes (hard preset, mesh-only, plates and bowls, sparse and crowded layouts, ids 903000-903029 sparse and 903030-903059 crowded, 24 views, 128 spp) with `--keep-raw` (render-resolution depth kept) and `--no-amodal`. The batch writes the LiDAR scan (iphone_v2). `eval/tdsim_make.py` builds, from the same raw frames: `td` (truedepth_v1, 640x480), `tdclean` (noise-free 640x480), `lidclean` (noise-free 256x192), `td_nopose` (poseSource none, identity transforms, depth odometry), `td_filtered`, and the sensitivity grid `sens_*`. RGB and GT are symlinks to the LiDAR scan.

## Evaluation

`eval/tdsim_run.py` runs the adopted plated pipeline (run_meal, C1: "single food item" prompt, merge none, oracle names) on a variant with SAM 3 detections replayed from ONE dump taken on the shared RGB (so all sensors get the same 2D masks), or with GT masks. `eval/tdsim_score.py` applies the strict conventions of `eval/honest_metric.py` (missed or merged-away item = 100 %), reports strict per-item median APE, signed bias, per-dish total, with scene-clustered bootstrap CIs (seed 0, 10000 draws), paired TrueDepth-minus-LiDAR deltas, splits plate/bowl, sparse/crowded, GT-volume tertiles, and raw vs learned correction. The learned correction (`stack_sam_v2.pkl`) was trained on LiDAR-simulated scans; its rows on TrueDepth are off-distribution and a retrain would be needed for a final claim. Rerun commands: `scripts/bouchet/tdsim_README.md`.

## Smoke checks (not results)

Toy box scene (`python -m eval.tdsim_toy OUT --frames 12`; superseded by the real results above, 6x4x3 cm box on a table, one item, GT mask, no ARKit drift, uniform grey RGB), 72.0 mL truth, run_meal estimate: see `results/tdsim/toy_smoke.txt`. This only checks that the variant maker, runner, 640x480 no-conf scans and the odometry path execute; one scene, one noise draw, no CIs, not evidence about the sensors.

## Results

Set: 60 scenes rendered (30 sparse 903000-029, 30 crowded 903030-059; plates and bowls), 57 pass the QA gate (`$S/tdsim/qa`, 3 fail: s903007, s903011, s903045); all 57 are scored, 172 GT items (98 plate, 74 bowl; 82 sparse, 90 crowded). Per-item strict median APE, % [95 % scene-clustered bootstrap CI, 10000 draws]. Arms: `lidar` = iphone_v2 256x192; `td` = truedepth_v1 independent noise; `tdm` = TrueDepth magnitude with the LiDAR error structure; `tdclean` / `lidclean` = noise-free 640x480 / 256x192. Oracle names; masks = SAM 3 "single food item" detections replayed from ONE dump on the shared RGB (adopted stack arm C1), or GT masks. Files: `results/tdsim/main_sam`, `main_gt`, `res_sam`, `res_gt`.

### Headline: TrueDepth vs LiDAR, paired, 57 scenes

| arm | SAM raw | paired vs lidar | SAM + frozen correction (off-distribution) | paired vs lidar | GT masks raw | paired vs lidar |
|---|---|---|---|---|---|---|
| lidar | 17.1 [12.9, 22.2] | | 14.2 [10.1, 16.7] | | 18.0 [13.2, 23.5] | |
| td | 16.3 [12.2, 22.7] | -0.8 [-3.9, 4.0] | 13.1 [11.1, 16.3] | -1.2 [-3.4, 3.5] | 17.3 [12.2, 24.6] | -0.7 [-4.8, 4.4] |
| tdm | 21.7 [15.0, 26.9] | +4.6 [-0.4, 9.2] | 14.2 [11.9, 16.9] | 0.0 [-2.4, 4.1] | 19.0 [13.5, 26.3] | +1.0 [-3.2, 4.8] |
| tdclean | 11.8 [8.5, 17.2] | -5.3 [-9.5, -0.6] | 11.9 [9.9, 14.1] | -2.3 [-5.3, 2.5] | 12.3 [9.3, 17.6] | -5.7 [-10.8, -1.1] |
| lidclean | 13.0 [10.8, 17.0] | -4.1 [-7.9, 0.1] | 11.8 [10.0, 13.7] | -2.4 [-5.1, 1.8] | 13.2 [10.2, 17.7] | |

Reading (the headline must be a range, not the `td` row): across the two noise structures the paired difference TrueDepth - LiDAR in raw strict item APE is -0.8 (td) to +4.6 (tdm) points with SAM masks and -0.7 to +1.0 with GT masks; every CI includes 0. There is no measurable benefit of the simulated front sensor, and the matched-structure arm is nominally worse. With the learned correction (trained on LiDAR-simulated scans, so off-distribution here) the arms are within about 1 point of each other and all CIs include 0. Per-dish median APE (SAM raw): lidar 16.7 [8.4, 23.3], td 15.6 [8.8, 21.8], tdm 20.1 [12.6, 27.5], tdclean 10.1 [5.9, 14.2], lidclean 9.3 [7.7, 13.7].

**Resolution-only effect (does not depend on unsourced noise assumptions): `tdclean` - `lidclean`** = -1.2 [-3.4, 1.7] points (SAM masks), -0.9 [-3.6, 1.9] (GT masks); per-item mean difference -0.4 [-2.5, 1.7]. A 6x increase in depth pixels with noise removed buys at most about 1 point and not distinguishably from 0.

**Headroom.** With GT/SAM masks and noise-free depth the strict item APE is still 11.8-13.2 %. Depth noise accounts for the gap lidar -> lidclean of about 4-5 points (17.1 -> 13.0 SAM), so a perfect depth sensor could remove at most ~4-5 of 17 points on this set; the remaining ~12 % is not sensor-limited (shell / hidden-volume model, support surface, contact between items, bowl geometry).

Small items (GT volume tertile 1, <= 30.3 mL; 58 items), SAM raw: lidar 20.2; td +1.4 [-7.0, 6.2]; tdm +2.8 [-3.7, 8.0]; tdclean -4.5 [-14.0, 1.6] vs lidar; resolution-only (tdclean - lidclean) -0.8 [-5.9, 2.5]. Small items do not show a TrueDepth granularity advantage here. Bowls (74 items) are the hard stratum (lidar 35.2 raw): td -4.4 [-10.6, 4.2] raw, but with the LiDAR-trained correction on GT masks td is +6.1 [-0.8, 10.6] worse on bowls. Full splits (plate/bowl, sparse/crowded, size tertiles, signed bias, per-name, missed %) are in the summary files; no arm missed an item (0 % with oracle names).

### Sensitivity grid (CPU re-finalize, GT masks, 57 scenes; `results/tdsim/sens_gt`)

Raw strict item APE, paired delta vs lidar (18.0 [13.2, 23.5]): sigma0 x exponent with shadows and edge blend on: p1: 0.3 mm -3.5 [-7.9, 2.2], 1.0 mm -0.8 [-5.6, 3.9], 1.5 mm -0.2 [-5.1, 4.6]; p2: 0.3 mm -3.4 [-7.7, 1.5], 1.0 mm -0.6 [-4.7, 4.6], 1.5 mm +1.3 [-3.4, 5.8]; default td (p 1.5, 1.0 mm) -0.7 [-4.8, 4.4]; shadows off -1.9 [-6.0, 2.6]; edge blend off (sharp) +1.9 [-3.2, 6.7]; area-mean edges -0.9 [-5.0, 3.8]; baseline 50 mm -0.7 [-4.2, 5.0]; matched structure: 0.3 mm -2.3 [-6.5, 3.0], 1.0 mm +1.0 [-3.2, 4.8], 1.8 mm (LiDAR's own magnitude) +2.6 [-2.1, 6.8], p1 +0.6 [-3.9, 4.1], p2 +1.0 [-3.0, 4.9]. With the learned correction the deltas span -0.4 to +2.0. The conclusion is stable across the grid: the point estimate ranges from -3.5 to +2.6 points, never with a CI excluding 0; a TrueDepth benefit appears only at 0.3 mm noise (point estimates -2 to -3.5, CIs include 0), and the sourced noise bracket (0.05-1.5 mm) does not support more than that.

### Pose realism: front scans have no ARKit poses

Odometry (`poseSource none`, `Scan(poses="auto")`) on 24-frame orbits fails on all 6 smoke scenes (20-23 of 24 frames flagged bad, 72-332 mm RMS camera error) and on the full set the no-pose arm (td_nopose) reaches 63.6 [53.1, 77.5] % strict item APE vs 18.0 for LiDAR with ARKit poses, 2.9 % items missed (`results/tdsim/main_gt`). Diagnosis (`pipeline/eval/tdsim_odo_diag.py`, results on the cluster `$P/tdsim/results/odo_diag`): the SIFT+depth front end is fine (median 129-462 PnP inliers, >= 30 inliers on 99 % of consecutive pairs, 95-98 % valid depth pixels, noise-free or noisy alike), so it is not texture or depth holes. The generator's hand-held orbit jitter is independent per frame (`synth/spec.py: orbit_poses`: elevation 3 deg, roll 4 deg, distance 5 %, target and image shift), so even 96 frames have a median 9.5 deg and 32 mm step between consecutive frames (47 % above the odometry's 10 deg MAX_STEP_R), and the refinement flags most frames. With temporally correlated jitter (`SYNTH_PATH_SMOOTH_S=1.0`, new optional generator path; default bit-identical, test `test_synth_orbit_smooth.py`) odometry improves strongly with frame count (11 dense scenes, 31 items; table below), but a real 15 fps scan has far smaller steps than either.

| frames (nested, evenly spaced) | frames flagged bad | camera RMSE after rigid alignment | strict item APE, no poses | tdm with ARKit-like poses, 24 frames |
|---|---|---|---|---|
| 12 | 92 % | 122 mm | 60.8 [29.3, 81.8] | 27.4 [13.8, 41.7] |
| 24 | 96 % | 111 mm | 42.4 [28.9, 60.2] | |
| 48 | 40 % | 52 mm | 27.9 [17.7, 46.1] | |
| 96 | 14 % | 42 mm | 23.4 [16.1, 30.6] | |

So dense smooth sequences (96 frames) bring the no-pose volume error to the level of the pose-given 24-frame scan, within very wide CIs (31 items), and the sensor is usable without poses only with a video-rate capture, not with a 24-view orbit. On the 6 legacy-jitter dense scenes odometry stays at 47-184 mm RMS even at 96 frames (`results/tdsim/views_iid_nopose`).

### More views? (Nate's question; `results/tdsim/views_smooth_*`, `views_iid_*`)

Nested subsets of 12 / 24 / 48 / 96 frames of the same dense scenes (stride 8 / 4 / 2 / 1, same frames, same per-scan sensor draws), GT masks, 11 smooth scenes (31 items; the 6 legacy scenes, 19 items, are in `views_iid_*` and agree). Paired deltas vs 24 views (delta of medians, raw, rescaled-drift poses): lidar 12: -0.4 [-8.8, 3.3], 48: +3.1 [-5.4, 12.2], 96: -2.2 [-14.8, 12.4]; tdm 12: -2.5 [-16.8, 11.2], 48: -2.4 [-11.3, 2.5], 96: +1.1 [-11.7, 11.3]; lidclean 48: +7.2 [-1.4, 16.5], 96: +4.6 [-0.3, 17.6]; tdclean 96: +1.4 [-2.2, 10.5]. Absolute raw strict APE (12/24/48/96): lidar 21.4/21.8/25.0/19.6, tdm 24.9/27.4/25.0/28.5, lidclean 12.4/16.7/23.9/21.2, tdclean 14.1/20.0/20.6/21.5. There is no measurable gain from more views for either sensor, and none for the noise-free arms either.

1. What more views remove: only per-frame independent noise (30 % of the LiDAR-structure variance plus the 0.1 mm white part) averages down, and the noise-free arms show the same error at every frame count, so the error here is not noise. Sensor-fixed (30 %) and world-persistent (40 %) error cannot average away by construction, and pose error is not averaged away either (below).
2. Pose drift scales with frame count in the generator: `perturb_poses` draws a random-walk step per FRAME (`PoseNoiseParams.trans_step_m`, `rot_step_deg`, per-frame jump probability), so 96 frames drift sqrt(96/24) = 2x further over the same orbit. The `_orig` arms keep that confound (exported camera RMSE about 18 mm at every subset size vs 8.4 mm in the 24-frame-equivalent case); the `_resc` arms re-generate the drift with step x sqrt(24/96) and jump probability x 24/96 so total drift over the orbit equals the 24-frame scan (regeneration with factor 1 reproduces the exported poses exactly; checked in code). The `_resc` arms are the physically consistent comparison (real ARKit drift accumulates per unit time). With the original per-frame drift the LiDAR error does not improve with more views and the learned-correction rows get worse (e.g. tdm corr 12 -> 24 -> 96: 49.3, 21.5, 24.3).
3. The pipeline's own pose refinement samples at most 36 views (`pose_refine max_views=36`) and propagates the nearest view's correction to the rest: median refined camera RMSE is 0.4-1.4 mm at 12 and 24 frames but 1.5-2.7 mm at 48 and 96 (rescaled drift), and for tdm with the doubled drift it fails (13 mm refined vs 18 mm exported).
4. Cost (median per scene, one process, `$P/tdsim/results/views_smooth_runtime_pose.md`): lidar 26 / 88 / 94 / 142 s and 1.06 / 1.25 / 1.28 / 1.41 GB peak RSS for 12 / 24 / 48 / 96 frames; tdm 126 / 508 / 533 / 875 s, 1.20 / 1.51 / 1.64 / 1.75 GB; tdclean 78 / 341 / 376 / 1035 s, 1.23 / 1.60 / 1.61 / 1.92 GB. A 640x480 scan costs about 4-6x the LiDAR runtime at equal frame count (pose-refinement solves and carve scale with valid depth pixels; the controlling constants are inside foodscan and were not changed).
5. Real scans: the adopted pipeline (`run_meal.view_policy`) fuses every 2nd frame when the median angular step is below 3 deg (STEP_MAX_DEG; the project's real scans have 100-300 frames with 0.2-1.5 deg steps) else every frame, carves with every view (carve_view_stride 1) and refines poses on at most 36 evenly spaced frames. A 450-frame 15 fps scan would therefore be fused at stride 2 (225 frames) and carved with all 450 views; 24 simulated views step 12-17 deg, i.e. 10-100x coarser, so the 24-view synthetic scans are a sparse-orbit regime and the simulated frame-count conclusions do not transfer to video-rate scans, where per-frame noise averages down far more.

Caveats of this study: 11 (+6) dense scenes and 31 (+19) items, CIs far wider than any effect; `SYNTH_PATH_SMOOTH_S=1.0` is an assumed jitter correlation time; the learned correction was fitted to 24-view LiDAR scans, so its rows at other frame counts are out of distribution.

## Limitations

- Pixel-unit pipeline constants (`mask_evidence.py`, `segment.py`, `mask_split.py`) are not rescaled at 640x480; they are opt-in (`halo_fix`, `mask_carve`) and the run configs of every tdsim arm have both false (checked in the `td_gt` run JSON); not edited (fingerprint).
- TrueDepth arms run 4-6x slower than LiDAR in the pipeline.
- The paired set has 57 scenes / 172 items: effects below about 4 points are not resolvable.
- The `td_nopose` arm is a different pose source and is never part of a paired sensor comparison (the scorer lists it separately).

- No real TrueDepth data: every parameter is from the literature or assumed; the conclusion can only say how the pipeline reacts to this simulated sensor.
- Poses: real front scans have none; the main comparison gives both sensors the same exported ARKit-like poses, which flatters TrueDepth. The `td_nopose` subset measures the cost.
- Front-camera RGB (mirroring, wider FOV, different exposure) is not simulated.
- The pipeline's constants were tuned on LiDAR-simulated scans; none were changed here.
- Real TrueDepth temporal filtering, rolling shutter and frame-rate effects are not modelled.
