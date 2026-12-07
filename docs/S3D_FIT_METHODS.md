# S3D_FIT_METHODS: the fit library, its objective, its constants and the synthetic validation (track MAIN/s3dfit, stage 1b)

Worker's reading of 0.5 to 0.9 of `docs/S3D_FIT.md` and of the planner's two additions of 2026-12-06 (the survey's recipe as a further fit R3, and amendment A1 of `/home/nate/data/foodseg_main/s3dfit/AMEND_A1.md`: pose error in the bench, the silhouette agreement S_sil, the composition V_sil).
Dated 2026-12-06 (CST). **Sections 0 to 3 are the first commit of this document and are committed BEFORE the full sweep is run: the sweep's design (shapes, sizes, cameras, noise, bands, pose errors, starts, seeds, fits per cell) and every definition and constant of the library are fixed here.** Sections 4 to 7 are appended after the sweep, in later commits, and do not change sections 0 to 3 (a change of 0 to 3 would be a dated amendment, not an edit). Synthetic data only: no DEV scene, no TEST scene, no sealed file and no cluster was touched.

## 0. What is delivered and how it is checked

* `pipeline/eval/s3dfit_fit.py`: the library (E0, E0i, R1, R2, R3 and its free-tilt variant R3f, the SDF of a mesh, the three volumes plus V_sil, S_sil, the do-no-harm rule).
* `pipeline/eval/s3dfit_synth.py`: the bench (shapes of exact volume, cameras, ray casting, noise, outline band, carve, hull x height map, pose error, starts, the sweep and its row format).
* `pipeline/tests/test_s3dfit_fit.py`, `pipeline/tests/test_s3dfit_synth.py`; `pipeline/tools/s3dfit_mutants_fit.py` (deliberate defects, section 3.5); `pipeline/tools/s3dfit_dev_runs.py` (the development runs of 2.3).
* Rows and tables: `results/s3dfit/synth/` (CSV and markdown), `results/s3dfit/checks/mutants_fit.json`.
* The library takes no truth: the fits receive a `Shape`, a start `Placement` and a `Scan`; the bench keeps the truth in its own objects (`Scene`, `T_true`), which only the oracle rows `orc` and `E0o` and the error columns read. A test pins the parameter names, the imports of the module (it imports no bench code and opens no file) and that a fit does not change when the scene's declared volume changes.

## 1. Interface (arrays only; metres; world frame; no file format of the pipeline)

```
Shape(verts, faces)                                  # a watertight mesh in its own units and frame; precomputes once (about 1 s): the SDF, the interior lattice, surface samples, the convex hull
Placement(A, t)                                      # x_world = A @ x_mesh + t  (A = s R for a similarity; R2 / R3 add a vertical stretch)
Scan(P, n, d, C, C_affine, sigma=None, sil=None, outline_px=None)
    P (N, 3)       observed item points, world, m
    n (3,), d      the item plane: height = x @ n + d >= 0, the food rests on it
    C (I, J, K)    bool, carve survivors (voxels no frame saw empty); C_affine (4, 4): world position of the CENTRE of voxel (i, j, k) = C_affine[:3, :3] @ (i, j, k) + C_affine[:3, 3]; isotropic voxels
                   (voxels outside the grid are unknown and never penalised; voxels inside the grid and not in C were seen empty)
    sigma          depth noise level, m (default: the floor of 1 mm)
    sil            optional Silhouette = make_silhouette(masks, Ks, Ts): outline rays of the item masks (any resolution; reduced to about 240 px) and the reduced masks, for R3 and S_sil
    outline_px     optional (N,): distance of each point's pixel to the mask outline, px of 960 (R3 only, `use_outline=True`)
fit_e0(shape, start, scan)  fit_e0i(shape, start, scan)  fit_r(shape, start, scan, mode='r1' | 'r2' | 'r3', sil=None, prior=None, guard=None, extra_starts=(), sigma=None, ...)  -> FitResult
volumes(shape, placement, scan, v_base_ml, f_grid=None)   # v_close_ml, v_tight_ml, v_mesh_ml (+ v_sil_ml, v_f_ml with f_grid = (bool grid F, its affine)), read-outs; mL
silhouette_iou(shape, placement, scan.sil)                # S_sil (every FitResult carries it as s_sil)
do_no_harm(res_med_mm, frac_out, s_sil=result.s_sil)      # True = fall back (the caller decides to what); the frozen rule has three conditions (section 5), s_sil=None gives the first two only
```
`FitResult`: `placement`, `objective` and its parts `j_seen`, `j_free`, `j_sil`, `j_prior` (m^2), `res_med_mm` / `res_p90_mm` (median and 90th percentile of the unsigned distance of the observed points to the placed surface), `frac_out` (fraction of the shape's volume that lies in voxels seen empty), `s_sil`, `start` (which start won, `s<factor>_t<turn>` or `x<i>`), `n_starts`, `nfev`, `time_s`, `kappa` (vertical stretch), `failed`, `alts` (R1 only: the restricted-start variants `single`, `scales`, `turns`), `info` (E0: `s_ext`, `hP`, `LP`, `hM`, `LM`, `v_ext_ml`; E0i: `resid_mm`).
The shape's own units and frame do not matter: the SDF is built in a canonical frame (volume centroid, longest bounding-box extent = 1), the optimiser works in world metres, and `Placement` is converted back to the mesh's own frame (test: the same mesh in other units and another frame gives the same placed surface to 1 mm and the same volume to 2 %).

## 2. The fits

### 2.1 E0 and E0i (the existing code, called)

* **E0**: `eval.s3deasy_fit.extent_scale_rel(P, n, d, Qw)` with `Qw` = the 6000 surface samples of `baseline_row` (`trimesh.sample.sample_surface(mesh, 6000, seed=0)` on the mesh as given), placed by the start. The placement is the start with its scale multiplied by `s_ext` about the mean of the samples (as `eval.splat_c_fit.align_one`); the midterm's number is `info['v_ext_ml'] = (s_ext x scale of the start)^3 x local volume` (the local volume is `eval.splat_s3d.s3d_common.local_volume`, the voxel fill of the midterm). E0 places nothing (its translation is the start's), so its `v_close` / `v_tight` are not meaningful; for E0 the volume that counts is `v_ext_ml` (the unclipped mesh volume, the midterm's number = S_ext of `docs/S3D_EASY.md`).
* **E0i**: E0, then `eval.splat_s3d.s3d_icp.icp(Qx, None, P, n, d)` (60 iterations, trim 0.85, scale fixed) on the scaled samples exactly as `align_one` calls it; the legacy ICP raises when no sample is above the table (the three thin-item scenes of `hid_errors.json`): the wrapper returns E0's placement with `failed = True`.
* Identity tests: `s_ext` equals `baseline_row`'s `ext_scale_rel` (to the rounding of the reconstructed affine, 1e-12) and `v_ext_ml` equals its `extent_matched` (1e-9) on a view of `tests/s3deasy_synth.py`; the ICP residual of E0i equals `align_one`'s `resid_mm` (1e-9) and its `ext_scale` equals `s_ext`.

### 2.2 R1, R2, R3, R3f: the objective

Placed shape M: `x_world = A x_c + t` for the canonical shape `x_c`; `phi` = the shape's signed distance (negative inside, canonical units, trilinear lookup in the precomputed grid; outside the grid box the value of the box plus the distance to it). World-metre signed distance of a world point p to M: `r(p) = phi(A^-1 (p - t)) / |A^-T n_phi|` with `n_phi` the unit gradient of `phi` (first order; exactly `s phi` for a similarity A = s R, where it is used without gradient lookups).

```
J = J_seen + LAMBDA_FREE J_free                                  (R1, R2)
J = J_seen + LAMBDA_FREE J_free + LAMBDA_SIL J_sil + J_prior     (R3, R3f)                       all terms in m^2
J_seen  = mean over the best (1 - TRIM) of the observed points of rho_d(r(p_i)),   rho_d(r) = r^2 (|r| <= d), d (2 |r| - d) beyond (Huber),   d = HUBER_K max(sigma, SIGMA_FLOOR_M)
          (the points are P thinned on a voxel grid to about N_OBS cell means; the worst fraction TRIM by |r| is dropped)
J_free  = mean over N_SURF area-uniform surface samples x_k of M of max(0, e(x_k) - tau)^2,   e(x) = dist(x, nearest voxel centre of C or of the unknown region) - voxel/2 (0 inside C, outside the grid),  tau = max(sigma, SIGMA_FLOOR_M)
J_sil   = mean over the outline rays of the item masks of rho_ds(s_k),   s_k = min over SIL_K samples of the ray (|t - tc| <= SIL_SPAN x bounding radius) of r(ray(t))  (parabolic refinement of the minimum),
          ds = max(HUBER_K sigma, SIL_DELTA_MIN_M).  s_k = 0: the ray is tangent to M; s_k > 0: M misses the outline (mask pixels not covered); s_k < 0: the ray goes through M (M falls outside the mask).
J_prior = PRIOR_W ( log(s / s0)^2 + log(kappa)^2 )     s = horizontal scale, s0 = the start's, kappa = vertical stretch s_z / s_xy
support: not a term: the vertical translation is not a parameter; the lowest vertex of M (over the convex hull of the mesh) is put on the item plane (nothing below it, contact exact)
```
* **R1**: parameters (log s, rotation vector (3) about the start's rotation, horizontal shift (2)): 6 free after the support constraint (7 with the vertical shift the declaration counts). `A = s R`.
* **R2**: R1 plus the stretch along the plane normal: `A = (I + (kappa - 1) n n^T) s R`, `kappa` in [0.7, 1.4] (7 free, 8 with the vertical shift). R2 is given R1's solution as an extra start and also competes with it unrefined, so it is never worse than R1 in objective (nesting; test).
* **R3** (the survey's recipe, `docs/S3D_FIT_SURVEY.md` 2: "R1. One-sided carving-consistent fit"): yaw about the plane normal, horizontal shift (2), horizontal scale, vertical stretch: 5 free; **the tilt of the start is kept**; the silhouette term, the prior and the guard `s in [GUARD[0], GUARD[1]] x s0` are on. Seen-surface term one-sided at outlines: when `scan.outline_px` is given and `use_outline=True` the points within `OUTLINE_PX_MIN` px of the mask outline are left out, **otherwise the trim stands in for it (the default; DEV may not have per-point pixel information)**; the bench has no flying pixels, so this switch is implemented and unit-tested but not swept.
* **R3f** ("free tilt"): R1's 6 parameters with R3's silhouette term, prior and guard. It exists to separate what the silhouette term buys from what keeping the tilt costs; it is a read-out, a candidate only if the evidence says so.
* **R2s**: R2's parametrisation with R3's silhouette term, prior and guard (the 8-parameter fit with the silhouette term, A2's "R8 with the terms the document freezes"); nests R3f and R1 through the extra start.
* **R1s**: R1 plus the silhouette term only (no prior, no guard), run only in the pose-error cells to show the effect of the term alone.
* Robustness of the silhouette term to per-frame pose error (planner's item): (i) the residual is the signed tangency distance, not a hull intersection: random per-frame shifts of the outline average out in the sum (an intersection of silhouettes would erode); (ii) Huber loss with threshold `max(2 sigma, 2.5 mm)`, i.e. a tolerance of about 4 pixels of the reduced mask before a ray is down-weighted; (iii) weight 1 per ray against 1 per observed point and 1 per surface sample, so a few shifted frames cannot dominate; (iv) a dead zone or per-frame offsets were not added (no evidence they are needed; the bench measures the effect at 1 and 3 px, section 3.1).

### 2.3 Constants: value and source (the table is checked against the module by a test)

| constant | value | source |
|---|---|---|
| `REACH_M` | 0.004 | `eval.splat_c_fit.DOBS_M`; `docs/S3D_EASY.md` 0.9.9 (the 4 mm reach of S_hid) |
| `X_CLIP` | 0.5 | `eval.s3deasy_fit.HID_CLIP`; `docs/SPLAT_FUSION.md` C.3 (clip of X to [0, 0.5 x survivors]) |
| `TRIM` | 0.15 | `s3d_icp.icp` trim = 0.85 (the ICP of S_hid): the worst 15 % of the residuals are dropped (development runs, 2.3.1: 0 or 0.3 are 1 to 1.5 points better at 3 mm noise; kept as the planner's constant) |
| `SIGMA_FLOOR_M` | 0.001 | `foodscan.volume.carve_margin`: margin = max(1 mm, sigma); the run's own noise estimate replaces sigma when it is given |
| `HUBER_K` | 2.0 | development runs, section 2.3.1 (the median error changes by less than 0.5 points between 1 and 4 sigma at the benign cell) |
| `LAMBDA_FREE` | 1.0 | development runs, section 2.3.1 (x 3 as good as 1, x 0.3 worse in the noisy full-ring cell): equal weight per unit area for the seen surface and the free space |
| `SCALE_STARTS` | (0.8, 1.0, 1.25) | planner, task text and `docs/S3D_FIT.md` 0.5 |
| `TURN_STARTS_DEG` | (0, 90, 180, 270) | planner, task text and `docs/S3D_FIT.md` 0.5 |
| `N_OBS` | (400, 1500) | cost: stage 1 (all starts, short) and stage 2 (the refined ones); a point set of 1500 cell means is dense relative to 1 to 3 mm noise |
| `N_SURF` | (400, 1500) | cost, as above |
| `OUTER` / `NFEV` | (2, 6) / (12, 40) | cost and convergence on the development seeds (the trimmed-IRLS loop stops when the parameters move less than 1e-6) |
| `OUTER_SIL` / `NFEV_SIL` | (2, 4) / (12, 30) | the same for the fits with the silhouette term (dearer evaluations) |
| `SIL_FRAMES` / `SIL_RAYS` / `SIL_WIDTH` | 10 / 36 / 240 | planner: a low-resolution test is enough (masks reduced to about a quarter of 960 px); 360 rays |
| `SIL_K` / `SIL_SPAN` | 12 / 1.1 | samples per ray and the half-window in bounding radii; the minimum along the ray is refined by a parabola (without it, and with a fixed tie rule in the mask reduction, the silhouette term shifted the fitted volume upward: both corrected, the bias of the residual at the true placement is tested to 0.1 mm) |
| `SIL_DELTA_MIN_M` | 0.0025 | about one pixel of the reduced mask at 0.45 m |
| `LAMBDA_SIL` | 1.0 | equal weight per outline ray and per observed point (development runs) |
| `PRIOR_SIGMA_LOG`, `PRIOR_W` | 0.3, (0.002 / 0.3)^2 | weak: a factor 1.35 in scale costs (2 mm)^2; the survey asks for a weak log-scale prior |
| `GUARD` | (0.65, 1.6) | development runs, section 2.3.1: the widest interval that is safe for random start scales of 0.7 to 1.35 (so the survey's pass mark can be met); intervals down to (0.8, 1.4) gave the same results, (0.9, 1.3) lost the truth for the starts outside it; the library takes `guard=(0.9, 1.3)` for a start from the extent step, which is known to be low (the extent-step start was 5 % low in the bench, development runs) |
| `KAPPA_BOUNDS` | (0.7, 1.4) | the proportions tested are 0.85 and 1.15 |
| `OUTLINE_PX_MIN` | 3.0 | "a few pixels" of the planner |
| `SDF_N_GRID`, `SDF_MIN_ACROSS`, `SDF_MARGIN`, `SDF_BAND` | 80, 16, 0.12, 0.75 | grid nodes along the longest extent, nodes across the thinnest extent (thin shapes), margin, and the band (in pitches) where the sign comes from the nearest surface normal |
| `DNH_MAX_RES_MM`, `DNH_MAX_OUT`, `DNH_MIN_S_SIL` | 3.0, 0.15, 0.95 | frozen from block A by the rules of 3.7 item 5 (section 5): the pair of `dnh_rule_best` and T_S of `dnh_rule_sil`; the provisional values were S_hid's 4 mm (`frozen_C.json`) and 0.15, and no S_sil condition |

**Signed distance field (planner's item e: exact or fine distance for thin shapes).** Unsigned distance = distance to 20 000 to 300 000 area-uniform surface samples (spacing a quarter pitch) by a KD-tree within six pitches of the surface (a voxel EDT beyond, where only the sign and the far field matter); the sign is the nearest outward face normal within 0.75 pitch of the surface and a flood fill from the grid border elsewhere (robust to inner shells and leaks in the interior); at least 16 nodes across the thinnest extent. Measured against the exact distance of the bench shapes (`results/s3dfit/synth/dev/sdf_accuracy.csv`, section 2.3.1): at 15 to 400 mL and within 4 mm of the surface the median error is 0.005 to 0.022 mm and the 95th percentile 0.02 to 0.10 mm, the volume of the SDF is within 0.08 % of the true volume; a coarse voxel-EDT SDF of a filled surface voxelisation at the same pitch is off by 0.29 to 0.85 mm (median) and 0.58 to 1.36 mm (95th percentile), and its filled volume is 5 to 13 % too large (the dilation by about half a voxel; 5 % of a 1 cm slab's height would be 0.5 mm).

**Starts and optimiser.** The given start x `SCALE_STARTS` x `TURN_STARTS_DEG` (12 starts; turns are rotations about the plane normal through the shape's centroid; for R3 and R3f the scale factors are clipped into the guard) plus `extra_starts` (R2 gets R1's solution). Stage 1: every start is run briefly (`OUTER[0]` x `NFEV[0]`) on the small point and surface sets, without the silhouette term. Stage 2 (full sets, `OUTER[1]` x `NFEV[1]`): R1 and R2 refine the given start, the best of the re-scaled-only starts (turn 0), the best of the turned-only starts (scale 1.0), the three best overall and the extra starts, which gives the ablation for free (`alts`); R3 and R3f refine the two best (and the extras) with the silhouette term. The lowest objective on the full sets wins. Inner solver: `scipy.optimize.least_squares` (trust region reflective, forward-difference Jacobian with step 1e-6 in dimensionless parameters, `x_scale` 0.05 to 0.1, `xtol` 1e-9, `ftol` 1e-10, `gtol` 1e-12, bounds: log s in +-0.9 about the start of the stage (R3: the guard), rotation +-4 rad, shift +-3 object sizes, log kappa in the bounds above) on the stacked residual vector of the trimmed Huber objective: at each outer iteration the inliers (the best 1 - TRIM by |r|) and the Huber weights min(1, d / |r|) are frozen from the current residuals (trimmed IRLS), the stacked residuals are `sqrt(w / n_in) r_i`, `sqrt(LAMBDA_FREE / N_SURF) e_k`, the weighted silhouette residuals and the prior residuals. Stopping rule: the outer loop stops when the largest parameter change of an outer iteration is below 1e-6 or after `OUTER` iterations; `least_squares` stops at its tolerances or `NFEV` evaluations. Fixed seeds everywhere (surface samples, thinning, silhouette rays); a test pins bitwise determinism.

#### 2.3.1 Development runs (seeds 9001 to 9003, never the seeds of the sweep; `pipeline/tools/s3dfit_dev_runs.py`)

**Guard interval of R3f** (`guard_rows.csv`: 7 families x 3 development seeds x 2 cells, A gap 80 / 1 mm / band 2 and A gap 150 / 3 mm / band 4; the start is either the true shape at a random scale of 0.7 to 1.35 or the extent step's own placement). The true scale over the start's scale: random-scale start median 0.957 (10th to 90th percentile 0.83 to 1.17); extent-step start median 1.041 (10th to 90th percentile 0.99 to 1.11), i.e. the extent step is low by about 5 % in length in the bench too. Median absolute V_mesh error (%):

| start | none | 0.5-2.0 | 0.65-1.6 | 0.8-1.4 | 0.9-1.3 |
|---|---|---|---|---|---|
| extent-step start | 1.05 | 1.07 | 1.03 | 1.05 | 1.03 |
| random-scale start | 2.89 | 2.90 | 2.76 | 2.80 | 6.77 |

90th percentile of the absolute V_mesh error (%):

| start | none | 0.5-2.0 | 0.65-1.6 | 0.8-1.4 | 0.9-1.3 |
|---|---|---|---|---|---|
| extent-step start | 4.4 | 4.5 | 4.8 | 4.4 | 4.8 |
| random-scale start | 6.8 | 7.0 | 6.9 | 6.9 | 26.0 |

**R1 against its constants** (`constants_rows.csv`: 7 families x 3 development seeds x 3 cells, the cell as (camera, gap, noise mm, band px): A80 1 mm band 2, A150 3 mm band 4, B 3 mm band 0; start t5). Median absolute error (%) of the three volumes:

V_mesh:

| cell | default | lam x0.3 | lam x3 | huber 1 sigma | huber 4 sigma | trim 0 | trim 0.3 |
|---|---|---|---|---|---|---|---|
| ('A', 150, 3.0, 4) | 5.79 | 5.34 | 6.11 | 5.65 | 6.24 | 4.14 | 4.50 |
| ('A', 80, 1.0, 2) | 0.46 | 0.72 | 0.33 | 0.50 | 0.43 | 0.54 | 0.51 |
| ('B', 0, 3.0, 0) | 6.33 | 8.14 | 6.08 | 6.41 | 6.09 | 4.92 | 5.03 |

V_tight:

| cell | default | lam x0.3 | lam x3 | huber 1 sigma | huber 4 sigma | trim 0 | trim 0.3 |
|---|---|---|---|---|---|---|---|
| ('A', 150, 3.0, 4) | 17.02 | 17.47 | 15.94 | 16.69 | 17.08 | 16.33 | 16.21 |
| ('A', 80, 1.0, 2) | 4.44 | 4.44 | 4.44 | 4.40 | 4.44 | 4.44 | 4.48 |
| ('B', 0, 3.0, 0) | 16.16 | 16.55 | 15.05 | 15.90 | 16.16 | 15.27 | 16.29 |

V_close:

| cell | default | lam x0.3 | lam x3 | huber 1 sigma | huber 4 sigma | trim 0 | trim 0.3 |
|---|---|---|---|---|---|---|---|
| ('A', 150, 3.0, 4) | 10.11 | 10.41 | 9.57 | 10.11 | 10.17 | 9.33 | 10.08 |
| ('A', 80, 1.0, 2) | 4.40 | 4.40 | 4.40 | 4.36 | 4.40 | 4.25 | 4.40 |
| ('B', 0, 3.0, 0) | 13.18 | 13.21 | 12.93 | 13.14 | 13.14 | 11.83 | 13.14 |


**Signed distance field** (`sdf_accuracy.csv`: points within 4 mm of the surface; errors against the exact distance, mm; `coarse` = a voxel-EDT SDF of a filled surface voxelisation at the same pitch):

| family | volume_ml | pitch_mm | shape_median_mm | shape_p95_mm | coarse_median_mm | coarse_p95_mm | coarse_filled_volume_vs_true_pct | shape_volume_vs_true_pct |
|---|---|---|---|---|---|---|---|---|
| sphere | 100.000 | 0.720 | 0.005 | 0.019 | 0.483 | 0.747 | 5.180 | 0.002 |
| disc | 16.000 | 0.581 | 0.006 | 0.103 | 0.290 | 0.582 | 8.263 | -0.078 |
| disc | 100.000 | 0.937 | 0.009 | 0.057 | 0.469 | 0.840 | 8.875 | -0.028 |
| disc | 380.000 | 1.250 | 0.017 | 0.076 | 0.625 | 1.041 | 8.382 | -0.044 |
| box | 100.000 | 0.857 | 0.005 | 0.034 | 0.429 | 0.805 | 6.347 | 0.011 |
| banana | 100.000 | 1.452 | 0.022 | 0.062 | 0.852 | 1.358 | 12.821 | 0.060 |
| torus | 100.000 | 1.073 | 0.012 | 0.036 | 0.637 | 1.043 | 10.984 | 0.010 |

Reading: the Huber threshold and the free-space weight change the median error by less than 0.5 points at the benign cell and by at most 2 points elsewhere (a free-space weight of 0.3 is the worst of them in the full-ring cell with 3 mm noise), so `HUBER_K` = 2 and `LAMBDA_FREE` = 1 are kept; the trim of 0.3 and, at 3 mm noise, no trim at all give lower errors by 1 to 1.5 points in the two noisy cells and the same at the benign cell: `TRIM` stays at S_hid's 0.15 (the planner's constant, and the only protection against gross outliers, which the bench does not contain), and this is reported, not tuned. The guard does not matter for a start from the extent step or for any interval that contains the truth; (0.9, 1.3) loses the truth for the random-scale starts that lie outside it (90th percentile 26 %), so `GUARD` = (0.65, 1.6).

### 2.4 The three volumes of a placed shape, the fifth, S_sil, and the fallback

All volumes in mL on the grid of C (V_sil on the grid of F); `v_base_ml` is passed in (in the synthetic scenes: the survivors' volume).
* **V_close** = `v_base - X_M`, `X_M` = the volume of the survivors farther than 4 mm (strictly) from every point of P and outside M, clipped to [0, 0.5 x survivors volume]; the unclipped `v_close_unclipped_ml` is a read-out. The far-from-P mask is computed once per scan (KD-tree of the whole P), so a placement costs one SDF lookup of the survivors.
* **V_tight** = the volume of C intersected with M (survivor voxel centres inside M).
* **V_mesh** = the volume of M above the item plane (the SDF volume of the canonical shape, scaled, times the fraction of 60 000 interior lattice points above the plane). Identity tests: a sphere above the plane gives 4/3 pi r^3 (1 %), centred on the plane half of it, scaled by 2 eight times.
* **V_sil** = the volume of M intersected with F, F a second boolean grid with its own affine (the hull x height-map occupancy of `docs/S3D_EASY.md` 0.9.7, passed in by the caller). Identity tests: F = all of space above the plane gives V_mesh (2 %, with another pitch and origin 2 %); F = a half-space gives half; F empty gives 0.
* Tests of the planner's identities: V_close with M = a 1 m sphere (all of space) = `v_base` and V_tight = the survivors' volume; V_close with M empty (far away) and the clip off = `v_base` minus the survivors farther than 4 mm from P (computed independently), and with the clip binding = `v_base - 0.5 x survivors`.
* **S_sil** = the mean over the frames (up to 24, evenly spaced; each with a valid mask) of the intersection-over-union of the placed shape's outline and the item mask on the reduced mask grid (the outline = pixel-centre rays that enter M, sphere tracing on the SDF). Returned by every fit (`s_sil`) and by the bench for the oracle rows. It enters the do-no-harm rule (decided in section 5 by the rule of 3.7 item 5).
* **Do-no-harm**: fall back when the fit's median seen-surface residual exceeds `DNH_MAX_RES_MM`, or more than `DNH_MAX_OUT` of the shape's volume lies in voxels seen empty, or S_sil is below `DNH_MIN_S_SIL`, or the fit failed. The three thresholds are frozen in section 5 from block A (thresholds on the `cal` half, rates on the `test` half), with the firing rate by cell.

## 3. The synthetic bench (the design that the sweep runs; frozen by this commit)

### 3.1 Design

* **Shapes of exactly known volume** (natural frame: y up, lowest point at y = 0; the analytic volume is the truth, the mesh is the marching-cubes surface of the exact signed distance function, 0.4 % of the analytic volume at most): `sphere`; `ellipsoid` (axes 3.5 : 1 : 1, lying on its long side); `disc` (a rounded cylinder, height 1.0 / 1.5 / 2.0 cm for volumes below 40 / below 150 / above, rim radius 0.4 x height; V = pi a^2 H_c + rho (2 pi a^2 + 2 pi a H_c) + rho^2 (pi^2 a + pi H_c) + 4/3 pi rho^3); `box` (rounded box, proportions 1 : 0.7 : 0.45, rounding 0.12 x the smallest side, Steiner's formula; the resting face is seed mod 3, so the height is 0.45, 0.7 or 1.0 of the long side); `banana` (a bent capsule: an arc of 110 degrees of arc length 6 r_t, tube radius r_t, in the horizontal plane; V = pi r_t^2 L + 4/3 pi r_t^3; concave); `torus` (a doughnut, R = 2.3 r, V = 2 pi^2 R r^2, hollow, lying flat); `dome` (a spherical cap of height 0.6 R_s on a flat base, V = pi h^2 (3 R_s - h) / 3, a "thick cap"). Each analytic volume is asserted to the requested volume to 1e-9 at construction.
* **Sizes**: 15 to 400 mL, stratified log-uniform: for each family seed i of 20 has the volume `15 (400/15)^((perm(i) + 0.5) / 20)` with a seeded permutation, so every family sees every size class once (the medians over the 20 seeds are medians over sizes).
* **Poses and own frames**: the object stands at a random yaw (0 to 360 degrees) and a random position within 2 cm; the shape input has a random own frame (a random rotation, a unit between 0.2 and 5, an offset), so that no code path may rely on a convenient frame.
* **Cameras** (rendered by ray casting the exact shape and the plane y = 0, 480 x 360 px = the half-resolution lattice of the 960 x 720 image, f = 400 px; the band is stated in px of 960): **A**, the standard capture: 24 frames on a ring with ONE azimuth gap of 0 (full ring), 80 or 150 degrees (the gap's azimuth is random per scene), elevations 50 to 70 degrees (a smooth wobble), distance 0.45 +- 0.04 m, aim jitter 1 cm; **B**: a full ring of 36 frames at elevations 50 to 80 degrees.
* **Depth noise**: sigma(z) = sigma_0 z / 0.45 m, independent per pixel, sigma_0 = 1 mm or 3 mm.
* **Outline band**: the points within 0, 2 or 4 px (of 960) of the item's outline are removed from every frame (the item mask's distance transform); the mask used by the carve keeps its true outline.
* **Carve** (the pipeline's in spirit, `foodscan.volume.carve_survivors`): voxel pitch 2 mm; margin max(1 mm, sigma_0); a voxel is voted out by a frame when it is in front of the observed depth by more than the margin, or projects outside the item mask dilated by 2 px (of 960) in front of the plane; it is removed at 2 votes; domain: the object's bounding box plus 3 cm, heights 0 to the top plus 2.5 cm. `v_base` = the survivors' volume.
* **Points P**: the lifted pixels of all frames, above the plane by more than 2 mm and within 15 cm of their median (`eval.splat_c_fit.item_points`).
* **Hull x height map F** (the midterm's f, `docs/S3D_EASY.md` 0.9.7): a voxel is carved when its projection is more than 2 px outside the mask in at least 2 views and in more than 10 % of the views that see it; largest component; intersected with the extrusion of the height map of P (fill radius 1 cm, up to the local top plus half a voxel, unconstrained where there is no top within 1 cm).
* **Pose error** (planner's item 1): the images are rendered with the true poses; the pipeline interprets them with poses that carry a per-frame random rotation (per-axis sigma pose_px / 1600 rad) and translation (per-axis sigma 0.28 mm x pose_px) in the camera frame: the outline shifts by about `pose_px` px of 960 (rms, radial; 0.56 mm per px at 0.45 m). P, C, F and the silhouette rays inherit it. Levels: 0 (all cells), 1 and 3 px (the tilt cells, fits `orc`, `E0o`, `R1`, `R1s`, `R3f`, `R2`, `R2s`).
* **Starts**: the true transform perturbed about the true centroid: scale x 0.7 to 1.35 (log-uniform), shift up to 2 cm (any direction), and a rotation error that is a yaw error (uniform in +-30 degrees) and a tilt error of exactly 0, 5 or 15 degrees about a random horizontal axis (kinds `t0`, `t5`, `t15`), or, as the planner first specified, a rotation of up to 30 degrees about a random axis (`r30`). The main start is `t5`. The kinds of one scene share the scale, shift and yaw draws. `e0`: R1, R2, R3 and R3f started from E0's placement of the `t5` start (what DEV will do).
* **Three kinds of shape input**: the true shape (`true`); the true shape with wrong proportions (`ax0.85`, `ax1.15`: the natural x axis, the long axis of the elongated shapes; `h0.85`, `h1.15`: the height); a clearly wrong shape of the same volume, the same orientation and the same horizontal centroid (`wrong`: sphere -> ellipsoid 2 : 1 : 1, ellipsoid -> box 3.5 : 1 : 1, disc -> sphere, box -> ellipsoid with the box's proportions, banana -> ellipsoid, torus -> disc of the torus' height, dome -> sphere).
* **Cells and fits** (`plan` in the module): the 24 cells = (A with gap 0, 80, 150; B) x (sigma_0 1, 3 mm) x (band 0, 2, 4 px). The planner's amendment A2 calls the 7-parameter fit R7 and the 8-parameter fit R8: **R7 = R1, R8 = R2**; the variants with R3's silhouette term, prior and guard are **R3f** (R7's parametrisation) and **R2s** (R8's parametrisation), so that A2's "each with the terms that the methods document freezes" can be answered from the rows.
  * every cell, input `true`, start `t5`: `orc` (the oracle: the TRUE shape at its TRUE placement), `E0`, `E0o` (E0 started at the true placement: the planner's "true shape through the midterm's step"), `E0o+1`, `E0o+2`, `E0o+4` (E0o with the item plane raised by 1, 2, 4 mm: a support-offset error, the hypothesis for A2's finding that the extent step loses on the height; rows with `v_ext_ml` and the extent quantities only), `R1`, `R2`.
  * the 11 focus cells (gap 0 / 80 / 150 x (1 mm, band 0), (1 mm, band 2), (3 mm, band 4), and B x (1 mm, band 2), (3 mm, band 4)): in addition `E0i`, `R3f`, `R2s` at `t5` (R2s starts from R3f's solution as well).
  * the 4 tilt cells (A80 1 mm band 2; A80 3 mm band 4; A150 1 mm band 2; B 1 mm band 2): `R3` at `t5`, and the start kinds `t0`, `t15`, `r30` with `E0`, `R1`, `R2`, `R3`, `R3f`, `R2s`; and the pose levels 1 and 3 px with `orc`, `E0o`, `R1`, `R1s`, `R3f`, `R2`, `R2s`.
  * the 2 cells of the other inputs (A80 1 mm band 2; A80 3 mm band 4): all five other inputs with `orc`, `E0`, `E0o`, `R1`, `R2`, `E0i`, `R3f`, `R2s` at `t5`; and the start `e0` with `R1`, `R2`, `R3`, `R3f`, `R2s`.
* **Seeds**: 20 per family (seeds 0 to 19), 7 families = 140 scenes; all cells of a scene share its object, poses and start draws (paired comparisons). The development runs use seeds 9001 to 9003 and are labelled `dev`.
* **Rows** (`rows.csv`, one per scene x cell x input x start x pose level x fit): family, seed, volume_ml, cam, gap, noise_mm, band_px, input, start_kind, pose_px, fit, `v_mesh_ml`, `v_close_ml`, `v_close_unclipped_ml`, `v_tight_ml`, `v_sil_ml`, `v_f_ml`, `x_ml`, `v_shape_ml`, `v_surv_ml`, `v_base_ml`, `v_true_ml`, `frac_out_vol`, `s_sil`, `res_med_mm`, `res_p90_mm`, `objective` and its parts, `start`, `kappa`, `failed`, `nfev`, `time_s`, and for E0 `s_ext`, `hP`, `LP`, `hM`, `LM`, `v_ext_ml`. The ablation rows `R1.single`, `R1.scales`, `R1.turns` are the restricted-start variants of R1 at the main start.
* **Reported statistics** (fixed now; the code is `pipeline/eval/s3dfit_synth_tables.py`): the extent quantities of E0 (the height ratio hP / hM and the long-extent ratio LP / LM, as in the ceilings of `docs/S3D_FIT.md` section 1) by cell; signed error `100 (V / V_true - 1)` and its absolute value, as medians over the 20 seeds of a (family, cell, input, start, pose level, fit) group; the excess over the oracle placement (the same scene, cell and input: error of the fit minus error of `orc`) for the compositions; for E0 the error of `v_ext_ml`; the do-no-harm firing rate; the pass mark of the survey (the true shape from random start scales 0.7 to 1.3 within 2 % of volume: the fraction of `true`-input rows whose start scale ratio is in [0.7, 1.3] and whose |V_mesh error| is below 2 %); cost per fit (`time_s`, measured with about 20 processes running, so an upper bound for one core).

### 3.2 What the bench cannot show (stated before the numbers)

A synthetic scene is not a simulated scan and not a real one: exact analytic shapes; independent per-pixel Gaussian depth noise; no flying pixels, no systematic depth bias, no plane error, no mask errors; exact intrinsics; the carve is an emulation of the pipeline's; the extent-step start is E0 applied to a perturbed pose, not SAM 3D's own error; seven families of smooth, compact shapes; a gap of the camera ring is the only coverage loss. The outline-pixel option of R3 therefore cannot be tested here.

### 3.3 Tests

`test_s3dfit_fit.py`: the SDF of a sphere against the exact distance, sign convention, invariance to units and frame; the scan (distance to C, unknown outside the grid, rotated grid affine); the planner's volume identities (above); E0 and E0i against `baseline_row` and `align_one`; recovery of a known transform on an exact box scene; support (the lowest vertex on the plane, also for R2); R2 nests R1; invariance of the result to the shape's units and frame; determinism; the free-space term stopping growth (a tiny side patch, started 25 % too big); trim and Huber against gross outliers; the decomposition of a placement; silhouette rays tangent to a sphere; S_sil; V_sil identities; the do-no-harm rule; the leak properties. `test_s3dfit_synth.py`: analytic volume = mesh volume, surface = zero set, stratified sizes, analytic rays against sphere tracing, the camera ring's gap and elevations, the observation (points, carve, hull), the pose error, the shape inputs and the true placement, the start perturbation, the design constants, determinism and one scene end to end, the leak property of the bench.

### 3.4 Cost

Stated with the results (section 4.5); the target is at most 20 s per fit on one core.

### 3.5 Deliberate defects

`pipeline/tools/s3dfit_mutants_fit.py` applies one textual defect at a time to a copy of the tree and runs the fit tests: the sign of the signed distance, no free-space term (objective and solver), mm against m (the 4 mm reach, the Huber threshold, the pixel tolerance), the trim, the support term, the clip of X_M, the reach, V_tight as a union, V_close with the wrong sign, the plane clip of V_mesh, the half-voxel offset of the distance to C, the silhouette term's sign and parabola, the IoU, V_sil's intersection; every mutant must be caught; the count is in `results/s3dfit/checks/mutants_fit.json` (section 4.6).

### 3.6 Planner's amendment of 2026-12-06 14:24 CST: the sweep stays on this machine, and the freeze is made on half of it

Written by the planner at 14:24 CST by the clock read before writing, when the sweep had written no part file (0 of 140) and no row of it had been read by anyone. Inserted verbatim by the stage-1c worker and committed before any part file is opened.

1. *The owner's rule.* At about 14:15 CST the owner wrote in the parallel session (logged in `/home/nate/Thesis/COORDINATION.md` at 14:17 CST by PAR, for all sessions): "new role don't run cpu only stuff on the cluster if it can be run locally please it's going to get shut off". The sweep is CPU only and can run on this machine, so it is not moved to the cluster. The planner's instruction of 14:12 CST to move it is withdrawn; nothing of it was deployed or submitted.

2. *What that costs.* By the stage-1b worker's measurement (`/home/nate/data/foodseg_main/s3dfit/STATUS_fit.md`) a scene takes 25 to 40 minutes of one core at the present load, and the 140 scenes were expected to end at about 18:00 to 18:30 CST. The fits on the 46 DEV foods (`docs/S3D_FIT.md`, stage 2) wait for the freeze of sections 4 to 7 and need the same cores.

3. *The split.* For each family the 20 seeds are ranked by the scene's true volume (rank 0 = the smallest; section 3.1 gives every family every size class once, so the rank is the size class). Block A = the 10 seeds of even rank (0, 2, ..., 18) of every family = 70 scenes. Block B = the 10 seeds of odd rank = 70 scenes. The split uses the plan only (family, seed, volume); no result of any fit.

4. *The freeze is made on block A.* As soon as the 70 parts of block A are complete, the statistics of section 3.1 ("Reported statistics") are computed on block A alone, with "medians over the 10 seeds of block A" in place of "medians over the 20 seeds", and sections 4 to 7 are written from them and committed: the answers (a) to (e), the constants, the do-no-harm thresholds, S_sil, the frozen candidate list (which terms R7 and R8 carry). Every other choice of sections 0 to 3 is unchanged: shapes, sizes, cameras, noise, bands, pose errors, starts, fits per cell, statistics, the 2 % pass mark, the cost target.

5. *Do-no-harm inside block A.* "In sample on half of the seeds, firing rates on the other half" becomes: thresholds from the block-A seeds of rank 0, 4, 8, 12, 16 of every family (35 scenes); firing rates on the block-A seeds of rank 2, 6, 10, 14, 18 (35 scenes).

6. *Block B is a confirmation, not a second chance.* Block B is run after block A, when cores are free (it may wait until the DEV fits have run). It is reported in a section 8, "Confirmation on block B": the same statistics on B alone and on A and B together; the do-no-harm firing rates on B with the thresholds frozen from A; and, for every decision of sections 4 to 6, whether the same rule applied to B alone and to A and B together gives the same decision. A decision that differs is listed there by name. The freeze is not changed by block B, whatever it shows: the DEV fits will already have been run with it. If a decision differs on A and B together, the planner says so next to the DEV result, and the candidates that the decision touches are marked in the DEV tables.

7. *Order of work.* The parts of block A are computed first. If the running sweep's order of scenes does not put block A first, the stage-1c worker may stop it and restart it in an order that does; finished parts are kept and are not recomputed. A part is a function of (family, seed) alone, so the order changes no number; the worker checks that by recomputing two scenes of block A in fresh processes on this machine and comparing the part files byte for byte. That check replaces the comparison of the same part on two machines (step (b) of the stage-1c brief), which is no longer possible.

8. *Why this is allowed.* The freeze of sections 4 to 7 chooses among fits on synthetic shapes so that the choice is not made on the foods; it carries no claim of its own. Ten seeds per family in ten evenly spaced size classes are still 70 scenes, with paired comparisons inside each scene. What is lost is precision of the medians and of the firing rates; block B shows afterwards how much.

9. *Expectation (the planner's, before any part exists).* The decisions made on block A hold on A and B together; if one changes, it is one whose margin on block A was small (a difference of medians below about 1 point).

### 3.7 Stage-1c worker's pre-declaration of 2026-12-06 14:40 CST: how the open choices are read from block A

Written when no part file of the sweep had been opened by the worker (the amendment 3.6 was committed first, `b1c8c263`), and committed together with the code of the tables that computes the statistics below (`eval.s3dfit_synth_tables --block A`, tables in `results/s3dfit/synth/tables_A/`). It changes nothing of 3.1 and 3.6: it fixes in advance how the open choices of sections 4 to 6 are read, so that none is made after the numbers are seen. Statistics are medians over the scenes of block A with paired comparisons inside a scene and 95 % intervals from bootstrap draws that resample the scenes; `cal` and `test` are the two halves of 3.6 item 5.

1. *The silhouette term in R7 and R8.* R7 with the term is R3f and R8 with the term is R2s (the term, the prior on log scale and stretch, and the guard of 2.2); R1s (the term alone) is a read-out. "The same fit without it" is R1 for R7 and R2 for R8. The term survives the pose-error validation of A1 item 2 for R7 iff, in the cells with per-frame pose error (the four tilt cells, start t5, pooled over the four cells, `paired_pose_mesh`), the median paired difference of the absolute V_mesh error, R3f minus R1, is at most 0 at pose 1 px AND at pose 3 px; for R8 the same with R2s minus R2. A positive median at either level removes the term from that fit, whatever its interval (the interval is stated). The excess of V_tight over the oracle (`paired_pose_tight`), V_close (`pose_close_*`), S_sil (`pose_s_sil`) and R1s against R1 are reported next to it and do not enter the rule (if R3f survives only because of the prior and the guard, the freeze says so). If the term survives for one fit and not for the other, the two frozen candidates differ in their terms and both are named.
2. *R7 and R8 are both frozen* (A2 item 3: the choice between them is the rule of 0.8 inside the leave-one-category-out folds); this document reports R2 against R1 and does not choose.
3. *R3* (the survey's recipe, the tilt of the start kept) leaves the frozen list iff its median paired absolute V_mesh error is larger than R1's at the start tilt t5 or at t15 (`paired_tilt_mesh`, pooled over the four tilt cells, pose 0). It stays a read-out of the library.
4. *The guard* (0.65, 1.6) stays iff, at the extent-step start e0 (`paired_e0start_mesh`, pooled over the two cells), the median paired absolute V_mesh error of R3f minus R1 is at most 1 percentage point; otherwise the freeze names the guard to pass for extent-step starts, and no constant of the module is changed. If neither frozen fit carries the term, the guard and the prior are not part of the frozen fits.
5. *Do-no-harm and S_sil.* `DNH_MAX_RES_MM` and `DNH_MAX_OUT` are the pair of `dnh_rule_best`: the pair of the module's grid (T_res in 1.5, 2, 2.5, 3, 3.5, 4, 5 mm times T_out in 0.05, 0.08, 0.10, 0.15, 0.20, 0.30) with the largest TPR minus FPR on the `cal` half over the rows of R1, R2, R3f and R2s (all inputs, starts and cells at pose 0; positives = fits with an absolute V_mesh error of at least 10 %, negatives below 5 %; ties go to the first pair of the module's loop order). What is reported is its behaviour on the `test` half (TPR, FPR, the firing on the true shape by cell and on the other inputs: `dnh_rule_best`, `dnh_fire_cell`, `dnh_fire_input`); the pair is not chosen again on the `test` half. S_sil enters the rule iff adding the condition "S_sil < T_S" (T_S the best of 0.70, 0.75, ..., 0.95 on the `cal` half, `dnh_rule_sil`) raises TPR minus FPR on the `test` half by at least 0.05; otherwise S_sil is a score only (its AUC on the `test` half is in `dnh_single_scores`).
6. *The fallback* is one of the closed list of `docs/S3D_FIT.md` (none, e0i, plane, drop). Only `e0i` can be judged on synthetic rows: it is named iff, on the `test` rows that the rule flags and that E0i also has (`dnh_fallback`), the median absolute V_mesh error of E0i is smaller than the fit's and E0i is better on at least half of those rows; otherwise the freeze names `none` (the flags are read-outs). `plane` and `drop` need a plane-closing baseline and several views, which the synthetic scenes do not have; they are left to the rule of the DEV stage.
7. *Descriptive, no rule:* the bias of the extent step by gap and band and the plane-offset rows (which factor carries a loss of the order of 13 to 20 %); the signed and absolute errors by cell, family and input, the failure rates, the multi-start ablation and the pass mark; which of V_close, V_tight, V_mesh, V_sil degrades least with wrong proportions and with a wrong shape; the bias of the fitted height (the height read-out run, `pipeline/tools/s3dfit_height_run.py`: the sweep's rows have no placement, so it re-runs R1, R1s, R3f, R2, R2s of the true shape on the scenes of block A and checks that its V_mesh equals the sweep's); the cost.
8. *Tables.* A table found wrong against its own definition is corrected and the correction is stated; no table is changed to change a decision.

### 3.8 Planner's note of 2026-12-06 16:31 CST: the owner withdrew the rule; the scenes of the sweep run on the cluster as well

Written by the planner at 16:31 CST by the clock read before writing. No part file of the sweep had been opened by anyone; the two finished parts had only been listed by name. Inserted verbatim by the stage-1e worker and committed alone before any cluster job of the sweep is submitted.

1. *The owner's word.* At about 16:29 CST the owner wrote in MAIN's session: "wait nvm we can run on cpu in the cluster actualy". The rule quoted in 3.6 item 1 no longer holds: CPU jobs may run on the cluster.

2. *What does not change.* The design of 3.1; the blocks of 3.6 (the freeze is made on block A; block B is the confirmation and does not change the freeze); the decision rules of 3.6 and 3.7; the tables; every constant.

3. *What changes: where a scene is computed.* Every scene of block A is submitted to the cluster as one task of an array (the committed code, one core each). On this machine only the first wave's sphere workers keep running; the 22 local workers of the other block-A scenes are stopped (each had used about 13 CPU-minutes of a scene that costs more than an hour).

4. *Which part the freeze uses.* For each scene of block A: the part that is complete first, the local one or the cluster's. The copy script decides from file existence alone, never from a part's content, and records the source of every scene in `results/s3dfit/synth/parts_provenance.tsv`. A part that is in `parts/` is never replaced.

5. *Two environments.* The cluster's (python 3.12; numpy 2.5.3, scipy 1.18.1, trimesh 5.1.1) and this machine's (python 3.10.12; numpy 2.2.6, scipy 1.15.3, trimesh 5.2.2). Inside one environment a part is a function of (family, seed) alone; across the two, small numerical differences are expected. Every scene of block A that ends up computed in both is compared by a tool that reports, per column, the largest absolute and relative difference and the share of cells that differ, and prints no value of a part. The report is stated in section 4 next to the same-machine check of 3.6 item 7. Section 8 (the confirmation) recomputes every decision from the cluster's parts alone, blocks A and B, so that a decision that depends on the environment shows there.

6. *Block B* is submitted to the cluster at the same time, so that the confirmation does not wait. Its parts stay on the cluster; they are not copied to this machine and not opened before the freeze commit exists.

7. *Why.* A scene costs more than an hour of a thread: the 20 sphere scenes of the first wave had each used more than 100 CPU-minutes at 16:14 CST and were not finished. On this machine block A would have ended near midnight.

## 4. Results on block A (the freeze): the answers (a) to (e)

Written on 2026-12-06 (17:55 CST) by the stage-1d worker from the tables of block A (`tables_A/`, committed in `cb673ce4` at 17:25:58 CST), before any part of block B was opened or fetched. Every decision of sections 5 and 6 quotes its rule (section 3.6 or section 3.7), the table row and the interval; no rule was added and nothing was chosen by eye. The numbers of sections 4 to 7 are checked against the committed files they name by `tools/s3dfit_numcheck.py` (result `checks/numcheck_freeze.json`); the quantities on which the decisions rest were recomputed from the rows by a code that shares nothing with the tables module (`tools/s3dfit_freeze_verify.py`, result `checks/freeze_verify.json`: 238 comparisons with the tables, 0 failed, the largest difference 1.4e-14). Units: percent of the true volume unless stated; each cell of a table is the median over the 70 scenes of block A (7 families x 10 seeds) in that cell, true shape, start t5, pose error 0, unless the text says otherwise.

### 4.0 What ran

Sources: `checks/rows_A_counts.csv`, `checks/provenance_A_counts.csv`, `cluster_jobs.tsv`, `determinism/env_compare.json`.

Block A is the 70 scenes of even volume rank, 10 per family (section 3.6 item 3): 38010 rows (543 per scene, `checks/rows_A_counts.csv`), no lost scene (0 rows with fit == "task") and 35 failed fits, all of them E0i (the legacy ICP raises on thin items, E0i then keeps E0's placement and is flagged `failed == 1`; per family: disc 16, dome 11, banana 3, torus 3, ellipsoid 2, box 0, sphere 0). No other fit failed.

The part of each scene is the one that was complete first (section 3.8 item 4, `checks/provenance_A_counts.csv`): 60 scenes from the cluster (array job 35966226, one task per scene on one core, submitted 16:47 CST) and 10 from this machine (the ten sphere scenes of the first wave, which had run since 13:54 CST). The first cluster submission (16:40 CST) failed in the first second of every task because the cluster environment has no scikit-image (`cluster_jobs.tsv`); the second put scikit-image, unpacked from wheels into a folder, on the path and changed nothing else. The 70 tasks of block B ran as a second array (job 35966298); none of its parts was copied here or opened. The sweep first ran in family-major order on this machine; at 14:43 CST its pool was stopped (the parent only, the 22 first-wave workers finished their scenes) and 22 claim workers took block A largest volume first; at 16:48 CST they were stopped when the owner allowed the cluster (section 3.8). The 12 block-B parts of the first wave were not opened. The two environments:

```
cluster:      python 3.12.14, numpy 2.5.3, scipy 1.18.1, trimesh 5.1.1, pandas 3.0.6, scikit-image 0.25.2
this machine: python 3.10.12, numpy 2.2.6, scipy 1.15.3, trimesh 5.2.2, pandas 2.3.3, scikit-image 0.25.2
```

Same-machine check (section 3.6 item 7; `determinism/RESULT.txt`, `determinism/compare_sphere_5.json`, `determinism/compare_sphere_8.json`, `tools/s3dfit_part_compare.py`): two scenes of block A, `sphere_5` (volume rank 0) and `sphere_8` (rank 2), were recomputed in fresh processes on this machine by the committed code (one worker each, nice 10, started at 14:34 CST, 11161 s and 11264 s of wall time) and compared with the parts that the sweep's first wave had written, as text, cell by cell, without the two wall-clock columns `time_s` and `task_s`: 543 rows and 47 columns each, 0 differing cells, and the same hash of the content without the time columns. The raw files are not byte-identical, only because of those two columns. Inside one environment a part is a function of (family, seed) alone (section 3.8 item 5), for the two scenes checked; both parts of each pair were computed on this machine, no cluster part entered this check.

Cross-environment comparison (section 3.8 item 5; `determinism/env_compare.json`, written by `tools/s3dfit_env_compare.py`, which prints no value of a part): the 10 block-A scenes that exist on both machines (the sphere scenes of the first wave, 543 rows each; 255210 cells of the columns compared). The extent step is the same in both environments to rounding: `v_ext_ml` differs by at most 5.3e-15 relative. The fits are not the same: 0.2028 of all cells differ (51767 of 255210), none of the `failed` flags, the winning start (`start`) in 0.1061 of the cells, `v_mesh_ml` in 0.8136 of its cells by at most 2.24 mL and 0.0316 relative, `s_sil` in 0.3834 of its cells by at most 0.0415. The file reports maxima and shares, not typical differences: a decision whose margin is below the largest differences above may depend on the environment, and section 8 recomputes every decision from the cluster's parts alone.

The 72 tables of block A are in `tables_A/` (computed by the committed module `eval.s3dfit_synth_tables --block A`; commit `cb673ce4`). One fault was found by the first run on real rows and corrected (section 3.7 item 8): the markdown view of the module raised on the text columns of `dnh_single_scores`; the number of decimals of the view is now taken from the numeric columns only. No table value changed (a table's CSV is written before its view).

Not done before the freeze: the height read-out run (section 4.4) and block B (section 8).

### 4.1 (a) The extent step with the true shape: which factor carries a loss of 13 to 20 %

Sources: `tables_A/a_E0o_gap_band.csv`, `tables_A/a_E0_gap_band.csv`, `tables_A/a_E0o_extent_ratios.csv`, `tables_A/a_E0o_plane_offset.csv`.

`tables_A/a_E0o_gap_band.csv`: the signed error of the midterm's extent-step volume `v_ext_ml` with the true shape started at the TRUE placement (E0o), by camera, gap (degrees), noise (sigma_0) and outline band (px):

| camera | gap | noise (mm) | band 0 | band 2 | band 4 |
|---|---|---|---|---|---|
| A | 0 | 1.0 | -0.14 | -1.71 | -3.39 |
| A | 0 | 3.0 | 15.82 | 14.11 | 11.20 |
| A | 80 | 1.0 | 0.28 | -1.10 | -2.20 |
| A | 80 | 3.0 | 16.55 | 14.74 | 12.91 |
| A | 150 | 1.0 | -0.32 | -1.32 | -2.69 |
| A | 150 | 3.0 | 13.32 | 11.47 | 9.80 |
| B | 0 | 1.0 | -0.88 | -2.64 | -4.38 |
| B | 0 | 3.0 | 15.97 | 14.32 | 11.48 |

`tables_A/a_E0_gap_band.csv`: the same cells with E0 started from the perturbed start t5 (what the DEV runs do):

| camera | gap | noise (mm) | band 0 | band 2 | band 4 |
|---|---|---|---|---|---|
| A | 0 | 1.0 | -15.13 | -15.41 | -15.95 |
| A | 0 | 3.0 | 0.32 | -1.47 | -2.66 |
| A | 80 | 1.0 | -16.20 | -16.76 | -17.20 |
| A | 80 | 3.0 | 0.55 | -0.62 | -2.83 |
| A | 150 | 1.0 | -16.75 | -18.58 | -20.23 |
| A | 150 | 3.0 | -0.56 | -1.76 | -4.65 |
| B | 0 | 1.0 | -15.57 | -15.91 | -17.29 |
| B | 0 | 3.0 | -0.11 | -1.87 | -3.22 |

Reading, without a rule (section 3.7 item 7; `tables_A/a_E0o_gap_band.csv`, `tables_A/a_E0_gap_band.csv`). At the true placement and sigma_0 = 1 mm the extent step is within 4.38 % in every one of the 12 cells (from 0.14 to 4.38); the band is what moves it (camera A, gap 0: -0.14, -1.71, -3.39 for bands 0, 2, 4), the gap hardly (band 0: -0.14, 0.28, -0.32 for gaps 0, 80, 150; the full ring B: -0.88). At sigma_0 = 3 mm it is too large in every cell, by 9.80 to 16.55 %: the noise lifts the top of the points (`tables_A/a_E0o_extent_ratios.csv`: the height ratio hP / hM is 1.04 at 1 mm and 1.14 to 1.16 at 3 mm, the long-extent ratio LP / LM falls with the band from 0.96 to 0.91). From the perturbed start the error at 1 mm is -20.23 to -15.13 % in every cell, and at 3 mm -4.65 to 0.55 %. The difference E0 minus E0o in the same cell is about 13 to 18 points in all 24 cells and at both noise levels: the placement that the extent step starts from, not the noise, the band or the gap, accounts for the loss at 1 mm, and at 3 mm the noise's own bias hides it.

`tables_A/a_E0o_plane_offset.csv`: raising the item plane by 1, 2 and 4 mm at the true placement (camera A, gap 0, band 0) moves the error at 1 mm from -0.14 to -4.35, -9.18 and -21.04 %, and at 3 mm from 15.82 to 10.84, 5.60 and -3.79 %. A support offset of 2 to 4 mm therefore produces losses of the size of 13 to 20 %. The bench has no plane error (section 3.2), so this is a sensitivity of the extent step and not an observation of the sweep.

Answer to (a). Noise, band and gap at the true placement do not produce a loss of 13 to 20 % (at most 4.38 % at 1 mm; at 3 mm the sign is the other way). The loss appears when E0 starts from a perturbed placement, and a raised item plane reproduces it; which of the two (or both) acted on the DEV foods is not decided by this sweep.

### 4.2 (b) The fits with the true shape

Sources: `tables_A/b_abs_mesh.csv`, `tables_A/b_signed_mesh.csv`, `checks/b_failure_rates_flat.csv`, `tables_A/passmark_by_cell.csv`, `tables_A/b_family_mesh.csv`, `tables_A/b_ablation_mesh_abs.csv`, `tables_A/b_ablation_fail_gt5.csv`, `tables_A/orc_sil_vs_tight.csv`, `tables_A/f_hull_heightmap.csv`, `tables_A/tilt_mesh_abs.csv`, `tables_A/tilt_fail_gt5.csv`, `tables_A/pose_mesh_abs.csv`, `tables_A/pose_tight_abs.csv`, `tables_A/passmark_all.csv`, `tables_A/e0start_mesh_abs.csv`.

`tables_A/b_abs_mesh.csv`: the median absolute V_mesh error (percent) in the six cells of gap 80 (cell = camera and gap / sigma_0 in mm / band in px); `orc` is the true shape at its true placement, E0i the legacy ICP after E0, R3 the survey's recipe that keeps the start's tilt (run in the tilt cells only), R3f R1's parametrisation with the silhouette term, the prior and the guard (focus cells only). Below, A80/1.0/2 (camera A, gap 80, 1 mm, band 2 px) is called the standard cell, A80/3.0/4 and A150/3.0/4 the hard cells:

| cell | orc | E0i | R1 | R2 | R3 | R3f |
|---|---|---|---|---|---|---|
| A80/1.0/0 | 0.01 | 15.14 | 0.38 | 0.61 |  | 1.60 |
| A80/1.0/2 | 0.01 | 15.38 | 0.57 | 0.46 | 6.29 | 1.61 |
| A80/1.0/4 | 0.01 |  | 0.73 | 0.75 |  |  |
| A80/3.0/0 | 0.01 |  | 4.07 | 8.19 |  |  |
| A80/3.0/2 | 0.01 |  | 2.55 | 6.68 |  |  |
| A80/3.0/4 | 0.01 | 8.29 | 4.52 | 5.42 | 3.15 | 2.54 |

Reading, without a rule (`tables_A/b_abs_mesh.csv`). At sigma_0 = 1 mm R1 and R2 recover the volume to within 0.83 and 0.75 % at most in all 12 cells of every gap and band (the oracle placement: 0.01 % at most); band and gap move the median by tenths of a point only (R1 at gap 80: 0.38, 0.57, 0.73 for bands 0, 2, 4; at band 2 for gaps 0, 80, 150: 0.58, 0.57, 0.52; the full ring B: 0.67). At 3 mm the errors are 2.01 to 5.01 % for R1 and 3.95 to 8.19 % for R2 in the 12 cells: noise is the factor that matters for the fits, and R2 has the larger error of the two in 11 of those 12 cells (signed error of R2 at gap 80, band 0: 7.11 against 4.06 for R1, `tables_A/b_signed_mesh.csv`; the stretch absorbs the height that the noise inflates, section 4.1).

`checks/b_failure_rates_flat.csv` (the long form of `tables_A/b_failure_rates.csv`, whose duplicate column names the number check cannot read; share of the fits whose absolute V_mesh error exceeds 5 %, in percent): in the standard cell A80/1.0/2 R1 0.0, R2 5.7, R3f 7.1, R3 57.1, E0i 77.9; in the hard cell A80/3.0/4 R1 42.9, R2 52.9, R3f 27.1, R3 34.3, E0i 64.7. Above 10 % the shares in the hard cell are R1 11.4, R2 18.6, R3f 1.4. The fits fail at 3 mm of noise and hardly at 1 mm.

`tables_A/b_family_mesh.csv` (signed V_mesh error by family): in the standard cell A80/1.0/2 R1 is within 1.52 % for every family (disc -1.52, dome 0.38, sphere 0.19); in the hard cell A150/3.0/4 the thin shapes are underestimated and the sphere and the ellipsoid overestimated: R1 disc -8.16, dome -5.51, torus -3.11, banana -3.56 against ellipsoid 5.95 and sphere 6.72; R2 disc -15.58, dome -9.14; R3f disc 0.86, dome 5.68. E0i in the standard cell: disc -36.37, dome -26.38, sphere -2.17.

Multi-start ablation (`tables_A/b_ablation_mesh_abs.csv`, `tables_A/b_ablation_fail_gt5.csv`): the restricted starts (R1.single the given start only, R1.scales the three scale starts, R1.turns the four turns) are within 0.7 points of R1 in every one of the 24 cells (largest at B/3.0/2: 2.69 for R1.single against 3.38 for R1); in the hard cell A150/3.0/4 the failure shares are R1 50.0, R1.single 50.0, R1.scales 52.9, R1.turns 52.9. The twelve starts do not lower the median error here.

Volumes at the oracle placement (`tables_A/orc_sil_vs_tight.csv`, signed, cell A80/1.0/2 and A80/3.0/4): V_tight -3.08 and -6.00 %, V_close -2.98 and -5.42 %, V_mesh -0.01 and -0.01 %, V_sil -0.04 and -0.04 %: the volumes that count survivors are eroded by the noise even with the exact shape in the exact place, V_mesh and V_sil are not. The hull x height-map occupancy F alone (`tables_A/f_hull_heightmap.csv`) overshoots the true volume by a median of 28.58 % (camera A, gap 80; gap 0: 28.27, gap 150: 30.86, ring B: 29.60).

Tilt of the start (`tables_A/tilt_mesh_abs.csv`, the four tilt cells, median absolute V_mesh error): R1 0.84, 0.86, 0.82, 0.83 for the starts t0, t5, t15, r30 (R1's rotation has three free parameters: its error does not depend on the start's tilt), R2 0.92, 0.94, 0.96, 0.98, R3f 1.78, 1.78, 1.78, 1.76; R3, which keeps the start's tilt: 1.99, 5.22, 19.04, 16.43; E0 alone: 7.51, 18.05, 42.22, 40.80. Shares above 5 % (`tables_A/tilt_fail_gt5.csv`): R1 10.7, R2 16.8, R3 52.1, R3f 11.8 at t5; R3 78.9 at t15.

Pose error (`tables_A/pose_mesh_abs.csv`, `tables_A/pose_tight_abs.csv`, start t5, the four pose cells, median absolute error at 0, 1 and 3 px): V_mesh of R1 0.86, 0.95, 1.18, of R2 0.94, 1.18, 2.12, of R3f 1.78, 1.78, 1.99, of R2s 1.81, 1.74, 1.81; V_tight of the ORACLE 3.97, 5.59, 13.21 (R1 4.43, 6.40, 14.80): the survivors-based volume rises by 8 to 10 points with 3 px of pose error whatever the fit; whether that is the erosion seen in the DEV ceilings is for the DEV stage to read against them. The decision on the silhouette term is in section 5.

Pass mark of the survey (`tables_A/passmark_all.csv`: fits whose start scale is within a factor of 1.3 of the truth that end within 2 % of the volume, percent of 1440 rows): R1 64.1, R2 45.9, R3f 56.8 (of 660), R3 29.2 (of 240), the extent step started at the true placement (E0o) 14.2; by cell (`tables_A/passmark_by_cell.csv`) R1 passes in 88.3 to 98.3 % of the rows of the 12 cells with 1 mm and in 20.0 to 51.7 % of those with 3 mm, R2 in 75.0 to 85.0 % and 5.0 to 38.3 %.

Start from the extent step (`tables_A/e0start_mesh_abs.csv`, `tables_A/e0start_scale_ratio.csv`, the two cells of the other inputs, median absolute V_mesh error): from E0's placement (kind e0; the median start scale ratio is 0.97) R1 1.25, R2 2.48, R3 4.26, R3f 1.02; from t5 R1 1.32, R2 2.53, R3 4.11, R3f 1.93. The guard decision is in section 5.

Answer to (b). With the true shape R1 and R2 recover V_mesh to within a percent at 1 mm in every cell, and to a few percent at 3 mm (R2 worse than R1 in 11 of 12 cells); they fail where the noise is 3 mm and on thin shapes (disc, dome) and not on the camera gap or the band; R3 keeps the start's tilt and fails with it; the multi-start adds nothing to the median.

### 4.3 (c) Wrong proportions and a wrong shape

Sources: `tables_A/c_abs_mesh.csv`, `tables_A/c_abs_close.csv`, `tables_A/c_abs_tight.csv`, `tables_A/c_abs_sil.csv`, `tables_A/c_kappa.csv`, `tables_A/c_s_sil.csv`.

The five other inputs were run in two cells (camera A, gap 80: band 2 at 1 mm and band 4 at 3 mm; start t5); each row is the median over the 140 rows of the two cells. Median absolute error in percent of V_mesh (`tables_A/c_abs_mesh.csv`), V_close (`tables_A/c_abs_close.csv`), V_tight (`tables_A/c_abs_tight.csv`) and V_sil (`tables_A/c_abs_sil.csv`), by input: `ax0.85`, `ax1.15` the long axis scaled, `h0.85`, `h1.15` the height scaled, `wrong` a clearly wrong shape of the same volume; `orc` is the given shape at its true placement:

`tables_A/c_abs_mesh.csv` (V_mesh):

| input | orc | R1 | R2 | R3f |
|---|---|---|---|---|
| true | 0.01 | 1.32 | 2.53 | 1.93 |
| ax0.85 | 15.01 | 4.99 | 6.74 | 4.95 |
| ax1.15 | 15.00 | 4.82 | 3.50 | 2.85 |
| h0.85 | 15.01 | 10.76 | 2.23 | 7.70 |
| h1.15 | 14.98 | 3.70 | 2.36 | 5.63 |
| wrong | 0.01 | 27.97 | 25.18 | 22.74 |

`tables_A/c_abs_close.csv` (V_close):

| input | orc | R1 | R2 | R3f |
|---|---|---|---|---|
| true | 4.01 | 5.03 | 5.19 | 4.63 |
| ax0.85 | 7.99 | 6.92 | 7.45 | 6.18 |
| ax1.15 | 4.01 | 8.94 | 6.51 | 6.48 |
| h0.85 | 3.56 | 11.76 | 5.74 | 9.74 |
| h1.15 | 5.32 | 6.46 | 5.03 | 5.88 |
| wrong | 11.73 | 17.58 | 15.94 | 16.04 |

`tables_A/c_abs_tight.csv` (V_tight):

| input | orc | R1 | R2 | R3f |
|---|---|---|---|---|
| true | 4.28 | 5.35 | 6.58 | 4.84 |
| ax0.85 | 18.29 | 12.97 | 13.84 | 10.94 |
| ax1.15 | 4.92 | 15.66 | 11.69 | 11.31 |
| h0.85 | 17.40 | 16.90 | 7.08 | 14.62 |
| h1.15 | 5.97 | 10.82 | 5.95 | 8.83 |
| wrong | 32.71 | 38.98 | 33.08 | 34.73 |

`tables_A/c_abs_sil.csv` (V_sil):

| input | orc | R1 | R2 | R3f |
|---|---|---|---|---|
| true | 0.29 | 1.96 | 2.29 | 1.74 |
| ax0.85 | 15.14 | 5.38 | 5.60 | 3.88 |
| ax1.15 | 6.61 | 7.83 | 3.16 | 3.78 |
| h0.85 | 15.20 | 11.58 | 1.78 | 9.17 |
| h1.15 | 12.57 | 3.57 | 2.22 | 5.56 |
| wrong | 25.49 | 27.10 | 23.53 | 25.06 |

Reading, without a rule. With a clearly wrong shape the error of R1 rises from the `true` row to the `wrong` row, from 5.03 to 17.58 for V_close, 1.32 to 27.97 for V_mesh, 1.96 to 27.10 for V_sil and 5.35 to 38.98 for V_tight; for R2 from 5.19 to 15.94 (V_close), 2.53 to 25.18 (V_mesh), 2.29 to 23.53 (V_sil), 6.58 to 33.08 (V_tight). V_close degrades least and V_tight most, for both fits; none of the four is close to the true volume with a wrong shape (the oracle row is 0.01 for V_mesh by construction: the shape has the true volume; V_close 11.73, V_tight 32.71, V_sil 25.49).

R2 against R1 (`tables_A/c_abs_mesh.csv`): R2 repairs the height (h0.85: 2.23 against 10.76; h1.15: 2.36 against 3.70) and partly the long axis (ax1.15: 3.50 against 4.82), has the larger error on ax0.85 (6.74 against 4.99) and with the true shape (2.53 against 1.32, the two cells pooled, the 3 mm cell dominates). R3f: h0.85 7.70, h1.15 5.63, ax0.85 4.95, ax1.15 2.85, true 1.93, wrong 22.74. The stretch of R2 follows the proportion error (`tables_A/c_kappa.csv`, median kappa: h0.85 1.18, h1.15 0.88, true 1.01, ax0.85 0.97, ax1.15 1.08, wrong 0.95). S_sil separates the wrong shape (`tables_A/c_s_sil.csv`): R1 0.63, R2 0.73, R3f 0.68 against 0.96, 0.96, 0.97 with the true shape and 0.88 to 0.96 with wrong proportions.

Answer to (c). Of the four volumes V_close degrades least with a wrong shape and V_tight most; with wrong proportions R2 repairs a height error and not reliably a long-axis error, at the price of a larger error with the true shape at 3 mm.

### 4.4 The bias of the fitted height (read-out)

Not run before the freeze (the planner's change of 2026-12-06 evening: the freeze commit comes first). The height read-out run (`pipeline/tools/s3dfit_height_run.py`: R1, R1s, R3f, R2, R2s of the true shape on the 70 scenes of block A, adding the columns `h_m`, `L_m`, `h_true_m`, `L_true_m`) is added later as a read-out; its command is in the status file STATUS_freeze (outside the repository) for the agent that runs it. Nothing in sections 5 and 6 depends on it.

**Run after the freeze (added 2026-12-06 21:55 CST by the stage-1f worker; the paragraph above is the freeze's text and is not edited).** Written after the freeze commit `05f9b184` (2026-12-06 17:56:24 CST) and after section 8, from the 70 parts of the height read-out run and the tables named below. It is the descriptive item of section 3.7 item 7 ("the bias of the fitted height"), read without a rule: no rule was added, nothing is decided by it and nothing of sections 5 and 6 depends on it. The sentence of section 7 that says the bias of the fitted height is not in this document is the freeze's text and stays as it is; this addition is dated.

Sources: `tables_A_height/h_ratio_cell.csv`, `tables_A_height/h_ratio_cell_p25.csv`, `tables_A_height/h_ratio_cell_p75.csv`, `tables_A_height/L_ratio_cell.csv`, `tables_A_height/h_loss_share.csv`, `tables_A_height/h_orc_check.csv`, `tables_A_height/h_ratio_noise_band.csv`, `tables_A_height/h_paired.csv`, `tables_A_height/h_ratio_family.csv`, `height/height_counts.csv`, `height/check_by_source.csv`, `height/check_vs_cluster_rows.json`, `height/check_vs_frozen_rows.json`, `checks/height_verify.json`.

What ran (`height/height_counts.csv`, computed by `tools/s3dfit_height_counts.py` from the state list of the job, the markers of the tasks and the rows): array job 35978446 (`s3f_height`, submitted 2026-12-06 19:58 CST), 70 tasks, one per scene of block A, one core and 4 GB each, run from a copy of the code of the freeze commit; all 70 tasks ended COMPLETED with exit code 0:0, and all 70 parts were copied here with size and hash checked against the markers that the tasks wrote (70 of 70). Each task re-runs, with the same observations and the same fit calls as the sweep (the bench's own `run_task` and `run_fits`), the fits R1 (7 parameters, no silhouette term), R1s (R1 with the silhouette term alone), R3f (R1's parametrisation with the silhouette term, the prior and the guard), R2 (8 parameters: R1 and a vertical stretch) and R2s (R2 with R3f's terms), and the oracle `orc` (the true shape at its true placement), all with the TRUE shape, from the start t5 at pose level 0, in 17 cells: the 11 focus cells of section 3.1 (orc, R1, R1s, R3f, R2, R2s) and 6 more cells that tell the noise and the outline erosion apart (the gaps 0 and 80 at sigma_0 3 mm with band 0 and with band 2, and at 1 mm with band 4; orc, R1, R1s and R3f only). That is 90 rows per scene (6300 rows) and no failed fit (0 of 6300 rows). The parts hold 51 rows per scene more, the restricted starts of R1 (`R1.single`, `R1.scales`, `R1.turns`; section 4.2), which the height tables do not use: 141 rows per scene, 9870 rows. The wall time of a task was 107 s at the least and 1162 s at the most, 21863 s in all. `h_m` is the extent of the placed mesh along the item plane's normal and `L_m` the longest chord of its footprint (the convex hull of its vertices projected on the plane); `h_true_m` and `L_true_m` are the same of the true object at its true placement; r_h = h_m / h_true_m and r_L = L_m / L_true_m (1 = unbiased, below 1 = too low or too small).

Identity check (`height/check_vs_cluster_rows.json`, `height/check_vs_frozen_rows.json`, `height/check_by_source.csv`; the fits are deterministic, so V_mesh, the median residual and the objective of every (scene, cell, fit) that the sweep also has must equal the sweep's row to 1e-12, which makes this run also a second run of the sweep's rows). Against the cluster's own rows of block A (section 8) the 4690 comparisons of V_mesh differ by 2.6e-16 relative at most, the 3500 of the objective by 2.9e-16 relative and the 3500 of the median residual by 4.4e-16 mm: equal to 1e-12 in all three. Against the rows of the freeze, whose 10 sphere scenes were computed on this machine (section 4.0), the same comparisons differ by 0.0146 relative at most (V_mesh), 0.0067 (objective) and 0.0294 mm (median residual). Split by the source of the freeze's part, the 60 scenes of the cluster (4020 comparisons) differ by 2.6e-16, 2.9e-16 and 4.4e-16 at most and the share of comparisons that differ is 0.0, 0.0 and 0.0; the 10 scenes of this machine (670 comparisons) differ by 0.0146, 0.0067 and 0.0294 mm at most, and the share of comparisons that differ is 0.746 (V_mesh), 0.998 (objective) and 1.0 (median residual). These 10 scenes are the ones for which section 4.0 reports that the two environments do not give the same fits.

The height tables were recomputed from the rows by code that shares nothing with the tables module (`checks/height_verify.json`, written by `tools/s3dfit_height_counts.py verify`: plain loops and dictionaries, its own bootstrap with another seed and 20000 draws). The statistics that are exact (the cell medians and quartiles, the shares, the oracle check, the family medians, the pooled medians and the paired medians, every n_scenes, and the blank cells) agree in all 738 comparisons, 0 differ (the largest difference 2.2e-16). The interval ends of the 51 rows with intervals (30 of `tables_A_height/h_ratio_noise_band.csv`, 21 of `tables_A_height/h_paired.csv`) are each the 2.5th or 97.5th percentile of the independent bootstrap to within the sampling error of a percentile of 2000 draws (the rule is in the file; 0 of 51 rows outside it); the row nearest to the limit is `R2 - R1` at 1 mm and band 0, whose upper end is a low draw of its own 2000 draws, 3.98 standard errors from the 97.5th percentile where the rule allows 4. The 72 tables of block A that the same run wrote next to the height tables are byte for byte the committed `tables_A` (72 of 72).

`tables_A_height/h_ratio_cell.csv`: the median over the 70 scenes of r_h in the 17 cells, per fit (cell = camera and gap / sigma_0 in mm / band in px, as in section 4.2; blank where the fit was not run in the cell):

| cell | orc | R1 | R1s | R3f | R2 | R2s |
|---|---|---|---|---|---|---|
| A0/1.0/0 | 1.000 | 1.003 | 1.006 | 1.007 | 1.008 | 1.006 |
| A0/1.0/2 | 1.000 | 1.004 | 1.006 | 1.006 | 1.008 | 1.006 |
| A0/1.0/4 | 1.000 | 1.003 | 1.005 | 1.007 |  |  |
| A0/3.0/0 | 1.000 | 1.100 | 1.051 | 1.051 |  |  |
| A0/3.0/2 | 1.000 | 1.110 | 1.059 | 1.066 |  |  |
| A0/3.0/4 | 1.000 | 1.127 | 1.068 | 1.067 | 1.118 | 1.075 |
| A150/1.0/0 | 1.000 | 1.004 | 1.005 | 1.008 | 1.007 | 1.006 |
| A150/1.0/2 | 1.000 | 1.004 | 1.005 | 1.006 | 1.007 | 1.005 |
| A150/3.0/4 | 1.000 | 1.121 | 1.070 | 1.071 | 1.120 | 1.084 |
| A80/1.0/0 | 1.000 | 1.003 | 1.005 | 1.007 | 1.006 | 1.006 |
| A80/1.0/2 | 1.000 | 1.004 | 1.005 | 1.007 | 1.009 | 1.007 |
| A80/1.0/4 | 1.000 | 1.003 | 1.005 | 1.007 |  |  |
| A80/3.0/0 | 1.000 | 1.103 | 1.060 | 1.055 |  |  |
| A80/3.0/2 | 1.000 | 1.122 | 1.076 | 1.074 |  |  |
| A80/3.0/4 | 1.000 | 1.126 | 1.069 | 1.071 | 1.120 | 1.082 |
| B/1.0/2 | 1.000 | 1.004 | 1.006 | 1.008 | 1.010 | 1.007 |
| B/3.0/4 | 1.000 | 1.116 | 1.074 | 1.074 | 1.117 | 1.090 |

The 25th and 75th percentiles over the scenes (`tables_A_height/h_ratio_cell_p25.csv`, `tables_A_height/h_ratio_cell_p75.csv`, with the medians of `tables_A_height/h_ratio_cell.csv`): in the standard cell A80/1.0/2, R1 has the quartiles 1.001 and 1.014 around the median 1.004, R1s has the quartiles 1.002 and 1.010 around the median 1.005 and R3f has the quartiles 1.004 and 1.014 around the median 1.007; in the hard cell A80/3.0/4, R1 has the quartiles 1.063 and 1.205 around the median 1.126, R1s has the quartiles 1.023 and 1.161 around the median 1.069 and R3f has the quartiles 1.020 and 1.161 around the median 1.071 (the quartiles of R2 and R2s are in the files). The percentage of fits whose fitted height is more than 5 % below the true height (`tables_A_height/h_loss_share.csv`) is 0.0 in every one of the 17 cells for every fit, the oracle included.

`tables_A_height/h_ratio_noise_band.csv`: r_h per noise level and outline band, pooled over the A cameras with the gaps 0 and 80 (per scene the median over the cells of that noise level and band, then the median over the 70 scenes), with a 95 % interval of 2000 bootstrap draws over scenes (the paired differences below are pooled the same way); `orc` is 1.0 [1.0, 1.0] in every row and is left out; R2 and R2s exist only where there are focus cells, so not at (1 mm, band 4), (3 mm, band 0) and (3 mm, band 2):

| noise_mm | band_px | fit | n_scenes | median [lo, hi] |
|---|---|---|---|---|
| 1.0 | 0 | R1 | 70 | 1.004 [1.002, 1.006] |
| 1.0 | 0 | R1s | 70 | 1.006 [1.004, 1.007] |
| 1.0 | 0 | R2 | 70 | 1.006 [1.004, 1.011] |
| 1.0 | 0 | R2s | 70 | 1.006 [1.005, 1.008] |
| 1.0 | 0 | R3f | 70 | 1.007 [1.005, 1.010] |
| 1.0 | 2 | R1 | 70 | 1.004 [1.003, 1.007] |
| 1.0 | 2 | R1s | 70 | 1.006 [1.005, 1.007] |
| 1.0 | 2 | R2 | 70 | 1.009 [1.005, 1.012] |
| 1.0 | 2 | R2s | 70 | 1.006 [1.005, 1.008] |
| 1.0 | 2 | R3f | 70 | 1.007 [1.005, 1.009] |
| 1.0 | 4 | R1 | 70 | 1.003 [1.002, 1.006] |
| 1.0 | 4 | R1s | 70 | 1.005 [1.004, 1.007] |
| 1.0 | 4 | R3f | 70 | 1.007 [1.005, 1.010] |
| 3.0 | 0 | R1 | 70 | 1.102 [1.075, 1.139] |
| 3.0 | 0 | R1s | 70 | 1.055 [1.037, 1.084] |
| 3.0 | 0 | R3f | 70 | 1.055 [1.037, 1.086] |
| 3.0 | 2 | R1 | 70 | 1.114 [1.084, 1.145] |
| 3.0 | 2 | R1s | 70 | 1.073 [1.043, 1.092] |
| 3.0 | 2 | R3f | 70 | 1.072 [1.044, 1.089] |
| 3.0 | 4 | R1 | 70 | 1.127 [1.091, 1.156] |
| 3.0 | 4 | R1s | 70 | 1.067 [1.043, 1.096] |
| 3.0 | 4 | R2 | 70 | 1.117 [1.098, 1.141] |
| 3.0 | 4 | R2s | 70 | 1.076 [1.066, 1.100] |
| 3.0 | 4 | R3f | 70 | 1.066 [1.043, 1.099] |

`tables_A_height/h_paired.csv`: the paired differences of r_h in the same pooled form (first fit minus second; positive = the first is taller), the median over the 70 scenes with a 95 % interval of 2000 bootstrap draws: the silhouette term alone (R1s - R1), the silhouette term with the prior and the guard (R3f - R1), the vertical stretch (R2 - R1), the silhouette term on the stretch (R2s - R2) and R2s - R3f:

| pair | noise_mm | band_px | n_scenes | median_diff [lo, hi] |
|---|---|---|---|---|
| R1s - R1 | 1.0 | 0 | 70 | +0.0001 [-0.0011, +0.0026] |
| R1s - R1 | 1.0 | 2 | 70 | -0.0001 [-0.0013, +0.0017] |
| R1s - R1 | 1.0 | 4 | 70 | -0.0004 [-0.0015, +0.0010] |
| R1s - R1 | 3.0 | 0 | 70 | -0.0408 [-0.0467, -0.0361] |
| R1s - R1 | 3.0 | 2 | 70 | -0.0416 [-0.0481, -0.0364] |
| R1s - R1 | 3.0 | 4 | 70 | -0.0533 [-0.0571, -0.0437] |
| R3f - R1 | 1.0 | 0 | 70 | +0.0001 [-0.0012, +0.0021] |
| R3f - R1 | 1.0 | 2 | 70 | +0.0002 [-0.0012, +0.0024] |
| R3f - R1 | 1.0 | 4 | 70 | +0.0001 [-0.0013, +0.0031] |
| R3f - R1 | 3.0 | 0 | 70 | -0.0413 [-0.0479, -0.0366] |
| R3f - R1 | 3.0 | 2 | 70 | -0.0416 [-0.0514, -0.0371] |
| R3f - R1 | 3.0 | 4 | 70 | -0.0537 [-0.0570, -0.0418] |
| R2 - R1 | 1.0 | 0 | 70 | +0.0004 [-0.0000, +0.0012] |
| R2 - R1 | 1.0 | 2 | 70 | +0.0009 [+0.0001, +0.0023] |
| R2 - R1 | 3.0 | 4 | 70 | +0.0033 [-0.0109, +0.0260] |
| R2s - R2 | 1.0 | 0 | 70 | -0.0025 [-0.0054, -0.0006] |
| R2s - R2 | 1.0 | 2 | 70 | -0.0023 [-0.0042, -0.0009] |
| R2s - R2 | 3.0 | 4 | 70 | -0.0431 [-0.0502, -0.0356] |
| R2s - R3f | 1.0 | 0 | 70 | -0.0001 [-0.0012, +0.0004] |
| R2s - R3f | 1.0 | 2 | 70 | -0.0002 [-0.0008, +0.0004] |
| R2s - R3f | 3.0 | 4 | 70 | +0.0040 [+0.0006, +0.0101] |

`tables_A_height/L_ratio_cell.csv`: the same for the footprint ratio r_L (median over the 70 scenes):

| cell | orc | R1 | R1s | R3f | R2 | R2s |
|---|---|---|---|---|---|---|
| A0/1.0/0 | 1.000 | 1.000 | 1.003 | 1.003 | 0.999 | 1.003 |
| A0/1.0/2 | 1.000 | 1.000 | 1.003 | 1.003 | 0.998 | 1.002 |
| A0/1.0/4 | 1.000 | 0.999 | 1.002 | 1.003 |  |  |
| A0/3.0/0 | 1.000 | 1.017 | 1.010 | 1.011 |  |  |
| A0/3.0/2 | 1.000 | 1.004 | 1.008 | 1.009 |  |  |
| A0/3.0/4 | 1.000 | 0.997 | 1.009 | 1.009 | 0.985 | 1.001 |
| A150/1.0/0 | 1.000 | 1.000 | 1.003 | 1.003 | 0.999 | 1.002 |
| A150/1.0/2 | 1.000 | 0.999 | 1.002 | 1.002 | 0.998 | 1.002 |
| A150/3.0/4 | 1.000 | 0.993 | 1.007 | 1.009 | 0.980 | 1.000 |
| A80/1.0/0 | 1.000 | 1.000 | 1.003 | 1.003 | 0.999 | 1.002 |
| A80/1.0/2 | 1.000 | 1.000 | 1.002 | 1.003 | 0.998 | 1.002 |
| A80/1.0/4 | 1.000 | 0.998 | 1.003 | 1.003 |  |  |
| A80/3.0/0 | 1.000 | 1.016 | 1.009 | 1.011 |  |  |
| A80/3.0/2 | 1.000 | 1.003 | 1.008 | 1.009 |  |  |
| A80/3.0/4 | 1.000 | 0.996 | 1.009 | 1.009 | 0.985 | 1.000 |
| B/1.0/2 | 1.000 | 0.999 | 1.002 | 1.003 | 0.998 | 1.002 |
| B/3.0/4 | 1.000 | 0.996 | 1.010 | 1.009 | 0.983 | 1.000 |

`tables_A_height/h_ratio_family.csv`: the median of r_h by family in the standard cell A80/1.0/2 and the hard cell A80/3.0/4 (10 scenes per family):

| cell | family | orc | R1 | R1s | R3f | R2 | R2s |
|---|---|---|---|---|---|---|---|
| A80/1.0/2 | banana | 1.000 | 1.012 | 1.006 | 1.010 | 1.013 | 1.009 |
| A80/1.0/2 | box | 1.000 | 1.003 | 1.007 | 1.006 | 1.005 | 1.008 |
| A80/1.0/2 | disc | 1.000 | 1.031 | 1.011 | 1.016 | 1.024 | 1.013 |
| A80/1.0/2 | dome | 1.000 | 1.003 | 1.008 | 1.009 | 1.003 | 1.005 |
| A80/1.0/2 | ellipsoid | 1.000 | 1.002 | 1.005 | 1.006 | 1.011 | 1.005 |
| A80/1.0/2 | sphere | 1.000 | 1.001 | 1.000 | 1.000 | 1.006 | 1.003 |
| A80/1.0/2 | torus | 1.000 | 1.013 | 1.009 | 1.013 | 1.011 | 1.012 |
| A80/3.0/4 | banana | 1.000 | 1.150 | 1.096 | 1.095 | 1.162 | 1.098 |
| A80/3.0/4 | box | 1.000 | 1.113 | 1.068 | 1.063 | 1.096 | 1.059 |
| A80/3.0/4 | disc | 1.000 | 1.364 | 1.249 | 1.245 | 1.398 | 1.247 |
| A80/3.0/4 | dome | 1.000 | 1.136 | 1.078 | 1.081 | 1.080 | 1.084 |
| A80/3.0/4 | ellipsoid | 1.000 | 1.067 | 1.024 | 1.020 | 1.117 | 1.072 |
| A80/3.0/4 | sphere | 1.000 | 1.027 | 1.010 | 1.008 | 1.076 | 1.040 |
| A80/3.0/4 | torus | 1.000 | 1.207 | 1.143 | 1.144 | 1.183 | 1.143 |

Reading, without a rule (section 3.7 item 7):

* Level (`tables_A_height/h_ratio_cell.csv`): the median ratio of every fit other than the oracle is above 1 in every cell where it was run. Ranges over the cells where the fit was run: at sigma_0 = 1 mm R1 1.003 to 1.004, R1s 1.005 to 1.006, R3f 1.006 to 1.008, R2 1.006 to 1.010, R2s 1.005 to 1.007; at sigma_0 = 3 mm R1 1.100 to 1.127, R1s 1.051 to 1.076, R3f 1.051 to 1.074, R2 1.117 to 1.120, R2s 1.075 to 1.090.
* Intervals (`tables_A_height/h_ratio_noise_band.csv`): the lower end of the interval of every fit other than the oracle is above 1 in every row of the table; the row with the lowest lower end is R1 at 1 mm and band 0, 1.004 [1.002, 1.006], the row with the highest upper end is R1 at 3 mm and band 4, 1.127 [1.091, 1.156].
* Silhouette term (`tables_A_height/h_paired.csv`, differences of r_h): at 3 mm every median difference listed is negative and every interval excludes 0: R1s - R1 -0.0408 [-0.0467, -0.0361] (band 0), -0.0416 [-0.0481, -0.0364] (band 2), -0.0533 [-0.0571, -0.0437] (band 4); R3f - R1 -0.0413 [-0.0479, -0.0366] (band 0), -0.0416 [-0.0514, -0.0371] (band 2), -0.0537 [-0.0570, -0.0418] (band 4); R2s - R2 -0.0431 [-0.0502, -0.0356] (band 4). At 1 mm the intervals of R1s - R1 and R3f - R1 include 0 in all three bands; those of R2s - R2 exclude 0 in the two bands where it was run (-0.0025 [-0.0054, -0.0006] at band 0, -0.0023 [-0.0042, -0.0009] at band 2).
* Stretch (`tables_A_height/h_paired.csv`): R2 - R1 at 1 mm and band 0: +0.0004 [-0.0000, +0.0012] (includes 0); R2 - R1 at 1 mm and band 2: +0.0009 [+0.0001, +0.0023] (excludes 0); R2 - R1 at 3 mm and band 4: +0.0033 [-0.0109, +0.0260] (includes 0); R2s - R3f at 1 mm and band 0: -0.0001 [-0.0012, +0.0004] (includes 0); R2s - R3f at 1 mm and band 2: -0.0002 [-0.0008, +0.0004] (includes 0); R2s - R3f at 3 mm and band 4: +0.0040 [+0.0006, +0.0101] (excludes 0).
* Footprint (`tables_A_height/L_ratio_cell.csv`): the median footprint ratio of every fit other than the oracle lies between 0.980 (R2 in A150/3.0/4) and 1.017 (R1 in A0/3.0/0) in all cells where it was run.
* Families (`tables_A_height/h_ratio_family.csv`, 10 scenes per family): the family with the largest median ratio is disc for every fit in both cells (A80/3.0/4: R1 1.364, R1s 1.249, R3f 1.245, R2 1.398, R2s 1.247; A80/1.0/2: R1 1.031, R1s 1.011, R3f 1.016, R2 1.024, R2s 1.013); the smallest median ratio in A80/3.0/4 is that of sphere for R1, R1s and R3f (1.027, 1.010 and 1.008).
* Oracle (`tables_A_height/h_orc_check.csv`): the oracle gives back the true height and the true footprint in all 1190 rows (17 cells x 70 scenes): r_h from 0.999999999999998 to 1.00000000000001, r_L from 0.9999999999999987 to 1.0000000000000027.

**Does not show:** anything about real foods (the list of section 3.2 holds: the plane is exact, the depth noise independent and Gaussian, no mask error, an emulated carve, no sensor model); the ratios are those of the TRUE shape from the start t5 at pose level 0 only (no wrong shape, no pose error, no other start), over seven smooth compact families. The loss of height that amendment A3 item 4 of `docs/S3D_FIT.md` predicts for real scans (from a raised item plane and a low upper cap under one sensor) cannot appear on this bench: A3 itself says that the synthetic scenes use the exact plane and cannot show it; its check is the height read-out of TRUE x FIT on the DEV foods, not this one.

Reproduction (from the repository root; the 70 parts are in `results/s3dfit/synth/height/parts/`, untracked like the other parts):

```
PYTHONPATH=pipeline python3 -m tools.s3dfit_height_run assemble --out results/s3dfit/synth/height
PYTHONPATH=pipeline python3 -m eval.s3dfit_synth_tables --rows results/s3dfit/synth/rows_A.csv.gz --block A --height-rows results/s3dfit/synth/height/height_rows_A.csv.gz --out results/s3dfit/synth/tables_A_height
PYTHONPATH=pipeline python3 -m tools.s3dfit_height_counts counts
PYTHONPATH=pipeline python3 -m tools.s3dfit_height_counts verify
```

### 4.5 (e) Cost

Sources: `checks/cost_by_source.csv`.

`checks/cost_by_source.csv`: seconds per fit on one core of the cluster (single-threaded BLAS), the 60 scenes whose part came from the cluster (columns: number of fits, mean, median, 90th and 99th percentile, maximum):

| fit | fits | mean | median | p90 | p99 | max |
|---|---|---|---|---|---|---|
| E0 | 2760 | 0.27 | 0.20 | 0.31 | 3.12 | 4.40 |
| E0i | 1260 | 6.61 | 5.30 | 12.13 | 25.26 | 70.28 |
| R1 | 3360 | 4.82 | 4.47 | 7.47 | 12.15 | 23.60 |
| R2 | 3360 | 3.81 | 3.42 | 6.38 | 9.49 | 13.53 |
| R3 | 1080 | 4.72 | 4.56 | 6.79 | 7.98 | 8.61 |
| R3f | 2580 | 4.16 | 3.99 | 5.81 | 8.83 | 12.23 |
| R2s | 2580 | 4.67 | 4.55 | 6.88 | 9.35 | 11.44 |

The target of section 3.4 (at most 20 s per fit on one core) is met by the median and the 99th percentile of every library fit; one R1 fit exceeds it (maximum 23.60 s) and the legacy ICP of E0i does at its 99th percentile (25.26 s). A scene of 543 rows took a mean of 1281 s (median 1311 s, maximum 2036 s) on one cluster core: the shortest family is box (877 s on average), the longest dome (1539 s). The ten sphere scenes of the first wave took a mean of 11326 s each on this machine at a load of 50 to 95 on 24 threads (R1: median 57.74 s per fit); that is a measure of the load and is not used.

### 4.6 Deliberate defects in the frozen module

Sources: `checks/mutants_fit.json`.

`tools/s3dfit_mutants_fit.py` was run on the frozen `pipeline/eval/s3dfit_fit.py` (`checks/mutants_fit.json`, 2026-12-06 17:38 CST): 29 of 29 defects are caught by `pipeline/tests/test_s3dfit_fit.py`, none survives. The list of section 3.5 has 26 defects; the freeze added 3 on the do-no-harm rule (`dnh_ignores_s_sil`, `dnh_s_sil_wrong_side`, `dnh_residual_wrong_side`) because the rule gained its S_sil condition. The earlier run of stage 1b (25 of 26) had missed `no_free_space_in_the_objective`, for which a test was added then; it is caught here.

## 5. Do-no-harm, S_sil and the decisions of the frozen list (d)

Every decision below is made by the rule that was committed before the data: section 3.6 (the planner's amendment: block A, the halves) and section 3.7 (the stage-1c pre-declaration). The rule is quoted, then the table row with its 95 % interval (bootstrap over scenes, 2000 draws). `paired_*` tables: per scene the median over the pooled cells of the difference of the two fits' absolute V_mesh errors in the same cell, input and start, then the median over the 70 scenes; negative = the first fit is better; values in percentage points.

### 5.1 The silhouette term in R7 and R8 (rule of section 3.7 item 1)

Sources: `tables_A/paired_pose_mesh.csv`, `tables_A/paired_pose_tight.csv`, `tables_A/pose_close_abs.csv`, `tables_A/pose_s_sil.csv`.

Rule: "The term survives the pose-error validation of A1 item 2 for R7 iff, in the cells with per-frame pose error (the four tilt cells, start t5, pooled over the four cells, `paired_pose_mesh`), the median paired difference of the absolute V_mesh error, R3f minus R1, is at most 0 at pose 1 px AND at pose 3 px; for R8 the same with R2s minus R2. A positive median at either level removes the term from that fit, whatever its interval (the interval is stated)." R7 with the term is R3f, R8 with the term is R2s.

`tables_A/paired_pose_mesh.csv` (median [95 % interval], 70 scenes, 4 cells; the rows of the rule and, below them, the read-outs):

| pair | pose (px) | median [interval] |
|---|---|---|
| R3f - R1 | 1 | +0.746 [0.323, 1.288] |
| R3f - R1 | 3 | +0.441 [0.008, 0.978] |
| R2s - R2 | 1 | +0.163 [-0.110, 0.583] |
| R2s - R2 | 3 | -0.384 [-0.572, -0.266] |
| R1s - R1 | 1 | -0.011 [-0.142, 0.160] |
| R1s - R1 | 3 | -0.217 [-0.410, -0.004] |
| R3f - R1s | 1 | +0.423 [0.115, 0.800] |
| R3f - R1s | 3 | +0.206 [0.055, 0.640] |
| R2 - R1 | 0 | +0.085 [0.038, 0.276] |
| R2 - R1 | 1 | +0.157 [-0.022, 0.362] |
| R2 - R1 | 3 | +0.363 [0.200, 0.594] |

Decision for R7: R3f minus R1 is +0.746 [0.323, 1.288] at 1 px and +0.441 [0.008, 0.978] at 3 px, positive at both levels (the interval excludes 0 at both). The term is removed from R7: **R7 = R1, without the silhouette term, the prior and the guard.**

Decision for R8: R2s minus R2 is +0.163 [-0.110, 0.583] at 1 px and -0.384 [-0.572, -0.266] at 3 px. The median at 1 px is positive (its interval includes 0), so by the rule the term is removed from R8 although at 3 px the gain is clear (the interval excludes 0, on the negative side): **R8 = R2, without the term.** Neither frozen candidate carries the term, so the two frozen candidates do not differ in their terms.

Reported next to the rule and not part of it (section 3.7 item 1; `tables_A/paired_pose_mesh.csv`). The term alone (R1s minus R1) is not behind R1 at 1 px (-0.011 [-0.142, 0.160]) and is ahead at 3 px (-0.217 [-0.410, -0.004]); R3f minus R1s, the prior on log scale and stretch together with the guard, costs +0.423 [0.115, 0.800] at 1 px and +0.206 [0.055, 0.640] at 3 px: R3f fails the rule because of the prior and the guard, not because of the term. The rule is on R3f and R2s, as pre-declared, and its outcome stands. The excess of V_tight over the oracle (`tables_A/paired_pose_tight.csv`): R3f minus R1 -0.014 [-0.058, 0.004] at 1 px and 0.000 [-0.025, 0.004] at 3 px; R2s minus R2 -0.125 [-0.265, -0.045] and -0.135 [-0.208, -0.018]. The median absolute V_close error (`tables_A/pose_close_abs.csv`) at 1 and 3 px: R1 6.16 and 14.61, R3f 5.71 and 13.72, R2 6.39 and 14.79, R2s 5.80 and 13.46. S_sil (`tables_A/pose_s_sil.csv`) at 1 px: 0.96 for R1, R1s, R3f, R2 and R2s alike; at 3 px 0.92 for R1 and R2 and 0.93 for R1s, R3f and R2s. Read together: with the term the median V_close error is lower at 3 px for both pairs, the V_tight excess is lower for R2s against R2 and unchanged for R3f against R1, and V_mesh is higher at small pose error for both; the rule reads V_mesh.

### 5.2 R3, the survey's recipe with the start's tilt (rule of section 3.7 item 3)

Sources: `tables_A/paired_tilt_mesh.csv`.

Rule: "*R3* (the survey's recipe, the tilt of the start kept) leaves the frozen list iff its median paired absolute V_mesh error is larger than R1's at the start tilt t5 or at t15 (`paired_tilt_mesh`, pooled over the four tilt cells, pose 0). It stays a read-out of the library."

`tables_A/paired_tilt_mesh.csv`:

| pair | start | median [interval] |
|---|---|---|
| R3 - R1 | t0 | +0.745 [0.446, 1.151] |
| R3 - R1 | t5 | +5.189 [3.341, 7.554] |
| R3 - R1 | t15 | +20.081 [14.998, 23.586] |
| R3 - R1 | r30 | +15.715 [11.489, 22.332] |

Decision: R3 minus R1 is +5.189 [3.341, 7.554] at t5 and +20.081 [14.998, 23.586] at t15, positive at both: **R3 leaves the frozen list** and stays a read-out of the library (R3 is not a candidate).

### 5.3 The guard (rule of section 3.7 item 4)

Sources: `tables_A/paired_e0start_mesh.csv`.

Rule: "*The guard* [...] stays iff, at the extent-step start e0 (`paired_e0start_mesh`, pooled over the two cells), the median paired absolute V_mesh error of R3f minus R1 is at most 1 percentage point; otherwise the freeze names the guard to pass for extent-step starts, and no constant of the module is changed. If neither frozen fit carries the term, the guard and the prior are not part of the frozen fits."

`tables_A/paired_e0start_mesh.csv`, R3f minus R1 at the start e0: -0.884 [-1.489, -0.529] (at t5, for reference: -0.185 [-0.433, 0.128]), at most 1: the guard of the module (`GUARD`) stays and no constant is changed. Since neither frozen fit carries the term (section 5.1), the guard and the prior are not part of the frozen fits.

### 5.4 The do-no-harm thresholds (rule of section 3.7 item 5)

Sources: `tables_A/dnh_rule_best.csv`, `tables_A/dnh_rule_grid.csv`, `tables_A/dnh_fire_cell.csv`, `tables_A/dnh_fire_input.csv`, `checks/freeze_verify.json`.

Rule (abridged: the grid of thresholds, listed in section 3.7 item 5, is left out as [...]): "`DNH_MAX_RES_MM` and `DNH_MAX_OUT` are the pair of `dnh_rule_best`: the pair of the module's grid [...] with the largest TPR minus FPR on the `cal` half over the rows of R1, R2, R3f and R2s (all inputs, starts and cells at pose 0; positives = fits with an absolute V_mesh error of at least 10 %, negatives below 5 %; ties go to the first pair of the module's loop order). What is reported is its behaviour on the `test` half (TPR, FPR, the firing on the true shape by cell and on the other inputs: `dnh_rule_best`, `dnh_fire_cell`, `dnh_fire_input`); the pair is not chosen again on the `test` half." The halves are those of section 3.6 item 5: `cal` = the block-A seeds of volume rank 0, 4, 8, 12, 16 of every family (35 scenes), `test` = rank 2, 6, 10, 14, 18 (35 scenes).

`tables_A/dnh_rule_best.csv` (the `cal` half: TPR minus FPR, the rates; the `test` half: the rates and the numbers of fits):

| max_res_mm | max_out | youden_cal | tpr_cal | fpr_cal | tpr_test | fpr_test | n_bad_test | n_good_test |
|---|---|---|---|---|---|---|---|---|
| 3.0 | 0.15 | 0.6219 | 0.7708 | 0.1488 | 0.7467 | 0.1182 | 683 | 4231 |

Decision: **`DNH_MAX_RES_MM` = 3.0 mm and `DNH_MAX_OUT` = 0.15** (a fit falls back when its median seen-surface residual exceeds the first or more than the second of its volume lies in voxels seen empty, or it failed). The independent recomputation finds the same pair and no tie at the maximum (`checks/freeze_verify.json`). The provisional values were 4 mm and 0.15 (the residual threshold changes, the output threshold does not).

Behaviour on the `test` half (`tables_A/dnh_rule_grid.csv`, the row of the pair): over R1, R2, R3f and R2s the rule fires on 0.7467 of the fits that are 10 % or more off and on 0.1182 of those below 5 %; it fires on 0.2029 of the rows with the true shape and on 0.4150 of the rows with another input. By cell, on the true shape (`tables_A/dnh_fire_cell.csv`, `test` half, percent of the fits that fire): in the 12 cells with sigma_0 = 1 mm R1 and R2 never fire (0.0), R3f at most 4.3 and R2s at most 2.9; in the 12 cells with sigma_0 = 3 mm R1 fires on 48.6 to 68.6 % and R2 on 48.6 to 68.6 %. The rule is dominated by the noise level of the scan: at 1 mm no fit with the true shape falls back, at 3 mm about half of them do.

`tables_A/dnh_fire_input.csv` (percent of the `test`-half fits that fire, by input):

| input | R1 | R2 | R3f | R2s |
|---|---|---|---|---|
| true | 24.5 | 23.5 | 14.1 | 15.2 |
| ax0.85 | 34.3 | 34.3 | 37.1 | 32.9 |
| ax1.15 | 32.9 | 32.9 | 30.0 | 28.6 |
| h0.85 | 28.6 | 25.7 | 22.9 | 21.4 |
| h1.15 | 28.6 | 24.3 | 31.4 | 25.7 |
| wrong | 88.6 | 84.3 | 94.3 | 91.4 |

### 5.5 S_sil in the rule (rule of section 3.7 item 5)

Sources: `tables_A/dnh_rule_sil.csv`, `tables_A/dnh_single_scores.csv`.

Rule (abridged: the grid of T_S is left out as [...]): "S_sil enters the rule iff adding the condition "S_sil < T_S" (T_S the best of [...] on the `cal` half, `dnh_rule_sil`) raises TPR minus FPR on the `test` half by at least 0.05; otherwise S_sil is a score only (its AUC on the `test` half is in `dnh_single_scores`)."

`tables_A/dnh_rule_sil.csv`:

| rule | T_S | youden_cal | tpr_test | fpr_test | youden_test | delta_youden_test |
|---|---|---|---|---|---|---|
| two conditions |  | 0.6219 | 0.7467 | 0.1182 | 0.6285 | 0.0000 |
| plus S_sil < 0.95 | 0.95 | 0.6993 | 0.9619 | 0.2307 | 0.7313 | 0.1027 |

Decision (`tables_A/dnh_rule_sil.csv`): adding the condition raises TPR minus FPR on the `test` half from 0.6285 to 0.7313, an increase of 0.1027, at least 0.05: **S_sil enters the rule, with T_S = 0.95** (`DNH_MIN_S_SIL`; a fit also falls back when its S_sil is below it). T_S is the upper end of the declared grid: a stricter threshold was not examined. As a single score on the `test` half (`tables_A/dnh_single_scores.csv`, AUC) S_sil is the best of the three for R1 (0.922 against 0.827 for the residual and 0.758 for the share outside) and for R2 (0.939 against 0.860 and 0.888), also for R3f (0.871 against 0.837 and 0.849); for R2s the share outside is slightly higher (0.933 against 0.930 for S_sil and 0.869 for the residual).

### 5.6 The fallback (rule of section 3.7 item 6)

Sources: `tables_A/dnh_fallback.csv`, `checks/dnh_fallback_final_rule.csv`.

Rule: "The fallback is one of the closed list of `docs/S3D_FIT.md` (none, e0i, plane, drop). Only `e0i` can be judged on synthetic rows: it is named iff, on the `test` rows that the rule flags and that E0i also has (`dnh_fallback`), the median absolute V_mesh error of E0i is smaller than the fit's and E0i is better on at least half of those rows; otherwise the freeze names `none` (the flags are read-outs). `plane` and `drop` need a plane-closing baseline and several views, which the synthetic scenes do not have; they are left to the rule of the DEV stage."

`tables_A/dnh_fallback.csv` (the two conditions of `dnh_rule_best`, as pre-declared; median absolute V_mesh error in percent):

| fit | flagged rows with E0i | fit | E0i | E0i better (%) |
|---|---|---|---|---|
| R1 | 225 | 7.36 | 14.77 | 39.6 |
| R2 | 213 | 8.81 | 15.24 | 38.0 |
| R3f | 210 | 8.09 | 17.26 | 33.8 |
| R2s | 204 | 7.44 | 15.51 | 28.4 |

Decision (`tables_A/dnh_fallback.csv`): E0i's median error is larger than the fit's for all four fits and E0i is better on 28.4 to 39.6 % of the flagged rows, fewer than half: **the fallback is `none`** (the do-no-harm flag is a read-out; it changes no volume). The same table for the rule WITH the S_sil condition (`checks/dnh_fallback_final_rule.csv`, a read-out, written by `tools/s3dfit_freeze_verify.py`) gives the same answer: E0i is the closer fit on 22.4 to 29.2 % of 331 to 442 flagged rows, its median error 14.15 to 15.91 against 5.24 to 7.25 for the fits. `plane` and `drop` are left to the DEV stage.

### 5.7 The decisions in one list

Sources: `tables_A/dnh_rule_best.csv`, `tables_A/dnh_rule_sil.csv`.

1. R7 = R1 (no silhouette term): rule of section 3.7 item 1, R3f minus R1 positive at 1 px and at 3 px (section 5.1).
2. R8 = R2 (no silhouette term): rule of section 3.7 item 1, R2s minus R2 positive at 1 px (section 5.1).
3. Both R7 and R8 are frozen (section 3.7 item 2); R2 against R1 is reported in sections 4.2, 4.3 and 5.1 and not chosen between.
4. R3 leaves the frozen list: rule of section 3.7 item 3 (section 5.2). R3f, R2s and R1s stay as read-outs of the library.
5. The guard and the prior are not part of the frozen fits; the module's `GUARD` is unchanged: rule of section 3.7 item 4 (section 5.3).
6. `DNH_MAX_RES_MM` = 3.0 and `DNH_MAX_OUT` = 0.15: rule of section 3.7 item 5, the pair of `dnh_rule_best` (section 5.4).
7. S_sil enters the rule, `DNH_MIN_S_SIL` = 0.95: rule of section 3.7 item 5, an increase of 0.1027 (section 5.5).
8. The fallback is `none`: rule of section 3.7 item 6 (section 5.6).

## 6. The frozen list and the interface

**Frozen candidates** (the planner's amendment A2: R7 is the 7-parameter fit, R8 the 8-parameter fit, each with the terms that this document freezes):

* **R7 = R1**: scale, rotation (3) and the horizontal shift (2); the vertical shift is fixed by contact with the item plane; trimmed Huber objective on the observed points, free-space term, support constraint; 12 starts; no silhouette term, no prior, no guard.
* **R8 = R2**: R7 plus a vertical stretch kappa within the bounds of the module (`KAPPA_BOUNDS`); it nests R7 through R7's solution as an extra start (the given start and that one only).
* **E0 and E0i**: the existing code, called (identity-tested): E0 is the midterm's extent step (`info['v_ext_ml']` is its S_ext number), E0i is E0 followed by the legacy ICP (a thin item makes the legacy ICP raise: `failed = True` and the placement is E0's).
* **Do-no-harm**: fall back when the fit failed, or `res_med_mm` > `DNH_MAX_RES_MM`, or `frac_out` > `DNH_MAX_OUT`, or `s_sil` < `DNH_MIN_S_SIL`; the fallback is **none** (the flag is reported, no volume changes).
* **Read-outs that stay in the library and are not candidates**: R3, R3f, R2s, R1s (and the restricted-start variants of R1).

**Constants** (checked against the module by a test): `DNH_MAX_RES_MM`, `DNH_MAX_OUT`, `DNH_MIN_S_SIL` as in the table of section 2.3; every other constant of that table is unchanged by the freeze.

**Amendments to sections 1 and 2 made by this freeze** (dated 2026-12-06, CST; sections 0 to 3 change only by dated amendments): the interface line of `do_no_harm` in section 1 now passes `s_sil`; the constants row of section 2.3 for `DNH_MAX_RES_MM` and `DNH_MAX_OUT` gains `DNH_MIN_S_SIL` and the frozen values (it said provisional, final values in section 5); the two bullets of section 2.4 on S_sil and on do-no-harm now say that S_sil enters the rule and name the three thresholds (they said that this was decided in section 5). Nothing else of sections 0 to 3 was changed. Delivered with the freeze, in addition to the list of section 0: `pipeline/tools/s3dfit_freeze_verify.py` (the independent recomputation) and `pipeline/tools/s3dfit_numcheck.py` (the number check) with their outputs in `results/s3dfit/checks/`, the test file `pipeline/tests/test_s3dfit_freeze_verify.py`, and three defects added to `pipeline/tools/s3dfit_mutants_fit.py` (section 4.6).

**Interface** (units: metres and mL; one world frame for the scan, the camera poses and the start; the frozen calls are the calls that produced the rows `R1`, `R2`, `E0i` and, with the true shape, `E0` of the sweep, `eval/s3dfit_synth.py`):

```python
from eval import s3dfit_fit as FIT
sh    = FIT.Shape(verts, faces)        # once per mesh (about 1 s: cache it); a watertight mesh in ANY units and frame (the SDF is built in a canonical frame)
start = FIT.Placement(A, t)            # x_world = A @ x_mesh + t, A 3 x 3 (s R for a similarity), t in m: the midterm's SAM placement (Frame.sam_to_world)
sil   = FIT.make_silhouette(masks, Ks, Ts)   # masks: bool (H, W) per frame (any resolution, reduced to about 240 px); Ks: 3 x 3 intrinsics of that mask grid (pixel centres at integer coordinates);
                                              # Ts: 4 x 4 camera-to-world poses (OpenCV: x right, y down, z forward) in the SAME world frame, metres: the run's refined poses
scan  = FIT.Scan(P, n, d, C, C_affine, sigma=sigma, sil=sil)
                                       # P (N, 3) item points, world, m; (n, d): the item plane, height = x @ n + d >= 0 (n unit, d in m: the plane raised by the support offset);
                                       # C (I, J, K) bool carve survivors on a REGULAR grid with isotropic voxels, C_affine 4 x 4 voxel-centre-to-world (voxels outside the grid are unknown and never
                                       # penalised: cells that were not candidates of the carve must lie outside the grid or be True); sigma = the run's depth-noise estimate in m;
                                       # sil is needed even though R7 and R8 do not use the silhouette term: S_sil, a condition of the do-no-harm rule, is computed from it
e0  = FIT.fit_e0(sh, start, scan)      # e0.info['v_ext_ml'] = the midterm's S_ext number; e0.placement = the start with its scale multiplied by s_ext
e0i = FIT.fit_e0i(sh, start, scan)     # E0, then the legacy ICP on the whole P; e0i.failed = True and e0i.placement = E0's when the ICP raises
r7  = FIT.fit_r(sh, start, scan, mode='r1', sigma=sigma)                                                                     # R7 = R1
r8  = FIT.fit_r(sh, start, scan, mode='r2', sigma=sigma, extra_starts=[r7.placement], scale_starts=(1.0,), turn_starts_deg=(0,))   # R8 = R2
# the four volumes of a placement (mL): v_base_ml = v_carve + hidden_ml of the run; f_grid = (F, F_affine) = the hull x height-map occupancy (s3deasy_fusion.hull_x_heightmap; F is not stored anywhere)
v    = FIT.volumes(sh, r.placement, scan, v_base_ml, f_grid=(F, F_affine))   # v['v_close_ml'], v['v_tight_ml'], v['v_mesh_ml'], v['v_sil_ml'] (+ read-outs)
s_sil = FIT.silhouette_iou(sh, r.placement, scan.sil)                         # also r.s_sil (every fit returns it)
flag  = FIT.do_no_harm(r.res_med_mm, r.frac_out, s_sil=r.s_sil) or r.failed   # True = the flag; thresholds DNH_MAX_RES_MM, DNH_MAX_OUT, DNH_MIN_S_SIL; the fallback is none
```

A caller that passes no `s_sil` gets the two-condition rule of `dnh_rule_best` (the signature keeps `max_res_mm` and `max_out` in their old positions; `s_sil` and `min_s_sil` are appended): the frozen rule needs `s_sil=r.s_sil`. The volumes of a placement are the same function for every fit; which composition the DEV stage reports is its own decision.

## 7. What the synthetic evidence shows and does not show

Sources: `tables_A/paired_pose_mesh.csv`, `tables_A/paired_tilt_mesh.csv`, `tables_A/paired_e0start_mesh.csv`, `tables_A/dnh_rule_sil.csv`, `tables_A/dnh_rule_best.csv`, `tables_A/dnh_fallback.csv`, `tables_A/a_E0o_gap_band.csv`, `tables_A/b_abs_mesh.csv`, `tables_A/c_abs_mesh.csv`, `tables_A/c_s_sil.csv`, `tables_A/dnh_fire_input.csv`.

**Shows**, on 70 scenes (7 families x 10 seeds, in 10 size classes each), with paired comparisons inside a scene:

* The extent step's loss of 13 to 20 % is not made by noise, band or gap at the true placement (at most 4.38 % at 1 mm); it follows the start and a raised item plane (section 4.1).
* With the true shape R1 and R2 recover V_mesh to within 0.75 % at 1 mm of depth noise in every cell and are limited by the noise at 3 mm (2.01 to 8.19 %); the multi-start, the band and the camera gap matter little (section 4.2).
* The silhouette term, together with the prior and the guard, does not improve V_mesh at small pose error; the term alone does at 3 px (section 5.1).
* A wrong shape of the right volume is not repaired by either fit (25.18 to 27.97 % V_mesh error) and is separated by S_sil (0.63 to 0.73 against 0.96 for the true shape): S_sil is the best single score of the do-no-harm rule for R1 and R2 (section 5.5).
* The do-no-harm rule as frozen detects the wrong shape (it fires on the large majority of those fits) and the noise level of the scan (it fires on about half of the true-shape fits at 3 mm and on none at 1 mm; over the whole `test` half on {f(fire_in.loc['true', 'R1'], 1)} % of the true-shape fits of R1 and {f(fire_in.loc['true', 'R2'], 1)} % of R2, `tables_A/dnh_fire_input.csv`, section 5.4); the fallback `e0i` does not help on the flagged fits (section 5.6).

**Does not show:**

* Anything about real foods. The list of section 3.2 holds: exact analytic shapes, independent Gaussian depth noise, no flying pixels or systematic depth bias, no plane error, no mask error, exact intrinsics, an emulated carve, an extent-step start that is E0 applied to a perturbed pose and not SAM 3D's own error, seven smooth compact families, a camera-ring gap as the only coverage loss. The outline-pixel option of R3 cannot be tested here. The support-offset explanation of the extent step's loss (section 4.1) is a sensitivity of the sweep, not an observation: the bench has no plane error.
* Block A is 70 scenes, 10 per family, and the freeze is made on it alone: medians and firing rates have the precision of 70 (and, for the do-no-harm halves, 35) scenes. Block B (section 8) shows how much.
* The margins of the decisions differ. Wide: R3 against R1 (+5.189 [3.341, 7.554] at t5, +20.081 [14.998, 23.586] at t15), the guard (-0.884 [-1.489, -0.529] against a limit of 1), the fallback (E0i better on at most 39.6 % of the flagged rows against 50 %). Narrow: the term in R8 (R2s minus R2 +0.163 [-0.110, 0.583] at 1 px, an interval that includes 0, against a limit of 0), the term in R7 at 3 px (R3f minus R1 +0.441 [0.008, 0.978], an interval that barely excludes 0), and S_sil in the rule (an increase of 0.1027 against 0.05, with T_S at the edge of its grid). These are the decisions that block B and the cluster-only recomputation of section 8 may change (section 3.6 item 9); the freeze is not changed by them.
* The two environments do not give the same fits cell by cell (section 4.0): a decision whose margin is below the differences reported there may depend on the environment.
* The bias of the fitted height is not in this document: the height read-out (section 4.4) is added later as a read-out, with its command in the status file STATUS_freeze (outside the repository). Not decided here either: the fallbacks `plane` and `drop`, which composition of the four volumes to report, and the choice between R7 and R8 (the rule of 0.8 inside the leave-one-category-out folds, planner's amendment A2).

### Planner's note of 2026-12-06 18:00 CST: the start of R7 and R8 on the DEV foods is E0's placement

Written by the planner at 18:00 CST by the clock read before writing, before any fit of this track on a DEV food. Inserted verbatim after section 7 and committed alone.

The interface text of section 6 writes the calls of R7 and R8 with `start` = the caller's start, and its example names the raw SAM placement. On the DEV foods the caller's start is E0's placement (SAM 3D's own pose with the midterm's extent scale), as `docs/S3D_FIT.md` declares in 0.5 ("started from E0's placement and from re-scaled and turned copies of it") and in the reading 0.13 (a), both committed before any number, and as section 3.1 of this document says of the start kind `e0` ("what DEV will do"). E0i starts from the raw SAM placement, as its own definition says. Nothing of the library changes: `fit_r` takes whatever start it is given. On the synthetic scenes the two starts differ little (section 4.2: median absolute error of V_mesh, R1 from E0's placement against R1 from the perturbed start, and the same for R2). What the synthetic scenes do not cover: a start whose tilt is more than 30 degrees from the truth; on DEV the midterm's placement is further off than that for part of the views (`docs/S3D_FIT.md` table 1.4a).

**Correction (planner, 2026-12-06 21:13 CST).** One sentence of section 7 (the item on what the do-no-harm rule detects) carries two unformatted placeholders, `{f(fire_in.loc['true', 'R1'], 1)}` and `{f(fire_in.loc['true', 'R2'], 1)}`, where two numbers were meant. The numbers are in `results/s3dfit/synth/tables_A/dnh_fire_input.csv`, row `true`: 24.5 % for R1 and 23.5 % for R2. The frozen text is left as it is; the sentence is to be read with these two numbers. No decision of section 5 depends on them. Found by the worker of section 8 on 2026-12-06; the number check does not see placeholders that contain no decimals.

## 8. Confirmation on block B

Written on 2026-12-06 (20:44 CST) by the stage-1f worker, after the freeze commit `05f9b184` (2026-12-06 17:56:24 CST) existed, from the 70 parts of block B and the tables named below. Section 3.6 item 6 and section 3.8 items 5 and 6 ask for it; the rules are the ones declared in sections 3.6 and 3.7, applied unchanged to the tables of each data set, and nothing was chosen by eye. **The freeze (sections 4 to 7) is not changed by anything in this section, and no change of it is proposed.** The numbers of this section are checked against the committed files they name by `tools/s3dfit_numcheck.py` (`--from '^## 8'`, result `checks/numcheck_blockB.json`); the quantities on which the decisions rest were recomputed from the rows by the independent code of the freeze (`tools/s3dfit_freeze_verify.py`, extended by the options `--block` and `--tables-only`; results in `checks/confirm_verify/`). Units: percent of the true volume unless stated; a cell of a table of the tables folders is the median over the scenes of its data set in that cell, true shape, start t5, pose error 0, unless the text says otherwise.

### 8.0 What ran

Sources: `synth_cluster/confirm/confirm_counts.csv`, `synth_cluster/parts_provenance_cluster.tsv`, `cluster_jobs.tsv`, `checks/confirm_verify/B/freeze_verify.json`, `checks/confirm_verify/AB/freeze_verify.json`, `checks/confirm_verify/A_cl/freeze_verify.json`, `checks/confirm_verify/AB_cl/freeze_verify.json`.

Block B is the 70 scenes of odd volume rank, 10 per family (section 3.6 item 3). Its tasks ran as the array job 35966298 on the cluster (one core each, submitted 16:47 CST, `cluster_jobs.tsv`) and all 70 completed. The 70 parts were fetched after the freeze commit by `scripts/bouchet/s3f_syn_fetch_b.py --freeze-commit 05f9b184` at about 20:00 CST (exit 0, 70 of 70, the size and sha256 of every part equal to those that its task wrote in its DONE marker; `synth/parts_cluster_B/FETCHED_AFTER_FREEZE_COMMIT.txt`), and had not been opened before. `synth_cluster/confirm/confirm_counts.csv`: 38010 rows (543 per scene), no lost scene (0 rows with fit == "task") and 33 failed fits, all of them E0i (per family: disc 30, torus 3, none for the other five). `synth_cluster/parts_provenance_cluster.tsv` lists the 140 parts of the cluster's two arrays (70 of block A from the array job 35966226, 70 of block B), each with its size, line count and sha256. The 12 block-B parts that the first wave had written on this machine were not used and not opened: block B is the cluster's alone (section 3.8 item 6).

Five data sets are compared (section 3.6 item 6 and section 3.8 item 5). The tables of each are the 72 tables of the committed module `eval.s3dfit_synth_tables`, built with `--block A`, `--block B` or `--block AB`; `cal` and `test` are the halves of section 3.6 item 5 (for block B the seeds of volume rank 1, 5, 9, 13, 17 and 3, 7, 11, 15, 19; for A and B together rank 0, 1 mod 4 and 2, 3 mod 4):

* `freeze` ("A as frozen" in the tables of this section): block A as frozen, 70 scenes (60 from the cluster, 10 from this machine; `synth/tables_A`).
* `B` ("B alone"): block B alone, 70 scenes, all from the cluster (`synth_cluster/tables_B`).
* `AB` ("A as frozen and B"): block A as frozen together with block B, 140 scenes (`synth_cluster/tables_AB_frozenA`).
* `A_cl` ("A, cluster parts only"): block A from the cluster's parts alone, 70 scenes (`synth_cluster/tables_A_cluster`); it differs from `freeze` only in the 10 sphere scenes that the freeze took from this machine (section 4.0).
* `AB_cl` ("A and B, cluster parts only"): blocks A and B from the cluster's parts alone, 140 scenes (`synth_cluster/tables_AB`).

The tables of the four new data sets were recomputed from their rows by code that shares nothing with the tables module (`checks/confirm_verify/B/freeze_verify.json`, `checks/confirm_verify/AB/freeze_verify.json`, `checks/confirm_verify/A_cl/freeze_verify.json`, `checks/confirm_verify/AB_cl/freeze_verify.json`; the tool of section 4 with `--block` and `--tables-only`): B 235 comparisons with the tables, A_cl 235, AB 234, AB_cl 234, none failed, the largest difference of any comparison 1.4e-14. The same tool on the freeze's own rows gives the 238 comparisons of section 4 again.

Two choices differ from the hand-off's commands (the status file STATUS_freeze, outside the repository), both for the number check: the tables of the cluster's block A are in `synth_cluster/tables_A_cluster`, not in a second folder named `tables_A` (the source names `tables_A/...` of sections 4 to 7 would become ambiguous), and the data set `AB` (A as frozen with B) was added, because the hand-off's cluster-only A and B answer a different question (the other environment) from the one of section 3.6 item 6 (the freeze's A and the new B together).

### 8.1 The eight decisions of section 5.7 on the four other data sets

Sources: `synth_cluster/confirm/confirm_table8.csv`, `synth/tables_A/paired_pose_mesh.csv`, `synth_cluster/tables_*/paired_pose_mesh.csv`, `synth/tables_A/paired_tilt_mesh.csv`, `synth_cluster/tables_*/paired_tilt_mesh.csv`, `synth/tables_A/paired_e0start_mesh.csv`, `synth_cluster/tables_*/paired_e0start_mesh.csv`, `synth/tables_A/dnh_rule_best.csv`, `synth_cluster/tables_*/dnh_rule_best.csv`, `synth/tables_A/dnh_rule_sil.csv`, `synth_cluster/tables_*/dnh_rule_sil.csv`, `synth/tables_A/dnh_fallback.csv`, `synth_cluster/tables_*/dnh_fallback.csv`.

The rule of each decision, applied to the tables of one data set (the text of section 3.7 as code, `tools/s3dfit_confirm.py`; q1 and q2 are the deciding quantities of the table below, copied from the tables of that data set with their 95 % interval where the table has one, in percentage points for the decisions 1 to 5):

* Decision 1, the term of R7: the term is removed iff the median paired difference R3f minus R1 is positive at 1 px or at 3 px (q1, q2; `paired_pose_mesh`).
* Decision 2, the term of R8: the same for R2s minus R2 (`paired_pose_mesh`).
* Decision 3, R7 and R8 both frozen: the rule uses no number (section 3.7 item 2); q1 is R2 minus R1 at pose 0, reported.
* Decision 4, R3: it leaves the frozen list iff R3 minus R1 is positive at the start t5 or at t15 (q1, q2; `paired_tilt_mesh`).
* Decision 5, the guard: it stays iff R3f minus R1 at the start e0 is at most 1 percentage point (q1; `paired_e0start_mesh`).
* Decision 6, the thresholds: the pair of `dnh_rule_best` chosen on the `cal` half of the data set (q1 = `DNH_MAX_RES_MM` in mm, q2 = `DNH_MAX_OUT`).
* Decision 7, S_sil: it enters iff the condition S_sil < T_S raises TPR minus FPR on the `test` half by at least 0.05, T_S the best of the declared grid on the `cal` half (q1 = that gain, q2 = T_S; `dnh_rule_sil`).
* Decision 8, the fallback: E0i is named iff on the flagged `test` rows that it also has its median absolute V_mesh error is smaller than the fit's and it is closer on at least half of them; otherwise none (q1 = the largest share of rows, in percent, on which E0i is closer over the four fits, q2 = the number of fits for which its median error is smaller; `dnh_fallback`).

A data set is `same` when the rule gives the same output as for the tables of the freeze (`reference`); for decision 3 it is `same` by construction. `synth_cluster/confirm/confirm_table8.csv`, one row per decision and data set:

| decision | data | q1 | q2 | the rule gives | same as the freeze |
|---|---|---|---|---|---|
| 1 | A as frozen | +0.746 [0.323, 1.288] | +0.441 [0.008, 0.978] | R7 = R1 (term removed) | reference |
| 1 | B alone | +0.606 [0.239, 0.999] | +0.224 [0.008, 0.412] | R7 = R1 (term removed) | same |
| 1 | A as frozen and B | +0.669 [0.370, 0.984] | +0.320 [0.131, 0.466] | R7 = R1 (term removed) | same |
| 1 | A, cluster parts only | +0.746 [0.329, 1.288] | +0.435 [0.008, 0.978] | R7 = R1 (term removed) | same |
| 1 | A and B, cluster parts only | +0.669 [0.376, 0.984] | +0.320 [0.131, 0.466] | R7 = R1 (term removed) | same |
| 2 | A as frozen | +0.163 [-0.110, 0.583] | -0.384 [-0.572, -0.266] | R8 = R2 (term removed) | reference |
| 2 | B alone | +0.491 [0.256, 0.772] | -0.163 [-0.541, 0.244] | R8 = R2 (term removed) | same |
| 2 | A as frozen and B | +0.350 [0.133, 0.579] | -0.324 [-0.501, -0.142] | R8 = R2 (term removed) | same |
| 2 | A, cluster parts only | +0.162 [-0.106, 0.583] | -0.384 [-0.592, -0.270] | R8 = R2 (term removed) | same |
| 2 | A and B, cluster parts only | +0.350 [0.133, 0.579] | -0.324 [-0.507, -0.141] | R8 = R2 (term removed) | same |
| 3 | A as frozen | +0.085 [0.038, 0.276] |  | R7 and R8 both frozen | reference |
| 3 | B alone | +0.017 [-0.009, 0.066] |  | R7 and R8 both frozen | same |
| 3 | A as frozen and B | +0.044 [0.014, 0.117] |  | R7 and R8 both frozen | same |
| 3 | A, cluster parts only | +0.085 [0.038, 0.276] |  | R7 and R8 both frozen | same |
| 3 | A and B, cluster parts only | +0.044 [0.014, 0.117] |  | R7 and R8 both frozen | same |
| 4 | A as frozen | +5.189 [3.341, 7.554] | +20.081 [14.998, 23.586] | R3 leaves | reference |
| 4 | B alone | +6.717 [4.276, 9.487] | +19.852 [16.000, 25.309] | R3 leaves | same |
| 4 | A as frozen and B | +5.954 [4.345, 7.746] | +19.852 [17.405, 22.996] | R3 leaves | same |
| 4 | A, cluster parts only | +5.189 [3.341, 7.554] | +20.081 [14.998, 23.586] | R3 leaves | same |
| 4 | A and B, cluster parts only | +5.954 [4.345, 7.746] | +19.852 [17.405, 22.996] | R3 leaves | same |
| 5 | A as frozen | -0.884 [-1.489, -0.529] |  | guard stays | reference |
| 5 | B alone | -0.867 [-1.159, -0.519] |  | guard stays | same |
| 5 | A as frozen and B | -0.884 [-1.088, -0.551] |  | guard stays | same |
| 5 | A, cluster parts only | -0.884 [-1.489, -0.529] |  | guard stays | same |
| 5 | A and B, cluster parts only | -0.884 [-1.089, -0.551] |  | guard stays | same |
| 6 | A as frozen | 3.0 | 0.15 | 3.0 mm and 0.15 | reference |
| 6 | B alone | 3.0 | 0.15 | 3.0 mm and 0.15 | same |
| 6 | A as frozen and B | 3.0 | 0.15 | 3.0 mm and 0.15 | same |
| 6 | A, cluster parts only | 3.0 | 0.15 | 3.0 mm and 0.15 | same |
| 6 | A and B, cluster parts only | 3.0 | 0.15 | 3.0 mm and 0.15 | same |
| 7 | A as frozen | +0.1027 | 0.95 | S_sil enters, T_S 0.95 | reference |
| 7 | B alone | +0.1153 | 0.95 | S_sil enters, T_S 0.95 | same |
| 7 | A as frozen and B | +0.1092 | 0.95 | S_sil enters, T_S 0.95 | same |
| 7 | A, cluster parts only | +0.1037 | 0.95 | S_sil enters, T_S 0.95 | same |
| 7 | A and B, cluster parts only | +0.1098 | 0.95 | S_sil enters, T_S 0.95 | same |
| 8 | A as frozen | 39.6 | 0 | fallback none | reference |
| 8 | B alone | 42.3 | 0 | fallback none | same |
| 8 | A as frozen and B | 40.6 | 0 | fallback none | same |
| 8 | A, cluster parts only | 38.8 | 0 | fallback none | same |
| 8 | A and B, cluster parts only | 40.2 | 0 | fallback none | same |

Result. The rules applied to B alone, to A as frozen with B, to A from the cluster's parts and to A and B from the cluster's parts give the same output as for the freeze in all 32 comparisons: 0 rows of `synth_cluster/confirm/confirm_table8.csv` are `DIFFERENT` and 32 are `same`. No decision of section 5.7 differs on any of the four data sets, so the case of section 3.6 items 6 and 9, a decision that differs on A and B together and is named next to the DEV result, does not arise.

The three decisions that section 7 called narrow (`synth_cluster/confirm/confirm_table8.csv`). Decision 2, the term of R8: the median of R2s minus R2 at 1 px is positive on every data set (freeze +0.163 [-0.110, 0.583], B alone +0.491 [0.256, 0.772], A as frozen and B +0.350 [0.133, 0.579]); the interval excludes 0 on B alone, on A as frozen and B and on A and B from the cluster's parts, and includes it on the freeze and on the cluster's block A. Decision 1, the term of R7 at 3 px: +0.441 [0.008, 0.978] for the freeze, +0.224 [0.008, 0.412] on B alone and +0.320 [0.131, 0.466] on A as frozen and B, positive with the lower end of the interval at 0.008 on both the freeze and B alone. Decision 7: the gain of TPR minus FPR on the `test` half is +0.1027 for the freeze, +0.1153 on B alone and +0.1092 on A as frozen and B, against the required 0.05, with T_S = 0.95, the upper end of its grid, on all five data sets (a stricter threshold was again not examined).

Numbers that differ without changing a decision (`synth_cluster/confirm/confirm_table8.csv`): on B alone the median of R2s minus R2 at 3 px is -0.163 [-0.541, 0.244], its interval includes 0, against -0.384 [-0.572, -0.266] for the freeze (decision 2 is made by the median at 1 px); R2 minus R1 at pose 0 is +0.017 [-0.009, 0.066] on B alone, its interval includes 0, against +0.085 [0.038, 0.276] for the freeze (decision 3 has no rule on it); the largest share of flagged rows on which E0i is closer is 42.3 % on B alone against 39.6 % for the freeze (decision 8 needs 50 %).

### 8.2 The frozen do-no-harm rule on block B

Sources: `synth_cluster/confirm/confirm_dnh_frozen.csv`, `synth/tables_A/dnh_rule_best.csv`, `synth/tables_A/dnh_rule_sil.csv`.

Section 3.6 item 6 asks for the do-no-harm firing rates on B with the thresholds frozen from A. The frozen rule (`DNH_MAX_RES_MM` 3.0, `DNH_MAX_OUT` 0.15, `DNH_MIN_S_SIL` 0.95, sections 5.4 and 5.5) and its two-condition part were applied to the rows of every data set, nothing chosen again: TPR and FPR pooled over R1, R2, R3f and R2s as in section 3.7 item 5 (positives: fits with an absolute V_mesh error of at least 10 %, negatives: below 5 %; failed fits and rows with pose error are not in it). `synth_cluster/confirm/confirm_dnh_frozen.csv`, the pooled rows (`bad fits` and `good fits` are the numbers of positives and negatives):

| data | scope | bad fits | good fits | TPR, two conditions | FPR, two conditions | TPR, frozen rule | FPR, frozen rule |
|---|---|---|---|---|---|---|---|
| freeze | all rows | 1381 | 8403 | 0.7589 | 0.1334 | 0.9631 | 0.2476 |
| freeze | cal half | 698 | 4172 | 0.7708 | 0.1488 | 0.9642 | 0.2649 |
| freeze | test half | 683 | 4231 | 0.7467 | 0.1182 | 0.9619 | 0.2307 |
| B | all rows | 1265 | 8592 | 0.7320 | 0.1308 | 0.9462 | 0.2373 |
| B | cal half | 701 | 4177 | 0.7389 | 0.1381 | 0.9529 | 0.2523 |
| B | test half | 564 | 4415 | 0.7234 | 0.1239 | 0.9379 | 0.2231 |
| AB | all rows | 2646 | 16995 | 0.7460 | 0.1321 | 0.9550 | 0.2424 |
| AB | cal half | 1399 | 8349 | 0.7548 | 0.1435 | 0.9585 | 0.2586 |
| AB | test half | 1247 | 8646 | 0.7362 | 0.1211 | 0.9511 | 0.2268 |
| A_cl | all rows | 1382 | 8405 | 0.7554 | 0.1333 | 0.9631 | 0.2477 |
| A_cl | cal half | 699 | 4173 | 0.7654 | 0.1488 | 0.9642 | 0.2648 |
| A_cl | test half | 683 | 4232 | 0.7452 | 0.1179 | 0.9619 | 0.2309 |
| AB_cl | all rows | 2647 | 16997 | 0.7442 | 0.1320 | 0.9550 | 0.2425 |
| AB_cl | cal half | 1400 | 8350 | 0.7521 | 0.1435 | 0.9586 | 0.2586 |
| AB_cl | test half | 1247 | 8647 | 0.7354 | 0.1210 | 0.9511 | 0.2269 |

On the `test` half of the freeze the frozen rule has TPR 0.9619 and FPR 0.2307 and its two conditions alone 0.7467 and 0.1182 (sections 5.4 and 5.5; `synth_cluster/confirm/confirm_dnh_frozen.csv`). On the `test` half of B alone they are 0.9379 and 0.2231, and 0.7234 and 0.1239; on all rows of B 0.9462 and 0.2373, and 0.7320 and 0.1308. `synth_cluster/confirm/confirm_dnh_frozen.csv`, the firing shares of the two frozen fits R1 (R7) and R2 (R8) over all rows of the freeze's A and of B (percent of the fits of the scope: the true shape at each noise level, and the clearly wrong shape):

| data | fit | scope | fits | fires, two conditions (%) | fires, frozen rule (%) |
|---|---|---|---|---|---|
| freeze | R1 | true shape, 1 mm | 1540 | 0.0 | 1.0 |
| freeze | R1 | true shape, 3 mm | 1120 | 62.1 | 79.1 |
| freeze | R1 | wrong shape | 140 | 87.1 | 100.0 |
| freeze | R2 | true shape, 1 mm | 1540 | 0.0 | 4.7 |
| freeze | R2 | true shape, 3 mm | 1120 | 61.9 | 76.4 |
| freeze | R2 | wrong shape | 140 | 82.9 | 100.0 |
| B | R1 | true shape, 1 mm | 1540 | 0.7 | 1.2 |
| B | R1 | true shape, 3 mm | 1120 | 58.3 | 73.0 |
| B | R1 | wrong shape | 140 | 87.1 | 100.0 |
| B | R2 | true shape, 1 mm | 1540 | 0.2 | 3.2 |
| B | R2 | true shape, 3 mm | 1120 | 57.8 | 71.5 |
| B | R2 | wrong shape | 140 | 82.9 | 100.0 |

With the true shape and sigma_0 = 1 mm the two conditions fire on 0.0 % of the fits of R1 and of R2 in the freeze's A and on 0.7 and 0.2 % in B; the frozen rule, with S_sil, fires on 1.0 and 4.7 % in A and on 1.2 and 3.2 % in B; at 3 mm it fires on 79.1 and 76.4 % in A and on 73.0 and 71.5 % in B, and on every fit of the clearly wrong shape in both (`synth_cluster/confirm/confirm_dnh_frozen.csv`; section 5.4 gives the same rule by cell for the `test` half only, so its shares differ from these by population).

### 8.3 The fallback on the five data sets (decision 8)

Sources: `synth_cluster/confirm/confirm_fallback.csv`.

`synth_cluster/confirm/confirm_fallback.csv` holds the `dnh_fallback` table of each data set (the two conditions of `dnh_rule_best` of that data set; median absolute V_mesh error in percent on the flagged `test` rows that E0i also has; E0i is named iff its median error is smaller than the fit's and it is closer on at least half of the rows):

| data | fit | flagged rows with E0i | fit | E0i | E0i better (%) |
|---|---|---|---|---|---|
| freeze | R1 | 225 | 7.36 | 14.77 | 39.6 |
| freeze | R2 | 213 | 8.81 | 15.24 | 38.0 |
| freeze | R3f | 210 | 8.09 | 17.26 | 33.8 |
| freeze | R2s | 204 | 7.44 | 15.51 | 28.4 |
| B | R1 | 211 | 7.32 | 16.53 | 41.7 |
| B | R2 | 201 | 8.78 | 16.72 | 42.3 |
| B | R3f | 198 | 6.65 | 19.34 | 29.3 |
| B | R2s | 197 | 7.00 | 17.58 | 30.5 |
| AB | R1 | 436 | 7.34 | 15.68 | 40.6 |
| AB | R2 | 414 | 8.80 | 15.93 | 40.1 |
| AB | R3f | 408 | 7.63 | 17.68 | 31.6 |
| AB | R2s | 401 | 7.28 | 16.53 | 29.4 |
| A_cl | R1 | 224 | 7.42 | 14.77 | 38.8 |
| A_cl | R2 | 212 | 8.85 | 15.29 | 38.2 |
| A_cl | R3f | 210 | 8.09 | 17.26 | 33.8 |
| A_cl | R2s | 204 | 7.44 | 15.51 | 28.4 |
| AB_cl | R1 | 435 | 7.39 | 15.63 | 40.2 |
| AB_cl | R2 | 413 | 8.81 | 15.94 | 40.2 |
| AB_cl | R3f | 408 | 7.63 | 17.68 | 31.6 |
| AB_cl | R2s | 401 | 7.28 | 16.53 | 29.4 |

E0i's median error is larger than the fit's for all four fits on every data set (14.77 to 19.34 against 6.65 to 8.85) and E0i is closer on 28.4 to 42.3 % of the flagged rows, fewer than half: the fallback is `none` on all five (`synth_cluster/confirm/confirm_fallback.csv`).

### 8.4 The statistics of section 4 on block B

Sources: `synth_cluster/tables_B/b_abs_mesh.csv`, `synth_cluster/tables_B/c_abs_mesh.csv`.

The 72 tables of section 3.1 are in `synth_cluster/tables_B/`, `synth_cluster/tables_AB_frozenA/`, `synth_cluster/tables_A_cluster/` and `synth_cluster/tables_AB/` (each with a markdown view next to its folder); only what the answers (a) to (c) of section 4 rest on is repeated here for block B alone. `synth_cluster/tables_B/b_abs_mesh.csv`: the median absolute V_mesh error in the six cells of gap 80 (layout of section 4.2; camera A, gap 80, cell = sigma_0 in mm / band in px):

| cell | orc | E0i | R1 | R2 | R3 | R3f |
|---|---|---|---|---|---|---|
| A80/1.0/0 | 0.02 | 18.92 | 0.27 | 0.50 |  | 1.18 |
| A80/1.0/2 | 0.02 | 19.81 | 0.43 | 0.48 | 7.31 | 1.20 |
| A80/1.0/4 | 0.02 |  | 0.56 | 0.67 |  |  |
| A80/3.0/0 | 0.02 |  | 3.30 | 7.11 |  |  |
| A80/3.0/2 | 0.02 |  | 3.21 | 6.25 |  |  |
| A80/3.0/4 | 0.02 | 7.36 | 4.03 | 4.59 | 3.68 | 1.84 |

`synth_cluster/tables_B/c_abs_mesh.csv`: the median absolute V_mesh error by input in the two cells of the other inputs (layout of section 4.3):

| input | orc | R1 | R2 | R3f |
|---|---|---|---|---|
| ax0.85 | 15.01 | 5.12 | 6.54 | 4.29 |
| ax1.15 | 14.99 | 4.31 | 3.77 | 3.20 |
| h0.85 | 15.00 | 10.76 | 1.70 | 8.29 |
| h1.15 | 14.99 | 3.17 | 2.07 | 5.12 |
| true | 0.02 | 1.14 | 1.93 | 1.46 |
| wrong | 0.01 | 28.44 | 27.11 | 20.51 |

Reading, without a rule. The extent step with the true shape (`synth_cluster/tables_B/a_E0o_gap_band.csv`, `synth_cluster/tables_B/a_E0_gap_band.csv`): at the true placement and sigma_0 = 1 mm the signed error of its volume is between -4.63 and -0.37 % in all 12 cells, at 3 mm between 9.18 and 14.73 %; from the perturbed start t5 it is between -23.61 and -19.01 % at 1 mm and between -6.15 and -1.81 % at 3 mm. With the true shape (`synth_cluster/tables_B/b_abs_mesh.csv`) R1 and R2 recover V_mesh within 0.72 and 0.91 % at most in the 12 cells with sigma_0 = 1 mm (the oracle placement: 0.02 % at most) and R1 within 2.69 to 4.85 %, R2 within 3.66 to 7.30 % in the 12 cells with 3 mm; R2 has the larger error of the two in 11 of those 12 cells. With a clearly wrong shape the error of R1 rises from the `true` row to the `wrong` row from 4.43 to 17.85 for V_close, 1.14 to 28.44 for V_mesh, 1.52 to 26.89 for V_sil and 4.82 to 38.42 for V_tight, that of R2 from 4.87 to 16.30, 1.93 to 27.11, 1.60 to 23.67 and 5.62 to 33.52 (`synth_cluster/tables_B/c_abs_close.csv`, `synth_cluster/tables_B/c_abs_mesh.csv`, `synth_cluster/tables_B/c_abs_sil.csv`, `synth_cluster/tables_B/c_abs_tight.csv`): V_close degrades least and V_tight most for both fits, as in section 4.3. S_sil separates the wrong shape (`synth_cluster/tables_B/c_s_sil.csv`): R1 0.63, R2 0.73, R3f 0.68 against 0.96, 0.96, 0.97 with the true shape.

### 8.5 What this section shows and does not show

Sources: `synth_cluster/confirm/confirm_table8.csv`.

* Shows: the rules of sections 3.6 and 3.7 give the same output on B alone, on A as frozen with B, on A from the cluster's parts and on A and B from the cluster's parts as on the freeze, for all eight decisions of section 5.7 (32 of 32 comparisons); the independent recomputation reproduces every table that the rules read. The freeze stands as it is.
* Does not show: anything about real foods (the list of section 3.2 holds for block B as for block A); that the margins that section 7 called narrow are wide: the lower end of the interval of R7's term at 3 px is again 0.008 on B alone, T_S is again at the edge of its grid, and the interval of R8's term at 3 px includes 0 on B alone; the statistics of `AB` and `AB_cl` are not independent of block A, which is half of their scenes; the environment is the cluster's for every part of B and for `A_cl` and `AB_cl`, and `A_cl` differs from `freeze` only through the 10 sphere scenes (the decisions are the same on both).

Reproduce (run from the root of the worktree; the plain `rows_*.csv` files are not committed, the gz rows of the two blocks are):

```
python3 scripts/bouchet/s3f_syn_fetch_b.py --freeze-commit 05f9b184
mkdir -p results/s3dfit/synth_cluster/parts; for f in results/s3dfit/synth/parts_cluster/*.csv results/s3dfit/synth/parts_cluster_B/*.csv; do ln -sf "$PWD/$f" results/s3dfit/synth_cluster/parts/; done
python3 -m eval.s3dfit_synth assemble --block B --out results/s3dfit/synth_cluster         # likewise --block A and --block AB (rows_A.csv, rows.csv)
for b in A B; do gzip -n -9 -c results/s3dfit/synth_cluster/rows_$b.csv > results/s3dfit/synth_cluster/rows_$b.csv.gz; done                       # the committed gz rows of the cluster's two blocks
python3 -c "import pandas as pd; d = {'input': str, 'start_kind': str, 'fit': str, 'family': str, 'cam': str}; pd.concat([pd.read_csv('results/s3dfit/synth/rows_A.csv.gz', dtype=d), pd.read_csv('results/s3dfit/synth_cluster/rows_B.csv', dtype=d)], ignore_index=True).to_csv('results/s3dfit/synth_cluster/rows_AB_frozenA.csv', index=False)"     # A as frozen and B
python3 -m eval.s3dfit_synth_tables --rows results/s3dfit/synth_cluster/rows_B.csv --block B --out results/s3dfit/synth_cluster/tables_B     # likewise rows.csv --block AB (tables_AB), rows_A.csv --block A (tables_A_cluster), rows_AB_frozenA.csv --block AB (tables_AB_frozenA)
python3 -m tools.s3dfit_confirm
python3 -m tools.s3dfit_freeze_verify --rows results/s3dfit/synth_cluster/rows_B.csv.gz --tables results/s3dfit/synth_cluster/tables_B --block B --tables-only --out results/s3dfit/checks/confirm_verify/B
PYTHONPATH=pipeline:. python3 -m tools.s3dfit_numcheck --from '^## 8' --to '^## 9' --claims results/s3dfit/checks/numcheck_claims_B.json --out results/s3dfit/checks/numcheck_blockB.json --allow 0.05
```
