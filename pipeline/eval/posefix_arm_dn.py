"""Depth arm e_dn of the pose + depth refinement study (docs/POSE_DEPTH_REFINE.md section 3.2): depth denoising by multi-frame re-projection after the pose fix.

method "median" (pre-registered): for frame i and its K nearest frames by viewing angle (angle at the orbit's look-at point between the camera directions, `view_center`; not i), the depth of frame j is
  re-projected into frame i with the current poses (z-buffer, nearest surface wins, pixel = round of the projection), samples within 8 mm of frame i's own depth are kept, the per-pixel median over
  {frame i, valid re-projections} is taken where at least 3 samples exist, else frame i's depth stays.  Pixels invalid in frame i stay invalid.
method "tsdf": the depth of the all-frame TSDF (voxel 2 mm, truncation 8 mm; K does not apply) along each pixel ray (intersection with the local plane of the nearest zero-crossing point; not Open3D ray_cast, which hung intermittently) replaces the measurement where it is within 8 mm of it.
Output: `depth/`, `smooth_depth/` (same values) in the variant, the scan's `conf/` is kept; the volume stage re-fuses.  Poses = R0 (poses_refined.json, in-run refinement off) unless the arm is a combination.
Grid (DEV, by depth error vs gt/depth_clean, no volume): K {4, 6, 10} x method {median, tsdf}  (tsdf once), plus the unmodified depth as reference "none".
"""
from __future__ import annotations

import time
import warnings

import numpy as np

from eval import posefix_arm_icp as C

GATE = 0.008
MIN_SAMPLES = 3


def nearest_frames(P, K: int):
    """For every frame the indices of its K nearest frames by viewing angle at the look-at point."""
    X = C.view_center(P)
    d = P[:, :3, 3] - X
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    ang = np.arccos(np.clip(d @ d.T, -1, 1))
    np.fill_diagonal(ang, np.inf)
    return [list(np.argsort(ang[i], kind="stable")[:K]) for i in range(len(P))]


def reproject(scn: C.Scn, P, j: int, i: int, depth=None):
    """Depth of frame j seen from frame i (h, w) float32, 0 where nothing; z-buffer keeps the nearest surface."""
    dep = scn.depth if depth is None else depth
    h, w = scn.hw
    p, _, _ = C.cam_points(scn, j, dep[j])
    q = C.to_cam(C.to_world(p, P[j]), P[i])
    K = scn.K[i]
    z = q[:, 2]
    ok = z > 0.02
    u = np.rint(K[0, 0] * q[ok, 0] / z[ok] + K[0, 2]).astype(int)
    v = np.rint(K[1, 1] * q[ok, 1] / z[ok] + K[1, 2]).astype(int)
    z = z[ok]
    inb = (u >= 0) & (u < w) & (v >= 0) & (v < h)
    u, v, z = u[inb], v[inb], z[inb]
    buf = np.zeros(h * w, np.float32)
    order = np.argsort(-z, kind="stable")                      # farthest first, the nearest is written last and wins
    buf[(v * w + u)[order]] = z[order].astype(np.float32)
    return buf.reshape(h, w)


def denoise_median(scn: C.Scn, P, K: int, depth=None, gate=GATE, min_samples=MIN_SAMPLES):
    dep = scn.depth if depth is None else depth
    out = np.array(dep, np.float32)
    nbrs = nearest_frames(P, K)
    for i in range(len(scn)):
        own = dep[i]
        okown = C.valid_mask(own, scn.conf[i])
        stack = [np.where(okown, own, np.nan)]
        for j in nbrs[i]:
            s = reproject(scn, P, j, i, dep)
            keep = okown & (s > 0) & (np.abs(s - own) < gate)
            stack.append(np.where(keep, s, np.nan))
        S = np.stack(stack)
        cnt = np.isfinite(S).sum(0)
        with np.errstate(all="ignore"), warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            med = np.nanmedian(S, axis=0)
        use = okown & (cnt >= min_samples)
        out[i] = np.where(use, med, own).astype(np.float32)
    return out


def denoise_tsdf(scn: C.Scn, P, depth=None, gate=GATE):
    dep = scn.depth if depth is None else depth
    from scipy.spatial import cKDTree
    vbg = C.tsdf_build(scn, P, range(len(scn)), depth=dep)
    pts, nrm, _ = C.tsdf_points(vbg)
    good = np.linalg.norm(nrm, axis=1) > 0.5
    pts, nrm = pts[good], nrm[good]
    tree = cKDTree(pts)
    out = np.array(dep, np.float32)
    for i in range(len(scn)):
        r = C.tsdf_render(pts, nrm, tree, scn, P, i, dep[i])
        own = dep[i]
        okown = C.valid_mask(own, scn.conf[i])
        use = okown & (r > 0) & (np.abs(r - own) < gate)
        out[i] = np.where(use, r, own).astype(np.float32)
    return out


def denoise(scn: C.Scn, P, cfg: dict, depth=None):
    if cfg.get("method", "median") == "tsdf":
        return denoise_tsdf(scn, P, depth)
    return denoise_median(scn, P, int(cfg.get("K", 6)), depth)


def dn_variant(scan_dir, work, P, cfg, info=None, depth=None):
    """Variant with poses P (refinement off) and the denoised depth; returns ArmOut."""
    h = C.H()
    scn = C.load_scn(scan_dir)
    t0 = time.time()
    d2 = denoise(scn, P, cfg, depth)
    dd = C.write_depth_dir(scn, d2, work.parent / "dd_dn")
    out = h.ArmOut(h.make_variant(scan_dir, work, poses=P, depth_dir=dd), pose_refine=False, info=dict(info or {}, dn=dict(cfg, seconds=round(time.time() - t0, 1))))
    return out


@C.register("e_dn")
def arm_e_dn(scan_dir, work, ctx):
    """e_dn: multi-frame re-projection depth denoising on top of R0."""
    return dn_variant(scan_dir, work, C.start_poses(scan_dir, "R0"), C.chosen("e_dn"))


def grid_dn(scan_dir, ctx):
    scn = C.load_scn(scan_dir)
    clean = C.load_clean(scan_dir, scn)
    P = C.start_poses(scan_dir, "R0")
    out = {"none": {"depth_m": C.depth_error(scn, scn.depth, clean), "refused": False, "seconds": 0.0}}
    for K in (4, 6, 10):
        t0 = time.time()
        out[f"K{K}_median"] = {"depth_m": C.depth_error(scn, denoise_median(scn, P, K), clean), "refused": False, "seconds": time.time() - t0}
    t0 = time.time()
    out["tsdf"] = {"depth_m": C.depth_error(scn, denoise_tsdf(scn, P), clean), "refused": False, "seconds": time.time() - t0}
    return out


C.GRIDS["e_dn"] = grid_dn
