# sam3d_mf3d_v1: SAM 3D shape fit vs current `--volume auto` on MetaFood3D (oracle masks, A runs)

> **UPDATE 2026-11-10 (evening): all SAM 3D numbers below were re-scored with the corrected `improve/common.fill_voxels` + `voxel_volume` (CPU stage only, same SAM 3D meshes, same scale/ICP code; auto columns unchanged).**
> The previous numbers (held-out fit -0.5 % signed / 13.0 % median APE / 24.0 % MAPE; top1 +9.7 / 23.4 / 36.7) came from a fill whose raw voxel count was dilated (+5-8 % at the coarse resolution) and are **superseded**; the old rows, tables and per_object.csv are kept in `superseded_v0_fill/`.
> Corrected, held-out (n = 151): fit **-12.8 % signed / 15.4 % median APE / 23.0 % MAPE** (auto 4.5 % median APE unchanged). The fit is no longer unbiased: it is low by about 13 %, and the old 'unbiased' claim was partly the fill overshoot cancelling a real low bias.
> Cause of the remaining -13 % was not isolated (UNVERIFIED): candidates are the extent-matched scale and SAM 3D meshes that are too small for flat / pile items; shape-quality numbers (chamfer, hidden-point distance) are essentially unchanged, so the mesh shape itself is not what moved.
> `fig_worst.png` is from the superseded run (it needs the per-view data on the cluster; not regenerated). Sections that quote the old numbers are updated in place below; where an old figure is quoted it is marked 'old'.
> Environment: cluster `envs/thesis` (rows: Slurm 32871551 orbit, 32871552 top1; own code copy `$PROJ/resume_fill/code`), report on the laptop (pipeline/.venv python).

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
| dev | SAM 3D shape fit | 139 | -13.2 | -11.0 | 16.0 | 20.0 (16.9-23.5) | 42 |
| dev | SAM 3D no clip | 139 | -13.6 | -10.6 | 15.9 | 19.7 (16.6-23.0) | 38 |
| dev | SAM 3D ext3 | 139 | -0.9 | +2.0 | 10.8 | 16.7 (12.8-21.7) | 31 |
| **test** | auto | 151 | +2.3 | +15.8 | **4.5** | 18.4 (10.9-27.7) | 34 |
| **test** | SAM 3D shape fit | 151 | -12.8 | -10.3 | **15.4** | 23.0 (18.3-28.1) | 44 |
| **test** | SAM 3D no clip | 151 | -12.6 | -7.8 | 15.5 | 24.6 (18.4-32.6) | 43 |
| **test** | SAM 3D ext3 | 151 | -0.2 | +5.1 | 11.8 | 22.3 (14.5-32.7) | 37 |

Old (superseded, overshooting fill), for reference, n = dev 139 / test 151: fit dev +2.0 / 12.6 / 19.1, test -0.5 / 13.0 / 24.0 (signed median / median APE / MAPE); no clip test +0.7 / 12.7 / 26.3; ext3 test +12.2 / 15.6 / 32.9.

The corrected shape fit is low by about 13 % in the median (-13.0 % over all 290; old, superseded: +0.4 %), and it is **not more accurate than carving**:
median APE 15.4 vs 4.5 on held-out. MAPE is closer (23 vs 18) only because carving has a heavy tail on 'plate' items (below). Per-view N: median APE 17.7 / 18.0 / 16.4 / 15.8 for N = 1 / 3 / 5 / 8 views (the N curve is now flat, 8 is still the default; old: 18.7 / 17.2 / 14.3 / 12.8).
The ext3 variant (extent + height) is now the least biased SAM 3D row (-0.2 % held-out, median APE 11.8), where it was +12 % with the overshooting fill; it is still worse than auto.

## By shape type (type from the GT: pile = kind pile/topping/leaves; flat = height/length < 0.3; irregular = GT box-fill < 0.45; else rounded single)

Held-out (test); dev in `tables.md`. median signed % / median APE %:

| type | n (dev/test) | auto | SAM 3D shape fit | ext3 |
|---|---|---|---|---|
| rounded single | 21 / 46 | -2.7 / 2.9 | -6.2 / 8.0 | -5.1 / 7.2 |
| flat | 38 / 37 | +8.6 / 8.6 | -12.9 / 25.5 | +0.4 / 14.0 |
| pile | 30 / 21 | +19.3 / 19.3 | -20.9 / 30.4 | +1.0 / 18.1 |
| irregular | 50 / 47 | +2.7 / 4.0 | -13.7 / 17.3 | +3.2 / 10.2 |

