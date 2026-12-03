"""Heatmap field core (pure numpy / scipy, no scan IO): per-point per-name evidence -> cross-name normalised p(k | point), soft allocation of column
volumes, edge-aware diffusion along the surface, and a global labelling on a patch graph (alpha-expansion on scipy max-flow).

See docs/HEATMAP_CONSENSUS.md.  Nothing here reads GT; the oracle names / counts are arguments.
"""
from __future__ import annotations

import numpy as np
from scipy import sparse
from scipy.sparse.csgraph import breadth_first_order, maximum_flow
from scipy.spatial import cKDTree

GENERIC = "food"
DISH_PROMPTS = ("plate", "bowl")
CLUTTER_PROMPTS = ("cup", "fork", "knife", "spoon", "napkin", "phone")


# ----------------------------------------------------------------------------- evidence
def score_map(ms: np.ndarray, ss: np.ndarray) -> np.ndarray:
    """(h, w) float32: per pixel the max over all masks of score x membership (0 = no mask).  ms (n, h, w) bool, ss (n,)."""
    if len(ss) == 0:
        return np.zeros(ms.shape[-2:], np.float32) if ms.ndim == 3 else np.zeros((1, 1), np.float32)
    out = np.zeros(ms.shape[1:], np.float32)
    for m, s in zip(ms, ss):
        np.maximum(out, m.astype(np.float32) * float(s), out=out)
    return out


class EvidenceAcc:
    """Weighted mean over views of the per-point per-prompt evidence: a[i, q] = sum_f w_f(i) e_f(i, q) / sum_f w_f(i)."""

    def __init__(self, n_pts: int, n_prompts: int):
        self.num = np.zeros((n_pts, n_prompts), np.float64)
        self.den = np.zeros(n_pts, np.float64)
        self.nv = np.zeros(n_pts, np.int16)

    def add(self, idx: np.ndarray, w: np.ndarray, e: np.ndarray) -> None:
        """idx (m,) visible point ids, w (m,) view quality weights (> 0), e (m, Q) evidence in [0, 1]."""
        w = np.asarray(w, np.float64)
        self.num[idx] += w[:, None] * e
        self.den[idx] += w
        self.nv[idx] += 1

    def mean(self) -> np.ndarray:
        return (self.num / np.maximum(self.den, 1e-12)[:, None]).astype(np.float32)


# ----------------------------------------------------------------------------- classes and posterior
def class_scores(ev: np.ndarray, prompts: list[str], names: list[str], c_t: float = 0.3, use_generic: bool = True, use_bg: bool = True,
                 rescale: np.ndarray | None = None, resid: bool = False, tau_det: float = 0.3) -> np.ndarray:
    """(P, K + 1) raw class evidence r: one column per name (a_k, 0 when the name has no prompt in the dump), last column = background
    b = max(a_plate, a_bowl, clutter prompts, c_t (1 - a_food)).  `rescale` (K,) divides a_k (per-name rescale)."""
    pi = {p: i for i, p in enumerate(prompts)}
    P = ev.shape[0]
    r = np.zeros((P, len(names) + 1), np.float32)
    for k, n in enumerate(names):
        if n in pi:
            r[:, k] = ev[:, pi[n]]
    if rescale is not None:
        r[:, :-1] = np.minimum(r[:, :-1] / np.maximum(rescale, 1e-6)[None, :], 1.0)
    gen = ev[:, pi[GENERIC]] if (GENERIC in pi) else np.zeros(P, np.float32)
    if resid and len(names) >= 1 and GENERIC in pi:     # POST-HOC variant: explain-away.  A name whose prompt never fires strongly on the food (95th percentile of a_k over the
        foodpts = gen > 0.5                              # generic-food points < tau_det) is "undetected"; the food that no detected name explains is what the undetected names
        if foodpts.sum() >= 50:                          # are (the oracle says they are on the plate), so they take the residual generic evidence.
            det = np.array([np.percentile(r[foodpts, k], 95) >= tau_det for k in range(len(names))])
            if (~det).any():
                explained = r[:, :-1][:, det].max(1) if det.any() else np.zeros(P, np.float32)
                res = np.clip(gen - explained, 0.0, 1.0)
                for k in np.nonzero(~det)[0]:
                    r[:, k] = np.maximum(r[:, k], res)
    b = np.zeros(P, np.float32)
    for q in DISH_PROMPTS + CLUTTER_PROMPTS:
        if q in pi:
            b = np.maximum(b, ev[:, pi[q]])
    b = np.maximum(b, c_t * (1.0 - gen)) if use_generic else b
    r[:, -1] = b if use_bg else 0.0
    return r


