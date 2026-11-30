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
DISH_MIN_M = 0.005                 # the inner surface of a dish is never below its base thickness: measured table plates have a 4-6 mm floor (synth/targets, Nutrition5k /
                                   # MetaFood3D). The polynomial extrapolated under the food went to 0-3 mm (median support error -3.8 mm on synth v3 plates); with this
                                   # floor on the surface -1.6 mm (floor 3 / 4 / 5 / 6 / 7 mm: 2.8 / 2.2 / 1.6 / 1.5 / 1.4 mm; 5 = mid of the measured range, not the optimum)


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

    lo = DISH_MIN_M if float(np.median(h)) >= DISH_MIN_M else 0.0      # the base-thickness floor only where the visible dish itself is that high (not a 2-4 mm halo / noise skin around an object)

    def f(q: np.ndarray) -> np.ndarray:
        return np.clip(_design(q, centre, deg) @ coef, lo, max(hmax, lo))
    return f, {"deg": deg, "scale_mm": 1e3 * s, "n_kept": n, "n_band": int(len(h)), "h_med_mm": 1e3 * float(np.median(h)), "coef_mm": (1e3 * coef).round(2).tolist()}


def dish_surface(pts: np.ndarray, labels: np.ndarray, plane, model: str = "auto", revolution: bool = True):
    """(f or None, info). See the module docstring. A bowl (rim >= REV_BOWL_H with a clean rim circle) is a surface of revolution (`revolution_surface`):
    info["curved"] is True and the caller must use f as a curved support (run_meal does); everything else is the band fit."""
    if revolution:
        fr, ir = revolution_surface(pts, labels, plane)
        if fr is not None:
            return fr, {**ir, "curved": True}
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


# --- dish of revolution (bowls, sloped plates) -------------------------------------------------------------------------------------------
# A bowl filled to the rim shows the camera only its rim and the inner wall above the food, so the band fit above returns the rim level and the
# floor under the food is wrongly 'rim high'.  A bowl or plate is a surface of revolution: the rim ring gives its axis, rim radius R and rim height H;
# the inner wall that is visible between the food edge and the rim gives the profile exponent q of z(r) = f + (H - f) (r / R)^q (floor f, radius r
# from the axis), extrapolated under the food (flat floor f in the middle, as every ceramic dish).  Constants are a priori (dinnerware dimensions)
# except REV_BOWL_H, which is set on synth v3 (rim heights: plates <= 28 mm, bowls >= 35 mm).
REV_NEAR_M = 0.06                  # dish points: non-food points within this plan distance of the food footprint
REV_RIM_BAND = 0.004               # the rim ring = dish points within this height of the rim height (95th percentile of dish heights)
REV_MIN_RIM_PTS = 300
REV_R_RANGE = (0.04, 0.16)         # rim radius (m): table dinnerware
REV_MAX_CIRC_MAD = 0.005           # robust residual of the rim circle (m); includes the rim width
REV_MIN_ARC = 8                    # of 12 30-degree sectors the rim ring must cover
REV_FLOOR_M = 0.006                # inner floor height prior (m): ceramic base thickness 4-10 mm
REV_Q_DEFAULT = 3.0                # profile exponent when no wall is visible
REV_Q_GRID = np.linspace(1.0, 8.0, 36)
REV_MIN_WALL = 100                 # wall points needed to fit q
REV_NEED_WALL = True               # decline when fewer than REV_MIN_WALL wall points are visible (ON since the wall-guard decision; the first v4 run had it OFF); evidence in PLATED_RUNMEAL.md (guard experiment):
                                   # restores MF3D / analytic to the pre-change numbers (the 28 / 299 MF3D scans and 1 NV-3D hamburger where a rim was fitted with the prior q) at no v3 cost
REV_BIN, REV_ENV_PCT = 0.003, 70   # radial bin width (m) and the percentile of heights kept per bin (set on synth v3: 30 -> 2.8 mm, 50 -> 2.3, 70 -> 1.8 median |support error|)
REV_F_RANGE = (0.003, 0.012)       # inner floor height searched when a wall is visible (m)
REV_WALL_GAP = 0.002               # wall points lie at least this far (plan, m) from any food point: closer ones are depth smear at the food edge
REV_BOWL_H = 0.030                 # rim height at / above which the dish is a bowl (plates keep the band fit)


def _circle(x: np.ndarray):
    A = np.c_[2 * x, np.ones(len(x))]
    c = np.linalg.lstsq(A, (x ** 2).sum(1), rcond=None)[0]
    return c[:2], float(np.sqrt(max(c[2] + c[:2] @ c[:2], 0.0)))


