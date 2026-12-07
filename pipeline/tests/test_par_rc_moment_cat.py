"""Tests of eval.par_rc_moment_cat (stage 3f of track PAR/recon, note A3.6: the arm P_rhoc, a fullness ratio measured on the OTHER items of the item's category) on a MADE-UP study: the 12 scenes of the scoring tests, with
categories of 3, 2, 1, 1, 3 and 2 items, a different true fullness ratio per scene, one object per scene.  No real file is read.

What is checked: the other-items median by hand (same sensor, same category, another object, finite values only, the fallback); the three arms by hand (the log blend in mL); the arms of the made-up study against hand values, the
fallback rows against P_envk and P_envk_d, the own-ratio path against PO_rho@a and the blend path against PB075@a; that changing the true volume of one item moves none of its own values (and only its category mates and other
categories' fallback rows), by hand and by the probe; that the probe passes on the clean arm and FAILS on planted leaks and on a leaky arm; the scoring (per-sensor medians, score, paired difference, the sets of 10 and 2 items, no
word for the 2); the spread by hand; the booleans of the rule and the inside / outside lines by hand; the check against a committed scoring written by the scoring module; the files of a complete run, the stop on a failed gate,
and a second run that is byte-identical.
"""
from __future__ import annotations

import copy
import json
import math

import numpy as np
import pytest

from eval import par_rc_moment as M
from eval import par_rc_moment_score as S
from eval import par_rc_moment_cat as C
from test_par_rc_moment_score import make_doc, make_study, write_study

X = S.X
CAT_PLAN = ["apple", "apple", "apple", "bread", "bread", "cake", "donut", "egg", "egg", "egg", "fig", "fig"]
RHO_PLAN = [0.50, 0.54, 0.58, 0.62, 0.70, 0.66, 0.60, 0.52, 0.56, 0.64, 0.68, 0.72]
B_TEST = 100


# ------------------------------------------------------------------------------------------------------------------------------ the made-up study
def make_cat_study():
    cells, rows, r2a, truth, _ = make_study()
    scenes = sorted(truth)
    cat, rho = dict(zip(scenes, CAT_PLAN)), dict(zip(scenes, RHO_PLAN))
    for r in rows:
        r["category"], r["object"] = cat[r["scene"]], f"obj_{r['scene']}"
    for r in r2a:
        r["category"] = cat[r["scene"]]
    for k, c in cells.items():
        v = truth[k[0]] * 1e-6 / rho[k[0]]
        for p in ("a", "b"):                                                # the same true fullness at both admissible pairs: a tie, so every category chooses a
            c["oracle_true"]["stats"][p] = dict(c["oracle_true"]["stats"][p], V_env=v, A=v / 0.03)
    return cells, rows, r2a, truth, cat, rho


def r2_of(r2a_rows):
    return dict(key=[(r["scene"], r["sensor"], r["masks"], r["rung"]) for r in r2a_rows], cat=np.array([r["category"] for r in r2a_rows], dtype=str),
                group=np.array([S.ctx_group(r["sensor"], r["rung"], r["masks"]) for r in r2a_rows], dtype=str), t3=np.array([float(r["T3_mm"]) for r in r2a_rows]),
                sd=np.array([float(r["sd_top_med_mm"]) for r in r2a_rows]))


@pytest.fixture(scope="module")
def study():
    cells, rows, r2a_rows, truth_scene, cat, rho = make_cat_study()
    R = S.Rows(rows)
    r2 = r2_of(r2a_rows)
    ctxs = S.make_contexts(cells, R)
    oracle = S.read_oracle(ctxs)
    truth = dict(R.truth)
    consts = S.fold_constants(ctxs, oracle, truth, r2)
    arms = S.compose(ctxs, consts, truth, oracle, R)
    cs = C.cat_study(ctxs, consts, truth, oracle, arms, R)
    return dict(cells=cells, rows=rows, r2a_rows=r2a_rows, R=R, r2=r2, ctxs=ctxs, oracle=oracle, truth=truth, consts=consts, arms=arms, cs=cs, scene_truth=truth_scene, cat=cat, rho=rho)


@pytest.fixture(scope="module")
def committed(study, tmp_path_factory):
    """The scoring module's own committed-style output (cells.csv, inputs.json) on the made-up study, written by `run_all` of the scoring module."""
    tmp = tmp_path_factory.mktemp("cat_committed")
    write_study(tmp, study["cells"], study["rows"], study["r2a_rows"])
    (tmp / "doc.md").write_text(make_doc(study["R"], sorted(study["scene_truth"]), B_TEST))
    assert S.run_all(str(tmp / "cells"), str(tmp / "rows.csv"), str(tmp / "r2a.csv"), str(tmp / "doc.md"), str(tmp / "committed"), B=B_TEST) == 0
    return tmp


