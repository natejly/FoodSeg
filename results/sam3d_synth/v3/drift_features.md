# In-plane drift correction from image features (x, y, yaw), after the table-plane correction

Prototype, software only, no markers. Nothing in `pipeline/foodscan` or any `mf3d_*` file was edited; nothing committed.
Code (new files only, `pipeline/eval/`): `drift_feature_correct.py` (the correction; also a CLI that writes symlink views with corrected `frames.jsonl`), `drift_feature_synth.py` (D / PC / FC pose errors, then fuse + stock lift on GT masks + carve like `drift_correct_synth`), `drift_feature_report.py` (pose-only tuning table), `drift_feature_paired.py` (paired per-item change), `scripts/bouchet/drift_feature{,_mf3d}.sbatch`.
Cluster: own copies `$PROJ/fc/repo` (= pc/repo + new files) and `$PROJ/fc/mf3d_repo` (= pc/mf3d_repo), outputs `$PROJ/fc/out/{po,tr,vt}` and `$PROJ/fc/mf3d_out/feat`. G / D / PC reference rows and the MF3D base / plane-corrected runs were only read from `$PROJ/pc/`. Raw tables: `results/sam3d_synth/v3/drift_features_raw/`.

## Method (variant a, 3 DOF; the one that is reported)
1. Plane correction first (`drift_plane_correct.correct_poses`, unchanged).
2. SIFT (OpenCV, 3000 features, half-res gray) per view. Matches between view i and i+o for o in {1,2,3,4,6,12} (consecutive + skip pairs), ratio test 0.75. Keypoints lifted to 3D with bilinear LiDAR depth (conf >= 1, <= 0.8 m, 4 valid neighbours, no >1 cm depth edge) and the plane-corrected pose. A match is kept if the two 3D points agree within 2 cm under the current poses (drift is cm-level, so this rejects false matches without a RANSAC); <= 300 matches per pair, >= 15 to use a pair.
3. Bundle adjustment (scipy `least_squares`, Huber, sparse Jacobian, <= 60 evaluations): per view a world-frame correction = yaw about the consensus table normal + translation along the two table tangents (3 params/view). Residual = world distance between matched points (scale 4 mm), plus a weak Gaussian prior on each correction (10 mm, 1 deg) = tie to the ARKit pose. Roll, pitch, z stay as plane-corrected.
4. (b) full 6 DOF: the same with roll, pitch, z also free, priors 0.0003 rad / 0.0003 rad / 0.3 mm (plane constraint as a soft prior).
Cost: 5.6 s per 24-view synth scan (CPU, median), plus 1.2 s plane step.
LightGlue / SuperPoint not tried: SIFT already finds ~7.7k gated matches per 24-view synth scan; the question here was whether features carry the signal, and they do.

Unlike the earlier ICP / colored ICP / SIFT+PnP variants (results/sam3d_synth/drift/RESULTS.md) this does not re-estimate poses frame to frame. It solves all views jointly from many-to-many matches, and the table-plane correction removes the z / tilt error that corrupted the ICP variants first.

## 1. Tuning on TRAIN (59 v3 train scenes, 202 items, drifted ARKit poses)
Pose-only sweep (aligned = after rigid fit of camera centres to GT; mean over frames, median over scenes; PC -> FC):
| config | aligned trans mm | aligned rot deg | scenes better than PC (trans) |
|---|---|---|---|
| D (no correction) | 5.37 | 1.32 | |
| PC | 4.37 | 0.64-0.71 | |
| default, offsets 1,2,3,6 | 1.59 | 0.40 | 59/59 |
| **offsets 1,2,3,4,6,12 (chosen)** | **1.38** | **0.38** | 59/59 |
| prior 20 mm / 2 deg | 1.55 | 0.40 | 59/59 |
| prior 5 mm / 0.5 deg | 1.57 | 0.40 | 59/59 |
| match scale 2 mm | 1.44 | 0.39 | 59/59 |
| gate 4 cm | 1.56 | 0.39 | 59/59 |
| 6 DOF (offsets 1,2,3,6) | 1.48 | 0.39 | 59/59 |
The result is flat in every knob; only more skip pairs help a little. (PC varies 4.37-4.40 mm / 0.64-0.71 deg between runs: nondeterminism of the plane RANSAC, not of this method.)

Volume on train, forced/auto carve k = 1 (items with gt > 1 mL, 202 common; 8 and 12 mm gates identical here, all scenes pass):
| cond | auto APE med / mean / signed | aligned pose err (mm, deg) |
|---|---|---|
| G | 25.5 / 81.5 / +0.3 | 0.0, 0.00 |
| D | 30.0 / 78.8 / -8.4 (at 8 mm gate) | 5.4, 1.32 |
| PC | 28.0 / 72.9 / -13.7 | 4.4, 0.64 |
| FC 3 DOF | 25.9 / 76.6 / -2.4 | 1.3, 0.39 |
| FC 6 DOF | 26.0 / 78.0 / -2.1 | 1.4, 0.40 |
6 DOF is not better than 3 DOF (same median, worse mean), so 3 DOF was fixed for val+test: the plane step already fixes what the plane can see, and freeing z / tilt only adds freedom.
Paired per item PC -> FC on train: median |APE| -0.78 pp, mean +3.8 pp, better by > 2 pp on 85 items, worse on 73.

