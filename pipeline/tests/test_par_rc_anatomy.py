"""Tests of eval.par_rc_anatomy (stage 2a of track PAR/recon): synthetic worlds with known answers (a box and a sphere on a plane, points pushed 2 mm inside, a raised base, a dish offset, a clipped
outline), each term of the three-term split as constructed; the gate arithmetic against a verbatim copy of MAIN's `extent_scale_rel` / `extent_diag`; the cell checks; collect.  No cluster, no MAIN code."""
from __future__ import annotations

import csv
import json
import math

import numpy as np
import pytest
from scipy.spatial import cKDTree

from eval import par_rc_anatomy as A

MM = 1e-3
N_UP = np.array([0.0, 0.0, 1.0])


# ------------------------------------------------------------------------------------------------------------------------------ builders (lengths in mm; the module takes metres)
def lat(a: float, b: float, step: float) -> np.ndarray:
    return np.arange(a, b + step / 2, step)


def box_true(hx, hy, z0, z1, step=0.5) -> np.ndarray:
    """The six faces of the box [-hx, hx] x [-hy, hy] x [z0, z1] on a lattice."""
    x, y, z = lat(-hx, hx, step), lat(-hy, hy, step), lat(z0, z1, step)
    f = []
    for zz in (z0, z1):
        X, Y = np.meshgrid(x, y)
        f.append(np.stack([X.ravel(), Y.ravel(), np.full(X.size, zz)], 1))
    for xx in (-hx, hx):
        Y, Z = np.meshgrid(y, z)
        f.append(np.stack([np.full(Y.size, xx), Y.ravel(), Z.ravel()], 1))
    for yy in (-hy, hy):
        X, Z = np.meshgrid(x, z)
        f.append(np.stack([X.ravel(), np.full(X.size, yy), Z.ravel()], 1))
    return np.concatenate(f)


def box_lift(hx, hy, z1, zlo, in_top=2.0, in_wall=1.5, top_hx=17.0, top_hy=12.0, clip_x=None) -> np.ndarray:
    """Lift points of a box: the top face at z1 - in_top over [-top_hx, top_hx] x [-top_hy, top_hy] (1 mm lattice), the four walls pushed `in_wall` inside from z = zlo to z1 - 3 (1 mm lattice, no duplicate corners)."""
    top = np.stack(np.meshgrid(lat(-top_hx, top_hx, 1.0), lat(-top_hy, top_hy, 1.0)) + [np.zeros((int(2 * top_hy + 1), int(2 * top_hx + 1)))], -1).reshape(-1, 3)
    top[:, 2] = z1 - in_top
    wx, wy, zs = hx - in_wall, hy - in_wall, lat(zlo, z1 - 3.0, 1.0)
    pts = [top]
    for sx in (-wx, wx):
        Y, Z = np.meshgrid(lat(-wy, wy, 1.0), zs)
        pts.append(np.stack([np.full(Y.size, sx), Y.ravel(), Z.ravel()], 1))
    for sy in (-wy, wy):
        X, Z = np.meshgrid(lat(-wx + 1.0, wx - 1.0, 1.0), zs)
        pts.append(np.stack([X.ravel(), np.full(X.size, sy), Z.ravel()], 1))
    P = np.concatenate(pts)
    return P if clip_x is None else P[P[:, 0] <= clip_x]


def exact_box_lift(hx, hy, z0, z1, clip_x=None) -> np.ndarray:
    """Lift points exactly on the box surface: the top face and the four walls, 1 mm lattice, from 3 mm above the base."""
    x, y = lat(-hx, hx, 1.0), lat(-hy, hy, 1.0)
    zs = lat(z0 + 3.0, z1, 1.0)
    X, Y = np.meshgrid(x, y)
    pts = [np.stack([X.ravel(), Y.ravel(), np.full(X.size, z1)], 1)]
    for sx in (-hx, hx):
        Yw, Z = np.meshgrid(y, zs)
        pts.append(np.stack([np.full(Yw.size, sx), Yw.ravel(), Z.ravel()], 1))
    for sy in (-hy, hy):
        Xw, Z = np.meshgrid(x[1:-1], zs)
        pts.append(np.stack([Xw.ravel(), np.full(Xw.size, sy), Z.ravel()], 1))
    P = np.concatenate(pts)
    return P if clip_x is None else P[P[:, 0] <= clip_x]


