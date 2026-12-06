"""Tests of eval.s3dfit_ceil (docs/S3D_FIT.md 0.12): the shapes, the three compositions on a case computed by hand, the identities of 0.9 (3), the IoU and the oracle alignment on a non-symmetric shape (a known
similarity and a known vertical stretch are recovered), the Chamfer distance, the extent diagnostics against `extent_scale_rel`, the azimuth gap.  Analytic shapes only; no scan."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import s3deasy_fit as F  # noqa: E402
from eval import s3dfit_ceil as C  # noqa: E402

VOX = 0.002


# ---------------------------------------------------------------------------------------------------------------- the shapes
def test_solid_volume_lookup_and_placement():
    box = C.Solid(np.ones((10, 10, 10)), c0=(0.0, 0.0, 0.0), pitch=0.001, order=0)          # voxel centres 0 .. 9 mm: covers [-0.5, 9.5] mm
    assert box.volume_ml() == pytest.approx(1.0)
    assert box.occ(np.array([[0.004, 0.004, 0.004], [0.02, 0.0, 0.0], [0.0094, 0.0, 0.0], [0.0096, 0.0, 0.0]])).tolist() == [1.0, 0.0, 1.0, 0.0]
    big = box.placed(2.0 * np.eye(3), np.array([0.1, 0.0, 0.0]))                              # scaled by 2 then moved 0.1 m in x
    assert big.volume_ml() == pytest.approx(8.0)
    assert big.occ(np.array([[0.108, 0.008, 0.008], [0.0, 0.0, 0.0]])).tolist() == [1.0, 0.0]
    soft = C.Solid(np.ones((10, 10, 10)), c0=(0.0, 0.0, 0.0), pitch=0.001, order=1)           # trilinear: the half-voxel edge is a half
    assert soft.occ(np.array([[0.0095, 0.004, 0.004], [0.004, 0.004, 0.004]])).tolist() == pytest.approx([0.5, 1.0])


def test_mesh_volume_above_the_plane_by_hand():
    # a 10 x 10 x 10 mm box, voxel centres y = -3.5 .. 5.5 mm: the plane y = 0 is a voxel boundary -> 6 layers of 100 voxels above it = 0.6 mL
    box = C.Solid(np.ones((10, 10, 10)), c0=(0.0, -0.0035, 0.0), pitch=0.001, order=0)
    n = np.array([0.0, 1.0, 0.0])
    assert box.mesh_ml(n, 0.0) == pytest.approx(0.6, abs=1e-9)
    assert box.mesh_ml(n, 0.01) == pytest.approx(1.0, abs=1e-9)                               # plane far below: everything
    assert box.mesh_ml(n, -0.01) == pytest.approx(0.0, abs=1e-9)                              # plane far above: nothing
    assert box.placed(2.0 * np.eye(3), np.zeros(3)).mesh_ml(n, 0.0) == pytest.approx(4.8, abs=1e-9)   # scaled by 2: 8 x 0.6 (the plane y = 0 is still a boundary)


# ---------------------------------------------------------------------------------------------------------------- the compositions, by hand
def hand_cap(nu=4, nv=4, nh=5):
    ii, jj = np.meshgrid(np.arange(nu), np.arange(nv), indexing="ij")
    ii, jj = ii.ravel(), jj.ravel()
    cand = np.ones((len(ii), nh), bool)
    return {"id": 1, "ii": ii.astype(np.int32), "jj": jj.astype(np.int32), "nh": nh, "uv0": np.zeros(2), "vox": VOX, "keep": np.ones(int(cand.sum()), bool), "cand": cand,
            "u": np.array([1.0, 0.0, 0.0]), "v": np.array([0.0, 0.0, 1.0]), "n": np.array([0.0, 1.0, 0.0]), "d": 0.0, "floor_big": None, "m": 20, "shape": (nu, nv)}


P_OBS = np.array([[0.0013, 0.001, 0.001]])                                                  # near the voxel (i, j, k) = (0, 0, 0) (centre (1, 1, 1) mm)
V_CARVE, HID = 100.0, 5.0


def half_space(xmax=0.004):
    """M = {x < xmax} (every y, z of the capture): a binary box on a 2 mm grid whose edge x = 0.004 separates the voxel columns i <= 1 (all 27 sub-points inside) from i >= 2 (all outside)."""
    return C.Solid(np.ones((12, 26, 26)), c0=(-0.019, -0.019, -0.019), pitch=0.002, order=0)


def test_survivors_and_compositions_of_a_half_space_by_hand():
    s = C.Survivors(hand_cap(), P_OBS)
    assert len(s.x) == 80 and s.surv_ml == pytest.approx(80 * 8e-3)                          # 4 x 4 columns x 5 layers of (2 mm)^3 = 0.64 mL
    # voxels within 4 mm of the observed point (centre distance): 9 of the 80 (4 in column i = 0, 4 in i = 1, 1 in i = 2) -> 71 far voxels
    assert int(s.far.sum()) == 71 and s.far_ml == pytest.approx(71 * 8e-3)
    r = C.compositions(s, half_space(), V_CARVE, HID, np.array([0.0, 1.0, 0.0]), 0.0)
    assert r["V_tight"] == pytest.approx(0.32)                                               # the 40 voxels of columns i = 0, 1
    assert r["X_raw_ml"] == pytest.approx(39 * 8e-3)                                         # outside M (i = 2, 3: 40 voxels) and farther than 4 mm: 40 - 1
    assert r["X_ml"] == pytest.approx(0.312)                                                 # below the clip 0.5 x 0.64 = 0.32
    assert r["V_close"] == pytest.approx(V_CARVE + HID - 0.312) and r["V_close_unclipped"] == pytest.approx(V_CARVE + HID - 0.312)
    assert r["V_tight_shell"] == pytest.approx(0.32 + (V_CARVE + HID - 0.64))
    # brute force with explicit loops, no shared helper
    far_out = 0
    for i in range(4):
        for j in range(4):
            for k in range(5):
                c = np.array([(i + .5) * VOX, (k + .5) * VOX, (j + .5) * VOX])
                if np.linalg.norm(c - P_OBS[0]) > 0.004 and i >= 2:
                    far_out += 1
    assert far_out == 39


def test_identities_all_space_and_empty_and_the_clip():
    s = C.Survivors(hand_cap(), P_OBS)
    n = np.array([0.0, 1.0, 0.0])
    a = C.compositions(s, C.AllSpace(), V_CARVE, HID, n, 0.0)
    assert a["V_close"] == V_CARVE + HID and a["V_close_unclipped"] == V_CARVE + HID and a["X_ml"] == 0.0     # I1: M = all of space
    assert a["V_tight"] == pytest.approx(s.surv_ml) and a["V_mesh"] is None
    e = C.compositions(s, C.Empty(), V_CARVE, HID, n, 0.0)
    assert e["V_close_unclipped"] == pytest.approx(V_CARVE + HID - 71 * 8e-3)                                  # I2: M empty, unclipped: minus the survivors farther than 4 mm from P
    assert e["X_raw_ml"] == pytest.approx(0.568) and e["X_ml"] == pytest.approx(0.32)                           # the clip binds: 0.5 x 0.64
    assert e["V_close"] == pytest.approx(V_CARVE + HID - 0.32) and e["V_tight"] == 0.0 and e["V_mesh"] == 0.0


def test_a_survivor_voxel_cut_by_the_shape_counts_by_its_fraction():
    s = C.Survivors(hand_cap(), np.zeros((0, 3)))                                              # no observed point: every survivor is far
    sol = C.Solid(np.ones((12, 26, 26)), c0=(-0.019, -0.019, -0.019), pitch=0.002, order=0).placed(np.eye(3), np.array([0.0012, 0.0, 0.0]))   # the half space moved 1.2 mm: edge at x = 0.0052
    m = s.membership(sol)
    cut = [mm for x, mm in zip(s.x, m) if abs(x[0] - 0.005) < 1e-9]                            # the voxels of column i = 2 (centre 5 mm): the sub-point columns at x = 0.00433 and 0.005 are inside, 0.00567 is outside
    assert len(cut) == 20 and all(abs(c - 2 / 3) < 1e-12 for c in cut)


# ---------------------------------------------------------------------------------------------------------------- IoU, Chamfer, the oracle alignment
def inside_L(q):
    q = np.asarray(q)
    b1 = (q[:, 0] > 0) & (q[:, 0] < 0.040) & (q[:, 1] > 0) & (q[:, 1] < 0.020) & (q[:, 2] > 0) & (q[:, 2] < 0.020)
    b2 = (q[:, 0] > 0) & (q[:, 0] < 0.020) & (q[:, 1] > 0) & (q[:, 1] < 0.020) & (q[:, 2] > 0) & (q[:, 2] < 0.045)
    return b1 | b2


BOXES = (((0.0, 0.0, 0.0), (0.040, 0.020, 0.020)), ((0.0, 0.0, 0.0), (0.020, 0.020, 0.045)))


def strictly_in(p, box):
    lo, hi = np.array(box[0]), np.array(box[1])
    return ((p > lo + 1e-9) & (p < hi - 1e-9)).all(1)


def surf_L(n, seed):
    """Random points on the faces of the two boxes of the L that are not strictly inside the other box: points of the union's surface."""
    rng = np.random.default_rng(seed)
    pts = []
    for bi, (lo, hi) in enumerate(BOXES):
        lo, hi = np.array(lo), np.array(hi)
        p = rng.uniform(lo, hi, (n, 3))
        ax = rng.integers(0, 3, n)
        p[np.arange(n), ax] = np.where(rng.integers(0, 2, n) == 1, hi[ax], lo[ax])
        pts.append(p[~strictly_in(p, BOXES[1 - bi])])
    p = np.vstack(pts)
    return p[rng.permutation(len(p))[:n]]