(Old, superseded: fit +0.8 / 9.1, -1.2 / 20.1, -2.2 / 20.7, -1.0 / 9.7; ext3 +3.4 / 8.7, +14.4 / 15.9, +27.6 / 29.4, +18.3 / 18.7.)

- With the corrected fill the extent-matched fit is low in every class (median -6 % rounded, -13 to -14 % flat / irregular, -21 % piles); the earlier statement that it is unbiased in every class (-2 to +1 %) is superseded. The ext3 variant (adds the height term) is now within +-5 % in median on all four classes (the old +14 to +28 % over-estimate was the fill overshoot). The v1 synth finding that SAM 3D runs low on soft piles (-64 %) reproduces only partly here (-21 % fit, +1 % ext3).
- Carving (auto) still over-counts piles (+19 %) and flat items (+9 %); the fit is now low on those classes (-13 / -21 %) with 2-4x the scatter, so it is not a better volume estimator on any class (piles: median APE auto 19.3 vs fit 30.4 vs ext3 18.1).
- Rounded singles: auto 2.9 % median APE vs fit 8.0 % (old 9.1 %).

## Shape fit quality vs the GT mesh (the actual purpose of SAM 3D)

Per object the median over its 8 views; table = median over objects. Fitted surface = outer voxel surface of the clipped, filled mesh (voxel pitch about extent/64 on leaky meshes and extent/160 otherwise, so ~1 mm of the numbers is voxelisation).
GT hidden points = surface samples not seen from any of the 26 camera centres (`mf3d_sam3d_gt.py`; in the scan world, no registration needed). Box-fill = volume / (horizontal-PCA box x height).

| group (test, n) | chamfer mm | F@3mm | hidden-pt dist mm (mean / median) | GT box-fill | fitted box-fill |
|---|---|---|---|---|---|
| all (151) | 3.02 | 0.61 | 4.36 / 3.73 | 0.41 | 0.38 |
| rounded single (46) | 2.26 | 0.73 | 3.27 / 2.99 | 0.53 | 0.49 |
| flat (37) | 3.19 | 0.60 | 4.19 / 3.10 | 0.37 | 0.44 |
| pile (21) | 4.42 | 0.48 | 5.90 / 4.09 | 0.21 | 0.21 |
| irregular (47) | 3.21 | 0.58 | 4.90 / 4.77 | 0.35 | 0.34 |

(Old fitted box-fill, superseded: all 0.44, rounded 0.54, flat 0.53, pile 0.26, irregular 0.39; chamfer / F@3mm / hidden-point distance are within about 0.1 mm / 0.02 of the old values, so the shape itself did not change, only the volume count.)

- The underside (hidden) error is 3-6 mm, 2.9 mm on rounded singles; comparable to or slightly above whole-surface chamfer, so the hidden side is reconstructed about as well as the visible side. There is no like-for-like underside number for auto (it closes straight down to the plane / carves; it has no hidden-surface estimate), so "SAM 3D underside better than closing" is not measured here.
- Box-fill diagnostic with the corrected fill: the fitted mesh matches the GT fill for piles (0.21 vs 0.21) and irregular (0.34 vs 0.35), is a bit too full for flat items (0.44 vs 0.37) and a bit too empty for rounded singles (0.49 vs 0.53). The earlier reading (too-full mesh for flat / irregular / piles, 0.53 vs 0.37 for flat) came from the overshooting fill and is superseded. Spearman(volume error, fitted fill - GT fill) = +0.41, Spearman(error, GT fill) = -0.04 (old -0.18).
- Worst cases, corrected (all 290 table in tables.md): meatloaf_1 (+272 %), baked_bean_1 (+175 %), hashbrown_2 (+124 %) over-estimates on thin objects where GT fill is 0.04-0.07 (the plate in the mask hurts auto even more: +533 / +289 / +350 %), and under-estimates on hashbrown_1 (-88 %), tuna_salad_1 (-76 %), tortilla_4 (-70 %), baked potato_2 (-68 %). `fig_worst.png` is the old figure.

## Top1 (single overhead frame; carving impossible) - `top1/`

8 identical copies of one overhead frame; 1 SAM 3D view per object. All 290:

| method | median signed | median APE | MAPE |
|---|---|---|---|
| auto (= plane closing, /1.28 etc.) | +4.9 | 12.5 | 26.1 |
| SAM 3D shape fit (1 view) | -6.9 | 19.2 | 30.0 |
| SAM 3D ext3 | -11.8 | 19.2 | 31.1 |

