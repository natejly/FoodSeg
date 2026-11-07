"""Hidden-underside volume completion for items resting on a plane.

`mesh_prism_volume` (volume.py) closes the visible surface straight down to the table (the "envelope"). That
over-counts the wedge where a rounded body curves inward below its widest point, and a fixed per-kind ratio
(density_table.ENVELOPE_RATIO) cannot fit both a round kiwi and a flat-bottomed sweet potato. These small
estimators complete the underside from the visible points instead. All take `pts` (N,3, metres, world) of ONE
item and a `Plane`; volumes are mL. Prototype only: nothing here is wired into run_meal.

    envelope_ratio_volume   env / fixed ratio (baseline)
    adaptive_envelope       env - wedge, wedge from a power-law undercut profile fitted to the lowest observed ring
    mirror_volume           hidden half mirrors the visible profile about the max-width height, clipped at the table
    slice_volume            integrate observed cross-sections (grazing-view points), extrapolate below the lowest ring
    ellipsoid_volume        ellipsoid fit to the visible points, resting on the table ("rest") or clipped by it ("clip"),
                            optionally shrunk by the TSDF fattening
    hull_projection_volume  convex hull of the points plus their projection onto the table
"""
from __future__ import annotations

import numpy as np
from scipy import ndimage
from scipy.optimize import least_squares
from scipy.spatial import ConvexHull

from .volume import Plane

ML = 1e6
CELL = 0.002      # raster cell for cross-section areas (m)
DZ = 0.002        # height bin step (m)
SLAB = 0.002      # slab thickness (m)
MIN_PTS = 25      # points a slab needs to count as observed


def _uvh(pts, plane):
    return plane.project_2d(pts), plane.height(pts)


NSEC = 72         # azimuth sectors for the star-shaped cross-section outline
SEC_FILL = 0.6    # fraction of sectors a slab must populate to count as an observed ring


def _outline(uv, centre, rmin_cap=0.003):
    """Per-sector outline radius of a slab (max radius, pulled in half the slab's radial thickness up to 3 mm:
    the mid-contour of a sloped wall). Empty sectors are interpolated circularly. Returns (r, filled fraction)."""
    d = uv - centre
    sec = ((np.arctan2(d[:, 1], d[:, 0]) + np.pi) / (2 * np.pi) * NSEC).astype(int) % NSEC
    r = np.hypot(d[:, 0], d[:, 1])
    hi, lo = np.full(NSEC, np.nan), np.full(NSEC, np.nan)
    for k in np.unique(sec):
        rk = r[sec == k]
        hi[k], lo[k] = rk.max(), rk.min()
    ok = ~np.isnan(hi)
    if ok.sum() < 3:
        return np.zeros(NSEC), ok.mean()
    out = hi - 0.5 * np.minimum(hi - lo, rmin_cap)
    x = np.arange(NSEC)
    return np.interp(x, x[ok], out[ok], period=NSEC), ok.mean()


def _area_of(r):
    return 0.5 * np.sum(r ** 2) * 2 * np.pi / NSEC


def height_profile(pts: np.ndarray, plane: Plane, dz: float = DZ, slab: float = SLAB) -> dict:
    """Cross-section area per height: `A_slab` (outline of the points inside the slab) and `A_env` (outline of
    everything at or above the bin, i.e. what the envelope assumes). `valid` marks well-observed slabs."""
    uv, h = _uvh(pts, plane)
    centre = uv.mean(0)
    H = float(h.max())
    centers = np.arange(dz / 2, H, dz)
    A_slab, A_env, cnt = np.zeros(len(centers)), np.zeros(len(centers)), np.zeros(len(centers), int)
    fill = np.zeros(len(centers))
    cum = np.zeros(NSEC)
    for i in range(len(centers) - 1, -1, -1):
        m = np.abs(h - centers[i]) < slab / 2
        cnt[i] = m.sum()
        if cnt[i]:
            r, fill[i] = _outline(uv[m], centre)
            A_slab[i] = _area_of(r)
            cum = np.maximum(cum, r)
        A_env[i] = _area_of(cum)
    return {"h": centers, "A_slab": A_slab, "A_env": A_env, "valid": (cnt >= MIN_PTS) & (fill >= SEC_FILL),
            "H": H, "count": cnt}


