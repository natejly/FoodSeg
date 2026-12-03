"""b_pg / c_col smoke tests on a tiny synthetic scan (open3d)."""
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
from eval import posefix_arm_pg as PG                           # noqa: E402
from eval import posefix_arm_col as CL                          # noqa: E402
from eval import posefix_poseerr as PE                          # noqa: E402


def rigid_t(P, G):
    return float(np.median(PE.aligned_error(P, G, "rigid")["t_mm"]))


def test_pose_graph_does_not_move_gt_and_builds_edges(tmp_path):
    G = S.orbit(8)
    d, _ = S.write_scan(tmp_path / "s900007", G, noise=0.0005)
    P0, P, info = PG.compute_pg(d, 60.0, P0=G)
    assert info["edges_odometry"] == 7 and info["edges_extra"] > 0
    assert np.all(np.isfinite(P)) and (info["refused"] or rigid_t(P, G) < 3.0)
    assert {"b_pg", "c_col"} <= set(C.H().ARMS)


def test_coloured_icp_runs_and_gate_keeps_poses_finite(tmp_path):
    G = S.orbit(6)
    d, _ = S.write_scan(tmp_path / "s900008", G, noise=0.0005)
    scn = C.load_scn(d)
    g = CL.norm_gray(scn)
    assert g.shape == (6, S.H, S.W) and 0 <= g.min() and g.max() <= 1
    P0, P, info = CL.compute_col(d, 0.968, 1, 0.4, P0=G)
    assert np.all(np.isfinite(P)) and info["updates_kept"] + info["updates_rejected"] == 6
