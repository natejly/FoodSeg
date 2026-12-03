"""Signed volume budget of ONE item's carved volume against exact truth (docs/SURFACE_BIAS.md).

Everything lives on the pipeline's own carve grid (`foodscan.volume.carve_item_volume`: 2 mm voxels, columns in the plan basis (u, v), heights measured from the support surface the carve
used, flat plane or `floor` height field).  The grid is padded laterally (to cover the truth's footprint) and downwards (to cover true food below the pipeline's floor).  Per voxel

    e = S (1 if the carve kept it) - f (true occupancy fraction of the voxel, sub-sampled 3 x 3 x 3 from the exact solid of eval.surfbias_truth)

so that  sum(e) x voxel volume  =  (carved survivors) - (true volume on the grid), exactly.  Every voxel with e != 0 is given to ONE component:

  support    the voxel lies between the support surface the pipeline used and the TRUE dish surface under it (either order): the volume the support height error moves
  top        otherwise, nearest true surface sample (within `reach`, same item) is VISIBLE (seen in some frame) and faces up      (outward normal . up > 0.5)
  side       ... visible and faces sideways                                                                                    (the lateral extent: footprint dilation / erosion)
  bottom_vis ... visible and faces down (overhang a low camera sees)
  hidden     ... the nearest sample is a hidden one (seen in no frame, incl. dish contact): the unobserved underside / occluded sides
  neighbour  ... nearest sample belongs to another item (touching / allocation)
  far        no true surface within reach and the pipeline has a voxel there (e > 0): flying pixels, mask contamination, columns of other things
  deep       no true surface within reach and the pipeline lacks a voxel inside the truth (e < 0): carved too deep
and each component is split into its positive part (pipeline volume the truth does not have, 'fp') and negative part ('fn').  Then

    V_final - V_gt  =  support + top + side + bottom_vis + hidden + neighbour + far + deep      (voxel part, exact)
                     + shell  (carve_model_ml - carve_raw_ml: the derived margin-shell correction)
                     + mesh_closing  (plane-closing path only, no carve: TSDF-mesh prism minus the cell-max cap prism)
                     + hidden_model  (- hidden_ml: the 'frac' hidden-volume subtraction)
                     + residual  ((V_true on grid - V_gt) + clamps).

No foodscan import: the capture (`cap`) is plain arrays, so the arithmetic is unit-tested on analytic shapes (pipeline/tests/test_surfbias_budget.py).
"""
from __future__ import annotations

import numpy as np

from eval import surfbias_truth as T

COMPONENTS = ("support", "top", "side", "bottom_vis", "hidden", "neighbour", "far", "deep")
REACH = 0.004


def _floor_at(floor_big, m, I, J):
    """Support height (m above the carve plane) at grid cells (I, J) (original cell indices, negative allowed)."""
    if floor_big is None:
        return np.zeros(np.broadcast(I, J).shape)
    ii = np.clip(I + m, 0, floor_big.shape[0] - 1)
    jj = np.clip(J + m, 0, floor_big.shape[1] - 1)
    return floor_big[ii, jj]


def survivors_dense(cap: dict, i0: int, j0: int, ni: int, nj: int, kmin: int, nk: int) -> np.ndarray:
    """Bool (ni, nj, nk): carve survivors in the padded window; cell index = original index - (i0, j0), layer index = k - kmin (k = 0 is the first layer above the support)."""
    S = np.zeros((ni, nj, nk), bool)
    sub = np.zeros(cap["cand"].shape, bool)
    sub[cap["cand"]] = cap["keep"]
    S[cap["ii"] - i0, cap["jj"] - j0, -kmin:-kmin + cap["nh"]] = sub
    return S


