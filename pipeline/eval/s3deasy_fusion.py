"""s3deasy_fusion: the voxel geometry of the midterm's method d (SDF fusion of the extent-scaled SAM 3D meshes) and method f (silhouette hull x LiDAR height map), for docs/S3D_EASY.md 0.9.6 and 0.9.7.

PORTED from the git tag `archive/pre-cleanup-2026-12-01`, file `pipeline/eval/sam3d_real/improve/fusion.py` (`git show archive/pre-cleanup-2026-12-01:pipeline/eval/sam3d_real/improve/fusion.py`), with its
constants and its arithmetic; `Grid`, `project`, `largest_cc`, `heightmap`, `extrude_occ`, `voxelise_mesh` and `sdf` are copied unchanged.  What is not a copy, and why (all of it single-item scenes with no file access
here; the dated notes of docs/S3D_EASY.md 0.10 list every setting the standard capture forces):

  * `view_carve` / `carve_counts` / `hull_occ`: the midterm's other-item machinery (hard-coded ids 1 and 2, `OTHER_TOL`, `other_items_occ`) is dropped: a scene has ONE item, so `others` is empty, no voxel is
    ever "on another item" and the depth argument is not needed.  Only the dilation d = 2 px and the rule of method f (`hull_f10_x_heightmap`: carved in >= 2 views and in more than FRAC = 0.10 of the views that
    see the voxel) are computed; the sensitivity grid of the midterm (d in 0..5, k in 1..5) is not.  The silhouette of a view is a boolean (720, 960) item mask.
  * `place_mesh(f, row)` takes the per-view baseline row (`eval.splat_s3d.s3d_baseline.baseline_row`, computed once) instead of recomputing it; mode is always `pm` and the scale always `ext`.
  * `fuse_sdf` accumulates the signed distance fields (running sum) instead of stacking them: `mean(sdf) > 0` and `sum(sdf) > 0` are the same test (a unit test compares it with the stacked form).

Nothing here reads a file or a truth value; every function is a function of arrays.
"""
from __future__ import annotations

import numpy as np
from scipy import ndimage as ndi

PITCH = 0.0015            # fusion.py PITCH
MARGIN = 0.03             # Grid(margin=0.03)
TOP_PAD = 0.02            # grid height: highest item point + 2 cm
DEF_D = 2                 # px (960-px units), fusion.py DEF_D
FRAC = 0.10               # fusion.py FRAC
MIN_VIOL = 2              # hull_occ: carved in at least 2 views
HM_FILL = 0.01            # heightmap(r_fill=0.01)
W, H = 960, 720           # the views are 960 x 720 (build_views.py)
MIN_Z = 0.05              # view_carve: z > 0.05
OTHER_TOL = 0.01          # fusion.py OTHER_TOL (m): a voxel in front of another item's observed depth by more than this is free space (two-item scans only)


# ---------------------------------------------------------------- grid (verbatim)
class Grid:
    """Plane-frame voxel grid. Axes u2,v2 in plane, n = up; voxel centre (i,j,k) -> o + (idx+.5)*p in (u,v,h)."""
    def __init__(self, item, margin=MARGIN, p=PITCH):
        n = item.n
        u2 = np.cross(n, [1, 0, 0] if abs(n[0]) < .9 else [0, 1, 0]); u2 /= np.linalg.norm(u2)
        v2 = np.cross(n, u2)
        self.n, self.d, self.u2, self.v2, self.p = n, item.d, u2, v2, p
        uvh = self.to_uvh(item.P)
        lo, hi = uvh.min(0) - margin, uvh.max(0) + margin
        lo[2] = 0.0; hi[2] = uvh[:, 2].max() + TOP_PAD
        self.o = lo
        self.shape = tuple(np.ceil((hi - lo) / p).astype(int))
        ii = np.stack(np.meshgrid(*[np.arange(s) for s in self.shape], indexing="ij"), -1).reshape(-1, 3)
        self.uvh = lo + (ii + .5) * p
        self.world = self.from_uvh(self.uvh)
        self.item_xy = uvh[:, :2].mean(0)

    def to_uvh(self, X):
        return np.stack([X @ self.u2, X @ self.v2, X @ self.n + self.d], 1)

    def from_uvh(self, Y):
        return Y[:, :1] * self.u2 + Y[:, 1:2] * self.v2 + (Y[:, 2:] - self.d) * self.n

    def vol_ml(self, occ):
        return float(occ.sum()) * self.p ** 3 * 1e6


