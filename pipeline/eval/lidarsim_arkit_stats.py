#!/usr/bin/env python3
"""ARKitScenes iPad-LiDAR measurement code (lidarsim task).

Measures, on matched frames of the ARKitScenes *upsampling* subset (iPad Pro LiDAR 256x192 `lowres_depth`
+ `confidence` + 1920x1440 wide RGB + `highres_depth` projected from Faro laser-scan meshes), the properties a
LiDAR emulator has to reproduce:

  (a) error vs reference as a function of range, incidence angle (reference normals) and distance to reference
      depth edges
  (b) cross-edge depth profile (foreground/background bleed in px and mm) and whether the lowres depth edge
      location follows RGB edges
  (c) spatial-frequency response (cross-spectral transfer function + band-pass bump survival)
  (d) confidence-level fractions and what confidence correlates with
  (e) temporal / spatial correlation of the error on the dense raw sequences (pose-warped)

IMPORTANT: this is ROOM-SCALE data (ranges 0.3-5 m, mostly 1-3 m, indoor rooms), NOT close-range (0.2-0.5 m)
plate data.  Numbers must not be transplanted to plates without that caveat.

Standalone (numpy / scipy / PIL only; no repo imports): run as `python -I lidarsim_arkit_stats.py ...` from a
directory that is NOT the data directory.  The data are untrusted: only standard PNG / text loaders are used.

Layout expected (as produced by the Apple zips):
  ROOT/<vid>/{wide,lowres_depth,highres_depth,confidence}/<vid>_<ts>.png
  INTR/<vid>/lowres_wide_intrinsics/<vid>_<ts>.pincam   (+ INTR/<vid>/lowres_wide.traj)
  SEQ/<vid>/{lowres_depth,highres_depth,confidence}/...  (raw dense sequences, for (e))
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
import os
import sys
import time

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

LOW_W, LOW_H = 256, 192
HI_W, HI_H = 1920, 1440
SC = HI_W / LOW_W  # 7.5

RANGE_EDGES = [0.3, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 5.0, 1e9]
ANGLE_EDGES = [0, 15, 30, 45, 60, 70, 80, 90.01]
EDIST_EDGES = [0, 1, 2, 3, 5, 8, 1e9]  # lowres px; bin 0 = the edge pixels themselves (dist 0)
STEP_THR_M = 0.10  # block max-min of the reference above this marks a lowres "edge pixel"


# ----------------------------------------------------------------------------------------------------------
# loaders
# ----------------------------------------------------------------------------------------------------------
def load_depth_png(path: str) -> np.ndarray:
    """16-bit (or int32-mode) millimetre PNG -> float32 metres, 0 -> nan."""
    a = np.array(Image.open(path)).astype(np.float32) / 1000.0
    a[a <= 0] = np.nan
    return a


def load_rgb(path: str) -> np.ndarray:
    return np.array(Image.open(path).convert("RGB"))


def load_conf(path: str) -> np.ndarray:
    return np.array(Image.open(path)).astype(np.uint8)


def stem_ts(stem: str) -> float:
    return float(stem.split("_")[-1])


def parse_pincam(path: str):
    w, h, fx, fy, cx, cy = [float(x) for x in open(path).read().split()]
    return dict(w=w, h=h, fx=fx, fy=fy, cx=cx, cy=cy)


class Intrinsics:
    """Nearest-timestamp lookup of lowres_wide pincam files for one video; fallback to a median/constant K."""

    def __init__(self, folder: str | None, fallback=(256, 192, 212.75, 212.75, 124.385, 94.686)):
        self.ts, self.files = np.zeros(0), []
        if folder and os.path.isdir(folder):
            fs = sorted(glob.glob(os.path.join(folder, "*.pincam")))
            self.files = fs
            self.ts = np.array([stem_ts(os.path.basename(f)[:-7]) for f in fs])
        self.fallback = dict(zip(["w", "h", "fx", "fy", "cx", "cy"], fallback))

    def at(self, ts: float, tol=0.05):
        if len(self.ts):
            i = int(np.argmin(np.abs(self.ts - ts)))
            if abs(self.ts[i] - ts) <= tol:
                return parse_pincam(self.files[i]), True
        return self.fallback, False


def load_frame(scene_dir: str, stem: str):
    """-> dict(rgb[1440,1920,3] uint8 | None, low[192,256] m (nan invalid), hi[1440,1920] m (nan invalid), conf)."""
    d = {}
    p = os.path.join(scene_dir, "wide", stem + ".png")
    d["rgb"] = load_rgb(p) if os.path.exists(p) else None
    d["low"] = load_depth_png(os.path.join(scene_dir, "lowres_depth", stem + ".png"))
    d["hi"] = load_depth_png(os.path.join(scene_dir, "highres_depth", stem + ".png"))
    d["conf"] = load_conf(os.path.join(scene_dir, "confidence", stem + ".png"))
    assert d["low"].shape == (LOW_H, LOW_W) and d["hi"].shape == (HI_H, HI_W) and d["conf"].shape == (LOW_H, LOW_W)
    return d


def read_traj(path: str):
    """lowres_wide.traj rows: ts, rotvec(3), t(3).  Returns ts[N], R[N,3,3], t[N,3] (as stored)."""
    a = np.loadtxt(path)
    ts, rv, t = a[:, 0], a[:, 1:4], a[:, 4:7]
    R = np.stack([rodrigues(v) for v in rv])
    return ts, R, t


def rodrigues(v):
    th = float(np.linalg.norm(v))
    if th < 1e-12:
        return np.eye(3)
    k = np.asarray(v) / th
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(th) * K + (1 - np.cos(th)) * K @ K


# ----------------------------------------------------------------------------------------------------------
# geometry / resampling helpers
# ----------------------------------------------------------------------------------------------------------
def _resize_box(a: np.ndarray, w: int, h: int) -> np.ndarray:
    return np.array(Image.fromarray(a.astype(np.float32), mode="F").resize((w, h), Image.BOX))


def box_down(a: np.ndarray, w=LOW_W, h=LOW_H, min_frac=0.0):
    """Valid-weighted area average of a (nan = invalid) to (h, w).  Returns (mean, valid_fraction)."""
    v = np.isfinite(a)
    num = _resize_box(np.where(v, a, 0.0), w, h)
    fr = _resize_box(v.astype(np.float32), w, h)
    with np.errstate(invalid="ignore", divide="ignore"):
        m = num / fr
    m[fr <= max(min_frac, 1e-6)] = np.nan
    return m, fr


def lowres_edge_map(hi: np.ndarray, thr=STEP_THR_M):
    """Lowres maps from the reference: (edge bool = block range > thr, block range, block min, block max)."""
    big = np.where(np.isfinite(hi), hi, -np.inf)
    sml = np.where(np.isfinite(hi), hi, np.inf)
    mx = ndi.maximum_filter(big, size=8)
    mn = ndi.minimum_filter(sml, size=8)
    ys = np.clip(np.round((np.arange(LOW_H) + 0.5) * SC - 0.5).astype(int), 0, HI_H - 1)
    xs = np.clip(np.round((np.arange(LOW_W) + 0.5) * SC - 0.5).astype(int), 0, HI_W - 1)
    mx, mn = mx[np.ix_(ys, xs)], mn[np.ix_(ys, xs)]
    ok = np.isfinite(mx) & np.isfinite(mn) & (mx > 0) & (mn < np.inf)
    rng = np.where(ok, mx - mn, 0.0)
    # a footprint touching an invalid hole next to a valid surface is not a depth step: only finite ranges count
    mxn = np.where(ok, mx, np.nan)
    mnn = np.where(ok, mn, np.nan)
    return rng > thr, rng, mnn, mxn


def edge_distance(edge: np.ndarray) -> np.ndarray:
    if not edge.any():
        return np.full(edge.shape, 99.0, np.float32)
    return ndi.distance_transform_edt(~edge).astype(np.float32)


def ref_normals_lowres(hi: np.ndarray, K_low: dict, down=4):
    """Incidence-angle cosine |n . ray| of the reference surface, on the lowres grid.

    Normals from finite differences (+-2 px) of the back-projected reference point cloud at 1/down hi-res,
    pixels next to depth steps (> 0.10 m) are rejected; then averaged per lowres pixel and renormalised."""
    w, h = HI_W // down, HI_H // down
    z, _ = box_down(hi, w, h, min_frac=0.5)
    s = w / K_low["w"]  # intrinsics scale lowres -> this grid
    fx, fy, cx, cy = K_low["fx"] * s, K_low["fy"] * s, K_low["cx"] * s, K_low["cy"] * s
    u, v = np.meshgrid(np.arange(w) + 0.5, np.arange(h) + 0.5)
    P = np.stack([(u - cx) / fx * z, (v - cy) / fy * z, z], -1)
    dx = P[:, 4:] - P[:, :-4]
    dy = P[4:, :] - P[:-4, :]
    dx = dx[2:-2, :]
    dy = dy[:, 2:-2]
    n = np.cross(dx, dy)
    nn = np.linalg.norm(n, axis=-1, keepdims=True)
    with np.errstate(invalid="ignore", divide="ignore"):
        n = n / nn
    zc = z[2:-2, 2:-2]
    # reject depth steps in the stencil
    stp = (np.abs(dx[..., 2]) > 0.10) | (np.abs(dy[..., 2]) > 0.10)
    ray = P[2:-2, 2:-2] / np.linalg.norm(P[2:-2, 2:-2], axis=-1, keepdims=True)
    flip = (n * ray).sum(-1) > 0
    n[flip] *= -1  # face the camera
    bad = ~np.isfinite(n).all(-1) | stp
    n[bad] = np.nan
    full = np.full((h, w, 3), np.nan, np.float32)
    full[2:-2, 2:-2] = n
    comps = [box_down(full[..., i], LOW_W, LOW_H)[0] for i in range(3)]
    nl = np.stack(comps, -1)
    nlen = np.linalg.norm(nl, axis=-1)
    uu, vv = np.meshgrid(np.arange(LOW_W) + 0.5, np.arange(LOW_H) + 0.5)
    rl = np.stack([(uu - K_low["cx"]) / K_low["fx"], (vv - K_low["cy"]) / K_low["fy"], np.ones_like(uu)], -1)
    rl /= np.linalg.norm(rl, axis=-1, keepdims=True)
    with np.errstate(invalid="ignore", divide="ignore"):
        cos = np.abs((nl * rl).sum(-1)) / nlen
    cos[nlen < 0.5] = np.nan
    return np.clip(cos, 0, 1).astype(np.float32)


def grad_mag(a: np.ndarray) -> np.ndarray:
    """Central-difference gradient magnitude, nan where any neighbour is invalid."""
    gx = np.full(a.shape, np.nan, np.float32)
    gy = np.full(a.shape, np.nan, np.float32)
    gx[:, 1:-1] = 0.5 * (a[:, 2:] - a[:, :-2])
    gy[1:-1, :] = 0.5 * (a[2:, :] - a[:-2, :])
    return np.hypot(gx, gy)


# ----------------------------------------------------------------------------------------------------------
# summary statistics with scene-clustered bootstrap
# ----------------------------------------------------------------------------------------------------------
def basic_stats(e: np.ndarray) -> dict:
    e = e[np.isfinite(e)]
    if e.size == 0:
        return dict(n=0)
    a = np.abs(e)
    med = float(np.median(e))
    return dict(n=int(e.size), bias=float(e.mean()), median=med, mae=float(a.mean()),
                rmse=float(np.sqrt((e ** 2).mean())), rstd_mad=float(1.4826 * np.median(np.abs(e - med))),
                p95_abs=float(np.percentile(a, 95)))


def cluster_boot_ci(scene: np.ndarray, fn_sums, B=500, seed=0):
    """Scene-clustered bootstrap of a ratio-of-sums statistic.

    fn_sums(mask) -> 1D array of additive sufficient statistics for the rows selected by mask.
    Returns function-of-sums evaluated per bootstrap replicate via the returned closure."""
    ids = np.unique(scene)
    per = np.stack([fn_sums(scene == i) for i in ids])  # (n_scenes, k)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(ids), size=(B, len(ids)))
    return per, per[idx].sum(1), per.sum(0)  # per-scene sums, per-replicate sums, total sums


def _ci(vals):
    vals = np.asarray(vals)
    vals = vals[np.isfinite(vals)]
    if vals.size == 0:
        return [float("nan"), float("nan")]
    return [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))]


def binned_error_table(e, x, edges, scene, B=500):
    """Per-bin n / bias / MAE / RMSE with 95% scene-clustered bootstrap CIs, plus median/MAD/p95."""
    rows = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = np.isfinite(e) & np.isfinite(x) & (x >= lo) & (x < hi)
        r = dict(lo=float(lo), hi=float(hi) if hi < 1e8 else None)
        r.update(basic_stats(e[m]))
        if m.sum() > 20 and len(np.unique(scene[m])) > 1:
            ee, ss = e[m].astype(np.float64), scene[m]
            per, rep, tot = cluster_boot_ci(ss, lambda k: np.array([k.sum(), ee[k].sum(), np.abs(ee[k]).sum(),
                                                                  (ee[k] ** 2).sum()]), B=B)
            r["bias_ci"] = _ci(rep[:, 1] / rep[:, 0])
            r["mae_ci"] = _ci(rep[:, 2] / rep[:, 0])
            r["rmse_ci"] = _ci(np.sqrt(rep[:, 3] / rep[:, 0]))
            r["n_scenes"] = int(per.shape[0])
        rows.append(r)
    return rows


def corr_sums(x, y):
    return np.array([len(x), x.sum(), y.sum(), (x * x).sum(), (y * y).sum(), (x * y).sum()])


def corr_from_sums(s):
    n, sx, sy, sxx, syy, sxy = s.T if s.ndim == 2 else s
    cov = sxy / n - sx / n * sy / n
    vx = sxx / n - (sx / n) ** 2
    vy = syy / n - (sy / n) ** 2
    with np.errstate(invalid="ignore", divide="ignore"):
        return cov / np.sqrt(vx * vy), cov / vx


def clustered_corr(x, y, scene, B=500, seed=0):
    ok = np.isfinite(x) & np.isfinite(y)
    x, y, scene = x[ok].astype(np.float64), y[ok].astype(np.float64), scene[ok]
    if len(x) < 10:
        return dict(n=int(len(x)))
    r, b = corr_from_sums(corr_sums(x, y))
    ids = np.unique(scene)
    per = np.stack([corr_sums(x[scene == i], y[scene == i]) for i in ids])
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(ids), size=(B, len(ids)))
    rr, bb = corr_from_sums(per[idx].sum(1))
    return dict(n=int(len(x)), r=float(r), slope=float(b), r_ci=_ci(rr), slope_ci=_ci(bb), n_scenes=int(len(ids)))


def spearman(x, y, max_n=400000, seed=0):
    from scipy.stats import spearmanr
    ok = np.isfinite(x) & np.isfinite(y)
    x, y = x[ok], y[ok]
    if len(x) > max_n:
        i = np.random.default_rng(seed).choice(len(x), max_n, replace=False)
        x, y = x[i], y[i]
    if len(x) < 10 or np.std(x) == 0 or np.std(y) == 0:
        return float("nan")
    return float(spearmanr(x, y)[0])


# ----------------------------------------------------------------------------------------------------------
# (b) cross-edge profile
# ----------------------------------------------------------------------------------------------------------
def detect_vertical_steps(ref: np.ndarray, rows: np.ndarray, thr=0.15, plate_std=0.03):
    """Step edges across x in the given rows of a hi-res reference (nan invalid).

    Plateaus: left pixels [b-20, b-4], right [b+3, b+19] around the boundary b (between pixel b-1 and b).
    Both must be (nearly) fully valid and flat, and mean differ by > thr.  Sub-pixel boundary = centroid of
    |d/dx| within +-5 px.  Returns arrays (row, b_star, mL, mR) -- one entry per step."""
    R = ref[rows]
    H, W = R.shape
    v = np.isfinite(R)
    z = np.where(v, R, 0.0).astype(np.float64)
    P = np.concatenate([np.zeros((H, 1)), np.cumsum(z, 1)], 1)
    Q = np.concatenate([np.zeros((H, 1)), np.cumsum(z * z, 1)], 1)
    N = np.concatenate([np.zeros((H, 1)), np.cumsum(v, 1)], 1)
    b = np.arange(20, W - 20 + 1)
    L0, L1, R0, R1 = b - 20, b - 3, b + 3, b + 20  # half-open [L0, L1), [R0, R1)  -> 17 px each
    nl, nr = N[:, L1] - N[:, L0], N[:, R1] - N[:, R0]
    with np.errstate(invalid="ignore", divide="ignore"):
        ml = (P[:, L1] - P[:, L0]) / nl
        mr = (P[:, R1] - P[:, R0]) / nr
        vl = (Q[:, L1] - Q[:, L0]) / nl - ml ** 2
        vr = (Q[:, R1] - Q[:, R0]) / nr - mr ** 2
    good = (nl >= 16) & (nr >= 16) & (np.sqrt(np.maximum(vl, 0)) < plate_std) & \
           (np.sqrt(np.maximum(vr, 0)) < plate_std) & (np.abs(mr - ml) > thr)
    # sub-pixel centroid candidates
    d1 = np.zeros((H, W))
    d1[:, 1:] = np.abs(np.where(v[:, 1:] & v[:, :-1], z[:, 1:] - z[:, :-1], 0.0))
    ys, bi = np.nonzero(good)
    if ys.size == 0:
        e = np.zeros(0)
        return e.astype(int), e, e, e
    b0 = b[bi]
    win = b0[:, None] + np.arange(-5, 6)[None]  # d1[x] is the jump between x-1 and x -> boundary at x
    w = d1[ys[:, None], win]
    tot = w.sum(1)
    with np.errstate(invalid="ignore", divide="ignore"):
        bstar = (w * win).sum(1) / tot
    keep = (tot > thr * 0.5) & (b0 == np.floor(bstar + 0.5).astype(int))
    ys, bi, bstar = ys[keep], bi[keep], bstar[keep]
    return ys, bstar, ml[ys, bi], mr[ys, bi]


def collect_profiles(low, ref_lr, hi, rgb_gray, ys_rows, k_max=4, thr=0.15, rng=None, max_edges=3000):
    """Collect oriented cross-edge profiles along x for one frame.

    low, ref_lr: (192,256) lowres depth / box-downsampled reference; hi: (1440,1920) reference.
    ys_rows: hi-res row index per lowres row (centres).  Returns dict of flat arrays."""
    nlow_rows = low.shape[0]
    rows_all = np.concatenate([ys_rows - 3, ys_rows, ys_rows + 3])
    rows_all = np.clip(rows_all, 0, hi.shape[0] - 1)
    yy, bs, mL, mR = detect_vertical_steps(hi, rows_all, thr=thr)
    if yy.size == 0:
        return None
    # yy indexes rows_all; r = lowres row, which = 0 (above) 1 (centre) 2 (below)
    which = yy // nlow_rows
    r = yy - which * nlow_rows
    cen = which == 1
    # consistency with the +-3 rows
    key = lambda rr, bb: (rr.astype(np.int64) * 4000 + np.round(bb).astype(np.int64))
    kc = key(r[cen], bs[cen])
    ka, kb = key(r[which == 0], bs[which == 0]), key(r[which == 2], bs[which == 2])

    def near(k, kset):
        ok = np.zeros(len(k), bool)
        for dlt in range(-2, 3):
            ok |= np.isin(k + dlt, kset)
        return ok

    good = near(kc, ka) & near(kc, kb)
    r_c, b_c, mL_c, mR_c = r[cen][good], bs[cen][good], mL[cen][good], mR[cen][good]
    if r_c.size == 0:
        return None
    if r_c.size > max_edges:
        sel = (rng or np.random.default_rng(0)).choice(r_c.size, max_edges, replace=False)
        r_c, b_c, mL_c, mR_c = r_c[sel], b_c[sel], mL_c[sel], mR_c[sel]
    flip = mL_c > mR_c  # foreground (nearer, smaller depth) on the right -> mirror so fg is on the left
    fg = np.minimum(mL_c, mR_c)
    bg = np.maximum(mL_c, mR_c)
    kc0 = np.floor(b_c / SC).astype(int)
    ks = kc0[:, None] + np.arange(-k_max, k_max + 1)[None]
    inb = (ks >= 0) & (ks < low.shape[1])
    ksc = np.clip(ks, 0, low.shape[1] - 1)
    cks = (ks + 0.5) * SC
    d = (cks - b_c[:, None]) / SC
    sgn = np.where(flip, -1.0, 1.0)[:, None]
    d = d * sgn
    # normalised so fg=0, bg=1:   u = (z - fg)/(bg - fg)
    den = (bg - fg)[:, None]
    ul = (low[r_c[:, None], ksc] - fg[:, None]) / den
    ur = (ref_lr[r_c[:, None], ksc] - fg[:, None]) / den
    ul[~inb] = np.nan
    ur[~inb] = np.nan
    # RGB gradient peak near the step
    # (gradient along x, averaged over 7 rows, computed lazily by caller via rgb_gray_gx)
    out = dict(d=d, u_low=ul, u_ref=ur, flip=flip, fg=fg, bg=bg, r=r_c, b=b_c, sgn=sgn[:, 0])
    return out


def crossing(d, u, level=0.5, dmax=2.5):
    """Oriented profile (u rising with d from ~0 to ~1): interpolated location of the level crossing nearest d=0."""
    n, m = d.shape
    best = np.full(n, np.nan)
    bd = np.full(n, np.inf)
    for i in range(m - 1):
        u0, u1, d0, d1 = u[:, i], u[:, i + 1], d[:, i], d[:, i + 1]
        # d increases with i for unflipped, decreases for flipped (sgn applied): handle both orders
        with np.errstate(invalid="ignore", divide="ignore"):
            cross = np.isfinite(u0) & np.isfinite(u1) & (u0 < level) & (u1 >= level) | \
                    np.isfinite(u0) & np.isfinite(u1) & (u0 >= level) & (u1 < level)
            # only accept crossings in the fg->bg direction (u rising with d)
            rising = (u1 - u0) / (d1 - d0) > 0
            t = (level - u0) / (u1 - u0)
            loc = d0 + t * (d1 - d0)
        ok = cross & rising & (np.abs(loc) <= dmax) & (np.abs(loc) < bd)
        best[ok] = loc[ok]
        bd[ok] = np.abs(loc[ok])
    return best


def esf_summary(d, u, bin_w=0.25, dmax=4.0):
    """Mean oriented edge-spread profile in d-bins; widths and bleed."""
    dd, uu = d.ravel(), u.ravel()
    ok = np.isfinite(dd) & np.isfinite(uu) & (np.abs(dd) <= dmax)
    dd, uu = dd[ok], uu[ok]
    edges = np.arange(-dmax, dmax + bin_w / 2, bin_w)
    idx = np.digitize(dd, edges) - 1
    cen, mean, sd, cnt, med = [], [], [], [], []
    for i in range(len(edges) - 1):
        m = idx == i
        cen.append(float(0.5 * (edges[i] + edges[i + 1])))
        cnt.append(int(m.sum()))
        med.append(float(np.median(uu[m])) if m.any() else float("nan"))
        mean.append(float(uu[m].mean()) if m.any() else float("nan"))
        sd.append(float(uu[m].std()) if m.sum() > 1 else float("nan"))
    cen, mean, med = np.array(cen), np.array(mean), np.array(med)

    def xing(level, prof=None):
        prof = mean if prof is None else prof
        for i in range(len(cen) - 1):
            a, b = prof[i], prof[i + 1]
            if np.isfinite(a) and np.isfinite(b) and a < level <= b:
                return float(cen[i] + (level - a) / (b - a) * (cen[i + 1] - cen[i]))
        return float("nan")

    x10, x50, x90 = xing(0.1), xing(0.5), xing(0.9)
    m10, m90 = xing(0.1, med), xing(0.9, med)
    # bleed: farthest |d| from the edge at which the profile is still >0.1 off its asymptote on each side
    fg_side = [(c, m) for c, m in zip(cen, mean) if c < 0 and np.isfinite(m)]
    bg_side = [(c, m) for c, m in zip(cen, mean) if c > 0 and np.isfinite(m)]
    fg_bleed = max([-c for c, m in fg_side if m > 0.1] or [0.0]) if fg_side else float("nan")
    bg_bleed = max([c for c, m in bg_side if m < 0.9] or [0.0]) if bg_side else float("nan")
    return dict(d=cen.tolist(), mean=mean.tolist(), median=med.tolist(), sd=sd, n=cnt,
                width_10_90_px_median_profile=(m90 - m10) if np.isfinite(m10) and np.isfinite(m90) else float("nan"),
                x10=x10, x50=x50, x90=x90,
                width_10_90_px=(x90 - x10) if np.isfinite(x10) and np.isfinite(x90) else float("nan"),
                fg_bleed_px=float(fg_bleed), bg_bleed_px=float(bg_bleed),
                overshoot_fg_side=float(np.nanmean(uu[(dd < -2) & (dd > -4)])) if ((dd < -2) & (dd > -4)).any() else float("nan"),
                undershoot_bg_side=float(np.nanmean(uu[(dd > 2) & (dd < 4)])) if ((dd > 2) & (dd < 4)).any() else float("nan"))


def rgb_gx(rgb_gray: np.ndarray, sigma=1.5):
    g = ndi.gaussian_filter(rgb_gray.astype(np.float32), sigma)
    gx = np.zeros_like(g)
    gx[:, 1:-1] = 0.5 * (g[:, 2:] - g[:, :-2])
    return ndi.uniform_filter1d(gx, size=7, axis=0)


def rgb_peak_offsets(gx, prof, win=19, thr=2.0):
    """delta_rgb: offset (lowres px, oriented like d) of the strongest RGB x-gradient within +-win hi px of each step."""
    yc = np.clip(np.round((prof["r"] + 0.5) * SC - 0.5).astype(int), 0, gx.shape[0] - 1)
    b = prof["b"]
    x0 = np.round(b).astype(int)
    xs = np.clip(x0[:, None] + np.arange(-win, win + 1)[None], 1, gx.shape[1] - 2)
    g = np.abs(gx[yc[:, None], xs])
    j = g.argmax(1)
    pk = g[np.arange(len(j)), j]
    xpk = xs[np.arange(len(j)), j] + 0.5
    off = (xpk - b) / SC * prof["sgn"]
    off[pk < thr] = np.nan
    return off, pk


# ----------------------------------------------------------------------------------------------------------
# (c) spectra
# ----------------------------------------------------------------------------------------------------------
class SpecAcc:
    def __init__(self, nseg=32):
        self.n = nseg
        k = nseg // 2 + 1
        self.pxx, self.pyy, self.pxy, self.pee = np.zeros(k), np.zeros(k), np.zeros(k, complex), np.zeros(k)
        self.cnt = 0
        self.win = np.hanning(nseg)
        self.win_pow = float((self.win ** 2).sum())

    def add(self, ref_lr, low, ok, edge_ok, axis):
        """ref_lr, low: lowres maps; ok: bool valid; edge_ok: bool (no step within footprint)."""
        if axis == 1:
            ref_lr, low, ok, edge_ok = ref_lr.T, low.T, ok.T, edge_ok.T  # segments along rows of the transposed
        H, W = ref_lr.shape  # segments along axis 1 after the (optional) transpose
        n = self.n
        good = ok & edge_ok
        for s in range(0, W - n + 1, n // 2):
            seg_ok = good[:, s:s + n].all(1)
            if not seg_ok.any():
                continue
            xr = ref_lr[seg_ok, s:s + n].astype(np.float64)
            yl = low[seg_ok, s:s + n].astype(np.float64)
            t = np.arange(n) - (n - 1) / 2

            def detr(a):
                sl = (a * t).sum(1, keepdims=True) / (t * t).sum()
                return a - a.mean(1, keepdims=True) - sl * t

            xr, yl = detr(xr) * self.win, detr(yl) * self.win
            X, Y = np.fft.rfft(xr, axis=1), np.fft.rfft(yl, axis=1)
            Eb = np.fft.rfft(yl - xr, axis=1)
            self.pxx += (np.abs(X) ** 2).sum(0)
            self.pyy += (np.abs(Y) ** 2).sum(0)
            self.pxy += (np.conj(X) * Y).sum(0)
            self.pee += (np.abs(Eb) ** 2).sum(0)
            self.cnt += int(seg_ok.sum())

    def result(self, fx_low, z_ref=1.0):
        f = np.fft.rfftfreq(self.n)  # cycles / lowres px
        s = self.cnt * self.win_pow
        with np.errstate(invalid="ignore", divide="ignore"):
            H = np.abs(self.pxy) / self.pxx
            coh = np.abs(self.pxy) ** 2 / (self.pxx * self.pyy)
            gain = self.pyy / self.pxx
        rows = []
        for i in range(1, len(f)):
            rows.append(dict(freq_cyc_per_px=float(f[i]), period_px=float(1 / f[i]),
                             period_cm_at_1m=float(100 * (1.0 / f[i]) / fx_low * z_ref),
                             psd_ref_mm2=float(self.pxx[i] / s * 1e6), psd_low_mm2=float(self.pyy[i] / s * 1e6),
                             psd_err_mm2=float(self.pee[i] / s * 1e6), gain_power_ratio=float(gain[i]),
                             transfer_abs_H=float(H[i]), coherence=float(coh[i])))
        return dict(n_segments=int(self.cnt), seg_len=self.n, rows=rows)


def masked_gauss(a, m, sigma):
    num = ndi.gaussian_filter(np.where(m, a, 0.0).astype(np.float64), sigma, mode="constant")
    den = ndi.gaussian_filter(m.astype(np.float64), sigma, mode="constant")
    with np.errstate(invalid="ignore", divide="ignore"):
        r = num / den
    r[den < 0.5] = np.nan
    return r


BP_SIGMAS = [0.75, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0]
AMP_EDGES_MM = [0, 2, 5, 10, 1e9]


def bandpass_pairs(ref_lr, low, ok, edge, sigmas=BP_SIGMAS):
    """Per sigma: arrays (band_ref, band_low) [m] at eval pixels (far from steps, full footprint valid)."""
    near = ndi.binary_dilation(edge, iterations=1)
    m = ok & ~near
    out = {}
    for s in sigmas:
        br = masked_gauss(ref_lr, m, s) - masked_gauss(ref_lr, m, 2 * s)
        bl = masked_gauss(low, m, s) - masked_gauss(low, m, 2 * s)
        ev = m & ~ndi.binary_dilation(edge, iterations=int(np.ceil(2 * s)) + 1) & np.isfinite(br) & np.isfinite(bl)
        out[s] = (br[ev], bl[ev])
    return out


# ----------------------------------------------------------------------------------------------------------
# (e) temporal / spatial error correlation
# ----------------------------------------------------------------------------------------------------------
def spatial_autocorr(e, valid, max_lag=12):
    """Normalised spatial autocovariance of an error map (mean removed over valid px) vs lag, horizontal + vertical.
    Returns arrays rho_x[lag], rho_y[lag] (lag 0..max_lag), counting only valid pairs."""
    v = valid & np.isfinite(e)
    if v.sum() < 100:
        return None
    m = e[v].mean()
    z = np.where(v, e - m, 0.0)
    var = (z[v] ** 2).mean()
    rx, ry = [1.0], [1.0]
    for L in range(1, max_lag + 1):
        px = v[:, L:] & v[:, :-L]
        py = v[L:, :] & v[:-L, :]
        rx.append(float((z[:, L:] * z[:, :-L])[px].mean() / var) if px.any() else np.nan)
        ry.append(float((z[L:, :] * z[:-L, :])[py].mean() / var) if py.any() else np.nan)
    return np.array(rx), np.array(ry)


def warp_to_frame(depth_a, K, T_a2b_fn, depth_b_for_check, Kb=None, tol=0.05):
    """Map each valid pixel of frame A (lowres) into frame B using depth_a as the 3D point.

    T_a2b_fn: 4x4 transform from A camera coords to B camera coords.  Returns (ub, vb int pixel idx, ok mask,
    z_b_expected)."""
    Kb = Kb or K
    h, w = depth_a.shape
    u, v = np.meshgrid(np.arange(w) + 0.5, np.arange(h) + 0.5)
    z = depth_a
    X = np.stack([(u - K["cx"]) / K["fx"] * z, (v - K["cy"]) / K["fy"] * z, z, np.ones_like(z)], -1)
    Xb = X @ T_a2b_fn.T
    zb = Xb[..., 2]
    with np.errstate(invalid="ignore", divide="ignore"):
        ub = Xb[..., 0] / zb * Kb["fx"] + Kb["cx"]
        vb = Xb[..., 1] / zb * Kb["fy"] + Kb["cy"]
    ui, vi = np.floor(ub).astype(int), np.floor(vb).astype(int)
    ok = np.isfinite(z) & (zb > 0.1) & (ui >= 0) & (ui < w) & (vi >= 0) & (vi < h)
    ui, vi = np.where(ok, ui, 0), np.where(ok, vi, 0)
    zref_b = depth_b_for_check[vi, ui]
    ok &= np.isfinite(zref_b) & (np.abs(zref_b - zb) < tol)
    return ui, vi, ok, zb


POSE_MODES = ("w2c", "c2w", "w2c_flip", "c2w_flip")


def pose_matrix(R, t, mode):
    """Return the OpenCV-convention world->camera 4x4 from the stored (R, t).
    'w2c': stored maps world->camera; 'c2w': stored maps camera->world; '_flip': camera axes are ARKit's
    (y up, z backward) and are converted to OpenCV (y down, z forward) by diag(1,-1,-1)."""
    T = np.eye(4)
    T[:3, :3], T[:3, 3] = R, t
    if mode.startswith("c2w"):
        T = np.linalg.inv(T)
    if mode.endswith("flip"):
        T = np.diag([1.0, -1.0, -1.0, 1.0]) @ T
    return T


def interp_pose(ts_traj, R_traj, t_traj, ts):
    """Pose at time ts: translation linear, rotation slerp between the two neighbouring trajectory samples."""
    from scipy.spatial.transform import Rotation, Slerp
    i = int(np.clip(np.searchsorted(ts_traj, ts), 1, len(ts_traj) - 1))
    t0, t1 = ts_traj[i - 1], ts_traj[i]
    if ts < t0 - 0.2 or ts > t1 + 0.2:
        return None
    a = float(np.clip((ts - t0) / max(t1 - t0, 1e-9), 0, 1))
    rots = Rotation.from_matrix(np.stack([R_traj[i - 1], R_traj[i]]))
    R = Slerp([0, 1], rots)([a]).as_matrix()[0]
    return R, (1 - a) * t_traj[i - 1] + a * t_traj[i]


def temporal_error_corr(runs, lags, K, key="e", tol=0.05):
    """runs: list of runs (consecutive-frame lists, pairs never cross runs) of dict(ts, e[192,256] error map (nan invalid), ref[192,256] reference depth, w2c 4x4).
    For each lag (in frame-index units) warp frame i+lag error into frame i using the reference depth of frame i and
    pose, check depth consistency, and correlate e_i(p) with e_{i+lag}(warp(p)).  Also same-pixel (no warp).
    Returns per-lag dict(lag, dt_median_s, n, r_warp, r_samepix, median_motion_px)."""
    res = []
    for lag in lags:
        xs, ys, xs0, ys0, dts, mot = [], [], [], [], [], []
        pairs = [(fr[i], fr[i + lag]) for fr in runs for i in range(len(fr) - lag)]
        meanA = [np.nanmean(A[key]) for A, B in pairs if np.isfinite(A[key]).any() and np.isfinite(B[key]).any()]
        meanB = [np.nanmean(B[key]) for A, B in pairs if np.isfinite(A[key]).any() and np.isfinite(B[key]).any()]
        for A, B in pairs:
            Tab = B["w2c"] @ np.linalg.inv(A["w2c"])
            ui, vi, ok, _ = warp_to_frame(A["ref"], K, Tab, B["ref"], tol=tol)
            ok &= np.isfinite(A[key]) & np.isfinite(B[key][vi, ui])
            xs.append(A[key][ok])
            ys.append(B[key][vi, ui][ok])
            same = np.isfinite(A[key]) & np.isfinite(B[key])
            xs0.append(A[key][same])
            ys0.append(B[key][same])
            dts.append(B["ts"] - A["ts"])
            uu, vv = np.meshgrid(np.arange(LOW_W), np.arange(LOW_H))
            if ok.any():
                mot.append(float(np.median(np.hypot(ui - uu, vi - vv)[ok])))
        x, y = (np.concatenate(xs) if xs else np.zeros(0)), (np.concatenate(ys) if ys else np.zeros(0))
        x0, y0 = (np.concatenate(xs0) if xs0 else np.zeros(0)), (np.concatenate(ys0) if ys0 else np.zeros(0))
        r = float(np.corrcoef(x, y)[0, 1]) if len(x) > 50 else float("nan")
        r0 = float(np.corrcoef(x0, y0)[0, 1]) if len(x0) > 50 else float("nan")
        res.append(dict(lag=int(lag), dt_median_s=float(np.median(dts)) if dts else float("nan"), n_warp=int(len(x)),
                        r_warp=r, n_samepix=int(len(x0)), r_samepix=r0,
                        median_motion_px=float(np.median(mot)) if mot else float("nan"),
                        r_framemean=float(np.corrcoef(meanA, meanB)[0, 1]) if len(meanA) > 5 else float("nan"),
                        n_pairs=int(len(pairs))))
    return res


def pick_pose_mode(frames, K, tol=0.05, n_pairs=25):
    """Choose the traj convention by depth consistency (fraction of pixels whose warped depth agrees) of
    consecutive frames.  Returns (best_mode, {mode: score})."""
    scores = {}
    for mode in POSE_MODES:
        sc = []
        for i in range(0, min(len(frames) - 1, n_pairs)):
            A, B = frames[i], frames[i + 1]
            Tab = pose_matrix(B["R"], B["t"], mode) @ np.linalg.inv(pose_matrix(A["R"], A["t"], mode))
            _, _, ok, _ = warp_to_frame(A["ref"], K, Tab, B["ref"], tol=tol)
            sc.append(float(ok.mean()))
        scores[mode] = float(np.mean(sc)) if sc else -1.0
    return max(scores, key=scores.get), scores


# ----------------------------------------------------------------------------------------------------------
# orchestration over the upsampling scenes: accumulate, then analyse
# ----------------------------------------------------------------------------------------------------------
PIX_KEYS = ["e", "z", "cos", "ed", "conf", "gref", "glow", "grgb", "lum", "sat", "tro", "scene", "frame", "zlow"]


class Acc:
    def __init__(self):
        self.pix = {k: [] for k in PIX_KEYS}
        self.prof = {k: [] for k in ["d", "u_low", "u_ref", "fg", "bg", "axis", "scene", "frame", "dlow", "dref", "drgb", "pk"]}
        self.spec = {0: SpecAcc(32), 1: SpecAcc(32)}
        self.bp = {}  # scene -> array (n_sigma, n_amp+1, 5)
        self.flying = []  # per scene: [n_edge_px, n_gap_low, n_gap_ref]
        self.frames = []  # per frame dict (scene, stem, K found, tro, valid frac)
        self.fx = []

    def add_pix(self, **kw):
        n = len(kw["e"])
        for k in PIX_KEYS:
            v = kw[k]
            self.pix[k].append(np.full(n, v, np.float32) if np.isscalar(v) else np.asarray(v, np.float32))


def luminance_saturation(rgb):
    f = rgb.astype(np.float32) / 255.0
    lum = 0.299 * f[..., 0] + 0.587 * f[..., 1] + 0.114 * f[..., 2]
    mx, mn = f.max(-1), f.min(-1)
    sat = np.where(mx > 1e-3, (mx - mn) / np.maximum(mx, 1e-3), 0.0)
    return lum, sat


def process_frame(scene_dir, stem, K, scene_idx, frame_idx, tro, acc: Acc, rng, want_prof=True):
    d = load_frame(scene_dir, stem)
    low, hi, conf, rgb = d["low"], d["hi"], d["conf"], d["rgb"]
    ref_lr, frac = box_down(hi, min_frac=0.0)
    ok_ref = frac >= 0.9
    ref90 = np.where(ok_ref, ref_lr, np.nan)
    edge, rng_blk, mnb, mxb = lowres_edge_map(hi)
    ed = edge_distance(edge)
    valid = np.isfinite(low) & np.isfinite(ref90)
    e = np.where(valid, low - ref90, np.nan)
    cos = ref_normals_lowres(hi, K)
    gref = grad_mag(ref90)
    glow = grad_mag(low)
    if rgb is not None:
        lum_h, sat_h = luminance_saturation(rgb)
        gray_h = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
        lum = box_down(lum_h)[0]
        sat = box_down(sat_h)[0]
        grgb = grad_mag(box_down(gray_h.astype(np.float32))[0] / 255.0)
    else:
        gray_h, lum, sat, grgb = None, np.full_like(e, np.nan), np.full_like(e, np.nan), np.full_like(e, np.nan)
    m = valid
    acc.add_pix(e=e[m], z=ref90[m], cos=cos[m], ed=ed[m], conf=conf[m], gref=gref[m], glow=glow[m], grgb=grgb[m],
                lum=lum[m], sat=sat[m], tro=float(tro), scene=float(scene_idx), frame=float(frame_idx), zlow=low[m])
    # flying / gap pixels among edge pixels
    em = edge & np.isfinite(low) & np.isfinite(mnb) & np.isfinite(mxb)
    gap_low = em & (low > mnb + 0.05) & (low < mxb - 0.05)
    gap_ref = em & np.isfinite(ref_lr) & (ref_lr > mnb + 0.05) & (ref_lr < mxb - 0.05)
    acc.flying.append([scene_idx, float(em.sum()), float(gap_low.sum()), float(gap_ref.sum())])
    acc.fx.append(K["fx"])
    # spectra
    ok_spec = np.isfinite(low) & ok_ref
    edge_ok = ~ndi.binary_dilation(edge, iterations=2)
    ref_f = np.where(ok_spec, ref_lr, 0.0)
    low_f = np.where(ok_spec, low, 0.0)
    for ax in (0, 1):
        acc.spec[ax].add(ref_f, low_f, ok_spec, edge_ok, ax)
    # band-pass survival
    bp = bandpass_pairs(np.where(ok_spec, ref_lr, np.nan), np.where(ok_spec, low, np.nan), ok_spec, edge)
    arr = acc.bp.setdefault(scene_idx, np.zeros((len(BP_SIGMAS), len(AMP_EDGES_MM), 5)))
    for si, s in enumerate(BP_SIGMAS):
        br, bl = bp[s]
        if br.size == 0:
            continue
        am = np.abs(br) * 1000
        for ai in range(len(AMP_EDGES_MM) - 1):
            mm = (am >= AMP_EDGES_MM[ai]) & (am < AMP_EDGES_MM[ai + 1])
            arr[si, ai] += [mm.sum(), (br[mm] * bl[mm]).sum(), (br[mm] ** 2).sum(), (bl[mm] ** 2).sum(),
                            ((bl[mm] - br[mm]) ** 2).sum()]
        arr[si, -1] += [br.size, (br * bl).sum(), (br ** 2).sum(), (bl ** 2).sum(), ((bl - br) ** 2).sum()]
    # cross-edge profiles (both axes)
    if want_prof and gray_h is not None:
        ref_lr50, _ = box_down(hi, min_frac=0.5)
        for axis in (0, 1):
            if axis == 0:
                lo_a, rf_a, hi_a, g_a = low, ref_lr50, hi, gray_h
            else:
                lo_a, rf_a, hi_a, g_a = low.T, ref_lr50.T, hi.T, gray_h.T
            ys_rows = np.round((np.arange(lo_a.shape[0]) + 0.5) * SC - 0.5).astype(int)
            prof = collect_profiles(lo_a, rf_a, hi_a, g_a, ys_rows, rng=rng)
            if prof is None:
                continue
            gx = rgb_gx(g_a)
            drgb, pk = rgb_peak_offsets(gx, prof)
            dlow = crossing(prof["d"], prof["u_low"])
            dref = crossing(prof["d"], prof["u_ref"])
            n = len(prof["fg"])
            acc.prof["d"].append(prof["d"])
            acc.prof["u_low"].append(prof["u_low"])
            acc.prof["u_ref"].append(prof["u_ref"])
            for k, v in dict(fg=prof["fg"], bg=prof["bg"], dlow=dlow, dref=dref, drgb=drgb, pk=pk,
                             axis=np.full(n, axis), scene=np.full(n, scene_idx), frame=np.full(n, frame_idx)).items():
                acc.prof[k].append(np.asarray(v, np.float32))
    return d["conf"].size


def cat(lst, dtype=np.float32):
    return np.concatenate(lst).astype(dtype) if lst else np.zeros(0, dtype)


def analyse_pixels(acc: Acc, fx_med, B=500):
    P = {k: cat(v) for k, v in acc.pix.items()}
    e, z, cs, ed, conf, scene = P["e"], P["z"], P["cos"], P["ed"], P["conf"], P["scene"]
    out = {}
    angle = np.degrees(np.arccos(np.clip(cs, 0, 1)))
    far = ed >= 3
    out["overall_all_px"] = basic_stats(e)
    out["overall_far_from_edges_px"] = basic_stats(e[far])
    out["by_range_far"] = binned_error_table(e[far], z[far], RANGE_EDGES, scene[far], B)
    out["near_range_0p3_1p0_far"] = binned_error_table(e[far], z[far], [0.3, 1.0], scene[far], B)[0]
    rel = e / z
    out["relative_error_by_range_far"] = [
        dict(lo=lo, hi=hi if hi < 1e8 else None, **{k: v for k, v in basic_stats(rel[far & (z >= lo) & (z < hi)]).items()})
        for lo, hi in zip(RANGE_EDGES[:-1], RANGE_EDGES[1:])]
    out["by_incidence_deg_far_0p3_5m"] = binned_error_table(e[far & (z >= 0.3) & (z < 5)], angle[far & (z >= 0.3) & (z < 5)],
                                                            ANGLE_EDGES, scene[far & (z >= 0.3) & (z < 5)], B)
    # 2D range x angle (MAE, bias, n)
    t2 = []
    for rlo, rhi in [(0.3, 1.0), (1.0, 2.0), (2.0, 5.0)]:
        for alo, ahi in [(0, 30), (30, 60), (60, 75), (75, 90.01)]:
            m = far & (z >= rlo) & (z < rhi) & (angle >= alo) & (angle < ahi) & np.isfinite(e)
            t2.append(dict(range_lo=rlo, range_hi=rhi, angle_lo=alo, angle_hi=ahi, **basic_stats(e[m])))
    out["range_x_angle_far"] = t2
    out["by_edge_distance_px"] = binned_error_table(e, ed, EDIST_EDGES[:1] + [0.5, 1.5, 2.5, 4.5, 7.5, 1e9], scene, B)
    # edge distance in physical units too (at the pixel's own range)
    out["edge_distance_bin_labels_px"] = ["0", "1", "2", "3-4", "5-7", ">=8"]
    out["by_scene_overall_far"] = []
    for i in np.unique(scene):
        m = far & (scene == i)
        out["by_scene_overall_far"].append(dict(scene_idx=int(i), **basic_stats(e[m])))
    fr = np.array(acc.flying)
    if len(fr):
        out["gap_pixels_at_edges"] = dict(
            n_edge_px=int(fr[:, 1].sum()), frac_low_in_gap=float(fr[:, 2].sum() / max(fr[:, 1].sum(), 1)),
            frac_ideal_box_ref_in_gap=float(fr[:, 3].sum() / max(fr[:, 1].sum(), 1)),
            note="edge px = reference footprint range > 0.10 m; gap = value strictly between footprint min+5cm and max-5cm; "
                 "the box-averaged reference is the 'ideal mixing' comparison")
    # TRO split
    tro = P["tro"] > 0.5
    out["by_tro_far"] = dict(
        tro_true=basic_stats(e[far & tro]), tro_false=basic_stats(e[far & ~tro]),
        n_frames_tro=int(len(np.unique(P["frame"][tro] + 1000 * scene[tro]))))
    return out, P, angle


def analyse_confidence(P, angle, acc, B=500):
    e, z, ed, conf, scene = P["e"], P["z"], P["ed"], P["conf"], P["scene"]
    out = {"levels": {}, "per_scene_fractions": {}, "spearman_with_conf": {}, "cumulative_filter": []}
    tot = len(conf)
    for lv in (0, 1, 2):
        m = conf == lv
        far = m & (ed >= 3)
        out["levels"][str(lv)] = dict(
            frac=float(m.mean()), n=int(m.sum()), err_far=basic_stats(e[far]),
            err_all=basic_stats(e[m]), median_range_m=float(np.nanmedian(z[m])) if m.any() else None,
            frac_edge_px_le1=float((ed[m] <= 1).mean()) if m.any() else None,
            frac_incidence_gt60=float((angle[m & np.isfinite(angle)] > 60).mean()) if (m & np.isfinite(angle)).any() else None,
            mean_ref_grad_mm_per_px=float(np.nanmean(P["gref"][m]) * 1000) if m.any() else None,
            mean_luminance=float(np.nanmean(P["lum"][m])) if m.any() else None,
            mean_saturation=float(np.nanmean(P["sat"][m])) if m.any() else None,
            mean_rgb_grad=float(np.nanmean(P["grgb"][m])) if m.any() else None,
            frac_tro_frames=float((P["tro"][m] > 0.5).mean()) if m.any() else None)
    for lv in (0, 1, 2):
        out["cumulative_filter"].append(dict(keep_conf_ge=lv, keep_frac=float((conf >= lv).mean()),
                                             **basic_stats(e[(conf >= lv) & (ed >= 3)])))
    for i in np.unique(scene):
        m = scene == i
        out["per_scene_fractions"][str(int(i))] = [float((conf[m] == lv).mean()) for lv in (0, 1, 2)]
    tro = P["tro"] > 0.5
    out["p_conf_given_tro"] = {str(k): [float((conf[(tro == k)] == lv).mean()) if (tro == k).any() else None
                                         for lv in (0, 1, 2)] for k in (True, False)}
    far = ed >= 3
    feats = dict(abs_err=np.abs(e), signed_err=e, ref_range=z, edge_dist_px=np.minimum(ed, 8), ref_grad=P["gref"],
                 incidence_deg=angle, luminance=P["lum"], saturation=P["sat"], rgb_grad=P["grgb"], tro=P["tro"])
    for k, v in feats.items():
        out["spearman_with_conf"][k] = dict(all_px=spearman(conf, v), far_from_edges=spearman(conf[far], v[far]))
    # which factor explains conf best: standardised multinomial-free proxy: R^2 of conf on ranks of each feature, plus
    # ordinary least squares on all (z-scored, nan-filled with 0) as a combined explanatory power number
    cols, names = [], []
    for k in ["abs_err", "ref_range", "edge_dist_px", "ref_grad", "incidence_deg", "luminance", "saturation", "rgb_grad"]:
        v = feats[k].astype(np.float64)
        ok = np.isfinite(v)
        if ok.sum() < 100:
            continue
        mu, sd = v[ok].mean(), v[ok].std() + 1e-9
        cols.append(np.where(ok, (v - mu) / sd, 0.0))
        names.append(k)
    if cols:
        X = np.stack(cols, 1)
        sub = np.random.default_rng(0).choice(len(X), min(len(X), 500000), replace=False)
        Xs, ys = X[sub], conf[sub].astype(np.float64)
        A = np.c_[Xs, np.ones(len(Xs))]
        w = np.linalg.lstsq(A, ys, rcond=None)[0]
        pred = A @ w
        out["linear_fit_of_conf"] = dict(
            r2=float(1 - ((ys - pred) ** 2).sum() / ((ys - ys.mean()) ** 2).sum()),
            standardised_coef={n: float(c) for n, c in zip(names, w[:-1])},
            note="OLS of conf level (0/1/2) on z-scored features, nan->0; descriptive only")
    return out


def analyse_profiles(acc: Acc, fx_med, B=500):
    pr = {k: cat(v) if k not in ("d", "u_low", "u_ref") else (np.concatenate(v) if v else np.zeros((0, 9)))
          for k, v in acc.prof.items()}
    out = {}
    if len(pr["fg"]) == 0:
        return dict(n_edges=0)
    out["n_edges"] = int(len(pr["fg"]))
    out["n_edges_x"] = int((pr["axis"] == 0).sum())
    out["n_edges_y"] = int((pr["axis"] == 1).sum())
    out["median_fg_range_m"] = float(np.median(pr["fg"]))
    out["median_step_m"] = float(np.median(pr["bg"] - pr["fg"]))

    def summarise(mask, label):
        lo = esf_summary(pr["d"][mask], pr["u_low"][mask])
        rf = esf_summary(pr["d"][mask], pr["u_ref"][mask])
        zf = float(np.median(pr["fg"][mask])) if mask.any() else float("nan")
        mm_per_px = zf / fx_med * 1000
        for r in (lo, rf):
            r["width_10_90_mm_at_median_fg_range"] = r["width_10_90_px"] * mm_per_px
            r["fg_bleed_mm"] = r["fg_bleed_px"] * mm_per_px
            r["bg_bleed_mm"] = r["bg_bleed_px"] * mm_per_px
        # depth-axis bleed in mm: mean excess (u - ideal) is in normalised units; give step size too
        return dict(label=label, n_edges=int(mask.sum()), median_fg_range_m=zf, mm_per_lowres_px=mm_per_px,
                    lowres=lo, ideal_box_reference=rf)

    allm = np.ones(len(pr["fg"]), bool)
    out["all"] = summarise(allm, "all edges")
    out["axis_x"] = summarise(pr["axis"] == 0, "edges across x")
    out["axis_y"] = summarise(pr["axis"] == 1, "edges across y")
    out["fg_lt_1p5m"] = summarise(pr["fg"] < 1.5, "fg < 1.5 m")
    out["fg_ge_1p5m"] = summarise(pr["fg"] >= 1.5, "fg >= 1.5 m")
    out["fg_lt_1p0m"] = summarise(pr["fg"] < 1.0, "fg < 1.0 m")
    # RGB-edge following
    scene, dl, dr, dg = pr["scene"], pr["dlow"], pr["dref"], pr["drgb"]
    sel = np.isfinite(dg) & (np.abs(dg) <= 2.0)
    r = {}
    r["n_edges_with_rgb_peak"] = int(np.isfinite(dg).sum())
    r["frac_edges_with_rgb_peak"] = float(np.isfinite(dg).mean())
    r["rgb_peak_offset_px"] = dict(mean=float(np.nanmean(dg)), std=float(np.nanstd(dg)),
                                   median_abs=float(np.nanmedian(np.abs(dg))))
    r["low_edge_offset_px"] = dict(frac_with_crossing=float(np.isfinite(dl).mean()), mean=float(np.nanmean(dl)),
                                   std=float(np.nanstd(dl)), median_abs=float(np.nanmedian(np.abs(dl))))
    r["ideal_box_edge_offset_px"] = dict(mean=float(np.nanmean(dr)), std=float(np.nanstd(dr)),
                                         median_abs=float(np.nanmedian(np.abs(dr))))
    r["corr_low_vs_rgb"] = clustered_corr(dg[sel], dl[sel], scene[sel], B)
    r["corr_idealbox_vs_rgb"] = clustered_corr(dg[sel], dr[sel], scene[sel], B)
    # shuffle null: permute rgb offsets within scene
    rng = np.random.default_rng(1)
    null = []
    for _ in range(50):
        sh = dg.copy()
        for i in np.unique(scene):
            idx = np.where(scene == i)[0]
            sh[idx] = dg[rng.permutation(idx)]
        s2 = np.isfinite(sh) & (np.abs(sh) <= 2.0)
        cc = clustered_corr(sh[s2], dl[s2], scene[s2], B=1)
        null.append(cc.get("r", np.nan))
    # confound check: a rigid registration offset of the reference (per frame & axis) would make low and RGB edges
    # agree against the reference without the sensor following RGB.  Remove the per-(scene,frame,axis) median of each.
    grp = (pr["scene"].astype(np.int64) * 100000 + pr["frame"].astype(np.int64) * 2 + pr["axis"].astype(np.int64))
    dl_r, dg_r, dr_r = dl.copy(), dg.copy(), dr.copy()
    fm_rgb = []
    for gid in np.unique(grp):
        ix = grp == gid
        for arr in (dl_r, dg_r, dr_r):
            if np.isfinite(arr[ix]).sum() >= 5:
                arr[ix] = arr[ix] - np.nanmedian(arr[ix])
        if np.isfinite(dg[ix]).sum() >= 5:
            fm_rgb.append(np.nanmedian(dg[ix]))
    sel2 = np.isfinite(dg_r) & (np.abs(dg) <= 2.0)
    r["corr_low_vs_rgb_rigid_offset_removed"] = clustered_corr(dg_r[sel2], dl_r[sel2], scene[sel2], B)
    r["corr_idealbox_vs_rgb_rigid_offset_removed"] = clustered_corr(dg_r[sel2], dr_r[sel2], scene[sel2], B)
    r["per_frame_median_rgb_offset_px"] = dict(mean=float(np.mean(fm_rgb)), std=float(np.std(fm_rgb)),
                                               abs_median=float(np.median(np.abs(fm_rgb))), n_groups=len(fm_rgb))
    r["null_corr_low_vs_shuffled_rgb"] = dict(mean=float(np.nanmean(null)) if np.isfinite(null).any() else float("nan"),
                                              p2p5_p97p5=_ci(null))
    r["note"] = ("offsets are signed lowres px along the oriented profile; reference edge offset is 0 by construction. "
                 "slope>0 with CI excluding 0 would mean the lowres depth edge moves toward the RGB edge.")
    out["rgb_edge_following"] = r
    return out


def analyse_grad_maps(P):
    """Pixel-level: does |grad lowres depth| co-locate with RGB gradient as much as the reference does?"""
    out = {}
    for label, m in [("all_valid", np.ones(len(P["e"]), bool)), ("near_ref_edge_le2px", P["ed"] <= 2),
                     ("far_from_edges", P["ed"] >= 3)]:
        out[label] = dict(
            spearman_lowgrad_vs_rgbgrad=spearman(P["glow"][m], P["grgb"][m]),
            spearman_refgrad_vs_rgbgrad=spearman(P["gref"][m], P["grgb"][m]),
            spearman_lowgrad_vs_refgrad=spearman(P["glow"][m], P["gref"][m]), n=int(m.sum()))
    return out


def analyse_spectra(acc: Acc, fx_med):
    out = {}
    for ax, name in ((0, "along_x"), (1, "along_y")):
        out[name] = acc.spec[ax].result(fx_med)
    return out


def analyse_bandpass(acc: Acc, fx_med, B=500):
    scenes = sorted(acc.bp)
    per = np.stack([acc.bp[s] for s in scenes])  # (S, n_sigma, n_amp+1, 5)
    tot = per.sum(0)
    rng = np.random.default_rng(0)
    idx = rng.integers(0, len(scenes), size=(B, len(scenes)))
    rep = per[idx].sum(1)  # (B, n_sigma, n_amp+1, 5)

    def stat(a):
        n, sxy, sxx, syy, see = a[..., 0], a[..., 1], a[..., 2], a[..., 3], a[..., 4]
        with np.errstate(invalid="ignore", divide="ignore"):
            return n, sxy / sxx, sxy / np.sqrt(sxx * syy), np.sqrt(syy / sxx), np.sqrt(see / np.maximum(n, 1))
    n, slope, corr, ratio, rms_res = stat(tot)
    _, slope_b, _, _, _ = stat(rep)
    rows = []
    amp_labels = [f"{AMP_EDGES_MM[i]}-{AMP_EDGES_MM[i + 1] if AMP_EDGES_MM[i + 1] < 1e8 else 'inf'}mm"
                  for i in range(len(AMP_EDGES_MM) - 1)] + ["all"]
    for si, s in enumerate(BP_SIGMAS):
        r = dict(sigma_px=s, sigma_cm_at_1m=100 * s / fx_med, sigma_cm_at_2m=200 * s / fx_med)
        for ai, lab in enumerate(amp_labels):
            r[lab] = dict(n=int(n[si, ai]), slope_low_on_ref=float(slope[si, ai]), corr=float(corr[si, ai]),
                          rms_ratio=float(ratio[si, ai]), rms_resid_mm=float(rms_res[si, ai] * 1000),
                          slope_ci=_ci(slope_b[:, si, ai]))
        rows.append(r)
    return dict(
        method="DoG band-pass (sigma, 2 sigma) of lowres depth and box-downsampled reference on masked, non-edge pixels; "
               "slope = regression of lowres band on reference band (1 = bump amplitude fully survives); "
               "amplitude classes by |reference band| in mm; CIs are scene-clustered bootstrap.",
        rows=rows)


# ----------------------------------------------------------------------------------------------------------
# (e) sequences
# ----------------------------------------------------------------------------------------------------------
def seq_stems(folder):
    fs = sorted(glob.glob(os.path.join(folder, "**", "*.png"), recursive=True))
    return {os.path.basename(f)[:-4]: f for f in fs}


def analyse_sequences(seq_root, intr_root, vids, max_frames=150, lags=(1, 2, 3, 5, 8, 12), seed=0, verbose=True):
    out = dict(scenes={})
    all_runs = {}
    modes = {}
    for vid in vids:
        base = os.path.join(seq_root, vid)
        if not os.path.isdir(base):
            continue
        hi_f = seq_stems(os.path.join(base, "highres_depth"))
        lo_f = seq_stems(os.path.join(base, "lowres_depth"))
        cf_f = seq_stems(os.path.join(base, "confidence"))
        traj = glob.glob(os.path.join(intr_root, vid, "lowres_wide.traj"))
        if not traj:
            out["scenes"][vid] = dict(skipped="no trajectory file")
            continue
        ts_t, R_t, t_t = read_traj(traj[0])
        intr = Intrinsics(os.path.join(intr_root, vid, "lowres_wide_intrinsics"))
        stems = sorted([s for s in hi_f if s in lo_f and s in cf_f], key=stem_ts)
        tss = np.array([stem_ts(s) for s in stems])
        # split into runs of ~0.1-0.25 s spacing
        brk = np.where(np.diff(tss) > 0.25)[0] + 1
        runs_idx = np.split(np.arange(len(stems)), brk)
        runs_idx = [r for r in runs_idx if len(r) >= 6]
        rng = np.random.default_rng(seed)
        # cap frames: keep whole runs until max_frames
        order = rng.permutation(len(runs_idx))
        runs, used = [], 0
        for oi in order:
            r = runs_idx[oi]
            if used + len(r) > max_frames and runs:
                continue
            runs.append(r[:max_frames - used])
            used += len(runs[-1])
            if used >= max_frames:
                break
        frs_runs = []
        for r in runs:
            fr = []
            for i in r:
                st = stems[i]
                hi = load_depth_png(hi_f[st])
                low = load_depth_png(lo_f[st])
                pose = interp_pose(ts_t, R_t, t_t, tss[i])
                if pose is None:
                    continue
                K, _ = intr.at(tss[i])
                ref_lr, frac = box_down(hi)
                ref90 = np.where(frac >= 0.9, ref_lr, np.nan)
                edge, _, _, _ = lowres_edge_map(hi)
                ed = edge_distance(edge)
                valid = np.isfinite(low) & np.isfinite(ref90) & (ed >= 2)
                e = np.where(valid, low - ref90, np.nan)
                em = np.nanmean(e) if valid.any() else np.nan
                fr.append(dict(ts=tss[i], e=e.astype(np.float32), e_dm=(e - em).astype(np.float32), ref=ref90.astype(np.float32),
                               R=pose[0], t=pose[1], K=K, stem=st, valid=valid))
            if len(fr) >= 6:
                frs_runs.append(fr)
        all_runs[vid] = frs_runs
        if verbose:
            print(f"[seq {vid}] runs={[len(r) for r in frs_runs]} stems={len(stems)}", flush=True)
    # choose pose convention on the first scene's first run, report scores per scene
    for vid, rr in all_runs.items():
        if rr:
            mode, sc = pick_pose_mode(rr[0], rr[0][0]["K"])
            modes[vid] = dict(best=mode, scores=sc)
    out["pose_mode_by_scene"] = modes
    for vid, rr in all_runs.items():
        if not rr or vid not in modes:
            continue
        mode = modes[vid]["best"]
        for fr in rr:
            for f in fr:
                f["w2c"] = pose_matrix(f["R"], f["t"], mode)
        K = rr[0][0]["K"]
        res_raw = temporal_error_corr(rr, lags, K, key="e")
        res_dm = temporal_error_corr(rr, lags, K, key="e_dm")
        # spatial autocorrelation
        rx, ry = [], []
        for fr in rr:
            for f in fr:
                sa = spatial_autocorr(f["e"], f["valid"])
                if sa is not None:
                    rx.append(sa[0])
                    ry.append(sa[1])
        rxm, rym = np.nanmean(rx, 0), np.nanmean(ry, 0)
        zmed = float(np.nanmedian(np.concatenate([f["ref"][np.isfinite(f["e"])] for fr in rr for f in fr])))

        def corr_len(r):
            for i in range(1, len(r)):
                if np.isfinite(r[i]) and r[i] < 1 / np.e:
                    a, b = r[i - 1], r[i]
                    return float(i - 1 + (a - 1 / np.e) / (a - b))
            return float(len(r))
        out["scenes"][vid] = dict(
            n_runs=len(rr), n_frames=int(sum(len(r) for r in rr)), run_lengths=[len(r) for r in rr],
            lags_frames=list(lags), temporal_raw=res_raw, temporal_framemean_removed=res_dm,
            spatial_rho_x=rxm.tolist(), spatial_rho_y=rym.tolist(),
            spatial_corr_len_px_x=corr_len(rxm), spatial_corr_len_px_y=corr_len(rym),
            median_range_m=zmed, fx_low=float(K["fx"]),
            spatial_corr_len_cm_at_median_range=[corr_len(rxm) * zmed / K["fx"] * 100, corr_len(rym) * zmed / K["fx"] * 100])
    # pooled over scenes (frame-count weighted by n_warp) per lag
    pooled = []
    for li, lag in enumerate(lags):
        rows = [out["scenes"][v]["temporal_raw"][li] for v in out["scenes"] if "temporal_raw" in out["scenes"][v]]
        rows_dm = [out["scenes"][v]["temporal_framemean_removed"][li] for v in out["scenes"] if "temporal_raw" in out["scenes"][v]]
        if not rows:
            continue
        w = np.array([r["n_warp"] for r in rows], float)
        w0 = np.array([r["n_samepix"] for r in rows], float)
        pooled.append(dict(
            lag=lag, dt_median_s=float(np.nanmedian([r["dt_median_s"] for r in rows])),
            r_warp_raw=float(np.nansum([r["r_warp"] * ww for r, ww in zip(rows, w)]) / w.sum()),
            r_warp_demeaned=float(np.nansum([r["r_warp"] * ww for r, ww in zip(rows_dm, w)]) / w.sum()),
            r_samepix_raw=float(np.nansum([r["r_samepix"] * ww for r, ww in zip(rows, w0)]) / w0.sum()),
            r_framemean=float(np.nanmean([r["r_framemean"] for r in rows])),
            median_motion_px=float(np.nanmedian([r["median_motion_px"] for r in rows])),
            n_warp_total=int(w.sum())))
    out["pooled_over_scenes"] = pooled
    return out


# ----------------------------------------------------------------------------------------------------------
# main
# ----------------------------------------------------------------------------------------------------------
def write_csv(path, rows, cols):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in rows:
            w.writerow([r.get(c, "") for c in cols])


def read_val_attrs(path):
    m = {}
    if path and os.path.exists(path):
        for row in csv.DictReader(open(path)):
            m[row["Identifier"]] = row["Has_TRO"].strip().lower() == "true"
    return m


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", help="dir with <vid>/{wide,lowres_depth,highres_depth,confidence}")
    ap.add_argument("--intr", help="dir with <vid>/lowres_wide_intrinsics + lowres_wide.traj")
    ap.add_argument("--val-attrs", help="val_attributes.csv")
    ap.add_argument("--seq", help="dir with <vid>/{lowres_depth,highres_depth,confidence} dense raw sequences (for (e))")
    ap.add_argument("--out", help="output dir")
    ap.add_argument("--scenes", nargs="*", help="video ids (default: all subdirs of --root)")
    ap.add_argument("--max-frames-per-scene", type=int, default=1000)
    ap.add_argument("--seq-max-frames", type=int, default=150)
    ap.add_argument("--boot", type=int, default=500)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    os.makedirs(a.out, exist_ok=True)
    t0 = time.time()
    vids = a.scenes or sorted(d for d in os.listdir(a.root) if os.path.isdir(os.path.join(a.root, d)))
    tro_map = read_val_attrs(a.val_attrs)
    acc = Acc()
    rng = np.random.default_rng(0)
    meta = dict(scenes=[], n_frames=0, intrinsics_missing_frames=0)
    for si, vid in enumerate(vids):
        sd = os.path.join(a.root, vid)
        stems = sorted(os.path.basename(f)[:-4] for f in glob.glob(os.path.join(sd, "lowres_depth", "*.png")))[:a.max_frames_per_scene]
        intr = Intrinsics(os.path.join(a.intr, vid, "lowres_wide_intrinsics") if a.intr else None)
        nfr = 0
        for fi, st in enumerate(stems):
            K, found = intr.at(stem_ts(st))
            if not found:
                meta["intrinsics_missing_frames"] += 1
            process_frame(sd, st, K, si, fi, tro_map.get(st, False), acc, rng)
            nfr += 1
        meta["scenes"].append(dict(idx=si, video_id=vid, n_frames=nfr))
        meta["n_frames"] += nfr
        print(f"[{time.time() - t0:.0f}s] scene {vid}: {nfr} frames", flush=True)
    fx_med = float(np.median(acc.fx))
    res = dict(meta=meta, scale_caveat=("ROOM-SCALE data: iPad Pro LiDAR looking at rooms (ranges 0.3-5 m, mostly 1-3 m), "
                                        "reference = Faro laser-scan mesh projected into the camera.  NOT close-range (0.2-0.5 m) "
                                        "plate data; nothing here was measured on food plates."),
               fx_low_median=fx_med, n_scenes=len(vids))
    pix, P, angle = analyse_pixels(acc, fx_med, a.boot)
    res["a_error"] = pix
    res["b_edge_profile"] = analyse_profiles(acc, fx_med, a.boot)
    res["b_gradient_maps"] = analyse_grad_maps(P)
    res["c_spectrum"] = analyse_spectra(acc, fx_med)
    res["c_bandpass_survival"] = analyse_bandpass(acc, fx_med, a.boot)
    res["d_confidence"] = analyse_confidence(P, angle, acc, a.boot)
    if a.seq and a.intr:
        res["e_temporal"] = analyse_sequences(a.seq, a.intr, a.scenes or sorted(os.listdir(a.seq)), max_frames=a.seq_max_frames)
    res["runtime_s"] = time.time() - t0
    json.dump(res, open(os.path.join(a.out, "lidarsim_arkit_stats.json"), "w"), indent=1)
    # csvs
    rt = res["a_error"]["by_range_far"]
    write_csv(os.path.join(a.out, "err_by_range.csv"), rt,
              ["lo", "hi", "n", "bias", "median", "mae", "rmse", "rstd_mad", "p95_abs", "bias_ci", "mae_ci", "rmse_ci"])
    write_csv(os.path.join(a.out, "err_by_incidence.csv"), res["a_error"]["by_incidence_deg_far_0p3_5m"],
              ["lo", "hi", "n", "bias", "median", "mae", "rmse", "rstd_mad", "p95_abs", "bias_ci", "mae_ci", "rmse_ci"])
    write_csv(os.path.join(a.out, "err_by_edge_distance.csv"), res["a_error"]["by_edge_distance_px"],
              ["lo", "hi", "n", "bias", "median", "mae", "rmse", "rstd_mad", "p95_abs", "bias_ci", "mae_ci", "rmse_ci"])
    if res["b_edge_profile"].get("n_edges"):
        al = res["b_edge_profile"]["all"]
        rows = [dict(d=d, low_mean=m, low_sd=s, low_n=n, ref_mean=m2) for d, m, s, n, m2 in
                zip(al["lowres"]["d"], al["lowres"]["mean"], al["lowres"]["sd"], al["lowres"]["n"], al["ideal_box_reference"]["mean"])]
        write_csv(os.path.join(a.out, "edge_profile.csv"), rows, ["d", "low_mean", "low_sd", "low_n", "ref_mean"])
    write_csv(os.path.join(a.out, "spectrum_x.csv"), res["c_spectrum"]["along_x"]["rows"],
              list(res["c_spectrum"]["along_x"]["rows"][0].keys()))
    write_csv(os.path.join(a.out, "spectrum_y.csv"), res["c_spectrum"]["along_y"]["rows"],
              list(res["c_spectrum"]["along_y"]["rows"][0].keys()))
    print(f"done in {time.time() - t0:.0f}s -> {a.out}", flush=True)
    return 0


# ----------------------------------------------------------------------------------------------------------
# self tests on synthetic data (no ARKit data needed)
# ----------------------------------------------------------------------------------------------------------
def _synth_scene(tmp, vid="1", ts="1.000", step_x=960.3, fg=1.0, bg=2.0, noise=0.0, seed=0, rgb_shift=0.0, low_follows_rgb=False):
    """Write a synthetic ARKit-like scene folder.  hi = fg|bg vertical step (+ tilted plane), low = ideal box
    downsample (+ noise).  Returns the hi array."""
    rng = np.random.default_rng(seed)
    x = np.arange(HI_W)[None, :] + 0.5
    hi = np.where(x < step_x, fg, bg).astype(np.float32) * np.ones((HI_H, 1), np.float32)
    low_src = np.where(x < step_x + rgb_shift, fg, bg).astype(np.float32) * np.ones((HI_H, 1), np.float32) if low_follows_rgb else hi
    low, _ = box_down(low_src)
    low = low + noise * rng.standard_normal(low.shape).astype(np.float32)
    stem = f"{vid}_{ts}"
    for sub in ("wide", "lowres_depth", "highres_depth", "confidence"):
        os.makedirs(os.path.join(tmp, vid, sub), exist_ok=True)
    img = np.zeros((HI_H, HI_W, 3), np.uint8)
    xr = int(round(step_x + rgb_shift))
    img[:, :xr] = 200
    img[:, xr:] = 50
    Image.fromarray(img).save(os.path.join(tmp, vid, "wide", stem + ".png"))
    Image.fromarray(np.round(np.nan_to_num(low) * 1000).astype(np.int32), mode="I").save(os.path.join(tmp, vid, "lowres_depth", stem + ".png"))
    Image.fromarray(np.round(hi * 1000).astype(np.int32), mode="I").save(os.path.join(tmp, vid, "highres_depth", stem + ".png"))
    Image.fromarray(np.full((LOW_H, LOW_W), 2, np.uint8)).save(os.path.join(tmp, vid, "confidence", stem + ".png"))
    return hi, stem


def selftest():
    import tempfile
    ok = True

    def check(name, cond, info=""):
        nonlocal ok
        print(("PASS " if cond else "FAIL ") + name + (" " + str(info) if info else ""))
        ok &= bool(cond)

    # loaders: PNG round trip (mm int32 'I' mode) and 0 -> nan
    with tempfile.TemporaryDirectory() as tmp:
        hi, stem = _synth_scene(tmp)
        d = load_frame(os.path.join(tmp, "1"), stem)
        check("load shapes", d["low"].shape == (192, 256) and d["hi"].shape == (1440, 1920) and d["rgb"].shape == (1440, 1920, 3))
        check("hi roundtrip mm", np.allclose(d["hi"][:, 0], 1.0) and np.allclose(d["hi"][:, -1], 2.0))
        a16 = np.zeros((4, 4), np.uint16)
        a16[1, 1] = 1500
        Image.fromarray(a16).save(os.path.join(tmp, "t.png"))
        t = load_depth_png(os.path.join(tmp, "t.png"))
        check("zero->nan, mm->m (uint16)", np.isnan(t[0, 0]) and abs(t[1, 1] - 1.5) < 1e-6)
        # intrinsics + pincam parsing + nearest lookup
        os.makedirs(os.path.join(tmp, "k"))
        for ts_, fx in (("1.000", 200.0), ("2.000", 210.0)):
            open(os.path.join(tmp, "k", f"1_{ts_}.pincam"), "w").write(f"256 192 {fx} {fx} 128 96")
        it = Intrinsics(os.path.join(tmp, "k"))
        K1, f1 = it.at(1.01)
        K2, f2 = it.at(5.0)
        check("intrinsics nearest/ fallback", f1 and K1["fx"] == 200.0 and not f2)
    # box_down: constant -> constant, holes handled by valid weighting
    a = np.full((HI_H, HI_W), 1.5, np.float32)
    a[:200, :200] = np.nan
    m, fr = box_down(a)
    check("box_down constant with hole", np.allclose(m[np.isfinite(m)], 1.5, atol=1e-5) and np.isnan(m[0, 0]) and fr[0, 0] < 1e-3)
    # edge map + distance
    hi, _ = None, None
    xs = np.arange(HI_W)[None, :] + 0.5
    hi = (np.where(xs < 960.3, 1.0, 2.0) * np.ones((HI_H, 1))).astype(np.float32)
    edge, rngb, mnb, mxb = lowres_edge_map(hi)
    cols = np.where(edge.any(0))[0]
    check("edge column at 960/7.5=128", len(cols) >= 1 and all(126 <= c <= 129 for c in cols), cols.tolist())
    de = edge_distance(edge)
    check("edge distance", de[:, cols[0]].max() == 0 and abs(de[0, 100] - (cols.min() - 100)) < 1e-4)
    # normals: tilted plane z = 2 + 0.5*X (X lateral metres) seen by a pinhole; plane normal angle to optical axis
    K = dict(w=256, h=192, fx=212.75, fy=212.75, cx=128, cy=96)
    u, v = np.meshgrid((np.arange(HI_W) + 0.5) / SC, (np.arange(HI_H) + 0.5) / SC)
    # ray (x_n, y_n, 1); plane z = a + b*x with x = x_n z -> z = a/(1 - b x_n)
    b_ = 0.5
    xn = (u - K["cx"]) / K["fx"]
    zplane = (2.0 / (1.0 - b_ * xn)).astype(np.float32)
    cosn = ref_normals_lowres(zplane, K)
    # plane normal (n ~ (-b,0,1)/sqrt(1+b^2) up to sign); cos with ray (x_n,y_n,1)/|.|
    nvec = np.array([-b_, 0, 1.0]) / np.sqrt(1 + b_ ** 2)
    rays = np.stack([(np.arange(LOW_W)[None] + 0.5 - K["cx"]) / K["fx"] * np.ones((LOW_H, 1)),
                     ((np.arange(LOW_H)[:, None] + 0.5 - K["cy"]) / K["fy"]) * np.ones((1, LOW_W)), np.ones((LOW_H, LOW_W))], -1)
    rays /= np.linalg.norm(rays, axis=-1, keepdims=True)
    truth = np.abs(rays @ nvec)
    err = np.nanmedian(np.abs(cosn - truth))
    check("normals match analytic incidence cos", err < 0.01, f"median abs err {err:.4f}")
    # cross-edge profile of ideal box downsample of a sharp step: 10-90 width ~0.8 px, bleed ~0.5 px
    with tempfile.TemporaryDirectory() as tmp:
        accp = Acc()
        rng = np.random.default_rng(0)
        for j, sx in enumerate(np.linspace(400.2, 1500.2, 20)):  # many sub-pixel phases
            hi_s, stem = _synth_scene(tmp, vid=f"{j}", step_x=sx)
            K = dict(w=256, h=192, fx=212.75, fy=212.75, cx=128, cy=96)
            process_frame(os.path.join(tmp, f"{j}"), stem, K, 0, j, False, accp, rng)
        pr = analyse_profiles(accp, 212.75, B=20)
        w_low = pr["all"]["lowres"]["width_10_90_px"]
        check("ESF 10-90 width of ideal box ~0.8 px", abs(w_low - 0.8) < 0.15, f"{w_low:.3f} (n_edges={pr['n_edges']})")
        check("ideal-box edge location unbiased", abs(pr["rgb_edge_following"]["low_edge_offset_px"]["mean"]) < 0.1,
              pr["rgb_edge_following"]["low_edge_offset_px"])
        # RGB following: rgb edge displaced by a random shift; low follows rgb -> slope ~1, low=ref -> slope ~0
        for follow, expect in ((True, 1.0), (False, 0.0)):
            accq = Acc()
            rg = np.random.default_rng(3)
            for j in range(24):
                sh = float(rg.uniform(-10, 10))
                hi_s, stem = _synth_scene(tmp, vid=f"f{int(follow)}_{j}", step_x=500.0 + 20 * j + 0.37, rgb_shift=sh, low_follows_rgb=follow)
                process_frame(os.path.join(tmp, f"f{int(follow)}_{j}"), stem, dict(w=256, h=192, fx=212.75, fy=212.75, cx=128, cy=96),
                              j % 3, j, False, accq, rng)
            pq = analyse_profiles(accq, 212.75, B=20)
            sl = pq["rgb_edge_following"]["corr_low_vs_rgb"]["slope"]
            check(f"RGB-following slope (follows={follow}) ~{expect}", abs(sl - expect) < 0.2, round(sl, 3))
        # confidence all 2 -> fractions
        P = {k: cat(v) for k, v in accp.pix.items()}
        check("conf fraction", float((P["conf"] == 2).mean()) == 1.0)
        check("zero error for ideal low==ref", np.nanmax(np.abs(P["e"])) < 6e-4, float(np.nanmax(np.abs(P["e"]))))
    # spectra: low = 3-tap smoothing of ref (+ independent noise) -> |H| matches the filter response
    rng = np.random.default_rng(0)
    ref = ndi.gaussian_filter(rng.standard_normal((192, 256)), 1.2)  # coloured texture
    low = ndi.uniform_filter1d(ref, 3, axis=1)
    sa = SpecAcc(32)
    okm = np.ones_like(ref, bool)
    sa.add(ref, low, okm, okm, 0)
    res = sa.result(212.75)
    f = np.array([r["freq_cyc_per_px"] for r in res["rows"]])
    H = np.array([r["transfer_abs_H"] for r in res["rows"]])
    theo = np.abs(np.sin(np.pi * f * 3) / (3 * np.sin(np.pi * f)))
    check("spectral transfer recovers 3-tap box response", np.nanmax(np.abs(H[:8] - theo[:8])) < 0.08, np.round(H[:4], 3).tolist())
    # band-pass survival: low = 0.5*ref -> slope 0.5 ; low = ref -> 1
    ref = ndi.gaussian_filter(rng.standard_normal((192, 256)), 2.0) * 0.01 + 1.5
    okm = np.ones_like(ref, bool)
    edge0 = np.zeros_like(okm)
    pr1 = bandpass_pairs(ref, ref, okm, edge0)
    pr2 = bandpass_pairs(ref, 0.5 * (ref - 1.5) + 1.5, okm, edge0)
    s1 = np.sum(pr1[2.0][0] * pr1[2.0][1]) / np.sum(pr1[2.0][0] ** 2)
    s2 = np.sum(pr2[2.0][0] * pr2[2.0][1]) / np.sum(pr2[2.0][0] ** 2)
    check("band-pass survival slope identity / half", abs(s1 - 1) < 1e-6 and abs(s2 - 0.5) < 1e-3, (s1, s2))
    # temporal: AR(1) error map sequence in a static camera: r(lag) = phi^lag (same pixels), identity poses
    phi = 0.8
    T = 14
    seqf = []
    e = rng.standard_normal((192, 256))
    for i in range(T):
        e = phi * e + np.sqrt(1 - phi ** 2) * rng.standard_normal((192, 256))
        seqf.append(dict(ts=i * 0.1, e=e.astype(np.float32), e_dm=(e - e.mean()).astype(np.float32),
                         ref=np.full((192, 256), 1.5, np.float32), w2c=np.eye(4)))
    res = temporal_error_corr([seqf], [1, 3], dict(fx=212.75, fy=212.75, cx=128, cy=96), key="e")
    check("temporal AR(1) autocorr", abs(res[0]["r_warp"] - phi) < 0.03 and abs(res[1]["r_warp"] - phi ** 3) < 0.03,
          [round(r["r_warp"], 3) for r in res])
    # warp with known translation: camera moves 0.1 m along +x, plane at 2 m: pixel shift = fx*0.1/2
    Ka = dict(fx=212.75, fy=212.75, cx=128, cy=96)
    ref = np.full((192, 256), 2.0, np.float32)
    Tab = np.eye(4)
    Tab[0, 3] = -0.1  # point in A coords -> B coords shifts by -0.1 in x
    ui, vi, okw, _ = warp_to_frame(ref, Ka, Tab, ref, tol=0.05)
    shift = np.median((ui - np.arange(256)[None])[okw])
    check("warp pixel shift = fx*dx/z", abs(shift - (-212.75 * 0.1 / 2.0)) <= 1.0, shift)
    # slerp interpolation endpoints
    Rt = np.stack([np.eye(3), rodrigues([0, 0, np.pi / 2])])
    pose = interp_pose(np.array([0.0, 1.0]), Rt, np.array([[0, 0, 0], [1, 0, 0.]]), 0.5)
    check("interp_pose midpoint", abs(pose[1][0] - 0.5) < 1e-9 and abs(pose[0][0, 0] - np.cos(np.pi / 4)) < 1e-6)
    # clustered bootstrap sanity
    sc = np.repeat(np.arange(6), 50).astype(np.float32)
    ee = np.random.default_rng(0).standard_normal(300).astype(np.float32) + 0.5
    tab = binned_error_table(ee, np.ones(300, np.float32), [0, 2], sc, B=200)[0]
    check("binned table CI brackets mean", tab["bias_ci"][0] < tab["bias"] < tab["bias_ci"][1], tab["bias_ci"])
    print("SELFTEST", "OK" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
