# PAR/recon stage 3 - declaration: moments of the height map instead of extremes, a fullness ratio from the SAM 3D shape, and repaired fusion

Written by the planner of session PAR on 2026-12-06 at 14:56 CST (clock read), before any number of this stage exists. Development (DEV) scenes only. A dated note may add to this text; nothing in it is changed after the first number of the stage.

## 0.1 Why

The owner asked (2026-12-06, about 13:06 CST) to keep looking into the extent matching and the SDF fusion of the midterm's SAM 3D method. Stage 1 (docs/RECON_EXTENT.md) showed that a scale taken from the extremes of the item (height, long extent) cannot beat plane closing even with the true shape, and that the scan-side height is short by a constant of a few millimetres. A reading of MAIN's code at commit 505ec6de (facts with file and line: /home/nate/data/foodseg_par/recon/FACTS_main_s3d.md) showed three properties of the method as it stands:

1. The two sides of the extent step use different statistics: the mesh side takes the FULL range of 6000 surface samples, the scan side the 99th percentile of the height and the 2nd-to-98th percentile range of the length divided by 0.96. One isotropic factor is formed from height and length; the width is unused.
2. The mesh keeps SAM 3D's rotation, and its height is measured along the scan's plane normal, so a tilt of the mesh enters its height. MAIN measured the tilt of that placement against its oracle placement: median 16.7 degrees (ip) and 19.2 (v3b), 90th percentile 56.3 and 81.2 (for near-round items part of it is the oracle's own indeterminacy).
3. The fused volume counts every voxel the surface touches, without the correction that the single-view volumes get; on a sphere of radius 40 mm that is about +8.4 % (derived from the code, not run), which fits the steady +8.6 % of S_fuse over S_ext on convex items in stage 1.

MAIN also found that SAM 3D's shapes need a separate vertical stretch (its oracle placement: 6.8 with one scale, 2.5 with a vertical stretch added).

## 0.2 The idea

Replace the matching of extremes by the matching of moments of the height map, which use every cell of the footprint instead of its edge. Let V_env be the volume between the item plane and the upper envelope of a point set (footprint area times mean height). Matching the footprint area (plan scale) and the mean height (vertical scale) of a mesh M to those of the scan's item points P gives, by algebra,

    volume = V(M) x V_env(P) / V_env(M) = rho(M) x V_env(P),   rho(M) = V(M) / V_env(M).

rho is the fullness of the shape: the share of the space under its top surface that is food (1 for a block, 0.8 for a sphere resting on a plane). It does not depend on the mesh's position, on its rotation about the vertical, on its scale, or on a separate vertical stretch. Of the eight parameters of MAIN's oracle placement only the two tilt angles are left, and those are set from the mesh alone by standing it on its own resting facet (no fit to the scan). The scan supplies every metric quantity; the generated shape supplies one dimensionless number. Plane closing already subtracts a hand-made constant for the same hidden space (0.20 x footprint x rim height); the ratio replaces it by one measured on the item's own shape.

With the TRUE shape in the place of M the same formula gives the ceiling of every shape prior used this way: its error is exactly the error of the scan's envelope, V_env(P) / V_env(true).

## 0.3 What the planner had seen when writing

Stage 1's tables (docs/RECON_EXTENT.md section 1); the facts file named above (code only; one derived figure, the +8.4 %); MAIN's figures by message or from its committed DEV tables: plane closing 7.7, the owner's blend 7.0, S_ext 20.4, S_fuse 22.0, S_raw 15.5, S_hid 7.2; SAM 3D at the oracle placement 6.8 and 2.5 with the vertical stretch; the true shape at the oracle placement composed with the carve 7.0 at rung B and 2.4 at rung NP; the tilt figures of 0.1. NOT seen: any number of stage 2a (its worker had not reported), any envelope volume, any fullness ratio of any mesh or true shape, any fused volume other than MAIN's S_fuse rows.

## 0.4 Data and limits

- DEV cells only: the rows with split DEV of MAIN's `results/s3deasy/inputs/cells_stock_T0.tsv` at 505ec6de (46 scenes, capture T0; sensors ip and v3b; rungs B and NP; mask sources gt at both rungs and sam at rung B). Rung P is not used.
- Every input is read from MAIN's local read-only copy `/home/nate/data/foodseg_main/mirror/` after MAIN's log entry "MAIN/mirror" says the DEV part is complete. Nothing is read from the cluster and no cluster job is submitted (the owner's rule of 2026-12-06). Never opened: `/home/nate/data/foodseg_main/mirror_test_sealed/`, any TEST scene, `results/s3deasy/test*`, `results/voldial/test/`, scenes s996000 to s997999.
- Truth (the true volume, the true shape, the true poses) enters only the scoring, the constants fitted on OTHER categories, the operator choice made on OTHER categories, and the arms whose name starts with PO. The files `stock/cells/<celltag>/<scene>.json` carry truth columns and are read by the scoring step only.
- MAIN's code is imported from the tree of the pinned commit (`/home/nate/data/foodseg_par/recon/main_code_505ec6de/pipeline`) and never edited. Nothing in `pipeline/foodscan/` is edited.
- Local CPU only: at most 8 processes at nice 10 (2 or fewer while MAIN's log says its sweep holds 22 cores); a log line before any batch above 8 processes. No GPU, no SAM 3D run, no paid API.

## 0.5 Definitions

D1. Frame and points. For a cell (scene, sensor, rung, mask source): `run = load_run(captures/<celltag>/<scene>/run1)`, `item = make_item(run, iid, scene)` (MAIN's functions): unit normal n, item plane (the run's plane raised by the dish offset), item points P (lift points of the item's label more than 2 mm above the item plane, within 15 cm of their median). Height h(x) = x.n + d_item. Plan axes (u2, v2) as in `baseline_row`.

D2. Envelope operator ENV(X; stat), one function used for both sides. X = points with a height; points at or below 2 mm are dropped. (1) Plan cells are squares of side c = 2 mm, cell index = floor(coordinate / c). (2) A cell is occupied if it holds a point; the footprint F is the occupied set after one binary closing with the full 3 x 3 element followed by hole filling (the pipeline's footprint rule). (3) H(cell) = stat (max, or mean) of the heights of the cell's points; a cell of F without a point takes the mean of its filled 4-neighbours, in repeated passes until none is left or 50 passes are done; a cell still empty counts 0 and is counted in the output. (4) A = |F| c^2; V_env = c^2 x sum of H over F. Also returned: h99 = the 99th percentile of H over F; L and W = (98th minus 2nd percentile) / 0.96 of the cell-centre coordinates of F along the first and second principal axes of those cell centres.

D3. A mesh as the scan would give it. The mesh is put at a metric scale in a frame with the same n; N = 200 000 area-weighted surface samples with their face normals (seed 0); heights are measured from the lowest sample (the mesh stands on the plane). Two sample sets: TOP = all samples; VIS = the samples that face a camera and pass a point z-buffer in at least one frame of the capture: for a frame with pose T_cw and the intrinsics and size of the run's depth images, a sample is visible if (camera centre - x).normal > 0, it projects inside the image, and its depth is within 3 mm of the smallest depth of all samples that project into the same pixel. The frames are the frames of the capture the run used. For the visibility test a SAM mesh is seated as MAIN's fusion seats it (plan position of its vertex mean on the mean plan position of P, lowest point on the item plane).
Three operator pairs (scan side | mesh side): (a) TOP-MAX: ENV(P; max) | ENV(TOP; max). (b) VIS-MAX: ENV(P; max) | ENV(VIS; max). (c) VIS-MEAN: ENV(P; mean) | ENV(VIS; mean) (the pipeline's cell statistic; area-uniform samples stand for the density of the lift).

D4. Placement of a SAM view mesh. Rotation = SAM 3D's with the per-view convention `conv` of MAIN's per-view row; scale s0 = `ext_scale_rel` x SAM 3D's scale (MAIN's extent-matched size; the ratios below do not depend on it except through the 2 mm rules). LEV (levelling, from the mesh alone): take the convex hull of the vertices; group its triangles into facets (by decreasing area, a triangle joins the first facet whose normal is within 5 degrees of its own); a facet is a resting facet if the mesh's centre of volume, projected along the facet's normal, falls inside the convex polygon of the facet's vertices; among the resting facets whose outward normal is within 45 degrees of "down" (-n in the placed frame) and whose area is at least 2 % of the hull's area, take the one with the largest area and rotate the mesh by the smallest rotation that turns its outward normal onto -n. If there is none, the mesh keeps SAM 3D's rotation. The angle removed is recorded per view.

D5. Ratios and arms. rho(M) = V(M) / V_env(M), V(M) = SAM 3D's local volume (MAIN's `Sam.local_vol`) x s0^3, V_env(M) from the mesh side of the operator pair at the same scale. Per cell, with the operator pair of D6:
- P_env = V_env(P). P_envk = kappa x V_env(P), kappa = the median of true volume / V_env(P) over the items of the OTHER categories, per sensor.
- P_rho0 = V_env(P) x the median over the views of rho(M_i), meshes as SAM 3D rotates them.
- P_rho = V_env(P) x the median over the views of rho(LEV(M_i)). THE PRIMARY ARM.
- PO_rho = V_env(P) x rho_true, rho_true = true volume / V_env(true shape), the true shape in the true frame on its true support plane, with the true camera poses for the VIS pairs. Oracle line (the ceiling).
- P_ext = the median over the views of s_i^3 x V(M_i), s_i = sqrt((h99_P / h99_M)(L_P / L_M)): the midterm's formula with ONE statistic on both sides (D2 on each side, each side's own principal axis), meshes levelled.
- P_ext3 = the median over the views of V(M_i) x (L_P / L_M)(W_P / W_M)(h99_P / h99_M).
- PB075 = 0.75 x P_rho + 0.25 x the carve volume of MAIN's row (the owner's blend with P_rho in the place of plane closing).
Views: the views of the item for the cell's mask source whose per-view row exists in MAIN's fit output and whose mesh loads; an arm needs at least 3 views (MAIN's rule); cells without it are counted and treated as MAIN's scoring treats a missing arm. By algebra P_rho for one view equals the volume of that view's mesh after matching the footprint area and the mean height separately; it is not computed a second time.

D6. Operator choice. For each held-out category the pair is the one of (a), (b), (c) with the smallest score of PO_rho over the items of the other categories (gt masks, rung B); differences below 0.3 points go to the earlier pair in the order (a), (b), (c). All P arms of the held-out category use that pair. The three pairs' PO_rho and P_rho over all items are reported as labelled sensitivity.

D7. Fusion variants, on MAIN's grid and functions (`s3deasy_fusion`), each with the volume V1 = the mean of the voxel count and of the count after one erosion with the 18-neighbourhood, times p^3 (MAIN's rule for single meshes):
- PF0 = MAIN's S_fuse recomputed as it is (raw count). PF1 = the same fused set with V1.
- PF_med = the median over the views of the signed distances above 0, V1. PF_maj = more than half of the views occupied, V1.
- PF_lev = views levelled (LEV) and scaled separately in plan (s_xy = sqrt(A_P / A_M)) and in height (s_z = (V_env,P / A_P) / (V_env,M / A_M)) with the operator pair of D6, seated as MAIN's fusion seats them, mean rule, V1. Second read-out P_rho_f = V_env(P) x rho(fused set), with V(fused) = V1 and V_env(fused) = p^2 x the sum over the plan columns that hold an occupied voxel of ((index of the highest occupied voxel + 1) x p - p / 2).

D8. Scoring = MAIN's EASY protocol, as reproduced in stage 1: an item is (scene, item); absolute percentage error against the true volume; per sensor the median over the items; the score is the larger of the two sensors' medians; intervals from a bootstrap over categories (10 000 resamples, seed 20261206); paired differences on the same items against the owner's blend BL|w0.75, plane closing, S_ext and S_fuse with the words of docs/RECON_EXTENT.md section 0. Everything fitted or chosen is leave-one-category-out. Primary context: gt masks, rung B, 46 items. Second: the chain's masks at rung B. Diagnostic: rung NP (true poses, clean depth).

## 0.6 Gates (a failed gate is reported and stops the stage; it is not worked around)

G1 identity: S_raw, S_ext and S_fuse recomputed from the local copy equal `results/s3deasy/item_rows.csv` (505ec6de) within 1e-6 mL on every DEV cell at T0. The result goes to MAIN as a check of the copy.
G2 analytic shapes (tests, TOP-MAX): a sphere resting on the plane has rho = 0.8 within 1 %; a box 1.0 within 1 %; a box L x W x H tilted by an angle t about a bottom edge has rho = 1 / (1 + (L/H + H/L) sin t cos t / 2) within 2 %; rho is unchanged within 1 % under a rotation about the vertical, a shift, a change of scale by 0.8 and 1.25, and a vertical stretch by 1.5; LEV returns the tilted box to rho = 1 within 1 % for tilts up to 40 degrees and leaves the sphere within 1 %. VIS: with a ring of cameras at 45 degrees elevation the visible samples of a sphere are those of its upper surface down to the terminator (share checked against the closed form within 2 points).
G3 reference rows: the scores of plane closing, the blend, S_ext, S_fuse, S_raw and S_hid recomputed from MAIN's rows reproduce table 3.3 of docs/S3D_EASY.md.
G4 leak: replacing the true volumes by noise leaves every arm that is not PO, kappa-fitted or pair-chosen unchanged to the last bit; replacing the truth of one category leaves that category's kappa and chosen pair unchanged.
G5 rerun: a second run gives byte-identical item rows.

## 0.7 Questions, expectations and rules

Q1 (ceiling). PO_rho at rung B against the blend (7.0) and plane closing (7.7). If its score is not below 7.0, the reading is: the scan's envelope, not the shape, limits this route at rung B; the P arms are still reported and nothing further is tuned.
Q2. P_rho against S_ext (20.4) and against plane closing and the blend (paired).
Q3. What each step buys: levelling (P_rho against P_rho0), SAM's ratio over a constant (P_rho against P_envk), the distance to the ceiling (P_rho against PO_rho), one statistic on both sides of the midterm's formula (P_ext against S_ext).
Q4 (fusion). The dilation on all items (PF1 against PF0); robust rules (PF_med, PF_maj against PF1); whether a fused shape beats the median of the views (PF_lev and P_rho_f against P_rho).
Also reported: rho_true by category; the pipeline's implied ratio (1 - waste / envelope) and SAM's ratio against rho_true; V_env(P) / V_env(true) by sensor and rung; the tilt removed by LEV per category next to MAIN's tilt table.

The planner's expectations (score, gt masks, rung B): PO_rho 4 to 8; P_rho 6 to 11; P_rho0 9 to 16; P_envk 8 to 12; P_ext 10 to 16; PB075 close to P_rho. PF1 below PF0 by 6 to 9 % of volume at the median; no fusion rule resolvably better than the median of the views. At rung NP PO_rho 2 to 4.

Rule "holds on DEV": an arm among P_rho, P_ext, PB075, PF_lev, P_rho_f holds if its score is at most plane closing's and its paired difference to the blend is not WORSE, with gt masks and with the chain's masks. Only an arm that holds is offered to MAIN (as a text for a dated note before the first scan of the weighed session, and for the joint held-out design); among holding arms P_rho is first. No value of c, N, the 3 mm, the 5 / 45 degrees or the 2 % is changed after the first number; sensitivity lines (c = 1.5 and 3 mm, the other operator pairs, the nearest resting facet instead of the largest) are labelled and do not replace the primary.

## 0.8 Not in this declaration

A repair of the seen surface (an offset of the lift points) is not declared here: it is added by a dated note after the tables of stage 2a exist and before any number of stage 3 is computed with it. Stage 2 as declared in docs/RECON_EXTENT.md section 0 was not opened (planner's note A2 there).

## 0.9 Outputs

`docs/RECON_MOMENT.md` (section 0 = this text verbatim), `pipeline/eval/par_rc_moment.py` with tests, `results/par_recon/r3/` (item rows with every P arm per cell and the keys of MAIN's rows, tables, gates, an independent stdlib check of every table number), status file `/home/nate/data/foodseg_par/recon/STATUS_R3.md`.

## A3.1 Dated note of the planner (2026-12-06 15:37 CST, clock read): a repair of the scan's envelope by a constant in millimetres, declared after the tables of stage 2a and before any number of stage 3

What the planner had seen when writing this note: the results of stage 2a (docs/RECON_ANATOMY.md and results/par_recon/r2a/, commit 0d848874). Medians over the 46 items at rung B with gt masks: the raised item plane lies above the true base by T3 = 0.79 mm (ip) and 1.21 mm (v3b); the signed distance of the top-facing lift points to the true surface is +0.17 mm (ip) and -0.78 mm (v3b, inside the surface); the side-facing points are within 0.21 mm of the surface; at rung NP every one of these is within 0.25 mm of zero; the outline is short on one side of the long axis at both rungs (a hidden side). No number of stage 3 exists: its core is being written and no data has been read.

Reading. At rung B every height of the scan's upper envelope is short by a constant in mm: the base term plus the inward offset of the top-facing points, about 0.6 mm (ip) and 2.0 mm (v3b), against a median item height of 39 mm.

Definition. For a cell of an item of category c, with its sensor, rung and mask source:

    delta = the median over the items of all categories other than c of (T3_mm - sd_top_med_mm),

both columns from `results/par_recon/r2a/items.csv` for the same sensor, rung and mask source. The repaired envelope is V_env_d(P) = V_env(P) + delta x A_P, and the repaired top statistic is h99_d = h99 + delta, with the operator pair of D6 (the pair is chosen on the unrepaired PO_rho, as declared).

Arms with the repair carry the suffix _d and are otherwise defined as in D5: P_env_d, P_envk_d (kappa fitted on the repaired envelope), P_rho_d, PO_rho_d, PB075_d, P_ext_d (h99_d in the place of h99 on the scan side). The fusion variants are not repaired.

Status. delta is taken from the truth of other categories: it is a calibration of the simulated sensing chain, per sensor. P_rho, which uses no truth at all, stays the primary arm of the declaration. The _d arms are read by the same rules, and the rule "holds on DEV" is assessed for P_rho_d and PB075_d as well. For the weighed session a _d arm could be offered only with the delta of the simulated iphone_v2 carried over to the real phone and labelled as a transferred constant.

Expectation. delta about 0.6 mm (ip) and 2.0 mm (v3b) at rung B, near zero at rung NP. The unrepaired ceiling PO_rho is now expected at the top of the declared range (4 to 8) or above it, because of the v3b offset, which the declaration did not know. PO_rho_d 3 to 6; P_rho_d 5 to 9. The repair cannot remove the hidden side of the outline; the operator pairs with visible samples are there for that.

## A3.2 Dated note of the planner (2026-12-06 15:43 CST, clock read): how the identity gate G1 is read when the local libraries differ from those that wrote MAIN's rows; written before the gate has run and before any recomputed value exists

What is known (MAIN, by message, about 15:45 CST by its clock). MAIN's committed rows were written on the cluster with python 3.12, numpy 2.5.3, scipy 1.18.1 and trimesh 5.1.1. On this machine MAIN's code runs under `/usr/bin/python3` (python 3.10.12, numpy 2.2.6, scipy 1.15.3, trimesh 5.2.2); python 3.12 is not on this machine; MAIN does not know yet whether the local environment reproduces its rows, and PAR's gate is the first test of it. The extent step draws 6000 samples with `trimesh.sample.sample_surface(mesh, 6000, seed=0)` and the fusion uses trimesh's voxelisation, so both can depend on the library version. The owner's rule of today forbids running this CPU-only work on the cluster. Stage 3 therefore runs under `/usr/bin/python3` (the local interpreter that has trimesh; nothing is installed into it).

What the gate is for: (i) the local copy of the inputs is intact; (ii) MAIN's loaders and functions are called correctly; (iii) the recomputed fusion PF0 is the baseline of the fusion variants of the same run. None of the P arms uses trimesh's sampler.

Reading of G1, fixed now:

1. As declared: if S_raw, S_ext and S_fuse of every DEV cell equal the committed rows within 1e-6 mL, G1 passes.
2. If not, the stage continues ONLY if all of (a) to (d) hold. G1 is then reported as "passed within the library tolerance", with the differences per arm (largest absolute and relative, median) in the document and sent to MAIN.
   (a) The copy is intact: every mesh's local volume is found in MAIN's cache by the md5 of the mesh, and S_raw (which depends on nothing else but SAM 3D's scale) equals the committed rows within 1e-6 mL on every cell.
   (b) The per-view choice `conv` of MAIN's committed fit files is reproduced for every view, and the per-view `raw` within 1e-6 mL.
   (c) For S_ext and for S_fuse the relative difference to the committed row is at most 1 % on every cell and at most 0.2 % at the median over the cells.
   (d) The differences have the size of a different random draw: for five meshes the worker redraws the 6000 samples with 20 other seeds locally; the per-view differences between the local and the committed `ext_scale_rel` lie within the range of those redraws. Whether the local samples of seed 0 equal the cluster's cannot be tested directly (the samples were not stored); the redraws are the stand-in.
3. If 2 fails as well, the stage stops. The next step would be a private environment with the cluster's versions, which needs a python 3.12 that this machine does not have; that is the planner's decision, with the owner's disk and network in mind.

In case 2 the reference arms S_raw, S_ext, S_fuse of every table are MAIN's committed rows, unchanged; the locally recomputed values appear once, in the gate's table. PF0 is the locally recomputed S_fuse, and the fusion variants are compared with it on the same run.

The core of stage 3 was tested under the venv `/home/nate/venvs/foodseg-cls` (numpy 1.26.4, scipy 1.14.1, no trimesh); its tests are run again under `/usr/bin/python3` before any data is read, and a test that fails there stops the stage.

## A3.3 Dated note of the planner (2026-12-06 15:51 CST, clock read): the mesh is sampled as sparsely as the scan; visibility; two readings; the gate G2 restated. Written after the tests of the core on analytic shapes and before any data has been read

What the planner had seen: the build worker's report on the core (commit 9c2b8799, 42 tests on analytic shapes; `/home/nate/data/foodseg_par/recon/STATUS_R3.md`). No scan, no mesh and no true shape of any scene has been read by stage 3.

What the tests showed. The envelope operator of D2 is biased by an amount that depends on the size of the shape against the cell and on the number of points per cell: the footprint counts every cell a point touches (area too large by about half a cell along the perimeter), and the cell maximum exceeds the mean height of a sloped cell. With the declared 200 000 samples a sphere of radius 40 mm gives a fullness of 0.755 instead of 0.800 (5.6 % low); with 4 samples per cell the deficit is 4.6 %, with 160 per cell 5.7 %. A scan has about 3 points per cell (stage 2a: about 4600 lift points per item). So the two sides of every ratio would be measured at densities that differ by a factor of 30 or more, and every arm built on the fullness ratio would come out a few percent low for a reason that has nothing to do with the food. D3 is headed "a mesh as the scan would give it"; its sample count did not live up to that.

1. Density matching (replaces the fixed sample count on the mesh side of every statistic of D3, D5 and D7, for SAM 3D meshes and for the true shape alike). For a cell with n_P item points: the pool is the 200 000 samples of D3 for a mesh, and the samples of `gt/points.npz` for the true shape; VIS is the visible part of the pool (point 2). For the pairs VIS-MAX and VIS-MEAN draw m = min(n_P, |VIS|) points from VIS without replacement. For the pair TOP-MAX draw m = min(round(n_P x |pool| / |VIS|), |pool|) points from the pool without replacement, so that the visible part of the surface carries about n_P points. Sixteen draws (seeds 0 to 15); each mesh-side statistic (A, V_env, h99, L, W) is the mean over the sixteen draws; the fullness is V(M) divided by that mean V_env. The counts m, |pool|, |VIS| are recorded per view and cell.

2. Visibility (replaces the test of D3). A sample is visible in a frame if it projects inside the image and its depth is within 3 mm of the depth buffer at its pixel; the buffer is built on the depth image's grid refined four times in each direction, and every sample writes its depth to the 3 x 3 block of refined pixels around its own. The facing test is dropped: the true shape comes as samples without normals, and one rule must serve both sides.

3. PB075 is the owner's blend with P_rho in the place of plane closing, in the owner's blend's own form: the log-blend that MAIN defines for BL|w0.75 and that stage 1 reproduced. The linear formula written in D5 was the planner's slip about that form.

4. D6, the 0.3 rule: the pair is the earliest, in the order (a), (b), (c), whose score is within 0.3 points of the best pair's score.

5. The gate G2 is restated. G2a: the absolute values of the declaration (0.8 for the sphere, 1.0 for the box, the tilted-box formula, the invariances at a constant sampling density, the levelling) are tests of the algebra on shapes that are large against the cell, as built (42 tests). G2b, new, the closed loop at food size and at the scan's density: for each of four shapes (a sphere of radius 40 mm resting on the plane; a box 100 x 80 x 40 mm off the cell grid; a dome, the upper half of a sphere of radius 40 mm with its flat side down; the box tilted by 20 degrees about a bottom edge) a synthetic scan is drawn as 4600 points uniformly over the part of the surface that a ring of 24 cameras at 45 degrees elevation and 0.5 m sees by exact geometry, more than 2 mm above the plane; it goes through the scan side of the operator, the shape's dense pool goes through the mesh side with points 1 and 2, and V_env(scan) x fullness is compared with the true volume. For every shape and every operator pair the median over 20 synthetic scans must be within 1.5 % of the true volume. A pair that fails G2b on any shape is not used (and reported); if all three fail, the stage stops.

6. Everything else stands: the cell size, the 2 mm floor, the footprint and fill rules, the levelling, the arms, the scoring, the other gates, the expectations and the rules of 0.7, and the notes A3.1 and A3.2. The sensitivity lines at 1.5 and 3 mm use the same density matching.

Expectation. Without this note the arms on the fullness ratio would have been 2 to 6 % low; with it G2b should hold at about 0.5 %. The lift points are not uniform on the surface (their median spacing is 0.6 mm at about 4600 points, so they cluster), which this note does not model; the ceiling line at rung NP will show what is left of it as a signed error of PO_rho there.

## A3.4 Dated note of the planner (2026-12-06 16:46 CST, clock read): the closed loop G2b failed for all three operator pairs on the sphere; a block maximum, a wider depth tolerance, four operator pairs and six shapes. Written before any arm of stage 3 has been computed on data (the only data work so far is the identity gate of note A3.2, which uses MAIN's functions alone)

What the planner had seen: the closed-loop table of the amended core (commit 6f715270; `/home/nate/data/foodseg_par/recon/r3/g2b_report.txt`; analytic shapes only). Median error of V_env(scan) x fullness against the true volume over 20 synthetic scans, pairs (a) TOP-MAX, (b) VIS-MAX, (c) VIS-MEAN: sphere +8.0, -1.9, -7.1 (all fail the 1.5 %); box +0.05, +0.04, +0.12; dome +0.19, +0.19, +0.06; tilted box +18.2, +0.06, +0.17. With the EXACT visible set on the mesh side (b) and (c) are within 0.12 % on every shape; (a) is not (+10.2 and +18.1 on the sphere and the tilted box). Without density matching every pair is 0.4 to 7 % low. The visible share of the sphere by the depth buffer at the real pixel size (2.7 mm) is 9.9 points below the exact one.

Two mechanisms, both from the sparseness of a scan (about one to three points per 2 mm cell):
1. Pair (a): at that density many cells hold no point of the top surface. On the mesh side such a cell then takes the height of an UNDERSIDE sample of the closed pool as its maximum; a scan never has such a point. The mesh's envelope comes out too small, the fullness too large.
2. Pairs (b), (c): the buffer rule with a tolerance of 3 mm on a 3 x 3 splat drops every sample seen at more than about 72 degrees from the surface normal (depth spread inside the splat = its width x the tangent of that angle), so the lower flanks of a round shape are missing on the mesh side and present in the scan.

Amendments (they replace the corresponding parts of D2, D3, D6 and of note A3.3; everything else stands):

1. A third cell statistic, the block maximum (bmax): H(cell) = the largest height among the points of the 3 x 3 block of cells centred on the cell, for every cell of the footprint F whose block holds a point; the remaining cells of F by the fill rule of D2. With seven to thirty points per block the statistic no longer depends on whether the cell itself holds a top point, and a lower point (an underside sample, a flank point) cannot set it where a top point is near. It overstates sloped cells by about one cell width times the slope, on both sides alike.
2. The depth tolerance of the visibility rule is 8 mm instead of 3 mm (the buffer grid, the splat and the absence of a facing test as in note A3.3). At 8 mm the visible share of the sphere is within 0.2 points of the exact one. The cost is that the back of a part thinner than 8 mm counts as visible; shapes 5 and 6 below test what that does.
3. Four operator pairs (scan side | mesh side), in the order of preference for D6: (a) TOP-BMAX: ENV(P; bmax) | ENV(density-matched draw from the whole pool; bmax). (b) VIS-BMAX: ENV(P; bmax) | ENV(density-matched draw from VIS; bmax). (c) VIS-MAX: ENV(P; max) | ENV(density-matched draw from VIS; max). (d) VIS-MEAN: ENV(P; mean) | ENV(density-matched draw from VIS; mean). Density matching as in note A3.3 point 1 (sixteen draws; for the whole pool m = min(round(n_P x |pool| / |VIS|), |pool|); for VIS m = min(n_P, |VIS|)), with VIS by the 8 mm rule. The former pair TOP-MAX is dropped: mechanism 1 makes it wrong at a scan's density by construction. h99 of D2 is taken on the same H as the pair's statistic.
4. Gate G2b on six shapes: the four of note A3.3 and (5) a mushroom: a disc of diameter 80 mm and thickness 10 mm on a stem of diameter 30 mm and height 30 mm (an overhang); (6) a slab 100 x 80 x 6 mm tilted by 15 degrees about one of its bottom edges (a part thinner than the depth tolerance, with its underside in the air). Same synthetic scans (4600 points, ring of 24 cameras at 45 degrees and 0.5 m, exact geometry, more than 2 mm above the plane), same tolerance: the median of the signed errors over 20 scans within 1.5 % of the true volume.
5. Admissible pairs. A pair is admissible if it passes G2b on all six shapes. D6 chooses, leave-one-category-out, among the admissible pairs only, in the order (a), (b), (c), (d), by the rule of note A3.3 point 4. A pair that is not admissible is still computed and reported as labelled sensitivity. If no pair is admissible the stage stops and the planner decides.
6. The sensitivity lines of the declaration use the chosen pair's statistic at 1.5 and 3 mm cells.

Expectation: (a) and (b) pass all six shapes; (c) fails where a cell without a top point takes a leaked or flank point (shapes 5 or 6, perhaps the sphere); (d) passes the first four and may fail the slab. If (a) is admissible it is the planner's preferred operator: it needs the cameras only for a count.

## A3.5 Dated note of the planner (2026-12-06 17:46 CST, clock read): SAM 3D's meshes are double walls; the facing test returns for meshes; the levelling's centre; G2b at the capture's real geometry. Written after the identity gate and its facts, before any arm of stage 3 has been computed on data

What the planner had seen: the report of the loader stage (commits 5622b236, 8100c1ec; `/home/nate/data/foodseg_par/recon/STATUS_R3b1.md`). (i) The identity gate passed as declared on all 276 DEV cells (S_raw, S_ext within 5e-8 mL, S_fuse within 6e-14 mL; all 3306 per-view extent scales reproduced to 1e-12 relative; 1101 cache hits, no miss): MAIN's functions under `/usr/bin/python3` reproduce MAIN's committed rows, and the local copy is intact. (ii) Facts about the inputs: the run's poses are camera-to-world; depth images are 256 x 192 with fx about 191.9, the run uses 24 frames and the item is 0.23 to 0.24 m from the cameras (a depth pixel is 1.2 mm there, not the 2.7 mm of the synthetic ring at 0.5 m); the number of item points has a median of 4466 (590 to 10872); the true samples have no normals; every SAM 3D mesh has about 1.2 million faces, is closed, and is a DOUBLE WALL: one connected surface whose area is about twice that of the solid's skin, the two walls about 1.4 mm apart, its signed volume 5 to 10 % of the filled volume. No arm of stage 3 exists.

Consequences and rules:

1. Volume. V(M) stays MAIN's filled local volume (`Sam.local_vol`), as declared; the signed volume of the mesh is never used.
2. Visibility for a mesh. An area-weighted sample of a double wall lies on the inner wall half of the time, 1.4 mm behind the outer wall, inside the 8 mm depth tolerance. For a mesh (its samples have face normals) a sample is visible in a frame if it passes the buffer rule of notes A3.3 and A3.4 in that frame AND its normal faces that frame's camera. The inner wall of the near side then fails the facing test and that of the far side fails the buffer. For the true shape (samples without normals, a single surface) the buffer rule alone holds, as before.
3. Density matching on a mesh uses VIS of point 2 in both pairs: pair (b) draws its n_P points from that VIS (the outer wall as the cameras see it); pair (a) draws m = min(round(n_P x |pool| / |VIS|), |pool|) points from the whole pool, so that the visible part of the OUTER wall carries about n_P points. The inner wall's samples in that draw lie below the outer wall's and cannot set a block maximum where the block holds an outer sample.
4. Levelling. The centre of volume used for the resting-facet test of a SAM 3D mesh is that of its convex hull (the signed-tetrahedra centre of a double wall is the wall's, not the solid's).
5. Gate G2b, two additions for the admissible pairs (a) and (b), same tolerance (median of the signed errors over 20 synthetic scans within 1.5 %): (i) the six shapes at the capture's real geometry (a ring of 24 cameras at 45 degrees elevation and 0.235 m, image 256 x 192, fx = fy = 191.9, principal point at the image centre), with the facing test of point 2 on the mesh side; (ii) a seventh shape at that geometry: the sphere of radius 40 mm as a double wall (a second sphere 1.4 mm inside, wound inward, in the same mesh). A pair that fails any of these is not admissible; if neither is admissible the stage stops.
6. The run uses at most 6 processes (a process holds 1.5 to 3.5 GB with meshes of this size).

Expectation: both pairs pass point 5 within 0.5 %.

## A3.6 Dated note of the planner (2026-12-06 21:06 CST, clock read): the reading of stage 3 by its declared rules, and one arm added AFTER the look at its tables (a fullness ratio measured on the other objects of the item's category). Written after the scoring of stage 3 (results commit e6469b44) and before any number of the added arm exists

What the planner had seen when writing this: the report of the scoring worker and the tables T0 to T7 and T9 of `results/par_recon/r3/tables.md` (gt masks and the chain's masks at rung B, gt masks at rung NP; all gates passed). Among them the per-category table T6a: the true fullness ratio rho_true = true volume / V_env(true shape) lies between 0.45 (asparagus) and 0.76 (pork chop) across the 21 DEV categories, and SAM 3D's levelled ratio differs from it by a factor of 0.88 to 1.27 by category.

1. The declared rules, applied. (i) Q1: the score of PO_rho at rung B with gt masks is 4.6 [3.0, 7.4], below 7.0: the scan's envelope does not limit this route (V_env(scan) / V_env(true shape) is 0.994 for ip and 0.954 for v3b at the median). (ii) Rule "holds on DEV": none of P_rho (10.5 with gt masks, 9.2 with the chain's masks), P_ext, PB075, PF_lev, P_rho_f, P_rho_d, PB075_d has a score at or below plane closing's (7.7 and 7.9), so NONE holds and no arm of stage 3 is offered to MAIN. Their paired differences to the blend are "no difference" except P_ext (worse). (iii) P_rho minus PO_rho is 5.9 [3.0, 9.1], worse: what separates this route from its ceiling is the fullness ratio taken from SAM 3D's shape. P_rho minus P_envk is 3.1 [-0.5, 7.4]: SAM 3D's ratio is not better than one constant per sensor.

2. A caution about P_envk, so that it is not misread. A constant ratio per sensor scores 7.4 [5.9, 10.7] at rung B but 10.4 [6.9, 14.6] at rung NP, where the envelope is exact and plane closing has 5.7. With a ratio that differs by category from 0.45 to 0.76, a constant can only do well at rung B through a cancellation between the envelope's own errors and the items' ratios. P_envk is not proposed for anything.

3. The arm that is added after the look, and why. The ceiling line says the route would be at 4.6 (rung B) and 1.8 (rung NP) if the item's fullness ratio were known. T6a suggests that the category carries most of it. That is the reconstruction counterpart of the measured density row of the track PAR/kcal: a ratio measured on other objects of the same food.

   P_rhoc = V_env(scan; pair a) x the median, over the OTHER items of the item's category in the same context (mask source, rung, sensor), of rho_true(j) = true volume of j / V_env(true shape of j; pair a). Leave-one-object-out inside the category; an item whose category has no other item takes kappa of the declaration (leave-one-category-out) in its place and is marked. P_rhoc_d = the same with the repaired envelope of note A3.1. PBc075 = the log blend with weight 0.75 on P_rhoc and 0.25 on MAIN's carve volume. Nothing else is added.

   Scored exactly as the declared arms (D8; contexts gt masks at rung B, the chain's masks at rung B, gt masks at rung NP; bootstrap over categories; paired against the blend, plane closing, P_envk, P_rho and PO_rho). Also reported: the spread of rho_true inside a category against the spread between categories (the standard deviation of log rho_true within and between), and the 41 items of the 16 categories with at least two items separately from the 5 single-item categories.

4. What it is and is not. It is an arm for a food that has measured shapes of other objects (a seen food) and it needs the item's category, as the density rows do; with a wrong name it would take the ratio of another food. It was defined after the tables of stage 3 were seen, on the same 46 items: every figure of it here is a development figure, cross-validated by object and nothing more. The ratio of a category can be computed from meshes alone (no scan, no weight), so a table for the pool's categories could be built later; that is not part of this note.

5. Expectation, before any number: P_rhoc between 5 and 7 at rung B with gt masks, between 3 and 5 at rung NP; better than P_rho; no resolvable difference to the blend.

6. Rule for what happens next: P_rhoc is proposed to MAIN for the common held-out design of the two reconstruction lines only if, with gt masks and with the chain's masks at rung B, its score is at most plane closing's and its paired difference to the blend is not worse; it is then labelled "defined after the look at the DEV tables of stage 3; a seen-food arm". Otherwise it is reported and dropped.

## 1. Results of stage 3 (2026-12-06)

Written on 2026-12-06 at 21:48 CST (clock read) by worker R3e of the track PAR/recon, after the scoring, the arm added by note A3.6, the independent recomputation and the layer table had been committed. Nothing above this section is changed. No number in this section was computed for it: every number is copied from the committed result files named below, as the source table prints it, and a copied table keeps its own title one heading level lower. The only reading of what the results mean is the planner's, in 1.7, inserted unchanged; the other subsections say what was run, copy the tables, and set each expectation beside its value by the tables' own columns.

Sources, all committed on the branch `par-tracks`: `results/par_recon/r3/tables.md`, `results/par_recon/r3/gates.json` and `results/par_recon/r3/inputs.json` (the scoring; commit 174b59bd for the module and its tests, commit e6469b44 for the results); `results/par_recon/r3/cat/tables_cat.md` and `results/par_recon/r3/cat/gates_cat.json` (the arm of note A3.6; commit 847e2d0a for the note, commit b0934222 for the module, its tests and the results); `results/par_recon/r3/indep_check.txt` (the independent recomputation; commit c6d91d18); `results/par_recon/r3/layers_summary.md` (the layer table; commit 74e6305f). The status files of the workers in `/home/nate/data/foodseg_par/recon/` (`STATUS_R3b2.md`, `STATUS_R3c.md`, `STATUS_R3d.md`, `STATUS_R3f.md`, `STATUS_R3L.md`) are not committed; a fact taken from one of them is marked (status). The check of this section's tables against the source files is `results/par_recon/scripts/r3_doccheck.py`; its output is `results/par_recon/r3/doccheck.txt`.

### 1.1 What was run

- **The per-cell run.** 276 cells: the 46 DEV scenes of the EASY-single set (one item per scene, 21 categories, scene numbers s998000 to s998078 with gaps) in six cell types, namely the sensors ip (iphone_v2) and v3b (lidar_v3b) at rung B with gt masks and with the chain's masks (sam masks), and at rung NP with gt masks; rung P is not used. At rung NP the v3b cell is a copy of the ip cell. The driver is `pipeline/eval/par_rc_moment_run.py`; it ran on local CPU (no cluster, no GPU) under python 3.10.12, numpy 2.2.6, scipy 1.15.3 and trimesh 5.2.2. 276 of 276 cell files were found and no expected cell was missing; the seconds summed over the cell files are 40727, the median per cell 99.2 (T0).
- **The first run died and was restarted.** The run of 18:23 CST (6 workers) died; the status file attributes this to the restart of the service that holds the session (`boathouse-server.service`, 18:40:24 CST), which kills its whole control group. At 18:59 CST 14 cell files existed and all were complete: the 12 smoke cells of s998000 and s998001 and 2 cells of the first run. The run was restarted at 19:07:00 CST in its own systemd unit for the missing cells (a cell that has a file is never recomputed) and ended at 20:56:32 CST with 276 cell files, complete yes, error files 0, passes 1 (status).
- **Code.** The three code files the run loaded (`par_rc_moment.py`, `par_rc_moment_io.py`, `par_rc_moment_run.py`) have one set of git blobs in all 276 cell files (6c4d7d834e7b, 9a7f29eaf07b, 1d91ce138b4e; T0). 12 cell files, the smoke cells of s998000 and s998001, were written before the driver was committed and list it as uncommitted (`receipts.code.dirty`); their blobs are the same. The restart used the driver at commit fd06e7fc (status). The core was committed in 9c2b8799 and amended in 6f715270 (notes A3.3 and A3.4), the loader stage in 5622b236 and 8100c1ec (note A3.5).
- **The scoring.** `pipeline/eval/par_rc_moment_score.py` and its tests `pipeline/tests/test_par_rc_moment_score.py` (commit 174b59bd; 31 tests on a made-up study, no real file read); results in `results/par_recon/r3/` (commit e6469b44): `items.csv`, `views.csv`, `loco.csv`, `cells.csv`, `tables.md`, `gates.json`, `inputs.json`. Contexts: C1 = gt masks, rung B (primary); C2 = sam masks (the chain's), rung B; C3 = gt masks, rung NP. 95 arms are scored in C1, 95 in C2 and 89 in C3 (PF_lev and P_rho_f, also at the fixed pairs, are not defined at rung NP; T0). The bootstrap is 10000 resamples over categories, seed 20261206 (stage 1's `Boot`); kappa, delta and the operator pair p* are fitted leave-one-category-out, once per held-out category, and are not refitted inside a resample. The inputs (MAIN's item rows at commit 505ec6de, stage 2a's `items.csv`, the cell files) and their sha256 are recorded in `inputs.json`.
- **Limits.** DEV items only: 46 items in 21 categories, one item per scene, simulated sensing with two sensor models. The plate or bowl status of the 46 scenes is not in the inputs of this stage (the same caveat as `docs/RECON_ANATOMY.md`); every figure in this section is over all 46 items, with no plate or bowl split.

Gates of the scoring (`gates.json`; `all_pass` is true). G2, the analytic shapes (G2a) and the closed loop at food size (G2b), was run before any data and is not in `gates.json`; it is defined in the notes A3.3 to A3.5, which are not repeated here, and T1 below marks the operator pairs a and b as admissible and c and d as not. The column "from" names the source row (T0 is the receipts table of `tables.md`) or the block of `gates.json`.

| gate | what it checks | result | from |
|---|---|---|---|
| G1 | S_raw, S_ext and S_fuse recomputed from the local copy against MAIN's committed rows within 1e-6 mL; the leak flags of the cell files | identity.ok 276 of 276; largest identity difference 4.883e-08 mL; leak flags 276 of 276 ok | T0: identity.ok; T0: largest identity difference; T0: leak flags |
| G3 | the reference arms of MAIN's rows reproduce table 3.3 of docs/S3D_EASY.md | 20 rows; 180 point values compared, 0 mismatching; 200 interval values compared, 0 mismatching | gates.json: G3 |
| G4 (i) | noise in place of the true volumes leaves every arm that is not PO, kappa-fitted or repaired unchanged to the last bit | 105 arms compared, 105 unchanged; changed, as they must: PO_rho, PO_rho_d, P_envk, P_envk_d, P_rho_d in C1 | gates.json: G4 |
| G4 (ii) | replacing the truth of one category leaves its own kappa, delta and chosen pair unchanged | 21 categories, 42 plants; own constants moved: none; the kappa of other categories moved 31499 times, delta 3726 times, the chosen pair of other categories 0 times | gates.json: G4 |
| G5 | a second complete run in a separate process gives byte-identical files | items.csv, views.csv, loco.csv, cells.csv and tables.md identical | gates.json: G5 |
| blend form | MAIN's blend row recomputed from its plane and carve rows with weight 0.75 | largest difference 8.387986838442885e-08 mL over 368 rows (tolerance 1e-06 mL) | gates.json: blend_form |
| code state | the code blobs of the cell files | one set of blobs in 276 cells; 12 cells with dirty code | gates.json: code_state |

### 1.2 The tables

Copied from `results/par_recon/r3/tables.md` as printed, with the heading level lowered by one: the legend of that file, T1 (the four-pair table and the two lines on the chosen pairs), T2 (C1, the primary context) with its step pairs, T3 (C2) and T4 (C3) with their step pairs, T6 (T6a and T6b), T7 for the three contexts with their step pairs, and T9. T0, T5 and T8 are described, not copied.

#### How to read the tables

- Units: volumes in mL, errors in percent of the true volume, scores in percent (the larger of the two sensors' medians of the absolute percentage error), differences in percentage points; ip = iphone_v2, v3b = lidar_v3b.
- Intervals: 95 % percentile intervals of a bootstrap over categories (10000 resamples, seed 20261206, stage 1's `Boot`; the same draws for every arm of a context). Constants fitted leave-one-category-out (kappa, delta, p*) are fitted once and not refitted inside a resample (R4).
- A paired difference is score(arm) minus score(reference) on the same rows and the same draws; negative = the arm has the lower error. Words (R9): better = the interval is entirely below 0; worse = entirely above 0; no difference = it includes 0.
- Contexts: C1 = gt masks, rung B (primary); C2 = sam masks (the chain's), rung B; C3 = gt masks, rung NP (the v3b cell is a copy of the ip cell). One item per scene; both sensors are scored on the same scenes. Rows of a context = the cells that have a file.
- An arm name without a pair suffix is the arm at p*(category of the item) (R3); `@a`..`@d` = a fixed operator pair (a TOP-BMAX, b VIS-BMAX, c VIS-MAX, d VIS-MEAN; a and b are the admissible pairs); `_d` = repaired by delta (A3.1); `ref:` arms are MAIN's rows unchanged.
- Arm definitions: P_env = V_env of the scan; P_envk = kappa x P_env; P_rho0 = P_env x median over views of rho (mesh as SAM 3D rotates it); P_rho = P_env x median over views of rho (levelled, largest resting facet); PO_rho = P_env x true volume / V_env(true shape); P_ext, P_ext3 = median over views of the extent-matched volumes (D5); PB075 = log-blend of P_rho (weight 0.75) with the carve volume; PF* = fusion variants (D7).
- Missing arms (R2) and the views rule are in T0.

**T0, not copied** (`results/par_recon/r3/tables.md`, section T0 receipts). It holds the receipts of the run (cell files found, items per context, usable views, identity and leak flags, code blobs, seconds, libraries, bootstrap), the arms without a value per context, the delta table (mm; median and range over the held-out categories per sensor, rung and mask source) and the kappa table (per context, sensor and pair). Numbers from it are quoted in 1.1 and 1.3.

#### T1 operator choice (C1: gt masks, rung B, all items of both sensors; PO_rho and P_rho at every FIXED pair)

| pair | operator | admissible | PO_rho median ip | median v3b | PO_rho score [95 %] | P_rho median ip | median v3b | P_rho score [95 %] |
|---|---|---|---|---|---|---|---|---|
| a | TOP-BMAX | yes | 3.2 | 4.6 | 4.6 [3.0, 7.4] | 10.5 | 6.8 | 10.5 [6.2, 14.5] |
| b | VIS-BMAX | yes | 3.2 | 4.7 | 4.7 [3.0, 7.3] | 10.6 | 7.0 | 10.6 [7.0, 14.6] |
| c | VIS-MAX | no | 7.4 | 5.9 | 7.4 [6.6, 9.8] | 10.6 | 6.8 | 10.6 [6.9, 14.1] |
| d | VIS-MEAN | no | 33.1 | 31.1 | 33.1 [26.6, 41.9] | 10.6 | 7.1 | 10.6 [6.1, 17.6] |

Held-out categories that chose pair a: 21; pair b: 0 (of 21; `choose_pair`, admissible pairs a, b, 0.3-point rule, PO_rho of the other categories, gt masks, rung B, score = the larger of the two sensors' medians).

PO_rho at the chosen pairs (C1): median ip 3.2, median v3b 4.6, score 4.6 [3.0, 7.4].

The 21-row list of T1 (held-out category, items per sensor, chosen pair, and the PO_rho score of the other categories at pairs a and b) is in `tables.md` and is not copied.

#### T2 the ladder, C1 = gt masks, rung B (primary) (declared expectations and inside / outside (R10) in the last two columns)

| arm | n ip / v3b | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | minus blend [95 %] | minus plane closing [95 %] | minus S_ext [95 %] | minus S_fuse [95 %] | declared | inside / outside |
|---|---|---|---|---|---|---|---|---|---|---|---|
| plane closing | 46 / 46 | 7.7 [3.1, 12.1] | 5.8 [3.1, 8.9] | 7.7 [4.1, 12.1] | 0.7 / -0.1 | 0.7 [-3.3, 2.5] no difference | - | -12.7 [-25.0, -2.0] better | -14.4 [-26.7, -3.2] better |  |  |
| blend BL/w0.75 | 46 / 46 | 7.0 [4.4, 14.8] | 6.0 [4.4, 9.9] | 7.0 [4.9, 14.8] | 3.6 / 2.3 | - | -0.7 [-2.5, 3.3] no difference | -13.4 [-24.6, -2.0] better | -15.1 [-26.5, -3.8] better |  |  |
| carve | 46 / 46 | 16.5 [10.9, 23.5] | 12.8 [10.5, 16.3] | 16.5 [10.9, 23.5] | 12.9 / 10.7 | 9.5 [4.9, 12.2] worse | 8.8 [3.8, 13.2] worse | -3.9 [-17.2, 7.4] no difference | -5.6 [-19.0, 6.0] no difference |  |  |
| S_raw | 46 / 46 | 15.5 [10.8, 31.6] | 15.5 [10.8, 31.6] | 15.5 [10.8, 31.6] | 8.3 / 8.3 | 8.6 [-0.3, 25.2] no difference | 7.9 [1.1, 25.3] worse | -4.8 [-13.8, 6.1] no difference | -6.5 [-17.0, 8.3] no difference |  |  |
| S_ext | 46 / 46 | 12.6 [5.5, 24.8] | 20.4 [10.0, 32.0] | 20.4 [10.0, 32.0] | -9.7 / -20.4 | 13.4 [2.0, 24.6] worse | 12.7 [2.0, 25.0] worse | - | -1.6 [-10.4, 8.4] no difference |  |  |
| S_fuse | 46 / 46 | 14.1 [9.3, 23.4] | 22.0 [11.3, 32.6] | 22.0 [11.3, 32.6] | -10.9 / -21.8 | 15.1 [3.8, 26.5] worse | 14.4 [3.2, 26.7] worse | 1.6 [-8.4, 10.4] no difference | - |  |  |
| S_hid | 46 / 46 | 7.2 [3.9, 11.3] | 6.7 [4.8, 11.4] | 7.2 [5.9, 11.4] | 0.7 / -4.3 | 0.2 [-6.4, 4.6] no difference | -0.5 [-4.4, 4.5] no difference | -13.2 [-22.6, -3.5] better | -14.8 [-24.7, -3.5] better |  |  |
| O_ext | 46 / 46 | 12.8 [7.7, 16.5] | 19.8 [17.1, 31.2] | 19.8 [17.1, 31.2] | -12.8 / -19.8 | 12.8 [6.9, 23.8] worse | 12.1 [7.9, 23.6] worse | -0.6 [-8.1, 9.2] no difference | -2.3 [-10.7, 8.7] no difference |  |  |
| stock/stock | 46 / 46 | 16.1 [10.7, 22.7] | 12.3 [10.4, 16.1] | 16.1 [10.9, 22.7] | 12.7 / 10.5 | 9.1 [4.4, 11.3] worse | 8.4 [3.5, 12.1] worse | -4.3 [-17.5, 6.5] no difference | -6.0 [-19.6, 5.0] no difference |  |  |
| S_mid | 46 / 46 | 10.4 [6.9, 14.1] | 10.2 [7.6, 13.0] | 10.4 [8.6, 14.3] | 6.3 / 2.7 | 3.5 [-2.3, 7.3] no difference | 2.8 [-1.0, 7.5] no difference | -10.0 [-20.7, 1.3] no difference | -11.6 [-22.2, 1.3] no difference |  |  |
| P_env | 46 / 46 | 41.6 [35.3, 51.7] | 36.6 [32.8, 39.7] | 41.6 [35.3, 51.7] | 41.6 / 36.6 | 34.6 [27.9, 40.3] worse | 33.9 [27.6, 40.8] worse | 21.2 [8.6, 33.7] worse | 19.6 [8.1, 31.8] worse |  |  |
| P_envk | 46 / 46 | 7.4 [5.9, 10.7] | 4.9 [2.7, 9.3] | 7.4 [5.9, 10.7] | 0.2 / 0.0 | 0.4 [-5.5, 2.0] no difference | -0.3 [-3.7, 2.7] no difference | -13.0 [-24.1, -2.6] better | -14.7 [-25.8, -4.0] better | 8.0 to 12.0 | outside |
| P_rho0 | 46 / 46 | 7.8 [4.4, 15.6] | 11.3 [8.2, 18.7] | 11.3 [8.2, 18.7] | -7.7 / -10.9 | 4.3 [-4.0, 12.0] no difference | 3.6 [-1.6, 12.2] no difference | -9.1 [-15.6, -0.8] better | -10.8 [-17.6, -0.9] better | 9.0 to 16.0 | inside |
| P_rho | 46 / 46 | 10.5 [6.2, 12.8] | 6.8 [3.9, 14.5] | 10.5 [6.2, 14.5] | 1.5 / -1.9 | 3.5 [-3.5, 7.0] no difference | 2.8 [-1.4, 7.2] no difference | -9.9 [-19.4, -0.1] better | -11.6 [-21.1, -1.9] better | 6.0 to 11.0 | inside |
| PO_rho | 46 / 46 | 3.2 [2.0, 4.3] | 4.6 [2.5, 7.4] | 4.6 [3.0, 7.4] | -0.6 / -4.6 | -2.4 [-9.9, 0.6] no difference | -3.1 [-7.8, 0.8] no difference | -15.8 [-25.2, -6.6] better | -17.5 [-27.5, -7.5] better | 4.0 to 8.0 | inside |
| P_ext | 46 / 46 | 16.2 [12.5, 23.8] | 17.9 [12.0, 29.6] | 17.9 [13.5, 32.5] | 15.0 / 1.4 | 11.0 [3.8, 21.4] worse | 10.3 [5.1, 22.4] worse | -2.5 [-13.2, 13.3] no difference | -4.1 [-13.7, 8.6] no difference | 10.0 to 16.0 | outside |
| P_ext3 | 46 / 46 | 10.6 [6.2, 14.9] | 11.5 [6.5, 16.7] | 11.5 [8.4, 16.7] | 6.0 / 1.0 | 4.6 [-2.1, 9.2] no difference | 3.9 [-0.5, 9.9] no difference | -8.9 [-18.1, 1.7] no difference | -10.5 [-19.9, -0.4] better |  |  |
| PB075 | 46 / 46 | 9.5 [5.1, 14.5] | 5.9 [4.1, 13.1] | 9.5 [5.1, 16.3] | 4.5 / 1.7 | 2.5 [-2.0, 5.4] no difference | 1.8 [-2.1, 5.9] no difference | -10.9 [-21.1, -0.6] better | -12.5 [-22.9, -2.5] better | close to P_rho (within 1.0 point) | inside |
| P_env_d | 46 / 46 | 43.7 [36.6, 54.8] | 45.3 [41.7, 51.7] | 45.3 [41.7, 54.8] | 43.7 / 45.3 | 38.3 [33.4, 42.9] worse | 37.6 [33.6, 43.4] worse | 24.9 [13.6, 36.5] worse | 23.3 [11.6, 35.0] worse |  |  |
| P_envk_d | 46 / 46 | 7.7 [7.0, 10.9] | 5.1 [3.5, 7.7] | 7.7 [7.0, 10.9] | -0.1 / 0.5 | 0.7 [-5.6, 2.8] no difference | 0.0 [-3.5, 3.3] no difference | -12.7 [-24.0, -2.0] better | -14.4 [-25.0, -3.1] better |  |  |
| P_rho_d | 46 / 46 | 12.6 [6.4, 13.9] | 11.1 [6.3, 14.3] | 12.6 [8.1, 14.4] | 2.6 / 3.9 | 5.6 [-1.7, 7.8] no difference | 4.9 [-0.5, 8.6] no difference | -7.8 [-18.4, 1.2] no difference | -9.5 [-19.9, 0.3] no difference | 5.0 to 9.0 | outside |
| PO_rho_d | 46 / 46 | 3.7 [2.6, 5.6] | 5.0 [3.9, 6.8] | 5.0 [3.9, 6.8] | 0.6 / 1.4 | -2.0 [-9.8, 0.0] no difference | -2.7 [-7.2, 0.9] no difference | -15.4 [-25.7, -5.8] better | -17.1 [-27.5, -6.7] better | 3.0 to 6.0 | inside |
| PB075_d | 46 / 46 | 9.8 [5.3, 16.6] | 10.0 [6.9, 15.7] | 10.0 [6.9, 16.6] | 5.3 / 6.6 | 3.0 [-0.4, 7.5] no difference | 2.3 [-0.6, 7.7] no difference | -10.4 [-20.1, 0.5] no difference | -12.1 [-21.9, -1.7] better |  |  |
| P_ext_d | 46 / 46 | 17.4 [14.2, 27.7] | 24.4 [11.8, 33.3] | 24.4 [14.7, 33.3] | 16.7 / 10.4 | 17.5 [5.5, 25.0] worse | 16.8 [6.3, 25.4] worse | 4.0 [-11.1, 18.4] no difference | 2.4 [-11.1, 15.1] no difference |  |  |

T2 step pairs (C1; score difference, points):

| step pair (score difference, points) | difference [95 %] | word |
|---|---|---|
| P_rho minus P_rho0 | -0.8 [-6.8, 2.9] | no difference |
| P_rho minus P_envk | 3.1 [-0.5, 7.4] | no difference |
| P_rho minus PO_rho | 5.9 [3.0, 9.1] | worse |
| P_ext minus S_ext | -2.5 [-13.2, 13.3] | no difference |
| P_rho_d minus P_rho | 2.1 [-1.7, 3.2] | no difference |
| PO_rho_d minus PO_rho | 0.4 [-2.3, 2.1] | no difference |
| PB075 minus blend BL/w0.75 | 2.5 [-2.0, 5.4] | no difference |
| PB075_d minus blend BL/w0.75 | 3.0 [-0.4, 7.5] | no difference |

#### T3 the ladder, C2 = sam masks (the chain's), rung B (declared expectations are for C1 (and PO_rho 2 to 4 at C3); none shown)

| arm | n ip / v3b | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | minus blend [95 %] | minus plane closing [95 %] | minus S_ext [95 %] | minus S_fuse [95 %] |
|---|---|---|---|---|---|---|---|---|---|
| plane closing | 46 / 46 | 7.9 [3.5, 13.4] | 5.6 [3.3, 11.8] | 7.9 [3.8, 13.4] | -0.2 / 0.4 | -0.2 [-3.7, 2.5] no difference | - | -12.0 [-23.6, -2.1] better | -10.1 [-21.1, -2.3] better |
| blend BL/w0.75 | 46 / 46 | 8.1 [5.2, 15.4] | 5.7 [4.9, 9.3] | 8.1 [5.4, 15.4] | 3.0 / 3.2 | - | 0.2 [-2.5, 3.7] no difference | -11.9 [-23.1, -2.5] better | -9.9 [-20.5, -1.8] better |
| carve | 46 / 46 | 18.6 [11.2, 25.9] | 15.4 [10.5, 19.1] | 18.6 [12.4, 25.9] | 13.6 / 10.5 | 10.5 [4.9, 14.1] worse | 10.7 [4.0, 15.8] worse | -1.3 [-12.2, 7.2] no difference | 0.6 [-9.4, 7.7] no difference |
| S_raw | 46 / 46 | 15.2 [9.0, 31.2] | 15.2 [9.0, 31.2] | 15.2 [9.0, 31.2] | 8.1 / 8.1 | 7.2 [-3.0, 23.3] no difference | 7.3 [-1.6, 23.6] no difference | -4.7 [-12.1, 8.3] no difference | -2.8 [-11.0, 10.4] no difference |
| S_ext | 46 / 46 | 12.3 [6.5, 21.7] | 19.9 [11.4, 30.0] | 19.9 [11.9, 30.0] | -9.9 / -19.9 | 11.9 [2.5, 23.1] worse | 12.0 [2.1, 23.6] worse | - | 1.9 [-5.4, 8.5] no difference |
| S_fuse | 46 / 46 | 10.6 [6.9, 18.4] | 18.0 [11.9, 28.0] | 18.0 [11.9, 28.0] | -7.1 / -18.0 | 9.9 [1.8, 20.5] worse | 10.1 [2.3, 21.1] worse | -1.9 [-8.5, 5.4] no difference | - |
| S_hid | 46 / 46 | 8.7 [6.4, 12.6] | 7.6 [6.9, 10.7] | 8.7 [7.0, 12.6] | 1.3 / -5.2 | 0.7 [-6.0, 5.5] no difference | 0.8 [-4.4, 6.0] no difference | -11.2 [-18.5, -4.2] better | -9.3 [-17.3, -3.0] better |
| O_ext | 46 / 46 | 13.7 [8.8, 16.6] | 20.4 [16.7, 31.3] | 20.4 [16.7, 31.3] | -13.7 / -20.4 | 12.3 [5.7, 23.3] worse | 12.5 [6.4, 23.3] worse | 0.4 [-5.9, 10.7] no difference | 2.3 [-4.9, 12.0] no difference |
| stock/stock | 46 / 46 | 18.2 [10.9, 23.9] | 13.6 [10.4, 18.8] | 18.2 [11.2, 23.9] | 12.5 / 10.4 | 10.1 [4.1, 12.8] worse | 10.3 [3.2, 14.3] worse | -1.7 [-13.2, 6.5] no difference | 0.2 [-10.0, 6.2] no difference |
| S_mid | 46 / 46 | 11.7 [9.4, 14.3] | 8.9 [6.5, 13.7] | 11.7 [9.5, 14.5] | 9.0 / 3.8 | 3.7 [-3.0, 6.6] no difference | 3.8 [-1.3, 7.3] no difference | -8.2 [-18.7, 0.0] no difference | -6.3 [-16.3, -0.1] better |
| P_env | 46 / 46 | 41.1 [34.1, 51.6] | 36.4 [32.1, 41.4] | 41.1 [35.5, 51.6] | 40.7 / 36.3 | 33.0 [26.0, 41.3] worse | 33.2 [25.9, 42.7] worse | 21.1 [11.1, 32.9] worse | 23.0 [13.3, 34.2] worse |
| P_envk | 46 / 46 | 7.7 [6.3, 11.0] | 5.7 [3.7, 10.2] | 7.7 [6.3, 11.0] | -0.2 / -0.1 | -0.4 [-6.0, 2.6] no difference | -0.2 [-4.4, 3.2] no difference | -12.2 [-21.5, -3.6] better | -10.3 [-20.1, -4.1] better |
| P_rho0 | 46 / 46 | 8.1 [4.5, 13.2] | 11.0 [9.1, 16.6] | 11.0 [9.1, 16.6] | -7.0 / -11.0 | 2.9 [-4.5, 10.2] no difference | 3.1 [-2.1, 11.0] no difference | -9.0 [-14.7, -2.3] better | -7.0 [-13.5, 0.2] no difference |
| P_rho | 46 / 46 | 9.2 [7.5, 13.5] | 6.8 [3.4, 11.4] | 9.2 [7.5, 13.6] | 1.4 / -1.2 | 1.1 [-5.3, 5.7] no difference | 1.3 [-3.6, 6.2] no difference | -10.7 [-18.9, -1.7] better | -8.8 [-16.2, -3.6] better |
| PO_rho | 46 / 46 | 3.5 [2.6, 4.6] | 4.1 [2.4, 7.9] | 4.1 [2.9, 7.9] | -1.4 / -3.8 | -4.0 [-10.6, 0.7] no difference | -3.8 [-8.9, 1.2] no difference | -15.8 [-23.1, -7.7] better | -13.9 [-21.4, -8.2] better |
| P_ext | 46 / 46 | 19.3 [11.9, 28.0] | 16.9 [6.7, 25.3] | 19.3 [12.6, 29.0] | 13.3 / 0.9 | 11.2 [2.7, 19.6] worse | 11.4 [3.0, 20.3] worse | -0.7 [-11.8, 13.2] no difference | 1.3 [-7.9, 11.8] no difference |
| P_ext3 | 46 / 46 | 10.4 [6.2, 16.9] | 12.3 [7.1, 16.1] | 12.3 [7.3, 17.5] | 4.6 / 1.9 | 4.2 [-2.3, 9.0] no difference | 4.4 [-1.4, 9.4] no difference | -7.6 [-16.6, 0.9] no difference | -5.7 [-13.7, 0.4] no difference |
| PB075 | 46 / 46 | 9.9 [6.0, 15.8] | 6.3 [4.5, 12.8] | 9.9 [6.0, 15.8] | 4.2 / 2.6 | 1.9 [-3.5, 5.1] no difference | 2.0 [-3.1, 7.0] no difference | -10.0 [-19.5, -1.5] better | -8.1 [-16.5, -2.2] better |
| P_env_d | 46 / 46 | 43.0 [35.8, 54.2] | 45.8 [41.9, 53.4] | 45.8 [41.9, 54.8] | 42.6 / 45.2 | 37.8 [31.9, 44.8] worse | 38.0 [32.6, 45.6] worse | 25.9 [15.4, 36.2] worse | 27.8 [18.3, 37.2] worse |
| P_envk_d | 46 / 46 | 8.4 [7.1, 10.1] | 5.6 [3.8, 9.5] | 8.4 [7.1, 10.7] | -0.4 / 0.0 | 0.3 [-6.2, 2.9] no difference | 0.5 [-4.1, 3.7] no difference | -11.6 [-21.6, -2.9] better | -9.7 [-19.3, -3.7] better |
| P_rho_d | 46 / 46 | 11.5 [8.2, 14.2] | 10.8 [7.1, 14.1] | 11.5 [8.5, 14.3] | 2.0 / 5.8 | 3.5 [-3.4, 7.3] no difference | 3.6 [-1.9, 7.9] no difference | -8.4 [-17.2, -0.4] better | -6.5 [-14.7, -2.3] better |
| PO_rho_d | 46 / 46 | 3.8 [3.0, 6.0] | 5.4 [3.7, 6.8] | 5.4 [3.7, 6.8] | -0.2 / 2.5 | -2.7 [-10.3, 0.5] no difference | -2.5 [-8.3, 1.9] no difference | -14.5 [-24.0, -6.7] better | -12.6 [-22.3, -7.3] better |
| PB075_d | 46 / 46 | 10.4 [5.5, 16.7] | 9.4 [7.7, 13.6] | 10.4 [7.9, 16.7] | 5.2 / 7.7 | 2.3 [-1.6, 6.3] no difference | 2.5 [-1.9, 7.8] no difference | -9.6 [-19.4, -0.2] better | -7.6 [-15.9, -1.0] better |
| P_ext_d | 46 / 46 | 20.7 [11.0, 30.9] | 25.7 [10.9, 31.4] | 25.7 [14.4, 32.4] | 14.8 / 10.0 | 17.7 [5.9, 23.0] worse | 17.8 [5.3, 24.0] worse | 5.8 [-6.4, 16.3] no difference | 7.7 [-2.9, 15.0] no difference |

T3 step pairs (C2; score difference, points):

| step pair (score difference, points) | difference [95 %] | word |
|---|---|---|
| P_rho minus P_rho0 | -1.8 [-6.6, 2.8] | no difference |
| P_rho minus P_envk | 1.5 [-1.1, 5.6] | no difference |
| P_rho minus PO_rho | 5.1 [2.9, 8.1] | worse |
| P_ext minus S_ext | -0.7 [-11.8, 13.2] | no difference |
| P_rho_d minus P_rho | 2.3 [-0.6, 3.7] | no difference |
| PO_rho_d minus PO_rho | 1.3 [-2.2, 2.8] | no difference |
| PB075 minus blend BL/w0.75 | 1.9 [-3.5, 5.1] | no difference |
| PB075_d minus blend BL/w0.75 | 2.3 [-1.6, 6.3] | no difference |

#### T4 the ladder, C3 = gt masks, rung NP (the v3b cell is a copy of the ip cell) (declared expectations and inside / outside (R10) in the last two columns)

| arm | n ip / v3b | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | minus blend [95 %] | minus plane closing [95 %] | minus S_ext [95 %] | minus S_fuse [95 %] | declared | inside / outside |
|---|---|---|---|---|---|---|---|---|---|---|---|
| plane closing | 46 / 46 | 5.7 [3.3, 8.8] | 5.7 [3.3, 8.8] | 5.7 [3.3, 8.8] | 0.4 / 0.4 | 0.9 [-1.3, 2.6] no difference | - | -5.2 [-16.4, 0.4] no difference | -4.8 [-16.1, 0.3] no difference |  |  |
| blend BL/w0.75 | 46 / 46 | 4.7 [2.9, 9.5] | 4.7 [2.9, 9.5] | 4.7 [2.9, 9.5] | 2.7 / 2.7 | - | -0.9 [-2.6, 1.3] no difference | -6.1 [-17.4, -0.4] better | -5.7 [-17.8, -1.0] better |  |  |
| carve | 46 / 46 | 9.4 [6.7, 17.4] | 9.4 [6.7, 17.4] | 9.4 [6.7, 17.4] | 9.2 / 9.2 | 4.7 [1.8, 7.9] worse | 3.8 [0.0, 8.6] worse | -1.5 [-12.5, 6.5] no difference | -1.0 [-12.8, 5.7] no difference |  |  |
| S_raw | 46 / 46 | 15.5 [10.8, 31.6] | 15.5 [10.8, 31.6] | 15.5 [10.8, 31.6] | 8.3 / 8.3 | 10.8 [5.7, 26.9] worse | 9.9 [4.2, 26.3] worse | 4.7 [-3.7, 16.1] no difference | 5.1 [-7.6, 21.0] no difference |  |  |
| S_ext | 46 / 46 | 10.9 [6.4, 21.7] | 10.9 [6.4, 21.7] | 10.9 [6.4, 21.7] | -8.8 / -8.8 | 6.1 [0.4, 17.4] worse | 5.2 [-0.4, 16.4] no difference | - | 0.5 [-9.1, 8.2] no difference |  |  |
| S_fuse | 46 / 46 | 10.4 [7.1, 22.6] | 10.4 [7.1, 22.6] | 10.4 [7.1, 22.6] | -6.6 / -6.6 | 5.7 [1.0, 17.8] worse | 4.8 [-0.3, 16.1] no difference | -0.5 [-8.2, 9.1] no difference | - |  |  |
| S_hid | 46 / 46 | 6.3 [4.5, 8.8] | 6.3 [4.5, 8.8] | 6.3 [4.5, 8.8] | -0.6 / -0.6 | 1.5 [-2.8, 4.6] no difference | 0.6 [-2.6, 4.6] no difference | -4.6 [-15.1, 1.0] no difference | -4.2 [-15.6, 0.7] no difference |  |  |
| O_ext | 46 / 46 | 10.0 [8.0, 14.0] | 10.0 [8.0, 14.0] | 10.0 [8.0, 14.0] | -10.0 / -10.0 | 5.2 [1.4, 8.9] worse | 4.3 [1.3, 8.0] worse | -0.9 [-11.0, 4.0] no difference | -0.4 [-11.7, 5.0] no difference |  |  |
| stock/stock | 46 / 46 | 9.4 [6.7, 17.4] | 9.4 [6.7, 17.4] | 9.4 [6.7, 17.4] | 9.2 / 9.2 | 4.7 [1.8, 7.9] worse | 3.8 [0.0, 8.6] worse | -1.5 [-12.5, 6.5] no difference | -1.0 [-12.8, 5.7] no difference |  |  |
| S_mid | 46 / 46 | 10.3 [8.6, 14.1] | 10.3 [8.6, 14.1] | 10.3 [8.6, 14.1] | 9.8 / 9.8 | 5.6 [1.5, 9.7] worse | 4.7 [1.1, 9.4] worse | -0.6 [-12.7, 6.1] no difference | -0.1 [-13.8, 6.3] no difference |  |  |
| P_env | 46 / 46 | 44.8 [38.6, 61.1] | 44.8 [38.6, 61.1] | 44.8 [38.6, 61.1] | 44.8 / 44.8 | 40.1 [34.0, 56.2] worse | 39.2 [33.4, 55.3] worse | 33.9 [23.2, 48.3] worse | 34.4 [22.9, 48.8] worse |  |  |
| P_envk | 46 / 46 | 10.4 [6.9, 14.6] | 10.4 [6.9, 14.6] | 10.4 [6.9, 14.6] | -0.6 / -0.6 | 5.7 [0.9, 9.1] worse | 4.7 [0.0, 8.0] worse | -0.5 [-10.7, 4.5] no difference | 0.0 [-11.5, 4.5] no difference |  |  |
| P_rho0 | 46 / 46 | 6.4 [4.7, 13.0] | 6.4 [4.7, 13.0] | 6.4 [4.7, 13.0] | -5.7 / -5.7 | 1.7 [-3.6, 8.2] no difference | 0.8 [-3.1, 7.4] no difference | -4.4 [-10.6, -0.6] better | -4.0 [-14.0, 0.2] no difference |  |  |
| P_rho | 46 / 46 | 7.1 [4.5, 12.5] | 7.1 [4.5, 12.5] | 7.1 [4.5, 12.5] | 2.9 / 2.9 | 2.4 [-0.4, 7.4] no difference | 1.5 [-1.4, 6.4] no difference | -3.8 [-14.3, 2.1] no difference | -3.3 [-15.6, 2.8] no difference |  |  |
| PO_rho | 46 / 46 | 1.8 [1.3, 2.6] | 1.8 [1.3, 2.6] | 1.8 [1.3, 2.6] | -0.6 / -0.6 | -3.0 [-7.8, -1.4] better | -3.9 [-7.1, -1.4] better | -9.1 [-19.5, -4.8] better | -8.7 [-20.3, -5.3] better | 2.0 to 4.0 | outside |
| P_ext | 46 / 46 | 17.3 [10.5, 29.7] | 17.3 [10.5, 29.7] | 17.3 [10.5, 29.7] | 16.9 / 16.9 | 12.6 [5.6, 23.6] worse | 11.7 [5.4, 23.1] worse | 6.5 [-5.2, 19.2] no difference | 6.9 [-3.0, 17.7] no difference |  |  |
| P_ext3 | 46 / 46 | 9.9 [3.4, 15.1] | 9.9 [3.4, 15.1] | 9.9 [3.4, 15.1] | 6.5 / 6.5 | 5.2 [-0.8, 9.6] no difference | 4.3 [-1.6, 8.9] no difference | -0.9 [-13.3, 4.5] no difference | -0.5 [-12.8, 5.2] no difference |  |  |
| PB075 | 46 / 46 | 5.1 [2.6, 11.9] | 5.1 [2.6, 11.9] | 5.1 [2.6, 11.9] | 3.1 / 3.1 | 0.3 [-2.2, 5.8] no difference | -0.6 [-4.0, 5.2] no difference | -5.8 [-16.4, 1.7] no difference | -5.4 [-17.8, 2.7] no difference |  |  |
| P_env_d | 46 / 46 | 46.0 [38.8, 62.3] | 46.0 [38.8, 62.3] | 46.0 [38.8, 62.3] | 46.0 / 46.0 | 41.3 [34.3, 57.4] worse | 40.3 [33.8, 56.4] worse | 35.1 [23.7, 49.6] worse | 35.6 [23.4, 49.8] worse |  |  |
| P_envk_d | 46 / 46 | 10.2 [7.0, 14.4] | 10.2 [7.0, 14.4] | 10.2 [7.0, 14.4] | -0.4 / -0.4 | 5.4 [1.0, 9.2] worse | 4.5 [0.1, 8.1] worse | -0.7 [-10.5, 4.6] no difference | -0.2 [-11.4, 4.6] no difference |  |  |
| P_rho_d | 46 / 46 | 7.7 [4.3, 12.7] | 7.7 [4.3, 12.7] | 7.7 [4.3, 12.7] | 3.2 / 3.2 | 3.0 [-0.4, 7.7] no difference | 2.1 [-1.4, 6.4] no difference | -3.2 [-14.1, 2.2] no difference | -2.7 [-15.0, 3.0] no difference |  |  |
| PO_rho_d | 46 / 46 | 1.6 [1.1, 2.8] | 1.6 [1.1, 2.8] | 1.6 [1.1, 2.8] | 0.0 / 0.0 | -3.2 [-8.1, -1.5] better | -4.1 [-7.2, -1.5] better | -9.3 [-19.6, -4.9] better | -8.8 [-20.5, -5.4] better |  |  |
| PB075_d | 46 / 46 | 5.3 [2.9, 11.4] | 5.3 [2.9, 11.4] | 5.3 [2.9, 11.4] | 3.4 / 3.4 | 0.6 [-1.9, 6.4] no difference | -0.4 [-3.6, 5.2] no difference | -5.6 [-16.4, 1.8] no difference | -5.1 [-17.7, 3.1] no difference |  |  |
| P_ext_d | 46 / 46 | 19.3 [9.9, 30.2] | 19.3 [9.9, 30.2] | 19.3 [9.9, 30.2] | 18.0 / 18.0 | 14.5 [5.3, 24.6] worse | 13.6 [5.6, 24.1] worse | 8.4 [-4.5, 19.8] no difference | 8.9 [-2.4, 18.5] no difference |  |  |

T4 step pairs (C3; score difference, points):

| step pair (score difference, points) | difference [95 %] | word |
|---|---|---|
| P_rho minus P_rho0 | 0.7 [-5.9, 6.7] | no difference |
| P_rho minus P_envk | -3.3 [-7.7, 4.5] | no difference |
| P_rho minus PO_rho | 5.3 [2.5, 10.8] | worse |
| P_ext minus S_ext | 6.5 [-5.2, 19.2] | no difference |
| P_rho_d minus P_rho | 0.6 [-0.5, 0.9] | no difference |
| PO_rho_d minus PO_rho | -0.2 [-0.5, 0.3] | no difference |
| PB075 minus blend BL/w0.75 | 0.3 [-2.2, 5.8] | no difference |
| PB075_d minus blend BL/w0.75 | 0.6 [-1.9, 6.4] | no difference |

**T5, not copied** (`results/par_recon/r3/tables.md`, section T5 levelling). It holds, for each of the 21 categories at the operator pair p* of the category (C1), the rows, the views, the median angle removed by levelling in degrees, the share of views without a resting facet, and the median absolute percentage error of P_rho0 and of P_rho. Its last line says that MAIN's tilt table is not shown (see 1.8).

#### T6 ratios

T6a per category (C1: gt masks, rung B; pair p* of the category; per sensor the median over the category's items; rho_true = true volume / V_env(true shape; p*); SAM levelled ratio = the median over views of `largest.stats[p*].rho`; implied ratio = plane closing volume / `v_env` of MAIN's plane|stock row)

| category | items per sensor | rho_true ip | rho_true v3b | SAM levelled / rho_true ip | SAM levelled / rho_true v3b | implied ratio ip | implied ratio v3b | implied / rho_true ip | implied / rho_true v3b |
|---|---|---|---|---|---|---|---|---|---|
| apple | 3 | 0.737 | 0.736 | 0.988 | 0.975 | 0.823 | 0.824 | 1.124 | 1.129 |
| asparagus | 2 | 0.447 | 0.456 | 0.935 | 0.897 | 0.782 | 0.817 | 1.774 | 1.812 |
| broccoli | 3 | 0.490 | 0.494 | 1.092 | 1.089 | 0.824 | 0.830 | 1.672 | 1.681 |
| carrot | 1 | 0.681 | 0.683 | 0.918 | 0.899 | 0.818 | 0.826 | 1.201 | 1.210 |
| chicken breast | 3 | 0.631 | 0.632 | 1.141 | 1.135 | 0.857 | 0.864 | 1.354 | 1.385 |
| chicken thighs | 3 | 0.642 | 0.643 | 1.233 | 1.230 | 0.853 | 0.872 | 1.326 | 1.362 |
| cucumber | 2 | 0.726 | 0.729 | 0.957 | 0.952 | 0.831 | 0.834 | 1.145 | 1.146 |
| edamame | 1 | 0.558 | 0.568 | 1.006 | 0.884 | 0.794 | 0.799 | 1.424 | 1.406 |
| green bean | 3 | 0.560 | 0.568 | 1.023 | 1.019 | 0.761 | 0.801 | 1.339 | 1.403 |
| kiwi | 2 | 0.717 | 0.717 | 0.934 | 0.932 | 0.827 | 0.828 | 1.155 | 1.156 |
| lemon | 1 | 0.708 | 0.708 | 0.994 | 0.997 | 0.829 | 0.823 | 1.172 | 1.161 |
| lime | 1 | 0.707 | 0.709 | 0.992 | 0.979 | 0.823 | 0.807 | 1.164 | 1.138 |
| lobster | 1 | 0.559 | 0.559 | 1.203 | 1.204 | 0.867 | 0.892 | 1.551 | 1.596 |
| melons | 2 | 0.732 | 0.732 | 1.125 | 1.106 | 0.818 | 0.817 | 1.117 | 1.115 |
| onion | 2 | 0.615 | 0.616 | 1.271 | 1.252 | 0.838 | 0.831 | 1.396 | 1.378 |
| peach | 2 | 0.690 | 0.691 | 1.029 | 1.022 | 0.822 | 0.824 | 1.193 | 1.194 |
| pork chop | 3 | 0.761 | 0.762 | 1.000 | 1.001 | 0.838 | 0.852 | 1.111 | 1.117 |
| strawberry | 2 | 0.592 | 0.596 | 0.930 | 0.897 | 0.826 | 0.830 | 1.396 | 1.396 |
| sweet potato | 3 | 0.738 | 0.738 | 0.977 | 0.975 | 0.835 | 0.844 | 1.143 | 1.143 |
| tomato slice | 3 | 0.669 | 0.672 | 1.046 | 1.045 | 0.815 | 0.833 | 1.219 | 1.193 |
| yeast bread | 3 | 0.740 | 0.743 | 1.100 | 1.102 | 0.827 | 0.847 | 1.130 | 1.149 |

T6b V_env(scan) / V_env(true shape) at the pair p* of the category, median over the rows of a context and sensor, before the repair (P_env) and after it (P_env_d, A3.1):

| context | rung | mask source | sensor | rows | V_env(scan) / V_env(true), before | after the repair |
|---|---|---|---|---|---|---|
| C1 | B | gt | ip | 46 | 0.994 | 1.006 |
| C1 | B | gt | v3b | 46 | 0.954 | 1.014 |
| C2 | B | sam | ip | 46 | 0.986 | 0.998 |
| C2 | B | sam | v3b | 46 | 0.962 | 1.025 |
| C3 | NP | gt | ip | 46 | 0.994 | 1.000 |
| C3 | NP | gt | v3b | 46 | 0.994 | 1.000 |

#### T7 fusion, C1 = gt masks, rung B (primary)

PF0 = MAIN's S_fuse recomputed (raw voxel count); PF1 = the same fused set with V1; PF_med, PF_maj = median and majority rules, V1; PF_lev, P_rho_f at rung B only (pair p* of the category). P_rho is shown as the comparison arm.

| arm | n ip / v3b | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | minus blend [95 %] | minus plane closing [95 %] | minus S_ext [95 %] | minus S_fuse [95 %] |
|---|---|---|---|---|---|---|---|---|---|
| PF0 | 46 / 46 | 14.1 [9.3, 23.4] | 22.0 [11.3, 32.6] | 22.0 [11.3, 32.6] | -10.9 / -21.8 | 15.1 [3.8, 26.5] worse | 14.4 [3.2, 26.7] worse | 1.6 [-8.4, 10.4] no difference | 0.0 [0.0, 0.0] no difference |
| PF1 | 46 / 46 | 23.9 [15.4, 32.5] | 33.6 [22.3, 42.5] | 33.6 [22.3, 42.5] | -22.6 / -33.6 | 26.6 [15.5, 36.0] worse | 25.9 [15.5, 36.5] worse | 13.2 [3.5, 21.1] worse | 11.5 [7.6, 18.1] worse |
| PF_med | 46 / 46 | 26.7 [18.4, 35.8] | 36.2 [28.5, 44.1] | 36.2 [28.5, 44.1] | -26.7 / -36.2 | 29.2 [20.1, 37.0] worse | 28.5 [19.9, 37.7] worse | 15.8 [7.7, 26.5] worse | 14.2 [9.3, 21.7] worse |
| PF_maj | 46 / 46 | 28.4 [19.8, 36.1] | 37.2 [29.8, 46.9] | 37.2 [29.8, 46.9] | -28.4 / -37.2 | 30.2 [21.1, 38.3] worse | 29.5 [21.2, 38.9] worse | 16.8 [8.7, 28.7] worse | 15.2 [9.8, 23.1] worse |
| PF_lev | 46 / 46 | 9.4 [6.0, 15.1] | 8.8 [4.7, 17.3] | 9.4 [6.0, 17.6] | -1.7 / -4.7 | 2.4 [-5.2, 9.3] no difference | 1.7 [-3.1, 9.6] no difference | -11.0 [-19.0, -0.9] better | -12.6 [-20.3, -2.6] better |
| P_rho_f | 46 / 46 | 11.4 [5.0, 18.5] | 5.8 [4.2, 9.9] | 11.4 [5.0, 18.5] | 5.4 / 2.4 | 4.4 [-1.3, 8.8] no difference | 3.7 [-2.0, 9.5] no difference | -9.0 [-19.0, -0.6] better | -10.7 [-20.5, 0.3] no difference |
| P_rho | 46 / 46 | 10.5 [6.2, 12.8] | 6.8 [3.9, 14.5] | 10.5 [6.2, 14.5] | 1.5 / -1.9 | 3.5 [-3.5, 7.0] no difference | 2.8 [-1.4, 7.2] no difference | -9.9 [-19.4, -0.1] better | -11.6 [-21.1, -1.9] better |

Step pairs (score difference, points; paired on the same rows):

| step pair (score difference, points) | difference [95 %] | word |
|---|---|---|
| PF1 minus PF0 | 11.5 [7.6, 18.1] | worse |
| PF_med minus PF1 | 2.6 [-2.2, 9.7] | no difference |
| PF_maj minus PF1 | 3.6 [-0.7, 10.8] | no difference |
| PF_lev minus P_rho | -1.1 [-3.0, 3.7] | no difference |
| P_rho_f minus P_rho | 0.9 [-4.5, 7.3] | no difference |

Median over the rows of 100 x (PF1 / PF0 - 1): pooled -14.1 %, ip -13.9 %, v3b -14.1 %; declared: 6 to 9 % below, i.e. -9 to -6: outside.

#### T7 fusion, C2 = sam masks (the chain's), rung B

PF0 = MAIN's S_fuse recomputed (raw voxel count); PF1 = the same fused set with V1; PF_med, PF_maj = median and majority rules, V1; PF_lev, P_rho_f at rung B only (pair p* of the category). P_rho is shown as the comparison arm.

| arm | n ip / v3b | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | minus blend [95 %] | minus plane closing [95 %] | minus S_ext [95 %] | minus S_fuse [95 %] |
|---|---|---|---|---|---|---|---|---|---|
| PF0 | 46 / 46 | 10.6 [6.9, 18.4] | 18.0 [11.9, 28.0] | 18.0 [11.9, 28.0] | -7.1 / -18.0 | 9.9 [1.8, 20.5] worse | 10.1 [2.3, 21.1] worse | -1.9 [-8.5, 5.4] no difference | 0.0 [0.0, 0.0] no difference |
| PF1 | 46 / 46 | 21.0 [13.9, 28.1] | 30.5 [22.3, 41.6] | 30.5 [22.3, 41.6] | -21.0 / -30.5 | 22.4 [13.7, 33.0] worse | 22.6 [13.5, 33.2] worse | 10.5 [2.9, 18.5] worse | 12.4 [8.5, 17.6] worse |
| PF_med | 46 / 46 | 23.9 [17.4, 32.2] | 32.9 [24.0, 40.7] | 32.9 [24.0, 40.7] | -23.9 / -32.9 | 24.8 [16.3, 33.9] worse | 25.0 [15.3, 34.6] worse | 13.0 [5.9, 20.5] worse | 14.9 [9.6, 19.3] worse |
| PF_maj | 46 / 46 | 25.4 [18.7, 32.3] | 34.1 [25.1, 42.8] | 34.1 [25.1, 42.9] | -25.4 / -34.1 | 26.0 [17.4, 34.7] worse | 26.2 [16.9, 35.4] worse | 14.1 [6.6, 21.4] worse | 16.0 [11.3, 21.1] worse |
| PF_lev | 46 / 46 | 9.2 [5.7, 12.0] | 8.1 [4.6, 17.1] | 9.2 [5.7, 17.3] | -0.6 / -2.1 | 1.1 [-6.0, 8.7] no difference | 1.3 [-4.6, 9.4] no difference | -10.7 [-18.0, -1.8] better | -8.8 [-14.3, -2.4] better |
| P_rho_f | 46 / 46 | 13.5 [7.1, 20.5] | 8.1 [4.1, 15.2] | 13.5 [7.3, 20.5] | 8.5 / 3.9 | 5.4 [-0.1, 8.1] no difference | 5.6 [-0.3, 9.2] no difference | -6.5 [-16.7, 2.5] no difference | -4.5 [-14.2, 1.9] no difference |
| P_rho | 46 / 46 | 9.2 [7.5, 13.5] | 6.8 [3.4, 11.4] | 9.2 [7.5, 13.6] | 1.4 / -1.2 | 1.1 [-5.3, 5.7] no difference | 1.3 [-3.6, 6.2] no difference | -10.7 [-18.9, -1.7] better | -8.8 [-16.2, -3.6] better |

Step pairs (score difference, points; paired on the same rows):

| step pair (score difference, points) | difference [95 %] | word |
|---|---|---|
| PF1 minus PF0 | 12.4 [8.5, 17.6] | worse |
| PF_med minus PF1 | 2.4 [-0.9, 6.4] | no difference |
| PF_maj minus PF1 | 3.6 [0.2, 7.4] | worse |
| PF_lev minus P_rho | 0.0 [-2.9, 4.6] | no difference |
| P_rho_f minus P_rho | 4.3 [-1.2, 7.9] | no difference |

Median over the rows of 100 x (PF1 / PF0 - 1): pooled -13.6 %, ip -13.4 %, v3b -14.2 %.

#### T7 fusion, C3 = gt masks, rung NP (the v3b cell is a copy of the ip cell)

PF0 = MAIN's S_fuse recomputed (raw voxel count); PF1 = the same fused set with V1; PF_med, PF_maj = median and majority rules, V1; PF_lev, P_rho_f at rung B only (pair p* of the category). P_rho is shown as the comparison arm.

| arm | n ip / v3b | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | minus blend [95 %] | minus plane closing [95 %] | minus S_ext [95 %] | minus S_fuse [95 %] |
|---|---|---|---|---|---|---|---|---|---|
| PF0 | 46 / 46 | 10.4 [7.1, 22.6] | 10.4 [7.1, 22.6] | 10.4 [7.1, 22.6] | -6.6 / -6.6 | 5.7 [1.0, 17.8] worse | 4.8 [-0.3, 16.1] no difference | -0.5 [-8.2, 9.1] no difference | 0.0 [0.0, 0.0] no difference |
| PF1 | 46 / 46 | 21.8 [14.3, 33.8] | 21.8 [14.3, 33.8] | 21.8 [14.3, 33.8] | -20.3 / -20.3 | 17.1 [8.5, 29.1] worse | 16.2 [7.9, 28.7] worse | 11.0 [3.3, 20.6] worse | 11.4 [4.7, 14.2] worse |
| PF_med | 46 / 46 | 23.8 [17.9, 33.1] | 23.8 [17.9, 33.1] | 23.8 [17.9, 33.1] | -23.8 / -23.8 | 19.1 [11.4, 28.1] worse | 18.1 [10.8, 27.3] worse | 12.9 [4.9, 21.0] worse | 13.4 [5.6, 17.1] worse |
| PF_maj | 46 / 46 | 24.3 [18.4, 34.6] | 24.3 [18.4, 34.6] | 24.3 [18.4, 34.6] | -24.3 / -24.3 | 19.5 [11.9, 30.0] worse | 18.6 [11.6, 29.4] worse | 13.4 [5.5, 22.4] worse | 13.8 [6.1, 18.2] worse |
| PF_lev | not defined in this context | - | - | - | - | - | - | - | - |
| P_rho_f | not defined in this context | - | - | - | - | - | - | - | - |
| P_rho | 46 / 46 | 7.1 [4.5, 12.5] | 7.1 [4.5, 12.5] | 7.1 [4.5, 12.5] | 2.9 / 2.9 | 2.4 [-0.4, 7.4] no difference | 1.5 [-1.4, 6.4] no difference | -3.8 [-14.3, 2.1] no difference | -3.3 [-15.6, 2.8] no difference |

Step pairs (score difference, points; paired on the same rows):

| step pair (score difference, points) | difference [95 %] | word |
|---|---|---|
| PF1 minus PF0 | 11.4 [4.7, 14.2] | worse |
| PF_med minus PF1 | 2.0 [-2.8, 6.0] | no difference |
| PF_maj minus PF1 | 2.4 [-1.3, 7.0] | no difference |
| PF_lev minus P_rho | - | not both arms scored in this context |
| P_rho_f minus P_rho | - | not both arms scored in this context |

Median over the rows of 100 x (PF1 / PF0 - 1): pooled -13.7 %, ip -13.7 %, v3b -13.7 %.

**T8, not copied** (`results/par_recon/r3/tables.md`, section T8 sensitivity, one table per context). It holds the labelled sensitivity lines in the columns of T2: P_rho and PO_rho with cells of 1.5 mm and 3 mm and P_rho with the resting facet nearest to the down direction (all at pair a), the P arms of T2 at the fixed pairs a and b, P_rho and PO_rho at the pairs c and d, and PF_lev and P_rho_f at the pairs a and b. None of these lines replaces a primary arm.

#### T9 the rules (booleans only; n/a = the arm is not scored in that context)

(i) the score of PO_rho in C1 is below 7.0: True

| arm | C1 score <= plane closing | C1 difference to blend not worse | C1 holds | C2 score <= plane closing | C2 difference to blend not worse | C2 holds |
|---|---|---|---|---|---|---|
| P_rho | False | True | False | False | True | False |
| P_ext | False | False | False | False | False | False |
| PB075 | False | True | False | False | True | False |
| PF_lev | False | True | False | False | True | False |
| P_rho_f | False | True | False | False | True | False |
| P_rho_d | False | True | False | False | True | False |
| PB075_d | False | True | False | False | True | False |

### 1.3 Expectations against results

Each line gives an expectation of section 0.7, of note A3.1 or of note A3.6 point 5, the value as the source table prints it, and inside or outside. Inside / outside is the source's own column (T2, T4, TE) or its own line (the fusion line of T7). Where the note states no band (marked "no band": "about", "near zero", "top of the range") the source tables print no verdict and none is added; the one verdict that is read from printed words (the fusion rules against the median of the views) is marked. The last sentence of A3.1 (the repair cannot remove the hidden side of the outline) states no value and has no line. Contexts: C1 = gt masks, rung B; C2 = sam masks, rung B; C3 = gt masks, rung NP. Scores are in percent, delta in mm. The column "from" names the source rows (T0, T2, T4 and T7 are tables of `tables.md`, TE is a table of `tables_cat.md`, "decl" is the note of this document).

| expectation | note | context | declared | value | inside / outside | from |
|---|---|---|---|---|---|---|
| PO_rho score | 0.7 | C1 | 4.0 to 8.0 | 4.6 [3.0, 7.4] | inside | T2: PO_rho |
| P_rho score | 0.7 | C1 | 6.0 to 11.0 | 10.5 [6.2, 14.5] | inside | T2: P_rho |
| P_rho0 score | 0.7 | C1 | 9.0 to 16.0 | 11.3 [8.2, 18.7] | inside | T2: P_rho0 |
| P_envk score | 0.7 | C1 | 8.0 to 12.0 | 7.4 [5.9, 10.7] | outside | T2: P_envk |
| P_ext score | 0.7 | C1 | 10.0 to 16.0 | 17.9 [13.5, 32.5] | outside | T2: P_ext |
| PB075 close to P_rho | 0.7 | C1 | close to P_rho (within 1.0 point) | PB075 9.5 [5.1, 16.3]; P_rho 10.5 [6.2, 14.5] | inside | T2: PB075; T2: P_rho |
| PF1 below PF0 at the median, in percent of volume | 0.7 | C1 | 6 to 9 % below, i.e. -9 to -6 | pooled -14.1 %, ip -13.9 %, v3b -14.1 % | outside | T7 fusion, C1: Median over the rows |
| no fusion rule resolvably better than the median of the views | 0.7 | C1 | no word better | PF_lev minus P_rho -1.1 [-3.0, 3.7] no difference; P_rho_f minus P_rho 0.9 [-4.5, 7.3] no difference | inside, read from the words (T7 prints no verdict) | T7 fusion, C1: PF_lev minus P_rho; T7 fusion, C1: P_rho_f minus P_rho |
| PO_rho score at rung NP | 0.7 | C3 | 2.0 to 4.0 | 1.8 [1.3, 2.6] | outside | T4: PO_rho |
| delta of ip at rung B | A3.1 | C1 | about 0.6 | median 0.38, min 0.31, max 0.49 | no band | T0: ip / B / gt; decl: A3.1 |
| delta of v3b at rung B | A3.1 | C1 | about 2.0 | median 1.86, min 1.77, max 2.00 | no band | T0: v3b / B / gt; decl: A3.1 |
| delta at rung NP | A3.1 | C3 | near zero | ip median 0.12, min 0.08, max 0.14; v3b median 0.12, min 0.08, max 0.14 | no band | T0: ip / NP / gt; T0: v3b / NP / gt |
| PO_rho score, unrepaired | A3.1 | C1 | at the top of the declared range 4.0 to 8.0 or above | 4.6 [3.0, 7.4] | no band | T2: PO_rho |
| PO_rho_d score | A3.1 | C1 | 3.0 to 6.0 | 5.0 [3.9, 6.8] | inside | T2: PO_rho_d |
| P_rho_d score | A3.1 | C1 | 5.0 to 9.0 | 12.6 [8.1, 14.4] | outside | T2: P_rho_d |
| P_rhoc score | A3.6 | C1 | 5.0 to 7.0 | 7.9 [5.5, 14.6] | outside | TE: P_rhoc score between 5.0 and 7.0 |
| P_rhoc score | A3.6 | C3 | 3.0 to 5.0 | 6.5 [4.6, 8.0] | outside | TE: P_rhoc score between 3.0 and 5.0 |
| P_rhoc better than P_rho | A3.6 | C1 | the word better | -2.6 [-4.8, 1.5]; no difference; point difference below 0 | outside | TE: P_rhoc better than P_rho |
| P_rhoc better than P_rho | A3.6 | C2 | the word better | -0.9 [-4.0, 1.9]; no difference; point difference below 0 | outside | TE: P_rhoc better than P_rho |
| P_rhoc better than P_rho | A3.6 | C3 | the word better | -0.6 [-6.2, 2.1]; no difference; point difference below 0 | outside | TE: P_rhoc better than P_rho |
| P_rhoc no resolvable difference to the blend | A3.6 | C1 | the word no difference | 0.9 [-4.7, 5.9]; no difference | inside | TE: P_rhoc no resolvable difference to the blend |
| P_rhoc no resolvable difference to the blend | A3.6 | C2 | the word no difference | 0.2 [-6.0, 4.1]; no difference | inside | TE: P_rhoc no resolvable difference to the blend |
| P_rhoc no resolvable difference to the blend | A3.6 | C3 | the word no difference | 1.8 [-2.9, 3.4]; no difference | inside | TE: P_rhoc no resolvable difference to the blend |

### 1.4 The arm added after the look (note A3.6)

The arm of note A3.6 (P_rhoc, with P_rhoc_d and PBc075) was defined after the tables of 1.2 were seen, and its figures are development figures, cross-validated by object; the first line of `results/par_recon/r3/cat/tables_cat.md` says the same. The note was committed alone (commit 847e2d0a, 21:08:29 CST, before the module ran); the module, its 21 tests and the four result files `items_cat.csv`, `cells_cat.csv`, `tables_cat.md` and `gates_cat.json` are commit b0934222 (21:26:52 CST), and the module imports the scoring module and does not copy it (status). P_rhoc is the scan's envelope at pair a times the median of rho_true over the other items of the item's category in the same context and sensor; the 5 items of the 5 categories that have one item take kappa and are fallback rows (10 of 92 rows per context). Copied below from `tables_cat.md`: the legend, TA1 to TA3 (all 46 items, C1 to C3), TB1 (the 41 items of the 16 categories with at least two items, C1), TD (the spread of rho_true) and TE (the rule of A3.6 point 6 and the expectations of point 5); TB2 and TB3 (the 41 items, C2 and C3), TC0 and TC1 to TC3 (the 5 single-item items) are in the file and not copied.

#### How to read the tables

- Units: volumes in mL, errors in percent of the true volume, scores in percent (the larger of the two sensors' medians of the absolute percentage error), differences in percentage points; ip = iphone_v2, v3b = lidar_v3b.
- Intervals: 95 % percentile intervals of a bootstrap over categories (10000 resamples, seed 20261206, stage 1's `Boot`; the same draws for every arm of a set of rows; each set of rows has its own categories as clusters).
- A paired difference is score(arm) minus score(reference) on the same rows and draws; negative = the arm has the lower error. Words (R9 of the scoring module): better = the interval is entirely below 0; worse = entirely above 0; no difference = it includes 0. The set of 5 single items has too few categories for a word.
- Contexts: C1 = gt masks, rung B (primary); C2 = sam masks (the chain's), rung B; C3 = gt masks, rung NP (the v3b cell is a copy of the ip cell). One item per scene; both sensors on the same scenes.
- Arms: P_rhoc = V_env(scan; pair a) x the median of rho_true over the OTHER items of the item's category in the same context and sensor (leave-one-object-out); an item without another item takes kappa of the scoring module and is a fallback row; P_rhoc_d = the same with the repaired envelope of A3.1 (a fallback row takes kappa_d); PBc075 = log blend with weight 0.75 on P_rhoc and 0.25 on MAIN's carve volume. Reference arms are those of the scoring module (P_envk, P_rho, PO_rho at the chosen pair, which is pair a for every category; plane closing and the blend are MAIN's rows).
- rho_true = true volume / V_env(true shape; pair a). Its use for the OTHER items and the scoring is all the truth these arms see (note A3.6).

#### TA1 all 46 items in 21 categories, C1

C1 = gt masks, rung B (primary); all 46 items in 21 categories; 92 rows.

| arm | n ip / v3b | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | minus blend [95 %] | minus plane closing [95 %] | minus P_envk [95 %] | minus P_rho [95 %] | minus PO_rho [95 %] | A3.6 point 5 band | inside / outside |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| plane closing | 46 / 46 | 7.7 [3.1, 12.1] | 5.8 [3.1, 8.9] | 7.7 [4.1, 12.1] | 0.7 / -0.1 | 0.7 [-3.3, 2.5] no difference | - | 0.3 [-2.7, 3.7] no difference | -2.8 [-7.2, 1.4] no difference | 3.1 [-0.8, 7.8] no difference |  |  |
| blend BL/w0.75 | 46 / 46 | 7.0 [4.4, 14.8] | 6.0 [4.4, 9.9] | 7.0 [4.9, 14.8] | 3.6 / 2.3 | - | -0.7 [-2.5, 3.3] no difference | -0.4 [-2.0, 5.5] no difference | -3.5 [-7.0, 3.5] no difference | 2.4 [-0.6, 9.9] no difference |  |  |
| P_envk | 46 / 46 | 7.4 [5.9, 10.7] | 4.9 [2.7, 9.3] | 7.4 [5.9, 10.7] | 0.2 / 0.0 | 0.4 [-5.5, 2.0] no difference | -0.3 [-3.7, 2.7] no difference | - | -3.1 [-7.4, 0.5] no difference | 2.8 [-0.1, 5.9] no difference |  |  |
| P_rho | 46 / 46 | 10.5 [6.2, 12.8] | 6.8 [3.9, 14.5] | 10.5 [6.2, 14.5] | 1.5 / -1.9 | 3.5 [-3.5, 7.0] no difference | 2.8 [-1.4, 7.2] no difference | 3.1 [-0.5, 7.4] no difference | - | 5.9 [3.0, 9.1] worse |  |  |
| PO_rho | 46 / 46 | 3.2 [2.0, 4.3] | 4.6 [2.5, 7.4] | 4.6 [3.0, 7.4] | -0.6 / -4.6 | -2.4 [-9.9, 0.6] no difference | -3.1 [-7.8, 0.8] no difference | -2.8 [-5.9, 0.1] no difference | -5.9 [-9.1, -3.0] better | - |  |  |
| P_rhoc | 46 / 46 | 6.9 [5.2, 9.3] | 7.9 [4.7, 14.6] | 7.9 [5.5, 14.6] | -2.0 / -4.9 | 0.9 [-4.7, 5.9] no difference | 0.2 [-3.6, 5.9] no difference | 0.5 [-2.1, 5.9] no difference | -2.6 [-4.8, 1.5] no difference | 3.3 [1.1, 8.0] worse | 5.0 to 7.0 | outside |
| P_rhoc_d | 46 / 46 | 5.6 [4.2, 8.5] | 6.3 [4.2, 9.7] | 6.3 [4.5, 9.7] | -1.1 / 0.2 | -0.6 [-7.5, 1.9] no difference | -1.3 [-5.2, 2.1] no difference | -1.1 [-3.9, 2.1] no difference | -4.1 [-7.1, -1.2] better | 1.8 [-0.7, 5.2] no difference |  |  |
| PBc075 | 46 / 46 | 5.4 [3.6, 10.6] | 6.5 [3.9, 9.3] | 6.5 [4.0, 10.6] | 1.7 / -1.9 | -0.5 [-7.1, 2.3] no difference | -1.2 [-4.9, 2.5] no difference | -0.9 [-3.6, 2.4] no difference | -4.0 [-6.6, -0.8] better | 1.9 [-0.4, 5.5] no difference |  |  |

#### TA2 all 46 items in 21 categories, C2

C2 = sam masks (the chain's), rung B; all 46 items in 21 categories; 92 rows.

| arm | n ip / v3b | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | minus blend [95 %] | minus plane closing [95 %] | minus P_envk [95 %] | minus P_rho [95 %] | minus PO_rho [95 %] | A3.6 point 5 band | inside / outside |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| plane closing | 46 / 46 | 7.9 [3.5, 13.4] | 5.6 [3.3, 11.8] | 7.9 [3.8, 13.4] | -0.2 / 0.4 | -0.2 [-3.7, 2.5] no difference | - | 0.2 [-3.2, 4.4] no difference | -1.3 [-6.2, 3.6] no difference | 3.8 [-1.2, 8.9] no difference |  |  |
| blend BL/w0.75 | 46 / 46 | 8.1 [5.2, 15.4] | 5.7 [4.9, 9.3] | 8.1 [5.4, 15.4] | 3.0 / 3.2 | - | 0.2 [-2.5, 3.7] no difference | 0.4 [-2.6, 6.0] no difference | -1.1 [-5.7, 5.3] no difference | 4.0 [-0.7, 10.6] no difference |  |  |
| P_envk | 46 / 46 | 7.7 [6.3, 11.0] | 5.7 [3.7, 10.2] | 7.7 [6.3, 11.0] | -0.2 / -0.1 | -0.4 [-6.0, 2.6] no difference | -0.2 [-4.4, 3.2] no difference | - | -1.5 [-5.6, 1.1] no difference | 3.6 [0.3, 6.4] worse |  |  |
| P_rho | 46 / 46 | 9.2 [7.5, 13.5] | 6.8 [3.4, 11.4] | 9.2 [7.5, 13.6] | 1.4 / -1.2 | 1.1 [-5.3, 5.7] no difference | 1.3 [-3.6, 6.2] no difference | 1.5 [-1.1, 5.6] no difference | - | 5.1 [2.9, 8.1] worse |  |  |
| PO_rho | 46 / 46 | 3.5 [2.6, 4.6] | 4.1 [2.4, 7.9] | 4.1 [2.9, 7.9] | -1.4 / -3.8 | -4.0 [-10.6, 0.7] no difference | -3.8 [-8.9, 1.2] no difference | -3.6 [-6.4, -0.3] better | -5.1 [-8.1, -2.9] better | - |  |  |
| P_rhoc | 46 / 46 | 6.7 [5.4, 11.1] | 8.3 [5.8, 14.0] | 8.3 [5.8, 14.3] | -2.1 / -6.1 | 0.2 [-6.0, 4.1] no difference | 0.4 [-4.6, 4.9] no difference | 0.6 [-2.4, 4.8] no difference | -0.9 [-4.0, 1.9] no difference | 4.2 [1.3, 7.8] worse |  |  |
| P_rhoc_d | 46 / 46 | 6.4 [4.3, 12.2] | 6.5 [3.8, 11.8] | 6.5 [4.7, 12.6] | -1.2 / 0.8 | -1.6 [-8.1, 3.8] no difference | -1.4 [-6.4, 4.3] no difference | -1.2 [-4.1, 4.1] no difference | -2.7 [-6.0, 1.4] no difference | 2.4 [-0.3, 7.4] no difference |  |  |
| PBc075 | 46 / 46 | 7.8 [3.0, 12.0] | 6.5 [4.3, 10.4] | 7.8 [4.9, 12.4] | 1.6 / -1.4 | -0.3 [-6.9, 4.3] no difference | -0.1 [-5.5, 4.8] no difference | 0.1 [-3.3, 3.8] no difference | -1.4 [-5.8, 1.8] no difference | 3.7 [0.2, 7.2] worse |  |  |

#### TA3 all 46 items in 21 categories, C3

C3 = gt masks, rung NP (the v3b cell is a copy of the ip cell); all 46 items in 21 categories; 92 rows.

| arm | n ip / v3b | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | minus blend [95 %] | minus plane closing [95 %] | minus P_envk [95 %] | minus P_rho [95 %] | minus PO_rho [95 %] | A3.6 point 5 band | inside / outside |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| plane closing | 46 / 46 | 5.7 [3.3, 8.8] | 5.7 [3.3, 8.8] | 5.7 [3.3, 8.8] | 0.4 / 0.4 | 0.9 [-1.3, 2.6] no difference | - | -4.7 [-8.0, 0.0] better | -1.5 [-6.4, 1.4] no difference | 3.9 [1.4, 7.1] worse |  |  |
| blend BL/w0.75 | 46 / 46 | 4.7 [2.9, 9.5] | 4.7 [2.9, 9.5] | 4.7 [2.9, 9.5] | 2.7 / 2.7 | - | -0.9 [-2.6, 1.3] no difference | -5.7 [-9.1, -0.9] better | -2.4 [-7.4, 0.4] no difference | 3.0 [1.4, 7.8] worse |  |  |
| P_envk | 46 / 46 | 10.4 [6.9, 14.6] | 10.4 [6.9, 14.6] | 10.4 [6.9, 14.6] | -0.6 / -0.6 | 5.7 [0.9, 9.1] worse | 4.7 [0.0, 8.0] worse | - | 3.3 [-4.5, 7.7] no difference | 8.6 [5.3, 12.6] worse |  |  |
| P_rho | 46 / 46 | 7.1 [4.5, 12.5] | 7.1 [4.5, 12.5] | 7.1 [4.5, 12.5] | 2.9 / 2.9 | 2.4 [-0.4, 7.4] no difference | 1.5 [-1.4, 6.4] no difference | -3.3 [-7.7, 4.5] no difference | - | 5.3 [2.5, 10.8] worse |  |  |
| PO_rho | 46 / 46 | 1.8 [1.3, 2.6] | 1.8 [1.3, 2.6] | 1.8 [1.3, 2.6] | -0.6 / -0.6 | -3.0 [-7.8, -1.4] better | -3.9 [-7.1, -1.4] better | -8.6 [-12.6, -5.3] better | -5.3 [-10.8, -2.5] better | - |  |  |
| P_rhoc | 46 / 46 | 6.5 [4.6, 8.0] | 6.5 [4.6, 8.0] | 6.5 [4.6, 8.0] | 1.3 / 1.3 | 1.8 [-2.9, 3.4] no difference | 0.8 [-1.9, 3.4] no difference | -3.9 [-7.9, -0.1] better | -0.6 [-6.2, 2.1] no difference | 4.7 [2.9, 6.0] worse | 3.0 to 5.0 | outside |
| P_rhoc_d | 46 / 46 | 6.2 [5.3, 8.2] | 6.2 [5.3, 8.2] | 6.2 [5.3, 8.2] | 1.7 / 1.7 | 1.4 [-2.9, 3.5] no difference | 0.5 [-2.1, 3.7] no difference | -4.2 [-8.0, 0.0] no difference | -0.9 [-6.3, 2.1] no difference | 4.4 [3.2, 6.3] worse |  |  |
| PBc075 | 46 / 46 | 5.2 [3.4, 7.4] | 5.2 [3.4, 7.4] | 5.2 [3.4, 7.4] | 2.7 / 2.7 | 0.5 [-3.8, 3.0] no difference | -0.4 [-3.4, 2.6] no difference | -5.2 [-8.6, -0.8] better | -1.9 [-7.3, 1.8] no difference | 3.5 [1.7, 5.8] worse |  |  |

#### TB1 the 41 items of the 16 categories with at least two items, C1

C1 = gt masks, rung B (primary); the 41 items of the 16 categories with at least two items; 82 rows.

| arm | n ip / v3b | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | minus blend [95 %] | minus plane closing [95 %] | minus P_envk [95 %] | minus P_rho [95 %] | minus PO_rho [95 %] |
|---|---|---|---|---|---|---|---|---|---|---|
| plane closing | 41 / 41 | 8.0 [3.1, 12.1] | 5.3 [2.9, 8.0] | 8.0 [4.1, 12.1] | 0.6 / 0.5 | 1.2 [-3.3, 2.7] no difference | - | 0.5 [-3.2, 3.7] no difference | -2.7 [-7.4, 1.3] no difference | 3.1 [-1.0, 7.7] no difference |
| blend BL/w0.75 | 41 / 41 | 6.8 [4.3, 14.8] | 5.9 [4.2, 8.7] | 6.8 [4.5, 14.8] | 2.4 / 2.9 | - | -1.2 [-2.7, 3.3] no difference | -0.7 [-2.4, 5.7] no difference | -3.9 [-7.0, 3.4] no difference | 1.9 [-0.8, 9.8] no difference |
| P_envk | 41 / 41 | 7.5 [6.3, 10.7] | 4.4 [2.7, 9.5] | 7.5 [6.3, 10.7] | -1.0 / -0.2 | 0.7 [-5.7, 2.4] no difference | -0.5 [-3.7, 3.2] no difference | - | -3.3 [-6.5, 0.3] no difference | 2.6 [0.2, 5.8] worse |
| P_rho | 41 / 41 | 10.7 [7.2, 13.7] | 6.2 [3.2, 13.9] | 10.7 [7.2, 13.9] | 1.7 / -1.9 | 3.9 [-3.4, 7.0] no difference | 2.7 [-1.3, 7.4] no difference | 3.3 [-0.3, 6.5] no difference | - | 5.8 [3.5, 8.0] worse |
| PO_rho | 41 / 41 | 3.2 [2.0, 4.4] | 4.9 [2.4, 7.4] | 4.9 [2.9, 7.4] | -0.9 / -4.9 | -1.9 [-9.8, 0.8] no difference | -3.1 [-7.7, 1.0] no difference | -2.6 [-5.8, -0.2] better | -5.8 [-8.0, -3.5] better | - |
| P_rhoc | 41 / 41 | 7.1 [5.2, 9.3] | 7.6 [4.7, 14.6] | 7.6 [5.5, 14.6] | -4.2 / -5.5 | 0.8 [-5.1, 6.1] no difference | -0.4 [-3.9, 5.9] no difference | 0.2 [-2.4, 6.0] no difference | -3.1 [-4.7, 1.4] no difference | 2.7 [0.9, 7.7] worse |
| P_rhoc_d | 41 / 41 | 5.8 [4.5, 8.5] | 7.0 [4.4, 10.0] | 7.0 [4.7, 10.0] | -2.0 / 1.7 | 0.3 [-7.3, 3.0] no difference | -0.9 [-4.8, 2.8] no difference | -0.4 [-3.4, 2.8] no difference | -3.7 [-6.1, -1.1] better | 2.1 [0.0, 5.7] no difference |
| PBc075 | 41 / 41 | 5.4 [3.0, 10.6] | 6.2 [3.6, 9.3] | 6.2 [3.7, 10.6] | 1.1 / -1.9 | -0.5 [-7.2, 2.7] no difference | -1.7 [-5.3, 2.5] no difference | -1.2 [-4.0, 2.4] no difference | -4.5 [-6.4, -1.2] better | 1.3 [-0.8, 5.4] no difference |

#### TD the spread of rho_true (pair a; rho_true = true volume / V_env(true shape))

Standard deviation of ln rho_true per context and sensor (R6): within = pooled over the categories with at least two items (sum of squared deviations from the category mean over N - K); between = over ln of the category medians.

| context | sensor | items | categories | items in categories with >= 2 | categories with >= 2 | SD within, pooled | df | SD between medians (categories with >= 2) | SD between medians (all categories) |
|---|---|---|---|---|---|---|---|---|---|
| C1 | ip | 46 | 21 | 41 | 16 | 0.074 | 25 | 0.157 | 0.147 |
| C1 | v3b | 46 | 21 | 41 | 16 | 0.072 | 25 | 0.152 | 0.142 |
| C2 | ip | 46 | 21 | 41 | 16 | 0.074 | 25 | 0.159 | 0.148 |
| C2 | v3b | 46 | 21 | 41 | 16 | 0.073 | 25 | 0.155 | 0.145 |
| C3 | ip | 46 | 21 | 41 | 16 | 0.074 | 25 | 0.159 | 0.149 |
| C3 | v3b | 46 | 21 | 41 | 16 | 0.074 | 25 | 0.159 | 0.149 |

Per category: n, median [min, max] of rho_true, per context and sensor (n = items per sensor and context):

| category | n | C1 ip | C1 v3b | C2 ip | C2 v3b | C3 ip | C3 v3b |
|---|---|---|---|---|---|---|---|
| apple | 3 | 0.737 [0.709, 0.741] | 0.736 [0.708, 0.741] | 0.737 [0.709, 0.741] | 0.737 [0.708, 0.741] | 0.737 [0.709, 0.741] | 0.737 [0.709, 0.741] |
| asparagus | 2 | 0.447 [0.397, 0.497] | 0.456 [0.410, 0.502] | 0.446 [0.400, 0.492] | 0.453 [0.412, 0.494] | 0.443 [0.395, 0.490] | 0.443 [0.395, 0.490] |
| broccoli | 3 | 0.490 [0.487, 0.521] | 0.494 [0.486, 0.524] | 0.490 [0.487, 0.521] | 0.495 [0.485, 0.523] | 0.489 [0.487, 0.520] | 0.489 [0.487, 0.520] |
| carrot | 1 | 0.681 [0.681, 0.681] | 0.683 [0.683, 0.683] | 0.682 [0.682, 0.682] | 0.683 [0.683, 0.683] | 0.680 [0.680, 0.680] | 0.680 [0.680, 0.680] |
| chicken breast | 3 | 0.631 [0.615, 0.724] | 0.632 [0.616, 0.724] | 0.631 [0.616, 0.724] | 0.633 [0.617, 0.725] | 0.631 [0.615, 0.723] | 0.631 [0.615, 0.723] |
| chicken thighs | 3 | 0.642 [0.581, 0.645] | 0.643 [0.581, 0.645] | 0.643 [0.581, 0.645] | 0.644 [0.581, 0.645] | 0.642 [0.581, 0.645] | 0.642 [0.581, 0.645] |
| cucumber | 2 | 0.726 [0.708, 0.744] | 0.729 [0.709, 0.748] | 0.750 [0.708, 0.793] | 0.759 [0.710, 0.807] | 0.726 [0.708, 0.743] | 0.726 [0.708, 0.743] |
| edamame | 1 | 0.558 [0.558, 0.558] | 0.568 [0.568, 0.568] | 0.559 [0.559, 0.559] | 0.566 [0.566, 0.566] | 0.554 [0.554, 0.554] | 0.554 [0.554, 0.554] |
| green bean | 3 | 0.560 [0.559, 0.616] | 0.568 [0.563, 0.617] | 0.561 [0.559, 0.615] | 0.568 [0.565, 0.617] | 0.558 [0.557, 0.616] | 0.558 [0.557, 0.616] |
| kiwi | 2 | 0.717 [0.697, 0.736] | 0.717 [0.698, 0.736] | 0.720 [0.704, 0.736] | 0.720 [0.704, 0.736] | 0.717 [0.698, 0.737] | 0.717 [0.698, 0.737] |
| lemon | 1 | 0.708 [0.708, 0.708] | 0.708 [0.708, 0.708] | 0.708 [0.708, 0.708] | 0.708 [0.708, 0.708] | 0.708 [0.708, 0.708] | 0.708 [0.708, 0.708] |
| lime | 1 | 0.707 [0.707, 0.707] | 0.709 [0.709, 0.709] | 0.707 [0.707, 0.707] | 0.709 [0.709, 0.709] | 0.708 [0.708, 0.708] | 0.708 [0.708, 0.708] |
| lobster | 1 | 0.559 [0.559, 0.559] | 0.559 [0.559, 0.559] | 0.559 [0.559, 0.559] | 0.559 [0.559, 0.559] | 0.559 [0.559, 0.559] | 0.559 [0.559, 0.559] |
| melons | 2 | 0.732 [0.717, 0.747] | 0.732 [0.717, 0.748] | 0.731 [0.716, 0.747] | 0.732 [0.717, 0.748] | 0.731 [0.715, 0.747] | 0.731 [0.715, 0.747] |
| onion | 2 | 0.615 [0.522, 0.709] | 0.616 [0.524, 0.709] | 0.615 [0.522, 0.709] | 0.617 [0.525, 0.709] | 0.616 [0.522, 0.709] | 0.616 [0.522, 0.709] |
| peach | 2 | 0.690 [0.659, 0.721] | 0.691 [0.661, 0.720] | 0.690 [0.659, 0.721] | 0.691 [0.662, 0.720] | 0.690 [0.658, 0.721] | 0.690 [0.658, 0.721] |
| pork chop | 3 | 0.761 [0.740, 0.812] | 0.762 [0.741, 0.813] | 0.761 [0.740, 0.813] | 0.762 [0.742, 0.813] | 0.760 [0.740, 0.812] | 0.760 [0.740, 0.812] |
| strawberry | 2 | 0.592 [0.559, 0.626] | 0.596 [0.564, 0.628] | 0.592 [0.558, 0.626] | 0.596 [0.563, 0.628] | 0.591 [0.556, 0.626] | 0.591 [0.556, 0.626] |
| sweet potato | 3 | 0.738 [0.707, 0.754] | 0.738 [0.708, 0.754] | 0.738 [0.708, 0.754] | 0.738 [0.707, 0.754] | 0.739 [0.708, 0.755] | 0.739 [0.708, 0.755] |
| tomato slice | 3 | 0.669 [0.650, 0.751] | 0.672 [0.652, 0.754] | 0.669 [0.651, 0.752] | 0.672 [0.652, 0.755] | 0.669 [0.650, 0.750] | 0.669 [0.650, 0.750] |
| yeast bread | 3 | 0.740 [0.732, 0.764] | 0.743 [0.732, 0.765] | 0.740 [0.732, 0.765] | 0.741 [0.732, 0.765] | 0.740 [0.732, 0.764] | 0.740 [0.732, 0.764] |

#### TE the rule of A3.6 point 6 and the expectations of point 5 (booleans and inside / outside only)

Rule (R8): P_rhoc is proposed only if, in C1 and in C2, its score is at most plane closing's and its paired difference to the blend is not worse (the word is not worse). Booleans for each new arm; n/a = not scored.

| arm | C1 score <= plane closing | C1 difference to blend not worse | C1 holds | C2 score <= plane closing | C2 difference to blend not worse | C2 holds | proposed (holds in C1 and C2) |
|---|---|---|---|---|---|---|---|
| P_rhoc | False | True | False | False | True | False | False |
| P_rhoc_d | True | True | True | True | True | True |  |
| PBc075 | True | True | True | True | True | True |  |

Expectations of A3.6 point 5 for P_rhoc (R7): bands inclusive; better than P_rho = the word better; no resolvable difference to the blend = the word no difference.

| expectation | context | observed [95 %] | word | inside / outside |
|---|---|---|---|---|
| P_rhoc score between 5.0 and 7.0 | C1 | 7.9 [5.5, 14.6] | - | outside |
| P_rhoc score between 3.0 and 5.0 | C3 | 6.5 [4.6, 8.0] | - | outside |
| P_rhoc better than P_rho | C1 | -2.6 [-4.8, 1.5] | no difference; point difference below 0 | outside |
| P_rhoc better than P_rho | C2 | -0.9 [-4.0, 1.9] | no difference; point difference below 0 | outside |
| P_rhoc better than P_rho | C3 | -0.6 [-6.2, 2.1] | no difference; point difference below 0 | outside |
| P_rhoc no resolvable difference to the blend | C1 | 0.9 [-4.7, 5.9] | no difference | inside |
| P_rhoc no resolvable difference to the blend | C2 | 0.2 [-6.0, 4.1] | no difference | inside |
| P_rhoc no resolvable difference to the blend | C3 | 1.8 [-2.9, 3.4] | no difference | inside |

Gates of this stage (`gates_cat.json`, `all_pass` true; TF of `tables_cat.md`): the scoring's identity and leak flags hold for 276 of 276 cells, the code blobs and the inputs equal those of the committed scoring, 477 values of the committed scoring are reproduced with the largest difference 0.0, all 21 categories chose pair a, the fallback rows are the 10 rows per context of the single-object categories, and a second implementation of the other-items median agrees on the 246 rows that have other items. In the leak probe (46 scenes, two factors on the true volume of an item, constants refitted) 0 own values moved and 816 of 816 category-mate rows moved, the two planted leaks were flagged in 46 of 46 scenes, and a second run in a separate process wrote byte-identical files.

### 1.5 The independent recomputation

`results/par_recon/scripts/r3_indep.py` (standard library only; commit c6d91d18) recomputes the numbers of the scoring from the declaration and the raw inputs. It was written with the scorer's source, tests and scratch not opened, and no module of the repository is imported. From the 276 cell files, MAIN's item rows and stage 2a's `items.csv` it recomputes every volume of `items.csv`, kappa, kappa_d and delta per held-out category, the pair choice, the medians, signed medians, scores and p90 per arm, the paired differences, the words and T9, and the printed tables T1, T2, T3, T4 and T7; it compares them with `items.csv`, `cells.csv`, `loco.csv` and `tables.md`. The groups are in the table below (the SUMMARY of `indep_check.txt`; the column "from" names its line). Over the groups volumes, medians and scores, constants and pairs, words and T9, printed tables and the row-set checks, 246595 values were compared with 0 mismatches; over the extras (p90, receipts, the stored values of the cell files, T5 and T6) 37419 values were compared with 0 mismatches. Of the 26220 rows of `items.csv`, 25668 numeric volumes were compared and 552 rows are undefined on both sides (PF_lev and P_rho_f in C3). All 21 held-out categories choose pair a; the smallest margin of any pair decision to the 0.3-point threshold is 0.284 points.

| group | values compared | mismatches | largest absolute difference | largest relative difference | tolerance | what is compared | from |
|---|---|---|---|---|---|---|---|
| volumes | 26220 | 0 | 6.82e-13 | 2.64e-15 | max(1e-6 mL, 1e-9 relative) | every volume of items.csv | indep_check.txt: volumes |
| volume_keys | 209760 | 0 | 0 | 0 | exact (true volume 1e-12 relative) | the other columns of every items.csv row | indep_check.txt: volume_keys |
| medians_scores | 1962 | 0 | 1.99e-13 | 2.43e-12 | 1e-9 absolute | median APE, signed median, score and n per arm, context and sensor, and the T7 median changes | indep_check.txt: medians_scores |
| paired_points | 1132 | 0 | 1.12e-13 | 5.28e-13 | 1e-9 absolute | the point value of every paired difference | indep_check.txt: paired_points |
| p90_extra | 558 | 0 | 9.24e-14 | 4.1e-15 | 1e-9 absolute | the 90th percentile of the APE (extra) | indep_check.txt: p90_extra |
| constants_pairs | 1331 | 0 | 1.95e-14 | 3.99e-15 | 1e-9 absolute | kappa, kappa_d, delta, the PO_rho score of the other categories, the chosen pair | indep_check.txt: constants_pairs |
| words | 1132 | 0 | 0 | 0 | exact | every word of a paired difference, from its stored interval | indep_check.txt: words |
| interval_order | 1969 | 0 | 0 | 0 | exact | lower <= upper for every interval of cells.csv | indep_check.txt: interval_order |
| t9 | 65 | 0 | 0 | 0 | exact | the booleans of T9 and statement (i) | indep_check.txt: t9 |
| printed_T1 | 138 | 0 | 0.0486 | 0 | half a unit of the last printed digit | the point values printed in T1 | indep_check.txt: printed_T1 |
| printed_T2 | 764 | 0 | 0.0498 | 0 | half a unit of the last printed digit | point values, words, n and declared-range verdicts printed in T2 | indep_check.txt: printed_T2 |
| printed_T3 | 716 | 0 | 0.05 | 0 | half a unit of the last printed digit | point values, words and n printed in T3 | indep_check.txt: printed_T3 |
| printed_T4 | 764 | 0 | 0.0499 | 0 | half a unit of the last printed digit | point values, words, n and declared-range verdicts printed in T4 | indep_check.txt: printed_T4 |
| printed_T7 | 613 | 0 | 0.0499 | 0 | half a unit of the last printed digit | point values, words and n printed in T7 (three contexts), the median-change line | indep_check.txt: printed_T7 |
| coverage | 29 | 0 | 0 | 0 | set equality | the row sets of items.csv, the scored arms, the paired rows, the loco keys, the T0, T1 and T9 keys | indep_check.txt: coverage |
| receipts | 9 | 0 | 0 | 0 | exact / 1e-9 | the T0 receipts recomputed from the cell files (extra) | indep_check.txt: receipts |
| cellfile_selfcheck | 36588 | 0 | 5.68e-14 | 3.13e-16 | 1e-9 relative | the stored rho, vol_m3 and extent_matched_ml of the cell files against the declaration (extra) | indep_check.txt: cellfile_selfcheck |
| extra_T5_T6 | 264 | 0 | 4.44e-16 | 2.48e-16 | 1e-9 absolute | T5, T6a and T6b of cells.csv (extra) | indep_check.txt: extra_T5_T6 |

Not checked (section NOT CHECKED of `indep_check.txt`, and status): the bootstrap intervals themselves, because the scorer's random draws are not available (only lower <= upper, which holds for all 1969 intervals, the position of the point value, which lies inside its interval in all 1969, and the words and T9 derived from the stored intervals are checked); the content of the cell files (geometry, meshes, visibility), taken as given, with the stored rho, vol_m3 and extent_matched_ml cross-checked; the carve volume and the reference arms, read from MAIN's rows, whose check is gate G3 of the scorer; the gates G1 to G5, of which only the T0 receipts are recomputed; the printed rounding of T0, T5, T6 and T8.

Tamper and mutation tests: two values changed in copies of `items.csv` (a volume) and `cells.csv` (a median) are both reported, as are three extra probes (a word, a kappa of `loco.csv`, a printed digit of `tables.md`), and 7 of 7 deliberate errors put one at a time into the script's own recomputation (a delta unit, a truth unit, the linear blend, P_ext without the square root, the mean in place of the median over the views, kappa fitted with the held-out category, the pair choice without the 0.3-point rule) are reported by the comparison.

### 1.6 The layer table

`results/par_recon/r3/layers_summary.md` and `results/par_recon/r3/layers_items.csv` (commit 74e6305f; made by `results/par_recon/scripts/r3_layers.py`) give for each cell layer thicknesses in mm, thickness = (volume - true volume) / footprint area: for MAIN's carve volume (t_carve) and plane-closing volume (t_plane), for stage 3's scan envelope (t_env_scan) and true-shape envelope at pair a (t_env_true_a), their difference (t_scan_minus_true_a) and its two parts, a difference of mean envelope heights (dh_mm) and the extra footprint times the true mean height (dA_part_mm), the ratio of the two footprints (A_ratio), and for the fused volumes PF0 minus PF1 (t_pf0_minus_pf1); the table has 230 rows, the 276 cells minus the 46 rung NP cells of v3b that copy the ip cells. Its checks in the file: every cell is used once; dh_mm + dA_part_mm = t_scan_minus_true_a within 7.994e-15 mm over the 230 rows; a second script (standard library only, `results/par_recon/scripts/r3_layers_indep.py`) recomputes all 230 rows (largest difference 2.62e-14) and the numbers of the summary tables. Below is the part of table (a) of the summary that holds the gt masks (its three gt columns and nine of its rows), median [Q1, Q3] over the 46 items; the sam columns, the size bands (b), the paired differences of rung B minus rung NP (c) and the rank correlations (d) are in the summary file.

| column | B/ip/gt (n=46) | B/v3b/gt (n=46) | NP/ip=v3b/gt (n=46) |
|---|---|---|---|
| t_carve | 2.83 [1.23, 5.23] | 2.48 [0.58, 4.94] | 2.02 [0.51, 3.79] |
| t_plane | 0.13 [-0.93, 1.51] | -0.01 [-0.76, 0.81] | 0.09 [-0.88, 1.42] |
| t_env_scan | 9.37 [5.46, 13.90] | 7.26 [4.31, 11.60] | 10.00 [6.13, 14.88] |
| t_env_true_a | 10.24 [5.90, 14.95] | 10.10 [5.87, 14.95] | 10.27 [5.92, 14.93] |
| t_scan_minus_true_a | -0.17 [-1.84, 0.65] | -1.10 [-2.56, -0.25] | -0.12 [-0.55, 0.27] |
| t_pf0_minus_pf1 | 2.18 [1.70, 2.97] | 1.96 [1.54, 2.56] | 2.29 [1.70, 3.06] |
| A_ratio | 1.023 [0.993, 1.046] | 1.036 [1.020, 1.054] | 0.997 [0.987, 1.022] |
| dh_mm | -0.81 [-1.97, -0.12] | -2.56 [-3.95, -1.36] | -0.10 [-0.35, 0.13] |
| dA_part_mm | 0.49 [-0.16, 1.25] | 0.97 [0.33, 1.76] | -0.08 [-0.44, 0.35] |

Columns of the table: rung / sensor / masks (`ip=v3b`: rung NP, the v3b cell is a copy of the ip cell).  Layers and dh_mm, dA_part_mm in mm, A_ratio without unit.

Status of this table: descriptive; made for MAIN's work on plates; feeds no arm. The summary file says that the plate or bowl status of the 46 scenes was not checked one by one and that no split was made.

### 1.7 The planner's reading

The block below is the file `/home/nate/data/foodseg_par/coord/recon_section1_reading.md`, inserted byte for byte; the sha256 of the file is 716640b7e0750f2cb95d1196b8836a5463441d845eb0f0c5f398fa1f4846f7ca, and `r3_doccheck.py` checks that the block equals the file and that this hash is the file's. It is the only reading of what the results mean in this section.

**The planner's reading of stage 3 as a whole (written 2026-12-06 21:30 CST, after the results of note A3.6 and after the independent recomputation; the numbers are those of the tables above).**

1. *The declared arms.* The reading of note A3.6, points 1 and 2, was written before the added arm had a number and stands unchanged: no declared arm holds on DEV; the scan's envelope is not what limits the route (the ceiling with the item's true fullness ratio is 4.6 at rung B and 1.8 at rung NP); SAM 3D's ratio is what limits it and it is not better than one constant per sensor; the constant's score at rung B is a cancellation and is proposed for nothing.

2. *The arm added after the look.* A fullness ratio measured on the other items of the category does not beat plane closing or the blend. The base arm P_rhoc has 7.9 with gt masks and 8.3 with the chain's masks at rung B, above plane closing in both, so the rule of note A3.6 point 6 is not met; the planner's expectation (5 to 7 at rung B, 3 to 5 at rung NP) was wrong in both places. Its repaired form and its blend with carve meet the criterion (6.3 and 6.5 with gt masks, 6.5 and 7.8 with the chain's masks), but every paired difference to the blend and to plane closing is "no difference", the arm was defined after the tables were seen, and its figures are cross-validated on the same 46 items. They are not evidence of a gain.

3. *Why.* The logarithm of the true fullness ratio has a standard deviation of 0.074 inside a category and 0.157 between categories. A category row removes the between-category part and leaves about 7 % of ratio error per item, which is the level that plane closing reaches without knowing the food. The ceiling needs the item's own shape, not its category's.

4. *Conclusion for the route.* On these items no shape prior beats the label-free blend: not SAM 3D's mesh, not a constant, not the category's other objects. An arm that needs the food's name would lose more at pipeline level, where the name reaches the true food for a quarter to a half of the items (track PAR/kcal, stage K10n). Nothing of stage 3 is proposed to MAIN for the common held-out design. P_rhoc_d and PBc075 exist as seen-food descriptive lines with the label "defined after the look at the DEV tables; cross-validated by object; no resolved difference to the blend".

5. *Fusion.* The de-dilated count makes the fused volume worse (22.0 to 33.6): the fused shape is too small, and the raw count's dilation, 14 % of the volume, was covering a part of that. Median and majority rules do not help. The same meshes levelled and scaled separately in plan and in height by the scan's moments, then fused by MAIN's mean rule, give 9.4: the deficit of S_fuse is in the size step, not in the fusing. PF_lev does not hold by the rule either.

6. *The repair of note A3.1.* It removes the bias of the envelope under v3b (the ceiling's signed error goes from -4.6 to +1.4) and lowers no declared score. With the category ratio it lowers the score by 1.6 points (7.9 to 6.3), which is a development observation and nothing more.

7. *The layer table.* It is a description made for MAIN's work on plates and feeds nothing here. On single foods MAIN's carve volume carries a layer of 2.0 mm of equivalent thickness even with true poses and clean depth, growing with the item, and MAIN's plane-closing volume carries none at the median.

8. *What the planner saw outside the plan.* At about 19:20 CST on 2026-12-06, while writing the brief of the scoring stage, the planner printed the first 1500 bytes of MAIN's item rows file: the header and six rows, with the true volume and MAIN's baseline arm volumes of the scenes s998000 and s998001 (two apples). The declaration and the notes A3.1 to A3.5 were fixed and the per-cell run was going; no definition was open. Note A3.6 was written later, after the full tables.

9. *Limits.* 46 items in 21 categories of the EASY-single DEV set, one item per scene, simulated sensing with two sensor models; the chain's masks change little here. Plate or bowl status of the scenes is not in the inputs of this stage.

### 1.8 Differences from the declaration and the briefs

From the status files unless another source is named.

- The operator pairs, the density matching of the mesh side, the visibility rule and the log-blend form of PB075 are those of the notes A3.3 to A3.5, not those of D2, D3, D5 and D6 as first written; T1 shows the four pairs and marks a and b as admissible (the notes, T1).
- The identity gate G1 passed as declared (largest difference 4.883e-08 mL on 276 of 276 cells), so the reading of note A3.2 for a library difference was not needed (T0, note A3.5).
- The sensitivity arms with cells of 1.5 mm and 3 mm and the nearest-facet arm exist at pair a only, because the run's `sens` blocks exist for pair a only and `nearest` has statistics for pair a only; the declaration says the chosen pair (STATUS_R3c).
- PF_lev and P_rho_f are not defined at rung NP (the fused column is written at rung B only), so C3 scores 89 arms against 95 in C1 and C2 (T0; STATUS_R3b2).
- Missing arms are dropped as stage 1's scorer does (R2): an arm with a gap in a context is not scored there and is listed in T0; in this run no arm has missing rows (T0).
- The repaired kappa of a fold is fitted on the training items' envelopes repaired with that fold's own delta; the pair map p*(category) is made once, in C1, on the unrepaired PO_rho of the other categories and applied in every context; constants are not refitted inside a bootstrap resample (R4) (STATUS_R3c). kappa is dimensionless (true volume in m^3 over V_env in m^3), and tests of the scoring module pin mL against m^3 of P_rho_f and kappa (message of commit 174b59bd).
- The 2 rows of stage 2a's `items.csv` with a non-finite `sd_top_med_mm` (both v3b at rung B, scene s998003) are dropped from the median of delta; the independent recomputation makes the same reading and reproduces the scorer (STATUS_R3d, M1).
- "Close to P_rho" (PB075) is read as within 1.0 point (R10); better, worse and no difference are read as in the legend of 1.2 (R9) (STATUS_R3c).
- MAIN's tilt table (`results/s3dfit/ceil/by_category.csv` at commit dae236685f225af5e2771e914067e9f1f10766fc of the branch `worktree-state-of-work-and-fixes`) has 21 rows for the DEV categories and no tilt-angle column, so T5 shows no tilt column; the 21 rows are kept in scratch and a column can be added by a new run of the scoring step (STATUS_R3c).
- The arm of note A3.6: P_rhoc_d takes kappa_d on its fallback rows (not kappa), because a constant fitted on unrepaired envelopes would be applied to a repaired envelope, and the literal alternative was not computed; the new arms are at pair a for every item (p* is a for all 21 categories); "better than P_rho" is read as the word better, with the sign of the point difference shown beside it; the bands are inclusive; paired differences are computed against all five references; other items means the same context, sensor and category and another object, and in the DEV rows each scene has its own object, so this is leave-one-item-out (STATUS_R3f).
- Scope: the project rule that headline numbers are for plate scenes only could not be applied, because the plate or bowl status of the 46 scenes is not in the inputs of this stage (see 1.1, Limits); every table is over all 46 items.
- Open before any push: `results/par_recon/r3/items.csv`, `results/par_recon/r3/cat/items_cat.csv` and `results/par_recon/r3/layers_items.csv` repeat MetaFood3D-derived true volumes (items_cat.csv also object names), so a licence check is due; this section copies scores, differences and ratios from the tables, not those files (status).