(Old, superseded fill: fit +9.7 / 23.4 / 36.7, ext3 +2.7 / 16.3 / 35.4; auto unchanged.) One overhead view still gives a worse fit than the plane volume model; shape quality is poor (chamfer 5.1 mm, hidden-point 7.1 mm vs 3.3 / 4.4 on the orbit). Not recommended; the underside from one view is what the plane model already does as well.

## Conclusion and what integration would take

SAM 3D does **not** win on MF3D held-out: fit median APE 15.4 vs auto 4.5 (rounded singles 8 vs 3), with a median bias of -13 %. It is a usable shape source (chamfer 2.3-4.4 mm, hidden side 3-6 mm), but as a volume method carving on 24-view orbit scans with clean poses is more accurate.
The case for SAM 3D is the underside / completed shape (for mass via a closed mesh, thickness, density by shape), not whole-volume APE on this benchmark. The only place it ties auto is piles, where both are poor.

Integrating into `run_meal` as an optional `--shape sam3d` step would need:
- **Inputs:** per item, 8 well-spread frames: RGB, the item mask at 960x720, LiDAR depth (conf >= 1, resized), K scaled to 960 (`960 / imageWidth`, not a fixed 0.5), ARKit pose, the fitted support plane, and the item's fused points (lift labels).
- **Cost per item:** 8 SAM 3D pm inferences, median 4.9 s each on H100/H200 (about 40 s) plus model load (about 1 min per process), peak 18 GB allocated / 23 GB reserved VRAM; CPU about 40 s per item for placement, ICP and voxel fill. Needs Hopper (`gpu:h100|gpu:h200`; B200 lacks nvcc). For a 3-item meal that is a few minutes of GPU. The env and weights are the `$PROJ/envs/sam3d`, `src/sam-3d-objects` already used by the sbatch scripts.
- **Failure modes seen:** (1) voxel fill leaks: trimesh `.fill()` left SAM 3D meshes hollow in about half the MF3D views (volume 3-6x low). The fix is in `improve/common.fill_voxels` (close by 2 voxels, fill at coarse resolutions 64/56/48 where the leaks seal, median volume, a div-160 fill used when it agrees; the volume is counted with `voxel_volume`, which removes the dilation of the raw count); the earlier unfixed run had median -47 % bias, and a fill at divs 160/120/100 stayed hollow on these meshes (a fixed 2-voxel closing does not bridge leaks of 1.5-6 % of the extent at fine pitch). This probably also contributes to the per-view spread of 45-100 % in REPORT.md. (2) Thin / flat / concave food can get a mesh that is too full, giving +100 to +270 % on meatloaf / beans / hashbrown (corrected numbers). (3) Plates in the item mask inflate every method. (4) Single-view (top1) fits are weak. (5) Needs the extent from the fused cloud, so a badly covered cloud (the synth case) gives a bad scale.

## Process notes / bugs found

- `build_views.py` and `fusion.scan_frames` hard-coded `K * 0.5` (1920-px assumption); MF3D scans are 960 px wide. Fixed to `960 / imageWidth` (real scans unchanged). A first batch of SAM 3D outputs with the wrong K was discarded.
- The first complete run used `.fill()` (hollow bug, median -47 %). A second run with only closing at one resolution still left about half the objects with some hollow views (median -24 %). Numbers in the first version of this README used `fill_voxels` at divs 100/64/40 with the raw voxel count (about +5-8 % high); the current numbers use the corrected `fill_voxels` + `voxel_volume`; the first version's rows are in `superseded_v0_fill/`, other intermediate rows are not kept.
- Adapter: GT masks (480x360) upscaled nearest to 960x720, lift.npz and auto raw JSONs from the integrated_v1 A runs (same lift as run_meal), plane from `build_views`. Items with pose noise are not included (these scans have exact poses), so absolute numbers are optimistic vs real scans.
- Code: `pipeline/eval/mf3d_sam3d_{prep,gt,eval,report}.py`, `scripts/bouchet/sam3d_mf3d.sbatch`; cluster copy `$PROJ/pipeline_sam3d_mf3d`, data `$PROJ/data/sam3d_mf3d{,_top1}` (views, sam3d_out, gt, rows_fix), auto re-run `results/.../sam3d_mf3d_v1/auto_shell/raw`. Rows here: `rows/` (orbit), `rows_top1/`.
- Figures: `fig_scatter_test.png` (estimate vs GT, held-out), `fig_type_fill.png` (signed error by type, fitted vs GT box-fill), `fig_hidden_dist.png`, `fig_worst.png`.
