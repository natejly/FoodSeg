# lidar_v3: sparse-dToF + RGB-guided upsampling LiDAR model (opt-in)

Update (follow-up, sections 8-12): the v3 plate preset used for sections 4-5 is mis-calibrated at plate range; a calibrated `lidar_v3b` (sections 8-9) changes the answer on the signed bias (+10.5 to +13.9 % instead of +7 %, section 10) and the component budget is compared across sensors in section 11.

Status 2026-12-03 (updated after the cluster came back): model, tests, evidence base, ARKitScenes validation (incl. temporal statistics), plate-range label-free validation, error maps and the paired volume comparison (57 tdsim scenes, 172 scored items) are done. Cluster code `$S/lidarsim/code_d5c943af` = commit d5c943af; all outputs on scratch `$S/lidarsim/` (runs, var, results, maps, labelfree), small result files in `results/lidarsim/`.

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

Full rerun with real intrinsics and the dense raw sequences (3 scenes, 10 Hz bursts; `results/lidarsim/arkit_full/`, job 35585560; the first run 35544804 failed because the zips extracted nested, 0 frames): the far-from-edge error stats are unchanged by the real intrinsics (MAD 13.6 mm). Temporal: correlation of the pose-warped error (lowres minus Faro reference) between frames separated by 0.1 / 0.2 / 0.3 / 0.6 / 0.9 s is 0.55 / 0.47 / 0.39 / 0.30 / 0.22 (frame-mean removed 0.55 / 0.45 / 0.37 / 0.29 / 0.22; same-pixel unwarped 0.35 / 0.22 / 0.15 / 0.08 / 0.02), so the error is largely persistent in the world frame (bias-like, partly reference error), not white per frame. lidar_v3 has a world-frame persistent bias plus independent per-frame anchor/dense noise; its temporal correlation was not measured against this (the ARKit simulation used c2w = identity), unverified.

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

## 4. Validation 2 (plate range)
### 4a. Label-free statistics, 2 real plate scans vs 24 simulated scans (576 frames) per variant
`results/lidarsim/labelfree_plate/summary.md` (cluster job lidarsim_labelfree/2; scenes differ from the real ones; only 2 real scans; sim variants = tdsim s903xxx DEV scenes re-finalized). Selected rows (mean over scans):

| statistic | real | iphone_v2 | v3 default | v3p (primary) | v3a |
|---|---|---|---|---|---|
| conf 2 share | 0.9895 | 0.9636 | 0.9824 | 0.9897 | 0.9333 |
| low-conf pixels touching another low-conf pixel | 0.995 | 0.217 | 0.977 | 0.971 | 0.985 |
| mean abs residual vs 7x7 median on low-conf non-edge px (mm) | 0.54 | 3.12 | 1.19 | 0.92 | 0.51 |
| flat 9x9 patch RMS median (mm) | 0.150 | 0.571 | 0.576 | 0.643 | 0.677 |
| 3 px high-pass sigma (mm) | 0.227 | 0.381 | 0.658 | 0.700 | 0.622 |
| PSD slope 0.2-0.5 cycles/px | -2.38 | -0.48 | -3.89 | -3.25 | -3.17 |
| PSD at 0.3 cycles/px (mm^2) | 0.039 | 0.571 | 0.513 | 0.974 | 0.725 |
| edge width median (px) / share <= 1.5 px | 3.38 / 0.002 | 4.02 / 0.001 | 3.59 / 0.060 | 2.59 / 0.330 | 2.52 / 0.337 |
| edge RGB-gradient rank | 0.945 | 0.730 | 0.698 | 0.728 | 0.742 |
| corr(log depth grad, RGB grad) | 0.427 | 0.318 | 0.375 | 0.458 | 0.445 |
| temporal sigma 3-6 cm baseline (mm) | 1.88 | 2.76 | 2.60 | 2.60 | 2.88 |

Reading. What v3 fixes at plate range: the spatial structure of low confidence (contiguous patches, as real; v2 was speckle, 0.22) and the conf-2 share. What it does NOT fix, and what is worse than v2: the fine-scale noise level is 4x the real one in the flat-patch definition (0.64 vs 0.15 mm, v2 0.57) and the power at 0.3 cycles/px is 25x real (v2 15x); its spectrum slope is steeper than real (-3.3 vs -2.4; v2 -0.5 is flatter). Edges are too sharp at plate range (33 % of edges <= 1.5 px wide vs 0.2 % real; the ARKit-fitted edge sharpness does not transfer to plates, where real edges are 3.4 px wide) and the edge-RGB rank (0.73) is far below real (0.945). Ablations (v3p_noleak, v3p_noanchornoise: same patch RMS 0.643 / 0.633, same PSD) show the excess fine-scale power comes from the dense noise and the sharp-guide solver, not from texture leakage or anchor noise. The "plate" preset therefore matches ARKit structure but is mis-calibrated for plate-range noise and edge width; it was frozen before the volume runs and not retuned afterwards (see 7).

### 4b. Error maps vs gt/depth_clean (scenes s903000, s903004, s903008, s903029, s903033, frames 3 and 12)
Figures and per-region numbers: `results/lidarsim/maps/*.png|json` (median over 10 frame-panels; error = depth - clean, clean-depth-derived regions; MAD-sigma / RMS in mm):

| region | iphone_v2 | v3p | v3a |
|---|---|---|---|
| flat | 1.98 / 2.13 | 1.13 / 2.58 | 5.96 / 6.84 |
| plate rim | 2.31 / 2.73 | 2.33 / 5.74 | 6.60 / 8.18 |
| small-object proxy | 1.86 / 2.23 | 2.02 / 4.53 | 6.54 / 7.74 |
| edge band | 6.70 / 8.70 | 6.01 / 10.95 | 10.45 / 12.92 |