def fib_sphere(n: int, r: float, centre=(0.0, 0.0, 0.0), upper_only=False) -> np.ndarray:
    k = np.arange(n) + 0.5
    cz = 1 - 2 * k / n
    ph = np.pi * (1 + 5 ** 0.5) * k
    s = np.sqrt(1 - cz ** 2)
    pts = np.stack([s * np.cos(ph), s * np.sin(ph), cz], 1)
    if upper_only:
        pts = pts[pts[:, 2] > 0]
    return pts * r + np.asarray(centre)


def run(P, Q, d_mm=0.0, n=N_UP, Pall=None, **kw) -> dict:
    """`anatomy` on mm inputs with the plane z' = x . n + d."""
    P, Q = np.asarray(P) * MM, np.asarray(Q) * MM
    return A.anatomy(P, P if Pall is None else np.asarray(Pall) * MM, Q, n, d_mm * MM, **kw)


@pytest.fixture(scope="module")
def box_world():
    Q = box_true(20, 15, 0, 30)
    P = box_lift(20, 15, 30, 3.0, in_top=2.0)
    return Q, P, run(P, Q)


# ------------------------------------------------------------------------------------------------------------------------------ the three-term split, each term as constructed
def test_box_pushed_inside_split(box_world):
    Q, P, a = box_world
    assert a["hM"] == pytest.approx(0.030) and a["LM"] == pytest.approx(0.040) and a["WM"] == pytest.approx(0.030)
    assert a["T1_mm"] == pytest.approx(2.0, abs=1e-9)             # true top 30, highest lift point 28
    assert a["T2_mm"] == pytest.approx(0.0, abs=1e-9)             # the top face holds more than 1 % of the points: p99 = max
    assert a["T3_mm"] == pytest.approx(0.0, abs=1e-9)             # base on the plane
    assert a["deficit_mm"] == pytest.approx(2.0, abs=1e-9) and abs(a["split_resid_mm"]) < 1e-9
    assert a["zT_min_mm"] == pytest.approx(0.0, abs=1e-9) and a["zT_max_mm"] == pytest.approx(30.0) and a["zP_max_mm"] == pytest.approx(28.0)
    assert a["dtop_p99_mm"] == pytest.approx(2.0) and a["dtop_p999_mm"] == pytest.approx(2.0)
    assert a["item_height_mm"] == pytest.approx(30.0)


def test_box_depth_bias_sets(box_world):
    Q, P, a = box_world
    n_top = 35 * 25
    for s in ("cap", "flat", "capflat"):                           # the wall points are not top-facing: only the 875 top points
        assert a[f"bias_{s}_n"] == n_top
        for tag in ("p10", "q25", "med", "q75", "p90"):
            assert a[f"bias_{s}_{tag}_mm"] == pytest.approx(-2.0, abs=1e-9)
    assert a["bias_all_n"] == len(P) and a["bias_all_med_mm"] < -5.0   # the walls are measured against the rim above them: the extra set is contaminated, as documented
    assert a["bias_capenv_n"] == len(P)
    assert a["n_top_undefined"] == 0
    assert a["dist_cap_med_mm"] == pytest.approx(2.0) and a["dist_cap_n"] == n_top
    assert a["dist_all_p90_mm"] == pytest.approx(2.0) and a["dist_all_p10_mm"] == pytest.approx(1.5)
    assert a["bias_hq4_n"] == n_top and a["bias_hq4_med_mm"] == pytest.approx(-2.0, abs=1e-9)   # the top face is in the highest height bin
    assert a["null_cap_n"] > 100 and a["null_cap_med_mm"] == pytest.approx(0.0, abs=1e-9) and a["null_flat_med_mm"] == pytest.approx(0.0, abs=1e-9)   # a flat top has no envelope slop: the null is 0
    assert a["T1a_mm"] == pytest.approx(0.0, abs=1e-9) and a["T1b_mm"] == pytest.approx(2.0, abs=1e-9)   # the highest lift point sits under the true top, 2 mm below it
    assert a["E2_depth_mm"] == pytest.approx(2.0, abs=1e-9) and a["E2_positions_mm"] == pytest.approx(0.0, abs=1e-9)


