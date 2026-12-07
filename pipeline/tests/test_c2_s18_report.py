"""Tests of pipeline/eval/c2_s18_report.py, the generator of the generated blocks of docs/S18_REHEARSAL.md: the number formatters and `splice` on made-up values; and, on the committed rehearsal results,
(a) the generator names exactly the blocks of the committed document and reproduces each of them character for character, (b) a number changed in a result file reaches the document through the
generator, in its own block and in no other block (so that every number of the document is a number of those files)."""
import re
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
from eval import c2_s18_report as R  # noqa: E402

DOC = ROOT / "docs" / "S18_REHEARSAL.md"
have = pytest.mark.skipif(not (DOC.exists() and (ROOT / "results/s18/fit/val/readout_items.csv").exists()), reason="the committed rehearsal results are not in this checkout")


def block_of(text, name):
    m = re.search(rf"<!--\s*block:\s*{name}\s*-->\n(.*?)\n<!--\s*end:\s*{name}\s*-->", text, re.S)
    assert m, name
    return m.group(1)


def test_number_formatters():
    assert R.f1(1.26) == "1.3" and R.f1(-0.04, True) == "-0.0" and R.f1(3.0, True) == "+3.0" and R.f1(None) == "-" and R.f1(float("nan")) == "-" and R.f1(np.inf) == "-"
    r = {"point": 1.26, "lo": -0.5, "hi": 3.04}
    assert R.pcell(r) == "1.3 [-0.5, 3.0]" and R.pcell(r, True) == "+1.3 [-0.5, +3.0]" and R.pcell(None) == "-"
    assert R.pdiff({"point": -2.04, "lo": -4.0, "hi": 0.01, "p": 0.0456}) == "-2.0 [-4.0, +0.0], p = 0.046"
    assert R.pdiff({"point": -2.04, "lo": -4.0, "hi": 0.01, "p": None}) == "-2.0 [-4.0, +0.0]"
    assert R.pdiff({"point": 1.0, "lo": 0.0, "hi": 2.0, "p": float("nan")}) == "+1.0 [+0.0, +2.0]" and R.pdiff(None) == "-"
    assert R.md(["a", "b|c"], [["1", "x|y"]]) == "| a | b\\|c |\n|---|---|\n| 1 | x\\|y |"


def test_splice_replaces_exactly_one_named_block_and_is_idempotent():
    t = "pre\n<!-- block: x -->\nold\n<!-- end: x -->\nmid\n<!-- block: y -->\nkeep\n<!-- end: y -->\npost"
    n = R.splice(t, "x", "new\nlines")
    assert n == "pre\n<!-- block: x -->\nnew\nlines\n<!-- end: x -->\nmid\n<!-- block: y -->\nkeep\n<!-- end: y -->\npost"
    assert R.splice(n, "x", "new\nlines") == n
    with pytest.raises(SystemExit):
        R.splice(t, "z", "q")                                         # no such block
    with pytest.raises(SystemExit):
        R.splice(t + "\n" + t, "x", "q")                              # two blocks of one name


EXPECT = Path("/home/nate/data/foodseg_par/coord/s18_dev_expectations.md")


@have
def test_the_generator_names_the_blocks_of_the_document_and_reproduces_each_of_them_character_for_character():
    blocks, checks = R.all_blocks(None)
    text = DOC.read_text(encoding="utf-8")
    doc_blocks = set(re.findall(r"<!--\s*block:\s*(\w+)\s*-->", text))
    assert doc_blocks - set(blocks) == {"expectations"} and set(blocks) <= doc_blocks      # the block of the expectations is written only when the expectations file is given
    different = [name for name, body in blocks.items() if block_of(text, name) != body]
    assert different == [], different


@have
@pytest.mark.skipif(not EXPECT.exists(), reason="the expectations file of the parallel session is not on this machine")
def test_with_the_expectations_file_the_generator_reproduces_the_expectations_block_too():
    blocks, checks = R.all_blocks(EXPECT)
    text = DOC.read_text(encoding="utf-8")
    assert set(re.findall(r"<!--\s*block:\s*(\w+)\s*-->", text)) == set(blocks)
    assert block_of(text, "expectations") == blocks["expectations"]


@have
def test_a_number_of_a_result_file_reaches_the_document_through_the_generator_in_its_own_block_only(tmp_path, monkeypatch):
    res = tmp_path / "s18"
    shutil.copytree(ROOT / "results" / "s18", res)
    f = res / "fit" / "val" / "readout_items.csv"
    df = pd.read_csv(f)
    df.loc[df["what"] == "line", "point"] = 123.4
    df.to_csv(f, index=False)
    monkeypatch.setattr(R, "RES", res)
    blocks, _ = R.all_blocks(None)
    text = DOC.read_text(encoding="utf-8")
    assert "123.4" in blocks["ro_fit_val"] and "123.4" not in text
    changed = [name for name, body in blocks.items() if body != block_of(text, name)]
    assert "ro_fit_val" in changed and set(changed) <= {"ro_fit_val", "expectations"}, changed
