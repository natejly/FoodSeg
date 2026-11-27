"""Floor audit D: depth statistics of a scan (real iPad or simulated), comparable across sources.

    python -m eval.errbudget_floor_depthstats OUT.json SCAN_DIR [SCAN_DIR ...] [--stride 6]

Per scan (frames at `stride`, min_conf 2, max_depth 0.8 exactly like volume.depth_views):
  sigma_hat_mm      volume.depth_noise_sigma (what sets the carve margin)
  res_*             table-pixel residual (observed depth - ray/plane depth, |r| < 20 mm): MAD-sigma, std, excess kurtosis, p99.9, lag-1
                    horizontal autocorrelation (spatially correlated noise), per-frame mean offset SD (frame bias = pose z error + depth bias),
                    per-frame table-plane tilt (deg) vs the global plane (pose rotation error + depth tilt)
  missing / conf    fraction of pixels with no return, confidence histogram, fraction masked by min_conf 2
  edges             jump pixels (|dd| >= 15 mm to a horizontal/vertical neighbour) per 1000 valid px, bridged fraction (middle pixel of a
                    3-px run strictly between its ends: edge blur / mixed pixels), isolated flying pixels (differs > 30 mm from all 4 neighbours) per 1000 px
  step_mm           median ARKit camera translation step between saved frames
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from foodscan.loader import Scan
from foodscan.volume import Plane, depth_noise_sigma, depth_views, fit_support_plane_info


def table_residuals(K, T, depth, plane: Plane, stride=2, band=0.02):
    d = depth[::stride, ::stride]
    v, u = np.mgrid[0:depth.shape[0]:stride, 0:depth.shape[1]:stride]
    dc = np.stack([(u - K[0, 2]) / K[0, 0], (v - K[1, 2]) / K[1, 1], np.ones(u.shape)], -1)
    slope = (dc @ T[:3, :3].T) @ plane.normal
    h0 = plane.height(T[:3, 3][None])[0]
    ok = (d > 0) & (slope < -1e-3)
    zp = np.where(ok, -h0 / np.where(ok, slope, -1.0), 0.0)
    r = np.where(ok, d - zp, np.nan)
    r[np.abs(r) >= band] = np.nan
    return r, dc, d, T


def scan_stats(path: Path, stride: int) -> dict:
    sc = Scan(path, poses="arkit")
    frames = sc.good_frames(stride)
    out = {"scan": path.name, "n_frames": len(sc.frames), "n_used": len(frames), "depth_size": list(frames[0].depth_size),
           "rgb_size": [sc.meta.get("imageWidth"), sc.meta.get("imageHeight")] if "imageWidth" in sc.meta else None, "device": sc.meta.get("device")}
    # missing / confidence
    nvalid = nmiss = 0
    ch = np.zeros(3)
    for f in frames:
        d = f.depth()
        c = f.confidence()
        bad = ~np.isfinite(d) | (d <= 0)
        nmiss += int(bad.sum())
        nvalid += d.size
        if c is not None:
            ch += np.bincount(c.reshape(-1).clip(0, 2), minlength=3)
    out["missing_frac"] = nmiss / nvalid
    out["conf_hist"] = (ch / max(ch.sum(), 1)).round(4).tolist()
    views = depth_views(sc, stride)
    out["masked_frac_minconf2"] = float(np.mean([(v[2] <= 0).mean() for v in views]))
    # plane from the pooled raw points
    pts = []
    for K, T, d in views[:: max(1, len(views) // 8)]:
        v, u = np.mgrid[0:d.shape[0]:4, 0:d.shape[1]:4]
        z = d[::4, ::4]
        m = z > 0
        X = np.stack([(u - K[0, 2]) / K[0, 0] * z, (v - K[1, 2]) / K[1, 1] * z, z], -1)[m]
        pts.append(X @ T[:3, :3].T + T[:3, 3])
    plane, _ = fit_support_plane_info(np.concatenate(pts), up_hint=np.array([0.0, 1.0, 0.0]))
    out["sigma_hat_mm"] = None if (s := depth_noise_sigma(views, plane)) is None else 1000 * s
    # residual statistics
    allr, lag_num, lag_den, offs, tilts = [], 0.0, 0.0, [], []
    u_ax, v_ax = plane.basis()
    for K, T, d in views:
        r, dc, dd, _ = table_residuals(K, T, d, plane, stride=2)
        g = r[np.isfinite(r)]
        if len(g) < 500:
            continue
        allr.append(g)
        a, b = r[:, :-1], r[:, 1:]
        m = np.isfinite(a) & np.isfinite(b)
        lag_num += float((a[m] * b[m]).sum())
        lag_den += float(((a[m] ** 2 + b[m] ** 2) / 2).sum())
        offs.append(float(g.mean()))
        X = T[:3, 3] + ((dc * dd[..., None]) @ T[:3, :3].T)[np.isfinite(r)]
        h = plane.height(X)
        A = np.c_[np.ones(len(X)), X @ u_ax, X @ v_ax]
        coef = np.linalg.lstsq(A, h, rcond=None)[0]
        tilts.append(float(np.degrees(np.hypot(coef[1], coef[2]))))
    r = np.concatenate(allr)
    mad = 1.4826 * np.median(np.abs(r))
    out.update(res_n=int(len(r)), res_sigma_mad_mm=1000 * mad, res_std_mm=1000 * float(r.std()),
               res_excess_kurtosis=float(((r - r.mean()) ** 4).mean() / r.var() ** 2 - 3), res_p999_mm=1000 * float(np.percentile(np.abs(r), 99.9)),
               res_lag1_autocorr=lag_num / max(lag_den, 1e-12), res_frame_offset_sd_mm=1000 * float(np.std(offs)),
               res_frame_offset_median_mm=1000 * float(np.median(offs)), res_tilt_deg_median=float(np.median(tilts)), res_tilt_deg_p90=float(np.percentile(tilts, 90)))
    # edges
    jump = bridged = tri = flying = valid = 0
    for _, _, d in views:
        m = d > 0
        valid += int(m.sum())
        a, b = d[:, :-1], d[:, 1:]
        mm = m[:, :-1] & m[:, 1:]
        jump += int((mm & (np.abs(a - b) >= 0.015)).sum())
        a, b = d[:-1], d[1:]
        mm = m[:-1] & m[1:]
        jump += int((mm & (np.abs(a - b) >= 0.015)).sum())
        L, C, R = d[:, :-2], d[:, 1:-1], d[:, 2:]
        mt = (L > 0) & (C > 0) & (R > 0) & (np.abs(L - R) >= 0.015)
        tri += int(mt.sum())
        lo, hi = np.minimum(L, R), np.maximum(L, R)
        bridged += int((mt & (C > lo + 0.003) & (C < hi - 0.003)).sum())
        c = d[1:-1, 1:-1]
        nb = [d[:-2, 1:-1], d[2:, 1:-1], d[1:-1, :-2], d[1:-1, 2:]]
        iso = (c > 0)
        for n in nb:
            iso &= (n > 0) & (np.abs(c - n) > 0.03)
        flying += int(iso.sum())
    out.update(jump_per_1000px=1000 * jump / max(valid, 1), bridged_frac=bridged / max(tri, 1), n_edge_triples=tri,
               flying_per_1000px=1000 * flying / max(valid, 1))
    P = np.array([np.array(f.T_cw)[:3, 3] for f in sc.frames])
    out["step_mm"] = 1000 * float(np.median(np.linalg.norm(np.diff(P, axis=0), axis=1)))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("scans", nargs="+", type=Path)
    ap.add_argument("--stride", type=int, default=6)
    a = ap.parse_args()
    rows = []
    for p in a.scans:
        try:
            rows.append(scan_stats(p, a.stride))
            print(p.name, "sigma_hat", rows[-1]["sigma_hat_mm"], flush=True)
        except Exception as e:                            # noqa: BLE001
            import traceback
            rows.append({"scan": p.name, "error": repr(e), "tb": traceback.format_exc()[-500:]})
            print(p.name, "ERROR", e, flush=True)
    a.out.write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
