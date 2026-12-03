"""splatfuse: pure-numpy checks of the geometry helpers (no GPU, no gsplat)."""
import numpy as np

from eval import splat_core as S
from eval import splat_c_fit as F
from eval import splat_c_iso as I
from eval import splat_c_score as SC
from eval import splat_views as V


def test_look_at_cv_looks_at_target_and_y_is_down():
    T = V.look_at_cv([0.0, 0.4, 0.4], [0.0, 0.0, 0.0])
    z = T[:3, 2]
    assert np.allclose(z, np.array([0, -0.4, -0.4]) / np.linalg.norm([0, 0.4, 0.4]))
    assert T[1, 1] < 0                                 # camera y axis (image down) points down in a y-up world
    assert np.allclose(np.linalg.det(T[:3, :3]), 1.0)  # right-handed
    top = V.orbit_pose([0, 0, 0], 90.0, 0.0, 0.45)
    assert np.allclose(top[:3, 2], [0, -1, 0], atol=1e-6) and np.allclose(top[:3, 3], [0, 0.45, 0], atol=1e-6)


def test_novel_view_sets():
    assert len(V.novel_views([0, 0, 0], "n3")) == 3
    assert len(V.novel_views([0, 0, 0], "n13")) == 13
    assert {v["name"] for v in V.novel_views([0, 0, 0], "n3")} <= {v["name"] for v in V.novel_views([0, 0, 0], "n13")} | {"o45_0", "o45_180"}


def test_split_positions_synthetic_and_real():
    cfg = S.Cfg()
    tr, ho = S.split_positions(24, cfg)
    assert ho == [3, 9, 15, 21] and len(tr) == 20 and not set(tr) & set(ho)
    tr, ho = S.split_positions(48, cfg)
    assert len(tr) == 24 and len(ho) == 4 and not set(tr) & set(ho)
    tr, ho = S.split_positions(292, cfg)
    assert len(tr) == 24 and len(ho) == 4 and not set(tr) & set(ho)


def _box_cap(n=20, nh=20, vox=0.002):
    ii, jj = np.meshgrid(np.arange(n), np.arange(n), indexing="ij")
    ii, jj = ii.ravel().astype(np.int32), jj.ravel().astype(np.int32)
    cand = np.ones((len(ii), nh), bool)
    return {"vox": vox, "u": np.array([1.0, 0, 0]), "v": np.array([0, 0, 1.0]), "n": np.array([0, 1.0, 0]), "d": 0.0, "uv0": np.zeros(2), "m": 20, "floor_big": None,
            "ii": ii, "jj": jj, "nh": nh, "cand": cand, "keep": np.ones(cand.sum(), bool), "shape": (n, n)}


def test_unseen_x_removes_the_cavity_below_the_shape_only():
    cap = _box_cap()
    inside = lambda Q: (Q[:, 1] >= 0.010) & (Q[:, 1] <= 0.040) & (Q[:, 0] >= 0) & (Q[:, 0] <= 0.04) & (Q[:, 2] >= 0) & (Q[:, 2] <= 0.04)     # noqa: E731
    P_top = np.stack(np.meshgrid(np.linspace(0, 0.04, 20), [0.04], np.linspace(0, 0.04, 20)), -1).reshape(-1, 3)
    out = F.unseen_x(cap, inside, P_top)
    # layers 0..3 (centres 1, 3, 5, 7 mm) lie below the first shape layer (k = 5, 11 mm) minus one layer of tolerance
    assert abs(out["x_ml"] - 4 * 400 * (0.002 ** 3) * 1e6) < 1e-6
    assert out["surv_ml"] == 400 * 20 * 8e-9 * 1e6
    # an observed point at the middle of the cavity protects a ball of 4 mm
    P = np.vstack([P_top, [[0.02, 0.004, 0.02]]])
    out2 = F.unseen_x(cap, inside, P)
    assert 0 < out2["x_ml"] < out["x_ml"]
    # no shape column -> nothing is removed
    assert F.unseen_x(cap, lambda Q: np.zeros(len(Q), bool), P_top)["x_ml"] == 0.0


def test_gaussian_labels_and_sam_map():
    rng = np.random.default_rng(0)
    xyz = rng.uniform(0, 0.1, (500, 3))
    lab = np.where(xyz[:, 0] < 0.05, 1, 2)
    means = xyz[:50] + 1e-4
    assert (V.gaussian_labels(means, xyz, lab) == lab[:50]).all()
    assert (V.gaussian_labels(means + 1.0, xyz, lab) == 0).all()
    sam_lab = np.where(lab == 1, 7, 9)
    m = I.sam_to_gt_map(lab, xyz, sam_lab, xyz.copy())
    assert m == {1: 7, 2: 9}


def test_fallback_rule_and_vprime():
    a = {"x": 3.0, "xv": 4.0, "resid": 2.5, "n": 3, "surv": 50.0, "spread": 0.2}
    assert not SC.fallback(a, 3.0, 0.5) and SC.fallback(a, 2.0, 0.5) and SC.fallback(a, 3.0, 0.1) and SC.fallback(None, 9, 9)
    assert SC.fallback({**a, "n": 1}, 9, 9)
    r = {"vfinal": 40.0, "frac": 5.0, "surv": 50.0}
    assert SC.vprime(r, 5.0, 50.0) == 40.0 and SC.vprime(r, 0.0, 50.0) == 45.0 and SC.vprime(r, 100.0, 50.0) == 20.0


def test_snap_variant_stretches_the_shape_to_the_floor():
    cap = _box_cap()
    inside = lambda Q: (Q[:, 1] >= 0.010) & (Q[:, 1] <= 0.040) & (Q[:, 0] >= 0) & (Q[:, 0] <= 0.04) & (Q[:, 2] >= 0) & (Q[:, 2] <= 0.04)     # noqa: E731
    P_top = np.stack(np.meshgrid(np.linspace(0, 0.04, 20), [0.04], np.linspace(0, 0.04, 20)), -1).reshape(-1, 3)
    verts = np.array([[0.0, 0.010, 0.0], [0.04, 0.010, 0.04], [0.02, 0.04, 0.02]])            # lowest points at 10 mm, floor at 0
    snap = F.snap_inside(cap, inside, verts, P_top)
    assert snap is not None
    out = F.unseen_x(cap, inside, P_top, inside_snap=snap)
    assert out["x_ml"] > 10.0 and out["x_snap_ml"] == 0.0         # the plain shape leaves a 10 mm cavity, the stretched shape reaches the floor
    assert F.snap_inside(cap, inside, np.stack([np.zeros(100), np.linspace(0.0, 0.04, 100), np.zeros(100)], 1), P_top) is None      # already within 1 mm of the floor
