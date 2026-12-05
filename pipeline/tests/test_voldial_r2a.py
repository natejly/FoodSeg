"""The offline formulas and the analysis of round 2a (docs/VOL_DIAL.md A4 and its readings) on SYNTHETIC rows and, where the committed round-1 file exists, against the scorer's own matrix.  numpy / pandas only."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import size_policy as SP  # noqa: E402
from eval import voldial_knobs as K  # noqa: E402
from eval import voldial_r2a as R  # noqa: E402
from eval import voldial_r2a_io as IO  # noqa: E402
from eval import voldial_score as VS  # noqa: E402
from tools import voldial_r2a_f5table as F5T  # noqa: E402
from tools import voldial_r2a_inputs as INP  # noqa: E402
from tools import voldial_r2a_run as RUN  # noqa: E402

ROUND1 = Path(__file__).resolve().parents[2] / "results/voldial/round1/r1_items.csv"


def frame(n_items=12, seed=0, capture="T2") -> pd.DataFrame:
    """Synthetic term frame: two sensors, n_items items, 4 categories; volumes with a bias and a scatter; terms that add up to v_carve."""
    rng = np.random.default_rng(seed)
    rows = []
    for sensor in ("ip", "v3b"):
        for i in range(n_items):
            true = float(rng.uniform(8, 200))
            raw = true * float(rng.uniform(0.95, 1.2))
            shell = raw * float(rng.uniform(0.0, 0.1))
            q = float(rng.uniform(0.02, 0.23))
            hm = -q * (raw + shell)
            env = true * float(rng.uniform(1.0, 1.4))
            plane = env * float(rng.uniform(0.75, 0.9))
            gate = bool(rng.uniform() > 0.2)
            carve = raw + shell + hm
            rows.append({"scene": f"s{i}", "item_id": 1, "gt_id": 1, "sensor": sensor, "capture": capture, "category": f"c{i % 4}", "object": f"o{i}", "true_vol_ml": true, "gate_used": gate,
                         "v_stock": carve if gate else plane, "v_carve": carve, "v_plane": plane, "v_env": env, "x_height_med_mm": float(rng.uniform(3, 60)), "b2_carve_raw_ml": raw, "b2_shell": shell,
                         "b2_hidden_model": hm})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ F9
def test_plane_k_is_linear_in_k_with_the_floor():
    T = pd.DataFrame({"sensor": ["ip"] * 4, "scene": list("abcd"), "gt_id": [1] * 4, "v_env": [100.0, 100.0, 100.0, 100.0], "v_plane": [80.0, 100.0, 50.0, 90.0]})
    assert np.allclose(R.plane_k(T, 1.0), T["v_plane"])
    assert np.allclose(R.plane_k(T, 0.0), 100.0)
    assert np.allclose(R.plane_k(T, 2.0), [60.0, 100.0, 50.0, 80.0])
    assert np.allclose(R.plane_k(T, 3.0), [50.0, 100.0, 50.0, 70.0])                       # floored at half the envelope
    out = R.plane_k(T, 0.5)
    assert np.allclose(out[[0, 1, 3]], [90.0, 100.0, 95.0]) and np.isnan(out[2])           # the floored row cannot be recomputed below k = 1
    out = R.plane_k(T, 0.5, {("ip", "c", 1): 70.0})
    assert out[2] == 70.0
    assert list(R.floored_rows(T)) == [False, False, True, False]


# ------------------------------------------------------------------ F3 x F4 against the shipped functions
def shipped_carve(raw, t_area, f, h, s):
    """The order of foodscan.run_meal.carved with the shipped excess model and the harness's scaling: shell term first (the last line of volume.carve_shell_model_ml), then the hidden subtraction."""
    from foodscan import hull_excess as HE
    out = max(raw - s * t_area, 0.5 * raw) if s != 0 else raw
    x = float(K.scaled_excess(HE.excess_ml, h)("frac", f, out, False))
    return out - x


