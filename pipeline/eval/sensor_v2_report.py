"""Real / iphone_v1 / iphone_v2 sensor table with the spread across the 7 real scans.

    python -m eval.sensor_v2_report OUT.md --real real_stats.json --real-plane global_plane_stats.json --v1 sensor_v5_smoke.json depthstats_v5smoke.json
                                    --v2 TUNE_DIR/<variant>.json [--v2-label iphone_v2]

Each row: real median [min, max over scans], then the median over scenes of every sim column, and whether the last sim column's median lies inside the real range.
Edge rows come from the real scans that have food masks (n = 2).  Sim columns: --v1 SENSOR.json PLANE.json, --v2 a lidar_tune_v2 output ({"sensor": [...], "plane": [...]}).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

BAD = ("20261017_201428_scan", "20261017_201507_scan", "20261017_201530_scan")      # mostly confidence 0: dropped from the fit


def _ac(s, l):
    return (s["autocorr_h"][str(l)] + s["autocorr_v"][str(l)]) / 2


def rows():
    R = [("within-frame sigma, MAD (mm)", lambda s: s["sigma_mad_mm"], "%.2f"),
         ("  smooth part (mm)", lambda s: s["sigma_lowfreq_mm"], "%.2f"),
         ("  3 px high-pass part (mm)", lambda s: s["sigma_hp_mm"], "%.3f")]
    R += [("autocorr lag %d (h+v)/2" % l, lambda s, l=l: _ac(s, l), "%.2f") for l in (1, 2, 4, 8)]
    R += [("high-pass autocorr lag %d" % l, lambda s, l=l: (s["hp_autocorr_h"][str(l)] + s["hp_autocorr_v"][str(l)]) / 2, "%.2f") for l in (1, 2)]
    R += [("sigma, incidence %s deg (mm)" % b, lambda s, b=b: s["sigma_vs_incidence_mm"][b][0], "%.2f") for b in ("0-25", "25-45", "45-60", "60-75")]
    R += [("sigma, conf %s (mm)" % c, lambda s, c=c: s["sigma_vs_conf_mm"][c][0], "%.2f") for c in ("1", "2")]
    R += [("share conf %d" % i, lambda s, i=i: s["conf_hist"][i], "%.3f") for i in range(3)]
    R += [("edge ramp: bridged fraction", lambda s: s["bridged_frac_raw"], "%.2f")]
    R += [("edge profile at %s px" % b, lambda s, b=b: s["edge_profile"][b], "%.2f") for b in ("-2", "-1", "0", "1", "3")]
    R += [("edge bleed outside the mask (px)", lambda s: s["bleed_px"], "%.2f"),
          ("edge conf-2 share at -1 px", lambda s: s["edge_conf2_share"]["-1"], "%.2f")]
    return R


PLANE = [("sigma against a global plane (mm)", "sigma_hat_mm"), ("per-frame offset SD (mm)", "res_frame_offset_sd_mm"), ("per-frame tilt (deg, median)", "res_tilt_deg_median")]


def vals(stats, fn):
    out = []
    for s in stats:
        try:
            v = fn(s)
            if v is not None and np.isfinite(v):
                out.append(float(v))
        except (KeyError, TypeError):
            pass
    return out


def norm_keys(s):                 # json round trip makes int keys str; fresh Acc.summary() output has int keys
    return json.loads(json.dumps(s, default=float))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("--real", type=Path, required=True)
    ap.add_argument("--real-plane", type=Path, required=True)
    ap.add_argument("--v1", nargs=2, type=Path, default=None, help="SENSOR.json PLANE.json of the v1 column (omit: column shows nan)")
    ap.add_argument("--v2", type=Path, required=True)
    ap.add_argument("--v1-label", default="iphone_v1 (Blender, n=5)")
    ap.add_argument("--v2-label", default="iphone_v2 (Blender, n=5)")
    a = ap.parse_args()
    real = [r for r in json.loads(a.real.read_text()) if r["scan"] not in BAD]
    v1 = json.loads(a.v1[0].read_text()) if a.v1 else []; v1p = json.loads(a.v1[1].read_text()) if a.v1 else []
    d2 = json.loads(a.v2.read_text()); v2, v2p = d2["sensor"], d2["plane"]
    rp = list(json.loads(a.real_plane.read_text())["real (recomputed)"]["per_scan"].values())
    L = ["| statistic | real median [min, max] (n=7) | %s | %s | v2 inside real range |" % (a.v1_label, a.v2_label), "|---|---|---|---|---|"]
    n_in = n_all = 0

    def line(label, fmt, r, s1, s2):
        nonlocal n_in, n_all
        if not r:
            return
        lo, hi, med = min(r), max(r), float(np.median(r))
        m1 = float(np.median(s1)) if s1 else float("nan"); m2 = float(np.median(s2)) if s2 else float("nan")
        ok = lo <= m2 <= hi
        n_all += 1; n_in += ok
        L.append("| %s | %s [%s, %s] | %s | %s | %s |" % (label, fmt % med, fmt % lo, fmt % hi, fmt % m1, fmt % m2, "yes" if ok else "NO"))

    for label, fn, fmt in rows():
        line(label, fmt, vals(real, fn), vals(v1, fn), vals(v2, fn))
    for label, k in PLANE:
        f = lambda s, k=k: s.get(k)       # noqa: E731
        line(label, "%.2f", vals(rp, f), vals(v1p, f), vals(v2p, f))
    L.append("")
    L.append("%d of %d rows have the iphone_v2 median inside the real min-max over scans." % (n_in, n_all))
    a.out.write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
