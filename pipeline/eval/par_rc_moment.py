"""par_rc_moment: the PURE core of stage 3 of track PAR/recon, "moments of the height map instead of extremes, a fullness ratio from the SAM 3D shape, and repaired fusion"
(docs/RECON_MOMENT.md).  Section 0 of that document is the planner's declaration (D1 to D8, gates G1 to G5) and binds every definition, amended by its dated notes A3.1 to A3.5; this docstring is the worker's reading where
that text is silent or ambiguous.  Arrays in, arrays out: no file is read, nothing of MAIN's code is imported, no trimesh (numpy and scipy only).  The data stage reuses
`par_recon_extent` for the scoring (bootstrap over categories, score = the worse sensor's median); this module only takes a scoring function as an argument.

Units.  Lengths in metres, volumes in m^3 (the data stage multiplies by 1e6 for mL; the log-blend floor of 1 mL is `FLOOR_M3`), angles in degrees at the interface.  The constants of the
declaration are in metres: c = 0.002, the 2 mm floor, the 8 mm z-buffer tolerance (A3.4 point 2; it was 3 mm in D3 and A3.3).

Functions (D numbers are those of the declaration).
    D2  envelope(uv, h, c, stat, h_min) -> Envelope(A, V_env, h99, L, W, n_cells, n_empty), stat = "max", "mean" or "bmax" (the block maximum of A3.4 point 1, R19);  footprint_heights(...) -> Grid(origin, F, H, n_empty) (the arrays behind it, for tests)
    D3  sample_surface(verts, faces, n, seed, outward) -> points, face normals;  visible_mask(points, T_cw_list, K, size, tau, pose, refine) -> bool mask (no normals: A3.3 point 2; tau = 8 mm: A3.4 point 2);
        PAIRS / PAIR_SPEC / PAIR_NAME (the four operator pairs of A3.4 point 3: a TOP-BMAX, b VIS-BMAX, c VIS-MAX, d VIS-MEAN), ADMISSIBLE_PAIRS (the pairs that passed gate G2b, R20), LEGACY_PAIR (R20)
    D4  level(verts, faces, down, facet_deg, down_deg, min_area_frac, rule) -> R, angle_deg, info;  mesh_volume, mesh_volume_centroid, closure
    D5  scan_envelope(P, n, d_item, pair) / mesh_envelope(points, up, mask, stat) (the dense building block) / fullness(points, vol, up, pair, vis, n_P, dense) -> Fullness(rho, V_env, A, h99, L, W, n_cells, n_empty,
        m, n_pool, n_vis, n_draws) = the density matched fullness of A3.3 point 1 (R17; `match_size`; the pool of a true shape is given directly as points);
        seat_translation(verts, n, d_item, item_xy);  view_stats(verts, faces, vol, n, d_item, item_xy, cams, n_P, ...) = level -> seat -> sample -> visibility -> density matched fullness of every pair,
        raw and levelled, for ONE view (the sequence of D3 to D5 in one place);
        cell_arms(scan, views, carve, w, delta) -> P_env, P_rho0, P_rho, P_ext, P_ext3, PB075 (+ n of usable views; with delta also P_env_d, P_rho_d, PB075_d, P_ext_d);  blend_volumes (the log-blend, the only
        form);  rho_true / po_rho (the oracle line)
    A3.1  loco_delta / delta_table (delta in metres from the mm columns of results/par_recon/r2a/items.csv), repair_venv, repair_envelope, repair_h99 (R18)
    D5/D6  kappa_table / loco_kappa / apply_kappa;  choose_pair / loco_pairs (the 0.3-point rule among the ADMISSIBLE pairs, R13, R20);  score_median (the default scoring function)
    D7  v1_volume(occ, p), fuse(stack, rule), column_envelope(occ, p, axis), signed_distance(occ), plan_height_scales / scale_plan_height (PF_lev)

Readings (numbered; the data stage and the document refer to them by number).
R1  Frames.  `up` (= n) is the unit vertical of the frame the points are in; the horizontal basis is `baseline_row`'s: u2 = n x [1,0,0] (or n x [0,1,0] when |n_x| >= 0.9), normalised, v2 = n x u2.
    Plan coordinates are (x . u2, x . v2); scan heights are x . n + d_item (D1); mesh heights are x . up minus the smallest x . up of ALL samples of the mesh (TOP set), also for the VIS set.
R2  Floor.  "Points at or below 2 mm are dropped": a point is kept if h > h_min, h_min = 0.002 m, a parameter apart from c (the c = 1.5 and 3 mm sensitivities of the declaration keep the 2 mm floor).
R3  Cells.  Cell index = floor(coordinate / c) of the plan coordinates as given, so the cell grid is anchored at the origin of the plan coordinates, not at the point set (the result carries a
    discretisation phase; see the discretisation paragraph below).  Non-finite points are dropped.
R4  Footprint.  The occupied cells are padded with 3 empty cells on every side (so that the array border does not erode the closing), closed once with the full 3 x 3 element (scipy binary_closing,
    structure ones((3, 3))), then `binary_fill_holes` with scipy's default structure (a hole is a background region that cannot reach the border through 4-neighbour steps).
R5  Fill.  A cell of F without a point takes the mean of those of its 4 neighbours that hold a value (from a point or from an earlier pass), at least one; passes are synchronous (a pass reads the
    values at its start); at most 50 passes; the loop stops early when no cell is left or a pass adds nothing.  Cells still empty count 0 in V_env and in h99 (percentile of H over F) and are counted.
    With stat "bmax" "a cell of F without a point" reads "a cell of F whose 3 x 3 block holds no point" (R19).
R6  Axes.  L, W = (98th minus 2nd percentile, numpy linear) / 0.96 of the F cell centres projected on the eigenvectors of their 2 x 2 covariance (largest eigenvalue first = L); for a footprint with
    equal variances (a square, a disc) the axes are arbitrary; fewer than 2 cells give NaN.
R7  Sampler.  Own area-weighted sampler: face drawn by the inverse cdf of the cumulative areas, barycentric weights by the square-root rule, numpy default_rng(seed).  This is not the sampler of MAIN's
    S_ext (trimesh); the identity gate uses MAIN's own function.  Normals = unit face normals by the winding (right-hand rule); with outward=True a CLOSED, consistently wound mesh with negative signed
    volume gets its normals flipped, an open mesh keeps its winding (the data stage must check that SAM meshes are wound outward).
R8  Visibility (D3, replaced by A3.3 point 2; tolerance 8 mm by A3.4 point 2).  POSE: T_cw is read as CAMERA-TO-WORLD (x_world = R x_cam + t, camera centre = t, OpenCV camera axes x right, y down, z forward) because FACTS Q1(a) quotes MAIN's
    `sam_to_world` as `pc @ T_cw[:3,:3].T + T_cw[:3,3]`, which maps camera coordinates to world; pose="w2c" reads the matrix the other way.  The data stage must verify this against MAIN's `Frame`
    (the item points must project into the image with depths that agree with the depth image).  `size` = (width, height) of the image whose intrinsics K are given (the depth image: K must be scaled to it).
    Per frame: a sample with z > 0 that projects inside the image (0 <= u < width, 0 <= v < height) has the refined pixel (floor(4u), floor(4v)); every such sample writes z to the 3 x 3 block of refined pixels around its
    own (minimum kept, blocks clipped at the border of the refined grid); a sample is visible in the frame if z <= buffer(own refined pixel) + tau (8 mm); visible in the capture if visible in at least one frame.
    Without normals there is no facing test (the true shape: bare samples of one surface); with `normals` (a mesh's face normals) a sample must also face the frame's camera in that frame (A3.5 point 2, R21).  Properties of the buffer rule (measured; tests in pipeline/tests/test_par_rc_moment.py, outputs in r3/pytest_*.txt): (i) the block is 3 refined pixels wide, so the pool
    must be dense against it: at the real depth image (2.7 mm pixels at 0.5 m, block 2.0 mm) pools of 0.3 to 0.5 mm spacing are closed, but with 0.2 mm pixels and a pool of 0.37 mm spacing the buffer has holes and every
    back-surface sample is marked visible (share 1.000 instead of 0.829); (ii) at the real pixel size the 3 mm tolerance of A3.3 cut the grazing samples: the visible share of a sphere of R = 40 mm under a ring of 24 cameras at
    45 degrees and 0.5 m was 0.7255 against the closed form 0.8241 (-9.87 points; exact facing union 0.8247, loss 9.93 points, leak 0.000) for 200 000 random samples; with the 8 mm tolerance of A3.4 point 2 the share is 0.8224
    (-0.18 points; leak 0.068 points, loss 0.302 points of the pool), 0.8212 for a lattice of 0.5 mm spacing (-0.30) and 0.8223 for random samples at that density (-0.18), so the declared 2 points are met; (iii) the cost of 8 mm: the
    underside of a body within 8 mm of its top surface along the line of sight counts as visible, near the visible edges of a thick body (G2b leak, the share of VIS that is not exactly visible: 6.4 % of VIS for the tilted box, 6.8 % for
    the box, 10.5 % for the dome, 14.3 % for the mushroom, 0.08 % for the sphere) and everywhere for the 6 mm slab (44.1 %, every sample of the pool marked visible); the pairs on the block maximum do not depend on it
    (R19, R20); (iv) with fine pixels the leak is larger: 0.5 mm pixels (block 0.375 mm) with a lattice pool give a share 2.82 points above the closed form at 8 mm (0.8574 against 0.8292, D = 0.6 m).
R9  Levelling (D4).  Hull triangles come from Qhull (outward normals from its equations); triangles with area below 1e-12 of the largest are skipped.  A facet keeps the normal of its first (largest)
    triangle (the seed); a triangle joins the first facet, in order of creation, whose seed normal is within `facet_deg` (`facet_groups`: the equivalent seed-centric greedy with a KD-tree, tested against the literal loop); facet area = sum of its triangles' areas; its polygon = the 2-D convex hull of
    its vertices projected along the seed normal; the centre of volume projected along the seed normal must fall inside it (on the boundary counts as inside, tolerance 1e-9 of the polygon's size).
    Candidates = resting facets with angle(seed normal, down) <= down_deg and area >= min_area_frac of the hull's total area; rule "largest" takes the largest area (ties: the smaller angle), rule
    "nearest" (the labelled sensitivity) the smallest angle (ties: the larger area).  The rotation turns the seed normal onto `down` about the axis normal x down; `down` = -n of the placed frame, given as
    a vector in the frame of `verts`.  The returned R acts as verts @ R.T (about the origin; the horizontal position is irrelevant to everything D3 measures).  No candidate: identity, angle 0.
R10 Centre of volume (changed by A3.5 point 4).  `level` uses the centre of volume of the CONVEX HULL of the vertices (signed tetrahedra about the vertex mean over the hull triangles, oriented outward), always; `info["centre"]` is
    "hull".  Before A3.5 a closed, consistently wound mesh (CLOSED = every undirected edge shared by exactly two faces AND no directed edge used twice, `closure`) used its own signed-tetrahedra centre; for a double wall
    that is the wall's, not the solid's (a wall that is 0.3 mm thick on one side and 2.4 mm on the other moves it by V_in x 1 mm / V_shell, about 8 mm for a box with a 1.4 mm wall).  `mesh_volume_centroid` and `closure` stay as functions.
R11 Arms (D5).  A view is usable for an arm if the quantities that arm uses are finite and positive; an arm needs at least 3 usable views (MIN_VIEWS), else NaN.  P_rho0 / P_rho = V_env(P) x median over
    views of rho_i = V_i / V_env(M_i) (median of ratios, V_env(P) common to all views); P_ext, P_ext3 = median over views of VOLUMES (not the cube of a median scale), s_i^3 V_i with
    s_i^3 = ((h99_P / h99_M)(L_P / L_M))^1.5, and V_i (L_P / L_M)(W_P / W_M)(h99_P / h99_M).  V_i is the volume at the scale s0 (the caller multiplies SAM 3D's local volume by s0^3).
R12 PB075 (A3.3 point 3).  The declaration writes "0.75 x P_rho + 0.25 x the carve volume"; the planner's note says it is the owner's blend in its own form, MAIN's log-blend (par_recon_extent.log_blend:
    exp(w ln F(va) + (1 - w) ln F(vb)), F = max(., 1 mL)).  `blend_volumes(v_main, v_other, w)` is that form and the only one: the linear formula is not in the module and `cell_arms` has no blend option.
R13 Pair choice (D6, confirmed by A3.3 point 4, restricted to the admissible pairs by A3.4 point 5).  `choose_pair(..., admissible=ADMISSIBLE_PAIRS)`: best = the smallest score among the ADMISSIBLE pairs, taken in the order (a), (b),
    (c), (d) whatever the order of the argument (an unknown name, the legacy TOP-MAX included, or an empty list raises: with no admissible pair the stage stops and the planner decides); the pair is the EARLIEST of them whose
    score is within `tol` = 0.3 (strictly below, as D6 says "below 0.3") of best; a pair that is not admissible neither wins nor lowers the best; the test plants the scores 5.0, 4.8, 4.55: the pair is b, where a tournament
    would say c.  The default scoring function `score_median` is the point score of `par_recon_extent.Scorer` (the larger of the sensors' medians of the absolute percentage error); non-finite volumes are skipped.
R14 Fusion (D7).  `fuse` takes a stack (views first) of signed distances (float) or occupancies (bool, read as +1 / -1).  "mean": sum > 0 (MAIN's acc / n > 0); "median": numpy median > 0 (an even
    number of views averages the two middle values, so a tie of occupancies is decided by the distances); "majority": more than half of the views have value > 0 (a tie is empty).  `v1_volume`: the mean of
    the count and of the count after one erosion with the 18-neighbourhood (generate_binary_structure(3, 2), border value 0), times p^3.  `column_envelope`: the height axis is the last axis; a column
    contributes ((k_top + 1) p - p / 2) p^2 with k_top the index of its highest occupied voxel.

R15 Seat.  `seat_translation` is MAIN's fusion seat (vertex-mean plan position onto the mean plan position of ALL item points, lowest VERTEX onto the item plane) as a translation of the world frame;
    D3 says the visibility test uses a SAM mesh seated that way.  The plan basis is `horizontal_basis(n)`; the data stage must check that it is the (u2, v2) of MAIN's `Grid`.
R16 View statistics.  `view_stats` fixes the order for one view: LEV from the mesh alone (`down` = -n) -> for raw and levelled: seat, draw the pool on the unseated mesh and add the seat vector, visibility mask over
    the capture's frames (R8), density matched fullness of every pair (R17).  The levelled mesh is rotated about the world origin (irrelevant: it is re-seated).  Without `cams` or `n_P` it raises unless dense=True.
R17 Density matching (A3.3 point 1; the pairs of A3.4 point 3).  `n_P` = len(P), the number of item points of the cell (D1); the scan side is unchanged.  Mesh side per pair: the source is VIS (pairs b, c, d) or the whole pool (pair a); m = `match_size`
    (b, c, d: min(n_P, |VIS|); a: min(round(n_P |pool| / |VIS|), |pool|) with Python's round, |VIS| = 0 giving |pool|); the draws are `default_rng(seed).permutation(len(source))[:m]` for the seeds 0 to 15 (without
    replacement; a permutation prefix rather than `choice`, so that the stream does not depend on numpy's `choice` internals); each draw goes through `envelope` with heights from the lowest of ALL pool samples (R1);
    A, V_env, h99, L, W (and n_cells, n_empty, as floats) are plain means over the draws (NaN propagates); rho = V(M) / mean V_env.  When m covers the whole source, or is 0, there is one evaluation (n_draws = 1).  The
    counts m, |pool|, |VIS| are returned.  The true shape enters as its pool of samples (`fullness` takes points, no faces) with the mask of `visible_mask` on those points.  dense=True is the pre-A3.3 reading (every
    sample of the set enters) for tests of the algebra and is never a default.  The VIS pairs share their draws (same source, same seeds), so V_env of (d) never exceeds that of (c), nor that of (c) that of (b).
R18 Repair (A3.1).  delta is in METRES inside the core: `loco_delta(t3_mm, sd_top_med_mm, cat, group, held)` = the median over the rows of the other categories of (T3_mm - sd_top_med_mm) times 1e-3, one value per
    `group` label (the cell's sensor, rung and mask source; the rows of `held` are masked before the median, so neither its T3 nor its signed distances can enter its delta); V_env_d = V_env + delta x A and h99_d = h99 +
    delta (`repair_venv`, `repair_envelope`, `repair_h99`).  `cell_arms(.., delta=)` adds P_env_d, P_rho_d (= P_env_d x the median ratio of P_rho), PB075_d (log-blend of P_rho_d with the carve volume), P_ext_d (h99_d on
    the scan side, L unchanged) and n_P_ext_d; P_envk_d and PO_rho_d are `apply_kappa` / `po_rho` applied to the repaired V_env.  The pair is chosen on the unrepaired PO_rho (D6); the fusion variants are not repaired.
R19 Block maximum (A3.4 point 1; stat = "bmax").  The cell value is the largest height among the points of the 3 x 3 block of cells centred on the cell (the cell itself included; cell index of R3), for every cell of the footprint F whose
    block holds a point; the other cells of F (a filled hole wider than the block) take the fill rule of R5, the cells with a value being those with a point in their block.  F is the footprint of R4 for every statistic: bmax changes heights
    and never the footprint, and a cell outside F whose block holds a point is not added.  The floor of R2 acts on the points before the blocks are formed; h99, L and W are those of the same H over the same F.  Why: at a scan's
    density (one to three points per 2 mm cell) a cell often holds no point of the top surface; the cell maximum of a mesh pool then takes an UNDERSIDE sample, which a scan never has, so the mesh's envelope comes out too small and
    its fullness too large; a block of seven to thirty points no longer depends on whether the cell itself holds a top point.  Cost: sloped cells are overstated by about one cell width times the slope, on both sides alike (tests:
    literal loop, hand-made grids, the ramp, the sphere).
R20 Pairs and admissibility (A3.4 points 3 and 5).  PAIRS = a TOP-BMAX (scan bmax | density matched draw from the whole pool, bmax), b VIS-BMAX (bmax | draw from VIS, bmax), c VIS-MAX (max | draw from VIS, max), d VIS-MEAN
    (mean | draw from VIS, mean), in the order of preference of D6; VIS is the buffer rule of R8 (8 mm), the matching is R17.  The pair (a) of A3.3, TOP-MAX, is dropped: its name `LEGACY_PAIR` = "TOP-MAX" is still accepted
    by `pair_spec`, `scan_envelope`, `fullness`, `match_size` so that the dense algebra of gate G2a (G2a values are those of the cell maximum) can run, but it is not in PAIRS, `view_stats` has no default for it and `choose_pair`
    raises on it.  A pair is ADMISSIBLE if it passes gate G2b on all six shapes (the median of 20 signed errors within 1.5 % of the true volume).  `ADMISSIBLE_PAIRS` is that list as measured with numpy 2.2.6 and
    1.26.4 (r3/g2b_report_a34.txt; a test compares the constant with the table), the default of the `admissible` argument of `choose_pair` and `loco_pairs`; a pair that is not admissible is still computed and reported by the data
    stage as labelled sensitivity.  A3.5 point 5 adds the gate at the capture's real geometry (R21); a pair must pass both gates, (a) and (b) do, so `ADMISSIBLE_PAIRS` stays ("a", "b").
R21 Double walls (A3.5).  SAM 3D's meshes are double walls (closed, one connected surface of about twice the area of the solid's skin, the two walls about 1.4 mm apart, signed volume 5 to 10 % of the filled
    volume).  (1) V(M) stays MAIN's filled local volume; the signed volume of the mesh is never used.  (2) Visibility of a MESH: `visible_mask(.., normals=)` = the buffer rule AND (camera centre - x) . normal > 0 in
    the same frame; `view_stats` passes the face normals of its pool by DEFAULT (`facing=True`; `facing=False` is the buffer rule alone of A3.4, a labelled sensitivity).  `fullness` takes the mask from its caller and
    passes no normals itself: the mask of a mesh pool comes from `view_stats` (or `visible_mask(.., normals=)`), that of the true shape (bare samples of one surface) from `visible_mask` without normals, as before.
    (3) Density matching uses that VIS for every pair (R17): (b) draws n_P points from VIS, (a) draws m = min(round(n_P |pool| / |VIS|), |pool|) points from the whole pool.  (4) `level` uses the hull's centre (R10).
    (5) Gate G2b at the capture's real geometry (24 cameras at 45 degrees and 0.235 m, image 256 x 192, fx = fy = 191.9, 1.22 mm per pixel; seven shapes: the six of A3.4 and the sphere of R = 40 mm as a double wall,
    a second sphere 1.4 mm inside wound inward, V(M) = the filled sphere, its scan that of the plain sphere; pairs (a) and (b); r3/g2b_report_a35_np<numpy version>.txt).  Measured with numpy 2.2.6: the median signed
    error over 20 scans is within 0.13 % on all 14 rows (the largest: the dome, pair (a), +0.13 %; the double-walled sphere +0.03 % and +0.00 %), so both pairs pass.  With the facing test the VIS of every single-walled
    shape is the exactly visible set (leak and loss 0.00 %); on the double wall VIS holds 357 inner-wall samples of 81 884 (0.44 %: far-wall samples, which face the camera, seen through holes of the buffer where the
    pixel holds no near-wall sample; 72 137 inner-wall samples without the facing test).  Diagnostic, not the gate: the buffer rule alone on the mesh side is within 0.94 % at the real geometry (the double-walled sphere
    +0.94 % and +0.91 %, the slab +0.44 %, the dome +0.34 %).  A pool that is sparse against the buffer's block lets more of the far wall through (12 % of the inner wall at 100 000 samples, 0.4 % at 200 000, none at 800 000).

Discretisation (measured; numbers in /home/nate/data/foodseg_par/recon/r3/{explore,g2_report}.txt and STATUS_R3.md).  The footprint is the set of cells that a point touches, so a dense sample set
overcounts the area by about (c / 2) x perimeter, and the cell maximum overcounts the cell mean of a sloped surface by about (c / 2)(|g_x| + |g_y|).  Both make V_env too big, so rho too small, by an amount
that scales with c / size (a sphere at c = 2 mm: -5.6 % at R = 40 mm, -2.1 % at 100 mm, -0.5 % at 200 mm; a box off the cell grid: rho = L W / (n_x n_y c^2)).  The cell maximum also depends on the
number of samples per cell, so rho of a mesh depends on the sampling density: a scaled copy must be sampled at the same density per m^2 to compare (N = 200 000 is a fixed number, not a fixed density).
The declaration's G2 tolerances (1 %, 2 %) are therefore met by a correct implementation only for shapes of about 100 cells and more (gate G2a: the tests use such shapes and the dense algebra, dense=True, with the
legacy pair TOP-MAX, and separate tests record the effect at food size).  The density matching of A3.3 (R17) puts both sides of the ratio at the scan's density; gate G2b measures the closed loop at food size (six shapes,
four pairs, 20 synthetic scans of 4600 points; table in r3/g2b_report_a34_np<numpy version>.txt).  Measured with numpy 2.2.6 (median signed error over the 20 scans): (a) TOP-BMAX and (b) VIS-BMAX are within 0.44 % of the true
volume on all six shapes (the largest: the slab +0.44 %, the dome +0.34 % and +0.33 %) and are admissible; (c) VIS-MAX fails on the tilted box (+2.03 %) and on the slab (+8.26 %); (d) VIS-MEAN fails on the tilted box
(+3.32 %), the mushroom (+1.55 %) and the slab (+16.47 %).  With the exact visible set of the pool on the mesh side every pair is within 0.13 % on every shape, so the failures of (c) and (d) come from the buffer rule's
leak (R8 (iii)); a possible mechanism (not tested): the leak inflates |VIS| and thins the draw on the top surface, and the cell maximum and the cell mean depend on the density while the block maximum does not.  The
visible share at the real pixel size is in R8.
"""
from __future__ import annotations

