"""Depth-map fidelity diagnostics for a scan (real iPad or simulated), same plane + sigma_hat code as run_meal.

  python errbudget_real_depthdiag.py SCAN_DIR [SCAN_DIR ...] --out OUT.json     (pipeline/ on sys.path or run from repo root)
Per scan: confidence histogram, dropout, flying pixels / edge band, table-residual distribution (pooled + per view), pipeline sigma_hat.
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from foodscan.fuse import fuse  # noqa: E402
from foodscan.loader import Scan  # noqa: E402
from foodscan.volume import depth_noise_sigma, depth_views, fit_support_plane_info  # noqa: E402

UP = np.array([0.0, 1.0, 0.0])


def table_residuals(K, T, depth, plane, stride=1, band=0.02):
    d = depth[::stride, ::stride]
    v, u = np.mgrid[0:depth.shape[0]:stride, 0:depth.shape[1]:stride]
    dc = np.stack([(u - K[0, 2]) / K[0, 0], (v - K[1, 2]) / K[1, 1], np.ones(u.shape)], -1)
    slope = (dc @ T[:3, :3].T) @ plane.normal
    h0 = plane.height(T[:3, 3][None])[0]
    ok = (d > 0) & (slope < -1e-3)
    zp = np.where(ok, -h0 / np.where(ok, slope, -1.0), 0.0)
    r = d - zp
    m = ok & (np.abs(r) < band)
    inc = np.degrees(np.arccos(np.clip(-slope, 0, 1)))        # angle between ray and plane normal
    return r[m], zp[m], inc[m]


def diag(scan_dir: Path) -> dict:
    scan = Scan(scan_dir, poses="arkit")   # as mf3d_e2e_run; the healthy real scans resolve "auto" to arkit too
    fr = scan.good_frames(2)
    out = {"scan": scan_dir.name, "pose_source": scan.pose_source, "n_frames": len(scan.frames), "n_views": len(fr)}
    conf = np.concatenate([f.confidence().ravel() for f in fr if f.confidence() is not None])
    out["conf_frac"] = {str(k): float((conf == k).mean()) for k in (0, 1, 2)}
    raw = np.stack([f.depth() for f in fr])
    out["raw_nonfinite_frac"] = float((~np.isfinite(raw)).mean())
    out["raw_zero_frac"] = float((np.isfinite(raw) & (raw <= 0)).mean())
    out["raw_gt_0.8m_frac"] = float((np.isfinite(raw) & (raw > 0.8)).mean())
    md = np.stack([f.masked_depth(min_conf=2, max_depth=0.8) for f in fr])
    out["valid_frac_conf2_<0.8m"] = float((md > 0).mean())
    # flying pixels / edge band on the masked depth the pipeline uses
    fly, edge, nvalid = 0, 0, 0
    for d in md:
        val = d > 0
        dm = np.where(val, d, np.nan)
        pad = np.pad(dm, 1, constant_values=np.nan)
        nb = np.stack([pad[:-2, 1:-1], pad[2:, 1:-1], pad[1:-1, :-2], pad[1:-1, 2:]])
        with np.errstate(invalid="ignore"):
            dif = np.abs(nb - dm[None])
        fin = np.isfinite(dif)
        mn = np.where(fin, dif, np.inf).min(0)
        mx = np.where(fin, dif, -np.inf).max(0)
        fl = val & ((fin.sum(0) == 0) | (mn > 0.02))       # no valid 4-neighbour, or > 2 cm from every one
        eg = val & (mx > 0.01)                              # next to a > 1 cm depth step
        fly += int(fl.sum()); edge += int(eg.sum()); nvalid += int(val.sum())
    out["flying_pixel_frac_of_valid"] = fly / max(nvalid, 1)
    out["edge_band_frac_of_valid"] = edge / max(nvalid, 1)
    # support plane exactly as run_meal
    mesh, pcd = fuse(scan, voxel=0.0015, stride=2)
    pts = np.asarray(pcd.points)
    plane, info = fit_support_plane_info(pts, up_hint=UP)
    out["plane"] = {"tilt_deg": info["tilt_deg"], "gravity_fallback": info["gravity_fallback"], "n_inliers": int(info["n_inliers"]), "n_pts": int(len(pts))}
    views = depth_views(scan)
    out["sigma_hat_mm"] = (lambda s: None if s is None else s * 1000)(depth_noise_sigma(views, plane))
    R, Z, INC, per = [], [], [], []
    for K, T, d in views:
        r, z, inc = table_residuals(K, T, d, plane, stride=2)
        if len(r) > 300:
            per.append((float(1.4826 * np.median(np.abs(r))), float(np.median(r)), float(np.std(r)), len(r)))
        R.append(r); Z.append(z); INC.append(inc)
    r, z, inc = np.concatenate(R), np.concatenate(Z), np.concatenate(INC)
    s0 = 1.4826 * np.median(np.abs(r))
    out["table_resid"] = {"n": int(len(r)), "mean_mm": float(r.mean() * 1e3), "median_mm": float(np.median(r) * 1e3),
                          "std_mm": float(r.std() * 1e3), "mad_sigma_mm": float(s0 * 1e3),
                          "excess_kurtosis": float(((r - r.mean()) ** 4).mean() / r.var() ** 2 - 3),
                          "frac_beyond_3_mad_sigma": float((np.abs(r) > 3 * s0).mean()), "gauss_expect": 0.0027,
                          "frac_beyond_5_mm_cut_within_2cm_band": float((np.abs(r) > 0.005).mean())}
    per = np.array(per)
    if len(per):
        out["per_view"] = {"n": int(len(per)), "sigma_mm_p10_p50_p90": np.percentile(per[:, 0] * 1e3, [10, 50, 90]).round(2).tolist(),
                           "offset_mm_p10_p50_p90": np.percentile(per[:, 1] * 1e3, [10, 50, 90]).round(2).tolist(),
                           "offset_mm_std_across_views": float(per[:, 1].std() * 1e3),
                           "within_view_std_mm_median": float(np.median(per[:, 2]) * 1e3)}
    bins = [(0, 0.2), (0.2, 0.3), (0.3, 0.4), (0.4, 0.6), (0.6, 0.8)]
    out["sigma_by_range_mm"] = {f"{a}-{b}m": float(1.4826 * np.median(np.abs(r[(z >= a) & (z < b)])) * 1e3) for a, b in bins if ((z >= a) & (z < b)).sum() > 500}
    ib = [(0, 30), (30, 45), (45, 60), (60, 90)]
    out["sigma_by_incidence_mm"] = {f"{a}-{b}deg": float(1.4826 * np.median(np.abs(r[(inc >= a) & (inc < b)])) * 1e3) for a, b in ib if ((inc >= a) & (inc < b)).sum() > 500}
    return out


if __name__ == "__main__":
    out = Path(sys.argv[sys.argv.index("--out") + 1])
    dirs = [a for a in sys.argv[1:] if a != "--out" and a != str(out)]
    res = []
    for d in dirs:
        try:
            res.append(diag(Path(d)))
        except Exception as e:  # noqa: BLE001
            res.append({"scan": Path(d).name, "error": repr(e)})
        out.write_text(json.dumps(res, indent=1))
        print(json.dumps(res[-1])[:300], flush=True)
