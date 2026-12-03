# lidar_v3: sparse-dToF + RGB-guided upsampling LiDAR model (opt-in)

Status 2026-12-03: model, tests, evidence base and the ARKitScenes validation are done; the plate-scale re-finalization and the volume comparison (steps 3b, 4) are **not run**: the Bouchet ssh control master was lost at ~01:54 EST (see COORDINATION.md) and the kept raw renders live on the cluster. Everything needed is staged (section 6). Nothing in the "effect on conclusions" section below is a result.

## 1. Evidence base

Raw table with 29 sources, URL, year, read-in-source vs snippet flags: `docs/lidarsim_evidence_raw.md` (compiled by read-only web research; I spot-checked none of the numbers beyond what the agent flagged READ). What supports the model:

| Claim | Source (year) | Status | Range |
|---|---|---|---|
| Dense output 256x192, ~61x47 deg, metres, 1 mm quantisation, 60 fps | Jarvenpaa, Aalto MSc thesis (2021), iPad Pro 2020 | READ | n/a |
| Dot pattern: 8x8 tile repeated 3x3 = 576 (observed with an IR camera); iPhone 15 Pro: 8x14 = 112 dots | Jarvenpaa (2021); Luetzenburg Sci Rep (2021, "576" stated, FETCH-SUMMARY); Tavani (2022, "576 beams", READ); Yole/ISSW teardown (2024, READ) | READ / FETCH-SUMMARY | n/a |
| Centre-pixel std 0.54 mm at 0.5 m, 1.11 at 1 m, 1.22 at 2 m (slope ~0.26 mm/m); noise rises toward corners; flat wall reads convex; large bias below 0.2 m | Jarvenpaa (2021) | READ | 0.5 m is close range, rest mid |
| RGB guidance sharpens edges; without RGB the map is smoothed and small items blend into the background; thin pencil not reproduced | Jarvenpaa (2021) | READ | close/mid |
| +-1 cm for objects > 10 cm, ~5 cm detection limit; unusable on small Lego bricks at 300 mm; no useful recording of 14-38 cm figures | Luetzenburg (2021, FETCH-SUMMARY), Vogt (2021, READ), Kersten HCU (2024, READ) | mixed | close |
| Confidence semantics 0 low / 2 high (1 = medium inferred); reflective / absorbing surfaces lower confidence | ARKitScenes README + Apple docs (READ) | READ | n/a |
| Low-confidence share: ~1.6 % (ARKitScenes, via Mobile AR Depth Estimation 2023); ~5 % (iPhone 12 Pro, anecdote), ~10 % (iPhone 15 Pro) | arXiv 2310.14437 (2023) READ; Apple forum 756263 (2024) READ | READ | room |
| Upsampling-benchmark RMSE 0.036-0.044 m vs Faro | ARKitScenes, Baruch (2021) | READ | room |
| Sensor simulated in prior work as RGB-guided interpolation of a sparse grid (stride 7 ~ 27x36 anchors by arithmetic; project page says 24x24) | PromptDA (2024) | READ (method) / SNIPPET (24x24) | n/a |

Not supported by any source found: effective anchor count after Apple's pipeline, close-range (0.2-0.6 m) noise vs range beyond Aalto's single point, edge-blur width, incidence-angle table, frame-to-frame behaviour, confidence fractions at close range or on plates, any LiDAR accuracy study on food/plates.

### Public data used: ARKitScenes upsampling-validation subset
Licence: Apple's own licence file in apple/ARKitScenes (personal, non-commercial; a separate commercial section; not CC). No registration; plain `curl` with a generic User-Agent works on `docs-assets.developer.apple.com/ml-research/datasets/arkitscenes/v1/upsampling/Validation/<id>.zip`. 12 scenes (41069021, 41069042, 41142278, 42444946, 42445022, 42445429, 42446038, 42446167, 42446519, 42446540, 42897501, 42897541), 294 frames, 0.9 GB; copy on scratch `$S/lidarsim/arkit*`, local copy `/home/nate/Thesis/lidarsim_data/arkit12` (outside the repo). Each frame: iPad Pro LiDAR depth 256x192 + confidence + 1920x1440 wide RGB + Faro-mesh-derived highres_depth (the reference).
**This is room-scale (mostly 1-3 m), reference-contaminated data, not close-range plate data.** The reference has its own registration error and 12.5 % holes, the lowres depth reads a median 16 mm nearer than it (bias across all angles), and intrinsics were the nominal fallback (the zips carry none). Numbers are not transplanted to plate range except pixel-space structure (edge width, RGB snapping), and that transfer is an assumption.

