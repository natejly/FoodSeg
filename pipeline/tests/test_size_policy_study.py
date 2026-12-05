"""eval.size_policy_study (docs/SIZE_POLICY.md 0.6-0.8 with amendments A1-A4): the leave-one-family-out leakage rule, scores, the selection rule, the paired cluster bootstrap, the band-balanced error,
the guards, the decision procedure of A4 (1) and (2), the HOLD scoring.  Synthetic rows; every rule is checked against an explicit computation written in the test."""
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
H_FAMS = [f"Hfam{i}" for i in range(3)]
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
            recipe = "v1" if sc % 2 == 0 else "v2"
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
                    rows.append({"set": st, "capture": cap, "sensor": sen, "celltag": f"{st}_{cap}_{sen}", "scene": scene, "item_id": iid, "family": fam, "hold": int(fam in H_FAMS),
                                 "scored": True, "n_gt": 1, "recipe": recipe, "true_vol_ml": vt, "geom_vol_ml": vp if gate_off else vc, "dual_v_carve": vc, "dual_v_plane": vp,
                                 "height_med_mm": (3.0, 6.0, 20.0)[g]})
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
    """(FIT rows, HOLD rows, scene map of ALL rows) of collected rows."""
    smap = SS.scene_family_map(df)
    u = SS.usable(df)
    r = SS.role_of(u)
    return u[r == "FIT"].reset_index(drop=True), u[r == "HOLD"].reset_index(drop=True), smap


def lofo(fit, smap, policies=SP.POLICIES, record=None):
    return SS.lofo_outputs(fit, smap, policies, record)


def table_n(fit, cap, sen):
    return int(SS.table_mask(fit, cap, sen).sum())


# ------------------------------------------------------------------ the declared constants
def test_the_declared_constants():
    assert SS.B_DEFAULT == 10000 and (SS.SEED_FAMILY, SS.SEED_SCENE) == (20261204, 20261205)
    assert SS.TOL_SELECT == 0.5 and SS.TOL == 1e-9 and SS.BIG_ML == 80.0
    assert (SS.GUARD_BIG_PP, SS.GUARD_VAL_PP, SS.GUARD_REAL_PP, SS.GUARD_SIGNED_PCT) == (1.0, 1.0, 2.0, 5.0)
    assert SS.SCORE_TABLES == (("T2", "ip"), ("T2", "v3b")) and SS.GUARDS == ("big", "validation", "real", "signed")
    assert SS.SUCCESS_ELIGIBLE == ("P1", "P3", "P4", "P5", "P6") and SS.BB_DROP_MAX_PCT == 10
    assert SS.BAND_EDGES == (10.0, 20.0, 40.0, 80.0) and SS.BAND_LABELS == ("<10", "10-20", "20-40", "40-80", ">=80") and SS.N_BANDS == 5


# ------------------------------------------------------------------ rows, roles (A4 (3)), population (A1 (1))
def test_population_needs_n_gt_and_exactly_the_scored_items():
    d = synth(n_scenes_a=10, n_scenes_b=5)
    d.loc[0, "scored"] = False
    d.loc[1, "geom_vol_ml"] = np.nan
    assert len(SS.usable(d)) == len(d) - 2
    d.loc[2, "n_gt"] = 2                                                                        # an item that owns two GT items is not a scored item
    d.loc[3, "n_gt"] = np.nan
    assert len(SS.usable(d)) == len(d) - 4
    d.loc[4, "true_vol_ml"] = 1.0                                                               # the true volume must be ABOVE 1 mL
    d.loc[5, "true_vol_ml"] = 1.0000001
    assert len(SS.usable(d)) == len(d) - 5
    d.loc[6, "true_vol_ml"] = np.nan
    assert len(SS.usable(d)) == len(d) - 6
    with pytest.raises(KeyError, match="exactly one GT owner"):
        SS.usable(d.drop(columns="n_gt"))                                                       # the n_gt rule is not skipped silently when the column is missing
    assert list(SS.usable(d).index) == list(range(len(SS.usable(d))))


def test_roles_put_the_hold_items_of_every_set_aside():
    df = pd.DataFrame({"set": list("AABBCCDD"), "hold": [0, 1, 0, 1, 0, 1, 0, 1]})
    assert list(SS.role_of(df)) == ["FIT", "HOLD", "FIT", "HOLD", "CHECK", "HOLD", "CHECK", "HOLD"]     # A4 (3): a HOLD family item in the train, validation or older set is a HOLD item too
    u = SS.usable(synth(n_scenes_a=10, n_scenes_b=5))
    r = SS.role_of(u)
    assert set(u[r == "HOLD"]["family"]) <= set(H_FAMS) and set(u[r == "FIT"]["set"]) == {"A", "B"} and (u[r == "FIT"]["hold"] == 0).all()


# ------------------------------------------------------------------ leave-one-family-out (0.6, A4 (4))
def test_scene_family_map_lists_the_scenes_of_every_family_from_all_rows():
    d = pd.DataFrame({"scene": ["s1", "s1", "s2", "s3", "s3"], "family": ["x", "y", "x", None, np.nan]})
    assert SS.scene_family_map(d) == {"x": {"s1", "s2"}, "y": {"s1"}}                           # rows without a family give nothing


def lofo_world():
    """Families x, y, z over scenes; s2's only x item is UNSCORED and s4's only x item has two GT owners: neither is a usable row, both scenes still hold an item of x."""
    rows = []
    rng = np.random.default_rng(0)

    def add(scene, fam, scored=True, n_gt=1):
        vt = float(rng.uniform(5, 100))
        rows.append({"set": "A", "capture": "T2", "sensor": "ip", "celltag": "A_T2_ip", "scene": scene, "item_id": len(rows), "family": fam, "hold": 0, "scored": scored, "n_gt": n_gt, "true_vol_ml": vt,
                     "geom_vol_ml": vt * 1.2, "dual_v_carve": vt * 1.2, "dual_v_plane": vt, "height_med_mm": 10.0})
    for sc, fams in (("s1", "xy"), ("s2", "xz"), ("s3", "yz"), ("s4", "xy"), ("s5", "yz"), ("s6", "yy"), ("s7", "zz"), ("s8", "yz")):
        for f in fams:
            add(sc, f, scored=not (sc == "s2" and f == "x"), n_gt=2 if (sc == "s4" and f == "x") else 1)
    return pd.DataFrame(rows)


def test_leakage_rule_removes_every_scene_that_holds_an_item_of_the_left_out_family_even_a_non_usable_one():
    df = lofo_world()
    fit, _, smap = split(df)
    assert smap["x"] == {"s1", "s2", "s4"}                                                         # from ALL rows: s2 (unscored item) and s4 (n_gt 2) included
    assert set(fit[fit["family"] == "x"]["scene"]) == {"s1"}                                       # the usable rows of x see only s1
    rec = []
    lofo(fit, smap, ("P0", "P2"), rec)
    n_train = {f: n for f, n, _ in rec}
    expect_x = int(((fit["family"] != "x") & ~fit["scene"].isin({"s1", "s2", "s4"})).sum())
    assert n_train["x"] == expect_x and expect_x < int(((fit["family"] != "x") & ~fit["scene"].isin({"s1"})).sum())     # the weaker rule would have left more rows in training
    assert all(set(fit[fit["family"] == f]["scene"]) <= smap[f] for f in set(fit["family"]))              # the map covers the scenes of the fold's own rows (the union in lofo_outputs is a guard)
    weak = SS.scene_family_map(fit)
    rec_weak = []
    lofo(fit, weak, ("P0", "P2"), rec_weak)
    assert {f: n for f, n, _ in rec_weak}["x"] > n_train["x"]
    with pytest.raises(ValueError, match="scene map"):
        lofo(fit, {k: v for k, v in smap.items() if k != "x"}, ("P0",))                            # a map that lacks a fold family is an error, not a silent weakening


