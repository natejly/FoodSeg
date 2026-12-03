"""3D evidence for naming (docs/NAME_3D.md): per-instance point cloud from the masked LiDAR depth of ALL views, metric size / shape, depth-based view visibility.
Pure numpy / scipy, no foodscan import (frames are passed as small objects with K_depth, T_cw, depth(), conf()).

Conventions: T_cw = camera-to-world in the OpenCV camera convention (+Y down, +Z forward), K_depth = intrinsics of the depth map (foodscan.loader.Frame).
Depth is the z distance along the optical axis.  The world frame is the exported (ARKit-like) one; the table plane is re-fitted here from the depth itself
(no ground truth, no pipeline internals), so the size numbers use only what a deployed system sees: raw depth, poses, instance masks.

SIZE (what the text prompt of arm B carries; fixed before any naming score, docs/NAME_3D.md section 2):
  height_cm   p98 - p05 of the item's point heights above the table plane (the lowest visible points sit at the contact line)
  long_cm / short_cm   sides of the minimum-area rectangle around the item's points projected on the table plane (cm)
  volume_ml   VOL_C x (prism volume: sum over 4 mm cells of (top height - base) x cell area, holes in the footprint closed); VOL_C is one number fitted on DEV GT volumes
  shape       pile | flat | elongated | round (rule in shape_word, thresholds fixed in the pre-declaration)
"""
from __future__ import annotations

import numpy as np
from scipy import ndimage, spatial

CELL = 0.004          # m, grid cell of the height map
VOL_C = 1.0           # prism -> volume factor (set by name3d_prep from DEV GT volumes; recorded in the bundle meta)
MIN_CONF = 1
ZMIN, ZMAX = 0.12, 2.0


# ------------------------------------------------------------------ lifting
def backproject(depth: np.ndarray, K: np.ndarray, T_cw: np.ndarray, sel: np.ndarray | None = None, conf: np.ndarray | None = None,
                min_conf: int = MIN_CONF):
    """World points of the depth pixels in `sel` (bool, depth grid; None = all valid).  -> (pts Nx3, (v, u) index arrays)."""
    ok = np.isfinite(depth) & (depth > ZMIN) & (depth < ZMAX)
    if conf is not None:
        ok &= conf >= min_conf
    if sel is not None:
        ok &= sel
    v, u = np.nonzero(ok)
    z = depth[v, u].astype(np.float64)
    x = (u - K[0, 2]) * z / K[0, 0]
    y = (v - K[1, 2]) * z / K[1, 1]
    pc = np.stack([x, y, z, np.ones_like(z)], 0)
    return (T_cw @ pc)[:3].T, (v, u)


def project(pts: np.ndarray, K: np.ndarray, T_cw: np.ndarray):
    """World points -> (u, v, z) in the depth grid of a camera (float)."""
    T_wc = np.linalg.inv(T_cw)
    pc = pts @ T_wc[:3, :3].T + T_wc[:3, 3]
    z = pc[:, 2]
    zs = np.where(z > 1e-6, z, 1e-6)
    return K[0, 0] * pc[:, 0] / zs + K[0, 2], K[1, 1] * pc[:, 1] / zs + K[1, 2], z


def mask_to_grid(m: np.ndarray, size: tuple[int, int]) -> np.ndarray:
    """Bool mask at any resolution -> bool mask on the depth grid `size` = (w, h): a depth pixel is in when >= 50 % of its footprint is."""
    from PIL import Image
    im = Image.fromarray((m.astype(np.uint8)) * 255)
    return np.asarray(im.resize(size, Image.BOX)) >= 128


# ------------------------------------------------------------------ table plane
def fit_plane(P: np.ndarray, up=(0.0, 1.0, 0.0), iters: int = 500, tol: float = 0.006, max_tilt_deg: float = 15.0, seed: int = 0):
    """RANSAC plane with the normal within max_tilt_deg of `up`, then an SVD refit on the inliers.  -> (n, p0, inlier fraction); n.up > 0."""
    rng = np.random.default_rng(seed)
    up = np.asarray(up, float) / np.linalg.norm(up)
    if len(P) < 100:
        raise ValueError("too few points for a plane")
    idx = rng.integers(0, len(P), (iters, 3))
    a, b, c = P[idx[:, 0]], P[idx[:, 1]], P[idx[:, 2]]
    n = np.cross(b - a, c - a)
    nn = np.linalg.norm(n, axis=1)
    good = nn > 1e-9
    n[good] /= nn[good, None]
    n[~good] = up
    sg = np.sign(n @ up)
    sg[sg == 0] = 1.0
    n *= sg[:, None]
    tiltok = (n @ up) >= np.cos(np.radians(max_tilt_deg))
    best, best_cnt = None, -1
    sub = P[rng.choice(len(P), min(len(P), 20000), replace=False)]
    for i in np.nonzero(tiltok & good)[0]:
        cnt = int((np.abs((sub - a[i]) @ n[i]) < tol).sum())
        if cnt > best_cnt:
            best, best_cnt = (n[i], a[i]), cnt
    if best is None:
        raise ValueError("no plane within the tilt limit")
    n0, p0 = best
    for _ in range(3):
        inl = P[np.abs((P - p0) @ n0) < tol]
        p0 = inl.mean(0)
        w, v = np.linalg.eigh(np.cov((inl - p0).T))
        n0 = v[:, 0] * np.sign(v[:, 0] @ up)
    frac = float((np.abs((P - p0) @ n0) < tol).mean())
    return n0, p0, frac


