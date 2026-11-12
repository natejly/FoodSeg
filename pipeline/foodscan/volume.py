"""Volume of objects sitting on a plane, from a fused point cloud or mesh.

Estimators, so they can be compared on calibration objects:

    mesh_prism_volume   integrate the fused TSDF mesh's top surface down to the
                        support plane, triangle by triangle       <- primary
                        (synthetic 6x4x3 cm box: +1.3 % at 1 mm voxels,
                        +12 % at 3 mm; error is voxel fattening of walls)
    height_map_volume   integrate mean height above the plane over a 2 mm grid
                        (Nutrition5k / Lu et al. style); works on bare points,
                        so it is the estimator for the single-RGB-D baseline
    poisson_volume      Poisson-reconstruct the object surface, close it to the
                        plane, take the signed volume of the watertight mesh
    convex_hull_volume  convex hull of the points above the plane (the
                        LiDARCalorieCam approach; over-estimates concave items)

Always run `cluster_objects` on the above-plane points first; stray table
points above the threshold otherwise inflate the hull and Poisson results.

All functions take an (N, 3) numpy array of points in metres in world
coordinates, plus a Plane. Volumes are returned in cm^3 (= mL).

Typical use:
    plane = fit_support_plane(all_points)          # table / plate surface
    obj = points_above_plane(all_points, plane, min_height=0.003)
    v = height_map_volume(obj, plane)
"""
from __future__ import annotations

import os
from dataclasses import dataclass

import numpy as np
import open3d as o3d

M3_TO_CM3 = 1e6


@dataclass
class Plane:
    """n . x + d = 0, with n unit length and oriented so 'up' is +n."""
    normal: np.ndarray
    d: float

    def height(self, pts: np.ndarray) -> np.ndarray:
        """Signed distance of points above the plane (metres)."""
        return pts @ self.normal + self.d

    def basis(self) -> tuple[np.ndarray, np.ndarray]:
        """Two orthonormal in-plane axes (u, v)."""
        n = self.normal
        a = np.array([1.0, 0.0, 0.0]) if abs(n[0]) < 0.9 else np.array([0.0, 1.0, 0.0])
        u = np.cross(n, a)
        u /= np.linalg.norm(u)
        v = np.cross(n, u)
        return u, v

    def project_2d(self, pts: np.ndarray) -> np.ndarray:
        u, v = self.basis()
        return np.stack([pts @ u, pts @ v], axis=-1)


def _lsq_plane(p: np.ndarray) -> tuple[np.ndarray, float]:
    c = p.mean(0)
    n = np.linalg.svd(p - c, full_matrices=False)[2][-1]
    return n, float(-n @ c)


def ransac_plane(pts: np.ndarray, dist_thresh: float, n_iter: int, seed: int = 0) -> tuple[np.ndarray, np.ndarray]:
    """Seeded RANSAC plane (unit normal, d: n.x + d = 0) and inlier indices, then one least-squares refit.

    Replaces Open3D's `segment_plane`, which ignores `o3d.utility.random.seed` (identically seeded calls
    returned different planes, even with one thread).  First best sample wins, so it is deterministic."""
    rng = np.random.default_rng(seed)
    tri = pts[rng.integers(0, len(pts), (n_iter, 3))]
    nn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    ln = np.linalg.norm(nn, axis=1)
    ok = ln > 1e-12
    nn = nn[ok] / ln[ok, None]
    dd = -np.einsum("ij,ij->i", nn, tri[ok, 0])
    sub = pts if len(pts) <= 20000 else pts[rng.choice(len(pts), 20000, replace=False)]   # score hypotheses on a subsample
    cnt = np.zeros(len(nn), int)
    step = 16
    for i in range(0, len(nn), step):
        cnt[i:i + step] = (np.abs(sub @ nn[i:i + step].T + dd[i:i + step]) < dist_thresh).sum(0)
        w = cnt[:i + step].max() / len(sub)               # Open3D's stop rule: enough samples for 99.999999 % confidence
        if i + step >= np.log(1e-8) / np.log(max(1 - w ** 3, 1e-12)):
            cnt, nn, dd = cnt[:i + step], nn[:i + step], dd[:i + step]
            break
    b = int(np.argmax(cnt))
    n, d = nn[b], float(dd[b])
    inl = np.flatnonzero(np.abs(pts @ n + d) < dist_thresh)
    if len(inl) >= 3:
        n2, d2 = _lsq_plane(pts[inl])
        n, d = (n2, d2) if n2 @ n > 0 else (-n2, -d2)
    return np.r_[n, d], inl


# Gravity handling of the fitted support plane (see `_level_plane`).  'hard' = default, the old gate (fit more than `max_tilt_deg` off gravity -> gravity
# plane: a cliff, simulated scans within 0.3 deg of it swung 10-22 % in volume); 'shrink' = OPT-IN, continuous MAP shrinkage of the fitted
# tilt toward gravity, per axis, weighted by how well the inliers determine that axis; 'fit' = never use gravity (ablation); 'soft' = a smooth
# scalar version of the old gate (ablation).  Overridable per call (`gate_mode=`) or by the env var FOODSCAN_GRAVITY_GATE_MODE (cluster A/B runs).
GRAVITY_GATE_MODE = os.environ.get("FOODSCAN_GRAVITY_GATE_MODE", "hard")
LEVEL_PRIOR_DEG = 2.0      # std of the true plane tilt about the input frame's gravity (shrink): drifted-scan fit tilts p90 1.4 deg, max 2.6 deg (NV-3D drifted
                           # dev half, results/error_budget/DISH_SUPPORT.md C); not fitted further: a tilt of this size is kept almost whole when well determined
LEVEL_PT_SIGMA = 0.005     # m, per-point height noise of the table cloud used for the tilt precision (real LiDAR sigma-hat 4.4-5.5 mm)
LEVEL_CORR = 1000.0        # points per independent sample: the fused cloud's errors are strongly correlated; chosen so a typical 450k-inlier table fit has a
                           # tilt std of ~0.1 deg while a few hundred inliers (a sliver of table) are pulled to gravity
LEVEL_TAPER_DEG = (10.0, 20.0)   # fit tilt beyond this is implausible for a levelled scene (wall / plate fit): weight eased to 0 (smoothstep, continuous)
SOFT_GATE_DEG = (1.5, 3.0)       # 'soft' ablation: fit weight 1 below, 0 above, smoothstep between


