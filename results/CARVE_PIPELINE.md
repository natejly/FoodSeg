# The CARVE pipeline: how per-item food volume is computed by space carving

Reference derived from the code, not from the results summaries. Every step and constant cites `file:line`. Measured numbers are copied from the results docs and cited by doc; none are recomputed here (the one exception, a formula check in section 4, is labelled).

**Which state is described.** The committed behaviour at `HEAD` (`5923e655`, which contains `fecafac1` seeded RANSAC and `6e4cc417` carve stack as default). All `file:line` citations are `HEAD` lines. In the working tree, `pipeline/foodscan/run_meal.py` is shifted by roughly +50 lines before `_run` and more inside it, `volume.py` differs only in `carve_item_volume` (a few lines, an opt-in `floor` argument) and `mask_evidence.py` differs in `item_support`; `hull_excess.py`, `fuse.py`, `labels.py`, `loader.py`, `pose_refine.py` and `density_table.py` are unchanged. Anything that exists only in those uncommitted edits is in section 7 and nowhere else; there, lines marked "WT" are working-tree lines.

Paths: `run_meal.py` = `pipeline/foodscan/run_meal.py`, `volume.py` = `pipeline/foodscan/volume.py`, and so on for the other `foodscan/` modules.

Terms used throughout:

- **support plane**: the table plane `n . x + d = 0`, unit normal `n` pointing up, `height(x) = n . x + d` (`volume.py:38-59`). Fitted on the fused cloud (step 0).
- **σ̂ (sigma-hat)**: the scan's own per-ray depth noise in metres, measured on the table pixels (step 2).
- **margin**: the distance (m) a voxel must lie in front of a camera's observed surface before that camera counts it as free space. `margin = max(1 mm, 1.0 x σ̂)` by default.
- **vote**: one camera's judgement that a voxel is free space (seen past). A voxel is removed once it has `min_votes` votes.
- **interface**: the boundary between surviving voxels and voxels that some camera carved away, i.e. where the carve cut the hull (step 7).
- **hull**: the set of voxels that survive carving (a visual hull with undercuts removed where a low view sees under them).

---

## 1. Summary and flow

Carving here is an alternative to closing the fused mesh down to the table. For each food item the pipeline starts from a block of 2 mm voxels, the columns under the item's footprint up to its visible top surface (that block is the plane-closed solid), and removes every voxel that enough depth frames see past: a voxel whose depth in some camera is smaller than the depth that camera measured at that pixel by more than the margin is free space. What survives is a solid; its volume is `survivors x (2 mm)^3`. Two analytic corrections are then subtracted because a depth carve is biased at every visible surface (a margin shell is kept, noise erodes some away: the "shell model") and because it keeps volume no camera can see (the "hidden-volume" term). The result is the item's `volume_ml`, and `mass_volume_ml` is what the mass rule multiplies by a density.

Inputs per item: the fused point cloud and its per-point labels (which points are this item and which are other food), all good depth frames with poses (`K_depth`, `T_cw`, masked depth), and the support plane. Output: mL. Carving sits inside `run_meal._run` (`run_meal.py:56-400`) between labelling (stage 4) and mass (stage 6); the plane-closed envelope is always computed too and reported next to it.

```
scan dir: RGB, LiDAR depth + confidence, ARKit poses, masks/
  |
  | Scan(poses auto)  loader.py;  [opt-in: pose_correct / pose_refine]    run_meal.py:83-99
  v
fuse: TSDF 1.5 mm, every 2nd good frame, conf>=2, <=0.8 m -> cloud, mesh   run_meal.py:100, fuse.py:72-124
  |
  v
support plane: seeded RANSAC + lowest-band refit -> Plane(n, d)            run_meal.py:102, volume.py:98-199
  |
  +--> depth_views: ALL good frames, conf>=2, <=0.8 m                       run_meal.py:173, volume.py:439
  |       |
  |       v
  |    carve_plan: sigma_hat (table residuals) -> margin; auto gate         run_meal.py:176, volume.py:543
  |       |  gate fails  ------------------------------> plane closing (mesh prism) -> volume_ml
  |       v  gate passes
  |    labels (lift) -> items -> regate() on food centroid -> owner KD-tree  run_meal.py:286-291
  |
  v
per item:  points above support -> carve_item_volume                       run_meal.py:294-321
   2 mm grid under footprint, capped at visible top        volume.py:587-605
   per voxel, per view: seen past by > margin?  votes       volume.py:445-484
   removed at min_votes = max(2, ceil(0.05 n_views))        volume.py:606-608
   owner filter (nearest food point must be this item)      volume.py:609-613
   raw carved mL + interface (area, face normals)           volume.py:614-664
        |
        v
   shell model:  mL - t_bar x interface area                volume.py:667-723
        |
        v
   hidden volume (frac):  mL - mL x y/(1+y)                 hull_excess.py:171-192
        |
        v
   volume_carved_ml = volume_ml ; mass_volume_ml = x1.28 for kind "single"   volume.py:726-735, 851-854
        |
        v
   density_table.estimate_mass                              run_meal.py:354-362
```

---

## 2. Step by step, in execution order

### Step 0. What carving receives (not part of carving, but it defines the inputs)

