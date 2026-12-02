"""Toy tests for the mask-graph consensus clustering (eval.segmethods.mview_core)."""
import numpy as np
from scipy import sparse

from eval.segmethods import mview_core as C


def toy(seed=0, F=8, P=600, merged_frame=3, oversplit=(1, 5), noise=0.05):
    rng = np.random.default_rng(seed)
    obj = np.repeat([0, 1], P // 2)
    rows, frame, V = [], [], np.zeros((F, P), bool)
    for f in range(F):
        V[f] = rng.random(P) < 0.75
        parts = []
        if f == merged_frame:
            parts = [np.ones(P, bool)]                    # one mask over both touching objects
        else:
            for o in (0, 1):
                m = obj == o
                if f in oversplit and o == 0:
                    half = np.zeros(P, bool)
                    half[np.nonzero(m)[0][: P // 4]] = True
                    parts += [half, m & ~half]            # over-split
                else:
                    parts.append(m)
        for m in parts:
            m = m.copy()
            flip = rng.random(P) < noise
            m ^= flip & (rng.random(P) < 0.5)
            rows.append(m & V[f])
            frame.append(f)
    return sparse.csr_matrix(np.array(rows)), sparse.csr_matrix(V), np.array(frame), obj


def purity(lab, A, obj, keep=None):
    """Worst cluster's fraction of nodes whose majority object is the cluster's majority object (noise flips make point unions impure)."""
    A = A.toarray()
    node_obj = np.array([int(obj[r].mean() > 0.5) for r in A])
    out = []
    for c in (np.unique(lab) if keep is None else keep):
        o = node_obj[lab == c]
        out.append(max(o.mean(), 1 - o.mean()))
    return min(out)


def test_two_objects_two_clusters_threshold():
    A, V, frame, obj = toy()
    S, D = C.consensus_matrices(A, V, frame)
    lab = C.agglomerate(S, D, frame, thr=0.6)
    size = np.asarray(A.sum(1)).ravel()
    keep = C.select_clusters(lab, frame, size, min_frames=3)
    assert len(keep) == 2
    assert purity(lab, A, obj, keep) > 0.9


def test_fixed_k_gives_exactly_k():
    A, V, frame, obj = toy(seed=1)
    S, D = C.consensus_matrices(A, V, frame)
    lab = C.agglomerate(S, D, frame, k=2)
    keep = C.select_clusters(lab, frame, np.asarray(A.sum(1)).ravel(), k=2)
    assert len(keep) == 2
    assert purity(lab, A, obj, keep) > 0.9


def test_vote_and_naming():
    A, V, frame, obj = toy(seed=2)
    S, D = C.consensus_matrices(A, V, frame)
    lab = C.agglomerate(S, D, frame, thr=0.6)
    keep = C.select_clusters(lab, frame, np.asarray(A.sum(1)).ravel(), k=2, min_frames=3)
    nc = np.array([keep.index(c) if c in keep else -1 for c in lab])
    vw = [V[f].toarray().ravel().astype(np.float32) for f in range(8)]
    pl, _ = C.vote_points(A, nc, frame, vw, 2, min_nvotes=2)
    for c in (1, 2):
        sel = pl == c
        assert max((obj[sel] == 0).mean(), (obj[sel] == 1).mean()) > 0.9
    assert (pl > 0).mean() > 0.9
    # naming with multiplicities: two 'rice' (cols dup) and one 'egg' for three clusters
    sc = np.array([[0.9, 0.1], [0.8, 0.2], [0.1, 0.9]])
    assert C.name_clusters(sc, ["rice", "egg"], [2, 1]) == ["rice", "rice", "egg"]
