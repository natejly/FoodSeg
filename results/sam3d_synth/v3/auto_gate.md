# Why the auto-carve gate fell back on 35 % of v3 items (13-15 % in v2)

Analysis only. Code read-only (volume.py `auto_carve`: >= 8 views, azimuth gap <= 210 deg, 0.3 <= sigma_hat <= 8 mm). Scripts: `pipeline/eval/auto_gate_split.py`
(offline, rows), `auto_gate_whatif.py` + `scripts/bouchet/auto_gate.sbatch` (Slurm, private code copy `autogate/repo` = s3d_repoB1; train prep root
`data/sam3d_synth_v3_gatetr`, 59 of 176 v3 train scenes, ARKit poses), `auto_gate_report.py`. Raw rows: `auto_gate_whatif_{train,valtest}.json` here.

## 1. Which condition fails

Only one: **sigma_hat > 8 mm**. Views and azimuth gap never fail, sigma_hat < 0.3 mm never happens. The gate checks views, then gap, then sigma, and every
fallback `why` string in result.json is the sigma one, so there are no overlaps (the coordinator asked for overlaps: the overlap matrix is empty).
Recomputed with the real functions on the 50 v3 val/test scans (`auto_gate_whatif.py`): 24 views in every scan, azimuth gap 22-76 deg (median 34), sigma_hat > 8 mm in 17/50 scans.

| | v2 (12 views/scan) | v3 (24 views/scan) |
|---|---|---|
| scans failing | 6 / 50 (12 %) | 17 / 50 (34 %) |
| items failing, the 116 items kept by the report | 17 (15 %) | 41 (35 %) |
| views < 8 | 0 | 0 |
| azimuth gap > 210 deg | 0 | 0 |
| sigma_hat < 0.3 mm | 0 | 0 |
| sigma_hat > 8 mm | 17 / 6 scans | 41 / 17 scans |
| sigma_hat median (mm), sigma_true median | 5.1, 2.8 | 6.2, 2.8 |

(The 13 % in the brief is the unfiltered item rate; 15 % on the 116 matched items.) v3 train (G build, GT poses): 2/265 items fail.

## 2. Cause: ARKit pose drift accumulating over 24 views. Not physics, not lift_bodies

- sigma_hat is the table-residual spread about zero (`depth_noise_sigma`), so a per-view depth offset from pose error counts as noise. True sensor sigma is 2.8 mm in both versions; sigma_hat is 5-6 mm.
- Same scenes with ground-truth poses (`sam3d_synth_v3_drift/G`, same 50 scenes): sigma_hat median 3.47 mm, **0/50 fail**. With the exported (drifted) poses: 6.23 mm, 17/50 fail. v2 with GT poses: 3.48 mm (same as v3), so physics changes (contact, settling, lift_bodies) do not move sigma_hat at all. The coordinator's guess (contact/occlusion) is refuted: the table pixels the estimator uses are away from the food.
- Per-view depth-offset RMS correlates 0.85 with sigma_hat (v3 val/test); sigma_hat vs per-scan pose error corr 0.6 in both versions.
- Pose noise parameters are identical in v2 and v3 gt.json (same random walk: 1.6 mm / 0.13 deg steps, momentum 0.57, 5 % jumps; same lidar params). What changed is the generator's view count, **12 -> 24 views** (`provenance.n_views`). A random walk grows with frame index: median translation error by frame third (mm) is 1.5 / 5.6 / 9.2 in v2 and 3.2 / 9.9 / 13.7 in v3; RMS over a whole scan 6.9 mm (v2) vs 11.6 mm (v3), but over the **first 12 frames of v3 only 6.4 mm**, i.e. v2. Plane fit tilt follows (median 0.39 deg v2, 0.62 deg v3; GT poses 0.04 deg).
- So the fallback rate is a property of the longer simulated trajectory, not a pipeline regression. Real scans are 100+ frames, but real ARKit drift is usually better behaved than this sim (real replays: sigma_hat 5.5 and 4.4 mm, pass; MF3D sim orbits: sigma_hat 2.0-2.4 mm).

## 3. Gated-set comparison (116 matched items, median APE %, auto k=1.0 / plane envelope of B1)