def idx(ctx, scene, sensor="ip"):
    return ctx.keys.index((scene, sensor, ctx.masks, ctx.rung))


# ------------------------------------------------------------------------------------------------------------------------------ the other-items median
def test_category_ratio_by_hand():
    rho = [0.5, 0.6, 0.8, 0.7, 0.9, 0.4]
    cat = ["a", "a", "a", "b", "b", "c"]
    ratio, n_other, fb = C.category_ratio(rho, cat, ["ip"] * 6, [f"o{i}" for i in range(6)], [0.1, 0.1, 0.1, 0.1, 0.1, 0.62])
    assert np.allclose(ratio, [0.7, 0.65, 0.55, 0.9, 0.7, 0.62], rtol=0, atol=1e-15)
    assert n_other.tolist() == [2, 2, 2, 1, 1, 0] and fb.tolist() == [False] * 5 + [True]


def test_category_ratio_uses_the_same_sensor_other_objects_and_finite_values_only():
    # two sensors: the ratio of a row never sees the other sensor's rows
    rho = [0.5, 0.6, 0.8, 0.51, 0.62, 0.9]
    ratio, n_other, fb = C.category_ratio(rho, ["a"] * 6, ["ip"] * 3 + ["v3b"] * 3, ["o1", "o2", "o3"] * 2, [9.0] * 6)
    assert np.allclose(ratio, [0.7, 0.65, 0.55, 0.76, 0.705, 0.565], rtol=0, atol=1e-15) and n_other.tolist() == [2] * 6 and not fb.any()
    # the same object (leave-one-OBJECT-out): rows 0 and 1 are one object, so row 0 sees only row 2
    ratio, n_other, fb = C.category_ratio([0.5, 0.6, 0.8], ["a"] * 3, ["ip"] * 3, ["o1", "o1", "o2"], [9.0] * 3)
    assert ratio[0] == 0.8 and n_other[0] == 1 and ratio[2] == pytest.approx(0.55, rel=1e-12) and n_other[2] == 2
    # a non-finite or non-positive ratio of another item does not count; with no usable other item the row is a fallback
    ratio, n_other, fb = C.category_ratio([0.5, float("nan"), 0.8], ["a"] * 3, ["ip"] * 3, ["o1", "o2", "o3"], [9.0] * 3)
    assert ratio[0] == 0.8 and n_other[0] == 1 and ratio[2] == 0.5 and ratio[1] == pytest.approx(0.65, rel=1e-12) and n_other[1] == 2
    ratio, n_other, fb = C.category_ratio([0.5, float("nan"), -1.0], ["a"] * 3, ["ip"] * 3, ["o1", "o2", "o3"], [0.33, 0.44, 0.55])
    assert fb.tolist() == [True, False, False] and ratio[0] == 0.33 and ratio[1] == 0.5 and ratio[2] == 0.5 and n_other.tolist() == [0, 1, 1]       # row 0 has no usable other row; the others see row 0 only


def test_the_planted_leaks_use_the_items_own_row():
    rho = [0.5, 0.6, 0.8]
    own, n, fb = C.planted_own_ratio(rho, ["a"] * 3, ["ip"] * 3, ["o1", "o2", "o3"], [9.0] * 3)
    assert own.tolist() == rho and not fb.any()
    inc, n, fb = C.planted_incl_ratio(rho, ["a"] * 3, ["ip"] * 3, ["o1", "o2", "o3"], [9.0] * 3)
    assert inc.tolist() == [0.6, 0.6, 0.6] and n.tolist() == [3, 3, 3]
    clean, _, _ = C.category_ratio(rho, ["a"] * 3, ["ip"] * 3, ["o1", "o2", "o3"], [9.0] * 3)
    assert clean.tolist() != inc.tolist()


def test_other_ratio_arms_by_hand_in_ml_with_the_log_blend():
    out = C.other_ratio_arms([100.0, 200.0], [90.0, 180.0], [50e-6, 80e-6], [0.7, 0.5], [0.7, 0.6])
    assert np.allclose(out["P_rhoc"], [70.0, 100.0], rtol=1e-14) and np.allclose(out["P_rhoc_d"], [63.0, 108.0], rtol=1e-14)
    hand = [math.exp(0.75 * math.log(70.0) + 0.25 * math.log(50.0)), math.exp(0.75 * math.log(100.0) + 0.25 * math.log(80.0))]
    assert np.allclose(out["PBc075"], hand, rtol=1e-12)
    # a carve volume under 1 mL is floored at 1 mL, as in MAIN's blend
    low = C.other_ratio_arms([100.0], [100.0], [0.2e-6], [0.5], [0.5])
    assert low["PBc075"][0] == pytest.approx(math.exp(0.75 * math.log(50.0)), rel=1e-12)


