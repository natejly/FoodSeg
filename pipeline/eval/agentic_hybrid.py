"""Offline decoupled hybrid (results/agentic_food/HYBRID_PREREG.md): P0 mass x GPT-pick kcal/g. Stored answers only, no API.
    cd pipeline && python -m eval.agentic_hybrid tune|test [--model M]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eval import agentic_food as af                       # noqa: E402
from eval import food_matching as fm                      # noqa: E402
from eval.mass_budget import mass_for                     # noqa: E402
from eval.user_hints import e1                            # noqa: E402
from foodscan import nutrition as N                       # noqa: E402

MODELS = ["gpt-6.1-terra", "gpt-6.2-sol"]                 # terra first: ties go to terra
GRID = [0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1.01]


def gpt_k100(ans, cj):
    """kcal/100 g of GPT's pick (composite: fraction-weighted, as agentic_food.price), or None."""
    if not ans:
        return None
    fn = {x["id"]: x for x in cj["fn"]}
    if ans["is_composite"] and ans["components"]:
        s = sum(max(c["mass_fraction"], 0) for c in ans["components"]) or 1.0
        ks = [(max(c["mass_fraction"], 0) / s, fn[c["fndds_id"]]["kcal100"]) for c in ans["components"] if c["fndds_id"] in fn]
        w = sum(x for x, _ in ks)
        if w > 0.5:
            return sum(x * k for x, k in ks) / w
    return fn[ans["fndds_id"]]["kcal100"] if ans["fndds_id"] in fn else None


def agrees(rec, ans):
    n0 = e1.eff(rec["name_v"])
    return n0 == "food" or bool(e1.toks(n0) & e1.toks(ans["name"]))


def rows(split, model):
    tag = f"v2_{model}_{split}_medium"
    r2 = json.loads((af.RUNS / f"{tag}_s2.json").read_text())
    cj = json.loads((af.RUNS / f"{tag}_cands.json").read_text())
    out = {}
    for rec in fm.records(split):
        k = rec["key"]
        x = r2.get(k)
        try:
            ans = json.loads(x["text"]) if x and x.get("text") else None
        except Exception:                                  # noqa: BLE001
            ans = None
        n0 = e1.eff(rec["name_v"])
        m = mass_for(n0, rec["carved"], rec["fp"], rec["hh"])["mass_g"]
        p0 = (N.generic_per100g() if n0 == "food" else (N.local_per100g(n0) or N.generic_per100g()))["kcal"]
        g = gpt_k100(ans, cj[k]["cands"]) if k in cj else None
        tgt = N.fndds_by_code(int(rec["fndds"])) if rec["fndds"] else None
        out[k] = dict(rec=rec, m=m, p0=p0, g=g, conf=(ans or {}).get("confidence", 0.0), agree=agrees(rec, ans) if ans else False,
                      tgt=tgt["kcal"] if tgt else None, cat=rec["cat"].lower())
    return out


def arm_k100(R, arm, T=None):
    v = {}
    for k, r in R.items():
        if arm == "P0":
            v[k] = r["p0"]
        elif arm == "HY":
            v[k] = r["g"] if r["g"] is not None else r["p0"]
        elif arm == "HYG":
            use = r["g"] is not None and (r["agree"] or r["conf"] >= T)
            v[k] = r["g"] if use else r["p0"]
        else:                                                # ORACLE
            v[k] = r["tgt"] if r["tgt"] is not None else r["p0"]
    return v


def apes(R, k100):
    ks = sorted(R)
    return dict(kcal=np.array([100 * abs(R[k]["m"] * k100[k] / 100 / R[k]["rec"]["kcal"] - 1) for k in ks]),
                k100=np.array([100 * abs(k100[k] / R[k]["tgt"] - 1) if R[k]["tgt"] else np.nan for k in ks]),
                mass=np.array([100 * abs(R[k]["m"] / R[k]["rec"]["w"] - 1) for k in ks]))


def score(a):
    return float((np.median(a) + np.mean(a)) / 2)


p90 = lambda v: np.percentile(v, 90)                      # noqa: E731


def table(R, arms):
    ks = sorted(R)
    cats = [R[k]["cat"] for k in ks]
    base = apes(R, arm_k100(R, "P0"))
    f = lambda v: f"{np.nanmedian(v):.1f} / {np.nanmean(v):.1f} / {np.nanpercentile(v, 90):.1f}"   # noqa: E731
    L = ["| arm | n GPT kcal/g used | kcal/100 g APE med/mean/p90 | e2e kcal APE med/mean/p90 | mass APE med/mean/p90 | d kcal median [CI] | d kcal mean [CI] | d kcal p90 [CI] | d kcal/100 g median [CI] |", "|---|---|---|---|---|---|---|---|---|"]
    for name, k100 in arms.items():
        e = apes(R, k100)
        assert np.array_equal(e["mass"], base["mass"]), "mass changed"
        used = sum(k100[k] != R[k]["p0"] for k in ks)
        d = lambda key, st: "%+.1f [%+.1f, %+.1f]" % fm.boot_diff(e[key][~np.isnan(e[key])], base[key][~np.isnan(e[key])], [c for c, n in zip(cats, e[key]) if n == n], st)   # noqa: E731
        L.append(f"| {name} | {used} | {f(e['k100'])} | {f(e['kcal'])} | {f(e['mass'])} | {d('kcal', np.median)} | {d('kcal', np.mean)} | {d('kcal', p90)} | {d('k100', np.median)} |")
    return L


def main():
    split = sys.argv[1]
    models = [sys.argv[3]] if len(sys.argv) > 3 else MODELS
    for model in models:
        R = rows(split, model)
        n = len(R)
        print(f"## {split} {model} n={n}  GPT usable {sum(r['g'] is not None for r in R.values())}  agree {sum(r['agree'] for r in R.values())}  no-code {sum(r['tgt'] is None for r in R.values())}")
        if split == "tune":
            print("HY score", round(score(apes(R, arm_k100(R, "HY"))["kcal"]), 2), "P0", round(score(apes(R, arm_k100(R, "P0"))["kcal"]), 2))
            for T in GRID:
                print("  HYG T=%.2f" % T, round(score(apes(R, arm_k100(R, "HYG", T))["kcal"]), 2), "used", sum(arm_k100(R, "HYG", T)[k] != R[k]["p0"] for k in R))
        else:
            T = float(sys.argv[2])
            print("\n".join(table(R, {"P0": arm_k100(R, "P0"), "HY": arm_k100(R, "HY"), f"HY-guard (T={T})": arm_k100(R, "HYG", T), "ORACLE-kcal": arm_k100(R, "ORACLE")})))


if __name__ == "__main__":
    main()
