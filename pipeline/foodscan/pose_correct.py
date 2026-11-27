"""Software-only pose drift correction (no markers), run before TSDF fusion / labels / carving (run_meal default for --volume auto|carve).

    P, info = pose_correct(scan)      # {frame.index: corrected 4x4 camera-to-world (OpenCV)}, diagnostics

Step 1 `correct_poses`: per-view table-plane re-registration (z, roll, pitch) onto the consensus plane.
Step 2 `feature_correct`: SIFT matches to views +-1,2,3,4,6,12 away, lifted to 3D with LiDAR depth, gated at 2 cm, then a 3-DOF bundle adjustment
(yaw about the table normal, x, y; Huber; weak ARKit prior 10 mm / 1 deg). Gate: the correction is applied (info["mode"] == "feature") only when the BA ran and found >= `POSE_MIN_MATCHES` matches; otherwise the
original poses come back unchanged (info["mode"] == "none", info["reason"]).
Dense scans (> `max_views` frames) run step 2 on an even subset and every other view takes the world-frame correction of its nearest subset view.
Prototypes + study: eval/drift_plane_correct.py, eval/drift_feature_correct.py, results/sam3d_synth/v3/drift_{correct,features}.md.
"""
from __future__ import annotations

import time

import cv2
import numpy as np
from scipy.optimize import least_squares
from scipy.sparse import lil_matrix

from .volume import fit_support_plane_info