By eye (s903000): v2 errors are smooth low-frequency blobs plus thin lines on the plate rim and item outlines; v3p errors are quieter on flat areas but have item-sized +-10 mm lobes (food items partly pulled toward the plate level, dark halos around them) and speckle in the table region; v3a has large +-10 mm patches (the room-scale bias terms).

## 5. Effect on volume conclusions (paired, tdsim s903xxx, 57 scenes / 172 scored items; DEV = scene number % 4 in 0,1 = 29 scenes / 93 items, TEST 28 / 79)
Setup actually run: adopted C1 volume arm via `eval.tdsim_run` (SAM 3 masks from the shared dump = `sam`; GT instance masks = `gt`; oracle names; shared exported ARKit poses; learned correction OFF, raw volumes), arms re-run from scratch under one code version (d5c943af) for iphone_v2 (`lidar`), `lidar_v3` plate preset (`v3p`, primary), room-scale preset (`v3a`), class defaults (`v3`), TrueDepth (`td`), noise-free LiDAR grid (`lidclean`), plus ablations. Scoring `eval/lidarsim_score.py`: strict item APE (missed = 100 %; none missed), per-name, per-scan (dish), scene-clustered bootstrap CIs (10000), same rows paired. Raw tables: `results/lidarsim/volume/{main_dev,main_test,main_all,abl_dev,abl_all,gt4_*}/summary.{md,json}`. The pre-registered thin threshold (vertical extent < 15 mm) selected NO item (all items are taller), so the thin/thick split is reported post hoc as height tertiles (<= 34 / 34-41 / > 41 mm; flat = tertile 1). The earlier "25 DEV scenes, 15 % / 18 % with and without correction" figures were on other scenes and are not directly comparable; the iphone_v2 baseline here is 17.1 % [12.9, 22.2] over 57 scenes.

Median strict item APE % [95 % CI], all 57 scenes (172 items):

| sensor arm | SAM masks | GT masks | signed bias, SAM masks (median %) | dish APE, SAM masks |
|---|---|---|---|---|
| iphone_v2 | 17.1 [12.9, 22.2] | 18.0 [13.2, 23.5] | +15.9 [10.2, 21.9] | 16.7 [8.4, 23.3] |
| lidar_v3 plate (primary) | 16.6 [12.0, 22.5] | 15.7 [12.7, 21.0] | +7.3 [1.4, 15.5] | 15.8 [9.8, 22.3] |
| lidar_v3 class defaults | 14.5 [10.9, 17.8] | 13.1 [10.5, 18.1] | +8.0 [1.8, 13.5] | 13.1 [10.3, 18.1] |
| lidar_v3 arkit_room | 23.6 [20.4, 27.5] | 22.1 [18.2, 24.7] | +16.2 [7.0, 22.0] | 20.8 [16.9, 25.6] |
| TrueDepth (td) | 16.3 [12.2, 22.7] | 17.3 [12.2, 24.6] | +14.1 [7.9, 21.9] | 15.6 [8.8, 21.8] |
| noise-free LiDAR grid | 13.0 [10.8, 17.0] | 13.2 [10.2, 17.7] | +8.3 [-1.4, 15.5] | 9.3 [7.7, 13.7] |

Paired differences (A - B, negative = A better; delta of medians [CI]; "mean" = mean per-item difference), all 57 scenes:
- v3 plate - iphone_v2, SAM masks: -0.5 [-5.1, 6.4] (mean -2.0 [-6.1, 2.1]); GT masks: -1.5 [-5.9, 4.3]. No detectable change in APE. By split: bowl -8.1 [-15.7, 6.2], plate -1.4 [-4.6, 4.4], small +3.2 [-10.3, 14.6], large -4.5 [-11.9, 3.6], flat +0.3 [-13.0, 8.9], tall +1.3 [-3.5, 5.7] (all CIs include 0).
- v3 class defaults - iphone_v2 (SAM): -2.6 [-7.1, 2.3], mean -4.4 [-7.6, -1.2] (small improvement in the mean); bowl -14.2 [-18.7, -1.5].
- v3 arkit_room - iphone_v2 (SAM): +6.5 [1.5, 11.2], mean +7.0 [2.6, 11.2]; plate items +9.7 [6.3, 16.2], tall +11.9 [4.2, 19.0]: the large room-scale bias terms hurt, significantly.
- Signed error: iphone_v2 over-estimates volume (+15.9 %); v3 plate +7.3 %, noise-free grid +8.3 %: the sensor model sets the bias, not the APE (v3 defaults +8.0 %; arkit_room stays at +16.2 %). Dish signed median 16.7 -> 9.0 %.
- Dot density (v3p_g16 / v3p / v3p_g36 = 256 / 576 / 1296 dots, SAM, all scenes): 17.5 / 16.6 / 14.7 %; g16 - v3p +0.9 [-4.4, 7.1] (plate items +5.0 [-1.1, 12.0], mean +7.2 [3.0, 11.9]); g36 - v3p -1.9 [-6.0, 1.5]. Sparser dots hurt plate items, denser help slightly.
- Ablations: no texture leak 16.7 % (= v3p), no anchor noise/bias 17.7 % (+1.1 [-1.7, 3.0] vs v3p): neither random-error source moves volume.