def test_box_outline_and_sampling(box_world):
    Q, P, a = box_world
    for pre in ("Lr", "Wr", "Lt", "Wt"):                           # walls pushed 1.5 mm inside: the raw footprint and the trimmed one (the walls hold more than 0.5 % of the points at the extremes) fall short by 1.5 mm
        assert a[f"{pre}_end_mean_mm"] == pytest.approx(1.5) and a[f"{pre}_end_min_mm"] == pytest.approx(1.5) and a[f"{pre}_end_max_mm"] == pytest.approx(1.5)
    vx, vy = np.var(P[:, 0]), np.var(P[:, 1])                      # MAIN's footprint along the long axis, from the formula of its extent step on the same coordinates
    s, t_lo, t_hi = (P[:, 0], -20.0, 20.0) if vx > vy else (P[:, 1], -15.0, 15.0)
    p2, p98 = np.percentile(s, [2, 98])
    half, mid = (p98 - p2) / 0.96 / 2, (p2 + p98) / 2
    assert sorted([a["L_end_a_mm"], a["L_end_b_mm"]]) == pytest.approx(sorted([(mid - half) - t_lo, t_hi - (mid + half)]), abs=1e-6)
    assert a["L_end_a_mm"] + a["L_end_b_mm"] == pytest.approx((a["LM"] - a["LP"]) * 1e3, abs=1e-9)    # the two ends of MAIN's footprint add up to LM - LP
    assert a["n_P"] == len(P) and a["nn_med_mm"] == pytest.approx(1.0)
    assert 0.0 < a["cap_cover_2mm"] <= 1.0 and a["cap_n_true"] > 0


def test_box_cap_cover_against_brute_force():
    Q = box_true(20, 15, 0, 29.5)                                  # height 29.5: the cap threshold (23.6 mm) is not a lattice level
    P = box_lift(20, 15, 29.5, 3.0, in_top=1.9)                    # 1.9 mm, so that no distance sits on the 2 mm boundary
    a = run(P, Q)
    cap = Q[Q[:, 2] >= 23.6]
    best = np.concatenate([np.linalg.norm(cap[i:i + 500, None, :] - P[None], axis=2).min(1) for i in range(0, len(cap), 500)])
    assert a["cap_n_true"] == len(cap)
    assert a["cap_cover_2mm"] == pytest.approx(float((best <= 2.0).mean()), abs=1e-12)
    assert a["bias_cap_med_mm"] == pytest.approx(-1.9, abs=1e-9)


def test_raised_base_negative_base_term():
    """A box whose base floats 4 mm above the plane, lift points exactly on the surface: the lowest true sample is 4 mm above the raised plane, T3 = -4 and it is the whole (negative) deficit."""
    Q = box_true(20, 15, 4, 34)
    P = exact_box_lift(20, 15, 4, 34)
    a = run(P, Q)
    assert a["zT_min_mm"] == pytest.approx(4.0, abs=1e-9)
    assert a["T3_mm"] == pytest.approx(-4.0, abs=1e-9) and a["T1_mm"] == pytest.approx(0.0, abs=1e-9) and a["T2_mm"] == pytest.approx(0.0, abs=1e-9)
    assert a["deficit_mm"] == pytest.approx(-4.0, abs=1e-9) and a["hP"] == pytest.approx(0.034) and a["hM"] == pytest.approx(0.030)


def test_dish_offset_positive_base_term():
    """The plane raised by a 3 mm dish offset (d_item = -3 mm) under a box that stands on the unraised plane: the true base is 3 mm BELOW the raised plane, T3 = +3."""
    Q = box_true(20, 15, 0, 30)
    P = exact_box_lift(20, 15, 0, 30)
    a = run(P, Q, d_mm=-3.0)
    assert a["zT_min_mm"] == pytest.approx(-3.0, abs=1e-9) and a["T3_mm"] == pytest.approx(3.0, abs=1e-9)
    assert a["T1_mm"] == pytest.approx(0.0, abs=1e-9) and a["T2_mm"] == pytest.approx(0.0, abs=1e-9)
    assert a["deficit_mm"] == pytest.approx(3.0, abs=1e-9) and a["hP"] == pytest.approx(0.027)
    assert a["bias_cap_med_mm"] == pytest.approx(0.0, abs=1e-9)   # points on the surface: no depth bias


