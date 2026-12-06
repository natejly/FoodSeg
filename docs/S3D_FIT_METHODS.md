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
do_no_harm(res_med_mm, frac_out)                          # True = fall back (the caller decides to what)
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
| `DNH_MAX_RES_MM`, `DNH_MAX_OUT` | 4.0, 0.15 (provisional) | S_hid's 4 mm (`frozen_C.json`); final values in section 5, from the sweep |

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
* **S_sil** = the mean over the frames (up to 24, evenly spaced; each with a valid mask) of the intersection-over-union of the placed shape's outline and the item mask on the reduced mask grid (the outline = pixel-centre rays that enter M, sphere tracing on the SDF). Returned by every fit (`s_sil`) and by the bench for the oracle rows. Whether it should enter the do-no-harm rule is decided in section 5 from the sweep.
* **Do-no-harm**: fall back when the fit's median seen-surface residual exceeds `DNH_MAX_RES_MM`, or more than `DNH_MAX_OUT` of the shape's volume lies in voxels seen empty, or the fit failed. The thresholds are proposed in section 5 from the sweep (in sample on half of the seeds, firing rates on the other half), with the firing rate by cell.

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

## 4 to 7. Appended after the sweep

(4 results with the answers (a) to (e); 5 do-no-harm thresholds and S_sil; 6 the frozen candidate list; 7 what the synthetic evidence shows and does not show.)
