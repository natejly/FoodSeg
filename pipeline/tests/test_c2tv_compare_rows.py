"""pipeline/tools/c2tv_compare_rows.py: the cell-by-cell comparison of two files of replay rows (synthetic files)."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import c2tv_compare_rows as K  # noqa: E402

COLS = ["root_tag", "scene", "chain_item_id", "v_stock", "v_plane", "identity_pass", "code_commit", "seconds"]


def write(path, rows, cols=COLS):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def base():
    return [dict(zip(COLS, ["val", "s1", "0", "10.5", "9.5", "True", "aaaa1111", "140.2"])), dict(zip(COLS, ["val", "s1", "1", "4.0", "", "True", "aaaa1111", "140.2"])),
            dict(zip(COLS, ["val", "s2", "0", "7.25", "7.25", "False", "aaaa1111", "99.9"]))]


def test_identical_files_and_the_ignored_columns(tmp_path, capsys):
    a, b = tmp_path / "a.csv", tmp_path / "b.csv"
    rows = base()
    write(a, rows)
    other = [dict(r, root_tag="main", code_commit="bbbb2222", seconds="1.0") for r in rows]                  # only the columns that differ by design
    write(b, other)
    assert K.main([str(a), str(b)]) == 0
    res = K.compare(a, b)
    assert res["identical"] and res["cells_compared"] == 24 and res["ignored_differences"] == 9 and res["differences"] == [] and res["max_rel_diff"] == 0.0
    assert K.main([str(a), str(b), "--ignore", ""]) == 1                                                      # nothing ignored: they differ
    assert "differing 9" in capsys.readouterr().out


def test_every_differing_cell_is_reported_with_its_relative_difference(tmp_path, capsys):
    a, b = tmp_path / "a.csv", tmp_path / "b.csv"
    rows = base()
    write(a, rows)
    other = [dict(r) for r in rows]
    other[0]["v_stock"] = "10.55"                                                                             # a number
    other[1]["v_plane"] = "3.0"                                                                               # empty vs a number: a difference without a relative value
    other[2]["identity_pass"] = "True"                                                                        # text
    write(b, other)
    assert K.main([str(a), str(b), "--out", str(tmp_path / "o.json")]) == 1
    out = capsys.readouterr().out
    assert "DIFF s1 item 0 column v_stock: '10.5' vs '10.55' (relative 0.00474)" in out and "DIFF s1 item 1 column v_plane: '' vs '3.0'" in out and "DIFF s2 item 0 column identity_pass: 'False' vs 'True'" in out
    res = json.loads((tmp_path / "o.json").read_text())
    assert len(res["differences"]) == 3 and res["by_column"] == {"v_stock": 1, "v_plane": 1, "identity_pass": 1} and res["max_rel_diff_cell"] == ["s1", "0", "v_stock"]
    assert res["max_rel_diff"] == pytest.approx(0.05 / 10.55) and not res["identical"]


def test_missing_rows_a_header_mismatch_and_a_repeated_key_are_not_identical(tmp_path, capsys):
    a, b = tmp_path / "a.csv", tmp_path / "b.csv"
    rows = base()
    write(a, rows)
    write(b, rows[:2])
    assert K.main([str(a), str(b)]) == 1 and "ONLY IN A ('s2', '0')" in capsys.readouterr().out
    write(b, rows[:2] + [dict(rows[0], scene="s9")])
    res = K.compare(a, b)
    assert res["only_in_a"] == [("s2", "0")] and res["only_in_b"] == [("s9", "0")] and not res["identical"]
    write(b, rows, cols=COLS[:-1])
    res = K.compare(a, b)
    assert not res["header_equal"] and not res["identical"] and res["cells_compared"] == 21
    write(b, rows + [rows[0]])
    with pytest.raises(ValueError, match="listed twice"):
        K.compare(a, b)