def test_lofo_equals_a_manual_fit_on_the_expected_mask_and_never_sees_the_left_out_truth():
    d = synth("size", 0, n_scenes_a=40, n_scenes_b=30)
    fit, hold, smap = split(d)
    assert len(hold) > 0 and not set(hold["family"]) & set(fit["family"])
    pol = ("P0", "P2", "P3", "P4", "P5", "P6")
    rec = []
    outs = lofo(fit, smap, pol, rec)
    assert {f for f, _, _ in rec} == set(fit["family"]) and all(np.isfinite(v).all() for v in outs.values())
    all_scene_fams = d.groupby("scene")["family"].agg(set)
    for fam, n_train, n_test in rec:
        banned = {s for s, fs in all_scene_fams.items() if fam in fs}                              # the scenes that hold the family, from ALL rows (hold items included)
        mask = (fit["family"] != fam) & ~fit["scene"].isin(banned)
        te = (fit["family"] == fam).to_numpy()
        assert n_train == int(mask.sum()) and n_test == int(te.sum())
        manual = SS.outputs(fit[te], SS.fit_params(fit[mask], pol))
        for p in pol:
            assert np.array_equal(outs[p][te], manual[p]), (fam, p)
    assert np.allclose(outs["P0"], SP.floor(fit["geom_vol_ml"].to_numpy(float)))                    # P0 is the stock volume, no fit
    for fam in sorted(set(fit["family"]))[:3]:                                                      # poison the truth of one family: ITS out-of-fold outputs must not move
        te = (fit["family"] == fam).to_numpy()
        bad = fit.copy()
        bad.loc[te, "true_vol_ml"] *= 7.0
        o2 = lofo(bad, smap, pol)
        for p in pol:
            assert np.array_equal(o2[p][te], outs[p][te]), (fam, p)


def test_the_deployed_parameters_are_fitted_on_all_fit_rows():
    fit, _, smap = split(synth("size", 0, n_scenes_a=30, n_scenes_b=20))
    ctx = SS.selection_context(fit, lofo(fit, smap), validation("size"), REAL, B=20)
    dep = ctx["deployed_params"]
    assert dep == SS.fit_params(fit) and all(dep[p]["n"] == len(fit) for p in SP.POLICIES)           # every capture, both sensors, every FIT family: one fit on all FIT rows
    assert dep["P2"]["b"] != SS.fit_params(fit[fit["capture"] == "T2"], ("P2",))["P2"]["b"]


# ------------------------------------------------------------------ selection (0.8): inclusive limits (A4 (7))
def test_selection_rule_within_half_a_point_fewest_parameters_then_list_order():
    assert SS.select({"P0": 10.0, "P1": 9.8, "P2": 9.7, "P3": 9.4, "P4": 9.5, "P5": 9.45, "P6": 9.9}) == "P1"      # within 0.5 of 9.4: P0 10.0 no, P1 9.8 yes (0 params)
    assert SS.select({"P0": 12.0, "P1": 12.0, "P2": 9.7, "P3": 9.4, "P4": 9.5, "P5": 9.45, "P6": 9.9}) == "P2"      # P2, P3, P4, P5, P6 near: fewest = 1 parameter, earlier in the list = P2
    assert SS.select({"P0": 12.0, "P1": 12.0, "P2": 12.0, "P3": 9.4, "P4": 9.0, "P5": 9.45, "P6": 9.9}) == "P3"      # P3 (9.4) and P5 within 0.5 of 9.0, P4 too: 1 parameter beats 2, P3 before P5
    assert SS.select({"P0": 9.4, "P3": 9.0}) == "P0"
    assert SS.select({"P0": 8.4, "P1": 8.4, "P3": 8.0}) == "P0"                                                      # a P0 / P1 tie (both within 0.5 of P3, no parameters) goes to P0 (list order)


def test_selection_limit_is_inclusive_exactly_at_the_limit_plus_tolerance():
    assert SS.select({"P0": 8.0 + 0.5 + SS.TOL, "P3": 8.0}) == "P0"                                  # a score exactly at best + 0.5 + 1e-9 is inside (the same float operations as the rule)
    assert SS.select({"P0": 8.0 + 0.5 + 2 * SS.TOL, "P3": 8.0}) == "P3"


def test_selection_limit_is_inclusive_with_the_tolerance():
    assert SS.select({"P0": 9.5, "P3": 9.0}) == "P0"                                            # exactly 0.5 points worse than the best: inside the band (dyadic numbers)
    assert SS.select({"P0": 9.5 + 1e-6, "P3": 9.0}) == "P3"                                     # 0.5 + 1e-6: outside
    assert SS.select({"P0": 9.5 + 5e-10, "P3": 9.0}) == "P0"                                    # within the 1e-9 tolerance: inside
    assert SS.select({"P0": 9.5 + 2e-9, "P3": 9.0}) == "P3"
    assert SS.select({"P0": 9.5, "P1": 9.0}, tol=0.25) == "P1" and SS.select({"P0": 9.25, "P1": 9.0}, tol=0.25) == "P0"


def test_scores_are_the_worse_of_the_two_t2_tables_and_empty_tables_raise():
    fit, _, smap = split(synth("size"))
    outs = lofo(fit, smap, ("P0", "P3"))
    sc = SS.scores(fit, outs)
    meds = SS.table_medians(fit, outs)
    for p in ("P0", "P3"):
        assert sc[p] == max(meds[p]["T2/ip"], meds[p]["T2/v3b"]) and sc[p] > min(meds[p]["T2/ip"], meds[p]["T2/v3b"]) - 1e-12
        vt = fit["true_vol_ml"].to_numpy(float)
        for cap, sen in (("T2", "ip"), ("T2", "v3b")):
            m = SS.table_mask(fit, cap, sen)
            assert meds[p][f"{cap}/{sen}"] == pytest.approx(float(np.median(100 * np.abs(outs[p][m] - vt[m]) / vt[m])))
    one = fit[fit["sensor"] == "ip"]
    with pytest.raises(ValueError):
        SS.scores(one, {"P0": one["geom_vol_ml"].to_numpy(float)})


# ------------------------------------------------------------------ the bootstrap (0.7)
def explicit_replicates(err, row_cluster, picks):
    """The median of replicate b built by listing the rows of every drawn cluster (a cluster drawn twice contributes its rows twice): the definition, written out."""
    members = {}
    for i, c in enumerate(row_cluster):
        members.setdefault(int(c), []).append(i)
    out = []
    for pick in picks:
        rows = [i for c in pick for i in members.get(int(c), [])]
        out.append(float(np.median(np.asarray(err)[rows])) if rows else float("nan"))
    return np.array(out)


def test_draws_are_the_declared_seeded_draws_and_the_median_is_that_of_an_explicit_resample():
    labels = [f"c{i % 7}" for i in range(60)]
    d = SS.Draws(labels, 40, SS.SEED_FAMILY)
    assert d.n == 7 and np.array_equal(d.picks, np.random.default_rng(SS.SEED_FAMILY).integers(0, 7, (40, 7)))
    assert not np.array_equal(d.picks, SS.Draws(labels, 40, SS.SEED_SCENE).picks)
    err = np.random.default_rng(0).uniform(5, 60, 60)
    idx = d.index(labels)
    assert np.array_equal(d.medians(err, idx), explicit_replicates(err, idx, d.picks))                 # each drawn cluster counts with all its rows, every time it is drawn
    sub = idx[::3]
    assert np.array_equal(d.medians(err[::3], sub), explicit_replicates(err[::3], sub, d.picks), equal_nan=True)


def test_interval_is_the_2_5_and_97_5_percentiles_of_the_finite_replicates():
    assert SS.interval(np.arange(1001.0)) == (25.0, 975.0)
    assert SS.interval(np.array([np.nan, 0.0, 10.0, np.inf])) == (0.25, 9.75)
    lo, hi = SS.interval([np.nan])
    assert np.isnan(lo) and np.isnan(hi)