| set | n | v2 auto | v3 auto | v2 plane | v3 plane |
|---|---|---|---|---|---|
| all | 116 | 27.7 | 30.9 (+3.1) | 40.5 | 37.2 (-3.3) |
| pass in both v2 and v3 | 69 | 25.4 | 26.9 (+1.5) | 36.2 | 31.7 (-4.5) |
| pass v2, fail v3 | 30 | 24.5 | 44.4 (= plane) | 44.5 | 44.4 |
| fail v3 (any v2) | 41 | 34.2 | 43.9 | 45.5 | 43.9 |

Roughly half of the +3.1 regression is the gated set: the 30 items that carved in v2 and fell back in v3 went from 24.5 to 44.4 (they are 26 % of the items). On the 69 items that carve in both, auto
is only 1.5 points worse while plane improved 4.5 points, so auto's advantage over plane on the common set shrinks from 10.8 points (v2) to 4.8 (v3), mostly because plane got better, and a small residual
auto regression remains (larger accumulated drift also raises the carve margin in v3 for items that still pass). Item selection effects are not zero either (the v2 and v3 renders differ, only ids are matched).

## 4. Would a looser threshold help? (chosen on train, v3 val/test shown once as confirmation)

TRAIN root is the ARKit-pose prep of 59 v3 train scenes (the existing `sam3d_synth_v3_drift_train` G build has GT poses, sigma_hat 1.9-5.6 mm, 263/265 pass, so it cannot show the drift effect and was not used for the threshold).
Train fallback with the current gate is 21 % of items (sigma_hat>8: 42 items); val/test 38 %.

### TRAIN (arkit poses, 59 scans): 202 items, 59 scans, gate fallback now 21% of items (sigma_hat>8: 42 items)

| candidate | median APE all | mean APE all | signed med all | median APE on sigma_hat>8 items | signed med on those |
|---|---|---|---|---|---|
| plane | 39.0 | 122.5 | +0.7 | 38.1 | -0.2 |
| gate now (k=1, sigma<=8) | 29.8 | 78.9 | -8.2 | 38.1 | -0.2 |
| k=1 forced, sigma<=10 | 29.8 | 76.6 | -12.6 | 31.7 | -21.1 |
| k=1 forced, sigma<=12 | 29.8 | 76.6 | -13.0 | 31.7 | -21.1 |
| k=1 forced, sigma<=15 | 29.8 | 75.7 | -13.0 | 31.7 | -22.6 |
| k=1 forced, sigma<=99 | 29.8 | 75.7 | -13.0 | 31.7 | -22.6 |
| k=1, margin cap 4 mm, no sigma bound | 30.8 | 71.3 | -19.3 | 36.6 | -31.8 |
| k=1, margin cap 6 mm, no sigma bound | 29.2 | 74.2 | -14.6 | 33.7 | -26.9 |
| k=1, margin cap 8 mm, no sigma bound | 29.2 | 74.9 | -13.0 | 32.4 | -24.7 |
| k=1.5, margin cap 8 mm | 28.5 | 77.3 | -9.8 | 32.4 | -24.7 |
| within-view sigma, k=1.0 (gate 0.3-8 on it) | 32.3 | 73.5 | -17.2 | 36.7 | -28.5 |
| within-view sigma, k=1.5 | 29.7 | 76.9 | -12.1 | 34.7 | -25.4 |
| fixed margin 2 mm | 36.6 | 67.2 | -25.6 | 43.7 | -36.7 |
| fixed margin 3 mm | 33.2 | 69.2 | -22.4 | 40.4 | -34.3 |
| fixed margin 4 mm | 30.5 | 71.4 | -19.3 | 36.6 | -31.8 |
| fixed margin 6 mm | 29.2 | 75.1 | -13.5 | 33.7 | -26.9 |

### VAL+TEST (confirmation only): 142 items, 50 scans, gate fallback now 38% of items (sigma_hat>8: 54 items)

