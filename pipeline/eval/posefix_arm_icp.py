"""Pose arms a_icp / a_icp_E of the pose + depth refinement study (docs/POSE_DEPTH_REFINE.md section 3.1) and the CORE shared by every posefix_arm_* module
(scan loading, TSDF leave-one-out models, robust ICP, gauge, refusal rule, tuning-grid runner, arm caching).

    python -m eval.posefix_arm_icp grid   --arm NAME --list LIST --out DIR [--shard i --nshards n] [--refit DIR]     (tuning grid by pose / depth error vs GT, no volume run)
    python -m eval.posefix_arm_icp select --arm NAME --out DIR [--write-chosen]                                      (rank-sum selection, writes DIR/<arm>/grid.md, grid.json)

Arms register in the harness registry (`eval.posefix_harness`, `@register`); the harness CLI imports every posefix_arm_* module.

a_icp (frame-to-model point-to-plane robust ICP against the leave-one-out TSDF; all numbers are the pre-registered ones):
  model of frame i = TSDF (voxel 2 mm, truncation 8 mm, max_depth 0.8 m, conf >= 1) of all OTHER frames at their CURRENT poses, rebuilt for every frame (so one pass is Gauss-Seidel: frame i
  sees the updated poses of frames < i); frame cloud voxel-downsampled and matched at voxel 8 / 4 / 2 mm with max correspondence distance 3 x voxel, Tukey scale frac x distance, 20 iterations per
  level, update truncated to the data-constrained directions (Hessian eigenvalue test as posefix_consist.icp_correct); per-frame fitness (share of the finest-level points with a model neighbour
  within 6 mm) below 0.3 or an increase of the robust (Tukey) residual keeps the previous pose; the result is re-gauged (mean camera centre and chordal-mean rotation equal the input's).
  Arm-level refusal (3.0): non-finite poses, or any frame farther than 15 mm / 3 deg from the arm's input poses -> the input poses are kept ("refused").
Implementation choices the pre-registration leaves open (documented, not tuned on volume): K pixel convention of foodscan.loader (principal point -0.5, integer index = pixel centre), +0.5 back for the
VoxelBlockGrid as foodscan.fuse._K; TSDF surface points with weight >= 1 and their gradient normals; fitness / robust residual measured at the finest level against the same LOO model.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
import traceback
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

ARKIT_TO_CV = np.diag([1.0, -1.0, -1.0, 1.0])
MAX_DEPTH = 0.8
MIN_CONF = 1
TSDF_VOXEL = 0.002
TSDF_TRUNC = 0.008
ICP_VOXELS = (0.008, 0.004, 0.002)
ICP_ITERS = 20
SUPPORT_REL = 0.01
FIT_MIN = 0.3
MAX_MOVE_MM = 15.0
MAX_MOVE_DEG = 3.0
CHOSEN_FILE = Path(__file__).with_name("posefix_arm_chosen.json")
DEFAULTS = {"a_icp": {"passes": 3, "frac": 0.4}, "a_icp_E": {"passes": 3, "frac": 0.4},
            "b_pg": {"angle": 45}, "c_col": {"lam": 0.968, "passes": 3}, "e_dn": {"K": 6, "method": "median"},
            "e_bias": {"grid": [16, 12], "smooth": 1.0}, "f3": {"pose_arm": "a_icp"}}


# ------------------------------------------------------------------ harness access (the CLI runs the harness as __main__: register in THAT module's ARMS, not in a second import of it)
def H():
    m = sys.modules.get("__main__")
    if m is not None and hasattr(m, "ARMS") and hasattr(m, "make_variant") and hasattr(m, "shipped_refined_poses"):
        return m
    from eval import posefix_harness
    return posefix_harness


def register(name):
    """Harness @register, tolerant of this module being imported twice (as __main__ by `python -m eval.posefix_arm_icp` and as eval.posefix_arm_icp): the later definition replaces the earlier."""
    h = H()

    def deco(fn):
        h.ARMS[name] = fn
        return fn
    return deco


def chosen(arm: str) -> dict:
    """Hyper-parameters of an arm: the frozen tuning result (posefix_arm_chosen.json, written by `select --write-chosen` from the DEV grid) over the pre-registered defaults."""
    arm = "a_icp" if arm == "a_icp_E" else arm            # a_icp_E reuses the a_icp setting (no separate tuning)
    cfg = dict(DEFAULTS.get(arm, {}))
    if CHOSEN_FILE.exists():
        cfg.update(json.loads(CHOSEN_FILE.read_text()).get(arm, {}))
    return cfg


# ------------------------------------------------------------------ scan data
@dataclass
class Scn:
    dir: Path
    rows: list
    K: np.ndarray            # (n, 3, 3) depth intrinsics, integer index = pixel centre (foodscan.loader convention)
    depth: np.ndarray        # (n, h, w) float32 m
    conf: np.ndarray         # (n, h, w) uint8

    def __len__(self) -> int:
        return len(self.rows)

    @property
    def hw(self):
        return self.depth.shape[1:]

    def with_depth(self, depth):
        return replace(self, depth=np.asarray(depth, np.float32))


def load_scn(scan_dir, depth_sub: str = "depth") -> Scn:
    d = Path(scan_dir)
    rows = [json.loads(ln) for ln in (d / "frames.jsonl").read_text().splitlines() if ln.strip()]
    deps, confs, Ks = [], [], []
    for r in rows:
        i, h, w = int(r["index"]), int(r["depthHeight"]), int(r["depthWidth"])
        deps.append(np.fromfile(d / depth_sub / f"{i:06d}.f32", dtype="<f4").reshape(h, w))
        cp = d / "conf" / f"{i:06d}.u8"
        confs.append(np.fromfile(cp, dtype=np.uint8).reshape(h, w) if cp.exists() else np.full((h, w), 2, np.uint8))
        K = np.array(r["intrinsics"], float).copy()
        K[0] *= w / float(r["imageWidth"])
        K[1] *= h / float(r["imageHeight"])
        K[0, 2] -= 0.5
        K[1, 2] -= 0.5
        Ks.append(K)
    return Scn(d, rows, np.array(Ks), np.array(deps), np.array(confs))


def valid_mask(depth, conf, max_depth=MAX_DEPTH, min_conf=MIN_CONF):
    return np.isfinite(depth) & (depth > 0.02) & (depth < max_depth) & (conf >= min_conf)


def cam_points(scn: Scn, i: int, depth=None, mask=None):
    """OpenCV-camera points of the valid pixels of frame i -> (pts (m, 3), v, u)."""
    dep = scn.depth[i] if depth is None else depth
    ok = valid_mask(dep, scn.conf[i]) if mask is None else mask
    v, u = np.nonzero(ok)
    z = dep[v, u].astype(np.float64)
    K = scn.K[i]
    return np.stack([(u - K[0, 2]) * z / K[0, 0], (v - K[1, 2]) * z / K[1, 1], z], 1), v, u


def to_world(p_cv, c2w):
    """OpenCV-camera points -> world; c2w is the ARKit (camera-to-world, +Y up, -Z forward) pose of frames.jsonl."""
    R = c2w[:3, :3] @ np.diag([1.0, -1.0, -1.0])
    return p_cv @ R.T + c2w[:3, 3]


def to_cam(p_w, c2w):
    R = c2w[:3, :3] @ np.diag([1.0, -1.0, -1.0])
    return (p_w - c2w[:3, 3]) @ R


def voxel_down(p, voxel):
    """Voxel-grid centroids of points (numpy, deterministic); extra columns beyond the first 3 are averaged along."""
    if len(p) == 0:
        return p
    key = np.floor(p[:, :3] / voxel).astype(np.int64)
    key -= key.min(0)
    dims = key.max(0) + 1
    lin = (key[:, 0] * dims[1] + key[:, 1]) * dims[2] + key[:, 2]
    uq, inv = np.unique(lin, return_inverse=True)
    out = np.zeros((len(uq), p.shape[1]))
    np.add.at(out, inv, p)
    return out / np.bincount(inv)[:, None]


def rot_angle_deg(R):
    return float(np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))))


def rotvec_to_R(w):
    th = np.linalg.norm(w)
    if th < 1e-12:
        return np.eye(3)
    k = w / th
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(th) * K + (1 - np.cos(th)) * K @ K


def view_center(P):
    """Least-squares point closest to all optical axes (the orbit's look-at point, a proxy of the dish centre)."""
    A, b = np.zeros((3, 3)), np.zeros(3)
    for T in P:
        d = (T[:3, :3] @ np.diag([1.0, -1.0, -1.0]))[:, 2]
        M = np.eye(3) - np.outer(d, d)
        A += M
        b += M @ T[:3, 3]
    return np.linalg.solve(A, b)


# ------------------------------------------------------------------ TSDF (Open3D VoxelBlockGrid)
def _o3d():
    import open3d as o3d
    return o3d


def tsdf_build(scn: Scn, P, ids, depth=None, gray=None, voxel=TSDF_VOXEL, trunc=TSDF_TRUNC, max_depth=MAX_DEPTH, min_conf=MIN_CONF):
    """TSDF of frames `ids` at poses P (ARKit c2w).  depth: (n, h, w) override of scn.depth.  gray: optional (n, h, w) float intensity, integrated as the colour attribute (coloured ICP)."""
    o3d = _o3d()
    dev = o3d.core.Device("CPU:0")
    names, dts, ch = ["tsdf", "weight"], [o3d.core.float32, o3d.core.float32], [1, 1]
    if gray is not None:
        names.append("color"), dts.append(o3d.core.float32), ch.append(3)
    vbg = o3d.t.geometry.VoxelBlockGrid(attr_names=tuple(names), attr_dtypes=tuple(dts), attr_channels=tuple(ch), voxel_size=voxel, block_resolution=8, block_count=50000, device=dev)
    dep = scn.depth if depth is None else depth
    mult = trunc / voxel
    for i in ids:
        d = np.where(valid_mask(dep[i], scn.conf[i], max_depth, min_conf), dep[i], 0.0).astype(np.float32)
        K = scn.K[i].copy()
        K[0, 2] += 0.5
        K[1, 2] += 0.5
        Kt = o3d.core.Tensor(K, o3d.core.float64)
        E = o3d.core.Tensor(np.linalg.inv(P[i] @ ARKIT_TO_CV), o3d.core.float64)
        di = o3d.t.geometry.Image(o3d.core.Tensor(np.ascontiguousarray(d)))
        blocks = vbg.compute_unique_block_coordinates(di, Kt, E, 1.0, max_depth, mult)
        if gray is None:
            vbg.integrate(blocks, di, Kt, E, 1.0, max_depth, mult)
        else:
            g = np.repeat(gray[i][..., None], 3, 2).astype(np.float32)
            vbg.integrate(blocks, di, o3d.t.geometry.Image(o3d.core.Tensor(np.ascontiguousarray(g))), Kt, Kt, E, 1.0, max_depth, mult)
    return vbg


def tsdf_points(vbg, weight=1.0):
    """Surface points + normals (+ colour intensity when present) of a TSDF as numpy arrays."""
    pc = vbg.extract_point_cloud(weight_threshold=weight, estimated_point_number=-1)
    pts = pc.point.positions.numpy().astype(np.float64)
    nrm = pc.point.normals.numpy().astype(np.float64) if "normals" in pc.point else np.zeros_like(pts)
    col = pc.point.colors.numpy().astype(np.float64)[:, 0] if "colors" in pc.point else None
    return pts, nrm, col


def tsdf_render(pts, nrm, tree, scn: Scn, P, i, depth_i, max_dist=0.004, min_cos=0.2):
    """Depth (h, w) float32 m of the TSDF surface seen from frame i at the pixels where frame i has a measurement (`depth_i`; 0 elsewhere): the pixel ray through the measured point is intersected
    with the local plane (zero-crossing point + gradient normal) of the nearest TSDF surface point within max_dist.  Replaces Open3D ray_cast, which hung intermittently in this environment."""
    h, w = scn.hw
    out = np.zeros((h, w), np.float32)
    ok = valid_mask(depth_i, scn.conf[i])
    v, u = np.nonzero(ok)
    if len(v) == 0:
        return out
    z0 = depth_i[v, u].astype(np.float64)
    K = scn.K[i]
    ray_cv = np.stack([(u - K[0, 2]) / K[0, 0], (v - K[1, 2]) / K[1, 1], np.ones(len(u))], 1)
    R = P[i][:3, :3] @ np.diag([1.0, -1.0, -1.0])
    c = P[i][:3, 3]
    rw = ray_cv @ R.T
    p0 = c + z0[:, None] * rw
    d, j = tree.query(p0, k=1, distance_upper_bound=max_dist)
    good = np.isfinite(d)
    j = np.where(good, j, 0)
    n, q = nrm[j], pts[j]
    den = np.einsum("ij,ij->i", n, rw)
    good &= np.abs(den) * 1.0 > min_cos * np.linalg.norm(rw, axis=1)
    t = np.einsum("ij,ij->i", n, q - c) / np.where(np.abs(den) < 1e-9, 1e-9, den)
    good &= np.isfinite(t) & (t > 0.02)
    out[v[good], u[good]] = t[good].astype(np.float32)
    return out


# ------------------------------------------------------------------ robust ICP
def tukey_w(r, c):
    return np.where(np.abs(r) < c, (1 - (r / c) ** 2) ** 2, 0.0)


def icp_multilevel(srcs, mpts, mnrm, tree, dists, frac, iters=ICP_ITERS, supp_rel=SUPPORT_REL):
    """Robust point-to-plane ICP (Gauss-Newton, Tukey weights, coarse to fine) of per-level world clouds `srcs` onto the model (points, normals, cKDTree) from the identity seed.  The 6-dof update is
    about the level cloud's centroid and truncated to the directions the data constrain (eigenvalue of J^T W J above supp_rel * sum(w)).  Returns (T 4x4 world correction, info)."""
    T = np.eye(4)
    nk, Hlast = 0, None
    for src, md in zip(srcs, dists):
        c = frac * md
        c0 = src.mean(0)
        for _ in range(iters):
            p = src @ T[:3, :3].T + T[:3, 3]
            d, j = tree.query(p, k=1, distance_upper_bound=md)
            ok = np.isfinite(d)
            if ok.sum() < 100:
                break
            q, n, pp = mpts[j[ok]], mnrm[j[ok]], p[ok]
            r = np.einsum("ij,ij->i", n, pp - q)
            w = tukey_w(r, c)
            cc = T[:3, :3] @ c0 + T[:3, 3]
            J = np.concatenate([np.cross(pp - cc, n), n], 1)
            Jw = J * w[:, None]
            Hm, g = Jw.T @ J, -Jw.T @ r
            ev, V = np.linalg.eigh(Hm)
            keep = ev > supp_rel * max(w.sum(), 1.0)
            nk = int(keep.sum())
            Hlast = (ev, V, keep, cc)
            if nk == 0:
                break
            x = V[:, keep] @ ((V[:, keep].T @ g) / ev[keep])
            R = rotvec_to_R(x[:3])
            D = np.eye(4)
            D[:3, :3] = R
            D[:3, 3] = cc - R @ cc + x[3:]
            T = D @ T
            if np.linalg.norm(x[3:]) < 1e-5 and np.linalg.norm(x[:3]) < 1e-4:
                break
    return T, {"n_constrained": nk, "hess": Hlast}


def robust_eval(p, mpts, mnrm, tree, dmax=0.006, frac=0.4):
    """(fitness, robust residual mm^2) of world points p against the model: fitness = share with a model neighbour within dmax; robust residual = mean Tukey rho (scale frac x dmax, no neighbour =
    saturated)."""
    c = frac * dmax
    d, j = tree.query(p, k=1, distance_upper_bound=dmax)
    ok = np.isfinite(d)
    rho = np.full(len(p), c * c / 6.0)
    if ok.any():
        r = np.einsum("ij,ij->i", mnrm[j[ok]], p[ok] - mpts[j[ok]])
        rho[ok] = np.where(np.abs(r) < c, c * c / 6.0 * (1 - (1 - (r / c) ** 2) ** 3), c * c / 6.0)
    return float(ok.mean()), float(rho.mean() * 1e6)


def frame_levels(scn: Scn, i, depth=None, voxels=ICP_VOXELS):
    """Camera-frame (OpenCV) voxel-downsampled clouds of frame i, one per ICP level (pose independent, computed once)."""
    p, _, _ = cam_points(scn, i, None if depth is None else depth[i])
    return [voxel_down(p, v) for v in voxels]


def loo_model(scn, P, i, depth=None, gray=None, voxel=TSDF_VOXEL, trunc=TSDF_TRUNC):
    from scipy.spatial import cKDTree
    ids = [j for j in range(len(scn)) if j != i]
    vbg = tsdf_build(scn, P, ids, depth=depth, gray=gray, voxel=voxel, trunc=trunc)
    pts, nrm, col = tsdf_points(vbg)
    good = np.linalg.norm(nrm, axis=1) > 0.5
    pts, nrm = pts[good], nrm[good]
    return pts, nrm, (col[good] if col is not None else None), cKDTree(pts)


def icp_passes(scn: Scn, P0, passes: int = 3, frac: float = 0.4, depth=None, snapshots=(), register_fn=None, log=None):
    """Gauss-Seidel passes of frame-to-LOO-TSDF registration from P0 (ARKit c2w).  Returns (poses after `passes`, {pass: poses} for `snapshots`, info).
    register_fn(i, P, levels_cam, model) -> (4x4 world correction T) replaces the point-to-plane ICP (used by c_col)."""
    P = np.array(P0, float)
    n = len(scn)
    levels = [frame_levels(scn, i, depth) for i in range(n)]
    snaps, nkeep, nrej_fit, nrej_res, move = {}, 0, 0, 0, []
    dists = tuple(3 * v for v in ICP_VOXELS)
    for ps in range(1, passes + 1):
        for i in range(n):
            mpts, mnrm, mcol, tree = loo_model(scn, P, i, depth)
            srcs = [to_world(lv, P[i]) for lv in levels[i]]
            if register_fn is None:
                T, _ = icp_multilevel(srcs, mpts, mnrm, tree, dists, frac)
            else:
                T = register_fn(i, P, levels[i], (mpts, mnrm, mcol, tree), srcs)
            fine = srcs[-1]
            f0, r0 = robust_eval(fine, mpts, mnrm, tree, dists[-1], frac)
            f1, r1 = robust_eval(fine @ T[:3, :3].T + T[:3, 3], mpts, mnrm, tree, dists[-1], frac)
            if not np.all(np.isfinite(T)) or f1 < FIT_MIN:
                nrej_fit += 1
            elif r1 > r0:
                nrej_res += 1
            else:
                P[i] = T @ P[i]
                nkeep += 1
        if ps in snapshots:
            snaps[ps] = P.copy()
        if log:
            log(f"pass {ps} done")
    info = {"updates_kept": nkeep, "rejected_fitness": nrej_fit, "rejected_residual": nrej_res, "updates_total": passes * n}
    return P, snaps, info


# ------------------------------------------------------------------ gauge + refusal
def chordal_mean_rotation(Rs):
    U, _, Vt = np.linalg.svd(np.sum(Rs, 0))
    R = U @ Vt
    if np.linalg.det(R) < 0:
        U[:, -1] *= -1
        R = U @ Vt
    return R


def regauge(P_new, P_in):
    """Rigid world transform G such that mean camera centre and chordal-mean rotation of G P_new equal those of P_in; returns G P_new."""
    Rg = chordal_mean_rotation(P_in[:, :3, :3]) @ chordal_mean_rotation(P_new[:, :3, :3]).T
    tg = P_in[:, :3, 3].mean(0) - Rg @ P_new[:, :3, 3].mean(0)
    G = np.eye(4)
    G[:3, :3], G[:3, 3] = Rg, tg
    return np.array([G @ T for T in P_new])


def movement(P_new, P_in):
    dt = np.linalg.norm(P_new[:, :3, 3] - P_in[:, :3, 3], axis=1) * 1e3
    dr = np.array([rot_angle_deg(a[:3, :3] @ b[:3, :3].T) for a, b in zip(P_new, P_in)])
    return dt, dr


def finalize(P_new, P_in, max_mm=MAX_MOVE_MM, max_deg=MAX_MOVE_DEG):
    """Re-gauge and apply the arm-level refusal rule.  Returns (poses, info) with info['refused'] and the per-frame movement summary."""
    P_in = np.asarray(P_in, float)
    if P_new is None or not np.all(np.isfinite(P_new)):
        return P_in, {"refused": True, "why": "non-finite"}
    P = regauge(np.asarray(P_new, float), P_in)
    dt, dr = movement(P, P_in)
    info = {"move_t_mm_med": float(np.median(dt)), "move_t_mm_max": float(dt.max()), "move_r_deg_med": float(np.median(dr)), "move_r_deg_max": float(dr.max())}
    if dt.max() > max_mm or dr.max() > max_deg:
        return P_in, dict(info, refused=True, why=f"move {dt.max():.1f} mm / {dr.max():.2f} deg")
    return P, dict(info, refused=False)


# ------------------------------------------------------------------ arm plumbing
def start_poses(scan_dir, start: str = "R0") -> np.ndarray:
    """R0 (the poses the shipped pipeline fuses; on rotation-scaled scans from POSEFIX_REFIT_HALF/<scene>.npz = the pipeline refinement re-run on them) or E (exported)."""
    h = H()
    if start == "E":
        return np.asarray(h.scene_poses(scan_dir)["E"], float)
    vm = Path(scan_dir) / "variant_meta.json"
    if vm.exists() and json.loads(vm.read_text()).get("rot_scale") not in (None, 1.0):
        d = os.environ.get("POSEFIX_REFIT_HALF")
        if not d:
            raise ValueError("rotation-scaled scan: set POSEFIX_REFIT_HALF to the directory of the re-run refinement (<scene>.npz)")
        f = Path(d) / f"{Path(scan_dir).name}.npz"
        z = np.load(f, allow_pickle=False)
        if json.loads(str(z["info"])).get("mode") == "refine":
            return np.asarray(z["refined"], float)
        return np.asarray(h.scene_poses(scan_dir)["E"], float)
    return h.shipped_refined_poses(scan_dir)


def cache_path(arm: str, cfg: dict, ctx: dict) -> Path | None:
    root = os.environ.get("POSEFIX_ARMCACHE")
    if not root:
        return None
    key = hashlib.md5(json.dumps([arm, cfg, ctx.get("rot_scale")], sort_keys=True, default=str).encode()).hexdigest()[:8]
    return Path(root) / f"{arm}_{key}" / f"{ctx['scene']}.npz"


def cached_poses(arm: str, cfg: dict, ctx: dict, scan_dir, compute):
    """Poses of a pose arm for a scene, from the arm cache (POSEFIX_ARMCACHE; combinations reuse the component runs, runtime added back) or computed by compute() -> (poses, info)."""
    cp = cache_path(arm, cfg, ctx)
    if cp is not None and cp.exists():
        z = np.load(cp, allow_pickle=False)
        info = json.loads(str(z["info"]))
        info["cached"] = True
        return np.asarray(z["poses"], float), info
    t0 = time.time()
    P, info = compute()
    info = dict(info, seconds=round(time.time() - t0, 1))
    if cp is not None:
        cp.parent.mkdir(parents=True, exist_ok=True)
        np.savez(cp, poses=P, info=json.dumps(info, default=float))
    return P, info


def pose_out(scan_dir, work, poses, info):
    h = H()
    return h.ArmOut(h.make_variant(scan_dir, work, poses=poses), pose_refine=False, info=info)


# ------------------------------------------------------------------ depth error vs gt/depth_clean (tuning of the depth arms; same definition as posefix_harness.depth_metrics plus a bias-removed variant)
def load_clean(scan_dir, scn: Scn) -> np.ndarray:
    from eval import posefix_harness as _h
    src = _h.source_of(scan_dir)
    h, w = scn.hw
    return np.array([np.fromfile(src / "gt/depth_clean" / f"{int(r['index']):06d}.f32", dtype="<f4").reshape(h, w) for r in scn.rows])


def depth_error(scn: Scn, depth, clean) -> dict:
    """Per frame over pixels valid in both (depth > 0, finite, clean > 0, conf >= 1): median |err| (mm), median signed err (mm), median |err - median err| (bias removed); then the median over frames."""
    ab, bi, de = [], [], []
    for i in range(len(scn)):
        d, c = depth[i], clean[i]
        ok = np.isfinite(d) & (d > 0) & np.isfinite(c) & (c > 0) & (scn.conf[i] >= MIN_CONF)
        e = (d[ok].astype(np.float64) - c[ok]) * 1e3
        ab.append(np.median(np.abs(e)) if len(e) else np.nan)
        bi.append(np.median(e) if len(e) else np.nan)
        de.append(np.median(np.abs(e - np.median(e))) if len(e) else np.nan)
    return {"med_abs_mm": float(np.nanmedian(ab)), "bias_mm": float(np.nanmedian(bi)), "med_abs_debiased_mm": float(np.nanmedian(de))}


def write_depth_dir(scn: Scn, depth, dd) -> Path:
    """dd/depth/*.f32 and dd/smooth_depth/*.f32 (same values; the layout posefix_harness.make_variant reads); the scan's conf/ stays."""
    dd = Path(dd)
    for sub in ("depth", "smooth_depth"):
        (dd / sub).mkdir(parents=True, exist_ok=True)
        for i, r in enumerate(scn.rows):
            np.asarray(depth[i], "<f4").tofile(dd / sub / f"{int(r['index']):06d}.f32")
    return dd


# ------------------------------------------------------------------ the arms
def compute_icp(scan_dir, start: str, passes: int, frac: float, snapshots=()):
    scn = load_scn(scan_dir)
    P0 = start_poses(scan_dir, start)
    P, snaps, info = icp_passes(scn, P0, passes, frac, snapshots=snapshots)
    out, fin = finalize(P, P0)
    return P0, out, {**info, **fin, "start": start, "passes": passes, "frac": frac}, {k: finalize(v, P0)[0] for k, v in snaps.items()}


def _icp_arm(name, start):
    def arm(scan_dir, work, ctx):
        cfg = chosen(name)
        P, info = cached_poses(name, cfg, ctx, scan_dir, lambda: compute_icp(scan_dir, start, int(cfg["passes"]), float(cfg["frac"]))[1:3])
        return pose_out(scan_dir, work, P, info)
    arm.__doc__ = f"{name}: frame-to-LOO-TSDF robust ICP from {'R0 (shipped refinement output)' if start == 'R0' else 'E (exported poses)'}, in-run refinement off."
    return arm


register("a_icp")(_icp_arm("a_icp", "R0"))
register("a_icp_E")(_icp_arm("a_icp_E", "E"))


# ------------------------------------------------------------------ tuning grids
DEPTH_ARMS = ("e_dn", "e_bias")
GRIDS: dict = {}          # arm -> fn(scan_dir, ctx) -> {config_label: {"poses": array | None, "depth_dir": Path | None, "refused": bool, "seconds": float, "info": dict}}


def grid_icp(start):
    def fn(scan_dir, ctx):
        out = {}
        for frac in (0.3, 0.4, 0.6):
            t0 = time.time()
            P0, P, info, snaps = compute_icp(scan_dir, start, 5, frac, snapshots=(2, 3, 5))
            secs = time.time() - t0
            for ps, Q in snaps.items():
                out[f"passes{ps}_frac{frac}"] = {"poses": Q, "refused": bool(np.array_equal(Q, P0)), "seconds": secs * ps / 5, "info": {}}
        return out
    return fn


GRIDS["a_icp"] = grid_icp("R0")


def canonical():
    """The importable copy of this module (the CLI may run it as __main__; the other arm modules register their grids in the imported copy)."""
    import importlib
    return importlib.import_module("eval.posefix_arm_icp")


def read_list(path, shard=0, nshards=1):
    return H().read_list(Path(path), shard, nshards)


def cmd_grid(a):
    h = H()
    h.load_arm_modules()
    if a.refit:
        h.REFIT_DIR = a.refit
    out = Path(a.out) / a.arm
    out.mkdir(parents=True, exist_ok=True)
    for sset, sd in read_list(a.list, a.shard, a.nshards):
        f = out / f"{sd.name}.json"
        if f.exists() and "error" not in json.loads(f.read_text()):
            continue
        t0 = time.time()
        try:
            G = h.scene_poses(sd)["G"]
            res = canonical().GRIDS[a.arm](sd, {"scene": sd.name, "set": sset, "rot_scale": None})
            rec = {"scene": sd.name, "configs": {}}
            for lab, r in res.items():
                m = {}
                if r.get("poses") is not None:
                    pm = h.pose_metrics(r["poses"], G)
                    m.update({k: pm[k] for k in ("rigid_t_med", "rigid_r_med", "raw_t_med", "raw_r_med")})
                if r.get("depth_m") is not None:
                    m["depth"] = r["depth_m"]
                m.update(refused=r.get("refused"), seconds=r.get("seconds"), info=r.get("info"))
                rec["configs"][lab] = m
            rec["seconds_total"] = time.time() - t0
        except Exception as e:                                                                  # noqa: BLE001
            rec = {"scene": sd.name, "error": repr(e), "tb": traceback.format_exc()[-2000:]}
        tmp = f.with_suffix(".tmp")
        tmp.write_text(json.dumps(rec, default=float))
        os.replace(tmp, f)
        print(a.arm, sd.name, "ERROR " + rec["error"] if "error" in rec else f"ok {rec['seconds_total']:.0f}s", flush=True)


def _bootmed(x, B=2000, seed=0):
    from eval import posefix_poseerr as PE
    return PE.boot_median(np.asarray(x, float), B, seed)


def cmd_select(a):
    """Rank-sum selection by pose error (rigid translation + rotation, medians over scenes) for pose arms; by depth error (median |err|, bias-removed = the bias_mm of the same config is reported) for depth arms."""
    recs = [json.loads(p.read_text()) for p in sorted((Path(a.out) / a.arm).glob("s*.json"))]
    bad = [r["scene"] for r in recs if "error" in r]
    recs = [r for r in recs if "error" not in r]
    labs = list(recs[0]["configs"])
    rows = []
    for lab in labs:
        c = [r["configs"][lab] for r in recs]
        row = {"config": lab, "n": len(c), "refused": int(sum(bool(x.get("refused")) for x in c)), "seconds": float(np.median([x.get("seconds") or np.nan for x in c]))}
        if c[0].get("rigid_t_med") is not None and a.arm not in DEPTH_ARMS:
            row["t"] = _bootmed([x["rigid_t_med"] for x in c])
            row["r"] = _bootmed([x["rigid_r_med"] for x in c])
        if c[0].get("depth"):
            row["dabs"] = _bootmed([x["depth"]["med_abs_mm"] for x in c])
            row["dbias"] = _bootmed([x["depth"]["bias_mm"] for x in c])
            row["ddeb"] = _bootmed([x["depth"]["med_abs_debiased_mm"] for x in c])
        rows.append(row)
    if "t" in rows[0]:
        rt = np.argsort(np.argsort([r["t"][0] for r in rows]))
        rr = np.argsort(np.argsort([r["r"][0] for r in rows]))
        for r, x, y in zip(rows, rt, rr):
            r["ranksum"] = int(x + y)
        key = lambda r: (r["ranksum"], r["t"][0] + r["r"][0])                                    # noqa: E731
    else:
        dk = "ddeb" if a.arm == "e_bias" else "dabs"             # e_bias: bias-removed error (pre-registered); e_dn: median |error|
        key = lambda r: r[dk][0]                                                                  # noqa: E731
    best = min([r for r in rows if r["config"] != "none"], key=key)
    L = [f"# Tuning grid {a.arm} (DEV, n = {rows[0]['n']} scenes, errors vs GT; volume not used){'  ERRORED: ' + ', '.join(bad) if bad else ''}\n"]
    f = lambda t, d=2: f"{t[0]:.{d}f} [{t[1]:.{d}f}, {t[2]:.{d}f}]"                           # noqa: E731
    if "t" in rows[0]:
        L += ["| config | rigid t mm | rigid r deg | rank sum | refused scenes | s/scene |", "|---|---|---|---|---|---|"]
        for r in rows:
            L.append(f"| {r['config']}{' **chosen**' if r is best else ''} | {f(r['t'])} | {f(r['r'], 3)} | {r['ranksum']} | {r['refused']} | {r['seconds']:.0f} |")
    else:
        L += ["| config | depth med abs mm | depth bias mm | bias-removed med abs mm | refused | s/scene |", "|---|---|---|---|---|---|"]
        for r in rows:
            L.append(f"| {r['config']}{' **chosen**' if r is best else ''} | {f(r['dabs'])} | {f(r['dbias'])} | {f(r['ddeb'])} | {r['refused']} | {r['seconds']:.0f} |")
    (Path(a.out) / a.arm / "grid.md").write_text("\n".join(L) + "\n")
    (Path(a.out) / a.arm / "grid.json").write_text(json.dumps({"rows": rows, "best": best["config"]}, default=float, indent=1))
    print("\n".join(L), "\nBEST", best["config"])
    if a.write_chosen:
        cfg = parse_config(a.arm, best["config"])
        cur = json.loads(CHOSEN_FILE.read_text()) if CHOSEN_FILE.exists() else {}
        cur[a.arm] = cfg
        CHOSEN_FILE.write_text(json.dumps(cur, indent=1, sort_keys=True) + "\n")
        print("wrote", CHOSEN_FILE, cfg)


def parse_config(arm: str, label: str) -> dict:
    """Inverse of the grid labels: 'passes3_frac0.4' -> {'passes': 3, 'frac': 0.4}; 'K6_median', 'grid16x12_smooth1', 'angle45', 'lam0.968'."""
    out: dict = {}
    for tok in label.split("_"):
        if tok.startswith("passes"):
            out["passes"] = int(tok[6:])
        elif tok.startswith("frac"):
            out["frac"] = float(tok[4:])
        elif tok.startswith("angle"):
            out["angle"] = int(tok[5:])
        elif tok.startswith("lam"):
            out["lam"] = float(tok[3:])
        elif tok.startswith("K"):
            out["K"] = int(tok[1:])
        elif tok in ("median", "tsdf"):
            out["method"] = tok
        elif tok.startswith("grid"):
            out["grid"] = [int(x) for x in tok[4:].split("x")]
        elif tok.startswith("smooth"):
            out["smooth"] = float(tok[6:])
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("grid")
    p.add_argument("--arm", required=True); p.add_argument("--list", type=Path, required=True); p.add_argument("--out", type=Path, required=True)
    p.add_argument("--shard", type=int, default=0); p.add_argument("--nshards", type=int, default=1); p.add_argument("--refit", default=None)
    p = sp.add_parser("select")
    p.add_argument("--arm", required=True); p.add_argument("--out", type=Path, required=True); p.add_argument("--write-chosen", action="store_true")
    a = ap.parse_args(argv)
    {"grid": cmd_grid, "select": cmd_select}[a.cmd](a)


if __name__ == "__main__":
    main()
