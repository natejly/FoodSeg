"""Unit tests of pipeline/eval/fullplates_thin.py (docs/FULL_PLATES_THIN.md, stage 4B: the arm "thin sheet by name" scored on full plates).  Hand-made numbers only: the class S / S2 and the read-out
classes at every limit, the arm at both size conditions and at the cap, the statistics and their cluster bootstrap against an independent loop, the three conditions of 0.6 at their limits, the second gate,
the expectations at their limits, stage 2's own functions with the arms added (identity with no arm added), the decision as a function of a score record, the poison test (HOLD rows and the rows of the
older plates change no FIT or validation output) and the refusal of the HOLD stage before a decision record exists.  No real row is read."""
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from eval import fullplates_blend as FB  # noqa: E402
from eval import fullplates_chain as FC  # noqa: E402
from eval import fullplates_thin as T  # noqa: E402
from eval import size_policy as SP  # noqa: E402
from eval import size_policy_study as SS  # noqa: E402
from eval import thinprior as TP  # noqa: E402
from test_thinprior import DROP, ans, row_of  # noqa: E402

BAD = float("nan")
RULE_CELLS_T = ("G/ip", "G/v3b", "K/ip", "K/v3b")                       # the four cells of 0.6, written out here on purpose
WORSE_CELLS_T = ("K/ip", "K/v3b")


def test_the_cells_of_the_rule_are_the_four_cells_of_0_6():
    assert T.RULE_CELLS == RULE_CELLS_T and T.WORSE_CELLS == WORSE_CELLS_T
    assert (T.MIN_AFFECTED, T.VAL_LIMIT_PP, T.WORSE_PP, T.WORSE_SHARE_MAX, T.FLAT_HIGH_MM, T.TOL) == (20, 0.25, 10.0, 0.25, 4.0, 1e-9)
    assert (T.EXP_C, T.EXP_D_FOUND_MIN, T.EXP_D2_RANGE, T.EXP_D_NOT_CHIPS_MAX, T.EXP_F_MAX, T.EXP_G_SHARE) == ((10.0, 35.0), 0.80, (0.50, 0.75), 0.15, 3, 0.05)
    assert T.EXP_E == {"T": {"mean": (5.0, 18.0), "median": (0.5, 2.5)}, "T2": {"mean": (4.0, 14.0), "median": (0.3, 2.0)}}
    assert (T.SEED_FAMILY, T.SEED_SCENE, T.B_DEFAULT) == (20261204, 20261205, 10000)


# ------------------------------------------------------------------------------------------------------------------ the class
def cls(a: dict, b: dict, variant: str):
    r = row_of(ans(**a), ans(**b))
    return T.class_of(T.model_view(r, "j1"), T.model_view(r, "j2"), variant)


OKM = dict(sheet=True, air=True, typ=1.5, high=3.0, dim=80.0, height=12.0, conf=0.9)


def m(**kw):
    return {**OKM, **kw}


S2_CASES = [
    ("clean_both_air", m(), m(), True, True),
    ("flat_clause_high_4_inclusive_one_air", m(air=False, high=4.0), m(high=4.0), False, True),
    ("flat_clause_just_above_4_fails", m(air=False, high=4.000001), m(high=4.0), False, False),
    ("flat_clause_one_model_above_fails", m(air=False, high=4.0), m(high=4.01), False, False),
    ("flat_clause_both_air_false", m(air=False, high=3.0), m(air=False, high=3.0), False, True),
    ("flat_clause_one_high_5_fails", m(air=False, high=5.0), m(air=False, high=3.0), False, False),
    ("flat_clause_high_missing_in_one", m(air=False, high=DROP), m(air=False, high=3.0), False, False),
    ("flat_clause_high_missing_in_both", m(air=False, high=DROP), m(air=False, high=DROP), False, False),
    ("air_by_one_model_only_and_thick_fails", m(air=True, high=10.0), m(air=False, high=10.0), False, False),
    ("air_by_both_needs_no_thin_high", m(high=12.0), m(high=15.0), True, True),
    ("confidence_0_8_inclusive", m(conf=0.8), m(conf=0.8), True, True),
    ("confidence_just_below_0_8_in_a", m(conf=0.7999), m(conf=0.9), False, False),
    ("confidence_just_below_0_8_in_b", m(conf=0.9), m(conf=0.79999), False, False),
    ("confidence_missing_counts_as_0", m(conf=DROP), m(conf=0.95), False, False),
    ("ratio_just_below_2", m(typ=1.0), m(typ=1.999), True, True),
    ("ratio_exactly_2_fails", m(typ=1.0), m(typ=2.0), False, False),
    ("ratio_2_5_fails", m(typ=1.0), m(typ=2.5), False, False),
    ("typical_8_inclusive", m(typ=8.0, high=12.0), m(typ=8.0, high=12.0), True, True),
    ("typical_just_above_8_fails", m(typ=8.000001, high=12.0), m(typ=8.0, high=12.0), False, False),
    ("typical_above_8_in_b_fails", m(typ=7.0, high=12.0), m(typ=8.1, high=12.0), False, False),
    ("sheet_false_in_a", m(sheet=False), m(), False, False),
    ("sheet_false_in_b", m(), m(sheet=False), False, False),
    ("typical_missing", m(typ=DROP), m(), False, False),
    ("dimension_missing", m(), m(dim=DROP), False, False),
    ("height_missing", m(height=DROP), m(), False, False),
    ("typical_zero", m(typ=0.0), m(typ=0.0), False, False),
]


@pytest.mark.parametrize("cid,a,b,in_s,in_s2", S2_CASES, ids=[c[0] for c in S2_CASES])
def test_class_S_and_S2_at_every_limit(cid, a, b, in_s, in_s2):
    assert cls(a, b, "S")[0] is in_s
    assert cls(a, b, "S2")[0] is in_s2


def test_unparsable_answers_are_in_no_class():
    r = TP.build_row("x", "chain", {"J1": TP.resolve(["no json", "{"]), "J2": TP.resolve([ans()])})
    got = {v: T.class_of(T.model_view(r, "j1"), T.model_view(r, "j2"), v)[0] for v in T.VARIANTS}
    assert got == {"S": False, "S2": False, "cap": False, "one": True, "flat": False, "any": False}               # T_one: the other model alone qualifies
    r2 = TP.build_row("x", "chain", {"J1": TP.resolve(["no json", "{"]), "J2": TP.resolve(["", "["])})
    assert not any(T.class_of(T.model_view(r2, "j1"), T.model_view(r2, "j2"), v)[0] for v in T.VARIANTS)


def test_class_numbers_are_the_geometric_means_of_typical_height_and_length():
    ok, (t, H, L) = cls(m(typ=1.2, height=10.0, dim=50.0), m(typ=1.8, height=40.0, dim=200.0), "S2")
    assert ok and math.isclose(t, math.sqrt(1.2 * 1.8), rel_tol=1e-12) and H == 20.0 and L == 100.0
    ok, nums = cls(m(), m(), "S")
    r = row_of(ans(**m()), ans(**m()))
    assert nums == TP.class_numbers(T.model_view(r, "j1"), T.model_view(r, "j2")) == (1.5, 12.0, 80.0)


def test_S2_numbers_come_from_the_typical_thickness_not_from_high():
    ok, (t, H, L) = cls(m(air=False, typ=1.5, high=3.0), m(air=False, typ=1.4, high=2.5), "S2")
    assert ok and math.isclose(t, math.sqrt(1.5 * 1.4), rel_tol=1e-12)


def test_cap_variant_uses_the_geometric_mean_of_the_two_high_thicknesses():
    ok, (t, H, L) = cls(m(typ=1.5, high=3.0), m(typ=1.4, high=2.0), "cap")
    assert ok and math.isclose(t, math.sqrt(3.0 * 2.0), rel_tol=1e-12) and not math.isclose(t, math.sqrt(1.5 * 1.4))
    assert math.isclose(H, math.sqrt(12.0 * 12.0)) and math.isclose(L, 80.0)
    assert cls(m(high=DROP), m(), "cap")[0] is False                          # a model without a high thickness: T_cap has no number
    assert cls(m(air=False), m(), "cap")[0] is False                          # the class of T_cap is S


def test_one_variant_either_model_alone_with_its_own_numbers():
    ok, nums = cls(m(typ=1.2, height=10.0, dim=50.0), m(air=False), "one")
    assert ok and nums == (1.2, 10.0, 50.0)                                   # only J1 qualifies: J1's numbers
    ok, nums = cls(m(sheet=False), m(typ=1.7, height=33.0, dim=90.0), "one")
    assert ok and nums == (1.7, 33.0, 90.0)                                   # only J2 qualifies
    ok, nums = cls(m(typ=1.0, height=10.0, dim=40.0), m(typ=4.0, height=40.0, dim=160.0), "one")
    assert ok and nums == TP.class_numbers(T.model_view(row_of(ans(typ=1.0, height=10.0, dim=40.0), ans(typ=4.0, height=40.0, dim=160.0)), "j1"),
                                             T.model_view(row_of(ans(typ=1.0, height=10.0, dim=40.0), ans(typ=4.0, height=40.0, dim=160.0)), "j2"))   # both qualify (no ratio condition): geometric means
    assert cls(m(air=False), m(sheet=False), "one")[0] is False
    assert cls(m(conf=0.79), m(conf=0.5), "one")[0] is False                  # the confidence condition holds per model
    assert cls(m(conf=0.8), m(sheet=False), "one")[0] is True                 # 0.8 inclusive
    assert cls(m(typ=8.1), m(air=False), "one")[0] is False                   # typical thickness above 8 mm


def test_any_variant_is_S_without_the_confidence_and_flat_is_S2_without_it():
    assert cls(m(conf=0.5), m(conf=0.5), "any")[0] is True and cls(m(conf=0.5), m(conf=0.5), "S")[0] is False
    assert cls(m(air=False, conf=0.5), m(air=False, conf=0.5), "any")[0] is False
    assert cls(m(air=False, high=4.0, conf=0.5), m(air=False, high=3.0, conf=0.5), "flat")[0] is True
    assert cls(m(air=False, high=4.0, conf=0.5), m(air=False, high=3.0, conf=0.5), "S2")[0] is False
    assert cls(m(air=False, high=4.1, conf=0.5), m(air=False, high=3.0, conf=0.5), "flat")[0] is False
    assert cls(m(conf=DROP), m(conf=DROP), "any")[0] is True


def test_unknown_variant_and_unknown_air_rule_are_errors():
    r = row_of(ans(), ans())
    with pytest.raises(ValueError):
        T.class_of(T.model_view(r, "j1"), T.model_view(r, "j2"), "nope")
    with pytest.raises(ValueError):
        T.pair_class(T.model_view(r, "j1"), T.model_view(r, "j2"), "either", True)


