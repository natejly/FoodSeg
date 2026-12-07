"""Tests of pipeline/tools/writeup_par_kcal.py (the density and calorie part of the writeup kit).

--check passes on the committed docs/writeup/par_calories.md; changing one number in a generated block of a copy makes it fail;
the number check of the prose passes and fails on an invented number; the table files and the chart files exist; the labels and
the private-text rules of the kit hold for the file.  Standard library only (the charts are not drawn here).
"""
import csv
import importlib.util
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "pipeline" / "tools" / "writeup_par_kcal.py"
MD = ROOT / "docs" / "writeup" / "par_calories.md"


@pytest.fixture(scope="module")
def tool():
    spec = importlib.util.spec_from_file_location("writeup_par_kcal", TOOL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def built(tool):
    return tool.build_all()


def test_check_passes_on_the_committed_file(tool):
    assert tool.check(MD, mask_commits=True) == []
    assert tool.main(["--check", "--mask-commits"]) == 0


def test_one_changed_number_in_a_block_fails(tool, tmp_path):
    text = MD.read_text(encoding="utf-8")
    block = tool.extract_blocks(text)["second_mass"]
    assert "9.6 [5.2, 14.1]" in block
    copy = tmp_path / "par_calories.md"
    copy.write_text(text.replace(block, block.replace("9.6 [5.2, 14.1]", "9.7 [5.2, 14.1]", 1)), encoding="utf-8")
    probs = tool.check(copy, mask_commits=True)
    assert any("second_mass" in p for p in probs)
    assert tool.main(["--check", "--mask-commits", "--md", str(copy)]) == 1
    # the changed cell is also not found in any source file at the printed precision
    assert any("9.7 [5.2, 14.1]" in p for p in tool.check_numbers(copy))


def test_a_missing_block_fails(tool, tmp_path):
    text = MD.read_text(encoding="utf-8")
    block = tool.extract_blocks(text)["expectations"]
    copy = tmp_path / "par_calories.md"
    copy.write_text(text.replace(block, ""), encoding="utf-8")
    assert any("expectations" in p for p in tool.check(copy, mask_commits=True))


def test_number_check_of_the_prose(tool, tmp_path):
    assert tool.check_numbers(MD) == []
    text = MD.read_text(encoding="utf-8")
    copy = tmp_path / "par_calories.md"
    copy.write_text(text.replace("## 1. The question", "The invented figure 987.65 is not in any source.\n\n## 1. The question", 1), encoding="utf-8")
    probs = tool.check_numbers(copy)
    assert len(probs) == 1 and "987.65" in probs[0]


def test_table_files_and_charts_exist(tool, built):
    tables, blocks = built
    assert len(tables) >= 20
    for t in tables:
        csv_f = ROOT / "docs" / "writeup" / "tables" / f"par_kcal_{t.name}.csv"
        tex_f = ROOT / "docs" / "writeup" / "tables" / f"par_kcal_{t.name}.tex"
        assert csv_f.is_file() and tex_f.is_file(), t.name
        tex = tex_f.read_text(encoding="utf-8")
        assert "\\toprule" in tex and "\\midrule" in tex and "\\bottomrule" in tex
        with open(csv_f, newline="", encoding="utf-8") as fh:
            rows = list(csv.reader(fh))
        assert rows[0] == t.header and len(rows) == len(t.rows) + 1, t.name
    for name in tool.FIGURES:
        pdf = ROOT / "docs" / "writeup" / "figures" / f"par_kcal_{name}.pdf"
        png = ROOT / "docs" / "writeup" / "figures" / f"par_kcal_{name}.png"
        assert pdf.read_bytes()[:5] == b"%PDF-"
        assert png.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_every_block_has_label_source_and_commit(tool, built):
    _, blocks = built
    for name, b in blocks.items():
        if name == "sources":
            assert b.count("(commit ") >= 20
            continue
        assert "Evidence label: **" in b, name
        assert "Source: `" in b and "(commit " in b, name
        label = re.search(r"Evidence label: \*\*([^*]+)\*\*", b).group(1)
        assert label.split(" (")[0] in ("sealed test", "development", "exploratory", "no accuracy result"), (name, label)


def test_the_md_names_every_block_once_and_ends_with_sources(tool):
    text = MD.read_text(encoding="utf-8")
    names = re.findall(r"<!-- BEGIN GENERATED par:([A-Za-z0-9_]+) -->", text)
    assert len(names) == len(set(names))
    assert "sources" in names
    assert text.rstrip().endswith("<!-- END GENERATED par:sources -->")
    assert "\n## 8. Sources" in text
    for i in range(1, 8):
        assert re.search(rf"(?m)^## {i}\. ", text), i


def test_internal_labels_appear_once_and_no_private_text():
    text = MD.read_text(encoding="utf-8")
    for label in ("[S]", "[F1]", "[F2]", "[C1]", "[E0]", "[E1]", "[R2]", "[R0]", "[CONFIRM-2]"):
        assert text.count(label) <= 1, label
    assert text.count("Q2x") <= 1
    for word in ("planner", "worker", "sub-agent", "Claude", "/home/", "bouchet", "@"):
        assert word not in text, word
    assert not re.search(r"\b\d{1,2}:\d{2}\b", re.sub(r"`[^`]*`", "", text)), "clock time in the text"
    assert "Co-Authored" not in text


def test_the_build_is_deterministic(tool):
    _, a = tool.build_all()
    _, b = tool.build_all()
    assert a == b
