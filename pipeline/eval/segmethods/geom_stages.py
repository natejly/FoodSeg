"""Geometry-only refinement stages for lifted food instances (segbench method 'geom').

All stages work on a `Ctx` holding the lifted cloud in a LOCAL frame (x1, x2 horizontal, h = height along the up
vector), the instance labels (0 = none, >0 = instance id), the container mask (lift label 254), and per-instance names.
Nothing here reads GT; oracle names/counts are passed in by the caller.

Stages (each switchable from geom_refine.py):
  clean     support-surface cleanup (robust plate plane / bowl height-field fitted on non-food container points)
  complete  label completion (iterative kNN growth onto unlabelled points above the surface, one-owner rule + normals)
  count     count-aware fragment prune / rename / merge / split (+ optional recovery of a missing name)
  boundary  boundary refinement between touching instances (normal-weighted diffusion from instance cores)
"""
from __future__ import annotations

import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

M = 1e-3


# ------------------------------------------------------------------ frame
def make_basis(up):
    up = np.asarray(up, float)
    up = up / np.linalg.norm(up)
    a = np.array([1.0, 0, 0]) if abs(up[0]) < 0.9 else np.array([0, 1.0, 0])
    e1 = np.cross(up, a)
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(up, e1)
    return e1, e2, up


def to_local(xyz, up, origin):
    e1, e2, u = make_basis(up)
    d = np.asarray(xyz, float) - origin
    return np.stack([d @ e1, d @ e2, d @ u], 1)


class Ctx:
    """Mutable working state for one scene."""

    def __init__(self, P, lab, cont, names):
        self.P = np.asarray(P, np.float64)      # local coords (N,3), metres
        self.lab = np.asarray(lab, np.int32).copy()   # instance label (0 none)
        self.cont = np.asarray(cont, bool)      # container points
        self.names = dict(names)                # id -> name
        self.surf = None                        # callable (x1,x2)->h of dish surface
        self.h_table = None
        self.normals = None                     # (N,3) unsigned normals (NaN where not computed)
        self.diag = {}
        self.tree_all = None

    @property
    def hs(self):
        """Height above the fitted dish surface (all points)."""
        if self.surf is None:
            return self.P[:, 2] - (self.h_table if self.h_table is not None else 0.0)
        return self.P[:, 2] - self.surf(self.P[:, 0], self.P[:, 1])

    def ids(self):
        u = np.unique(self.lab)
        return [int(i) for i in u if i > 0]

    def footprint(self):
        m = self.lab > 0
        if not m.any():
            return np.zeros(2), 0.05
        c = np.median(self.P[m, :2], 0)
        r = np.percentile(np.linalg.norm(self.P[m, :2] - c, axis=1), 95)
        return c, float(r)


# ------------------------------------------------------------------ surface fit
def _design(x, y, deg):
    cols = [np.ones_like(x), x, y]
    if deg >= 2:
        cols += [x * x, x * y, y * y]
    return np.stack(cols, 1)


def fit_height_field(x, y, h, deg, iters=5, up_k=2.0, lo_k=3.0, floor=1.0 * M):
    """Robust one-sided-clipped LS height field h = f(x,y). Returns (coef, scale, keep_mask)."""
    keep = np.ones(len(x), bool)
    coef = np.zeros(3 if deg < 2 else 6)
    s = floor
    for _ in range(iters):
        if keep.sum() < 12:
            break
        A = _design(x[keep], y[keep], deg)
        coef, *_ = np.linalg.lstsq(A, h[keep], rcond=None)
        r = h - _design(x, y, deg) @ coef
        s = max(1.4826 * np.median(np.abs(r[keep] - np.median(r[keep]))), floor)
        keep = (r < up_k * s) & (r > -lo_k * s)
    return coef, s, keep


