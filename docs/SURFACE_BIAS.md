# Surface-level bias budget of the shipped geometry stage (surfbias)

Status 2026-12-03. Written in stages. **Section 0 (design, definitions, hypotheses, fix arms, decision rules) is committed BEFORE any item was scored.** The code, the unit tests (analytic shapes) and the cluster scripts are done; **no scene has been run yet: the ssh control master to Bouchet expired at about 02:00 EST on 2026-12-03 (`Permission denied (keyboard-interactive)`, `~/.ssh/cm/` empty; tested once, not looped) and the run needs the cluster (open3d, the scans).** Sections 2-6 are therefore empty placeholders; no number below the "not yet" markers exists. Sections 1 and 7 are final.

Code: `pipeline/eval/surfbias_{truth,budget,run,agg,fix}.py`, tests `pipeline/tests/test_surfbias_{budget,run,agg,fix}.py` (12 tests, all pass locally), `scripts/bouchet/surfbias_run.sbatch`. Nothing in `pipeline/foodscan/` is edited or added (fingerprint untouched). Cluster: `$P/surfbias/STATUS.md` (status only, file quota), `$S/surfbias/{code_*,out,logs}`, job names `surfbias_*`, CPU `day`.

## 1. What the shipped geometry stage computes (the map from constants to components)

The reported per-item volume with the default stack (`run_meal.py:134-149`: all views, derived shell model, hidden model `frac`, pose refinement, support-local, dish surface `flat`) is NOT a TSDF volume. It is

    V_final = carve(candidates, depth frames) - shell_model - hidden_frac                        (run_meal.py:298-318)

* **Candidate columns** (`volume.carve_item_volume`, volume.py:623-684): plan footprint = 2 mm-cell occupancy of the item's fused points, closed by one cell and hole-filled (`_plan_occupancy`, volume.py:805-817); heights from the support surface (flat plane, raised ring plane, or the `floor` height field of the dish arm, run_meal.py:411-451) up to the cell-MAXIMUM of the item points, holes filled (`cap_to_surface`, volume.py:661-668). The fused points come from the TSDF (`fuse.fuse`, voxel 1.5 mm default `run_meal.py:110`, truncation = open3d default 8 voxels, fuse.py:72-96). So the TSDF enters only through the footprint, the cap and the point labels; the TSDF mesh volume (`volume_envelope_ml`) is reported but is not the reported volume in carve mode.
* **Carve** (`carve_survivors`, volume.py:503-544): a voxel is removed when `min_votes = max(2, ceil(0.05 x n_views))` views see past it by more than `margin = max(1 mm, 1.0 x sigma_hat)` (`CARVE_MARGIN_K/FLOOR/VOTE_FRAC/MIN_VOTES`, volume.py:547-550; sigma_hat = `depth_noise_sigma`, volume.py:553-572). Raw depth, not the TSDF. Survivors that no `owner` point claims are removed (touching neighbours, volume.py:677-680). Undercuts a low camera sees are removed.
* **Shell model** (`carve_shell_model_ml`, volume.py:764-788; `hull_shell_offset`, volume.py:732-761): derived, no fitted constant (scale 1.0): subtracts boundary area x expected net offset (margin shell minus noise erosion). This is the component the older constant `CARVE_SHELL_MM` 0.7 (volume.py:876) replaced; it is OFF in the default stack (only `carve_legacy`).
* **Hidden volume** (`hull_excess.excess_ml`, hull_excess.py:171-182, model `frac`): subtracts `phi x footprint x 1 mm` with phi = 1.19 mm (all views), fitted on procedural analytic shapes + MF3D dev (hull_excess.py:20-21). Empirical constant.
* **Support** under the item: stock band fit used as a flat plane at its median under the item (`dish_surface`, run_meal.py:440-451), the bowl revolution model as a curved floor, else the ring support; `a_p70` / oracle arms through the `dish_fn` hook.
* **Not in the volume**: `UNDERSIDE_K` 0.20 (volume.py:838) applies to the plane-closing path only, never to a carved volume (volume.py:858-859, run_meal `item_volume_result`); `ENVELOPE_RATIO` and `BULK_KIND_SCALE` (density_table.py:256, 292) enter the mass step, not `volume_ml`. The compensating constants of the VOLUME are therefore: margin K/floor/votes, the cap (per-cell max), the one-cell footprint closing, the derived shell scale, phi, and the support rule.

## 0. Pre-declaration

### 0.1 Data and rungs
DEV = the 40 scenes of `$P/volseg/lists/all.txt` (same as `docs/DISH_SURFACE.md`; 122 scored items), GT instance masks, oracle names, learned correction OFF, merge none; items owned by more than one GT item are skipped (n_gt != 1). Rungs: B shipped sensing, P GT poses, NP GT poses + clean depth. Added for step 2: PJ and NPJ = P / NP plus synthetic per-frame pose jitter on the GT poses (rms 1.3 mm in the table plane, 0.2 mm vertical, 0.4 deg, i.i.d. per frame: the measured jitter of the shipped refinement, `docs/POSE_DEPTH_REFINE.md` section 2). TEST (scene number N % 4 in 2, 3) is run ONCE with the frozen fix, after the freeze below. Statistics: scene-clustered bootstrap (seed 0, 2000 resamples), paired where two arms use the same items.

