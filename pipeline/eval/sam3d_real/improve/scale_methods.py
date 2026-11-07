"""Experiment A: robust per-frame metric scale of a SAM 3D mesh from masked LiDAR depth.

    python scale_methods.py [base|more]            # writes results/sam3d_real_improve/scale_methods_<ds>/{results.*,frames.json}
    from scale_methods import scaled_volume
    r = scaled_volume(frame, item, "pm", "render")  # -> {"vol_ml", "k", "cost", ...}; weight frames by exp(-cost/tau)

Methods (all start from the SAM 3D pose; mono is centred on the item points and starts at the extent scale):
  icp / icp_fused   similarity (scale-free) ICP, trimmed 80%, one-sided observed->mesh; observed = this frame's masked depth / fused item.P
  ransac            same but each step is a RANSAC-Umeyama on the correspondences (adaptive inlier tau)
  render / render_depth   mesh z-buffer vs observed depth on the mask (trimmed mean |dz|), + lam*(1-IoU) in 'render'; search over
                    log-scale grid x (tx,ty) Nelder-Mead; mesh bottom clamped to the table plane. cost = confidence.
  ext2 / ext3 / hull   item.P extents (2 horizontal OBB axes / +height / convex-hull volume ratio) vs mesh. ext2 ~ current extent_matched.
Volume = local_vol * (s0*k)^3, s0 = pose scale (pm) or extent scale (mono).
"""
import json, sys
import numpy as np
from scipy.spatial import cKDTree, ConvexHull
from scipy.optimize import minimize
from scipy import ndimage as ndi
from common import evaluate, load_items, MODES, root
from baseline import baseline_row

NS, HALF, Q_TRIM = 30000, 2, 0.8


def _basis(n):
    u = np.cross(n, [1, 0, 0] if abs(n[0]) < .9 else [0, 1, 0]); u /= np.linalg.norm(u)
    return u, np.cross(n, u)


_SUP = {}


def support_height(item):
    """Height (above item.n,d table plane) of the surface the food rests on (plate): median height of non-food scan points in a
    1-3 cm horizontal ring around ALL food points of the scan (pooled so single-item rings with few points still work)."""
    if item.scan not in _SUP:
        from common import scans_dir
        z = np.load(scans_dir() / item.scan / "lift.npz"); X, L = z["xyz"].astype(float), z["lift_label"]
        n, d = item.n, item.d; h = X @ n + d
        F = X[(L == 1) | (L == 2)]; F = F[(F @ n + d) > 0.002]
        Xf = X - np.outer(h, n); dist = cKDTree(F - np.outer(F @ n + d, n)).query(Xf)[0]
        m = ((L == 0) | (L == 254)) & (dist > 0.01) & (dist < 0.03) & (h < np.percentile(F @ n + d, 99))
        _SUP[item.scan] = float(np.median(h[m])) if m.sum() >= 30 else 0.0
    return _SUP[item.scan]


def mesh_init(f, item, mode):
    """Surface samples of the posed mesh in world at the init scale s0, plus s0 and the local volume (mL, scale 1)."""
    import trimesh
    s = f.sam(mode); P = item.P
    Q = trimesh.sample.sample_surface(s.mesh, NS, seed=0)[0]
    conv = f.best_conv(s, Q[:4000], P)
    Qw = f.sam_to_world(Q, s, conv)
    b = baseline_row(f, item, mode)
    if mode == "mono":
        Qw = Qw - np.median(Qw, 0) + np.median(P, 0)
    s_rel = 1.0 if mode == "pm" else b["ext_scale_rel"]          # mono: arbitrary pose scale -> start at the extent scale
    if mode == "mono":
        c = Qw.mean(0); Qw = c + s_rel * (Qw - c)
    return Qw, s.scale * s_rel, s.local_vol * 1e6


def umeyama(src, dst):
    ms, md = src.mean(0), dst.mean(0); A, B = src - ms, dst - md
    U, S, Vt = np.linalg.svd(B.T @ A / len(src))
    D = np.eye(3); D[2, 2] = np.sign(np.linalg.det(U @ Vt))
    R = U @ D @ Vt; s = np.trace(np.diag(S) @ D) / (A ** 2).sum(1).mean()
    return s, R, md - s * R @ ms