def test_category_counts_and_the_sets():
    n = C.category_counts(["a", "a", "b", "a"], ["ip", "ip", "ip", "v3b"], ["o1", "o2", "o3", "o1"])
    assert n.tolist() == [2, 2, 1, 1]
    m = C.set_masks(["a", "a", "b", "a"], ["ip", "ip", "ip", "v3b"], ["o1", "o2", "o3", "o1"])
    assert m["all"].all() and m["multi"].tolist() == [True, True, False, False] and m["single"].tolist() == [False, False, True, True]


# ------------------------------------------------------------------------------------------------------------------------------ the arms of the made-up study
def test_arms_equal_hand_values_and_fallback_rows_equal_the_envk_arms(study):
    ctxs, cs, arms, consts = study["ctxs"], study["cs"], study["arms"], study["consts"]
    for name in ("C1", "C2", "C3"):
        ctx, c, a = ctxs[name], cs[name], arms[name]
        for sensor in ("ip", "v3b"):
            i = idx(ctx, "s000", sensor)                                                      # apple: the others are s001 (0.54) and s002 (0.58)
            assert c["rho"][i] == pytest.approx(0.50, rel=1e-12) and c["ratio"][i] == pytest.approx(0.56, rel=1e-12) and c["n_other"][i] == 2 and not c["fallback"][i]
            assert c["arms"]["P_rhoc"][i] == pytest.approx(a["P_env@a"][i] * 0.56, rel=1e-12)
            assert c["arms"]["P_rhoc_d"][i] == pytest.approx(a["P_env_d@a"][i] * 0.56, rel=1e-12)
            assert c["arms"]["PBc075"][i] == pytest.approx(float(M.blend_volumes(a["P_env@a"][i] * 0.56 / S.ML, ctx.carve_m3[i], 0.75)) * S.ML, rel=1e-12)
            j = idx(ctx, "s004", sensor)                                                      # bread: the other is s003 (0.62)
            assert c["ratio"][j] == pytest.approx(0.62, rel=1e-12) and c["n_other"][j] == 1
            k = idx(ctx, "s005", sensor)                                                      # cake: no other item, kappa and kappa_d of the scoring module, marked
            assert c["fallback"][k] and c["n_other"][k] == 0
            assert c["ratio"][k] == consts["kappa"][name]["a"][("cake", sensor)] and c["ratio_d"][k] == consts["kappa_d"][name]["a"][("cake", sensor)]
            assert c["arms"]["P_rhoc"][k] == pytest.approx(a["P_envk@a"][k], rel=1e-12) and c["arms"]["P_rhoc_d"][k] == pytest.approx(a["P_envk_d@a"][k], rel=1e-12)
        assert c["fallback"].sum() == 4 and set(ctx.cat[c["fallback"]].tolist()) == {"cake", "donut"}
        # the ratio of the other items does not depend on the scan's envelope: P_rhoc_d / P_rhoc = P_env_d / P_env on rows with other items
        ok = ~c["fallback"]
        assert np.allclose((c["arms"]["P_rhoc_d"] / c["arms"]["P_rhoc"])[ok], (a["P_env_d@a"] / a["P_env@a"])[ok], rtol=1e-12)


def test_gates_that_need_no_second_run_pass_on_the_clean_study(study):
    ctxs, cs, arms, consts = study["ctxs"], study["cs"], study["arms"], study["consts"]
    assert C.gate_pair(consts, arms)["passed"]
    assert C.gate_fallback(ctxs, cs, arms)["passed"] and all(v["one_object_per_row"] for v in C.gate_fallback(ctxs, cs, arms)["per_context"].values())
    assert C.gate_ratio_indep(ctxs, cs)["passed"]
    g = C.gate_paths(ctxs, study["truth"], study["oracle"], arms, cs)
    assert g["passed"] and g["largest_rel_difference_ratio_path"] < 1e-12 and g["largest_rel_difference_blend_path"] < 1e-12


