"""Tests of eval.par_rc_moment (stage 3 of track PAR/recon, the pure core): gate G2 of docs/RECON_MOMENT.md one test per item (analytic shapes with TOP-MAX, the four invariances, levelling,
the visible share of a sphere), the rules of D2 on hand-made grids, max against mean, V1 on a rasterised ball, the fusion rules, kappa and the pair choice with a planted leak, the arms of one cell.
Meshes are built here (prism, UV sphere); nothing is read from disk, no MAIN code, no trimesh.

DISCRETISATION.  The footprint is the set of 2 mm cells that a point touches and the cell value is the cell maximum, so V_env of a dense sample set is too big by about (c / 2) x perimeter (footprint)
and (c / 2)(|g_x| + |g_y|) integrated over the surface (max against mean of a sloped cell); rho is too small by that, in proportion to c / size, and the cell maximum also depends on the number of
samples per cell (a sparser set has a lower maximum).  The tolerances of G2 (1 %, 2 %) are therefore met by a correct implementation only for shapes of about 100 cells and more: the G2 tests
below use the declared c = 2 mm on a sphere of R = 0.2 m, a box of 0.25 x 0.2 x 0.15 m (y-edges aligned with the cells) and a constant sampling density of 1 sample per mm^2 (4 per cell; the
declared N = 200 000 is that density for a 0.2 m^2 mesh, and a much higher one for a food item).  `test_discretisation_*` record the size of the effect at food size (R = 0.04 m)."""
from __future__ import annotations

import math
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