def sim_icp(Qw, obs, ransac=False, iters=40, seed=0):
    """Trimmed one-sided similarity ICP. Returns (cumulative scale, trimmed rms residual)."""
    rng = np.random.default_rng(seed); X = Qw.copy(); k = 1.0
    for _ in range(iters):
        dist, idx = cKDTree(X).query(obs)
        keep = dist <= np.quantile(dist, Q_TRIM)
        src, dst = X[idx[keep]], obs[keep]
        if ransac:
            tau = np.median(dist[keep]); best, bn = None, -1
            for _ in range(40):
                j = rng.choice(len(src), 10, replace=False)
                s_, R_, t_ = umeyama(src[j], dst[j])
                inl = np.linalg.norm(dst - (s_ * src @ R_.T + t_), axis=1) < tau
                if inl.sum() > bn:
                    bn, best = inl.sum(), inl
            src, dst = src[best], dst[best]
        s_, R_, t_ = umeyama(src, dst)
        if not 0.5 < k * s_ < 2.5:
            break
        X = s_ * X @ R_.T + t_; k *= s_
        if abs(s_ - 1) < 1e-4 and np.linalg.norm(t_) < 1e-5:
            break
    dist = cKDTree(X).query(obs)[0]
    return k, float(np.sqrt(np.mean(np.sort(dist)[: int(Q_TRIM * len(dist))] ** 2)))


class Renderer:
    """Half-res z-buffer of mesh surface samples against the frame's depth. Pixels the mesh misses see the support plane (so
    shrinking the mesh to dodge bad pixels is penalised); region = dilated mask U mesh hits; |dz| clipped at CLIP."""
    CLIP = 0.03

    def __init__(self, f, item, hs):
        K = f.K.astype(float).copy(); K[:2] /= HALF
        self.K, self.R, self.t = K, f.T_cw[:3, :3], f.T_cw[:3, 3]
        self.mask = f.mask[::HALF, ::HALF]; dep = f.depth[::HALF, ::HALF].astype(float)
        self.H, self.W = self.mask.shape
        v, u = np.mgrid[0:self.H, 0:self.W]
        r = np.stack([(u + .5 - K[0, 2]) / K[0, 0], (v + .5 - K[1, 2]) / K[1, 1], np.ones_like(u, float)], -1) @ self.R.T
        den = r @ item.n; zp = -(item.n @ self.t + item.d - hs) / np.where(np.abs(den) < 1e-6, 1e-6, den)
        self.zp = np.where(zp > 0.05, zp, np.nan)                      # support-plane depth along each ray
        self.D = np.where(np.isfinite(dep) & (dep > 0), dep, self.zp)  # observed depth (plane where LiDAR has none)
        self.reg0 = ndi.binary_dilation(self.mask, iterations=2)

    def render(self, Xw):
        Xc = (Xw - self.t) @ self.R; z = Xc[:, 2]
        ok = z > 0.05; Xc, z = Xc[ok], z[ok]
        u = np.floor(self.K[0, 0] * Xc[:, 0] / z + self.K[0, 2]).astype(int)
        v = np.floor(self.K[1, 1] * Xc[:, 1] / z + self.K[1, 2]).astype(int)
        ok = (u >= 0) & (u < self.W) & (v >= 0) & (v < self.H)
        zb = np.full(self.H * self.W, np.inf); np.minimum.at(zb, v[ok] * self.W + u[ok], z[ok])
        zb = zb.reshape(self.H, self.W); hit = np.isfinite(zb)
        sil = ndi.binary_closing(hit, np.ones((3, 3), bool))
        return zb, hit, sil

    def cost(self, Xw):
        zb, hit, sil = self.render(Xw)
        reg = (self.reg0 | sil)
        zm = np.where(sil, np.where(hit, zb, np.nan), self.zp)         # closing-filled holes: skip (nan)
        e = np.abs(zm - self.D)[reg]; e = np.minimum(e[np.isfinite(e)], self.CLIP)
        if len(e) < 30:
            return self.CLIP, 1.0
        iou = float((sil & self.mask).sum() / max((sil | self.mask).sum(), 1))
        return float(e.mean()), 1 - iou


LAM = 0.02   # metres per unit (1-IoU): 10% IoU loss ~ 2 mm depth error. Fixed a priori, not tuned.


def render_scale(f, item, Qw, lam):
    """Grid over k in [0.6,1.6] (log) with (tx,ty) Nelder-Mead each; mesh clamped to the table. Returns (k, cost, dz, 1-iou, at_bound)."""
    n, d = item.n, item.d; u2, v2 = _basis(n); hs = support_height(item); r = Renderer(f, item, hs)
    dc = np.median(item.P, 0) - Qw.mean(0); Qw = Qw + (dc - n * (dc @ n))   # horizontal re-centre on the item points (fixes failed overlap)
    c = Qw.mean(0)                                                                # food sits on a plate ~1.5 cm above the fitted table plane
    c = c - n * (c @ n + d - hs)                                  # pivot on the support

    def place(k, tx, ty):
        X = c + k * (Qw - c) + tx * u2 + ty * v2
        return X - n * ((X @ n + d).min() - hs)

    ks = np.exp(np.linspace(np.log(0.6), np.log(1.6), 21)); res = []; p = np.zeros(2)
    for k in ks:
        def fn(p_):
            dz, mi = r.cost(place(k, *p_)); return dz + lam * mi
        o = minimize(fn, p, method="Nelder-Mead", options=dict(xatol=5e-4, fatol=1e-6, maxiter=40,
                     initial_simplex=np.array([p, p + [0.005, 0], p + [0, 0.005]])))
        p = o.x; dz, mi = r.cost(place(k, *p)); res.append((dz + lam * mi, dz, mi))
    c_all = np.array([x[0] for x in res]); i = int(np.argmin(c_all)); kk = np.log(ks); kb = float(ks[i])
    if 0 < i < len(ks) - 1:                                       # parabola refine
        a, b, _ = np.polyfit(kk[i - 1:i + 2], c_all[i - 1:i + 2], 2)
        if a > 0 and kk[i - 1] <= -b / (2 * a) <= kk[i + 1]:
            kb = float(np.exp(-b / (2 * a)))
    return kb, float(c_all[i]), float(res[i][1]), float(res[i][2]), bool(i in (0, len(ks) - 1))


