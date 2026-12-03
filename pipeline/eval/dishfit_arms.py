"""Dish-surface arms (observed data only): estimators of the support surface under the food, handed to run_meal through its `dish_fn` hook.

Every arm is `fn(pts, labels, plane) -> (f, info)` with f(uv (N,2)) -> height above the table `plane` (m), `info["curved"] = True` (the surface itself is the support:
prism, footprint and carve floor).  Arms never see ground truth.  Shared stages (declared in docs/DISH_SURFACE.md before any arm was scored):

  1. dish points  C: fused points that are not labelled food, 2 mm .. 150 mm above the fitted table plane, within NEAR m (plan) of the food centroid.
  2. axis: the rim ring = C points within RIM_BAND of the rim height (a high percentile of C), robust circle fit (as foodscan.dish_surface._circle, 3 passes of outlier
     rejection) -> centre c and inner rim radius r_in; the axis is the plane normal (variant `tilt`: the normal of a plane fitted to the rim ring, no gravity).
  3. profile: radial bins (BIN m, radius from the axis) of C inside the rim, a low-to-middle percentile of the heights per bin (food bleed lies above the dish, noise is
     symmetric), robust to the points under / beside the food (REV_WALL_GAP of food excluded).
  4. completion under the food: arm specific (a isotonic profile + flat core, b parametric family chosen by fit quality, c non-parametric rotation with angular smoothing).
Fallback: the stock `dish_surface` (info["fallback"] names the reason).  `make_arm(name, rec)` returns (dish_fn).
"""
from __future__ import annotations

import numpy as np
from scipy.spatial import cKDTree

NEAR = 0.22
H_LO, H_HI = 0.002, 0.15
RIM_PCT = 97.0
RIM_BAND = 0.004
MIN_RIM_PTS = 200
MIN_ARC = 4                        # of 12 30-degree sectors (a partial orbit shows only the far inner wall)
BIN = 0.003
FOOD_GAP = 0.004                  # profile points at least this far (plan) from any food point (depth smear at the food edge)
CORE_MIN = 0.003                  # lowest inner floor allowed (m)
R_RANGE = (0.04, 0.25)


class P:
    """Arm hyper-parameters (the DEV-tunable ones are overridden by make_arm from the arm name)."""
    pct = 40.0                    # percentile of heights per radial bin
    min_rim_h = 0.012             # below this the dish is a flat plate (rim not usable)
    tilt = False
    axis_dx = 0.0                 # perturbation tests (realism section): axis offset (m) and tilt (deg; first-order: a ramp of slope tan(tilt) along +u through the centre)
    axis_tilt = 0.0


def _circle(x: np.ndarray):
    A = np.c_[2 * x, np.ones(len(x))]
    c = np.linalg.lstsq(A, (x ** 2).sum(1), rcond=None)[0]
    return c[:2], float(np.sqrt(max(c[2] + c[:2] @ c[:2], 0.0)))


