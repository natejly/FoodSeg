"""Label-free depth statistics for real vs simulated ARKit-style scans (task lidarsim).

Everything is computed from depth, confidence, RGB and poses only (no masks, no ground truth), by the same code for a
real iPad scan and a simulated one, so the two can be compared number for number.

    cd pipeline
    python -m eval.lidarsim_labelfree run --group real --out-dir ../results/lidarsim/labelfree SCAN_DIR [SCAN_DIR ...] [--max-frames 60] [--jobs 8]
    python -m eval.lidarsim_labelfree table --dir ../results/lidarsim/labelfree [--md summary.md]

`run` writes one JSON per scan (<group>__<scan>.json: "scalars" flat dict, "curves" histograms / spectra); `table`
aggregates the per-scan files by group into summary.json / summary.md (mean and [min, max] over scans; the scan, not
the frame, is the unit).

Statistics (all depth units mm unless stated; depth grid 256x192, K with pixel centres on integers):
  validity     valid_frac (depth > 0), valid_frac_range (0.1-1.5 m), conf0/1/2 share of all depth pixels
  flat plane   dominant plane per frame (synth.lidar_stats RANSAC, reused), residual of table pixels |r| < 20 mm:
               plane_rms_mm / plane_sigma_mad_mm and per range bin (plane_rms_z<a>-<b>_mm); plus local flat-patch
               residual: 9x9 patches entirely on the plane band, inverse-depth plane fit, RMS in mm (patch_rms_*; removes
               tilt and low-frequency bias, keeps noise)
  gradient     |grad depth| (mm / px, central differences, NaN beside invalid pixels): percentiles, share > 15 mm/px, histogram
  edges        horizontal and vertical monotone depth steps >= 20 mm inside 8 px (flat at both ends of the window): width = step / max slope (px);
               edge_width_med_px, edge_frac_le_1p5; RGB agreement of the edge: rank of the 3x3-max RGB gradient at the edge
               among the 3x3-max RGB gradient of all pixels of the frame (0.5 = unrelated, 1 = on the strongest RGB edges)
  rgb coupling corr_gd_gi: Pearson corr of log1p(|grad depth| mm/px) with the RGB gradient (all valid pixels, mean of per-frame
               values); corr_flat_hp / corr_flat_abs: on flat table pixels, corr of the depth high-pass (sigma 3 px)
               with the RGB high-pass (sigma 2 px), and of |depth hp| with |RGB gradient| (texture leakage)
  spectrum     radial power spectrum (mm^2) of the table residual in 32x32 tiles lying fully on the plane band
               (detrended, Hann): log-log slope in 0.05-0.2 and 0.2-0.5 cycles/px (psd_slope_mid / psd_slope_high) and level
  confidence   conf2_by_z_<bin> share of conf 2 by range; conflt2_by_grad_<bin> share of conf < 2 by depth gradient
  temporal     consecutive-frame multi-view residual: depth of frame i is back-projected with its pose, projected into frame j
               (j = i + k, k in 1,2,4,8), and compared with the depth frame j reports there (non-edge pixels, |res| < 30 mm).
               Binned by camera baseline (tmp_b<..>_sigma_mm = MAD sigma, _in5mm share of |res| < 5 mm, _bias_mm median)
  low conf     lowconf_abs_res_mm / conf2_abs_res_mm: mean |depth - 7x7 median| (mm) on non-edge conf<2 / conf 2 pixels;
               lowconf_clustered_frac: share of conf<2 pixels with a conf<2 4-neighbour (1 = patches, ~0 = speckle)
  blobs        small-structure proxy: depth minus its 7x7 median (pixels near depth edges removed), connected components of
               |res| > 3 mm / 6 mm by area (blob_t<thr>_a<bin>_per10k = count per 10k valid pixels)
  range hist   zhist_<bin> share of valid pixels per range bin, z_p5..z_p95

Reuses synth.lidar_stats (plane fit, residual map, Acc autocorrelation / high-pass sigma / confidence-sigma) and foodscan.loader.Scan.
"""
from __future__ import annotations

import argparse
import json
import sys
import types
from pathlib import Path

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from PIL import Image
from scipy import ndimage

try:  # open3d is only needed by unrelated parts of foodscan.volume; the plane fit does not use it
    import open3d  # noqa: F401
except ImportError:
    sys.modules.setdefault("open3d", types.ModuleType("open3d"))

from foodscan.loader import Scan  # noqa: E402
from synth.lidar_stats import Acc, frame_plane, residual_map, mad_sigma  # noqa: E402

Z_EDGES = (0.10, 0.20, 0.30, 0.40, 0.50, 0.65, 0.80, 1.5)
GRAD_EDGES = (0.0, 0.25, 0.5, 1.0, 2.0, 4.0, 8.0, 15.0, 30.0, 1e9)      # mm / px
CONF_GRAD_EDGES = (0.0, 1.0, 4.0, 15.0, 1e9)
PAIR_KS = (1, 2, 4, 8)
BASE_EDGES = (0.0, 0.01, 0.03, 0.06, 0.12)                              # camera baseline bins (m)
BLOB_THR = (0.003, 0.006)
BLOB_AREAS = ((1, 1), (2, 3), (4, 8), (9, 20), (21, 10 ** 9))
PSD_EDGES = np.geomspace(0.04, 0.5, 9)
TILE, TILE_STRIDE = 32, 16
PATCH = 9


