# Simulated iPhone front TrueDepth sensor and the paired TrueDepth-vs-LiDAR volume comparison

Status: sensor model, scan re-finalizer, runner, scorer and stage scripts are written and unit-tested; results sections below are filled in only from files under `results/tdsim/`. Anything marked "not measured" has no file behind it yet.

## What this is

The thesis generator (`pipeline/synth`) renders RGB and clean depth at 1920x1440 and degrades the depth into a simulated rear-LiDAR scan (`lidar.py`, profile `iphone_v2`, 256x192). This work adds a second depth sensor model, `truedepth_v1` (`pipeline/synth/truedepth.py`), applied to the SAME renders, so a scene gives two scans that differ only in the depth channel: same RGB, same exported (drifting) ARKit poses, same GT. The LiDAR code (`lidar.py`, `finalize.py`) is not modified; a regression test pins the `iphone_v2` output arrays by sha256 (`pipeline/tests/test_synth_truedepth.py::test_iphone_v2_lidar_bit_identical`, hashes taken before the TrueDepth work, numpy 1.26.4 / scipy 1.14.1). Nothing in `pipeline/foodscan/` was touched (the frozen correction's fingerprint is unaffected).

## Sensor model (`truedepth_v1`)

Per frame, at 640x480, from the render-resolution clean depth:

1. Area-downsample (factor 3 from 1920x1440): mixed pixels at depth edges give flying pixels.
2. Edge blending: Gaussian blend across depth discontinuities (3x3 jump > 1 cm), sigma 1 px.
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

Per-scan randomness: `field_seed` and every noise draw come from `default_rng([seed, scene number, 4242])`, independent of the LiDAR stream; the sensitivity variants reuse the same draws (common random numbers).

## Paired scenes and variants

`scripts/bouchet/tdsim_gen.sbatch` renders new MetaFood3D plated scenes (hard preset, mesh-only, plates and bowls, sparse and crowded layouts, ids 903000-903029 sparse and 903030-903059 crowded, 24 views, 128 spp) with `--keep-raw` (render-resolution depth kept) and `--no-amodal`. The batch writes the LiDAR scan (iphone_v2). `eval/tdsim_make.py` builds, from the same raw frames: `td` (truedepth_v1, 640x480), `tdclean` (noise-free 640x480), `lidclean` (noise-free 256x192), `td_nopose` (poseSource none, identity transforms, depth odometry), `td_filtered`, and the sensitivity grid `sens_*`. RGB and GT are symlinks to the LiDAR scan.

## Evaluation

`eval/tdsim_run.py` runs the adopted plated pipeline (run_meal, C1: "single food item" prompt, merge none, oracle names) on a variant with SAM 3 detections replayed from ONE dump taken on the shared RGB (so all sensors get the same 2D masks), or with GT masks. `eval/tdsim_score.py` applies the strict conventions of `eval/honest_metric.py` (missed or merged-away item = 100 %), reports strict per-item median APE, signed bias, per-dish total, with scene-clustered bootstrap CIs (seed 0, 10000 draws), paired TrueDepth-minus-LiDAR deltas, splits plate/bowl, sparse/crowded, GT-volume tertiles, and raw vs learned correction. The learned correction (`stack_sam_v2.pkl`) was trained on LiDAR-simulated scans; its rows on TrueDepth are off-distribution and a retrain would be needed for a final claim. Rerun commands: `scripts/bouchet/tdsim_README.md`.

## Smoke checks (not results)

Toy box scene (`python -m eval.tdsim_toy OUT --frames 12`, 6x4x3 cm box on a table, one item, GT mask, no ARKit drift, uniform grey RGB), 72.0 mL truth, run_meal estimate: see `results/tdsim/toy_smoke.txt`. This only checks that the variant maker, runner, 640x480 no-conf scans and the odometry path execute; one scene, one noise draw, no CIs, not evidence about the sensors.

## Results

Paired volume table (LiDAR vs TrueDepth, raw / corrected, clean vs noisy, by item size): not measured.
Pose realism (depth odometry on poseSource none scans): not measured.
Sensitivity grid: not measured.

## Limitations

- No real TrueDepth data: every parameter is from the literature or assumed; the conclusion can only say how the pipeline reacts to this simulated sensor.
- Poses: real front scans have none; the main comparison gives both sensors the same exported ARKit-like poses, which flatters TrueDepth. The `td_nopose` subset measures the cost.
- Front-camera RGB (mirroring, wider FOV, different exposure) is not simulated.
- The pipeline's constants were tuned on LiDAR-simulated scans; none were changed here.
- Real TrueDepth temporal filtering, rolling shutter and frame-rate effects are not modelled.
