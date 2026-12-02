"""Mask-graph consensus clustering (MaskClustering / SAI3D style) on pure numpy/scipy, no scan IO.

Inputs (built by eval.segmethods.mview_lift from a SAM 3 dump + the fused cloud):
  A      (n_nodes, P) sparse bool: node a = one 2D mask of one frame, A[a, p] = point p is visible in frame(a) and inside the mask
  V      (F, P) sparse bool: point p is visible (depth-consistent) in frame f
  frame  (n_nodes,) int frame position of every node, 0..F-1
Consensus of a node pair: over the frames in which BOTH nodes are observed (>= tau_obs of the node's points are visible there),
the fraction in which one single mask of that frame contains (>= tau_cov of the visible part of) both nodes.
Clustering = average-linkage merging on the ratio of summed support / summed observers (pairs never co-observed contribute
nothing, so views from opposite sides of the plate chain together through neighbouring views).
"""
from __future__ import annotations

import numpy as np
from scipy import sparse
from scipy.optimize import linear_sum_assignment


def consensus_matrices(A, V, frame, tau_obs: float = 0.3, tau_cov: float = 0.7):
    """(S, D): S[a,b] = frames where a and b are contained in one mask, D[a,b] = frames observing both (float32 n x n, diagonal zeroed)."""
    A = sparse.csr_matrix(A, dtype=np.float32)
    V = sparse.csr_matrix(V, dtype=np.float32)
    frame = np.asarray(frame)
    n, F = A.shape[0], V.shape[0]
    size = np.asarray(A.sum(1)).ravel()
    Af = np.asarray((A @ V.T).todense())                       # (n, F) |a ∩ V_f|
    obs = (Af >= tau_obs * np.maximum(size, 1)[:, None]) & (size[:, None] > 0)
    obs[np.arange(n), frame] = size > 0
    S = np.zeros((n, n), np.float32)
    D = np.zeros((n, n), np.float32)
    for f in range(F):
        rows = np.nonzero(frame == f)[0]
        o = obs[:, f].astype(np.float32)
        D += np.outer(o, o)
        if len(rows) == 0:
            continue
        inter = np.asarray((A @ A[rows].T).todense())          # (n, n_f) |a ∩ m|
        C = (inter >= tau_cov * np.maximum(Af[:, [f]], 1e-9)) & obs[:, [f]] & (inter > 0)
        Cf = C.astype(np.float32)
        S += ((Cf @ Cf.T) > 0).astype(np.float32)
    np.fill_diagonal(S, 0)
    np.fill_diagonal(D, 0)
    return S, D


def merge_history(S, D, min_obs: float = 1.0, floor: float = 0.0, never_merge=None):
    """Run the average-linkage merging to exhaustion (best rate first; cluster rate = sum S / sum D over member pairs; stops when no
    pair has >= min_obs co-observations and rate >= floor).  never_merge (n x n bool) = node cannot-link, kept as a cluster veto.
    Returns [(i, j, rate)] in merge order (cluster j merged into i; ids are node ids of the surviving member)."""
    n = S.shape[0]
    Sc, Dc = S.astype(np.float64).copy(), D.astype(np.float64).copy()
    veto = np.zeros((n, n), bool) if never_merge is None else np.asarray(never_merge, bool).copy()
    alive = np.ones(n, bool)
    hist = []
    while alive.sum() > 1:
        ok = alive[:, None] & alive[None, :] & (Dc >= min_obs) & ~veto
        np.fill_diagonal(ok, False)
        if not ok.any():
            break
        R = np.where(ok, Sc / np.maximum(Dc, 1e-9), -1.0)
        i, j = np.unravel_index(np.argmax(R), R.shape)
        if R[i, j] < floor:
            break
        rate = float(R[i, j])
        i, j = (i, j) if i < j else (j, i)
        Sc[i, :] += Sc[j, :]
        Sc[:, i] += Sc[:, j]
        Dc[i, :] += Dc[j, :]
        Dc[:, i] += Dc[:, j]
        veto[i, :] |= veto[j, :]
        veto[:, i] |= veto[:, j]
        Sc[i, i] = Dc[i, i] = 0
        alive[j] = False
        Sc[j, :] = Sc[:, j] = Dc[j, :] = Dc[:, j] = 0
        hist.append((int(i), int(j), rate))
    return hist


