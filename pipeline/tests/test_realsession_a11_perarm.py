"""tools.realsession_a11_perarm: the largest difference of every arm between the local replay and the cluster, on SYNTHETIC comparison rows."""
from __future__ import annotations

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import realsession_a11_perarm as PA  # noqa: E402

ROWS = [{"arm": "S_ext", "cell": "a/kiwi", "diff_ml": "0.0", "rel_diff_pct": "0.0", "identical": "True", "within_tolerance": "True"},
        {"arm": "S_ext", "cell": "a/sweet", "diff_ml": "-5.5e-14", "rel_diff_pct": "-7.0e-14", "identical": "False", "within_tolerance": "True"},
        {"arm": "E2", "cell": "a/kiwi", "diff_ml": "8.1e-07", "rel_diff_pct": "5.9e-07", "identical": "False", "within_tolerance": "True"},
        {"arm": "E2", "cell": "a/sweet", "diff_ml": "0.3", "rel_diff_pct": "0.7", "identical": "False", "within_tolerance": "False"}]


def test_the_rows_are_grouped_by_arm_in_order_with_the_largest_absolute_differences():
    r = {x["arm"]: x for x in PA.per_arm(ROWS)}
    assert list(r) == ["S_ext", "E2"]
    assert r["S_ext"] == {"arm": "S_ext", "comparisons": 2, "exactly_equal": 1, "within_pass_mark": 2, "max_abs_diff_ml": 5.5e-14, "max_abs_rel_diff_pct": 7.0e-14}
    assert r["E2"]["comparisons"] == 2 and r["E2"]["exactly_equal"] == 0 and r["E2"]["within_pass_mark"] == 1 and r["E2"]["max_abs_diff_ml"] == 0.3 and r["E2"]["max_abs_rel_diff_pct"] == 0.7


def test_the_command_writes_the_csv(tmp_path):
    with open(tmp_path / "in.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(ROWS[0].keys()))
        w.writeheader()
        w.writerows(ROWS)
    assert PA.main(["--in", str(tmp_path / "in.csv"), "--out", str(tmp_path / "out.csv")]) == 0
    out = list(csv.DictReader(open(tmp_path / "out.csv")))
    assert [r["arm"] for r in out] == ["S_ext", "E2"] and float(out[1]["max_abs_diff_ml"]) == 0.3
