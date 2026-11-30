"""Model-based dish composition with table vs learned out-of-fold density factors (results/mass_model/PREREG.md, "Dish level").
NOT A MEASUREMENT: independence of volume error and density/name error is assumed (as results/robustness/compose.py, STRATA.md s.5).

    cd pipeline && OMP_NUM_THREADS=4 python -m eval.mass_model_dish      # needs results/mass_model/oof_rows.csv
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results" / "mass_model"
sys.path.insert(0, str(ROOT / "results" / "robustness"))
import strata                                                    # noqa: E402
from strata import DEV, inv, load, ov_for, scene_rows           # noqa: E402

FRESH = ROOT / "results/error_budget/runmeal_learned/score/fresh/model_sam__runmeal_sam/preds_items.csv"
NREP = 2000


def pools():
    """{cond: {arm: dict(Fm, Fk, mpm, kpm)}} from the D-target out-of-fold rows (plausible objects, oracle volume)."""
    rows = [r for r in csv.DictReader(open(OUT / "oof_rows.csv")) if r["tgt"] == "D" and r["scored"] == "1"]
    out = {}
    for cond in ("oracle", "vlm", "f1"):
        R = [r for r in rows if r["cond"] == cond and float(r["kcal"]) > 0]
        f = lambda k: np.array([float(r[k]) for r in R])               # noqa: E731
        w, V, kc, kg = f("w"), f("V"), f("kcal_pg"), f("kcal")
        base = dict(mpm=w / V, kpm=kg / V, cat=np.array([r["cat"] for r in R]))
        out[cond] = {}
        for arm, col in (("table", "lm_tab"), ("ridge", "lm_ridge"), ("gbm", "lm_gbm"), ("best", "lm_best")):
            m = np.exp(f(col))
            out[cond][arm] = dict(base, Fm=m / w, Fk=m * kc / kg)
    return out


def items_c1():
    runs = load("C1"); I = []; S = []
    for si, (scn, j) in enumerate(runs.items()):
        ov = ov_for(DEV / "ov", "C1", scn)
        rws, _ = scene_rows(j, scn, ov=ov, require_source=True)
        est_sum = sum(r["est"] for r in rws if not r["missed"])
        S.append(max(sum(float(i.get("volume_ml") or 0) for i in j["items"]) - est_sum, 0.0))
        for r in rws:
            I.append((si, r["vol"], 0.0 if r["missed"] else r["est"] / r["vol"], bool(r["missed"])))
    return I, np.array(S)


def items_fresh(col):
    rows = [r for r in csv.DictReader(open(FRESH)) if r["target_ml"] not in ("", "nan") and r["orphan"] == "False" and float(r["target_ml"]) > 0]
    sc = {s: i for i, s in enumerate(sorted({r["scene"] for r in rows}))}
    return [(sc[r["scene"]], float(r["target_ml"]), float(r[col]) / float(r["target_ml"]), False) for r in rows], np.zeros(len(sc))


def simulate(I, orphan, P, perfect_seg=False, perfect_F=False, nrep=NREP, seed=1):
    rng = np.random.default_rng(seed)
    s = np.array([i[0] for i in I]); vol = np.array([i[1] for i in I]); ratio = np.array([i[2] for i in I]); missed = np.array([i[3] for i in I])
    if perfect_seg:
        ratio = np.ones_like(ratio); missed = np.zeros_like(missed)
    ns = len(orphan); idx = [np.where(s == k)[0] for k in range(ns)]
    n = len(P["Fm"]); res = {k: [] for k in ("item_m", "item_k", "dish_m", "dish_k")}
    for _ in range(nrep):
        pi = rng.integers(0, n, n)
        k = pi[rng.integers(0, n, len(vol))]
        Fm = np.ones(len(vol)) if perfect_F else P["Fm"][k]; Fk = np.ones(len(vol)) if perfect_F else P["Fk"][k]
        tm, tk = vol * P["mpm"][k], vol * P["kpm"][k]
        o = pi[rng.integers(0, n, ns)]
        om = orphan * P["mpm"][o] * (1 if perfect_F else P["Fm"][o]) * (0 if perfect_seg else 1)
        ok_ = orphan * P["kpm"][o] * (1 if perfect_F else P["Fk"][o]) * (0 if perfect_seg else 1)
        sc = rng.integers(0, ns, ns); ii = np.concatenate([idx[q] for q in sc])
        res["item_m"].append(np.median(np.where(missed[ii], 100.0, abs(ratio[ii] * Fm[ii] - 1) * 100)))
        res["item_k"].append(np.median(np.where(missed[ii], 100.0, abs(ratio[ii] * Fk[ii] - 1) * 100)))
        for key, t, F, orph in (("m", tm, Fm, om), ("k", tk, Fk, ok_)):
            tt = np.array([t[idx[q]].sum() for q in sc]); ee = np.array([(t * ratio * F)[idx[q]].sum() + orph[q] for q in sc])
            g = tt > 0
            res["dish_" + key].append(np.median(abs(ee[g] / tt[g] - 1) * 100))
    return {k: np.array(v) for k, v in res.items()}


def q(a):
    return [float(np.median(a)), float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))]


def main():
    P = pools()
    sets = {"C1 (dev, 174 scenes)": items_c1(), "run_meal (fresh 89 scenes)": items_fresh("v_pipe"), "run_meal + learned volume correction (fresh 89 scenes)": items_fresh("v_learned")}
    out = {}
    for vs, (I, orph) in sets.items():
        for cond in ("oracle", "vlm", "f1"):
            for scen, kw in (("headline", {}), ("volume perfect", dict(perfect_seg=True)), ("density perfect", dict(perfect_F=True))):
                if scen == "density perfect" and cond != "vlm":
                    continue
                sims = {arm: simulate(I, orph, P[cond][arm], **kw) for arm in ("table", "ridge", "gbm", "best")}
                if scen == "density perfect":
                    sims = {"perfect": sims["table"]}
                r = {arm: {k: q(v) for k, v in sm.items()} for arm, sm in sims.items()}
                if "ridge" in sims:
                    for arm in ("ridge", "gbm", "best"):
                        r[arm + "_minus_table"] = {k: q(sims[arm][k] - sims["table"][k]) for k in sims["table"]}
                out[f"{vs} | {cond} | {scen}"] = r
                print(vs, cond, scen, {a: [round(x, 1) for x in r[a]["dish_k"]] for a in ("table", "ridge") if a in r}, flush=True)
    (OUT / "dish_results.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