Do the earlier conclusions hold under v3?
1. GT masks do not help: yes. GT - SAM, all 57 scenes: iphone_v2 +0.9 [-1.3, 3.8]; v3 plate -0.9 [-4.2, 1.5]; v3 defaults -1.5 [-3.2, 0.8]; v3 arkit_room -1.5 [-5.0, 1.5]; TrueDepth not tested separately here beyond the table (17.3 vs 16.3). No sensor shows an effect larger than ~2-4 points; the CIs exclude benefits above ~5 points.
2. Depth matters (poses were NOT varied here: all arms share the exported poses, so "poses matter" is neither supported nor contradicted by this run): replacing the sensor by noise-free depth lowers APE: iphone_v2 - clean +4.1 [-0.1, 7.9] (mean +4.0 [1.1, 6.9]); v3 plate - clean +3.6 [-0.8, 9.1] (mean +1.9 [-1.6, 5.5]). Direction holds under v3, but v3 plate is closer to clean than v2 and the CI touches 0 in both.
3. TrueDepth vs LiDAR indistinguishable: yes, under both: td - iphone_v2 -0.8 [-3.9, 4.0] (GT masks -0.7 [-4.8, 4.4]); td - v3 plate -0.3 [-5.7, 5.5] (GT +1.7 [-3.3, 7.1]); the CIs resolve differences of about 4-6 points only.
New under v3 (SUPERSEDED by sections 10-11: the v3 plate preset was mis-calibrated, with 4x the real fine-scale noise; under the calibrated lidar_v3b the over-estimate is +10.5 to +13.9 %, not +7 %): (a) the +16 % systematic over-estimate of iphone_v2 halves under v3 plate (7 %), i.e. part of it was sensor-model-specific; (b) results are sensitive to the persistent low-frequency bias of the sensor model (arkit_room +6.5 points), which is the least-constrained quantity at plate range (no real plate ground truth for depth).

## 6. Reproduce
Deploy `git archive HEAD pipeline scripts` + `data/density` to `$S/lidarsim/code_<sha>`; stages of `scripts/bouchet/lidarsim_stage.sbatch` (export variables, `--export=ALL`): `make` (array 0-7, VARIANTS=v3p,v3a,v3,v3p_g16,v3p_g36,v3p_noleak,v3p_noanchornoise), `lists`, `run` (VARIANT, COND), `score` (ARMS, BASE, PAIRS, SPLIT, OUTN), `labelfree`, `maps`. The ARKit tools: `eval/lidarsim_arkit_stats.py`, `eval/lidarsim_sim_on_arkit.py`, `eval/lidarsim_fit.py`. Cluster pytest of the iphone_v2 bit-identity tests did not run: they skip because the archive has no git history (6 skipped, 31 passed). Independent local check instead (script in this session, not committed): `lidar.simulate` at HEAD vs `git show 0c88be30^:pipeline/synth/lidar.py` for iphone_v2 / iphone_v1 / legacy, 3 seeds each, depth, smooth_depth, conf, clean and RNG state all bit-identical.

## 7. Unverified / open
Plate-range noise and edge-width calibration of lidar_v3 (4a: 4x flat-patch noise, edges too sharp) was NOT corrected and the volume runs use that uncorrected preset; real plate error structure (bias, correlation in time) has no ground-truth depth, so the persistent-bias amplitude is an assumption that demonstrably matters (arkit_room); the thin-structure claim is untested (no item < 15 mm; flat items are 34 mm or less); poses were not varied; temporal correlation of v3 error not compared with the ARKit numbers; texture leakage unconstrained; 24x24 regular grid, dot pitch; the Faro reference's own error; only 57 scenes, CIs of +-4-6 points; ARKit tuning had no held-out scenes; TrueDepth arms use the tdsim variants as they were.

## 8. lidar_v3b: plate-range calibration (PRE-DECLARED 2026-12-03, written and committed before any v3b run)

Purpose. Section 4a shows the v3 `plate` preset is mis-calibrated at plate range (flat-patch RMS 0.64 vs 0.15 mm real, 33 % of edges <= 1.5 px vs 0.2 % real, edge-RGB rank 0.73 vs 0.945), so it cannot serve as the reference sensor for the question "which volume-error components are sensor-model artefacts" (section 9). `lidar_v3b` = the same model with parameters re-set to match the statistics below. This is CALIBRATION, not validation: there is no held-out real scan (2 real plate scans, 12 ARKit room scenes; every real number below is also a fitting target). A match therefore shows that the model family CAN reproduce those statistics, not that it predicts any other real scan.

### 8.1 Targets (values copied from `results/lidarsim/labelfree_plate/summary.json` real group, `results/lidarsim/arkit/` and `results/lidarsim/arkit_full/`)
Plate-range targets (2 real iPad14,3 scans, label-free tool; mean over the 2 scans, [min, max] in brackets; simulated side = the same tool on 12 tdsim DEV scenes x 24 frames):

| id | statistic | real target | pass rule (declared now) |
|---|---|---|---|
| P1 | flat 9x9 patch RMS median | 0.150 mm [0.142, 0.158]; by range 0.2-0.3 / 0.3-0.4 / 0.4-0.5 m: 0.189 / 0.144 / 0.183 | total within 0.105-0.21 mm (ratio 0.7-1.4) |
| P2 | 3 px high-pass sigma | 0.227 mm | within 0.16-0.32 mm |
| P3 | residual PSD slope 0.2-0.5 cycles/px; PSD at 0.3 cycles/px | -2.38 [-2.94, -1.83]; 0.039 mm^2 [0.030, 0.048] | slope within +-0.5; level within a factor 2 |
| P4 | edge width median; share of edges <= 1.5 px | 3.38 px; 0.0024 | median within +-0.5 px; share <= 0.01 |
| P5 | edge RGB-gradient rank; corr(log depth grad, RGB grad) | 0.945; 0.427 | rank >= 0.90; corr within +-0.08 |
| P6 | conf 2 / conf 1 / conf 0 shares | 0.9895 / 0.0081 / 0.0024 | each within a factor 1.5 (per-frame quantile mode, targets set to these) |
| P7 | low-conf pixels touching another low-conf pixel; mean abs residual vs 7x7 median on low-conf non-edge px | 0.995; 0.54 mm | clustering >= 0.97; residual within 0.35-0.8 mm |
| P8 | temporal sigma of the multi-view residual, 3-6 cm baseline | 1.88 mm | within 1.3-2.6 mm |

