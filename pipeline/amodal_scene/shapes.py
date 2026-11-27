"""Item shapes as signed-distance claims: GT mesh (ceiling A) in the harness pipeline frame, or a SAM 3D mesh (rung B)."""
from __future__ import annotations

import numpy as np

from sam3d_fuse.sdf import MeshSDF

from .compose import Claim
from .register import perturb, register_scene


def gt_mesh(scene, iid: int, gt_ml=None):
    """(trimesh in the pipeline frame or None, info). Open (non-watertight) nv3d meshes are kept (filled later by the leak-robust fill) and flagged."""
    from sam3d_fuse.synth_gt import build_gt
    gt, info = build_gt(scene.P["raw"], scene.P["spec"], iid, scene.reg[0], scene.reg[1], gt_ml, allow_open=True)
    return (None if gt is None else gt["mesh"]), info


class Shifted:
    """MeshSDF with its zero level moved so that {sd <= 0} has the UNBIASED volume. The surface voxelisation + fill is dilated by about half a pitch (+4-5 % volume
    on these items: the first version of this package used sd <= 0 and every claim was 4.8 % too large); the shift is the quantile of the lattice sd that
    reproduces `vol_m3` (mesh volume for watertight GT, voxel_volume for filled meshes). Callable like MeshSDF."""

    def __init__(self, sdf, vol_ref=None):
        self.sdf = sdf
        vol = sdf.vol_m3 if vol_ref is None else vol_ref
        vals = (sdf.s.ravel() * sdf.p).astype(np.float64)
        n = int(min(max(vol / sdf.p ** 3, 1), len(vals) - 1))
        self.shift = float(np.partition(vals, n)[n])
        self.vol_m3 = sdf.vol_m3

    def __call__(self, x):
        return self.sdf(x) - self.shift


def make_sdf(mesh, watertight: bool, exact_ok=True):
    vol = abs(mesh.volume) if watertight else None
    return Shifted(MeshSDF(mesh, exact=bool(watertight and exact_ok), vol_ref=vol), vol)


def claim_from(sdf: MeshSDF, mesh) -> Claim:
    c = mesh.vertices.mean(0)
    return Claim(sdf, c, float(np.linalg.norm(mesh.vertices - c, axis=1).max()) + 0.005)


def register_item(scene, mesh_init, wt: bool, obs, oth, **kw):
    """-> (Reg, claim, MeshSDF of the init placement)"""
    import trimesh
    sdf = make_sdf(mesh_init, wt)
    Q = np.asarray(trimesh.sample.sample_surface(mesh_init, 2500, seed=0)[0])
    reg = register_scene(sdf, Q, obs, scene, oth, **kw)
    c = mesh_init.vertices.mean(0)
    rad = float(np.linalg.norm(mesh_init.vertices - c, axis=1).max()) * reg.s * 1.1 + 0.03

    def fn(X):
        return reg.sdf(sdf, X)
    return reg, Claim(fn, reg.apply(c[None])[0], rad + 0.04), sdf
