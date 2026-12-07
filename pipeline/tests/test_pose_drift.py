"""Drift correction (depth_odometry.correct_drift, Scan(poses="anchor")): a box on a table seen from an orbit whose recorded
poses random-walk away from the truth. After the correction the table plane is one common plane across frames (height and
tilt spread collapse) and the fused, plane-closed box volume lands close to the true 72 cm^3."""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("open3d")                                       # open3d is a cluster-environment library (not installed on every machine)
if getattr(sys.modules["open3d"], "__file__", None) is None:       # eval.lidarsim_labelfree leaves a fake open3d in sys.modules when the library is missing
    pytest.skip("open3d is the fake that eval.lidarsim_labelfree leaves in sys.modules, not the library", allow_module_level=True)

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
from make_synthetic_scan import BOX, D_H, D_W, look_at_arkit, render_depth  # noqa: E402
from eval.mf3d_drift import drift_poses  # noqa: E402
from foodscan import depth_odometry as D  # noqa: E402
from foodscan.fuse import fuse  # noqa: E402
from foodscan.loader import Scan  # noqa: E402
from foodscan.volume import cluster_objects, fit_support_plane, mesh_prism_volume, points_above_plane, crop_mesh_to_points  # noqa: E402

# the synthetic renderer is Z-up; recorded scans are ARKit Y-up: (x, y, z) -> (x, z, -y)
M = np.eye(4)
M[:3, :3] = [[1, 0, 0], [0, 0, 1], [0, -1, 0]]


def _scan(root: Path, cond: str, frames: int = 20) -> Path:
    from PIL import Image
    out = root / cond
    for sub in ("rgb", "depth", "conf"):
        (out / sub).mkdir(parents=True, exist_ok=True)
    K_rgb = np.array([[1450.0, 0, 960.0], [0, 1450.0, 720.0], [0, 0, 1]])
    K_depth = np.diag([D_W / 1920, D_H / 1440, 1.0]) @ K_rgb
    rng = np.random.default_rng(0)
    true = []
    for i in range(frames):
        ang = 2 * np.pi * i / frames
        T = look_at_arkit(np.array([0.30 * np.cos(ang), 0.30 * np.sin(ang), 0.30]), np.zeros(3))
        d = render_depth(T, K_depth)
        (d + rng.normal(0, 0.0015, d.shape).astype(np.float32) * (d > 0)).astype("<f4").tofile(out / "depth" / f"{i:06d}.f32")
        np.full((D_H, D_W), 2, np.uint8).tofile(out / "conf" / f"{i:06d}.u8")
        Image.fromarray(np.full((8, 8, 3), 180, np.uint8)).save(out / "rgb" / f"{i:06d}.jpg")
        true.append(M @ T)
    rec = drift_poses(np.array(true), cond, seed=3) if cond != "none" else np.array(true)
    with open(out / "frames.jsonl", "w") as f:
        for i, T in enumerate(rec):
            f.write(json.dumps({"index": i, "timestamp": i / 15.0, "trackingState": "normal", "intrinsics": K_rgb.tolist(),
                                "transform": T.tolist(), "imageWidth": 1920, "imageHeight": 1440, "depthWidth": D_W,
                                "depthHeight": D_H, "exposureDuration": 0.01, "exposureOffset": 0.0}) + "\n")
    (out / "meta.json").write_text(json.dumps({"formatVersion": 1, "app": "synthetic", "device": "synthetic", "savedFrames": frames}))
    return out


def _plane_spread(scan: Scan) -> tuple[float, float]:
    """std over frames of the table plane height (mm) and the max normal tilt vs the median normal (deg)."""
    pl = [D._frame_plane(f) for f in scan.frames]
    n = np.array([p[0] for p in pl]); c = np.array([p[1] for p in pl])
    n0 = np.median(n, 0); n0 /= np.linalg.norm(n0)
    return float(np.std(c @ n0) * 1e3), float(np.degrees(np.arccos(np.clip(n @ n0, -1, 1))).max())


def _box_volume_cm3(scan: Scan) -> float:
    mesh, pcd = fuse(scan, voxel=0.0015, stride=1)
    pts = np.asarray(pcd.points)
    plane = fit_support_plane(pts, up_hint=np.array([0.0, 1.0, 0.0]))
    obj = cluster_objects(points_above_plane(pts, plane, min_height=0.004))[0]
    return mesh_prism_volume(crop_mesh_to_points(mesh, obj), plane)


def test_anchor_removes_injected_drift():
    with tempfile.TemporaryDirectory() as t:
        root = Path(t)
        d_dir = _scan(root, "heavy")
        drifted = Scan(d_dir, poses="arkit")
        fixed = Scan(d_dir, poses="anchor")
        assert fixed.anchor_info["corrected"] >= len(fixed) - 2, fixed.anchor_info
        h0, t0 = _plane_spread(drifted)
        h1, t1 = _plane_spread(fixed)
        assert h0 > 3.0 and t0 > 0.5, (h0, t0)          # the injected drift is real
        assert h1 < 0.6 and h1 < h0 / 5, (h0, h1)        # plane height consistent after the correction
        assert t1 < 0.3 and t1 < t0 / 3, (t0, t1)        # and tilt
        true = Scan(_scan(root, "none"), poses="arkit")
        v_true, v_drift, v_fix = (_box_volume_cm3(s) for s in (true, drifted, fixed))
        assert abs(v_true - 72) < 0.1 * 72, v_true
        assert abs(v_fix - 72) <= abs(v_drift - 72) + 1.0 and abs(v_fix - 72) < 0.15 * 72, (v_true, v_drift, v_fix)


def test_clean_scan_untouched():
    with tempfile.TemporaryDirectory() as t:
        d_dir = _scan(Path(t), "none")
        a, b = Scan(d_dir, poses="arkit"), Scan(d_dir, poses="anchor")
        e = max(np.linalg.norm(x.T_cw[:3, 3] - y.T_cw[:3, 3]) for x, y in zip(a.frames, b.frames))
        assert e < 0.004, e                              # a clean orbit moves by less than the sensor noise


if __name__ == "__main__":
    test_anchor_removes_injected_drift(); test_clean_scan_untouched(); print("ok")
