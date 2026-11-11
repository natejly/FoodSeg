"""Hidden-volume (hull excess) estimate for the carved visual hull of ONE item resting on a plane (opt-in, `--carve-hidden-model`).

The carve (volume.carve_item_volume) keeps every voxel no camera sees past. A survivor that is not food lives where no camera has a free
line of sight to it: under overhangs, in undercuts near the table, in concavities the orbit never looks into. That excess is what
`volume.carve_shell_model_ml` leaves (+6..8 % median on MF3D / NV-3D with a 30-50 deg orbit). This module measures, from poses + the
hull alone, where the excess can hide, and estimates how much of it is there.

Exposure: a survivor voxel v is *exposed* to camera c when the straight line from v to c crosses no other survivor voxel (the nearest
survivor on a camera ray survived that camera's test, so it is at or in front of the true surface: anything behind it is unseen).
v is *unobservable* when fewer than `min_votes` cameras expose it (the carve needs min_votes votes to remove a voxel). Interior voxels
are unobservable too, so the unobservable volume is an upper bound on the excess, not an estimate.

Estimators (all subtract from the carved volume that already has the derived shell correction, i.e. use with --carve-shell-model):
  geom  zero parameters. Shape assumption: the hidden surface joins the exposed surface smoothly. The exposed surface points P (exposed
        boundary voxels) span a convex "chord" completion conv(P); survivors outside it form the gap G (the volume between the chord and
        the hull's own cut, which is a tangent envelope). A parabolic (smooth quadratic) profile between a chord and its tangents holds
        2/3 of the chord-tangent region (Archimedes), so 1/3 of G is excess.  excess = G / 3.
        MEASURED: G is ~0 (the carve's own boundary faces are exposed by construction, so conv(P) covers the hull); geom is a no-op, see
        results/error_budget/HULL_EXCESS.md.
  frac  one parameter: excess fraction y = phi x footprint x 1 mm / V, i.e. an underside clearance of phi mm (1.19 mm with all views, 1.56 mm
        with every 2nd view) over the contact footprint; phi fitted on procedural analytic shapes + MF3D dev (an empirical constant, not derived).
  reg   small ridge regression of excess/GT on a handful of features (artefact JSON), fitted on analytic + MF3D dev (never NV-3D).
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

MODEL_PATH = Path(__file__).with_name("hull_excess_model.json")
BAND = 3                 # voxels from the hull boundary whose exposure is ray-marched; deeper voxels are unobservable by definition
GEOM_FRACTION = 1.0 / 3.0  # excess share of the chord-tangent gap for a smooth (quadratic) hidden profile
FEATURES = ["fp_mm", "fU_tot", "fU_b1", "fU_b2", "fU_b3", "fG", "au_frac", "elev_lo", "elev_hi", "n_cam", "aspect", "contact_ratio",
            "fullness", "convexity", "size_cm", "s_over_v_cm"]


def hull_grid(grid) -> np.ndarray:
    """Dense bool survivor grid (nu, nv, nh) from `carve_item_volume(..., interface=True)[1]["grid"]`."""
    keep, cand, occ, ii, jj, nh, uv0, vox = grid
    sub = np.zeros((len(ii), nh), bool)
    sub[cand] = keep
    S = np.zeros(tuple(occ.shape) + (nh,), bool)
    S[ii, jj] = sub
    return S


def exposure(S: np.ndarray, band_mask: np.ndarray, cams_q: np.ndarray) -> np.ndarray:
    """Number of cameras (positions `cams_q` (V, 3) in voxel-index coordinates) with a survivor-free straight line to each voxel of
    `band_mask` (subset of S). Returns an int array over np.argwhere(band_mask)."""
    q = np.argwhere(band_mask).astype(np.float64) + 0.5
    shp = np.array(S.shape)
    e = np.zeros(len(q), np.int32)
    for c in cams_q:
        d = c[None, :] - q
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        # the ray leaves the grid through the top (cameras are above the table, so height only grows)
        up = np.maximum(d[:, 2], 1e-3)
        smax = int(np.ceil(((shp[2] - q[:, 2]) / up).max())) + 1
        smax = min(smax, 600)
        free = np.ones(len(q), bool)
        for s in range(1, smax + 1):
            p = np.floor(q + s * d).astype(np.int64)
            inb = (p >= 0).all(1) & (p < shp).all(1)
            hit = np.zeros(len(q), bool)
            pi = p[inb]
            hit[inb] = S[pi[:, 0], pi[:, 1], pi[:, 2]]
            free &= ~hit
            if not free.any():
                break
        e += free
    return e


def _inside_hull(P: np.ndarray, X: np.ndarray, tol: float = 0.5) -> np.ndarray:
    """Bool (len(X),): X inside the convex hull of P (voxel units, `tol` slack). All False if P is degenerate."""
    from scipy.spatial import ConvexHull, QhullError
    if len(P) < 8:
        return np.zeros(len(X), bool)
    try:
        eq = ConvexHull(P).equations
    except QhullError:
        return np.zeros(len(X), bool)
    out = np.empty(len(X), bool)
    for i in range(0, len(X), 50000):
        out[i:i + 50000] = (X[i:i + 50000] @ eq[:, :3].T + eq[:, 3] <= tol).all(1)
    return out


def hull_features(grid, plane, views, min_votes: int, vox: float | None = None) -> dict:
    """Per-item feature dict (fractions are of the hull volume V; lengths in cm, volumes in mL). See FEATURES and the module docstring.

    `views` = the carving views (poses enter through camera positions only)."""
    from scipy import ndimage
    from scipy.spatial import ConvexHull, QhullError
    S = hull_grid(grid)
    uv0, vox = grid[6], grid[7]
    n = int(S.sum())
    if n < 30:
        return {"V_ml": n * vox ** 3 * 1e6, "ok": 0}
    # distance (voxels) to the nearest non-survivor, the table counts as solid (the contact face is not a free surface)
    pad = np.pad(S, 1, constant_values=False)
    pad[:, :, 0] = True
    dist = ndimage.distance_transform_edt(pad)[1:-1, 1:-1, 1:-1]
    dist[~S] = 0
    u, v = plane.basis()
    cams = np.array([T[:3, 3] for _, T, _ in views])
    cq = np.stack([cams @ u - uv0[0], cams @ v - uv0[1], plane.height(cams)], 1) / vox
    band = S & (dist <= BAND)
    e_b = exposure(S, band, cq)
    idx = np.argwhere(band)
    unexp = e_b < min_votes
    d_b = dist[tuple(idx.T)]
    V = float(n)
    f = {"V_ml": n * vox ** 3 * 1e6, "ok": 1, "n_cam": len(views), "mv": int(min_votes)}
    deep = int((S & (dist > BAND)).sum())
    f["fU_tot"] = (deep + int(unexp.sum())) / V
    for b in (1, 2, 3):
        f[f"fU_b{b}"] = int((unexp & (d_b <= b)).sum()) / V
    # exposed surface P and the convex chord completion
    surf = d_b <= 1
    P = idx[surf & ~unexp].astype(float) + 0.5
    Sall = np.argwhere(S).astype(float) + 0.5
    inside = _inside_hull(P, Sall)
    f["G_ml"] = float((~inside).sum()) * vox ** 3 * 1e6
    f["fG"] = float((~inside).sum()) / V
    # boundary area share that no camera can see (faces of boundary voxels against free space, table excluded)
    nf = np.zeros(S.shape, np.int32)
    nfa = {}                                          # open faces per orientation (side = +-x, +-y; dn = -z; up = +z)
    for ax in range(3):
        for sg in (1, -1):
            o = (S & ~np.roll(pad, -sg, axis=ax)[1:-1, 1:-1, 1:-1]).astype(np.int32)
            nf += o
            nfa["up" if (ax == 2 and sg == 1) else "dn" if ax == 2 else "side"] = nfa.get("up" if (ax == 2 and sg == 1) else "dn" if ax == 2 else "side", 0) + o
    nf_b = nf[tuple(idx[surf].T)]
    ub = unexp[surf]
    f["au_frac"] = float(nf_b[ub].sum()) / max(float(nf_b.sum()), 1.0)
    f["area_cm2"] = float(nf_b.sum()) * (vox * 100) ** 2
    for k2, o in nfa.items():
        f[f"au_{k2}_cm2"] = float(o[tuple(idx[surf].T)][ub].sum()) * (vox * 100) ** 2
    hz = idx[:, 2] + 0.5
    hmax_v = float(np.nonzero(S.any((0, 1)))[0].max() + 1)
    f["fU_low"] = int((unexp & (hz < hmax_v / 3)).sum()) / V
    # camera elevations about the hull centroid
    cen = np.array([(Sall[:, 0].mean() * vox + uv0[0]), (Sall[:, 1].mean() * vox + uv0[1]), Sall[:, 2].mean() * vox])
    rel = np.stack([cams @ u - cen[0], cams @ v - cen[1], plane.height(cams) - cen[2]], 1)
    el = np.degrees(np.arcsin(rel[:, 2] / np.linalg.norm(rel, axis=1)))
    f["elev_lo"], f["elev_hi"] = float(np.percentile(el, 5)), float(np.percentile(el, 95))
    # shape descriptors
    layer = S.sum((0, 1)).astype(float)
    nz = np.nonzero(layer)[0]
    h = (nz.max() + 1) * vox * 100
    fp = float(S.any(2).sum()) * (vox * 100) ** 2
    f["height_cm"], f["footprint_cm2"] = float(h), fp
    f["aspect"] = float(h / np.sqrt(max(fp, 1e-9)))
    f["contact_ratio"] = float(layer[:3].mean() / layer.max())
    f["fullness"] = float(f["V_ml"] / max(fp * h, 1e-9))
    try:
        f["convexity"] = float(n / ConvexHull(Sall[dist[tuple((Sall - 0.5).astype(int).T)] <= 1.0]).volume)
    except QhullError:
        f["convexity"] = 1.0
    f["size_cm"] = float(f["V_ml"] ** (1 / 3))
    f["s_over_v_cm"] = float(f["area_cm2"] / max(f["V_ml"], 1e-9))
    return f


def load_model(path: str | Path | None = None) -> dict:
    return json.loads(Path(path or MODEL_PATH).read_text())


def excess_ml(kind: str, f: dict, carved_ml: float, all_views: bool = False, model: dict | None = None) -> float:
    """Estimated hull excess (mL, >= 0, <= 0.5 x carved) to subtract from `carved_ml` (the derived-shell volume) for estimator `kind` in
    {geom, frac, reg}. frac / reg predict the excess fraction y = carved / truth - 1 and return carved x (1 - 1 / (1 + y)); the artefact holds one
    set of constants per camera set (all_views -> "AC", else "C")."""
    if not f.get("ok"):
        return 0.0
    if kind == "geom":
        x = GEOM_FRACTION * f["G_ml"]
    else:
        m = (model or load_model())["AC" if all_views else "C"]
        if kind == "frac":
            y = m["frac"]["phi"] * (f["footprint_cm2"] * 0.1 / f["V_ml"] if m["frac"]["feature"] == "fp_mm" else f[m["frac"]["feature"]])
            y = float(np.clip(y, 0.0, m["reg"]["cap"]))
        elif kind == "reg":
            r = m["reg"]
            g = dict(f, fp_mm=f["footprint_cm2"] * 0.1 / f["V_ml"])
            z = (np.array([g[k] for k in r["features"]], float) - np.array(r["mean"])) / np.array(r["scale"])
            y = float(np.clip(r["intercept"] + z @ np.array(r["coef"]), 0.0, r["cap"]))
        else:
            raise ValueError(f"unknown hidden model {kind!r}")
        x = carved_ml * (1 - 1 / (1 + y))
    return float(np.clip(x, 0.0, 0.5 * carved_ml))