def test_gates_fail_when_the_claim_they_check_is_false(study):
    ctxs, cs, arms, consts = study["ctxs"], study["cs"], study["arms"], study["consts"]
    assert not C.gate_pair(dict(consts, pairmap=dict(consts["pairmap"], apple="b")), arms)["passed"]
    bad = copy.deepcopy(cs)
    bad["C1"]["fallback"][0] = True                                                           # a fallback flag on a row that has other items
    assert not C.gate_fallback(ctxs, bad, arms)["passed"] and not C.gate_ratio_indep(ctxs, bad)["passed"]
    bad = copy.deepcopy(cs)
    bad["C2"]["ratio"][3] *= 1.01
    assert not C.gate_ratio_indep(ctxs, bad)["passed"]
    bad = copy.deepcopy(cs)
    bad["C1"]["arms"]["P_rhoc"][idx(ctxs["C1"], "s005")] *= 1.001                             # a fallback row that is not P_envk any more
    assert not C.gate_fallback(ctxs, bad, arms)["passed"]
    bad = copy.deepcopy(cs)
    bad["C3"]["arms"]["P_rhoc_d"][2] = float("nan")
    res = {n: {st: dict(present=list(C.NEW_ARMS)) for st in C.SETS} for n in ctxs}
    assert not C.gate_finite(ctxs, bad, res)["passed"] and C.gate_finite(ctxs, cs, res)["passed"]


# ------------------------------------------------------------------------------------------------------------------------------ truth: only the ratios of OTHER items
def test_changing_one_true_volume_moves_none_of_its_own_values_by_hand(study):
    ctxs, oracle, R, r2, arms, consts, truth = study["ctxs"], study["oracle"], study["R"], study["r2"], study["arms"], study["consts"], study["truth"]
    base = study["cs"]
    tr = {k: (v * 3.0 if k[0] == "s000" else v) for k, v in truth.items()}
    cst = S.fold_constants(ctxs, oracle, tr, r2)
    new = C.cat_study(ctxs, cst, tr, oracle, arms, R)
    for name, ctx in ctxs.items():
        for arm in C.NEW_ARMS:
            for sensor in ("ip", "v3b"):
                i = idx(ctx, "s000", sensor)
                assert base[name]["arms"][arm][i].tobytes() == new[name]["arms"][arm][i].tobytes(), (name, arm, sensor)         # its own value: unchanged to the last bit
        for sensor in ("ip", "v3b"):
            i1, i2, ib = idx(ctx, "s001", sensor), idx(ctx, "s002", sensor), idx(ctx, "s003", sensor)
            assert new[name]["rho"][idx(ctx, "s000", sensor)] == pytest.approx(3.0 * base[name]["rho"][idx(ctx, "s000", sensor)], rel=1e-12)
            assert new[name]["ratio"][i1] == pytest.approx((1.5 + 0.58) / 2, rel=1e-12) and new[name]["ratio"][i2] == pytest.approx((1.5 + 0.54) / 2, rel=1e-12)       # the category mates moved
            assert new[name]["arms"]["P_rhoc"][i1] != base[name]["arms"]["P_rhoc"][i1]
            assert new[name]["arms"]["P_rhoc"][ib].tobytes() == base[name]["arms"]["P_rhoc"][ib].tobytes()                                                       # another category with other items: not at all
        other = [i for i in range(len(ctx.keys)) if ctx.cat[i] != "apple" and not base[name]["fallback"][i]]
        assert other and all(base[name]["arms"]["P_rhoc"][i] == new[name]["arms"]["P_rhoc"][i] for i in other)


def test_probe_passes_on_the_clean_arm_and_flags_both_planted_leaks(study):
    g = C.probe_truth_change(study["ctxs"], study["oracle"], study["truth"], study["r2"], study["R"], study["arms"], study["consts"])
    assert g["passed"] and g["own_values_moved"] == 0 and g["rows_moved_outside_mates_and_other_fallback"] == 0
    assert g["mate_rows_total"] > 0 and g["mate_rows_moved"] > 0 and g["scenes_with_mates_but_no_mate_moved"] == []
    assert g["n_scenes"] == 12 and all(v["scenes_flagged"] == 12 for v in g["planted_leaks"].values()) and set(g["planted_leaks"]) == {"own_ratio", "category_median_including_own"}


def test_probe_fails_on_a_leaky_arm(study, monkeypatch):
    orig = C.category_ratio

    def leaky(rho, cat, sensor, obj, fallback, include_own=False):
        return orig(rho, cat, sensor, obj, fallback, include_own=True)                    # the arm counts the item's own ratio

    monkeypatch.setattr(C, "category_ratio", leaky)
    g = C.probe_truth_change(study["ctxs"], study["oracle"], study["truth"], study["r2"], study["R"], study["arms"], study["consts"])
    assert not g["passed"] and g["own_values_moved"] > 0


def test_probe_fails_when_a_row_of_another_category_moves(study, monkeypatch):
    orig = C.category_ratio

    def global_median(rho, cat, sensor, obj, fallback, include_own=False):                # a leak across categories: the median of all other rows of the sensor
        ratio, n_other, fb = orig(rho, cat, sensor, obj, fallback)
        rho = np.asarray(rho, float)
        sensor = np.asarray(sensor).astype(str)
        glob = np.array([np.median(rho[(sensor == sensor[i]) & (np.arange(len(rho)) != i)]) for i in range(len(rho))])
        return np.where(fb, ratio, 0.5 * ratio + 0.5 * glob), n_other, fb

    monkeypatch.setattr(C, "category_ratio", global_median)
    g = C.probe_truth_change(study["ctxs"], study["oracle"], study["truth"], study["r2"], study["R"], study["arms"], study["consts"])
    assert not g["passed"] and g["rows_moved_outside_mates_and_other_fallback"] > 0


