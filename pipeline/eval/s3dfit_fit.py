"""s3dfit_fit: the library of fits that place a shape from what the scan knows, and the three volumes of a placed shape (docs/S3D_FIT_METHODS.md; track MAIN/s3dfit, stage 1b).

Array-based; metres, world frame; no file format of the pipeline.  Nothing in this module reads or accepts a truth value: the fits take a shape, a start placement and a `Scan` (what the sensor knows).

    Shape(verts, faces)                    precomputed once per mesh: signed distance field (SDF) in a canonical frame, interior lattice, surface samples, convex hull
    Placement(A, t)                        x_world = A @ x_mesh + t   (x_mesh in the mesh's own units and frame; A = s R for a similarity)
    Scan(P, n, d, C, C_affine, sigma, sil, outline_px)   P observed item points, item plane (height = x @ n + d >= 0), C carve survivors (bool grid) and the affine of its voxel centres, depth noise,
                                           optional silhouettes (make_silhouette) and optional per-point distance to the mask outline in px
    fit_e0(shape, start, scan)             the midterm's extent step (calls eval.s3deasy_fit.extent_scale_rel)
    fit_e0i(shape, start, scan)            E0 followed by the rigid ICP of S_hid (eval.splat_s3d.s3d_icp.icp, scale fixed)
    fit_r(shape, start, scan, mode)        mode 'r1': similarity (scale, rotation, shift; the vertical shift is fixed by contact); 'r2': r1 plus a stretch along the plane normal; 'r3': the survey's
                                           reduced fit (yaw about the normal, shift, horizontal and vertical scale, tilt of the start kept) with silhouette term, scale guard and log-scale prior
    volumes(shape, placement, scan, v_base, f_grid)    V_close, V_tight, V_mesh (and V_sil with the caller's hull x height-map grid F) of a placed shape
    silhouette_iou(shape, placement, scan.sil)         S_sil: mean IoU of the placed shape's outline and the item masks (also returned by every fit as `s_sil`)
    do_no_harm(res_med_mm, frac_out)       the fallback rule

Objective of the fits R1 / R2 / R3 (all terms in m^2; formulas in docs/S3D_FIT_METHODS.md section 2):
    J = J_seen + LAMBDA_FREE J_free [+ LAMBDA_SIL J_sil + J_prior for R3]
    J_seen = mean over the best (1 - TRIM) of the observed points of rho_delta(r_i), r_i = signed distance (m) of observed point i to the placed shape's surface (trilinear lookup in the SDF),
             rho_delta(r) = r^2 for |r| <= delta, delta (2 |r| - delta) beyond (Huber), delta = HUBER_K * max(sigma, SIGMA_FLOOR_M)
    J_free = mean over surface samples x_k of the placed shape of max(0, e(x_k) - tau)^2, e(x) = distance (m) from x into the voxels the carve saw empty (0 inside C and outside the grid), tau = max(sigma, SIGMA_FLOOR_M)
    J_sil  = mean over outline rays of the item masks of rho(min_t SDF_world(ray(t))): zero when the ray is tangent to the placed shape; positive when the shape misses the outline (mask pixels
             uncovered), negative when the ray goes through the shape (the shape falls outside the mask)
    support: the vertical translation is not a parameter: the lowest vertex of the placed shape sits on the item plane (nothing below it, by construction).
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field

import numpy as np
from scipy import ndimage as ndi
from scipy.optimize import least_squares
from scipy.spatial import ConvexHull, cKDTree
from scipy.spatial.transform import Rotation as Rot

from eval.s3deasy_fit import extent_scale_rel
from eval.splat_s3d.s3d_icp import icp

# ----------------------------------------------------------------------------------------------------------------------------- constants (value; source)
REACH_M = 0.004               # survivors farther than 4 mm from every point of P count in X_M (eval.splat_c_fit.DOBS_M; docs/S3D_EASY.md 0.9.9)
X_CLIP = 0.5                  # X_M is clipped to [0, 0.5 x survivors volume] (eval.s3deasy_fit.HID_CLIP; docs/SPLAT_FUSION.md C.3)
TRIM = 0.15                   # the worst 15 % of the seen-surface residuals are dropped (s3d_icp.icp trim = 0.85, the ICP of S_hid)
SIGMA_FLOOR_M = 0.001         # floor of the noise level: the carve margin max(1 mm, sigma) of foodscan.volume.carve_margin
HUBER_K = 2.0                 # Huber threshold = 2 sigma (development runs on separate seeds, docs/S3D_FIT_METHODS.md 2.3)
LAMBDA_FREE = 1.0             # equal weight per unit area for the seen-surface and the free-space term (docs/S3D_FIT_METHODS.md 2.3)
SCALE_STARTS = (0.8, 1.0, 1.25)          # re-scaled copies of the start (planner, docs/S3D_FIT.md 0.5 and the task text)
TURN_STARTS_DEG = (0, 90, 180, 270)      # copies turned about the plane normal
N_OBS = (400, 1500)           # observed points used in stage 1 (all starts, short) and stage 2 (the refined ones)
N_SURF = (400, 1500)          # shape surface samples of the free-space term in stage 1 and stage 2
OUTER = (2, 6)                # trimmed-IRLS outer iterations
NFEV = (12, 40)               # least_squares evaluations per inner solve
OUTER_SIL = (2, 4)            # the same for the fits with the silhouette term (costlier evaluations)
NFEV_SIL = (12, 30)
SIL_FRAMES = 10               # R3: frames used for the outline rays (evenly spaced)
SIL_RAYS = 36                 # R3: outline rays per frame
SIL_WIDTH = 240               # R3: masks are reduced to about this width in px (a quarter of 960)
SIL_K = 12                    # R3: samples along a ray (the minimum is refined by a parabola through the three samples around it)
SIL_SPAN = 1.1                # R3: the ray is sampled over +-1.1 bounding radii of the placed shape around its centre
SIL_DELTA_MIN_M = 0.0025      # R3: Huber threshold of the silhouette term, at least one pixel of the reduced mask at 0.45 m
LAMBDA_SIL = 1.0              # R3: weight of the silhouette term (equal weight per outline ray and per observed point, development runs, docs/S3D_FIT_METHODS.md 2.3)
PRIOR_SIGMA_LOG = 0.3         # R3: weak prior on log s and log kappa: (2 mm / 0.3)^2 per unit log^2, i.e. a factor 1.35 costs (2 mm)^2
PRIOR_W = (0.002 / PRIOR_SIGMA_LOG) ** 2
GUARD = (0.65, 1.6)           # R3: guard of the horizontal scale around the start scale (development runs, docs/S3D_FIT_METHODS.md 2.3)
KAPPA_BOUNDS = (0.7, 1.4)     # R3 / R2: bounds of the vertical stretch s_z / s_xy
OUTLINE_PX_MIN = 3.0          # R3 with per-point pixel information: observed points within 3 px (960-px units) of the mask outline are left out
DNH_MAX_RES_MM = 3.0          # do-no-harm: median seen-surface residual above this falls back (frozen from block A: the pair of `dnh_rule_best`, docs/S3D_FIT_METHODS.md section 5; the provisional value was S_hid's 4 mm)
DNH_MAX_OUT = 0.15            # do-no-harm: more than this fraction of the shape's volume outside C falls back (frozen from block A: the pair of `dnh_rule_best`, docs/S3D_FIT_METHODS.md section 5)
DNH_MIN_S_SIL = 0.95          # do-no-harm: S_sil below this falls back (frozen from block A: T_S of `dnh_rule_sil`, the best of 0.70 .. 0.95 on the cal half, docs/S3D_FIT_METHODS.md section 5)
SDF_N_GRID = 80               # SDF grid: nodes along the longest extent
SDF_MIN_ACROSS = 16           # ... and at least this many nodes across the shortest extent (thin shapes)
SDF_MARGIN = 0.12             # grid margin around the shape, in units of the longest extent
SDF_BAND = 0.75               # nodes closer than 0.75 pitch to the surface take their sign from the nearest surface normal (see Shape)


# ----------------------------------------------------------------------------------------------------------------------------- small helpers
def plane_basis(n: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Two unit vectors spanning the plane of normal n (the basis of eval.s3deasy_fit.extent_scale_rel)."""
    n = np.asarray(n, float)
    u2 = np.cross(n, [1.0, 0.0, 0.0] if abs(n[0]) < .9 else [0.0, 1.0, 0.0])
    u2 = u2 / np.linalg.norm(u2)
    return u2, np.cross(n, u2)