def test_bootstrap_is_paired_and_correct_in_the_trivial_cases():
    labels = [f"c{i % 12}" for i in range(120)]
    d1, d2 = SS.Draws(labels, 300, 5), SS.Draws(labels, 300, 5)
    assert np.array_equal(d1.picks, d2.picks)
    idx = d1.index(labels)
    err = np.random.default_rng(0).uniform(5, 30, 120)
    same = SS.paired_median_diff(err, err, idx, d1)
    assert same["diff"] == 0 and same["lo"] == 0 and same["hi"] == 0
    better = SS.paired_median_diff(err - 5.0, err, idx, d1)
    assert better == {"diff": pytest.approx(-5.0), "lo": pytest.approx(-5.0), "hi": pytest.approx(-5.0)}       # a constant shift is a constant in every replicate (shared draws)
    other = SS.paired_median_diff(err - 5.0, err, idx, SS.Draws(labels, 300, 6))
    assert other["hi"] == pytest.approx(-5.0)
    m = d1.medians(err, idx)
    assert np.isfinite(m).all() and abs(np.median(m) - np.median(err)) < 3.0
    ci = SS.median_ci(err, idx, d1)
    assert (ci["lo"], ci["hi"]) == SS.interval(m) and ci["median"] == float(np.median(err))


def test_table_boot_pairs_the_policies_and_takes_the_larger_table_median_in_every_replicate():
    fit, _, smap = split(synth("size", 0, n_scenes_a=40, n_scenes_b=30))
    outs = lofo(fit, smap, ("P0", "P3"))
    draws = SS.Draws(fit["family"], 60, 7)
    tb = SS.TableBoot(fit, outs, draws, "family", policies=["P0", "P3"])
    r_ip, r_v3 = tb.rep[("P0", "T2", "ip")], tb.rep[("P0", "T2", "v3b")]
    assert np.array_equal(tb.score_rep("P0"), np.maximum(r_ip, r_v3))
    assert not np.array_equal(tb.score_rep("P0"), np.minimum(r_ip, r_v3)) and (r_ip > r_v3).any() and (r_v3 > r_ip).any()      # the worse sensor model switches between replicates
    assert not np.allclose(tb.score_rep("P0"), (r_ip + r_v3) / 2)
    d = SS.paired_score_diff(fit, outs, "P3", "P0", draws, "family")
    assert d == tb.score_diff("P3", "P0") and d["diff"] == pytest.approx(tb.score("P3") - tb.score("P0"))
    lo, hi = SS.interval(tb.score_rep("P3") - tb.score_rep("P0"))
    assert (d["lo"], d["hi"]) == (lo, hi)
    assert tb.score_diff("P0", "P0") == {"diff": 0.0, "lo": 0.0, "hi": 0.0}
    vt = fit["true_vol_ml"].to_numpy(float)
    idx = draws.index(fit["family"].astype(str))
    m = SS.table_mask(fit, "T2", "ip")
    assert np.array_equal(r_ip, explicit_replicates(100 * np.abs(outs["P0"][m] - vt[m]) / vt[m], idx[m], draws.picks))        # the table median of a replicate is that of the explicit resample


def test_policies_with_identical_outputs_have_identical_replicates_and_a_shift_is_constant():
    fit, _, _ = split(synth("size", 0, n_scenes_a=30, n_scenes_b=20))
    vt = fit["true_vol_ml"].to_numpy(float)
    e = np.random.default_rng(3).uniform(10, 15, len(fit))
    a = vt * (1 + e / 100)
    outs = {"A": a, "B": a.copy(), "C": vt * (1 + (e - 3) / 100)}                                       # C: every APE exactly 3 points lower than A's
    tb = SS.TableBoot(fit, outs, SS.Draws(fit["scene"], 50, 9), "scene")
    assert np.array_equal(tb.score_rep("A"), tb.score_rep("B")) and tb.score_diff("A", "B") == {"diff": 0.0, "lo": 0.0, "hi": 0.0}
    d = tb.score_diff("C", "A")
    assert d["diff"] == pytest.approx(-3.0) and d["lo"] == pytest.approx(-3.0) and d["hi"] == pytest.approx(-3.0)


# ------------------------------------------------------------------ bands (A1 (2)) and the band-balanced error (A2 (2), A4 (2))
def toy_fit(n=300, seed=0, n_fam=10):
    """Rows of the two T2 tables with volumes spread over all five size bands and `n_fam` families (the same items in both tables)."""
    rng = np.random.default_rng(seed)
    vt = np.exp(rng.uniform(np.log(3), np.log(250), n))
    fam = rng.integers(0, n_fam, n)
    rows = []
    for cap, sen in (("T2", "ip"), ("T2", "v3b")):
        for i in range(n):
            rows.append({"capture": cap, "sensor": sen, "true_vol_ml": float(vt[i]), "family": f"f{fam[i]}", "scene": f"s{i}"})
    return pd.DataFrame(rows)


def test_the_floor_cannot_move_a_size_across_a_band_edge():
    """Documents why the band of s needs no floor: the edges are 10 mL and above, the floor is at 1 mL."""
    v = np.array([0.0, 0.3, 0.999, 1.0, 1.5, 9.999, 10.0, 80.0, 500.0])
    assert np.array_equal(SS.band_index(SP.floor(v)), SS.band_index(v))


def test_size_bands_are_closed_on_the_left():
    v = np.array([0.5, 9.99, 10.0, 19.99, 20.0, 39.9, 40.0, 79.99, 80.0, 1000.0])
    assert list(SS.band_index(v)) == [0, 0, 1, 1, 2, 2, 3, 3, 4, 4]


def test_band_balanced_point_is_the_unweighted_mean_of_the_five_band_medians():
    vt = np.array([5, 6, 7, 12, 15, 25, 30, 33, 50, 60, 70, 90, 100], float)
    err = np.array([1, 2, 3, 10, 20, 4, 4, 100, 8, 9, 50, 7, 7], float)
    bb, meds, n = SS.band_balanced_point(err, vt)
    assert list(n) == [3, 2, 3, 3, 2] and list(meds) == [2, 15, 4, 9, 7] and bb == pytest.approx((2 + 15 + 4 + 9 + 7) / 5)      # the heavy tail of band 20-40 does not move its median
    keep = vt < 80
    bb2, meds2, n2 = SS.band_balanced_point(err[keep], vt[keep])
    assert np.isnan(meds2[4]) and n2[4] == 0 and np.isnan(bb2)                                                                    # a band without a row: the mean over FIVE bands is not defined


def bb_reference(fit, outs, draws, p, cluster="family"):
    """The band-balanced error of one policy by explicit resampling: for every replicate the larger over the two T2 tables of the mean of the five band medians; replicates with an empty band
    (in either table) are None."""
    vt = fit["true_vol_ml"].to_numpy(float)
    idx = draws.index(fit[cluster].astype(str))
    tabs = []
    for cap, sen in SS.SCORE_TABLES:
        m = SS.table_mask(fit, cap, sen)
        tabs.append((100 * np.abs(outs[p][m] - vt[m]) / vt[m], vt[m], idx[m]))
    res = []
    for pick in draws.picks:
        per = []
        for e, v, ix in tabs:
            members = {}
            for i, c in enumerate(ix):
                members.setdefault(int(c), []).append(i)
            rows = np.array([i for c in pick for i in members.get(int(c), [])], int)
            band = SS.band_index(v[rows]) if len(rows) else np.array([], int)
            meds = [float(np.median(e[rows][band == k])) if (band == k).any() else None for k in range(5)]
            per.append(None if any(x is None for x in meds) else float(np.mean(meds)))
        res.append(None if any(x is None for x in per) else max(per))
    return res


def test_band_balanced_table_equals_an_explicit_resample_and_pairs_the_policies():
    fit = toy_fit()
    vt = fit["true_vol_ml"].to_numpy(float)
    e0 = np.random.default_rng(1).uniform(10, 40, len(fit))
    outs = {"P0": vt * (1 + e0 / 100), "P2": vt * (1 + (e0 - 2) / 100), "P3": vt * (1 + (e0 - 5) / 100)}                            # APE 2 and 5 points below P0 in every row
    draws = SS.Draws(fit["family"], 120, 3)
    t = SS.band_balanced_table(fit, outs, draws, "family")
    d = t["diff"]["P3"]["P2"]
    for key in ("T2/ip", "T2/v3b", "worse"):
        assert d[key]["diff"] == pytest.approx(-3.0) and d[key]["lo"] == pytest.approx(-3.0) and d[key]["hi"] == pytest.approx(-3.0)   # a constant shift is a constant in every replicate
    assert t["diff"]["P0"]["P0"]["worse"] == {"diff": 0.0, "lo": 0.0, "hi": 0.0}
    cell = t["tables"]["P0"]["T2/ip"]
    assert sum(cell["n"]) == table_n(fit, "T2", "ip") and len(cell["bands"]) == 5 and cell["lo"] <= cell["bb"] <= cell["hi"]
    assert t["replicates"] == {"B": 120, "dropped": 0, "valid": 120, "evaluable": True}
    assert t["worse"]["P0"]["bb"] == pytest.approx(max(t["tables"]["P0"][k]["bb"] for k in ("T2/ip", "T2/v3b")))
    ref = bb_reference(fit, outs, draws, "P0")
    assert all(x is not None for x in ref)
    assert (t["worse"]["P0"]["lo"], t["worse"]["P0"]["hi"]) == pytest.approx(SS.interval(np.array(ref)))                              # the explicit resample gives the same interval


