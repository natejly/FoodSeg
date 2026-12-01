"""Name-hedging arms H0..H4 on MF3D (results/food_matching/HEDGE_PREREG.md). CPU only.

    cd pipeline && OMP_NUM_THREADS=4 python -m eval.food_matching_hedge tune [--all32]
    cd pipeline && OMP_NUM_THREADS=4 python -m eval.food_matching_hedge test PICK [--all32]     # TEST once, after the pick is committed
"""
from __future__ import annotations

import argparse
import json
from functools import lru_cache

import numpy as np

from eval import food_matching as fm
from eval.mass_budget import mass_for
from eval.user_hints import e1
from foodscan import matching as M
from foodscan import name_hedge as H
from foodscan import nutrition as N

SIG = fm.ROOT / "results" / "user_hints" / "naming"
ARMS = ("H0",) + H.ARMS


def signals(key):
    for d in ("signals_dev", "signals_heldout"):
        if (SIG / d / f"{key}.json").exists():
            return json.loads((SIG / d / f"{key}.json").read_text())
    raise FileNotFoundError(key)


def names_of(key, stored, all32):
    s = signals(key)
    groups = s["samples"].values() if all32 else [s["samples"]["joint"]]
    out = [x["names"][0] for g in groups for x in g if x.get("names")]
    out += [v[0] for v in s["h0"]["views"] if v]
    return [e1.eff(n.lower().strip()) for n in out + [stored]]


@lru_cache(maxsize=None)
def entry(n):
    """(code, kcal/100 g of the FNDDS top-1, priced kcal/100 g)."""
    top = [] if n == "food" else N.fndds_ranked(n, 1)
    g = N.generic_per100g()["kcal"]
    kp = (N.generic_per100g() if n == "food" else (N.local_per100g(n) or N.generic_per100g()))["kcal"]
    return (top[0]["code"], top[0]["nutr"]["kcal"], kp) if top else (None, g, kp)


def cand(n, vol, rec):
    c, k, kp = entry(n)
    return dict(name=n, code=c, kcal=k, kp=kp, mass=mass_for(n, vol, rec["fp"], rec["hh"])["mass_g"])


def run(split, all32):
    M.set_level("L1")
    rows = []
    for r in fm.records(split):
        nm = names_of(r["key"], e1.eff(r["name_v"]), all32)
        true = str(int(r["fndds"])) if r["fndds"] else None
        kt = fm._k100(true) if true else None
        cV = [cand(n, r["V"], r) for n in nm]               # masses at the GT volume (density endpoint)
        cC = [cand(n, r["carved"], r) for n in nm]          # masses at the stored carved volume (end-to-end)
        oracle_code = entry(e1.eff(r["name_o"]))[0]
        row = dict(key=r["key"], cat=r["cat"].lower(), noise=r["noise"], names=nm, true=true, oracle_code=oracle_code, arms={})
        for a in ARMS:
            if a == "H0":
                hv, hc = dict(cV[-1]), dict(cC[-1])
            else:
                hv, hc = H.hedge(cV, a), H.hedge(cC, a)
            code = str(hc["code"]) if hc["code"] is not None else None
            row["arms"][a] = dict(
                code=code, tie=bool(hc.get("tie")), kape=abs(hc["kcal"] / kt - 1) * 100 if kt else float("nan"),
                dape=abs(hv["mass"] / r["w"] - 1) * 100 if kt else float("nan"), mape=abs(hc["mass"] / r["w"] - 1) * 100,
                eape=abs(hc["mass"] * hc["kp"] / 100 / r["kcal"] - 1) * 100 if r["kcal"] else float("nan"),
                top1=float(code == true) if true and kt else float("nan"),
                oracle_hit=float(code is not None and code == str(oracle_code)), kcal=hc["kcal"])
        rows.append(row)
    return rows


def stat(rows, a, f, noise=False):
    v = np.array([x["arms"][a][f] for x in rows if not (noise and x["noise"])], float)
    v = v[~np.isnan(v)]
    return np.median(v), v.mean(), np.percentile(v, 90)


