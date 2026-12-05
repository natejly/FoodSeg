"""eval.mfa_doc: the doc tables are only laid out from files; the check recomputes the scorer's point values (track MAIN/mf3d-arms).  Fixture: the committed validation-run rows trimmed to a few scenes."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import frozen_score as FS  # noqa: E402
from eval import mfa_doc as D  # noqa: E402

VAL = Path(__file__).resolve().parents[2] / "results" / "frozen" / "val"


def _src(tmp: Path, n: int = 8) -> Path:
    keep = set(sorted({r["scene"] for r in FS.read_csv(VAL / "rows_items.csv")})[:n])
    for name in ("rows_items.csv", "rows_scenes.csv"):
        with open(VAL / name, newline="") as f:
            rd = csv.DictReader(f)
            rows = [r for r in rd if r["scene"] in keep]
            hdr = rd.fieldnames
        with open(tmp / name, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=hdr)
            w.writeheader()
            w.writerows(rows)
    S = FS.stats_from_rows(FS.read_csv(tmp / "rows_items.csv"), FS.read_csv(tmp / "rows_scenes.csv"), 30)
    (tmp / "summary.json").write_text(json.dumps(S, default=float))
    return tmp


@pytest.mark.skipif(not (VAL / "rows_items.csv").exists(), reason="validation rows not present")
def test_check_agrees_with_the_scorer_and_catches_a_changed_value(tmp_path):
    src = _src(tmp_path)
    res = D.check(src)
    assert res["ok"] and res["point_values_compared"] >= 10, res["mismatches"][:3]
    S = json.loads((src / "summary.json").read_text())
    S["absolute"]["BASE"]["median_ape"][0] += 1.0
    (src / "summary.json").write_text(json.dumps(S))
    res = D.check(src)
    assert not res["ok"] and any("median_ape" in m for m in res["mismatches"])


def test_cat_table_layout_and_blank_cells():
    rows = [{"category": "apple", "arm": "BASE", "n_scenes": 3, "k": "12.34", "n": "2"}, {"category": "apple", "arm": "CAP", "n_scenes": 3, "k": "12.34", "n": "2"},
            {"category": "lime", "arm": "BASE", "n_scenes": 1, "k": "12.34", "n": "2"}, {"category": "lime", "arm": "CAP", "n_scenes": 1, "k": "", "n": "0"}]
    md = D.cat_table(rows, ("BASE", "CAP"), "k", "T", 1, "n")
    assert "| apple (3) | 12.3 (2) | 12.3 (2) |" in md and "| lime (1) | 12.3 (2) |  |" in md


def test_kcal_population_counts_plates_and_categories(tmp_path):
    p = tmp_path / "k.csv"
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["label", "arm", "scene", "kcal_pop"])
        w.writeheader()
        for s, c, k in (("s1", "a", 1), ("s2", "a", 1), ("s3", "b", 0), ("s4", "c", 1)):
            w.writerow({"label": "auto", "arm": "BASE", "scene": c, "kcal_pop": k})
            w.writerow({"label": "auto", "arm": "CAP", "scene": c, "kcal_pop": k})
    assert D.kcal_population(p) == (3, 2)