def posterior(r: np.ndarray, beta: float = 1.0, eps: float = 0.02) -> tuple[np.ndarray, np.ndarray]:
    """p = softmax over classes of beta log(r + eps) = (r + eps)^beta / sum (r + eps)^beta; entropy in nats.  A point on which every class fires
    equally gives the uniform distribution (maximum entropy): no information."""
    z = beta * np.log(np.asarray(r, np.float64) + eps)
    z -= z.max(1, keepdims=True)
    p = np.exp(z)
    p /= p.sum(1, keepdims=True)
    return p.astype(np.float32), entropy(p)


def entropy(p: np.ndarray) -> np.ndarray:
    q = np.clip(np.asarray(p, np.float64), 1e-12, 1.0)
    return (-(q * np.log(q)).sum(1)).astype(np.float32)


def food_names(p: np.ndarray) -> np.ndarray:
    """p renormalised over the name classes only (background column, the last, dropped); rows with no mass stay uniform."""
    q = p[:, :-1].astype(np.float64)
    s = q.sum(1, keepdims=True)
    return np.where(s > 1e-9, q / np.maximum(s, 1e-12), 1.0 / max(q.shape[1], 1)).astype(np.float32)


# ----------------------------------------------------------------------------- surface graph and diffusion
def knn_graph(pts: np.ndarray, k: int = 10, radius: float = 0.008):
    """(rows, cols, dist) of the directed kNN edges within `radius` (self excluded)."""
    k = min(k + 1, len(pts))
    d, j = cKDTree(pts).query(pts, k=k, distance_upper_bound=radius)
    ii = np.repeat(np.arange(len(pts)), k)
    jj, dd = j.ravel(), d.ravel()
    ok = np.isfinite(dd) & (jj < len(pts)) & (ii != jj)
    return ii[ok], jj[ok], dd[ok]


def edge_weights(pts, normals, rgb, ii, jj, sig_n: float = 0.15, sig_c: float = 0.12, sig_g: float = 0.6) -> np.ndarray:
    """Edge-aware weights in (0, 1]: w = exp(-(1 - |n_i . n_j|) / sig_n) exp(-|c_i - c_j|^2 / sig_c^2) exp(-g / sig_g), where g is the signed
    concavity-or-jump term |(x_j - x_i) . (n_i + n_j)| / |x_j - x_i| (a step or a fold between the two points makes the displacement leave the tangent plane).
    A depth crease (normal change / jump) or a colour edge cuts the diffusion."""
    n = np.asarray(normals, np.float64)
    dn = 1.0 - np.abs((n[ii] * n[jj]).sum(1))
    dx = pts[jj] - pts[ii]
    dist = np.maximum(np.linalg.norm(dx, axis=1), 1e-9)
    g = np.abs((dx * (n[ii] + n[jj])).sum(1)) / (2.0 * dist)
    w = np.exp(-dn / sig_n) * np.exp(-g / sig_g)
    if rgb is not None:
        c = np.asarray(rgb, np.float64)
        if c.max() > 1.5:
            c = c / 255.0
        w = w * np.exp(-((c[ii] - c[jj]) ** 2).sum(1) / sig_c ** 2)
    return w


def diffuse(p0: np.ndarray, ii, jj, w, alpha: float = 0.8, iters: int = 15) -> np.ndarray:
    """Label propagation with restart: p <- (1 - alpha) p0 + alpha W p, W row-normalised edge weights (a point with no edge keeps p0)."""
    n = len(p0)
    W = sparse.csr_matrix((w, (ii, jj)), shape=(n, n))
    W = W.maximum(W.T)
    deg = np.asarray(W.sum(1)).ravel()
    inv = sparse.diags(np.where(deg > 1e-12, 1.0 / np.maximum(deg, 1e-12), 0.0))
    Wn = inv @ W
    has = deg > 1e-12
    p = p0.astype(np.float64).copy()
    for _ in range(iters):
        q = Wn @ p
        p = np.where(has[:, None], (1 - alpha) * p0 + alpha * q, p0)
    p /= np.maximum(p.sum(1, keepdims=True), 1e-12)
    return p.astype(np.float32)


