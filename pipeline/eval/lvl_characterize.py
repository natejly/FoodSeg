"""Characterise the support-plane / gravity gate on existing run_meal outputs (read-only; numpy only).

    python -m eval.lvl_characterize LABEL=OUT_DIR:TRUTH_ROOT ...   (OUT_DIR has A/orbit/<key>.json; TRUTH_ROOT has orbit/<key>/gt.json)

Per set: tilt of the fitted plane vs gravity, inlier count, share with gravity fallback, scans within 1 deg of the 2 deg gate, and the
carve sigma / signed volume error of the scans by tilt bin (does the fitted plane or the gravity plane serve the scan better?).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

from eval.noise_report import truth_of


def rows_of(out: Path, truth_root: Path):
    mf = "metafood3d" in str(truth_root) or "mf" in truth_root.name
    R = []
    for f in sorted((out / "A/orbit").glob("*.json")):
        gp = truth_root / "orbit" / f.stem / "gt.json"
        try:
            j = json.loads(f.read_text())
            t = truth_of(json.loads(gp.read_text()), mf)
        except Exception:      # noqa: BLE001
            continue
        res = j.get("result") or {}
        its = [i for i in res.get("items", []) if (i.get("volume_envelope_ml") or 0) > 0]
        if t is None or not its:
            continue
        sup = res.get("support") or {}
        pl, cv = sup.get("plane") or {}, sup.get("carve") or {}
        if pl.get("tilt_deg") is None:
            continue
        R.append(dict(key=f.stem, tilt=pl["tilt_deg"], nin=pl.get("n_inliers"), fb=bool(pl.get("gravity_fallback")), sig=cv.get("sigma_mm"),
                      used=cv.get("used"), err=100 * (sum(i["volume_ml"] for i in its) / t - 1)))
    return R


def main(argv):
    for a in argv:
        lab, rest = a.split("=", 1)
        out, tr = rest.split(":")
        R = rows_of(Path(out), Path(tr))
        if not R:
            print(f"{lab}: no rows")
            continue
        t = np.array([r["tilt"] for r in R])
        fb = np.array([r["fb"] for r in R])
        near = (np.abs(t - 2.0) < 1.0)
        print(f"\n### {lab}: n={len(R)}  tilt deg p10/p50/p90/max {np.percentile(t, 10):.2f}/{np.median(t):.2f}/{np.percentile(t, 90):.2f}/{t.max():.2f}  "
              f"fallback {fb.sum()} ({100 * fb.mean():.1f} %)  within 1 deg of gate {near.sum()}  inliers med {np.median([r['nin'] or 0 for r in R]):.0f}")
        print("| tilt bin deg | n | fallback | carve sigma mm med | carve used | med APE | signed med |")
        print("|---|---|---|---|---|---|---|")
        for lo, hi in [(0, 0.5), (0.5, 1), (1, 1.5), (1.5, 2), (2, 2.5), (2.5, 3), (3, 5), (5, 99)]:
            s = [r for r in R if lo <= r["tilt"] < hi]
            if not s:
                continue
            sg = [r["sig"] for r in s if r["sig"] is not None]
            e = np.array([r["err"] for r in s])
            print(f"| {lo}-{hi} | {len(s)} | {sum(r['fb'] for r in s)} | {np.median(sg) if sg else float('nan'):.2f} | {sum(bool(r['used']) for r in s)} | "
                  f"{np.median(np.abs(e)):.2f} | {np.median(e):+.2f} |")


if __name__ == "__main__":
    main(sys.argv[1:])