def fit_surface(ctx: Ctx, deg="auto", radius_pad=0.03, min_pts=150):
    """Fit the dish surface from container points near the instance footprint; falls back to table plane.
    Sets ctx.surf, ctx.h_table. Returns diag dict."""
    P, c0, r0 = ctx.P, *ctx.footprint()
    d = {"status": "none"}
    # table height: lowest strong peak of label-0 non-container heights
    z0 = P[(ctx.lab == 0) & (~ctx.cont), 2]
    if len(z0) > 200:
        lo, hi = np.percentile(z0, [0.5, 60])
        bins = np.arange(lo, hi + 2 * M, 2 * M)
        cnt, ed = np.histogram(z0, bins)
        if len(cnt):
            idx = np.nonzero(cnt >= 0.3 * cnt.max())[0][0]
            ctx.h_table = float(ed[idx] + M)
    if ctx.h_table is None:
        ctx.h_table = float(P[:, 2].min())
    cm = ctx.cont & (np.linalg.norm(P[:, :2] - c0, axis=1) < r0 + radius_pad)
    if cm.sum() < min_pts:
        cm = ctx.cont
    if cm.sum() < min_pts:
        tbl = ctx.h_table
        ctx.surf = lambda x, y, t=tbl: np.full_like(np.asarray(x, float), t)
        d.update(status="fallback_table", n=int(cm.sum()))
        ctx.diag["surface"] = d
        return d
    x, y, h = P[cm, 0], P[cm, 1], P[cm, 2]
    degs = [1, 2] if deg == "auto" else [int(deg)]
    fits = [(dg,) + fit_height_field(x - c0[0], y - c0[1], h, dg) for dg in degs]
    best = fits[0]
    if len(fits) == 2 and fits[1][2] < 0.75 * fits[0][2]:
        best = fits[1]
    dg, coef, s, keep = best

    def surf(xx, yy, coef=coef, dg=dg, c0=c0):
        return _design(np.asarray(xx, float) - c0[0], np.asarray(yy, float) - c0[1], dg) @ coef

    ctx.surf = surf
    d.update(status="ok", deg=int(dg), scale_mm=float(s / M), n=int(cm.sum()), kept=int(keep.sum()))
    ctx.diag["surface"] = d
    return d


# ------------------------------------------------------------------ normals
def knn_normals(P, k=12):
    """Unsigned PCA normals via kNN. Returns (n (N,3), curvature (N,))."""
    if len(P) < k + 1:
        return np.tile([0, 0, 1.0], (len(P), 1)), np.zeros(len(P))
    tree = cKDTree(P)
    _, nb = tree.query(P, k=k)
    X = P[nb] - P[nb].mean(1, keepdims=True)
    C = np.einsum("nki,nkj->nij", X, X) / k
    w, v = np.linalg.eigh(C)
    return v[:, :, 0], w[:, 0] / np.maximum(w.sum(1), 1e-18)


def compute_normals(ctx: Ctx, reach=0.05, k=12):
    """Normals only for points near the instance footprint (others NaN)."""
    c0, r0 = ctx.footprint()
    sub = np.nonzero(np.linalg.norm(ctx.P[:, :2] - c0, axis=1) < r0 + reach)[0]
    n = np.full((len(ctx.P), 3), np.nan)
    if len(sub):
        n[sub] = knn_normals(ctx.P[sub], k)[0]
    ctx.normals = n


# ------------------------------------------------------------------ stage: clean
def stage_clean(ctx: Ctx, drop_mm=4.0, table_mm=4.0, deg="auto"):
    if ctx.surf is None:
        fit_surface(ctx, deg)
    hs = ctx.hs
    m = ctx.lab > 0
    drop_surf = m & (hs < drop_mm * M)
    drop_tab = m & (ctx.P[:, 2] < ctx.h_table + table_mm * M)
    drop = drop_surf | drop_tab
    ctx.lab[drop] = 0
    ctx.diag["clean"] = {"dropped": int(drop.sum()), "surface": int(drop_surf.sum()), "table": int(drop_tab.sum()),
                         "of": int(m.sum())}


