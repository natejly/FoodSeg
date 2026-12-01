"""Score n5k_mass.py output (results/n5k_e2e/MASS_PREREG.md).
    python -m eval.n5k_mass_report tune N5K RES.json OUT.json     # table of every arm / M2 config + the pre-registered pick
    python -m eval.n5k_mass_report test N5K RES.json OUT.json PICK_SUFFIX  # M0 vs pick with paired bootstraps (PICK = arm key, e.g. M3_300_0.6_1)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

from eval.n5k_e2e import boot
from eval.nutrition5k import read_metadata


def arm_stats(res, meta, key):
    ids = sorted(res)
    gm = np.array([meta[d]["mass"] for d in ids]); gk = np.array([meta[d]["kcal"] for d in ids])
    r = [res[d][key] for d in ids]
    m = np.array([x["mass"] for x in r]); k = np.array([x["kcal"] for x in r])
    kg = np.where(m > 0, k / np.maximum(m, 1e-9), 0.0)
    ape_k, ape_m = 100 * np.abs(k - gk) / gk, 100 * np.abs(m - gm) / gm
    o_mass = 100 * np.abs(gm * kg - gk) / gk                    # true mass x the arm's kcal/g
    o_kg = 100 * np.abs(m * gk / gm - gk) / gk                  # arm mass x true kcal/g
    items = np.array([x["items"] for x in r]); zero = np.array([x["zero"] for x in r]); un = np.array([x["unnamed"] for x in r])
    return {"ids": ids, "ape_k": ape_k, "ape_m": ape_m, "o_mass": o_mass, "o_kg": o_kg, "s": {
        "n": len(ids), "kcal_med": float(np.median(ape_k)), "kcal_mean": float(ape_k.mean()), "kcal_w10": float(100 * (ape_k <= 10).mean()),
        "kcal_mae_pct": float(100 * np.abs(k - gk).mean() / gk.mean()), "mass_med": float(np.median(ape_m)), "mass_mean": float(ape_m.mean()),
        "mass_mae_pct": float(100 * np.abs(m - gm).mean() / gm.mean()), "mass_bias": float(100 * (m.sum() / gm.sum() - 1)),
        "mass_w10": float(100 * (ape_m <= 10).mean()), "o_mass_med": float(np.median(o_mass)), "o_kcalg_med": float(np.median(o_kg)),
        "items": float(items.mean()), "zero_total": int(zero.sum()), "unnamed_mass_pct": float(100 * un.sum() / max(m.sum(), 1e-9)),
        "failed": int((m <= 0).sum())}}


def fmt(k, s):
    return (f"{k:16s} kcal med {s['kcal_med']:5.1f} mean {s['kcal_mean']:5.1f} w10 {s['kcal_w10']:4.0f} | mass med {s['mass_med']:5.1f} mean {s['mass_mean']:5.1f} "
            f"bias {s['mass_bias']:+5.1f} | O_mass {s['o_mass_med']:5.1f} O_kcalg {s['o_kcalg_med']:5.1f} | items {s['items']:4.1f} zero {s['zero_total']:3d} unn {s['unnamed_mass_pct']:4.1f}% fail {s['failed']}")


def paired(a, b, key):
    d = a[key] - b[key]
    return {"mean": float(d.mean()), "mean_ci": boot(a[key], b[key]), "median": float(np.median(a[key]) - np.median(b[key])),
            "median_ci": boot(a[key], b[key], f=np.median)}


def main():
    mode, root, resf, outf = sys.argv[1:5]
    meta = read_metadata(Path(root))
    res = json.loads(Path(resf).read_text())
    keys = list(next(iter(res.values())))
    if mode == "tune":
        st = {k: arm_stats(res, meta, k) for k in keys}
        for k in keys:
            print(fmt(k, st[k]["s"]))
        m2 = [k for k in keys if k.startswith("M2_")]
        best = min(m2, key=lambda k: (st[k]["s"]["kcal_med"], m2.index(k)))        # key order = closest to B0 first
        suf = best[3:]
        cand = ["M1", f"M2_{suf}", f"M3_{suf}", "M4", f"M5_{suf}"]
        pick = min(cand, key=lambda k: st[k]["s"]["kcal_med"])
        gain = st["M0"]["s"]["kcal_med"] - st[pick]["s"]["kcal_med"]
        out = {"m2_best": best, "candidates": {k: st[k]["s"] for k in cand}, "M0": st["M0"]["s"], "pick": pick if gain >= 2 else None, "gain_over_M0": gain,
               "all": {k: st[k]["s"] for k in keys}, "paired_vs_M0": {k: {"kcal": paired(st[k], st["M0"], "ape_k"), "mass": paired(st[k], st["M0"], "ape_m")} for k in cand}}
        print("M2 best", best, "| candidates", {k: round(st[k]["s"]["kcal_med"], 1) for k in cand}, "| M0", round(st["M0"]["s"]["kcal_med"], 1), "| pick", out["pick"], f"(gain {gain:.1f})")
    else:
        pick = sys.argv[5]
        a, b = arm_stats(res, meta, pick), arm_stats(res, meta, "M0")
        out = {"M0": b["s"], pick: a["s"], "kcal": paired(a, b, "ape_k"), "mass": paired(a, b, "ape_m"), "kcal_oracle_kcalg": paired({"x": a["o_kg"]}, {"x": b["o_kg"]}, "x"),
               "kcal_ci_median_M0": boot(b["ape_k"], f=np.median), f"kcal_ci_median_{pick}": boot(a["ape_k"], f=np.median)}
        print(fmt("M0", b["s"])); print(fmt(pick, a["s"])); print(json.dumps({k: out[k] for k in ("kcal", "mass")}, indent=1))
    Path(outf).write_text(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
