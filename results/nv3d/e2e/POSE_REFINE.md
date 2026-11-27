# Texture-free multi-view depth pose refinement (opt-in `run_meal --pose-refine`), 2026-11-10

Goal: NV-3D drifted median APE (13.2 %) to < 5 %, safely on every other benchmark. Code `pipeline/foodscan/pose_refine.py`, flag `--pose-refine` (default OFF, no default changed).
Raw outputs (36 MB, JSON only): `results/nv3d/e2e/pose_refine/raw/` (`vol/<cfg>` run_meal results, `pose/<cfg>` pose errors, `mf3d/`, `synth_*`). Cluster copy `$PROJ/resume_pose/`.
Reports: `pipeline/eval/pose_refine_report.py` (NV-3D), `pose_refine_report_sets.py` (MF3D, synth), harness `pose_refine_nv3d.py`, `pose_sensitivity.py`, sbatch `scripts/bouchet/pose_refine*.sbatch`.

## 0. Verdict (read this first)
- **Not < 5 %.** Final method (gated, defaults): NV-3D drifted n=99 median APE **5.94 %** (13.20 % without), dev half 5.65 %, **test half 7.91 %**; the GT-pose bound is 3.95 %. The test-half gain over the default has a CI that includes 0 (-3.69 [-10.22, +2.69] pp); over all 99 it does not (-7.26 [-11.71, -2.70]). Dev/test are one fixed split of one 99-scan set, and the dev result (5.65) did not carry to test (7.91): treat 5.9 +- 2 as the honest number.
- It removes the catastrophic tail (>50 % APE: 18 % -> 2 %; >20 %: 35 % -> 13 %; <5 %: 21 % -> 39 %) and is a strict no-op on the clean sets (NV-3D clean, MF3D: 0 % accepted, identical volumes).
- **It is not safe on real scans**: real scan 20261017_212836 is accepted (held-out gain 0.54) and goes 5.5 % -> 18.4 % (kiwi +0.3 -> +27 %). The held-out depth check cannot catch this (section 6). Synth v4: -3.6 pp, CI includes 0.
- What it fixes is vertical / tilt drift; **horizontal (in-plane) relative alignment is not improved** (6.0 mm RMS after vs 6.6 before). The decomposition (section 5) says horizontal translation is the dominant error and carving needs about 1 mm of it.

## 1. What existed and why it failed (from the repo; I re-ran only the 1000-match feature correction)
- Simulated drift (`synth.lidar.perturb_poses`, `eval/nv3d_drift.py`): world-frame SE(3) AR(1) random walk (trans step 1.5 mm, rot 0.1 deg/frame, momentum 0.6) plus 5 %/frame jumps of 5-10 mm, rescaled per scan to 4-21 mm translation RMS, all 6 DoF. GT poses are the `frames.jsonl` of `scans_d` (same noisy 2.8 mm depth, no drift); drifted is `scans_dd`. So pose error is measurable directly (`eval/pose_refine_nv3d.py`).
- `pose_correct.correct_poses` (per-view table plane: z, roll, pitch) + `feature_correct` (SIFT + depth, 3 DoF BA: yaw, x, y), gated at 1000 matches: applies to 7/99 drifted scans (single objects on a plain table, median 349 matches). The old plane-only fallback hurt (bias -7.9 -> -25.9 %): the plane step makes sigma_hat look perfect (2.8 mm) while in-plane drift is untouched, so the carve margin collapses.
- `depth_odometry` (frame-to-frame ICP, `align_in_plane`): built for ARKit runaway scans; table dominates, in-plane weak; not used by default.
- Margin / shell tuning (taper, cap): cannot reach 5 % (README sections of 2026-11-10): the scans are destroyed by misaligned views.
- Measured today, current feature correction, where it applies (7 % of scans): camera-centre error 4.5 -> 4.3 mm median, scene-point 6.1 -> 5.8 mm, rotation 0.88 -> 0.83 deg (`pose/feat`).

## 2. The bound
GT poses substituted (scans_d: same depth noise, true poses), same `--volume auto`, oracle names, GT masks, 99 closed-mesh scans: **median APE 3.95 %** (dev 3.97, test 3.83), signed -2.39, <5 %: 64 %, >20 %: 3 %, >50 %: 1 %. Drifted default reproduces 13.20 % / -7.90 (bit-identical to the recorded post-determinism-fix run). The 4.4 % "clean" number is on noise-free depth (`scans`).
Drift-free depth + drift-free poses (clean, 4.38 %) vs noisy depth + GT poses (3.95 %): the 2.8 mm depth noise itself costs nothing in the median here.

## 3. Method
All frames (<= 36 evenly spaced, the rest take the world-frame delta of the nearest one) are registered jointly, Gauss-Newton on per-frame world-frame (omega, tau) about the object centroid:
- Points: per frame, stride-4 grid of **9x9-window mean positions** of the depth map (averages the 2.8 mm pixel noise), normal = smallest eigenvector of the window covariance, rejected if the patch is not planar (thickness std > 4.5 mm).
- Data term: for every pair of views, both directions, nearest neighbour in 3D within a shrinking gate (20, 12, 8, 6 mm), point-to-plane residual with the target's normal, normals within 37 deg, Cauchy kernel (4 mm), points more than 4 mm above the RANSAC table plane get 3x weight (object + rim carry the in-plane information).
- Priors: consecutive frames' world-frame delta difference (sigma 4 mm / 0.4 deg per frame, the drift is a smooth walk), weak absolute prior (30 mm / 3 deg).
- **Self-check** (`refine_arrays`): 25 % of the view pairs (fixed hash) are held out of the fit; the fit on the other 75 % is evaluated on the held-out pairs (truncated point-to-plane RMS, 8 mm, normals gated): accept only if the whole-cloud residual drops >= 30 % and the object-point residual does not rise, and no frame moves > 5 cm / 8 deg. Otherwise the original poses come back (`mode: refused`). The accepted poses come from a second fit on all pairs. min_gain = 0.30 was set on the clean-NV-3D DEV half only (see section 6).
- Deterministic: no random draws besides the seeded plane fit; fixed folds; two full 105-scan runs are identical (0/105 volumes differ).
- Cost: 8-15 s per 26-frame scan, 30-40 s on 146-frame real scans (1 core).

## 4. Results

Split: dev if `crc32(key) % 2 == 0` else test (fixed, applied before any tuning); 58 / 41 scored scans (6 open-mesh scans excluded as before). All tuning (below) used dev only, and the same dev half for the one gate threshold; test was only looked at for reporting. Paired bootstrap, 10k resamples over scans, CI of the change in median APE (pp). "accepted" = the self-check kept the refinement.

### 4.1 Pose error (drifted NV-3D, GT = scans_d, rigid alignment of camera centres; scene point = least-squares intersection of the GT optical axes, i.e. the object)
| split | n | accepted | camera centre mm med / p90 | scene point mm med / p90 | rotation deg med | relative scene point (RMS about scan mean) mm med / p90 | relative vertical / horizontal mm med |
|---|---|---|---|---|---|---|---|
| dev, before -> after | 58 | 100 % | 4.3 / 11.0 -> 6.0 / 10.1 | 5.9 / 14.1 -> 5.3 / 9.6 | 0.85 -> 0.41 | 5.6 / 11.8 -> 6.2 / 8.6 | 3.0 / 4.8 -> 0.3 / 6.2 |
| test, before -> after | 41 | 98 % | 4.6 / 11.5 -> 5.5 / 10.5 | 6.6 / 14.8 -> 4.8 / 9.8 | 0.92 -> 0.46 | 6.9 / 11.9 -> 5.4 / 8.8 | 3.7 / 5.7 -> 0.3 / 5.4 |
| all | 99 | 99 % | 4.5 / 11.2 -> 5.8 / 10.2 | 6.1 / 14.5 -> 5.0 / 9.7 | 0.88 -> 0.43 | 6.6 / 11.9 -> 6.0 / 8.9 | 3.4 / 5.0 -> 0.3 / 6.0 |
| feature correction (current), all | 99 | 7 % | 4.5 / 11.2 -> 4.3 / 11.1 | 6.1 / 14.5 -> 5.8 / 14.5 | 0.88 -> 0.83 | - | - |
Reading: vertical error 3.4 -> 0.3 mm and rotation halved; horizontal relative error 5.0 -> 6.0 mm (no gain); camera-centre error median goes UP (4.5 -> 5.8 mm) because the poses are fitted to the depth, not to the camera centres. p90 improves in every column.

