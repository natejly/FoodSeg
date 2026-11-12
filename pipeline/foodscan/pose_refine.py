"""Texture-free multi-view depth pose refinement (opt-in, run_meal --pose-refine), with a held-out self-check.

    P, info = pose_refine(scan)      # {frame.index: 4x4 camera-to-world (OpenCV)}, diagnostics; info["mode"] in refine | refused | none

All frames are registered to each other at once (pose graph, Gauss-Newton, no texture): every pair of views contributes point-to-plane
correspondences between their denoised depth points (local-plane fit, so 2.8 mm pixel noise is averaged out), a robust kernel and a
shrinking correspondence gate. Table points fix height and tilt; the object's own surfaces seen from several sides fix the in-plane
translation and yaw (points above the table plane get `w_obj` times the weight). Consecutive frames are tied by a smoothness prior on
the world-frame pose delta (ARKit drift is a smooth walk) and every frame by a weak absolute prior, so frames that see only table stay put.

Self-check: a fraction of the view PAIRS is held out of the fit; the corrected poses are kept only if the truncated point-to-plane
residual on those pairs drops by `min_gain` (whole cloud) and does not rise on the object points; min_gain 0.30 was set on the NV-3D clean DEV half (refining
correct poses gives gains <= 0.23 there, drifted scans 0.3-0.9), and no frame moved more than `max_shift` / `max_rot`.
Otherwise the original poses come back (mode "refused"). Deterministic: fixed pair folds, no random draws except the seeded plane fit.

Opt-in with masks (kwargs masks=food_masks(...), run_meal --pose-refine-kw '{"use_masks":true,...}'): w_sil > 0 adds a visual-hull term (food points of
view a must project inside view b's food mask, hinge on the outside distance, same pair folds) and rule="object" replaces the table-dominated accept test
by held-out object-region gains (food-point depth residual, silhouette residual). Best setting found on NV-3D drifted DEV (results/nv3d/e2e/POSE_REFINE.md,
2026-11-11): raw=True, stride=2, win=5, w_sil=1, w_obj=1, rule="object". Defaults are unchanged (w_sil=0, rule="depth", window-mean points).

Runtime (2026-11-11, results/nv3d/e2e/POSE_REFINE.md "Runtime"): the solver is nearest-neighbour bound. The default path is bit-identical to the
original but batches queries per target tree, skips the final fit when the held-out gains already refuse, merges the acceptance residual passes and
splits each query over `workers` threads (default 2). solve_stride / reuse_corr / warm_final / iters_per_gate / step_tol / fit_kw are OPT-IN
approximations (3-5x faster) that change volumes by more than the +-0.1 pp bar, so none is a default.

Noise robustness (2026-11-11, results/nv3d/e2e/POSE_REFINE.md "Noise robustness"; OPT-IN, noise_adapt=True): the millimetre constants were set for ~2.8 mm
depth noise. noise_adapt measures the scan's own per-ray depth noise sigma_hat (view_noise: per-view plane-fit residual in camera frame, no pose needed,
sees correlated noise) and scales them by rho = max(1, sigma_hat / SIGMA_REF): correspondence gates, robust-kernel scale, residual weight (sig_d), planarity
gate, object height, held-out metric truncation, and the silhouette hinge tolerance (tol_sil * rho**sil_pow, sil_pow 2: the one-sided hinge on noisy points
otherwise shrinks the object, +1.3..1.9 mm breathing at 5 mm noise); the accept thresholds on food gain are divided by rho and the silhouette check becomes an
absolute slack (10 % of the tolerance). rho == 1 (sigma_hat <= 2.8 mm) leaves every number as it was.

Frame anchoring (2026-11-11, results/nv3d/e2e/POSE_REFINE.md "Frame anchoring"): the solve has a free global rigid transform. On real scan 20261017_212836 the
noise-adapted solution carried 4.2 deg / 24 mm of it (3.3 deg off gravity), so the support-plane fit fell back to the gravity plane and the carve's noise
estimate read 12.9 mm (carving off). `_anchor` removes it at the end (best rigid alignment to the input poses, `anchor=True`, default): relative poses are
untouched, the mean camera pose and the gravity direction stay those of the input.
"""
from __future__ import annotations

import time
import zlib
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import binary_erosion, distance_transform_edt, map_coordinates, uniform_filter
from scipy.spatial import cKDTree

from .volume import fit_support_plane_info


def _rodrigues(w: np.ndarray) -> np.ndarray:
    th = np.linalg.norm(w)
    if th < 1e-12:
        return np.eye(3)
    k = w / th
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(th) * K + (1 - np.cos(th)) * K @ K