def project(Xw, T, K):
    Xc = (Xw - T[:3, 3]) @ T[:3, :3]
    z = Xc[:, 2]
    with np.errstate(divide="ignore", invalid="ignore"):
        u = K[0, 0] * Xc[:, 0] / z + K[0, 2] - .5
        v = K[1, 1] * Xc[:, 1] / z + K[1, 2] - .5
    return u, v, z


# ---------------------------------------------------------------- the hull (method f)
def view_carve(Xw, T, K, mask, edt=None, other=None, depth=None, other_tol=None):
    """One view of the hull rule: (ok, dist) with ok = the voxel projects into the image in front of the camera (it gives evidence) and dist = its pixel distance to the item's mask.  For a scene with ONE item
    (`other` None) that is all.  For the two-item real scans of the midterm (`other` = the bool map of the other item's pixels, `depth` = the frame's depth map, `other_tol` = OTHER_TOL): a voxel that projects onto the
    other item is no evidence (it may be hidden behind it) unless it lies in front of that pixel's observed depth by more than `other_tol` (then it is free space), exactly `view_carve` of fusion.py."""
    u, v, z = project(Xw, T, K)
    with np.errstate(invalid="ignore"):
        ok = (z > MIN_Z) & np.isfinite(u) & np.isfinite(v)
        u = np.where(ok, u, -1.0)
        v = np.where(ok, v, -1.0)
        ui, vi = np.round(u).astype(int), np.round(v).astype(int)
    ok &= (ui >= 0) & (ui < W) & (vi >= 0) & (vi < H)
    ui, vi = ui.clip(0, W - 1), vi.clip(0, H - 1)
    if other is not None:
        oth = ok & np.asarray(other, bool)[vi, ui]
        ok = ok & ~oth
        if other_tol is not None and depth is not None:
            dh, dw = depth.shape
            dobs = depth[(vi * dh // H).clip(0, dh - 1), (ui * dw // W).clip(0, dw - 1)]
            ok = ok | (oth & (dobs > 0) & (z < dobs - other_tol))
    if edt is None:
        edt = ndi.distance_transform_edt(~np.asarray(mask, bool))
    return ok, edt[vi, ui]


def carve_counts(grid, views, d=DEF_D, other_tol=None):
    """viol (uint16 per voxel) = number of views carving it at dilation d, seen = number of views that see it.  views = [(T_cw OpenCV 4x4, K for 960 x 720, item mask bool (720, 960)), ...]; a view of a two-item
    scan is (T_cw, K, item mask, other items' mask, depth) and `other_tol` is then OTHER_TOL (see `view_carve`)."""
    N = len(grid.world)
    viol, seen = np.zeros(N, np.uint16), np.zeros(N, np.uint16)
    for v in views:
        T, K, mask = v[:3]
        other, depth = (v[3], v[4]) if len(v) > 3 else (None, None)
        ok, dist = view_carve(grid.world, np.asarray(T, float), np.asarray(K, float), mask, other=other, depth=depth, other_tol=other_tol)
        seen += ok
        viol += ok & (dist > d)
    return viol, seen


def hull_occ(grid, viol, seen, frac=FRAC):
    """hull_occ(..., frac=FRAC) of fusion.py: a voxel is removed when carved in >= 2 views and in more than `frac` of the views that see it."""
    bad = (viol >= MIN_VIOL) & (viol > frac * np.maximum(seen, 1))
    return (~bad).reshape(grid.shape)


def largest_cc(occ):
    lab, n = ndi.label(occ)
    return occ if n <= 1 else lab == (np.argmax(np.bincount(lab.ravel())[1:]) + 1)


def heightmap(grid, item, r_fill=HM_FILL):
    """Top surface h(u,v) of the fused LiDAR pts on the grid (u,v) lattice: max height per cell, nearest-filled within
    r_fill of an occupied cell (else +inf). Returns (top, has_pts)."""
    uvh = grid.to_uvh(item.P); ij = np.floor((uvh[:, :2] - grid.o[:2]) / grid.p).astype(int)
    ok = (ij[:, 0] >= 0) & (ij[:, 0] < grid.shape[0]) & (ij[:, 1] >= 0) & (ij[:, 1] < grid.shape[1])
    top = np.full(grid.shape[:2], -np.inf)
    np.maximum.at(top, (ij[ok, 0], ij[ok, 1]), uvh[ok, 2])
    has = np.isfinite(top)
    dist, (ni, nj) = ndi.distance_transform_edt(~has, return_indices=True)
    return np.where(dist * grid.p <= r_fill, top[ni, nj], np.inf), has


def extrude_occ(grid, item):
    """voxels with h <= top(u,v) where a LiDAR top exists nearby (no constraint elsewhere)."""
    top, _ = heightmap(grid, item)
    Hh = (np.arange(grid.shape[2]) + .5) * grid.p + grid.o[2]
    return Hh[None, None, :] <= (top[:, :, None] + grid.p / 2)


def other_items_occ(grid, P_others, r_fill=0.004):
    """Voxels under the observed LiDAR top of the OTHER items (h <= their height-map top): occupied by them, so not this item.  Only cells with other-item points (+r_fill nearest fill), no footprint closing; stacked
    items are safe because the item underneath has no points where it is covered.  (Two-item real scans only; verbatim `other_items_occ` of fusion.py.)"""
    from types import SimpleNamespace
    if P_others is None or len(P_others) == 0:
        return np.zeros(grid.shape, bool)
    top, _ = heightmap(grid, SimpleNamespace(P=P_others), r_fill)
    Hh = (np.arange(grid.shape[2]) + .5) * grid.p + grid.o[2]
    return np.isfinite(top)[:, :, None] & (Hh[None, None, :] <= (top[:, :, None] + grid.p / 2))


def hull_x_heightmap(grid, item, views, excl=None, other_tol=None) -> tuple[float, dict]:
    """Method f (`hull_f10_x_heightmap`): the volume (mL) of the largest connected component of the f10 hull intersected with the extrusion of the LiDAR height map, and diagnostics.  `excl` (voxels under
    another item's top, `other_items_occ`) and `other_tol` are for the two-item real scans; a scene with one item passes neither."""
    viol, seen = carve_counts(grid, views, other_tol=other_tol)
    hull = hull_occ(grid, viol, seen)
    if excl is not None:
        hull = hull & ~excl
    hull = largest_cc(hull)
    ext = extrude_occ(grid, item)
    vol = grid.vol_ml(hull & ext)
    return vol, {"n_views": len(views), "hull_ml": grid.vol_ml(hull), "extrusion_ml": grid.vol_ml(ext), "grid_shape": [int(s) for s in grid.shape], "seen_max": int(seen.max()) if len(seen) else 0}


# ---------------------------------------------------------------- SAM 3D meshes in the world, voxelised on the grid (method d)
def place_mesh(f, row):
    """World vertices (cleaned mesh) of frame f at the extent-matched scale (`place_mesh(f, item, 'pm', 'ext')` of fusion.py): scale about the vertex mean by `ext_scale_rel`.  `row` = baseline_row(f, item, 'pm')."""
    s = f.sam("pm")
    if s is None:
        return None
    m = s.mesh
    V = f.sam_to_world(np.asarray(m.vertices, float), s, row["conv"])
    c = V.mean(0)
    V = c + row["ext_scale_rel"] * (V - c)
    return V, np.asarray(m.faces)


def voxelise_mesh(grid, V, F):
    """Filled occupancy on the shared grid; mesh re-seated: xy-centroid on LiDAR xy-centroid, bottom on the table (h=0)."""
    import trimesh
    Y = grid.to_uvh(V)
    Y[:, :2] += grid.item_xy - Y[:, :2].mean(0)
    Y[:, 2] -= Y[:, 2].min()
    # trimesh voxel lattice is anchored at the mesh bounds; shift the lattice to ours via a sub-voxel offset on the mesh
    vox = trimesh.Trimesh(Y - grid.o, F, process=False).voxelized(grid.p).fill()
    ij = np.floor(vox.points / grid.p + 1e-6).astype(int)
    ok = np.all((ij >= 0) & (ij < np.array(grid.shape)), 1)
    occ = np.zeros(grid.shape, bool); occ[tuple(ij[ok].T)] = True
    return occ


def sdf(occ):
    return ndi.distance_transform_edt(occ) - ndi.distance_transform_edt(~occ)


def fuse_sdf(occs):
    """fuse(occs, 'sdf'): the mean of the signed distance fields > 0 (a running sum: the same test)."""
    acc = None
    for o in occs:
        s = sdf(o)
        acc = s if acc is None else acc + s
    return acc / len(occs) > 0
