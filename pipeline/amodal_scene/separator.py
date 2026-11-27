"""Learned separator: per-voxel owner of the hidden part of the pile, from visible geometry only (no SAM 3D, no GT at inference).

For every voxel of the scene budget S (amodal_scene.scene) and each of its K nearest visible items (candidates), features of the pair:
distance to the item's observed surface, signed height relative to the nearest observed point, depth below the item's own visible top in this column
(NaN if the item is not on top of / absent from the column), plan distance to the item's visible footprint, whether it owns the column top, kinds,
item size, plus voxel context (depth below the column top, height above the dish support, distance ranks).  Labels (training only): the GT mesh that
contains the voxel (GT per-voxel ownership from the scene's own meshes); `void` = in S but inside no known item.
Two gradient-boosted models: owner-of-candidate (trained on non-void voxels) and void.  Inference: argmax over candidates unless p_void > 0.5.
"""
from __future__ import annotations

import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

K = 4
KINDS = ("single", "pieces", "pile", "leaf", "topping", "puree", "liquid", "solid")
FEATS = ["rank", "d", "d_minus_dmin", "dz", "is_top", "depth_own_top", "dxy", "item_hmax", "item_area_cm2", "item_nobs", "kind_c", "kind_top", "is_top_kind_same",
         "depth_top", "h_sup", "dmin", "d2", "n_lab", "h_over_top_own"]


def _kind_code(k):
    return KINDS.index(k) if k in KINDS else len(KINDS)


def voxel_candidates(scene, known: set | None = None):
    """-> dict(rows (M, len(FEATS)), vox (M,) voxel index, cand (M,) label, ia, ib, ih, X, nS, dmin)"""
    ia, ib, ih, X = scene.S_voxels()
    vox = scene.vox
    h = (ih + .5) * vox
    labs = sorted(set(scene.L_all.tolist()))
    kinds = {int(i["id"]): _kind_code(i.get("kind")) for i in scene.items}
    n = len(X)
    D = np.full((n, len(labs)), np.inf, np.float32)
    DZ = np.zeros((n, len(labs)), np.float32)
    tops, dxys, areas, hmax, nobs = {}, {}, {}, {}, {}
    nA, nB = scene.top.shape
    u, v = scene.plane.basis()
    for k, l in enumerate(labs):
        P = scene.P_all[scene.L_all == l]
        d, j = cKDTree(P).query(X)
        D[:, k] = d
        DZ[:, k] = (scene.plane.height(X) - scene.plane.height(P[j])).astype(np.float32)
        ab = np.stack([P @ u, P @ v], 1)
        ij = np.clip(np.floor((ab - [scene.g.a0, scene.g.b0]) / vox).astype(int), 0, [nA - 1, nB - 1])
        t = np.full((nA, nB), np.nan)
        hh = scene.plane.height(P)
        tm = np.full((nA, nB), -np.inf)
        np.maximum.at(tm, (ij[:, 0], ij[:, 1]), hh)
        t = np.where(np.isfinite(tm), tm, np.nan)
        tops[l] = t
        dxys[l] = ndi.distance_transform_edt(~np.isfinite(tm)).astype(np.float32) * vox
        areas[l] = float(np.isfinite(tm).sum() * (vox * 100) ** 2)
        hmax[l] = float(hh.max())
        nobs[l] = len(P)
    order = np.argsort(D, 1)[:, :K]
    dmin = D[np.arange(n), order[:, 0]]
    d2 = D[np.arange(n), order[:, 1]] if len(labs) > 1 else np.full(n, 0.1, np.float32)
    top = scene.top[ia, ib]
    toplab = scene.toplab[ia, ib]
    rows, vidx, cand = [], [], []
    for r in range(min(K, len(labs))):
        k = order[:, r]
        lab_r = np.array(labs)[k]
        d = D[np.arange(n), k]
        own_top = np.full(n, np.nan, np.float32)
        dxy = np.zeros(n, np.float32)
        for l in set(lab_r.tolist()):
            m = lab_r == l
            own_top[m] = tops[l][ia[m], ib[m]]
            dxy[m] = dxys[l][ia[m], ib[m]]
        f = np.stack([np.full(n, r), d, d - dmin, DZ[np.arange(n), k], (toplab == lab_r), own_top - h, dxy,
                      np.array([hmax[l] for l in lab_r]), np.array([areas[l] for l in lab_r]), np.array([nobs[l] for l in lab_r]),
                      np.array([kinds.get(int(l), 8) for l in lab_r]), np.array([kinds.get(int(l), 8) for l in toplab]),
                      (np.array([kinds.get(int(l), 8) for l in lab_r]) == np.array([kinds.get(int(l), 8) for l in toplab])),
                      top - h, h - scene.sup_h[ia, ib], dmin, d2, np.full(n, len(labs)), own_top - h], 1).astype(np.float32)
        rows.append(f)
        vidx.append(np.arange(n))
        cand.append(lab_r)
    return dict(rows=np.concatenate(rows), vox=np.concatenate(vidx), cand=np.concatenate(cand), ia=ia, ib=ib, ih=ih, X=X, n=n, dmin=dmin, d2=d2,
                toplab=toplab, nlab=len(labs), voxfeat=np.stack([top - h, h - scene.sup_h[ia, ib], dmin, d2], 1).astype(np.float32))