def polar_similarity(A: np.ndarray) -> tuple[float, np.ndarray]:
    """(s, R): s = |det A|^(1/3), R the rotation factor of the polar decomposition of A (a similarity A = s R is returned exactly)."""
    U, _, Vt = np.linalg.svd(np.asarray(A, float))
    R = U @ Vt
    if np.linalg.det(R) < 0:
        U = U.copy()
        U[:, -1] *= -1
        R = U @ Vt
    return float(abs(np.linalg.det(A)) ** (1.0 / 3.0)), R


def grid_affine(origin, vox: float, R: np.ndarray | None = None) -> np.ndarray:
    """4 x 4 affine of a voxel grid: world position of the CENTRE of voxel (i, j, k) = vox * R @ (i, j, k) + origin."""
    M = np.eye(4)
    M[:3, :3] = vox * (np.eye(3) if R is None else np.asarray(R, float))
    M[:3, 3] = np.asarray(origin, float)
    return M


@dataclass(frozen=True)
class Placement:
    """x_world = A @ x_mesh + t, in the mesh's own units and frame (A = s R for a similarity; R2 adds a vertical stretch, so A is general)."""
    A: np.ndarray
    t: np.ndarray

    def __post_init__(self):
        object.__setattr__(self, "A", np.asarray(self.A, float).reshape(3, 3))
        object.__setattr__(self, "t", np.asarray(self.t, float).reshape(3))

    @classmethod
    def similarity(cls, s: float, R: np.ndarray, t) -> "Placement":
        return cls(float(s) * np.asarray(R, float), np.asarray(t, float))

    def apply(self, X) -> np.ndarray:
        return np.asarray(X, float) @ self.A.T + self.t

    @property
    def scale(self) -> float:
        return float(abs(np.linalg.det(self.A)) ** (1.0 / 3.0))


# ----------------------------------------------------------------------------------------------------------------------------- silhouettes (optional input of R3)
class Silhouette:
    """Outline rays of item masks (world): origins o (Nr, 3) and unit directions d (Nr, 3); each ray passes through the middle between a mask pixel and a 4-neighbour outside the mask.  `frames`: the reduced
    masks themselves, [(mask (Hs, Ws) bool, K (3 x 3) of that grid, T (4 x 4) camera-to-world)], for the silhouette agreement."""

    def __init__(self, o, d, frames=None):
        self.o = np.asarray(o, float).reshape(-1, 3)
        self.d = np.asarray(d, float).reshape(-1, 3)
        self.frames = list(frames or [])

    def sub(self, k: int) -> "Silhouette":
        return Silhouette(self.o[::k], self.d[::k], self.frames)

    def __len__(self) -> int:
        return len(self.o)