ARKit room-scale targets (12 scenes, `lidarsim_arkit_stats` on the real lowres depth; the simulated side runs `eval/lidarsim_sim_on_arkit.py` on the Faro depth + RGB, 10 frames per scene): A1 edge 10-90 % width of the median profile 2.07 px (pass +-0.4), fg/bg bleed 1.1 / 3.4 px (+-1 px); A2 depth-edge vs RGB-edge regression slope (rigid offset removed) 0.50, r 0.46 (slope within +-0.1); A3 band-pass survival, DoG sigma 0.75 / 1.5 / 3 px, bumps < 2 mm: 0.53 / 0.77 / 0.92 and 5-10 mm: 0.37 / 0.66 / 0.90 (each within +-0.12); A4 Spearman(confidence, abs error) -0.13 and (confidence, edge distance) 0.19 (each within +-0.1). ARKit confidence SHARES (1.07 / 3.32 %) are room-scale facts and are not targets at plate range. Where a plate-range target and an ARKit target disagree (the plate-scene edge width of 3.4 px vs the ARKit profile width of 2.1 px use different definitions), the plate-range target has priority and the other is reported as unmatched.
Temporal error correlation (reported, not fitted): real, ARKit room scale, pose-warped error vs the Faro reference between frames 0.1 / 0.2 / 0.3 / 0.6 / 0.9 s apart: 0.55 / 0.47 / 0.39 / 0.30 / 0.22 (`results/lidarsim/arkit_full`, `e_temporal.pooled_over_scenes`, 3 scenes). The real values include the static error of the reference, so they are an upper bound on the sensor's own persistent-error share. The same estimator is applied to the simulated scans (error vs `gt/depth_clean`, pose-warped with the true poses) and reported next to it for v2, v3, v3b at each bias level; no pass rule, because the real number is contaminated.

### 8.2 What is fitted on what, and the procedure
- Fitted on the 2 real plate scans: dense-noise level / range exponent / correlation (dense_sigma_m, dense_z_exp, dense_blur_px), anchor noise a, b, edge blur and guide settings (edge_blur_px, guide_sigma, w_floor, anchor_weight), confidence targets (P1-P8). Fitted on the 12 ARKit scenes: the same edge parameters jointly (A1-A4); where the two sets conflict P4/P5 win. Not fitted: dot grid (24x24), footprint, dropout model, leak strength (unconstrained, left at the v3 default), signal-model range exponent (2.0; the room-scale 1.0 is not used).
- Procedure: coordinate search on a fixed small grid per parameter group, noise group first (P1-P3, ablation says it is dense noise + solver), then the edge group (P4, P5, A1-A4), then confidence targets, then a joint check; label-free tool on 12 tdsim DEV scenes (sorted DEV ids, first 12) for the plate side, ARKit simulation for the ARKit side. No volume number is computed, looked at, or used until the preset is frozen; the volume jobs (section 9) only start after the frozen preset file is committed (its commit hash is quoted there). TEST scenes (scene number % 4 in 2,3) are never used for any fit; the plate-side simulated inputs are DEV scenes only.
- Frozen artefact: `pipeline/synth/lidar_v3_presets.json` entry `v3b` (+ three bias-level entries), opt-in profile name `lidar_v3b`; `lidar_v3`, `iphone_v2`, `iphone_v1`, `legacy` and the class defaults stay bit-identical (committed check script `pipeline/tools/lidarsim_bitident_check.py`).

### 8.3 Persistent bias (no plate ground truth: sensitivity, not a fitted value)
There is no real plate ground-truth depth, so the amplitude of the persistent smooth world-frame bias (`bias_amp_m`, rms; scales 6 / 30 mm as in iphone_v1) is an assumption. It is run at three fixed levels, chosen now from the published bounds and not tuned: low = 0.5 mm (the v3 default; Aalto's repeatability std 0.54 mm at 0.5 m is the only close-range sensor figure), nominal = 1.5 mm (geometric mean of the bounds), high = 4.8 mm (the ARKit error MAD at 0.3-0.5 m range against the Faro reference, `results/lidarsim/arkit/err_by_range.csv`, an UPPER bound because it contains the reference's own error). Everything else is identical across the three levels. All volume results are reported per level; no level is selected by its volume outcome.

## 9. lidar_v3b: what was calibrated, what matched (frozen at commit c9dc2713, before any v3b volume run)

