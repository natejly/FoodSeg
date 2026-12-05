# Realistic-pose rerun of the volume stage (posereal, track PAR): PRE-DECLARATION

Status 2026-12-04. Written and committed BEFORE any variant scan exists, before any cluster job of this study is submitted and before any number of this study exists. Stage 1 of the track: facts (section 1), the declared model and design (sections 2 to 6), the plan (section 7), open values and decisions (sections 8 and 9). Nothing was run on the cluster and nothing was scored. Every number in section 1 is quoted from a committed file (path and line given). Every number in sections 2 to 7 is a declared choice, a published value quoted with its path, or arithmetic on those, and says which. Amendments are appended at the end (section 10), dated, and never edit earlier text.

Scope: plates only (the 21 plate scenes of the lowring study), development captures only (the lowring arms), simulated LiDAR `iphone_v2` (the profile of those captures), GT masks, learned correction OFF. Code read at commit 0ea45f16 (branch par-tracks). The sealed CONFIRM material was not opened; `docs/CONFIRM_PREREG.md` and `docs/CONFIRM_CAPTURE.md` were read as documents (corrected pose statement, recipe of the confirm captures).

Evidence labels used below: [Q] quoted from a committed file, [D] declared in this document, [OPEN] not sourced (section 8 lists what would close it).

## 0. Question, claims, brackets

Question (as briefed): re-run the volume stage on the existing development captures T0 (stock, 24 frames), T2 (stock + 8 low frames, 32), T6 (complete coverage, 64) and T6s (its 48-frame subset) with exported poses whose error is matched to the real scans instead of the simulator's per-frame drift; how much of the simulated rung-B error, and of T6's rung-B loss, is the pose model. It bears on the owner's goal (per-item volume error under 10 %; `docs/VOLUME_MODEL.md:40`, `docs/KCAL_E2E_BASELINE.md:105`) and on the scan guidance (T2 against complete coverage).

Two claims are graded by the reading rule of section 5:

* **Claim A (simulated error), arms T0 and T2.** The share of the median rung-B APE that disappears when the poses follow the matched model.
* **Claim B (T6 loss), arms T6 and T6s.** The share of the arm's pose-attributable rung-B error (rung B with the simulator's poses minus rung B with ground-truth poses, both through the shipped pipeline) that disappears under the matched model; the T6-against-T2 loss is reported next to it.

Brackets (not claims): **C0** = the simulator's exported poses unmodified (plumbing check and reference row); **G** = ground-truth poses through the same shipped path (the floor: no pose model can do better inside this pipeline).

## 1. Facts established (each with file and line)

### 1.1 How the simulator creates the pose error

| item | fact | source |
|---|---|---|
| where | Per scene, `finalize` takes the true camera path from the spec (`cam["c2w"]`), samples the pose-noise parameters, applies the recipe scaling, and builds `c2w_exp = perturb_poses(true_c2w, default_rng([seed, scene number, 7]), pn)`. `frames.jsonl` `transform` = `W2A @ c2w_exp[i]` ("camera axes already ARKit-style"). GT (masks, clean depth, points) stays in the true frame. | `pipeline/synth/finalize.py:111-120, 184-186` |
| model | exported_i = D_i @ true_i, D_i a world-frame SE(3) random walk. D_0 = I (frame 0 exact). For every frame i > 0: translation velocity v_t = m v_t + sqrt(1 - m^2) N(0, trans_step / sqrt 3) per axis; rotation velocity v_r likewise with rot_step (radians); t_d += v_t; R_d = Rodrigues(v_r) R_d. With probability jump_p a translation jump (random direction, magnitude U(jump_m)) is added to t_d; there is no rotation jump. All rotation axes drift, there is no gravity anchor, so the whole frame tilts. | `pipeline/synth/lidar.py:204-229` (steps 216-225); no anchor: `docs/POSE_DEPTH_REFINE.md:165` |
| parameters, drawn once per scan | trans_step_m ~ U(0.0005, 0.003) m; rot_step_deg ~ U(0.3, 0.9) deg for the iphone_v2 / lidar_v3 / lidar_v3b profiles (U(0.05, 0.2) in the legacy profile); momentum m ~ U(0.3, 0.8). Not drawn (class defaults): jump_p = 0.05 per frame, jump_m = (0.005, 0.010) m. The drawn values are recorded in the scan's `gt.json` `pose_noise` block (read back by `eval.sam3d_synth_drift.gt_poses` and `eval.tdsim_views.exported_rows`). | `pipeline/synth/lidar.py:146, 179-192`; `pipeline/eval/sam3d_synth_drift.py:49`; `pipeline/eval/tdsim_views.py:37-41` |
| growth with frame count | The steps are per FRAME and ignore the timestamps in the legacy model, so the displacement is a random walk with AR(1) memory that grows with the number of frames, and the number of jumps grows with it. The views study states sqrt(96/24) = 2 times further for 96 against 24 frames. | `pipeline/synth/lidar.py:216-225`; `docs/TRUEDEPTH_SIM.md:108`; `pipeline/eval/tdsim_views.py:7-9` |
| existing switches (recipe v2) | `rot`: rotation step x ROT_SCALE = 0.5, translation unchanged (code comment: "real ICP rotation correction 0.22 deg vs 0.46 simulated"). `traj`: steps x sqrt(dt / DT_REF_S), jump rate x dt / DT_REF_S, dt = mean timestamp spacing, DT_REF_S = 30/23 s ("24 frames over the mean 30 s capture"), so that at a given duration the total drift does not depend on the frame count. | `pipeline/synth/simv2.py:37-38, 122-135`; `docs/SIM_V2.md:16-17` |
| which arms use them | T0 is the stock v1 orbit; only T4 / T5 use `v2:traj`; T2 appends 8 frames whose timestamps continue at the stock spacing; T6 timestamps are at the stock spacing. So T0, T2, T6, T6s carry the legacy per-frame law (inference from the arm definitions; the pre-flight reads `spec["recipe"]` and the recorded `rot_step_deg` range to confirm). The recipe-v2 scenes of the CONFIRM / validation captures do carry `rot` and `traj`, with the extra T2 frames at the stock spacing so that `traj` leaves their per-frame drift as stock. | `docs/LOW_RING.md:37-44, 127`; `docs/CONFIRM_CAPTURE.md:27` |

Consequence for the wording of the brief: "no growth with frame count" is not what `traj` does to T2 or T6 as rendered (their timestamps keep the stock spacing, so a 64-frame capture lasts 64/24 of the stock duration and a per-unit-time law leaves the per-frame step unchanged). It is the rule of the views study `_resc` arms: steps x sqrt(24 / N), jump probability x 24 / N, so that the total drift equals the 24-frame scan's whatever N (`pipeline/eval/tdsim_views.py:8-9, 44-47`; close to what `traj` would give if the capture were compressed to the stock duration: its dt counts N - 1 intervals, so its factors differ in the third digit). Both laws are declared below (section 2.1, row growth) because they give different answers for T6.

### 1.2 What it gives for T0, T2, T6, T6s

| arm | frames | walk | exported-pose error against the spec GT, unaligned: translation mm (median of scan medians / median of scan maxima / max) | rotation deg (same three) |
|---|---|---|---|---|
| T0 | 24 | the stock walk | 14.1 / 29.1 / 69.7 | 3.26 / 5.25 / 14.22 |
| T2 | 32 | the 24 stock poses unchanged (shared frames identical, `docs/LOW_RING.md:118`) + 8 appended frames | 17.2 / 44.6 / 97.8 | 3.83 / 5.93 / 14.58 |
| T6s | 48 | frames with index % 4 != 3 of T6; poses, depth, noise unchanged | 28.8 / 57.2 / 149.4 | 5.10 / 8.11 / 26.49 |
| T6 | 64 | new camera path (rings at 15, 30, 50, 70 deg + overhead), stock frames not included | 29.1 / 58.4 / 152.5 | 5.14 / 8.39 / 26.49 |

[Q] `docs/LOW_RING.md:229-234` = `results/lowring/dev/summary.md:216-221`. 40 scans per arm (plates and bowls; the dish filter does not apply to this table); raw frame-0-anchored error. The published rung-B minus rung-P difference of the median APE is 3.3 (T0), 3.6 (T2), 12.0 (T6s), 12.4 (T6) points (`docs/LOW_RING.md:236`).

What the shipped refinement leaves of the simulator's poses (25 DEV scenes, stock 24 frames, [Q] `docs/POSE_DEPTH_REFINE.md:15-20`): rigid translation 7.82 [6.46, 10.16] mm exported against 1.31 [1.19, 1.58] mm after the refinement; rigid rotation 2.30 [1.67, 2.62] deg against 0.41 [0.34, 0.60] deg; raw (frame-0 anchored) 12.76 mm / 2.67 deg exported against 13.55 mm / 2.45 deg after, i.e. the refinement removes the relative error and not the frame error.

### 1.3 What is known about the pose error of real scans

Real scans that exist: two iPad14,3 scans of one meal on one day (`20261017_212836`: 292 frames, 19 s, 376 deg arc; `20261017_213105`: 207 frames, 14 s, 213 deg arc) and one pose-only scan (`20261002_210342`: 162 frames, 11 s, no images); seven older scan directories are empty (`docs/REAL_CHECK.md:34, 44-52`). **No real scan has ground-truth poses.** The error was therefore inferred, never measured:

