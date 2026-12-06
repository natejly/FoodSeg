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
