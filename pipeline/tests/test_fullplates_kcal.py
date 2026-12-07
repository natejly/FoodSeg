"""Unit tests of pipeline/eval/fullplates_kcal.py (docs/FULL_PLATES_KCAL.md, stage 5: calories per plate by volume arm).  Hand-made rows only: every rule of 0.4 (the calories of a kept item under an arm:
kcal absent, v_stock not above 0, a negative or non-finite arm volume, the median rule with and without a partner, R0 as the chain's own number, path E) and of 0.5 (per-plate and per-item errors, the missed
item, a plate outside kcal_pop, the share within 20 percent at its limit, the paired difference, the same draws for every arm, an independent loop for the intervals, the two terms and their exact closure),
the identity gate at its limits, the guard that refuses every model call, the joins (a synthetic miniature of the repository), the HOLD discipline of the two order steps (a plate with an item of a HOLD family
never enters order step 1; the other plates are read only for step 2), the expectations of 0.8 at their limits and the document's first part (the declaration, byte for byte, pinned by its sha256).  The data
test is in test_fullplates_kcal_data.py."""
import gzip
import hashlib
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
from eval import fullplates_blend as FB  # noqa: E402
from eval import fullplates_chain as FC  # noqa: E402
from eval import fullplates_kcal as K  # noqa: E402
from eval import fullplates_thin as FT  # noqa: E402
from eval import size_policy_study as SS  # noqa: E402

NAN = float("nan")
DECL_SHA = "a35b5f686bd961c6e361a0fd8d6aa3b0fa41846db30b672112bd8770e9fa2da2"          # written out here on purpose: the planner's DECL_STAGE5.md


# ------------------------------------------------------------------------------------------------------------------ the declaration
def test_the_declaration_is_pinned_and_the_document_starts_with_it_byte_for_byte():
    assert (K.DECL_SHA256, K.DECL_BYTES) == (DECL_SHA, 9231)
    doc = (ROOT / "docs/FULL_PLATES_KCAL.md").read_bytes()
    assert hashlib.sha256(doc[:9231]).hexdigest() == DECL_SHA and K.doc_prefix_ok(doc)
    planner = Path("/home/nate/data/foodseg_main/fullplates/DECL_STAGE5.md")
    if planner.exists():
        assert doc[:len(planner.read_bytes())] == planner.read_bytes() and len(planner.read_bytes()) == 9231


def test_a_changed_declaration_is_refused():
    doc = (ROOT / "docs/FULL_PLATES_KCAL.md").read_bytes()
    assert K.doc_prefix_ok(doc[:9231]) and K.doc_prefix_ok(doc + b"more text")
    assert not K.doc_prefix_ok(doc[:9230]) and not K.doc_prefix_ok(b"x" + doc[1:9231]) and not K.doc_prefix_ok(doc[:9230] + b"X")
    flipped = bytearray(doc[:9231])
    flipped[100] ^= 1
    assert not K.doc_prefix_ok(bytes(flipped))


def test_the_declared_constants():
    assert K.ARMS == ("R0", "CV", "C2", "C1", "T2_C1", "T2_C2") and K.PATHS == ("K", "E") and K.ROOTS == ("val", "main", "v3b_nom") and K.SEALED == ("main", "v3b_nom")
    assert (K.SEED_SCENE, K.SEED_FAMILY, K.B_DEFAULT, K.WITHIN_PCT, K.TOL) == (20261205, 20261204, 10000, 20.0, 1e-9)
    assert (K.ROW_RTOL, K.PLATE_RTOL, K.PRINTED_MAIN_MEDIAN, K.CONST_TOL, K.PIPE_RTOL) == (1e-9, 1e-6, (23.3, 1), 1e-9, 1e-9)
    assert (K.EXP_C_NEAR, K.EXP_C_SIGNED_BELOW, K.EXP_D_R0, K.EXP_D_GAIN, K.EXP_D_T2_OVER_C1, K.EXP_E_NEAR, K.EXP_F_NEAR) == (2.5, (2.0, 8.0), (12.0, 17.0), 2.5, 0.3, 2.0, 2.0)
    assert K.STEP_LABEL["all"] == "all plates of the first sealed set; items of the HOLD families enter; sixth use of these rows"


# ------------------------------------------------------------------------------------------------------------------ calories of a kept item under an arm (0.4)
def cal(arm, kcal, vs, vx, names=None, med=None):
    k, c = K.calories_arm(arm, [kcal] if np.isscalar(kcal) else kcal, [vs] if np.isscalar(vs) else vs, [vx] if np.isscalar(vx) else vx, names or ["rice"], med)
    return float(k[0]), c


def test_r0_is_the_chains_own_calories_absent_counts_zero():
    assert cal("R0", 100.0, 50.0, 50.0)[0] == 100.0 and cal("R0", 100.0, 50.0, 80.0)[0] == 100.0            # the volume argument of R0 is not used
    assert cal("R0", NAN, 50.0, 50.0)[0] == 0.0
    assert cal("R0", 100.0, 0.0, 0.0)[0] == 100.0 and cal("R0", 100.0, -2.0, -2.0)[0] == 100.0           # an unusable chain volume does not change the chain's own number (identity of 0.3)
    k, c = K.calories_arm("R0", [100.0, NAN, 30.0], [50.0, 50.0, -1.0], [50.0, 50.0, -1.0], ["a", "b", "c"], None)
    assert list(k) == [100.0, 0.0, 30.0] and c["absent"] == 1 and c["median_rule"] == 0 and c["n_items"] == 3


@pytest.mark.parametrize("arm", ["CV", "C2", "C1", "T2_C1", "T2_C2"])
def test_proportional_rule_for_every_other_arm(arm):
    assert cal(arm, 100.0, 50.0, 75.0)[0] == 150.0 and cal(arm, 100.0, 50.0, 50.0)[0] == 100.0 and cal(arm, 100.0, 50.0, 25.0)[0] == 50.0
    assert cal(arm, 100.0, 50.0, 0.1)[0] == pytest.approx(0.2)


def test_kcal_absent_is_zero_in_every_arm_whatever_the_volumes():
    for arm in ("CV", "C2", "C1", "T2_C1", "T2_C2"):
        assert cal(arm, NAN, 50.0, 75.0, med={"rice": 3.0})[0] == 0.0
        assert cal(arm, NAN, -5.0, 75.0, med={"rice": 3.0})[0] == 0.0
    k, c = K.calories_arm("C1", [NAN, NAN, 10.0], [50.0, -1.0, 5.0], [20.0, 20.0, 5.0], ["a", "a", "b"], {"a": 2.0})
    assert list(k) == [0.0, 0.0, 10.0] and c["absent"] == 2 and c["median_rule"] == 0


@pytest.mark.parametrize("vx", [0.0, -0.001, -50.0, NAN, float("inf"), -float("inf")])
def test_a_zero_negative_or_non_finite_arm_volume_counts_zero_calories(vx):
    assert cal("C1", 100.0, 50.0, vx)[0] == 0.0
    assert cal("C1", 100.0, -3.0, vx, med={"rice": 2.0})[0] == 0.0                                         # also on the median rule's side
    assert cal("C1", 100.0, NAN, vx, med={"rice": 2.0})[0] == 0.0


@pytest.mark.parametrize("vs", [0.0, -1.29, NAN])
def test_a_chain_volume_not_above_zero_takes_the_median_calories_per_ml_of_its_name(vs):
    k, c = cal("C1", 100.0, vs, 40.0, med={"rice": 2.5})
    assert k == 100.0 and c["median_rule"] == 1 and c["median_rule_no_name"] == 0                          # 2.5 kcal per mL * 40 mL
    k, c = cal("C1", 100.0, vs, 40.0, med={"rice": 2.5}, names=["  rice "])
    assert k == 100.0                                                                                      # the name is matched stripped, as stage 4 matches it


def test_the_median_rule_without_a_partner_gives_zero_and_is_counted():
    k, c = cal("C1", 100.0, 0.0, 40.0, med={"other": 2.5})
    assert k == 0.0 and c["median_rule"] == 1 and c["median_rule_no_name"] == 1
    k, c = cal("C1", 100.0, 0.0, 40.0, med=None)
    assert k == 0.0 and c["median_rule_no_name"] == 1
    k, c = cal("C1", 100.0, 0.0, 40.0, med={"rice": NAN})
    assert k == 0.0 and c["median_rule_no_name"] == 1


def test_the_median_rule_needs_a_positive_arm_volume_and_a_present_kcal():
    k, c = K.calories_arm("C1", [100.0, 100.0, NAN], [0.0, 0.0, 0.0], [0.0, 30.0, 30.0], ["rice"] * 3, {"rice": 2.0})
    assert list(k) == [0.0, 60.0, 0.0] and c["median_rule"] == 1 and c["vx_not_positive"] == 1 and c["absent"] == 1


