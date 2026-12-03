"""Exact-truth side of the surface-level volume budget (docs/SURFACE_BIAS.md): a solid per GT item, true surface-patch classes, sub-voxel occupancy on the pipeline's carve grid.

numpy / scipy only (no open3d, no foodscan), so it runs and is unit-tested anywhere.

The synthetic scenes ship the true item geometry as dense surface samples (`gt/points.npz`, ARKit frame, label = item id; ~0.5 mm nearest-neighbour spacing, whole surface incl. the underside)
and the true volume of the mesh (`gt.json` items[].volume_ml).  The mesh itself is not stored with the scene, so the solid is rebuilt from the samples:

    voxelise at `pitch` (0.7 mm)  ->  dilate by r voxels, fill holes, erode by r voxels (a closing that seals the sampling gaps)  ->  signed distance  ->  threshold the signed
    distance so that the solid's volume equals the mesh volume exactly.

The last step moves the boundary by a constant 0.0-0.4 mm (the voxelisation's half-voxel touch bias) and removes the volume error of the truth by construction: the budget's
"truth residual" is then the voxel-grid discretisation only.  `ItemTruth.cal` keeps the pre-calibration volume ratio and the applied offset so the size of this step is visible.
"""
from __future__ import annotations

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

PITCH = 0.0007
CLOSE_R = 3
PROBE_MM = 1.5


def arkit_to_world(xyz: np.ndarray, A: np.ndarray) -> np.ndarray:
    """ARKit frame -> dish (z up) world frame of gt.json `world_to_arkit` A (itemstats convention: loc = (p - t) @ R)."""
    return (np.asarray(xyz, float) - A[:3, 3]) @ A[:3, :3]


def world_to_arkit(xyz: np.ndarray, A: np.ndarray) -> np.ndarray:
    return np.asarray(xyz, float) @ A[:3, :3].T + A[:3, 3]


def build_solid(pts: np.ndarray, volume_ml: float, pitch: float = PITCH, r: int = CLOSE_R):
    """-> (occ bool grid, lo (3,), cal dict, signed distance float32 grid).  Solid of the surface samples with volume == volume_ml (see module docstring)."""
    pts = np.asarray(pts, float)
    pad = r + 6
    lo = pts.min(0) - pad * pitch
    ij = np.floor((pts - lo) / pitch).astype(int)
    shp = ij.max(0) + pad + 2
    g = np.zeros(shp, bool)
    g[ij[:, 0], ij[:, 1], ij[:, 2]] = True
    st = ndimage.generate_binary_structure(3, 1)
    gd = ndimage.binary_dilation(g, st, iterations=r)
    gf = ndimage.binary_fill_holes(gd)
    ge = ndimage.binary_erosion(gf, st, iterations=r)
    ratio0 = float(ge.sum() * pitch ** 3 * 1e6 / volume_ml) if volume_ml > 0 else float("nan")
    inside = ndimage.distance_transform_edt(ge).astype(np.float32)
    outside = ndimage.distance_transform_edt(~ge).astype(np.float32)
    sd = np.where(ge, inside - 0.5, -(outside - 0.5)).astype(np.float32)        # voxels (positive inside)
    sd = ndimage.gaussian_filter(sd, 1.0).astype(np.float32)                    # continuous values: no ties at the calibration threshold
    n = int(round(volume_ml * 1e-6 / pitch ** 3))
    n = int(np.clip(n, 1, sd.size - 1))
    thr = float(np.partition(sd.ravel(), sd.size - n)[sd.size - n])
    occ = sd >= thr
    return occ, lo, {"ratio_before": ratio0, "offset_mm": float(thr * pitch * 1e3), "n_vox": int(occ.sum())}, sd