def _zlab(a, b):
    return f"{a:g}-{b:g}"


# ------------------------------------------------------------------ pixel-level helpers
def clean_depth(d):
    d = np.asarray(d, np.float64)
    return np.where(np.isfinite(d) & (d > 0), d, np.nan)


def depth_gradient(d):
    """|grad d| in mm / px (central differences); NaN on the border and wherever a neighbour is invalid."""
    z = clean_depth(d)
    gx = np.full(z.shape, np.nan)
    gy = np.full(z.shape, np.nan)
    gx[:, 1:-1] = (z[:, 2:] - z[:, :-2]) / 2
    gy[1:-1] = (z[2:] - z[:-2]) / 2
    return np.hypot(gx, gy) * 1e3


def image_gradient(g):
    """|grad I| per px of a float image in [0, 1]; NaN border."""
    gx = np.full(g.shape, np.nan)
    gy = np.full(g.shape, np.nan)
    gx[:, 1:-1] = (g[:, 2:] - g[:, :-2]) / 2
    gy[1:-1] = (g[2:] - g[:-2]) / 2
    return np.hypot(gx, gy)


def load_gray(path, size):
    """RGB jpg -> luminance in [0, 1] box-reduced to the depth grid size (w, h)."""
    im = Image.open(path)
    im.draft("L", (size[0] * 2, size[1] * 2))
    return np.asarray(im.convert("L").resize(size, Image.BOX), np.float64) / 255.0


def edge_events(d, step_min=0.02, half=3):
    """Monotone depth steps. Returns (widths px, rows, cols) of the peak-slope pixel (a step between col and col + 1 in the
    scanned orientation; rows / cols are returned in image coordinates)."""
    z = clean_depth(d)
    W, R, C = [], [], []
    for ax in (1, 0):
        zz = z if ax == 1 else z.T
        if zz.shape[1] < 2 * half + 3:
            continue
        dz = np.diff(zz, axis=1)
        win = sliding_window_view(dz, 2 * half + 1, axis=1)           # (H, W - 1 - 2 half, 2 half + 1)
        S = win.sum(-1)
        with np.errstate(invalid="ignore"):
            sg = np.sign(S)
            ok = np.isfinite(S) & (np.abs(S) >= step_min)
            ok &= ((win * sg[..., None]) >= -0.002).all(-1)
            ok &= np.abs(win).argmax(-1) == half
            ok &= (np.abs(win[..., 0]) <= 0.2 * np.abs(S)) & (np.abs(win[..., -1]) <= 0.2 * np.abs(S))     # ramp contained in the window
        r, k = np.nonzero(ok)
        if not len(r):
            continue
        pk = np.abs(win[r, k, half])
        w = np.clip(np.abs(S[r, k]) / np.maximum(pk, 1e-9), 1.0, 2 * half + 1)
        c = k + half
        W.append(w)
        R.append(r if ax == 1 else c)
        C.append(c if ax == 1 else r)
    if not W:
        return np.zeros(0), np.zeros(0, int), np.zeros(0, int)
    return np.concatenate(W), np.concatenate(R), np.concatenate(C)