### 0.2 Truth and the exact decomposition
Truth per item = a solid rebuilt from `gt/points.npz` (dense surface samples of the whole item) closed morphologically and thresholded on its signed distance so that its volume equals `gt.json` `volume_ml` exactly (`eval.surfbias_truth`); `cal` records the pre-calibration volume ratio and the applied offset (0-0.4 mm on the cases checked locally: ratio 0.99-1.08). The pipeline's own carve grid is the evaluation grid (2 mm voxels, padded laterally to the truth and downwards 40 voxels): `e = S - f` with S the survivors and f the true occupancy fraction of the voxel (3 x 3 x 3 sub-samples). Then `sum(e) x voxel volume = V_survivors - V_true_on_grid` EXACTLY, and every voxel with `e != 0` is assigned to exactly one component (`eval.surfbias_budget`):

| component | definition | maps to |
|---|---|---|
| support | voxel between the support surface the pipeline used and the true dish surface under it | dish / plane height error (run_meal.py:411-451) |
| top | nearest true surface sample is visible (seen in some frame) and faces up (n . up > 0.5) | cap + carve margin + depth noise + TSDF fattening on the observed top |
| side | visible, faces sideways | lateral extent: footprint closing / dilation, mask-to-geometry registration, edge bleeding |
| bottom_vis | visible, faces down | overhangs a low camera sees |
| hidden | nearest sample hidden (seen in no frame, incl. dish contact: `gt/underside.npz`) | unobserved underside / occluded sides left in the hull |
| neighbour | nearest sample belongs to another item | touching / allocation |
| far | no true surface within 4 mm, pipeline voxel present | flying pixels, mask contamination |
| deep | no true surface within 4 mm, pipeline voxel missing inside the truth | carved too deep |
| shell | `carve_model_ml - carve_raw_ml` | derived shell correction |
| hidden_model | `- hidden_ml` | `frac` hidden-volume subtraction |
| residual | `(V_true on grid - V_gt)` + clamps (`max(., 0.5 V)` rules) | truth discretisation, window clipping |

