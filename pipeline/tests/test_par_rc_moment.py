"""Tests of eval.par_rc_moment (stage 3 of track PAR/recon, the pure core): gate G2 of docs/RECON_MOMENT.md one test per item (analytic shapes with TOP-MAX, the four invariances, levelling,
the visible share of a sphere), the rules of D2 on hand-made grids, max against mean, V1 on a rasterised ball, the fusion rules, kappa and the pair choice with a planted leak, the arms of one cell.
Meshes are built here (prism, UV sphere); nothing is read from disk, no MAIN code, no trimesh.
Stage R3a2 (notes A3.1 to A3.3 of docs/RECON_MOMENT.md) adds the tests of density matching, of the refined z-buffer (a literal loop, the occlusion, the visible share and the leak at the depth image's real
pixel size), of the repair helpers and of the closed-loop gate G2b.
Stage R3a3 (note A3.4) adds the block maximum bmax (hand-made grids, a literal loop, the sphere), the four operator pairs, the pair choice among the admissible pairs only, the exact-geometry samplers of the
closed loop (the mushroom's cap against its stem and the convex shapes, each tested against brute-force ray casting) and gate G2b on six shapes; the G2b table is written to
/home/nate/data/foodseg_par/recon/r3/g2b_report_a34_np<numpy version>.txt when that directory exists.
Stage R3a4 (note A3.5) adds the facing test of `visible_mask(.., normals=)` (a literal per-frame composition, the double-walled sphere with and without normals), the default facing test of `view_stats`,
the levelling by the centre of volume of the convex hull (a double-walled tilted box levels like the single wall) and the closed-loop gate G2b at the capture's real geometry (24 cameras at 45 degrees and 0.235 m,
image 256 x 192, fx = fy = 191.9; seven shapes, the double-walled sphere included; pairs a and b); that table goes to /home/nate/data/foodseg_par/recon/r3/g2b_report_a35_np<numpy version>.txt.

DISCRETISATION.  The footprint is the set of 2 mm cells that a point touches and the cell value is the cell maximum, so V_env of a dense sample set is too big by about (c / 2) x perimeter (footprint)
and (c / 2)(|g_x| + |g_y|) integrated over the surface (max against mean of a sloped cell); rho is too small by that, in proportion to c / size, and the cell maximum also depends on the number of
samples per cell (a sparser set has a lower maximum).  The tolerances of G2 (1 %, 2 %) are therefore met by a correct implementation only for shapes of about 100 cells and more: the G2 tests
below use the declared c = 2 mm on a sphere of R = 0.2 m, a box of 0.25 x 0.2 x 0.15 m (y-edges aligned with the cells) and a constant sampling density of 1 sample per mm^2 (4 per cell; the
declared N = 200 000 is that density for a 0.2 m^2 mesh, and a much higher one for a food item).  `test_discretisation_*` record the size of the effect at food size (R = 0.04 m)."""
from __future__ import annotations

import math
import os
import sys
from functools import lru_cache

import numpy as np
import pytest

from eval import par_rc_moment as M

UP = np.array([0.0, 0.0, 1.0])
DOWN = -UP
C = M.C_DEFAULT
R_G2 = 0.2                               # G2 sphere radius (m); c / R = 1 / 100
TILT_BOX = (0.25, 0.2, 0.15)             # G2 tilted box: L (x), W (y), H (z), metres
DENS = 1.0e6                             # samples per m^2 (1 per mm^2)
EPS = 1e-6                               # keeps an edge strictly inside its last cell


# ------------------------------------------------------------------------------------------------------------------------------ builders
def prism_mesh(poly_xz, length):
    """Closed, outward-wound mesh of the prism of a convex polygon (x, z) extruded along y from 0 to `length` (consistent winding by construction, global sign fixed by the volume)."""
    p = np.asarray(poly_xz, float)
    n = len(p)
    V = np.concatenate([np.stack([p[:, 0], np.zeros(n), p[:, 1]], 1), np.stack([p[:, 0], np.full(n, length), p[:, 1]], 1)])
    F = []
    for k in range(n):
        j = (k + 1) % n
        F.append((k, j, n + j))
        F.append((k, n + j, n + k))
    for k in range(1, n - 1):
        F.append((0, k + 1, k))
        F.append((n, n + k, n + k + 1))
    F = np.array(F, np.int64)
    if M.mesh_volume(V, F) < 0.0:
        F = F[:, [0, 2, 1]]
    return V, F


def box_mesh(L, W, H, x0=0.0, y0=0.0):
    V, F = prism_mesh([(0, 0), (L, 0), (L, H), (0, H)], W)
    return V + np.array([x0, y0, 0.0]), F


def aligned_box(L, W, H):
    """Box whose x and y edges lie strictly inside the cells [0, L / c) and [0, W / c) (L and W multiples of c)."""
    return box_mesh(L - 2 * EPS, W - 2 * EPS, H, EPS, EPS)


def uv_sphere(R, n_theta=90, n_phi=180):
    th = np.pi * np.arange(1, n_theta) / n_theta
    ph = 2.0 * np.pi * np.arange(n_phi) / n_phi
    ring = np.stack([R * np.outer(np.sin(th), np.cos(ph)), R * np.outer(np.sin(th), np.sin(ph)), R * np.outer(np.cos(th), np.ones(n_phi))], -1)
    V = np.concatenate([[[0.0, 0.0, R]], ring.reshape(-1, 3), [[0.0, 0.0, -R]]])

    def idx(i, j):
        return 1 + i * n_phi + (j % n_phi)

    F = [(0, idx(0, j), idx(0, j + 1)) for j in range(n_phi)]
    for i in range(n_theta - 2):
        for j in range(n_phi):
            a, b, c, d = idx(i, j), idx(i, j + 1), idx(i + 1, j + 1), idx(i + 1, j)
            F += [(a, d, b), (b, d, c)]
    S, last = len(V) - 1, n_theta - 2
    F += [(S, idx(last, j + 1), idx(last, j)) for j in range(n_phi)]
    return V, np.array(F, np.int64)


def mesh_area(V, F):
    return float(0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1).sum())


def rot_y(t):
    """(x, z) -> (x cos t - z sin t, x sin t + z cos t): tilts a box standing on z = 0 about its y-edge through the origin so that its bottom rises along +x."""
    c, s = math.cos(t), math.sin(t)
    return np.array([[c, 0.0, -s], [0.0, 1.0, 0.0], [s, 0.0, c]])


def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def rho_of(V, F, density=DENS, seed=0, c=C, pair=M.LEGACY_PAIR):
    """rho of a placed mesh for the cell maximum of the whole pool (the legacy pair TOP-MAX of A3.3, which A3.4 dropped from PAIRS and which is reachable by its explicit name only: the G2a values of the
    declaration are those of the cell maximum) at a constant sampling density (samples per m^2), so that scaled copies are sampled alike: the DENSE algebra (dense=True, every sample enters), the
    tests of gate G2a; the data path is density matched (A3.3) and is tested below."""
    P, _ = M.sample_surface(V, F, n=int(round(density * mesh_area(V, F))), seed=seed)
    return M.fullness(P, M.mesh_volume(V, F), UP, pair, c=c, dense=True).rho


@lru_cache(maxsize=2)
def sphere_g2():
    V, F = uv_sphere(R_G2)
    return V, F, rho_of(V, F)


def tilt_formula(L, H, t):
    return 1.0 / (1.0 + (L / H + H / L) * math.sin(t) * math.cos(t) / 2.0)


def cells_points(cells, c=C):
    """Points at cell centres from {(i, j): [heights]}."""
    uv, h = [], []
    for (i, j), hs in cells.items():
        for v in hs:
            uv.append(((i + 0.5) * c, (j + 0.5) * c))
            h.append(v)
    return np.array(uv), np.array(h)


def test_builders_are_closed_and_outward():
    for V, F in (box_mesh(0.3, 0.2, 0.1), uv_sphere(0.04, 40, 80), prism_mesh([(0, 0), (1, 0), (1, 1), (0.5, 1.5), (0, 1)], 2.0)):
        assert M.closure(F) == (True, True)
        assert M.mesh_volume(V, F) > 0.0
    V, F = box_mesh(0.3, 0.2, 0.1)
    assert M.mesh_volume(V, F) == pytest.approx(0.3 * 0.2 * 0.1, rel=1e-12)
    V, F = uv_sphere(0.04, 90, 180)
    assert M.mesh_volume(V, F) == pytest.approx(4.0 / 3.0 * math.pi * 0.04 ** 3, rel=0.005)


# ------------------------------------------------------------------------------------------------------------------------------ G2: analytic shapes (TOP-MAX)
def test_g2_sphere_rho_is_08():
    rho = sphere_g2()[2]
    assert rho == pytest.approx(0.8, rel=0.01), rho


def test_g2_box_rho_is_1():
    V, F = aligned_box(0.1, 0.08, 0.04)
    rho = rho_of(V, F, density=4.0e6)
    assert rho == pytest.approx(1.0, rel=0.01), rho


@pytest.mark.parametrize("deg", [10, 25, 40])
def test_g2_tilted_box_matches_the_formula(deg):
    L, W, H = TILT_BOX
    V, F = aligned_box(L, W, H)
    t = math.radians(deg)
    rho = rho_of(V @ rot_y(t).T, F)
    assert rho == pytest.approx(tilt_formula(L, H, t), rel=0.02), (rho, tilt_formula(L, H, t))


def test_g2_invariances_of_rho():
    """rho unchanged within 1 % under a rotation about the vertical, a shift, a scale of 0.8 and 1.25, and a vertical stretch of 1.5, at a constant sampling density (the cell maximum depends on
    the samples per cell, so a scaled mesh is sampled at the same density per m^2).  The rotation about the vertical acts on an ellipsoid (the sphere is symmetric); an ellipsoid with a vertical axis is an
    affine image of the sphere and has the same rho."""
    Vs, Fs, r0 = sphere_g2()
    ops = {"shift": lambda V: V + np.array([0.1234, -0.0771, 0.05]), "scale 0.8": lambda V: V * 0.8, "scale 1.25": lambda V: V * 1.25,
           "stretch 1.5": lambda V: V * np.array([1.0, 1.0, 1.5])}
    for op, f in ops.items():
        r = rho_of(f(Vs), Fs)
        assert r == pytest.approx(r0, rel=0.01), (op, r, r0)
    Ve = Vs * np.array([1.25, 0.7, 1.0])
    re0 = rho_of(Ve, Fs)
    assert re0 == pytest.approx(r0, rel=0.01), (re0, r0)
    assert rho_of(Ve @ rot_z(math.radians(30.0)).T, Fs) == pytest.approx(re0, rel=0.01)


@pytest.mark.parametrize("deg", [10, 25, 40])
def test_g2_levelling_returns_the_tilted_box_to_rho_1(deg):
    V, F = aligned_box(0.1, 0.08, 0.06)
    Vt = V @ rot_y(math.radians(deg)).T
    R, ang, info = M.level(Vt, F, DOWN)
    assert info["levelled"] and info["centre"] == "hull"                      # A3.5 point 4: the hull's centre of volume, also for a closed mesh
    assert ang == pytest.approx(deg, abs=1e-6)
    assert rho_of(Vt @ R.T, F, density=4.0e6) == pytest.approx(1.0, rel=0.01)


def test_g2_levelling_leaves_the_sphere():
    V, F = uv_sphere(R_G2, 30, 60)
    R, ang, info = M.level(V, F, DOWN)
    assert not info["levelled"] and info["n_candidates"] == 0 and ang == 0.0 and np.array_equal(R, np.eye(3))      # no facet of a sphere reaches 2 % of the hull: rho is untouched


def test_levelling_a_box_tilted_about_a_general_axis():
    V, F = box_mesh(0.5, 0.4, 0.3)
    for az in (37.0, 140.0, 290.0):
        Vt = V @ rot_y(math.radians(33.0)).T @ rot_z(math.radians(az)).T
        R, ang, info = M.level(Vt, F, DOWN)
        n_bottom = rot_z(math.radians(az)) @ rot_y(math.radians(33.0)) @ np.array([0.0, 0.0, -1.0])
        assert ang == pytest.approx(33.0, abs=1e-6)
        assert R @ n_bottom == pytest.approx(DOWN, abs=1e-9)
        assert np.linalg.det(R) == pytest.approx(1.0, abs=1e-12)


# ------------------------------------------------------------------------------------------------------------------------------ G2: visible share (VIS)
def look_at_c2w(Cc, target=(0.0, 0.0, 0.0), up=(0.0, 0.0, 1.0)):
    Cc = np.asarray(Cc, float)
    f = M.unit(np.asarray(target, float) - Cc)
    r = M.unit(np.cross(f, up))
    d = np.cross(f, r)
    T = np.eye(4)
    T[:3, :3] = np.stack([r, d, f], 1)
    T[:3, 3] = Cc
    return T


def ring_poses(k, elev_deg, dist):
    e = math.radians(elev_deg)
    return [look_at_c2w(dist * np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])) for a in 2.0 * np.pi * np.arange(k) / k]


def intrinsics(f, w, h):
    return np.array([[f, 0.0, w / 2.0], [0.0, f, h / 2.0], [0.0, 0.0, 1.0]])


def test_g2_visible_share_of_a_sphere_under_a_ring_at_45_degrees():
    """Closed form.  A sphere of radius R centred at the origin, a camera at distance D along the unit direction d sees the samples x = R n with (C - x) . n > 0, that is n . d > R / D.
    For a continuous ring of cameras at elevation e, n = (sin th cos ph, sin th sin ph, cos th) gives max over the azimuth of n . d = cos e sin th + sin e cos th = sin(th + e), so the union of the
    caps is {sin(th + e) > R / D} = {th < 180 deg - e - asin(R / D)}, a polar cap of the share (1 - cos th_max) / 2 = (1 + cos(e + asin(R / D))) / 2 of the surface (0.8536 for R / D -> 0, e = 45 deg).
    A single camera sees the cap n . d > R / D, the share (1 - R / D) / 2.  The ring of 24 cameras differs from the continuous ring by well under a point at the terminator (the nearest camera
    is within 7.5 degrees of azimuth).  After the note A3.3 (point 2) the rule has no facing test: the refined z-buffer alone must give the closed form.  This is the GEOMETRY check, at a pixel that is fine
    against the 3 mm tolerance (0.5 mm, refined 0.125 mm) and with a pool that is dense against the 3 x 3 block (a lattice of 0.25 mm spacing, block 0.375 mm).  The rule needs both: with 150 000 random
    samples (0.37 mm spacing) at 0.2 mm pixels the buffer has holes, every back-surface sample is marked visible and the share is 1.000 (measured, r3/pytest_rc_focus1.txt); at the depth image's real
    pixel size (2.7 mm) the rule loses part of the grazing samples (tested below)."""
    R, D = 0.04, 0.6
    P = R * fibonacci_sphere(371_000)                                           # a lattice of 0.25 mm spacing
    K, size = intrinsics(D / 0.0005, 480, 480), (480, 480)                      # 0.5 mm per pixel at D, refined 0.125 mm
    ring = M.visible_mask(P, ring_poses(24, 45.0, D), K, size, tau=0.003).mean()       # the geometry check keeps the 3 mm tolerance of A3.3 (the default is 8 mm since A3.4 point 2)
    closed = (1.0 + math.cos(math.radians(45.0) + math.asin(R / D))) / 2.0
    assert abs(ring - closed) < 0.02, (ring, closed)
    one = M.visible_mask(P, ring_poses(1, 45.0, D), K, size, tau=0.003).mean()
    assert abs(one - (1.0 - R / D) / 2.0) < 0.02, (one, (1.0 - R / D) / 2.0)
    assert ring > 0.80 and one < 0.5
    ring8 = M.visible_mask(P, ring_poses(24, 45.0, D), K, size).mean()               # the default tolerance (8 mm) with these FINE pixels: a 0.375 mm block barely lowers the buffer at the limb, back samples within 8 mm leak
    print(f"\nfine pixels (0.5 mm), lattice pool: share {ring:.4f} at 3 mm and {ring8:.4f} at the default 8 mm, closed form {closed:.4f} ({100 * (ring8 - closed):+.2f} points at 8 mm)")
    assert -0.005 < ring8 - closed < 0.04                                               # a leak, never a loss (2.82 points on the first run of the 8 mm rule); the real pixel size is tested below


def test_visible_mask_pose_conventions_agree():
    R, D = 0.04, 0.6
    V, F = uv_sphere(R, 40, 80)
    P, _ = M.sample_surface(V, F, n=40_000, seed=2)
    K, size = intrinsics(D / 0.0027, 256, 192), (256, 192)                      # the depth image's real pixel size (2.7 mm at D): the rule needs a pool that is dense against its block
    poses = ring_poses(5, 45.0, D)
    a = M.visible_mask(P, poses, K, size, pose="c2w")
    b = M.visible_mask(P, [np.linalg.inv(T) for T in poses], K, size, pose="w2c")
    assert np.array_equal(a, b) and 0.2 < a.mean() < 0.9
    assert not np.array_equal(a, M.visible_mask(P, [np.linalg.inv(T) for T in poses], K, size, pose="c2w"))


