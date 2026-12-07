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


K_MAX = 1.05                 # the uniform rescale of `solid_mesh(match="auto")` is used while the factor stays below this; beyond it the iso-level is matched to the solid's volume instead
LEVEL_BRACKET = (0.2, 0.5)   # bracket of the volume-matching iso-level


def _mc(ms, occ_vol, level):
    import trimesh
    from skimage import measure
    level = float(min(max(level, float(occ_vol.min()) + 1e-6), float(occ_vol.max()) - 1e-6))        # marching cubes needs the level inside the data range (a hollow shell of two voxels never reaches 0.5 after the smoothing)
    v, f, _, _ = measure.marching_cubes(occ_vol, level, spacing=(float(ms.pitch),) * 3)
    m = trimesh.Trimesh(np.asarray(ms.c0, float) + (v - PAD * float(ms.pitch)), f, process=False)
    if m.volume < 0:
        m.invert()
    return m


def solid_mesh(ms, smooth: float = SMOOTH, binary: bool = False, rescale: bool = True, level: float = LEVEL, match: str = "rescale", iters: int = 16) -> tuple[np.ndarray, np.ndarray, dict]:
    """The single-wall surface of a `MeshSolid` (local frame, the units of the mesh).  The occupancy is the solid's soft occupancy `ms.F` (1 in the eroded core, 0.5 on the boundary layer, 0 outside:
    the field whose sum times pitch^3 is the solid's volume `ms.vol_local_m3`), smoothed with sigma `smooth` voxels; `binary=True` uses the filled mask `ms.F >= 0.5` instead (a read-out variant).
    match = "rescale" (the construction of TRUE x FIT, `eval.s3f_core.true_mesh`): marching cubes at `level`, then a uniform rescale about the volume centroid to the solid's volume (`rescale=False` skips it);
    "auto": the same while the rescale factor is at most K_MAX, otherwise (a thin or hollow solid, where the smoothing removes much of the volume and a uniform rescale would inflate the whole shape against the
    solid that the scored volumes use) the iso-level is searched in LEVEL_BRACKET so that the surface's volume equals the solid's, no rescale.  Returns (verts, faces, info)."""
    occ = np.asarray(ms.F, np.float64)
    if binary:
        occ = (occ >= 0.5).astype(np.float64)
    vol = ndi.gaussian_filter(np.pad(occ, PAD), smooth)
    vs = float(ms.vol_local_m3)
    m = _mc(ms, vol, level)
    vm = float(m.volume)
    k = (vs / vm) ** (1.0 / 3.0)
    used, lv = "rescale", level
    if match == "auto" and k > K_MAX:
        lo, hi = LEVEL_BRACKET                                                                     # the surface's volume falls as the level rises
        m2 = m
        for _ in range(iters):
            lv = 0.5 * (lo + hi)
            m2 = _mc(ms, vol, lv)
            if float(m2.volume) > vs:
                lo = lv
            else:
                hi = lv
        m, vm, used, rescale = m2, float(m2.volume), "level", False
        k = (vs / vm) ** (1.0 / 3.0)
    cen = np.asarray(m.center_mass)
    Vs = cen + k * (np.asarray(m.vertices) - cen) if (rescale and used == "rescale") else np.asarray(m.vertices)
    return Vs, np.asarray(m.faces), {"mesh_volume": vm, "solid_volume": vs, "rescale": float(k), "watertight": bool(m.is_watertight), "n_faces": int(len(m.faces)), "level": float(lv), "branch": used}


def candidate_shape(FIT, ms, smooth: float = SMOOTH, binary: bool = False, match: str = "rescale"):
    """(the library's `Shape` of the candidate surface, info)."""
    V, F, info = solid_mesh(ms, smooth=smooth, binary=binary, match=match)
    return FIT.Shape(V, F), info
