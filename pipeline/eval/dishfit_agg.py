"""Aggregate the step-1 diagnosis (eval.dishfit_diag rows + stock / oracle run JSONs) into the tables of docs/DISH_SURFACE.md.

    python -m eval.dishfit_agg --diag DIAG.json [--diag2 ...] --runs ROOT --masks gt --rung B --gtinfo gtinfo.json --scenes LIST --out OUT.md [--boot 5000]

Every statistic is a median (or a stated mean / correlation) with a scene-clustered bootstrap CI (seed 0); paired deltas are medians of the same units, scene-clustered.
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from eval import volseg_score as VS


def ci(x_by_scene: dict, scenes: list, B: int, fn=np.median):
    return VS.boot_stat({s: np.asarray(v, float) for s, v in x_by_scene.items()}, [s for s in scenes if s in x_by_scene], B, fn=fn)


def rows_of(diag: list[dict]):
    out = []
    for sc in diag:
        if "error" in sc:
            continue
        for r in sc["rows"]:
            if r.get("gt_ml") and r.get("est_ml") is not None:
                out.append({**r, "scene": sc["scene"], "set": sc["set"], "container": sc["frame"]["gt_container"]["kind"], "stock": sc["stock"], "cover": sc["cover"], "frame": sc["frame"]})
    return out


def by_scene(rows, key):
    d = defaultdict(list)
    for r in rows:
        d[r["scene"]].append(key(r))
    return d


def fmt(t, d=1):
    return VS.fmt(t, d)


def frame_table(diag, scenes, B, L):
    ok = [s for s in diag if "error" not in s]
    L.append("\n### Frame: up direction, table plane height, and the plane that was used (per scene, median [CI])\n")
    L.append("| quantity | value |\n|---|---|")
    for name, fn in (("true up vs the frame's gravity axis (ARKit +Y), deg", lambda s: s["frame"]["grav_err_deg"]),
                     ("fitted plane normal vs true up, deg (the plane run_meal used, after the 2 deg gate)", lambda s: s["frame"]["tilt_deg"]),
                     ("fitted plane normal vs true up, deg (same fit, gate disabled)", lambda s: s["frame"]["tilt_ungated_deg"]),
                     ("fit vs gravity disagreement, deg", lambda s: s["frame"]["fit_vs_grav_deg"] or 0.0),
                     ("|height of the used plane - true table| at the dish centre, mm", lambda s: abs(s["frame"]["dz_centre_mm"])),
                     ("|same, gate disabled|, mm", lambda s: abs(s["frame"]["dz_centre_ungated_mm"])),
                     ("signed (used - true), mm", lambda s: s["frame"]["dz_centre_mm"]),
                     ("registration residual (fused cloud vs GT, median NN distance), mm", lambda s: s["frame"]["reg_resid_mm"])):
        d = {s["scene"]: [fn(s)] for s in ok}
        L.append(f"| {name} | {fmt(ci(d, [s['scene'] for s in ok], B))} (n={len(d)}) |")
    fb = np.mean([s["frame"]["gravity_fallback"] for s in ok])
    L.append(f"| scenes where the gravity fallback fires | {100 * fb:.0f} % ({int(round(fb * len(ok)))} of {len(ok)}) |")


def support_tables(rows, scenes, B, L):
    L.append("\n### Support surface vs the true inner dish under each item's footprint (mm, est - true; positive = support too high)\n")
    L.append("| stratum | n items | signed mean | mean abs | p90 abs | dV_dish (mL, signed) | dV_dish / GT volume (%, signed median) | dV_dish / GT (%, abs median) |\n|---|---|---|---|---|---|---|---|")
    strata = [("all", lambda r: True), ("plate", lambda r: r["container"] == "plate"), ("bowl", lambda r: r["container"] != "plate"),
              ("bowl, stock revolution model", lambda r: r["container"] != "plate" and r["stock"]["model"] == "revolution"),
              ("bowl, stock declined (band fit / fallback)", lambda r: r["container"] != "plate" and r["stock"]["model"] != "revolution"),
              ("item footprint on base (>= 80 % GT base zone)", lambda r: r["zone_base"] >= 0.8), ("footprint touches wall (> 20 %)", lambda r: r["zone_wall"] > 0.2),
              ("footprint touches rim (> 5 %)", lambda r: r["zone_rim"] > 0.05),
              ("dish cover < 30 % (dish mostly visible)", lambda r: r["cover"] is not None and r["cover"] < 0.3),
              ("dish cover 30-60 %", lambda r: r["cover"] is not None and 0.3 <= r["cover"] < 0.6), ("dish cover >= 60 %", lambda r: r["cover"] is not None and r["cover"] >= 0.6)]
    for name, flt in strata:
        rr = [r for r in rows if flt(r)]
        if not rr:
            continue
        sc = sorted({r["scene"] for r in rr})
        g = lambda key: ci(by_scene(rr, key), sc, B)                       # noqa: E731
        L.append(f"| {name} | {len(rr)} | {fmt(g(lambda r: r['err_mean_mm']))} | {fmt(g(lambda r: r['err_abs_mm']))} | {fmt(g(lambda r: r['err_p90_mm']))} | {fmt(g(lambda r: r['dV_dish_ml']))} | "
                 f"{fmt(g(lambda r: 100 * r['dV_dish_ml'] / r['gt_ml']))} | {fmt(g(lambda r: abs(100 * r['dV_dish_ml'] / r['gt_ml'])))} |")


def explained(rows, scenes, B, L, title="all items"):
    """How much of the item volume error the support height error explains."""
    E = np.array([r["est_ml"] - r["gt_ml"] for r in rows])
    D = np.array([r["dV_dish_ml"] for r in rows])
    V = np.array([r["gt_ml"] for r in rows])
    sc = np.array([r["scene"] for r in rows])
    ape0 = np.abs(E) / V * 100
    ape1 = np.abs(E - D) / V * 100                      # APE if the support error alone were removed (analytic: footprint x mean support error)
    u = sorted(set(sc))
    A0 = {s: ape0[sc == s] for s in u}
    A1 = {s: ape1[sc == s] for s in u}
    d = VS.paired(A1, A0, u, B)
    r_p = float(np.corrcoef(E, D)[0, 1]) if len(E) > 2 else float("nan")
    slope = float(np.polyfit(D, E, 1)[0]) if len(E) > 2 else float("nan")
    r2 = 1 - np.var(E - D) / np.var(E) if np.var(E) > 0 else float("nan")
    L.append(f"| {title} | {len(rows)} | {fmt(VS.boot_stat(A0, u, B))} | {fmt(VS.boot_stat(A1, u, B))} | {fmt(d)} | {r_p:.2f} | {slope:.2f} | {r2:.2f} | {100 * np.sum(np.abs(D)) / np.sum(np.abs(E)):.0f} |")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--diag", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--title", default="")
    a = ap.parse_args(argv)
    diag = json.loads(a.diag.read_text())
    rows = rows_of(diag)
    scenes = sorted({s["scene"] for s in diag if "error" not in s})
    B = a.boot
    L = [f"# {a.title or 'dish diagnosis'}\n", f"{len(scenes)} scenes with rows, {len(rows)} items; errors: {[(s['scene'], s['error'][:80]) for s in diag if 'error' in s]}\n"]
    frame_table(diag, scenes, B, L)
    support_tables(rows, scenes, B, L)
    L.append("\n### Share of the item volume error that the support height error explains (analytic: dV = -footprint x mean support error)\n")
    L.append("| items | n | APE as run | APE with the support error removed analytically | paired change | corr(E, dV) | slope of E on dV | 1 - Var(E - dV)/Var(E) | sum abs dV / sum abs E (%) |\n|---|---|---|---|---|---|---|---|---|")
    explained(rows, scenes, B, L)
    for name, flt in (("plate", lambda r: r["container"] == "plate"), ("bowl", lambda r: r["container"] != "plate")):
        rr = [r for r in rows if flt(r)]
        if len(rr) > 3:
            explained(rr, scenes, B, L, name)
    a.out.write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
