# Improving SAM 3D metric volume: literature and recipes

Date 2026-10-18. Legend: [V] verified on a page fetched this pass; [S] search snippet or general knowledge; [U] my inference.
Already in the repo (not repeated): docs/research_shape_completion.md (SAM 3D E.3 render-and-compare, MV-SAM3D, hull carving idea, plate-rim plane, ellipsoid); pipeline/foodscan/volume.py (RANSAC support plane, height-map, Poisson); pipeline/foodscan/underside.py (ellipsoid/mirror/slice); pipeline/eval/sam3d_refine.py (voxel carve, silhouette-IoU scale+shift+yaw fit, fuse, local support surface). The last file is written but results/underside/refine/ is empty, so those methods look untested. Items 1, 3, 4 below are mostly "run what exists, with robust variants".

## 1. Robust metric scale of an up-to-scale mesh from partial masked depth

Setting: observed points P (masked LiDAR, one visible side, noisy edges), mesh M (full object). Unknowns: s (+ t, optionally R).

| Idea | What it does | Evidence | Notes |
|---|---|---|---|
| Umeyama similarity (Umeyama 1991, TPAMI) [S] | Closed-form s,R,t from correspondences | standard; Open3D `registration_icp` with `TransformationEstimationPointToPoint(with_scaling=True)` | Needs correspondences; with ICP they are nearest neighbours of a PARTIAL cloud, so s is biased (it shrinks M to fit the visible patch). Probably the cause of your -5..+52% spread: ICP scale on a one-sided patch is poorly conditioned. [U] |
| Trimmed / robust ICP (Chetverikov TrICP 2002; Bouaziz sparse ICP 2013; Open3D robust kernels) [S] | Keep best q% residuals or L1/Huber | known to handle partial overlap | Use one-sided distance observed->mesh (every observed point should lie on M; the converse is false for partial data). Overlap q = 0.6-0.9. |
| RANSAC similarity [S] | Sample 2-3 pairs (FPFH or extent-based), Umeyama, count inliers | Open3D `registration_ransac_based_on_feature_matching(... with_scaling=True)` | FPFH on food is weak (smooth); better to sample s from a 1-D grid instead, see below. |
| Depth-ray rendering consistency [S, [U] for this use] | Render mesh depth D_m(s) via raycast from the camera, compare to observed D on mask pixels where both exist: minimise sum rho(D_m - D) over s (and z-shift) | This is the depth term of Render-and-compare layout refinement (SAM 3D App. E.3 uses mask only [V per prior doc]); MoGe / Depth-Pro style scale-shift alignment uses the same median/robust fit | Only 1-2 DOF, so a grid or golden-section is enough. Visible-surface-to-visible-surface comparison is exactly right for a one-sided view, which fixes the bias above. This is the single best bet. |
| One-sided Chamfer (observed->mesh) | mean/trimmed distance from P to nearest M point | standard | Fast with cKDTree on 5k mesh samples. Degenerates toward LARGE M if you drop the opposite term; combine with silhouette term. |
| Silhouette/mask IoU reprojection | Project M(s,t) with K, T; IoU vs SAM 3 mask | Precedent: SAM 3D E.3 raised mask IoU 0.514->0.649 and 3D IoU 0.484->0.526 [V per prior doc] | Mask is scale-sensitive laterally, depth is scale-sensitive along the ray; together they pin s, t. Already in `sam3d_refine.silfit`. |
| Bounding-extent matching (current "ext") | ratio of oriented extents | simple | Fragile: extents of the visible patch underestimate height (hidden underside). Use width/length only, in the plane. |

Reported accuracy: none of these were benchmarked for generative meshes. For ICP-based scaling of reconstructed food, VolETA scales via a reference block then "refines with depth" and gets 10.97% MAPE over 18 scenes [V]; FoodRiddle (best-mesh team) rectifies single-view generative priors (LGM, InstantMesh, One-2-3-45) with depth and sets the base on the table plane [V].

Recipe (cheap): for each frame, scale s in [0.6,1.6]*s_pm on a 41-point log grid; for each s, shift along the camera ray (dz in +-2 cm, 9 steps) and keep the mesh bottom clamped to the table plane (kills the z-shift sensitivity). Cost(s) = trimmed mean (q=0.8) of |D_render - D_obs| over mask pixels with both valid + lambda*(1-IoU). Pick argmin, parabola refine. Report per-frame cost as a confidence.

