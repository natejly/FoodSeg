"""Tests of section 2.1 of docs/S3D_FIT.md (the scoring event of track MAIN/s3dfit).

The section is the rendering of scripts/s3f_doc21_text.md by scripts/s3f_doc21_tables.py from the committed files of the event; these tests check that the document holds exactly that rendering, and that the statements the
number check cannot compute (the numbers of HELD and FAILED verdicts, the picks per fold, the rows of the staged input, the split of the deliberate defects, the cells with equal errors) are true of the files.
They read only committed files under results/s3dfit and the committed test files named below; nothing is scored."""
from __future__ import annotations

import importlib.util
import json
import os
import re
from collections import Counter
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
R = ROOT / "results" / "s3dfit"
S2 = R / "stage2"


@pytest.fixture(scope="module")
def G():
    old = os.getcwd()
    os.chdir(ROOT)
    try:
        spec = importlib.util.spec_from_file_location("s3f_doc21_tables", ROOT / "scripts" / "s3f_doc21_tables.py")
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        yield m
    finally:
        os.chdir(old)


@pytest.fixture(scope="module")
def rendered(G):
    return G.render((ROOT / "scripts" / "s3f_doc21_text.md").read_text())


@pytest.fixture(scope="module")
def X():
    return json.loads((S2 / "readouts_a42" / "readouts_a42.json").read_text())


def test_the_document_holds_the_rendering_of_the_template_exactly_once(rendered):
    doc = (ROOT / "docs" / "S3D_FIT.md").read_text()
    assert doc.count(rendered) == 1
    assert len(re.findall(r"^## 2\.1 ", doc, flags=re.M)) == 1
    assert "{{" not in rendered and "}}" not in rendered and "n/a" not in rendered


def test_the_planners_correction_of_the_time_of_the_acceptance_is_in_the_text(rendered):
    assert "accepted by the planner on 2026-12-07, about 00:05 CST, after the event had run" in rendered
    assert "The worker chose this handling before the event, when the defect was found; it was accepted by the planner" in rendered
    assert "The acceptance came after the event, not before it." in rendered
    assert "00:12" not in rendered
    assert "This is a deviation from \"run the scorer's command as it stands\", and is named as such." in rendered


def test_nothing_of_a_sealed_set_an_absolute_path_or_an_address_is_named(rendered):
    for bad in ("results/voldial/test", "results/s3deasy/test_", "mirror_test_sealed", "seal2", "confirm2cap", "s996", "s997", "/home/", "@", "bouchet", "ssh "):
        assert bad not in rendered, bad


def test_the_verdicts_of_the_expectations_are_four_held_and_five_failed_as_the_text_says(X, rendered):
    e = X["expectations"]
    verdicts = {k: v["verdict"] for k, v in e.items() if isinstance(v, dict) and "verdict" in v and k not in ("height_readout",)}
    verdicts["height_readout"] = e["height_readout"]["verdict"]
    held = sorted(k.split("_")[0] if k != "height_readout" else "height" for k, v in verdicts.items() if v == "HELD")
    failed = sorted(k.split("_")[0] for k, v in verdicts.items() if v == "FAILED")
    assert held == ["E1", "E6", "E7", "height"] and failed == ["E2", "E3", "E4", "E5", "T1"]
    assert "four HELD (E1, E6, E7 and the height read-out) and five FAILED (E2, E3, E4, E5 and T1)" in rendered
    assert e["height_readout"]["direction_and_order"] == "HELD" and e["height_readout"]["size_verdict"] == "HELD"