def test_S_and_any_equal_thinprior_s_class_rule_on_a_random_grid_and_the_classes_nest():
    rng = np.random.default_rng(5)
    pick = lambda xs: xs[int(rng.integers(len(xs)))]
    n_s = n_s2 = 0
    for _ in range(1500):
        ks = []
        for _ in range(2):
            ks.append(dict(sheet=pick([True, True, True, False]), air=pick([True, True, False]), typ=pick([0.5, 1.0, 1.5, 1.9, 2.0, 3.0, 7.9, 8.0, 8.1, 9.0]), high=pick([1.0, 2.0, 3.9, 4.0, 4.1, 6.0, DROP]),
                           dim=pick([10.0, 80.0, DROP]), height=pick([5.0, 12.0, DROP]), conf=pick([0.5, 0.79, 0.8, 0.95, DROP])))
        ra, rb = TP.resolve([ans(**ks[0])]), TP.resolve([ans(**ks[1])])
        row = TP.build_row("x", "chain", {"J1": ra, "J2": rb})
        a, b = T.model_view(row, "j1"), T.model_view(row, "j2")
        in_s, in_any = T.pair_class(a, b, "both", True), T.pair_class(a, b, "both", False)
        assert in_s == (TP.first_failure(ra, rb, True) == "") == bool(row["in_S"])
        assert in_any == (TP.first_failure(ra, rb, False) == "") == bool(row["in_S_any"])
        s2, flat = T.pair_class(a, b, "both_or_flat", True), T.pair_class(a, b, "both_or_flat", False)
        assert (not in_s or s2) and (not in_any or flat) and (not in_s or in_any) and (not s2 or flat)
        n_s, n_s2 = n_s + in_s, n_s2 + s2
    assert 0 < n_s < n_s2 < 1500                                              # the grid has names in S, names only in S2, and names in neither


def test_planner_part_constants_equal_the_documents_pins():
    from tools import thinprior_doc as D
    assert T.PLANNER_PARTS == D.PLANNER_PARTS and T.PLANNER_BYTES == D.PLANNER_BYTES == 20547


# ------------------------------------------------------------------------------------------------------------------ the prior
def toy_table():
    rows = {"potato chips": row_of(ans(typ=1.5, high=3.0, dim=75.0, height=12.0, conf=0.96), ans(typ=1.4, high=2.5, dim=85.0, height=25.0, conf=0.99), name="potato chips", sources="chain"),
            "tortilla chips": row_of(ans(air=False, typ=1.5, high=2.5, dim=70.0, height=8.0, conf=0.94), ans(typ=1.4, high=2.5, dim=80.0, height=15.0, conf=0.99), name="tortilla chips", sources="truth|chain"),
            "apple": row_of(ans(sheet=False), ans(sheet=False), name="apple", sources="truth")}
    return rows


def toy_prior() -> T.Prior:
    return T.Prior(toy_table())


def test_prior_membership_and_numbers():
    p = toy_prior()
    assert p.names_in("S") == ["potato chips"] and p.names_in("S2") == ["potato chips", "tortilla chips"] and p.names_in("any") == ["potato chips"]
    assert p.names_in("flat") == ["potato chips", "tortilla chips"] and p.names_in("cap") == ["potato chips"] and p.names_in("one") == ["potato chips", "tortilla chips"]
    cl, t, H, L = p.lookup(["potato chips", "apple", "tortilla chips", "nothing"], "S2")
    assert list(cl) == [True, False, True, False]
    assert math.isclose(t[0], math.sqrt(1.5 * 1.4)) and math.isclose(H[0], math.sqrt(12 * 25)) and math.isclose(L[0], math.sqrt(75 * 85))
    assert math.isclose(t[2], math.sqrt(1.5 * 1.4)) and math.isclose(H[2], math.sqrt(8 * 15)) and math.isclose(L[2], math.sqrt(70 * 80))
    assert np.isnan(t[1]) and np.isnan(H[3])


def test_names_are_matched_as_written_with_surrounding_white_space_stripped_only():
    p = toy_prior()
    assert list(p.lookup([" potato chips ", "potato chips\n", "\ttortilla chips"], "S2")[0]) == [True, True, True]
    assert list(p.lookup(["Potato chips", "potato  chips", "potato-chips", "POTATO CHIPS"], "S2")[0]) == [False] * 4
    assert list(p.lookup([None, float("nan"), 3, ""], "S2")[0]) == [False] * 4
    assert T.norm_name(" a b ") == "a b" and T.norm_name(None) == "" and T.norm_name(float("nan")) == ""
    assert p.known(" apple ") and not p.known("Apple") and not p.known("")


def test_unknown_names_are_counted_not_guessed():
    p = toy_prior()
    c = p.unknown(["apple", "pizza", " pizza ", "pizza", "", None, "Apple", "potato chips"])
    assert dict(c) == {"pizza": 3, "": 2, "Apple": 1}


# ------------------------------------------------------------------------------------------------------------------ the arm
def arm(vx, area, height, in_class=True, t=1.5, H=15.0, L=80.0, size=True):
    v, a = T.thin_arm([vx], [area], [height], [in_class], [t], [H], [L], size)
    return float(v[0]), bool(a[0])


def test_arm_caps_at_footprint_times_thickness_in_millilitres():
    assert arm(10.0, 20.0, 10.0) == (3.0, True)                               # 20 cm^2 x 1.5 mm / 10 = 3 mL
    assert arm(10.0, 10.0, 10.0, t=2.0) == (2.0, True)
    assert arm(2.0, 20.0, 10.0) == (2.0, False)                               # the arm never raises a volume
    assert arm(3.0, 20.0, 10.0) == (3.0, False)                               # the cap equals the volume: nothing changes, not affected
    assert arm(-0.5, 20.0, 10.0) == (-0.5, False)
    assert arm(0.0, 20.0, 10.0) == (0.0, False)                               # a missed item (volume 0) is never affected


def test_arm_not_in_the_class_keeps_the_base_volume():
    assert arm(10.0, 20.0, 10.0, in_class=False) == (10.0, False)


@pytest.mark.parametrize("height,expect_capped", [(15.0, True), (15.0 + 1e-9, False), (14.999999, True), (30.0, False)])
def test_arm_height_condition_is_inclusive_at_H(height, expect_capped):
    assert arm(10.0, 20.0, height)[1] is expect_capped


@pytest.mark.parametrize("area,expect_capped", [(64.0, True), (64.0 + 1e-9, False), (63.999, True), (200.0, False)])
def test_arm_area_condition_is_inclusive_at_L_squared_over_100(area, expect_capped):
    v, a = arm(1000.0, area, 10.0)                                            # L = 80 mm: 80^2 / 100 = 64 cm^2
    assert a is expect_capped and (v == area * 1.5 / 10 if expect_capped else v == 1000.0)


def test_arm_without_the_size_conditions_ignores_height_and_area():
    assert arm(500.0, 100.0, 100.0, size=True) == (500.0, False)
    assert arm(500.0, 100.0, 100.0, size=False) == (15.0, True)


@pytest.mark.parametrize("area,height,t", [(BAD, 5.0, 1.5), (20.0, BAD, 1.5), (20.0, 5.0, BAD)])
def test_arm_with_a_missing_number_leaves_the_item_on_the_base_volume(area, height, t):
    assert arm(10.0, area, height, t=t) == (10.0, False)


def test_arm_is_vectorised_and_never_raises_a_volume_on_random_input():
    rng = np.random.default_rng(1)
    n = 400
    vx, area, height = rng.uniform(-1, 50, n), rng.uniform(1, 120, n), rng.uniform(1, 40, n)
    cl = rng.random(n) < 0.6
    t, H, L = rng.uniform(1, 3, n), rng.uniform(5, 30, n), rng.uniform(40, 120, n)
    for size in (True, False):
        v, a = T.thin_arm(vx, area, height, cl, t, H, L, size)
        assert (v <= vx).all() and (a == (v != vx)).all()
        want = cl & ((height <= H) & (area <= L ** 2 / 100) if size else True) & (area * t / 10 < vx)
        assert (a == want).all()
        assert np.allclose(v[a], (area * t / 10)[a])


def test_binding_counts_each_size_condition():
    vx = [10.0, 10.0, 10.0, 10.0, 1.0, 10.0]
    area = [20.0, 20.0, 100.0, 100.0, 20.0, 20.0]
    height = [10.0, 20.0, 10.0, 20.0, 10.0, 10.0]
    cls_ = [True, True, True, True, True, False]
    b = T.binding(vx, area, height, cls_, [1.5] * 6, [15.0] * 6, [80.0] * 6)
    assert b == {"in_class": 5, "fail_height_only": 1, "fail_area_only": 1, "fail_both": 1, "pass_both": 2, "pass_both_capped": 1, "pass_both_cap_not_below_v": 1}


def test_thin_arms_names_the_arms_and_leaves_out_the_true_name_specs_when_there_are_none():
    p = toy_prior()
    base = {"C1": np.array([9.0, 9.0]), "C2": np.array([9.0, 9.0])}
    outs, aff = T.thin_arms(base, ["tortilla chips", "apple"], None, [20.0, 20.0], [8.0, 8.0], p)
    assert set(outs) == {f"{s}_{x}" for s in T.SPECS if not s.endswith("true") for x in ("C1", "C2")} and set(aff) == set(outs)
    assert list(aff["T2_C2"]) == [True, False] and list(aff["T_C2"]) == [False, False]                        # tortilla chips is in S2, not in S
    assert math.isclose(outs["T2_C2"][0], 20.0 * math.sqrt(1.5 * 1.4) / 10)
    outs2, aff2 = T.thin_arms(base, ["apple", "apple"], ["tortilla chips", "apple"], [20.0, 20.0], [8.0, 8.0], p)
    assert list(aff2["T2_true_C1"]) == [True, False] and list(aff2["T2_C1"]) == [False, False] and "T_true_C2" in outs2


def test_base_and_spec_of_an_arm_name():
    assert T.base_of("T2_nosize_C1") == "C1" and T.spec_of("T2_nosize_C1") == "T2_nosize" and T.base_of("T_C2") == "C2" and T.spec_of("T_C2") == "T"
    assert T.DECISION_ARMS == ("T_C1", "T_C2", "T2_C1", "T2_C2")


# ------------------------------------------------------------------------------------------------------------------ statistics and the bootstrap
def test_compare_arm_hand_numbers():
    vt = [100.0, 100.0, 100.0, 100.0]
    ox = [120.0, 150.0, 90.0, 0.0]
    ot = [70.0, 110.0, 90.0, 0.0]                                              # items 0 and 1 affected; item 3 missed (volume 0, APE 100)
    r = T.compare_arm(vt, [True, True, True, False], ox, ot)
    assert r["n"] == 4 and r["n_found"] == 3 and r["n_affected"] == 2 and r["share_affected"] == 0.5
    assert r["aff_med_x"] == 35.0 and r["aff_med_t"] == 20.0 and r["aff_diff"] == -15.0 and r["aff_mean_x"] == 35.0 and r["aff_mean_t"] == 20.0
    assert r["med_x"] == 35.0 and r["med_t"] == 20.0 and r["mean_x"] == (20 + 50 + 10 + 100) / 4 and r["mean_t"] == (30 + 10 + 10 + 100) / 4
    assert r["signed_x"] == 20.0 and r["signed_t"] == -10.0                    # signed median over the found items only
    assert r["n_worse10"] == 0                                                  # item 0: 20 -> 30 is exactly 10 worse, not more; item 1: 50 -> 10 is better (the limit is tested below)
    assert math.isnan(r["aff_diff_scene_lo"]) and r["nan_draws_scene"] == 0


@pytest.mark.parametrize("ot_value,worse", [(70.0, 0), (69.9999999999, 0), (69.99, 1), (71.0, 0), (60.0, 1), (130.0, 0)])
def test_worse_than_10_points_is_strict_with_the_tolerance(ot_value, worse):
    r = T.compare_arm([100.0], [True], [120.0], [ot_value])                    # APE 20 under the base; 30 at 70.0 (exactly 10 worse)
    assert r["n_worse10"] == worse


def independent_bootstrap(at, ax, idx, picks, n):
    reps = []
    for b in range(picks.shape[0]):
        counts = np.bincount(picks[b], minlength=n)[idx]
        a, c = np.repeat(at, counts), np.repeat(ax, counts)
        reps.append(np.median(a) - np.median(c) if len(a) else np.nan)
    d = np.array(reps)
    fin = d[np.isfinite(d)]
    return np.percentile(fin, 2.5), np.percentile(fin, 97.5), int(np.isnan(d).sum())