def test_visible_mask_z_buffer_hides_what_lies_behind_a_plate():
    """Two horizontal discs of samples facing up, a small one at z = 0.04 (radius 20 mm) over a large one at z = 0 (radius 50 mm), one camera straight above at 0.6 m.  Rays through the edge of
    the small disc meet the large one at r = 0.02 x 0.6 / 0.56 = 21.4 mm: the large disc is hidden inside 20.5 mm and visible beyond 22.5 mm."""
    g = np.arange(-0.0505, 0.0505, 0.0002)
    X, Y = np.meshgrid(g, g)
    X, Y = X.ravel(), Y.ravel()
    r = np.hypot(X, Y)
    low = np.stack([X, Y, np.zeros_like(X)], 1)[r < 0.05]
    up_ = np.stack([X, Y, np.full_like(X, 0.04)], 1)[r < 0.02]
    P = np.concatenate([low, up_])
    T = np.eye(4)
    T[:3, :3] = np.diag([1.0, -1.0, -1.0])
    T[:3, 3] = [0.0, 0.0, 0.6]
    vis = M.visible_mask(P, [T], intrinsics(1200.0, 400, 400), (400, 400))
    rl = np.hypot(low[:, 0], low[:, 1])
    assert not vis[:len(low)][rl < 0.0205].any()
    assert vis[:len(low)][rl > 0.0225].all()
    assert vis[len(low):].all()
    # (before the note A3.3 this test also flipped the normals and expected nothing visible: the facing test is gone, so there are no normals to flip)


# ------------------------------------------------------------------------------------------------------------------------------ D2 on hand-made grids
def test_d2_hole_is_filled_and_takes_the_neighbours():
    cells = {(i, j): [0.01] for i in range(7) for j in range(7) if not (2 <= i <= 4 and 2 <= j <= 4)}
    uv, h = cells_points(cells)
    g = M.footprint_heights(uv, h)
    e = M.envelope(uv, h)
    assert e.n_cells == 49 and e.n_empty == 0 and e.A == pytest.approx(49 * C * C)
    assert e.V_env == pytest.approx(49 * C * C * 0.01, rel=1e-12)
    assert g.F.sum() == 49 and np.allclose(g.H[g.F], 0.01)


def test_d2_closing_bridges_a_gap_of_one_or_two_cells_not_three():
    for gap, n_expected in ((1, 3), (2, 4), (3, 2)):
        uv, h = cells_points({(0, 0): [0.01], (gap + 1, 0): [0.03]})
        e = M.envelope(uv, h)
        assert e.n_cells == n_expected, (gap, e)
    uv, h = cells_points({(0, 0): [0.01], (2, 0): [0.03]})
    g = M.footprint_heights(uv, h)
    assert sorted(g.H[g.F]) == pytest.approx([0.01, 0.02, 0.03])                  # the gap takes the mean of its filled neighbours
    uv, h = cells_points({(0, 0): [0.01], (3, 0): [0.03]})
    g = M.footprint_heights(uv, h)
    assert sorted(g.H[g.F]) == pytest.approx([0.01, 0.01, 0.03, 0.03])           # synchronous passes: each gap cell sees one filled neighbour at the start
    assert M.envelope(uv, h).V_env == pytest.approx(C * C * 0.08, rel=1e-12)


def test_d2_cells_still_empty_after_50_passes_count_zero():
    n = 121
    cells = {(i, j): [0.01] for i in range(n) for j in range(n) if i in (0, n - 1) or j in (0, n - 1)}
    uv, h = cells_points(cells)
    e = M.envelope(uv, h)
    assert e.n_cells == n * n
    assert e.n_empty == (n - 2 - 2 * M.FILL_PASSES) ** 2 == 361
    assert e.V_env == pytest.approx(C * C * 0.01 * (n * n - 361), rel=1e-9)
    assert e.h99 == pytest.approx(0.01)


def test_d2_two_millimetre_floor_and_the_cell_index():
    uv = np.array([[0.0005, 0.0005], [0.0025, 0.0005], [0.0045, 0.0005]])
    e = M.envelope(uv, np.array([0.002, 0.0020001, 0.0019]))
    assert e.n_cells == 1                                                      # only the point strictly above 2 mm is kept
    uv = np.array([[0.003999, 0.0], [0.004, 0.0]])
    g = M.footprint_heights(uv, np.array([0.01, 0.02]))
    rows = g.origin[0] + np.flatnonzero(g.F.any(1))
    assert rows.tolist() == [1, 2] and g.F.sum() == 2                          # floor(0.003999 / c) = 1, floor(0.004 / c) = 2


def test_d2_stat_max_and_mean_and_order_independence():
    uv = np.array([[0.0005, 0.0005], [0.0015, 0.0015], [0.0010, 0.0010]])
    h = np.array([0.01, 0.03, 0.02])
    assert M.envelope(uv, h, stat="max").V_env == pytest.approx(C * C * 0.03)
    assert M.envelope(uv, h, stat="mean").V_env == pytest.approx(C * C * 0.02)
    perm = np.random.default_rng(0).permutation(len(h))
    e1, e2 = M.envelope(uv[perm], h[perm], stat="max"), M.envelope(uv, h, stat="max")
    assert (e1.V_env, e1.A, e1.h99, e1.n_cells) == (e2.V_env, e2.A, e2.h99, e2.n_cells)
    with pytest.raises(ValueError):
        M.envelope(uv, h, stat="median")
    assert M.envelope(np.zeros((0, 2)), np.zeros(0)).n_cells == 0


def test_d2_h99_L_W_on_a_ramp_rectangle():
    cells = {(i, j): [0.01 + 0.0001 * i] for i in range(100) for j in range(50)}
    uv, h = cells_points(cells)
    e = M.envelope(uv, h)
    assert e.n_cells == 5000 and e.n_empty == 0
    assert e.V_env == pytest.approx(C * C * 50 * (100 * 0.01 + 0.0001 * 4950), rel=1e-9)
    assert e.h99 == pytest.approx(0.01 + 0.0001 * 98.01, abs=1e-9)
    assert e.L == pytest.approx(99 * C, rel=1e-9) and e.W == pytest.approx(49 * C, rel=1e-9)


# ------------------------------------------------------------------------------------------------------------------------------ A3.4 point 1: the block maximum (stat="bmax", R19)
def literal_bmax(uv, h):
    """The rule of A3.4 point 1 as a literal loop on the footprint F that the operator returns: H(cell) = the largest height among the points of the 3 x 3 block of cells centred on the cell, for every cell of
    F whose block holds a point; the other cells of F take the mean of their filled 4-neighbours in synchronous passes (at most 50), cells still empty count 0.
    Returns (Grid of the operator, {cell: H}, cells of F, number of cells of F whose block holds no point)."""
    keep = h > M.H_MIN
    top = {}
    for (i, j), z in zip(map(tuple, np.floor(uv[keep] / C).astype(np.int64)), h[keep]):
        top[(i, j)] = max(top.get((i, j), -math.inf), float(z))
    g = M.footprint_heights(uv, h, stat="bmax")
    cells = [(g.origin[0] + int(a), g.origin[1] + int(b)) for a, b in zip(*np.nonzero(g.F))]
    H = {}
    for (i, j) in cells:
        block = [top[(i + di, j + dj)] for di in (-1, 0, 1) for dj in (-1, 0, 1) if (i + di, j + dj) in top]
        if block:
            H[(i, j)] = max(block)
    n_fill = len(cells) - len(H)
    for _ in range(M.FILL_PASSES):
        new = {}
        for (i, j) in cells:
            if (i, j) in H:
                continue
            nb = [H[(i + di, j + dj)] for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (i + di, j + dj) in H]
            if nb:
                new[(i, j)] = sum(nb) / len(nb)
        if not new:
            break
        H.update(new)
    return g, H, cells, n_fill


def test_d2_bmax_equals_the_literal_block_rule_on_a_ring_cloud_with_a_hole():
    """Random heights on an annulus (inner radius 16 mm, outer 40 mm, about 3 points per cell) plus a separate blob: the footprint rule fills the hole, and the inner cells of the hole have no point in their 3 x 3
    block, so the fill branch is exercised.  The operator equals the literal loop on every cell of F (values, and the cells still empty), F is the footprint of the other statistics, and V_env(bmax) >= V_env(max)."""
    rng = np.random.default_rng(7)
    n = 3000
    r = np.sqrt(0.016 ** 2 + rng.random(n) * (0.040 ** 2 - 0.016 ** 2))
    a = 2.0 * np.pi * rng.random(n)
    uv = np.concatenate([np.stack([r * np.cos(a), r * np.sin(a)], 1), rng.normal(size=(300, 2)) * 0.004 + np.array([0.09, 0.01])])
    h = 0.005 + 0.03 * rng.random(len(uv))
    g, H, cells, n_fill = literal_bmax(uv, h)
    assert len(cells) == int(g.F.sum()) > 1100 and n_fill > 50
    for (i, j) in cells:
        assert g.H[i - g.origin[0], j - g.origin[1]] == pytest.approx(H.get((i, j), 0.0), rel=1e-12, abs=1e-15), (i, j)
    assert g.n_empty == sum(1 for c in cells if c not in H)
    assert np.array_equal(g.F, M.footprint_heights(uv, h, stat="max").F) and np.array_equal(g.F, M.footprint_heights(uv, h, stat="mean").F)
    eb, em = M.envelope(uv, h, stat="bmax"), M.envelope(uv, h, stat="max")
    assert eb.V_env >= em.V_env and eb.A == em.A and eb.n_cells == em.n_cells and (eb.L, eb.W) == (em.L, em.W)
    assert eb.V_env == pytest.approx(C * C * sum(H.get(c, 0.0) for c in cells), rel=1e-12)
    assert eb.h99 == pytest.approx(float(np.percentile([H.get(c, 0.0) for c in cells], 99)), rel=1e-12)       # h99 is taken on the same H


def test_d2_bmax_a_lone_low_point_next_to_a_top_point_takes_the_top_height():
    uv, h = cells_points({(0, 0): [0.005], (1, 0): [0.04]})                    # a flank or underside point of 5 mm in the cell next to a top point of 40 mm
    g = M.footprint_heights(uv, h, stat="bmax")
    assert g.F.sum() == 2 and np.allclose(g.H[g.F], 0.04)
    e = M.envelope(uv, h, stat="bmax")
    assert e.V_env == pytest.approx(2 * C * C * 0.04, rel=1e-12) and e.h99 == pytest.approx(0.04) and e.n_empty == 0
    assert M.envelope(uv, h, stat="max").V_env == pytest.approx(C * C * 0.045, rel=1e-12)       # the cell maximum keeps the low point's height
    cells = {(i, j): [0.05] for i in range(3) for j in range(3)}
    cells[(1, 1)] = [0.01]                                                   # the middle cell holds only a low point, its eight neighbours hold top points
    uv, h = cells_points(cells)
    assert M.envelope(uv, h, stat="bmax").V_env == pytest.approx(9 * C * C * 0.05, rel=1e-12)
    assert M.envelope(uv, h, stat="max").V_env == pytest.approx(C * C * (8 * 0.05 + 0.01), rel=1e-12)


def test_d2_bmax_cells_whose_block_holds_no_point_take_the_fill_rule():
    """A ring of 9 x 9 cells at 20 mm with the cell (0, 4) at 50 mm; the 7 x 7 interior is empty and the footprint fills it.  The cells (0..1, 3..5) hold the spike in their block (50 mm); the other cells of the ring and
    of the first interior layer 20 mm; the 25 cells of the middle (i, j in 2..6) have no point in their block and take the neighbour fill: pass 1 the border of the middle (50 mm at (2, 3..5), 20 mm elsewhere),
    pass 2 its 3 x 3 inside ((3, 3) and (3, 5) 35 mm, (3, 4) 50 mm, five cells 20 mm), pass 3 (4, 4) = (50 + 20 + 20 + 20) / 4 = 27.5 mm.  Sum of H = 6 x 50 + 50 x 20 + (3 x 50 + 13 x 20 + 35 + 35 + 50 + 5 x 20 + 27.5) = 1957.5 mm."""
    cells = {(i, j): [0.02] for i in range(9) for j in range(9) if i in (0, 8) or j in (0, 8)}
    cells[(0, 4)] = [0.05]
    uv, h = cells_points(cells)
    g = M.footprint_heights(uv, h, stat="bmax")
    e = M.envelope(uv, h, stat="bmax")
    assert e.n_cells == 81 and e.n_empty == 0 and e.A == pytest.approx(81 * C * C)
    assert e.V_env == pytest.approx(C * C * 1.9575, rel=1e-12)

    def at(i, j):
        return g.H[i - g.origin[0], j - g.origin[1]]

    assert at(0, 4) == pytest.approx(0.05) and at(1, 3) == pytest.approx(0.05) and at(0, 5) == pytest.approx(0.05) and at(1, 2) == pytest.approx(0.02) and at(2, 1) == pytest.approx(0.02)
    assert at(2, 2) == pytest.approx(0.02) and at(2, 4) == pytest.approx(0.05) and at(3, 3) == pytest.approx(0.035) and at(3, 5) == pytest.approx(0.035) and at(3, 4) == pytest.approx(0.05)
    assert at(4, 4) == pytest.approx(0.0275) and at(5, 4) == pytest.approx(0.02)
    assert M.envelope(uv, h, stat="max").V_env < e.V_env                       # the block maximum is never below the cell maximum


def test_d2_bmax_never_grows_the_footprint():
    uv, h = cells_points({(0, 0): [0.02], (4, 0): [0.04]})                  # a gap of three cells: the closing does not bridge it; the cells between hold a point in their blocks but are not in F
    e = M.envelope(uv, h, stat="bmax")
    assert e.n_cells == 2 and e.A == pytest.approx(2 * C * C) and e.V_env == pytest.approx(C * C * 0.06, rel=1e-12)
    uv, h = cells_points({(0, 0): [0.01], (1, 0): [0.05], (0, 1): [0.02]})  # an L of three cells: F is the L (the corner (1, 1), whose block holds all three points, is not added)
    g = M.footprint_heights(uv, h, stat="bmax")
    assert g.F.sum() == 3 and np.allclose(g.H[g.F], 0.05)
    assert M.envelope(uv, h, stat="max").V_env == pytest.approx(C * C * 0.08, rel=1e-12)
    assert M.envelope(uv, h, stat="bmax").V_env == pytest.approx(C * C * 0.15, rel=1e-12)


def test_d2_bmax_overstates_a_ramp_by_one_cell_width_times_the_slope_and_not_a_flat_top():
    cells = {(i, j): [0.01 + 0.0001 * i] for i in range(100) for j in range(50)}      # the ramp of the h99 / L / W test: 0.1 mm per 2 mm cell, a slope of 0.05
    uv, h = cells_points(cells)
    mx, bx = M.envelope(uv, h, stat="max"), M.envelope(uv, h, stat="bmax")
    assert bx.V_env - mx.V_env == pytest.approx(C * C * 50 * 0.0001 * 99, rel=1e-9)      # every column but the last takes the height of its higher neighbour
    assert bx.n_cells == mx.n_cells == 5000 and bx.A == mx.A
    uv, h = cells_points({(i, j): [0.02] for i in range(30) for j in range(20)})
    assert M.envelope(uv, h, stat="bmax").V_env == pytest.approx(M.envelope(uv, h, stat="max").V_env, rel=1e-12)


def test_bmax_sphere_an_underside_sample_cannot_set_a_cell_but_the_cell_maximum_can():
    """Mechanism 1 of A3.4: a closed pool of a sphere (R = 40 mm) drawn at the scan's density (about 1.3 points per 2 mm cell on the upper surface) has cells without a top sample; the cell maximum then takes an
    underside sample (low) and V_env comes out far too small, while a block of 3 x 3 cells always holds a top point.  Reference: the upper surface alone at the same density on it."""
    R = 0.04
    P, N = sample_sphere(R, np.array([0.0137, -0.0089, R]), 200_000, np.random.default_rng(31))
    uv, h = M._plan_heights(P, UP)
    rng = np.random.default_rng(32)
    idx_top = rng.choice(np.flatnonzero(N[:, 2] > 0.0), 3200, replace=False)
    idx_all = rng.choice(len(P), 6400, replace=False)
    v = {s: (M.envelope(uv[idx_top], h[idx_top], stat=s).V_env, M.envelope(uv[idx_all], h[idx_all], stat=s).V_env) for s in ("max", "bmax")}
    print(f"\nsphere, V_env of the closed pool over that of the upper surface alone at the same density: max {v['max'][1] / v['max'][0]:.4f}, bmax {v['bmax'][1] / v['bmax'][0]:.4f}; "
          f"bmax over max on the upper surface {v['bmax'][0] / v['max'][0]:.4f}")
    assert v["max"][1] < 0.95 * v["max"][0]
    assert abs(v["bmax"][1] / v["bmax"][0] - 1.0) < 0.02
    assert v["bmax"][0] > v["max"][0]


def test_the_legacy_pair_is_reachable_by_its_name_only_and_the_four_pairs_are_those_of_a34():
    assert M.PAIRS == ("a", "b", "c", "d") and M.LEGACY_PAIR == "TOP-MAX" and M.LEGACY_PAIR not in M.PAIRS and M.pair_spec(M.LEGACY_PAIR) == ("max", False)
    assert [M.PAIR_SPEC[p] for p in M.PAIRS] == [("bmax", False), ("bmax", True), ("max", True), ("mean", True)]
    assert [M.PAIR_NAME[p] for p in M.PAIRS] == ["TOP-BMAX", "VIS-BMAX", "VIS-MAX", "VIS-MEAN"]
    assert M.TAU == 0.008 and set(M.ADMISSIBLE_PAIRS) <= set(M.PAIRS)
    with pytest.raises(ValueError):
        M.pair_spec("e")
    V, F = box_mesh(0.1, 0.08, 0.04)
    P, _ = M.sample_surface(V, F, n=50_000, seed=0)
    assert M.fullness(P, M.mesh_volume(V, F), UP, M.LEGACY_PAIR, dense=True).rho == pytest.approx(1.0, rel=0.1)       # the dense algebra of G2a by its explicit name
    with pytest.raises(ValueError):
        M.footprint_heights(np.zeros((1, 2)), np.ones(1), stat="median")


