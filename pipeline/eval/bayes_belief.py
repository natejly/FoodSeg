"""bayesfuse: probabilistic occupancy fusion of the views on the stock carve grid (docs/BAYES_FUSION.md).

numpy / scipy only (no foodscan, no open3d), so it runs and is unit-tested anywhere (pipeline/tests/test_bayes_belief.py).

Belief per candidate voxel i (the columns under the item's plan footprint up to the visible top: exactly the voxels `foodscan.volume.carve_item_volume` tests, rebuilt from the capture of
eval.surfbias_run) as log-odds

    L_i = L_prior(zone_i) + w x ( - lam_f x nF_i + lam_o x nB_i ),         p_i = expit(L_i)

nF_i = sum over views of c_v(i) = P(true surface is behind the voxel by more than half a voxel | measured depth d, per-pixel sigma)        (free-space evidence)
nB_i = sum over views of b_v(i) = P(true surface within half a voxel of the voxel centre) on pixels that are NOT the support surface    (occupied evidence at the surface)
no evidence from a view for a voxel outside its frustum, on a pixel without a return, or behind the measured surface (z > d + half voxel contributes only through the Gaussian tails).
w in (0, 1] is the correlated-error deflation (`temper_weight`); lam_f, lam_o and the prior table are fitted on the nightgen TRAIN scenes (eval.bayes_fit).
The prior depends on a zone: A = not below the visible rim (interior behind / above what a camera saw), B = below the lowest observed outline layer (the unseen underside), with
u = height below the rim (mm) and e = horizontal distance to the footprint outline (mm).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy import ndimage
from scipy.special import expit, ndtr, ndtri

U_EDGES = np.array([0.0, 2.0, 4.0, 8.0, 16.0, np.inf])      # mm below the rim
E_EDGES = np.array([0.0, 2.0, 4.0, 8.0, 16.0, np.inf])      # mm from the footprint outline (zone B bins)
A_E_EDGES = np.array([0.0, 3.0, 5.0, 8.0, 16.0, np.inf])    # mm from the footprint outline (zone A bins; boundary cells sit at 2 mm)
NU, NE, NA = len(U_EDGES) - 1, len(E_EDGES) - 1, len(A_E_EDGES) - 1
N_ZONES = NA + NU * NE                                         # codes 0..NA-1 = zone A by outline distance, NA + bu * NE + be = zone B bins
RIM_E_M = 0.006                                                # outline voxels (distance to footprint edge <= 6 mm) define the visible rim
RIM_PCT = 10.0
RIM_NB_REL = 0.25                                              # outline voxels with surface evidence nB >= RIM_NB_REL x (90th percentile of nB over the outline) count as observed surface (scale free: frame count, noise)
RIM_NB_REF_MIN = 0.2                                           # the 90th percentile of the outline's nB must reach this (views) for a rim to be found at all
OBS_MIN = 1.0                                                  # soft evidence count (views) for a voxel to count as directly observed
PHI_MM = 1.19                                                  # stock hidden model `frac` clearance (foodscan.hull_excess)


# ------------------------------------------------------------------------------------------------ noise model
@dataclass
class NoiseModel:
    """Per-pixel depth sigma = sigma0 x g_inc x g_edge x g_conf x g_range.  sigma0 None: the scan's own estimate (foodscan.volume.depth_noise_sigma, passed in)."""
    name: str = "scan"
    sigma0_m: float | None = None
    sigma_floor_m: float = 0.0005
    inc_knee_deg: float = 45.0            # iphone_v2 simulator: x sqrt(1 + ((inc - 45)+ / 15.7)^2)   (docs/LOW_RING.md section 0.3, read from synth/lidar.py)
    inc_scale_deg: float = 15.7
    edge_gain: float = 3.4                # edge band error / flat error: iphone_v2 error maps 6.70 / 1.98 (docs/LIDAR_SIM_V3.md 4b)
    edge_len_px: float = 1.5
    edge_jump_m: float = 0.01             # depth jump between 4-neighbours that marks a discontinuity (1 cm, as the generator)
    conf_gain: float = 3.1                # confidence < 2 pixels: 3.1 x (iphone_v2)
    range_exp: float = 0.5                # sigma ~ sqrt(z / z_median) (v3b dense_z_exp 0.5; real patch RMS nearly range-flat)
    kappa: float = 0.0                    # free-space margin in units of the per-pixel sigma: c = Phi((d - z - delta0 - kappa s) / s) (kappa = 0: the exact posterior of the surface behind the voxel; the stock carve uses a margin of one sigma_hat)