# ----------------------------------------------------------------------------- allocation of column / voxel volumes
def column_ids(uv: np.ndarray, uv0: np.ndarray, vox: float, shape: tuple[int, int]) -> np.ndarray:
    """Flat column index (i * shape[1] + j) of plan coordinates uv on the grid (uv0, vox); -1 outside."""
    c = np.floor((uv - uv0) / vox).astype(np.int64)
    ok = (c >= 0).all(1) & (c[:, 0] < shape[0]) & (c[:, 1] < shape[1])
    return np.where(ok, c[:, 0] * shape[1] + c[:, 1], -1)


def column_mean(q: np.ndarray, col: np.ndarray, ncol: int) -> tuple[np.ndarray, np.ndarray]:
    """Per-column mean of q (n, K) over the points of the column -> (ncol, K), count (ncol,)."""
    ok = col >= 0
    cnt = np.bincount(col[ok], minlength=ncol).astype(np.float64)
    out = np.zeros((ncol, q.shape[1]))
    for k in range(q.shape[1]):
        out[:, k] = np.bincount(col[ok], q[ok, k], minlength=ncol)
    return out / np.maximum(cnt, 1)[:, None], cnt


def fill_empty_columns(cm: np.ndarray, cnt: np.ndarray, shape: tuple[int, int]) -> np.ndarray:
    """Columns with no point take the value of the nearest column that has points (so a hidden / occluded column inherits its neighbour's evidence)."""
    from scipy import ndimage
    have = (cnt > 0).reshape(shape)
    if have.all() or not have.any():
        return cm
    _, idx = ndimage.distance_transform_edt(~have, return_indices=True)
    src = np.ravel_multi_index((idx[0], idx[1]), shape)
    return cm[src.ravel()]


def allocate_columns(q: np.ndarray, uv: np.ndarray, vox_ij: np.ndarray, uv0, vox: float, shape: tuple[int, int], vox_ml: float) -> np.ndarray:
    """Expected carved volume per name (K,) in mL: every survivor voxel (i, j, .) gives vox_ml x q_k(column(i, j)); q (n, K) per-point name probabilities
    (rows sum to 1 over names), averaged per column."""
    ncol = shape[0] * shape[1]
    col = column_ids(uv, np.asarray(uv0), vox, shape)
    cm, cnt = column_mean(q, col, ncol)
    cm = fill_empty_columns(cm, cnt, shape)
    cm = cm / np.maximum(cm.sum(1, keepdims=True), 1e-12)
    flat = vox_ij[:, 0].astype(np.int64) * shape[1] + vox_ij[:, 1]
    return np.bincount(flat, minlength=ncol) @ cm * vox_ml


def allocate_voxels(q: np.ndarray, pts_h: np.ndarray, vox_uvh: np.ndarray, vox_ml: float, k: int = 3, hscale: float = 1.0) -> np.ndarray:
    """Same with the voxel's own 3D neighbours: q of the k nearest points in (u, v, h x hscale), inverse-distance weighted -> (K,) mL."""
    X = np.asarray(pts_h, np.float64) * np.array([1.0, 1.0, hscale])
    tree = cKDTree(X)
    k = min(k, len(X))
    d, j = tree.query(np.asarray(vox_uvh, np.float64) * np.array([1.0, 1.0, hscale]), k=k)
    d, j = (d[:, None], j[:, None]) if k == 1 else (d, j)
    w = 1.0 / (d + 2e-3)
    w /= w.sum(1, keepdims=True)
    return (np.einsum("nk,nkc->nc", w, q[j]) * np.reshape(vox_ml, (-1, 1))).sum(0)      # vox_ml: scalar or one weight (mL) per voxel / triangle


def allocate_hard(labels: np.ndarray, pts_h: np.ndarray, vox_uvh: np.ndarray, vox_ml: float, n_lab: int) -> np.ndarray:
    """Owner rule: each voxel goes to the label of its nearest labelled point -> (n_lab,) mL (label ids 0..n_lab - 1)."""
    d, j = cKDTree(np.asarray(pts_h, np.float64)).query(np.asarray(vox_uvh, np.float64))
    w = np.broadcast_to(np.asarray(vox_ml, np.float64), (len(j),))
    return np.bincount(labels[j], weights=w, minlength=n_lab).astype(np.float64)