def test_clipped_outline():
    """Lift points exactly on the surface but clipped 3 mm short of the +x end of a long box (x is the long axis of the points): one end of the long axis falls short by 3 mm, the other by 0."""
    Q = box_true(30, 15, 0, 30)
    P = exact_box_lift(30, 15, 0, 30, clip_x=27.0)
    a = run(P, Q)
    assert sorted([a["Lr_end_a_mm"], a["Lr_end_b_mm"]]) == pytest.approx([0.0, 3.0], abs=1e-9)
    assert a["Lr_end_min_mm"] == pytest.approx(0.0, abs=1e-9) and a["Lr_end_max_mm"] == pytest.approx(3.0, abs=1e-9) and a["Lr_end_mean_mm"] == pytest.approx(1.5)
    assert a["Wr_end_max_mm"] == pytest.approx(0.0, abs=1e-9)
    assert a["Lt_end_min_mm"] == pytest.approx(0.0, abs=1e-9) and 2.999 <= a["Lt_end_max_mm"] < 3.6      # the trimmed end sits at most 0.5 % of the points inside the clipped end
    assert a["L_end_max_mm"] > a["L_end_min_mm"] + 2.0                                                 # MAIN's footprint also sees the clipped end
    assert a["T1_mm"] == pytest.approx(0.0, abs=1e-9) and a["bias_cap_med_mm"] == pytest.approx(0.0, abs=1e-9)
    assert a["LM"] - a["LP"] > 0.0


def test_points_outside_the_footprint_are_counted_not_biased():
    Q = box_true(20, 15, 0, 30)
    P = box_lift(20, 15, 30, 3.0)
    out = np.stack([np.full(10, 25.0), np.zeros(10), lat(5, 14, 1.0)], 1)    # 5 mm outside the true footprint
    a0 = run(P, Q)
    a = run(np.concatenate([P, out]), Q)
    assert a["n_top_undefined"] == 10
    assert a["bias_all_n"] == len(P) and a["dist_all_n"] == len(P) + 10
    assert min(a["Lr_end_a_mm"], a["Lr_end_b_mm"]) == pytest.approx(-5.0)      # negative = the raw lift footprint exceeds the true one
    assert abs(min(a["L_end_a_mm"], a["L_end_b_mm"]) - min(a0["L_end_a_mm"], a0["L_end_b_mm"])) < 0.5     # MAIN's footprint (2nd to 98th percentile) is not moved by a few stray points
    assert a["bias_cap_med_mm"] == pytest.approx(-2.0, abs=1e-9)


def test_sphere_dome_pushed_inside():
    """A sphere of radius 30 mm on the plane (centre z = 30), lift points on the upper hemisphere 2 mm inside, the pole included: T1 = 2, T3 = 0, T2 the step to the 99th percentile (about 0.01 r), bias about -2."""
    Q = np.concatenate([fib_sphere(60000, 30.0, (0, 0, 30.0)), [[0, 0, 0.0], [0, 0, 60.0]]])
    L = fib_sphere(16000, 28.0, (0, 0, 30.0), upper_only=True)
    P = np.concatenate([L[L[:, 2] > 3.0], [[0, 0, 58.0]]])
    a = run(P, Q)
    assert a["T1_mm"] == pytest.approx(2.0, abs=1e-9) and a["T3_mm"] == pytest.approx(0.0, abs=1e-9)
    assert a["T2_mm"] == pytest.approx(58.0 - np.percentile(P[:, 2], 99), abs=1e-9) and a["T2_mm"] == pytest.approx(0.01 * 28.0, abs=0.04)
    assert abs(a["split_resid_mm"]) < 1e-9 and a["hM"] == pytest.approx(0.060)
    assert -2.8 < a["bias_cap_med_mm"] < -1.95 and a["bias_cap_p90_mm"] < -1.95 and a["bias_cap_n"] > 100
    assert a["bias_flat_n"] > 100 and a["bias_flat_n"] <= a["bias_all_n"]
    assert a["T1a_mm"] == pytest.approx(0.0, abs=1e-6) and a["T1b_mm"] == pytest.approx(2.0, abs=1e-6)     # the highest lift point is the pole, 2 mm under the true pole
    assert a["E2_depth_mm"] > 1.5 and a["E2_positions_mm"] > 0.0


