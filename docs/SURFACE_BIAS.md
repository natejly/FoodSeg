# Surface-level bias budget of the shipped geometry stage (surfbias)

Status 2026-12-03. Section 0 (design, definitions, hypotheses, fix arms, decision rules) was committed (a3ace8fd) BEFORE any item was scored. The cluster login is down, so everything was run LOCALLY on the other session's read-only mirror (`/home/nate/data/foodseg`, venv `foodseg-cls`, 5 workers, nice 15): DEV 40 scenes, rungs B, P, NP, PJ, NPJ. Sections 2-3 (budget, rung gaps, jitter) are measured; sections 4-5 (dish arms, fixes) and the recipe-v2 robustness are NOT done yet (see their placeholders). Reproduction check: the strict per-item median APE of this run's own volumes is B 16.6 (docs/DISH_SURFACE.md stock: 16.7), P 10.9 (10.9), NP 7.1 (7.1), so the runs are the stored pipeline.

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

### 0.7 Fix arms v2 (declared 2026-12-03 ~10:30, after the DEV budget and BEFORE any nightgen row or any fix was scored)
Scope per the coordinator: hidden volume (shape-aware) first, shell second, bowls third; "far" belongs to FARFIX. All corrections replace the two pipeline terms by models of observable features of the carve survivors (`eval.surfbias_hfix`: `V' = V_final + hidden_ml - H(x) - shell + S(x)`; plane-closing items unchanged; nothing from the truth at inference).
* Data: fit on nightgen TRAIN (35 local scenes, GT masks, oracle names, learned correction off; tag `ng`), rungs B, P, NP POOLED (a fix that only works at one rung is a compensation); carve-path items only. Features from the survivors grid: footprint, survivors volume V, convexity (V / hull volume), wedge (taper volume under the widest layer), height, flare of the lowest layers, lowest camera elevation (`hull_feat.elev_lo`), food kind, dish type. Fit: Huber (0.10) of the relative error, bounded >= 0 for H.
* H models (section `surfbias_hfix` docstring): H0 re-fitted phi x footprint (control), Hc convexity, Hw wedge, Hs geometric undercut extrapolation (perimeter x h^2 x cot(elevation)), Hk per food kind, Hb per dish type, Hcw, Hcs. Selection: lowest 5-fold out-of-fold median APE on nightgen TRAIN with folds grouped by food name, pooled over the three rungs; ties (within 0.3 points) go to the model with fewer parameters.
* Shell given the chosen H: Sscale (one scale on the derived shell), Soff (shell = 0), Ssig (interface area x (c0 + c1 x measured depth noise sigma)); same selection rule.
* Check on DEV-40 (never used for selection; tag `f1`, rungs B, P, NP): per-item strict / per-name / per-scan APE and signed bias, per-component before / after tables (hidden_model, shell, hidden group, total), paired change with scene-clustered CI, plate vs bowl, convex vs concave. The FIX decision rule of 0.4 applies (improvement at >= 2 of 3 rungs, no rung significantly worse).
* Freeze: the selected (H, S, constants) are written to `$LOCAL/surfbias/STATUS.md` and to this section BEFORE the DEV-40 check is read. The held-out score (nightgen s93 / s97 val + held-out, or TEST scenes N % 4 in 2, 3) is run once after freezing and is PENDING: neither is available locally.
* Bowls (23.6 % vs 16.9 % APE at B): analysis only: stock vs `a_p70` vs `oracle_s` component tables for plates and bowls, paired; whether the chosen H closes the gap is reported on the `f1` rows (the dish arms are re-run with features only if time allows).

