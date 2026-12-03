"""bayesfuse: expected information gain of a candidate view from the current belief, greedy selection and next-best-view maps (docs/BAYES_FUSION.md section 4).

Information gain of a view v given the belief p (declared approximation, no measurement of v is used):

    IG(v) = sum_j  T_j(v) x g(p_j),        T_j = prod_{k before j on the same pixel ray} (1 - p_k)   (probability that voxel j is the first surface the ray meets),
    g(p)  = H_b(p) - [ (1 - p) H_b(expit(L - w lam_f)) + p H_b(expit(L + w lam_o)) ],    L = logit p (lam of the voxel's zone),

i.e. the entropy the voxel would lose if the view observed it once with the fitted evidence strength (free-space outcome with probability 1 - p, surface outcome with probability p).  The ray
travels through the belief voxels (p) and through the fused dish / clutter voxels (opaque, p = 0.98) of the scene; space outside the candidate hull is free.  Voxels outside the frustum or outside
[RMIN, RMAX] m get no gain.  View quality (incidence, range) is NOT modelled in the gain: every voxel that is visible is assumed to be observed with the typical evidence strength.
"""
from __future__ import annotations

import numpy as np
from scipy.special import expit

from eval import bayes_belief as BB

RMIN, RMAX = 0.15, 0.80
P_ENV = 0.98


def lookat(centre: np.ndarray, n: np.ndarray, u: np.ndarray, v: np.ndarray, az_deg: float, el_deg: float, dist: float) -> np.ndarray:
    """Camera-to-world (OpenCV: x right, y down, z forward) of a camera at azimuth / elevation (deg) about `centre`, aimed at it, up = n."""
    az, el = np.radians(az_deg), np.radians(el_deg)
    pos = centre + dist * (np.cos(el) * (np.cos(az) * u + np.sin(az) * v) + np.sin(el) * n)
    f = (centre - pos) / np.linalg.norm(centre - pos)
    r = np.cross(f, n)
    r /= np.linalg.norm(r)
    y = np.cross(f, r)
    T = np.eye(4)
    T[:3, 0], T[:3, 1], T[:3, 2], T[:3, 3] = r, y, f, pos
    return T


def gain_per_voxel(p: np.ndarray, w: float, par: BB.Params, below: np.ndarray) -> np.ndarray:
    q = np.clip(p, 1e-4, 1 - 1e-4)
    L = np.log(q / (1 - q))
    lf, lo = par.lams(below)
    h0 = BB.bernoulli_entropy(q)
    hp = (1 - q) * BB.bernoulli_entropy(expit(L - w * lf)) + q * BB.bernoulli_entropy(expit(L + w * lo))
    return np.maximum(h0 - hp, 0.0)