- **Poses.** `Scan(scan_dir, poses=None, depth="depth")` (`run_meal.py:83`); `poses=None` means "auto": ARKit poses, or depth-odometry poses when the scan is an ARKit runaway (`loader.py`, `Scan` docstring). Depth is the 256x192 LiDAR map. Pose correction and pose refinement are opt-in at HEAD (`run_meal.py:85-99`, defaults `False` at `run_meal.py:68`, `pose_correct` default `False` at line 66).
- **Fusion.** `fuse(scan, voxel=0.0015, stride=2)` (`run_meal.py:100`, `fuse.py:72-96`): TSDF `VoxelBlockGrid`, 1.5 mm voxels, every 2nd good frame, depth confidence >= `CONF_HIGH` = 2 (`loader.py:23`), depth <= 0.8 m. `canonical_order` (`fuse.py:99-124`) sorts cloud and mesh lexicographically so everything downstream is order-independent. The carve does NOT use the mesh; it uses the cloud only for footprint, top surface, labels and ownership, and the raw depth frames for the actual carving. The mesh is used only by the plane-closing fallback.
- **Support plane.** `fit_support_plane_info(pts, up_hint=ARKIT_UP)` (`run_meal.py:102`, `volume.py:98-199`). Seeded numpy RANSAC (`ransac_plane`, `volume.py:68-95`: 2000 hypotheses, seed 0, inlier threshold 2 mm, scored on a <= 20000-point subsample, Open3D's stop rule, one least-squares refit). Then: coarse plane must be within 15 degrees of gravity (`volume.py:122`); keep only points less than `band = 0.02` m above it (`volume.py:150`) so food and rims cannot pull the plane up; RANSAC again on that band (normal within `n.n0 >= 0.9`, `volume.py:163`), two least-squares refits (`volume.py:170-177`); if the fitted normal is more than `max_tilt_deg = 2.0` from gravity, use the gravity-aligned plane through the median height of the band inliers and set `gravity_fallback` (`volume.py:179-189`). `ARKIT_UP = (0, 1, 0)` (`run_meal.py:41`); `--up z` for synthetic scans.
- **Above-table points.** `above = points_above_plane(pts, plane, min_height=0.003)` (`run_meal.py:149`; `volume.py:214-217`, `max_height` 0.25 m). Used only for the first, provisional gate centre.
- **Items and ownership.** `lift_for_meal` votes per-frame instance masks onto the fused cloud (`labels.py:688-698`, label `0` background, `253` clutter, `254` container, `labels.py` docstring lines 17-18); `run_meal.py:279` zeroes 253/254 so only food ids remain; `merge_contiguous` merges touching same-name fragments (`run_meal.py:280-284`, `labels.py:783-811`). `split_by_label` (`labels.py:764-765`) gives each item its points; each is then cut to points above the support by 1 mm (`run_meal.py:294-299`) and dropped if fewer than `min_item_points = 50` remain (`run_meal.py:60, 306-309`). Without masks the item is the cluster(s) nearest the orbit look-at point (`run_meal.py:330-341`) and there is no ownership filter.

### Step 1. Depth-view selection (a)

`depth_views(scan, stride=carve_view_stride, min_conf=2, max_depth=0.8)` (`run_meal.py:173`; `volume.py:439-442`) returns one tuple `(K_depth, T_cw, masked_depth)` per view.

| Choice | Value | Where | Origin |
|---|---|---|---|
| Frames | `scan.good_frames(stride)`: frames with `tracking_state == "normal"`, every `stride`-th | `loader.py:202-204` | The only quality filter is tracking state. |
| Stride | 1 (all views) by default; 2 under `--carve-legacy` | `run_meal.py:76` | Stride 2 was a convention (cost, same frames as fusion), not a visibility filter (`CARVE_FIXES.md` summary, A). All-views became the default in `6e4cc417` (`REAL_AND_DEFAULTS.md` Part 1). |
| Confidence gate | `min_conf = 2`: pixels with confidence < 2 are zeroed (no return); no gate if the scan has no `conf/` maps | `volume.py:439`, `loader.py:79-90` | Same gate as fusion. ARKit maps are almost all 2 on the real scans (`REAL_AND_DEFAULTS.md` Part 2, AUC of low confidence as bleed detector 0.50). |
| Max depth | 0.8 m: farther pixels zeroed; non-finite pixels zeroed | `loader.py:86-90` | Same as fusion. |
| Depth intrinsics | `K_depth` has pixel centres on integer indices (principal point shifted by -0.5) | `loader.py:173-181` | Carving looks pixels up with `pix_off = 0.5` to match (`volume.py:471`). |

A zero in the masked depth means "no return" and never carves (step 5). If `halo_fix` is on, `Frame.depth()` returns the edited depth, which is what these views see (`loader.py:54-56`).

### Step 2. Depth-noise estimate σ̂ and the carve margin (b)

`carve_plan` (`volume.py:543-555`) calls `depth_noise_sigma(views, plane)` and `carve_margin(...)`.

**σ̂ (`volume.py:495-514`).** For every view, on a pixel grid with `stride = 3`, predict the depth at which each pixel's ray meets the support plane and compare with the observed depth:

```
ray   = R_cw . ((u - cx)/fx, (v - cy)/fy, 1)        # direction with unit z
slope = ray . n                                     # d(height)/d(z) along the ray
h0    = height(camera centre)
zp    = -h0 / slope                                 # predicted depth where the ray meets the plane
use pixel if depth > 0 and slope < -1e-3 and |depth - zp| < band (0.02 m)
sigma_hat = 1.4826 x median(|depth - zp|)  over all used pixels of all views      # about ZERO, not about the median
```

If there are 2000 or fewer used pixels, σ̂ is `None` (`volume.py:514`). Centring on zero (not on the median) is deliberate: a per-view depth offset or pose jitter also makes carving cut the object, so it should inflate σ̂ the same way random noise does (docstring `volume.py:497-501`). Constants `stride = 3`, `band = 0.02`: origin not documented.

**Margin (`volume.py:517-524`).**

```
margin = fixed_mm/1000                          if --carve-margin-mm given
       = max(floor, k x sigma_hat)              otherwise;  floor = CARVE_MARGIN_FLOOR = 1 mm, k = CARVE_MARGIN_K = 1.0, sigma None -> floor
margin = min(margin, cap_mm/1000)               only if --carve-margin-cap-mm given (default off)
```

`CARVE_MARGIN_K = 1.0`, `CARVE_MARGIN_FLOOR = 0.001` (`volume.py:489-490`), together with `CARVE_VOTE_FRAC` and `CARVE_MIN_VOTES` below, are documented as "calibrated on the dev categories of the MF3D sim at sigma 1-4 mm + iPad artefacts" (`volume.py:487-488`). The sweep (`results/metafood3d/e2e/runs/geom_adaptive/adaptive.md`) chose config `ad_c1_f1_k2_v0.05` (k = 1, floor 1 mm, min-votes floor 2, vote fraction 0.05) on the dev categories by "worst over noise conditions of the dev median APE + 0.01 x mean". The error-budget README (section 7 warning) lists k = 1.0 among the constants fitted on MF3D dev categories.

The result is stored in `reg_info["carve"]` as `sigma_mm` and `margin_mm` (`volume.py:554-555`) and `carve_margin_m` is used for every item (`run_meal.py:175-178`). Before `carve_plan` runs, `carve_margin_m` is a placeholder 2 mm (`run_meal.py:173`) that is overwritten.

### Step 3. The `auto` gate: carving or plane closing (c)

Carving is only planned when `volume != "plane"` and the support is the fitted plane, not a container template (`run_meal.py:173`; a container run, or `--container` with a successful fit, sets `support` and keeps plane closing, `run_meal.py:134-141, 167-168`). `--volume carve` forces carving (`why = "forced"`, `volume.py:552`); `--volume auto` (default, `run_meal.py:458`) applies `auto_carve` (`volume.py:527-540`). Conditions, checked in this order, all must hold:

| # | Condition | Value | Origin |
|---|---|---|---|
| 1 | Number of views | `len(views) >= min_views = 8` | origin not documented |
| 2 | Largest azimuth gap of the camera positions about the gate centre (angles in the plane basis `(u, v)`, sorted, wrapped) | `gap <= max_gap_deg = 210` degrees | origin not documented. (`adaptive.md` has an "arc210" capture condition; the docs do not say the limit derives from it.) |
| 3 | σ̂ sane | `0.0003 <= sigma_hat <= 0.012` m (not `None`) | The 12 mm limit is listed among constants "fitted on MF3D dev categories" (error-budget `README.md` section 7). Lower bound: origin not documented. |

With `--carve-margin-cap-mm` the upper σ̂ limit is dropped (`sigma_range = (0.0003, inf)`, `volume.py:553`, `run_meal.py:191`).

**The gate centre.** The first evaluation inside `carve_plan` uses the mean of every point above the table (`above.mean(0)`, `run_meal.py:176`), which on real scans includes plate, clutter and room (it was 10 cm off the food on scan 20261017_212836, azimuth gap 198 degrees about it vs 11 degrees about the food: `CARVE_FIXES.md`). So after labels exist `regate()` (`run_meal.py:183-193`) re-evaluates `auto_carve` with the mean of the food points as centre: with masks, the concatenation of every item's above-support points (>= `min_item_points`), `run_meal.py:287-290`; without masks, the clusters nearest the look-at point, `run_meal.py:336`. This is `--carve-gate-centre food` (default; `all` keeps the old centre, `run_meal.py:169-170, 187`). `regate` uses all views (`carve_all`) and the same σ̂, and only runs for `--volume auto`. It updates `reg_info["carve"]` with `used`, `why`, `gate_centre = "food"` (`run_meal.py:192`). When the gate says no, `carve_views = None`, `carved()` returns `None` and the item is reported by plane closing (step 11).

### Step 4. The per-item voxel grid (d)

`carve_item_volume(item_pts, plane, views, owner, item_id, margin=carve_margin_m, interface=...)` (`volume.py:565-618`; called from `carved()`, `run_meal.py:197-202`). `vox = 0.002` m is the default and `run_meal` does not override it.

1. **Footprint.** `_plan_occupancy(item_pts, plane, vox)` (`volume.py:740-752`): project the item points onto the plane basis, rasterise on a 2 mm grid, pad 2 cells, `binary_closing` with a 3x3 structure, `binary_fill_holes`. Cell `(i, j)` has its centre at `uv0 + ((i, j) + 0.5) * cell`. Only these columns are candidates, so table next to the item is never a candidate.
2. **Column heights.** `hs = (arange(ceil(hmax / vox)) + 0.5) * vox` (`volume.py:591`): voxel centres 1 mm, 3 mm, 5 mm ... above the plane, up to the item's highest point (`hmax = max height of the item points`, `volume.py:589-590`). The first voxel centre sits 1 mm above the plane; the grid is aligned to the plane, so the contact face is the grid bottom.
3. **World position of each voxel centre** (`volume.py:593-595`): `X = a u + b v + (h - d) n`, with `(a, b)` the plan coordinates and `h` the column height.
4. **Cap at the visible surface** (`cap_to_surface = True`, `volume.py:596-603`): `top[i,j]` = per-cell maximum height of the item's points (`np.fmax.at`), NaN holes inside the footprint filled from neighbours (`_fill_nan_inside_footprint`: a NaN cell with >= 3 valid 4-neighbours takes their mean, up to 20 iterations, `volume.py:333-355`), any remaining NaN set to the median `top`. Candidate voxels are those with `hs <= top`. The candidate set is therefore the plane-closed solid (per-cell maximum height) and carving can only remove volume from it. Without the cap the survivors would keep a shell of up to margin x cos(view angle) over the whole surface, "a few tens of percent on a small item" (docstring `volume.py:573-576`).
5. **Support.** The plane is the global support plane, or, with `--support-local`, a per-item plane raised by the ring-estimated lift (`run_meal.py:300-305`): `Plane(n, d - dz)`, item points re-filtered to those above it by 1 mm. The global plane is still what σ̂ and the gate use.

Voxel pitch origin: 2 mm is documented only through a negative result: a 1 mm grid was 1.1 pp worse on synth ("resolution is not a limit", error-budget `README.md` sections 2 and 7).

### Step 5. The carve test per voxel per view (e)

`carve_survivors(X, views, margin, min_votes, outside)` (`volume.py:445-484`), per view `(K, T, depth)`, for the voxels still kept:

```
c   = (X - T[:3,3]) @ T[:3,:3]                    # world -> camera (OpenCV: +z forward)
z   = c[:,2]                                      # depth along the optical axis
u,v = floor(fx*cx/z + cx0 + 0.5), floor(fy*cy/z + cy0 + 0.5)       # pixel (centres on integers)
ins = (z > 1e-6) and 0 <= u < W and 0 <= v < H
d   = depth[v, u]  if ins else -1
d   = d if d > 0 else -1                          # 0, negative, NaN: no return (inf allowed)
vote = (z < d - margin)                           # voxel is in FRONT of the observed surface by more than margin
votes[vote] += 1
removed once votes >= min_votes
```

What follows from that rule (all from `volume.py:468-483`):

- **Free space seen** means the camera measured a surface farther than the voxel by more than the margin, i.e. the ray through the voxel was unobstructed up to a point behind it. A voxel behind a surface (`z > d`) or within `margin` of it (`d - margin <= z`) gets no vote; occluded volume is never carved.
- **Invalid depth** (zero from the confidence or range mask, NaN, negative) gives `d = -1`, so `z < d - margin` is false: no vote. `carve_no_return = True` would make no-return pixels carve (`volume.py:477`) but is off and `run_meal` never sets it ("only safe on clean depth", docstring), because real LiDAR has dropouts.
- **Out-of-frame voxels** (`ins` false, including behind the camera) get `d = -1`: no vote. A voxel is only ever carved by views that see it.
- **Other items and occlusion.** The depth rule does not look at which item a pixel belongs to. A neighbouring item or the plate in front of the voxel (`z > d`) simply prevents a vote from that view. Other items can therefore stop carving but never cause it. Ownership is applied after voting (step 6).
- **Opt-in silhouette vote** (`--mask-carve`, `outside` argument, `volume.py:480-481`): a view whose mask-based map marks the voxel's pixel as outside the dilated food union also votes, provided the pixel has a return and `z <= d + margin` (not behind that surface by more than the margin); at most one vote per view. Pixels of another food item are inside the union, so a neighbour never carves this item. See step 12.
- The loop breaks early when no voxel is left (`volume.py:466-467`).

### Step 6. The vote rule and ownership (f)

```
min_votes = max(CARVE_MIN_VOTES, ceil(CARVE_VOTE_FRAC x n_views))      # volume.py:606-607
CARVE_MIN_VOTES = 2, CARVE_VOTE_FRAC = 0.05                            # volume.py:491-492
```

Examples: 26 views give 2; 13 views (legacy stride on a 26-view orbit) give 2; the two real scans have 292 views (`results/error_budget/halo_diag/*carve.json`), which gives 15 by this formula. A voxel survives if it collected fewer than `min_votes` votes (`keep &= votes < min_votes`, `volume.py:483`). A single flying pixel or one noisy view cannot carve; for `min_votes = 2` two views must independently see past the voxel. Origin: same MF3D-dev sweep as the margin (step 2). `min_votes` is returned in `info["min_votes"]` and reused by the shell model and the hidden-volume features.

**Ownership** (`volume.py:609-613`, `make_owner` `volume.py:558-562`): after voting, each surviving voxel looks up the nearest food-labelled point (`label > 0`, after 253/254 were zeroed) of the whole fused cloud in a KD-tree; if that point's label is not this item's id, the voxel is dropped. This stops a touching neighbour hidden inside the footprint being added to this item. `keep0` (before this filter) is kept so voxels removed by ownership are not mistaken for carve cuts in the interface (step 7). Without labels there is no owner and no filter.

### Step 7. Raw carved volume and the interface (g)

```
carved_ml = survivors x vox^3 x 1e6            # volume.py:618   (raw; reported as carve_raw_ml)
```

When `interface=True` (always on the default stack, `run_meal.py:200`: `carve_shell_model or bool(carve_hidden_model)`), `carve_interface` (`volume.py:621-664`) measures where the carve cut the hull:

- `S` = final survivors on the dense grid, `Cv` = candidates that a camera carved (`~keep0` among candidates). A **face** is a survivor voxel side whose neighbour (along `+-u`, `+-v`, `+-n`) is in `Cv`. Faces against non-candidate cells (footprint edge, the cap at the top, the contact plane) are not counted, so the interface is only the camera-cut surface.
- Face normal = minus the gradient of the survivor grid after a Gaussian filter of sigma 1 voxel (`volume.py:638, 652-653`), normalised.
- A staircase face with normal `n` stands for `1 / (|nx|+|ny|+|nz|)` of a unit face area (`volume.py:659`), so `area_m2 = sum(w) x vox^2` (`volume.py:664`) approximates the true surface area of the cut hull instead of the staircase area.
- A deterministic sample of at most `max_faces = 600` faces (stride `k = ceil(n / 600)`) is returned with positions, normals and weights for the per-face camera cosines; `area_m2` is computed from all faces before sampling.
- `info["grid"]` hands the survivor grid to the hidden-volume features (`volume.py:617`).

The interface is only computed if some voxel survives (`volume.py:615`). Without it, the shell model is the identity and the hidden term is skipped (`ok = 0`).

### Step 8. The derived shell model (h)

Why: at every visible surface the carve keeps a shell of voxels within the margin in front of the true surface (fattening) and, because the depth is noisy, occasionally removes voxels that are really inside (erosion). The net offset `t` of the carved surface from the truth is computed from the margin, σ̂, the vote rule and the poses, with no fitted constant. Code: `hull_shell_offset` (`volume.py:667-696`) and `carve_shell_model_ml` (`volume.py:699-723`); used at `run_meal.py:203-206`.

**Per face and camera.**

```
cos c_fi = n_f . (cam_i - pos_f) / |cam_i - pos_f|          # volume.py:710-712 ; seen if c_fi > 1e-3
```

A voxel at signed normal distance `x` from the true surface (`x > 0` outside) lies `x / c` in front of (behind, for `x < 0`) the surface along the ray of a camera with cosine `c`. That camera votes to remove it when the voxel is more than `margin` in front of the noisy reading, with reading noise `n ~ N(0, s^2)`:

```
p_i(x) = Phi( (x / c_i - margin) / s_i )                    # volume.py:690, Phi = scipy.special.ndtr
```

**Pixel-sampling spread** (`pixel_spread = True`, `volume.py:714-717`). The depth image is read at the voxel's pixel centre, so on a surface seen at angle theta the depth is off by up to half a pixel times `tan(theta)` (uniform: variance `(rho tan theta)^2 / 12`, `rho = dist / f` the pixel size at the face):

```
cc  = clip(c_fi, 0.15, 1.0)
s_fi^2 = sigma_hat^2 + (dist_fi / f_i)^2 x (1 - cc^2) / cc^2 / 12
```

This term was added after the unit-test sphere carved 1.5-6 % low with no shell, before any MF3D / NV-3D / analytic run of the model (`CARVE_FIXES.md`, "What C is"). The margin is compared against the optical-axis depth `z` in the carve but treated as a distance along the ray here; the difference is second-order for LiDAR fields of view and is not modelled.

**Survival under the vote rule.** Cameras are treated as independent. With `K = min_votes`, `P_keep(x) = P(number of removing cameras < K)`, a Poisson-binomial computed exactly by dynamic programming over cameras with states `0..K-1` (`volume.py:687-692`: `dp[:,1:] = dp[:,1:] (1-p) + dp[:,:-1] p`, `dp[:,0] *= (1-p)`; mass that reaches `K` drops out, so `sum(dp) = P_keep`). The grid in `x` is `n_x = 160` points on `[-X, X]`, `X = margin + 6 x max(s)` over seen face-cameras (`volume.py:685-686`).

**Net offset.**

```
y(x) = P_keep(x) - [x < 0]                                   # volume.py:693
t    = integral over x of y(x) dx   (trapezoid)              # volume.py:694
```

`t > 0` means the hull sticks out beyond the true surface (the margin shell outside, in the noise-free limit about `margin x` the `K`-th smallest cosine, minus the noise erosion inside); `t < 0` means erosion dominates. Faces seen by fewer than `K` cameras get `t = NaN` (`volume.py:695`): they are not carved at all and are hidden volume, not shell.

**Applying it** (`volume.py:722-723`):

```
t_bar     = weighted mean of t over finite faces, weights w (the 1/L1 face weights)
corrected = max( carved_ml - scale x t_bar x area_m2 x 1e6 ,  CARVE_SHELL_MIN_FRAC x carved_ml )
```

`scale = --carve-shell-model-scale` (default 1, "never tuned"), `CARVE_SHELL_MIN_FRAC = 0.5` (`volume.py:813`, origin not documented). It is the identity if `carved_ml <= 0`, there is no interface, σ̂ is `None`, or `scale == 0` (`volume.py:707-708`), or if no face is seen by `K` cameras (`volume.py:719-721`). The cameras used are `carve_views` (positions from `T[:3,3]`); σ̂ is the table σ̂ from step 2 for every face.

Documented validity limits (`CARVE_FIXES.md`, "Where it is NOT right"): white per-view-independent noise assumed; only the margin shell and erosion are modelled, the visual hull's own over-count is untouched; over-corrects at large σ̂ with many views; uncarved faces are not modelled.

### Step 9. Hidden-volume estimate (i)

Code: `hull_excess.py` (module docstring `hull_excess.py:1-22`), hook at `run_meal.py:207-214`, default `frac` (`run_meal.py:78`). It subtracts an estimate of the visual-hull excess that no camera can observe (undercuts, hollow undersides, concavities).

**Features** (`hull_features`, `hull_excess.py:90-164`), computed on the survivor grid and camera positions only (no ground truth):

- `S` = dense survivor grid (`hull_grid`, `hull_excess.py:38-45`); `n` survivors; if `n < 30` the item gets `ok = 0` and no correction (`hull_excess.py:99-100`).
- Distance in voxels to the nearest non-survivor with the table counted as solid (`hull_excess.py:102-105`).
- **Exposure** (`exposure`, `hull_excess.py:48-72`): a boundary-band voxel (distance <= `BAND = 3` voxels, `hull_excess.py:32`) is exposed to a camera if the straight line to it crosses no other survivor (ray marched through the grid). A voxel is unobservable if exposed to fewer than `min_votes` cameras; deeper voxels count as unobservable by definition.
- Unobservable fractions of the hull (`fU_tot`, `fU_b1..3`, `fU_low`), the convex-chord gap `G` (`G_ml`, `fG`), unseen boundary-area share `au_frac`, camera elevation percentiles, `height_cm`, `footprint_cm2`, `aspect`, `contact_ratio`, `fullness`, `convexity`, `size_cm`, `s_over_v_cm`.
- Relevant to `frac`: `V_ml = n x vox^3 x 1e6` (the raw survivor volume, before the shell correction, `hull_excess.py:100, 115`) and `footprint_cm2 = (S.any(axis=2).sum()) x (vox x 100)^2` (`hull_excess.py:153-154`), the plan-view area of the whole hull, not only the contact patch.

**`frac`** (`excess_ml`, `hull_excess.py:171-192`; constants in `hull_excess_model.json`):

```
fp_mm = footprint_cm2 x 0.1 / V_ml                         # = footprint x 1 mm / V         hull_excess.py:182
y     = clip( phi x fp_mm , 0 , cap )                      # cap = 0.3 (stored in the "reg" block, read at line 183)
x     = carved_ml x (1 - 1/(1 + y))   =   carved_ml x y/(1+y)       # carved_ml here is the shell-corrected volume   line 191
x     = clip(x, 0, 0.5 x carved_ml)                         # line 192
final = carved_ml_after_shell - x                           # run_meal.py:212-214
```

Constants (`hull_excess_model.json`): `phi = 1.18913` mm for the "AC" set (all views), `phi = 1.55847` mm for the "C" set (any other stride); `cap = 0.3`; `_meta`: fitted on "MF3D dev 62 watertight + 35 procedural analytic shapes (set F), group-CV model selection", target `est/truth - 1` of the hull with the derived shell. The set is chosen by `all_views = (carve_view_stride == 1)` (`run_meal.py:212`, `hull_excess.py:180`). The cap's origin is not documented in the code; `phi` is an empirical constant, not derived (`hull_excess.py:20-21`). Feature `fp_mm` was chosen among `{fp_mm, fU_b2, fU_b3, fU_low, au_frac}` by leave-one-category-out CV (`HULL_EXCESS.md` section 2). A refit of `phi` reproduces the shipped value (1.1891 vs 1.18913, `VERIFY.md` section 2).

How the value depends on view stride: the legacy-stride constant is larger (1.56 vs 1.19 mm) because with half the views more of the hull is unseen; the artefact therefore ships one constant per camera set. Gain on MF3D held-out vanishes if `phi` exceeds about 1.6 mm (`VERIFY.md` 4a).

**Other modes** (`--carve-hidden-model`, `run_meal.py:171-172, 487`):

| Mode | What it does | Status |
|---|---|---|
| `frac` | the formula above | default on the carve stack |
| `none` | no hidden model | opt-out |
| `dump` | records `hull_feat` and `carve_model_ml` per item, subtracts nothing (`run_meal.py:208, 211`) | diagnostic |
| `geom` | `excess = G_ml / 3` (Archimedes, `GEOM_FRACTION`, `hull_excess.py:33, 178`), zero parameters | measured no-op: `G` is about 0 because the carve's own boundary faces are exposed by construction (`HULL_EXCESS.md` 0.2) |
| `reg` | ridge regression of excess/truth on 8 standardised features (`fp_mm, aspect, contact_ratio, convexity, fullness, fU_b3, fU_low, au_frac`), 9 parameters per camera set, `y` capped at 0.3 (`hull_excess.py:184-188`) | opt-in; harmful on synth, not better than `frac` (`HULL_EXCESS.md` 3, 3.3) |

`hull_features` is run for every mode including `frac` (`run_meal.py:209`), although `frac` needs only the footprint and `V_ml`; the ray marching costs 3-10 s per item (`HULL_EXCESS.md` section 2). A hidden model needs the shell model (`run_meal.py:171-172` raises otherwise).

### Step 10. Legacy path, `--carve-legacy` (j)

`--carve-legacy` (`run_meal.py:475`) reproduces the pre-2026-11 default: `carve_view_stride = 2`, `carve_shell_model = False`, `carve_hidden_model = None` (`run_meal.py:76-78`). Fusion is stride 2 in both configurations at HEAD (`run_meal.py:100`). The correction is `carve_shell_corrected_ml` (`volume.py:816-828`, call at `run_meal.py:216-217`):

```
if margin_mm > CARVE_SHELL_MAX_MARGIN_MM (4.5):   return carved_ml            # the hard switch
area      = (36 pi (carved_ml x 1e-6)^2)^(1/3)                              # surface area of the equal-volume sphere, m^2
corrected = max( carved_ml - shell_mm x 1e-3 x area x 1e6 ,  0.5 x carved_ml )
shell_mm  = CARVE_SHELL_MM = 0.7                                             # volume.py:811
```

The switch: when the margin (`k x σ̂`) exceeds 4.5 mm the shell correction is dropped entirely. Rationale in the code comment (`volume.py:807-810`): carving keeps a shell of about margin x visible area and noise over-carves part back; the net excess was a constant about 0.7 mm over margins 1-4 mm, and "the iPad-artifact condition (margin ~6 mm) is already unbiased". `CARVE_SHELL_MM = 0.7` is "shipped value from the MF3D dev fit" (`carve_residual_v1/README.md`); `4.5` has no further documented origin. Other details: `shell_mm` is forced to 0 when `pose_info["mode"] == "feature"` (the opt-in `--pose-correct` applied; explicit `--carve-shell-mm` overrides, `run_meal.py:216-217`); `--carve-shell-taper-mm W` replaces the hard switch by a linear fall over `4.5 +- W` mm (`volume.py:821-822`, default 0 = off). Combining the constant-shell options with the shell model raises `ValueError` (`run_meal.py:79-80`). The legacy path uses the sphere area of the carved volume, not the measured interface.

Documented consequence: the 4.5 mm switch is a step, not a slope. Across margin 4.48 to 4.52 mm the corrected volume jumps +12.7 % median (p90 +21.5 %, max +88.9 %) on 105 drifted scans while the raw carve moves +0.22 % (`results/nv3d/e2e/README.md`, "Non-determinism and carve discontinuity", item 3). The shell model removes this switch (`CARVE_FIXES.md`).

### Step 11. How the number is reported and what feeds mass (k)

`item_volume_result(vol, ipts, ref, name, kind, carved_ml=carved(...))` (`volume.py:831-855`, called at `run_meal.py:319-321`).

| Field | Meaning |
|---|---|
| `volume_envelope_ml` | plane-closed mesh prism volume of the item (always computed, always reported; `volume.py:236-257`, via `crop_mesh_by_label`, faces with >= 2 of 3 vertices labelled this item, `volume.py:283-302`) |
| `volume_carved_ml` | the FINAL carved value after shell model and hidden term (the name does not say "raw") |
| `volume_ml` | = `volume_carved_ml` when carving is used; otherwise `underside_corrected_ml(envelope)` (plane-closing path only, `UNDERSIDE_K = 0.20`, `volume.py:770-804`, `851`) |
| `mass_volume_ml` | `carved_mass_volume(carved, kind)` = carved x `ENVELOPE_RATIO["single"]` (1.28) if kind is `single`, else carved (`volume.py:726-735`); absent when carving is not used |
| `volume_solid_est_ml` | carved for `single`, else carved / `ENVELOPE_RATIO[kind]` (`volume.py:854`) |
| `carve_raw_ml`, `carve_interface_cm2`, `carve_model_ml`, `hidden_ml`, `hull_feat` | per-item diagnostics (`run_meal.py:202, 210, 213`, merged at `run_meal.py:343-345`) |
| `support["carve"]` | `{mode, used, why, sigma_mm, margin_mm, gate_centre}` (`volume.py:554-555`, `run_meal.py:192`) |

**What feeds mass** (`run_meal.py:354-362`): `estimate_mass(name, kind, it.get("mass_volume_ml", it["volume_envelope_ml"]), footprint_cm2, height_mm)`. With carving, the carved volume replaces the envelope; without it, the raw envelope is used (the underside correction is NOT fed to mass, `volume.py:849`). Rules (`density_table.py:167-198`): `single` uses the solid rule, mass = (carved x 1.28) / 1.28 x material density, i.e. carved x material density; `pile`, `pieces`, `solid`, `puree`, `liquid` use bulk density x the carved volume (bulk densities are cup weights per loose-pile volume including air, which a hull also includes, `volume.py:729-733`); `leaf` and `topping` divide by 15 and 3.5 or use the thin-layer rule (footprint x thickness when height < 4 mm), which does not depend on the carved volume. Items with `volume_envelope_ml <= 0` are flagged `detection_failed` and get no mass (`run_meal.py:393-395`), and `sam_miss` also tests the envelope, not the carved volume (`run_meal.py:403-411`).

**Plane-closing fallback** (when the gate refuses, or `--volume plane`, or a container): `item_volume` (`run_meal.py:219-226`) crops the mesh to the item (`crop_mesh_by_label`, bbox fallback `pad = 4 mm` under `min_faces = 50`), and `mesh_prism_volume` (`volume.py:236-257`) sums, over upward triangles with mean height above 1 mm, `signed projected area x mean vertex height` (downward faces subtract). `volume_ml` is then the underside-corrected value (`volume.py:778-804`: waste = 0.20 x footprint x median rim height in a band 2-6 mm inside the footprint edge, never more than half; `UNDERSIDE_K` fitted on MF3D dev categories).

### Step 12. Opt-in mask-evidence hooks into the carve (`mask_evidence.py`)

All three are off at HEAD (`run_meal.py:72`), independent of each other, plane support only (`run_meal.py:112-113`). Pixel distances are native LiDAR pixels (256x192, about 1.3-1.5 mm per pixel at 0.3 m) scaled by `depth_size / lidar_size` (`mask_evidence.py:14-16`).

| Switch | Hook | Rule | Constants |
|---|---|---|---|
| `--support-local` | `run_meal.py:292-305` | Pool the non-food depth pixels in a ring 3-7 px outside the food-mask union over all views in world coordinates (`ring_points`, `mask_evidence.py:66-79`), assign each to the nearest item's labelled point within 25 mm (`assign_ring`), fit a tilt-tolerant plane (or the median) at the item centroid; the item gets a flat plane raised by `dz`. Falls back to `dz = 0` if the ring is thin, spread is large or the lift exceeds the limit (`item_support`, `mask_evidence.py:105-129`). | `HALO_PX = 2`, `RING_PX = (3, 7]`, `MIN_RING_PTS = 300`, `MIN_RING_VIEWS = 5`, `MAX_DZ = 25 mm`, `MAX_SPREAD = max(4 mm, 2 x σ̂)`, `ASSIGN_RADIUS = 25 mm` (`mask_evidence.py:27-36`) |
| `--halo-fix` | `run_meal.py:125-128` | Depth pixels at most 2 px outside the food union that read more than 3 mm above the local support are set to the support depth along the ray (`Frame.depth_edit`), then the scene is re-fused and the carve views (built later, `run_meal.py:173`) see the edited depth. | `HALO_PX = 2`, `HALO_THR = 3 mm` ("stated, not fitted"), field radius 25 mm (`mask_evidence.py:150-184`) |
| `--mask-carve` | `run_meal.py:179-180` | `outside_maps` marks depth pixels more than `MASK_TOL_PX = 3` native px from the food union; `carve_survivors(outside=...)` gives an extra vote (step 5). A view with no mask or an empty union gives no vote. | `mask_evidence.py:29, 187-196` |

`--mask-evidence` is shorthand for all three (`run_meal.py:494`). Parameter origin: the halo and ring geometry come from the diagnosis of the two real scans (`REAL_AND_DEFAULTS.md` Part 3; "chosen by the diagnosis agent from these two scans; not validated on any third scan"). Interaction with the shell model: the shell model's derivation assumes depth votes only, and `hull_features` reads the grid after silhouette votes; the interaction is untested in isolation (`REAL_AND_DEFAULTS.md` Part 3, last paragraph).

**Pose refinement and carving** (`pose_refine.py:1-23`, hook `run_meal.py:90-99`, opt-in at HEAD). It runs before fusion and rewrites every `Frame.T_cw`, so it changes the fused cloud, the plane, σ̂ (which includes pose jitter) and the camera positions seen by the shell model and the carve. It registers all views jointly from depth (table points fix height and tilt, object surfaces fix in-plane translation and yaw) with an optional silhouette term, and keeps the corrected poses only if a held-out check improves (0 % of clean scans accepted, 96-100 % of drifted ones, `REAL_AND_DEFAULTS.md` Part 5). It does not change the carve rules; it changes what the carve is fed.

---

## 3. Carve-related CLI flags in `run_meal` (HEAD argparse, `run_meal.py:430-503`)

| Flag | Default at HEAD | What it does | Status |
|---|---|---|---|
| `--volume {plane,carve,auto}` (458) | `auto` | `plane`: plane closing only; `carve`: force carving; `auto`: carve if the gate (step 3) passes. The help text still says "plane (default)"; the code default is `auto`. | default |
| `--carve-legacy` (475) | off | stride 2, constant 0.7 mm shell with 4.5 mm switch, no hidden model | legacy |
| `--carve-all-views` (478) | no-op unless legacy | forces carve stride 1 (already the default) | default |
| `--carve-gate-centre {all,food}` (479) | `food` | centre of the azimuth gate: labelled food points, or mean of every above-table point | default / `all` legacy behaviour |
| `--carve-shell-model` (482) | on unless `--carve-legacy` (`store_true`, `default=None`, so it cannot be turned off from the CLI except through `--carve-legacy`) | derived hull-offset correction (step 8) | default |
| `--carve-shell-model-scale` (484) | 1.0 | multiplier on the model correction | diagnostic |
| `--carve-hidden-model {dump,geom,frac,reg,none}` (487) | `frac` unless legacy | hidden-volume estimate (step 9); needs the shell model | default (`frac`); `geom`/`reg` opt-in; `dump` diagnostic |
| `--carve-margin-k` (462) | `CARVE_MARGIN_K` = 1.0 | margin = max(floor, K x σ̂) | tuning |
| `--carve-margin-floor-mm` (463) | `CARVE_MARGIN_FLOOR` = 1 mm | margin floor | tuning |
| `--carve-margin-mm` (464) | none | fixed margin, overrides K x σ̂ | diagnostic |
| `--carve-margin-cap-mm` (473) | off | cap the margin and drop the gate's upper σ̂ limit | opt-in (measured harmful on drifted NV-3D: +3.91 pp [-0.17, +7.91] with taper, `nv3d/e2e/README.md`) |
| `--carve-shell-mm` (471) | none (0.7 via `CARVE_SHELL_MM`; 0 if `--pose-correct` applied) | constant shell in mm; errors with the shell model | legacy |
| `--carve-shell-taper-mm` (485) | 0 | linear taper of the 4.5 mm switch; errors with the shell model | legacy / opt-in |
| `--support-local` (489) | off | per-item raised support from the depth ring (step 12) | opt-in |
| `--support-local-fit {plane,const}` (491) | `plane` | ring estimator | opt-in |
| `--halo-fix` (492) | off | repair depth bleed before fusion | opt-in |
| `--mask-carve` (493) | off | silhouette votes in the carve | opt-in |
| `--mask-evidence` (494) | off | all three of the above | opt-in |
| `--pose-refine` (468), `--pose-refine-kw` (470) | off, `{}` | depth (+ mask) pose refinement before fusion | opt-in |
| `--pose-correct` (465) | off | SIFT bundle adjustment pose correction; when applied the legacy shell is 0 | opt-in (not recommended: `nv3d/e2e/README.md` gate validation) |
| `--amodal-fill CKPT` (495) | off | learned hidden columns for items touching a neighbour | opt-in |
| `--container` (433) | none | registers a container template; support becomes the template, carving is off (plane closing) | gates the carve |
| `--up {y,z}` (500), `--poses` (497), `--depth {depth,depth_hr}` (498), `--voxel` (499) | `y`, auto, `depth`, 0.0015 | gravity axis, pose source, depth source, FUSION voxel (not the carve voxel) | inputs |

Python-only parameters without a flag: `carve_view_stride` other than 1 (`run_meal.py:69`), `vote_frac` / `min_votes` / `vox` of `carve_item_volume` (never passed by `run_meal`).

---

## 4. Worked example

No file gives every term for one item. The closest is `results/error_budget/halo_diag/decomposition.csv` (real scan 20261017_212836, kiwi, refined poses, default stack, no flags). Its columns, copied:

| Quantity | Value (mL) | Source column |
|---|---|---|
| ground truth | 90.5 | `GT` (mass 95 g divided by a handbook density, NOT a measured volume, `REAL_AND_DEFAULTS.md` Part 2) |
| final default volume (after shell and hidden terms) | 121.37 | `refined_base` |
| shell model, net volume ADDED | +4.32 | `shell_model_adds` |
| hidden term removed | 3.95 | `hidden_removed` |
| footprint | 33.08 cm^2 | `fp_cm2` |

Arithmetic on those columns (not a measurement): raw carve = 121.37 - 4.32 + 3.95 = 121.00 mL, which matches "hull 121.0 mL" in `HULL_EXCESS.md` 4.3. So the sequence is

```
raw carve            121.00 mL   (carve_raw_ml)
shell model          +  4.32     (t_bar < 0 at this noise: erosion exceeds the margin shell)   -> 125.32
hidden term (frac)   -  3.95                                                                   -> 121.37
final                121.37 mL vs GT 90.5 mL = +34.1 %   (BEST_RESULTS.md section 5, "Refined / default" kiwi 212836: +34.1)
```

Formula check, using the code of step 9 on these inputs (illustration only, my arithmetic): `y = 1.18913 x 33.08 x 0.1 / 121.00 = 0.0325`, `x = 125.32 x y/(1+y) = 3.95 mL`, equal to `hidden_removed`. The same check reproduces `hidden_removed` to 0.01 mL for 3 of the 4 items in the CSV (kiwi and sweet potato of 213105, kiwi of 212836); the sweet potato of 212836 gives 8.02 against 7.78 mL, difference not explained.

Terms that are NOT in any file I read for this item: σ̂ and margin of the run, `min_votes`, interface area, `t_bar`, `carve_interface_cm2` (the shell term +4.32 mL is only the net). For scale: the same scan's `carve.json` records 292 views, so `min_votes = ceil(0.05 x 292) = 15`. In this example the carve itself is not the main error: the +34 % comes mainly from the support plane (an 8.95 mm plate lift is worth about 28.8 mL, plus about 16.5 mL from depth halo, `REAL_AND_DEFAULTS.md` Part 2 decomposition), which is why shell and hidden terms (+4.3 / -4.0 mL) nearly cancel and "neither explains the error".

---

## 5. Measured behaviour

All from the cited docs. "Legacy" = `--carve-legacy`; "default" in `CARVE_FIXES.md` and `HULL_EXCESS.md` means legacy (they predate the default change). A = all views, C = shell model, frac = hidden term.

**Bias on analytic shapes, legacy vs shell model** (18 analytic shapes, `CARVE_FIXES.md` evaluation table; median signed error, median APE in brackets where given):

| Noise | Legacy | C only | A+C |
|---|---|---|---|
| 2 mm | -5.34 % (APE 5.34) | -0.40 % (0.72) | +0.33 % (0.93) |
| 2 mm, shapes < 60 mL (4) | -11.36 % | -0.76 % | -1.76 % |
| 1 mm | -5.25 % | -0.10 % | -0.03 % |
| 5 mm (margin 5.0 > 4.5, no legacy shell) | +0.72 % | +0.27 % | +3.75 % |

Unit-test sphere check, R 30 mm / sigma 2 mm: raw -3.6 %, 0.7 mm shell -10.4 %, model -2.1 % (`CARVE_FIXES.md`, "What C is").

**What the leftover is** (`CARVE_FIXES.md`, "What each term does"): the net shell-plus-erosion the model removes is only about 0.04-0.08 mm, not 0.7 mm. The 0.7 mm constant removed about 7.5 % of volume on MF3D that is really the visual hull's hidden volume. On convex analytic shapes there is no hidden volume, so the same constant over-corrects by -5 %.

**Hull-excess floor** (`README.md` error budget section 2 and `CARVE_FIXES.md`): ideal all-oracle visual hull (exact plane, noise-free depth, 0.5 mm carve) of 26 views is +5.72 % MF3D and +5.98 % NV-3D over truth; 13 views give about +6.3 %; 100 ideal views on the benchmark's 30-50 degree orbit leave +5.75 % / +6.4 %; 100 views on a hemisphere give +3.0 % / +2.2 %. The floor is elevation-limited, not view-count-limited. After the shell model, the MF3D dev hull excess is +6.6 % median, IQR 2.9 to 12.5 %, p95 +44.9 % (`HULL_EXCESS.md` section 1). Typical clearance excess volume / footprint: 1.25 mm MF3D dev, 1.07 mm NV-3D, about 0.1-0.4 mm analytic shapes (`HULL_EXCESS.md` 0.1). About 80 % of the item-to-item variance of the excess is unexplained (leave-one-category-out R^2 of the 9-parameter ridge +0.19, `HULL_EXCESS.md` section 5).

**Contribution of each correction** (median APE, `BEST_RESULTS.md` section 2; same numbers in `CARVE_FIXES.md`, `HULL_EXCESS.md` section 3):

| Set | Legacy | Shell model + all views (A+C) | + hidden term (A+C+frac, the default) |
|---|---|---|---|
| NV-3D clean (99, never used for any fit) | 4.38 % | 5.71 % | 1.98 % |
| MF3D held-out (63) | 4.86 % | 4.71 % | 3.18 % (CI of change vs legacy [-2.92, +0.10] `VERIFY.md`, not significant) |
| 18 analytic shapes | 5.3 % | 0.9 % | 3.5 % |
| MF3D watertight all 125 (62 are the fit set) | 4.07 % | 6.00 % | 2.93 % |

The middle column is worse on real meshes because the shell model exposes the hidden-volume over-count that the legacy constant was cancelling (`BEST_RESULTS.md` section 2). The analytic row shows the opposite for `frac`: it over-corrects flat-bottomed shapes (S18 A+C 0.60 to 3.49 in `HULL_EXCESS.md` section 3; 7.68 % for < 60 mL). Under the legacy code, the sub-5 % came from two cancelling errors (`README.md` error budget section 1).

**Sensitivity to depth noise** (MF3D held-out 63, median APE / signed, `HULL_EXCESS.md` 3.1): simulated sigma 5 mm with spatial correlation (0.6 white + 0.8 Gaussian-filtered, 3 px) versus 2 mm white:

| Config | 2 mm white | 5 mm correlated |
|---|---|---|
| legacy | 4.86 / +0.96 | 9.36 / +9.36 (shell switch off: margin 5 mm > 4.5, and a 5 mm margin over-keeps) |
| A+C | 4.71 / +4.71 | 11.15 / +11.15 |
| A+C+frac (default) | 3.18 / +1.08 | 5.46 / +5.08 (`HULL_EXCESS.md`); 5.90 / +5.07 in `REAL_AND_DEFAULTS.md` Part 5 |

`REAL_AND_DEFAULTS.md` Part 5 reports `--mask-evidence` (ALL) cutting the 5 mm-correlated set from 5.90 to 4.07 (CI of change [-4.26, -0.02]). The simulator is optimistic: real LiDAR is about 5 mm sigma-hat with spatial autocorrelation 0.97 versus 2.0 mm and 0.05 in the simulator (`README.md` error budget section 5), and the shell model assumes white noise.

**Determinism** (what was fixed): (1) `fuse.canonical_order` (`fuse.py:99-124`): the TSDF extraction returned the same points in thread-timing order, which changed RANSAC draws and moved the plane by 0.1-4 mm on drifted scans; (2) `volume.ransac_plane` (`volume.py:68-95`) replaced Open3D `segment_plane`, which ignores its seed (2 distinct planes in 40 seeded calls, `VERIFY.md` follow-up). After both fixes, two reruns of MF3D 125/299, NV-3D clean, NV-3D drifted default and drifted AC+frac+refine gave 0 differing scans, clean sets bit-identical to the earlier runs, and `test_deterministic` passes 30/30 (`VERIFY.md` follow-up, `nv3d/e2e/README.md` update). The food-centred gate (B) changed no benchmark volume (MF3D 290/290, NV-3D clean 99/99 identical, `CARVE_FIXES.md`).

**Other headline numbers** (`BEST_RESULTS.md` section 1): NV-3D drifted default carve without pose refinement 14.0 % (legacy 13.20 %), with `--pose-refine` 4.09 %; MF3D held-out with injected drift 12.3 % without refinement, 4.42 % with it. Real scans (one meal, four items, ground truth not measured): raw ARKit poses, default 3.5 %; refined poses, default 16.5 %, refined plus `--support-local` 4.0 %, plus `--halo-fix` 3.1 % (`BEST_RESULTS.md` section 5, `REAL_AND_DEFAULTS.md` Part 4). Under-5 % medians are not under-5 % per item: only 51-79 % of scans are individually under 5 % on the headline rows (`BEST_RESULTS.md` section 8), and MF3D held-out signed-error IQR is 12.4 pp (`VERIFY.md`).

---

## 6. Known failure modes and limits

| # | Failure mode | Mechanism (from code) | Measured size | Addressed by |
|---|---|---|---|---|
| 1 | Volume no camera can carve | A voxel is removed only on `min_votes` views that see past it (`volume.py:479-483`); undercuts, hollow undersides and concavities outside every line of sight stay filled. Step 9's `frac` only subtracts an average. | Hull floor +5.7 / +6.0 % (30-50 degree orbit); synth plated scenes bottom out at 15.3 % with every oracle on, hidden volume alone 10.7 % median on non-leafy items (`BEST_RESULTS.md` section 4) | `--carve-hidden-model frac` (default); better low-elevation capture (`README.md` error budget); `--amodal-fill` (opt-in) |
| 2 | Flat-bottomed objects over-corrected by `frac` | `y = phi x footprint x 1 mm / V` assumes an underside clearance of about 1.2 mm; an exactly flat bottom has none (`hull_excess.py:20-21`) | S18 analytic 0.60 to 3.49 % (A+C to A+C+frac); -7.7 % for < 60 mL; analytic bias -3.5 % (`HULL_EXCESS.md` section 3). The MF3D gain vanishes if phi > about 1.6 mm (`VERIFY.md` 4a). Fitting `phi` on one MF3D half alone and testing on the other was worse than legacy; the analytic shapes pull the constant to 1.19 (`VERIFY.md` 4a) | none; documented as an empirical constant |
| 3 | White-noise assumption of the shell model | `P_keep` multiplies independent per-camera probabilities (`volume.py:687-692`) | Correlated 5 mm noise: A+C 11.15 % / +11.15 %; the model over-corrects at large sigma with many views (analytic 5 mm A+C +3.75 %) (`HULL_EXCESS.md` 3.1, `CARVE_FIXES.md`) | not addressed (a correlated-noise-aware model is listed as next lever, `HULL_EXCESS.md` section 5) |
| 4 | Margin inflation under pose drift | σ̂ is measured about zero on table residuals (`volume.py:514`), so pose jitter inflates σ̂ and the margin | NV-3D drifted σ̂ median 5.7 mm vs true noise 2.8 mm; with more drift the carve destroys single items regardless of margin; capping the margin made bias worse (-7.9 to -16.6 %) because the inflated σ̂ partly compensates the pose error (`nv3d/e2e/README.md` item 3 and 4) | `--pose-refine` (accepted on 96-100 % of drifted scans, NV-3D drifted 14.0 to 4.09 %); `--carve-margin-cap-mm` (harmful) |
| 5 | σ̂ above the gate limit | σ̂ > 12 mm sends the scan to plane closing (`volume.py:538`), which over-counts | 2 of 99 drifted scans hit it, envelope 30-40 mL vs carved about 7 mL (`nv3d/e2e/README.md` item 3) | `--carve-margin-cap-mm` drops the limit (harmful as above) |
| 6 | Hard switch at 4.5 mm (legacy only) | `margin_mm > 4.5` drops the shell correction (`volume.py:823-824`) | +12.7 % median jump across 4.48-4.52 mm (`nv3d/e2e/README.md` item 3) | shell model (default) is continuous; `--carve-shell-taper-mm` |
| 7 | Support not at the table plane on real scans | The prism and carve columns start at the fitted table plane; food on a plate floor or towel rests 4-11 mm higher, so a slab under the item is counted (`volume.py:587-595`) | 3.1 mL/mm (kiwi), 5.5-6.8 mL/mm (sweet potato); refined-pose default over-counts 12-34 % (`REAL_AND_DEFAULTS.md` Part 2). The ring over-estimates under a sloped plate (sweet potato 11.0 vs 7.6 mm, ends 6-8 % low) | `--support-local` (needs refined poses: on raw poses it over-corrects by 14-15 %); dish surface (section 7) |
| 8 | Depth halo | LiDAR depth reads 5-11 mm high 1 px outside an object edge; those pixels fatten the fused cloud (footprint/cap) and block carving at the silhouette (`z > d` gives no vote) | 6-17 mL per item on the two real scans (`REAL_AND_DEFAULTS.md` Part 2). Dropping depth within 3 px of the mask edge made it much worse (+41 / +24 %) because those pixels also carve the silhouette (`HULL_EXCESS.md` 4.3) | `--halo-fix` (needs `--support-local` for the local support) |
| 9 | Dependence on masks and labels | The candidate columns and the cap come from the item's labelled points; ownership uses the nearest food label (`volume.py:609-613`) | SAM 3 masks cost about +0.75 pp on MF3D (`BEST_RESULTS.md` section 0). On real scans shrinking masks by 3 px costs `--mask-evidence` about 3 pp, by 8 px both variants fail (15-16 %) (`REAL_AND_DEFAULTS.md` Part 4); dilation up to 8 px changes it by under 1 pp | `--mask-carve` is fragile to shrunken masks (MF3D dilate -3: 13.28 %, `REAL_AND_DEFAULTS.md` Part 5); no fix |
| 10 | Buried and draped items | The column is built from the item's own points and the owner filter is a nearest-label test; a sauce draped over a neighbour reaches through it | synth plated: buried items median -50 % (down to -100 %), draped sauces median +56 % (up to +311 %); leafy greens: ground truth is the solid volume of a thin sheet, 11.3x smaller than the envelope (`BEST_RESULTS.md` section 4, `README.md` error budget) | `--amodal-fill` (small effect: 25.0 to 24.6 %); leaf and topping rules in `density_table.py` |
| 11 | Small / thin items | Legacy removes a constant 0.7 mm x sphere area, a large share of a tiny item | legacy removes a median 14.8 % of NV-3D clean items < 17 mL; the shell model removes 0.6 % (`CARVE_FIXES.md`) | shell model (default) |
| 12 | Few views or one-sided orbit | gate needs >= 8 views and azimuth gap <= 210 degrees (`volume.py:530-537`) | gate centre bug on real scan 212836 (198 vs 11 degrees) | food-centred gate (default) |
| 13 | Pixel lookup approximation | the shell model treats the optical-axis margin as an along-ray distance and ignores view-to-view correlation of the same pixel region | not measured | none |
| 14 | σ̂ polluted by non-table pixels | pixels within 2 cm of the predicted plane depth all count as table (`volume.py:509-511`), so a plate 5-10 mm above the plane enters the residuals; centring on zero keeps its offset | real σ̂ 4.4-5.5 mm vs 2.0 mm in the simulator (`README.md` error budget); the share due to plate lift is not documented | none |
| 15 | Medians hide the tail | per-item error is dominated by flat, large, concave and hollow items | held-out MF3D IQR 12.4 pp; only 51-79 % of scans under 5 % (`VERIFY.md`, `BEST_RESULTS.md` section 8) | none |

---

## 7. In progress (uncommitted, unverified)

Everything below is in the working tree only (`git diff HEAD`), is not part of the verified state and is not reflected in any table above. `BEST_RESULTS.md` section 0 states the same ("None of that is reflected in the tables below until its evaluation finishes"). `--carve-legacy` switches all of it off. Line numbers are WT.

1. **Pose refinement and support-local default ON.** `_resolve_defaults` (`run_meal.py:60-64`): `pose_refine` and `support_local` default to `not carve_legacy`; `--no-pose-refine` and `--no-support-local` are added; `POSE_REFINE_DEFAULT_KW` (`run_meal.py:57`: masks, raw points, stride 2, win 5, `w_sil` 1, `w_obj` 1.0, rule `object`) is used when `--pose-refine-kw` is empty. Maskless scans fall back to depth-only refinement with a note (`pose_refine` hook). The mask-evidence warnings are silenced for the default case (`sl_explicit`, `mev_skip`, `run_meal.py:138, 181-231`). Before this change, REAL_AND_DEFAULTS recommended against default-on pose refinement and support-local (Decisions 4 and 5): "Making it default would therefore mean making pose refinement default" and the real-scan benefit "cannot be shown".
2. **Support-local consistency checks** (`mask_evidence.py` WT 37-38, 109-141): the spread limit no longer scales with σ̂ (the `sigma` argument is removed), new `MAX_VIEW_SD = 1 mm`, `LIFT_Z = 2.0`, `MIN_VIEW_PTS = 30`: the views must agree on the ring height (robust SD of per-view medians), and a lift below `LIFT_Z` standard errors of that scatter is not applied. Constants are justified in a code comment from NV-3D drifted dev and real scans; no committed evaluation.
3. **`view_policy` fusion stride and confidence** (`run_meal.py` WT 81-107, 167-170, 251): fusion stride is 2 only if the median angular step between consecutive good frames about the look-at point is under `STEP_MAX_DEG = 3` degrees (phone scans), else 1 (24-26 view orbits); the confidence gate stays 2 unless fewer than `CONF_MIN_KEEP = 0.25` of the returns survive, then the highest level that keeps that share. The same `min_conf` is passed to `depth_views` (WT 251) and to the mask-evidence views. Explicit `--fuse-stride` and `--fuse-min-conf` override; `--carve-legacy` restores stride 2 / conf 2. `reg_info["views"]` records the choice. At HEAD, fusion is always stride 2 and conf 2. The code comment cites synth v3 median APE 53 to 34 from dropping stride 2 and that "any value in 1.6..12 [degrees] gives the same decisions on every scan we have".
4. **Dish surface** (`foodscan/dish_surface.py`, untracked; hook `run_meal.py` WT 370-400; `carve_item_volume(..., floor=...)` WT `volume.py:568, 580, 593-602`): `--dish-surface {off,flat,surface}`, default `flat` (off under legacy). Fits a polynomial height field (constant, plane or quadratic, order chosen by a 20 % scale-reduction rule) to the non-food points 4-30 mm in plan distance from the food footprint and 2-60 mm above the table, with a one-sided robust loop; `flat` raises each item's plane by the surface's median height under it (superseding the ring support when valid), `surface` also builds the carve columns in surface-relative height so the contact face stays flat in grid space. Stated limits in its docstring: one dish per scene, a bowl filled to the rim shows only the rim, clutter within 3 cm of the food is taken as dish. Motivation: synth missing-dish-model cost +11.8 pp (`SYNTH_STACK.md`, referenced by `BEST_RESULTS.md` section 4). No committed evaluation.
5. **Tests** `pipeline/tests/test_carve_fixes.py`, `test_mask_evidence.py`, `test_mass_step.py` and many `pipeline/eval/*.py` and `scripts/bouchet/*.sbatch` are modified in the working tree; not reviewed here.

---

## 8. Discrepancies found (code vs docs, and docs vs docs)

Code is trusted where it contradicts a doc.

1. `--volume` help text says "plane (default)" (`run_meal.py:459`), but the argparse default is `auto` (`run_meal.py:458`) and the module docstring of `fit_support_plane_info` still describes "Open3D RANSAC" (`volume.py:103`) although it calls the seeded numpy `ransac_plane` (`volume.py:113`).
2. `BEST_RESULTS.md` section 2 and `HULL_EXCESS.md` describe `frac` as subtracting "1.19 mm times contact footprint area". The code subtracts `carved x y/(1+y)` with `y = clip(phi x fp_mm, 0, 0.3)` (`hull_excess.py:182-192`), which is close to `phi x footprint` only for small `y`, uses the shell-corrected volume, and the footprint is the plan-view area of the whole survivor hull (`S.any(2)`, `hull_excess.py:153`), not only the contact patch.
3. `CARVE_FIXES.md` and `HULL_EXCESS.md` call the legacy configuration "default" and give `--carve-all-views`, `--carve-shell-model` as opt-in; since `6e4cc417` they are default (`run_meal.py:76-78`). Read the "default" column of those docs as legacy.
4. `CARVE_FIXES.md` summary says `depth_views` is called without a stride and gives `run_meal.py:130` etc.; those line numbers are stale (`HEAD`: `run_meal.py:173`). `nv3d/e2e/README.md` cites `fuse.py:96-122` for `canonical_order`; at HEAD it is `fuse.py:99-124`.
5. The `nv3d/e2e/README.md` "Determinism" paragraphs describe seeding Open3D's RNG as the fix; superseded by the numpy RANSAC (its own 2026-11-11 update and `VERIFY.md` follow-up). Docs-vs-docs, not code.
6. `HULL_EXCESS.md` section 7 lists the hook as `run_meal.py:71,135,162,168-173,438,464`; HEAD lines are 71/78, 171-172, 197-217, 487.
7. Docs vs docs (cannot be resolved from the code): MF3D held-out at 5 mm correlated noise for the AC+frac configuration is 5.46 % in `HULL_EXCESS.md` 3.1 but 5.90 % in `REAL_AND_DEFAULTS.md` Part 5 (`D`); 18 analytic shapes at 2 mm is 3.49 % there versus 3.62 % in `REAL_AND_DEFAULTS.md` Part 5 and `BEST_RESULTS.md` section 1, while `BEST_RESULTS.md` section 2 shows 3.5 % in the same document; S18 A+C is 0.93 % in `CARVE_FIXES.md` but 0.60 % in `HULL_EXCESS.md` section 3. Likely different reruns or code states; not investigated.
8. `README.md` error budget says the 0.7 mm shell removes "38-50 %" of 1-17 mL items; `CARVE_FIXES.md` could not reproduce this (median 14.8 %, none reach the 50 % floor).

## 9. Could not be determined from the code

- Origin of `min_views = 8`, `max_gap_deg = 210`, σ̂ lower gate limit `0.0003`, `stride = 3` and `band = 0.02` in `depth_noise_sigma`, `CARVE_SHELL_MAX_MARGIN_MM = 4.5`, `CARVE_SHELL_MIN_FRAC = 0.5`, the `cap = 0.3` on `y`, `BAND = 3`, `n_x = 160`, the cosine clip 0.15, and `max_faces = 600`.
- Whether the 210 degree azimuth limit derives from the "arc210" capture condition in `adaptive.md` (the condition exists; the link is not stated).
- Per-item σ̂, margin, interface area and `t_bar` for any real item (the decomposition CSV gives only the net shell and hidden terms); the script that produced `shell_model_adds` / `hidden_removed` was not found, so their sign convention is inferred from consistency with `HULL_EXCESS.md` 4.3.
- Why sweet potato 212836 does not reproduce `hidden_removed` under the code formula (8.02 vs 7.78 mL).
- How much of real σ̂ (4.4-5.5 mm) is plate lift and pose jitter versus sensor noise.
