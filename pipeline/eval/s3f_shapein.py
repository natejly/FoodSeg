"""s3f_shapein: the single-wall shape input of the fits R7 and R8 for SAM 3D meshes (track MAIN/s3dfit, stage 2c).

SAM 3D's meshes are double walls (one closed surface with about twice the solid's skin area, the two walls about 1.4 mm apart): `eval.s3dfit_fit.Shape` is written for a watertight single-wall mesh and
reads such a mesh as a thin shell or as a solid with a thin positive layer at the inner wall (results/s3dfit/stage2/dw_meshes.csv).  The candidate input is the SINGLE-WALL surface of the mesh's fill-based
solid (the cached `s3dfit_data.MeshSolid` that every scored volume of SAM x FIT uses), built exactly as TRUE x FIT builds its shape (`eval.s3f_core.true_mesh`): marching cubes (level 0.5) of the
Gaussian-smoothed (sigma 0.7 voxel) occupancy, rescaled uniformly about its volume centroid so that its volume equals the solid's volume.  Everything is in the mesh's own local frame, the frame of the cached
solid, so a placement found for the raw mesh (E0's) applies to the candidate unchanged.

    solid_mesh(ms)                      -> (V, F, info): the candidate surface (info: mesh volume before the rescale, the rescale factor, watertight)
    candidate_shape(FIT, ms)            -> (FIT.Shape of the candidate, info)
"""
from __future__ import annotations

import numpy as np
from scipy import ndimage as ndi

SMOOTH = 0.7                 # Gaussian sigma in voxels: the value of eval.s3f_core.true_mesh
PAD = 3                      # voxels of zero padding around the solid before smoothing (as true_mesh)
LEVEL = 0.5


def solid_mesh(ms, smooth: float = SMOOTH, binary: bool = False) -> tuple[np.ndarray, np.ndarray, dict]:
    """The single-wall surface of a `MeshSolid` (local frame, the units of the mesh).  The occupancy is the solid's soft occupancy `ms.F` (1 in the eroded core, 0.5 on the boundary layer, 0 outside:
    the field whose sum times pitch^3 is the solid's volume `ms.vol_local_m3`); `binary=True` uses the filled mask `ms.F >= 0.5` instead (a read-out variant).  Returns (verts, faces, info)."""
    import trimesh
    from skimage import measure
    occ = np.asarray(ms.F, np.float64)
    if binary:
        occ = (occ >= 0.5).astype(np.float64)
    vol = ndi.gaussian_filter(np.pad(occ, PAD), smooth)
    v, f, _, _ = measure.marching_cubes(vol, LEVEL, spacing=(float(ms.pitch),) * 3)
    V = np.asarray(ms.c0, float) + (v - PAD * float(ms.pitch))
    m = trimesh.Trimesh(V, f, process=False)
    if m.volume < 0:
        m.invert()
    vm = float(m.volume)
    cen = np.asarray(m.center_mass)
    k = (float(ms.vol_local_m3) / vm) ** (1.0 / 3.0)
    Vs = cen + k * (np.asarray(m.vertices) - cen)
    return Vs, np.asarray(m.faces), {"mesh_volume": vm, "solid_volume": float(ms.vol_local_m3), "rescale": float(k), "watertight": bool(m.is_watertight), "n_faces": int(len(m.faces))}


def candidate_shape(FIT, ms, smooth: float = SMOOTH, binary: bool = False):
    """(the library's `Shape` of the candidate surface, info)."""
    V, F, info = solid_mesh(ms, smooth=smooth, binary=binary)
    return FIT.Shape(V, F), info