def test_sphere_points_on_the_surface_have_no_depth_bias():
    Q = np.concatenate([fib_sphere(60000, 30.0, (0, 0, 30.0)), [[0, 0, 0.0], [0, 0, 60.0]]])
    L = fib_sphere(16000, 30.0, (0, 0, 30.0), upper_only=True)
    P = np.concatenate([L[L[:, 2] > 3.0], [[0, 0, 60.0]]])
    a = run(P, Q)
    assert a["T1_mm"] == pytest.approx(0.0, abs=1e-9)
    assert -0.6 < a["bias_cap_med_mm"] <= 1e-9                    # the envelope is the highest sample within 1 mm: a slope of up to 26 degrees costs at most 0.5 mm
    assert -0.6 < a["null_cap_med_mm"] <= 1e-9 and a["null_cap_n"] > 50
    assert abs(a["bias_cap_med_mm"] - a["null_cap_med_mm"]) < 0.3  # points on the surface: the bias is the null's, net bias about 0
    assert a["dist_cap_med_mm"] < 0.3                              # the median nearest-neighbour distance of a random point to a 0.43 mm lattice is about 0.2 mm


# ------------------------------------------------------------------------------------------------------------------------------ invariances and identities
def test_rotation_and_translation_invariance():
    Q = box_true(20, 15, 0, 29.5)                                  # height 29.5: the cap threshold (0.8 h = 23.6 mm) falls between lattice levels, so no sample sits on it
    P = box_lift(20, 15, 29.5, 3.0, in_top=1.9)
    a0 = run(P, Q)
    rng = np.random.default_rng(3)
    M, _ = np.linalg.qr(rng.normal(size=(3, 3)))
    M *= np.sign(np.linalg.det(M))
    t = np.array([13.0, -7.0, 21.0])
    n2 = M @ N_UP
    d2 = -(t @ n2)                                                # the plane through the moved origin: z' = x . n2 + d2 is the original z
    a1 = A.anatomy((P @ M.T + t) * MM, (P @ M.T + t) * MM, (Q @ M.T + t) * MM, n2, d2 * MM)
    for k in ("T1_mm", "T2_mm", "T3_mm", "deficit_mm", "zT_max_mm", "zT_min_mm", "bias_cap_med_mm", "bias_cap_n", "bias_flat_n", "bias_all_med_mm", "dist_all_med_mm", "dist_cap_med_mm", "nn_med_mm",
              "L_end_mean_mm", "W_end_mean_mm", "cap_n_true", "cap_cover_2mm", "n_top_undefined", "hP", "hM", "LM", "WM"):
        assert a1[k] == pytest.approx(a0[k], rel=1e-7, abs=1e-8), k


def test_split_adds_up_on_random_worlds():
    rng = np.random.default_rng(11)
    for _ in range(4):
        r = rng.uniform(15, 45, 3)
        Q = fib_sphere(15000, 1.0, (0, 0, 0)) * r + [0, 0, r[2] + rng.uniform(-3, 3)]
        L = fib_sphere(4000, 1.0, (0, 0, 0)) * (r - rng.uniform(0, 3)) + [0, 0, r[2]]
        L = L[L[:, 2] > 6.0]
        P = L + rng.normal(0, 0.8, L.shape)
        a = run(P, Q, d_mm=rng.uniform(-6, 6))
        assert abs(a["deficit_mm"] - a["T1_mm"] - a["T2_mm"] - a["T3_mm"]) < 1e-6
        assert a["deficit_mm"] == pytest.approx((a["hM"] - a["hP"]) * 1e3, abs=1e-9)
        assert a["T2_mm"] >= 0.0
        assert abs(a["E2_positions_mm"] + a["E2_depth_mm"] - a["deficit_mm"]) < 1e-6
        if np.isfinite(a["T1a_mm"]):
            assert abs(a["T1a_mm"] + a["T1b_mm"] - a["T1_mm"]) < 1e-6


def main_extent_scale_rel(P, n, d, Qw):
    """A verbatim copy of `eval.s3deasy_fit.extent_scale_rel` (MAIN, commit 505ec6de) and the W lines of `s3dfit_ceil.extent_diag`: the gate arithmetic."""
    hP = float(np.percentile(P @ n + d, 99))
    u2 = np.cross(n, [1, 0, 0] if abs(n[0]) < .9 else [0, 1, 0]); u2 /= np.linalg.norm(u2); v2 = np.cross(n, u2)
    xy = np.stack([P @ u2, P @ v2], 1); ax = np.linalg.svd(xy - xy.mean(0), full_matrices=False)[2][0]
    LP = float(np.ptp(np.percentile(xy @ ax, [2, 98])) / 0.96)
    hM = float(np.ptp(Qw @ n)); LM = float(np.ptp(np.stack([Qw @ u2, Qw @ v2], 1) @ ax))
    s_ext = float(np.sqrt((hP / hM) * (LP / LM))) if hM > 0 and LM > 0 else 1.0
    vt = np.linalg.svd(xy - xy.mean(0), full_matrices=False)[2]
    ay = vt[1]
    wp = float(np.ptp(np.percentile(xy @ ay, [2, 98])) / 0.96)
    wm = float(np.ptp(np.stack([Qw @ u2, Qw @ v2], 1) @ ay))
    return {"hP": hP, "LP": LP, "hM": hM, "LM": LM, "WP": wp, "WM": wm, "s_ext": s_ext}


