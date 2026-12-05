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

### A7 (2026-12-04 21:41 CST, planner; written after the implementation of A6 and its local rehearsal on three DEV plates, before any scan of S285 or V95 has been run and before any row of them exists)

1. Finding, from metadata only (`results/confirm/sealed/META.json`, `results/valcap/scene_table.tsv`, two specs read on the cluster; no result of this supplement exists). 143 of the 285 scenes of S285 and 45 of the 95 scenes of V95 were generated with recipe v2. Its flags `rot` and `traj` make the generator scale the pose noise before the walk (rotation step x 0.5; steps x sqrt(dt / DT_REF_S) and jump rate x dt / DT_REF_S, with dt the mean timestamp spacing), and the scan records the scaled parameters. RF (rotation x 0.5, G_fix) would be applied on top of factors that are already inside the recorded values: that is what O14 (A3 item 10) forbids. A6 item 6 as written would count every v2 scan as a G1 failure and stop both sets.

2. Ruling.
   - O14 concerns the conditions that rescale the recorded noise. RF is run on the recipe-v1 scenes only: 142 scenes of S285 and 50 of V95. No RF-like condition is defined for v2 scenes in this supplement.
   - G (the spec's true poses) and C0 (the scan's own poses) do not use the noise model. They are run on every listed scene whose numeric legs of G1 pass (the stock regeneration reproduces the exported poses; kappa 0 equals the spec's true poses; the frame counts agree), v1 and v2 alike. The C0 subset keeps its 16 pinned scenes (9 v1, 7 v2).
   - V95 is run under G as well (about 3 task-hours): G is the only condition of this supplement that exists on its 45 v2 scenes. This replaces "V95 under G is not run unless asked for" of A6 item 5.
   - The 5 % rule of A6 item 6 is applied per set, condition and recipe (v1 and v2 are separate strata): a stratum with more than 5 % failing scenes is not run under that condition, the other stratum still is. Nothing of G1 is relaxed for a scan that is run under RF.
   - Fallback for G on the v2 stratum, declared now: if the stock-regeneration leg fails on the v2 stratum as a whole (a property of the generator on recipe-v2 parameters, not of single scans), a v2 scan is still run under G when (i) kappa 0 equals the spec's true poses, (ii) the frame counts agree and (iii) every exported pose lies within 5 cm and 10 degrees of the true pose of the same frame (successive orbit frames are about 15 degrees apart, so a shifted frame order fails). Such scans are marked in the rows. C0 needs no generated pose and is run as the scan is.

3. What the simulator's own poses are on the two recipes. On a v1 scene C0 is the stock drift law (the C0 of this study). On a v2 scene C0 is already a reduced law (rotation x 0.5, steps per unit time, no gravity anchor). MAIN's C0 rows therefore hold a second reduced-noise condition on the 143 v2 scenes. Every table of A6 item 7 is printed for the v1 scenes, for the v2 scenes and, where the condition exists on both, for all scenes; C0 is labelled "C0 (stock law)" on v1 and "C0 (recipe-v2 law)" on v2. A contrast between v1 and v2 scenes is a contrast between different scenes that also differ in the other v2 flags (clutter, conf, fx, meta): it is descriptive and decides no word.

4. Reading: two points of A6 item 8 made precise before any row exists.
   - The words for RF are read on the v1 scenes of S285 (142 scenes). The words for G are printed for the v1 scenes (the scenes RF has), for the v2 scenes and for all scenes. The sentence about the premise uses RF on the v1 scenes; the bound uses G on the same v1 scenes; G on the v2 scenes and on all scenes is printed next to it.
   - D is the median over items of the per-item difference APE(plane closing) - APE(forced carve) with a scene-clustered interval: the statistic A6 item 7 declares. The difference of the two medians on the same items (the convention of section 4) is printed beside it with its own word. Where the two words differ the cell is flagged DISAGREE, and the premise is not called supported for that capture.

5. Columns that G6 cannot reach. G6 runs on D21, where every scan is gate-on under G and RF and no item is below 10 mL, so it tests neither the plane-closing column nor the small bins. G7 is therefore extended: on the 16 scenes of the C0 subset the stock, forced-carve and plane-closing columns are compared with MAIN/sizepolicy's rows of the same scenes once those are committed (another runner file over the same estimator code), in addition to the stock column against the published GTM_T0 and GTM_T2 rows. Reported; it blocks nothing.

6. Cost, from the seconds measured in the rehearsal (replaces A6 item 9): about 2 (D21) + 9 (RF, 142 scenes of S285) + 1.4 (C0 subset) + 9 (G, 285 scenes) + 3.5 (RF, 50 scenes of V95) + 3 (G, 95 scenes of V95) = about 28 task-hours, 36 with heavier plates. Stop rule: if the RF array of S285 uses more than 20 task-hours, the later arrays are cancelled and the planner decides.

### A8 (2026-12-04 22:18 CST, planner; the chain of A7 is queued and its pre-flight is running; no row of S285 or V95 has been fetched or read, and none is before this amendment is committed)

Readings of A7 that the implementation needed. Stage SZ-2 took the nearest reading of each and listed it; they are accepted as follows.

1. A7 item 4, "the premise is not called supported for that capture". The DISAGREE flag that withholds the premise is the one on the premise cell itself (RF, the recipe-v1 scenes of S285, the bin below 10 mL, that capture). A DISAGREE flag on the 10 to 20 mL cell is printed and does not withhold the premise, because the premise is defined on the bin below 10 mL alone.
2. A7 item 2, C0. The scan's own poses need no generated variant, so the 16 pinned scenes of the C0 subset are run as they are. The 5 % rule for C0 is taken over the S285 scenes as one stratum; in the fallback regime of the v2 stratum C0 needs only the integrity legs.
3. A7 item 2, "recipe-v1 scenes". A scene counts as v1 for RF only on positive evidence (no recipe record in the spec of either capture and none in `gt.json`); any recipe record, also one without the flags `rot` or `traj`, takes the scene out of the scope of RF.
4. Deploy and jobs: code `$S/par/code_8119f0ed` (commit 8119f0ed, tests 292 passed); par_sz_pre 35777053, par_sz_dev 35777054, par_sz_rf 35777056, par_sz_c0 35777057, par_sz_g 35777058, par_sz_vrf 35777059, par_sz_vg 35777060.

## 11. Results (2026-12-04)

Written after the last job of the study (tier 3 and the match check) had ended. Every table below is copied character for character from the generated file named in the italic line above it (`results/par_posereal/`); nothing in a table is typed by hand. The tables and the lines marked "Copied from" are placed by `results/par_posereal/scripts/build_section11_2c.py` from the template `results/par_posereal/scripts/section11_template_2c.md`; the numbers in the prose of this section were checked against the same files by `results/par_posereal/scripts/provenance_2c.py` (result: `results/par_posereal/tier23_rows/provenance_check.txt`; it tests that every number of the prose occurs in a generated file, not that it is attached to the right arm and condition, which a second, independent reader checked sentence by sentence in 11.8 and 11.9 against the tables, and whose findings are applied). The generated files of tiers 2 and 3 and of the match check are committed in 6dd5a709. Code: deploy commit 77c46cb5 for the resubmitted chain, tier 2, tier 3, the match check and the aggregation (`results/par_posereal/tier23_rows/code_check.txt`, `aggregation_modules.txt`); the dual job ran earlier from the first deploy, before the link farm existed (A5 item 4). The final aggregation is the command of the stage notes, `python -m eval.par_posereal_agg agg --runs <fetch>/out --g1 <fetch>/pre/g1.json --cons <fetch>/cons --out results/par_posereal`, with the 2000-resample, seed-0 bootstrap of section 2.4; the run jsons and sidecars stay in the scratch copy, the consistency files and the job accounting are committed under `results/par_posereal/tier23_rows/`.

### 11.1 Jobs and gates

Job accounting of every job of the study (raw rows: `results/par_posereal/tier23_rows/sacct_2c.txt`; the table and its sum are generated by `results/par_posereal/scripts/jobs_gates_2c.py`). Tier 2, tier 3 and the match check ran as one array at a time (A4 item 2), each submitted to start when the previous one had ended.

*Copied from `results/par_posereal/jobs_gates.md`, section "Jobs".*

| job id | name | submission | role | tasks | states (exit codes) | task wall min / median / max | task-hours | first start - last end (cluster EST) |
|---|---|---|---|---|---|---|---|---|
| 35744769 | par_pre | 1st chain (stopped at G1, A5) | pre-flight: link farm (A5) and gate G1 | 1 | 1 x FAILED 1:0 | 0:01:24 / 0:01:24 / 0:01:24 | 0.02 | 12-04 17:04:30 - 12-04 17:05:54 |
| 35744770 | par_dual | 1st chain (stopped at G1, A5) | dual-estimator job (A2 item 3): gate G5 | 1 | 1 x CANCELLED 0:0 | 0:00:00 / 0:00:00 / 0:00:00 | 0.00 | never started |
| 35744793 | par_gen | 1st chain (stopped at G1, A5) | variant generation | 1 | 1 x CANCELLED 0:0 | 0:00:00 / 0:00:00 / 0:00:00 | 0.00 | never started |
| 35744844 | par_smoke | 1st chain (stopped at G1, A5) | smoke wave: gates G2, G3 | 1 | 1 x CANCELLED 0:0 | 0:00:00 / 0:00:00 / 0:00:00 | 0.00 | never started |
| 35744845 | par_vol_t1 | 1st chain (stopped at G1, A5) | tier 1 (C0, G, RF and the off twins): Look 1, gates G2, G3 | 1 | 1 x CANCELLED 0:0 | 0:00:00 / 0:00:00 / 0:00:00 | 0.00 | never started |
| 35744863 | par_vol_t1b | 1st chain (stopped at G1, A5) | tier 1b (forced-carve twins, sigma hook; A2 items 4, 5): gate G4 | 1 | 1 x CANCELLED 0:0 | 0:00:00 / 0:00:00 / 0:00:00 | 0.00 | never started |
| 35745427 | par_dual | dual alone | dual-estimator job (A2 item 3): gate G5 | 63 | 63 x COMPLETED 0:0 | 0:01:41 / 0:03:15 / 0:06:10 | 3.88 | 12-04 17:13:56 - 12-04 17:39:36 |
| 35747346 | par_pre | 2nd chain (after A5) | pre-flight: link farm (A5) and gate G1 | 1 | 1 x COMPLETED 0:0 | 0:00:22 / 0:00:22 / 0:00:22 | 0.01 | 12-04 17:36:25 - 12-04 17:36:47 |
| 35747348 | par_gen | 2nd chain (after A5) | variant generation | 21 | 21 x COMPLETED 0:0 | 0:00:05 / 0:00:10 / 0:00:18 | 0.06 | 12-04 17:39:40 - 12-04 17:39:58 |
| 35747349 | par_smoke | 2nd chain (after A5) | smoke wave: gates G2, G3 | 3 | 3 x COMPLETED 0:0 | 0:07:44 / 0:07:54 / 0:08:22 | 0.40 | 12-04 17:40:00 - 12-04 17:48:22 |
| 35747350 | par_vol_t1 | 2nd chain (after A5) | tier 1 (C0, G, RF and the off twins): Look 1, gates G2, G3 | 21 | 21 x COMPLETED 0:0 | 0:20:30 / 0:26:55 / 0:41:32 | 9.59 | 12-04 17:48:24 - 12-04 18:52:02 |
| 35747351 | par_vol_t1b | 2nd chain (after A5) | tier 1b (forced-carve twins, sigma hook; A2 items 4, 5): gate G4 | 21 | 21 x COMPLETED 0:0 | 0:20:58 / 0:22:27 / 0:28:01 | 7.90 | 12-04 18:52:05 - 12-04 19:37:29 |
| 35756660 | par_vol_t2 | stage 2c | tier 2 (R1, R2, RT, K25, K50, R1off, R2off) | 21 | 21 x COMPLETED 0:0 | 0:21:20 / 0:40:09 / 0:47:20 | 11.95 | 12-04 19:51:09 - 12-04 21:02:05 |
| 35756688 | par_vol_t3 | stage 2c | tier 3 (RFk1, RFk2, RFlo, RFhi) | 21 | 21 x COMPLETED 0:0 | 0:19:09 / 0:37:14 / 0:41:02 | 11.36 | 12-04 21:02:08 - 12-04 22:05:43 |
| 35756701 | par_cons | stage 2c | match check (section 2.5) | 21 | 21 x COMPLETED 0:0 | 0:02:36 / 0:03:28 / 0:05:01 | 1.24 | 12-04 22:05:46 - 12-04 22:12:43 |

Sum of the task wall times over the rows above: 46.41 task-hours.

Gates G1 to G5, each read from the record named in its last column (G2 and G3 are graded by the aggregator over all 21 scenes of every arm):

*Copied from `results/par_posereal/jobs_gates.md`, section "Gates".*

| gate | what is checked | status | from the record | file |
|---|---|---|---|---|
| G1 | generator identity on every scan (stock regeneration against `frames.jsonl`, kappa 0 against the spec GT, T6s against its parent) | **PASS** | 84 of 84 scans, 0 failed, 0 missing; max abs difference stock - frames.jsonl 0; max kappa-0 deviation 0; scans with a recipe flag 0; tolerance 1e-09 | `tier1_rows/pre/g1.json` |
| G2 | C0 re-run against the published rows of `results/lowring/dev/items.csv` (`total_ml` per item) | **PASS** | T0: PASS (0 mL, 66 items, 21 scenes); T2: PASS (0 mL, 66 items, 21 scenes); T6s: PASS (0 mL, 65 items, 21 scenes); T6: PASS (0 mL, 66 items, 21 scenes); ENV-DRIFT False, STOP False | `summary.json` (gates.G2) |
| G3 | G with the refinement refused against the published rung-P rows | **PASS** | T0: PASS (0 mL, 66 items, 21 scenes); T2: PASS (0 mL, 66 items, 21 scenes); T6s: PASS (0 mL, 66 items, 21 scenes); T6: PASS (0 mL, 66 items, 21 scenes); ENV-DRIFT False, STOP False | `summary.json` (gates.G3) |
| G4 | forced-carve twins against the untwinned runs (totals, path, sigma) | **PASS** | 12 of 12 arm-condition pairs pass in totals and in sigma; max abs difference of the totals 0 mL; ENV-DRIFT False, STOP False | `twins.json` (g4) |
| G5 | dual job stock volume against the published rows, graded on the published item set (A4 item 1) | **PASS** | T0: PASS (4.95e-12 mL, 66 items); T2: PASS (0 mL, 66 items); T6s: PASS (0 mL, 65 items); T6: PASS (0 mL, 66 items) | `dual.json` (g5) |

*Copied from `results/par_posereal/summary.md`, section "Plumbing gates (graded, A1.7)".*

| gate | status | per arm: status (max |diff| mL, items, scenes) |
|---|---|---|
| G2 | **PASS** | T0: PASS (0.000000, 66, 21); T2: PASS (0.000000, 66, 21); T6s: PASS (0.000000, 65, 21); T6: PASS (0.000000, 66, 21) |
| G3 | **PASS** | T0: PASS (0.000000, 66, 21); T2: PASS (0.000000, 66, 21); T6s: PASS (0.000000, 66, 21); T6: PASS (0.000000, 66, 21) |

ENV-DRIFT flag: off.  Gate STOP: no.

### 11.2 Look 1 labels, with remarks and flags

The labels are those issued at Look 1 (after tier 1, commit c6b6c51e). The label cell and the remarks cell of every arm are identical to the table of that commit (`results/par_posereal/tier23_rows/labels_check_vs_c6b6c51e.txt`, made by `scripts/labels_check_2c.py`); tiers 2 and 3 added only the flag text of the FRAGILE test in the flags cell and filled the D_R2 column. No arm carries NON-MONOTONE. The heading text "Look 1: tier 1 conditions C0, G, RF only" is the aggregator's fixed heading: the labels use those conditions only.

*Copied from `results/par_posereal/summary.md`, section "The four primary readings (Look 1: tier 1 conditions C0, G, RF only)".*

| arm | claim | label | remarks | flags | a(C0) | D_G = Gap_A [CI] | resolvable | D_RF [CI] | D_R2 [CI] (T0: = R1) | FLOOR D_G / a(C0) [CI] |
|---|---|---|---|---|---|---|---|---|---|---|
| T0 | A | **LITTLE** | arm NOT RESOLVABLE (Gap_A < 5.0 points or hi_G >= 0): the pose effect is not separable from sensing noise at this N | ABSORBED; FRAGILE (RFhi: INCONCLUSIVE) | 13.6 [9.6, 19.2] | 3.3 [-0.1, 8.8] | no | 1.1 [-3.3, 6.5] | 2.1 [-0.7, 7.8] | 25 [-1, 47] % |
| T2 | A | **INCONCLUSIVE** | arm NOT RESOLVABLE (Gap_A < 5.0 points or hi_G >= 0): the pose effect is not separable from sensing noise at this N | ABSORBED | 11.3 [6.8, 16.2] | 3.7 [-1.2, 7.9] | no | 2.7 [-1.8, 7.9] | 2.3 [-2.1, 7.8] | 32 [-18, 51] % |
| T6s | B | **MOST** | - | REFUSAL-DOMINATED (C0 43%) | 19.2 [11.7, 31.6] | 12.1 [4.4, 25.3] | yes | 12.3 [3.9, 25.3] | 10.7 [2.4, 23.5] | 63 [38, 81] % |
| T6 | B | **MOST** | - | REFUSAL-DOMINATED (C0 52%) | 19.7 [11.5, 31.7] | 12.4 [3.7, 24.4] | yes | 12.2 [2.6, 24.6] | 11.8 [2.5, 23.8] | 63 [33, 77] % |

Flags: ABSORBED: the shipped pipeline is insensitive to this pose model after its refinement (the poses the fusion used differ by less than 20 % between RF and C0, in translation and rotation); the label answers that, and not 'real poses would give the same volume'; FRAGILE: the label changes when RF is replaced by the replicate-pooled RF, RFlo or RFhi, or (claim B) when read with RT; REFUSAL-DOMINATED: the refinement did not accept in at least 25 % of the scenes of C0 or RF: those scenes used the injected poses as given.

### 11.3 Condition table (every condition against C0, matched items)

The rows RT (= RF), R2 (= R1) and R2off (= R1off) of T0 are the same runs by definition (section 2.3). The columns are those of `eval.par_posereal_agg` (median strict APE with scene-clustered 95 % interval, paired difference Delta against C0 on the matched items, D = -Delta, refinement not accepted, the pose error of the poses given and of the poses the fusion used).

#### T0

*Copied from `results/par_posereal/summary.md`, section "T0: all conditions against C0 (matched items; Delta negative = lowers the error)".*

| condition | n items / scenes | APE median [CI] (C0 same items) | signed [CI] | Delta [CI] | D | median of the paired item differences [CI] | items improved / worse | mean APE | below 10 % (median and upper bound) | path != C0 | refinement not accepted | plane tilt med deg / gravity fallback | poses given: rigid t mm / r deg / raw t mm / r deg | used by the fusion |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C0 | 66 / 21 | 13.6 [9.6, 19.2] (13.6 [9.6, 19.2]) | 10.6 [5.4, 17.2] | 0.0 [0.0, 0.0] | 0.0 | 0.0 [0.0, 0.0] | 0.00 / 0.00 | 19.7 | no | 0.00 | 5% | 1.65 / 43% | 8.3 / 2.17 / 12.8 / 3.22 | 1.2 / 0.37 / 13.9 / 2.51 |
| G | 66 / 21 | 10.3 [8.8, 16.2] (13.6 [9.6, 19.2]) | 9.3 [3.6, 13.8] | -3.3 [-8.8, 0.1] | 3.3 | -2.5 [-4.3, -0.5] | 0.67 / 0.33 | 15.4 | no | 0.29 | 100% | 0.04 / 0% | 0.0 / 0.00 / 0.0 / 0.00 | 0.0 / 0.00 / 0.0 / 0.00 |
| RF | 66 / 21 | 12.5 [9.6, 20.5] (13.6 [9.6, 19.2]) | 11.4 [6.9, 20.5] | -1.1 [-6.5, 3.3] | 1.1 | 0.1 [-0.2, 0.5] | 0.42 / 0.58 | 17.8 | no | 0.29 | 0% | 0.87 / 5% | 5.7 / 1.66 / 9.3 / 1.18 | 1.2 / 0.36 / 8.7 / 1.01 |
| C0off | 66 / 21 | 17.1 [13.6, 23.2] (13.6 [9.6, 19.2]) | 5.0 [-9.2, 11.9] | 3.5 [-2.5, 9.3] | -3.5 | 0.0 [-1.9, 5.5] | 0.44 / 0.48 | 22.6 | no | 0.12 | - | 1.54 / 38% | 8.3 / 2.17 / 12.8 / 3.22 | 8.3 / 2.17 / 12.8 / 3.22 |
| RFoff | 66 / 21 | 13.9 [11.6, 18.0] (13.6 [9.6, 19.2]) | -0.6 [-12.2, 5.2] | 0.2 [-6.1, 4.6] | -0.2 | -2.7 [-4.8, 3.4] | 0.56 / 0.44 | 17.2 | no | 0.35 | - | 1.16 / 19% | 5.7 / 1.66 / 9.3 / 1.18 | 5.7 / 1.66 / 9.3 / 1.18 |
| R1 | 66 / 21 | 11.6 [8.5, 15.3] (13.6 [9.6, 19.2]) | 10.9 [7.1, 15.3] | -2.1 [-7.8, 0.7] | 2.1 | 0.1 [-0.8, 0.4] | 0.47 / 0.53 | 17.6 | no | 0.26 | 0% | 0.80 / 14% | 5.7 / 1.66 / 9.8 / 1.61 | 1.2 / 0.36 / 10.0 / 1.28 |
| R2 (= R1) | 66 / 21 | 11.6 [8.5, 15.3] (13.6 [9.6, 19.2]) | 10.9 [7.1, 15.3] | -2.1 [-7.8, 0.7] | 2.1 | 0.1 [-0.8, 0.4] | 0.47 / 0.53 | 17.6 | no | 0.26 | 0% | 0.80 / 14% | 5.7 / 1.66 / 9.8 / 1.61 | 1.2 / 0.36 / 10.0 / 1.28 |
| RT (= RF) | 66 / 21 | 12.5 [9.6, 20.5] (13.6 [9.6, 19.2]) | 11.4 [6.9, 20.5] | -1.1 [-6.5, 3.3] | 1.1 | 0.1 [-0.2, 0.5] | 0.42 / 0.58 | 17.8 | no | 0.29 | 0% | 0.87 / 5% | 5.7 / 1.66 / 9.3 / 1.18 | 1.2 / 0.36 / 8.7 / 1.01 |
| K25 | 66 / 21 | 10.7 [8.8, 15.9] (13.6 [9.6, 19.2]) | 9.8 [6.5, 14.7] | -3.0 [-8.7, 1.9] | 3.0 | -0.0 [-3.0, 0.6] | 0.52 / 0.48 | 16.4 | no | 0.29 | 24% | 0.47 / 0% | 2.1 / 0.54 / 3.3 / 0.81 | 1.3 / 0.38 / 3.6 / 0.67 |
| K50 | 66 / 21 | 10.8 [7.2, 14.7] (13.6 [9.6, 19.2]) | 10.3 [7.1, 14.7] | -2.8 [-9.3, 1.3] | 2.8 | 0.2 [-0.3, 1.1] | 0.44 / 0.56 | 17.3 | no | 0.26 | 10% | 0.82 / 14% | 4.2 / 1.09 / 6.5 / 1.61 | 1.2 / 0.38 / 6.8 / 1.28 |
| R1off | 66 / 21 | 12.9 [9.3, 16.0] (13.6 [9.6, 19.2]) | 0.5 [-6.4, 7.2] | -0.7 [-7.3, 3.8] | 0.7 | -3.5 [-5.9, 2.9] | 0.58 / 0.42 | 16.1 | no | 0.26 | - | 0.77 / 10% | 5.7 / 1.66 / 9.8 / 1.61 | 5.7 / 1.66 / 9.8 / 1.61 |
| R2off (= R1off) | 66 / 21 | 12.9 [9.3, 16.0] (13.6 [9.6, 19.2]) | 0.5 [-6.4, 7.2] | -0.7 [-7.3, 3.8] | 0.7 | -3.5 [-5.9, 2.9] | 0.58 / 0.42 | 16.1 | no | 0.26 | - | 0.77 / 10% | 5.7 / 1.66 / 9.8 / 1.61 | 5.7 / 1.66 / 9.8 / 1.61 |
| RFk1 | 66 / 21 | 12.2 [9.3, 16.3] (13.6 [9.6, 19.2]) | 10.5 [6.9, 15.1] | -1.4 [-7.6, 1.4] | 1.4 | -0.0 [-1.3, 0.6] | 0.52 / 0.48 | 17.0 | no | 0.29 | 0% | 0.78 / 5% | 5.2 / 1.39 / 10.2 / 1.53 | 1.2 / 0.36 / 9.1 / 1.20 |
| RFk2 | 66 / 21 | 11.9 [8.9, 15.5] (13.6 [9.6, 19.2]) | 11.5 [5.5, 15.5] | -1.7 [-7.9, 1.3] | 1.7 | 0.3 [-0.2, 1.3] | 0.44 / 0.56 | 17.8 | no | 0.35 | 0% | 0.98 / 19% | 5.3 / 1.38 / 10.1 / 1.61 | 1.2 / 0.36 / 9.2 / 1.21 |
| RFlo | 66 / 21 | 12.6 [9.7, 20.6] (13.6 [9.6, 19.2]) | 12.3 [7.0, 20.6] | -1.0 [-6.7, 3.4] | 1.0 | 0.0 [-0.4, 0.4] | 0.48 / 0.52 | 17.6 | no | 0.29 | 0% | 0.85 / 5% | 5.2 / 1.29 / 8.3 / 0.92 | 1.2 / 0.36 / 8.5 / 0.91 |
| RFhi | 66 / 21 | 10.8 [8.2, 20.8] (13.6 [9.6, 19.2]) | 8.9 [2.7, 13.8] | -2.8 [-8.6, 3.9] | 2.8 | 0.0 [-1.6, 0.6] | 0.48 / 0.52 | 18.1 | no | 0.33 | 5% | 0.98 / 10% | 8.3 / 2.17 / 10.8 / 1.81 | 1.2 / 0.37 / 9.8 / 1.59 |

#### T2

*Copied from `results/par_posereal/summary.md`, section "T2: all conditions against C0 (matched items; Delta negative = lowers the error)".*

| condition | n items / scenes | APE median [CI] (C0 same items) | signed [CI] | Delta [CI] | D | median of the paired item differences [CI] | items improved / worse | mean APE | below 10 % (median and upper bound) | path != C0 | refinement not accepted | plane tilt med deg / gravity fallback | poses given: rigid t mm / r deg / raw t mm / r deg | used by the fusion |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C0 | 66 / 21 | 11.3 [6.8, 16.2] (11.3 [6.8, 16.2]) | 2.0 [-4.0, 8.6] | 0.0 [0.0, 0.0] | 0.0 | 0.0 [0.0, 0.0] | 0.00 / 0.00 | 14.5 | no | 0.00 | 5% | 2.02 / 52% | 10.5 / 2.52 / 16.6 / 3.89 | 1.5 / 0.36 / 15.7 / 2.58 |
| G | 66 / 21 | 7.7 [5.9, 10.1] (11.3 [6.8, 16.2]) | 3.5 [-1.2, 7.6] | -3.7 [-7.9, 1.2] | 3.7 | -1.2 [-4.3, 0.3] | 0.59 / 0.41 | 11.6 | no | 0.45 | 100% | 0.03 / 0% | 0.0 / 0.00 / 0.0 / 0.00 | 0.0 / 0.00 / 0.0 / 0.00 |
| RF | 66 / 21 | 8.7 [5.6, 11.1] (11.3 [6.8, 16.2]) | 5.5 [1.8, 10.0] | -2.7 [-7.9, 1.8] | 2.7 | 0.0 [-1.5, 0.7] | 0.48 / 0.52 | 12.7 | no | 0.45 | 0% | 0.46 / 0% | 6.6 / 1.21 / 9.7 / 0.99 | 1.5 / 0.37 / 10.1 / 0.70 |
| C0off | 66 / 21 | 17.4 [13.0, 22.7] (11.3 [6.8, 16.2]) | -5.6 [-13.9, 7.4] | 6.0 [0.4, 12.6] | -6.0 | 4.3 [0.7, 8.2] | 0.30 / 0.67 | 22.1 | no | 0.20 | - | 1.64 / 43% | 10.5 / 2.52 / 16.6 / 3.89 | 10.5 / 2.52 / 16.6 / 3.89 |
| RFoff | 66 / 21 | 11.7 [9.5, 15.6] (11.3 [6.8, 16.2]) | -0.6 [-7.3, 6.0] | 0.4 [-3.9, 6.3] | -0.4 | -0.7 [-2.8, 1.9] | 0.58 / 0.42 | 14.2 | no | 0.45 | - | 0.73 / 5% | 6.6 / 1.21 / 9.7 / 0.99 | 6.6 / 1.21 / 9.7 / 0.99 |
| R1 | 66 / 21 | 9.8 [6.5, 14.2] (11.3 [6.8, 16.2]) | 7.1 [2.7, 14.2] | -1.5 [-6.9, 3.7] | 1.5 | 0.2 [-0.5, 0.7] | 0.42 / 0.58 | 13.9 | no | 0.35 | 0% | 1.00 / 24% | 7.2 / 1.40 / 11.1 / 1.96 | 1.5 / 0.37 / 11.4 / 1.29 |
| R2 | 66 / 21 | 9.0 [6.0, 11.6] (11.3 [6.8, 16.2]) | 6.5 [2.1, 9.8] | -2.3 [-7.8, 2.1] | 2.3 | 0.1 [-0.9, 0.8] | 0.47 / 0.53 | 14.1 | no | 0.42 | 0% | 0.88 / 14% | 6.6 / 1.21 / 10.3 / 1.70 | 1.5 / 0.37 / 10.2 / 1.12 |
| RT | 66 / 21 | 8.4 [5.8, 10.9] (11.3 [6.8, 16.2]) | 5.2 [1.4, 9.5] | -3.0 [-8.3, 1.5] | 3.0 | 0.1 [-1.0, 0.8] | 0.47 / 0.53 | 12.7 | no | 0.45 | 0% | 0.47 / 0% | 7.2 / 1.40 / 10.5 / 1.14 | 1.5 / 0.37 / 11.2 / 0.75 |
| K25 | 66 / 21 | 7.5 [5.1, 10.6] (11.3 [6.8, 16.2]) | 5.7 [2.1, 9.7] | -3.8 [-8.9, 1.6] | 3.8 | -0.2 [-1.1, 1.1] | 0.53 / 0.47 | 12.4 | no | 0.45 | 19% | 0.51 / 0% | 2.6 / 0.64 / 4.2 / 0.98 | 1.4 / 0.36 / 4.0 / 0.72 |
| K50 | 66 / 21 | 9.5 [5.5, 14.8] (11.3 [6.8, 16.2]) | 6.9 [2.1, 14.8] | -1.8 [-7.2, 3.9] | 1.8 | -0.3 [-0.9, 0.3] | 0.59 / 0.41 | 13.8 | no | 0.35 | 0% | 1.00 / 24% | 5.2 / 1.27 / 8.3 / 1.96 | 1.5 / 0.37 / 7.9 / 1.29 |
| R1off | 66 / 21 | 15.2 [10.5, 19.2] (11.3 [6.8, 16.2]) | 1.3 [-7.1, 11.1] | 3.9 [-2.1, 8.8] | -3.9 | 0.2 [-1.4, 5.0] | 0.50 / 0.50 | 17.6 | no | 0.42 | - | 0.88 / 5% | 7.2 / 1.40 / 11.1 / 1.96 | 7.2 / 1.40 / 11.1 / 1.96 |
| R2off | 66 / 21 | 11.6 [8.3, 17.4] (11.3 [6.8, 16.2]) | -0.5 [-7.6, 4.6] | 0.2 [-3.8, 6.2] | -0.2 | 0.1 [-3.1, 2.2] | 0.48 / 0.52 | 14.6 | no | 0.45 | - | 0.83 / 0% | 6.6 / 1.21 / 10.3 / 1.70 | 6.6 / 1.21 / 10.3 / 1.70 |
| RFk1 | 66 / 21 | 8.5 [5.7, 10.4] (11.3 [6.8, 16.2]) | 5.8 [1.8, 10.1] | -2.8 [-8.1, 2.0] | 2.8 | 0.1 [-1.6, 0.7] | 0.48 / 0.52 | 12.5 | no | 0.45 | 0% | 0.49 / 0% | 7.5 / 1.04 / 10.7 / 1.27 | 1.5 / 0.37 / 10.1 / 0.91 |
| RFk2 | 66 / 21 | 9.2 [5.7, 11.3] (11.3 [6.8, 16.2]) | 5.9 [1.8, 10.2] | -2.2 [-8.0, 2.2] | 2.2 | -0.1 [-1.0, 0.6] | 0.52 / 0.48 | 12.7 | no | 0.45 | 0% | 0.40 / 0% | 6.4 / 1.04 / 10.6 / 1.09 | 1.5 / 0.36 / 10.6 / 0.76 |
| RFlo | 66 / 21 | 7.6 [5.2, 11.0] (11.3 [6.8, 16.2]) | 4.5 [1.9, 9.7] | -3.7 [-8.2, 1.0] | 3.7 | -0.1 [-2.3, 0.7] | 0.52 / 0.48 | 12.6 | no | 0.45 | 0% | 0.44 / 0% | 5.7 / 0.75 / 9.0 / 0.70 | 1.5 / 0.37 / 9.8 / 0.61 |
| RFhi | 66 / 21 | 8.6 [5.9, 11.8] (11.3 [6.8, 16.2]) | 6.0 [1.5, 9.7] | -2.7 [-8.0, 2.2] | 2.7 | -0.0 [-1.2, 1.2] | 0.50 / 0.50 | 13.0 | no | 0.45 | 0% | 0.62 / 0% | 9.5 / 2.19 / 11.7 / 1.85 | 1.4 / 0.36 / 10.1 / 0.98 |

#### T6s

*Copied from `results/par_posereal/summary.md`, section "T6s: all conditions against C0 (matched items; Delta negative = lowers the error)".*

| condition | n items / scenes | APE median [CI] (C0 same items) | signed [CI] | Delta [CI] | D | median of the paired item differences [CI] | items improved / worse | mean APE | below 10 % (median and upper bound) | path != C0 | refinement not accepted | plane tilt med deg / gravity fallback | poses given: rigid t mm / r deg / raw t mm / r deg | used by the fusion |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C0 | 65 / 21 | 19.2 [11.7, 31.6] (19.2 [11.7, 31.6]) | -11.7 [-30.0, -5.5] | 0.0 [0.0, 0.0] | 0.0 | 0.0 [0.0, 0.0] | 0.00 / 0.00 | 26.5 | no | 0.00 | 43% | 3.35 / 86% | 14.6 / 2.95 / 24.2 / 5.25 | 3.0 / 0.70 / 25.7 / 4.68 |
| G | 65 / 21 | 7.2 [4.9, 9.4] (19.2 [11.7, 31.6]) | 0.5 [-2.8, 4.3] | -12.1 [-25.3, -4.4] | 12.1 | -10.8 [-23.9, -6.3] | 0.78 / 0.22 | 9.5 | yes | 0.77 | 100% | 0.03 / 0% | 0.0 / 0.00 / 0.0 / 0.00 | 0.0 / 0.00 / 0.0 / 0.00 |
| RF | 65 / 21 | 7.0 [4.7, 8.7] (19.2 [11.7, 31.6]) | 2.2 [-0.8, 5.5] | -12.3 [-25.3, -3.9] | 12.3 | -10.3 [-22.0, -4.5] | 0.75 / 0.25 | 10.1 | yes | 0.77 | 0% | 0.64 / 0% | 6.6 / 1.22 / 10.9 / 1.32 | 2.0 / 0.39 / 8.6 / 1.02 |
| C0off | 65 / 21 | 32.1 [21.6, 38.8] (19.2 [11.7, 31.6]) | -31.6 [-38.5, -12.9] | 12.8 [1.7, 20.7] | -12.8 | 0.0 [0.0, 2.7] | 0.14 / 0.38 | 34.3 | no | 0.25 | - | 3.55 / 71% | 14.6 / 2.95 / 24.2 / 5.25 | 14.6 / 2.95 / 24.2 / 5.25 |
| RFoff | 65 / 21 | 14.9 [12.3, 19.7] (19.2 [11.7, 31.6]) | -7.4 [-17.4, 1.2] | -4.3 [-16.4, 3.7] | 4.3 | -6.5 [-16.6, 0.6] | 0.62 / 0.38 | 17.4 | no | 0.63 | - | 0.60 / 10% | 6.6 / 1.22 / 10.9 / 1.32 | 6.6 / 1.22 / 10.9 / 1.32 |
| R1 | 62 / 21 | 10.0 [7.8, 16.0] (18.3 [11.7, 30.0]) | -0.6 [-7.4, 6.7] | -8.3 [-20.2, -1.2] | 8.3 | -5.6 [-9.9, -0.1] | 0.68 / 0.32 | 16.4 | no | 0.42 | 14% | 1.71 / 48% | 11.3 / 1.91 / 18.7 / 2.62 | 2.5 / 0.47 / 17.4 / 2.30 |
| R2 | 65 / 21 | 8.6 [6.8, 11.1] (19.2 [11.7, 31.6]) | 3.6 [-1.2, 10.2] | -10.7 [-23.5, -2.4] | 10.7 | -10.3 [-20.1, -3.6] | 0.77 / 0.23 | 12.0 | no | 0.72 | 0% | 1.05 / 14% | 6.6 / 1.22 / 11.6 / 1.61 | 2.0 / 0.39 / 11.1 / 1.36 |
| RT | 65 / 21 | 9.5 [7.0, 13.6] (19.2 [11.7, 31.6]) | -1.4 [-7.1, 4.2] | -9.7 [-22.3, -2.0] | 9.7 | -5.8 [-10.1, -0.3] | 0.68 / 0.32 | 17.0 | no | 0.62 | 14% | 0.93 / 5% | 11.3 / 1.91 / 15.2 / 1.98 | 2.5 / 0.47 / 13.7 / 1.68 |
| K25 | 65 / 21 | 7.7 [5.3, 13.0] (19.2 [11.7, 31.6]) | 3.6 [0.9, 9.6] | -11.5 [-24.7, -3.6] | 11.5 | -10.7 [-21.3, -1.9] | 0.74 / 0.26 | 11.2 | no | 0.77 | 19% | 0.88 / 10% | 3.9 / 0.73 / 6.2 / 1.31 | 1.8 / 0.39 / 6.6 / 1.13 |
| K50 | 65 / 21 | 9.6 [8.0, 14.7] (19.2 [11.7, 31.6]) | 3.3 [-3.2, 12.9] | -9.6 [-21.3, -1.8] | 9.6 | -8.9 [-21.2, -3.7] | 0.74 / 0.26 | 12.4 | no | 0.49 | 5% | 1.70 / 48% | 7.7 / 1.46 / 12.3 / 2.62 | 2.1 / 0.40 / 12.8 / 2.16 |
| R1off | 62 / 21 | 21.8 [17.7, 36.9] (18.3 [11.7, 30.0]) | -21.0 [-36.9, -17.2] | 3.5 [-3.5, 17.5] | -3.5 | 4.6 [-2.8, 14.1] | 0.39 / 0.61 | 30.9 | no | 0.40 | - | 1.82 / 33% | 11.3 / 1.91 / 18.7 / 2.62 | 11.3 / 1.91 / 18.7 / 2.62 |
| R2off | 65 / 21 | 16.8 [12.3, 20.8] (19.2 [11.7, 31.6]) | -7.3 [-16.8, -1.9] | -2.4 [-14.5, 4.8] | 2.4 | -4.1 [-11.4, -0.4] | 0.65 / 0.35 | 19.0 | no | 0.49 | - | 1.06 / 29% | 6.6 / 1.22 / 11.6 / 1.61 | 6.6 / 1.22 / 11.6 / 1.61 |
| RFk1 | 65 / 21 | 8.0 [4.7, 9.9] (19.2 [11.7, 31.6]) | 2.6 [-1.2, 8.2] | -11.2 [-25.5, -2.8] | 11.2 | -11.4 [-20.4, -4.0] | 0.74 / 0.26 | 10.4 | yes | 0.77 | 0% | 0.55 / 0% | 7.6 / 1.27 / 9.9 / 1.35 | 1.9 / 0.38 / 8.0 / 1.04 |
| RFk2 | 65 / 21 | 8.7 [5.4, 10.3] (19.2 [11.7, 31.6]) | 3.5 [-0.6, 9.6] | -10.5 [-24.4, -2.5] | 10.5 | -10.2 [-22.1, -2.5] | 0.72 / 0.28 | 10.9 | no | 0.77 | 0% | 0.60 / 0% | 5.8 / 0.97 / 10.9 / 1.10 | 1.9 / 0.39 / 8.8 / 0.74 |
| RFlo | 65 / 21 | 6.8 [4.5, 10.0] (19.2 [11.7, 31.6]) | 2.2 [-1.1, 5.5] | -12.4 [-25.7, -3.5] | 12.4 | -11.7 [-22.0, -4.6] | 0.75 / 0.25 | 10.1 | no | 0.77 | 0% | 0.60 / 0% | 5.7 / 0.71 / 9.2 / 0.74 | 2.0 / 0.38 / 8.1 / 0.89 |
| RFhi | 65 / 21 | 8.0 [5.8, 12.8] (19.2 [11.7, 31.6]) | 3.3 [-0.2, 8.3] | -11.2 [-24.4, -3.3] | 11.2 | -10.0 [-19.4, -1.8] | 0.72 / 0.28 | 11.9 | no | 0.72 | 5% | 0.75 / 0% | 9.3 / 1.86 / 13.2 / 2.27 | 2.3 / 0.44 / 10.0 / 1.32 |

#### T6

*Copied from `results/par_posereal/summary.md`, section "T6: all conditions against C0 (matched items; Delta negative = lowers the error)".*

| condition | n items / scenes | APE median [CI] (C0 same items) | signed [CI] | Delta [CI] | D | median of the paired item differences [CI] | items improved / worse | mean APE | below 10 % (median and upper bound) | path != C0 | refinement not accepted | plane tilt med deg / gravity fallback | poses given: rigid t mm / r deg / raw t mm / r deg | used by the fusion |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C0 | 66 / 21 | 19.7 [11.5, 31.7] (19.7 [11.5, 31.7]) | -13.1 [-29.9, -4.7] | 0.0 [0.0, 0.0] | 0.0 | 0.0 [0.0, 0.0] | 0.00 / 0.00 | 28.7 | no | 0.00 | 52% | 3.36 / 81% | 15.0 / 2.91 / 24.5 / 5.28 | 10.2 / 2.45 / 23.9 / 4.81 |
| G | 66 / 21 | 7.3 [5.4, 9.8] (19.7 [11.5, 31.7]) | 1.5 [-3.0, 5.2] | -12.4 [-24.4, -3.7] | 12.4 | -10.8 [-24.5, -3.8] | 0.73 / 0.27 | 10.4 | yes | 0.80 | 100% | 0.03 / 0% | 0.0 / 0.00 / 0.0 / 0.00 | 0.0 / 0.00 / 0.0 / 0.00 |
| RF | 66 / 21 | 7.5 [4.8, 9.8] (19.7 [11.5, 31.7]) | 2.8 [-0.4, 8.7] | -12.2 [-24.6, -2.6] | 12.2 | -10.0 [-27.3, -0.9] | 0.70 / 0.30 | 11.2 | yes | 0.80 | 0% | 0.60 / 0% | 6.6 / 1.21 / 11.2 / 1.33 | 1.7 / 0.36 / 8.7 / 0.91 |
| C0off | 66 / 21 | 31.1 [27.3, 43.8] (19.7 [11.5, 31.7]) | -29.1 [-41.1, -18.7] | 11.4 [2.8, 22.4] | -11.4 | 0.0 [0.0, 2.0] | 0.08 / 0.35 | 36.9 | no | 0.17 | - | 3.52 / 67% | 15.0 / 2.91 / 24.5 / 5.28 | 15.0 / 2.91 / 24.5 / 5.28 |
| RFoff | 66 / 21 | 15.8 [11.8, 20.9] (19.7 [11.5, 31.7]) | -7.8 [-16.3, -3.8] | -3.9 [-14.6, 4.8] | 3.9 | -4.7 [-12.1, 1.4] | 0.62 / 0.38 | 19.1 | no | 0.48 | - | 0.60 / 10% | 6.6 / 1.21 / 11.2 / 1.33 | 6.6 / 1.21 / 11.2 / 1.33 |
| R1 | 62 / 21 | 10.1 [6.7, 16.9] (19.0 [11.0, 28.0]) | -1.6 [-6.1, 6.9] | -8.9 [-17.5, 0.7] | 8.9 | -7.1 [-12.8, -0.0] | 0.66 / 0.34 | 15.3 | no | 0.45 | 14% | 1.72 / 48% | 11.2 / 1.96 / 18.9 / 2.63 | 2.1 / 0.42 / 17.6 / 2.32 |
| R2 | 66 / 21 | 7.9 [5.7, 12.0] (19.7 [11.5, 31.7]) | 3.4 [-0.3, 10.3] | -11.8 [-23.8, -2.5] | 11.8 | -9.3 [-25.3, -0.4] | 0.70 / 0.30 | 12.4 | no | 0.73 | 0% | 1.03 / 14% | 6.6 / 1.21 / 11.8 / 1.61 | 1.7 / 0.36 / 11.1 / 1.39 |
| RT | 66 / 21 | 8.8 [7.2, 15.7] (19.7 [11.5, 31.7]) | -0.9 [-7.2, 4.8] | -11.0 [-20.9, -1.9] | 11.0 | -4.7 [-10.8, -0.2] | 0.64 / 0.36 | 18.4 | no | 0.68 | 14% | 0.98 / 5% | 11.2 / 1.96 / 16.0 / 2.03 | 2.1 / 0.42 / 13.9 / 1.66 |
| K25 | 66 / 21 | 8.4 [6.0, 12.0] (19.7 [11.5, 31.7]) | 4.4 [0.3, 10.6] | -11.4 [-23.6, -2.3] | 11.4 | -8.7 [-27.0, -1.5] | 0.68 / 0.32 | 12.2 | no | 0.80 | 10% | 0.86 / 10% | 3.8 / 0.73 / 6.3 / 1.31 | 1.6 / 0.35 / 6.2 / 1.14 |
| K50 | 66 / 21 | 11.0 [7.4, 16.4] (19.7 [11.5, 31.7]) | 2.4 [-3.6, 12.8] | -8.7 [-19.6, 0.3] | 8.7 | -9.2 [-19.4, -4.2] | 0.68 / 0.32 | 13.2 | no | 0.53 | 0% | 1.70 / 48% | 7.6 / 1.46 / 12.6 / 2.63 | 1.8 / 0.39 / 12.9 / 2.23 |
| R1off | 62 / 21 | 26.9 [19.4, 34.4] (19.0 [11.0, 28.0]) | -22.1 [-34.4, -10.7] | 7.9 [-2.1, 20.2] | -7.9 | 2.0 [-1.7, 11.0] | 0.40 / 0.60 | 30.2 | no | 0.45 | - | 1.84 / 38% | 11.2 / 1.96 / 18.9 / 2.63 | 11.2 / 1.96 / 18.9 / 2.63 |
| R2off | 66 / 21 | 17.7 [10.7, 22.6] (19.7 [11.5, 31.7]) | -7.9 [-20.9, -2.6] | -2.1 [-14.1, 6.6] | 2.1 | -5.5 [-12.6, -0.4] | 0.67 / 0.33 | 20.0 | no | 0.52 | - | 1.03 / 24% | 6.6 / 1.21 / 11.8 / 1.61 | 6.6 / 1.21 / 11.8 / 1.61 |
| RFk1 | 66 / 21 | 7.8 [5.0, 11.7] (19.7 [11.5, 31.7]) | 2.7 [-0.4, 10.2] | -11.9 [-24.1, -2.0] | 11.9 | -10.8 [-26.1, -0.7] | 0.68 / 0.32 | 11.4 | no | 0.80 | 0% | 0.58 / 0% | 7.8 / 1.25 / 9.5 / 1.35 | 1.7 / 0.37 / 8.3 / 1.06 |
| RFk2 | 66 / 21 | 8.5 [5.8, 12.1] (19.7 [11.5, 31.7]) | 3.1 [-0.6, 10.2] | -11.2 [-23.7, -2.0] | 11.2 | -8.8 [-27.4, 0.5] | 0.64 / 0.36 | 11.4 | no | 0.80 | 0% | 0.61 / 0% | 6.0 / 0.97 / 10.9 / 1.10 | 1.7 / 0.36 / 8.8 / 0.79 |
| RFlo | 66 / 21 | 7.2 [4.8, 10.6] (19.7 [11.5, 31.7]) | 2.7 [-0.5, 6.8] | -12.6 [-24.8, -2.9] | 12.6 | -10.4 [-27.4, -1.5] | 0.71 / 0.29 | 11.1 | no | 0.80 | 0% | 0.62 / 0% | 5.5 / 0.72 / 9.2 / 0.76 | 1.7 / 0.34 / 8.2 / 0.90 |
| RFhi | 66 / 21 | 8.3 [5.6, 13.3] (19.7 [11.5, 31.7]) | 0.0 [-3.7, 7.2] | -11.4 [-23.4, -2.3] | 11.4 | -8.1 [-19.0, -1.0] | 0.71 / 0.29 | 14.3 | no | 0.68 | 10% | 0.74 / 5% | 9.8 / 1.87 / 13.7 / 2.32 | 1.8 / 0.43 / 10.2 / 1.28 |

### 11.4 Ladder, dose-response and robustness

Ladder (C0, R1, R2, RF, RT), dose-response along kappa (G = 0, K25, K50, C0 = 1), the refinement twins, the label under the alternative models of the FRAGILE test (replicate-pooled RF, RFlo, RFhi and, for claim B, RT) and the median APE along kappa that the NON-MONOTONE flag reads; then the replicate rows RFk1 and RFk2 and the rows RFlo and RFhi next to C0 and RF (rows copied from the condition table of the arm).

#### T0

*Copied from `results/par_posereal/summary.md`, section "T0: Ladder (C0, R1, R2, RF, RT)".*

| condition | APE median [CI] | Delta vs C0 [CI] | D | items improved |
|---|---|---|---|---|
| C0 | 13.6 [9.6, 19.2] | 0.0 [0.0, 0.0] | 0.0 | 0.00 |
| R1 | 11.6 [8.5, 15.3] | -2.1 [-7.8, 0.7] | 2.1 | 0.47 |
| R2 | 11.6 [8.5, 15.3] | -2.1 [-7.8, 0.7] | 2.1 | 0.47 |
| RF | 12.5 [9.6, 20.5] | -1.1 [-6.5, 3.3] | 1.1 | 0.42 |
| RT | 12.5 [9.6, 20.5] | -1.1 [-6.5, 3.3] | 1.1 | 0.42 |

*Copied from `results/par_posereal/summary.md`, section "T0: Dose-response, kappa 0 .. 1 (G, K25, K50, C0)".*

| condition | APE median [CI] | Delta vs C0 [CI] | D | items improved |
|---|---|---|---|---|
| G | 10.3 [8.8, 16.2] | -3.3 [-8.8, 0.1] | 3.3 | 0.67 |
| K25 | 10.7 [8.8, 15.9] | -3.0 [-8.7, 1.9] | 3.0 | 0.52 |
| K50 | 10.8 [7.2, 14.7] | -2.8 [-9.3, 1.3] | 2.8 | 0.44 |
| C0 | 13.6 [9.6, 19.2] | 0.0 [0.0, 0.0] | 0.0 | 0.00 |

*Copied from `results/par_posereal/summary.md`, section "T0: refinement twins (the same poses, refinement OFF against ON; Delta = a(off) - a(on), positive = the refinement lowers the error)".*

| twin | n | a(off) | a(on) | Delta [CI] |
|---|---|---|---|---|
| C0off vs C0 | 66 | 17.1 [13.6, 23.2] | 13.6 [9.6, 19.2] | 3.5 [-2.5, 9.3] |
| RFoff vs RF | 66 | 13.9 [11.6, 18.0] | 12.5 [9.6, 20.5] | 1.4 [-5.4, 5.1] |
| R1off vs R1 | 66 | 12.9 [9.3, 16.0] | 11.6 [8.5, 15.3] | 1.4 [-2.4, 5.7] |
| R2off vs R2 | 66 | 12.9 [9.3, 16.0] | 11.6 [8.5, 15.3] | 1.4 [-2.4, 5.7] |

Label under the alternative models (FRAGILE test): RFpool: LITTLE, RFlo: LITTLE, RFhi: INCONCLUSIVE

Median APE along kappa 0 .. 1 (G, K25, K50, C0): G 10.3, K25 10.7, K50 10.8, C0 13.6

*Copied from `results/par_posereal/summary.md`, section "T0: all conditions against C0 (matched items; Delta negative = lowers the error)"; rows C0, RF, RFk1, RFk2, RFlo, RFhi only (robustness: replicates and the rotation-scale variants next to C0 and RF).*

| condition | n items / scenes | APE median [CI] (C0 same items) | signed [CI] | Delta [CI] | D | median of the paired item differences [CI] | items improved / worse | mean APE | below 10 % (median and upper bound) | path != C0 | refinement not accepted | plane tilt med deg / gravity fallback | poses given: rigid t mm / r deg / raw t mm / r deg | used by the fusion |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C0 | 66 / 21 | 13.6 [9.6, 19.2] (13.6 [9.6, 19.2]) | 10.6 [5.4, 17.2] | 0.0 [0.0, 0.0] | 0.0 | 0.0 [0.0, 0.0] | 0.00 / 0.00 | 19.7 | no | 0.00 | 5% | 1.65 / 43% | 8.3 / 2.17 / 12.8 / 3.22 | 1.2 / 0.37 / 13.9 / 2.51 |
| RF | 66 / 21 | 12.5 [9.6, 20.5] (13.6 [9.6, 19.2]) | 11.4 [6.9, 20.5] | -1.1 [-6.5, 3.3] | 1.1 | 0.1 [-0.2, 0.5] | 0.42 / 0.58 | 17.8 | no | 0.29 | 0% | 0.87 / 5% | 5.7 / 1.66 / 9.3 / 1.18 | 1.2 / 0.36 / 8.7 / 1.01 |
| RFk1 | 66 / 21 | 12.2 [9.3, 16.3] (13.6 [9.6, 19.2]) | 10.5 [6.9, 15.1] | -1.4 [-7.6, 1.4] | 1.4 | -0.0 [-1.3, 0.6] | 0.52 / 0.48 | 17.0 | no | 0.29 | 0% | 0.78 / 5% | 5.2 / 1.39 / 10.2 / 1.53 | 1.2 / 0.36 / 9.1 / 1.20 |
| RFk2 | 66 / 21 | 11.9 [8.9, 15.5] (13.6 [9.6, 19.2]) | 11.5 [5.5, 15.5] | -1.7 [-7.9, 1.3] | 1.7 | 0.3 [-0.2, 1.3] | 0.44 / 0.56 | 17.8 | no | 0.35 | 0% | 0.98 / 19% | 5.3 / 1.38 / 10.1 / 1.61 | 1.2 / 0.36 / 9.2 / 1.21 |
| RFlo | 66 / 21 | 12.6 [9.7, 20.6] (13.6 [9.6, 19.2]) | 12.3 [7.0, 20.6] | -1.0 [-6.7, 3.4] | 1.0 | 0.0 [-0.4, 0.4] | 0.48 / 0.52 | 17.6 | no | 0.29 | 0% | 0.85 / 5% | 5.2 / 1.29 / 8.3 / 0.92 | 1.2 / 0.36 / 8.5 / 0.91 |
| RFhi | 66 / 21 | 10.8 [8.2, 20.8] (13.6 [9.6, 19.2]) | 8.9 [2.7, 13.8] | -2.8 [-8.6, 3.9] | 2.8 | 0.0 [-1.6, 0.6] | 0.48 / 0.52 | 18.1 | no | 0.33 | 5% | 0.98 / 10% | 8.3 / 2.17 / 10.8 / 1.81 | 1.2 / 0.37 / 9.8 / 1.59 |

#### T2

*Copied from `results/par_posereal/summary.md`, section "T2: Ladder (C0, R1, R2, RF, RT)".*

| condition | APE median [CI] | Delta vs C0 [CI] | D | items improved |
|---|---|---|---|---|
| C0 | 11.3 [6.8, 16.2] | 0.0 [0.0, 0.0] | 0.0 | 0.00 |
| R1 | 9.8 [6.5, 14.2] | -1.5 [-6.9, 3.7] | 1.5 | 0.42 |
| R2 | 9.0 [6.0, 11.6] | -2.3 [-7.8, 2.1] | 2.3 | 0.47 |
| RF | 8.7 [5.6, 11.1] | -2.7 [-7.9, 1.8] | 2.7 | 0.48 |
| RT | 8.4 [5.8, 10.9] | -3.0 [-8.3, 1.5] | 3.0 | 0.47 |

*Copied from `results/par_posereal/summary.md`, section "T2: Dose-response, kappa 0 .. 1 (G, K25, K50, C0)".*

| condition | APE median [CI] | Delta vs C0 [CI] | D | items improved |
|---|---|---|---|---|
| G | 7.7 [5.9, 10.1] | -3.7 [-7.9, 1.2] | 3.7 | 0.59 |
| K25 | 7.5 [5.1, 10.6] | -3.8 [-8.9, 1.6] | 3.8 | 0.53 |
| K50 | 9.5 [5.5, 14.8] | -1.8 [-7.2, 3.9] | 1.8 | 0.59 |
| C0 | 11.3 [6.8, 16.2] | 0.0 [0.0, 0.0] | 0.0 | 0.00 |

*Copied from `results/par_posereal/summary.md`, section "T2: refinement twins (the same poses, refinement OFF against ON; Delta = a(off) - a(on), positive = the refinement lowers the error)".*

| twin | n | a(off) | a(on) | Delta [CI] |
|---|---|---|---|---|
| C0off vs C0 | 66 | 17.4 [13.0, 22.7] | 11.3 [6.8, 16.2] | 6.0 [0.4, 12.6] |
| RFoff vs RF | 66 | 11.7 [9.5, 15.6] | 8.7 [5.6, 11.1] | 3.0 [-0.3, 8.7] |
| R1off vs R1 | 66 | 15.2 [10.5, 19.2] | 9.8 [6.5, 14.2] | 5.4 [-1.4, 10.3] |
| R2off vs R2 | 66 | 11.6 [8.3, 17.4] | 9.0 [6.0, 11.6] | 2.5 [-0.6, 8.5] |

Label under the alternative models (FRAGILE test): RFpool: INCONCLUSIVE, RFlo: INCONCLUSIVE, RFhi: INCONCLUSIVE

Median APE along kappa 0 .. 1 (G, K25, K50, C0): G 7.7, K25 7.5, K50 9.5, C0 11.3

*Copied from `results/par_posereal/summary.md`, section "T2: all conditions against C0 (matched items; Delta negative = lowers the error)"; rows C0, RF, RFk1, RFk2, RFlo, RFhi only (robustness: replicates and the rotation-scale variants next to C0 and RF).*

| condition | n items / scenes | APE median [CI] (C0 same items) | signed [CI] | Delta [CI] | D | median of the paired item differences [CI] | items improved / worse | mean APE | below 10 % (median and upper bound) | path != C0 | refinement not accepted | plane tilt med deg / gravity fallback | poses given: rigid t mm / r deg / raw t mm / r deg | used by the fusion |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C0 | 66 / 21 | 11.3 [6.8, 16.2] (11.3 [6.8, 16.2]) | 2.0 [-4.0, 8.6] | 0.0 [0.0, 0.0] | 0.0 | 0.0 [0.0, 0.0] | 0.00 / 0.00 | 14.5 | no | 0.00 | 5% | 2.02 / 52% | 10.5 / 2.52 / 16.6 / 3.89 | 1.5 / 0.36 / 15.7 / 2.58 |
| RF | 66 / 21 | 8.7 [5.6, 11.1] (11.3 [6.8, 16.2]) | 5.5 [1.8, 10.0] | -2.7 [-7.9, 1.8] | 2.7 | 0.0 [-1.5, 0.7] | 0.48 / 0.52 | 12.7 | no | 0.45 | 0% | 0.46 / 0% | 6.6 / 1.21 / 9.7 / 0.99 | 1.5 / 0.37 / 10.1 / 0.70 |
| RFk1 | 66 / 21 | 8.5 [5.7, 10.4] (11.3 [6.8, 16.2]) | 5.8 [1.8, 10.1] | -2.8 [-8.1, 2.0] | 2.8 | 0.1 [-1.6, 0.7] | 0.48 / 0.52 | 12.5 | no | 0.45 | 0% | 0.49 / 0% | 7.5 / 1.04 / 10.7 / 1.27 | 1.5 / 0.37 / 10.1 / 0.91 |
| RFk2 | 66 / 21 | 9.2 [5.7, 11.3] (11.3 [6.8, 16.2]) | 5.9 [1.8, 10.2] | -2.2 [-8.0, 2.2] | 2.2 | -0.1 [-1.0, 0.6] | 0.52 / 0.48 | 12.7 | no | 0.45 | 0% | 0.40 / 0% | 6.4 / 1.04 / 10.6 / 1.09 | 1.5 / 0.36 / 10.6 / 0.76 |
| RFlo | 66 / 21 | 7.6 [5.2, 11.0] (11.3 [6.8, 16.2]) | 4.5 [1.9, 9.7] | -3.7 [-8.2, 1.0] | 3.7 | -0.1 [-2.3, 0.7] | 0.52 / 0.48 | 12.6 | no | 0.45 | 0% | 0.44 / 0% | 5.7 / 0.75 / 9.0 / 0.70 | 1.5 / 0.37 / 9.8 / 0.61 |
| RFhi | 66 / 21 | 8.6 [5.9, 11.8] (11.3 [6.8, 16.2]) | 6.0 [1.5, 9.7] | -2.7 [-8.0, 2.2] | 2.7 | -0.0 [-1.2, 1.2] | 0.50 / 0.50 | 13.0 | no | 0.45 | 0% | 0.62 / 0% | 9.5 / 2.19 / 11.7 / 1.85 | 1.4 / 0.36 / 10.1 / 0.98 |

#### T6s

*Copied from `results/par_posereal/summary.md`, section "T6s: Ladder (C0, R1, R2, RF, RT)".*

| condition | APE median [CI] | Delta vs C0 [CI] | D | items improved |
|---|---|---|---|---|
| C0 | 19.2 [11.7, 31.6] | 0.0 [0.0, 0.0] | 0.0 | 0.00 |
| R1 | 10.0 [7.8, 16.0] | -8.3 [-20.2, -1.2] | 8.3 | 0.68 |
| R2 | 8.6 [6.8, 11.1] | -10.7 [-23.5, -2.4] | 10.7 | 0.77 |
| RF | 7.0 [4.7, 8.7] | -12.3 [-25.3, -3.9] | 12.3 | 0.75 |
| RT | 9.5 [7.0, 13.6] | -9.7 [-22.3, -2.0] | 9.7 | 0.68 |

*Copied from `results/par_posereal/summary.md`, section "T6s: Dose-response, kappa 0 .. 1 (G, K25, K50, C0)".*

| condition | APE median [CI] | Delta vs C0 [CI] | D | items improved |
|---|---|---|---|---|
| G | 7.2 [4.9, 9.4] | -12.1 [-25.3, -4.4] | 12.1 | 0.78 |
| K25 | 7.7 [5.3, 13.0] | -11.5 [-24.7, -3.6] | 11.5 | 0.74 |
| K50 | 9.6 [8.0, 14.7] | -9.6 [-21.3, -1.8] | 9.6 | 0.74 |
| C0 | 19.2 [11.7, 31.6] | 0.0 [0.0, 0.0] | 0.0 | 0.00 |

*Copied from `results/par_posereal/summary.md`, section "T6s: refinement twins (the same poses, refinement OFF against ON; Delta = a(off) - a(on), positive = the refinement lowers the error)".*

| twin | n | a(off) | a(on) | Delta [CI] |
|---|---|---|---|---|
| C0off vs C0 | 65 | 32.1 [21.6, 38.8] | 19.2 [11.7, 31.6] | 12.8 [1.7, 20.7] |
| RFoff vs RF | 66 | 14.9 [12.3, 19.6] | 7.2 [4.8, 8.7] | 7.7 [4.0, 13.8] |
| R1off vs R1 | 62 | 21.8 [17.7, 36.9] | 10.0 [7.8, 16.0] | 11.8 [5.0, 27.1] |
| R2off vs R2 | 66 | 17.0 [12.4, 21.3] | 8.8 [6.8, 11.8] | 8.2 [2.9, 13.4] |

Label under the alternative models (FRAGILE test): RFpool: MOST, RFlo: MOST, RFhi: MOST, RT: MOST

Median APE along kappa 0 .. 1 (G, K25, K50, C0): G 7.2, K25 7.7, K50 9.6, C0 19.2

*Copied from `results/par_posereal/summary.md`, section "T6s: all conditions against C0 (matched items; Delta negative = lowers the error)"; rows C0, RF, RFk1, RFk2, RFlo, RFhi only (robustness: replicates and the rotation-scale variants next to C0 and RF).*

| condition | n items / scenes | APE median [CI] (C0 same items) | signed [CI] | Delta [CI] | D | median of the paired item differences [CI] | items improved / worse | mean APE | below 10 % (median and upper bound) | path != C0 | refinement not accepted | plane tilt med deg / gravity fallback | poses given: rigid t mm / r deg / raw t mm / r deg | used by the fusion |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C0 | 65 / 21 | 19.2 [11.7, 31.6] (19.2 [11.7, 31.6]) | -11.7 [-30.0, -5.5] | 0.0 [0.0, 0.0] | 0.0 | 0.0 [0.0, 0.0] | 0.00 / 0.00 | 26.5 | no | 0.00 | 43% | 3.35 / 86% | 14.6 / 2.95 / 24.2 / 5.25 | 3.0 / 0.70 / 25.7 / 4.68 |
| RF | 65 / 21 | 7.0 [4.7, 8.7] (19.2 [11.7, 31.6]) | 2.2 [-0.8, 5.5] | -12.3 [-25.3, -3.9] | 12.3 | -10.3 [-22.0, -4.5] | 0.75 / 0.25 | 10.1 | yes | 0.77 | 0% | 0.64 / 0% | 6.6 / 1.22 / 10.9 / 1.32 | 2.0 / 0.39 / 8.6 / 1.02 |
| RFk1 | 65 / 21 | 8.0 [4.7, 9.9] (19.2 [11.7, 31.6]) | 2.6 [-1.2, 8.2] | -11.2 [-25.5, -2.8] | 11.2 | -11.4 [-20.4, -4.0] | 0.74 / 0.26 | 10.4 | yes | 0.77 | 0% | 0.55 / 0% | 7.6 / 1.27 / 9.9 / 1.35 | 1.9 / 0.38 / 8.0 / 1.04 |
| RFk2 | 65 / 21 | 8.7 [5.4, 10.3] (19.2 [11.7, 31.6]) | 3.5 [-0.6, 9.6] | -10.5 [-24.4, -2.5] | 10.5 | -10.2 [-22.1, -2.5] | 0.72 / 0.28 | 10.9 | no | 0.77 | 0% | 0.60 / 0% | 5.8 / 0.97 / 10.9 / 1.10 | 1.9 / 0.39 / 8.8 / 0.74 |
| RFlo | 65 / 21 | 6.8 [4.5, 10.0] (19.2 [11.7, 31.6]) | 2.2 [-1.1, 5.5] | -12.4 [-25.7, -3.5] | 12.4 | -11.7 [-22.0, -4.6] | 0.75 / 0.25 | 10.1 | no | 0.77 | 0% | 0.60 / 0% | 5.7 / 0.71 / 9.2 / 0.74 | 2.0 / 0.38 / 8.1 / 0.89 |
| RFhi | 65 / 21 | 8.0 [5.8, 12.8] (19.2 [11.7, 31.6]) | 3.3 [-0.2, 8.3] | -11.2 [-24.4, -3.3] | 11.2 | -10.0 [-19.4, -1.8] | 0.72 / 0.28 | 11.9 | no | 0.72 | 5% | 0.75 / 0% | 9.3 / 1.86 / 13.2 / 2.27 | 2.3 / 0.44 / 10.0 / 1.32 |

#### T6

*Copied from `results/par_posereal/summary.md`, section "T6: Ladder (C0, R1, R2, RF, RT)".*

| condition | APE median [CI] | Delta vs C0 [CI] | D | items improved |
|---|---|---|---|---|
| C0 | 19.7 [11.5, 31.7] | 0.0 [0.0, 0.0] | 0.0 | 0.00 |
| R1 | 10.1 [6.7, 16.9] | -8.9 [-17.5, 0.7] | 8.9 | 0.66 |
| R2 | 7.9 [5.7, 12.0] | -11.8 [-23.8, -2.5] | 11.8 | 0.70 |
| RF | 7.5 [4.8, 9.8] | -12.2 [-24.6, -2.6] | 12.2 | 0.70 |
| RT | 8.8 [7.2, 15.7] | -11.0 [-20.9, -1.9] | 11.0 | 0.64 |

*Copied from `results/par_posereal/summary.md`, section "T6: Dose-response, kappa 0 .. 1 (G, K25, K50, C0)".*

| condition | APE median [CI] | Delta vs C0 [CI] | D | items improved |
|---|---|---|---|---|
| G | 7.3 [5.4, 9.8] | -12.4 [-24.4, -3.7] | 12.4 | 0.73 |
| K25 | 8.4 [6.0, 12.0] | -11.4 [-23.6, -2.3] | 11.4 | 0.68 |
| K50 | 11.0 [7.4, 16.4] | -8.7 [-19.6, 0.3] | 8.7 | 0.68 |
| C0 | 19.7 [11.5, 31.7] | 0.0 [0.0, 0.0] | 0.0 | 0.00 |

*Copied from `results/par_posereal/summary.md`, section "T6: refinement twins (the same poses, refinement OFF against ON; Delta = a(off) - a(on), positive = the refinement lowers the error)".*

| twin | n | a(off) | a(on) | Delta [CI] |
|---|---|---|---|---|
| C0off vs C0 | 66 | 31.1 [27.3, 43.8] | 19.7 [11.5, 31.7] | 11.4 [2.8, 22.4] |
| RFoff vs RF | 66 | 15.8 [11.8, 20.9] | 7.5 [4.8, 9.8] | 8.3 [4.0, 13.8] |
| R1off vs R1 | 62 | 26.9 [19.4, 34.4] | 10.1 [6.7, 16.9] | 16.8 [5.6, 26.0] |
| R2off vs R2 | 66 | 17.7 [10.7, 22.6] | 7.9 [5.7, 12.0] | 9.7 [2.4, 15.2] |

Label under the alternative models (FRAGILE test): RFpool: MOST, RFlo: MOST, RFhi: MOST, RT: MOST

Median APE along kappa 0 .. 1 (G, K25, K50, C0): G 7.3, K25 8.4, K50 11.0, C0 19.7

*Copied from `results/par_posereal/summary.md`, section "T6: all conditions against C0 (matched items; Delta negative = lowers the error)"; rows C0, RF, RFk1, RFk2, RFlo, RFhi only (robustness: replicates and the rotation-scale variants next to C0 and RF).*

| condition | n items / scenes | APE median [CI] (C0 same items) | signed [CI] | Delta [CI] | D | median of the paired item differences [CI] | items improved / worse | mean APE | below 10 % (median and upper bound) | path != C0 | refinement not accepted | plane tilt med deg / gravity fallback | poses given: rigid t mm / r deg / raw t mm / r deg | used by the fusion |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C0 | 66 / 21 | 19.7 [11.5, 31.7] (19.7 [11.5, 31.7]) | -13.1 [-29.9, -4.7] | 0.0 [0.0, 0.0] | 0.0 | 0.0 [0.0, 0.0] | 0.00 / 0.00 | 28.7 | no | 0.00 | 52% | 3.36 / 81% | 15.0 / 2.91 / 24.5 / 5.28 | 10.2 / 2.45 / 23.9 / 4.81 |
| RF | 66 / 21 | 7.5 [4.8, 9.8] (19.7 [11.5, 31.7]) | 2.8 [-0.4, 8.7] | -12.2 [-24.6, -2.6] | 12.2 | -10.0 [-27.3, -0.9] | 0.70 / 0.30 | 11.2 | yes | 0.80 | 0% | 0.60 / 0% | 6.6 / 1.21 / 11.2 / 1.33 | 1.7 / 0.36 / 8.7 / 0.91 |
| RFk1 | 66 / 21 | 7.8 [5.0, 11.7] (19.7 [11.5, 31.7]) | 2.7 [-0.4, 10.2] | -11.9 [-24.1, -2.0] | 11.9 | -10.8 [-26.1, -0.7] | 0.68 / 0.32 | 11.4 | no | 0.80 | 0% | 0.58 / 0% | 7.8 / 1.25 / 9.5 / 1.35 | 1.7 / 0.37 / 8.3 / 1.06 |
| RFk2 | 66 / 21 | 8.5 [5.8, 12.1] (19.7 [11.5, 31.7]) | 3.1 [-0.6, 10.2] | -11.2 [-23.7, -2.0] | 11.2 | -8.8 [-27.4, 0.5] | 0.64 / 0.36 | 11.4 | no | 0.80 | 0% | 0.61 / 0% | 6.0 / 0.97 / 10.9 / 1.10 | 1.7 / 0.36 / 8.8 / 0.79 |
| RFlo | 66 / 21 | 7.2 [4.8, 10.6] (19.7 [11.5, 31.7]) | 2.7 [-0.5, 6.8] | -12.6 [-24.8, -2.9] | 12.6 | -10.4 [-27.4, -1.5] | 0.71 / 0.29 | 11.1 | no | 0.80 | 0% | 0.62 / 0% | 5.5 / 0.72 / 9.2 / 0.76 | 1.7 / 0.34 / 8.2 / 0.90 |
| RFhi | 66 / 21 | 8.3 [5.6, 13.3] (19.7 [11.5, 31.7]) | 0.0 [-3.7, 7.2] | -11.4 [-23.4, -2.3] | 11.4 | -8.1 [-19.0, -1.0] | 0.71 / 0.29 | 14.3 | no | 0.68 | 10% | 0.74 / 5% | 9.8 / 1.87 / 13.7 / 2.32 | 1.8 / 0.43 / 10.2 / 1.28 |

Descriptive, no label: whether any condition has a median APE below 10.0 with its upper bound below 10.0.

*Copied from `results/par_posereal/summary.md`, section "Is any condition below the 10 % target? (descriptive, no label)".*

Median APE below 10.0 with its upper bound below 10.0: T6s G, T6s RF, T6s RFk1, T6 G, T6 RF.

An independent re-reading of the labels, the FRAGILE and NON-MONOTONE flags, the intervals and the T6 - T2 contrasts from `items.csv` alone (a separate script written from the text of section 5, `results/par_posereal/scripts/indep_reading_2c.py`; output `results/par_posereal/independent_reading.txt`; ABSORBED and REFUSAL-DOMINATED need the sidecars and are not re-read) reproduces `summary.json` at the pre-declared seed 0 and shows how the readings move with the bootstrap seed. It is a check added here; it issues nothing and changes no label.

*Copied from `results/par_posereal/independent_reading.txt` (the last lines, from the line starting "seed-0 comparison with summary.json").*

    seed-0 comparison with summary.json: 44 (arm, condition) pairs against C0 and 4 T6 - T2 contrasts, worst absolute difference 0
    summary over the 8 bootstrap seeds (0,1,2,3,4,5,6,7); the pre-declared seed is 0, the others only show the sensitivity of a reading to the bootstrap noise:
      T0: label LITTLE in 8 of 8 seeds; resolvable False in 8 of 8; FRAGILE members RFhi in 8 of 8, RFlo in 1 of 8; NON-MONOTONE in 0 of 8
      T2: label INCONCLUSIVE in 8 of 8 seeds; resolvable False in 8 of 8; FRAGILE members none; NON-MONOTONE in 0 of 8
      T6s: label MOST in 8 of 8 seeds; resolvable True in 8 of 8; FRAGILE members none; NON-MONOTONE in 0 of 8
      T6: label MOST in 8 of 8 seeds; resolvable True in 8 of 8; FRAGILE members none; NON-MONOTONE in 0 of 8

### 11.5 T6 against T2 under C0, G, RF and RT

L = a(T6, c) - a(T2, c), paired on the items both arms share, scene-clustered interval; the status compares L with L_C0 (section 5: GONE if L <= 0.25 L_C0 and its interval contains 0, PERSISTS if L >= 0.75 L_C0, PARTLY otherwise).

*Copied from `results/par_posereal/summary.md`, section "T6 against T2: the rung-B loss under each pose model (paired, scene-clustered; L = a(T6, c) - a(T2, c))".*

| condition | n | a(T6) | a(T2) | L [CI] | status vs L_C0 |
|---|---|---|---|---|---|
| C0 | 66 | 19.7 [11.5, 31.7] | 11.3 [6.8, 16.2] | **8.4 [0.7, 19.4]** | reference |
| G | 66 | 7.3 [5.4, 9.8] | 7.7 [5.9, 10.1] | **-0.3 [-2.2, 1.2]** | GONE |
| RF | 66 | 7.5 [4.8, 9.8] | 8.7 [5.6, 11.1] | **-1.1 [-3.1, 1.4]** | GONE |
| RT | 66 | 8.8 [7.2, 15.7] | 8.4 [5.8, 10.9] | **0.4 [-1.5, 7.3]** | GONE |

### 11.6 Gate supplement of A2 (dual-estimator job, forced-carve twins, sigma by frame subset)

Descriptive; no label and no flag depends on it (A2). Dual-estimator job (A2 item 3, `results/par_posereal/dual.md`): gate G5, then the three estimator policies on the simulator's own poses at rung B.

*Copied from `results/par_posereal/dual.md`, section "Gate G5 (graded like G2: A1.7, A3.1)".*

| arm | status | items | scenes | max abs diff mL | max rel diff | scenes missing | names differing | job V_gt against published, max abs mL (not graded) | note |
|---|---|---|---|---|---|---|---|---|---|
| T0 | **PASS** | 66 | 21 | 4.95e-12 | 3.76e-14 | 0 | 0 | 0.00e+00 | - |
| T2 | **PASS** | 66 | 21 | 0.00e+00 | 0.00e+00 | 0 | 0 | 0.00e+00 | - |
| T6s | **PASS** | 65 | 21 | 0.00e+00 | 0.00e+00 | 0 | 0 | 0.00e+00 | job items the published rows do not list, listed and left out of every table (A4 item 1): s902016 #3 (stock -0.118 mL, plane path) |
| T6 | **PASS** | 66 | 21 | 0.00e+00 | 0.00e+00 | 0 | 0 | 0.00e+00 | - |

*Copied from `results/par_posereal/dual.md`, section "1. Median strict APE % / median signed bias % at rung B under the three estimator policies (scene-clustered 95 % intervals)".*

| arm | items / scenes | shipped gate: carve / plane items (scenes) | shipped gate | always carve | always plane |
|---|---|---|---|---|---|
| T0 | 66 / 21 | 47 / 19 (15 / 6) | 13.6 [9.6, 19.2] / 10.6 [5.4, 17.2] | 18.8 [13.0, 24.7] / 18.7 [12.6, 24.7] | 9.4 [7.1, 14.0] / -4.7 [-7.9, -0.6] |
| T2 | 66 / 21 | 36 / 30 (12 / 9) | 11.3 [6.8, 16.2] / 2.0 [-4.0, 8.6] | 19.0 [11.3, 27.3] / 18.8 [8.7, 27.3] | 11.1 [8.1, 14.2] / -8.1 [-11.8, -4.0] |
| T6s | 65 / 21 | 15 / 50 (6 / 15) | 19.2 [11.7, 31.6] / -11.7 [-30.0, -5.5] | 27.1 [19.4, 40.3] / 4.0 [-34.9, 17.5] | 18.7 [14.4, 31.1] / -18.3 [-30.0, -11.9] |
| T6 | 66 / 21 | 13 / 53 (5 / 16) | 19.7 [11.5, 31.7] / -13.1 [-29.9, -4.7] | 31.7 [19.7, 51.1] / 10.0 [-41.0, 19.5] | 20.2 [12.8, 32.3] / -19.0 [-31.7, -9.6] |

*Copied from `results/par_posereal/dual.md`, section "2. Paired differences against the shipped gate on the same items (points; negative = better than the shipped gate)".*

| arm | policy | n | Delta APE [CI] | Delta signed [CI] | median of the paired item differences [CI] | items better / worse |
|---|---|---|---|---|---|---|
| T0 | always carve - shipped | 66 | **5.2 [0.0, 12.1]** | 8.2 [1.3, 16.2] | 0.0 [0.0, 0.0] | 0.08 / 0.21 |
| T0 | always plane - shipped | 66 | **-4.3 [-10.5, -0.0]** | -15.3 [-21.2, -10.4] | 0.0 [-10.2, 0.0] | 0.48 / 0.23 |
| T2 | always carve - shipped | 66 | **7.7 [0.0, 17.6]** | 16.7 [6.3, 26.9] | 0.0 [0.0, 0.3] | 0.12 / 0.33 |
| T2 | always plane - shipped | 66 | **-0.3 [-5.3, 4.6]** | -10.1 [-16.0, -4.3] | 0.0 [0.0, 0.0] | 0.26 / 0.29 |
| T6s | always carve - shipped | 65 | **7.9 [0.1, 18.4]** | 15.7 [-9.1, 28.8] | 2.6 [0.0, 15.6] | 0.22 / 0.55 |
| T6s | always plane - shipped | 65 | **-0.6 [-4.1, 6.6]** | -6.5 [-11.5, 0.0] | 0.0 [0.0, 0.0] | 0.11 / 0.12 |
| T6 | always carve - shipped | 66 | **11.9 [1.2, 25.9]** | 23.1 [-10.4, 31.8] | 7.6 [0.0, 16.3] | 0.20 / 0.61 |
| T6 | always plane - shipped | 66 | **0.4 [-4.4, 6.4]** | -5.9 [-12.3, 0.0] | 0.0 [0.0, 0.0] | 0.09 / 0.11 |

*Copied from `results/par_posereal/dual.md`, section "3. Contrasts between arms under each policy (paired on the items both arms share; points; Delta APE [CI] / Delta signed [CI])".*

| contrast | n items | shipped gate | always carve | always plane |
|---|---|---|---|---|
| T2 - T0 | 66/66/66 | **-2.3 [-9.9, 2.5]** / -8.5 [-16.4, -2.2] | **0.2 [-7.4, 8.5]** / 0.0 [-9.7, 8.5] | **1.7 [-2.2, 4.6]** / -3.4 [-6.2, -0.7] |
| T6 - T2 | 66/66/66 | **8.4 [0.7, 19.4]** / -15.1 [-34.7, -3.2] | **12.6 [-0.0, 31.7]** / -8.8 [-59.2, 2.9] | **9.1 [2.3, 20.7]** / -10.9 [-24.4, -2.7] |

Forced-carve twins of the pose conditions (A2 item 4, `results/par_posereal/twins.md`): gate G4, the twin against the untwinned run, the items whose untwinned path is plane, and the contrasts between arms within each condition.

*Copied from `results/par_posereal/twins.md`, section "Gate G4 (graded like G2: A1.7, A3.1)".*

| arm | condition | status | (a) totals: status, items, max abs diff mL | (b) twin items not carve | (c) sigma: status, max abs diff mm | carve / plane scenes (untwinned) | scenes missing |
|---|---|---|---|---|---|---|---|
| T0 | C0 -> C0c | **PASS** | PASS, 47, 0.00e+00 | 0 | PASS, 0.00e+00 | 15 / 6 | 0 |
| T0 | G -> Gc | **PASS** | PASS, 66, 0.00e+00 | 0 | PASS, 0.00e+00 | 21 / 0 | 0 |
| T0 | RF -> RFc | **PASS** | PASS, 66, 0.00e+00 | 0 | PASS, 0.00e+00 | 21 / 0 | 0 |
| T2 | C0 -> C0c | **PASS** | PASS, 36, 0.00e+00 | 0 | PASS, 0.00e+00 | 12 / 9 | 0 |
| T2 | G -> Gc | **PASS** | PASS, 66, 0.00e+00 | 0 | PASS, 0.00e+00 | 21 / 0 | 0 |
| T2 | RF -> RFc | **PASS** | PASS, 66, 0.00e+00 | 0 | PASS, 0.00e+00 | 21 / 0 | 0 |
| T6s | C0 -> C0c | **PASS** | PASS, 15, 0.00e+00 | 0 | PASS, 0.00e+00 | 6 / 15 | 0 |
| T6s | G -> Gc | **PASS** | PASS, 66, 0.00e+00 | 0 | PASS, 0.00e+00 | 21 / 0 | 0 |
| T6s | RF -> RFc | **PASS** | PASS, 66, 0.00e+00 | 0 | PASS, 0.00e+00 | 21 / 0 | 0 |
| T6 | C0 -> C0c | **PASS** | PASS, 13, 0.00e+00 | 0 | PASS, 0.00e+00 | 5 / 16 | 0 |
| T6 | G -> Gc | **PASS** | PASS, 66, 0.00e+00 | 0 | PASS, 0.00e+00 | 21 / 0 | 0 |
| T6 | RF -> RFc | **PASS** | PASS, 66, 0.00e+00 | 0 | PASS, 0.00e+00 | 21 / 0 | 0 |

*Copied from `results/par_posereal/twins.md`, section "1. Twin against untwinned: median strict APE % / signed bias % (twin; untwinned on the same items), paired difference twin - untwinned".*

| arm | condition | items / scenes (matched) | items twin / untwinned | twin: APE [CI] / signed [CI] | untwinned: APE [CI] / signed [CI] | Delta APE [CI] | Delta signed [CI] | items improved / worse | share of items on the plane path (untwinned) |
|---|---|---|---|---|---|---|---|---|---|
| T0 | C0c vs C0 | 66 / 21 | 66 / 66 | 18.8 [13.0, 24.7] / 18.7 [12.6, 24.7] | 13.6 [9.6, 19.2] / 10.6 [5.4, 17.2] | **5.2 [0.0, 12.1]** | 8.2 [1.3, 16.2] | 0.08 / 0.21 | 0.29 (19 items, 6 scenes) |
| T0 | Gc vs G | 66 / 21 | 66 / 66 | 10.3 [8.8, 16.2] / 9.3 [3.6, 13.8] | 10.3 [8.8, 16.2] / 9.3 [3.6, 13.8] | **0.0 [0.0, 0.0]** | 0.0 [0.0, 0.0] | 0.00 / 0.00 | 0.00 (0 items, 0 scenes) |
| T0 | RFc vs RF | 66 / 21 | 66 / 66 | 12.5 [9.6, 20.5] / 11.4 [6.9, 20.5] | 12.5 [9.6, 20.5] / 11.4 [6.9, 20.5] | **0.0 [0.0, 0.0]** | 0.0 [0.0, 0.0] | 0.00 / 0.00 | 0.00 (0 items, 0 scenes) |
| T2 | C0c vs C0 | 66 / 21 | 66 / 66 | 19.0 [11.3, 27.3] / 18.8 [8.7, 27.3] | 11.3 [6.8, 16.2] / 2.0 [-4.0, 8.6] | **7.7 [0.0, 17.6]** | 16.7 [6.3, 26.9] | 0.12 / 0.33 | 0.45 (30 items, 9 scenes) |
| T2 | Gc vs G | 66 / 21 | 66 / 66 | 7.7 [5.9, 10.1] / 3.5 [-1.2, 7.6] | 7.7 [5.9, 10.1] / 3.5 [-1.2, 7.6] | **0.0 [0.0, 0.0]** | 0.0 [0.0, 0.0] | 0.00 / 0.00 | 0.00 (0 items, 0 scenes) |
| T2 | RFc vs RF | 66 / 21 | 66 / 66 | 8.7 [5.6, 11.1] / 5.5 [1.8, 10.0] | 8.7 [5.6, 11.1] / 5.5 [1.8, 10.0] | **0.0 [0.0, 0.0]** | 0.0 [0.0, 0.0] | 0.00 / 0.00 | 0.00 (0 items, 0 scenes) |
| T6s | C0c vs C0 | 62 / 21 | 62 / 65 | 25.9 [19.3, 39.7] / 11.3 [-26.4, 17.5] | 18.3 [11.7, 30.3] / -11.3 [-25.6, -5.4] | **7.6 [0.1, 18.3]** | 22.6 [-4.9, 28.7] | 0.23 / 0.53 | 0.76 (47 items, 15 scenes) |
| T6s | Gc vs G | 66 / 21 | 66 / 66 | 7.2 [5.0, 10.2] / 1.0 [-2.8, 4.9] | 7.2 [5.0, 10.2] / 1.0 [-2.8, 4.9] | **0.0 [0.0, 0.0]** | 0.0 [0.0, 0.0] | 0.00 / 0.00 | 0.00 (0 items, 0 scenes) |
| T6s | RFc vs RF | 66 / 21 | 66 / 66 | 7.2 [4.8, 8.7] / 2.3 [-0.7, 5.9] | 7.2 [4.8, 8.7] / 2.3 [-0.7, 5.9] | **0.0 [0.0, 0.0]** | 0.0 [0.0, 0.0] | 0.00 / 0.00 | 0.00 (0 items, 0 scenes) |
| T6 | C0c vs C0 | 62 / 21 | 62 / 66 | 29.0 [19.5, 46.7] / 10.5 [-24.8, 19.8] | 19.0 [11.0, 28.0] / -11.9 [-26.3, -1.9] | **10.0 [1.1, 23.2]** | 22.3 [1.4, 31.8] | 0.21 / 0.58 | 0.79 (49 items, 16 scenes) |
| T6 | Gc vs G | 66 / 21 | 66 / 66 | 7.3 [5.4, 9.8] / 1.5 [-3.0, 5.2] | 7.3 [5.4, 9.8] / 1.5 [-3.0, 5.2] | **0.0 [0.0, 0.0]** | 0.0 [0.0, 0.0] | 0.00 / 0.00 | 0.00 (0 items, 0 scenes) |
| T6 | RFc vs RF | 66 / 21 | 66 / 66 | 7.5 [4.8, 9.8] / 2.8 [-0.4, 8.7] | 7.5 [4.8, 9.8] / 2.8 [-0.4, 8.7] | **0.0 [0.0, 0.0]** | 0.0 [0.0, 0.0] | 0.00 / 0.00 | 0.00 (0 items, 0 scenes) |

Items only one of the two runs has (counted, never paired, not in the tables): T6s C0c vs C0: only in the twin none, only in the untwinned run [['s901004', 1], ['s902016', 2], ['s902016', 4]]; T6 C0c vs C0: only in the twin none, only in the untwinned run [['s902016', 1], ['s902016', 2], ['s902016', 3], ['s902016', 4]].

*Copied from `results/par_posereal/twins.md`, section "2. On the items whose untwinned path is plane (the only items a twin changes): per-item change of volume and of APE (median [scene-clustered CI]; twin - untwinned)".*

| arm | condition | items / scenes | change of volume mL | change of volume % of V_gt | change of APE (points) | items with a higher APE |
|---|---|---|---|---|---|---|
| T0 | C0c vs C0 | 19 / 6 | 11.06 [9.68, 12.27] | 28.4 [24.5, 32.1] | 14.6 [5.4, 22.5] | 0.74 |
| T2 | C0c vs C0 | 30 / 9 | 12.78 [10.47, 15.34] | 35.2 [25.5, 37.9] | 20.6 [0.3, 29.1] | 0.73 |
| T6s | C0c vs C0 | 47 / 15 | 7.51 [0.75, 13.36] | 19.1 [2.4, 31.2] | 10.3 [2.9, 21.6] | 0.70 |
| T6 | C0c vs C0 | 49 / 16 | 10.54 [-0.62, 14.31] | 21.4 [-1.9, 33.2] | 12.6 [6.6, 25.6] | 0.73 |

*Copied from `results/par_posereal/twins.md`, section "3. Contrasts between arms within each condition, untwinned next to forced carve (paired on the items both arms share; a twin on the items of its untwinned run; Delta median APE [CI], points)".*

| condition | T2 - T0 | T6 - T2 | T6s - T6 |
|---|---|---|---|
| C0 | **-2.3 [-9.9, 2.5]** (n 66) | **8.4 [0.7, 19.4]** (n 66) | **-0.3 [-6.3, 7.0]** (n 65) |
| G | **-2.6 [-6.2, -0.6]** (n 66) | **-0.3 [-2.2, 1.2]** (n 66) | **-0.1 [-1.8, 1.4]** (n 66) |
| RF | **-3.8 [-9.9, -0.7]** (n 66) | **-1.1 [-3.1, 1.4]** (n 66) | **-0.3 [-2.0, 1.3]** (n 66) |
| C0c | **0.2 [-7.4, 8.5]** (n 66) | **10.6 [-0.8, 27.7]** (n 62) | **-3.2 [-15.0, 8.2]** (n 61) |
| Gc | **-2.6 [-6.2, -0.6]** (n 66) | **-0.3 [-2.2, 1.2]** (n 66) | **-0.1 [-1.8, 1.4]** (n 66) |
| RFc | **-3.8 [-9.9, -0.7]** (n 66) | **-1.1 [-3.1, 1.4]** (n 66) | **-0.3 [-2.0, 1.3]** (n 66) |

The gate's noise estimate by frame subset (A2 item 5, `results/par_posereal/sigma.md`):

*Copied from `results/par_posereal/sigma.md`, section "1. Sigma by frame subset, forced-carve runs with the hook (mm)".*

| arm | condition | scenes | sigma(all) | sigma(steep) | sigma(low) | scenes above 12 mm: all frames | steep frames only | paired sigma(all) - sigma(steep) | sigma(elev >= 35) | sigma(elev < 35) | check vs run.carve.sigma_mm: max abs diff mm (0.05) | gravity fallback scenes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T0 | C0c | 21 | 7.35 [5.51, 11.76] | 7.35 [5.51, 11.76] | n/a | 6 of 21 | 6 of 21 | 0.00 [0.00, 0.00] (steep lower in 0 of 21) | 7.35 [5.51, 11.76] | 12.44 [10.40, 15.90] | 0.0074 OK | 9 |
| T0 | Gc | 21 | 3.97 [3.55, 5.59] | 3.97 [3.55, 5.59] | n/a | 0 of 21 | 0 of 21 | 0.00 [0.00, 0.00] (steep lower in 0 of 21) | 3.97 [3.55, 5.59] | 2.61 [1.69, 3.90] | 0.0040 OK | 0 |
| T0 | RFc | 21 | 4.25 [3.39, 5.72] | 4.25 [3.39, 5.72] | n/a | 0 of 21 | 0 of 21 | 0.00 [0.00, 0.00] (steep lower in 0 of 21) | 4.25 [3.39, 5.72] | 3.01 [1.89, 5.20] | 0.0147 OK | 1 |
| T2 | C0c | 21 | 10.08 [4.97, 13.51] | 10.05 [6.40, 13.28] | 11.18 [3.90, 12.86] | 9 of 21 | 9 of 21 | -0.00 [-0.11, 0.18] (steep lower in 10 of 21) | 10.05 [6.40, 13.28] | 10.32 [3.90, 12.86] | 0.0061 OK | 11 |
| T2 | Gc | 21 | 3.74 [3.50, 4.39] | 3.98 [3.51, 5.48] | 3.29 [2.68, 3.47] | 0 of 21 | 0 of 21 | -0.24 [-0.68, -0.05] (steep lower in 3 of 21) | 3.98 [3.51, 5.48] | 3.29 [2.68, 3.47] | 0.0037 OK | 0 |
| T2 | RFc | 21 | 3.83 [3.45, 4.77] | 4.16 [3.41, 5.53] | 3.46 [3.06, 3.69] | 0 of 21 | 0 of 21 | -0.17 [-0.55, -0.01] (steep lower in 4 of 21) | 4.16 [3.41, 5.53] | 3.46 [3.05, 3.69] | 0.0044 OK | 0 |
| T6s | C0c | 21 | 13.52 [12.38, 14.48] | 13.57 [12.64, 14.54] | 13.90 [13.64, 14.90] | 15 of 21 | 15 of 21 | 0.18 [-0.19, 0.27] (steep lower in 13 of 21) | 13.57 [12.64, 14.54] | 13.90 [13.64, 14.90] | 0.0039 OK | 18 |
| T6s | Gc | 21 | 3.80 [3.42, 4.04] | 4.18 [3.40, 5.33] | 3.32 [3.23, 3.49] | 0 of 21 | 0 of 21 | -0.42 [-1.01, -0.06] (steep lower in 4 of 21) | 4.18 [3.40, 5.33] | 3.32 [3.23, 3.49] | 0.0027 OK | 0 |
| T6s | RFc | 21 | 4.22 [3.77, 4.88] | 4.57 [3.69, 5.82] | 3.86 [3.56, 3.91] | 0 of 21 | 0 of 21 | -0.35 [-0.84, -0.07] (steep lower in 4 of 21) | 4.57 [3.69, 5.82] | 3.86 [3.56, 3.91] | 0.0044 OK | 0 |
| T6 | C0c | 21 | 13.14 [12.16, 14.26] | 13.65 [11.84, 14.35] | 13.51 [11.48, 14.21] | 16 of 21 | 14 of 21 | 0.04 [-0.29, 0.30] (steep lower in 11 of 21) | 13.65 [11.84, 14.35] | 13.51 [11.48, 14.21] | 0.0055 OK | 17 |
| T6 | Gc | 21 | 3.79 [3.40, 4.06] | 4.20 [3.37, 5.54] | 3.39 [3.24, 3.51] | 0 of 21 | 0 of 21 | -0.43 [-0.95, -0.09] (steep lower in 4 of 21) | 4.20 [3.37, 5.54] | 3.39 [3.24, 3.51] | 0.0017 OK | 0 |
| T6 | RFc | 21 | 4.14 [3.75, 4.90] | 4.51 [3.67, 5.71] | 3.89 [3.68, 4.18] | 0 of 21 | 0 of 21 | -0.17 [-0.84, -0.06] (steep lower in 5 of 21) | 4.51 [3.67, 5.71] | 3.89 [3.68, 4.18] | 0.0021 OK | 0 |

*Copied from `results/par_posereal/sigma.md`, section "2. The gate's own sigma (`run.carve.sigma_mm`, all frames) per arm and condition, next to the real scans".*

Real scans (two iPad scans of one meal, 292 and 207 views, the gate on): 20261017_212836 2.25 mm, 20261017_213105 4.39 mm (source: results/frozen/real_runs/runs/BASE/real/*.json (support.carve.sigma_mm)).  Sigma under RF is a check of the matched model, not a tuning target.

*Copied from `results/par_posereal/sigma.md`, section "2. The gate's own sigma (`run.carve.sigma_mm`, all frames) per arm and condition, next to the real scans".*

| arm | condition | scenes | sigma median [CI] mm | scenes above 12 mm | gate on (carve) |
|---|---|---|---|---|---|
| T0 | C0 | 21 | 7.35 [5.51, 11.76] | 6 of 21 | 15 |
| T0 | G | 21 | 3.97 [3.55, 5.59] | 0 of 21 | 21 |
| T0 | RF | 21 | 4.25 [3.39, 5.72] | 0 of 21 | 21 |
| T0 | C0c | 21 | 7.35 [5.51, 11.76] | 6 of 21 | 21 |
| T0 | Gc | 21 | 3.97 [3.55, 5.59] | 0 of 21 | 21 |
| T0 | RFc | 21 | 4.25 [3.39, 5.72] | 0 of 21 | 21 |
| T2 | C0 | 21 | 10.08 [4.97, 13.52] | 9 of 21 | 12 |
| T2 | G | 21 | 3.73 [3.50, 4.38] | 0 of 21 | 21 |
| T2 | RF | 21 | 3.83 [3.45, 4.77] | 0 of 21 | 21 |
| T2 | C0c | 21 | 10.08 [4.97, 13.52] | 9 of 21 | 21 |
| T2 | Gc | 21 | 3.73 [3.50, 4.38] | 0 of 21 | 21 |
| T2 | RFc | 21 | 3.83 [3.45, 4.77] | 0 of 21 | 21 |
| T6s | C0 | 21 | 13.52 [12.38, 14.48] | 15 of 21 | 6 |
| T6s | G | 21 | 3.80 [3.42, 4.04] | 0 of 21 | 21 |
| T6s | RF | 21 | 4.23 [3.77, 4.88] | 0 of 21 | 21 |
| T6s | C0c | 21 | 13.52 [12.38, 14.48] | 15 of 21 | 21 |
| T6s | Gc | 21 | 3.80 [3.42, 4.04] | 0 of 21 | 21 |
| T6s | RFc | 21 | 4.23 [3.77, 4.88] | 0 of 21 | 21 |
| T6 | C0 | 21 | 13.14 [12.16, 14.26] | 16 of 21 | 5 |
| T6 | G | 21 | 3.80 [3.40, 4.06] | 0 of 21 | 21 |
| T6 | RF | 21 | 4.15 [3.75, 4.90] | 0 of 21 | 21 |
| T6 | C0c | 21 | 13.14 [12.16, 14.26] | 16 of 21 | 21 |
| T6 | Gc | 21 | 3.80 [3.40, 4.06] | 0 of 21 | 21 |
| T6 | RFc | 21 | 4.15 [3.75, 4.90] | 0 of 21 | 21 |

### 11.7 Match table (section 2.5)

The consistency statistics of the matched poses (`eval.posefix_consist run --cond D --nsub 24`, 21 scans per column) next to the real values and to the 6-scene numbers of `docs/SIM_V2.md`. Reported, never used to tune; there is no pass or fail.

*Copied from `results/par_posereal/match_check.md` (the whole file).*

| statistic | real (2 scans) | published D (25 DEV, stock) | SIM_V2 6 scenes: v1 | v1 + rot x 0.5 | T0__C0 | T0__R1 | T0__RF | T6__C0 | T6__RF |
|---|---|---|---|---|---|---|---|---|---|
| ICP translation correction (mm) | 3.41 | 3.01 | 2.34 | 2.03 | 2.77 | 2.73 | 2.74 | 4.88 | 3.79 |
| ICP rotation correction (deg) | 0.224 | 0.462 | 0.498 | 0.337 | 0.469 | 0.344 | 0.343 | 0.776 | 0.461 |
| correction along table normal (mm) | 0.546 | 1.14 | 0.86 | 0.79 | 1.12 | 0.975 | 0.965 | 1.75 | 1.3 |
| residual after ICP (mm) | 0.468 | 0.645 | 0.67 | 0.63 | 0.617 | 0.581 | 0.58 | 0.777 | 0.634 |
| table-normal spread RMS (deg) | 0.789 | 1.89 | 1.36 | 0.682 | 1.94 | 1.23 | 1.28 | 2.72 | 1.12 |
| first-vs-last gap, t (mm) | 4.91 | 7.24 | 4.42 | 3.73 | 7.77 | 6.75 | 6.63 | 9.73 | 6.54 |
| first-vs-last gap, r (deg) | 0.847 | 0.702 | 0.78 | 0.51 | 0.702 | 0.697 | 0.685 | 1.4 | 0.918 |

Scans per column: T0__C0 21, T0__R1 21, T0__RF 21, T6__C0 21, T6__RF 21.  Reported, never used to tune (section 2.5).

### 11.8 What the result says

1. For the complete-coverage arms the matched model removes most of the rung-B loss in these simulated plate scenes: T6 and T6s are labelled MOST (D_RF 12.2 [2.6, 24.6] and 12.3 [3.9, 25.3] points against Gap_A 12.4 [3.7, 24.4] and 12.1 [4.4, 25.3]), with no FRAGILE flag, because the pooled replicates, RFlo, RFhi and RT all read MOST.
2. The T6 loss against T2 is 8.4 [0.7, 19.4] points at C0 and is GONE under ground-truth poses (-0.3 [-2.2, 1.2]), under RF (-1.1 [-3.1, 1.4]) and under RT (0.4 [-1.5, 7.3]); it does not persist when the poses are perfect, though the upper bound under RT does not exclude a loss of 7.3 points.
3. At T0 and T2 the pose effect cannot be separated from sensing noise at 21 scenes (Gap_A 3.3 [-0.1, 8.8] and 3.7 [-1.2, 7.9] points, NOT RESOLVABLE); the labels are T0 LITTLE (its interval excludes "most") and T2 INCONCLUSIVE (its interval does not), T0 is FRAGILE because RFhi reads INCONCLUSIVE, and both carry ABSORBED, which means that the shipped pipeline is insensitive to this pose model after its refinement, not that real poses would give the same volume.
4. No arm is NON-MONOTONE: along kappa the median error never falls by more than 1.0 point between neighbouring values, and for G, K25, K50 and C0 it is 7.3, 8.4, 11.0 and 19.7 at T6 and 7.2, 7.7, 9.6 and 19.2 at T6s.
5. In the ladder the points removed come in the same order for T6 and T6s (R1 8.9 and 8.3, RT 11.0 and 9.7, R2 11.8 and 10.7, RF 12.2 and 12.3), so the full model removes most and the rotation step alone least, but these steps were not tested against each other, their intervals overlap, and R1 is scored on 62 items against 66 (T6) and 65 (T6s) for the others.
6. At T6 and T6s the matched poses are still worse with the refinement off than on (twin tables, 66 items: RFoff 15.8 against RF 7.5 at T6, 14.9 against 7.2 at T6s), and at C0 the refinement did not accept the simulator's poses in 52% of the T6 scenes and 43% of the T6s scenes (REFUSAL-DOMINATED), so every label here is about the shipped pipeline with its refinement.
7. A median APE below 10.0 with its upper bound below 10.0 occurs only for T6s G, T6s RF, T6s RFk1, T6 G and T6 RF (descriptive, no label), so no condition at T0 or T2 reaches the 10 % target in this sense.
8. In the gate supplement the gate's noise estimate is above its 12 mm limit in 16 of 21 T6 scenes at C0 and in 0 of 21 under G and RF (T6 RF 4.15 [3.75, 4.90] mm; the two real scans 2.25 and 4.39 mm), while forcing the estimator at C0 leaves the T6 - T2 contrast at or above the shipped 8.4 (always carve 12.6 [-0.0, 31.7], always plane 9.1 [2.3, 20.7], forced-carve twin 10.6 [-0.8, 27.7] on 62 items), so, at the point estimates and by the reading in words of A2 item 6, the estimator switch does not carry the loss (the forced-carve intervals reach 0, and always carve scores zero-volume items, 11.9).
9. Against the real scans' consistency statistics the RF poses lower the rotation correction (T0 0.469 to 0.343 deg, real 0.224) and the table-normal spread (T0 1.94 to 1.28 deg, real 0.789) toward the real values without reaching them, and do not reproduce the translation correction (T0 2.74 mm against 3.41) or the first-vs-last gaps (T0 6.63 mm and 0.685 deg against 4.91 and 0.847); section 2.5 had expected the translation and the first-vs-last rotation gap not to be reproduced, and nothing was tuned after this check.
10. All of this concerns simulated scenes with `iphone_v2` depth on the 21 DEV plates and a matched model that was declared as a hypothesis from the statistics of N = 2 real scans of one meal (it reproduces them only in part, sentence 9, and is not a fit) and whose growth law against capture duration is open (RF and RT bracket it and give the same label for T6 and T6s); nothing here measures real ARKit pose error, real volume accuracy, bowls, the calibrated sensor or the live automatic order, or shows that complete coverage would work on a phone (section 6).

### 11.9 Deviations from the pre-declaration

* **The first submission stopped.** The chain submitted first (deploy `code_1141de5f`; the six jobs of the first block of the job table) stopped at gate G1 in `par_pre` because 19 of the 21 T0 scans were not under `$S/lowring/arms/T0`; Slurm cancelled the five dependent jobs before any task started (the FAILED and CANCELLED rows of the job table). Amendment A5 (section 10) corrected the location of T0 (link farm `$S/par/orig`, T0 = the stock scans of `$S/lowring/lists/T0.txt`) before any run, the chain was resubmitted from deploy commit 77c46cb5, and the dual job, which needs T2, T6s and T6 only, ran alone from the first deploy (A4 item 2, A5 item 4). Every number computed in this section comes from the resubmitted chain, the dual job and the three jobs of this stage (the T0 rows of the dual tables are the committed `results/corrfit_dual/dual_dev_items.csv`).
* **Items the runner skips as `no capture` (carve volume 0.0 mL).** The forced-carve twins skip them (the line copied from `twins.md` in 11.6), the tier-2 runs R1 and R1off of T6 and T6s skip s902016 items 1 to 4 as well, and the published T6s rows skip s902016 item 3 (A3 item 4, A4 item 1); `results/par_posereal/tier23_rows/skipped_items.txt` lists every tag whose item set differs from that of G. The comparisons pair items pairwise (A3 item 3), so those rows show 62 items instead of 66 (65 in the T6s condition tables) in the "n items / scenes" column and no scene is missing; the dual table scores the zero-volume items and the twin table does not, which is why the T6 - T2 contrast under forced carve is on 66 items in the dual table and on 62 in the twin table (11.6).
* **Gate G5 on the published item set (A4 item 1).** The dual job lists T6s s902016 item 3, which the published rows lack, and leaves it out of every table (note column of the G5 table in 11.6).
* **Dependencies of this stage.** Tier 3 and the match check were submitted with `--dependency=afterany` on the previous array (as the brief of this stage asked) where the notes of the earlier stage had `afterok`, so that one failed task could not cancel the next array; no task failed, so it made no difference. The three-job chain was waited on with one background command that ended once at its time budget (exit 4) and was re-issued unchanged.
* **Compute.** Section 7 planned about 11.0 task-hours for tier 2, 9.2 for tier 3 and about 1.4 for the match check; the job table shows 11.95, 11.36 and 1.24. No task failed or timed out.
* **Checks added to the pre-declared analysis** (none of them issues or changes a label): the comparison of the label and remarks cells with commit c6b6c51e (11.2); the independent re-reading from `items.csv` (11.4); and the post-aggregation checks (`results/par_posereal/tier23_rows/post_checks.txt`, `scripts/post_checks_2c.py`): `twins.*`, `sigma.*` and `dual.*` are byte-identical to the Look 1 files, every old row of `items.csv` is present, the tier-1 entries of `summary.json` are unchanged, and the match table reproduces byte for byte from the committed consistency files.
* **Code and inputs.** Every run of the resubmitted chain, tier 2, tier 3 and the match check used deploy commit 77c46cb5 through the link farm of A5, and the dual job ran from the first deploy before the link farm existed (A5 item 4); the aggregation imports only repository files that are identical to that commit, and the commits of the branch after it that touch `pipeline` or `scripts` changed files of other tracks only (`results/par_posereal/tier23_rows/code_check.txt`).
* **Not committed.** The run jsons and sidecars of tiers 1 to 3 stay in the scratch copy (too large); `results/par_posereal/items.csv` holds every scored item and `results/par_posereal/tier23_rows/cons` the consistency files of the match check.

## 12. Size supplement: results (2026-12-04/05)

Written after the last job of the size supplement (amendments A6, A7, A8; the planner's correction of 2026-12-04 for the C0 rows of MAIN/sizepolicy) had ended. Plates only. Every table and every printed word below is copied character for character from a generated file under `results/par_posereal/size/` named in the italic line above it (`tables.md`, `jobs.txt`, `indep_check_final.txt`, `rf_first_vs_final.txt`; the numbers are also in `tables.json`, `gates.json`, `items_*.csv`, `scans_*.csv`); a table cut to its two small bins keeps the cells of the kept rows unchanged and nothing is typed by hand. The words and the premise sentences are the ones the aggregator prints (A6 item 8 as A7 item 4 and A8 item 1 make them precise); nothing in this section reads them further. Statistics are percent (the signed error and the APE of the stated estimator) and points of percent (differences); intervals are 95 % scene-clustered percentile intervals (2000 resamples, seed 0). The run jsons and sidecars stay in the scratch copy of the cluster output; MAIN's C0 rows are a local file of the other session, read only: no row of it is in the repository, the tables hold aggregates only (by capture, recipe stratum, size bin, estimator path and condition), and, following MAIN's rule of the same day, no table, item table or sentence of this study is broken down by family or by food name. Code: the jobs ran from the deploy of commit 8119f0ed; the aggregation is `python -m eval.par_size_agg agg --root <fetch>/out --pre <fetch>/pre --d21-scenes <fetch>/lists/D21.run.txt --sealed-rows <rows_items.csv of MAIN at commit 8e9187b6> --szp-rows <MAIN's items csv> --out results/par_posereal/size --sets S285,V95,D21` with the code of commit 8afcc938 (module `eval.par_size_c0`).

### 12.1 Jobs and task-hours

*Copied from `jobs.txt` (state lines of the two waits; task-hours from the task lines of the cluster status file).*

```
Jobs of the size supplement (names par_sz_*; code $S/par/code_8119f0ed = commit 8119f0ed; outputs under $S/par/sz; chain submitted 2026-12-04 22:15 CST)

Wait 1 (pre-flight, dev, RF): state lines of cluster_wait.sh (copied)
  cluster_wait: exit 0 - all 3 watched job id(s) have left the queue, no failure state
  watching: jobs 35777053,35777054,35777056
  35777053 par_sz_pre: COMPLETED
  35777054 par_sz_dev [array, 21 tasks]: COMPLETED 21
  35777056 par_sz_rf [array, 29 tasks]: COMPLETED 29
  counts: COMPLETED 51
  failed: none

Wait 2 (C0 subset, G, V95 under RF, V95 under G): state lines of cluster_wait.sh (copied)
  cluster_wait: exit 0 - all 4 watched job id(s) have left the queue, no failure state
  watching: jobs 35777057,35777058,35777059,35777060
  35777057 par_sz_c0 [array, 4 tasks]: COMPLETED 4
  35777058 par_sz_g [array, 29 tasks]: COMPLETED 29
  35777059 par_sz_vrf [array, 10 tasks]: COMPLETED 10
  ... and 1 more job ids (the counts cover all)
  counts: COMPLETED 53
  failed: none

Task-hours per job (sum of the `wall` seconds of its task lines in the cluster STATUS.md):
  job name     job id    task lines  rc 0   task-hours  longest task (s)
  par_sz_pre   35777053           1     1         0.05               188
  par_sz_dev   35777054          21    21         2.12               415
  par_sz_rf    35777056          29    29         8.68              1406
  par_sz_c0    35777057           4     4         1.32              1354
  par_sz_g     35777058          29    29         9.76              1379
  par_sz_vrf   35777059          10    10         3.40              1330
  par_sz_vg    35777060          10    10         3.37              1402
  all jobs: 28.70 task-hours
```

### 12.2 Gates G1, G6, G7

*Copied from the section "Gates" of `tables.md`.*

* G1 (par_sz_pre, every scan of S285 and V95; A7 item 2: per set, condition and recipe stratum):
  * S285: 142 v1 and 143 v2 scenes; the stock leg fails on 0 of 143 v2 scenes (0.0 %): no fallback; RF v1: 0 of 142 fail (0.0 %), run; G v1: 0 of 142 fail (0.0 %), run; G v2: 0 of 143 fail (0.0 %), run; C0 v1: 0 of 142 fail (0.0 %), run; C0 v2: 0 of 143 fail (0.0 %), run.
  * V95: 50 v1 and 45 v2 scenes; the stock leg fails on 0 of 45 v2 scenes (0.0 %): no fallback; RF v1: 0 of 50 fail (0.0 %), run; G v1: 0 of 50 fail (0.0 %), run; G v2: 0 of 45 fail (0.0 %), run.
* G6 (D21, graded as G2): **PASS**; largest |difference| 0 mL over the stock and forced-carve columns of 21 scenes x 2 captures x G, RF.
* G7 (reported, blocks nothing): GTM_T0: PASS (68 items, max |diff| 1.17e-12 mL); GTM_T2: PASS (68 items, max |diff| 5.12e-12 mL); MAIN/sizepolicy rows (raw volumes of the rows file (no floor at 1 mL, no imputation); columns dual_v_stock, dual_v_carve, dual_v_plane): PASS, largest |diff| 5.12e-12 mL; T0 68 items in both, 0 only ours, 0 only theirs, stock PASS, carve PASS, plane PASS; T2 68 items in both, 0 only ours, 0 only theirs, stock PASS, carve PASS, plane PASS.

### 12.3 Item counts per cell

*The headings of the cell tables of `tables.md` (items and scenes of the eligible items of each cell; D21 is the rehearsal set of gate G6, not a result).*

- S285 T0 C0 (stock law), recipe-v1 scenes: 38 items in 9 scenes
- S285 T0 C0 (recipe-v2 law), recipe-v2 scenes: 30 items in 7 scenes
- S285 T0 C0 (stock law on v1, recipe-v2 law on v2), all scenes: 68 items in 16 scenes
- S285 T0 G, recipe-v1 scenes: 600 items in 142 scenes
- S285 T0 G, recipe-v2 scenes: 609 items in 143 scenes
- S285 T0 G, all scenes: 1209 items in 285 scenes
- S285 T0 RF, recipe-v1 scenes: 600 items in 142 scenes
- S285 T2 C0 (stock law), recipe-v1 scenes: 38 items in 9 scenes
- S285 T2 C0 (recipe-v2 law), recipe-v2 scenes: 30 items in 7 scenes
- S285 T2 C0 (stock law on v1, recipe-v2 law on v2), all scenes: 68 items in 16 scenes
- S285 T2 G, recipe-v1 scenes: 600 items in 142 scenes
- S285 T2 G, recipe-v2 scenes: 609 items in 143 scenes
- S285 T2 G, all scenes: 1209 items in 285 scenes
- S285 T2 RF, recipe-v1 scenes: 600 items in 142 scenes
- V95 T0 G, recipe-v1 scenes: 197 items in 50 scenes
- V95 T0 G, recipe-v2 scenes: 184 items in 45 scenes
- V95 T0 G, all scenes: 381 items in 95 scenes
- V95 T0 RF, recipe-v1 scenes: 197 items in 50 scenes
- V95 T2 G, recipe-v1 scenes: 197 items in 50 scenes
- V95 T2 G, recipe-v2 scenes: 184 items in 45 scenes
- V95 T2 G, all scenes: 381 items in 95 scenes
- V95 T2 RF, recipe-v1 scenes: 197 items in 50 scenes
- D21 T0 G, recipe-v1 scenes: 66 items in 21 scenes
- D21 T0 RF, recipe-v1 scenes: 66 items in 21 scenes
- D21 T2 G, recipe-v1 scenes: 66 items in 21 scenes
- D21 T2 RF, recipe-v1 scenes: 66 items in 21 scenes
- S285 T0 C0 (stock law) [MAIN rows], recipe-v1 scenes: 600 items in 142 scenes
- S285 T0 C0 (recipe-v2 law) [MAIN rows], recipe-v2 scenes: 609 items in 143 scenes
- S285 T0 C0 (stock law on v1, recipe-v2 law on v2) [MAIN rows], all scenes: 1209 items in 285 scenes
- S285 T2 C0 (stock law) [MAIN rows], recipe-v1 scenes: 599 items in 142 scenes
- S285 T2 C0 (recipe-v2 law) [MAIN rows], recipe-v2 scenes: 609 items in 143 scenes
- S285 T2 C0 (stock law on v1, recipe-v2 law on v2) [MAIN rows], all scenes: 1208 items in 285 scenes
- D21 T0 C0 (stock law) [MAIN rows], recipe-v1 scenes: 66 items in 21 scenes
- D21 T2 C0 (stock law) [MAIN rows], recipe-v1 scenes: 66 items in 21 scenes
- V95 T2 C0 (stock law) [MAIN rows], recipe-v1 scenes: 197 items in 50 scenes
- V95 T2 C0 (recipe-v2 law) [MAIN rows], recipe-v2 scenes: 184 items in 45 scenes
- V95 T2 C0 (stock law on v1, recipe-v2 law on v2) [MAIN rows], all scenes: 381 items in 95 scenes

### 12.4 RF on the recipe-v1 plates of S285: the two small bins

*Rows of the cell tables of `tables.md` (section S285).*

**S285 T0 RF, recipe-v1 scenes: 600 items in 142 scenes**

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 143 / 82 | 44.0 [34.4, 59.3] / 45.6 [34.5, 59.3] | 44.0 [34.9, 61.9] / 45.6 [35.2, 61.9] | 36.0 [23.4, 61.5] / 39.5 [25.8, 63.3] | -7.7 [-10.8, -3.0] | -6.1 [-13.2, 6.0] | 88.1 [79.1, 95.9] |
| 10 to 20 mL | 188 / 98 | 34.3 [27.0, 37.6] / 34.3 [27.0, 37.6] | 34.8 [31.3, 38.8] / 34.8 [31.3, 38.8] | 18.5 [15.0, 22.7] / 18.7 [15.5, 23.3] | -13.7 [-15.9, -11.3] | -16.0 [-18.7, -12.7] | 91.5 [85.7, 96.3] |

**S285 T2 RF, recipe-v1 scenes: 600 items in 142 scenes**

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 143 / 82 | 41.3 [32.0, 56.4] / 41.3 [32.0, 56.4] | 41.3 [32.0, 56.4] / 41.3 [32.0, 56.4] | 43.5 [27.0, 67.7] / 43.5 [28.2, 67.7] | -1.0 [-3.3, 2.3] | 2.1 [-9.9, 15.7] | 100.0 [100.0, 100.0] |
| 10 to 20 mL | 188 / 98 | 27.4 [22.3, 31.1] / 27.6 [23.3, 31.1] | 27.4 [22.3, 31.1] / 27.6 [23.3, 31.1] | 15.4 [12.4, 18.5] / 16.0 [13.9, 19.0] | -8.6 [-11.2, -6.8] | -11.6 [-13.9, -7.6] | 100.0 [100.0, 100.0] |

### 12.5 G on S285 (recipe-v1, recipe-v2 and all plates): the two small bins

*Rows of the cell tables of `tables.md` (section S285).*

**S285 T0 G, recipe-v1 scenes: 600 items in 142 scenes**

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 143 / 82 | 41.3 [29.1, 56.6] / 41.3 [29.1, 56.6] | 41.3 [29.1, 56.6] / 41.3 [29.1, 56.6] | 41.6 [23.0, 59.0] / 41.6 [25.6, 59.0] | -2.5 [-5.7, -0.2] | 0.4 [-8.5, 8.8] | 100.0 [100.0, 100.0] |
| 10 to 20 mL | 188 / 98 | 28.3 [24.7, 33.6] / 28.9 [25.9, 33.6] | 28.3 [24.7, 33.6] / 28.9 [25.9, 33.6] | 15.0 [11.3, 18.1] / 16.3 [12.8, 18.3] | -12.2 [-14.8, -10.2] | -12.5 [-16.0, -9.9] | 100.0 [100.0, 100.0] |

**S285 T0 G, recipe-v2 scenes: 609 items in 143 scenes**

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 167 / 91 | 42.3 [34.2, 52.6] / 42.5 [34.8, 52.6] | 42.3 [34.2, 53.9] / 42.5 [34.8, 53.9] | 26.6 [22.2, 37.9] / 31.6 [25.9, 41.7] | -12.4 [-17.4, -7.8] | -10.9 [-17.4, -5.2] | 99.4 [98.1, 100.0] |
| 10 to 20 mL | 148 / 86 | 39.2 [31.6, 42.3] / 39.2 [31.6, 42.3] | 39.2 [31.6, 42.3] / 39.2 [31.6, 42.3] | 20.4 [16.0, 27.4] / 21.1 [17.7, 27.9] | -15.1 [-17.8, -11.3] | -18.1 [-21.4, -12.0] | 97.3 [92.4, 100.0] |

**S285 T0 G, all scenes: 1209 items in 285 scenes**

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 310 / 173 | 41.8 [35.4, 50.2] / 42.1 [36.0, 50.2] | 41.8 [35.4, 50.8] / 42.1 [36.0, 50.8] | 31.7 [24.8, 42.6] / 33.7 [28.7, 42.8] | -7.1 [-9.7, -4.0] | -8.4 [-12.1, -2.6] | 99.7 [99.0, 100.0] |
| 10 to 20 mL | 336 / 184 | 32.7 [28.4, 37.0] / 32.7 [28.8, 37.0] | 32.7 [28.4, 37.0] / 32.7 [28.8, 37.0] | 17.3 [14.3, 19.4] / 18.1 [16.1, 20.3] | -13.3 [-15.3, -11.5] | -14.6 [-17.7, -11.1] | 98.8 [96.7, 100.0] |

**S285 T2 G, recipe-v1 scenes: 600 items in 142 scenes**

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 143 / 82 | 30.0 [19.7, 40.1] / 31.1 [23.3, 40.1] | 30.0 [19.7, 40.1] / 31.1 [23.3, 40.1] | 38.2 [22.5, 57.5] / 38.2 [23.3, 57.5] | 0.6 [-1.8, 3.5] | 7.1 [-4.5, 20.3] | 100.0 [100.0, 100.0] |
| 10 to 20 mL | 188 / 98 | 22.3 [18.6, 26.9] / 23.0 [20.1, 27.1] | 22.3 [18.6, 26.9] / 23.0 [20.1, 27.1] | 12.2 [8.5, 14.5] / 14.2 [12.0, 17.0] | -7.0 [-10.2, -5.1] | -8.8 [-12.3, -6.1] | 100.0 [100.0, 100.0] |

**S285 T2 G, recipe-v2 scenes: 609 items in 143 scenes**

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 167 / 91 | 32.6 [23.9, 41.5] / 35.9 [26.5, 41.8] | 32.6 [23.9, 41.5] / 35.9 [26.5, 41.8] | 24.8 [21.1, 32.2] / 28.4 [23.1, 36.5] | -2.4 [-5.0, 0.8] | -7.6 [-12.0, 0.2] | 100.0 [100.0, 100.0] |
| 10 to 20 mL | 148 / 86 | 23.7 [18.1, 31.5] / 24.7 [19.2, 32.4] | 23.7 [18.1, 31.5] / 24.7 [19.2, 32.4] | 19.1 [12.2, 22.6] / 19.9 [15.4, 24.0] | -6.5 [-9.3, -3.5] | -4.9 [-10.6, -1.2] | 100.0 [100.0, 100.0] |

**S285 T2 G, all scenes: 1209 items in 285 scenes**

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 310 / 173 | 31.2 [24.6, 38.2] / 32.9 [27.8, 39.0] | 31.2 [24.6, 38.2] / 32.9 [27.8, 39.0] | 26.9 [22.7, 37.2] / 31.0 [25.3, 38.5] | -0.7 [-2.8, 1.5] | -1.9 [-8.3, 3.8] | 100.0 [100.0, 100.0] |
| 10 to 20 mL | 336 / 184 | 23.0 [20.3, 26.9] / 23.9 [21.1, 27.2] | 23.0 [20.3, 26.9] / 23.9 [21.1, 27.2] | 13.4 [11.1, 16.8] / 15.9 [13.4, 19.0] | -6.8 [-8.7, -5.0] | -8.1 [-10.6, -5.2] | 100.0 [100.0, 100.0] |

### 12.6 C0 of the 16 pinned plates of S285 (our own runs): the two small bins

*Rows of the cell tables of `tables.md` (section S285; label C0 without the mark MAIN rows).*

**S285 T0 C0 (stock law), recipe-v1 scenes: 38 items in 9 scenes**

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 13 / 9 | 33.4 [15.5, 48.2] / 33.4 [15.5, 48.2] | 35.2 [15.5, 49.5] / 35.2 [15.5, 49.5] | 21.0 [17.6, 46.2] / 21.0 [17.6, 46.2] | -10.3 [-14.3, 1.1] | -14.3 [-18.4, 3.1] | 69.2 [35.7, 100.0] |
| 10 to 20 mL | 12 / 5 | 35.0 [23.5, 51.7] / 35.0 [23.5, 51.7] | 44.8 [30.2, 54.2] / 44.8 [30.2, 54.2] | 22.5 [16.2, 38.2] / 22.5 [16.2, 38.2] | -16.5 [-27.2, -13.3] | -22.3 [-31.3, -6.7] | 33.3 [0.0, 88.9] |

**S285 T0 C0 (recipe-v2 law), recipe-v2 scenes: 30 items in 7 scenes**

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 7 / 4 | 32.1 [13.7, 81.9] / 32.1 [13.7, 81.9] | 32.1 [13.7, 81.9] / 32.1 [13.7, 81.9] | 6.2 [-4.2, 51.7] / 12.7 [6.6, 51.7] | -25.9 [-30.2, -0.7] | -19.4 [-40.6, 11.0] | 100.0 [100.0, 100.0] |
| 10 to 20 mL | 13 / 5 | 34.0 [1.2, 45.1] / 34.0 [5.8, 45.1] | 34.0 [7.4, 45.1] / 34.0 [15.7, 45.1] | 15.6 [-2.5, 23.4] / 15.8 [5.8, 34.8] | -17.8 [-29.1, -4.1] | -18.2 [-29.1, 9.2] | 76.9 [33.3, 100.0] |

**S285 T0 C0 (stock law on v1, recipe-v2 law on v2), all scenes: 68 items in 16 scenes**

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 20 / 13 | 32.7 [16.6, 46.2] / 32.7 [16.6, 46.2] | 33.7 [16.7, 45.1] / 33.7 [16.7, 45.1] | 17.6 [6.6, 33.4] / 18.2 [12.7, 33.4] | -10.8 [-18.8, -4.9] | -15.4 [-23.2, 1.1] | 80.0 [55.0, 100.0] |
| 10 to 20 mL | 25 / 10 | 34.0 [8.1, 44.7] / 34.0 [21.1, 44.7] | 37.9 [18.0, 52.8] / 37.9 [25.4, 52.8] | 16.2 [6.0, 23.5] / 20.4 [13.7, 31.0] | -17.8 [-26.3, -10.8] | -17.5 [-28.2, -6.5] | 56.0 [22.2, 90.5] |

**S285 T2 C0 (stock law), recipe-v1 scenes: 38 items in 9 scenes**

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 13 / 9 | 41.1 [4.2, 63.0] / 41.1 [4.2, 63.0] | 41.1 [4.2, 63.0] / 41.1 [4.2, 63.0] | 29.6 [10.5, 48.4] / 29.6 [10.5, 48.4] | -8.0 [-14.1, 2.4] | -11.4 [-31.7, 7.2] | 69.2 [36.4, 93.8] |
| 10 to 20 mL | 12 / 5 | 25.1 [15.8, 46.7] / 25.1 [15.8, 46.7] | 37.9 [18.5, 57.7] / 37.9 [18.5, 57.7] | 16.3 [8.1, 36.3] / 16.3 [10.7, 36.3] | -16.7 [-32.8, -11.3] | -21.6 [-37.3, -7.8] | 58.3 [0.0, 91.7] |

**S285 T2 C0 (recipe-v2 law), recipe-v2 scenes: 30 items in 7 scenes**

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 7 / 4 | 16.6 [15.6, 72.9] / 16.6 [15.6, 72.9] | 16.6 [15.6, 72.9] / 16.6 [15.6, 72.9] | 13.2 [3.6, 23.0] / 13.9 [9.9, 23.0] | -10.0 [-50.0, 4.2] | -2.7 [-50.0, 7.1] | 100.0 [100.0, 100.0] |
| 10 to 20 mL | 13 / 5 | 28.7 [5.8, 46.4] / 28.7 [16.7, 46.4] | 28.7 [5.8, 46.4] / 28.7 [16.7, 46.4] | 15.3 [-2.6, 26.5] / 19.5 [2.8, 31.9] | -13.7 [-31.1, -0.5] | -9.2 [-27.4, 1.0] | 100.0 [100.0, 100.0] |

**S285 T2 C0 (stock law on v1, recipe-v2 law on v2), all scenes: 68 items in 16 scenes**

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 20 / 13 | 29.5 [12.5, 51.8] / 29.5 [12.5, 51.8] | 29.4 [15.6, 51.8] / 29.4 [15.6, 51.8] | 13.6 [11.4, 31.8] / 14.9 [11.4, 31.8] | -8.6 [-22.1, 1.6] | -14.5 [-27.1, 6.3] | 80.0 [55.0, 100.0] |
| 10 to 20 mL | 25 / 10 | 28.7 [15.8, 42.7] / 28.7 [16.7, 42.7] | 35.7 [16.7, 54.0] / 35.7 [17.6, 54.0] | 16.0 [3.0, 19.8] / 18.1 [9.4, 26.6] | -15.6 [-23.8, -10.6] | -17.7 [-30.2, -4.6] | 80.0 [50.0, 100.0] |

### 12.7 C0 cells from MAIN's rows (the 285 plates under the simulator's own poses): the two small bins

*Rows of the cell tables of `tables.md` (section "C0 cells from MAIN's rows"); the first line is the source line of that section.*

Source: `ACD_items.csv` (sha256 9f4c3b0e149e07a5499b4d1ed0305f0155558204c7a3880163064c25621afd10), read only, no row of it is copied; celltags A_T0_ip = S285 T0, A_T2_ip = S285 T2, D_T0_ip = D21 T0, D_T2_ip = D21 T2, C_T2_ip = V95 T2; ignored: A_T2_v3b (another sensor), C_R2_ip and C_R3_ip (repeat captures), every other celltag.  Columns read: celltag, set, capture, sensor, scene, item_id, scored, n_gt, true_vol_ml, dual_v_stock, dual_v_carve, dual_v_plane, dual_path_plane; raw volume columns dual_v_stock, dual_v_carve, dual_v_plane (no floor at 1 mL, no imputation), path column dual_path_plane, truth true_vol_ml.  The recipe stratum is our record (pre/scenes_sz.tsv; for D21 the sidecars): the recipe column of the file is empty.  Rows in the file 4880, of other celltags 1950, not eligible 0, duplicate keys 0, celltag mismatches 0, bad rows 0, without a stratum 0; largest |geom_vol_ml - dual_v_stock| 0 mL over 2930 rows.  Cells per set: S285_T0: 1209 items in 285 scenes; S285_T2: 1208 items in 285 scenes; D21_T0: 66 items in 21 scenes; D21_T2: 66 items in 21 scenes; V95_T2: 381 items in 95 scenes.

**S285 T0 C0 (stock law) [MAIN rows], recipe-v1 scenes: 600 items in 142 scenes**

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 143 / 82 | 45.5 [30.7, 62.5] / 47.9 [34.6, 65.9] | 47.9 [35.6, 66.8] / 50.0 [37.2, 69.3] | 39.0 [24.5, 60.7] / 47.0 [27.7, 61.9] | -6.9 [-10.3, -3.1] | -3.0 [-12.2, 3.8] | 69.9 [58.5, 80.8] |
| 10 to 20 mL | 188 / 98 | 29.7 [24.9, 36.8] / 31.1 [25.8, 37.4] | 37.0 [31.7, 41.0] / 37.1 [32.4, 41.0] | 17.7 [14.7, 22.4] / 19.7 [16.2, 22.8] | -16.4 [-19.4, -13.7] | -17.3 [-20.1, -14.5] | 69.1 [58.3, 78.7] |

**S285 T0 C0 (recipe-v2 law) [MAIN rows], recipe-v2 scenes: 609 items in 143 scenes**

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 167 / 91 | 41.1 [33.8, 51.8] / 41.5 [34.7, 52.0] | 44.0 [34.4, 51.8] / 44.1 [34.8, 52.0] | 26.2 [22.5, 36.2] / 32.5 [26.5, 42.8] | -12.7 [-17.4, -7.6] | -11.6 [-16.2, -4.5] | 96.4 [91.6, 100.0] |
| 10 to 20 mL | 148 / 86 | 40.6 [34.7, 45.3] / 40.6 [34.7, 45.3] | 41.7 [35.1, 46.9] / 41.7 [35.1, 46.9] | 22.2 [18.4, 30.4] / 23.7 [19.7, 30.5] | -17.5 [-19.3, -12.6] | -18.0 [-20.9, -12.6] | 93.9 [87.8, 98.2] |

**S285 T0 C0 (stock law on v1, recipe-v2 law on v2) [MAIN rows], all scenes: 1209 items in 285 scenes**

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 310 / 173 | 41.3 [34.8, 51.6] / 44.5 [36.1, 53.9] | 44.7 [36.7, 52.4] / 45.4 [39.1, 56.3] | 30.4 [24.3, 44.2] / 37.2 [28.6, 48.6] | -9.8 [-12.1, -6.6] | -8.2 [-13.5, -3.6] | 84.2 [77.9, 90.2] |
| 10 to 20 mL | 336 / 184 | 35.1 [31.1, 38.8] / 35.9 [32.5, 39.2] | 38.4 [35.4, 42.4] / 38.7 [35.7, 42.7] | 20.0 [17.4, 22.7] / 21.5 [19.3, 23.8] | -17.3 [-18.9, -14.2] | -17.2 [-19.9, -14.8] | 80.1 [73.7, 86.0] |

**S285 T2 C0 (stock law) [MAIN rows], recipe-v1 scenes: 599 items in 142 scenes**

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 142 / 82 | 37.1 [26.9, 50.1] / 40.7 [32.0, 56.7] | 39.7 [32.0, 55.5] / 43.7 [33.4, 58.3] | 31.5 [22.8, 56.3] / 44.2 [28.3, 59.2] | -3.6 [-8.1, -1.6] | 0.5 [-11.2, 7.0] | 52.1 [40.1, 63.6] |
| 10 to 20 mL | 188 / 98 | 21.4 [16.0, 27.3] / 24.1 [19.2, 28.4] | 32.5 [29.4, 38.9] / 33.9 [29.7, 40.8] | 13.2 [9.5, 17.3] / 16.7 [14.8, 19.8] | -16.9 [-19.5, -12.6] | -17.3 [-21.7, -12.8] | 54.8 [44.1, 66.0] |

**S285 T2 C0 (recipe-v2 law) [MAIN rows], recipe-v2 scenes: 609 items in 143 scenes**

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 167 / 91 | 35.8 [28.2, 48.0] / 39.2 [31.1, 50.2] | 36.7 [29.4, 48.0] / 39.8 [32.1, 50.2] | 28.4 [23.0, 36.8] / 33.8 [28.1, 41.1] | -0.2 [-5.1, 2.4] | -6.0 [-12.8, 0.1] | 95.2 [89.7, 99.4] |
| 10 to 20 mL | 148 / 86 | 30.6 [22.4, 36.5] / 31.0 [25.0, 37.2] | 31.0 [24.4, 37.3] / 31.5 [25.4, 37.3] | 19.4 [15.8, 24.9] / 20.2 [17.0, 25.4] | -9.7 [-11.9, -6.0] | -11.3 [-16.3, -5.2] | 96.6 [92.4, 99.4] |

**S285 T2 C0 (stock law on v1, recipe-v2 law on v2) [MAIN rows], all scenes: 1208 items in 285 scenes**

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 309 / 173 | 36.5 [29.9, 45.7] / 39.8 [33.8, 48.9] | 38.8 [32.6, 47.2] / 40.5 [34.3, 50.2] | 29.5 [23.9, 37.8] / 34.4 [29.6, 44.8] | -2.7 [-5.1, -0.1] | -6.1 [-10.9, -0.4] | 75.4 [68.1, 82.2] |
| 10 to 20 mL | 336 / 184 | 24.8 [19.7, 29.4] / 26.7 [23.1, 30.3] | 31.4 [28.7, 36.6] / 32.9 [29.3, 37.2] | 16.2 [14.6, 18.8] / 18.5 [16.4, 20.5] | -12.6 [-15.3, -10.2] | -14.4 [-17.9, -10.9] | 73.2 [65.6, 80.1] |

### 12.8 RF minus C0 and G minus C0: the two small bins

*Copied from `tables.md`; the tables are cut to the columns below 10 mL and 10 to 20 mL (the other bins and the rows of D21 are in the file). First the contrast on the 16 pinned plates against our own C0 runs (section "RF minus C0 and G minus C0, signed error of forced carve"), then the contrast on all plates against MAIN's C0 rows (section "RF minus C0 and G minus C0 on the items both hold").*

| set | capture | scenes | condition | below 10 mL | 10 to 20 mL |
|---|---|---|---|---|---|
| S285 | T0 | recipe-v1 scenes | RF - C0 (stock law) | 1.8 [-2.9, 3.7] (n 13) | -1.6 [-21.0, 0.3] (n 12) |
| S285 | T0 | recipe-v1 scenes | G - C0 (stock law) | -6.1 [-17.6, 4.2] (n 13) | -7.2 [-22.5, -4.8] (n 12) |
| S285 | T0 | recipe-v2 scenes | G - C0 (recipe-v2 law) | 6.3 [-7.2, 8.9] (n 7) | -0.7 [-3.5, 3.3] (n 13) |
| S285 | T0 | all scenes | G - C0 (stock law on v1, recipe-v2 law on v2) | -4.9 [-9.8, 6.3] (n 20) | -2.5 [-6.9, 0.6] (n 25) |
| S285 | T2 | recipe-v1 scenes | RF - C0 (stock law) | 2.3 [1.7, 6.1] (n 13) | 0.3 [-18.2, 1.2] (n 12) |
| S285 | T2 | recipe-v1 scenes | G - C0 (stock law) | -7.5 [-15.4, -5.4] (n 13) | -6.2 [-21.2, 9.9] (n 12) |
| S285 | T2 | recipe-v2 scenes | G - C0 (recipe-v2 law) | -5.5 [-13.4, 5.4] (n 7) | -2.8 [-8.4, -0.1] (n 13) |
| S285 | T2 | all scenes | G - C0 (stock law on v1, recipe-v2 law on v2) | -7.0 [-13.4, -4.5] (n 20) | -5.5 [-9.6, 7.8] (n 25) |

| set | capture | scenes | contrast | statistic | below 10 mL | 10 to 20 mL |
|---|---|---|---|---|---|---|
| S285 | T0 | recipe-v1 scenes | RF - C0 (stock law) | signed error: median of differences | -0.6 [-1.7, 1.4] (n 143) | -0.4 [-1.6, 0.3] (n 188) |
| S285 | T0 | recipe-v1 scenes | RF - C0 (stock law) | signed error: difference of medians | -4.0 [-13.8, 6.6] (n 143) | -2.2 [-5.2, 2.0] (n 188) |
| S285 | T0 | recipe-v1 scenes | RF - C0 (stock law) | APE: median of differences | -0.6 [-1.9, 1.4] (n 143) | -0.6 [-2.0, 0.2] (n 188) |
| S285 | T0 | recipe-v1 scenes | RF - C0 (stock law) | APE: difference of medians | -4.3 [-14.5, 6.0] (n 143) | -2.3 [-5.5, 1.3] (n 188) |
| S285 | T0 | recipe-v1 scenes | G - C0 (stock law) | signed error: median of differences | -12.0 [-16.2, -5.9] (n 143) | -6.2 [-8.2, -4.4] (n 188) |
| S285 | T0 | recipe-v1 scenes | G - C0 (stock law) | signed error: difference of medians | -6.7 [-17.5, 1.9] (n 143) | -8.7 [-11.5, -4.1] (n 188) |
| S285 | T0 | recipe-v1 scenes | G - C0 (stock law) | APE: median of differences | -11.2 [-15.7, -5.7] (n 143) | -6.2 [-8.2, -4.4] (n 188) |
| S285 | T0 | recipe-v1 scenes | G - C0 (stock law) | APE: difference of medians | -8.7 [-18.9, -0.0] (n 143) | -8.2 [-11.5, -4.6] (n 188) |
| S285 | T0 | recipe-v2 scenes | G - C0 (recipe-v2 law) | signed error: median of differences | -2.0 [-3.6, -0.7] (n 167) | -2.1 [-3.6, -0.9] (n 148) |
| S285 | T0 | recipe-v2 scenes | G - C0 (recipe-v2 law) | signed error: difference of medians | -1.7 [-5.1, 4.3] (n 167) | -2.5 [-7.4, 0.5] (n 148) |
| S285 | T0 | recipe-v2 scenes | G - C0 (recipe-v2 law) | APE: median of differences | -1.6 [-3.1, -0.5] (n 167) | -2.2 [-3.6, -0.9] (n 148) |
| S285 | T0 | recipe-v2 scenes | G - C0 (recipe-v2 law) | APE: difference of medians | -1.6 [-5.1, 3.6] (n 167) | -2.5 [-7.4, 0.5] (n 148) |
| S285 | T0 | all scenes | G - C0 (stock law on v1, recipe-v2 law on v2) | signed error: median of differences | -4.6 [-6.8, -2.3] (n 310) | -4.0 [-5.1, -3.1] (n 336) |
| S285 | T0 | all scenes | G - C0 (stock law on v1, recipe-v2 law on v2) | signed error: difference of medians | -2.9 [-7.0, 1.6] (n 310) | -5.7 [-9.2, -3.2] (n 336) |
| S285 | T0 | all scenes | G - C0 (stock law on v1, recipe-v2 law on v2) | APE: median of differences | -3.8 [-5.9, -2.0] (n 310) | -3.9 [-5.0, -3.0] (n 336) |
| S285 | T0 | all scenes | G - C0 (stock law on v1, recipe-v2 law on v2) | APE: difference of medians | -3.3 [-8.6, 0.6] (n 310) | -6.0 [-9.3, -3.4] (n 336) |
| S285 | T2 | recipe-v1 scenes | RF - C0 (stock law) | signed error: median of differences | -0.8 [-3.5, 0.0] (n 142) | -2.1 [-5.8, -0.8] (n 188) |
| S285 | T2 | recipe-v1 scenes | RF - C0 (stock law) | signed error: difference of medians | 2.6 [-6.2, 10.5] (n 142) | -5.1 [-11.7, -1.8] (n 188) |
| S285 | T2 | recipe-v1 scenes | RF - C0 (stock law) | APE: median of differences | -2.0 [-4.2, -0.1] (n 142) | -2.3 [-6.1, -1.0] (n 188) |
| S285 | T2 | recipe-v1 scenes | RF - C0 (stock law) | APE: difference of medians | -1.5 [-10.4, 6.8] (n 142) | -6.3 [-12.6, -2.1] (n 188) |
| S285 | T2 | recipe-v1 scenes | G - C0 (stock law) | signed error: median of differences | -13.2 [-19.4, -7.8] (n 142) | -8.9 [-11.8, -6.8] (n 188) |
| S285 | T2 | recipe-v1 scenes | G - C0 (stock law) | signed error: difference of medians | -9.5 [-20.0, -2.2] (n 142) | -10.2 [-15.8, -5.8] (n 188) |
| S285 | T2 | recipe-v1 scenes | G - C0 (stock law) | APE: median of differences | -11.5 [-19.0, -5.7] (n 142) | -8.0 [-10.7, -5.2] (n 188) |
| S285 | T2 | recipe-v1 scenes | G - C0 (stock law) | APE: difference of medians | -12.5 [-22.3, -3.4] (n 142) | -10.9 [-15.9, -6.1] (n 188) |
| S285 | T2 | recipe-v2 scenes | G - C0 (recipe-v2 law) | signed error: median of differences | -7.0 [-9.7, -4.6] (n 167) | -3.9 [-4.9, -2.6] (n 148) |
| S285 | T2 | recipe-v2 scenes | G - C0 (recipe-v2 law) | signed error: difference of medians | -4.1 [-10.4, -0.1] (n 167) | -7.3 [-12.4, -2.1] (n 148) |
| S285 | T2 | recipe-v2 scenes | G - C0 (recipe-v2 law) | APE: median of differences | -5.6 [-9.0, -3.3] (n 167) | -3.5 [-4.8, -2.1] (n 148) |
| S285 | T2 | recipe-v2 scenes | G - C0 (recipe-v2 law) | APE: difference of medians | -3.8 [-11.7, 0.7] (n 167) | -6.7 [-11.0, -2.1] (n 148) |
| S285 | T2 | all scenes | G - C0 (stock law on v1, recipe-v2 law on v2) | signed error: median of differences | -9.4 [-12.0, -6.6] (n 309) | -5.5 [-7.3, -4.8] (n 336) |
| S285 | T2 | all scenes | G - C0 (stock law on v1, recipe-v2 law on v2) | signed error: difference of medians | -7.6 [-11.9, -2.2] (n 309) | -8.4 [-12.8, -5.9] (n 336) |
| S285 | T2 | all scenes | G - C0 (stock law on v1, recipe-v2 law on v2) | APE: median of differences | -7.0 [-11.0, -5.1] (n 309) | -5.0 [-6.7, -4.0] (n 336) |
| S285 | T2 | all scenes | G - C0 (stock law on v1, recipe-v2 law on v2) | APE: difference of medians | -7.6 [-13.7, -2.6] (n 309) | -8.9 [-12.5, -5.8] (n 336) |
| V95 | T2 | recipe-v1 scenes | RF - C0 (stock law) | signed error: median of differences | n/a | -0.5 [-3.1, 1.1] (n 20) |
| V95 | T2 | recipe-v1 scenes | RF - C0 (stock law) | signed error: difference of medians | n/a | -1.6 [-13.9, 9.6] (n 20) |
| V95 | T2 | recipe-v1 scenes | RF - C0 (stock law) | APE: median of differences | n/a | -1.4 [-3.3, 0.4] (n 20) |
| V95 | T2 | recipe-v1 scenes | RF - C0 (stock law) | APE: difference of medians | n/a | -4.4 [-21.0, 8.0] (n 20) |
| V95 | T2 | recipe-v1 scenes | G - C0 (stock law) | signed error: median of differences | n/a | -4.2 [-8.8, -1.3] (n 20) |
| V95 | T2 | recipe-v1 scenes | G - C0 (stock law) | signed error: difference of medians | n/a | 0.2 [-22.9, 7.1] (n 20) |
| V95 | T2 | recipe-v1 scenes | G - C0 (stock law) | APE: median of differences | n/a | -3.0 [-10.1, -0.7] (n 20) |
| V95 | T2 | recipe-v1 scenes | G - C0 (stock law) | APE: difference of medians | n/a | -4.1 [-24.3, 5.1] (n 20) |
| V95 | T2 | recipe-v2 scenes | G - C0 (recipe-v2 law) | signed error: median of differences | n/a | -2.0 [-6.2, 0.4] (n 26) |
| V95 | T2 | recipe-v2 scenes | G - C0 (recipe-v2 law) | signed error: difference of medians | n/a | -4.7 [-18.4, 1.1] (n 26) |
| V95 | T2 | recipe-v2 scenes | G - C0 (recipe-v2 law) | APE: median of differences | n/a | -3.0 [-6.4, 0.2] (n 26) |
| V95 | T2 | recipe-v2 scenes | G - C0 (recipe-v2 law) | APE: difference of medians | n/a | -10.3 [-20.2, -2.8] (n 26) |
| V95 | T2 | all scenes | G - C0 (stock law on v1, recipe-v2 law on v2) | signed error: median of differences | n/a | -3.0 [-6.0, -0.7] (n 46) |
| V95 | T2 | all scenes | G - C0 (stock law on v1, recipe-v2 law on v2) | signed error: difference of medians | n/a | -3.9 [-15.1, 1.1] (n 46) |
| V95 | T2 | all scenes | G - C0 (stock law on v1, recipe-v2 law on v2) | APE: median of differences | n/a | -3.0 [-6.3, -0.7] (n 46) |
| V95 | T2 | all scenes | G - C0 (stock law on v1, recipe-v2 law on v2) | APE: difference of medians | n/a | -9.2 [-19.1, -1.2] (n 46) |

*Pairing line of the same section, copied:*

Items of the two files that could not be paired: S285 T0 recipe-v1 scenes RF: 600 in both, 0 only ours, 0 only C0, 0 with another true volume; S285 T0 recipe-v1 scenes G: 600 in both, 0 only ours, 0 only C0, 0 with another true volume; S285 T0 recipe-v2 scenes G: 609 in both, 0 only ours, 0 only C0, 0 with another true volume; S285 T0 all scenes G: 1209 in both, 0 only ours, 0 only C0, 0 with another true volume; S285 T2 recipe-v1 scenes RF: 599 in both, 1 only ours, 0 only C0, 0 with another true volume; S285 T2 recipe-v1 scenes G: 599 in both, 1 only ours, 0 only C0, 0 with another true volume; S285 T2 recipe-v2 scenes G: 609 in both, 0 only ours, 0 only C0, 0 with another true volume; S285 T2 all scenes G: 1208 in both, 1 only ours, 0 only C0, 0 with another true volume; D21 T0 recipe-v1 scenes RF: 66 in both, 0 only ours, 0 only C0, 0 with another true volume; D21 T0 recipe-v1 scenes G: 66 in both, 0 only ours, 0 only C0, 0 with another true volume; D21 T2 recipe-v1 scenes RF: 66 in both, 0 only ours, 0 only C0, 0 with another true volume; D21 T2 recipe-v1 scenes G: 66 in both, 0 only ours, 0 only C0, 0 with another true volume; V95 T2 recipe-v1 scenes RF: 197 in both, 0 only ours, 0 only C0, 0 with another true volume; V95 T2 recipe-v1 scenes G: 197 in both, 0 only ours, 0 only C0, 0 with another true volume; V95 T2 recipe-v2 scenes G: 184 in both, 0 only ours, 0 only C0, 0 with another true volume; V95 T2 all scenes G: 381 in both, 0 only ours, 0 only C0, 0 with another true volume.

### 12.9 V95 (validation plates): the two small bins

*Rows of the cell tables of `tables.md` (section V95 and the V95 cells of the section "C0 cells from MAIN's rows"; MAIN's file holds the capture T2 of V95 only).*

**V95 T0 G, recipe-v1 scenes: 197 items in 50 scenes**

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 0 | | | | | | |
| 10 to 20 mL | 20 / 19 | 18.1 [2.8, 35.3] / 18.1 [10.6, 35.3] | 18.1 [2.8, 35.3] / 18.1 [10.6, 35.3] | 10.9 [0.2, 21.3] / 14.3 [8.9, 21.3] | -8.3 [-10.8, -0.2] | -3.8 [-15.1, 3.3] | 100.0 [100.0, 100.0] |

**V95 T0 G, recipe-v2 scenes: 184 items in 45 scenes**

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 0 | | | | | | |
| 10 to 20 mL | 26 / 22 | 21.3 [9.0, 30.2] / 21.3 [12.3, 30.2] | 21.3 [9.0, 30.2] / 21.3 [12.3, 30.2] | 7.6 [-3.1, 14.8] / 13.8 [12.6, 20.2] | -9.1 [-10.9, -4.4] | -7.4 [-11.5, 1.1] | 100.0 [100.0, 100.0] |

**V95 T0 G, all scenes: 381 items in 95 scenes**

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 0 | | | | | | |
| 10 to 20 mL | 46 / 41 | 19.6 [11.4, 27.0] / 19.6 [13.1, 27.0] | 19.6 [11.4, 27.0] / 19.6 [13.1, 27.0] | 10.9 [0.2, 15.3] / 13.8 [12.6, 19.4] | -8.9 [-9.8, -4.3] | -5.8 [-11.3, 0.2] | 100.0 [100.0, 100.0] |

**V95 T0 RF, recipe-v1 scenes: 197 items in 50 scenes**

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 0 | | | | | | |
| 10 to 20 mL | 20 / 19 | 24.1 [8.1, 34.1] / 24.1 [10.2, 34.1] | 24.1 [10.2, 34.1] / 24.1 [11.2, 34.1] | 13.3 [2.3, 19.1] / 16.2 [7.1, 21.1] | -8.3 [-10.0, -4.0] | -7.9 [-15.5, -2.3] | 95.0 [84.2, 100.0] |

**V95 T2 G, recipe-v1 scenes: 197 items in 50 scenes**

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 0 | | | | | | |
| 10 to 20 mL | 20 / 19 | 17.8 [0.9, 29.5] / 17.8 [6.6, 29.5] | 17.8 [0.9, 29.5] / 17.8 [6.6, 29.5] | 6.6 [-1.5, 18.3] / 12.0 [7.0, 19.4] | -3.5 [-9.4, 1.3] | -5.8 [-11.5, 3.3] | 100.0 [100.0, 100.0] |

**V95 T2 G, recipe-v2 scenes: 184 items in 45 scenes**

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 0 | | | | | | |
| 10 to 20 mL | 26 / 22 | 14.8 [10.5, 23.4] / 14.8 [11.4, 23.4] | 14.8 [10.5, 23.4] / 14.8 [11.4, 23.4] | 6.1 [-3.3, 13.5] / 12.1 [9.2, 15.5] | -7.6 [-10.5, -4.9] | -2.7 [-10.1, 1.7] | 100.0 [100.0, 100.0] |

**V95 T2 G, all scenes: 381 items in 95 scenes**

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 0 | | | | | | |
| 10 to 20 mL | 46 / 41 | 15.2 [10.4, 22.3] / 15.6 [11.4, 22.3] | 15.2 [10.4, 22.3] / 15.6 [11.4, 22.3] | 6.6 [-0.0, 13.2] / 12.0 [9.4, 16.0] | -6.7 [-9.4, -3.5] | -3.6 [-9.1, 0.5] | 100.0 [100.0, 100.0] |

**V95 T2 RF, recipe-v1 scenes: 197 items in 50 scenes**

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 0 | | | | | | |
| 10 to 20 mL | 20 / 19 | 16.0 [6.7, 35.0] / 17.5 [7.3, 35.0] | 16.0 [6.7, 35.0] / 17.5 [7.3, 35.0] | 10.4 [-2.3, 22.0] / 15.1 [5.9, 22.0] | -6.0 [-9.6, -0.0] | -2.4 [-14.1, 3.0] | 100.0 [100.0, 100.0] |

**V95 T2 C0 (stock law) [MAIN rows], recipe-v1 scenes: 197 items in 50 scenes**

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 0 | | | | | | |
| 10 to 20 mL | 20 / 19 | 15.7 [5.2, 33.4] / 19.2 [7.5, 37.7] | 17.6 [8.4, 37.9] / 21.9 [14.3, 38.0] | 6.7 [-2.5, 20.4] / 17.6 [5.9, 21.6] | -7.8 [-14.0, -1.7] | -4.3 [-18.8, 2.1] | 70.0 [47.6, 89.5] |

**V95 T2 C0 (recipe-v2 law) [MAIN rows], recipe-v2 scenes: 184 items in 45 scenes**

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 0 | | | | | | |
| 10 to 20 mL | 26 / 22 | 18.5 [7.7, 31.8] / 19.1 [13.5, 32.6] | 19.5 [12.7, 36.0] / 25.1 [16.7, 36.5] | 8.4 [0.1, 17.4] / 15.2 [9.1, 20.5] | -10.4 [-12.4, -0.6] | -10.0 [-21.4, 0.5] | 76.9 [53.8, 96.0] |

**V95 T2 C0 (stock law on v1, recipe-v2 law on v2) [MAIN rows], all scenes: 381 items in 95 scenes**

| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |
|---|---|---|---|---|---|---|---|
| below 10 mL | 0 | | | | | | |
| 10 to 20 mL | 46 / 41 | 18.3 [7.7, 25.6] / 19.1 [13.5, 30.0] | 19.1 [13.2, 34.0] / 24.8 [17.4, 36.5] | 7.6 [0.1, 15.9] / 15.5 [9.0, 20.4] | -8.8 [-11.8, -4.2] | -9.4 [-19.1, 0.6] | 73.9 [58.0, 88.4] |

### 12.10 The words of A6 item 8 as printed

*Copied from the section "Words of A6 item 8" of `tables.md` (headings lowered by one level).*


S = median signed error of forced carve [95 % interval]: PERSISTS if lo > +10 %; WITHIN 10 % if lo > -10 % and hi < +10 %; REVERSED if hi < -10 %; otherwise UNCLEAR.  D = median over items of the per-item difference APE(plane closing) - APE(forced carve) with its scene-clustered interval: PLANE BETTER if its interval lies below 0, CARVE BETTER if above 0, otherwise NO RESOLVABLE DIFFERENCE; the difference of the two medians on the same items is printed beside it with its own word, and a cell where the two words differ is flagged DISAGREE (the premise is then not called supported).  G on the v2 and on all scenes is printed next to the v1 rows and decides no word; a contrast between v1 and v2 scenes is descriptive.

#### S285 T2

| condition | scenes | size bin | items | S [CI] % | over-estimate of carving | D = median of per-item differences [CI] points | plane closing against carving | for information: difference of the two medians [CI] | its word | flag |
|---|---|---|---|---|---|---|---|---|---|---|
| RF | recipe-v1 scenes | below 10 mL | 143 | 41.3 [32.0, 56.4] | **PERSISTS** | -1.0 [-3.3, 2.3] | **NO RESOLVABLE DIFFERENCE** | 2.1 [-9.9, 15.7] | NO RESOLVABLE DIFFERENCE |  |
| RF | recipe-v1 scenes | 10 to 20 mL | 188 | 27.4 [22.3, 31.1] | **PERSISTS** | -8.6 [-11.2, -6.8] | **PLANE BETTER** | -11.6 [-13.9, -7.6] | PLANE BETTER |  |
| G (bound) | recipe-v1 scenes | below 10 mL | 143 | 30.0 [19.7, 40.1] | **PERSISTS** | 0.6 [-1.8, 3.5] | **NO RESOLVABLE DIFFERENCE** | 7.1 [-4.5, 20.3] | NO RESOLVABLE DIFFERENCE |  |
| G (bound) | recipe-v1 scenes | 10 to 20 mL | 188 | 22.3 [18.6, 26.9] | **PERSISTS** | -7.0 [-10.2, -5.1] | **PLANE BETTER** | -8.8 [-12.3, -6.1] | PLANE BETTER |  |
| G | recipe-v2 scenes | below 10 mL | 167 | 32.6 [23.9, 41.5] | **PERSISTS** | -2.4 [-5.0, 0.8] | **NO RESOLVABLE DIFFERENCE** | -7.6 [-12.0, 0.2] | NO RESOLVABLE DIFFERENCE |  |
| G | recipe-v2 scenes | 10 to 20 mL | 148 | 23.7 [18.1, 31.5] | **PERSISTS** | -6.5 [-9.3, -3.5] | **PLANE BETTER** | -4.9 [-10.6, -1.2] | PLANE BETTER |  |
| G | all scenes | below 10 mL | 310 | 31.2 [24.6, 38.2] | **PERSISTS** | -0.7 [-2.8, 1.5] | **NO RESOLVABLE DIFFERENCE** | -1.9 [-8.3, 3.8] | NO RESOLVABLE DIFFERENCE |  |
| G | all scenes | 10 to 20 mL | 336 | 23.0 [20.3, 26.9] | **PERSISTS** | -6.8 [-8.7, -5.0] | **PLANE BETTER** | -8.1 [-10.6, -5.2] | PLANE BETTER |  |

Premise of a size rule (plane closing for small items), T2: **not supported under matched poses** (RF on the v1 scenes, D in the bin below 10 mL: NO RESOLVABLE DIFFERENCE).  Under G on the same v1 scenes the same words give: NO RESOLVABLE DIFFERENCE in that bin.  G on the v2 scenes: NO RESOLVABLE DIFFERENCE; on all scenes: NO RESOLVABLE DIFFERENCE (printed beside it, they change neither sentence).

#### S285 T0

| condition | scenes | size bin | items | S [CI] % | over-estimate of carving | D = median of per-item differences [CI] points | plane closing against carving | for information: difference of the two medians [CI] | its word | flag |
|---|---|---|---|---|---|---|---|---|---|---|
| RF | recipe-v1 scenes | below 10 mL | 143 | 44.0 [34.9, 61.9] | **PERSISTS** | -7.7 [-10.8, -3.0] | **PLANE BETTER** | -6.1 [-13.2, 6.0] | NO RESOLVABLE DIFFERENCE | **DISAGREE** |
| RF | recipe-v1 scenes | 10 to 20 mL | 188 | 34.8 [31.3, 38.8] | **PERSISTS** | -13.7 [-15.9, -11.3] | **PLANE BETTER** | -16.0 [-18.7, -12.7] | PLANE BETTER |  |
| G (bound) | recipe-v1 scenes | below 10 mL | 143 | 41.3 [29.1, 56.6] | **PERSISTS** | -2.5 [-5.7, -0.2] | **PLANE BETTER** | 0.4 [-8.5, 8.8] | NO RESOLVABLE DIFFERENCE | **DISAGREE** |
| G (bound) | recipe-v1 scenes | 10 to 20 mL | 188 | 28.3 [24.7, 33.6] | **PERSISTS** | -12.2 [-14.8, -10.2] | **PLANE BETTER** | -12.5 [-16.0, -9.9] | PLANE BETTER |  |
| G | recipe-v2 scenes | below 10 mL | 167 | 42.3 [34.2, 53.9] | **PERSISTS** | -12.4 [-17.4, -7.8] | **PLANE BETTER** | -10.9 [-17.4, -5.2] | PLANE BETTER |  |
| G | recipe-v2 scenes | 10 to 20 mL | 148 | 39.2 [31.6, 42.3] | **PERSISTS** | -15.1 [-17.8, -11.3] | **PLANE BETTER** | -18.1 [-21.4, -12.0] | PLANE BETTER |  |
| G | all scenes | below 10 mL | 310 | 41.8 [35.4, 50.8] | **PERSISTS** | -7.1 [-9.7, -4.0] | **PLANE BETTER** | -8.4 [-12.1, -2.6] | PLANE BETTER |  |
| G | all scenes | 10 to 20 mL | 336 | 32.7 [28.4, 37.0] | **PERSISTS** | -13.3 [-15.3, -11.5] | **PLANE BETTER** | -14.6 [-17.7, -11.1] | PLANE BETTER |  |

Premise of a size rule (plane closing for small items), T0: **not supported under matched poses (DISAGREE: the two readings of D give different words)** (RF on the v1 scenes, D in the bin below 10 mL: PLANE BETTER).  Under G on the same v1 scenes the same words give: PLANE BETTER in that bin.  G on the v2 scenes: PLANE BETTER; on all scenes: PLANE BETTER (printed beside it, they change neither sentence).  Cells flagged DISAGREE: RF v1 below 10 mL, G v1 below 10 mL.


### 12.11 Independent recomputation of the point estimates

*Copied from `indep_check_final.txt`: a script that imports neither the aggregator nor any module of the pipeline recomputes, from the item tables (and, for the C0 tables, from MAIN's file, aggregates only) the number of items, the median signed error of forced carve, D, the difference of the two medians, the share of items sent to carve, and the paired differences, and compares them with `tables.json` (tolerance 1e-9). The script is `indep_check.py` in the same directory.*

```
independent check; items ['items_S285.csv']; tables tables.json; set S285; rows of the set in the item table 3754; tolerance 1e-09
S285 RF v1 T0 [below 10 mL]: PASS  n 143 (json 143, scenes 82)  S 43.988355248787 (json 43.988355248787)  D -7.729853137118 (json -7.729853137118)  diff of medians -6.102838383021 (json -6.102838383021)  max |diff| 0.000e+00
S285 RF v1 T0 [10 to 20 mL]: PASS  n 188 (json 188, scenes 98)  S 34.778562247057 (json 34.778562247057)  D -13.708345325894 (json -13.708345325894)  diff of medians -16.041012266395 (json -16.041012266395)  max |diff| 0.000e+00
S285 RF v1 T2 [below 10 mL]: PASS  n 143 (json 143, scenes 82)  S 41.326934935033 (json 41.326934935033)  D -0.958824986871 (json -0.958824986871)  diff of medians 2.148666361914 (json 2.148666361914)  max |diff| 0.000e+00
S285 RF v1 T2 [10 to 20 mL]: PASS  n 188 (json 188, scenes 98)  S 27.383914946127 (json 27.383914946127)  D -8.584017575996 (json -8.584017575996)  diff of medians -11.598128548227 (json -11.598128548227)  max |diff| 0.000e+00
MAIN's rows (aggregates only): items per cell S285_T0 1209, S285_T2 1208, D21_T0 66, D21_T2 66, V95_T2 381
cells compared 112; failures 0; eligible-column mismatches 0; RESULT PASS
independent check; items ['items_V95.csv']; tables tables.json; set V95; rows of the set in the item table 1156; tolerance 1e-09
V95 RF v1 T0 [below 10 mL]: no items in the table and no cell in tables.json: skipped
V95 RF v1 T0 [10 to 20 mL]: PASS  n 20 (json 20, scenes 19)  S 24.107221345452 (json 24.107221345452)  D -8.312143449825 (json -8.312143449825)  diff of medians -7.898247851717 (json -7.898247851717)  max |diff| 0.000e+00
V95 RF v1 T2 [below 10 mL]: no items in the table and no cell in tables.json: skipped
V95 RF v1 T2 [10 to 20 mL]: PASS  n 20 (json 20, scenes 19)  S 16.002566654167 (json 16.002566654167)  D -5.956789360843 (json -5.956789360843)  diff of medians -2.375328607439 (json -2.375328607439)  max |diff| 0.000e+00
MAIN's rows (aggregates only): items per cell S285_T0 1209, S285_T2 1208, D21_T0 66, D21_T2 66, V95_T2 381
cells compared 45; failures 0; eligible-column mismatches 0; RESULT PASS
independent check; items ['items_D21.csv']; tables tables.json; set D21; rows of the set in the item table 264; tolerance 1e-09
D21 RF v1 T0 [below 10 mL]: no items in the table and no cell in tables.json: skipped
D21 RF v1 T0 [10 to 20 mL]: PASS  n 4 (json 4, scenes 3)  S 24.795892607560 (json 24.795892607560)  D -10.601705922509 (json -10.601705922509)  diff of medians -11.165710845032 (json -11.165710845032)  max |diff| 0.000e+00
D21 RF v1 T2 [below 10 mL]: no items in the table and no cell in tables.json: skipped
D21 RF v1 T2 [10 to 20 mL]: PASS  n 4 (json 4, scenes 3)  S 17.071675601728 (json 17.071675601728)  D -9.966421495007 (json -9.966421495007)  diff of medians -13.625481681737 (json -13.625481681737)  max |diff| 0.000e+00
MAIN's rows (aggregates only): items per cell S285_T0 1209, S285_T2 1208, D21_T0 66, D21_T2 66, V95_T2 381
cells compared 30; failures 0; eligible-column mismatches 0; RESULT PASS
```

### 12.12 First delivery against final delivery

*Copied from `rf_first_vs_final.txt`.*

```
comparison of the cells of the first delivery (tables.json of commit 841331be) with the final delivery (tables.json of this directory)
cells of the first delivery compared: 6 (set, capture, condition, view); differences: 0
RF words (S285, T2 and T0) compared; differences so far: 0
RESULT IDENTICAL
```

### 12.13 Deviations and what is pending

- The first delivery (commit 841331be) was aggregated from a fetch of the cluster output that excluded the partial first C0 cell of the array that had just started, so that it holds RF on S285 and the D21 rehearsal only; its RF cells are the ones compared in 12.12. Its item tables carry a column with the food name of each item; the final delivery does not (MAIN's rule of 2026-12-04), and the files of the first delivery stay in the history of the branch.
- MAIN's C0 rows were not in git; the planner named the local file `ACD_items.csv` of the other session as the input. Its `recipe` column is empty, so the recipe stratum of a scene is our own record (`pre/scenes_sz.tsv` of the pre-flight; for D21 the sidecars of our cells). Only the columns named in the source line of 12.7 are read; the volumes are the raw columns (their policies floor at 1 mL and impute, neither is done here).
- The two small bins are the only bins printed in this section; the other bins, the slopes, the scan statistics and the rows of D21 are in `tables.md`. D21 has no item in the bin below 10 mL (see its cell tables).
- Reading of A8 item 1 applied: a DISAGREE flag withholds the premise only when it is on the premise cell (RF, recipe-v1 plates of S285, bin below 10 mL, that capture); flags elsewhere are printed in 12.10 and decide nothing.
- Pending: nothing that A6, A7, A8 or the planner's correction asks for is missing from the generated files. The commit of the first delivery (841331be), which still holds the food-name column in its item tables, is a matter for the push procedure, not for this study. If MAIN later commits its C0 rows, they can be passed with `--szp-rows` unchanged (the command is in `STATUS_SZ.md` of the scratch directory of the track).