Real ARKit statistics (294 frames, 12 scenes; `results/lidarsim/arkit/`, scene-clustered bootstrap CIs inside the JSON):

| quantity | value |
|---|---|
| error vs reference, MAD-sigma (median bias), range 0.3-0.5 / 0.5-0.75 / 0.75-1 / 1-1.5 / 1.5-2 / 2-3 m | 4.8 (-8.0) / 8.7 (-10.0) / 10.4 (-14.5) / 11.7 (-16.7) / 16.0 (-19.9) / 17.7 (-24.8) mm |
| MAD-sigma vs incidence 0-15 / 30-45 / 60-70 / 70-80 deg | 11.2 / 12.9 / 20.2 / 28.6 mm |
| MAD-sigma by distance to a reference depth edge 0-0.5 / 1.5-2.5 / 4.5-7.5 / > 7.5 px | 111 / 33.6 / 20.7 / 13.3 mm |
| edge profile (10-90 % width of the normalised fg->bg step, median profile) | 2.07 px (ideal box-downsampled reference 0.93 px); fg bleed 1.1 px, bg bleed 3.4 px |
| lowres depth edges follow RGB edges (regression slope of the lowres depth-gradient on RGB-gradient, rigid offset removed) | slope 0.50, r 0.46 (ideal box reference: 0.002, 0.018) |
| band-pass survival (slope of lowres on reference, DoG sigma 0.75 / 1.5 / 3 px, bumps < 2 mm) | 0.53 / 0.77 / 0.92; for 5-10 mm bumps 0.37 / 0.66 / 0.90 |
| confidence level shares 0 / 1 / 2 | 1.07 / 3.32 / 95.6 % |
| Spearman of confidence with abs error / edge distance | -0.13 / +0.19 (confidence is weakly informative) |

Temporal correlation of error and the dense-sequence statistics: job `lidarsim_arkit_stats` (35544804) on the cluster has the raw sequences; output not retrieved (ssh blocked).

### The two real plate scans (iPad14,3)
Label-free statistics `results/lidarsim/labelfree/summary.md` (tool `pipeline/eval/lidarsim_labelfree.py`, 2 scans / 160 frames vs 18 sim scans / 432 frames; scenes differ, only 2 real scans). Selected: conf-2 share real 0.990 vs sim iphone_v2 recipe v1 / v2 0.963 / 0.987; flat 9x9-patch RMS 0.15 mm real vs 0.62 / 0.29; power at 0.3 cycles/px 0.04 vs 0.66 / 0.40 mm^2; PSD slope 0.2-0.5 cycles/px -2.4 vs -0.43 / -1.2; real low-confidence pixels touch another low-confidence pixel in 99.5 % of cases (sim 21 / 13 %): real low confidence comes in patches, sim in speckle; blobs > 3 mm per 10k px 1.2 vs 123 / 48. (The "0.44 mm real vs 0.48 sim" quoted in the audit uses a different patch definition and was not reproduced.)