Sweep log (label-free tool, 12 DEV tdsim scenes x 24 frames, `results/lidarsim/calib/report_r1..r6.md`, configs `configs_r*.json`; ARKit edge sweeps `arkit_e*.json`). What each round showed, in order:
- r1 (dense noise level / blur): lowering the dense noise 3-5x barely moved flat-patch RMS (0.62 -> 0.50 mm): the floor was not the noise.
- r2/r3 (guide sigma, w_floor, anchor_weight, edge blur): no effect on the floor either (0.39 mm for every solver setting). Sharp edges (edge_blur 0) fail P4 (30-39 % of edges <= 1.5 px, the noise-free grid itself has 30 %); edge_blur 0.8-1.2 passes it.
- r4 (switch-off ablation: bias, albedo weighting, anchor noise, dense noise, blend all off): patch RMS stayed 0.37 mm (noise-free grid 0.036 mm), temporal sigma 2.7 mm (noise-free 1.88 mm). So the floor came from the densifier. Diagnosis on synthetic tilted planes (tests/test_lidar_v3.py::test_inverse_depth_bilinear...): the disc data term put each anchor's depth up to 0.5 px away from its true position (0.4 mm of bump on a 30-degree plane at 0.4 m, 1.2 mm at 60 degrees) and depth interpolation of an oblique plane is not exact (1/z is linear in the image, z is not).
- r5: the two opt-in densifier options `data_bilinear` (sub-pixel bilinear data rows) and `densify_inverse` (interpolate 1/z) remove the floor: noise-free patch RMS 0.18 mm vs 0.37 (plane error on synthetic planes 0.001-0.004 mm at 1280x960 render resolution). Anchor noise 0.1 mm + small dense noise then give the declared flat-patch range.
- r6: edge blur 1.0 px, low-confidence noise multiplier 6 (real low-confidence pixels are 4.4x noisier than confidence-2 pixels: 0.54 vs 0.12 mm), persistent bias moved to the 30 mm scale only (`bias_mix` (0, 1): a 6 mm-scale bias field is incompatible with the 0.15 mm flat-patch RMS) and range exponent of the dense noise 0.5 (real patch RMS is nearly range-flat). The quantile confidence targets of the plate preset (0.7 % + 0.3 %) were kept: they already pass P6.
Frozen presets `v3b_low` / `v3b_nom` / `v3b_high` in `synth/lidar_v3_presets.json` (identical except the persistent bias amplitude 0.5 / 1.5 / 4.8 mm); profile name `lidar_v3b`; unit tests in `tests/test_lidar_v3.py`; bit-identity of iphone_v2 / v1 / legacy and of v3 defaults / plate preset against the earlier commits: `pipeline/tools/lidarsim_bitident_check.py` (committed; ALL BIT-IDENTICAL).

Match table, plate range (2 real plate scans; simulated = same 12 DEV scenes; `results/lidarsim/calib/report_final.md`; sim_lidar = iphone_v2, sim_v3 = v3 class defaults, sim_v3p = v3 plate preset; nominal bias level shown, low / high differ by <= 0.03 mm on these rows):

| id | statistic | real | noise-free grid | iphone_v2 | v3 defaults | v3 plate | v3b nominal |
|---|---|---|---|---|---|---|---|
| P1 | flat 9x9 patch RMS (mm); pass 0.105-0.21 | 0.150 | 0.036 | 0.526 | 0.564 | 0.620 | 0.186 PASS |
| P2 | 3 px high-pass sigma (mm); 0.16-0.32 | 0.227 | 0.068 | 0.355 | 0.642 | 0.677 | 0.263 PASS |
| P3a | PSD slope 0.2-0.5 c/px; +-0.5 | -2.38 | -3.14 | -0.41 | -3.87 | -3.26 | -8.15 FAIL |
| P3b | PSD at 0.3 c/px (mm^2); factor 2 | 0.039 | 0.335 | 0.49 | 0.46 | 0.85 | 0.055 PASS |
| P4a | edge width median (px); +-0.5 | 3.38 | 1.80 | 3.84 | 3.47 | 2.19 | 3.68 PASS |
| P4b | share of edges <= 1.5 px; <= 0.01 | 0.0024 | 0.298 | 0.0011 | 0.059 | 0.365 | 0 PASS |
| P5a | edge RGB-gradient rank; >= 0.90 | 0.945 | 0.842 | 0.759 | 0.722 | 0.763 | 0.828 FAIL |
| P5b | corr(log depth grad, RGB grad); +-0.08 | 0.427 | 0.399 | 0.325 | 0.382 | 0.476 | 0.468 PASS |
| P6 | conf 2 / 1 / 0 share; x1.5 | 0.9895 / 0.0081 / 0.0024 | 1 / 0 / 0 | 0.966 / 0.027 / 0.0074 | 0.993 / 0.003 / 0.004 | 0.990 / 0.0070 / 0.0030 | 0.990 / 0.0070 / 0.0030 PASS |
| P7a | low-conf px touching low-conf px; >= 0.97 | 0.995 | n/a | 0.204 | 0.973 | 0.969 | 0.972 PASS |
| P7b | residual vs 7x7 median, low-conf (mm); 0.35-0.8 | 0.537 | n/a | 3.02 | 1.11 | 0.91 | 0.440 PASS |
| P8 | temporal sigma 3-6 cm (mm); 1.3-2.6 | 1.88 | 1.88 | 2.84 | 2.88 | 2.83 | 2.68 FAIL |
| | targets passed (of 14) | | 3 | 3 | 4 | 4 | 11 |

(P6 counts as three rules; the 14 counts the rules of `eval/lidarsim_calib.py::TARGETS` that are not informational.) Unmatched: P3a (the simulated residual spectrum is far steeper than real; the power sits at the anchor-lattice harmonics 0.1-0.2 cycles/px, the interpolator is smoother than the real upsampler at 0.5 c/px), P5a (content-limited: even the noise-free grid reaches 0.842 < 0.90 on these renders, so the declared rule was unattainable; v3b sits at 0.828), P8 (multi-view residual 2.68 mm vs 1.88 = the noise-free value: v3b is worse than the noise-free grid because the 24x24 anchor interpolation does not reconstruct curved items as well as the real sensor; it passes with 36x36 dots, 2.26 mm, variant `v3b_nom_g36`, at the price of fitting the anchor count, which was declared not fitted, so the main v3b keeps 24x24).

