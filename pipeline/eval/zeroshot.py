"""Zero-shot density arms Z2 / Z3 / Z4 vs the L1 table on MetaFood3D (results/mass_model/ZEROSHOT_PREREG.md, frozen before any fit).

    cd pipeline && OMP_NUM_THREADS=4 python -m eval.zeroshot tune      # fits on TUNE (out of fold), picks the decision arm -> results/mass_model/zeroshot_tune.json
    cd pipeline && OMP_NUM_THREADS=4 python -m eval.zeroshot test       # frozen params from all TUNE, TEST scored once -> zeroshot_test.json
    cd pipeline && OMP_NUM_THREADS=4 python -m eval.zeroshot coverage   # Z3 names that change (MF3D oracle / VLM, N5k ingredients) -> zeroshot_coverage.json
"""
from __future__ import annotations

import csv
import json
import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

from eval import food_matching as fm
from eval import mass_model as mm
from eval.mass_budget import mass_for
from foodscan import matching as M

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results" / "mass_model"
SEED = 20261130
A_GRID = [round(-0.30 + 0.05 * i, 2) for i in range(17)]
B_GRID = [round(0.1 * i, 1) for i in range(16)]
CLIP = 0.4
GATE = ("pieces", "pile")
MIN_KIND = 10
LEVEL = {"L1": "L1", "Z3f": "L1z", "Z3m": "L1dz", "Z3o": "L1zf", "Z3w": "L1zw"}       # Z3o = FNDDS only (sensitivity, not decision-eligible)
BOOT = 5000


# ------------------------------------------------------------------ data
def load():
    M.set_level("L1")
    recs = fm.records("all")
    geo, vlm = mm.geometry(), mm.load_vlm()
    tune = set((ROOT / "results/food_matching/tune_keys.txt").read_text().split())
    test = set((ROOT / "results/food_matching/test_keys.txt").read_text().split())
    data = {}
    for cond in ("oracle", "vlm"):
        rows = mm.build_rows(cond, recs, geo, vlm)
        d = dict(rows=rows, key=[r["key"] for r in rows], cat=np.array([r["cat"] for r in rows]), noise=np.array([r["noise"] for r in rows]),
                 alias=np.array([r["alias"] for r in rows]), lw=np.log([r["w"] for r in rows]),
                 fill=np.array([r["carved"] / max(r["fp"] * r["hh"] / 10.0, 1e-6) for r in rows]),
                 tune=np.array([r["key"] in tune for r in rows]), test=np.array([r["key"] in test for r in rows]))
        for lv in set(LEVEL.values()):
            M.set_level(lv)
            mv, mc = [], []
            for r in rows:
                a = mass_for(r["name"], r["V"], r["fp"], r["hh"]); b = mass_for(r["name"], r["carved"], r["fp"], r["hh"])
                mv.append(a["mass_g"]); mc.append((b["mass_g"], b["kind"]))
            d[f"ltD_{lv}"] = np.log(np.maximum(mv, 1e-6)); d[f"ltM_{lv}"] = np.log(np.maximum([x for x, _ in mc], 1e-6))
            d[f"kind_{lv}"] = np.array([k for _, k in mc])
        M.set_level("L1")
        data[cond] = d
    return data


# ------------------------------------------------------------------ fits
def fit_z2(tr, y, kind, fill, variant):
    g = tr[np.isin(kind[tr], GATE)]
    if len(g) < 5:
        return None
    lf0 = float(np.median(np.log(fill[g])))
    best = (1e9, 0.0, 0.0)
    for a in ([0.0] if variant == "s" else A_GRID):
        for b in B_GRID:
            e = np.abs(y[g] - np.clip(a + b * (np.log(fill[g]) - lf0), -CLIP, CLIP)).mean()
            if e < best[0] - 1e-12:
                best = (e, a, b)
    return dict(a=best[1], b=best[2], lf0=lf0)


def apply_z2(p, kind, fill):
    if p is None:
        return np.zeros(len(kind))
    return np.where(np.isin(kind, GATE), np.clip(p["a"] + p["b"] * (np.log(fill) - p["lf0"]), -CLIP, CLIP), 0.0)