def extent_scales(item, Qw):
    """ext2 (2 horizontal OBB axes), ext3 (+height), hull (convex-hull volume ratio); mesh already at init scale."""
    P, n, d = item.P, item.n, item.d; u2, v2 = _basis(n)
    xy = np.stack([P @ u2, P @ v2], 1); ax = np.linalg.svd(xy - xy.mean(0), full_matrices=False)[2]
    ax2 = [ax[i, 0] * u2 + ax[i, 1] * v2 for i in range(2)]
    ext = lambda X, a: np.ptp(np.percentile(X @ a, [2, 98])) / 0.96
    rp = [ext(P, a) / ext(Qw, a) for a in ax2]
    hs = support_height(item); hP, hM = np.percentile(P @ n + d, 99), np.ptp(Qw @ n)
    P2 = np.vstack([P, P - n * (P @ n + d - hs)[:, None]])        # P + footprint on the support (hidden underside)
    Qc = Qw
    return dict(ext2=float(np.sqrt(rp[0] * rp[1])), ext3=float((rp[0] * rp[1] * hP / hM) ** (1 / 3)),
                ext3s=float((rp[0] * rp[1] * (hP - hs) / hM) ** (1 / 3)),
                hull=float((ConvexHull(P2).volume / ConvexHull(Qc).volume) ** (1 / 3)))


def per_frame(f, item, mode):
    """All methods for one frame/mode -> {method: {k, vol_ml, cost}} (k relative to init; vol includes init scale)."""
    if f.sam(mode) is None:
        return None
    Qw, s0, lv = mesh_init(f, item, mode)
    out = {"init": dict(k=1.0, cost=0.0)}
    rng = np.random.default_rng(0)
    obs = f.world_points(); obs = obs[rng.choice(len(obs), min(len(obs), 3000), replace=False)]
    Pf = item.P[rng.choice(len(item.P), min(len(item.P), 3000), replace=False)]
    k, c = sim_icp(Qw, obs); out["icp"] = dict(k=k, cost=c)
    k, c = sim_icp(Qw, Pf); out["icp_fused"] = dict(k=k, cost=c)
    k, c = sim_icp(Qw, obs, ransac=True); out["ransac"] = dict(k=k, cost=c)
    for name, lam in (("render", LAM), ("render_depth", 0.0)):
        k, c, dz, mi, edge = render_scale(f, item, Qw, lam)
        out[name] = dict(k=k, cost=c, dz_mm=dz * 1e3, one_minus_iou=mi, at_bound=edge)
    for m_, k in extent_scales(item, Qw).items():
        out[m_] = dict(k=k, cost=0.0)
    for v in out.values():
        v["vol_ml"] = lv * (s0 * v["k"]) ** 3
    return out


def scaled_volume(f, item, mode="pm", method="render"):
    """Importable: per-frame scaled volume (mL) + confidence cost (lower = better; render cost = dz[m] + 0.02(1-IoU))."""
    r = per_frame(f, item, mode)
    return None if r is None else r[method]


STORE = {}


def method_fn(item):
    out = {}
    for mode in MODES:
        for f in item.frames:
            r = per_frame(f, item, mode)
            if r is None:
                continue
            STORE.setdefault(item.key, {}).setdefault(mode, {})[f.id] = r
            for m_, v in r.items():
                out.setdefault(f"{mode}/{m_}", {})[f.id] = v["vol_ml"]
            print(f"  {item.key} f{f.id} {mode}: " + " ".join(f"{m_}={v['vol_ml']:.0f}" for m_, v in r.items()), flush=True)
    return out


if __name__ == "__main__":
    ds = sys.argv[1] if len(sys.argv) > 1 else "base"
    name = f"scale_methods_{ds}"
    evaluate(method_fn, name, dataset=ds)
    json.dump(STORE, open(root() / "results" / "sam3d_real_improve" / name / "frames.json", "w"), indent=1)
