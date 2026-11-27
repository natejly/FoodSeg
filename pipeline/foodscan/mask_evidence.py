"""Opt-in use of the food masks beyond the point labels: item-local support height, depth-halo repair, silhouette carving.

Why (results/error_budget/halo_diag, real scans 20261017_2128/2131): food on a plate floor / paper towel rests 4-11 mm above
the globally fitted table plane and volume is integrated from that plane, so the slab under the item (footprint x lift) is
counted; and LiDAR bleeds depth 1-3 native px past the object edge. Three independent switches (run_meal flags):

  support_local  per-item flat support height: the height (above the table plane) of the NON-FOOD depth pixels in a ring
                 just outside the union of all food masks, pooled over views in world coordinates, near that item only.
  halo_fix       depth pixels <= HALO_PX native px outside the food union that read > HALO_THR above the local support
                 are set to the support depth before fusion / carving.
  mask_carve     a voxel that projects outside the union of the food masks dilated by MASK_TOL_PX, with a depth return
                 it is not behind (occlusion), is empty (volume.carve_survivors(outside=...)).

All pixel distances are NATIVE LiDAR depth px (256x192; footprint ~1.3-1.5 mm/px at 0.3 m) and are multiplied by
`depth_size / lidar_size` for depth_hr. Masks (RGB-scaled label maps, 1..252 food, 253 clutter, 254 container) are brought
to the depth grid by box downsampling (>= 0.5 coverage = food).
"""
from __future__ import annotations

import numpy as np
from PIL import Image
from scipy import ndimage

# Geometry of the LiDAR halo (halo_diag, native px outside the mask edge): mean height above support 7-12 mm at 1 px, 1.3-3 mm at 2 px,
# < 1 mm at 3 px. => halo = 2 px; the support ring starts one px beyond it (box-downsampling/mask-edge quantisation <= 0.5 px
# plus pose slack) and is RING_WIDTH_PX wide (4 px = ~6 mm at 0.3 m: >= 100 ring pixels per view for a kiwi, still local).
HALO_PX = 2.0
RING_PX = (HALO_PX + 1.0, HALO_PX + 1.0 + 4.0)      # (3, 7]
MASK_TOL_PX = HALO_PX + 1.0                          # silhouette dilation: halo + the same 1 px slack
# Halo pixels count as bleed above this height over the support: ~2-3 sigma of the LiDAR noise (1-1.5 mm; stated, not fitted).
HALO_THR = 0.003
# Support sanity limits (fallback to the global plane, status says why): enough ring pixels from enough views; a flat plate floor /
# towel lifts <= 25 mm (physical: dinner plate well depth); ring spread (1.4826 MAD) <= 4 mm = depth noise + inter-view pose jitter.
MIN_RING_PTS, MIN_RING_VIEWS, MAX_DZ, MAX_SPREAD = 300, 5, 0.025, 0.004
# The lift is one number measured by every view, so the views must agree on it: robust SD (1.4826 MAD) of the per-view median ring height
# <= 1 mm (the lift accuracy the volume needs: 3-7 mL per mm on the real items). Clean scans 0.04-0.1 mm, real refined poses ~0.5 mm, drifted
# un-refined 1.3-8.6 mm (results of devA, NV-3D drifted dev). A lift is applied only if it exceeds LIFT_Z standard errors of that between-view scatter.
MAX_VIEW_SD, LIFT_Z, MIN_VIEW_PTS = 0.001, 2.0, 30
ASSIGN_RADIUS = 0.025                                # ring pixel belongs to the item whose labelled cloud point is nearest, within this (m)
HALO_FIELD_RADIUS = 0.025                            # halo_fix: local support = median ring height within this plan radius


def food_on_grid(label_map: np.ndarray, size: tuple[int, int]) -> np.ndarray:
    """Food union (labels 1..252) of an RGB-scaled label map on the (w, h) depth grid; >= 0.5 box coverage."""
    f = ((label_map > 0) & (label_map < 253)).astype(np.uint8) * 255
    return np.asarray(Image.fromarray(f).resize(size, Image.BOX)) >= 127


def frame_views(frames, masks: dict, min_conf: int = 2, max_depth: float = 0.8) -> list[dict]:
    """One dict per frame that has a non-empty food union: K, T, depth (masked like the carve views), food (depth grid), s (px scale), index."""
    out = []
    for f in frames:
        L = masks.get(f.index)
        if L is None:
            continue
        food = food_on_grid(L, f.depth_size)
        if food.any():
            out.append(dict(K=f.K_depth, T=f.T_cw, depth=f.masked_depth(min_conf=min_conf, max_depth=max_depth), food=food,
                            s=f.depth_size[0] / f.lidar_size[0], index=f.index, frame=f))
    return out