NOISE_PRESETS = {
    "scan": NoiseModel("scan", None, kappa=1.0),                                                         # primary: sigma0 from the scan itself, free-space margin one sigma (Amendment 2)
    "scan_k00": NoiseModel("scan_k00", None, kappa=0.0), "scan_k05": NoiseModel("scan_k05", None, kappa=0.5), "scan_k10": NoiseModel("scan_k10", None, kappa=1.0), "scan_k15": NoiseModel("scan_k15", None, kappa=1.5),
    "doc_v2": NoiseModel("doc_v2", 0.0018, kappa=1.0),                                                   # iphone_v2 documented axial amplitude 1.8 mm
    "doc_v3b": NoiseModel("doc_v3b", 0.00268, edge_gain=5.3, conf_gain=4.4, kappa=1.0),                  # lidar_v3b: P8 multi-view residual 2.68 mm; v3p edge band / flat 6.01 / 1.13; low-conf 4.4 x
    "doc_real": NoiseModel("doc_real", 0.00188, edge_gain=8.3, conf_gain=4.4, kappa=1.0),               # real ARKit plate scans: P8 target 1.88 mm; room-scale edge ratio 111 / 13.3
}


def rho_arkit(dt: np.ndarray) -> np.ndarray:
    """Documented real ARKit temporal error correlation (docs/LIDAR_SIM_V3.md sec. 1): 0.55 / 0.47 / 0.39 / 0.30 / 0.22 at 0.1 / 0.2 / 0.3 / 0.6 / 0.9 s; 1 at 0; beyond 0.9 s exponential decay
    to a declared floor 0.10 (tau 1.0 s: an assumption standing for the persistent low-frequency bias, the data stop at 0.9 s)."""
    t = np.abs(np.asarray(dt, float))
    xp = np.array([0.0, 0.1, 0.2, 0.3, 0.6, 0.9])
    fp = np.array([1.0, 0.55, 0.47, 0.39, 0.30, 0.22])
    r = np.interp(t, xp, fp)
    floor = 0.10
    return np.where(t > 0.9, floor + (0.22 - floor) * np.exp(-(t - 0.9) / 1.0), r)


def rho_const(rho: float):
    def f(dt):
        t = np.abs(np.asarray(dt, float))
        return np.where(t < 1e-9, 1.0, rho)
    return f


CORR = {"indep": None, "doc": rho_arkit, "sim": rho_const(0.45)}


def temper_weight(times: np.ndarray, corr: str) -> float:
    """Evidence deflation w = n_eff / N, n_eff = N^2 / sum_ij rho_ij (variance of the equally weighted mean of N unit-variance errors with correlation matrix rho).  corr: indep -> 1."""
    f = CORR[corr]
    t = np.asarray(times, float)
    if f is None or len(t) < 2:
        return 1.0
    R = f(t[:, None] - t[None, :])
    return float(len(t) / R.sum())


# ------------------------------------------------------------------------------------------------ grid from the capture
def voxels_from_cap(cap: dict):
    """Candidate voxel centres (N, 3) world, height above the support (N,), cell index (N,), layer index (N,) in the order of `foodscan.volume.carve_item_volume` (cap['cand'] row-major)."""
    ii, jj, nh, vox = cap["ii"], cap["jj"], int(cap["nh"]), float(cap["vox"])
    uv0, u, v, n, d = np.asarray(cap["uv0"], float), np.asarray(cap["u"]), np.asarray(cap["v"]), np.asarray(cap["n"]), float(cap["d"])
    a, b = uv0[0] + (ii + 0.5) * vox, uv0[1] + (jj + 0.5) * vox
    hs = (np.arange(nh) + 0.5) * vox
    fl = np.zeros(len(ii)) if cap.get("floor_big") is None else np.asarray(cap["floor_big"])[ii + int(cap["m"]), jj + int(cap["m"])]
    cell, lay = np.nonzero(cap["cand"])
    X = a[cell, None] * u + b[cell, None] * v + (hs[lay, None] - d + fl[cell, None]) * n
    return X, hs[lay], cell, lay


