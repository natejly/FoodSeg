"""Arm c_col of the pose + depth refinement study (docs/POSE_DEPTH_REFINE.md section 3.1): coloured (photometric) ICP, Park et al. 2017.

As a_icp (leave-one-out TSDF model of the other frames at their current poses, Gauss-Seidel passes, fitness / residual gating, re-gauging, refusal rule) but each frame is registered with Open3D
registration_colored_icp at voxel 8 / 4 / 2 mm (iterations 50 / 30 / 14, max correspondence 3 x voxel, `lambda_geometric`), the intensity taken from the 1920 x 1440 RGB sampled (bilinear) at the depth pixels.
Auto-exposure / white-balance drift: every frame's grey intensity is normalised to zero median and unit MAD over its valid pixels before matching, then mapped to 0.5 + 0.1 z (clipped to [0, 1]; the
colour-ICP residual wants intensities of unit scale).  The model's colour is the TSDF's integrated intensity.  Implementation choices left open by the pre-registration: Open3D's coloured ICP has no
Tukey kernel nor rank test, so the update is projected afterwards onto the data-constrained directions of the point-to-plane Hessian (same test as a_icp); the gating residual is a_icp's.
Passes fixed at 3.  Grid (DEV, by pose error): lambda_geometric {0.9, 0.968}.
"""
from __future__ import annotations

import os
import time

import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as Rot

from eval import posefix_arm_icp as C

ITERS = (50, 30, 14)


def norm_gray(scn: C.Scn):
    """(n, h, w) float grey intensity sampled from the full-resolution RGB at the depth pixels, per frame normalised to median 0.5, MAD 0.1 (valid pixels)."""
    h, w = scn.hw
    out = np.zeros((len(scn), h, w), np.float32)
    v, u = np.mgrid[0:h, 0:w]
    for k, r in enumerate(scn.rows):
        img = np.asarray(Image.open(scn.dir / "rgb" / f"{int(r['index']):06d}.jpg").convert("L"), np.float64)
        ih, iw = img.shape
        x = (u + 0.5) * iw / w - 0.5
        y = (v + 0.5) * ih / h - 0.5
        g = map_coordinates(img, [y, x], order=1, mode="nearest")
        ok = C.valid_mask(scn.depth[k], scn.conf[k])
        med = np.median(g[ok]) if ok.any() else 0.0
        mad = 1.4826 * np.median(np.abs(g[ok] - med)) if ok.any() else 1.0
        out[k] = np.clip(0.5 + 0.1 * (g - med) / max(mad, 1e-6), 0, 1)
    return out


def levels_gray(scn: C.Scn, gray, i):
    """Camera-frame (x, y, z, intensity) clouds of frame i for the three voxel sizes."""
    p, v, u = C.cam_points(scn, i)
    a = np.concatenate([p, gray[i][v, u][:, None].astype(np.float64)], 1)
    return [C.voxel_down(a, vx) for vx in C.ICP_VOXELS]


def constrain(T, src, mpts, mnrm, tree, md, frac):
    """Project the correction T onto the data-constrained directions of the point-to-plane Hessian at T (about the cloud centroid)."""
    T = np.array(T, float)
    p = src @ T[:3, :3].T + T[:3, 3]
    d, j = tree.query(p, k=1, distance_upper_bound=md)
    ok = np.isfinite(d)
    if ok.sum() < 100:
        return T
    q, n, pp = mpts[j[ok]], mnrm[j[ok]], p[ok]
    r = np.einsum("ij,ij->i", n, pp - q)
    w = C.tukey_w(r, frac * md)
    c0 = src.mean(0)
    cc = T[:3, :3] @ c0 + T[:3, 3]
    J = np.concatenate([np.cross(pp - cc, n), n], 1)
    Hm = (J * w[:, None]).T @ J
    ev, V = np.linalg.eigh(Hm)
    keep = ev > C.SUPPORT_REL * max(w.sum(), 1.0)
    # express T as (rotvec, translation of the centroid) about the ORIGINAL centroid, project, rebuild
    x = np.concatenate([Rot.from_matrix(T[:3, :3]).as_rotvec(), T[:3, :3] @ c0 + T[:3, 3] - c0])
    # the Hessian was evaluated at the moved cloud; its axes (rotation about cc, translation) are the same up to the small rotation: projection is approximate for large T only
    xp = V[:, keep] @ (V[:, keep].T @ x) if keep.any() else np.zeros(6)
    R = C.rotvec_to_R(xp[:3])
    D = np.eye(4)
    D[:3, :3] = R
    D[:3, 3] = c0 + xp[3:] - R @ c0
    return D