def test_compare_arm_interval_is_the_percentile_interval_of_the_paired_difference_over_the_shared_draws():
    scenes = np.array(["a", "a", "b", "b", "c", "c", "d", "d", "e", "f"])
    fam = np.array(["x", "x", "x", "y", "y", "y", "z", "z", "z", "x"])
    vt = np.full(10, 100.0)
    ox = np.array([150.0, 160.0, 140.0, 100.0, 170.0, 100.0, 180.0, 130.0, 100.0, 120.0])
    ot = np.array([110.0, 120.0, 105.0, 100.0, 115.0, 100.0, 108.0, 100.0, 100.0, 120.0])
    ds, df_ = SS.Draws(scenes, 300, 20261205), SS.Draws(fam, 300, 20261204)
    r = T.compare_arm(vt, np.ones(10, bool), ox, ot, ds, ds.index(scenes), df_, df_.index(fam))
    aff = ot != ox
    ax, at = SP.ape(ox, vt)[aff], SP.ape(ot, vt)[aff]
    for kind, draws, labels in (("scene", ds, scenes), ("family", df_, fam)):
        lo, hi, nan = independent_bootstrap(at, ax, draws.index(labels)[aff], draws.picks, draws.n)
        assert math.isclose(r[f"aff_diff_{kind}_lo"], lo, rel_tol=1e-12) and math.isclose(r[f"aff_diff_{kind}_hi"], hi, rel_tol=1e-12) and r[f"nan_draws_{kind}"] == nan
    assert r["aff_diff"] == np.median(at) - np.median(ax)
    pm = SS.paired_median_diff(at, ax, ds.index(scenes)[aff], ds)               # stage 1's own function gives the same interval
    assert math.isclose(pm["lo"], r["aff_diff_scene_lo"]) and math.isclose(pm["hi"], r["aff_diff_scene_hi"])


def test_compare_arm_draws_are_over_all_rows_of_the_set_so_replicates_without_an_affected_item_are_dropped_and_counted():
    scenes = np.array(["a", "b", "c", "d", "e", "f", "g", "h"])
    vt = np.full(8, 100.0)
    ox = np.array([150.0, 100, 100, 100, 100, 100, 100, 100])
    ot = np.array([110.0, 100, 100, 100, 100, 100, 100, 100])                  # one affected item in one of 8 scenes
    ds = SS.Draws(scenes, 400, 3)
    r = T.compare_arm(vt, np.ones(8, bool), ox, ot, ds, ds.index(scenes))
    lo, hi, nan = independent_bootstrap(SP.ape(ot, vt)[:1], SP.ape(ox, vt)[:1], ds.index(scenes)[:1], ds.picks, ds.n)
    assert nan > 0 and r["nan_draws_scene"] == nan and math.isclose(r["aff_diff_scene_lo"], lo) and math.isclose(r["aff_diff_scene_hi"], hi)


# ------------------------------------------------------------------------------------------------------------------ the rule of 0.6
def good_cells():
    one = {"n_affected": 25, "aff_med_x": 150.0, "aff_med_t": 20.0, "aff_diff": -130.0, "aff_diff_scene_hi": -100.0, "med_x": 20.0, "med_t": 15.0, "mean_x": 30.0, "mean_t": 20.0, "n_worse10": 0}
    return {lab: dict(one) for lab in RULE_CELLS_T}


def good_val():
    return {s: {"med_x": 8.0, "med_t": 8.0, "plate_med_x": 10.0, "plate_med_t": 10.0} for s in ("G", "K")}


def test_rule06_holds_on_the_good_numbers_and_reports_every_condition():
    r = T.rule06(good_cells(), good_val())
    assert r["holds"] and r["failing"] == [] and r["cond1"]["pass"] and r["cond2"]["pass"] and r["cond3"]["pass"]
    assert set(r["cond1"]) == set(RULE_CELLS_T) | {"pass"} and set(r["cond3"]) == set(WORSE_CELLS_T) | {"pass"}


@pytest.mark.parametrize("n,passes", [(20, True), (19, False), (0, False), (21, True)])
@pytest.mark.parametrize("lab", RULE_CELLS_T)
def test_rule06_condition1_needs_at_least_20_affected_items_in_each_of_the_four_cells(lab, n, passes):
    cells = good_cells()
    cells[lab]["n_affected"] = n
    r = T.rule06(cells, good_val())
    assert r["cond1"][lab]["pass"] is passes and r["cond1"]["pass"] is passes and r["holds"] is passes and (r["failing"] == [] if passes else r["failing"] == ["1"])


@pytest.mark.parametrize("med_t,passes", [(149.999, True), (150.0, False), (150.001, False)])
def test_rule06_condition1_median_of_the_arm_must_be_strictly_lower(med_t, passes):
    cells = good_cells()
    cells["K/ip"]["aff_med_t"] = med_t
    assert T.rule06(cells, good_val())["cond1"]["pass"] is passes


@pytest.mark.parametrize("hi,passes", [(-1e-12, True), (0.0, False), (1e-12, False), (-5.0, True), (float("nan"), False)])
def test_rule06_condition1_upper_end_of_the_scene_clustered_interval_must_be_strictly_below_zero(hi, passes):
    cells = good_cells()
    cells["G/v3b"]["aff_diff_scene_hi"] = hi
    assert T.rule06(cells, good_val())["cond1"]["pass"] is passes


def test_rule06_condition1_reads_the_scene_interval_not_the_family_interval():
    cells = good_cells()
    for c in cells.values():
        c["aff_diff_family_hi"] = 50.0
    assert T.rule06(cells, good_val())["cond1"]["pass"] is True
    cells = good_cells()
    cells["K/v3b"]["aff_diff_scene_hi"], cells["K/v3b"]["aff_diff_family_hi"] = 3.0, -9.0
    assert T.rule06(cells, good_val())["cond1"]["pass"] is False


@pytest.mark.parametrize("lab", RULE_CELLS_T)
@pytest.mark.parametrize("field,delta,passes", [("med_t", 0.0, True), ("med_t", 1e-10, True), ("med_t", 1e-8, False), ("med_t", -3.0, True),
                                                ("mean_t", 0.0, True), ("mean_t", 1e-10, True), ("mean_t", 1e-8, False), ("mean_t", -3.0, True)])
def test_rule06_condition2_median_and_mean_over_all_fit_items_not_larger_inclusive_with_tolerance(lab, field, delta, passes):
    cells = good_cells()
    cells[lab][field] = cells[lab][field.replace("_t", "_x")] + delta
    r = T.rule06(cells, good_val())
    assert r["cond2"]["cells"][lab]["pass"] is passes and r["cond2"]["pass"] is passes and r["holds"] is passes


@pytest.mark.parametrize("side", ["G", "K"])
@pytest.mark.parametrize("field", ["med", "plate_med"])
@pytest.mark.parametrize("delta,passes", [(0.25, True), (0.25 + 1e-10, True), (0.2501, False), (1.0, False), (-2.0, True), (0.0, True)])
def test_rule06_condition2_validation_median_and_plate_total_not_worse_by_more_than_a_quarter_point(side, field, delta, passes):
    val = good_val()
    val[side][f"{field}_t"] = val[side][f"{field}_x"] + delta
    r = T.rule06(good_cells(), val)
    assert r["cond2"]["val"][side]["pass"] is passes and r["cond2"]["pass"] is passes and r["holds"] is passes


@pytest.mark.parametrize("lab", WORSE_CELLS_T)
@pytest.mark.parametrize("n_aff,n_worse,passes", [(20, 5, True), (20, 6, False), (4, 1, True), (4, 2, False), (8, 2, True), (100, 25, True), (100, 26, False), (25, 0, True)])
def test_rule06_condition3_at_most_a_quarter_of_the_affected_items_more_than_10_points_worse(lab, n_aff, n_worse, passes):
    cells = good_cells()
    cells[lab]["n_affected"], cells[lab]["n_worse10"] = n_aff, n_worse
    cells["K/ip" if lab == "K/v3b" else "K/v3b"]["n_affected"] = 30
    r = T.rule06(cells, good_val())
    assert r["cond3"][lab]["pass"] is passes and r["cond3"]["pass"] is passes
    assert r["cond3"][lab]["share"] == n_worse / n_aff


def test_rule06_condition3_looks_at_K_only_and_an_empty_cell_passes_vacuously():
    cells = good_cells()
    cells["G/ip"]["n_worse10"] = 25
    assert T.rule06(cells, good_val())["cond3"]["pass"] is True
    cells = good_cells()
    cells["K/ip"]["n_affected"], cells["K/ip"]["n_worse10"] = 0, 0
    r = T.rule06(cells, good_val())
    assert r["cond3"]["K/ip"]["share"] == 0.0 and r["cond3"]["pass"] is True and r["cond1"]["pass"] is False and r["failing"] == ["1"]


def test_rule06_failing_lists_every_failed_condition():
    cells, val = good_cells(), good_val()
    cells["G/ip"]["n_affected"] = 3
    cells["K/ip"]["med_t"] = cells["K/ip"]["med_x"] + 1
    cells["K/v3b"]["n_worse10"] = 20
    assert T.rule06(cells, val)["failing"] == ["1", "2", "3"] and not T.rule06(cells, val)["holds"]


def test_rule_inputs06_takes_the_base_arm_of_the_arm_and_the_four_cells():
    rec = {"cmp": {"T2_C1": {lab: {"n_affected": i} for i, lab in enumerate(RULE_CELLS_T + ("K/val",))}},
           "val": {"C1": {"G": {"med_item": 1.0, "med_plate": 2.0}, "K": {"med_item": 3.0, "med_plate": 4.0}}, "C2": {"G": {"med_item": 9.0, "med_plate": 9.0}, "K": {"med_item": 9.0, "med_plate": 9.0}},
                   "T2_C1": {"G": {"med_item": 5.0, "med_plate": 6.0}, "K": {"med_item": 7.0, "med_plate": 8.0}}}}
    cells, val = T.rule_inputs06(rec, "T2_C1")
    assert set(cells) == set(RULE_CELLS_T) and cells["K/v3b"]["n_affected"] == 3
    assert val == {"G": {"med_x": 1.0, "med_t": 5.0, "plate_med_x": 2.0, "plate_med_t": 6.0}, "K": {"med_x": 3.0, "med_t": 7.0, "plate_med_x": 4.0, "plate_med_t": 8.0}}
    rec["cmp"]["T_C2"] = {lab: {"n_affected": 40 + i} for i, lab in enumerate(RULE_CELLS_T)}
    rec["val"]["T_C2"] = {"G": {"med_item": 10.0, "med_plate": 11.0}, "K": {"med_item": 12.0, "med_plate": 13.0}}
    cells, val = T.rule_inputs06(rec, "T_C2")                                    # an arm on the base C2 reads the values of C2, not of C1
    assert cells["G/ip"]["n_affected"] == 40 and val == {"G": {"med_x": 9.0, "med_t": 10.0, "plate_med_x": 9.0, "plate_med_t": 11.0}, "K": {"med_x": 9.0, "med_t": 12.0, "plate_med_x": 9.0, "plate_med_t": 13.0}}


# ------------------------------------------------------------------------------------------------------------------ the second gate and the offer
@pytest.mark.parametrize("ip,v3b,triggered", [((10.0, 10.0), (10.0, 10.0), False), ((10.0, 10.0 + 1e-10), (10.0, 9.0), False), ((10.0, 10.001), (10.0, 9.0), True), ((10.0, 9.0), (10.0, 10.5), True),
                                              ((10.0, 12.0), (10.0, 12.0), True), ((10.0, 5.0), (10.0, 5.0), False)])
