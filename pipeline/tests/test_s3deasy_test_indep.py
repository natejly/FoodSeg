"""Tests of pipeline/tools/s3deasy_test_indep.py, the independent re-derivation of the second TEST event (SAM 3D arms).

Three layers: (1) synthetic frames for every definition (blend weight and floor, errors, per-sensor statistics, the score, populations, the loss rule, the clusters), with brute-force
resampling and brute-force enumeration as the oracle for the fast bootstrap code; (2) the committed files of the event (the registered-seed replay of every committed number, the six
statements, the exact bootstrap, the counts and gates, the doc, the order of events from git); (3) deliberate defects: the data defects are run through the tool's comparisons by
`mutation_check` in the tool (a planted wrong number in a copy of the committed tables is caught, ...) and the code defects by running THIS file against a copy of the tool with one
defect each.  The tests are ordered so that the fast unit tests come first (a code defect usually dies in the first seconds).
"""
from __future__ import annotations

import ast
import itertools
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from tools import s3deasy_test_indep as I

ROOT = I.ROOT
SENSORS = I.SENSORS


# ----------------------------------------------------------------------------------------------- synthetic frames
def synth(cats=("a", "a", "b", "b", "b", "c", "d", "d"), seed=0, masks=("gt",), names=None, true=None):
    """rows / first / split frames in the layout of the committed files for len(cats) scenes (one item per scene), two sensors and the given mask sources."""
    rng = np.random.default_rng(seed)
    rows, first, split = [], [], []
    for i, c in enumerate(cats):
        scene = f"s{900 + i:03d}"
        t = float(true[i]) if true is not None else float(rng.uniform(15, 150))
        split.append(dict(category=c, object=f"o{i}", scene_id=scene, split="TEST"))
        for m in masks:
            for s in SENSORS:
                k = 1.0 + (0.15 if s == "v3b" else 0.0)
                sf, f, sh = t * rng.uniform(0.6, 1.0) * k, t * rng.uniform(1.0, 1.5) / k, t * rng.uniform(0.7, 1.3)
                c1, c2, r0 = (t * rng.uniform(0.8, 1.4) for _ in range(3))
                rows.append(dict(scene=scene, gt_id=1, item_id=1, sensor=s, masks=m, S_fuse=sf, f=f, S_hid=sh))
                first.append(dict(scene=scene, gt_id=1, item_id=1, sensor=s, masks=m, true_vol_ml=t, C1=c1, C2=c2, R0=r0, item_name=(names[i] if names else c)))
    return pd.DataFrame(rows), pd.DataFrame(first), pd.DataFrame(split).set_index("scene_id")


def synth_ctx(**kw):
    rows, first, split = synth(**kw)
    items = I.build_items(rows, first, split)
    groups = {"all": None}
    return items, I.make_context(items, "all", kw.get("masks", ("gt",))[0], "all", groups=groups)


# ----------------------------------------------------------------------------------------------- 1. definitions on synthetic frames
def test_blend_puts_the_weight_on_plane_closing_and_floors_at_one_ml():
    assert I.blend(100.0, 10.0, 0.75) == pytest.approx(math.exp(0.75 * math.log(100.0) + 0.25 * math.log(10.0)))
    assert I.blend(10.0, 100.0, 0.75) != pytest.approx(I.blend(100.0, 10.0, 0.75))
    assert I.blend(0.4, 0.2) == pytest.approx(1.0)                                      # both volumes floored at 1 mL
    assert I.blend(0.4, 50.0) == pytest.approx(math.exp(0.25 * math.log(50.0)))         # plane closing floored, the S volume not
    assert I.blend(50.0, 0.4) == pytest.approx(math.exp(0.75 * math.log(50.0)))
    assert I.W_PLANE == 0.75 and I.FLOOR_ML == 1.0 and I.SMALL_ML == 20.0 and I.B_REG == 10_000 and I.SEED_REG == 20261206


def test_arms_follow_the_formulas_of_the_freeze_and_of_a4():
    df = pd.DataFrame(dict(C1=[10.0], C2=[40.0], R0=[55.0], S_fuse=[30.0], f=[50.0], S_hid=[44.0]))
    v = I.arm_volumes(df)
    sm = (30.0 + 50.0) / 2
    assert v["T3"][0] == sm and v["T2"][0] == 44.0
    assert v["T1"][0] == pytest.approx(math.exp(0.75 * math.log(40.0) + 0.25 * math.log(sm)))
    assert v["RO_f"][0] == 50.0 and v["RO_fuse"][0] == 30.0
    assert v["RO_f075"][0] == pytest.approx(math.exp(0.75 * math.log(40.0) + 0.25 * math.log(50.0)))
    assert v["RO_fuse075"][0] == pytest.approx(math.exp(0.75 * math.log(40.0) + 0.25 * math.log(30.0)))
    assert (v["C1"][0], v["C2"][0], v["R0"][0]) == (10.0, 40.0, 55.0)
    assert list(v) == list(I.ARMS)


def test_errors_are_percentages_of_the_true_volume_with_a_sign():
    assert I.ape([90.0, 120.0], 100.0).tolist() == [10.0, 20.0]
    assert I.signed([90.0, 120.0], 100.0).tolist() == [-10.0, 20.0]
    assert I.ape(50.0, 100.0) == 50.0 and I.signed(150.0, 100.0) == 50.0


def test_point_statistics_are_per_sensor_and_the_score_is_the_larger_median():
    _, ctx = synth_ctx()
    ps = I.point_stats(ctx)
    for a in ctx["arms"]:
        med = {s: float(np.median(ctx["sens"][s]["ape"][a])) for s in SENSORS}
        assert ps[a]["ip"]["med"] == med["ip"] and ps[a]["v3b"]["med"] == med["v3b"]
        assert ps[a]["score"] == max(med.values())
        for s in SENSORS:
            e = ctx["sens"][s]["ape"][a]
            g = ctx["sens"][s]["sgn"][a]
            assert ps[a][s]["sgn"] == float(np.median(g)) and ps[a][s]["p90"] == float(np.percentile(e, 90)) and ps[a][s]["mean"] == float(np.mean(e)) and ps[a][s]["n"] == len(e)
    # the two sensors differ in the synthetic data, so a swap or a min() is visible
    assert any(ps[a]["ip"]["med"] != ps[a]["v3b"]["med"] for a in ctx["arms"])
    assert any(ps[a]["score"] != min(ps[a]["ip"]["med"], ps[a]["v3b"]["med"]) for a in ctx["arms"])