def _smoothstep(x: float, lo: float, hi: float) -> float:
    t = min(max((x - lo) / (hi - lo), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def _level_plane(n: np.ndarray, ref: np.ndarray, u: np.ndarray, mode: str, max_tilt_deg: float) -> tuple[np.ndarray, float | None, dict]:
    """(normal, offset or None = keep the fit's, info) of the support plane from the fit normal `n`, its inliers `ref` and gravity `u`.

    'shrink' has no branch on the angle: in the 2-D tilt space perpendicular to gravity (t = n_perp / n.u) it is the posterior mean of a N(0, tau^2)
    prior and the fitted t_fit with covariance (sigma^2 / N_eff) (inlier scatter)^-1, i.e. t = V diag(w_k) V^T t_fit with w_k = 1 / (1 + (std_k / tau)^2),
    V and std_k from the inlier scatter: an axis the inliers barely span is pulled toward gravity, a well-determined one is kept.  The plane goes
    through the inlier centroid.
    """
    tilt = float(np.degrees(np.arccos(np.clip(n @ u, -1, 1))))
    info: dict = {"tilt_deg": tilt, "level_w": 1.0}
    if mode == "hard":
        if tilt > max_tilt_deg:
            return u, float(-np.median(ref @ u)), info | {"gravity_fallback": True, "level_w": 0.0}
        return n, None, info
    if mode == "fit":
        return n, None, info
    taper = 1.0 - _smoothstep(tilt, *LEVEL_TAPER_DEG)
    if mode == "soft":
        w = (1.0 - _smoothstep(tilt, *SOFT_GATE_DEG)) * taper
        nb = u + w * ((n - (n @ u) * u) / max(n @ u, 1e-9))
    elif mode == "shrink":
        a = np.array([1.0, 0.0, 0.0]) if abs(u[0]) < 0.9 else np.array([0.0, 1.0, 0.0])
        e1 = np.cross(u, a)
        e1 /= np.linalg.norm(e1)
        E = np.stack([e1, np.cross(u, e1)])                    # 2 x 3, basis of the plane perpendicular to gravity
        t = E @ n / max(n @ u, 1e-9)
        c = (ref - ref.mean(0)) @ E.T
        ev, V = np.linalg.eigh(c.T @ c / max(len(ref), 1) + 1e-12 * np.eye(2))
        std = LEVEL_PT_SIGMA / np.sqrt(max(len(ref) / LEVEL_CORR, 1e-3) * ev)    # tilt std (rad) along each principal axis of the inlier scatter
        w_ax = taper / (1.0 + (std / np.radians(LEVEL_PRIOR_DEG)) ** 2)
        tb = V @ (w_ax * (V.T @ t))
        nb = u + tb[0] * E[0] + tb[1] * E[1]
        w = float(w_ax.min())
    else:
        raise ValueError(f"gate_mode must be 'shrink', 'hard', 'fit' or 'soft', got {mode!r}")
    nb = nb / np.linalg.norm(nb)
    return nb, float(-(nb @ ref.mean(0))), info | {"level_w": float(w)}


def fit_support_plane_info(pts: np.ndarray, dist_thresh: float = 0.002, n_iter: int = 2000,
                           up_hint: np.ndarray | None = None, robust: bool = True,
                           band: float = 0.02, max_tilt_deg: float = 2.0, seed: int = 0,
                           gate_mode: str | None = None) -> tuple[Plane, dict]:
    """Robust support-plane fit. Returns (plane, info).

    1. coarse plane from Open3D RANSAC (as before);
    2. lowest band: only points at most `band` metres above the coarse plane (anything below the
       container rim / food), so food piles and rims cannot pull the plane up;
    3. RANSAC on the band with a `dist_thresh` inlier threshold, then least-squares refinement on
       the inliers (two passes);
    4. with `up_hint` (gravity, ARKit +Y) the fitted normal is combined with gravity by `_level_plane` per `gate_mode`
       (default `GRAVITY_GATE_MODE` = 'hard' = the old gate: a fit more than `max_tilt_deg` from gravity is
       replaced by the gravity-aligned plane through the robust lowest band and flagged in `info["gravity_fallback"]`; 'shrink' = opt-in, continuous, no gate).
       `info["tilt_deg"]` is the disagreement of the *fit* with gravity, `info["level_w"]` the weight kept on the fit.
    `robust=False` keeps the old single-pass Open3D RANSAC.
    """
    model, inliers = ransac_plane(pts, dist_thresh, n_iter, seed)
    n, d = model[:3], float(model[3])
    info: dict = {"robust": bool(robust), "gravity_fallback": False, "tilt_deg": None, "n_inliers": len(inliers)}
    if robust and up_hint is not None:
        # The dominant plane of a room scan can be a wall. With gravity known, only accept coarse
        # planes within 15 deg of horizontal (RANSAC over a subsample of the cloud).
        u0 = np.asarray(up_hint, float) / np.linalg.norm(up_hint)
        if n @ u0 < 0:
            n, d = -n, -d
        if n @ u0 < np.cos(np.radians(15)):
            rng = np.random.default_rng(seed)
            sub = pts[rng.choice(len(pts), min(len(pts), 30000), replace=False)]
            best_cnt = -1
            for _ in range(n_iter):
                tri = sub[rng.integers(0, len(sub), 3)]
                nn = np.cross(tri[1] - tri[0], tri[2] - tri[0])
                ln = np.linalg.norm(nn)
                if ln < 1e-12:
                    continue
                nn = nn / ln
                if nn @ u0 < 0:
                    nn = -nn
                if nn @ u0 < np.cos(np.radians(15)):
                    continue
                dd = -nn @ tri[0]
                cnt = int(np.sum(np.abs(sub @ nn + dd) < dist_thresh))
                if cnt > best_cnt:
                    best_cnt, n, d = cnt, nn, dd
            info["coarse_replaced"] = True
    if robust:
        h = pts @ n + d
        # orient the coarse normal first so "lowest band" means below the objects
        if up_hint is not None:
            if n @ up_hint < 0:
                n, d, h = -n, -d, -h
        elif np.sum(h < -dist_thresh) > np.sum(h > dist_thresh):
            n, d, h = -n, -d, -h
        low = pts[h < band]
        if len(low) >= 3:
            rng = np.random.default_rng(seed)
            best, best_cnt = (n, d), -1
            for _ in range(n_iter):
                tri = low[rng.integers(0, len(low), 3)]
                nn = np.cross(tri[1] - tri[0], tri[2] - tri[0])
                ln = np.linalg.norm(nn)
                if ln < 1e-12:
                    continue
                nn = nn / ln
                if nn @ n < 0:
                    nn = -nn
                if nn @ n < 0.9:                  # stay within ~25 deg of the coarse plane
                    continue
                dd = -nn @ tri[0]
                cnt = int(np.sum(np.abs(low @ nn + dd) < dist_thresh))
                if cnt > best_cnt:
                    best, best_cnt = (nn, dd), cnt
            n, d = best
            for _ in range(2):                    # least-squares refinement on the inliers
                inl = low[np.abs(low @ n + d) < dist_thresh]
                if len(inl) < 3:
                    break
                nn, dd = _lsq_plane(inl)
                if nn @ n < 0:
                    nn, dd = -nn, -dd
                n, d = nn, dd
            info["n_inliers"] = int(np.sum(np.abs(low @ n + d) < dist_thresh))
        if up_hint is not None:
            u = np.asarray(up_hint, float) / np.linalg.norm(up_hint)
            ref = low[np.abs(low @ n + d) < dist_thresh] if len(low) else pts      # inliers of the fit
            if len(ref) == 0:
                ref = pts
            n_new, d_new, linfo = _level_plane(n, ref, u, gate_mode or GRAVITY_GATE_MODE, max_tilt_deg)
            info.update(linfo)
            n, d = n_new, (d if d_new is None else d_new)
    plane = Plane(n, d)

    if up_hint is not None:
        if np.dot(plane.normal, up_hint) < 0:
            plane = Plane(-plane.normal, -plane.d)
    else:
        h = plane.height(pts)
        if np.sum(h < -dist_thresh) > np.sum(h > dist_thresh):
            plane = Plane(-plane.normal, -plane.d)
    return plane, info


def fit_support_plane(pts: np.ndarray, dist_thresh: float = 0.002, n_iter: int = 2000,
                      up_hint: np.ndarray | None = None, robust: bool = True) -> Plane:
    """RANSAC plane through the dominant flat surface (table or plate); see `fit_support_plane_info`.

    `up_hint` (world direction the camera considers up, e.g. gravity from ARKit's
    .gravity alignment = +Y in ARKit coordinates, converted the same way as the
    poses) orients the normal so objects are at positive height. Without it, the
    side with more points off-plane is taken as 'up'.
    """
    return fit_support_plane_info(pts, dist_thresh, n_iter, up_hint, robust)[0]


def points_above_plane(pts: np.ndarray, plane: Plane, min_height: float = 0.003,
                       max_height: float = 0.25) -> np.ndarray:
    h = plane.height(pts)
    return pts[(h > min_height) & (h < max_height)]


def cluster_objects(obj_pts: np.ndarray, eps: float = 0.006, min_points: int = 10,
                    min_cluster: int = 50) -> list[np.ndarray]:
    """Split above-plane points into objects with DBSCAN; drops noise and tiny blobs.

    Returned largest first. Use before any volume estimator so stray table
    points above the height threshold don't inflate hulls.
    """
    if len(obj_pts) == 0:
        return []
    pcd = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(obj_pts))
    labels = np.asarray(pcd.cluster_dbscan(eps=eps, min_points=min_points))
    clusters = [obj_pts[labels == k] for k in range(labels.max() + 1)]
    clusters = [c for c in clusters if len(c) >= min_cluster]
    return sorted(clusters, key=len, reverse=True)


def mesh_prism_volume(mesh: o3d.geometry.TriangleMesh, plane: Plane,
                      min_height: float = 0.001) -> float:
    """Volume between the mesh's upward-facing triangles and the plane.

    Each triangle contributes (signed projected area) x (mean vertex height):
    upward faces add, downward faces (overhang undersides) subtract. Summing
    gives the volume with no grid discretisation; a negative total means the
    crop is mostly undersides, i.e. not an object resting on the plane.
    Pass a mesh already cropped to one object (see `crop_mesh_to_points`).
    """
    v = np.asarray(mesh.vertices)
    t = np.asarray(mesh.triangles)
    if len(t) == 0:
        return 0.0
    h = plane.height(v)
    tri_h = h[t]                                  # (T, 3)
    keep = tri_h.mean(1) > min_height
    a, b, c = v[t[keep, 0]], v[t[keep, 1]], v[t[keep, 2]]
    n = np.cross(b - a, c - a)                    # 2 x area x normal
    signed_proj_area = 0.5 * (n @ plane.normal)   # + for upward-facing
    vol = np.sum(signed_proj_area * tri_h[keep].mean(1))
    return float(vol * M3_TO_CM3)


def crop_mesh_to_points(mesh: o3d.geometry.TriangleMesh, pts: np.ndarray,
                        pad: float = 0.004) -> o3d.geometry.TriangleMesh:
    """Sub-mesh inside the padded bounding box of `pts` (one clustered object)."""
    bbox = o3d.geometry.AxisAlignedBoundingBox(pts.min(0) - pad, pts.max(0) + pad)
    return mesh.crop(bbox)


def label_mesh_vertices(mesh: o3d.geometry.TriangleMesh, pts: np.ndarray, labels: np.ndarray,
                        radius: float = 0.003) -> np.ndarray:
    """Item id per mesh vertex: the label of the nearest labelled point (label > 0) within `radius`
    metres, else 0. `pts`/`labels` are the full cloud, so neighbouring items compete for vertices."""
    from scipy.spatial import cKDTree
    v = np.asarray(mesh.vertices)
    out = np.zeros(len(v), np.int64)
    m = labels > 0
    if not m.any() or len(v) == 0:
        return out
    d, i = cKDTree(pts[m]).query(v, distance_upper_bound=radius)
    ok = np.isfinite(d)
    out[ok] = labels[m][i[ok]]
    return out


def crop_mesh_by_label(mesh: o3d.geometry.TriangleMesh, vertex_labels: np.ndarray, item_id: int,
                       item_pts: np.ndarray | None = None, min_faces: int = 50,
                       pad: float = 0.004) -> tuple[o3d.geometry.TriangleMesh, dict]:
    """Sub-mesh of the faces with at least two of their three vertices labelled `item_id` (see
    `label_mesh_vertices`); the strict all-three rule drops a one-face seam between touching items (-12 % on a
    3 cm block with 4 mm faces).

    Falls back to the padded bbox crop of `item_pts` when the label crop has fewer than `min_faces`
    faces (or no points are given to fall back on only if nothing at all was found). The info dict
    reports `crop` ("label" | "bbox"), `n_faces` and `label_faces`.
    """
    tri = np.asarray(mesh.triangles)
    mine = (vertex_labels[tri] == item_id) if len(tri) else np.zeros((0, 3), bool)
    keep = mine.sum(1) >= 2          # majority rule: a seam strip between touching items is split, not lost
    sub = o3d.geometry.TriangleMesh(mesh.vertices, o3d.utility.Vector3iVector(tri[keep]))
    n_label = len(sub.triangles)
    if n_label >= min_faces or item_pts is None:
        return sub, {"crop": "label", "n_faces": n_label, "label_faces": n_label}
    sub = crop_mesh_to_points(mesh, item_pts, pad)
    return sub, {"crop": "bbox", "n_faces": len(sub.triangles), "label_faces": n_label}


def height_map_volume(obj_pts: np.ndarray, plane: Plane, cell: float = 0.002,
                      fill_holes: bool = True) -> float:
    """Sum over grid cells of (max height in cell) * cell area.

    Using the max per cell approximates the visible top surface; cells with no
    points inside the object's footprint are filled from neighbours when
    `fill_holes` is set, which matters for LiDAR dropouts on glossy patches.
    """
    if len(obj_pts) == 0:
        return 0.0
    uv = plane.project_2d(obj_pts)
    h = plane.height(obj_pts)
    ij = np.floor((uv - uv.min(0)) / cell).astype(int)
    shape = ij.max(0) + 1
    # mean height per cell. Max-per-cell latches onto noise peaks once the
    # cloud is dense (fine TSDF voxels), so use the mean; on a flat-topped
    # object it is unbiased except for the perimeter cells.
    flat = ij[:, 0] * shape[1] + ij[:, 1]
    sums = np.bincount(flat, weights=h, minlength=shape[0] * shape[1])
    counts = np.bincount(flat, minlength=shape[0] * shape[1])
    with np.errstate(invalid="ignore", divide="ignore"):
        grid = (sums / counts).reshape(shape)

    if fill_holes:
        grid = _fill_nan_inside_footprint(grid)
    return float(np.nansum(grid) * cell * cell * M3_TO_CM3)


def _fill_nan_inside_footprint(grid: np.ndarray, iters: int = 20) -> np.ndarray:
    """Iteratively fill NaN cells that have >= 3 valid 4-neighbours with their mean.

    Interior dropouts get filled; the exterior (no neighbours) stays NaN.
    """
    g = grid.copy()
    for _ in range(iters):
        nan = np.isnan(g)
        if not nan.any():
            break
        padded = np.pad(g, 1, constant_values=np.nan)
        nbrs = np.stack([padded[:-2, 1:-1], padded[2:, 1:-1], padded[1:-1, :-2], padded[1:-1, 2:]])
        count = np.sum(~np.isnan(nbrs), axis=0)
        with np.errstate(all="ignore"):
            import warnings
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", RuntimeWarning)
                mean = np.nanmean(nbrs, axis=0)
        fill = nan & (count >= 3)
        if not fill.any():
            break
        g[fill] = mean[fill]
    return g


def convex_hull_volume(obj_pts: np.ndarray, plane: Plane) -> float:
    """Convex hull of the object points plus their projections onto the plane."""
    if len(obj_pts) < 4:
        return 0.0
    base = obj_pts - np.outer(plane.height(obj_pts), plane.normal)
    pts = np.vstack([obj_pts, base])
    pcd = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(pts))
    hull, _ = pcd.compute_convex_hull()
    return float(hull.get_volume() * M3_TO_CM3)