# ------------------------------------------------------------------------------------------------------------------------------ scoring, spread, rule
def test_scoring_by_hand_and_the_sets(study):
    ctxs, cs, arms, truth = study["ctxs"], study["cs"], study["arms"], study["truth"]
    ctx = ctxs["C1"]
    true_ml = ctx.true(truth)
    sa = C.scored_arms(arms["C1"], cs["C1"])
    masks = C.set_masks(ctx.cat, ctx.sensor, cs["C1"]["obj"])
    assert int(masks["multi"].sum()) == 20 and int(masks["single"].sum()) == 4 and int(masks["all"].sum()) == 24
    res = C.score_set(ctx.sensor, ctx.cat, true_ml, sa, masks["all"], B_TEST)
    for arm in C.NEW_ARMS + C.REF_ROWS:
        assert arm in res["S"]
        ape = 100.0 * np.abs(sa[arm] - true_ml) / true_ml
        med_ip, med_v3b = float(np.median(ape[ctx.sensor == "ip"])), float(np.median(ape[ctx.sensor == "v3b"]))
        assert res["S"][arm]["median_ip"] == pytest.approx(med_ip, rel=1e-12) and res["S"][arm]["median_v3b"] == pytest.approx(med_v3b, rel=1e-12) and res["S"][arm]["score"] == pytest.approx(max(med_ip, med_v3b), rel=1e-12)
    for arm in C.NEW_ARMS:
        for ref in C.REFS:
            d = res["D"][(arm, ref)]
            assert d[0] == pytest.approx(res["S"][arm]["score"] - res["S"][ref]["score"], rel=1e-12, abs=1e-12) and d[1] <= d[2]
    assert ("P_rho", "P_rho") not in res["D"] and ("P_rhoc", "P_rhoc") not in res["D"] and ("ref:BL", "ref:BL") not in res["D"]
    multi = C.score_set(ctx.sensor, ctx.cat, true_ml, sa, masks["multi"], B_TEST)
    single = C.score_set(ctx.sensor, ctx.cat, true_ml, sa, masks["single"], B_TEST)
    assert multi["S"]["P_rhoc"]["n_ip"] == 10 and single["S"]["P_rhoc"]["n_ip"] == 2 and single["n_rows"] == 4
    # on the single items P_rhoc is P_envk (fallback), so the two lines are the same numbers
    assert single["S"]["P_rhoc"]["median_ip"] == pytest.approx(single["S"]["P_envk"]["median_ip"], rel=1e-12)
    words = {r["word"] for r in C.records_of("single", "C1", single) if r["table"] == "paired:single"}
    assert words == {C.TOO_FEW}
    words = {r["word"] for r in C.records_of("all", "C1", res) if r["table"] == "paired"}
    assert words <= {"better", "worse", "no difference", "n/a"} and "paired" in {r["table"] for r in C.records_of("all", "C1", res)}
    # a word on a set of rows is the word of the scoring module
    d = res["D"][("P_rhoc", "ref:BL")]
    assert [r["word"] for r in C.records_of("all", "C1", res) if (r["table"], r["arm"], r["ref"]) == ("paired", "P_rhoc", "ref:BL")] == [S.word(d[1], d[2])]


def test_spread_by_hand():
    rho = [0.5, 0.6, 0.8, 0.7, 0.9, 0.4]
    cat = ["a", "a", "a", "b", "b", "c"]
    sp = C.spread_stats(rho, cat, ["ip"] * 6)["ip"]
    lr = {c: np.log([r for r, k in zip(rho, cat) if k == c]) for c in "abc"}
    ss = sum(float(np.sum((lr[c] - lr[c].mean()) ** 2)) for c in "ab")
    assert sp["within"] == pytest.approx(math.sqrt(ss / 3.0), rel=1e-12) and sp["within_df"] == 3
    assert sp["n_items"] == 6 and sp["n_categories"] == 3 and sp["n_multi_items"] == 5 and sp["n_multi_categories"] == 2
    assert sp["between_multi"] == pytest.approx(abs(math.log(0.6) - math.log(0.8)) / math.sqrt(2.0), rel=1e-12)
    assert sp["between_all"] == pytest.approx(float(np.std([math.log(0.6), math.log(0.8), math.log(0.4)], ddof=1)), rel=1e-12)
    assert sp["per"]["a"] == dict(n=3, median=0.6, min=0.5, max=0.8) and sp["per"]["c"]["n"] == 1
    assert math.isnan(C.spread_stats(rho, cat, ["ip"] * 6)["v3b"]["within"])