def _depth_points(depth: np.ndarray, K: np.ndarray, stride: int = 4, win: int = 9, max_planarity: float = 0.08, raw: bool = False, thick: float = 0.0045):
    """Camera-frame (OpenCV) denoised points + normals on a stride grid. Window mean position, smallest-eigenvector normal,
    rejected where the window is not a clean plane patch (depth edge, hole, curvature)."""
    h, w = depth.shape
    v, u = np.mgrid[0:h, 0:w]
    ok = depth > 0
    z = np.where(ok, depth, 0.0).astype(np.float64)
    P = np.stack([(u - K[0, 2]) / K[0, 0] * z, (v - K[1, 2]) / K[1, 1] * z, z], -1) * ok[..., None]
    m = uniform_filter(ok.astype(np.float64), win, mode="constant")
    sel = (slice(win // 2, h, stride), slice(win // 2, w, stride))
    full = m[sel] > 0.95
    mu = np.stack([uniform_filter(P[..., a], win, mode="constant")[sel] for a in range(3)], -1) / np.maximum(m[sel], 1e-9)[..., None]
    C = np.empty(mu.shape[:2] + (3, 3))
    for a in range(3):
        for b in range(a, 3):
            C[..., a, b] = C[..., b, a] = uniform_filter(P[..., a] * P[..., b], win, mode="constant")[sel] / np.maximum(m[sel], 1e-9) - mu[..., a] * mu[..., b]
    idx = np.nonzero(full)
    if raw:      # unsmoothed pixel positions (no window-mean bias on curved surfaces); the window still gives the normal and the planarity gate
        mu = P[sel]
    C, mu = C[idx], mu[idx]
    lam, vec = np.linalg.eigh(C)
    n = vec[..., 0]
    n = n * np.where((n * mu).sum(1) > 0, -1.0, 1.0)[:, None]                        # facing the camera
    good = lam[:, 0] < max_planarity * np.maximum(lam[:, 2], 1e-12)                  # smallest eigenvalue small vs the largest
    good &= lam[:, 0] < (thick ** 2)                                            # thickness std below 4.5 mm (noise alone is ~2.8 mm); `thick` scales with the noise (noise_adapt)
    return mu[good], n[good]


ADAPT_PARTS = ("gates", "kernel", "weight", "thick", "metrics", "sil", "accept")      # what noise_adapt=True scales with rho (see refine_arrays)
SIGMA_REF = 0.0028      # m: the depth noise the fixed millimetre constants of this solver were designed for (pixel noise of the NV-3D / MF3D renders, see POSE_REFINE.md)


def view_noise(depth: np.ndarray, K: np.ndarray, stride: int = 4, tol: float = 0.015, iters: int = 80, min_inliers: int = 500):
    """Per-ray depth noise (m) of ONE view, measured in the camera frame without any pose: robust spread (1.4826 x MAD about zero) of the signed distance of
    the depth points to the view's dominant plane (the table; RANSAC, tol 15 mm, deterministic generator). Unlike the carve's table-residual sigma_hat
    it contains no pose drift, and unlike a local patch thickness it sees spatially correlated noise too (residuals are converted to depth units, so
    the viewing angle does not matter). None if no plane with `min_inliers` points."""
    h, w = depth.shape
    v, u = np.mgrid[0:h:stride, 0:w:stride]
    z = depth[::stride, ::stride]
    ok = z > 0
    P = np.stack([(u - K[0, 2]) / K[0, 0] * z, (v - K[1, 2]) / K[1, 1] * z, z], -1)[ok]
    ray = P / P[:, 2:3]      # (x/z, y/z, 1): d(plane distance) / d(depth) = n . ray, so a depth error e shows up as e * (n . ray) on the plane
    if len(P) < min_inliers:
        return None
    rng = np.random.default_rng(0)
    best, bn = None, 0
    for _ in range(iters):
        q = P[rng.choice(len(P), 3, replace=False)]
        n = np.cross(q[1] - q[0], q[2] - q[0])
        nn = np.linalg.norm(n)
        if nn < 1e-12:
            continue
        n = n / nn
        m = int((np.abs((P - q[0]) @ n) < tol).sum())
        if m > bn:
            best, bn = (n, q[0]), m
    if best is None or bn < min_inliers:
        return None
    n, p0 = best
    inl = P[np.abs((P - p0) @ n) < tol]
    c = inl.mean(0)
    n = np.linalg.svd(inl - c, full_matrices=False)[2][2]
    sl = ray @ n
    r = ((P - c) @ n)[np.abs(sl) > 0.25] / sl[np.abs(sl) > 0.25]        # residual in depth units, near-grazing rays dropped
    r = r[np.abs(r) < tol]
    return float(1.4826 * np.median(np.abs(r))) if len(r) >= min_inliers else None


def scan_noise(frames, max_depth: float = 0.8, min_conf: int = 1):
    """Median per-view noise (m) over the frames, or None."""
    s = [view_noise(f.masked_depth(min_conf=min_conf, max_depth=max_depth), f.K_depth) for f in frames]
    s = [x for x in s if x is not None]
    return float(np.median(s)) if s else None


def food_masks(masks_dir, frames) -> dict:
    """{frame.index: bool food map} from a masks dir of label PNGs (NNNNNN.png): food = any label except 0 / clutter 253 / container 254."""
    out = {}
    for f in frames:
        pth = Path(masks_dir) / f"{f.index:06d}.png"
        if pth.exists():
            m = np.asarray(Image.open(pth))
            out[f.index] = (m > 0) & (m < 253)
    return out


def _mask_view(f, m, erode: int = 3, dmax: float = 300.0):
    """Silhouette data of one view: outside-distance field (mask px) with its gradient, intrinsics in mask index coordinates."""
    mh, mw = m.shape
    sx, sy = mw / f.rgb_size[0], mh / f.rgb_size[1]
    K = f.K_rgb
    km = (K[0, 0] * sx, K[1, 1] * sy, K[0, 2] * sx - 0.5, K[1, 2] * sy - 0.5)      # ARKit pixel corner convention -> array index centre
    dist = np.minimum(distance_transform_edt(~m), dmax).astype(np.float32)
    gv, gu = np.gradient(dist)
    return dict(m=m, core=binary_erosion(m, iterations=erode) if erode else m, dist=dist, gu=gu, gv=gv, km=km)


def _project(pc, km):
    z = np.maximum(pc[:, 2], 1e-6)
    return km[0] * pc[:, 0] / z + km[2], km[1] * pc[:, 1] / z + km[3], z


def _prepare(frames, plane, stride: int, max_depth: float, min_conf: int, win: int = 9, raw: bool = False, masks: dict | None = None, thick: float = 0.0045):
    views = []
    for f in frames:
        d = f.masked_depth(min_conf=min_conf, max_depth=max_depth)
        p, n = _depth_points(d, f.K_depth, stride, win, raw=raw, thick=thick)
        v = dict(p=p, n=n, T=np.array(f.T_cw, float))
        if masks is not None and f.index in masks:
            mv = _mask_view(f, masks[f.index])
            u, w, _ = _project(p, mv["km"])
            ui, wi = np.rint(u).astype(int), np.rint(w).astype(int)
            h, ww = mv["core"].shape
            ok = (ui >= 0) & (ui < ww) & (wi >= 0) & (wi < h)
            fl = np.zeros(len(p), bool)
            fl[ok] = mv["core"][wi[ok], ui[ok]]
            v.update(sil=mv, food=fl)
        views.append(v)
    return views


def _strided(views, s):
    """Views with every s-th point (and food flag) kept, for the solvers; s == 1 returns the views themselves."""
    if s == 1:
        return views
    return [dict(v, p=v["p"][::s], n=v["n"][::s], **({"food": v["food"][::s]} if "food" in v else {})) for v in views]


def _world(views, poses):
    out = []
    for v, T in zip(views, poses):
        out.append((v["p"] @ T[:3, :3].T + T[:3, 3], v["n"] @ T[:3, :3].T))
    return out


def _fold(i: int, j: int, key: int, frac: float) -> bool:
    return (zlib.crc32(f"{key}:{i}:{j}".encode()) % 1000) < frac * 1000


def _pairs(n: int, max_pairs: int | None = None):
    return [(i, j) for i in range(n) for j in range(i + 1, n)]


def _cross(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Row-wise cross product, the same arithmetic as np.cross for (m, 3) inputs without its per-call overhead."""
    return np.stack([a[:, 1] * b[:, 2] - a[:, 2] * b[:, 1], a[:, 2] * b[:, 0] - a[:, 0] * b[:, 2], a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]], 1)


def _trees(W):
    # leafsize 32: ~25% faster queries than the default 16 on 12k-point clouds; the nearest neighbour is the same (tested)
    return [cKDTree(w[0], leafsize=32) for w in W]


def _nn_groups(trees, pts, pairs, radius, workers=1):
    """Nearest neighbour (within `radius`) of every point cloud pts[a] in tree b for both directions of every pair, one batched query per
    target tree b (all the clouds paired with b concatenated). Yields (a, b, d, k) with d = inf where nothing is in range. Per-point results
    are those of an individual trees[b].query(pts[a]) call; `workers` only splits the points of a query over threads (deterministic)."""
    by_b = {}
    for i, j in pairs:
        by_b.setdefault(j, []).append(i)
        by_b.setdefault(i, []).append(j)
    for b, As in by_b.items():
        q = pts[As[0]] if len(As) == 1 else np.concatenate([pts[a] for a in As])
        d, k = trees[b].query(q, distance_upper_bound=radius, workers=workers)
        o = 0
        for a in As:
            m = len(pts[a])
            yield a, b, d[o:o + m], k[o:o + m]
            o += m


def _residual_metrics(W, pairs, plane_n, plane_d, trunc=0.008, radius=0.012, obj_h=0.004, food=None, workers=1):
    """Truncated RMS of point-to-plane distance over both directions of the given pairs, from ONE pass of nearest-neighbour queries:
    (all points, obj-height points, n) and, if food (list of bool per view) is given, also (all, food points, n) as a second triple.
    Object points = more than obj_h above the table plane, or mask-labelled food points."""
    trees = _trees(W)
    pts = [w[0] for w in W]
    part = {}
    for a, b, d, k in _nn_groups(trees, pts, pairs, radius, workers):
        ok = np.isfinite(d)
        ok[ok] = (W[a][1][ok] * W[b][1][k[ok]]).sum(1) > 0.8
        if not ok.any():
            continue
        x = W[a][0][ok]
        r = np.abs(((x - W[b][0][k[ok]]) * W[b][1][k[ok]]).sum(1))
        r = np.minimum(r, trunc)
        r2 = r ** 2
        ob = x @ plane_n + plane_d > obj_h
        fd = None if food is None else food[a][ok]
        part[(a, b)] = (float(r2.sum()), len(r), float(r2[ob].sum()), int(ob.sum()),
                        None if fd is None else (float(r2[fd].sum()), int(fd.sum())))
    se, ne, so, no, sf, nf = 0.0, 0, 0.0, 0, 0.0, 0
    for i, j in pairs:
        for key in ((i, j), (j, i)):
            t = part.get(key)
            if t is None:
                continue
            se += t[0]; ne += t[1]; so += t[2]; no += t[3]
            if t[4] is not None:
                sf += t[4][0]; nf += t[4][1]
    out = (np.sqrt(se / max(ne, 1)), np.sqrt(so / max(no, 1)), no)
    if food is None:
        return out
    return out, (np.sqrt(se / max(ne, 1)), np.sqrt(sf / max(nf, 1)), nf)


def _residual_metric(W, pairs, plane_n, plane_d, trunc=0.008, radius=0.012, obj_h=0.004, food=None):
    """Single-triple view of _residual_metrics (kept for the diagnostics scripts): (all, object, n_obj); object = food-labelled if food given."""
    r = _residual_metrics(W, pairs, plane_n, plane_d, trunc, radius, obj_h, food)
    return r if food is None else r[1]


def _sil_residuals(views, W, pairs, tol, both=True):
    """Visual-hull consistency: food points of view a (world coords from W) must project inside view b's food mask. Yields (a, b, x_world, view b)."""
    for i, j in pairs:
        for a, b in ((i, j), (j, i)) if both else ((i, j),):
            va, vb = views[a], views[b]
            if "food" not in va or "sil" not in vb or not va["food"].any():
                continue
            yield a, b, W[a][0][va["food"]], vb


def _sil_eval(vb, Pb, x, tol, grad=True):
    """For world points x and camera pose Pb (camera-to-world): outside-mask residual in metres (+ its world gradient)."""
    R, t = Pb[:3, :3], Pb[:3, 3]
    pc = (x - t) @ R
    u, v, z = _project(pc, vb["sil"]["km"])
    h, w = vb["sil"]["dist"].shape
    ins = (pc[:, 2] > 0.05) & (u > 1) & (u < w - 2) & (v > 1) & (v < h - 2)
    d = np.zeros(len(x)); gu = np.zeros(len(x)); gv = np.zeros(len(x))
    if ins.any():
        c = np.stack([v[ins], u[ins]])
        d[ins] = map_coordinates(vb["sil"]["dist"], c, order=1)
        if grad:
            gu[ins] = map_coordinates(vb["sil"]["gu"], c, order=1); gv[ins] = map_coordinates(vb["sil"]["gv"], c, order=1)
    fx, fy = vb["sil"]["km"][0], vb["sil"]["km"][1]
    r = np.maximum(d * z / fx - tol, 0.0)
    r[~ins] = 0.0
    if not grad:
        return r, ins, None
    # r = d * z / fx ; dd/dpc = (gu fx/z, gv fy/z, -(gu fx pc0 + gv fy pc1)/z^2) ; z-dependence of the scale ignored
    gpc = np.stack([gu * fx / z, gv * fy / z, -(gu * fx * pc[:, 0] + gv * fy * pc[:, 1]) / z ** 2], 1) * (z / fx)[:, None]
    Jx = gpc @ R.T                       # d r / d x_world (pc = R^T (x - t))
    Jx[(r <= 0) | ~ins] = 0.0
    return r, ins, Jx


def _sil_metric(views, W, P, pairs, tol=0.0015, trunc=0.008):
    """Held-out silhouette residual: truncated RMS over all (in-frame) food points of the outside distance (m), the share of points
    more than `tol` outside, and the number of points."""
    se, nv, n = 0.0, 0, 0
    for a, b, x, vb in _sil_residuals(views, W, pairs, tol):
        r, ins, _ = _sil_eval(vb, P[b], x, tol, grad=False)
        r = np.minimum(r, trunc)[ins]
        se += float((r ** 2).sum()); nv += int((r > 0).sum()); n += len(r)
    return np.sqrt(se / max(n, 1)), nv / max(n, 1), n


def _match(Ca, Cb, d, k):
    """Indices (into cloud a, into cloud b) of the in-range, normal-compatible matches of a nearest-neighbour query, or None if < 20."""
    ia = np.flatnonzero(np.isfinite(d))
    if len(ia) < 20:
        return None
    kk = k[ia]
    cm = (Ca[ia, 3:] * Cb[kk, 3:]).sum(1) > 0.8
    if cm.sum() < 20:
        return None
    return ia[cm], kk[cm]


def _pair_block(A, B, plane_n, plane_d, obj_h, w_obj, sig_d, huber, c0):
    """Normal-equation contribution (Haa, Hbb, Hab, ga, gb) of matched rows A (cloud a) / B (cloud b), rows [pos | normal]."""
    xa, yb, nb = (np.ascontiguousarray(A[:, :3]), np.ascontiguousarray(B[:, :3]), np.ascontiguousarray(B[:, 3:]))
    r = ((xa - yb) * nb).sum(1)
    wgt = 1.0 / (1.0 + (r / huber) ** 2)
    wgt = wgt * np.where(xa @ plane_n + plane_d > obj_h, w_obj, 1.0) / sig_d ** 2
    m = len(xa)
    Ja = np.empty((m, 6)); Ja[:, :3] = _cross(xa - c0, nb); Ja[:, 3:] = nb
    Jb = np.empty((m, 6)); Jb[:, :3] = -_cross(yb - c0, nb); Jb[:, 3:] = -nb
    Jaw = Ja * wgt[:, None]
    return Jaw.T @ Ja, (Jb * wgt[:, None]).T @ Jb, Jaw.T @ Jb, Ja.T @ (wgt * r), Jb.T @ (wgt * r)


def _solve(views, P0, pairs, c0, plane_n, plane_d, gates, w_obj, sig_d, huber, sig_step, sig_abs, obj_h, iters_per_gate=3, sil=None, sig_abs_h=None,
           workers=1, trace=None, step_tol=2e-5, reuse_corr=False, init=None):
    """Gauss-Newton over per-frame world-frame deltas (omega, tau) about c0: x' = x + omega x (x - c0) + tau.
    Defaults reproduce the original solver exactly. Opt-in approximations: step_tol (stop a gate's iterations once every step is below it, m / rad),
    reuse_corr (nearest-neighbour matches are searched at the first iteration of a gate only, later iterations re-evaluate the same matches),
    init = (poses, X) to continue from a previous solution instead of P0."""
    n = len(views)
    P = [T.copy() for T in (P0 if init is None else init[0])]
    X = np.zeros((n, 6)) if init is None else np.array(init[1], float)
    lam_lm = 1e-3
    for gate in gates:
        cache = {}
        for it in range(iters_per_gate):
            W = _world(views, P)
            C = [np.hstack(w) for w in W]
            H = np.zeros((6 * n, 6 * n)); g = np.zeros(6 * n)
            blk = {}      # per directed pair, then summed in the original pair order (bit-identical H, g)
            if reuse_corr and it > 0:
                for (a, b), (ia, kk) in cache.items():
                    blk[(a, b)] = _pair_block(C[a][ia], C[b][kk], plane_n, plane_d, obj_h, w_obj, sig_d, huber, c0)
            else:
                trees = _trees(W)
                for a, b, d, k in _nn_groups(trees, [w[0] for w in W], pairs, gate, workers):
                    mt = _match(C[a], C[b], d, k)
                    if mt is not None:
                        blk[(a, b)] = _pair_block(C[a][mt[0]], C[b][mt[1]], plane_n, plane_d, obj_h, w_obj, sig_d, huber, c0)
                        if reuse_corr:
                            cache[(a, b)] = mt
            for i, j in pairs:
                for a, b in ((i, j), (j, i)):
                    t = blk.get((a, b))
                    if t is None:
                        continue
                    sa, sb = slice(6 * a, 6 * a + 6), slice(6 * b, 6 * b + 6)
                    Haa, Hbb, Hab, ga, gb = t
                    H[sa, sa] += Haa; H[sb, sb] += Hbb; H[sa, sb] += Hab; H[sb, sa] += Hab.T
                    g[sa] += ga; g[sb] += gb
            if sil:      # silhouette term: weight w, scale sig (m), tolerance tol (m)
                for a, b, x, vb in _sil_residuals(views, W, pairs, sil["tol"]):
                    r, ins, Jx = _sil_eval(vb, P[b], x, sil["tol"])
                    act = r > 0
                    if act.sum() < 5:
                        continue
                    r, Jx, xa = r[act], Jx[act], x[act]
                    wgt = sil["w"] / sil["sig"] ** 2 / (1.0 + (r / sil["huber"]) ** 2)
                    Jc = np.c_[_cross(xa - c0, Jx), Jx]
                    sa, sb = slice(6 * a, 6 * a + 6), slice(6 * b, 6 * b + 6)
                    Hh = (Jc * wgt[:, None]).T @ Jc; Hab = -Hh
                    H[sa, sa] += Hh; H[sb, sb] += Hh; H[sa, sb] += Hab; H[sb, sa] += Hab.T
                    g[sa] += Jc.T @ (wgt * r); g[sb] -= Jc.T @ (wgt * r)
            # smoothness (consecutive world-frame deltas) and weak absolute prior, per component (omega rad, tau m)
            sc = np.r_[np.full(3, np.radians(sig_step[1])), np.full(3, sig_step[0])]
            ab = np.r_[np.full(3, np.radians(sig_abs[1])), np.full(3, sig_abs[0])]
            for a in range(n - 1):
                for c in range(6):
                    ia, ib = 6 * a + c, 6 * (a + 1) + c
                    w = 1.0 / sc[c] ** 2
                    dx = X[a + 1, c] - X[a, c]
                    H[ia, ia] += w; H[ib, ib] += w; H[ia, ib] -= w; H[ib, ia] -= w
                    g[ia] -= w * dx; g[ib] += w * dx
            for a in range(n):
                for c in range(6):
                    H[6 * a + c, 6 * a + c] += 1.0 / ab[c] ** 2
                    g[6 * a + c] += X[a, c] / ab[c] ** 2
            if sig_abs_h:      # extra HORIZONTAL-only absolute prior (metres): where the object geometry does not pin a frame's in-plane position (small /
                Ph = (np.eye(3) - np.outer(plane_n, plane_n)) / sig_abs_h ** 2      # flat items) it stays at its ARKit value instead of random-walking
                for a in range(n):
                    sl = slice(6 * a + 3, 6 * a + 6)
                    H[sl, sl] += Ph; g[sl] += Ph @ X[a, 3:]
            dlt = np.linalg.solve(H + lam_lm * np.diag(np.diag(H) + 1e-9), -g).reshape(n, 6)
            X += dlt
            for a in range(n):
                Rd = _rodrigues(dlt[a, :3])
                Td = np.eye(4); Td[:3, :3] = Rd; Td[:3, 3] = c0 - Rd @ c0 + dlt[a, 3:]
                P[a] = Td @ P[a]
            if trace is not None:
                trace.append((gate, float(np.abs(dlt[:, 3:]).max()), float(np.abs(dlt[:, :3]).max()), len(blk)))
            if np.abs(dlt[:, 3:]).max() < step_tol and np.abs(dlt[:, :3]).max() < step_tol:
                break
    return P, X


def _anchor(P, P0):
    """Remove the global rigid component of the refinement: the solve is free in a global rotation + translation (every residual is relative: view-to-view
    point-to-plane, silhouettes; the absolute prior is only 3 cm / 3 deg per frame), and the looser noise-adapted constraints let the whole camera set drift
    (real scan 20261017_212836, rho 1.6: 4.2 deg / 24 mm, 3.3 deg of it off gravity, so the table left the 2 deg window of the support-plane fit and the
    carve's noise estimate read 12.9 mm). Fit the one world-frame rigid F with F P0_i ~ P_i (rotation = chordal mean of R_i R0_i^T, translation from the
    camera-centre means) and return F^-1 P_i: mean camera pose and the gravity direction stay those of the input; relative poses are unchanged."""
    R = np.einsum("nij,nkj->nik", np.array([T[:3, :3] for T in P]), np.array([T[:3, :3] for T in P0])).sum(0)
    U, _, Vt = np.linalg.svd(R)
    R = U @ np.diag([1.0, 1.0, np.linalg.det(U @ Vt)]) @ Vt
    t = np.mean([T[:3, 3] for T in P], 0) - R @ np.mean([T[:3, 3] for T in P0], 0)
    Fi = np.eye(4); Fi[:3, :3] = R.T; Fi[:3, 3] = -R.T @ t
    Q = [Fi @ T for T in P]
    mv = np.array([np.linalg.norm(q[:3, 3] - p[:3, 3]) for q, p in zip(Q, P0)])
    rv = np.array([np.degrees(np.arccos(np.clip((np.trace(q[:3, :3] @ p[:3, :3].T) - 1) / 2, -1, 1))) for q, p in zip(Q, P0)])
    g = dict(gauge_rot_deg=float(np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1)))), gauge_shift_mm=float(1e3 * np.linalg.norm(t)),
             move_rel_mm_med=float(1e3 * np.median(mv)), move_rel_mm_max=float(1e3 * mv.max()), rot_rel_deg_max=float(rv.max()))
    return Q, g


