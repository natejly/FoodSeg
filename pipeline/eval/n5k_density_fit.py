"""Empirical per-ingredient densities from Nutrition5k, as a correction to the USDA bulk-density table.

    python -m eval.n5k_density_fit ../datasets/Nutrition5k --masks ../results/n5k/masks_sam3 \
        --out ../results/n5k/density_fit            # CPU; volumes ~20 min on 8 cores, fit ~10 min
    python -m eval.n5k_density_fit --selfcheck      # synthetic recovery test

Model (volume-additive mixture): V_d = sum_i m_di * s_i, s_i = 1/rho_i (ml/g), so a dish's
effective density is rho_d = 1 / sum_i w_di / rho_i with w the true mass fractions, and
mass = V_d * rho_d. V_d is the repo's overhead-frame volume (eval.nutrition5k.process on SAM 3
masks; default `vol_container`: dish-surface for bowls, ring plane for plates).

Fit: weighted (rows divided by dish grams, as eval.density) bounded least squares on train dishes,
rho in [0.05, 2.0] g/ml, ridge toward the USDA prior s_i^USDA (foodscan.density_table), Huber
IRLS for the heavy-tailed single-frame volume errors. Only ingredients in >= --min-n train
dishes are fitted; the rest keep the prior. lambda by 5-fold CV on train (mass MAE). The test
split is scored once, at the end. Bootstrap (train dishes) gives a 95 % CI per ingredient.

The overhead V_d misses hidden volume and carries support-surface error, so rho_fit is an
effective top-view density, not a material or bulk density.
"""
from __future__ import annotations

import os
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import csv
import json
from collections import Counter, defaultdict
from functools import partial
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy.optimize import lsq_linear

RHO_LO, RHO_HI = 0.05, 2.0
S_LO, S_HI = 1 / RHO_HI, 1 / RHO_LO
LAM_GRID = (0.3, 1.0, 3.0, 10.0, 30.0, 100.0, 300.0)


# ---------------------------------------------------------------- fit core (no repo deps)

def design(dishes, names, how, typical=None, gdef=None):
    """Fraction matrix X (dishes x len(names)); dishes = list of {ingredient: grams}."""
    col = {n: j for j, n in enumerate(names)}
    X = np.zeros((len(dishes), len(names)))
    for r, d in enumerate(dishes):
        w = d if how == "frac" else {n: (typical or {}).get(n, gdef) for n in d}
        tot = sum(w.values())
        for n, g in w.items():
            X[r, col[n]] += g / tot
    return X


def fit_s(dishes, V, prior, names, lam, min_n=10, iters=5, huber=1.0):
    """Specific volume s (ml/g) for every name: fitted where n_dishes >= min_n, else prior."""
    cnt = Counter(n for d in dishes for n in d)
    s = {n: float(np.clip(prior[n], S_LO, S_HI)) for n in names}
    fit = [n for n in names if cnt[n] >= min_n]
    if not fit:
        return s
    X = design(dishes, names, "frac")
    j = [names.index(n) for n in fit]
    jset = set(j)
    rest = [k for k in range(len(names)) if k not in jset]
    y = np.asarray(V) / np.array([sum(d.values()) for d in dishes])
    y = y - X[:, rest] @ np.array([s[names[k]] for k in rest])
    A, p = X[:, j], np.array([s[n] for n in fit])
    scale = max(float(np.median(np.abs(y))), 1e-6)
    w, sol = np.ones(len(y)), p
    for _ in range(iters):
        sw = np.sqrt(w)
        Aa = np.vstack([A * sw[:, None], np.sqrt(lam) * np.eye(len(j))])
        b = np.concatenate([y * sw, np.sqrt(lam) * p])
        sol = lsq_linear(Aa, b, bounds=(S_LO, S_HI), method="bvls").x
        r = np.abs(A @ sol - y) / scale
        w = np.where(r <= huber, 1.0, huber / np.maximum(r, 1e-12))
    s.update(dict(zip(fit, sol)))
    return s


def predict(dishes, V, s, names, how, typical=None, gdef=None):
    X = design(dishes, names, how, typical, gdef)
    return np.asarray(V) / (X @ np.array([s[n] for n in names]))


def cv_lambda(dishes, V, M, prior, names, min_n, folds=5, seed=0):
    idx = np.random.default_rng(seed).permutation(len(V))
    V, M = np.asarray(V), np.asarray(M)
    best, best_err, errs = LAM_GRID[0], np.inf, {}
    for lam in LAM_GRID:
        err = 0.0
        for f in range(folds):
            te = idx[f::folds]
            tr = np.setdiff1d(idx, te)
            s = fit_s([dishes[i] for i in tr], V[tr], prior, names, lam, min_n)
            err += np.abs(predict([dishes[i] for i in te], V[te], s, names, "frac") - M[te]).sum()
        errs[lam] = err / len(V)
        if err < best_err:
            best, best_err = lam, err
    return best, errs