**FROZEN 2026-12-03 ~11:15 (written before `dev_check.md` was produced or read; `results/surfbias/fix/{cv,frozen}.json`).** Nightgen train, 35 scenes, 319 carve items pooled over B / P / NP; stock out-of-fold median APE there 9.84 %. Hidden-model CV (5 folds grouped by food name, median APE pooled over rungs): H0 9.43, Hc 9.35, Hw 9.43, Hs 9.66, Hk 10.85, **Hb 9.08**, Hcw 9.35, Hcs 9.35 (the wedge coefficient is 0 in Hw / Hcw / Hcs; Hcw and Hcs reduce to Hc). Selected by the rule: **Hb** (a separate clearance for plates and bowls: H = 2.62 mm x footprint on plates, 3.27 mm on bowls; the stock phi is 1.19 mm x the hull-feature footprint). Shell CV: keep 9.08, Soff 9.38, Sscale 9.38 (fit s = 0), Ssig 8.87: within the 0.3 tie band of the best, so **keep the shell** (fewer parameters). Frozen arm = Hb + stock shell. No shape feature (convexity, wedge, undercut geometry, food kind) beat a per-dish-type constant under grouped CV on this training set.

### 0.5 Step 2 mechanism test
Fuse with GT poses + the jitter above (rungs PJ, NPJ) and compare the component budgets with P / NP (paired, same items). The prediction H5 is stated above; the budget difference P - PJ answers which component pose jitter moves, NP - NPJ separates it from sensor noise.

### 0.6 Step 4 robustness
Repeat the headline B / NP budgets on recipe-v2 nightgen scenes (`recipe: v2` in the manifest: s95 / s96 / s97xxxx) and on a re-finalized `lidar_v3` variant if `$S/lidarsim/` has one by then. Criterion: a component whose median moves by more than its bootstrap CI between sensor models cannot be calibrated in simulation.

## 2. The budget (DEV, 40 scenes, GT masks, oracle names, learned correction off; median [scene-clustered 95 % CI], % of the item's true volume)
Files: `results/surfbias/dev/budget.{md,json}` (B, P, NP, strata, Spearman matrices, paired rung changes), `dev_PJ/`, `dev_NPJ/`. Per-item rows (components in mL, areas, offsets): `/home/nate/data/foodseg_main/surfbias/out/stock/<rung>/*/<scene>.json`. Rows sum to the item's signed error to 1e-14 mL (`check_sum`). N: B 121 items, P and NP 122 (items owned by more than one GT item are skipped; none were at P / NP).

| component | rung B | rung P (GT poses) | rung NP (GT poses + clean depth) |
|---|---|---|---|
| signed error, median | +12.0 [5.2, 18.8] | +9.6 [5.1, 16.6] | +3.0 [-0.6, 8.5] |
| strict per-item APE | 16.6 [12.6, 22.6] | 10.9 [9.2, 16.7] | 7.1 [5.3, 9.3] |
| support | -0.0 [-0.5, 0.6] | 0.0 [0.0, 0.5] | 0.1 [0.0, 0.3] |
| top (visible, up-facing) | -0.7 [-2.0, 0.8] | -2.7 [-4.2, -1.6] | -0.9 [-1.1, -0.6] |
| side (visible, lateral) | +3.2 [0.8, 4.9] | -2.2 [-3.4, -1.2] | -1.9 [-2.1, -1.5] |
| bottom_vis | +1.6 [1.0, 2.1] | +0.6 [0.3, 1.2] | -0.0 [-0.1, 0.0] |
| hidden (unseen underside / sides left in the hull) | +7.5 [5.9, 10.3] | +9.3 [7.1, 11.0] | +7.1 [5.1, 9.8] |
| far (survivors > 4 mm from any true surface) | +5.1 [3.0, 8.8] | +2.9 [1.9, 5.5] | +1.0 [0.6, 1.8] |
| shell (derived shell model, signed as applied) | +2.8 [1.1, 4.3] | +3.9 [3.4, 4.7] | +0.7 [0.5, 1.2] |
| mesh_closing (plane-closing items only) | 0 median, mean -6.0 | 0 | 0 |
| hidden_model (`frac`, subtracted) | -8.8 [-11.3, -6.4] | -5.9 [-7.0, -5.6] | -5.7 [-6.7, -5.1] |
| residual (truth discretisation + clamps) | 0.0 | 0.0 | 0.0 |
| groups: surface (top+side+bottom_vis+shell) | +9.5 [4.0, 14.6] | -1.1 [-3.3, 2.3] | -1.9 [-2.6, -1.2] |
| groups: hidden (hidden + hidden_model) | -0.2 [-3.3, 1.7] | +2.5 [1.0, 4.9] | +0.9 [-0.1, 3.0] |
| groups: contamination (far + neighbour + deep) | +5.1 [3.3, 8.2] | +2.7 [1.6, 5.1] | +0.9 [0.4, 1.7] |
| mean normal offset, top / side / hidden surface (mm) | -0.11 / +0.45 / +1.50 | -0.60 / -0.37 / +1.83 | -0.17 / -0.26 / +1.42 |
| support error (pipeline floor above true dish, mm) | +1.68 [0.98, 2.32] | +0.98 [0.65, 1.43] | +0.95 [0.70, 1.25] |