# ------------------------------------------------------------------ stage: complete
def stage_complete(ctx: Ctx, above_mm=5.0, radius_mm=4.0, iters=6, k=8, normal_deg=55.0, cont_above_mm=None,
                   reach_mm=None):
    if ctx.surf is None:
        fit_surface(ctx)
    if ctx.normals is None:
        compute_normals(ctx)
    hs = ctx.hs
    P, nrm = ctx.P, ctx.normals
    c0, r0 = ctx.footprint()
    near = np.linalg.norm(P[:, :2] - c0, axis=1) < r0 + 0.05
    cand_ok = (ctx.lab == 0) & (~ctx.cont) & (hs > above_mm * M) & (P[:, 2] > ctx.h_table + above_mm * M) & near
    if cont_above_mm is not None:
        cand_ok |= (ctx.lab == 0) & ctx.cont & (hs > cont_above_mm * M) & near
    cand = np.nonzero(cand_ok)[0]
    cos_thr = np.cos(np.deg2rad(normal_deg))
    added = 0
    conflict = 0
    for it in range(iters):
        lab_idx = np.nonzero(ctx.lab > 0)[0]
        if len(lab_idx) == 0 or len(cand) == 0:
            break
        tree = cKDTree(P[lab_idx])
        dist, nb = tree.query(P[cand], k=k, distance_upper_bound=radius_mm * M)
        fin = np.isfinite(dist)
        has = fin.any(1)
        nbl = np.where(fin, ctx.lab[lab_idx[np.minimum(nb, len(lab_idx) - 1)]], -1)
        # exactly one distinct instance among neighbours
        mx = nbl.max(1)
        mn = np.where(fin, nbl, 10 ** 6).min(1)
        single = has & (mx == mn)
        mixed = has & ~single
        conflict += int(mixed.sum())
        # normal compatibility with nearest labelled neighbour
        ni = lab_idx[np.minimum(nb[:, 0], len(lab_idx) - 1)]
        dots = np.abs(np.einsum("ij,ij->i", nrm[cand], nrm[ni]))
        ok = single & ~(dots < cos_thr)  # NaN dots pass
        if not ok.any():
            break
        sel = cand[ok]
        ctx.lab[sel] = mx[ok]
        added += len(sel)
        cand = cand[~ok]
    ctx.diag["complete"] = {"added": int(added), "conflict_evals": int(conflict)}


# ------------------------------------------------------------------ helpers: contact, reassign, split
def contact_count(ctx: Ctx, a, b, radius=3 * M):
    ia, ib = np.nonzero(ctx.lab == a)[0], np.nonzero(ctx.lab == b)[0]
    if len(ia) == 0 or len(ib) == 0:
        return 0, 0
    d, _ = cKDTree(ctx.P[ib]).query(ctx.P[ia], distance_upper_bound=radius)
    d2, _ = cKDTree(ctx.P[ia]).query(ctx.P[ib], distance_upper_bound=radius)
    return int(np.isfinite(d).sum()), int(np.isfinite(d2).sum())


def reassign_points(ctx: Ctx, idx, radius=6 * M):
    """Give points idx (currently labelled to be removed -> set 0 already) the label of nearest other instance point
    within radius, else 0."""
    lab_idx = np.nonzero(ctx.lab > 0)[0]
    if len(lab_idx) == 0 or len(idx) == 0:
        return
    d, j = cKDTree(ctx.P[lab_idx]).query(ctx.P[idx], distance_upper_bound=radius)
    ok = np.isfinite(d)
    ctx.lab[idx[ok]] = ctx.lab[lab_idx[j[ok]]]


def split_kmeans(P, hs, k, seed=0, gmm=False, hscale=0.5):
    from sklearn.cluster import KMeans
    X = np.c_[P[:, :2], hscale * hs]
    km = KMeans(k, n_init=10, random_state=seed).fit(X)
    lab = km.labels_
    if gmm:
        from sklearn.mixture import GaussianMixture
        try:
            g = GaussianMixture(k, covariance_type="full", means_init=km.cluster_centers_, random_state=seed,
                                reg_covar=1e-6).fit(X)
            lab = g.predict(X)
        except Exception:
            pass
    return lab


def _flood(f, occ, mk):
    """Marker watershed on -f (flood from high f downward) with a priority queue on the grid."""
    import heapq
    ws = mk.copy()
    h = []
    for a, b in zip(*np.nonzero(mk)):
        heapq.heappush(h, (-f[a, b], a, b))
    nx, ny = f.shape
    while h:
        _, a, b = heapq.heappop(h)
        l = ws[a, b]
        for da, db in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            c, d = a + da, b + db
            if 0 <= c < nx and 0 <= d < ny and occ[c, d] and ws[c, d] == 0:
                ws[c, d] = l
                heapq.heappush(h, (-f[c, d], c, d))
    return ws


