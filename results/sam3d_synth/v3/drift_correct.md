# Per-view table-plane pose correction before carving (software only, no markers)

Prototype. Nothing in `pipeline/foodscan` or any `mf3d_*` file was edited; nothing committed. Code (new files only): `pipeline/eval/drift_plane_correct.py` (the correction, also a CLI that writes symlink views with corrected `frames.jsonl`),
`drift_correct_synth.py` (G / D / PC conditions: fuse + stock lift on GT masks + plane + carve via `sam3d_synth_prep.gt_run`, rows via `auto_gate_whatif.one_scene`), `drift_correct_report.py`, `drift_correct_mf3d_report.py`,
`scripts/bouchet/drift_correct{,_mf3d}.sbatch`. Cluster: own copies `$PROJ/pc/repo` (= autogate/repo) and `$PROJ/pc/mf3d_repo` (= pipeline_integrated), outputs `$PROJ/pc/out/`, `$PROJ/pc/mf3d_out/`. Source scans and integrated_v1 results only read.

## Method (the simple idea, as briefed)
Per view: back-project depth (conf >= 1, <= 0.8 m) with the recorded pose; keep points within 2 cm of the consensus table plane; RANSAC plane (3 mm) + least-squares refit. Consensus plane = median normal over views, offset = median height of the per-view table centroids.
Each view gets the 3-DOF rigid correction with minimal motion: rotate its table normal onto the consensus normal about its own table centroid (roll + pitch), then shift along the consensus normal (z). x, y, yaw are unobservable from a plane and untouched. 2 iterations; guards (skip a view with < 300 table points, tilt > 3 deg or shift > 3 cm) never fired on synth. ~0.7 s per 24-view scan.
Poses corrected -> `Scan` -> fuse -> plane -> lift -> carve, exactly the existing path. Frames: v3 ARKit-pose scans (D = exported drifted poses, G = GT poses recovered as in `sam3d_synth_drift.py`, PC = D + correction), all three built by the same code in one pass, so the only difference is the poses.
Already tried and not repeated (results/sam3d_synth/drift/RESULTS.md): frame-to-model point-to-plane ICP (geo/geoa), colored ICP, SIFT+PnP, all worse than D (coverage -6..-26 pp). The optional ICP second step was therefore **not run**; the MF3D lift agent saw the same.

Metrics: items with gt > 1 mL on the dish, common to all conditions. auto = carve at k=1 (margin max(1 mm, sigma_hat), no cap) when the gate passes, else the plane envelope; gate = >= 8 views, azimuth gap <= 210 deg, 0.3 <= sigma_hat <= U, shown for U = 8 and U = 12 mm. "forced" = carve regardless of gate. APE = median / mean / signed-median % of true volume.

## 1. Tuning on TRAIN (59 v3 train scenes, 202 items, drifted ARKit poses)
```

```
Variants: iters 1 / 2 (default, "PC") / 3; z-only (no tilt); band 1.2 cm; RANSAC threshold 2 mm. Default PC has the best median APE and is within noise of the others; z-only is clearly worse on sigma_hat (3.35, 1 scan still > 8) so tilt matters. Chosen on train: **PC = 2 iterations, band 2 cm, 3 mm**.