def fake_results(c1, c2):
    """results[context]['all'] with the numbers of a hand-made case: (score of P_rhoc, plane closing, difference to the blend) per context."""
    out = {}
    for ctx, (sc, plane, d_bl) in (("C1", c1), ("C2", c2), ("C3", (4.0, 5.0, (0.0, -1.0, 1.0)))):
        Sx = {"ref:plane": dict(score=plane), "P_rhoc": dict(score=sc, score_lo=sc - 1, score_hi=sc + 1), "P_rhoc_d": dict(score=sc - 0.5), "PBc075": dict(score=sc + 0.5)}
        D = {("P_rhoc", "ref:BL"): d_bl, ("P_rhoc_d", "ref:BL"): (1.0, 0.5, 2.0), ("PBc075", "ref:BL"): (-0.5, -2.0, -0.1), ("P_rhoc", "P_rho"): (-2.0, -3.0, -1.0)}
        out[ctx] = {"all": dict(S=Sx, D=D)}
    return out


def test_rule_booleans_and_expectation_lines_by_hand():
    res = fake_results((6.0, 7.0, (-1.0, -3.0, 2.0)), (7.5, 7.0, (0.5, 0.2, 3.0)))
    rb = C.rule_booleans(res)
    assert rb["P_rhoc|C1"] == dict(score_at_most_plane=True, difference_to_blend_not_worse=True, holds=True)
    assert rb["P_rhoc|C2"] == dict(score_at_most_plane=False, difference_to_blend_not_worse=False, holds=False)            # the interval is entirely above 0: worse
    assert rb["P_rhoc_d|C1"] == dict(score_at_most_plane=True, difference_to_blend_not_worse=False, holds=False)
    assert rb["PBc075|C1"] == dict(score_at_most_plane=True, difference_to_blend_not_worse=True, holds=True) and rb["PBc075|C2"]["score_at_most_plane"] is False
    assert rb["P_rhoc|proposed"] is False
    both = C.rule_booleans(fake_results((6.0, 7.0, (-1.0, -3.0, 2.0)), (6.5, 7.0, (-0.5, -2.0, 1.0))))
    assert both["P_rhoc|proposed"] is True
    equal = C.rule_booleans(fake_results((7.0, 7.0, (0.0, -1.0, 1.0)), (7.0, 7.0, (0.0, -1.0, 1.0))))
    assert equal["P_rhoc|C1"]["score_at_most_plane"] is True                                                             # at most: equal counts
    ex = C.expectation_lines(res)
    assert ex["score_band|C1"]["inside"] == "inside" and ex["score_band|C3"] == dict(band=[3.0, 5.0], score=4.0, inside="inside")
    assert C.expectation_lines(fake_results((7.5, 7.0, (0.0, -1.0, 1.0)), (6.0, 7.0, (0.0, -1.0, 1.0))))["score_band|C1"]["inside"] == "outside"
    assert ex["better_than_P_rho|C1"]["word"] == "better" and ex["better_than_P_rho|C1"]["inside"] == "inside" and ex["better_than_P_rho|C1"]["point_lower"] is True
    assert ex["no_difference_to_blend|C1"]["word"] == "no difference" and ex["no_difference_to_blend|C1"]["inside"] == "inside"
    assert ex["no_difference_to_blend|C2"]["word"] == "worse" and ex["no_difference_to_blend|C2"]["inside"] == "outside"


# ------------------------------------------------------------------------------------------------------------------------------ the check against the committed scoring
def test_check_against_the_committed_scoring_passes_and_catches_a_changed_number(study, committed):
    ctxs, cs, arms, truth = study["ctxs"], study["cs"], study["arms"], study["truth"]
    results = C.score_all(ctxs, arms, cs, truth, B_TEST)
    rows = S.read_csv_rows(committed / "committed" / "cells.csv")
    g = C.check_committed(results, rows)
    assert g["passed"] and g["n_values_compared"] > 400 and g["largest_abs_difference"] <= 1e-9 and g["n_mismatching"] == 0 and g["n_not_found"] == 0
    # a changed committed number, a missing committed row and a changed word are all caught
    changed = copy.deepcopy(rows)
    k = next(i for i, r in enumerate(changed) if (r["table"], r["context"], r["arm"], r["statistic"]) == ("score", "C2", "P_envk", "score_pct"))
    changed[k]["value"] = repr(float(changed[k]["value"]) + 0.01)
    assert not C.check_committed(results, changed)["passed"]
    assert not C.check_committed(results, [r for i, r in enumerate(changed) if i != k and not (r["table"] == "paired" and r["arm"] == "ref:plane")])["passed"]
    word = copy.deepcopy(rows)
    k = next(i for i, r in enumerate(word) if (r["table"], r["context"], r["arm"], r["ref"]) == ("paired", "C1", "P_env@a", "ref:BL"))
    word[k]["word"] = "worse" if word[k]["word"] != "worse" else "better"
    assert not C.check_committed(results, word)["passed"]