def test_the_numbers_behind_the_failed_and_held_verdicts_are_the_ones_the_text_names(X, rendered):
    e = X["expectations"]
    assert list(e["E2_pure_v_mesh_above_15"]["scores"]) == ["R7|V_mesh|MED", "R7|V_mesh|SIL", "R8|V_mesh|MED", "R8|V_mesh|SIL"]      # the order of the parenthesis in the text
    assert max(e["E2_pure_v_mesh_above_15"]["scores"].values()) < e["E2_pure_v_mesh_above_15"]["threshold"]
    d3 = e["E3_pure_v_close_within_1_5_of_the_blend"]
    assert list(d3["differences_to_c1"]) == ["E0i|V_close|MED", "R7|V_close|MED", "R8|V_close|MED"] and min(d3["differences_to_c1"].values()) > d3["limit"]
    d4 = e["E4_blended_within_1_of_plane_closing"]
    over = [k for k, v in d4["differences_to_c2"].items() if abs(v) > d4["limit"]]
    assert over == ["E0i|V_close|MED|w0.75"]                                                                                           # the only one of the nine beyond the limit
    rest = {k: v for k, v in d4["differences_to_c2"].items() if k != over[0]}
    assert max(rest, key=rest.get) == "R8|V_sil|MED|w0.75" and min(d4["differences_to_c2"], key=d4["differences_to_c2"].get) == "R7|V_close|MED|w0.75"
    d5 = e["E5_guard_improves_v_mesh_by_more_than_2"]
    assert [k for k, v in d5["gains"].items() if v > d5["threshold"]] == ["R8|V_mesh|MED"]
    d7 = e["E7_five_categories_every_pure_arm_worse_than_plane_closing"]
    assert min(d7["scores"], key=d7["scores"].get) == "R7|V_close|MED" and min(d7["scores"].values()) > d7["plane_closing"] and d7["not_worse"] == []
    t1 = e["T1_true_x_fit_r7_v_mesh_below_5"]
    allt = t1["all_true_x_fit_scores"]
    assert len(allt) == 15 and min(allt.values()) == allt["TRUEfit-R8|V_close"] == allt["TRUEfit-R8|V_close_unclipped"] and min(allt.values()) > t1["threshold"]
    assert t1["score"] == allt["TRUEfit-R7|V_mesh"]
    d6 = e["E6_guard_leaves_v_close_within_0_5"]
    assert max(abs(v) for v in d6["differences"].values()) <= d6["limit"]


def test_all_21_folds_of_the_candidates_run_pick_the_same_arm_and_the_read_out_run_picks_eleven_and_ten():
    v = json.loads((S2 / "fit_verdict.json").read_text())
    folds = v["procedure_primary"]["chosen_per_fold"]
    assert len(folds) == 21 and set(folds.values()) == {v["verdict"]["chosen_on_gt"]} == {"R7|V_close|MED|w0.75"}
    v1 = json.loads((S2 / "run1_readout" / "fit_verdict.json").read_text())
    assert Counter(v1["procedure_primary"]["chosen_per_fold"].values()) == {"R8|V_mesh|SIL": 11, "R7|V_close|MED|w0.75": 10}
    assert v1["verdict"]["chosen_on_gt"] == "R8|V_mesh|SIL"


def test_the_staged_input_is_the_run2_rows_plus_the_4140_trueFit_rows_of_run1_15_arms_in_each_of_276_cells(G):
    r1 = pd.read_csv(S2 / "fit_rows_run1.csv", low_memory=False)
    r2 = pd.read_csv(S2 / "fit_rows_run2.csv", low_memory=False)
    tf = r1[r1["arm"].str.startswith("TRUEfit-")]
    assert len(tf) == 4140 and len(r2) == 19412 and len(r1) == 23552 == len(r2) + len(tf)
    cells = tf.groupby(["celltag", "scene"])["arm"]                                    # a cell = a context tag (6 of them) x a scene (46)
    assert tf["arm"].nunique() == 15 and cells.ngroups == 276 and (cells.nunique() == 15).all() and tf["celltag"].nunique() == 6
    assert not r2["arm"].str.startswith("TRUEfit-").any()
    md, _ = G.b_inputs()                        # asserts the sha256 of the reconstruction against the one recorded in readouts_a42.json, and of the scorer and the module
    assert md.count("\n") == 9