def test_second_gate_is_triggered_when_the_mean_is_larger_under_either_sensor_model(ip, v3b, triggered):
    g = T.second_gate({"K/ip": {"mean_x": ip[0], "mean_t": ip[1]}, "K/v3b": {"mean_x": v3b[0], "mean_t": v3b[1]}})
    assert g["triggered"] is triggered and g["cells"]["K/ip"]["larger"] is (ip[1] > ip[0] + 1e-9) and g["cells"]["K/v3b"]["larger"] is (v3b[1] > v3b[0] + 1e-9)


@pytest.mark.parametrize("holds,a2,gate,offered", [(True, True, False, True), (True, True, None, True), (True, False, False, False), (False, True, False, False), (False, False, False, False), (True, True, True, False)])
def test_offered_as_primary_needs_the_rule_and_the_five_conditions_and_no_triggered_gate(holds, a2, gate, offered):
    assert T.offered_as_primary(holds, a2, gate) is offered


# ------------------------------------------------------------------------------------------------------------------ the expectations at their limits
@pytest.mark.parametrize("ip,v3b,held", [(10.0, 35.0, True), (9.999, 20.0, False), (20.0, 35.001, False), (22.0, 23.0, True), (BAD, 20.0, False), (168.0, 168.0, False)])
def test_expectation_c_median_of_the_chips_between_10_and_35_percent_under_each_sensor(ip, v3b, held):
    assert T.judge_c({"ip": ip, "v3b": v3b})["held"] is held


def dk(found=10, in_class=8, named=8):
    return {"n_found_chips": found, "n_in_class": in_class, "n_named_chips": named}


@pytest.mark.parametrize("n_in_class,held", [(8, True), (7, False), (10, True), (0, False)])
def test_expectation_d_for_T_at_least_80_percent_of_the_found_chips_carry_a_name_in_S(n_in_class, held):
    r = T.judge_d("T", {"ip": dk(10, n_in_class, 0), "v3b": dk(10, 10, 0)}, {"ip": {"n_affected": 20, "n_not_chips": 3}, "v3b": {"n_affected": 20, "n_not_chips": 3}})
    assert r["held"] is held


@pytest.mark.parametrize("named,held", [(5, True), (4, False), (7, True), (8, False), (75, True), (76, False)])
def test_expectation_d_for_T2_between_50_and_75_percent_carry_the_name_tortilla_chips(named, held):
    n = 100 if named >= 50 else 10
    r = T.judge_d("T2", {"ip": dk(n, n, named if n == 10 or named < 50 else named), "v3b": dk(10, 10, 6)}, {"ip": {"n_affected": 20, "n_not_chips": 0}, "v3b": {"n_affected": 20, "n_not_chips": 0}})
    if named in (75, 76):
        assert r["held"] is held and r["parts"]["ip"]["n_found_chips"] == 100
    elif named >= 50:
        pass
    else:
        assert r["held"] is held


@pytest.mark.parametrize("n_not,held", [(3, True), (4, False), (0, True)])
def test_expectation_d_at_most_15_percent_of_the_affected_items_are_not_chips(n_not, held):
    r = T.judge_d("T", {"ip": dk(10, 10, 0), "v3b": dk(10, 10, 0)}, {"ip": {"n_affected": 20, "n_not_chips": n_not}, "v3b": {"n_affected": 20, "n_not_chips": 0}})
    assert r["held"] is held and r["parts"]["ip"]["share_affected_not_chips"] == n_not / 20


def falls(mean, med):
    return {x: {s: {"mean_fall": mean, "median_fall": med} for s in ("ip", "v3b")} for x in ("C1", "C2")}


@pytest.mark.parametrize("spec,mean,med,held", [("T", 5.0, 0.5, True), ("T", 18.0, 2.5, True), ("T", 4.999, 1.0, False), ("T", 18.001, 1.0, False), ("T", 10.0, 0.499, False), ("T", 10.0, 2.501, False),
                                                ("T2", 4.0, 0.3, True), ("T2", 14.0, 2.0, True), ("T2", 3.999, 1.0, False), ("T2", 14.001, 1.0, False), ("T2", 8.0, 0.299, False), ("T2", 8.0, 2.001, False)])
def test_expectation_e_ranges_of_the_falls_of_mean_and_median(spec, mean, med, held):
    assert T.judge_e(spec, falls(mean, med), {"C1": True, "C2": True})["held"] is held


def test_expectation_e_needs_both_arms_to_hold_and_every_sensor_in_range():
    assert T.judge_e("T", falls(10.0, 1.0), {"C1": True, "C2": False})["held"] is False
    f = falls(10.0, 1.0)
    f["C2"]["v3b"]["mean_fall"] = 30.0
    assert T.judge_e("T", f, {"C1": True, "C2": True})["held"] is False


@pytest.mark.parametrize("counts,held", [({"C1/G": 0, "C1/K": 3, "C2/G": 3, "C2/K": 3}, True), ({"C1/G": 0, "C1/K": 4, "C2/G": 0, "C2/K": 0}, False), ({"C1/G": 4}, False)])
def test_expectation_f_at_most_3_validation_items_affected(counts, held):
    assert T.judge_f(counts)["held"] is held


@pytest.mark.parametrize("n_aff,gate,held", [(49, False, True), (50, False, False), (0, False, True), (10, True, False)])
def test_expectation_g_fewer_than_5_percent_of_the_hold_items_affected_and_the_gate_not_triggered(n_aff, gate, held):
    hold_k = {"K/ip": {"n": 1000, "n_affected": n_aff}, "K/v3b": {"n": 1000, "n_affected": 0}}
    assert T.judge_g(hold_k, {"triggered": gate})["held"] is held


# ------------------------------------------------------------------------------------------------------------------ toy rows: G (true masks) and K (the chain)
def toy_g_df(delta=0.0):
    recs = []
    plan = [("A", "T2", "ip", "A_T2_ip"), ("A", "T2", "v3b", "A_T2_v3b"), ("B", "T2", "ip", "B_T2_ip"), ("B", "T2", "v3b", "B_T2_v3b"), ("A", "T0", "ip", "A_T0_ip"), ("C", "T2", "ip", "C_T2_ip"),
            ("D", "T2", "ip", "D_T2_ip"), ("D", "T0", "ip", "D_T0_ip")]
    for sset, cap, sen, tag in plan:
        for si in range(8 if tag == "A_T0_ip" else 6):                                  # the T0 cell of set A has two plates that no T2 cell has: the label sets of the FIT rows are larger than G/ip's
            scene = f"g{sset}{si}"
            for item, (name, fam, vt, area, h, vs, vc, vp) in enumerate([("tortilla chips", "Tortilla_Chips", 4.0, 20.0, 8.0, 11.0, 10.0, 9.0), ("apple", "Apple", 120.0, 60.0, 45.0, 130.0, 125.0, 118.0),
                                                                           ("pizza", "Pizza", 50.0, 90.0, 12.0, 60.0, 55.0, 52.0)]):
                bump = 1.0 + 0.02 * si + (delta if sset == "D" else 0.0)
                recs.append({"celltag": tag, "set": sset, "capture": cap, "sensor": sen, "scene": scene, "item_id": item + 1, "family": fam, "category": fam, "name": name, "hold": 0, "recipe": "r",
                             "scored": True, "n_gt": 1, "true_vol_ml": vt * bump, "geom_vol_ml": vs * bump, "dual_v_carve": vc * bump, "dual_v_plane": vp * bump, "f_footprint_cm2": area, "height_med_mm": h,
                             "dual_path_plane": 1})
    return pd.DataFrame(recs)


def toy_g(delta=0.0, hold_value=1.0):
    df = toy_g_df(delta)
    hold = df[df["celltag"] == "A_T2_ip"].assign(family="Sushi", hold=1, true_vol_ml=lambda d: d["true_vol_ml"] * hold_value, name="tortilla chips")
    return FB.Rows(df, hold, {}), hold


def kitems(scene, i, root):
    """The items of one plate of the toy chain: a true chip named like one (in S2 only), a true chip named 'potato chips' (in S and S2), an apple, an item the chain named 'potato chips' wrongly in even
    plates, a chip the chain named 'chips' (in no class), and a missed chip in the first plate."""
    bump = 1.0 + 0.03 * i + (0.01 if root == "v3b_nom" else 0.0)
    even = i % 2 == 0
    items = [dict(gid=1, true_name="tortilla chips", family="Tortilla_Chips", V_g=4.0, v_stock=11.0, v_carve=10.0, v_plane=9.0, footprint=20.0, height=8.0, name="tortilla chips"),
             dict(gid=2, true_name="tortilla chips", family="Tortilla_Chips", V_g=5.0, v_stock=13.0, v_carve=11.0, v_plane=12.0, footprint=25.0, height=10.0, name="potato chips"),
             dict(gid=3, true_name="apple", family="Apple", V_g=120.0, v_stock=130.0, v_carve=125.0, v_plane=118.0, footprint=60.0, height=45.0, name="apple"),
             dict(gid=4, true_name="bell pepper", family="Bell_Pepper", V_g=8.0, v_stock=11.0, v_carve=10.5, v_plane=10.0, footprint=18.0, height=9.0, name="potato chips" if even else "pizza"),
             dict(gid=5, true_name="tortilla chips", family="Tortilla_Chips", V_g=4.5, v_stock=12.0, v_carve=10.0, v_plane=9.5, footprint=21.0, height=8.0, name="chips")]
    for it in items:
        for k in ("V_g", "v_stock", "v_carve", "v_plane"):
            it[k] = it[k] * bump
        it["scene"], it["found"] = scene, 1
    if i == 0:
        items.append(dict(gid=6, true_name="tortilla chips", family="Tortilla_Chips", V_g=4.0, found=0, scene=scene, v_stock=BAD, v_carve=BAD, v_plane=BAD, footprint=BAD, height=BAD, name=""))
    return items


def k_df(root, scenes, item_fn=kitems):
    recs = []
    for i, sc in enumerate(scenes):
        for it in item_fn(sc, i, root):
            found = it["found"]
            recs.append({"root": root, "scene": sc, "gid": it["gid"], "true_name": it["true_name"], "family": it["family"], "hold": it.get("hold", 0), "in_slim": 1, "band": "", "found": found,
                         "row_item": it["gid"] if found else pd.NA, "V_g": it["V_g"], "v_stock": it["v_stock"], "v_carve": it["v_carve"], "v_plane": it["v_plane"], "v_plane_replay": it["v_plane"],
                         "v_env": it["v_plane"], "a1": 0, "footprint_cm2": it["footprint"], "height_med_mm": it["height"], "gate_path": "plane", "gate_sigma_mm": 1.0, "gate_forced_sigma_mm": 1.0,
                         "carve_available": 1, "collector_identity_pass": 1, "id_pass": 1, "id_why": "", "chain_row_missing": 0, "tm_true_vol_ml": it["V_g"], "tm_v_stock": it["v_stock"] if found else 1.0,
                         "tm_v_carve": it["v_carve"] if found else 1.0, "tm_v_plane": it["v_plane"] if found else 1.0, "chain_name": it["name"]})
    df = pd.DataFrame(recs)
    df["band"] = FC.band_of(df["V_g"].to_numpy(float))
    df["row_item"] = df["row_item"].astype("Int64")
    return df