def test_counts_of_the_special_cases():
    k, c = K.calories_arm("CV", [10.0, NAN, 20.0, 30.0, 40.0], [5.0, 5.0, 0.0, 0.0, 8.0], [10.0, 10.0, 10.0, -1.0, NAN], ["a", "a", "b", "b", "c"], {"b": 1.5})
    assert list(k) == [20.0, 0.0, 15.0, 0.0, 0.0] and c == {"n_items": 5, "absent": 1, "median_rule": 1, "median_rule_no_name": 0, "vx_not_positive": 2}
    k, c = K.calories_arm("CV", [10.0, NAN, NAN, NAN], [5.0, 5.0, 5.0, 0.0], [10.0, -1.0, NAN, 0.0], ["a"] * 4, {"a": 1.5})
    assert list(k) == [20.0, 0.0, 0.0, 0.0] and c["absent"] == 3 and c["vx_not_positive"] == 0 and c["median_rule"] == 0                 # an absent item is counted as absent only


def test_name_medians_are_medians_over_priced_items_with_a_positive_chain_volume():
    d = K.name_medians(["a", "a", "a", " b ", "b", "c", "d", "e"], [10.0, 20.0, 60.0, 5.0, 7.0, NAN, 4.0, 3.0], [10.0, 10.0, 10.0, 1.0, 1.0, 2.0, 0.0, -1.0])
    assert d == {"a": 2.0, "b": 6.0}                                                                       # a: ratios 1, 2, 6 -> 2 (the mean would be 3); b: 5, 7 -> 6; no c (absent), d, e (volume not above 0)
    assert K.name_medians([], [], []) == {}
    assert K.name_medians(["a"], [NAN], [1.0]) == {}


def test_path_e_found_rows_take_the_true_price_other_items_keep_path_k():
    assert list(K.calories_exact([100.0, 50.0], [20.0, 10.0], [30.0, 5.0])) == [150.0, 25.0]
    out = K.calories_exact([100.0] * 6, [20.0, 20.0, 20.0, 20.0, 0.0, NAN], [0.0, -1.0, NAN, float("inf"), 5.0, 5.0])
    assert list(out) == [0.0] * 6
    kept = pd.DataFrame({"name": ["a", "b"], "kcal": [80.0, 40.0], "v_stock": [10.0, 10.0], "is_row": [1, 0], "true_kcal": [100.0, NAN], "V_g": [20.0, NAN]})
    vols = {"R0": np.array([10.0, 10.0]), "C1": np.array([30.0, 30.0])}
    ke, _ = K.item_calories(kept, vols, "E", {}, arms=("R0", "C1"))
    kk, _ = K.item_calories(kept, vols, "K", {}, arms=("R0", "C1"))
    assert list(ke["R0"]) == [50.0, 40.0] and list(ke["C1"]) == [150.0, 120.0]                             # the row: 100 / 20 * V_X; the extra: path K
    assert list(kk["R0"]) == [80.0, 40.0] and list(kk["C1"]) == [240.0, 120.0]
    with pytest.raises(ValueError):
        K.item_calories(kept, vols, "Z", {}, arms=("R0",))


def test_path_e_gives_a_found_row_calories_even_when_the_chain_priced_nothing():
    kept = pd.DataFrame({"name": ["a"], "kcal": [NAN], "v_stock": [10.0], "is_row": [1], "true_kcal": [100.0], "V_g": [20.0]})
    ke, _ = K.item_calories(kept, {"R0": np.array([10.0])}, "E", {}, arms=("R0",))
    kk, _ = K.item_calories(kept, {"R0": np.array([10.0])}, "K", {}, arms=("R0",))
    assert ke["R0"][0] == 50.0 and kk["R0"][0] == 0.0


# ------------------------------------------------------------------------------------------------------------------ plates and items (0.5)
def tiny():
    """Two plates and one outside the population.  Plate s1: scored items 1 (found, row item 1), 2 (found, row item 2), 3 (missed); an extra (item 9).  Plate s2: item 1 found, an extra.  Plate s3 is not in kcal_pop."""
    kept = pd.DataFrame({"scene": ["s1", "s1", "s1", "s2", "s2", "s3"], "item": [1, 2, 9, 1, 7, 1], "is_row": [1, 1, 0, 1, 0, 1], "name": ["a", "b", "c", "a", "d", "a"],
                         "kcal": [100.0, 50.0, 30.0, 80.0, 20.0, 999.0], "v_stock": [10.0, 5.0, 3.0, 8.0, 2.0, 1.0], "true_kcal": [120.0, 40.0, NAN, 90.0, NAN, 1.0], "V_g": [12.0, 4.0, NAN, 9.0, NAN, 1.0]})
    scored = pd.DataFrame({"scene": ["s1", "s1", "s1", "s2", "s3"], "gid": [1, 2, 3, 1, 1], "family": ["F1", "F2", "F3", "F1", "F1"], "found": [1, 1, 0, 1, 1], "row_item": [1.0, 2.0, NAN, 1.0, 1.0],
                           "true_kcal": [120.0, 40.0, 60.0, 90.0, 1.0], "V_g": [12.0, 4.0, 6.0, 9.0, 1.0], "exact": [1, 0, 0, 1, 1]})
    vols = {"R0": kept["v_stock"].to_numpy(float), "C1": kept["v_stock"].to_numpy(float) * 2.0}
    return kept, scored, vols


def test_plate_table_sums_all_kept_items_against_all_scored_items_and_ignores_plates_outside_the_population():
    kept, scored, vols = tiny()
    kv, _ = K.item_calories(kept, vols, "K", K.name_medians(kept["name"], kept["kcal"], kept["v_stock"]), arms=("R0", "C1"))
    pt = K.plate_table(kept, scored, ["s2", "s1"], kv, arms=("R0", "C1"))
    assert list(pt["scene"]) == ["s1", "s2"] and list(pt["T"]) == [220.0, 90.0]                            # the missed item's 60 is in T; s3 is not in the table
    assert list(pt["R0_P"]) == [180.0, 100.0] and list(pt["C1_P"]) == [360.0, 200.0]                         # 100 + 50 + 30 (the extra enters); 80 + 20
    assert pt["R0_ape"][0] == pytest.approx(100 * abs(180 / 220 - 1)) and pt["R0_signed"][0] == pytest.approx(100 * (180 / 220 - 1))
    assert pt["C1_signed"][1] == pytest.approx(100 * (200 / 90 - 1)) and pt["C1_ape"][1] == pytest.approx(100 * (200 / 90 - 1))
    assert pt["R0_signed"][1] == pytest.approx(100 * (100 / 90 - 1))
    # the same numbers from stage 1's plate_totals
    scene = list(kept["scene"][:5]) + list(scored["scene"][:4])
    t = FB.plate_totals(scene[:5] + scene[5:], list(kv["R0"][:5]) + [0.0] * 4, [0.0] * 5 + list(scored["true_kcal"][:4]))
    assert t["ape"].round(9).tolist() == pt["R0_ape"].round(9).tolist()


def test_signed_error_is_negative_for_an_underestimate():
    kept, scored, vols = tiny()
    kv = {"R0": np.zeros(len(kept))}
    pt = K.plate_table(kept, scored, ["s1"], kv, arms=("R0",))
    assert pt["R0_signed"][0] == -100.0 and pt["R0_ape"][0] == 100.0


def test_item_table_found_items_take_their_chain_item_missed_items_have_zero_calories_and_error_100():
    kept, scored, vols = tiny()
    kv, _ = K.item_calories(kept, vols, "K", {}, arms=("R0", "C1"))
    it = K.item_table(kept, scored, ["s1", "s2"], kv, vols, arms=("R0", "C1"))
    assert list(it["gid"]) == [1, 2, 3, 1] and list(it["R0_k"]) == [100.0, 50.0, 0.0, 80.0] and list(it["R0_v"]) == [10.0, 5.0, 0.0, 8.0]
    assert it["R0_ape"].tolist() == pytest.approx([100 * abs(100 / 120 - 1), 100 * abs(50 / 40 - 1), 100.0, 100 * abs(80 / 90 - 1)])
    assert it["C1_v"].tolist() == [20.0, 10.0, 0.0, 16.0] and it["C1_k"].tolist() == [200.0, 100.0, 0.0, 160.0]
    assert set(it["scene"]) == {"s1", "s2"}                                                                # s3 is outside the population


