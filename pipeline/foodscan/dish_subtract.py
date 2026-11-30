"""Explicit dish model (opt-in, `run_meal(dish_subtract=True)` / `--dish-subtract`): detect the dish, model the WHOLE dish from its visible parts, use the model as the floor.

`fit_dish(pts, labels, plane, dish_pts, hint)` -> (f, info), f(uv) = inner dish height (m) above the table plane at plan coordinates uv; info["curved"] is True on every model path
(the caller uses f as prism / footprint / carve floor under every item, also for plates; the stock plate path uses a flat plane at the median height instead).
Path "stock" (no dish points) returns the stock result and flag unchanged.

Differences from the stock `dish_surface.dish_surface` (which guesses the dish as "non-food points within 3-6 cm of the food"):
  1. dish points are GIVEN: the SAM 3 plate / bowl / cup points of the mask lift (label 254, `lift.lift_label`), so clutter, hands and table texture near the food are not
     dish, and the rim all round (not only the 6 cm band) is available;
  2. a bowl (rim >= 30 mm, or hinted) is a surface of revolution (rim circle from the full rim ring, wall profile z = f + (H - f)(r/R)^q) and is accepted WITHOUT a visible wall
     (prior q, f): with the dish points known, a rim circle is not a false positive, and a bowl filled to the rim is exactly the case with no wall to see;
  3. the floor f sits at or below the lowest observed food point (the dish cannot be above the food that rests on it);
  4. a plate is the stock band fit (constant / plane / quadratic height field) on the dish points only, used as a curved floor;
  5. optional user hint {"kind": "plate"|"bowl", "diameter_m": rim diameter}: selects the branch and restricts the rim radius to +-15 % of it.
When no dish points exist (no plate/bowl mask, or < MIN_DISH_PTS) the stock `dish_surface` is used (so scans without a dish mask are unchanged).
"""
from __future__ import annotations

import numpy as np
from scipy.spatial import cKDTree

from . import dish_surface as DSU

MIN_DISH_PTS = 400
REV_NEAR_SUB = 0.06


def _stock(pts, labels, plane, why):
    f, info = DSU.dish_surface(pts, labels, plane)
    return f, {**info, "path": "stock", "why": why}      # exactly the stock behaviour (curved only for its own revolution bowls)


def fit_dish(pts: np.ndarray, labels: np.ndarray, plane, dish_pts: np.ndarray | None = None, hint: dict | None = None):
    food = (labels > 0) & (labels < 252)
    if food.sum() < 50:
        return None, {"status": "no food"}
    if dish_pts is None or len(dish_pts) < MIN_DISH_PTS:
        return _stock(pts, labels, plane, f"{0 if dish_pts is None else len(dish_pts)} dish points")
    h_all = plane.height(dish_pts)
    keep = h_all > DSU.H_LO
    if keep.sum() < MIN_DISH_PTS:
        return _stock(pts, labels, plane, "dish points flat on the table")
    D = dish_pts[keep]
    hD = h_all[keep]
    hint = hint or {}
    Hr = float(np.percentile(hD, 98))
    kind = hint.get("kind") or ("bowl" if Hr >= DSU.REV_BOWL_H else "plate")
    hf = plane.height(pts[food])
    hmin = float(np.percentile(hf[hf > 0.002], 1)) if (hf > 0.002).any() else None
    info = {"kind": kind, "rim_h_mm": 1e3 * Hr, "n_dish": int(len(D)), "hint": bool(hint)}
    if kind == "bowl":
        rr = None
        if hint.get("diameter_m"):
            r0 = 0.5 * float(hint["diameter_m"])
            rr = (0.80 * r0, 1.15 * r0)
        f, ri = DSU.revolution_surface(pts, labels, plane, min_rim_h=0.0 if hint.get("kind") == "bowl" else DSU.REV_BOWL_H, cand_pts=D, need_wall=False,
                                       r_range=rr, max_floor=None if hmin is None else hmin - 0.0005)
        if f is not None:
            return f, {**info, **ri, "curved": True, "path": "revolution"}
        info["rev_status"] = ri.get("status")
    # plate (or a bowl without a clean rim circle): stock band fit on the dish points only
    uv, h = plane.project_2d(D), hD
    fuv = plane.project_2d(pts[food])
    tree = cKDTree(fuv[:: max(len(fuv) // 4000, 1)])
    d, _ = tree.query(uv, distance_upper_bound=DSU.NEAR_M)
    sel = (d > DSU.INNER_M) & (d <= DSU.NEAR_M) & (h < DSU.H_HI)
    if sel.sum() < DSU.MIN_PTS:
        return _stock(pts, labels, plane, f"band {int(sel.sum())} dish points")
    f, fi = DSU.fit_surface(uv[sel], h[sel], fuv.mean(0), "auto")
    if fi["scale_mm"] > 1e3 * DSU.MAX_SCALE:
        return _stock(pts, labels, plane, f"band scale {fi['scale_mm']:.1f} mm")
    return f, {**info, **fi, "status": "ok", "curved": True, "path": "band"}
