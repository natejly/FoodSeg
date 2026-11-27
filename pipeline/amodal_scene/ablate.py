"""Mechanical decomposition of the item-volume error of the scene composition with GT shapes at GT pose (rule b, GT claims).

Per item i (known GT mesh): GT voxels G_i (exact mesh inclusion on the grid); error = V_i / GT_i - 1 with V_i the voxels assigned to i.
  voxelisation  |G_i| vs gt_ml (pitch / fill effect)
  FN (GT voxels missing from V_i), by first cause in the order: outside the column footprint, above the visible top envelope, below the dish support,
      carved away by the views, in S but assigned to another item (partition)
  FP (voxels in V_i that are not GT_i): GT-empty voxels at distance <= 1 / <= 3 / > 3 voxels from any GT item, and voxels of another GT item (partition)
Voxels whose nearest visible item has no GT mesh (leaves) are ignored. All in mL.
"""
from __future__ import annotations

import numpy as np
from scipy import ndimage as ndi

from .compose import _owner_from_claims, partition


def gt_grid_owner(sc, gt_claims):
    nA, nB, nH = sc.g.shape
    I = np.stack(np.meshgrid(np.arange(nA), np.arange(nB), np.arange(nH), indexing="ij"), -1).reshape(-1, 3)
    X = sc.g.to_world(sc.plane, I[:, 0], I[:, 1], I[:, 2])
    og, _ = _owner_from_claims(gt_claims, X, 0.0)
    return og.reshape(nA, nB, nH)


def set_gt_envelope(sc, og3):
    """Visible envelope from GT geometry: footprint, top height and top label of the union of the GT items (replaces the fused-depth envelope)."""
    nH = og3.shape[2]
    h = (np.arange(nH) + .5) * sc.vox
    occ = og3 > 0
    foot = occ.any(2)
    k = np.where(occ, np.arange(nH)[None, None, :], -1).max(2)
    sc.top = np.where(foot, h[np.clip(k, 0, nH - 1)], -np.inf)
    sc.toplab = np.where(foot, np.take_along_axis(og3, np.clip(k, 0, nH - 1)[:, :, None], 2)[:, :, 0], 0)
    sc.foot = foot


def terms(sc, gt_claims, og3, ids, skin=0.004):
    out = partition(sc, gt_claims, gt_claims, skin=skin, fallback="c", keep_own=True)
    ia, ib, ih = out["_idx"]
    nA, nB, nH = sc.g.shape
    own3 = np.zeros(sc.g.shape, np.int32)
    own3[ia, ib, ih] = out["_own"]["b"]
    keep3 = np.ones(sc.g.shape, bool)                      # drop voxels whose nearest item has no GT mesh
    cown = np.zeros(sc.g.shape, np.int32)
    cown[ia, ib, ih] = out["_own"]["c"]
    keep3[ia, ib, ih] = np.isin(out["_own"]["c"], list(gt_claims))
    dist = ndi.distance_transform_edt(og3 == 0).astype(np.float32)
    hc = ((np.arange(nH) + .5) * sc.vox)[None, None, :]
    foot, top, sup, surv, S = sc.foot[:, :, None], sc.top[:, :, None], sc.sup_h[:, :, None], sc.surv, sc.S
    v = sc.vox ** 3 * 1e6
    rows = {}
    for i in ids:
        G = og3 == i
        miss = G & ~S
        c_foot = miss & ~foot
        c_top = miss & foot & (hc > top)
        c_sup = miss & foot & (hc <= top) & (hc < sup)
        c_carve = miss & foot & (hc <= top) & (hc >= sup) & ~surv
        inS_other = G & S & (own3 != i)
        A = (own3 == i) & keep3
        fp0 = A & (og3 == 0)
        rows[i] = dict(nG=float(G.sum() * v), V=float(A.sum() * v),
                       fn_footprint=float(c_foot.sum() * v), fn_above_top=float(c_top.sum() * v), fn_below_support=float(c_sup.sum() * v),
                       fn_carved=float(c_carve.sum() * v), fn_partition=float(inS_other.sum() * v),
                       fp_d1=float((fp0 & (dist <= 1)).sum() * v), fp_d3=float((fp0 & (dist > 1) & (dist <= 3)).sum() * v),
                       fp_far=float((fp0 & (dist > 3)).sum() * v), fp_partition=float((A & (og3 > 0) & (og3 != i)).sum() * v))
    return rows, out
