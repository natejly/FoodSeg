"""Tests of eval.corrfit_fit on synthetic items with a planted global bias + kind effect (+ optional log-volume slope).

Run: cd pipeline && /tmp/volmodel-venv/bin/python -m pytest tests/test_corrfit_fit.py   (needs numpy, pandas, scikit-learn, scipy)
"""
import numpy as np
import pandas as pd
import pytest

from eval import corrfit_fit as C

KINDS = ["bulky", "elongated", "floret", "flat", "piece"]
KIND_EFF = {"bulky": 0.00, "elongated": 0.20, "floret": -0.15, "flat": 0.35, "piece": -0.05}
B0 = -0.25                    # planted global bias (log scale)
SLOPE = 0.0


def make_items(n_scenes=120, n_cat=30, seed=0, slope=SLOPE, noise=0.12, b0=B0):
    rng = np.random.default_rng(seed)
    cat_kind = {f"cat{c}": KINDS[c % len(KINDS)] for c in range(n_cat)}
    rows = []
    for s in range(n_scenes):
        split = ("train", "val", "test")[0 if s % 5 < 3 else (1 if s % 5 == 3 else 2)]
        for j in range(rng.integers(2, 5)):
            c = f"cat{rng.integers(0, n_cat)}"
            kind = cat_kind[c]
            geom = float(np.exp(rng.normal(4.0, 0.7)))
            y = b0 + KIND_EFF[kind] + slope * (np.log(geom) - 4.0) + rng.normal(0, noise)
            rows.append({"scene": f"s{s}", "split": split, "recipe": "v1", "item_id": j, "name": c + "_" + str(rng.integers(0, 2)), "category": c, "kind": kind,
                         "dish": ["plate", "bowl"][s % 2], "true_vol_ml": geom * np.exp(y), "geom_vol_ml": geom, "y": y})
    df = pd.DataFrame(rows)
    for k in KINDS:
        df[f"f_kind_{k}"] = (df["kind"] == k).astype(float)
    df["f_log_v_pipe"] = np.log(df["geom_vol_ml"])
    df["f_footprint_cm2"] = rng.uniform(5, 40, len(df))
    df["f_height_mm"] = rng.uniform(5, 40, len(df))
    df["f_noise1"] = rng.normal(size=len(df))
    return C.prepare(df)


@pytest.fixture(scope="module")
def df():
    return make_items()


@pytest.fixture(scope="module")
def tr(df):
    return C.split_df(df, "train")


def test_none_and_bias_global_recover_global_bias(tr):
    assert np.all(C.make_model("none").fit(tr).predict(tr) == 0)
    mean_y = tr["y"].mean()
    for stat in ("median", "mean"):
        m = C.make_model("bias_global", stat=stat).fit(tr)
        assert abs(m.predict(tr)[0] - mean_y) < 0.05
    assert abs(C.make_model("bias_global").fit(tr).predict(tr)[0] - (B0 + np.mean([KIND_EFF[k] for k in tr["kind"]]))) < 0.06


def test_bias_kind_recovers_kind_effects(tr):
    m = C.make_model("bias_kind", lam=0.5).fit(tr)
    for k in KINDS:
        assert abs(m.bg[k] - (B0 + KIND_EFF[k])) < 0.06
    # shrinkage: huge lam -> global bias
    g = C.make_model("bias_kind", lam=1e9).fit(tr)
    assert max(abs(v - g.b0) for v in g.bg.values()) < 1e-3
    # unseen kind falls back to the global bias
    d = tr.head(3).copy()
    d["kind"] = "unseen"
    assert np.allclose(m.predict(d), m.b0)


def test_bias_dish_runs(tr):
    m = C.make_model("bias_dish").fit(tr)
    assert set(m.bg) == {"plate", "bowl"}


def test_two_param_recovers_slope():
    d = make_items(n_scenes=300, slope=-0.3, seed=3)
    m = C.make_model("two_param").fit(d)
    a, b = m.coef_ab()
    assert abs(b - (-0.3)) < 0.04
    mean_log = np.log(d["geom_vol_ml"]).mean()
    assert abs((a + b * mean_log) - d["y"].mean()) < 0.03       # passes through the data mean
    mr = C.make_model("two_param", robust=True).fit(d)
    assert abs(mr.coef_ab()[1] - (-0.3)) < 0.05


def test_flexible_models_learn_kind_effect(df, tr):
    va = C.split_df(df, "val")
    base = np.mean((va["y"] - C.make_model("bias_global").fit(tr).predict(va)) ** 2)
    for name in ("small_ridge", "small_gbm", "frozen_recipe_refit"):
        m = C.make_model(name, features=C.SMALL_FEATURES) if name.startswith("small") else C.make_model(name)
        m.fit(tr)
        p = m.predict(va)
        mse = np.mean((va["y"] - p) ** 2)
        assert mse < 0.7 * base, (name, mse, base)           # kind effect is the signal; global bias alone cannot get there
        for k in ("flat", "floret"):                         # recovered kind levels
            sel = (va["kind"] == k).to_numpy()
            assert abs(p[sel].mean() - (B0 + KIND_EFF[k])) < 0.1, (name, k)


