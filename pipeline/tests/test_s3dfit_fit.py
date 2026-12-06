"""Tests of eval.s3dfit_fit (docs/S3D_FIT_METHODS.md; track MAIN/s3dfit, stage 1b): identities with the existing code (E0, E0i), the volumes, the signed distance field, recovery of a known transform, invariance to
the shape's own units and frame, determinism, the leak property, and the properties that the deliberate-defect run (tools/s3dfit_mutants_fit.py) relies on.  Synthetic data only."""
from __future__ import annotations

import inspect
import re
import sys
from pathlib import Path

import numpy as np
import pytest

trimesh = pytest.importorskip("trimesh")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from eval import s3dfit_fit as F  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402
from scipy.spatial.transform import Rotation as Rot  # noqa: E402

N_UP = np.array([0.0, 1.0, 0.0])


# ---------------------------------------------------------------------------------------------------------------------------------- fixtures
def sphere_mesh(r=0.03, sub=4):
    m = trimesh.creation.icosphere(subdivisions=sub, radius=r)
    return np.asarray(m.vertices), np.asarray(m.faces)


def box_mesh(dims=(0.08, 0.04, 0.03)):
    m = trimesh.creation.box(extents=dims)
    m = m.subdivide().subdivide().subdivide()
    return np.asarray(m.vertices), np.asarray(m.faces)


def exact_box_scene(dims=(0.08, 0.04, 0.03), yaw=0.4, noise=0.0005, seed=0, margin=0.003, vox=0.002):
    """A box of known dimensions on the plane y = 0, seen from above and from one side: observed points on the top and two side faces (noise), C = the box dilated by `margin` on every side
    plus the hidden region below the lowest sampled height (the box itself here), as a bool grid."""
    rs = np.random.RandomState(seed)
    R = Rot.from_rotvec([0, yaw, 0]).as_matrix()
    c = np.array([0.01, dims[1] / 2, -0.005])
    # points: top face (y = h), the two faces facing -x and +z in the box frame; sampled on a lattice of ~2 mm
    def face(axis, sign):
        g = [np.arange(-d / 2 + 0.001, d / 2, 0.002) for d in dims]
        G = np.stack(np.meshgrid(*g, indexing="ij"), -1).reshape(-1, 3)
        G[:, axis] = sign * dims[axis] / 2
        return G
    pts = np.vstack([face(1, +1), face(0, -1), face(2, +1)])
    P = pts @ R.T + c
    P = P[P[:, 1] > 0.002] + rs.normal(0, noise, (len(P[P[:, 1] > 0.002]), 3))
    lo = np.array([-0.08, 0.0, -0.08])
    n = np.round(np.array([0.16, 0.06, 0.16]) / vox).astype(int)
    org = lo + 0.5 * vox
    ii = np.stack(np.meshgrid(*[np.arange(k) for k in n], indexing="ij"), -1)
    X = ii * vox + org
    q = (X - c) @ R                                     # into the box frame
    inside = (np.abs(q) <= (np.array(dims) / 2 + margin)).all(-1)
    return dict(P=P, C=inside, aff=F.grid_affine(org, vox), R=R, c=c, dims=dims, volume=float(np.prod(dims)))


@pytest.fixture(scope="module")
def sphere_shape():
    return F.Shape(*sphere_mesh())


@pytest.fixture(scope="module")
def box_shape():
    return F.Shape(*box_mesh())


@pytest.fixture(scope="module")
def box_fit(box_shape):
    sc = exact_box_scene()
    scan = F.Scan(sc["P"], N_UP, 0.0, sc["C"], sc["aff"], sigma=0.0005)
    # the true placement of the box mesh (its own frame: centred at the origin, axes x/y/z = dims)
    T_true = F.Placement.similarity(1.0, sc["R"], sc["c"])
    Rp = Rot.from_rotvec([0.15, 0.3, -0.1]).as_matrix()                                       # about 20 degrees
    start = F.Placement(1.2 * Rp @ T_true.A, sc["c"] + 1.2 * Rp @ (T_true.t - sc["c"]) + np.array([0.012, 0.0, -0.008]))
    res = F.fit_r(box_shape, start, scan, mode="r1", sigma=0.0005)
    return sc, scan, T_true, start, res


# ---------------------------------------------------------------------------------------------------------------------------------- the signed distance field
def test_sdf_of_a_sphere_is_the_distance(sphere_shape):
    S = sphere_shape
    rs = np.random.RandomState(0)
    X = rs.normal(size=(4000, 3))
    X = X / np.linalg.norm(X, axis=1, keepdims=True) * rs.uniform(0.015, 0.045, (4000, 1))        # in the mesh's frame (centre at the origin)
    d = S.lookup((X - S.c) / S.u) * S.u
    err = np.abs(d - (np.linalg.norm(X, axis=1) - 0.03))
    gap = np.abs(np.linalg.norm(X, axis=1) - 0.03)
    assert err[gap < 0.004].max() < 1.5e-4 and err.max() < 8e-4                              # exact-ish (KD-tree distances) within six pitches of the surface, a pitch coarser beyond
    assert (np.sign(d) == np.sign(np.linalg.norm(X, axis=1) - 0.03))[gap > 1e-3].all()
    assert S.vol_c * S.u ** 3 == pytest.approx(4 / 3 * np.pi * 0.03 ** 3, rel=0.01)