| statistic | value | scans / N | how it was obtained | source |
|---|---|---|---|---|
| leave-one-out ICP translation correction (mm): real, simulated exported (D), simulated GT poses (G); real / D | 3.41, 3.01, 1.19; 1.13 [0.93, 1.41] | 2 real, 25 simulated | each of 24 evenly spaced frames registered to the other 23 (point-to-plane ICP, identity seed); the rigid correction it needs is the statistic; identical code for real and simulated scans; G (GT poses, noisy depth) is the floor | `results/posefix/step2/agg_n24.md`; `pipeline/eval/posefix_consist.py:1-24`; `docs/POSE_DEPTH_REFINE.md:30-39` |
| same, rotation correction (deg) | 0.224, 0.462, 0.0889; 0.48 [0.26, 0.94] | same | same | same |
| table-normal spread RMS (deg) | 0.789, 1.89, 0.516; 0.42 [0.33, 0.51] | same | per-frame RANSAC table plane, spread of its normal | same |
| correction along the table normal / lateral (mm) | 0.546, 1.14, 0.15; 0.48 [0.34, 0.77] / 3.38, 2.4, 1.16; 1.41 [1.08, 1.76] | same | same | same |
| first-vs-last gap: translation (mm), rotation (deg) | 4.91, 7.24, 2.45; 0.68 [0.51, 0.98] / 0.847, 0.702, 0.114; 1.21 [0.72, 1.66] | same | gap between the ICP corrections of the first and the last frame | same |
| growth slope of the correction along the orbit (mm per orbit) | real -2.42, D 0.378, G 0.0609 | same | OLS slope of the correction against orbit fraction | `results/posefix/step2/agg_n24.md` |
| excess over the G floor, in quadrature: translation mm, rotation deg | real 3.19, 0.206; D 2.77, 0.454 | same | `excess_over_G_quadrature` | `results/posefix/step2/agg_n24.json` |
| fused table normal against ARKit +Y (deg), raw / after the shipped refinement | 0.79 / 0.18 (plate scan), 0.35 / 0.28 (towel scan); per-frame median 0.81 raw in both; third scan's stored cloud 0.74 and 0.69; the 2-deg gravity gate fired in 0 of 70 runs | 2 scans + 1 cloud | table-plane fit, tables assumed level (no spirit level): an UPPER bound of the frame's up error; the simulator's mean up error is 2.05 [1.26, 2.46] deg | `docs/REAL_CHECK.md:11, 136-143, 159-164`; `docs/POSE_DEPTH_REFINE.md:165` |
| table height at the item centre across frames, raw poses: SD / range (mm) | 6.92 / 22.5 (plate scan), 0.82 / 3.8 (towel scan) | 2 | per-frame table fits | `docs/REAL_CHECK.md:136-143, 161` |
| effect of the shipped refinement on real poses: ICP translation correction (mm), rotation (deg), volume | 3.29 -> 1.43, 0.302 -> 0.105; 2.58 -> 0.94, 0.155 -> 0.072; volume +9.1 / +17.0 % and +14.4 / +10.1 % (kiwi / sweet potato, plate scan; towel scan) | 2 scans, 4 scan-item pairs | exported poses E against shipped-refinement poses R0, same consistency code; raw-pose volumes are 8-15 % below the refined ones on the plate scan | `docs/REAL_CHECK.md:16, 180-197` |
| agreement of ARKit with COLMAP SfM poses | centres 0.9-3.4 mm, rotations 0.33-0.77 deg (medians, aligned variants) | 4 SfM runs, 2 scans, 48 frames each | second, image-based estimator (includes its own error): an upper bound on ARKit's relative error | `docs/REAL_CHECK.md:238` |
| unconstrained refit moved the real poses by | 4-5 mm, 0.75-3.9 deg | 2 scans | not a measurement (it also changed the camera-centre scale by -0.48 to -3.37 %) | `docs/GS_RECON.md:83-92` |
| literature | ARKit drift of about 0.02 m per second against OptiTrack, flagged there as snippet-level and as a typical figure, not the bound for small-object work | 1 paper (Kim et al., Sensors 2022) | benchmark of consumer VIO against an optical tracker | `docs/research_pose_estimation.md:66-69` |

How uncertain. (i) N = 2 scans of the same meal, session and device; the confidence interval of a ratio is a two-stage bootstrap over the 2 scans and then their frames for the frame-level rows (the ICP corrections, `posefix_consist.py:316-328`) and a one-stage bootstrap over the 2 scans for the scan-level rows (table-normal spread, first-vs-last gaps, `:331-337, 392-396`), so it understates the between-scan and between-session spread; the two real scans give 0.306 and 0.138 deg for the rotation correction and 7.35 and 0.883 mm for the table-height SD (`results/posefix/step2/agg_n24.json`, per-scan block, 3 significant digits). (ii) The statistic cannot see drift common to all frames and its floor is set by depth noise; the floor G is the simulator's depth noise, while the real depth is much smoother (flat-patch RMS 0.15 mm real against 0.62 / 0.29 mm for the simulator, `docs/LIDAR_SIM_V3.md:45`), so the real floor is unknown. (iii) The three rotation statistics disagree on the factor: 0.48 and 0.42 (about half) against 1.21 [0.72, 1.66] for the first-vs-last rotation gap; the 6-scene check of `rot x 0.5` moves two statistics toward the real values and two away from them (`docs/SIM_V2.md:61-72`: ICP rotation 0.498 -> 0.337 against real 0.224; normal spread 1.36 -> 0.682 against 0.784; away: ICP translation 2.34 -> 2.03 against 3.41; first-vs-last rotation gap 0.78 -> 0.51 against 0.85). (iv) Durations of the real scans are 11 to 19 s; whether drift grows with duration is not measured (`docs/REAL_CHECK.md:164`, caveat iii).

**The corrected statement.** An earlier MAIN statement that the simulator's pose error is uniformly larger than real ARKit's is superseded by: the simulator's pose ROTATION inconsistency is about twice the real one, the TRANSLATION inconsistency matches (ratio 1.13 [0.93, 1.41]), and the global tilt (about 2 deg) is 3 to 10 times the real up deviation (upper bounds; N = 2). `COORDINATION.md:923` (read-only, not under version control, cited as the location of the correction; the earlier statement itself was not located verbatim); the numbers are in the committed documents cited next: `docs/CONFIRM_PREREG.md:380` and appendix B7 (g) at `:454`; `docs/FROZEN_AUDIT.md:164`; source `docs/POSE_DEPTH_REFINE.md:309` (section 8.3).

### 1.4 How the volume stage consumes poses

| item | fact | source |
|---|---|---|
| file | Each frame's pose is the `transform` of `frames.jsonl` (ARKit camera-to-world, 4x4) when the scan is opened with `poses="arkit"`, which `eval.volseg_run` hard-codes; `poses="refined"` would read `poses_refined.json` instead; the default `"auto"` switches to depth odometry on `arkit_runaway` or `poseSource none`. | `pipeline/foodscan/loader.py:108-133, 170`; `pipeline/eval/volseg_run.py:164, 167` |
| rungs | **B**: exported poses (the `transform` as written by the generator) + noisy depth, shipped defaults including the in-run pose refinement. **P**: GT poses written into the work copy's `frames.jsonl`, `pose_refine=False`. **NP**: P with `gt/depth_clean` as depth (confidence 2 where valid), carve forced. GT masks, oracle names, learned correction OFF (`surfbias_run` passes no checkpoint). Rung B is scored in the frame found by a rigid ICP of the fused cloud onto the GT samples, so a global offset of the poses does not enter. | `pipeline/eval/volseg_run.py:16, 37-69`; `pipeline/eval/surfbias_run.py:3-10`; `docs/LOW_RING.md:58-63` |
| order | `run_meal.run`: `Scan(...)` (poses from the file) -> optional `pose_correct` (off) -> `pose_refine` (default ON; kwargs `use_masks`, `raw`, stride 2, win 5, w_sil 1, w_obj 1.0, rule "object"; runs when volume != plane, no container, at least 8 frames) -> fuse -> support plane -> carve. | `pipeline/foodscan/run_meal.py:57, 154-180` |
| the refinement | All-pairs pose graph on at most `max_views` = 36 evenly spaced frames (T0 24 and T2 32: every frame; T6s 48 and T6 64: every second frame, 24 and 32 views, the world-frame correction of the nearest view is applied to the others). The result is accepted only if held-out pair gains pass and no frame moves more than 0.05 m or 8 deg, otherwise the loaded poses stand. `anchor` keeps the input's mean pose and gravity direction, so a global tilt of the input survives. | `pipeline/foodscan/pose_refine.py:427-443, 446-534 (gate 526), 537-582 (view cap 545-546, propagation 578-581)` |
| does it absorb an injected error | Replacing the poses at the input of `run_meal` sends them through this stage, which removed most of the relative simulated error (section 1.2) and, with the rotation drift halved, left the poses used by the fusion unchanged: 1.27 [0.98, 1.39] mm / 0.43 [0.34, 0.50] deg against 1.31 mm / 0.41 deg with the full rotation drift (`docs/POSE_DEPTH_REFINE.md:130`). Replacing the poses after it (the P mechanism, or `poses_refined.json` with the refinement off) uses them as given. The refinement accepted 20 of 21 DEV plate scenes for the stock capture and for T2 (`docs/FAMILY_M.md:103-104`); for 48 and 96 frames its residual is 1.5-2.7 mm against 0.4-1.4 mm at 12 and 24 (dense scenes, rescaled drift, `docs/TRUEDEPTH_SIM.md:109`). The GT-mask runs of the lowring study are the masks-first order (object rule, silhouette term); the live path refines before any mask exists with the depth-only rule (`docs/FAMILY_M.md:22-29`). | as cited |

So the place where poses are replaced matters. **Declared: the primary replacement is `frames.jsonl` `transform` at the input of `run_meal` with the shipped refinement ON** (what a real scan goes through); the same pose sets with the refinement OFF are run as diagnostic twins and show how much the refinement absorbs.

### 1.5 What already exists, and what it answers