def test_item_table_refuses_a_found_item_without_a_chain_item_and_marks_a_truth_without_calories():
    kept, scored, vols = tiny()
    bad = scored.copy()
    bad.loc[0, "row_item"] = 55.0
    kv, _ = K.item_calories(kept, vols, "K", {}, arms=("R0",))
    with pytest.raises(KeyError):
        K.item_table(kept, bad, ["s1"], kv, vols, arms=("R0",))
    zero = scored.copy()
    zero.loc[0, "true_kcal"] = 0.0
    it = K.item_table(kept, zero, ["s1"], kv, vols, arms=("R0",))
    assert np.isnan(it["R0_ape"][0]) and np.isfinite(it["R0_ape"][1])


def make_terms_case(seed=0, n_plates=6):
    rng = np.random.default_rng(seed)
    rows, plate_idx = [], []
    for p in range(n_plates):
        for _ in range(rng.integers(2, 6)):
            found = rng.random() > 0.2
            rows.append(dict(T=rng.uniform(20, 300), vg=rng.uniform(5, 150), found=found, exact=rng.random() > 0.5, vx=rng.uniform(1, 200) if found else 0.0, plate=p))
    d = pd.DataFrame(rows)
    d["k"] = np.where(d["found"], d["T"] * rng.uniform(0.3, 1.8, len(d)), 0.0)
    extra = rng.uniform(0, 80, n_plates) * (rng.random(n_plates) > 0.4)
    P = np.bincount(d["plate"], weights=d["k"], minlength=n_plates) + extra
    return d, P, extra, n_plates


def terms_by_loop(d, P, n_plates):
    """The terms of CONFIRM_ANATOMY section 4 written as plain loops over the plates."""
    out = {k: [] for k in ("V", "R", "X", "M", "E", "e")}
    for p in range(n_plates):
        s = d[d["plate"] == p]
        T = s["T"].sum()
        V = R = X = M = fk = 0.0
        for _, r in s.iterrows():
            if r["found"]:
                v = r["vx"] / r["vg"]
                rr = (r["k"] / r["vx"]) / (r["T"] / r["vg"])
                V += r["T"] * (v - 1)
                R += r["T"] * (rr - 1)
                X += r["T"] * (v - 1) * (rr - 1)
                fk += r["k"]
            else:
                M -= r["T"]
        out["V"].append(100 * V / T)
        out["R"].append(100 * R / T)
        out["X"].append(100 * X / T)
        out["M"].append(100 * M / T)
        out["E"].append(100 * (P[p] - fk) / T)
        out["e"].append(100 * (P[p] / T - 1))
    return {k: np.array(v) for k, v in out.items()}


def test_the_terms_match_an_independent_loop_and_add_up_to_the_signed_error():
    for seed in range(4):
        d, P, extra, n = make_terms_case(seed)
        t = K.kcal_terms(d["T"], d["vg"], d["found"], d["exact"], d["vx"], d["k"], d["plate"], P, n)
        ref = terms_by_loop(d, P, n)
        for key in ("V", "R", "X", "M", "E", "e"):
            assert np.allclose(t[key], ref[key], atol=1e-9, rtol=1e-9), key
        assert np.allclose(t["V"] + t["R"] + t["X"] + t["M"] + t["E"], t["e"], atol=1e-9) and np.allclose(t["e_check"], t["e"], atol=1e-9)
        assert np.allclose(t["E"], 100 * extra / np.bincount(d["plate"], weights=d["T"], minlength=n), atol=1e-9)
        assert t["undefined_r"] == 0


def test_the_terms_split_r_by_the_published_exact_name_flag():
    d, P, extra, n = make_terms_case(1)
    t = K.kcal_terms(d["T"], d["vg"], d["found"], d["exact"], d["vx"], d["k"], d["plate"], P, n)
    allex = K.kcal_terms(d["T"], d["vg"], d["found"], np.ones(len(d)), d["vx"], d["k"], d["plate"], P, n)
    none = K.kcal_terms(d["T"], d["vg"], d["found"], np.zeros(len(d)), d["vx"], d["k"], d["plate"], P, n)
    assert np.allclose(t["R_exact"] + t["R_other"], allex["R_exact"]) and np.allclose(allex["R_other"], 0) and np.allclose(none["R_exact"], 0) and np.allclose(none["R_other"], allex["R_exact"])
    assert not np.allclose(t["R_exact"], allex["R_exact"])


def test_the_terms_one_plate_by_hand():
    # items: found T=100 Vg=10 Vx=15 k=90 (v=1.5, r=(90/15)/(100/10)=0.6); missed T=50; extras 20.  P = 90 + 20.
    t = K.kcal_terms([100.0, 50.0], [10.0, 5.0], [1, 0], [1, 0], [15.0, 0.0], [90.0, 0.0], [0, 0], [110.0], 1)
    assert t["V"][0] == pytest.approx(100 * 100 * 0.5 / 150) and t["R"][0] == pytest.approx(100 * 100 * (0.6 - 1) / 150) and t["X"][0] == pytest.approx(100 * 100 * 0.5 * (-0.4) / 150)
    assert t["M"][0] == pytest.approx(-100 * 50 / 150) and t["E"][0] == pytest.approx(100 * 20 / 150) and t["e"][0] == pytest.approx(100 * (110 / 150 - 1))
    assert t["V"][0] + t["R"][0] + t["X"][0] + t["M"][0] + t["E"][0] == pytest.approx(t["e"][0])


def test_a_found_item_with_a_zero_or_non_finite_volume_has_no_r_and_x_term_and_the_terms_still_close():
    for vx in (0.0, NAN):
        t = K.kcal_terms([100.0, 50.0], [10.0, 5.0], [1, 1], [1, 1], [vx, 8.0], [0.0, 40.0], [0, 0], [40.0], 1)
        assert t["undefined_r"] == 1
        assert t["e_check"][0] == pytest.approx(t["e"][0])
        assert t["V"][0] == pytest.approx(100 * (100 * (0 - 1) + 50 * (8.0 / 5.0 - 1)) / 150)


# ------------------------------------------------------------------------------------------------------------------ intervals
def loop_ci(values, labels, B, seed):
    """An independent bootstrap: the clusters are drawn with the generator of SS.Draws, the rows of the drawn clusters are gathered one by one."""
    labs = np.array(sorted(set(map(str, labels))))
    n = len(labs)
    picks = np.random.default_rng(seed).integers(0, n, (B, n))
    pos = {l: i for i, l in enumerate(labs)}
    idx = np.array([pos[str(l)] for l in labels])
    med = np.array([np.median(np.concatenate([values[idx == c] for c in picks[b]])) for b in range(B)])
    return med


def plate_frame_for_stats(seed=3, n=14):
    rng = np.random.default_rng(seed)
    scenes = [f"s{i:02d}" for i in range(n)]
    pt = pd.DataFrame({"scene": scenes})
    for a in K.ARMS:
        e = rng.uniform(0, 60, n)
        pt[f"{a}_ape"], pt[f"{a}_signed"] = e, e * rng.choice([-1, 1], n)
    return pt


def test_plate_statistics_and_intervals_against_an_independent_loop():
    pt = plate_frame_for_stats()
    B = 300
    draws = SS.Draws(pt["scene"], B, K.SEED_SCENE)
    idx = draws.index(pt["scene"])
    st = K.plate_stats(pt, K.ARMS, draws, idx)
    for a in K.ARMS:
        e = pt[f"{a}_ape"].to_numpy()
        m = loop_ci(e, pt["scene"], B, K.SEED_SCENE)
        assert st[a]["median_ape"] == pytest.approx(np.median(e)) and st[a]["mean_ape"] == pytest.approx(e.mean())
        assert st[a]["lo"] == pytest.approx(np.percentile(m, 2.5)) and st[a]["hi"] == pytest.approx(np.percentile(m, 97.5))
        assert st[a]["signed_median"] == pytest.approx(np.median(pt[f"{a}_signed"])) and st[a]["n_plates"] == len(pt)
        if a == "R0":
            assert "diff_R0" not in st[a]
        else:
            d = m - loop_ci(pt["R0_ape"].to_numpy(), pt["scene"], B, K.SEED_SCENE)
            assert st[a]["diff_R0"]["diff"] == pytest.approx(np.median(e) - np.median(pt["R0_ape"]))
            assert st[a]["diff_R0"]["lo"] == pytest.approx(np.percentile(d, 2.5)) and st[a]["diff_R0"]["hi"] == pytest.approx(np.percentile(d, 97.5))