def test_small_gbm_monotone_constraint_respected():
    rng = np.random.default_rng(1)
    d = make_items(n_scenes=200, seed=5)
    d["f_d_hidden_frac"] = rng.uniform(0, 1, len(d))
    d["y"] = d["y"] + 0.8 * d["f_d_hidden_frac"] + rng.normal(0, 0.3, len(d))
    m = C.make_model("small_gbm").fit(d)
    probe = d.head(1).loc[d.head(1).index.repeat(25)].reset_index(drop=True)
    probe["f_d_hidden_frac"] = np.linspace(0, 1, 25)
    p = m.predict(probe)
    assert np.all(np.diff(p) >= -1e-9) and p[-1] > p[0]


def test_cv_is_grouped_by_category_and_scene(tr):
    folds = C.grouped_folds(tr, "category", 5)
    assert len(folds) == 5
    seen = []
    for a, b in folds:
        ca, cb = set(tr["category"].iloc[a]), set(tr["category"].iloc[b])
        assert not (ca & cb), "category leaks between train and test fold"
        assert not (set(tr["scene"].iloc[a]) & set(tr["scene"].iloc[b])), "scene leaks"
        seen += list(b)
    assert sorted(seen) == list(range(len(tr)))              # every row tested exactly once
    oof = C.grouped_oof(C.factory("bias_kind"), tr, "category", 5)
    assert np.isfinite(oof["yhat"]).all()


def test_cv_oof_prediction_never_uses_own_category():
    # category-specific offsets can only be predicted in-sample: OOF error must exceed in-sample error for a category-memorising model
    rng = np.random.default_rng(0)
    d = make_items(n_scenes=150, seed=2)
    off = {c: rng.normal(0, 0.5) for c in d["category"].unique()}
    d["y"] = d["category"].map(off) + rng.normal(0, 0.05, len(d))
    d["true_vol_ml"] = d["geom_vol_ml"] * np.exp(d["y"])

    class CatMean(C.CorrModel):
        name = "catmean"

        def _fit(self, df):
            self.m = df.groupby("category")["y"].mean().to_dict()
            self.g = df["y"].mean()
            self._fit_resid_q(df)

        def _predict(self, df):
            return np.array([self.m.get(c, self.g) for c in df["category"]])

    ins = np.mean((d["y"] - CatMean().fit(d).predict(d)) ** 2)
    oof = C.grouped_oof(CatMean, d, "category", 5)
    ok = np.isfinite(oof["yhat"])
    assert np.mean((d["y"][ok] - oof["yhat"][ok]) ** 2) > 20 * ins


def test_bootstrap_weighted_median_matches_naive():
    rng = np.random.default_rng(0)
    scenes = np.repeat([f"s{i}" for i in range(12)], 4)
    v = rng.normal(size=len(scenes))
    b = C.Boot(scenes, B=50, seed=3)
    s = b.sidx(scenes)
    med = b.median(v, s)
    mean = b.mean(v, s)
    for i in (0, 7, 31):
        idx = np.concatenate([np.flatnonzero(s == k).repeat(int(b.W[i, k])) for k in range(b.S)])
        vals = np.sort(v[idx])
        cw = np.cumsum(np.ones(len(vals)))
        naive = vals[np.argmax(cw >= 0.5 * len(vals))]
        assert med[i] == naive
        assert abs(mean[i] - v[idx].mean()) < 1e-12


def test_bootstrap_deterministic_and_paired(df, tr):
    va = C.split_df(df, "val")
    m = C.make_model("bias_global").fit(tr)
    sc = C.score_models(va, {"none": np.zeros(len(va)), "bias_global": m.predict(va)}, B=300, seed=1)
    sc2 = C.score_models(va, {"none": np.zeros(len(va)), "bias_global": m.predict(va)}, B=300, seed=1)
    assert sc == sc2
    e = sc["bias_global"]["item_mape"]
    assert e["delta"] < 0 and e["dhi"] < 0               # planted bias of -0.25 + kind: global bias correction clearly helps
    assert sc["bias_global"]["n"]["item"] == len(va) and sc["none"]["n"]["scenes"] == va["scene"].nunique()
    assert "delta" not in sc["none"]["item_mape"]
    # true < geom on average (planted y < 0), so the uncorrected prediction overestimates: signed mean error clearly positive
    assert sc["none"]["item_signed_mean"]["est"] > 10


def test_bootstrap_ci_contains_truth():
    # population truth of the 'none' mean per-item APE from a very large sample; CIs from small samples should cover it in most replications
    big = make_items(n_scenes=3000, seed=99)
    truth = float(np.mean(100 * np.abs(np.exp(-big["y"]) - 1)))
    hit = 0
    reps = 40
    for r in range(reps):
        d = make_items(n_scenes=60, seed=1000 + r)
        sc = C.score_models(d, {"none": np.zeros(len(d))}, B=300, seed=0)["none"]["item_mape"]
        hit += sc["lo"] <= truth <= sc["hi"]
    assert hit / reps >= 0.8        # nominal 95 %, 40 replications


