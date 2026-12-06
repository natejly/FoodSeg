"""par_rc_anatomy: stage 2a of track PAR/recon, "the anatomy of the short extents" (docs/RECON_ANATOMY.md).  Section 0 of that document is the planner's declaration; this docstring is the worker's
reading where that text is silent or ambiguous.  It is committed BEFORE any cell runs on the cluster, and a later change is a dated note in the document, not an edit of this text.

What it does.  For every declared cell of one scene it loads the item's lift points P, the item plane and the true surface samples Q through MAIN's own code path (the code of track MAIN/s3dfit at commit
505ec6de, IMPORTED from a deployed copy of that archive and never re-implemented: `s3dfit_data.load_cell` / `registration`, `s3deasy_oext.true_item`, `s3dfit_leak.LeakGuard`; the arithmetic of
`s3dfit_ceil_run.extent_of_cell`), and measures where the lift points sit relative to the true surface.  It measures and selects nothing.  Cells: capture T0 only (T6 waits for MAIN's "STAGE 1a DONE"), sensors
ip (iphone_v2) and v3b (lidar_v3b), GT masks at rungs B and NP, the chain's masks at rung B (the 276 cells of MAIN's extent_rows.csv).  DEV scenes only (`check_cell`).

    python -u par_rc_anatomy.py run     --cells CELLS --stock STOCK --views VIEWS --out OUT [--scenes a,b] [--shard i/n] [--code-commit-file F]     one JSON per cell under OUT/cells/<celltag>/<scene>.json
    python -u par_rc_anatomy.py collect --out OUT --csv FILE                                                                                      one CSV row per cell (run locally on the fetched JSON files)

Readings (R1 to R9; all lengths below are along the plane normal n unless "horizontal"; z(x) = x . n + d_item is the height above the item plane raised by the dish offset, d_item = d - dz as MAIN's `item_plane`):
R1  Inputs, exactly as MAIN's extent diagnostics: P = `make_item(run1).P` (lift points of the item, more than 2 mm above the item plane, within 15 cm of their median), Pall = every lift point with the item's label,
    Q = the true surface samples of the true item (`gt/points.npz`, label = the one id below 252 of `gt.json`) put into the frame of run1 (rung B: `registration` = the trimmed ICP of the run's fused cloud onto the
    true samples, x_run = (x_true - t) R; rung NP: identity).  The horizontal basis is `extent_scale_rel`'s (u2, v2), the long axis ax is the first right singular vector of P's horizontal coordinates, ay the second.
R2  The three-term split.  hM = max z(Q) - min z(Q) (MAIN's `np.ptp(Q @ n)`), hP = the 99th percentile of z(P) (MAIN's).  With zT_max, zT_min the extreme heights of the true samples and zP_max, zP_p99 those of the
    lift points: T1 = zT_max - zP_max (true top minus lift maximum), T2 = zP_max - zP_p99 (lift maximum minus lift 99th percentile, never negative), T3 = - zT_min (the base term).  Then hM - hP = T1 + T2 + T3 to
    rounding (asserted on every cell).  The declaration's "height of the lowest true sample above the raised plane, with its sign" is zT_min itself (also stored); it enters the sum with a minus sign, so a POSITIVE
    T3 means the lowest true sample lies BELOW the raised plane (it adds to hM and to the deficit) and a negative T3 that the true base is above the raised plane.  Also stored: the true top (max and 99th percentile
    of z(Q)) against the lift maximum, 99.9th and 99th percentile.
R3  Depth bias.  The top height of the true surface at a horizontal position = the highest true sample within 1 mm horizontally (a 2-D ball in the (u2, v2) coordinates); a lift point with no true sample within
    1 mm has no value (counted in `n_top_undefined`).  bias(p) = z(p) - top height, so negative = the point sits below the true top surface.  The nearest true sample q*(p) is the 3-D nearest neighbour.  A true sample
    is "top-facing" if it is within 0.5 mm of the highest true sample within 1 mm horizontally of it (it excludes the underside and the steep walls of a closed solid).  Two points of the declaration are ambiguous for
    a closed solid whose samples cover the whole surface, and are read as follows:
      cap  (the upper cap, "true surface height in the top 20 % of the item"): q*(p) is top-facing and z(q*) >= zT_min + 0.8 hM.  The point's own height is not used (it is the biased quantity); the nearest true
           sample stands for "the true surface at the point", and the top-facing condition keeps the wall points of a box-like item (whose envelope height is the rim's) out of the cap.
      flat (the near-horizontal true surface, "the true samples within 2 mm horizontally span less than 1 mm in height"): q*(p) is top-facing and the true samples within 2 mm (3-D) of q* span less than 1 mm in
           height.  The literal reading (all samples within a horizontal 2 mm disc) would count the underside and exclude every closed solid thicker than 1 mm.
    Labelled extras, not in the declaration: capflat = cap and flat; capenv = the literal envelope reading of the cap (the top height at the point's horizontal position in the top 20 %); all = every lift point with a
    defined top height (wall points are measured against the rim above them, so this set is contaminated on items with steep sides); the bias in the five height bins of z(q*); and a NULL CONTROL: the same
    measure z(q) - top height applied to a random subset (8000, seed 0) of the true samples themselves, for the true samples that are top-facing and in the cap (`null_cap`) or top-facing and near-horizontal
    (`null_flat`).  A lift that sat exactly on the true surface would give about this null (never positive; a slope makes it a little negative, about -0.1 to -0.3 mm on a dome), so bias minus null is the
    depth bias net of the envelope rule.  Per set: n, 10th, 25th, 50th, 75th and 90th percentile.  The unsigned nearest distance of every lift point to the true samples (3-D), the same percentiles, for all
    points and for the cap set.
R4  Outline.  LP, WP (MAIN's: 2nd to 98th percentile range of P along ax, ay, divided by 0.96) and LM, WM (range of Q along the same axes).  The footprint of the lift points along an axis has three readings, because a
    few stray lift points far outside the item (2 of 7000 on a clean cell, up to 2 % on a noisy one) decide the raw extremes: (1) MAIN's footprint [primary, `L_end_*`, `W_end_*`]: the interval of length LP (the
    extent MAIN's scale step uses) centred on the middle of the 2nd to 98th percentile range; (2) the trimmed footprint [extra, `Lt_end_*`]: the 0.5th to 99.5th percentile range; (3) the raw footprint [extra, `Lr_end_*`]:
    the minimum to the maximum.  The shortfall at an end = the footprint's end moved toward the inside minus the true extreme: positive = the lift footprint falls short of the true footprint at that end, negative = it
    exceeds it.  The sign of an axis vector is arbitrary, so the two ends are stored as `_a`, `_b` (axis direction) and as mean / smaller / larger.  The two ends of reading (1) add up to LM - LP.  Also stored: LM - LP and WM - WP.
R5  Sampling.  n_P, n_Pall, the median 3-D nearest-neighbour spacing of P, the share of the true upper cap (true samples with z >= zT_min + 0.8 hM) that has a point of P within 2 mm (3-D), and MAIN's `cover_2mm`
    (all true samples against Pall; an extra gate quantity).
R6  Context.  Item height (= hM), true volume (`gt.json`), the volume of the convex hull of the true samples and the convexity V_true / V_hull of it (the category and MAIN's own convexity come from MAIN's rows,
    joined at table time), the run's own numbers where `run.json` stores them: `sigma_mm` of its carve record, `sigma_hat_mm` of its pose refinement (rung B only), the plane tilt, the dish offset dz, the pipeline's own
    item heights, and the registration residual.
R7  Identity gate (done at table time against MAIN's `results/s3dfit/ceil/extent_rows.csv` at commit 505ec6de): hP, LP, WP (and, as extra checks, hM, LM, WM, the ratios, s_ext, cover_2mm, n_P, n_Pall) of every cell
    equal MAIN's to a relative difference below 1e-6.  The job also stores MAIN's own `extent_diag` output of the same arrays (`main`) next to this module's recomputation (`anat`).
R8  Extras on the top and on the percentile step (labelled): T1 is split at the highest lift point p*: T1a = zT_max - top height at p* (the true peak lies elsewhere than under the highest lift point), T1b = top
    height at p* - zP_max (the highest lift point's own depth bias, positive = below the surface); T1a + T1b = T1.  hP_surf = the 99th percentile of the top height taken at the lift points' horizontal positions (the
    hP the points would have if they sat exactly on the true top surface); hM - hP = (hM - hP_surf) + (hP_surf - hP) splits the deficit into a part due to WHERE the points are (positions, and the base) and a part
    due to HOW DEEP they sit.  The base term is the error of the raised plane: with dz_used = the dish offset the item plane was raised by (stored in `ctx`, d_item = d - dz), T3 = dz_used - h_base, where
    h_base = the height of the lowest true sample above the run's own, unraised plane; h_base = dz_used - T3 is derived at table time.
R10 A1.1 (added 2026-12-06 14:00 CST at MAIN's request): the SIGNED distance of every lift point p to the true surface, d = (p - q) . n with q the nearest true sample (3-D) and n the outward unit normal of the
    true surface at q; negative = inside the object.  `gt/points.npz` carries no normals (its members are `xyz` and `label`), so n is estimated (`surface_normals`: the smallest eigenvector of the covariance of the
    24 nearest true samples of q; reliable if the surface variation l0 / (l0 + l1 + l2) is below 0.03) and oriented outward by a ray test (`orient_outward`: from q along each of +n and -n, points at 2 to 300 mm in
    steps of 1.5 mm, a ray is blocked if a true sample is within 1.2 mm of one of its points; the direction that is free while the other is blocked is outward; both free = a part thinner than 2 mm, both blocked =
    a concavity: the orientation is uncertain; "both free" happens for a part thinner than about 1 mm).  Points with an uncertain orientation or an unreliable normal take no part in the signed statistics; their share is stored (`sd_uncertain_share`, and its two
    parts `sd_ambiguous_share`, `sd_unreliable_share`).  Regions by the angle between n and the plane normal: top-facing (below 30 degrees), side-facing (above 60 degrees, as written: it includes down-facing
    normals, whose share is stored as `sd_share_down`), between, and all oriented points.  Per cell and region: n, 10th, 25th, 50th, 75th, 90th percentile (`sd_<region>_*`) and the region's share.  Unit-tested
    on a sphere and a box.  A uniform inward shift of the lift points gives the same negative d in every region; a bias of the top alone gives d on the top-facing points only.
R9  Limits.  Truth is the 0.5 mm sample set (heights are limited by that spacing, a few tenths of a mm on a slope); at rung B the true samples are placed by a rigid registration of the run's whole fused cloud,
    so a vertical offset common to the cloud is absorbed by it (and is not in the bias); the lift points are those of ONE capture (T0, 24 frames).
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import csv
import json
import math
import sys
import time
import traceback
from pathlib import Path

import numpy as np
from scipy.spatial import ConvexHull, cKDTree

MAIN_COMMIT = "505ec6de7e247c18739272a5e4af80783d57dbc4"
FORBIDDEN = range(996000, 998000)                # the sealed block of scenes
RUNGS_OF = {"gt": ("B", "NP"), "sam": ("B",)}    # as MAIN's `t0_cells`
CAP_FRAC = 0.80                                  # the upper cap: the top 20 % of the item height
TOP_R_M = 1.0e-3                                 # top height: the highest true sample within 1 mm horizontally
TOP_FACING_TOL_M = 0.5e-3                        # a true sample is top-facing if within 0.5 mm of that envelope
PATCH_R_M = 2.0e-3                               # near-horizontal: the true samples within 2 mm of the nearest sample ...
FLAT_SPAN_M = 1.0e-3                             # ... span less than 1 mm in height
COVER_R_M = 2.0e-3                               # coverage tolerance (MAIN's CELL_TOL_M)
NULL_N = 8000                                    # true samples drawn (seed 0) for the null control of the depth bias
KN_NORMAL, SIGMA_MAX = 24, 0.03                  # A1.1: plane fit over the 24 nearest true samples; the normal is reliable if the surface variation l0 / (l0 + l1 + l2) is below 0.03
RAY_T0_M, RAY_STEP_M, RAY_T_MAX_M, RAY_R_M = 2.0e-3, 1.5e-3, 0.30, 1.2e-3   # A1.1: the outward ray test: points at 2 mm to 300 mm in steps of 1.5 mm, blocked if a true sample is within 1.2 mm
COS_TOP, COS_SIDE = math.cos(math.radians(30.0)), math.cos(math.radians(60.0))   # A1.1: top-facing below 30 degrees, side-facing above 60 degrees (angle between the outward normal and the plane normal)
MM = 1.0e3
PCTS = (("p10", 10), ("q25", 25), ("med", 50), ("q75", 75), ("p90", 90))
GATE_KEYS = ("hP", "hM", "LP", "LM", "WP", "WM", "r_h", "r_L", "r_W", "s_ext", "cover_2mm", "n_P", "n_Pall")
HQ_EDGES = (0.0, 0.2, 0.4, 0.6, 0.8, 1.0 + 1e-9)


# ------------------------------------------------------------------------------------------------------------------------------ geometry
def horizontal_basis(n) -> tuple[np.ndarray, np.ndarray]:
    """(u2, v2): the horizontal basis of `eval.s3deasy_fit.extent_scale_rel`."""
    n = np.asarray(n, float)
    u2 = np.cross(n, [1, 0, 0] if abs(n[0]) < .9 else [0, 1, 0])
    u2 = u2 / np.linalg.norm(u2)
    return u2, np.cross(n, u2)


def _ball_extrema(tree: cKDTree, vals: np.ndarray, pts: np.ndarray, r: float, chunk: int = 20000) -> tuple[np.ndarray, np.ndarray]:
    """For every row of `pts` the maximum and the minimum of `vals` over the points of `tree` within distance r; NaN where there is none."""
    k = len(pts)
    mx, mn = np.full(k, np.nan), np.full(k, np.nan)
    for a in range(0, k, chunk):
        for i, ii in enumerate(tree.query_ball_point(pts[a:a + chunk], r)):
            if len(ii):
                v = vals[ii]
                mx[a + i], mn[a + i] = v.max(), v.min()
    return mx, mn


def surface_normals(Q: np.ndarray, tree: cKDTree, idx: np.ndarray, k: int = KN_NORMAL) -> tuple[np.ndarray, np.ndarray]:
    """A1.1.  Plane fit over the k nearest true samples of the samples `idx` of Q: (unit normals (m, 3), sign arbitrary; surface variation l0 / (l0 + l1 + l2), 0 for a plane, about 0.1 at an edge)."""
    _, nb = tree.query(Q[idx], k=k)
    X = Q[nb]
    X = X - X.mean(1, keepdims=True)
    w, V = np.linalg.eigh(np.einsum("mki,mkj->mij", X, X) / k)
    return V[:, :, 0], w[:, 0] / np.maximum(w.sum(1), 1e-30)


def orient_outward(Q: np.ndarray, tree: cKDTree, idx: np.ndarray, nrm: np.ndarray) -> np.ndarray:
    """A1.1.  The outward test: from the sample q = Q[idx] along each of +nrm and -nrm, points at 2 mm to 300 mm in steps of 1.5 mm; a ray is blocked if a true sample lies within 1.2 mm of one of its points.
    +1 where +nrm is outward (it is free and -nrm is blocked), -1 where -nrm is outward, 0 where the test cannot tell (both free: a part thinner than about 1 mm, whose far side lies outside the radius of the
    first ray point, or both blocked: a concavity)."""
    ts = np.arange(RAY_T0_M, RAY_T_MAX_M, RAY_STEP_M)
    base = Q[idx]
    blocked = []
    for s in (1.0, -1.0):
        hit = np.zeros(len(idx), bool)
        for a in range(0, len(ts), 50):
            act = np.flatnonzero(~hit)
            if not len(act):
                break
            T = ts[a:a + 50]
            pts = base[act, None, :] + s * nrm[act, None, :] * T[None, :, None]
            d, _ = tree.query(pts.reshape(-1, 3), distance_upper_bound=RAY_R_M)
            hit[act] = np.isfinite(d).reshape(len(act), len(T)).any(1)
        blocked.append(hit)
    out = np.zeros(len(idx))
    out[~blocked[0] & blocked[1]] = 1.0
    out[blocked[0] & ~blocked[1]] = -1.0
    return out


def _percentiles(prefix: str, a: np.ndarray, out: dict, scale: float = MM, unit: str = "_mm") -> None:
    """n and the five percentiles of the finite values of `a` (scaled to mm) into `out` under `<prefix>_n`, `<prefix>_<tag><unit>`."""
    a = np.asarray(a, float)
    a = a[np.isfinite(a)]
    out[f"{prefix}_n"] = int(len(a))
    for tag, q in PCTS:
        out[f"{prefix}_{tag}{unit}"] = float(np.percentile(a, q)) * scale if len(a) else float("nan")


def anatomy(P, Pall, Q, n, d, cap_frac: float = CAP_FRAC) -> dict:
    """The measures of docs/RECON_ANATOMY.md 0.5 (readings R1 to R8 of the module docstring) for one cell: lift points P (N, 3), all lift points of the item Pall, true samples Q (K, 3) in the SAME frame, plane (n, d_item).
    Quantities named like MAIN's rows (hP, hM, LP, LM, WP, WM, r_*, s_ext, cover_2mm) are in metres, every other length is in mm (suffix `_mm`)."""
    P, Pall, Q = (np.asarray(x, float) for x in (P, Pall, Q))
    n, d = np.asarray(n, float), float(d)
    u2, v2 = horizontal_basis(n)
    zP, zQ = P @ n + d, Q @ n + d
    xyP = np.stack([P @ u2, P @ v2], 1)
    xyQ = np.stack([Q @ u2, Q @ v2], 1)
    out: dict = {}

    # --- MAIN's extents, recomputed here with the arithmetic of `extent_scale_rel` and `extent_diag` (the identity gate compares them with MAIN's rows)
    vt = np.linalg.svd(xyP - xyP.mean(0), full_matrices=False)[2]
    ax, ay = vt[0], vt[1]
    hP = float(np.percentile(zP, 99))
    LP = float(np.ptp(np.percentile(xyP @ ax, [2, 98])) / 0.96)
    WP = float(np.ptp(np.percentile(xyP @ ay, [2, 98])) / 0.96)
    hM, LM, WM = float(np.ptp(Q @ n)), float(np.ptp(xyQ @ ax)), float(np.ptp(xyQ @ ay))
    out.update(hP=hP, hM=hM, LP=LP, LM=LM, WP=WP, WM=WM, r_h=hP / hM, r_L=LP / LM, r_W=WP / WM, s_ext=float(np.sqrt((hP / hM) * (LP / LM))),
               n_P=int(len(P)), n_Pall=int(len(Pall)), n_true=int(len(Q)))
    tP, tQ3, tQ2 = cKDTree(P), cKDTree(Q), cKDTree(xyQ)
    out["cover_2mm"] = float((cKDTree(Pall).query(Q)[0] <= COVER_R_M).mean())

    # --- 1. top and base (R2)
    zT_max, zT_min, zT_p99 = float(zQ.max()), float(zQ.min()), float(np.percentile(zQ, 99))
    zP_max, zP_p999, zP_p99 = float(zP.max()), float(np.percentile(zP, 99.9)), float(np.percentile(zP, 99))
    out.update(item_height_mm=hM * MM, zT_max_mm=zT_max * MM, zT_p99_mm=zT_p99 * MM, zT_min_mm=zT_min * MM, zP_max_mm=zP_max * MM, zP_p999_mm=zP_p999 * MM, zP_p99_mm=zP_p99 * MM,
               dtop_max_mm=(zT_max - zP_max) * MM, dtop_p999_mm=(zT_max - zP_p999) * MM, dtop_p99_mm=(zT_max - zP_p99) * MM, dtop99_p99_mm=(zT_p99 - zP_p99) * MM)
    T1, T2, T3 = zT_max - zP_max, zP_max - zP_p99, -zT_min
    deficit = hM - hP
    out.update(deficit_mm=deficit * MM, T1_mm=T1 * MM, T2_mm=T2 * MM, T3_mm=T3 * MM, split_resid_mm=(deficit - T1 - T2 - T3) * MM)
    if abs(deficit - T1 - T2 - T3) > 1e-9:
        raise AssertionError(f"the three terms do not add up: {deficit} vs {T1 + T2 + T3}")

    # --- 2. depth bias (R3): the top height at each lift point's horizontal position, the nearest true sample and its properties
    zTopP, _ = _ball_extrema(tQ2, zQ, xyP, TOP_R_M)
    bias = zP - zTopP
    fin = np.isfinite(bias)
    out["n_top_undefined"] = int((~fin).sum())
    dist, istar = tQ3.query(P)
    uq, inv = np.unique(istar, return_inverse=True)
    zTopQ_u, _ = _ball_extrema(tQ2, zQ, xyQ[uq], TOP_R_M)
    facing = (zQ[uq] >= zTopQ_u - TOP_FACING_TOL_M)[inv]
    span_u = np.array([np.ptp(zQ[ii]) for ii in tQ3.query_ball_point(Q[uq], PATCH_R_M)])
    flat = (span_u < FLAT_SPAN_M)[inv]
    zstar = zQ[istar]
    lo = zT_min + cap_frac * hM
    cap = facing & (zstar >= lo) & fin
    flt = facing & flat & fin
    sets = {"cap": cap, "flat": flt, "capflat": cap & flt, "capenv": fin & (zTopP >= lo), "all": fin}
    for name, m in sets.items():
        _percentiles(f"bias_{name}", bias[m], out)
    _percentiles("dist_all", dist, out)
    _percentiles("dist_cap", dist[cap], out)
    frac = (zstar - zT_min) / hM
    ok = facing & fin
    for k in range(5):
        m = ok & (frac >= HQ_EDGES[k]) & (frac < HQ_EDGES[k + 1])
        out[f"bias_hq{k}_n"] = int(m.sum())
        out[f"bias_hq{k}_med_mm"] = float(np.median(bias[m])) * MM if m.any() else float("nan")

    # --- the null control of R3: the same envelope measure on true samples themselves (a random subset of the true samples; a lift that sat exactly on the true surface would give about this, a slope makes it a little negative)
    sub = np.arange(len(Q)) if len(Q) <= NULL_N else np.random.default_rng(0).choice(len(Q), NULL_N, replace=False)
    zt_s, _ = _ball_extrema(tQ2, zQ, xyQ[sub], TOP_R_M)
    fac_s = zQ[sub] >= zt_s - TOP_FACING_TOL_M
    flat_s = np.array([np.ptp(zQ[ii]) for ii in tQ3.query_ball_point(Q[sub], PATCH_R_M)]) < FLAT_SPAN_M
    nb = zQ[sub] - zt_s
    _percentiles("null_cap", nb[fac_s & (zQ[sub] >= lo)], out)
    _percentiles("null_flat", nb[fac_s & flat_s], out)

    # --- A1.1: the signed distance of every lift point to the true surface, by region of the surface it sits next to (normals estimated from the true samples, oriented outward by the ray test)
    nrm, sigma = surface_normals(Q, tQ3, uq)
    ori = orient_outward(Q, tQ3, uq, nrm)
    n_out = nrm * ori[:, None]
    ok = ((sigma < SIGMA_MAX) & (ori != 0))[inv]
    sd = np.einsum("ij,ij->i", P - Q[istar], n_out[inv])
    cz = n_out[inv] @ (n / np.linalg.norm(n))
    regions = {"top": ok & (cz > COS_TOP), "side": ok & (cz < COS_SIDE), "mid": ok & (cz <= COS_TOP) & (cz >= COS_SIDE), "all": ok}
    for name, m in regions.items():
        _percentiles(f"sd_{name}", sd[m], out)
        out[f"sd_share_{name}"] = float(m.sum() / ok.sum()) if ok.any() else float("nan")
    out["sd_share_down"] = float((ok & (cz < -0.5)).sum() / ok.sum()) if ok.any() else float("nan")
    out["sd_uncertain_share"] = float(1.0 - ok.mean())
    out["sd_ambiguous_share"] = float((ori[inv] == 0).mean())
    out["sd_unreliable_share"] = float((sigma[inv] >= SIGMA_MAX).mean())

    # --- R8 extras: where the top is lost, and where the p99 is lost
    ip = int(np.argmax(zP))
    top_p = zTopP[ip]
    out["T1a_mm"] = (zT_max - top_p) * MM if np.isfinite(top_p) else float("nan")
    out["T1b_mm"] = (top_p - zP_max) * MM if np.isfinite(top_p) else float("nan")
    hP_surf = float(np.percentile(zTopP[fin], 99)) if fin.any() else float("nan")
    out.update(hP_surf_mm=hP_surf * MM, E2_positions_mm=(hM - hP_surf) * MM, E2_depth_mm=(hP_surf - hP) * MM)

    # --- 3. outline (R4): three footprints of the lift points along an axis; the ends are signed distances to the true extremes, positive = the lift footprint falls short
    for tag, sp, sq in (("L", xyP @ ax, xyQ @ ax), ("W", xyP @ ay, xyQ @ ay)):
        p2, p98 = np.percentile(sp, [2, 98])
        pt_lo, pt_hi = np.percentile(sp, [0.5, 99.5])
        half = (p98 - p2) / 0.96 / 2
        mid = (p2 + p98) / 2
        for pre, lo_p, hi_p in ((tag, mid - half, mid + half), (tag + "t", pt_lo, pt_hi), (tag + "r", sp.min(), sp.max())):
            a_, b_ = (lo_p - sq.min()) * MM, (sq.max() - hi_p) * MM
            out.update({f"{pre}_end_a_mm": float(a_), f"{pre}_end_b_mm": float(b_), f"{pre}_end_mean_mm": float((a_ + b_) / 2), f"{pre}_end_min_mm": float(min(a_, b_)), f"{pre}_end_max_mm": float(max(a_, b_))})
    out.update(LP_mm=LP * MM, LM_mm=LM * MM, WP_mm=WP * MM, WM_mm=WM * MM, L_short_mm=(LM - LP) * MM, W_short_mm=(WM - WP) * MM)

    # --- 4. sampling (R5)
    out["nn_med_mm"] = float(np.median(tP.query(P, k=2)[0][:, 1])) * MM if len(P) > 1 else float("nan")
    capQ = Q[zQ >= lo]
    out["cap_n_true"] = int(len(capQ))
    out["cap_cover_2mm"] = float((tP.query(capQ)[0] <= COVER_R_M).mean()) if len(capQ) else float("nan")
    return out