def test_sdf_sign_is_negative_inside_positive_outside(box_shape):
    inside = np.array([[0.0, 0.0, 0.0]])
    outside = np.array([[0.1, 0.0, 0.0]])
    assert box_shape.lookup((inside - box_shape.c) / box_shape.u)[0] < 0 < box_shape.lookup((outside - box_shape.c) / box_shape.u)[0]


def test_shape_is_invariant_to_units_and_frame():
    V, Fc = box_mesh()
    R = Rot.from_rotvec([0.7, -0.4, 1.1]).as_matrix()
    V2 = 37.0 * (V @ R.T) + np.array([5.0, -2.0, 9.0])                                   # other units, other frame
    S1, S2 = F.Shape(V, Fc), F.Shape(V2, Fc)
    assert S1.vol_c * S1.u ** 3 == pytest.approx(S2.vol_c * S2.u ** 3 / 37.0 ** 3, rel=0.01)
    rs = np.random.RandomState(1)
    X = rs.uniform(-0.05, 0.05, (3000, 3))
    X2 = 37.0 * (X @ R.T) + np.array([5.0, -2.0, 9.0])
    d1 = S1.lookup((X - S1.c) / S1.u) * S1.u
    d2 = S2.lookup((X2 - S2.c) / S2.u) * S2.u / 37.0
    near = np.abs(d1) < 0.004
    assert np.abs(d1 - d2)[near].max() < 2e-4


# ---------------------------------------------------------------------------------------------------------------------------------- the scan
def test_scan_distance_to_C_and_unknown_outside_the_grid():
    C = np.zeros((40, 40, 40), bool)
    C[18:22, 18:22, 18:22] = True                                     # survivor centres at 0.036 ... 0.042 m
    scan = F.Scan(np.zeros((5, 3)), N_UP, 0.0, C, F.grid_affine([0, 0, 0], 0.002))
    x_in = np.array([[0.038, 0.038, 0.038]])
    x_out = np.array([[0.060, 0.038, 0.038]])                         # seen empty, 0.018 m from the nearest survivor centre (0.042)
    assert scan.dist_to_C(x_in)[0] == pytest.approx(0.0, abs=1e-12)
    assert scan.dist_to_C(x_out)[0] == pytest.approx(0.018, abs=1e-9)
    assert scan.dist_to_C(np.array([[5.0, 5.0, 5.0]]))[0] == 0.0                       # outside the grid = unknown, never penalised
    assert scan.seen_empty(x_out)[0] and not scan.seen_empty(x_in)[0] and not scan.seen_empty(np.array([[5.0, 5.0, 5.0]]))[0]
    with pytest.raises(ValueError):
        F.Scan(np.zeros((5, 3)), N_UP, 0.0, C, np.diag([0.002, 0.003, 0.002, 1.0]))


def test_scan_handles_a_rotated_grid_affine():
    C = np.zeros((10, 10, 10), bool)
    C[4:6, 4:6, 4:6] = True
    Rg = Rot.from_rotvec([0.3, 0.5, 0.2]).as_matrix()
    aff = F.grid_affine([0.1, 0.2, 0.3], 0.002, Rg)
    scan = F.Scan(np.zeros((3, 3)), N_UP, 0.0, C, aff)
    X = scan.centres()
    assert len(X) == 8 and np.allclose(scan.index(X), np.argwhere(C), atol=1e-9)
    assert scan.vox == pytest.approx(0.002)


# ---------------------------------------------------------------------------------------------------------------------------------- the three volumes (identities of docs/S3D_FIT.md 0.9)
def make_volume_scan():
    rs = np.random.RandomState(3)
    C = np.zeros((40, 40, 40), bool)
    C[5:35, 3:30, 5:35] = True
    aff = F.grid_affine([0.0, 0.0, 0.0], 0.002)
    P = np.stack([rs.uniform(0.02, 0.06, 400), rs.uniform(0.02, 0.05, 400), rs.uniform(0.02, 0.06, 400)], 1)
    return F.Scan(P, N_UP, 0.0, C, aff), C


def test_v_close_with_m_everywhere_is_v_base_and_v_tight_is_the_survivors():
    scan, C = make_volume_scan()
    giant = F.Shape(*sphere_mesh(1.0, 3))                                              # a sphere of 1 m radius centred on the grid
    pl = F.Placement.similarity(1.0, np.eye(3), [0.04, 0.03, 0.04])
    v = F.volumes(giant, pl, scan, v_base_ml=123.0)
    assert v["v_close_ml"] == pytest.approx(123.0, abs=1e-9) and v["x_unclipped_ml"] == 0.0
    assert v["v_tight_ml"] == pytest.approx(C.sum() * 0.002 ** 3 * 1e6, rel=1e-12)