import math
from typing import Callable, Mapping, NamedTuple, Sequence

import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import ConvexHull, cKDTree

C_DEFAULT = 0.002           # D2: plan cell side (m)
H_MIN = 0.002               # D2: points at or below this height are dropped (m)
FILL_PASSES = 50            # D2: passes of the neighbour fill
PAD = 3                     # empty cells around the footprint grid
MAX_CELLS = 40_000_000      # a footprint grid larger than this is refused (a stray point far away)
TAU = 0.008                 # A3.4 point 2: depth tolerance of the point z-buffer (m); it was 3 mm in D3 and A3.3
REFINE = 4                  # A3.3 point 2: the depth buffer lives on the image grid refined this many times in each direction
N_DRAWS = 16                # A3.3 point 1: random draws per mesh-side statistic (seeds 0 to 15)
DRAW_SEEDS = tuple(range(N_DRAWS))
N_SAMPLES = 200_000         # D3
MIN_VIEWS = 3               # D5 (MAIN's rule)
FLOOR_M3 = 1.0e-6           # 1 mL, the floor of the log blend
STATS = ("max", "mean", "bmax")                                                       # cell statistics of the envelope operator (bmax = the block maximum of A3.4 point 1, R19)
PAIRS = ("a", "b", "c", "d")                                                          # A3.4 point 3, in the order of preference of D6 (R20)
PAIR_SPEC = {"a": ("bmax", False), "b": ("bmax", True), "c": ("max", True), "d": ("mean", True)}     # pair -> (cell statistic, visible samples only)
PAIR_NAME = {"a": "TOP-BMAX", "b": "VIS-BMAX", "c": "VIS-MAX", "d": "VIS-MEAN"}
LEGACY_PAIR = "TOP-MAX"                                                               # the pair (a) of A3.3, dropped by A3.4 point 3: reachable only by this explicit name (the dense algebra of the tests, R20)
LEGACY_SPEC = {LEGACY_PAIR: ("max", False)}
ADMISSIBLE_PAIRS = ("a", "b")                                                             # the pairs that pass gate G2b on all six shapes (A3.4 point 5, R20); the default of `choose_pair`
TIE_TOL = 0.3               # D6: points of score
NAN = float("nan")