def test_band_balanced_error_of_a_replicate_is_the_larger_of_the_two_sensor_models():
    """P0 is worse under ip in some replicates and under v3b in others: the interval of the larger differs from both single-table intervals and from the better one."""
    fit = toy_fit(300, 4)
    vt = fit["true_vol_ml"].to_numpy(float)
    rng = np.random.default_rng(2)
    famshift = {f: rng.uniform(-8, 8) for f in set(fit["family"])}
    e_ip = 20 + np.array([famshift[f] for f in fit["family"]])
    e_v3 = 20 - np.array([famshift[f] for f in fit["family"]])
    err = np.where(fit["sensor"] == "ip", e_ip, e_v3)
    outs = {"P0": vt * (1 + err / 100), "P2": vt * (1 + (err + 1) / 100)}
    draws = SS.Draws(fit["family"], 200, 11)
    t = SS.band_balanced_table(fit, outs, draws, "family")
    ref = np.array(bb_reference(fit, outs, draws, "P0"), float)
    lo, hi = SS.interval(ref)
    assert (t["worse"]["P0"]["lo"], t["worse"]["P0"]["hi"]) == pytest.approx((lo, hi))
    ip, v3 = t["tables"]["P0"]["T2/ip"], t["tables"]["P0"]["T2/v3b"]
    assert abs(t["worse"]["P0"]["hi"] - max(ip["hi"], v3["hi"])) > 1e-6 or abs(t["worse"]["P0"]["lo"] - max(ip["lo"], v3["lo"])) > 1e-6        # not simply the interval of one table
    dref = np.array(bb_reference(fit, {"P0": outs["P2"], "P2": outs["P2"]}, draws, "P0"), float) - ref                                   # candidate P2 minus P0 per replicate
    dd = t["diff"]["P2"]["P0"]["worse"]
    assert (dd["lo"], dd["hi"]) == pytest.approx(SS.interval(dref))


def test_replicates_with_an_empty_band_are_dropped_counted_and_more_than_ten_percent_is_not_evaluable():
    fit = toy_fit(300, 6, n_fam=10)
    vt = fit["true_vol_ml"].to_numpy(float)
    outs = {"P0": vt * np.where(vt >= 80, 1.3, 1.1), "P2": vt * 1.2}                                    # the >= 80 mL band has another error: leaving it out of a mean would change the mean
    draws = SS.Draws(fit["family"], 400, 13)
    big_fams = sorted(set(fit[fit["true_vol_ml"] >= 80]["family"]))
    assert len(big_fams) == 10                                                                          # every family holds a >= 80 mL item here: dropping is rare
    t = SS.band_balanced_table(fit, outs, draws, "family")
    ref = bb_reference(fit, outs, draws, "P0")
    n_drop = sum(x is None for x in ref)
    assert t["replicates"]["dropped"] == n_drop and t["replicates"]["valid"] == 400 - n_drop and t["replicates"]["B"] == 400
    # now the >= 80 mL items sit in ONE family of ten: a replicate that does not draw it has no >= 80 band
    fit2 = fit.copy()
    big = fit2["true_vol_ml"] >= 80
    fit2.loc[big, "family"] = "f0"
    t2 = SS.band_balanced_table(fit2, outs, draws, "family")
    ref2 = bb_reference(fit2, outs, draws, "P0")
    n_drop2 = sum(x is None for x in ref2)
    assert t2["replicates"]["dropped"] == n_drop2 and n_drop2 > 0.1 * 400                               # about 35 % of the replicates miss the family
    assert t2["replicates"]["evaluable"] is False
    assert (t2["worse"]["P0"]["lo"], t2["worse"]["P0"]["hi"]) == pytest.approx(SS.interval(np.array([x for x in ref2 if x is not None])))      # the interval uses the kept replicates only


def test_every_band_balanced_interval_uses_the_one_set_of_kept_replicates():
    """A band that is empty in the v3b table only drops the replicate from the ip interval too (one set of kept replicates for the per-sensor intervals, the larger of the two and the differences)."""
    fit = toy_fit(300, 8, n_fam=10)
    big = (fit["true_vol_ml"] >= 80) & (fit["sensor"] == "v3b") & (fit["family"] != "f0")
    fit.loc[big, "true_vol_ml"] = 70.0                                                                  # in the v3b table the >= 80 mL band lives in family f0 only
    vt = fit["true_vol_ml"].to_numpy(float)
    rng = np.random.default_rng(5)
    famoff = {f: rng.uniform(0, 10) for f in set(fit["family"])}
    e = 15 + np.array([famoff[f] for f in fit["family"]]) + np.where(vt >= 80, 8, 0)
    outs = {"P0": vt * (1 + e / 100), "P2": vt * (1 + (e - 1.5) / 100)}
    draws = SS.Draws(fit["family"], 300, 21)
    t = SS.band_balanced_table(fit, outs, draws, "family")
    idx = draws.index(fit["family"].astype(str))

    def per_table(p):
        res = {}
        for cap, sen in SS.SCORE_TABLES:
            m = SS.table_mask(fit, cap, sen)
            e_ = 100 * np.abs(outs[p][m] - vt[m]) / vt[m]
            members = {}
            for i, c in enumerate(idx[m]):
                members.setdefault(int(c), []).append(i)
            vals = []
            for pick in draws.picks:
                rows = np.array([i for c in pick for i in members.get(int(c), [])], int)
                band = SS.band_index(vt[m][rows]) if len(rows) else np.array([], int)
                meds = [float(np.median(e_[rows][band == k])) if (band == k).any() else None for k in range(5)]
                vals.append(None if any(x is None for x in meds) else float(np.mean(meds)))
            res[f"{cap}/{sen}"] = vals
        return res
    a, b = per_table("P0"), per_table("P2")
    keep = [i for i in range(300) if all(a[k][i] is not None for k in a)]
    assert 0 < len(keep) < 300 and t["replicates"]["dropped"] == 300 - len(keep) and t["replicates"]["valid"] == len(keep)
    for k in a:
        lo, hi = SS.interval(np.array([a[k][i] for i in keep]))
        assert (t["tables"]["P0"][k]["lo"], t["tables"]["P0"][k]["hi"]) == pytest.approx((lo, hi))             # the ip interval uses only the replicates that are valid in BOTH tables
        dlo, dhi = SS.interval(np.array([b[k][i] - a[k][i] for i in keep]))
        assert (t["diff"]["P2"]["P0"][k]["lo"], t["diff"]["P2"]["P0"][k]["hi"]) == pytest.approx((dlo, dhi))
    worse = [max(a[k][i] for k in a) for i in keep]
    assert (t["worse"]["P0"]["lo"], t["worse"]["P0"]["hi"]) == pytest.approx(SS.interval(np.array(worse)))


def test_the_ten_percent_limit_is_inclusive():
    class FakeDraws(SS.Draws):
        pass
    fit = toy_fit(300, 6, n_fam=10)
    vt = fit["true_vol_ml"].to_numpy(float)
    outs = {"P0": vt * 1.1, "P2": vt * 1.2}
    big = fit["true_vol_ml"] >= 80
    fit.loc[big, "family"] = "f0"
    draws = SS.Draws(fit["family"], 50, 17)
    labels = list(draws.labels)
    f0 = labels.index("f0")
    for k in (4, 5, 6):                                                                                 # force exactly k of the 50 replicates (9 % / 10 % / 12 %) to miss family f0 ...
        picks = draws.picks.copy()
        picks[picks == f0] = (f0 + 1) % len(labels)
        for b in range(50 - k):
            picks[b, 0] = f0
        draws.picks = picks
        t = SS.band_balanced_table(fit, outs, draws, "family")
        assert t["replicates"]["dropped"] == k and t["replicates"]["evaluable"] is (100 * k <= 10 * 50)