def test_max_and_mean_differ_on_a_sphere_so_a_silent_swap_is_caught():
    """On the upward-facing samples of a sphere (a stand-in for the visible set; the mean of a closed set mixes top and underside and is not one of the declared pairs)."""
    V, F = uv_sphere(0.04, 60, 120)
    P, N = M.sample_surface(V, F, n=200_000, seed=3)
    top = N @ UP > 0.0
    vol = M.mesh_volume(V, F)
    mx = M.mesh_envelope(P, UP, top, "max").V_env
    mn = M.mesh_envelope(P, UP, top, "mean").V_env
    assert mx > mn * 1.01, (mx, mn)
    assert vol / mx < vol / mn - 0.01


def test_discretisation_effect_at_food_size_is_recorded():
    """A sphere of R = 40 mm at c = 2 mm and the box 100 x 80 x 40 mm off the cell grid (the numbers of the effect described in the module docstring; the asserts are brackets of what the
    implementation gives, not claims about the truth): the sphere's rho is several percent below 0.8 and the deficit roughly halves with c; the unaligned box's rho is L W / (n_x n_y c^2)."""
    V, F = uv_sphere(0.04, 90, 180)
    P, _ = M.sample_surface(V, F, n=200_000, seed=0)
    vol = M.mesh_volume(V, F)
    r = {c: M.fullness(P, vol, UP, M.LEGACY_PAIR, c=c, dense=True).rho for c in (0.002, 0.001)}
    assert 0.70 < r[0.002] < 0.78 and r[0.002] < r[0.001] < 0.8, r
    assert (0.8 - r[0.001]) < 0.65 * (0.8 - r[0.002]), r
    L, W, H, x0, y0 = 0.1, 0.08, 0.04, 0.5 * C, 0.5 * C
    Vb, Fb = box_mesh(L, W, H, x0, y0)
    Pb, _ = M.sample_surface(Vb, Fb, n=200_000, seed=0)
    nx = math.floor((x0 + L) / C) - math.floor(x0 / C) + 1
    ny = math.floor((y0 + W) / C) - math.floor(y0 / C) + 1
    assert M.fullness(Pb, M.mesh_volume(Vb, Fb), UP, M.LEGACY_PAIR, dense=True).rho == pytest.approx(L * W / (nx * ny * C * C), rel=1e-3)


# ------------------------------------------------------------------------------------------------------------------------------ meshes and the sampler
def test_sampler_is_deterministic_area_weighted_and_outward():
    V, F = box_mesh(0.3, 0.2, 0.1)
    P1, N1 = M.sample_surface(V, F, n=100_000, seed=0)
    P2, N2 = M.sample_surface(V, F, n=100_000, seed=0)
    P3, _ = M.sample_surface(V, F, n=100_000, seed=1)
    assert np.array_equal(P1, P2) and np.array_equal(N1, N2) and not np.array_equal(P1, P3)
    assert np.allclose(np.linalg.norm(N1, axis=1), 1.0)
    area = 2 * (0.3 * 0.2 + 0.3 * 0.1 + 0.2 * 0.1)
    assert (np.abs(P1[:, 2] - 0.1) < 1e-12).mean() == pytest.approx(0.3 * 0.2 / area, abs=0.01)
    ctr = np.array([0.15, 0.1, 0.05])
    assert ((P1 - ctr) * N1).sum(1).min() > 0.0                                              # outward
    Vi, Fi = V, F[:, [0, 2, 1]]                                                              # inward winding of a closed mesh
    Pi, Ni = M.sample_surface(Vi, Fi, n=1000, seed=0)
    assert ((Pi - ctr) * Ni).sum(1).min() > 0.0                                              # flipped to outward
    _, No = M.sample_surface(Vi, Fi, n=1000, seed=0, outward=False)
    assert ((Pi - ctr) * No).sum(1).max() < 0.0
    assert np.all((P1 >= -1e-12) & (P1 <= np.array([0.3, 0.2, 0.1]) + 1e-12))


def test_closure_and_centre_of_volume():
    V, F = box_mesh(0.3, 0.2, 0.1)
    assert M.closure(F) == (True, True)
    assert M.closure(F[:-1]) == (False, True)                                                 # one face missing: open
    Fbad = F.copy()
    Fbad[0] = Fbad[0][[0, 2, 1]]                                                              # one face flipped: edges shared twice, a directed edge used twice
    assert M.closure(Fbad) == (True, False)
    vol, cen = M.mesh_volume_centroid(V + np.array([5.0, -3.0, 1.0]), F)
    assert vol == pytest.approx(0.006, rel=1e-12) and cen == pytest.approx([5.15, -2.9, 1.05], abs=1e-12)


# ------------------------------------------------------------------------------------------------------------------------------ D4 levelling, other rules
def tangent_prism(phis_deg, r=0.1, length=0.5):
    """Prism of the polygon whose edges are the lines n_k . p = r, n_k = (sin phi_k, -cos phi_k) in (x, z) (phi measured from down toward +x), extruded along y."""
    ph = np.radians(phis_deg)
    nk = np.stack([np.sin(ph), -np.cos(ph)], 1)
    poly = [np.linalg.solve(np.stack([nk[k], nk[(k + 1) % len(ph)]]), [r, r]) for k in range(len(ph))]
    return prism_mesh(poly, length)


def test_level_rules_largest_and_nearest_pick_different_facets():
    V, F = tangent_prism([10.0, 80.0, 150.0, 220.0, 320.0])
    Rl, al, il = M.level(V, F, DOWN, rule="largest")
    Rn, an, inn = M.level(V, F, DOWN, rule="nearest")
    assert il["n_resting"] == 2 and il["n_candidates"] == 2 and il["centre"] == "hull"
    assert al == pytest.approx(40.0, abs=1e-6) and an == pytest.approx(10.0, abs=1e-6)
    assert il["facet_normal"] == pytest.approx([-math.sin(math.radians(40.0)), 0.0, -math.cos(math.radians(40.0))], abs=1e-9)
    assert Rl @ np.array(il["facet_normal"]) == pytest.approx(DOWN, abs=1e-9)
    assert Rn @ np.array(inn["facet_normal"]) == pytest.approx(DOWN, abs=1e-9)
    R0, a0, i0 = M.level(V, F, DOWN, min_area_frac=0.9)
    assert not i0["levelled"] and a0 == 0.0 and np.array_equal(R0, np.eye(3))
    R1, a1, i1 = M.level(V, F, DOWN, down_deg=5.0)
    assert not i1["levelled"]


def first_fit_reference(nrm, area, facet_deg, min_rel_area=1e-12):
    """The literal rule of D4: triangles by decreasing area, each joins the first facet (order of creation) whose seed normal is within the angle, else starts one."""
    cmin = math.cos(math.radians(facet_deg))
    label = np.full(len(nrm), -1, np.int64)
    seeds = []
    for t in np.argsort(-area, kind="stable"):
        if not area[t] > min_rel_area * area.max():
            continue
        for f, s in enumerate(seeds):
            if nrm[s] @ nrm[t] >= cmin:
                label[t] = f
                break
        else:
            seeds.append(t)
            label[t] = len(seeds) - 1
    return label, np.array(seeds, np.int64)


def test_facet_groups_equal_the_literal_first_fit_loop():
    rng = np.random.default_rng(13)
    for T, spread in ((600, 1.0), (900, 0.08), (400, 0.02)):                # uniform normals, clustered normals, tight clusters
        base = rng.normal(size=(T, 3))
        nrm = base / np.linalg.norm(base, axis=1, keepdims=True)
        if spread < 1.0:
            nrm = nrm[rng.integers(0, 12, T)] + spread * rng.normal(size=(T, 3))
            nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
        area = rng.random(T) ** 3 + 1e-3
        area[rng.integers(0, T, 5)] = 0.0                                        # zero-area triangles are skipped
        for deg in (5.0, 12.0):
            lab, seeds = M.facet_groups(nrm, area, deg)
            ref_lab, ref_seeds = first_fit_reference(nrm, area, deg)
            assert np.array_equal(lab, ref_lab) and np.array_equal(seeds, ref_seeds), (T, spread, deg)
    assert M.facet_groups(np.zeros((0, 3)), np.zeros(0))[1].size == 0


def test_level_does_not_rest_on_a_chamfer_the_centre_of_volume_projects_outside_of():
    V, F = prism_mesh([(0, 0), (0.55, 0), (0.6, 0.05), (0.6, 0.1), (0, 0.1)], 0.4)
    Vt = V @ rot_y(math.radians(-30.0)).T                                  # bottom normal 30 deg from down, chamfer normal 15 deg from down on the other side
    R, a, info = M.level(Vt, F, DOWN, rule="nearest")
    assert info["n_candidates"] == 2 and info["n_resting"] == 1
    assert a == pytest.approx(30.0, abs=1e-6)


def test_level_open_mesh_uses_the_hull_centre_and_a_degenerate_mesh_is_left_alone():
    V, F = box_mesh(0.5, 0.4, 0.3)
    Vt = V @ rot_y(math.radians(20.0)).T
    R, a, info = M.level(Vt, F[:-1], DOWN)
    assert info["centre"] == "hull" and a == pytest.approx(20.0, abs=1e-6)
    flat = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], float)
    R, a, info = M.level(flat, np.array([[0, 1, 2], [0, 2, 3]]), DOWN)
    assert not info["levelled"] and a == 0.0 and "hull failed" in info["reason"]
    assert M.rotation_between([0, 0, -1], [0, 0, -1]) == pytest.approx(np.eye(3))


# ------------------------------------------------------------------------------------------------------------------------------ D5 arms, D7 fusion
def test_cell_arms_medians_and_the_three_view_rule():
    scan = M.Envelope(A=0.01, V_env=1.0e-4, h99=0.04, L=0.12, W=0.08, n_cells=2500, n_empty=0)
    views = {"vol": [2e-5, 3e-5, 2.5e-5, 4e-5], "venv0": [1e-4, 1.5e-4, 1.2e-4, 2e-4], "venv": [5e-5, 6e-5, 5.5e-5, 8e-5],
             "h99": [0.03, 0.05, 0.04, 0.06], "L": [0.10, 0.14, 0.12, 0.16], "W": [0.07, 0.09, 0.08, 0.10]}
    a = M.cell_arms(scan, views, carve=7.0e-5)
    rho0 = [v / e for v, e in zip(views["vol"], views["venv0"])]
    rho1 = [v / e for v, e in zip(views["vol"], views["venv"])]
    assert a["P_env"] == 1.0e-4
    assert a["P_rho0"] == pytest.approx(1e-4 * np.median(rho0)) and a["P_rho"] == pytest.approx(1e-4 * np.median(rho1))
    ext = [v * ((0.04 / h) * (0.12 / L)) ** 1.5 for v, h, L in zip(views["vol"], views["h99"], views["L"])]
    ext3 = [v * (0.12 / L) * (0.08 / W) * (0.04 / h) for v, h, L, W in zip(views["vol"], views["h99"], views["L"], views["W"])]
    assert a["P_ext"] == pytest.approx(np.median(ext)) and a["P_ext3"] == pytest.approx(np.median(ext3))
    assert a["PB075"] == pytest.approx(math.exp(0.75 * math.log(a["P_rho"]) + 0.25 * math.log(7.0e-5)))
    with pytest.raises(TypeError):
        M.cell_arms(scan, views, carve=7.0e-5, blend_kind="linear")            # A3.3 point 3: the log-blend is the only form of PB075 on the data path
    with pytest.raises(TypeError):
        M.blend_volumes(1.0e-4, 2.0e-4, kind="linear")
    assert "P_env_d" not in a and "P_rho_d" not in a                           # no delta given: no repaired arms
    assert min(a["n_P_rho0"], a["n_P_rho"], a["n_P_ext"], a["n_P_ext3"]) == 4
    two = {kk: list(vv[:2]) for kk, vv in views.items()}                       # two usable views: every arm that needs the views is missing
    b = M.cell_arms(scan, two, carve=7.0e-5)
    assert all(math.isnan(b[k]) for k in ("P_rho0", "P_rho", "P_ext", "P_ext3", "PB075")) and b["P_env"] == 1.0e-4
    bad = {k: list(v) for k, v in views.items()}
    bad["venv"][1] = float("nan")                                               # one unusable view among four: three remain
    c = M.cell_arms(scan, bad)
    assert c["n_P_rho"] == 3 and c["P_rho"] == pytest.approx(1e-4 * np.median([rho1[0], rho1[2], rho1[3]])) and math.isnan(c["PB075"])
    assert c["n_P_rho0"] == 4


def test_plan_and_height_scales_reproduce_rho_times_the_scan_envelope():
    mesh = M.Envelope(A=0.012, V_env=3.0e-4, h99=0.05, L=0.13, W=0.1, n_cells=3000, n_empty=0)
    scan = M.Envelope(A=0.008, V_env=1.8e-4, h99=0.04, L=0.1, W=0.08, n_cells=2000, n_empty=0)
    vol = 2.4e-4
    sxy, sz = M.plan_height_scales(scan, mesh)
    assert vol * sxy ** 2 * sz == pytest.approx(vol / mesh.V_env * scan.V_env, rel=1e-12)
    V, F = box_mesh(0.1, 0.08, 0.05)
    Vs = M.scale_plan_height(V, UP, 0.7, 1.3)
    assert M.mesh_volume(Vs, F) == pytest.approx(M.mesh_volume(V, F) * 0.7 ** 2 * 1.3, rel=1e-12)
    assert Vs.mean(0) == pytest.approx(V.mean(0), abs=1e-12)
    assert np.ptp(Vs[:, 2]) == pytest.approx(1.3 * 0.05) and np.ptp(Vs[:, 0]) == pytest.approx(0.7 * 0.1)


def test_po_rho_is_the_scan_envelope_times_the_true_ratio():
    true_env = M.Envelope(A=0.01, V_env=2.0e-4, h99=0.05, L=0.1, W=0.1, n_cells=2500, n_empty=0)
    rt = M.rho_true(1.5e-4, true_env)
    assert rt == pytest.approx(0.75) and M.po_rho(1.2e-4, rt) == pytest.approx(0.9e-4)


def test_fuse_rules_on_hand_made_stacks_including_the_tie():
    s = np.array([[2, 1, -1, -2, 0.5], [1, -1, -1, 3, -0.5], [-3, 2, -1, 1, -0.5]], float)
    assert M.fuse(s, "mean").tolist() == [False, True, False, True, False]          # column 0 sums to exactly 0: strict > 0 leaves it empty
    assert M.fuse(s, "median").tolist() == [True, True, False, True, False]
    assert M.fuse(s, "majority").tolist() == [True, True, False, True, False]
    e = np.array([[2, 1, -1], [-1, -1, 1]], float)                                  # an even number of views
    assert M.fuse(e, "mean").tolist() == [True, False, False]                       # a tie of the sums (column 1) is empty
    assert M.fuse(e, "median").tolist() == [True, False, False]
    assert M.fuse(e, "majority").tolist() == [False, False, False]                  # one of two is not more than half, whatever the distances
    occ = np.array([[1, 1, 0, 0], [1, 0, 1, 0]], bool)
    assert M.fuse(occ, "majority").tolist() == [True, False, False, False] and M.fuse(occ, "mean").tolist() == [True, False, False, False]
    with pytest.raises(ValueError):
        M.fuse(s, "max")


def test_signed_distance_and_a_one_view_fusion_is_the_occupancy():
    occ = np.zeros((9, 9, 9), bool)
    occ[2:7, 2:7, 2:7] = True
    sd = M.signed_distance(occ)
    assert sd[4, 4, 4] == pytest.approx(3.0) and sd[0, 4, 4] == pytest.approx(-2.0) and (sd[occ] >= 1).all() and (sd[~occ] <= -1).all()
    for rule in ("mean", "median", "majority"):
        assert np.array_equal(M.fuse(sd[None], rule), occ)


def test_column_envelope_hand_made():
    occ = np.zeros((3, 3, 6), bool)
    occ[0, 0, 0:3] = True                      # top index 2 -> (2 + 1) p - p / 2 = 2.5 p
    occ[1, 2, 1:5] = True                      # floating column, top index 4 -> 4.5 p
    ce = M.column_envelope(occ, 0.002)
    assert ce.n_cols == 2 and ce.V_env == pytest.approx(0.002 ** 3 * 7.0, rel=1e-12) and ce.A == pytest.approx(2 * 0.002 ** 2)
    assert M.column_envelope(np.moveaxis(occ, -1, 0), 0.002, axis=0).V_env == pytest.approx(ce.V_env)


def touched_ball(R, p, phase=(0.3, 0.6, 0.1)):
    """Every cell [i p, (i + 1) p)^3 that the closed ball of radius R touches (the ball's centre at `phase` cells off a cell corner)."""
    n = int(math.ceil(2 * R / p)) + 6
    ctr = n * p / 2.0 + np.array(phase) * p
    lo = np.arange(n) * p
    d = [np.maximum(0.0, np.maximum(lo - ctr[a], ctr[a] - (lo + p))) ** 2 for a in range(3)]
    return (d[0][:, None, None] + d[1][None, :, None] + d[2][None, None, :]) <= R * R


def test_v1_volume_corrects_the_touched_ball():
    """The raw count of a ball rasterised as 'every cell the ball touches' is 6 to 11 % too big at R = 40 mm, p = 1.5 mm (derived: 2.25 p / R = 8.4 %); V1 is within 2 %."""
    R, p = 0.04, 0.0015
    true = 4.0 / 3.0 * math.pi * R ** 3
    for phase in ((0.3, 0.6, 0.1), (0.0, 0.0, 0.0), (0.5, 0.5, 0.5), (0.77, 0.21, 0.43)):
        occ = touched_ball(R, p, phase)
        raw = occ.sum() * p ** 3
        assert 1.06 < raw / true < 1.11, (phase, raw / true)
        assert abs(M.v1_volume(occ, p) / true - 1.0) < 0.02, (phase, M.v1_volume(occ, p) / true)