## 2. VAL+TEST (50 scenes, 142 items), reported once, chosen config (FC 3 DOF, offsets 1,2,3,4,6,12)
| cond | sigma_hat med (mm) | scans > 8 mm | gate pass 8 / 12 | plane APE med / mean / signed | auto@8 APE med / mean / signed | auto@12 APE med / mean / signed |
|---|---|---|---|---|---|---|
| GT | 3.47 | 0/50 | 100 / 100 | 28.2 / 128.9 / +1.6 | 21.2 / 106.3 / +0.4 | 21.2 / 106.3 / +0.4 |
| D | 6.29 | 16/50 | 63 / 96 | 36.6 / 117.6 / -5.1 | 30.2 / 104.2 / -12.1 | 28.5 / 99.6 / -13.2 |
| PC | 3.44 | 1/50 | 97 / 100 | 30.0 / 126.6 / -0.9 | 28.4 / 101.9 / -12.6 | 28.4 / 101.0 / -12.9 |
| FC | 3.44 | 1/50 | 97 / 100 | 29.1 / 125.4 / -1.5 | **23.4 / 100.2 / -7.0** | **23.5 / 99.4 / -7.0** |

Pose error vs GT (mean over frames, median over scenes):
| cond | raw trans mm | raw rot deg | aligned trans mm | aligned rot deg |
|---|---|---|---|---|
| D | 9.9 | 0.58 | 5.0 | 1.36 |
| PC | 9.9 | 0.61 | 4.1 | 0.62 |
| FC | 9.5 | 0.59 | **1.8** | **0.37** |
Summary: aligned translation 4.1 -> 1.8 mm, aligned rotation 0.62 -> 0.37 deg (D: 5.0 / 1.36). sigma_hat unchanged at 3.44 mm (it is set by the plane step and sensor noise, not by in-plane drift). Auto k = 1 median APE 28.4 -> 23.4 (GT 21.2, D 30.2): closes about 70 % of the PC-to-GT gap; signed bias -12.6 -> -7.0 (GT +0.4); mean APE 101.9 -> 100.2 (GT 106.3), which is dominated by a few tiny items and not moved reliably. Paired per item PC -> FC: median |APE| -1.45 pp, mean -1.67 pp, better by > 2 pp on 68 items, worse on 34.
Raw (frame-0 anchored) translation barely moves, 9.9 -> 9.5 mm: that part is a rigid global offset of the whole trajectory, which the features cannot and need not fix (the carve is invariant to it; the scene is registered to the plane anyway).

## 3. MF3D orbit held-out (299 scans, clean poses), oracle names + GT masks, `--volume auto`, integrated code, same setup as the plane study
Baseline = `$PROJ/pc/mf3d_out/base`, plane-corrected = `.../corr` (read only), FC = `$PROJ/fc/mf3d_out/feat`.
| | reported vol APE med / mean / signed | plane envelope APE med / mean | sigma_hat max | gate pass |
|---|---|---|---|---|
| baseline | 10.1 / 23.8 / +9.9 | 24.3 / 42.2 | 2.36 | 100 % |
| plane-corrected | 10.1 / 23.8 / +9.9 | 24.0 / 42.1 | 2.36 | 100 % |
| plane + features | 9.7 / 23.1 / +9.7 | 23.9 / 41.8 | 2.36 | 100 % |
Paired per scan vs baseline: median -0.51 pp, mean -0.76 pp, worse by > 2 pp: 5, better by > 2 pp: 32; sigma_hat change median -0.001 mm, max +0.01 mm. Does not get worse; if anything slightly better (a ~0.4 pp median gain on clean poses is small, but is not noise-level on 32 vs 5 scans). Correction size on these clean-pose scans: median of the per-scan maximum shift 1.05 mm, yaw 0.14 deg, largest 6.9 mm. 54 of 299 scans had too few matches (textureless, e.g. sauces, rice) and are left at the plane-corrected poses (the method degrades to PC there).