# ------------------------------------------------------------------------------------------------------------------------------ cells
def check_cell(c: dict, captures=("T0",)) -> None:
    """DEV, T0, GT or chain masks, a scene folder that is not under any forbidden tree; anything else stops the run."""
    s = c["scene"].lstrip("s")
    if s.isdigit() and int(s) in FORBIDDEN:
        raise PermissionError(f"scene {c['scene']} belongs to the sealed block s996000-s997999")
    if c["split"] != "DEV":
        raise PermissionError(f"cell {c['celltag']} {c['scene']} is not a DEV cell ({c['split']}): this stage never runs a TEST cell")
    if c["capture"] not in captures:
        raise PermissionError(f"cell {c['celltag']}: capture {c['capture']} is not run by this stage (T0 only; T6 waits for MAIN's STAGE 1a DONE)")
    if c["masks"] not in RUNGS_OF:
        raise ValueError(f"unexpected mask source of {c['celltag']}: {c['masks']}")
    sd = str(c["scan_dir"])
    if "/s3dfit" in sd or "/test" in sd or "c2_" in sd:
        raise PermissionError(f"scan folder {sd} is under a forbidden tree")


def select_cells(cells: list[dict]) -> list[dict]:
    """The cells of this stage (MAIN's `t0_cells`): GT masks at rungs B and NP, the chain's masks at rung B."""
    return [c for c in cells if c["capture"] == "T0" and c["rung"] in RUNGS_OF[c["masks"]]]