## 2. Frame selection and weighting

- VolETA keeps ~34.8% of frames after duplicate removal and a blur filter [V]. Variance-of-Laplacian on the masked crop is the usual sharpness score [S].
- MV-SAM3D weights views by attention entropy and visibility inside the diffusion [per prior doc, S]. External analogue: weight each frame by its fit quality.
- Cheap scores per frame [U]: (a) mask touches image border (truncation) -> reject; (b) mask area fraction of image in [2%, 40%]; (c) LiDAR hit fraction inside mask > 0.85 and mean confidence; (d) elevation angle: 30-60 degrees above table sees the top and sides; near-horizontal views hide the top, top-down views hide the height (SAM 3D shape quality is worst here, [U]); (e) final render-compare cost from item 1 (IoU and depth residual) is the best single confidence since it measures agreement with data not appearance.
- Aggregation: weighted median of per-frame volumes with w = exp(-cost/tau), or drop frames above the 75th percentile cost then take the median. Also report the IQR so the spread is visible.

## 3. Multi-view fusion in the world frame (including the space-carving baseline)

- Visual hull / shape-from-silhouette (Laurentini 1994; Szeliski voxel carving) [S]. Always an upper bound on the visible hull; error is large for few or coplanar views and for concavities. With an orbit of 100-300 calibrated frames the lateral hull is tight, but the underside is hidden by the table in every view so the hull extends to the plane only because of the plane clip. [U]
- Food-specific: no MAPE I could find for a pure hull-on-food. NeuS2/Gaussian-splat pipelines (VolETA 10.97% [V]; FoodRiddle 2D-GS+Poisson [V]; VolE 1.22% on its own 21-object Foodkit with water-displacement GT, 3.08% on 13 MTF scenes by Table III but 2.22% in the abstract, MTF scaled with the reference board [V]) are the closest ground-truth-quality baselines; note both use checkerboards or many frames.
- Baseline to evaluate: carve a voxel grid (1-2 mm) above the plane with ALL SAM 3 masks (a voxel is kept if it projects inside the mask in >= (1-eps) of the views that can see it; eps absorbs mask noise and pose jitter; ignore views where the voxel is out of image or occluded by another item; dilate the mask 1-2 px for ARKit pose error). Volume = kept voxels. This is `sam3d_refine` `hull`/`carve`. Expect it to over-estimate by a few to ~15% for convex items, more for items with concavities, but with low variance and no learned scale. [U]
- Fusing SAM 3D meshes: after each is placed in the world frame via s,R,t (item 1), voxelise to occupancy and take (a) intersection (conservative, sensitive to one bad frame), (b) majority vote / mean>=0.5 (robust, preferred), (c) mean of SDFs then marginal-cubes. Then intersect with the carved hull (it bounds lateral hallucination) and clip at the plane. Implemented as `fuse` and `carve(mesh)` combos in sam3d_refine.
- Camera pose noise matters more than the fusion rule: ARKit drift of 2-5 mm would eat a hull of a 5 cm kiwi; the repo already has pose refinement (refine_poses.py). Dilating masks or using only a window of consecutive frames is a cheap guard. [U]

## 4. Support plane and clipping

- RANSAC plane on depth (existing `fit_support_plane`), local re-fit on a ring 1-3 cm outside the item footprint (`sam3d_refine.fit_support`, ring=(0.010,0.030)): handles plate vs table offset. Prior doc covers this.
- "Height above plane" assumption: height-map integration of the top surface above the plane assumes solid down to the plane. Stereo plate-plane slicing method [S, prior doc]; a 2020 paper says bird's-eye depth overestimates because of the hidden region/occlusions, completion is required [S, prior doc]. FoodRiddle projects lower vertices onto the support [V].
- Clip recipe: trim the mesh half-space below the fitted support (keep z>=0), close by fan-triangulating the cut loop (trimesh `slice_plane(cap=True)`), then use the voxel fill volume. Hold the mesh bottom AT the plane: SAM 3D meshes often interpenetrate or float by several mm (see rest_shift_mm = -4.8 mm in rows.json); this single shift is a few percent of a 5 cm kiwi. Rest-shift before scaling is cheaper than fitting dz.