class Envelope(NamedTuple):
    A: float
    V_env: float
    h99: float
    L: float
    W: float
    n_cells: int
    n_empty: int


class Grid(NamedTuple):
    origin: tuple            # absolute cell index of array position [0, 0]
    F: np.ndarray            # footprint (bool)
    H: np.ndarray            # cell height (0 where empty)
    n_empty: int


class Fullness(NamedTuple):
    rho: float
    V_env: float             # mesh side, the mean over the draws (R17)
    A: float
    h99: float
    L: float
    W: float
    n_cells: float           # mean over the draws (an int when there is one evaluation)
    n_empty: float
    m: int = 0               # points of one draw (dense: the points of the set used)
    n_pool: int = 0          # |pool|
    n_vis: int = -1          # |VIS| (-1: no visibility mask was given)
    n_draws: int = 1         # evaluations averaged (16, or 1 when m covers the whole source)


class ColumnEnvelope(NamedTuple):
    V_env: float
    A: float
    n_cols: int


# ------------------------------------------------------------------------------------------------------------------------------ small geometry
def unit(v) -> np.ndarray:
    v = np.asarray(v, float)
    nv = float(np.linalg.norm(v))
    if not nv > 0.0:
        raise ValueError("zero vector")
    return v / nv


def horizontal_basis(n) -> tuple[np.ndarray, np.ndarray]:
    """R1: (u2, v2) as in MAIN's `baseline_row`."""
    n = unit(n)
    u2 = np.cross(n, [1.0, 0.0, 0.0] if abs(n[0]) < 0.9 else [0.0, 1.0, 0.0])
    u2 = u2 / np.linalg.norm(u2)
    return u2, np.cross(n, u2)