def gt_owner(cands: dict, gt_claims: dict):
    from .compose import _owner_from_claims
    og, _ = _owner_from_claims(gt_claims, cands["X"], 0.0)
    return og


def build_training(scene, gt_claims: dict, known: set, nmax: int = 4000):
    """-> (X_owner, y_owner, X_void, y_void) rows for one scene; voxels whose nearest item (by distance) is not a known GT item are dropped."""
    C = voxel_candidates(scene)
    og = gt_owner(C, gt_claims)
    n = C["n"]
    # keep voxels whose GT owner is known (a claim exists) or are void AND whose nearest item is known
    near = C["cand"][C["rows"][:, 0] == 0]
    keep = np.array([(o in known) if o > 0 else (c in known) for o, c in zip(og, near)])
    sub = np.zeros(n, bool)
    sub[np.random.default_rng(0).choice(n, min(n, nmax), replace=False)] = True      # random voxel subsample (rows of a scene are 100 k+)
    keep = keep & sub
    row_keep = keep[C["vox"]]
    y = (C["cand"] == og[C["vox"]]).astype(np.int8)
    nv = og > 0
    Xo = C["rows"][row_keep & nv[C["vox"]]]
    yo = y[row_keep & nv[C["vox"]]]
    vf = C["rows"][C["rows"][:, 0] == 0]          # one row per voxel: rank-0 candidate features
    Xv, yv = vf[keep], (og[keep] == 0).astype(np.int8)
    return Xo, yo, Xv, yv


def predict_owner(models, scene):
    """-> own (n,) labels aligned with scene.S_voxels() order (0 = void)."""
    mo, mv = models
    C = voxel_candidates(scene)
    p = mo.predict_proba(C["rows"])[:, 1]
    n = C["n"]
    best = np.full(n, -1.0)
    own = np.zeros(n, int)
    for r in np.unique(C["rows"][:, 0]):
        m = C["rows"][:, 0] == r
        v = C["vox"][m]
        better = p[m] > best[v]
        best[v[better]] = p[m][better]
        own[v[better]] = C["cand"][m][better]
    pv = mv.predict_proba(C["rows"][C["rows"][:, 0] == 0])[:, 1]
    own = np.where(pv > 0.5, 0, own)
    return own


def fit(Xo, yo, Xv, yv, seed=0):
    from sklearn.ensemble import HistGradientBoostingClassifier as H
    mo = H(max_iter=200, learning_rate=0.1, max_leaf_nodes=31, random_state=seed).fit(Xo, yo)
    mv = H(max_iter=150, learning_rate=0.1, max_leaf_nodes=31, random_state=seed).fit(Xv, yv)
    return mo, mv
