"""Depth-sensor statistics that can be measured identically on a real ARKit scan and on a simulated one.

Everything is per frame and pose-free: the table plane is fitted in the camera frame of each frame
(volume.ransac_plane, seeded; NOT Open3D), so pose drift and per-frame offset cannot leak in.
r = observed depth - depth where the ray meets that plane (metres), on table pixels (|r| < 20 mm).

    Acc().add(depth, conf, K, mask)  for every frame, then Acc().summary()

K is the depth-grid intrinsics with pixel centres on integers (loader.Frame.K_depth); mask (optional, bool at depth
resolution) marks food: it is excluded from the table set and defines the edge profile.
"""
from __future__ import annotations

import numpy as np
from scipy import ndimage

from foodscan.volume import ransac_plane

Z_BINS = (0.15, 0.30, 0.40, 0.50, 0.65, 1.0)
ANG_BINS = (0, 25, 45, 60, 75, 91)          # degrees between ray and table normal
LAGS = (1, 2, 3, 4, 6, 8)
SD_BINS = np.arange(-6, 7)                  # signed distance to the food mask, depth px (negative = outside)


def frame_plane(d, K, thresh=0.006, seed=0):
    """(n, c) camera-frame plane n.X + c = 0 of the dominant surface, or None."""
    v, u = np.mgrid[0:d.shape[0]:2, 0:d.shape[1]:2]
    z = d[::2, ::2]
    m = (z > 0.1) & (z < 1.5)
    if m.sum() < 800:
        return None
    X = np.stack([(u - K[0, 2]) / K[0, 0] * z, (v - K[1, 2]) / K[1, 1] * z, z], -1)[m]
    pl = ransac_plane(X, thresh, 300, seed)[0]
    return pl[:3], float(pl[3])


def residual_map(d, K, plane):
    """(r, cosang): r (H, W) along-ray residual to the plane (NaN where depth <= 0), cosang between ray and normal."""
    n, c = plane
    v, u = np.mgrid[0:d.shape[0], 0:d.shape[1]]
    dc = np.stack([(u - K[0, 2]) / K[0, 0], (v - K[1, 2]) / K[1, 1], np.ones(u.shape)], -1)
    s = dc @ n
    ok = (d > 0) & (np.abs(s) > 1e-3)
    dp = np.where(ok, -c / np.where(ok, s, 1.0), np.nan)
    r = np.where(ok, d - dp, np.nan)
    ca = np.abs(s) / np.linalg.norm(dc, axis=-1)
    return r, ca


def _acorr(r, lag, axis):
    a, b = (r[:, :-lag], r[:, lag:]) if axis == 1 else (r[:-lag], r[lag:])
    m = np.isfinite(a) & np.isfinite(b)
    return float((a[m] * b[m]).sum()), float(((a[m] ** 2 + b[m] ** 2) / 2).sum())


def mad_sigma(x):
    return 1.4826 * float(np.median(np.abs(x))) if len(x) else float("nan")