def poisson_volume(obj_pts: np.ndarray, plane: Plane, depth: int = 8,
                   base_spacing: float = 0.002) -> float:
    """Close the scanned surface to the plane and Poisson-reconstruct a watertight mesh.

    The underside is synthesised as a flat disc of points on the plane under the
    object's footprint, with normals pointing down, so Poisson has a closed shell.
    """
    if len(obj_pts) < 50:
        return 0.0
    top = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(obj_pts))
    top.estimate_normals(o3d.geometry.KDTreeSearchParamHybrid(radius=0.01, max_nn=30))
    # orient normals away from the plane (roughly 'up' and outward)
    centroid = obj_pts.mean(0)
    top.orient_normals_towards_camera_location(centroid + plane.normal * 0.5)

    # base disc: grid over footprint, kept where a top point exists nearby
    uv = plane.project_2d(obj_pts)
    u, v = plane.basis()
    origin = -plane.d * plane.normal
    us = np.arange(uv[:, 0].min(), uv[:, 0].max(), base_spacing)
    vs = np.arange(uv[:, 1].min(), uv[:, 1].max(), base_spacing)
    gu, gv = np.meshgrid(us, vs)
    grid_uv = np.stack([gu.ravel(), gv.ravel()], -1)
    tree = o3d.geometry.KDTreeFlann(o3d.geometry.PointCloud(
        o3d.utility.Vector3dVector(np.c_[uv, np.zeros(len(uv))])))
    keep = np.array([tree.search_radius_vector_3d([p[0], p[1], 0.0], base_spacing * 1.5)[0] > 0
                     for p in grid_uv])
    base_uv = grid_uv[keep]
    # plane origin has uv (origin.u, origin.v); express base points in world
    base_pts = origin + np.outer(base_uv[:, 0] - origin @ u, u) + np.outer(base_uv[:, 1] - origin @ v, v)
    base = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(base_pts))
    base.normals = o3d.utility.Vector3dVector(np.tile(-plane.normal, (len(base_pts), 1)))

    closed = top + base
    mesh, _ = o3d.geometry.TriangleMesh.create_from_point_cloud_poisson(closed, depth=depth)
    # trim Poisson's bubble to the object's bounding box (padded)
    bbox = closed.get_axis_aligned_bounding_box()
    bbox = o3d.geometry.AxisAlignedBoundingBox(bbox.min_bound - 0.003, bbox.max_bound + 0.003)
    mesh = mesh.crop(bbox)
    mesh.remove_degenerate_triangles()
    mesh.remove_unreferenced_vertices()
    if not mesh.is_watertight():
        # fall back to voxel fill of the cropped mesh
        return _voxel_fill_volume(mesh, plane)
    return float(abs(mesh.get_volume()) * M3_TO_CM3)