def test_the_deliberate_defects_split_35_of_the_module_and_3_of_the_copy_of_the_scorer():
    m = json.loads((R / "checks" / "mutants_s3f_readouts.json").read_text())
    c = Counter(x["file"] for x in m["mutants"])
    assert c == {"pipeline/eval/s3f_score_readouts.py": 35, "pipeline/eval/s3f_score.py": 3}
    assert m["n_mutants"] == m["n_caught"] == 38 and all(x["caught"] for x in m["mutants"]) and m["missed"] == [] and m["undecided"] == []


def test_the_number_of_tests_the_text_names_is_the_number_of_test_functions():
    assert len(re.findall(r"^def test_", (ROOT / "pipeline" / "tests" / "test_s3f_score_readouts.py").read_text(), flags=re.M)) == 21
    assert len(re.findall(r"^def test_", (ROOT / "pipeline" / "tests" / "test_s3f_score_trueappend.py").read_text(), flags=re.M)) == 3


def test_the_cells_where_e0i_has_a_lower_higher_or_equal_error_in_run2_than_in_run1():
    t = pd.read_csv(S2 / "readouts_a42" / "e0i_per_cell.csv")
    d = t["ape_run2_minus_run1"]
    assert (len(t), int((d < 0).sum()), int((d > 0).sum()), int((d == 0).sum()), int(d.isna().sum())) == (276, 223, 45, 8, 0)
    eq = t[d == 0]
    assert (eq["volume_ml_run2"] == eq["volume_ml_run1"]).all()                      # "equal (the same volume in both runs)"


def test_the_candidate_counts_of_every_context_add_up_to_18_and_the_references_come_in_the_order_of_the_layout(G):
    for ctx in ("gtB", "gtNP", "samB"):
        n = G.n_candidates(ctx)
        assert n == 18 and sum(G.n_side(ctx, b, s) for b in ("d_c1", "d_plane") for s in ("above", "below", "inside")) == 2 * n
    md, missing = G.b_main("gtB")
    rows = [ln for ln in md.splitlines()[2:]]
    kinds = [ln.split(" | ")[1] for ln in rows]
    assert kinds[:18] == ["candidate"] * 18 and len(rows) == 26 and missing == []
    assert [ln.split(" | ")[0].lstrip("| ") for ln in rows[18:]] == [c.replace("|", "/") for c in G.REFS]
    assert G.b_main("samB")[1] == ["O_hid1", "O_hid2"]                                # the chain's masks hold no oracle arms O_hid1, O_hid2: named in the text, never filled


def test_the_guard_run_holds_40_guarded_pure_arms_and_the_same_number_blended():
    g = pd.read_csv(S2 / "readouts_a42" / "guard_tables.csv")
    g = g[(g["masks"] == "gt") & (g["rung"] == "B") & (g["set"] == "all46") & (g["pop"] == "all") & g["label"].notna()]
    blended = g["config"].str.endswith("|w0.75")
    assert len(g) == 80 and int(blended.sum()) == 40 and int((~blended).sum()) == 40


def test_numbers_are_rounded_as_the_number_check_expects_and_a_missing_cell_is_never_filled(G):
    assert G.f(12.489470744599696) == "12.49" and G.f(0.0) == "0.00"
    assert G.sd(0.6436606873771495, -4.288978217543697, 3.34440179266082) == "+0.64 [-4.29, 3.34]"
    assert G.iv(7.61462669446684, 5.540829513699293, 13.07796770394442) == "7.61 [5.54, 13.08]"
    assert G.sci(7.105427357601002e-15) == "7.1e-15" and G.sci(0.0) == "0.0"
    assert G.cn("R7|V_close|MED|w0.75") == "R7/V_close/MED/w0.75"
    assert G.lohi("median_ip") == ("lo_ip", "hi_ip") and G.lohi("d_c1") == ("d_c1_lo", "d_c1_hi") and G.lohi("score") == ("score_lo", "score_hi")
    before = G.NA_COUNT[0]
    assert G.f(float("nan")) == "n/a" and G.iv(1.0, float("nan"), 2.0) == "n/a" and G.NA_COUNT[0] == before + 2