def item_budget(cap: dict, truth: T.ItemTruth, others: list[tuple[int, np.ndarray]], own_id: int, to_gt, from_gt, dish_rel,
                scalars: dict, sub: int = 3, reach: float = REACH, max_below: int = 40) -> dict:
    """Budget row of one item.

    cap      dict: ii, jj, nh, uv0, vox, keep, cand, u, v, n, d, floor_big (None = flat), m (floor_big margin in cells), shape (nu, nv) of the footprint grid.
    truth    ItemTruth (GT frame).   others: [(item id, GT-frame samples)] of the other food items (for the neighbour class).
    to_gt / from_gt  pipeline frame <-> GT frame point maps (rows).   dish_rel(uv (N,2)) -> true dish height (m) above the carve plane at plan points.
    scalars  carve_raw_ml, carve_model_ml (None = no shell model), hidden_ml (None), v_final_ml, gt_ml.
    """
    vox, u, v, n, d = cap["vox"], cap["u"], cap["v"], cap["n"], cap["d"]
    uv0, m, floor_big = np.asarray(cap["uv0"], float), cap["m"], cap["floor_big"]
    nu, nv = cap["shape"]
    P = from_gt(truth.pts)
    uvT = np.stack([P @ u, P @ v], 1)
    cT = np.floor((uvT - uv0) / vox).astype(int)
    i0 = int(max(min(0, cT[:, 0].min() - 2), -m))
    j0 = int(max(min(0, cT[:, 1].min() - 2), -m))
    i1 = int(min(max(nu, cT[:, 0].max() + 3), nu + m))
    j1 = int(min(max(nv, cT[:, 1].max() + 3), nv + m))
    ni, nj = i1 - i0, j1 - j0
    fl_pts = _floor_at(floor_big, m, np.clip(cT[:, 0], -m, nu + m - 1), np.clip(cT[:, 1], -m, nv + m - 1))
    rel = P @ n + d - fl_pts
    kmin = int(min(-1, max(np.floor(rel.min() / vox) - 2, -max_below)))
    kmax = int(max(cap["nh"], np.ceil(rel.max() / vox) + 2))
    nk = kmax - kmin
    S = survivors_dense(cap, i0, j0, ni, nj, kmin, nk)
    I, J = np.meshgrid(np.arange(i0, i1), np.arange(j0, j1), indexing="ij")
    fl = _floor_at(floor_big, m, I, J)                                           # (ni, nj) pipeline support height
    ab = uv0[0] + (I + 0.5) * vox
    bb = uv0[1] + (J + 0.5) * vox
    sT = dish_rel(np.stack([ab.ravel(), bb.ravel()], 1)).reshape(ni, nj)         # true dish height above the carve plane
    K = np.arange(kmin, kmax)
    hk = (K + 0.5) * vox
    offs = T.sub_offsets(vox, sub, u, v, n)
    frac = np.zeros((ni, nj, nk))
    base_xy = ab[..., None] * u + bb[..., None] * v                              # (ni, nj, 3)
    for k in range(nk):
        h = hk[k] + fl
        X = base_xy + (h - d)[..., None] * n
        frac[:, :, k] = T.fractions(truth, X.reshape(-1, 3), offs, to_gt).reshape(ni, nj)
    e = S.astype(float) - frac
    cell_ml = vox ** 3 * 1e6
    hc = hk[None, None, :] + fl[..., None]
    lo = np.minimum(fl, sT)[..., None]
    hi = np.maximum(fl, sT)[..., None]
    slab = (hc >= lo) & (hc < hi)
    nzv = np.abs(e) > 1e-9
    # patch classes of the true surface samples
    allp = [P]
    ids = [np.full(len(P), own_id)]
    for oid, og in others:
        if len(og):
            allp.append(from_gt(og))
            ids.append(np.full(len(og), oid))
    allp, ids = np.concatenate(allp), np.concatenate(ids)
    from scipy.spatial import cKDTree
    tree = cKDTree(allp)
    sel = nzv & ~slab
    comp_fp = {c: 0.0 for c in COMPONENTS}
    comp_fn = {c: 0.0 for c in COMPONENTS}
    ncnt = {c: 0 for c in COMPONENTS}
    comp_fp["support"] = float(np.clip(e, 0, None)[nzv & slab].sum() * cell_ml)
    comp_fn["support"] = float(np.clip(e, None, 0)[nzv & slab].sum() * cell_ml)
    ncnt["support"] = int((nzv & slab).sum())
    if sel.any():
        ia, ja, ka = np.nonzero(sel)
        q = base_xy[ia, ja] + (hk[ka] + fl[ia, ja] - d)[:, None] * n
        dist, nn = tree.query(q)
        own = ids[nn] == own_id
        nn_own = np.where(own, nn, 0)
        nzn = truth.normals[np.minimum(nn_own, len(P) - 1)] @ (to_gt(n[None]) - to_gt(np.zeros((1, 3))))[0]    # outward normal . up (GT frame normal vs the plane normal)
        hid = (truth.hidden | truth.contact)[np.minimum(nn_own, len(P) - 1)]
        near = dist <= reach
        cls = np.full(len(q), "far", dtype=object)
        cls[~near & (e[sel] < 0)] = "deep"
        cls[near & ~own] = "neighbour"
        mine = near & own
        cls[mine & hid] = "hidden"
        cls[mine & ~hid & (nzn > 0.5)] = "top"
        cls[mine & ~hid & (nzn < -0.5)] = "bottom_vis"
        cls[mine & ~hid & (np.abs(nzn) <= 0.5)] = "side"
        ev = e[sel]
        for c in COMPONENTS:
            if c == "support":
                continue
            mk = cls == c
            comp_fp[c] = float(ev[mk & (ev > 0)].sum() * cell_ml)
            comp_fn[c] = float(ev[mk & (ev < 0)].sum() * cell_ml)
            ncnt[c] = int(mk.sum())
    comp = {c: comp_fp[c] + comp_fn[c] for c in COMPONENTS}
    vs_ml = float(S.sum() * cell_ml)
    vt_ml = float(frac.sum() * cell_ml)
    sc = scalars
    carve_raw = sc.get("carve_raw_ml")
    shell = 0.0 if sc.get("carve_model_ml") is None or carve_raw is None else float(sc["carve_model_ml"] - carve_raw)
    hid_m = 0.0 if sc.get("hidden_ml") is None else -float(sc["hidden_ml"])
    mesh = float(sc.get("mesh_minus_cap_ml") or 0.0)      # plane-closing path only: TSDF-mesh prism minus the cell-max cap prism the grid holds
    vfin = float(sc["v_final_ml"])
    gt = float(sc["gt_ml"])
    resid = (vt_ml - gt) + (vfin - (vs_ml + shell + hid_m + mesh))
    total = vfin - gt
    row = {"id": own_id, "total_ml": total, "gt_ml": gt, "v_final_ml": vfin, "survivors_ml": vs_ml, "true_grid_ml": vt_ml, "shell": shell, "mesh_closing": mesh, "hidden_model": hid_m, "residual": resid,
           "carve_raw_ml": carve_raw, "n_vox": ncnt, "fp": comp_fp, "fn": comp_fn, **{c: comp[c] for c in COMPONENTS}}
    row["check_sum"] = float(sum(comp.values()) + shell + mesh + hid_m + resid - total)         # 0 by construction
    # geometry diagnostics ------------------------------------------------------------------------------------------------------------------------------------------
    A = truth.area_per_pt_cm2
    nzp = truth.normals @ (to_gt(n[None]) - to_gt(np.zeros((1, 3))))[0]
    hid_pt = truth.hidden | truth.contact
    row["area_cm2"] = truth.area_cm2
    row["area_top_vis_cm2"] = float(((nzp > 0.5) & ~hid_pt).sum() * A)
    row["area_side_vis_cm2"] = float(((np.abs(nzp) <= 0.5) & ~hid_pt).sum() * A)
    row["area_bottom_vis_cm2"] = float(((nzp < -0.5) & ~hid_pt).sum() * A)
    row["area_hidden_cm2"] = float(hid_pt.sum() * A)
    for c, a in (("top", "area_top_vis_cm2"), ("side", "area_side_vis_cm2"), ("hidden", "area_hidden_cm2")):
        row[f"offset_{c}_mm"] = float(comp[c] / row[a] * 10.0) if row[a] > 0 else None        # mL / cm^2 = 10 mm: mean signed normal offset of the pipeline surface over that patch class
    row["support_err_mm"] = None
    ftrue_col = frac.sum(2) * vox
    surv_cells = S.any(2)
    if surv_cells.any():
        row["support_err_mm"] = float(1e3 * (fl - sT)[surv_cells].mean())        # > 0: the pipeline's floor is above the true dish
    row["footprint_cand_cm2"] = float(cap["cand"].any(1).sum() * vox * vox * 1e4)
    row["footprint_surv_cm2"] = float(surv_cells.sum() * vox * vox * 1e4)
    row["footprint_true_cm2"] = float((ftrue_col >= 0.5 * vox).sum() * vox * vox * 1e4)
    # survivors' exposed faces (features for post-hoc corrections): +z faces and lateral faces, cm^2
    Sp = np.pad(S, ((1, 1), (1, 1), (0, 1)))
    up = (Sp[1:-1, 1:-1, :-1] & ~Sp[1:-1, 1:-1, 1:]).sum()
    lat = sum(int((Sp[1:-1, 1:-1, :-1] & ~np.roll(Sp, s, ax)[1:-1, 1:-1, :-1]).sum()) for ax in (0, 1) for s in (1, -1))
    row["surv_area_up_cm2"] = float(up * vox * vox * 1e4)
    row["surv_area_lat_cm2"] = float(lat * vox * vox * 1e4)
    # true prism waste (what the visible-top closure adds over the solid) in this window
    occ_t = frac > 0.5
    has = occ_t.any(2)
    last = nk - 1 - np.argmax(occ_t[:, :, ::-1], 2)
    top_h = (K[last] + 1) * vox + fl
    prism_true = float(np.clip(top_h - sT, 0, None)[has].sum() * vox * vox * 1e6)
    row["true_prism_waste_ml"] = max(prism_true - vt_ml, 0.0)
    Cd = np.zeros_like(S)
    csub = np.zeros(cap["cand"].shape, bool)
    csub[cap["cand"]] = True
    Cd[cap["ii"] - i0, cap["jj"] - j0, -kmin:-kmin + cap["nh"]] = csub
    row.update(survivor_features(S[:, :, -kmin:-kmin + cap["nh"]], vox, Cd[:, :, -kmin:-kmin + cap["nh"]]))
    row.update(view_features(cap))
    row["removed_by_carve_ml"] = float((cap["cand"].sum() - cap["keep"].sum()) * cell_ml)
    row["window"] = [int(ni), int(nj), int(nk)]
    return row