# ------------------------------------------------------------------------------------------------------------------------------ D5 / D6 leave-one-category-out
def planted(err):
    """3 categories x 4 items x 2 sensors, true about 100 mL (varying by item); every item's PO volume of pair p is off by err[p] percent."""
    rng = np.random.default_rng(5)
    cat = np.repeat(["A", "B", "C"], 8)
    sensor = np.tile(np.repeat(["ip", "v3b"], 4), 3)
    true = 100.0 * (1.0 + 0.3 * rng.random(24))
    po = {p: true * (1.0 + e / 100.0) for p, e in zip("abcd", err)}
    return cat, sensor, true, po


ABC = ("a", "b", "c")


def test_pair_choice_zero_point_three_rule():
    cat, sensor, true, po = planted((5.0, 4.85, 5.3))
    p, sc = M.choose_pair(po, true, cat, sensor, "A", admissible=ABC)
    assert p == "a" and sc["b"] < sc["a"]                                    # b is lower by 0.15: below 0.3 goes to the earlier pair
    cat, sensor, true, po = planted((5.0, 4.6, 5.3))
    assert M.choose_pair(po, true, cat, sensor, "A", admissible=ABC)[0] == "b"              # lower by 0.4: the later pair wins
    cat, sensor, true, po = planted((5.0, 4.8, 4.55))
    assert M.choose_pair(po, true, cat, sensor, "A", admissible=ABC)[0] == "b"              # R13: the earliest pair within 0.3 of the best (c); a tournament would say c
    assert M.choose_pair(po, true, cat, sensor, "A", tol=0.1, admissible=ABC)[0] == "c"
    assert M.loco_pairs(po, true, cat, sensor, admissible=ABC) == {"A": "b", "B": "b", "C": "b"}
    nan_po = dict(po)
    nan_po["a"] = np.full(24, np.nan)
    assert M.choose_pair(nan_po, true, cat, sensor, "A", admissible=ABC)[0] == "b"


def test_pair_choice_among_the_admissible_pairs_only():
    """A3.4 point 5: D6 chooses among the admissible pairs only, in the order (a), (b), (c), (d), by the rule of A3.3 point 4.  A pair that is not admissible neither wins nor lowers the best it is compared with."""
    cat, sensor, true, po = planted((5.0, 4.8, 4.55, 3.0))
    p, sc = M.choose_pair(po, true, cat, sensor, "A", admissible=ABC)
    assert p == "b" and set(sc) == set(ABC)                                  # d (3.0) is the best but not admissible: best of the admissible 4.55, a is 0.45 above, b 0.25
    assert M.choose_pair(po, true, cat, sensor, "A", admissible=("a", "b", "c", "d"))[0] == "d"       # best 3.0: nothing else within 0.3
    assert M.choose_pair(po, true, cat, sensor, "A", admissible=("c", "b", "a"))[0] == "b"            # the order is the pairs' own, not the argument's
    assert M.choose_pair(po, true, cat, sensor, "A", admissible=("c", "d"))[0] == "d"
    assert M.choose_pair(po, true, cat, sensor, "A", admissible=("c",))[0] == "c"
    assert M.loco_pairs(po, true, cat, sensor, admissible=("b", "c")) == {"A": "b", "B": "b", "C": "b"}
    assert M.choose_pair(po, true, cat, sensor, "A") == M.choose_pair(po, true, cat, sensor, "A", admissible=M.ADMISSIBLE_PAIRS)      # the default is the module's constant
    with pytest.raises(ValueError):
        M.choose_pair(po, true, cat, sensor, "A", admissible=())             # no admissible pair: the stage stops, the planner decides
    with pytest.raises(ValueError):
        M.choose_pair(po, true, cat, sensor, "A", admissible=("a", "e"))
    with pytest.raises(ValueError):
        M.choose_pair(po, true, cat, sensor, "A", admissible=(M.LEGACY_PAIR,))      # the dropped pair TOP-MAX is not a pair
    with pytest.raises(TypeError):
        M.choose_pair(po, true, cat, sensor, "A", order=ABC)                  # the old `order` argument is gone


def test_kappa_helpers():
    cat = np.array(["A", "A", "B", "B", "C", "C"] * 2)
    sensor = np.array(["ip"] * 6 + ["v3b"] * 6)
    true = np.array([10.0, 12, 20, 24, 30, 36, 11, 13, 21, 25, 31, 37])
    venv = np.array([5.0, 5, 8, 8, 10, 10, 4, 4, 7, 7, 9, 9])
    k = M.loco_kappa(true, venv, cat, sensor, "A")
    assert k["ip"] == pytest.approx(np.median([20 / 8, 24 / 8, 30 / 10, 36 / 10]))
    assert k["v3b"] == pytest.approx(np.median([21 / 7, 25 / 7, 31 / 9, 37 / 9]))
    tab = M.kappa_table(true, venv, cat, sensor)
    assert tab[("A", "ip")] == k["ip"] and len(tab) == 6
    out = M.apply_kappa(venv, cat, sensor, tab)
    assert out[0] == pytest.approx(tab[("A", "ip")] * 5.0) and out[8] == pytest.approx(tab[("B", "v3b")] * 7.0)


def test_leak_changing_the_held_out_truth_changes_neither_its_kappa_nor_its_pair():
    rng = np.random.default_rng(7)
    cat = np.repeat(["A", "B", "C", "D"], 6)
    sensor = np.tile(np.repeat(["ip", "v3b"], 3), 4)
    true = 50.0 + 100.0 * rng.random(24)
    venv = true * (1.1 + 0.3 * rng.random(24))
    po = {p: true * (1.0 + rng.normal(0.0, 0.06, 24) + off) for p, off in zip("abcd", (0.0, 0.01, -0.01, 0.02))}
    base_k = M.loco_kappa(true, venv, cat, sensor, "B")
    base_p, base_s = M.choose_pair(po, true, cat, sensor, "B")
    true2, po2 = true.copy(), {p: v.copy() for p, v in po.items()}
    hit = cat == "B"
    true2[hit] = rng.random(hit.sum()) * 1000.0 + 1.0
    for p in po2:
        po2[p][hit] = true2[hit] * (1.0 + rng.normal(0.0, 0.5, hit.sum()))
    assert M.loco_kappa(true2, venv, cat, sensor, "B") == base_k
    p2, s2 = M.choose_pair(po2, true2, cat, sensor, "B")
    assert p2 == base_p and s2 == base_s
    assert M.loco_kappa(true2, venv, cat, sensor, "A") != M.loco_kappa(true, venv, cat, sensor, "A")      # the control: another category's kappa does use B's truth
    assert M.choose_pair(po2, true2, cat, sensor, "A")[1] != M.choose_pair(po, true, cat, sensor, "A")[1]


def test_score_median_is_the_worse_sensors_median_ape():
    sensor = np.array(["ip"] * 3 + ["v3b"] * 3)
    true = np.array([100.0] * 6)
    vol = np.array([110.0, 90, 120, 105, 150, 95])                 # ip APE 10 10 20 -> 10; v3b 5 50 5 -> 5
    assert M.score_median(sensor, None, true, vol) == pytest.approx(10.0)
    assert M.score_median(sensor, None, true, np.where(np.arange(6) == 2, np.nan, vol)) == pytest.approx(10.0)


# ------------------------------------------------------------------------------------------------------------------------------ seat and the per-view sequence
def test_seat_translation_puts_the_vertex_mean_on_item_xy_and_the_lowest_vertex_on_the_plane():
    V, F = box_mesh(0.1, 0.08, 0.05)
    V = V @ rot_y(0.3).T @ rot_z(0.7).T + np.array([0.31, -0.22, 0.4])
    n = M.unit([0.05, -0.02, 1.0])                                   # a tilted plane normal
    d_item, item_xy = 0.013, np.array([0.12, -0.34])
    Vs = V + M.seat_translation(V, n, d_item, item_xy)
    u2, v2 = M.horizontal_basis(n)
    assert np.array([Vs.mean(0) @ u2, Vs.mean(0) @ v2]) == pytest.approx(item_xy, abs=1e-12)
    assert (Vs @ n + d_item).min() == pytest.approx(0.0, abs=1e-12)
    assert np.ptp(Vs - V, axis=0) == pytest.approx(np.zeros(3), abs=1e-15)      # a pure translation: every vertex moves by the same vector


def test_view_stats_sequence_on_a_tilted_box():
    """One view: level (20 deg removed), seat, pool, visibility from 6 cameras, the density matched fullness of every pair for a scan of 3000 points, raw and levelled.  Levelling raises rho of the
    tilted box towards 1.  Pairs (c) VIS-MAX and (d) VIS-MEAN draw the same points (same seeds, same source), so the mean envelope is never above the max envelope.  Pair (a) TOP-BMAX draws from the whole pool
    at the size that puts about n_P points on the visible part, so its envelope is about the VIS-BMAX one, pair (b) (before the note A3.3 the VIS set was a subset of the TOP set and its envelope could not be
    bigger: that assertion holds only for the dense algebra).  Without cameras or n_P the density path raises; dense=True is the dense algebra (VIS pairs None without cameras, pair (a) as with cameras)."""
    L, W, H = 0.1, 0.08, 0.06
    V, F = box_mesh(L, W, H)
    Vt = V @ rot_y(math.radians(20.0)).T
    d_item, item_xy = 0.001, np.array([0.03, -0.02])                 # n = z: the plan axes are (u2, v2) = (y, -x), so the item sits at x = 0.02, y = 0.03
    centre = np.array([0.02, 0.03, 0.03 - d_item])
    poses, K, size, _ = depth_cams(centre, k=6)                                  # the depth image's real pixel size (2.7 mm at 0.5 m)
    cams = (poses, K, size)
    vol = M.mesh_volume(V, F)
    out = M.view_stats(Vt, F, vol, UP, d_item, item_xy, cams=cams, n_P=3000, n_samples=60_000)
    assert out["level"]["levelled"] and out["angle_deg"] == pytest.approx(20.0, abs=1e-6)
    assert set(out["raw"]) == set(out["lev"]) == set(M.PAIRS) == {"a", "b", "c", "d"}
    lev = out["lev"]
    raw = out["raw"]
    for p in "bcd":                                                                  # levelling raises rho towards 1, checked on the pairs with visible samples
        assert lev[p].rho > raw[p].rho + 0.05, (p, lev[p].rho, raw[p].rho)
    assert lev["b"].rho == pytest.approx(1.0, abs=0.1) and lev["c"].rho == pytest.approx(1.0, abs=0.1)
    assert lev["d"].V_env <= lev["c"].V_env and lev["b"].V_env == pytest.approx(lev["a"].V_env, rel=0.05)      # (c), (d) share their draws; (a), (b) have one statistic and the same density on the visible part
    assert all(math.isfinite(out[t][p].rho) and out[t][p].V_env > 0 for t in ("raw", "lev") for p in M.PAIRS)
    for p in M.PAIRS:                                                                # the counts are recorded with the statistics
        f = lev[p]
        assert f.n_pool == 60_000 and 0 < f.n_vis < f.n_pool and f.m == M.match_size(p, 3000, f.n_pool, f.n_vis) and f.n_draws == 16
    with pytest.raises(ValueError):
        M.view_stats(Vt, F, vol, UP, d_item, item_xy, cams=None, n_P=3000, n_samples=1000)
    with pytest.raises(ValueError):
        M.view_stats(Vt, F, vol, UP, d_item, item_xy, cams=cams, n_samples=1000)           # no n_P
    dense = M.view_stats(Vt, F, vol, UP, d_item, item_xy, cams=cams, pairs=("a", "b"), n_samples=60_000, dense=True)
    none = M.view_stats(Vt, F, vol, UP, d_item, item_xy, cams=None, pairs=("a", "b"), n_samples=60_000, dense=True)
    assert none["lev"]["b"] is None and none["raw"]["b"] is None
    assert none["lev"]["a"].rho == dense["lev"]["a"].rho and none["raw"]["a"].V_env == dense["raw"]["a"].V_env
    assert dense["lev"]["b"].V_env <= dense["lev"]["a"].V_env * 1.01                    # dense: the VIS set is a subset of the TOP set


# ------------------------------------------------------------------------------------------------------------------------------ A3.3 / A3.1: helpers of the new tests
REPORT_DIR = "/home/nate/data/foodseg_par/recon/r3"      # scratch of the stage: the G2b table is written here (when the directory exists)
DEPTH_SIZE = (256, 192)                                   # the depth image (width, height) of the synthetic cameras
DEPTH_DIST = 0.5                                          # camera distance from the target (m)
DEPTH_F = DEPTH_DIST / 0.0027                             # focal length in pixels: the real depth image's pixel is about 2.7 mm at 0.5 m


def depth_cams(target, k=24, elev_deg=45.0, dist=DEPTH_DIST, f=DEPTH_F):
    """A ring of k cameras at `elev_deg` elevation and `dist` metres from `target`, focal length `f` pixels (default: the real depth image's pixel size at 0.5 m): (poses, K, size, camera centres)."""
    e = math.radians(elev_deg)
    tgt = np.asarray(target, float)
    centres = np.array([tgt + dist * np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)]) for a in 2.0 * np.pi * np.arange(k) / k])
    return [look_at_c2w(Cc, target=tgt) for Cc in centres], intrinsics(f, *DEPTH_SIZE), DEPTH_SIZE, centres


def facing_any(P, N, centres):
    """Exact visibility of a point of a CONVEX body: a camera at C sees it iff (C - x) . n > 0; True if any camera does."""
    seen = np.zeros(len(P), bool)
    for Cc in centres:
        seen |= ((Cc - P) * N).sum(1) > 0.0
    return seen


def sample_sphere(R, ctr, n, rng):
    g = rng.normal(size=(n, 3))
    N = g / np.linalg.norm(g, axis=1, keepdims=True)
    return ctr + R * N, N


def sample_dome(R, ctr, n, rng):
    """The upper half of a sphere with its flat side down: the curved part (area 2 pi R^2) and the flat bottom disc (pi R^2), uniform on the surface; `ctr` is the centre of the flat side."""
    flat = rng.random(n) >= 2.0 / 3.0
    g = rng.normal(size=(n, 3))
    g[:, 2] = np.abs(g[:, 2])
    N = g / np.linalg.norm(g, axis=1, keepdims=True)
    P = ctr + R * N
    k = int(flat.sum())
    r, a = R * np.sqrt(rng.random(k)), 2.0 * np.pi * rng.random(k)
    P[flat] = ctr + np.stack([r * np.cos(a), r * np.sin(a), np.zeros(k)], 1)
    N[flat] = [0.0, 0.0, -1.0]
    return P, N


def sample_box(L, W, H, n, rng):
    """Uniform samples and outward normals on the surface of the box [0, L] x [0, W] x [0, H] (faces: x low/high, y low/high, z low/high)."""
    dims = np.array([L, W, H])
    area = np.array([W * H, W * H, L * H, L * H, L * W, L * W])
    face = rng.choice(6, size=n, p=area / area.sum())
    P = rng.random((n, 3)) * dims
    N = np.zeros((n, 3))
    for f in range(6):
        axis, side = f // 2, f % 2
        sel = face == f
        P[sel, axis] = side * dims[axis]
        N[sel, axis] = 2.0 * side - 1.0
    return P, N


def fibonacci_sphere(n):
    """n quasi-regular points on the unit sphere (a Fibonacci lattice: spacing about sqrt(8 pi / (sqrt(3) n)))."""
    i = np.arange(n) + 0.5
    z = 1.0 - 2.0 * i / n
    r = np.sqrt(1.0 - z * z)
    a = i * math.pi * (3.0 - math.sqrt(5.0))
    return np.stack([r * np.cos(a), r * np.sin(a), z], 1)


def sphere_pool(n, seed, R=0.04):
    """A pool of n random samples of a sphere of radius R resting on the plane, its visibility mask under the ring of 24 depth cameras, and the exact volume."""
    ctr = np.array([0.0, 0.0, R])
    P, _ = sample_sphere(R, ctr, n, np.random.default_rng(seed))
    poses, K, size, _ = depth_cams(ctr)
    return P, M.visible_mask(P, poses, K, size), 4.0 / 3.0 * math.pi * R ** 3


# ------------------------------------------------------------------------------------------------------------------------------ A3.3 point 2: the refined z-buffer
def test_visible_mask_equals_the_literal_buffer_rule():
    """A literal loop of the rule of A3.3 point 2 on a small image (32 x 24 pixels, refined 4 times): every sample writes its depth to the 3 x 3 block of refined pixels around its own (the part
    of a block beyond the grid is dropped), a sample is visible if it projects inside the image and its depth is within 3 mm of the buffer at its pixel; two cameras, points spread beyond the
    image's border and some behind a camera or on its plane."""
    rng = np.random.default_rng(21)
    K, size, refine, tau = intrinsics(60.0, 32, 24), (32, 24), 4, 0.003
    poses = ring_poses(2, 50.0, 0.3)
    X = np.vstack([rng.normal(size=(4000, 3)) * np.array([0.06, 0.04, 0.03]), rng.normal(size=(1500, 3)) * np.array([0.2, 0.15, 0.05])])     # a dense core inside the image, a wide halo beyond it
    for T in poses:                                                            # the camera centre itself (depth 0) and a point behind the camera
        X = np.vstack([X, T[:3, 3], T[:3, 3] - 0.05 * T[:3, 2]])
    vis = np.zeros(len(X), bool)
    for T in poses:
        xc = (X - T[:3, 3]) @ T[:3, :3]
        z = xc[:, 2]
        buf, own = {}, {}
        for i in range(len(X)):
            if not z[i] > 1e-9:
                continue
            u = K[0, 0] * xc[i, 0] / z[i] + K[0, 2]
            v = K[1, 1] * xc[i, 1] / z[i] + K[1, 2]
            if not (0.0 <= u < size[0] and 0.0 <= v < size[1]):
                continue
            pi, pj = int(math.floor(u * refine)), int(math.floor(v * refine))
            own[i] = (pi, pj)
            for di in (-1, 0, 1):
                for dj in (-1, 0, 1):
                    a, b = pi + di, pj + dj
                    if 0 <= a < refine * size[0] and 0 <= b < refine * size[1]:
                        buf[(a, b)] = min(buf.get((a, b), math.inf), z[i])
        for i, key in own.items():
            if z[i] <= buf[key] + tau:
                vis[i] = True
    got = M.visible_mask(X, poses, K, size, tau=tau, refine=refine)
    assert np.array_equal(got, vis), int((got != vis).sum())
    assert 0.02 < vis.mean() < 0.8 and not got[-1] and not got[-2]                 # occlusion is exercised (many samples per refined block), the camera-plane points are never visible


