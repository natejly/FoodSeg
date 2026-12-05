"""tools.s3deasy_real_table on the committed real-cell files: the order of the four item-scans, the geometric rows equal the volume-dial track's printed table, the S rows equal the S3D real-cell table, the written csv / md agree."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import s3deasy_real_table as RT  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
S3D = REPO / "results/s3deasy/real/real_cells.json"
GEO = REPO / "results/voldial/test/real_cells_arms.json"


@pytest.fixture(scope="module")
def rows():
    return RT.build(json.loads(S3D.read_text()), json.loads(GEO.read_text()))


def test_rows_and_order(rows):
    assert [r["arm"] for r in rows] == ["R0", "C2", "C1", "S_raw", "S_ext", "S_fuse", "f", "S_mid"]
    assert all(len(r["signed"]) == 4 for r in rows)
    r0 = rows[0]
    geo = json.loads(GEO.read_text())
    assert r0["signed"] == geo["arms"]["R0"]["signed_pct"] and r0["worst_abs"] == pytest.approx(geo["arms"]["R0"]["worst_ape_pct"], abs=1e-9)


def test_s_rows_are_the_s3d_table_in_the_geometric_order(rows):
    d = json.loads(S3D.read_text())["datasets"]["more"]
    mid = next(r for r in rows if r["arm"] == "S_mid")
    want = [d["S_mid/20261017_212836_scan/kiwi"], d["S_mid/20261017_212836_scan/sweet potato"], d["S_mid/20261017_213105_scan/sweet potato"], d["S_mid/20261017_213105_scan/kiwi"]]
    assert mid["signed"] == [w["signed_pct"] for w in want]
    assert mid["mean_abs"] == pytest.approx(sum(abs(w["signed_pct"]) for w in want) / 4)


def test_written_csv_and_md_agree(rows, tmp_path):
    RT.write(rows, tmp_path / "t")
    csv_rows = list(csv.DictReader(open(tmp_path / "t.csv")))
    md = (tmp_path / "t.md").read_text().splitlines()
    assert [r["arm"] for r in csv_rows] == [r["arm"] for r in rows] and "scan A is the plate scan" in md[0] and "scan B the paper-towel scan" in md[0] and "not a measured volume" in md[0]
    body = [ln for ln in md if ln.startswith("| ") and not ln.startswith("| arm") and not ln.startswith("| S_hid")]
    assert len(body) == 8
    for ln, r in zip(body, csv_rows):
        cells = [c.strip() for c in ln.strip("|").split("|")]
        assert cells[0] == r["arm"] and [float(c) for c in cells[2:6]] == [round(float(r[k]), 1) for k in RT.COLS]
        assert float(cells[6]) == round(float(r["mean_abs"]), 1) and float(cells[7]) == round(float(r["worst_abs"]), 1)
    assert md[-1].startswith("| S_hid |") and md[-1].count("not available") == 6