def rotation_between(a, b) -> np.ndarray:
    """The smallest rotation that turns the unit vector a onto the unit vector b (Rodrigues; a and b must not be opposite)."""
    a, b = unit(a), unit(b)
    v, cth = np.cross(a, b), float(a @ b)
    if cth < -1.0 + 1e-12:
        raise ValueError("opposite vectors")
    K = np.array([[0.0, -v[2], v[1]], [v[2], 0.0, -v[0]], [-v[1], v[0], 0.0]])
    return np.eye(3) + K + K @ K / (1.0 + cth)


# ------------------------------------------------------------------------------------------------------------------------------ D2 envelope
def footprint_heights(uv, h, c: float = C_DEFAULT, stat: str = "max", h_min: float = H_MIN) -> Grid:
    """D2 steps (1) to (3): the footprint F (R4), the cell heights H (stat of the cell's points, then the neighbour fill R5; 0 where still empty) and the number of cells still empty.  stat = "max" or "mean"
    of the cell's own points, or "bmax" (A3.4 point 1, R19): the largest height of the points of the 3 x 3 block of cells centred on the cell, for the cells of F whose block holds a point (F itself is
    the same footprint for every stat); the other cells of F take the fill rule."""
    if stat not in STATS:
        raise ValueError(f"stat must be one of {STATS}, not {stat!r}")
    uv = np.asarray(uv, float).reshape(-1, 2)
    h = np.asarray(h, float).reshape(-1)
    keep = (h > h_min) & np.isfinite(uv).all(1)
    uv, h = uv[keep], h[keep]
    if len(h) == 0:
        return Grid((0, 0), np.zeros((0, 0), bool), np.zeros((0, 0)), 0)
    ij = np.floor(uv / c).astype(np.int64)
    lo = ij.min(0) - PAD
    shape = (ij.max(0) - lo + 1 + PAD).astype(np.int64)
    if int(shape[0]) * int(shape[1]) > MAX_CELLS:
        raise ValueError(f"footprint grid of {tuple(shape)} cells is too large")
    nx, ny = int(shape[0]), int(shape[1])
    flat = (ij[:, 0] - lo[0]) * ny + (ij[:, 1] - lo[1])
    order = np.argsort(flat, kind="stable")
    fs, hs = flat[order], h[order]
    first = np.flatnonzero(np.r_[True, fs[1:] != fs[:-1]])
    cell = fs[first]
    if stat == "mean":
        val = np.add.reduceat(hs, first) / np.diff(np.r_[first, len(fs)])
    else:                                                       # "max", and the per-cell first step of "bmax"
        val = np.maximum.reduceat(hs, first)
    occ = np.zeros(nx * ny, bool)
    occ[cell] = True
    occ = occ.reshape(nx, ny)
    H = np.zeros(nx * ny)
    H[cell] = val
    H = H.reshape(nx, ny)
    F = ndi.binary_fill_holes(ndi.binary_closing(occ, structure=np.ones((3, 3), bool)))
    have = occ.copy()
    if stat == "bmax":                                          # A3.4 point 1 (R19): the block maximum for every cell of F whose 3 x 3 block holds a point; F is not changed
        block = ndi.maximum_filter(np.where(occ, H, -np.inf), size=3, mode="constant", cval=-np.inf)
        have = F & np.isfinite(block)
        H = np.where(have, block, 0.0)
    for _ in range(FILL_PASSES):
        need = F & ~have
        if not need.any():
            break
        Hv = np.where(have, H, 0.0)
        s = np.zeros((nx, ny))
        k = np.zeros((nx, ny))
        for ax in (0, 1):
            for sh in (1, -1):
                s += np.roll(Hv, sh, axis=ax)
                k += np.roll(have, sh, axis=ax)
        take = need & (k > 0)
        if not take.any():
            break
        H[take] = s[take] / k[take]
        have |= take
    n_empty = int((F & ~have).sum())
    H = np.where(F & have, H, 0.0)
    return Grid((int(lo[0]), int(lo[1])), F, H, n_empty)


def envelope(uv, h, c: float = C_DEFAULT, stat: str = "max", h_min: float = H_MIN) -> Envelope:
    """D2, steps (1) to (4): A = |F| c^2, V_env = c^2 x sum of H over F, h99, L, W (R6), the number of footprint cells and of cells still empty."""
    g = footprint_heights(uv, h, c, stat, h_min)
    nF = int(g.F.sum())
    if nF == 0:
        return Envelope(0.0, 0.0, NAN, NAN, NAN, 0, 0)
    vals = g.H[g.F]
    A = nF * c * c
    V = c * c * float(vals.sum())
    h99 = float(np.percentile(vals, 99))
    L = W = NAN
    if nF >= 2:
        ii, jj = np.nonzero(g.F)
        cen = np.stack([ii + 0.5, jj + 0.5], 1) * c
        x = cen - cen.mean(0)
        _, E = np.linalg.eigh(x.T @ x / nF)
        pl, pw = x @ E[:, 1], x @ E[:, 0]
        L = float((np.percentile(pl, 98) - np.percentile(pl, 2)) / 0.96)
        W = float((np.percentile(pw, 98) - np.percentile(pw, 2)) / 0.96)
    return Envelope(A, V, h99, L, W, nF, g.n_empty)


def pair_spec(pair: str) -> tuple[str, bool]:
    """(cell statistic, visible samples only) of an operator pair: one of PAIRS, or the explicit legacy name `LEGACY_PAIR` ("TOP-MAX", R20: the dense algebra of the tests only)."""
    if pair in PAIR_SPEC:
        return PAIR_SPEC[pair]
    if pair in LEGACY_SPEC:
        return LEGACY_SPEC[pair]
    raise ValueError(f"operator pair must be one of {PAIRS} (or the explicit legacy name {LEGACY_PAIR!r}), not {pair!r}")


def scan_envelope(P, n, d_item: float, pair: str = "a", c: float = C_DEFAULT, h_min: float = H_MIN) -> Envelope:
    """D1 + D2 on the scan side: ENV(P; stat of the pair) with h = x . n + d_item and the plan axes of `horizontal_basis`."""
    stat, _ = pair_spec(pair)
    P = np.asarray(P, float).reshape(-1, 3)
    n = unit(n)
    u2, v2 = horizontal_basis(n)
    return envelope(np.stack([P @ u2, P @ v2], 1), P @ n + d_item, c, stat, h_min)


def mesh_envelope(points, up, mask=None, stat: str = "max", c: float = C_DEFAULT, h_min: float = H_MIN) -> Envelope:
    """D3 + D2 on the mesh side: heights from the lowest of ALL samples along `up` (the mesh stands on the plane); `mask` (VIS) selects the samples that enter the envelope."""
    P = np.asarray(points, float).reshape(-1, 3)
    up = unit(up)
    z = P @ up
    h = z - float(z.min())
    u2, v2 = horizontal_basis(up)
    uv = np.stack([P @ u2, P @ v2], 1)
    if mask is not None:
        sel = np.asarray(mask, bool)
        uv, h = uv[sel], h[sel]
    return envelope(uv, h, c, stat, h_min)