@lru_cache(maxsize=1)
def real_pixel_rows():
    """Depth image of 256 x 192 pixels of 2.7 mm at 0.5 m (refined: 0.675 mm), ring of 24 cameras at 45 degrees elevation and 0.5 m from the centre of a sphere of R = 40 mm.  Against the closed form of
    the visible share of a sphere (see above) and against the exact facing union of the 24 cameras; the LEAK is the share of the pool that is marked visible but faces no camera (back-surface samples
    seen through the gaps of a sparse pool or at the limb), the LOSS the share of the pool that faces a camera and is not marked.  Three pools: 200 000 random samples, a lattice of 0.5 mm
    spacing (hexagonal packing), and random samples at the density of that lattice.  The numbers are printed (pytest -rP)."""
    R = 0.04
    ctr = np.zeros(3)
    poses, K, size, centres = depth_cams(ctr)
    closed = (1.0 + math.cos(math.radians(45.0) + math.asin(R / DEPTH_DIST))) / 2.0
    n_lat = int(round(4.0 * math.pi * R * R / (math.sqrt(3.0) / 2.0 * 0.0005 ** 2)))
    pools = {"random 200000 (mean spacing 0.32 mm)": sample_sphere(R, ctr, 200_000, np.random.default_rng(5))[0],
             f"lattice {n_lat} (spacing 0.5 mm)": R * fibonacci_sphere(n_lat),
             f"random {n_lat} (mean spacing 0.47 mm)": sample_sphere(R, ctr, n_lat, np.random.default_rng(6))[0]}
    print(f"\nvisibility at {1000 * DEPTH_DIST / DEPTH_F:.2f} mm per pixel (refined {1000 * DEPTH_DIST / DEPTH_F / M.REFINE:.3f} mm): closed form of the visible share {closed:.4f}")
    rows = {}
    for label, P in pools.items():
        marked = M.visible_mask(P, poses, K, size)
        facing = facing_any(P, P / R, centres)
        share, exact = float(marked.mean()), float(facing.mean())
        leak, loss = float((marked & ~facing).mean()), float((facing & ~marked).mean())
        rows[label] = {"share": share, "exact": exact, "leak": leak, "loss": loss}
        print(f"  {label}: share {share:.4f}, error against the closed form {100 * (share - closed):+.2f} points, exact facing union {exact:.4f} (error {100 * (share - exact):+.2f} points), "
              f"leak {100 * leak:.3f} points of the pool, loss {100 * loss:.3f} points")
    first = next(iter(pools.values()))                                           # DIAGNOSTIC (not a gate, the rule of the note is unchanged): the first pool under other tolerances and refinements
    facing = facing_any(first, first / R, centres)
    for tau, refine in ((0.003, 4), (0.005, 4), (0.008, 4), (0.003, 8)):
        marked = M.visible_mask(first, poses, K, size, tau=tau, refine=refine)
        print(f"  diagnostic, first pool, tau {1000 * tau:.0f} mm, refine {refine}: share {marked.mean():.4f} (error {100 * (marked.mean() - closed):+.2f} points), "
              f"leak {100 * (marked & ~facing).mean():.3f}, loss {100 * (facing & ~marked).mean():.3f} points")
    return closed, rows


def test_visibility_leak_at_the_real_pixel_size_is_small():
    """The first caller of the cached helper owns its printed output (pytest -rP), so this passing test runs before the expected-failure one below."""
    closed, rows = real_pixel_rows()
    for label, r in rows.items():
        assert r["leak"] < 0.02, (label, r["leak"])                                  # back-surface samples marked visible: under 2 points of the pool
        assert r["share"] == pytest.approx(r["exact"] + r["leak"] - r["loss"], abs=1e-9)    # bookkeeping


def test_visibility_share_at_the_real_pixel_size_against_the_closed_form():
    """The declared tolerance of G2 (2 points) at the depth image's real pixel size.  Not met by the 3 mm rule of A3.3 point 2 (share error -9.87 points for 200 000 random samples: a strict expected failure in stage
    R3a2); met by the 8 mm rule of A3.4 point 2: -0.18, -0.30 and -0.18 points for the three pools (the numbers are printed by the leak test above, r3/pytest_a34_*.txt)."""
    closed, rows = real_pixel_rows()
    for label, r in rows.items():
        assert abs(r["share"] - closed) < 0.02, (label, r["share"], closed)


# ------------------------------------------------------------------------------------------------------------------------------ A3.3 point 1: density matching
def test_match_size_rules():
    assert M.match_size("b", 4600, 200_000, 150_000) == 4600 and M.match_size("c", 4600, 200_000, 150_000) == 4600
    assert M.match_size("c", 4600, 200_000, 3000) == 3000                          # min(n_P, |VIS|)
    assert M.match_size("a", 4600, 200_000, 160_000) == 5750                       # round(n_P |pool| / |VIS|)
    assert M.match_size("a", 3, 10, 7) == 4 and M.match_size("a", 4600, 200_000, 4000) == 200_000      # round(30 / 7); the cap at |pool|
    assert M.match_size("a", 4600, 200_000, 0) == 200_000                          # no visible sample: the formula's limit
    assert M.match_size("b", 4600, 200_000, 0) == 0 and M.match_size("a", 0, 200_000, 100_000) == 0 and M.match_size("b", 0, 10, 10) == 0
    assert M.match_size("d", 4600, 200_000, 150_000) == 4600 and M.match_size("d", 4600, 200_000, 3000) == 3000      # (d) VIS-MEAN draws from VIS like (b) and (c)
    with pytest.raises(ValueError):
        M.match_size("e", 10, 10, 10)


def test_density_path_refuses_to_run_dense_by_default():
    P, vis, vol = sphere_pool(5_000, 1)
    with pytest.raises(ValueError):
        M.fullness(P, vol, UP, "a")                                                # no n_P, no mask
    with pytest.raises(ValueError):
        M.fullness(P, vol, UP, "a", vis=vis)                                       # no n_P
    with pytest.raises(ValueError):
        M.fullness(P, vol, UP, "a", n_P=100)                                       # no mask: |VIS| enters the size of every pair
    with pytest.raises(ValueError):
        M.fullness(P, vol, UP, "b", dense=True)                                    # a VIS pair always needs the mask
    with pytest.raises(ValueError):
        M.fullness(P, vol, UP, "a", vis=vis[:-1], n_P=100)
    f = M.fullness(P, vol, UP, "a", dense=True)
    assert (f.m, f.n_pool, f.n_vis, f.n_draws) == (len(P), len(P), -1, 1)
    g = M.fullness(P, vol, UP, "b", vis, n_P=10 ** 6)                              # more points wanted than the source has: the whole source, one evaluation
    assert g.m == int(vis.sum()) and g.n_draws == 1 and g.V_env == M.fullness(P, vol, UP, "b", vis, dense=True).V_env
    z = M.fullness(P, vol, UP, "b", np.zeros(len(P), bool), n_P=100)               # nothing visible: empty envelope, no ratio
    assert z.m == 0 and z.V_env == 0.0 and math.isnan(z.rho)


def test_density_matching_counts_seeds_determinism_and_the_mean_of_16_draws():
    P, vis, vol = sphere_pool(60_000, 3)
    n_vis = int(vis.sum())
    assert 0.7 * len(P) < n_vis < 0.9 * len(P)
    uv, h = M._plan_heights(P, UP)
    for pair in M.PAIRS:
        stat, use_vis = M.PAIR_SPEC[pair]
        f = M.fullness(P, vol, UP, pair, vis, n_P=4600)
        m = min(int(round(4600 * len(P) / n_vis)), len(P)) if pair == "a" else min(4600, n_vis)
        assert (f.m, f.n_pool, f.n_vis, f.n_draws) == (m, len(P), n_vis, 16)
        source = np.flatnonzero(vis) if use_vis else np.arange(len(P))
        envs = [M.envelope(uv[idx], h[idx], stat=stat) for idx in (source[np.random.default_rng(s).permutation(len(source))[:m]] for s in range(16))]
        for name in ("A", "V_env", "h99", "L", "W"):
            assert getattr(f, name) == pytest.approx(float(np.mean([getattr(e, name) for e in envs])), rel=1e-12), (pair, name)
        assert f.rho == pytest.approx(vol / float(np.mean([e.V_env for e in envs])), rel=1e-12)
        assert f.V_env != envs[0].V_env and len({e.V_env for e in envs}) > 8        # a draw is not the mean, and the draws differ
        assert f == M.fullness(P, vol, UP, pair, vis, n_P=4600)                      # deterministic
        other = M.fullness(P, vol, UP, pair, vis, n_P=4600, seeds=range(16, 32))
        assert other.V_env != f.V_env and other.V_env == pytest.approx(f.V_env, rel=0.02)
    fa, fb = M.fullness(P, vol, UP, "a", vis, n_P=4600), M.fullness(P, vol, UP, "b", vis, n_P=4600)
    assert fa.m > fb.m == 4600                                                       # TOP-MAX draws from the whole pool: more points, the visible part carries about n_P of them


def test_matched_density_two_pools_of_the_same_sphere_agree_within_1_percent():
    """Two pools of the same sphere (R = 40 mm), 200 000 and 50 000 random samples, go through the density matched fullness for a scan of 4600 points: rho agrees within 1 % for every pair.
    The dense rho of the same pools (every sample enters) is printed for contrast."""
    rho, rho_dense = {}, {}
    for n, seed in ((200_000, 11), (50_000, 12)):
        P, vis, vol = sphere_pool(n, seed)
        rho[n] = {p: M.fullness(P, vol, UP, p, vis, n_P=4600).rho for p in M.PAIRS}
        rho_dense[n] = {p: M.fullness(P, vol, UP, p, vis, dense=True).rho for p in M.PAIRS}
    for p in M.PAIRS:
        diff, dense_diff = rho[200_000][p] / rho[50_000][p] - 1.0, rho_dense[200_000][p] / rho_dense[50_000][p] - 1.0
        print(f"\npair {p}: matched rho {rho[200_000][p]:.4f} (200000) and {rho[50_000][p]:.4f} (50000), difference {100 * diff:+.2f} %; dense rho {rho_dense[200_000][p]:.4f} and {rho_dense[50_000][p]:.4f}, difference {100 * dense_diff:+.2f} %")
        assert abs(diff) < 0.01, (p, diff)


# ------------------------------------------------------------------------------------------------------------------------------ A3.1: the repair
def arms_views():
    return {"vol": [2e-5, 3e-5, 2.5e-5, 4e-5], "venv0": [1e-4, 1.5e-4, 1.2e-4, 2e-4], "venv": [5e-5, 6e-5, 5.5e-5, 8e-5],
            "h99": [0.03, 0.05, 0.04, 0.06], "L": [0.10, 0.14, 0.12, 0.16], "W": [0.07, 0.09, 0.08, 0.10]}


def test_repair_delta_is_leave_one_category_out_and_in_metres():
    """A3.1: delta = the median over the items of the OTHER categories of (T3_mm - sd_top_med_mm) for the cell's sensor, rung and mask source, in metres.  Planted leak: changing the held-out
    category's T3 or signed distances (or putting NaN there) changes neither its delta nor the delta of another group; the control: another category's delta does move."""
    rng = np.random.default_rng(11)
    cat = np.repeat(["A", "B", "C", "D"], 6)
    group = np.tile(np.repeat(["ip|B|gt", "v3b|B|gt"], 3), 4)
    t3 = 0.8 + 0.5 * rng.random(24)                                              # mm
    sd = rng.normal(0.0, 0.6, 24)                                                # mm
    d = M.loco_delta(t3, sd, cat, group, "B")
    for g in ("ip|B|gt", "v3b|B|gt"):
        rows = (group == g) & (cat != "B")
        assert rows.sum() == 9 and d[g] == pytest.approx(float(np.median((t3 - sd)[rows])) * 1e-3, rel=1e-12)
    hit = cat == "B"
    t3b, sdb = t3.copy(), sd.copy()
    t3b[hit], sdb[hit] = rng.random(hit.sum()) * 50.0, rng.normal(0.0, 30.0, hit.sum())
    assert M.loco_delta(t3b, sdb, cat, group, "B") == d
    t3n, sdn = t3.copy(), sd.copy()
    t3n[hit], sdn[hit] = np.nan, np.nan
    assert M.loco_delta(t3n, sdn, cat, group, "B") == d
    assert M.loco_delta(t3b, sdb, cat, group, "A") != M.loco_delta(t3, sd, cat, group, "A")     # the control: B's rows do enter the other categories' deltas
    t3g = t3.copy()
    t3g[group == "v3b|B|gt"] += 5.0
    assert M.loco_delta(t3g, sd, cat, group, "B")["ip|B|gt"] == d["ip|B|gt"] and M.loco_delta(t3g, sd, cat, group, "B")["v3b|B|gt"] != d["v3b|B|gt"]
    tab = M.delta_table(t3, sd, cat, group)
    assert tab[("B", "ip|B|gt")] == d["ip|B|gt"] and len(tab) == 8
    only = cat == "A"
    assert math.isnan(M.loco_delta(t3[only], sd[only], cat[only], group[only], "A")["ip|B|gt"])      # no other category left


def test_repaired_envelope_and_the_d_arms():
    env = M.Envelope(A=0.01, V_env=1.0e-4, h99=0.04, L=0.12, W=0.08, n_cells=2500, n_empty=0)
    r = M.repair_envelope(env, 0.001)
    assert r.V_env == pytest.approx(1.0e-4 + 0.001 * 0.01) and r.h99 == pytest.approx(0.041) and (r.A, r.L, r.W, r.n_cells) == (env.A, env.L, env.W, env.n_cells)
    assert M.repair_venv(env.V_env, env.A, 0.001) == pytest.approx(r.V_env) and M.repair_h99(0.04, 0.001) == pytest.approx(0.041)
    views = arms_views()
    a = M.cell_arms(env, views, carve=7.0e-5)
    b = M.cell_arms(env, views, carve=7.0e-5, delta=0.001)
    assert all(b[k] == a[k] for k in a)                                            # the plain arms are untouched, to the last bit
    rho1 = [v / e for v, e in zip(views["vol"], views["venv"])]
    assert b["P_env_d"] == pytest.approx(1.1e-4) and b["P_rho_d"] == pytest.approx(1.1e-4 * np.median(rho1))
    assert b["PB075_d"] == pytest.approx(math.exp(0.75 * math.log(b["P_rho_d"]) + 0.25 * math.log(7.0e-5)))
    ext = [v * ((0.041 / h) * (0.12 / L)) ** 1.5 for v, h, L in zip(views["vol"], views["h99"], views["L"])]
    assert b["P_ext_d"] == pytest.approx(np.median(ext)) and b["n_P_ext_d"] == 4
    nan = M.cell_arms(env, views, carve=7.0e-5, delta=float("nan"))
    assert all(math.isnan(nan[k]) for k in ("P_env_d", "P_rho_d", "PB075_d", "P_ext_d")) and nan["n_P_ext_d"] == 0 and nan["P_rho"] == a["P_rho"]
    assert math.isnan(M.cell_arms(env, views, delta=0.001)["PB075_d"])             # no carve volume: no blend
    # P_envk_d and PO_rho_d come from the same helpers as the plain arms, on the repaired envelope
    assert M.po_rho(M.repair_venv(1.0e-4, 0.01, 0.001), 0.75) == pytest.approx(0.75 * 1.1e-4)
    venv = np.array([1.0e-4, 2.0e-4, 3.0e-4, 1.5e-4])
    true = np.array([1.0e-4, 1.8e-4, 2.7e-4, 1.2e-4])
    venv_d = M.repair_venv(venv, np.array([0.01, 0.02, 0.03, 0.015]), 0.001)
    assert venv_d == pytest.approx([1.1e-4, 2.2e-4, 3.3e-4, 1.65e-4])
    k = M.loco_kappa(true, venv_d, np.array(["A", "A", "B", "C"]), np.array(["ip"] * 4), "A")            # kappa fitted on the repaired envelope of the other categories
    assert k["ip"] == pytest.approx(float(np.median([2.7e-4 / 3.3e-4, 1.2e-4 / 1.65e-4])))