def test_v_close_with_m_empty_is_v_base_minus_the_far_survivors_and_the_clip_binds():
    scan, C = make_volume_scan()
    tiny = F.Shape(*sphere_mesh(0.01, 3))
    far = F.Placement.similarity(1.0, np.eye(3), [5.0, 5.0, 5.0])                       # nowhere near the grid: M is empty there
    v = F.volumes(tiny, far, scan, v_base_ml=100.0)
    Xs = scan.centres()
    d = cKDTree(scan.P).query(Xs)[0]
    expect = (d > 0.004).sum() * 0.002 ** 3 * 1e6
    assert v["x_unclipped_ml"] == pytest.approx(expect, rel=1e-12) and v["v_close_unclipped_ml"] == pytest.approx(100.0 - expect, rel=1e-12)
    assert v["v_tight_ml"] == 0.0
    surv = C.sum() * 0.002 ** 3 * 1e6
    assert expect > 0.5 * surv                                                          # this scan has few points: most survivors are far, so the clip binds
    assert v["x_ml"] == pytest.approx(0.5 * surv, rel=1e-12) and v["v_close_ml"] == pytest.approx(100.0 - 0.5 * surv, rel=1e-12)


def test_reach_is_four_millimetres():
    C = np.ones((6, 6, 6), bool)
    aff = F.grid_affine([0, 0, 0], 0.002)
    P = np.array([[0.005, 0.005, 0.005]])
    scan = F.Scan(P, N_UP, 0.0, C, aff)
    Xs, far = scan.far_from_P(0.004)
    d = np.linalg.norm(Xs - P[0], axis=1)
    assert np.array_equal(far, d > 0.004) and 0 < far.sum() < len(far)
    assert F.REACH_M == 0.004 and F.X_CLIP == 0.5 and F.TRIM == 0.15


def test_v_mesh_of_a_sphere_and_the_plane_clip(sphere_shape):
    scan, _ = make_volume_scan()
    v_true = 4 / 3 * np.pi * 0.03 ** 3 * 1e6
    above = F.Placement.similarity(1.0, np.eye(3), [0.04, 0.05, 0.04])
    assert F.volumes(sphere_shape, above, scan, 1.0)["v_mesh_ml"] == pytest.approx(v_true, rel=0.01)
    half = F.Placement.similarity(1.0, np.eye(3), [0.04, 0.0, 0.04])                      # centre on the plane: half of the sphere is below it
    assert F.volumes(sphere_shape, half, scan, 1.0)["v_mesh_ml"] == pytest.approx(v_true / 2, rel=0.02)
    big = F.Placement.similarity(2.0, np.eye(3), [0.04, 0.06, 0.04])                      # scale about the mesh's own origin
    assert F.volumes(sphere_shape, big, scan, 1.0)["v_mesh_ml"] == pytest.approx(8 * v_true, rel=0.01)


# ---------------------------------------------------------------------------------------------------------------------------------- E0 and E0i are the existing code
@pytest.fixture(scope="module")
def s3e_scene(tmp_path_factory):
    import s3deasy_synth as SY
    return SY, SY.make_scene(tmp_path_factory.mktemp("scene"), picks=[0, 6, 12, 18])


def _sam_start(frame, sam, conv):
    """The affine (A, t) of Frame.sam_to_world for a mesh in the SAM frame (exactly affine in X)."""
    base = frame.sam_to_world(np.zeros((1, 3)), sam, conv)[0]
    A = np.stack([frame.sam_to_world(np.eye(3)[i:i + 1], sam, conv)[0] - base for i in range(3)], 1)
    return F.Placement(A, base)