class Acc:
    def __init__(self):
        self.r, self.z, self.ca, self.cf, self.hp = [], [], [], [], []
        self.hpac = {(l, a): [0.0, 0.0] for l in LAGS for a in (0, 1)}
        self.ac = {(l, a): [0.0, 0.0] for l in LAGS for a in (0, 1)}
        self.prof = []                      # per-frame normalised edge profile (len SD_BINS) and conf-2 share
        self.conf2_prof = []
        self.edge = [0, 0]                  # bridged triples, edge triples (raw, no conf masking)
        self.conf_hist = np.zeros(3)
        self.frames = 0
        self.prev = None                    # (r, plane-independent) for temporal pairs

    def add(self, d, conf, K, mask=None):
        plane = frame_plane(d, K)
        if plane is None:
            return
        self.frames += 1
        r, ca = residual_map(d, K, plane)
        food = None
        if mask is not None and mask.any():
            food = ndimage.binary_dilation(mask, iterations=3)
        tab = np.isfinite(r) & (np.abs(r) < 0.02)
        if food is not None:
            tab &= ~food
        # per-frame mean offset is part of the plane fit already; keep r as is
        rt = np.where(tab, r, np.nan)
        g = tab
        self.r.append(r[g]); self.z.append(d[g]); self.ca.append(ca[g])
        self.cf.append(conf[g] if conf is not None else np.full(g.sum(), 2, np.uint8))
        # autocorrelation on the table residual (mean removed)
        rm = rt - np.nanmean(rt)
        for (l, a), acc in self.ac.items():
            num, den = _acorr(rm, l, a)
            acc[0] += num; acc[1] += den
        # high-pass (normalised Gaussian, sigma 3 px) = the part an average over neighbouring pixels can remove
        w = np.isfinite(rt).astype(np.float64)
        sm = ndimage.gaussian_filter(np.nan_to_num(rt), 3) / np.maximum(ndimage.gaussian_filter(w, 3), 1e-6)
        hp = np.where(w > 0, rt - sm, np.nan)
        self.hp.append(hp[w > 0])
        for (l, a), acc in self.hpac.items():
            num, den = _acorr(hp, l, a)
            acc[0] += num; acc[1] += den
        if conf is not None:
            self.conf_hist += np.bincount(conf.reshape(-1).clip(0, 2), minlength=3)
        # raw edge ramp statistic (jump >= 15 mm between left/right neighbours, middle strictly between)
        L, C, R = d[:, :-2], d[:, 1:-1], d[:, 2:]
        mt = (L > 0) & (C > 0) & (R > 0) & (np.abs(L - R) >= 0.015)
        lo, hi = np.minimum(L, R), np.maximum(L, R)
        self.edge[0] += int((mt & (C > lo + 0.003) & (C < hi - 0.003)).sum())
        self.edge[1] += int(mt.sum())
        # edge profile across the food mask
        if mask is not None and mask.sum() > 60:
            sdb = np.where(mask, np.round(ndimage.distance_transform_edt(mask)) - 1,
                           -np.round(ndimage.distance_transform_edt(~mask))).astype(int)   # outside -1,-2..; inside 0,1,..
            okp = np.isfinite(r) & (np.abs(r) < 0.15)
            ro = r[okp & (sdb <= -5) & (sdb >= -9)]
            ri = r[okp & (sdb >= 3) & (sdb <= 8)]
            if len(ro) > 30 and len(ri) > 30:
                r_out, r_in = float(np.median(ro)), float(np.median(ri))
                if r_out - r_in > 0.008:
                    f = np.full(len(SD_BINS), np.nan)
                    c2 = np.full(len(SD_BINS), np.nan)
                    for i, b in enumerate(SD_BINS):
                        m = okp & (sdb == b)
                        if m.sum() > 8:
                            f[i] = (np.median(r[m]) - r_out) / (r_in - r_out)
                            if conf is not None:
                                c2[i] = float((conf[m] == 2).mean())
                    self.prof.append(f); self.conf2_prof.append(c2)

    def summary(self) -> dict:
        r = np.concatenate(self.r); z = np.concatenate(self.z); ca = np.concatenate(self.ca); cf = np.concatenate(self.cf)
        out = {"frames": self.frames, "n_px": int(len(r)), "sigma_mad_mm": 1e3 * mad_sigma(r), "std_mm": 1e3 * float(r.std()),
               "excess_kurtosis": float(((r - r.mean()) ** 4).mean() / r.var() ** 2 - 3)}
        out["sigma_vs_z_mm"] = {f"{a}-{b}": (round(1e3 * mad_sigma(r[(z >= a) & (z < b)]), 3), int(((z >= a) & (z < b)).sum()))
                                for a, b in zip(Z_BINS[:-1], Z_BINS[1:]) if ((z >= a) & (z < b)).sum() > 500}
        ang = np.degrees(np.arccos(np.clip(ca, 0, 1)))
        out["sigma_vs_incidence_mm"] = {f"{a}-{b}": (round(1e3 * mad_sigma(r[(ang >= a) & (ang < b)]), 3), int(((ang >= a) & (ang < b)).sum()))
                                        for a, b in zip(ANG_BINS[:-1], ANG_BINS[1:]) if ((ang >= a) & (ang < b)).sum() > 500}
        out["sigma_vs_conf_mm"] = {str(c): (round(1e3 * mad_sigma(r[cf == c]), 3), int((cf == c).sum())) for c in (0, 1, 2) if (cf == c).sum() > 200}
        out["autocorr_h"] = {l: round(self.ac[(l, 1)][0] / max(self.ac[(l, 1)][1], 1e-12), 3) for l in LAGS}
        out["autocorr_v"] = {l: round(self.ac[(l, 0)][0] / max(self.ac[(l, 0)][1], 1e-12), 3) for l in LAGS}
        ac = np.r_[1.0, [(out["autocorr_h"][l] + out["autocorr_v"][l]) / 2 for l in LAGS]]
        lg = np.array((0,) + LAGS, float)
        below = np.where(ac < np.exp(-1))[0]
        out["corr_len_px"] = float(np.interp(np.exp(-1), ac[below[0] - 1:below[0] + 1][::-1], lg[below[0] - 1:below[0] + 1][::-1])) if len(below) else 99.0   # 99 = beyond 8 px
        hp = np.concatenate(self.hp)
        out["sigma_hp_mm"] = 1e3 * mad_sigma(hp)
        out["sigma_lowfreq_mm"] = 1e3 * float(np.sqrt(max(mad_sigma(r) ** 2 - mad_sigma(hp) ** 2, 0)))
        out["hp_autocorr_h"] = {l: round(self.hpac[(l, 1)][0] / max(self.hpac[(l, 1)][1], 1e-12), 3) for l in LAGS}
        out["hp_autocorr_v"] = {l: round(self.hpac[(l, 0)][0] / max(self.hpac[(l, 0)][1], 1e-12), 3) for l in LAGS}
        tot = self.conf_hist.sum()
        out["conf_hist"] = (self.conf_hist / tot).round(4).tolist() if tot else None
        out["bridged_frac_raw"] = self.edge[0] / max(self.edge[1], 1)
        out["n_edge_triples"] = self.edge[1]
        if self.prof:
            P = np.array(self.prof); C2 = np.array(self.conf2_prof)
            out["edge_profile_n"] = len(P)
            out["edge_profile"] = {int(b): round(float(np.nanmedian(P[:, i])), 3) for i, b in enumerate(SD_BINS)}
            out["edge_conf2_share"] = {int(b): round(float(np.nanmean(C2[:, i])), 3) for i, b in enumerate(SD_BINS)}
            # bleed width = outside-boundary area under the normalised ramp (px of object smeared outward)
            out["bleed_px"] = float(sum(max(0.0, out["edge_profile"][int(b)]) for b in SD_BINS if b < 0 and not np.isnan(out["edge_profile"][int(b)])))
        return out