| candidate | median APE all | mean APE all | signed med all | median APE on sigma_hat>8 items | signed med on those |
|---|---|---|---|---|---|
| plane | 36.9 | 117.6 | -5.3 | 41.1 | -13.4 |
| gate now (k=1, sigma<=8) | 30.3 | 104.2 | -11.2 | 41.1 | -13.4 |
| k=1 forced, sigma<=10 | 29.3 | 103.0 | -14.7 | 35.7 | -24.4 |
| k=1 forced, sigma<=12 | 28.6 | 99.6 | -13.7 | 35.7 | -24.2 |
| k=1 forced, sigma<=15 | 29.3 | 99.7 | -14.1 | 36.3 | -24.2 |
| k=1 forced, sigma<=99 | 29.3 | 99.7 | -14.1 | 36.3 | -24.2 |
| k=1, margin cap 4 mm, no sigma bound | 33.3 | 93.3 | -22.0 | 43.4 | -34.8 |
| k=1, margin cap 6 mm, no sigma bound | 30.5 | 97.4 | -16.5 | 39.6 | -29.2 |
| k=1, margin cap 8 mm, no sigma bound | 29.3 | 99.3 | -14.5 | 37.2 | -25.6 |
| k=1.5, margin cap 8 mm | 27.8 | 101.0 | -12.0 | 37.2 | -25.6 |
| within-view sigma, k=1.0 (gate 0.3-8 on it) | 34.3 | 99.4 | -19.6 | 44.4 | -31.4 |
| within-view sigma, k=1.5 | 30.1 | 103.0 | -14.0 | 39.6 | -26.6 |
| fixed margin 2 mm | 41.1 | 87.2 | -30.1 | 48.7 | -43.7 |
| fixed margin 3 mm | 36.8 | 90.2 | -24.9 | 45.8 | -38.1 |
| fixed margin 4 mm | 32.9 | 93.5 | -21.3 | 43.4 | -34.8 |
| fixed margin 6 mm | 30.2 | 98.6 | -14.5 | 39.6 | -29.2 |


Reading:
- Raising the sigma_hat upper bound from 8 to 10-12 mm (or removing it: max observed sigma_hat is 11.5 mm) lowers median APE on the affected items 38.1 -> 31.7 (train) and 41.1 -> 35.7 (val/test), leaves
  the all-item median at 29.8 on train (28.6-29.3 vs 30.3 on val/test) and cuts the mean 78.9 -> 75.7 (train). The gain is small and it moves signed bias from -8 to -13 % (carving with a 6-11 mm margin
  still removes shell, now on top of the already under-estimating hidden volume).
- A margin cap (min(k sigma_hat, 6-8 mm), no bound) is about equal on train (29.2) but the cap at 4 mm is worse. Re-estimating sigma_hat within views (drops the per-view offsets) is worse (32.3): the offsets are real error that the margin has to cover.
- k=1.5 with an 8 mm cap is best on train (28.5) and val/test (27.8) but MF3D showed k=1.5 worse, so **no k change recommended** without MF3D evidence; the gate fix below does not need it.
- Not recoverable by thresholds: the 42 items stay at ~32 % APE. Fixing pose drift (odometry/anchor poses before the gate, `Scan(poses="anchor")`) is the real route; not tested here.

### Effect on MF3D held-out and the two real scans
The sigma_hat bound only acts for sigma_hat > 8 mm. MF3D integrated_v1 auto orbit: sigma_hat 5/50/99/max percentiles 1.99 / 2.01 / 2.19 / 2.36 mm (A and B, 299 runs each); max azimuth gap 46 deg; top1 runs fall back on views (< 8), not sigma.
Real scans (real_replay): sigma_hat 5.5 mm (146 views, gap 201 deg) and 4.4 mm (104 views, gap 162 deg), both pass. So raising the upper bound to 12 mm changes **zero** MF3D or real outputs by construction; no rerun needed. Do not loosen the azimuth gap: the first real scan is at 201 deg of 210.

## Suggested diff (not applied; volume.py is owned by the footprint session)

```diff
--- a/pipeline/foodscan/volume.py
+++ b/pipeline/foodscan/volume.py
@@ def auto_carve(views, sigma, centre, plane, min_views=8,
-               max_gap_deg: float = 210.0, sigma_range=(0.0003, 0.008)) -> tuple[bool, str]:
+               max_gap_deg: float = 210.0, sigma_range=(0.0003, 0.012)) -> tuple[bool, str]:
```
Rationale: 8 mm was meant to reject broken depth, but sigma_hat is inflated by pose drift (sigma is measured about zero); with drift the carve margin k sigma_hat (up to 11 mm) is the intended protection. Verify by rerunning
`auto_gate_report.py` (train rows) after the change; MF3D/real unaffected as shown above. Expected gain is modest (median 38 -> 32 % on the affected ~20-38 % of items).