def _rot_between(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Minimal rotation taking unit vector a to unit vector b (Rodrigues)."""
    v = np.cross(a, b); s = np.linalg.norm(v); c = float(a @ b)
    if s < 1e-12:
        return np.eye(3)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K * ((1 - c) / s ** 2)


def _backproject(f, stride: int, min_conf: int, max_depth: float, T: np.ndarray) -> np.ndarray:
    full = f.masked_depth(min_conf=min_conf, max_depth=max_depth)
    d = full[::stride, ::stride]
    v, u = np.mgrid[0:full.shape[0]:stride, 0:full.shape[1]:stride]
    K = f.K_depth; ok = d > 0
    pc = np.stack([(u - K[0, 2]) / K[0, 0] * d, (v - K[1, 2]) / K[1, 1] * d, d], -1)[ok]
    return pc @ T[:3, :3].T + T[:3, 3]


def _ransac_plane(p: np.ndarray, up: np.ndarray, thresh: float, rng, iters: int = 150):
    if len(p) > 4000:
        p = p[rng.choice(len(p), 4000, replace=False)]
    best, bn = None, -1
    for _ in range(iters):
        t = p[rng.integers(0, len(p), 3)]
        n = np.cross(t[1] - t[0], t[2] - t[0]); l = np.linalg.norm(n)
        if l < 1e-12:
            continue
        n /= l
        m = np.abs((p - t[0]) @ n) < thresh
        if m.sum() > bn:
            bn, best = m.sum(), m
    if best is None:
        return None
    for _ in range(2):                                             # least-squares refinement on the inliers
        c = p[best].mean(0); n = np.linalg.svd(p[best] - c, full_matrices=False)[2][-1]
        best = np.abs((p - c) @ n) < thresh
        if best.sum() < 50:
            return None
    c = p[best].mean(0); n = np.linalg.svd(p[best] - c, full_matrices=False)[2][-1]
    return (n if n @ up > 0 else -n), c, int(best.sum())


def correct_poses(scan, min_conf: int = 1, max_depth: float = 0.8, stride: int = 3, band: float = 0.02, thresh: float = 0.003,
                  iters: int = 2, min_pts: int = 300, max_tilt_deg: float = 3.0, max_shift: float = 0.03,
                  up_hint=(0.0, 1.0, 0.0), do_tilt: bool = True, do_shift: bool = True, seed: int = 0):
    frames = list(scan.frames)
    P = {f.index: np.array(f.T_cw, float) for f in frames}
    rng = np.random.default_rng(seed)
    up = np.asarray(up_hint, float)
    pool = np.concatenate([_backproject(f, 6, min_conf, max_depth, P[f.index]) for f in frames])
    plane0, _ = fit_support_plane_info(pool[rng.choice(len(pool), min(len(pool), 60000), replace=False)], up_hint=up)
    n_g, d_g = plane0.normal, plane0.d
    info = {"n_corrected": 0, "n_skipped": 0, "per_view": {}}
    for it in range(iters):
        fits = {}
        for f in frames:
            pw = _backproject(f, stride, min_conf, max_depth, P[f.index])
            cand = pw[np.abs(pw @ n_g + d_g) < band]
            r = _ransac_plane(cand, n_g, thresh, rng) if len(cand) >= min_pts else None
            if r is not None and r[2] >= min_pts:
                fits[f.index] = r
        if len(fits) < 3:
            break
        N = np.array([r[0] for r in fits.values()]); C = np.array([r[1] for r in fits.values()])
        n_g = np.median(N, 0); n_g /= np.linalg.norm(n_g)
        d_g = float(np.median(-(C @ n_g)))
        info["per_view"] = {}
        for i, (n_v, c_v, cnt) in fits.items():
            R = _rot_between(n_v, n_g) if do_tilt else np.eye(3)
            tilt = float(np.degrees(np.arccos(np.clip(n_v @ n_g, -1, 1))))
            s = -(c_v @ n_g + d_g) if do_shift else 0.0
            if tilt > max_tilt_deg or abs(s) > max_shift:
                info["per_view"][i] = dict(tilt=tilt, shift_mm=1e3 * s, skipped=True); continue
            T = P[i].copy()
            T[:3, :3] = R @ T[:3, :3]
            T[:3, 3] = R @ (T[:3, 3] - c_v) + c_v + s * n_g
            P[i] = T
            info["per_view"][i] = dict(tilt=tilt, shift_mm=1e3 * s, n=cnt)
    info["n_corrected"] = sum(1 for v in info["per_view"].values() if not v.get("skipped"))
    info["n_skipped"] = len(frames) - info["n_corrected"]
    return P, info


def _rodrigues(w: np.ndarray) -> np.ndarray:
    return cv2.Rodrigues(np.asarray(w, float))[0]


def _features(f, nfeat: int, min_conf: int, max_depth: float, scale: float):
    """SIFT keypoints/descriptors of one frame + camera-frame 3D of each keypoint (nan where depth is missing/unreliable)."""
    img = cv2.cvtColor(f.rgb(), cv2.COLOR_RGB2GRAY)
    if scale != 1.0:
        img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    kp, des = cv2.SIFT_create(nfeatures=nfeat).detectAndCompute(img, None)
    if des is None or len(kp) < 8:
        return None
    uv = (np.array([k.pt for k in kp], np.float64) + 0.5) / scale - 0.5          # full-res RGB pixel indices
    d = f.masked_depth(min_conf=min_conf, max_depth=max_depth).astype(np.float64)
    h, w = d.shape
    sx, sy = w / f.rgb_size[0], h / f.rgb_size[1]
    x = (uv[:, 0] + 0.5) * sx - 0.5; y = (uv[:, 1] + 0.5) * sy - 0.5            # depth-grid pixel indices
    x0 = np.clip(np.floor(x).astype(int), 0, w - 2); y0 = np.clip(np.floor(y).astype(int), 0, h - 2)
    fx, fy = np.clip(x - x0, 0, 1), np.clip(y - y0, 0, 1)
    patch = np.stack([d[y0, x0], d[y0, x0 + 1], d[y0 + 1, x0], d[y0 + 1, x0 + 1]], 1)
    ok = (patch > 0).all(1) & (patch.max(1) - patch.min(1) < 0.01)               # 4 valid neighbours, no depth edge (1 cm)
    z = (patch[:, 0] * (1 - fx) * (1 - fy) + patch[:, 1] * fx * (1 - fy) + patch[:, 2] * (1 - fx) * fy + patch[:, 3] * fx * fy)
    K = f.K_depth
    X = np.stack([(x - K[0, 2]) / K[0, 0] * z, (y - K[1, 2]) / K[1, 1] * z, z], 1)
    X[~ok] = np.nan
    return des, X


def _match(da, db, ratio: float):
    m = cv2.BFMatcher(cv2.NORM_L2).knnMatch(da, db, k=2)
    out = [(a.queryIdx, a.trainIdx) for a, b in (p for p in m if len(p) == 2) if a.distance < ratio * b.distance]
    return np.array(out, int).reshape(-1, 2)


def feature_correct(scan, P0: dict, offsets=(1, 2, 3, 6), nfeat: int = 3000, ratio: float = 0.75, scale: float = 0.5, min_conf: int = 1,
                    max_depth: float = 0.8, gate: float = 0.02, max_per_pair: int = 300, min_per_pair: int = 15, sigma_m: float = 0.004,
                    sig_t: float = 0.010, sig_yaw_deg: float = 1.0, dof: int = 3, sig6=(0.0003, 0.0003, 0.0003), huber: float = 1.5,
                    up_hint=(0.0, 1.0, 0.0), seed: int = 0):
    """Return ({index: corrected T_cw}, info). sigma_m = match residual scale (m); sig_t / sig_yaw_deg = prior sigmas of the in-plane translation / yaw
    (absolute drift prior, weak); sig6 = prior sigmas (rad, rad, m) of roll, pitch, z when dof=6."""
    frames = list(scan.frames); idx = [f.index for f in frames]; n = len(frames)
    P = {i: np.array(P0[i], float) for i in idx}
    feats = [_features(f, nfeat, min_conf, max_depth, scale) for f in frames]
    # world points of every keypoint under the current poses
    Xw = [None if ft is None else ft[1] @ P[i][:3, :3].T + P[i][:3, 3] for ft, i in zip(feats, idx)]
    pools = [x[~np.isnan(x[:, 0])][::7] for x in Xw if x is not None]
    if not pools or sum(len(p) for p in pools) < 100:
        return P, dict(n_views=n, n_pairs=0, n_matches=0, skipped="no usable keypoints")
    pool = np.concatenate(pools)
    plane, _ = fit_support_plane_info(pool, up_hint=np.asarray(up_hint, float))
    nrm = plane.normal / np.linalg.norm(plane.normal)
    e1 = np.cross(nrm, [1.0, 0, 0]); e1 = e1 / np.linalg.norm(e1) if np.linalg.norm(e1) > 1e-6 else np.cross(nrm, [0, 1.0, 0]); e1 /= np.linalg.norm(e1)
    e2 = np.cross(nrm, e1)
    B = np.stack([e1, e2, nrm], 1)                                                # columns: tangent1, tangent2, normal
    pairs, A_idx, A_pts, B_idx, B_pts = [], [], [], [], []
    for a in range(n):
        for o in offsets:
            b = a + o
            if b >= n or feats[a] is None or feats[b] is None:
                continue
            m = _match(feats[a][0], feats[b][0], ratio)
            if len(m) == 0:
                continue
            pa, pb = Xw[a][m[:, 0]], Xw[b][m[:, 1]]
            ok = ~np.isnan(pa[:, 0]) & ~np.isnan(pb[:, 0])
            ok[ok] = np.linalg.norm(pa[ok] - pb[ok], axis=1) < gate
            m = m[ok]
            if len(m) < min_per_pair:
                continue
            if len(m) > max_per_pair:
                m = m[np.random.default_rng(seed).choice(len(m), max_per_pair, replace=False)]
            pairs.append((a, b, len(m)))
            A_idx.append(np.full(len(m), a)); B_idx.append(np.full(len(m), b))
            A_pts.append(Xw[a][m[:, 0]]); B_pts.append(Xw[b][m[:, 1]])
    info = dict(n_views=n, n_pairs=len(pairs), n_matches=int(sum(p[2] for p in pairs)))
    if len(pairs) < 3:
        info["skipped"] = "too few matched pairs"; return P, info
    ai, bi = np.concatenate(A_idx), np.concatenate(B_idx); pa, pb = np.concatenate(A_pts), np.concatenate(B_pts)
    c0 = np.concatenate([pa, pb]).mean(0)
    free = np.array([2, 3, 4]) if dof == 3 else np.arange(6)                      # param order: roll, pitch, yaw (about e1, e2, n), t1, t2, tn
    nv = len(free)
    prior_sig = np.array([sig6[0], sig6[1], np.radians(sig_yaw_deg), sig_t, sig_t, sig6[2]])[free]

    def deltas(x):
        X = np.zeros((n, 6)); X[:, free] = x.reshape(n, nv)
        Rs = np.stack([B @ _rodrigues(w) @ B.T for w in X[:, :3]])               # rotation vector in the (e1, e2, n) basis -> world rotation
        ts = X[:, 3:] @ B.T
        return Rs, ts, X

    def res(x):
        Rs, ts, X = deltas(x)
        qa = np.einsum("nij,nj->ni", Rs[ai], pa - c0) + c0 + ts[ai]
        qb = np.einsum("nij,nj->ni", Rs[bi], pb - c0) + c0 + ts[bi]
        r = ((qa - qb) / sigma_m).ravel()
        return np.concatenate([r, (X[:, free] / prior_sig).ravel()])

    nm = len(ai) * 3
    S = lil_matrix((nm + n * nv, n * nv), dtype=int)
    for k in range(len(ai)):
        for v in (ai[k], bi[k]):
            S[3 * k:3 * k + 3, v * nv:(v + 1) * nv] = 1
    for j in range(n * nv):
        S[nm + j, j] = 1
    sol = least_squares(res, np.zeros(n * nv), jac_sparsity=S, loss="huber", f_scale=huber, x_scale=np.tile(prior_sig, n), max_nfev=60)
    Rs, ts, X = deltas(sol.x)
    for k, i in enumerate(idx):
        T = P[i].copy()
        T[:3, :3] = Rs[k] @ T[:3, :3]
        T[:3, 3] = Rs[k] @ (T[:3, 3] - c0) + c0 + ts[k]
        P[i] = T
    r0 = np.linalg.norm(res(np.zeros(n * nv))[:nm].reshape(-1, 3), axis=1) * sigma_m
    r1 = np.linalg.norm(res(sol.x)[:nm].reshape(-1, 3), axis=1) * sigma_m
    info.update(rms0_mm=float(1e3 * np.sqrt((r0 ** 2).mean())), rms1_mm=float(1e3 * np.sqrt((r1 ** 2).mean())),
                med0_mm=float(1e3 * np.median(r0)), med1_mm=float(1e3 * np.median(r1)),
                shift_mm=(1e3 * np.linalg.norm(X[:, 3:], axis=1)).tolist(), yaw_deg=np.degrees(X[:, 2]).tolist(), nfev=int(sol.nfev))
    return P, info



class _Sub:
    """The frames of `scan` at the given positions, enough of a Scan for feature_correct."""
    def __init__(self, scan, sel):
        self.frames = [scan.frames[i] for i in sel]


POSE_MIN_MATCHES = 1000


def pose_correct(scan, max_views: int = 60, up_hint=(0.0, 1.0, 0.0), offsets=(1, 2, 3, 4, 6, 12)):
    """Plane step then feature step, applied only if the feature BA is well supported. Returns ({index: T_cw}, info); info["mode"] = "feature" | "none"."""
    t0 = time.time()
    P, pinfo = correct_poses(scan, up_hint=up_hint)
    info = {"plane_corrected": pinfo["n_corrected"], "plane_skipped": pinfo["n_skipped"], "plane_s": time.time() - t0}
    t1 = time.time()
    n = len(scan.frames)
    step = max(1, -(-n // max_views))
    sel = list(range(0, n, step))
    orig = {f.index: f.T_cw for f in scan.frames}
    for f in scan.frames:
        f.T_cw = P[f.index]
    Q, finfo = feature_correct(_Sub(scan, sel), P, offsets=offsets, up_hint=up_hint)
    info.update(feature_s=time.time() - t1, view_step=step, **{k: v for k, v in finfo.items() if k not in ("shift_mm", "yaw_deg")})
    if "skipped" in finfo or finfo["n_matches"] < POSE_MIN_MATCHES:
        for f in scan.frames:
            f.T_cw = orig[f.index]
        info.update(mode="none", reason=finfo.get("skipped", f"too few matches ({finfo['n_matches']} < {POSE_MIN_MATCHES})"))
        return orig, info
    info["mode"] = "feature"
    if step > 1:     # propagate the world-frame correction Q P^-1 of the nearest subset view
        D = {scan.frames[i].index: Q[scan.frames[i].index] @ np.linalg.inv(P[scan.frames[i].index]) for i in sel}
        sel_idx = np.array(sel)
        Q = dict(Q)
        for k, f in enumerate(scan.frames):
            if k not in sel:
                Q[f.index] = D[scan.frames[sel_idx[np.abs(sel_idx - k).argmin()]].index] @ P[f.index]
    return Q, info
