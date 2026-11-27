"""Visible-only similarity registration of a shape to ONE item's observed surface, with scene-level constraints.

Copied from sam3d_fuse.register.register (not edited there) and changed: the per-item carve free-space term is replaced by the SCENE observed-free-space
penetration (a fact about the scene, not about the item's own hull), the flat support plane by the dish support height field, and a term keeps the mesh
from swallowing the observed surface of OTHER items. Costs (m): obs (point to surface), free (mesh samples inside space some views saw through,
beyond tol), sup (mesh samples below the dish support), oth (other items' observed points inside the mesh, beyond tol). Soft-L1.
"""
from __future__ import annotations

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

from sam3d_fuse.register import Reg


def register_scene(sdf_init, Q, obs, scene, oth=None, s0=1.0, w_free=1.0, free_tol=0.002, w_sup=5.0, w_oth=1.0, oth_tol=0.002, f_scale=0.002,
                   rot_bound=0.8, t_bound=0.04, s_bounds=(0.6, 1.7), max_nfev=60, fit_scale=True, seed=0) -> Reg:
    rng = np.random.default_rng(seed)
    if len(obs) > 1200:
        obs = obs[rng.choice(len(obs), 1200, replace=False)]
    if oth is not None and len(oth) > 600:
        oth = oth[rng.choice(len(oth), 600, replace=False)]
    if len(Q) > 2500:
        Q = Q[rng.choice(len(Q), 2500, replace=False)]
    c = Q.mean(0)
    n, d = scene.plane.normal, scene.plane.d

    def res(p):
        s, rv, t = np.exp(p[0]), p[1:4], p[4:7]
        R = Rotation.from_rotvec(rv).as_matrix()
        r = [s * sdf_init(c + (obs - c - t) @ R / s)]
        Qw = c + s * (Q - c) @ R.T + t
        if w_free > 0:
            r.append(w_free * np.maximum(scene.free_pen(Qw) - free_tol, 0.0))
        r.append(w_sup * np.maximum(scene.support_at(Qw) - (Qw @ n + d), 0.0))
        if oth is not None and w_oth > 0 and len(oth):
            r.append(w_oth * np.maximum(-s * sdf_init(c + (oth - c - t) @ R / s) - oth_tol, 0.0))
        return np.concatenate(r)

    lo = np.r_[np.log(s_bounds[0]), -rot_bound * np.ones(3), -t_bound * np.ones(3)]
    hi = np.r_[np.log(s_bounds[1]), rot_bound * np.ones(3), t_bound * np.ones(3)]
    if not fit_scale:
        lo[0], hi[0] = -1e-9, 1e-9
    out = least_squares(res, np.zeros(7), bounds=(lo, hi), loss="soft_l1", f_scale=f_scale,
                        x_scale=np.r_[0.05, 0.1 * np.ones(3), 0.01 * np.ones(3)], max_nfev=max_nfev, diff_step=1e-3)
    s, rv, t = float(np.exp(out.x[0])), out.x[1:4], out.x[4:7]
    R = Rotation.from_rotvec(rv).as_matrix()
    Qw = c + s * (Q - c) @ R.T + t
    ro = np.abs(s * sdf_init(c + (obs - c - t) @ R / s))
    fv = float((scene.free_pen(Qw) > free_tol).mean())
    return Reg(s, s * s0, rv, t, c, float(out.cost), float(np.median(ro)), fv)


def perturb(mesh, level: int, rng, up):
    """Starting placement for a GT-shape registration: the GT pose displaced like a coarse single-image pose estimate would be.
    level 0: none; 1: rotation 15 deg about a random axis, 10 mm, scale x U(0.85, 1.15); 2: 30 deg, 20 mm, x U(0.7, 1.3)."""
    import trimesh
    if level == 0:
        return mesh.copy()
    ang, tr, sr = {1: (15, 0.010, 0.15), 2: (30, 0.020, 0.30)}[level]
    ax = rng.normal(size=3)
    ax /= np.linalg.norm(ax)
    R = Rotation.from_rotvec(np.radians(ang) * ax).as_matrix()
    dt = rng.normal(size=3)
    dt = dt / np.linalg.norm(dt) * tr
    s = float(rng.uniform(1 - sr, 1 + sr))
    c = mesh.vertices.mean(0)
    return trimesh.Trimesh(c + s * (mesh.vertices - c) @ R.T + dt, mesh.faces, process=False)
