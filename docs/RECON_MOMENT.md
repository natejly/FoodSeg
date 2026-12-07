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
