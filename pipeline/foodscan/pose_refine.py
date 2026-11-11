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
"""
from __future__ import annotations

import time
import zlib

import numpy as np
from scipy.ndimage import uniform_filter
from scipy.spatial import cKDTree

from .volume import fit_support_plane_info


def _rodrigues(w: np.ndarray) -> np.ndarray:
    th = np.linalg.norm(w)
    if th < 1e-12:
        return np.eye(3)
    k = w / th
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(th) * K + (1 - np.cos(th)) * K @ K


def _depth_points(depth: np.ndarray, K: np.ndarray, stride: int = 4, win: int = 9, max_planarity: float = 0.08, raw: bool = False):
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
    good &= lam[:, 0] < (0.0045 ** 2)                                           # thickness std below 4.5 mm (noise alone is ~2.8 mm)
    return mu[good], n[good]


def _prepare(frames, plane, stride: int, max_depth: float, min_conf: int, win: int = 9, raw: bool = False):
    views = []
    for f in frames:
        d = f.masked_depth(min_conf=min_conf, max_depth=max_depth)
        p, n = _depth_points(d, f.K_depth, stride, win, raw=raw)
        views.append(dict(p=p, n=n, T=np.array(f.T_cw, float)))
    return views


def _world(views, poses):
    out = []
    for v, T in zip(views, poses):
        out.append((v["p"] @ T[:3, :3].T + T[:3, 3], v["n"] @ T[:3, :3].T))
    return out


def _fold(i: int, j: int, key: int, frac: float) -> bool:
    return (zlib.crc32(f"{key}:{i}:{j}".encode()) % 1000) < frac * 1000


def _pairs(n: int, max_pairs: int | None = None):
    return [(i, j) for i in range(n) for j in range(i + 1, n)]


def _residual_metric(W, pairs, plane_n, plane_d, trunc=0.008, radius=0.012, obj_h=0.004):
    """Truncated RMS of point-to-plane distance over both directions of the given pairs: (all points, object points, n_obj)."""
    trees = {}
    se, so, ne, no = 0.0, 0.0, 0, 0
    for i, j in pairs:
        for a, b in ((i, j), (j, i)):
            if b not in trees:
                trees[b] = cKDTree(W[b][0])
            d, k = trees[b].query(W[a][0], distance_upper_bound=radius)
            ok = np.isfinite(d)
            ok[ok] = (W[a][1][ok] * W[b][1][k[ok]]).sum(1) > 0.8
            if not ok.any():
                continue
            x = W[a][0][ok]
            r = np.abs(((x - W[b][0][k[ok]]) * W[b][1][k[ok]]).sum(1))
            r = np.minimum(r, trunc)
            h = x @ plane_n + plane_d
            ob = h > obj_h
            se += float((r ** 2).sum()); ne += len(r)
            so += float((r[ob] ** 2).sum()); no += int(ob.sum())
    return (np.sqrt(se / max(ne, 1)), np.sqrt(so / max(no, 1)), no)


def _solve(views, P0, pairs, c0, plane_n, plane_d, gates, w_obj, sig_d, huber, sig_step, sig_abs, obj_h, iters_per_gate=3):
    """Gauss-Newton over per-frame world-frame deltas (omega, tau) about c0: x' = x + omega x (x - c0) + tau."""
    n = len(views)
    P = [T.copy() for T in P0]
    X = np.zeros((n, 6))
    lam_lm = 1e-3
    for gate in gates:
        for _ in range(iters_per_gate):
            W = _world(views, P)
            trees = [cKDTree(w[0]) for w in W]
            H = np.zeros((6 * n, 6 * n)); g = np.zeros(6 * n)
            for i, j in pairs:
                for a, b in ((i, j), (j, i)):
                    d, k = trees[b].query(W[a][0], distance_upper_bound=gate)
                    ok = np.isfinite(d)
                    if ok.sum() < 20:
                        continue
                    xa = W[a][0][ok]; yb = W[b][0][k[ok]]; nb = W[b][1][k[ok]]; na = W[a][1][ok]
                    cmp_ = (na * nb).sum(1) > 0.8
                    xa, yb, nb = xa[cmp_], yb[cmp_], nb[cmp_]
                    if len(xa) < 20:
                        continue
                    r = ((xa - yb) * nb).sum(1)
                    wgt = 1.0 / (1.0 + (r / huber) ** 2)
                    wgt = wgt * np.where(xa @ plane_n + plane_d > obj_h, w_obj, 1.0) / sig_d ** 2
                    Ja = np.c_[np.cross(xa - c0, nb), nb]
                    Jb = -np.c_[np.cross(yb - c0, nb), nb]
                    sa, sb = slice(6 * a, 6 * a + 6), slice(6 * b, 6 * b + 6)
                    Haa = (Ja * wgt[:, None]).T @ Ja; Hbb = (Jb * wgt[:, None]).T @ Jb; Hab = (Ja * wgt[:, None]).T @ Jb
                    H[sa, sa] += Haa; H[sb, sb] += Hbb; H[sa, sb] += Hab; H[sb, sa] += Hab.T
                    g[sa] += Ja.T @ (wgt * r); g[sb] += Jb.T @ (wgt * r)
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
            dlt = np.linalg.solve(H + lam_lm * np.diag(np.diag(H) + 1e-9), -g).reshape(n, 6)
            X += dlt
            for a in range(n):
                Rd = _rodrigues(dlt[a, :3])
                Td = np.eye(4); Td[:3, :3] = Rd; Td[:3, 3] = c0 - Rd @ c0 + dlt[a, 3:]
                P[a] = Td @ P[a]
            if np.abs(dlt[:, 3:]).max() < 2e-5 and np.abs(dlt[:, :3]).max() < 2e-5:
                break
    return P, X