@pytest.mark.parametrize("h", R.HS_GRID)
@pytest.mark.parametrize("s", R.SS_GRID)
def test_carve_f34_equals_the_shipped_order(h, s):
    pytest.importorskip("foodscan.hull_excess")
    from foodscan import hull_excess as HE
    for raw, t_area, fp, vh in ((100.0, -6.0, 18.0, 90.0), (5.0, -6.5, 1.5, 4.0), (240.0, 3.0, 60.0, 230.0)):
        f = {"ok": 1, "footprint_cm2": fp, "V_ml": vh}
        out1 = max(raw - 1.0 * t_area, 0.5 * raw)
        x1 = float(HE.excess_ml("frac", f, out1, False))
        T = pd.DataFrame({"b2_carve_raw_ml": [raw], "b2_shell": [out1 - raw], "b2_hidden_model": [-x1]})
        assert R.carve_f34(T, h, s)[0] == pytest.approx(shipped_carve(raw, t_area, f, h, s), abs=1e-9, rel=1e-12)


def test_carve_f34_at_stock_gives_the_stored_volume_and_is_not_additive():
    T = frame(40, 3)
    assert np.allclose(R.carve_f34(T, 1.0, 1.0), T["v_carve"], atol=1e-9)
    add = T["v_carve"] + (2.0 - 1.0) * T["b2_shell"]
    exact = R.carve_f34(T, 1.0, 2.0)
    assert np.all(exact < add) and np.any(np.abs(exact - add) > 1e-3)                       # the interaction (s - 1) x shell x q is real, small and negative
    assert np.allclose(R.carve_f34(T, 0.0, 1.0), T["b2_carve_raw_ml"] + T["b2_shell"])      # no hidden subtraction


# ------------------------------------------------------------------ blends, gate, pairs, counts
def test_log_blend_endpoints_and_floor():
    a, b = np.array([100.0, 0.2, 50.0]), np.array([80.0, 3.0, 50.0])
    assert np.array_equal(R.log_blend(a, b, 1.0), a) and np.array_equal(R.log_blend(a, b, 0.0), b)
    m = R.log_blend(a, b, 0.5)
    assert m[0] == pytest.approx(np.sqrt(100 * 80)) and m[1] == pytest.approx(np.sqrt(1.0 * 3.0)) and m[2] == pytest.approx(50.0)


def test_gate_with_replaces_only_the_carve_path():
    T = frame(10, 1)
    v = R.gate_with(T, np.full(len(T), -1.0))
    g = T["gate_used"].to_numpy()
    assert np.all(v[g] == -1.0) and np.allclose(v[~g], T["v_stock"].to_numpy()[~g])
    v2 = R.gate_with(T, T["v_stock"].to_numpy(), np.full(len(T), -2.0))
    assert np.all(v2[~g] == -2.0) and np.allclose(v2[g], T["v_stock"].to_numpy()[g])


def test_count_changes():
    assert R.count_changes({"est": "stock"}) == (0, 0.0)
    assert R.count_changes({"est": "carve"}) == (1, 0.0)
    n, d = R.count_changes({"est": "stock", "hs": 0.5, "ss": 1.5, "mk": 0.75, "vf": 0.0})
    assert n == 4 and d == pytest.approx(0.5 + 0.5 + 0.25 + 1.0)
    assert R.count_changes({"est": "plane", "uk": 0.75}) == (2, 0.25)
    assert R.count_changes({"est": "blend", "w": 0.5}) == (2, 0.0)
    assert R.count_changes({"est": "P3", "tau": 20.0}) == (2, 0.0)
    assert R.count_changes({"est": "pair", "w": 1.0}) == (1, 0.0)


def test_cfgs_add_twice_must_agree():
    C = R.Cfgs()
    C.add("a|stock", [1.0, 2.0], "F2", "carve", {})
    C.add("a|stock", [1.0, 2.0 + 1e-12], "F34", "carve", {})
    assert C.info["a|stock"]["families"] == {"F2", "F34"}
    with pytest.raises(AssertionError):
        C.add("a|stock", [1.0, 2.5], "F9", "carve", {})