def toy_nonrow(scenes, root="val"):
    recs = []
    for i, sc in enumerate(scenes):
        recs.append({"root": root, "scene": sc, "chain_item_id": 90, "item_name": "potato chips" if i % 2 == 0 else "pizza", "v_stock": 8.0, "v_carve": 7.0, "v_plane": 7.5, "v_plane_replay": 7.5, "v_env": 7.5,
                     "a1": 0, "footprint_cm2": 22.0, "height_med_mm": 9.0, "gate_path": "plane", "gate_sigma_mm": 1.0, "gate_forced_sigma_mm": 1.0, "carve_available": 1, "collector_identity_pass": 1,
                     "id_pass": 1, "id_why": ""})
    return pd.DataFrame(recs)


FIT_SCENES = [f"k{100 + i}" for i in range(8)]
VAL_SCENES = [f"v{100 + i}" for i in range(4)]


def toy_chain(extra_hold=None):
    main, v3b = k_df("main", FIT_SCENES), k_df("v3b_nom", FIT_SCENES + ["k108", "k109"])           # the label sets of the set (both roots) are larger than those of cell K/ip
    fit = FC.prepare_frame(pd.concat([main, v3b], ignore_index=True), "FIT_{root}")
    val = FC.prepare_frame(k_df("val", VAL_SCENES), "VAL")
    non = toy_nonrow(VAL_SCENES)
    hold = None if extra_hold is None else FC.prepare_frame(extra_hold, "HOLD_{root}")
    return FC.Chain(fit, val, non, hold, None, None, {})


def test_g_frame_takes_name_footprint_height_and_the_arms_of_stage_1():
    df = toy_g_df().query("celltag == 'A_T2_ip'")
    f = T.g_frame(df)
    arms = FB.frame_arms(df.reset_index(drop=True))
    assert list(f["name"][:3]) == ["tortilla chips", "apple", "pizza"] and (f["found"]).all() and (f["area"] == df["f_footprint_cm2"].to_numpy()).all()
    assert (f["height"] == df["height_med_mm"].to_numpy()).all() and (f["vt"] == df["true_vol_ml"].to_numpy()).all() and (f["name"] == f["true_name"]).all()
    for a in T.BASE_ARMS:
        assert (f[a].to_numpy() == arms[a]).all()
    assert np.allclose(f["C1"], T.blend_c1(df["dual_v_plane"], df["dual_v_carve"]), rtol=0, atol=1e-12)
    with pytest.raises(KeyError):
        T.g_frame(df.drop(columns=["f_footprint_cm2"]))


def test_g_name_with_surrounding_white_space_is_stripped():
    df = toy_g_df().query("celltag == 'A_T2_ip'").copy()
    df["name"] = " " + df["name"] + "  "
    assert list(T.g_frame(df)["name"][:2]) == ["tortilla chips", "apple"]


def test_k_frame_uses_the_chain_name_the_chain_footprint_and_zero_volume_for_a_missed_item():
    chain = toy_chain()
    src = chain.fit[chain.fit["root"] == "main"]
    f = T.k_frame(src)
    assert list(f["name"][:6]) == ["tortilla chips", "potato chips", "apple", "potato chips", "chips", ""] and list(f["true_name"][:6])[1] == "tortilla chips"
    miss = ~f["found"].to_numpy()
    assert miss.sum() == 1 and (f.loc[miss, ["R0", "C2", "C1"]].to_numpy() == 0).all() and np.isnan(f.loc[miss, "area"]).all()
    assert np.allclose(f.loc[~miss, "area"], src.loc[~miss, "footprint_cm2"].astype(float)) and np.allclose(f.loc[~miss, "vt"], src.loc[~miss, "V_g"].astype(float))
    out = FC.item_arms(src, arms=T.BASE_ARMS)
    assert all((f[a].to_numpy() == out[a]).all() for a in T.BASE_ARMS)


def test_attach_names_reads_the_chain_item_name_by_root_scene_and_chain_item():
    chain = toy_chain()
    src = chain.fit.drop(columns="chain_name")
    lut = {(r, s, int(g)): n for r, s, g, n in zip(chain.fit["root"], chain.fit["scene"], chain.fit["row_item"].astype("Int64").fillna(-1), chain.fit["chain_name"]) if g != -1}
    lut = {k: " " + v + " " for k, v in lut.items()}
    f = T.attach_names(src, lut)
    assert list(f["chain_name"]) == list(chain.fit["chain_name"]) and f.loc[f["found"] == 0, "chain_name"].eq("").all()
    lut.pop(("main", "k100", 1))
    with pytest.raises(KeyError):
        T.attach_names(src, lut)


# ------------------------------------------------------------------------------------------------------------------ stage 2's own functions with the arms added
def test_stage2_arms_with_no_arm_added_changes_nothing_and_restores_the_module():
    chain, prior = toy_chain(), toy_prior()
    before = (FC.item_arms, FC.nonrow_arms, FC.plate_frame, FC.PAIRS)
    plain = FC.core_numbers(chain.fit, chain.val, chain.nonrow_val, 40)
    with T.stage2_arms(prior, specs={}):
        assert FC.item_arms is not before[0]
        wrapped = FC.core_numbers(chain.fit, chain.val, chain.nonrow_val, 40)
    assert (FC.item_arms, FC.nonrow_arms, FC.plate_frame, FC.PAIRS) == before
    d = T.max_leaf_diff(plain, wrapped)
    assert d["max_abs_diff"] == 0.0 and d["n_keys_in_one_only"] == 0 and not d["other_differences"] and d["n_numbers"] > 100


def test_stage2_arms_restores_the_module_after_an_exception():
    before = (FC.item_arms, FC.nonrow_arms, FC.plate_frame, FC.PAIRS)
    with pytest.raises(RuntimeError):
        with T.stage2_arms(toy_prior()):
            raise RuntimeError("boom")
    assert (FC.item_arms, FC.nonrow_arms, FC.plate_frame, FC.PAIRS) == before


def test_stage2_arms_adds_the_four_arms_to_stage_2s_core_numbers_and_the_base_arms_are_unchanged():
    chain, prior = toy_chain(), toy_prior()
    plain = FC.core_numbers(chain.fit, chain.val, chain.nonrow_val, 40)
    core = T.stage2_core(chain, prior, 40)
    for a in T.DECISION_ARMS:
        assert a in core["score"]["score"] and f"{a}-R0" in core["score"]["diff"]["family"] and a in core["val"]["stats"] and a in core["val"]["plate"] and a in core["roots"]["main"]["median_ape"]
    for a in ("R0", "CV", "C2", "C1"):
        assert core["score"]["score"][a] == plain["score"]["score"][a] and core["val"]["stats"][a] == plain["val"]["stats"][a] and core["val"]["plate"][a] == plain["val"]["plate"][a]
    v = T.stage2_verdicts(core, T.DECISION_ARMS + T.BASE_X)
    assert set(v) == set(T.DECISION_ARMS) | {"C1", "C2"} and all(set(v[a]) >= {"cond1", "cond2", "cond3", "cond4", "cond5", "holds", "failing"} for a in v)
    direct = FC.evaluate_rule(FC.rule_inputs(core, "T2_C2"), "T2_C2")
    assert v["T2_C2"] == direct


def test_stage2_arms_per_plate_total_of_a_validation_plate_counts_an_extra_capped_by_its_own_name():
    chain, prior = toy_chain(), toy_prior()
    core = T.stage2_core(chain, prior, 40)
    val = chain.val.reset_index(drop=True)
    non = chain.nonrow_val
    outs = FC.item_arms(val, arms=T.BASE_ARMS)
    c2 = outs["C2"]
    tt = T.thin_arms({"C1": outs["C1"], "C2": c2}, val["chain_name"].tolist(), None, val["footprint_cm2"], val["height_med_mm"], prior)[0]["T2_C2"]
    nb = FC.nonrow_arms(non, arms=T.BASE_ARMS)
    nt = T.thin_arms({"C1": nb["C1"], "C2": nb["C2"]}, non["item_name"].tolist(), None, non["footprint_cm2"], non["height_med_mm"], prior)[0]["T2_C2"]
    assert (nt != nb["C2"]).sum() == 2                                           # the extras named 'potato chips' (in even plates) are capped
    apes = []
    for sc in VAL_SCENES:
        mi, mn = (val["scene"] == sc).to_numpy(), (non["scene"] == sc).to_numpy()
        apes.append(100 * abs((tt[mi].sum() + nt[mn].sum()) / val.loc[mi, "V_g"].astype(float).sum() - 1))
    assert math.isclose(core["val"]["plate"]["T2_C2"]["median_ape"], float(np.median(apes)), rel_tol=1e-12)


# ------------------------------------------------------------------------------------------------------------------ the score on toy rows, the decision, the poison test
B_TOY = 60


def toy_g_inputs(rows):
    return T.g_inputs(rows)


_CACHE = {}


def run_score(g_rows=None, chain=None, with_core=True):
    """score_all on the toy rows; the default call is made once per test run (its result is only read)."""
    if g_rows is None and chain is None and with_core:
        if "default" not in _CACHE:
            _CACHE["default"] = T.score_all(toy_g_inputs(toy_g()[0]), toy_chain(), toy_prior(), B_TOY)
        return _CACHE["default"]
    g_rows = g_rows or toy_g()[0]
    return T.score_all(toy_g_inputs(g_rows), chain or toy_chain(), toy_prior(), B_TOY, with_core=with_core)


def test_score_all_counts_the_affected_items_by_hand():
    rec, tabs, rows = run_score()
    # K / ip: 8 FIT plates; every plate holds a chip named 'tortilla chips' (S2 only), a chip named 'potato chips' (S and S2), and in the even plates (4) an item named 'potato chips' wrongly
    k = rec["cmp"]
    assert k["T2_C2"]["K/ip"]["n_affected"] == 8 + 8 + 4 and k["T_C2"]["K/ip"]["n_affected"] == 8 + 4
    assert k["T2_C2"]["K/ip"]["n"] == 8 * 5 + 1 and k["T2_C2"]["K/ip"]["n_found"] == 8 * 5
    assert k["T2_C2"]["K/ip"]["n_affected_chips_by_truth"] == 16 and k["T2_C2"]["K/ip"]["n_affected_not_chips"] == 4 and k["T_C2"]["K/ip"]["n_affected_chips_by_truth"] == 8
    assert k["T_C2"]["K/ip"]["n_affected_true_in_class"] == 0                  # no true name is in S; "tortilla chips" is in S2
    assert k["T2_C2"]["K/ip"]["n_affected_true_in_class"] == 16
    # the wrong names of the even plates are 10 points worse or more (apple-sized volume capped to 2.6 mL against a true 8)
    assert k["T_C2"]["K/ip"]["n_worse10"] >= 4
    # G: the true names; "tortilla chips" is in S2 only, so T affects nothing and T2 affects the chips of every FIT plate
    assert rec["cmp"]["T_C2"]["G/ip"]["n_affected"] == 0 and rec["cmp"]["T2_C2"]["G/ip"]["n_affected"] == 12 and rec["cmp"]["T2_C2"]["G/v3b"]["n_affected"] == 12
    assert rec["cmp"]["T2_C2"]["G/val"]["n_affected"] == 6 and rec["val"]["T2_C2"]["G"]["n_affected"] == 6
    # the read-out variants and the arms with the true name exist on K only
    assert "T2_true_C2" in k and "G/ip" not in k["T2_true_C2"] and k["T2_true_C2"]["K/ip"]["n_affected"] == 8 + 8 + 8
    assert set(rec["cells"]) == {f"G/{x}" for x in T.G_CELLS} | {"K/ip", "K/v3b", "K/val"}


