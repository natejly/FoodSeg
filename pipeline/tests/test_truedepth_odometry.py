"""TrueDepth-style scan (640x480 depth, identity poses, poseSource "none") through Scan(poses="auto"):
depth odometry must recover the trajectory and put the world on the table (+Y up, table at y = 0)."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
from foodscan.loader import _ARKIT_TO_CV, Scan  # noqa: E402
from make_truedepth_scan import pose_error, write_scan  # noqa: E402


def test_truedepth_odometry_recovers_orbit(tmp_path):
    write_scan(tmp_path, frames=24, rgb_scale=2, arc_deg=150)   # 6 deg per frame, 640x480 RGB + depth
    scan = Scan(tmp_path, poses="auto")
    assert scan.pose_source == "odometry"
    est = np.array([f.T_cw @ _ARKIT_TO_CV for f in scan.frames])
    gt = np.load(tmp_path / "gt_poses.npy")
    err = pose_error(est, gt)
    assert err["trans_rmse_mm"] < 5 and err["rot_max_deg"] < 1, err   # measured: 0.4 mm / 0.25 deg
    assert abs(est[:, 1, 3] - gt[:, 2, 3]).max() < 0.01   # levelled: camera height above the table (y here, z in GT)
