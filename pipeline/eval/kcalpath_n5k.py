"""Test bed 3: Nutrition5k text/composition benchmark for weighted combinations of ingredient values (kcal/g only). CPU only. Registered in docs/KCAL_PATHS.md.

    cd pipeline
    PYTHONPATH=. python -m eval.kcalpath_n5k names                      # writes /tmp/kcalpath/names/n5k_{tune,test}.txt ("dish: a, b, c" strings for the P6 agent) and shard files
    PYTHONPATH=. python -m eval.kcalpath_n5k run --split tune [--p6 FILE ...]
    PYTHONPATH=. python -m eval.kcalpath_n5k run --split test  [--p6 FILE ...]    # TEST: run once after the TUNE look; the arms and weights are fixed in this file (no tuned parameter)

Sample: the 150 TUNE + 400 TEST dishes of eval.food_matching_vlm.prep (dishes with >= 2 ingredients, sorted ids, crc32(id) parity), truth = dish kcal / dish mass.
Arms (every ingredient value = the pipeline's own lookup, `nutrition.local_per100g` at L1b; ingredients with no lookup drop out and the dish is "partial"):
  EQ        equal weights over ingredients (the earlier C0)
  TRUEM     true ingredient masses as weights (the earlier C*; oracle upper bound)
  NOISY     true masses with log-normal noise sigma 0.34 (the earlier simulated user), fixed seed
  PRIOR     weights proportional to the FNDDS portion-prior weight of each ingredient (P7 prior centre; kcal-strict ingredients, else the median of the dish's priors)
  EQ_STRICT equal weights over kcal-strict ingredients only (non-strict ones dropped; dish dropped if none)
  WRONGBASIS true masses treated as VOLUME fractions (kcal/g = sum g_i rho_i k_i / sum g_i rho_i): the cost of mixing on the wrong basis
  P6        dish string -> LLM composite (kcal/100 g of the resolved composite), when --p6 files exist
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
import zlib
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eval import kcalpath_core as K  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DISHES = ROOT / "results" / "food_matching" / "n5k_dishes.json"
OUT = ROOT / "results" / "kcalpath"
NOISE_SIGMA = 0.34


def sample():
    D = [d for d in json.loads(DISHES.read_text()) if len(d["ing"]) >= 2 and d["mass"] > 0]
    sel = {"tune": [], "test": []}
    for d in sorted(D, key=lambda x: x["id"]):
        s = "test" if zlib.crc32(d["id"].encode()) % 2 else "tune"
        if len(sel[s]) < (400 if s == "test" else 150):
            sel[s].append(dict(d, split=s))
    return sel


def dish_string(d):
    return "dish with ingredients: " + ", ".join(sorted({i["name"].lower().strip() for i in d["ing"]}))


def ing_values(name, N, M, dt, e1):
    n = e1.eff(name)
    if n == "food":
        return None
    nut = N.local_per100g(n)
    if not nut:
        return None
    code = nut.get("food_code")
    kind, _ = dt.infer_kind(n, None)
    rho = dt.lookup(n, kind)[0]
    return dict(k=nut["kcal"], strict=bool(code) and K.is_strict(n, code, N, M) and "composite" not in str(nut.get("source", "")), code=code, rho=rho)


def wavg(vals, w):
    w = np.asarray(w, float)
    return float(np.sum(w * np.asarray(vals, float)) / np.sum(w)) if np.sum(w) > 0 else float("nan")


def score(dishes, p6, e1, N, M, dt):
    rows = []
    for d in dishes:
        iv = [(i, ing_values(i["name"], N, M, dt, e1)) for i in d["ing"] if i["g"] > 0]
        ok = [(i, v) for i, v in iv if v]
        if len(ok) < 1:
            continue
        truth = d["kcal"] / d["mass"] * 100                      # kcal / 100 g
        k = [v["k"] for _, v in ok]
        g = [i["g"] for i, _ in ok]
        rng = random.Random(zlib.crc32((d["id"] + "noisy").encode()))
        pri = [K.portion_prior(v["code"]) if v["strict"] else None for _, v in ok]
        med = float(np.median([p for p in pri if p])) if any(pri) else None
        r = dict(id=d["id"], n_ing=len(d["ing"]), n_resolved=len(ok), partial=len(ok) < len(d["ing"]), truth=truth)
        r["EQ"] = wavg(k, [1] * len(k))
        r["TRUEM"] = wavg(k, g)
        r["NOISY"] = wavg(k, [x * math.exp(rng.gauss(0, NOISE_SIGMA)) for x in g])
        r["PRIOR"] = wavg(k, [p or med for p in pri]) if med else float("nan")
        st = [kk for kk, (_, v) in zip(k, ok) if v["strict"]]
        r["EQ_STRICT"] = wavg(st, [1] * len(st)) if st else float("nan")
        r["WRONGBASIS"] = wavg([kk * v["rho"] for kk, (_, v) in zip(k, ok)], [gg * 1.0 for gg in g]) / wavg([v["rho"] for _, v in ok], g) if True else float("nan")
        c = p6.get(dish_string(d).lower()) if p6 else None
        r["P6"] = c["k100"] if c else float("nan")
        r["n_strict"] = len(st)
        rows.append(r)
    return rows


def load_p6(paths):
    from eval.kcalpath_run import load_p6 as lp
    return lp(paths)


def stats(rows, arms, n_boot):
    cats = [r["id"] for r in rows]
    out = []
    for a in arms:
        ape = [K.ape(r[a], r["truth"]) if r[a] == r[a] else float("nan") for r in rows]
        eq = [K.ape(r["EQ"], r["truth"]) for r in rows]
        m = K.boot_median(ape, cats, n=n_boot)
        d = K.paired_diff(ape, eq, cats, n=n_boot)
        out.append(dict(arm=a, n=int(np.sum(~np.isnan(ape))), median=m, mean=float(np.nanmean(ape)), d_vs_EQ=d))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["names", "run"])
    ap.add_argument("--split", default="tune", choices=["tune", "test"])
    ap.add_argument("--p6", nargs="*", default=[])
    ap.add_argument("--boot", type=int, default=2000)
    a = ap.parse_args()
    sel = sample()
    if a.cmd == "names":
        nd = Path("/tmp/kcalpath/names")
        nd.mkdir(parents=True, exist_ok=True)
        for sp in ("tune", "test"):
            (nd / f"n5k_{sp}.txt").write_text("\n".join(dict.fromkeys(dish_string(d) for d in sel[sp])) + "\n")
            print(sp, len(sel[sp]), "dishes")
        return
    from eval import densagent_score as ds
    fm, e1, N, M, dt = ds.setup("L1b")
    p6 = load_p6(a.p6)
    rows = score(sel[a.split], p6, e1, N, M, dt)
    arms = ["EQ", "TRUEM", "NOISY", "PRIOR", "EQ_STRICT", "WRONGBASIS"] + (["P6"] if p6 else [])
    st = stats(rows, arms, a.boot)
    L = [f"# kcal paths, test bed 3 (Nutrition5k text), split {a.split}: {len(rows)} dishes scored of {len(sel[a.split])}; {sum(r['partial'] for r in rows)} partial (an ingredient had no lookup)",
         "", "dish kcal/g APE, median [95% CI, dish bootstrap]; delta vs EQ = paired difference of medians", "",
         "| arm | n | median [CI] | mean | delta vs EQ [CI] |", "|---|---|---|---|---|"]
    for s in st:
        L.append(f"| {s['arm']} | {s['n']} | {s['median'][0]:.1f} [{s['median'][1]:.1f}, {s['median'][2]:.1f}] | {s['mean']:.1f} | "
                 f"{s['d_vs_EQ'][0]:+.1f} [{s['d_vs_EQ'][1]:+.1f}, {s['d_vs_EQ'][2]:+.1f}] |")
    nst = np.array([r["n_strict"] / r["n_resolved"] for r in rows])
    L += ["", f"share of resolved ingredients that are kcal-strict: mean {nst.mean():.2f}; dishes with all ingredients strict {np.mean(nst == 1):.2f}"]
    if p6:
        L.append(f"P6 composites available for {int(np.sum([r['P6'] == r['P6'] for r in rows]))} of {len(rows)} dishes")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"N5K_{a.split.upper()}.md").write_text("\n".join(L) + "\n")
    (OUT / f"n5k_{a.split}.json").write_text(json.dumps(dict(rows=rows, stats=st), default=float))
    print("\n".join(L))


if __name__ == "__main__":
    main()