def mesh_solid_L(pitch=0.001):
    c0 = np.array([-0.00325, -0.00325, -0.00325])                                              # lattice centres at 0.25 mm + k mm: no centre exactly on a face of the L
    shp = (47, 27, 52)
    g = np.stack(np.meshgrid(*[c0[a] + np.arange(shp[a]) * pitch for a in range(3)], indexing="ij"), -1).reshape(-1, 3)
    Fm = inside_L(g).reshape(shp).astype(np.float32)
    w = Fm.astype(float)
    cen = (g * w.reshape(-1, 1)).sum(0) / w.sum()
    return {"F": Fm, "c0": c0, "pitch": pitch, "vol_local_m3": float(w.sum()) * pitch ** 3, "centroid": cen, "Qloc": surf_L(6000, 1), "Qchamfer": surf_L(8000, 2)}


def true_from(sol: dict, A, b, pitch=0.001, seed=0):
    """The true solid = the L carried by x = A x_l + b, centre-sampled on a pitch grid; its surface samples = the carried surface samples."""
    corners = np.array([[x, y, z] for x in (0, 0.04) for y in (0, 0.02) for z in (0, 0.045)]) @ A.T + b
    lo, hi = corners.min(0) - 0.004, corners.max(0) + 0.004
    axes = [np.arange(lo[a], hi[a], pitch) + 0.5 * pitch for a in range(3)]
    g = np.stack(np.meshgrid(*axes, indexing="ij"), -1).reshape(-1, 3)
    occ = inside_L((g - b) @ np.linalg.inv(A).T)
    pts = g[occ]
    rng = np.random.default_rng(0)
    return {"pts_search": pts[rng.choice(len(pts), min(len(pts), 30000), replace=False)], "pts_final": pts, "v_true_m3": float(occ.sum()) * pitch ** 3,
            "surf_icp": surf_L(9000, 3) @ A.T + b, "surf_chamfer": surf_L(9000, 4) @ A.T + b}