## 5. Food-volume literature (best MAPE and what is cheap here)

| Work | Data | Method | Reported | Cheap for us? |
|---|---|---|---|---|
| MetaFood CVPR 2024 challenge (arXiv 2407.09285) [V] | 20 scenes, 3 tiers | VolETA 1st; ININ-VIAUN 2nd (COLMAP + checkerboard scale, MeshFix); FoodRiddle best mesh | only VolETA MAPE given: 10.973% | Methods needed a checkerboard; we use LiDAR scale instead |
| VolETA (2407.01717) [V] | 18 MTF scenes | PixSfM + NeuS2, ref-block scale, depth refine | 10.97% MAPE | Keyframe de-dup + blur filter is cheap |
| VolE (2505.10205, Sci Rep 2026) [V] | 21 Foodkit objects (water-displacement GT, +-5 mL), 13 MTF | AR poses + point cloud + video segmentation | Foodkit 1.22%, MTF 3.08% (table) / 2.22% (text) | Closest to our setup; table/text mismatch means treat as optimistic. Ask whether ARKit poses are metric: yes, ARKit gives metric poses so its Foodkit result supports using poses, not scale from monocular |
| Implicit-scale multi-food (2602.13041) [S] | monocular | metric-depth model (MDMS) | MAPE 0.21 best vs GPT-5.2 0.34 | shows the floor for image-only |
| Depth-sensing iPhone X app, JMIR 2020 [S] | 128 items | structured light depth | 14.0% mean abs rel error (weight) | baseline for "depth phone app" |
| Lo et al. 2018 [V per prior doc] | rendered YCB | view synthesis + ICP | 2.4% mean | not real food |
| Nutrition5k (Thames 2021) [S] | 5k dishes | RGB-D overhead, weight regression | mass MAE ~70 g, ~26% rel on RGB-D direct (reported ~18.8% in the best variant) | repo has baseline |
| Mobile LiDAR stockpile study (ISPRS 2025) [S] | iPhone 12 Pro Max | scan models | 0.56-1.88% regular, 4.45% irregular pile | upper-bound accuracy of LiDAR geometry; gaps in granular food inflate volume |
| FoodGS | not found. No paper named FoodGS surfaced; VolTex (2506.02895) uses text-guided segmentation + neural surface on MetaFood3D [S] | | | skip |

Take-away: ~10% MAPE is the published range for multi-view recon with a reference object; claims of 1-3% rest on self-collected sets with n~13-21. A pipeline reaching ~10% median APE with no marker would be competitive. Cheap from our data: height-map/plane integral as a lower bound, hull as an upper bound, SAM 3D scaled by depth-consistency in between.

## 6. Evaluation protocol

- Sizes in the literature: MetaFood challenge 20 scenes; VolETA 18; VolE 21 + 13; JMIR 128 items. So 8-12 items is small but defensible if CIs are shown.
- Proposed set (10 foods, each scanned 2x in different placements, GT by water displacement in a graduated cylinder or sealed in cling film, +-3-5 mL, or mass/density only for rigid items): round (kiwi, orange, egg), elongated (sweet potato, banana, cucumber), flat (pancake, slice of bread, cookie), irregular (broccoli head, potato), pile (rice in bowl, nuts), concave (mug-shaped bread roll, halved avocado with pit hole, bell pepper). Include a small (<50 mL) and a big (>400 mL) item to test relative error vs size.
- Report: MAPE and median APE (per-scan, signed bias too), bootstrap 95% CI (resample items, 10k draws), per-frame spread (IQR/median per scan) and frame-count dependence (how does error fall using k=1,3,10,all frames), per-shape-class breakdown, a no-op baseline (height-map integral, bbox x 0.6 fill factor, ellipsoid), and leave-one-item-out error for any fitted constant (shrink factors). Tune on 3-4 items, freeze, test on the rest; the repo already has this lesson in research_shape_completion.md.

## Ranked shortlist