def test_the_context_sensors_hold_their_own_volumes_and_the_same_items():
    items, ctx = synth_ctx()
    for s in SENSORS:
        x = items[(items["sensor"] == s)].sort_values("scene")
        assert np.allclose(ctx["sens"][s]["vol"]["RO_f"], x["f"].to_numpy())
        assert np.allclose(ctx["sens"][s]["vol"]["T2"], x["S_hid"].to_numpy())
        assert np.allclose(ctx["sens"][s]["true"], x["true_vol_ml"].to_numpy())
    assert np.array_equal(ctx["sens"]["ip"]["scene"], ctx["sens"]["v3b"]["scene"])


def test_population_20_ml_and_above_is_inclusive_at_20():
    rows, first, split = synth(cats=("a", "b", "c", "d"), true=[19.99, 20.0, 20.01, 150.0])
    items = I.build_items(rows, first, split)
    c = I.make_context(items, "all", "gt", "ge20", groups={"all": None})
    assert c["n_items"] == 3 and sorted(c["sens"]["ip"]["true"].tolist()) == [20.0, 20.01, 150.0]
    assert c["K"] == 3 and c["n_categories"] == 3
    assert I.make_context(items, "all", "gt", "all", groups={"all": None})["n_items"] == 4
    c30 = I.make_context(items, "all", "gt", "ge20", small_ml=30.0, groups={"all": None})
    assert c30["n_items"] == 1


def test_clusters_are_the_categories_of_the_scene_not_the_name_of_the_item():
    names = ["a", "a", "zz", "b", "b", "c", "d", "d"]
    rows, first, split = synth(names=names)
    items = I.build_items(rows, first, split)
    c = I.make_context(items, "all", "gt", "all", groups={"all": None})
    assert c["cats"] == ["a", "b", "c", "d"] and c["K"] == 4
    wrong = I.make_context(I.build_items(rows, first, split, cluster="item_name"), "all", "gt", "all", groups={"all": None})
    assert wrong["cats"] != c["cats"] and "zz" in wrong["cats"]
    assert set(items["cat"]) == {"a", "b", "c", "d"}


def test_the_join_must_be_one_to_one():
    rows, first, split = synth()
    with pytest.raises(ValueError):
        I.build_items(rows.iloc[1:], first, split)
    with pytest.raises(ValueError):
        I.build_items(rows, first.iloc[:-1], split)


def test_groups_select_the_categories_of_the_group():
    cats = ("bell pepper", "bell pepper", "avocado", "avocado", "egg", "egg", "shrimp", "tomato")
    rows, first, split = synth(cats=cats)
    items = I.build_items(rows, first, split)
    g1 = I.make_context(items, "I", "gt", "all")
    g2 = I.make_context(items, "II", "gt", "all")
    assert g1["cats"] == ["bell pepper", "shrimp"] and g1["n_items"] == 3
    assert g2["cats"] == ["avocado", "egg", "tomato"] and g2["n_items"] == 5
    assert set(I.GROUP_I) == {"bell pepper", "cabbage", "cauliflower", "chicken wings", "shrimp"} and set(I.GROUP_II) == {"avocado", "bagel", "baked potato", "egg", "lychee", "tomato"}


def test_the_loss_rule_works_inside_a_context_and_removes_the_item_under_both_sensors():
    rows, first, split = synth()
    rows.loc[(rows["scene"] == "s901") & (rows["sensor"] == "v3b"), "f"] = np.nan
    items = I.build_items(rows, first, split)
    c = I.make_context(items, "all", "gt", "all", groups={"all": None})
    assert c["n_items"] == 7 and c["n_lost"] == 1 and c["n_before"] == 8 and "s901" not in c["sens"]["ip"]["scene"] and "s901" not in c["sens"]["v3b"]["scene"]
    keep = I.make_context(items, "all", "gt", "all", groups={"all": None}, apply_loss=False)
    assert keep["n_items"] == 8 and keep["n_lost"] == 0


def test_a_category_that_loses_all_its_items_is_no_cluster():
    rows, first, split = synth(cats=("a", "a", "b", "c"))
    rows.loc[rows["scene"] == "s902", "S_hid"] = np.nan
    c = I.make_context(I.build_items(rows, first, split), "all", "gt", "all", groups={"all": None})
    assert c["cats"] == ["a", "c"] and c["K"] == 2


# ----------------------------------------------------------------------------------------------- 2. the bootstrap against brute force
def brute_replicates(ctx, D):
    """Explicit resampling: for every draw row, the items of the drawn categories (a category drawn twice counts twice), then numpy's own median / percentile / mean."""
    out = {k: {} for k in ("med", "sgn", "p90", "mean")}
    for s in SENSORS:
        sd = ctx["sens"][s]
        idx_of = [np.flatnonzero(sd["ci"] == c) for c in range(ctx["K"])]
        for a in ctx["arms"]:
            m, g, p, mu = [], [], [], []
            for d in D:
                sel = np.concatenate([idx_of[c] for c in d])
                e, sg = sd["ape"][a][sel], sd["sgn"][a][sel]
                m.append(np.median(e))
                g.append(np.median(sg))
                p.append(np.percentile(e, 90))
                mu.append(np.mean(e))
            out["med"][(a, s)], out["sgn"][(a, s)], out["p90"][(a, s)], out["mean"][(a, s)] = (np.array(x) for x in (m, g, p, mu))
    return out


def test_monte_carlo_replicates_equal_brute_force_resampling():
    _, ctx = synth_ctx(seed=3)
    D = I.draw_matrix(ctx["K"], 300, 11)
    fast = I.mc_replicates(ctx, D=D)
    slow = brute_replicates(ctx, D)
    for kind in ("med", "sgn", "p90", "mean"):
        for key, x in slow[kind].items():
            assert np.allclose(fast[kind][key], x, atol=1e-10, rtol=0), (kind, key)
    for a in ctx["arms"]:
        assert np.allclose(fast["score"][a], np.maximum(slow["med"][(a, "ip")], slow["med"][(a, "v3b")]))


def test_the_three_call_forms_of_the_generator_give_one_stream_and_the_seed_matters():
    a = I.draw_matrix(7, 50, 20261206, "integers2d")
    assert np.array_equal(a, I.draw_matrix(7, 50, 20261206, "rows")) and np.array_equal(a, I.draw_matrix(7, 50, 20261206, "choice"))
    assert a.shape == (50, 7) and a.min() >= 0 and a.max() <= 6
    assert not np.array_equal(a, I.draw_matrix(7, 50, 20261207))
    with pytest.raises(ValueError):
        I.draw_matrix(7, 5, 1, "nope")