def survivor_features(S: np.ndarray, vox: float, C: np.ndarray | None = None) -> dict:
    """Inference-time shape features of the carve survivors (no truth): S bool (ni, nj, nh), layer 0 = first layer above the support.

    ft_a0_cm2 mean area of layers 0-1 (the contact footprint), ft_amax_cm2 / ft_kw_mm area and height of the widest layer, ft_h_mm survivor height, ft_wedge_ml the taper volume under the
    widest layer sum_{k < kw} (A_max - A_k) (what a vertical drop from the widest part would add: the overhang / undercut cue), ft_slope0 flare of the radius over the lowest 4 layers
    (m / m, > 0: the item widens upwards), ft_conv survivors volume over the volume of the convex hull of the survivors (voxel-corner hull, Steiner-corrected), ft_v_ml survivors volume."""
    A = S.sum((0, 1)).astype(float) * vox * vox                       # m2 per layer
    nz = np.nonzero(A > 0)[0]
    if len(nz) == 0:
        return {}
    kw = int(np.argmax(A))
    r = np.sqrt(A / np.pi)
    k4 = min(4, len(A) - 1)
    out = {"ft_a0_cm2": float(A[:2].mean() * 1e4), "ft_amax_cm2": float(A.max() * 1e4), "ft_kw_mm": float((kw + 0.5) * vox * 1e3), "ft_h_mm": float((nz.max() + 1) * vox * 1e3),
           "ft_wedge_ml": float(np.clip(A.max() - A[:kw], 0, None).sum() * vox * 1e6), "ft_slope0": float((r[k4] - r[0]) / max(k4 * vox, 1e-9)),
           "ft_v_ml": float(S.sum() * vox ** 3 * 1e6)}
    out["ft_wfrac"] = float((kw + 0.5) / (nz.max() + 1))
    if C is not None:      # overhang cues from the lowest VISIBLE layer = the lowest layer whose lateral boundary was cut by the carve (>= 4 cut faces)
        cut = C & ~S
        ncut = np.zeros(S.shape[2])
        for ax in (0, 1):
            for sg in (1, -1):
                ncut += (S & np.roll(cut, sg, axis=ax)).sum((0, 1))
        kv = np.nonzero(ncut >= 4)[0]
        if len(kv):
            k0 = int(kv[0])
            out["ft_kv_mm"] = float((k0 + 0.5) * vox * 1e3)
            out["ft_ov_ratio"] = float(A.max() / max(A[k0], 1e-12))
            k1 = min(k0 + 3, len(A) - 1)
            slope = float((r[k1] - r[k0]) / max((k1 - k0) * vox, 1e-9)) if k1 > k0 else 0.0
            rex = np.clip(r[k0] - slope * (k0 - np.arange(k0)) * vox, 0.0, None) if k0 > 0 else np.zeros(0)
            out["ft_slope_kv"] = slope
            out["ft_extrap_ml"] = float(np.clip(A[:k0] - np.pi * rex ** 2, 0, None).sum() * vox * 1e6)
        else:
            out.update(ft_kv_mm=None, ft_ov_ratio=1.0, ft_slope_kv=0.0, ft_extrap_ml=0.0)
    try:
        from scipy import ndimage
        from scipy.spatial import ConvexHull
        edge = S & ~ndimage.binary_erosion(S)
        pts = np.argwhere(edge).astype(float) + 0.5
        h = ConvexHull(pts)
        out["ft_conv"] = float(S.sum() / ((h.volume + 0.5 * h.area + 1.0)))        # voxel units: Steiner offset 0.5 voxel around the centre hull
    except Exception:                                                                # noqa: BLE001
        out["ft_conv"] = None
    return out


def view_features(cap: dict) -> dict:
    """Camera coverage of the item's sides (inference time): lowest camera elevation, 5th percentile, and the share of 12 azimuth sectors whose side is seen from a camera below 40 deg
    (a sector's side is seen by the cameras within 60 deg of its azimuth)."""
    if "cam_el" not in cap:
        return {}
    el, az = np.asarray(cap["cam_el"], float), np.asarray(cap["cam_az"], float)
    seen = []
    for j in range(12):
        d = np.abs((az - (-180.0 + 30.0 * j + 15.0) + 180.0) % 360.0 - 180.0)
        m = d <= 60.0
        seen.append(bool(m.any() and el[m].min() < 40.0))
    return {"v_minel": float(el.min()), "v_el5": float(np.percentile(el, 5)), "v_frac40": float(np.mean(seen)), "v_n": int(len(el))}