# ------------------------------------------------------------------ guards (A2 (3), A4 (7)): exactly at the limit passes, over it fails
def guard_frame(vals, vt=100.0):
    """Two T2 tables with the same items; `vals` = {policy: volumes} given per table (list of two arrays)."""
    n = len(vals["P0"][0])
    fit = pd.DataFrame({"capture": ["T2"] * (2 * n), "sensor": ["ip"] * n + ["v3b"] * n, "true_vol_ml": [vt] * (2 * n)})
    outs = {p: np.concatenate(v) for p, v in vals.items()}
    return fit, outs


def test_guard_1_is_inclusive_at_the_limit_covers_80_ml_and_both_sensor_models_and_ignores_t0():
    p0 = [np.full(3, 110.0), np.full(3, 110.0)]                                                         # APE 10 under both sensor models (true volume 100)
    fit, outs = guard_frame({"P0": p0, "P1": [np.full(3, 111.0), np.full(3, 111.0)]})                    # APE 11: exactly 1.0 point worse
    g = SS.guard_big(fit, outs, "P1")
    assert g["ok"] and g["tables"]["T2/ip"]["diff"] == 1.0 and g["tables"]["T2/ip"]["n"] == 3
    fit, outs = guard_frame({"P0": p0, "P1": [np.full(3, 111.0000001), np.full(3, 111.0)]})              # over the limit under ONE sensor model
    assert not SS.guard_big(fit, outs, "P1")["ok"] and SS.guard_big(fit, outs, "P1")["tables"]["T2/v3b"]["ok"]
    fit, outs = guard_frame({"P0": p0, "P1": [np.full(3, 111.0), np.full(3, 111.0 + 1e-10)]})            # 1e-10 over: inside the 1e-9 tolerance
    assert SS.guard_big(fit, outs, "P1")["ok"]
    fit, outs = guard_frame({"P0": p0, "P1": [np.full(3, 109.0), np.full(3, 109.0)]})                    # better than P0: fine
    assert SS.guard_big(fit, outs, "P1")["ok"]
    fit80, outs80 = guard_frame({"P0": [np.full(3, 88.0), np.full(3, 88.0)], "P1": [np.full(3, 90.0), np.full(3, 90.0)]}, vt=80.0)   # items of exactly 80 mL are in the guard: APE 10 -> 12.5
    assert not SS.guard_big(fit80, outs80, "P1")["ok"] and SS.guard_big(fit80, outs80, "P1")["tables"]["T2/ip"]["n"] == 3
    fit79, outs79 = guard_frame({"P0": [np.full(3, 88.0), np.full(3, 88.0)], "P1": [np.full(3, 90.0), np.full(3, 90.0)]}, vt=79.99)
    assert not SS.guard_big(fit79, outs79, "P1")["ok"] and SS.guard_big(fit79, outs79, "P1")["tables"]["T2/ip"]["n"] == 0        # below 80: no item, the guard cannot pass
    t0 = fit.copy()                                                                                     # T0 rows with a bad policy do not matter
    t0 = pd.concat([t0, pd.DataFrame({"capture": ["T0"] * 3, "sensor": ["ip"] * 3, "true_vol_ml": [100.0] * 3})], ignore_index=True)
    o2 = {"P0": np.concatenate([outs["P0"], np.full(3, 110.0)]), "P1": np.concatenate([outs["P1"], np.full(3, 500.0)])}
    assert SS.guard_big(t0, o2, "P1")["ok"]


def test_guard_2_and_3_limits_are_inclusive_and_guard_3_needs_every_cell():
    val = pd.DataFrame({"true_vol_ml": [100.0] * 5, "geom_vol_ml": [110.0] * 5, "dual_v_carve": [110.0] * 5, "dual_v_plane": [111.0] * 5})
    params = {"P0": {}, "P1": {}}
    g = SS.guard_validation(val, params, "P1")
    assert g["ok"] and g["diff"] == 1.0 and g["n"] == 5                                                 # exactly 1.0 point worse: passes
    assert not SS.guard_validation(val.assign(dual_v_plane=111.0000001), params, "P1")["ok"]
    assert SS.guard_validation(val.assign(dual_v_plane=111.0 + 1e-10), params, "P1")["ok"]
    cells = pd.DataFrame({"vs": [110.0] * 4, "vc": [110.0] * 4, "vp": [112.0, 110.0, 105.0, 112.0], "hmed": [20.0] * 4, "truth_ml": [100.0] * 4})
    g3 = SS.guard_real(cells, params, "P1")
    assert g3["ok"] and g3["per_cell_diff"] == [2.0, 0.0, -5.0, 2.0] and g3["max_diff"] == 2.0         # exactly 2 points on a cell: passes
    bad = cells.assign(vp=[112.0, 110.0, 105.0, 112.0000001])
    assert not SS.guard_real(bad, params, "P1")["ok"]                                                   # one cell over the limit fails the guard
    assert SS.guard_real(cells.assign(vp=[112.0, 110.0, 105.0, 112.0 + 1e-10]), params, "P1")["ok"]


def test_guard_4_is_two_sided_and_inclusive():
    def run(v):
        fit, outs = guard_frame({"P0": [np.full(3, 100.0)] * 2, "P1": [np.full(3, v[0]), np.full(3, v[1])]})
        return SS.guard_signed(fit, outs, "P1")
    assert run((105.0, 95.0))["ok"] and run((105.0, 105.0))["ok"] and run((95.0, 95.0))["ok"]           # +-5 % exactly
    assert not run((105.0000001, 100.0))["ok"] and not run((100.0, 94.9999999))["ok"]                    # either side, either sensor model
    assert run((105.0 + 1e-10, 95.0))["ok"]
    assert run((105.0, 95.0))["signed_median"] == {"T2/ip": 5.0, "T2/v3b": -5.0}


def test_guards_individually_on_planted_rows():
    fit, _, smap = split(synth("size"))
    outs = lofo(fit, smap, ("P0", "P1", "P3"))
    assert SS.guard_big(fit, outs, "P3")["ok"] and not SS.guard_big(fit, outs, "P1")["ok"]
    assert SS.guard_signed(fit, outs, "P3")["ok"] and not SS.guard_signed(fit, outs, "P0")["ok"]   # the stock over-estimate (+40 % on half the items) breaks the +-5 % signed-median guard
    params = SS.fit_params(fit, ("P0", "P1", "P3"))
    val = validation("size")
    assert SS.guard_validation(val, params, "P3")["ok"] and not SS.guard_validation(val, params, "P1")["ok"]
    assert SS.guard_real(REAL, params, "P3")["ok"] and not SS.guard_real(REAL, params, "P1")["ok"]
    assert SS.guards_of(fit, outs, val, None, params, "P3")["real"] == {"ok": False, "note": "real cells not given"}                      # without the real cells guard 3 cannot pass


def test_guard_3_reads_the_forced_carve_volume_as_the_size_and_the_stock_volume_as_the_stock_policy():
    cells = pd.DataFrame({"vs": [100.0], "vc": [15.0], "vp": [14.0], "hmed": [20.0], "truth_ml": [100.0]})                # stock exact; the forced-carve volume 15 mL is below tau: the switch goes to plane closing
    g = SS.guard_real(cells, {"P0": {}, "P3": {"tau": 20.0}}, "P3")
    assert not g["ok"] and g["per_cell_diff"] == pytest.approx([86.0]) and SS.guard_real(cells.assign(vc=500.0), {"P0": {}, "P3": {"tau": 20.0}}, "P3")["ok"]


# ------------------------------------------------------------------ the procedure of A4 (1) and (2) on hand-built contexts
def ci(kind):
    return {"win": {"diff": -3.0, "lo": -5.0, "hi": -1.0}, "straddle": {"diff": -3.0, "lo": -5.0, "hi": 2.0}, "loss": {"diff": 2.0, "lo": 1.0, "hi": 3.0},
            "edge": {"diff": -3.0, "lo": -5.0, "hi": 0.0}}[kind]                                          # edge: the upper end is exactly 0


