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


def synth(effect="size", seed=0, n_scenes_a=70, n_scenes_b=60, shares=(0.40, 0.45, 0.15)):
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
            gate_off = rng.random() < 0.2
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
    assert first["policy"] == "P1" and first["beats_P2"] and not first["guards"]["big"]["ok"] and not first["guards"]["real"]["ok"] and not first["guards_ok"]   # always plane harms the large items
    assert rec["result"] == "P3" and rec["result"] == rec["examined"][-1]["policy"] and rec["examined"][-1]["guards_ok"] and rec["examined"][-1]["vs_P2"]["hi"] < 0     # P3 before P5: same parameters count, earlier in the list
    assert rec["reason"] is None
    one = SS.hold_scoring(fit, hold, rec["result"], B=200)
    t = one["tables"]["T2/ip"]
    assert t["median_ape"][rec["result"]] < t["median_ape"]["P0"] - 10 and t["family_vs_P0"]["hi"] < 0 and t["scene_vs_P2"]["hi"] < 0
    assert set(one["tables"]) == {"T0/ip", "T2/ip", "T2/v3b"}                                       # the tables of set A


def test_no_effect_keeps_the_stock_gate_and_a_pure_bias_is_the_baseline_not_a_size_rule():
    fit, _ = split(synth("none"))
    rec = SS.run_selection(fit, SS.lofo_outputs(fit), validation("none"), REAL, B=100)
    assert rec["result"] is None and "stock gate stays" in rec["reason"] and rec["examined"] == []
    fit, _ = split(synth("bias"))
    rec = SS.run_selection(fit, SS.lofo_outputs(fit), validation("bias"), REAL, B=100)
    assert rec["result"] is None and rec["scores"]["P2"] < rec["scores"]["P0"] - 5                  # the global bias removes the planted bias ...
    assert "returned P2" in rec["reason"] or "stock gate stays" in rec["reason"]                    # ... so a size rule cannot beat it and the stock gate stays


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
    assert rec["result"] is None and all(not c["guards"]["real"]["ok"] for c in rec["examined"])


def test_best_eligible_and_empty_tables():
    assert SS.best_eligible({"P0": 1.0, "P1": 5.0, "P2": 2.0, "P3": 4.0, "P4": 4.0, "P5": 6.0, "P6": 4.5}) == "P3"
    fit, _ = split(synth("size"))
    with pytest.raises(ValueError):
        SS.scores(fit[fit["sensor"] == "ip"], {"P0": fit[fit["sensor"] == "ip"]["geom_vol_ml"].to_numpy(float)})