def _key(p):
    """(first valid index, argmax-width index, A_max) on a 3-bin median-smoothed slab area."""
    v = np.flatnonzero(p["valid"])
    if len(v) == 0:
        return 0, 0, float(p["A_slab"].max())
    A = ndimage.median_filter(p["A_slab"], 3, mode="nearest")
    b = v[0]
    plateau = v[A[v] >= 0.97 * A[v].max()]       # widest-ring plateau: its centre, not a noisy argmax
    s = int(plateau[len(plateau) // 2]) if len(plateau) < 2 or plateau[-1] - plateau[0] + 1 == len(plateau) \
        else int(plateau[np.argmin(np.abs(plateau - plateau.mean()))])
    Amax = float(A[v].max())
    if A[b] >= 0.9 * Amax:      # already near full width at the lowest observed ring: flat-bottomed, nothing to mirror
        s = int(b)
    return int(b), s, Amax


def envelope_ratio_volume(env_ml: float, ratio: float) -> float:
    return env_ml / ratio


def adaptive_envelope(env_ml: float, pts: np.ndarray, plane: Plane, prof: dict | None = None) -> float:
    """env - wedge. Below the widest height h* the section is modelled A(h) = A_max (1 - (1 - h/h*)^k)
    (k=2 sphere, k -> inf flat bottom); k comes from the lowest observed ring A_b at height h_b, and the
    wedge the envelope wrongly fills is A_max h* / (k+1)."""
    p = prof or height_profile(pts, plane)
    b, s, Amax = _key(p)
    hb, hs = p["h"][b], p["h"][s]
    if b >= s or hb >= hs:
        return env_ml
    Ab = float(np.mean(p["A_slab"][b:b + 2]))
    r = np.clip(Ab / Amax, 0.02, 0.999)
    k = np.clip(np.log(1 - r) / np.log(1 - hb / hs), 0.5, 50.0)
    return env_ml - Amax * hs / (k + 1) * ML


def _area_fn(p, b, s, mode):
    """A(h) on a fine grid from observed slabs (+ mirror or linear extrapolation below the lowest ring)."""
    v = np.flatnonzero(p["valid"])
    hv, Av = p["h"][v], ndimage.median_filter(p["A_slab"], 3, mode="nearest")[v]
    H = p["H"]
    hh = np.linspace(0, H, 400)
    obs = lambda x: np.interp(x, hv, Av)
    A = obs(hh)
    hb, hs = p["h"][b], p["h"][s]
    below = hh < hb
    if mode == "mirror" and hs > hb:
        # hidden part below the widest height mirrors the visible part above it
        low = hh < hs
        m = 2 * hs - hh[low]
        A[low] = np.where(m <= H, obs(np.minimum(m, H)), 0.0)
    elif mode == "slice":
        # linear extrapolation of the lowest observed ring, never wider than it, never negative
        if len(v) >= 3:
            sl = (Av[min(2, len(Av) - 1)] - Av[0]) / max(hv[min(2, len(hv) - 1)] - hv[0], 1e-9)
        else:
            sl = 0.0
        A[below] = np.clip(Av[0] - max(sl, 0.0) * (hb - hh[below]), 0.0, Av[0])
    else:
        A[below] = Av[0]
    return hh, A


def mirror_volume(pts: np.ndarray, plane: Plane, prof: dict | None = None) -> float:
    p = prof or height_profile(pts, plane)
    b, s, _ = _key(p)
    hh, A = _area_fn(p, b, s, "mirror")
    return float(np.trapezoid(A, hh) * ML)


def slice_volume(pts: np.ndarray, plane: Plane, prof: dict | None = None) -> float:
    p = prof or height_profile(pts, plane)
    b, s, _ = _key(p)
    hh, A = _area_fn(p, b, s, "slice")
    return float(np.trapezoid(A, hh) * ML)


def _voxel_thin(pts, size=0.002):
    k = np.floor(pts / size).astype(np.int64)
    _, i = np.unique(k, axis=0, return_index=True)
    return pts[i]


def ellipsoid_fit(pts: np.ndarray, plane: Plane, mode: str = "rest") -> dict:
    """Robust ellipsoid (vertical axis fixed, free yaw) fit; mode 'rest' pins the lowest point on the table
    (z0 = c), 'clip' lets the centre sit anywhere in [-c, c] so a flat-bottomed body is a clipped ellipsoid."""
    q = _voxel_thin(pts)
    uv, h = _uvh(q, plane)
    c0 = uv.mean(0)
    w, V = np.linalg.eigh(np.cov((uv - c0).T))
    th0 = np.arctan2(V[1, 1], V[0, 1])
    ext = (uv - c0) @ V
    a0, b0 = np.ptp(ext[:, 1]) / 2, np.ptp(ext[:, 0]) / 2
    H = float(h.max())

    def unpack(x):
        cx, cy, th, a, b, c = x[:6]
        z0 = c if mode == "rest" else x[6]
        return cx, cy, th, a, b, c, z0

    def res(x):
        cx, cy, th, a, b, c, z0 = unpack(x)
        d = uv - [cx, cy]
        xr = np.cos(th) * d[:, 0] + np.sin(th) * d[:, 1]
        yr = -np.sin(th) * d[:, 0] + np.cos(th) * d[:, 1]
        qd = np.sqrt((xr / a) ** 2 + (yr / b) ** 2 + ((h - z0) / c) ** 2)
        return (qd - 1) * (a * b * c) ** (1 / 3)

    best = None
    inits = [[H / 2, H / 2], [0.7 * H, 0.3 * H], [H, 0.0]] if mode == "clip" else [[H / 2]]
    for ini in inits:
        x0 = [c0[0], c0[1], th0, max(a0, 0.01), max(b0, 0.01), *ini]
        lb = [c0[0] - .1, c0[1] - .1, th0 - np.pi, 0.005, 0.005, 0.005] + ([-0.3] if mode == "clip" else [])
        ub = [c0[0] + .1, c0[1] + .1, th0 + np.pi, 0.25, 0.25, 0.4] + ([0.3] if mode == "clip" else [])
        x0 = np.clip(x0, np.array(lb) + 1e-6, np.array(ub) - 1e-6)
        if mode == "clip":
            x0[6] = np.clip(x0[6], -x0[5], x0[5])
        try:
            r = least_squares(res, x0, bounds=(lb, ub), loss="soft_l1", f_scale=0.002, max_nfev=300)
        except Exception:
            continue
        if best is None or r.cost < best.cost:
            best = r
    cx, cy, th, a, b, c, z0 = unpack(best.x)
    return {"c_xy": (cx, cy), "theta": th, "a": a, "b": b, "c": c, "z0": z0, "mode": mode}


def _clipped_volume(e: dict, shrink: float = 0.0) -> float:
    """Volume of the fitted ellipsoid above the table; `shrink` pulls every semi-axis in (TSDF fattening)."""
    a, b, c = max(e["a"] - shrink, 1e-3), max(e["b"] - shrink, 1e-3), max(e["c"] - shrink, 1e-3)
    t = np.clip(-e["z0"] / c, -1, 1)
    return float(a * b * c * np.pi * (2 / 3 - t + t ** 3 / 3) * ML)


def ellipsoid_volume(pts: np.ndarray, plane: Plane, mode: str = "rest", shrink: float = 0.0) -> float:
    return _clipped_volume(ellipsoid_fit(pts, plane, mode), shrink)


def hull_projection_volume(pts: np.ndarray, plane: Plane) -> float:
    h = plane.height(pts)
    base = pts - np.outer(h, plane.normal)
    return float(ConvexHull(np.vstack([pts, base])).volume * ML)


def all_methods(env_ml: float, pts: np.ndarray, plane: Plane) -> dict[str, float]:
    """Every method on one item; `env_ml` is the mesh-prism (or height-map) envelope."""
    prof = height_profile(pts, plane)
    er, ec = ellipsoid_fit(pts, plane, "rest"), ellipsoid_fit(pts, plane, "clip")
    return {
        "envelope": env_ml,
        "env/1.18": envelope_ratio_volume(env_ml, 1.18),
        "env/1.28": envelope_ratio_volume(env_ml, 1.28),
        "adaptive": adaptive_envelope(env_ml, pts, plane, prof),
        "mirror": mirror_volume(pts, plane, prof),
        "slice": slice_volume(pts, plane, prof),
        "ellipsoid_rest": _clipped_volume(er),
        "ellipsoid_clip": _clipped_volume(ec),
        "ellipsoid_clip-0.75": _clipped_volume(ec, 0.00075),
        "ellipsoid_clip-1.5": _clipped_volume(ec, 0.0015),
        "hull_proj": hull_projection_volume(pts, plane),
    }


def _ellipsoid_cloud(a, b, c, z0, n=60000, rng=None):
    rng = rng or np.random.default_rng(0)
    d = rng.normal(size=(n, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    p = d * [a, b, c] + [0, 0, z0]
    return p[p[:, 2] >= 0]       # clip at the table; keep only upper-facing visible part below


CHOSEN_SHRINK = 0.00075    # m; recommended default = ellipsoid_volume(pts, plane, "clip", shrink=CHOSEN_SHRINK)


def demo():
    """Analytic sphere and flat-bottomed half-ellipsoid, seen from above (> 7 mm), fattened by 0.75 mm with 0.5 mm
    noise like TSDF output: the chosen method (clipped ellipsoid fit, shrunk 0.75 mm) must recover the volume to 5 %."""
    pl = Plane(np.array([0.0, 0.0, 1.0]), 0.0)
    rng, f = np.random.default_rng(0), CHOSEN_SHRINK
    out = {}
    for name, (a, b, c, z0) in {"sphere": (0.025,) * 3 + (0.025,), "half_ellipsoid": (0.06, 0.03, 0.028, 0.0)}.items():
        pts = _ellipsoid_cloud(a + f, b + f, c + f, z0)
        pts = pts[pts[:, 2] > 0.007] + rng.normal(0, 0.0005, (len(pts[pts[:, 2] > 0.007]), 3))
        truth = _cap(a, b, c, z0)
        out[name] = (ellipsoid_volume(pts, pl, "clip", shrink=CHOSEN_SHRINK), truth)
        assert abs(out[name][0] / truth - 1) < 0.05, (name, out[name])
    return out


def _cap(a, b, c, z0):
    t = np.clip(-z0 / c, -1, 1)
    return a * b * c * np.pi * (2 / 3 - t + t ** 3 / 3) * ML


def test_chosen_method_recovers_analytic_volumes():
    demo()


if __name__ == "__main__":
    for k, (v, t) in demo().items():
        print(f"{k:15s} truth {t:7.2f}  ellipsoid_clip(shrink 0.75 mm) {v:7.2f} ({100 * (v / t - 1):+.1f}%)")
    print("ok")