def fit_z4(tr, y, kind, per_kind):
    gl = float(np.median(y[tr]))
    if not per_kind:
        return dict(g=gl, k={})
    return dict(g=gl, k={k: float(np.median(y[tr][kind[tr] == k])) for k in set(kind[tr]) if (kind[tr] == k).sum() >= MIN_KIND})


def apply_z4(p, kind):
    return np.array([p["k"].get(k, p["g"]) for k in kind]) if p["k"] or p else np.zeros(len(kind))


# an arm = (level key, z2 variant | None, z4 variant | None); z4 variant "k" per kind, "g" global
def fit_arm(arm, d, tr):
    lv = LEVEL[arm[0]]; kind, fill = d[f"kind_{lv}"], d["fill"]
    y = d["lw"] - d[f"ltM_{lv}"]
    params = {}
    if arm[1]:
        params["z2"] = fit_z2(tr, y, kind, fill, arm[1]); y = y - apply_z2(params["z2"], kind, fill)
    if arm[2]:
        params["z4"] = fit_z4(tr, y, kind, arm[2] == "k")
    return params


def predict(arm, d, params):
    """(ln mass at V_sheet, ln mass at carved) for every row."""
    lv = LEVEL[arm[0]]; kind, fill = d[f"kind_{lv}"], d["fill"]
    f = np.zeros(len(kind))
    if arm[1]:
        f = f + apply_z2(params["z2"], kind, fill)
    if arm[2]:
        f = f + apply_z4(params["z4"], kind)
    return d[f"ltD_{lv}"] + f, d[f"ltM_{lv}"] + f


def oof_tune(arm, d):
    """TUNE rows out of fold (grouped 10-fold over TUNE categories) -> (ln mass D, ln mass M) with nan outside TUNE."""
    idx = np.where(d["tune"])[0]
    pd_, pm = np.full(len(d["lw"]), np.nan), np.full(len(d["lw"]), np.nan)
    if not (arm[1] or arm[2]):
        a, b = predict(arm, d, {}); pd_[idx], pm[idx] = a[idx], b[idx]
        return pd_, pm
    for te in mm.folds(d["cat"][idx], 10, SEED):
        te = idx[te]; tr = np.setdiff1d(idx, te)
        a, b = predict(arm, d, fit_arm(arm, d, tr)); pd_[te], pm[te] = a[te], b[te]
    return pd_, pm


def ape(lp, lw):
    return np.abs(np.exp(lp - lw) - 1) * 100


STATS = {"med": np.median, "mean": np.mean, "p90": lambda a: np.percentile(a, 90)}


def stats(a):
    return {k: float(f(a)) for k, f in STATS.items()} if len(a) else {}


class Boot:
    """paired category-cluster bootstrap with fixed resamples shared across arms."""
    def __init__(self, cats, n=BOOT, seed=0):
        u = sorted(set(cats)); idx = {c: np.where(cats == c)[0] for c in u}; rng = np.random.default_rng(seed)
        self.s = [np.concatenate([idx[c] for c in rng.choice(u, len(u))]) for _ in range(n)]

    def diff(self, a, b):
        out = {}
        for k, f in STATS.items():
            d = np.array([f(a[s]) - f(b[s]) for s in self.s])
            out[k] = [float(f(a) - f(b)), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))]
        return out


def score(data, arms, split, preds):
    """per cond / endpoint / arm: stats on the split + paired bootstrap vs L1 (+ alias-removed scoring)."""
    res = {}
    for cond, d in data.items():
        sp = d[split]
        for tgt, ix in (("D", sp & ~d["noise"]), ("M", sp)):
            k = np.where(ix)[0]; ka = k[~d["alias"][k]]
            lw = d["lw"]; boot = Boot(d["cat"][k]); boot_a = Boot(d["cat"][ka], seed=1)
            base = ape(preds[("L1",) + (None, None)][cond][0 if tgt == "D" else 1], lw)
            R = res.setdefault(cond, {}).setdefault(tgt, {"n": int(len(k)), "n_cats": int(len(set(d["cat"][k]))), "n_noalias": int(len(ka))})
            for arm in arms:
                p = preds[arm][cond][0 if tgt == "D" else 1]
                A = ape(p, lw)
                r = {"stats": stats(A[k]), "stats_noalias": stats(A[ka])}
                if arm != ("L1", None, None):
                    r["diff"] = boot.diff(A[k], base[k]); r["diff_noalias"] = boot_a.diff(A[ka], base[ka])
                R[name(arm)] = r
    return res


