"""s3deasy_oext: the oracle read-out O_ext of amendment A2 of docs/S3D_EASY.md (the planner's text: "the TRUE mesh put through the same extent-matching step as S_ext (the scale that the LiDAR extent gives when
the shape is exactly right), per sensor: it isolates the error of the scale step alone").  ORACLE: it uses the truth; it never enters an S arm, a blend, a candidate set or any choice.

Definition (worker's reading, 0.10 of the doc): S_ext scales a mesh by s_ext = sqrt((h_P / h_M)(L_P / L_M)) (`eval.s3deasy_fit.extent_scale_rel`, the arithmetic of `baseline_row`): h_P and L_P are the height and the long
extent of the item's LiDAR points of the cell (that sensor's own run, plane raised by the item's support offset), h_M and L_M the same extents of the mesh placed in the world.  For O_ext the mesh is the TRUE shape at its
TRUE scale and pose: the dense true surface samples of the item (`gt/points.npz`, ARKit frame, ~0.5 mm spacing, whole surface including the underside: the scene ships its truth as samples, the mesh itself is not stored,
docs/SURFACE_BIAS.md) put into the frame of the run, and O_ext = s_ext^3 x V_true with V_true the true volume of the item (`gt.json`).  The frame of the run: rung B = the rigid trimmed-ICP registration of the run's
fused cloud onto the GT points (`eval.dishfit_gt.register`, the one `eval.surfbias` uses for its truth: x_gt = x_pipe R^T + t, so x_pipe = (x_gt - t) R); rungs P and NP = the ground-truth poses, identity.

If the shape is exactly right and the item points are the item's own surface, s_ext is close to 1 and O_ext to V_true; the departure from V_true is the error of the scale step alone (the visible top and long extent of
the LiDAR points against the full extents of the shape).  Cube law: the volume error is about three times the extent error.

    python -m eval.s3deasy_fit_run --mode oext ...      (the runner; the guard `LeakGuard('oracle')` allows only gt/points.npz and gt.json of the truth set)
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from eval import s3deasy_fit as F


def o_ext_volume(P: np.ndarray, n: np.ndarray, d_item: float, true_pts_pipe: np.ndarray, v_true_ml: float) -> dict:
    """O_ext (mL) of one cell from the item's LiDAR points P (plane n, d_item), the true surface samples in the frame of the run and the true volume."""
    e = F.extent_scale_rel(np.asarray(P, float), np.asarray(n, float), float(d_item), np.asarray(true_pts_pipe, float))
    return {"volume_ml": float(v_true_ml) * e["s_ext"] ** 3, "v_true_ml": float(v_true_ml), **e}


def true_item(scan_dir: Path) -> dict:
    """The single true item of a scene from gt.json: id, volume (mL).  Scenes of this study have exactly one item."""
    gt = json.loads((Path(scan_dir) / "gt.json").read_text())
    items = [it for it in gt["items"] if int(it["id"]) < 252]
    if len(items) != 1:
        raise ValueError(f"{scan_dir}: {len(items)} true items, the study has one per scene")
    return {"id": int(items[0]["id"]), "volume_ml": float(items[0]["volume_ml"])}


def true_points_in_frame(scan_dir: Path, gt_id: int, rung: str, cloud_xyz: np.ndarray, plane_n: np.ndarray, plane_d: float) -> tuple[np.ndarray, dict]:
    """The true samples of item gt_id in the frame of the run: rung B registered onto the run's fused cloud (`eval.dishfit_gt.register`), P / NP identity."""
    z = np.load(Path(scan_dir) / "gt/points.npz")
    pts = z["xyz"][z["label"] == int(gt_id)].astype(float)
    if rung != "B":
        return pts, {"frame": "gt poses (identity)"}
    from eval import dishfit_gt as G

    class _P:
        normal, d = np.asarray(plane_n, float), float(plane_d)

        def height(self, P):
            return np.asarray(P) @ self.normal + self.d
    R, t, resid = G.register(np.asarray(cloud_xyz, float), _P(), Path(scan_dir))
    to_pipe = (pts - t) @ R
    ang = float(np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))))
    return to_pipe, {"frame": "registered", "register_resid_mm": float(resid), "register_rot_deg": ang, "register_shift_mm": float(1e3 * np.linalg.norm(t))}


def oext_cell(*, scene: str, rung: str, iid: int, run_dir: Path, scan_dir: Path) -> dict:
    """O_ext of one cell (see the module docstring)."""
    run = F.load_run(Path(run_dir))
    item = F.make_item(run, iid, scene)
    ti = true_item(scan_dir)
    c = np.load(Path(run_dir) / "cloud.npz")
    pts, info = true_points_in_frame(scan_dir, ti["id"], rung, c["xyz"], run["n"], run["d"])
    out = {"scene": scene, "rung": rung, "iid": int(iid), "gt_id": ti["id"], "n_item_points": int(len(item.P)), "n_true_points": int(len(pts)), **info}
    if len(item.P) < 50 or len(pts) < 100:
        return {**out, "volume_ml": None, "why": "too few points"}
    return {**out, **o_ext_volume(item.P, item.n, item.d, pts, ti["volume_ml"])}