def refine_arrays(views, P0, plane_n, plane_d, c0, holdout=0.25, key=0, min_gain=0.30, max_shift=0.05, max_rot_deg=8.0,
                  gates=(0.02, 0.012, 0.008, 0.006), w_obj=3.0, sig_d=0.004, huber=0.004, sig_step=(0.004, 0.4), sig_abs=(0.03, 3.0),
                  obj_h=0.004, force=False, w_sil=0.0, sig_sil=0.0015, tol_sil=0.0015, huber_sil=0.003, rule="depth",
                  min_gain_sil=0.0, min_gain_food=0.10, min_gain_all=0.03, sig_abs_h=None, workers=2,
                  solve_stride=1, iters_per_gate=3, step_tol=2e-5, reuse_corr=False, fit_kw=None, warm_final=0, rho=1.0, adapt=ADAPT_PARTS, sil_pow=2.0, sil_slack=0.1, anchor=True):
    """Core on prepared views (dicts with camera-frame p, n, optionally food / sil from masks) and initial camera-to-world poses.
    w_sil > 0 adds the silhouette term to the solver. rule "depth" = the original accept rule (whole-cloud residual gain >= min_gain);
    rule "object" (needs masks) = held-out OBJECT-region checks only: food-point depth residual gain >= min_gain_food and silhouette
    residual gain >= min_gain_sil, and the table-dominated whole-cloud gain only has to reach the small min_gain_all (0.10 / 0.0 / 0.03 were set on
    the clean NV-3D + MF3D dev halves with raw points: clean gains <= 0.03, drifted dev p10 0.23). Returns (poses, info).
    workers: threads of each nearest-neighbour query (results independent of it; explicit and small on purpose).
    Opt-in approximations (defaults = the exact original solver; the acceptance metrics always use every point): solve_stride (use every s-th point of
    each view inside the solvers), iters_per_gate / step_tol / reuse_corr (see _solve), fit_kw (dict overriding solve_stride / iters_per_gate /
    step_tol / reuse_corr for the held-out solve only), warm_final = m > 0 (the final solve continues from the held-out solution over the last m gates)."""
    ro = {k: (rho if k in adapt else 1.0) for k in ADAPT_PARTS}      # rho = max(1, sigma_hat / SIGMA_REF): every millimetre constant that guards against noise scales with the measured noise
    gates = tuple(g * ro["gates"] for g in gates)
    sig_d, huber, obj_h = sig_d * ro["weight"], huber * ro["kernel"], obj_h * ro["metrics"]
    min_gain_food, min_gain = min_gain_food / ro["accept"], min_gain / ro["accept"]      # a noise floor shrinks every relative residual gain (about 1 / rho^2 for a fixed pose error)
    tol_sil, huber_sil = tol_sil * ro["sil"] ** sil_pow, huber_sil * ro["sil"] ** sil_pow
    n = len(views)
    allp = _pairs(n)
    hold = [p for p in allp if _fold(p[0], p[1], key, holdout)]
    hs = set(hold)
    fit = [p for p in allp if p not in hs]
    info = dict(n_views=n, n_pairs=len(allp), n_hold=len(hold), rho=rho)
    if n < 4 or len(hold) < 3:
        info.update(mode="none", reason="too few views")
        return P0, info
    has_m = any("food" in v for v in views)
    sil = dict(w=w_sil, sig=sig_sil, tol=tol_sil, huber=huber_sil) if (w_sil > 0 and has_m) else None
    flags = [v.get("food", np.zeros(len(v["p"]), bool)) for v in views]
    tm = {}
    sk = dict(iters_per_gate=iters_per_gate, step_tol=step_tol, reuse_corr=reuse_corr)
    fk = dict(sk, solve_stride=solve_stride); fk.update(fit_kw or {})
    t_ = time.perf_counter()
    # held-out check: fit on the other pairs only
    Pf, Xf = _solve(_strided(views, fk.pop("solve_stride")), P0, fit, c0, plane_n, plane_d, gates, w_obj, sig_d, huber, sig_step, sig_abs, obj_h, sil=sil, sig_abs_h=sig_abs_h, workers=workers, **fk)
    tm["fit_solve_s"] = time.perf_counter() - t_; t_ = time.perf_counter()
    W0, Wf = _world(views, P0), _world(views, Pf)
    if has_m:      # one nearest-neighbour pass gives both the table/height-based and the food-based residuals
        m0, f0 = _residual_metrics(W0, hold, plane_n, plane_d, trunc=0.008 * ro["metrics"], radius=0.012 * ro["metrics"], obj_h=obj_h, food=flags, workers=workers)
        m1, f1 = _residual_metrics(Wf, hold, plane_n, plane_d, trunc=0.008 * ro["metrics"], radius=0.012 * ro["metrics"], obj_h=obj_h, food=flags, workers=workers)
    else:
        m0 = _residual_metrics(W0, hold, plane_n, plane_d, trunc=0.008 * ro["metrics"], radius=0.012 * ro["metrics"], obj_h=obj_h, workers=workers)
        m1 = _residual_metrics(Wf, hold, plane_n, plane_d, trunc=0.008 * ro["metrics"], radius=0.012 * ro["metrics"], obj_h=obj_h, workers=workers)
    gain_all = 1 - m1[0] / max(m0[0], 1e-9)
    gain_obj = 1 - m1[1] / max(m0[1], 1e-9) if m0[2] > 200 else gain_all
    info.update(hold_rms0_mm=1e3 * m0[0], hold_rms1_mm=1e3 * m1[0], hold_obj_rms0_mm=1e3 * m0[1], hold_obj_rms1_mm=1e3 * m1[1],
                gain_all=gain_all, gain_obj=gain_obj, n_obj_hold=m0[2])
    gain_food = gain_sil = None
    if has_m:      # object-region held-out measures: food-point depth residual and silhouette (hull) residual
        s0 = _sil_metric(views, W0, P0, hold, tol_sil); s1 = _sil_metric(views, Wf, Pf, hold, tol_sil)
        gain_food = 1 - f1[1] / max(f0[1], 1e-9) if f0[2] > 100 else None
        gain_sil = 1 - s1[0] / max(s0[0], 1e-9) if s0[2] > 100 else None
        info.update(hold_food_rms0_mm=1e3 * f0[1], hold_food_rms1_mm=1e3 * f1[1], n_food_hold=f0[2], gain_food=gain_food,
                    hold_sil_rms0_mm=1e3 * s0[0], hold_sil_rms1_mm=1e3 * s1[0], sil_viol0=s0[1], sil_viol1=s1[1], gain_sil=gain_sil)
    if rule == "object" and has_m and gain_food is not None and gain_sil is not None:
        # noise-aware silhouette check: the hinge tolerance grows with the noise, so the residual is a small difference of near-zero numbers and its RATIO
        # is not meaningful; require instead that it does not rise by more than 10 % of the tolerance (an absolute, scale-aware slack)
        sil_ok = (s1[0] - s0[0] <= sil_slack * tol_sil) if "accept" in adapt else gain_sil >= min_gain_sil
        gain_ok = gain_all >= min_gain_all and gain_food >= min_gain_food and sil_ok
    else:
        gain_ok = gain_all >= min_gain and gain_obj >= 0.0
    tm["check_s"] = time.perf_counter() - t_
    info["timing"] = tm
    if not (force or gain_ok):      # the held-out gains alone already refuse: the final fit could not change the outcome (poses = P0), skip it
        info.update(mode="refused", final_solve="skipped", reason=f"gain_all {gain_all:.3f} gain_obj {gain_obj:.3f} food {gain_food} sil {gain_sil}")
        return P0, info
    # final fit on all pairs
    t_ = time.perf_counter()
    vs = _strided(views, solve_stride)
    if warm_final:
        Pa, X = _solve(vs, P0, allp, c0, plane_n, plane_d, gates[-warm_final:], w_obj, sig_d, huber, sig_step, sig_abs, obj_h, sil=sil, sig_abs_h=sig_abs_h, workers=workers, init=(Pf, Xf), **sk)
    else:
        Pa, X = _solve(vs, P0, allp, c0, plane_n, plane_d, gates, w_obj, sig_d, huber, sig_step, sig_abs, obj_h, sil=sil, sig_abs_h=sig_abs_h, workers=workers, **sk)
    tm["final_solve_s"] = time.perf_counter() - t_
    mv = np.array([np.linalg.norm(Pa[i][:3, 3] - P0[i][:3, 3]) for i in range(n)])
    rv = np.array([np.degrees(np.arccos(np.clip((np.trace(Pa[i][:3, :3] @ P0[i][:3, :3].T) - 1) / 2, -1, 1))) for i in range(n)])
    info.update(move_mm_med=float(1e3 * np.median(mv)), move_mm_max=float(1e3 * mv.max()), rot_deg_max=float(rv.max()))
    ok = gain_ok
    ok = ok and mv.max() <= max_shift and rv.max() <= max_rot_deg
    if force or ok:
        info["mode"] = "refine"
        if anchor:
            Pa, g = _anchor(Pa, P0)
            info.update(g)
        return Pa, info
    info.update(mode="refused", reason=f"gain_all {gain_all:.3f} gain_obj {gain_obj:.3f} food {gain_food} sil {gain_sil} max_move {1e3 * mv.max():.0f} mm {rv.max():.1f} deg")
    return P0, info


