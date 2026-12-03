"""Tests of eval.corrfit_dual_fit on synthetic data (planted two-estimator structure)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "eval"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import corrfit_dual_fit as D  # noqa: E402


def synth(n_fam=8, per=40, seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    sc = 0
    for f in range(n_fam):
        kind = ["bulky", "flat", "piece", "elongated"][f % 4]
        for i in range(per):
            true = float(rng.uniform(30, 250))
            path_plane = int(rng.random() < 0.3)
            vc = true * np.exp(rng.normal(0.25, 0.05))          # carve over-estimates
            vp = true * np.exp(rng.normal(-0.10, 0.05))         # plane closing under-estimates
            stock = vp if path_plane else vc
            rows.append(dict(scene=f"s{sc // 2}", family=f"fam{f}", category=f"fam{f}", kind=kind, dish="plate" if f % 2 else "bowl", split="train", recipe="v1", name=f"n{f}",
                             true_vol_ml=true, geom_vol_ml=stock, y=np.log(true / stock), dual_v_stock=stock, dual_v_carve=vc, dual_v_plane=vp, dual_v_env=vc * 1.1,
                             dual_path_plane=path_plane, dual_carve_raw=vc * 1.02, dual_carve_model=vc * 1.01, dual_hidden=0.02 * vc, dual_hf_convexity=rng.uniform(.6, .9),
                             dual_hf_fullness=rng.uniform(.4, .8), dual_hf_contact=rng.uniform(.5, 1), dual_hf_aspect=rng.uniform(.2, 1), f_footprint_cm2=rng.uniform(10, 60),
                             f_height_mm=rng.uniform(10, 50), f_s_carve_used=float(1 - path_plane), f_s_ds_rev=float(f % 2 == 0), f_hf_aspect=rng.uniform(.2, 1)))
            sc += 1
    return D.add_dual_features(pd.DataFrame(rows))


def test_dual_features_defined():
    d = synth()
    for c in ("f_dual_log_vc", "f_dual_log_vp", "f_dual_lr_cp", "f_dual_path_plane", "f_dual_hidden_frac", "f_dual_hf_convexity"):
        assert c in d.columns and np.isfinite(d[c]).all()
    assert abs(d["f_dual_lr_cp"].mean() - 0.35) < 0.1


def test_blend_dual_beats_stock_blend_and_is_nonnegative():
    d = synth()
    tr, te = d[d.family != "fam0"], d[d.family == "fam0"]
    for n in ("blend_stock", "blend_dual", "blend_path"):
        yh = D.fit_predict(n, tr, te)
        assert np.isfinite(yh).all()
    m = D.Blend().fit(tr.reset_index(drop=True))
    assert (m.g[1] >= 0).all()
    e = {n: D.ape(te, D.fit_predict(n, tr, te)).mean() for n in ("none", "bias_global", "blend_stock", "blend_dual")}
    assert e["blend_dual"] < e["blend_stock"] < e["none"]
    assert e["blend_dual"] < e["bias_global"]


def test_guard_reverts_to_global_bias_outside_the_box():
    d = synth()
    g = D.Guard(D.make("small_gbm_dual")[0]()).fit(d.reset_index(drop=True))
    far = d.iloc[:5].copy()
    far["f_footprint_cm2"] = 1e4
    assert np.allclose(g.lam(far), 0.0)
    assert np.allclose(g.predict(far), g.b)
    med = d.iloc[:3].copy()
    for c in ("f_footprint_cm2", "f_height_mm", "f_dual_hf_aspect", "f_dual_hf_convexity", "f_dual_hf_fullness", "f_dual_log_vc"):
        med[c] = d[c].median()
    med["geom_vol_ml"] = d["geom_vol_ml"].median()
    assert (g.lam(med) > 0.99).all()


def test_label_modes():
    d = synth()
    d["f_kindfeat"] = d["kind"].map({"bulky": 0, "flat": 1, "piece": 2, "elongated": 3}).astype(float) + np.random.default_rng(1).normal(0, .05, len(d))
    tr, te = d[d.family.isin([f"fam{i}" for i in range(6)])], d[~d.family.isin([f"fam{i}" for i in range(6)])]
    a, b = D.with_labels(tr, te, "none")
    assert set(a["kind"]) == {"na"} and set(b["dish"]) == {"na"}
    a, b = D.with_labels(tr, te, "pred")
    assert (b["kind"] == te["kind"]).mean() > 0.9              # kind is encoded in a feature and every kind is present in training
    acc = (a["kind"] == tr["kind"]).mean()
    assert 0.5 < acc < 1.0                                     # family-cross-fitted training predictions are noisy (a kind unique to the held-out family is unseen), not copies
    assert (b["dish"] == te["dish"]).mean() > 0.9              # dish follows f_s_ds_rev


def test_lofo_runs_and_permuted_control_removes_gain():
    d = synth(n_fam=6, per=30)
    names = ["none", "bias_global", "blend_dual", "small_gbm_dual:pred"]
    res = D.lofo(d, names, workers=1)
    assert all(np.isfinite(v).all() for v in res.values())
    st = D.cluster_stats(d, res, B=200)
    assert st["models"]["blend_dual"]["mean"] < st["models"]["bias_global"]["mean"]
    perm = D.lofo(d, ["blend_dual"], workers=1, perm_seed=1000)
    assert D.ape(d, perm["blend_dual"]).mean() > st["models"]["blend_dual"]["mean"]


def test_selection_rule_ties_go_to_simpler():
    d = synth()
    yh = {"none": np.zeros(len(d)), "bias_global": np.full(len(d), d["y"].median()), "blend_dual": np.full(len(d), d["y"].median())}
    sel = D.select_on(d, yh, ["none", "bias_global", "blend_dual"])
    assert sel["selected"] == "bias_global"