def _reduce_mask(m: np.ndarray, K: np.ndarray, target_width: int):
    """Block-majority reduction of a mask to about `target_width` px (ties alternate) and the intrinsics of the reduced grid (pixel centres at integer coordinates)."""
    Hh, Ww = m.shape
    f = max(1, int(round(Ww / target_width)))
    if f == 1:
        return m, K[0, 0], K[1, 1], K[0, 2], K[1, 2]
    cov = m[:Hh // f * f, :Ww // f * f].reshape(Hh // f, f, Ww // f, f).mean((1, 3))
    ii, jj = np.meshgrid(np.arange(cov.shape[0]), np.arange(cov.shape[1]), indexing="ij")
    mm = (cov > 0.5) | ((cov == 0.5) & ((ii + jj) % 2 == 0))                      # block majority; ties alternate (a fixed tie rule would shift the outline by a fraction of a pixel)
    return mm, K[0, 0] / f, K[1, 1] / f, (K[0, 2] - (f - 1) / 2) / f, (K[1, 2] - (f - 1) / 2) / f


def make_silhouette(masks, Ks, Ts, *, rays_per_frame: int = SIL_RAYS, max_frames: int = SIL_FRAMES, iou_frames: int = 24, target_width: int = SIL_WIDTH, seed: int = 0) -> Silhouette:
    """Outline rays from per-frame item masks (bool (H, W), any resolution), intrinsics Ks (3 x 3 for that mask grid, pixel centres at integer coordinates) and camera-to-world poses Ts (4 x 4, OpenCV: x right,
    y down, z forward).  Rays: at most `max_frames` evenly spaced frames, `rays_per_frame` boundary positions each (seeded); every mask is reduced to about `target_width` px by block majority.  The reduced masks of at
    most `iou_frames` evenly spaced frames are kept for `silhouette_iou`."""
    rs = np.random.RandomState(seed)
    n = len(masks)
    pick = set(np.round(np.linspace(0, n - 1, min(max_frames, n))).astype(int).tolist())
    keep = np.unique(np.round(np.linspace(0, n - 1, min(iou_frames, n))).astype(int))
    O, D, FR = [], [], []
    for i in sorted(pick | set(keep.tolist())):
        K = np.asarray(Ks[i], float)
        T = np.asarray(Ts[i], float)
        m, fx, fy, cx, cy = _reduce_mask(np.asarray(masks[i], bool), K, target_width)
        if i in keep:
            FR.append((m, np.array([[fx, 0, cx], [0, fy, cy], [0, 0, 1.0]]), T))
        if i not in pick:
            continue
        hv = np.argwhere(m[:, :-1] != m[:, 1:])
        vv = np.argwhere(m[:-1] != m[1:])
        uv = np.vstack([np.stack([hv[:, 1] + 0.5, hv[:, 0]], 1), np.stack([vv[:, 1], vv[:, 0] + 0.5], 1)])
        if len(uv) == 0:
            continue
        if len(uv) > rays_per_frame:
            uv = uv[rs.permutation(len(uv))[:rays_per_frame]]
        dc = np.stack([(uv[:, 0] - cx) / fx, (uv[:, 1] - cy) / fy, np.ones(len(uv))], 1)
        dc /= np.linalg.norm(dc, axis=1, keepdims=True)
        D.append(dc @ T[:3, :3].T)
        O.append(np.broadcast_to(T[:3, 3], (len(uv), 3)))
    return Silhouette(np.vstack(O), np.vstack(D), FR)


# ----------------------------------------------------------------------------------------------------------------------------- the scan (what the sensor knows)
class Scan:
    """The observations of a fit.  P (N, 3) observed item points (world, m); (n, d) the item plane, height = x @ n + d (the food rests on it); C (I, J, K) bool, the carve survivors
    (every voxel no frame saw empty); C_affine (4, 4): world position of the centre of voxel (i, j, k) = C_affine[:3, :3] @ (i, j, k) + C_affine[:3, 3], isotropic voxels.  Voxels outside the grid are unknown
    (never penalised); voxels inside the grid and not in C were seen empty.  sigma: depth noise level (m) or None.  sil: optional `Silhouette` (R3 only).  outline_px: optional (N,) distance of each point's
    pixel to the mask outline in px of 960 (R3 only, with use_outline)."""

    PAD = 2

    def __init__(self, P, n, d, C, C_affine, sigma: float | None = None, sil: Silhouette | None = None, outline_px=None):
        self.P = np.asarray(P, float).reshape(-1, 3)
        n = np.asarray(n, float).reshape(3)
        self.n = n / np.linalg.norm(n)
        self.d = float(d)
        self.C = np.asarray(C, bool)
        M = np.asarray(C_affine, float)
        Av = M[:3, :3]
        cols = np.linalg.norm(Av, axis=0)
        if not (np.allclose(cols, cols[0], rtol=1e-6) and np.allclose(Av.T @ Av, np.eye(3) * cols[0] ** 2, atol=1e-9 * cols[0] ** 2 + 1e-18)):
            raise ValueError("C_affine must map voxel indices to world with isotropic, orthogonal axes")
        self.vox = float(cols[0])
        self.Rv = Av / self.vox
        self.Av = Av
        self.bv = M[:3, 3].copy()
        self.sigma = None if sigma is None else float(sigma)
        self.sil = sil
        self.outline_px = None if outline_px is None else np.asarray(outline_px, float).reshape(-1)
        if self.outline_px is not None and len(self.outline_px) != len(self.P):
            raise ValueError("outline_px must have one value per point of P")
        self._cache: dict = {}

    # -- grid <-> world
    def index(self, X) -> np.ndarray:
        """Float voxel index (i, j, k) of world points (the voxel centre of (i, j, k) is at integer index)."""
        return (np.asarray(X, float) - self.bv) @ self.Rv / self.vox

    def centres(self, mask: np.ndarray | None = None) -> np.ndarray:
        idx = np.argwhere(self.C if mask is None else mask)
        return idx @ self.Av.T + self.bv

    @property
    def v_surv_m3(self) -> float:
        return float(self.C.sum() * self.vox ** 3)

    def _dist_table(self) -> np.ndarray:
        if "D" not in self._cache:
            Cp = np.pad(self.C, self.PAD, constant_values=True)             # outside the grid = unknown = allowed
            self._cache["D"] = ndi.distance_transform_edt(~Cp) * self.vox
        return self._cache["D"]

    def dist_to_C(self, X) -> np.ndarray:
        """Distance (m) from world points to the nearest voxel centre of C or of the unknown region (0 inside C and outside the grid): trilinear in the EDT of the seen-empty voxels."""
        D = self._dist_table()
        idx = self.index(X) + self.PAD
        idx = np.clip(idx, 0.0, np.array(D.shape) - 1.0)
        return ndi.map_coordinates(D, idx.T, order=1, mode="nearest")

    def seen_empty(self, X) -> np.ndarray:
        """True for world points inside the grid whose voxel was seen empty (not in C)."""
        idx = np.rint(self.index(X)).astype(int)
        shp = np.array(self.C.shape)
        ok = ((idx >= 0) & (idx < shp)).all(1)
        out = np.zeros(len(idx), bool)
        out[ok] = ~self.C[idx[ok, 0], idx[ok, 1], idx[ok, 2]]
        return out

    def _cells(self, N: int):
        """(selection, cell index of each selected point, number of cells): P thinned on a voxel grid whose pitch gives about N cells; deterministic; cached."""
        key = ("cells", int(N))
        if key in self._cache:
            return self._cache[key]
        P = self.P
        sel = np.arange(len(P))
        if len(P) > 100000:
            sel = np.random.RandomState(12345).permutation(len(P))[:100000]
        Q = P[sel]
        if len(Q) <= N:
            out = (sel, np.arange(len(Q)), len(Q))
        else:
            lo = Q.min(0)

            def lin_of(h):
                k = np.floor((Q - lo) / h).astype(np.int64)
                dims = k.max(0) + 1
                return (k[:, 0] * dims[1] + k[:, 1]) * dims[2] + k[:, 2]
            a, b = 2e-4, 0.1
            for _ in range(16):
                h = np.sqrt(a * b)
                if len(np.unique(lin_of(h))) > N:
                    a = h
                else:
                    b = h
            _, inv = np.unique(lin_of(b), return_inverse=True)
            out = (sel, inv.reshape(-1), int(inv.max()) + 1)
        self._cache[key] = out
        return out

    def thin(self, N: int) -> np.ndarray:
        """About N points: the means of P in the cells of a voxel grid, deterministic, cached."""
        sel, inv, nc = self._cells(N)
        Q = self.P[sel]
        c = np.bincount(inv, minlength=nc)
        return np.stack([np.bincount(inv, weights=Q[:, i], minlength=nc) / c for i in range(3)], 1)

    def thin_outline(self, N: int) -> np.ndarray | None:
        """Per cell of `thin(N)`: the smallest outline distance (px) of the points in it (None without outline_px)."""
        if self.outline_px is None:
            return None
        sel, inv, nc = self._cells(N)
        out = np.full(nc, np.inf)
        np.minimum.at(out, inv, self.outline_px[sel])
        return out

    def far_from_P(self, reach: float = REACH_M) -> tuple[np.ndarray, np.ndarray]:
        """(survivor centres (Ns, 3), far (Ns,) bool): far = farther than `reach` from every point of P (strictly).  Cached."""
        key = ("far", float(reach))
        if key not in self._cache:
            Xs = self.centres()
            if "tree" not in self._cache:
                self._cache["tree"] = cKDTree(self.P)
            dist = self._cache["tree"].query(Xs)[0] if len(self.P) else np.full(len(Xs), np.inf)
            self._cache[key] = (Xs, dist > reach)
        return self._cache[key]


# ----------------------------------------------------------------------------------------------------------------------------- the shape (a watertight mesh, precomputed once)
class Shape:
    """A watertight triangle mesh in its own units and frame.  Precomputes, in a canonical frame x_c = (x - c) / u (c = volume centroid, u = longest bounding-box extent): the signed distance field
    phi (negative inside) on a regular grid, accurate near the surface (unsigned distance to dense surface samples; sign from the nearest outward face normal within 0.75 pitch of the surface and from a flood
    fill from the grid border elsewhere), the interior lattice, area-uniform surface samples and the convex hull.  The canonical SDF is a function of the mesh only: the same mesh in other units or another
    frame gives the same fit to within the grid discretisation."""

    def __init__(self, verts, faces, *, n_grid: int = SDF_N_GRID, min_across: int = SDF_MIN_ACROSS, margin: float = SDF_MARGIN, max_nodes: int = 2_500_000, n_surf: int = N_SURF[1],
                 n_lat: int = 60000, seed: int = 0):
        import trimesh
        V = np.asarray(verts, float)
        F = np.asarray(faces, int)
        self.verts, self.faces = V, F
        ext = V.max(0) - V.min(0)
        umax = float(ext.max())
        bc = (V.max(0) + V.min(0)) / 2
        Vn = (V - bc) / umax
        p = min(1.0 / n_grid, float(ext.min() / umax) / min_across)
        lo, hi = Vn.min(0) - margin, Vn.max(0) + margin
        while True:
            dims = np.ceil((hi - lo) / p).astype(int) + 1
            if int(dims.prod()) <= max_nodes:
                break
            p *= 1.15
        mesh = trimesh.Trimesh(Vn, F, process=False)
        if mesh.is_watertight and mesh.volume < 0:
            mesh = trimesh.Trimesh(Vn, F[:, ::-1], process=False)
        elif not mesh.is_watertight:
            try:
                mesh = trimesh.Trimesh(Vn, F, process=False)
                mesh.fix_normals()
            except Exception:                                                                       # noqa: BLE001
                pass
        n_dense = int(min(max(mesh.area / (0.25 * p) ** 2, 20000), 300000))
        pts, fidx = trimesh.sample.sample_surface(mesh, n_dense, seed=seed)
        nrm = np.asarray(mesh.face_normals)[fidx]
        g = [lo[k] + p * np.arange(dims[k]) for k in range(3)]
        shp = tuple(int(x) for x in dims)
        ij = np.floor((pts - lo) / p + 0.5).astype(int)
        occ = np.zeros(shp, bool)
        occ[ij[:, 0], ij[:, 1], ij[:, 2]] = True
        Uc = ndi.distance_transform_edt(~occ) * p                  # coarse unsigned distance everywhere (cheap); exact-ish values from a KD-tree only within 6 pitches of the surface
        U = Uc.ravel().copy()
        nid = np.nonzero((Uc <= 6.0 * p).ravel())[0]
        nx = lo + p * np.stack(np.unravel_index(nid, shp), 1)
        Uq, jq = cKDTree(pts).query(nx)
        U[nid] = Uq
        free = U.reshape(shp) > SDF_BAND * p
        lab, _ = ndi.label(free)
        border = np.unique(np.concatenate([lab[0].ravel(), lab[-1].ravel(), lab[:, 0].ravel(), lab[:, -1].ravel(), lab[:, :, 0].ravel(), lab[:, :, -1].ravel()]))
        outside = np.isin(lab, border[border > 0])
        sgn = np.where(outside, 1.0, -1.0).ravel()
        bnd = Uq <= SDF_BAND * p
        dv = nx[bnd] - pts[jq[bnd]]
        sgn[nid[bnd]] = np.where(np.einsum("ij,ij->i", dv, nrm[jq[bnd]]) >= 0.0, 1.0, -1.0)
        phi = (U * sgn).reshape(shp)
        H = np.clip(0.5 - phi / p, 0.0, 1.0)
        hs = H.sum()
        cen = np.array([(H.sum(axis=(1, 2)) * g[0]).sum(), (H.sum(axis=(0, 2)) * g[1]).sum(), (H.sum(axis=(0, 1)) * g[2]).sum()]) / hs     # centroid in the normalised frame
        self.vol_c = float(hs * p ** 3)                                       # canonical volume (canonical unit = u)
        self.u = umax
        self.c = bc + umax * cen
        self.p = float(p)
        self.lo = lo - cen
        self.dims = np.array(dims)
        self.phi = phi
        self._g = None
        rng = np.random.RandomState(seed)
        order = rng.permutation(len(pts))
        self.surf = pts[order[:n_surf]] - cen                                   # area-uniform surface samples (canonical)
        self.surf_normals = nrm[order[:n_surf]]
        Vc = Vn - cen
        try:
            self.hull = Vc[ConvexHull(Vc).vertices]
        except Exception:                                                                           # noqa: BLE001
            self.hull = Vc[rng.permutation(len(Vc))[:5000]]
        self.rad = float(np.linalg.norm(self.hull, axis=1).max())             # canonical bounding radius about the centroid
        ins = np.argwhere(phi < 0.5 * p)
        sel = ins[rng.randint(0, len(ins), n_lat * 3)]
        xs = self.lo + p * (sel + rng.uniform(-0.5, 0.5, sel.shape))
        xs = xs[self.lookup(xs) < 0][:n_lat]
        self.lattice = xs                                                       # uniform interior points (canonical)
        self._trimesh = None
        self._midterm = None

    # -- SDF lookups (canonical frame)
    def _clamp(self, q):
        idx = (np.asarray(q, float) - self.lo) / self.p
        ic = np.clip(idx, 0.0, self.dims - 1.0)
        return idx, ic

    def lookup(self, q) -> np.ndarray:
        """Signed distance (canonical units; negative inside) at canonical points q (N, 3), trilinear; outside the grid box: the value at the box plus the distance to it."""
        idx, ic = self._clamp(q)
        v = ndi.map_coordinates(self.phi, ic.T, order=1, mode="nearest")
        return v + np.linalg.norm(idx - ic, axis=1) * self.p

    def lookup_grad(self, q) -> np.ndarray:
        if self._g is None:
            self._g = np.gradient(self.phi, self.p)
        _, ic = self._clamp(q)
        return np.stack([ndi.map_coordinates(gk, ic.T, order=1, mode="nearest") for gk in self._g], 1)

    def canonical(self, pl: Placement) -> tuple[np.ndarray, np.ndarray]:
        """(A_c, t_c): the placement of the canonical shape (t_c = world position of the volume centroid)."""
        return self.u * pl.A, pl.A @ self.c + pl.t

    def from_canonical(self, A_c: np.ndarray, t_c: np.ndarray) -> Placement:
        A = A_c / self.u
        return Placement(A, t_c - A @ self.c)

    @property
    def trimesh(self):
        """The mesh as given (process=False): the sample set of the midterm's extent step."""
        if self._trimesh is None:
            import trimesh
            self._trimesh = trimesh.Trimesh(self.verts, self.faces, process=False)
        return self._trimesh

    def midterm_volume(self) -> float:
        """The midterm's solid volume of the mesh in its own units^3 (eval.splat_s3d.s3d_common.local_volume: voxel fill of the cleaned mesh); lazy, a couple of seconds."""
        if self._midterm is None:
            from eval.splat_s3d.s3d_common import local_volume
            self._midterm = float(local_volume(self.verts, self.faces)[0])
        return self._midterm


def _trace_hits(shape: Shape, Ai: np.ndarray, t: np.ndarray, smin: float, o: np.ndarray, D: np.ndarray, t0: np.ndarray, t1: np.ndarray, iters: int = 40) -> np.ndarray:
    """Which rays o + s D (s in [t0, t1]) enter the placed shape: sphere tracing on the canonical SDF with the conservative world step phi x (smallest singular value of the placement)."""
    n = len(D)
    tt = t0.copy()
    hit = np.zeros(n, bool)
    act = np.arange(n)
    for _ in range(iters):
        if len(act) == 0:
            break
        phi = shape.lookup((o + tt[act, None] * D[act] - t) @ Ai.T)
        h = phi <= 0.0
        hit[act[h]] = True
        act = act[~h]
        tt[act] += np.maximum(phi[~h] * smin, 2e-4)
        act = act[tt[act] < t1[act]]
    return hit


def silhouette_iou(shape: Shape, pl: Placement, sil: Silhouette | None) -> float:
    """S_sil: the mean over the frames of `sil.frames` (frames with a non-empty mask) of the intersection-over-union of the placed shape's outline (rays through the pixel centres of the reduced mask grid that
    enter the shape) and the item mask; nan without frames."""
    if sil is None or not sil.frames:
        return float("nan")
    A, t = shape.canonical(pl)
    Ai = np.linalg.inv(A)
    smin = float(np.linalg.svd(A, compute_uv=False).min())
    Rw = shape.rad * float(np.linalg.norm(A, 2))
    Xh = shape.hull @ A.T + t
    out = []
    for m, K, T in sil.frames:
        if not m.any():
            continue
        pc = (Xh - T[:3, 3]) @ T[:3, :3]
        ok = pc[:, 2] > 1e-3
        ys, xs = np.nonzero(m)
        u0, u1, v0, v1 = xs.min(), xs.max(), ys.min(), ys.max()
        if ok.any():
            u = K[0, 0] * pc[ok, 0] / pc[ok, 2] + K[0, 2]
            v = K[1, 1] * pc[ok, 1] / pc[ok, 2] + K[1, 2]
            u0, u1, v0, v1 = min(u0, u.min()), max(u1, u.max()), min(v0, v.min()), max(v1, v.max())
        Hs, Ws = m.shape
        u0, u1, v0, v1 = max(int(np.floor(u0)) - 2, 0), min(int(np.ceil(u1)) + 3, Ws), max(int(np.floor(v0)) - 2, 0), min(int(np.ceil(v1)) + 3, Hs)
        uu, vv = np.meshgrid(np.arange(u0, u1), np.arange(v0, v1))
        D = np.stack([(uu - K[0, 2]) / K[0, 0], (vv - K[1, 2]) / K[1, 1], np.ones(uu.shape)], -1).reshape(-1, 3)
        D = (D / np.linalg.norm(D, axis=1, keepdims=True)) @ T[:3, :3].T
        tc = D @ (t - T[:3, 3])
        S = _trace_hits(shape, Ai, t, smin, T[:3, 3], D, np.maximum(tc - 1.1 * Rw, 0.0), tc + 1.1 * Rw).reshape(uu.shape)
        M = m[v0:v1, u0:u1]
        union = (S | M).sum()
        out.append((S & M).sum() / union if union else float("nan"))
    return float(np.nanmean(out)) if out else float("nan")


# ----------------------------------------------------------------------------------------------------------------------------- results
@dataclass
class FitResult:
    placement: Placement
    objective: float = float("nan")
    j_seen: float = float("nan")
    j_free: float = float("nan")
    j_sil: float = 0.0
    j_prior: float = 0.0
    res_med_mm: float = float("nan")          # median |signed distance| of the observed points (all of the thinned set) to the placed shape, mm
    res_p90_mm: float = float("nan")
    frac_out: float = float("nan")            # fraction of the shape's volume inside the grid that lies in voxels seen empty
    s_sil: float = float("nan")               # silhouette agreement: mean IoU of the placed shape's outline and the item mask over the frames (nan without frames)
    start: str = ""                           # which start won: "s<scale factor>_t<turn deg>"
    n_starts: int = 1
    nfev: int = 0
    time_s: float = 0.0
    kappa: float = 1.0                        # extra vertical factor (R2), 1 for R1
    failed: bool = False
    alts: dict = field(default_factory=dict)  # R1 / R2: "single" (the given start only), "scales" (re-scaled starts only), "turns" (turned starts only): each a FitResult
    info: dict = field(default_factory=dict)  # E0: s_ext, hP, LP, hM, LM; ICP: resid_mm


# ----------------------------------------------------------------------------------------------------------------------------- E0 and E0i (the midterm's code)
def _e0_samples(shape: Shape) -> np.ndarray:
    import trimesh
    return trimesh.sample.sample_surface(shape.trimesh, 6000, seed=0)[0]       # exactly the samples of baseline_row (the mesh as given, 6000, seed 0)


def e0_extent(shape: Shape, start: Placement, scan: Scan) -> dict:
    """The extent matching of the midterm on the shape placed by `start`: eval.s3deasy_fit.extent_scale_rel(P, n, d, Qw) with Qw = the 6000 surface samples of baseline_row, placed."""
    Qw = start.apply(_e0_samples(shape))
    r = extent_scale_rel(scan.P, scan.n, scan.d, Qw)
    r["centre"] = Qw.mean(0)
    return r


def fit_e0(shape: Shape, start: Placement, scan: Scan, with_midterm_volume: bool = True) -> FitResult:
    """E0: the start placement (SAM 3D's own pose) with the midterm's extent scale s_ext, applied about the mean of the surface samples (as eval.splat_c_fit.align_one).  The midterm's number for the
    shape's volume is info['v_ext_ml'] = (s_ext x scale of the start)^3 x local volume (identical to S_ext of docs/S3D_EASY.md)."""
    t0 = time.time()
    r = e0_extent(shape, start, scan)
    s_ext, c = r["s_ext"], r["centre"]
    pl = Placement(s_ext * start.A, s_ext * (start.t - c) + c)
    info = {k: r[k] for k in ("s_ext", "hP", "LP", "hM", "LM")}
    if with_midterm_volume:
        info["v_ext_ml"] = float(s_ext ** 3 * abs(np.linalg.det(start.A)) * shape.midterm_volume() * 1e6)
    return FitResult(pl, start="e0", time_s=time.time() - t0, info=info, s_sil=silhouette_iou(shape, pl, scan.sil))


def fit_e0i(shape: Shape, start: Placement, scan: Scan) -> FitResult:
    """E0i: E0, then the rigid trimmed ICP of S_hid (eval.splat_s3d.s3d_icp.icp: 60 iterations, trim 0.85, scale fixed) of the 6000 surface samples onto P, exactly the call of eval.splat_c_fit.align_one."""
    t0 = time.time()
    e0 = fit_e0(shape, start, scan)
    s_ext = e0.info["s_ext"]
    Qw = start.apply(_e0_samples(shape))
    c = Qw.mean(0)
    Qx = (Qw - c) * s_ext + c
    try:
        _, Ri, ti, resid = icp(Qx, None, scan.P, scan.n, scan.d)
    except Exception as e:                                                                           # noqa: BLE001  (the legacy ICP raises when no sample is above the table)
        return FitResult(e0.placement, start="e0i", failed=True, time_s=time.time() - t0, info={**e0.info, "error": repr(e)[:120]}, s_sil=e0.s_sil)
    E0 = e0.placement
    pl = Placement(Ri @ E0.A, Ri @ E0.t + ti)
    return FitResult(pl, start="e0i", time_s=time.time() - t0, info={**e0.info, "resid_mm": float(resid * 1e3)}, s_sil=silhouette_iou(shape, pl, scan.sil))


# ----------------------------------------------------------------------------------------------------------------------------- R1 / R2 / R3
@dataclass
class _Ref:
    s: float                 # horizontal scale: world length of one canonical unit
    kappa: float             # vertical stretch s_z / s_xy (1 for R1)
    R: np.ndarray
    th: np.ndarray           # horizontal part of the centroid position (world)


def _decompose(A: np.ndarray, n: np.ndarray) -> tuple[float, float, np.ndarray]:
    """A = (I + (kappa - 1) n n^T) s R  ->  (s, kappa, R), exact for that family (a similarity gives kappa = 1)."""
    G = A @ A.T
    sn = float(n @ G @ n)                                      # s^2 kappa^2
    s = float(np.sqrt(max((np.trace(G) - sn) / 2.0, 1e-300)))     # the two horizontal eigenvalues are s^2
    kap = float(np.sqrt(max(sn, 1e-300)) / s)
    D = np.eye(3) + (kap - 1.0) * np.outer(n, n)
    U, _, Vt = np.linalg.svd(np.linalg.solve(s * D, A))
    return s, kap, U @ Vt


def _ref_of(A: np.ndarray, t: np.ndarray, n: np.ndarray, mode: str) -> _Ref:
    s, kap, R = _decompose(A, n)
    return _Ref(s, kap if mode != "r1" else 1.0, R, t - float(t @ n) * n)


class _Problem:
    def __init__(self, shape: Shape, scan: Scan, *, n_obs: int, n_surf: int, sigma: float | None, mode: str, huber_k: float, lam: float, trim: float, sil: Silhouette | None = None,
                 sil_sub: int = 1, guard=None, s0: float = 1.0, use_outline: bool = False, lam_sil: float = LAMBDA_SIL, prior: bool = False):
        self.shape, self.scan, self.mode = shape, scan, mode
        self.n, self.d = scan.n, scan.d
        self.u2, self.v2 = plane_basis(scan.n)
        P = scan.thin(n_obs)
        if use_outline and scan.outline_px is not None:
            keep = scan.thin_outline(n_obs) > OUTLINE_PX_MIN
            if keep.sum() >= 50:
                P = P[keep]
        self.Pobs = P
        self.surf = shape.surf[:n_surf]
        sg = max(sigma if sigma is not None else (scan.sigma or 0.0), SIGMA_FLOOR_M)
        self.delta, self.tau = huber_k * sg, sg
        self.delta_sil = max(huber_k * sg, SIL_DELTA_MIN_M)
        self.lam, self.trim, self.lam_sil = lam, trim, lam_sil
        self.sil = sil.sub(sil_sub) if (sil is not None and len(sil)) else None
        self.guard, self.s0, self.prior = guard, s0, bool(prior)
        self.kidx = {"r1": None, "r2": 6, "r3": 4}[mode]                    # index of the vertical stretch among the parameters
        self.tl = np.linspace(-SIL_SPAN, SIL_SPAN, SIL_K)
        self.npar = {"r1": 6, "r2": 7, "r3": 5}[mode]

    def placement(self, theta: np.ndarray, ref: _Ref) -> tuple[np.ndarray, np.ndarray]:
        n = self.n
        s = ref.s * np.exp(theta[0])
        if self.mode == "r3":
            R = Rot.from_rotvec(theta[1] * n).as_matrix() @ ref.R                  # yaw about the plane normal; the tilt of the start is kept
            tau, kap = theta[2:4], ref.kappa * np.exp(theta[4])
        else:
            R = Rot.from_rotvec(theta[1:4]).as_matrix() @ ref.R
            tau, kap = theta[4:6], ref.kappa * (np.exp(theta[6]) if self.mode == "r2" else 1.0)
        A = s * R
        if kap != 1.0:
            A = (np.eye(3) + (kap - 1.0) * np.outer(n, n)) @ A                      # stretch along the plane normal
        th = ref.th + ref.s * (tau[0] * self.u2 + tau[1] * self.v2)
        hmin = float(((self.shape.hull @ A.T) @ n).min())
        return A, th + (-self.d - hmin) * n                                        # support: the lowest vertex on the item plane

    def seen_r(self, A: np.ndarray, t: np.ndarray, X: np.ndarray) -> np.ndarray:
        Ai = np.linalg.inv(A)
        q = (X - t) @ Ai.T
        phi = self.shape.lookup(q)
        if self.mode == "r1":
            return phi * (abs(np.linalg.det(A)) ** (1.0 / 3.0))
        g = self.shape.lookup_grad(q)
        g = g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
        w = np.linalg.norm(g @ Ai, axis=1)                                          # |A^-T n|, n the unit normal: world distance = phi / that (first order; exactly s phi for a similarity)
        return phi / np.maximum(w, 1e-9)

    def free_e(self, A: np.ndarray, t: np.ndarray) -> np.ndarray:
        X = self.surf @ A.T + t
        return np.maximum(self.scan.dist_to_C(X) - 0.5 * self.scan.vox - self.tau, 0.0)

    def sil_r(self, A: np.ndarray, t: np.ndarray) -> np.ndarray:
        """Signed distance (m) between each outline ray and the placed shape: min over the samples of the ray of the world SDF (0 = tangent, > 0 = the ray misses, < 0 = the ray goes through)."""
        sil = self.sil
        Ai = np.linalg.inv(A)
        Rw = self.shape.rad * float(np.linalg.norm(A, 2))
        tc = ((t - sil.o) * sil.d).sum(1)
        ts = tc[:, None] + Rw * self.tl[None, :]
        X = sil.o[:, None, :] + ts[:, :, None] * sil.d[:, None, :]
        q = ((X.reshape(-1, 3) - t) @ Ai.T)
        phi = self.shape.lookup(q).reshape(len(sil), -1)
        ar = np.arange(len(sil))
        k = phi.argmin(1)
        kc = np.clip(k, 1, phi.shape[1] - 2)
        a, b, c = phi[ar, kc - 1], phi[ar, kc], phi[ar, kc + 1]
        curv = a - 2.0 * b + c
        ok = (k == kc) & (curv > 1e-12)
        pm = np.where(ok, b - (c - a) ** 2 / (8.0 * np.where(ok, curv, 1.0)), phi[ar, k])          # parabolic refinement of the minimum along the ray
        pm = np.minimum(pm, phi[ar, k])
        g = self.shape.lookup_grad(q.reshape(len(sil), -1, 3)[ar, k])
        g = g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
        w = np.linalg.norm(g @ Ai, axis=1)
        return pm / np.maximum(w, 1e-9)

    def objective(self, A: np.ndarray, t: np.ndarray) -> tuple[float, float, float, float, float]:
        ar = np.abs(self.seen_r(A, t, self.Pobs))
        k = max(int(round((1.0 - self.trim) * len(ar))), 1)
        best = np.partition(ar, k - 1)[:k]
        j_seen = float(np.where(best <= self.delta, best ** 2, self.delta * (2.0 * best - self.delta)).mean())
        j_free = float((self.free_e(A, t) ** 2).mean())
        j_sil = 0.0
        if self.sil is not None:
            r = np.abs(self.sil_r(A, t))
            j_sil = float(np.where(r <= self.delta_sil, r ** 2, self.delta_sil * (2.0 * r - self.delta_sil)).mean())
        j_prior = 0.0
        if self.prior:
            s, kap, _ = _decompose(A, self.n)
            j_prior = float(PRIOR_W * (np.log(s / self.s0) ** 2 + np.log(kap) ** 2))
        return j_seen + self.lam * j_free + self.lam_sil * j_sil + j_prior, j_seen, j_free, j_sil, j_prior

    def bounds(self, ref: _Ref):
        k0, k1 = np.log(KAPPA_BOUNDS[0] / ref.kappa), np.log(KAPPA_BOUNDS[1] / ref.kappa)
        if self.mode == "r3":
            lb, ub, xs = [-0.9, -np.pi, -3.0, -3.0, k0], [0.9, np.pi, 3.0, 3.0, k1], [0.1, 0.1, 0.05, 0.05, 0.1]
        elif self.mode == "r2":
            lb, ub, xs = [-0.9, -4, -4, -4, -3.0, -3.0, k0], [0.9, 4, 4, 4, 3.0, 3.0, k1], [0.1, 0.1, 0.1, 0.1, 0.05, 0.05, 0.1]
        else:
            lb, ub, xs = [-0.9, -4, -4, -4, -3.0, -3.0], [0.9, 4, 4, 4, 3.0, 3.0], [0.1, 0.1, 0.1, 0.1, 0.05, 0.05]
        if self.guard is not None:
            lb[0], ub[0] = float(np.log(self.guard[0] * self.s0 / ref.s)), float(np.log(self.guard[1] * self.s0 / ref.s))
        return np.array(lb, float), np.array(ub, float), np.array(xs, float)

    def solve(self, ref: _Ref, outer: int, nfev: int) -> tuple[np.ndarray, int]:
        lb, ub, xs = self.bounds(ref)
        theta = np.zeros(self.npar)
        total = 0
        sf = np.sqrt(self.lam / len(self.surf))
        for it in range(outer):
            A, t = self.placement(theta, ref)
            ar = np.abs(self.seen_r(A, t, self.Pobs))
            k = max(int(round((1.0 - self.trim) * len(ar))), 1)
            inl = np.argpartition(ar, k - 1)[:k]
            sw = np.sqrt(np.minimum(1.0, self.delta / np.maximum(ar[inl], 1e-12)) / k)
            Pin = self.Pobs[inl]
            sws = None
            if self.sil is not None:
                rs_ = np.abs(self.sil_r(A, t))
                sws = np.sqrt(self.lam_sil * np.minimum(1.0, self.delta_sil / np.maximum(rs_, 1e-12)) / len(rs_))
            s_off = float(np.log(ref.s / self.s0))

            def fun(th):
                A_, t_ = self.placement(th, ref)
                parts = [self.seen_r(A_, t_, Pin) * sw, self.free_e(A_, t_) * sf]
                if sws is not None:
                    parts.append(self.sil_r(A_, t_) * sws)
                if self.prior:
                    parts.append(np.sqrt(PRIOR_W) * np.array([th[0] + s_off] + ([th[self.kidx] + np.log(ref.kappa)] if self.kidx is not None else [])))
                return np.concatenate(parts)

            sol = least_squares(fun, np.clip(theta, lb, ub), method="trf", jac="2-point", diff_step=1e-6, x_scale=xs, bounds=(lb, ub), max_nfev=nfev, xtol=1e-9, ftol=1e-10, gtol=1e-12)
            total += sol.nfev
            step = float(np.abs(sol.x - theta).max())
            theta = sol.x
            if step < 1e-6:
                break
        return theta, total


def _finish(prob: _Problem, A: np.ndarray, t: np.ndarray, label: str, n_starts: int, nfev: int, t0: float) -> FitResult:
    J, js, jf, jsil, jp = prob.objective(A, t)
    r = np.abs(prob.seen_r(A, t, prob.Pobs))
    lat = prob.shape.lattice @ A.T + t
    _, kap, _ = _decompose(A, prob.n)
    return FitResult(prob.shape.from_canonical(A, t), objective=J, j_seen=js, j_free=jf, j_sil=jsil, j_prior=jp, res_med_mm=float(np.median(r) * 1e3), res_p90_mm=float(np.percentile(r, 90) * 1e3),
                     frac_out=float(prob.scan.seen_empty(lat).mean()), start=label, n_starts=n_starts, nfev=nfev, time_s=time.time() - t0, kappa=kap if prob.mode != "r1" else 1.0,
                     s_sil=silhouette_iou(prob.shape, prob.shape.from_canonical(A, t), prob.scan.sil))


def fit_r(shape: Shape, start: Placement, scan: Scan, *, mode: str = "r1", sil: bool | None = None, prior: bool | None = None, sigma: float | None = None, guard=None, extra_starts=(), use_outline: bool = False, scale_starts=SCALE_STARTS,
          turn_starts_deg=TURN_STARTS_DEG, n_obs=N_OBS, n_surf=N_SURF, outer=None, nfev=None, huber_k: float = HUBER_K, lam: float = LAMBDA_FREE, trim: float = TRIM, lam_sil: float = LAMBDA_SIL,
          vertical_scale: bool | None = None) -> FitResult:
    """R1 (mode 'r1': scale, rotation (3), horizontal shift (2); the vertical shift is fixed by plane contact), R2 ('r2': plus a stretch along the plane normal), R3 ('r3': the survey's reduced fit: yaw about the
    plane normal, horizontal shift, horizontal scale and vertical stretch, the tilt of the start kept, with the silhouette term when scan.sil is given, the scale guard `guard` x the start scale and the weak
    log-scale prior).  Multi-start: the given start x scale_starts x turns about the plane normal (+ `extra_starts`, placements, always refined: R2 is given R1's solution so that it nests R1); stage 1 runs
    every start briefly on a small set, stage 2 refines the given start, the best of the re-scaled-only starts, the best of the turned-only starts, the three best overall and the extra starts on the
    full set; the lowest objective wins.  `alts` holds the three restricted variants (single / scales / turns) for the ablation."""
    t0 = time.time()
    if vertical_scale:
        mode = "r2"
    if mode not in ("r1", "r2", "r3"):
        raise ValueError(mode)
    sil = (mode == "r3") if sil is None else bool(sil)
    prior = (mode == "r3") if prior is None else bool(prior)
    if mode == "r3" and guard is None:
        guard = GUARD
    A0c, t0c = shape.canonical(start)
    s0, k0, R0 = _decompose(A0c, scan.n)
    ref0 = _Ref(s0, 1.0 if mode == "r1" else float(np.clip(k0, *KAPPA_BOUNDS)), R0, t0c - float(t0c @ scan.n) * scan.n)
    sil_obj = scan.sil if sil else None
    outer = outer or (OUTER_SIL if sil_obj is not None else OUTER)
    nfev = nfev or (NFEV_SIL if sil_obj is not None else NFEV)
    common = dict(sigma=sigma, mode=mode, huber_k=huber_k, lam=lam, trim=trim, sil=sil_obj, guard=guard, s0=s0, use_outline=use_outline, lam_sil=lam_sil, prior=prior)
    p1 = _Problem(shape, scan, n_obs=n_obs[0], n_surf=n_surf[0], sil_sub=2, **{**common, "sil": None})          # stage 1 ranks the starts without the (costly) silhouette term
    p2 = _Problem(shape, scan, n_obs=n_obs[1], n_surf=n_surf[1], sil_sub=1, **common)
    starts = []
    for sf in scale_starts:
        sf_eff = float(np.clip(sf, guard[0] * 1.001, guard[1] * 0.999)) if guard is not None else sf
        for tu in turn_starts_deg:
            Rt = Rot.from_rotvec(np.radians(tu) * scan.n).as_matrix() @ ref0.R
            starts.append((f"s{sf:g}_t{tu:g}", sf, tu, _Ref(ref0.s * sf_eff, ref0.kappa, Rt, ref0.th)))
    for i, pl in enumerate(extra_starts):
        Ac, tc = shape.canonical(pl)
        r = _ref_of(Ac, tc, scan.n, mode)
        if mode != "r1":
            r.kappa = float(np.clip(r.kappa, *KAPPA_BOUNDS))
        if guard is not None:
            r.s = float(np.clip(r.s, guard[0] * s0 * 1.001, guard[1] * s0 * 0.999))
        starts.append((f"x{i}", None, None, r))
    nf = 0
    stage1 = []
    for lab, sf, tu, ref in starts:
        th, k = p1.solve(ref, outer[0], nfev[0])
        nf += k
        A, t = p1.placement(th, ref)
        stage1.append((p1.objective(A, t)[0], lab, sf, tu, A, t))
    grid = [x for x in stage1 if x[2] is not None]
    extras = [x for x in stage1 if x[2] is None]

    def pick(cond):
        c = [x for x in grid if cond(x)]
        return min(c, key=lambda x: x[0]) if c else None
    given = pick(lambda x: x[2] == 1.0 and x[3] == 0) or grid[0]
    sel = {"single": given, "scales": pick(lambda x: x[3] == 0) or given, "turns": pick(lambda x: x[2] == 1.0) or given}
    ranked = sorted(stage1, key=lambda x: x[0])
    todo = {x[1]: x for x in ([given, sel["scales"], sel["turns"], *ranked[:3], *extras] if sil_obj is None else [*ranked[:2], *extras])}      # fits with the silhouette term are costly: no ablation, two refinements (with the term)
    cache: dict[str, FitResult] = {}
    for lab, (_, _, _, _, A, t) in todo.items():
        ref = _ref_of(A, t, scan.n, mode)
        if mode != "r1":
            ref.kappa = float(np.clip(ref.kappa, *KAPPA_BOUNDS))
        th, k = p2.solve(ref, outer[1], nfev[1])
        nf += k
        A2, t2 = p2.placement(th, ref)
        cache[lab] = _finish(p2, A2, t2, lab, len(starts), k, time.time())
    for lab, (_, _, _, _, A, t) in [(x[1] + "_raw", x) for x in extras]:                  # an extra start (R1's solution for R2) also competes unrefined: the result is never worse than it
        cache[lab] = _finish(p2, A, t, lab, len(starts), 0, time.time())
    best = min(cache.values(), key=lambda r: r.objective)
    best.nfev, best.time_s, best.alts = nf, time.time() - t0, ({k: cache[v[1]] for k, v in sel.items()} if sil_obj is None else {})
    return best


# ----------------------------------------------------------------------------------------------------------------------------- the three volumes of a placed shape and the fallback
def volumes(shape: Shape, pl: Placement, scan: Scan, v_base_ml: float, *, reach: float = REACH_M, clip: float = X_CLIP, f_grid=None) -> dict:
    """V_close = v_base - X_M, X_M = volume of the survivors farther than `reach` from every point of P and outside the shape, clipped to [0, clip x survivors volume] (unclipped: v_close_unclipped_ml);
    V_tight = volume of C intersected with the shape; V_mesh = volume of the shape above the item plane; V_sil (when `f_grid` = (bool grid F, its 4 x 4 voxel-to-world affine, isotropic) is given: the hull x height-map
    occupancy of the caller) = volume of F intersected with the shape.  Volumes in mL on the grid of C (V_sil on the grid of F); v_base_ml is the caller's base (the pipeline's v_carve + hidden_ml)."""
    A_c, t_c = shape.canonical(pl)
    Ai = np.linalg.inv(A_c)
    Xs, far = scan.far_from_P(reach)
    vox3 = scan.vox ** 3 * 1e6
    inside = shape.lookup((Xs - t_c) @ Ai.T) < 0.0
    v_surv = len(Xs) * vox3
    x_unc = float((far & ~inside).sum() * vox3)
    x = min(max(x_unc, 0.0), clip * v_surv)
    lat = shape.lattice @ A_c.T + t_c
    h = lat @ scan.n + scan.d
    v_full = float(abs(np.linalg.det(A_c)) * shape.vol_c * 1e6)
    out = {"v_close_ml": float(v_base_ml - x), "v_close_unclipped_ml": float(v_base_ml - x_unc), "x_ml": x, "x_unclipped_ml": x_unc, "v_tight_ml": float(inside.sum() * vox3),
           "v_mesh_ml": v_full * float((h >= 0.0).mean()), "v_shape_ml": v_full, "v_surv_ml": float(v_surv), "frac_out": float(scan.seen_empty(lat).mean())}
    if f_grid is not None:
        Fb, Fa = np.asarray(f_grid[0], bool), np.asarray(f_grid[1], float)
        vf = float(abs(np.linalg.det(Fa[:3, :3])))
        Xf = np.argwhere(Fb) @ Fa[:3, :3].T + Fa[:3, 3]
        out["v_sil_ml"] = float((shape.lookup((Xf - t_c) @ Ai.T) < 0.0).sum() * vf * 1e6)
        out["v_f_ml"] = float(Fb.sum() * vf * 1e6)
    return out


def do_no_harm(res_med_mm: float, frac_out: float, max_res_mm: float = DNH_MAX_RES_MM, max_out: float = DNH_MAX_OUT, s_sil: float | None = None, min_s_sil: float = DNH_MIN_S_SIL) -> bool:
    """True = fall back (the caller decides to what): the fit's median seen-surface residual exceeds `max_res_mm`, or more than `max_out` of the shape's volume lies in voxels seen empty, or the fit failed (nan), or,
    when `s_sil` is given, S_sil is below `min_s_sil` (the frozen rule has all three conditions: pass `s_sil=result.s_sil`; `s_sil=None` is the two-condition rule `dnh_rule_best`).  A nan S_sil is no evidence and
    does not fire: the same as in the sweep's table, where `nan < T` is false."""
    if not np.isfinite(res_med_mm) or not np.isfinite(frac_out) or res_med_mm > max_res_mm or frac_out > max_out:
        return True
    return bool(s_sil is not None and np.isfinite(s_sil) and s_sil < min_s_sil)
