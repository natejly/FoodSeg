"""Opt-in scene-level partition of the hidden space of touching items (`run_meal --partition nearest`; default `columns` = per-item carving, untouched).

Today every item is carved alone: its candidate voxels are the columns under its own footprint up to its own visible top (volume.carve_item_volume),
and the owner filter (volume.make_owner) then drops survivors whose nearest food point of the whole cloud is another item's. Space under a
neighbour's column is never a candidate of this item, and a voxel the filter removes is counted by nobody unless it lies in the neighbour's footprint too.

Pile rule (v2): a group is a connected component of PILE edges, not of mere contact. Two items form an edge when their visible points are within CONTACT_M (6 mm)
AND the visible surfaces of both occupy at least OVERLAP_MIN_CELLS (40) common 2 mm plan cells (1.6 cm2): an overhang, a steep flank or one item lying over
the other puts visible points of both in the same plan cells; items side by side meet along a seam of a few cells and stay on the per-item path with their
hidden-volume term (real scan 20261017_212836, kiwi / sweet potato: 11 cells; v1 grouped them and made both worse). 40 cells was set on synth v3 (dev) only.

Here, for every group of two or more items in a pile, ONE grid covers the union footprint:
columns from each item's support (table plane, local flat support or dish surface: per cell the support of the item that owns the visible top of the
column) up to the visible envelope (highest point of any item). Voxels no camera sees past survive (carve_survivors, same margin / min_votes as the
per-item carve: observed free space stays empty). Each survivor goes to the item whose visible lifted points are nearest in 3D (one KD-tree per item;
results/amodal_scene/README.md "rule c"). A voxel with no item within CUTOFF_M, or whose two nearest items are within TIE_M, takes the label of its
column's visible top (the per-item column rule). Every survivor has exactly one owner, so the item volumes sum to the pile.

Corrections (see results/error_budget/PARTITION.md): the derived shell model is applied per item on the OBSERVED boundary only (faces of the item's
voxels against voxels a camera carved; faces against another item's voxels, the cap and the support are not boundary). The hidden-volume `frac` term IS
applied to a grouped item, as the item's per-item fraction (hidden_ml / carve_model_ml) times the share of its voxels lying in its own columns (v1 dropped
it; v3 dev: dropping it left a +10 % signed bias on grouped items). Constants: contact 6 mm (4 fusion voxels), cut-off 80 mm (about the tallest item),
tie 0.1 mm (stated, unfitted); overlap 40 cells (v3 dev).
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
OVERLAP_MIN_CELLS = 40  # pile edge: >= 40 plan cells (2 mm; 1.6 cm2) holding visible points of both touching items (set on v3 dev, results/error_budget/PARTITION.md section 9)


def plan_overlap(pa: np.ndarray, pb: np.ndarray, plane: Plane, vox: float = VOX) -> tuple[int, int]:
    """Plan-view overlap of two items' visible surfaces: (cells (vox) holding visible points of both, cell count of the smaller item). Side-by-side items
    meet along a seam (a few cells); an item over / against the flank of another has visible points of both in the same plan cells (overhang, steep flank, a
    cover lying on the other's visible top seen from the side)."""
    ua, ub = plane.project_2d(pa), plane.project_2d(pb)
    o = np.minimum(ua.min(0), ub.min(0))
    ka = {tuple(c) for c in np.floor((ua - o) / vox).astype(int)}
    kb = {tuple(c) for c in np.floor((ub - o) / vox).astype(int)}
    return len(ka & kb), min(len(ka), len(kb))


def contact_pairs(pts: dict, plane: Plane | None = None, tol: float = CONTACT_M) -> list[dict]:
    """Every pair of items in contact (some point of one within `tol` of a point of the other): {a, b, overlap_cells, overlap_frac} (plan overlap, None without `plane`)."""
    ids = sorted(pts)
    trees = {i: cKDTree(pts[i]) for i in ids}
    out = []
    for a in ids:
        for b in ids:
            if a < b and np.isfinite(trees[b].query(pts[a], distance_upper_bound=tol)[0]).any():
                n, m = (None, None) if plane is None else plan_overlap(pts[a], pts[b], plane)
                out.append({"a": a, "b": b, "overlap_cells": n, "overlap_frac": None if n is None else n / max(m, 1)})
    return out


def contact_groups(pts: dict, tol: float = CONTACT_M, plane: Plane | None = None, overlap_min: int = 0) -> list[list[int]]:
    """Connected components (size >= 2, sorted ids) of the pile graph: items in contact (see contact_pairs) sharing >= `overlap_min` plan cells
    (0 = contact alone, the first version of the mode)."""
    parent = {i: i for i in pts}

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for e in contact_pairs(pts, plane if overlap_min > 0 else None, tol):
        if overlap_min <= 0 or e["overlap_cells"] >= overlap_min:
            parent[find(e["a"])] = find(e["b"])
    comp: dict = {}
    for i in sorted(pts):
        comp.setdefault(find(i), []).append(i)
    return [sorted(c) for c in comp.values() if len(c) >= 2]


def pair_stats(pts: dict, sup: dict, plane: Plane, vox: float = VOX, tol: float = CONTACT_M) -> dict:
    """Dev diagnostics per touching pair (a < b): plan-view overlap of the two visible surfaces (cells holding points of both, and of both after a one-cell dilation),
    the median height difference there, the contact points' heights above their own support, and each item's low / high visible height (above its support)."""
    ids = sorted(pts)
    H, cells = {}, {}
    P = np.concatenate([pts[i] for i in ids])
    _, uv0 = _plan_occupancy(P, plane, vox)
    for i in ids:
        uv = plane.project_2d(pts[i])
        s = np.asarray(sup[i](uv), float) if callable(sup[i]) else float(sup[i])
        H[i] = plane.height(pts[i]) - s
        cells[i] = np.floor((uv - uv0) / vox).astype(int)
    out = {"items": {i: {"h_p2": float(np.percentile(H[i], 2)), "h_p50": float(np.median(H[i])), "h_p98": float(np.percentile(H[i], 98))} for i in ids}, "pairs": []}
    sh = max(max(c.max(0)) for c in cells.values()) + 3
    for a in ids:
        for b in ids:
            if a >= b:
                continue
            da, ia = cKDTree(pts[b]).query(pts[a], distance_upper_bound=tol)
            m = np.isfinite(da)
            if not m.any():
                continue
            ib = np.unique(ia[m])
            ha = H[a][m]
            hb = H[b][ib]
            ga = {}                                                   # cell -> max height, per item
            for k in (a, b):
                g = np.full((sh, sh), np.nan)
                np.fmax.at(g, (cells[k][:, 0] + 1, cells[k][:, 1] + 1), H[k])
                ga[k] = g
            oa, ob = ~np.isnan(ga[a]), ~np.isnan(ga[b])
            both = oa & ob
            ndil = int((ndi.binary_dilation(oa) & ndi.binary_dilation(ob)).sum())
            out["pairs"].append({"a": a, "b": b, "n_contact_a": int(m.sum()), "n_contact_b": int(len(ib)), "dmin": float(da[m].min()),
                                 "ha_contact_med": float(np.median(ha)), "hb_contact_med": float(np.median(hb)),
                                 "ha_contact_min": float(ha.min()), "hb_contact_min": float(hb.min()),
                                 "ov_cells": int(both.sum()), "ov_cells_dil": ndil, "n_cells_a": int(oa.sum()), "n_cells_b": int(ob.sum()),
                                 "ov_dh_med": float(np.median(np.abs(ga[a][both] - ga[b][both]))) if both.any() else None})
    return out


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
    occ_raw = np.zeros(occ.shape, bool)
    occ_raw[c[:, 0], c[:, 1]] = True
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
    gap = ~occ_raw[ii, jj]                                           # columns that exist only through the closing / hole fill (no point of any item)
    col_all = np.zeros(len(X), int)
    col_all[:] = collab[rows]
    for i in ids:
        ki = own == i
        out[i] = {"n_vox": int(ki.sum()), "raw_ml": float(ki.sum() * vox ** 3 * M3_TO_CM3), "n_nearest": int((own_s[ok] == i).sum()),
                  "n_own_col": int((ki & (col_all == i)).sum()), "n_gap": int((ki & gap[rows]).sum()),
                  "iface": carve_interface(ki, keep, cand, occ.shape, ii, jj, nh, uv0, plane_s, vox) if ki.any() else None}
    return {"ids": ids, "n_pile": int(keep.sum()), "pile_ml": float(keep.sum() * vox ** 3 * M3_TO_CM3), "items": out, "min_votes": mv,
            "n_tie": int(((d1 <= cutoff) & (d2 - d1 <= TIE_M)).sum()), "n_far": int((d1 > cutoff).sum()), "n_nearest": int(ok.sum()),
            "X": XS, "owner": own_s, "X_all": X, "own_all": own, "keep": keep}


def apply_nearest(items: list, pinfo: list, plane: Plane, views, margin: float, shell, outside=None, diag: list | None = None,
                  overlap_min: int = OVERLAP_MIN_CELLS) -> dict:
    """Re-value the items in contact groups in place; returns the reg_info record.

    pinfo: [(item id, visible points above its support, ref for item_volume_result, support height)] of the items in `items`.
    shell(raw_ml, iface, min_votes) -> shell-corrected ml (the same correction `run_meal.carved` applies, without the hidden-volume term).
    diag: the per-item carve diagnostics of `run_meal.carved` (same order as `items`): carve_model_ml / hidden_ml give the hidden-volume fraction of the item.
    Groups are the connected components of the PILE graph (touching items whose visible surfaces share >= `overlap_min` plan cells); touching items that only
    lie side by side stay on the per-item path with their hidden-volume term. For a grouped item the hidden-volume fraction (hidden_ml / carve_model_ml of the
    per-item value) is applied to the share of its voxels in its own columns (not to the voxels it took from under a neighbour).
    Each changed item keeps its per-item value as `volume_columns_ml` and gets a `partition` record; items in no group are not touched."""
    by_id = {it["id"]: it for it in items}
    pm = {p[0]: p for p in pinfo if p[0] in by_id}
    pts = {i: p[1] for i, p in pm.items()}
    pairs = contact_pairs(pts, plane) if len(pm) >= 2 else []
    parent = {i: i for i in pts}

    def find(i):
        while parent[i] != i:
            i = parent[i]
        return i
    for e in pairs:
        if e["overlap_cells"] >= overlap_min:
            parent[find(e["a"])] = find(e["b"])
    comp: dict = {}
    for i in sorted(pts):
        comp.setdefault(find(i), []).append(i)
    groups = [c for c in comp.values() if len(c) >= 2]
    rec = {"mode": "nearest", "overlap_min": overlap_min, "pairs": pairs, "groups": []}
    for g in groups:
        r = partition_group({i: pm[i][1] for i in g}, {i: pm[i][3] for i in g}, plane, views, margin, outside=outside)
        ps = pair_stats({i: pm[i][1] for i in g}, {i: pm[i][3] for i in g}, plane)
        for i in g:
            it, e = by_id[i], r["items"][i]
            ml = float(shell(e["raw_ml"], e["iface"], r["min_votes"])) if e["raw_ml"] > 0 else 0.0
            dg = diag[[x["id"] for x in items].index(i)] if diag and len(diag) == len(items) else {}
            h, m = dg.get("hidden_ml"), dg.get("carve_model_ml")
            fr = float(h) / float(m) if (h and m) else 0.0
            ml *= 1.0 - fr * e["n_own_col"] / max(e["n_vox"], 1)
            it["volume_columns_ml"] = it["volume_ml"]
            it.update(item_volume_result(it["volume_envelope_ml"], pm[i][1], pm[i][2], it["name"], it["kind"], carved_ml=ml))
            it["partition"] = {"group": g, "raw_ml": e["raw_ml"], "n_nearest": e["n_nearest"], "n_vox": e["n_vox"], "n_own_col": e["n_own_col"], "n_gap": e["n_gap"], "frac": fr,
                               "cols_model_ml": dg.get("carve_model_ml"), "cols_hidden_ml": dg.get("hidden_ml"), "cols_raw_ml": dg.get("carve_raw_ml")}
        rec["groups"].append({"ids": g, "pile_ml": r["pile_ml"], "n_pile": r["n_pile"], "n_tie": r["n_tie"], "n_far": r["n_far"], "stats": ps})
    return rec