def observe(pts, labels, plane):
    """Shared stage 1: (uv, h, cand idx, dist to food, food uv)."""
    food = (labels > 0) & (labels < 252)
    if food.sum() < 50:
        return None
    uv, h = plane.project_2d(pts), plane.height(pts)
    fuv = uv[food]
    fc = fuv.mean(0)
    tree = cKDTree(fuv[:: max(len(fuv) // 4000, 1)])
    cand = np.nonzero(~food & (h > H_LO) & (h < H_HI) & (np.linalg.norm(uv - fc, axis=1) < NEAR))[0]
    d, _ = tree.query(uv[cand], distance_upper_bound=0.08)
    return uv, h, cand, d, fuv


def find_axis(uv, h, cand, d, pr=P):
    """Stage 2 -> dict(c, r_in, Hr, ring, mad, arc) or (None, reason)."""
    if len(cand) < 500:
        return None, f"{len(cand)} dish points"
    hc = h[cand]
    Hr = float(np.percentile(hc, RIM_PCT))
    ring = cand[hc >= Hr - RIM_BAND]
    if len(ring) < MIN_RIM_PTS:
        return None, f"{len(ring)} rim points"
    for _ in range(4):
        c, R = _circle(uv[ring])
        r = np.linalg.norm(uv[ring] - c, axis=1)
        mad = 1.4826 * float(np.median(np.abs(r - np.median(r))))
        keep = np.abs(r - np.median(r)) < max(3 * mad, 0.003)
        if keep.all():
            break
        ring = ring[keep]
    arc = len({int((a + np.pi) / (np.pi / 6)) % 12 for a in np.arctan2(*(uv[ring] - c).T[::-1])})
    rr_ = np.linalg.norm(uv[ring] - c, axis=1)
    r_in = float(np.percentile(rr_, 10 if arc >= 8 else 50))      # inner rim edge when the ring is closed, else the ring radius at the ring height (partial wall)
    if not (R_RANGE[0] <= r_in <= R_RANGE[1]) or mad > 0.006 or arc < MIN_ARC:
        return None, f"no clean rim circle (R {1e3 * r_in:.0f} mm, mad {1e3 * mad:.1f} mm, arc {arc}/12)"
    return {"c": c, "r_in": r_in, "Hr": Hr, "ring": ring, "mad": mad, "arc": arc}, "ok"


def radial_profile(uv, h, cand, d, ax, pr=P, r_max=None):
    """Stage 3 -> (r bins (K,), z (K,), n (K,)); points inside the rim and away from the food."""
    sel = cand[(d[: len(cand)] >= FOOD_GAP) | ~np.isfinite(d[: len(cand)])]
    c = ax["c"]
    r = np.linalg.norm(uv[sel] - c, axis=1)
    m = r < (ax["r_in"] + 0.002 if r_max is None else r_max)
    sel, r = sel[m], r[m]
    b = (r / BIN).astype(int)
    rb, zb, nb = [], [], []
    for k in np.unique(b):
        mm = b == k
        if mm.sum() >= 8:
            rb.append(r[mm].mean())
            zb.append(np.percentile(h[sel][mm], pr.pct))
            nb.append(int(mm.sum()))
    return np.array(rb), np.array(zb), np.array(nb)


def isotonic_increasing(y: np.ndarray, w: np.ndarray) -> np.ndarray:
    """Weighted pool-adjacent-violators, non-decreasing."""
    v, ww, cnt = [], [], []
    for yi, wi in zip(y, w):
        v.append(float(yi)); ww.append(float(wi)); cnt.append(1)
        while len(v) > 1 and v[-2] > v[-1]:
            t = ww[-2] + ww[-1]
            v[-2] = (v[-2] * ww[-2] + v[-1] * ww[-1]) / t
            ww[-2] = t
            cnt[-2] += cnt[-1]
            v.pop(); ww.pop(); cnt.pop()
    return np.repeat(v, cnt)


# ------------------------------------------------------------------------------------------------------------- completion models (radius -> height)
FLOOR_LO, FLOOR_HI = CORE_MIN, 0.040


def _interp_profile(rb, zi, r_in, Hr):
    """Non-parametric: isotonic profile interpolated over the observed bins, flat core inside the first bin, rim height beyond r_in."""
    def g(r):
        r = np.asarray(r, float)
        z = np.interp(r, rb, zi)
        return np.where(r >= r_in, Hr, np.maximum(z, CORE_MIN))
    return g


def model_pow(rb, zb, nb, r_in, Hr):
    best = (np.inf, None)
    for ff in np.arange(FLOOR_LO, min(FLOOR_HI, max(zb.min(), FLOOR_LO)) + 1e-9, 0.0005):
        for q in np.linspace(1.0, 8.0, 36):
            e = float(np.mean(np.abs(zb - (ff + (Hr - ff) * (rb / r_in) ** q))))
            if e < best[0]:
                best = (e, (ff, q))
    ff, q = best[1]
    return (lambda r: ff + (Hr - ff) * (np.clip(np.asarray(r, float) / r_in, 0, 1)) ** q), best[0], {"model": "pow", "floor_mm": 1e3 * ff, "q": q}


def model_sphere(rb, zb, nb, r_in, Hr):
    best = (np.inf, None)
    for ff in np.arange(FLOOR_LO, min(FLOOR_HI, max(zb.min(), FLOOR_LO)) + 1e-9, 0.0005):
        s = Hr - ff
        if s <= 0.002:
            continue
        rho = (r_in ** 2 + s ** 2) / (2 * s)
        z = ff + rho - np.sqrt(np.maximum(rho ** 2 - rb ** 2, 0))
        e = float(np.mean(np.abs(zb - z)))
        if e < best[0]:
            best = (e, (ff, rho))
    if best[1] is None:
        return None, np.inf, {}
    ff, rho = best[1]
    return (lambda r: ff + rho - np.sqrt(np.maximum(rho ** 2 - np.clip(np.asarray(r, float), 0, r_in) ** 2, 0))), best[0], {"model": "sphere", "floor_mm": 1e3 * ff, "rho_mm": 1e3 * rho}


def model_flatrim(rb, zb, nb, r_in, Hr):
    best = (np.inf, None)
    for ff in np.arange(FLOOR_LO, min(FLOOR_HI, max(zb.min(), FLOOR_LO)) + 1e-9, 0.0005):
        for f0 in np.linspace(0.2, 0.8, 7):
            r0 = f0 * r_in
            for p in (1.0, 1.5, 2.0, 3.0, 4.0):
                x = np.clip((rb - r0) / (r_in - r0), 0, 1)
                e = float(np.mean(np.abs(zb - (ff + (Hr - ff) * x ** p))))
                if e < best[0]:
                    best = (e, (ff, r0, p))
    ff, r0, p = best[1]
    return (lambda r: ff + (Hr - ff) * np.clip((np.asarray(r, float) - r0) / (r_in - r0), 0, 1) ** p), best[0], {"model": "flatrim", "floor_mm": 1e3 * ff, "r0_mm": 1e3 * r0, "p": p}


FAMILIES = {"pow": (model_pow, 2), "sphere": (model_sphere, 1), "flatrim": (model_flatrim, 3)}
LAMBDA = 0.0003                    # complexity penalty per parameter in the selection score (m of mean abs bin error)


def fallback_stock(pts, labels, plane, why, rec=None):
    import foodscan.dish_surface as DSU
    f, info = DSU.dish_surface(pts, labels, plane)
    if f is None:
        return (lambda q: np.zeros(len(q))), {"status": "fallback-stock-none", "fallback": why, "curved": True}
    return f, {**{k: v for k, v in info.items() if k != "f"}, "fallback": why, "curved": True}


def _perturb(ax, pr):
    if pr.axis_dx:
        ax = {**ax, "c": ax["c"] + np.array([pr.axis_dx, 0.0])}
    return ax


def build(arm: str, pts, labels, plane, pr=P):
    o = observe(pts, labels, plane)
    if o is None:
        return fallback_stock(pts, labels, plane, "no food")
    uv, h, cand, d, fuv = o
    ax, why = find_axis(uv, h, cand, d, pr)
    if ax is None:
        return fallback_stock(pts, labels, plane, "axis:" + why)
    if ax["Hr"] < pr.min_rim_h:
        return fallback_stock(pts, labels, plane, f"rim {1e3 * ax['Hr']:.0f} mm below {1e3 * pr.min_rim_h:.0f}")
    ax = _perturb(ax, pr)
    rb, zb, nb = radial_profile(uv, h, cand, d, ax, pr)
    if len(rb) < 4:
        return fallback_stock(pts, labels, plane, f"{len(rb)} profile bins")
    c, r_in, Hr = ax["c"], ax["r_in"], ax["Hr"]
    zi = isotonic_increasing(zb, nb.astype(float))
    info = {"status": "ok", "curved": True, "rim_h_mm": 1e3 * Hr, "rim_r_mm": 1e3 * r_in, "n_bins": int(len(rb)), "r_min_obs_mm": 1e3 * float(rb.min()), "arc": ax["arc"], "rim_mad_mm": 1e3 * ax["mad"]}
    if arm.startswith("a"):
        g = _interp_profile(rb, zi, r_in, Hr)
        info["model"] = "iso"
    else:
        scores = {}
        for nm, (fn, npar) in FAMILIES.items():
            g_, e, inf = fn(rb, zb, nb, r_in, Hr)
            if g_ is not None:
                scores[nm] = (e + LAMBDA * npar, g_, inf, e)
        nm = min(scores, key=lambda k: scores[k][0])
        g = scores[nm][1]
        info.update(scores[nm][2], fit_mae_mm=1e3 * scores[nm][3], all_fits={k: 1e3 * v[3] for k, v in scores.items()})
        if arm.startswith("c"):                              # symmetry completion: observed profile where it exists, the family only inside the first observed bin
            a_ = _interp_profile(rb, zi, r_in, Hr)
            r0 = float(rb.min())
            core = float(g(np.array([r0]))[0])
            off = float(a_(np.array([r0]))[0]) - core         # make the family meet the observed profile at the first bin

            def g2(r, a_=a_, g=g, r0=r0, off=off):
                r = np.asarray(r, float)
                return np.where(r >= r0, a_(r), g(r) + off)
            g = g2
            info["model"] = "sym+" + info["model"]

    sl = float(np.tan(np.radians(pr.axis_tilt)))

    def f(u, g=g, c=c):
        u = np.asarray(u)
        return g(np.linalg.norm(u - c, axis=1)) + (sl * (u[:, 0] - c[0]) if sl else 0.0)
    info["c"] = [float(c[0]), float(c[1])]
    return f, info


# ---------------------------------------------------------------------------------------------------------------- arm e: thin foods, local offset
THIN_N0, THIN_CLIP = 300.0, 0.004
RING_IN, RING_OUT, OTHER_GAP = 0.003, 0.012, 0.004


def with_item_offsets(f, pts, labels, plane, T: float):
    """f + a vertical offset delta_i under every thin item i (median height above f below T): the shrunk median of (ring height - f) over the non-food points 3-12 mm outside the
    item, >= 4 mm from other food.  The ring shares the item's sensor offset (same depth bias, same registration), the dish prior stabilises it where the ring is thin."""
    from eval.dishfit_gt import CELL, footprint
    uv, h = plane.project_2d(pts), plane.height(pts)
    food = (labels > 0) & (labels < 252)
    ids = [int(i) for i in np.unique(labels[food]) if (labels == i).sum() >= 50]
    nf = np.nonzero((~food) & (h > H_LO) & (h < H_HI))[0]
    trees = {i: cKDTree(uv[labels == i][::3]) for i in ids}
    keys_all, delta_all, info = [], [], {}
    lo = uv.min(0) - 0.05
    for i in ids:
        m = labels == i
        ht = float(np.median(h[m] - f(uv[m])))
        info[i] = {"h_above_mm": 1e3 * ht}
        if ht >= T:
            continue
        d, _ = trees[i].query(uv[nf], distance_upper_bound=RING_OUT)
        ring = nf[(d >= RING_IN) & (d <= RING_OUT)]
        if len(ring) == 0:
            continue
        for j in ids:
            if j != i:
                ring = ring[trees[j].query(uv[ring], distance_upper_bound=OTHER_GAP)[0] > OTHER_GAP]
        e = h[ring] - f(uv[ring])
        e = e[np.abs(e) < 0.008]
        if len(e) < 30:
            continue
        dl = float(np.clip(np.median(e) * len(e) / (len(e) + THIN_N0), -THIN_CLIP, THIN_CLIP))
        cells, _ = footprint(uv[m][h[m] > 0.001])
        k = np.floor((cells - lo) / CELL).astype(np.int64)
        keys_all.append(k[:, 0] * 1000003 + k[:, 1])
        delta_all.append(np.full(len(k), dl))
        info[i].update(delta_mm=1e3 * dl, n_ring=int(len(e)))
    if not keys_all:
        return f, info
    keys, dl = np.concatenate(keys_all), np.concatenate(delta_all)
    o = np.argsort(keys)
    keys, dl = keys[o], dl[o]

    def f2(q):
        q = np.asarray(q)
        k = np.floor((q - lo) / CELL).astype(np.int64)
        kk = k[:, 0] * 1000003 + k[:, 1]
        j = np.clip(np.searchsorted(keys, kk), 0, len(keys) - 1)
        return f(q) + np.where(keys[j] == kk, dl[j], 0.0)
    return f2, info


def _stock_base(pts, labels, plane):
    return fallback_stock(pts, labels, plane, "stock base")


def make_arm(name: str, rec: dict):
    """name = base[_pXX][_dxN][_rimN][_thinT]; base: a | b | c | s (the stock fit as base, curved).  pXX percentile, dxN axis offset (mm), tlN axis tilt (deg, first order), rimN min rim height (mm), offN / offmN a global vertical offset of +N / -N mm (sensitivity arm), thinT arm e threshold (mm)."""
    parts = name.split("_")
    pr = type("PP", (P,), {})
    thin, off = None, 0.0
    for s in parts[1:]:
        if s.startswith("thin"):
            thin = float(s[4:]) / 1000.0
        elif s.startswith("p") and s[1:].isdigit():
            pr.pct = float(s[1:])
        elif s.startswith("dx"):
            pr.axis_dx = float(s[2:]) / 1000.0
        elif s.startswith("rim"):
            pr.min_rim_h = float(s[3:]) / 1000.0
        elif s.startswith("tl"):
            pr.axis_tilt = float(s[2:])
        elif s.startswith("off"):
            off = float(s[3:].replace("m", "-")) / 1000.0

    def fn(pts, labels, plane):
        f, info = _stock_base(pts, labels, plane) if parts[0] == "s" else build(parts[0], pts, labels, plane, pr)
        if thin is not None:
            f, ti = with_item_offsets(f, pts, labels, plane, thin)
            info = {**info, "thin": {str(k): v for k, v in ti.items()}}
        if off:
            f0 = f
            f = lambda q, f0=f0, off=off: f0(q) + off                # noqa: E731
            info = {**info, "offset_mm": 1e3 * off}
        rec["arm_info"] = {k: v for k, v in info.items() if k != "f"}
        return f, info
    return fn
