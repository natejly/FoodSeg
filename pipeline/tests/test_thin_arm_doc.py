"""Tests of pipeline/tools/thin_arm_doc.py, the generator of the blocks of docs/FULL_PLATES_THIN.md from section 3 onward (full-plates stage 4B).

Unit tests: every renderer is fed a record whose numbers were set by hand (a copy of the committed record with distinctive values written into the fields the renderer reads), and the text it returns is read back
cell by cell; the number check, the word check, the cut of the document and the checks of `problems` are run on documents built here.  Data tests (prefix test_data_): the committed files of
results/fullplates/thin/ and the committed document, regenerated and compared byte for byte; a test skips with its reason where a file is absent (the HOLD tests until the HOLD stage has run).
No test reads a row of a HOLD family: the files read are the committed aggregate outputs of the stages.
"""
from __future__ import annotations

import copy
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import thin_arm_doc as TA  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
THIN = REPO / "results/fullplates/thin"
DOC = REPO / "docs/FULL_PLATES_THIN.md"
NEEDED = ["score4.json", "decision4.json", "identity4.json"] + [f"{k}.csv" for k in TA.CSV_FILES]


def need(*names):
    miss = [n for n in names if not (THIN / n).exists()]
    if miss:
        pytest.skip(f"not produced yet: {miss}")


@pytest.fixture(scope="module")
def real():
    need(*NEEDED)
    return TA.load_files(THIN)


def table(text: str, header_start: str) -> list:
    """The rows (lists of cells) of the first markdown table of `text` whose header line begins with `| header_start`."""
    lines = text.splitlines()
    for i, ln in enumerate(lines):
        if ln.startswith("| " + header_start):
            head = [c.strip() for c in ln.strip().strip("|").split(" | ")]
            out = []
            for k in lines[i + 2:]:
                if not k.startswith("|"):
                    break
                out.append([c.strip() for c in k.strip().strip("|").split(" | ")])
            return [head] + out
    raise AssertionError(f"no table with a header beginning {header_start!r}")


# ------------------------------------------------------------------ formatting helpers
def test_numbers_are_formatted_with_the_stated_decimals_and_a_dash_for_what_is_not_a_number():
    assert TA.num(1.26, 1) == "1.3" and TA.num(1.24, 1) == "1.2"
    assert TA.num(3.14159, 2) == "3.14" and TA.num(3.14159, 0) == "3" and TA.num(-0.04, 1) == "-0.0"
    assert TA.num(float("nan")) == "-" and TA.num(None) == "-" and TA.num(float("inf")) == "-" and TA.num("x") == "-"
    assert TA.snum(2.0, 1) == "+2.0" and TA.snum(-2.04, 1) == "-2.0" and TA.snum(0.0, 2) == "+0.00" and TA.snum(float("nan")) == "-"
    assert TA.ints(7.0) == "7" and TA.ints(6.6) == "7" and TA.ints(float("nan")) == "-" and TA.ints(None) == "-"
    assert TA.pct(0.0746, 1) == "7.5 %" and TA.pct(0.25, 0) == "25 %" and TA.pct(1.0) == "100.0 %" and TA.pct(float("nan")) == "-"
    assert TA.arrow(1.0, 2.5, 1) == "1.0 -> 2.5" and TA.arrow(float("nan"), 2.5) == "- -> 2.5"


def test_intervals_print_estimate_then_lower_then_upper_and_degrade_to_the_estimate_alone():
    assert TA.ci(-4.0, -13.075, -0.048, 3, True) == "-4.000 [-13.075, -0.048]"
    assert TA.ci(1.0, 0.5, 2.0, 1, False) == "1.0 [0.5, 2.0]"
    assert TA.ci(1.0, float("nan"), 2.0, 1) == "1.0" and TA.ci(1.0, 0.5, None, 1) == "1.0" and TA.ci(float("nan"), 0.5, 2.0) == "-"
    assert TA.ci(0.5, 0.25, 0.75, 2, True) == "+0.50 [+0.25, +0.75]"


def test_verdict_words_and_arm_labels():
    assert (TA.yn(True), TA.yn(False), TA.yn(None), TA.yn(float("nan"))) == ("yes", "no", "-", "-")
    import numpy as np
    assert (TA.yn(np.True_), TA.yn(np.False_), TA.yn(1), TA.yn(0)) == ("yes", "no", "yes", "no")
    assert (TA.pf(True), TA.pf(False), TA.held(True), TA.held(False)) == ("pass", "fail", "HELD", "FAILED")
    assert TA.fails([]) == "none" and TA.fails([1, 3]) == "1, 3" and TA.fails(["5"]) == "5"
    assert TA.label("T_C1") == "T(C1)" and TA.label("T2_C2") == "T2(C2)" and TA.label("T_nosize_C1") == "T_nosize(C1)" and TA.label("T2_true_C2") == "T2_true(C2)"
    assert TA.label("R0") == "R0" and TA.label("C2") == "C2" and TA.label("C1") == "C1"


def test_markdown_table_has_a_header_a_rule_and_escapes_pipes():
    t = TA.md(["a", "b"], [["x|y", 2], ["z", "w"]])
    assert t.splitlines() == ["| a | b |", "|---|---|", "| x\\|y | 2 |", "| z | w |"]


def test_order_key_ranks_by_position_and_puts_the_unknown_last():
    k = TA.order_key(("b", "a"))
    assert k("b") == 0 and k("a") == 1 and k("zz") == 2


def test_the_block_helper_wraps_a_body_in_its_markers_and_parse_blocks_finds_it_again():
    b = TA.block("thin_x", ["line one", "line two"])
    assert b == "<!-- block: thin_x -->\nline one\nline two\n<!-- end: thin_x -->\n"
    assert TA.FB.parse_blocks("text\n" + b + "more") == {"thin_x": b}
    assert TA.block("thin_y", "body\n\n") == "<!-- block: thin_y -->\nbody\n<!-- end: thin_y -->\n"


# ------------------------------------------------------------------ the outcome block
def hand_decision(real):
    dec = copy.deepcopy(real["decision"])
    dec["arms"]["T_C1"].update(holds_0_6=True, failing_0_6=[], meets_stage2_five=False, failing_stage2=[2, 4], offered_as_primary_before_hold=False)
    dec["arms"]["T_C2"].update(holds_0_6=False, failing_0_6=[3], meets_stage2_five=True, failing_stage2=[], offered_as_primary_before_hold=False)
    dec["arms"]["T2_C1"].update(holds_0_6=True, failing_0_6=[], meets_stage2_five=True, failing_stage2=[], offered_as_primary_before_hold=True)
    dec["arms"]["T2_C2"].update(holds_0_6=False, failing_0_6=[1, 2], meets_stage2_five=False, failing_stage2=[5], offered_as_primary_before_hold=True)   # the block reports the field, it recomputes nothing
    dec["stage2_reproduced"]["C1"].update(reproduced=False, n_numbers=7, max_abs_diff=0.5)
    dec["stage2_reproduced"]["C2"].update(reproduced=True, n_numbers=9, max_abs_diff=0.0)
    for spec, flags in (("T", (True, False, True, False)), ("T2", (False, True, False, True))):
        for k, v in zip("cdef", flags):
            dec["expectations"][spec][k]["held"] = v
    dec["expectations"]["T2"]["g"] = "pending: judged at the HOLD step"
    dec["a_and_b"] = "(a) and (b) are judged hand-made: (a) FAILED, (b) HELD"
    return dec


def test_the_outcome_block_reports_every_field_of_the_record_for_every_arm(real):
    dec = hand_decision(real)
    b = TA.render_outcome(dec)
    assert b.startswith("<!-- block: thin_outcome -->\n") and b.endswith("<!-- end: thin_outcome -->\n") and TA.RESULT_BLOCK == "thin_outcome"
    rows = table(b, "arm | class")[1:]
    assert [r[0] for r in rows] == ["T(C1)", "T(C2)", "T2(C1)", "T2(C2)"]
    assert [r[2:] for r in rows] == [["yes", "none", "no", "2, 4", "no"], ["no", "3", "yes", "none", "no"], ["yes", "none", "yes", "none", "yes"], ["no", "1, 2", "no", "5", "yes"]]
    assert rows[0][1] == dec["arms"]["T_C1"]["label"] and rows[2][1] == dec["arms"]["T2_C1"]["label"]
    assert ("- T(C1) holds by `0.6`; it does not meet stage 2's five conditions (conditions that fail: 2, 4); it may not be offered as a primary arm before the HOLD step.") in b
    assert ("- T(C2) does not hold by `0.6` (conditions that fail: 3); it meets stage 2's five conditions; it may not be offered as a primary arm before the HOLD step.") in b
    assert "- T2(C1) holds by `0.6`; it meets stage 2's five conditions; it may be offered as a primary arm before the HOLD step." in b
    assert ("- T2(C2) does not hold by `0.6` (conditions that fail: 1, 2); it does not meet stage 2's five conditions (conditions that fail: 5); it may be offered as a primary arm before the HOLD step.") in b
    assert "C1 reproduced: no (7 numbers, largest difference 5.0e-01); C2 reproduced: yes (9 numbers, largest difference 0.0e+00)." in b
    assert "- T: (c) HELD, (d) FAILED, (e) HELD, (f) FAILED, (g) " + dec["expectations"]["T"]["g"] + "." in b
    assert "- T2: (c) FAILED, (d) HELD, (e) FAILED, (f) HELD, (g) pending: judged at the HOLD step." in b
    assert dec["a_and_b"] + "." in b and TA.LIMIT_SENTENCE in b


def test_the_arm_sentence_says_may_only_where_the_record_says_it():
    r = {"holds_0_6": True, "failing_0_6": [], "meets_stage2_five": True, "failing_stage2": [], "offered_as_primary_before_hold": True}
    assert TA.arm_sentence("T2_C1", r) == "T2(C1) holds by `0.6`; it meets stage 2's five conditions; it may be offered as a primary arm before the HOLD step."
    r.update(offered_as_primary_before_hold=False)
    assert "it may not be offered" in TA.arm_sentence("T2_C1", r)
    r.update(holds_0_6=False, failing_0_6=[1, 3])
    assert TA.arm_sentence("T2_C1", r).startswith("T2(C1) does not hold by `0.6` (conditions that fail: 1, 3); it meets")