def _backproject(K, T, depth, sel):
    v, u = np.nonzero(sel)
    z = depth[v, u].astype(np.float64)
    c = np.stack([(u - K[0, 2]) / K[0, 0] * z, (v - K[1, 2]) / K[1, 1] * z, z], 1)
    return c @ T[:3, :3].T + T[:3, 3], (v, u)


def ring_points(views: list[dict], plane, ring: tuple[float, float] = RING_PX) -> dict:
    """World points of the non-food depth pixels with (ring[0], ring[1]] native px distance to the food union, pooled over views.
    {X (N,3), h (N,) height above `plane`, uv (N,2) plane coordinates, view (N,) view number}."""
    Xs, vs = [], []
    for k, w in enumerate(views):
        D = ndimage.distance_transform_edt(~w["food"]) / w["s"]
        sel = (D > ring[0]) & (D <= ring[1]) & (w["depth"] > 0)
        if sel.any():
            X, _ = _backproject(w["K"], w["T"], w["depth"], sel)
            Xs.append(X)
            vs.append(np.full(len(X), k))
    X = np.concatenate(Xs) if Xs else np.zeros((0, 3))
    return {"X": X, "h": plane.height(X) if len(X) else np.zeros(0), "uv": plane.project_2d(X) if len(X) else np.zeros((0, 2)),
            "view": np.concatenate(vs) if vs else np.zeros(0, int)}


def assign_ring(ring: dict, owner, radius: float = ASSIGN_RADIUS) -> np.ndarray:
    """Item label of each ring pixel = label of the nearest food-labelled cloud point (`volume.make_owner`), -1 beyond `radius`."""
    if owner is None or not len(ring["X"]):
        return np.full(len(ring["X"]), -1)
    d, nn = owner[0].query(ring["X"])
    return np.where(d <= radius, owner[1][nn], -1)


def _robust_height(uv, h, centre, fit):
    """Support height at `centre` (plan coords): robust median ('const') or 3x sigma-clipped plane fit h = a + g.(uv - centre) ('plane'); (a, spread)."""
    a = float(np.median(h))
    keep = np.abs(h - a) < max(3 * 1.4826 * np.median(np.abs(h - a)), 1e-3)
    if fit == "plane":
        A = np.c_[np.ones(len(h)), uv - centre]
        for _ in range(3):
            coef = np.linalg.lstsq(A[keep], h[keep], rcond=None)[0]
            r = h - A @ coef
            s = 1.4826 * np.median(np.abs(r[keep]))
            keep = np.abs(r) < max(2.5 * s, 5e-4)
        return float(coef[0]), float(1.4826 * np.median(np.abs(r))), float(np.hypot(*coef[1:]))
    return a, float(1.4826 * np.median(np.abs(h - a))), 0.0


def item_support(ring: dict, sel: np.ndarray, item_pts: np.ndarray, plane, fit: str = "plane") -> tuple[float, dict]:
    """(dz, info): lift (m, >= 0) of the support under one item above the global `plane`; dz = 0 with status 'fallback:<why>' when the ring is thin or
    inconsistent. Ring pixels `sel` (bool over `ring`) are the item's. 'plane' fits a tilt-tolerant plane to them and evaluates it at the
    centroid of the item's plan-view footprint (the ring surrounds the item, so this is an interpolation); it falls back to the median
    ('const') when the ring does not surround the item (< 6 azimuth sectors with >= 2 % of the points) or the fitted tilt exceeds 0.2.
    The result is a FLAT support (offset along the table normal). info has both estimates for comparison.
    Consistency (all fall back to dz = 0): ring spread <= MAX_SPREAD (fixed: it must NOT scale with the scan's drift-inclusive depth noise, which
    widened the limit exactly where the ring is a smear of inconsistent views), and the views agree on the support height (view_sd <= MAX_VIEW_SD).
    A lift below LIFT_Z standard errors of the between-view scatter (se = view_sd / sqrt(views)) is noise and is not applied (status stays 'ok', dz 0)."""
    n, nv = int(sel.sum()), int(len(np.unique(ring["view"][sel]))) if sel.any() else 0
    info = {"n_ring": n, "n_views": nv, "status": "ok"}
    if n < MIN_RING_PTS or nv < MIN_RING_VIEWS:
        return 0.0, {**info, "status": f"fallback:ring {n} px / {nv} views"}
    uv, h = ring["uv"][sel], ring["h"][sel]
    c = plane.project_2d(item_pts).mean(0)
    a_c, s_c, _ = _robust_height(uv, h, c, "const")
    ang = np.floor((np.arctan2(*(uv - c).T[::-1]) + np.pi) / (np.pi / 3)).astype(int).clip(0, 5)
    surround = (np.bincount(ang, minlength=6) >= max(20, 0.02 * n)).all()
    a_p, s_p, tilt = _robust_height(uv, h, c, "plane") if surround else (a_c, s_c, 0.0)
    use_p = fit == "plane" and surround and tilt <= 0.2
    a, spread = (a_p, s_p) if use_p else (a_c, s_c)
    vm = np.array([np.median(h[ring["view"][sel] == k]) for k, m in zip(*np.unique(ring["view"][sel], return_counts=True)) if m >= MIN_VIEW_PTS])
    view_sd = float(1.4826 * np.median(np.abs(vm - np.median(vm)))) if len(vm) >= MIN_RING_VIEWS else float("inf")
    se = view_sd / np.sqrt(max(len(vm), 1))
    info.update(dz_const_mm=1e3 * a_c, dz_plane_mm=1e3 * a_p if surround else None, tilt=tilt, spread_mm=1e3 * spread, fit="plane" if use_p else "const",
                view_sd_mm=1e3 * view_sd, se_mm=1e3 * se)
    if spread > MAX_SPREAD:
        return 0.0, {**info, "status": f"fallback:ring spread {1e3 * spread:.1f} mm"}
    if view_sd > MAX_VIEW_SD:
        return 0.0, {**info, "status": f"fallback:views disagree {1e3 * view_sd:.1f} mm"}
    if a > MAX_DZ:
        return 0.0, {**info, "status": f"fallback:lift {1e3 * a:.1f} mm"}
    dz = a if a > LIFT_Z * se else 0.0
    return max(dz, 0.0), {**info, "dz_mm": 1e3 * max(dz, 0.0)}