def split_watershed(P, hs, k, cell_mm=3.0, sigma=1.5, alpha=0.5, sep_frac=0.28, seed=0):
    """Top-down watershed: height map + in-plane distance transform, k greedy separated maxima as markers."""
    cell = cell_mm * M
    x0 = P[:, :2].min(0) - 3 * cell
    ij = np.floor((P[:, :2] - x0) / cell).astype(int)
    shp = ij.max(0) + 4
    hm = np.zeros(shp)
    np.maximum.at(hm, (ij[:, 0], ij[:, 1]), hs)
    occ = np.zeros(shp, bool)
    occ[ij[:, 0], ij[:, 1]] = True
    occ = ndi.binary_closing(occ, iterations=2) | occ
    dt = ndi.distance_transform_edt(occ)
    hsm = ndi.gaussian_filter(hm, sigma)
    f = hsm / max(hsm.max(), 1e-9) + alpha * dt / max(dt.max(), 1e-9)
    f = np.where(occ, f, -1.0)
    ext = np.ptp(P[:, :2], axis=0).max()
    sep = max(10 * M, sep_frac * ext) / cell
    cells = np.argwhere(occ)
    order = np.argsort(-f[occ])
    chosen = []
    for o in order:
        c = cells[o]
        if all(np.hypot(*(c - q)) >= sep for q in chosen):
            chosen.append(c)
            if len(chosen) == k:
                break
    if len(chosen) < k:
        return None
    mk = np.zeros(shp, np.int32)
    for i, c in enumerate(chosen):
        mk[c[0], c[1]] = i + 1
    ws = _flood(f, occ, mk)
    lab = ws[ij[:, 0], ij[:, 1]] - 1
    if (lab < 0).any() or len(np.unique(lab)) < k:
        return None
    return lab


def split_concave(P, hs, k, vox_mm=3.0, knn=10, sigma_n=0.35, concave_w=0.1, seed=0):
    """Concavity-aware spectral cut: affinities fall with normal angle and are cut at concave (outward-normal) edges."""
    from sklearn.cluster import KMeans
    from scipy import sparse
    from scipy.sparse.linalg import eigsh
    v = vox_mm * M
    key = np.floor((P - P.min(0)) / v).astype(np.int64)
    _, first, inv = np.unique(key[:, 0] * 10 ** 8 + key[:, 1] * 10 ** 4 + key[:, 2], return_index=True, return_inverse=True)
    n_v = len(first)
    Q = np.zeros((n_v, 3))
    np.add.at(Q, inv, P)
    Q /= np.bincount(inv, minlength=n_v)[:, None]
    if n_v < 3 * k + 6:
        return None
    nrm, _ = knn_normals(Q, min(12, n_v - 1))
    cen = Q.mean(0)
    sgn = np.sign(np.einsum("ij,ij->i", nrm, Q - cen))
    nrm = nrm * np.where(sgn == 0, 1, sgn)[:, None]  # outward from blob centroid
    tree = cKDTree(Q)
    kk = min(knn + 1, n_v)
    d, nb = tree.query(Q, k=kk)
    i = np.repeat(np.arange(n_v), kk - 1)
    j = nb[:, 1:].ravel()
    dv = Q[j] - Q[i]
    cosang = np.clip(np.einsum("ij,ij->i", nrm[i], nrm[j]), -1, 1)
    ang = 1 - cosang
    conv = np.einsum("ij,ij->i", nrm[j] - nrm[i], dv) > 0  # convex edge (outward normals diverge)
    w = np.exp(-ang / sigma_n)
    w = np.where(conv, w, w * concave_w + 1e-4)
    A = sparse.coo_matrix((w, (i, j)), shape=(n_v, n_v)).tocsr()
    A = A.maximum(A.T)
    deg = np.asarray(A.sum(1)).ravel() + 1e-9
    Dm = sparse.diags(1 / np.sqrt(deg))
    L = Dm @ A @ Dm
    try:
        vals, vecs = eigsh(L, k=k, which="LA")
    except Exception:
        return None
    E = vecs / np.maximum(np.linalg.norm(vecs, axis=1, keepdims=True), 1e-9)
    lab_v = KMeans(k, n_init=10, random_state=seed).fit_predict(E)
    # propagate to all points (nearest voxel centre)
    return lab_v[inv]


SPLITTERS = {"kmeans": lambda P, hs, k, **kw: split_kmeans(P, hs, k, gmm=False),
             "gmm": lambda P, hs, k, **kw: split_kmeans(P, hs, k, gmm=True),
             "watershed": split_watershed, "concave": split_concave}


def do_split(P, hs, k, method):
    lab = None
    if method in ("watershed", "concave"):
        try:
            lab = SPLITTERS[method](P, hs, k)
        except Exception:
            lab = None
        if lab is None:
            lab = split_kmeans(P, hs, k)
    else:
        lab = SPLITTERS[method](P, hs, k)
    return np.asarray(lab, int)


# ------------------------------------------------------------------ stage: count
def _norm(s):
    return str(s).lower().strip()


