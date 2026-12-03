"""Unit tests of the learned volume model plumbing (eval.volmodel_data, eval.volmodel_pts, synth_learn.volmodel_net)."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from eval import volmodel_data as D


def _df(n_groups=12, per=6, seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    sc = 0
    for g in range(n_groups):
        for k in range(per):
            rows.append({"scene": f"s{(sc // 2)}", "group_asset": f"a{g}", "item_id": k, "v_pipe": 10.0 + k, "target_ml": 12.0 + k, "scored": True, "gate": True, "touch": 0.0,
                         "n_kept": 3, "container": "plate"})
            sc += 1
    df = pd.DataFrame(rows)
    # mix groups inside scenes so that scene-disjointness actually bites
    df["scene"] = rng.integers(0, 15, len(df)).astype(str)
    return df


def test_group_folds_disjoint_in_group_and_scene():
    df = _df()
    folds = D.group_folds(df, "group_asset", 4, 0)
    seen = set()
    for tr, te in folds:
        assert set(df.loc[tr, "group_asset"]).isdisjoint(set(df.loc[te, "group_asset"]))
        assert set(df.loc[tr, "scene"]).isdisjoint(set(df.loc[te, "scene"]))
        seen |= set(te)
    assert seen == set(range(len(df)))


def test_strict_rows_counts_unmatched_as_100_percent():
    df = _df(2, 3)
    df.attrs["unmatched_per_scene"] = {df["scene"].iloc[0]: 2}
    rows = D.strict_rows(df, df["v_pipe"].to_numpy(), "m")
    assert rows["unmatched"].sum() == 2
    assert (rows.loc[rows["unmatched"], "ape"] == 1.0).all()


def test_boot_median_and_paired_delta_zero_for_identical_rows():
    df = _df()
    r = D.strict_rows(df, df["v_pipe"].to_numpy(), "m", extra_unmatched=False)
    d, lo, hi = D.paired_delta(r, r, B=200)
    assert d == 0 and lo == 0 and hi == 0
    pt, lo, hi, n = D.boot_median(r, B=200)
    assert lo <= pt <= hi and n == len(r)


def test_model_columns_never_contain_ground_truth_or_volume_when_volume_free():
    df = _df()
    df["gt_ml"], df["volume_carved_ml"], df["footprint_cm2"], df["p_hf_vol_ml"] = 1.0, 2.0, 3.0, 4.0
    cols = D.model_columns(df, True, True)
    assert "target_ml" not in cols and "gt_ml" not in cols
    assert "volume_carved_ml" not in cols and "p_hf_vol_ml" not in cols and "footprint_cm2" in cols


def test_pts_features_shapes_and_frame():
    from eval import volmodel_pts as P
    rng = np.random.default_rng(0)
    u, v = rng.uniform(-30, 30, 3000), rng.uniform(-30, 30, 3000)
    item = np.c_[u, v, 20 + 5 * np.sin(u / 10)]            # a lump 20-25 mm above the table
    nbr = np.c_[rng.uniform(40, 80, 800), rng.uniform(-30, 30, 800), rng.uniform(5, 15, 800)]
    dish = np.c_[rng.uniform(-90, 90, 900), rng.uniform(-90, 90, 900), np.full(900, 2.0)]
    f, pts = P.item_features(item, nbr, dish, 2.0, rng)
    assert pts.shape == (P.N_ITEM + P.N_NBR + P.N_DISH, 8)
    assert abs(f["p_area_cm2"] - 36.0) < 2.0                  # 60 x 60 mm footprint
    assert 17.0 < f["p_hf_mean_mm"] < 24.0
    assert pts[:P.N_ITEM, 4].min() == 1 and pts[:P.N_ITEM, 5].max() == 0


def test_net_forward_and_pinball_monotone_quantiles():
    torch = pytest.importorskip("torch")
    from synth_learn import volmodel_net as N
    x = torch.randn(4, 64, 8)
    s = torch.randn(4, N.SIDE_DIM_DEFAULT)
    for name in ("pointnet", "pn2h", "pn2", "dgcnn"):
        m = N.ARCHS[name](side_dim=N.SIDE_DIM_DEFAULT)
        m.eval()
        o = m(x, s)
        assert o.shape == (4, 3) and bool((o[:, 0] <= o[:, 1]).all() and (o[:, 1] <= o[:, 2]).all())
    assert float(N.pinball(torch.zeros(4, 3), torch.zeros(4))) == 0.0
