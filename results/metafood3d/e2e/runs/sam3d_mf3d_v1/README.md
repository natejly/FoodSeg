# sam3d_mf3d_v1: SAM 3D shape fit vs current `--volume auto` on MetaFood3D (oracle masks, A runs)

SAM 3D is used for **shape only** (never its own scale or volume). The fit is the midterm one: SAM 3D pm mesh from one view + mask, placed in the scan world,
rescaled to the fused-LiDAR extent (extent_matched, `improve/baseline.py`), rigid ICP onto the item's fused points, clipped at the support plane, voxel-filled, median over 8 frames
(`mf3d_sam3d_eval.fitted`). 290 non-bowl objects (299 minus 9 bowls, whose mask includes the bowl), 8 views each (24-frame orbit scans, elevation 15-85 deg), GT = exact mesh volume
(sheet volume where the mesh is not watertight; 125 watertight). dev / test = alphabetical category split (even index dev: 139 objects / 52 categories; test 151 held out), as `mf3d_geom_select`.
Nothing was tuned on dev: the methods are fixed, dev is reported next to test.

Methods: **auto** = `run_meal --volume auto` of the working tree with CARVE_SHELL_MM = 0.7 (re-run, `auto_shell/raw`); **fit** = the shape fit above (clipped); **fit (no clip)** = REPORT.md row "a pm/ext median";
**ext3** = extent + height scale variant. d / f / h and the auto-SAM blends were dropped (they mix SAM 3D volume back in).

## Headline (signed % = (est - GT) / GT)

| split | method | n | median signed | mean signed | median APE | MAPE (95% CI) | p90 APE |
|---|---|---|---|---|---|---|---|
| dev | auto (carve + shell 0.7) | 139 | +3.4 | +14.1 | 5.5 | 16.6 (11.0-23.3) | 42 |
| dev | SAM 3D shape fit | 139 | +2.0 | +4.3 | 12.6 | 19.1 (15.0-24.3) | 39 |
| dev | SAM 3D no clip | 139 | +2.8 | +5.3 | 13.0 | 19.3 (15.3-24.4) | 38 |
| dev | SAM 3D ext3 | 139 | +16.2 | +20.3 | 18.6 | 26.1 (20.3-33.6) | 45 |
| **test** | auto | 151 | +2.3 | +15.8 | **4.5** | 18.4 (10.9-27.7) | 34 |
| **test** | SAM 3D shape fit | 151 | -0.5 | +6.4 | **13.0** | 24.0 (17.3-32.1) | 45 |
| **test** | SAM 3D no clip | 151 | +0.7 | +9.6 | 12.7 | 26.3 (17.3-37.9) | 44 |
| **test** | SAM 3D ext3 | 151 | +12.2 | +26.0 | 15.6 | 32.9 (21.2-48.1) | 50 |

The shape fit is essentially unbiased in the median (+0.4 % over all 290), like the real-scan (REPORT.md) and isolated-rigid-synth results, but it is **not more accurate than carving**:
median APE 13.0 vs 4.5 on held-out. MAPE is closer (24 vs 18) only because carving has a heavy tail on 'plate' items (below). Per-view N: median APE 18.7 / 17.2 / 14.3 / 12.8 for N = 1 / 3 / 5 / 8 views (plateau not yet reached; 8 is the default).

## By shape type (type from the GT: pile = kind pile/topping/leaves; flat = height/length < 0.3; irregular = GT box-fill < 0.45; else rounded single)

Held-out (test); dev in `tables.md`. median signed % / median APE %:

| type | n (dev/test) | auto | SAM 3D shape fit | ext3 |
|---|---|---|---|---|
| rounded single | 21 / 46 | -2.7 / 2.9 | +0.8 / 9.1 | +3.4 / 8.7 |
| flat | 38 / 37 | +8.6 / 8.6 | -1.2 / 20.1 | +14.4 / 15.9 |
| pile | 30 / 21 | +19.3 / 19.3 | -2.2 / 20.7 | +27.6 / 29.4 |
| irregular | 50 / 47 | +2.7 / 4.0 | -1.0 / 9.7 | +18.3 / 18.7 |