def test_build_single_names_and_consistency():
    T = frame(10, 2)
    C, info = R.build_single(T)
    M = R.Matrix2(T, C)
    for n in ("stock|stock", "carve|stock", "plane|stock", "plane|uk2", "stock|uk0.5", "blend|w0.5", "carve|hs0.5_ss1.5", "stock|hs1.5_ss0", "P3|tau20", "P5|h10"):
        assert n in M.name_idx, n
    assert info["f9_skipped_k"] == []
    assert M.cfgs[M.stock_idx]["changes"] == 0
    assert np.allclose(M.V[:, M.name_idx["carve|stock"]], T["v_carve"]) and np.allclose(M.V[:, M.name_idx["plane|uk1.5"]], R.plane_k(T, 1.5))
    # P3 / P5 are the policies of eval.size_policy with the stock volumes
    j = M.name_idx["P3|tau40"]
    assert np.allclose(M.V[:, j], SP.apply("P3", {"tau": 40.0}, T["v_stock"], T["v_carve"], T["v_plane"], T["x_height_med_mm"]))
    # the shipped gate is the 'no change' candidate of every family
    for fam in R.FAMILIES:
        assert M.family_mask(fam)[M.stock_idx]


def test_build_single_with_floored_rows_skips_unknown_k():
    T = frame(10, 5)
    T.loc[3, "v_plane"] = 0.5 * T.loc[3, "v_env"]
    C, info = R.build_single(T)
    assert info["f9_skipped_k"] == [0.5, 0.75]
    rr = {0.5: {(T["sensor"].iat[3], T["scene"].iat[3], 1): 0.7 * T["v_env"].iat[3]}, 0.75: {(T["sensor"].iat[3], T["scene"].iat[3], 1): 0.6 * T["v_env"].iat[3]}}
    C, info = R.build_single(T, None, rr)
    assert info["f9_skipped_k"] == []
    assert C.vols["plane|uk0.5"][3] == pytest.approx(0.7 * T["v_env"].iat[3])


def test_f5_frames_enter_the_f5_and_f5f34_families():
    T = frame(10, 7)
    Tk = T.copy()
    Tk["v_carve"] = T["v_carve"] * 1.05
    Tk["v_stock"] = np.where(T["gate_used"], Tk["v_carve"], T["v_stock"])
    Tk["b2_carve_raw_ml"] = T["b2_carve_raw_ml"] * 1.05
    Tk["b2_shell"], Tk["b2_hidden_model"] = T["b2_shell"] * 1.05, T["b2_hidden_model"] * 1.05
    C, _ = R.build_single(T, {(1.0, 0.05): T, (0.75, 0.0): Tk})
    M = R.Matrix2(T, C)
    name = "carve|mk0.75_vf0"
    assert name in M.name_idx and "F5" in M.cfgs[M.name_idx[name]]["families"]
    assert np.allclose(M.V[:, M.name_idx[name]], Tk["v_carve"])
    assert "carve|hs0.5_ss1.5_mk0.75_vf0" in M.name_idx and "F5F34" in M.cfgs[M.name_idx["carve|hs0.5_ss1.5_mk0.75_vf0"]]["families"]
    assert M.cfgs[M.name_idx[name]]["changes"] == 3                                        # the estimator, the margin factor, the vote fraction


def test_pair_context_aligns_on_the_key_and_keeps_references_out_of_the_candidates():
    Ta, Tb = frame(10, 1, "T0"), frame(10, 2, "T6")
    Tb["true_vol_ml"] = Ta["true_vol_ml"]
    Tb = Tb.iloc[::-1].reset_index(drop=True)                                                # another row order
    Tb = Tb[~((Tb["scene"] == "s3") & (Tb["sensor"] == "ip"))]                               # one item missing in the second scan
    C, A = R.build_pair(Ta.sort_values(R.KEY).reset_index(drop=True), Tb.sort_values(R.KEY).reset_index(drop=True), "c")
    assert len(A) == 19
    M = R.Matrix2(A, C)
    cm = M.candidate_mask()
    assert not cm[M.name_idx["T0plane|ref"]] and cm[M.name_idx["T0plane+T6carve|w0.5"]] and cm[M.stock_idx]
    assert M.cfgs[M.name_idx["T0plane+T6carve|w0.5"]]["changes"] == 2
    j = M.name_idx["T0plane+T6carve|w0.25"]
    a = np.where(np.isfinite(A["v_plane"]), A["v_plane"], A["v_stock"])
    assert (M.V[:, j] > 0).all()
    assert M.V[0, M.name_idx["T0plane+T6carve|w1"]] == pytest.approx(a[0])