def test_the_category_numbering_of_the_draws_matters_and_a_permutation_acts_on_the_draws():
    _, ctx = synth_ctx(seed=5)
    D = I.draw_matrix(ctx["K"], 400, 7)
    base = I.mc_replicates(ctx, D=D)
    rev = I.mc_replicates(ctx, D=D, cat_order=np.arange(ctx["K"])[::-1])
    manual = I.mc_replicates(ctx, D=ctx["K"] - 1 - D)
    ident = I.mc_replicates(ctx, D=D, cat_order=np.arange(ctx["K"]))
    for key in base["med"]:
        assert np.array_equal(rev["med"][key], manual["med"][key]) and np.array_equal(ident["med"][key], base["med"][key])
    assert any(not np.array_equal(rev["med"][k], base["med"][k]) for k in base["med"])


def test_percentile_ends_are_numpy_linear_and_drop_empty_replicates():
    x = np.arange(1.0, 1001.0)
    assert I.pct_ends(x) == (float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5)))
    assert I.pct_ends(x, "lower") == (float(np.percentile(x, 2.5, method="lower")), float(np.percentile(x, 97.5, method="lower")))
    y = np.append(x, [np.nan, np.nan])
    assert I.pct_ends(y) == I.pct_ends(x)


def test_paired_difference_replicates_are_differences_of_replicate_scores_and_per_sensor_medians():
    _, ctx = synth_ctx(seed=9)
    rep = I.mc_replicates(ctx, 200, 1)
    d = I.diff_replicates(rep, "T1", "C1")
    assert np.array_equal(d["score"], rep["score"]["T1"] - rep["score"]["C1"])
    assert np.array_equal(d["ip"], rep["med"][("T1", "ip")] - rep["med"][("C1", "ip")]) and np.array_equal(d["v3b"], rep["med"][("T1", "v3b")] - rep["med"][("C1", "v3b")])
    # not the difference of the per-replicate max over arms of anything else: the score of an arm is the max of ITS two medians
    assert np.array_equal(rep["score"]["T1"], np.maximum(rep["med"][("T1", "ip")], rep["med"][("T1", "v3b")]))


# ----------------------------------------------------------------------------------------------- 3. the exact bootstrap against brute-force enumeration
def test_compositions_count_sum_to_k_and_probabilities_are_multinomial():
    for K in (1, 2, 3, 4, 5):
        counts, p = I.compositions(K)
        assert len(p) == math.comb(2 * K - 1, K)
        assert (counts.sum(axis=1) == K).all() and abs(p.sum() - 1.0) < 1e-12
        for c, pr in zip(counts, p):
            assert pr == pytest.approx(math.factorial(K) / np.prod([math.factorial(int(x)) for x in c]) / K ** K)
    assert len(I.compositions(11)[1]) == 352716 and len(I.compositions(10)[1]) == 92378


def test_exact_distribution_equals_brute_force_enumeration_of_all_ordered_draws():
    _, ctx = synth_ctx(cats=("a", "a", "b", "c", "c", "c"), seed=2)
    K = ctx["K"]
    ex = I.exact_context(ctx)
    p = ex["p"]
    assert K == 3
    # brute force: all K^K ordered draws, each with probability K^-K
    ordered = list(itertools.product(range(K), repeat=K))
    D = np.array(ordered)
    slow = brute_replicates(ctx, D)
    for key in (("T1", "ip"), ("C1", "v3b"), ("RO_f", "ip")):
        for kind in ("med", "sgn", "p90", "mean"):
            vals = slow[kind][key]
            # the exact distribution: value -> probability, built from the multisets
            from collections import defaultdict
            ref = defaultdict(float)
            for v in vals:
                ref[round(float(v), 9)] += 1.0 / K ** K
            got = defaultdict(float)
            for v, pr in zip(ex["st"][(kind, key[0], key[1])], p):
                got[round(float(v), 9)] += pr
            assert set(ref) == set(got), (kind, key)
            assert all(abs(ref[k] - got[k]) < 1e-12 for k in ref)
    a, b = "T1", "C1"
    score_diff = ex["st"][("score", a)] - ex["st"][("score", b)]
    brute = np.maximum(slow["med"][(a, "ip")], slow["med"][(a, "v3b")]) - np.maximum(slow["med"][(b, "ip")], slow["med"][(b, "v3b")])
    d = I.Dist(score_diff, p)
    assert d.p_lt(0.0) == pytest.approx(float(np.mean(brute < -1e-9)), abs=1e-12) and d.p_ge(0.0) == pytest.approx(float(np.mean(brute >= -1e-9)), abs=1e-12)
    for q in (0.025, 0.5, 0.975):
        assert d.quantile(q) == pytest.approx(float(np.sort(brute)[int(np.searchsorted(np.cumsum(np.ones(len(brute)) / len(brute)), q - 1e-12))]), abs=1e-9)


def test_dist_quantile_and_probabilities():
    d = I.Dist(np.array([3.0, 1.0, 2.0, 2.0]), np.array([0.1, 0.4, 0.3, 0.2]))
    assert d.quantile(0.4) == 1.0 and d.quantile(0.41) == 2.0 and d.quantile(0.9) == 2.0 and d.quantile(0.91) == 3.0 and d.quantile(1.0) == 3.0
    assert d.p_lt(2.0) == pytest.approx(0.4) and d.p_le(2.0) == pytest.approx(0.9) and d.p_ge(2.0) == pytest.approx(0.6) and d.p_gt(2.0) == pytest.approx(0.1)
    z = I.Dist(np.array([-1.0, 0.0, 1e-12, 2.0]), np.array([0.25, 0.25, 0.25, 0.25]))
    assert z.p_lt(0.0, ) == pytest.approx(0.25) and z.p_ge(0.0) == pytest.approx(0.75) and z.p_le(0.0) == pytest.approx(0.75)      # a value within 1e-9 of 0 is a tie at 0


def test_end_z_is_zero_for_a_valid_sample_quantile_and_counts_standard_errors_otherwise():
    d = I.Dist(np.arange(1.0, 101.0), np.ones(100))
    assert I.end_z(d, 3.0, 0.025) == 0.0 and I.end_z(d, 2.0, 0.025) < 0 < I.end_z(d, 5.0, 0.025)
    se = math.sqrt(0.025 * 0.975 / 10000)
    assert I.end_z(d, 5.0, 0.025, 10000) == pytest.approx((0.04 - 0.025) / se) and I.end_z(d, 2.0, 0.025, 10000) == pytest.approx((0.02 - 0.025) / se)