- The extent-matched fit is unbiased in every class (median -2 to +1 %). The ext3 variant (adds the height term) over-estimates flat / pile / irregular by +14 to +28 %: do not use it. The v1 synth finding that SAM 3D runs low on soft piles (-64 %) does **not** reproduce here
  once the extent scale is taken from clean-pose scans; piles are noisy (MAPE 47 %) but not biased.
- Carving (auto) still over-counts piles (+19 %) and flat items (+9 %); the fit does not have that bias but has 2-5x the scatter, so it is not a better volume estimator on any class except piles, where they tie (median APE 19 vs 21, CIs overlap).
- Rounded singles: auto 2.9 % median APE vs fit 9.1 %.

## Shape fit quality vs the GT mesh (the actual purpose of SAM 3D)

Per object the median over its 8 views; table = median over objects. Fitted surface = outer voxel surface of the clipped, filled mesh (voxel pitch about extent/64, so ~1 mm of the numbers is voxelisation).
GT hidden points = surface samples not seen from any of the 26 camera centres (`mf3d_sam3d_gt.py`; in the scan world, no registration needed). Box-fill = volume / (horizontal-PCA box x height).

| group (test, n) | chamfer mm | F@3mm | hidden-pt dist mm (mean / median) | GT box-fill | fitted box-fill |
|---|---|---|---|---|---|
| all (151) | 3.10 | 0.61 | 4.45 / 3.71 | 0.41 | 0.44 |
| rounded single (46) | 2.28 | 0.73 | 3.30 / 2.87 | 0.53 | 0.54 |
| flat (37) | 3.14 | 0.60 | 4.16 / 3.14 | 0.37 | 0.53 |
| pile (21) | 4.36 | 0.47 | 5.91 / 4.01 | 0.21 | 0.26 |
| irregular (47) | 3.25 | 0.57 | 4.99 / 4.69 | 0.35 | 0.39 |

- The underside (hidden) error is 3-6 mm, 2.9 mm on rounded singles; comparable to or slightly above whole-surface chamfer, so the hidden side is reconstructed about as well as the visible side. There is no like-for-like underside number for auto (it closes straight down to the plane / carves; it has no hidden-surface estimate), so "SAM 3D underside better than closing" is not measured here.
- Box-fill diagnostic: the fitted mesh is **too full** for flat items (0.53 vs GT 0.37) and a bit too full for irregular (0.39 vs 0.35) and piles (0.26 vs 0.21); only rounded singles match (0.54 vs 0.53). Spearman(volume error, fitted fill - GT fill) = +0.41, Spearman(error, GT fill) = -0.18. The prior is too round/blocky for thin or concave food, which is the failure the nvsynth session saw (there as a deficit; here as occasional large over-estimates after extent matching).
- Worst cases (`fig_worst.png`): baked beans, meatloaf, hashbrown, asparagus, bacon, all thin objects where fill is 0.04-0.08 (GT) but the fitted mesh is 0.25-0.4 (+100 to +411 %). Beans and meatloaf scans also have the plate in the mask (non-bowl plates are not excluded), which hurts auto (+289 / +533 %) as much as the fit.

## Top1 (single overhead frame; carving impossible) - `top1/`

8 identical copies of one overhead frame; 1 SAM 3D view per object. All 290:

| method | median signed | median APE | MAPE |
|---|---|---|---|
| auto (= plane closing, /1.28 etc.) | +4.9 | 12.5 | 26.1 |
| SAM 3D shape fit (1 view) | +9.7 | 23.4 | 36.7 |
| SAM 3D ext3 | +2.7 | 16.3 | 35.4 |