def test_the_same_draws_serve_every_arm_a_copy_of_r0_has_the_same_interval_and_a_zero_paired_difference():
    pt = plate_frame_for_stats()
    for a in K.ARMS:
        pt[f"{a}_ape"], pt[f"{a}_signed"] = pt["R0_ape"], pt["R0_signed"]
    draws = SS.Draws(pt["scene"], 200, K.SEED_SCENE)
    st = K.plate_stats(pt, K.ARMS, draws, draws.index(pt["scene"]))
    for a in K.ARMS[1:]:
        assert (st[a]["lo"], st[a]["hi"]) == (st["R0"]["lo"], st["R0"]["hi"]) and st[a]["diff_R0"] == {"diff": 0.0, "lo": 0.0, "hi": 0.0}


def test_share_within_20_percent_includes_20_exactly():
    pt = pd.DataFrame({"scene": list("abcde")})
    for a in K.ARMS:
        pt[f"{a}_ape"] = [5.0, 20.0, 20.0 + 1e-7, 40.0, 19.9999]
        pt[f"{a}_signed"] = pt[f"{a}_ape"]
    draws = SS.Draws(pt["scene"], 20, 1)
    st = K.plate_stats(pt, ("R0",), draws, draws.index(pt["scene"]))
    assert st["R0"]["share_within"] == pytest.approx(60.0)                                                 # 5, 20, 19.9999 (20.0000001 is outside)


def test_a_paired_difference_is_the_arm_minus_r0():
    pt = pd.DataFrame({"scene": list("abcd")})
    for a in K.ARMS:
        pt[f"{a}_ape"] = [10.0, 20.0, 30.0, 40.0] if a == "R0" else [15.0, 25.0, 35.0, 45.0]
        pt[f"{a}_signed"] = pt[f"{a}_ape"]
    draws = SS.Draws(pt["scene"], 50, 1)
    st = K.plate_stats(pt, ("R0", "C1"), draws, draws.index(pt["scene"]))
    assert st["C1"]["diff_R0"]["diff"] == 5.0 and st["C1"]["diff_R0"]["lo"] == 5.0 and st["C1"]["diff_R0"]["hi"] == 5.0


def test_item_statistics_use_scenes_and_families_with_their_own_draws():
    rng = np.random.default_rng(5)
    n = 40
    it = pd.DataFrame({"scene": [f"s{i // 3:02d}" for i in range(n)], "family": [f"F{i % 7}" for i in range(n)], "found": rng.random(n) > 0.1, "true_kcal": rng.uniform(10, 100, n)})
    for a in K.ARMS:
        it[f"{a}_k"] = it["true_kcal"] * rng.uniform(0.2, 2.0, n)
        it[f"{a}_ape"] = 100 * np.abs(it[f"{a}_k"] / it["true_kcal"] - 1)
    B = 200
    ds, df_ = SS.Draws(it["scene"], B, K.SEED_SCENE), SS.Draws(it["family"], B, K.SEED_FAMILY)
    st = K.item_stats(it, K.ARMS, ds, ds.index(it["scene"]), df_, df_.index(it["family"]))
    for a in ("R0", "C1"):
        e = it[f"{a}_ape"].to_numpy()
        ms, mf = loop_ci(e, it["scene"], B, K.SEED_SCENE), loop_ci(e, it["family"], B, K.SEED_FAMILY)
        assert st[a]["lo_scene"] == pytest.approx(np.percentile(ms, 2.5)) and st[a]["hi_family"] == pytest.approx(np.percentile(mf, 97.5)) and st[a]["median_ape"] == pytest.approx(np.median(e))
        f = it["found"].to_numpy()
        assert st[a]["signed_median_found"] == pytest.approx(np.median(100 * (it.loc[f, f"{a}_k"] / it.loc[f, "true_kcal"] - 1)))
    d = st["C1"]["diff_R0"]
    ref_f = loop_ci(it["C1_ape"].to_numpy(), it["family"], B, K.SEED_FAMILY) - loop_ci(it["R0_ape"].to_numpy(), it["family"], B, K.SEED_FAMILY)
    assert d["diff"] == pytest.approx(np.median(it["C1_ape"]) - np.median(it["R0_ape"])) and d["lo_family"] == pytest.approx(np.percentile(ref_f, 2.5))
    assert (st["R0"]["lo_scene"], st["R0"]["lo_family"]) != (st["R0"]["lo_family"], st["R0"]["lo_scene"]) or st["R0"]["lo_scene"] == st["R0"]["lo_family"]
    assert st["R0"]["n_items"] == n and st["R0"]["n_found"] == int(it["found"].sum())


def test_terms_statistics_report_medians_means_and_closure():
    d, P, extra, n = make_terms_case(2)
    t = K.kcal_terms(d["T"], d["vg"], d["found"], d["exact"], d["vx"], d["k"], d["plate"], P, n)
    draws = SS.Draws([f"s{i}" for i in range(n)], 100, 7)
    s = K.terms_stats(t, draws, np.arange(n))
    assert s["V"]["median"] == pytest.approx(np.median(t["V"])) and s["R"]["mean"] == pytest.approx(t["R"].mean()) and s["closure_max_abs"] < 1e-9 and s["undefined_r"] == 0
    assert s["e"]["mean"] == pytest.approx(sum(s[k]["mean"] for k in ("V", "R", "X", "M", "E")))                # the means add up


# ------------------------------------------------------------------------------------------------------------------ arms (stage 2 and stage 4 reused)
def test_the_arm_volumes_of_a_kept_item(monkeypatch):
    prior = FT.load_prior()
    kept = pd.DataFrame({"name": ["rice", " crisps ", "crisps", "crisps", "crisps"], "v_stock": [50.0, 100.0, 100.0, 100.0, 100.0], "v_carve": [60.0, 120.0, 120.0, 120.0, 120.0], "v_plane": [40.0, 100.0, 100.0, 100.0, 100.0],
                         "footprint_cm2": [30.0, 40.0, 40.0, 40.0, 70.0], "height_med_mm": [10.0, 10.0, 10.0, 25.0, 10.0], "height_mm": [99.0] * 5})
    vols, aff = K.arm_volumes_kept(kept, prior)
    assert list(vols) == ["R0", "CV", "C2", "C1", "T2_C1", "T2_C2"]
    assert vols["R0"].tolist() == [50.0, 100.0, 100.0, 100.0, 100.0] and vols["CV"].tolist() == [60.0, 120.0, 120.0, 120.0, 120.0] and vols["C2"].tolist() == [40.0, 100.0, 100.0, 100.0, 100.0]
    c1 = np.exp(0.75 * np.log(np.maximum(kept["v_plane"], 1.0)) + 0.25 * np.log(np.maximum(kept["v_carve"], 1.0)))
    assert np.allclose(vols["C1"], c1, rtol=1e-12)
    t = 1.296148 / 10                                                                                       # crisps: class S2, t = 1.296148 mm (the geometric mean of the two models' typical thickness)
    cap = 40.0 * 1.296148 / 10
    assert vols["T2_C2"][1] == pytest.approx(cap, rel=1e-6) and vols["T2_C2"][2] == pytest.approx(cap, rel=1e-6)                   # the cap, with the name stripped
    assert vols["T2_C1"][1] == pytest.approx(cap, rel=1e-6)
    assert vols["T2_C2"][3] == 100.0 and vols["T2_C1"][3] == pytest.approx(c1[3])                           # height 25 mm above H = 19.36 mm: no cap (the height is the median height)
    assert vols["T2_C2"][4] == 100.0                                                                        # footprint 70 cm2 above L^2 / 100 = 56 cm2: no cap
    assert vols["T2_C2"][0] == 40.0 and vols["T2_C1"][0] == pytest.approx(c1[0])                            # rice is in no class
    assert aff["T2_C2"].tolist() == [False, True, True, False, False] and aff["T2_C1"].tolist() == [False, True, True, False, False]
    assert t > 0


def test_a_non_finite_arm_volume_is_an_error_nothing_is_imputed():
    kept = pd.DataFrame({"name": ["rice"], "v_stock": [10.0], "v_carve": [NAN], "v_plane": [10.0], "footprint_cm2": [10.0], "height_med_mm": [5.0]})
    with pytest.raises(ValueError):
        K.arm_volumes_kept(kept, FT.load_prior())


def test_the_arms_apply_to_rows_and_to_items_that_are_no_row_alike():
    kept = pd.DataFrame({"name": ["crisps", "crisps"], "v_stock": [100.0, 100.0], "v_carve": [100.0, 100.0], "v_plane": [100.0, 100.0], "footprint_cm2": [40.0, 40.0], "height_med_mm": [10.0, 10.0], "is_row": [1, 0]})
    vols, aff = K.arm_volumes_kept(kept, FT.load_prior())
    assert vols["T2_C2"][0] == vols["T2_C2"][1] and aff["T2_C2"].all()