ARKit room scale (12 scenes, 120 frames, real vs simulated with the same estimator; `results/lidarsim/arkit_sim_v3b_nom`): A1 edge profile width real 2.07 px, iphone_v2 3.15, v3 plate 2.05, v3b 4.08 FAIL (plate range wins, as declared; bleed fg / bg 1.6 / 3.9 px vs real 1.1 / 3.4, PASS); A2 RGB-edge following slope real 0.50, v2 0.01, v3 plate 0.48, v3b 0.52 PASS; A3 band-pass survival (0.75 / 1.5 / 3 px, bumps < 2 mm) real 0.53 / 0.77 / 0.92, v2 0.85 / 0.995 / 1.0, v3b 0.21 / 0.54 / 0.92 (small scales over-smoothed: FAIL at 0.75 and 1.5 px, PASS at 3 px); A4 Spearman(conf, abs error) real -0.13, v2 -0.11, v3b -0.10 PASS; (conf, edge distance) real 0.19, v2 0.01, v3b 0.16 PASS. This is calibration, not validation (no held-out scene for either data set).

Persistent-error persistence, indicative and not lag-matched (simulated frames are ~26 degrees apart, real ARKit frames 0.1 s; error vs `gt/depth_clean`, pose-warped with true poses; `results/lidarsim/terr/`; correlation at frame lag 1 / 2 / 3, pixel-weighted over 12 scenes): iphone_v2 0.47 / 0.40 / 0.36, v3 plate 0.34 / 0.29 / 0.26, v3b low / nominal / high 0.56 / 0.49 / 0.45, 0.60 / 0.53 / 0.49, 0.77 / 0.72 / 0.69; real ARKit (0.1 / 0.3 / 0.9 s, room scale, upper bound because the reference error is static) 0.55 / 0.39 / 0.22. The simulated number is dominated by the deterministic edge / item error structure plus the persistent bias, so a low or nominal level of v3b is at least as persistent as the real upper bound; no level is excluded by this.

## 10. Volume under lidar_v3b (same 57 tdsim scenes / 172 items, same exported poses, same SAM dump and GT masks, learned correction OFF, pipeline fingerprint identical to the iphone_v2 arms: ff8cacd5...; `results/lidarsim/volume/v3b_{dev,test,all}/summary.{md,json}`; v3b parameters frozen at c9dc2713 before these runs)
Median strict item APE % [95 % scene-clustered CI] and signed bias, SAM masks / GT masks. DEV = 29 scenes / 93 items (primary), TEST = 28 scenes / 79 items (report only, nothing tuned on it), ALL = 57 / 172.

| sensor arm | ALL APE sam / gt | ALL signed % sam / gt | DEV APE sam / gt | DEV signed % sam / gt | TEST APE sam / gt | TEST signed % sam / gt |
|---|---|---|---|---|---|---|
| iphone_v2 | 17.1 [12.9, 22.2] / 18.0 [13.2, 23.5] | +15.9 [10.2, 21.9] / +15.5 [8.5, 23.2] | 17.3 / 20.2 | +17.2 / +17.6 | 16.9 / 15.4 | +13.5 / +13.9 |
| v3 plate (uncalibrated noise) | 14.5 / 13.1 | +8.0 / +8.1 | 15.6 / 13.9 | +8.8 / +10.0 | 13.9 / 12.3 | +5.9 / +6.0 |
| v3b low bias (0.5 mm) | 17.6 [12.4, 24.7] / 18.0 [12.3, 20.8] | +10.5 [5.3, 17.6] / +8.7 [4.0, 17.4] | 18.8 / 18.3 | +11.2 / +11.3 | 16.1 / 17.8 | +10.2 / +6.0 |
| v3b nominal (1.5 mm) | 19.1 [14.6, 25.1] / 17.2 [11.5, 20.6] | +12.1 [6.7, 16.5] / +9.9 [6.4, 17.5] | 21.4 / 17.1 | +13.9 / +13.5 | 16.2 / 17.4 | +11.2 / +8.6 |
| v3b high bias (4.8 mm) | 20.0 [15.9, 25.6] / 19.1 [15.1, 23.0] | +13.9 [9.4, 19.1] / +14.0 [10.7, 19.1] | 25.1 / 20.9 | +13.9 / +14.0 | 18.4 / 17.8 | +14.0 / +14.1 |
| v3b nominal, 36x36 dots | 15.8 [12.1, 21.7] / 17.4 [12.5, 23.5] | +12.1 / +13.6 | 15.6 / 16.1 | +12.2 / +12.5 | 16.7 / 19.0 | +10.9 / +14.0 |
| noise-free LiDAR grid | 13.0 [10.8, 17.0] / 13.2 [10.2, 17.7] | +8.3 [-1.4, 15.5] / +9.1 [2.2, 17.1] | 12.5 / 13.5 | +8.3 / +9.2 | 13.6 / 13.2 | +8.3 / +9.1 |

Paired differences of strict item APE (A - B, negative = A better; delta of medians [CI]; same (scene, item) rows):
- v3b - iphone_v2, SAM masks, ALL: low +0.5 [-4.3, 6.3], nominal +2.0 [-3.8, 8.2], high +2.8 [-1.9, 8.0]; GT masks: +0.9 [-4.1, 5.0], +0.1 [-6.2, 4.7], +2.0 [-2.9, 7.7]. DEV SAM: +1.6 [-5.1, 10.8], +4.1 [-5.3, 14.7], +7.8 [-3.9, 13.1]. TEST SAM: -0.7 [-8.5, 6.6], -0.7 [-6.8, 7.7], +1.5 [-5.2, 7.7]. No resolved change of APE under any bias level (v3b is not better than iphone_v2).
- v3b - noise-free, SAM masks, ALL: low +4.6 [-0.6, 10.7], nominal +6.1 [1.1, 11.6], high +7.0 [2.2, 12.4] (iphone_v2 - noise-free +4.1 [-0.1, 7.9]): the calibrated sensor is as far from, or farther from, noise-free depth than iphone_v2 is. The noise-free benefit (conclusion: depth matters) holds under v3b.
- bias level (v3b high - nominal, SAM, ALL): +0.9 [-3.8, 5.3]; low - nominal -1.5 [-5.1, 1.9]: APE does not resolve the level, the signed bias does (+10.5 / +12.1 / +13.9 %).
- GT masks - SAM masks (does segmentation help?): v3b low +0.5 [-4.6, 2.3], nominal -1.9 [-7.5, 1.2], high -0.9 [-3.9, 2.3]; iphone_v2 +0.9 [-1.3, 3.8]. Conclusion "GT masks do not help" holds at every bias level (all CIs include 0, none beyond ~7 points either way).
- dot density (36x36 - 24x24, v3b nominal, SAM, ALL: 15.8 vs 19.1 APE; paired v3b_nom_g36 - iphone_v2 -1.3 [-5.2, 3.6]): not resolved.

