"""Partition of the scene food budget S among items, three rules, plus the explicit 3D interface between touching items and the ownership confusion
against ground truth.

rule a  vertical columns: every voxel of S takes the label of the visible top surface of its column (what carving with an owner filter does today)
rule b  completed-shape claim: voxel -> item whose registered complete shape contains it (deepest signed distance wins a contest); a skin of `skin` m under
        the visible top surface keeps its visible owner; unclaimed voxels fall back to rule `fallback` ('c' or 'a' or 'void')
rule c  3D nearest visible labelled point (the interface continues the visible boundary: Voronoi of the observed surfaces), no shape model
"""
from __future__ import annotations

import numpy as np


class Claim:
    """Signed distance (m, < 0 inside) of one item's complete shape, evaluated only inside a bounding sphere (inf outside)."""

    def __init__(self, fn, centre, radius):
        self.fn, self.c, self.r = fn, np.asarray(centre, float), float(radius)

    def sd(self, X):
        out = np.full(len(X), np.inf, np.float32)
        m = np.linalg.norm(X - self.c, axis=1) < self.r
        if m.any():
            out[m] = self.fn(X[m])
        return out


def _owner_from_claims(claims: dict, X, tol=0.0):
    ids = list(claims)
    if not ids:
        return np.zeros(len(X), int), np.zeros(len(X), np.int16)
    D = np.stack([claims[i].sd(X) for i in ids], 1)
    inside = D <= tol
    k = np.argmin(D, 1)
    return np.where(inside.any(1), np.array(ids)[k], 0), inside.sum(1).astype(np.int16)


def interfaces(scene, ia, ib, ih, own) -> dict:
    """{ 'i-j': area_cm2 } of faces between voxels of S with different positive owners."""
    A = np.zeros(scene.g.shape, np.int32)
    A[ia, ib, ih] = own
    out: dict = {}
    for ax in range(3):
        a = np.moveaxis(A, ax, 0)
        x, y = a[:-1], a[1:]
        m = (x > 0) & (y > 0) & (x != y)
        for p, q in zip(x[m], y[m]):
            k = f"{min(p, q)}-{max(p, q)}"
            out[k] = out.get(k, 0) + 1
    f = (scene.vox * 100) ** 2
    return {k: v * f for k, v in out.items()}


def partition(scene, claims: dict, gt_claims: dict | None = None, skin: float = 0.004, fallback: str = "c", claim_tol: float = 0.0,
              extra: dict | None = None, keep_own: bool = False) -> dict:
    """`extra`: {rule name: owner array aligned with scene.S_voxels()} (e.g. the learned separator 's'); scored exactly like a / b / c."""
    ia, ib, ih, X = scene.S_voxels()
    vox = scene.vox
    h = (ih + .5) * vox
    top = scene.top[ia, ib]
    own = {"a": scene.toplab[ia, ib].astype(int)}
    _, nn = scene.tree.query(X)
    own["c"] = scene.L_all[nn]
    ob, nclaim = _owner_from_claims(claims, X, claim_tol)
    fb = {"c": own["c"], "a": own["a"], "void": np.zeros(len(X), int)}[fallback]
    skinm = (top - h) <= skin
    b = np.where(ob > 0, ob, fb)
    own["b"] = np.where(skinm & (own["a"] > 0), own["a"], b)
    own.update(extra or {})
    ids = sorted(int(i["id"]) for i in scene.items)
    vol = {r: {i: float((o == i).sum() * vox ** 3 * 1e6) for i in ids} for r, o in own.items()}
    unclaimed = float(((ob == 0) & ~skinm).sum() / max(len(X), 1))
    multi = float(((nclaim > 1) & ~skinm).sum() / max(len(X), 1))
    out = dict(n_S=int(len(X)), S_ml=float(len(X) * vox ** 3 * 1e6), vol=vol, unclaimed_frac=unclaimed, multi_frac=multi,
               claim_ml={i: float((ob == i).sum() * vox ** 3 * 1e6) for i in claims}, void_ml=float((own["b"] == 0).sum() * vox ** 3 * 1e6),
               iface={r: interfaces(scene, ia, ib, ih, o) for r, o in own.items()})
    if keep_own:
        out["_own"], out["_idx"] = own, (ia, ib, ih)
    # mesh volume of each complete shape that lies outside the budget (known empty / unreachable), a registration / shape consistency number
    if gt_claims is not None:
        og, ng = _owner_from_claims(gt_claims, X, 0.0)
        gids = sorted(gt_claims)
        conf = {}
        for r, o in own.items():
            m = {}
            for i in ids:
                sel = o == i
                if sel.any():
                    u, c = np.unique(og[sel], return_counts=True)
                    m[i] = {int(a): float(n * vox ** 3 * 1e6) for a, n in zip(u, c)}
            conf[r] = m
        out["conf"] = conf
        out["gt_in_S_ml"] = {i: float((og == i).sum() * vox ** 3 * 1e6) for i in gids}
        out["gt_none_ml"] = float((og == 0).sum() * vox ** 3 * 1e6)
    return out