def footprint_edge_distance(cap: dict) -> np.ndarray:
    """Distance (m) from each footprint cell centre to the nearest cell outside the footprint, (n_cells,)."""
    occ = np.zeros(tuple(int(s) for s in cap["shape"]), bool)
    occ[cap["ii"], cap["jj"]] = True
    e = ndimage.distance_transform_edt(occ) * float(cap["vox"])
    return e[cap["ii"], cap["jj"]]


def to_dense(cap: dict, vals: np.ndarray, fill=0.0) -> np.ndarray:
    """Scatter per-candidate values (N,) to a dense (nu, nv, nh) array."""
    nu, nv = (int(s) for s in cap["shape"])
    out = np.full((nu, nv, int(cap["nh"])), fill, dtype=vals.dtype)
    sub = np.full((len(cap["ii"]), int(cap["nh"])), fill, dtype=vals.dtype)
    sub[cap["cand"]] = vals
    out[cap["ii"], cap["jj"]] = sub
    return out


# ------------------------------------------------------------------------------------------------ per-view maps
def pixel_rays(K: np.ndarray, shape) -> np.ndarray:
    """(H, W, 3) camera-frame ray (z = 1) of every pixel; K_depth has pixel centres on integer indices (foodscan.loader)."""
    h, w = shape
    v, u = np.mgrid[0:h, 0:w]
    return np.stack([(u - K[0, 2]) / K[0, 0], (v - K[1, 2]) / K[1, 1], np.ones((h, w))], -1)


def sigma_map(depth: np.ndarray, conf: np.ndarray | None, K: np.ndarray, nm: NoiseModel, sigma0: float, z_med: float) -> np.ndarray:
    """Per-pixel depth sigma (m) of one view (float32 (H, W), meaningful where depth > 0)."""
    valid = depth > 0
    den = ndimage.gaussian_filter(valid.astype(np.float32), 1.0)
    ds = ndimage.gaussian_filter(np.where(valid, depth, 0.0).astype(np.float32), 1.0) / np.maximum(den, 1e-3)
    ds = np.where(den > 0.2, ds, depth)
    ray = pixel_rays(K, depth.shape).astype(np.float32)
    P = ds[..., None] * ray
    dpu = np.gradient(P, axis=1)
    dpv = np.gradient(P, axis=0)
    nrm = np.cross(dpu, dpv)
    nl = np.linalg.norm(nrm, axis=-1)
    pl = np.linalg.norm(P, axis=-1)
    cos = np.abs((nrm * P).sum(-1)) / np.maximum(nl * pl, 1e-12)
    inc = np.degrees(np.arccos(np.clip(cos, 0.0, 1.0)))
    g_inc = np.sqrt(1.0 + (np.maximum(inc - nm.inc_knee_deg, 0.0) / nm.inc_scale_deg) ** 2)
    jump = np.zeros(depth.shape, bool)
    for ax in (0, 1):
        dd = np.abs(np.diff(depth, axis=ax))
        ok = (np.take(depth, range(depth.shape[ax] - 1), axis=ax) > 0) & (np.take(depth, range(1, depth.shape[ax]), axis=ax) > 0)
        j = (dd > nm.edge_jump_m) & ok
        if ax == 0:
            jump[:-1] |= j
            jump[1:] |= j
        else:
            jump[:, :-1] |= j
            jump[:, 1:] |= j
    e_px = ndimage.distance_transform_edt(~jump) if jump.any() else np.full(depth.shape, 50.0)
    g_edge = 1.0 + (nm.edge_gain - 1.0) * np.exp(-e_px / nm.edge_len_px)
    g_conf = np.ones(depth.shape) if conf is None else np.where(conf < 2, nm.conf_gain, 1.0)
    g_rng = (np.maximum(depth, 1e-3) / max(z_med, 1e-3)) ** nm.range_exp
    s = sigma0 * g_inc * g_edge * g_conf * g_rng
    return np.maximum(s, nm.sigma_floor_m).astype(np.float32)