def test_gate_quantities_equal_mains_arithmetic():
    rng = np.random.default_rng(5)
    for _ in range(3):
        n = rng.normal(size=3)
        n /= np.linalg.norm(n)
        Q = fib_sphere(10000, 1.0) * rng.uniform(0.03, 0.06, 3) + rng.normal(0, 0.01, 3)
        P = (fib_sphere(5000, 1.0) * rng.uniform(0.025, 0.055, 3) + Q.mean(0))[: 3000] + rng.normal(0, 0.0004, (3000, 3))
        d = float(rng.uniform(-0.02, 0.02))
        ref = main_extent_scale_rel(P, n, d, Q)
        a = A.anatomy(P, P, Q, n, d)
        for k, v in ref.items():
            assert a[k] == pytest.approx(v, rel=1e-12), k
        assert a["r_h"] == pytest.approx(ref["hP"] / ref["hM"], rel=1e-12) and a["r_W"] == pytest.approx(ref["WP"] / ref["WM"], rel=1e-12)


# ------------------------------------------------------------------------------------------------------------------------------ A1.1: the signed distance to the true surface (normals from the samples, oriented by the ray test)
def sphere_world(r_lift: float):
    Q = np.concatenate([fib_sphere(60000, 30.0, (0, 0, 30.0)), [[0, 0, 0.0], [0, 0, 60.0]]])
    L = fib_sphere(16000, r_lift, (0, 0, 30.0), upper_only=True)
    return Q, L[L[:, 2] > 3.0]


def test_normals_and_orientation_on_a_sphere():
    Q = fib_sphere(60000, 30.0, (0, 0, 30.0)) * MM                 # the helpers of the module take metres
    tree = cKDTree(Q)
    idx = np.random.default_rng(1).choice(len(Q), 400, replace=False)
    nrm, sig = A.surface_normals(Q, tree, idx)
    ori = A.orient_outward(Q, tree, idx, nrm)
    assert (ori != 0).all() and (sig < A.SIGMA_MAX).all()
    radial = (Q[idx] - [0, 0, 30.0 * MM]) / (30.0 * MM)
    assert np.einsum("ij,ij->i", nrm * ori[:, None], radial).min() > 0.98      # outward = radial, to within the fit's error of a degree or two


def test_normals_and_orientation_on_a_box():
    Q = box_true(20, 15, 0, 29.5) * MM                              # metres
    tree = cKDTree(Q)
    far = lambda v, c: np.abs(Q[:, c] - v * MM) < 1e-12
    inner = lambda c, lim: np.abs(Q[:, c]) < lim * MM
    mid = (Q[:, 2] > 5 * MM) & (Q[:, 2] < 24 * MM)
    faces = {(0, 0, 1): far(29.5, 2) & inner(0, 15) & inner(1, 10), (0, 0, -1): far(0.0, 2) & inner(0, 15) & inner(1, 10),
             (1, 0, 0): far(20.0, 0) & inner(1, 10) & mid, (-1, 0, 0): far(-20.0, 0) & inner(1, 10) & mid,
             (0, 1, 0): far(15.0, 1) & inner(0, 15) & mid, (0, -1, 0): far(-15.0, 1) & inner(0, 15) & mid}
    for nvec, m in faces.items():
        idx = np.flatnonzero(m)[::7][:80]
        nrm, sig = A.surface_normals(Q, tree, idx)
        ori = A.orient_outward(Q, tree, idx, nrm)
        assert (ori != 0).all() and (sig < A.SIGMA_MAX).all(), nvec
        assert (np.einsum("ij,j->i", nrm * ori[:, None], np.array(nvec, float)) > 0.999).all(), nvec
    edge = np.flatnonzero(far(20.0, 0) & far(29.5, 2) & inner(1, 10))[:50]                 # samples ON an edge: the plane fit is not reliable there
    assert (A.surface_normals(Q, tree, edge)[1] > A.SIGMA_MAX).all()