# ------------------------------------------------------------------ the notes block
def cells_df(rows: list) -> pd.DataFrame:
    base = dict(arm="T2_C1", base="C1", cell="K/ip", n=100, n_found=100, n_affected=5, share_affected=0.05, med_x=10.0, med_t=9.0, mean_x=20.0, mean_t=18.0, p90_x=50.0, p90_t=40.0, signed_x=1.0, signed_t=0.5,
                aff_med_x=100.0, aff_med_t=20.0, aff_mean_x=110.0, aff_mean_t=25.0, aff_diff=-80.0, n_worse10=1, aff_diff_scene_lo=-90.0, aff_diff_scene_hi=-70.0, nan_draws_scene=3,
                aff_diff_family_lo=-95.0, aff_diff_family_hi=-60.0, nan_draws_family=4, n_affected_true_in_class=4.0, n_affected_chips_by_truth=4.0, n_affected_not_chips=1.0)
    return pd.DataFrame([{**base, **r} for r in rows])


def test_the_notes_block_sorts_the_family_intervals_into_below_not_below_point_and_none(real):
    dec = copy.deepcopy(real["decision"])
    for i, a in enumerate(TA.ARMS4):
        for k in range(1, 6):
            dec["stage2_conditions"][a][f"cond{k}"]["margin"] = 10.0 + i + k
    dec["stage2_conditions"]["T_C1"]["cond4"]["margin"] = 0.123456
    dec["stage2_conditions"]["T2_C2"]["cond5"]["margin"] = -0.25
    c = dec["stage2_conditions"]["T_C2"]["cond1"]
    c.update(diff=-1.2346, lo=-3.3333, hi=0.4444, margin=-0.4444)
    c["pass"] = False
    cells = cells_df([dict(arm="T_C1", cell="G/ip", n_affected=0, aff_diff_family_lo=float("nan"), aff_diff_family_hi=float("nan")),
                      dict(arm="T_C1", cell="G/v3b", aff_diff_family_lo=-5.0, aff_diff_family_hi=-5.0),
                      dict(arm="T_C1", cell="K/ip", aff_diff_family_lo=-5.0, aff_diff_family_hi=-1.0),
                      dict(arm="T_C1", cell="K/v3b", aff_diff_family_lo=-5.0, aff_diff_family_hi=0.0),
                      dict(arm="T_C2", cell="G/ip", aff_diff_family_lo=-5.0, aff_diff_family_hi=float("nan")),
                      dict(arm="T_C2", cell="K/ip", aff_diff_family_lo=-5.0, aff_diff_family_hi=2.0),
                      dict(arm="T2_C1", cell="K/ip", aff_diff_family_lo=-9.0, aff_diff_family_hi=-8.0),
                      dict(arm="R0", cell="K/ip", aff_diff_family_lo=1.0, aff_diff_family_hi=2.0),                                # not one of the four arms: ignored
                      dict(arm="T2_C2", cell="G/val", aff_diff_family_lo=1.0, aff_diff_family_hi=2.0)])                          # not one of the four cells: ignored
    fam = pd.DataFrame([dict(arm="T_C1", cell="K/ip", family="Fam1"), dict(arm="T_C1", cell="K/ip", family="Fam1"), dict(arm="T_C1", cell="K/ip", family="Fam2"), dict(arm="T2_C1", cell="K/ip", family="Fam1"),
                        dict(arm="T2_C2", cell="G/ip", family="Fam1"), dict(arm="T_cap_C1", cell="K/ip", family="Out"), dict(arm="T_C1", cell="G/val", family="Out")])
    b = TA.render_notes(dec, cells, fam)
    lines = b.splitlines()
    assert lines[0] == "<!-- block: thin_notes -->"
    assert "- Stage 2's condition 1 for T(C2): difference of the scores to R0 -1.235 [-3.333, +0.444] (family clusters, as stage 2 reads it), fail, margin -0.444 points." in b
    assert "The smallest margin of the five conditions is that of condition 4: 0.123 points." in b                              # T(C1): the minimum over the five margins
    assert "The smallest margin of the five conditions is that of condition 5: -0.250 points." in b                             # T2(C2)
    famline = next(ln for ln in lines if ln.startswith("- Family-clustered intervals"))
    assert "upper end below 0 in T(C1) K/ip, T2(C1) K/ip;" in famline
    assert "upper end not below 0, or not defined, in T(C1) K/v3b, T(C2) G/ip, T(C2) K/ip;" in famline
    assert "(lower end equal to upper end) in T(C1) G/v3b;" in famline
    assert famline.endswith("no affected item in T(C1) G/ip.")
    assert "R0" not in famline and "G/val" not in famline
    units = next(ln for ln in lines if ln.startswith("- Family units that hold"))
    assert units.endswith("(count per arm and cell): T(C1) K/ip 2; T2(C1) K/ip 1; T2(C2) G/ip 1.")                  # distinct family units, the four arms and cells only, in the declared order
    empty = TA.render_notes(dec, cells_df([dict(arm="T_C1", cell="K/ip", aff_diff_family_hi=-1.0)]), fam.iloc[0:0])
    assert "upper end not below 0, or not defined, in no cell; reduced to a single point (lower end equal to upper end) in no cell; no affected item in no cell." in empty
    assert "(count per arm and cell): none." in empty


# ------------------------------------------------------------------ rows, identity, rule blocks
def test_the_rows_block_lists_every_cell_with_its_missed_items_and_the_counts_of_the_record(real):
    sc = copy.deepcopy(real["score"])
    sc["cells"]["K/ip"].update(n=700, n_found=697, plates=123, families=17)
    sc["counts"].update(fit_families=9, val_items=11, val_plates=12, val_families=13, hold_families=["Fam A", "Fam B"])
    sc["counts"]["fit_items"], sc["counts"]["fit_plates"], sc["counts"]["hold_items"] = {"main": 41, "v3b_nom": 42}, {"main": 31, "v3b_nom": 32}, {"main": 51, "v3b_nom": 52}
    sc["counts"]["plates_left_out"] = {"val": 0, "main": 1, "v3b_nom": 2}
    sc["unknown_names"]["K/val"] = {"zzz": 2, "yyy": 3}
    b = TA.render_rows(sc, real["identity"])
    rows = {r[0]: r for r in table(b, "cell | what it is")[1:]}
    assert list(rows) == list(sc["cells"]) and rows["K/ip"][1:] == ["K, FIT items, iphone_v2 (root main)", "K", "fit", "700", "697", "3", "123", "17"]
    assert rows["G/val"][1] == "G, validation plates, iphone_v2"
    assert "FIT items of K: main 41 items on 31 plates, v3b_nom 42 items on 32 plates; 9 family units. Validation: 11 items on 12 plates in 13 family units." in b
    assert "HOLD items (counted here, not loaded, not scored): main 51, v3b_nom 52; HOLD families: Fam A, Fam B." in b
    assert "left out: val 0, main 1, v3b_nom 2." in b and "K/val: 5." in b and "G/ip: 0;" in b


def test_the_identity_block_reports_the_checks_the_numbers_and_the_empty_name_note(real):
    ident = copy.deepcopy(real["identity"])
    ident["checks"]["S_equals_table"] = False
    ident["passed"] = False
    ident["g_arms_vs_formula"]["C2"] = 0.5
    ident["k_core_vs_score2"].update(n_numbers=77, max_abs_diff=2.5e-3, n_keys_in_one_only=4)
    ident["names"]["fit_names_not_in_table"] = {"": 5, "odd name": 2}
    ident["prior"]["S"] = ["a", "b"]
    b = TA.render_identity(ident, real["score"])
    assert "**Identity gate (before any number of an arm T): passed no**" in b
    chk = {r[0]: r[1] for r in table(b, "check | passed")[1:]}
    assert chk["S equals table"] == "no" and chk["wrappers add nothing"] == "yes" and len(chk) == len(ident["checks"])
    cmp_rows = {r[0]: r[1:] for r in table(b, "comparison")[1:]}
    assert cmp_rows["K: stage 2's core numbers against `score2.json`"] == ["77", "2.5e-03", "4"]
    arms = {r[0]: r[1:] for r in table(b, "base arm")[1:]}
    assert arms["C2"] == ["0.5", "0.0"] and arms["R0"] == ["0.0", "0.0"]
    assert 'FIT names not in the table: "" 5, odd name 2 (the empty name is the name of an item without a chain item, a missed item; K/ip and K/v3b hold 5 missed items, the same number);' in b
    assert "Class S: a, b." in b
    ident["names"]["fit_names_not_in_table"] = {"": 4}
    assert "NOT the same number" in TA.render_identity(ident, real["score"])
    ident["names"]["fit_names_not_in_table"] = {}
    out = TA.render_identity(ident, real["score"])
    assert "FIT names not in the table: none;" in out and "missed item" not in out