def support_pixel_mask(Pw: np.ndarray, cap: dict, tol: float) -> np.ndarray:
    """(H, W) bool: pixels whose measured surface point lies within `tol` of the support surface the item rests on (plane + floor field): a hit on the dish / table, not on food."""
    n, d = np.asarray(cap["n"]), float(cap["d"])
    h = Pw @ n + d
    if cap.get("floor_big") is not None:
        fb, m = np.asarray(cap["floor_big"]), int(cap["m"])
        nu, nv = (int(s) for s in cap["shape"])
        uv0, vox = np.asarray(cap["uv0"], float), float(cap["vox"])
        a, b = Pw @ np.asarray(cap["u"]), Pw @ np.asarray(cap["v"])
        I = np.clip(np.floor((a - uv0[0]) / vox).astype(int), -m, nu + m - 1) + m
        J = np.clip(np.floor((b - uv0[1]) / vox).astype(int), -m, nv + m - 1) + m
        h = h - fb[I, J]
    return h < tol


@dataclass
class ViewSet:
    """The views of one scan / rung: K (V,3,3), T (V,4,4) camera-to-world OpenCV, depth (V,H,W) m (0 = none), conf (V,H,W) uint8 or None, times (V,) s, per-pixel sigma (V,H,W), world points (V,H,W,3)."""
    K: np.ndarray
    T: np.ndarray
    depth: np.ndarray
    conf: np.ndarray | None
    times: np.ndarray
    sigma: np.ndarray | None = None
    Pw: np.ndarray | None = None

    def __len__(self):
        return len(self.T)

    def subset(self, idx) -> "ViewSet":
        idx = np.asarray(idx)
        return ViewSet(self.K[idx], self.T[idx], self.depth[idx], None if self.conf is None else self.conf[idx], self.times[idx],
                       None if self.sigma is None else self.sigma[idx], None if self.Pw is None else self.Pw[idx])


def prepare_views(vs: ViewSet, nm: NoiseModel, sigma0: float) -> ViewSet:
    """Fill vs.sigma and vs.Pw."""
    z = vs.depth[vs.depth > 0]
    z_med = float(np.median(z)) if len(z) else 0.4
    sig = np.stack([sigma_map(vs.depth[i], None if vs.conf is None else vs.conf[i], vs.K[i], nm, sigma0, z_med) for i in range(len(vs))])
    Pw = np.empty(vs.depth.shape + (3,), np.float32)
    for i in range(len(vs)):
        ray = pixel_rays(vs.K[i], vs.depth.shape[1:])
        Pw[i] = ((vs.depth[i][..., None] * ray) @ vs.T[i][:3, :3].T + vs.T[i][:3, 3]).astype(np.float32)
    return ViewSet(vs.K, vs.T, vs.depth, vs.conf, vs.times, sig, Pw)


# ------------------------------------------------------------------------------------------------ evidence
def view_evidence(X: np.ndarray, K: np.ndarray, T: np.ndarray, depth: np.ndarray, sigma: np.ndarray, sup: np.ndarray | None, delta0: float, pix_off: float = 0.5, kappa: float = 0.0):
    """Free-space (c) and surface (b) evidence of ONE view for the voxel centres X (N, 3): float32 arrays (N,).

    c = P(true surface behind the voxel by more than delta0) = Phi((d - z - delta0) / s);  b = P(|true surface - z| <= delta0) on non-support pixels.  0 outside the frustum / without a return."""
    c = (X - T[:3, 3]) @ T[:3, :3]
    z = c[:, 2]
    zs = np.where(z > 1e-6, z, 1.0)
    u = np.floor(K[0, 0] * c[:, 0] / zs + K[0, 2] + pix_off).astype(int)
    v = np.floor(K[1, 1] * c[:, 1] / zs + K[1, 2] + pix_off).astype(int)
    h, w = depth.shape
    ins = (z > 1e-6) & (u >= 0) & (u < w) & (v >= 0) & (v < h)
    uc, vc = u.clip(0, w - 1), v.clip(0, h - 1)
    d = np.where(ins, depth[vc, uc], 0.0)
    ok = d > 0
    s = np.where(ok, sigma[vc, uc], 1.0)
    a = (d - z) / s
    dz = delta0 / s
    hi, lo = ndtr(a + dz), ndtr(a - dz)
    cf = np.where(ok, ndtr(a - dz - kappa), 0.0)
    bb = np.where(ok, hi - lo, 0.0)
    if sup is not None:
        bb = np.where(sup[vc, uc], 0.0, bb)
    return cf.astype(np.float32), bb.astype(np.float32)


