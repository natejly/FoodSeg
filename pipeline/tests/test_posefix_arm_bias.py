"""e_bias on a tiny synthetic scan: the smooth sensor-fixed bias field is recovered (bias-removed depth error drops); linear algebra pieces."""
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
from eval import posefix_arm_bias as B                          # noqa: E402


def test_basis_and_second_difference():
    u, v = np.array([0.0, S.W - 1.0, 10.3]), np.array([0.0, S.H - 1.0, 20.7])
    Bm = B.grid_basis(u, v, S.W, S.H, 6, 5)
    assert np.allclose(np.asarray(Bm.sum(1)).ravel(), 1)
    theta = np.arange(30.0)                                                                     # linear in x and y -> second differences vanish
    D2 = B.second_diff(6, 5)
    xs, ys = np.meshgrid(np.arange(6), np.arange(5))
    assert np.abs(D2 @ (2 * xs.ravel() + 3 * ys.ravel())).max() < 1e-12
    assert B.field_at(theta, 6, 5, S.W, S.H).shape == (S.H, S.W)


def test_field_recovered_with_gt_poses(tmp_path):
    G = S.orbit(10)
    v, u = np.mgrid[0:S.H, 0:S.W]
    bfield = 0.0015 * np.sin(u / 14.0) * np.cos(v / 11.0)                                       # metres, smooth, fixed in the sensor frame
    d, clean = S.write_scan(tmp_path / "s900006", G, noise=0.0004, bias=bfield)
    scn = C.load_scn(d)
    e0 = C.depth_error(scn, scn.depth, clean)["med_abs_debiased_mm"]
    P, D, info, theta = B.compute_bias(d, 8, 6, 1.0, 0.4, P0=G, rounds=2)
    e1 = C.depth_error(scn, D, clean)["med_abs_debiased_mm"]
    assert not info["refused"]
    assert e1 < 0.95 * e0, (e0, e1)
    est = B.field_at(theta, 8, 6, S.W, S.H)
    tru = -bfield * 1e3                                                                          # measured = true - bias, so the model's b (z' = z - b) is -bias
    cor = np.corrcoef((est - est.mean()).ravel(), (tru - tru.mean()).ravel())[0, 1]
    assert cor > 0.5, cor
    assert abs(theta.mean()) < 1e-9


def test_registered():
    assert "e_bias" in C.H().ARMS and "e_bias" in C.GRIDS