# ------------------------------------------------------------------------------------------------------------------------------ G2b: the closed loop at food size and at the scan's density (notes A3.3 point 5 and A3.4 point 4)
# Six shapes: (1) a sphere of R = 40 mm resting on the plane, (2) a box 100 x 80 x 40 mm half a cell off the cell grid, (3) a dome (the upper half of a sphere of R = 40 mm, flat side down), (4) the box tilted by 20 degrees about
# a bottom edge, (5) a mushroom (a disc of diameter 80 mm and thickness 10 mm on a stem of diameter 30 mm and height 30 mm: an overhang), (6) a slab 100 x 80 x 6 mm tilted by 15 degrees about one of its bottom edges (thinner than
# the depth tolerance, its underside in the air).  A synthetic scan = 4600 points drawn uniformly over the part of the surface that a ring of 24 cameras at 45 degrees elevation and 0.5 m sees BY EXACT GEOMETRY, more than 2 mm
# above the plane; the dense pool of a shape is its closed surface (200 000 samples).
G2B_R, G2B_BOX, G2B_TILT = 0.04, (0.1, 0.08, 0.04), math.radians(20.0)
G2B_SLAB, G2B_SLAB_TILT = (0.1, 0.08, 0.006), math.radians(15.0)
G2B_OFF = (0.5 * C, 0.5 * C)                    # the box and the slab stand half a cell off the cell grid in both directions (the largest discretisation effect)
G2B_CTR = (0.0137, -0.0089)                     # sphere, dome and the mushroom's axis: an arbitrary phase against the cells
G2B_NSCAN, G2B_NREP, G2B_NPOOL, G2B_TOL = 4600, 20, 200_000, 1.5      # scan points, synthetic scans per shape, pool samples, tolerance of the median (percent)
G2B_SHAPES = ("sphere", "box", "dome", "tilted", "mushroom", "slab")
MUSH_RS, MUSH_HS, MUSH_RC, MUSH_T = 0.015, 0.030, 0.040, 0.010        # stem radius and height, cap radius and thickness (m): the cap lies on the stem, z from 0.03 to 0.04
MUSH_AXIS = G2B_CTR
MUSH_VOL = math.pi * (MUSH_RS ** 2 * MUSH_HS + MUSH_RC ** 2 * MUSH_T)
MUSH_PARTS = ("stem side", "stem bottom", "cap underside", "cap side", "cap top")
G2B_RHO_EXPECTED = {"sphere": 0.8, "box": 1.0, "dome": 1.0, "tilted": tilt_formula(G2B_BOX[0], G2B_BOX[2], G2B_TILT), "mushroom": MUSH_VOL / (math.pi * MUSH_RC ** 2 * (MUSH_HS + MUSH_T)),
                    "slab": tilt_formula(G2B_SLAB[0], G2B_SLAB[2], G2B_SLAB_TILT)}      # the continuum ratios V / (the integral of the upper surface over the footprint), for the report
_G2B_WHY = ("G2b of notes A3.3 point 5 / A3.4 point 4 FAILED: median error {} % of the true volume over 20 synthetic scans (tolerance 1.5 %; the tolerance is not loosened); "
            "r3/g2b_report_a34.txt (numpy 2.2.6) and r3/g2b_report_a34_np1.26.4.txt")
G2B_XFAIL = {("tilted", "c"): _G2B_WHY.format("+2.03"), ("tilted", "d"): _G2B_WHY.format("+3.32"), ("mushroom", "d"): _G2B_WHY.format("+1.55"),
             ("slab", "c"): _G2B_WHY.format("+8.26"), ("slab", "d"): _G2B_WHY.format("+16.47")}       # (shape, pair) -> reason with the measured value: a failed gate of the planner, never loosened (strict: a pass of a listed row fails the test)


# ---- the mushroom: an exact sampler, an exact occlusion test, and a brute-force check of both
def mushroom_areas():
    """Areas (m^2) of the five parts of the closed surface, in the order of MUSH_PARTS: the stem's side, the stem's bottom disc (z = 0), the cap's underside (the annulus from the stem to the rim, z = 0.03), the cap's
    side and the cap's top disc (z = 0.04).  The stem's top face and the part of the cap's underside over the stem are inside the body and not part of the surface."""
    return np.array([2.0 * math.pi * MUSH_RS * MUSH_HS, math.pi * MUSH_RS ** 2, math.pi * (MUSH_RC ** 2 - MUSH_RS ** 2), 2.0 * math.pi * MUSH_RC * MUSH_T, math.pi * MUSH_RC ** 2])


def sample_mushroom(n, rng, axis=MUSH_AXIS):
    """n samples, uniform over the closed surface of the mushroom standing on z = 0 with its axis at `axis`: (points, outward unit normals, part index in MUSH_PARTS)."""
    area = mushroom_areas()
    part = rng.choice(5, size=n, p=area / area.sum())
    a = 2.0 * np.pi * rng.random(n)
    u = rng.random(n)
    r = np.empty(n)
    z = np.empty(n)
    N = np.zeros((n, 3))
    for k, rad, z0, ht in ((0, MUSH_RS, 0.0, MUSH_HS), (3, MUSH_RC, MUSH_HS, MUSH_T)):                                  # the two lateral surfaces
        s = part == k
        r[s], z[s] = rad, z0 + ht * u[s]
        N[s, 0], N[s, 1] = np.cos(a[s]), np.sin(a[s])
    for k, rmin, rmax, zz, nz in ((1, 0.0, MUSH_RS, 0.0, -1.0), (2, MUSH_RS, MUSH_RC, MUSH_HS, -1.0), (4, 0.0, MUSH_RC, MUSH_HS + MUSH_T, 1.0)):      # the disc, the annulus, the disc (uniform in area)
        s = part == k
        r[s], z[s], N[s, 2] = np.sqrt(rmin ** 2 + u[s] * (rmax ** 2 - rmin ** 2)), zz, nz
    return np.stack([axis[0] + r * np.cos(a), axis[1] + r * np.sin(a), z], 1), N, part


def segment_hits_cylinder(P, Cc, axis_xy, r, z0, z1):
    """Exact: True where the open segment from P[i] to the point Cc crosses the interior of the finite solid cylinder {|xy - axis| < r, z0 < z < z1}: the parameter interval of the slab z0 < z < z1 overlaps
    that of the infinite cylinder and the segment's (0, 1).  Every segment must rise towards the camera (dz > 0)."""
    P = np.asarray(P, float).reshape(-1, 3)
    d = np.asarray(Cc, float) - P
    if (d[:, 2] <= 0.0).any():
        raise ValueError("every segment must rise towards the camera")
    tz0, tz1 = (z0 - P[:, 2]) / d[:, 2], (z1 - P[:, 2]) / d[:, 2]
    p = P[:, :2] - np.asarray(axis_xy, float)
    q = d[:, :2]
    a, b, c = (q * q).sum(1), 2.0 * (p * q).sum(1), (p * p).sum(1) - r * r
    disc = b * b - 4.0 * a * c
    with np.errstate(divide="ignore", invalid="ignore"):
        root = np.sqrt(np.maximum(disc, 0.0))
        t_lo = np.where(a > 0.0, (-b - root) / (2.0 * a), np.where(c < 0.0, -np.inf, np.inf))
        t_hi = np.where(a > 0.0, (-b + root) / (2.0 * a), np.where(c < 0.0, np.inf, -np.inf))
    t_lo = np.where((a > 0.0) & (disc <= 0.0), np.inf, t_lo)                       # the line misses (or only touches) the cylinder
    lo = np.maximum.reduce([tz0, t_lo, np.zeros(len(P))])
    hi = np.minimum.reduce([tz1, t_hi, np.ones(len(P))])
    return lo < hi


def mushroom_visible(P, N, centres, axis_xy):
    """EXACT visibility of samples of the mushroom's closed surface from a set of cameras: a sample is seen by a camera iff the camera is on the outer side of its surface, (C - x) . n > 0, and the open segment from
    the sample to the camera crosses neither the cap (for a sample of the stem) nor the stem (for a sample of the cap); True if any camera sees it.  Each body is convex, so it cannot hide a sample of its own from a
    camera on the outer side; the plane cannot hide anything from a camera above it.  (The cap does hide the stem: from a camera at 45 degrees only the stem below about 2.6 mm is seen.)"""
    P = np.asarray(P, float).reshape(-1, 3)
    N = np.asarray(N, float).reshape(-1, 3)
    stem = P[:, 2] < MUSH_HS
    seen = np.zeros(len(P), bool)
    for Cc in centres:
        idx = np.flatnonzero(((Cc - P) * N).sum(1) > 0.0)
        if idx.size == 0:
            continue
        hit_cap = segment_hits_cylinder(P[idx], Cc, axis_xy, MUSH_RC, MUSH_HS, MUSH_HS + MUSH_T)
        hit_stem = segment_hits_cylinder(P[idx], Cc, axis_xy, MUSH_RS, 0.0, MUSH_HS)
        seen[idx[~np.where(stem[idx], hit_cap, hit_stem)]] = True
    return seen


def mushroom_mesh(k=360):
    """Closed triangle mesh of the mushroom (a body of revolution with k facets, axis at MUSH_AXIS): the independent geometry of the brute-force check."""
    a = 2.0 * np.pi * np.arange(k) / k

    def ring(rad, z):
        return np.stack([MUSH_AXIS[0] + rad * np.cos(a), MUSH_AXIS[1] + rad * np.sin(a), np.full(k, z)], 1)

    V = np.concatenate([ring(MUSH_RS, 0.0), ring(MUSH_RS, MUSH_HS), ring(MUSH_RC, MUSH_HS), ring(MUSH_RC, MUSH_HS + MUSH_T), [[MUSH_AXIS[0], MUSH_AXIS[1], 0.0]], [[MUSH_AXIS[0], MUSH_AXIS[1], MUSH_HS + MUSH_T]]])
    cb, ct = 4 * k, 4 * k + 1
    F = []
    for i in range(k):
        j = (i + 1) % k
        r0, r1, r2, r3 = i, k + i, 2 * k + i, 3 * k + i
        s0, s1, s2, s3 = j, k + j, 2 * k + j, 3 * k + j
        F += [(cb, r0, s0), (r0, s0, s1), (r0, s1, r1), (r1, s1, s2), (r1, s2, r2), (r2, s2, s3), (r2, s3, r3), (ct, r3, s3)]
    return V, np.array(F, np.int64)


def segment_hits_mesh(O, Cc, V, F):
    """Brute force (Moller-Trumbore, two-sided): True where the segment from O[i] to the point Cc crosses a triangle of the mesh (V, F) at a parameter strictly between 0 and 1."""
    O = np.asarray(O, float).reshape(-1, 3)
    v0 = V[F[:, 0]]
    e1, e2 = V[F[:, 1]] - v0, V[F[:, 2]] - v0                                   # (T, 3)
    d = np.asarray(Cc, float) - O                                                # (S, 3)
    pvec = np.cross(d[:, None, :], e2[None, :, :])                               # (S, T, 3)
    det = np.einsum("tj,stj->st", e1, pvec)
    ok = np.abs(det) > 1e-18
    inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
    tvec = O[:, None, :] - v0[None, :, :]
    u = np.einsum("stj,stj->st", tvec, pvec) * inv
    qvec = np.cross(tvec, e1[None, :, :])
    v = np.einsum("sj,stj->st", d, qvec) * inv
    t = np.einsum("tj,stj->st", e2, qvec) * inv
    return (ok & (u >= 0.0) & (v >= 0.0) & (u + v <= 1.0) & (t > 0.0) & (t < 1.0)).any(1)


def test_mushroom_sampler_parts_normals_volume_and_the_exactly_visible_parts():
    """The sampler on its own: the share of every part equals its share of the area, the points lie on the right surfaces with the right outward normals, and the divergence theorem (V = (1/3) the surface integral
    of x . n) returns the volume of the body.  The exactly visible parts under the ring of 24 cameras at 45 degrees: the cap's top and side completely, the stem's bottom and the cap's underside not at all (they face
    down, the cameras are above), and only a thin low band of the stem (the cap hides the rest)."""
    P, N, part = sample_mushroom(200_000, np.random.default_rng(1))
    ax = np.array(MUSH_AXIS)
    area = mushroom_areas()
    assert np.allclose(np.bincount(part, minlength=5) / len(P), area / area.sum(), atol=0.004)
    assert np.allclose(np.linalg.norm(N, axis=1), 1.0)
    rr = np.hypot(P[:, 0] - ax[0], P[:, 1] - ax[1])
    z = P[:, 2]
    assert np.allclose(rr[part == 0], MUSH_RS) and np.allclose(rr[part == 3], MUSH_RC)
    assert (z[part == 0] >= 0.0).all() and (z[part == 0] <= MUSH_HS).all() and (z[part == 3] >= MUSH_HS).all() and (z[part == 3] <= MUSH_HS + MUSH_T).all()
    assert (z[part == 1] == 0.0).all() and (z[part == 2] == MUSH_HS).all() and (z[part == 4] == MUSH_HS + MUSH_T).all()
    assert (rr[part == 1] <= MUSH_RS + 1e-12).all() and (rr[part == 4] <= MUSH_RC + 1e-12).all() and ((rr[part == 2] >= MUSH_RS - 1e-12) & (rr[part == 2] <= MUSH_RC + 1e-12)).all()
    side = (part == 0) | (part == 3)
    radial = np.stack([P[:, 0] - ax[0], P[:, 1] - ax[1], np.zeros(len(P))], 1) / rr[:, None]
    assert np.allclose(N[side], radial[side]) and (N[part == 4] == [0.0, 0.0, 1.0]).all() and (N[(part == 1) | (part == 2)] == [0.0, 0.0, -1.0]).all()
    vol_est = area.sum() * float(((P - np.array([ax[0], ax[1], 0.0])) * N).sum(1).mean()) / 3.0
    assert vol_est == pytest.approx(MUSH_VOL, rel=0.02), (vol_est, MUSH_VOL)
    centres = depth_cams(np.array([ax[0], ax[1], 0.5 * (MUSH_HS + MUSH_T)]))[3]
    seen = mushroom_visible(P, N, centres, MUSH_AXIS)
    assert seen[part == 4].all() and seen[part == 3].all()
    assert not seen[part == 1].any() and not seen[part == 2].any()
    assert 0.02 < seen[part == 0].mean() < 0.15, seen[part == 0].mean()                # the stem below the cap's shadow: about 2.6 mm of 30
    assert seen[(part == 0) & (z > 0.006)].sum() == 0                                  # nothing of the stem above 6 mm is seen from any camera of the ring


def test_mushroom_stem_visibility_is_the_hand_derived_threshold():
    """A stem sample at azimuth 0 seen from the camera at azimuth 0 (0.5 m from the target on the axis at 20 mm height, 45 degrees elevation): its line of sight meets the plane of the cap's underside (z = HS) at the
    radius RS + (HS - z) dx / (Cz - z), dx = the horizontal distance from the sample to the camera, and clears the cap iff that is at least RC, i.e. iff z <= zs = ((RC - RS) Cz - HS dx) / ((RC - RS) - dx), 2.61 mm."""
    ax = np.array(MUSH_AXIS)
    Cc = depth_cams(np.array([ax[0], ax[1], 0.02]))[3][0]                       # the ring starts at azimuth 0
    dx = Cc[0] - ax[0] - MUSH_RS
    zs = ((MUSH_RC - MUSH_RS) * Cc[2] - MUSH_HS * dx) / ((MUSH_RC - MUSH_RS) - dx)
    assert 0.0025 < zs < 0.0027, zs
    z = np.array([0.0005, zs - 1e-4, zs + 1e-4, 0.0035, 0.010, 0.029])
    P = np.stack([np.full(len(z), ax[0] + MUSH_RS), np.full(len(z), ax[1]), z], 1)
    seen = mushroom_visible(P, np.tile([1.0, 0.0, 0.0], (len(z), 1)), [Cc], MUSH_AXIS)
    assert seen.tolist() == [True, True, False, False, False, False]


def test_exact_visibility_agrees_with_brute_force_ray_casting():
    """The exact samplers against an independent method: a triangle mesh of the shape and Moller-Trumbore on the segment from just outside the sample (1 micrometre along its normal) to the camera.  The mushroom's
    mesh has 360 facets (sagitta 1.5 micrometre at the rim), so only samples within a fraction of a degree of the limb can differ; the samples are chosen where the answer is not trivial: the stem below 6 mm, the cap's
    side, its underside and its top.  The convex tilted slab (the thin shape of G2b) is checked with its twelve triangles and the plain facing test."""
    V, F = mushroom_mesh()
    P, N, part = sample_mushroom(200_000, np.random.default_rng(3))
    sel = np.concatenate([np.flatnonzero((part == 0) & (P[:, 2] < 0.006))[:120], np.flatnonzero(part == 3)[:60], np.flatnonzero(part == 2)[:60], np.flatnonzero(part == 4)[:60]])
    centres = depth_cams(np.array([MUSH_AXIS[0], MUSH_AXIS[1], 0.02]))[3]
    for kc in (0, 8, 16):
        a = mushroom_visible(P[sel], N[sel], [centres[kc]], MUSH_AXIS)
        b = ~segment_hits_mesh(P[sel] + 1e-6 * N[sel], centres[kc], V, F)
        assert int((a != b).sum()) <= 0.02 * len(sel), (kc, int((a != b).sum()))
        assert 40 < int(a.sum()) < len(sel) - 40, int(a.sum())
    L, W, H = G2B_SLAB
    Rt, shift = rot_y(G2B_SLAB_TILT), np.array([G2B_OFF[0], G2B_OFF[1], 0.0])
    Vb, Fb = box_mesh(L, W, H)
    Vb = Vb @ Rt.T + shift
    Ps, Ns = sample_box(L, W, H, 3000, np.random.default_rng(4))
    Ps, Ns = Ps @ Rt.T + shift, Ns @ Rt.T
    cs = depth_cams(Rt @ np.array([L / 2.0, W / 2.0, H / 2.0]) + shift)[3]
    for kc in (0, 6, 12, 18):
        a = ((cs[kc] - Ps) * Ns).sum(1) > 0.0
        b = ~segment_hits_mesh(Ps + 1e-6 * Ns, cs[kc], Vb, Fb)
        assert int((a != b).sum()) <= 0.002 * len(Ps) and 0.2 < a.mean() < 0.8, (kc, int((a != b).sum()), a.mean())