| condition | what changes | data | result | source |
|---|---|---|---|---|
| P, NP (GT poses; GT poses + clean depth) | all pose error removed (refinement off) | lowring arms, 21 plates, 66 items | see the table below | `docs/LOW_RING.md:146-156`; `results/lowring/dev/summary.md` |
| rot-scale 0.5 | rotation drift x 0.5 about the GT (rotation vector), translation and jumps unchanged, refinement ON | 25 DEV scenes (plates and bowls), 79 items, SAM masks, stock 24 frames | B 13.4 [8.7, 17.1] against 15.0 [11.0, 23.3], paired -1.6 [-8.3, 1.4]; the refinement erases the difference in rotation drift | `docs/POSE_DEPTH_REFINE.md:94-96, 130, 231`; `results/posefix/step3/half_vs_full/score.md` |
| gravity anchor | exported poses re-levelled by the true up (one global rotation) | same 25 scenes; 29 tdsim scenes under `lidar_v3b` | B anchored 13.6 [9.1, 18.3], paired -1.4 [-8.3, 1.8], share of the B-to-P gap closed 0.36 [-1.94, 2.31]; under v3b_nom 0.48 [-0.45, 1.00], H_anchor not supported | `docs/POSE_DEPTH_REFINE.md:185-196, 253-272` |
| frame error removed (`b_aligned`) | shipped-refinement poses aligned rigidly to GT, per-frame residual kept | 29 tdsim scenes | v3b_nom gap closed 0.19 [-1.27, 0.51] (post hoc) | `docs/POSE_DEPTH_REFINE.md:304` |
| drift components, refinement OFF | rotation drift only, smooth translation only, jumps only, no jumps | 25 DEV scenes, SAM masks | exported 19.7, GT 11.0, jumps only 10.7, rotation + smooth 17.7, rotation only 18.7, smooth translation only 18.9 | `docs/POSE_DEPTH_REFINE.md:26` |
| residual jitter on GT poses (PJ, PS, PSJ) | i.i.d. or temporally smooth synthetic jitter of about the post-refinement size (1.06-1.9 mm, 0.32-0.64 deg) on GT poses, refinement off | 29 tdsim scenes; DEV-40 for PJ | no closing of the B-to-P gap under v3b_nom (PJ(b) minus P, signed -0.5 [-2.8, 3.6]); on DEV-40 the jitter alone costs +1.6 points of APE at P and +3.5 at NP | `docs/SURFACE_BIAS.md:91, 147-151, 155-176` |
| residual of the real shipped refinement (PA) | the shipped-refinement poses, aligned rigidly to the GT frame, refinement off | 29 tdsim scenes | keeps 5.6 [4.7, 7.8] points of the 7.7-point B-P signed gap under v3b_nom (0.73 [0.45, 1.03]), which the synthetic jitters do not reproduce: the real residual carries it, not its rms or smoothness | `docs/SURFACE_BIAS.md:94, 167, 177` |
| drift rescaled per unit time (`_resc`) against per frame (`_orig`) | steps x sqrt(24 / N), jump probability x 24 / N | 11 dense scenes, 31 items, all dishes, rung B only | n24_orig 13.5 against n24_resc 21.8 median APE (lower drift, higher error; wide CIs); no gain from more views | `results/tdsim/views_smooth_lidar_{orig,resc}/summary.md`; `docs/TRUEDEPTH_SIM.md:103-109` |
| pose and depth arms (ICP, pose graph, colour ICP, bias field, denoising) | better poses or depth than the shipped refinement | 25 DEV scenes, 29 tdsim scenes, 2 real scans | no pose arm lowers the pose residual the fusion used (1.31 mm / 0.41 deg) and no arm changes the volume detectably | `docs/POSE_DEPTH_REFINE.md:229, 300`; `docs/REAL_CHECK.md:197` |
| differentiable-SDF joint fit; SfM | joint photometric + depth pose fit; COLMAP poses | 25 DEV scenes; 2 real scans | the fit lowers the residual (1.31 -> 0.84 mm, 0.41 -> 0.21 deg) with a paired volume change of -0.8 [-5.0, +1.8]; SfM registers on real frames and gives no gain over the refined poses | `docs/GS_RECON.md:7`; `docs/REAL_CHECK.md:17, 238` |

Arm x rung table that the unmodified-pose rerun (C0) must reproduce ([Q] `results/lowring/dev/summary.md`, budget table; `docs/LOW_RING.md:146-156`; plates, 66 items, T6s at B 65; median strict APE % / median signed bias %):

| arm | B | P | NP |
|---|---|---|---|
| T0 | 13.6 / 10.6 | 10.3 / 9.3 | 5.6 / 2.3 |
| T2 | 11.3 / 2.0 | 7.7 / 3.5 | 4.4 / -2.8 |
| T6s | 19.2 / -11.7 | 7.2 / 1.0 | 4.3 / -3.5 |
| T6 | 19.7 / -13.1 | 7.3 / 1.5 | 4.2 / -3.2 |

Paired against T0 at rung B: T2 -2.3 [-9.9, 2.5], T6s +5.6 [-2.9, 18.8], T6 +6.1 [-3.9, 17.8]; T6 against T2 at B +8.4 [0.7, 19.4] (`docs/LOW_RING.md:146-156, 220`).

**What these already answer.** (1) At the stock arms the published rows already bound the pose model: with GT poses (refinement off) the median APE is 10.3 (T0) and 7.7 (T2) against 13.6 and 11.3 with the simulator's poses, a difference of 3.3 and 3.6 points (`docs/LOW_RING.md:236`), below half of either rung-B value; it is a difference of medians whose paired interval was not published, and it mixes poses with the refinement switch; G (refinement ON) removes that mixture. (2) Halving the rotation drift alone at stock 24 frames, and removing the global tilt alone, each gave no detectable change (the refinement erases the rotation difference). (3) With the refinement off each smooth drift component alone gave about the whole exported effect and the jumps none; synthetic residual-jitter conditions never reproduced the B-to-P gap; the real residual of the shipped refinement does carry it, which is why this study changes the INPUT of the refinement and lets the refinement produce its own residual. (4) Sensor: under the calibrated sensor `lidar_v3b` the signed over-estimate is +13.5 % at B and +2.8 % at P (29 tdsim scenes, 93 items), against +17.6 % and +13.0 % under `iphone_v2`, and "the pose-driven part is sensor-independent" (`docs/LIDAR_SIM_V3.md:259`; `docs/POSE_DEPTH_REFINE.md:243, 265`); `docs/LIDAR_SIM_V3.md` states no pose factor (`docs/CONFIRM_PREREG.md:380`). The lowring captures are `iphone_v2`. (5) The long-scan loss at rung B (B minus P 12.0 and 12.4 points for T6s and T6) is attributed to "the simulator's per-frame drift plus carve / plane flips (not a coverage effect)" but was never tested by changing the drift: "the pose-drift confound cannot be separated at B without a drift-per-time model (not built)" (both `docs/LOW_RING.md:281`). **Not answered:** whether the matched model (rotation, growth law, anchor together) changes the volume error at T2, T6, T6s; the rung-B loss of T6 and T6s under any scaled drift on GT-mask plate scans; the pose-attributable gap inside the shipped path with the refinement ON (G); a dose-response with the refinement ON on these arms.

### 1.6 The `gt_poses` bug (`docs/GS_RECON.md:191-223`; the entry `COORDINATION.md:398-404` is not under version control and is cited only as the location)

`eval.sam3d_synth_drift.gt_poses` (line 46) regenerates the drift walk with `perturb_poses` for `len(rows)` frames from the scan's `gt.json` parameters and inverts it on the rows' `transform`. It is exact only when the rows are ALL frames of the generator's scan and carry the unscaled drift. It is wrong for strided subsets and for every rescaled-drift variant (up to 63-102 mm and 13-24 deg off on the dense scenes, `docs/GS_RECON.md:205-206`). It is exact for the 40 DEV GT-mask scenes, the 29 TEST scenes, the 57 tdsim 24-view scans and the dense 96-frame scans (`docs/GS_RECON.md:201-204`); the lowring gate (`check_scan`, spec GT against the harness reconstruction) passed on all 40 scans of each of T0, T2, T6s and T6 (`docs/LOW_RING.md:229-234`; T6s is checked against its parent's reconstruction).

Fixed or not: the function itself is unchanged (last touched by commit 10b493a3); the fix is a new function, `eval.gsr_common.gt_poses` / `spec_gt_poses` (`pipeline/eval/gsr_common.py:202-236`: spec first, `gt_frame_map` for subsets, raises for a subset without spec), the regression test `pipeline/tests/test_gsr_gt.py`, and the lowring adapter `eval.lowring_run.install_spec_gt`, which routes rungs P / NP to the spec GT and gates every scan, including the T6s parent-subset case (`pipeline/eval/lowring_run.py:29-83`).

Does it affect the code path of this study? Yes if it were reused carelessly: T6s is a subset, and every variant carrying regenerated or rescaled poses is a rescaled-drift variant; `posefix_harness.scene_poses`, `rot_scaled_exported`, `gravity_anchored_exported`, `volseg_run.setup` at a P rung on a variant, and `lowring_run.check_scan` on a variant would all compute a wrong G silently or fail the gate. Declared rule: **every GT pose of this study comes from `gsr_common.spec_gt_poses` and no code path calls `sam3d_synth_drift.gt_poses` or `posefix_harness.scene_poses` on a variant** (a unit test makes `gt_poses` raise and runs the whole variant path). Rung B does not call it (`volseg_run.setup` reads it only when "P" is in the rung), and the P / NP rows are not re-run on variants.

## 2. The declared pose-error model

### 2.1 Parameters

Every parameter is set from the sources of section 1; none is fitted or tuned on any outcome. rho, tau and the growth law are the model; the rest is inherited from the simulator.

