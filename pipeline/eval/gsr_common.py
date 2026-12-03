"""Shared pieces of the gsrecon study (optimisation-based RGB-D reconstruction with joint pose refinement as the geometry source of the volume stage).

Pure numpy / torch helpers: scene loading (frame subsets for the frame-count curve), se(3) maths, the analysis box around the dish, drift of an optimised frame (Sim(3) scale, up direction), the
writer that turns refined poses / rendered depth into a COPY of the scan through `posefix_harness.make_variant`, and the geometry-only metrics (pose error vs GT, support plane of the fused cloud
vs the true table plane).  Camera convention inside the optimisers: OpenCV camera-to-world (x right, y down, z forward) in the ARKit world frame (y up = gravity); `T_cv = T_arkit @ diag(1,-1,-1,1)`.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

CV = np.diag([1.0, -1.0, -1.0, 1.0])
UP = np.array([0.0, 1.0, 0.0])


# ------------------------------------------------------------------ scene
@dataclass
class SceneData:
    root: Path
    index: list          # frame indices (as in frames.jsonl)
    K: np.ndarray        # (n,3,3) intrinsics of the full-resolution RGB
    T_arkit: np.ndarray  # (n,4,4) initial camera-to-world, ARKit convention
    depth: np.ndarray    # (n,h,w) float32 metres (0 / nan = none)
    conf: np.ndarray     # (n,h,w) uint8
    rgb_size: tuple      # (w, h)
    depth_size: tuple    # (w, h)

    @property
    def T_cv(self) -> np.ndarray:
        return self.T_arkit @ CV


def subset_indices(n: int, k: int | None) -> list[int]:
    """k frames spread evenly over the n recorded (nested for the doubling sequence 12 / 24 / 48 / 96 because linspace of a power-of-two ratio hits the same positions)."""
    if k is None or k >= n:
        return list(range(n))
    return sorted(set(np.round(np.linspace(0, n - 1, k, endpoint=False) * 1.0).astype(int).tolist()))


def load_scene(scan_dir, poses: np.ndarray | None = None, n_frames: int | None = None) -> SceneData:
    """Read frames.jsonl, LiDAR depth + confidence (RGB is read lazily by the optimiser).  poses: optional (n_all,4,4) ARKit c2w replacing the exported transforms (frames.jsonl order)."""
    d = Path(scan_dir)
    rows = [json.loads(ln) for ln in (d / "frames.jsonl").read_text().splitlines() if ln.strip()]
    sel = subset_indices(len(rows), n_frames)
    K, T, dep, cf = [], [], [], []
    for k in sel:
        r = rows[k]
        i, h, w = int(r["index"]), int(r["depthHeight"]), int(r["depthWidth"])
        K.append(np.array(r["intrinsics"], float))
        T.append(np.array(poses[k] if poses is not None else r["transform"], float))
        z = np.fromfile(d / "depth" / f"{i:06d}.f32", dtype="<f4").reshape(h, w)
        dep.append(np.where(np.isfinite(z), z, 0.0).astype(np.float32))
        p = d / "conf" / f"{i:06d}.u8"
        cf.append(np.fromfile(p, dtype=np.uint8).reshape(h, w) if p.exists() else np.full((h, w), 2, np.uint8))
    return SceneData(d, [int(rows[k]["index"]) for k in sel], np.array(K), np.array(T), np.array(dep), np.array(cf),
                     (int(rows[0]["imageWidth"]), int(rows[0]["imageHeight"])), (int(rows[0]["depthWidth"]), int(rows[0]["depthHeight"])))


# ------------------------------------------------------------------ numpy geometry
def backproject(depth, K_depth, T_cv, min_conf_mask=None):
    """Points (m,3) in the world of the valid pixels of one depth map; K_depth is the intrinsic matrix scaled to the depth grid."""
    h, w = depth.shape
    v, u = np.mgrid[0:h, 0:w]
    ok = np.isfinite(depth) & (depth > 0.05) & (depth < 1.5)
    if min_conf_mask is not None:
        ok &= min_conf_mask
    z = depth[ok].astype(np.float64)
    x = (u[ok] + 0.5 - K_depth[0, 2]) * z / K_depth[0, 0]
    y = (v[ok] + 0.5 - K_depth[1, 2]) * z / K_depth[1, 1]
    P = np.stack([x, y, z], 1)
    return P @ T_cv[:3, :3].T + T_cv[:3, 3]


def depth_intrinsics(K, rgb_size, depth_size):
    """Intrinsics of the RGB image rescaled to the depth grid (pixel centres at +0.5, as foodscan.loader does with the principal point scaled)."""
    sx, sy = depth_size[0] / rgb_size[0], depth_size[1] / rgb_size[1]
    Kd = K.copy()
    Kd[0] *= sx
    Kd[1] *= sy
    return Kd


def analysis_box(sc: SceneData, half_xz: float = 0.24, below: float = 0.03, above: float = 0.12, min_conf: int = 1, stride: int = 4):
    """Axis-aligned box (lo, hi) in the ARKit world (y up) around the dish: the fused cloud of the initial poses gives the table height (mode of the heights of the points within 0.3 m of the
    horizontal median centre) and the centre.  No GT is used."""
    pts = []
    for i in range(len(sc.index)):
        Kd = depth_intrinsics(sc.K[i], sc.rgb_size, sc.depth_size)
        m = sc.conf[i] >= min_conf
        P = backproject(sc.depth[i], Kd, sc.T_cv[i], m)
        pts.append(P[::stride])
    P = np.concatenate(pts)
    c = np.median(P[:, [0, 2]], axis=0)
    for _ in range(3):
        near = np.hypot(P[:, 0] - c[0], P[:, 2] - c[1]) < 0.3
        c = np.median(P[near][:, [0, 2]], axis=0)
    near = np.hypot(P[:, 0] - c[0], P[:, 2] - c[1]) < 0.3
    y = P[near, 1]
    cand = y[(y > np.percentile(y, 2)) & (y < np.percentile(y, 90))]
    hist, edges = np.histogram(cand, bins=np.arange(cand.min(), cand.max() + 0.002, 0.002))
    # in ARKit world y is up: the table is the LOWEST dense layer; take the highest-count bin among the lowest 40 % of heights
    lo_cut = np.percentile(cand, 40)
    k = int(np.argmax(np.where(edges[:-1] < lo_cut, hist, -1)))
    y_tab = float(0.5 * (edges[k] + edges[k + 1]))
    lo = np.array([c[0] - half_xz, y_tab - below, c[1] - half_xz])
    hi = np.array([c[0] + half_xz, y_tab + above, c[1] + half_xz])
    return lo, hi, {"center_xz": c.tolist(), "y_table": y_tab, "n_points": int(len(P))}


def umeyama_sim3(a, b):
    """b ~ s R a + t."""
    ma, mb = a.mean(0), b.mean(0)
    A, B = a - ma, b - mb
    U, S, Vt = np.linalg.svd(B.T @ A / len(a))
    d = np.sign(np.linalg.det(U) * np.linalg.det(Vt))
    D = np.diag([1, 1, d])
    R = U @ D @ Vt
    s = float((S * np.array([1, 1, d])).sum() / ((A ** 2).sum() / len(a)))
    return s, R, mb - s * R @ ma


def rotation_angle_deg(R) -> float:
    return float(np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))))


def frame_drift(P_new, P_ref) -> dict:
    """How far the optimised frame moved against a reference pose set (n,4,4 ARKit c2w): Sim(3) fit of the camera centres (scale, rotation angle, the angle between the rotated up axis and up,
    translation) and the mean per-frame orientation change."""
    a, b = np.asarray(P_new)[:, :3, 3], np.asarray(P_ref)[:, :3, 3]
    s, R, t = umeyama_sim3(a, b)
    up_new = R @ UP
    # mean orientation change of the cameras (chordal mean of R_ref_i R_new_i^T)
    M = np.einsum("nij,nkj->ik", np.asarray(P_ref)[:, :3, :3], np.asarray(P_new)[:, :3, :3])
    u, _, vt = np.linalg.svd(M)
    Rm = u @ np.diag([1, 1, np.sign(np.linalg.det(u @ vt))]) @ vt
    return {"scale_pct": (s - 1.0) * 100.0, "rot_deg": rotation_angle_deg(R), "up_drift_deg": float(np.degrees(np.arccos(np.clip(up_new @ UP, -1, 1)))),
            "mean_rot_deg": rotation_angle_deg(Rm), "trans_mm": float(np.linalg.norm(t) * 1e3),
            "centre_shift_mm": float(np.linalg.norm((a - b).mean(0)) * 1e3)}


def rigid_anchor(P_new, P_ref):
    """Apply to P_new the rigid motion that best aligns its camera centres to P_ref (what foodscan.pose_refine._anchor does: relative poses are untouched, the mean pose and the up direction of the
    reference stay).  -> aligned poses (n,4,4) ARKit c2w."""
    from eval import posefix_poseerr as PE
    R, t = PE.umeyama(P_new[:, :3, 3], P_ref[:, :3, 3])
    out = P_new.copy()
    out[:, :3, :3] = np.einsum("ij,njk->nik", R, P_new[:, :3, :3])
    out[:, :3, 3] = P_new[:, :3, 3] @ R.T + t
    return out


# ------------------------------------------------------------------ writer
def write_depth_dir(out: Path, rows: list, depth_by_index: dict, conf_dir: Path | None = None) -> Path:
    """Standard layout depth maps (`depth/NNNNNN.f32` and a copy as `smooth_depth/`) for `make_variant(depth_dir=...)`.  Frames not in depth_by_index are skipped (make_variant then keeps the
    scan's own only for sub-directories not given: write every frame)."""
    out = Path(out)
    for sub in ("depth", "smooth_depth"):
        (out / sub).mkdir(parents=True, exist_ok=True)
    for r in rows:
        i = int(r["index"])
        z = np.asarray(depth_by_index[i], "<f4")
        for sub in ("depth", "smooth_depth"):
            z.tofile(out / sub / f"{i:06d}.f32")
    return out


def poses_full(rows: list, sel_index: list, P_sel: np.ndarray, P_all_init: np.ndarray) -> np.ndarray:
    """Poses for ALL frames of the scan: the optimised ones for the selected frames, the initial ones elsewhere (frame-count curve: the volume stage still sees every frame, or use a variant that
    is restricted to the subset, see gsr_arms)."""
    out = np.array(P_all_init, float).copy()
    pos = {int(r["index"]): k for k, r in enumerate(rows)}
    for i, T in zip(sel_index, P_sel):
        out[pos[i]] = T
    return out


# ------------------------------------------------------------------ geometry-only metrics
def plane_metrics(variant_dir, P_arkit) -> dict:
    """Support-plane error of the fused cloud of (poses P, the variant's depth) as the pipeline sees it (posefix_resid.pipeline_plane): tilt to the true normal, height offset at the dish centre."""
    from eval import posefix_resid as RS
    gt = json.loads((Path(variant_dir) / "gt.json").read_text())
    return RS.pipeline_plane(Path(variant_dir), np.asarray(P_arkit, float), gt)


def pose_error(P, G) -> dict:
    from eval import posefix_poseerr as PE
    s = PE.summarize(np.asarray(P, float), np.asarray(G, float))
    return {k: s[k] for k in ("raw_t_med", "raw_r_med", "rigid_t_med", "rigid_r_med", "rigid_t_mean", "rigid_r_mean")}


def global_up_error_deg(P, G) -> float:
    """Angle between the up axis of the optimised frame and the true one, from the best rotation taking the cameras' orientations to GT: with ARKit y up in both, the angle of the mean rotation
    error vector's component off the vertical (the part that tilts the table; rotation about the vertical is irrelevant for the volume)."""
    from eval import posefix_poseerr as PE
    Rm = PE.chordal_rotation(np.asarray(P)[:, :3, :3], np.asarray(G)[:, :3, :3])
    return float(np.degrees(np.arccos(np.clip(Rm @ UP @ UP, -1, 1))))


def spec_gt_poses(scan_dir) -> np.ndarray | None:
    """True camera-to-world poses (ARKit frame and axes) of the frames of a scan from the generator's spec: world_to_arkit @ spec camera c2w, picked with gt.json `gt_frame_map` (frame-subset
    variants of eval.tdsim_views) or all frames.  The exported pose of the same frame is world_to_arkit @ drift_i @ true_i (see synth.lidar.perturb_poses), so this is exact for ANY subset or
    rescaled-drift variant.  None when the spec cannot be found (spec dir = <generator root>/specs/<scene>/spec.json; generator root from gt.json depth_sensor.source_scan / views_subset.from, the
    scan dir's own grand-parent, or $GSR_GEN)."""
    import os
    sd = Path(scan_dir)
    gt = json.loads((sd / "gt.json").read_text())
    sid = gt["scene_id"]
    roots = [Path(os.environ["GSR_GEN"])] if os.environ.get("GSR_GEN") else []
    for key in (("depth_sensor", "source_scan"), ("views_subset", "from")):
        v = (gt.get(key[0]) or {}).get(key[1])
        if v:
            roots += [Path(v).parent.parent, Path(v).parent.parent.parent]
    roots.append(sd.parent.parent)
    spec = next((r / "specs" / sid / "spec.json" for r in roots if (r / "specs" / sid / "spec.json").exists()), None)
    if spec is None:
        return None
    true = json.loads(spec.read_text())["camera"]["c2w"]
    idx = gt.get("gt_frame_map") or list(range(len(true)))
    W2A = np.array(gt["world_to_arkit"])
    return np.array([W2A @ np.array(true[i]) for i in idx], float)


def gt_poses(scan_dir) -> np.ndarray:
    """GT camera-to-world (ARKit) poses in frames.jsonl order: from the generator spec when found (exact for every variant), else the harness reconstruction (posefix_harness.scene_poses =
    eval.sam3d_synth_drift.gt_poses, exact only when the rows are ALL frames of the generator's scan with the exported noise parameters).  Frame-subset variants without a spec raise."""
    from eval import posefix_harness as H
    G = spec_gt_poses(scan_dir)
    if G is not None:
        return G
    gt = json.loads((Path(scan_dir) / "gt.json").read_text())
    if gt.get("gt_frame_map") or gt.get("views_subset"):
        raise FileNotFoundError(f"{scan_dir}: frame-subset scan but the generator spec was not found (set GSR_GEN)")
    return np.array(H.scene_poses(scan_dir)["G"], float)