def revolution_surface(pts: np.ndarray, labels: np.ndarray, plane, min_rim_h: float = REV_BOWL_H, cand_pts: np.ndarray | None = None,
                       need_wall: bool | None = None, r_range: tuple | None = None, max_floor: float | None = None):
    """(f or None, info): f(uv) = inner dish height (m) above the table from a rim circle + wall profile (see above); None when there is no clean
    rim circle or the rim is lower than `min_rim_h` (a plate: use `dish_surface`)."""
    food = (labels > 0) & (labels < 252)
    if food.sum() < 50:
        return None, {"status": "rev:no food"}
    uv, h = plane.project_2d(pts), plane.height(pts)
    fuv = uv[food]
    tree = cKDTree(fuv[:: max(len(fuv) // 4000, 1)])
    if cand_pts is not None:     # opt-in (dish_subtract): the dish points are given (SAM plate/bowl mask lift), not guessed as 'non-food near the food'
        uv, h = plane.project_2d(cand_pts), plane.height(cand_pts)
        cand = np.nonzero((h > H_LO) & (h < 0.15))[0]
    else:
        cand = np.nonzero(~food & (h > H_LO) & (h < 0.15))[0]
    d, _ = tree.query(uv[cand], distance_upper_bound=REV_NEAR_M)
    cand, dfood = cand[d <= REV_NEAR_M], d[d <= REV_NEAR_M]
    if len(cand) < MIN_PTS:
        return None, {"status": f"rev:{len(cand)} dish points"}
    Hr = float(np.percentile(h[cand], 95))
    if Hr < min_rim_h:
        return None, {"status": f"rev:rim {1e3 * Hr:.0f} mm < {1e3 * min_rim_h:.0f}", "rim_h_mm": 1e3 * Hr}
    ring = cand[h[cand] >= Hr - REV_RIM_BAND]
    if len(ring) < REV_MIN_RIM_PTS:
        return None, {"status": f"rev:{len(ring)} rim points"}
    for _ in range(3):                                        # circle fit with outlier rejection (clutter taller than the rim)
        c, R = _circle(uv[ring])
        r = np.linalg.norm(uv[ring] - c, axis=1)
        mad = 1.4826 * float(np.median(np.abs(r - np.median(r))))
        keep = np.abs(r - np.median(r)) < max(3 * mad, 0.003)
        if keep.all():
            break
        ring = ring[keep]
    arc = len({int((a + np.pi) / (np.pi / 6)) % 12 for a in np.arctan2(*(uv[ring] - c).T[::-1])})
    r_in = float(np.percentile(np.linalg.norm(uv[ring] - c, axis=1), 10))      # inner edge of the rim = radius where the inner wall reaches the rim height
    rr = r_range or REV_R_RANGE
    if not (rr[0] <= r_in <= rr[1]) or mad > REV_MAX_CIRC_MAD or arc < REV_MIN_ARC or len(ring) < REV_MIN_RIM_PTS:
        return None, {"status": f"rev:no clean rim circle (R {1e3 * r_in:.0f} mm, mad {1e3 * mad:.1f} mm, arc {arc}/12)", "rim_h_mm": 1e3 * Hr}
    rf = float(np.percentile(np.linalg.norm(fuv - c, axis=1), 98))             # food edge radius: the wall is visible between it and the rim
    rc = np.linalg.norm(uv[cand] - c, axis=1)
    wall = cand[(rc >= rf - 0.003) & (rc < r_in - 0.001) & (h[cand] < Hr - REV_RIM_BAND) & (dfood >= REV_WALL_GAP) & (h[cand] > REV_F_RANGE[0])]   # not under / beside the food (depth smear)
    fl = REV_FLOOR_M
    q, nw = REV_Q_DEFAULT, int(len(wall))
    if (REV_NEED_WALL if need_wall is None else need_wall) and nw < REV_MIN_WALL:       # no visible wall = no profile evidence: decline (band fit / ring support instead)
        return None, {"status": f"rev:{nw} wall points", "rim_h_mm": 1e3 * Hr}
    if nw >= REV_MIN_WALL:        # radial bins of the lower envelope (every radius counts once: the steep wall near the rim holds most points)
        rw, hw = np.linalg.norm(uv[wall] - c, axis=1), h[wall]
        b = ((rw - rw.min()) / REV_BIN).astype(int)
        rb, hb = [], []
        for k in np.unique(b):
            m = b == k
            if m.sum() >= 10:
                rb.append(rw[m].mean())
                hb.append(np.percentile(hw[m], REV_ENV_PCT))
        rb, hb = np.array(rb), np.array(hb)
        if len(rb) >= 3:
            best = (np.inf, fl, q)
            for ff in np.arange(REV_F_RANGE[0], min(REV_F_RANGE[1], hb.min()) + 1e-9, 0.001):
                for qq in REV_Q_GRID:
                    e = float(np.mean(np.abs(hb - (ff + (Hr - ff) * (rb / r_in) ** qq))))
                    if e < best[0]:
                        best = (e, float(ff), float(qq))
            _, fl, q = best
    if max_floor is not None:      # the floor cannot sit above the lowest observed food point
        fl = float(min(fl, max(max_floor, REV_F_RANGE[0])))

    def f(u: np.ndarray) -> np.ndarray:
        x = np.clip(np.linalg.norm(u - c, axis=1) / r_in, 0.0, 1.0)
        return fl + (Hr - fl) * x ** q
    return f, {"status": "ok", "model": "revolution", "prior_profile": bool(nw < REV_MIN_WALL), "rim_h_mm": 1e3 * Hr, "rim_r_mm": 1e3 * r_in, "q": q, "floor_mm": 1e3 * fl, "n_wall": nw, "n_rim": int(len(ring)),
               "circle_mad_mm": 1e3 * mad, "food_edge_r_mm": 1e3 * rf}