def test_the_rule_block_shows_every_number_of_the_three_conditions_and_of_the_five_of_stage_2(real):
    dec = copy.deepcopy(real["decision"])
    r = dec["rules"]["T_C2"]
    r["cond1"]["K/ip"].update(n_affected=21, med_x=111.11, med_t=22.22, diff=-88.89, hi=-5.57, n_ok=True, lower=True, below_0=False)
    r["cond1"]["K/ip"]["pass"] = False
    r["cond1"]["pass"] = False
    r["cond2"]["cells"]["G/v3b"].update(med_x=10.123, med_t=9.876, mean_x=20.504, mean_t=19.249, median_ok=True, mean_ok=False)
    r["cond2"]["cells"]["G/v3b"]["pass"] = False
    r["cond2"]["val"]["G"].update(med_x=7.7, med_t=7.9, plate_med_x=5.55, plate_med_t=5.71, median_diff=0.2, plate_diff=0.16, limit=0.25)
    r["cond3"]["K/v3b"].update(n_affected=40, n_worse=7, share=0.175, limit=0.25)
    r["failing"] = [1, 2]
    r["holds"] = False
    s2 = dec["stage2_conditions"]["T_C2"]
    s2["cond1"].update(diff=-1.2346, lo=-3.3333, hi=0.4444, margin=-0.4444)
    s2["cond2"].update(diff=0.1111, x=7.7777, r0=7.6666, margin=0.8889)
    s2["cond3"]["v3b_nom"].update(diff=2.2222, x=9.0, r0=6.7778, margin=-1.2222)
    s2["cond4"]["main"].update(abs_x=3.3333, abs_r0=4.4444, margin=1.1111)
    s2["cond5"].update(diff=-0.5557, x=5.0, r0=5.5557, margin=1.5557)
    s2["failing"], s2["sentence"] = [3], "T2_C2 sentence of the record."
    b = TA.render_rule(dec, "T_C2")
    assert b.startswith("<!-- block: thin_rule_T_C2 -->\n") and "**T(C2): the three conditions of `0.6`" in b
    c1 = {x[0]: x for x in table(b, "cell | affected items | median APE x")[1:]}
    assert list(c1) == ["G/ip", "G/v3b", "K/ip", "K/v3b"] and c1["K/ip"][1:] == ["21", "111.1", "22.2", "-88.9", "-5.6", "yes", "yes", "no", "fail"]
    c2 = {x[0]: x for x in table(b, "cell | median APE | mean APE")[1:]}
    assert c2["G/v3b"][1:] == ["10.12 -> 9.88", "20.50 -> 19.25", "yes", "no", "fail"]
    cv = {x[0]: x for x in table(b, "validation, set")[1:]}
    assert cv["G"][1:] == ["7.70 -> 7.90", "+0.20", "5.55 -> 5.71", "+0.16", "0.25", "pass" if r["cond2"]["val"]["G"]["pass"] else "fail"]
    c3 = {x[0]: x for x in table(b, "cell | affected items | worse by more")[1:]}
    assert list(c3) == ["K/ip", "K/v3b"] and c3["K/v3b"][1:] == ["40", "7", "17.5 %", "25 %", "pass" if r["cond3"]["K/v3b"]["pass"] else "fail"]
    assert "Condition 1 fail." in b and f"Condition 2 {TA.pf(r['cond2']['pass'])}." in b and f"Condition 3 {TA.pf(r['cond3']['pass'])}." in b
    assert "Failing conditions of `0.6`: 1, 2. Rule `0.6` does not hold for T(C2)." in b
    a2 = {x[0]: x[1:] for x in table(b, "condition | numbers")[1:]}
    k1 = next(v for k, v in a2.items() if k.startswith("1:"))
    assert k1 == ["-1.235 [-3.333, +0.444]", "-0.444", "pass" if s2["cond1"]["pass"] else "fail"]
    assert next(v for k, v in a2.items() if k.startswith("2:"))[:2] == ["+0.111 (arm 7.778, R0 7.667)", "0.889"]
    assert next(v for k, v in a2.items() if k.startswith("3:") and k.endswith("root v3b_nom"))[:2] == ["+2.222 (arm 9.000, R0 6.778)", "-1.222"]
    assert next(v for k, v in a2.items() if k.startswith("4:") and k.endswith("root main"))[:2] == ["3.333 against 4.444", "1.111"]
    assert next(v for k, v in a2.items() if k.startswith("5:"))[:2] == ["-0.556 (arm 5.000, R0 5.556)", "1.556"]
    assert len(a2) == 7 and "Failing conditions of stage 2: 3." in b and b.rstrip().endswith("Result: T2_C2 sentence of the record.\n<!-- end: thin_rule_T_C2 -->")
    assert "at most 1.0" in b and "items of 80 mL and above" in b


# ------------------------------------------------------------------ affected, family, names, chips
def test_the_affected_block_has_one_row_per_arm_and_cell_in_the_declared_order_with_the_file_values():
    rows = [dict(arm=a, cell=c, n_affected=i * 10 + j, n=700 + j, share_affected=0.01 * (i + 1) + 0.001 * j) for i, a in enumerate(("T2_C2", "T_C1", "T_C2", "T2_C1")) for j, c in enumerate(("K/v3b", "G/ip", "K/ip", "G/v3b"))]
    rows += [dict(arm="R0", cell="K/ip"), dict(arm="T_one_C1", cell="K/ip"), dict(arm="T_C1", cell="G/val")]
    rows[1].update(n_affected_true_in_class=float("nan"), n_affected_chips_by_truth=float("nan"), n_affected_not_chips=float("nan"), n_worse10=6)                  # T2(C2) G/ip
    rows[2].update(n_affected_true_in_class=17.0, n_affected_chips_by_truth=15.0, n_affected_not_chips=2.0, n_worse10=9, aff_med_x=99.94, aff_med_t=11.11, aff_mean_x=88.88, aff_mean_t=7.77, aff_diff=-88.5,
                   aff_diff_scene_lo=-99.5, aff_diff_scene_hi=-55.5, aff_diff_family_lo=-120.5, aff_diff_family_hi=33.3, nan_draws_scene=5, nan_draws_family=666)             # T2(C2) K/ip
    b = TA.render_affected(cells_df(rows))
    t1 = table(b, "arm | cell | FIT items")[1:]
    assert [(r[0], r[1]) for r in t1] == [(TA.label(a), c) for a in TA.ARMS4 for c in TA.CELLS4] and len(t1) == 16
    r = next(x for x in t1 if x[:2] == ["T2(C2)", "K/ip"])
    assert r[2:] == ["702", "2", "1.2 %", "17", "15", "2", "9"]
    r = next(x for x in t1 if x[:2] == ["T2(C2)", "G/ip"])
    assert r[2:] == ["701", "1", "1.1 %", "-", "-", "-", "6"]
    t2 = table(b, "arm | cell | affected items | median APE x")[1:]
    r = next(x for x in t2 if x[:2] == ["T2(C2)", "K/ip"])
    assert r[2:] == ["2", "99.9 -> 11.1", "88.9 -> 7.8", "-88.5 [-99.5, -55.5]", "-88.5 [-120.5, +33.3]", "5 / 666"]
    assert "T_one" not in b and "R0" not in "".join(x[0] for x in t1)


def test_the_family_and_name_tables_keep_the_four_arms_sort_by_count_and_show_both_apes():
    fam = pd.DataFrame([dict(arm=a, cell=c, family=f, n_affected=n, med_ape_x=100.0 + n, med_ape_t=10.0 + n, mean_ape_x=200.0, mean_ape_t=20.0)
                        for a, c, f, n in (("T2_C1", "K/ip", "Beta", 3), ("T2_C1", "K/ip", "Alpha", 3), ("T2_C1", "K/ip", "Gamma", 9), ("T_C2", "G/ip", "Delta", 1), ("T_cap_C1", "G/ip", "Out", 4), ("T_C1", "G/val", "Out2", 4))])
    t = table(TA.render_affected_family(fam), "arm | cell | family unit")[1:]
    assert t == [["T(C2)", "G/ip", "Delta", "1", "101.0 -> 11.0", "200.0 -> 20.0"], ["T2(C1)", "K/ip", "Gamma", "9", "109.0 -> 19.0", "200.0 -> 20.0"], ["T2(C1)", "K/ip", "Alpha", "3", "103.0 -> 13.0", "200.0 -> 20.0"],
                 ["T2(C1)", "K/ip", "Beta", "3", "103.0 -> 13.0", "200.0 -> 20.0"]]
    names = pd.DataFrame([dict(arm=a, cell=c, name=n, true_name=tn, true_in_class=ic, n_affected=k, med_ape_x=150.0, med_ape_t=15.0)
                          for a, c, n, tn, ic, k in (("T2_C1", "K/v3b", "chips", "tortilla chips", False, 2), ("T2_C1", "K/ip", "tortilla chips", "tortilla chips", True, 40), ("T2_C1", "K/ip", "crisps", "bell pepper", False, 1),
                                                     ("T_C1", "G/ip", "x", "y", False, 1), ("T_cap_C1", "K/ip", "z", "z", False, 5))])
    t = table(TA.render_affected_names(names), "arm | cell | chain's name")[1:]
    assert [(r[0], r[1], r[2], r[3], r[4], r[5]) for r in t] == [("T2(C1)", "K/ip", "tortilla chips", "tortilla chips", "yes", "40"), ("T2(C1)", "K/ip", "crisps", "bell pepper", "no", "1"),
                                                                 ("T2(C1)", "K/v3b", "chips", "tortilla chips", "no", "2")]
    assert t[0][6] == "150.0 -> 15.0"


def test_the_chips_block_reads_the_median_per_arm_and_cell_and_counts_the_names_in_each_class(real):
    sc = copy.deepcopy(real["score"])
    for i, c in enumerate(TA.CELLS4):
        sc["chips"][c]["n_chips"], sc["chips"][c]["n_found"] = 50 + i, 40 + i
        for j, a in enumerate(TA.SHOWN):
            sc["chips"][c]["median_ape"][a] = 100.0 + 10 * i + j + 0.25
    sc["chips"]["K/ip"].update(n_found=20, named_tortilla_chips=5)
    sc["chips"]["K/ip"]["in_class"] = {"S": 1, "S2": 2, "cap": 3, "one": 4, "flat": 6, "any": 7}
    chips = pd.DataFrame([dict(name=n, n_found_chips=k, in_S=s, in_S2=s2, in_cap=False, in_one=True, in_flat=False, in_any=False, cell=c)
                          for n, k, s, s2, c in (("chips", 3, False, False, "K/v3b"), ("tortilla chips", 5, False, True, "K/ip"), ("crisps", 1, True, True, "K/ip"), ("corn chips", 5, False, False, "K/ip"))])
    b = TA.render_chips(sc, chips)
    t1 = table(b, "arm | G/ip")[1:]
    assert t1[0] == ["chips by truth (found items)", "50 (40)", "51 (41)", "52 (20)", "53 (43)"]          # K/ip: n_found was set to 20 above
    assert [r[0] for r in t1[1:]] == [TA.label(a) for a in TA.SHOWN]
    assert t1[1][1:] == ["100.2", "110.2", "120.2", "130.2"] and t1[7][1:] == ["106.2", "116.2", "126.2", "136.2"]
    t2 = table(b, "cell | found true chips | named")[1:]
    assert t2[0] == ["K/ip", "20", "5 (25.0 %)", "1 (5.0 %)", "2 (10.0 %)", "3 (15.0 %)", "4 (20.0 %)", "6 (30.0 %)", "7 (35.0 %)"] and [r[0] for r in t2] == ["K/ip", "K/v3b"]
    t3 = table(b, "cell | chain's name")[1:]
    assert [(r[0], r[1], r[2]) for r in t3] == [("K/ip", "corn chips", "5"), ("K/ip", "tortilla chips", "5"), ("K/ip", "crisps", "1"), ("K/v3b", "chips", "3")]
    assert t3[1][3:] == ["no", "yes", "no", "yes", "no", "no"] and t3[2][3:5] == ["yes", "yes"]