# ------------------------------------------------------------------ the rule and the leave-one-category-out
def synthetic_matrix(seed=0):
    """Two sensors, 8 categories x 3 items; configuration 'good' is unbiased, 'bad' is +20 %, the shipped gate is +10 %."""
    rng = np.random.default_rng(seed)
    rows, vols = [], {"stock|stock": [], "good|stock": [], "bad|stock": []}
    for sensor in ("ip", "v3b"):
        for c in range(8):
            for i in range(3):
                t = float(rng.uniform(20, 120))
                rows.append({"scene": f"s{c}{i}", "sensor": sensor, "gt_id": 1, "category": f"c{c}", "true_vol_ml": t})
                vols["stock|stock"].append(t * (1.10 + rng.normal(0, 0.02)))
                vols["good|stock"].append(t * (1.00 + rng.normal(0, 0.02)))
                vols["bad|stock"].append(t * (1.20 + rng.normal(0, 0.02)))
    C = R.Cfgs()
    C.add("stock|stock", vols["stock|stock"], "F2", "stock", {})
    C.add("good|stock", vols["good|stock"], "F2", "carve", {})
    C.add("bad|stock", vols["bad|stock"], "F2", "plane", {})
    return R.Matrix2(pd.DataFrame(rows), C)


def test_family_result_finds_the_good_configuration_and_loco_is_held_out():
    M = synthetic_matrix()
    st = R.Stats(M, B=300)
    res = R.family_result(M, st, "F2", R.references(M))
    assert res["best"] == "good|stock" and res["score"] < 3.0 and res["d_gate"] < -5.0
    assert res["loco_score"] < 3.0 and res["folds_stock"] == 0
    lo = R.loco(M, M.family_mask("F2"))
    # every held-out row is predicted by the configuration chosen on the OTHER categories: the fold's choice must not depend on the held-out rows (flip them and the choice cannot change)
    M2 = synthetic_matrix()
    c0 = sorted(set(M2.cat))[0]
    M2.ape[M2.cat == c0, M2.name_idx["good|stock"]] = 500.0
    lo2 = R.loco(M2, M2.family_mask("F2"))
    assert lo2["chosen"][c0] == lo["chosen"][c0]


def test_guards_in_sample_flag_the_biased_configuration():
    M = synthetic_matrix()
    assert R.guards_in_sample(M, M.name_idx["good|stock"])["g1"] is True
    assert R.guards_in_sample(M, M.name_idx["bad|stock"])["g1"] is False


def test_edge_report_reads_the_family_axes_and_stock_levels():
    info = {"params": {"est": "stock", "hs": 1.5, "ss": 0.0}}
    assert set(R.edge_report(info, "F34")) == {"hs=1.5 (highest)", "ss=0 (lowest)"}
    assert R.edge_report({"params": {"est": "carve"}}, "F5") == ["mk=1 (highest)"]        # the stock margin factor is the end of its grid
    assert R.edge_report({"params": {"est": "blend", "w": 1.0}}, "BL") == ["w=1 (highest)"]


# ------------------------------------------------------------------ the committed round-1 rows
@pytest.mark.skipif(not ROUND1.exists(), reason="round-1 rows not present")
def test_round1_rows_offline_identity_and_the_scorers_matrix():
    items = pd.read_csv(ROUND1, low_memory=False)
    d, _ = VS.prepare(items)
    for cap in R.CAPTURES:
        T = R.term_frame(items, cap)
        assert len(T) == 92
        assert np.abs(R.carve_f34(T, 1.0, 1.0) - T["v_carve"]).max() < 1e-6
        assert np.abs(R.plane_k(T, 1.0) - T["v_plane"]).max() < 1e-6
        C, _ = R.build_single(T)
        M = R.Matrix2(T, C)
        V = VS.Matrix(d, cap, ("stock", "carve", "plane"))
        pos = pd.Series(range(len(V.index)), index=V.index).loc[list(pd.MultiIndex.from_frame(T[["scene", "gt_id", "sensor"]]))].values
        for est in ("stock", "carve", "plane"):
            assert np.allclose(V.ape[pos, V.name_idx[f"{est}|stock"]], M.ape[:, M.name_idx[f"{est}|stock"]], atol=1e-12)
    T6 = R.term_frame(items, "T6")
    assert int(R.floored_rows(T6).sum()) == 2 and int(R.floored_rows(R.term_frame(items, "T2")).sum()) == 0