## 2. Model (`pipeline/synth/lidar_v3.py`, hook in `synth/lidar.py`, `--noise-profile lidar_v3`)
1. **Anchors**: 24x24 = 576 dots (4:3 frame, pitch 10.7 x 8 px; Aalto's real tile geometry is 8x8 x 3x3, ours is a regular grid: assumption), per-frame random phase shift, per-dot jitter, footprint of 1.5 px sampled with 48 render-resolution depths under a Gaussian beam; the return is the strongest depth cluster, with edge-straddling dots blended toward the footprint mean with probability `blend_prob`; own noise `a + b z^2`, persistent smooth world-frame bias, dropout from a signal model (linear luminance x cos(incidence) / (z/z0)^exp), range limits 0.12-5 m.
2. **Densifier**: edge-aware least-squares solve (RGB-weighted neighbour weights, anchors as data terms, sparse LU), then optional blur, plus an RGB-luminance high-pass "texture leak" scaled by `leak_strength_m` and distance from the nearest anchor.
3. **Dense noise and confidence**: range/incidence dependent correlated noise; confidence score from anchor support distance, local anchor spread and dense-vs-anchor disagreement; thresholds fixed (plate-calibrated) or per-frame quantiles hitting target fractions.
4. **Presets** (`synth/lidar_v3_presets.json`, `LidarV3Params.preset(name)`, env `LIDAR_V3_PRESET`): `plate` (primary for plate work), `arkit_room` (ARKit room-scale fit, sanity/sensitivity only). Class defaults = `v3` variant (unfitted close-range constants).

Per-parameter provenance is in the field metadata (`LidarV3Params.provenance()`); summary:

| parameter(s) | value | provenance |
|---|---|---|
| grid 24x24, footprint 1.5 px, n_footprint 48, beam sd, cluster_m, edge_jump_m | | ASSUMPTION (576 from literature rows 1-3; geometry assumed) |
| guide_sigma 0.03, w_floor 1e-4, anchor_weight 200, blend_prob 0.2, edge_blur_px 0, jitter_frac 0.3 (preset plate / arkit_room) | | FIT on ARKitScenes room-scale (`eval/lidarsim_fit.py`, sweeps in `results/lidarsim/fit/`): matches edge width, RGB-edge following, band-pass survival; transferred to plate range as an assumption |
| phase_range 1.0, leak_strength 0.0004, leak_scale, leak_dist0 | | ASSUMPTION; the sweep showed no measurable effect of leak_strength 0.4-3 mm on any ARKit statistic, so texture leakage is UNCONSTRAINED by data |
| anchor_sigma_a/b, dense_sigma_m, dense_z_exp, z0 | 0.3 mm + 2 mm/m^2 z^2, 0.33 mm | ASSUMPTION at plate range (dense_sigma set so total random flat-patch RMS at 0.3 m = 0.44 mm; that target is not sourced; real plates show 0.15 mm in the label-free definition); `arkit_room` uses b 0.5 mm/m^2, dense 0.1 mm: FIT to the ARKit fine-scale residual |
| bias_amp 0.5 mm; `arkit_room`: 5 mm + 8 mm/m | | `arkit_room` FIT to ARKit MAD vs range, but this error is dominated by reference registration and the 16 mm offset: NOT a sensor-precision estimate (Aalto: 1.1 mm at 1 m) |
| signal model: z0 0.3 m, thr 0.004, width 0.7, p_drop_max 0.5, exp 2 (arkit_room: exp 1) | | ASSUMPTION; exp 2 gave 14 % low confidence at room scale vs 4.4 % real, hence the room preset |
| conf thresholds / targets | plate: 0.7 % conf 1 + 0.3 % conf 0 | total 1.0 % = real plates (conf-2 share 0.990); the split is an assumption; room: 5.0 % + 1.65 % full-frame targets, which realise 3.1 + 0.95 % on reference-valid pixels = real 3.3 + 1.07 % |
| min/max range 0.12 / 5 m, spec_lum, translucent bias | | ASSUMPTION (iphone_v2 values) |

Known model gaps: real low confidence is spatially contiguous patches, v3 confidence is score-thresholded per-pixel (not compared yet); per-frame quantile mode forces every frame to the same low-confidence share (real varies a lot per frame); fine-scale residual is ~1.4-1.6x the real one at the 0.75-1.5 px bands for `arkit_room`; temporal correlation of the error is not modelled beyond the persistent bias and per-frame dot phase.

## 3. Validation 1: ARKit frames, same frames real vs simulated
The simulator is run on the ARKit highres depth + wide RGB of 120 of the 294 frames (10 per scene, `eval/lidarsim_sim_on_arkit.py`) and the identical statistics code measures real and simulated lowres depth (results `results/lidarsim/arkit_sim_*`, comparison `results/lidarsim/fit/arkit_compare.json`). Parameters were tuned on 2 frames per scene of the same 12 scenes (no held-out scenes: read the `arkit_room` column as a fit, the `plate` and `iphone_v2` columns as untuned):

| metric | real | iphone_v2 | v3 default | v3 plate | v3 arkit_room |
|---|---|---|---|---|---|
| conf 0 / conf 1 share (%) | 1.07 / 3.32 | 0.38 / 0.67 | 13.9 / 4.0 | 0.19 / 0.42 | 0.95 / 3.14 |
| MAD-sigma far from edges, all / 0.3-1 m (mm) | 13.6 / 9.5 | 2.1 / 2.0 | 7.1 / 3.1 | 7.6 / 3.6 | 15.6 / 10.9 |
| edge width, median profile (px) | 2.07 | 3.15 | n/a (no crossing) | 2.05 | 1.93 |
| fg / bg bleed (px) | 1.1 / 3.4 | 1.4 / 1.4 | 3.9 / 3.9 | 1.9 / 3.1 | 1.9 / 2.9 |
| RGB-edge following slope (r) | 0.50 (0.46) | 0.01 (0.06) | 0.37 (0.30) | 0.48 (0.49) | 0.47 (0.46) |
| band-pass slope sigma 0.75 px, <2 mm / 5-10 mm | 0.53 / 0.37 | 0.85 / 0.67 | 0.32 / 0.18 | 0.36 / 0.31 | 0.39 / 0.34 |
| band-pass slope sigma 3 px, <2 mm / 5-10 mm | 0.92 / 0.90 | 1.00 / 1.00 | 0.99 / 0.77 | 0.95 / 0.78 | 0.98 / 0.82 |
| fine-scale residual rms at 0.75 / 3 px (mm) | 1.72 / 1.98 | 0.49 / 0.38 | 2.89 / 2.34 | 3.24 / 2.85 | 2.73 / 2.85 |
| Spearman(conf, abs error) / (conf, edge distance) | -0.13 / 0.19 | -0.11 / 0.01 | -0.47 / 0.44 | -0.09 / 0.17 | -0.17 / 0.31 |

Reading: iphone_v2 keeps edges at 3.2 px but never follows RGB edges (slope 0.01 vs 0.50), over-preserves small bumps (0.85 vs 0.53) and has a fifth of the real error spread and a fifth of the real fine-scale residual at room scale. v3 with the fitted structure reproduces edge width, bleed, RGB following and bump survival within ~0.1 on the survival slopes, and its confidence is as weakly informative as the real one. The fine-scale residual is now ~1.5x too large, and the room-scale error magnitude needs the large `arkit_room` bias, which is not a sensor-precision claim.

## 4. Validation 2 (plate range): NOT RUN
v2 vs v3 vs real label-free statistics on plate-range scenes and depth error maps vs `gt/depth_clean` (edges of food items, small items, plate rim) need the kept raw renders (cluster). Staged: `scripts/bouchet/lidarsim_stage.sbatch` stages `labelfree`, `maps` (`eval/lidarsim_maps.py`).

## 5. Effect on volume conclusions: NOT RUN
Plan (all staged; scenes = the 60 tdsim scenes s903xxx with kept raw, GT masks and the shared SAM dump; DEV = scene number % 4 in 0,1 is primary, TEST reported separately; parameters were fitted on ARKit only, so frozen before any volume run): variants `lidar` (iphone_v2 baseline, GEN/scans), `v3p` (primary), `v3a`, `v3` (defaults), `v3p_g16`/`v3p_g36` (dot-density), `v3p_noleak`, `v3p_noanchornoise`; arms `<variant>_sam`, `<variant>_gt` through `eval.tdsim_run` (adopted C1 volume arm, learned correction OFF: `eval.lidarsim_score` reads uncorrected volumes only), poses = shared exported ARKit poses, plus a GT-pose/clean-depth reference (`lidclean`, from the tdsim variants). Scoring `eval/lidarsim_score.py`: strict per-item APE, per-name, per-scan (dish) with scene-clustered bootstrap CIs and N, splits by GT-volume tertile and thin (< 15 mm) vs thick, paired v3 - v2 differences, GT-mask - SAM-mask contrast per sensor (PAIRS), TrueDepth-vs-LiDAR contrast if the tdsim `td` arm is available. Thin/thick threshold 15 mm and the DEV-primary rule are fixed here before any result.

## 6. Run (when ssh is back)
```
SHA=$(git rev-parse --short=8 HEAD); git archive HEAD pipeline scripts | ssh ... "mkdir -p $S/lidarsim/code_$SHA && tar -x -C $S/lidarsim/code_$SHA"; copy data/density from $P/tdsim/code_*/data
export CODE=$S/lidarsim/code_$SHA NSHARD=8 VARIANTS=v3p,v3a,v3,v3p_g16,v3p_g36,v3p_noleak,v3p_noanchornoise
sbatch --array=0-7 --job-name=lidarsim_make --export=ALL STAGE=make ...     # (export STAGE first; --export=ALL only)
STAGE=lists; STAGE=run VARIANT=lidar|v3p|... COND=sam|gt; STAGE=score ARMS=... BASE=lidar_sam SPLIT=dev OUTN=dev_sam; STAGE=labelfree; STAGE=maps SCENE=s903000
```
Also needed: retrieve `$S/lidarsim/out/` (job 35544804: temporal and dense-sequence ARKit statistics, with real intrinsics) to `results/lidarsim/arkit_full/`; run `pytest tests/test_lidar_profiles.py tests/test_simv2_regression.py` on the cluster env (the two iphone_v2 bit-identity tests need open3d, absent locally; the lidar_v3 agent verified bit-identity against the pre-change `lidar.py` locally).

## 7. Unverified
Plate-range behaviour of every fitted number; the 24x24 regular grid; anchor-vs-network split of the real pipeline; texture leakage (no data constraint); 4:3 anisotropic dot pitch; confidence spatial structure; temporal error correlation; the Faro reference's own error (the -16 mm offset may be reference or sensor); that effects on volume transfer from ARKit-tuned structure to a 0.3 m plate; all of sections 4 and 5.