def selfcheck():
    rng = np.random.default_rng(0)
    names = [f"i{k}" for k in range(20)]
    rho = rng.uniform(0.2, 1.5, 20)
    prior = {n: 1 / (r * rng.uniform(0.7, 1.3)) for n, r in zip(names, rho)}     # prior off by up to 30 %
    dishes, V = [], []
    for _ in range(800):
        ks = rng.choice(20, rng.integers(1, 5), replace=False)
        d = {names[k]: float(rng.uniform(20, 150)) for k in ks}
        dishes.append(d)
        V.append(sum(g / rho[names.index(n)] for n, g in d.items()) * rng.normal(1, 0.05))
    s = fit_s(dishes, np.array(V), prior, names, lam=0.3, min_n=10)
    err = np.array([abs(1 / s[n] / r - 1) for n, r in zip(names, rho)])
    perr = np.array([abs(1 / prior[n] / r - 1) for n, r in zip(names, rho)])
    print(f"selfcheck: median rho error fit {np.median(err):.3f} vs prior {np.median(perr):.3f}")
    assert np.median(err) < 0.05 and np.median(err) < np.median(perr) / 3
    print("selfcheck ok")


# ---------------------------------------------------------------- data

def one_volume(dish_dir, mask_dir):
    import cv2
    cv2.setNumThreads(1)
    from eval.nutrition5k import container_volume, process
    r = process(dish_dir, mask_dir)
    if "vol_dish" in r and "vol_hm_mask" in r:
        r["vol_container"] = container_volume(r)
    return r


def volumes(root, masks, cache, ids, workers):
    done = {}
    if cache.exists():
        done = {r["dish_id"]: r for r in map(json.loads, open(cache))}
    todo = [root / "imagery/realsense_overhead" / d for d in ids if d not in done]
    print(f"volumes: {len(done)} cached, {len(todo)} to compute", flush=True)
    if todo:
        with Pool(workers) as pool, open(cache, "a") as fh:
            for i, r in enumerate(pool.imap_unordered(partial(one_volume, mask_dir=masks), todo, chunksize=4)):
                done[r["dish_id"]] = r
                fh.write(json.dumps(r) + "\n")
                fh.flush()
                if i % 200 == 0:
                    print(f"  {i}/{len(todo)}", flush=True)
    return done


def mae_pct(pred, true):
    mae = float(np.mean(np.abs(pred - true)))
    return mae, 100 * mae / float(np.mean(true))