# ----------------------------------------------------------------------------------------------- 4. statements, readings, binomial prediction, print precision
def test_the_statement_holds_only_when_the_upper_end_is_below_zero():
    assert I.statement_verdict(-0.01, -5.0) == "holds" and I.statement_verdict(0.0, -5.0).startswith("does not hold: the interval of T_k - C1 includes 0")
    assert I.statement_verdict(2.2, -6.8) == "does not hold: the interval of T_k - C1 includes 0"
    assert I.statement_verdict(9.0, 0.5) == "does not hold: the interval of T_k - C1 excludes 0 on the worsening side"
    assert I.statement_line("T1", "gt", "all", -1.47, -6.84, 2.2) == "T1 gt/all: does not hold: the interval of T_k - C1 includes 0 (T_k - C1 = -1.5 [-6.8, +2.2])"
    assert I.reading_of(-3.0, -0.1) == "improving" and I.reading_of(0.1, 3.0) == "worsening" and I.reading_of(-0.1, 0.1) == "includes 0" and I.reading_of(-1.0, 0.0) == "includes 0"


def test_binomial_prediction_matches_explicit_summation():
    import decimal

    def brute(k, n, p):
        decimal.getcontext().prec = 80
        P = decimal.Decimal(repr(p))
        return float(sum(decimal.Decimal(math.comb(n, i)) * P ** i * (1 - P) ** (n - i) for i in range(0, k + 1)))
    for n, p, k in ((40, 0.1, 3), (40, 0.5, 20), (200, 0.02, 5), (10, 0.3, 0), (10, 0.3, 10)):
        assert I.binom_cdf(k, n, p) == pytest.approx(brute(k, n, p), rel=1e-9, abs=1e-12)
    assert I.binom_cdf(-1, 10, 0.3) == 0.0 and I.binom_cdf(3, 10, 0.0) == 1.0 and I.binom_cdf(3, 10, 1.0) == 0.0
    lo, hi = I.predicted_excludes(0.0231)
    assert 0.8 < lo < hi < 1.0 and lo == pytest.approx(brute(249, 10000, 0.0231), abs=1e-6) and hi == pytest.approx(brute(250, 10000, 0.0231), abs=1e-6)
    assert I.predicted_excludes(0.0)[0] == 1.0 and I.predicted_excludes(0.5)[1] < 1e-12 and I.predicted_excludes(0.025)[1] < 0.55
    assert I.predicted_excludes(0.02)[0] > I.predicted_excludes(0.0231)[0] > I.predicted_excludes(0.03)[0]
    # the rule behind it: the upper end of numpy's linear 97.5 % percentile of 10000 replicates is below 0 when at most 249 replicates are at or above 0, and not when 251 or more are
    for m, below in ((100, True), (249, True), (251, False), (400, False)):
        x = np.concatenate([np.full(10000 - m, -1.0), np.full(m, 1.0)])
        assert (np.percentile(x, 97.5) < 0) == below


def test_print_precision_criterion_is_half_a_unit_of_the_last_printed_digit():
    assert I.unit_of_last_digit(8.775970806) == pytest.approx(1e-9) and I.unit_of_last_digit(17.07569119) == pytest.approx(1e-8) and I.unit_of_last_digit(123.4567891) == pytest.approx(1e-7)
    assert I.agree(8.7759708063, 8.775970806)[0] and I.agree(8.775970806 + 0.4e-9, 8.775970806)[0]
    assert not I.agree(8.775970806 + 0.6e-9, 8.775970806)[0] and not I.agree(8.8, 8.775970806)[0]
    assert I.agree(17.075691193, 17.07569119)[0] and not I.agree(17.07569121, 17.07569119)[0]
    assert I.agree(np.nan, np.nan)[0] and not I.agree(1.0, np.nan)[0] and I.agree(1e-12, 0.0)[0] and not I.agree(1e-6, 0.0)[0]


def test_frame_comparison_flags_every_kind_of_difference():
    base = pd.DataFrame(dict(k=["a", "b"], n_items=[3, 4], label=["x", "y"], median_ip=[1.234567891, 2.0], lo_ip=[0.5, 0.6]))
    same = I.compare_frames(base.copy(), base, ["k"])
    assert same["ok"].all() and len(same) == 8
    other = base.copy()
    other.loc[0, "median_ip"] = 1.234567893
    other.loc[1, "n_items"] = 5
    other.loc[1, "label"] = "z"
    r = I.compare_frames(other, base, ["k"])
    assert sorted(r[~r["ok"]]["column"]) == ["label", "median_ip", "n_items"]
    missing = I.compare_frames(base.iloc[:1], base, ["k"])
    assert (~missing["ok"]).sum() == 1 and (missing["kind"] == "row").sum() == 1
    s = I.summarize_compare(r)
    assert s["n_disagreements"] == 3 and s["max_abs_diff"] == pytest.approx(2e-9, abs=1e-12)


def test_which_columns_are_interval_ends():
    ends = ["lo", "hi", "lo_ip", "hi_v3b", "signed_ip_lo", "p90_v3b_hi", "mean_ip_lo", "score_lo", "d_c1_hi", "diff_ip_lo", "diff_v3b_hi"]
    pts = ["median_ip", "score", "d_c1", "diff", "diff_ip", "signed_v3b", "n_ip", "n_items", "p90_ip", "mean_v3b"]
    assert all(I.is_end(c) for c in ends) and not any(I.is_end(c) for c in pts)


# ----------------------------------------------------------------------------------------------- 5. the doc parsers
DOC_SNIPPET = """## 7. The second TEST event (SAM 3D arms): the one scoring

Second TEST event (SAM 3D arms), group I, GT masks, rung B, T0, population 20 mL and above: 10 items per sensor in 4 categories (rows cut from x).

| arm | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | minus C1 [95 %] | minus C2 [95 %] | minus R0 [95 %] |
|---|---|---|---|---|---|---|---|---|
| C1 (owner's blend) | 20.3 [17.9, 26.8] | 20.3 [15.5, 26.8] | 15.4 [6.8, 20.3] | 20.3 / 12.3 | 27.0 / 26.5 |  | 3.3 [2.2, 4.0] | -9.5 [-11.2, -7.8] |

```
T1 gt/all: does not hold: the interval of T_k - C1 includes 0 (T_k - C1 = -1.5 [-6.8, +2.2])
```

* **T1** (T1 = S_mid|w0.75): the statement does not hold. T_k - C1 in GT masks, population all: -1.5 [-6.8, 2.2] (includes 0); the chain's masks, population 20 mL and above: 1.2 [-6.1, 2.1] (includes 0).
* Group I, GT masks, population 20 mL and above: T1 -5.0 [-8.6, -0.1] (excludes 0 on the improving side); T2 0.1 [-11.6, 1.4] (includes 0).
"""


