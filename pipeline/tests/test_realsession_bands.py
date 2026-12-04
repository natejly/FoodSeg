"""pipeline/eval/realsession_bands.py: primary +-5 % and secondary +-3 % claim bands (amendment A1 of docs/REAL_SESSION_PREREG.md)."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from eval import realsession_bands as B  # noqa: E402
from eval import realsession_score as S  # noqa: E402
from eval import realsession_sheet as R  # noqa: E402
from test_realsession_score import _write, score, synthetic_session  # noqa: E402

REPO = Path(__file__).resolve().parents[2]


def test_registered_bands():
    assert B.PRIMARY_BAND_PCT == 5.0 and B.SECONDARY_BAND_PCT == 3.0


def test_band_verdict_rule_per_band():
    def p1(lo, hi, gate="PASS"):
        return {"ci": {"lo": lo, "hi": hi}, "procedure_gate": gate}
    # inside +-3: confirmed for both bands
    assert B.band_verdict(p1(-1.0, 2.0), 5.0).startswith("CONFIRMED") and B.band_verdict(p1(-1.0, 2.0), 3.0).startswith("CONFIRMED")
    # inside +-5 but crossing +3: primary confirmed, secondary not decided
    assert B.band_verdict(p1(0.5, 4.0), 5.0).startswith("CONFIRMED") and B.band_verdict(p1(0.5, 4.0), 3.0).startswith("NOT DECIDED")
    # wholly above +3 but inside +5: primary confirmed, secondary refuted
    assert B.band_verdict(p1(3.5, 4.5), 5.0).startswith("CONFIRMED") and B.band_verdict(p1(3.5, 4.5), 3.0).startswith("REFUTED")
    # crossing +5: primary not decided; wholly above +5: refuted for both
    assert B.band_verdict(p1(2.0, 6.0), 5.0).startswith("NOT DECIDED")
    assert B.band_verdict(p1(5.5, 8.0), 5.0).startswith("REFUTED") and B.band_verdict(p1(5.5, 8.0), 3.0).startswith("REFUTED")
    assert B.band_verdict(p1(None, None), 5.0).startswith("NOT ESTIMABLE")
    # a failed procedure gate turns a confirmation into NOT CONFIRMABLE, a refutation stands
    assert B.band_verdict(p1(-1.0, 2.0, "FAIL"), 5.0).startswith("NOT CONFIRMABLE")
    assert B.band_verdict(p1(5.5, 8.0, "FAIL"), 5.0).startswith("REFUTED")


def test_apply_bands_rejects_inverted_or_equal_bands():
    T = {"P1": {"ci": {"lo": 0.0, "hi": 1.0}, "procedure_gate": "PASS"}}
    for p, s in ((3.0, 5.0), (5.0, 5.0), (5.0, 0.0)):
        with pytest.raises(ValueError):
            B.apply_bands(T, p, s)


@pytest.mark.parametrize("g_err", [1.0, 4.0, 6.0, -4.0])
def test_apply_bands_agrees_with_the_unchanged_scorer_at_its_own_margin(tmp_path, g_err):
    ip, sp, rp = synthetic_session(tmp_path, g_err=g_err)
    session, rows, T = score(ip, sp, rp, tmp_path)
    own_margin, own_verdict = T["P1"]["margin_pct"], T["P1"]["verdict"]       # what realsession_score itself decided
    B.apply_bands(T)
    assert B.band_verdict(T["P1"], own_margin) == own_verdict                  # same rule, same text, same gate handling
    assert T["P1"]["margin_pct"] == 5.0 and T["P1"]["verdict"] == T["P1"]["bands"][0]["verdict"]
    assert [b["role"] for b in T["P1"]["bands"]] == ["PRIMARY", "SECONDARY"]
    assert T["P1"]["ci"]["lo"] is not None                                    # the interval itself is untouched
    v5, v3 = T["P1"]["verdict"], T["P1"]["verdict_secondary"]
    if g_err == 1.0:
        assert v5.startswith("CONFIRMED") and v3.startswith("CONFIRMED")
    if g_err in (4.0, -4.0):
        assert v5.startswith("CONFIRMED") and v3.startswith("REFUTED")
    if g_err == 6.0:
        assert v5.startswith("REFUTED") and v3.startswith("REFUTED")


def test_gate_failure_blocks_confirmation_in_both_bands(tmp_path):
    ip, sp, rp = synthetic_session(tmp_path, g_err=0.0)
    items = list(csv.DictReader(ip.open()))
    g = round(180 * R.water_density_g_ml(20.0), 4)
    items.append(dict(plate_id="C01", item_id="C01a", kind="calibration", food_name="ball", shape_class="round", bagged="no", mass_before_g=150, mass_after_g=150,
                      disp_1_g=g, disp_2_g=g, disp_3_g=g, holder_blank_g=0, water_temp_c=20.0, known_volume_ml=200.0))     # 10 % off geometry
    _write(ip, R.ITEM_COLUMNS, items)
    session, rows, T = score(ip, sp, rp, tmp_path)
    B.apply_bands(T)
    assert T["P1"]["procedure_gate"] == "FAIL"
    assert T["P1"]["verdict"].startswith("NOT CONFIRMABLE") and T["P1"]["verdict_secondary"].startswith("NOT CONFIRMABLE")


def test_cli_prints_both_bands_and_leaves_the_scorer_untouched(tmp_path):
    ip, sp, rp = synthetic_session(tmp_path, g_err=4.0)
    out = tmp_path / "out"
    before = S.PRIMARY_MARGIN_PCT
    rc = B.main(["score", "--items", str(ip), "--scans", str(sp), "--results", str(rp), "--out", str(out), "--boot", "200"])
    assert rc == 0 and S.PRIMARY_MARGIN_PCT == before                          # the module-level margin is restored
    T = json.loads((out / "tables.json").read_text())
    md = (out / "tables.md").read_text()
    assert T["P1"]["n_items"] == 24 and T["P1"]["margin_pct"] == 5.0
    assert T["P1"]["verdict"].startswith("CONFIRMED") and T["P1"]["verdict_secondary"].startswith("REFUTED")
    assert "Claim 'within +-5 %': **CONFIRMED" in md                           # the P1 sentence names the primary band
    assert "| PRIMARY | mean signed volume bias within +-5 % | CONFIRMED" in md
    assert "| SECONDARY | mean signed volume bias within +-3 % | REFUTED" in md
    assert md.index("### P1 by claim band") < md.index("## P2. PRIMARY")
    # bands are parameters
    out2 = tmp_path / "out2"
    assert B.main(["score", "--items", str(ip), "--scans", str(sp), "--results", str(rp), "--out", str(out2), "--boot", "200",
                   "--primary-band", "3", "--secondary-band", "2"]) == 0
    T2 = json.loads((out2 / "tables.json").read_text())
    assert [b["band_pct"] for b in T2["P1"]["bands"]] == [3.0, 2.0] and T2["P1"]["verdict"].startswith("REFUTED")
    # sheet errors stop everything, as in the scorer
    bad = list(csv.DictReader(ip.open()))
    bad[0]["mass_before_g"] = "95 g"
    _write(ip, R.ITEM_COLUMNS, bad)
    assert B.main(["score", "--items", str(ip), "--scans", str(sp), "--results", str(rp), "--out", str(tmp_path / "o3")]) == 2


def test_sample_dry_run_lists_both_bands(tmp_path):
    d = REPO / "data" / "real_session" / "sample"
    runs, t2 = REPO / "results" / "realcheck" / "tables_runs.csv", REPO / "results" / "realcheck" / "tables.json"
    if not (d / "items_sample.csv").exists() or not runs.exists():
        pytest.skip("sample or realcheck results not present")
    out = tmp_path / "sample"
    assert B.main(["score", "--items", str(d / "items_sample.csv"), "--scans", str(d / "scans_sample.csv"), "--results", str(runs),
                   "--compare-realcheck", str(t2), "--out", str(out), "--boot", "200"]) == 0
    T = json.loads((out / "tables.json").read_text())
    md = (out / "tables.md").read_text()
    assert T["compare_realcheck_T2"]["match"] and T["compare_realcheck_T2"]["n_compared"] == 4
    assert T["P1"]["verdict"].startswith("NOT ESTIMABLE") and T["P1"]["verdict_secondary"].startswith("NOT ESTIMABLE")      # one plate: no interval
    assert "BELOW THE MINIMUM" in md and "| PRIMARY | mean signed volume bias within +-5 %" in md and "| SECONDARY | mean signed volume bias within +-3 %" in md
    assert sorted(round(r["err_vol_pct"], 1) for r in T["S0"]) == [-1.3, -0.5, 2.4, 9.2]
