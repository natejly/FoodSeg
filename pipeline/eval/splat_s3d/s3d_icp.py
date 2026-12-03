"""VERBATIM copy of `umeyama` and `icp` of pipeline/eval/sam3d_real/analyze_real.py at git 28a5d322^ (rigid ICP of a SAM 3D mesh onto the observed item points; scale fixed)."""
import numpy as np
from scipy.spatial import cKDTree


def umeyama(src, dst, with_scale=True):
    ms, md = src.mean(0), dst.mean(0)
    S, D = src - ms, dst - md
    U, sig, Vt = np.linalg.svd(D.T @ S / len(src))
    dd = np.ones(3); dd[-1] = np.sign(np.linalg.det(U) * np.linalg.det(Vt))
    R = U @ np.diag(dd) @ Vt
    s = (sig * dd).sum() / S.var(0).sum() if with_scale else 1.0
    return s, R, md - s * R @ ms


def icp(Q, N, P, n, d, iters=60, trim=0.85):
    """RIGID ICP (scale fixed; free-scale ICP against the visible-only surface collapses). Q mesh samples (world), P item points."""
    s_tot, R_tot, t_tot = 1.0, np.eye(3), np.zeros(3)
    tp = cKDTree(P)
    for _ in range(iters):
        Qc = s_tot * Q @ R_tot.T + t_tot
        tq = cKDTree(Qc)
        dj, j = tq.query(P)                              # data -> model
        k = dj <= np.quantile(dj, trim)
        src1, dst1 = Q[j[k]], P[k]
        h = Qc @ n + d
        up = h > 0.006                                    # mesh part above the table
        di, i = tp.query(Qc[up])                          # model -> data (observed side only)
        k2 = di <= np.quantile(di, trim)
        src2, dst2 = Q[up][k2], P[i[k2]]
        s, R, t = umeyama(np.vstack([src1, src2]), np.vstack([dst1, dst2]), with_scale=False)
        s_tot, R_tot, t_tot = s, R, t
    Qc = s_tot * Q @ R_tot.T + t_tot
    return s_tot, R_tot, t_tot, float(np.median(cKDTree(Qc).query(P)[0]))
