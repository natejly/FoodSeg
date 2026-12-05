"""tools.s3deasy_numcheck: the section cut, and that the model tool's rules catch a wrong number, a wrong interval, a table row that is not a row of the named file, a missing file and a wrong integer claim (deliberate defects)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import s3deasy_numcheck as NC  # noqa: E402

TABLES = """masks,rung,set,pop,config,kind,median_ip,lo_ip,hi_ip,signed_ip,score,score_lo,score_hi,d_plane,d_plane_lo,d_plane_hi,n_ip
gt,B,all46,all,plane|stock,baseline,7.7,3.1,12.1,0.7,7.7,4.1,12.1,0,0,0,46
gt,B,all46,all,S_hid,candidate,6.2,2.9,10.4,-1.3,6.9,3.8,11.2,-0.8,-3.1,1.9,46
"""

DOC = """# Title

## 2. Earlier section with numbers that are not checked here

The earlier record says 99.9 and 12.3 [1.1, 2.2] with no file.

## 3. DEV result

Sources: `results/s3deasy/score/tables.csv`

S_hid scores 6.9 [3.8, 11.2] against 7.7 [4.1, 12.1] for plane closing on 46 items (`results/s3deasy/score/tables.csv`).

The paired difference is -0.8 [-3.1, 1.9] (`results/s3deasy/score/tables.csv`).

Caption for the table (`results/s3deasy/score/tables.csv`).

| config | score [95 %] |
|---|---|
| plane/stock | 7.7 [4.1, 12.1] |
| S_hid | 6.9 [3.8, 11.2] |
"""


@pytest.fixture()
def tree(tmp_path):
    (tmp_path / "results/s3deasy/score").mkdir(parents=True)
    (tmp_path / "results/s3deasy/score/tables.csv").write_text(TABLES)
    return tmp_path


def run(tree, doc, claims=None, start=r"^## 3\."):
    return NC.check(doc, start, None, tree, tree / "results/s3deasy", claims)


def test_the_cut_excludes_the_earlier_sections():
    sec, first = NC.cut_sections(DOC, r"^## 3\.")
    assert sec.startswith("## 3. DEV result") and "99.9" not in sec and first == DOC[:DOC.index("## 3.")].count("\n") + 1
    sec2, _ = NC.cut_sections(DOC + "\n## 4. Later\n\nx 5.5\n", r"^## 3\.", r"^## 4\.")
    assert "Later" not in sec2
    with pytest.raises(ValueError):
        NC.cut_sections(DOC, r"^## 9\.")


def test_a_correct_section_passes_and_the_earlier_numbers_are_not_checked(tree):
    r = run(tree, DOC)
    assert r["ok"], r
    assert not run(tree, DOC, start=r"^## 2\.")["ok"]                                              # the earlier section does fail the same check (numbers without a file)


@pytest.mark.parametrize("old,new", [
    ("S_hid scores 6.9 [3.8, 11.2]", "S_hid scores 6.8 [3.8, 11.2]"),                              # a point estimate that is not the file's
    ("S_hid scores 6.9 [3.8, 11.2]", "S_hid scores 6.9 [3.9, 11.2]"),                              # an interval end that is not the file's
    ("S_hid scores 6.9 [3.8, 11.2]", "S_hid scores 6.9 [3.8, 12.1]"),                              # the ends of two different rows
    ("-0.8 [-3.1, 1.9]", "+0.8 [-3.1, 1.9]"),                                                      # a sign
    ("| S_hid | 6.9 [3.8, 11.2] |", "| S_hid | 6.9 [3.8, 11.3] |"),                                # a table row that is not a row of the file
    ("(`results/s3deasy/score/tables.csv`).\n\nThe paired", "(`results/s3deasy/score/nothing.csv`).\n\nThe paired"),    # a file that does not exist
])
def test_deliberate_defects_are_caught(tree, old, new):
    assert old in DOC
    assert not run(tree, DOC.replace(old, new))["ok"]


def test_integer_claims(tree):
    good = [{"id": "n", "file": "results/s3deasy/score/tables.csv", "agg": "nrows", "where": {"config": "S_hid"}, "value": 1, "doc": "on 46 items"}]
    assert run(tree, DOC, good)["ok"]
    assert not run(tree, DOC, [{**good[0], "value": 2}])["ok"]                                      # a count that the file does not give
    assert not run(tree, DOC, [{**good[0], "doc": "on 47 items"}])["ok"]                            # a count whose text is not in the section


def test_main_writes_the_result_and_returns_the_status(tree, tmp_path):
    doc = tree / "doc.md"
    doc.write_text(DOC)
    out = tree / "out.json"
    args = ["--doc", str(doc), "--from", r"^## 3\.", "--root", str(tree), "--base", str(tree / "results/s3deasy"), "--out", str(out)]
    assert NC.main(args) == 0 and json.loads(out.read_text())["ok"] is True
    doc.write_text(DOC.replace("6.9 [3.8, 11.2] against", "7.9 [3.8, 11.2] against"))
    assert NC.main(args) == 1 and json.loads(out.read_text())["ok"] is False
