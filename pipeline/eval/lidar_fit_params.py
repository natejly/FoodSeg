"""Fit the iphone_v1 LiDAR noise profile on real scans (pooled over scans) and write the parameters as JSON.

    python -m eval.lidar_fit_params OUT.json SCAN_DIR [...] [--masks-root DIR]

Within-frame, pose-free (per-frame table plane), conf-2 pixels: sigma_low(z, incidence) of the smooth residual,
sigma_hp (what is left after a 3 px high-pass), P(conf < 2 | z, incidence), noise inflation at conf < 2.
Edge ramp parameters are fitted by eval.lidar_validate (needs the simulator in the loop).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

from foodscan.loader import Scan
from synth.lidar_stats import Acc, mad_sigma


def sigma_model(th, z, ang_deg, thr=45.0):
    s0, kz, kth = th
    return s0 * np.exp(kz * np.maximum(z - 0.40, 0) / 0.1) * np.sqrt(1 + (np.maximum(ang_deg - thr, 0) / kth) ** 2)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("scans", nargs="+", type=Path)
    ap.add_argument("--stride", type=int, default=4)
    ap.add_argument("--masks-root", type=Path, default=None)
    a = ap.parse_args()
    acc = Acc()
    for p in a.scans:
        sc = Scan(p, poses="arkit")
        for f in sc.good_frames(a.stride):
            acc.add(f.depth(), f.confidence(), f.K_depth, None)
    r = np.concatenate(acc.r); z = np.concatenate(acc.z); ang = np.degrees(np.arccos(np.clip(np.concatenate(acc.ca), 0, 1)))
    cf = np.concatenate(acc.cf); hp = np.concatenate(acc.hp)
    # cell medians on conf-2 pixels
    zb = np.array([0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0]); ab = np.array([0, 20, 35, 45, 55, 65, 75, 90.0])
    cells = []
    for i in range(len(zb) - 1):
        for j in range(len(ab) - 1):
            m = (cf == 2) & (z >= zb[i]) & (z < zb[i + 1]) & (ang >= ab[j]) & (ang < ab[j + 1])
            if m.sum() > 4000:
                cells.append((z[m].mean(), ang[m].mean(), mad_sigma(r[m]), m.sum()))
    c = np.array(cells)
    res = least_squares(lambda th: (np.log(sigma_model(th, c[:, 0], c[:, 1])) - np.log(c[:, 2])) * np.sqrt(c[:, 3] / c[:, 3].max()),
                        [0.0017, 0.5, 20.0], bounds=([1e-4, 0, 3], [0.01, 5, 200]))
    s0, kz, kth = res.x
    # conf: P(conf<2) by z and angle (logistic in a * (ang-45)_+ / 10 + b * (z-0.4)_+ / 0.1 + c)
    from scipy.special import expit
    sub = np.random.default_rng(0).choice(len(r), min(len(r), 600000), replace=False)
    X = np.c_[np.maximum(ang[sub] - 45, 0) / 10, np.maximum(z[sub] - 0.4, 0) / 0.1, np.ones(len(sub))]
    y = (cf[sub] < 2).astype(float)
    def nll(w):
        p = np.clip(expit(X @ w), 1e-6, 1 - 1e-6)
        return -(y * np.log(p) + (1 - y) * np.log(1 - p)).mean()
    from scipy.optimize import minimize
    w = minimize(nll, [0.5, 0.5, -3.0], method="Nelder-Mead", options={"maxiter": 800, "xatol": 1e-3, "fatol": 1e-7}).x
    lo = cf < 2
    pred = sigma_model(res.x, z, ang)
    out = dict(s0_m=float(s0), kz=float(kz), kth_deg=float(kth), thr_deg=45.0,
               sigma_hp_m=float(mad_sigma(hp[cf == 2])),
               conf_logit=[float(x) for x in w], p_low_overall=float(lo.mean()),
               lowconf_noise_mult=float(mad_sigma(r[lo] / pred[lo]) / max(mad_sigma(r[~lo] / pred[~lo]), 1e-9)),
               n_px=int(len(r)), n_cells=len(cells), cells=[[round(float(x), 4) for x in row] for row in c],
               fit_rms_log=float(np.sqrt(np.mean(res.fun ** 2))), scans=[p.name for p in a.scans])
    a.out.write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "cells"}, indent=1))


if __name__ == "__main__":
    main()
