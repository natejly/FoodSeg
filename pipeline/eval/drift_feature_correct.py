"""In-plane drift correction from image features (software only, no markers), applied after the table-plane correction.

    from eval.drift_feature_correct import feature_correct
    P_pc, _ = correct_poses(scan);  P_fc, info = feature_correct(scan, P_pc)      # {frame.index: 4x4 camera-to-world (OpenCV)}

SIFT on the RGB of consecutive views plus skip pairs (`offsets`), ratio test, keypoints lifted to 3D with the (bilinear, edge-guarded) LiDAR depth
and the current (plane-corrected) pose. Pairs are gated by 3D consistency under the current poses (`gate` metres), then a small bundle adjustment
solves a per-view correction  Delta_i = rotation about the consensus table normal n (yaw) + translation along the table tangents e1, e2,
applied in the world frame, minimising the world-space distance of matched points (Huber) plus a weak Gaussian prior Delta_i = 0 (the ARKit pose:
relative odometry good, absolute drift bad). dof=6 additionally frees roll, pitch, z with prior sigmas `sig6` (the plane constraint, soft).
"""
from __future__ import annotations

import cv2
import numpy as np
from scipy.optimize import least_squares
from scipy.sparse import lil_matrix


def _val(v: str):
    if "-" in v and v.replace("-", "").isdigit():
        return tuple(int(x) for x in v.split("-"))
    if v in ("True", "False"):
        return v == "True"
    return int(v) if v.lstrip("-").isdigit() else float(v)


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
    from foodscan.volume import fit_support_plane_info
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


def main() -> None:
    """CLI: symlink views with plane + feature corrected frames.jsonl (for mf3d_e2e_run --view-root / run_meal). `--plane-only` = PC only, `--identity` = no change.
        python -m eval.drift_feature_correct views SRC_ROOT DST_ROOT [--variants orbit]   |   scan SRC_SCAN DST_SCAN   [key=val ... feature_correct kwargs after --kw]"""
    import argparse, json
    from pathlib import Path
    from eval.drift_plane_correct import correct_poses, write_scan_view
    from foodscan.loader import Scan
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["views", "scan"]); ap.add_argument("src", type=Path); ap.add_argument("dst", type=Path)
    ap.add_argument("--variants", default="orbit"); ap.add_argument("--keys", default="")
    ap.add_argument("--identity", action="store_true"); ap.add_argument("--plane-only", action="store_true")
    ap.add_argument("--kw", default="", help="feature_correct kwargs, key=val,key=val (offsets as 1-2-3-6)")
    a = ap.parse_args()
    kw = {k: _val(v) for k, v in (p.split("=") for p in a.kw.split(",") if p)}
    jobs = [(a.src, a.dst)] if a.cmd == "scan" else [
        (p.parent, a.dst / v / p.parent.name) for v in a.variants.split(",") for p in sorted((a.src / v).glob("*/gt.json"))
        if not a.keys or p.parent.name in a.keys.split(",")]
    for s, d in jobs:
        info = {}
        if a.identity:
            poses = {}
        else:
            sc = Scan(s, poses="arkit"); poses, pi = correct_poses(sc); info["plane"] = {"n_corrected": pi["n_corrected"]}
            if not a.plane_only:
                for f in sc.frames:
                    f.T_cw = poses[f.index]
                poses, info["feature"] = feature_correct(sc, poses, **kw)
        write_scan_view(s, d, poses)
        (d / "feature_correct.json").write_text(json.dumps(info, default=float))
        print(s.name, {k: v for k, v in info.get("feature", {}).items() if k not in ("shift_mm", "yaw_deg")}, flush=True)


if __name__ == "__main__":
    main()
