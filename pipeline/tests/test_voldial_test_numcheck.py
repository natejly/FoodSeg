"""Tests of tools.voldial_test_numcheck (the number check of section 5 of docs/VOL_DIAL.md, the TEST scoring of A7): the committed section passes, and every deliberate mutation of a copy of the section is caught.

A mutant changes one thing in section 5 of a copy of the document (a table number, a sign, a label, an item count, a verdict, a gate value, a statement line, a prose decimal or interval, a counted claim, a file name, a marker, a post hoc cell, a verbatim line) and
the check must fail (exit 1) with the change reported.  About 40 s: each run reads the committed CSV / JSON files of results/voldial/test.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
from tools import voldial_test_numcheck as N  # noqa: E402

DOC = ROOT / "docs/VOL_DIAL.md"

# (id, text in section 5, replacement); the first occurrence after the heading of section 5 is replaced
MUTANTS = [
    ("arms_number", "| C1 | BL/w0.75 | 28 / 11 | 10.2 [6.7, 20.3] |", "| C1 | BL/w0.75 | 28 / 11 | 10.3 [6.7, 20.3] |"),
    ("arms_interval_end", "| C1 | BL/w0.75 | 28 / 11 | 10.2 [6.7, 20.3] |", "| C1 | BL/w0.75 | 28 / 11 | 10.2 [6.7, 20.4] |"),
    ("arms_sign", "| +10.2 / +6.1 | 30.5 / 25.0 |", "| -10.2 / +6.1 | 30.5 / 25.0 |"),
    ("arms_count", "| C2 | plane/stock | 28 / 11 |", "| C2 | plane/stock | 28 / 10 |"),
    ("arms_label", "| C3 | BL/w0.5 | 28 / 11 |", "| C3 | BL/w0.75 | 28 / 11 |"),
    ("arms_g1", "| 10.8 / 10.9 | yes | 1 |", "| 10.8 / 10.9 | no | 1 |"),
    ("comparison_sign", "| all items | 28 / 11 | C1 - R0 (primary) | -6.8 [-10.3, +0.1] |", "| all items | 28 / 11 | C1 - R0 (primary) | -6.8 [-10.3, -0.1] |"),
    ("comparison_count", "| 20 mL and above | 24 / 10 | C1 - C2 |", "| 20 mL and above | 24 / 11 | C1 - C2 |"),
    ("comparison_population", "| 20 mL and above | 24 / 10 | C1 - C2 | -1.8 [-3.4, +3.2] |", "| all items | 24 / 10 | C1 - C2 | -1.8 [-3.4, +3.2] |"),
    ("caption_counts_swapped", "GT masks, 20 mL and above: 24 items in 24 scenes and 10 categories", "GT masks, 20 mL and above: 28 items in 28 scenes and 11 categories"),
    ("caption_counts_removed", "DEV scenes added after the freeze, GT masks, rung B, capture T0, all items: 5 items in 5 categories", "DEV scenes added after the freeze, GT masks, rung B, capture T0, all items"),
    ("prose_count_short_form", "on TEST (28 items, 11 categories)", "on TEST (28 items, 12 categories)"),
    ("statement_paragraph_count", "all items (28 items in 28 scenes and 11 categories) and 20 mL and above (24 items in 24 scenes and 10 categories).", "all items (28 items in 28 scenes and 12 categories) and 20 mL and above (24 items in 24 scenes and 10 categories)."),
    ("comparison_star", "-6.7 [-10.3, -0.1]* |", "-6.7 [-10.3, -0.1] |"),
    ("statement_verdict", "C1 - R0 = -6.8 [-10.3, +0.1]: **does not hold: the interval includes 0**", "C1 - R0 = -6.8 [-10.3, +0.1]: **holds: the interval of the score difference excludes 0 on the improving side**"),
    ("statement_number", "signed median +10.2 / +6.1: **not met**", "signed median +10.2 / +6.2: **not met**"),
    ("gates_count", "| cells in the lists (`inputs_check.json`) | 504 | 168 |", "| cells in the lists (`inputs_check.json`) | 505 | 168 |"),
    ("gates_string", "| code commit in every cell | 387daffa | 387daffa |", "| code commit in every cell | 387daffa | 387daffb |"),
    ("devtest_interval", "| T0 | C1 | in-sample | 46 / 21 | 7.0 [4.9, 14.8] |", "| T0 | C1 | in-sample | 46 / 21 | 7.0 [4.9, 14.9] |"),
    ("posthoc_category", "| avocado | 3 | 4.2 / 6.7 |", "| avocado | 3 | 4.3 / 6.7 |"),
    ("posthoc_object", "metafood3d_Bell Pepper_new_bell_pepper_5", "metafood3d_Bell Pepper_new_bell_pepper_6"),
    ("real_cells_verbatim", "| C1 | BL/w0.75 | +6.3 | -0.7 | -9.6 | -8.7 |", "| C1 | BL/w0.75 | +6.3 | -0.7 | -9.7 | -8.7 |"),
    ("prose_decimal", "the upper end is +0.066", "the upper end is +0.067"),
    ("prose_interval", "-6.7 [-10.3, -0.1]; the upper end is -0.146", "-6.7 [-10.3, -0.2]; the upper end is -0.146"),
    ("prose_lone_signed_number", "+0.7 [-2.8, +8.0] and -0.1 [-3.0, +3.4] on DEV", "+0.7 [-2.8, +8.0] and -0.2 [-3.0, +3.4] on DEV"),
    ("prose_triple_in_list", "that of R0 is 17.1 [8.9, 30.1] and 16.1", "that of R0 is 17.1 [8.9, 30.2] and 16.1"),
    ("claim_count", "4 of 48 intervals exclude 0 for iphone_v2", "5 of 48 intervals exclude 0 for iphone_v2"),
    ("export_check_claim", "1144 values, largest absolute difference 2.1e-14", "1145 values, largest absolute difference 2.1e-14"),
    ("devtest_basis", "| T0 | C1 | in-sample |", "| T0 | C1 | fixed |"),
    ("loco_figure", "8.5 [5.1, 14.8] and its in-sample value", "8.5 [5.1, 14.9] and its in-sample value"),
    ("mesh_exposure_count", "26 of those were used as an item", "25 of those were used as an item"),
    ("small_items", "(s998013, s998014) and both shrimp items (s998062, s998063)", "(s998013, s998015) and both shrimp items (s998062, s998063)"),
    ("sam_unscored_count", "The other 35 are chain detections", "The other 36 are chain detections"),
    ("signed_interval_claim", "those of R0 in four of the eight", "those of R0 in three of the eight"),
    ("g3_claim", "by more than 2 points of APE", "by more than 3 points of APE"),
    ("ip_rows_claim", "C2 - R0 with GT masks (all items), all at rung B", "C2 - R0 with GT masks (20 mL and above), all at rung B"),
    ("added_dev_categories_claim", "already had two DEV scenes each", "already had three DEV scenes each"),
    ("identity_scope_claim", "compares 28 of its tables with committed round tables (12 required, 16 informative)", "compares 52 of its tables with committed round tables (12 required, 16 informative)"),
    ("claim_text_changed", "all 168 GT-mask cells", "all 167 GT-mask cells"),
    ("unresolved_file", "`results/voldial/test/gates_before_scoring.json`, `results/voldial/test/report.md`.", "`results/voldial/test/gates_before_scoring2.json`, `results/voldial/test/report.md`."),
    ("marker_removed", "<MARKER>", ""),
]


def section_start(text: str) -> int:
    return text.index("\n## 5. ") + 1


def mutate(text: str, old: str, new: str) -> str:
    i = section_start(text)
    if old == "<MARKER>":
        m = re.search(r"<!-- numcheck arms [^\n]*-->\n", text[i:])
        assert m, "no arms marker"
        j = i + m.start()
        return text[:j] + text[j + len(m.group(0)):]
    j = text.find(old, i)
    assert j >= 0, f"mutation target not found in section 5: {old[:60]}"
    return text[:j] + new + text[j + len(old):]


def run(text: str, tmp_path: Path):
    p, out = tmp_path / "doc.md", tmp_path / "out.json"
    p.write_text(text)
    with pytest.raises(SystemExit) as e:
        N.main(["--doc", str(p), "--root", str(ROOT), "--base", str(ROOT / "results/voldial/test"), "--out", str(out)])
    return e.value.code, json.loads(out.read_text())


def test_committed_section_passes(tmp_path):
    code, res = run(DOC.read_text(), tmp_path)
    assert code == 0 and res["ok"], res["summary"]
    s = res["summary"]
    assert s["marked_blocks"] == 25 and s["table_errors"] == 0 and s["unmarked_table_lines"] == 0
    assert s["prose_not_found"] == 0 and s["claims_failed"] == 0 and s["claims_verified"] == s["claims_checked"] >= 30
    assert res["prose"]["allowed"] == [] and res["declared_values_masked"] == {"target of 0.1": 3}


@pytest.mark.parametrize("mid,old,new", MUTANTS, ids=[m[0] for m in MUTANTS])
def test_mutant_is_caught(mid, old, new, tmp_path):
    code, res = run(mutate(DOC.read_text(), old, new), tmp_path)
    assert code == 1 and not res["ok"], f"mutant {mid} survived: {res['summary']}"
