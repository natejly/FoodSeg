"""Pure numpy helpers of the VolE / MVS transfer study (docs/VOLE_MVS.md): pose conventions, COLMAP text models and binary depth maps, similarity alignment of an SfM
model back to the ARKit frame, resampling of MVS depth to the RGB grid, and the two LiDAR+MVS fusion rules.  No COLMAP, no GPU, no foodscan import.

Conventions.  "ARKit c2w" = the 4x4 camera-to-world of frames.jsonl (camera x right, y up, looks along -z; world y up).  OpenCV camera = diag(1,-1,-1) @ ARKit camera.
COLMAP stores world-to-camera (qw qx qy qz, t) of the OpenCV camera: x_cam = R x_w + t.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as Rot

A2C = np.diag([1.0, -1.0, -1.0, 1.0])


# ------------------------------------------------------------------ poses
def arkit_c2w_to_colmap(T: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """ARKit c2w (4x4) -> (qvec wxyz, tvec) of the COLMAP world-to-camera pose."""
    w2c = np.linalg.inv(np.asarray(T, float) @ A2C)
    q = Rot.from_matrix(w2c[:3, :3]).as_quat()          # xyzw
    return np.array([q[3], q[0], q[1], q[2]]), w2c[:3, 3].copy()


def colmap_to_arkit_c2w(qvec: np.ndarray, tvec: np.ndarray) -> np.ndarray:
    q = np.asarray(qvec, float)
    R = Rot.from_quat([q[1], q[2], q[3], q[0]]).as_matrix()
    w2c = np.eye(4)
    w2c[:3, :3], w2c[:3, 3] = R, tvec
    return np.linalg.inv(w2c) @ A2C


def umeyama_sim3(src: np.ndarray, dst: np.ndarray) -> tuple[float, np.ndarray, np.ndarray]:
    """s, R, t with dst ~ s R src + t (least squares, Umeyama 1991)."""
    ma, mb = src.mean(0), dst.mean(0)
    a, b = src - ma, dst - mb
    U, S, Vt = np.linalg.svd(b.T @ a / len(src))
    D = np.diag([1, 1, np.sign(np.linalg.det(U @ Vt))])
    R = U @ D @ Vt
    s = float((S * np.diag(D)).sum() / (a ** 2).sum() * len(src))
    return s, R, mb - s * R @ ma


def chordal_mean_rotation(Rs: np.ndarray) -> np.ndarray:
    """Chordal L2 mean of rotations (n,3,3)."""
    U, _, Vt = np.linalg.svd(Rs.sum(0))
    return U @ np.diag([1, 1, np.sign(np.linalg.det(U @ Vt))]) @ Vt


def align_to_prior(P_sfm: np.ndarray, P_prior: np.ndarray, mode: str = "centres", scale: float | None = None) -> tuple[np.ndarray, dict]:
    """Similarity-align an SfM pose set (ARKit c2w, arbitrary scale and frame) to the ARKit prior frame.
    mode "centres": Umeyama similarity of the camera centres (scale, rotation, translation).
    mode "rotations": the rotation is the chordal mean of R_prior_i R_sfm_i^T (keeps the prior's per-frame orientation, i.e. its gravity direction, instead of the orbit shape);
                      scale and translation from the centres after that rotation.
    scale: when given, replaces the fitted scale (rotation from the fit, translation re-solved so the centroids still coincide): metric scale from another source (LiDAR).
    Returns the aligned poses and {"scale", "R", "t"} (x_prior = scale R x_sfm + t)."""
    cs, cp = P_sfm[:, :3, 3], P_prior[:, :3, 3]
    if mode == "centres":
        s, R, t = umeyama_sim3(cs, cp)
    elif mode == "rotations":
        R = chordal_mean_rotation(np.einsum("nij,nkj->nik", P_prior[:, :3, :3], P_sfm[:, :3, :3]))
        rc = cs @ R.T
        a, b = rc - rc.mean(0), cp - cp.mean(0)
        s = float((a * b).sum() / (a * a).sum())
        t = cp.mean(0) - s * rc.mean(0)
    else:
        raise ValueError(mode)
    if scale is not None:
        s = float(scale)
        t = cp.mean(0) - s * R @ cs.mean(0)
    out = P_sfm.copy()
    out[:, :3, :3] = np.einsum("ij,njk->nik", R, P_sfm[:, :3, :3])
    out[:, :3, 3] = s * cs @ R.T + t
    return out, {"scale": float(s), "R": R.tolist(), "t": t.tolist()}


def fit_level_plane(X: np.ndarray, up_hint=(0.0, 1.0, 0.0), max_tilt_deg: float = 12.0, thr_m: float = 0.003, n_iter: int = 1500, seed: int = 0) -> dict | None:
    """Dominant near-horizontal plane of a sparse cloud X (n,3) in a frame whose +y is roughly up: RANSAC over triples, candidate normals within `max_tilt_deg` of up_hint, most inliers
    within `thr_m`, then least-squares refit on the inliers.  -> {"normal" (unit, pointing up), "point", "n_inliers"} or None."""
    X = np.asarray(X, float)
    if len(X) < 30:
        return None
    up = np.asarray(up_hint, float) / np.linalg.norm(up_hint)
    rng = np.random.default_rng(seed)
    best, bn = None, 0
    cmin = np.cos(np.radians(max_tilt_deg))
    for _ in range(n_iter):
        i = rng.choice(len(X), 3, replace=False)
        n = np.cross(X[i[1]] - X[i[0]], X[i[2]] - X[i[0]])
        nn = np.linalg.norm(n)
        if nn < 1e-12:
            continue
        n /= nn
        if n @ up < 0:
            n = -n
        if n @ up < cmin:
            continue
        inl = np.abs((X - X[i[0]]) @ n) < thr_m
        if inl.sum() > bn:
            best, bn = inl, int(inl.sum())
    if best is None or bn < 20:
        return None
    for _ in range(3):                                          # LSQ refit (SVD) and re-select
        Y = X[best]
        c = Y.mean(0)
        n = np.linalg.svd(Y - c)[2][-1]
        if n @ up < 0:
            n = -n
        best = np.abs((X - c) @ n) < thr_m
    return {"normal": n.tolist(), "point": c.tolist(), "n_inliers": int(best.sum())}


def level_poses(P: np.ndarray, normal, point) -> tuple[np.ndarray, np.ndarray]:
    """Rotate a pose set (about `point`) so that `normal` becomes +y (level-table prior).  Returns (poses, R) with x' = R (x - point) + point."""
    n = np.asarray(normal, float) / np.linalg.norm(normal)
    y = np.array([0.0, 1.0, 0.0])
    v = np.cross(n, y)
    sn, cs = np.linalg.norm(v), float(n @ y)
    R = np.eye(3) if sn < 1e-12 else Rot.from_rotvec(v / sn * np.arctan2(sn, cs)).as_matrix()
    out = P.copy()
    out[:, :3, :3] = np.einsum("ij,njk->nik", R, P[:, :3, :3])
    out[:, :3, 3] = (P[:, :3, 3] - point) @ R.T + np.asarray(point, float)
    return out, R


def lidar_scale_ratio(X: np.ndarray, P_c2w_arkit: np.ndarray, K: np.ndarray, lidar: list[np.ndarray], size: tuple[int, int], tol: float = 0.25) -> tuple[float, int]:
    """Metric scale of an SfM model (arbitrary units) from LiDAR: ratio lidar depth / model depth over (image, visible sparse point) pairs; the global median, then the median of the pairs within
    +-`tol` of it (occluded points and LiDAR holes give outliers).  X (n,3) model points, poses ARKit c2w in the model frame, `lidar` per-image depth maps (metres, 0 = hole) on their native grid,
    K the RGB intrinsics for `size` = (w, h)."""
    ratios = []
    for T, d in zip(P_c2w_arkit, lidar):
        if d is None:
            continue
        h, w = d.shape
        w2c = np.linalg.inv(T @ A2C)
        Xc = X @ w2c[:3, :3].T + w2c[:3, 3]
        z = Xc[:, 2]
        ok = z > 1e-9
        u = (K[0, 0] * Xc[:, 0] / np.where(ok, z, 1) + K[0, 2]) * w / size[0] - 0.5
        v = (K[1, 1] * Xc[:, 1] / np.where(ok, z, 1) + K[1, 2]) * h / size[1] - 0.5
        ui, vi = np.round(u).astype(int), np.round(v).astype(int)
        ok &= (ui >= 0) & (ui < w) & (vi >= 0) & (vi < h)
        dd = np.where(ok, d[np.clip(vi, 0, h - 1), np.clip(ui, 0, w - 1)], 0.0)
        ok &= dd > 0
        ratios.append(dd[ok] / z[ok])
    r = np.concatenate(ratios) if ratios else np.zeros(0)
    if len(r) < 30:
        return float("nan"), int(len(r))
    m0 = np.median(r)
    inl = r[np.abs(r / m0 - 1) < tol]
    return (float(np.median(inl)) if len(inl) >= 30 else float("nan")), int(len(inl))


# ------------------------------------------------------------------ COLMAP files
def write_text_model(ws: Path, rows: list[dict], P: np.ndarray, names: list[str], ids: list[int] | None = None) -> None:
    """ws/cameras.txt (one PINHOLE camera, intrinsics of rows[0]) + ws/images.txt (id i+1, pose P[i]) + empty points3D.txt.  Image ids = 1..n in `names` order
    (pass `ids` = the database image ids of `names` when the extractor did not number them 1..n in this order)."""
    ws = Path(ws)
    ws.mkdir(parents=True, exist_ok=True)
    K = np.array(rows[0]["intrinsics"], float)
    w, h = int(rows[0]["imageWidth"]), int(rows[0]["imageHeight"])
    (ws / "cameras.txt").write_text(f"1 PINHOLE {w} {h} {float(K[0, 0])!r} {float(K[1, 1])!r} {float(K[0, 2])!r} {float(K[1, 2])!r}\n")
    lines = []
    for i, (T, nm) in enumerate(zip(P, names)):
        q, t = (v.astype(float).tolist() for v in arkit_c2w_to_colmap(T))
        lines.append(f"{(ids[i] if ids else i + 1)} {q[0]!r} {q[1]!r} {q[2]!r} {q[3]!r} {t[0]!r} {t[1]!r} {t[2]!r} 1 {nm}\n\n")
    (ws / "images.txt").write_text("".join(lines))
    (ws / "points3D.txt").write_text("")


def read_images_txt(path: Path) -> dict[str, np.ndarray]:
    """images.txt -> {name: ARKit c2w}."""
    out = {}
    lines = [ln for ln in Path(path).read_text().splitlines() if not ln.startswith("#")]
    for ln in lines[0::2]:
        p = ln.split()
        if len(p) < 10:
            continue
        out[p[9]] = colmap_to_arkit_c2w(np.array(p[1:5], float), np.array(p[5:8], float))
    return out


def read_colmap_array(path: Path) -> np.ndarray:
    """COLMAP .bin depth / normal map -> (h, w) or (h, w, c) float32."""
    with open(path, "rb") as f:
        head = b""
        n = 0
        while n < 3:
            b = f.read(1)
            head += b
            n += b == b"&"
        w, h, c = (int(x) for x in head.decode().split("&")[:3])
        a = np.fromfile(f, np.float32)
    return np.transpose(a.reshape((w, h, c), order="F"), (1, 0, 2)).squeeze()


def write_colmap_array(path: Path, a: np.ndarray) -> None:
    a = np.asarray(a, np.float32)
    if a.ndim == 2:
        a = a[:, :, None]
    h, w, c = a.shape
    with open(path, "wb") as f:
        f.write(f"{w}&{h}&{c}&".encode())
        f.write(np.transpose(a, (1, 0, 2)).tobytes(order="F"))


# ------------------------------------------------------------------ depth resampling and fusion
def resize_depth_nearest(d: np.ndarray, size: tuple[int, int]) -> np.ndarray:
    """Nearest-neighbour resize of a depth map to size = (w, h) (never mixes valid depth with holes)."""
    h, w = d.shape
    W, H = size
    ys = np.minimum((np.arange(H) + 0.5) * h / H, h - 1).astype(int)
    xs = np.minimum((np.arange(W) + 0.5) * w / W, w - 1).astype(int)
    return d[ys][:, xs]


def lidar_to_hr(lidar: np.ndarray, size: tuple[int, int]) -> np.ndarray:
    """LiDAR depth (0 = hole) at its native grid -> the RGB grid by nearest neighbour (blocky; the fusion rules below treat it as the coarse, scale-carrying source)."""
    return resize_depth_nearest(lidar, size)


def robust_scale(mvs: np.ndarray, lid: np.ndarray, lo: float = 0.8, hi: float = 1.25) -> float:
    """Median ratio lid / mvs over pixels valid in both; 1.0 if fewer than 200 pixels or outside [lo, hi] (a fit outside means the match, not the scale, is wrong)."""
    ok = (mvs > 0) & (lid > 0)
    if ok.sum() < 200:
        return 1.0
    r = float(np.median(lid[ok] / mvs[ok]))
    return r if lo <= r <= hi else 1.0


def fuse_mvs_lidar(mvs: np.ndarray, lid_hr: np.ndarray, rule: str, gate_m: float = 0.010, sigma_l: float = 0.0028, sigma_m: float = 0.0012) -> np.ndarray:
    """Per-pixel fusion of MVS depth (metres, 0 = hole) and LiDAR depth resampled to the same grid (0 = hole).  Both are metric (MVS comes from the ARKit-scaled SfM model).
    rule "mvs_fill"  : MVS where it is valid and within `gate_m` of LiDAR (or LiDAR is a hole); LiDAR where MVS is a hole or disagrees by more than the gate.
    rule "ivw"       : both valid and within the gate -> inverse-variance mean (weights 1/sigma^2, sigma_l = 2.8 mm = 1.25 x the 2.25 mm LiDAR MAE of docs/MODEL_ZOO.md on item pixels,
                       sigma_m = 1.2 mm declared a priori); only one valid -> that one; both valid but disagreeing by more than the gate -> LiDAR.
    rule "mvs"       : MVS only (no fusion).   rule "lidar": LiDAR only (resampled)."""
    out = np.zeros_like(mvs, np.float32)
    mv, lv = mvs > 0, lid_hr > 0
    both = mv & lv
    agree = both & (np.abs(mvs - lid_hr) <= gate_m)
    if rule == "mvs":
        return np.where(mv, mvs, 0).astype(np.float32)
    if rule == "lidar":
        return np.where(lv, lid_hr, 0).astype(np.float32)
    if rule == "mvs_fill":
        out[lv] = lid_hr[lv]
        out[mv & ~lv] = mvs[mv & ~lv]
        out[agree] = mvs[agree]
        return out
    if rule == "ivw":
        wl, wm = 1.0 / sigma_l ** 2, 1.0 / sigma_m ** 2
        out[lv] = lid_hr[lv]
        out[mv & ~lv] = mvs[mv & ~lv]
        out[agree] = ((wl * lid_hr + wm * mvs) / (wl + wm))[agree]
        return out
    raise ValueError(rule)


def read_depth_f32(path: Path, size: tuple[int, int]) -> np.ndarray:
    w, h = size
    return np.fromfile(path, dtype="<f4").reshape(h, w)


def write_depth_f32(path: Path, d: np.ndarray) -> None:
    np.ascontiguousarray(d, dtype="<f4").tofile(path)


def table_json(obj) -> str:
    return json.dumps(obj, default=float)