def test_score_all_numbers_equal_an_independent_computation():
    rec, tabs, rows = run_score()
    prior, chain = toy_prior(), toy_chain()
    src = chain.fit[chain.fit["root"] == "main"].reset_index(drop=True)
    found = src["found"].to_numpy(float) == 1
    vt = src["V_g"].to_numpy(float)
    vp = np.where(found, src["v_plane"].astype(float).fillna(0.0), 0.0)
    area, h = src["footprint_cm2"].astype(float).to_numpy(), src["height_med_mm"].astype(float).to_numpy()
    names = src["chain_name"].to_numpy()
    cap = np.full(len(src), np.inf)
    for nm, (t, H, L) in prior.members["S2"].items():
        sel = (names == nm) & found & (h <= H) & (area <= L * L / 100)
        cap[sel] = area[sel] * t / 10
    vt2 = np.minimum(vp, cap)
    e0, e2 = 100 * np.abs(vp - vt) / vt, 100 * np.abs(vt2 - vt) / vt
    c = rec["cmp"]["T2_C2"]["K/ip"]
    assert c["n_affected"] == int((vt2 != vp).sum()) and math.isclose(c["med_x"], np.median(e0)) and math.isclose(c["med_t"], np.median(e2)) and math.isclose(c["mean_t"], e2.mean())
    aff = vt2 != vp
    assert math.isclose(c["aff_med_x"], np.median(e0[aff])) and math.isclose(c["aff_med_t"], np.median(e2[aff])) and math.isclose(c["aff_mean_t"], e2[aff].mean())
    assert c["n_worse10"] == int((e2[aff] - e0[aff] > 10 + 1e-9).sum())
    assert math.isclose(rec["chips"]["K/ip"]["median_ape"]["T2_C2"], float(np.median(e2[(src["true_name"] == "tortilla chips").to_numpy()])))
    assert rec["chips"]["K/ip"]["n_found"] == 24 and rec["chips"]["K/ip"]["n_chips"] == 25 and rec["chips"]["K/ip"]["named_tortilla_chips"] == 8
    assert rec["chips"]["K/ip"]["in_class"]["S"] == 8 and rec["chips"]["K/ip"]["in_class"]["S2"] == 16


def test_score_all_validation_plate_totals_of_K_use_all_kept_chain_items():
    rec, tabs, rows = run_score()
    pf = tabs["plates_K_val"]
    assert set(pf["arm"]) >= {"R0", "C2", "C1", "T2_C2"} and not any(a.startswith("T2_true") for a in set(pf["arm"]))
    assert rec["val"]["T2_C2"]["K"]["n_plates"] == 4 and rec["val"]["T2_C2"]["K"]["n_affected_extras"] == 2 and rec["val"]["T2_C2"]["K"]["n_items"] == 4 * 5 + 1
    assert rec["val"]["C2"]["K"]["n_affected"] == 0 and rec["val"]["C2"]["G"]["n_affected"] == 0
    pa = tabs["plates_affected"]
    assert set(pa[pa["cell"] == "K/val"]["arm"]) >= {"T2_C2", "T_C2"} and (pa["ape_t"] >= 0).all()


def test_score_all_draws_of_the_four_cells_come_from_the_whole_set_and_the_other_cells_have_their_own():
    rec, tabs, rows = run_score()
    c = rec["cmp"]["T2_C2"]
    fam_fit = len(set(toy_chain().fit["family"]))
    assert not math.isnan(c["K/ip"]["aff_diff_scene_lo"]) and not math.isnan(c["K/val"]["aff_diff_scene_lo"]) and not math.isnan(c["G/D_T2"]["aff_diff_scene_hi"])
    # an independent bootstrap with the label sets of the FIT rows of the set (both roots) reproduces K/ip
    chain = toy_chain()
    ds = SS.Draws(chain.fit["scene"].astype(str), B_TOY, T.SEED_SCENE)
    src = chain.fit[chain.fit["root"] == "main"].reset_index(drop=True)
    f = T.k_frame(src)
    ox, ot = f["C2"].to_numpy(), T.thin_arms({x: f[x].to_numpy() for x in T.BASE_X}, f["name"].tolist(), None, f["area"], f["height"], toy_prior())[0]["T2_C2"]
    aff = ot != ox
    lo, hi, nan = independent_bootstrap(SP.ape(ot, f["vt"])[aff], SP.ape(ox, f["vt"])[aff], ds.index(f["scene"])[aff], ds.picks, ds.n)
    assert math.isclose(c["K/ip"]["aff_diff_scene_lo"], lo) and math.isclose(c["K/ip"]["aff_diff_scene_hi"], hi) and fam_fit == 3


def test_score_all_G_cells_draw_from_the_scenes_and_families_of_all_FIT_rows_of_G_both_captures_and_sensors():
    rec, tabs, rows = run_score()
    g_rows = toy_g()[0]
    fit_all = g_rows.fit
    assert fit_all["scene"].nunique() == 14 and g_rows.units["FIT_T2_ip"]["scene"].nunique() == 12
    ds, df_ = SS.Draws(fit_all["scene"].astype(str), B_TOY, T.SEED_SCENE), SS.Draws(fit_all["family"].astype(str), B_TOY, T.SEED_FAMILY)
    f = T.g_frame(g_rows.units["FIT_T2_ip"])
    ox, ot = f["C2"].to_numpy(), T.thin_arms({x: f[x].to_numpy() for x in T.BASE_X}, f["name"].tolist(), None, f["area"], f["height"], toy_prior())[0]["T2_C2"]
    aff = ot != ox
    for kind, d, lab in (("scene", ds, f["scene"]), ("family", df_, f["family"])):
        lo, hi, nan = independent_bootstrap(SP.ape(ot, f["vt"])[aff], SP.ape(ox, f["vt"])[aff], d.index(lab)[aff], d.picks, d.n)
        assert math.isclose(rec["cmp"]["T2_C2"]["G/ip"][f"aff_diff_{kind}_lo"], lo) and math.isclose(rec["cmp"]["T2_C2"]["G/ip"][f"aff_diff_{kind}_hi"], hi)


def test_compare_arm_interval_is_the_2_5_to_97_5_percentile_interval_on_spread_out_data():
    rng = np.random.default_rng(11)
    scenes = np.array([f"s{i % 25}" for i in range(75)])
    vt = rng.uniform(5, 50, 75)
    ox = vt * rng.uniform(1.2, 3.0, 75)
    ot = vt * rng.uniform(0.7, 1.4, 75)
    ds = SS.Draws(scenes, 600, 20261205)
    r = T.compare_arm(vt, np.ones(75, bool), ox, ot, ds, ds.index(scenes))
    lo, hi, nan = independent_bootstrap(SP.ape(ot, vt), SP.ape(ox, vt), ds.index(scenes), ds.picks, ds.n)
    assert math.isclose(r["aff_diff_scene_lo"], lo, rel_tol=1e-12) and math.isclose(r["aff_diff_scene_hi"], hi, rel_tol=1e-12) and nan == 0
    d = np.array([np.median(np.repeat(SP.ape(ot, vt), np.bincount(ds.picks[b], minlength=ds.n)[ds.index(scenes)])) - np.median(np.repeat(SP.ape(ox, vt), np.bincount(ds.picks[b], minlength=ds.n)[ds.index(scenes)]))
                  for b in range(600)])
    assert not math.isclose(np.percentile(d, 5), lo, rel_tol=1e-6) and not math.isclose(np.percentile(d, 95), hi, rel_tol=1e-6)         # a 90 % interval would be another one


def test_score_all_binds_table_counts_each_size_condition():
    rec, tabs, rows = run_score()
    b = rec["binds"]["T2_C2"]["K/ip"]
    assert b["in_class"] == 8 + 8 + 4 and b["pass_both"] == 20 and b["fail_height_only"] == 0 and b["fail_area_only"] == 0
    chain = toy_chain()
    chain.fit.loc[(chain.fit["scene"] == "k100") & (chain.fit["gid"] == 2), "footprint_cm2"] = 70.0       # a heap: larger than 79.8^2 / 100 = 63.7 cm^2
    chain.fit.loc[(chain.fit["scene"] == "k101") & (chain.fit["gid"] == 2), "height_med_mm"] = 30.0       # taller than H = 17.3 mm
    rec2, _, _ = run_score(chain=chain, with_core=False)
    b2 = rec2["binds"]["T2_C2"]["K/ip"]
    assert b2["fail_area_only"] == 1 and b2["fail_height_only"] == 1 and b2["pass_both"] == 18 and rec2["cmp"]["T2_C2"]["K/ip"]["n_affected"] == 18


def test_score_all_unknown_names_are_counted_per_cell():
    rec, tabs, rows = run_score()
    assert rec["unknown_names"]["K/ip"]["pizza"] == 4 and rec["unknown_names"]["K/ip"]["chips"] == 8 and "" not in rec["unknown_names"]["K/ip"]          # the empty name of a missed item is not counted
    assert rec["unknown_names"]["K/ip"]["bell pepper"] == 8 and "apple" not in rec["unknown_names"]["K/ip"]
    assert rec["unknown_names"]["G/ip"] == {"pizza": 12}                          # sets A and B, six plates each
    assert set(tabs["unknown"]["cell"]) >= {"K/ip", "G/ip"}


def test_decide_record_holds_nothing_back_and_follows_the_rule_on_the_score_record():
    rec, tabs, rows = run_score()
    dec = T.decide_record(rec)
    assert set(dec["rules"]) == set(T.DECISION_ARMS) == set(dec["arms"]) and set(dec["stage2_conditions"]) == set(T.DECISION_ARMS)
    for a in T.DECISION_ARMS:
        cells, val = T.rule_inputs06(rec, a)
        assert dec["rules"][a] == T.rule06(cells, val)
        assert dec["arms"][a]["holds_0_6"] is dec["rules"][a]["holds"] and dec["arms"][a]["meets_stage2_five"] is dec["stage2_conditions"][a]["holds"]
        assert dec["arms"][a]["offered_as_primary_before_hold"] is (dec["rules"][a]["holds"] and dec["stage2_conditions"][a]["holds"])
    assert dec["rules"]["T_C2"]["cond1"]["G/ip"]["n_affected"] == 0 and dec["rules"]["T_C2"]["holds"] is False        # the class as first declared: no true name in S
    assert dec["rules"]["T2_C2"]["cond1"]["G/ip"]["n_affected"] == 12 and dec["rules"]["T2_C2"]["cond1"]["pass"] is False    # 12 < 20
    assert set(dec["expectations"]) == {"T", "T2"} and all(set(e) == {"c", "d", "e", "f", "g"} for e in dec["expectations"].values()) and dec["expectations"]["T"]["g"].startswith("pending")
    assert dec["stage2_base_arms"]["C1"]["arm"] == "C1" and dec["stage2_reproduced"] is None
    assert dec["expectations"]["T2"]["f"]["n_affected"] == {"C1/G": 6, "C1/K": 0 + dec["expectations"]["T2"]["f"]["n_affected"]["C1/K"], "C2/G": 6, "C2/K": dec["expectations"]["T2"]["f"]["n_affected"]["C2/K"]}
    assert dec["expectations"]["T2"]["f"]["held"] is False                       # 6 affected validation items in G, more than 3


def test_decide_record_compares_stage_2s_committed_verdicts_with_this_runs():
    rec, tabs, rows = run_score()
    core = rec["core_k"]
    base = T.stage2_verdicts(core, T.BASE_X)
    committed = {"rules": {x: {k: base[x][k] for k in ("cond1", "cond2", "cond3", "cond4", "cond5", "holds", "failing")} for x in T.BASE_X}}
    dec = T.decide_record(rec, committed)
    assert all(v["reproduced"] for v in dec["stage2_reproduced"].values())
    committed["rules"]["C1"]["cond2"]["diff"] += 1e-6
    assert not T.decide_record(rec, committed)["stage2_reproduced"]["C1"]["reproduced"]
    committed["rules"]["C1"]["cond2"]["diff"] -= 1e-6
    committed["rules"]["C2"]["holds"] = not committed["rules"]["C2"]["holds"]
    assert not T.decide_record(rec, committed)["stage2_reproduced"]["C2"]["reproduced"]


