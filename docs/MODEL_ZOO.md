# Model zoo: open-source models for per-item food volume on plated scenes (zero-shot screen)

Status: family A and B-VGGT complete as screens (2026-12-02/03). Family A (depth) and the VGGT part of family B are screened; family C and D are not run; see "Not run".
Everything here is a zero-shot screen with no tuning on the scenes. Nothing is adopted. `foodscan/` is untouched.

**Caveat for every table: the scenes are synthetic renders (MetaFood3D meshes, Blender), so image-based models see render-domain RGB and the "LiDAR" is a simulated sensor. A gain here would be necessary, not sufficient; a loss here is weak evidence about real scans for models trained on real data.**

## Test bed and conventions

* DEV scenes only: 12 pilot scenes s901000-s901011 (sparse, 2-5 items) + 13 crowded scenes s902000, 01, 04, 05, 08, 09, 12, 13, 16, 17, 20, 21, 24 (N % 4 in (0,1)). s902025 was dropped (regenerated after its SAM dump). 25 scenes, 79 scored GT items. Test scenes (N % 4 in (2,3)) untouched. List: `$P/zoo/lists/dev_all.txt`. **n = 79 items is small: CIs are wide, a real 3-point effect is not detectable. Read the direction and the direct depth/pose errors, not the medians' third digit.**
* Volume path (unchanged for every arm): SAM 3 "single food item" replay (C1: merge none, covote, columns) from the cached dumps, shipped `run_meal` (ARKit poses with its gate, `volume="auto"`), oracle names, then the frozen learned correction `stack_sam_v2.pkl` (`corr`). `raw` = same run before the learned correction. Driver `eval.zoo_run` = `eval.volseg_run` with the depth directory swapped (rung `Z<method>`), scorer `eval.volseg_score` (strict per-item = `eval.honest_metric`, scene-clustered bootstrap 5000, paired deltas vs the unmodified scan `base` on identical scenes and masks). The scorer is the one written by the "volseg" agent.
* Learned correction was trained on older non-MetaFood3D renders; on these 25 scenes it makes the baseline worse (corr 18.0 vs raw 15.0 per-item). Both are reported; the headline for a depth swap is the paired delta, in both variants.
* Direct depth metric: error vs `gt/depth_clean` on the 256x192 LiDAR grid (the only grid where truth exists), valid = clean > 0, LiDAR confidence high. Models that output RGB resolution are area-averaged down. The HR variants are therefore judged at LiDAR resolution: **sharper depth edges at RGB resolution cannot be measured here and were not fed to the pipeline** (the pipeline reads the 256x192 grid; `Scan(depth="depth_hr")` was not exercised).
* Per-name totals in `volseg_score`: only the "owner-named" column is meaningful; the "pipeline item names" column compares the pipeline's SAM prompt names with GT names and is near 100 % for all arms including the baseline (naming mismatch in the scorer, unexplained, not used).

## Family A: depth upgrade

Baseline raw LiDAR on this test bed: MAE 2.53 mm all pixels, 2.25 mm on item pixels (bias +0.74), 5.26 mm on depth-edge pixels.