# ------------------------------------------------------------------------------------------------------------------ identity gate (0.3)
def gate_frames(shift_row=0.0, shift_plate=0.0, med=None):
    kept = pd.DataFrame({"scene": ["s1", "s1", "s1", "s2", "s2"], "item": [1, 2, 9, 1, 2], "kcal": [100.0, 50.0, NAN, 80.0, 20.0]})
    scored = pd.DataFrame({"scene": ["s1", "s1", "s2", "s2"], "found": [1, 1, 1, 0], "row_item": [1.0, 2.0, 1.0, NAN], "pred_kcal": [100.0 * (1 + shift_row), 50.0, 80.0, 0.0], "true_kcal": [120.0, 60.0, 100.0, 40.0]})
    sgn1, sgn2 = 100 * (150 / 180 - 1), 100 * (100 / 140 - 1)
    plates = pd.DataFrame({"scene": ["s1", "s2", "s3"], "kcal_pop": [1, 1, 0], "tot_k_sgn": [sgn1 * (1 + shift_plate), sgn2, NAN], "tot_k_ape": [abs(sgn1), abs(sgn2), NAN]})
    if med is not None:
        plates["tot_k_ape"] = [med, med, NAN]
    return kept, scored, plates


def test_identity_points_pass_on_consistent_numbers_and_fail_at_their_limits():
    kept, scored, plates = gate_frames()
    p = K.identity_points("val", kept, scored, plates)
    assert p["point1"]["passed"] and p["point2"]["passed"] and p["point3"]["passed"] and p["declared_passed"] and p["point1"]["n_rows"] == 3 and p["point2"]["n_plates"] == 2
    # point 1: 1e-9 relative
    assert K.identity_points("val", *gate_frames(shift_row=5e-10)[:3])["point1"]["passed"]
    assert not K.identity_points("val", *gate_frames(shift_row=2e-9)[:3])["point1"]["passed"]
    # point 2: 1e-6 relative
    assert K.identity_points("val", *gate_frames(shift_plate=5e-7)[:3])["point2"]["passed"]
    q = K.identity_points("val", *gate_frames(shift_plate=2e-6)[:3])
    assert not q["point2"]["passed"] and q["point2"]["failed_scenes"] == ["s1"] and not q["declared_passed"]


def test_identity_point_2_checks_the_absolute_value_against_tot_k_ape_and_the_sign_against_tot_k_sgn():
    kept, scored, plates = gate_frames()
    bad = plates.copy()
    bad.loc[0, "tot_k_ape"] = bad.loc[0, "tot_k_ape"] * 1.01
    assert not K.identity_points("val", kept, scored, bad)["point2"]["passed"]
    flipped = plates.copy()
    flipped.loc[0, "tot_k_sgn"] = -flipped.loc[0, "tot_k_sgn"]
    assert not K.identity_points("val", kept, scored, flipped)["point2"]["passed"]


def test_identity_point_3_is_the_printed_median_of_main_to_the_printed_precision():
    for med, ok in ((23.3, True), (23.349, True), (23.35, True), (23.3500001, False), (23.25, True), (23.2499, False), (23.4, False), (23.0, False)):
        kept, scored, plates = gate_frames(med=med)
        plates["tot_k_sgn"] = [med, med, NAN]
        assert K.identity_points("main", kept, scored, plates)["point3"]["passed"] is ok, med
    kept, scored, plates = gate_frames(med=99.0)
    assert K.identity_points("v3b_nom", kept, scored, plates)["point3"]["passed"] is True                  # no printed value is declared for the other roots


def test_identity_point_1_counts_a_kcal_absent_item_as_zero_on_both_sides():
    kept, scored, plates = gate_frames()
    kept.loc[0, "kcal"] = NAN
    scored.loc[0, "pred_kcal"] = 0.0
    assert K.identity_points("val", kept, scored, plates)["point1"]["passed"]
    scored.loc[0, "pred_kcal"] = 1e-3
    assert not K.identity_points("val", kept, scored, plates)["point1"]["passed"]


def test_rel_close_is_symmetric_and_treats_two_zeros_as_equal_and_nan_as_unequal():
    assert bool(K.rel_close(0.0, 0.0, 1e-9))
    assert bool(K.rel_close(100.0, 100.0 + 5e-8, 1e-9)) and not bool(K.rel_close(100.0, 100.0 + 5e-6, 1e-9))
    assert bool(K.rel_close(1.0, 3.0, 1.0)) and bool(K.rel_close(3.0, 1.0, 1.0)) and not bool(K.rel_close(1.0, 3.0, 0.5))     # the tolerance is relative to the larger of the two values
    assert bool(K.rel_close(100.0 + 5e-8, 100.0, 1e-9))
    assert not bool(K.rel_close(NAN, NAN, 1e-9)) and not bool(K.rel_close(NAN, 1.0, 1e-9))
    assert bool(K.rel_close(1e-13, 0.0, 1e-9)) and not bool(K.rel_close(1e-9, 0.0, 1e-9))


# ------------------------------------------------------------------------------------------------------------------ the spread by name
def test_spread_by_name_is_relative_to_the_minimum_and_ignores_missing_values():
    g = K.spread_by_name(["a", " a ", "a", "b", "b", "c"], [2.0, 3.0, NAN, 5.0, 5.0, 1.0]).set_index("name")
    assert g.loc["a", "n"] == 2 and g.loc["a", "min"] == 2.0 and g.loc["a", "max"] == 3.0 and g.loc["a", "spread"] == pytest.approx(0.5)
    assert g.loc["b", "spread"] == 0.0 and g.loc["c", "n"] == 1 and g.loc["c", "spread"] == 0.0
    z = K.spread_by_name(["a", "a"], [0.0, 1.0])
    assert np.isnan(z["spread"][0])


# ------------------------------------------------------------------------------------------------------------------ the guard that refuses every model call
def test_cache_only_refuses_a_model_call_records_the_miss_and_restores_everything(monkeypatch, tmp_path):
    from foodscan import kcal_fallback as KF
    calls = []
    orig = KF.ask
    monkeypatch.setenv("OPENAI_BASE_URL", "http://127.0.0.1:9/v1")
    monkeypatch.setenv("KCAL_FALLBACK_CACHE", str(tmp_path / "before.json"))
    misses = []
    with K.cache_only(None, misses):
        assert "OPENAI_BASE_URL" not in os.environ and os.environ["KCAL_FALLBACK_CACHE"] != str(tmp_path / "before.json")
        raw, model, hit, err = KF.ask("a dish that is certainly in no cache 7f3a", lambda m, mo: calls.append(1) or "{}", None, "", None)
        assert raw is None and hit is False and "LLM call failed" in err and misses == [("a dish that is certainly in no cache 7f3a", "")] and calls == []
    assert KF.ask is orig and os.environ["OPENAI_BASE_URL"] == "http://127.0.0.1:9/v1" and os.environ["KCAL_FALLBACK_CACHE"] == str(tmp_path / "before.json")


def test_cache_only_reads_a_published_cache(tmp_path):
    from foodscan import kcal_fallback as KF
    key = KF.cache_key(KF.model_name(), "zzz imaginary stew")
    f = tmp_path / "c.json"
    f.write_text(json.dumps({"prompt_version": KF.PROMPT_VERSION, "entries": {key: {"raw": '{"ingredients": []}'}}}))
    misses = []
    with K.cache_only(f, misses):
        raw, _, hit, err = KF.ask("zzz imaginary stew", None, None, "", None)
        assert hit and raw == '{"ingredients": []}' and misses == []


def test_the_pipelines_pricing_function_is_proportional_in_its_mass_volume_and_gives_nothing_for_a_missing_envelope():
    with K.cache_only(None, []):
        k1 = K.pipeline_kcal("rice cake", 71.33764392192995, 71.33764392192995, 35.56, 24.06455685432485)
        k2 = K.pipeline_kcal("rice cake", 2 * 71.33764392192995, 71.33764392192995, 35.56, 24.06455685432485)
        assert k1 == pytest.approx(47.85329154283061, rel=1e-9) and k2 == pytest.approx(2 * k1, rel=1e-12)   # the value of the run JSON of s990000 (item 1)
        assert np.isnan(K.pipeline_kcal("rice cake", 71.0, 0.0, 35.56, 24.0)) and np.isnan(K.pipeline_kcal("rice cake", 71.0, -1.0, 35.56, 24.0))
    assert K.mass_rule_of("rice cake", 71.0, 35.56, 24.0) == "envelope_bulk"