def rho_of(V, F, density=DENS, seed=0, c=C, pair="a"):
    """rho of a placed mesh for TOP-MAX at a constant sampling density (samples per m^2), so that scaled copies are sampled alike."""
    P, _ = M.sample_surface(V, F, n=int(round(density * mesh_area(V, F))), seed=seed)
    return M.fullness(P, M.mesh_volume(V, F), UP, pair, c=c).rho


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
    assert info["levelled"] and info["centre"] == "mesh"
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
    is within 7.5 degrees of azimuth); the image is fine enough (0.2 mm per pixel) that the 3 mm z-buffer tolerance does not bind."""
    R, D = 0.04, 0.6
    V, F = uv_sphere(R, 90, 180)
    P, N = M.sample_surface(V, F, n=150_000, seed=1)
    K, size = intrinsics(3000.0, 480, 480), (480, 480)
    ring = M.visible_mask(P, N, ring_poses(24, 45.0, D), K, size).mean()
    closed = (1.0 + math.cos(math.radians(45.0) + math.asin(R / D))) / 2.0
    assert abs(ring - closed) < 0.02, (ring, closed)
    one = M.visible_mask(P, N, ring_poses(1, 45.0, D), K, size).mean()
    assert abs(one - (1.0 - R / D) / 2.0) < 0.02, (one, (1.0 - R / D) / 2.0)
    assert ring > 0.80 and one < 0.5


def test_visible_mask_pose_conventions_agree():
    R, D = 0.04, 0.6
    V, F = uv_sphere(R, 40, 80)
    P, N = M.sample_surface(V, F, n=40_000, seed=2)
    K, size = intrinsics(2000.0, 320, 320), (320, 320)
    poses = ring_poses(5, 45.0, D)
    a = M.visible_mask(P, N, poses, K, size, pose="c2w")
    b = M.visible_mask(P, N, [np.linalg.inv(T) for T in poses], K, size, pose="w2c")
    assert np.array_equal(a, b) and 0.2 < a.mean() < 0.9
    assert not np.array_equal(a, M.visible_mask(P, N, [np.linalg.inv(T) for T in poses], K, size, pose="c2w"))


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
    N = np.tile([0.0, 0.0, 1.0], (len(P), 1))
    T = np.eye(4)
    T[:3, :3] = np.diag([1.0, -1.0, -1.0])
    T[:3, 3] = [0.0, 0.0, 0.6]
    vis = M.visible_mask(P, N, [T], intrinsics(1200.0, 400, 400), (400, 400))
    rl = np.hypot(low[:, 0], low[:, 1])
    assert not vis[:len(low)][rl < 0.0205].any()
    assert vis[:len(low)][rl > 0.0225].all()
    assert vis[len(low):].all()
    back = M.visible_mask(P, -N, [T], intrinsics(1200.0, 400, 400), (400, 400))
    assert not back.any()                      # nothing faces the camera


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
    r = {c: M.fullness(P, vol, UP, "a", c=c).rho for c in (0.002, 0.001)}
    assert 0.70 < r[0.002] < 0.78 and r[0.002] < r[0.001] < 0.8, r
    assert (0.8 - r[0.001]) < 0.65 * (0.8 - r[0.002]), r
    L, W, H, x0, y0 = 0.1, 0.08, 0.04, 0.5 * C, 0.5 * C
    Vb, Fb = box_mesh(L, W, H, x0, y0)
    Pb, _ = M.sample_surface(Vb, Fb, n=200_000, seed=0)
    nx = math.floor((x0 + L) / C) - math.floor(x0 / C) + 1
    ny = math.floor((y0 + W) / C) - math.floor(y0 / C) + 1
    assert M.fullness(Pb, M.mesh_volume(Vb, Fb), UP, "a").rho == pytest.approx(L * W / (nx * ny * C * C), rel=1e-3)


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
    assert il["n_resting"] == 2 and il["n_candidates"] == 2 and il["centre"] == "mesh"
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
    lin = M.cell_arms(scan, views, carve=7.0e-5, blend_kind="linear")
    assert lin["PB075"] == pytest.approx(0.75 * a["P_rho"] + 0.25 * 7.0e-5)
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
    po = {p: true * (1.0 + e / 100.0) for p, e in zip("abc", err)}
    return cat, sensor, true, po


def test_pair_choice_zero_point_three_rule():
    cat, sensor, true, po = planted((5.0, 4.85, 5.3))
    p, sc = M.choose_pair(po, true, cat, sensor, "A")
    assert p == "a" and sc["b"] < sc["a"]                                    # b is lower by 0.15: below 0.3 goes to the earlier pair
    cat, sensor, true, po = planted((5.0, 4.6, 5.3))
    assert M.choose_pair(po, true, cat, sensor, "A")[0] == "b"              # lower by 0.4: the later pair wins
    cat, sensor, true, po = planted((5.0, 4.8, 4.55))
    assert M.choose_pair(po, true, cat, sensor, "A")[0] == "b"              # R13: the earliest pair within 0.3 of the best (c); a tournament would say c
    assert M.choose_pair(po, true, cat, sensor, "A", tol=0.1)[0] == "c"
    assert M.loco_pairs(po, true, cat, sensor) == {"A": "b", "B": "b", "C": "b"}
    nan_po = dict(po)
    nan_po["a"] = np.full(24, np.nan)
    assert M.choose_pair(nan_po, true, cat, sensor, "A")[0] == "b"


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
    po = {p: true * (1.0 + rng.normal(0.0, 0.06, 24) + off) for p, off in zip("abc", (0.0, 0.01, -0.01))}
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
    """One view: level (20 deg removed), seat, samples, visibility from 6 cameras, every pair raw and levelled.  Levelling raises rho of the tilted box towards 1; the visible subset's maximum
    envelope is not bigger than the TOP one; without cameras the VIS pairs are None and pair (a) is unchanged."""
    L, W, H = 0.1, 0.08, 0.06
    V, F = box_mesh(L, W, H)
    Vt = V @ rot_y(math.radians(20.0)).T
    d_item, item_xy = 0.001, np.array([0.03, -0.02])                 # n = z: the plan axes are (u2, v2) = (y, -x), so the item sits at x = 0.02, y = 0.03
    centre = np.array([0.02, 0.03, 0.03 - d_item])
    e = math.radians(45.0)
    poses = [look_at_c2w(centre + 0.5 * np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)]), target=centre) for a in 2 * np.pi * np.arange(6) / 6]
    cams = (poses, intrinsics(1500.0, 640, 640), (640, 640))
    out = M.view_stats(Vt, F, M.mesh_volume(V, F), UP, d_item, item_xy, cams=cams, n_samples=60_000)
    assert out["level"]["levelled"] and out["angle_deg"] == pytest.approx(20.0, abs=1e-6)
    assert set(out["raw"]) == set(out["lev"]) == {"a", "b", "c"}
    assert out["lev"]["a"].rho > out["raw"]["a"].rho + 0.05 and out["lev"]["a"].rho == pytest.approx(1.0, abs=0.1)
    assert out["lev"]["b"].V_env <= out["lev"]["a"].V_env * 1.01 and out["lev"]["c"].V_env <= out["lev"]["b"].V_env * 1.01
    assert all(math.isfinite(out[t][p].rho) and out[t][p].V_env > 0 for t in ("raw", "lev") for p in "abc")
    none = M.view_stats(Vt, F, M.mesh_volume(V, F), UP, d_item, item_xy, cams=None, pairs=("a", "b"), n_samples=60_000)
    assert none["lev"]["b"] is None and none["raw"]["b"] is None and none["lev"]["a"] == out["lev"]["a"] and none["raw"]["a"] == out["raw"]["a"]
