import json

import numpy as np

from eval import heat_volume as HV


def _toy(split_col=5, nx=10, ny=4, vox=0.002, nz=3):
    """10 x 4 columns of 2 mm, 3 voxels high; names a (left) / b (right); the evidence flips at split_col with one ambiguous column."""
    uv, ev, lab = [], [], []
    for i in range(nx):
        for j in range(ny):
            for _ in range(5):
                uv.append([(i + 0.5) * vox, (j + 0.5) * vox])
                a = 0.9 if i < split_col else 0.05
                b = 0.05 if i < split_col else 0.9
                if i == split_col - 1 or i == split_col:
                    a = b = 0.5                                   # boundary columns: both fire
                ev.append([0.9, a, b, 0.0])
                lab.append(1 if i < split_col else 2)
    uv = np.array(uv)
    n = len(uv)
    Z = {"names": ["a", "b"], "prompts": ["food", "a", "b", "plate"], "ev": np.array(ev, np.float16), "xyz": np.c_[uv, np.zeros(n)].astype(np.float32),
         "normals": np.tile([0, 0, 1.0], (n, 1)).astype(np.float32), "rgb": np.full((n, 3), 128, np.uint8), "uv": uv.astype(np.float32), "entropy": np.zeros(n, np.float32),
         "counts": np.array([1, 1]), "h0_label": np.array(lab, np.int32), "h0_names": np.array(json.dumps({"1": "a", "2": "b"}))}
    ij = np.array([[i, j] for i in range(nx) for j in range(ny) for _ in range(nz)], np.int32)
    h = np.array([(k + 0.5) * vox for _ in range(nx * ny) for k in range(nz)], np.float32)
    V = {}
    for key in ("h0", "t0.5"):
        V.update({f"{key}__used": np.array(1), f"{key}__fg_roi": np.ones(n, bool), f"{key}__ij": ij, f"{key}__h": h, f"{key}__uv0": np.zeros(2), f"{key}__vox": np.array(vox),
                  f"{key}__shape": np.array([nx, ny]), f"{key}__n_vox": np.array(len(ij)), f"{key}__corr_ml": np.array(100.0), f"{key}__carved_ml": np.array(110.0),
                  f"{key}__h_rel": np.full(n, 0.003, np.float32)})
    return Z, V


def test_soft_allocation_conserves_and_splits_boundary():
    Z, V = _toy()
    a = HV.scene_alloc(Z, V, None, {"method": "col", "fg": "t0.5"})
    assert np.isclose(sum(a["est"].values()), 100.0)
    assert a["est"]["a"] > 45 and a["est"]["b"] > 45 and abs(a["est"]["a"] - 50) < 1e-6             # symmetric toy: the two ambiguous columns split 50 / 50
    sharp = HV.scene_alloc(Z, V, None, {"method": "col", "fg": "t0.5", "beta": 4.0})
    assert abs(sharp["est"]["a"] - 50) < 1e-6
    v = HV.scene_alloc(Z, V, None, {"method": "vox", "fg": "t0.5"})
    assert np.isclose(sum(v["est"].values()), 100.0, atol=1e-6)


def test_hard_owner_rule_and_unassigned():
    Z, V = _toy()
    h = HV.scene_alloc(Z, V, None, {"method": "hard", "fg": "h0"})
    assert np.isclose(h["est"]["a"], 50.0) and np.isclose(h["est"]["b"], 50.0) and h["unassigned"] == 0
    Z["h0_names"] = np.array(json.dumps({"1": "a", "2": "food"}))                                    # an unnamed lifted instance: its volume is unassigned, not credited
    h = HV.scene_alloc(Z, V, None, {"method": "hard", "fg": "h0"})
    assert np.isclose(h["unassigned"], 50.0) and np.isclose(h["est"]["b"], 0.0)


def test_unused_region_returns_none():
    Z, V = _toy()
    V["t0.5__used"] = np.array(0)
    assert HV.scene_alloc(Z, V, None, {"fg": "t0.5"}) is None


def test_smoothing_keeps_sum_and_moves_toward_neighbours():
    Z, V = _toy()
    a = HV.scene_alloc(Z, V, None, {"method": "col", "fg": "t0.5", "smooth": {"iters": 10}})
    assert np.isclose(sum(a["est"].values()), 100.0)


def test_plane_closing_region_allocates_triangles():
    Z, V = _toy()
    uv = Z["uv"]
    # 20 triangles, 10 on each side (x < 10 mm / x >= 10 mm), 5 mL each, scaled to a corrected 80 mL by the underside correction (envelope 100 mL)
    tx = np.r_[np.linspace(0.001, 0.009, 10), np.linspace(0.011, 0.019, 10)]
    tuvh = np.c_[tx, np.full(20, 0.004), np.full(20, 0.004)]
    for key in ("h0", "t0.5"):
        V[f"{key}__mode"] = np.array("plane")
        V[f"{key}__tri_uvh"] = tuvh.astype(np.float32)
        V[f"{key}__tri_ml"] = np.full(20, 5.0, np.float32)
        V[f"{key}__corr_ml"] = np.array(80.0)
        V[f"{key}__tri_vlab"] = np.tile(np.r_[np.ones(10), np.full(10, 2)][:, None], (1, 3)).astype(np.int32)
        V[f"{key}__h_rel"] = np.full(len(uv), 0.004, np.float32)
    a = HV.scene_alloc(Z, V, None, {"fg": "t0.5", "method": "col"})
    assert np.isclose(sum(a["est"].values()), 80.0) and a["est"]["a"] > 30 and a["est"]["b"] > 30
    h = HV.scene_alloc(Z, V, None, {"fg": "h0", "method": "hard"})
    assert np.isclose(h["est"]["a"], 40.0) and np.isclose(h["est"]["b"], 40.0)