def test_e0_and_e0i_are_the_existing_code(s3e_scene):
    SY, sc = s3e_scene
    from eval.splat_c_fit import align_one, item_points
    from eval.splat_s3d.s3d_baseline import baseline_row
    from eval.splat_s3d.s3d_common import Frame, Item
    z = np.load(sc["run_dir"] / "lift.npz")
    n = np.array([0.0, 1.0, 0.0])
    P = item_points(z["xyz"], z["lift_label"], 1, n, 0.0)
    vf = sorted(sc["views"].glob("sam__*__f000006.npz"))[0]
    f = Frame(vf.stem.split("__f")[-1], vf, sc["sam"])
    item = Item("s", "apple", 0.0, None, n, 0.0, P)
    row = baseline_row(f, item, "pm")
    s = f.sam("pm")
    shape = F.Shape(np.asarray(s.mesh.vertices), np.asarray(s.mesh.faces))
    start = _sam_start(f, s, row["conv"])
    scan = F.Scan(P, n, 0.0, np.ones((3, 3, 3), bool), F.grid_affine([0, 0, 0], 0.002))
    e0 = F.fit_e0(shape, start, scan)
    Q = trimesh.sample.sample_surface(shape.trimesh, 6000, seed=0)[0]
    assert np.allclose(e0.placement.apply(Q).mean(0), start.apply(Q).mean(0), atol=1e-12)                                 # E0 scales about the mean of the samples: that point stays
    assert e0.info["s_ext"] == pytest.approx(row["ext_scale_rel"], rel=1e-12)                                # the number of the midterm's extent step (to the rounding of the reconstructed affine)
    assert e0.info["v_ext_ml"] == pytest.approx(row["extent_matched"], rel=1e-9)                              # S_ext of docs/S3D_EASY.md for this view
    for k_mine, k_row in (("hP", "lidar_h_cm"), ("LP", "lidar_len_cm"), ("hM", "mesh_h_cm"), ("LM", "mesh_len_cm")):
        assert e0.info[k_mine] * 100 == pytest.approx(row[k_row], rel=1e-9)
    # E0i = align_one's rigid ICP after the extent scale
    d = dict(np.load(vf, allow_pickle=True))
    d["plane_n"], d["plane_d"] = n, 0.0
    vf2 = vf.parent.parent / "views_with_plane" / vf.name
    vf2.parent.mkdir(exist_ok=True)
    np.savez(vf2, **d)
    ao = align_one(vf2, sc["sam"], {"B": dict(xyz=z["xyz"], lab=z["lift_label"], caps=[], row={})}, "apple", "s", 1)["B"]
    e0i = F.fit_e0i(shape, start, scan)
    assert ao["ext_scale"] == pytest.approx(e0.info["s_ext"], rel=1e-12)
    assert ao["resid_mm"] == pytest.approx(e0i.info["resid_mm"], rel=1e-9, abs=1e-9)
    assert np.median(cKDTree(e0i.placement.apply(Q)).query(P)[0]) * 1e3 == pytest.approx(e0i.info["resid_mm"], rel=1e-6, abs=1e-6)       # the composed placement reproduces the ICP's aligned samples


# ---------------------------------------------------------------------------------------------------------------------------------- recovery, support, invariance, determinism
def test_r1_recovers_a_known_transform(box_fit, box_shape):
    sc, scan, T_true, start, res = box_fit
    s_true = T_true.scale
    assert res.placement.scale == pytest.approx(s_true, rel=0.03)
    v = F.volumes(box_shape, res.placement, scan, v_base_ml=0.0)
    assert v["v_mesh_ml"] == pytest.approx(sc["volume"] * 1e6, rel=0.04)
    c_fit = res.placement.apply(box_shape.c[None])[0]
    assert np.linalg.norm(c_fit - (T_true.apply(box_shape.c[None])[0])) < 0.004
    assert res.res_med_mm < 1.0 and res.frac_out < 0.05
    assert res.objective == pytest.approx(res.j_seen + F.LAMBDA_FREE * res.j_free, rel=1e-12, abs=1e-18) and res.j_sil == 0.0 and res.j_prior == 0.0        # R1: no silhouette, no prior
    # the start was 20 % too big, turned by about 20 degrees and shifted by 1.4 cm: the fit moved it
    assert abs(start.scale / s_true - 1) > 0.15


def test_support_the_lowest_point_rests_on_the_plane(box_fit, box_shape):
    sc, scan, T_true, start, res = box_fit
    for pl in [res.placement] + [a.placement for a in res.alts.values()]:
        h = box_shape.verts @ pl.A.T @ N_UP + pl.t[1]
        assert h.min() == pytest.approx(0.0, abs=2e-4)                                                       # the hull vertices include the lowest vertex up to the mesh's own faces
    sc2 = exact_box_scene()
    scan2 = F.Scan(sc2["P"], N_UP, 0.0, sc2["C"], sc2["aff"], sigma=0.0005)
    r2 = F.fit_r(box_shape, start, scan2, mode="r2", sigma=0.0005, scale_starts=(1.0,), turn_starts_deg=(0,), extra_starts=[res.placement])
    assert (box_shape.verts @ r2.placement.A.T @ N_UP + r2.placement.t[1]).min() == pytest.approx(0.0, abs=2e-4)
    assert r2.objective <= res.objective + 1e-9                                                              # R2 nests R1 when R1's solution is one of its starts


def test_result_is_invariant_to_the_shapes_units_and_frame(box_fit, box_shape):
    sc, scan, T_true, start, res = box_fit
    V, Fc = box_mesh()
    R = Rot.from_rotvec([0.7, -0.4, 1.1]).as_matrix()
    s_o, t_o = 37.0, np.array([5.0, -2.0, 9.0])
    V2 = s_o * (V @ R.T) + t_o
    sh2 = F.Shape(V2, Fc)
    A2 = start.A @ R.T / s_o                                                                                  # same world placement of the same surface
    start2 = F.Placement(A2, start.t - A2 @ t_o)
    assert np.allclose(start2.apply(V2), start.apply(V), atol=1e-12)
    res2 = F.fit_r(sh2, start2, scan, mode="r1", sigma=0.0005)
    w1, w2 = res.placement.apply(V), res2.placement.apply(V2)
    assert abs(w1.mean(0) - w2.mean(0)).max() < 0.001
    v1 = F.volumes(box_shape, res.placement, scan, 0.0)["v_mesh_ml"]
    v2 = F.volumes(sh2, res2.placement, scan, 0.0)["v_mesh_ml"]
    assert v2 == pytest.approx(v1, rel=0.02)