def test_inputs_gate_compares_the_files_with_the_committed_inputs(study, committed):
    hashes = S.load_cells(committed / "cells")[1]
    assert C.gate_inputs(committed / "rows.csv", committed / "r2a.csv", hashes, committed / "committed")["passed"]
    g = C.gate_inputs(committed / "rows.csv", committed / "r2a.csv", hashes[:-1], committed / "committed")
    assert not g["passed"] and g["same"]["cell_files_digest"] is False and g["same"]["rows_file"] is True


# ------------------------------------------------------------------------------------------------------------------------------ files of a complete run, a stop, a second run
def run_args(committed, out):
    return (str(committed / "cells"), str(committed / "rows.csv"), str(committed / "r2a.csv"), str(committed / "committed"), str(out))


def test_complete_run_writes_the_four_files_every_gate_passes_and_a_second_run_is_byte_identical(study, committed, tmp_path):
    assert C.run_all(*run_args(committed, tmp_path / "o1"), B=B_TEST) == 0
    assert C.run_all(*run_args(committed, tmp_path / "o2"), B=B_TEST) == 0
    for f in ("items_cat.csv", "cells_cat.csv", "tables_cat.md", "gates_cat.json"):
        assert (tmp_path / "o1" / f).exists() and (tmp_path / "o1" / f).stat().st_size > 0, f
    g5 = C.gate_g5(tmp_path / "o1", tmp_path / "o2")
    assert g5["passed"] and all(g5["files"].values())
    gates = json.loads((tmp_path / "o1" / "gates_cat.json").read_text())
    for name in ("G1", "code_state", "cells", "blend_form", "inputs", "pair", "finite", "fallback", "ratio_indep", "paths", "check_committed", "leak"):
        assert gates[name]["passed"] is True, name
    assert gates["all_pass"] is True and set(gates["rule"]) >= {"P_rhoc|C1", "P_rhoc|C2", "P_rhoc_d|C1", "PBc075|C2", "P_rhoc|proposed"} and "score_band|C1" in gates["expectation"]
    assert gates["inputs_record"]["B"] == B_TEST and len(gates["inputs_record"]["cell_files_digest_sha256"]) == 64
    assert C.main(["g5", "--a", str(tmp_path / "o1"), "--b", str(tmp_path / "o2")]) == 0
    assert json.loads((tmp_path / "o1" / "gates_cat.json").read_text())["G5"]["passed"] is True
    (tmp_path / "o2" / "cells_cat.csv").write_text((tmp_path / "o2" / "cells_cat.csv").read_text() + " ")
    assert not C.gate_g5(tmp_path / "o1", tmp_path / "o2")["passed"]
    # items_cat.csv: one row per context, cell and new arm, with the ratio used, the number of other items and the fallback flag
    items = S.read_csv_rows(tmp_path / "o1" / "items_cat.csv")
    assert len(items) == 3 * 24 * 3 and list(items[0]) == list(C.ITEM_FIELDS_CAT) and {r["arm"] for r in items} == set(C.NEW_ARMS) and {r["pair"] for r in items} == {"a"}
    fb = [r for r in items if r["fallback"] == "True"]
    assert len(fb) == 3 * 4 * 3 and {r["category"] for r in fb} == {"cake", "donut"} and all(r["n_other_items"] == "0" for r in fb)
    r = next(x for x in items if x["arm"] == "P_rhoc_d" and x["scene"] == "s005" and x["context"] == "C1" and x["sensor"] == "ip")
    assert float(r["ratio_used"]) == study["consts"]["kappa_d"]["C1"]["a"][("cake", "ip")]
    r = next(x for x in items if x["arm"] == "P_rhoc" and x["scene"] == "s000" and x["context"] == "C1" and x["sensor"] == "ip")
    assert float(r["ratio_used"]) == pytest.approx(0.56, rel=1e-12) and r["n_other_items"] == "2" and float(r["true_vol_ml"]) == study["truth"][("s000", "ip", "gt", "B")]
    # tables_cat.md: the first line, every section, rectangular tables, and the numbers of the long form
    md = (tmp_path / "o1" / "tables_cat.md").read_text()
    assert md.splitlines()[0] == C.LEAD == "arm defined after the look at stage 3's tables (note A3.6); development figures, cross-validated by object"
    for head in ("### How to read the tables", "### TC0 ", "### TA1 ", "### TA2 ", "### TA3 ", "### TB1 ", "### TB3 ", "### TC1 ", "### TC3 ", "### TD ", "### TE ", "### TF "):
        assert head in md, head
    assert C.TOO_FEW in md and ("inside" in md or "outside" in md)
    assert "all 12 items in 6 categories" in md and "the 10 items of the 4 categories with at least two items" in md and "the 2 items of the 2 single-item categories" in md
    block = []
    for ln in md.splitlines() + [""]:
        if ln.startswith("|"):
            block.append(ln)
        elif block:
            assert len({b.count("|") for b in block}) == 1, block[0][:80]
            block = []
    long = S.read_csv_rows(tmp_path / "o1" / "cells_cat.csv")
    sc = [r for r in long if (r["table"], r["context"], r["arm"], r["statistic"]) == ("score", "C1", "P_rhoc", "score_pct")]
    results = C.score_all(study["ctxs"], study["arms"], study["cs"], study["truth"], B_TEST)
    s = results["C1"]["all"]["S"]["P_rhoc"]
    assert len(sc) == 1 and float(sc[0]["value"]) == s["score"] and (float(sc[0]["lo"]), float(sc[0]["hi"])) == (s["score_lo"], s["score_hi"]) and X.fci(s["score"], s["score_lo"], s["score_hi"]) in md
    assert {r["table"] for r in long} >= {"score", "score:multi", "score:single", "paired", "paired:multi", "paired:single", "spread", "spread_cat", "rule", "expect", "fallback", "ratio_used"}
    assert all(r["word"] == C.TOO_FEW for r in long if r["table"] == "paired:single")
    assert [r["value"] for r in long if (r["table"], r["arm"], r["statistic"]) == ("rule", "P_rhoc", "holds_in_C1_and_C2")] == [str(json.loads((tmp_path / "o1" / "gates_cat.json").read_text())["rule"]["P_rhoc|proposed"])]