## 2. VAL+TEST (50 scenes, 142 items), reported once, chosen config only
```
| cond | sigma_hat med (mm) | sigma_hat>8 scans | view-offset RMS med (mm) | gate pass 8 / 12 (% items) | plane APE med/mean/signed | auto@8 APE med/mean/signed | auto@12 APE med/mean/signed | forced carve k=1 (no gate) APE med/mean/signed |
|---|---|---|---|---|---|---|---|---|
| GT | 3.47 | 0/50 | 0.76 | 100 / 100 | 28.2 | 128.9 | +1.6 | 21.2 | 106.3 | +0.4 | 21.2 | 106.3 | +0.4 | 21.2 | 106.3 | +0.4 |
| D | 6.29 | 16/50 | 4.37 | 63 / 96 | 36.6 | 117.6 | -5.1 | 30.2 | 104.2 | -12.1 | 28.5 | 99.6 | -13.2 | 29.6 | 99.6 | -13.9 |
| PC | 3.44 | 1/50 | 0.70 | 97 / 100 | 30.0 | 126.6 | -0.9 | 28.4 | 101.9 | -12.6 | 28.4 | 101.0 | -12.9 | 28.4 | 101.0 | -12.9 |

Whole-scan pose error vs GT (mean over frames, median over scenes) and fused table plane vs exact table plane

| cond | raw trans mm | raw rot deg | aligned trans mm | aligned rot deg | plane offset mm (abs med) | plane tilt deg (med) | views corrected (med) |
|---|---|---|---|---|---|---|---|
| GT | 0.0 | 0.00 | 0.0 | 0.00 | 0.17 | 0.04 | nan |
| D | 9.9 | 0.58 | 5.0 | 1.36 | 3.23 | 0.62 | nan |
| PC | 9.9 | 0.61 | 4.1 | 0.62 | 3.22 | 0.37 | 24.0 |
```
Summary (val+test): sigma_hat 6.29 -> 3.44 mm (GT 3.47); scans with sigma_hat > 8 mm 16 -> 1 (GT 0); gate pass at 8 mm 63 % -> 97 % of items (at 12 mm: 96 -> 100 %); per-view depth-offset RMS 4.37 -> 0.70 mm (GT 0.76).
Auto APE (8 mm gate) median 30.2 -> 28.4 (GT 21.2), mean 104.2 -> 101.9 (GT 106.3), signed -12.1 -> -12.6 (GT +0.4). At the 12 mm gate (what mf3d is moving to) the gain nearly vanishes: median 28.5 -> 28.4, mean 99.6 -> 101.0, signed -13.2 -> -12.9.
(Train, same story: 30.0 -> 28.0 at 8 mm, 30.0 -> 28.0 at 12 mm, mean 78.8 -> 72.9 at 8 mm, 76.6 -> 72.9 at 12 mm.)

## 3. What it does and does not fix
- **Fixes the gate input.** sigma_hat becomes the GT-pose value because it was measuring exactly the per-view z / tilt offsets that this removes. The fallback items now carve instead of reverting to the plane envelope (the plane envelope itself also improves, 36.6 -> 30.0 median APE on val+test, because the fused cloud is tighter). Only because of this does the 8 mm gate improve APE; with a 12 mm gate the item set is already nearly the same, so the end-to-end APE gain is about 0 (val+test) to 2 pp (train median).
- **Does not recover GT-pose accuracy.** Auto APE stays 28 vs 21-25 for GT poses, and signed bias stays about -13 % (GT: 0). The remaining pose error is in-plane (x, y, yaw), which a plane cannot see, and it keeps eroding the carve. Whole-scan pose error (mean over frames, median over scenes; D -> PC): raw translation 9.9 -> 9.9 mm (val+test; train 9.1 -> 8.8), raw rotation 0.58 -> 0.61 deg, after a rigid fit of camera centres 5.0 -> 4.1 mm, aligned rotation 1.36 -> 0.62 deg (train 5.4 -> 4.4 mm, 1.32 -> 0.64). So the correction removes the roll/pitch/z part (rotation error halves) and leaves the in-plane translation (the raw 9.9 mm is mostly that plus the frame-0 anchor). Fused table plane vs exact: offset 3.2 -> 3.2 mm, tilt 0.62 -> 0.37 deg (GT 0.17 mm, 0.04 deg): the consensus plane inherits a common z offset, which is a global shift (irrelevant to carving, but it shifts the cloud 3 mm).
- Mean APE is dominated by the heavy tail of a few tiny items and is not moved reliably (train -6, val+test -2 at 8 mm, +1.4 at 12 mm).

## 4. MF3D orbit (299 scans, clean poses), oracle names + GT masks, `--volume auto`, integrated code, gate 8 mm (sigma_hat max 2.36 mm, so the 8 and 12 mm gates are identical here)
```
299 common scans (base 299, corr 299)
baseline: gate pass 100.0% | sigma_hat p5/50/95/max 1.99/2.01/2.09/2.36 mm, n>8 mm: 0 | reported vol APE med/mean/signed 10.1 / 23.8 / +9.9 | plane 24.3 / 42.2 / +23.7
plane-corrected: gate pass 100.0% | sigma_hat p5/50/95/max 1.99/2.01/2.09/2.36 mm, n>8 mm: 0 | reported vol APE med/mean/signed 10.1 / 23.8 / +9.9 | plane 24.0 / 42.1 / +23.9
paired APE change (corr - base) per scan: median -0.03 pp, mean -0.06 pp, worse by >2 pp: 0, better by >2 pp: 1
sigma_hat change: median -0.000 mm, max increase +0.01 mm
```
Baseline reproduces results/.../integrated_v1/auto/raw/A exactly (same table). The correction does not hurt on clean poses: 0 scans worse by > 2 pp, 1 better by > 2 pp, median change -0.03 pp, sigma_hat unchanged (max increase 0.01 mm). Plane-envelope volume 24.3 -> 24.0 % median APE.