# ------------------------------------------------------------------ real cells (G3)
def test_g3_table_compares_with_stock_in_points():
    T = pd.DataFrame({"scene": ["a", "b"], "true_vol_ml": [100.0, 200.0]})
    C = R.Cfgs()
    C.add(R.STOCK_NAME, [110.0, 190.0], "F2", "stock", {})
    C.add("ok|x", [111.0, 209.0], "F2", "carve", {})                                         # +1 point on a, +4.5 - 5 = -0.5 on b
    C.add("bad|x", [113.5, 190.0], "F2", "plane", {})                                        # +3.5 points on a
    g = IO.g3_table(C, T, ["ok|x", "bad|x", "missing|x"]).set_index("config")
    assert g.loc["ok|x", "g3"] and not g.loc["bad|x", "g3"] and g.loc["bad|x", "worst_excess_points"] == pytest.approx(3.5)
    assert g.loc["missing|x", "g3"] is None or pd.isna(g.loc["missing|x", "g3"])


# ------------------------------------------------------------------ amendment A6: margin factor 0.25, several items files, the ranked list
def test_a6_margin_grid_knob_sets_and_edges():
    assert R.MK_GRID == (1.0, 0.75, 0.5, 0.25)
    sets = INP.a6_sets()
    assert list(sets) == ["mk0.25_vf0", "mk0.25", "mk0.25_vf0.1"]
    assert sets["mk0.25"] == K.validate({"margin_k": 0.25}) and sets["mk0.25_vf0"] == K.validate({"margin_k": 0.25, "vote_frac": 0.0})
    assert len(IO.F5_SETS) == 11 and (0.25, 0.0) in IO.F5_SETS and (0.25, 0.05) in IO.F5_SETS and (0.25, 0.10) in IO.F5_SETS
    assert IO.f5_name(0.25, 0.05) == "mk0.25"
    assert R.edge_report({"params": {"est": "carve", "mk": 0.25}}, "F5") == ["mk=0.25 (lowest)"]            # the new lowest level is the grid edge
    assert R.edge_report({"params": {"est": "carve", "mk": 0.5}}, "F5") == []                              # 0.5 is no longer an edge


def test_f5_frames_take_the_margin_factor_0_25_sets_when_their_rows_exist():
    T = frame(10, 3)
    Tk = T.copy()
    Tk["v_carve"] = T["v_carve"] * 1.02
    Tk["v_stock"] = np.where(T["gate_used"], Tk["v_carve"], T["v_stock"])
    C, _ = R.build_single(T, {(1.0, 0.05): T, (0.25, 0.1): Tk})
    M = R.Matrix2(T, C)
    assert "carve|mk0.25_vf0.1" in M.name_idx and "F5" in M.cfgs[M.name_idx["carve|mk0.25_vf0.1"]]["families"]
    assert "carve|hs1.5_ss0_mk0.25_vf0.1" in M.name_idx                                                        # the hidden x shell grid on top of the new set


def test_read_items_concatenates_and_refuses_duplicates_and_test_rows(tmp_path):
    base = {"scene": ["s1", "s2"], "item_id": [1, 1], "capture": ["T2", "T2"], "sensor": ["ip", "ip"], "rung": ["B", "B"], "masks": ["gt", "gt"], "knob": ["mk0.5", "mk0.5"], "split": ["DEV", "DEV"]}
    a, b, c, t = (tmp_path / n for n in ("a.csv", "b.csv", "c.csv", "t.csv"))
    pd.DataFrame(base).to_csv(a, index=False)
    pd.DataFrame({**base, "knob": ["mk0.25", "mk0.25"]}).to_csv(b, index=False)
    pd.DataFrame(base).to_csv(c, index=False)
    pd.DataFrame({**base, "knob": ["mk0.25", "mk0.25"], "split": ["TEST", "DEV"]}).to_csv(t, index=False)
    assert RUN.read_items(None) is None
    assert len(RUN.read_items([a, b])) == 4
    with pytest.raises(SystemExit):
        RUN.read_items([a, c])
    with pytest.raises(SystemExit):
        RUN.read_items([a, t])