Reading. (1) The earlier headline "signed over-estimate halves under lidar_v3 (+15.9 -> +7.3 %)" does NOT survive calibration: with the plate-range-calibrated sensor the over-estimate is +10.5 / +12.1 / +13.9 % (low / nominal / high bias, SAM masks, ALL) against +15.9 % for iphone_v2 and +8.3 % for noise-free depth. So about 2-5 of the 16 points are iphone_v2-specific and the rest (about 10-14, i.e. at least 10 of 16) survives a sensor matched to real plate statistics; the v3 plate preset's lower bias came from its excess fine-scale noise (4x real), not from the sensor being more realistic. (2) The residual dependence on the persistent-bias amplitude (which has no real ground truth) is about 3 points of signed bias and about 1-3 of APE (CIs overlap): an assumption, bounded by the three levels. (3) APE ties across sensors, as before.

## 11. Component budget under three sensor models (DEV, 29 scenes, 93 items present in every arm; surfbias_run / surfbias_agg used unchanged; rung B = shipped sensing, rung P = GT poses with the sensor's depth; GT masks, oracle names, correction off; `results/lidarsim/budget/main/table.md`, bias levels `results/lidarsim/budget/bias_levels/table.md`)
Median % of V_true [scene-clustered 95 % CI]. The pipeline path of the SAME items depends on the sensor: iphone_v2 77 carve / 16 plane-closing (rung B) and 93 / 0 (rung P); v3b nominal 78 / 15 and 93 / 0; noise-free LiDAR grid 46 / 47 and 40 / 53 (the carve gate does not open on noise-free depth), so noise-free numbers below mix paths; per-path tables are in the files.

| component | B iphone_v2 | B v3b nominal | B noise-free | P iphone_v2 | P v3b nominal | P noise-free |
|---|---|---|---|---|---|---|
| support | 1.8 [0.2, 4.4] | -0.0 [-1.7, 0.6] | 4.3 [1.5, 7.6] | 0.6 [0.0, 3.1] | 0.2 [-0.2, 2.8] | 0.8 [0.0, 3.4] |
| top | -0.3 [-2.7, 2.3] | -2.7 [-8.3, 2.9] | 0.1 [-2.0, 1.1] | -2.9 [-4.2, -2.2] | -9.3 [-12.0, -7.2] | 0.5 [-0.3, 0.9] |
| side | 1.6 [-1.2, 4.6] | 3.0 [-0.4, 6.4] | 4.6 [1.3, 8.2] | -2.1 [-3.6, -0.8] | -2.7 [-5.7, -0.2] | 1.8 [-1.5, 9.6] |
| bottom_vis | 1.4 [0.9, 2.0] | 1.4 [0.7, 1.9] | 1.6 [0.8, 2.2] | 0.5 [0.3, 1.2] | 1.1 [0.7, 1.5] | 0.8 [0.0, 2.2] |
| hidden | 10.3 [7.9, 11.9] | 5.6 [3.7, 8.2] | 9.9 [8.2, 12.2] | 10.3 [7.8, 11.9] | 7.5 [5.7, 11.0] | 10.0 [8.1, 12.7] |
| hidden_model | -7.2 [-8.8, -5.9] | -7.0 [-9.0, -6.4] | -16.7 [-19.2, -7.3] | -6.1 [-7.1, -5.7] | -6.3 [-7.2, -6.1] | -17.9 [-19.8, -7.4] |
| far | 4.9 [3.3, 10.0] | 7.6 [3.8, 11.6] | 6.4 [2.9, 12.8] | 3.3 [1.9, 7.6] | 4.1 [2.7, 7.2] | 3.3 [1.8, 6.2] |
| shell | 3.6 [2.6, 4.2] | 6.2 [4.6, 7.6] | 0.0 [0.0, 0.8] | 4.0 [3.7, 4.3] | 6.7 [5.9, 7.3] | 0.0 [0.0, 0.4] |
| mesh_closing | 0.0 | 0.0 | 0.0 [-17.3, 0.0] | 0.0 | 0.0 | -10.3 [-17.1, 0.0] |
| TOTAL signed | +17.6 [6.6, 30.1] | +13.5 [6.4, 19.8] | +9.2 [-1.0, 18.9] | +13.0 [8.2, 20.0] | +2.8 [-1.2, 9.4] | +2.5 [-3.1, 10.6] |
| strict APE | 20.2 [13.0, 30.1] | 17.1 [11.5, 26.4] | 13.5 [9.2, 21.7] | 14.6 [10.6, 20.3] | 14.7 [10.6, 19.0] | 10.6 [7.3, 13.5] |
| group hidden + hidden_model | +1.8 [-2.4, 4.7] | -2.6 [-6.0, -0.2] | -3.1 [-7.9, 1.4] | +3.3 [2.1, 5.5] | +1.3 [-0.2, 3.7] | -3.0 [-9.8, 0.2] |