def find_values(obj, key: str, parent: str | None = None, _p: str | None = None):
    """Every value of `key` in a nested JSON object (with the name of its parent, when `parent` is given)."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == key and (parent is None or _p == parent):
                yield v
            yield from find_values(v, key, parent, k)
    elif isinstance(obj, list):
        for v in obj:
            yield from find_values(v, key, parent, _p)


def run_context(run_dir: str, iid: int) -> dict:
    """The run's own numbers (docs R6): carve sigma, pose-refinement sigma_hat, plane tilt, dish offset and the pipeline's own item heights; NaN where the run stores none."""
    nan = float("nan")
    j = json.loads((Path(run_dir) / "run.json").read_text())

    def first(key, parent=None):
        for v in find_values(j, key, parent):
            if isinstance(v, (int, float)):
                return float(v)
        return nan
    row = next((it for it in (j.get("items") or []) if int(it.get("id", -1)) == int(iid)), {}) or {}
    sl = row.get("support_local") or {}
    return {"carve_sigma_mm": first("sigma_mm", "carve"), "sigma_hat_mm": first("sigma_hat_mm"), "plane_tilt_deg": first("tilt_deg", "plane"), "dish_h_med_mm": first("h_med_mm", "dish_surface"),
            "dish_dz_mm": float(sl["dish_dz_mm"]) if sl.get("dish_dz_mm") is not None else (float(sl["dz_mm"]) if sl.get("dz_mm") is not None else nan),
            "pipe_height_mm": float(row["height_mm"]) if row.get("height_mm") is not None else nan, "pipe_height_max_mm": float(row["height_max_mm"]) if row.get("height_max_mm") is not None else nan}


def cell_record(c: dict, iid: int, stock: Path) -> dict:
    """Load one cell through MAIN's code path and measure it (the body of `s3dfit_ceil_run.extent_of_cell`, plus the anatomy)."""
    from eval import s3dfit_ceil as C
    from eval import s3dfit_data as D
    from eval import s3deasy_oext as O
    scan_dir = Path(c["scan_dir"])
    cell = D.load_cell(Path(stock), c["celltag"], c["scene"], iid)
    run = cell.run1
    ti = O.true_item(scan_dir)
    z = np.load(scan_dir / "gt/points.npz")
    Qtrue = z["xyz"][z["label"] == ti["id"]].astype(float)
    R, t, info = D.registration(scan_dir, c["rung"], D.run_cloud(cell.dirs["run1"]), run["n"], run["d"])
    Qrun = (Qtrue - t) @ R
    Pall = run["xyz"][run["lab"] == int(iid)].astype(float)
    item = cell.item
    main = C.extent_diag(item.P, item.n, item.d, Qrun, Pall, D.camera_centres(run))
    anat = anatomy(item.P, Pall, Qrun, item.n, item.d)
    bad = {k: (anat[k], main[k]) for k in ("hP", "hM", "LP", "LM", "WP", "WM") if abs(anat[k] - main[k]) > 1e-9 * max(abs(main[k]), 1e-12)}
    hull_ml = float(ConvexHull(Qtrue).volume) * 1e6
    ctx = {"true_vol_ml": float(ti["volume_ml"]), "hull_ml": hull_ml, "convexity": float(ti["volume_ml"]) / hull_ml, "gt_id": int(ti["id"]), "registration": info,
           "dz_used_mm": float(run["d"] - item.d) * MM, **run_context(cell.dirs["run1"], iid)}      # dz_used = the dish offset the item plane of this cell was raised by (d_item = d - dz)
    return {"celltag": c["celltag"], "scene": c["scene"], "sensor": c["sensor"], "rung": c["rung"], "masks": c["masks"], "capture": c["capture"], "iid": int(iid), "dirs": cell.dirs,
            "anat": anat, "main": {k: (None if v is None else float(v)) for k, v in main.items()}, "ctx": ctx, "internal_mismatch": bad}