Medians of components do not add to the median total (medians); the groups are per-item sums.

What it says.
1. **The fused / carved surface is not inflated.** The visible top sits -0.2 mm (NP), -0.6 mm (P) and -0.1 mm (B) from the truth, the lateral surface -0.3 / -0.4 / +0.5 mm: the carve erodes the observed surface when depth is noisy, and the derived shell model (positive here: it ADDS volume, `carve_model_ml > carve_raw_ml`) hands part of it back (+3.9 % at P against +0.7 % at NP). There is no TSDF-fattening signature to correct: the reported volume does not use the TSDF mesh in carve mode.
2. **The error is the hidden volume.** At every rung the survivors hold a median +7 to +9 % of the item's volume in the unseen underside / occluded sides (about 1.4-1.8 mm beyond the true hidden surface). The `frac` term subtracts -5.7 to -8.8 %, so the net hidden group is -0.2 (B), +2.5 (P), +0.9 (NP) %, but item by item the two cancel only partly: Spearman(hidden, total) = 0.86 and Spearman(hidden, hidden_model) = -0.68 at NP; the model is `phi x footprint`, the truth is shape dependent. NP strata: convex items (convexity >= 0.84) hidden + hidden_model = 4.2 - 4.8 = -0.6 %, concave / irregular 10.5 - 6.6 = +3.9 %, signed error -2.3 vs +9.1 %; small items (<= 32 mL) +9.3 % signed, hidden +10.5 % against -8.5 %.
3. **Support is not the median lever but a heavy tail**: median support component 0, mean +2.7-3.1 % (one scene, s902005, has the plane 38 mm off: -21 to -37 mL on three items), support error +1.0 to +1.7 mm (> 0 = floor too high, consistent with docs/DISH_SURFACE.md 1b). Plate and bowl differ little in the component profile (NP APE 5.6 vs 9.5 %, hidden +6.4 vs +8.2 %).
4. **At B 31 % of the items (38 of 121) are not carved at all**: the `auto` gate falls back to plane closing (TSDF-mesh prism minus `UNDERSIDE_K` waste). They are a different estimator: signed -8.4 %, APE 14.1 %, `hidden_model` (here the underside correction) -19.0 %, side +10.8 %, mesh_closing (mesh prism smaller than the cell-max prism) mean -6.0 %. The 83 carved items at B: signed +18.8 %, APE 18.8 %, surface group strongly positive. So the B median (+12 %) is a mixture of two biased estimators of opposite sign, not one calibrated bias.
**Which scenes / items the B column covers.** The published B column covers all 40 scenes (121 items; one P / NP item is not scored at B because of a multi-GT merge). An earlier aggregation (83 items / 28 scenes) had silently dropped the 12 scenes whose items took the plane-closing path (no carve capture); `surfbias_run` now captures that path as well (cap prism of the item points with every candidate kept; the TSDF-mesh prism minus that prism is the `mesh_closing` term, the underside correction is booked in `hidden_model`), and the 12 B scenes were re-run. Paths at B: carve 83 items in 28 scenes, plane closing 38 items in 12 scenes (the scenes are disjoint: the gate decides per scene). The same items at every rung (`results/surfbias/dev/budget.md`, section "B items that took the ... path"):