def test_orientation_is_uncertain_for_a_part_thinner_than_the_ray_start():
    """A 0.5 mm slab (metres): the inward ray starts at 2 mm, 1.5 mm beyond the underside, outside the 1.2 mm radius, so both rays are free: uncertain.  A 1 mm slab is still decided (its underside is within the radius of the first ray point)."""
    Q = box_true(20, 15, 0, 0.5) * MM
    tree = cKDTree(Q)
    idx = np.flatnonzero((np.abs(Q[:, 2] - 0.5 * MM) < 1e-12) & (np.abs(Q[:, 0]) < 10 * MM) & (np.abs(Q[:, 1]) < 8 * MM))[:200]
    nrm, _ = A.surface_normals(Q, tree, idx)
    assert (A.orient_outward(Q, tree, idx, nrm) == 0).all()
    Q1 = box_true(20, 15, 0, 1.0) * MM
    t1 = cKDTree(Q1)
    i1 = np.flatnonzero((np.abs(Q1[:, 2] - 1.0 * MM) < 1e-12) & (np.abs(Q1[:, 0]) < 10 * MM) & (np.abs(Q1[:, 1]) < 8 * MM))[:200]
    n1, s1 = A.surface_normals(Q1, t1, i1)
    o1 = A.orient_outward(Q1, t1, i1, n1)
    assert (o1 != 0).all() and ((n1 * o1[:, None])[:, 2] > 0.9).all()                  # decided, and outward = up (the two-layer neighbourhood tilts the fitted normal by up to about 10 degrees) ...
    assert (s1 > A.SIGMA_MAX).all()                                                    # ... and the surface variation flags it unreliable, so it takes no part in the signed statistics


def test_signed_distance_sphere_inside_by_2mm():
    Q, P = sphere_world(28.0)
    a = run(P, Q)
    for r in ("top", "mid", "side", "all"):
        assert a[f"sd_{r}_med_mm"] == pytest.approx(-2.0, abs=0.1), r         # a uniform inward shift: the same negative distance in every region
        assert a[f"sd_{r}_p10_mm"] > -2.3 and a[f"sd_{r}_p90_mm"] < -1.7, r
    assert a["sd_uncertain_share"] < 0.05 and a["sd_share_down"] == 0.0
    assert a["sd_share_top"] == pytest.approx(1 - math.cos(math.radians(30)), abs=0.04)    # the upper hemisphere by area: 13 % within 30 degrees of the pole, 50 % beyond 60 degrees
    assert a["sd_share_side"] == pytest.approx(0.5, abs=0.04) and a["sd_share_mid"] == pytest.approx(0.366, abs=0.04)


def test_signed_distance_sphere_on_the_surface_is_zero():
    Q, P = sphere_world(30.0)
    a = run(P, Q)
    for r in ("top", "side", "all"):
        assert abs(a[f"sd_{r}_med_mm"]) < 0.08 and a[f"sd_{r}_p10_mm"] > -0.3 and a[f"sd_{r}_p90_mm"] < 0.3, r


def test_signed_distance_box_regions():
    Q = box_true(20, 15, 0, 29.5)
    P = box_lift(20, 15, 29.5, 3.0, in_top=2.0, in_wall=1.5)                 # top pushed 2 mm inside, walls 1.5 mm
    a = run(P, Q)
    assert a["sd_top_med_mm"] == pytest.approx(-2.0, abs=1e-6) and a["sd_top_n"] == 35 * 25
    assert a["sd_side_med_mm"] == pytest.approx(-1.5, abs=1e-6) and a["sd_side_n"] > 2500
    assert a["sd_mid_n"] == 0 and math.isnan(a["sd_mid_med_mm"])
    assert a["sd_all_n"] == a["sd_top_n"] + a["sd_side_n"] and a["sd_uncertain_share"] < 0.15
    assert a["sd_top_p10_mm"] == pytest.approx(-2.0, abs=1e-6) and a["sd_side_p90_mm"] == pytest.approx(-1.5, abs=1e-6)