## 5. The two real scans (ARKit poses, 146 / 104 views used; masks and names from integrated_v1 reused, `--volume auto`)
Truth: sweet potato 252 mL, kiwi 90.5 mL (data/demo_truth.json).
| scan | | sigma_hat mm | azimuth gap (run_meal's centre) | sweet potato mL (err) | kiwi mL (err) |
|---|---|---|---|---|---|
| 212836 | base | 5.46 | 199 | 278.5 (+10.5 %) | 90.7 (+0.2 %) |
| 212836 | corrected | 1.62 | 10 | 229.0 (-9.1 %) | 87.7 (-3.1 %) |
| 213105 | base | 4.41 | 162 | 257.3 (+2.1 %) | 93.8 (+3.6 %) |
| 213105 | corrected | 3.94 | 195 | 248.6 (-1.3 %) | 90.0 (-0.6 %) |
Correction size on these scans: median 5.6 / 4.4 mm and 0.76 / 0.72 deg per frame, max 16 / 10 mm, 1.4 / 1.7 deg (consistent with real ARKit drift of a few mm). Four items, mean |err| 4.1 % -> 3.5 %: no evidence either way. The volume on scan 212836 moves 18 % on sweet potato, from over to under the truth (sigma_hat 5.5 -> 1.6 mm shrinks the carve margin 5.5 -> 1.6 mm, and the fused cloud is much tighter, 392k -> 245k points; with n = 4 items I cannot say which effect is right). The azimuth gap changed from 199 to 10 deg because run_meal's centre (point closest to every optical axis) moves with the poses; the gap check is borderline-sensitive on real scans (base 199 of 210).

## 6. Proposed change (text diff, not applied; foodscan is owned by the mf3d session)
New file `pipeline/foodscan/plane_correct.py` = `correct_poses`, `_rot_between`, `_backproject`, `_ransac_plane` verbatim from `pipeline/eval/drift_plane_correct.py` (imports `Plane`-free: only `fit_support_plane_info` from `foodscan.volume`; keep the `_FLIP` helper only in the writer, not needed in-process because `Frame.T_cw` is already OpenCV).
```diff
--- a/pipeline/foodscan/run_meal.py
+++ b/pipeline/foodscan/run_meal.py
@@ def run(scan_dir, ..., poses: str | None = None, ..., volume: str = "auto", ..., plane_correct: bool = True):
     scan = Scan(scan_dir, poses=poses, depth=depth)
+    if plane_correct and volume in ("auto", "carve") and len(scan.frames) >= 8:   # before fuse: the correction must precede fusion, labels and carving
+        from .plane_correct import correct_poses
+        P, _ = correct_poses(scan)          # 3-DOF per view (z, roll, pitch) onto the consensus table plane
+        for f in scan.frames:
+            f.T_cw = P[f.index]
@@ argparse
+    ap.add_argument("--no-plane-correct", action="store_true")
@@ run(...) call
+              plane_correct=not args.no_plane_correct,
```
Gate stays as mf3d sets it (sigma_range upper 12 mm). Requires gravity-aligned world with +Y up (as `fit_support_plane_info(up_hint=Y)` already assumes).

## 7. Verdict and caveats
- Keep as a cheap pre-step **if the gate stays at 8 mm** or if sigma_hat is also used as a quality flag: it turns sigma_hat from "pose error" into "sensor noise" (6.3 -> 3.4 mm) and rescues the 35 % of v3 scans that fell back. With the 12 mm gate the end-to-end gain on synth is about 0-2 pp, so it is not a reason to change anything by itself; it does no harm on clean MF3D poses.
- The remaining error (28 vs 21 % median APE, bias -13 % vs 0) is not a table-plane problem. The in-plane drift needs a signal other than the table (food/plate geometry, features); earlier ICP/colored/feature variants all failed on 12-24 views, so not tried again.
- Synth only: v3 drift is a hard random walk (24 views, 11.6 mm RMS); typical real ARKit drift is lower (the two real scans change by 4-6 mm), so real gains will be smaller than the sigma_hat drop here suggests.
- sigma_hat after correction (3.4 mm) still exceeds the true sensor sigma (1.4-2.8 mm): residual plane-fit and in-plane error.
- Consensus plane = median over views, so a scan where most views see a non-table plane (plate-dominated close-ups) would align to the wrong plane; the guards limit the damage to <= 3 deg / 3 cm per view but were not exercised.
