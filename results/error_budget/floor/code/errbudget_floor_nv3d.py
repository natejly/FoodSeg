"""Floor audit B (NV-3D): density-table conditioning of the mass-derived GT (local, stdlib+numpy).

    cd pipeline && python -m eval.errbudget_floor_nv3d OUTDIR
Reads results/nv3d/e2e/per_object.csv; writes OUTDIR/density_audit.json and prints the tables used in the part report.
"""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

from foodscan.density_table import lookup, material_lookup
from synth.density import DENSITY, _norm, density_for

ROOT = Path(__file__).resolve().parents[2]


def main() -> None:
    out_dir = Path(sys.argv[1])
    rows = list(csv.DictReader(open(ROOT / "results/nv3d/e2e/per_object.csv")))
    aud = []
    for r in rows:
        nm = r["category"].replace("-", " ")
        c = _norm(nm)
        hit = "exact" if c in DENSITY else "substr" if [k for k in DENSITY if k in c or c in k] else "default"
        try:
            m = material_lookup(nm)[0]
        except Exception:                                 # noqa: BLE001
            m = None
        aud.append(dict(key=r["key"], cat=r["category"], type=r["type"], truth_src=r["truth_src"], truth_ml=float(r["truth_ml"]),
                        mass_g=float(r["mass_g"]), rho_synth=density_for(nm), hit=hit, rho_bulk=lookup(nm)[0], rho_mat=m,
                        ape=None, signed=None))
    out_dir.mkdir(parents=True, exist_ok=True)
    A = {a["key"]: a for a in aud}
    cl = [r for r in rows if r["truth_src"] == "mesh"]
    t = np.array([float(r["truth_ml"]) for r in cl])
    e = np.array([float(r["auto/orbit"]) for r in cl])
    s = 100 * (e / t - 1)
    for r, si in zip(cl, s):
        A[r["key"]]["signed"], A[r["key"]]["ape"] = float(si), float(abs(si))
    json.dump(aud, open(out_dir / "density_audit.json", "w"), indent=0)
    print("density hit:", Counter(a["hit"] for a in aud))
    rs = np.array([a["rho_synth"] for a in aud])
    print("rho_synth percentiles 0/10/50/90/100", np.percentile(rs, [0, 10, 50, 90, 100]))
    for lab, k in (("bulk", "rho_bulk"), ("material", "rho_mat")):
        x = np.array([a[k] if a[k] else np.nan for a in aud])
        d = np.abs(x / rs - 1) * 100
        print(f"{lab}: pipeline/synth median {np.nanmedian(x / rs):.3f}, median |dev| {np.nanmedian(d):.1f}%, p90 {np.nanpercentile(d, 90):.1f}%, sd(log) {100 * np.nanstd(np.log(x / rs)):.1f}%")
    for h in ("exact", "substr", "default"):
        sub = [a for a in aud if a["hit"] == h]
        if sub:
            print(h, len(sub), "median |material/synth-1| %", round(100 * float(np.median([abs(a['rho_mat'] / a['rho_synth'] - 1) for a in sub if a['rho_mat']])), 1),
                  "bulk", round(100 * float(np.median([abs(a['rho_bulk'] / a['rho_synth'] - 1) for a in sub])), 1))
    print("closed meshes n=%d  median APE %.2f signed %+.2f" % (len(t), np.median(abs(s)), np.median(s)))
    q = np.quantile(t, [0, 1 / 3, 2 / 3, 1])
    for i in range(3):
        m = (t >= q[i]) & (t <= q[i + 1])
        print(f"  vol {q[i]:.0f}-{q[i + 1]:.0f} mL n={m.sum()} med APE {np.median(abs(s[m])):.2f} signed {np.median(s[m]):+.2f}")
    print("  signed %% per decade of volume: %.2f" % np.polyfit(np.log10(t), s, 1)[0])
    f = np.array([A[r["key"]]["rho_synth"] / A[r["key"]]["rho_mat"] for r in cl])
    print("rho_synth/rho_material quantiles 5/25/50/75/95", np.percentile(f, [5, 25, 50, 75, 95]).round(3))
    o = np.argsort(np.log10(t))
    x, y = np.log10(t)[o], s[o]
    k = np.convolve(y, np.ones(15) / 15, mode="same")
    old = np.interp(np.log10(t), x[7:-7], k[7:-7])
    new = np.interp(np.log10(t * f), x[7:-7], k[7:-7])
    print("if every mesh were resized to mass/rho_material: |smoothed bias shift| median %.2f pts p90 %.2f; median APE %.2f -> %.2f"
          % (np.median(abs(new - old)), np.percentile(abs(new - old), 90), np.median(abs(s)), np.median(abs(s - old + new))))
    print("linear size change implied by rho_synth->rho_material: median %.1f%% p90 %.1f%%"
          % (100 * np.median(abs(f ** (1 / 3) - 1)), 100 * np.percentile(abs(f ** (1 / 3) - 1), 90)))


if __name__ == "__main__":
    main()