## 4. The two real scans (ARKit poses, masks and names from integrated_v1 reused, `--volume auto`; n = 4 items)
Truth: sweet potato 252 mL, kiwi 90.5 mL. Matches: 207 views / 233k matches (213105), 292 views / 328k matches (212836); the match residual RMS falls 3.5 -> 3.3 mm and 3.3 -> 2.8 mm.
| scan | cond | sigma_hat mm | sweet potato mL (err) | kiwi mL (err) |
|---|---|---|---|---|
| 213105 | base | 4.41 | 257.3 (+2.1 %) | 93.8 (+3.6 %) |
| 213105 | plane | 3.94 | 248.6 (-1.3 %) | 90.0 (-0.6 %) |
| 213105 | plane + features | 3.91 | 255.2 (+1.3 %) | 93.7 (+3.5 %) |
| 212836 | base | 5.46 | 278.5 (+10.5 %) | 90.7 (+0.2 %) |
| 212836 | plane | 1.62 | 229.0 (-9.1 %) | 87.7 (-3.1 %) |
| 212836 | plane + features | 1.63 | 247.3 (-1.9 %) | 91.9 (+1.5 %) |
Mean |err| over the four items: base 4.1 %, plane 3.5 %, plane + features 2.0 %. With four items this is encouraging, not evidence; but it is the one place where the plane step's 18 % jump on sweet potato (212836) is partly undone, i.e. the plane step alone over-shrinks and the features pull it back toward the truth. Real ARKit drift is smaller than the synthetic hard preset, so the real gain will be smaller than the synth gain.

## 5. Verdict
- **Works, positive result.** On v3 val+test, in-plane pose error 4.1 -> 1.8 mm / 0.62 -> 0.37 deg, auto k = 1 median APE 28.4 -> 23.4 % (GT 21.2), signed bias -12.6 -> -7.0 %. Same direction on train (28.0 -> 25.9, bias -13.7 -> -2.4) with a config that was chosen on train. MF3D clean poses: not worse (10.1 -> 9.7). Real scans: not worse, mean |err| 3.5 -> 2.0 % on 4 items. Synth, MF3D and real scans all agree in direction; the earlier negative ICP / PnP results do not transfer because this is a joint multi-view solve with the z / tilt error already removed.
- 3 DOF is enough; 6 DOF adds nothing measurable (train median 26.0 vs 25.9, mean worse).
- Robust to every tuned knob (prior, gate, match scale): flat within 0.2 mm.
- Caveats: (1) per-item changes are mixed (85 better / 73 worse on train, 68 / 34 on val+test); the median moves because the systematic negative bias shrinks, and the mean (heavy-tailed, tiny items) does not reliably improve. (2) Residual gap to GT: median 23.4 vs 21.2, bias -7.0 vs +0.4: aligned error is still 1.8 mm vs 0. (3) A weak absolute prior leaves the global trajectory offset free: one val+test scene moved a view by 29 mm (median per-scene maximum 6.8 mm), harmless to the carve but would matter for anything tied to absolute pose. (4) Needs texture: 18 % of MF3D scans (54/299) had < 3 matched pairs and fall back to PC; on real scans there were 1200+ pairs. (5) Oracle masks and 24-view synthetic scans only; on val+test the 8 and 12 mm gates give the same FC result.

## 6. Proposed change for the mf3d session (text diff, not applied)
New file `pipeline/foodscan/feature_correct.py` = `feature_correct`, `_features`, `_match`, `_rodrigues` verbatim from `pipeline/eval/drift_feature_correct.py` (needs `cv2` with SIFT, `scipy`; the plane step from `plane_correct.py`, see drift_correct.md section 6, must run first). Defaults are the tuned ones except `offsets=(1, 2, 3, 4, 6, 12)`; for dense real scans (150-300 views) the pair count is ~1200-1700 (run time not measured separately; the whole real-scan step ran in a few minutes), so a stride of the offsets (or subsampling views to <= 60) is worth considering.
```diff
--- a/pipeline/foodscan/run_meal.py
+++ b/pipeline/foodscan/run_meal.py
@@ def run(scan_dir, ..., plane_correct: bool = True, feature_correct: bool = True):
     if plane_correct and volume in ("auto", "carve") and len(scan.frames) >= 8:
         from .plane_correct import correct_poses
         P, _ = correct_poses(scan)
         for f in scan.frames:
             f.T_cw = P[f.index]
+        if feature_correct:                 # in-plane x, y, yaw from SIFT matches; falls back to P if too few matches
+            from .feature_correct import feature_correct as _fc
+            P, _ = _fc(scan, P, offsets=(1, 2, 3, 4, 6, 12))
+            for f in scan.frames:
+                f.T_cw = P[f.index]
@@ argparse
+    ap.add_argument("--no-feature-correct", action="store_true")
```
Same placement as the plane correction (before fuse, labels and carve). Keep the gate as mf3d has it.

## 7. Not tried / left open
LightGlue / SuperPoint (SIFT sufficed); a relative-only (gauge-fixed) prior; handling of dynamic objects (none in these scans); a variant that also uses the matched points of the food itself with its own mask (all matches are used; the food is a small part of the image area).
