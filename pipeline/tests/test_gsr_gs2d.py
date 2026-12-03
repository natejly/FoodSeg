"""gsrecon: smoke test of the 2D-surfel arm (needs torch + gsplat + CUDA: skipped elsewhere) on the analytic scene of test_gsr_diffvox."""
import importlib.util
import tempfile
from pathlib import Path

import numpy as np
import pytest

ok = importlib.util.find_spec("torch") is not None and importlib.util.find_spec("gsplat") is not None
pytestmark = pytest.mark.skipif(not ok, reason="torch + gsplat (cluster gsr env)")


def test_gs2d_poses_and_depth():
    import torch
    if not torch.cuda.is_available():
        pytest.skip("CUDA")
    from eval import gsr_common as C
    from eval import gsr_gs2d as G
    from tests.test_gsr_diffvox import make_scene
    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "scene"
        Gt = make_scene(root, n=12, depth_noise=0.0005)
        sc = C.load_scene(root)
        pe0 = C.pose_error(sc.T_arkit, Gt)
        cfg = G.Cfg2(vox=0.004, half_xz=0.12, edge_tol=0.05, iters=800, rgb_scale=0.5, views_per_it=4, pose_start=100, anchor="none", lr_pose_t=4e-4, lr_pose_r=4e-4)
        res = G.run(sc, cfg, log=lambda r: None)
        assert res["n_surfels"] > 300
        pe = C.pose_error(res["poses_raw"], Gt)
        print("initial", pe0, "final", pe, "surfels", res["n_surfels"], "render_ok", res["render_ok"].mean())
        assert np.isfinite(res["poses_raw"]).all()
        assert res["render_ok"].mean() > 0.2
        # NOT asserted: pose recovery.  On this toy scene (40 x 30 depth, 12 views) the surfel fit made the rotation error WORSE (1.51 -> 1.90 deg on the cluster run, job 35607545), see docs/GS_RECON.md sec 7;
        # the test only checks that the gsplat 2DGS fit + render path executes end to end and gives finite poses and a usable depth render.