def g2b_shape(name):
    """(sample(n, rng) -> (points, outward normals), true volume, camera target, visible(points, normals, camera centres) -> bool: exact visibility by geometry) of one shape of G2b; every shape stands on the plane
    z = 0.  The convex shapes (sphere, box, dome, tilted box, tilted slab) are seen by a camera that is on the outer side of the surface (`facing_any`); the mushroom needs the exact occlusion test."""
    R = G2B_R
    if name == "sphere":
        ctr = np.array([G2B_CTR[0], G2B_CTR[1], R])
        return (lambda n, rng: sample_sphere(R, ctr, n, rng)), 4.0 / 3.0 * math.pi * R ** 3, ctr, facing_any
    if name == "dome":
        ctr = np.array([G2B_CTR[0], G2B_CTR[1], 0.0])
        return (lambda n, rng: sample_dome(R, ctr, n, rng)), 2.0 / 3.0 * math.pi * R ** 3, ctr + np.array([0.0, 0.0, 3.0 * R / 8.0]), facing_any
    if name == "mushroom":
        return ((lambda n, rng: sample_mushroom(n, rng)[:2]), MUSH_VOL, np.array([MUSH_AXIS[0], MUSH_AXIS[1], 0.5 * (MUSH_HS + MUSH_T)]),
                lambda P, N, centres: mushroom_visible(P, N, centres, MUSH_AXIS))
    if name not in ("box", "tilted", "slab"):
        raise ValueError(name)
    L, W, H = G2B_SLAB if name == "slab" else G2B_BOX
    Rt = np.eye(3) if name == "box" else rot_y(G2B_SLAB_TILT if name == "slab" else G2B_TILT)
    shift = np.array([G2B_OFF[0], G2B_OFF[1], 0.0])

    def sample(n, rng):
        P, N = sample_box(L, W, H, n, rng)
        return P @ Rt.T + shift, N @ Rt.T

    return sample, L * W * H, Rt @ np.array([L / 2.0, W / 2.0, H / 2.0]) + shift, facing_any


@lru_cache(maxsize=1)
def g2b_table():
    """{(shape, pair): row}.  Per shape: the dense pool (200 000 samples of the closed surface), its visibility under the ring of 24 depth cameras (256 x 192 pixels of 2.7 mm at 0.5 m, tolerance 8 mm), the density matched
    fullness of every pair for n_P = 4600 (16 draws); 20 synthetic scans of 4600 points drawn uniformly over the part of the surface that the ring sees by exact geometry, more than 2 mm above the plane; estimate =
    V_env(scan) x rho, compared with the true volume.  Also the dense rho and the error it would give, and as DIAGNOSTICS the same with the exact visible set on the mesh side, and the leak and the loss of the buffer rule."""
    rows = {}
    for name in G2B_SHAPES:
        sample, vol, target, visible = g2b_shape(name)
        poses, K, size, centres = depth_cams(target)
        pool, pool_N = sample(G2B_NPOOL, np.random.default_rng(0))
        vis = M.visible_mask(pool, poses, K, size)                     # the buffer rule (A3.4 point 2)
        exact = visible(pool, pool_N, centres)                         # DIAGNOSTIC: the exactly visible set of the pool
        full = {p: M.fullness(pool, vol, UP, p, vis, n_P=G2B_NSCAN) for p in M.PAIRS}
        dense = {p: M.fullness(pool, vol, UP, p, vis, dense=True) for p in M.PAIRS}
        diag = {p: M.fullness(pool, vol, UP, p, exact, n_P=G2B_NSCAN) for p in M.PAIRS}
        err = {p: [] for p in M.PAIRS}
        err_dense = {p: [] for p in M.PAIRS}
        err_diag = {p: [] for p in M.PAIRS}
        for k in range(G2B_NREP):
            P, N = sample(30_000, np.random.default_rng(1000 + k))
            keep = visible(P, N, centres) & (P[:, 2] > M.H_MIN)
            assert int(keep.sum()) >= G2B_NSCAN
            scan = P[keep][:G2B_NSCAN]
            for p in M.PAIRS:
                v = M.scan_envelope(scan, UP, 0.0, p).V_env
                err[p].append(100.0 * (v * full[p].rho / vol - 1.0))
                err_dense[p].append(100.0 * (v * dense[p].rho / vol - 1.0))
                err_diag[p].append(100.0 * (v * diag[p].rho / vol - 1.0))
        shape_info = {"share_buf": float(vis.mean()), "share_exact": float(exact.mean()), "leak": float((vis & ~exact).sum() / max(int(vis.sum()), 1)),
                      "loss": float((exact & ~vis).sum() / max(int(exact.sum()), 1))}
        for p in M.PAIRS:
            e, ed = np.array(err[p]), np.array(err_diag[p])
            rows[(name, p)] = dict(shape_info, median=float(np.median(e)), median_abs=float(np.median(np.abs(e))), q25=float(np.percentile(e, 25)), q75=float(np.percentile(e, 75)),
                                   dense_median=float(np.median(err_dense[p])), rho=full[p].rho, rho_dense=dense[p].rho, m=full[p].m, n_pool=full[p].n_pool, n_vis=full[p].n_vis,
                                   diag_median=float(np.median(ed)), diag_q25=float(np.percentile(ed, 25)), diag_q75=float(np.percentile(ed, 75)), diag_rho=diag[p].rho, diag_m=diag[p].m,
                                   diag_n_vis=diag[p].n_vis)
    write_g2b_report(rows)
    return rows


def g2b_verdicts(rows):
    """{pair: (admissible, [(shape, median error %) of the shapes it fails])}: a pair is admissible if the median of the signed errors is within the tolerance on every shape (A3.4 point 5)."""
    out = {}
    for p in M.PAIRS:
        fails = [(s, rows[(s, p)]["median"]) for s in G2B_SHAPES if not abs(rows[(s, p)]["median"]) <= G2B_TOL]
        out[p] = (not fails, fails)
    return out


def write_g2b_report(rows):
    lines = [f"G2b closed loop (notes A3.3 point 5 and A3.4 point 4): {len(G2B_SHAPES)} shapes x {len(M.PAIRS)} pairs, {G2B_NREP} synthetic scans of {G2B_NSCAN} points over the surface that a ring of 24 cameras at 45 deg and "
             f"{DEPTH_DIST} m sees by exact geometry (more than 2 mm above the plane); depth image {DEPTH_SIZE[0]} x {DEPTH_SIZE[1]} at {1000 * DEPTH_DIST / DEPTH_F:.2f} mm per pixel; visibility tolerance {1000 * M.TAU:.0f} mm; "
             f"pool {G2B_NPOOL} samples of the closed surface; {M.N_DRAWS} draws.",
             f"python {sys.version.split()[0]}, numpy {np.__version__}; tolerance: the median of the {G2B_NREP} signed errors within {G2B_TOL} % of the true volume.  Pairs: " + ", ".join(f"({p}) {M.PAIR_NAME[p]}" for p in M.PAIRS) + ".",
             "estimate = V_env(scan) x rho(mesh side); error = 100 (estimate / true - 1); 'dense' = the same with the dense rho (every sample of the pool or of VIS enters, no matching); 'rho cont.' = the continuum ratio of the shape "
             "(volume over the integral of its upper surface over its footprint); m = points of one mesh-side draw; |VIS| = samples marked visible by the buffer rule; share = |VIS| / |pool| by the buffer rule against the share seen by exact geometry.",
             f"{'shape':9s} {'pair':4s} {'median err %':>12s} {'median |err| %':>14s} {'q25 %':>7s} {'q75 %':>7s} {'dense median %':>14s} {'rho':>7s} {'rho dense':>9s} {'rho cont.':>9s} {'m':>7s} {'|VIS|':>7s} {'|pool|':>7s} "
             f"{'share buf':>9s} {'share exact':>11s}  gate"]
    for name in G2B_SHAPES:
        for p in M.PAIRS:
            r = rows[(name, p)]
            lines.append(f"{name:9s} {p:4s} {r['median']:+12.2f} {r['median_abs']:14.2f} {r['q25']:+7.2f} {r['q75']:+7.2f} {r['dense_median']:+14.2f} {r['rho']:7.4f} {r['rho_dense']:9.4f} {G2B_RHO_EXPECTED[name]:9.4f} "
                         f"{r['m']:7d} {r['n_vis']:7d} {r['n_pool']:7d} {r['share_buf']:9.4f} {r['share_exact']:11.4f}  {'pass' if abs(r['median']) <= G2B_TOL else 'FAIL'}")
    lines += ["", "DIAGNOSTIC (not the gate; the definitions of the notes are unchanged): the same with the EXACT visible set of the pool on the mesh side in the place of the buffer rule (|VIS exact| = samples seen by exact geometry).",
              f"{'shape':9s} {'pair':4s} {'median err %':>12s} {'q25 %':>7s} {'q75 %':>7s} {'rho':>7s} {'m':>7s} {'|VIS exact|':>11s}"]
    for name in G2B_SHAPES:
        for p in M.PAIRS:
            r = rows[(name, p)]
            lines.append(f"{name:9s} {p:4s} {r['diag_median']:+12.2f} {r['diag_q25']:+7.2f} {r['diag_q75']:+7.2f} {r['diag_rho']:7.4f} {r['diag_m']:7d} {r['diag_n_vis']:11d}")
    lines += ["", "DIAGNOSTIC: the buffer rule against exact geometry on the pool; leak = share of the mesh-side VIS samples that are not exactly visible, loss = share of the exactly visible samples that are not in VIS.",
              f"{'shape':9s} {'leak %':>8s} {'loss %':>8s} {'share buf':>9s} {'share exact':>11s}"]
    for name in G2B_SHAPES:
        r = rows[(name, "a")]
        lines.append(f"{name:9s} {100 * r['leak']:8.2f} {100 * r['loss']:8.2f} {r['share_buf']:9.4f} {r['share_exact']:11.4f}")
    lines.append("")
    for p, (ok, fails) in g2b_verdicts(rows).items():
        lines.append(f"pair {p} ({M.PAIR_NAME[p]}): " + ("admissible" if ok else "not admissible (fails: " + ", ".join(f"{s} {e:+.2f} %" for s, e in fails) + ")"))
    text = "\n".join(lines)
    print("\n" + text)
    if os.path.isdir(REPORT_DIR):
        with open(os.path.join(REPORT_DIR, f"g2b_report_a34_np{np.__version__}.txt"), "w") as fh:
            fh.write(text + "\n")


@pytest.mark.parametrize("shape", G2B_SHAPES)
@pytest.mark.parametrize("pair", list(M.PAIRS))
def test_g2b_closed_loop_median_within_1p5_percent(shape, pair, request):
    reason = G2B_XFAIL.get((shape, pair))
    if reason:
        request.applymarker(pytest.mark.xfail(reason=reason, strict=True))
    r = g2b_table()[(shape, pair)]
    assert abs(r["median"]) <= G2B_TOL, (shape, pair, r["median"], r["median_abs"])


def test_admissible_pairs_constant_is_the_g2b_result():
    """`ADMISSIBLE_PAIRS` of the module is the list of the pairs that pass G2b of A3.4 (six shapes, ring at 0.5 m) AND G2b of A3.5 (seven shapes at the capture's real geometry, facing test on the mesh side), as this
    run measures them (A3.5 point 5); a pair that is not tested at the real geometry (c, d: they fail A3.4) is not admissible."""
    rows, real = g2b_table(), g2b_real_table()
    v34, v35 = g2b_verdicts(rows), g2b_real_verdicts(real)
    adm = tuple(p for p in M.PAIRS if v34[p][0] and p in v35 and v35[p][0])
    assert M.ADMISSIBLE_PAIRS == adm, (M.ADMISSIBLE_PAIRS, adm)
    assert {(s, p) for s in G2B_SHAPES for p in M.PAIRS if not abs(rows[(s, p)]["median"]) <= G2B_TOL} == set(G2B_XFAIL)      # the expected failures are exactly the failed rows
    assert {(s, p) for s in G2B_REAL_SHAPES for p in G2B_REAL_PAIRS if not abs(real[(s, p)]["median"]) <= G2B_TOL} == set(G2B_REAL_XFAIL)


# ------------------------------------------------------------------------------------------------------------------------------ A3.5: double walls, the facing test, the hull's centre, G2b at the real geometry
REAL_DIST, REAL_F = 0.235, 191.9          # the capture's real geometry (A3.5 point 5): camera distance from the item (m) and focal length of the 256 x 192 depth image (pixels): 1.22 mm per pixel
GAP = 0.0014                              # the distance of SAM 3D's second wall (A3.5)
G2B_REAL_SHAPES = G2B_SHAPES + ("dsphere",)      # the six shapes of A3.4 and the double-walled sphere
G2B_REAL_PAIRS = ("a", "b")                      # the pairs that passed A3.4 (c and d failed it and are not admissible whatever happens here)
G2B_REAL_XFAIL = {}                              # (shape, pair) -> reason with the measured value (strict), as G2B_XFAIL: a failed gate of the planner, never loosened


def real_cams(target, k=24, elev_deg=45.0):
    """The ring of the capture's real geometry (A3.5 point 5): k cameras at `elev_deg` elevation and 0.235 m from `target`, depth image 256 x 192, fx = fy = 191.9, principal point at the image centre."""
    return depth_cams(target, k, elev_deg, REAL_DIST, REAL_F)


def double_wall_sphere(R=G2B_R, gap=GAP, n_theta=60, n_phi=120):
    """ONE closed mesh with two walls, the shape of SAM 3D's meshes: the sphere of radius R wound outward and a second sphere of radius R - gap, concentric, wound inward.  Its signed volume is the shell's."""
    Vo, Fo = uv_sphere(R, n_theta, n_phi)
    Vi, Fi = uv_sphere(R - gap, n_theta, n_phi)
    return np.concatenate([Vo, Vi]), np.concatenate([Fo, Fi[:, [0, 2, 1]] + len(Vo)])


def sample_double_sphere(R, ctr, gap, n, rng):
    """Samples and normals of the double-walled sphere, uniform on its whole surface (the numbers per wall in proportion to the areas): the outer wall with outward normals, the inner wall (radius R - gap) with inward normals."""
    r = R - gap
    n_out = int(round(n * R * R / (R * R + r * r)))
    Po, No = sample_sphere(R, ctr, n_out, rng)
    Pi, Ni = sample_sphere(r, ctr, n - n_out, rng)
    return np.concatenate([Po, Pi]), np.concatenate([No, -Ni])


def double_sphere_visible(P, N, centres, ctr, R, gap):
    """Exact visibility on the double wall: the inner wall lies inside the opaque solid and is never seen; the outer wall is seen by a camera on its outer side."""
    return (np.linalg.norm(P - ctr, axis=1) > R - 0.5 * gap) & facing_any(P, N, centres)


def test_double_wall_sphere_the_facing_test_removes_the_inner_wall_and_the_buffer_rule_alone_keeps_it():
    """A3.5 point 2.  The double-walled sphere (outer radius 40 mm, a second sphere 1.4 mm inside, wound inward, in the same mesh) under the ring of the real geometry (24 cameras at 45 degrees, 0.235 m, 1.22 mm
    pixels), 200 000 samples of the mesh (the real pool size) with their face normals.  With the normals the visible set holds NO inner-wall sample on a pool that is dense against the buffer's block (800 000 samples: the
    near inner wall faces away from the camera, the far inner wall is more than sqrt(R^2 - r^2) = 10.5 mm behind the outer wall and fails the 8 mm buffer) and a few hundred far-wall samples at the real pool size
    (below 1 % of the inner wall: they show through holes of the buffer, whose pixels hold no near-wall sample, R21); without the normals the buffer rule alone keeps the near inner wall (1.4 mm behind the outer wall, inside the tolerance).  The outer
    wall's visible share agrees with the closed form of the sphere (1 + cos(e + asin(R / D))) / 2 within 1.5 points.  The counts are printed."""
    R, ctr = G2B_R, np.array([0.0137, -0.0089, G2B_R])
    V, F = double_wall_sphere()
    V = V + ctr
    assert M.closure(F) == (True, True)
    assert 0.05 < M.mesh_volume(V, F) / (4.0 / 3.0 * math.pi * R ** 3) < 0.12                  # SAM 3D's signed volume is 5 to 10 % of the filled volume (here the shell's 10.1 %)
    P, N = M.sample_surface(V, F, n=200_000, seed=3)                                            # the real pool size (N_SAMPLES)
    inner = np.linalg.norm(P - ctr, axis=1) < R - 0.5 * GAP
    radial = ((P - ctr) * N).sum(1)
    assert radial[~inner].min() > 0.0 > radial[inner].max()                                     # outer normals outward, inner normals inward
    poses, K, size, _ = real_cams(ctr)
    with_n = M.visible_mask(P, poses, K, size, normals=N)
    without = M.visible_mask(P, poses, K, size)
    n_in, n_out = int(inner.sum()), int((~inner).sum())
    k_with, k_without = int((with_n & inner).sum()), int((without & inner).sum())
    share = int((with_n & ~inner).sum()) / n_out
    closed = (1.0 + math.cos(math.radians(45.0) + math.asin(R / REAL_DIST))) / 2.0
    Pd, Nd = M.sample_surface(V, F, n=800_000, seed=4)                                          # a pool that is dense against the buffer's 3 x 3 block: no buffer hole is left for the far inner wall to show through
    inner_d = np.linalg.norm(Pd - ctr, axis=1) < R - 0.5 * GAP
    k_dense = int((M.visible_mask(Pd, poses, K, size, normals=Nd) & inner_d).sum())
    print(f"\ndouble-walled sphere, real geometry: {n_in} inner-wall samples of {len(P)}; visible inner-wall samples: {k_with} with normals, {k_without} without; "
          f"outer wall visible share with normals {share:.4f} (closed form {closed:.4f}), without {int((without & ~inner).sum()) / n_out:.4f}; "
          f"dense pool of {len(Pd)} samples ({int(inner_d.sum())} inner-wall): {k_dense} visible inner-wall samples with normals")
    assert k_dense == 0                                                                         # near inner wall: faces away; far inner wall: more than 10 mm behind the outer wall
    assert k_with < 0.01 * n_in                                                                 # at the real pool size a few far-wall samples show through holes of the buffer (R21)
    assert k_without > 0.5 * n_in
    assert abs(share - closed) < 0.015