def match_size(pair: str, n_P: int, n_pool: int, n_vis: int) -> int:
    """A3.3 point 1 (R17, pairs of A3.4 point 3): the number m of mesh-side points of one draw for a scan of n_P item points.  Pairs drawn from VIS ((b) VIS-BMAX, (c) VIS-MAX, (d) VIS-MEAN): m = min(n_P, |VIS|).
    The pair drawn from the whole pool ((a) TOP-BMAX; also the legacy TOP-MAX): m = min(round(n_P x |pool| / |VIS|), |pool|), so that the visible part of the surface carries about n_P points (`round` is
    Python's; |VIS| = 0 gives |pool|, the formula's limit)."""
    _, use_vis = pair_spec(pair)
    n_P, n_pool, n_vis = int(n_P), int(n_pool), int(n_vis)
    if n_P <= 0:
        return 0
    if not use_vis:
        return n_pool if n_vis <= 0 else min(int(round(n_P * n_pool / n_vis)), n_pool)
    return min(n_P, n_vis)


def _plan_heights(points, up) -> tuple[np.ndarray, np.ndarray]:
    """Plan coordinates (x . u2, x . v2) and heights above the lowest of ALL the samples along `up` (R1)."""
    P = np.asarray(points, float).reshape(-1, 3)
    up = unit(up)
    z = P @ up
    u2, v2 = horizontal_basis(up)
    return np.stack([P @ u2, P @ v2], 1), z - float(z.min())


def fullness(points, vol: float, up, pair: str = "a", vis=None, c: float = C_DEFAULT, h_min: float = H_MIN, n_P: int | None = None, dense: bool = False,
             seeds: Sequence = DRAW_SEEDS) -> Fullness:
    """D5 with the density matching of A3.3 point 1 (R17): rho = vol / V_env for one placed mesh OR one true shape given directly as its pool of samples `points` (no faces needed), volume `vol` (m^3, same
    scale), one operator pair.  `vis` = the visibility mask of the pool (`visible_mask`); `n_P` = the number of the scan's item points of the cell.  The mesh-side statistics (A, V_env, h99, L, W) are the mean over
    the draws of `match_size` points (default seeds 0 to 15, without replacement, from VIS for the pairs (b), (c) and (d) and from the pool for the pair (a)); heights are measured from the lowest of ALL pool samples;
    the counts m, |pool|, |VIS| and the number of evaluations are returned with them.  Without `n_P` or without `vis` this raises: `dense=True` is the dense algebra (every sample of the set enters, one
    evaluation) for tests of the algebra on shapes and is never a default of the data path.  `vis` comes from the caller and `fullness` passes no normals itself (R21): the mask of a MESH pool comes from `view_stats`
    (facing test with the face normals by default, A3.5 point 2) or `visible_mask(.., normals=)`, that of a true shape's bare points from `visible_mask` without normals; |VIS| enters the size of every pair's draw."""
    stat, use_vis = pair_spec(pair)
    P = np.asarray(points, float).reshape(-1, 3)
    n_pool = len(P)
    if use_vis and vis is None:
        raise ValueError(f"pair {pair!r} ({PAIR_NAME[pair]}) needs the visibility mask")
    if dense:
        e = mesh_envelope(P, up, vis if use_vis else None, stat, c, h_min)
        n_vis = -1 if vis is None else int(np.asarray(vis, bool).sum())
        rho = float(vol) / e.V_env if e.V_env > 0.0 else NAN
        return Fullness(rho, e.V_env, e.A, e.h99, e.L, e.W, e.n_cells, e.n_empty, n_vis if use_vis else n_pool, n_pool, n_vis, 1)
    if n_P is None or vis is None:
        raise ValueError("density matching (A3.3) needs n_P, the number of the scan's item points, and the visibility mask of the pool (|VIS| enters the sample size of every pair); "
                         "dense=True is the dense algebra of the tests, not the data path")
    vis = np.asarray(vis, bool).reshape(-1)
    if len(vis) != n_pool:
        raise ValueError("the visibility mask needs one entry per sample of the pool")
    n_vis = int(vis.sum())
    m = match_size(pair, n_P, n_pool, n_vis)
    source = np.flatnonzero(vis) if use_vis else np.arange(n_pool)
    uv, h = _plan_heights(P, up)
    if m == 0 or m >= len(source):
        draws = [source[:m]]
    else:
        draws = [source[np.random.default_rng(int(s)).permutation(len(source))[:m]] for s in seeds]
    envs = [envelope(uv[d], h[d], c, stat, h_min) for d in draws]

    def avg(name):
        return float(np.mean([getattr(e, name) for e in envs]))

    V = avg("V_env")
    rho = float(vol) / V if V > 0.0 else NAN
    return Fullness(rho, V, avg("A"), avg("h99"), avg("L"), avg("W"), avg("n_cells"), avg("n_empty"), m, n_pool, n_vis, len(envs))


# ------------------------------------------------------------------------------------------------------------------------------ meshes: closure, volume, sampler
def closure(faces) -> tuple[bool, bool]:
    """(watertight, oriented): every undirected edge shared by exactly two faces; no directed edge used twice.  A closed mesh for the signed tetrahedra is both (R10)."""
    F = np.asarray(faces, np.int64)
    if F.size == 0:
        return False, False
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    m = int(F.max()) + 1
    und = np.sort(e, axis=1)
    _, cnt = np.unique(und[:, 0] * m + und[:, 1], return_counts=True)
    return bool((cnt == 2).all()), bool(len(np.unique(e[:, 0] * m + e[:, 1])) == len(e))


def mesh_volume_centroid(verts, faces) -> tuple[float, np.ndarray]:
    """Signed volume (positive for outward winding) and centre of volume by signed tetrahedra with the vertex mean as apex; meaningful for closed meshes only."""
    V = np.asarray(verts, float)
    F = np.asarray(faces, np.int64)
    m0 = V.mean(0)
    a, b, c = V[F[:, 0]] - m0, V[F[:, 1]] - m0, V[F[:, 2]] - m0
    v6 = np.einsum("ij,ij->i", a, np.cross(b, c))
    s6 = float(v6.sum())
    if s6 == 0.0:
        return 0.0, np.full(3, NAN)
    return s6 / 6.0, ((a + b + c) * v6[:, None]).sum(0) / (4.0 * s6) + m0


def mesh_volume(verts, faces) -> float:
    """Signed volume by signed tetrahedra (for tests and for closed, consistently wound meshes only)."""
    return mesh_volume_centroid(verts, faces)[0]


def sample_surface(verts, faces, n: int = N_SAMPLES, seed: int = 0, outward: bool = True) -> tuple[np.ndarray, np.ndarray]:
    """R7: n area-weighted surface samples (n, 3) and their unit face normals (n, 3)."""
    V = np.asarray(verts, float)
    F = np.asarray(faces, np.int64)
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    cr = np.cross(b - a, c - a)
    area2 = np.linalg.norm(cr, axis=1)
    tot = float(area2.sum())
    if not tot > 0.0:
        raise ValueError("the mesh has no area")
    nrm = np.zeros_like(cr)
    pos = area2 > 0.0
    nrm[pos] = cr[pos] / area2[pos, None]
    if outward:
        watertight, oriented = closure(F)
        if watertight and oriented and mesh_volume(V, F) < 0.0:
            nrm = -nrm
    rng = np.random.default_rng(seed)
    cdf = np.cumsum(area2) / tot
    k = np.minimum(np.searchsorted(cdf, rng.random(n), side="right"), len(F) - 1)
    r1 = np.sqrt(rng.random(n))
    r2 = rng.random(n)
    P = (1.0 - r1)[:, None] * a[k] + (r1 * (1.0 - r2))[:, None] * b[k] + (r1 * r2)[:, None] * c[k]
    return P, nrm[k]


