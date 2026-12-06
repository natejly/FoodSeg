"""tools.realsession_a11_armtable: the arm values of rehearsal (ii) next to those of rehearsal (i), on SYNTHETIC rows (the two sources spell the food 'sweet potato' and 'sweet_potato')."""
from __future__ import annotations

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import realsession_a11_armtable as AT  # noqa: E402


def _csv(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def _make(tmp: Path):
    ii = []
    for scan, plate_line in (("20261017_212836_scan", False), ("20261017_213105_scan", True)):
        for food, base in (("kiwi", 90.0), ("sweet potato", 250.0)):
            r = {"scan_folder": scan, "food_name": food}
            for i, (_, key, _) in enumerate(AT.ARMS):
                r[f"{key}_ml"] = base + i
                r[f"{key}_s_ml"] = (base + i + 0.5) if plate_line else ""
            ii.append(r)
    _csv(tmp / "ii.csv", ii)
    i_rows = [{"arm_of_A11": "S_ext", "cell": "20261017_212836_scan/kiwi", "a11_ml": "11.5"}, {"arm_of_A11": "S_ext", "cell": "20261017_212836_scan/sweet_potato", "a11_ml": "22.5"},
              {"arm_of_A11": "E1 (plane closing of the auto run)", "cell": "20261017_212836_scan/sweet potato", "a11_ml": "33.5"}, {"arm_of_A11": "S_raw (diagnostic)", "cell": "20261017_212836_scan/kiwi", "a11_ml": "99.0"}]
    _csv(tmp / "i.csv", i_rows)
    return tmp / "ii.csv", tmp / "i.csv"


def test_the_i_column_joins_both_spellings_and_only_the_arms_rehearsal_i_makes(tmp_path):
    ii, i = _make(tmp_path)
    cols, rows = AT.build(ii, i)
    by = {r["arm"]: r for r in rows}
    assert cols[:4] == ["212836_kiwi_ii", "212836_kiwi_i", "212836_sweet_potato_ii", "212836_sweet_potato_i"] and len(cols) == 8
    assert float(by["S_ext"]["212836_kiwi_i"]) == 11.5 and float(by["S_ext"]["212836_sweet_potato_i"]) == 22.5                      # 'sweet_potato' and 'sweet potato' are the same food
    assert float(by["E1"]["212836_sweet_potato_i"]) == 33.5 and by["E2"]["212836_kiwi_i"] == "" and by["T1"]["213105_kiwi_i"] == ""      # arms rehearsal (i) does not make stay empty; the diagnostic S_raw is not an arm of the table
    assert float(by["S_ext"]["212836_kiwi_ii"]) == 90.0 + 10 and "S_raw" not in by


def test_the_s_arms_have_rows_only_where_the_plate_has_a_value_and_no_i_value(tmp_path):
    ii, i = _make(tmp_path)
    cols, rows = AT.build(ii, i)
    s = [r for r in rows if r["arm"].endswith("s") and r["arm"][:-1] in [a[0] for a in AT.ARMS]]
    assert len(rows) == 30 and len(s) == 15
    assert all(r["212836_kiwi_ii"] == "" and r["213105_kiwi_ii"] != "" and r["213105_kiwi_i"] == "" for r in s)
    assert float(next(r for r in s if r["arm"] == "E1s")["213105_kiwi_ii"]) == 90.5


def test_the_files_are_written(tmp_path):
    ii, i = _make(tmp_path)
    assert AT.main(["--ii", str(ii), "--i", str(i), "--out", str(tmp_path / "o")]) == 0
    assert len(list(csv.DictReader(open(tmp_path / "o/arm_values.csv")))) == 30 and "| E1 | 90.0 |" in (tmp_path / "o/ARM_VALUES.md").read_text()