def halo_field(ring: dict | None):
    """dz(uv) lookup for halo_fix: median ring height within HALO_FIELD_RADIUS plan radius (>= 10 ring pixels), else 0 (global plane); clipped to [0, MAX_DZ]."""
    if ring is None or len(ring["h"]) < MIN_RING_PTS:
        return lambda uv: np.zeros(len(uv))
    from scipy.spatial import cKDTree
    tree = cKDTree(ring["uv"])
    h = ring["h"]

    def f(uv):
        dist, nn = tree.query(uv, k=32, distance_upper_bound=HALO_FIELD_RADIUS)
        hv = np.where(np.isfinite(dist), h[np.minimum(nn, len(h) - 1)], np.nan)
        ok = np.isfinite(hv).sum(1) >= 10
        with np.errstate(all="ignore"):
            m = np.nanmedian(hv, 1)
        return np.where(ok, np.clip(np.nan_to_num(m), 0.0, MAX_DZ), 0.0)
    return f


def halo_fix(frames, masks: dict, plane, dz_of_uv=None, halo_px: float = HALO_PX, thr: float = HALO_THR) -> int:
    """Set Frame.depth_edit on every masked frame: depth pixels 1..halo_px native px outside the food union that read > thr above the local
    support (global `plane` raised by dz_of_uv(plan coords), 0 if None) become the depth of that support along the ray. Returns edited-pixel count."""
    n_edit = 0
    for f in frames:
        L = masks.get(f.index)
        if L is None:
            continue
        food = food_on_grid(L, f.depth_size)
        if not food.any():
            continue
        d = f.depth().astype(np.float64)
        K, T = f.K_depth, f.T_cw
        s = f.depth_size[0] / f.lidar_size[0]
        D = ndimage.distance_transform_edt(~food) / s
        v, u = np.mgrid[0:d.shape[0], 0:d.shape[1]]
        ray = np.stack([(u - K[0, 2]) / K[0, 0], (v - K[1, 2]) / K[1, 1], np.ones(d.shape)], -1) @ T[:3, :3].T
        slope = ray @ plane.normal
        h0 = float(T[:3, 3] @ plane.normal + plane.d)
        cand = ~food & (D <= halo_px) & (d > 0) & np.isfinite(d) & (slope < -1e-3)
        if not cand.any():
            continue
        dz = np.zeros(d.shape)
        if dz_of_uv is not None:
            X = ray[cand] * d[cand, None] + T[:3, 3]
            dz[cand] = dz_of_uv(plane.project_2d(X))
        hp = h0 + d * slope - dz
        sel = cand & (hp > thr)
        if not sel.any():
            continue
        e = d.copy()
        e[sel] = -(h0 - dz[sel]) / slope[sel]
        f.depth_edit = e.astype(np.float32)
        n_edit += int(sel.sum())
    return n_edit


def outside_maps(frames, masks: dict, tol_px: float = MASK_TOL_PX) -> list:
    """Per frame (same order as `frames`): bool map of depth pixels farther than tol_px native px from the food union (carve evidence of
    emptiness), or None when the frame has no mask or its union is empty (a missed detection must not carve everything)."""
    out = []
    for f in frames:
        L = masks.get(f.index)
        food = food_on_grid(L, f.depth_size) if L is not None else None
        out.append(None if food is None or not food.any()
                   else ndimage.distance_transform_edt(~food) / (f.depth_size[0] / f.lidar_size[0]) > tol_px)
    return out