| model (version) | licence / research use | install | replaces | depth MAE mm all / item / edge [95 % CI, scenes=25] | volume per-item strict median, corr [CI]; paired delta | volume raw (no learned corr); delta | s/scene (24 frames), GPU GB | verdict | main failure |
|---|---|---|---|---|---|---|---|---|---|
| raw LiDAR (base) | | | | 2.53 [2.05, 3.27] / 2.25 [2.00, 2.52] / 5.26 [4.20, 6.79] | 18.0 [11.4, 21.8] | 15.0 [11.0, 23.3] | | reference | |
| guided filter (He), RGB-guided, r=2 | n/a classical | numpy/cv2 | LiDAR depth | 2.64 / 2.65 / 5.13 (all +0.12 [+0.05, +0.20]; item +0.40 [+0.33, +0.47]) | 19.7 [11.2, 27.9]; +1.7 [-5.2, +10.9] | 17.8; +2.7 [-2.4, +5.4] | 1.1, 0 | neutral to hurts | smooths item surfaces, item bias +0.74 -> +1.19 mm |
| 3x3 median of valid LiDAR | n/a classical | numpy | LiDAR depth | 2.52 / 2.24 / 5.18 (item -0.01 [-0.02, -0.00]) | 17.0 [12.5, 23.0]; -1.0 [-2.9, +3.0] | 15.4; +0.3 [-0.9, +2.2] | 1.5, 0 | neutral (a null, no measurable change) | none |
| Prompt Depth Anything ViT-L (`depth-anything/prompt-depth-anything-vitl`, PromptDA repo 74fbce05), 1008x756 input, zeros in prompt | Apache-2.0 (HF card + repo); yes | OK (PYTHONPATH source) | LiDAR depth | 16.59 [14.40, 19.86] / 14.73 / 24.34 | 28.3 [21.1, 39.3]; +10.3 [+2.0, +25.4] | 51.1; +36.1 [+20.8, +56.0] | 4.7, 3.3 | hurts (see lf row for the corrected prompt) | invalid (zero) prompt pixels corrupt PromptDA's per-frame min-max prompt normalisation: filling them (next row) halves the depth error, which confirms the cause; raw volume bias -51 % |
| PromptDA ViT-L, 1008x756, invalid prompt pixels filled with the nearest valid value (`promptda_lf`; choice made after the zeros-in-prompt run scored 16.6 mm; the only post-hoc change in the screen) | Apache-2.0; yes | OK | LiDAR depth | 8.43 [6.54, 11.46] / 7.71 [6.73, 8.81] / 13.26 [9.46, 19.40]; item bias +7.45 mm | 16.9 [11.6, 23.3]; -1.2 [-5.8, +7.1] | 13.9; -1.2 [-8.7, +5.9] | 4.6, 3.3 | neutral on volume (CI wide), worse on depth | still 3x the raw LiDAR error and a +7.5 mm bias on item pixels; best of the learned models on volume but no gain |
| same, 1904x1428 input (`promptda_l_hr`), zeros in prompt | same | OK | LiDAR depth | 16.02 [14.01, 18.40] / 14.21 / 23.34 | 24.8 [15.2, 31.3]; +6.8 [-1.8, +15.5] | 43.3; +28.3 [+11.2, +40.1] | 23.7, 24.8 | hurts | as above |
| MoGe-2 ViT-L (`Ruicheng/moge-2-vitl`, repo MoGe), monocular metric | MIT; yes | OK | LiDAR depth | `_raw` (own metric scale): 571.9 mm MAE (unusable, ~0.5 m scale error on a 0.4 m scene); `_al` per-frame affine fit to LiDAR: 31.28; **`_fz` affine + smooth LiDAR residual: 7.41 [4.44, 11.96] / 5.06 / 15.02** | `_fz` 22.4 [15.7, 30.2]; +4.4 [-1.3, +12.7] | 17.7; +2.7 [-5.5, +9.5] | 1.4, 3.3 | hurts / no gain | monocular fine structure is worse than the sensor at 2.5 mm; affine alignment cannot fix its per-region shape error |
| Depth Anything V2 Metric Indoor Large (HF `-Large-hf`) | HF card states no licence; upstream Large is CC-BY-NC-4.0 by my memory (unverified); research use only | OK | LiDAR depth | `_al` 23.27; **`_fz` 5.96 [3.28, 10.66] / 4.98 / 12.05** | `_fz` 18.2 [14.0, 22.4]; +0.1 [-4.5, +6.7] | 14.2; -0.8 [-9.9, +5.5] | 1.9, 3.3 | neutral volume, worse depth | same |
| Depth Anything V2 Metric Indoor Small (HF `-Small-hf`) | card states no licence; upstream Small Apache-2.0 by my memory (unverified) | OK | LiDAR depth | `_raw` 618; `_al` 27.84; `_fz` 6.67 / 6.31 / 12.74 | not run (depth already worse than raw) | | 1.0, 3.3 | hurts (depth only) | same |
| MoGe v1 (`Ruicheng/moge-vitl`, cached) | MIT; yes | could not run: checkpoint / repo-code mismatch (size mismatch in the depth head with current MoGe `moge.model.v1`) | | not measured | | | | could not run | |
| Prompt Depth Anything ViT-S | Apache-2.0 | could not run: `from_pretrained` builds ViT-L by default (size mismatch); not retried | | not measured | | | | could not run | |

`_fz` = monocular depth, affine-fitted per frame to the valid LiDAR (2 trimmed least-squares passes), plus the gaussian-smoothed (sigma 8 px) LiDAR residual: the LiDAR sets the low frequencies, the model the fine structure. All choices fixed before any number was seen except the PromptDA prompt fill (below).

Findings family A (interim):
1. On this test bed the simulated LiDAR is already accurate (2.5 mm MAE). Every model-based replacement has a larger error against `depth_clean` than the raw sensor, and every classical filter is a null. Nothing screened reduces depth error at the LiDAR grid.
2. Volume: no arm improves the per-item median; the point estimates are above the baseline for guided, PromptDA, MoGe-2; the Depth-Anything-V2 fusion and the median filter are indistinguishable from baseline. All paired CIs include 0 except PromptDA (zeros-in-prompt version) which is significantly worse.
3. The LADDER says noise-free depth is worth -3.7 [-6.4, -0.2] on 174 scenes; this screen cannot see a gain of that size with n = 79 items, and no screened model reduces the depth error that the ladder's oracle removes, so the oracle gain is not approached.