def cut_history(hist, n: int, thr: float):
    """Node -> cluster labels after applying the leading merges whose rate >= thr (stops at the first merge below thr)."""
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for i, j, r in hist:
        if r < thr:
            break
        parent[find(j)] = find(i)
    roots = {}
    return np.array([roots.setdefault(find(x), len(roots)) for x in range(n)])


def agglomerate(S, D, frame, thr: float = 0.5, k: int | None = None, min_obs: float = 1.0, min_frames: int = 2,
                never_merge=None, grid=None):
    """Node -> cluster labels.  thr mode (k None): cut the merge history at rate thr.  k mode: choose the highest cut (from `grid`, descending)
    whose number of substantial clusters (>= min_frames distinct frames) equals k, else the cut with the count closest to k
    (preferring more clusters; select_clusters then keeps the top k)."""
    n = S.shape[0]
    hist = merge_history(S, D, min_obs, 0.0, never_merge)
    if k is None:
        return cut_history(hist, n, thr)
    frame = np.asarray(frame)
    best = None
    for t in (grid if grid is not None else np.arange(0.95, 0.0, -0.05)):
        lab = cut_history(hist, n, float(t))
        act = sum(1 for c in np.unique(lab) if len(set(frame[lab == c].tolist())) >= min_frames)
        key = (abs(act - k), -(act >= k), -t)
        if best is None or key < best[0]:
            best = (key, lab)
        if act == k:
            break
    return best[1]


def select_clusters(lab, frame, size, k: int | None = None, min_frames: int = 2):
    """Cluster ids worth keeping, best first: >= min_frames distinct frames, ranked by (#frames, total points); top k if k given."""
    keep = []
    for c in np.unique(lab):
        m = lab == c
        nf = len(set(frame[m].tolist()))
        if nf >= min_frames:
            keep.append((nf, float(size[m].sum()), int(c)))
    keep.sort(reverse=True)
    out = [c for _, _, c in keep]
    return out[:k] if k is not None else out


def vote_points(A, node_cluster, frame, vis_w, n_clusters: int, min_nvotes: float = 2.0, min_share: float = 0.5):
    """Per-point decision. node_cluster[a] = column 0..n_clusters-1 or -1 (node unused).  vis_w[f] = (P,) float weights of the frame's
    visibility (0 = not visible).  Per frame a cluster votes once on a point covered by any of its nodes; visible uncovered = background.
    Returns (label 0..n_clusters with 0 = background (cluster c -> c+1), share)."""
    A = sparse.csr_matrix(A, dtype=np.float32)
    P = A.shape[1]
    votes = np.zeros((P, n_clusters), np.float32)
    tot = np.zeros(P, np.float32)
    node_cluster = np.asarray(node_cluster)
    for f, w in enumerate(vis_w):
        rows = np.nonzero((np.asarray(frame) == f) & (node_cluster >= 0))[0]
        tot += w
        if len(rows) == 0:
            continue
        G = sparse.csr_matrix((np.ones(len(rows), np.float32), (node_cluster[rows], np.arange(len(rows)))), shape=(n_clusters, len(rows)))
        cov = (G @ A[rows]).tocsr()
        cov.data = np.minimum(cov.data, 1.0)               # node weights (1 or SAM score) summed per cluster-frame, capped at 1
        votes += cov.T.toarray() * w[:, None]
    best = votes.argmax(1)
    top = votes[np.arange(P), best]
    share = np.where(tot > 0, top / np.maximum(tot, 1e-9), 0.0)
    ok = (tot >= min_nvotes) & (share >= min_share)
    return np.where(ok, best + 1, 0).astype(np.int32), share


def name_clusters(score_cn, names_cols, counts=None):
    """Hungarian naming with multiplicities.  score_cn (C, N) evidence of cluster c for oracle name n; counts[n] copies of each name
    (default 1).  Returns list of name or None per cluster (clusters beyond the total count stay None)."""
    C, N = score_cn.shape
    counts = [1] * N if counts is None else counts
    cols = [n for n in range(N) for _ in range(int(counts[n]))]
    if not cols or C == 0:
        return [None] * C
    M = score_cn[:, cols]
    r, c = linear_sum_assignment(-M)
    out = [None] * C
    for a, b in zip(r, c):
        if M[a, b] > 0:
            out[a] = names_cols[cols[b]]
    return out