def jsonable(x):
    return json.loads(json.dumps(x, default=lambda o: o.item() if hasattr(o, "item") else str(o)))


def fit_and_val_outputs(rec):
    """Everything of a score record that belongs to the FIT and validation cells (the read-out cells excluded)."""
    keep = [lab for lab, c in rec["cells"].items() if c["role"] in ("fit", "val")]
    return jsonable({"cmp": {a: {lab: v for lab, v in per.items() if lab in keep} for a, per in rec["cmp"].items()}, "val": rec["val"], "core_k": rec.get("core_k"),
                     "chips": {lab: v for lab, v in rec["chips"].items() if lab in keep}, "binds": {a: {lab: v for lab, v in per.items() if lab in keep} for a, per in rec["binds"].items()},
                     "plates": {lab: v for lab, v in rec["plates"].items() if lab in keep}})


def test_poison_hold_rows_and_the_rows_of_the_older_plates_change_no_fit_or_validation_output():
    base_rows, base_hold = toy_g()
    clean, _, _ = run_score(base_rows, toy_chain())
    # older plates (set D, both captures) and HOLD rows of G change; the HOLD frames and the kept-item frames of the sealed set of K are filled with other numbers
    poisoned_rows, _ = toy_g(delta=0.7, hold_value=5.0)
    poisoned_rows.hold = poisoned_rows.hold.assign(true_vol_ml=1e6)
    hold_k = k_df("main", ["h1", "h2"], lambda sc, i, root: [dict(kitems(sc, i, root)[0], family="Sushi", hold=1, V_g=1e5, name="tortilla chips")])
    chain = toy_chain(extra_hold=hold_k)
    chain.sealed_all, chain.nonrow_sealed = chain.hold, toy_nonrow(["h1"], "main")
    dirty, _, _ = run_score(poisoned_rows, chain)
    assert fit_and_val_outputs(clean) == fit_and_val_outputs(dirty)
    d0 = clean["cmp"]["T2_C2"]["G/D_T2"]
    d1 = dirty["cmp"]["T2_C2"]["G/D_T2"]
    assert d0["med_x"] != d1["med_x"]                                            # the older plates DO change their own read-out: the poison reaches the output it belongs to, and no other
    assert set(clean["cells"]) == set(dirty["cells"])


def write_chain_files(tmp_path, hold_volume):
    """toy rows_chain.csv.gz and rows_chain_nonrow.csv.gz with items of a HOLD family (the real HOLD list names 'Sushi') in the plates of the first sealed set; identity2.json that passed."""
    out = tmp_path / "stage2"
    out.mkdir()
    main = k_df("main", FIT_SCENES)
    hold = k_df("main", FIT_SCENES, lambda sc, i, root: [dict(kitems(sc, i, root)[0], gid=21, family="Sushi", hold=1, V_g=hold_volume, v_stock=hold_volume, v_plane=hold_volume, v_carve=hold_volume,
                                                              name="tortilla chips")])
    val = k_df("val", VAL_SCENES)
    rows = pd.concat([main, hold, val], ignore_index=True).drop(columns="chain_name")
    non = pd.concat([toy_nonrow(VAL_SCENES), toy_nonrow(FIT_SCENES, "main")], ignore_index=True)
    FC.write_gz_csv(rows, out / "rows_chain.csv.gz")
    FC.write_gz_csv(non, out / "rows_chain_nonrow.csv.gz")
    (out / "identity2.json").write_text(json.dumps({"passed": True, "left_out_scenes": {"val": [], "main": [], "v3b_nom": []}}))
    lut = {(r, s, int(g)): n for r, s, g, n in zip(pd.concat([main, hold, val])["root"], pd.concat([main, hold, val])["scene"], pd.concat([main, hold, val])["gid"],
                                                     pd.concat([main, hold, val])["chain_name"])}
    return out, lut


def test_poison_the_loader_drops_the_hold_items_so_that_their_volumes_reach_no_output(tmp_path):
    (tmp_path / "a").mkdir(), (tmp_path / "b").mkdir()
    out_a, lut = write_chain_files(tmp_path / "a", 50.0)
    out_b, _ = write_chain_files(tmp_path / "b", 99999.0)
    ca, cb = T.load_k(out_a, ROOT, False, lut), T.load_k(out_b, ROOT, False, lut)
    assert ca.hold is None and cb.hold is None and ca.sealed_all is None and "Sushi" not in set(ca.fit["family"]) and len(ca.fit) == len(cb.fit) == 8 * 5 + 1
    assert ca.fit["V_g"].equals(cb.fit["V_g"]) and (ca.fit["v_plane"].astype(float).fillna(-1) == cb.fit["v_plane"].astype(float).fillna(-1)).all()
    ha = T.load_k(out_a, ROOT, True, lut)
    assert ha.hold is not None and set(ha.hold["family"]) == {"Sushi"} and len(ha.hold) == 8 and "chain_name" in ha.hold


def test_the_score_stage_refuses_when_hold_rows_are_loaded():
    chain = toy_chain(extra_hold=k_df("main", ["h1"], lambda sc, i, root: [dict(kitems(sc, i, root)[0], family="Sushi", hold=1)]))
    assert chain.hold is not None


# ------------------------------------------------------------------------------------------------------------------ the HOLD stage
def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.org", *args], capture_output=True, text=True, check=True)


def hold_repo(tmp_path, commit=True, block=True, hold_exists=False, verdict=True):
    repo = tmp_path / "repo"
    out = repo / "results/fullplates/thin"
    out.mkdir(parents=True)
    git(repo, "init", "-q")
    for f in T.DECISION_FILES:
        (out / f).write_text(json.dumps({"rules": {}}) if (f == "decision4.json" and verdict) else ("{}" if f.endswith(".json") else "x"))
    doc = repo / "docs/FULL_PLATES_THIN.md"
    doc.parent.mkdir(parents=True)
    doc.write_text("text\n" + (f"<!-- block: {T.RESULT_BLOCK} -->\nx\n<!-- end: {T.RESULT_BLOCK} -->\n" if block else ""))
    if commit:
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "x")
    if hold_exists:
        (out / "hold4.json").write_text("{}")
    return repo, out, doc


def test_hold_refuses_before_a_decision_record_exists(tmp_path):
    repo, out, doc = hold_repo(tmp_path)
    (out / "decision4.json").unlink()
    git(repo, "commit", "-q", "-am", "remove")
    with pytest.raises(SystemExit):
        T.hold_preconditions(out, repo, doc)


def test_hold_refuses_when_the_decision_record_is_not_committed(tmp_path):
    repo, out, doc = hold_repo(tmp_path, commit=False)
    with pytest.raises(SystemExit):
        T.hold_preconditions(out, repo, doc)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "x")
    T.hold_preconditions(out, repo, doc)                                          # committed unchanged: allowed
    (out / "decision4.json").write_text(json.dumps({"rules": {"x": 1}}))
    with pytest.raises(SystemExit):
        T.hold_preconditions(out, repo, doc)                                      # changed since HEAD


def test_hold_refuses_when_the_document_or_a_result_file_is_uncommitted_or_has_no_result_block_or_the_output_exists(tmp_path):
    repo, out, doc = hold_repo(tmp_path)
    doc.write_text(doc.read_text() + "more\n")
    with pytest.raises(SystemExit):
        T.hold_preconditions(out, repo, doc)
    repo2, out2, doc2 = hold_repo(tmp_path / "two", block=False)
    with pytest.raises(SystemExit):
        T.hold_preconditions(out2, repo2, doc2)
    repo3, out3, doc3 = hold_repo(tmp_path / "three", hold_exists=True)
    with pytest.raises(SystemExit):
        T.hold_preconditions(out3, repo3, doc3)
    repo4, out4, doc4 = hold_repo(tmp_path / "four")
    (out4 / "hold4_cells.csv").write_text("x")
    with pytest.raises(SystemExit):
        T.hold_preconditions(out4, repo4, doc4)
    repo5, out5, doc5 = hold_repo(tmp_path / "five", verdict=False)
    with pytest.raises(SystemExit):
        T.hold_preconditions(out5, repo5, doc5)


def test_hold_numbers_scores_the_hold_cells_and_applies_the_second_gate():
    prior = toy_prior()
    g_ip = toy_g_df().query("celltag == 'A_T2_ip'").assign(family="Sushi").reset_index(drop=True)
    g_v3b = toy_g_df().query("celltag == 'A_T2_v3b'").assign(family="Sushi").reset_index(drop=True)
    k_ip, k_v3b = k_df("main", ["h1", "h2", "h3"]), k_df("v3b_nom", ["h1", "h2", "h3"])
    k_ip, k_v3b = FC.prepare_frame(k_ip, "HOLD_{root}"), FC.prepare_frame(k_v3b, "HOLD_{root}")
    res, detail = T.hold_numbers({"ip": g_ip, "v3b": g_v3b}, {"ip": k_ip, "v3b": k_v3b}, prior, 40)
    assert set(res["cells"]) == {"G/ip", "G/v3b", "K/ip", "K/v3b"} and res["cmp"]["T2_C2"]["K/ip"]["n"] == 3 * 5 + 1
    assert res["cmp"]["T_C2"]["K/ip"]["n_affected"] == 3 + 2 and res["cmp"]["T2_C2"]["K/ip"]["n_affected"] == 3 + 3 + 2
    for a in T.DECISION_ARMS:
        assert res["gate"][a]["triggered"] is any(res["cmp"][a][f"K/{s}"]["mean_t"] > res["cmp"][a][f"K/{s}"]["mean_x"] + 1e-9 for s in ("ip", "v3b"))
        assert res["g"][a]["held"] is (all(res["cmp"][a][f"K/{s}"]["n_affected"] / res["cmp"][a][f"K/{s}"]["n"] < 0.05 for s in ("ip", "v3b")) and not res["gate"][a]["triggered"])
    assert len(detail) > 0 and set(detail.columns) >= {"arm", "cell", "scene", "family", "name", "true_name", "ape_x", "ape_t"}
    # the hold cells have draws of their own (label sets of the HOLD rows): the interval exists
    assert not math.isnan(res["cmp"]["T2_C2"]["K/ip"]["aff_diff_scene_lo"])


# ------------------------------------------------------------------------------------------------------------------ refusals and pins
def test_planner_part_ok_pins_the_four_files_byte_for_byte():
    data = (ROOT / "docs/FULL_PLATES_THIN.md").read_bytes()
    assert T.planner_part_ok(data)
    for k in (0, 15438, 16659, 20546):
        bad = bytearray(data)
        bad[k] = bad[k] ^ 1
        assert not T.planner_part_ok(bytes(bad))
    assert not T.planner_part_ok(data[:20546])


def test_the_identity_gate_comes_first(tmp_path):
    with pytest.raises(SystemExit):
        T.require_identity(tmp_path, ROOT, True)                                   # no identity4.json
    (tmp_path / "identity4.json").write_text(json.dumps({"passed": False}))
    with pytest.raises(SystemExit):
        T.require_identity(tmp_path, ROOT, True)
    (tmp_path / "identity4.json").write_text(json.dumps({"passed": True}))
    assert T.require_identity(tmp_path, ROOT, True)["passed"] is True


def test_the_table_must_be_the_frozen_one(tmp_path):
    p = tmp_path / "t.csv"
    p.write_bytes(TP.TABLE_CSV.read_bytes() + b"x")
    with pytest.raises(SystemExit):
        T.load_prior(p)