def flat_patches(d, tab, K_unused=None, n=PATCH, stride=4):
    """Local plane-fit residual of n x n patches lying entirely on the table band `tab`.
    A plane is affine in inverse depth w = 1/z, so fit w = a + b u + c v per patch and convert the residual back to
    depth (dz ~ z^2 dw). Returns (rms_mm, z_centre) for patches on a stride grid."""
    H, Wd = d.shape
    z = np.where(tab, np.nan_to_num(d, nan=1.0), 1.0)
    w = np.where(tab, 1.0 / z, 0.0)
    u = np.broadcast_to(np.arange(Wd, dtype=np.float64), d.shape)
    v = np.broadcast_to(np.arange(H, dtype=np.float64)[:, None], d.shape)
    uf = lambda a: ndimage.uniform_filter(a, n, mode="constant")
    full = uf(tab.astype(np.float64)) > 1 - 1e-9
    Ew, Ew2 = uf(w), uf(w * w)
    cu = uf(u * w) - uf(u) * Ew
    cv = uf(v * w) - uf(v) * Ew
    var_uv = (n * n - 1) / 12.0
    res = np.maximum(Ew2 - Ew ** 2 - cu ** 2 / var_uv - cv ** 2 / var_uv, 0.0)
    zc = 1.0 / np.maximum(Ew, 1e-9)
    sel = np.zeros_like(full)
    sel[n // 2::stride, n // 2::stride] = True
    m = full & sel
    return 1e3 * np.sqrt(res[m]) * zc[m] ** 2, zc[m]


def tile_psd(r_mm, tab, size=TILE, stride=TILE_STRIDE):
    """Radial power spectrum (mm^2, per PSD_EDGES bin) summed over tiles fully inside `tab` (divide by the count for the mean), and the tile count."""
    H, W = r_mm.shape
    fx = np.fft.fftfreq(size)
    fr = np.hypot(fx[:, None], fx[None, :])
    bins = np.digitize(fr, PSD_EDGES) - 1
    win = np.outer(np.hanning(size), np.hanning(size))
    uu, vv = np.meshgrid(np.arange(size) - size / 2, np.arange(size) - size / 2)
    A = np.stack([np.ones(size * size), uu.ravel(), vv.ravel()], 1)
    pinv = np.linalg.pinv(A)
    acc = np.zeros(len(PSD_EDGES) - 1)
    n = 0
    for y in range(0, H - size + 1, stride):
        for x in range(0, W - size + 1, stride):
            if not tab[y:y + size, x:x + size].all():
                continue
            t = r_mm[y:y + size, x:x + size]
            t = t - (A @ (pinv @ t.ravel())).reshape(size, size)
            p = np.abs(np.fft.fft2(t * win)) ** 2 / (win ** 2).sum()
            acc += np.array([p[bins == b].mean() for b in range(len(acc))])
            n += 1
    return acc, n


def local_residual(d, gm):
    """Depth minus its 7x7 median (m) and the mask of pixels away from depth edges (gradient > 10 mm/px dilated by 3 px)."""
    z = clean_depth(d)
    valid = np.isfinite(z)
    if valid.sum() < 100:
        return np.zeros(d.shape), np.zeros(d.shape, bool)
    idx = ndimage.distance_transform_edt(~valid, return_distances=False, return_indices=True)
    zf = z[tuple(idx)]
    res = zf - ndimage.median_filter(zf, size=7, mode="nearest")
    edge = ndimage.binary_dilation(~(np.nan_to_num(gm, nan=1e9) < 10.0), iterations=3)
    return res, valid & ~edge & ndimage.binary_erosion(valid, iterations=2)


def blob_counts(res, ok, thr=BLOB_THR, areas=BLOB_AREAS):
    """Small-structure proxy: connected components of |res| > thr on `ok` pixels. Returns {thr: [counts per area bin]} and len(ok px)."""
    out = {}
    for t in thr:
        lab, n = ndimage.label((np.abs(res) > t) & ok)
        a = np.bincount(lab.ravel())[1:] if n else np.zeros(0, int)
        out[t] = [int(((a >= lo) & (a <= hi)).sum()) for lo, hi in areas]
    return out, int(ok.sum())


def pair_residual(di, ci, gi, Ki, Ti, dj, cj, gj, Kj, Tj, gmax=8.0):
    """Residual (m) of frame j's depth against the depth expected from frame i's depth and the two poses (T = camera-to-world,
    OpenCV axes, as foodscan.loader.Frame.T_cw). NaN where invalid, at depth edges (gradient > gmax mm / px in either frame) or out
    of view. Also returns the confidence pair (ci, cj sampled at the target) or None."""
    H, W = di.shape
    v, u = np.mgrid[0:H, 0:W].astype(np.float64)
    z = clean_depth(di)
    Xc = np.stack([(u - Ki[0, 2]) / Ki[0, 0] * z, (v - Ki[1, 2]) / Ki[1, 1] * z, z], -1)
    Xw = Xc @ Ti[:3, :3].T + Ti[:3, 3]
    Xj = (Xw - Tj[:3, 3]) @ Tj[:3, :3]
    zj = Xj[..., 2]
    with np.errstate(invalid="ignore", divide="ignore"):
        uj = Kj[0, 0] * Xj[..., 0] / zj + Kj[0, 2]
        vj = Kj[1, 1] * Xj[..., 1] / zj + Kj[1, 2]
    inside = (zj > 0.05) & (uj >= 0) & (uj <= W - 1) & (vj >= 0) & (vj <= H - 1)
    uj = np.where(inside, uj, 0.0)
    vj = np.where(inside, vj, 0.0)
    co = np.stack([vj.ravel(), uj.ravel()])
    dsamp = ndimage.map_coordinates(clean_depth(dj), co, order=1, mode="nearest").reshape(H, W)
    gs = ndimage.map_coordinates(np.nan_to_num(gj, nan=1e9), co, order=1, mode="nearest").reshape(H, W)
    res = dsamp - zj
    good = inside & np.isfinite(res) & (np.nan_to_num(gi, nan=1e9) < gmax) & (gs < gmax)
    res = np.where(good, res, np.nan)
    cs = None
    if ci is not None and cj is not None:
        cs = (ci, ndimage.map_coordinates(cj.astype(np.float64), co, order=0, mode="nearest").reshape(H, W))
    return res, cs


def _pearson(a, b):
    a = a - a.mean()
    b = b - b.mean()
    den = np.sqrt((a * a).sum() * (b * b).sum())
    return float((a * b).sum() / den) if den > 0 else float("nan")


def _slope(f, p, lo, hi):
    m = (f >= lo) & (f <= hi) & (p > 0) & np.isfinite(p)
    return float(np.polyfit(np.log(f[m]), np.log(p[m]), 1)[0]) if m.sum() >= 2 else float("nan")


def _nanstat(x, fn):
    x = np.asarray([v for v in x if v is not None and np.isfinite(v)])
    return float(fn(x)) if len(x) else float("nan")


# ------------------------------------------------------------------ per-scan accumulator
class ScanAcc:
    def __init__(self):
        self.acc = Acc()
        self.n_frames = 0
        self.n_plane = 0
        self.valid = np.zeros(2)                    # valid px, all px
        self.valid_range = 0
        self.conf_cnt = np.zeros(3)
        self.zcounts = np.zeros(len(Z_EDGES) + 1)
        self.zvals = []
        self.grad_hist = np.zeros(len(GRAD_EDGES) - 1)
        self.grad_samples = []
        self.conf_z = np.zeros((len(Z_EDGES) - 1, 3))
        self.conf_g = np.zeros((len(CONF_GRAD_EDGES) - 1, 2))        # [bin][conf>=2, conf<2]
        self.r, self.rz = [], []
        self.patch_rms, self.patch_z = [], []
        self.edge_w, self.edge_rank, self.edge_top = [], [], []
        self.n_edges = 0
        self.corr_gd, self.corr_hp, self.corr_abs = [], [], []
        self.psd = np.zeros(len(PSD_EDGES) - 1)
        self.psd_tiles = 0
        self.blobs = {t: np.zeros(len(BLOB_AREAS)) for t in BLOB_THR}
        self.blob_px = 0
        self.lc_lo, self.lc_hi, self.lowconf_clust = [], [], []
        self.pairs = {}                             # (kind, bin) -> list of residual arrays
        self.pair_n = {}
        self.pair_rot = []

    # ---- single frames
    def add_frame(self, d, conf, K, gray, gm=None):
        d = np.asarray(d, np.float64)
        self.n_frames += 1
        z = clean_depth(d)
        val = np.isfinite(z)
        self.valid += (val.sum(), val.size)
        self.valid_range += int(((z >= 0.1) & (z <= 1.5)).sum())
        if conf is not None:
            self.conf_cnt += np.bincount(conf.reshape(-1).clip(0, 2), minlength=3)
        zv = z[val]
        self.zcounts += np.bincount(np.digitize(zv, Z_EDGES), minlength=len(Z_EDGES) + 1)
        self.zvals.append(zv[::8])
        gm = depth_gradient(d) if gm is None else gm
        gv = np.isfinite(gm)
        self.grad_hist += np.histogram(gm[gv], GRAD_EDGES)[0]
        self.grad_samples.append(gm[gv][::6])
        if conf is not None:
            zb = np.digitize(z, Z_EDGES) - 1
            for b in range(len(Z_EDGES) - 1):
                m = val & (zb == b)
                if m.any():
                    self.conf_z[b] += np.bincount(conf[m].clip(0, 2), minlength=3)
            gb = np.digitize(gm, CONF_GRAD_EDGES) - 1
            for b in range(len(CONF_GRAD_EDGES) - 1):
                m = gv & (gb == b)
                if m.any():
                    c2 = int((conf[m] >= 2).sum())
                    self.conf_g[b] += (c2, int(m.sum()) - c2)
        # RGB coupling and edges (need no plane)
        gi = image_gradient(gray)
        both = gv & np.isfinite(gi)
        if both.sum() > 500:
            self.corr_gd.append(_pearson(np.log1p(gm[both]), gi[both]))
        w, er, ec = edge_events(d)
        if len(w):
            gmax = ndimage.maximum_filter(np.nan_to_num(gi), size=3)
            ref = np.sort(gmax[np.isfinite(gi)])
            rk = np.searchsorted(ref, gmax[er, ec]) / len(ref)
            self.edge_w.append(w)
            self.edge_rank.append(rk)
            self.edge_top.append(rk >= 0.8)
            self.n_edges += len(w)
        lres, lok = local_residual(d, gm)
        bc, npx = blob_counts(lres, lok)
        if conf is not None:
            lo, hi = lok & (conf < 2), lok & (conf >= 2)
            self.lc_lo.append(np.abs(lres[lo]) * 1e3)
            self.lc_hi.append(np.abs(lres[hi][::4]) * 1e3)
            low = conf < 2
            if low.sum() > 30:       # share of low-confidence pixels that have a low-confidence 4-neighbour (spatial clustering)
                nb = ndimage.convolve(low.astype(np.uint8), np.array([[0, 1, 0], [1, 0, 1], [0, 1, 0]], np.uint8), mode="constant")
                self.lowconf_clust.append(float((nb[low] > 0).mean()))
        for t in BLOB_THR:
            self.blobs[t] += np.array(bc[t])
        self.blob_px += npx
        # plane-based
        plane = frame_plane(d, K)
        if plane is None:
            return
        self.n_plane += 1
        self.acc.add(d, conf, K, None)
        r, _ = residual_map(d, K, plane)
        tab = np.isfinite(r) & (np.abs(r) < 0.02)
        self.r.append(r[tab].astype(np.float32))
        self.rz.append(z[tab].astype(np.float32))
        pr, pz = flat_patches(d, tab)
        self.patch_rms.append(pr)
        self.patch_z.append(pz)
        p, n = tile_psd(np.where(tab, r * 1e3, 0.0), tab)
        if n:
            self.psd += p
            self.psd_tiles += n
        # texture leakage on flat pixels
        flat = ndimage.binary_erosion(tab, iterations=2)
        rt = np.where(tab, r, 0.0)
        wt = tab.astype(np.float64)
        sm = ndimage.gaussian_filter(rt, 3) / np.maximum(ndimage.gaussian_filter(wt, 3), 1e-6)
        hp = r - sm
        ihp = gray - ndimage.gaussian_filter(gray, 2)
        m = flat & np.isfinite(hp) & np.isfinite(gi)
        if m.sum() > 500:
            self.corr_hp.append(_pearson(hp[m], ihp[m]))
            self.corr_abs.append(_pearson(np.abs(hp[m]), gi[m]))

    # ---- frame pairs
    def add_pair(self, res, cs, baseline, rot_deg):
        b = int(np.digitize(baseline, BASE_EDGES)) - 1
        if b < 0 or b >= len(BASE_EDGES) - 1:
            return
        self.pair_rot.append(rot_deg)
        sel = np.isfinite(res) & (np.abs(res) < 0.03)
        for kind, m in (("all", sel), ("c2", sel & (cs[0] >= 2) & (cs[1] >= 2) if cs is not None else sel)):
            self.pairs.setdefault((kind, b), []).append(res[m].astype(np.float32))
        self.pair_n[b] = self.pair_n.get(b, 0) + 1

    # ---- results
    def summary(self):
        S, C = {}, {}
        S["n_frames"] = self.n_frames
        S["n_frames_plane"] = self.n_plane
        S["valid_frac"] = float(self.valid[0] / max(self.valid[1], 1))
        S["valid_frac_range"] = float(self.valid_range / max(self.valid[1], 1))
        tot = self.conf_cnt.sum()
        for c in range(3):
            S[f"conf{c}_frac"] = float(self.conf_cnt[c] / tot) if tot else float("nan")
        zl = [_zlab(a, b) for a, b in zip(Z_EDGES[:-1], Z_EDGES[1:])]
        nz = max(self.zcounts[1:-1].sum(), 1)
        for i, lab in enumerate(zl):
            S[f"zhist_{lab}"] = float(self.zcounts[i + 1] / max(self.zcounts.sum(), 1))
        zv = np.concatenate(self.zvals) if self.zvals else np.zeros(0)
        for q in (5, 25, 50, 75, 95):
            S[f"z_p{q}"] = float(np.percentile(zv, q)) if len(zv) else float("nan")
        C["zhist_edges"] = list(Z_EDGES)
        C["zhist"] = (self.zcounts / max(self.zcounts.sum(), 1)).tolist()
        # gradient
        gs = np.concatenate(self.grad_samples) if self.grad_samples else np.zeros(0)
        for q in (50, 90, 99, 99.9):
            S[f"grad_p{q:g}_mm_px"] = float(np.percentile(gs, q)) if len(gs) else float("nan")
        gh = self.grad_hist / max(self.grad_hist.sum(), 1)
        S["grad_frac_gt15"] = float(gh[-2:].sum())
        for i, (a, b) in enumerate(zip(GRAD_EDGES[:-1], GRAD_EDGES[1:])):
            S[f"grad_hist_{a:g}-{'inf' if b > 1e8 else format(b, 'g')}"] = float(gh[i])
        C["grad_hist_edges_mm_px"] = [min(g, 1e6) for g in GRAD_EDGES]
        C["grad_hist"] = gh.tolist()
        # confidence vs range / gradient
        for i, lab in enumerate(zl):
            n = self.conf_z[i].sum()
            if n > 500:
                S[f"conf2_by_z_{lab}"] = float(self.conf_z[i, 2] / n)
                S[f"conf0_by_z_{lab}"] = float(self.conf_z[i, 0] / n)
        for i, (a, b) in enumerate(zip(CONF_GRAD_EDGES[:-1], CONF_GRAD_EDGES[1:])):
            n = self.conf_g[i].sum()
            if n > 500:
                S[f"conflt2_by_grad_{a:g}-{'inf' if b > 1e8 else format(b, 'g')}"] = float(self.conf_g[i, 1] / n)
        # edges
        S["edge_n_per_frame"] = self.n_edges / max(self.n_frames, 1)
        if self.edge_w:
            w = np.concatenate(self.edge_w)
            rk = np.concatenate(self.edge_rank)
            S["edge_width_med_px"] = float(np.median(w))
            S["edge_width_mean_px"] = float(w.mean())
            S["edge_frac_le_1p5"] = float((w <= 1.5).mean())
            S["edge_rgb_rank_mean"] = float(rk.mean())
            S["edge_rgb_top20_frac"] = float((rk >= 0.8).mean())
            C["edge_width_hist"] = np.histogram(w, np.arange(1, 8.5, 0.5))[0].tolist()
        # coupling
        S["corr_gd_gi"] = _nanstat(self.corr_gd, np.mean)
        S["corr_flat_hp"] = _nanstat(self.corr_hp, np.mean)
        S["corr_flat_abs"] = _nanstat(self.corr_abs, np.mean)
        # plane / patches
        if self.r:
            r = np.concatenate(self.r).astype(np.float64)
            z = np.concatenate(self.rz)
            S["plane_n_px"] = int(len(r))
            S["plane_rms_mm"] = 1e3 * float(np.sqrt((r ** 2).mean()))
            S["plane_sigma_mad_mm"] = 1e3 * mad_sigma(r)
            for a, b in zip(Z_EDGES[:-1], Z_EDGES[1:]):
                m = (z >= a) & (z < b)
                if m.sum() > 500:
                    S[f"plane_rms_z{_zlab(a, b)}_mm"] = 1e3 * float(np.sqrt((r[m] ** 2).mean()))
            pr = np.concatenate(self.patch_rms)
            pz = np.concatenate(self.patch_z)
            S["patch_n"] = int(len(pr))
            if len(pr):
                S["patch_rms_med_mm"] = float(np.median(pr))
                S["patch_rms_p90_mm"] = float(np.percentile(pr, 90))
            for a, b in zip(Z_EDGES[:-1], Z_EDGES[1:]):
                m = (pz >= a) & (pz < b)
                if m.sum() > 100:
                    S[f"patch_rms_z{_zlab(a, b)}_mm"] = float(np.median(pr[m]))
            a = self.acc.summary()
            for k in ("sigma_hp_mm", "sigma_lowfreq_mm", "corr_len_px", "bridged_frac_raw", "excess_kurtosis"):
                S[f"acc_{k}"] = a[k]
            S["acc_autocorr_h1"] = a["autocorr_h"][1]
            S["acc_hp_autocorr_h1"] = a["hp_autocorr_h"][1]
            for c, v in a.get("sigma_vs_conf_mm", {}).items():
                S[f"acc_sigma_mad_conf{c}_mm"] = v[0]
        S["psd_tiles"] = self.psd_tiles
        if self.psd_tiles:
            p = self.psd / self.psd_tiles
            f = np.sqrt(PSD_EDGES[:-1] * PSD_EDGES[1:])
            S["psd_slope_mid"] = _slope(f, p, 0.05, 0.2)
            S["psd_slope_high"] = _slope(f, p, 0.2, 0.5)
            S["psd_level_0p3_mm2"] = float(np.interp(0.3, f, p))
            S["psd_level_0p08_mm2"] = float(np.interp(0.08, f, p))
            C["psd_f"] = f.tolist()
            C["psd"] = p.tolist()
        # temporal
        S["n_pairs"] = int(sum(self.pair_n.values()))
        S["pair_rot_med_deg"] = _nanstat(self.pair_rot, np.median)
        for kind in ("c2", "all"):
            for b in range(len(BASE_EDGES) - 1):
                arrs = self.pairs.get((kind, b))
                lab = f"tmp_{kind}_b{BASE_EDGES[b] * 100:g}-{BASE_EDGES[b + 1] * 100:g}cm"
                if not arrs:
                    continue
                x = np.concatenate(arrs).astype(np.float64)
                if len(x) < 2000:
                    continue
                S[f"{lab}_sigma_mm"] = 1e3 * mad_sigma(x - np.median(x))
                S[f"{lab}_in5mm"] = float((np.abs(x) < 0.005).mean())
                S[f"{lab}_bias_mm"] = 1e3 * float(np.median(x))
                S[f"{lab}_npairs"] = self.pair_n.get(b, 0)
        lo = np.concatenate(self.lc_lo) if self.lc_lo else np.zeros(0)
        hi = np.concatenate(self.lc_hi) if self.lc_hi else np.zeros(0)
        S["lowconf_n_px_nonedge"] = int(len(lo))
        S["lowconf_abs_res_mm"] = float(np.mean(lo)) if len(lo) >= 30 else float("nan")
        S["conf2_abs_res_mm"] = float(np.mean(hi)) if len(hi) else float("nan")
        S["lowconf_clustered_frac"] = _nanstat(self.lowconf_clust, np.mean)
        # blobs
        for t in BLOB_THR:
            for i, (lo, hi) in enumerate(BLOB_AREAS):
                S[f"blob_t{t * 1e3:g}_a{lo}-{'inf' if hi > 1e8 else hi}_per10k"] = float(self.blobs[t][i] / max(self.blob_px, 1) * 1e4)
        return {"scalars": S, "curves": C}


# ------------------------------------------------------------------ scan driver
def analyze_scan(path, max_frames=60, ks=PAIR_KS, max_pair_frames=None):
    """All statistics of one scan directory (frames.jsonl, depth/, conf/, rgb/). ARKit poses as recorded."""
    path = Path(path)
    sc = Scan(path, poses="arkit")
    fr = [f for f in sc.frames if f.tracking_state == "normal"]
    n = len(fr)
    sub = np.unique(np.linspace(0, n - 1, min(n, max_frames)).astype(int)) if n else np.zeros(0, int)
    cache = {}

    def get(i):
        if i not in cache:
            if len(cache) > 160:
                cache.clear()
            f = fr[i]
            d = f.depth().astype(np.float64)
            cache[i] = (d, f.confidence(), depth_gradient(d))
        return cache[i]

    A = ScanAcc()
    for i in sub:
        f = fr[i]
        d, c, gm = get(i)
        gray = load_gray(path / "rgb" / f"{f.index:06d}.jpg", f.depth_size)
        A.add_frame(d, c, f.K_depth, gray, gm)
        for k in ks:
            if i + k >= n:
                continue
            g = fr[i + k]
            dj, cj, gj = get(i + k)
            res, cs = pair_residual(d, c, gm, f.K_depth, f.T_cw, dj, cj, gj, g.K_depth, g.T_cw)
            Ti, Tj = f.T_cw, g.T_cw
            ang = np.degrees(np.arccos(np.clip((np.trace(Ti[:3, :3].T @ Tj[:3, :3]) - 1) / 2, -1, 1)))
            A.add_pair(res, cs, float(np.linalg.norm(Ti[:3, 3] - Tj[:3, 3])), float(ang))
    out = A.summary()
    out["scan"] = str(path)
    out["config"] = {"max_frames": max_frames, "pair_ks": list(ks), "frames_total": len(sc.frames), "frames_normal": n,
                     "subsample_idx": [int(fr[i].index) for i in sub]}
    return out


def _run_one(args):
    path, group, out_dir, max_frames = args
    res = analyze_scan(path, max_frames)
    res["group"] = group
    p = Path(out_dir) / f"{group}__{Path(path).name}.json"
    p.write_text(json.dumps(res, indent=1, default=float))
    return str(p)


KEY_ROWS = [
    ("n_frames", "frames analysed per scan"), ("valid_frac", "valid pixel fraction"), ("valid_frac_range", "valid fraction 0.1-1.5 m"),
    ("conf0_frac", "conf 0 share"), ("conf1_frac", "conf 1 share"), ("conf2_frac", "conf 2 share"),
    ("z_p5", "range p5 (m)"), ("z_p50", "range median (m)"), ("z_p95", "range p95 (m)"),
    ("plane_rms_mm", "plane residual RMS (mm), |r|<20"), ("plane_sigma_mad_mm", "plane residual MAD sigma (mm)"),
    ("plane_rms_z0.2-0.3_mm", "plane RMS z 0.2-0.3 m"), ("plane_rms_z0.3-0.4_mm", "plane RMS z 0.3-0.4 m"),
    ("plane_rms_z0.4-0.5_mm", "plane RMS z 0.4-0.5 m"), ("plane_rms_z0.5-0.65_mm", "plane RMS z 0.5-0.65 m"),
    ("plane_rms_z0.65-0.8_mm", "plane RMS z 0.65-0.8 m"),
    ("patch_rms_med_mm", "flat 9x9 patch RMS median (mm)"), ("patch_rms_p90_mm", "flat patch RMS p90 (mm)"),
    ("patch_rms_z0.2-0.3_mm", "patch RMS z 0.2-0.3"), ("patch_rms_z0.3-0.4_mm", "patch RMS z 0.3-0.4"),
    ("patch_rms_z0.4-0.5_mm", "patch RMS z 0.4-0.5"), ("patch_rms_z0.5-0.65_mm", "patch RMS z 0.5-0.65"),
    ("acc_sigma_hp_mm", "3 px high-pass sigma (mm)"), ("acc_corr_len_px", "residual correlation length (px)"),
    ("grad_p50_mm_px", "|grad depth| p50 (mm/px)"), ("grad_p90_mm_px", "|grad depth| p90"), ("grad_p99_mm_px", "|grad depth| p99"),
    ("grad_p99.9_mm_px", "|grad depth| p99.9"), ("grad_frac_gt15", "share |grad| > 15 mm/px"),
    ("edge_n_per_frame", "depth steps >= 20 mm per frame"), ("edge_width_med_px", "edge width median (px)"),
    ("edge_frac_le_1p5", "edges <= 1.5 px wide"), ("edge_rgb_rank_mean", "edge RGB-gradient rank (0.5 = unrelated)"),
    ("edge_rgb_top20_frac", "edges on top-20% RGB gradient"),
    ("corr_gd_gi", "corr log1p|grad d| vs |grad RGB|"), ("corr_flat_hp", "flat: corr depth hp vs RGB hp"),
    ("corr_flat_abs", "flat: corr |depth hp| vs |grad RGB|"),
    ("psd_slope_mid", "residual PSD slope 0.05-0.2 c/px"), ("psd_slope_high", "residual PSD slope 0.2-0.5 c/px"),
    ("psd_level_0p08_mm2", "PSD at 0.08 c/px (mm^2)"), ("psd_level_0p3_mm2", "PSD at 0.3 c/px (mm^2)"),
    ("conf2_by_z_0.2-0.3", "conf2 share z 0.2-0.3"), ("conf2_by_z_0.3-0.4", "conf2 share z 0.3-0.4"),
    ("conf2_by_z_0.4-0.5", "conf2 share z 0.4-0.5"), ("conf2_by_z_0.5-0.65", "conf2 share z 0.5-0.65"),
    ("conf2_by_z_0.65-0.8", "conf2 share z 0.65-0.8"),
    ("conflt2_by_grad_0-1", "conf<2 share, |grad| < 1"), ("conflt2_by_grad_1-4", "conf<2 share, |grad| 1-4"),
    ("conflt2_by_grad_4-15", "conf<2 share, |grad| 4-15"), ("conflt2_by_grad_15-inf", "conf<2 share, |grad| > 15"),
    ("lowconf_n_px_nonedge", "non-edge conf<2 pixels (count, 30 frames)"), ("lowconf_abs_res_mm", "mean |res vs median7| conf<2 non-edge (mm)"), ("conf2_abs_res_mm", "same, conf 2 (mm)"), ("lowconf_clustered_frac", "conf<2 px with conf<2 neighbour"),
    ("pair_rot_med_deg", "pair rotation median (deg)"),
    ("tmp_c2_b0-1cm_sigma_mm", "temporal sigma, baseline < 1 cm (conf2 both)"),
    ("tmp_c2_b1-3cm_sigma_mm", "temporal sigma, 1-3 cm"), ("tmp_c2_b3-6cm_sigma_mm", "temporal sigma, 3-6 cm"),
    ("tmp_c2_b6-12cm_sigma_mm", "temporal sigma, 6-12 cm"),
    ("tmp_c2_b1-3cm_in5mm", "temporal share |res|<5 mm, 1-3 cm"), ("tmp_c2_b3-6cm_in5mm", "temporal share |res|<5 mm, 3-6 cm"),
    ("tmp_c2_b6-12cm_in5mm", "temporal share |res|<5 mm, 6-12 cm"),
    ("tmp_c2_b3-6cm_bias_mm", "temporal median residual, 3-6 cm (mm)"),
    ("blob_t3_a1-1_per10k", "blobs >3 mm, 1 px (per 10k px)"), ("blob_t3_a2-3_per10k", "blobs >3 mm, 2-3 px"),
    ("blob_t3_a4-8_per10k", "blobs >3 mm, 4-8 px"), ("blob_t3_a9-20_per10k", "blobs >3 mm, 9-20 px"),
    ("blob_t6_a1-1_per10k", "blobs >6 mm, 1 px"), ("blob_t6_a2-3_per10k", "blobs >6 mm, 2-3 px"),
    ("blob_t6_a4-8_per10k", "blobs >6 mm, 4-8 px"),
]


def aggregate(records):
    """records: per-scan dicts with 'group' and 'scalars' -> {group: {n_scans, stats: {key: {mean, sd, min, max, n}}}}."""
    groups = {}
    for r in records:
        groups.setdefault(r["group"], []).append(r)
    out = {}
    for g, rs in groups.items():
        keys = sorted({k for r in rs for k in r["scalars"]})
        st = {}
        for k in keys:
            v = np.array([r["scalars"][k] for r in rs if k in r["scalars"] and r["scalars"][k] is not None], float)
            v = v[np.isfinite(v)]
            if len(v):
                st[k] = {"mean": float(v.mean()), "sd": float(v.std(ddof=1)) if len(v) > 1 else None, "min": float(v.min()),
                         "max": float(v.max()), "n": int(len(v))}
        out[g] = {"n_scans": len(rs), "n_frames_total": int(sum(r["scalars"].get("n_frames", 0) for r in rs)), "stats": st}
    return out


def markdown(agg):
    names = list(agg)
    head = "| statistic | " + " | ".join(f"{g} (scans {agg[g]['n_scans']}, frames {agg[g]['n_frames_total']})" for g in names) + " |"
    lines = [head, "|---|" + "---|" * len(names)]
    for k, lab in KEY_ROWS:
        cells = []
        for g in names:
            s = agg[g]["stats"].get(k)
            if s is None:
                cells.append("n/a")
            elif s["n"] > 1:
                cells.append(f"{s['mean']:.4g} [{s['min']:.3g}, {s['max']:.3g}]")
            else:
                cells.append(f"{s['mean']:.4g}")
        lines.append(f"| {lab} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    r = sp.add_parser("run")
    r.add_argument("--group", required=True)
    r.add_argument("--out-dir", required=True)
    r.add_argument("--max-frames", type=int, default=60)
    r.add_argument("--jobs", type=int, default=1)
    r.add_argument("scans", nargs="+")
    t = sp.add_parser("table")
    t.add_argument("--dir", required=True)
    t.add_argument("--md", default=None)
    a = ap.parse_args(argv)
    if a.cmd == "run":
        Path(a.out_dir).mkdir(parents=True, exist_ok=True)
        jobs = [(s, a.group, a.out_dir, a.max_frames) for s in a.scans]
        if a.jobs > 1:
            import multiprocessing as mp
            with mp.get_context("fork").Pool(a.jobs) as pool:
                outs = pool.map(_run_one, jobs)
        else:
            outs = [_run_one(j) for j in jobs]
        print("\n".join(outs))
    else:
        d = Path(a.dir)
        recs = [json.loads(p.read_text()) for p in sorted(d.glob("*__*.json"))]
        agg = aggregate(recs)
        (d / "summary.json").write_text(json.dumps(agg, indent=1))
        md = markdown(agg)
        Path(a.md or d / "summary.md").write_text(md + "\n")
        print(md)


if __name__ == "__main__":
    main()