def make_register(scn, gray, lam, frac):
    o3d = C._o3d()
    reg = o3d.pipelines.registration
    est = reg.TransformationEstimationForColoredICP(lambda_geometric=lam)

    def register(i, P, levels, model, srcs):
        mpts, mnrm, mcol, tree = model
        tgt0 = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(mpts))
        tgt0.normals = o3d.utility.Vector3dVector(mnrm)
        c = np.clip(mcol if mcol is not None else np.full(len(mpts), 0.5), 0, 1)
        tgt0.colors = o3d.utility.Vector3dVector(np.repeat(c[:, None], 3, 1))
        T = np.eye(4)
        dists = tuple(3 * v for v in C.ICP_VOXELS)
        for vx, it, lv, md in zip(C.ICP_VOXELS, ITERS, levels, dists):
            tgt = tgt0.voxel_down_sample(vx)
            if len(tgt.points) < 100:
                continue
            src = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(C.to_world(lv[:, :3], P[i])))
            src.colors = o3d.utility.Vector3dVector(np.repeat(np.clip(lv[:, 3:4], 0, 1), 3, 1))
            try:
                r = reg.registration_colored_icp(src, tgt, md, T, est, reg.ICPConvergenceCriteria(1e-6, 1e-6, it))
                T = np.asarray(r.transformation)
            except RuntimeError:
                break
        # the loop above composes T through the init argument; project onto the constrained directions at the finest level
        return constrain(T, srcs[-1], mpts, mnrm, tree, dists[-1], frac)
    return register


def compute_col(scan_dir, lam: float, passes: int, frac: float, start: str = "R0", P0=None, snapshots=()):
    scn = C.load_scn(scan_dir)
    P_in = C.start_poses(scan_dir, start) if P0 is None else np.asarray(P0, float)
    gray = norm_gray(scn)
    reg_fn = make_register(scn, gray, lam, frac)
    P = np.array(P_in, float)
    n = len(scn)
    levels = [levels_gray(scn, gray, i) for i in range(n)]
    dists = tuple(3 * v for v in C.ICP_VOXELS)
    snaps, kept, rej = {}, 0, 0
    for ps in range(1, passes + 1):
        for i in range(n):
            mpts, mnrm, mcol, tree = C.loo_model(scn, P, i, gray=gray)
            srcs = [C.to_world(lv[:, :3], P[i]) for lv in levels[i]]
            T = reg_fn(i, P, levels[i], (mpts, mnrm, mcol, tree), srcs)
            fine = srcs[-1]
            f0, r0 = C.robust_eval(fine, mpts, mnrm, tree, dists[-1], frac)
            f1, r1 = C.robust_eval(fine @ T[:3, :3].T + T[:3, 3], mpts, mnrm, tree, dists[-1], frac)
            if np.all(np.isfinite(T)) and f1 >= C.FIT_MIN and r1 <= r0:
                P[i] = T @ P[i]
                kept += 1
            else:
                rej += 1
        if ps in snapshots:
            snaps[ps] = P.copy()
    Pf, fin = C.finalize(P, P_in)
    return P_in, Pf, {**fin, "lam": lam, "passes": passes, "updates_kept": kept, "updates_rejected": rej}


@C.register("c_col")
def arm_c_col(scan_dir, work, ctx):
    """c_col: coloured ICP against the leave-one-out TSDF on top of R0."""
    cfg = C.chosen("c_col")
    frac = float(C.chosen("a_icp")["frac"])
    P, info = C.cached_poses("c_col", dict(cfg, frac=frac), ctx, scan_dir, lambda: compute_col(scan_dir, float(cfg["lam"]), 3, frac)[1:])
    return C.pose_out(scan_dir, work, P, info)


def grid_col(scan_dir, ctx):
    frac = float(C.chosen("a_icp")["frac"])
    out = {}
    for lam in ((0.9, 0.968) if os.environ.get("POSEFIX_COL_FULLGRID") else (0.968,)):     # one grid point (0.968) unless POSEFIX_COL_FULLGRID: the gate rejects almost every update
        t0 = time.time()
        P0, P, info = compute_col(scan_dir, lam, 3, frac)
        out[f"lam{lam:g}"] = {"poses": P, "refused": bool(info["refused"]), "seconds": time.time() - t0, "info": info}
    return out


C.GRIDS["c_col"] = grid_col