def tables(rows, title):
    out = [f"### {title} (n={len(rows)}, scored {sum(not np.isnan(x['arms']['H0']['kape']) for x in rows)})\n",
           "| arm | kcal/100 g med / mean / p90 | density APE med / mean / p90 | e2e mass APE med / mean / p90 | e2e kcal APE med / mean / p90 | FNDDS top-1 % | oracle-entry % |",
           "|---|---|---|---|---|---|---|"]
    for a in ARMS:
        f = lambda fld, nz=False: " / ".join(f"{v:.1f}" for v in stat(rows, a, fld, nz))      # noqa: E731
        t1 = 100 * np.nanmean([x["arms"][a]["top1"] for x in rows]); oh = 100 * np.mean([x["arms"][a]["oracle_hit"] for x in rows])
        tie = f" (ties {sum(x['arms'][a]['tie'] for x in rows)})" if a == "H3" else ""
        out.append(f"| {a}{tie} | {f('kape')} | {f('dape', True)} | {f('mape')} | {f('eape')} | {t1:.1f} | {oh:.1f} |")
    return "\n".join(out)


def diffs(rows):
    out = ["| arm | kcal/100 g med | kcal/100 g mean | density med | e2e mass med | e2e mass mean | e2e kcal med | e2e kcal mean |", "|---|---|---|---|---|---|---|---|"]
    res = {}
    for a in ARMS[1:]:
        cells = []
        for fld, st, nz in (("kape", np.nanmedian, 0), ("kape", np.nanmean, 0), ("dape", np.median, 1), ("mape", np.median, 0), ("mape", np.mean, 0),
                            ("eape", np.nanmedian, 0), ("eape", np.nanmean, 0)):
            rs = [x for x in rows if not (nz and x["noise"])]
            rs = [x for x in rs if not np.isnan(x["arms"]["H0"][fld]) and not np.isnan(x["arms"][a][fld])]
            d = fm.boot_diff([x["arms"][a][fld] for x in rs], [x["arms"]["H0"][fld] for x in rs], [x["cat"] for x in rs], st)
            cells.append(f"{d[0]:+.1f} [{d[1]:+.1f}, {d[2]:+.1f}]"); res[(a, fld, st.__name__)] = d
        out.append(f"| {a} | " + " | ".join(cells) + " |")
    return "\n".join(out), res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("split"); ap.add_argument("pick", nargs="?"); ap.add_argument("--all32", action="store_true")
    a = ap.parse_args()
    rows = run(a.split, a.all32)
    (fm.OUT / "hedge_runs").mkdir(exist_ok=True)
    (fm.OUT / "hedge_runs" / f"{a.split}{'_all32' if a.all32 else ''}.json").write_text(json.dumps(rows))
    print(f"# Hedge arms on {a.split.upper()}{' (all 32 samples)' if a.all32 else ''}; candidates {np.mean([len(x['names']) for x in rows]):.1f} per object\n")
    print(tables(rows, "VLM names"))
    print("\nPaired category-bootstrap difference arm - H0 (points; negative APE is better)\n")
    t, res = diffs(rows)
    print(t)
    if a.split == "tune":
        best = None
        for arm in H.ARMS:     # fixed rule: lowest e2e kcal median, <0.5 tie -> lower mean -> simpler
            med, mean = stat(rows, arm, "eape")[:2]
            if best is None or med < best[1] - 0.5 or (abs(med - best[1]) < 0.5 and mean < best[2]):
                best = (arm, med, mean)
        print(f"\nPICK (TUNE rule): {best[0]}  (e2e kcal APE median {best[1]:.1f}, mean {best[2]:.1f})")
    else:
        ok = lambda s: res[(a.pick, "eape", s)]                                            # noqa: E731
        md, mn = ok("nanmedian"), ok("nanmean")
        better = md[2] < 0 or mn[2] < 0
        worse = (md[1] > 0 and md[2] > 0) or (mn[1] > 0 and mn[2] > 0)
        print(f"\nADOPTION {a.pick}: median diff {md[0]:+.2f} [{md[1]:+.2f}, {md[2]:+.2f}]  mean diff {mn[0]:+.2f} [{mn[1]:+.2f}, {mn[2]:+.2f}]  -> improves {better}, significantly worse {worse}, ADOPT {better and not worse}")
    if a.split == "test" or True:
        # oracle reference
        r0 = fm.per_object(fm.records(a.split), "v0", "oracle")
        print("\nOracle-name reference: " + fm.fmt(fm.summary(r0)))


if __name__ == "__main__":
    main()