def ingredient_ids(root):
    out = {}
    for f in sorted((root / "metadata").glob("dish_metadata_cafe*.csv")):
        for row in csv.reader(open(f)):
            for i in range(6, len(row) - 6, 7):
                out[row[i + 1]] = row[i]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path, nargs="?")
    ap.add_argument("--masks", type=Path)
    ap.add_argument("--out", type=Path, default=Path("../results/n5k/density_fit"))
    ap.add_argument("--vol", default="vol_container")
    ap.add_argument("--min-n", type=int, default=10)
    ap.add_argument("--boot", type=int, default=100)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--selfcheck", action="store_true")
    a = ap.parse_args()
    if a.selfcheck or not a.root:
        return selfcheck()

    from eval.density import IngredientDensity, choose_lambda
    from eval.nutrition5k import is_bowl, read_metadata, read_split
    from foodscan.density_table import DensityTable

    a.out.mkdir(parents=True, exist_ok=True)
    meta = read_metadata(a.root)
    split = {k: read_split(a.root, f"depth_{k}_ids") for k in ("train", "test")}
    img = a.root / "imagery/realsense_overhead"
    ids = [d for k in split for d in split[k] if (img / d / "depth_raw.png").exists() and d in meta]
    vol = volumes(a.root, a.masks, a.out / "per_dish_vol.jsonl", ids, a.workers)

    def rows(ds):
        out = []
        for d in ds:
            r = vol.get(d)
            if r is None or "error" in r or a.vol not in r or not np.isfinite(r[a.vol]):
                continue
            g = defaultdict(float)
            for n, x in meta[d]["ingredients"]:
                g[n] += x
            if sum(g.values()) <= 0:
                continue
            out.append(dict(id=d, V=r[a.vol], M=meta[d]["mass"], ing=dict(g), bowl=is_bowl(r)))
        return out
    tr, te = rows(split["train"]), rows(split["test"])
    print(f"train {len(tr)}, test {len(te)} dishes with volume ({a.vol})", flush=True)

    names = sorted({n for r in tr + te for n in r["ing"]})
    table = DensityTable()
    match = {n: table.match(n) for n in names}
    rho_usda = {n: (m[0].bulk if m[0] else table.global_median) for n, m in match.items()}
    prior = {n: 1 / rho_usda[n] for n in names}

    col = lambda rs, k: np.array([r[k] for r in rs])                       # noqa: E731
    D_tr, V_tr, M_tr = [r["ing"] for r in tr], col(tr, "V"), col(tr, "M")
    D_te, V_te, M_te = [r["ing"] for r in te], col(te, "V"), col(te, "M")
    gr = defaultdict(list)
    for d in D_tr:
        for n, x in d.items():
            gr[n].append(x)
    typical = {n: float(np.median(x)) for n, x in gr.items()}
    gdef = float(np.median([x for v in gr.values() for x in v]))
    cnt = Counter(n for d in D_tr for n in d)

    # ---- lambda by 5-fold CV on train (the test split is not touched before this point)
    ok = V_tr > 1
    Dk, Vk, Mk = [d for d, k in zip(D_tr, ok) if k], V_tr[ok], M_tr[ok]
    lam, cv_err = cv_lambda(Dk, Vk, Mk, prior, names, a.min_n)
    print(f"CV lambda {lam}, cv MAE g {cv_err}", flush=True)
    s_fit = fit_s(Dk, Vk, prior, names, lam, a.min_n)

    # ---- bootstrap CI on rho_fit
    rng = np.random.default_rng(1)
    boots = []
    for b in range(a.boot):
        i = rng.integers(0, len(Vk), len(Vk))
        sb = fit_s([Dk[j] for j in i], Vk[i], prior, names, lam, a.min_n)
        boots.append([1 / sb[n] for n in names])
        if b % 20 == 0:
            print(f"  boot {b}/{a.boot}", flush=True)
    boots = np.array(boots)
    ci = {n: (np.percentile(boots[:, j], 2.5), np.percentile(boots[:, j], 97.5)) for j, n in enumerate(names)} if a.boot else {}

    # ---- single test-split evaluation
    s_usda = {n: float(np.clip(prior[n], S_LO, S_HI)) for n in names}
    res = {}
    dens = float(np.median(Mk / Vk))
    res["a_global_density"] = mae_pct(dens * V_te, M_te)
    # scalar correction of the USDA prior (the "correction factor" form), global and per container type
    pu_tr = predict(D_tr, V_tr, s_usda, names, "frac")
    k_glob = float(np.median(Mk / pu_tr[ok]))
    bowl_tr = col(tr, "bowl")
    k_ct = {b: float(np.median((M_tr / pu_tr)[ok & (bowl_tr == b)])) for b in (True, False)}
    k_te = np.where(col(te, "bowl"), k_ct[True], k_ct[False])
    for how in ("frac", "names"):
        pu = predict(D_te, V_te, s_usda, names, how, typical, gdef)
        pf = predict(D_te, V_te, s_fit, names, how, typical, gdef)
        res[f"b_usda_{how}"] = mae_pct(pu, M_te)
        res[f"b2_usda_x_scalar_{how}"] = mae_pct(k_glob * pu, M_te)
        res[f"b3_usda_x_scalar_by_container_{how}"] = mae_pct(k_te * pu, M_te)
        res[f"c_fitted_{how}"] = mae_pct(pf, M_te)
        items = [list(d.items()) for d in Dk]
        m = IngredientDensity(choose_lambda(Vk, Mk, items, how)).fit(Vk, Mk, items)
        res[f"d_repo_ridge_to_global_{how}"] = mae_pct(m.predict_mass(V_te, [list(d.items()) for d in D_te], how), M_te)

    # ---- bias of the USDA prior
    fitted = [n for n in names if cnt[n] >= a.min_n]
    ratio = {n: (1 / s_fit[n]) / rho_usda[n] for n in fitted}                  # rho_fit / rho_usda
    pf_tr = predict(D_tr, V_tr, s_fit, names, "frac")
    dish_ratio = (pf_tr / pu_tr)[ok]                                          # rho_d,fit / rho_d,usda
    rv = list(ratio.values())
    bias = {
        "n_fitted": len(fitted), "n_names": len(names), "lambda": lam, "min_n": a.min_n,
        "ingredient_median_ratio_fit_over_usda": float(np.median(rv)),
        "ingredient_geomean_ratio": float(np.exp(np.mean(np.log(rv)))),
        "ingredient_ratio_p10_p90": [float(np.percentile(rv, q)) for q in (10, 90)],
        "frac_ingredients_denser_than_usda": float(np.mean([r > 1 for r in rv])),
        "dish_effective_density_median_ratio_train": float(np.median(dish_ratio)),
        "usda_prior_mass_median_pred_over_true_train": float(np.median(pu_tr[ok] / Mk)),
        "scalar_correction_global": k_glob,
        "scalar_correction_bowl": k_ct[True], "scalar_correction_plate": k_ct[False],
        "n_train_bowl": int((bowl_tr & ok).sum()), "n_train_plate": int((~bowl_tr & ok).sum()),
    }

    # ---- outputs
    inv = ingredient_ids(a.root)
    out_rows = []
    for n in sorted(names, key=lambda n: -cnt[n]):
        f = n in ratio
        out_rows.append(dict(ingredient_id=inv.get(n, ""), ingredient=n, n_dishes=cnt[n], total_g=round(sum(gr.get(n, [0])), 1),
                             rho_usda=round(rho_usda[n], 4), usda_match=match[n][1], usda_row=getattr(match[n][0], "food", ""),
                             rho_fit=round(1 / s_fit[n], 4),
                             ci_lo=round(ci[n][0], 4) if f and ci else "", ci_hi=round(ci[n][1], 4) if f and ci else "",
                             ratio_fit_over_usda=round(ratio[n], 3) if f else "", fitted=int(f)))
    with open(a.out / "densities_fitted.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out_rows[0]))
        w.writeheader()
        w.writerows(out_rows)
    top = sorted((r for r in out_rows if r["fitted"]), key=lambda r: -abs(np.log(r["ratio_fit_over_usda"])))[:10]
    json.dump({"volume": a.vol, "n_train": len(tr), "n_test": len(te), "cv_mae_g_by_lambda": {str(k): v for k, v in cv_err.items()},
               "test": {k: {"mae_g": v[0], "mae_pct": v[1]} for k, v in res.items()}, "bias": bias,
               "top10_most_corrected": top}, open(a.out / "summary.json", "w"), indent=2)

    def cell(k):
        return f"{res[k][0]:.1f} g / {res[k][1]:.1f} %"
    L = [f"# Nutrition5k fitted ingredient densities ({a.vol}, SAM 3 masks)", "",
         f"Train {len(tr)} dishes (fit; lambda={lam} by 5-fold CV), test {len(te)} dishes (scored once). "
         f"{len(fitted)} of {len(names)} ingredients fitted (>= {a.min_n} train dishes), the rest keep the USDA prior.", "",
         "## Test mass MAE (% of mean true mass)", "", "| estimator | true fractions | names + typical fractions |", "|---|---|---|",
         f"| (a) one global density ({dens:.3f} g/ml) | {cell('a_global_density')} | - |",
         f"| (b) USDA prior | {cell('b_usda_frac')} | {cell('b_usda_names')} |",
         f"| (b2) USDA x one scalar ({k_glob:.2f}) | {cell('b2_usda_x_scalar_frac')} | {cell('b2_usda_x_scalar_names')} |",
         f"| (b3) USDA x scalar per container (bowl {k_ct[True]:.2f}, plate {k_ct[False]:.2f}) | {cell('b3_usda_x_scalar_by_container_frac')} | {cell('b3_usda_x_scalar_by_container_names')} |",
         f"| (c) fitted | {cell('c_fitted_frac')} | {cell('c_fitted_names')} |",
         f"| (d) repo `eval.density` (ridge to global) | {cell('d_repo_ridge_to_global_frac')} | {cell('d_repo_ridge_to_global_names')} |", "",
         "## USDA bias", "",
         f"- ingredient median rho_fit/rho_usda {bias['ingredient_median_ratio_fit_over_usda']:.2f} "
         f"(p10-p90 {bias['ingredient_ratio_p10_p90'][0]:.2f}-{bias['ingredient_ratio_p10_p90'][1]:.2f}); "
         f"{100 * bias['frac_ingredients_denser_than_usda']:.0f} % of ingredients fit denser than USDA.",
         f"- dish effective density, median fit/usda {bias['dish_effective_density_median_ratio_train']:.2f}; "
         f"USDA prior predicts {100 * (bias['usda_prior_mass_median_pred_over_true_train'] - 1):+.0f} % mass (median, train).",
         "", "## Top 10 most corrected", "", "| ingredient | n | rho_usda | rho_fit | 95 % CI | ratio |", "|---|---|---|---|---|---|"]
    L += [f"| {r['ingredient']} | {r['n_dishes']} | {r['rho_usda']:.2f} | {r['rho_fit']:.2f} | {r['ci_lo']}-{r['ci_hi']} | {r['ratio_fit_over_usda']:.2f} |" for r in top]
    (a.out / "summary.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