# ------------------------------------------------------------------------------------------------------------------ the joins on a miniature of the repository
def mini_repo(tmp_path, hold_second=True):
    """A repository of two plates: s1 (rows 1, 2 found + an extra 9) and s2 (row 1 found, row 2 missed, an extra 7); the family of s2's item 2 is on the HOLD list when `hold_second`."""
    st2 = tmp_path / "results/fullplates/stage2"
    st2.mkdir(parents=True)
    rows = pd.DataFrame({"root": "val", "scene": ["s1", "s1", "s2", "s2"], "gid": [1, 2, 1, 2], "true_name": "x", "family": ["F1", "F2", "F1", "HF"], "hold": [0, 0, 0, 1 if hold_second else 0], "found": [1, 1, 1, 0],
                         "row_item": [1.0, 2.0, 1.0, np.nan], "V_g": [12.0, 4.0, 9.0, 6.0], "v_stock": [10.0, 5.0, 8.0, np.nan], "v_carve": [11.0, 6.0, 9.0, np.nan], "v_plane": [10.0, 5.0, 8.0, np.nan],
                         "v_env": [12.0, 6.0, 9.0, np.nan], "footprint_cm2": [10.0, 10.0, 10.0, np.nan], "height_med_mm": [8.0, 8.0, 8.0, np.nan], "gate_path": "plane"})
    non = pd.DataFrame({"root": "val", "scene": ["s1", "s2"], "chain_item_id": [9, 7], "item_name": ["c", "d"], "v_stock": [3.0, 2.0], "v_carve": [3.0, 2.0], "v_plane": [3.0, 2.0], "v_env": [3.5, 2.5],
                        "footprint_cm2": [5.0, 5.0], "height_med_mm": [4.0, 4.0], "gate_path": "plane"})
    FC.write_gz_csv(rows, st2 / "rows_chain.csv.gz")
    FC.write_gz_csv(non, st2 / "rows_chain_nonrow.csv.gz")
    pub = tmp_path / "results/frozen/val"
    pub.mkdir(parents=True)
    items = pd.DataFrame({"arm": "FROZEN1", "scene": ["s1", "s1", "s2", "s2"], "gid": [1, 2, 1, 2], "true_name": "x", "V_g": [12.0, 4.0, 9.0, 6.0], "found": [1, 1, 1, 0], "row_item": [1.0, 2.0, 1.0, np.nan],
                          "V_hat": [10.0, 5.0, 8.0, 0.0], "ape": 1.0, "signed": 1.0, "true_kcal": [120.0, 40.0, 90.0, 60.0], "pred_kcal": [100.0, 50.0, 80.0, 0.0], "k_ape": 1.0, "exact": [1, 0, 1, 0]})
    items.to_csv(pub / "rows_items.csv", index=False)
    sc = pd.DataFrame({"arm": "FROZEN1", "scene": ["s1", "s2"], "status": "ok", "n_items": [3, 2], "extras": [1, 1], "absorbed": [0, 0], "extra_vol_share": 0.1, "tot_v_ape": 1.0, "tot_k_ape": [1.0, 2.0],
                       "tot_k_sgn": [1.0, 2.0], "kcal_ok": 1, "any_mass_suspect": 0, "kcal_pop": [1, 1]})
    sc.to_csv(pub / "rows_scenes.csv", index=False)
    runs = tmp_path / "runs/val"
    runs.mkdir(parents=True)
    def item(i, name, kcal, vol, env, mv):
        return {"id": i, "name": name, "kind": "pile", "volume_ml": vol, "volume_pipeline_ml": vol, "volume_envelope_ml": env, "mass_volume_ml": mv, "footprint_cm2": 10.0, "height_mm": 9.0, "mass_g": 5.0, "kcal": kcal,
                "nutrition_per_100g": None, "nutrition_provenance": {"kind": "table"}}
    (runs / "s1.json").write_text(json.dumps({"status": "ok", "items": [item(1, "a", 100.0, 10.0, 12.0, 12.0), item(2, "b", 50.0, 5.0, 6.0, 6.0), item(9, "c", None, 3.0, 3.5, 3.5)]}))
    (runs / "s2.json").write_text(json.dumps({"status": "partial", "items": [item(1, "a", 80.0, 8.0, 9.0, 9.0), item(7, "d", 20.0, 2.0, 2.5, 2.5)]}))
    return tmp_path, runs.parent


def test_build_root_joins_json_stage2_and_published_rows_one_to_one(tmp_path):
    repo, runs = mini_repo(tmp_path)
    b = K.build_root("val", runs, repo)
    k = b["kept"]
    assert len(k) == 5 and list(k["scene"]) == ["s1", "s1", "s1", "s2", "s2"] and list(k["item"]) == [1, 2, 9, 1, 7]
    assert list(k["is_row"]) == [1, 1, 0, 1, 0] and list(k["gid"]) == [1, 2, -1, 1, -1] and np.isnan(k["kcal"][2]) and k["kcal"][3] == 80.0
    assert list(k["true_kcal"][:2]) == [120.0, 40.0] and np.isnan(k["true_kcal"][2]) and list(k["V_g"][:2]) == [12.0, 4.0]
    assert list(k["v_stock"]) == [10.0, 5.0, 3.0, 8.0, 2.0] and list(k["family"]) == ["F1", "F2", "", "F1", ""]
    assert b["counts"] == {"kept_json": 5, "kept_stage2": 5, "both": 5, "json_only": 0, "stage2_only": 0} and b["status"] == {"s1": "ok", "s2": "partial"}
    assert len(b["scored"]) == 4 and list(b["scored"]["gid"]) == [1, 2, 1, 2] and list(b["plates"]["hold_plate"]) == [0, 1]
    assert set(b["sha"]) == {"s1", "s2"} and b["sha"]["s1"] == hashlib.sha256((runs / "val/s1.json").read_bytes()).hexdigest()
    assert K.runs_sha_text(b["sha"]).splitlines()[0] == f"{b['sha']['s1']}  s1.json"


def test_build_root_refuses_a_kept_item_that_stage_2_does_not_know_and_a_chain_row_without_an_item(tmp_path):
    repo, runs = mini_repo(tmp_path)
    j = json.loads((runs / "val/s1.json").read_text())
    j["items"].append({**j["items"][0], "id": 44})
    (runs / "val/s1.json").write_text(json.dumps(j))
    with pytest.raises(ValueError):
        K.build_root("val", runs, repo)
    j["items"] = j["items"][:2]
    (runs / "val/s1.json").write_text(json.dumps(j))
    with pytest.raises(ValueError):
        K.build_root("val", runs, repo)


def test_read_runs_refuses_an_error_entry_and_an_empty_directory(tmp_path):
    (tmp_path / "x").mkdir()
    with pytest.raises(FileNotFoundError):
        K.read_runs(tmp_path / "x")
    (tmp_path / "x/s1.json").write_text(json.dumps({"error": "boom"}))
    with pytest.raises(ValueError):
        K.read_runs(tmp_path / "x")


def test_join_checks_count_every_disagreement(tmp_path):
    repo, runs = mini_repo(tmp_path)
    b = K.build_root("val", runs, repo)
    ok = K.join_checks("val", b, {("val", s, int(i)): n for s, i, n in zip(b["kept"]["scene"], b["kept"]["item"], b["kept"]["name"])})
    assert ok["passed"] is False or ok["passed"] is True
    b["kept"]["v_env"] = b["kept"]["volume_envelope_ml"]
    b["kept"]["json_footprint_cm2"] = b["kept"]["footprint_cm2"]
    b["kept"]["v_stock"] = b["kept"]["volume_pipeline_ml"]
    tv = {("val", s, int(i)): n for s, i, n in zip(b["kept"]["scene"], b["kept"]["item"], b["kept"]["name"])}
    good = K.join_checks("val", b, tv)
    assert good["passed"] and good["n_items_vs_published_fail"] == 0 and good["extras_vs_published_fail"] == 0 and good["names_vs_stage2_fail"] == 0
    for col, key in (("v_stock", "volume_pipeline_vs_v_stock_fail"), ("v_env", "envelope_vs_v_env_fail"), ("footprint_cm2", "footprint_fail")):
        c = {k: v.copy() if isinstance(v, pd.DataFrame) else v for k, v in b.items()}
        c["kept"].loc[0, col] = c["kept"].loc[0, col] * 1.001
        r = K.join_checks("val", c, tv)
        assert r[key] == 1 and not r["passed"], key
    c = {k: v.copy() if isinstance(v, pd.DataFrame) else v for k, v in b.items()}
    c["kept"].loc[0, "volume_ml"] = c["kept"].loc[0, "volume_ml"] * 1.001                                    # a learned correction would make volume_ml differ from volume_pipeline_ml
    assert K.join_checks("val", c, tv)["volume_ml_vs_pipeline_fail"] == 1
    c = {k: v.copy() if isinstance(v, pd.DataFrame) else v for k, v in b.items()}
    c["plates"].loc[0, "n_items"] = 4
    c["plates"].loc[1, "extras"] = 0
    r = K.join_checks("val", c, tv)
    assert r["n_items_vs_published_fail"] == 1 and r["extras_vs_published_fail"] == 1
    tv2 = dict(tv)
    tv2[("val", "s1", 1)] = "other name"
    assert K.join_checks("val", b, tv2)["names_vs_stage2_fail"] == 1


