"""e_dn on a tiny synthetic scan: multi-frame re-projection lowers the depth error; tsdf method; registration."""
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
from eval import posefix_arm_dn as D                            # noqa: E402


def test_denoise_lowers_error_and_keeps_invalid(tmp_path):
    G = S.orbit(8)
    d, clean = S.write_scan(tmp_path / "s900003", G, noise=0.002)
    scn = C.load_scn(d)
    e0 = C.depth_error(scn, scn.depth, clean)["med_abs_mm"]
    out = D.denoise_median(scn, G, 4)
    e1 = C.depth_error(scn, out, clean)["med_abs_mm"]
    assert e1 < 0.85 * e0
    assert np.all(out[scn.depth == 0] == 0)                                                      # invalid pixels stay invalid
    out2 = D.denoise_tsdf(scn, G)
    assert C.depth_error(scn, out2, clean)["med_abs_mm"] < e0
    nb = D.nearest_frames(G, 3)
    assert all(i not in n and len(n) == 3 for i, n in enumerate(nb))


def test_reproject_identity_pose_returns_depth(tmp_path):
    G = S.orbit(4)
    d, _ = S.write_scan(tmp_path / "s900004", G)
    scn = C.load_scn(d)
    r = D.reproject(scn, G, 1, 1)
    ok = scn.depth[1] > 0
    assert np.abs(r[ok] - scn.depth[1][ok]).max() < 1e-4 and (r[ok] > 0).mean() > 0.95


def test_registered_and_variant(tmp_path):
    assert "e_dn" in C.H().ARMS
    G = S.orbit(4)
    d, _ = S.write_scan(tmp_path / "s900005", G, noise=0.001)
    out = D.dn_variant(d, tmp_path / "w" / "s900005", G, {"K": 2, "method": "median"})
    from foodscan.loader import Scan
    sc = Scan(out.variant_dir, poses="refined")
    assert len(sc.frames) == 4 and out.pose_refine is False
