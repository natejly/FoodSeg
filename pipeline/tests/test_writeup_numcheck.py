"""Tests of tools.writeup_numcheck: a document whose numbers are in the files it names passes; deliberate defects (a changed number, a block with
numbers and no named file, an ambiguous or untracked file name, a wrong date) are caught, so that a pass means something."""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from tools import writeup_numcheck as N


@pytest.fixture()
def repo(tmp_path):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / "docs").mkdir()
    (tmp_path / "pipeline" / "foodscan").mkdir(parents=True)
    (tmp_path / "pipeline" / "eval").mkdir()
    (tmp_path / "pipeline" / "foodscan" / "volume.py").write_text("CARVE_MARGIN_K = 1.0\nCARVE_MARGIN_FLOOR = 0.001\nCARVE_VOTE_FRAC = 0.05\nsigma_range = (0.0003, 0.012)\n")
    (tmp_path / "pipeline" / "eval" / "volume.py").write_text("X = 7\n")           # a second volume.py: the bare name is ambiguous
    (tmp_path / "docs" / "RESULT.md").write_text("The median was 12.734 percent on 285 plates, sealed on 2026-12-04.\n")
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
    return tmp_path


def run(repo: Path, body: str, **kw) -> dict:
    doc = repo / "DOC.md"
    doc.write_text(body)
    return N.check(doc, repo, **kw)


def test_numbers_in_named_files_pass(repo):
    r = run(repo, "# Title\n\n## 1. Carving\n\nSources: `pipeline/foodscan/volume.py`.\n\nThe margin is `max(0.001, 1.0 x sigma_hat)`, the vote fraction 0.05, the gate limit 0.012.\n")
    assert r["numbers_checked"] >= 3 and not r["not_found"] and not r["blocks_with_numbers_and_no_source"] and not r["source_problems"]


def test_a_changed_number_is_caught(repo):
    r = run(repo, "## 1. Carving\n\nSources: `pipeline/foodscan/volume.py`.\n\nThe vote fraction is 0.06.\n")
    assert [x["number"] for x in r["not_found"]] == ["0.06"]


def test_a_block_with_numbers_and_no_source_is_caught(repo):
    r = run(repo, "## 1. Carving\n\nThe vote fraction is 0.05.\n")
    assert r["blocks_with_numbers_and_no_source"] and r["numbers_checked"] == 0


def test_sources_of_the_parent_section_apply_to_the_child(repo):
    r = run(repo, "## 1. Carving\n\nSources: `pipeline/foodscan/volume.py`.\n\n### 1.1 Margin\n\nThe floor is 0.001.\n\n## 2. Other\n\nThe floor is 0.001.\n")
    assert len(r["blocks_with_numbers_and_no_source"]) == 1 and r["not_found"] == []      # the second section does not inherit the first one's source


def test_the_block_names_its_own_source(repo):
    r = run(repo, "## 1. Results\n\nThe median is 12.7 percent (`docs/RESULT.md`), 285 plates, date 2026-12-04.\n")
    assert not r["not_found"] and r["found_by_rounding"] == 1


def test_a_wrong_date_and_a_wrong_count_are_caught(repo):
    r = run(repo, "## 1. Results\n\n| a | b |\n|---|---|\n| median 12.7 (`docs/RESULT.md`) | 286 plates, 2026-12-05 |\n")
    assert sorted(x["number"] for x in r["not_found"]) == ["2026-12-05", "286"]


def test_unit_scale_is_reported_not_hidden(repo):
    r = run(repo, "## 1. Carving\n\nSources: `pipeline/foodscan/volume.py`.\n\nThe gate limit is 12 mm.\n")
    assert r["found_by_unit_scale"] == 1 and not r["not_found"]


def test_ambiguous_and_untracked_file_names_are_errors(repo):
    r = run(repo, "## 1. A\n\nSources: `volume.py`, `nowhere.py`.\n\nValue 0.05.\n")
    kinds = " ".join(x["detail"] for x in r["source_problems"])
    assert "ambiguous" in kinds and "not tracked" in kinds


def test_generated_blocks_are_skipped_and_code_can_be_skipped(repo):
    body = "## 1. A\n\nSources: `pipeline/foodscan/volume.py`.\n\n<!-- block: t -->\n| 999.99 |\n<!-- end: t -->\n\nThe margin in `pipeline/foodscan/volume.py`:\n\n```\nx = 77.7\n```\n"
    assert not run(repo, body, skip_code=True)["not_found"]
    assert [x["number"] for x in run(repo, body)["not_found"]] == ["77.7"]


def test_a_fenced_block_is_checked_against_the_paragraph_above_only(repo):
    ok = "## 1. A\n\nSources: `docs/RESULT.md`.\n\nThe constants of `pipeline/foodscan/volume.py`:\n\n```\nm = max(0.001, 1.0 * s)\nvote = 0.05\n```\n"
    assert not run(repo, ok)["not_found"]
    bad = "## 1. A\n\nSources: `pipeline/foodscan/volume.py`.\n\nThe constants of the results:\n\n```\nvote = 0.05\n```\n"
    r = run(repo, bad)
    assert r["blocks_with_numbers_and_no_source"] or r["not_found"]            # the section's sources do not cover a fenced block
    worse = "## 1. A\n\nThe constants of `docs/RESULT.md`:\n\n```\nvote = 0.05\n```\n"
    assert [x["number"] for x in run(repo, worse)["not_found"]] == ["0.05"]


def test_identifiers_and_single_digits_are_not_numbers(repo):
    r = run(repo, "## 1. A\n\nSources: `pipeline/foodscan/volume.py`.\n\nThe arm C1 on s996000 uses R0 and M10 with 5 views and 3D data, 20mL.\n")
    assert r["numbers_checked"] == 0 and not r["not_found"]


def test_allow_list(repo):
    r = run(repo, "## 1. A\n\nSources: `pipeline/foodscan/volume.py`.\n\nValue 0.77.\n", allow=["0.77"])
    assert not r["not_found"]


def test_an_integer_equals_the_same_value_written_with_a_decimal_point(repo):
    (repo / "pipeline" / "foodscan" / "gate.py").write_text("max_gap_deg = 210.0\n")
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    r = run(repo, "## 1. A\n\nThe azimuth gap of at most 210 degrees (`pipeline/foodscan/gate.py`) and 211 degrees.\n")
    assert [x["number"] for x in r["not_found"]] == ["211"] and r["found_as_written"] == 1


def test_comma_separated_values_of_a_csv_are_separate_numbers(repo):
    (repo / "docs" / "power.csv").write_text("run,mutations,caught\nall,240,126\n")
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    r = run(repo, "## 1. A\n\nThe check caught 126 of 240 (`docs/power.csv`) and 285 plates in `docs/RESULT.md`.\n")
    assert r["not_found"] == [] and r["unanchored"] == []