# ------------------------------------------------------------------ overall, binds, plates, readouts, expectations, decision
def overall_df(extra_cols: dict | None = None) -> pd.DataFrame:
    rows = []
    for u in ("G/val", "G/ip"):
        for a in ("T_one_C1", "T2_C2", "R0", "T_C1", "C1", "C2", "T2_C1", "T_C2"):
            rows.append(dict(unit=u, arm=a, n_scenes=10, n_families=3, n=500, median_ape=12.34, median_signed=1.5, mean_ape=22.5, mean_signed=3.0, p90_ape=60.5, share_ape_le_10=0.345, d_median_vs_R0=0.0, ape_scn_lo=11.0, ape_scn_hi=13.5,
                             d_R0=-1.25, d_R0_scn_lo=-2.5, d_R0_scn_hi=0.5, d_C2=0.75, d_C2_scn_lo=-0.5, d_C2_scn_hi=2.0, ape_fam_lo=10.0, ape_fam_hi=15.0, d_R0_fam_lo=0, d_R0_fam_hi=0, d_C2_fam_lo=0, d_C2_fam_hi=0))
    return pd.DataFrame(rows)


def test_the_overall_block_keeps_the_seven_shown_arms_in_the_declared_order_and_units_in_file_order():
    df = overall_df()
    df.loc[(df.unit == "G/ip") & (df.arm == "T2_C2"), ["median_ape", "mean_ape", "share_ape_le_10", "ape_fam_lo"]] = [8.88, 9.99, 0.5, 7.5]
    b = TA.render_overall(df, "thin_overall_G", "caption")
    t = table(b, "unit | arm | items")[1:]
    assert [(r[0], r[1]) for r in t] == [(u, TA.label(a)) for u in ("G/val", "G/ip") for a in TA.SHOWN] and len(t) == 14
    r = next(x for x in t if x[:2] == ["G/ip", "T2(C2)"])
    assert r[2:] == ["500", "8.9 [11.0, 13.5]", "8.9 [7.5, 15.0]", "10.0", "60.5", "+1.5", "50.0 %", "-1.25 [-2.50, +0.50]", "+0.75 [-0.50, +2.00]"]
    assert b.startswith("<!-- block: thin_overall_G -->\ncaption\n\n| unit")
    assert "T_one" not in b


def test_the_binds_block_keeps_four_arms_in_six_cells_with_the_seven_counts():
    rows = [dict(arm=a, cell=c, in_class=1 + i, fail_height_only=2, fail_area_only=3, fail_both=4, pass_both=5 + j, pass_both_capped=6, pass_both_cap_not_below_v=7)
            for i, a in enumerate(("T2_C2", "T_C1", "T_cap_C1", "T_C2", "T2_C1")) for j, c in enumerate(("K/val", "G/ip", "G/T0_ip", "K/v3b", "G/val", "K/ip", "G/v3b"))]
    b = TA.render_binds(pd.DataFrame(rows))
    t = table(b, "arm | cell | items in the class")[1:]
    assert [(r[0], r[1]) for r in t] == [(TA.label(a), c) for a in TA.ARMS4 for c in TA.BINDS_CELLS] and len(t) == 24
    r = next(x for x in t if x[:2] == ["T2(C2)", "K/val"])
    assert r[2:] == ["1", "2", "3", "4", "5", "6", "7"]
    r = next(x for x in t if x[:2] == ["T(C1)", "G/val"])
    assert r[2:] == ["2", "2", "3", "4", "9", "6", "7"]


def plates_df(with_cell: bool) -> pd.DataFrame:
    rows = []
    for c in ("G/val", "G/ip") if with_cell else ("K/val",):
        for g in ("all", "carve plates"):
            for a in ("C2", "R0", "T2_C1", "T_one_C1", "C1", "T_C1", "T_C2", "T2_C2"):
                rows.append(dict(cell=c, group=g, arm=a, n_plates=90, n_items=300, median_ape=7.77 if g == "all" else 1.0, ape_scn_lo=6.0, ape_scn_hi=8.5, median_signed=-1.5, mean_ape=9.26, d_C2=0.5, d_C2_scn_lo=-0.25, d_C2_scn_hi=1.25,
                                 d_R0=-0.75, d_R0_scn_lo=-1.5, d_R0_scn_hi=0.0))
    return pd.DataFrame(rows)


def test_the_plates_block_uses_the_group_all_the_seven_arms_and_counts_the_plates_where_the_ape_falls_and_rises():
    aff = pd.DataFrame([dict(arm="T2_C1", cell="G/ip", scene=f"s{i}", vt_sum=10.0, v_x=1.0, v_t=1.0, ape_x=x, ape_t=t) for i, (x, t) in enumerate(((10.0, 4.0), (20.0, 20.0), (30.0, 40.0), (40.0, 10.0)))]
                       + [dict(arm="T_C2", cell="G/v3b", scene="s9", vt_sum=1.0, v_x=1.0, v_t=1.0, ape_x=5.0, ape_t=9.0), dict(arm="T_one_C1", cell="G/ip", scene="s8", vt_sum=1.0, v_x=1.0, v_t=1.0, ape_x=5.0, ape_t=9.0)])
    b = TA.render_plates(plates_df(True), plates_df(False), aff)
    t = table(b, "cell | arm | plates | median per-plate")[1:]
    assert [(r[0], r[1]) for r in t] == [(c, TA.label(a)) for c in ("G/val", "G/ip") for a in TA.SHOWN] and all(r[3] == "7.8 [6.0, 8.5]" for r in t)
    assert t[0][2:] == ["90", "7.8 [6.0, 8.5]", "-1.5", "9.3", "-0.75 [-1.50, +0.00]", "+0.50 [-0.25, +1.25]"]
    k = table(b, "arm | plates | median per-plate")[1:]
    assert [r[0] for r in k] == [TA.label(a) for a in TA.SHOWN] and k[0][1] == "90"
    a = table(b, "arm | cell | plates with an affected item")[1:]
    assert a == [["T(C2)", "G/v3b", "1", "5.0 -> 9.0", "5.0 -> 9.0", "0", "1"], ["T2(C1)", "G/ip", "4", "25.0 -> 15.0", "25.0 -> 18.5", "2", "1"]]
    assert "T_one" not in b


def test_the_readouts_block_keeps_only_the_eight_variants_orders_them_and_tables_the_validation_counts():
    arms = [f"{s}_{x}" for s in ("T2_true", "T_cap", "T_one", "T_C", "T2", "T_flat", "T_any", "T_nosize", "T2_nosize", "T_true") for x in ("C2", "C1")]
    arms = [a for a in arms if a not in ("T_C_C1", "T_C_C2", "T2_C1", "T2_C2")] + ["T_C1", "T_C2", "T2_C1", "T2_C2", "R0", "C2", "C1"]
    rows = []
    for a in arms:
        for c in ("K/ip", "G/ip", "K/v3b", "G/v3b", "G/val", "K/val", "G/T0_ip"):
            rows.append(dict(arm=a, base="C1" if a.endswith("C1") else "C2", cell=c, n_affected=3 + len(a), aff_med_x=150.0, aff_med_t=30.0, med_x=12.0, med_t=11.5, mean_x=30.0, mean_t=20.0, n_worse10=2))
    d = pd.DataFrame(rows)
    d.loc[(d.arm == "T_cap_C1") & (d.cell == "K/ip"), ["n_affected", "aff_med_t", "med_t", "mean_t", "n_worse10"]] = [9, 47.44, 12.0, 28.75, 4]
    d.loc[(d.arm == "T_one_C2") & (d.cell == "K/val"), "n_affected"] = 77
    b = TA.render_readouts(d)
    t = table(b, "arm | cell | affected items")[1:]
    order = [f"{s}({x})" for s in TA.READOUTS for x in ("C1", "C2")]
    assert [r[0] for r in t if r[1] == "K/ip"] == order and [r[1] for r in t if r[0] == "T_cap(C1)"] == ["G/ip", "G/v3b", "K/ip", "K/v3b"]
    assert len(t) == 16 * 4 and all(not r[0].startswith(("T(", "T2(", "R0", "C1", "C2")) for r in t)
    r = next(x for x in t if x[:2] == ["T_cap(C1)", "K/ip"])
    assert r[2:] == ["9", "150.0 -> 47.4", "12.00 -> 12.00", "30.00 -> 28.75", "4"]
    v = {x[0]: x[1:] for x in table(b, "arm | G/val | K/val")[1:]}
    assert v["T_one(C2)"] == [str(3 + len("T_one_C2")), "77"] and v["T(C1)"] == [str(3 + len("T_C1"))] * 2
    assert list(v)[:4] == ["T(C1)", "T(C2)", "T2(C1)", "T2(C2)"] and "R0" not in v