def write_json(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(obj, default=float))
    os.replace(tmp, path)


def run(a) -> int:
    from eval import s3dfit_data as D
    from eval import s3dfit_leak as L
    cells = D.read_cells(a.cells)
    for c in cells:
        check_cell(c)
    cells = select_cells(cells)
    scenes = sorted({c["scene"] for c in cells})
    if a.scenes:
        p = Path(a.scenes)
        keep = set(p.read_text().split()) if p.is_file() else set(a.scenes.split(","))
        scenes = [s for s in scenes if s in keep]
    i, n = (int(x) for x in a.shard.split("/"))
    scenes = scenes[i::n]
    commit = Path(a.code_commit_file).read_text().strip() if a.code_commit_file else ""
    print(f"par_rc_anatomy run: {len(scenes)} scenes {scenes[:3]}.. of shard {i}/{n}, out {a.out}", flush=True)
    nerr = 0
    try:
        for scene in scenes:
            for c in (x for x in cells if x["scene"] == scene):
                out = Path(a.out) / "cells" / c["celltag"] / f"{scene}.json"
                if out.exists():
                    continue
                t0 = time.time()
                try:
                    ids = D.view_item_ids(a.views, c["masks"], scene)
                    if len(ids) != 1:
                        raise ValueError(f"item ids {ids} in the views of {c['masks']} {scene} (expected exactly one)")
                    with L.LeakGuard(f"anat {c['celltag']} {scene}") as gd:
                        rec = cell_record(c, ids[0], a.stock)
                    rec.update(leak=gd.receipt(), seconds=round(time.time() - t0, 1), code_commit=commit, main_commit=MAIN_COMMIT)
                    write_json(out, rec)
                    an = rec["anat"]
                    print(c["celltag"], scene, f"{rec['seconds']:.0f}s hP {an['hP']:.4f} hM {an['hM']:.4f} T1 {an['T1_mm']:.2f} T2 {an['T2_mm']:.2f} T3 {an['T3_mm']:.2f} bias_cap {an['bias_cap_med_mm']:.2f} mm",
                          f"mismatch {sorted(rec['internal_mismatch'])}" if rec["internal_mismatch"] else "", f"files={rec['leak']['n_files']}", flush=True)
                except L.LeakError:
                    raise
                except Exception:                                                                    # noqa: BLE001
                    nerr += 1
                    print("FAIL", c["celltag"], scene, flush=True)
                    traceback.print_exc()
                    write_json(Path(a.out) / "_errors" / f"{c['celltag']}__{scene}.json", {"celltag": c["celltag"], "scene": scene, "tb": traceback.format_exc()[-1500:]})
    except L.LeakError:
        print("LEAK", flush=True)
        traceback.print_exc()
        return 4
    print(f"done: {nerr} errors", flush=True)
    return 1 if nerr else 0