One overhead view gives a worse fit than the plane volume model; shape quality drops (chamfer 5.0 mm, hidden-point 7.0 mm vs 3.4 / 4.4 on the orbit). Not recommended; the underside from one view is what the plane model already does as well.

## Conclusion and what integration would take

SAM 3D does **not** clearly win on MF3D held-out: fit median APE 13.0 vs auto 4.5 (rounded singles 9 vs 3). It is unbiased and a usable shape source (chamfer 2.3-4.4 mm, hidden side 3-6 mm), but as a volume method carving on 24-view orbit scans with clean poses is more accurate.
The case for SAM 3D is the underside / completed shape (for mass via a closed mesh, thickness, density by shape), not whole-volume APE on this benchmark. The only place it ties auto is piles, where both are poor.

Integrating into `run_meal` as an optional `--shape sam3d` step would need:
- **Inputs:** per item, 8 well-spread frames: RGB, the item mask at 960x720, LiDAR depth (conf >= 1, resized), K scaled to 960 (`960 / imageWidth`, not a fixed 0.5), ARKit pose, the fitted support plane, and the item's fused points (lift labels).
- **Cost per item:** 8 SAM 3D pm inferences, median 4.9 s each on H100/H200 (about 40 s) plus model load (about 1 min per process), peak 18 GB allocated / 23 GB reserved VRAM; CPU about 40 s per item for placement, ICP and voxel fill. Needs Hopper (`gpu:h100|gpu:h200`; B200 lacks nvcc). For a 3-item meal that is a few minutes of GPU. The env and weights are the `$PROJ/envs/sam3d`, `src/sam-3d-objects` already used by the sbatch scripts.
- **Failure modes seen:** (1) voxel fill leaks: trimesh `.fill()` left SAM 3D meshes hollow in about half the MF3D views (volume 3-6x low). The fix is in `improve/common.fill_voxels` (close by 2 voxels, fill at 3 resolutions, take the median volume); the earlier unfixed run had median -47 % bias. This probably also contributes to the per-view spread of 45-100 % in REPORT.md. (2) Thin / flat / concave food gets a too-full mesh (fill 0.53 vs 0.37), giving +100 to +400 % on bacon / meatloaf / asparagus / beans. (3) Plates in the item mask inflate every method. (4) Single-view (top1) fits are weak. (5) Needs the extent from the fused cloud, so a badly covered cloud (the synth case) gives a bad scale.

## Process notes / bugs found

- `build_views.py` and `fusion.scan_frames` hard-coded `K * 0.5` (1920-px assumption); MF3D scans are 960 px wide. Fixed to `960 / imageWidth` (real scans unchanged). A first batch of SAM 3D outputs with the wrong K was discarded.
- The first complete run used `.fill()` (hollow bug, median -47 %). A second run with only closing at one resolution still left about half the objects with some hollow views (median -24 %). Final numbers use `fill_voxels` (closing + 3 resolutions); the intermediate rows are not kept in the repo.
- Adapter: GT masks (480x360) upscaled nearest to 960x720, lift.npz and auto raw JSONs from the integrated_v1 A runs (same lift as run_meal), plane from `build_views`. Items with pose noise are not included (these scans have exact poses), so absolute numbers are optimistic vs real scans.
- Code: `pipeline/eval/mf3d_sam3d_{prep,gt,eval,report}.py`, `scripts/bouchet/sam3d_mf3d.sbatch`; cluster copy `$PROJ/pipeline_sam3d_mf3d`, data `$PROJ/data/sam3d_mf3d{,_top1}` (views, sam3d_out, gt, rows_fix), auto re-run `results/.../sam3d_mf3d_v1/auto_shell/raw`. Rows here: `rows/` (orbit), `rows_top1/`.
- Figures: `fig_scatter_test.png` (estimate vs GT, held-out), `fig_type_fill.png` (signed error by type, fitted vs GT box-fill), `fig_hidden_dist.png`, `fig_worst.png`.
