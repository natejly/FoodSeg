# GS_RECON: optimisation-based RGB-D reconstruction with joint pose refinement as the geometry source

Status: in progress (2026-12-03). Every number below comes from a file under `results/gsr/` (cluster copies under `$S/gsr/`); anything without a file is marked as not measured.
Code: `pipeline/eval/gsr_common.py`, `gsr_diffvox.py`, `gsr_gs2d.py` (2D surfels, gsplat), `gsr_arms.py` (harness arms `gsrc_*`, geometry evaluation), `gsr_analyze.py`, `gsr_curve.py`, `gsr_gtcheck.py`; tests `pipeline/tests/test_gsr_diffvox.py`, `test_gsr_gs2d.py`, `test_gsr_gt.py`; scripts `scripts/bouchet/gsr_*.sbatch|sh`.

## BUG found on the way: GT poses of frame-subset scans (2026-12-03)

**Function.** `gt_poses(sd, rows)` in `pipeline/eval/sam3d_synth_drift.py` (line 46). It recovers the true camera poses from the stored exported poses by regenerating the drift random walk: `perturb_poses([eye]*len(rows), rng([seed, scene_idx, 7]), PoseNoiseParams(**gt.json pose_noise))`, then `G_k = A D_k^-1 A^-1 E_k`. Callers reach it through `posefix_poseerr.load_scene` -> `posefix_harness.scene_poses` (`G`), `volseg_run.setup` (rung P / NP writes these as the poses), `posefix_consist`, `posecorr_split_run`, `zoo_pose`.

**When it is wrong.** The regenerated walk equals the exported drift only if the rows are ALL frames of the generator's scan, in order, and the exported poses used the gt.json noise parameters. It is wrong when (a) the scan is a strided or otherwise reduced subset of the generator's frames (`eval.tdsim_views.make_subset`: `lidar_n12|24|48_orig`; the walk is indexed by row number k instead of the frame number idx[k]), and (b) the drift of the variant was regenerated with scaled steps (`_resc`, also at 96 frames: gt.json keeps the unscaled parameters). It is exact for the standard 24-view scans (frames = generator frames, unscaled) and for `lidar_n96_orig`.

**Measured** (`results/gsr/gtcheck/gtcheck.json`, `python -m eval.gsr_gtcheck`: harness G vs the spec truth `world_to_arkit @ true c2w[gt_frame_map]`; frame by frame, raw, no alignment):

| list | scenes | max difference |
|---|---|---|
| DEV, all 40 GT-mask scenes (`$P/volseg/lists/all.txt`, includes the 25 posefix c1 scenes) | 40 | 0.000 mm, 0.0000 deg |
| TEST, 29 scenes (`$P/heat/lists/test_single.txt`) | 29 | 0.000 mm, 0.0000 deg |
| tdsim main, 24-view LiDAR scans (`$P/tdsim/lists/lidar.txt`) | 57 | 0.000 mm, 0.0000 deg |
| dense `lidar_n96_orig` | 11 | 0.000 mm, 0.0000 deg |
| dense `lidar_n12_orig` / `n24_orig` / `n48_orig` | 11 each | up to 90 / 102 / 76 mm and 20 / 16 / 13 deg (median over scenes of the per-scene median 31 / 32 / 22 mm) |
| dense `lidar_n12|24|48|96_resc` | 11 each | up to 70 / 63 / 76 / 101 mm and 15 / 14 / 16 / 24 deg (medians 15 / 15 / 15 / 19 mm) |

**Callers (graphify + grep over `pipeline/` and `scripts/`)**

| caller | inputs it was run on | status |
|---|---|---|
| `posefix_*` (poseerr, resid, harness `scene_poses`, arms icp / pg / col / dn / bias / level, rungs P and NP, `posefix_consist`) | DEV c1 (25 scenes), rot-scaled copies of them (their `source_of` is the unperturbed 24-view scan) | NOT affected: G exact on all 40 DEV and 29 TEST scenes. `docs/POSE_DEPTH_REFINE.md` numbers do not change. |
| `volseg_run.setup` rung P / NP and everything that uses it (`heat_*`, `dishfit_*`, `corrfit_*`, `cropname_*`, `integrate`) | 24-view scans | NOT affected (same check). |
| `zoo_pose.py` (VGGT poses vs GT, `docs/MODEL_ZOO.md`) | 25 DEV scenes | NOT affected. |
| `posecorr_split_run`, `sam3d_synth_drift` main | 24-view scans | NOT affected. |
| `tdsim_*` (`tdsim_run`, `tdsim_odo_diag`, views study) | they use `tdsim_run.gt_cameras` (spec based, with `gt_frame_map`) | NOT affected. `docs/TRUEDEPTH_SIM.md` pose numbers stay. The views study ran rung B only (no rung P). |
| `mvsgeo_*` (`mvsgeo_sfm.gt_poses` -> `tdsim_run.gt_cameras`; `mvsgeo_run` oracle `gt_pose` arm; `mvsgeo_eval` rotation errors at 12 / 24 / 48 / 96 views) | dense scenes, all N | NOT affected: it already avoids the bug (its docstring says so); `test_gsr_gt.py` checks that its function and `gsr_common.spec_gt_poses` agree to 1e-12 on a dense subset. `docs/VOLE_MVS.md` numbers do not change. |
| `realcheck_posearms` | real scans | overrides `scene_poses` (no GT). |
| **gsrecon (this track)** | the frame-count curve on the dense scenes | **affected, fixed**: `gsr_common.gt_poses` (spec first, fallback to the harness only when the rows are the full scan, raises for a subset without spec). The first pose numbers of the curve job (init error 5-18 mm that looked like a failed refinement) were computed with the wrong G and are discarded. |

Not checked: other lists that nobody listed above (nightgen / simv2 scans are 24-view full scans with unscaled noise, so the same exactness holds by construction, but they were not in the check). Anyone who runs any `gt_poses`-based rung on a stride subset, a prefix-truncated scan or a rescaled variant must use `eval.gsr_common.gt_poses` or `eval.tdsim_run.gt_cameras`.

**Regression test.** `pipeline/tests/test_gsr_gt.py`: (synthetic) spec truth picked with `gt_frame_map` is exact for a stride-4 subset with unscaled and with rescaled drift, while the harness reconstruction is off by more than 1 mm; the full 24-frame scan agrees to 1e-9; a subset without spec raises. (real data, cluster paths) one dense scene: every stored exported pose of the stride-4 subset equals `world_to_arkit @ D_idx @ true_idx` with D from the full 96-frame walk to 1e-9, harness G off by more than 5 mm, `tdsim_run.gt_cameras` equal to the spec truth to 1e-12; one 24-view DEV scene: harness G equals the spec truth to 1e-9. 6 passed on the cluster (job log `$S/gsr/logs/gsr_gttest-*`).