def test_determinism_same_inputs_same_bits(box_fit, box_shape):
    sc, scan, T_true, start, res = box_fit
    scan2 = F.Scan(sc["P"], N_UP, 0.0, sc["C"], sc["aff"], sigma=0.0005)
    r2 = F.fit_r(box_shape, start, scan2, mode="r1", sigma=0.0005)
    assert np.array_equal(r2.placement.A, res.placement.A) and np.array_equal(r2.placement.t, res.placement.t) and r2.objective == res.objective and r2.start == res.start
    s1, s2 = F.Shape(*box_mesh()), F.Shape(*box_mesh())
    assert np.array_equal(s1.phi, s2.phi) and np.array_equal(s1.surf, s2.surf)


def test_free_space_stops_the_scale_from_growing(sphere_shape):
    """Observed points on a tiny side patch only (3 degrees around the equator, 12 points of 1 mm noise: neither the radius nor the normal of the patch is measurable, and the plane contact does not pin
    the radius through the top).  Started at 1.25 x the true radius the fit must come back to the carve's boundary (the sphere plus a 4 mm margin); without the free-space term it stays near the start."""
    r = 0.03
    rs = np.random.RandomState(0)
    c = np.array([0.0, r, 0.0])
    th = np.arccos(1 - rs.uniform(0, 1 - np.cos(np.radians(3)), 12))
    ph = rs.uniform(0, 2 * np.pi, 12)
    d = np.stack([np.cos(th), np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph)], 1)               # a cap around +x
    P = c + r * d + rs.normal(0, 0.001, (12, 3))
    vox = 0.002
    lo = np.array([-0.06, 0.0, -0.06])
    n = np.array([60, 40, 60])
    X = (np.stack(np.meshgrid(*[np.arange(k) for k in n], indexing="ij"), -1) + 0.5) * vox + lo
    C = np.linalg.norm(X - c, axis=-1) <= r + 0.004
    scan = F.Scan(P, N_UP, 0.0, C, F.grid_affine(lo + 0.5 * vox, vox), sigma=0.001)
    start = F.Placement.similarity(1.25, np.eye(3), c)
    res = F.fit_r(sphere_shape, start, scan, mode="r1", sigma=0.001)
    assert res.placement.scale < 1.0 + 0.004 / 0.03 + 0.08 and res.frac_out < 0.1               # held by the free space: at most the margin (and the tolerance) beyond the true radius
    r0 = F.fit_r(sphere_shape, start, scan, mode="r1", sigma=0.001, lam=0.0)
    assert r0.placement.scale > 1.15 and r0.placement.scale > res.placement.scale + 0.03        # the term is what holds it