def test_doc_tables_titles_cells_and_bullets_parse():
    lines, no = I.section7(DOC_SNIPPET)
    assert no == 1 and len(lines) == len(DOC_SNIPPET.splitlines())
    tabs = I.parse_tables(lines, no)
    assert len(tabs) == 1 and tabs[0]["title"].startswith("Second TEST event") and len(tabs[0]["rows"]) == 1
    c = I.title_context(tabs[0]["title"])
    assert c["masks"] == "gt" and c["pop"] == "ge20" and c["group"] == "I" and c["data"] == "TEST" and c["counts"] == (10, 4)
    cells = tabs[0]["rows"][0][1]
    assert I.CELL_EST.match(cells[1]).groups() == ("20.3", "17.9", "26.8") and I.CELL_PAIR.match(cells[4]).groups() == ("20.3", "12.3") and cells[6] == ""
    assert I.ARM_OF_LABEL.match("RO_fuse075 = S_fuse, w 0.75").group(1) == "RO_fuse075" and I.ARM_OF_LABEL.match("RO_f075 = f").group(1) == "RO_f075" and I.ARM_OF_LABEL.match("RO_fuse = S_fuse").group(1) == "RO_fuse"
    st = I.parse_statement_lines(lines, no)
    assert len(st) == 1 and (st[0]["arm"], st[0]["masks"], st[0]["diff"], st[0]["lo"], st[0]["hi"]) == ("T1", "gt", -1.5, -6.8, 2.2) and st[0]["verdict"].startswith("does not hold")
    tb = I.parse_t_bullets(lines, no)
    assert [(b["masks"], b["pop"], b["diff"], b["lo"], b["hi"], b["reading"]) for b in tb] == [("gt", "all", -1.5, -6.8, 2.2, "includes 0"), ("sam", "ge20", 1.2, -6.1, 2.1, "includes 0")]
    gb = I.parse_group_bullets(lines, no)
    assert [(b["group"], b["arm"], b["diff"], b["reading"]) for b in gb] == [("I", "T1", -5.0, "excludes 0 on the improving side"), ("I", "T2", 0.1, "includes 0")]
    assert I.reading_word(-8.6, -0.1) == "excludes 0 on the improving side" and I.reading_word(-0.2, 1.0) == "includes 0" and I.reading_word(0.2, 1.0) == "excludes 0 on the worsening side"


def test_doc_rounding_is_to_one_decimal_with_boundary_cases_reported():
    assert I.doc_agree(8.775970806, 8.8) == (True, False) and I.doc_agree(-0.04, -0.0) == (True, False) and I.doc_agree(-1.4711, -1.5) == (True, False)
    ok, boundary = I.doc_agree(8.7, 8.8)
    assert not ok and not boundary
    ok, boundary = I.doc_agree(8.75000001, 8.7)
    assert not ok and boundary
    assert I.fmt1(0.05) in (0.1, 0.0) and I.fmt1(-0.0001) == 0.0


def test_the_seed_layout_and_vector_agree_and_depend_on_the_seed():
    items, _ = synth_ctx(cats=("a", "a", "b", "b", "c", "c", "d", "d"), seed=1)
    ctxs = {("all", "gt", "all"): I.make_context(items, "all", "gt", "all", groups={"all": None})}
    lay = I.seed_layout(ctxs)
    v1, v2, v1b = I.seed_vector(ctxs, 1, 300), I.seed_vector(ctxs, 2, 300), I.seed_vector(ctxs, 1, 300)
    assert len(lay) == len(v1) == 10 * 6 + 24 * 6 and np.array_equal(v1, v1b) and not np.array_equal(v1, v2)
    j_lo = lay.index((("all", "gt", "all"), "cmp", "T1-C1", "diff", "lo"))
    j_hi = lay.index((("all", "gt", "all"), "cmp", "T1-C1", "diff", "hi"))
    rep = I.mc_replicates(ctxs[("all", "gt", "all")], 300, 1, kinds=("med",))
    d = I.diff_replicates(rep, "T1", "C1")["score"]
    assert (v1[j_lo], v1[j_hi]) == I.pct_ends(d)
    M = I.run_seeds(ctxs, [1, 2], 300, workers=1)
    assert np.array_equal(M[0], v1) and np.array_equal(M[1], v2)
    sr = I.seed_readings(lay, v1, M)
    assert len(sr) == 24 and set(sr["reg_reading"]) <= {"improving", "worsening", "includes 0"} and (sr["n_seeds"] == 2).all()


# ----------------------------------------------------------------------------------------------- 6. the committed files of the event
@pytest.fixture(scope="module")
def data():
    rows, first, split = I.load_rows(), I.load_first(), I.load_split()
    items = I.build_items(rows, first, split)
    ctxs, fctxs = I.all_contexts(items), I.first_contexts(items)
    T, C = I.build_tables(ctxs, fctxs)
    return dict(rows=rows, first=first, split=split, items=items, ctxs=ctxs, fctxs=fctxs, T=T, C=C, tab=pd.read_csv(I.PATHS["tables"]), cmp=pd.read_csv(I.PATHS["comparisons"]),
                dev=pd.read_csv(I.PATHS["dev_tables"]))


def test_the_rows_join_the_first_event_file_and_the_committed_arms_equal_my_recomputation(data):
    rows, first, split = data["rows"], data["first"], data["split"]
    assert len(rows) == 112 and len(first) == 112 and rows["scene"].nunique() == 28 and split.loc[rows["scene"].unique(), "category"].nunique() == 11
    v = I.arm_volumes(rows)
    for t in I.ARMS_T:
        assert np.abs(v[t] - rows[t].to_numpy()).max() < 1e-9
    assert np.abs(I.s_mid(rows["S_fuse"], rows["f"]) - rows["S_mid"].to_numpy()).max() < 1e-9
    m = rows.merge(first, on=I.KEY, suffixes=("", "_f"))
    for c in I.ARMS_REF:
        assert np.abs(m[c] - m[c + "_f"]).max() < 1e-9
    assert (m["item_id"] == m["item_id_f"]).all() and (m["category"] == m["scene"].map(split["category"])).all()
    assert {k: (c["n_items"], c["n_categories"], c["n_lost"]) for k, c in data["ctxs"].items()} == {
        ("all", "gt", "all"): (28, 11, 0), ("all", "gt", "ge20"): (24, 10, 0), ("all", "sam", "all"): (28, 11, 0), ("all", "sam", "ge20"): (24, 10, 0),
        ("I", "gt", "all"): (14, 5, 0), ("I", "gt", "ge20"): (10, 4, 0), ("I", "sam", "all"): (14, 5, 0), ("I", "sam", "ge20"): (10, 4, 0),
        ("II", "gt", "all"): (14, 6, 0), ("II", "gt", "ge20"): (14, 6, 0), ("II", "sam", "all"): (14, 6, 0), ("II", "sam", "ge20"): (14, 6, 0)}