# ----------------------------------------------------------------------------- global labelling: alpha-expansion on a patch graph
def potts_energy(U: np.ndarray, lab: np.ndarray, ei, ej, w) -> float:
    return float(U[np.arange(len(lab)), lab].sum() + (w * (lab[ei] != lab[ej])).sum())


def _expand(U, lab, ei, ej, w, alpha: int, scale: float = 1e4):
    """One alpha-expansion move (Boykov-Veksler-Zabih) of a Potts energy by an s-t min-cut (scipy Dinic).  Returns the new labelling."""
    n = len(lab)
    c0 = U[np.arange(n), lab].astype(np.float64).copy()          # cost of keeping
    c1 = U[:, alpha].astype(np.float64).copy()                   # cost of switching to alpha
    Cc = w * (lab[ei] != lab[ej])                                # E00
    A = w * (lab[ei] != alpha)                                   # E01: m keeps, n switches
    B = w * (lab[ej] != alpha)                                   # E10: m switches, n keeps
    np.add.at(c1, ei, B - Cc)                                    # E = E00 + (E10 - E00) x_m + (E11 - E10) x_n + (E01 + E10 - E00 - E11) (1 - x_m) x_n
    np.add.at(c1, ej, -B)
    pair = np.maximum(A + B - Cc, 0.0)
    m = np.minimum(c0, c1)
    c0, c1 = c0 - m, c1 - m
    S, T = n, n + 1
    ri = np.concatenate([np.full(n, S), np.arange(n), ei])
    ci = np.concatenate([np.arange(n), np.full(n, T), ej])
    cap = np.concatenate([c1, c0, pair])
    keep = cap > 0
    capi = np.round(cap[keep] * scale).astype(np.int64)
    capi = np.minimum(capi, 2 ** 30)
    G = sparse.csr_matrix((capi.astype(np.int32), (ri[keep], ci[keep])), shape=(n + 2, n + 2))
    G.sum_duplicates()
    res = maximum_flow(G, S, T)
    R = (G - res.flow).tocsr()
    R.data = (R.data > 0).astype(np.int8)
    R.eliminate_zeros()
    reach = breadth_first_order(R, S, directed=True, return_predecessors=False)
    in_S = np.zeros(n + 2, bool)
    in_S[reach] = True
    new = lab.copy()
    new[~in_S[:n]] = alpha                                      # sink side = x = 1 = switch
    return new


def alpha_expansion(U: np.ndarray, ei, ej, w, init: np.ndarray | None = None, sweeps: int = 4) -> np.ndarray:
    """Minimise sum_n U[n, l_n] + sum_edges w [l_i != l_j] over l in 0..L-1 by alpha-expansion sweeps (each accepted only if the energy drops)."""
    n, L = U.shape
    ei, ej, w = np.asarray(ei), np.asarray(ej), np.asarray(w, np.float64)
    lab = U.argmin(1).astype(np.int64) if init is None else np.asarray(init, np.int64).copy()
    e = potts_energy(U, lab, ei, ej, w)
    for _ in range(sweeps):
        improved = False
        for a in range(L):
            new = _expand(U, lab, ei, ej, w, a)
            e2 = potts_energy(U, new, ei, ej, w)
            if e2 < e - 1e-9:
                lab, e, improved = new, e2, True
        if not improved:
            break
    return lab


