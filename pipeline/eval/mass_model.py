"""Learned density / mass vs the L1 table, out-of-fold by food category (results/mass_model/PREREG.md, frozen before any fit).

    cd pipeline && OMP_NUM_THREADS=4 python -m eval.mass_model [--quick]     # -> results/mass_model/{oof_rows.csv, item_results.json}

Targets (log residual on top of the table, so f = 0 is the table): D = ln(w / V_sheet), M = ln(w / stored carved volume).
Conditions: oracle names, VLM names (stored crop vote), F1 (user types the name once, E1b simulator MED, 5 seeds, rule F1).
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import math
import re
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.feature_extraction import FeatureHasher

from eval import food_matching as fm
from eval.mass_budget import mass_for
from eval.user_hints import e1, e1b
from foodscan import density_table as dt
from foodscan import matching as M
from foodscan import nutrition as N

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results" / "mass_model"
SEED0 = 20261130
KINDS = sorted(dt.ENVELOPE_RATIO)
RULES = ["envelope_bulk", "solid_material", "thin_layer"]
ALPHAS = [0.1, 1, 10, 100, 1000]
GBM_GRID = [(d, l) for d in (2, 3) for l in (5, 15)]
FSETS = {"S0": (), "S1": ("tab", "kind"), "S2": ("tab", "kind", "bow"), "S3": ("tab", "kind", "shape"), "S4": ("tab", "kind", "bow", "shape"),
         "S5": ("tab", "kind", "bow", "shape", "vlm")}
ALIAS = {x.strip() for x in (ROOT / "results/food_matching/alias_shaped_categories.txt").read_text().split() if x.strip()}


# ------------------------------------------------------------------ data
def load_vlm() -> dict:
    out = {}
    with gzip.open(ROOT / "results/food_matching/vlm_runs/mf3d.jsonl.gz", "rt") as f:
        for ln in f:
            j = json.loads(ln)
            out[j["key"]] = j
    return out


def geometry() -> dict:
    g = {}
    for r in json.loads((e1.MB / "items_F.json").read_text()):
        if r["set"] != "mf3d" or r["cfg"] != "F" or not r["items"]:
            continue
        it = max(r["items"], key=lambda i: i.get("volume_envelope_ml") or 0)
        g[r["key"]] = it
    return g


def build_rows(cond: str, recs: list[dict], geo: dict, vlm: dict) -> list[dict]:
    """One row per object (oracle, vlm) or per object x seed (f1), with the name this condition prices."""
    rows = []
    for r in recs:
        if cond == "oracle":
            names = [(e1.eff(r["name_o"]), -1)]
        elif cond == "vlm":
            names = [(e1.eff(r["name_v"]), -1)]
        else:
            r["opts"] = []
            names = []
            for sd in range(e1.N_SEEDS):
                st = e1b.new_state(r)
                e1b.ask(r, st, "name", e1b.answers(r, sd, 1.0), "F1")
                names.append((e1.eff(st["name"]), sd))
        for nm, sd in names:
            rows.append(dict(key=r["key"], seed=sd, cat=r["cat"].lower(), w=r["w"], V=r["V"], carved=r["carved"], fp=r["fp"], hh=r["hh"], kcal=r["kcal"],
                             noise=r["noise"], name=nm, geo=geo[r["key"]], vlm=vlm.get(r["key"], {}), alias=r["cat"].lower() in ALIAS))
    return rows


@lru_cache(maxsize=None)
def _mass(name, vol, fp, hh):
    return mass_for(name, vol, fp, hh)


@lru_cache(maxsize=None)
def per100(name):
    f = N.generic_per100g() if name == "food" else (N.local_per100g(name) or N.generic_per100g())
    return f["kcal"] / 100.0


def _guess(row, cond):
    c = "oracle" if cond == "oracle" else "vlm"
    v1 = (row["vlm"].get(f"V1_{c}") or {}).get("bulk_density_g_ml")
    v2 = (row["vlm"].get(f"V2_{c}") or {}).get("dens")
    ok = lambda x: isinstance(x, (int, float)) and x > 0        # noqa: E731
    return (math.log(v1) if ok(v1) else None), (math.log(v2) if ok(v2) else None)


def features(rows: list[dict], tgt: str, cond: str):
    """(blocks dict name -> (matrix, cont mask), ln table mass, ln true mass)."""
    fpm = np.nanmedian([r["fp"] or np.nan for r in rows]); hhm = np.nanmedian([r["hh"] or np.nan for r in rows])
    B = {k: [] for k in ("tab", "kind", "shape", "vlm")}
    toks, lm_tab, lm_true = [], [], []
    for r in rows:
        vol = r["V"] if tgt == "D" else r["carved"]
        fp, hh = r["fp"] or fpm, r["hh"] or hhm
        m = _mass(r["name"], vol, r["fp"], r["hh"])
        mass = max(m["mass_g"], 1e-6)
        xt = math.log(mass / vol)
        B["tab"].append([xt])
        B["kind"].append([float(m["kind"] == k) for k in KINDS] + [float(m["mass_rule"] == x) for x in RULES]
                         + [m["density_conf"], float(r["name"] == "food"), float(str(m["kind_source"]).startswith("table:exact"))])
        g, cv = r["geo"], max(r["carved"], 1e-6)
        B["shape"].append([math.log(cv), (hh / 10.0) / math.sqrt(max(fp, 1e-6)), cv / max(fp * hh / 10.0, 1e-6), (g.get("volume_envelope_ml") or cv) / cv,
                           (g.get("volume_solid_est_ml") or cv) / cv, (g.get("hidden_ml") or 0.0) / cv])
        g1, g2 = _guess(r, cond)
        B["vlm"].append([0.0 if g1 is None else g1 - xt, 0.0 if g2 is None else g2 - xt, float(g1 is None), float(g2 is None)])
        toks.append(re.findall(r"[a-z]+", r["name"].lower()))
        lm_tab.append(math.log(mass)); lm_true.append(math.log(r["w"]))
    bow = FeatureHasher(32, input_type="string", alternate_sign=False).transform(toks).toarray()
    bow = (bow > 0).astype(float)
    nk = len(KINDS) + len(RULES)
    blocks = {"tab": (np.array(B["tab"]), [True]), "kind": (np.array(B["kind"]), [False] * nk + [True, False, False]), "bow": (bow, [False] * 32),
              "shape": (np.array(B["shape"]), [True] * 6), "vlm": (np.array(B["vlm"]), [True, True, False, False])}
    return blocks, np.array(lm_tab), np.array(lm_true)


def assemble(blocks, fset):
    if not FSETS[fset]:
        return np.zeros((len(next(iter(blocks.values()))[0]), 0)), np.zeros(0, bool)
    X = np.hstack([blocks[b][0] for b in FSETS[fset]])
    c = np.array(sum((blocks[b][1] for b in FSETS[fset]), []), bool)
    return X, c


# ------------------------------------------------------------------ models + nested CV
def fit_predict(cfg, Xtr, ytr, Xte, cont):
    kind = cfg[0]
    if Xtr.shape[1] == 0 or kind == "const":
        return np.full(len(Xte), ytr.mean())
    if kind == "ridge":
        mu, sd = Xtr.mean(0), Xtr.std(0)
        mu = np.where(cont, mu, Xtr.mean(0)); sd = np.where(cont & (sd > 1e-9), sd, 1.0)
        A, Bt = (Xtr - mu) / sd, (Xte - mu) / sd
        ym = ytr.mean(); Ac = A - A.mean(0)
        w = np.linalg.solve(Ac.T @ Ac + cfg[1] * np.eye(A.shape[1]), Ac.T @ (ytr - ym))
        return (Bt - A.mean(0)) @ w + ym
    g = GradientBoostingRegressor(n_estimators=100, learning_rate=0.05, subsample=0.8, max_depth=cfg[1], min_samples_leaf=cfg[2], random_state=0)
    return g.fit(Xtr, ytr).predict(Xte)


def folds(groups, k, seed):
    u = sorted(set(groups)); rng = np.random.default_rng(seed); rng.shuffle(u)
    k = min(k, len(u)); fo = {g: i % k for i, g in enumerate(u)}
    f = np.array([fo[g] for g in groups])
    return [np.where(f == i)[0] for i in range(k)]


def configs(family):
    c = []
    if family in ("ridge", "best"):
        c += [("ridge", a) for a in ALPHAS]
    if family in ("gbm", "best"):
        c += [("gbm", d, l) for d, l in GBM_GRID]
    return c


def select(cfgs, X, y, g, seed):
    if len(cfgs) == 1 or X.shape[1] == 0:
        return cfgs[0]
    err = {c: 0.0 for c in cfgs}
    for te in folds(g, 5, seed):
        tr = np.setdiff1d(np.arange(len(y)), te)
        for c in cfgs:
            err[c] += np.abs(y[te] - fit_predict(c, X[tr], y[tr], X[te], CONT[0])).sum()
    return min(cfgs, key=lambda c: (err[c], c))


CONT = [None]


def oof(X, cont, y, g, family, rep, outer_k=10, mask=None):
    """Out-of-fold f(x) over outer category folds; `mask` rows are the ones trained on / scored (others get nan)."""
    CONT[0] = cont
    idx = np.where(mask)[0] if mask is not None else np.arange(len(y))
    Xs, ys, gs = X[idx], y[idx], np.array(g)[idx]
    pred = np.full(len(idx), np.nan); chosen = []
    cf = configs(family)
    for i, te in enumerate(folds(gs, outer_k, SEED0 + rep)):
        tr = np.setdiff1d(np.arange(len(ys)), te)
        c = select(cf, Xs[tr], ys[tr], gs[tr], SEED0 + 100 * rep + i)
        pred[te] = fit_predict(c, Xs[tr], ys[tr], Xs[te], cont); chosen.append(c)
    out = np.full(len(y), np.nan); out[idx] = pred
    return out, chosen


# ------------------------------------------------------------------ metrics
def ape(lm_pred, lm_true):
    return np.abs(np.exp(lm_pred - lm_true) - 1) * 100


def med_mean(a):
    a = a[~np.isnan(a)]
    return float(np.median(a)), float(np.mean(a))


def boot(a, b, cats, n=5000, seed=0):
    d, lo, hi = fm.boot_diff(a, b, cats, np.median, n=n, seed=seed)
    return [float(d), lo, hi]


def run(quick: bool):
    M.set_level("L1")
    recs = fm.records("all")
    geo, vlm = geometry(), load_vlm()
    res, dump = {}, []
    reps_primary = 1 if quick else 3
    for cond in ("oracle", "vlm", "f1"):
        rows = build_rows(cond, recs, geo, vlm)
        cats = np.array([r["cat"] for r in rows]); keys = [r["key"] for r in rows]
        noise = np.array([r["noise"] for r in rows]); alias = np.array([r["alias"] for r in rows])
        for tgt in ("D", "M"):
            blocks, lm_tab, lm_true = features(rows, tgt, cond)
            y = lm_true - lm_tab
            sc = ~noise if tgt == "D" else np.ones(len(rows), bool)          # train + score set
            kc = np.array([per100(r["name"]) for r in rows]); kg = np.array([r["kcal"] for r in rows])
            R = res.setdefault(cond, {}).setdefault(tgt, {})
            R["n"] = int(sc.sum()); R["n_cats"] = len(set(cats[sc]))
            arms = {}                                                         # arm -> {rep: ln mass pred}
            arms["table"] = {0: lm_tab}
            plan = [("S0", "ridge"), ("S1", "ridge"), ("S2", "ridge"), ("S3", "ridge"), ("S4", "ridge"), ("S4", "gbm"), ("S4", "best")]
            if cond != "f1":
                plan += [("S5", "ridge"), ("S5", "gbm")]
            chosen_log = {}
            for fs, fam in plan:
                X, cont = assemble(blocks, fs)
                reps = reps_primary if (fs, fam) == ("S4", "ridge") or (fs, fam) == ("S4", "gbm") and cond != "f1" else 1
                for rep in range(reps):
                    f, ch = oof(X, cont, y, cats, fam, rep, mask=sc)
                    arms.setdefault(f"{fs}-{fam}", {})[rep] = lm_tab + f
                    chosen_log[f"{fs}-{fam}/{rep}"] = [list(map(str, c)) for c in ch]
                print(cond, tgt, fs, fam, "done", flush=True)
            # LOCO and removal of the alias-shaped categories from training (sensitivity b, d) for the primary ridge arm
            X, cont = assemble(blocks, "S4")
            f, _ = oof(X, cont, y, cats, "ridge", 0, outer_k=10 ** 6, mask=sc); arms["S4-ridge-LOCO"] = {0: lm_tab + f}
            f, _ = oof(X, cont, y, cats, "ridge", 0, mask=sc & ~alias); arms["S4-ridge-noalias-train"] = {0: lm_tab + f}
            tab_ape = ape(lm_tab, lm_true)
            summ = {}
            for a, d in arms.items():
                p = d[0]
                A = ape(p, lm_true)
                m_all = sc if a != "S4-ridge-noalias-train" else sc & ~alias
                s = {}
                s["med"], s["mean"] = med_mean(np.where(m_all, A, np.nan))
                s["table_med_same_rows"], s["table_mean_same_rows"] = med_mean(np.where(m_all, tab_ape, np.nan))
                ka = np.abs(np.exp(p - lm_true) * (w := np.exp(lm_true)) * kc / kg - 1) * 100       # kcal = mass x kcal/g of the priced name
                ok = m_all & (kg > 0)
                s["kcal_med"], s["kcal_mean"] = med_mean(np.where(ok, ka, np.nan))
                kt = np.abs(np.exp(lm_tab - lm_true) * w * kc / kg - 1) * 100
                s["table_kcal_med"], s["table_kcal_mean"] = med_mean(np.where(ok, kt, np.nan))
                s["med_noalias"], s["mean_noalias"] = med_mean(np.where(m_all & ~alias, A, np.nan))
                s["table_med_noalias"] = med_mean(np.where(m_all & ~alias, tab_ape, np.nan))[0]
                if a != "table":
                    k = np.where(m_all)[0]
                    s["diff_med"] = boot(A[k], tab_ape[k], cats[k])
                    s["diff_kcal_med"] = boot(ka[ok], kt[ok], cats[ok])
                    k2 = np.where(m_all & ~alias)[0]
                    s["diff_med_noalias"] = boot(A[k2], tab_ape[k2], cats[k2])
                    if tgt == "M" and not noise.all():
                        k3 = np.where(m_all & ~noise)[0]
                        s["diff_med_plausible"] = boot(A[k3], tab_ape[k3], cats[k3])
                        s["med_plausible"] = med_mean(A[k3])[0]; s["table_med_plausible"] = med_mean(tab_ape[k3])[0]
                    if len(d) > 1:
                        s["med_by_rep"] = [med_mean(np.where(m_all, ape(d[r], lm_true), np.nan))[0] for r in sorted(d)]
                summ[a] = s
            R["arms"] = summ; R["chosen"] = chosen_log
            if tgt == "D" and cond != "f1":
                p = np.where(sc)[0]
                lt = lm_true - np.log([r["V"] for r in rows])
                peer = []
                for i in p:
                    o = [j for j in p if cats[j] == cats[i] and keys[j] != keys[i]]
                    peer.append(np.mean(lt[o]) if o else np.nan)
                peer = np.array(peer); ld = lt[p]
                R["floor_peer_mean_density_ape_med"] = med_mean(np.abs(np.exp(peer - ld) - 1) * 100)[0]
                cm = {c: np.mean(lt[p][cats[p] == c]) for c in set(cats[p])}
                R["floor_incat_density_ape_med_LEAKS"] = med_mean(np.abs(np.exp(np.array([cm[c] for c in cats[p]]) - ld) - 1) * 100)[0]
            # dump rows (repeat 0) for the dish composition and audit
            for i, r in enumerate(rows):
                dump.append(dict(cond=cond, tgt=tgt, key=r["key"], seed=r["seed"], cat=r["cat"], name=r["name"], scored=int(sc[i]), noise=int(r["noise"]),
                                 w=r["w"], V=r["V"], kcal=r["kcal"], kcal_pg=kc[i], lm_tab=lm_tab[i],
                                 lm_ridge=arms["S4-ridge"][0][i], lm_gbm=arms["S4-gbm"][0][i], lm_best=arms["S4-best"][0][i]))
    OUT.mkdir(exist_ok=True)
    (OUT / "item_results.json").write_text(json.dumps(res, indent=1))
    with open(OUT / "oof_rows.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(dump[0])); w.writeheader(); w.writerows(dump)
    return res


def posthoc_mean():
    """POST-HOC (not pre-registered): paired category-bootstrap of the MEAN APE difference (arm minus table) from oof_rows.csv, M target, all conditions."""
    rows = list(csv.DictReader(open(OUT / "oof_rows.csv")))
    out = {}
    for cond in ("oracle", "vlm", "f1"):
        for tgt in ("D", "M"):
            R = [r for r in rows if r["cond"] == cond and r["tgt"] == tgt and r["scored"] == "1"]
            lt = np.log([float(r["w"]) for r in R]); cats = np.array([r["cat"] for r in R])
            tab = ape(np.array([float(r["lm_tab"]) for r in R]), lt)
            for arm in ("lm_ridge", "lm_gbm"):
                a = ape(np.array([float(r[arm]) for r in R]), lt)
                out[f"{cond}/{tgt}/{arm}"] = [float(x) for x in fm.boot_diff(a, tab, cats, np.mean, n=5000)]
    (OUT / "posthoc_mean.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--quick", action="store_true"); ap.add_argument("--posthoc", action="store_true")
    a = ap.parse_args()
    print(posthoc_mean()) if a.posthoc else run(a.quick)