def test_every_point_number_of_the_committed_tables_is_reproduced_at_the_print_precision(data):
    r1 = I.compare_frames(data["T"], data["tab"], I.IDCOLS)
    r2 = I.compare_frames(data["C"], data["cmp"], ["group", "basis", "masks", "rung", "capture", "pop", "name"])
    for r in (r1, r2):
        pts = r[~r["column"].map(I.is_end)]
        assert len(pts) > 1500 and pts["ok"].all()
        fin = pts[np.isfinite(pts["absdiff"])]
        assert fin["units"].max() <= 0.5 * (1 + 1e-6)
    assert len(r1) == 6072 and len(r2) == 3600


def test_the_registered_seed_reproduces_every_committed_interval_end(data):
    r1 = I.compare_frames(data["T"], data["tab"], I.IDCOLS)
    r2 = I.compare_frames(data["C"], data["cmp"], ["group", "basis", "masks", "rung", "capture", "pop", "name"])
    e = pd.concat([r1[r1["column"].map(I.is_end)], r2[r2["column"].map(I.is_end)]])
    assert len(e) == 5232 and e["ok"].all()


def test_another_seed_or_a_reversed_numbering_does_not_reproduce_the_committed_ends(data):
    def ends_not_reproduced(**kw):
        T, C = I.build_tables(data["ctxs"], data["fctxs"], **kw)
        r1 = I.compare_frames(T, data["tab"], I.IDCOLS)
        r2 = I.compare_frames(C, data["cmp"], ["group", "basis", "masks", "rung", "capture", "pop", "name"])
        e = pd.concat([r1[r1["column"].map(I.is_end)], r2[r2["column"].map(I.is_end)]])
        return int((~e["ok"]).sum())
    assert ends_not_reproduced(seed=I.SEED_REG + 1) > 1000
    assert ends_not_reproduced(order="reversed") > 1000
    assert ends_not_reproduced(shared_state=True) > 1000
    assert ends_not_reproduced(scheme="rows", order="appearance") == 0          # the same stream and the same numbering on these data


def test_the_first_events_own_committed_numbers_are_reproduced_to_1e9(data):
    f = I.compare_first_event(data["T"], data["C"])
    assert len(f) == 540 and f["ok"].all() and f["absdiff"].max() < 1e-9


def test_summary_json_and_report_md_are_reproduced(data):
    s = I.compare_summary(data["C"], data["ctxs"])
    assert len(s) > 100 and s["ok"].all()
    r = pd.DataFrame(I.check_report_md(data["T"], data["C"]))
    assert len(r) > 4000 and r["ok"].all()


def test_the_six_statements_are_reproduced_verbatim_and_do_not_hold(data):
    st = I.statements(data["C"])
    assert [s["line"] for s in st] == [
        "T1 gt/all: does not hold: the interval of T_k - C1 includes 0 (T_k - C1 = -1.5 [-6.8, +2.2])",
        "T2 gt/all: does not hold: the interval of T_k - C1 includes 0 (T_k - C1 = +1.4 [-4.6, +5.4])",
        "T3 gt/all: does not hold: the interval of T_k - C1 includes 0 (T_k - C1 = +5.4 [-5.1, +10.0])",
        "T1 sam/all: does not hold: the interval of T_k - C1 includes 0 (T_k - C1 = +0.2 [-6.5, +2.1])",
        "T2 sam/all: does not hold: the interval of T_k - C1 includes 0 (T_k - C1 = +2.3 [-5.5, +6.8])",
        "T3 sam/all: does not hold: the interval of T_k - C1 includes 0 (T_k - C1 = +3.1 [-7.5, +8.0])"]
    assert [s["decides"] for s in st] == [True, True, True, False, False, False]


def test_exact_bootstrap_of_a_small_context_brackets_the_committed_ends(data):
    ctx = data["ctxs"][("II", "gt", "all")]
    tr = [r for r in data["T"].to_dict("records") if (r["group"], r["masks"], r["pop"], r["basis"]) == ("II", "gt", "all", "event")]
    cr = [r for r in data["C"].to_dict("records") if (r["group"], r["masks"], r["pop"], r["basis"]) == ("II", "gt", "all", "event")]
    ir, dr = I.exact_rows(ctx, tr, cr)
    ir, dr = pd.DataFrame(ir), pd.DataFrame(dr)
    assert ir["n_multisets"].iloc[0] == 462 and ctx["K"] == 6
    assert np.abs(ir[["z_lo", "z_hi"]].to_numpy()).max() < 3.5 and np.abs(dr[["z_lo", "z_hi"]].to_numpy()).max() < 3.5
    assert np.allclose(dr["p_lt0"] + dr["p_eq0"] + dr["p_gt0"], 1.0)
    # the exact probabilities of the group II differences are consistent with the exact interval: P(diff >= 0) < 2.5 % iff the exact upper end is below 0
    s = dr[dr["which"] == "score"]
    assert (s[s["p_ge0"] < 0.025 - 1e-9]["exact_hi"] < 0).all() and (s[s["p_ge0"] > 0.025 + 1e-9]["exact_hi"] >= 0).all()
    assert (s[s["p_le0"] < 0.025 - 1e-9]["exact_lo"] > 0).all() and (s[s["p_le0"] > 0.025 + 1e-9]["exact_lo"] <= 0).all()


def test_the_item3_intervals_exclude_zero_at_the_registered_seed_and_the_quoted_numbers_are_the_printed_ones(data):
    C = data["C"]
    for it in I.ITEM3:
        r = C[(C["group"] == it["group"]) & (C["basis"] == "event") & (C["masks"] == it["masks"]) & (C["pop"] == it["pop"]) & (C["name"] == it["name"])].iloc[0]
        assert (I.fmt1(r["diff"]), I.fmt1(r["lo"]), I.fmt1(r["hi"])) == it["quoted"]
        assert I.reading_of(r["lo"], r["hi"]) != "includes 0"


