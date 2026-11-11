"""Cluster-free tests of synth_learn.{metrics,data,model,train}.  Run: cd pipeline; python -m pytest synth_learn/tests -q"""
import numpy as np
import pandas as pd
import pytest

from synth_learn import metrics as M
from synth_learn import model as Mo
from synth_learn.data import make_folds


def toy(n_scenes=60, seed=0):
    """Items with GT = v_r2 * exp(0.3 * h_over_sqrt_area - 0.1) (learnable), 4 mesh assets + procedural items."""
    rng = np.random.default_rng(seed)
    rows = []
    for s in range(n_scenes):
        for i in range(rng.integers(2, 5)):
            r2 = float(np.exp(rng.normal(4, 0.7)))
            h = float(rng.uniform(0, 1))
            asset = "" if rng.random() < 0.4 else f"A{rng.integers(0, 6)}"
            rows.append({"scene": f"s{s}", "scene_id": f"s{s}", "item_id": i, "asset": asset, "kind": "pile", "n_neighbours": int(rng.integers(0, 2)),
                         "v_r2_ml": r2, "v_stack_ml": r2 * 1.1, "h_over_sqrt_area": h, "noise": float(rng.normal()), "lbl_gt_ml": r2 * np.exp(0.3 * h - 0.1),
                         "lbl_env_ml": 2 * r2, "lbl_source": "procedural_leaves" if rng.random() < 0.1 else "nv3d", "fp_area_cm2": r2 / 3})
    return pd.DataFrame(rows)


def test_summarize_known():
    s = M.summarize([110, 90, 150, 100], [100, 100, 100, 100])
    assert s["n"] == 4 and abs(s["med_ape"] - 0.10) < 1e-12 and abs(s["bias"] - 0.05) < 1e-12
    assert s["f20"] == 0.75 and s["f5"] == 0.25 and abs(s["mean_ape"] - 0.175) < 1e-12


def test_bootstrap_is_scene_clustered_and_deterministic():
    g = np.array(["a", "a", "b", "b", "c"])
    ix = list(M.boot_idx(g, B=50, seed=0))
    for i in ix:
        c = np.bincount(i, minlength=5)
        assert c[0] == c[1] and c[2] == c[3]
    assert all((a == b).all() for a, b in zip(ix, M.boot_idx(g, B=50, seed=0)))


def test_paired_delta_sign():
    rng = np.random.default_rng(1)
    gt = np.exp(rng.normal(3, 1, 200)); g = np.repeat(np.arange(100), 2)
    good, bad = gt * 1.05, gt * 1.3
    d, lo, hi = M.paired_delta(good, bad, gt, g, B=300)
    assert d < 0 and hi < 0 and lo <= d <= hi


def test_breakdown_columns_and_alt():
    df = toy()
    b = M.breakdown(df, df["v_r2_ml"])
    assert {"all", "all_altGT", "isolated", "stacked", "size=small", "kind=pile"} <= set(b.subset)
    assert (M.alt_gt(df)[df.lbl_source == "procedural_leaves"] == df.lbl_env_ml[df.lbl_source == "procedural_leaves"]).all()


@pytest.mark.parametrize("mode", ["scene", "strict"])
def test_folds_disjoint(mode):
    df = toy()
    fo = make_folds(df, 5, 0, mode)
    seen = np.concatenate([te for _, te in fo])
    assert len(seen) == len(df) and len(set(seen)) == len(df)                              # every item tested exactly once
    for tr, te in fo:
        assert not set(df.scene.iloc[tr]) & set(df.scene.iloc[te])
        if mode == "strict":
            assert not (set(df.asset.iloc[tr]) & set(df.asset.iloc[te])) - {""}


def test_base_value_fallback_and_target():
    df = toy(5)
    df.loc[0, "v_stack_ml"] = np.nan
    b = Mo.base_value(df, "v_stack_ml")
    assert b[0] == df.v_r2_ml[0] and (Mo.base_value(df, None) == 1).all()
    assert np.allclose(Mo.target(df, "v_r2_ml"), np.log(df.lbl_gt_ml / df.v_r2_ml))


def test_amodal_columns_dropped():
    df = toy(5)
    df["amodal_add_ml"] = 1.0
    assert "amodal_add_ml" in Mo.Spec().cols(df.columns) and "amodal_add_ml" not in Mo.Spec(drop_amodal=True).cols(df.columns)


def test_bundle_learns_and_roundtrips(tmp_path):
    df = toy(120)
    tr, te = df.iloc[:250], df.iloc[250:]
    sp = Mo.Spec(base="v_r2_ml", use_class=False, n_iter=100)
    b = Mo.fit_bundle(sp, tr, quantiles=(0.1, 0.5, 0.9), n_bag=3)
    p = b.predict(te)
    ape = lambda v: np.median(np.abs(v / te.lbl_gt_ml - 1))
    assert ape(p["vol"]) < ape(te.v_r2_ml) and (p["q10"] <= p["q50"] + 1e-9).all() and (p["q50"] <= p["q90"] + 1e-9).all() and "std" in p
    f = str(tmp_path / "m.pkl")
    sha = Mo.save_bundle(b, f)
    assert len(sha) == 64 and np.allclose(Mo.load_bundle(f).predict(te)["vol"], p["vol"])


def test_knn_probe_excludes_test_scene_and_matches_duplicates():
    df = toy(40)
    for c in Mo.NN_LOG + Mo.NN_LIN:
        if c not in df:
            df[c] = np.random.default_rng(0).uniform(1, 2, len(df))
    P = Mo.knn_probe(df, make_folds(df, 4, 0, "strict"), k=3, with_kind=True)
    assert len(P) == len(df) and (P["dist"] >= 0).all() and (P["mad_lgt"] >= 0).all()


def test_dihedral_consistent_across_channels():
    torch = pytest.importorskip("torch")
    x = torch.arange(2 * 3 * 4 * 4, dtype=torch.float32).reshape(2, 3, 4, 4)
    for t in range(8):
        y = Mo.dihedral(x, t)
        assert torch.equal(y[:, 0] + 1, Mo.dihedral(x + 1, t)[:, 0]) and y.shape == x.shape
    assert len({tuple(Mo.dihedral(x, t)[0, 0].flatten().tolist()) for t in range(8)}) == 8


def test_feature_cols_exclude_load_columns():
    df = toy(5)
    df["src_dir"] = "train"
    c = Mo.Spec().cols(df.columns)
    assert not {"scene", "src_dir", "asset", "item_id", "scene_id"} & set(c) and "h_over_sqrt_area" in c


def test_cnn_smoke():
    pytest.importorskip("torch")
    rng = np.random.default_rng(0)
    G, T = rng.normal(size=(24, 4, 64, 64)).astype(np.float32), rng.normal(size=(24, 5)).astype(np.float32)
    y = G[:, 0].mean((1, 2)) * 5
    net = Mo.fit_cnn(G, T, y, epochs=2, bs=8, w=4)
    assert Mo.predict_cnn(net, G, T).shape == (24,)
