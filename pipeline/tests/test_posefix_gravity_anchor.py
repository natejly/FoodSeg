"""--gravity-anchor condition of eval.posefix_harness: exported poses re-levelled by the true up (one global rotation), nothing else changed."""
import json

import numpy as np

from eval import posefix_harness as H
from eval import posefix_poseerr as PE
from tests.test_posefix_harness import scan  # noqa: F401  (fixture)

Y = np.array([0.0, 1.0, 0.0])


def _tilt_scene(d, G, E):
    """The true table normal of the scan is tilted 6 deg from +Y in the scan's frame (= the frame's gravity axis is off true up); GT poses are reconstructed from the exported ones by the loader."""
    from scipy.spatial.transform import Rotation as Rot
    n = Rot.from_rotvec(np.radians(6.0) * np.array([1.0, 0, 1.0]) / np.sqrt(2)).as_matrix() @ Y
    gt = json.loads((d / "gt.json").read_text())
    gt["table_plane_arkit"] = {"normal": n.tolist(), "point": [0.0, 0.0, 0.0]}
    (d / "gt.json").write_text(json.dumps(gt))
    return n


def _up_err(P, G, n):
    R, t = PE.umeyama(P[:, :3, 3], G[:, :3, 3])
    return float(np.degrees(np.arccos(np.clip((R.T @ n) @ Y, -1, 1))))


def test_anchor_levels_frame_and_keeps_relative_poses(scan, tmp_path):
    d, G, E = scan
    n = _tilt_scene(d, G, E)
    Et = PE.load_scene(d)["E"]
    G2 = PE.load_scene(d)["G"]
    assert _up_err(Et, G2, n) > 3.0
    Ea = H.gravity_anchored_exported(d)
    assert _up_err(Ea, G2, n) < 1e-4
    # nothing else changed: pairwise relative poses identical
    rel0 = np.linalg.inv(Et[0]) @ Et[1:]
    rel1 = np.linalg.inv(Ea[0]) @ Ea[1:]
    assert np.allclose(rel0, rel1, atol=1e-9)


def test_anchored_scan_copy_and_refit_fallback(scan, tmp_path):
    d, G, E = scan
    _tilt_scene(d, G, E)
    out = H.make_gravity_anchored_scan(d, tmp_path / "grav" / d.name)
    meta = json.loads((out / "variant_meta.json").read_text())
    assert meta["gravity_anchor"] and H.source_of(out) == d
    assert np.allclose(H.variant_input_poses(out), H.gravity_anchored_exported(d), atol=1e-9)
    # no refit file accepted -> shipped_refined_poses returns the anchored exported poses (not the originals)
    refit = tmp_path / "refit"
    refit.mkdir()
    np.savez(refit / f"{d.name}.npz", refined=np.zeros((1, 4, 4)), info=np.array(json.dumps({"mode": "off"})))
    assert np.allclose(H.shipped_refined_poses(out, refit), H.gravity_anchored_exported(d), atol=1e-9)


def test_default_off_unchanged(scan, tmp_path):
    d, G, E = scan
    v = H.make_variant(d, tmp_path / "v")
    assert "gravity_anchor" not in json.loads((v / "variant_meta.json").read_text())
    import argparse
    assert H.run_arm.__defaults__[-1] is False
