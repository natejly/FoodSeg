"""Cluster-free tests of synth_learn.learned_volume, eval.synthlearn_run_meal.match and eval.synthlearn_single_score with a tiny dummy checkpoint.
Run: cd pipeline; PYTHONPATH=. python -m pytest synth_learn/tests/test_learned_volume.py -q"""
import json

import numpy as np
import pandas as pd
import pytest

from synth_learn import learned_volume as LV
from synth_learn.model import Spec, fit_bundle, save_bundle

QS = (0.1, 0.5, 0.9)


def toy(n=80, seed=0):
    rng = np.random.default_rng(seed)
    r2 = np.exp(rng.normal(4, 0.5, n))
    h = rng.uniform(0, 1, n)
    return pd.DataFrame({"scene": [f"s{i // 2}" for i in range(n)], "scene_id": [f"s{i // 2}" for i in range(n)], "item_id": [i % 2 + 1 for i in range(n)],
                         "kind": np.where(h > 0.5, "pile", "single"), "name": "x", "v_r2_ml": r2, "v_geo_ml": r2 * 0.95, "h_over_sqrt_area": h,
                         "contact_total_cm2": np.where(rng.random(n) < 0.5, 0.0, 5.0), "lbl_gt_ml": r2 * np.exp(0.3 * h - 0.1), "harness_ok": 1, "lbl_asset_id": "a"})


@pytest.fixture
def ckpt(tmp_path):
    df = toy()
    b = fit_bundle(Spec(base="v_r2_ml", depth=2, n_iter=20, loss="absolute_error"), df, quantiles=QS)
    p = tmp_path / "model.pkl"
    save_bundle(b, str(p))
    return p


def test_default_applies_to_all(ckpt):
    df = toy(seed=1)
    o = LV.apply(df, ckpt)
    assert o["applied"].all() and np.allclose(o["learned_ml"], o["model_ml"]) and not o["flag_uncertain"].any()
    assert (o["q10"] <= o["q50"]).all() and (o["q50"] <= o["q90"]).all() and np.isfinite(o["width"]).all()


def test_contact_and_kind_gate_fall_back_to_geometric(ckpt):
    df = toy(seed=1)
    o = LV.apply(df, ckpt, contact_cm2=0.0)
    touch = (df["contact_total_cm2"] > 0).to_numpy()
    assert (o["applied"].to_numpy() == touch).all()
    assert np.allclose(o["learned_ml"][~touch], df["v_geo_ml"][~touch]) and np.allclose(o["learned_ml"][touch], o["model_ml"][touch])
    k = LV.apply(df, ckpt, kinds=["pile"])
    assert (k["applied"].to_numpy() == (df["kind"] == "pile").to_numpy()).all()
    both = LV.apply(df, ckpt, contact_cm2=0.0, kinds=["pile"])
    assert (both["applied"].to_numpy() == (touch & (df["kind"] == "pile").to_numpy())).all()
    assert set(both["gate"]) <= {"all", "isolated", "kind"}


def test_missing_contact_column_means_isolated(ckpt):
    df = toy(seed=1).drop(columns="contact_total_cm2")
    assert not LV.apply(df, ckpt, contact_cm2=0.0)["applied"].any()


def test_flag_width_and_frozen_keep(ckpt, tmp_path):
    df = toy(seed=1)
    w = LV.apply(df, ckpt)["width"].to_numpy()
    thr = float(np.median(w))
    o = LV.apply(df, ckpt, flag_width=thr)
    assert (o["flag_uncertain"].to_numpy() == (w > thr)).all()
    (tmp_path / "FROZEN.json").write_text(json.dumps({"models": {"model": {"width_thr": {"0.5": thr, "1.0": float(w.max())}}}}))
    assert (LV.apply(df, ckpt, flag_keep=0.5)["flag_uncertain"].to_numpy() == (w > thr)).all()
    assert not LV.apply(df, ckpt, flag_keep=1.0)["flag_uncertain"].any()
    with pytest.raises(KeyError):
        LV.apply(df, ckpt, flag_keep=0.3)


def test_match_by_id_then_unique_name():
    from eval.synthlearn_run_meal import match
    t = pd.DataFrame({"item_id": [1, 2], "name": ["rice", "dal"], "learned_ml": [10.0, 20.0], "applied": [True, False], "flag_uncertain": [False, True], "q10": [8.0, 15.0], "q90": [12.0, 30.0]})
    its = [{"id": 1, "name": "rice"}, {"id": 7, "name": "dal"}, {"id": 9, "name": "nope"}]
    match(its, t)
    assert its[0]["volume_learned_ml"] == 10.0 and its[0]["learned_match"] == "id"
    assert its[1]["volume_learned_ml"] == 20.0 and its[1]["learned_match"] == "name" and its[1]["learned_flag_uncertain"]
    assert its[2]["learned_match"] == "none" and "volume_learned_ml" not in its[2]


def test_single_score_baseline_and_look_guard(ckpt, tmp_path, capsys):
    from eval import synthlearn_single_score as SS
    df = toy(n=20, seed=2)
    d = tmp_path / "feats"
    d.mkdir()
    df.drop(columns="scene").to_csv(d / "features.csv", index=False)
    np.savez(d / "grids.npz", scene_id=df["scene_id"].to_numpy().astype(str), item_id=df["item_id"].to_numpy(), grids=np.zeros((20, 1, 2, 2), np.float16))
    rows = SS.main(["--feats", str(d), "--B", "50"])
    byname = {r["name"]: r for r in rows}
    assert abs(byname["v_geo_ml"]["med_ape"] - np.median(np.abs(df["v_geo_ml"] / df["lbl_gt_ml"] - 1))) < 1e-12
    with pytest.raises(SystemExit):
        SS.main(["--feats", str(d), "--ckpt", str(ckpt)])
    rows = SS.main(["--feats", str(d), "--ckpt", str(ckpt), "--confirm-look", "--gate-contact", "--flag-width", "0.1", "--B", "50"])
    assert any(r["name"].startswith("model_gated") for r in rows) and any("not flagged" in r["name"] for r in rows)