| parameter | declared value | source of the value | status |
|---|---|---|---|
| rho, rotation-step scale | 0.5 in RF, R1, R2, RT; 0.25 in RFlo and 1.0 in RFhi (tier 3); kappa in K25 / K50 | real / simulated ICP rotation correction 0.48 [0.26, 0.94], table-normal spread 0.42 [0.33, 0.51] (`results/posefix/step2/agg_n24.md`); recipe v2 `ROT_SCALE = 0.5` (`pipeline/synth/simv2.py:37`); 6-scene check `docs/SIM_V2.md:61-72` | [D], centre of a wide range; first-vs-last rotation gap says about 1 (OPEN O2) |
| tau, translation-step scale | 1.0 | real / simulated ICP translation correction 1.13 [0.93, 1.41] (same file) | [D]; first-vs-last translation gap says 0.68 [0.51, 0.98]; vertical / lateral split 0.48 / 1.41 not modelled (OPEN O3) |
| growth with frame count | **G_fix** (primary): steps x lambda_N, lambda_N = sqrt(24 / N), jump probability x lambda_N^2 = 24 / N, N = number of frames of the arm's generator walk, i.e. the length of the spec's `camera.c2w` (24, 32, 64 for T0, T2, T6 and T6s as published; a scene with dropped frames uses its own N). **G_time** (tier 2): lambda_N = 1, the stock law at the arm's own timestamps, i.e. unchanged | brief ("no growth with frame count"); precedents `pipeline/eval/tdsim_views.py:44-47` (`_resc`) and `pipeline/synth/simv2.py:129-132` (`traj`) | [D]; the real law against capture duration is not measured (OPEN O4). Arithmetic: G_fix factors on the steps 1, 0.866, 0.612 for N = 24, 32, 64 (jump probability 1, 0.75, 0.375); T6s inherits the factor of its parent T6 |
| gravity anchor | on in RF and RT: the whole exported pose set is re-levelled by ONE global rotation taking the true up to +Y about the dish-centre point on the true table; relative poses unchanged; true up from the rigid alignment of the camera centres to the spec GT. Off in C0, R1, R2, K | real fused table normal 0.79 / 0.35 deg (raw) against the simulator's 2.05 [1.26, 2.46] deg mean up error; gate fired 0 of 70 runs (`docs/REAL_CHECK.md:11, 159-160`); the `--gravity-anchor` precedent `pipeline/eval/posefix_harness.py:192-217` | [D]; declared residual tilt 0 (real bound 0.35-0.79 deg includes the table's own tilt, OPEN O7); simulation-only (needs GT) |
| momentum, drawn steps | the scene's recorded `pose_noise` values (trans_step_m, rot_step_deg, momentum) | `gt.json` `pose_noise` | inherited; no real source (OPEN O6) |
| jumps | probability as recorded x growth factor; magnitude (0.005, 0.010) m unchanged in RF, R1, R2, RT and tier 3, scaled by kappa in K25 / K50 | `pipeline/synth/lidar.py:184-185` | inherited; no real source (OPEN O5); jumps alone cost nothing at the volume (`docs/POSE_DEPTH_REFINE.md:26`) |
| frame 0 | exact (D_0 = I) | `lidar.py:216-217` | inherited |
| depth, confidence, RGB, GT, masks | byte-identical to the source scan (symlinks); only `frames.jsonl` `transform` differs | design | [D] |

Note on rho: it multiplies the rotation STEP, as the generator's `rot` flag does (`simv2.py:133-134`), so a replay at rho = 0.5, tau = 1, G_time is declared to equal what `finalize` would write for the same scene with `rot` on (a unit test compares it with the library called with the halved step); it is not the scaling of the accumulated rotation vector used by `posefix_harness.rot_scaled_exported` (`pipeline/eval/posefix_harness.py:180-189`), with which it agrees to first order.

### 2.2 How the poses are generated from the ground-truth trajectory in the scan folder

For each (arm, scene, condition), new code only (`pipeline/eval/par_posereal.py`), library code imported unchanged:

1. Inputs, read-only: the arm's scan dir (`frames.jsonl`, `gt.json`: `world_to_arkit` A, `pose_noise`, `provenance.seed`, `scene_id`, `gt_frame_map` for T6s) and its spec (`<arm root>/specs/<scene>/spec.json`: `camera.c2w` the true path in the generator frame, `camera.timestamps`).
2. True poses G_i = A @ spec c2w[gt_frame_map[i]] (exactly `gsr_common.spec_gt_poses`). The walk is generated over the arm's FULL generator frame list in order (it is sequential); T6s takes the poses of its parent T6 at the kept indices.
3. Drift: a copy of the loop of `synth.lidar.perturb_poses` with the library's draw order (per frame i > 0: three normals for the translation velocity, three for the rotation velocity, `rng.random()` for the jump, and, when that number is below the stock jump probability, three normals for the direction and one uniform for the magnitude). Scales enter after the draws: translation steps x tau x lambda_N, rotation steps x rho x lambda_N; a jump event (the number u of `rng.random()`) is accepted only if u < stock jump probability x lambda_N^2, its direction and magnitude draws being consumed whenever u < the stock probability, so the stream stays aligned. This is common-random-number coupling: at rho = tau = 1, G_time the function reproduces the library output, so every condition at replicate k is the same random walk, scaled, with the jumps of a lower rate being a thinned subset of the stock jumps.
4. Exported_i = A @ (D_i @ (A^-1 G_i)); then, for RF and RT, the anchor of section 2.1. Written as the `transform` of a new `frames.jsonl` (all other fields of every row unchanged) in a symlink copy of the scan under `$S/par/arms/<arm>__<tag>/scans/<scene>/`, with the spec directory linked next to it; a sidecar `par_pose.json` records the parameters, replicate, N, factors and the check below.
5. Checks before a variant is used (gate G1): the generator at stock parameters, replicate 0, reproduces the scan's own `frames.jsonl` to 1e-9 (the threshold of `tdsim_views.exported_rows`); kappa = 0 equals the spec GT exactly; the T6s poses equal the parent's at the kept indices.
6. The G condition writes the spec GT itself; the C0 condition is the original scan directory, untouched.

### 2.3 Conditions

rho / tau / growth / anchor as in 2.1; kappa scales rho, tau AND the jump magnitude together (kappa = 1 is the stock law, kappa = 0 is exactly GT); k = replicate (section 2.4); "on" = shipped refinement ON (`frames.jsonl` poses at the input of `run_meal`), "off" = `--kw '{"pose_refine": false}'` (poses used as given). Tag of a run: `<arm>__<tag>`.