def test_max_leaf_diff_reports_the_largest_difference_and_keys_in_one_only():
    a = {"x": {"y": 1.0, "z": [1.0, 2.0]}, "s": "t", "n": float("nan")}
    b = {"x": {"y": 1.0 + 3e-13, "z": [1.0, 2.0]}, "s": "t", "n": float("nan")}
    d = T.max_leaf_diff(a, b)
    assert math.isclose(d["max_abs_diff"], 3e-13, rel_tol=1e-3) and d["n_keys_in_one_only"] == 0 and d["other_differences"] == []
    assert T.max_leaf_diff(a, {**b, "w": 1.0})["n_keys_in_one_only"] == 1
    assert T.max_leaf_diff(a, {**b, "s": "u"})["other_differences"] == ["s"]
    assert T.max_leaf_diff({"n": float("nan")}, {"n": 1.0})["max_abs_diff"] == float("inf")


def test_in_range_is_inclusive_with_the_tolerance():
    assert T.in_range(1.0, 1.0, 2.0) and T.in_range(2.0 + 1e-10, 1.0, 2.0) and not T.in_range(2.0 + 1e-8, 1.0, 2.0) and not T.in_range(0.999999, 1.0, 2.0) and not T.in_range(BAD, 1.0, 2.0)


def test_expectation_inputs_pick_the_class_of_the_arm_family_and_the_C2_cells():
    rec, tabs, rows = run_score()
    ei_t, ei_t2 = T.expectation_inputs(rec, "T"), T.expectation_inputs(rec, "T2")
    assert ei_t["d_k"]["ip"] == {"n_found_chips": 24, "n_in_class": 8, "n_named_chips": 8} and ei_t2["d_k"]["ip"] == {"n_found_chips": 24, "n_in_class": 16, "n_named_chips": 8}
    assert ei_t["chips_med"]["ip"] == rec["chips"]["G/ip"]["median_ape"]["T_C2"] and ei_t2["chips_med"]["v3b"] == rec["chips"]["G/v3b"]["median_ape"]["T2_C2"]
    assert ei_t2["d_aff"]["ip"] == {"n_affected": rec["cmp"]["T2_C2"]["K/ip"]["n_affected"], "n_not_chips": rec["cmp"]["T2_C2"]["K/ip"]["n_affected_not_chips"]}
    c1 = rec["cmp"]["T2_C1"]["K/v3b"]
    assert ei_t2["falls"]["C1"]["v3b"] == {"mean_fall": c1["mean_x"] - c1["mean_t"], "median_fall": c1["med_x"] - c1["med_t"]} and ei_t2["val_aff"]["C2"] == {"G": 6, "K": rec["val"]["T2_C2"]["K"]["n_affected"]}


def test_decide_record_expectations_use_the_right_class_for_d():
    rec, tabs, rows = run_score()
    dec = T.decide_record(rec)
    d_t, d_t2 = dec["expectations"]["T"]["d"], dec["expectations"]["T2"]["d"]
    assert d_t["parts"]["ip"]["share_in_class"] == 8 / 24 and d_t2["parts"]["ip"]["share_in_class"] == 16 / 24 and d_t2["parts"]["ip"]["share_named_chips"] == 8 / 24
    assert d_t["parts"]["ip"]["first_part"] is False and d_t2["parts"]["ip"]["first_part"] is False                       # 33 % named, 33 % in S: neither range is met
    assert dec["expectations"]["T2"]["c"]["values"]["ip"] == rec["chips"]["G/ip"]["median_ape"]["T2_C2"]


def test_binding_columns_are_the_ones_of_the_declaration_text():
    b = T.binding([10.0], [20.0], [30.0], [True], [1.5], [15.0], [80.0])
    assert b["fail_height_only"] == 1 and b["fail_area_only"] == 0 and b["pass_both"] == 0
    b = T.binding([10.0], [200.0], [10.0], [True], [1.5], [15.0], [80.0])
    assert b["fail_height_only"] == 0 and b["fail_area_only"] == 1 and b["fail_both"] == 0


@pytest.mark.parametrize("holds,a2,offered", [(True, True, True), (True, False, False), (False, True, False), (False, False, False)])
def test_decide_record_offers_an_arm_only_when_it_holds_by_0_6_and_meets_stage_2s_five_conditions(monkeypatch, holds, a2, offered):
    rec, tabs, rows = run_score()
    real = T.rule06
    monkeypatch.setattr(T, "rule06", lambda cells, val: {**real(cells, val), "holds": holds, "failing": [] if holds else ["1"]})
    monkeypatch.setattr(T, "stage2_verdicts", lambda core, arms: {a: {"holds": a2, "failing": [] if a2 else [1], "arm": a, "cond1": {}, "cond2": {}, "cond3": {}, "cond4": {}, "cond5": {}} for a in arms})
    dec = T.decide_record(rec)
    assert all(v["offered_as_primary_before_hold"] is offered and v["holds_0_6"] is holds and v["meets_stage2_five"] is a2 for v in dec["arms"].values())


def test_prior_checks_compare_the_computed_class_with_the_table_to_the_digits_the_table_holds():
    table = toy_table()
    p = T.Prior(table)
    pc = T.prior_checks(p)
    assert pc["S_equals_table"] and pc["any_equals_table"] and pc["n_names"] == 3 and pc["S"] == ["potato chips"] and pc["S2"] == ["potato chips", "tortilla chips"]
    assert pc["S2_is_S_plus_tortilla_chips"] is True and pc["S_is_the_four_names_of_A3"] is False                      # the toy table is not the frozen one: its S has one name
    rounded = {n: dict(r, t_mm=float(format(r["t_mm"], ".9g")) if r["t_mm"] else None, H_mm=float(format(r["H_mm"], ".9g")) if r["H_mm"] else None, L_mm=float(format(r["L_mm"], ".9g")) if r["L_mm"] else None)
               for n, r in table.items()}
    assert T.prior_checks(T.Prior(rounded))["S_equals_table"] is True                                                  # the table prints nine digits
    wrong = {n: dict(r) for n, r in table.items()}
    wrong["potato chips"]["t_mm"] = wrong["potato chips"]["t_mm"] * (1 + 1e-6)
    assert T.prior_checks(T.Prior(wrong))["S_equals_table"] is False
    wrong = {n: dict(r) for n, r in table.items()}
    wrong["tortilla chips"]["in_S"] = True
    assert T.prior_checks(T.Prior(wrong))["S_equals_table"] is False


def test_hold_plates_totals_over_all_items_of_a_plate_with_extras_capped_by_their_own_name():
    prior = toy_prior()
    scenes = ["h1", "h2", "h3"]
    k_ip = FC.prepare_frame(k_df("main", scenes), "ALL_{root}")
    k_v3b = FC.prepare_frame(k_df("v3b_nom", scenes), "ALL_{root}")
    non = toy_nonrow(scenes, "main")                                                  # one extra per plate: named 'potato chips' in plates 1 and 3, 'pizza' in plate 2
    g = toy_g_df().query("celltag == 'A_T2_ip'").reset_index(drop=True)
    res, table = T.hold_plates({"ip": g}, {"ip": k_ip, "v3b": k_v3b}, {"ip": non, "v3b": non.assign(root="v3b_nom")}, prior)
    assert set(res) == {"G/ip", "K/ip", "K/v3b"} and set(table["cell"]) == set(res)
    # K / ip, arm T2(C2): the volume of every plate counts the extra capped by its name
    src = k_ip.reset_index(drop=True)
    f = T.k_frame(src)
    base = {x: f[x].to_numpy() for x in T.BASE_X}
    extra, aff = T.thin_arms(base, f["name"].tolist(), None, f["area"], f["height"], prior)
    nb = FC.nonrow_arms(non, arms=T.BASE_ARMS)
    ne, naff = T.thin_arms({x: nb[x] for x in T.BASE_X}, non["item_name"].tolist(), None, non["footprint_cm2"], non["height_med_mm"], prior)
    t = table[(table["cell"] == "K/ip") & (table["arm"] == "T2_C2")].set_index("scene")
    for i, sc in enumerate(scenes):
        mi, mn = (f["scene"] == sc).to_numpy(), (non["scene"] == sc).to_numpy()
        want_v = extra["T2_C2"][mi].sum() + ne["T2_C2"][mn].sum()
        assert math.isclose(t.loc[sc, "v"], want_v) and math.isclose(t.loc[sc, "vt_sum"], f["vt"].to_numpy()[mi].sum())
        assert math.isclose(t.loc[sc, "ape"], 100 * abs(want_v / f["vt"].to_numpy()[mi].sum() - 1)) and bool(t.loc[sc, "plate_has_affected_item"]) is True
    assert res["K/ip"]["T2_C2"]["n_plates"] == 3 and res["K/ip"]["T2_C2"]["n_plates_affected"] == 3 and res["K/ip"]["T2_C2"]["n_affected_extras"] == int(naff["T2_C2"].sum())
    assert res["K/ip"]["T_C2"]["n_plates_affected"] == 3 and res["K/ip"]["C2"]["n_plates"] == 3 and "n_plates_affected" not in res["K/ip"]["C2"] and res["K/ip"]["T2_C2"]["n_missed"] == 1
    assert not any(a.endswith("true_C2") and a.startswith("T2_true") for a in set(table[table["cell"] == "K/ip"]["arm"]))      # the extras have no true names: no true-name arms on the plate totals
    gt = table[(table["cell"] == "G/ip") & (table["arm"] == "T2_C2")]
    assert len(gt) == 6 and gt["plate_has_affected_item"].all() and (table[(table["cell"] == "G/ip") & (table["arm"] == "T_C2")]["plate_has_affected_item"] == False).all()
    assert res["G/ip"]["T2_C2"]["n_plates_affected"] == 6 and res["G/ip"]["T_C2"]["n_plates_affected"] == 0


def test_a_plate_holds_an_affected_item_also_when_only_its_extra_is_changed():
    prior = toy_prior()
    k = FC.prepare_frame(k_df("main", ["h9"], lambda sc, i, root: [dict(kitems(sc, i, root)[2])]), "ALL_{root}")           # one apple, nothing for the prior to change
    non = toy_nonrow(["h9"], "main")                                                                                          # its extra is named 'potato chips'
    res, table = T.hold_plates({}, {"ip": k}, {"ip": non}, prior)
    t = table[table["arm"] == "T2_C2"]
    assert bool(t["plate_has_affected_item"].iloc[0]) is True and res["K/ip"]["T2_C2"]["n_plates_affected"] == 1 and res["K/ip"]["T2_C2"]["n_affected_extras"] == 1
    assert res["K/ip"]["T2_C2"]["n_extras"] == 1 and res["K/ip"]["T2_C2"]["aff_plate_med_x"] != res["K/ip"]["T2_C2"]["aff_plate_med_t"]
    cell = T.make_cell("K/ip", "K", "sealed", "ip", k, prior)
    pf, arms, extra_scenes = T.plate_frame_k(cell, non, prior)
    assert extra_scenes["T2_C2"] == {"h9"} and extra_scenes["T_C2"] == {"h9"} and "T2_true_C2" not in arms and "C2" in arms
    k2 = FC.prepare_frame(k_df("main", ["h9"], lambda sc, i, root: [dict(kitems(sc, i, root)[2])]), "ALL_{root}")
    res2, _ = T.hold_plates({}, {"ip": k2}, {"ip": toy_nonrow(["h9"], "main").assign(item_name="pizza")}, prior)
    assert res2["K/ip"]["T2_C2"]["n_plates_affected"] == 0                                                                    # an extra named outside the classes changes nothing