def stage_count(ctx: Ctx, want: dict, split="watershed", prune=True, rename=True, merge=True, do_split_=True,
                recover=False, frag_abs=150, frag_frac=0.10, merge_contact=0.02, no_contact="drop",
                min_inst_pts=30, recover_above_mm=6.0, recover_min_pts=300):
    """Make per-name instance counts match `want` ({normalised name: count})."""
    log = {"pruned": 0, "renamed": 0, "merged": 0, "dropped": 0, "split": 0, "recovered": 0}
    want = {_norm(k): int(v) for k, v in want.items()}

    def counts():
        c = {}
        for i in ctx.ids():
            c.setdefault(_norm(ctx.names.get(i, "?")), []).append(i)
        return c

    def npts(i):
        return int((ctx.lab == i).sum())

    # drop ghost / minuscule instances
    for i in ctx.ids():
        if npts(i) < min_inst_pts:
            idx = np.nonzero(ctx.lab == i)[0]
            ctx.lab[idx] = 0
            log["dropped"] += 1

    def excess_ids():
        out = []
        for n, ids in counts().items():
            e = len(ids) - want.get(n, 0)
            if e > 0:
                out += sorted(ids, key=npts)[:e]  # smallest are the spare ones
        return out

    def deficit():
        c = counts()
        return {n: want[n] - len(c.get(n, [])) for n in want if want[n] - len(c.get(n, [])) > 0}

    # A: prune fragments among spare instances
    if prune:
        sizes = [npts(i) for i in ctx.ids()]
        med = np.median(sizes) if sizes else 0
        for i in sorted(excess_ids(), key=npts):
            if i not in excess_ids():
                continue
            if npts(i) < max(frag_abs, frag_frac * med):
                idx = np.nonzero(ctx.lab == i)[0]
                ctx.lab[idx] = 0
                reassign_points(ctx, idx)
                log["pruned"] += 1
    # B: rename spare -> deficit names
    if rename:
        for i in sorted(excess_ids(), key=lambda i: -npts(i)):
            d = deficit()
            if not d:
                break
            n = max(d, key=d.get)
            ctx.names[i] = n
            log["renamed"] += 1
    # C: merge / drop leftover excess of the same name
    if merge:
        guard = 0
        while excess_ids() and guard < 50:
            guard += 1
            c = counts()
            best = None
            for n, ids in c.items():
                if len(ids) <= want.get(n, 0):
                    continue
                for a in range(len(ids)):
                    for b in range(a + 1, len(ids)):
                        ca, cb = contact_count(ctx, ids[a], ids[b])
                        frac = max(ca / max(npts(ids[a]), 1), cb / max(npts(ids[b]), 1))
                        gap = np.linalg.norm(ctx.P[ctx.lab == ids[a]].mean(0) - ctx.P[ctx.lab == ids[b]].mean(0))
                        key = (frac, -gap)
                        if best is None or key > best[0]:
                            best = (key, ids[a], ids[b], frac)
            if best is None:  # excess of a name that is not in the oracle (want==0): drop smallest
                i = excess_ids()[0]
                ctx.lab[ctx.lab == i] = 0
                log["dropped"] += 1
                continue
            _, a, b, frac = best
            if frac >= merge_contact or no_contact == "merge":
                keep, gone = (a, b) if npts(a) >= npts(b) else (b, a)
                ctx.lab[ctx.lab == gone] = keep
                log["merged"] += 1
            else:
                gone = a if npts(a) < npts(b) else b
                ctx.lab[ctx.lab == gone] = 0
                log["dropped"] += 1
    # D: split deficits
    if do_split_:
        guard = 0
        d = deficit()
        while d and guard < 20:
            guard += 1
            n = max(d, key=d.get)
            ids = counts().get(n, [])
            if not ids:
                d.pop(n)
                if not d:
                    break
                # names without any instance cannot be split; skip to next
                d2 = {k: v for k, v in d.items() if counts().get(k)}
                if not d2:
                    break
                d = d2
                continue
            i = max(ids, key=npts)
            k = d[n] + 1 if len(ids) == 1 else 2
            idx = np.nonzero(ctx.lab == i)[0]
            if len(idx) < 40 * k:
                d = {kk: v for kk, v in d.items() if kk != n}
                continue
            hs = ctx.hs[idx]
            part = do_split(ctx.P[idx], hs, k, split)
            nxt = max(list(ctx.names) + ctx.ids() + [0]) + 1
            for p in range(1, k):
                sel = idx[part == p]
                if len(sel) == 0:
                    continue
                ctx.lab[sel] = nxt
                ctx.names[nxt] = n
                nxt += 1
            log["split"] += 1
            d = deficit()
            d = {kk: v for kk, v in d.items() if counts().get(kk)}
    # E: recover names with no instance from leftover above-surface points
    if recover:
        d = deficit()
        if d:
            hs = ctx.hs
            c0, r0 = ctx.footprint()
            m = (ctx.lab == 0) & (~ctx.cont) & (hs > recover_above_mm * M) & (ctx.P[:, 2] > ctx.h_table + recover_above_mm * M) \
                & (np.linalg.norm(ctx.P[:, :2] - c0, axis=1) < r0 + 0.05 + 0.05)
            idx = np.nonzero(m)[0]
            if len(idx) > recover_min_pts:
                v = 3 * M
                key = np.floor((ctx.P[idx] - ctx.P[idx].min(0)) / v).astype(int)
                shp = key.max(0) + 3
                vox = np.zeros(shp, bool)
                vox[key[:, 0] + 1, key[:, 1] + 1, key[:, 2] + 1] = True
                lbl, nl = ndi.label(vox, structure=np.ones((3, 3, 3)))
                pl = lbl[key[:, 0] + 1, key[:, 1] + 1, key[:, 2] + 1]
                sz = np.bincount(pl, minlength=nl + 1)
                comps = [c for c in np.argsort(-sz) if c > 0 and sz[c] >= recover_min_pts]
                nxt = max(list(ctx.names) + ctx.ids() + [0]) + 1
                for n, dn in d.items():
                    for _ in range(dn):
                        if not comps:
                            break
                        c = comps.pop(0)
                        ctx.lab[idx[pl == c]] = nxt
                        ctx.names[nxt] = n
                        nxt += 1
                        log["recovered"] += 1
    ctx.diag["count"] = log


