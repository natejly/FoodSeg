"""Signed distance of a filled mesh on a voxel lattice (metres, positive outside, trilinear), built with the leak-robust
eval.sam3d_real.improve.common.fill_voxels. Also a generic SDF-from-bool-grid helper for the carve grid."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

_IMP = Path(__file__).resolve().parents[1] / "eval" / "sam3d_real" / "improve"
for _p in (_IMP, _IMP.parents[1] / "sam3d_test"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
from common import fill_voxels, voxel_volume  # noqa: E402


def signed_edt(mat: np.ndarray) -> np.ndarray:
    """Signed distance in voxels to the surface between True / False voxels (positive outside, boundary at half a voxel)."""
    d_out = ndi.distance_transform_edt(~mat)
    d_in = ndi.distance_transform_edt(mat)
    return np.where(mat, -(d_in - 0.5), d_out - 0.5).astype(np.float32)


class GridSDF:
    """Trilinear SDF (metres) of an axis-aligned lattice: world = origin + pitch * index. Outside the array: nearest value + box distance."""

    def __init__(self, sdf_vox: np.ndarray, origin: np.ndarray, pitch: float):
        self.s, self.o, self.p = sdf_vox, np.asarray(origin, float), float(pitch)
        self.hi = np.array(sdf_vox.shape, float) - 1

    def __call__(self, x: np.ndarray) -> np.ndarray:
        f = (np.asarray(x, float) - self.o) / self.p
        fc = np.clip(f, 0, self.hi)
        v = ndi.map_coordinates(self.s, fc.T, order=1, mode="nearest")
        return (v + np.linalg.norm(f - fc, axis=1)) * self.p

    def inside(self, x: np.ndarray, tol: float = 0.0) -> np.ndarray:
        return self(x) <= tol


class MeshSDF(GridSDF):
    """Filled-mesh SDF. `mesh` is a trimesh (any frame); `vol_m3` is the unbiased filled volume (voxel_volume),
    `vol_above(n, d)` the volume above a plane."""

    def __init__(self, mesh, pad: int = 3, exact: bool = False, vol_ref: float | None = None):
        """`exact`: ground-truth meshes (closed, no leaks): plain surface voxelisation + fill with NO closing, refined (div 160, 256, 400) until the
        unbiased volume is within 1.5 % of `vol_ref` (m^3; the exact mesh volume) so thin / crinkled meshes (bacon, chips) are not fattened by the
        closing that the leak-robust fill_voxels needs for SAM 3D meshes."""
        if exact:
            vox, mat = self._exact(mesh, pad, vol_ref)
        else:
            vox, mat = fill_voxels(mesh)
        T = np.asarray(vox.transform)
        pitch = float(vox.pitch[0])
        assert np.allclose(T[:3, :3], np.eye(3) * pitch, atol=1e-9), "voxel grid is not axis aligned"
        super().__init__(signed_edt(mat), T[:3, 3] - pad * pitch, pitch)
        self.vox, self.mat, self.pad = vox, mat, pad
        self.vol_m3 = voxel_volume(vox, mat, pad=pad)

    @staticmethod
    def _exact(mesh, pad, vol_ref):
        best = None
        for div in (160, 256, 400):
            p = min(float(mesh.extents.max()) / div, float(mesh.extents.min()) / 10)
            vox = mesh.voxelized(p, max_iter=30)
            mat = np.pad(vox.fill().matrix, pad)
            v = voxel_volume(vox, mat, pad=pad)
            best = (vox, mat)
            if vol_ref is None or abs(v / vol_ref - 1) < 0.015:
                break
        return best

    def vol_above(self, n: np.ndarray, d: float) -> float:
        return voxel_volume(self.vox, self.mat, n, d, pad=self.pad)

    def vol_registered(self, reg, n: np.ndarray, d: float) -> float:
        """Volume (m^3) above the plane (x.n + d >= 0) of the mesh after the similarity `reg`: voxel centres of the fill (mean of the filled
        and the once-eroded count, as voxel_volume) are mapped through reg and counted."""
        tot = 0.0
        for mm in (self.mat, ndi.binary_erosion(self.mat, ndi.generate_binary_structure(3, 2))):
            p = reg.apply(self.vox.indices_to_points(np.argwhere(mm) - self.pad))
            tot += float(((p @ n + d) >= 0).sum())
        return tot / 2 * (self.p * reg.s) ** 3