### 4.2 Volume, NV-3D drifted (oracle names + GT masks, `--volume auto`, default shell rule = 0.7 mm; refinement does not touch the shell switch)
| cfg | split | n | accepted | median APE | median signed | mean APE | <5 % | >20 % | >50 % | d median APE vs default [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|---|
| default (OFF) | all | 99 | - | 13.20 | -7.90 | 22.52 | 21 % | 35 % | 18 % | - |
| **pose-refine** | all | 99 | 99 % | **5.94** | +1.97 | 10.67 | 39 % | 13 % | 2 % | -7.26 [-11.71, -2.70] |
| pose-refine | dev | 58 | 100 % | 5.65 | +2.09 | 11.52 | 40 % | 16 % | 3 % | -9.88 [-15.08, -3.29] |
| pose-refine | **test** | 41 | 98 % | **7.91** | +1.94 | 9.48 | 39 % | 10 % | 0 % | -3.69 [-10.22, +2.69] |
| default, dev / test | | 58 / 41 | | 15.53 / 11.60 | -10.23 / -6.19 | 24.70 / 19.43 | 21 / 22 % | 38 / 32 % | 22 / 12 % | |
| GT poses (bound) | all | 99 | - | 3.95 | -2.39 | 6.18 | 64 % | 3 % | 1 % | -9.25 [-13.58, -5.62] |
| pose-refine, `--carve-shell-mm 0` | all | 99 | 99 % | 12.83 | +12.02 | 15.50 | 13 % | 29 % | 2 % | -0.37 [-5.32, +4.10] |
Carve shell: with the default rule the shell is 0.7 mm whenever the feature correction did not apply, i.e. always for `--pose-refine` alone, so "default" and `--carve-shell-mm 0.7` are the same run (checked: identical medians, 6.00 = 6.00 dev, in the intermediate gate version `f_dd` vs `f_dd_s07`). Shell 0 is clearly worse (+12 % bias): the refinement leaves a positive bias of about +2 % that the shell correction is calibrated for.

### 4.3 Untouched sets (default gate, refinement vs OFF)
| set | n | refine accepted | OFF median APE / signed | ON median APE / signed | d median APE [95 % CI] | worse / better by > 2 pp |
|---|---|---|---|---|---|---|
| NV-3D clean (noise-free depth, GT poses) | 99 | 0 % | 4.38 / -3.27 | 4.38 / -3.27 | +0.00 [0, 0] | 0 / 0 |
| NV-3D clean, test half | 41 | 0 % | 4.62 / -2.70 | 4.62 / -2.70 | 0 | 0 / 0 |
| MF3D held-out categories | 63 | 0 % | 4.86 / +0.96 | 4.86 / +0.96 | +0.00 [0, 0] | 0 / 0 |
| MF3D all (125) | 125 | 0 % | 4.07 / +0.66 | 4.07 / +0.66 | +0.00 [0, 0] | 0 / 0 |
| synth v4 fresh scenes (50 scenes, 176 items with gt > 1 mL, scene-clustered CI; accepted = scenes) | 176 | 96 % | 32.45 / -19.25 | 28.86 / -11.29 | -3.58 [-9.65, +0.87] | 50 / 77 |
| real 20261017_212836 (kiwi 90.5 / sweet potato 252 mL, mean abs err) | 2 items | accepted (gain 0.54) | 5.5 % (+0.3 / +10.6) | **18.4 % (+27.0 / +9.9)** | n/a | |
| real 20261017_213105 | 2 items | refused (gain 0.29) | 3.7 % (-4.1 / -3.3) | 3.6 % (-4.0 / -3.3) | n/a | |
The 213105 difference (3.7 vs 3.6) with the poses unchanged is run noise of the local pipeline (the refused path returns the original poses unchanged), not an effect. The 0 % clean/MF3D acceptance is partly by construction (threshold chosen on clean dev); MF3D and the untouched sets were not used to set it. The clean test-half gain distribution was printed next to the dev one when I chose 0.30, so its 0/41 is not a blind test, MF3D (0/125) is. Before the threshold was raised (min_gain 0.05 on the first design) the check accepted 33 % of clean NV-3D scans and 29 % of MF3D (held-out 4.86 -> 5.79, +0.93 [-0.43, +2.10]) and clean NV-3D regressed 4.38 -> 5.17 (+0.79 [+0.25, +2.17]) with >20 % APE going 4 -> 10 %: so the clean-pose guarantee comes from the 0.30 gain threshold, not from the held-out idea itself.

### 4.4 What did not help (volume median APE %, drifted NV-3D, before the final gate; the column says which split)
| variant | dev (58) | all (99) | note |
|---|---|---|---|
| default window-mean points (win 9, stride 4) = chosen | 5.54 | 5.75 | |
| win 7 / 5 / 11 | - | 6.13 / 6.53 / 9.34 | |
| win 9 with stride 3 / 2 | - | 7.13 / 7.53 | |
| w_obj 1 / 8 | 6.83 / 5.69 | - | |
| longer gate schedule | 6.40 | - | |
| sig_step 3 mm / 8 mm | 5.67 / 5.75 | - | plateau 5.5-6.8 |
| **raw-pixel points** (no window mean; much better pose error: relative scene point 6.0 -> 1.8 mm): stride 4 / stride 4 win 5 / stride 3 win 5 / stride 2 win 5 | 14.09 / 10.80 / 8.54 / 7.90 | - | pose error improves, **volume gets worse** |
| window-mean pass then a second raw pass | 5.54 | - | the second pass is refused by its own check |
| `--carve-shell-mm 0` | 12.5 | 12.8 | |
Pose error in mm is not a reliable predictor of carve volume: the raw-point variant has 3x lower relative horizontal error than the chosen one yet a 3x worse volume. I could not explain this (the carve margin, sigma_hat 2.85 mm, is identical in both). Unverified guess: carve error depends on pose-error structure (high- vs low-frequency along the orbit) and on a compensating bias, not on RMS.

## 5. What the remaining gap is made of
(a) Decomposition of the injected drift (oracle: keep one part of the REAL drift D_i = T_drift T_gt^-1 per frame, GT elsewhere; `pose_sensitivity.py decomp`, all 99 scans, default pipeline):
| drift part kept | median APE | median signed | >20 % |
|---|---|---|---|
| horizontal translation only | **27.30** | -26.41 | 60 % |
| vertical translation + tilt/roll only | 12.88 | +9.12 | 31 % |
| yaw only | 4.00 | -2.30 | 4 % |
| all (= drifted default) | 13.20 | -7.90 | 35 % |
| none (GT poses) | 3.95 | -2.39 | 3 % |
(b) How exact must poses be (GT poses + iid per-frame perturbation, default pipeline, all 99): horizontal 2 mm per axis -> 13.1 % (bias -12.9), 4 mm -> 29.9 %; vertical 1 / 2 mm -> 3.7 / 4.0 % (harmless); rotation 0.3 / 0.6 deg -> 7.6 / 8.7 %. So: the carve needs horizontal alignment to about 1 mm, vertical to 2 mm, rotation to < 0.3 deg. Refinement gets vertical to 0.3 mm and rotation to 0.4 deg, but horizontal relative error stays 5-6 mm in the median, which in isolation would give ~27 %. That the combined result is 5.9 % is not explained by these tables (the decomposition is not additive: all-parts 13.2 < horizontal-only 27.3).
(c) Items where even GT poses are bad (`gtpose` > 15 % APE) cannot be fixed by poses; see the worst list.

Worst 12 scans after refinement (f2_dd), APE %, vs default, GT poses (floor) and the pose error scene point mm before -> after:
| scan | GT mL | refined | default | GT poses | scene pt mm | reading from the data |
|---|---|---|---|---|---|---|
| id-97 french fry 6 g | 7.5 | -87.7 | -79.2 | -19.8 | 11.1 -> 8.5 | gain_obj 0.09: thin item; r0 (before the object-gain rule) -87.7 as well; 7.5 mL is 1-2 voxels thick |
| id-98 lobster 75 g | 93.8 | +72.8 | +80.1 | +60.5 | 7.2 -> 4.8 | intrinsic: GT poses already +60 % (hollow shell closed by the plane / fill), pose-independent |
| id-8 granola bar 1 g | 2.2 | -47.1 | +8.4 | -17.5 | 8.3 -> 4.9 | 2 mL; residual 4.9 mm > item height; GT floor already -17 % |
| id-13 beef strip 1 g | 1.2 | -42.6 | -27.0 | -33.1 | 5.6 -> 4.9 | 1.2 mL, GT floor -33 % |
| id-85 pork feet 116 g | 145 | +27.6 | +2.4 | +16.4 | 14.7 -> 10.3 | largest initial drift; 10 mm left; GT floor +16 |
| id-59 rib 98 g | 122.5 | +27.5 | +8.9 | +19.7 | 10.1 -> 2.8 | scene-pt fixed but still +27.5: over-estimate is intrinsic (GT +19.7), refinement adds 8 pp |
| id-12 carrot 9 g | 11.2 | -26.6 | -24.6 | -14.0 | 2.9 -> 7.6 | small item; refinement increased scene-point error 2.9 -> 7.6 mm (a case the self-check let through) |
| id-62 lasagna 390 g | 487.5 | +25.0 | +15.2 | +21.6 | 5.5 -> 2.1 | intrinsic over-estimate (GT +21.6) |
| id-64 shrimp salad roll 131 g | 163.8 | -23.7 | -64.2 | -4.8 | 9.7 -> 3.6 | pose error 3.6 mm left, carve erratic (default -64) |
| id-76 crispy pork rib 27 g | 33.7 | +22.1 | -10.8 | +5.5 | 8.2 -> 9.0 | pose error not reduced (9.0 mm), horizontal left |
| id-26 chicken leg 133 g | 126.7 | +22.1 | +0.6 | +12.2 | 4.9 -> 3.5 | intrinsic (GT +12.2) |
| id-100 steak 153 g | 191.2 | +22.0 | +17.0 | +18.0 | 7.3 -> 1.9 | intrinsic (GT +18), pose fixed |
Of the 12, 10 have a GT-pose error of 12-60 % (items tiny, hollow or concave: pose-independent, the pipeline floor); the two with a small floor are the pose-attributable failures (shrimp salad roll: -23.7 vs -4.8 with GT poses; crispy pork rib: +22.1 vs +5.5, scene-point error not reduced), and pork feet / rib / granola bar / carrot add 8-30 pp on top of their floor. The remaining gap to 5 % is therefore (i) horizontal alignment, (ii) the carve floor for tiny and concave items (GT poses leave 3 % of scans > 20 %), (iii) the test half being harder for the refinement.

## 6. The self-check and why it is not enough
- Gains by population (held-out whole-cloud residual gain): clean NV-3D accepted-without-threshold scans: p10/50/90 = 0.09 / 0.16 / 0.26 (these were the ones that regressed); drifted: 0.54 / 0.78 / 0.85 (dev: min 0.31, test min 0.17). Threshold 0.30 separates them on dev (clean dev: 0 accepted at 0.30, 7 at 0.20), costs 1 of 99 drifted scans, and generalises to the untouched clean test half (0/41) and MF3D (0/125), all of which have gains < 0.26.
- Real scans break the premise: 212836 has gain 0.54 (it looks like a drifted scan: sigma_hat 5.45 mm -> 2.37 after refinement, i.e. the table gets flat) but volume worsens: fused object envelope +17-18 % (116 -> 136 mL, 280 -> 330 mL), kiwi +0.3 -> +27 %. The refinement moves frames smoothly by up to 12 mm (vertical -7.6 -> +10 mm across the orbit, 1.9 deg median rotation). Stronger priors (absolute sigma 4 mm or 10 mm), object weight 1, or raw points all stay at 17-19 % on this scan. Unverified explanations: (1) real LiDAR depth has view-dependent bias, so depth-to-depth registration moves cameras to absorb it; (2) the SAM masks are in RGB space and the depth-refined poses no longer agree with them. The existing SIFT correction fires on both real scans (35k matches) and is mild (GATED+0.7: 7.6 % / 2.1 %); combining its matches as extra constraints in this solver is the obvious next step and is NOT done.
- Two real scans are n=4 items; this is a warning, not an estimate.

## 7. Not done / next
- Silhouette (visual-hull) consistency term using the instance masks: a horizontal constraint at RGB resolution (0.4 mm/px at 0.35 m, versus 1.6 mm per depth pixel), the one place a < 1 mm horizontal alignment could come from. Masks are only available after fusion in `run_meal`, so this needs an ordering change. Not attempted.
- SIFT matches as soft constraints inside the solver (for the real scans); colour not used at all.
- Carve margin from the refined residual instead of sigma_hat (the margin still collapses to 2.85 mm for every refined scan).
- MF3D / NV-3D clean were not stress-tested with injected drift on MF3D scans (only NV-3D drifted and synth v4 carry drift).
- Held-out generalisation of the dev/test difference (5.65 vs 7.91) needs more drifted scans than the 99 we have.

## 8. Reproduce
`CFG=f2_dd EXTRA="--pose-refine" NSHARDS=8 sbatch --array=0-7 scripts/bouchet/pose_refine_vol.sbatch` (NV-3D drifted volume; `SC=` another scans root for clean / GT poses), `scripts/bouchet/pose_refine.sbatch` (pose error), `pose_refine_mf3d.sbatch`, `pose_refine_synth.sbatch` (COND=off|on_*). Tables: `python -m eval.pose_refine_report RAW GT --vol base,f2_dd --pose f2_pose`, `eval.pose_refine_report_sets`. Local: `run_meal --pose-refine` (kwargs via `--pose-refine-kw '{"win":9}'`). Tests: `tests/test_pose_refine.py` (recovers a known walk on a ray-cast scene: camera-centre error 5.3 -> 2.8 mm; refuses and returns the exact poses when they are already correct; refuses when the gain is unreachable; deterministic). Cluster jobs: pilot 32867809; baselines 32868144 (default), 32868156 (GT poses), 32868157 (first refine), 32868158-9 (pose error); tuning 32868757-61, 32869486-90, 32869533-35, 32870927-32, 32871581-84, 32871615-17, 32873658-63, 32875132-37; sensitivity 32873627-28, 32873644-47; synth off 32875235; gate-0.05 sets 32876654-59; final f/f2 sets 32877827-33, 32878765-70; decomposition 32879078-81.

---

# 2026-11-11: silhouette term, object-region acceptance, diagnosis of the real-scan failure

Cluster copy `$PROJ/resume_pose2/` (own copy; `resume_pose/` untouched). Code: `pipeline/foodscan/pose_refine.py` (`food_masks` :67, `_mask_view` :78, `_sil_eval` :161, `_sil_metric` :186, silhouette block in `_solve` :197+, `rule="object"` accept test in `refine_arrays` :271+, `mask_consistency` :368), `run_meal.py` :84 (`--pose-refine-kw '{"use_masks":true,...}'` loads the food masks before fusion), `eval/posecorr_split_run.py` :110, harness `eval/pose_refine_nv3d.py` (`--masks-sub gt/masks --consistency`), diagnostics `eval/pose_refine_diag.py`, tables `eval/pose_refine2_report.py`, tests `tests/test_pose_refine.py` (3 new), sbatch `scripts/bouchet/pose_refine2*.sbatch`, `mf3d_drift_gen.sbatch`, `pose_refine2_submit_vol.sh`. Defaults unchanged (`w_sil=0`, `rule="depth"`, window-mean points; re-run of the old default on dev reproduces f2_dd bit-for-bit, 5.65 = 5.65). Suite: `cd pipeline && python -m pytest tests -q` -> **234 passed, 22 skipped**.

## 9. Verdict
- **New best setting (opt-in): raw-pixel points (`raw=True, stride=2, win=5`), silhouette term `w_sil=1`, object-point weight `w_obj=1`, `rule="object"`.** NV-3D drifted **test half 6.45 %** (depth-only 7.91, default 11.60, GT-pose bound 3.83), all 99: 5.58 % (5.94 / 13.20 / 3.95). MF3D held-out **with injected drift** (second, independent drifted set, evaluated once): **5.18 %** (default 10.33, depth-only 7.44, GT-pose bound 4.86); all 125: 4.20 (10.14 / 7.56 / 4.07). **Still not < 5 % on NV-3D**; MF3D-drift held-out is 0.2 pp above 5.
- Clean sets are untouched: 0 % accepted on NV-3D clean (0/105 scored 99, 4.38 -> 4.38) and MF3D (0/125, held-out 4.86 -> 4.86, all 4.07 -> 4.07). The acceptance check is now much cleaner than before (clean gains <= 0.03, drifted p10 0.23, section 9.4).
- **Real scans: NOT fixed and not detectable by any held-out depth or silhouette check.** Both real scans are accepted and both get worse (kiwi +25 %, +18 %, sweet potato +9 %, +13 %; mean abs error 5.5 -> 17.1 % and 3.7 -> 15.2 %). Root cause analysed in 9.1: the refined poses are the CONSISTENT ones; the ARKit poses are not; the default's good real result is a cancellation.
- The silhouette term does what it was meant to (horizontal relative error 6.2 -> 1.3 mm, hull-violation share = GT level) but its effect on the volume MEDIAN is nil; it removes the tail (mean APE 15.3 -> 11.0, >50 % APE 12 -> 5 %). On window-mean points it makes the median worse (see 9.3).

## 9.1 Diagnosis: real scan 20261017_212836 (and 213105)
Method: compared poses before/after, reprojected masks and depth across views, split the pose change by DoF and re-ran `run_meal` with the DoF subsets of the refinement applied (scratch dirs, nothing under `data/`). Evidence (all local, 1 core):
1. **The held-out check is not table-dominated; it is simply right about the poses.** gain_all 0.54, gain_obj (object points, > 4 mm above the table) 0.59, food-point residual 4.6 -> 2.1 mm, 228k object points in the held-out pairs. Mask reprojection IoU (food depth pixels of 12 source views splatted into 24 target views, same pairs for both pose sets): **0.72 -> 0.84** (precision 0.72 -> 0.84, recall 1.00). Held-out silhouette residual 0.88 -> 0.16 mm, share of food points outside another view's mask 6.0 % -> 1.0 %. Every consistency measure says the refined poses are better, so a check of this type cannot refuse them.
2. **ARKit poses are not "already good" here.** Mask-only visual hull of the kiwi (voxels inside the kiwi's mask in 97 % of the 146 views; no depth involved): ARKit poses give footprint **23.3 cm2**, which is SMALLER than the kiwi's own top-view silhouette (28.9 cm2, sum of (z/f)2 over the mask pixels of the 18 frames within 20 deg of vertical, pose-free). A hull cannot be smaller than the object it bounds, so the ARKit poses erode it by >= 20 %. Refined poses: 29.9 cm2 (>= 28.9, consistent). So the default's +0.3 % on the kiwi is a cancellation between this erosion (and the carve margin 5.45 mm taken from the table residual) and everything that over-estimates; it was never evidence of good poses.
3. **What the refinement changes (212836, 33 views):** camera centres 8.6 mm median (vertical 5.8 median / 10.4 max, horizontal 6.3 median / 9.5 max), yaw 1.2 deg median, tilt 1.0 deg; the vertical shift swings -7.6 .. +9.9 mm along the orbit (a real, slow vertical wobble). Mean radial shift (breathing) only +1.2 mm, common horizontal shift 5 mm (irrelevant).
4. **DoF subsets through `run_meal`** (kiwi / sweet potato volume, GT 90.5 / 252 mL; default 90.8 / 278.7; full refinement 114.9 / 277.1; carve sigma_hat in brackets): vertical only 87.7 / 229.8 (4.3 mm); horizontal only 111.5 / 274.5 (5.5); rotation only 104.4 / 264.3 (**8.4 mm**); vertical+rotation 98.4 / 245.7 (2.4); vertical+horizontal 93.7 / 244.5 (4.4). The volume is not a function of any single DoF and the carve margin (= sigma_hat from the table residual) jumps between 2.4 and 8.4 mm.
5. **The carve is on the other side of the calibration.** Same ARKit poses with the margin forced to the refined value (2.37 mm): kiwi 73.2 mL (-19 %); refined poses with the margin forced to the ARKit value (5.45 mm): 129.8 mL. At identical margin the refined poses give a much larger object (73 -> 115 mL at 2.37 mm; the mesh envelope 116.5 -> 135.7 mL, footprint 29.8 -> 33.8 cm2). The pose-free kiwi silhouette is 28.9 cm2: the refined fused footprint is 14-17 % larger than the mask, the ARKit one 3 % larger. With the poses now consistent with the masks, the excess is in the depth geometry (LiDAR 256x192 edge bleed of about 1-2 depth pixels, i.e. 1.4-2.8 mm per side, is the right size: 4 cm2 on a 19 cm perimeter = 2.2 mm), which the shell correction (0.7 mm, calibrated on synthetic depth without bleed) does not know about. I could NOT isolate the edge bleed directly (my raised-pixel area check within 4 cm of the kiwi also catches the neighbouring sweet potato), so that last step is a hypothesis; steps 1, 2 and 5 are measured.
6. Same behaviour on the second scan 213105 (same meal, kiwi 90.5 / sweet potato 252 mL): default 86.8 / 243.6 (-4.1 / -3.3 %); window-mean refinement forced 106.1 / 283.0; new setting accepted (gain_food 0.32) 106.4 / 284.1 (+17.6 / +12.7 %). Two scans of one meal, GT = mass / handbook density (kiwi density 1.05 is itself uncertain by ~5 %), so this is a warning, not an estimate; but both scans move the same way by 10-25 %.
**Root cause (real scans): partly verified, partly unresolved.** Verified: the failure is not a solver or acceptance bug (consistent poses are accepted for the right reason), not table tilt / non-planarity, not in-plane rolling of the kiwi (rotation-only/vertical-only do not reproduce it and the horizontal-only variant already gives +23 %), and the ARKit result is a cancellation. Unverified: that LiDAR edge bleed / the carve shell calibration is what makes aligned real data come out 10-25 % large. Nothing in this repo has real data with measured volumes AND good poses, so the downstream carve cannot be calibrated on real depth.

## 9.2 "Better pose mm, worse volume" (raw vs window points): explained
Measured breathing error (scene point error along each view's horizontal viewing direction, NV-3D drifted dev, mm): before -0.1; **window-mean points (default 9x9, stride 4): -5.65 median (p10 -7.6, p90 -1.2)**; raw points: +0.27; final setting: -0.25. The window-mean refinement pulls the content of every view about 5.7 mm toward its own camera (a systematic orbit-radius error, not noise; the 9x9 window of 14 mm on convex surfaces is the obvious source, not tested), i.e. it inflates the object in every direction. Its volume bias is +2.1 %; raw points have a ~0 mm radial error, 3x lower horizontal error and a bias of -6 .. -13 %; GT poses -2.6 %. So the window variant's good median came from this inflation cancelling the carve's erosion, and the raw variants looked bad because they remove the inflation and with it the cancellation (they then lose to the remaining rotation error, 0.4 deg = 7-8 % in the perturbation table of section 5). Sensitivity table of section 5 is consistent: horizontal drift alone -26 % bias, vertical + tilt alone +9 %. The new setting has no inflation (-0.25 mm) and reaches the GT-pose bias (-2.85 vs -2.63 on dev), which is why its median approaches the GT-pose bound. Pose error in mm is a poor predictor of volume unless the SIGNED structure (breathing) is looked at. This explains the benchmark puzzle only; on the real scan the camera-centre radial shift of the window-mean refinement was +1.2 mm (a different measure: camera centres about the food centroid, no GT), so I did not find the same inflation there.

## 9.3 Method and ablation (NV-3D drifted DEV, 58 scored scans; all runs forced-accept unless a rule is named; tuned on dev only)
Silhouette term: for every pair of views and both directions, the food points (mask-labelled depth points, mask eroded 3 px) of view a are projected with the current poses into view b; the residual is max(outside distance to b's food mask - 1.5 mm, 0) (distance transform of the mask, in metres at the point's depth, one-sided like the carve), robust kernel 3 mm, weight w_sil / (1.5 mm)^2, Jacobian on both poses (finite-difference checked in the test). Same pair folds as the depth term. Self-check with masks (`rule="object"`): on the held-out pairs, food-point depth residual gain >= 0.10, silhouette residual gain >= 0.0 and whole-cloud gain >= 0.03; moves <= 5 cm / 8 deg as before. Thresholds were set on the clean NV-3D + MF3D DEV halves with raw points (clean: gain_all <= 0.00, gain_food <= 0.03; drifted dev: gain_food p10 0.23, 3 of 61 scans below 0.10 = small items refused). The silhouette gain itself is a ratio of two near-zero numbers on clean data (range -26 .. +0.35) and is not discriminative; the object depth gain is. Deterministic (fixed folds, no random draws).
| variant (dev) | accepted | median APE | median signed | mean APE | >50 % | hull violations / horizontal mm / rot deg |
|---|---|---|---|---|---|---|
| default | - | 15.53 | -10.23 | 24.70 | 22 % | 12.0 % / 5.0 / 0.81 |
| depth-only (window 9, stride 4, w_obj 3) = section 4 | 100 % | 5.65 | +2.09 | 11.52 | 3 % | 9.3 % / 6.2 / 0.52 |
| window + silhouette w 1 / w 4 | 100 % / 98 % | 8.32 / 8.42 | +4.97 / +4.43 | 11.25 / 12.20 | 2 % / 3 % | - / (6.2 -> 5.5) |
| window + silhouette w 1, rule "object" | 66 % | 10.05 | -0.00 | 14.03 | 3 % | - |
| raw s2 w5, w_obj 3, depth-only (old run) | 100 % | 7.90 | -6.25 | 15.48 | 9 % | 2.8 % / 1.5 / 0.42 |
| raw s2 w5, w_obj 3 + silhouette w 1 | 100 % | 8.16 | -6.00 | 14.46 | 7 % | 2.5 % / 1.2 / 0.39 |
| raw s2 w5, **w_obj 1**, no silhouette | 100 % | 4.82 | -3.24 | 15.27 | 12 % | 3.4 % / 2.6 / 0.41 |
| **raw s2 w5, w_obj 1, silhouette w 1** (chosen) | 100 % | 4.87 | -2.85 | 11.01 | 5 % | **1.9 % (GT 1.9 %)** / 1.3 / 0.41 |
| raw s2 w5, w_obj 1, silhouette w 4 | 100 % | 5.56 | -4.37 | 10.95 | 7 % | 2.1 % / 1.1 / 0.41 |
| GT poses | - | 3.97 | -2.63 | 6.61 | 2 % | 1.9 % / 0 / 0 |
Also tried and dropped: horizontal-only absolute prior (sigma 4 / 8 mm; the 8 mm prior leaves depth-only horizontal error unchanged at 6.2 mm: the data term outweighs it, `sig_abs_h` stays as an unused option), tighter rotation step prior 0.15 deg (no change: 0.36 vs 0.39 deg). Per-scan, the old window-mean horizontal error is independent of the initial one (corr 0.0-0.2) and worst on small items (chicken strips, steak pieces, sushi rolls: 2.5 -> 7-8 mm); the silhouette term fixes exactly that.

## 9.4 Results with the final setting (evaluated once; poses `raw s2 w5, w_sil 1, w_obj 1, rule object`; oracle names + GT masks, `--volume auto`, default shell rule)
Pose error, NV-3D drifted (relative to the scan mean of the scene-point error vectors; median / p90 over scans; "accepted" = refinement kept):
| split | | vertical mm | horizontal mm | rotation deg (median of frames) |
|---|---|---|---|---|
| dev (58) | before | 3.0 / 6.6 | 4.8 / 8.9 | 0.80 / 1.87 |
| | depth-only (100 %) | 0.3 / 0.7 | 6.2 / 8.6 | 0.44 / 0.80 |
| | **new (95 %)** | **0.2 / 0.4** | **1.3 / 3.2** | **0.35 / 0.60** |
| test (41) | before | 3.7 / 6.9 | 5.7 / 10.6 | 0.98 / 1.77 |
| | depth-only (98 %) | 0.3 / 0.6 | 5.4 / 8.7 | 0.48 / 0.91 |
| | **new (98 %)** | **0.2 / 0.3** | **1.5 / 3.0** | **0.31 / 0.73** |
| all (99) | before | 3.4 / 6.8 | 5.0 / 10.4 | 0.89 / 1.86 |
| | depth-only (99 %) | 0.3 / 0.7 | 6.0 / 8.8 | 0.46 / 0.83 |
| | **new (96 %)** | **0.2 / 0.3** | **1.3 / 3.1** | **0.34 / 0.72** |
Volume (median APE %, median signed %, mean APE, tail fractions; d = change of median APE in pp, paired bootstrap 10k over scans [95 % CI]):
| set | cfg | n | accepted | median APE | signed | mean APE | <5 % | >20 % | >50 % | d vs default | d vs depth-only |
|---|---|---|---|---|---|---|---|---|---|---|---|
| NV-3D drifted dev | default | 58 | - | 15.53 | -10.23 | 24.70 | 21 % | 38 % | 22 % | - | |
| | depth-only | 58 | 100 % | 5.65 | +2.09 | 11.52 | 40 % | 16 % | 3 % | -9.88 [-15.08, -3.29] | - |
| | **new** | 58 | 95 % | 5.23 | -2.85 | 9.91 | 47 % | 14 % | 3 % | -10.30 [-15.12, -4.47] | -0.41 [-2.83, +1.43] |
| | GT poses | 58 | - | 3.97 | -2.63 | 6.61 | 62 % | 3 % | 2 % | | |
| **NV-3D drifted TEST (held out)** | default | 41 | - | 11.60 | -6.19 | 19.43 | 22 % | 32 % | 12 % | - | |
| | depth-only | 41 | 98 % | 7.91 | +1.94 | 9.48 | 39 % | 10 % | 0 % | -3.69 [-10.22, +2.69] | - |
| | **new** | 41 | 98 % | **6.45** | -2.89 | 8.59 | 44 % | 7 % | 0 % | **-5.15 [-10.51, -0.26]** | -1.46 [-6.13, +2.65] |
| | GT poses | 41 | - | 3.83 | -1.97 | 5.56 | 66 % | 2 % | 0 % | | |
| NV-3D drifted all | default | 99 | - | 13.20 | -7.90 | 22.52 | 21 % | 35 % | 18 % | - | |
| | depth-only | 99 | 99 % | 5.94 | +1.97 | 10.67 | 39 % | 13 % | 2 % | -7.26 [-11.71, -2.70] | - |
| | **new** | 99 | 96 % | 5.58 | -2.89 | 9.36 | 45 % | 11 % | 2 % | -7.62 [-11.97, -4.09] | -0.36 [-2.94, +1.27] |
| | GT poses | 99 | - | 3.95 | -2.39 | 6.18 | 64 % | 3 % | 1 % | | |
| NV-3D clean | OFF | 99 | - | 4.38 | -3.27 | 6.34 | 59 % | 4 % | 1 % | - | |
| | **new** | 99 | **0 %** | 4.38 | -3.27 | 6.34 | 59 % | 4 % | 1 % | +0.00 [0, 0] | |
| MF3D held-out (clean) | OFF | 63 | - | 4.86 | +0.96 | 9.14 | 51 % | 17 % | 2 % | - | |
| | **new** | 63 | **0 %** | 4.86 | +0.96 | 9.14 | 51 % | 17 % | 2 % | +0.00 [0, 0] | |
| MF3D all (clean) | OFF / new | 125 | 0 % | 4.07 / 4.07 | +0.66 | 9.37 | 58 % | 14 % | 2 % | +0.00 | |
| **MF3D held-out WITH drift** (4-21 mm, same generator, seed crc32(key)) | default | 63 | - | 10.33 | -0.06 | 15.83 | 27 % | 37 % | 3 % | - | |
| | depth-only | 63 | 97 % | 7.44 | +4.07 | 14.42 | 41 % | 24 % | 3 % | -2.89 [-11.59, +2.68] | - |
| | **new** | 63 | 100 % | **5.18** | +0.70 | 11.14 | 49 % | 17 % | 3 % | **-5.16 [-14.03, -1.89]** | -2.27 [-7.60, +0.29] |
| | GT poses (clean MF3D) | 63 | - | 4.86 | +0.96 | 9.14 | 51 % | 17 % | 2 % | | |
| MF3D all, with drift | default | 125 | - | 10.14 | -0.77 | 16.02 | 29 % | 32 % | 4 % | - | |
| | depth-only | 125 | 98 % | 7.56 | +4.07 | 14.17 | 41 % | 21 % | 3 % | -2.58 [-5.68, +1.39] | - |
| | **new** | 125 | 100 % | **4.20** | +0.53 | 10.35 | 57 % | 14 % | 3 % | **-5.94 [-8.35, -2.93]** | **-3.36 [-5.91, -1.16]** |
| | GT poses (clean MF3D) | 125 | - | 4.07 | +0.66 | 9.37 | 58 % | 14 % | 2 % | | |
| synth v4 (50 scenes, 175 items with gt > 1 mL, scene-clustered CI; accepted = items' scenes) | default | 175 | - | 32.41 | -18.51 | 113.36 | | | 33 % | - | |
| | depth-only | 175 | 93 % | 28.86 | -11.02 | 106.01 | | | 29 % | -3.55 [-9.61, +0.83] | - |
| | **new** | 175 | 96 % | 29.21 | -14.56 | 110.41 | | | 30 % | -3.20 [-9.77, +0.48] | +0.35 [-4.24, +3.75] |
Real scans, local, same `--names` run as the earlier numbers; GT = `data/demo_truth.json` (kiwi 90.5 mL, sweet potato 252 mL, handbook density, not measured volume; 4 items):
| scan | cfg | kiwi mL (err) | sweet potato mL (err) | mean abs err | refine |
|---|---|---|---|---|---|
| 20261017_212836 | default | 90.8 (+0.3 %) | 278.7 (+10.6 %) | 5.5 % | - |
| | depth-only (section 4) | 114.9 (+27.0 %) | 277.1 (+10.0 %) | 18.4 % | accepted, gain 0.54 |
| | **new** | 113.0 (+24.9 %) | 275.8 (+9.4 %) | **17.1 %** | **accepted** (gain_food 0.54, gain_sil 0.80) |
| 20261017_213105 | default | 86.8 (-4.1 %) | 243.6 (-3.3 %) | 3.7 % | - |
| | window-mean, forced | 106.1 (+17.2 %) | 283.0 (+12.3 %) | 14.8 % | (refused by the 0.30 gate) |
| | **new** | 106.4 (+17.6 %) | 284.1 (+12.7 %) | **15.2 %** | **accepted** (gain_food 0.32) |
Worst NV-3D drifted scans after the new method (APE %, GT-pose floor in the last column): lobster 93.8 mL +56 (GT poses +61, intrinsic), beef strip 1.2 mL -56 (-33), french fry 7.5 mL -44 (-20), chicken strip 11.4 mL -43 (-7), beef strip 11.3 mL -39 (-1), sushi rolls 25-27 mL -36 / -36 / -31 (-7 / -5 / -4), corn 80 mL -29 (-3), granola bar 60 mL -22 (-6), chicken wing +21 (+3), lasagna +20 (+22). 11 scans > 20 %, **8 of them are pose-attributable** (GT-pose error < 10 %): small flat items (salad strips, sushi rolls, corn, granola bar). Depth-only did better on those (+11, -5, -6, -3, -0.2 %) because of the window-mean inflation of 9.2; the honest poses leave a residual 1.3 mm / 0.34 deg that erodes 25 mL objects by 30-40 % (the carve needs ~1 mm horizontal and < 0.3 deg). That residual is the remaining gap.

## 9.5 Recommendation: keep `--pose-refine` opt-in; do not turn it on by default
Evidence for: on simulated drift (two independent sets, the second never tuned on) it removes most of the drift error (NV-3D test 11.60 -> 6.45, CI vs default excludes 0; MF3D held-out 10.33 -> 5.18, within 0.3 pp of the GT-pose bound; MF3D all 10.14 -> 4.20 vs bound 4.07), horizontal pose error is now 1.3 mm (was 5-6), and the acceptance check is clean: 0 / 105 + 0 / 125 clean scans accepted (clean gains <= 0.03 vs drifted p10 0.23), deterministic, 15-45 s per scan.
Evidence against: (1) **both real scans are accepted and get 10-25 % worse** (mean abs error 5.5 -> 17.1 %, 3.7 -> 15.2 %); no consistency check (held-out depth, object depth, silhouette, mask IoU) can refuse them because the refined poses ARE more consistent than ARKit's (9.1). So no acceptance rule of this family is a safe default on real data. (2) It does not beat depth-only with confidence on NV-3D (-1.46 [-6.13, +2.65] test) and synth (+0.35 [-4.24, +3.75]); only on MF3D all (125) the gain over depth-only is significant. (3) Not < 5 % on NV-3D (test 6.45, bound 3.83) nor synth v4 (29 %). (4) Tails: >20 % APE 11 % of NV-3D scans, small flat items break at the 1 mm level. (5) Evidence on real data is 2 scans of one meal with handbook-density GT.
Rule under which it would be safe to enable by default (not implemented, needs data): real scans with measured volumes (or at least GT poses from a rig) to re-calibrate the carve margin and shell for aligned real depth, then re-run section 9.4 on real data. Until then: leave default OFF; if a user turns it on, use `--pose-refine --pose-refine-kw '{"use_masks":true,"raw":true,"stride":2,"win":5,"w_sil":1,"w_obj":1.0,"rule":"object"}'` and only for scans from simulated / rendered data.

## 9.6 Not done
- SIFT soft constraints inside the solver (not cheap: the 35k-match real scans are exactly the ones where the depth poses were already consistent; not attempted).
- Direct measurement of LiDAR edge bleed / carve shell calibration on real depth (9.1 step 5 is a hypothesis); a real-data volume benchmark with measured volumes.
- Carve margin from the refined residual (sigma_hat still 2.3-2.4 mm for refined real scans, 2.9 mm on NV-3D) and a shell calibrated per pose-quality regime: the obvious next lever for the 8 pose-attributable failures (small items).
- The `sig_abs_h` horizontal prior, silhouette weights beyond {0, 1, 4} and a two-sided hull term were not explored; dev has now been used for ~15 variants, so any further tuning needs a new split.
- Why the window-mean points inflate by 5.7 mm (hypothesis: 9x9 window on convex surfaces) was not tested.

## 9.7 Jobs and reproduce
Cluster jobs (`resume_pose2/`): pose pilots 32880468, 32880781-3 (w_sil 0/1/4 forced), clean / MF3D gains 32881004-5, 32883884-7, 32887844/6/7; first dev volumes 32881600-3 (earlier 32881072-5 and 32881924-5 failed on missing data symlinks / keys with spaces and were re-run), MF3D drift generation 32881003, MF3D drift default / depth-only 32882508-9; consistency + ablation 32881806/14/15, 32882628-31, 32885903-5, 32887834-7, 32887847, breathing 32895644-6, horizontal prior 32881720/29/30; **final (once, final setting)**: NV-3D drifted 32889666, NV-3D clean 32889667, MF3D clean 32889668, MF3D drift 32889669, synth v4 32889670, pose error 32890405.
Reproduce a volume run: `./pose_refine2_submit_vol.sh CFG KEYSFILE SCANSROOT "--pose-refine --pose-refine-kw {\"use_masks\":true,\"raw\":true,\"stride\":2,\"win\":5,\"w_sil\":1,\"w_obj\":1.0,\"rule\":\"object\"}"` (from `resume_pose2/`, comma-separated key files). Tables: `python -m eval.pose_refine2_report nv3d|mf3d|synth ...` (docstring), diagnostics `python -m eval.pose_refine_diag SCAN MASKS --force --kw '{"use_masks":true,...}'`. Raw summaries stay on the cluster (`resume_pose2/out/{pose,vol,synth_on_F}`).

# 2026-11-11 Runtime: making the default-on refinement fast without changing results

## R.1 Profile (committed code 5429157b, default kwargs)
Real scan 20261017_212836 (laptop, 1 core, 33 views, 528 pairs, 24 solver iterations = 12 held-out fit + 12 final): 158 s refine (cProfile 159 s).
Line-level split (instrumented copy, 185 s with timer overhead): `cKDTree.query` 123 s (66%; 256 M query points, 65% match), gather/filter of matches 26 s (14%),
normal-equation matmuls 18 s (10%), silhouette term 7 s (4%), the 4 held-out residual passes 7 s (4%), tree builds 1.6 s, `_prepare` 1 s, plane fit 1.7 s,
Python loops over pairs / the 36x6 prior loops < 0.1 s. Benchmark scans (cluster, 26 views): query 60%, gather 14%, blocks 12%, silhouette 8%, residual passes 3.5%.
Always 12 iterations per solve (the 2e-5 step test never fires). The final fit costs 57% of a run and was paid even when the held-out gains refuse.
Stage split now (benchmark nvd, 1 thread): held-out fit 15.5 s, acceptance check 0.8 s, final fit 20.5 s.

## R.2 Tier 1 (exact) changes, `pipeline/foodscan/pose_refine.py`
- `_nn_groups` (~l.150): one batched, optionally threaded (`workers`, default 2) query per target tree instead of 2 per pair; per-point results unchanged, per-pair blocks summed in the original order.
- `_trees`: leafsize 32 (faster queries, same nearest neighbour). `_match` / `_pair_block` (~l.255-285): index-based gather of [pos|normal] rows, `_cross` instead of `np.cross`, contiguous inputs.
- `_residual_metrics` (~l.168): one NN pass yields the table/height and food residuals (was 4 passes, now 2); `_residual_metric` kept as a wrapper.
- `refine_arrays`: the final fit is skipped when the held-out gains already refuse (`info["final_solve"]="skipped"`; refused scans return P0 either way; `force=True` still runs it);
  `info["timing"]` = fit_solve_s / check_s / final_solve_s; the `fit` pair list uses one set instead of `set(hold)` per element.

Exactness evidence: refined poses, gains and acceptance bit-identical (max |dT| 0.0, all info floats equal) on 5 synthetic cases, both real scans (laptop), and 40 benchmark scans
(20 NV-3D drifted, 10 NV-3D clean, 10 MF3D held-out drifted; cluster jobs 32978063-5 golden, 32981384-90 new). Full run_meal through the real pipeline, new code vs the stored reference outputs of resume_final (F config)
and verify2 (noisy sets), jobs 32982061-64, 32982785, 32982793: volumes identical in every scan on NV-3D drifted 99 / test 41, NV-3D clean 99, MF3D held-out 63, MF3D drift held-out 63,
5 mm-noise + drift NV-3D 99 and MF3D 63 (0 volumes changed); accept counts identical (95/95, 63/63, 88/88, 56/56); medians 4.2093 / 4.8077 / 2.1735 / 3.3685 / 4.4141 / 8.4814 / 8.0322 unchanged.
Both real scans, full run_meal: all 4 item volumes identical to the last digit (kiwi 100.90745859323283, sweet potato 259.4105219049372, 248.63332837025433, 90.31086017979459).

## R.3 Tier 2 (approximate): all stay OPT-IN
New kwargs (defaults = exact): `solve_stride`, `iters_per_gate`, `step_tol`, `reuse_corr`, `fit_kw`, `warm_final`. Full-set run_meal vs exact (median APE; delta with paired-bootstrap CI; max per-scan change in signed %; accept flips):

| variant | NV-3D drifted 99 | MF3D drift 63 | NV-3D clean 99 | MF3D held-out 63 | NV-3D 5mm+drift 99 | MF3D 5mm+drift 63 |
|---|---|---|---|---|---|---|
| exact | 4.209 | 4.414 | 2.174 | 3.369 | 8.481 | 8.032 |
| warm_final=2 | 4.041 (-0.17, CI -0.98..+0.49; max 15.6; 0 flips) | 3.986 (-0.43; max 8.3) | same, 0 flips | same | 9.462 (+0.98; max 10.5; 0 flips) | 7.292 (-0.74; max 9.3) |
| iters_per_gate=2 | 4.723 (+0.51; 2 flips) | 5.724 (+1.31; max 54) | same | same | 9.462 (4 flips) | 7.959 (1 flip) |
| reuse_corr + warm_final=2 | 5.186 (+0.98; 2 flips) | 5.195 (+0.78; max 15) | same | same | 9.462 (8 flips) | 7.795 (3 flips) |
| solve_stride=2 + reuse_corr + warm_final=2 | 5.252 (+1.04, CI +0.18..+3.24; 2 flips) | 5.758 (+1.34) | same | same | 9.462 (8 flips) | 9.902 (+1.87; 4 flips) |

Jobs 32982872-83, 32983671-2, 32992355-66. Clean sets: no change and no flips for any variant (refused scans never use the solver output). Every approximation moves drifted-scan volumes by more than the +-0.1 pp bar
(even warm_final alone, whose medians move -0.17 / -0.43 pp with per-scan changes up to 15%), so none is a default; subsampling and stale matches are also the wrong direction for the noise-robustness work.
Refine time of a drifted benchmark scan, cluster, 1 thread: exact 39 s, warm_final 25, reuse+warm 16, stride2+reuse+warm 10 (job 32982989).

## R.4 Before / after
| | before | after (exact, default) | opt-in fast (stride2+reuse+warm) |
|---|---|---|---|
| refine, real scan 212836, laptop 1 core (load ~4) | 158 s | 145 s (2 workers: 108 s) | 29.5 s |
| run_meal total, the two real scans, laptop | 186 s / 199 s | 135 s / 141 s | n/a |
| refine, drifted benchmark scan, cluster 1 thread, A/B on one node | 43-44 s | 39 s | 10 s |
| refine, clean benchmark scan (refused), cluster | 50 s | 21 s | 8 s |
| run_meal per benchmark scan, median, cluster | NV-3D drifted 32.0 s, clean 36.7, MF3D held-out 61.7, MF3D drift 36.9 | 38.5 / 17.9 / 19.7 / 29.1 (different nodes, noisy) | n/a |

Exact changes give ~1.1-1.4x on accepted scans and 2.3-2.8x on refused (clean) scans. The 20-30 s per real scan target is reachable only with the approximate options, which are not safe as defaults.
About 75% of the remaining time is `cKDTree.query`, which cannot be made cheaper exactly; more exact gain needs a different neighbour structure.
Tests: `tests/test_pose_refine.py` has 11 tests incl. a golden-pose regression (`test_regression_pins_refined_poses`); full suite 276 passed / 22 skipped, twice.


# 2026-11-11 Noise robustness (DEV EVIDENCE ONLY; the one-shot held-out evaluation was NOT run)

Status: code is opt-in (`noise_adapt=True`; defaults unchanged, pinned regression test unchanged). The cluster connection (Duo master) dropped after the dev work, so the frozen one-shot evaluation was not submitted; `scripts/bouchet/noise_final_submit.sh` launches it. Cluster dir `$PROJ/resume_noise/` (code = frozen HEAD baseline, code_x = new solver); fresh sets already built (job 33007571; drift salt 7001, noise salt 8001).

## Diagnosis (dev: NV-3D 58, MF3D 62; baseline = HEAD default; pose error relative to scan mean, median / p90 after refinement)
| set | accepted | vertical mm | horizontal mm | rotation deg | breathing mm (median radial) |
|---|---|---|---|---|---|
| NV 2 mm + drift | 95 % | 0.20 / 0.37 | 1.29 / 3.20 | 0.35 / 0.60 | -0.06 |
| NV 5 mm + drift | 86 % | 0.27 / 1.26 | 2.45 / 4.55 | 0.37 / 0.80 | +1.25 |
| MF 2 mm + drift | 100 % | 0.11 / 0.17 | 0.60 / 1.76 | 0.34 / 0.58 | -0.21 |
| MF 5 mm + drift | 84 % | 0.30 / 1.03 | 2.69 / 3.67 | 0.34 / 0.57 | +1.85 |
Findings: (1) rotation is unaffected; horizontal degrades 2-4x, and a +1.3..1.9 mm radial shrink ("breathing") appears. Cause: the silhouette hinge is one-sided with a fixed 1.5 mm tolerance; noisy food points protrude outside other views' masks, so the fit shrinks the object (depth-only fit, w_sil=0, breathes -1.3 the other way). (2) Acceptance refuses good refinements: forced refinement gives vertical p90 0.35 at 5 mm, the 14-16 % refused scans keep full drift; relative gains shrink with the noise floor (gain_food median 0.22 vs 0.37-0.49). Null (no-drift) gains reach 0.043 (5 mm), 0.008 (2 mm). (3) Carve: the same pose set hurts MORE at 2 mm depth (5 mm-refined poses on 2 mm depth: NV 17.2 %, MF 12.7 %) than at 5 mm (8.6 / 7.5 %); GT poses 2.2 / 5.0. So the 5 mm loss is pose error, not carve sensitivity. Injected smooth pose error (RMS 1/2/4 mm, GT poses) gives NV 3.8 / 7.8 / 16.5 % at 2 mm and 3.8 / 6.1 / 10.2 % at 5 mm.
Weighting alone (rho scaling of gates, kernel, sig_d, planarity) did not change horizontal error (2.53 vs 2.45); a stronger silhouette weight made it worse (3.2-3.4) until the hinge was de-biased; a tighter temporal prior (sig_step 2.5 / 1.5 mm) gave 2.23 / 2.20 vs 2.25 (negligible); the paired-t acceptance statistic was tried and dropped (nulls reach t 3.7, drifted scans as low as 0.5).

## Method (pose_refine.py, `noise_adapt=True`)
sigma_hat = median over views of the plane-fit residual of the view's own depth (`view_noise`, depth units, pose free); rho = max(1, sigma_hat / SIGMA_REF=2.8 mm). Scaled by rho: gates, Cauchy scale, sig_d, planarity gate, object height, metric truncation/radius; hinge tolerance x rho^2 (exponent chosen on dev among 1, 2, 3 by breathing: 5 mm NV/MF +1.25/+1.85 (1: -0.1/+1.3 residual), 2: -0.11/+0.22, 3: -1.7/-1.5); food-gain accept threshold / rho; silhouette check = RMS rise <= 10 % of tolerance. sigma_hat <= 2.8 mm leaves every number unchanged. SIGMA_REF is the design noise of the old constants (NV-3D measures 2.80 mm, MF3D 2.01 mm).

## Dev results with the new setting (g0)
Pose, 5 mm + drift: NV accepted 93 %, vertical 0.23 / 0.32, horizontal 2.23 / 3.37, breathing -0.39; MF 92 %, 0.23 / 0.30, 1.86 / 2.65, +0.14. 2 mm sets: MF identical, NV accepted 98 %. Nulls (240 scans, 2 and 5 mm): 0 % accepted. Volume via transplant (new poses on 5 mm depth, no-refine carve; dev, paired): NV median APE 4.49 (bias +0.09) vs baseline refined poses 8.59 (-7.49) and GT poses 5.02; MF 3.86 vs 7.73 and 5.07. The full-pipeline g0 runs (jobs 33009xxx, out/dev/*/g0) finished on the cluster but were not pulled. Test fixture (correlated noise): fixed solver 3.4 -> 3.5 mm, noise_adapt 3.4 -> 2.1 mm.

## Not done
One-shot held-out table (NV test 41, MF held-out 63, fresh seeds, CIs vs default and vs bound), real scans, runtime comparison (refine 12-43 s per scan, same order as baseline), default switch. Remaining gap: horizontal 1.9-2.2 mm at 5 mm vs 0.6-1.3 at 2 mm, apparently noise-limited (scales with sigma).


## Noise robustness: one-shot held-out result (2026-11-11, frozen code, nothing tuned after)
Full tables (every condition, subset, bound, CIs, pose error): `results/nv3d/e2e/noise_adapt_final_tables.md`. Cluster `$PROJ/resume_noise/`, jobs 33049915-33050002 (volumes, pose), tables 33050027 / 33052064. default and new both run from the b4a2be51 export (the later commits to dish_surface / run_meal / partition are NOT in either); new differs only in `pose_refine.py` (`noise_adapt=True`). Fresh seeds: drift salt 7001, noise salt 8001 (5 mm = 2 mm + added correlated noise, also for MF3D). Full-pipeline dev check first (g0, dev 58 / 62): NV 5 mm + drift 8.59 -> 4.22, MF 7.73 -> 3.89 (CI -3.84 [-5.58, -2.14]); NV 2 mm drift 4.10 -> 4.13 (+0.03 [-0.28, +0.79]); every other dev row identical.
Median APE %, (signed bias), CI of the change vs default; bound = GT-pose F at the same noise:
| condition | set | n | default | new | d vs default [95% CI] | bound | new - bound [95% CI] |
|---|---|---|---|---|---|---|---|
| fresh 5 mm + drift | NV test | 41 | 9.22 (-8.16) | 4.39 (+1.82) | -4.83 [-8.46, -1.14] | 4.23 | +0.17 [-1.96, +2.03] |
| | NV all | 99 | 8.21 (-7.33) | 4.70 (+1.93) | -3.52 [-5.66, -1.41] | 4.30 | +0.40 [-1.03, +1.74] |
| | MF held-out | 63 | 9.17 (-3.45) | 5.37 (+1.78) | -3.80 [-6.35, +0.94] | 5.39 | -0.02 [-2.36, +3.34] |
| | MF all | 125 | 7.78 (-3.35) | 5.23 (+2.11) | -2.55 [-4.57, -0.37] | 5.20 | +0.03 [-1.33, +1.76] |
| verifier 5 mm + drift | NV test / all | 41 / 99 | 8.23 / 8.48 | 5.19 / 4.74 | -3.04 [-6.47, +0.30] / -3.74 [-6.01, -0.93] | 4.76 / 4.85 | +0.42 / -0.12 |
| | MF held-out (re-rendered 5 mm) | 63 | 8.04 | 6.53 | -1.51 [-5.37, +1.07] | 4.90 | +1.63 [-1.43, +3.85] |
| 2 mm rows (drift, 1.5x drift, clean, 5 mm no drift; fresh and verifier, NV and MF) | | | identical to default on all but 3 rows | | verifier NV drift test 4.81 -> 4.68, all 4.21 -> 4.20, nv_s1 all 4.06 -> 3.94 (all CIs include 0, none worse) | | |
Refine acceptance (fresh 5 mm + drift): NV 88 -> 94 %, MF 94 -> 99 %; clean and 5 mm no-drift: 0 % both. Pose error fresh 5 mm + drift (NV / MF, horizontal med / p90 mm): 2.54 / 4.80 -> 2.29 / 3.66 and 2.57 / 3.78 -> 1.81 / 2.80; vertical p90 0.72 -> 0.31 and 0.46 -> 0.29; breathing +1.32 / +1.91 -> -0.56 / +0.24. 2 mm sets: pose error and acceptance unchanged (sigma_hat 2.0 mm, rho 1). Refine time per scan median 17-25 s (cluster, shared nodes), 5 mm sets +~10 %.
Remaining gap: new is within 0.4 pp of the GT-pose bound at 5 mm (CIs include 0); what is left is the horizontal pose error (1.8-2.3 mm vs 0.7-1.5 mm at 2 mm), noise limited, plus the carve's own +4 to +5 % bias at 5 mm that GT poses share (the bound is not a floor on the median).
Decision rule: noisy + drift improves with CI excluding 0 on NV test 41, NV 99, MF 125 (fresh); MF held-out 63 (fresh and verifier re-render) has a CI including 0 (upper +0.94 / +1.07) although the point estimate improves by 3.8 / 1.5 pp; no 2 mm row worse (max +0.0). Default left OFF pending the decision.

## Frame anchoring (real-scan finding), 2026-11-11

Trigger: first real-scan run of `noise_adapt` (`results/nv3d/e2e/REAL_NOISE_ADAPT.md`): on `20261017_212836_scan` (sigma_hat 4.54 mm, rho 1.62) the refined poses made the carve's own noise estimate 12.9 mm (outside its 0.3-12 mm window, carving switched itself off) and the support-plane fit fell back to the gravity plane (3.3 deg tilt), although the refinement's held-out checks passed. Scan 213105 (rho 1.18) looked normal.

### Root cause: H1 (gauge), measured
The solve is free in one global rigid transform: every residual is relative (view-to-view point-to-plane, silhouettes, smoothness between consecutive frames); the only absolute terms are the weak per-frame prior (3 cm / 3 deg) and a horizontal prior. The ARKit world frame (gravity = +Y) is therefore not preserved. Measured by fitting one rigid transform F (chordal mean of R_new R_old^T, translation from the camera-centre means) to all frames (292 / 207) of the pre-fix output (diagnostics: `/Users/natejly/.claude/jobs/d83f7522/tmp/gauge/analyze.py`):

| scan, arm | total move med / max mm | global rigid F: rotation (of it off gravity), shift | per-view residual after F^-1: move med / max mm, rot max | plane-fit tilt vs gravity | gravity fallback | carve sigma, carve |
|---|---|---|---|---|---|---|
| 212836 raw ARKit | - | - | - | 0.82 deg | no | 5.44 mm, used |
| 212836 default refinement | 9.3 / 14.8 | 1.89 deg (1.43), 10.5 mm | 6.1 / 12.7, 1.92 deg | 1.43 deg | no | 2.31 mm, used |
| 212836 default, F^-1 applied | | | | 0.19 deg | no | 2.30 mm, used |
| 212836 noise-adaptive | 18.2 / 27.5 | 4.19 deg (3.34), 23.6 mm | 6.1 / 12.7, 2.08 deg | 3.34 deg | yes | 12.92 mm, off |
| 212836 adaptive, F^-1 applied | | | | 0.19 deg | no | 2.41 mm, used |
| 213105 raw | - | - | - | 0.35 deg | no | 4.39 mm, used |
| 213105 default | 7.8 / 12.0 | 1.05 deg (1.02), 5.7 mm | 4.5 / 10.0, 1.89 deg | 1.28 deg | no | 4.50 mm, used |
| 213105 adaptive | 10.5 / 14.1 | 1.52 deg (1.42), 8.1 mm | 4.5 / 10.2, 1.85 deg | 1.67 deg | no | 4.46 mm, used |
| 213105 either, F^-1 applied | | | | 0.29 deg | no | 4.47-4.49 mm, used |

- The per-view (relative) part of the adaptive solution (6.1 / 12.7 mm, 2.1 deg on 212836; 4.5 / 10.2 on 213105) is the same size as the default solution's; the extra "move" of the adaptive arm is almost all the global rigid part (212836: 4.2 deg / 24 mm vs 1.9 deg / 10 mm; both arms carry a global part, the adaptive one more, enough to cross the 2 deg limit of the plane fit). Removing only that part restores the plane tilt (0.19 deg), the carve sigma (2.41 mm, the default arm's 2.30) and the carve. Mask silhouette violation (0.028 vs raw 0.060) and food depth residual (2.35 mm vs 4.71 raw) are identical with and without F, as relative measures must be.
- Why 12.9 mm: the carve predicts the per-pixel depth on the table from the (gravity-fallback) plane; the real table is 3.3 deg away from it, so the residual is geometric, not noise. The free plane fitted to the same cloud gives sigma 2.41 mm.
- H2 (genuine mis-registration) and H3 (estimator or plane fit confused by the dish) are not supported: the relative geometry is consistent (per-view table scatter 2.35 mm, per-view offsets 0.96 mm vs 3.2 mm raw), and the same unchanged plane fit and sigma estimator give normal values once the frame is restored.
- The default path has the same freedom, smaller; on 212836 its tilt (1.43 deg) is just under the 2 deg limit.
- The simulation never showed it: simulated inputs carry a clean frame and the gate is rarely crossed (gravity fallback 1-2 % of scans before and after).

### Fix
`pipeline/foodscan/pose_refine.py:427` `_anchor(P, P0)`, called from `refine_arrays` (line ~529) when a refinement is accepted, for the default and the noise-adaptive path alike (`anchor=True` default; `anchor=False` reproduces the old behaviour): fit the world-frame rigid F with F P0_i ~ P_i (rotation = chordal mean of R_i R0_i^T, translation from the camera-centre means) and return F^-1 P_i. Relative poses cannot change (1e-12 in the unit test, 1e-9 on the solver); the mean camera pose and the gravity direction are those of the input. The acceptance gate (`max_shift` / `max_rot`) and the reported `move_mm_*`, `rot_deg_max` still use the unanchored solution, so accept decisions are unchanged; new info keys `gauge_rot_deg`, `gauge_shift_mm`, `move_rel_mm_med/max`, `rot_rel_deg_max`. Stages chain (each anchors to its own, already anchored, input). The anchor is to the INPUT frame: if the input's own mean frame is already near 2 deg off gravity the plane fit can still fall back (see the simulated outliers); the fix removes the solver-induced component only.

### Real scans before / after
Same code state, `"anchor": false` = before; full `run_meal --no-nutrition`; GT kiwi 90.5 mL, sweet potato 252 mL (mass over handbook density).
| scan | arm | anchor | global rot / shift | pose move med / max mm (unanchored) | plane tilt, gravity fallback | carve sigma mm, carve | kiwi mL (err) | sweet potato mL (err) |
|---|---|---|---|---|---|---|---|---|
| 212836 | default | off | - | 9.5 / 14.2 | 1.43 deg, no | 2.31, used | 100.91 (+11.5 %) | 259.41 (+2.9 %) |
| | default | on | 1.90 deg / 10.4 mm | 9.5 / 14.2 | 0.18 deg, no | 2.30, used | 98.81 (+9.2 %) | 258.27 (+2.5 %) |
| | adaptive | off | - | 18.4 / 26.5 | 3.34 deg, yes | 12.92, NOT used | 96.44 (+6.6 %) | 252.96 (+0.4 %) |
| | adaptive | on | 4.20 deg / 23.5 mm | 18.4 / 26.5 | 0.18 deg, no | 2.40, used | 102.09 (+12.8 %) | 264.93 (+5.1 %) |
| | adaptive, repeat | on | same | same | same | same | 102.09 | 264.93 (bit-identical) |
| 213105 | default | off | - | 7.8 / 11.9 | 1.28 deg, no | 4.50, used | 90.31 (-0.2 %) | 248.63 (-1.3 %) |
| | default | on | 1.05 deg / 5.7 mm | 7.8 / 11.9 | 0.29 deg, no | 4.50, used | 90.26 (-0.3 %) | 248.93 (-1.2 %) |
| | adaptive | off | - | 10.6 / 13.6 | 1.67 deg, no | 4.46, used | 90.08 (-0.5 %) | 249.02 (-1.2 %) |
| | adaptive | on | 1.52 deg / 8.2 mm | 10.6 / 13.6 | 0.28 deg, no | 4.50, used | 90.26 (-0.3 %) | 249.31 (-1.1 %) |

(213105 item order in the json is sweet potato id 1, kiwi id 2; the table is by food.) With the fix the adaptive arm carves, is not in gravity fallback and is deterministic.

The earlier good-looking +6.6 % / +0.4 % of the adaptive arm on 212836 came from the plane-closing fallback; with the fix the carve runs and the adaptive arm reads +12.8 % / +5.1 %, 3.6 and 2.6 pp above the (anchored) default arm. Reported as they are; nothing was tuned. Median APE over the four items: default anchored 1.9 %, adaptive anchored 3.1 % (pre-fix: default 2.1 %, adaptive 0.8 %, the latter through the fallback path on two items).

### Simulated invariance (cluster `$PROJ/resume_gauge/`, jobs 33055993-33056002, tables job 33056049 -> `gauge_tables.md`)
"pre" = the adaptive outputs of the one-shot evaluation (`resume_noise/out/final/<set>/new`), "fix" = adaptive with anchoring, "default" = the recorded default. Median APE % (signed bias); d = paired bootstrap difference of median |error|, 95 % CI, 10 000 resamples (negative = first arm better).
| set | n | default | pre | fix | fix - pre [CI] | fix - default [CI] | per-scan volume change fix vs pre: median / p90 / max % | scans > 1 % |
|---|---|---|---|---|---|---|---|---|
| 5 mm + drift NV all | 99 | 8.21 (-7.33) | 4.70 (+1.93) | 4.55 (+2.09) | -0.14 [-0.77, +0.37] | -3.66 [-5.89, -1.54] | 0.37 / 1.28 / 22.4 | 16 |
| 5 mm + drift NV test half | 41 | 9.22 (-8.16) | 4.39 (+1.82) | 4.14 (+1.78) | -0.26 [-0.67, +0.98] | -5.09 [-8.50, -0.91] | 0.35 / 1.09 / 2.0 | 5 |
| 5 mm + drift MF all | 125 | 7.78 (-3.35) | 5.23 (+2.11) | 4.75 (+1.96) | -0.49 [-1.06, +0.63] | -3.04 [-4.50, -0.55] | 0.36 / 1.51 / 9.9 | 25 |
| 5 mm + drift MF held-out | 63 | 9.17 (-3.45) | 5.37 (+1.78) | 5.53 (+1.52) | +0.16 [-1.42, +1.00] | -3.64 [-6.05, +0.32] | 0.44 / 1.52 / 4.5 | 14 |
| 2 mm + drift NV all | 99 | 3.90 (+0.50) | 3.90 | 3.69 (+0.80) | -0.21 [-0.52, +0.33] | -0.21 [-0.52, +0.33] | 0.25 / 0.74 / 2.2 | 7 |
| 2 mm + drift NV test half | 41 | 4.21 (+1.21) | 4.21 | 3.80 (+1.25) | -0.41 [-0.54, +0.27] | same | 0.21 / 0.52 / 1.1 | 2 |
| 2 mm + drift MF all | 125 | 3.61 (+0.58) | 3.61 | 3.70 (+0.60) | +0.09 [-0.32, +0.82] | same | 0.14 / 0.65 / 1.5 | 2 |
| 2 mm + drift MF held-out | 63 | 4.00 (+0.28) | 4.00 | 3.96 (+0.36) | -0.03 [-0.66, +0.84] | same | 0.16 / 0.67 / 1.4 | 1 |
| clean NV all | 99 | 2.17 | 2.17 | 2.17 | +0.00 [+0.00, +0.00] | | 0 / 0 / 0 | 0 |
| clean MF held-out | 63 | 3.37 | 3.37 | 3.37 | +0.00 [+0.00, +0.00] | | 0 / 0 / 0 | 0 |

Also in the table file: refine acceptance identical to pre in every row (NV 94 %, MF 99 % at 5 mm + drift; clean 0 %); carve used 100 % in every arm; carve sigma median unchanged (5.01 vs 5.01 mm at 5 mm, 2.02 vs 2.02 at 2 mm). The anchored default arm ("fixdef") against the recorded default at 5 mm + drift: NV all -0.16 [-1.23, +0.75], NV test -0.09 [-2.54, +0.80], MF all +0.04 [-0.49, +0.74], MF held-out -0.44 [-1.08, +1.06]. At 2 mm rho = 1, so fix = fixdef.

Reading: the verified gains of `noise_adapt` are intact (fix - default -3.0 to -5.1 pp at 5 mm + drift, as before), and fix - pre has CIs that include 0 on every set with point estimates between -0.5 and +0.2 pp (-0.4 to +0.1 pp at 2 mm). The invariance is NOT bit-level: relative poses are identical, but the volume pipeline is not rotation invariant (seeded RANSAC plane fit, world-axis-aligned TSDF voxel grid, the 2 deg gravity-fallback gate), so the global rotation moves per-scan volumes by a median 0.14-0.44 % (p90 0.7-1.5 %), symmetric (mean signed -0.14 to +0.14 %). Clean sets are bit-identical because refinement is refused there. The two largest per-scan changes at 5 mm + drift (NV +22.4 %, -10.5 %) are gravity-fallback flips in opposite directions on near-threshold scans, checked in the json: `id-58-toast-with-strawberry-jam-66g` pre tilt 1.94 deg (no fallback) to 2.29 deg (fallback, carve sigma 5.0 to 9.0 mm, +22 %); `id-11-red-apple-145g` pre 2.08 deg (fallback, sigma 8.3 mm) to 0.55 deg (no fallback, -10.5 %). The anchor preserves the input's own frame, so scans whose input frame sits at the 2 deg limit can go either way; overall gravity-fallback share NV 1 % to 1 %, MF 2 % to 1 %.

### Tests
`pipeline/tests/test_pose_refine.py`: 3 new. `test_anchor_removes_only_the_global_rigid_part` (purely global transform leaves nothing; with per-view residual the relative poses are exactly preserved and the global part is gone). `test_refined_frame_stays_anchored` and `..._noise_adapt` assert that the output's mean camera position and chordal-mean rotation equal the input's (1e-6), relative poses equal the `anchor=False` solution (1e-9), and that the `anchor=False` solution carries 0.54-0.69 deg / 1.6-1.8 mm of gauge on these fixtures (so they fail on the old behaviour). The pinned-pose goldens were re-pinned deliberately (comment in the file): all poses move by the same rigid transform (0.69 deg / 0.79 mm), relative poses equal the old pins to 1.2e-10, gains and `move_mm_max` are unchanged to 1e-9. Full suite via run_suite.sh: 297 passed, 22 skipped.

### Recommendation
- Keep the anchoring on for both paths (it is a gauge choice that cannot change relative geometry and removes a failure that silently disabled the carve on a real scan).
- `noise_adapt` as the default: not yet. Established: the failure was the gauge, not the adaptive constants; with it fixed the adaptive arm carves on both real scans and keeps its simulated gains (-3.0 to -5.1 pp vs default at 5 mm + drift; no change at 2 mm or clean). Not established: on the one real scan with large rho (212836) the working adaptive arm is 2.6-3.6 pp above the default arm (kiwi +12.8 % vs +9.2 %, sweet potato +5.1 % vs +2.5 %); on 213105 they agree within 0.3 pp. Four correlated items with density-limited ground truth cannot settle the direction, but they do not support the simulated shrink-correction story on real data, where the default arm already over-estimated. A default flip needs real scans of independent meals with a volume ground truth, not more simulation. The default stays `run_meal.POSE_REFINE_DEFAULT_KW` (unchanged).
- Possible follow-up, not done: also level the output frame to the fitted table plane / gravity; the anchor keeps the input's own tilt, which flips about 1-2 % of simulated scans across the 2 deg gate.
