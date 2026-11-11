"""Carve where seen, shape prior where unseen.

Everything works on the dense plane-basis survivor grid of `foodscan.volume.carve_item_volume(..., interface=True)`:
voxel (i, j, k) has its centre at  (uv0[0] + (i + .5) vox) u + (uv0[1] + (j + .5) vox) v + ((k + .5) vox - plane.d) n.

  S      survivors of the carve (a visual hull that is at or outside the true surface where cameras see it)
  U      unobservable survivors: fewer than min_votes cameras have a survivor-free line of sight (foodscan.hull_excess.exposure,
         band BAND voxels from the hull boundary; deeper voxels are unobservable by definition). Carving cannot tell empty from solid there.
  fused  (S minus U) union (U intersect prior); the prior is a registered SAM 3D mesh, a GT mesh (oracle) or a geometric completion.
Volume = fused voxels x vox^3 - the derived shell offset x the area of the OBSERVED carve boundary of the fused set (no fitted hidden constant).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import ndimage as ndi

from foodscan import volume as V
from foodscan.hull_excess import BAND, exposure, hull_grid


@dataclass
class Ctx:
    S: np.ndarray            # (nu, nv, nh) survivors
    U: np.ndarray            # unobservable survivors
    dist: np.ndarray         # voxel distance to the nearest non-survivor (table = solid), 0 outside S
    cap: dict                # the captured carve call (see hook.py)
    plane: V.Plane
    vox: float
    uv0: np.ndarray
    sigma: float | None
    idxU: np.ndarray         # argwhere(U)
    posU: np.ndarray         # world centres of the U voxels

    def centres(self, idx: np.ndarray) -> np.ndarray:
        u, v = self.plane.basis()
        a = self.uv0[0] + (idx[:, 0] + .5) * self.vox
        b = self.uv0[1] + (idx[:, 1] + .5) * self.vox
        h = (idx[:, 2] + .5) * self.vox
        return a[:, None] * u + b[:, None] * v + (h - self.plane.d)[:, None] * self.plane.normal

    def to_index(self, x: np.ndarray) -> np.ndarray:
        u, v = self.plane.basis()
        return np.stack([(x @ u - self.uv0[0]) / self.vox - .5, (x @ v - self.uv0[1]) / self.vox - .5,
                         (x @ self.plane.normal + self.plane.d) / self.vox - .5], 1)

    @property
    def vox_ml(self) -> float:
        return self.vox ** 3 * 1e6


def make_ctx(cap: dict, sigma: float | None, band: int = BAND) -> Ctx:
    keep, cand, occ, ii, jj, nh, uv0, vox = cap["grid"]
    plane, views, mv = cap["plane"], cap["views"], cap["min_votes"]
    S = hull_grid(cap["grid"])
    pad = np.pad(S, 1, constant_values=False)
    pad[:, :, 0] = True                                      # the table is solid (the contact face is not a free surface)
    dist = ndi.distance_transform_edt(pad)[1:-1, 1:-1, 1:-1]
    dist[~S] = 0
    u, v = plane.basis()
    cams = np.array([T[:3, 3] for _, T, _ in views])
    cq = np.stack([cams @ u - uv0[0], cams @ v - uv0[1], plane.height(cams)], 1) / vox
    band_mask = S & (dist <= band)
    e = exposure(S, band_mask, cq)
    idx = np.argwhere(band_mask)
    U = S & (dist > band)
    U[tuple(idx[e < mv].T)] = True
    c = Ctx(S, U, dist, cap, plane, vox, np.asarray(uv0), sigma, np.argwhere(U), np.zeros((0, 3)))
    c.posU = c.centres(c.idxU)
    return c


class SurvivorDist:
    """Distance (m) from world points to the nearest carve survivor (0 inside), trilinear on the survivor grid, nearest + box distance outside."""

    def __init__(self, ctx: Ctx):
        self.ctx = ctx
        self.d = ndi.distance_transform_edt(~ctx.S).astype(np.float32)
        self.hi = np.array(self.d.shape, float) - 1

    def __call__(self, x: np.ndarray) -> np.ndarray:
        f = self.ctx.to_index(x)
        fc = np.clip(f, 0, self.hi)
        v = ndi.map_coordinates(self.d, fc.T, order=1, mode="nearest")
        return (v + np.linalg.norm(f - fc, axis=1)) * self.ctx.vox


def shell_volume_ml(ctx: Ctx, Sf: np.ndarray) -> float:
    """Volume (mL) of the fused survivor set with the derived shell correction on its observed carve boundary only."""
    cap = ctx.cap
    keep, cand, occ, ii, jj, nh, uv0, vox = cap["grid"]
    raw = float(Sf.sum()) * ctx.vox_ml
    if raw <= 0 or ctx.sigma is None:
        return raw
    flat = Sf[ii, jj][cand]
    ia = cap["iface_args"]
    iface = V.carve_interface(flat, ia["keep0"], cand, occ.shape, ii, jj, nh, uv0, ctx.plane, vox)
    return V.carve_shell_model_ml(raw, iface, cap["views"], ctx.sigma, cap["margin"], cap["min_votes"])


def fused_set(ctx: Ctx, prior_in: np.ndarray, deep_mm: float | None = None) -> np.ndarray:
    """Survivors with the unobservable ones replaced by `prior_in` (bool per U voxel, order of ctx.idxU). Voxels deeper than `deep_mm`
    below the hull boundary keep the carve verdict (None: the prior decides every unobservable voxel)."""
    Sf = ctx.S.copy()
    keepU = prior_in.copy()
    if deep_mm is not None:
        keepU |= ctx.dist[tuple(ctx.idxU.T)] * ctx.vox * 1e3 > deep_mm
    Sf[tuple(ctx.idxU.T)] = keepU
    return Sf


def harmonic_completion(ctx: Ctx) -> np.ndarray:
    """No-prior geometric completion of the unobservable zone: harmonic (Laplace) interpolation of occupancy from the certain voxels
    (survivors that are not unobservable: 1; everything else in the grid, i.e. carved-away or outside the footprint: 0), Neumann at the
    table and at the grid walls, thresholded at 0.5. A smooth minimal-surface-like closure; uses no object knowledge. Returns bool per U voxel."""
    from scipy import sparse
    from scipy.sparse.linalg import cg
    S, U = ctx.S, ctx.U
    shp = S.shape
    ids = -np.ones(shp, np.int64)
    ids[U] = np.arange(U.sum())
    n = int(U.sum())
    if n == 0:
        return np.zeros(0, bool)
    known = np.where(S & ~U, 1.0, 0.0)
    rows, cols, vals = [], [], np.zeros(n)
    deg = np.zeros(n)
    b = np.zeros(n)
    for ax in range(3):
        for sg in (1, -1):
            sl_a = [slice(None)] * 3
            sl_b = [slice(None)] * 3
            if sg == 1:
                sl_a[ax], sl_b[ax] = slice(0, -1), slice(1, None)
            else:
                sl_a[ax], sl_b[ax] = slice(1, None), slice(0, -1)
            ia, ib = ids[tuple(sl_a)], ids[tuple(sl_b)]
            m = ia >= 0
            deg_idx = ia[m]
            nb = ib[m]
            has = nb >= 0                                   # neighbour is unknown: off-diagonal
            np.add.at(deg, deg_idx, 1.0)
            rows += list(deg_idx[has])
            cols += list(nb[has])
            kv = known[tuple(sl_b)][m]
            np.add.at(b, deg_idx[~has], kv[~has])           # neighbour known: Dirichlet value
    A = sparse.coo_matrix((-np.ones(len(rows)), (rows, cols)), shape=(n, n)).tocsr() + sparse.diags(np.maximum(deg, 1.0))
    x, _ = cg(A, b, rtol=1e-5, maxiter=2000)
    return x > 0.5