@pytest.mark.parametrize("pose", ["c2w", "w2c"])
def test_visible_mask_the_facing_test_is_applied_in_the_samples_own_frame(pose):
    """The rule is per frame: visible in a frame = buffer rule in that frame AND the normal faces THAT frame's camera; visible in the capture = in at least one frame.  Checked against the single-frame masks
    (random normals, so that a sample that passes the buffer in one frame and faces another camera only is common), for both pose readings; normals of the wrong length raise."""
    rng = np.random.default_rng(8)
    K, size = intrinsics(60.0, 32, 24), (32, 24)
    poses = ring_poses(4, 50.0, 0.3)
    X = rng.normal(size=(6000, 3)) * np.array([0.05, 0.04, 0.03])
    N = rng.normal(size=(6000, 3))
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    Ts = poses if pose == "c2w" else [np.linalg.inv(T) for T in poses]
    got = M.visible_mask(X, Ts, K, size, pose=pose, normals=N)
    ref = np.zeros(len(X), bool)
    for T, T0 in zip(Ts, poses):
        ref |= M.visible_mask(X, [T], K, size, pose=pose) & (((T0[:3, 3] - X) * N).sum(1) > 0.0)
    assert np.array_equal(got, ref)
    plain = M.visible_mask(X, Ts, K, size, pose=pose)
    some = np.any([((T0[:3, 3] - X) * N).sum(1) > 0.0 for T0 in poses], axis=0)
    assert 0 < got.sum() < plain.sum() and (plain & some & ~got).any()               # the per-frame rule is stricter than 'buffer in some frame' and 'faces some camera'
    assert np.array_equal(M.visible_mask(X, Ts, K, size, pose=pose, normals=None), plain)
    with pytest.raises(ValueError):
        M.visible_mask(X, Ts, K, size, pose=pose, normals=N[:-1])


def test_level_double_walled_tilted_box_gives_the_rotation_of_the_single_wall():
    """A3.5 point 4.  A box 100 x 80 x 60 mm tilted by 20 degrees about a bottom edge as a single wall and as a double wall (a second box 1.4 mm inside on every side, wound inward, in the same mesh; and a lopsided
    one whose inner box is displaced by 1 mm).  The resting-facet test reads the centre of volume of the CONVEX HULL, the same for all three meshes, so the rotation is the same.  The signed-tetrahedra centre of
    the lopsided double wall is the wall's: it moves by V_in x 1 mm / V_shell (about 8 mm) away from the solid's, which is the number that the rule of the earlier stages would have used."""
    L, W, H = 0.1, 0.08, 0.06
    V, F = box_mesh(L, W, H)
    Rt = rot_y(math.radians(20.0))

    def walled(shift):
        Vi, Fi = box_mesh(L - 2 * GAP, W - 2 * GAP, H - 2 * GAP, GAP, GAP)
        Vi = Vi + np.array([0.0, 0.0, GAP]) + shift
        return np.concatenate([V, Vi]), np.concatenate([F, Fi[:, [0, 2, 1]] + len(V)])

    R1, a1, i1 = M.level(V @ Rt.T, F, DOWN)
    assert i1["levelled"] and a1 == pytest.approx(20.0, abs=1e-6) and i1["centre"] == "hull"
    for shift in (np.zeros(3), np.array([-0.001, 0.0, 0.0])):
        Vd, Fd = walled(shift)
        assert M.closure(Fd) == (True, True)
        assert 0.0 < M.mesh_volume(Vd, Fd) < 0.2 * L * W * H
        R2, a2, i2 = M.level(Vd @ Rt.T, Fd, DOWN)
        assert i2["levelled"] and i2["centre"] == "hull"
        assert np.allclose(R2, R1, atol=1e-12, rtol=0.0) and a2 == pytest.approx(a1, abs=1e-9)
    v_in, v_out = (L - 2 * GAP) * (W - 2 * GAP) * (H - 2 * GAP), L * W * H                      # Vd, Fd: the lopsided wall of the last pass
    shift_of_the_wall = np.linalg.norm(M.mesh_volume_centroid(Vd, Fd)[1] - M.mesh_volume_centroid(V, F)[1])
    assert shift_of_the_wall == pytest.approx(v_in * 0.001 / (v_out - v_in), rel=1e-6) and shift_of_the_wall > 0.005


def test_view_stats_facing_test_is_the_default_and_a_double_wall_fills_like_the_single_wall():
    """A3.5 points 2 and 3 through `view_stats` (the data driver calls it without a new argument).  A sphere of R = 40 mm as a single wall and as a double wall, the FILLED volume as V(M) (point 1), the ring of
    the real geometry, 100 000 samples, a scan of 3000 points: with the default facing test the double wall's rho agrees with the single wall's within 2 % for the pairs a and b, and the visible set of the double wall
    is its outer wall's (about half of the pool's visible set, counted against the single wall's); with `facing=False` (the buffer rule alone) the inner wall's near side is in VIS too."""
    R, d_item, item_xy = G2B_R, 0.001, np.array([0.03, -0.02])                  # n = z: the plan axes are (u2, v2) = (y, -x), so the item sits at x = 0.02, y = 0.03
    Vs, Fs = uv_sphere(R, 40, 80)
    Vd, Fd = double_wall_sphere(R, GAP, 40, 80)
    vol = M.mesh_volume(Vs, Fs)
    poses, K, size, _ = real_cams(np.array([0.02, 0.03, R - d_item]))
    kw = dict(cams=(poses, K, size), n_P=3000, n_samples=100_000, pairs=("a", "b"))
    s = M.view_stats(Vs, Fs, vol, UP, d_item, item_xy, **kw)
    d = M.view_stats(Vd, Fd, vol, UP, d_item, item_xy, **kw)
    d_buf = M.view_stats(Vd, Fd, vol, UP, d_item, item_xy, facing=False, **kw)
    print(f"\nview_stats, sphere R = 40 mm: |VIS| single {s['lev']['b'].n_vis}, double with facing {d['lev']['b'].n_vis}, double without {d_buf['lev']['b'].n_vis} of {d['lev']['b'].n_pool}; "
          f"rho a/b single {s['lev']['a'].rho:.4f}/{s['lev']['b'].rho:.4f}, double {d['lev']['a'].rho:.4f}/{d['lev']['b'].rho:.4f}, double without facing {d_buf['lev']['a'].rho:.4f}/{d_buf['lev']['b'].rho:.4f}")
    for p in ("a", "b"):
        assert d["lev"][p].rho == pytest.approx(s["lev"][p].rho, rel=0.02)
        assert 0.7 < s["lev"][p].rho < 0.9
    assert 0.45 * s["lev"]["b"].n_vis < d["lev"]["b"].n_vis < 0.62 * s["lev"]["b"].n_vis
    assert d_buf["lev"]["b"].n_vis > 1.5 * d["lev"]["b"].n_vis


def g2b_real_shape(name):
    """(scan sampler, scan visibility, pool sampler, pool visibility, true volume, camera target) of a shape of the real-geometry G2b.  The scan sees the outer wall only: the synthetic scan of the double-walled
    sphere is that of the plain sphere; its pool is the double wall (the filled volume of the sphere is V(M), A3.5 point 1)."""
    if name != "dsphere":
        sample, vol, target, visible = g2b_shape(name)
        return sample, visible, sample, visible, vol, target
    sample, vol, ctr, visible = g2b_shape("sphere")
    return (sample, visible, (lambda n, rng: sample_double_sphere(G2B_R, ctr, GAP, n, rng)), (lambda P, N, centres: double_sphere_visible(P, N, centres, ctr, G2B_R, GAP)), vol, ctr)


@lru_cache(maxsize=1)
def g2b_real_table():
    """{(shape, pair): row} of the gate of A3.5 point 5 for the pairs a and b: the pool of a shape (200 000 samples of its closed surface, with exact normals), its visibility under the ring of 24 cameras at
    45 degrees and 0.235 m (256 x 192, fx = fy = 191.9; buffer rule of 8 mm AND the facing test, the declared rule for a mesh), the density matched fullness for n_P = 4600 (16 draws); 20 synthetic scans of 4600
    points over the surface that the ring sees by exact geometry, more than 2 mm above the plane; estimate = V_env(scan) x rho against the true volume.  DIAGNOSTICS (not the gate): the same with the buffer rule
    alone (no facing test), and the leak and loss of VIS against exact geometry."""
    rows = {}
    for name in G2B_REAL_SHAPES:
        scan_sample, scan_visible, pool_sample, pool_visible, vol, target = g2b_real_shape(name)
        poses, K, size, centres = real_cams(target)
        pool, pool_N = pool_sample(G2B_NPOOL, np.random.default_rng(0))
        vis = M.visible_mask(pool, poses, K, size, normals=pool_N)
        vis_buf = M.visible_mask(pool, poses, K, size)
        exact = pool_visible(pool, pool_N, centres)
        inner = (np.linalg.norm(pool - target, axis=1) < G2B_R - 0.5 * GAP) if name == "dsphere" else np.zeros(len(pool), bool)
        full = {p: M.fullness(pool, vol, UP, p, vis, n_P=G2B_NSCAN) for p in G2B_REAL_PAIRS}
        full_buf = {p: M.fullness(pool, vol, UP, p, vis_buf, n_P=G2B_NSCAN) for p in G2B_REAL_PAIRS}
        err = {p: [] for p in G2B_REAL_PAIRS}
        err_buf = {p: [] for p in G2B_REAL_PAIRS}
        for k in range(G2B_NREP):
            P, N = scan_sample(30_000, np.random.default_rng(1000 + k))
            keep = scan_visible(P, N, centres) & (P[:, 2] > M.H_MIN)
            assert int(keep.sum()) >= G2B_NSCAN
            scan = P[keep][:G2B_NSCAN]
            for p in G2B_REAL_PAIRS:
                v = M.scan_envelope(scan, UP, 0.0, p).V_env
                err[p].append(100.0 * (v * full[p].rho / vol - 1.0))
                err_buf[p].append(100.0 * (v * full_buf[p].rho / vol - 1.0))
        shape_info = {"share_vis": float(vis.mean()), "share_buf": float(vis_buf.mean()), "share_exact": float(exact.mean()),
                      "leak": float((vis & ~exact).sum() / max(int(vis.sum()), 1)), "loss": float((exact & ~vis).sum() / max(int(exact.sum()), 1)),
                      "n_inner": int(inner.sum()), "n_inner_vis": int((vis & inner).sum()), "n_inner_buf": int((vis_buf & inner).sum())}
        for p in G2B_REAL_PAIRS:
            e, eb = np.array(err[p]), np.array(err_buf[p])
            rows[(name, p)] = dict(shape_info, median=float(np.median(e)), q25=float(np.percentile(e, 25)), q75=float(np.percentile(e, 75)), rho=full[p].rho, m=full[p].m, n_pool=full[p].n_pool,
                                   n_vis=full[p].n_vis, buf_median=float(np.median(eb)), buf_q25=float(np.percentile(eb, 25)), buf_q75=float(np.percentile(eb, 75)), buf_rho=full_buf[p].rho,
                                   buf_m=full_buf[p].m, buf_n_vis=full_buf[p].n_vis)
    write_g2b_real_report(rows)
    return rows


def g2b_real_verdicts(rows):
    """{pair: (admissible, [(shape, median error %) of the shapes it fails])} for the gate of A3.5 point 5."""
    out = {}
    for p in G2B_REAL_PAIRS:
        fails = [(s, rows[(s, p)]["median"]) for s in G2B_REAL_SHAPES if not abs(rows[(s, p)]["median"]) <= G2B_TOL]
        out[p] = (not fails, fails)
    return out


def write_g2b_real_report(rows):
    mm = 1000.0 * REAL_DIST / REAL_F
    lines = [f"G2b at the capture's real geometry (note A3.5 point 5): {len(G2B_REAL_SHAPES)} shapes x {len(G2B_REAL_PAIRS)} pairs ({', '.join(G2B_REAL_PAIRS)}), {G2B_NREP} synthetic scans of {G2B_NSCAN} points over the surface that a "
             f"ring of 24 cameras at 45 deg and {REAL_DIST} m sees by exact geometry (more than 2 mm above the plane); depth image {DEPTH_SIZE[0]} x {DEPTH_SIZE[1]}, fx = fy = {REAL_F}, principal point at the image centre ({mm:.2f} mm per pixel); "
             f"visibility = buffer rule of {1000 * M.TAU:.0f} mm AND the facing test on the mesh side (A3.5 point 2); pool {G2B_NPOOL} samples of the closed surface (dsphere: the outer wall R = {1000 * G2B_R:.0f} mm and a second wall "
             f"{1000 * GAP:.1f} mm inside, wound inward, areas in proportion; V(M) = the filled sphere; its scan is that of the plain sphere); {M.N_DRAWS} draws.",
             f"python {sys.version.split()[0]}, numpy {np.__version__}; tolerance: the median of the {G2B_NREP} signed errors within {G2B_TOL} % of the true volume.  Pairs: " + ", ".join(f"({p}) {M.PAIR_NAME[p]}" for p in G2B_REAL_PAIRS) + ".",
             "estimate = V_env(scan) x rho(mesh side); error = 100 (estimate / true - 1); m = points of one mesh-side draw; |VIS| = samples visible by the buffer rule and the facing test; share VIS = |VIS| / |pool| against share exact = the share seen by exact geometry.",
             f"{'shape':9s} {'pair':4s} {'median err %':>12s} {'q25 %':>7s} {'q75 %':>7s} {'rho':>7s} {'m':>7s} {'|VIS|':>7s} {'|pool|':>7s} {'share VIS':>9s} {'share exact':>11s}  gate"]
    for name in G2B_REAL_SHAPES:
        for p in G2B_REAL_PAIRS:
            r = rows[(name, p)]
            lines.append(f"{name:9s} {p:4s} {r['median']:+12.2f} {r['q25']:+7.2f} {r['q75']:+7.2f} {r['rho']:7.4f} {r['m']:7d} {r['n_vis']:7d} {r['n_pool']:7d} {r['share_vis']:9.4f} {r['share_exact']:11.4f}  "
                         f"{'pass' if abs(r['median']) <= G2B_TOL else 'FAIL'}")
    lines += ["", "DIAGNOSTIC (not the gate; the definitions of the notes are unchanged): the same with the buffer rule alone on the mesh side (no facing test, the rule of A3.4).",
              f"{'shape':9s} {'pair':4s} {'median err %':>12s} {'q25 %':>7s} {'q75 %':>7s} {'rho':>7s} {'m':>7s} {'|VIS|':>7s} {'share buf':>9s}"]
    for name in G2B_REAL_SHAPES:
        for p in G2B_REAL_PAIRS:
            r = rows[(name, p)]
            lines.append(f"{name:9s} {p:4s} {r['buf_median']:+12.2f} {r['buf_q25']:+7.2f} {r['buf_q75']:+7.2f} {r['buf_rho']:7.4f} {r['buf_m']:7d} {r['buf_n_vis']:7d} {r['share_buf']:9.4f}")
    lines += ["", "DIAGNOSTIC: VIS (buffer rule and facing test) against exact geometry on the pool; leak = share of VIS that is not exactly visible, loss = share of the exactly visible samples that are not in VIS; "
              "inner-wall samples of the double wall in the pool and in VIS (with the facing test / buffer rule alone).",
              f"{'shape':9s} {'leak %':>8s} {'loss %':>8s} {'share VIS':>9s} {'share exact':>11s} {'inner pool':>10s} {'inner VIS':>9s} {'inner buf':>9s}"]
    for name in G2B_REAL_SHAPES:
        r = rows[(name, "a")]
        lines.append(f"{name:9s} {100 * r['leak']:8.2f} {100 * r['loss']:8.2f} {r['share_vis']:9.4f} {r['share_exact']:11.4f} {r['n_inner']:10d} {r['n_inner_vis']:9d} {r['n_inner_buf']:9d}")
    lines.append("")
    for p, (ok, fails) in g2b_real_verdicts(rows).items():
        lines.append(f"pair {p} ({M.PAIR_NAME[p]}): " + ("admissible" if ok else "not admissible (fails: " + ", ".join(f"{s} {e:+.2f} %" for s, e in fails) + ")"))
    text = "\n".join(lines)
    print("\n" + text)
    if os.path.isdir(REPORT_DIR):
        with open(os.path.join(REPORT_DIR, f"g2b_report_a35_np{np.__version__}.txt"), "w") as fh:
            fh.write(text + "\n")


@pytest.mark.parametrize("shape", G2B_REAL_SHAPES)
@pytest.mark.parametrize("pair", list(G2B_REAL_PAIRS))
def test_g2b_real_geometry_median_within_1p5_percent(shape, pair, request):
    reason = G2B_REAL_XFAIL.get((shape, pair))
    if reason:
        request.applymarker(pytest.mark.xfail(reason=reason, strict=True))
    r = g2b_real_table()[(shape, pair)]
    assert abs(r["median"]) <= G2B_TOL, (shape, pair, r["median"])