| tag | poses | k | refinement | tier | arms |
|---|---|---|---|---|---|
| C0 | the scan's own exported poses (plumbing and reference row) | - | on | 1 | all |
| G | ground-truth poses (floor inside the shipped path) | - | on | 1 | all |
| RF | rho 0.5, tau 1, G_fix, anchor on: **the matched model** | 0 | on | 1 | all |
| C0off, RFoff | the poses of C0 / RF | - / 0 | off | 1 | all |
| R1 | rho 0.5, tau 1, G_time, anchor off (the rot-scale 0.5 precedent) | 0 | on | 2 | all |
| R2 | rho 0.5, tau 1, G_fix, anchor off (the brief's two components) | 0 | on | 2 | T2 T6s T6 (T0 = R1) |
| RT | rho 0.5, tau 1, G_time, anchor on | 0 | on | 2 | T2 T6s T6 (T0 = RF) |
| K25, K50 | kappa 0.25 / 0.5 on the stock law (G_time, anchor off): dose-response; kappa 0 = G, kappa 1 = C0 | 0 | on | 2 | all |
| R1off, R2off | the poses of R1 / R2 | 0 | off | 2 | all / T2 T6s T6 |
| RFk1, RFk2 | as RF, independent replicates | 1, 2 | on | 3 | all |
| RFlo, RFhi | as RF with rho 0.25 / 1.0 (the source interval [0.26, 0.94] rounded outward) | 0 | on | 3 | all |

### 2.4 Seeds and their number

Replicate k = 0 uses the stock stream key `[seed, scene number, 7]` of the scene, so every tier-1 and tier-2 condition is coupled to the published exported poses. Replicates k = 1, 2 use `[seed, scene number, 7, k]` (independent streams, tier 3 only). Per-scene sampled parameters are read from `gt.json`, never redrawn. Bootstrap: 2000 scene resamples, seed 0 (the lowring convention, so that C0 reproduces the published intervals). No other random number is drawn.

### 2.5 Verification that the model matches the real statistics (reported, never used to tune)

On the T0 variants of C0, R1 and RF and the T6 variants of C0 and RF (21 scenes each), `eval.posefix_consist run --cond D --nsub 24` (condition D only: condition G calls the harness `gt_poses`; library, unchanged, about 48 s per scan, `results/posefix/step2/synth/s901000.D.n24.json`) gives the statistics of section 1.3 for the matched poses. They are tabulated next to the real values (3.41 mm, 0.224 deg, 0.789 deg, 0.546 mm, 4.91 mm / 0.847 deg) and to the 6-scene numbers of `docs/SIM_V2.md:61-68`. No pass / fail and no parameter changes after the check: the check says how close the declared model is, and which statistics it does not reproduce (expected from section 1.3 (iii): translation and the first-vs-last rotation gap).

## 3. Captures, scenes, rungs, masks, correction

As in `docs/LOW_RING.md` unless stated:

* **Captures:** T0, T2, T6s, T6 under `$S/lowring/arms/<arm>/scans/<scene>` (+ `specs`), unchanged, read-only.
* **Scenes (DEV only, no TEST scene is read):** the 21 plate scenes (`$S/lowring/lists/plates21.txt`, not read in this stage; the scenes named in `docs/LOW_RING.md:143` are s901000, 002, 004, 006, 008, 010 and s902000, 004, 008, 012, 016, 020, 024, 028, 032, 036, 040, 044, 048, 052, 056); 66 scored items (T6s at B 65). Three of them (s901002, s901006, s901010) have N % 4 = 2 but belong to the shipped DEV-40 list that every DEV document uses (`docs/LOW_RING.md:72-75`). Bowls are out of scope; no table mixes dishes.
* **Rung:** B only for every new condition (shipped sensing, `poses="arkit"`), with the refinement ON (primary) or OFF (twins). P and NP are not re-run on variants (section 1.6); G with the refinement refused must equal the published P (gate G3). Published rows are read from `results/lowring/dev/items.csv`.
* **Masks and labels:** GT instance masks, oracle names, merge none (masks-first order, `docs/FAMILY_M.md:22-29`); **learned correction OFF** (reason: the primary metric of the lowring study; on real scans it lowers every volume to 21-31 % below truth, `docs/REAL_CHECK.md:14`).
* **Runner:** `eval.lowring_run` (adapter over `eval.surfbias_run`), unchanged, through a thin wrapper that records the refinement mode and the poses the fusion used and computes their error against the spec GT inside the job, into a sidecar next to the run json (runtime hook on `foodscan.pose_refine.pose_refine`, the pattern of `posefix_harness._patched`; no file of `foodscan/` is touched; the specs stay on the cluster), same environment as `scripts/bouchet/lowring_vol.sbatch` (2 BLAS threads).
* **Complete case:** items matched on (scene, item id) across the conditions compared; a scene missing in any compared condition is dropped from that comparison and counted.

## 4. Metric and analysis

Primary: strict per-item APE = 100 |V_final - V_gt| / V_gt, median over matched items; signed bias = median of 100 (V_final - V_gt) / V_gt, always next to it. Scene-clustered percentile bootstrap, 2000 resamples, seed 0, scenes resampled jointly across the compared conditions (`eval.lowring_agg.boot_stat`, `paired_delta`, imported). Paired difference against the unmodified-pose row: Delta_c = median APE(c) - median APE(C0) on the same items (negative = the condition lowers the error), with its interval, the median of the paired item differences and the share of items improved.

Reported for every condition and arm: median APE and signed bias with intervals; whether the median and its upper bound are below 10.0; the share of items whose carve / plane path differs from C0; the gravity-fallback rate and tilt (`run.support`); the refinement mode per scene (accepted / refused) and the rigid and raw pose error, against the spec GT, of the poses given to the pipeline and of the poses the fusion used (`posefix_poseerr.summarize` only, imported; not `load_scene`, which calls the harness `gt_poses`); per-scene paired differences (heterogeneity at N = 21 scenes); mean APE as a secondary statistic. Ladder (C0, R1, R2, RF, RT), dose-response (G, K25, K50, C0), refinement twins (on against off), T6 against T2 within each of C0, G, RF, RT.

Plumbing gates (a failure stops the study, no label is issued): **G1** generator identity (2.2 step 5) on all 84 scans; **G2** C0 reproduces the published rows of `results/lowring/dev/items.csv` (`total_ml`, path, item set) to 1e-6 mL per item for every scene of every arm; **G3** the `total_ml` of G equals that of the published P rows to 1e-6 mL on every scene where the refinement mode on G is not "refine" (the item total does not depend on the scoring frame; the component split may).

## 5. Reading rule (fixed before any number of this study exists)

Per arm A, on matched items: a(c) = median APE of condition c; Delta_c = a(c) - a(C0) with interval [lo_c, hi_c]; D_c = -Delta_c (positive = c lowers the error). **Gap_A = D_G** (the pose-attributable error inside the shipped path). An arm is RESOLVABLE when Gap_A >= 5.0 points and hi_G < 0 (5.0 points is about half of the width of the paired pose-only B-rung intervals of the existing conditions, -8.3 to 1.4 at `docs/POSE_DEPTH_REFINE.md:130` and -8.3 to 1.8 at `:192`); otherwise the pose effect cannot be separated from sensing noise at this N and the arm is NOT RESOLVABLE.

**Claim A (T0, T2), reference a(C0).** MOST: D_RF >= 0.50 a(C0) and hi_RF < 0, i.e. "the pose model accounts for most of the simulated error". PARTIAL: 0.25 a(C0) <= D_RF < 0.50 a(C0) and hi_RF < 0. LITTLE: D_RF < 0.25 a(C0) and lo_RF > -0.50 a(C0) (the interval excludes "most"), i.e. "the pose model accounts for little of it". INCONCLUSIVE otherwise. If lo_RF > 0 (the matched model raises the error) the label is LITTLE with the remark WORSE. Reported with it, as a property of the pipeline: the FLOOR, D_G / a(C0) with its interval, the most any pose model can remove here.

**Claim B (T6, T6s), reference Gap_A.** MOST: D_RF >= 0.50 Gap_A and hi_RF < 0 ("the pose model accounts for most of the arm's rung-B loss"). PARTIAL: 0.25 Gap_A <= D_RF < 0.50 Gap_A and hi_RF < 0. LITTLE: D_RF < 0.25 Gap_A and lo_RF > -0.50 Gap_A. INCONCLUSIVE otherwise; NOT RESOLVABLE if the arm is not resolvable. Loss status, descriptive: L_C0 = a(T6, C0) - a(T2, C0) (published +8.4 [0.7, 19.4]) and L_G, L_RF, L_RT likewise under G, RF and RT, with paired intervals; GONE if L_c <= 0.25 L_C0 and its interval contains 0, PERSISTS if L_c >= 0.75 L_C0, PARTLY otherwise. A T6 loss that PERSISTS under G (poses perfect) is declared not a pose-model effect whatever RF says, and a NOT RESOLVABLE arm keeps this statement.

**Flags, printed next to a label as soon as the runs that support them exist** (ABSORBED and REFUSAL-DOMINATED after tier 1, NON-MONOTONE after tier 2, FRAGILE after tiers 2 and 3). ABSORBED: the medians over the arm's scenes of the rigid (aligned) translation and rotation error of the poses the fusion used (`rigid_t_med`, `rigid_r_med` of `posefix_poseerr.summarize`) differ between RF and C0 by less than 20 % of C0's value in both; the label then answers "the shipped pipeline is insensitive to this pose model after its refinement" and not "real poses would give the same volume". REFUSAL-DOMINATED: the refinement refused in at least 25 % of the scenes of a condition (those scenes used the injected poses raw). NON-MONOTONE: the median APE along G (kappa 0), K25, K50, C0 (kappa 1) decreases by more than 1.0 point between adjacent kappa values (the labels are then reported as unreliable). FRAGILE: the label changes when RF is replaced by the replicate-pooled RF (per item mean of APE over k = 0, 1, 2), by RFlo or RFhi (tier 3), or when claim B is read with RT instead of RF (G_time).

Four primary readings (one label per arm), no multiplicity adjustment; every other interval is secondary and unadjusted.

**Looks.** Look 1 after tier 1 issues the labels; tiers 2 and 3 can only add the flags NON-MONOTONE and FRAGILE and descriptive tables, never change a label. **Inconclusive** also covers a failed plumbing gate (no label), an interval that contains both thresholds, and any arm whose conditions are missing for more than 2 scenes. The 10 % target is descriptive (no label): the report states whether any condition has a median APE below 10.0 with its upper bound below 10.0.

Expected resolution (not a result): the pose-only paired B-rung intervals of the existing conditions span about 10 points at 25 scenes (-8.3 to 1.4 and -8.3 to 1.8), so T0 and T2 (published B minus P 3.3 and 3.6 points) are expected to be INCONCLUSIVE or LITTLE by the floor, and only an effect of several points at T6 and T6s can be resolved.

## 6. Not claimed

* Not a measurement of real ARKit pose error. N = 2 real scans of one meal, session and device; the matched model is a hypothesis consistent with consistency statistics whose real floor is unknown (section 1.3), not a fit.
* Not a statement about real volume accuracy: simulated `iphone_v2` LiDAR (real depth is smoother), simulated scenes, no TrueDepth, no real scan.
* Not about bowls, not about the frozen configuration or the sealed CONFIRM run, not about TEST scenes; DEV plates only.
* Not about the calibrated sensor: the captures carry `iphone_v2` depth; under `lidar_v3b` nearly all of the signed over-estimate is pose-driven (section 1.5, item 4), so the pose model could weigh more there; no `lidar_v3b` scans of the lowring arms exist and none are made here.
* Not about the live automatic order: the refinement here has GT masks (object rule, silhouette term); the live path refines before any mask exists (`docs/FAMILY_M.md:22-29`), where absorption may be weaker.
* A null result does not show that real poses are good; a positive one does not show that complete coverage would work on a phone (the real growth law is OPEN O4).
* Not a statement that T0 or T2 pose attribution is below the noise floor: those arms may be NOT RESOLVABLE or INCONCLUSIVE at 21 scenes.
* Looking-order disclosure: the published rows of the table in section 1.5, the rot-scale, gravity-anchor and jitter results, and the cost table of `docs/LOW_RING.md:237-242` were known when the thresholds of section 5 were written; the thresholds (0.50, 0.25, 0.75, 5.0 points, 20 %, 25 %, 1.0 point, 10.0, 2 scenes) follow from the words "most" and "little" and from the existing interval widths, not from any value of this study.

## 7. Compute plan

Cluster, CPU only, no GPU. Slurm job-name prefix `par_`; scratch `$S/par` (variants `arms/`, runs `out/`, logs, `STATUS.md`); inputs read-only under `$S/lowring`; at most 16 concurrent tasks (`--array=...%16`), `--nice=2000` (behind the `fm_` jobs at nice 1000, `scripts/bouchet/fm_cpu.sbatch:8`, the `vfz_` CPU jobs at 500, `scripts/bouchet/vfz_all.sh:19, 30`, and the `frz_` jobs of the sealed run), `--account=cpsc4900 --partition=day --cpus-per-task=4 --mem=24G` as `scripts/bouchet/lowring_vol.sbatch`, 2 BLAS threads. Every submission is logged in `COORDINATION.md` before it is made (rule of the PAR start entry).

Chain and handoff (project rules, `CLAUDE.md:31-37, 55-69`): `par_pre` -> `par_gen` -> `par_smoke` -> `par_vol_t1` as one `afterok` dependency chain with ONE background wait; the gates run inside the jobs and exit non-zero on failure; the tier 2 and tier 3 chains are submitted after Look 1. No python on the login node; variables exported, then `--export=ALL`; `par_deploy.sh` mirrors `lowring_deploy.sh` (an archive of the commit, plus the gitignored data copied from the volseg deploy). Progress goes to `$S/par/STATUS.md` so that a fresh agent can resume; results are copied to `results/par/posereal/` and to `/home/nate/data/foodseg_par/posereal/` before the 30-day scratch purge.

Runtime basis: median seconds per scan at rung B (refinement on) T0 86, T2 81, T6s 86, T6 143; at rung P (no refinement) 8, 8, 13, 18 (`docs/LOW_RING.md:237-242`; scoring time not included: margin of 25 % added to the totals). One scene over the four arms: 396 s (on), 47 s (off).

| wave | jobs | runs | seconds per scene | task-hours (21 scenes) |
|---|---|---|---|---|
| pre-flight `par_pre` | 1 task: inputs, specs, `spec["recipe"]`, G1 on 84 scans | - | - | < 0.2 |
| smoke `par_smoke` | 3 plate scenes (s902000, s902004, s902008) x T0, T6 x C0, G, plus P re-run on the originals: gates G2, G3, runtimes | - | - | about 0.4 |
| tier 1 `par_vol_t1` | array 0-20 %16 (one task per scene) | C0, G, RF on x 4 arms; C0off, RFoff x 4 | 1282 | 7.5 |
| tier 2 `par_vol_t2` | same | R1, K25, K50 x 4; R2, RT x 3; R1off x 4, R2off x 3 | 1894 | 11.0 |
| tier 3 `par_vol_t3` | same | RFk1, RFk2, RFlo, RFhi x 4 | 1584 | 9.2 |
| match check `par_cons` | array over scenes | 105 `posefix_consist` scans at about 48 s | - | about 1.4 |
| variant generation `par_gen` | 21 light tasks | 882 variant directories (42 per scene: G 4, RF 4, R1 4, R2 3, RT 3, K25 4, K50 4, RFk1 4, RFk2 4, RFlo 4, RFhi 4; the off twins reuse the variants of their on-conditions, C0 uses the original scans) | - | < 0.1 |
| aggregation | local CPU | numpy only | - | - |

Total about 30 task-hours over all waves (tiers 1-3: 27.8; the rest: pre-flight, smoke, match check, generation), about 37 with the 25 % margin; each task requests 4 CPUs: about 120 CPU-hours requested (about 150 with margin), about 60 CPU-hours at the 2 threads actually used. Tier 1 alone: 7.5 task-hours (30 CPU-hours requested), wall about 45 minutes at 16 concurrent tasks (21 tasks in two rounds of about 21 minutes), excluding queue time; tier 2 about 65 minutes, tier 3 about 55 minutes. Stop rules: any failed gate stops the chain; a task that exceeds 3 times its planned time is cancelled and logged.

New files (never an existing tracked file; nothing in `pipeline/foodscan/` is touched):

* `pipeline/eval/par_posereal.py`: generator (2.2), variant builder, G1 check, pose-error QA, CLI `gen` / `check`.
* `pipeline/eval/par_posereal_run.py`: thin wrapper (refinement-mode hook, sidecar) delegating to `eval.lowring_run.main` unchanged.
* `pipeline/eval/par_posereal_agg.py`: aggregation and reading rule (imports `eval.lowring_agg`, `eval.posefix_poseerr`), writes `results/par/posereal/`.
* `pipeline/tests/test_par_posereal.py`, `pipeline/tests/test_par_posereal_agg.py`: identity with the library at stock parameters (1e-12), equality with the library called with `rot_step_deg` x 0.5 at rho = 0.5, thinning subset property, growth factors against `tdsim_views`, kappa 0 = GT, T6s subset, anchor against `gravity_anchored_exported` on a full scan, `gt_poses` never called, byte identity of everything but `transform`, and the aggregator reproducing `docs/LOW_RING.md:146-156` from `results/lowring/dev/items.csv`.
* `scripts/bouchet/par_deploy.sh`, `par_pre.sbatch`, `par_gen.sbatch`, `par_vol.sbatch`, `par_cons.sbatch`.

Reused by import, unchanged: `eval.lowring_run`, `eval.surfbias_run`, `eval.volseg_run`, `eval.lowring_agg`, `eval.gsr_common.spec_gt_poses`, `eval.posefix_poseerr`, `eval.posefix_consist`, `synth.lidar.PoseNoiseParams` and `perturb_poses` (for the identity test).

## 8. OPEN values

| id | value | what would close it |
|---|---|---|
| O1 | absolute per-frame pose error of real scans and its split into smooth drift and jumps | a capture with an independent pose reference in view (marker board or external tracker) analysed with the same code |
| O2 | rho: centre 0.5, interval [0.26, 0.94] from N = 2; the first-vs-last rotation gap says about 1; the real floor of the statistic is unknown | at least 10 real scans over several sessions, and a static-rig measurement of the floor |
| O3 | tau = 1 and the vertical / lateral split (0.48 [0.34, 0.77] / 1.41 [1.08, 1.76]); the generator steps are isotropic | the same real data; a generator with anisotropic steps |
| O4 | the real law of drift against capture duration (real scans last 11-19 s; real growth slope -2.42 mm per orbit); G_fix and G_time bracket it | real scans of 60 s or more analysed by time window, in particular a real complete-coverage capture |
| O5 | jump process (0.05 per frame, 5-10 mm) | real data with an independent reference (O1) |
| O6 | momentum (AR(1) 0.3-0.8) | O1 |
| O7 | residual global tilt of real ARKit after IMU anchoring (bound 0.35-0.79 deg includes the table's tilt); declared 0 | a spirit-level reading or a calibrated flat reference per real scan |
| O8 | frame-rate mismatch of the consistency statistics (real 24 of 207-292 frames, simulated 24 of 24 to 64) | O1 |
| O9 | whether the shipped refinement acts on real poses as on matched simulated poses (only E to R0 on 2 real scans, section 1.3) | more real scans with the refinement on and off |
| O10 | existence and integrity of `$S/lowring/arms/{T0,T2,T6s,T6}/{scans,specs}/<scene>` for the 21 plates; the scratch purge after 30 days (`CLAUDE.md:37`, `docs/LIDAR_SIM_V3.md:264`) | `par_pre` (no cluster access in this stage) |
| O11 | runtime per run (published medians of 21; scoring time not included) | the smoke wave |
| O12 | exact structure of the refinement info recorded by the hook (`run_meal.py:176`) | implementation and its test |
| O13 | reproducibility tolerance under the 2-thread environment (declared 1e-6 mL) | the smoke wave (G2) |
| O14 | whether `spec["recipe"]` is absent for all 84 scans (section 1.1, last row) | `par_pre` |

## 9. Decisions for the planner, and risks

Decisions to close by amendment BEFORE any run:

1. **Primary model with or without the gravity anchor.** Declared: RF (rotation, G_fix, anchor); R2 (the brief's two components alone) is in tier 2. The anchor is the best-evidenced difference (section 1.3) and costs no extra run.
2. **Growth law for the T6 answer.** G_fix is the brief's; it credits T6 with the stock duration. A real complete-coverage scan lasts longer, which G_time (RT, R1) represents. Both are run; claim B is read with RF and reported with RT.
3. **Tiers.** Tier 1 alone (7.5 task-hours) gives the labels; tiers 2 and 3 (20 more) give the decomposition, the dose-response and the robustness remarks.
4. **Arms.** Of the 396 s per scene of refinement-on runs, T0 takes 86 s, T6s 86 s, T2 81 s, T6 143 s; T0 and T2 are expected to be INCONCLUSIVE or LITTLE by the floor.
5. **Thresholds** (0.50, 0.25, 0.75, 5.0 points, 20 %, 25 %, 1.0 point, 10.0, 2 scenes) and the FLOOR wording.
6. **Output location** of the committed summaries (`results/par/posereal/`).
7. **Out of this study, if the answer is "not the pose model" for T6:** an exploratory refinement over all 64 views (`max_views` 64) or the automatic (no-mask) order; both are pipeline questions, not pose-model questions.
8. **Real-data closure** of O1, O2, O4 (a pose-referenced real capture) is outside this stage.
9. **Sensor.** Whether a `lidar_v3b` variant of the arms should follow if the answer under `iphone_v2` is "little" (it needs new depth variants of the lowring scans, not part of this plan).

Risks:

* **The refinement absorbs the injected error** (rot-scale 0.5 left the fused poses unchanged): the result is then null by construction; the ABSORBED flag and the off twins make it visible.
* **Refinement refused** on some injected poses (gate: 0.05 m, 8 deg, held-out gain): those scenes use the poses raw; REFUSAL-DOMINATED flag.
* **Missing or purged inputs** (T6 scans exist only on scratch; not verified here): `par_pre` first.
* **GT-pose bug path** (section 1.6): any call of the harness `gt_poses` on a variant is silently wrong; guarded by test and by the rule.
* **Non-monotone response** (n24_resc against n24_orig, section 1.5): lower drift can give a higher error; flagged, labels then unreliable.
* **Power:** the paired pose-only B-rung intervals of the existing conditions span about 10 points (-8.3 to 1.4, -8.3 to 1.8); the T0 and T2 gaps are 3.3 and 3.6 points.
* **Realisation noise** with one walk per scene: common random numbers for the contrasts, tier-3 replicates for robustness.
* **Environment drift** between the lowring deployment and this one (code, threads): gate G2; the paired reference is the re-run C0, the published rows are the plumbing check.
* **Contention** with the sealed run: niced, at most 16 tasks, no GPU.

## 10. Amendments (dated, appended only)

### A1 (2026-12-04, planner decisions on section 9; written before any variant scan, job or number of this study exists)

1. Primary model: RF as declared in section 2 (rotation step x 0.5, translation x 1, G_fix, gravity anchor on). R2 (the brief's two components alone) stays in tier 2 and is reported next to RF in every table.
2. Growth law: claim B is read with RF (G_fix) and reported with RT (G_time), as declared.
3. Tiers: tier 1 first; Look 1 issues the labels. Tiers 2 and 3 and the match check are then run whatever Look 1 shows.
4. Arms: T0, T2, T6s and T6 are all kept.
5. Thresholds of section 5: accepted unchanged.
6. Output location: `results/par_posereal/` replaces `results/par/posereal/` everywhere in this document (naming agreed with the other session). The scratch copy `/home/nate/data/foodseg_par/posereal/` is unchanged.
7. Gates G2 and G3 are graded, so that a harmless difference between the lowring deployment and this one cannot stop the study after the fact: PASS when every item's `total_ml` agrees to 1e-6 mL (as declared); PASS WITH THE FLAG ENV-DRIFT when the item set and the carve / plane path of every item are identical and every `total_ml` agrees to 0.1 % of the published value, in which case the flag is printed next to every label and the paired reference stays the re-run C0 (section 4); STOP otherwise. Nothing else in sections 4 and 5 changes.
8. Section 9 items 7, 8 and 9 (a 64-view refinement, a pose-referenced real capture, a `lidar_v3b` variant) are outside this study and are decided after Look 1.
9. Cluster access (compute plan, no effect on any number): every ssh call goes through the shared lock of the other session's wait scripts (`scripts/tools/cluster_wait.sh` and `cluster_lib.sh` on branch worktree-state-of-work-and-fixes, lock file /tmp/cluster_wait_ssh.lock), one short call at a time; the one background wait per chain uses `cluster_wait.sh`.

### A2 (2026-12-04, at the request of the other session's planner; written before any variant scan, twin, job or number of this study exists)

Descriptive supplement on the estimator gate. Sections 4 and 5, the labels and the flags are unchanged; nothing below issues a label.

1. **Why.** At rung B the plane-closing path takes 19 of 66 items (T0), 30 of 66 (T2), 50 of 65 (T6s) and 53 of 66 (T6); against T0 the flips are 11, 31 and 34, all carve to plane (`results/par_claims/lowring_recompute/01_main.json`; `results/par_posereal/gate_fixed_offline.md`). The gate decides once per scan, and every gate-off run at B is caused by the depth-noise estimate sigma exceeding 12 mm (`pipeline/foodscan/volume.py:585-598`; `gate_fixed_offline.md` section 2). The published rows hold one volume per item, so they cannot separate the estimator switch from the pose error.
2. **Known before this amendment (disclosure).** From `results/par_posereal/gate_fixed_offline.md` (commit e375c347): on T0 plates at B the shipped gate, always carve and always plane give median APE 13.6 / 18.8 / 9.4 and signed bias +10.6 / +18.7 / -4.7; the median sigma at B is 7.35 / 10.08 / 13.52 / 13.14 mm for T0 / T2 / T6s / T6 and 3.97 / 3.73 / 3.80 / 3.80 mm at P; no scan is gate-off at P or NP; a 2-scene local pilot of sigma by frame subset. From `results/frozen/real_runs/runs/*/real/*.json` (`run.carve`): the two real scans (292 and 207 views) have sigma 2.25 and 4.39 mm and the gate on.
3. **Dual-estimator job on the simulator's own poses (first wave, before tier 1).** `eval.corrfit_dual_run --paths ... --poses pipeline --depth pipeline --masks gt`, unchanged, on the original scans of T2, T6s and T6 (21 plates; T0 exists in `results/corrfit_dual/dual_dev_items.csv`). It yields per item the shipped volume, the forced-carve volume and the plane-closing volume. Slurm name `par_dual`, output `$S/par/dual/<arm>`. Gate G5, graded as G2 (A1 item 7): its stock volume equals the published total of `results/lowring/dev/items.csv` per item. Reported for T0, T2, T6s and T6 at B: median APE and signed bias with intervals under the shipped gate, always carve and always plane; the paired differences always carve minus shipped and always plane minus shipped; T2 minus T0 and T6 minus T2 under each policy.
4. **Forced-carve twins of the pose conditions (wave "tier 1b", after tier 1).** C0c, Gc and RFc are C0, G and RF of section 2.3 with the estimator fixed to carve (`--kw '{"volume": "carve"}'` through `eval.par_posereal_run`; never `volume=plane`, which also switches the refinement off), on T0, T2, T6s and T6 at rung B, refinement on, everything else as section 3. Tag `<arm>__<cond>c`. Gate G4, graded as G2: on scenes where the untwinned run chose carve the twin's total equals it per item; every twin item has path carve; sigma is unchanged. Reported per arm and condition: twin against untwinned median APE and signed bias with the paired difference; the share of items whose untwinned path is plane and, on those items, the per-item change of volume and of APE; T2 minus T0, T6 minus T2 and T6s minus T6 within C0c, Gc and RFc next to the untwinned ones.
5. **Sigma by frame subset.** In the tier-1b runs a runtime hook on `foodscan.volume.depth_noise_sigma` (value unchanged; no file of `foodscan/` touched; prototype `results/par_posereal/scripts/gate_sigma_pilot_demo.py`) records per-view residual histograms. Reported per arm and condition, median over the 21 scenes with scene-clustered intervals: sigma(all frames), checked against `run.carve.sigma_mm` to 0.05 mm; sigma(steep frames); sigma(low frames); the number of scenes above 12 mm with all frames and with steep frames only; the paired sigma(all) minus sigma(steep). Steep: T0 all frames; T2 frames 0-23; T6 and T6s frames whose true camera elevation is 35 degrees or more (spec GT); the 35-degree split is also reported for every arm. Next to it, as a check of the matched model and not a tuning target: sigma under RF against the real scans' 2.25 and 4.39 mm.
6. **Reading, in words and not as a rule.** If T6 minus T2 under always carve keeps the shipped +8.4 points, the switch does not carry the loss; if it shrinks toward 0, the gate does. If sigma(steep) is below 12 mm where sigma(all) is above it, low frames trip the gate under pose error; if both are above, the pose error does.
7. **Limits.** Forcing carve is not a repair (on T0 plates it is worse than the shipped gate), and a forced carve on a scan the gate refuses is an output no user gets. Simulated poses and `iphone_v2` depth only. Groups defined by the gate's outcome are selected and small.
8. **Extra compute.** Dual job about 3.3 task-hours (4.2 with margin), 63 tasks; tier 1b about 7.4 task-hours (9.3 with margin), 21 tasks; same partition, CPUs, memory, nice and concurrency limit as section 7; no GPU.
9. **Note on section 1.5 (no declared value depends on it).** The figures quoted there from `docs/SURFACE_BIAS.md` ("the jitter alone costs +1.6 points of APE at P and +3.5 at NP") are differences of medians; the paired change is +0.2 [-0.9, 1.8] at P and +2.4 [0.4, 4.0] at NP (`results/par_claims/surfbias.md`, claim C08).

### A3 (2026-12-04, planner; readings fixed by the implementation and accepted before any variant scan, job or number of this study exists)

1. Gate tolerance of A1 item 7: the 0.1 % is taken of the item's volume V_final (the published `total_ml` is a signed error and can be close to zero), and the band is never tighter than 1e-6 mL. This changes the first implementation, which took 0.1 % of |`total_ml`|.
2. G3 is not applicable (not a stop) when no scene has a G run whose refinement mode differs from "refine"; a G run without its sidecar is a stop.
3. Items are matched pairwise against C0, not jointly across C0, G and RF; a remark is printed when G and RF end on different item sets.
4. T6s at rung B is published with 65 items (66 at P and NP); a C0 re-run that scores the missing item fails G2 for that scene.
5. REFUSAL-DOMINATED is evaluated on C0 and RF, "refused" meaning any refinement mode other than "refine"; the refinement mode is reported for every refinement-on condition.
6. NOT RESOLVABLE is a label for claim B only; for T0 and T2 it is a remark next to the label. WORSE is the remark of claim A; claim B states the same fact in words.
7. A failed plumbing gate gives INCONCLUSIVE with the reason "no label issued"; a missing G1 record adds the flag "G1 NOT VERIFIED".
8. The T6s walk and anchor are computed on the parent's full 64-frame list and the kept rows are selected, so T6s equals T6 at the kept indices under every condition.
9. The anchor moves frame 0 rigidly with the rest (as `gravity_anchored_exported` does); "frame 0 exact" of section 2.1 applies before the anchor.
10. G1 also fails when a spec carries a `rot` or `traj` recipe flag or when the parent of a T6s scan cannot be found; variant generation is gated by G1.
11. The FLOOR interval is a scene bootstrap of 1 - a(G) / a(C0); the loss status reads "NO LOSS AT C0" when L_C0 is 0 or below.
12. The wrapper hooks `foodscan.run_meal.run` as well as `pose_refine`, because the stored run JSONs keep no plane tilt or gravity-fallback flag; the sidecar is their only source.
13. Every `par_` job requests 4 CPUs and 24 GB with 2 BLAS threads; `--time` is three times the planned task time; dependent jobs carry `--kill-on-invalid-dep=yes`; `scripts/bouchet/par_lib.sh` does the locked ssh.
14. The smoke wave is an array of 3 tasks (s902000, s902004, s902008; T0 and T6; C0 at rungs B and P, and G), each grading G2 and G3 for its own scene; the rung-P re-run of the original scan is information only.
15. Order of the waves (A2): `par_pre`, then `par_dual` beside `par_gen` -> `par_smoke` -> tier 1 -> tier 1b. The sigma hook of A2 item 5 is active in the tier-1b runs only, so that the tier-1 runs are exactly those declared before A2.

### A4 (2026-12-04, planner; written before any variant scan, job or number of this study exists)

1. Gate G5 is graded on the published item set. An item that the dual job reports and the published rows lack is listed and left out of every table, so that the three policies are compared on the published items. Known before the run: T6s scene s902016 item 3, which the published runner skips with "no capture" (the published T6s rows at rung B hold 65 items). An item that the published rows hold and the dual job lacks is a STOP for that arm.
2. Concurrency. The waves run one array at a time: `par_pre`, then `par_dual`, then `par_gen` -> `par_smoke` -> tier 1 -> tier 1b, so that at most 16 tasks of this study run at once (the limit agreed with the other session). `par_gen` starts when `par_dual` has ended, whatever its outcome. This replaces the order of A3 item 15; the rest of A3 item 15 stands.
3. The elevation of A2 item 5 is that of the spec camera centre about the generator's orbit centre (`camera.dof.focus`).
4. In gate G4, "sigma is unchanged" is graded like G2, in mm (1e-6 mm, then 0.1 % of sigma for the ENV-DRIFT flag). A G4 STOP withholds the twin tables and never a label.
5. A G5 STOP is recorded in the status line and does not fail the job; an errored, missing or rowless dual result does.
6. The sigma hook also installs a pass-through recorder on `foodscan.run_meal.depth_views` (no value changed, no file of `foodscan/` touched) to attribute views to frames. A median read off the 0.1 mm histograms can differ from the exact value by up to 0.074 mm in degenerate cases; a difference above 0.05 mm is printed as MISMATCH.

### A5 (2026-12-04, planner; written after the pre-flight of the first submission failed, before any variant scan, run or number of this study exists)

1. What happened. The first submission (deploy `code_1141de5f`) stopped at gate G1 in `par_pre`: 65 of the 84 scans were found and all 65 passed (maximum difference 0.0); the 19 missing scans are T0 scenes. Slurm cancelled the five dependent jobs before any task started. Nothing was generated, run or scored.
2. Correction of section 3. The T0 arm is the set of stock scans that the lowring study used, listed in `$S/lowring/lists/T0.txt` (for the 21 plates: 15 under `$S/segbench/scans`, 6 under `$S/mf3dplate/pilot_v2/scans`), not `$S/lowring/arms/T0/scans`, which holds three pilot scenes only. T2, T6s and T6 are under `$S/lowring/arms/<arm>` as declared.
3. The scans and specs of all four arms are reached through a link farm `$S/par/orig/<arm>/{scans,specs}/<scene>` (symbolic links to the directories above, built by `par_pre` from the lowring lists). Every input stays read-only. Gate G1 must pass on all 84 scans before anything else runs, as declared.
4. Nothing else changes: model, conditions, metric, gates, reading rule and tiers are as amended by A1 to A4. The dual job (A2 item 3), which needs T2, T6s and T6 only, is submitted on its own from the first deploy; `par_gen` of the resubmitted chain starts when it has ended, so that one array runs at a time (A4 item 2).

### A6 (2026-12-04, planner; written before this track has read any scan, row or output of the sets named below, and before any variant, run or number of this supplement exists)

1. Request and question. MAIN (planner entry of 2026-12-04 19:51 CST in COORDINATION.md, "FOR PAR (1)") asks for the dual-estimator item rows of A2 item 3 (stock gate, forced carve, plane closing; GT masks) under the pose model of this document, for the 285 plates of the spent sealed set and for the validation plates. Its anatomy of the sealed result (`docs/CONFIRM_ANATOMY.md`, commit 7d74837c on `worktree-state-of-work-and-fixes`) finds the over-estimate of the carve path in small items (signed about +32 % below 10 mL, about +4 % at 80 mL and above) under the simulator's poses, and MAIN/sizepolicy tests a choice of estimator by item size under those poses. The question here: do the small-item over-estimate of carving, and the advantage of plane closing on small items, remain when the poses are the matched model RF, and when they are the true poses G? The sealed run is over (MAIN/results, 18:52 CST) and the set is development data by the planner's entry; nothing read here is test data, and nothing found here can be confirmed on these sets. This is a supplement: it issues no label of section 5 and changes none.

2. Sets (plates only; each read through an explicit list of scene ids, never through a directory listing).
   - S285: the scenes of `results/confirmcap/primary/confirm_plates_both.txt` (sha256 d3d90d12b9d31f334f0e92978bbeadfe75db867759cc3b28a0269cd2b608b265, 285 scenes), captures T0 (the stock capture, 24 frames) and T2 (the low-ring capture, 32 frames): the scan directories the sealed run read.
   - V95: the 95 validation plate scenes of `results/frozen/val` (commit a8683386), the same two captures.
   - D21: the 21 DEV plates of this study, T0 and T2 (rehearsal and gate).
   Not read and not run: any scene of the new sealed set of MAIN/seal2, the train development set, bowls, the 25 accepted scenes outside the primary list. Before anything runs, the implementing agent records the list files, their hashes and the scan roots in the status file.

3. Conditions. RF and G as defined in sections 2 and 3 with A1 (the same generator, each scan's own noise draw, replicate 0, gravity anchor). C0 is not re-run on the full sets: MAIN/sizepolicy produces those rows. C0 is run on 16 scenes of S285 (drawn without replacement from the sorted list with `numpy.random.default_rng(20261204)`), both captures, as a cross-check (item 6, G7).

4. Runner. `eval.corrfit_dual_run`, unchanged, with the flags of the dual job (A2 item 3: `--poses pipeline --depth pipeline --masks gt`: shipped sensing, GT masks, shipped refinement, correction off), pointed at the variant directories. Per item: true volume, stock (gate) volume, forced-carve volume, plane-closing volume, the path the gate chose. Per scan: gate on or off, number of views, sigma (mm), refinement accepted or refused.

5. Order (one array at a time, at most 16 tasks, after the tier-2 / tier-3 chain): lists, link farm and G1 on every scan of S285 and V95; the D21 rehearsal with gate G6; S285 under RF; the C0 subset; S285 under G; V95 under RF. V95 under G is not run unless asked for. The RF rows of S285 are fetched, tabulated and committed as soon as their array ends; the rest follows at the end.

6. Gates, graded as G2 (A1.7 with A3 item 1).
   - G1 on every scan of S285 and V95: the generator reproduces the scan's exported poses (tolerance of section 4). O14 was a statement about the D21 specs; the sealed and validation specs may carry a `recipe`: before any variant is generated the agent states what that key changes for the pose generator, and G1 decides. A scene with a scan that fails G1 is listed and left out in both captures; if more than 5 % of the scenes of a set fail, that set is not run.
   - G6 on D21: under G and RF the stock column equals the tier-1 item rows (`results/par_posereal/items.csv`, commit c6b6c51e) and the forced-carve column equals the twins Gc and RFc, item by item. A STOP cancels every later array.
   - G7 (reported, blocks nothing): the stock column of the C0 subset against the published sealed rows of the same configuration, if the sealed run has one (the agent states which arm, or that none matches), and against MAIN/sizepolicy's rows once they are committed.

7. Tables (descriptive; scene-clustered bootstrap, 2000 resamples, seed 0, as in section 3). Per set, capture, condition and size bin of true volume (the bins of `docs/CONFIRM_ANATOMY.md`: below 10, 10 to 20, 20 to 80, 80 mL and above; the exact edges are copied from MAIN's tool): number of items; median signed error and median strict APE of forced carve, of plane closing and of the stock gate; the paired per-item difference of APE, plane closing minus forced carve; the share of items the gate sends to carve; sigma and the refusal share per condition. The slope of log |error in mL| on log true volume for forced carve. Where C0 rows of the same items exist, the paired differences RF minus C0 and G minus C0 of the signed error of forced carve, by bin.

8. Reading, fixed now, for S285, per capture and for each of the two small bins (below 10 mL; 10 to 20 mL). With S the median signed error of forced carve under RF and [lo, hi] its 95 % interval, the over-estimate of carving PERSISTS if lo > +10 %; it is WITHIN 10 % if lo > -10 % and hi < +10 %; it is REVERSED if hi < -10 %; otherwise UNCLEAR. With D the paired difference of APE (plane closing minus forced carve) under RF: PLANE BETTER if its interval lies below 0, CARVE BETTER if it lies above 0, otherwise NO RESOLVABLE DIFFERENCE. The premise of a size rule (plane closing for small items) is "supported under matched poses" for a capture only if D is PLANE BETTER in the bin below 10 mL; T2 is the capture that ships and is read first. The same words are printed for G as a bound: a premise that also holds under G does not come from pose error. No threshold of this item is changed after the rows exist.

9. Cost. About 3 (D21) + 20 to 25 (S285 under RF) + 1.5 (C0 subset) + 20 to 25 (S285 under G) + 7 to 9 (V95 under RF) task-hours, about 52 to 64 in all at 4 CPUs each, no GPU, nice 2000, logged in COORDINATION.md before submission. If S285 under RF uses more than 40 task-hours, the later arrays are cancelled and the planner decides.

10. Output. `results/par_posereal/size/`: one item table per set (set, capture, condition, scene, item id, true volume, the three volumes, gate path, sigma, refinement, views), the tables of item 7 with the words of item 8, the gate records. Run jsons stay in the scratch. Cluster outputs only under `$S/par/sz`; job names `par_sz_*`.