4. PromptDA with the invalid prompt pixels filled (`promptda_lf`) is the best learned model: depth 8.4 mm (still 3x raw), volume paired delta -1.2 [-5.8, +7.1] (corr) / -1.2 [-8.7, +5.9] (raw), i.e. not distinguishable from the baseline. Only its depth-map error is measurable here; its claimed advantage (RGB-resolution edges) was not exercised, because depth_clean and the pipeline's depth grid are both 256x192. On real iPhone LiDAR, which is noisier than this simulation, the verdict could differ: that is what the PLATED_RESEARCH proposal 2 asks and this screen does not answer. HR input (1904x1428) did not help (24.8, +6.8 [-1.8, +15.5], with the zeros bug).

## Family B: feed-forward multi-view geometry (pose refinement)

| model | licence | install | N scenes | camera-centre RMS error vs true poses, mm [CI] | rotation error deg | verdict | notes |
|---|---|---|---|---|---|---|---|
| ARKit-drift poses (input) | | | 25 | 18.24 [15.26, 21.29] | 2.99 [2.41, 3.63] | reference | |
| VGGT-1B (`facebook/VGGT-1B`, repo 860abec7 weights), RGB only 518x392, one global Sim3 fit to the ARKit centres | CC-BY-NC-4.0 (HF card): research use ok, not commercial | OK | 25 | 17.78 [15.30, 20.45]; paired vs ARKit -0.46 [-1.77, +0.82] | 3.69 [3.08, 4.38]; paired +0.71 [+0.16, +1.28] (worse) | neutral (translation), hurts (rotation) | 0.9 s/scene, 8 GB. Oracle bound (Sim3 fit to the TRUE centres, unusable at run time): 10.05 mm, 1.76 deg, so even its intrinsic accuracy is far from the sub-mm needed for 2 mm depth. Volume with these poses NOT run (direct pose error is not lower). |

What it changes relative to the rejected COLMAP: nothing useful here. It needs no texture (renders are low-texture, where SIFT/COLMAP failed), but its error (10 mm even after an oracle alignment) is above the drift it would repair. The ladder already shows poses alone are worth +0.2 [-1.5, +2.1].
Not run in B: MASt3R / DUSt3R / MASt3R-SfM, MapAnything (CC-BY-NC; code imports on the cluster, `$P/zoo/src/map-anything`, weights cached `facebook/map-anything`, not executed), Depth Anything 3 multi-view. Reason: time; VGGT is the same class of model and failed to beat the drift. Unverified whether MapAnything with the LiDAR depth and ARKit poses as inputs does better.

## Not run (families C, D, E)

C (TRELLIS MIT, Hunyuan3D-2 "other", InstantMesh Apache-2.0, TripoSR MIT licences from their HF cards; PoinTr family): NOT RUN. The LADDER bounds the benefit: replacing the group total with the GT total (a perfect hidden-volume model for the scene total) moved the median by -0.7 [-4.0, +3.3] on 174 scenes, and SAM 3D oracle fusion with the GT mesh did not beat carve + `frac` (RESEARCH_HISTORY). That bounds expectation; it is not a measurement of these models.
D (Mask3D, SAI3D, MaskClustering, Segment3D, Grounded-SAM 2, SAM 2.1, OWLv2+SAM): NOT RUN here, owned by the segbench agents (`pipeline/eval/segmethods/`). The ladder's GT partition between items (-6.6 [-10.4, -3.3]) is the largest single term, so this is where the remaining volume gain is, not depth.
E: nothing cheap and plausible found beyond the above.

## Reproduce

Code (branch worktree-state-of-work-and-fixes): `pipeline/eval/zoo_depth.py` (methods, direct metric), `zoo_depth_score.py`, `zoo_run.py` (volume replay with an alt depth dir), `zoo_pose.py`, `zoo_pose_score.py`; `scripts/bouchet/zoo_cpu.sbatch`, `zoo_gpu.sbatch`. Cluster: `$P/zoo/` (STATUS.md, lists, gtinfo.json, score/, depth_all.md, pose_all.md, src/{PromptDA,MoGe,vggt,map-anything}), `$S/zoo/{depth,runs,pose,dump}`, env `$P/envs/zoo_depth` (clone of `thesis` + transformers, PromptDA/MoGe/VGGT through PYTHONPATH, utils3d). Deploy with `git archive HEAD pipeline scripts data results/plated_volume/frozen` into `$P/zoo/code_<sha8>`; export CODE before building ARGS (bash expands `$CODE` in the same `export` line to empty: that bug cost one failed batch).