def patch_graph(sp: np.ndarray, ii, jj, w):
    """Patch adjacency from point edges: (ei, ej, weight) with ei < ej; the weight of a pair = sum of the point-edge weights between the patches."""
    a, b = sp[ii], sp[jj]
    ok = a != b
    a, b, w = a[ok], b[ok], np.asarray(w)[ok]
    lo, hi = np.minimum(a, b), np.maximum(a, b)
    n = int(sp.max()) + 1
    key = lo.astype(np.int64) * n + hi
    uk, inv = np.unique(key, return_inverse=True)
    tw = np.bincount(inv, w)
    return (uk // n).astype(np.int64), (uk % n).astype(np.int64), tw


def patch_log_unary(p: np.ndarray, sp: np.ndarray, weights: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray]:
    """(U (n_patch, L) = patch-mean of -log p, size (n_patch,) point count)."""
    n = int(sp.max()) + 1
    w = np.ones(len(sp)) if weights is None else weights
    size = np.bincount(sp, w, n)
    U = np.zeros((n, p.shape[1]))
    for l in range(p.shape[1]):
        U[:, l] = np.bincount(sp, -np.log(np.clip(p[:, l], 1e-4, 1.0)) * w, n)
    return U / np.maximum(size, 1e-9)[:, None], size


def repair_min_share(lab: np.ndarray, base: np.ndarray, size: np.ndarray, ei, ej, K: int, need, max_moves: int = 100000) -> tuple[np.ndarray, list]:
    """Oracle constraint 'every listed name exists': a name whose labelled area is below `need` takes patches from the other names, one connected region:
    the seed is the patch where the name loses least (regret = unary(name) - unary(current), area-weighted), then the region grows over adjacent patches by
    smallest regret until the area reaches `need`; a donor name is never pushed below `need` itself.  Deterministic (no bisection / see-saw)."""
    lab = lab.copy()
    L = base.shape[1]
    n = len(lab)
    adj = [[] for _ in range(n)]
    for a, b in zip(ei, ej):
        adj[a].append(b)
        adj[b].append(a)
    log = []
    need = np.broadcast_to(np.asarray(need, np.float64), (K,)).copy()
    for _ in range(K):
        area = np.bincount(lab, size, L)
        short = [k for k in range(K) if area[k] < need[k]]
        if not short:
            break
        k = min(short, key=lambda t: area[t] / max(need[t], 1e-9))
        regret = base[:, k] - base[np.arange(n), lab]
        picked: list[int] = []
        while area[k] < need[k] and len(picked) < max_moves:
            donors = np.array([(lab[t] < K) and (lab[t] != k) and (area[lab[t]] - size[t] >= need[lab[t]]) for t in range(n)])
            if not donors.any():
                break
            front = set()
            for t in picked:
                front.update(adj[t])
            fr = np.array(sorted(x for x in front if donors[x]), int)
            pool = fr if len(fr) else np.nonzero(donors)[0]
            t = int(pool[np.argmin(regret[pool])])
            area[lab[t]] -= size[t]
            area[k] += size[t]
            lab[t] = k
            picked.append(t)
        log.append({"name": int(k), "moved_patches": len(picked), "area_after": float(area[k])})
    return lab, log


def solve_names(U: np.ndarray, size: np.ndarray, ei, ej, wpair, lam: float, min_share: float = 0.15, n_names: int | None = None, counts=None, **_):
    """Patch labelling with the oracle min-volume constraint.  Labels 0..n_names-1 are names, n_names = background.  Unary = size-weighted mean -log p,
    pairwise lam x wpair (normalised by its mean so lam is scale free), alpha-expansion; then names with less than min_share of their fair share of the food
    area (name-labelled area x count_k / sum counts) are topped up by `repair_min_share`."""
    L = U.shape[1]
    K = L - 1 if n_names is None else n_names
    sz = size / max(size.mean(), 1e-9)
    base = U * sz[:, None]
    pw = lam * np.asarray(wpair) / max(np.mean(wpair), 1e-9) if len(wpair) else np.asarray(wpair)
    lab = alpha_expansion(base, ei, ej, pw)
    food = np.bincount(lab, size, L)[:K].sum()
    info = {"area_before": np.bincount(lab, size, L)[:K].tolist()}
    if min_share > 0 and food > 0:
        c = np.ones(K) if counts is None else np.asarray(counts, np.float64)[:K]
        lab, info["repair"] = repair_min_share(lab, base, size, ei, ej, K, min_share * food * c / c.sum())
    return lab, info


# ----------------------------------------------------------------------------- counts: split a name's region into its instances
def components_on_graph(mask: np.ndarray, ii, jj) -> np.ndarray:
    """Connected-component ids of the nodes in `mask` over the edges (ii, jj) (-1 outside the mask)."""
    from scipy.sparse.csgraph import connected_components
    n = len(mask)
    ok = mask[ii] & mask[jj]
    G = sparse.coo_matrix((np.ones(int(ok.sum())), (ii[ok], jj[ok])), shape=(n, n))
    _, c = connected_components(G, directed=False)
    return np.where(mask, c, -1)