def _sphere_scene_with_outliers(frac=0.1):
    r = 0.03
    rs = np.random.RandomState(1)
    c = np.array([0.0, r, 0.0])
    d = rs.normal(size=(3000, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    P = c + r * d + rs.normal(0, 0.0005, (3000, 3))
    P = P[P[:, 1] > 0.002]
    out = rs.uniform(-0.1, 0.1, (int(frac * len(P)), 3)) + c                                                   # gross outliers
    out[:, 1] = np.abs(out[:, 1])
    vox = 0.002
    lo = np.array([-0.08, 0.0, -0.08])
    X = (np.stack(np.meshgrid(*[np.arange(k) for k in (80, 40, 80)], indexing="ij"), -1) + 0.5) * vox + lo
    C = np.linalg.norm(X - c, axis=-1) <= r + 0.004
    return F.Scan(np.vstack([P, out]), N_UP, 0.0, C, F.grid_affine(lo + 0.5 * vox, vox), sigma=0.0005), c


def test_trim_drops_the_worst_fraction(sphere_shape):
    """The seen term at the true placement with 10 % gross outliers: the trim of 15 % removes them (the Huber loss is switched off here), without the trim they dominate."""
    scan, c = _sphere_scene_with_outliers(0.10)
    A, t = sphere_shape.canonical(F.Placement.similarity(1.0, np.eye(3), c))
    t = np.array([c[0], -float(((sphere_shape.hull @ A.T) @ N_UP).min()), c[2]])
    J = {}
    for trim in (0.0, 0.15):
        p = F._Problem(sphere_shape, scan, n_obs=1500, n_surf=50, sigma=0.0005, mode="r1", huber_k=1e6, lam=1.0, trim=trim)
        J[trim] = p.objective(A, t)[1]
    assert J[0.15] < 0.2 * J[0.0]
    p = F._Problem(sphere_shape, scan, n_obs=1500, n_surf=50, sigma=0.0005, mode="r1", huber_k=1e6, lam=1.0, trim=0.15)
    ar = np.abs(p.seen_r(A, t, p.Pobs))
    assert J[0.15] == pytest.approx(np.sort(ar)[: int(round(0.85 * len(ar)))].__pow__(2).mean(), rel=1e-9)      # the mean square of the best 85 %


def test_huber_downweights_gross_outliers(sphere_shape):
    scan, c = _sphere_scene_with_outliers(0.10)
    res = F.fit_r(sphere_shape, F.Placement.similarity(1.1, np.eye(3), c), scan, mode="r1", sigma=0.0005, trim=0.0)                      # no trim: only the Huber loss protects the fit
    assert res.placement.scale == pytest.approx(1.0, abs=0.05)
    bad = F.fit_r(sphere_shape, F.Placement.similarity(1.1, np.eye(3), c), scan, mode="r1", sigma=0.0005, trim=0.0, huber_k=1e6)
    assert abs(bad.placement.scale - 1.0) > 0.05


def test_free_space_residual_is_zero_on_the_carves_own_boundary_and_grows_outside(sphere_shape):
    r, c, vox = 0.03, np.array([0.04, 0.03, 0.04]), 0.002
    X = np.stack(np.meshgrid(*[np.arange(60)] * 3, indexing="ij"), -1) * vox
    C = np.linalg.norm(X - c, axis=-1) <= r                                                                    # a voxelised sphere: the surface sits on the boundary of the survivors
    scan = F.Scan(np.array([[0.04, 0.06, 0.04]] * 60), N_UP, 0.0, C, F.grid_affine([0, 0, 0], vox), sigma=0.001)
    p = F._Problem(sphere_shape, scan, n_obs=50, n_surf=1500, sigma=0.001, mode="r1", huber_k=2.0, lam=1.0, trim=0.15)
    e2 = []
    for f in (1.0, 1.06, 1.1):
        A, t = sphere_shape.canonical(F.Placement.similarity(f, np.eye(3), c))
        e2.append(float((p.free_e(A, t) ** 2).mean()))
    J, js, jf, jsil, jp = p.objective(A, t)                                                                    # the last placement protrudes: the free-space term is part of the objective
    assert jf == pytest.approx(e2[2], rel=1e-12) and jf > 1e-6 and J == pytest.approx(js + F.LAMBDA_FREE * jf, rel=1e-12) and jsil == 0.0 and jp == 0.0
    assert e2[0] < 1e-12 and 2e-7 < e2[1] < 1e-6 and 1.5e-6 < e2[2] < 5e-6                                     # half a voxel and the tolerance (the noise floor) are inside the zero zone


def test_silhouette_residual_is_the_signed_tangency_distance(sphere_shape):
    c, Ks, Ts, masks = sphere_frames(0.03)
    sil = F.make_silhouette(masks, Ks, Ts, rays_per_frame=40)
    scan = F.Scan(np.zeros((60, 3)) + [0, 0.05, 0], N_UP, 0.0, np.ones((3, 3, 3), bool), F.grid_affine([0, 0, 0], 0.002), sigma=0.001)
    p = F._Problem(sphere_shape, scan, n_obs=50, n_surf=50, sigma=0.001, mode="r1", huber_k=2.0, lam=1.0, trim=0.15, sil=sil)
    mean = {}
    for f in (0.9, 1.0, 1.1):
        A, t = sphere_shape.canonical(F.Placement.similarity(f, np.eye(3), c))
        hmin = float(((sphere_shape.hull @ A.T) @ N_UP).min())
        t = np.array([c[0], -hmin, c[2]])                                                                       # resting on the plane
        mean[f] = float(p.sil_r(A, t).mean())
    assert abs(mean[1.0]) < 1e-4 and mean[0.9] == pytest.approx(0.003, abs=5e-4) and mean[1.1] == pytest.approx(-0.003, abs=5e-4)


def test_scale_guard_holds_the_scale_around_the_start(sphere_shape):
    scan, c = _sphere_scene_with_outliers(0.0)
    start = F.Placement.similarity(1.3, np.eye(3), c)
    free = F.fit_r(sphere_shape, start, scan, mode="r1", sigma=0.0005)
    guarded = F.fit_r(sphere_shape, start, scan, mode="r1", sigma=0.0005, guard=(0.9, 1.1))
    assert free.placement.scale == pytest.approx(1.0, abs=0.06)
    assert 1.3 * 0.9 - 1e-6 <= guarded.placement.scale <= 1.3 * 1.1 + 1e-6                                       # the truth (0.77 x the start) is outside the guard: the fit stops at its edge


# ---------------------------------------------------------------------------------------------------------------------------------- the silhouette, the decomposition, the fallback
def test_decompose_recovers_scale_stretch_and_rotation():
    R = Rot.from_rotvec([0.3, 0.2, -0.5]).as_matrix()
    A = (np.eye(3) + (1.3 - 1.0) * np.outer(N_UP, N_UP)) @ (0.7 * R)
    s, kap, R2 = F._decompose(A, N_UP)
    assert s == pytest.approx(0.7) and kap == pytest.approx(1.3) and np.allclose(R2, R, atol=1e-9)
    s, kap, R2 = F._decompose(0.7 * R, N_UP)
    assert s == pytest.approx(0.7) and kap == pytest.approx(1.0) and np.allclose(R2, R, atol=1e-9)


def sphere_frames(r=0.03, n=6, elev=1.0):
    c = np.array([0.0, r, 0.0])
    K = np.array([[400.0, 0, 240.0], [0, 400.0, 180.0], [0, 0, 1.0]])
    Ts, masks = [], []
    uu, vv = np.meshgrid(np.arange(480), np.arange(360))
    for az in np.linspace(0, 2 * np.pi, n, endpoint=False):
        pos = c + 0.45 * np.array([np.cos(az) * np.cos(elev), np.sin(elev), np.sin(az) * np.cos(elev)])
        fwd = (c - pos) / np.linalg.norm(c - pos)
        right = np.cross(fwd, [0, 1.0, 0])
        right /= np.linalg.norm(right)
        T = np.eye(4)
        T[:3, 0], T[:3, 1], T[:3, 2], T[:3, 3] = right, np.cross(fwd, right), fwd, pos
        D = (np.stack([(uu - 240.0) / 400.0, (vv - 180.0) / 400.0, np.ones(uu.shape)], -1) @ T[:3, :3].T)
        D /= np.linalg.norm(D, axis=-1, keepdims=True)
        masks.append(np.linalg.norm(np.cross(c - pos, D), axis=-1) < r)                                        # the ray passes within r of the centre: it hits the sphere
        Ts.append(T)
    return c, [K] * n, Ts, masks


def test_silhouette_rays_are_tangent_to_a_sphere():
    r = 0.03
    c, Ks, Ts, masks = sphere_frames(r)
    sil = F.make_silhouette(masks, Ks, Ts, rays_per_frame=60)
    d = np.linalg.norm(np.cross(c - sil.o, sil.d), axis=1) - r
    assert len(sil) == 360 and abs(d.mean()) < 3e-4 and np.abs(d).max() < 2.5e-3
    assert len(sil.frames) == 6 and sil.frames[0][0].shape == (180, 240) and len(sil.sub(2).frames) == len(sil.frames) and len(sil.sub(2)) == 180


def test_silhouette_agreement_s_sil(sphere_shape):
    r = 0.03
    c, Ks, Ts, masks = sphere_frames(r)
    sil = F.make_silhouette(masks, Ks, Ts)
    true = F.Placement.similarity(1.0, np.eye(3), c)
    assert F.silhouette_iou(sphere_shape, true, sil) > 0.93                                                    # the true sphere at the true place, up to the 2.3 mm pixels of the reduced mask
    small = F.Placement.similarity(0.7, np.eye(3), c)
    assert F.silhouette_iou(sphere_shape, small, sil) == pytest.approx(0.49, abs=0.08)                           # area ratio 0.7^2
    moved = F.Placement.similarity(1.0, np.eye(3), c + np.array([0.03, 0.0, 0.0]))
    assert F.silhouette_iou(sphere_shape, moved, sil) < 0.7
    assert np.isnan(F.silhouette_iou(sphere_shape, true, None))


def test_v_sil_is_the_volume_of_the_shape_in_the_second_grid(sphere_shape):
    scan, _ = make_volume_scan()
    pl = F.Placement.similarity(1.0, np.eye(3), [0.04, 0.05, 0.04])
    v_true = 4 / 3 * np.pi * 0.03 ** 3 * 1e6
    Fall = np.ones((60, 50, 60), bool)                                                                       # all of space above the plane (its own pitch, its own origin)
    aff = F.grid_affine([0.0, 0.0, 0.0], 0.002)
    v = F.volumes(sphere_shape, pl, scan, 1.0, f_grid=(Fall, aff))
    assert v["v_sil_ml"] == pytest.approx(v["v_mesh_ml"], rel=0.02) and v["v_sil_ml"] == pytest.approx(v_true, rel=0.03)
    Fall2 = np.ones((100, 80, 100), bool)
    assert F.volumes(sphere_shape, pl, scan, 1.0, f_grid=(Fall2, F.grid_affine([-0.02, 0.0, -0.02], 0.0015)))["v_sil_ml"] == pytest.approx(v_true, rel=0.02)
    Fhalf = Fall.copy()
    Fhalf[:21] = False                                                                                         # x < 0.041 (a voxel face): the left half of a sphere centred there is outside F
    pl_h = F.Placement.similarity(1.0, np.eye(3), [0.041, 0.05, 0.04])
    assert F.volumes(sphere_shape, pl_h, scan, 1.0, f_grid=(Fhalf, aff))["v_sil_ml"] == pytest.approx(v_true / 2, rel=0.03)
    assert F.volumes(sphere_shape, pl, scan, 1.0, f_grid=(np.zeros_like(Fall), aff))["v_sil_ml"] == 0.0
    assert "v_sil_ml" not in F.volumes(sphere_shape, pl, scan, 1.0)


def test_do_no_harm_rule():
    assert F.do_no_harm(F.DNH_MAX_RES_MM + 0.01, 0.0) and F.do_no_harm(0.5, F.DNH_MAX_OUT + 0.01) and F.do_no_harm(float("nan"), 0.0)
    assert not F.do_no_harm(F.DNH_MAX_RES_MM, F.DNH_MAX_OUT) and not F.do_no_harm(1.0, 0.01)
    assert F.do_no_harm(3.0, 0.0, max_res_mm=2.0) and not F.do_no_harm(3.0, 0.0, max_res_mm=5.0)
    # S_sil is the third condition of the frozen rule (3.7 item 5, section 5): below DNH_MIN_S_SIL falls back, at it or above does not, nan is no evidence, None is the two-condition rule
    assert (F.DNH_MAX_RES_MM, F.DNH_MAX_OUT, F.DNH_MIN_S_SIL) == (3.0, 0.15, 0.95)
    assert F.do_no_harm(1.0, 0.01, s_sil=F.DNH_MIN_S_SIL - 0.01) and not F.do_no_harm(1.0, 0.01, s_sil=F.DNH_MIN_S_SIL) and not F.do_no_harm(1.0, 0.01, s_sil=0.99)
    assert not F.do_no_harm(1.0, 0.01, s_sil=float("nan")) and not F.do_no_harm(1.0, 0.01) and F.do_no_harm(1.0, 0.01, s_sil=0.9, min_s_sil=0.95) and not F.do_no_harm(1.0, 0.01, s_sil=0.9, min_s_sil=0.8)
    assert F.do_no_harm(F.DNH_MAX_RES_MM + 0.01, 0.0, s_sil=0.99) and F.do_no_harm(float("nan"), 0.0, s_sil=0.99)       # the other two conditions still fire when S_sil is fine


# ---------------------------------------------------------------------------------------------------------------------------------- the leak property
def test_the_fits_take_no_truth_and_the_module_reads_no_file():
    forbidden = re.compile(r"truth|gt|true|oracle|ground|v_true|volume_true", re.I)
    for fn in (F.fit_e0, F.fit_e0i, F.fit_r, F.volumes, F.do_no_harm, F.make_silhouette):
        bad = [p for p in inspect.signature(fn).parameters if forbidden.search(p)]
        assert not bad, (fn.__name__, bad)
    for cls in (F.Scan, F.Shape):
        bad = [p for p in inspect.signature(cls.__init__).parameters if forbidden.search(p)]
        assert not bad, (cls.__name__, bad)
    src = Path(F.__file__).read_text()
    code = re.sub(r'""".*?"""', "", src, flags=re.S)
    assert "s3dfit_synth" not in code and "np.load(" not in code and "open(" not in code and "json" not in code and "pickle" not in code and "read_text" not in code
    assert [m for m in re.findall(r"^(?:from|import) (\S+)", code, flags=re.M) if m.split(".")[0] not in ("__future__", "time", "dataclasses", "numpy", "scipy", "eval")] == []


# ---------------------------------------------------------------------------------------------------------------------------------- the methods document's table of constants is the module's
def _split_top(text, seps):
    out, depth, cur = [], 0, ""
    i = 0
    while i < len(text):
        ch = text[i]
        depth += ch == "("
        depth -= ch == ")"
        hit = next((sp for sp in seps if depth == 0 and text.startswith(sp, i)), None)
        if hit:
            out.append(cur)
            cur, i = "", i + len(hit)
            continue
        cur += ch
        i += 1
    return out + [cur]


def test_the_constants_table_of_the_methods_document_equals_the_module():
    doc = (Path(__file__).resolve().parents[2] / "docs" / "S3D_FIT_METHODS.md").read_text()
    n_checked = 0
    for line in doc.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not line.startswith("| `") or len(cells) < 3:
            continue
        names = re.findall(r"`(\w+)`", cells[0])
        if not names or not all(hasattr(F, nm) for nm in names):
            continue
        val = re.sub(r"\(provisional\)", "", cells[1]).replace("^", "**").strip()
        toks = [t.strip() for t in _split_top(val, [" / ", ", "]) if t.strip()]
        if len(toks) != len(names):
            toks = [val]
        assert len(toks) == len(names), (names, toks)
        for nm, tk in zip(names, toks):
            assert getattr(F, nm) == pytest.approx(eval(tk), rel=1e-12) if not isinstance(getattr(F, nm), tuple) else tuple(getattr(F, nm)) == tuple(eval(tk)), (nm, tk, getattr(F, nm))
            n_checked += 1
    assert n_checked >= 28