def fake_ctx(scores, guards_fail=(), a=("P3",), b=("P3",), b_sensors=None, dropped=0, B=10000):
    """A hand-built selection context with the numbers `decide` reads: scores, the guards that fail (policy, guard), the policies that win (a) (selection score against P0), the policies that win (b) (the
    larger-of-two-sensors band-balanced error against P2), optionally the per-sensor results {policy: (ip kind, v3b kind)}, and the replicates dropped out of B."""
    guards = {}
    for p in SP.POLICIES:
        g = {k: {"ok": (p, k) not in guards_fail} for k in SS.GUARDS}
        g["ok"] = all(g[k]["ok"] for k in SS.GUARDS)
        guards[p] = g
    bbd = {}
    for p in SP.POLICIES:
        s = (b_sensors or {}).get(p, ("win", "win") if p in b else ("loss", "loss"))
        bbd[p] = {"P2": {"T2/ip": ci(s[0]), "T2/v3b": ci(s[1]), "worse": ci("win" if p in b else "loss") if not isinstance(b, dict) else ci(b[p])}}
    return {"scores": scores, "guards": guards, "score_diff": {"family": {p: {"P0": ci(a[p] if isinstance(a, dict) else ("win" if p in a else "loss")), "P2": ci("loss")} for p in SP.POLICIES}},
            "bb": {"diff": bbd, "replicates": {"B": B, "dropped": dropped, "valid": B - dropped, "evaluable": bool(100 * dropped <= 10 * B)}}}


SC = {"P0": 30.0, "P1": 20.0, "P2": 20.0, "P3": 10.0, "P4": 10.2, "P5": 25.0, "P6": 11.0}


def names(rec):
    return [c["policy"] for c in rec["examined"]]


def test_decide_accepts_a_size_rule_that_beats_p0_and_beats_p2_on_the_band_balanced_error():
    rec = SS.decide(fake_ctx(SC))
    c = rec["examined"][0]
    assert rec["result"] == "P3" and rec["candidate"] == "P3" and names(rec) == ["P3"] and c["accepted"] and c["beats_P0"] and c["bb_beats_P2"] and c["success_condition"] and rec["reason"] is None
    assert rec["hold_policies"] == ["P0", "P2", "P3"]


def test_decide_conditions_use_the_interval_not_the_point_estimate():
    rec = SS.decide(fake_ctx(SC, a={**{p: "loss" for p in SP.POLICIES}, "P3": "straddle"}, b=("P3",)))      # (a): point estimate -3 but the interval reaches +2
    c = rec["examined"][0]
    assert rec["result"] is None and not c["beats_P0"] and c["bb_beats_P2"] and "(a) fails" in c["outcome"]
    rec = SS.decide(fake_ctx(SC, a=("P3",), b={**{p: "loss" for p in SP.POLICIES}, "P3": "straddle"}))      # (b): same for the band-balanced error
    c = rec["examined"][0]
    assert rec["result"] is None and c["beats_P0"] and not c["bb_beats_P2"] and "(b) fails" in c["outcome"]
    rec = SS.decide(fake_ctx(SC, a=("P3",), b=("P3",)))
    assert rec["result"] == "P3" and rec["examined"][0]["vs_P0"]["hi"] < 0 and rec["examined"][0]["bb_vs_P2"]["hi"] < 0


def test_decide_an_interval_that_ends_exactly_at_zero_does_not_beat_the_reference():
    rec = SS.decide(fake_ctx(SC, a={**{p: "loss" for p in SP.POLICIES}, "P3": "edge"}, b=("P3",)))
    assert rec["result"] is None and not rec["examined"][0]["beats_P0"]                                     # (a): "upper end below 0" is strict
    rec = SS.decide(fake_ctx(SC, a=("P3",), b={**{p: "loss" for p in SP.POLICIES}, "P3": "edge"}))
    assert rec["result"] is None and not rec["examined"][0]["bb_beats_P2"]                                  # (b) likewise


def test_decide_b_uses_the_larger_of_the_two_sensor_models_replicate_by_replicate():
    sens = {"P3": ("win", "loss")}                                                                      # per sensor: wins under ip, loses under v3b; the larger-of-two interval wins
    rec = SS.decide(fake_ctx(SC, b=("P3",), b_sensors=sens))
    assert rec["result"] == "P3" and rec["examined"][0]["bb_beats_P2_per_sensor"] == {"T2/ip": True, "T2/v3b": False}            # the per-sensor results are printed next to it
    both = {"P3": ("win", "win")}                                                                       # per sensor both win, but the larger-of-two interval straddles 0
    rec = SS.decide(fake_ctx(SC, b={**{p: "loss" for p in SP.POLICIES}, "P3": "straddle"}, b_sensors=both))
    assert rec["result"] is None and rec["examined"][0]["bb_beats_P2_per_sensor"] == {"T2/ip": True, "T2/v3b": True} and not rec["examined"][0]["bb_beats_P2"]


def test_decide_second_branch_p2_failing_a_guard_that_the_candidate_passes():
    rec = SS.decide(fake_ctx(SC, guards_fail={("P2", "big")}, b=()))
    c = rec["examined"][0]
    assert rec["result"] == "P3" and not c["bb_beats_P2"] and c["p2_fails_guard_passed_by_candidate"] == ["big"] and c["accepted"]
    assert all(c["guards_ok"] for c in rec["examined"] if "vs_P0" in c)                                   # a candidate that reaches (a) and (b) has passed every guard: the second branch is "P2 fails a guard"
    rec = SS.decide(fake_ctx(SC, guards_fail={("P2", "big"), ("P3", "big")}, b=()))                     # P3 fails the same guard: it is removed at the guard step, the next candidate is P4
    assert names(rec)[:2] == ["P3", "P4"] and "selected, guard failed: big" in rec["examined"][0]["outcome"]
    rec = SS.decide(fake_ctx(SC, b=()))                                                                 # P2 passes every guard and nothing beats it on the band-balanced error
    assert rec["result"] is None and names(rec) == ["P3"] and rec["candidate"] == "P3" and "evaluated once" in rec["reason"]


def test_decide_a_band_balanced_error_that_is_not_evaluable_leaves_only_the_second_branch():
    ok = SS.decide(fake_ctx(SC, dropped=1000))                                                          # exactly 10 % dropped: still evaluable
    assert ok["result"] == "P3" and ok["examined"][0]["bb_replicates"]["evaluable"]
    rec = SS.decide(fake_ctx(SC, dropped=1001))                                                         # more than 10 %: the first branch is declared not evaluable ...
    c = rec["examined"][0]
    assert rec["result"] is None and not c["bb_beats_P2"] and not c["bb_replicates"]["evaluable"] and "not evaluable" in c["outcome"]
    rec = SS.decide(fake_ctx(SC, dropped=1001, guards_fail={("P2", "validation")}))                     # ... and P2 failing a guard that the candidate passes still satisfies (b)
    assert rec["result"] == "P3" and rec["examined"][0]["p2_fails_guard_passed_by_candidate"] == ["validation"]


def test_decide_p0_selected_ends_the_procedure_without_looking_at_its_guards():
    rec = SS.decide(fake_ctx({**SC, "P0": 9.9}, guards_fail={("P0", "signed")}))
    assert rec["result"] is None and rec["candidate"] is None and names(rec) == ["P0"] and "selection returned P0" in rec["reason"]
    assert rec["hold_policies"] == ["P0", "P2"]


def test_decide_p2_as_candidate_ends_it_and_p2_failing_a_guard_is_removed_like_any_policy():
    sc = {**SC, "P2": 10.0}                                                                             # P2 and P3 within half a point: P2 (earlier in the list, one parameter) is selected
    rec = SS.decide(fake_ctx(sc))
    assert rec["result"] is None and rec["candidate"] == "P2" and names(rec) == ["P2"] and "global bias does as well as a size rule" in rec["note"] and "P2" in rec["reason"]
    assert rec["hold_policies"] == ["P0", "P2"]
    rec = SS.decide(fake_ctx(sc, guards_fail={("P2", "big")}))                                           # P2 breaks a guard: "selected, guard failed", removed, the selection is applied again
    assert names(rec) == ["P2", "P3"] and "selected, guard failed: big" in rec["examined"][0]["outcome"] and rec["result"] == "P3" and rec["hold_policies"] == ["P0", "P2", "P3"]