def test_a_placeholder_that_cannot_be_filled_stops_the_rendering(G):
    with pytest.raises(RuntimeError):
        G.render("{{ C('gtB', 'no such config', 'score') }}")
    with pytest.raises(RuntimeError):
        G.render("{{ J('X', 'no/such/path') }}")
    assert G.render("a {{ C('gtB', 'blend|w0.75', 'score') }} b") == "a 6.97 b"


def _table_after(text, marker):
    i = text.index(marker)
    j = text.index("\n|", i)
    rows = []
    for ln in text[j + 1:].splitlines():
        if not ln.startswith("|"):
            break
        rows.append([c.strip() for c in ln.strip().strip("|").split("|")])
    return rows[2:]


def test_the_words_of_the_verdict_tables_are_the_words_of_the_files(rendered):
    """The number check reads numbers, not words: the labels, flags, picks and verdicts of the tables are compared with the files here."""
    v = json.loads((S2 / "fit_verdict.json").read_text())
    V, P = v["verdict"], v["procedure_primary"]
    t = {r[0]: r[1] for r in _table_after(rendered, "The verdict as `stage2/fit_verdict.json` states it")}
    low = lambda b: str(b).lower()  # noqa: E731
    assert t["label of section 0.8"] == f"**{V['label']}**" == "**NULL**"
    assert t["procedure's pick on all items"] == "`" + V["chosen_on_gt"].replace("|", "/") + "`"
    assert t["improves (the interval excludes 0 on the improving side)"] == low(V["improves"]) == "false"
    assert t["wrong_side (the interval excludes 0 on the other side)"] == low(V["wrong_side"]) == "false"
    assert t["bias_ok"] == low(V["bias_ok"]) == "true" and t["chain_ok"] == low(V["chain_ok"]) == "true"
    assert t["improves_but_side_condition_failed"] == low(V["improves_but_side_condition_failed"]) == "false"
    assert t["in-sample choice and its score (a read-out, not the verdict)"].startswith("`" + P["insample_choice"].replace("|", "/") + "`")
    v1 = json.loads((S2 / "run1_readout" / "fit_verdict.json").read_text())
    L = "first run, double-wall input"
    t1 = {r[0]: r[1] for r in _table_after(rendered, "Table 2.1q, the pick and the scorer's label")}
    assert t1[f"label of the scorer on the rows of run 1 ({L}; a read-out, not a verdict)"] == f"**{v1['verdict']['label']}**"
    assert t1[f"pick on all items ({L})"] == "`" + v1["verdict"]["chosen_on_gt"].replace("|", "/") + "`"
    assert t1[f"picks in the leave-one-category-out folds ({L})"] == "`R8/V_mesh/SIL` in 11, `R7/V_close/MED/w0.75` in 10"


def test_the_verdict_column_of_the_expectation_table_is_the_codes_verdict(X, rendered):
    e = X["expectations"]
    rows = _table_after(rendered, "Table 2.1r, the planner's expectations and the code's verdicts")
    want = [e["E1_verdict_null_or_worse"]["verdict"], e["E2_pure_v_mesh_above_15"]["verdict"], e["E3_pure_v_close_within_1_5_of_the_blend"]["verdict"], e["E4_blended_within_1_of_plane_closing"]["verdict"],
            e["E5_guard_improves_v_mesh_by_more_than_2"]["verdict"], e["E6_guard_leaves_v_close_within_0_5"]["verdict"], e["E7_five_categories_every_pure_arm_worse_than_plane_closing"]["verdict"],
            e["T1_true_x_fit_r7_v_mesh_below_5"]["verdict"], e["height_readout"]["direction_and_order"], e["height_readout"]["size_verdict"]]
    assert [r[0] for r in rows] == ["E1", "E2", "E3", "E4", "E5", "E6", "E7", "T1", "A3 item 4", "A3 item 4"]
    assert [r[3] for r in rows] == want == ["HELD", "FAILED", "FAILED", "FAILED", "FAILED", "HELD", "HELD", "FAILED", "HELD", "HELD"]