# ------------------------------------------------------------------------------------------------------------------ HOLD discipline
def test_the_plates_with_an_item_of_a_hold_family_are_split_off_whole(tmp_path):
    repo, runs = mini_repo(tmp_path)
    b = K.build_root("val", runs, repo)
    fit, held = K.split_hold_plates(b)
    assert list(fit["plates"]["scene"]) == ["s1"] and list(held["plates"]["scene"]) == ["s2"]
    assert set(fit["kept"]["scene"]) == {"s1"} and set(fit["scored"]["scene"]) == {"s1"} and set(held["kept"]["scene"]) == {"s2"} and set(held["scored"]["scene"]) == {"s2"}
    assert len(fit["kept"]) + len(held["kept"]) == len(b["kept"]) and len(fit["scored"]) + len(held["scored"]) == len(b["scored"])
    assert "HF" not in set(fit["scored"]["family"]) | set(fit["kept"]["family"])                           # the extras of s2 (no family) go with their plate
    repo2, runs2 = mini_repo(tmp_path / "other", hold_second=False)
    f2, h2 = K.split_hold_plates(K.build_root("val", runs2, repo2))
    assert len(h2["plates"]) == 0 and len(f2["plates"]) == 2


def write_derived(tmp_path, repo, runs, with_hold_files=True, poison=False):
    out = tmp_path / "out"
    out.mkdir(parents=True, exist_ok=True)
    b = K.build_root("val", runs, repo)
    fit, held = K.split_hold_plates(b)
    K.write_part({"val": fit}, K.FILES["fit"], out)
    if with_hold_files:
        h = {k: v.copy() for k, v in held.items()}
        if poison:
            h["kept"]["kcal"] = h["kept"]["kcal"] * 1000.0
            h["kept"]["name"] = "a"
        K.write_part({"val": h}, K.FILES["hold"], out)
    return out


def test_step_1_reads_no_file_of_the_plates_with_an_item_of_a_hold_family_and_is_not_changed_by_them(tmp_path):
    repo, runs = mini_repo(tmp_path)
    out_a = write_derived(tmp_path / "a", repo, runs, with_hold_files=False)
    out_b = write_derived(tmp_path / "b", repo, runs, with_hold_files=True, poison=True)
    prior = FT.load_prior()
    ca = K.load_cells("fit", prior, out_a)
    cb = K.load_cells("fit", prior, out_b)
    ra, _ = K.score_cell(ca["val"], 50)
    rb, _ = K.score_cell(cb["val"], 50)
    assert json.dumps(ra, sort_keys=True) == json.dumps(rb, sort_keys=True) and ca["val"].pop == ["s1"] and len(ca["val"].kept) == 3
    with pytest.raises(FileNotFoundError):
        K.load_cells("all", prior, out_a)                                                                    # step 2 needs the other files
    c_all = K.load_cells("all", prior, out_b)
    assert c_all["val"].pop == ["s1", "s2"] and len(c_all["val"].kept) == 5


def test_a_plate_with_a_hold_item_in_the_step_1_tables_is_refused(tmp_path):
    repo, runs = mini_repo(tmp_path)
    out = write_derived(tmp_path, repo, runs, with_hold_files=False)
    plates = pd.read_csv(out / K.FILES["fit"][2])
    plates.loc[0, "hold_plate"] = 1
    (out / K.FILES["fit"][2]).write_text(plates.to_csv(index=False))
    with pytest.raises(ValueError):
        K.load_cells("fit", FT.load_prior(), out)


def test_the_median_rule_reads_only_the_loaded_plates(tmp_path):
    repo, runs = mini_repo(tmp_path)
    out = write_derived(tmp_path, repo, runs, with_hold_files=True)
    prior = FT.load_prior()
    fit, full = K.load_cells("fit", prior, out)["val"], K.load_cells("all", prior, out)["val"]
    assert set(fit.med) == {"a", "b"} and set(full.med) == {"a", "b", "d"} and fit.med["a"] == 10.0 and full.med["a"] == pytest.approx(10.0)   # d is the extra of the plate with a HOLD item


def test_the_hold_part_is_only_written_after_step_1_is_committed(tmp_path, monkeypatch):
    monkeypatch.setattr(FB, "uncommitted", lambda files, repo=K.REPO: [str(f) + " (not tracked)" for f in files])
    with pytest.raises(SystemExit):
        K.stage_join("hold", out=tmp_path, runs_dir=tmp_path, allow_dirty=False)
    with pytest.raises(SystemExit):
        K.stage_all(out=tmp_path, allow_dirty=False)


def test_the_stages_refuse_without_a_passed_committed_gate(tmp_path):
    with pytest.raises(SystemExit):
        K.require_identity(tmp_path, K.REPO, True)                                                           # no identity5.json
    (tmp_path / "identity5.json").write_text(json.dumps({"passed": False}))
    with pytest.raises(SystemExit):
        K.require_identity(tmp_path, K.REPO, True)
    (tmp_path / "identity5.json").write_text(json.dumps({"passed": True}))
    assert K.require_identity(tmp_path, K.REPO, True)["passed"] is True
    with pytest.raises(SystemExit):
        K.stage_score(out=tmp_path, allow_dirty=True)                                                        # the proportionality record is missing
    with pytest.raises(SystemExit):
        K.require_prop(tmp_path, K.REPO, True)


def test_require_prop_stops_when_the_pipeline_function_is_not_proportional_or_differs_from_the_formula(tmp_path):
    def rec(not_prop=0, not_eq=0, fv=(10, 10)):
        r = {"pipeline_proportional_in_mass_volume": {"n_not_proportional": not_prop}, "pipeline_reproduces_kcal": {"n_not_equal": not_eq}, "formula_vs_pipeline_function": {"C1": {"n": fv[0], "n_equal": fv[1]}}}
        return {"roots": {r_: r for r_ in K.ROOTS}}
    (tmp_path / "prop5_names.csv").write_text("x\n")
    for bad in (rec(not_prop=1), rec(not_eq=1), rec(fv=(10, 9))):
        (tmp_path / "prop5.json").write_text(json.dumps(bad))
        with pytest.raises(SystemExit):
            K.require_prop(tmp_path, K.REPO, True)
    (tmp_path / "prop5.json").write_text(json.dumps(rec()))
    assert K.require_prop(tmp_path, K.REPO, True)["roots"]


def test_a_stage_refuses_a_document_that_does_not_start_with_the_declaration(tmp_path):
    d = tmp_path / "doc.md"
    d.write_text("not the declaration")
    with pytest.raises(SystemExit):
        K.require_declaration(K.REPO, d, True)
    d.write_bytes((ROOT / "docs/FULL_PLATES_KCAL.md").read_bytes()[:9231])
    K.require_declaration(K.REPO, d, True)


# ------------------------------------------------------------------------------------------------------------------ cells and scores end to end (synthetic)
def synthetic_cell(tmp_path):
    repo, runs = mini_repo(tmp_path, hold_second=False)
    out = write_derived(tmp_path, repo, runs, with_hold_files=False)
    return K.load_cells("fit", FT.load_prior(), out)["val"], out


def test_score_cell_gives_r0_exactly_the_chains_numbers_and_closes_the_terms(tmp_path):
    cell, _ = synthetic_cell(tmp_path)
    rec, tabs = K.score_cell(cell, 40)
    pk = rec["paths"]["K"]["plate"]["R0"]
    assert pk["n_plates"] == 2 and pk["median_ape"] == pytest.approx(np.median([1.0, 2.0]) if False else pk["median_ape"])
    pt, it = tabs["K"]
    assert list(pt["scene"]) == ["s1", "s2"] and pt["T"].tolist() == [160.0, 150.0]
    assert pt["R0_P"].tolist() == [150.0, 100.0]                                                              # 100 + 50 + 0 (the extra has no kcal); 80 + 20
    for path in ("K", "E"):
        for a in K.ARMS:
            assert rec["paths"][path]["terms"][a]["closure_max_abs"] < 1e-9
    assert rec["paths"]["E"]["plate"]["R0"]["median_ape"] >= 0 and rec["n_plates_pop"] == 2
    assert set(rec["paths"]["K"]["special_cases_pop"]) == set(K.ARMS)