def test_ranked_all_lists_every_family_and_the_references_and_ranks_by_the_loco_score():
    T = frame(12, 5)
    C, _ = R.build_single(T)
    M = R.Matrix2(T, C)
    res = RUN.run_pop("gt", "T2", M, "all", 200, False)
    ra = RUN.ranked_all({("T2", "all"): res}, {}, [{"config": "plane|stock", "g3": True}])
    fams = set(ra[ra["kind"] == "family best"]["family"])
    assert {"F2", "F9", "BL", "F34", "P3", "P5"} <= fams
    refs = ra[ra["kind"] == "reference"]
    assert set(refs["family"]) == {"gate", "plane", "carve"}
    assert sorted(ra["rank"]) == list(range(1, len(ra) + 1))
    assert (ra["loco_score"].diff().dropna() >= -1e-12).all()                                                  # sorted by the LOCO score
    pl = refs[refs["family"] == "plane"].iloc[0]
    assert pl["d_plane"] == 0.0 and pl["d_plane_lo"] == 0.0 and pl["d_plane_hi"] == 0.0 and bool(pl["g3_real"])
    assert pl["loco_score"] == pytest.approx(pl["insample_score"])                                              # a fixed configuration has no fitted constant
    f9 = ra[(ra["kind"] == "family best") & (ra["family"] == "F9")].iloc[0]
    assert np.isfinite(f9["loco_score"]) and np.isfinite(f9["d_plane"]) and np.isnan(f9.get("sam_score", np.nan))


def test_f5_effect_table_reads_the_grid_names_and_picks_the_best_scales():
    assert F5T.parse("stock|stock") == {"est": "stock", "hs": 1.0, "ss": 1.0, "mk": 1.0, "vf": 0.05}
    assert F5T.parse("carve|hs0.5_ss1.5_mk0.25_vf0.1") == {"est": "carve", "hs": 0.5, "ss": 1.5, "mk": 0.25, "vf": 0.1}
    assert F5T.parse("carve|mk0.75_vf0") == {"est": "carve", "hs": 1.0, "ss": 1.0, "mk": 0.75, "vf": 0.0}
    assert F5T.parse("plane|stock") is None and F5T.parse("blend|w0.5") is None and F5T.parse("stock|uk0.75") is None
    rows = []
    for est in ("stock", "carve"):
        for hs, ss in ((1.0, 1.0), (0.5, 1.5), (1.5, 0.0)):
            name = f"{est}|" + ("stock" if (hs, ss) == (1.0, 1.0) else f"hs{hs:g}_ss{ss:g}_mk0.25")
            if (hs, ss) == (1.0, 1.0):
                name = f"{est}|mk0.25"
            sc = {(1.0, 1.0): 9.0, (0.5, 1.5): 8.0, (1.5, 0.0): 7.5}[(hs, ss)]
            rows.append({"masks": "gt", "context": "T6", "pop": "all", "family": "F5F34", "config": name, "score": sc, "score_lo": sc - 1, "score_hi": sc + 1, "median_ip": sc, "median_v3b": sc - 1,
                         "signed_ip": -1.0, "signed_v3b": -2.0, "p90_ip": 20.0, "p90_v3b": 22.0})
    e = F5T.f5_effect(pd.DataFrame(rows))
    assert len(e) == 4                                                                                          # two estimators x (none, best)
    b = e[(e["est"] == "carve") & (e["scales"] == "best")].iloc[0]
    assert (b["hidden_scale"], b["shell_scale"], b["score"]) == (1.5, 0.0, 7.5) and "grid edge" in b["edges"]
    n = e[(e["est"] == "carve") & (e["scales"] == "none")].iloc[0]
    assert (n["hidden_scale"], n["shell_scale"], n["margin_k"], n["vote_frac"], n["score"]) == (1.0, 1.0, 0.25, 0.05, 9.0)


def test_check_dropped_stops_on_lost_rows_unless_allowed():
    ok = {"T0": {"rows": 92}, "T2": {"rows": 92, "dropped": 0}}
    assert RUN.check_dropped(ok) == {}
    lost = {"T2": {"rows": 80, "dropped": 12}, "T6": {"rows": 92, "dropped": 0}}
    with pytest.raises(SystemExit):
        RUN.check_dropped(lost)
    assert RUN.check_dropped(lost, allow=True) == {"T2": 12}