def plane_basis(n: np.ndarray):
    t = np.array([1.0, 0, 0]) if abs(n[0]) < 0.9 else np.array([0, 0, 1.0])
    e1 = np.cross(n, t)
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(n, e1)
    return e1, e2


# ------------------------------------------------------------------ instance geometry
def clean_points(P: np.ndarray, k: int = 8, nsig: float = 2.5) -> np.ndarray:
    """Statistical outlier removal (mean distance to the k nearest neighbours > mean + nsig sd).  Returns a bool keep mask."""
    if len(P) < 3 * k:
        return np.ones(len(P), bool)
    d, _ = spatial.cKDTree(P).query(P, k=k + 1)
    m = d[:, 1:].mean(1)
    return m <= m.mean() + nsig * m.std()


def min_area_rect(uv: np.ndarray) -> tuple[float, float]:
    """(long, short) side of the minimum-area rectangle around 2D points (convex hull, 1 degree steps)."""
    if len(uv) < 3:
        return 0.0, 0.0
    try:
        h = uv[spatial.ConvexHull(uv).vertices]
    except Exception:  # noqa: BLE001  (degenerate / collinear)
        r = uv.max(0) - uv.min(0)
        return float(r.max()), float(r.min())
    best = (np.inf, 0.0, 0.0)
    for a in np.radians(np.arange(0, 90, 1.0)):
        c, s = np.cos(a), np.sin(a)
        q = h @ np.array([[c, -s], [s, c]])
        w, d = np.ptp(q[:, 0]), np.ptp(q[:, 1])
        if w * d < best[0]:
            best = (w * d, w, d)
    return float(max(best[1], best[2])), float(min(best[1], best[2]))


def height_map(uv: np.ndarray, h: np.ndarray, cell: float = CELL):
    """Occupancy-closed height map: -> (top[ny,nx] (nan outside), occ bool, n_components of the raw occupancy)."""
    o = uv.min(0) - 2 * cell
    ij = np.floor((uv - o) / cell).astype(int)
    ny, nx = ij[:, 1].max() + 3, ij[:, 0].max() + 3
    top = np.full((ny, nx), -np.inf)
    np.maximum.at(top, (ij[:, 1], ij[:, 0]), h)
    raw = np.isfinite(top)
    n_comp = ndimage.label(ndimage.binary_dilation(raw, iterations=2))[1]       # pieces closer than ~1 cm are one component
    occ = ndimage.binary_fill_holes(ndimage.binary_closing(raw, iterations=3))
    occ |= raw
    if (~raw & occ).any():                                   # nearest-neighbour fill of the closed holes
        idx = ndimage.distance_transform_edt(~raw, return_distances=False, return_indices=True)
        filled = top[idx[0], idx[1]]
    else:
        filled = top
    top = np.where(occ, filled, np.nan)
    return top, occ, n_comp


def shape_word(height_m: float, long_m: float, short_m: float, n_comp: int, solidity: float) -> str:
    """Coarse shape from geometry (thresholds fixed before any naming score):
    pile      >= 3 separate pieces, or a ragged footprint (solidity < 0.70)
    flat      height < 0.30 x short side
    elongated long / short >= 1.8
    round     everything else."""
    if n_comp >= 3 or solidity < 0.70:
        return "pile"
    if height_m < 0.30 * max(short_m, 1e-6):
        return "flat"
    if long_m / max(short_m, 1e-6) >= 1.8:
        return "elongated"
    return "round"