def _voxel_fill_volume(mesh: o3d.geometry.TriangleMesh, plane: Plane, voxel: float = 0.001) -> float:
    """Volume between the mesh's top surface and the plane, via height-map on mesh vertices."""
    pts = np.asarray(mesh.vertices)
    pts = pts[plane.height(pts) > 0]
    return height_map_volume(pts, plane, cell=voxel * 2)


def estimate_all(obj_pts: np.ndarray, plane: Plane,
                 mesh: o3d.geometry.TriangleMesh | None = None) -> dict[str, float]:
    out = {
        "height_map_cm3": height_map_volume(obj_pts, plane),
        "poisson_cm3": poisson_volume(obj_pts, plane),
        "convex_hull_cm3": convex_hull_volume(obj_pts, plane),
        "n_points": float(len(obj_pts)),
        "max_height_mm": float(plane.height(obj_pts).max() * 1000) if len(obj_pts) else 0.0,
    }
    if mesh is not None:
        out["mesh_prism_cm3"] = mesh_prism_volume(crop_mesh_to_points(mesh, obj_pts), plane)
    return out


# ---- space carving (solid volume; the alternative to plane closing) ----------------------------

def depth_views(scan, stride: int = 2, min_conf: int = 2, max_depth: float = 0.8) -> list:
    """[(K_depth, T_cw, depth)] per good frame, depth masked exactly as `fuse.fuse` does (0 = no return)."""
    return [(f.K_depth, f.T_cw, f.masked_depth(min_conf=min_conf, max_depth=max_depth))
            for f in scan.good_frames(stride)]