| items | rung | signed % | APE % | top | side | hidden | hidden_model | shell | far |
|---|---|---|---|---|---|---|---|---|---|
| B carve path (83) | B / P / NP | +18.8 / +12.7 / +5.8 | 18.8 / 14.2 / 8.1 | -1.5 / -2.2 / -0.8 | +1.2 / -1.8 / -1.8 | 8.5 / 9.9 / 8.7 | -6.3 / -6.1 / -5.9 | 4.4 / 3.9 / 0.7 | 5.8 / 4.0 / 1.6 |
| B plane path (38) | B / P / NP | -8.4 / +2.4 / -2.5 | 14.1 / 10.0 / 6.8 | +1.0 / -4.5 / -1.0 | +10.8 / -3.6 / -2.0 | 5.7 / 7.2 / 4.9 | -19.0 / -5.7 / -5.2 | 0.0 / 4.1 / 0.7 | 4.2 / 1.9 / 0.4 |
(CIs in the file.) So on the carve items the pose + depth gap is 18.8 -> 14.2 -> 8.1 % APE and on the plane-path items 14.1 -> 10.0 -> 6.8; the bias sign of the B column differs by path (+18.8 vs -8.4 %).

5. **No cancellation to exploit.** var(total) / sum var(components) = 1.08 (B), 1.43 (P), 1.36 (NP) (> 1: the components are on balance positively correlated, not cancelling). The cancellation that docs/DISH_SURFACE.md found is between the signed MEANS (support too high -1.7 mm vs hidden / surface excess), not between per-item errors.

## 3. Rung gaps and the pose-jitter mechanism (paired, same items; median % of V_true [CI])
| change | surface | hidden | contamination (far) | support | total |
|---|---|---|---|---|---|
| B -> P (GT poses; 121 items) | -4.2 [-15.0, -1.3] | +1.6 [0.7, 6.8] | -0.8 [-2.0, -0.2] | +0.2 [0.0, 0.9] | +1.2 [-0.8, 3.6] (median signed; APE 16.6 -> 10.9) |
| P -> NP (clean depth; 122) | -1.2 [-2.9, 0.1] | -1.1 [-1.8, -0.8] | -1.4 [-2.2, -0.7] | 0.0 | -5.0 [-6.9, -1.1] |
| P -> PJ (+ synthetic jitter 1.3 mm / 0.4 deg) | -2.6 [-2.8, -1.8] (top -1.8, side -2.5, shell +2.1) | 0.0 [-0.3, 0.2] | +0.4 [0.1, 0.9] | 0.0 | -1.6 [-2.8, -0.1] |
| NP -> NPJ | -3.9 [-5.0, -2.0] (top -2.5, side -4.2, shell +3.7) | +0.4 [-0.3, 0.8] | +0.9 [0.4, 1.6] | 0.0 | -2.0 [-3.4, 0.4] |
APE: PJ 12.5 [8.2, 17.3] vs P 10.9; NPJ 10.6 [8.2, 14.7] vs NP 7.1.
* **Pose jitter erodes the visible surface** (top and side go negative; the carve removes voxels that frame-to-frame misregistration makes look 'seen past'); the shell model compensates a part (+2 to +4 %); support does not move; hidden does not move. Jitter does NOT widen footprints or inflate the top.
* The jitter alone costs +1.6 points of APE at P and +3.5 at NP (volume sign flips towards under-estimate on top of a +3 % bias). The real B -> P gap is not this: B has MORE positive surface components than P (surface group +9.5 vs -1.1 %): the exported-pose drift (smooth, 1-2 deg frame error, 93 % smooth; the attribution to drift is an inference, no drift-only arm was run) probably widens the carved footprint (side +3.2 vs -2.2 %), adds 'far' (+5.1 vs +2.9) and routes 31 % of items to plane closing. Jitter-like (random) pose error and drift-like (smooth) pose error have opposite signs here.
* Clean depth (P -> NP) removes about 1 point each of surface erosion, hidden and far contamination: the 11 -> 7.4 gap is a spread of small terms, the largest being the noise-driven 'far' and hidden excess, not one component.
* Caveats: B inherits the 1-2 mm ICP registration (the sum is exact, the split between top / side / support is not); the truth solid is reconstructed from samples (calibrated to the mesh volume, offset 0-0.4 mm); the jitter is a model of the measured residual (i.i.d. per frame), real jitter has temporal structure; DEV only; 28 of 40 scenes carried B carve items and 12 plane items before the gate (the gate depends on the frame / noise, so the B split by path is not an A/B).