Notation per frame: mesh (V,F) in object frame; SAM 3D pose (R_p,t_p,s_p) mapping to camera; masked depth points P_cam (N,3) and depth image D with mask m; intrinsics K; cam-to-world T_wc; support plane (n,d) in world; all frames of the scan have masks M_j, K_j, T_j.

1. Depth-ray render-consistency scale (+ z-shift), plane-clamped. Expected: removes most ICP-scale bias; plausible cut of worst error from +52% to <15% and per-item spread by half. [U]
   - Place mesh by pose (R_p,t_p,s_p) in camera frame; world = T_wc.
   - For s in s_p*logspace(-0.5,0.5,41) (and also try s from extent): V' = s*(V - c) + c', rest on plane: shift so min over n.x equals d.
   - Raycast V' from camera (open3d RaycastingScene, or trimesh ray) at mask pixels (subsample 2k) to get D_r.
   - cost = trimmed mean (q=0.8) |D_r - D| on pixels where both exist, + lam*(1-IoU(render_mask, m)).
   - argmin s; refine parabola; volume = watertight(V')/clip at plane.
   - Keep cost as frame confidence (item 2).
2. Cost-weighted frame aggregation. Expected: shrinks per-frame spread, small bias change; trivial. [U]
   - Compute per frame: cost (above), mask border-touch flag, LiDAR hit fraction, elevation angle, Laplacian variance.
   - Drop border-touching or hit<0.8; drop frames with cost above the 75th percentile.
   - Volume = weighted median, w=exp(-cost/median cost); report IQR.
3. Multi-frame joint scale (one s per item, not per frame). Expected: kills per-frame scale noise; likely the biggest variance reduction. [U]
   - After per-frame alignment in the world frame (rotation/translation per frame, scale shared), optimise a single s* minimising sum over K=10-30 frames of the item 1 cost; or take the median of per-frame scale ratios (robust) as s*.
   - Mesh per frame is then scaled by s*/s_frame; volume per frame = V*(s*/s_f)^3; median over frames.
4. Visual-hull carve of the scaled mesh using all masks (run existing sam3d_refine carve, rule k2 or f10) plus clip at local support. Expected: fixes over-estimates on convex items (kiwi +52% case) by bounding lateral extent; small effect when mesh is already inside the hull. Low risk since it can only remove volume. [U]
   - voxelise scaled/aligned mesh at 1-2 mm above the plane; for each voxel and each of ~48 views: project with K_j,T_j; vote out if pixel in M_j is 0 (after 1-2 px dilation) and the voxel is unoccluded and in-image; remove if out in >= 2 views.
   - Volume = kept voxels; compare mesh, carved mesh, pure hull.
5. Pure hull + plane (no SAM 3D) as a sanity bound and for items where SAM 3D is bad; combine as min(hull, SAM3D_scaled) or the geometric mean of the lower bound (height-map) and hull. Expected: gives MAPE ~10-20% on convex items; useless on concave. [U]
   - Same carve as 4 on the full grid; lower bound from existing height_map_volume (the top surface integral).
   - Report hull/height-map ratio; if below ~1.3 trust hull; else defer to the scaled SAM 3D mesh.

Not worth first: new generative models (MV-SAM3D, Amodal3R) and learned completion, see prior doc ranking; train-free items above address the observed error sources (scale bias, per-frame noise, lateral hallucination) first.

## Sources
- MetaFood CVPR 2024 challenge: https://arxiv.org/html/2407.09285v1
- VolETA: https://arxiv.org/html/2407.01717v1
- VolE: https://arxiv.org/html/2505.10205v1
- Implicit-scale multi-food volume: https://arxiv.org/pdf/2602.13041
- VolTex: https://arxiv.org/html/2506.02895v1
- Food portion estimation review: https://arxiv.org/pdf/2602.05078
- MUSEFood: https://arxiv.org/pdf/1903.07437
- ISPRS 2025 iPhone LiDAR stockpile study: https://isprs-archives.copernicus.org/articles/XLVIII-M-10-2025/91/2026/
- JMIR 2020 depth-sensing phone volume: https://doaj.org/article/0a887b9d85454e81a7c2130efcb3b497
- Umeyama (TPAMI 1991), Chetverikov TrICP (2002), Bouaziz Sparse ICP (2013), Laurentini visual hull (1994): classic, cited from memory [S]