R_STAR = Rotation.from_rotvec([0.3, -0.5, 0.4]).as_matrix()
S_STAR = 1.15
B_STAR = np.array([0.02, 0.05, -0.01])


def test_iou_of_identical_shifted_and_disjoint_solids():
    sol = mesh_solid_L()
    tgt = true_from(sol, np.eye(3), np.zeros(3))
    ev = C.IoU(tgt["pts_search"], tgt["v_true_m3"], sol["F"], sol["c0"], sol["pitch"], sol["vol_local_m3"])
    assert ev(np.eye(3), np.zeros(3)) == pytest.approx(1.0, abs=0.02)
    shifted = ev(np.eye(3), np.array([0.004, 0.0, 0.0]))
    assert 0.55 < shifted < 0.9                                                                # a 4 mm shift of a 20 mm slab
    assert ev(np.eye(3), np.array([0.5, 0.0, 0.0])) == 0.0
    assert ev(2.0 * np.eye(3), np.zeros(3)) < 0.2                                              # eight times the volume: the overlap cannot exceed 1/8


def test_chamfer_of_identical_and_shifted_samples():
    p = surf_L(5000, 7)
    assert C.chamfer_mm(p, p) == 0.0
    assert C.chamfer_mm(p[:100], p) > 0.1 and C.chamfer_mm(p[:100], p) == pytest.approx(C.chamfer_mm(p, p[:100]))        # symmetric: a subset of a surface is not at distance 0 from it
    d = C.chamfer_mm(p + [0.001, 0.0, 0.0], p)
    assert 0.2 < d <= 1.0                                                                      # a 1 mm shift: nearest-neighbour distances of a surface are at most the shift