def test_counts_gates_hashes_and_the_freeze_file_all_pass(data):
    L = I.counts_and_gates(data["rows"], data["first"], data["split"], data["ctxs"], data["items"]) + I.freeze_checks()
    bad = [c for c in L if not c["ok"]]
    assert len(L) >= 40 and not bad, bad


def test_the_doc_section_7_agrees_with_the_recomputed_values(data):
    dc = I.doc_check(I.PATHS["doc"].read_text(), data["T"], data["C"], data["dev"], data["ctxs"])
    assert dc["n_tables"] == 24 and dc["n_table_rows"] == 136 and len(dc["cells"]) > 2800 and not dc["structural"]
    assert all(c["ok"] for c in dc["cells"]) and all(c["ok"] for c in dc["claims"])
    assert sum(c["data"] == "DEV" for c in dc["cells"]) > 500


def test_a_planted_change_in_the_doc_is_caught(data):
    doc = I.PATHS["doc"].read_text()
    changes = [("| T1 = S_mid, w 0.75 | 8.8 [5.9, 17.0] |", "| T1 = S_mid, w 0.75 | 8.9 [5.9, 17.0] |"),
               ("-8.3 [-16.3, -0.4] |", "-8.3 [-16.3, 0.4] |"),
               ("T1 gt/all: does not hold: the interval of T_k - C1 includes 0 (T_k - C1 = -1.5 [-6.8, +2.2])", "T1 gt/all: holds (T_k - C1 = -1.5 [-6.8, +2.2])"),
               ("one excludes 0, on the improving side", "two exclude 0, on the improving side"),
               ("| DEV | T1 = S_mid, w 0.75 | 5.8 [3.9, 11.1] |", "| DEV | T1 = S_mid, w 0.75 | 5.9 [3.9, 11.1] |")]
    for old, new in changes:
        assert old in doc, old
        d2 = doc.replace(old, new, 1)
        dc = I.doc_check(d2, data["T"], data["C"], data["dev"], data["ctxs"])
        assert any(not c["ok"] for c in dc["cells"]) or any(not c["ok"] for c in dc["claims"]) or dc["structural"], old


def test_dev_tables_quoted_in_the_doc_are_reproduced_from_the_dev_rows():
    Tdev, Cdev, ctxs = I.dev_tables_mine(I.load_split())
    dev, devc = pd.read_csv(I.PATHS["dev_tables"]), pd.read_csv(I.PATHS["dev_comparisons"])
    r1 = I.compare_frames(Tdev, dev, I.IDCOLS)
    r2 = I.compare_frames(Cdev, devc, ["group", "basis", "masks", "rung", "capture", "pop", "name"])
    assert r1["ok"].all() and r2["ok"].all() and len(r1) + len(r2) == 3688
    assert {k: (c["n_items"], c["n_categories"]) for k, c in ctxs.items()} == {("all", "gt", "all"): (46, 21), ("all", "gt", "ge20"): (37, 18), ("all", "sam", "all"): (46, 21), ("all", "sam", "ge20"): (37, 18)}
    Ts, Cs, _ = I.dev_tables_mine(I.load_split(), "stored")
    assert not I.compare_frames(Ts, dev, I.IDCOLS)["ok"].all()          # the stored blend|w0.75 arm row is another reading, which does not reproduce the table


def test_the_order_of_events_from_git():
    g = I.git_facts()
    assert all(o["by_time"] and o["by_ancestry"] and o["head_contains_both"] for o in g["order"])
    for f in g["files"]:
        assert f["commits_after_event"] == [] and f["diff_to_event_empty"] and f["worktree_clean"], f["path"]
    sc = next(f for f in g["files"] if f["path"].endswith("s3deasy_test_score.py"))
    assert sc["last_commit_before_rows"]
    assert next(f for f in g["files"] if f["path"].endswith("frozen_s3d.json"))["only_the_freeze_commit"]
    rp = g["repair"]
    assert rp["removed"] == rp["added"] == 56 and rp["removed_all_v3b"] and rp["added_all_v3b"] and rp["pairs_differ_only_in_scan_dir"] == 56 and rp["all_changed_lines_are_v3b"] and rp["unchanged_since_repair"]
    assert rp["changed_line_numbers"] == list(range(29, 57)) + list(range(85, 113)) and rp["n_v3b_lines_after"] == 56 and rp["n_lines_after"] == 112
    assert all(c["ok"] for c in I.doc_commit_times(I.PATHS["doc"].read_text())) and g["log"]["fit_batch_after_identity_commit"] and g["log"]["scored_time_stated"]


def test_the_alternative_readings_do_not_reproduce_the_committed_numbers(data):
    a = I.ambiguity_measures(data["rows"], data["first"], data["split"], data["ctxs"], data["fctxs"], data["T"], data["C"], data["tab"], data["cmp"])
    assert a["per_sensor_diff"]["difference_of_medians"] == a["per_sensor_diff"]["total"] == 576 and a["per_sensor_diff"]["median_of_itemwise_differences"] < 20
    assert a["score_interval"]["from_replicate_scores"] == a["score_interval"]["total"] == 240 and a["score_interval"]["larger_of_the_sensors_ends"] < 240
    assert not a["floor"]["any_below_1ml"] and a["weight_convention"]["T1"]["weight_on_S_arm"] > 10.0 > a["weight_convention"]["T1"]["committed"]
    assert a["cluster_by_item_name"]["ends_not_reproduced"] > 100 and a["empty_categories_kept"]["ends_not_reproduced"] > 100
    assert a["c1_reading"]["max_abs_diff_ml"] < 1e-9 and a["boundaries"]["n_true_volume_at_20"] == 0 and a["boundaries"]["n_ends_exactly_zero"] == 0


