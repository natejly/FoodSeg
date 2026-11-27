"""Per-source medians of the depthstats JSONs.  python -m eval.errbudget_floor_depthstats_report FLOORDIR"""
import json
import sys
from pathlib import Path

import numpy as np

D = Path(sys.argv[1])
src = {"real iPad": "depthstats_real.json", "MF3D sim": "depthstats_mf3d.json", "NV-3D sim": "depthstats_nv3d.json", "synth v3": "depthstats_synth_v3.json", "synth v4": "depthstats_synth_v4.json"}
keys = ["sigma_hat_mm", "res_sigma_mad_mm", "res_std_mm", "res_excess_kurtosis", "res_p999_mm", "res_lag1_autocorr", "res_frame_offset_sd_mm", "res_frame_offset_median_mm",
        "res_tilt_deg_median", "missing_frac", "masked_frac_minconf2", "jump_per_1000px", "bridged_frac", "flying_per_1000px", "step_mm"]
tab = {}
for lab, fn in src.items():
    p = D / fn
    if not p.exists():
        continue
    rows = [r for r in json.loads(p.read_text()) if "error" not in r and r.get("sigma_hat_mm") is not None]
    nerr = len(json.loads(p.read_text())) - len(rows)
    tab[lab] = (rows, nerr)
print("| metric | " + " | ".join(f"{l} (n={len(r)})" for l, (r, e) in tab.items()) + " |")
print("|---|" + "---|" * len(tab))
for k in keys:
    cells = []
    for lab, (rows, _) in tab.items():
        x = np.array([r[k] for r in rows if r.get(k) is not None], float)
        cells.append(f"{np.median(x):.3g} [{np.percentile(x, 10):.3g}, {np.percentile(x, 90):.3g}]" if len(x) else "-")
    print(f"| {k} | " + " | ".join(cells) + " |")
print("conf_hist (frac conf 0/1/2), median over scans:")
for lab, (rows, _) in tab.items():
    h = np.median(np.array([r["conf_hist"] for r in rows]), 0)
    print(f"  {lab}: {h.round(4).tolist()}   depth_size {rows[0]['depth_size']}  device {rows[0].get('device')}")
print("errors / unusable scans:", {l: e for l, (r, e) in tab.items()})
real = tab.get("real iPad")
if real:
    print("\nreal per scan:")
    for r in real[0]:
        print(f"  {r['scan']}: sigma_hat {r['sigma_hat_mm']:.2f}  frame-offset SD {r['res_frame_offset_sd_mm']:.2f} mm  tilt {r['res_tilt_deg_median']:.2f} deg  lag1 {r['res_lag1_autocorr']:.2f} bridged {r['bridged_frac']:.2f} step {r['step_mm']:.1f} mm")