def item_evidence(cap: dict, vs: ViewSet, tol_sup: float, kappa: float = 0.0) -> tuple[np.ndarray, np.ndarray, dict]:
    """Per-view evidence matrices Ec, Eb (V, N) float16 for the candidate voxels of `cap` (N = cap['cand'].sum())."""
    X, h, cell, lay = voxels_from_cap(cap)
    delta0 = 0.5 * float(cap["vox"])
    V = len(vs)
    Ec = np.zeros((V, len(X)), np.float16)
    Eb = np.zeros((V, len(X)), np.float16)
    for i in range(V):
        sup = support_pixel_mask(vs.Pw[i], cap, tol_sup)
        cf, bb = view_evidence(X, vs.K[i], vs.T[i], vs.depth[i], vs.sigma[i], sup, delta0, kappa=kappa)
        Ec[i], Eb[i] = cf, bb
    return Ec, Eb, {"X": X, "h": h, "cell": cell, "lay": lay}


# ------------------------------------------------------------------------------------------------ zones and prior
@dataclass
class ZoneInfo:
    code: np.ndarray        # (N,) int: 0..NA-1 = zone A (outline-distance bin), NA + bu * NE + be = zone B
    below: np.ndarray       # (N,) bool: zone B (below the visible rim)
    u_mm: np.ndarray        # (N,) mm below the rim (0 where not below)
    e_mm: np.ndarray        # (N,) mm from the footprint outline
    h_rim_mm: float
    rim_found: bool


def zone_features(cap: dict, geo: dict, nF: np.ndarray, nB: np.ndarray) -> ZoneInfo:
    """Zone of every candidate voxel from the (untempered) soft evidence counts: the rim height is the RIM_PCT-th percentile of the heights of observed surface voxels on the outline."""
    e_cell = footprint_edge_distance(cap)
    e = e_cell[geo["cell"]]
    h = geo["h"]
    on_edge = e <= RIM_E_M
    outline = np.zeros(len(h), bool)
    if on_edge.any():
        ref = float(np.percentile(nB[on_edge], 90))
        if ref >= RIM_NB_REF_MIN:
            outline = on_edge & (nB >= RIM_NB_REL * ref)
    if outline.any():
        h_rim, found = float(np.percentile(h[outline], RIM_PCT)), True
    else:
        h_rim, found = float(h.max()) if len(h) else 0.0, False
    u_mm = np.maximum(h_rim - h, 0.0) * 1e3
    e_mm = e * 1e3
    below = u_mm > 0
    bu = np.clip(np.searchsorted(U_EDGES, u_mm, side="left") - 1, 0, NU - 1)
    be = np.clip(np.searchsorted(E_EDGES, e_mm, side="right") - 1, 0, NE - 1)
    ba = np.clip(np.searchsorted(A_E_EDGES, e_mm, side="right") - 1, 0, NA - 1)
    code = np.where(below, NA + bu * NE + be, ba)
    return ZoneInfo(code.astype(np.int32), below, u_mm.astype(np.float32), e_mm.astype(np.float32), h_rim * 1e3, found)


