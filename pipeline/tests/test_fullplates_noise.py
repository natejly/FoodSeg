"""tools/fullplates_noise.py (docs/FULL_PLATES_NOISE.md): the exploratory read-out of the scan's noise estimate and the two volume estimators.

Every test here runs on hand-made rows or on a small made-up dataset (never on the real rows): bin edges (left-closed, right-open, the last bin open), r with max(h, 1 mm), Delta, d_c, d_p with the
10 / mm x cm^2 factor, plates counted once per bin, the share of plates on the plane path, T4's best arm per bin (picked by the bin median, scored over all items), the Theil-Sen slope, the scene-clustered
bootstrap (reproducible from its seed, equal to an explicit resample), the poison test of the row rule (changing any value of a HOLD or set-D row changes no output), the real-scan window of 0.3 mm,
the generated blocks and the check of the document.
`FULLPLATES_NOISE_FILE=<path>` loads that file instead of the tool (a mutation check).
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import size_policy_study as SS  # noqa: E402
from eval.voldial_r2a import log_blend  # noqa: E402


def _load_module():
    p = os.environ.get("FULLPLATES_NOISE_FILE")
    if p:
        spec = importlib.util.spec_from_file_location("tools.fullplates_noise", p)
        mod = importlib.util.module_from_spec(spec)
        sys.modules["tools.fullplates_noise"] = mod
        spec.loader.exec_module(mod)
        return mod
    from tools import fullplates_noise
    return fullplates_noise


FN = _load_module()
REPO = Path(__file__).resolve().parents[2]
NOTE_FILE = Path("/home/nate/data/foodseg_main/fullplates/NOTE_NOISE_READOUT.md")


# ------------------------------------------------------------------ helpers
def row(cell="B_T2_ip", scene="s990001", item=1, vt=100.0, vs=None, vc=None, vp=None, A=20.0, h=30.0, sigma=3.0, path=0, family="F1", hold=0, scored=True, n_gt=1):
    """One row of the rows file with the columns the tool reads; Vs defaults to Vc, Vc and Vp to Vt; dual_v_stock = geom_vol_ml = Vs."""
    s, c, sen = cell.split("_")
    vc = vt if vc is None else vc
    vp = vt if vp is None else vp
    vs = vc if vs is None else vs
    return dict(celltag=cell, set=s, capture=c, sensor=sen, scene=scene, item_id=item, family=family, hold=hold, scored=scored, n_gt=n_gt, true_vol_ml=vt, geom_vol_ml=vs, dual_v_stock=vs,
                dual_v_carve=vc, dual_v_plane=vp, dual_path_plane=path, f_footprint_cm2=A, height_med_mm=h, dual_sigma_mm=sigma)


def raw_of(rows) -> pd.DataFrame:
    return pd.DataFrame(rows)[list(FN.READ_COLS)]


def prep(rows) -> pd.DataFrame:
    use, _ = FN.validate_rows(FN.apply_row_rule(raw_of(rows)))
    return FN.prepare(use)


def spec_named(name):
    return FN.set_spec(name)


# ------------------------------------------------------------------ bins
def test_unit_sigma_bin_edges_are_left_closed_right_open_and_the_last_bin_is_open():
    x = [0.0, 2.999999, 3.0, 4.4999, 4.5, 5.999, 6.0, 7.99, 8.0, 9.99, 10.0, 11.999, 12.0, 50.0, 1e9]
    assert FN.bin_index(x, FN.SIGMA_EDGES).tolist() == [0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 6]
    assert FN.SIGMA_EDGES == (0.0, 3.0, 4.5, 6.0, 8.0, 10.0, 12.0)
    with pytest.raises(ValueError):
        FN.bin_index([-0.001], FN.SIGMA_EDGES)
    with pytest.raises(ValueError):
        FN.bin_index([np.nan], FN.SIGMA_EDGES)
    labels = [b["bin"] for b in FN.fixed_bins(FN.SIGMA_EDGES)]
    assert labels == ["[0, 3)", "[3, 4.5)", "[4.5, 6)", "[6, 8)", "[8, 10)", "[10, 12)", "[12, inf)"]


def test_unit_r_bin_edges_are_left_closed_right_open_and_the_last_bin_is_open():
    assert FN.R_EDGES == (0.0, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 0.7, 1.0)
    x = [0.0, 0.0999, 0.1, 0.1499, 0.15, 0.2, 0.25, 0.3, 0.3999, 0.4, 0.5, 0.6999, 0.7, 0.9999, 1.0, 7.0]
    assert FN.bin_index(x, FN.R_EDGES).tolist() == [0, 0, 1, 1, 2, 3, 4, 5, 5, 6, 7, 7, 8, 8, 9, 9]
    assert [b["bin"] for b in FN.fixed_bins(FN.R_EDGES)][-1] == "[1, inf)"
    # an item whose r is exactly an edge, through prepare: sigma 3.0 / h 30 = 0.1 goes to [0.1, 0.15), sigma 4.5 / h 30 = 0.15 to [0.15, 0.2)
    d = prep([row(item=1, sigma=3.0, h=30.0), row(item=2, scene="s990002", sigma=4.5, h=30.0)])
    assert FN.bin_index(d["r"], FN.R_EDGES).tolist() == [1, 2]


def test_unit_r_uses_the_larger_of_h_and_1_mm():
    d = prep([row(item=1, sigma=2.0, h=0.5), row(item=2, sigma=2.0, h=1.0), row(item=3, sigma=2.0, h=4.0), row(item=4, sigma=2.0, h=0.0)])
    assert d["r"].tolist() == [2.0, 2.0, 0.5, 2.0]            # h = 0.5 and 0 are read as 1 mm, not as 0.5 mm (r = 4) or 0 mm (r = inf)


def test_unit_deciles_are_numpy_quantiles_and_an_item_on_an_edge_goes_to_the_upper_decile():
    x = np.arange(1.0, 21.0)
    e = FN.decile_edges(x)
    assert np.allclose(e, np.quantile(x, [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]))
    assert np.bincount(FN.decile_index(x, e), minlength=10).tolist() == [2] * 10
    y = np.arange(0.0, 11.0)                                    # 11 values: the first edge is exactly 1.0
    ey = FN.decile_edges(y)
    assert ey[0] == 1.0
    assert FN.decile_index(y, ey)[1] == 1                       # the item on the edge is in the upper decile
    spec, idx = FN.decile_bins(x, 2)
    assert [b["bin"][:2] for b in spec][:3] == ["D1", "D2", "D3"] and spec[0]["lo"] == 1.0 and spec[-1]["hi"] == 20.0 and spec[-1]["bin"].endswith("]")
    assert np.bincount(idx, minlength=10).tolist() == [2] * 10


def test_unit_tied_deciles_leave_empty_bins_that_are_kept():
    d = prep([row(item=k, scene=f"s99000{k}", sigma=s) for k, s in enumerate([4.0, 4.0, 9.0, 9.0, 9.0, 9.0], 1)])
    t = FN.t3b_sigma(d)
    assert len(t) == 10 and t["items"].sum() == 6 and (t["items"] == 0).sum() == 8
    assert t.loc[t["items"] == 0, "few"].all() and t.loc[t["items"] == 0, "ape_CV"].isna().all()


# ------------------------------------------------------------------ units and arms
def test_unit_delta_dc_dp_use_the_mm_cm2_over_10_factor():
    d = prep([row(item=1, vt=10.0, vc=14.0, vp=11.0, vs=12.0, A=20.0), row(item=2, scene="s990002", vt=20.0, vc=19.0, vp=21.0, vs=20.0, A=5.0)])
    assert d["dc"].tolist() == [2.0, -2.0]                      # 10 (14 - 10) / 20 and 10 (19 - 20) / 5
    assert d["dp"].tolist() == [0.5, 2.0]
    assert d["delta"].tolist() == [1.5, -4.0]                   # 10 (14 - 11) / 20 and 10 (19 - 21) / 5
    assert np.allclose(d["delta"], d["dc"] - d["dp"])
    assert np.allclose(d["dc"] * d["A"] / 10.0, [14.0 - 10.0, 19.0 - 20.0])      # a layer of d mm over A cm^2 holds d A / 10 mL
    assert FN.thickness(14.0, 10.0, 20.0) == 2.0


def test_unit_arms_ape_and_signed_and_c1_is_the_floored_log_blend():
    d = prep([row(item=1, vt=10.0, vc=14.0, vp=11.0, vs=12.0)])
    assert d["ape_R0"][0] == pytest.approx(20.0) and d["ape_CV"][0] == pytest.approx(40.0) and d["ape_C2"][0] == pytest.approx(10.0)
    c1 = float(np.exp(0.75 * np.log(11.0) + 0.25 * np.log(14.0)))
    assert d["ape_C1"][0] == pytest.approx(100.0 * abs(c1 / 10.0 - 1.0)) and d["sgn_C1"][0] == pytest.approx(100.0 * (c1 / 10.0 - 1.0))
    assert float(FN.arm_volumes([12.0], [14.0], [11.0])["C1"][0]) == pytest.approx(float(log_blend(np.array([11.0]), np.array([14.0]), 0.75)[0]))
    assert d["sgn_CV"][0] == pytest.approx(40.0) and d["sgn_R0"][0] == pytest.approx(20.0)
    # R0, CV and C2 are NOT floored at 1 mL, C1 is floored inside the blend: Vc = 0.5, Vp = 8, Vs = 0.5, Vt = 2
    f = prep([row(item=1, vt=2.0, vc=0.5, vp=8.0, vs=0.5)])
    assert f["ape_CV"][0] == pytest.approx(75.0) and f["ape_R0"][0] == pytest.approx(75.0) and f["ape_C2"][0] == pytest.approx(300.0)
    assert f["ape_C1"][0] == pytest.approx(100.0 * abs(8.0 ** 0.75 / 2.0 - 1.0))          # 8^0.75 * F(0.5)^0.25 = 8^0.75 * 1


def test_unit_the_stock_volume_must_equal_stage_ones_geom_vol_ml():
    bad = raw_of([row()])
    bad.loc[0, "dual_v_stock"] = 123.0
    with pytest.raises(ValueError, match="geom_vol_ml"):
        FN.validate_rows(FN.apply_row_rule(bad))


# ------------------------------------------------------------------ lines: plates once per bin, plane share, few
def test_unit_plates_are_counted_once_per_bin_and_a_plate_is_a_cell_and_a_scene():
    # plate P1 (cell B_T2_ip, scene s1): three items, one sigma bin; plate P2 (s2): items whose r falls in two r bins
    d = prep([row(cell="B_T2_ip", scene="s1", item=1, sigma=3.5), row(cell="B_T2_ip", scene="s1", item=2, sigma=3.5), row(cell="B_T2_ip", scene="s1", item=3, sigma=3.5),
              row(cell="B_T2_ip", scene="s2", item=1, sigma=7.0, h=70.0), row(cell="B_T2_ip", scene="s2", item=2, sigma=7.0, h=35.0), row(cell="B_T2_ip", scene="s2", item=3, sigma=7.0, h=35.0),
              row(cell="A_T2_ip", scene="s1", item=1, sigma=3.5)])             # the same scene id in another cell is another plate
    t2 = FN.t2_bins(d)
    assert t2.loc[t2["bin"] == "[3, 4.5)", ["items", "plates"]].iloc[0].tolist() == [4, 2]        # P1 (3 items) and the plate of the other cell
    assert t2.loc[t2["bin"] == "[6, 8)", ["items", "plates"]].iloc[0].tolist() == [3, 1]
    t3 = FN.t3_bins(d)                                           # r of P2: 0.1 (one item), 0.2 (two items); r of P1 and A's plate: 3.5 / 30
    assert t3.loc[t3["bin"] == "[0.1, 0.15)", ["items", "plates"]].iloc[0].tolist() == [5, 3]     # P1 (3 items) + A's plate (r = 0.11667) and P2's item with r = 0.1
    assert t3.loc[t3["bin"] == "[0.2, 0.25)", ["items", "plates"]].iloc[0].tolist() == [2, 1]
    assert t3["plates"].sum() == 4 and t3["items"].sum() == 7                     # P2 is counted in two bins, so the plates over the bins exceed the 3 plates by one


def test_unit_share_of_plates_on_the_plane_path_counts_plates_not_items():
    d = prep([row(scene="s1", item=1, sigma=3.5, path=1), row(scene="s1", item=2, sigma=3.5, path=1), row(scene="s1", item=3, sigma=3.5, path=1),
              row(scene="s2", item=1, sigma=3.6, path=0)])
    st = FN.line_stats(d)
    assert st["items"] == 4 and st["plates"] == 2 and st["plane_share_pct"] == 50.0         # one plate of two, not three items of four


def test_unit_few_marks_bins_with_fewer_than_5_items_and_empty_bins_are_kept():
    d4 = prep([row(scene=f"s9{k}", item=1, sigma=3.5) for k in range(4)])
    d5 = prep([row(scene=f"s9{k}", item=1, sigma=3.5) for k in range(5)])
    assert FN.FEW_ITEMS == 5
    assert FN.line_stats(d4)["few"] is True and FN.line_stats(d5)["few"] is False
    t = FN.t2_bins(d4)
    assert len(t) == 7 and t["items"].tolist() == [0, 4, 0, 0, 0, 0, 0] and t["few"].all()
    assert np.isnan(t.loc[0, "ape_CV"]) and FN.cnt(4, True) == "4 (few)" and FN.cnt(5, False) == "5"
    e = FN.line_stats(d4.iloc[0:0])
    assert e["items"] == 0 and e["plates"] == 0 and e["few"] is True and np.isnan(e["d_c_mm"])


def test_unit_line_statistics_are_medians_over_items_not_means():
    # three items with skewed errors, so that the median differs from the mean in every column; Vt = 100, A = 10 (d = V - 100 in mm)
    d = prep([row(scene="s1", item=1, vt=100.0, vc=101.0, vp=130.0, A=10.0, sigma=4.0, h=20.0), row(scene="s2", item=1, vt=100.0, vc=103.0, vp=150.0, A=10.0, sigma=5.0, h=40.0),
              row(scene="s3", item=1, vt=100.0, vc=120.0, vp=240.0, A=10.0, sigma=9.0, h=30.0)])
    st = FN.line_stats(d, extra=True)
    assert st["ape_CV"] == pytest.approx(3.0) and st["ape_C2"] == pytest.approx(50.0) and st["ape_R0"] == pytest.approx(3.0)       # R0 = Vs = Vc here; means would be 8 and 73.3
    assert st["signed_CV"] == pytest.approx(3.0) and st["signed_C2"] == pytest.approx(50.0)
    assert st["d_c_mm"] == pytest.approx(3.0) and st["d_p_mm"] == pytest.approx(50.0) and st["delta_mm"] == pytest.approx(-47.0) and st["vt_ml"] == 100.0
    assert st["sigma_mm"] == 5.0 and st["h_mm"] == 30.0 and st["cv_minus_c2_pp"] == pytest.approx(3.0 - 50.0)       # a mean of sigma would be 6
    c1 = [100.0 * abs(float(np.exp(0.75 * np.log(vp) + 0.25 * np.log(vc))) / 100.0 - 1.0) for vc, vp in ((101.0, 130.0), (103.0, 150.0), (120.0, 240.0))]
    assert st["ape_C1"] == pytest.approx(float(np.median(c1)))


# ------------------------------------------------------------------ T4
def _t4_rows():
    """Vt = 100.  Bin [3, 4.5): two items where CV is far better; bin [8, 10): four items where C2 is far better."""
    rows = [row(scene="sa1", item=1, vc=101.0, vp=130.0, sigma=4.0), row(scene="sa2", item=1, vc=102.0, vp=140.0, sigma=4.0)]
    rows += [row(scene=f"sb{k}", item=1, vc=200.0 + 10 * k, vp=110.0 + 10 * k, sigma=9.0) for k in range(4)]
    return rows


def test_unit_t4_picks_by_the_bin_median_and_takes_the_median_over_all_items():
    d = prep(_t4_rows())
    ds = FN.select_set(d, spec_named("FIT T2 iphone_v2"))
    row_, picks = FN.headroom_row(ds, "FIT T2 iphone_v2")
    # picks: CV in [3, 4.5) (APE 1, 2), C2 in [8, 10) (APE 10, 20, 30, 40); the median over the six items is (10 + 20) / 2 = 15
    # (the median of the two bin medians would be (1.5 + 25) / 2 = 13.25, the median of the fixed CV 105, of the fixed C2 30)
    assert row_["sigma_bins_median"] == pytest.approx(15.0)
    assert row_["fixed_CV"] == pytest.approx(105.0) and row_["fixed_C2"] == pytest.approx(30.0)
    assert row_["lowest_fixed_arm"] == "C2" and row_["lowest_fixed"] == pytest.approx(30.0) and row_["sigma_bins_gain_pp"] == pytest.approx(15.0)
    assert row_["fixed_C1"] > 30.0                              # the blend is between the two and worse than C2 here
    assert {p["slicing"]: p["picks"] for p in picks}["sigma_bins"] == "- CV - - C2 - -"
    assert row_["sigma_bins_bins_used"] == 2 and row_["sigma_bins_bins_few"] == 2
    # the same two groups under the r bins (r = 0.1333 and 0.3) and under the deciles (all sigma 4 in decile 2, all 9 in decile 9)
    assert row_["r_bins_median"] == pytest.approx(15.0) and row_["sigma_deciles_median"] == pytest.approx(15.0) and row_["r_deciles_median"] == pytest.approx(15.0)
    assert {p["slicing"]: p["picks"] for p in picks}["sigma_deciles"] == "- - CV - - - - - - C2"


def test_unit_t4_a_tie_goes_to_the_earlier_arm_and_the_median_is_over_all_items():
    ds = pd.DataFrame({"ape_CV": [5.0, 7.0, 1.0], "ape_C2": [5.0, 7.0, 9.0], "ape_C1": [5.0, 7.0, 9.0]})
    med, picks, used, few = FN.best_arm_headroom(ds, np.array([0, 0, 1]), 3)
    assert picks == ["CV", "CV", "-"] and used == 2 and few == 2
    assert med == 5.0                                            # APEs under the picks [5, 7, 1] -> median 5
    ds2 = pd.DataFrame({"ape_CV": [9.0, 9.0], "ape_C2": [4.0, 4.0], "ape_C1": [4.0, 4.0]})   # C2 and C1 tie below CV: the earlier of the two, C2
    assert FN.best_arm_headroom(ds2, np.array([0, 0]), 1)[1] == ["C2"]


def test_unit_t4_agrees_with_a_plain_reimplementation_on_random_data():
    rng = np.random.default_rng(3)
    n = 120
    rows = [row(scene=f"s{k:03d}", item=1, vt=float(rng.uniform(5, 150)), vc=float(rng.uniform(3, 200)), vp=float(rng.uniform(3, 200)), sigma=float(rng.uniform(1.5, 14)), h=float(rng.uniform(5, 60)))
            for k in range(n)]
    d = prep(rows)
    ds = FN.select_set(d, spec_named("FIT T2 iphone_v2"))
    got, _ = FN.headroom_row(ds, "FIT T2 iphone_v2")
    sig = ds["sigma"].to_numpy()
    b = np.digitize(sig, [3.0, 4.5, 6.0, 8.0, 10.0, 12.0])        # numpy's own right-open bins
    ape = {a: ds[f"ape_{a}"].to_numpy() for a in ("CV", "C2", "C1")}
    out = np.empty(n)
    for k in np.unique(b):
        m = b == k
        best = min(("CV", "C2", "C1"), key=lambda a: np.median(ape[a][m]))
        out[m] = ape[best][m]
    assert got["sigma_bins_median"] == pytest.approx(float(np.median(out)))


# ------------------------------------------------------------------ T5
def test_unit_theil_sen_recovers_a_made_up_line_and_ignores_pairs_with_equal_x():
    x = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0])
    assert FN.theil_sen(x, 2.0 * x + 1.0) == 2.0
    y = 2.0 * x + 1.0
    y[5] = 100.0                                                 # one outlier: the median of the pair slopes still gives 2
    assert FN.theil_sen(x, y) == 2.0
    # equal x are not paired: x = [1, 1, 2, 3], y = [0, 100, 2, 3] -> slopes 2, 1.5, -98, -48.5, 1 -> median 1
    assert FN.theil_sen([1.0, 1.0, 2.0, 3.0], [0.0, 100.0, 2.0, 3.0]) == 1.0
    assert np.isnan(FN.theil_sen([2.0, 2.0, 2.0], [1.0, 5.0, 9.0]))
    i, j, dx = FN.pair_indices([1.0, 1.0, 2.0, 3.0])
    assert len(i) == 5 and (dx != 0).all()


def test_unit_theil_sen_agrees_with_scipy_on_data_with_ties():
    stats = pytest.importorskip("scipy.stats")
    rng = np.random.default_rng(5)
    x = np.repeat(rng.uniform(1, 12, 25), 3)
    y = 0.4 * x + rng.normal(size=75)
    assert FN.theil_sen(x, y) == pytest.approx(float(stats.theilslopes(y, x)[0]), rel=0, abs=1e-12)


def test_unit_weighted_median_equals_the_median_of_the_expanded_multiset():
    rng = np.random.default_rng(11)
    for _ in range(300):
        n = int(rng.integers(1, 12))
        v = np.sort(rng.normal(size=n))
        w = rng.integers(0, 4, size=n)
        if w.sum() == 0:
            assert np.isnan(FN.weighted_median(v, w))
            continue
        assert FN.weighted_median(v, w) == pytest.approx(float(np.median(np.repeat(v, w))), rel=0, abs=1e-12)


def _scene_data(seed=1, per=(3, 2, 4, 1, 3, 2, 3)):
    rng = np.random.default_rng(seed)
    scene = np.repeat([f"s{k}" for k in range(len(per))], per)
    x = np.repeat(rng.uniform(1.0, 11.0, len(per)), per)         # sigma is constant inside a scene
    y = 0.3 * x + rng.normal(size=len(x))
    return scene, x, y


def test_unit_bootstrap_is_reproducible_from_its_seed_and_equals_an_explicit_resample():
    scene, x, y = _scene_data()
    K, B = 7, 40
    d1, d2 = FN.cluster_draws(K, B, 20261207), FN.cluster_draws(K, B, 20261207)
    assert np.array_equal(d1, d2) and d1.shape == (B, K) and d1.min() >= 0 and d1.max() < K
    assert np.array_equal(d1, np.random.default_rng(20261207).integers(0, K, size=(B, K)))
    assert not np.array_equal(d1, FN.cluster_draws(K, B, 20261208))
    r1 = FN.slope_replicates(x, {"y": y}, scene, d1)["y"]
    r2 = FN.slope_replicates(x, {"y": y}, scene, d2)["y"]
    assert np.array_equal(r1, r2, equal_nan=True)
    uniq = sorted(set(scene))
    for b in range(B):                                           # explicit resample: the items of the drawn scenes, with repetition
        idx = np.concatenate([np.flatnonzero(scene == uniq[c]) for c in d1[b]])
        want = FN.theil_sen(x[idx], y[idx])
        assert (np.isnan(want) and np.isnan(r1[b])) or r1[b] == pytest.approx(want, rel=0, abs=1e-12)


def test_unit_multiplicities_count_the_draws():
    m = FN.multiplicities(np.array([[0, 0, 2], [1, 1, 1]]), 3)
    assert m.tolist() == [[2, 0, 1], [0, 3, 0]]


def test_unit_slope_rows_on_a_made_up_line_use_items_with_sigma_below_12_only():
    sig = [k / 8 for k in range(8, 8 + 8 * 6, 8)] + [12.0, 13.0]     # 1.0, 2.0, ..., 6.0 and the two plates at or above the gate's limit
    rows = []
    for p, s in enumerate(sig):
        for k in range(2):
            rows.append(row(scene=f"s99{p:02d}", item=k + 1, vt=100.0, vc=101.0 + 0.5 * s, vp=100.2, A=10.0, sigma=s))
    d = prep(rows)
    out = FN.slope_rows(FN.select_set(d, spec_named("FIT T2 iphone_v2")), "FIT T2 iphone_v2", 60, 20261207)
    by = {r["quantity"]: r for r in out}
    assert by["d_c"]["items"] == 12 and by["d_c"]["plates"] == 6 and by["d_c"]["scenes"] == 6      # sigma 12 and 13 are left out
    assert by["d_c"]["pairs"] == 12 * 11 // 2 - 6                                                  # the within-plate pairs make no slope
    assert by["d_c"]["slope"] == pytest.approx(0.5) and by["Delta"]["slope"] == pytest.approx(0.5) and by["d_p"]["slope"] == pytest.approx(0.0, abs=1e-9)
    assert by["d_c"]["lo"] == pytest.approx(0.5) and by["d_c"]["hi"] == pytest.approx(0.5)
    assert by["d_c"]["replicates"] == 60 and by["d_c"]["seed"] == 20261207 and by["d_c"]["replicates_nan"] == 0
    again = FN.slope_rows(FN.select_set(d, spec_named("FIT T2 iphone_v2")), "FIT T2 iphone_v2", 60, 20261207)
    assert [r["lo"] for r in again] == [r["lo"] for r in out] and [r["hi"] for r in again] == [r["hi"] for r in out]


def test_unit_slope_interval_is_the_2_5_and_97_5_percentile_of_the_scene_replicates():
    scene, x, y = _scene_data(seed=4, per=(2, 3, 2, 2, 3, 2, 2, 3, 2, 3))
    rows = []
    for k in range(len(x)):                                      # d_c = 10 (Vc - Vt) / A with A = 10 and Vt = 100: Vc = 100 + y
        rows.append(row(scene=scene[k], item=k + 1, vt=100.0, vc=100.0 + y[k], vp=100.0 + 2.0 * y[k], A=10.0, sigma=float(x[k])))
    ds = FN.select_set(prep(rows), spec_named("FIT T2 iphone_v2"))
    out = {r["quantity"]: r for r in FN.slope_rows(ds, "FIT T2 iphone_v2", 200, 20261207)}
    K = ds["scene"].nunique()
    reps = FN.slope_replicates(ds["sigma"].to_numpy(), {"d_c": ds["dc"].to_numpy(), "d_p": ds["dp"].to_numpy(), "Delta": ds["delta"].to_numpy()}, ds["scene"].to_numpy(), FN.cluster_draws(K, 200, 20261207))
    for name in ("d_c", "d_p", "Delta"):
        lo, hi = np.percentile(reps[name][np.isfinite(reps[name])], [2.5, 97.5])
        assert out[name]["lo"] == pytest.approx(lo) and out[name]["hi"] == pytest.approx(hi) and out[name]["lo"] <= out[name]["hi"]
        assert out[name]["slope"] == pytest.approx(FN.theil_sen(ds["sigma"].to_numpy(), ds[{"d_c": "dc", "d_p": "dp", "Delta": "delta"}[name]].to_numpy()))
    assert out["d_c"]["hi"] - out["d_c"]["lo"] > 0.0


# ------------------------------------------------------------------ the sets and T1, T2 cell table
CELLS_ALL = ["A_T0_ip", "A_T2_ip", "A_T2_v3b", "B_T0_ip", "B_T2_ip", "B_T0_v3b", "B_T2_v3b", "C_T2_ip", "C_R2_ip", "C_R3_ip"]


def test_unit_the_sets_are_made_of_the_cells_the_note_names():
    rows = [row(cell=c, scene=f"s99{k}", item=1) for k, c in enumerate(CELLS_ALL + ["D_T0_ip", "D_T2_ip"])]
    d = FN.prepare(FN.validate_rows(FN.apply_row_rule(raw_of(rows)))[0])
    got = {s[0]: sorted(FN.select_set(d, s)["cell"]) for s in FN.SETS}
    assert got == {"FIT T2 iphone_v2": ["A_T2_ip", "B_T2_ip"], "FIT T2 lidar_v3b": ["A_T2_v3b", "B_T2_v3b"], "FIT T0 iphone_v2": ["B_T0_ip"], "FIT T0 lidar_v3b": ["B_T0_v3b"],
                   "validation T2": ["C_T2_ip"], "validation repeats": ["C_R2_ip", "C_R3_ip"]}
    assert "D_T0_ip" not in d["cell"].tolist() and "D_T2_ip" not in d["cell"].tolist()
    assert all(sorted(FN.set_cells(s)) == got[s[0]] for s in FN.SETS)
    assert FN.HEADROOM_SETS == ("FIT T2 iphone_v2", "FIT T2 lidar_v3b", "validation T2")


def test_unit_sigma_cell_quantiles_are_over_plates_and_the_two_shares():
    # one cell, eight plates with sigma 1, 2, 3, 4, 4.5, 6, 12, 13; the plate with sigma 1 has five items, the others one: over ITEMS the quantiles would be different
    sig = [1.0, 2.0, 3.0, 4.0, 4.5, 6.0, 12.0, 13.0]
    rows = [row(cell="B_T2_ip", scene=f"s99{k}", item=j, sigma=s) for k, s in enumerate(sig) for j in range(1, (6 if k == 0 else 2))]
    d = prep(rows)
    r = FN.sigma_cells_table(d).iloc[0]
    assert r["cell"] == "B_T2_ip" and r["plates"] == 8 and r["items"] == 12 and r["share_le_4.5_pct"] == 62.5 and r["share_gt_12_pct"] == 12.5     # 12 itself is not above 12
    assert [r[f"q{p:02d}"] for p in FN.QUANTILES] == pytest.approx(list(np.percentile(sig, [5, 25, 50, 75, 95])))
    assert r["t2_set"] == "FIT T2 iphone_v2"
    assert not np.allclose([r[f"q{p:02d}"] for p in FN.QUANTILES], np.percentile(d["sigma"], [5, 25, 50, 75, 95]))


def test_unit_t1_orders_families_by_items_pools_the_few_and_cuts_the_bands_by_true_volume():
    rows, k = [], 0
    def add(fam, vt, n, cell="B_T2_ip"):
        nonlocal k
        for _ in range(n):
            k += 1
            rows.append(row(cell=cell, scene=f"s99{k:03d}", item=1, family=fam, vt=vt, vc=vt + 3.0, vp=vt + 1.0, A=10.0))
    add("Chips", 5.0, 6)
    add("Fruit", 8.0, 2)
    add("Cake", 15.0, 5)
    add("Edge", 10.0, 1)                                         # 10.0 is in [10, 20), not in [0, 10)
    add("Big", 20.0, 3)                                          # 20.0 is in neither band
    add("Chips", 6.0, 5, cell="B_T2_v3b")
    add("Small", 3.0, 4, cell="B_T0_ip")                         # a T0 row: not in T1
    add("Small", 3.0, 4, cell="C_T2_ip")                         # a validation row: not in T1
    t = FN.t1_table(prep(rows))
    ip_lt10 = t[(t["sensor"] == "iphone_v2") & (t["band"] == "<10")]
    assert ip_lt10["family"].tolist() == ["Chips", "Fruit", "families with fewer than 5 items", "all items of the band"]
    assert ip_lt10["items"].tolist() == [6, 2, 2, 8] and ip_lt10["share_of_band_pct"].tolist() == [75.0, 25.0, 25.0, 100.0] and ip_lt10["few"].tolist() == [False, True, True, False]
    assert ip_lt10.iloc[0]["d_c_mm"] == pytest.approx(3.0) and ip_lt10.iloc[0]["d_p_mm"] == pytest.approx(1.0) and ip_lt10.iloc[0]["area_cm2"] == 10.0
    ip_mid = t[(t["sensor"] == "iphone_v2") & (t["band"] == "10-20")]
    assert ip_mid["family"].tolist() == ["Cake", "Edge", "families with fewer than 5 items", "all items of the band"] and ip_mid["items"].tolist() == [5, 1, 1, 6]
    v3 = t[(t["sensor"] == "lidar_v3b") & (t["band"] == "<10") & (t["kind"] == "all")]
    assert v3["items"].tolist() == [5]
    md = FN.render_t1(t)
    assert "Chips" in md and "Fruit" not in md and "(1 families with fewer than 5 items together)" in md


# ------------------------------------------------------------------ rendering: every printed number sits under the header that names it
def md_tables(text: str) -> list:
    """[(caption, header, [dict per row])] for the Markdown tables of a block, the caption being the paragraph before the table."""
    out, prev = [], ""
    for chunk in text.split("\n\n"):
        lines = [ln for ln in chunk.splitlines() if ln.strip()]
        if lines and lines[0].startswith("|"):
            cells = lambda ln: [c.strip() for c in ln.strip().strip("|").split("|")]
            head = cells(lines[0])
            out.append((prev, head, [dict(zip(head, cells(ln))) for ln in lines[2:]]))
        elif lines:
            prev = lines[0]
    return out


def test_unit_the_rendered_tables_put_every_number_under_its_own_header():
    d = prep(_t4_rows())                                         # Vt = 100, A = 20: items of [3, 4.5): (Vc, Vp) = (101, 130), (102, 140); of [8, 10): Vc 200 to 230, Vp 110 to 140
    t2 = FN.per_set(d, FN.t2_bins)
    tabs = {cap.split("**")[1]: (head, rows) for cap, head, rows in md_tables(FN.render_per_set(t2, d, False, "sigma bin (mm)", "T2"))}
    head, rows = tabs["FIT T2 iphone_v2"]
    assert head == ["sigma bin (mm)", "items", "plates", "plane %", "APE R0", "APE CV", "APE C2", "APE C1", "signed CV", "signed C2", "d_c", "d_p", "Delta", "Vt"]
    r = {x["sigma bin (mm)"]: x for x in rows}
    assert r["[3, 4.5)"]["items"] == "2 (few)" and r["[3, 4.5)"]["plates"] == "2" and r["[3, 4.5)"]["plane %"] == "0"
    assert r["[3, 4.5)"]["APE CV"] == "1.5" and r["[3, 4.5)"]["APE R0"] == "1.5" and r["[3, 4.5)"]["APE C2"] == "35.0" and r["[3, 4.5)"]["signed CV"] == "+1.5" and r["[3, 4.5)"]["signed C2"] == "+35.0"
    assert r["[3, 4.5)"]["d_c"] == "0.75" and r["[3, 4.5)"]["d_p"] == "17.50" and r["[3, 4.5)"]["Delta"] == "-16.75" and r["[3, 4.5)"]["Vt"] == "100.0"       # 10 (Vc - Vt) / 20
    assert r["[8, 10)"]["items"] == "4 (few)" and r["[8, 10)"]["APE C2"] == "25.0" and r["[8, 10)"]["APE CV"] == "115.0" and r["[8, 10)"]["d_c"] == "57.50" and r["[8, 10)"]["d_p"] == "12.50"
    assert r["[0, 3)"]["items"] == "0 (few)" and r["[0, 3)"]["APE CV"] == "-" and r["[12, inf)"]["d_c"] == "-"
    assert [x["sigma bin (mm)"] for x in rows] == ["[0, 3)", "[3, 4.5)", "[4.5, 6)", "[6, 8)", "[8, 10)", "[10, 12)", "[12, inf)"]
    assert "validation repeats" in tabs and tabs["FIT T0 iphone_v2"][1][0]["items"] == "0 (few)"
    t3 = FN.per_set(d, FN.t3_bins)
    head3, rows3 = {cap.split("**")[1]: (head, rows) for cap, head, rows in md_tables(FN.render_per_set(t3, d, True, "r bin", "T3"))}["FIT T2 iphone_v2"]
    assert head3 == ["r bin", "items", "plates", "plane %", "sigma", "h", "APE R0", "APE CV", "APE C2", "APE C1", "CV - C2", "signed CV", "signed C2", "d_c", "d_p", "Delta", "Vt"]
    r3 = {x["r bin"]: x for x in rows3}["[0.1, 0.15)"]            # r = 4 / 30 = 0.133: the two items of sigma 4
    assert r3["sigma"] == "4.00" and r3["h"] == "30.0" and r3["APE CV"] == "1.5" and r3["APE C2"] == "35.0" and r3["CV - C2"] == "-33.5"


def test_unit_the_rendered_t1_t4_t5_t6_and_cell_tables_put_every_number_under_its_own_header(tmp_path):
    # T1 on a small hand-made set: Chips 6 items of 5 mL with Vc = 8, Vp = 6, A = 10
    rows = [row(cell="B_T2_ip", scene=f"s99{k:03d}", item=1, family="Chips", vt=5.0, vc=8.0, vp=6.0, A=10.0, h=4.0) for k in range(6)]
    rows += [row(cell="B_T2_ip", scene="s99100", item=1, family="Fruit", vt=8.0, vc=9.0, vp=9.0, A=10.0)]
    (_, head, tr), = md_tables(FN.render_t1(FN.t1_table(prep(rows))))[:1]
    assert head == ["sensor", "band (mL)", "family unit", "items", "plates", "share of band %", "Vt", "A", "h", "APE R0", "APE CV", "APE C2", "APE C1", "signed C2", "d_c", "d_p"]
    chips = tr[0]
    assert (chips["sensor"], chips["band (mL)"], chips["family unit"], chips["items"], chips["share of band %"], chips["Vt"], chips["A"], chips["h"]) == ("iphone_v2", "<10", "Chips", "6", "85.7", "5.0", "10.0", "4.0")
    assert (chips["APE R0"], chips["APE CV"], chips["APE C2"], chips["signed C2"], chips["d_c"], chips["d_p"]) == ("60.0", "60.0", "20.0", "+20.0", "3.00", "1.00")
    assert tr[1]["family unit"] == "(1 families with fewer than 5 items together)" and tr[1]["items"] == "1 (few)"
    # T4 on the hand-made example of the headroom test
    d = prep(_t4_rows())
    t4, picks = FN.t4_tables(d)
    (cap4, head4, tr4), (cap4b, head4b, tr4b) = md_tables(FN.render_t4(t4, picks))[:2]
    assert head4[:8] == ["set", "items", "plates", "R0", "CV", "C2", "C1", "lowest of CV, C2, C1"] and head4[8:10] == ["sigma bins of T2: median", "gain"]
    x = tr4[0]
    assert x["set"] == "FIT T2 iphone_v2" and x["items"] == "6" and x["R0"] == "105.0" and x["CV"] == "105.0" and x["C2"] == "30.0" and x["lowest of CV, C2, C1"] == "30.0 (C2)"
    assert x["sigma bins of T2: median"] == "15.0" and x["gain"] == "+15.0" and x["deciles of r: median"] == "15.0"
    assert head4b == ["set", "slicing", "picks"] and tr4b[0]["picks"] == "- CV - - C2 - -" and tr4b[0]["slicing"] == "sigma bins of T2"
    # T5
    t5 = pd.DataFrame([{"set": "S", "quantity": "d_c", "items": 12, "plates": 6, "scenes": 6, "pairs": 60, "slope": 0.51234, "lo": 0.2, "hi": 0.8, "replicates": 2000, "replicates_nan": 0, "seed": 1}])
    (_, h5, r5), = md_tables(FN.render_t5(t5))
    assert h5 == ["set", "quantity", "items (sigma < 12 mm)", "plates", "scenes", "pairs", "slope (mm per mm)", "95 % interval (scene clusters)"]
    assert r5[0] == {"set": "S", "quantity": "d_c", "items (sigma < 12 mm)": "12", "plates": "6", "scenes": "6", "pairs": "60", "slope (mm per mm)": "0.512", "95 % interval (scene clusters)": "[0.200, 0.800]"}
    # T6 and the cell table
    aux = write_aux(tmp_path)
    real, _ = FN.read_real(aux["real3"], aux["real_pub"])
    pool = FN.sim_pool(prep([row(cell="A_T2_ip", scene=f"s99{k:03d}", item=1, vt=100.0, vc=104.0, vp=100.0, A=10.0, sigma=3.0 + 0.01 * k) for k in range(5)]))
    cells, shifts = FN.real_tables(real, pool)
    (_, h6, r6), = md_tables(FN.render_t6_cells(cells))
    assert h6[:8] == ["scan", "item", "sigma", "h", "A", "Delta", "sim Delta: median [Q1, Q3]", "d_c"] and h6[-2:] == ["sim items", "sim plates"]
    k0 = r6[0]
    assert (k0["scan"], k0["item"], k0["sigma"], k0["h"], k0["A"], k0["Delta"], k0["d_c"], k0["d_p"]) == ("r1", "kiwi", "3.00", "31.0", "33.0", "1.21", "2.73", "1.52")
    assert k0["sim Delta: median [Q1, Q3]"] == "4.00 [4.00, 4.00]" and k0["sim d_c: median [Q1, Q3]"] == "4.00 [4.00, 4.00]" and k0["sim items"] == "5" and r6[2]["sim items"] == "0 (few)"
    (_, h7, r7), = md_tables(FN.render_t6_shift(shifts))
    assert h7[:3] == ["scan", "sigma", "items"] and r7[0]["scan"] == "r1" and r7[0]["d_c shift"] == sf_(shifts.iloc[0]["d_c_minus_sim"]) and r7[0]["sim median d_c"] == "4.00"
    chain, _ = FN.read_chain(aux["chain"])
    (_, h8, r8), = md_tables(FN.render_t6_chain(FN.chain_table(chain, pool)))
    assert h8[:3] == ["order", "scan", "item"] and r8[0]["order"] == "automatic" and r8[0]["Delta"] == "5.00" and r8[0]["err stock %"] == "+12.5"
    assert r8[0]["err carve %"] == "+12.5" and r8[0]["err plane %"] == "+6.2" and r8[2]["sim Delta: median [Q1, Q3]"] == "- -" and r8[2]["sim items"] == "0 (few)"       # 6.25 rounds to even
    # the cell table before T2
    sig = FN.sigma_cells_table(prep([row(cell="B_T2_ip", scene=f"s99{k}", item=1, sigma=s) for k, s in enumerate([1.0, 2.0, 3.0, 4.0, 5.0])]))
    (_, h9, r9), = md_tables(FN.render_cells(sig))
    assert h9 == ["cell", "T2 set", "plates", "items", "q05", "q25", "q50", "q75", "q95", "share <= 4.5 mm %", "share > 12 mm %"]
    assert r9[0] == {"cell": "B_T2_ip", "T2 set": "FIT T2 iphone_v2", "plates": "5", "items": "5", "q05": "1.20", "q25": "2.00", "q50": "3.00", "q75": "4.00", "q95": "4.80", "share <= 4.5 mm %": "80.0",
                     "share > 12 mm %": "0.0"}


def sf_(x, nd=2):
    return FN.sf(x, nd)


# ------------------------------------------------------------------ the row rule
def toy_rows(seed=7):
    """A made-up dataset: every kept cell, plates with 3 items, a HOLD item in each A plate, and the older development plates (set D)."""
    rng = np.random.default_rng(seed)
    rows = []
    sets = {"A": ("s990", ["A_T0_ip", "A_T2_ip", "A_T2_v3b"], 6), "B": ("s991", ["B_T0_ip", "B_T2_ip", "B_T0_v3b", "B_T2_v3b"], 6), "C": ("s992", ["C_T2_ip", "C_R2_ip", "C_R3_ip"], 6),
            "D": ("s993", ["D_T0_ip", "D_T2_ip"], 3)}
    for _, (prefix, cells, nsc) in sets.items():
        for p in range(nsc):
            scene = f"{prefix}{p:03d}"
            sigma, path = float(rng.uniform(1.8, 14.0)), int(rng.integers(0, 2))
            for cell in cells:
                for it in range(3):
                    vt = float(rng.uniform(4.0, 150.0))
                    rows.append(row(cell=cell, scene=scene, item=it + 1, vt=vt, vc=vt * float(rng.uniform(0.9, 1.0 + 0.03 * sigma)), vp=vt * float(rng.uniform(0.85, 1.1)),
                                    vs=None, A=float(rng.uniform(8, 70)), h=float(rng.uniform(5, 50)), sigma=sigma, path=path, family=f"F{it}"))
                if cell.startswith(("A_", "D_")):
                    rows.append(row(cell=cell, scene=scene, item=9, vt=float(rng.uniform(4, 100)), sigma=sigma, path=path, family="HOLDFAM", hold=1))
    for r in rows:
        r["geom_vol_ml"] = r["dual_v_stock"] = r["dual_v_carve"]                 # Vs = Vc on the toy rows
    return pd.DataFrame(rows)[list(FN.READ_COLS)]


def poison(raw: pd.DataFrame) -> pd.DataFrame:
    """Change every value of every HOLD row and every set-D row except the two columns the rule reads (hold, set)."""
    p = raw.copy()
    m = ((p["hold"] == 1) | (p["set"] == "D")).to_numpy()
    junk = [np.nan, np.inf, -1.0, 1e300, 0.0]
    for k, c in enumerate(["true_vol_ml", "geom_vol_ml", "dual_v_stock", "dual_v_carve", "dual_v_plane", "f_footprint_cm2", "height_med_mm", "dual_sigma_mm", "n_gt"]):
        p[c] = p[c].astype(float)
        p.loc[m, c] = junk[k % len(junk)]
    p.loc[m, "dual_path_plane"] = 7
    p.loc[m, "item_id"] = 0
    p.loc[m, "scored"] = False
    p.loc[m, "family"] = "POISON"
    p.loc[m, "scene"] = "s996500"                                # the second sealed set: a kept row there would be refused
    p.loc[m, "celltag"] = "B_T2_ip"
    p.loc[m, "capture"] = "T2"
    p.loc[m, "sensor"] = "ip"
    return p


def write_aux(tmp: Path) -> dict:
    """Small real-cell, size-policy and chain files."""
    real3 = pd.DataFrame({"scan": ["r1", "r1", "r2", "r2"], "item": ["kiwi", "yam", "kiwi", "yam"], "truth_ml": [90.0, 250.0, 90.0, 250.0], "vs": [99.0, 258.0, 90.0, 249.0], "vc": [99.0, 258.0, 90.0, 249.0],
                          "vp": [95.0, 248.0, 80.0, 221.0], "area_cm2": [33.0, 67.0, 33.0, 67.0], "sigma_mm": [3.0, 3.0, 6.0, 6.0]})
    pub = real3[["scan", "item", "truth_ml", "vs", "vc", "vp"]].copy()
    pub["hmed"] = [31.0, 41.0, 27.0, 35.0]
    pub["P0_ml"] = 1.0
    chain = pd.DataFrame({"order": ["automatic"] * 4 + ["masks-first"] * 4, "scan_folder": ["r1_scan", "r1_scan", "r2_scan", "r2_scan"] * 2, "food_name": ["kiwi", "yam", "kiwi", "yam"] * 2,
                          "vol_truth_ml": [90.0, 250.0] * 4, "stock_ml": [100.0] * 8, "carve_ml": [110.0] * 8, "plane_ml": [100.0] * 8, "sigma_mm": [3.1, 3.1, 6.1, 6.1] * 2,
                          "footprint_cm2": [20.0] * 8, "height_med_mm": [30.0] * 8, "err_stock_pct": [12.5] * 8, "err_carve_pct": [12.5] * 8, "err_plane_pct": [6.25] * 8, "status": ["ok"] * 8,
                          "valid_volume": [True] * 8, "scan_valid": [True] * 8})
    paths = {"real3": tmp / "real_cells3.csv", "real_pub": tmp / "real_cells.csv", "chain": tmp / "three_volumes.csv"}
    real3.to_csv(paths["real3"], index=False)
    pub.to_csv(paths["real_pub"], index=False)
    chain.to_csv(paths["chain"], index=False)
    return paths


def run_toy(tmp: Path, name: str, raw: pd.DataFrame, **kw) -> Path:
    rows_path = tmp / f"{name}.csv"
    raw.to_csv(rows_path, index=False)
    aux = write_aux(tmp)
    out = tmp / f"out_{name}"
    FN.run(out=out, rows=rows_path, real3=aux["real3"], real_pub=aux["real_pub"], chain=aux["chain"], hold_list=None, doc=None, paste=False, allow_dirty=True, B=30, **kw)
    return out


def test_unit_the_row_rule_drops_hold_and_set_d_before_any_check():
    raw = poison(toy_rows())
    kept = FN.apply_row_rule(raw)
    assert (kept["hold"] == 0).all() and set(kept["set"]) <= {"A", "B", "C"}
    use, info = FN.validate_rows(kept)                           # NaN, inf, duplicate keys and a sealed scene id in the dropped rows raise nothing
    assert len(use) == len(kept) == info["rows_used"] and info["rows_unusable_dropped"] == 0
    bad = toy_rows()
    bad.loc[bad.index[0], "dual_v_carve"] = np.nan                # the same defect in a KEPT row is refused
    with pytest.raises(ValueError, match="non-finite"):
        FN.validate_rows(FN.apply_row_rule(bad))
    bad = toy_rows()
    bad.loc[(bad["hold"] == 0) & (bad["scene"] == "s990000"), "scene"] = "s996500"       # one whole plate of set A carries a scene id of the second sealed set
    with pytest.raises(PermissionError):
        FN.validate_rows(FN.apply_row_rule(bad))


def test_unit_the_poison_test_changing_any_value_of_a_hold_or_set_d_row_changes_no_output(tmp_path):
    raw = toy_rows()
    assert ((raw["hold"] == 1).sum() > 0) and ((raw["set"] == "D").sum() > 0)
    a = run_toy(tmp_path, "clean", raw)
    b = run_toy(tmp_path, "poisoned", poison(raw))
    files = sorted(p.name for p in a.iterdir())
    assert files == sorted(p.name for p in b.iterdir()) and "NOISE_TABLES.md" in files and "t5_slopes.csv" in files
    for name in files:
        if name in ("SOURCES.json", "NOISE_TABLES.md"):
            continue
        assert (a / name).read_bytes() == (b / name).read_bytes(), name
    # the generated tables: every block equal, except that the block of the rows read names the sha256 of the input FILE, which of course holds the poisoned bytes
    ba, bb = FN.parse_blocks((a / "NOISE_TABLES.md").read_text()), FN.parse_blocks((b / "NOISE_TABLES.md").read_text())
    assert list(ba) == list(bb) == list(FN.BLOCK_NAMES)
    for name in ba:
        if name == "rows_noise":
            drop = lambda t: "\n".join(ln for ln in t.splitlines() if not ln.startswith("| rows file |"))
            assert drop(ba[name]) == drop(bb[name]) and ba[name] != bb[name]
        else:
            assert ba[name] == bb[name], name
    sa, sb = json.loads((a / "SOURCES.json").read_text()), json.loads((b / "SOURCES.json").read_text())
    for s in (sa, sb):
        s["inputs"]["rows"].pop("sha256")
        s["inputs"]["rows"].pop("bytes")
        s["inputs"]["rows"].pop("path")
        s["outputs"].pop("NOISE_TABLES.md", None)
    assert sa["inputs"] == sb["inputs"] and sa["outputs"] == sb["outputs"]
    # and the poison is not a no-op: the same change in the kept rows does change the output
    kept_poison = raw.copy()
    kept_poison.loc[(kept_poison["set"] == "B") & (kept_poison["hold"] == 0) & (kept_poison["celltag"] == "B_T2_ip"), "dual_v_carve"] *= 1.5
    kept_poison["geom_vol_ml"] = kept_poison["dual_v_stock"] = kept_poison["dual_v_carve"]
    c = run_toy(tmp_path, "kept_changed", kept_poison)
    assert (a / "t2_sigma_bins.csv").read_bytes() != (c / "t2_sigma_bins.csv").read_bytes()


def test_unit_the_usable_rule_is_the_study_rule():
    rows = [row(item=1), row(item=2, scored=False), row(item=3, n_gt=2), row(item=4, vt=1.0), row(item=5, vt=1.0001), row(item=6, vs=np.nan, vc=100.0)]
    df = raw_of(rows)                                            # item 6: no finite stock volume
    study = SS.usable(df.reset_index(drop=True))
    assert np.flatnonzero(FN.usable_mask(df)).tolist() == [0, 4] and study["item_id"].tolist() == [1, 5]     # scored, one owner, finite, true volume strictly above 1 mL


def test_unit_validation_refuses_what_it_should_among_the_kept_rows():
    base = [row(item=1), row(item=2, scene="s990002")]
    for field, value, msg in (("f_footprint_cm2", 0.0, "not positive"), ("dual_sigma_mm", -1.0, "not positive"), ("dual_path_plane", 2, "must be 0 or 1"), ("height_med_mm", np.inf, "non-finite")):
        df = raw_of(base)
        df.loc[0, field] = value
        with pytest.raises(ValueError, match=msg):
            FN.validate_rows(FN.apply_row_rule(df))
    with pytest.raises(ValueError, match="duplicate"):
        FN.validate_rows(FN.apply_row_rule(raw_of([row(item=1), row(item=1)])))
    with pytest.raises(ValueError, match="sigma is not constant"):
        FN.validate_rows(FN.apply_row_rule(raw_of([row(item=1, sigma=3.0), row(item=2, sigma=3.5)])))
    with pytest.raises(ValueError, match="gate path"):
        FN.validate_rows(FN.apply_row_rule(raw_of([row(item=1, path=0), row(item=2, path=1)])))
    with pytest.raises(ValueError, match="HOLD family"):
        FN.validate_rows(FN.apply_row_rule(raw_of([row(item=1, family="Burrito")])), hold_families=["Burrito"])
    FN.validate_rows(FN.apply_row_rule(raw_of([row(item=1, family="Burrito", hold=1)])), hold_families=["Burrito"])     # a HOLD row is dropped before the family check


def test_unit_the_csv_is_read_with_round_trip_floats(tmp_path):
    v = 0.1 + 0.2                                                # 0.30000000000000004
    raw = raw_of([row(item=1, vt=100.0, vs=v * 100)])
    p = tmp_path / "r.csv"
    raw.to_csv(p, index=False)
    back = FN.read_rows(p)
    assert back["dual_v_stock"][0] == v * 100 and back["true_vol_ml"][0] == 100.0 and set(back.columns) == set(FN.READ_COLS)


# ------------------------------------------------------------------ T6
def test_unit_the_real_scan_window_is_closed_at_0_3_mm_and_the_pool_is_iphone_v2_60_ml_and_above():
    sig = {"in_hi": 5.3, "in_lo": 4.7, "in_eq": 5.0, "out_hi": 5.301, "out_lo": 4.699, "tol_in": 5.3 + 5e-10, "tol_out": 5.3 + 2e-9}
    rows, k = [], 0
    for name, s in sig.items():
        k += 1
        rows.append(row(cell="A_T0_ip", scene=f"s99{k:03d}", item=1, vt=100.0, vc=110.0, vp=100.0, A=10.0, sigma=s, family=name))     # any capture of iphone_v2 counts
    k += 1
    rows.append(row(cell="C_R2_ip", scene="s99100", item=1, vt=60.0, vc=110.0, vp=100.0, A=10.0, sigma=5.0, family="eq60"))            # exactly 60 mL: in
    rows.append(row(cell="C_R3_ip", scene="s99101", item=1, vt=59.999, vc=110.0, vp=100.0, A=10.0, sigma=5.0, family="lt60"))          # below 60 mL: out
    rows.append(row(cell="B_T2_v3b", scene="s99102", item=1, vt=100.0, vc=110.0, vp=100.0, A=10.0, sigma=5.0, family="v3b"))           # lidar_v3b: out
    d = prep(rows)
    pool = FN.sim_pool(d)
    assert sorted(pool["family"]) == sorted(list(sig) + ["eq60"])
    w = FN.window_rows(pool, 5.0)
    assert sorted(w["family"]) == sorted(["in_hi", "in_lo", "in_eq", "tol_in", "eq60"])
    assert FN.REAL_WINDOW_MM == 0.3 and FN.REAL_MIN_ML == 60.0
    st = FN.ref_stats(w)
    assert st["sim_items"] == 5 and st["sim_plates"] == 5 and st["sim_few"] is False
    assert st["sim_delta_med"] == pytest.approx(10.0) and st["sim_delta_q1"] == pytest.approx(10.0)       # 10 (110 - 100) / 10
    assert st["sim_d_c_med"] == pytest.approx(10.0 * (110.0 - 100.0) / 10.0) and st["sim_d_p_med"] == pytest.approx(0.0, abs=1e-9)
    assert FN.window_rows(pool, 50.0).empty and FN.ref_stats(FN.window_rows(pool, 50.0))["sim_items"] == 0


def test_unit_ref_stats_quartiles_are_numpy_percentiles_and_plates_are_distinct_plates():
    # five items in two plates (3 + 2); Delta = 10 (Vc - Vp) / 10 = Vc - 100 = 0, 2.5, 5, 7.5, 10
    rows = [row(cell="A_T2_ip", scene=("s99001" if k < 3 else "s99002"), item=(k + 1 if k < 3 else k - 2), vt=100.0, vc=100.0 + 10.0 * k / 4.0, vp=100.0, A=10.0, sigma=5.0) for k in range(5)]
    st = FN.ref_stats(prep(rows))
    assert [st["sim_delta_q1"], st["sim_delta_med"], st["sim_delta_q3"]] == pytest.approx([2.5, 5.0, 7.5])
    assert st["sim_items"] == 5 and st["sim_plates"] == 2 and st["sim_few"] is False


def test_unit_real_tables_shift_lines_and_chain_rows(tmp_path):
    aux = write_aux(tmp_path)
    real, checks = FN.read_real(aux["real3"], aux["real_pub"])
    assert real["hmed"].tolist() == [31.0, 41.0, 27.0, 35.0] and checks["cells"] == 4 and max(checks["max_abs_diff_between_files"].values()) == 0.0
    pool = FN.sim_pool(prep([row(cell="A_T2_ip", scene=f"s99{k:03d}", item=1, vt=100.0, vc=104.0, vp=100.0, A=10.0, sigma=3.0 + 0.01 * k) for k in range(5)]))
    cells, shifts = FN.real_tables(real, pool)
    kiwi = cells.iloc[0]
    assert kiwi["delta_mm"] == pytest.approx(10.0 * (99.0 - 95.0) / 33.0) and kiwi["d_c_mm"] == pytest.approx(10.0 * (99.0 - 90.0) / 33.0) and kiwi["d_p_mm"] == pytest.approx(10.0 * (95.0 - 90.0) / 33.0)
    assert kiwi["h_mm"] == 31.0 and kiwi["sim_items"] == 5 and kiwi["sim_d_c_med"] == pytest.approx(4.0) and cells.iloc[2]["sim_items"] == 0
    s1 = shifts[shifts["scan"] == "r1"].iloc[0]
    mean_dc = (10.0 * (99.0 - 90.0) / 33.0 + 10.0 * (258.0 - 250.0) / 67.0) / 2.0
    assert s1["real_d_c_mean"] == pytest.approx(mean_dc) and s1["d_c_minus_sim"] == pytest.approx(mean_dc - 4.0) and s1["sim_d_c_med"] == pytest.approx(4.0)
    mean_dp = (10.0 * (95.0 - 90.0) / 33.0 + 10.0 * (248.0 - 250.0) / 67.0) / 2.0
    assert s1["d_p_minus_sim"] == pytest.approx(mean_dp) and s1["sim_d_p_med"] == pytest.approx(0.0, abs=1e-9)        # the pool has Vp = Vt, so its median d_p is 0
    chain, cc = FN.read_chain(aux["chain"])
    ct = FN.chain_table(chain, pool)
    assert len(ct) == 8 and cc["rows"] == 8 and ct["scan"].tolist()[:4] == ["r1", "r1", "r2", "r2"]
    assert (ct["delta_mm"] == 10.0 * (110.0 - 100.0) / 20.0).all()                                   # 5.0 mm from the file's carve and plane volumes and its footprint
    assert (ct["err_stock_pct"] == 12.5).all() and (ct["err_carve_pct"] == 12.5).all() and (ct["err_plane_pct"] == 6.25).all()    # as the file gives them
    assert ct["sim_items"].tolist() == [5, 5, 0, 0, 5, 5, 0, 0]                                      # window around the row's own sigma (3.1 holds the items at 3.0 to 3.04)


def test_unit_real_files_that_disagree_or_chain_rows_that_are_not_ok_are_refused(tmp_path):
    aux = write_aux(tmp_path)
    pub = pd.read_csv(aux["real_pub"])
    pub.loc[0, "vc"] += 1.0
    pub.to_csv(aux["real_pub"], index=False)
    with pytest.raises(ValueError, match="differ"):
        FN.read_real(aux["real3"], aux["real_pub"])
    chain = pd.read_csv(aux["chain"])
    chain.loc[3, "status"] = "failed"
    chain.to_csv(aux["chain"], index=False)
    with pytest.raises(ValueError, match="status ok"):
        FN.read_chain(aux["chain"])


# ------------------------------------------------------------------ the one command, the blocks, the document
def test_unit_the_command_writes_the_files_deterministically_and_the_blocks_come_in_document_order(tmp_path):
    raw = toy_rows()
    a, b = run_toy(tmp_path, "one", raw), run_toy(tmp_path, "two", raw)
    expected = {"t1_small_items", "t2_sigma_cells", "t2_sigma_bins", "t3_r_bins", "t3b_sigma_deciles", "t3b_r_deciles", "t4_headroom", "t4_picks", "t5_slopes", "t6_real_cells", "t6_real_shift",
                "t6_chain_masks"}
    assert {p.stem for p in a.glob("*.csv")} == expected and (a / "SOURCES.json").exists() and (a / "NOISE_TABLES.md").exists()
    for p in a.iterdir():
        if p.name != "SOURCES.json":
            assert p.read_bytes() == (b / p.name).read_bytes(), p.name
    tables = (a / "NOISE_TABLES.md").read_text()
    assert list(FN.parse_blocks(tables)) == list(FN.BLOCK_NAMES)
    src = json.loads((a / "SOURCES.json").read_text())
    rows_csv = tmp_path / "one.csv"
    assert src["inputs"]["rows"]["sha256"] == hashlib.sha256(rows_csv.read_bytes()).hexdigest() and src["inputs"]["rows"]["rows_in_file"] == len(raw)
    assert src["inputs"]["rows"]["rows_used"] == int(((raw["hold"] == 0) & (raw["set"] != "D")).sum()) and src["note_sha256"] == FN.NOTE_SHA256
    assert src["outputs"]["t5_slopes.csv"] == hashlib.sha256((a / "t5_slopes.csv").read_bytes()).hexdigest() and src["constants"]["boot_B"] == 30
    t2 = pd.read_csv(a / "t2_sigma_bins.csv")
    assert set(t2["set"]) == set(FN.SET_NAMES) and (t2.groupby("set").size() == 7).all()
    assert (pd.read_csv(a / "t3_r_bins.csv").groupby("set").size() == 10).all() and (pd.read_csv(a / "t3b_r_deciles.csv").groupby("set").size() == 10).all()
    # the plates of every sigma bin of a set add up to the plates of the set (sigma is one value per plate)
    d = FN.prepare(FN.validate_rows(FN.apply_row_rule(raw))[0])
    for spec in FN.SETS:
        ds = FN.select_set(d, spec)
        assert t2.loc[t2["set"] == spec[0], "plates"].sum() == ds["plate"].nunique() and t2.loc[t2["set"] == spec[0], "items"].sum() == len(ds)


def test_unit_blocks_are_pasted_between_markers_and_the_note_is_not_touched():
    doc = "note\n<!-- blockN: a -->\nold\n<!-- endN: a -->\nmid\n<!-- blockN: b -->\n<!-- endN: b -->\nend\n"
    new = FN.paste_blocks(doc, {"a": FN.block("a", "A1\nA2"), "b": FN.block("b", "B")})
    assert new == "note\n<!-- blockN: a -->\nA1\nA2\n<!-- endN: a -->\nmid\n<!-- blockN: b -->\nB\n<!-- endN: b -->\nend\n"
    with pytest.raises(ValueError):
        FN.paste_blocks(doc, {"a": FN.block("a", "x")})                                  # a region without a generated block
    with pytest.raises(ValueError):
        FN.paste_blocks(doc, {"a": FN.block("a", "x"), "b": FN.block("b", "y"), "c": FN.block("c", "z")})      # a generated block without a region
    part = FN.paste_blocks(doc, {"b": FN.block("b", "Q")}, partial=True)
    assert "old" in part and "Q" in part
    with pytest.raises(ValueError):
        FN.paste_blocks(doc, {"zzz": FN.block("zzz", "Q")}, partial=True)
    assert FN.parse_blocks(new) == {"a": FN.block("a", "A1\nA2"), "b": FN.block("b", "B")}


def test_unit_the_document_check_finds_a_wrong_note_a_stale_block_and_an_unlisted_number(tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    blocks = {"a": FN.block("a", "| 12.5 | 3 | -0.4 |")}
    (out / "NOISE_TABLES.md").write_text(FN.tables_md(blocks))
    filler = "n" * FN.NOTE_BYTES
    doc = tmp_path / "doc.md"
    doc.write_text(filler + "\n## 1. Heading 99\n" + blocks["a"] + "\nThe value is 12.5 mm and 3 items, -0.4 below.\n")
    problems = FN.check(doc, out)
    assert any("planner's note" in p for p in problems) and not any("numbers of the prose" in p for p in problems) and not any("block" in p for p in problems)
    doc.write_text(filler + "\n" + FN.block("a", "| 12.6 | 3 | -0.4 |") + "\nThe value is 7.7 mm, 0.4 below and -12.5.\n")
    problems = FN.check(doc, out)
    assert any("differs from NOISE_TABLES.md" in p for p in problems)
    bad = [p for p in problems if "numbers of the prose" in p][0]
    assert "7.7" in bad and "-12.5" in bad and "0.4" not in bad.replace("-0.4", "")
    assert FN.numbers_not_found(filler + "\nT2 and iphone_v2 and lidar_v3b and 0.3 mm\n", "| 0.3 |") == []        # digits inside words are not numbers; a number of the note's own text would be allowed


def test_unit_the_note_prefix_is_checked_by_sha256():
    assert FN.NOTE_BYTES == 5746 and FN.NOTE_SHA256.startswith("3c72d60fe9f90b10")
    assert not FN.note_prefix_ok(b"x" * 10) and not FN.note_prefix_ok(b"x" * FN.NOTE_BYTES)


def test_doc_starts_with_the_planners_note_byte_for_byte():
    data = (REPO / "docs/FULL_PLATES_NOISE.md").read_bytes()
    assert FN.note_prefix_ok(data)
    assert hashlib.sha256(data[:FN.NOTE_BYTES]).hexdigest() == FN.NOTE_SHA256
    if NOTE_FILE.exists():
        assert data[:FN.NOTE_BYTES] == NOTE_FILE.read_bytes()


def test_unit_the_generated_readings_name_the_constants_of_the_tool():
    text = FN.render_readings()
    for needle in (str(FN.FEW_ITEMS), str(FN.BOOT_B), str(FN.BOOT_SEED), "0.3 mm", "60 mL", "hold", "set D", "train set only", "hmed", "log_blend", "closed on the left and open on the right",
                   "A_T0_ip", "B_T0_v3b", "C_R2_ip", "per set, over items", "Theil-Sen"):
        assert needle.lower() in text.lower(), needle
    assert text.count("\n") + 1 >= 12


def test_unit_the_tool_refuses_to_run_with_uncommitted_code(tmp_path):
    def git(*a):
        return subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@example.com", *a], capture_output=True, text=True, check=True)
    git("init", "-q")
    for f in FN.CODE_FILES:
        (tmp_path / f).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / f).write_text("x = 1\n")
    git("add", ".")
    git("commit", "-q", "-m", "c")
    st = FN.require_clean_code(False, tmp_path)
    assert st["code_dirty"] is False and len(st["git_head"]) == 40 and set(st["code_sha256"]) == set(FN.CODE_FILES)
    (tmp_path / FN.CODE_FILES[0]).write_text("x = 2\n")
    with pytest.raises(SystemExit, match="REFUSED"):
        FN.require_clean_code(False, tmp_path)
    assert FN.require_clean_code(True, tmp_path)["code_dirty"] is True