def name(arm):
    z3 = {"L1": "", "Z3f": "Z3f", "Z3m": "Z3m", "Z3o": "Z3o", "Z3w": "Z3w"}[arm[0]]
    parts = [z3] if z3 else []
    if arm[1]:
        parts.append("Z2" if arm[1] == "f" else "Z2s")
    if arm[2]:
        parts.append("Z4" + arm[2])
    return "+".join(parts) or "L1"


SINGLES = [("L1", "f", None), ("L1", "s", None), ("Z3f", None, None), ("Z3m", None, None), ("L1", None, "g"), ("L1", None, "k"), ("Z3o", None, None)]


def tune_score(res, nm):
    s = res["vlm"]["M"][nm]["stats"]
    return (s["med"] + s["mean"]) / 2


def run_tune():
    data = load()
    base = ("L1", None, None)
    preds = {}
    def get(arm):
        if arm not in preds:
            preds[arm] = {c: oof_tune(arm, d) for c, d in data.items()}
        return preds[arm]
    for a in [base] + SINGLES:
        get(a)
    res = score(data, [base] + SINGLES, "tune", preds)
    b = tune_score(res, "L1")
    ok = {nm: tune_score(res, nm) < b for nm in (name(a) for a in SINGLES)}
    # combos: per component the better eligible variant by TUNE score
    comp = {}
    for c, vs in (("z3", [("Z3f", None, None), ("Z3m", None, None)]), ("z2", [("L1", "f", None), ("L1", "s", None)]), ("z4", [("L1", None, "k"), ("L1", None, "g")])):
        el = [v for v in vs if ok[name(v)]]
        if el:
            comp[c] = min(el, key=lambda v: tune_score(res, name(v)))
    combos = []
    import itertools
    for r in (2, 3):
        for cs in itertools.combinations(["z3", "z2", "z4"], r):
            if all(c in comp for c in cs):
                combos.append((comp["z3"][0] if "z3" in cs else "L1", comp["z2"][1] if "z2" in cs else None, comp["z4"][2] if "z4" in cs else None))
    for a in combos:
        get(a)
    allarms = [base] + SINGLES + combos
    res = score(data, allarms, "tune", preds)
    scored = {name(a): tune_score(res, name(a)) for a in SINGLES + combos if a[0] != "Z3o"}
    decision = min(scored, key=scored.get) if scored and min(scored.values()) < b else None
    fits = {}
    for a in SINGLES + combos:
        fits[name(a)] = {c: _jsonable(fit_arm(a, d, np.where(d["tune"])[0])) for c, d in data.items()}
    out = dict(l1_tune_score=b, singles_eligible=ok, combos=[name(a) for a in combos], tune_scores=scored, decision_arm=decision, results=res, fits_all_tune=fits)
    (OUT / "zeroshot_tune.json").write_text(json.dumps(out, indent=1))
    return out


def _jsonable(p):
    return json.loads(json.dumps(p, default=float))


ARM_BY_NAME = {name(a): a for a in SINGLES}


def arm_from_name(nm):
    if nm == "L1":
        return ("L1", None, None)
    if nm in ARM_BY_NAME:
        return ARM_BY_NAME[nm]
    z3, z2, z4 = "L1", None, None
    for p in nm.split("+"):
        if p in ("Z3f", "Z3m", "Z3o", "Z3w"):
            z3 = p
        elif p in ("Z2", "Z2s"):
            z2 = "f" if p == "Z2" else "s"
        else:
            z4 = p[2:]
    return (z3, z2, z4)


def run_test():
    tj = json.loads((OUT / "zeroshot_tune.json").read_text())
    if (OUT / "zeroshot_test.json").exists():
        sys.exit("TEST was already scored once; refusing to re-run (ZEROSHOT_PREREG.md)")
    data = load()
    names = ["L1"] + [name(a) for a in SINGLES] + tj["combos"]
    arms = [arm_from_name(n) for n in names]
    preds = {}
    for arm in arms:
        preds[arm] = {}
        for c, d in data.items():
            tr = np.where(d["tune"])[0]
            preds[arm][c] = predict(arm, d, fit_arm(arm, d, tr) if (arm[1] or arm[2]) else {})
    res = score(data, arms, "test", preds)
    (OUT / "zeroshot_test.json").write_text(json.dumps(dict(decision_arm=tj["decision_arm"], arms=names, results=res), indent=1))
    return res


