"""Summaries of synth_specs.csv (MPM volume conservation, spec vs scene). Local.  python -m eval.errbudget_floor_specs_report CSV"""
import csv
import sys

import numpy as np

rows = list(csv.DictReader(open(sys.argv[1])))
f = lambda r, k: float(r[k]) if r[k] not in ("", "None", "nan") else None      # noqa: E731
for ds in sorted({r["root"] for r in rows}):
    R = [r for r in rows if r["root"] == ds and r["off"] != "True"]
    print(f"\n== {ds}: {len(R)} on-container items in {len({(r['split'], r['scene']) for r in R})} scenes")
    M = [r for r in R if r["mpm"] == "True" and f(r, "vol_change") is not None]
    vc = 100 * np.array([f(r, "vol_change") for r in M])
    print(f"MPM displaced soft items n={len(M)}: vol_change median {np.median(vc):+.3f}% |.| median {np.median(abs(vc)):.3f}% p90 {np.percentile(abs(vc), 90):.3f}% max {abs(vc).max():.2f}%")
    fl = np.array([f(r, "flipped_frac") for r in M]) * 100
    print(f"   flipped face fraction median {np.median(fl):.3f}% p90 {np.percentile(fl, 90):.2f}% max {fl.max():.1f}%; rms disp median {np.median([f(r, 'rms_mm') for r in M]):.2f} mm")
    raw = [(f(r, "volume_ml_raw"), f(r, "volume_spec_ml")) for r in M if f(r, "volume_ml_raw")]
    x = 100 * np.array([b / a - 1 for a, b in raw])
    print(f"   settled-spec vs pre-displacement volume: median {np.median(x):+.3f}% p90|.| {np.percentile(abs(x), 90):.3f}%")
    S = [r for r in R if f(r, "gt_volume_ml") and f(r, "scene_volume_ml") and f(r, "gt_volume_ml") > 1]
    d = 100 * np.array([f(r, "scene_volume_ml") / f(r, "gt_volume_ml") - 1 for r in S])
    print(f"gt.json volume vs closed scene mesh, n={len(S)}: |.| median {np.median(abs(d)):.3f}% p90 {np.percentile(abs(d), 90):.2f}% max {abs(d).max():.1f}%; n>2%: {(abs(d) > 2).sum()}, n>5%: {(abs(d) > 5).sum()}")
    for r, di in zip(S, d):
        if abs(di) > 2:
            print(f"   {r['scene']} id{r['id']} {r['name']} ({r['source']}): spec {f(r, 'gt_volume_ml'):.2f} scene {f(r, 'scene_volume_ml'):.2f} mL = {di:+.1f}%  fit_rms {r['fit_rms_m']}")
    fm = [r for r in S if r["fit_rms_m"] not in ("", "None")]
    if fm:
        e = np.array([f(r, "fit_rms_m") for r in fm]) * 1000
        print(f"mpm_fit_rms (rigid-body proxy fit) n={len(fm)} median {np.median(e) * 1000:.1f} um, max {e.max() * 1000:.1f} um")