# ------------------------------------------------------------------------------------------------------------------------------ cells, context, collect
def cell(**kw) -> dict:
    c = {"celltag": "EASY_T0_ip_B_gt_stock", "scene": "s998000", "scan_dir": "/nfs/x/mf3d/gen/scans/s998000", "capture": "T0", "sensor": "ip", "rung": "B", "masks": "gt", "split": "DEV"}
    c.update(kw)
    return c


def test_check_cell_refuses_everything_outside_the_declaration():
    A.check_cell(cell())
    for bad in (cell(split="TEST"), cell(scene="s996500"), cell(scene="s997999"), cell(capture="T6"), cell(masks="oracle"), cell(scan_dir="/nfs/x/s3dfit/stock/s998000"), cell(scan_dir="/nfs/x/s3deasy/test/scans/s998000")):
        with pytest.raises((PermissionError, ValueError)):
            A.check_cell(bad)
    A.check_cell(cell(scene="s998045"))                           # an ordinary DEV scene outside the sealed block


def test_select_cells_is_mains_t0_selection():
    cells = [cell(celltag=f"{m}_{r}", masks=m, rung=r) for m in ("gt", "sam") for r in ("B", "P", "NP")]
    got = {(c["masks"], c["rung"]) for c in A.select_cells(cells)}
    assert got == {("gt", "B"), ("gt", "NP"), ("sam", "B")}


def test_run_context_reads_the_runs_own_numbers(tmp_path):
    j = {"items": [{"id": 1, "support_local": {"dish_dz_mm": 5.0}, "height_mm": 74.4, "height_max_mm": 77.2}, {"id": 2, "support_local": {"dz_mm": 3.0}, "height_mm": 10.0}],
         "diag": {"pose_correct": {"mode": "refine", "sigma_hat_mm": 5.1}, "carve": {"sigma_mm": 2.75}, "plane": {"tilt_deg": 0.5}, "dish_surface": {"h_med_mm": 7.5}}}
    (tmp_path / "run.json").write_text(json.dumps(j))
    c1, c2 = A.run_context(str(tmp_path), 1), A.run_context(str(tmp_path), 2)
    assert c1["carve_sigma_mm"] == 2.75 and c1["sigma_hat_mm"] == 5.1 and c1["plane_tilt_deg"] == 0.5 and c1["dish_h_med_mm"] == 7.5
    assert c1["dish_dz_mm"] == 5.0 and c1["pipe_height_mm"] == 74.4 and c1["pipe_height_max_mm"] == 77.2
    assert c2["dish_dz_mm"] == 3.0 and math.isnan(c2["pipe_height_max_mm"])
    (tmp_path / "run.json").write_text(json.dumps({"items": []}))
    assert math.isnan(A.run_context(str(tmp_path), 1)["carve_sigma_mm"])


def test_flatten_and_collect_roundtrip(tmp_path, box_world):
    Q, P, a = box_world
    rec = {"celltag": "EASY_T0_ip_B_gt_stock", "scene": "s998000", "sensor": "ip", "rung": "B", "masks": "gt", "capture": "T0", "iid": 1, "dirs": {"run1": "x"}, "anat": a,
           "main": {"hP": a["hP"], "hM": a["hM"], "cover_2mm": 0.5, "n_cams": 24}, "ctx": {"true_vol_ml": 240.8, "convexity": 0.9, "registration": {"frame": "registered", "register_resid_mm": 1.25}},
           "leak": {"guard": "on", "violations": 0, "n_files": 12}, "internal_mismatch": {}, "seconds": 3.0, "code_commit": "abc", "main_commit": A.MAIN_COMMIT}
    A.write_json(tmp_path / "out" / "cells" / rec["celltag"] / "s998000.json", rec)
    assert A.collect(tmp_path / "out", tmp_path / "t.csv") == 0
    rows = list(csv.DictReader(open(tmp_path / "t.csv")))
    assert len(rows) == 1
    r = rows[0]
    assert r["scene"] == "s998000" and float(r["T1_mm"]) == pytest.approx(2.0) and float(r["main_hP"]) == pytest.approx(a["hP"]) and float(r["ctx_true_vol_ml"]) == 240.8
    assert float(r["reg_register_resid_mm"]) == 1.25 and r["leak_ok"] == "1" and r["main_commit"] == A.MAIN_COMMIT and r["internal_mismatch"] == ""
    assert A.collect(tmp_path / "empty", tmp_path / "e.csv") == 1   # nothing to collect: exit 1
