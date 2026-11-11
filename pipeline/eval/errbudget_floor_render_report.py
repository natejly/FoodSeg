"""Tables from errbudget_floor_render outputs (local).   python -m eval.errbudget_floor_render_report DIR_with_res [OUT.csv]"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np


def pct(est, true):
    return None if est is None else 100 * (est / true - 1)


def main() -> None:
    d = Path(sys.argv[1])
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else d / "floor_render.csv"
    rows = []
    for f in sorted((d / "res").glob("*.json")):
        j = json.loads(f.read_text())
        if "error" in j:
            print("ERR", f.name, j["error"])
            continue
        t = j["true_ml"]
        r = {"key": j["key"], "kind": j["kind"], "sigma_mm": j["sigma_mm"], "true_ml": round(t, 2), "tess_vs_analytic_pct": pct(j["tess_ml"], t)}
        for cfg in ("auto", "plane", "carve0.5", "carve1", "carve2"):
            c = j.get(cfg) or {}
            r[f"{cfg}_pct"] = pct(c.get("vol"), t)
            if cfg == "auto":
                r["auto_carve_used"] = (c.get("carve") or {}).get("used")
                r["auto_margin_mm"] = (c.get("carve") or {}).get("margin_mm")
                r["auto_sigma_hat_mm"] = (c.get("carve") or {}).get("sigma_mm")
                r["env_pct"] = pct(c.get("env"), t)
            if cfg.startswith("carve"):
                r[f"{cfg}_shell07_pct"] = pct(c.get("shell07"), t)
        for k in ("fused_n", "fused_d_med_mm", "fused_d_p90_mm", "fused_d_p99_mm", "fused_sd_med_mm"):
            r[k] = j.get(k)
        rows.append(r)
    cols = list(dict.fromkeys(k for r in rows for k in r))
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, cols)
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "rows ->", out)

    def med(rs, k, absval=False):
        x = np.array([r[k] for r in rs if r.get(k) is not None], float)
        x = np.abs(x) if absval else x
        return (float(np.median(x)) if len(x) else float("nan")), len(x)

    for kind in sorted({r["kind"] for r in rows}):
        print(f"\n== {kind}")
        print("sigma | n | auto med signed / med APE | carve0.5 raw | carve1 raw | carve2 raw | carve2+shell0.7 | plane-closing env | fused d med / p90 mm")
        for s in sorted({r["sigma_mm"] for r in rows}):
            rs = [r for r in rows if r["kind"] == kind and r["sigma_mm"] == s]
            if not rs:
                continue
            a = med(rs, "auto_pct")
            line = [f"{s:g}", str(len(rs)), f"{a[0]:+.1f} / {med(rs, 'auto_pct', True)[0]:.1f} (carve used {sum(1 for r in rs if r.get('auto_carve_used'))}/{len(rs)})"]
            for k in ("carve0.5_pct", "carve1_pct", "carve2_pct", "carve2_shell07_pct", "env_pct"):
                line.append(f"{med(rs, k)[0]:+.1f} / {med(rs, k, True)[0]:.1f}")
            line.append(f"{med(rs, 'fused_d_med_mm')[0]:.2f} / {med(rs, 'fused_d_p90_mm')[0]:.2f}")
            print(" | ".join(line))
    print("\nAPE percentiles (median / p90 / max) per config:")
    for kind in sorted({r["kind"] for r in rows}):
        for s in (0.0, 1.0, 2.0):
            rs = [r for r in rows if r["kind"] == kind and r["sigma_mm"] == s]
            for k in ("auto_pct", "carve0.5_pct", "carve1_pct", "carve2_pct", "carve2_shell07_pct"):
                x = np.abs(np.array([r[k] for r in rs if r.get(k) is not None], float))
                if len(x):
                    print(f"  {kind} sigma {s:g} {k:20s} n={len(x)} med {np.median(x):5.2f} p90 {np.percentile(x, 90):5.2f} max {x.max():5.2f}")
    if len({r['kind'] for r in rows}) == 1 and rows[0]["kind"] == "mf3d":
        print("\nMF3D per object (sigma 2 mm): true mL, auto %, carve2 raw %, carve0.5 raw % at sigma 0")
        by = {(r["key"], r["sigma_mm"]): r for r in rows}
        for k in sorted({r["key"] for r in rows}, key=lambda k: by[(k, 2.0)]["true_ml"] if (k, 2.0) in by else 0):
            a, b = by.get((k, 2.0)), by.get((k, 0.0))
            if a and b:
                print(f"  {k:40s} {a['true_ml']:7.1f}  auto {a['auto_pct']:+6.1f}  carve2raw {a['carve2_pct']:+6.1f}  carve0.5raw@0 {b['carve0.5_pct']:+6.1f}  env {a['env_pct']:+6.1f}")
    print("\nper analytic shape, sigma 2 mm and 0 mm: auto signed %, carve1 raw %, carve2 raw %, env %")
    for r in rows:
        if r["kind"] == "analytic" and r["sigma_mm"] in (0.0, 2.0):
            f = lambda k: "nan" if r.get(k) is None else f"{r[k]:+6.1f}"       # noqa: E731
            print(f"{r['key']:22s} s={r['sigma_mm']:g} true {r['true_ml']:8.1f}  auto {f('auto_pct')} (used {r['auto_carve_used']})  carve1 {f('carve1_pct')}  carve2 {f('carve2_pct')}  env {f('env_pct')}  fusedmed {r.get('fused_d_med_mm')}")


if __name__ == "__main__":
    main()