class ItemTruth:
    """True solid of one GT item in the GT (ARKit) frame, plus patch classes of its surface samples."""

    def __init__(self, pts_gt: np.ndarray, volume_ml: float, hidden_gt: np.ndarray | None = None, contact_gt: np.ndarray | None = None,
                 pitch: float = PITCH, r: int = CLOSE_R):
        self.pts = np.asarray(pts_gt, float)
        self.volume_ml = float(volume_ml)
        self.pitch = pitch
        self.occ, self.lo, self.cal, self.sd = build_solid(self.pts, volume_ml, pitch, r)
        self.hidden = _near_flag(self.pts, hidden_gt)
        self.contact = _near_flag(self.pts, contact_gt)
        self.normals = outward_normals(self.pts, self)
        self.area_cm2 = surface_area_cm2(self)
        self.area_per_pt_cm2 = self.area_cm2 / max(len(self.pts), 1)

    def inside(self, X: np.ndarray) -> np.ndarray:
        """bool (N,): GT-frame points inside the solid."""
        idx = np.floor((np.asarray(X, float) - self.lo) / self.pitch).astype(np.int64)
        ok = ((idx >= 0) & (idx < np.array(self.occ.shape))).all(1)
        out = np.zeros(len(idx), bool)
        out[ok] = self.occ[idx[ok, 0], idx[ok, 1], idx[ok, 2]]
        return out


def _near_flag(pts: np.ndarray, ref: np.ndarray | None, tol: float = 3e-4) -> np.ndarray:
    if ref is None or len(ref) == 0:
        return np.zeros(len(pts), bool)
    d, _ = cKDTree(np.asarray(ref, float)).query(pts)
    return d <= tol


def outward_normals(pts: np.ndarray, truth: "ItemTruth", k: int = 12) -> np.ndarray:
    """PCA normals of the samples, signed outward by probing the solid PROBE_MM along the normal."""
    tree = cKDTree(pts)
    _, nb = tree.query(pts, k=min(k, len(pts)))
    q = pts[nb] - pts[nb].mean(1, keepdims=True)
    cov = np.einsum("nki,nkj->nij", q, q)
    n = np.linalg.eigh(cov)[1][:, :, 0]
    probe = PROBE_MM * 1e-3
    flip = truth.inside(pts + probe * n) & ~truth.inside(pts - probe * n)
    n[flip] *= -1                      # thin sheets (inside on both sides or neither) are ambiguous: the PCA sign is kept
    return n


def surface_area_cm2(truth: "ItemTruth") -> float:
    """Surface area of the solid (cm^2): marching cubes when scikit-image is available, else the voxel-face count x 2/3 (Cauchy-Crofton for random orientation)."""
    try:
        from skimage import measure
        sd = np.pad(truth.sd, 1, constant_values=-5.0)
        thr = float(truth.sd[truth.occ].min()) - 0.5 if truth.occ.any() else 0.0
        v, f, _, _ = measure.marching_cubes(sd, level=thr, spacing=(truth.pitch,) * 3)
        t = v[f]
        a = 0.5 * np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1).sum()
        return float(a * 1e4)
    except Exception:
        o = truth.occ
        faces = sum(int((o != np.roll(o, s, ax)).sum()) for ax in range(3) for s in (1,))
        return float(faces * 2 * truth.pitch ** 2 * 1e4 * (2 / 3))


def fractions(truth: ItemTruth, centres: np.ndarray, offsets: np.ndarray, to_gt) -> np.ndarray:
    """Truth occupancy fraction of voxels.  centres (N,3) pipeline-frame voxel centres, offsets (S,3) sub-sample offsets in the pipeline frame,
    to_gt maps pipeline-frame points to the GT frame.  -> (N,) mean over the S sub-samples."""
    N, S = len(centres), len(offsets)
    acc = np.zeros(N)
    for s in range(S):
        acc += truth.inside(to_gt(centres + offsets[s]))
    return acc / S


def sub_offsets(vox: float, sub: int, u: np.ndarray, v: np.ndarray, n: np.ndarray) -> np.ndarray:
    """(sub^3, 3) world offsets of the sub-sample centres inside a voxel of the (u, v, n) grid."""
    c = (np.arange(sub) + 0.5) / sub - 0.5
    a, b, h = np.meshgrid(c, c, c, indexing="ij")
    return vox * (a.ravel()[:, None] * u + b.ravel()[:, None] * v + h.ravel()[:, None] * n)
