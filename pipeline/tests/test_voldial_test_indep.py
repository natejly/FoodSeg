"""Tests of the independent re-derivation of the one TEST scoring (pipeline/tools/voldial_test_indep.py).

Synthetic rows for the definitions (arms, populations, loss rule, bootstrap, exact distribution, statements); two integration tests on the committed TEST rows and results (skipped when absent).
This test file, like the tool, imports none of the project's scorer, statistics or run modules."""
from __future__ import annotations

import ast
import math
import sys
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from tools import voldial_test_indep as I

ROOT = Path(__file__).resolve().parents[2]


# ------------------------------------------------------------------------------------------------------------------------------ synthetic rows
def make_split():
    cats = {"s1": "A", "s2": "A", "s3": "B", "s4": "C", "s5": "C", "s6": "C", "s7": "D", "d1": "E"}
    sp = pd.DataFrame({"scene_id": list(cats), "category": list(cats.values()), "object": [f"o_{k}" for k in cats], "split": ["TEST"] * 7 + ["DEV"]}).set_index("scene_id")
    return sp


def make_rows(seed=0, capture="T0"):
    rng = np.random.default_rng(seed)
    recs = []
    for sc in ["s1", "s2", "s3", "s4", "s5", "s6", "s7", "d1"]:
        t = float(rng.uniform(25, 200))
        for sensor in I.SENSORS:
            recs.append(dict(masks="gt", rung="B", capture=capture, sensor=sensor, knob="stock", scene=sc, item_id=1, gt_id=1, scored=True, n_gt=1, true_vol_ml=t, v_stock=t * rng.uniform(0.7, 1.5), v_plane=t * rng.uniform(0.7, 1.5),
                             v_carve=t * rng.uniform(0.7, 1.5), h_on_carve_d8m8_ml=t * rng.uniform(0.7, 1.5), h_only_d2m1_ml=t * rng.uniform(0.7, 1.5), category="x", name="food"))
    return pd.DataFrame(recs)


# ------------------------------------------------------------------------------------------------------------------------------ definitions
def test_blend_formula_and_floor():
    assert I.blend(100.0, 10.0, 0.75) == pytest.approx(10 ** 1.75)
    assert I.blend(0.2, 8.0, 0.5) == pytest.approx(math.sqrt(1.0 * 8.0))          # 0.2 mL is floored to 1 mL
    assert I.blend(5.0, 5.0, 0.3) == pytest.approx(5.0)
    assert np.isnan(I.blend(np.nan, 5.0, 0.5))


def test_arm_volumes_and_fallbacks():
    d = pd.DataFrame({"v_stock": [100.0, 50.0, 80.0], "v_plane": [90.0, np.nan, 70.0], "v_carve": [110.0, 60.0, np.nan], "h_on_carve_d8m8_ml": [95.0, 55.0, np.nan], "h_only_d2m1_ml": [85.0, 52.0, 75.0]})
    v, n = I.arm_volume(d, "R0"); assert v.tolist() == [100.0, 50.0, 80.0] and n == 0
    v, n = I.arm_volume(d, "R1"); assert v.tolist() == [110.0, 60.0, 80.0] and n == 1                      # missing carve -> stock
    v, n = I.arm_volume(d, "C2"); assert v.tolist() == [90.0, 50.0, 70.0] and n == 1                       # missing plane -> stock
    v, n = I.arm_volume(d, "C1")
    assert v[0] == pytest.approx(math.exp(0.75 * math.log(90) + 0.25 * math.log(110))) and v[1] == pytest.approx(math.exp(0.75 * math.log(50) + 0.25 * math.log(60))) and v[2] == pytest.approx(math.exp(0.75 * math.log(70) + 0.25 * math.log(80)))
    assert n == 2
    v, _ = I.arm_volume(d, "C3"); assert v[0] == pytest.approx(math.sqrt(90 * 110))
    v, n = I.arm_volume(d, "C4"); assert np.isnan(v[2]) and v[0] == pytest.approx(math.exp(0.75 * math.log(90) + 0.25 * math.log(95)))   # a missing F7 volume is never replaced
    v, _ = I.arm_volume(d, "C5"); assert np.isfinite(v).all()


def test_arms_per_capture():
    t0 = [a for a, s in I.ARMS.items() if "T0" in s["caps"]]
    t2 = [a for a, s in I.ARMS.items() if "T2" in s["caps"]]
    assert sorted(t0) == ["C1", "C2", "C3", "C4", "C5", "R0", "R1"] and sorted(t2) == ["R0", "RO_BL075", "RO_plane"]