def pose_refine(scan, max_views: int = 36, up_hint=(0.0, 1.0, 0.0), stride: int = 4, win: int = 9, raw: bool = False, max_depth: float = 0.8, min_conf: int = 1, stages=None, masks: dict | None = None,
                noise_adapt: bool = False, sigma_ref: float = SIGMA_REF, **kw):
    """Scan-level wrapper: evenly subsample to `max_views` frames, refine, propagate the world-frame delta of the nearest subset view to the
    rest. Returns ({frame.index: T_cw}, info)."""
    t0 = time.time()
    frames = list(scan.frames)
    orig = {f.index: np.array(f.T_cw, float) for f in frames}
    nfr = len(frames)
    step = max(1, -(-nfr // max_views))
    sel = list(range(0, nfr, step))
    up = np.asarray(up_hint, float)
    sig = scan_noise([frames[i] for i in sel], max_depth, min_conf)
    parts = ADAPT_PARTS if noise_adapt is True else tuple(noise_adapt.split(",")) if isinstance(noise_adapt, str) and noise_adapt else ()
    rho = max(1.0, sig / sigma_ref) if (parts and sig is not None) else 1.0
    thick = 0.0045 * (rho if "thick" in parts else 1.0)
    views = _prepare([frames[i] for i in sel], None, stride, max_depth, min_conf, win, raw, masks, thick=thick)
    P0 = [orig[frames[i].index] for i in sel]
    W = _world(views, P0)
    pool = np.concatenate([w[0] for w in W])
    if len(pool) < 2000:
        return orig, dict(mode="none", reason="no depth", total_s=time.time() - t0)
    plane, _ = fit_support_plane_info(pool, up_hint=up)
    nrm = plane.normal / np.linalg.norm(plane.normal)
    d = plane.d / np.linalg.norm(plane.normal)
    hgt = pool @ nrm + d
    ob = pool[hgt > 0.004]
    c0 = ob.mean(0) if len(ob) > 200 else pool.mean(0)
    key = zlib.crc32(str(nfr).encode())
    Q, info = refine_arrays(views, P0, nrm, d, c0, key=key, rho=rho, adapt=parts, **kw)
    info.update(sigma_hat_mm=None if sig is None else 1e3 * sig)
    for st in (stages or []):      # optional further passes (e.g. finer points) from the previous result; each has its own self-check
        st = dict(st)
        v2 = _prepare([frames[i] for i in sel], None, st.pop("stride", stride), max_depth, min_conf, st.pop("win", win), st.pop("raw", raw), masks, thick=thick)
        Q2, i2 = refine_arrays(v2, Q, nrm, d, c0, key=key, rho=rho, adapt=parts, **st)
        info.setdefault("stages", []).append(i2)
        if i2["mode"] == "refine":
            Q, info["mode"] = Q2, "refine"
    info.update(view_step=step, total_s=time.time() - t0)
    if info["mode"] != "refine":
        return orig, info
    out = dict(orig)
    D = {k: Q[k] @ np.linalg.inv(P0[k]) for k in range(len(sel))}
    sel_a = np.array(sel)
    for k, f in enumerate(frames):
        out[f.index] = D[int(np.abs(sel_a - k).argmin())] @ orig[f.index]
    return out, info


def mask_consistency(scan, masks: dict, poses: dict, max_views: int = 36, tol: float = 0.0015, up_hint=(0.0, 1.0, 0.0)) -> dict:
    """Diagnostics for a pose set: silhouette residual and food-point depth residual over ALL view pairs (same pairs for any poses)."""
    frames = list(scan.frames)
    sel = list(range(0, len(frames), max(1, -(-len(frames) // max_views))))
    views = _prepare([frames[i] for i in sel], None, 4, 0.8, 1, 9, False, masks)
    P = [np.array(poses[frames[i].index], float) for i in sel]
    W = _world(views, P)
    pool = np.concatenate([w[0] for w in W])
    plane, _ = fit_support_plane_info(pool, up_hint=np.asarray(up_hint, float))
    nrm = plane.normal / np.linalg.norm(plane.normal)
    pairs = _pairs(len(views))
    s = _sil_metric(views, W, P, pairs, tol)
    fm = _residual_metric(W, pairs, nrm, plane.d / np.linalg.norm(plane.normal), food=[v.get("food", np.zeros(len(v["p"]), bool)) for v in views])
    return dict(sil_rms_mm=1e3 * s[0], sil_viol=s[1], n_sil=s[2], food_depth_rms_mm=1e3 * fm[1], n_food=fm[2], all_depth_rms_mm=1e3 * fm[0])