# ----------------------------------------------------------------------------------------------- 7. independence of the tool
def test_the_tool_and_this_file_import_only_numpy_pandas_and_the_standard_library():
    std = {"__future__", "argparse", "ast", "hashlib", "itertools", "json", "math", "os", "pathlib", "pickle", "re", "subprocess", "sys", "tempfile", "time", "collections", "concurrent", "concurrent.futures", "shutil", "decimal"}
    allowed = std | {"numpy", "pandas", "pytest", "tools"}
    for path in (ROOT / "pipeline/tools/s3deasy_test_indep.py", Path(__file__)):
        tree = ast.parse(path.read_text())
        mods = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                mods |= {a.name.split(".")[0] for a in n.names}
            elif isinstance(n, ast.ImportFrom) and n.module:
                mods.add(n.module.split(".")[0] if not n.module.startswith("concurrent") else n.module)
        assert mods <= allowed | {"concurrent.futures"}, (path.name, mods - allowed)
    tool = (ROOT / "pipeline/tools/s3deasy_test_indep.py").read_text()
    imports = [ln for ln in tool.splitlines() if ln.lstrip().startswith(("import ", "from "))]
    for forbidden in ("s3deasy_test_score", "s3deasy_test_rows", "s3deasy_score", "s3deasy_freeze", "voldial_score", "voldial_stats", "voldial_r2a", "voldial_test", "eval."):
        assert not any(forbidden in ln for ln in imports), forbidden
    assert "from tools import" in Path(__file__).read_text()          # the only project import of the tests is the tool itself


def test_exact_bootstrap_of_the_11_category_context_gives_the_probabilities_of_item_3(data):
    ctx = data["ctxs"][("all", "gt", "all")]
    tr = [r for r in data["T"].to_dict("records") if (r["group"], r["masks"], r["pop"], r["basis"]) == ("all", "gt", "all", "event")]
    cr = [r for r in data["C"].to_dict("records") if (r["group"], r["masks"], r["pop"], r["basis"]) == ("all", "gt", "all", "event")]
    ir, dr = I.exact_rows(ctx, tr, cr)
    ir, dr = pd.DataFrame(ir), pd.DataFrame(dr)
    assert ir["n_multisets"].iloc[0] == 352716 and ctx["K"] == 11
    assert np.abs(ir[["z_lo", "z_hi"]].to_numpy()).max() < 3.5 and np.abs(dr[["z_lo", "z_hi"]].to_numpy()).max() < 3.5
    r = dr[(dr["name"] == "T1-R0") & (dr["which"] == "score")].iloc[0]
    assert 0.0225 < r["p_ge0"] < 0.0235 and r["exact_hi"] < 0 < r["p_ge0"] and abs(r["p_lt0"] + r["p_eq0"] + r["p_gt0"] - 1.0) < 1e-12
    for t in I.ARMS_T:
        q = dr[(dr["name"] == f"{t}-C1") & (dr["which"] == "score")].iloc[0]
        assert q["p_ge0"] > 0.1 and q["exact_hi"] > 0


def test_edge_vector_counts_replicates_on_the_committed_side_of_zero(data):
    # at the registered seed all six intervals of item 3 exclude 0 on their side; at seed 4 two of them (T1 - R0 with GT masks, T1 - C2 with the chain's masks at 20 mL and above) do not
    for seed in (I.SEED_REG, 4):
        v = I.edge_vector(data["ctxs"], seed)
        assert v.shape == (6, 3)
        for j, (key, a, b, side) in enumerate(I.edge_cases()):
            rep = I.mc_replicates(data["ctxs"][key], 10000, seed, kinds=("med",))
            d = rep["score"][a] - rep["score"][b]
            lo, hi = I.pct_ends(d)
            assert v[j, 0] == float(hi < 0 if side == "improving" else lo > 0)
            assert v[j, 1] == float((d >= -1e-9).sum()) and v[j, 2] == float((d <= 1e-9).sum())
            # the rule behind the share: at most 249 replicates at or above 0 gives an upper end below 0, 251 or more never does
            if side == "improving":
                assert (v[j, 1] <= 249) <= bool(v[j, 0]) <= (v[j, 1] <= 250)
        if seed == I.SEED_REG:
            assert v[:, 0].all()
        else:
            assert v[0, 0] == 0.0 and v[2, 0] == 0.0
    assert [c[3] for c in I.edge_cases()] == ["improving"] * 5 + ["worsening"]


def test_edge_table_arithmetic():
    rt = pd.DataFrame([dict(group=it["group"], masks=it["masks"], pop=it["pop"], name=it["name"], p_ge0=0.02, p_le0=0.97) for it in I.ITEM3])
    rng = np.random.default_rng(1)
    E = np.zeros((40, 6, 3))
    E[:, :, 0] = rng.integers(0, 2, (40, 6))
    E[:, :, 1] = rng.integers(180, 260, (40, 6))
    E[:, :, 2] = rng.integers(9000, 9900, (40, 6))
    t = I.edge_table(E, rt)
    assert len(t) == 6 and (t["n_seeds"] == 40).all()
    for j, c in enumerate(I.edge_cases()):
        side = c[3]
        m = E[:, j, 1] if side == "improving" else E[:, j, 2]
        r = t.iloc[j]
        assert r["share_excludes0"] == E[:, j, 0].mean() and r["count_mean"] == pytest.approx(m.mean()) and r["count_sd"] == pytest.approx(m.std(ddof=1))
        assert r["share_count_at_most_249"] == (m <= 249).mean() and r["share_count_at_most_250"] == (m <= 250).mean()
        assert r["exact_p_other_side"] == (0.02 if side == "improving" else 0.97)
        assert (r["predicted_lo"], r["predicted_hi"]) == I.predicted_excludes(r["exact_p_other_side"])


def test_the_committed_verdict_is_consistent_with_a_fresh_recomputation(data):
    path = ROOT / "results/s3deasy/indep_test/verdict.json"
    if not path.exists():
        pytest.skip("verdict.json not written yet")
    v = json.loads(path.read_text())
    for key in ("n_compared", "n_disagreements", "statements_reproduced", "exact_probabilities", "seed_flip_rates", "doc_numbers_checked", "ambiguities", "order_of_events_clean"):
        assert key in v, key
    assert v["n_disagreements"] == 0 and v["order_of_events_clean"] is True
    assert v["n_compared"] == sum(p["n_compared"] for p in v["parts"].values()) and v["n_disagreements"] == sum(p["n_disagreements"] for p in v["parts"].values())
    assert v["statements_reproduced"]["n"] == 6 and v["statements_reproduced"]["lines"] == [s["line"] for s in I.statements(data["C"])]
    assert len(v["exact_probabilities"]["item3_intervals"]) == len(I.ITEM3) == 6 and len(v["exact_probabilities"]["statements"]) == 6
    for r in v["exact_probabilities"]["statements"]:
        assert r["committed_verdict"].startswith("does not hold") and r["seed_share_holds"] == 0.0
    assert v["seed_flip_rates"]["n_seeds"] >= 100
