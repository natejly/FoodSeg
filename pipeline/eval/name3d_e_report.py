"""Arm E: isolated-item splat renders instead of camera-frame crops, paired on the same DEV GT items (docs/NAME_3D.md section 4).  CPU.

    python -m eval.name3d_e_report --raw score_dev.json --e score_E.json --out OUT

--raw = the DEV score file of the camera-frame arms (records per model / arm, GT condition); --e = the score file of the same recipes run on the render crops (eval.name3d_score on the
E_grid names, GT condition).  For every model and arm present in both: price / exact of both, the paired difference E - raw (scene-clustered bootstrap 95 % CI, 2000 draws, seed 0) and the
McNemar counts.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from eval.name3d_score import Boot, mcnemar


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, required=True)
    ap.add_argument("--e", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--arms", default="c4.T0.Cj,n5.T0.Cj,c4.T1.Cj,c4.T0.Oj,n5.T0.Oj,C2.R.k5.K10.T0,C2.U.k5.K10.T0,C2.R.k5.K30.T0")
    a = ap.parse_args(argv)
    R = json.loads(a.raw.read_text())["records"]["gt"]
    E = json.loads(a.e.read_text())["records"]["gt"]
    L = ["# Arm E: isolated-item splat renders (Iitem, 3 captured viewpoints + canonical view) vs camera-frame crops, same DEV GT items, same recipe", "",
         "| model | arm | camera crops price / exact | splat renders price / exact | d price (E - raw) [CI] | b/c | d exact [CI] |", "|---|---|---|---|---|---|---|"]
    out = {}
    for m in E:
        if m not in R:
            continue
        for arm in a.arms.split(","):
            if arm not in E[m] or arm not in R[m]:
                continue
            ke = [(r[0], r[1]) for r in E[m][arm]]
            kr = {(r[0], r[1]): r for r in R[m][arm]}
            items = [k for k in ke if k in kr]
            bt = Boot([k[0] for k in items], 2000)
            e = {(r[0], r[1]): r for r in E[m][arm]}
            pe = np.array([e[k][6] for k in items], float)
            pr = np.array([kr[k][6] for k in items], float)
            xe = np.array([e[k][4] for k in items], float)
            xr = np.array([kr[k][4] for k in items], float)
            d, dx, mc = bt.ci(pe - pr), bt.ci(xe - xr), mcnemar(pe, pr)
            f = lambda t: f"{t[0] * 100:+.1f} [{t[1] * 100:+.1f}, {t[2] * 100:+.1f}]"
            L.append(f"| {m} | `{arm}` | {pr.mean() * 100:.1f} / {xr.mean() * 100:.1f} | {pe.mean() * 100:.1f} / {xe.mean() * 100:.1f} | {f(d)} | {mc['b']}/{mc['c']} | {f(dx)} |")
            out[f"{m}|{arm}"] = {"raw": [float(pr.mean()), float(xr.mean())], "E": [float(pe.mean()), float(xe.mean())], "d_price": d, "d_exact": dx, "mc": mc, "n": len(items)}
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "E_vs_raw.md").write_text("\n".join(L) + "\n")
    (a.out / "E_vs_raw.json").write_text(json.dumps(out, indent=1, default=float))
    print("\n".join(L))


if __name__ == "__main__":
    main()