# ------------------------------------------------------------------ stage: boundary
def stage_boundary(ctx: Ctx, band_mm=7.0, k=12, sigma_mm=4.0, sigma_n=0.3, iters=25):
    """Reassign points near instance-instance boundaries by normal-weighted diffusion from the instance cores."""
    if ctx.normals is None:
        compute_normals(ctx)
    idx = np.nonzero(ctx.lab > 0)[0]
    ids = ctx.ids()
    if len(ids) < 2:
        ctx.diag["boundary"] = {"changed": 0, "band": 0}
        return
    P = ctx.P[idx]
    lab = ctx.lab[idx]
    n = ctx.normals[idx]
    n = np.where(np.isnan(n), 0.0, n)
    tree = cKDTree(P)
    d, nb = tree.query(P, k=k, distance_upper_bound=band_mm * M)
    fin = np.isfinite(d)
    nbc = np.minimum(nb, len(P) - 1)
    other = fin & (lab[nbc] != lab[:, None])
    band = other.any(1)
    # also mark neighbours of band points as band (symmetric)
    bi = np.nonzero(band)[0]
    if len(bi) == 0:
        ctx.diag["boundary"] = {"changed": 0, "band": 0}
        return
    cidx = {i: j for j, i in enumerate(ids)}
    K = len(ids)
    S0 = np.zeros((len(P), K))
    li = np.array([cidx[int(l)] for l in lab])
    S0[np.arange(len(P)), li] = 1
    S0[band] = 0
    cos = np.abs(np.einsum("nki,ni->nk", n[nbc], n))
    w = np.exp(-(d / (sigma_mm * M)) ** 2) * np.exp(-(1 - cos) / sigma_n)
    w = np.where(fin, w, 0.0)
    rows = np.repeat(np.arange(len(P)), k)
    from scipy import sparse
    W = sparse.csr_matrix((w.ravel(), (rows, nbc.ravel())), shape=(len(P), len(P)))
    W = W.maximum(W.T)
    S = S0.copy()
    for _ in range(iters):
        T = W @ S
        T[~band] = S0[~band]
        S = T
    tot = S.sum(1)
    new = np.where(tot > 1e-9, S.argmax(1), li)
    new = np.where(band, new, li)
    changed = int((new != li).sum())
    ids_arr = np.array(ids)
    ctx.lab[idx] = ids_arr[new]
    ctx.diag["boundary"] = {"changed": changed, "band": int(band.sum())}