# ------------------------------------------------------------------------------------------------------------------------------ collect
ID_COLS = ("capture", "celltag", "scene", "sensor", "masks", "rung", "iid")


def flatten(rec: dict) -> dict:
    """One CSV row of a cell record: the id columns, `anat` as is, `main_*`, `ctx_*` (the registration record as `reg_*`), the leak receipt summary."""
    row = {k: rec[k] for k in ID_COLS}
    row.update(rec["anat"])
    row.update({f"main_{k}": v for k, v in rec["main"].items()})
    for k, v in rec["ctx"].items():
        if k == "registration":
            row.update({f"reg_{kk}": vv for kk, vv in v.items() if isinstance(vv, (int, float))})
        else:
            row[f"ctx_{k}"] = v
    lk = rec.get("leak") or {}
    row.update(leak_ok=int(lk.get("guard") == "on" and lk.get("violations", 1) == 0), leak_n_files=lk.get("n_files"), internal_mismatch=",".join(sorted(rec.get("internal_mismatch") or {})),
               seconds=rec.get("seconds"), code_commit=rec.get("code_commit"), main_commit=rec.get("main_commit"))
    return row


def collect(out_dir: Path, csv_path: Path) -> int:
    rows = [flatten(json.loads(p.read_text())) for p in sorted(Path(out_dir).glob("cells/*/*.json"))]
    if not rows:
        print("collect: no cell JSON found", file=sys.stderr)
        return 1
    cols: list[str] = []
    for r in rows:
        cols += [k for k in r if k not in cols]
    Path(csv_path).parent.mkdir(parents=True, exist_ok=True)
    with open(csv_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    nerr = len(list((Path(out_dir) / "_errors").glob("*.json"))) if (Path(out_dir) / "_errors").exists() else 0
    print(f"collect: {len(rows)} cells, {len(cols)} columns, {nerr} error files -> {csv_path}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="mode", required=True)
    r = sub.add_parser("run")
    r.add_argument("--cells", type=Path, required=True)
    r.add_argument("--stock", type=Path, required=True)
    r.add_argument("--views", type=Path, required=True)
    r.add_argument("--out", type=Path, required=True)
    r.add_argument("--scenes", default="", help="comma list of scenes, or a file with one scene per line")
    r.add_argument("--shard", default="0/1", help="i/n: this task takes the scenes [i::n] of the sorted scene list")
    r.add_argument("--code-commit-file", default="")
    c = sub.add_parser("collect")
    c.add_argument("--out", type=Path, required=True)
    c.add_argument("--csv", type=Path, required=True)
    a = ap.parse_args(argv)
    return run(a) if a.mode == "run" else collect(a.out, a.csv)


if __name__ == "__main__":
    sys.exit(main())