def test_run_stops_when_the_leak_probe_fails_and_writes_no_table(study, committed, tmp_path, monkeypatch):
    orig = C.category_ratio

    def leaky(rho, cat, sensor, obj, fallback, include_own=False):
        return orig(rho, cat, sensor, obj, fallback, include_own=True)

    monkeypatch.setattr(C, "category_ratio", leaky)
    assert C.run_all(*run_args(committed, tmp_path / "o"), B=B_TEST) == 2
    gates = json.loads((tmp_path / "o" / "gates_cat.json").read_text())
    assert gates["all_pass"] is False and "leak" in gates["stopped"] and not (tmp_path / "o" / "tables_cat.md").exists() and not (tmp_path / "o" / "items_cat.csv").exists()


def test_run_stops_when_an_input_differs_from_the_committed_scoring(study, committed, tmp_path):
    rows = copy.deepcopy(study["rows"])
    rows[0]["hidden_ml"] = "2.0"                                                              # a byte of the rows file changes; no number the gates of the scoring look at
    other = tmp_path / "other"
    other.mkdir()
    write_study(other, study["cells"], rows, study["r2a_rows"])
    rc = C.run_all(str(other / "cells"), str(other / "rows.csv"), str(other / "r2a.csv"), str(committed / "committed"), str(tmp_path / "out"), B=B_TEST)
    gates = json.loads((tmp_path / "out" / "gates_cat.json").read_text())
    assert rc == 2 and gates["inputs"]["same"]["rows_file"] is False and "inputs" in gates["stopped"] and not (tmp_path / "out" / "tables_cat.md").exists()
    cells = copy.deepcopy(study["cells"])
    cells[sorted(cells)[5]]["identity"]["ok"] = False
    bad = tmp_path / "bad"
    bad.mkdir()
    write_study(bad, cells, study["rows"], study["r2a_rows"])
    assert C.run_all(str(bad / "cells"), str(bad / "rows.csv"), str(bad / "r2a.csv"), str(committed / "committed"), str(tmp_path / "out2"), B=B_TEST) == 2
    assert json.loads((tmp_path / "out2" / "gates_cat.json").read_text())["stopped"].startswith("G1")


def test_the_module_does_not_edit_or_copy_the_scoring_code():
    """The scoring module, the core and stage 1's scorer are the ones imported (no copy of their functions here)."""
    assert C.S is S and C.M is M and C.X is S.X
    src = open(C.__file__).read()
    for fn in ("def fold_constants", "def compose", "def score_context", "def blend_volumes", "def rho_true", "class Scorer", "def kappa_table"):
        assert fn not in src, fn