def run_posthoc():
    """POST-HOC (not pre-registered): Z3 with the corrected whole-word FNDDS modifier exclusion (level L1zw), TUNE and TEST. TEST was already opened for the pre-registered arms."""
    data = load(); base = ("L1", None, None); arm = ("Z3w", None, None)
    preds = {a: {c: predict(a, d, {}) for c, d in data.items()} for a in (base, arm)}
    out = {sp: score(data, [base, arm], sp, preds) for sp in ("tune", "test")}
    (OUT / "zeroshot_posthoc_z3w.json").write_text(json.dumps(out, indent=1))
    return {sp: {c: {t: out[sp][c][t]["Z3w"]["diff"]["med"] + out[sp][c][t]["Z3w"]["diff"]["mean"] for t in ("D", "M")} for c in ("oracle", "vlm")} for sp in out}


def run_coverage():
    M.set_level("L1")
    names = {}
    names["mf3d oracle"] = sorted({mm.e1.eff(r["name_o"]) for r in fm.records("all")})
    names["mf3d vlm"] = sorted({mm.e1.eff(r["name_v"]) for r in fm.records("all")})
    names["n5k ingredients"] = sorted({r["ingr"].strip() for r in csv.DictReader(open(fm.OUT / "n5k_ingredients_metadata.csv")) if r["ingr"].strip() not in ("", "deprecated")})
    from foodscan import density_table as dt
    res = {}
    for lv in ("L1z", "L1zf", "L1dz", "L1zw"):
        res[lv] = {}
        for u, ns in names.items():
            M.set_level("L1"); base = {n: dt.default_table().lookup(n, None)[0] for n in ns}
            M.set_level(lv); chg = []
            for n in ns:
                d, src, _ = dt.default_table().lookup(n, None)
                if abs(d - base[n]) > 1e-9 or ("replaced" in src or "multi-source" in src):
                    chg.append(dict(name=n, was=round(base[n], 3), now=round(d, 3), src=src.split(" | ", 1)[-1][:160]))
            res[lv][u] = dict(n_names=len(ns), n_changed=len(chg), changed=chg)
    M.set_level("L1")
    (OUT / "zeroshot_coverage.json").write_text(json.dumps(res, indent=1))
    return {lv: {u: v["n_changed"] for u, v in r.items()} for lv, r in res.items()}


def report(split: str) -> str:
    j = json.loads((OUT / f"zeroshot_{split}.json").read_text())
    out = []
    for cond in ("oracle", "vlm"):
        for tgt, lab in (("D", "D: density APE at the measured volume (= mass APE at measured volume)"), ("M", "M: mass APE at the pipeline's stored carved volume")):
            R = j["results"][cond][tgt]
            out.append(f"\n**{split.upper()}, {cond} names, {lab}; n = {R['n']}, {R['n_cats']} categories**\n")
            out.append("| arm | median / mean / p90 | diff median [CI] | diff mean [CI] | diff p90 [CI] | alias-removed diff median / mean (point) |")
            out.append("|---|---|---|---|---|---|")
            for nm, r in R.items():
                if nm in ("n", "n_cats", "n_noalias"):
                    continue
                s = r["stats"]; c = f"{s['med']:.1f} / {s['mean']:.1f} / {s['p90']:.1f}"
                if "diff" in r:
                    f = lambda k: "%+.1f [%+.1f, %+.1f]" % tuple(r["diff"][k])           # noqa: E731
                    out.append(f"| {nm} | {c} | {f('med')} | {f('mean')} | {f('p90')} | {r['diff_noalias']['med'][0]:+.1f} / {r['diff_noalias']['mean'][0]:+.1f} |")
                else:
                    out.append(f"| L1 | {c} | | | | |")
    return "\n".join(out)


if __name__ == "__main__" and sys.argv[1] == "report":
    print(report(sys.argv[2]))
elif __name__ == "__main__":
    print({"tune": run_tune, "test": run_test, "coverage": run_coverage, "posthoc": run_posthoc}[sys.argv[1]]() if sys.argv[1] != "tune" else {k: v for k, v in run_tune().items() if k not in ("results", "fits_all_tune")})