def test_the_expectations_block_reads_the_record_for_c_d_e_f_and_g(real):
    dec = copy.deepcopy(real["decision"])
    ex = dec["expectations"]
    ex["T"]["c"].update(values={"ip": 12.34, "v3b": 56.78}, range=[10.0, 35.0], held=False)
    ex["T2"]["c"]["held"] = True
    ex["T2"]["d"]["parts"]["v3b"].update(n_found_chips=73, share_in_class=0.6111, share_named_chips=0.4444, first_part=False, n_affected=41, share_affected_not_chips=0.0976, second_part=True)
    ex["T2"]["e"]["parts"]["C2"]["ip"].update(mean_fall=3.456, median_fall=0.789, in_range=False)
    ex["T2"]["e"]["holds"]["C1"] = False
    ex["T"]["f"].update(n_affected={"C1/G": 1, "C1/K": 2, "C2/G": 3, "C2/K": 4}, limit=3, held=False)
    ex["T"]["g"] = "pending: hand-made"
    ex["T"]["d"]["held"], ex["T"]["e"]["held"], ex["T2"]["d"]["held"], ex["T2"]["e"]["held"], ex["T2"]["f"]["held"] = True, False, False, True, True
    b = TA.render_expectations(dec)
    c = {r[0]: r[1:] for r in table(b, "arm | G/ip | G/v3b | range")[1:]}
    assert c["T(C2)"] == ["12.3", "56.8", "10 to 35", "FAILED"] and c["T2(C2)"][-1] == "HELD"
    d = {(r[0], r[1]): r[2:] for r in table(b, "arm family | sensor | found true chips")[1:]}
    assert d[("T2", "v3b")] == ["73", "61.1 %", "44.4 %", "FAILED", "41", "9.8 %", "HELD"] and len(d) == 4
    e = {(r[0], r[1], r[2]): r[3:] for r in table(b, "arm family | base | sensor")[1:]}
    assert e[("T2", "C2", "ip")][1:] == ["+3.46", "4.0 to 14.0", "+0.79", "0.3 to 2.0", "FAILED"] and e[("T2", "C1", "ip")][0] == "no" and e[("T", "C1", "ip")][1:3] == ["+0.59", "5.0 to 18.0"]
    assert len(e) == 8 and e[("T", "C2", "v3b")][4] == "0.5 to 2.5"
    f = {r[0]: r[1:] for r in table(b, "arm family | affected items | limit")[1:]}
    assert f["T"] == ["C1/G 1, C1/K 2, C2/G 3, C2/K 4", "3", "FAILED"] and f["T2"][2] == "HELD"
    g = {r[0]: r[1:] for r in table(b, "arm family | (c)")[1:]}
    assert g["T"] == ["FAILED", "HELD", "FAILED", "FAILED", "pending: hand-made"]
    assert g["T2"] == ["HELD", "FAILED", "HELD", "HELD", real["decision"]["expectations"]["T2"]["g"]]
    assert [r[-1] for r in table(b, "arm | G/ip | G/v3b | range")[1:]] == ["FAILED", "HELD"]


def test_the_decision_block_names_the_commits_the_files_the_code_and_repeats_the_arm_sentences(real):
    dec = copy.deepcopy(real["decision"])
    dec["inputs_sha256"] = {"a.csv": "aa" * 32, "b.json": "bb" * 32}
    dec.update(B=77, planner_part_bytes=12345)
    dec["code"]["git_head"] = "0123456789abcdef"
    b = TA.render_decision(dec, real["score"], {"decision4.json": "d" * 12, "score4.json": "e" * 12, "identity4.json": "f" * 12})
    assert f"(first committed in {'d' * 12}; `score4.json` in {'e' * 12}; `identity4.json` in {'f' * 12})" in b
    assert "with B = 77 and the declared seeds (scene clusters 20261205, family units 20261204), on the planner's part of 12345 bytes." in b
    assert dict((r[0], r[1]) for r in table(b, "file of")[1:]) == {"a.csv": "aa" * 32, "b.json": "bb" * 32}
    assert "Code of the decision stage: git head 012345678" in b and "git head 0123456789ab" in b
    assert all(TA.arm_sentence(a, dec["arms"][a]) in b for a in TA.ARMS4)
    assert b.rstrip().endswith("<!-- end: thin_decision -->") and "after this record and this document are committed" in b


# ------------------------------------------------------------------ the HOLD blocks (hand-made record: hold4.json does not exist yet)
def hand_hold() -> dict:
    cmp_, gate, g, plates = {}, {}, {}, {}
    arms = list(TA.ARMS4) + [f"{s}_{x}" for s in TA.READOUTS for x in ("C1", "C2")]
    for i, a in enumerate(arms):
        cmp_[a] = {}
        for j, c in enumerate(TA.CELLS4):
            cmp_[a][c] = dict(n=200 + j, n_found=190 + j, n_affected=i + j, share_affected=(i + j) / (200 + j), med_x=10.0 + i, med_t=9.0 + i, mean_x=20.0 + i + j, mean_t=18.0 + i + j, aff_med_x=100.0 + i, aff_med_t=50.0 + i,
                              aff_mean_x=110.0 + i, aff_mean_t=55.0 + i, n_worse10=j)
    for i, a in enumerate(TA.ARMS4):
        trig = bool(i % 2)
        gate[a] = {"cells": {"K/ip": {"mean_x": 20.0 + i, "mean_t": 21.5 + i, "larger": True}, "K/v3b": {"mean_x": 30.0 + i, "mean_t": 29.0 + i, "larger": False}}, "triggered": trig}
        g[a] = {"shares": {"K/ip": 0.031 + i / 100, "K/v3b": 0.02}, "limit": 0.05, "gate_triggered": trig, "held": i == 0, "offered_as_primary_final": i == 2}
    for c in TA.CELLS4:
        plates[c] = {a: dict(n_plates=100, med_plate=8.25, mean_plate=9.5, signed_plate=-1.25) for a in ("R0", "C2", "C1")}
        plates[c]["T2_C1"] = dict(n_plates=100, med_plate=7.25, mean_plate=8.5, signed_plate=-0.25, n_plates_affected=12, aff_plate_med_x=40.0, aff_plate_med_t=10.0, n_extras=3, n_missed=4)
    return {"stage": "hold", "label": "families not used for the design; fifth use of these rows", "B": 10000, "seconds": 12.34, "code": {"git_head": "abcdef0123456789"}, "decision_sha256": "x",
            "cells": {c: {"n": 200 + j, "n_found": 190 + j, "plates": 50 + j, "families": ["f1", "f2", "f3"]} for j, c in enumerate(TA.CELLS4)}, "cmp": cmp_, "gate": gate, "g": g, "plates": plates}


def test_the_hold_outcome_block_reports_the_gate_the_shares_and_the_final_offer_per_arm(real):
    dec, hold = hand_decision(real), hand_hold()                        # T2(C2): offered before the HOLD step in this record, not offered in the HOLD record
    b = TA.render_hold_outcome(dec, hold)
    assert b.startswith("<!-- block: thin_hold_outcome -->\n**HOLD, once (families not used for the design; fifth use of these rows; code git head abcdef012345; B = 10000).")
    rows = table(b, "arm | holds by 0.6")[1:]
    assert [r[0] for r in rows] == ["T(C1)", "T(C2)", "T2(C1)", "T2(C2)"]
    assert rows[0][3:] == ["20.00 -> 21.50", "30.00 -> 29.00", "no", "3.1 % / 2.0 %", "HELD", "no"]
    assert rows[1][3:] == ["21.00 -> 22.50", "31.00 -> 30.00", "yes", "4.1 % / 2.0 %", "FAILED", "no"]
    assert rows[2][5] == "no" and rows[2][8] == "yes" and rows[3][5] == "yes" and rows[3][8] == "no" and dec["arms"]["T2_C2"]["offered_as_primary_before_hold"] is True
    assert [r[1] for r in rows] == [TA.yn(dec["arms"][a]["holds_0_6"]) for a in TA.ARMS4] and [r[2] for r in rows] == [TA.yn(dec["arms"][a]["meets_stage2_five"]) for a in TA.ARMS4]
    assert "- T(C1): the second gate is not triggered; expectation (g) HELD; the arm may not be offered as a primary arm (final)." in b
    assert "- T2(C1): the second gate is not triggered; expectation (g) FAILED; the arm may be offered as a primary arm (final)." in b
    assert "- T(C2): the second gate is triggered;" in b and "below 5 % and the second gate is not triggered" in b and TA.LIMIT_SENTENCE in b
    assert "- T: (c) HELD, (d) FAILED, (e) HELD, (f) FAILED, (g) T(C1) HELD, T(C2) FAILED." in b                       # (g) per arm from the HOLD record, (c) to (f) from the decision record
    assert "- T2: (c) FAILED, (d) HELD, (e) FAILED, (f) HELD, (g) T2(C1) FAILED, T2(C2) FAILED." in b
    assert "- " + dec["a_and_b"] + "." in b


def test_the_hold_cells_block_computes_the_share_worse_from_the_counts_and_tables_the_readouts():
    import math
    assert TA.share_worse({"n_affected": 8, "n_worse10": 2}) == 0.25 and math.isnan(TA.share_worse({"n_affected": 0, "n_worse10": 0}))
    hold = hand_hold()
    b = TA.render_hold_cells(hold)
    cells = {r[0]: r[1:] for r in table(b, "cell | HOLD items")[1:]}
    assert cells["K/v3b"] == ["203", "193", "53", "3"] and list(cells) == list(TA.CELLS4)
    rows = table(b, "arm | cell | items | found")[1:]
    assert len(rows) == 16 and [(r[0], r[1]) for r in rows][:5] == [("T(C1)", "G/ip"), ("T(C1)", "G/v3b"), ("T(C1)", "K/ip"), ("T(C1)", "K/v3b"), ("T(C2)", "G/ip")]
    r = next(x for x in rows if x[:2] == ["T2(C1)", "K/ip"])               # arm index 2, cell index 2: n 202, found 192, affected 4, worse 2
    assert r[2:] == ["202", "192", "4", "2.0 %", "2", "50.0 %", "12.00 -> 11.00", "24.00 -> 22.00", "102.0 -> 52.0", "112.0 -> 57.0"]
    ro = table(b, "arm | G/ip | G/v3b | K/ip | K/v3b")[1:]
    assert len(ro) == 16 and ro[0][0] == "T_cap(C1)" and ro[1][0] == "T_cap(C2)" and ro[0][1] == f"{4 + 0} ({TA.pct(4 / 200)})"
    del hold["cmp"]["T_one_C2"]
    assert len(table(TA.render_hold_cells(hold), "arm | G/ip | G/v3b | K/ip | K/v3b")[1:]) == 15