def test_population_rules():
    sp = make_split()
    rows = make_rows()
    extra = rows[rows.scene == "s1"].iloc[:2].copy()
    extra2 = extra.copy(); extra2["item_id"], extra2["scored"] = 2, False
    extra3 = extra.copy(); extra3["item_id"], extra3["n_gt"], extra3["gt_id"] = 3, 2, 3
    extra4 = extra.copy(); extra4["item_id"], extra4["gt_id"], extra4["v_stock"] = 4, 4, np.nan
    extra5 = extra.copy(); extra5["item_id"], extra5["gt_id"], extra5["true_vol_ml"] = 5, 5, 0.9
    extra6 = extra.copy(); extra6["item_id"], extra6["gt_id"], extra6["knob"] = 6, 6, "hs1.5"
    allrows = pd.concat([rows, extra2, extra3, extra4, extra5, extra6], ignore_index=True)
    d = I.population(allrows, sp, "gt", "B", "T0", "ip", "all")
    assert sorted(d["scene"]) == ["s1", "s2", "s3", "s4", "s5", "s6", "s7"]                 # the DEV scene, the unscored, the two-owner, the NaN-stock, the below-1 mL and the other knob rows are out
    t = allrows[(allrows.scene == "s2") & (allrows.sensor == "ip")].index[0]
    allrows.loc[t, "true_vol_ml"] = 20.0
    allrows.loc[allrows.index[(allrows.scene == "s3") & (allrows.sensor == "ip")][0], "true_vol_ml"] = 19.999999
    d = I.population(allrows, sp, "gt", "B", "T0", "ip", "ge20")
    assert "s2" in set(d["scene"]) and "s3" not in set(d["scene"])                          # >= 20 is inclusive
    with pytest.raises(ValueError):
        dup = pd.concat([rows, rows[rows.scene == "s1"]], ignore_index=True)
        I.population(dup, sp, "gt", "B", "T0", "ip", "all")


def test_loss_rule_drops_the_item_from_all_arms():
    sp = make_split()
    rows = make_rows()
    k = rows.index[(rows.scene == "s4") & (rows.sensor == "ip")][0]
    rows.loc[k, "h_on_carve_d8m8_ml"] = np.nan
    ctx = I.build_context(rows, sp, "gt", "B", "T0", "all")
    assert ctx["dropped"] == {"ip": 1, "v3b": 0}
    assert len(ctx["sens"]["ip"]["ape"]["R0"]) == 6 and len(ctx["sens"]["ip"]["ape"]["C1"]) == 6 and len(ctx["sens"]["v3b"]["ape"]["R0"]) == 7


def test_point_rows_and_g_flags():
    sp = make_split()
    ctx = I.build_context(make_rows(3), sp, "gt", "B", "T0", "all")
    rows = {(r["arm"], r["sensor"]): r for r in I.point_rows(ctx)}
    sd = ctx["sens"]["ip"]
    assert rows[("C1", "ip")]["median_ape"] == pytest.approx(np.median(sd["ape"]["C1"]))
    assert rows[("C1", "v3b")]["score"] == rows[("C1", "ip")]["score"] == max(rows[("C1", "ip")]["median_ape"], rows[("C1", "v3b")]["median_ape"])
    assert rows[("R0", "ip")]["g2_violations"] == 0 and rows[("R0", "ip")]["n_categories"] == 4 and rows[("R0", "ip")]["n"] == 7
    assert rows[("R0", "ip")]["p90_ape"] == pytest.approx(np.percentile(sd["ape"]["R0"], 90))


# ------------------------------------------------------------------------------------------------------------------------------ bootstrap
def _brute_sample(sd, cats_drawn):
    return np.concatenate([np.flatnonzero(sd["ci"] == c) for c in cats_drawn])


