"""posefix arm core + a_icp on a tiny synthetic scan (needs open3d)."""
import sys
from pathlib import Path

import numpy as np
import pytest

try:
    import open3d  # noqa: F401
except ImportError:                                              # pytest.importorskip("open3d") makes Open3D ray_cast hang later in the same process
    pytest.skip("open3d missing", allow_module_level=True)
sys.path.insert(0, str(Path(__file__).parent))
import _posefix_synth as S                                      # noqa: E402
from eval import posefix_arm_icp as C                           # noqa: E402
from eval import posefix_poseerr as PE                          # noqa: E402


def rigid_t(P, G):
    return float(np.median(PE.aligned_error(P, G, "rigid")["t_mm"]))


def test_voxel_down_and_geometry():
    p = np.array([[0.0, 0, 0], [0.001, 0, 0], [0.05, 0, 0]])
    assert len(C.voxel_down(p, 0.004)) == 2
    a = np.hstack([p, [[1.0], [3.0], [5.0]]])
    assert np.isclose(C.voxel_down(a, 0.004)[:, 3].min(), 2.0)
    G = S.orbit(4)
    q = np.random.default_rng(0).normal(size=(5, 3))
    assert np.allclose(C.to_cam(C.to_world(q, G[1]), G[1]), q)
    X = C.view_center(G)
    assert np.linalg.norm(X) < 1e-9 or np.linalg.norm(X) < 0.05


def test_regauge_finalize_refusal():
    G = S.orbit(6)
    Pn = S.perturb(G, 1.0, 0.1)
    R = C.regauge(Pn, G)
    assert np.allclose(R[:, :3, 3].mean(0), G[:, :3, 3].mean(0), atol=1e-9)
    assert np.allclose(C.chordal_mean_rotation(R[:, :3, :3]), C.chordal_mean_rotation(G[:, :3, :3]), atol=1e-9)
    P, info = C.finalize(Pn, G)
    assert not info["refused"]
    far = G.copy()
    far[2, :3, 3] += 0.03
    P, info = C.finalize(far, G)
    assert info["refused"] and np.array_equal(P, G)
    bad = G.copy(); bad[1, 0, 0] = np.nan
    assert C.finalize(bad, G)[1]["refused"]


def test_tsdf_and_icp_recover_perturbed_poses(tmp_path):
    G = S.orbit(8)
    E = S.perturb(G, 2.0, 0.3)
    d, _ = S.write_scan(tmp_path / "s900001", G, noise=0.001)
    scn = C.load_scn(d)
    vbg = C.tsdf_build(scn, G, range(8))
    pts, nrm, _ = C.tsdf_points(vbg)
    assert len(pts) > 2000 and np.allclose(np.linalg.norm(nrm, axis=1), 1, atol=1e-3)
    assert abs(np.median(pts[pts[:, 0] > 0.12][:, 1])) < 0.0015                                  # the table plane y = 0
    before = rigid_t(E, G)
    P, snaps, info = C.icp_passes(scn, E, 2, 0.4, snapshots=(1, 2))
    Pf, fin = C.finalize(P, E)
    assert info["updates_kept"] > 0
    assert rigid_t(Pf, G) < before                                                              # converges toward the consensus (= GT here)


def test_arm_registered_and_cache(tmp_path, monkeypatch):
    h = C.H()
    assert "a_icp" in h.ARMS and "a_icp_E" in h.ARMS
    monkeypatch.setenv("POSEFIX_ARMCACHE", str(tmp_path / "c"))
    calls = []
    ctx = {"scene": "s1", "rot_scale": None}

    def compute():
        calls.append(1)
        return np.eye(4)[None], {"x": 1}
    for _ in range(2):
        P, info = C.cached_poses("a_icp", {"p": 1}, ctx, None, compute)
    assert len(calls) == 1 and info["cached"]


def test_parse_config_and_depth_error(tmp_path):
    assert C.parse_config("a_icp", "passes3_frac0.4") == {"passes": 3, "frac": 0.4}
    assert C.parse_config("e_bias", "grid16x12_smooth10") == {"grid": [16, 12], "smooth": 10.0}
    assert C.parse_config("e_dn", "K6_median") == {"K": 6, "method": "median"}
    G = S.orbit(3)
    d, clean = S.write_scan(tmp_path / "s900002", G, noise=0.0, bias=0.002)
    scn = C.load_scn(d)
    e = C.depth_error(scn, scn.depth, clean)
    assert abs(e["bias_mm"] + 2.0) < 1e-3 and e["med_abs_debiased_mm"] < 1e-3