def refine_arrays(views, P0, plane_n, plane_d, c0, holdout=0.25, key=0, min_gain=0.30, max_shift=0.05, max_rot_deg=8.0,
                  gates=(0.02, 0.012, 0.008, 0.006), w_obj=3.0, sig_d=0.004, huber=0.004, sig_step=(0.004, 0.4), sig_abs=(0.03, 3.0),
                  obj_h=0.004, force=False):
    """Core on prepared views (dicts with camera-frame p, n) and initial camera-to-world poses. Returns (poses, info)."""
    n = len(views)
    allp = _pairs(n)
    hold = [p for p in allp if _fold(p[0], p[1], key, holdout)]
    fit = [p for p in allp if p not in set(hold)]
    info = dict(n_views=n, n_pairs=len(allp), n_hold=len(hold))
    if n < 4 or len(hold) < 3:
        info.update(mode="none", reason="too few views")
        return P0, info
    # held-out check: fit on the other pairs only
    Pf, _ = _solve(views, P0, fit, c0, plane_n, plane_d, gates, w_obj, sig_d, huber, sig_step, sig_abs, obj_h)
    W0, Wf = _world(views, P0), _world(views, Pf)
    m0 = _residual_metric(W0, hold, plane_n, plane_d, obj_h=obj_h)
    m1 = _residual_metric(Wf, hold, plane_n, plane_d, obj_h=obj_h)
    gain_all = 1 - m1[0] / max(m0[0], 1e-9)
    gain_obj = 1 - m1[1] / max(m0[1], 1e-9) if m0[2] > 200 else gain_all
    info.update(hold_rms0_mm=1e3 * m0[0], hold_rms1_mm=1e3 * m1[0], hold_obj_rms0_mm=1e3 * m0[1], hold_obj_rms1_mm=1e3 * m1[1],
                gain_all=gain_all, gain_obj=gain_obj, n_obj_hold=m0[2])
    # final fit on all pairs
    Pa, X = _solve(views, P0, allp, c0, plane_n, plane_d, gates, w_obj, sig_d, huber, sig_step, sig_abs, obj_h)
    mv = np.array([np.linalg.norm(Pa[i][:3, 3] - P0[i][:3, 3]) for i in range(n)])
    rv = np.array([np.degrees(np.arccos(np.clip((np.trace(Pa[i][:3, :3] @ P0[i][:3, :3].T) - 1) / 2, -1, 1))) for i in range(n)])
    info.update(move_mm_med=float(1e3 * np.median(mv)), move_mm_max=float(1e3 * mv.max()), rot_deg_max=float(rv.max()))
    ok = gain_all >= min_gain and gain_obj >= 0.0 and mv.max() <= max_shift and rv.max() <= max_rot_deg
    if force or ok:
        info["mode"] = "refine"
        return Pa, info
    info.update(mode="refused", reason=f"gain_all {gain_all:.3f} gain_obj {gain_obj:.3f} max_move {1e3 * mv.max():.0f} mm {rv.max():.1f} deg")
    return P0, info


def pose_refine(scan, max_views: int = 36, up_hint=(0.0, 1.0, 0.0), stride: int = 4, win: int = 9, raw: bool = False, max_depth: float = 0.8, min_conf: int = 1, stages=None, **kw):
    """Scan-level wrapper: evenly subsample to `max_views` frames, refine, propagate the world-frame delta of the nearest subset view to the
    rest. Returns ({frame.index: T_cw}, info)."""
    t0 = time.time()
    frames = list(scan.frames)
    orig = {f.index: np.array(f.T_cw, float) for f in frames}
    nfr = len(frames)
    step = max(1, -(-nfr // max_views))
    sel = list(range(0, nfr, step))
    up = np.asarray(up_hint, float)
    views = _prepare([frames[i] for i in sel], None, stride, max_depth, min_conf, win, raw)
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
    Q, info = refine_arrays(views, P0, nrm, d, c0, key=key, **kw)
    for st in (stages or []):      # optional further passes (e.g. finer points) from the previous result; each has its own self-check
        st = dict(st)
        v2 = _prepare([frames[i] for i in sel], None, st.pop("stride", stride), max_depth, min_conf, st.pop("win", win), st.pop("raw", raw))
        Q2, i2 = refine_arrays(v2, Q, nrm, d, c0, key=key, **st)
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