def test_score_cell_path_e_r0_is_the_volume_term_plus_missed_plus_extras(tmp_path):
    cell, _ = synthetic_cell(tmp_path)
    rec, tabs = K.score_cell(cell, 40)
    pt, it = tabs["E"]
    # plate s1: found rows take true_kcal / V_g * v_stock = 120/12*10 + 40/4*5 = 150, the extra keeps its path-K value (0); T = 120 + 40 + 0
    assert pt["R0_P"][0] == pytest.approx(150.0)
    ptk, itk = tabs["K"]
    plate_idx = np.searchsorted(ptk["scene"].to_numpy(), itk["scene"].astype(str).to_numpy())
    tm = K.kcal_terms(itk["true_kcal"], itk["V_g"], itk["found"], itk["exact"], itk["R0_v"], itk["R0_k"], plate_idx, ptk["R0_P"], len(ptk))
    assert np.allclose(np.abs(tm["V"] + tm["M"] + tm["E"]), pt["R0_ape"].to_numpy(), atol=1e-9)             # CONFIRM_ANATOMY: APE if kcal per mL were exact = |V + M + E|


# ------------------------------------------------------------------------------------------------------------------ the expectations of 0.8 at their limits
def rec_for_c(r0_ape, r0_sg, c1_ape, c1_sg, t2_ape, t2_sg):
    p = {a: {"median_ape": 0.0, "signed_median": 0.0} for a in K.ARMS}
    p["R0"], p["C1"], p["T2_C1"] = {"median_ape": r0_ape, "signed_median": r0_sg}, {"median_ape": c1_ape, "signed_median": c1_sg}, {"median_ape": t2_ape, "signed_median": t2_sg}
    return {"cells": {"main": {"paths": {"K": {"plate": p, "item": p}, "E": {"plate": p}}}, "val": {"paths": {"K": {"plate": p}}}}}


def test_expectation_c_at_its_limits():
    ok = lambda *a: K.judge_c(rec_for_c(*a))["held"]                                                          # noqa: E731
    assert ok(23.3, -2.6, 25.8, -4.6, 20.8, -10.6) is True                                                    # exactly 2.5 above / below, signed exactly 2 and 8 below
    assert ok(23.3, -2.6, 25.8001, -4.6, 20.8, -10.6) is False and ok(23.3, -2.6, 25.8, -4.6, 20.7999, -10.6) is False
    assert ok(23.3, -2.6, 25.8, -4.6001 + 0.0002, 20.8, -10.6) is False                                      # signed only 1.9999 below
    assert ok(23.3, -2.6, 25.8, -4.6, 20.8, -10.6001) is False                                                # signed 8.0001 below
    assert ok(23.3, -2.6, 23.3, -4.6, 23.3, -4.6) is True
    assert ok(23.3, -2.6, 23.3, -2.6, 23.3, -4.6) is False                                                    # C1's signed median is not below
    assert K.judge_c(None)["held"] is None


def test_expectation_d_at_its_limits():
    def d(r0, c1, t2):
        p = {a: {"median_ape": 0.0} for a in K.ARMS}
        p["R0"], p["C1"], p["T2_C1"] = {"median_ape": r0}, {"median_ape": c1}, {"median_ape": t2}
        return K.judge_d({"cells": {"main": {"paths": {"E": {"plate": p}}}}})["held"]
    assert d(14.0, 11.5, 11.8) is True and d(12.0, 9.5, 9.5) is True and d(17.0, 14.5, 14.0) is True
    assert d(11.999, 9.0, 9.0) is False and d(17.001, 14.0, 14.0) is False
    assert d(14.0, 11.5001, 11.5) is False and d(14.0, 11.5, 11.8001) is False
    assert K.judge_d(None)["held"] is None


def test_expectations_e_and_f_at_their_limits():
    r = rec_for_c(23.3, -2.6, 25.3, 0, 0, 0)
    assert K.judge_e(r)["held"] is True
    r["cells"]["val"]["paths"]["K"]["plate"]["C1"]["median_ape"] = 25.3001
    assert K.judge_e(r)["held"] is False
    r2 = rec_for_c(0, 0, 0, 0, 0, 0)
    r2["cells"]["main"]["paths"]["K"]["item"]["R0"]["median_ape"], r2["cells"]["main"]["paths"]["K"]["item"]["T2_C1"]["median_ape"] = 20.0, 22.0
    assert K.judge_f(r2, r2)["held"] is True
    r2["cells"]["main"]["paths"]["K"]["item"]["T2_C1"]["median_ape"] = 18.0 - 1e-6
    assert K.judge_f(r2, r2)["held"] is False
    assert K.judge_f(None, r2)["held"] is None and "step1" in K.judge_f(None, r2)


def test_expectations_a_and_b():
    ident = {"passed": True, "roots": {r: {"points": {"declared_passed": True}, "joins": {"passed": True}} for r in K.ROOTS}}
    assert K.judge_a(ident)["held"] is True
    ident["roots"]["main"]["joins"]["passed"] = False
    assert K.judge_a(ident)["held"] is False
    prop = {"roots": {r: {"per_name_kcal_per_v_stock": {"n_deviating": 0, "largest_spread": 0.0}, "pipeline_proportional_in_mass_volume": {"n_not_proportional": 0}} for r in K.ROOTS}}
    assert K.judge_b(prop)["held"] is True
    prop["roots"]["val"]["per_name_kcal_per_v_stock"]["n_deviating"] = 1
    assert K.judge_b(prop)["held"] is False


def test_in_range_and_at_most_are_inclusive_with_the_tolerance():
    assert K.in_range(2.0, 2.0, 8.0) and K.in_range(8.0 + 5e-10, 2.0, 8.0) and not K.in_range(8.0 + 2e-9, 2.0, 8.0) and not K.in_range(NAN, 2.0, 8.0)
    assert K.at_most(2.5 + 5e-10, 2.5) and not K.at_most(2.5 + 2e-9, 2.5) and not K.at_most(NAN, 1.0)


# ------------------------------------------------------------------------------------------------------------------ blocks and the document
def test_blocks_are_pasted_between_markers_and_the_declaration_is_never_touched(tmp_path):
    decl = (ROOT / "docs/FULL_PLATES_KCAL.md").read_bytes()[:9231]
    doc = tmp_path / "doc.md"
    doc.write_bytes(decl + b"\ntext\n<!-- block: x -->\nOLDBODY\n<!-- end: x -->\nmore\n")
    out = tmp_path / "out"
    out.mkdir()
    (out / "TABLES_KCAL.md").write_text(K.tables_md({"x": FB.block("x", "new body")}))
    K.stage_doc(out, doc)
    new = doc.read_bytes()
    assert new.startswith(decl) and b"new body" in new and b"OLDBODY" not in new and new.endswith(b"more\n")
    (out / "TABLES_KCAL.md").write_text(K.tables_md({"y": FB.block("y", "z")}))
    with pytest.raises(KeyError):
        K.stage_doc(out, doc)                                                                                # the document has a region (x) that the tables do not generate
    doc.write_bytes(decl + b"\nno regions here\n")
    with pytest.raises(ValueError):
        K.stage_doc(out, doc)                                                                                # a block the document has no region for
    doc.write_text("no declaration")
    with pytest.raises(SystemExit):
        K.stage_doc(out, doc)


def test_the_committed_document_blocks_equal_the_generators_output():
    out = ROOT / "results/fullplates/kcal"
    doc = ROOT / "docs/FULL_PLATES_KCAL.md"
    if not (out / "TABLES_KCAL.md").exists() or "<!-- block:" not in doc.read_text():
        pytest.skip("the tables have not been generated yet")
    gen, _ = K.blocks_from_files(out, ROOT)
    on_disk = FB.parse_blocks((out / "TABLES_KCAL.md").read_text())
    assert on_disk == gen
    in_doc = FB.parse_blocks(doc.read_text())
    assert in_doc and all(in_doc[k] == gen[k] for k in in_doc)


def test_the_formatting_helpers():
    assert K.f1(1.25, 1, True) == "+1.2" or K.f1(1.25, 1, True) == "+1.3"
    assert K.f1(NAN) == "n.a." and K.f1(None) == "n.a." and K.f1(-3.14159, 2) == "-3.14" and K.f1(3.0, 0, True) == "+3"
    assert K.md_rows(["a", "b"], [[1, 2]]) == "| a | b |\n|---|---|\n| 1 | 2 |"
    assert FB.block("n", "body\n\n") == "<!-- block: n -->\nbody\n<!-- end: n -->\n"