def carve_survivors(X: np.ndarray, views, margin: float = 0.004, min_votes: int = 1, pix_off: float = 0.5,
                    carve_no_return: bool = False, outside=None) -> np.ndarray:
    """Space carving core: bool (N,) of points of `X` (world, metres) that no camera sees past.

    views: iterable of (K, T_cw, depth): K 3x3 for the depth image, T_cw 4x4 OpenCV camera-to-world, depth HxW
    metres (<= 0 / nan = no return; inf allowed). A point is "seen past" by a view when it projects inside the image
    and its depth z < observed depth - `margin` (so a point behind or within `margin` of the visible surface stays).
    It is removed after `min_votes` such views (>1 shrugs off single flying pixels). `pix_off` is 0.5 when K puts
    pixel centres on integer indices (Frame.K_depth), 0.0 when centres are at index + 0.5. `carve_no_return`:
    a pixel without a return also carves (only safe on clean depth, e.g. a renderer; real LiDAR has dropouts).
    Shared by run_meal (--volume carve), eval/mf3d_e2e_diag.py and eval/mf3d_views.py.
    `outside` (opt-in silhouette evidence, foodscan.mask_evidence): list parallel to `views` of bool maps on the depth grid (True =
    the pixel is outside the dilated union of every food mask) or None (view without usable masks: no vote). A point also gets a
    vote from such a view when it projects onto an outside pixel WITH a depth return and is not behind that surface by more than
    `margin` (behind it = occluded by whatever the pixel shows, no evidence); at most one vote per view. Pixels of another food
    item are inside the union, so a neighbour never carves this item.
    """
    votes = np.zeros(len(X), np.int16)
    keep = np.ones(len(X), bool)
    for k_view, (K, T, depth) in enumerate(views):
        idx = np.nonzero(keep)[0]
        if len(idx) == 0:
            break
        c = (X[idx] - T[:3, 3]) @ T[:3, :3]                  # world -> camera (OpenCV)
        z = c[:, 2]
        zs = np.where(z > 1e-6, z, 1.0)
        u = np.floor(K[0, 0] * c[:, 0] / zs + K[0, 2] + pix_off).astype(int)
        v = np.floor(K[1, 1] * c[:, 1] / zs + K[1, 2] + pix_off).astype(int)
        h, w = depth.shape
        ins = (z > 1e-6) & (u >= 0) & (u < w) & (v >= 0) & (v < h)
        d = np.full(len(idx), -1.0)
        d[ins] = depth[v[ins], u[ins]]
        d = np.where(d > 0, d, np.inf if carve_no_return else -1.0)     # also catches nan
        d[~ins] = -1.0
        vote = z < d - margin
        if outside is not None and outside[k_view] is not None:
            vote |= (d > 0) & outside[k_view][v.clip(0, h - 1), u.clip(0, w - 1)] & (z <= d + margin)
        votes[idx[vote]] += 1
        keep &= votes < min_votes
    return keep


# Carving margin = c x (the scan's own depth noise). Defaults calibrated on the dev categories of the MF3D sim at
# sigma 1-4 mm + iPad artefacts (results/metafood3d/e2e/runs/geom_adaptive/adaptive.md).
CARVE_MARGIN_K = 1.0         # c: margin = max(floor, c * sigma_hat)
CARVE_MARGIN_FLOOR = 0.001   # m
CARVE_VOTE_FRAC = 0.05       # min_votes = max(CARVE_MIN_VOTES, ceil(frac * n_views))
CARVE_MIN_VOTES = 2          # floor of min_votes (a single view's noise or flying pixel cannot carve)


def depth_noise_sigma(views, plane: Plane, stride: int = 3, band: float = 0.02) -> float | None:
    """Per-ray depth noise (m) measured on the scan itself: robust spread of (observed - predicted) depth on the table.

    For every pixel of every view the depth at which the ray meets the support plane is predicted; pixels within `band`
    of it are table (objects and flying pixels fall outside or are rejected by the median), and sigma = 1.4826 x the
    median |residual| about ZERO (not about the median), so a per-view depth offset or pose jitter, which also make
    carving cut the object, inflates it like random noise does. None when too few table pixels."""
    res = []
    for K, T, depth in views:
        d = depth[::stride, ::stride]
        v, u = np.mgrid[0:depth.shape[0]:stride, 0:depth.shape[1]:stride]
        dc = np.stack([(u - K[0, 2]) / K[0, 0], (v - K[1, 2]) / K[1, 1], np.ones(u.shape)], -1)   # K_depth: pixel centres on integers
        slope = (dc @ T[:3, :3].T) @ plane.normal                    # d height / d z along the ray
        h0 = plane.height(T[:3, 3][None])[0]
        ok = (d > 0) & (slope < -1e-3)
        zp = np.where(ok, -h0 / np.where(ok, slope, -1.0), 0.0)
        r = (d - zp)[ok & (np.abs(d - zp) < band)]
        res.append(r)
    r = np.concatenate(res) if res else np.zeros(0)
    return float(1.4826 * np.median(np.abs(r))) if len(r) > 2000 else None


def carve_margin(sigma: float | None, k: float | None = None, floor_mm: float | None = None,
                 fixed_mm: float | None = None) -> float:
    """Margin in m. `fixed_mm` overrides; else max(floor, k x sigma) (sigma None: the floor)."""
    if fixed_mm is not None:
        return fixed_mm / 1000
    k = CARVE_MARGIN_K if k is None else k
    floor = CARVE_MARGIN_FLOOR if floor_mm is None else floor_mm / 1000
    return max(floor, k * (sigma or 0.0))


def auto_carve(views, sigma: float | None, centre: np.ndarray, plane: Plane, min_views: int = 8,
               max_gap_deg: float = 210.0, sigma_range=(0.0003, 0.012)) -> tuple[bool, str]:
    """(carve?, reason) for --volume auto: enough views, spread in azimuth about `centre`, and a sane noise estimate."""
    if len(views) < min_views:
        return False, f"{len(views)} views < {min_views}"
    u, v = plane.basis()
    rel = np.array([T[:3, 3] - centre for _, T, _ in views])
    az = np.sort(np.arctan2(rel @ v, rel @ u))
    gap = np.degrees(np.max(np.diff(np.r_[az, az[0] + 2 * np.pi])))
    if gap > max_gap_deg:
        return False, f"largest azimuth gap {gap:.0f} deg > {max_gap_deg:.0f}"
    if sigma is None or not sigma_range[0] <= sigma <= sigma_range[1]:
        return False, f"depth noise estimate {sigma} outside {sigma_range}"
    return True, f"{len(views)} views, azimuth gap {gap:.0f} deg, sigma {sigma * 1000:.1f} mm"


def carve_plan(mode: str, views, plane: Plane, centre: np.ndarray, k: float | None = None, floor_mm: float | None = None,
               fixed_mm: float | None = None, cap_mm: float | None = None) -> tuple[bool, float, dict]:
    """(use carving, margin m, info) for volume mode 'carve' (always) or 'auto' (`auto_carve` gate; else plane closing).
    `cap_mm` (opt-in, default None = off): margin = min(margin, cap) and the upper sigma limit of the auto gate is dropped (a scan whose noise
    estimate is inflated by pose drift is carved with the capped margin instead of falling back to plane closing)."""
    sigma = depth_noise_sigma(views, plane)
    margin = carve_margin(sigma, k, floor_mm, fixed_mm)
    if cap_mm is not None:
        margin = min(margin, cap_mm / 1000)
    use, why = ((True, "forced") if mode == "carve" else
                auto_carve(views, sigma, centre, plane, **({"sigma_range": (0.0003, float("inf"))} if cap_mm is not None else {})))
    return use, margin, {"mode": mode, "used": use, "why": why, "sigma_mm": None if sigma is None else sigma * 1000,
                         "margin_mm": margin * 1000}


def make_owner(pts: np.ndarray, labels: np.ndarray):
    """(KD-tree, labels) over the food-labelled points (label > 0) of the fused cloud, for `carve_item_volume`."""
    from scipy.spatial import cKDTree
    m = labels > 0
    return (cKDTree(pts[m]), labels[m]) if m.any() else None


