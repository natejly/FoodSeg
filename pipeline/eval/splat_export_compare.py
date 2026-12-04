"""splatfuse stage D: three-way table export v1 (opacity >= 0.5, 1 point per Gaussian) / export v2 (opacity >= 0.2, 3 points per surfel) / fused LiDAR cloud, from the two D_export_eval.json files (numpy only).

    python -m eval.splat_export_compare --v1 results/splat/D/D_export_eval.json --v2 results/splat/D_v2/D_export_eval.json --out results/splat/D_v2/D_compare.md [--boot 2000]

Paired per scene (scene-clustered bootstrap, seed 0): v2 - LiDAR and v2 - v1.  Also the declared stage D criterion ("fit for use": median surface error not above the LiDAR cloud's by more than 0.5 mm,
colour completeness >= 99 %, density not below the LiDAR cloud's), applied to each export.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from eval.splat_export_eval import boot_ci

KEYS = ["n_points", "points_per_cm2", "nn_spacing_med_mm", "err_med_mm", "err_mean_mm", "err_p95_mm", "within2_mm", "cov2_vis", "cov4_vis", "cov2_vis_food", "cov2_vis_dish", "cov2_hidden", "cov4_hidden", "colour_share"]


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--v1", type=Path, required=True)
    ap.add_argument("--v2", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--boot", type=int, default=2000)
    a = ap.parse_args(argv)
    r1, r2 = json.loads(a.v1.read_text()), json.loads(a.v2.read_text())
    sc = sorted(set(r1) & set(r2))
    f = lambda t: f"{t[0]:.3f} [{t[1]:.3f}, {t[2]:.3f}]"                                          # noqa: E731
    g = lambda r, w, k: np.array([r[s][w][k] for s in sc], float)                                  # noqa: E731
    L = [f"Stage D export v2 vs v1 vs fused LiDAR cloud, {len(sc)} scenes (median over scenes [scene bootstrap CI]; paired differences per scene)", "",
         "| metric | v1 splat (opacity >= 0.5, x1) | v2 splat (opacity >= 0.2, x3) | LiDAR | v2 - LiDAR | v2 - v1 |", "|---|---|---|---|---|---|"]
    for k in KEYS:
        s1, s2, li = g(r1, "splat", k), g(r2, "splat", k), g(r2, "lidar", k)
        L.append(f"| {k} | {f(boot_ci(s1, a.boot))} | {f(boot_ci(s2, a.boot))} | {f(boot_ci(li, a.boot))} | {f(boot_ci(s2 - li, a.boot))} | {f(boot_ci(s2 - s1, a.boot))} |")
    l1, l2 = g(r1, "lidar", "points_per_cm2"), g(r2, "lidar", "points_per_cm2")
    L += ["", f"LiDAR column consistency between the two evaluation runs (same cloud, ICP re-run): max |per-scene difference| in points_per_cm2 {np.abs(l1 - l2).max():.3f}, in err_med_mm {np.abs(g(r1, 'lidar', 'err_med_mm') - g(r2, 'lidar', 'err_med_mm')).max():.3f}.", "",
          "Declared criterion (fit for use = median surface error not above the LiDAR cloud's by more than 0.5 mm AND colour completeness >= 99 % AND density not below the LiDAR cloud's), on the median over scenes and paired:", ""]
    for name, r in (("v1", r1), ("v2", r2)):
        s, li = g(r, "splat", "err_med_mm"), g(r, "lidar", "err_med_mm")
        d, c, dd = boot_ci(s - li, a.boot), g(r, "splat", "colour_share"), boot_ci(g(r, "splat", "points_per_cm2") - g(r, "lidar", "points_per_cm2"), a.boot)
        ok1, ok2 = d[0] <= 0.5, float(np.median(c)) >= 0.99
        ok3 = float(np.median(g(r, "splat", "points_per_cm2"))) >= float(np.median(g(r, "lidar", "points_per_cm2")))
        L.append(f"* {name}: surface error paired diff {f(d)} mm ({'PASS' if ok1 else 'FAIL'}); colour completeness median {np.median(c):.3f} ({'PASS' if ok2 else 'FAIL'}); density median {np.median(g(r, 'splat', 'points_per_cm2')):.1f} vs {np.median(g(r, 'lidar', 'points_per_cm2')):.1f} points/cm2, paired diff {f(dd)} ({'PASS' if ok3 else 'FAIL'}) => {'FIT FOR USE' if ok1 and ok2 and ok3 else 'NOT fit for use'}")
    a.out.write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
