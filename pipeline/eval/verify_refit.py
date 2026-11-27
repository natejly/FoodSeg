"""Independent re-fit and robustness analysis of the frac clearance constant (verification, not reusing hull_fit.py).

Reads the committed feature dumps results/error_budget/hull_excess/{mf3d,analytic}.csv and the held-out key list.
  python pipeline/eval/verify_refit.py            (from the repo root)
frac model: est_corrected = est / (1 + min(0.3, delta * fp_mm)),  fp_mm = footprint_cm2 * 0.1 / V_ml  (delta in mm).
Fit: delta minimising mean |log(est_corr / truth)| over a fine grid (LAD in log space), as the shipped fit.
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np

R = Path(__file__).resolve().parents[2] / "results/error_budget"
D = R / "hull_excess"
CAP = 0.3


def rd(p):
    return list(csv.DictReader(open(p)))


def f(x):
    return float(x) if x != "" else np.nan


def grid_fit(fp, est, truth):
    g = np.linspace(0, 3, 3001)
    c = [np.mean(np.abs(np.log(est / (1 + np.clip(d * fp, 0, CAP)) / truth))) for d in g]
    return float(g[int(np.argmin(c))])


def ape(est, truth):
    return 100 * np.abs(est / truth - 1)


def main():
    mf = [r for r in rd(D / "mf3d.csv")]
    an = [r for r in rd(D / "analytic.csv")]
    held = set((R / "ladder/keys_mf3d_heldout.txt").read_text().strip().split(","))
    wt = [r for r in mf if r["watertight"] == "1"]
    print("MF3D rows", len(mf), "watertight", len(wt), "heldout keys file", len(held))
    dev = [r for r in wt if r["key"] not in held]
    ho = [r for r in wt if r["key"] in held]
    print("dev", len(dev), "heldout", len(ho), "csv dev flag==1:", sum(r["dev"] == "1" for r in wt), "csv heldout flag==1:", sum(r["heldout"] == "1" for r in wt))
    cd, ch = {r["category"] for r in dev}, {r["category"] for r in ho}
    print("categories dev/held, overlap:", len(cd), len(ch), len(cd & ch))
    # 1) recompute the shipped fit
    def arr(rows, var="AC"):
        fp = np.array([f(r[f"fd{var}_footprint_cm2"]) * 0.1 / f(r[f"fd{var}_V_ml"]) for r in rows])
        est = np.array([f(r[f"est_d{var}"]) for r in rows])
        tr = np.array([f(r["truth"]) for r in rows])
        return fp, est, tr
    anF = [r for r in an if r["set"] == "F"]
    out = {}
    for var, shipped in (("AC", 1.1891332194976418), ("C", 1.5584741486437295)):
        a, b = arr(dev, var), arr(anF, var)
        fp, est, tr = np.r_[a[0], b[0]], np.r_[a[1], b[1]], np.r_[a[2], b[2]]
        d = grid_fit(fp, est, tr)
        print(f"{var}: pool {len(fp)} (dev {len(a[0])} + F {len(b[0])}) refit delta {d:.4f} vs shipped {shipped:.4f}; MF3D-dev-only delta {grid_fit(*a):.4f}")
        gg = np.linspace(0, 6 * (0.12 / np.median(fp)), 600)  # the shipped fit's own grid, to see whether the 1.189 vs 1.179 gap is only grid resolution
        cc = [np.mean(np.abs(np.log(est / (1 + np.clip(x * fp, 0, CAP)) / tr))) for x in gg]
        print(f"   same coarse grid as hull_fit.py: delta {gg[int(np.argmin(cc))]:.4f}; mean |log| cost at 1.179 vs 1.189: {np.mean(np.abs(np.log(est/(1+np.clip(1.179*fp,0,CAP))/tr))):.5f} / {np.mean(np.abs(np.log(est/(1+np.clip(1.189*fp,0,CAP))/tr))):.5f}")
        out[var] = d
    # check shipped json
    js = json.load(open(R.parent.parent / "pipeline/foodscan/hull_excess_model.json"))
    print("shipped json AC phi", js["AC"]["frac"]["phi"], "C phi", js["C"]["frac"]["phi"])

    # 2) swap: fit on heldout 63 (MF only; and + analytic F), test on dev 62
    fpd, estd, trd = arr(dev)
    fph, esth, trh = arr(ho)
    fpa, esta, tra = arr(anF)
    default_d = np.array([f(r["est_default"]) for r in dev])
    default_h = np.array([f(r["est_default"]) for r in ho])
    print("\nSWAP (AC+frac)")
    for name, (fit_sets) in (("fit heldout63 only", [(fph, esth, trh)]), ("fit heldout63 + analytic F", [(fph, esth, trh), (fpa, esta, tra)])):
        d = grid_fit(*[np.concatenate(x) for x in zip(*fit_sets)])
        e = estd / (1 + np.clip(d * fpd, 0, CAP))
        print(f"  {name}: delta {d:.3f}; test on dev62: default med APE {np.median(ape(default_d, trd)):.2f}  AC raw {np.median(ape(estd, trd)):.2f}  AC+frac {np.median(ape(e, trd)):.2f}  (signed med {np.median(100*(e/trd-1)):+.2f})")
    # shipped delta applied to held-out (should be 3.18) and to dev (in-sample)
    sh = js["AC"]["frac"]["phi"]
    for nm, (fp, es, tr, de) in (("heldout63", (fph, esth, trh, default_h)), ("dev62", (fpd, estd, trd, default_d))):
        e = es / (1 + np.clip(sh * fp, 0, CAP))
        print(f"  shipped delta on {nm}: default {np.median(ape(de, tr)):.2f} AC+frac {np.median(ape(e, tr)):.2f}")

    # 3) 5 random 50/50 splits of the 125 (category-disjoint and item-level), refit on half (+ analytic F, and MF only)
    allfp, allest, alltr = arr(wt)
    alldef = np.array([f(r["est_default"]) for r in wt])
    cats = np.array([r["category"] for r in wt])
    uc = np.unique(cats)
    print("\nRANDOM 50/50 SPLITS of 125 watertight (fit half A, test half B; and swapped), refit incl. analytic F in the pool")
    for mode in ("category-disjoint", "item-level"):
        rows = []
        for seed in range(5):
            rng = np.random.default_rng(1000 + seed)
            if mode == "category-disjoint":
                half = set(rng.permutation(uc)[: len(uc) // 2])
                tr_m = np.array([c in half for c in cats])
            else:
                tr_m = np.zeros(len(wt), bool)
                tr_m[rng.permutation(len(wt))[: len(wt) // 2]] = True
            for fit_m, test_m in ((tr_m, ~tr_m), (~tr_m, tr_m)):
                d = grid_fit(np.r_[allfp[fit_m], fpa], np.r_[allest[fit_m], esta], np.r_[alltr[fit_m], tra])
                e = allest[test_m] / (1 + np.clip(d * allfp[test_m], 0, CAP))
                rows.append((d, test_m.sum(), np.median(ape(alldef[test_m], alltr[test_m])), np.median(ape(e, alltr[test_m]))))
        r = np.array(rows)
        print(f"  {mode}: 10 test halves (5 splits x 2 directions): default med APE mean {r[:,2].mean():.2f} range [{r[:,2].min():.2f},{r[:,2].max():.2f}]; "
              f"AC+frac mean {r[:,3].mean():.2f} range [{r[:,3].min():.2f},{r[:,3].max():.2f}]; delta range [{r[:,0].min():.2f},{r[:,0].max():.2f}]; AC+frac beats default in {(r[:,3]<r[:,2]).sum()}/10")
        for x in r:
            print("     delta %.3f n=%d default %.2f  AC+frac %.2f" % tuple(x))


main()


def sensitivity():
    """Median APE of AC+frac vs the constant delta on MF3D held-out 63 and NV-3D clean 99 (how flat is the claim in delta; where would an oracle choose it)."""
    held = set((R / "ladder/keys_mf3d_heldout.txt").read_text().strip().split(","))
    mf = [r for r in rd(D / "mf3d.csv") if r["watertight"] == "1" and r["key"] in held]
    nv = [r for r in rd(D / "nvc.csv") if True]
    nvc_gt = [r for r in nv]
    print("\nSENSITIVITY to delta (AC+frac; shipped 1.189)")
    for nm, rows in (("MF3D held-out 63", mf), ("NV-3D clean (all rows in nvc.csv)", nvc_gt)):
        fp = np.array([f(r["fdAC_footprint_cm2"]) * 0.1 / f(r["fdAC_V_ml"]) for r in rows])
        est = np.array([f(r["est_dAC"]) for r in rows])
        tr = np.array([f(r["truth"]) for r in rows])
        d0 = np.array([f(r["est_default"]) for r in rows])
        out = []
        for d in (0.0, 0.8, 1.0, 1.19, 1.33, 1.5, 1.6, 1.8, 2.0):
            e = est / (1 + np.clip(d * fp, 0, CAP))
            out.append(f"{d:.2f}:{np.median(ape(e, tr)):.2f}")
        g = np.linspace(0, 3, 301)
        best = min(g, key=lambda d: np.median(ape(est / (1 + np.clip(d * fp, 0, CAP)), tr)))
        print(f"  {nm} n={len(rows)} default med APE {np.median(ape(d0, tr)):.2f}; delta:medAPE  " + "  ".join(out) + f"  | oracle-best delta on this set {best:.2f} -> {np.median(ape(est / (1 + np.clip(best * fp, 0, CAP)), tr)):.2f}")


sensitivity()
