"""eval.size_policy_study (docs/SIZE_POLICY.md 0.6-0.8): LOFO leakage rule, scores, selection rule, paired cluster bootstrap, success condition, guards, failure, HOLD scoring.  Synthetic rows."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import size_policy as SP  # noqa: E402
from eval import size_policy_study as SS  # noqa: E402

A_FAMS = [f"a{i}" for i in range(6)]
H_FAMS = [f"h{i}" for i in range(3)]
B_FAMS = [f"b{i}" for i in range(6)]


def synth(effect="size", seed=0, n_scenes_a=70, n_scenes_b=60, shares=(0.40, 0.45, 0.15), p_gate_off=0.2):
    """Items of sets A (non-HOLD and HOLD families) and B in their captures.  Three size groups: small (3-15 mL), medium (22-38 mL), large (60-200 mL) with the given shares.
    effect = 'size': carving over-estimates small items by 60 % and medium items by 25 %, large items exactly; plane closing is exact for small and medium items and 8 % low for large ones;
    'none': both estimators exact; 'bias': both over-estimate by 15 %.  Stock = carve, but plane closing on the 20 % of the scenes whose gate is off.  Noise 2 %."""
    rng = np.random.default_rng(seed)
    rows = []
    caps = {"A": [("T0", "ip"), ("T2", "ip"), ("T2", "v3b")], "B": [("T0", "ip"), ("T2", "ip"), ("T0", "v3b"), ("T2", "v3b")]}
    sc = 0
    for st, nsc, fams in (("A", n_scenes_a, A_FAMS + H_FAMS), ("B", n_scenes_b, B_FAMS)):
        for _ in range(nsc):
            scene = f"s{sc:05d}"
            sc += 1
            gate_off = rng.random() < p_gate_off
            items = []
            for iid in range(1, int(rng.integers(2, 5)) + 1):
                g = int(rng.choice(3, p=list(shares)))
                vt = float([rng.uniform(3, 15), rng.uniform(22, 38), rng.uniform(60, 200)][g])
                items.append((iid, str(rng.choice(fams)), vt, g))
            for cap, sen in caps[st]:
                for iid, fam, vt, g in items:
                    if effect == "size":
                        vc, vp = vt * (1.6, 1.25, 1.0)[g], vt * (1.0, 1.0, 0.92)[g]
                    elif effect == "bias":
                        vc, vp = vt * 1.15, vt * 1.15
                    else:
                        vc, vp = vt, vt
                    vc *= float(np.exp(rng.normal(0, 0.02)))
                    vp *= float(np.exp(rng.normal(0, 0.02)))
                    rows.append({"set": st, "capture": cap, "sensor": sen, "celltag": f"{st}_{cap}_{sen}", "scene": scene, "item_id": iid, "family": fam, "hold": int(st == "A" and fam in H_FAMS),
                                 "scored": True, "true_vol_ml": vt, "geom_vol_ml": vp if gate_off else vc, "dual_v_carve": vc, "dual_v_plane": vp, "height_med_mm": (3.0, 6.0, 20.0)[g]})
    return pd.DataFrame(rows)


def validation(effect="size", seed=1, n=60):
    """Validation-like rows: mostly large items, T2 / ip."""
    d = synth(effect, seed, n_scenes_a=n, n_scenes_b=1, shares=(0.05, 0.10, 0.85))
    d = d[(d["set"] == "A") & (d["capture"] == "T2") & (d["sensor"] == "ip")].copy()
    d["set"] = "C"
    d["hold"] = 0
    return d.reset_index(drop=True)


REAL = pd.DataFrame({"vs": [98.8, 258.0, 248.7, 90.0], "vc": [98.8, 258.0, 248.7, 90.0], "vp": [95.3, 247.7, 221.3, 80.2], "hmed": [20.0] * 4, "truth_ml": [90.5, 252.0, 252.0, 90.5]})


def split(df):
    df = SS.usable(df)
    r = SS.role_of(df)
    return df[r == "FIT"].reset_index(drop=True), df[r == "HOLD"].reset_index(drop=True)


def test_roles_and_population():
    d = synth(n_scenes_a=10, n_scenes_b=5)
    d.loc[0, "scored"] = False
    d.loc[1, "geom_vol_ml"] = np.nan
    u = SS.usable(d)
    assert len(u) == len(d) - 2
    d["n_gt"] = 1
    d.loc[2, "n_gt"] = 2                                                                        # an item that owns two GT items is not a scored item
    d.loc[3, "n_gt"] = np.nan
    assert len(SS.usable(d)) == len(d) - 4
    r = SS.role_of(u)
    assert set(u[r == "HOLD"]["family"]) <= set(H_FAMS) and set(u[r == "HOLD"]["set"]) == {"A"}
    assert (u[r == "FIT"]["hold"] == 0).all() and set(u[r == "FIT"]["set"]) == {"A", "B"}
    assert set(SS.role_of(pd.DataFrame({"set": ["C", "D"], "hold": [0, 0]}))) == {"CHECK"}


def test_lofo_never_trains_on_the_left_out_family_or_its_scenes():
    fit, hold = split(synth())
    assert len(hold) > 0 and not set(hold["family"]) & set(fit["family"])                      # HOLD families never enter the FIT rows
    rec = []
    outs = SS.lofo_outputs(fit, ("P0", "P3"), record=rec)
    assert {f for f, _, _ in rec} == set(fit["family"]) and all(np.isfinite(v).all() for v in outs.values())
    scene_fams = fit.groupby("scene")["family"].agg(set)
    for fam, n_train, n_test in rec:
        te = fit["family"] == fam
        banned = set(fit[te]["scene"])
        expect = int((~te & ~fit["scene"].isin(banned)).sum())
        assert n_train == expect and n_test == int(te.sum())
        assert n_train < int((~te).sum()) or not any(len(scene_fams[s]) > 1 for s in banned)      # mixed scenes were removed from the training side
    assert np.allclose(outs["P0"], SP.floor(fit["geom_vol_ml"].to_numpy(float)))                # P0 is the stock volume, no fit


def test_selection_rule_within_half_a_point_fewest_parameters_then_list_order():
    assert SS.select({"P0": 10.0, "P1": 9.8, "P2": 9.7, "P3": 9.4, "P4": 9.5, "P5": 9.45, "P6": 9.9}) == "P1"      # within 0.5 of 9.4: P0 10.0 no, P1 9.8 yes (0 params)
    assert SS.select({"P0": 12.0, "P1": 12.0, "P2": 9.7, "P3": 9.4, "P4": 9.5, "P5": 9.45, "P6": 9.9}) == "P2"      # P2, P3, P4, P5, P6 near: fewest = 1 parameter, earlier in the list = P2
    assert SS.select({"P0": 12.0, "P1": 12.0, "P2": 12.0, "P3": 9.4, "P4": 9.0, "P5": 9.45, "P6": 9.9}) == "P3"      # P3 (9.4) and P5 within 0.5 of 9.0, P4 too: 1 parameter beats 2, P3 before P5
    assert SS.select({"P0": 9.4, "P3": 9.0}) == "P0"


def test_bootstrap_is_seeded_paired_and_correct_in_the_trivial_cases():
    labels = [f"c{i % 12}" for i in range(120)]
    d1, d2 = SS.Draws(labels, 300, 5), SS.Draws(labels, 300, 5)
    assert np.array_equal(d1.picks, d2.picks) and not np.array_equal(d1.picks, SS.Draws(labels, 300, 6).picks)
    idx = d1.index(labels)
    err = np.random.default_rng(0).uniform(5, 30, 120)
    same = SS.paired_median_diff(err, err, idx, d1)
    assert same["diff"] == 0 and same["lo"] == 0 and same["hi"] == 0
    better = SS.paired_median_diff(err - 5.0, err, idx, d1)
    assert better["diff"] == pytest.approx(-5.0) and better["hi"] < 0 and better["lo"] < better["diff"] < better["hi"] + 1e-9
    m = d1.medians(err, idx)
    assert np.isfinite(m).all() and abs(np.median(m) - np.median(err)) < 3.0


def test_planted_size_effect_p1_fails_the_big_item_guard_and_a_size_rule_is_selected():
    fit, hold = split(synth("size"))
    outs = SS.lofo_outputs(fit)
    rec = SS.run_selection(fit, outs, validation("size"), REAL, B=200)
    sc = rec["scores"]
    assert sc["P3"] < sc["P0"] - 10 and sc["P3"] < sc["P2"] - 5                                    # a size rule removes the planted over-estimate; the global bias cannot fix three regimes
    first = rec["examined"][0]
    assert first["policy"] == "P1" and first["beats_P0"] and not first["guards"]["big"] and not first["guards"]["real"] and not first["guards_ok"] and not first["accepted"]   # always plane harms the large items
    last = rec["examined"][-1]
    assert rec["result"] == "P3" and rec["result"] == last["policy"] and last["guards_ok"] and last["accepted"] and last["vs_P0"]["hi"] < 0 and last["bb_beats_P2"]     # P3 before P5: same parameters count, earlier in the list
    assert rec["reason"] is None and rec["hold_policy"] == "P3" and rec["hold_label"] == "selected" and rec["reading"] == "R2"
    one = SS.hold_scoring(fit, hold, rec["result"], B=200)
    t = one["tables"]["T2/ip"]
    assert t["median_ape"][rec["result"]] < t["median_ape"]["P0"] - 10 and t["family_vs_P0"]["hi"] < 0 and t["scene_vs_P2"]["hi"] < 0
    assert set(one["tables"]) == {"T0/ip", "T2/ip", "T2/v3b"}                                       # the tables of set A


def test_no_effect_keeps_the_stock_gate_and_a_pure_bias_is_the_baseline_not_a_size_rule():
    fit, _ = split(synth("none"))
    rec = SS.run_selection(fit, SS.lofo_outputs(fit), validation("none"), REAL, B=100)
    assert rec["result"] is None and "stock gate stays" in rec["reason"] and [c["policy"] for c in rec["examined"]] == ["P0"]
    assert rec["hold_label"] == "not selected" and rec["hold_policy"] in SS.SUCCESS_ELIGIBLE
    fit, _ = split(synth("bias"))
    real_bias = REAL.assign(vs=REAL["truth_ml"] * 1.15, vc=REAL["truth_ml"] * 1.15, vp=REAL["truth_ml"] * 1.15)         # real cells that over-estimate by the same 15 %
    rec = SS.run_selection(fit, SS.lofo_outputs(fit), validation("bias"), real_bias, B=100)
    assert rec["result"] is None and rec["scores"]["P2"] < rec["scores"]["P0"] - 5                  # the global bias removes the planted bias ...
    assert "returned P2 and it passes every guard" in rec["reason"]                                 # ... it passes every guard, so it is the finding, a size rule is not needed, the stock gate stays
    rec = SS.run_selection(fit, SS.lofo_outputs(fit), validation("bias"), REAL, B=100)             # accurate real cells: the global bias breaks guard 3, P2 is removed (reading R2), nothing else qualifies
    assert rec["result"] is None and rec["examined"][0]["policy"] == "P2" and not rec["examined"][0]["guards"]["real"] and "selected, guard failed" in rec["examined"][0]["outcome"]
    assert SS.decide(rec["context"], False)["examined"][-1]["policy"] == "P2" and "reading R1" in SS.decide(rec["context"], False)["reason"]


def test_guards_individually():
    fit, _ = split(synth("size"))
    outs = SS.lofo_outputs(fit, ("P0", "P1", "P3"))
    assert SS.guard_big(fit, outs, "P3")["ok"] and not SS.guard_big(fit, outs, "P1")["ok"]
    assert SS.guard_signed(fit, outs, "P3")["ok"] and not SS.guard_signed(fit, outs, "P0")["ok"]   # the stock over-estimate (+40 % on half the items) breaks the +-5 % signed-median guard
    params = SS.fit_params(fit, ("P0", "P1", "P3"))
    val = validation("size")
    assert SS.guard_validation(val, params, "P3")["ok"] and not SS.guard_validation(val, params, "P1")["ok"]
    assert SS.guard_real(REAL, params, "P3")["ok"] and not SS.guard_real(REAL, params, "P1")["ok"]
    rec = SS.run_selection(fit, SS.lofo_outputs(fit), val, None, B=100)
    assert rec["result"] is None and all(not c["guards"]["real"] for c in rec["examined"] if c["policy"] != "P0")      # without the real cells guard 3 cannot pass


def test_best_eligible_and_empty_tables():
    assert SS.best_eligible({"P0": 1.0, "P1": 5.0, "P2": 2.0, "P3": 4.0, "P4": 4.0, "P5": 6.0, "P6": 4.5}) == "P3"
    fit, _ = split(synth("size"))
    with pytest.raises(ValueError):
        SS.scores(fit[fit["sensor"] == "ip"], {"P0": fit[fit["sensor"] == "ip"]["geom_vol_ml"].to_numpy(float)})


# ------------------------------------------------------------------ amendments A1 (bands), A2 (failure clause, band-balanced error, guards of every policy), A4 (readings R1 / R2)
def toy_fit(n=300, seed=0):
    """Rows of the two T2 tables with volumes spread over all five size bands and ten families."""
    rng = np.random.default_rng(seed)
    rows = []
    for cap, sen in (("T2", "ip"), ("T2", "v3b")):
        vt = np.exp(rng.uniform(np.log(3), np.log(250), n))
        fam = rng.integers(0, 10, n)
        for i in range(n):
            rows.append({"capture": cap, "sensor": sen, "true_vol_ml": float(vt[i]), "family": f"f{fam[i]}", "scene": f"s{i}"})
    return pd.DataFrame(rows)


def test_size_bands_are_closed_on_the_left():
    v = np.array([0.5, 9.99, 10.0, 19.99, 20.0, 39.9, 40.0, 79.99, 80.0, 1000.0])
    assert list(SS.band_index(v)) == [0, 0, 1, 1, 2, 2, 3, 3, 4, 4]
    assert SS.BAND_LABELS == ("<10", "10-20", "20-40", "40-80", ">=80") and SS.N_BANDS == 5


def test_band_balanced_point_is_the_unweighted_mean_of_the_band_medians():
    vt = np.array([5, 6, 7, 12, 15, 25, 30, 33, 50, 60, 70, 90, 100], float)
    err = np.array([1, 2, 3, 10, 20, 4, 4, 100, 8, 9, 50, 7, 7], float)
    bb, meds, n = SS.band_balanced_point(err, vt)
    assert list(n) == [3, 2, 3, 3, 2] and list(meds) == [2, 15, 4, 9, 7] and bb == pytest.approx((2 + 15 + 4 + 9 + 7) / 5)      # the heavy tail of band 20-40 does not move its median
    keep = vt < 80
    bb2, meds2, n2 = SS.band_balanced_point(err[keep], vt[keep])
    assert np.isnan(meds2[4]) and n2[4] == 0 and bb2 == pytest.approx((2 + 15 + 4 + 9) / 4)                                          # an empty band is left out of the mean


def test_band_balanced_table_pairs_the_policies_and_takes_the_worse_sensor_model():
    fit = toy_fit()
    vt = fit["true_vol_ml"].to_numpy(float)
    e0 = np.random.default_rng(1).uniform(10, 40, len(fit))
    outs = {"P0": vt * (1 + e0 / 100), "P2": vt * (1 + (e0 - 2) / 100), "P3": vt * (1 + (e0 - 5) / 100)}                            # APE 2 and 5 points below P0 in every row
    t = SS.band_balanced_table(fit, outs, SS.Draws(fit["family"], 200, 3), "family")
    d = t["diff"]["P3"]["P2"]
    for key in ("T2/ip", "T2/v3b", "worse"):
        assert d[key]["diff"] == pytest.approx(-3.0) and d[key]["lo"] == pytest.approx(-3.0) and d[key]["hi"] == pytest.approx(-3.0)   # a constant shift is a constant in every replicate
    assert t["diff"]["P0"]["P0"]["worse"] == {"diff": 0.0, "lo": 0.0, "hi": 0.0}
    cell = t["tables"]["P0"]["T2/ip"]
    assert sum(cell["n"]) == int(table_n(fit, "T2", "ip")) and len(cell["bands"]) == 5 and cell["lo"] <= cell["bb"] <= cell["hi"]
    assert t["empty_band_replicates"] == {"T2/ip": 0, "T2/v3b": 0}
    assert t["worse"]["P0"]["bb"] == pytest.approx(max(t["tables"]["P0"][k]["bb"] for k in ("T2/ip", "T2/v3b")))


def table_n(fit, cap, sen):
    return SS.table_mask(fit, cap, sen).sum()


def fake_ctx(scores, guards_fail=(), beats_P0=("P3",), bb_beats_P2=("P3",)):
    """A hand-built selection context with the numbers `decide` reads: scores, the guards that fail (policy, guard), which policies beat P0 on the selection score, which beat P2 on the band-balanced error."""
    def ci(good):
        return {"diff": -3.0 if good else 0.5, "lo": -5.0 if good else -2.0, "hi": -1.0 if good else 3.0}
    guards = {}
    for p in SP.POLICIES:
        g = {k: {"ok": (p, k) not in guards_fail} for k in SS.GUARDS}
        g["ok"] = all(g[k]["ok"] for k in SS.GUARDS)
        guards[p] = g
    return {"scores": scores, "guards": guards,
            "score_diff": {"family": {p: {"P0": ci(p in beats_P0), "P2": ci(False)} for p in SP.POLICIES}},
            "bb": {"diff": {p: {"P2": {"T2/ip": ci(p in bb_beats_P2), "T2/v3b": ci(p in bb_beats_P2), "worse": ci(p in bb_beats_P2)}} for p in SP.POLICIES}}}


SC = {"P0": 30.0, "P1": 20.0, "P2": 20.0, "P3": 10.0, "P4": 10.2, "P5": 25.0, "P6": 11.0}


def test_decide_a_size_rule_is_accepted_on_beating_p0_and_beating_p2_on_the_band_balanced_error():
    rec = SS.decide(fake_ctx(SC))
    c = rec["examined"][0]
    assert rec["result"] == "P3" and c["policy"] == "P3" and c["accepted"] and c["beats_P0"] and c["bb_beats_P2"] and c["success_condition"] and rec["reason"] is None
    assert rec["hold_policy"] == "P3" and rec["hold_label"] == "selected"


def test_decide_p2_failing_a_guard_that_the_candidate_passes_replaces_the_band_balanced_win():
    rec = SS.decide(fake_ctx(SC, guards_fail={("P2", "big")}, bb_beats_P2=()))
    c = rec["examined"][0]
    assert rec["result"] == "P3" and not c["bb_beats_P2"] and c["p2_fails_guard_passed_by_candidate"] == ["big"] and c["accepted"]
    rec = SS.decide(fake_ctx(SC, guards_fail={("P2", "big"), ("P3", "big")}, bb_beats_P2=()))                                      # P3 fails the same guard: the clause (b) does not hold for it, and its own guard fails
    assert rec["examined"][0]["policy"] == "P3" and not rec["examined"][0]["accepted"] and "guard failed: big" in rec["examined"][0]["outcome"]


def test_decide_neither_condition_b_branch_means_no_size_rule_and_the_stock_gate_stays():
    rec = SS.decide(fake_ctx(SC, bb_beats_P2=()))                                                                                  # P2 passes every guard and nothing beats it on the band-balanced error
    assert rec["result"] is None
    assert [c["policy"] for c in rec["examined"]] == ["P3", "P4", "P6", "P1", "P2"]                                                # each size rule examined in the order of the selection rule, then P2 ends it
    assert all(not c["accepted"] for c in rec["examined"][:-1]) and "returned P2 and it passes every guard" in rec["reason"]
    assert rec["hold_policy"] == "P3" and rec["hold_label"] == "not selected"                                                      # the best-scoring size rule is HOLD-scored, labelled


def test_decide_a_size_rule_that_does_not_beat_p0_is_not_accepted_and_the_next_candidate_is_examined():
    rec = SS.decide(fake_ctx(SC, beats_P0=("P4",), bb_beats_P2=("P4",)))
    assert rec["examined"][0]["policy"] == "P3" and not rec["examined"][0]["beats_P0"] and "does not beat P0" in rec["examined"][0]["outcome"]
    assert rec["result"] == "P4"
    rec = SS.decide(fake_ctx(SC, guards_fail={("P3", "validation")}, beats_P0=("P3", "P4"), bb_beats_P2=("P3", "P4")))
    assert rec["examined"][0]["policy"] == "P3" and not rec["examined"][0]["accepted"] and rec["result"] == "P4"                    # a guard failure moves on to the next candidate


def test_decide_p0_selected_ends_the_procedure():
    rec = SS.decide(fake_ctx({**SC, "P0": 9.9}))
    assert rec["result"] is None and [c["policy"] for c in rec["examined"]] == ["P0"] and "selection returned P0" in rec["reason"]


def test_decide_readings_r1_and_r2_differ_exactly_when_p2_is_selected_and_breaks_a_guard():
    sc = {**SC, "P2": 10.0}                                                                                                        # P2 and P3 within half a point: P2 (earlier in the list, one parameter) is selected
    ctx = fake_ctx(sc, guards_fail={("P2", "big")}, bb_beats_P2=("P3",))
    r2, r1 = SS.decide(ctx, True), SS.decide(ctx, False)
    assert r2["examined"][0]["policy"] == "P2" and "selected, guard failed: big" in r2["examined"][0]["outcome"] and r2["result"] == "P3"
    assert r1["result"] is None and r1["examined"][0]["policy"] == "P2" and "reading R1" in r1["reason"]
    ctx = fake_ctx(sc, bb_beats_P2=("P3",))                                                                                        # P2 passes every guard: both readings end with the stock gate
    assert SS.decide(ctx, True)["result"] is None and SS.decide(ctx, False)["result"] is None


def test_guards_are_evaluated_for_every_policy_and_the_context_holds_all_numbers():
    fit, _ = split(synth("size"))
    outs = SS.lofo_outputs(fit)
    ctx = SS.selection_context(fit, outs, validation("size"), REAL, B=100)
    assert set(ctx["guards"]) == set(SP.POLICIES) and all("ok" in g and set(SS.GUARDS) <= set(g) for g in ctx["guards"].values())
    assert ctx["guards"]["P0"]["big"]["tables"]["T2/ip"]["diff"] == 0.0 and not ctx["guards"]["P1"]["ok"]
    assert set(ctx["bb"]["tables"]) == set(SP.POLICIES) and set(ctx["score_ci"]) == {"family", "scene"}
    assert ctx["score_diff"]["family"]["P3"]["P0"]["hi"] < 0 and ctx["score_diff"]["scene"]["P3"]["P0"]["hi"] < 0
    assert ctx["score_diff"]["family"]["P0"]["P0"] == {"diff": 0.0, "lo": 0.0, "hi": 0.0}
    for k in ("family", "scene"):
        for p in SP.POLICIES:
            ci = ctx["score_ci"][k][p]
            assert ci["lo"] <= ci["score"] <= ci["hi"] or abs(ci["score"] - ci["lo"]) < 3 or abs(ci["score"] - ci["hi"]) < 3          # the interval brackets the point value up to bootstrap skew
    assert ctx["scores"]["P3"] == pytest.approx(ctx["score_ci"]["family"]["P3"]["score"])


def test_table_boot_score_is_the_larger_table_median_in_every_replicate():
    fit, _ = split(synth("size"))
    outs = SS.lofo_outputs(fit, ("P0", "P3"))
    draws = SS.Draws(fit["family"], 50, 7)
    tb = SS.TableBoot(fit, outs, draws, "family", policies=["P0", "P3"])
    for b in range(0, 50, 7):
        assert tb.score_rep("P0")[b] == max(tb.rep[("P0", "T2", "ip")][b], tb.rep[("P0", "T2", "v3b")][b])
    d = SS.paired_score_diff(fit, outs, "P3", "P0", draws, "family")
    assert d == tb.score_diff("P3", "P0") and d["diff"] == pytest.approx(tb.score("P3") - tb.score("P0"))


def test_small_dominated_rows_p2_repairs_the_median_but_breaks_a_guard_and_the_readings_differ():
    """The case amendment A2 was written for: when most items are small, the global bias repairs the median about as well as a size rule but harms the large items."""
    fit, _ = split(synth("size", seed=3, shares=(0.85, 0.05, 0.10), n_scenes_a=120, n_scenes_b=100, p_gate_off=0.0))
    val = validation("size")
    outs = SS.lofo_outputs(fit)
    ctx = SS.selection_context(fit, outs, val, REAL, B=200)
    sc = ctx["scores"]
    assert abs(sc["P2"] - sc["P3"]) < SS.TOL_SELECT and sc["P3"] < sc["P0"] - 10                                                     # the global bias is as good as the size switch on the selection score ...
    assert not ctx["guards"]["P2"]["ok"] and ctx["guards"]["P3"]["ok"]                                                             # ... but only the size switch keeps the large items
    r2, r1 = SS.decide(ctx, True), SS.decide(ctx, False)
    assert [c["policy"] for c in r1["examined"]] == ["P1", "P2"] and r1["result"] is None and "reading R1" in r1["reason"]            # P1 (zero parameters, within half a point) breaks the guards, then P2 is selected and R1 stops
    assert [c["policy"] for c in r2["examined"]][:2] == ["P1", "P2"] and "selected, guard failed" in r2["examined"][1]["outcome"]
    assert r2["result"] in ("P3", "P4", "P5", "P6") and r2["examined"][-1]["accepted"] and r2["examined"][-1]["guards_ok"]