def test_monte_carlo_statistics_equal_brute_force_resampling():
    ctx = I.build_context(make_rows(5), make_split(), "gt", "B", "T0", "all")
    K, B, seed = len(ctx["cats"]), 120, 11
    res = I.mc_stats(ctx, B, seed, pairs=[("C1", "R0")])
    D = I.mc_draws(K, B, seed)
    for r in range(B):
        for s in I.SENSORS:
            sd = ctx["sens"][s]
            idx = _brute_sample(sd, D[r])
            for a in ("C1", "R0", "C4"):
                x, y = sd["ape"][a][idx], sd["sgn"][a][idx]
                assert res["med"][(a, s)][r] == pytest.approx(np.median(x), abs=1e-12)
                assert res["p90"][(a, s)][r] == pytest.approx(np.percentile(x, 90), abs=1e-12)
                assert res["mean"][(a, s)][r] == pytest.approx(np.mean(x), abs=1e-12)
                assert res["sgn"][(a, s)][r] == pytest.approx(np.median(y), abs=1e-12)
            assert res["pair"][("C1", "R0", s)][r] == pytest.approx(np.median(sd["ape"]["C1"][idx] - sd["ape"]["R0"][idx]), abs=1e-12)
        assert res["score"]["C1"][r] == pytest.approx(max(np.median(ctx["sens"][s]["ape"]["C1"][_brute_sample(ctx["sens"][s], D[r])]) for s in I.SENSORS), abs=1e-12)


def test_exact_distribution_equals_full_enumeration_of_the_draws():
    sp = pd.DataFrame({"scene_id": ["a1", "a2", "b1", "c1", "c2"], "category": ["A", "A", "B", "C", "C"], "object": list("vwxyz"), "split": ["TEST"] * 5}).set_index("scene_id")
    rng = np.random.default_rng(2)
    recs = []
    for sc in sp.index:
        t = float(rng.uniform(30, 90))
        for sensor in I.SENSORS:
            recs.append(dict(masks="gt", rung="B", capture="T0", sensor=sensor, knob="stock", scene=sc, item_id=1, gt_id=1, scored=True, n_gt=1, true_vol_ml=t, v_stock=t * rng.uniform(0.6, 1.6), v_plane=t * rng.uniform(0.6, 1.6),
                             v_carve=t * rng.uniform(0.6, 1.6), h_on_carve_d8m8_ml=t * rng.uniform(0.6, 1.6), h_only_d2m1_ml=t * rng.uniform(0.6, 1.6)))
    ctx = I.build_context(pd.DataFrame(recs), sp, "gt", "B", "T0", "all")
    K = len(ctx["cats"])
    assert K == 3
    ex = I.exact_context(ctx, pairs=[("C1", "R0")])
    assert ex["p"].sum() == pytest.approx(1.0) and ex["N"] == 10                       # C(5, 2) multisets of 3 draws from 3 categories
    diffs = []
    for draw in product(range(K), repeat=K):                                           # all 27 ordered draws, probability 1/27 each
        sc = {}
        for a in ("C1", "R0"):
            sc[a] = max(np.median(ctx["sens"][s]["ape"][a][_brute_sample(ctx["sens"][s], draw)]) for s in I.SENSORS)
        diffs.append(sc["C1"] - sc["R0"])
    brute = I.Dist(np.array(diffs), np.ones(len(diffs)))
    mine = I.Dist(ex["st"][("score", "C1")] - ex["st"][("score", "R0")], ex["p"])
    for v in sorted(set(np.round(diffs, 9))) + [-1e9, 1e9, 0.0]:
        assert mine.cdf_le(v) == pytest.approx(brute.cdf_le(v), abs=1e-12)
        assert mine.cdf_lt(v) == pytest.approx(brute.cdf_lt(v), abs=1e-12)
    for q in (0.025, 0.5, 0.975):
        assert mine.quantile(q) == pytest.approx(brute.quantile(q), abs=1e-12)
    assert mine.p_ge(0.0) == pytest.approx(brute.p_ge(0.0), abs=1e-12)
    # per-sensor plain paired median: the weighted mean of the statistic over the multisets equals the brute-force mean
    pm = ex["st"][("pair", "C1", "R0", "ip")]
    bm = np.mean([np.median((ctx["sens"]["ip"]["ape"]["C1"] - ctx["sens"]["ip"]["ape"]["R0"])[_brute_sample(ctx["sens"]["ip"], d)]) for d in product(range(K), repeat=K)])
    assert float((pm * ex["p"]).sum()) == pytest.approx(bm, abs=1e-12)


def test_mc_and_exact_agree_on_a_larger_draw():
    ctx = I.build_context(make_rows(9), make_split(), "gt", "B", "T0", "all")
    ex = I.exact_context(ctx)
    d = I.Dist(ex["st"][("score", "C1")] - ex["st"][("score", "R0")], ex["p"])
    res = I.mc_stats(ctx, 60000, 3, arms=("C1", "R0"), light=True)
    diff = res["score"]["C1"] - res["score"]["R0"]
    assert (diff >= 0).mean() == pytest.approx(d.p_ge(0.0), abs=0.01)
    lo, hi = I.ends(diff)
    assert abs(I.end_z(d, lo, 0.025, B=60000)) < 4 and abs(I.end_z(d, hi, 0.975, B=60000)) < 4          # the Monte-Carlo ends are valid quantiles of the exact distribution


