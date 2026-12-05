"""Tests of eval.covgap_real (E-real of the coverage-gap track) on synthetic rows: the cell list, the blend, the mechanical verdict of docs/COV_GAP.md 0.8.8, the markdown, the gate on fake run files."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from eval import covgap_real as R

A, B = R.SCAN_A[:15], R.SCAN_B[:15]


def test_cells_and_jobs():
    cs = R.cells()
    assert len(cs) == 32 and cs[0] == (R.SCAN_A, 0, 0) and cs[-1] == (R.SCAN_B, 0, 0)
    assert sum(1 for c in cs if c[0] == R.SCAN_A and c[1] > 0) == 30
    assert len(R.stage_jobs("gate")) == 4 and len(R.stage_jobs("arcs")) == 60 and len(R.stage_jobs("all")) == 64
    assert {m for *_, m in R.stage_jobs("all")} == {"auto", "carve"}


def test_blend_is_the_declared_formula_with_the_1_ml_floor():
    assert R.blend(100.0, 80.0, 0.75) == pytest.approx(np.exp(0.75 * np.log(100.0) + 0.25 * np.log(80.0)))
    assert R.blend(0.2, 50.0, 0.5) == pytest.approx(np.exp(0.5 * np.log(1.0) + 0.5 * np.log(50.0)))       # F(v) = max(v, 1 mL)
    assert R.blend(30.0, 30.0, 0.75) == pytest.approx(30.0)


def _rows(plane_d=-10.0, carve_d=1.0, sigma_shift=0.1, n=6, foods=("kiwi", "sweet potato")):
    rows = []
    for f in foods:
        rows.append({"scan": A, "item": f, "gap_deg": 0, "placement": 0, "d_plane_pts": 0.0, "d_carve_pts": 0.0, "sigma_mm": 2.3})
        for j in range(n):
            rows.append({"scan": A, "item": f, "gap_deg": 150, "placement": j, "d_plane_pts": plane_d, "d_carve_pts": carve_d, "sigma_mm": 2.3 + sigma_shift})
    return rows


def test_verdict_holds_rejected_partial():
    assert R.verdict(_rows())["label"] == "holds"
    assert R.verdict(_rows(plane_d=-6.9))["label"] == "partial"                      # not at most -7, not below 3 in magnitude
    assert R.verdict(_rows(plane_d=-7.0))["label"] == "holds"
    assert R.verdict(_rows(plane_d=-2.9, carve_d=0.0))["label"] == "rejected"
    assert R.verdict(_rows(plane_d=+2.9))["label"] == "rejected"                     # moves by less than 3 points in either direction
    assert R.verdict(_rows(carve_d=3.0))["label"] == "partial"                       # the carve moved by 3 points: the prediction fails on it
    assert R.verdict(_rows(sigma_shift=0.6))["label"] == "partial"                   # noise estimate moved by more than 0.5 mm
    assert R.verdict(_rows(n=5))["complete"] is False and R.verdict(_rows(n=5))["label"] == "incomplete"          # a missing placement is not a verdict
    assert R.verdict(_rows(foods=("kiwi",)))["label"] == "incomplete"                # a food absent from every placement is not skipped: BOTH foods are needed
    rows = _rows()
    for r in rows:
        if r["item"] == "kiwi" and r["gap_deg"] == 150:
            r["d_plane_pts"] = -2.0                                                  # one food does not move, the other does: neither holds nor rejected
    assert R.verdict(rows)["label"] == "partial"


def test_verdict_uses_mean_and_absolute_change_over_the_placements():
    rows = _rows()
    for r in rows:
        if r["gap_deg"] == 150:
            r["d_plane_pts"] = -10.0 if r["placement"] % 2 else -4.0                 # mean -7.0, no placement above -4
            r["d_carve_pts"] = 2.5 if r["placement"] % 2 else -2.5                   # signed mean 0, mean |.| 2.5 < 3
    v = R.verdict(rows)
    assert v["per_food"]["kiwi"]["plane_change_mean_pts"] == pytest.approx(-7.0) and v["label"] == "holds"
    assert v["per_food"]["kiwi"]["carve_abs_change_mean_pts"] == pytest.approx(2.5)
    s = R.verdict_sentence(v)
    assert "H1 holds for these scans" in s and "-7.0 points" in s and "kiwi" in s


def test_arcs_are_refused_without_a_passing_gate(tmp_path, monkeypatch):
    import types
    monkeypatch.setattr(R, "GATE_DIR", tmp_path / "gates")
    a = types.SimpleNamespace(stage="arcs", out=tmp_path / "out", workers=1, retry_errors=False, scans_root=tmp_path, masks_from=tmp_path, work=tmp_path)
    with pytest.raises(SystemExit):
        R.cmd_run(a)                                                                    # no gate file
    (tmp_path / "gates").mkdir()
    (tmp_path / "gates" / "identity_real.json").write_text(json.dumps({"status": "STOP"}))
    with pytest.raises(SystemExit):
        R.cmd_run(a)                                                                    # a failed gate
    assert not (tmp_path / "out").exists()


def test_markdown_has_no_pipe_inside_a_cell_and_the_verdict_sentence():
    est = {k: 1.0 for k in R.ESTIMATORS}
    rows = []
    for scan, gaps in ((A, (0, 150)), (B, (0,))):
        for g in gaps:
            for j in range(1 if g == 0 else 6):
                for f in ("kiwi", "sweet potato"):
                    r = {"scan": scan, "item": f, "gap_deg": g, "placement": j, "n_frames_kept": 100, "n_frames_all": 292, "actual_gap_deg": 151.0, "reported_gap_deg": 152, "sigma_mm": 2.3, "gate_used": True,
                         "envelope_ml": 110.0, "plane_underside_ml": 15.0, "d_plane_pts": -8.0 if g else 0.0, "d_carve_pts": 0.5 if g else 0.0}
                    for k in R.ESTIMATORS:
                        r[f"err_{k}_pct"] = 3.0
                        r[f"d_{k}_pts"] = 0.0
                    r["d_plane_pts"] = -8.0 if g else 0.0
                    rows.append(r)
    md = R.to_markdown(rows)
    assert "H1 holds for these scans" in md
    width = None
    for line in md.splitlines() + [""]:
        if line.startswith("|"):
            width = line.count("|") if width is None else width
            assert line.count("|") == width, line                                      # every row of a table has the header's number of cells: no stray pipe inside a cell
        else:
            width = None


def test_gate_on_fake_runs(tmp_path, monkeypatch):
    """gate (a) compares the gap-0 runs with the committed all-frame rows: identical -> PASS, 2e-6 mL off -> STOP."""
    monkeypatch.chdir(Path(__file__).resolve().parents[2])                              # CELLS_CSV is relative to the repo root
    committed = R.read_committed()
    monkeypatch.setattr(R, "GATE_DIR", tmp_path / "gates")

    def write(out: Path, shift: float):
        for scan in (R.SCAN_A, R.SCAN_B):
            for mode in ("auto", "carve"):
                items = []
                for (s, name), c in committed.items():
                    if s != scan[:15]:
                        continue
                    items.append({"name": name, "volume_ml": float(c["stock_ml"] if mode == "auto" else c["carve_ml"]) + shift, "volume_plane_ml": float(c["plane_ml"]), "volume_envelope_ml": float(c["envelope_ml"])})
                f = R.run_path(out, scan, 0, 0, mode)
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text(json.dumps({"scan": scan, "mode": mode, "items": items, "gate": {"why": "x", "used": True, "sigma_mm": 2.0}, "reported_gap_deg": 6, "subset": {"full_gap_deg": 5.0}}))

    class A_:
        pass
    a = A_()
    a.out = tmp_path / "ok"
    write(a.out, 0.0)
    assert R.cmd_gate(a) == 0
    assert json.loads((tmp_path / "gates" / "identity_real.json").read_text())["status"] == "PASS"
    a.out = tmp_path / "bad"
    write(a.out, 2e-6)
    assert R.cmd_gate(a) == 1
    assert json.loads((tmp_path / "gates" / "identity_real.json").read_text())["status"] == "STOP"