@dataclass
class Params:
    """Fitted constants (eval.bayes_fit): evidence strengths per zone (lam_f_A, lam_f_B, lam_o_A, lam_o_B), the zone-A prior logits by outline distance (theta_A, NA values) and the zone-B table
    (theta_B, NU * NE logits; used when prior == 'fit'), and the prior option for zone B."""
    lam_f_A: float = 1.0
    lam_f_B: float = 1.0
    lam_o_A: float = 0.1
    lam_o_B: float = 0.1
    theta_A: np.ndarray = field(default_factory=lambda: np.full(NA, 3.0))
    theta_B: np.ndarray = field(default_factory=lambda: np.zeros(NU * NE))
    prior: str = "fit"                 # fit | half | frac

    @staticmethod
    def simple(lam_f: float, lam_o: float, theta_A: float, prior: str = "half") -> "Params":
        return Params(lam_f, lam_f, lam_o, lam_o, np.full(NA, theta_A), np.zeros(NU * NE), prior)

    def lams(self, below: np.ndarray):
        return np.where(below, self.lam_f_B, self.lam_f_A), np.where(below, self.lam_o_B, self.lam_o_A)

    def to_json(self) -> dict:
        return {"lam_f_A": self.lam_f_A, "lam_f_B": self.lam_f_B, "lam_o_A": self.lam_o_A, "lam_o_B": self.lam_o_B, "theta_A": np.asarray(self.theta_A).tolist(),
                "theta_B": np.asarray(self.theta_B).tolist(), "prior": self.prior}

    @staticmethod
    def from_json(d: dict) -> "Params":
        return Params(float(d["lam_f_A"]), float(d["lam_f_B"]), float(d["lam_o_A"]), float(d["lam_o_B"]), np.array(d["theta_A"], float), np.array(d["theta_B"], float), d.get("prior", "fit"))


def prior_logit(par: Params, zi: ZoneInfo, vox: float, footprint_m2: float) -> np.ndarray:
    """L_prior per voxel for the chosen prior option."""
    L = np.asarray(par.theta_A, float)[np.clip(zi.code, 0, NA - 1)].copy()
    below = zi.below
    if par.prior == "fit":
        L[below] = par.theta_B[zi.code[below] - NA]
    elif par.prior == "half":
        L[below] = 0.0
    elif par.prior == "frac":
        vb = below.sum() * vox ** 3
        pi = 1.0 - (PHI_MM * 1e-3 * footprint_m2) / vb if vb > 0 else 1.0
        pi = float(np.clip(pi, 0.02, 0.995))
        L[below] = np.log(pi / (1.0 - pi))
    else:
        raise ValueError(par.prior)
    return L


# ------------------------------------------------------------------------------------------------ belief
@dataclass
class Belief:
    cap: dict
    geo: dict
    zone: ZoneInfo
    L_prior: np.ndarray
    nF: np.ndarray            # untempered soft free-space view counts (N,)
    nB: np.ndarray
    w: float
    par: Params
    owner_ok: np.ndarray      # (N,) bool

    @property
    def vox(self):
        return float(self.cap["vox"])

    def logodds(self) -> np.ndarray:
        lf, lo = self.par.lams(self.zone.below)
        return self.L_prior + self.w * (-lf * self.nF + lo * self.nB)

    def p(self) -> np.ndarray:
        return np.where(self.owner_ok, expit(self.logodds()), 0.0)

    def observed(self) -> np.ndarray:
        return (self.nF + self.nB) >= OBS_MIN


def build_belief(cap: dict, Ec: np.ndarray, Eb: np.ndarray, geo: dict, w: float, par: Params, owner_ok: np.ndarray | None = None, view_idx=None) -> Belief:
    """Belief from per-view evidence matrices (optionally a subset of the views)."""
    if view_idx is not None:
        Ec, Eb = Ec[view_idx], Eb[view_idx]
    nF = Ec.astype(np.float32).sum(0)
    nB = Eb.astype(np.float32).sum(0)
    zi = zone_features(cap, geo, nF, nB)
    vox = float(cap["vox"])
    fp = float(len(cap["ii"]) * vox * vox)
    Lp = prior_logit(par, zi, vox, fp)
    ok = np.ones(len(nF), bool) if owner_ok is None else np.asarray(owner_ok, bool)
    return Belief(cap, geo, zi, Lp, nF, nB, w, par, ok)


def bernoulli_entropy(p: np.ndarray) -> np.ndarray:
    """Entropy (bits) of Bernoulli(p)."""
    q = np.clip(p, 1e-9, 1 - 1e-9)
    return -(q * np.log2(q) + (1 - q) * np.log2(1 - q))