def test_conformal_and_quantile_coverage():
    d = make_items(n_scenes=400, seed=11)
    tr_, va_, te_ = (C.split_df(d, s) for s in ("train", "val", "test"))
    for name in ("bias_kind", "two_param", "small_gbm"):
        m, _ = C.fit_with_calibration(C.factory(name), tr_, "cv", None, "category", 5)
        for meth in ("conformal", "cqr"):
            lo, hi = m.interval(te_, meth)
            rep = C.interval_report(te_, lo, hi, B=200)
            assert 0.72 <= rep["coverage"] <= 0.90, (name, meth, rep)
            assert rep["mean_width_log"] > 0
        lo, hi = m.interval(te_, "quantile")
        assert 0.6 <= C.interval_report(te_, lo, hi, B=200)["coverage"] <= 0.95
        mv, _ = C.fit_with_calibration(C.factory(name), tr_, "val", va_, "category", 5)
        lo, hi = mv.interval(te_, "conformal")
        assert 0.72 <= C.interval_report(te_, lo, hi, B=200)["coverage"] <= 0.90


def test_conformal_q_finite_sample():
    s = np.arange(1, 10, dtype=float)                    # n = 9, alpha 0.2 -> k = ceil(10 * 0.8) = 8 -> the 8th smallest score
    assert C.conformal_q(s, 0.2) == 8.0


def test_selection_rule_ties_to_simpler():
    mk = lambda v: {"item_mape": {"est": v}}               # noqa: E731
    sc = {"none": mk(40.0), "bias_global": mk(20.0), "bias_kind": mk(19.8), "small_gbm": mk(19.7), "frozen_recipe_refit": mk(15.0)}
    r = C.select_model(sc, tie_tol=0.5)
    assert r["selected"] == "frozen_recipe_refit"
    sc["frozen_recipe_refit"] = mk(19.6)
    assert C.select_model(sc, tie_tol=0.5)["selected"] == "bias_global"


def test_learning_curve_and_diagnostics(df, tr):
    va = C.split_df(df, "val")
    lc = C.learning_curve(tr, {"val": va}, {"bias_global": C.factory("bias_global"), "bias_kind": C.factory("bias_kind")}, "scenes", fracs=(0.2, 1.0), repeats=2)
    assert set(lc["frac"]) == {0.2, 1.0} and lc["n_units"].max() == tr["scene"].nunique()
    lg = C.learning_curve(tr, {"val": va}, {"bias_kind": C.factory("bias_kind")}, "groups", fracs=(0.3, 1.0), repeats=2)
    assert lg[lg.frac == 0.3]["n_units"].iloc[0] < tr["category"].nunique()
    assert len(C.summarize_curve(lc)) == 4
    ve = C.variance_explained(tr, {"val": va}, k=3)
    assert ve["bias_global"]["oof_train"]["r2_centered"] < 0.05
    assert ve["bias_kind"]["val"]["r2_centered"] > 0.4      # kind carries the planted signal
    assert ve["two_param"]["val"]["r2_centered"] < ve["bias_kind"]["val"]["r2_centered"]
    full = C.make_model("frozen_recipe_refit", with_q=False).fit(tr)
    imp = C.permutation_importance(full, va, repeats=2)
    assert imp[0]["feature"].startswith("f_kind_")


def test_frozen_old_scores_only_and_gates():
    if not C.DEFAULT_CKPT.exists():
        pytest.skip("checkpoint missing")
    m = C.make_model("frozen_old")
    assert m.refit is False
    cols = m.bundle.cols
    rng = np.random.default_rng(0)
    d = make_items(n_scenes=40, seed=7)
    for c in cols:
        if f"f_{c}" not in d.columns:
            d[f"f_{c}"] = rng.normal(size=len(d))
    d["f_s_n_items"] = d.groupby("scene")["scene"].transform("size").astype(float)
    p0 = m.fit(d).predict(d)
    assert np.allclose(p0, m.fit(d.sample(frac=0.5, random_state=0)).predict(d))      # fit is a no-op: no refit
    g = m.gate(d)
    assert g.all() and np.isfinite(p0).all() and p0.std() > 0
    d1 = d.copy()
    d1["f_s_n_items"] = 1.0
    assert np.all(m.predict(d1) == 0)                     # single-item scans stay at the geometric volume
    lo, hi = m.interval(d, "cqr")
    assert np.all(hi > lo)


def test_cli_end_to_end(tmp_path):
    d = make_items(n_scenes=90, seed=4)
    p = tmp_path / "items.csv"
    d.to_csv(p, index=False)
    out = tmp_path / "out"
    C.main(["--items", str(p), "--out", str(out), "--B", "100", "--lc-repeats", "1", "--models", "none,bias_global,bias_kind,two_param,small_gbm,frozen_recipe_refit"])
    import json
    r = json.loads((out / "v1" / "results.json").read_text())
    assert r["selection"]["selected"] in C.COMPLEXITY
    assert r["selection"]["selected"] != "none"
    assert "frozen_recipe_refit" in r["val"] and "test" in r and "learning_curve" in r
    assert (out / "v1" / "report.md").read_text().startswith("# corrfit")