# ------------------------------------------------------------------------------------------------------------------------------ D3 visibility
def visible_mask(points, T_cw_list: Sequence, K, size, tau: float = TAU, pose: str = "c2w", refine: int = REFINE, normals=None) -> np.ndarray:
    """R8 (A3.3 point 2, A3.5 point 2): the samples that are visible in at least one frame.  Per frame the depth buffer lives on the depth image's grid refined `refine` (4) times in each direction; every sample
    writes its depth to the 3 x 3 block of refined pixels around its own (the minimum is kept; the part of a block beyond the grid is dropped); a sample passes the BUFFER rule if it projects inside the image and
    its depth is within `tau` (8 mm, A3.4 point 2; 3 mm in A3.3) of the buffer at its own refined pixel.  Without `normals` that rule alone decides (the true shape comes as bare samples of one surface).  With
    `normals` (one unit normal per sample, the face normals of a MESH, `sample_surface`; A3.5 point 2) a sample is visible in a frame only if it passes the buffer rule in that frame AND its normal faces that frame's
    camera, (camera centre - x) . normal > 0 (every sample writes to the buffer, facing or not; the test is applied to the sample's own frame): the near inner wall of a double wall (SAM 3D's meshes: a second wall 1.4 mm
    behind the first, inside the tolerance) faces away and fails it, the far inner wall faces the camera and fails the buffer.
    T_cw_list: 4 x 4 matrices (camera-to-world when pose == "c2w", world-to-camera when "w2c"); K: 3 x 3 intrinsics of the image of `size` = (width, height) (the depth image)."""
    if pose not in ("c2w", "w2c"):
        raise ValueError("pose must be 'c2w' or 'w2c'")
    if int(refine) < 1:
        raise ValueError("refine must be at least 1")
    X = np.asarray(points, float).reshape(-1, 3)
    Nrm = None
    if normals is not None:
        Nrm = np.asarray(normals, float).reshape(-1, 3)
        if len(Nrm) != len(X):
            raise ValueError("normals need one row per sample")
    K = np.asarray(K, float)
    Wd, Ht = int(size[0]), int(size[1])
    fx, fy, cx, cy = K[0, 0], K[1, 1], K[0, 2], K[1, 2]
    vis = np.zeros(len(X), bool)
    for T in T_cw_list:
        T = np.asarray(T, float)
        R, t = T[:3, :3], T[:3, 3]
        cam = t if pose == "c2w" else -(R.T @ t)                               # the camera centre in the world frame (x_cam = R x + t = 0 for the w2c reading)
        xc = (X - t) @ R if pose == "c2w" else X @ R.T + t
        z = xc[:, 2]
        with np.errstate(divide="ignore", invalid="ignore"):
            u = fx * xc[:, 0] / z + cx
            v = fy * xc[:, 1] / z + cy
        idx = np.flatnonzero((z > 1e-9) & (u >= 0) & (u < Wd) & (v >= 0) & (v < Ht))
        if idx.size == 0:
            continue
        ix = np.floor(u[idx] * refine).astype(np.int64)
        iy = np.floor(v[idx] * refine).astype(np.int64)
        x0, y0 = int(ix.min()) - 1, int(iy.min()) - 1                          # the buffer covers the samples' bounding box plus a margin of one refined pixel
        nx, ny = int(ix.max()) - x0 + 2, int(iy.max()) - y0 + 2
        if nx * ny > MAX_CELLS:
            raise ValueError(f"depth buffer of {nx} x {ny} refined pixels is too large")
        flat = (ix - x0) * ny + (iy - y0)
        zi = z[idx]
        order = np.argsort(flat, kind="stable")
        fs = flat[order]
        first = np.flatnonzero(np.r_[True, fs[1:] != fs[:-1]])
        buf = np.full(nx * ny, np.inf)
        buf[fs[first]] = np.minimum.reduceat(zi[order], first)                 # every sample writes its depth to its own refined pixel ...
        buf = ndi.minimum_filter(buf.reshape(nx, ny), size=3, mode="constant", cval=np.inf).reshape(-1)    # ... and to the 3 x 3 block around it
        ok = zi <= buf[flat] + tau
        if Nrm is not None:
            ok &= ((cam - X[idx]) * Nrm[idx]).sum(1) > 0.0                      # A3.5 point 2: the sample's normal faces this frame's camera
        vis[idx] |= ok
    return vis


# ------------------------------------------------------------------------------------------------------------------------------ D4 levelling
def _hull(V: np.ndarray):
    h = ConvexHull(V)
    tri = h.simplices.copy()
    nrm = h.equations[:, :3]
    cr = np.cross(V[tri[:, 1]] - V[tri[:, 0]], V[tri[:, 2]] - V[tri[:, 0]])
    flip = (cr * nrm).sum(1) < 0.0
    tri[flip] = tri[flip][:, [0, 2, 1]]
    cr = np.cross(V[tri[:, 1]] - V[tri[:, 0]], V[tri[:, 2]] - V[tri[:, 0]])
    return tri, nrm, 0.5 * np.linalg.norm(cr, axis=1)


def _inside_polygon(P2: np.ndarray, q: np.ndarray, rel_tol: float = 1e-9) -> bool:
    if len(P2) < 3:
        return False
    try:
        h2 = ConvexHull(P2)
    except Exception:
        return False
    scale = float(np.ptp(P2, axis=0).max())
    return bool(np.all(h2.equations[:, :2] @ q + h2.equations[:, 2] <= rel_tol * scale))


def facet_groups(nrm, area, facet_deg: float = 5.0, min_rel_area: float = 1e-12) -> tuple[np.ndarray, np.ndarray]:
    """R9: group triangles into facets by decreasing area; a triangle joins the FIRST facet (in order of creation) whose seed normal is within `facet_deg` of its own, else it starts a facet.
    Done as the equivalent seed-centric greedy (the earliest seed within the angle claims a triangle, and a seed exists only if no earlier seed is within the angle): the largest unclaimed triangle
    becomes a seed and claims every unclaimed triangle whose normal is within the angle, found by a KD-tree on the unit normals (chord 2 sin(angle / 2)).  Returns (label per triangle, -1 for the
    triangles skipped for their tiny area; the seed triangle of each facet).  Tested against the literal first-fit loop."""
    nrm = np.asarray(nrm, float)
    area = np.asarray(area, float)
    label = np.full(len(nrm), -1, np.int64)
    ok_idx = np.flatnonzero(area > min_rel_area * float(area.max())) if len(area) else np.zeros(0, np.int64)
    if len(ok_idx) == 0:
        return label, np.zeros(0, np.int64)
    tree = cKDTree(nrm[ok_idx])
    r = 2.0 * math.sin(math.radians(facet_deg) / 2.0)
    lab = np.full(len(ok_idx), -1, np.int64)
    seeds = []
    for pos in np.argsort(-area[ok_idx], kind="stable"):
        if lab[pos] >= 0:
            continue
        hit = np.asarray(tree.query_ball_point(nrm[ok_idx[pos]], r), np.int64)
        hit = hit[lab[hit] < 0]
        lab[hit] = len(seeds)
        seeds.append(ok_idx[pos])
    label[ok_idx] = lab
    return label, np.array(seeds, np.int64)


def level(verts, faces, down, facet_deg: float = 5.0, down_deg: float = 45.0, min_area_frac: float = 0.02, rule: str = "largest") -> tuple[np.ndarray, float, dict]:
    """D4 (R9, R10): the rotation that stands the mesh on its own resting facet.  Returns (R, angle removed in degrees, info); apply as verts @ R.T.  The resting-facet test uses the centre of volume of the
    convex hull of `verts`, always (A3.5 point 4: the signed-tetrahedra centre of a double wall is the wall's, not the solid's); `faces` is not read."""
    if rule not in ("largest", "nearest"):
        raise ValueError("rule must be 'largest' or 'nearest'")
    V = np.asarray(verts, float)
    down = unit(down)
    info = {"levelled": False, "angle_deg": 0.0, "rule": rule, "centre": "", "n_hull_tri": 0, "n_facets": 0, "n_candidates": 0, "n_resting": 0,
            "facet_normal": None, "facet_area_frac": NAN, "reason": ""}
    R0 = np.eye(3)
    try:
        tri, nrm, area = _hull(V)
    except Exception as exc:                                  # a degenerate vertex set: the mesh keeps SAM 3D's rotation
        info["reason"] = f"hull failed: {type(exc).__name__}"
        return R0, 0.0, info
    info["n_hull_tri"] = int(len(tri))
    _, cen = mesh_volume_centroid(V, tri)                     # R10 (A3.5 point 4): the centre of volume of the CONVEX HULL, always (hull triangles oriented outward); `faces` is kept for the interface
    info["centre"] = "hull"
    label, seed_idx = facet_groups(nrm, area, facet_deg)
    seeds = nrm[seed_idx]
    ns = len(seed_idx)
    info["n_facets"] = int(ns)
    if ns == 0:
        info["reason"] = "no facet"
        return R0, 0.0, info
    got = label >= 0
    farea = np.bincount(label[got], weights=area[got], minlength=ns)
    total = float(area.sum())
    cdown = math.cos(math.radians(down_deg))
    cands = []
    for f in range(ns):
        cos_f = float(seeds[f] @ down)
        if cos_f < cdown or farea[f] < min_area_frac * total:
            continue
        info["n_candidates"] += 1
        pts = V[np.unique(tri[label == f])]
        e1, e2 = horizontal_basis(seeds[f])
        if _inside_polygon(np.stack([pts @ e1, pts @ e2], 1), np.array([cen @ e1, cen @ e2])):
            cands.append((f, float(farea[f]), math.degrees(math.acos(min(1.0, cos_f)))))
    info["n_resting"] = len(cands)
    if not cands:
        info["reason"] = "no resting facet within the angle and area limits"
        return R0, 0.0, info
    if rule == "largest":
        f, a_f, ang = max(cands, key=lambda x: (round(x[1], 12), -x[2]))
    else:
        f, a_f, ang = min(cands, key=lambda x: (x[2], -x[1]))
    R = rotation_between(seeds[f], down)
    info.update(levelled=True, angle_deg=ang, facet_normal=[float(x) for x in seeds[f]], facet_area_frac=a_f / total)
    return R, ang, info