def test_decide_a_guard_failure_of_any_policy_removes_it_and_the_selection_rule_is_applied_to_the_rest():
    sc = {"P0": 12.0, "P1": 12.0, "P2": 12.0, "P3": 9.0, "P4": 9.4, "P5": 9.45, "P6": 9.9}
    rec = SS.decide(fake_ctx(sc, guards_fail={("P3", "validation")}, a=("P4", "P5"), b=("P4", "P5")))
    assert names(rec)[:2] == ["P3", "P5"]                                                               # after P3: P4 (9.4) and P5 (9.45) are within 0.5 of the best, one parameter beats two
    assert rec["result"] == "P5"
    sc1 = {"P0": 30.0, "P1": 10.0, "P2": 20.0, "P3": 10.2, "P4": 20.0, "P5": 20.0, "P6": 20.0}
    rec = SS.decide(fake_ctx(sc1, guards_fail={("P1", "big")}))                                         # P1 (zero parameters) fails a guard: removed, P3 next
    assert names(rec) == ["P1", "P3"] and rec["result"] == "P3"
    allbad = {(p, "big") for p in SS.SUCCESS_ELIGIBLE} | {("P2", "big")}
    rec = SS.decide(fake_ctx({"P0": 12.0, "P1": 9.0, "P2": 9.0, "P3": 9.0, "P4": 9.0, "P5": 9.0, "P6": 9.0}, guards_fail=allbad))
    assert rec["result"] is None and rec["candidate"] is None and names(rec)[-1] == "P0" and len(names(rec)) == 7     # every policy removed, P0 is reached and ends it


def test_decide_a_candidate_that_fails_the_success_condition_is_the_last_one_examined():
    rec = SS.decide(fake_ctx(SC, a=("P4", "P6"), b=("P4", "P6")))                                       # P3 is the candidate and does not beat P0; P4 would be accepted but is NOT examined
    assert names(rec) == ["P3"] and rec["result"] is None and rec["candidate"] == "P3" and not rec["examined"][0]["accepted"]
    assert rec["reason"] == "the success condition failed on the candidate (evaluated once): the stock gate stays" and rec["hold_policies"] == ["P0", "P2", "P3"]


def test_decide_the_selection_rule_is_applied_to_the_remaining_policies_with_their_own_best_score():
    """After a guard failure the 0.5-point window is anchored at the best score of the REMAINING policies (the selection rule applied again to the remaining policies, A4 (1) (iii)): with P1 (8.0) removed,
    P3 (8.4) is the best and P2 (8.85) is inside its window and wins on list order; a window kept at the original best 8.0 would exclude P2 and examine P3."""
    sc = {"P0": 30.0, "P1": 8.0, "P2": 8.85, "P3": 8.4, "P4": 30.0, "P5": 30.0, "P6": 30.0}
    rec = SS.decide(fake_ctx(sc, guards_fail={("P1", "big")}))
    assert names(rec) == ["P1", "P2"] and rec["candidate"] == "P2" and rec["result"] is None and "global bias does as well as a size rule" in rec["note"]


def test_decide_text_prints_the_per_sensor_numbers_and_the_dropped_replicates():
    rec = SS.decide(fake_ctx(SC, dropped=500, b_sensors={"P3": ("win", "loss")}))
    from eval import size_policy_report as RP
    text = RP.decision_text(rec)
    assert "replicates dropped 500 of 10000, evaluable: yes" in text and "T2/ip -3.00 [-5.00, -1.00]" in text and "T2/v3b +2.00 [+1.00, +3.00]" in text
    assert "(a) vs P0 on the selection score -3.00 [-5.00, -1.00] beats: yes" in text and "the HOLD stage scores: P0, P2, P3" in text and "candidate: P3" in text
    assert "evaluable: no" in RP.decision_text(SS.decide(fake_ctx(SC, dropped=1001)))


def test_decide_hold_policies_are_p0_p2_and_the_candidate_only():
    sc = {"P0": 30.0, "P1": 30.0, "P2": 30.0, "P3": 30.0, "P4": 30.0, "P5": 10.0, "P6": 30.0}
    assert SS.decide(fake_ctx(sc, a=("P5",), b=("P5",)))["hold_policies"] == ["P0", "P2", "P5"]


# ------------------------------------------------------------------ the context and the planted effects (end to end on synthetic rows)
def test_planted_size_effect_p1_fails_the_guards_and_a_size_rule_is_the_candidate():
    fit, hold, smap = split(synth("size"))
    rec = SS.run_selection(fit, lofo(fit, smap), validation("size"), REAL, B=200)
    sc = rec["scores"]
    assert sc["P3"] < sc["P0"] - 10 and sc["P3"] < sc["P2"] - 5                                    # a size rule removes the planted over-estimate; the global bias cannot fix three regimes
    first = rec["examined"][0]
    assert first["policy"] == "P1" and not first["guards"]["big"] and not first["guards"]["real"] and not first["guards_ok"] and "selected, guard failed" in first["outcome"]      # always plane harms the large items
    last = rec["examined"][-1]
    assert rec["result"] == "P3" == rec["candidate"] == last["policy"] and last["guards_ok"] and last["accepted"] and last["vs_P0"]["hi"] < 0 and last["bb_beats_P2"]     # P3 before P5: same parameters count, earlier in the list
    assert rec["reason"] is None and rec["hold_policies"] == ["P0", "P2", "P3"]
    one = SS.hold_scoring(fit, hold, rec["hold_policies"], B=100)
    t = one["tables"]["A/T2/ip"]
    assert t["median_ape"]["P3"] < t["median_ape"]["P0"] - 10 and t["family_vs_P0"]["P3"]["hi"] < 0 and t["scene_vs_P2"]["P3"]["hi"] < 0
    assert set(one["tables"]) == {"A/T0/ip", "A/T2/ip", "A/T2/v3b"}                                 # the tables of set A


def test_no_effect_keeps_the_stock_gate_and_a_pure_bias_is_the_baseline_not_a_size_rule():
    fit, _, smap = split(synth("none"))
    rec = SS.run_selection(fit, lofo(fit, smap), validation("none"), REAL, B=100)
    assert rec["result"] is None and rec["candidate"] is None and "stock gate stays" in rec["reason"] and names(rec) == ["P0"]
    fit, _, smap = split(synth("bias"))
    real_bias = REAL.assign(vs=REAL["truth_ml"] * 1.15, vc=REAL["truth_ml"] * 1.15, vp=REAL["truth_ml"] * 1.15)         # real cells that over-estimate by the same 15 %
    rec = SS.run_selection(fit, lofo(fit, smap), validation("bias"), real_bias, B=100)
    assert rec["result"] is None and rec["scores"]["P2"] < rec["scores"]["P0"] - 5                  # the global bias removes the planted bias ...
    assert rec["candidate"] == "P2" and "global bias does as well as a size rule" in rec["note"]    # ... it passes every guard: it is the candidate, the stock gate stays
    rec = SS.run_selection(fit, lofo(fit, smap), validation("bias"), REAL, B=100)                   # accurate real cells: the global bias breaks guard 3 and is removed, as is P6 (the bias on top of the blend)
    assert names(rec)[0] == "P2" and not rec["examined"][0]["guards"]["real"] and "selected, guard failed" in rec["examined"][0]["outcome"]
    assert rec["result"] is None and rec["candidate"] is None and names(rec)[-1] == "P0"


