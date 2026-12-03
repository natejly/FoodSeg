"""corrfit step 2/4 extras on the pooled (v1 + v2) nightgen table.

    python corrfit_extra.py --main main_items.csv --out results/corrfit/extra

(a) Pre-declared protocol numbers on held-out by recipe: models fitted on TRAIN (selection rule of corrfit_fit on VAL), scored on the held-out ('test') rows split by recipe.
(b) POST HOC (declared as such, after the held-out numbers were seen): selection by leave-category-out CV on TRAIN+VAL (27 categories, more than VAL's 6), then refit on TRAIN+VAL and
    score held-out.  This is descriptive: the pre-declared choice is (a).
(c) Decomposition on held-out: paired delta of each model vs bias_global, vs two_param (is the learned correction more than a global / 2-parameter correction?).
(d) 80 % interval coverage on held-out for the TRAIN+VAL refit (conformal from grouped-CV residuals on TRAIN+VAL, CQR when quantile heads exist).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import corrfit_fit as C  # noqa: E402

MODELS = ["none", "bias_global", "bias_kind", "two_param", "small_gbm", "frozen_recipe_refit"]


def fit_all(train: pd.DataFrame, names=MODELS, cal="cv"):
    out = {}
    for n in names:
        f = C.factory(n, features=list(C.SMALL_FEATURES)) if n == "small_gbm" else C.factory(n)
        out[n], _ = C.fit_with_calibration(f, train, cal)
    return out


def cv_select(df: pd.DataFrame, names=MODELS, k: int = 5) -> dict:
    """Leave-category-group-out CV mean per-item APE on df (no bootstrap), selection with the same tie rule as corrfit_fit.select_model."""
    sc = {}
    for n in names:
        f = C.factory(n, with_q=False, features=list(C.SMALL_FEATURES)) if n == "small_gbm" else C.factory(n, with_q=False)
        o = C.grouped_oof(f, df, "category", k)
        ok = np.isfinite(o["yhat"])
        pred = df["geom_vol_ml"].to_numpy(float)[ok] * np.exp(o["yhat"][ok])
        sc[n] = float(np.mean(np.abs(pred / df["true_vol_ml"].to_numpy(float)[ok] - 1)) * 100)
    best = "none"
    for n in C.COMPLEXITY:
        if n in sc and sc[n] < sc[best] - C.TIE_TOL_PP:
            best = n
    return {"scores": sc, "selected": best}


def category_boot(df: pd.DataFrame, yhats: dict, ref: str = "none", B: int = 2000, seed: int = 0) -> dict:
    """Bootstrap over food CATEGORIES (the unit that differs between train and held-out): resample categories with replacement, mean per-item APE over the drawn categories' items,
    paired delta vs ref.  Wider than the scene bootstrap because there are only ~9 held-out categories."""
    cats = np.array(sorted(df["category"].unique()))
    idx = {c: np.where(df["category"].to_numpy() == c)[0] for c in cats}
    ape = {m: np.abs(df["geom_vol_ml"].to_numpy(float) * np.exp(np.asarray(y, float)) / df["true_vol_ml"].to_numpy(float) - 1) * 100 for m, y in yhats.items()}
    rng = np.random.default_rng(seed)
    draws = []
    for _ in range(B):
        pick = rng.integers(0, len(cats), len(cats))
        rows = np.concatenate([idx[cats[i]] for i in pick])
        draws.append({m: a[rows].mean() for m, a in ape.items()})
    out = {"n_categories": int(len(cats))}
    for m in yhats:
        v = np.array([d[m] for d in draws])
        r = {"est": float(ape[m].mean()), "lo": float(np.percentile(v, 2.5)), "hi": float(np.percentile(v, 97.5))}
        if m != ref:
            dd = v - np.array([d[ref] for d in draws])
            r.update(delta=float(ape[m].mean() - ape[ref].mean()), dlo=float(np.percentile(dd, 2.5)), dhi=float(np.percentile(dd, 97.5)), p_better=float((dd < 0).mean()))
        out[m] = r
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--main", required=True)
    ap.add_argument("--B", type=int, default=2000)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    df = C.load_items(a.main)
    tr, va, te = (C.split_df(df, s) for s in ("train", "val", "test"))
    res: dict = {"n": {"train": len(tr), "val": len(va), "test": len(te)}}
    # (a) TRAIN fit, held-out by recipe
    fa = fit_all(tr)
    res["train_fit_test_by_recipe"] = {}
    for rc, d in [("pooled", te)] + [(r, te[te["recipe"] == r].reset_index(drop=True)) for r in sorted(te["recipe"].unique())]:
        b = C.Boot(d["scene"], a.B, 0)
        yh = {n: m.predict(d) for n, m in fa.items()}
        res["train_fit_test_by_recipe"][rc] = {"scores": C.score_models(d, yh, b, "none"),
                                               "refit_vs_bias_global": C.paired_delta(d, yh["frozen_recipe_refit"], yh["bias_global"], b),
                                               "refit_vs_two_param": C.paired_delta(d, yh["frozen_recipe_refit"], yh["two_param"], b),
                                               "small_gbm_vs_bias_global": C.paired_delta(d, yh["small_gbm"], yh["bias_global"], b),
                                               "refit_vs_small_gbm": C.paired_delta(d, yh["frozen_recipe_refit"], yh["small_gbm"], b)}
    yh_a = {n: m.predict(te) for n, m in fa.items()}
    fz = C.make_model("frozen_old", ckpt=C.DEFAULT_CKPT).fit(tr) if Path(C.DEFAULT_CKPT).exists() else None
    if fz is not None:
        yh_a["frozen_old"] = fz.predict(te)
    res["category_boot_trainfit_test"] = category_boot(te, yh_a)
    # (b) post hoc: CV selection on TRAIN+VAL, refit, held-out
    tv = pd.concat([tr, va], ignore_index=True)
    res["posthoc_cv_trainval"] = cv_select(tv)
    fb = fit_all(tv)
    b = C.Boot(te["scene"], a.B, 0)
    yh = {n: m.predict(te) for n, m in fb.items()}
    res["category_boot_trainvalfit_test"] = category_boot(te, yh)
    res["trainval_fit_test"] = {"scores": C.score_models(te, yh, b, "none"), "n_categories_fit": int(tv["category"].nunique())}
    res["trainval_fit_test"]["refit_vs_bias_global"] = C.paired_delta(te, yh["frozen_recipe_refit"], yh["bias_global"], b)
    # (d) intervals
    res["intervals_test_trainval_fit"] = {}
    for n in ("bias_global", "small_gbm", "frozen_recipe_refit"):
        r = {}
        for meth in ("conformal", "cqr", "quantile"):
            try:
                lo, hi = fb[n].interval(te, meth)
            except RuntimeError:
                continue
            r[meth] = C.interval_report(te, lo, hi, b)
        res["intervals_test_trainval_fit"][n] = r
    # per-kind breakdown of the held-out error (refit vs none), descriptive
    pk = {}
    for k, d in te.groupby("kind"):
        d = d.reset_index(drop=True)
        if len(d) < 15:
            continue
        bk = C.Boot(d["scene"], a.B, 0)
        yk = {n: fb[n].predict(d) for n in ("none", "bias_global", "frozen_recipe_refit")}
        pk[k] = C.score_models(d, yk, bk, "none")
    res["trainval_fit_test_by_kind"] = pk
    o = Path(a.out)
    o.mkdir(parents=True, exist_ok=True)
    (o / "extra.json").write_text(json.dumps(C._jsonable(res), indent=1))
    L = ["# corrfit extras", f"rows {res['n']}", ""]
    for rc, v in res["train_fit_test_by_recipe"].items():
        L.append(C.score_table(v["scores"], f"(a) TRAIN fit -> held-out, recipe {rc}"))
        L.append("")
        L.append("paired deltas (pp, mean per-item APE; negative = first model better): " + json.dumps({k: {x: round(y, 2) for x, y in v[k].items() if x in ("delta", "lo", "hi")} for k in v if k != "scores"}))
        L.append("")
    L.append("Category-clustered bootstrap (resample the held-out categories), TRAIN fit: " + json.dumps({m: {k: round(x, 2) for k, x in v.items()} for m, v in res["category_boot_trainfit_test"].items() if isinstance(v, dict)}))
    L.append("")
    L.append("Category-clustered bootstrap, TRAIN+VAL refit: " + json.dumps({m: {k: round(x, 2) for k, x in v.items()} for m, v in res["category_boot_trainvalfit_test"].items() if isinstance(v, dict)}))
    L.append("")
    L.append(f"(b) POST HOC CV selection on TRAIN+VAL: {json.dumps(res['posthoc_cv_trainval'])}")
    L.append("")
    L.append(C.score_table(res["trainval_fit_test"]["scores"], "(b) TRAIN+VAL refit -> held-out (pooled)"))
    L.append("")
    L.append(C.interval_table(res["intervals_test_trainval_fit"], "(d) 80 % intervals on held-out, TRAIN+VAL refit"))
    for k, sc in pk.items():
        L.append(C.score_table(sc, f"held-out by shape kind: {k} (TRAIN+VAL refit)"))
    (o / "extra.md").write_text("\n".join(L))
    print("posthoc selection", res["posthoc_cv_trainval"])


if __name__ == "__main__":
    main()