def test_carve_f34_keeps_the_stored_volume_of_a_carve_that_removed_the_item():
    T = frame(6, 11, "T6")
    T.loc[2, ["b2_carve_raw_ml", "b2_shell", "b2_hidden_model"]] = np.nan                      # no budget row: the carve left nothing
    T.loc[2, ["v_carve", "v_stock"]] = 0.0
    for h, s in ((1.0, 1.0), (0.0, 2.0), (1.5, 0.0)):
        v = R.carve_f34(T, h, s)
        assert np.isfinite(v).all() and v[2] == 0.0
        assert np.allclose(np.delete(v, 2), np.delete(R.carve_f34(T.drop(index=2).reset_index(drop=True), h, s), []))
    T.loc[3, ["b2_carve_raw_ml", "b2_shell", "b2_hidden_model"]] = np.nan                      # a POSITIVE stored volume without terms is an inconsistency: it stays NaN
    assert np.isnan(R.carve_f34(T, 1.0, 1.0)[3])
    items = pd.DataFrame({"knob": "mk0.25_vf0", "capture": "T6", "masks": "gt", "rung": "B", "scored": True, "n_gt": 1, "split": "DEV", **{c: T[c] for c in R.TERM_COLS}})
    out, ok = RUN.f5_offline_identity(items)
    assert not ok and out["mk0.25_vf0|T6"]["n_nonfinite"] == 1 and out["mk0.25_vf0|T6"]["n_zero_carve_rows_without_terms"] == 1


def test_compare_tables_reports_differences_of_the_non_f5_rows_only(tmp_path):
    base = pd.DataFrame({"masks": ["gt"] * 3, "context": ["T2"] * 3, "pop": ["all"] * 3, "family": ["F9", "F5", "BL"], "best": ["a", "b", "c"], "score": [1.0, 2.0, 3.0]})
    other = base.copy()
    other.loc[1, "score"] = 99.0                                # an F5 row: ignored
    other.loc[2, "score"] = 3.0 + 1e-9
    other.loc[0, "best"] = "z"
    for d, f in (("a", base), ("b", other)):
        (tmp_path / d).mkdir()
        f.to_csv(tmp_path / d / "families_best.csv", index=False)
    r = RUN.compare_tables(tmp_path / "a", tmp_path / "b")
    assert r["rows_matched"] == 2 and r["string_columns_that_differ"] == {"best": 1}
    assert r["numeric_max_abs_diff"]["score"] == pytest.approx(1e-9, abs=1e-12) and r["numeric_max_abs_diff_overall"] == pytest.approx(1e-9, abs=1e-12)


def test_t2_vote0_vs_stock_vote_compares_the_cells_of_equal_votes():
    T = frame(6, 21, "T2")

    def rows(knob, F):
        return pd.DataFrame({"knob": knob, "capture": "T2", "masks": "gt", "rung": "B", "scored": True, "n_gt": 1, "split": "DEV", **{c: F[c] for c in R.TERM_COLS}})
    i1 = rows("stock", T)
    names = [IO.f5_name(mk, v) for mk in R.MK_GRID for v in (0.0, R.VOTE_STOCK) if not (mk == 1.0 and v == R.VOTE_STOCK)]
    i2 = pd.concat([rows(n, T) for n in names], ignore_index=True)
    out = RUN.t2_vote0_vs_stock_vote(i1, i2)
    assert len(out) == len(R.MK_GRID) and all(v["rows"] == 12 and v["max_abs_v_stock"] == 0.0 and v["max_abs_v_carve"] == 0.0 for v in out.values())
    T2 = T.copy()
    T2.loc[0, "v_carve"] += 1.5
    i2 = pd.concat([rows(n, T2 if n == "mk0.5_vf0" else T) for n in names], ignore_index=True)
    out = RUN.t2_vote0_vs_stock_vote(i1, i2)
    assert out["margin 0.5: mk0.5_vf0 vs mk0.5"]["max_abs_v_carve"] == pytest.approx(1.5) and out["margin 0.75: mk0.75_vf0 vs mk0.75"]["max_abs_v_carve"] == 0.0
