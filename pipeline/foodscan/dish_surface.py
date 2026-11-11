"""One support SURFACE per dish, from the non-food points around the food (no container template, no mask class needed).

`dish_surface(pts, labels, plane)` -> (f, info): f(uv) = height (m) above the table `plane` of the dish under plan coordinates uv
(`plane.project_2d`), or (None, info) when the surroundings are not a consistent surface (then the table plane stays the support).

Why (results/error_budget/SYNTH_STACK.md 4.3b, REAL_AND_DEFAULTS.md part 3): food on a plate / towel rests above the fitted table plane and the
volume is integrated from the table, so the slab under the food is counted (+11.8 pp on synth). The per-item ring estimate
(mask_evidence.item_support) falls back to the table for 59 % of synth items because each item's own ring is thin, touched by a neighbour or
too spread; here ALL non-food points near ANY food form one ring, one smooth surface is fitted to them and evaluated under every item.

Model: dish points = fused-cloud points that are not food, 2 mm..60 mm above the table, between INNER and NEAR metres (plan distance) of the
food footprint. A low-order polynomial height field h(u, v) (constant, plane or quadratic, centred on the food) is fitted by a one-sided robust
loop (keep residuals in [-3 s, +1 s], so the rim, sauce and halo bleed above the surface are discarded and the floor mode is kept), and the model
order is chosen by the robust scale (a higher order must reduce it by 20 %). The ring surrounds the food, so evaluation under the food is an
interpolation. A plate is nearly flat (const / plane); a bowl wall or a sloped plate needs the plane / quadratic term.
Limits (stated, not hidden): one dish per scene (every food shares the fit); a bowl filled to the rim shows only the rim in the ring, so its floor is
not observable and the surface is the rim level (see the evaluation); clutter standing within NEAR of the food is taken as dish.
"""
from __future__ import annotations

import numpy as np
from scipy.spatial import cKDTree

NEAR_M, INNER_M = 0.03, 0.004      # plan distance band around the food footprint (m): outside the halo / lift-edge fuzz, still local
H_LO, H_HI = 0.002, 0.06           # dish points are this high above the table (m)
MIN_FRAC = 0.5                     # of the non-food band points (-10 mm..H_HI) at least this share must be dish (> H_LO): a bare table with noise is not a dish
MIN_PTS = 500                      # points needed in the band (1.5 mm voxel cloud: ~10 cm^2 of dish)
MAX_SCALE = 0.004                  # robust residual scale of the final fit (m): rougher than this is not a dish surface
UP_S, DOWN_S = 1.0, 3.0            # one-sided robust band in units of the residual scale
GAIN = 0.8                         # a higher model order must reduce the scale to this fraction


def dish_points(pts: np.ndarray, labels: np.ndarray, plane, near: float = NEAR_M, inner: float = INNER_M):
    """(uv (N,2), h (N,), centre (2,), frac): non-food points > H_LO in the plan band around the food footprint, and the share they make of all
    non-food band points above -10 mm (a bare table gives ~0); None when there is no food."""
    food = (labels > 0) & (labels < 252)
    if food.sum() < 50:
        return None
    uv, h = plane.project_2d(pts), plane.height(pts)
    fuv = uv[food]
    tree = cKDTree(fuv[:: max(len(fuv) // 4000, 1)])
    cand = np.nonzero(~food & (h > -0.01) & (h < H_HI))[0]
    if len(cand) == 0:
        return uv[:0], h[:0], fuv.mean(0), 0.0
    d, _ = tree.query(uv[cand], distance_upper_bound=near)
    band = cand[(d > inner) & (d <= near)]
    sel = band[h[band] > H_LO]
    return uv[sel], h[sel], fuv.mean(0), len(sel) / max(len(band), 1)


def _design(uv: np.ndarray, centre: np.ndarray, deg: int) -> np.ndarray:
    x, y = (uv - centre).T / NEAR_M          # unit ~ the band width: well-conditioned
    cols = [np.ones(len(uv))]
    if deg >= 1:
        cols += [x, y]
    if deg >= 2:
        cols += [x * x, x * y, y * y]
    return np.stack(cols, 1)


def _fit(uv, h, centre, deg):
    """One-sided robust polynomial fit: (coef, scale, n_kept)."""
    keep = np.ones(len(h), bool)
    A = _design(uv, centre, deg)
    coef = np.linalg.lstsq(A, h, rcond=None)[0]
    for _ in range(8):
        r = h - A @ coef
        s = max(1.4826 * np.median(np.abs(r[keep] - np.median(r[keep]))), 5e-4)
        new = (r < UP_S * s) & (r > -DOWN_S * s)
        if new.sum() < 50:
            break
        keep = new
        coef = np.linalg.lstsq(A[keep], h[keep], rcond=None)[0]
    r = (h - A @ coef)[keep]
    return coef, max(1.4826 * np.median(np.abs(r - np.median(r))), 5e-4), int(keep.sum())


def fit_surface(uv: np.ndarray, h: np.ndarray, centre: np.ndarray, model: str = "auto"):
    """(f, info) height field from dish points; model 'const' | 'plane' | 'quad' | 'auto' (order chosen by the robust scale)."""
    fits = {d: _fit(uv, h, centre, d) for d in ((0, 1, 2) if model == "auto" else ({"const": 0, "plane": 1, "quad": 2}[model],))}
    deg = min(fits)
    for d in sorted(fits)[1:]:
        if fits[d][1] < GAIN * fits[deg][1]:
            deg = d
    coef, s, n = fits[deg]
    hmax = float(np.percentile(h, 95))

    def f(q: np.ndarray) -> np.ndarray:
        return np.clip(_design(q, centre, deg) @ coef, 0.0, hmax)
    return f, {"deg": deg, "scale_mm": 1e3 * s, "n_kept": n, "n_band": int(len(h)), "h_med_mm": 1e3 * float(np.median(h)), "coef_mm": (1e3 * coef).round(2).tolist()}


def dish_surface(pts: np.ndarray, labels: np.ndarray, plane, model: str = "auto"):
    """(f or None, info). See the module docstring."""
    dp = dish_points(pts, labels, plane)
    if dp is None:
        return None, {"status": "no food"}
    uv, h, centre, frac = dp
    if len(h) < MIN_PTS:
        return None, {"status": f"fallback:{len(h)} band points < {MIN_PTS}"}
    if frac < MIN_FRAC:
        return None, {"status": f"fallback:dish share {frac:.2f} < {MIN_FRAC}"}
    f, info = fit_surface(uv, h, centre, model)
    if info["scale_mm"] > 1e3 * MAX_SCALE:
        return None, {**info, "status": f"fallback:scale {info['scale_mm']:.1f} mm"}
    return f, {**info, "status": "ok"}


def surface_support(f, pts: np.ndarray, labels: np.ndarray, plane, cell: float = 0.002, margin: float = 0.04):
    """container.Support whose grid is the fitted dish surface `f` over the food footprint (+ `margin` m), so the container machinery
    (points_above, mesh_prism_volume, relative_height) runs on it unchanged. Outside the grid it reads 0 (the table plane)."""
    from .container import Support
    fuv = plane.project_2d(pts[(labels > 0) & (labels < 252)])
    lo, hi = fuv.min(0) - margin, fuv.max(0) + margin
    shape = np.ceil((hi - lo) / cell).astype(int)
    gu, gv = np.meshgrid(np.arange(shape[0]), np.arange(shape[1]), indexing="ij")
    q = lo + (np.stack([gu, gv], -1).reshape(-1, 2) + 0.5) * cell
    return Support(plane=plane, origin_uv=lo, cell=cell, grid=f(q).reshape(shape))