def test_the_hold_affected_block_aggregates_the_affected_items_by_family_and_by_name():
    d = pd.DataFrame([dict(arm=a, cell=c, scene=f"s{i}", family=f, name=n, true_name=tn, vt=5.0, ape_x=x, ape_t=t) for i, (a, c, f, n, tn, x, t) in enumerate((
        ("T2_C1", "K/ip", "Fam1", "tortilla chips", "tortilla chips", 100.0, 20.0), ("T2_C1", "K/ip", "Fam1", "tortilla chips", "tortilla chips", 200.0, 30.0), ("T2_C1", "K/ip", "Fam1", "tortilla chips", "tortilla chips", 600.0, 100.0),
        ("T2_C1", "K/ip", "Fam2", "crisps", "burrito", 50.0, 70.0), ("T_C2", "G/ip", "Fam3", "x", "x", 40.0, 10.0), ("T2_C1", "G/ip", "Fam3", "x", "x", 60.0, 20.0), ("T2_C1", "G/ip", "Fam3", "x", "x", 80.0, 40.0),
        ("T2_C1", "G/ip", "Fam3", "x", "x", 400.0, 120.0),
        ("T_cap_C1", "K/ip", "Out", "o", "o", 1.0, 1.0)))])
    b = TA.render_hold_affected(d)
    fam = table(b, "arm | cell | family unit")[1:]
    assert fam == [["T(C2)", "G/ip", "Fam3", "1", "40.0 -> 10.0"], ["T2(C1)", "G/ip", "Fam3", "3", "80.0 -> 40.0"], ["T2(C1)", "K/ip", "Fam1", "3", "200.0 -> 30.0"], ["T2(C1)", "K/ip", "Fam2", "1", "50.0 -> 70.0"]]
    nm = table(b, "arm | cell | chain's name")[1:]
    assert nm == [["T2(C1)", "K/ip", "tortilla chips", "tortilla chips", "3", "200.0 -> 30.0"], ["T2(C1)", "K/ip", "crisps", "burrito", "1", "50.0 -> 70.0"]]


def test_the_hold_plates_block_and_the_records_block():
    hold = hand_hold()
    b = TA.render_hold_plates(hold)
    rows = table(b, "cell | arm | plates")[1:]
    assert [(r[0], r[1]) for r in rows][:4] == [("G/ip", "R0"), ("G/ip", "C2"), ("G/ip", "C1"), ("G/ip", "T2(C1)")] and len(rows) == 16
    assert rows[0][2:] == ["100", "8.25", "9.50", "-1.25", "-", "- -> -", "-", "-"]
    assert rows[3][2:] == ["100", "7.25", "8.50", "-0.25", "12", "40.0 -> 10.0", "3", "4"]
    mut = {"n_mutants": 40, "n_caught": 39, "missed": ["m1"], "undecided": [], "module_sha256": "ab" * 32}
    r = TA.render_records(mut, None, hold, {"seconds": 5.56})
    t = table(r, "module against its tests")[1:]
    assert t == [["`pipeline/eval/fullplates_thin.py` against `pipeline/tests/test_fullplates_thin.py`", "40", "39", "m1", "none", "ab" * 32]]
    assert "Run times: scoring stage 5.6 s, HOLD stage 12.3 s." in r
    r2 = TA.render_records(mut, dict(mut, n_mutants=30, n_caught=30, missed=[]), None, {"seconds": 1.0})
    assert len(table(r2, "module against its tests")) == 3 and "Run times" not in r2


# ------------------------------------------------------------------ the checks of the document
def test_prose_numbers_finds_what_a_reader_would_take_for_a_result_and_nothing_else():
    ok = ("The arm T2 and the arms C1 and C2, amendment A3, sha256, stage 4B, stage-4B worker, the HOLD step, stages 1 to 3, stage 2's five conditions, section `2.4`, rule `0.6`, CONFIRM-2 and `99 %` are fine.\n"
          "# 3. A heading with 12 numbers\n<!-- block: x -->\n| 5 | 6.5 |\n<!-- end: x -->\n```\n42\n```\nsections 3 onward and sections 2.1 and 2.2 too.\n")
    assert TA.prose_numbers(ok) == []
    assert TA.prose_numbers("Seven of 12 items") == ["12"] and TA.prose_numbers("fell by 3.5 points") == ["3.5"] and TA.prose_numbers("in 2026-12-07") == ["2026", "12", "07"]
    assert TA.prose_numbers("condition 1 fails") == ["1"] and TA.prose_numbers("the 5 % limit") == ["5"] and TA.prose_numbers("about 1,5") == ["1,5"]
    assert TA.prose_numbers("a `code 5` and 7") == ["7"] and TA.prose_numbers("x\n<!-- block: b -->\n9\n<!-- end: b -->\ny 8") == ["8"] and TA.prose_numbers("## 5. head\ntext 4") == ["4"]
    assert TA.prose_numbers("T2 C1 A3 R0 S2 4B sha256 x2 2x") == []


def test_word_hits_matches_whole_words_in_any_case_only():
    assert TA.word_hits("This is Significant and PROVEN", TA.FORBIDDEN_WORDS) == ["significant", "proven"]
    assert TA.word_hits("insignificant, improves, approved", TA.FORBIDDEN_WORDS) == []
    assert TA.word_hits("It fell Because of x, and Due To y.", TA.EXPLAINING_WORDS) == ["because", "due to"]
    assert TA.word_hits("unbecause", TA.EXPLAINING_WORDS) == [] and TA.word_hits("", TA.EXPLAINING_WORDS) == []


def doc_parts():
    need("score4.json")
    b = DOC.read_bytes()
    s = TA.sections(b)
    return b, s


def test_the_document_is_cut_into_the_planner_part_section_one_section_two_and_the_rest():
    b, s = doc_parts()
    assert s["planner"] == b[:TA.TD.PLANNER_BYTES] and len(s["planner"]) == 20547
    assert s["s1"].startswith(b"\n## 1. ") and s["s2"].startswith(b"\n## 2. Readings fixed before the numbers") and s["rest"].startswith(b"\n## 3. ")
    assert s["planner"] + s["s1"] + s["s2"] + s["rest"] == b
    assert len(s["s2"]) == TA.SECTION2_BYTES and hashlib.sha256(s["s2"]).hexdigest() == TA.SECTION2_SHA256
    assert s["s2"].endswith(b"come from the committed files.\n") and b"\n## 3. " not in s["s2"] and b"\n## 2. " not in s["rest"]
    short = TA.sections(b[:s["planner"].__len__() + len(s["s1"])])
    assert short["s2"] is None and short["rest"] == b""
    no3 = TA.sections(b[:len(b) - len(s["rest"])])
    assert no3["s2"] == s["s2"] and no3["rest"] == b""


def synthetic_document(real_doc: bytes, rest: str, blocks: dict | None = None) -> tuple:
    s = TA.sections(real_doc)
    blocks = blocks if blocks is not None else {TA.RESULT_BLOCK: TA.block(TA.RESULT_BLOCK, "body")}
    tables = TA.tables_md(blocks)
    text = (s["planner"] + s["s1"] + s["s2"]).decode("utf-8") + rest
    return text.encode("utf-8"), tables, blocks


GOOD_REST = ("\n## 3. Results (x)\n\nSome words.\n\n" + TA.block(TA.RESULT_BLOCK, "body") + "\n## 4. The decision record\n\nMore words.\n")


def test_problems_is_empty_for_a_good_document_and_names_each_defect(real):
    b = DOC.read_bytes()
    s = TA.sections(b)
    doc, tables, blocks = synthetic_document(b, GOOD_REST)
    assert TA.problems(doc, tables, blocks, False) == []
    bad = lambda **kw: TA.problems(*(lambda d, t, bl: (kw.get("doc", d), kw.get("tables", t), kw.get("blocks", bl), kw.get("hold", False)))(doc, tables, blocks))
    assert any("section 0" in p for p in bad(doc=b"x" + doc[1:]))
    assert any("section 2" in p for p in bad(doc=doc.replace(b"Readings fixed before the numbers", b"Readings fixed before the NUMBERS")))
    assert any("TABLES_THIN.md" in p for p in bad(tables=tables.replace("body", "bodz")))
    assert any("TABLES_THIN.md" in p for p in bad(tables=tables + "\n"))
    assert any("differ" in p for p in bad(blocks={**blocks, "thin_extra": TA.block("thin_extra", "e")}))
    assert any("not the generated block" in p for p in bad(doc=doc.replace(b"\nbody\n", b"\nbodz\n")))
    assert any("no block thin_outcome" in p for p in bad(blocks={"thin_other": TA.block("thin_other", "o")}, tables=TA.tables_md({"thin_other": TA.block("thin_other", "o")}), doc=doc.replace(b"thin_outcome", b"thin_other")))
    assert any("headings" in p for p in bad(doc=doc.replace(b"## 4. The decision record", b"## 4. Something else")))
    swapped = (s["planner"] + s["s1"] + s["s2"]).decode() + GOOD_REST.replace("## 3. Results (x)", "## 4. The decision record (y)").replace("\n## 4. The decision record\n", "\n## 3. Results\n")
    assert any("headings" in p for p in bad(doc=swapped.encode()))
    assert any("hand-written text" in p and "7" in p for p in bad(doc=doc.replace(b"Some words.", b"Some 7 words.")))
    assert any("forbidden words" in p for p in bad(doc=doc.replace(b"Some words.", b"Some significant words.")))
    assert any("explaining words" in p for p in bad(doc=doc.replace(b"More words.", b"More words, because of that.")))
    assert any("HOLD stage" in p for p in bad(doc=doc + b"\n## 5. HOLD families\n\nx\n"))
    held = doc + b"\n## 5. HOLD families\n\nx\n\n## 6. Reproduce (x)\n\ny\n\n## 7. Not verified and limits\n\nz\n"
    assert TA.problems(held, tables, blocks, True) == []
    assert any("headings" in p for p in TA.problems(doc, tables, blocks, True))
    held_because = held.replace(b"x\n\n## 6.", b"because\n\n## 6.")
    assert not any("explaining" in p for p in TA.problems(held_because, tables, blocks, True))                  # only sections 3 and 4 are the mechanical record
    in_four = doc.replace(b"More words.", b"More words because.") + b"\n## 5. HOLD families\n\nx\n\n## 6. Reproduce (x)\n\ny\n\n## 7. Not verified and limits\n\nz\n"
    assert any("explaining" in p for p in TA.problems(in_four, tables, blocks, True))