(neighbour and deep are <= 0.1 / -0.9 % everywhere; residual ~0.) Paired per-item differences of v3b nominal - iphone_v2 (same items), rung B: support -1.46 [-7.00, -0.07], top -1.95 [-7.15, 1.22], hidden -2.43 [-5.39, -1.15], far +0.50 [-0.20, 1.30], shell +1.99 [0.86, 3.04], TOTAL -3.43 [-8.92, 4.19]; rung P: top -6.12 [-7.99, -4.03], hidden -1.20 [-2.51, -0.31], shell +2.24 [1.66, 2.88], deep -0.83 [-1.37, -0.45], TOTAL -8.73 [-15.66, -3.72]. Bias levels (rung B, v3b low / nominal / high): hidden 6.7 / 5.6 / 6.4, far 6.7 / 7.6 / 6.5, shell 5.9 / 6.2 / 6.2, hidden group -3.6 / -2.6 / -2.5, TOTAL +11.3 / +13.5 / +13.9: none of the component conclusions below depends on the level.

Which components are sensor-model artefacts and which survive under the calibrated sensor (stated for the MAIN/surfbias and FARFIX work):
- SURVIVE (the same within the CIs under iphone_v2, calibrated v3b and noise-free depth, i.e. not a simulator artefact): `far` (B +4.9 / +7.6 / +6.4 %, P +3.3 / +4.1 / +3.3 %: noise-free depth still carries it and the calibrated sensor has more of it than iphone_v2, so a far fix fitted on iphone_v2 scenes is targeting a real, sensor-independent term; paired v3b - v2 +0.50 [-0.20, 1.30]); the unseen underside itself, `hidden` (+10.3 v2 and +9.9 noise-free; +5.6 under v3b is lower, paired -2.43 [-5.39, -1.15], so about a quarter to a half of the v2 magnitude is simulator-specific but a hidden volume of +5.6 to +10 % remains); `hidden_model` (-6 to -7 % on the carve path under all three sensors; the noise-free value of -17 to -18 is the mesh-closing path mix); `bottom_vis` (+1.4); `neighbour`, `deep` (~0).
- SENSOR-DEPENDENT (differ between iphone_v2 and calibrated v3b with a paired CI excluding 0): `shell` (the noise-calibrated add-back model: +3.6 -> +6.2 at B, +4.0 -> +6.7 at P, 0 on noise-free depth; a shell fix fitted on iphone_v2 noise does not transfer), `top` at rung P (-2.9 -> -9.3: the calibrated sensor erodes carved tops more, paired -6.12 [-7.99, -4.03]; at rung B the same direction, not resolved), and the net hidden group (`hidden + hidden_model`: +1.8 under iphone_v2 turns into -2.6 under v3b and -3.1 under noise-free depth, i.e. the `frac` model over-subtracts by about 3 points once the sensor is quiet).
- TOTAL: at rung P (GT poses) the iphone_v2 over-estimate +13.0 [8.2, 20.0] is almost entirely sensor-model (+2.8 [-1.2, 9.4] under v3b, +2.5 noise-free; paired -8.73 [-15.66, -3.72]); at rung B (shipped poses) the over-estimate stays at +13.5 [6.4, 19.8] under v3b (iphone_v2 +17.6, noise-free +9.2): the pose-driven part is sensor-independent. Together with section 10 this says: part of the iphone_v2 over-estimate is the simulator (2-5 points at B, ~10 at P), the larger remainder at the shipped poses is not.
- Path: the carve gate is sensor-sensitive only at noise-free depth (46 / 47 and 40 / 53 carve / plane), not between iphone_v2 and v3b (77 / 16 vs 78 / 15 at B; 93 / 0 for both at P), so conclusions on the carve path transfer between the two noisy sensors; per-path component tables: `results/lidarsim/budget/main/table.md`.
Limits: 93 items / 29 scenes, CIs of +-3 to +-8 points on single components; tdsim scenes only; v3b has the three failed or content-limited targets of section 9 (P3a, P5a, P8) and is a calibration to 2 real plate scans, not validated; the persistent bias is an assumption (three levels); TEST scenes were not used in the budget (DEV half only).

## 12. Where the v3b scans are (for a sensor-shift check of a frozen fix)
Cluster scratch (purged after 30 days: copy to results/ if needed): `$S/lidarsim/var/{v3b_low,v3b_nom,v3b_high,v3b_nom_g36}/<scene>` for all 57 tdsim scenes (DEV = scene number % 4 in 0,1, list `$S/lidarsim/lists/scenes_dev.txt`; same layout as `$S/tdsim/var/*`: RGB / GT / exported poses shared with `$S/tdsim/gen/scans/<scene>`, depth / smooth_depth / conf replaced; `gt/depth_clean` = the 256x192 clean depth); per-scene run JSONs of the volume arms `$S/lidarsim/runs/v3b_*_{sam,gt}/tdsim/`, surfbias outputs `$S/lidarsim/sb/{lidar,v3b_nom,v3b_low,v3b_high,lidclean}/{B,P}/tdsim/`; lists for eval.tdsim_run / eval.surfbias_run `$S/lidarsim/lists/{v3b_nom,v3b_low,v3b_high,sb_*}.txt`. Regenerate: `STAGE=make VARIANTS=v3b_nom ...` of `scripts/bouchet/lidarsim_stage.sbatch` (code commit c9dc2713 or later; the presets are frozen in `pipeline/synth/lidar_v3_presets.json`).

SAM-mask per-item rows (`runs/*_sam/tdsim`) and per-item budget rows (`sb/*/{B,P}/tdsim`), fetched from the cluster (`.tar.xz` bundles, sha256 manifest): `results/lidarsim/raw/` (see its README.md).