def test_small_dominated_rows_p2_repairs_the_median_but_breaks_a_guard_and_a_size_rule_follows():
    """The case amendment A2 was written for: when most items are small, the global bias repairs the median about as well as a size rule but harms the large items."""
    fit, _, smap = split(synth("size", seed=3, shares=(0.85, 0.05, 0.10), n_scenes_a=120, n_scenes_b=100, p_gate_off=0.0))
    ctx = SS.selection_context(fit, lofo(fit, smap), validation("size"), REAL, B=200)
    sc = ctx["scores"]
    assert abs(sc["P2"] - sc["P3"]) < SS.TOL_SELECT and sc["P3"] < sc["P0"] - 10                                                     # the global bias is as good as the size switch on the selection score ...
    assert not ctx["guards"]["P2"]["ok"] and ctx["guards"]["P3"]["ok"]                                                             # ... but only the size switch keeps the large items
    rec = SS.decide(ctx)
    assert names(rec)[:2] == ["P1", "P2"] and "selected, guard failed" in rec["examined"][0]["outcome"] and "selected, guard failed" in rec["examined"][1]["outcome"]
    assert rec["candidate"] in ("P3", "P4", "P5", "P6") and rec["examined"][-1]["policy"] == rec["candidate"] and rec["examined"][-1]["guards_ok"]
    assert rec["result"] == rec["candidate"] and rec["examined"][-1]["p2_fails_guard_passed_by_candidate"] == [k for k in SS.GUARDS if not ctx["guards"]["P2"][k]["ok"]] and "big" in rec["examined"][-1]["p2_fails_guard_passed_by_candidate"]


def test_guards_are_evaluated_for_every_policy_and_the_context_holds_all_numbers():
    fit, _, smap = split(synth("size"))
    outs = lofo(fit, smap)
    B = 100
    ctx = SS.selection_context(fit, outs, validation("size"), REAL, B=B)
    assert set(ctx["guards"]) == set(SP.POLICIES) and all("ok" in g and set(SS.GUARDS) <= set(g) for g in ctx["guards"].values())
    assert ctx["guards"]["P0"]["big"]["tables"]["T2/ip"]["diff"] == 0.0 and not ctx["guards"]["P1"]["ok"]
    assert set(ctx["bb"]["tables"]) == set(SP.POLICIES) and set(ctx["score_ci"]) == {"family", "scene"} and ctx["B"] == B and ctx["seeds"] == [20261204, 20261205]
    assert ctx["score_diff"]["family"]["P3"]["P0"]["hi"] < 0 and ctx["score_diff"]["scene"]["P3"]["P0"]["hi"] < 0
    assert ctx["score_diff"]["family"]["P0"]["P0"] == {"diff": 0.0, "lo": 0.0, "hi": 0.0}
    fam, scn = SS.Draws(fit["family"].astype(str), B, SS.SEED_FAMILY), SS.Draws(fit["scene"].astype(str), B, SS.SEED_SCENE)
    assert ctx["bb"] == SS.band_balanced_table(fit, outs, fam, "family")                          # the band-balanced error of the decision is recomputed by the family draws of the seed 20261204
    assert ctx["score_diff"]["family"]["P3"]["P0"] == SS.paired_score_diff(fit, outs, "P3", "P0", fam, "family")
    assert ctx["score_diff"]["scene"]["P3"]["P2"] == SS.paired_score_diff(fit, outs, "P3", "P2", scn, "scene")
    assert set(ctx["bb_recipe"]) == {"v1", "v2"} and ctx["bb_recipe"]["v1"]["replicates"]["B"] == B
    v1 = (fit["recipe"] == "v1").to_numpy()
    assert ctx["bb_recipe"]["v1"] == SS.band_balanced_table(fit[v1].reset_index(drop=True), {p: o[v1] for p, o in outs.items()}, fam, "family")      # the recipe split uses the same family draws (A3)
    for p in SP.POLICIES:
        assert ctx["scores"][p] == pytest.approx(ctx["score_ci"]["family"][p]["score"]) == pytest.approx(ctx["score_ci"]["scene"][p]["score"])


# ------------------------------------------------------------------ HOLD scoring (0.8, A4 (3))
def test_hold_scoring_fits_on_fit_rows_only_scores_the_given_policies_and_reports_by_set():
    fit, hold, _ = split(synth("size", 0, n_scenes_a=60, n_scenes_b=40))
    assert len(hold) > 0
    res = SS.hold_scoring(fit, hold, ["P0", "P2", "P3"], B=60)
    assert res["policies"] == ["P0", "P2", "P3"] and set(res["params"]) == {"P0", "P2", "P3"}
    assert res["params"]["P3"] == SS.fit_params(fit, ("P3",))["P3"] and res["params"]["P2"] == SS.fit_params(fit, ("P2",))["P2"]
    assert set(res["tables"]) == {"A/T0/ip", "A/T2/ip", "A/T2/v3b"} and set(res["score"]) == {"A"} and set(res["bb"]) == {"A"}
    t = res["tables"]["A/T2/ip"]
    assert set(t["median_ape"]) == {"P0", "P2", "P3"} and set(t["family_vs_P0"]) == {"P2", "P3"} and set(t["scene_vs_P2"]) == {"P0", "P3"} and t["n"] == table_n(hold[hold["set"] == "A"], "T2", "ip")
    vt = hold[(hold["set"] == "A") & SS.table_mask(hold, "T2", "ip")]
    o = SS.outputs(vt, {"P3": res["params"]["P3"]})["P3"]
    assert t["median_ape"]["P3"] == pytest.approx(float(np.median(100 * np.abs(o - vt["true_vol_ml"]) / vt["true_vol_ml"])))
    sc = res["score"]["A"]
    assert sc["scores"]["P3"] == max(res["tables"]["A/T2/ip"]["median_ape"]["P3"], res["tables"]["A/T2/v3b"]["median_ape"]["P3"]) and set(sc["diff"]["family"]["P3"]) == {"P0", "P2"}
    poisoned = hold.copy()
    poisoned["true_vol_ml"] = poisoned["true_vol_ml"] * 5.0                                          # the HOLD truths never enter a fit
    assert SS.hold_scoring(fit, poisoned, ["P0", "P2", "P3"], B=20)["params"] == res["params"]
    assert "P4" not in str(res["tables"]) and "P4" not in res["params"]                              # nothing but the given policies is scored
    seen = SS.hold_scoring(fit, hold.assign(set="C"), ["P0", "P2"], B=20)                           # a HOLD item of the validation set is reported under its own set
    assert set(res["tables"]) != set(seen["tables"]) and all(k.startswith("C/") for k in seen["tables"])
    two = pd.concat([hold, hold.assign(set="C", scene="c" + hold["scene"])], ignore_index=True)       # two sets with the same (capture, sensor) tables: each is scored on its own rows
    r2 = SS.hold_scoring(fit, two, ["P0", "P2", "P3"], B=20)
    assert {k: v["n"] for k, v in r2["tables"].items()} == {f"{s}/{c}/{n}": int(((two["set"] == s) & (two["capture"] == c) & (two["sensor"] == n)).sum()) for s in ("A", "C") for c, n in (("T0", "ip"), ("T2", "ip"), ("T2", "v3b"))}
    assert set(r2["score"]) == {"A", "C"}
    # the intervals use the family seed for family clusters and the scene seed for scene clusters (0.7)
    sub = hold[(hold["set"] == "A") & SS.table_mask(hold, "T2", "ip")].reset_index(drop=True)
    vt = sub["true_vol_ml"].to_numpy(float)
    o = SS.outputs(sub, {p: res["params"][p] for p in ("P0", "P3")})
    e3, e0 = SP.ape(o["P3"], vt), SP.ape(o["P0"], vt)
    alld = SS.Draws(hold["family"].astype(str), 60, SS.SEED_FAMILY)
    want = SS.paired_median_diff(e3, e0, alld.index(sub["family"].astype(str)), alld)
    assert t["family_vs_P0"]["P3"] == pytest.approx(want)
    hs = hold[hold["set"] == "A"].reset_index(drop=True)                                                             # the HOLD band-balanced error uses the family draws of the family seed
    outs_hs = SS.outputs(hs, {p: res["params"][p] for p in ("P0", "P2", "P3")})
    assert res["bb"]["A"] == SS.band_balanced_table(hs, outs_hs, SS.Draws(hs["family"].astype(str), 60, SS.SEED_FAMILY), "family", policies=["P0", "P2", "P3"])
    alls = SS.Draws(hold["scene"].astype(str), 60, SS.SEED_SCENE)
    assert t["scene_vs_P0"]["P3"] == pytest.approx(SS.paired_median_diff(e3, e0, alls.index(sub["scene"].astype(str)), alls))