def test_binomial_cdf_and_end_z():
    n, p, k = 60, 0.3, 21
    ref = sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))
    assert I.binom_cdf(k, n, p) == pytest.approx(ref, rel=1e-9)
    assert I.binom_cdf(5, 10, 0.0) == 1.0 and I.binom_cdf(5, 10, 1.0) == 0.0
    d = I.Dist(np.array([0.0, 1.0, 2.0, 3.0]), np.array([0.01, 0.02, 0.5, 0.47]))      # F: 0.01, 0.03, 0.53, 1.0
    assert I.end_z(d, 1.0, 0.025) == 0.0                                                # 0.025 lies between F(<1) = 0.01 and F(<=1) = 0.03
    assert I.end_z(d, 2.0, 0.025) > 0 and I.end_z(d, 0.0, 0.025) < 0
    assert d.quantile(0.025) == 1.0 and d.quantile(0.975) == 3.0 and d.p_ge(2.0) == pytest.approx(0.97)


# ------------------------------------------------------------------------------------------------------------------------------ statements
def test_statement_logic():
    assert I.verdict_a(4.9, 1.0, -1.9, 4.99) == "met with confidence"
    assert I.verdict_a(4.9, 1.0, -1.9, 5.1) == "met"
    assert I.verdict_a(5.01, 0.0, 0.0, 6.0) == "not met" and I.verdict_a(4.0, 2.01, 0.0, 4.5) == "not met"
    assert I.verdict_b(-1e-9) == "holds" and I.verdict_b(0.0) == "does not hold" and I.verdict_b(0.066) == "does not hold"
    assert I.verdict_c(-3.0, -0.1) == "C1 better than C2" and I.verdict_c(0.1, 3.0) == "C2 better than C1" and I.verdict_c(-1.0, 1.0) == "no statement"


# ------------------------------------------------------------------------------------------------------------------------------ the module's own rule
def test_the_tool_imports_only_the_standard_library_numpy_and_pandas():
    src = (ROOT / "pipeline/tools/voldial_test_indep.py").read_text()
    names = set()
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, ast.Import):
            names |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module.split(".")[0])
    allowed = set(sys.stdlib_module_names) | {"numpy", "pandas", "__future__"}
    assert names <= allowed, names - allowed
    assert not (names & {"eval", "tools"})


# ------------------------------------------------------------------------------------------------------------------------------ the committed TEST rows
ROWS_OK = I.PATHS["gt_rows"].exists() and I.PATHS["sam_rows"].exists() and I.PATHS["arms"].exists()


@pytest.mark.skipif(not ROWS_OK, reason="the collected TEST rows are not on this machine")
def test_point_estimates_from_the_rows_equal_the_committed_arms_csv():
    rows, split = I.load_inputs()
    ctxs = I.all_contexts(lambda m, r, c, p: I.build_context(rows, split, m, r, c, p))
    mine = pd.DataFrame([x for c in ctxs for x in I.point_rows(c)])
    m = mine.merge(pd.read_csv(I.PATHS["arms"]), on=I.KEYS, how="outer", suffixes=("", "_c"), indicator=True)
    assert (m["_merge"] == "both").all() and len(m) == 208
    for col in I.POINT_COLS:
        assert (m[col].astype(float) - m[col + "_c"].astype(float)).abs().max() < 1e-9, col
    assert (m["g1"] == m["g1_c"]).all()


@pytest.mark.skipif(not ROWS_OK, reason="the collected TEST rows are not on this machine")
def test_registered_seed_replay_reproduces_the_committed_interval_ends_of_one_context():
    rows, split = I.load_inputs()
    ctx = I.build_context(rows, split, "gt", "B", "T0", "all")
    res = I.mc_stats(ctx, I.B_REG, I.SEED_REG)
    c = pd.read_csv(I.PATHS["comparisons"])
    r = c[(c.masks == "gt") & (c.rung == "B") & (c["pop"] == "all") & (c.name == "C1-R0")].iloc[0]
    lo, hi = I.ends(res["score"]["C1"] - res["score"]["R0"])
    assert lo == pytest.approx(r["lo"], abs=1e-9) and hi == pytest.approx(r["hi"], abs=1e-9)
    assert r["hi"] > 0 > r["lo"]                                                         # the primary comparison's committed interval includes 0 (upper end +0.066)
