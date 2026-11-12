"""Opt-in scene-level partition of the hidden space of touching items (`run_meal --partition nearest`; default `columns` = per-item carving, untouched).

Today every item is carved alone: its candidate voxels are the columns under its own footprint up to its own visible top (volume.carve_item_volume),
and the owner filter (volume.make_owner) then drops survivors whose nearest food point of the whole cloud is another item's. Space under a
neighbour's column is never a candidate of this item, and a voxel the filter removes is counted by nobody unless it lies in the neighbour's footprint too.

Here, for every group of two or more items in contact (min 3D distance between their visible points <= CONTACT_M), ONE grid covers the union footprint:
columns from each item's support (table plane, local flat support or dish surface: per cell the support of the item that owns the visible top of the
column) up to the visible envelope (highest point of any item). Voxels no camera sees past survive (carve_survivors, same margin / min_votes as the
per-item carve: observed free space stays empty). Each survivor goes to the item whose visible lifted points are nearest in 3D (one KD-tree per item;
results/amodal_scene/README.md "rule c"). A voxel with no item within CUTOFF_M, or whose two nearest items are within TIE_M, takes the label of its
column's visible top (the per-item column rule). Every survivor has exactly one owner, so the item volumes sum to the pile.

Corrections (see results/error_budget/PARTITION.md): the derived shell model is applied per item on the OBSERVED boundary only (faces of the item's
voxels against voxels a camera carved; faces against another item's voxels, the cap and the support are not boundary). The hidden-volume `frac` term is
NOT applied to grouped items: it estimates the unobservable excess of a per-item hull, which the explicit hidden-space partition now accounts for.
Constants are stated, unfitted: contact 6 mm (4 fusion voxels), cut-off 80 mm (about the tallest item), tie 0.1 mm.
"""
from __future__ import annotations

import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

from .volume import (CARVE_MIN_VOTES, CARVE_VOTE_FRAC, M3_TO_CM3, Plane, _fill_nan_inside_footprint, _plan_occupancy, carve_interface,
                     carve_survivors, item_volume_result)

CONTACT_M = 0.006
CUTOFF_M = 0.08
TIE_M = 1e-4
VOX = 0.002


def contact_groups(pts: dict, tol: float = CONTACT_M) -> list[list[int]]:
    """Connected components (size >= 2, sorted ids) of the 'in contact' graph: some point of one item within `tol` of a point of the other."""
    ids = sorted(pts)
    trees = {i: cKDTree(pts[i]) for i in ids}
    parent = {i: i for i in ids}

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for a in ids:
        for b in ids:
            if a < b and find(a) != find(b) and np.isfinite(trees[b].query(pts[a], distance_upper_bound=tol)[0]).any():
                parent[find(a)] = find(b)
    comp: dict = {}
    for i in ids:
        comp.setdefault(find(i), []).append(i)
    return [sorted(c) for c in comp.values() if len(c) >= 2]