def test_alignment_recovers_a_known_similarity_of_a_non_symmetric_shape():
    sol = mesh_solid_L()
    A_true = S_STAR * R_STAR
    tgt = true_from(sol, A_true, B_STAR)
    # starts: one far wrong (180 degrees about the vertical, 0.8 x scale), one near (20 degrees off, 0.9 x scale, 6 mm off)
    far = (0.8 * Rotation.from_rotvec([0, np.pi, 0]).as_matrix() @ A_true, B_STAR + np.array([0.01, -0.01, 0.0]))
    near = (0.9 * Rotation.from_rotvec([0.2, 0.2, 0.1]).as_matrix() @ A_true, B_STAR + np.array([0.004, 0.003, -0.003]))
    res = C.align_oracle(sol, tgt, [("far", *far), ("near", *near)], n_icp=30, n_top=2, maxfev=500, with8=False)
    A = np.array(res["A"])
    assert abs(abs(np.linalg.det(A)) ** (1 / 3) / S_STAR - 1) < 0.005                         # the scale within 0.5 %
    assert np.degrees(np.arccos(np.clip((np.trace(A.T @ (S_STAR * R_STAR) / S_STAR ** 2) - 1) / 2, -1, 1))) < 2.0
    assert res["iou"] > 0.95 and res["chamfer_mm"] < 1.0
    assert res["vol_ratio"] == pytest.approx(abs(np.linalg.det(A)) * sol["vol_local_m3"] / tgt["v_true_m3"])
    assert len(res["starts"]) == 2 and max(s.get("iou_polished", 0) for s in res["starts"]) == pytest.approx(res["iou_search"])


@pytest.mark.parametrize("scale,rv,shift", [(0.9, [0.1, 0.1, 0.05], [0.004, 0.003, -0.003]), (0.85, [0.15, -0.1, 0.1], [0.006, -0.004, 0.004])])
def test_the_icp_between_the_full_surfaces_alone_recovers_scale_and_pose_from_a_moderate_start(scale, rv, shift):
    sol = mesh_solid_L()
    A_true = S_STAR * R_STAR
    tgt = true_from(sol, A_true, B_STAR)
    A0 = scale * Rotation.from_rotvec(rv).as_matrix() @ A_true
    b0 = B_STAR + np.array(shift)
    A, b = C.sim_icp(sol["Qloc"], tgt["surf_icp"], A0, b0, iters=40)
    assert abs(abs(np.linalg.det(A)) ** (1 / 3) / S_STAR - 1) < 0.02                           # the scale is fitted (the start was 10 to 15 % low)
    ev = C.IoU(tgt["pts_search"], tgt["v_true_m3"], sol["F"], sol["c0"], sol["pitch"], sol["vol_local_m3"])
    assert ev(A0, b0) < 0.5 and ev(A, b) > 0.9


def test_only_the_best_start_by_icp_iou_is_polished_when_one_is_asked_for():
    sol = mesh_solid_L()
    A_true = S_STAR * R_STAR
    tgt = true_from(sol, A_true, B_STAR)
    far = (0.8 * Rotation.from_rotvec([0, np.pi, 0]).as_matrix() @ A_true, B_STAR + np.array([0.01, -0.01, 0.0]))
    near = (0.9 * Rotation.from_rotvec([0.2, 0.2, 0.1]).as_matrix() @ A_true, B_STAR + np.array([0.004, 0.003, -0.003]))
    res = C.align_oracle(sol, tgt, [("far", *far), ("near", *near)], n_icp=30, n_top=1, maxfev=500, with8=False)
    assert res["start"] == "near" and res["iou"] > 0.95
    assert [("iou_polished" in s) for s in res["starts"]] == [False, True]                    # the far start was ICP-scored only