## 4. Dish arms, 5. Fix arms, recipe-v2 robustness: NOT YET RUN
`chain.sh` (dish arms `a_p70`, `oracle_s` at B, NP, P) is queued locally; F1-F4 follow. See `/home/nate/data/foodseg_main/surfbias/STATUS.md`.

## 6. Predictions graded (section 0.3)
* H1 (net top offset at NP within +-0.3 mm; positive and larger at B / P): HALF WRONG. NP top -0.17 mm [-0.23, -0.09] (in range); but B -0.11 [-0.40, 0.20] and P -0.60 [-0.77, -0.37] are negative, not positive: noise erodes the top, it does not inflate it.
* H2 (side positive and the main source of the +12 % B bias on small items): WRONG as stated. Side is +0.45 mm at B only (carve path +1.2 %, plane path +10.8 %), negative at P (-0.37) and NP (-0.26); the B bias on small items is hidden volume (+9.7 %, strata table) plus contamination, not the lateral extent.
* H3 (hidden - hidden_model flips sign with convexity; phi not universal): CONFIRMED at NP: convex -0.6 %, concave +3.9 %.
* H4 (the pose + depth gap sits in top and side, not support): PARTLY. Support does not move (0.0-0.2); B -> P is the surface group and the plane-closing fallback; P -> NP is spread over surface, hidden and far (about 1 point each), top / side alone are not it.
* H5 (jitter moves top / side, not support): CONFIRMED (top -1.8 %, side -2.5 %, support 0.0), with the sign opposite to the 'blur widens things' expectation.

## 7. Minimal real measurement that would calibrate each component (specification, independent of any result)
The simulator cannot fix constants that depend on the sensor (top inflation and edge behaviour follow the LiDAR noise / edge model, `docs/LIDAR_SIM_V3.md`). With the phone on the same capture protocol (24-48 frames, orbit, a plate and a bowl from the dish set, table as usual), scan: (1) a machined 50 mm cube and a 40 mm-diameter x 40 mm cylinder (aluminium or matt-sprayed, nominal volume from calipers to 0.1 mm) on the plate and in the bowl, 5 placements each: flat faces give the top offset (normal incidence, then tilted 30 and 60 deg on a wedge) and the lateral offset (vertical walls) separately, because the true edge position is known to 0.1 mm; (2) a 60 mm sphere (bearing ball or polished-and-sprayed ball), 5 placements: curvature dependence of the top and side offsets and the hull model, and a known zero underside overhang below the equator (a pure hidden-volume case); (3) the same sphere on a 3 mm acrylic spacer ring: a known hidden underside of fixed volume, calibrating phi; (4) the empty plate / bowl with a 5 mm gauge block standing on the dish floor, and the cube on a 2 mm shim: support height error against a known step; (5) a thin 3 mm x 80 mm disc (a coaster) for the thin-food regime. Score with `eval.surfbias_budget` after registering the scan to the known solid (the object is rigid and analytic, so the truth solid is exact and no mesh reconstruction is needed). Each component then has a calibration object: top <- cube top, side <- cube / cylinder wall, curvature <- sphere, hidden / phi <- sphere on spacer, support <- gauge block and shim. The minimum is the cube + sphere + spacer (about 15 scans).