`V_final - V_gt = sum of the rows`, checked per item (`check_sum`, 0 to 1e-6 in the tests). Each voxel component is also reported split into its positive part (volume the pipeline has and the truth lacks) and negative part. Mean signed normal offsets: `offset_top/side/hidden_mm = component / true patch area` (patch area from the sample count x the solid's marching-cubes area per sample). Also logged per item: footprint of the candidates / survivors / truth (cm2), support height error (mm, pipeline floor minus true dish), survivors' exposed up / lateral face area (the features of the post-hoc fixes), the true prism waste (what a visible-top closure adds over the solid), the carve's removed volume.

Frame: P / NP / PJ / NPJ use the identity (the cloud is built from GT poses); B uses the rigid trimmed ICP of the fused cloud onto the GT samples (1-2 mm residual), so at B the support / top / side split inherits that registration uncertainty (the sum does not). The ICP offset is logged at every rung (`reg_icp_*`) to verify that identity is right at P / NP.

Strata (fixed now): plate / bowl; size tertile of V_true; thin (true p95 height above the true dish <= 15 mm) / thick; convex (convexity = V / hull volume >= the median) / concave. Correlation structure: Spearman of the components in % of V_true, and var(total) / sum var(components) as the cancellation index.

### 0.3 Hypotheses (written before data; each can fail)
H1 the net top offset at NP is within +-0.3 mm (the derived shell model is built for exactly that regime) and positive and larger at B / P (depth noise raises the cap = per-cell max of noisy points and the margin shell survives). H2 the side component is positive (footprint closing by one cell, mask dilation) and is the main source of the +12 % B bias on small items. H3 hidden minus `hidden_model` has a sign that flips with convexity, and phi is not a universal constant. H4 the pose + depth gap (B 15 -> P 11 -> NP 7.4 %) sits in `top` and `side` (blur and widened silhouettes), not in `support`. H5 jitter (PJ vs P) moves top / side, not support. Predictions are graded in section 6, including the wrong ones.

### 0.4 Fix arms (declared before scoring; none uses GT at inference)
Post-hoc linear correction of the per-item volume with the pipeline's own reported quantities (`eval.surfbias_fix`):
`V' = V - k_top A_up - k_side A_lat - z F_surv + (s_shell - 1) shell + (s_hid - 1) hidden_model`.
* F1 surface de-bias: `k_top` (and `k_side`) = the median budget offsets measured on DEV items (mL per cm2 of survivors' exposed area = 10 x mm), applied to the run's own area features.
* F2 footprint de-bias: erosion by the measured lateral bias = `k_side` alone; confidence-aware variant: scaled by the item's `mask_score` bin (low-score items only).
* F3 accurate dish COMBINED with F1 / F2: the frozen `a_p70` arm and the true-shape oracle `oracle_s` of `docs/DISH_SURFACE.md`, re-run through `surfbias_run` (`surfbias_run --arm a_p70|oracle_s`, which wraps `eval.dishfit_run.make_hook` and passes it through `run_meal`'s `dish_fn`), then F1 / F2 applied on top. Each alone breaks the cancellation (`docs/DISH_SURFACE.md` 1c); the question is whether the pair works at B, P and NP.
* F4 few-constant re-fit on nightgen TRAIN (GT masks, `$P/nightgen/manifest.jsonl`, `SPLIT.json`; learned correction off; `corrfit` runs the same pipeline there, `docs/CORRECTION_REFIT.md`): fit `{k_top, k_side, z, s_shell, s_hid}` subsets (`WHICH` in `surfbias_fix.py`) with a Huber loss of the relative error, choose the subset and the Huber scale on nightgen VAL, report nightgen HELD-OUT, DEV (MetaFood3D plated) and once TEST. Run_meal's own `carve_shell_model_scale` hook gives `s_shell` exactly; `s_hid` and the others are post hoc on the recorded per-item terms. Also logged: a TSDF voxel-size sweep (`--kw '{"voxel": 0.001 | 0.002 | 0.003}'`) at NP to test whether the top / side component depends on the fusion voxel.
* Decision rule (fixed now): a change is called a FIX only if the paired per-item APE change vs stock has a scene-clustered CI that excludes 0 on the improving side at least at two of the rungs B, P, NP and is not significantly worse at the third; an arm that helps only at B is a COMPENSATION and is labelled so. Selection on DEV (F1-F3) or VAL (F4) only; TEST once, constants frozen in `$P/surfbias/STATUS.md` before the run. Reports per-item strict, per-name, per-scan volume and signed bias, plate vs bowl.

### 0.5 Step 2 mechanism test
Fuse with GT poses + the jitter above (rungs PJ, NPJ) and compare the component budgets with P / NP (paired, same items). The prediction H5 is stated above; the budget difference P - PJ answers which component pose jitter moves, NP - NPJ separates it from sensor noise.

### 0.6 Step 4 robustness
Repeat the headline B / NP budgets on recipe-v2 nightgen scenes (`recipe: v2` in the manifest: s95 / s96 / s97xxxx) and on a re-finalized `lidar_v3` variant if `$S/lidarsim/` has one by then. Criterion: a component whose median moves by more than its bootstrap CI between sensor models cannot be calibrated in simulation.

## 2-5. Results: NOT YET RUN
(no scene scored; blocker above). To run when the cluster is reachable:
```
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
mkdir -p $S/surfbias/{logs,out} $P/surfbias; # code: git archive HEAD pipeline | tar -x -C $S/surfbias/code_<sha>; git rev-parse HEAD > $S/surfbias/code_<sha>/COMMIT  (scratch, not project)
export CODE=$S/surfbias/code_<sha> ARGS="--list $P/volseg/lists/all.txt --out $S/surfbias/out --rungs B,P,NP,PJ,NPJ --tag stock --caps"; sbatch --array=0-9 --export=ALL scripts/bouchet/surfbias_run.sbatch
python -m eval.surfbias_agg --runs $S/surfbias/out --tag stock --rungs B,P,NP --out results/surfbias/dev   # local, after copying the JSONs
```
Expected run time: about 80-100 s per scene and rung (as `dishfit_run`) plus about 10-30 s scoring: 40 scenes x 5 rungs / 10 tasks about 40-60 min.

## 6. Predictions graded
(placeholder: filled after the run.)

## 7. Minimal real measurement that would calibrate each component (specification, independent of any result)
The simulator cannot fix constants that depend on the sensor (top inflation and edge behaviour follow the LiDAR noise / edge model, `docs/LIDAR_SIM_V3.md`). With the phone on the same capture protocol (24-48 frames, orbit, a plate and a bowl from the dish set, table as usual), scan: (1) a machined 50 mm cube and a 40 mm-diameter x 40 mm cylinder (aluminium or matt-sprayed, nominal volume from calipers to 0.1 mm) on the plate and in the bowl, 5 placements each: flat faces give the top offset (normal incidence, then tilted 30 and 60 deg on a wedge) and the lateral offset (vertical walls) separately, because the true edge position is known to 0.1 mm; (2) a 60 mm sphere (bearing ball or polished-and-sprayed ball), 5 placements: curvature dependence of the top and side offsets and the hull model, and a known zero underside overhang below the equator (a pure hidden-volume case); (3) the same sphere on a 3 mm acrylic spacer ring: a known hidden underside of fixed volume, calibrating phi; (4) the empty plate / bowl with a 5 mm gauge block standing on the dish floor, and the cube on a 2 mm shim: support height error against a known step; (5) a thin 3 mm x 80 mm disc (a coaster) for the thin-food regime. Score with `eval.surfbias_budget` after registering the scan to the known solid (the object is rigid and analytic, so the truth solid is exact and no mesh reconstruction is needed). Each component then has a calibration object: top <- cube top, side <- cube / cylinder wall, curvature <- sphere, hidden / phi <- sphere on spacer, support <- gauge block and shim. The minimum is the cube + sphere + spacer (about 15 scans).