def visibility(X: np.ndarray, p: np.ndarray, K: np.ndarray, T: np.ndarray, shape: tuple, pix_group: int = 1, pix_off: float = 0.5):
    """Probability that each voxel is the first surface on its pixel ray: (N,) float, 0 outside the frustum / range."""
    c = (X - T[:3, 3]) @ T[:3, :3]
    z = c[:, 2]
    zs = np.where(z > 1e-6, z, 1.0)
    u = np.floor(K[0, 0] * c[:, 0] / zs + K[0, 2] + pix_off).astype(np.int64)
    v = np.floor(K[1, 1] * c[:, 1] / zs + K[1, 2] + pix_off).astype(np.int64)
    h, w = shape
    ins = (z > RMIN) & (z < RMAX) & (u >= 0) & (u < w) & (v >= 0) & (v < h)
    out = np.zeros(len(X))
    idx = np.nonzero(ins)[0]
    if len(idx) == 0:
        return out
    gid = (v[idx] // pix_group) * (w // pix_group + 2) + (u[idx] // pix_group)
    order = np.lexsort((z[idx], gid))
    gs = gid[order]
    l = np.log(1.0 - np.clip(p[idx][order], 0.0, 0.9999))
    cs = np.cumsum(l) - l
    first = np.r_[True, gs[1:] != gs[:-1]]
    base = cs[first][np.cumsum(first) - 1]
    out[idx[order]] = np.exp(cs - base)
    return out


class ItemPlan:
    """The belief of one item with its per-view evidence, for planning: add views, evaluate the gain of candidate cameras."""

    def __init__(self, cap, Ec, Eb, geo, par: BB.Params, times: np.ndarray, corr: str, env_xyz: np.ndarray | None, shape_px: tuple, K: np.ndarray, owner_ok=None, pix_group: int = 1):
        self.cap, self.Ec, self.Eb, self.geo, self.par, self.times, self.corr = cap, Ec, Eb, geo, par, times, corr
        self.env = np.zeros((0, 3)) if env_xyz is None else env_xyz
        self.shape_px, self.K, self.pix_group = shape_px, K, pix_group
        self.owner_ok = np.ones(Ec.shape[1], bool) if owner_ok is None else owner_ok
        self.sel: list[int] = []
        self.vm = float(cap["vox"]) ** 3 * 1e6
        self.n_hull = float(self.owner_ok.sum())

    def belief(self, sel=None) -> BB.Belief:
        s = self.sel if sel is None else list(sel)
        w = BB.temper_weight(self.times[s], self.corr) if len(s) else 1.0
        if not s:
            z = np.zeros(self.Ec.shape[1], np.float32)
            nF = nB = z
            zi = BB.zone_features(self.cap, self.geo, nF, nB)
            Lp = BB.prior_logit(self.par, zi, float(self.cap["vox"]), float(len(self.cap["ii"]) * float(self.cap["vox"]) ** 2))
            return BB.Belief(self.cap, self.geo, zi, Lp, nF, nB, w, self.par, self.owner_ok)
        return BB.build_belief(self.cap, self.Ec, self.Eb, self.geo, w, self.par, self.owner_ok, view_idx=s)

    def gain(self, T_cw: np.ndarray, K: np.ndarray | None = None, b: BB.Belief | None = None, w_eff: float | None = None, only_unobs: bool = False) -> float:
        """Information gain (bits per mL of the item's candidate hull) of one candidate camera pose.  w_eff: the evidence deflation applied to the candidate's own evidence (default: the belief's current w;
        the v2 selection passes the weight of the set including the candidate, so a frame correlated in time with the chosen ones counts for less)."""
        b = self.belief() if b is None else b
        p = b.p()
        w = b.w if w_eff is None else w_eff
        keep = self.owner_ok
        X = np.concatenate([self.geo["X"][keep], self.env]) if len(self.env) else self.geo["X"][keep]
        pp = np.concatenate([p[keep], np.full(len(self.env), P_ENV)])
        Tv = visibility(X, pp, self.K if K is None else K, T_cw, self.shape_px, self.pix_group)
        g = gain_per_voxel(p[keep], w, self.par, b.zone.below[keep])
        if only_unobs:                    # post hoc variant (Amendment 3): count only voxels no view has constrained yet (nF + nB < 1); the ray still passes through every belief voxel
            g = g * (~b.observed()[keep])
        n = int(keep.sum())
        return float((Tv[:n] * g).sum() / max(self.n_hull * self.vm, 1e-9))

    def add(self, i: int) -> None:
        self.sel.append(int(i))


def greedy_select(plans: list[ItemPlan], cams: np.ndarray, k: int, first: list[int] | None = None, K: np.ndarray | None = None, mode: str = "v1") -> tuple[list[int], list[float]]:
    # mode: v1 (current w), v2 (deflation of the set including the candidate), v3 (= v2 and only voxels not yet observed count)
    """Greedy information gain over the pool of recorded cameras `cams` (V, 4, 4): at every step the camera with the largest summed (per-item normalised) gain given the belief built from the frames chosen so
    far (with their recorded evidence) is added; every plan's belief is updated with that frame's recorded evidence.  Returns (chosen indices in selection order, gain at each step)."""
    chosen: list[int] = list(first or [])
    for p in plans:
        p.sel = list(chosen)
    gains: list[float] = []
    V = len(cams)
    while len(chosen) < k:
        bs = [p.belief() for p in plans]
        best, bg = None, -1.0
        for c in range(V):
            if c in chosen:
                continue
            w_c = BB.temper_weight(plans[0].times[chosen + [c]], plans[0].corr) if mode in ("v2", "v3") else None
            g = float(np.mean([p.gain(cams[c], None if K is None else K, b, w_c, only_unobs=(mode == "v3")) for p, b in zip(plans, bs)]))
            if g > bg:
                best, bg = c, g
        chosen.append(best)
        gains.append(bg)
        for p in plans:
            p.add(best)
    return chosen, gains


def hemisphere_map(plan: ItemPlan, centre: np.ndarray, n: np.ndarray, u: np.ndarray, v: np.ndarray, dist: float, az_deg: np.ndarray, el_deg: np.ndarray, K: np.ndarray | None = None, only_unobs: bool = False) -> np.ndarray:
    """Gain map (len(el), len(az)) of cameras on a hemisphere grid about `centre` at distance `dist` (all views already added to the plan)."""
    b = plan.belief()
    out = np.zeros((len(el_deg), len(az_deg)))
    for i, el in enumerate(el_deg):
        for j, az in enumerate(az_deg):
            out[i, j] = plan.gain(lookat(centre, n, u, v, float(az), float(el), dist), K, b, only_unobs=only_unobs)
    return out
