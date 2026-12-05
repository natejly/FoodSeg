"""Tests of tools.voldial_r2a_numcheck on small synthetic files: a number must be a cell of a file NAMED in its own paragraph / table caption (within rounding, with its sign), an interval must be one row's point estimate and
interval columns, a table row must be one row of its file, counts come from a claims list, and the warnings fire."""
from __future__ import annotations

import json

import pytest

from tools import voldial_r2a_numcheck as N


@pytest.fixture()
def res(tmp_path):
    base = tmp_path / "res"
    (base / "tables").mkdir(parents=True)
    (base / "tables" / "a.csv").write_text(
        "config,score,score_lo,score_hi,d_gate,d_gate_lo,d_gate_hi,loco_score,loco_lo,loco_hi\n"
        "stock|hs0.25_ss0,7.6969,4.1,12.12,-2.49,-6.0,1.5,9.04,6.0,15.0\n"
        "plane|stock,11.5,10.4,19.5,-4.0,-9.0,-1.0,11.7,10.4,20.0\n")
    (base / "tables" / "b.csv").write_text("x,y\n1.23,9.87\n")
    (base / "tables" / "j.json").write_text(json.dumps({"stock": {"rows": 64, "max_abs": 5.684e-14}, "items": [1, 2, 3]}))
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "decl.md").write_text("the tolerance is 0.45 points and the grid 0.25\n")
    return tmp_path, base


def run(res, doc, **kw):
    root, base = res
    return N.Checker(root, base, kw.get("loose")).check_doc(doc, kw.get("allow"))


def test_found_in_named_file_with_rounding_and_sign(res):
    r = run(res, "Source: `tables/a.csv`. All items, GT masks, T0: the score 7.7 [4.1, 12.1] and a paired difference -2.5 [-6.0, +1.5], magnitude 4.0.")
    assert r["not_found_count"] == 0 and r["triples"]["found"] == 2 and r["numbers_checked"] == 7
    bad = run(res, "Source: `tables/a.csv`. All items, GT masks, T0: a paired difference +2.5 and a wrong 7.8.")
    assert len(bad["not_found"]) == 2          # +2.5 has the wrong sign, 7.8 is not 7.6969 rounded


def test_number_in_another_file_is_not_found(res):
    r = run(res, "Source: `tables/a.csv`. All items, GT masks, T0: the score 1.23.")
    assert r["not_found"] and "1.23" in r["not_found"][0]
    assert run(res, "Source: `tables/a.csv` and `tables/b.csv`. All items, GT masks, T0: the score 1.23.")["not_found_count"] == 0


def test_interval_must_be_one_row_and_one_column_family(res):
    ok = run(res, "Source: `tables/a.csv`. All items, GT masks, T0: LOCO 9.0 [6.0, 15.0] and in-sample 7.7 [4.1, 12.1].")
    assert ok["triples"]["found"] == 2
    mixed = run(res, "Source: `tables/a.csv`. All items, GT masks, T0: LOCO 9.0 [4.1, 12.1] and 7.7 [10.4, 19.5].")
    assert len(mixed["triples"]["not_found"]) == 2      # every number exists, but not as one row's point estimate with its own interval


def test_table_row_is_one_row_of_the_file(res):
    t = "Source: `tables/a.csv`. All items, GT masks, T0, score.\n\n| config | score |\n|---|---|\n| a | 7.7 [4.1, 12.1] |\n| b | 7.7 [10.4, 19.5] |\n"
    r = run(res, t)
    assert r["table_rows"]["checked"] == 2 and r["table_rows"]["found_as_one_row"] == 1 and len(r["table_rows"]["not_found"]) == 1


def test_unit_without_source_and_section_default(res):
    assert run(res, "A paragraph with 7.7 and no file.")["units_without_source"]
    assert run(res, "## S\n\nSources: `tables/a.csv`\n\nAll items, GT masks, T0: the score is 7.7.")["not_found_count"] == 0


def test_setting_names_declared_values_and_references_are_not_results(res):
    r = run(res, "Source: `tables/a.csv`, `docs/decl.md`. All items, GT masks, T0: the setting `stock|hs0.25_ss0` and the grid 0.25 and the tolerance 0.45 points, see section 0.7 and `mk0.25_vf0`.")
    assert r["not_found_count"] == 0 and r["found_as_declared_md"] == 1 and r["numbers_checked"] == 2   # 0.45 is only in the declared md file; 0.7 and the 0.25 glued to letters are not numbers
    r = run(res, "Source: `tables/a.csv`. All items, GT masks, T0: the grid level 0.25.")
    assert r["found_in_setting_name"] == 1


def test_exponent_numbers_and_json(res):
    assert run(res, "Source: `tables/j.json`. All items, GT masks, T0: largest difference 5.7e-14 mL.")["not_found_count"] == 0
    assert run(res, "Source: `tables/j.json`. All items, GT masks, T0: largest difference 6.1e-14 mL.")["not_found_count"] == 1


def test_unresolved_and_ambiguous_names(res):
    root, base = res
    (base / "tables_a").mkdir()
    (base / "tables_a" / "a.csv").write_text("score\n1.0\n")
    r = run(res, "Source: `a.csv`. All items, GT masks, T0: 1.0.")
    assert any("ambiguous" in u for u in r["unresolved_files"])
    r = run(res, "Source: `tables/missing.csv`. All items, GT masks, T0: 1.0.")
    assert any("not found" in u for u in r["unresolved_files"])


def test_wording_and_context_warnings(res):
    weak = run(res, "Source: `tables/a.csv`. The score 7.7 [4.1, 12.1] is better than the other score.")
    assert weak["wording_warnings"] and weak["context_warnings"]
    strong = run(res, "Source: `tables/a.csv`. All items, GT masks, T0: the score is better, -4.0 [-9.0, -1.0] *. It is not better here: -2.5 [-6.0, +1.5].")
    assert not strong["wording_warnings"] and not strong["context_warnings"]


def test_integer_claims(res):
    root, base = res
    claims = [{"id": "rows", "file": "tables/a.csv", "agg": "nrows", "value": 2, "doc": "2 rows"},
              {"id": "fails", "file": "tables/a.csv", "agg": "nrows", "value": 3, "doc": "3 rows"},
              {"id": "nodoc", "file": "tables/j.json", "path": "stock/rows", "value": 64, "doc": "64 rows"},
              {"id": "len", "file": "tables/j.json", "path": "items", "agg": "len", "value": 3, "doc": "3 items"},
              {"id": "cnt", "file": "tables/a.csv", "agg": "count_lt", "col": "d_gate_hi", "lt": 0, "value": 1, "doc": "1 interval below 0"},
              {"id": "gt", "file": "tables/a.csv", "agg": "count_gt", "col": "d_gate_lo", "gt": 0, "value": 0, "doc": "none above 0"}]
    out = N.check_claims(claims, "the file has 2 rows, 3 items, 1 interval below 0 and none above 0", root, base)
    assert out["checked"] == 6 and out["verified"] == 4
    assert {f["id"] for f in out["failed"]} == {"fails", "nodoc"}


def test_loose_mode_pools_every_file(res):
    root, base = res
    r = N.Checker(root, base, [base / "tables"]).check_doc("A paragraph with 9.87 and 7.7 [4.1, 12.1] and no file named.")
    assert r["not_found_count"] == 0 and not r["units_without_source"]
