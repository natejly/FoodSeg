"""Robust similarity registration of a posed SAM 3D mesh to an item's observed surface (scale, rotation, translation).

Cost (all in metres):
  obs   signed distance of the observed surface points to the mesh surface (point-to-surface; the mesh may extend beyond the observed part)
  free  distance of mesh surface samples to the nearest carve survivor, beyond a tolerance (the mesh may not occupy space the carve proved empty)
  plane height of mesh samples below the support plane (the mesh may not go below the support)
Soft-L1 robust loss. Scale is a free parameter (`fit_scale=False` freezes it); `w_free = 0` gives the visible-only fit.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation


@dataclass
class Reg:
    s: float                 # similarity scale RELATIVE to the init placement
    s_abs: float             # s x the init scale s0 (vs the raw SAM 3D pose scale)
    rotvec: np.ndarray
    t: np.ndarray
    c: np.ndarray            # centre of the similarity (x' = c + s R (x - c) + t)
    cost: float
    resid_obs_med: float     # median |signed distance| of the observed points (m)
    free_viol: float         # fraction of mesh samples farther than tol from the survivors (nan: no free-space term)

    @property
    def R(self) -> np.ndarray:
        return Rotation.from_rotvec(self.rotvec).as_matrix()

    def apply(self, x: np.ndarray) -> np.ndarray:
        return self.c + self.s * (x - self.c) @ self.R.T + self.t

    def to_local(self, x: np.ndarray) -> np.ndarray:
        """Registered-world points -> the frame of the init-placed mesh (where `sdf_init` lives)."""
        return self.c + (x - self.c - self.t) @ self.R / self.s

    def sdf(self, sdf_init, x: np.ndarray) -> np.ndarray:
        """Signed distance (m) of world points to the registered mesh; `sdf_init` = SDF of the mesh at its init placement."""
        return self.s * sdf_init(self.to_local(x))


def register(sdf_init, Q: np.ndarray, obs: np.ndarray, n: np.ndarray, d: float, free=None, s0: float = 1.0, fit_scale: bool = True,
             w_free: float = 1.0, free_tol: float = 0.003, w_plane: float = 5.0, f_scale: float = 0.002, rot_bound: float = 0.8,
             t_bound: float = 0.04, s_bounds=(0.6, 1.7), max_nfev: int = 60, log_s_start: float = 0.0) -> Reg:
    """`sdf_init`: SDF of the init-placed mesh; `Q`: surface samples of it (world); `obs`: observed surface points (world);
    `free`: callable world points -> distance (m) to the nearest carve survivor (None: no free-space term);
    (n, d): support plane, height = x.n + d; `s0`: the init scale (bookkeeping only). Parameters are relative to the init
    (log s, rotvec, t) about the centroid of `Q`."""
    c = Q.mean(0)

    def res(p):
        s, rv, t = np.exp(p[0]), p[1:4], p[4:7]
        R = Rotation.from_rotvec(rv).as_matrix()
        r = [s * sdf_init(c + (obs - c - t) @ R / s)]
        Qw = c + s * (Q - c) @ R.T + t
        if free is not None and w_free > 0:
            r.append(w_free * np.maximum(free(Qw) - free_tol, 0.0))
        r.append(w_plane * np.maximum(-(Qw @ n + d), 0.0))
        return np.concatenate(r)

    lo = np.r_[np.log(s_bounds[0]), -rot_bound * np.ones(3), -t_bound * np.ones(3)]
    hi = np.r_[np.log(s_bounds[1]), rot_bound * np.ones(3), t_bound * np.ones(3)]
    if not fit_scale:
        lo[0], hi[0] = -1e-9, 1e-9
    x0 = np.zeros(7)
    x0[0] = np.clip(log_s_start, lo[0] + 1e-6, hi[0] - 1e-6) if fit_scale else 0.0
    out = least_squares(res, x0, bounds=(lo, hi), loss="soft_l1", f_scale=f_scale,
                        x_scale=np.r_[0.05, 0.1 * np.ones(3), 0.01 * np.ones(3)], max_nfev=max_nfev, diff_step=1e-3)
    s, rv, t = float(np.exp(out.x[0])), out.x[1:4], out.x[4:7]
    R = Rotation.from_rotvec(rv).as_matrix()
    Qw = c + s * (Q - c) @ R.T + t
    ro = np.abs(s * sdf_init(c + (obs - c - t) @ R / s))
    fv = float((free(Qw) > free_tol).mean()) if free is not None else float("nan")
    return Reg(s, s * s0, rv, t, c, float(out.cost), float(np.median(ro)), fv)