def carve_item_volume(item_pts: np.ndarray, plane: Plane, views, owner=None, item_id: int | None = None,
                      vox: float = 0.002, margin: float = 0.002, min_votes: int | None = None,
                      cap_to_surface: bool = True, vote_frac: float | None = None, interface: bool = False,
                      outside=None, floor=None) -> tuple[float, dict]:
    """Carved (solid) volume in mL of one item resting on `plane`.

    Candidate voxels (`vox` grid in the plane basis, centres above the plane) are the columns under the item's
    plan-view footprint (`_plan_occupancy` of its points, so table next to the item is never a candidate), up to the
    visible top surface of each column (`cap_to_surface`: the per-cell maximum height of the item's points, holes
    filled like `height_map_volume`; this is the plane-closed solid, so carving can only remove volume). Without the cap the
    candidates reach `margin` above the highest point and the survivors keep a shell of up to `margin` x cos(view angle)
    over the whole surface, which is a few tens of percent on a small item. `carve_survivors` then removes everything
    a camera sees past. With `owner` (`make_owner`) and `item_id`, survivors count only if the nearest food-labelled
    point of the cloud is this item's, so a touching neighbour hidden inside the footprint is not added. Undercuts and
    overhangs end up empty where a low view sees under them. Needs a plane support, not a container.
    `floor` (opt-in, default None = the flat `plane`): callable plan coordinates (`plane.project_2d`) -> height (m) above `plane` of a curved / raised
    support surface under the item (foodscan.dish_surface). The voxel columns are then built in surface-relative height (the item's heights are measured
    from the surface, the column bottoms sit on it), so the contact face stays flat in grid space and the interface / hull features keep working.
    The margin should be `carve_margin(depth_noise_sigma(...))` = max(1 mm, 1.0 x the scan's own per-ray depth noise) with
    min_votes max(2, ceil(0.05 x n_views)) (CARVE_* constants; geom_adaptive/adaptive.md): a fixed 2 mm margin was right
    for 1 mm sensor noise but eroded 20-40 % at 3-6 mm. Multi-view only: from one view nothing can
    be carved and the per-cell-maximum cap is a few points above the mesh prism.
    """
    if len(item_pts) == 0 or not views:
        return 0.0, {"carve_voxels": 0}
    occ, uv0 = _plan_occupancy(item_pts, plane, vox)
    ii, jj = np.nonzero(occ)
    h = plane.height(item_pts)
    if floor is not None:
        h = h - floor(plane.project_2d(item_pts))
    hmax = float(h.max())
    hs = (np.arange(int(np.ceil((hmax + (0.0 if cap_to_surface else margin)) / vox))) + 0.5) * vox
    u, v = plane.basis()
    a, b = uv0[0] + (ii + 0.5) * vox, uv0[1] + (jj + 0.5) * vox
    X = (a[:, None, None] * u + b[:, None, None] * v
         + (hs[None, :, None] - plane.d) * plane.normal)
    if floor is not None:
        X = X + floor(np.stack([a, b], 1))[:, None, None] * plane.normal
    if cap_to_surface:
        c = np.floor((plane.project_2d(item_pts) - uv0) / vox).astype(int)
        top = np.full(occ.shape, np.nan)
        np.fmax.at(top, (c[:, 0], c[:, 1]), h)
        top = _fill_nan_inside_footprint(top)
        top = np.where(np.isnan(top), np.nanmedian(top), top)
        cand = hs[None, :] <= top[ii, jj][:, None]
        X = X[cand]
    else:
        cand = np.ones((len(ii), len(hs)), bool)
    vf = CARVE_VOTE_FRAC if vote_frac is None else vote_frac
    mv = max(CARVE_MIN_VOTES if min_votes is None else min_votes, int(np.ceil(vf * len(views))))
    keep = carve_survivors(X.reshape(-1, 3), views, margin=margin, min_votes=mv, outside=outside)
    X = X.reshape(-1, 3)
    keep0 = keep.copy()
    if owner is not None and item_id is not None and keep.any():
        _, nn = owner[0].query(X[keep])
        keep[np.nonzero(keep)[0][owner[1][nn] != item_id]] = False
    info = {"carve_voxels": int(keep.sum()), "carve_candidates": len(X), "min_votes": mv}
    if interface and keep.any():
        info["interface"] = carve_interface(keep, keep0, cand, occ.shape, ii, jj, len(hs), uv0, plane, vox)
        info["grid"] = (keep, cand, occ, ii, jj, len(hs), uv0, vox)     # survivor grid for foodscan.hull_excess (opt-in consumers only)
    return float(keep.sum() * vox ** 3 * M3_TO_CM3), info


