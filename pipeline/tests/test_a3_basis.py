"""pipeline/tools/a3_basis.py: the between-scan spread cited by amendment A3 (track MAIN/a3)."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "pipeline"))

from tools import a3_basis as B  # noqa: E402

FAMM = REPO / "results" / "famm" / "real"
SIZING = REPO / "results" / "realcheck" / "sizing.json"
POWER = REPO / "results" / "realsession" / "power_grid.json"
OUT = REPO / "results" / "realsession" / "a3_basis" / "between_scan_sd.json"
HAVE = (FAMM / "auto" / "runs" / "FROZEN1" / "real" / f"{B.SCANS[0]}.json").exists() and SIZING.exists()


def test_the_formula_on_planted_numbers_and_the_pairing_by_volume_rank():
    r = B.spread([200.0, 100.0], [110.0, 190.0])                     # item order is irrelevant: the items are paired by volume rank
    d1, d2 = 100 * 10 / 105.0, 100 * 10 / 195.0
    assert r["diffs_pct"] == pytest.approx([d1, d2]) and r["sd_pct"] == pytest.approx(math.sqrt((d1 ** 2 / 2 + d2 ** 2 / 2) / 2))
    assert B.spread([5.0, 5.0], [5.0, 5.0])["sd_pct"] == 0.0
    with pytest.raises(ValueError):
        B.spread([1.0, 2.0], [1.0])


@pytest.mark.skipif(not SIZING.exists(), reason="results/realcheck/sizing.json not present")
def test_the_formula_reproduces_the_between_scan_sd_of_the_sizing_file():
    sz = json.loads(SIZING.read_text())
    assert B.sd_from_diffs(sz["between_scan_diff_pct"]) == pytest.approx(sz["between_scan_sd_pct"], abs=1e-9)          # 4.98: the figure the session's sample size was derived from


@pytest.mark.skipif(not HAVE, reason="results/famm/real or results/realcheck/sizing.json not present")
def test_the_two_stage_orders_on_the_committed_real_runs():
    r = B.compute(FAMM, SIZING, POWER if POWER.exists() else None)
    assert r["realcheck"]["sd_pct"] == pytest.approx(4.98, abs=0.01)
    assert r["automatic"]["sd_pct"] == pytest.approx(14.99, abs=0.01) and r["masks-first"]["sd_pct"] == pytest.approx(5.80, abs=0.01)
    assert r["automatic"]["refine"] == {B.SCANS[0]: "refine", B.SCANS[1]: "refused"}                                       # the towel scan: gain 0.268 against the 0.30 of the accept test
    assert r["masks-first"]["refine"] == {B.SCANS[0]: "refine", B.SCANS[1]: "refine"}
    assert r["automatic"]["gain_all"][B.SCANS[1]] == pytest.approx(0.268, abs=0.001)
    assert r["automatic"]["sd_of_three_scan_mean_pct"] == pytest.approx(r["automatic"]["sd_pct"] / math.sqrt(3))
    if POWER.exists():
        assert max(r["power_cells_item_mean_sd_pct"]) < r["automatic"]["sd_of_three_scan_mean_pct"]                        # 8.66 % is outside the largest power cell (7.14 %)
        assert min(r["power_cells_item_mean_sd_pct"]) < r["masks-first"]["sd_of_three_scan_mean_pct"] < max(r["power_cells_item_mean_sd_pct"])


@pytest.mark.skipif(not (HAVE and OUT.exists()), reason="the committed output is not present")
def test_the_committed_output_is_what_the_tool_computes(tmp_path, monkeypatch):
    monkeypatch.chdir(REPO)                                                      # the committed file was written from the repository root with relative paths
    assert B.main(["--famm", "results/famm/real", "--sizing", "results/realcheck/sizing.json", "--power", "results/realsession/power_grid.json", "--out", str(tmp_path)]) == 0
    assert json.loads((tmp_path / "between_scan_sd.json").read_text()) == json.loads(OUT.read_text())
    assert (tmp_path / "between_scan_sd.md").read_text() == OUT.with_suffix(".md").read_text()