def test_stage_doc_pastes_the_blocks_into_their_regions_and_refuses_what_it_must_refuse(tmp_path, real):
    b = DOC.read_bytes()
    thin = tmp_path / "thin"
    thin.mkdir()
    new = {TA.RESULT_BLOCK: TA.block(TA.RESULT_BLOCK, "NEW BODY"), "thin_b": TA.block("thin_b", "second")}
    (thin / TA.TABLES_NAME).write_text(TA.tables_md(new))
    s = TA.sections(b)
    rest = "\n## 3. Results\n\ntext\n\n<!-- block: thin_outcome -->\nZZOLDZZ\n<!-- end: thin_outcome -->\n\n<!-- block: thin_b -->\n<!-- end: thin_b -->\n\n## 4. The decision record\n"
    doc = tmp_path / "doc.md"
    doc.write_bytes(s["planner"] + s["s1"] + s["s2"] + rest.encode())
    TA.stage_doc(thin, doc)
    out = doc.read_text()
    assert "NEW BODY" in out and "ZZOLDZZ" not in out and "second" in out and out.count("<!-- block:") == 2 and "text\n" in out
    assert TA.sections(doc.read_bytes())["s2"] == s["s2"]
    (thin / TA.TABLES_NAME).write_text(TA.tables_md({TA.RESULT_BLOCK: new[TA.RESULT_BLOCK]}))
    with pytest.raises(KeyError):
        TA.stage_doc(thin, doc)                                                                     # a region without a generated block is an error
    (thin / TA.TABLES_NAME).write_text(TA.tables_md({**new, "thin_c": TA.block("thin_c", "third")}))
    with pytest.raises(ValueError):
        TA.stage_doc(thin, doc)                                                                     # a generated block without a region is an error
    inside = tmp_path / "inside.md"
    inside.write_bytes(s["planner"] + s["s1"] + s["s2"] + b"<!-- block: thin_b -->\nkept\n<!-- end: thin_b -->\n" + rest.encode())          # a region inside section 2 would be overwritten by the paste
    (thin / TA.TABLES_NAME).write_text(TA.tables_md(new))
    before = inside.read_bytes()
    with pytest.raises(ValueError, match="changed the planner's part, section 1 or section 2"):
        TA.stage_doc(thin, inside)
    assert inside.read_bytes() == before                                                            # and nothing was written
    tampered = doc.read_bytes().replace(b"Readings fixed before the numbers", b"Readings fixed before the NUMBERS")
    doc.write_bytes(tampered)
    (thin / TA.TABLES_NAME).write_text(TA.tables_md(new))
    TA.stage_doc(thin, doc)                                                                         # pasting never touches the text outside the regions (the check finds the change)
    assert b"NUMBERS" in doc.read_bytes()


def test_first_commit_returns_the_oldest_commit_that_added_the_file_and_unknown_without_history(tmp_path):
    repo = tmp_path / "r"
    repo.mkdir()
    g = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *a], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()
    g("init", "-q")
    (repo / "f.txt").write_text("1")
    g("add", "f.txt")
    g("commit", "-q", "-m", "one")
    first = g("rev-parse", "HEAD")
    g("rm", "-q", "f.txt")
    g("commit", "-q", "-m", "two")
    (repo / "f.txt").write_text("3")
    g("add", "f.txt")
    g("commit", "-q", "-m", "three")
    second = g("rev-parse", "HEAD")
    assert first != second
    assert TA.first_commit(repo, "f.txt") == first[:12] and len(TA.first_commit(repo, "f.txt")) == 12
    assert TA.first_commit(repo, "missing.txt") == "unknown"
    assert TA.first_commit(tmp_path / "nowhere", "f.txt") == "unknown"


def test_verify_inputs_refuses_files_other_than_the_ones_the_record_names(tmp_path):
    (tmp_path / "a.csv").write_text("x")
    (tmp_path / "decision4.json").write_text("{}")
    dec = {"inputs_sha256": {"a.csv": hashlib.sha256(b"x").hexdigest()}}
    TA.verify_inputs(tmp_path, dec, None)
    TA.verify_inputs(tmp_path, dec, {"decision_sha256": hashlib.sha256(b"{}").hexdigest()})
    (tmp_path / "a.csv").write_text("y")
    with pytest.raises(ValueError, match="a.csv"):
        TA.verify_inputs(tmp_path, dec, None)
    (tmp_path / "a.csv").write_text("x")
    with pytest.raises(ValueError, match="hold4.json"):
        TA.verify_inputs(tmp_path, dec, {"decision_sha256": "0" * 64})


def test_build_blocks_adds_the_hold_blocks_after_the_others_only_when_the_hold_record_exists(tmp_path, real):
    need(*NEEDED)
    thin = tmp_path / "thin"
    thin.mkdir()
    for f in ["score4.json", "decision4.json", "identity4.json"] + [f"{k}.csv" for k in TA.CSV_FILES] + ["rows_thin.csv.gz", "mutants_arm.json"]:
        (thin / f).write_bytes((THIN / f).read_bytes())
    plain = TA.build_blocks(thin)
    assert list(plain)[0] == "thin_outcome" and "thin_hold_outcome" not in plain and len(plain) == 19 and list(plain)[-1] == "thin_decision"
    hold = hand_hold()
    hold["decision_sha256"] = hashlib.sha256((thin / "decision4.json").read_bytes()).hexdigest()
    (thin / "hold4.json").write_text(json.dumps(hold))
    pd.DataFrame([dict(arm="T2_C1", cell="K/ip", scene="s1", family="F", name="n", true_name="n", vt=1.0, ape_x=5.0, ape_t=3.0)]).to_csv(thin / "hold4_affected.csv", index=False)
    for k in ("hold4_cells", "hold4_plates"):
        pd.DataFrame([{"a": 1}]).to_csv(thin / f"{k}.csv", index=False)
    with_hold = TA.build_blocks(thin)
    assert list(with_hold)[:len(plain)] == list(plain) and all(with_hold[k] == plain[k] for k in plain)                      # the earlier blocks do not change
    assert list(with_hold)[len(plain):] == ["thin_hold_outcome", "thin_hold_cells", "thin_hold_affected", "thin_hold_plates", "thin_records"]
    assert "`pipeline/eval/fullplates_thin.py` against" in with_hold["thin_records"] and "tools/thin_arm_doc.py" not in with_hold["thin_records"]
    hold["decision_sha256"] = "0" * 64
    (thin / "hold4.json").write_text(json.dumps(hold))
    with pytest.raises(ValueError, match="hold4.json"):
        TA.build_blocks(thin)


def test_main_runs_the_three_commands_on_a_copy_of_the_files(tmp_path, real, capsys, monkeypatch):
    need(*NEEDED)
    monkeypatch.setattr(TA, "first_commit", lambda thin, name: real["commits"].get(name, "unknown"))          # the copy is outside the repository: the commits are those of the real one
    thin = tmp_path / "thin"
    thin.mkdir()
    optional = ["hold4.json", "hold4_cells.csv", "hold4_affected.csv", "hold4_plates.csv", "mutants_arm.json", "mutants_arm_doc.json"]          # present once the HOLD stage has run: the document then has their regions
    for f in ["score4.json", "decision4.json", "identity4.json"] + [f"{k}.csv" for k in TA.CSV_FILES] + ["rows_thin.csv.gz"] + [f for f in optional if (THIN / f).exists()]:
        (thin / f).write_bytes((THIN / f).read_bytes())
    n_blocks = len(TA.build_blocks(thin))
    assert n_blocks == (24 if (THIN / "hold4.json").exists() else 19)
    assert TA.main(["tables", "--thin", str(thin)]) == 0 and f"{n_blocks} blocks" in capsys.readouterr().out
    assert (thin / TA.TABLES_NAME).read_text() == TA.tables_md(TA.build_blocks(thin))
    doc = tmp_path / "doc.md"
    doc.write_bytes(DOC.read_bytes())
    assert TA.main(["doc", "--thin", str(thin), "--doc", str(doc)]) == 0 and "blocks pasted" in capsys.readouterr().out
    assert TA.main(["check", "--thin", str(thin), "--doc", str(doc)]) == 0
    assert capsys.readouterr().out.startswith(f"OK: the document equals the {n_blocks} blocks")
    doc.write_bytes(doc.read_bytes().replace(b"\n## 3. Results", b"\n## 3. Something"))
    assert TA.main(["check", "--thin", str(thin), "--doc", str(doc)]) == 1 and capsys.readouterr().out.startswith("MISMATCH: ")


# ------------------------------------------------------------------ data tests: the committed files and the committed document
def test_data_the_tables_file_is_the_set_of_blocks_regenerated_from_the_committed_files(real):
    need(TA.TABLES_NAME)
    if real["commits"]["decision4.json"] == "unknown":
        pytest.skip("no git history in this checkout: the block of the decision record names its commits")
    blocks = TA.build_blocks(THIN, real)
    assert (THIN / TA.TABLES_NAME).read_text() == TA.tables_md(blocks)
    assert len(blocks) >= 19 and list(blocks)[0] == "thin_outcome"