def support_height(uv: np.ndarray, bg_uv: np.ndarray | None, bg_h: np.ndarray | None, r_in: float = 0.008, r_out: float = 0.040, min_n: int = 30):
    """Height (m, above the table plane) of the surface the item rests on: median height of the non-food depth points in a ring r_in..r_out around the item
    footprint (plate / bowl floor next to the contact line).  None when the ring holds fewer than min_n points."""
    if bg_uv is None or len(bg_uv) == 0:
        return None
    t = spatial.cKDTree(uv[:: max(1, len(uv) // 3000)])
    near, _ = t.query(bg_uv, distance_upper_bound=r_out)
    ring = np.isfinite(near) & (near >= r_in)
    if ring.sum() < min_n:
        return None
    return float(np.median(bg_h[ring]))


def instance_geometry(P: np.ndarray, n: np.ndarray, p0: np.ndarray, vol_c: float | dict | None = None, bg_uv: np.ndarray | None = None,
                      bg_h: np.ndarray | None = None) -> dict | None:
    """Metric size of an item from its world points and the table plane (n, p0); bg_uv / bg_h = the scene's non-food points in the plane frame (see
    plane_coords) for the support height.  None when there are too few points.
    height = p98 of the item's heights - support height (ring estimate; the table plane itself when no ring); long / short = min-area rectangle of the
    projected points; volume = vol_c[shape] x prism (vol_c: float, or dict shape -> factor)."""
    if len(P) < 12:
        return None
    P = P[clean_points(P)]
    if len(P) < 12:
        return None
    e1, e2 = plane_basis(n)
    d = P - p0
    h = d @ n
    uv = np.stack([d @ e1, d @ e2], 1)
    sup = support_height(uv, bg_uv, bg_h)
    base = 0.0 if sup is None else sup
    top_h = float(np.percentile(h, 98))
    height = max(top_h - base, 0.002)
    lng, sht = min_area_rect(uv)
    top, occ, n_comp = height_map(uv, np.minimum(h, np.percentile(h, 99.5)))
    cell_area = CELL * CELL
    prism = float(np.nansum(np.clip(top - base, 0, None)) * cell_area)
    try:
        hull_area = float(spatial.ConvexHull(uv).volume)
    except Exception:  # noqa: BLE001
        hull_area = 0.0
    foot_area = float(occ.sum() * cell_area)
    solidity = min(foot_area / hull_area, 1.0) if hull_area > 0 else 1.0
    shape = shape_word(height, lng, sht, n_comp, solidity)
    c = VOL_C if vol_c is None else (vol_c.get(shape, 1.0) if isinstance(vol_c, dict) else vol_c)
    return {"n_pts": int(len(P)), "height_cm": 100 * height, "long_cm": 100 * lng, "short_cm": 100 * sht, "footprint_cm2": 1e4 * foot_area,
            "prism_ml": prism * 1e6, "volume_ml": c * prism * 1e6, "n_comp": int(n_comp), "solidity": solidity, "shape": shape,
            "support_cm": None if sup is None else 100 * sup, "top_cm": 100 * top_h}


def plane_coords(P: np.ndarray, n: np.ndarray, p0: np.ndarray):
    """World points -> (uv Nx2 in the plane, height above the plane)."""
    e1, e2 = plane_basis(n)
    d = P - p0
    return np.stack([d @ e1, d @ e2], 1), d @ n


# ------------------------------------------------------------------ view visibility
def view_visibility(P: np.ndarray, K: np.ndarray, T_cw: np.ndarray, depth: np.ndarray, conf: np.ndarray | None = None,
                    tol: float = 0.012, min_conf: int = MIN_CONF) -> float:
    """Fraction of the instance's 3D points (all views pooled) that this camera sees unoccluded and inside the image: the point projects into the image, the
    depth map there is valid and agrees with the point's depth within `tol` (m) (3 x 3 neighbourhood, so silhouettes do not count as occlusion)."""
    if len(P) == 0:
        return 0.0
    u, v, z = project(P, K, T_cw)
    h, w = depth.shape
    ui, vi = np.round(u).astype(int), np.round(v).astype(int)
    inside = (z > ZMIN) & (ui >= 1) & (ui < w - 1) & (vi >= 1) & (vi < h - 1)
    vis = np.zeros(len(P), bool)
    if inside.any():
        d = depth.astype(np.float64)
        d = np.where(np.isfinite(d) & (d > ZMIN) & (d < ZMAX), d, np.inf)
        if conf is not None:
            d = np.where(conf >= min_conf, d, np.inf)
        best = np.full(inside.sum(), np.inf)
        zz = z[inside]
        for dv in (-1, 0, 1):
            for du in (-1, 0, 1):
                best = np.minimum(best, np.abs(d[vi[inside] + dv, ui[inside] + du] - zz))
        vis[inside] = best <= tol
    return float(vis.mean())


def azimuth_deg(cam_pos: np.ndarray, centre: np.ndarray, n: np.ndarray) -> np.ndarray:
    """Azimuth (deg) of camera positions around `centre` in the plane with normal n."""
    e1, e2 = plane_basis(n)
    d = cam_pos - centre
    return np.degrees(np.arctan2(d @ e2, d @ e1))


def pick_views(score: dict[int, float], az: dict[int, float], k: int, seps=(40.0, 20.0, 0.0)) -> list[int]:
    """Greedy: best score first, then the best view whose azimuth is >= sep from every chosen one (sep relaxed 40 -> 20 -> 0 deg).  The first j views are the
    best j-view set, so k = 1, 3, 5 are nested prefixes of one list."""
    ids = [i for i in score if score[i] > 0]
    chosen: list[int] = []
    for sep in seps:
        for i in sorted(ids, key=lambda i: -score[i]):
            if len(chosen) >= k:
                break
            if i in chosen:
                continue
            if all(abs((az[i] - az[j] + 180) % 360 - 180) >= sep for j in chosen):
                chosen.append(i)
    return chosen