def partition_group(pts: dict, sup: dict, plane: Plane, views, margin: float, vox: float = VOX, cutoff: float = CUTOFF_M, outside=None,
                    min_votes: int | None = None) -> dict:
    """Partition the survivor pile of the items `pts` ({id: (n, 3) visible points above the item's support}) among them.

    sup: {id: float | callable}: the item's support height above `plane` (m), a number (flat) or a function of plan coordinates (`plane.project_2d`).
    Returns {"ids", "n_pile", "pile_ml", "items": {id: {n_vox, raw_ml, n_nearest, iface}}, "n_tie", "n_far", "X" (assigned voxel centres), "owner" (ids)}."""
    ids = sorted(pts)
    P = np.concatenate([pts[i] for i in ids])
    lab = np.concatenate([np.full(len(pts[i]), i) for i in ids])
    occ, uv0 = _plan_occupancy(P, plane, vox)
    ii, jj = np.nonzero(occ)
    uv, h = plane.project_2d(P), plane.height(P)
    c = np.floor((uv - uv0) / vox).astype(int)
    top = np.full(occ.shape, np.nan)
    np.fmax.at(top, (c[:, 0], c[:, 1]), h)
    top = _fill_nan_inside_footprint(top)
    top = np.where(np.isnan(top), np.nanmedian(top), top)
    order = np.argsort(h, kind="stable")                      # highest point of a cell writes last
    toplab = np.zeros(occ.shape, int)
    toplab[c[order, 0], c[order, 1]] = lab[order]
    near = ndi.distance_transform_edt(toplab == 0, return_distances=False, return_indices=True)
    toplab = toplab[near[0], near[1]]
    a, b = uv0[0] + (ii + 0.5) * vox, uv0[1] + (jj + 0.5) * vox
    collab = toplab[ii, jj]
    s = np.zeros(len(ii))
    for i in ids:
        m = collab == i
        if m.any():
            s[m] = np.asarray(sup[i](np.stack([a[m], b[m]], 1)), float) if callable(sup[i]) else float(sup[i])
    top_rel = top[ii, jj] - s
    nh = max(int(np.ceil(top_rel.max() / vox)), 1)
    hs = (np.arange(nh) + 0.5) * vox
    cand = hs[None, :] <= top_rel[:, None]
    u, v = plane.basis()
    X = (a[:, None, None] * u + b[:, None, None] * v + (hs[None, :, None] + s[:, None, None] - plane.d) * plane.normal)[cand]
    rows = np.nonzero(cand)[0]
    mv = max(CARVE_MIN_VOTES if min_votes is None else min_votes, int(np.ceil(CARVE_VOTE_FRAC * len(views))))
    keep = carve_survivors(X, views, margin=margin, min_votes=mv, outside=outside)
    XS = X[keep]
    D = np.stack([cKDTree(pts[i]).query(XS)[0] for i in ids], 1)
    k = np.argmin(D, 1)
    d1 = D[np.arange(len(XS)), k]
    d2 = np.partition(D, 1, axis=1)[:, 1]
    ok = (d1 <= cutoff) & (d2 - d1 > TIE_M)
    own_s = np.where(ok, np.asarray(ids)[k], collab[rows[keep]])
    own = np.zeros(len(X), int)
    own[keep] = own_s
    plane_s = Plane(plane.normal, plane.d - float(np.median(s)))     # interface positions: grid heights are support-relative
    out = {}
    for i in ids:
        ki = own == i
        out[i] = {"n_vox": int(ki.sum()), "raw_ml": float(ki.sum() * vox ** 3 * M3_TO_CM3), "n_nearest": int((own_s[ok] == i).sum()),
                  "iface": carve_interface(ki, keep, cand, occ.shape, ii, jj, nh, uv0, plane_s, vox) if ki.any() else None}
    return {"ids": ids, "n_pile": int(keep.sum()), "pile_ml": float(keep.sum() * vox ** 3 * M3_TO_CM3), "items": out, "min_votes": mv,
            "n_tie": int(((d1 <= cutoff) & (d2 - d1 <= TIE_M)).sum()), "n_far": int((d1 > cutoff).sum()), "n_nearest": int(ok.sum()),
            "X": XS, "owner": own_s, "X_all": X, "own_all": own, "keep": keep}


def apply_nearest(items: list, pinfo: list, plane: Plane, views, margin: float, shell, outside=None) -> dict:
    """Re-value the items in contact groups in place; returns the reg_info record.

    pinfo: [(item id, visible points above its support, ref for item_volume_result, support height)] of the items in `items`.
    shell(raw_ml, iface, min_votes) -> shell-corrected ml (the same correction `run_meal.carved` applies, without the hidden-volume term).
    Each changed item keeps its per-item value as `volume_columns_ml` and gets a `partition` record; items in no group are not touched."""
    by_id = {it["id"]: it for it in items}
    pm = {p[0]: p for p in pinfo if p[0] in by_id}
    groups = contact_groups({i: p[1] for i, p in pm.items()}) if len(pm) >= 2 else []
    rec = {"mode": "nearest", "groups": []}
    for g in groups:
        r = partition_group({i: pm[i][1] for i in g}, {i: pm[i][3] for i in g}, plane, views, margin, outside=outside)
        for i in g:
            it, e = by_id[i], r["items"][i]
            ml = float(shell(e["raw_ml"], e["iface"], r["min_votes"])) if e["raw_ml"] > 0 else 0.0
            it["volume_columns_ml"] = it["volume_ml"]
            it.update(item_volume_result(it["volume_envelope_ml"], pm[i][1], pm[i][2], it["name"], it["kind"], carved_ml=ml))
            it["partition"] = {"group": g, "raw_ml": e["raw_ml"], "n_nearest": e["n_nearest"], "n_vox": e["n_vox"]}
        rec["groups"].append({"ids": g, "pile_ml": r["pile_ml"], "n_pile": r["n_pile"], "n_tie": r["n_tie"], "n_far": r["n_far"]})
    return rec
