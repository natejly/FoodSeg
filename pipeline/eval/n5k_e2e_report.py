"""Tables for results/n5k_e2e/RESULTS.md from score_*.json (eval.n5k_e2e score).  python -m eval.n5k_e2e_report SCORE.json [BASE_ARM_PAIRS...]"""
import json
import sys

import numpy as np

from eval.n5k_e2e import boot

S = json.load(open(sys.argv[1]))
R, A = S["rows"], S["summary"]["arms"]
ids = [d for d in R if "gt_kcal" in R[d]]
print(f"n dishes {S['summary']['n_dishes']}, excluded {S['summary']['excluded']}")
print("| arm | n | kcal APE med [CI] | kcal APE mean [CI] | kcal MAE/mean % | mass APE med | mass APE mean | mass MAE/mean % | bias kcal % | <=10% | <=20% | failed | O-mass kcal med | O-kcalg kcal med |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for k, o in A.items():
    c, m = o["kcal"], o["mass"]
    print(f"| {k} | {o['n_dishes']} | {c['median_ape']:.1f} [{o['kcal_ci_median'][0]:.1f}, {o['kcal_ci_median'][1]:.1f}] | {c['mean_ape']:.1f} [{o['kcal_ci_mean'][0]:.1f}, {o['kcal_ci_mean'][1]:.1f}] | {c['mae_pct_mean']:.1f} | "
          f"{m['median_ape']:.1f} | {m['mean_ape']:.1f} | {m['mae_pct_mean']:.1f} | {c['bias_pct']:+.1f} | {c['within10']:.0f} | {c['within20']:.0f} | {o['n_failed']} | {o['O_mass_kcal']['median_ape']:.1f} | {o['O_kcalg_kcal']['median_ape']:.1f} |")


def ape(k, d):
    return 100 * abs(R[d][k]["kcal"] - R[d]["gt_kcal"]) / R[d]["gt_kcal"]


print("\npaired differences in kcal APE (a minus b), dish bootstrap")
pairs = [p.split(":") for p in sys.argv[2:]]
for a, b in pairs:
    di = [d for d in ids if a in R[d] and b in R[d] and R[d][a]["n"] is not None]
    if a.startswith("B") and a[:2] in ("B1", "B2") or b[:2] in ("B1", "B2"):
        di = [d for d in di if R[d].get("B1_v1", {}).get("n", 0) is not None and d in set(ids)]
    x, y = np.array([ape(a, d) for d in di]), np.array([ape(b, d) for d in di])
    print(f"{a} - {b}: n={len(di)} mean {np.mean(x - y):+.1f} {boot(x, y)}  median-of-APE diff {np.median(x) - np.median(y):+.1f} {boot(x, y, f=np.median)}")