def test_the_eight_parameter_readout_recovers_a_vertical_stretch():
    sol = mesh_solid_L()
    vert = np.array([0.0, 1.0, 0.0])
    K = np.eye(3) + 0.2 * np.outer(vert, vert)                                                # the true shape is 1.2 x taller than a similarity of the mesh can be
    tgt = true_from(sol, K @ (S_STAR * R_STAR), B_STAR)
    start = (0.95 * S_STAR * R_STAR, B_STAR + np.array([0.002, 0.0, 0.0]))
    res = C.align_oracle(sol, tgt, [("s", *start)], n_icp=30, n_top=1, maxfev=600, with8=True)
    assert res["8"]["iou"] > res["iou"] + 0.02                                                 # the 8 parameters fit better
    assert res["8"]["iou"] > 0.9
    assert 1.1 < res["8"]["k"] < 1.3                                                           # k recovered to within 0.1 of the true 1.2 (the similarity part absorbs part of it)


# ---------------------------------------------------------------------------------------------------------------- the extent step, per quantity
def box_surface(lo, hi, n=40000, seed=0):
    rng = np.random.default_rng(seed)
    lo, hi = np.array(lo, float), np.array(hi, float)
    p = rng.uniform(lo, hi, (n, 3))
    ax = rng.integers(0, 3, n)
    p[np.arange(n), ax] = np.where(rng.integers(0, 2, n) == 1, hi[ax], lo[ax])
    return p


def test_extent_diagnostics_match_the_midterm_step_and_report_the_short_axis():
    n, d = np.array([0.0, 1.0, 0.0]), 0.0
    Q = box_surface([-0.05, 0.0, -0.025], [0.05, 0.04, 0.025])                                 # true box: 100 x 40 x 50 mm on the plane
    P = Q[(Q[:, 1] > 0.002) & (Q[:, 0] > -0.03)]                                              # an observed part: the box without its first 20 mm in x
    cams = np.array([[np.cos(a), 0.3, np.sin(a)] for a in np.radians([0, 90, 180])])
    e = C.extent_diag(P, n, d, Q, Pall=P, cam_centres=cams)
    ref = F.extent_scale_rel(P, n, d, Q)
    for k in ("hP", "LP", "hM", "LM", "s_ext"):
        assert e[k] == ref[k]
    assert e["s_ext_cubed"] == pytest.approx(ref["s_ext"] ** 3) and e["r_h"] == pytest.approx(ref["hP"] / ref["hM"]) and e["r_L"] == pytest.approx(ref["LP"] / ref["LM"])
    assert e["LM"] == pytest.approx(0.10, abs=1e-3) and e["WM"] == pytest.approx(0.05, abs=1e-3) and e["hM"] == pytest.approx(0.04, abs=1e-3)
    assert 0.75 < e["r_L"] < 0.90 and 0.9 < e["r_W"] <= 1.05 and e["r_h"] <= 1.0              # the missing 20 mm shows up in the long axis only
    assert e["az_gap_deg"] == pytest.approx(180.0, abs=3.0) and e["n_cams"] == 3              # azimuths 0, 90, 180 degrees (the centre of P is a centimetre off the origin): the gap from 180 round to 360 is the largest
    assert 0.5 < e["cover_2mm"] < 0.7                                                          # the observed part covers the box but its bottom face and its first 20 mm in x (about 44 % of the area)


def test_azimuth_gap():
    u, v = np.array([1.0, 0.0, 0.0]), np.array([0.0, 0.0, 1.0])
    ring = np.array([[np.cos(a), 0, np.sin(a)] for a in np.radians(np.arange(0, 360, 30))])
    assert C.az_gap_deg(ring, np.zeros(2), u, v) == pytest.approx(30.0)
    assert C.az_gap_deg(ring[:6], np.zeros(2), u, v) == pytest.approx(210.0)                  # a half circle of cameras: the gap round the other side
    assert C.az_gap_deg(ring[:1], np.zeros(2), u, v) == 360.0