# ------------------------------------------------------------------------------------------------------------------------------ D5 arms
def blend_volumes(v_main, v_other, w: float = 0.75):
    """R12 (A3.3 point 3): the owner's blend in its own form, MAIN's log-blend exp(w ln F(v_main) + (1 - w) ln F(v_other)) with F = max(., 1 mL) (weight w on v_main).  It is the only form: the
    linear formula written in D5 was the planner's slip and is not available."""
    a, b = np.asarray(v_main, float), np.asarray(v_other, float)
    return np.exp(w * np.log(np.maximum(a, FLOOR_M3)) + (1.0 - w) * np.log(np.maximum(b, FLOOR_M3)))


def _ok(*arrs) -> np.ndarray:
    ok = np.ones(len(arrs[0]), bool)
    for a in arrs:
        ok &= np.isfinite(a) & (a > 0.0)
    return ok


def _as_env(scan) -> dict:
    if isinstance(scan, Envelope):
        return scan._asdict()
    return dict(scan)


def cell_arms(scan, views: Mapping, carve: float | None = None, w: float = 0.75, min_views: int = MIN_VIEWS, delta: float | None = None) -> dict:
    """D5 for one cell and one operator pair.  `scan`: the Envelope of ENV(P) (or a mapping with V_env, h99, L, W and, for the repair, A).  `views`: arrays over the views, all in m^3 / m at the scale s0:
    vol = V(M_i) (SAM 3D's local volume x s0^3), venv0 = V_env of the mesh as SAM 3D rotates it, venv = V_env of the levelled mesh, h99, L, W = those of the levelled mesh (same operator pair; the mesh
    side is the density matched mean of `fullness`).  Returns P_env, P_rho0, P_rho, P_ext, P_ext3, PB075 (the log-blend, R12; NaN when missing) and n_<arm> = the number of usable views (R11).
    With `delta` (metres, A3.1, R18) the repaired arms come next to them: P_env_d = V_env + delta x A, P_rho_d = P_env_d x the same median ratio as P_rho, PB075_d (log-blend of P_rho_d with the carve volume),
    P_ext_d (h99 + delta on the scan side) and n_P_ext_d; a NaN delta gives NaN arms.  P_envk_d and PO_rho_d come from `loco_kappa` / `apply_kappa` and `po_rho` applied to the repaired V_env."""
    s = _as_env(scan)
    vP, hP, LP, WP = float(s["V_env"]), float(s["h99"]), float(s["L"]), float(s["W"])
    vol = np.asarray(views["vol"], float)
    out = {"P_env": vP if (math.isfinite(vP) and vP > 0.0) else NAN}

    def med(x, ok):
        return float(np.median(np.asarray(x)[ok])) if int(ok.sum()) >= min_views else NAN

    def blend(p_rho):
        if carve is not None and math.isfinite(p_rho) and math.isfinite(float(carve)):
            return float(blend_volumes(p_rho, float(carve), w))
        return NAN

    ok0 = _ok(vol, np.asarray(views["venv0"], float))
    ok1 = _ok(vol, np.asarray(views["venv"], float))
    out["n_P_rho0"], out["n_P_rho"] = int(ok0.sum()), int(ok1.sum())
    with np.errstate(divide="ignore", invalid="ignore"):
        out["P_rho0"] = out["P_env"] * med(vol / np.asarray(views["venv0"], float), ok0)
        r1 = med(vol / np.asarray(views["venv"], float), ok1)
        out["P_rho"] = out["P_env"] * r1
        h99m, Lm, Wm = (np.asarray(views[k], float) for k in ("h99", "L", "W"))
        okL = _ok(vol, h99m, Lm) & math.isfinite(LP) & (LP > 0.0)
        okE = okL & math.isfinite(hP) & (hP > 0.0)
        out["n_P_ext"] = int(okE.sum())
        out["P_ext"] = med(vol * ((hP / h99m) * (LP / Lm)) ** 1.5, okE)
        okE3 = okE & _ok(Wm) & math.isfinite(WP) & (WP > 0.0)
        out["n_P_ext3"] = int(okE3.sum())
        out["P_ext3"] = med(vol * (LP / Lm) * (WP / Wm) * (hP / h99m), okE3)
        out["PB075"] = blend(out["P_rho"])
        if delta is not None:
            d, A = float(delta), float(s.get("A", NAN))
            vd = vP + d * A
            out["P_env_d"] = vd if (math.isfinite(vd) and vd > 0.0) else NAN
            out["P_rho_d"] = out["P_env_d"] * r1
            out["PB075_d"] = blend(out["P_rho_d"])
            hd = hP + d
            okEd = okL & math.isfinite(hd) & (hd > 0.0)
            out["n_P_ext_d"] = int(okEd.sum())
            out["P_ext_d"] = med(vol * ((hd / h99m) * (LP / Lm)) ** 1.5, okEd)
    return out


def seat_translation(verts, n, d_item: float, item_xy) -> np.ndarray:
    """R15: MAIN's fusion seat as a translation vector (world frame): the plan position (x . u2, x . v2) of the vertex mean moves onto `item_xy` (the mean plan position of ALL item points) and
    the lowest vertex onto the item plane (h = x . n + d_item = 0).  Add it to the vertices and to every sample of that mesh."""
    V = np.asarray(verts, float)
    n = unit(n)
    u2, v2 = horizontal_basis(n)
    m = V.mean(0)
    dxy = np.asarray(item_xy, float) - np.array([m @ u2, m @ v2])
    dh = -float((V @ n + d_item).min())
    return dxy[0] * u2 + dxy[1] * v2 + dh * n


def view_stats(verts, faces, vol: float, n, d_item: float, item_xy, cams=None, n_P: int | None = None, pairs: Sequence = PAIRS, level_rule: str = "largest", c: float = C_DEFAULT,
               n_samples: int = N_SAMPLES, seed: int = 0, tau: float = TAU, pose: str = "c2w", h_min: float = H_MIN, dense: bool = False, facing: bool = True) -> dict:
    """R16: the mesh statistics of ONE placed view for every operator pair, in the order of the declaration: level the mesh (D4, `down` = -n) -> for the mesh as SAM 3D rotates it ("raw") and
    for the levelled mesh ("lev"): seat it as MAIN's fusion seats it (R15), draw the pool of samples (D3), compute the visibility mask over the capture's frames `cams` = (T_cw_list, K, size) (R8) and
    the density matched fullness of every pair for a scan of `n_P` item points (R17).  `verts`: placed vertices (world frame) at the scale s0; `vol`: V(M) in m^3 at that scale (rotation does not
    change it).  Without `cams` or `n_P` this raises unless `dense=True` (the dense algebra for tests: every sample of the set enters; the VIS pairs get None when `cams` is None).
    A3.5 point 2: the pool of a MESH carries its face normals and the visibility mask applies the facing test with them (`visible_mask(.., normals=)`), by default (`facing=True`), so that the inner wall of a
    double wall is never visible; `facing=False` is the buffer rule alone of A3.4 (a labelled sensitivity, not the declared rule).  The density matching of every pair uses that VIS (A3.5 point 3).
    Returns {"angle_deg", "level": info, "raw": {pair: Fullness}, "lev": {pair: Fullness}} (each Fullness carries m, |pool|, |VIS|); the arms of `cell_arms` take venv0 = raw[pair].V_env, venv, h99, L, W = lev[pair]."""
    if not dense and (cams is None or n_P is None):
        raise ValueError("view_stats needs cams and n_P (density matching, A3.3); dense=True is the dense algebra of the tests, not the data path")
    V0 = np.asarray(verts, float)
    n = unit(n)
    R, ang, info = level(V0, faces, -n, rule=level_rule)
    out = {"angle_deg": ang, "level": info, "raw": {}, "lev": {}}
    for tag, V in (("raw", V0), ("lev", V0 @ R.T)):
        P, N = sample_surface(V, faces, n_samples, seed)
        P = P + seat_translation(V, n, d_item, item_xy)
        vis = None if cams is None else visible_mask(P, cams[0], cams[1], cams[2], tau, pose, normals=N if facing else None)
        for p in pairs:
            _, use_vis = pair_spec(p)
            out[tag][p] = None if (use_vis and vis is None) else fullness(P, vol, n, p, vis, c, h_min, n_P, dense)
    return out


def rho_true(true_vol: float, env_true: Envelope) -> float:
    """The oracle ratio: true volume / V_env of the true shape (true frame, true support plane; for a VIS pair the true camera poses)."""
    return float(true_vol) / env_true.V_env if env_true.V_env > 0.0 else NAN


def po_rho(venv_P: float, rho_t: float) -> float:
    """PO_rho = V_env(P) x rho_true (the ceiling of every shape prior used this way)."""
    return float(venv_P) * float(rho_t)