def summarize(b: Belief) -> dict:
    """Per-item outputs: expected volume (mL) and its observed / unobserved split, expected unseen (empty) volume among the zone-B voxels, entropies."""
    p = b.p()
    vm = b.vox ** 3 * 1e6
    obs = b.observed()
    zb = b.zone.below
    ent = bernoulli_entropy(p)
    keep = b.owner_ok
    out = {
        "v_exp_ml": float(p.sum() * vm),
        "v_obs_ml": float(p[obs].sum() * vm), "v_unobs_ml": float(p[~obs].sum() * vm),
        "v_zoneB_ml": float(p[zb].sum() * vm), "v_zoneA_ml": float(p[~zb].sum() * vm),
        "hull_ml": float(keep.sum() * vm), "zoneB_hull_ml": float((zb & keep).sum() * vm),
        "unobs_hull_ml": float((~obs & keep).sum() * vm),
        "unseen_empty_ml": float(((1.0 - p)[zb & ~obs & keep]).sum() * vm),          # expected empty volume among unobserved zone-B hull voxels
        "unseen_empty_all_ml": float(((1.0 - p)[~obs & keep]).sum() * vm),
        "entropy_bits": float(ent[keep].sum()), "entropy_unobs_bits": float(ent[~obs & keep].sum()),
        "h_rim_mm": b.zone.h_rim_mm, "rim_found": bool(b.zone.rim_found), "w": float(b.w),
        "frac_observed": float(obs[keep].mean()) if keep.any() else float("nan"),
        "n_vox": int(keep.sum()),
    }
    out["unseen_share"] = out["v_zoneB_ml"] / max(out["v_exp_ml"], 1e-9)
    out["unobs_share"] = out["v_unobs_ml"] / max(out["v_exp_ml"], 1e-9)
    out["entropy_per_ml"] = out["entropy_bits"] / max(out["v_exp_ml"], 1e-9)
    return out


# ------------------------------------------------------------------------------------------------ predictive distribution
def _grf_kernel_sigma(ell_m: float, vox: float) -> float:
    return max(ell_m / vox, 1e-3)


def mc_volumes(b: Belief, ell_m: float, tau: float, n_draw: int = 300, seed: int = 0, shared_on: str = "unobs") -> np.ndarray:
    """Predictive volume draws (mL) with SPATIALLY CORRELATED occupancy: a Gaussian copula.  g = unit-variance Gaussian random field (white noise smoothed with a Gaussian of length ell),
    occupied_i = [g_i < Phi^-1(p_i(kappa))] with a per-draw item-level offset kappa ~ N(0, tau^2) added to the log-odds of the unobserved voxels (shared_on = 'unobs') or of all voxels ('all')."""
    cap = b.cap
    rng = np.random.default_rng(seed)
    L = b.logodds()
    shape = (int(cap["shape"][0]), int(cap["shape"][1]), int(cap["nh"]))
    keep = b.owner_ok
    unobs = ~b.observed()
    Ld = to_dense(cap, L, 0.0)
    Kd = to_dense(cap, keep, False)
    Ud = to_dense(cap, unobs if shared_on == "unobs" else np.ones_like(unobs), False)
    s = _grf_kernel_sigma(ell_m, b.vox)
    vm = b.vox ** 3 * 1e6
    # normalisation of the smoothed white noise: sum of squared kernel weights of a separable Gaussian filter
    probe = np.zeros(shape, np.float64)
    c0 = tuple(x // 2 for x in shape)
    probe[c0] = 1.0
    norm = float(np.sqrt((ndimage.gaussian_filter(probe, s, mode="wrap") ** 2).sum()))
    out = np.empty(n_draw)
    for k in range(n_draw):
        kappa = tau * rng.standard_normal()
        g = ndimage.gaussian_filter(rng.standard_normal(shape), s, mode="wrap") / norm
        pk = expit(Ld + kappa * Ud)
        occ = (g < ndtri(np.clip(pk, 1e-6, 1 - 1e-6))) & Kd
        out[k] = occ.sum() * vm
    return out


def interval_coverage(draws: np.ndarray, truth: float, levels=(0.5, 0.8, 0.95)) -> dict:
    out = {}
    for lv in levels:
        lo, hi = np.quantile(draws, [(1 - lv) / 2, 1 - (1 - lv) / 2])
        out[f"cover_{int(lv * 100)}"] = bool(lo <= truth <= hi)
        out[f"width_{int(lv * 100)}_ml"] = float(hi - lo)
        out[f"lo_{int(lv * 100)}_ml"], out[f"hi_{int(lv * 100)}_ml"] = float(lo), float(hi)
    return out
