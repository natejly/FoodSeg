"""Real vs simulated depth fidelity table from realdiag.json and sim/simdiag_*.json (writes results/error_budget/real/fidelity.md)."""
import json
from pathlib import Path

import numpy as np

R = Path(__file__).resolve().parents[2] / "results/error_budget/real"
rows = [("sigma_hat (pipeline, per-ray MAD about 0) mm", lambda r: r["sigma_hat_mm"]),
        ("table residual median (signed offset) mm", lambda r: r["table_resid"]["median_mm"]),
        ("table residual std mm", lambda r: r["table_resid"]["std_mm"]),
        ("excess kurtosis of residual", lambda r: r["table_resid"]["excess_kurtosis"]),
        ("fraction beyond 3 MAD-sigma (Gauss 0.0027)", lambda r: r["table_resid"]["frac_beyond_3_mad_sigma"]),
        ("per-view offset std across views mm", lambda r: r["per_view"]["offset_mm_std_across_views"]),
        ("within-view residual std mm (median over views)", lambda r: r["per_view"]["within_view_std_mm_median"]),
        ("conf==2 fraction", lambda r: r["conf_frac"]["2"]),
        ("valid fraction (conf 2, < 0.8 m)", lambda r: r["valid_frac_conf2_<0.8m"]),
        ("flying pixels (> 2 cm from all 4-neighbours) / valid", lambda r: r["flying_pixel_frac_of_valid"]),
        ("pixels next to a > 1 cm depth step / valid", lambda r: r["edge_band_frac_of_valid"]),
        ("plane tilt vs gravity deg", lambda r: r["plane"]["tilt_deg"]),
        ("views used (stride 2)", lambda r: r["n_views"])]
real = {r["scan"]: r for r in json.load(open(R / "realdiag.json"))}
sims = {t: [r for r in json.load(open(R / f"sim/simdiag_{t}.json")) if "error" not in r] for t in ("e2e", "s2", "ipad")}
cols = ["real 212836 (plate)", "real 213105 (towel)", "real 20261002 (box)"] + [f"sim {t} (median, p10-p90, n={len(v)})" for t, v in sims.items()]
out = ["| metric | " + " | ".join(cols) + " |", "|" + "---|" * (len(cols) + 1)]
for name, f in rows:
    cells = [f"{f(real[s]):.4g}" for s in ("20261017_212836_scan", "20261017_213105_scan", "20261002_210342_scan")]
    for t, v in sims.items():
        x = np.array([f(r) for r in v], float)
        cells.append(f"{np.median(x):.4g} ({np.percentile(x, 10):.3g}-{np.percentile(x, 90):.3g})")
    out.append(f"| {name} | " + " | ".join(cells) + " |")
(R / "fidelity.md").write_text("\n".join(out) + "\n")
print("\n".join(out))