# ------------------------------------------------------------------------------------------------------------------------------ A3.1 repair of the scan's envelope by a constant
def loco_delta(t3_mm, sd_top_med_mm, cat, group, held) -> dict:
    """A3.1 (R18): delta in METRES per group for the held-out category: the median over the rows of all OTHER categories of (T3_mm - sd_top_med_mm) (both columns of results/par_recon/r2a/items.csv,
    in mm), times 1e-3.  `group` = one label per row for the (sensor, rung, mask source) of the cell; NaN when a group has no finite row of another category.  Rows of `held` are never read (masked
    before the median), so neither its T3 nor its signed distances can enter its delta."""
    d = np.asarray(t3_mm, float) - np.asarray(sd_top_med_mm, float)
    cat, group = np.asarray(cat).astype(str), np.asarray(group).astype(str)
    out = {}
    for g in np.unique(group):
        m = (group == g) & (cat != str(held)) & np.isfinite(d)
        out[str(g)] = float(np.median(d[m])) * 1.0e-3 if m.any() else NAN
    return out


def delta_table(t3_mm, sd_top_med_mm, cat, group) -> dict:
    """{(category, group): delta in metres} with every category held out in turn (cf. `kappa_table`)."""
    cat = np.asarray(cat).astype(str)
    return {(str(c), g): v for c in np.unique(cat) for g, v in loco_delta(t3_mm, sd_top_med_mm, cat, group, c).items()}


def repair_venv(venv, area, delta):
    """A3.1: V_env_d = V_env + delta x A (scalars or arrays; delta in metres, area in m^2)."""
    return np.asarray(venv, float) + np.asarray(delta, float) * np.asarray(area, float)


def repair_envelope(env: Envelope, delta: float) -> Envelope:
    """A3.1: the repaired scan envelope: V_env + delta x A and h99 + delta (delta in metres); A, L, W and the counts are unchanged."""
    return env._replace(V_env=float(env.V_env + delta * env.A), h99=float(env.h99 + delta))


def repair_h99(h99, delta):
    """A3.1: h99_d = h99 + delta (metres)."""
    return np.asarray(h99, float) + np.asarray(delta, float)


def plan_height_scales(scan: Envelope, mesh: Envelope) -> tuple[float, float]:
    """D7 PF_lev: s_xy = sqrt(A_P / A_M) in plan, s_z = (V_P / A_P) / (V_M / A_M) in height (the mean-height ratio)."""
    return math.sqrt(scan.A / mesh.A), (scan.V_env / scan.A) / (mesh.V_env / mesh.A)


def scale_plan_height(verts, up, s_xy: float, s_z: float, centre=None) -> np.ndarray:
    """Scale the vertices by s_xy across `up` and by s_z along it, about `centre` (default: the vertex mean, as MAIN's fusion scales)."""
    V = np.asarray(verts, float)
    up = unit(up)
    c = V.mean(0) if centre is None else np.asarray(centre, float)
    d = V - c
    zc = np.outer(d @ up, up)
    return c + s_xy * (d - zc) + s_z * zc


# ------------------------------------------------------------------------------------------------------------------------------ D5 / D6 leave-one-category-out
def score_median(sensor, cat, true, vol) -> float:
    """The point score of par_recon_extent.Scorer: the larger of the sensors' medians of 100 |vol - true| / true; non-finite volumes are skipped (R13)."""
    sensor = np.asarray(sensor).astype(str)
    true = np.asarray(true, float)
    vol = np.asarray(vol, float)
    ape = 100.0 * np.abs(vol - true) / true
    meds = [float(np.median(ape[(sensor == s) & np.isfinite(ape)])) for s in np.unique(sensor) if (np.isfinite(ape[sensor == s])).any()]
    return max(meds) if meds else NAN


def loco_kappa(true, venv, cat, sensor, held) -> dict:
    """kappa per sensor for the held-out category: the median of true volume / V_env(P) over the items of the OTHER categories of that sensor."""
    true, venv = np.asarray(true, float), np.asarray(venv, float)
    cat, sensor = np.asarray(cat).astype(str), np.asarray(sensor).astype(str)
    out = {}
    for s in np.unique(sensor):
        m = (sensor == s) & (cat != str(held)) & np.isfinite(true) & np.isfinite(venv) & (venv > 0.0)
        out[str(s)] = float(np.median(true[m] / venv[m])) if m.any() else NAN
    return out


def kappa_table(true, venv, cat, sensor) -> dict:
    """{(category, sensor): kappa} with every category held out in turn."""
    cat = np.asarray(cat).astype(str)
    return {(str(c), s): k for c in np.unique(cat) for s, k in loco_kappa(true, venv, cat, sensor, c).items()}


def apply_kappa(venv, cat, sensor, table: Mapping) -> np.ndarray:
    """P_envk = kappa x V_env(P), each item with the kappa of its own category held out and its sensor."""
    return np.array([table[(str(c), str(s))] * float(v) for c, s, v in zip(cat, sensor, venv)])


def _admissible_in_order(admissible) -> list:
    """R20 (A3.4 point 5): the admissible pairs in the order of D6, (a), (b), (c), (d), whatever the order of the argument.  An unknown name (also the legacy TOP-MAX) or an empty list raises: with no
    admissible pair the stage stops and the planner decides."""
    adm = [str(p) for p in admissible]
    bad = [p for p in adm if p not in PAIRS]
    if bad:
        raise ValueError(f"unknown operator pair(s) {bad}: the pairs are {PAIRS}")
    order = [p for p in PAIRS if p in adm]
    if not order:
        raise ValueError("no admissible operator pair: the stage stops and the planner decides (A3.4 point 5)")
    return order


def choose_pair(po: Mapping, true, cat, sensor, held, score_fn: Callable = score_median, tol: float = TIE_TOL, admissible: Sequence = ADMISSIBLE_PAIRS):
    """D6 (R13, R20) for one held-out category: score the PO_rho volumes of every ADMISSIBLE pair over the items of the OTHER categories with `score_fn(sensor, cat, true, vol)`; the pair is the earliest in the
    order (a), (b), (c), (d) among the admissible ones whose score is within (strictly below) `tol` of the smallest score among them.  A pair that is not admissible neither wins nor lowers the best.
    Returns (pair or None, {pair: score} of the admissible pairs).  Only rows with cat != held are read."""
    order = _admissible_in_order(admissible)
    cat = np.asarray(cat).astype(str)
    m = cat != str(held)
    sensor, true = np.asarray(sensor)[m], np.asarray(true, float)[m]
    scores = {p: float(score_fn(sensor, cat[m], true, np.asarray(po[p], float)[m])) for p in order}
    fin = [v for v in scores.values() if math.isfinite(v)]
    if not fin:
        return None, scores
    best = min(fin)
    for p in order:
        if math.isfinite(scores[p]) and scores[p] - best < tol:
            return p, scores
    return None, scores


def loco_pairs(po: Mapping, true, cat, sensor, score_fn: Callable = score_median, tol: float = TIE_TOL, admissible: Sequence = ADMISSIBLE_PAIRS) -> dict:
    """{category: pair} with every category held out in turn, among the admissible pairs (R20)."""
    return {str(c): choose_pair(po, true, cat, sensor, c, score_fn, tol, admissible)[0] for c in np.unique(np.asarray(cat).astype(str))}


# ------------------------------------------------------------------------------------------------------------------------------ D7 fusion
def signed_distance(occ) -> np.ndarray:
    """MAIN's `sdf` (s3deasy_fusion): distances between voxel centres in voxel units, positive inside, negative outside, no truncation (for hand-made stacks and tests)."""
    occ = np.asarray(occ, bool)
    return ndi.distance_transform_edt(occ) - ndi.distance_transform_edt(~occ)


def v1_volume(occ, p: float) -> float:
    """D7 V1: the mean of the voxel count and of the count after one erosion with the 18-neighbourhood, times p^3 (R14)."""
    occ = np.asarray(occ, bool)
    er = ndi.binary_erosion(occ, structure=ndi.generate_binary_structure(3, 2))
    return 0.5 * (int(occ.sum()) + int(er.sum())) * p ** 3


def fuse(stack, rule: str = "mean") -> np.ndarray:
    """D7 (R14): the fused occupancy of a stack (views first) of signed distances or occupancies by the rule "mean", "median" or "majority"."""
    s = np.asarray(stack)
    n = s.shape[0]
    if s.dtype == bool:
        s = np.where(s, 1.0, -1.0)
    if rule == "mean":
        return s.sum(0) > 0.0
    if rule == "median":
        return np.median(s, axis=0) > 0.0
    if rule == "majority":
        return 2 * (s > 0.0).sum(0) > n
    raise ValueError("rule must be 'mean', 'median' or 'majority'")


def column_envelope(occ, p: float, axis: int = -1) -> ColumnEnvelope:
    """D7 V_env(fused) = p^2 x the sum over the plan columns that hold an occupied voxel of ((index of the highest occupied voxel + 1) p - p / 2); the height axis is `axis` (R14)."""
    o = np.moveaxis(np.asarray(occ, bool), axis, -1)
    has = o.any(-1)
    top = o.shape[-1] - 1 - np.argmax(o[..., ::-1], axis=-1)
    heights = (top + 1) * p - p / 2.0
    return ColumnEnvelope(float(p * p * heights[has].sum()), float(has.sum() * p * p), int(has.sum()))
