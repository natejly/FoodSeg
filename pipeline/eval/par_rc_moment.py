"""par_rc_moment: the PURE core of stage 3 of track PAR/recon, "moments of the height map instead of extremes, a fullness ratio from the SAM 3D shape, and repaired fusion"
(docs/RECON_MOMENT.md).  Section 0 of that document is the planner's declaration (D1 to D8, gates G1 to G5) and binds every definition; this docstring is the worker's reading where
that text is silent or ambiguous.  Arrays in, arrays out: no file is read, nothing of MAIN's code is imported, no trimesh (numpy and scipy only).  The data stage reuses
`par_recon_extent` for the scoring (bootstrap over categories, score = the worse sensor's median); this module only takes a scoring function as an argument.

Units.  Lengths in metres, volumes in m^3 (the data stage multiplies by 1e6 for mL; the log-blend floor of 1 mL is `FLOOR_M3`), angles in degrees at the interface.  The constants of the
declaration are in metres: c = 0.002, the 2 mm floor, the 3 mm z-buffer tolerance.

Functions (D numbers are those of the declaration).
    D2  envelope(uv, h, c, stat, h_min) -> Envelope(A, V_env, h99, L, W, n_cells, n_empty);  footprint_heights(...) -> Grid(origin, F, H, n_empty) (the arrays behind it, for tests)
    D3  sample_surface(verts, faces, n, seed, outward) -> points, face normals;  visible_mask(points, normals, T_cw_list, K, size, tau, pose) -> bool mask;  PAIR_SPEC (the operator pairs)
    D4  level(verts, faces, down, facet_deg, down_deg, min_area_frac, rule) -> R, angle_deg, info;  mesh_volume, mesh_volume_centroid, closure
    D5  scan_envelope(P, n, d_item, pair) / mesh_envelope(points, up, mask, stat) / fullness(points, vol, up, pair, vis) -> Fullness(rho, V_env, A, h99, L, W, ...);
        seat_translation(verts, n, d_item, item_xy);  view_stats(verts, faces, vol, n, d_item, item_xy, cams, ...) = level -> seat -> sample -> visibility -> fullness of every pair,
        raw and levelled, for ONE view (the sequence of D3 to D5 in one place);
        cell_arms(scan, views, carve, w) -> P_env, P_rho0, P_rho, P_ext, P_ext3, PB075 (+ n of usable views);  blend_volumes;  rho_true / po_rho (the oracle line)
    D5/D6  kappa_table / loco_kappa / apply_kappa;  choose_pair / loco_pairs (the 0.3-point rule);  score_median (the default scoring function)
    D7  v1_volume(occ, p), fuse(stack, rule), column_envelope(occ, p), signed_distance(occ), plan_height_scales / scale_plan_height (PF_lev)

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
R6  Axes.  L, W = (98th minus 2nd percentile, numpy linear) / 0.96 of the F cell centres projected on the eigenvectors of their 2 x 2 covariance (largest eigenvalue first = L); for a footprint with
    equal variances (a square, a disc) the axes are arbitrary; fewer than 2 cells give NaN.
R7  Sampler.  Own area-weighted sampler: face drawn by the inverse cdf of the cumulative areas, barycentric weights by the square-root rule, numpy default_rng(seed).  This is not the sampler of MAIN's
    S_ext (trimesh); the identity gate uses MAIN's own function.  Normals = unit face normals by the winding (right-hand rule); with outward=True a CLOSED, consistently wound mesh with negative signed
    volume gets its normals flipped, an open mesh keeps its winding (the data stage must check that SAM meshes are wound outward).
R8  Visibility (D3).  POSE: T_cw is read as CAMERA-TO-WORLD (x_world = R x_cam + t, camera centre = t, OpenCV camera axes x right, y down, z forward) because FACTS Q1(a) quotes MAIN's
    `sam_to_world` as `pc @ T_cw[:3,:3].T + T_cw[:3,3]`, which maps camera coordinates to world; pose="w2c" reads the matrix the other way.  The data stage must verify this against MAIN's `Frame`
    (the item points must project into the image with depths that agree with the depth image).  `size` = (width, height) of the image whose intrinsics K are given (the depth image: K must be scaled
    to it); pixel index = floor(u), floor(v).  The z-buffer holds the smallest camera depth z of ALL samples that project into a pixel (front- and back-facing); a sample is visible in a frame if it faces the
    camera ((C - x) . n > 0), z > 0, it projects inside the image, and z <= z_min(pixel) + tau; visible in the capture if visible in at least one frame.  A pixel that is large against the sample
    spacing makes tau bind on slanted surfaces (depth spread within one pixel = pixel size x tan(slope)): the VIS set then drops grazing samples; this is the declaration's rule, not corrected here.
R9  Levelling (D4).  Hull triangles come from Qhull (outward normals from its equations); triangles with area below 1e-12 of the largest are skipped.  A facet keeps the normal of its first (largest)
    triangle (the seed); a triangle joins the first facet, in order of creation, whose seed normal is within `facet_deg` (`facet_groups`: the equivalent seed-centric greedy with a KD-tree, tested against the literal loop); facet area = sum of its triangles' areas; its polygon = the 2-D convex hull of
    its vertices projected along the seed normal; the centre of volume projected along the seed normal must fall inside it (on the boundary counts as inside, tolerance 1e-9 of the polygon's size).
    Candidates = resting facets with angle(seed normal, down) <= down_deg and area >= min_area_frac of the hull's total area; rule "largest" takes the largest area (ties: the smaller angle), rule
    "nearest" (the labelled sensitivity) the smallest angle (ties: the larger area).  The rotation turns the seed normal onto `down` about the axis normal x down; `down` = -n of the placed frame, given as
    a vector in the frame of `verts`.  The returned R acts as verts @ R.T (about the origin; the horizontal position is irrelevant to everything D3 measures).  No candidate: identity, angle 0.
R10 Centre of volume.  CLOSED mesh = every undirected edge shared by exactly two faces AND no directed edge used twice (the second condition is added: signed tetrahedra are meaningless without a
    consistent winding) -> signed tetrahedra about the vertex mean; otherwise the centre of volume of the convex hull (hull triangles oriented outward).  `info["centre"]` says which.
R11 Arms (D5).  A view is usable for an arm if the quantities that arm uses are finite and positive; an arm needs at least 3 usable views (MIN_VIEWS), else NaN.  P_rho0 / P_rho = V_env(P) x median over
    views of rho_i = V_i / V_env(M_i) (median of ratios, V_env(P) common to all views); P_ext, P_ext3 = median over views of VOLUMES (not the cube of a median scale), s_i^3 V_i with
    s_i^3 = ((h99_P / h99_M)(L_P / L_M))^1.5, and V_i (L_P / L_M)(W_P / W_M)(h99_P / h99_M).  V_i is the volume at the scale s0 (the caller multiplies SAM 3D's local volume by s0^3).
R12 PB075.  The declaration writes "0.75 x P_rho + 0.25 x the carve volume" and glosses it as "the owner's blend with P_rho in the place of plane closing"; the owner's blend of stage 1 is MAIN's
    log-blend (docs/RECON_EXTENT.md section 0: "MAIN's log-blend"; par_recon_extent.log_blend: exp(w ln F(va) + (1 - w) ln F(vb)), F = max(., 1 mL)).  `blend_volumes(.., kind="log")` is the
    default; kind="linear" is the literal formula.  The planner should confirm which one is meant.
R13 Pair choice (D6).  best = the smallest score among the three pairs; the pair is the EARLIEST in the order (a), (b), (c) whose score is within `tol` (strictly below tol) of best.  The other natural
    reading (a tournament in order, a later pair replacing the current one only if it is better by at least 0.3) differs when three pairs lie within 0.6 of each other; not implemented.  The default
    scoring function `score_median` is the point score of `par_recon_extent.Scorer` (the larger of the sensors' medians of the absolute percentage error); non-finite volumes are skipped.
R14 Fusion (D7).  `fuse` takes a stack (views first) of signed distances (float) or occupancies (bool, read as +1 / -1).  "mean": sum > 0 (MAIN's acc / n > 0); "median": numpy median > 0 (an even
    number of views averages the two middle values, so a tie of occupancies is decided by the distances); "majority": more than half of the views have value > 0 (a tie is empty).  `v1_volume`: the mean of
    the count and of the count after one erosion with the 18-neighbourhood (generate_binary_structure(3, 2), border value 0), times p^3.  `column_envelope`: the height axis is the last axis; a column
    contributes ((k_top + 1) p - p / 2) p^2 with k_top the index of its highest occupied voxel.

R15 Seat.  `seat_translation` is MAIN's fusion seat (vertex-mean plan position onto the mean plan position of ALL item points, lowest VERTEX onto the item plane) as a translation of the world frame;
    D3 says the visibility test uses a SAM mesh seated that way.  The plan basis is `horizontal_basis(n)`; the data stage must check that it is the (u2, v2) of MAIN's `Grid`.
R16 View statistics.  `view_stats` fixes the order for one view: LEV from the mesh alone (`down` = -n) -> for raw and levelled: seat, draw the samples on the unseated mesh and add the seat vector
    (normals are unchanged), visibility mask over the capture's frames, fullness of every pair.  The levelled mesh is rotated about the world origin (irrelevant: it is re-seated).

Discretisation (measured; numbers in /home/nate/data/foodseg_par/recon/r3/{explore,g2_report}.txt and STATUS_R3.md).  The footprint is the set of cells that a point touches, so a dense sample set
overcounts the area by about (c / 2) x perimeter, and the cell maximum overcounts the cell mean of a sloped surface by about (c / 2)(|g_x| + |g_y|).  Both make V_env too big, so rho too small, by an amount
that scales with c / size (a sphere at c = 2 mm: -5.6 % at R = 40 mm, -2.1 % at 100 mm, -0.5 % at 200 mm; a box off the cell grid: rho = L W / (n_x n_y c^2)).  The cell maximum also depends on the
number of samples per cell, so rho of a mesh depends on the sampling density: a scaled copy must be sampled at the same density per m^2 to compare (N = 200 000 is a fixed number, not a fixed density).
The declaration's G2 tolerances (1 %, 2 %) are therefore met by a correct implementation only for shapes of about 100 cells and more; the tests of G2 use such shapes and separate tests record the
effect at food size.  The ratio rho x V_env(P) uses ONE function on both sides, so the bias cancels only to the degree that the lift points touch the footprint like dense samples do.
The VIS rule (R8) has a resolution effect of its own: with 24 cameras at 45 deg around a sphere of R = 40 mm the visible share is within 0.3 points of the closed form at 0.2 and 0.5 mm pixels, 1.9
points below it at 1.0 mm and 8.7 points below it at 2.7 mm (explore2.txt): the 3 mm tolerance cuts the grazing samples of a pixel that is large against it.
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
TAU = 0.003                 # D3: depth tolerance of the point z-buffer (m)
N_SAMPLES = 200_000         # D3
MIN_VIEWS = 3               # D5 (MAIN's rule)
FLOOR_M3 = 1.0e-6           # 1 mL, the floor of the log blend
PAIRS = ("a", "b", "c")
PAIR_SPEC = {"a": ("max", False), "b": ("max", True), "c": ("mean", True)}     # pair -> (cell statistic, visible samples only)
PAIR_NAME = {"a": "TOP-MAX", "b": "VIS-MAX", "c": "VIS-MEAN"}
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
    V_env: float
    A: float
    h99: float
    L: float
    W: float
    n_cells: int
    n_empty: int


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
    """D2 steps (1) to (3): the footprint F (R4), the cell heights H (stat of the cell's points, then the neighbour fill R5; 0 where still empty) and the number of cells still empty."""
    if stat not in ("max", "mean"):
        raise ValueError(f"stat must be 'max' or 'mean', not {stat!r}")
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
    if stat == "max":
        val = np.maximum.reduceat(hs, first)
    else:
        val = np.add.reduceat(hs, first) / np.diff(np.r_[first, len(fs)])
    occ = np.zeros(nx * ny, bool)
    occ[cell] = True
    occ = occ.reshape(nx, ny)
    H = np.zeros(nx * ny)
    H[cell] = val
    H = H.reshape(nx, ny)
    F = ndi.binary_fill_holes(ndi.binary_closing(occ, structure=np.ones((3, 3), bool)))
    have = occ.copy()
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
    if pair not in PAIR_SPEC:
        raise ValueError(f"operator pair must be one of {PAIRS}, not {pair!r}")
    return PAIR_SPEC[pair]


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


def fullness(points, vol: float, up, pair: str = "a", vis=None, c: float = C_DEFAULT, h_min: float = H_MIN) -> Fullness:
    """D5: rho = vol / V_env for one placed mesh (its samples `points`, volume `vol` in m^3 at the same scale) and one operator pair; pairs (b) and (c) need the visibility mask `vis`."""
    stat, use_vis = pair_spec(pair)
    if use_vis and vis is None:
        raise ValueError(f"pair {pair!r} ({PAIR_NAME[pair]}) needs the visibility mask")
    e = mesh_envelope(points, up, vis if use_vis else None, stat, c, h_min)
    rho = float(vol) / e.V_env if e.V_env > 0.0 else NAN
    return Fullness(rho, e.V_env, e.A, e.h99, e.L, e.W, e.n_cells, e.n_empty)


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
def visible_mask(points, normals, T_cw_list: Sequence, K, size, tau: float = TAU, pose: str = "c2w") -> np.ndarray:
    """R8: samples that face a camera and pass a point z-buffer (depth within tau of the smallest depth of the samples in the same pixel) in at least one frame.
    T_cw_list: 4 x 4 matrices (camera-to-world when pose == "c2w", world-to-camera when "w2c"); K: 3 x 3 intrinsics of the image of `size` = (width, height)."""
    if pose not in ("c2w", "w2c"):
        raise ValueError("pose must be 'c2w' or 'w2c'")
    X = np.asarray(points, float)
    N = np.asarray(normals, float)
    K = np.asarray(K, float)
    Wd, Ht = int(size[0]), int(size[1])
    fx, fy, cx, cy = K[0, 0], K[1, 1], K[0, 2], K[1, 2]
    vis = np.zeros(len(X), bool)
    for T in T_cw_list:
        T = np.asarray(T, float)
        R, t = T[:3, :3], T[:3, 3]
        if pose == "c2w":
            C, xc = t, (X - t) @ R
        else:
            C, xc = -R.T @ t, X @ R.T + t
        z = xc[:, 2]
        front = z > 1e-9
        with np.errstate(divide="ignore", invalid="ignore"):
            ix = np.floor(fx * xc[:, 0] / z + cx)
            iy = np.floor(fy * xc[:, 1] / z + cy)
        inside = front & (ix >= 0) & (ix < Wd) & (iy >= 0) & (iy < Ht)
        idx = np.flatnonzero(inside)
        if idx.size == 0:
            continue
        pix = iy[idx].astype(np.int64) * Wd + ix[idx].astype(np.int64)
        zz = z[idx]
        zmin = np.full(Wd * Ht, np.inf)
        np.minimum.at(zmin, pix, zz)
        facing = ((C - X[idx]) * N[idx]).sum(1) > 0.0
        vis[idx] |= facing & (zz <= zmin[pix] + tau)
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
    """D4 (R9, R10): the rotation that stands the mesh on its own resting facet.  Returns (R, angle removed in degrees, info); apply as verts @ R.T."""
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
    watertight, oriented = closure(faces)
    cen = np.full(3, NAN)
    if watertight and oriented:
        vol, cen = mesh_volume_centroid(V, faces)
        info["centre"] = "mesh"
    if not np.all(np.isfinite(cen)):
        vol, cen = mesh_volume_centroid(V, tri)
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
def blend_volumes(v_main, v_other, w: float = 0.75, kind: str = "log"):
    """R12: the owner's blend (default, MAIN's log-blend with the 1 mL floor, weight w on v_main) or the literal linear formula."""
    a, b = np.asarray(v_main, float), np.asarray(v_other, float)
    if kind == "linear":
        return w * a + (1.0 - w) * b
    if kind != "log":
        raise ValueError("kind must be 'log' or 'linear'")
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


def cell_arms(scan, views: Mapping, carve: float | None = None, w: float = 0.75, blend_kind: str = "log", min_views: int = MIN_VIEWS) -> dict:
    """D5 for one cell and one operator pair.  `scan`: the Envelope of ENV(P) (or a mapping with V_env, h99, L, W).  `views`: arrays over the views, all in m^3 / m at the scale s0:
    vol = V(M_i) (SAM 3D's local volume x s0^3), venv0 = V_env of the mesh as SAM 3D rotates it, venv = V_env of the levelled mesh, h99, L, W = those of the levelled mesh (same operator pair).
    Returns P_env, P_rho0, P_rho, P_ext, P_ext3, PB075 (NaN when missing) and n_<arm> = the number of usable views (R11)."""
    s = _as_env(scan)
    vP, hP, LP, WP = float(s["V_env"]), float(s["h99"]), float(s["L"]), float(s["W"])
    vol = np.asarray(views["vol"], float)
    out = {"P_env": vP if (math.isfinite(vP) and vP > 0.0) else NAN}

    def med(x, ok):
        return float(np.median(np.asarray(x)[ok])) if int(ok.sum()) >= min_views else NAN

    ok0 = _ok(vol, np.asarray(views["venv0"], float))
    ok1 = _ok(vol, np.asarray(views["venv"], float))
    out["n_P_rho0"], out["n_P_rho"] = int(ok0.sum()), int(ok1.sum())
    with np.errstate(divide="ignore", invalid="ignore"):
        out["P_rho0"] = out["P_env"] * med(vol / np.asarray(views["venv0"], float), ok0)
        out["P_rho"] = out["P_env"] * med(vol / np.asarray(views["venv"], float), ok1)
        h99m, Lm, Wm = (np.asarray(views[k], float) for k in ("h99", "L", "W"))
        okE = _ok(vol, h99m, Lm) & math.isfinite(hP) & (hP > 0.0) & math.isfinite(LP) & (LP > 0.0)
        out["n_P_ext"] = int(okE.sum())
        out["P_ext"] = med(vol * ((hP / h99m) * (LP / Lm)) ** 1.5, okE)
        okE3 = okE & _ok(Wm) & math.isfinite(WP) & (WP > 0.0)
        out["n_P_ext3"] = int(okE3.sum())
        out["P_ext3"] = med(vol * (LP / Lm) * (WP / Wm) * (hP / h99m), okE3)
    pb = NAN
    if carve is not None and math.isfinite(out["P_rho"]) and math.isfinite(float(carve)):
        pb = float(blend_volumes(out["P_rho"], float(carve), w, blend_kind))
    out["PB075"] = pb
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


def view_stats(verts, faces, vol: float, n, d_item: float, item_xy, cams=None, pairs: Sequence = PAIRS, level_rule: str = "largest", c: float = C_DEFAULT,
               n_samples: int = N_SAMPLES, seed: int = 0, tau: float = TAU, pose: str = "c2w", h_min: float = H_MIN) -> dict:
    """R16: the mesh statistics of ONE placed view for every operator pair, in the order of the declaration: level the mesh (D4, `down` = -n) -> for the mesh as SAM 3D rotates it ("raw") and
    for the levelled mesh ("lev"): seat it as MAIN's fusion seats it (R15), draw the samples (D3), compute the visibility mask when `cams` = (T_cw_list, K, size) is given (D3), and the fullness of
    every pair (D5).  `verts`: placed vertices (world frame) at the scale s0; `vol`: V(M) in m^3 at that scale (rotation does not change it).  A pair that needs the visibility mask gets None
    when `cams` is None.  Returns {"angle_deg", "level": info, "raw": {pair: Fullness}, "lev": {pair: Fullness}}; the arms of `cell_arms` take venv0 = raw[pair].V_env, venv, h99, L, W = lev[pair]."""
    V0 = np.asarray(verts, float)
    n = unit(n)
    R, ang, info = level(V0, faces, -n, rule=level_rule)
    out = {"angle_deg": ang, "level": info, "raw": {}, "lev": {}}
    for tag, V in (("raw", V0), ("lev", V0 @ R.T)):
        P, N = sample_surface(V, faces, n_samples, seed)
        P = P + seat_translation(V, n, d_item, item_xy)
        vis = None if cams is None else visible_mask(P, N, cams[0], cams[1], cams[2], tau, pose)
        for p in pairs:
            _, use_vis = pair_spec(p)
            out[tag][p] = None if (use_vis and vis is None) else fullness(P, vol, n, p, vis, c, h_min)
    return out


def rho_true(true_vol: float, env_true: Envelope) -> float:
    """The oracle ratio: true volume / V_env of the true shape (true frame, true support plane; for a VIS pair the true camera poses)."""
    return float(true_vol) / env_true.V_env if env_true.V_env > 0.0 else NAN


def po_rho(venv_P: float, rho_t: float) -> float:
    """PO_rho = V_env(P) x rho_true (the ceiling of every shape prior used this way)."""
    return float(venv_P) * float(rho_t)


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


def choose_pair(po: Mapping, true, cat, sensor, held, score_fn: Callable = score_median, tol: float = TIE_TOL, order: Sequence = PAIRS):
    """D6 (R13) for one held-out category: score every pair's PO_rho volumes over the items of the OTHER categories with `score_fn(sensor, cat, true, vol)`; the pair is the earliest in `order`
    whose score is within (strictly below) `tol` of the smallest.  Returns (pair or None, {pair: score}).  Only rows with cat != held are read."""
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


def loco_pairs(po: Mapping, true, cat, sensor, score_fn: Callable = score_median, tol: float = TIE_TOL, order: Sequence = PAIRS) -> dict:
    """{category: pair} with every category held out in turn."""
    return {str(c): choose_pair(po, true, cat, sensor, c, score_fn, tol, order)[0] for c in np.unique(np.asarray(cat).astype(str))}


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