def test_data_the_document_holds_every_generated_block_byte_for_byte_and_no_other_block(real):
    need(TA.TABLES_NAME)
    text = DOC.read_text()
    tables = TA.FB.parse_blocks((THIN / TA.TABLES_NAME).read_text())
    assert len(tables) >= 19
    assert set(TA.FB.parse_blocks(text)) == set(tables)
    for k, b in tables.items():
        assert b in text, k
    assert TA.FB.paste_blocks(text, tables) == text
    assert text.count("<!-- block: ") == len(tables) and text.count("<!-- end: ") == len(tables)


def test_data_the_planner_part_section_one_and_section_two_are_unchanged(real):
    need(TA.TABLES_NAME)
    b = DOC.read_bytes()
    assert TA.TD.planner_problem(b) is None and len(TA.sections(b)["planner"]) == TA.TD.PLANNER_BYTES
    s2 = TA.sections(b)["s2"]
    assert len(s2) == TA.SECTION2_BYTES and hashlib.sha256(s2).hexdigest() == TA.SECTION2_SHA256
    ok, msg = TA.TD.check(DOC, repo=TA.history_repo())
    assert ok, msg
    if (REPO / ".git").exists() or (REPO / ".git").is_file():
        r = subprocess.run(["git", "-C", str(REPO), "log", "--format=%H", "--", "docs/FULL_PLATES_THIN.md"], capture_output=True, text=True)
        commits = r.stdout.split()
        first_with_s2 = [c for c in commits if subprocess.run(["git", "-C", str(REPO), "show", f"{c}:docs/FULL_PLATES_THIN.md"], capture_output=True).stdout.find(b"\n## 2. Readings fixed before the numbers") >= 0]
        if first_with_s2:
            blob = subprocess.run(["git", "-C", str(REPO), "show", f"{first_with_s2[-1]}:docs/FULL_PLATES_THIN.md"], capture_output=True).stdout
            assert TA.sections(blob)["s2"] == s2 and b.startswith(blob)


def test_data_the_document_passes_its_own_check_and_the_hand_written_text_has_no_number(real):
    need(TA.TABLES_NAME)
    blocks = TA.build_blocks(THIN, real)
    problems = TA.problems(DOC.read_bytes(), (THIN / TA.TABLES_NAME).read_text(), blocks, (THIN / "hold4.json").exists())
    assert problems == []
    rest = TA.sections(DOC.read_bytes())["rest"].decode()
    assert TA.prose_numbers(rest) == []
    plain = re.sub(r"```.*?```", "", TA.FB.BLOCK_RE.sub("", rest), flags=re.S)
    plain = TA.CODE_SPAN.sub("", plain)
    plain = "\n".join(line for line in plain.splitlines() if not line.startswith("#"))
    assert re.findall(r"(?<![\w.])\d+(?:[.,]\d+)+(?![\w])|(?<![\w.])\d{2,}(?![\w])", plain) == []             # the looser check of stage 2's data test, on the same text


def test_data_the_layout_has_the_declared_headings_in_order_and_the_result_block_comes_first(real):
    need(TA.TABLES_NAME)
    doc = DOC.read_text()
    heads = ["## 0. Declaration", "## 1. The prior table", "## 2. Readings fixed before the numbers", "## 3. Results", "## 4. The decision record"]
    if (THIN / "hold4.json").exists():
        heads += ["## 5. HOLD families", "## 6. Reproduce", "## 7. Not verified and limits"]
    pos = [doc.index(h) for h in heads]
    assert pos == sorted(pos)
    tail = doc[doc.index("## 3. Results"):]
    assert tail.index("<!-- block: thin_outcome -->") < tail.index("<!-- block: thin_rows -->") < tail.index("<!-- block: thin_decision -->")
    assert tail.index("### 3.1 ") < tail.index("<!-- block: thin_outcome -->") < tail.index("### 3.2 ")
    assert all(f"### 3.{k} " in tail for k in range(1, 11))
    has5 = any(h.startswith("## 5. ") for h in re.findall(r"^## .*$", doc, flags=re.M))
    assert has5 == (THIN / "hold4.json").exists()                                                       # the HOLD sections exist exactly when the HOLD record does


def test_data_the_words_of_the_decision_record_are_mechanical(real):
    need(TA.TABLES_NAME)
    rest = TA.sections(DOC.read_bytes())["rest"].decode()
    assert TA.word_hits(rest, TA.FORBIDDEN_WORDS) == []
    k = rest.find("\n## 5. ")
    assert TA.word_hits(rest if k < 0 else rest[:k], TA.EXPLAINING_WORDS) == []


def test_data_the_result_sentences_of_the_record_are_in_the_document_and_its_outcome_table_equals_the_record(real):
    need(TA.TABLES_NAME)
    doc = DOC.read_text()
    dec = json.loads((THIN / "decision4.json").read_text())
    for a in TA.ARMS4:
        assert TA.arm_sentence(a, dec["arms"][a]) in doc
        assert dec["stage2_conditions"][a]["sentence"] in doc
    assert dec["a_and_b"] in doc and TA.LIMIT_SENTENCE in doc
    outcome = TA.FB.parse_blocks(doc)[TA.RESULT_BLOCK]
    rows = table(outcome, "arm | class")[1:]
    assert len(rows) == 4
    for r, a in zip(rows, TA.ARMS4):
        rec = dec["arms"][a]
        word = {"yes": True, "no": False}
        assert r[0] == a.replace("_C", "(C") + ")" and word[r[2]] == rec["holds_0_6"] and word[r[4]] == rec["meets_stage2_five"] and word[r[6]] == rec["offered_as_primary_before_hold"]
        assert (r[3] == "none" and rec["failing_0_6"] == []) or r[3] == ", ".join(str(x) for x in rec["failing_0_6"])
        assert (r[5] == "none" and rec["failing_stage2"] == []) or r[5] == ", ".join(str(x) for x in rec["failing_stage2"])
    for spec in ("T", "T2"):
        e = dec["expectations"][spec]
        want = f"- {spec}: " + ", ".join(f"({k}) {'HELD' if e[k]['held'] else 'FAILED'}" for k in "cdef") + f", (g) {e['g']}."
        assert want in outcome


def test_data_the_hold_stage_of_the_module_asks_for_the_files_and_the_block_that_this_tool_generates():
    from eval import fullplates_thin as FT
    assert FT.RESULT_BLOCK == TA.RESULT_BLOCK and tuple(FT.DECISION_FILES) == tuple(TA.DECISION_FILES)
    need(TA.TABLES_NAME)
    assert all((THIN / f).exists() for f in TA.DECISION_FILES) and f"<!-- block: {FT.RESULT_BLOCK} -->" in DOC.read_text()


def test_data_the_blocks_of_the_hold_stage_exist_in_the_document_once_the_hold_record_exists(real):
    need("hold4.json", "hold4_cells.csv", "hold4_affected.csv", "hold4_plates.csv")
    names = set(TA.FB.parse_blocks(DOC.read_text()))
    assert {"thin_hold_outcome", "thin_hold_cells", "thin_hold_affected", "thin_hold_plates", "thin_records"} <= names
    h = json.loads((THIN / "hold4.json").read_text())
    assert h["decision_sha256"] == hashlib.sha256((THIN / "decision4.json").read_bytes()).hexdigest()


def test_data_the_mutation_record_of_this_tool_names_the_committed_tool_and_every_mutant_was_caught():
    need("mutants_arm_doc.json")
    j = json.loads((THIN / "mutants_arm_doc.json").read_text())
    assert j["module_sha256"] == hashlib.sha256((REPO / "pipeline/tools/thin_arm_doc.py").read_bytes()).hexdigest()
    assert j["n_mutants"] >= 30 and j["n_caught"] == j["n_mutants"] and j["missed"] == [] and j["undecided"] == [] and len(j["mutants"]) == j["n_mutants"]
    assert j["tests_sha256"] == hashlib.sha256((REPO / "pipeline/tests/test_thin_arm_doc.py").read_bytes()).hexdigest()


def test_data_the_hold_outputs_were_committed_alone_after_the_document_and_before_the_hold_blocks(real):
    need("hold4.json")
    def commits(args):
        r = subprocess.run(["git", "-C", str(TA.history_repo()), "log", "--format=%H", *args], capture_output=True, text=True)
        return r.stdout.split()
    def is_ancestor(a, b):
        return subprocess.run(["git", "-C", str(TA.history_repo()), "merge-base", "--is-ancestor", a, b]).returncode == 0
    added = commits(["--diff-filter=A", "--", "results/fullplates/thin/hold4.json"])
    if not added:
        pytest.skip("the HOLD record is not committed with history in this checkout")
    hold = added[-1]
    files = subprocess.run(["git", "-C", str(TA.history_repo()), "show", "--name-only", "--format=", hold], capture_output=True, text=True).stdout.split()
    assert sorted(files) == sorted(f"results/fullplates/thin/{n}" for n in ("hold4.json", "hold4_cells.csv", "hold4_affected.csv", "hold4_plates.csv"))        # alone
    first_outcome = commits(["-S<!-- block: thin_outcome -->", "--", "docs/FULL_PLATES_THIN.md"])[-1]
    first_tables = commits(["--diff-filter=A", "--", "results/fullplates/thin/TABLES_THIN.md"])[-1]
    first_decision = commits(["--diff-filter=A", "--", "results/fullplates/thin/decision4.json"])[-1]
    first_hold_block = commits(["-S<!-- block: thin_hold_outcome -->", "--", "docs/FULL_PLATES_THIN.md"])
    for earlier in (first_decision, first_tables, first_outcome):
        assert is_ancestor(earlier, hold) and earlier != hold
    if first_hold_block:
        assert is_ancestor(hold, first_hold_block[-1]) and hold != first_hold_block[-1]