def carve_interface(keep, keep0, cand, shape2, ii, jj, nh, uv0, plane: Plane, vox: float, max_faces: int = 600) -> dict:
    """Where the carve cut the hull: area (m2) of the survivor/carved boundary of `carve_item_volume`, plus a deterministic
    sample (<= max_faces) of face positions and outward unit normals (world frame).

    `keep` = final survivors (flat over the candidates `cand`, a (len(ii), nh) mask of the dense grid), `keep0` = survivors
    before the owner filter (a voxel the owner filter removed is a neighbour's, not a carve cut). A face is a survivor voxel
    side whose neighbour is a candidate that a camera carved. Normals come from the gradient of the Gaussian-smoothed
    survivor grid; every staircase face of normal n stands for 1 / (|nx| + |ny| + |nz|) of its area."""
    from scipy import ndimage
    S = np.zeros(tuple(shape2) + (nh,), bool)
    Cv = np.zeros_like(S)
    sub = np.zeros((len(ii), nh), bool)
    sub[cand] = keep
    S[ii, jj] = sub
    sub = np.zeros((len(ii), nh), bool)
    sub[cand] = ~keep0
    Cv[ii, jj] = sub
    g = np.stack(np.gradient(ndimage.gaussian_filter(S.astype(np.float32), 1.0)), -1)
    u, v = plane.basis()
    axes = np.stack([u, v, plane.normal])
    pos, nrm, w = [], [], []
    for ax in range(3):
        for sgn in (1, -1):
            nb = np.zeros_like(Cv)
            sl_dst = [slice(None)] * 3
            sl_src = [slice(None)] * 3
            sl_dst[ax], sl_src[ax] = (slice(0, -1), slice(1, None)) if sgn == 1 else (slice(1, None), slice(0, -1))
            nb[tuple(sl_dst)] = Cv[tuple(sl_src)]
            idx = np.argwhere(S & nb)
            if len(idx) == 0:
                continue
            n = -g[tuple(idx.T)]
            n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
            c = (idx + 0.5) * vox
            c[:, :2] += uv0
            c[:, ax] += 0.5 * sgn * vox
            pos.append(c[:, 0:1] * u + c[:, 1:2] * v + (c[:, 2:3] - plane.d) * plane.normal)
            nrm.append(n @ axes)
            w.append(1.0 / np.maximum(np.abs(n).sum(1), 1.0))
    if not pos:
        return {"area_m2": 0.0, "n_faces": 0, "pos": np.zeros((0, 3)), "nrm": np.zeros((0, 3)), "w": np.zeros(0)}
    pos, nrm, w = np.concatenate(pos), np.concatenate(nrm), np.concatenate(w)
    k = max(1, -(-len(w) // max_faces))
    return {"area_m2": float(w.sum() * vox * vox), "n_faces": int(len(w)), "pos": pos[::k], "nrm": nrm[::k], "w": w[::k]}


def hull_shell_offset(cosines: np.ndarray, sigma, margin: float, min_votes: int, n_x: int = 160) -> np.ndarray:
    """Expected net outward offset (m) of a carved hull from the true surface, per surface patch (derived, no fitted constant).

    cosines (F, V): cos of the angle between the patch's outward normal and the direction to each of the V cameras (<= 0: that
    camera does not see the patch). A voxel at signed normal distance x (+ outside) lies x / c in front of / behind the surface
    along the ray of a camera with cosine c, and that camera carves it when x / c > margin - n, n ~ N(0, sigma^2) its depth
    noise at the surface: probability p = Phi((x / c - margin) / sigma). `sigma` is a scalar or an (F, V) array (per face and
    camera, see `carve_shell_model_ml`: depth noise plus the pixel-sampling spread). Cameras vote independently and the voxel
    is removed at `min_votes` votes, so P_keep(x) = P(votes < min_votes) (Poisson-binomial). The net offset is
    t = integral of (P_keep(x) - [x < 0]) dx: the margin shell outside (about margin x the min_votes-th smallest cosine in the
    noise-free limit) minus the noise erosion inside. Patches seen by fewer than min_votes cameras are not carved at all (a
    hidden-volume term, not a shell): nan. Noise is taken white and independent per view (real LiDAR noise is spatially
    correlated)."""
    from scipy.special import ndtr
    F, V = cosines.shape
    seen = cosines > 1e-3
    c = np.where(seen, cosines, 1.0)
    sig = np.broadcast_to(np.maximum(sigma, 1e-5), (F, V))
    X = margin + 6 * float(sig[seen].max()) if seen.any() else margin
    x = np.linspace(-X, X, n_x)
    dp = np.zeros((F, min_votes, n_x))
    dp[:, 0] = 1.0
    for i in range(V):
        p = ndtr((x[None, :] / c[:, i:i + 1] - margin) / sig[:, i:i + 1]) * seen[:, i:i + 1]
        dp[:, 1:] = dp[:, 1:] * (1 - p[:, None]) + dp[:, :-1] * p[:, None]
        dp[:, 0] *= (1 - p)
    y = dp.sum(1) - (x < 0)[None, :]
    t = ((y[:, 1:] + y[:, :-1]) * np.diff(x)[None, :]).sum(1) / 2          # trapezoid (np.trapz is gone in numpy 2)
    t[seen.sum(1) < min_votes] = np.nan
    return t


def carve_shell_model_ml(carved_ml: float, iface: dict, views, sigma: float | None, margin_m: float, min_votes: int,
                         scale: float = 1.0, pixel_spread: bool = True) -> float:
    """Carved volume minus scale x (the carve boundary area x its expected margin-shell offset): the continuous replacement
    for the constant shell + hard margin switch. `iface` is `carve_item_volume(..., interface=True)[1]["interface"]`; the offset per
    face is `hull_shell_offset` for the cameras that see that face (poses from `views`). `pixel_spread`: the depth image is looked up at the
    voxel's pixel centre, so on a surface seen at angle theta the depth is off by up to half a pixel x tan(theta) (uniform: variance
    (rho tan theta)^2 / 12, rho = pixel size at the face); added to sigma^2 per camera. Never below half the carved volume; identity
    without a boundary or a noise estimate."""
    if carved_ml <= 0 or not iface or iface["n_faces"] == 0 or sigma is None or scale == 0:
        return float(carved_ml)
    cams = np.array([T[:3, 3] for _, T, _ in views])
    d = cams[None, :, :] - iface["pos"][:, None, :]
    dist = np.maximum(np.linalg.norm(d, axis=2), 1e-9)
    cos = np.einsum("fvk,fk->fv", d, iface["nrm"]) / dist
    sig = np.full(cos.shape, sigma)
    if pixel_spread:
        f = np.array([K[0, 0] for K, _, _ in views])
        cc = np.clip(cos, 0.15, 1.0)
        sig = np.sqrt(sigma ** 2 + (dist / f[None, :]) ** 2 * (1 - cc ** 2) / cc ** 2 / 12)
    t = hull_shell_offset(cos, sig, margin_m, min_votes)
    ok = np.isfinite(t)
    if not ok.any():
        return float(carved_ml)
    t_bar = float(np.average(t[ok], weights=iface["w"][ok]))
    return float(max(carved_ml - scale * t_bar * iface["area_m2"] * M3_TO_CM3, CARVE_SHELL_MIN_FRAC * carved_ml))


def carved_mass_volume(carved_ml: float, kind: str) -> float:
    """Volume to pass as `volume_envelope_ml` to density_table.estimate_mass for a carved volume.

    Carving is a visual hull with the undercut removed, i.e. what ENVELOPE_RATIO['single'] (1.28, "envelope over the
    whole-item body", mostly plane-closing overshoot) is there to remove, so 'single' (solid x material rule, divides
    by the ratio) gets carved x ratio and ends up with solid = carved. Every other kind keeps its rule: the bulk
    densities (USDA cup weights, density.md) are mass / loose-pile volume incl. air gaps, which a hull still includes,
    and leaf / topping ratios cover voids and films that carving cannot see."""
    from .density_table import ENVELOPE_RATIO
    return carved_ml * ENVELOPE_RATIO["single"] if kind == "single" else carved_ml


# ---- per-item result: envelope + solid estimate + geometry for the mass step --------------

def _plan_occupancy(item_pts: np.ndarray, plane: Plane, cell: float):
    """Plan-view occupancy of `item_pts` on a `cell` grid in the plane basis, closed by one cell and hole-filled.

    Returns (occ, uv0): cell (i, j) has its centre at uv0 + ((i, j) + 0.5) * cell in `plane.project_2d` coordinates."""
    from scipy import ndimage
    uv = plane.project_2d(item_pts)
    pad = 2
    ij = np.floor((uv - uv.min(0)) / cell).astype(int) + pad
    occ = np.zeros(ij.max(0) + pad + 1, bool)
    occ[ij[:, 0], ij[:, 1]] = True
    occ = ndimage.binary_closing(occ, structure=np.ones((3, 3), bool))
    occ = ndimage.binary_fill_holes(occ)
    return occ, uv.min(0) - pad * cell


def item_geometry(item_pts: np.ndarray, ref, cell: float = 0.002) -> dict:
    """Footprint area (cm^2) and height above the support (mm, p95 and max) of one item's points.

    `ref` is a Plane or a container.Support (anything with `.relative_height`). The footprint is the
    2 mm-cell occupancy of the points' plan view, closed by one cell and hole-filled (so LiDAR
    dropouts inside the item count), which is what the thin-layer mass rule multiplies by thickness."""
    if len(item_pts) == 0:
        return {"footprint_cm2": 0.0, "height_mm": 0.0, "height_max_mm": 0.0}
    plane = getattr(ref, "plane", ref)
    h = ref.relative_height(item_pts) if hasattr(ref, "relative_height") else ref.height(item_pts)
    occ, _ = _plan_occupancy(item_pts, plane, cell)
    return {"footprint_cm2": float(occ.sum() * cell * cell * 1e4),
            "height_mm": float(np.percentile(h, 95) * 1e3), "height_max_mm": float(h.max() * 1e3)}


# Plane closing fills straight down from the visible top surface, so it over-counts rounded items with an undercut or
# underside (+21..26 % on MF3D isolated items). The part of the prism under the rim shelf (footprint x rim height) is the
# wasted part: waste = k x A x h_rim, k=0.20 fitted on MF3D dev categories only (results/metafood3d/e2e/runs/underside_v1).
UNDERSIDE_K = 0.20
UNDERSIDE_RIM_MM = (2.0, 6.0)     # rim band: footprint cells this far inside the footprint edge
UNDERSIDE_MIN_FRAC = 0.5          # never remove more than half of the envelope


def underside_corrected_ml(volume_envelope_ml: float, item_pts: np.ndarray, ref, k: float | None = None,
                           cell: float = 0.002) -> float:
    """Plane-closing envelope minus the underside waste k x footprint area x rim height (mL).

    h_rim = median height of the 2 mm cell-mean top surface in a band 2-6 mm inside the footprint edge, so a dome or
    flat pile (rim near the support) loses little and a rounded body whose widest part sits high loses more.
    `ref` is a Plane or a container.Support. Apply to the plane-closing path only, never to a carved volume."""
    if len(item_pts) == 0 or volume_envelope_ml <= 0:
        return float(volume_envelope_ml)
    from scipy import ndimage
    k = UNDERSIDE_K if k is None else k
    plane = getattr(ref, "plane", ref)
    h = ref.relative_height(item_pts) if hasattr(ref, "relative_height") else ref.height(item_pts)
    occ, uv0 = _plan_occupancy(item_pts, plane, cell)
    ij = np.clip(np.floor((plane.project_2d(item_pts) - uv0) / cell).astype(int), 0, np.array(occ.shape) - 1)
    flat = ij[:, 0] * occ.shape[1] + ij[:, 1]
    n = occ.size
    with np.errstate(invalid="ignore", divide="ignore"):
        g = (np.bincount(flat, weights=h, minlength=n) / np.bincount(flat, minlength=n)).reshape(occ.shape)
    g[~occ] = np.nan
    g = _fill_nan_inside_footprint(g)
    d = ndimage.distance_transform_edt(occ) * cell
    band = occ & (d > UNDERSIDE_RIM_MM[0] * 1e-3) & (d <= UNDERSIDE_RIM_MM[1] * 1e-3) & ~np.isnan(g)
    if not band.any():
        return float(volume_envelope_ml)
    waste = k * occ.sum() * cell * cell * float(np.median(g[band])) * M3_TO_CM3
    return float(max(volume_envelope_ml - waste, UNDERSIDE_MIN_FRAC * volume_envelope_ml))


# Carving keeps every voxel within `margin` in front of the visible surface, so a carved volume carries a shell of about
# margin x (visible surface area); depth noise over-carves part of it back. The net excess is a CONSTANT ~0.7 mm shell
# over the margin range 1-4 mm (k x sigma_hat), not margin-proportional (results/metafood3d/e2e/runs/carve_residual_v1).
# Not applied above CARVE_SHELL_MAX_MARGIN_MM: the iPad-artifact condition (margin ~6 mm) is already unbiased.
CARVE_SHELL_MM = 0.7                 # shipped value from the MF3D dev fit (carve_residual_v1/README.md); 0 = off
CARVE_SHELL_MAX_MARGIN_MM = 4.5
CARVE_SHELL_MIN_FRAC = 0.5


def carve_shell_corrected_ml(carved_ml: float, margin_mm: float, shell_mm: float | None = None, taper_mm: float = 0.0) -> float:
    """Carved volume minus shell_mm x the surface area of the equal-volume sphere (mL); identity when margin_mm is above
    CARVE_SHELL_MAX_MARGIN_MM. Never below half the carved volume. `taper_mm` (opt-in, default 0 = the hard switch): the shell weight falls
    linearly from 1 to 0 over CARVE_SHELL_MAX_MARGIN_MM +- taper_mm instead of dropping from 1 to 0 at the limit."""
    shell_mm = CARVE_SHELL_MM if shell_mm is None else shell_mm
    if taper_mm > 0:
        shell_mm *= min(1.0, max(0.0, (CARVE_SHELL_MAX_MARGIN_MM + taper_mm - margin_mm) / (2 * taper_mm)))
    elif margin_mm > CARVE_SHELL_MAX_MARGIN_MM:
        return float(carved_ml)
    if carved_ml <= 0 or shell_mm == 0:
        return float(carved_ml)
    area = (36 * np.pi * (carved_ml * 1e-6) ** 2) ** (1 / 3)
    return float(max(carved_ml - shell_mm * 1e-3 * area * M3_TO_CM3, CARVE_SHELL_MIN_FRAC * carved_ml))


def item_volume_result(volume_envelope_ml: float, item_pts: np.ndarray, ref, name: str,
                       kind: str | None = None, carved_ml: float | None = None) -> dict:
    """The volume fields every item carries.

    volume_envelope_ml  mesh-prism / height-map integral above the support (visible top surface closed
                        to the container, voids included); `volume_ml` is kept as an alias of it
    volume_solid_est_ml envelope / ENVELOPE_RATIO[kind] (density_table.py, medians from results/rq1/envelope.md)
    kind                `kind` if valid, else inferred from the name via density_table.infer_kind
    carved_ml           (--volume carve) space-carved volume: `volume_carved_ml`, `volume_ml` and `volume_solid_est_ml`
                        follow it (solid = carved for 'single', else carved / ratio) and `mass_volume_ml` is what the
                        mass rule takes in place of the envelope (`carved_mass_volume`). The envelope stays reported.
    """
    from .density_table import ENVELOPE_RATIO, infer_kind, volume_solid_est
    k, how = infer_kind(name, kind)
    out = {"kind": k, "kind_source": how, "volume_envelope_ml": float(volume_envelope_ml),
           "volume_ml": float(volume_envelope_ml), "envelope_ratio": ENVELOPE_RATIO[k],
           "volume_solid_est_ml": float(volume_solid_est(volume_envelope_ml, k)),
           **item_geometry(item_pts, ref)}
    if carved_ml is None and volume_envelope_ml > 0:    # plane-closing path only; the mass rule keeps the raw envelope
        out["volume_ml"] = underside_corrected_ml(volume_envelope_ml, item_pts, ref)
    if carved_ml is not None:
        out.update(volume_carved_ml=float(carved_ml), volume_ml=float(carved_ml),
                   mass_volume_ml=float(carved_mass_volume(carved_ml, k)),
                   volume_solid_est_ml=float(carved_ml if k == "single" else volume_solid_est(carved_ml, k)))
    return out
