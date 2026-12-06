"""Tests of eval.realsession_support (amendment A9 of docs/REAL_SESSION_PREREG.md, track MAIN/realsession A9): the minimum flag, the per-millimetre slope from the +-1 mm runs and its sign, the measured-support
shift, the plate_floor.csv parser (a clear message for each fault, never a default), shift 0 = identity, the kinds of base, the identity gate, the cell runner on fake runs (resumable, a failing gate stops the
cell), the tables on synthetic rows (the A8 functions are the ones called), the captures around a run, and the planner's text pinned by hash.  Synthetic inputs throughout; the committed rehearsal files are read
where they exist."""
from __future__ import annotations

import csv
import hashlib
import json
import types
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pytest

from eval import realsession_support as S
from eval import realsession_threevol as TV

REPO = Path(__file__).resolve().parents[2]
N_UP = np.array([0.0, 0.0, 1.0])


# ------------------------------------------------------------------------------------------------------------------------------ (b) the minimum flag
def test_minimum_flag_is_the_fits_floor_and_nothing_else():
    from foodscan.dish_surface import DISH_MIN_M
    assert S.floor_mm() == 1e3 * DISH_MIN_M == 5.0
    assert S.at_minimum(5.0) and S.at_minimum(5.0000004) and S.at_minimum(4.9999996)          # inside 1e-6 mm
    assert not S.at_minimum(5.01) and not S.at_minimum(4.99) and not S.at_minimum(6.27) and not S.at_minimum(0.0)
    assert not S.at_minimum(None) and not S.at_minimum(float("nan"))
    assert S.at_minimum(5.0 + 5e-6, tol_mm=1e-5) and not S.at_minimum(5.0 + 5e-6)


def test_the_kinds_of_base_and_which_ones_the_shift_reaches():
    b = S.base_height({"dish_dz_mm": 6.27})
    assert (b["kind"], b["base_mm"], b["shiftable"]) == ("flat", 6.27, True)
    for sl in ({"dish_dz_mm": 1.0}, {"dish_dz_mm": 0.4}, {}, None, {"dish_dz_mm": None}):
        b = S.base_height(sl)
        assert (b["kind"], b["base_mm"], b["shiftable"]) == ("fused plane", 0.0, False)         # the pipeline's own rule: a lift of at most 1 mm keeps the fused plane
    b = S.base_height({"dz_mm": 3.2, "status": "ok"})                                          # the ring path (A9.1 item 1)
    assert (b["kind"], b["base_mm"], b["shiftable"]) == ("ring plane", 3.2, True)
    assert S.base_height({"dz_mm": 0.0})["kind"] == "fused plane"                              # a ring that fell back
    b = S.base_height({"dish_dz_mm": 12.0}, curved=True)
    assert (b["kind"], b["base_mm"], b["shiftable"]) == ("curved surface", None, False)
    assert S.base_height({"dish_dz_mm": 5.0})["kind"] == "flat" and S.at_minimum(S.base_height({"dish_dz_mm": 5.0})["base_mm"])


# ------------------------------------------------------------------------------------------------------------------------------ (c) the slope
def test_slope_from_the_plus_minus_one_millimetre_runs_and_its_sign():
    v = lambda s: 100.0 - 3.3 * s                                                               # a volume that falls by 3.3 mL per mm of base height raised (footprint 33 cm2)
    slope = S.slope_per_mm(v(-1.0), v(+1.0))
    assert slope == pytest.approx(-3.3, abs=1e-12) and slope < 0                                 # raising the base lowers the volume: negative
    assert S.slope_per_mm(v(+1.0), v(-1.0)) == pytest.approx(+3.3)                               # swapping the runs flips the sign (the covgap 'per mm of lowering')
    assert S.slope_per_mm(v(-2.0), v(+2.0), h_mm=2.0) == pytest.approx(-3.3)
    assert S.slope_per_mm(None, 90.0) is None and S.slope_per_mm(90.0, float("nan")) is None
    assert S.pct_of(-3.3, 90.5) == pytest.approx(-3.646, abs=1e-3) and S.pct_of(1.0, 0) is None and S.pct_of(None, 5) is None


def test_the_slope_function_reproduces_the_committed_secants_of_the_coverage_study():
    f = REPO / "results/covgap/support/support_shift.csv"
    if not f.is_file():
        pytest.skip("results/covgap/support/support_shift.csv not present")
    rows = [r for r in csv.DictReader(open(f)) if r["row_kind"] == "grid"]
    get = lambda scan, food, sh, col: float(next(r[col] for r in rows if r["scan"] == scan and r["food"] == food and float(r["shift_mm"]) == sh))      # noqa: E731
    for scan, food, col, committed in (("20261017_212836", "kiwi", "plane_ml", 2.46), ("20261017_213105", "sweet potato", "carve_ml", 6.79), ("20261017_213105", "kiwi", "plane_ml", 2.43)):
        ours = S.slope_per_mm(get(scan, food, -1.0, col), get(scan, food, +1.0, col))
        assert -ours == pytest.approx(committed, abs=0.006)                                       # support_shift.md: 'secant at 0', per mm of LOWERING = minus our slope per mm raised


# ------------------------------------------------------------------------------------------------------------------------------ (e), (f) the measured support
@dataclass
class FakePlane:
    normal: np.ndarray
    d: float

    def height(self, pts):
        return pts @ self.normal + self.d


def test_measured_support_shift_is_measured_minus_base_used_and_puts_the_base_at_the_measured_height():
    assert S.support_error_mm(6.27, 0.0) == pytest.approx(6.27) and S.support_error_mm(5.0, 8.0) == pytest.approx(-3.0)
    assert S.measured_shift_mm(6.27, 0.0) == pytest.approx(-6.27) and S.measured_shift_mm(5.0, 8.0) == pytest.approx(3.0)
    assert S.measured_shift_mm(5.0, 5.0) == 0.0 and str(S.measured_shift_mm(5.0, 5.0)) == "0.0"       # never -0.0
    assert S.measured_shift_mm(5.4472209906, 14.5) == pytest.approx(14.5 - 5.4472209906, abs=6e-4) and S.measured_shift_mm(5.4472209906, 14.5) == round(S.measured_shift_mm(5.4472209906, 14.5), 3)
    assert S.measured_shift_mm(None, 3.0) is None and S.support_error_mm(4.0, None) is None
    assert S.measured_shift_mm(7.0, 2.0) == -S.support_error_mm(7.0, 2.0)
    # through the real override: the fake `run_meal` builds `iplane = Plane(n, d - dzs)` as run_meal.run does; after the shift the plane lies at the measured height above the fused plane
    from eval.covgap_support import base_shift
    for base_mm, measured_mm in ((6.27, 0.0), (5.447, 14.5), (5.0, 5.0), (12.0, 3.0)):
        m = types.SimpleNamespace(Plane=FakePlane)
        fused = FakePlane(N_UP, 0.0)
        s = S.measured_shift_mm(base_mm, measured_mm)
        with base_shift(s, m):
            iplane = m.Plane(fused.normal, fused.d - base_mm / 1000.0)
        height_of_plane = -iplane.d                                                              # the plane n.x + d = 0 lies at z = -d
        assert height_of_plane * 1e3 == pytest.approx(measured_mm, abs=6e-4)


def test_shift_zero_is_the_identity():
    from eval.covgap_support import base_shift
    m = types.SimpleNamespace(Plane=FakePlane)
    with base_shift(0.0, m) as rec:
        p = m.Plane(N_UP, -0.0123456789)
    assert p.d == -0.0123456789 and rec["calls"] == 1                                            # d - 0.0 is d exactly
    assert S.shift_tag(0.0) == "+0.000" and S.shift_tag(-0.0) == "+0.000" and S.shift_tag(-5.8944) == "-5.894" and S.shift_tag(1) == "+1.000"
    # the identity gate: a run equal to the row passes, one that differs by 2e-3 relative fails, a missing item or value fails
    row = {"plane_ml": 95.33, "carve_ml": 98.8, "envelope_ml": 114.38}
    run = {"volume_plane_ml": 95.33, "volume_ml": 98.8, "volume_envelope_ml": 114.38}
    assert S.identity_check(row, run) == {"ok": True, "max_rel": 0.0, "why": None}
    ok = S.identity_check(row, {**run, "volume_ml": 98.8 * (1 + 5e-4)})
    assert ok["ok"] and ok["max_rel"] == pytest.approx(5e-4, rel=1e-2)
    bad = S.identity_check(row, {**run, "volume_ml": 98.8 * (1 + 2e-3)})
    assert not bad["ok"] and "E2 forced carve" in bad["why"] and bad["max_rel"] == pytest.approx(2e-3, rel=1e-2)
    assert not S.identity_check(row, None)["ok"] and not S.identity_check(row, {**run, "volume_plane_ml": None})["ok"]


# ------------------------------------------------------------------------------------------------------------------------------ (d)
def test_distance_is_the_horizontal_part_of_the_vector_in_mm():
    assert S.horizontal_distance_mm([0.03, 0.04, 0.5], [0.0, 0.0, 0.0], [0, 0, 1]) == pytest.approx(50.0)           # the 0.5 m vertical part is dropped
    assert S.horizontal_distance_mm([0.0, 0.0, 0.2], [0.0, 0.0, 0.0], [0, 0, 2.0]) == pytest.approx(0.0)            # a non-unit normal is normalised
    tilted = np.array([0.0, 0.6, 0.8])
    p = np.array([0.1, 0.0, 0.0]) + 0.3 * tilted                                                                    # 100 mm in-plane plus a part along the normal
    assert S.horizontal_distance_mm(p, [0, 0, 0], tilted) == pytest.approx(100.0)
    assert S.horizontal_distance_mm(None, [0, 0, 0], [0, 0, 1]) is None and S.horizontal_distance_mm([0, 0, 0], None, [0, 0, 1]) is None


# ------------------------------------------------------------------------------------------------------------------------------ plate_floor.csv
PLATES = ["C01", "E01", "P01", "P02", "P03"]


def _write(tmp_path, text, name="plate_floor.csv"):
    p = tmp_path / name
    p.write_bytes(text.encode("utf-8") if isinstance(text, str) else text)
    return p


def test_plate_floor_file_parses_comments_blank_lines_bom_and_lists_plates_without_a_line(tmp_path):
    p = _write(tmp_path, "﻿# measured with a calliper, 2026-12-06\n\nplate_id,mm\nP01,14.5\n  P03 , 12 \n# P02 skipped\n")
    floors, missing = S.read_plate_floor(p, PLATES)
    assert floors == {"P01": 14.5, "P03": 12.0} and missing == ["C01", "E01", "P02"]
    assert S.read_plate_floor(_write(tmp_path, "plate_id,mm\nP02,0\nP01,.5\nP03,100\n", "b.csv"), PLATES)[0] == {"P02": 0.0, "P01": 0.5, "P03": 100.0}


def test_plate_floor_missing_file_is_a_clear_message_and_find_returns_none(tmp_path):
    with pytest.raises(S.PlateFloorError, match="file not found") as e:
        S.read_plate_floor(tmp_path / "plate_floor.csv", PLATES)
    assert "plate_floor.csv" in str(e.value) and "plate_id,mm" in str(e.value)
    assert S.find_plate_floor(tmp_path / "plate_floor.csv", PLATES) is None and S.find_plate_floor(None, PLATES) is None          # the caller prints that (e) to (g) are not produced
    assert S.find_plate_floor(_write(tmp_path, "plate_id,mm\nP01,3\n"), PLATES)[0] == {"P01": 3.0}


def test_plate_floor_unknown_plate_id_names_the_line_the_id_and_the_known_plates(tmp_path):
    with pytest.raises(S.PlateFloorError) as e:
        S.read_plate_floor(_write(tmp_path, "plate_id,mm\nP01,14.5\nP99,3\n"), PLATES)
    msg = str(e.value)
    assert ":3:" in msg and "`P99`" in msg and "not a plate of the session" in msg and "P01, P02, P03" in msg
    with pytest.raises(S.PlateFloorError, match="probably P01: the case must match"):
        S.read_plate_floor(_write(tmp_path, "plate_id,mm\np01,14.5\n"), PLATES)                                             # a typo is reported, never corrected
    with pytest.raises(S.PlateFloorError, match="plate id is empty"):
        S.read_plate_floor(_write(tmp_path, "plate_id,mm\n,14.5\n"), PLATES)


@pytest.mark.parametrize("val", ["14.5mm", "abc", "", "nan", "inf", "-1", "-0.5", "100.5", "1e1", "1_0", "0x10", "--3", "1.2.3"])
def test_plate_floor_non_numeric_or_out_of_range_value_is_a_clear_message(tmp_path, val):
    with pytest.raises(S.PlateFloorError) as e:
        S.read_plate_floor(_write(tmp_path, f"plate_id,mm\nP01,{val}\n"), PLATES)
    msg = str(e.value)
    assert ":2:" in msg and "P01" in msg and (f"`{val}`" in msg or f"{val} mm" in msg), msg


def test_plate_floor_other_faults_each_have_a_message(tmp_path):
    with pytest.raises(S.PlateFloorError, match="first line must be the header"):
        S.read_plate_floor(_write(tmp_path, "P01,14.5\n"), PLATES)
    with pytest.raises(S.PlateFloorError, match="first line must be the header"):
        S.read_plate_floor(_write(tmp_path, "plate,height\nP01,14.5\n"), PLATES)
    with pytest.raises(S.PlateFloorError, match="no header line"):
        S.read_plate_floor(_write(tmp_path, "# nothing\n\n"), PLATES)
    with pytest.raises(S.PlateFloorError, match="expected two fields"):
        S.read_plate_floor(_write(tmp_path, "plate_id,mm\nP01,14,5\n"), PLATES)                                             # a decimal comma is not guessed
    with pytest.raises(S.PlateFloorError, match=r"appears twice \(lines 2 and 3\)"):
        S.read_plate_floor(_write(tmp_path, "plate_id,mm\nP01,14.5\nP01,15\n"), PLATES)
    with pytest.raises(S.PlateFloorError, match="not UTF-8"):
        S.read_plate_floor(_write(tmp_path, b"plate_id,mm\nP01,\xff\xfe\n"), PLATES)
    with pytest.raises(S.PlateFloorError) as e:                                                                              # every fault is reported at once
        S.read_plate_floor(_write(tmp_path, "plate_id,mm\nP99,3\nP01,abc\nP02,-4\n"), PLATES)
    assert str(e.value).count("\n") == 2 and ":2:" in str(e.value) and ":3:" in str(e.value) and ":4:" in str(e.value)


# ------------------------------------------------------------------------------------------------------------------------------ the captures and the run record
def test_capture_support_adds_the_centroid_and_the_orbit_centre_and_restores(monkeypatch):
    import foodscan.run_meal as RM
    calls = {"vp": 0}

    def fake_vp(scan, *a, **k):
        calls["vp"] += 1
        return {"stride": 1}

    def fake_ivr(volume_envelope_ml, item_pts, ref, name, kind=None, carved_ml=None):
        return {"volume_ml": 1.0}

    monkeypatch.setattr(RM, "view_policy", fake_vp)
    monkeypatch.setattr(RM, "item_volume_result", fake_ivr)
    monkeypatch.setattr(RM, "look_at", lambda scan: np.array([0.1, 0.2, 0.3]))
    with S.capture_support() as cap:
        assert RM.view_policy("scan") == {"stride": 1}
        out = RM.item_volume_result(5.0, np.array([[0.0, 0.0, 0.0], [0.2, 0.0, 0.2]]), FakePlane(N_UP, 0.0), "x")
    assert cap["orbit_centre"] == [0.1, 0.2, 0.3] and calls["vp"] == 1
    assert out["volume_ml"] == 1.0 and out["centroid_xyz"] == pytest.approx([0.1, 0.0, 0.1]) and out["plane_normal"] == [0.0, 0.0, 1.0]
    assert RM.view_policy is fake_vp and RM.item_volume_result is fake_ivr                                                 # restored
    with pytest.raises(RuntimeError):
        with S.capture_support():
            raise RuntimeError("boom")
    assert RM.view_policy is fake_vp and RM.item_volume_result is fake_ivr                                                 # also after an exception
    with S.capture_support():                                                                                              # a reference without a normal (a curved support) gives None, not a crash
        assert RM.item_volume_result(1.0, np.zeros((2, 3)), object(), "y")["plane_normal"] is None


def test_run_record_guard_counts_the_items_whose_base_the_shift_reaches():
    raw = {"items": [{"id": 1, "name": "a", "support_local": {"dish_dz_mm": 6.0}, "volume_ml": 10.0, "volume_plane_ml": 9.0, "volume_envelope_ml": 12.0},
                     {"id": 2, "name": "b", "support_local": {"dish_dz_mm": 0.5}, "volume_ml": 20.0, "volume_plane_ml": 18.0, "volume_envelope_ml": 25.0},
                     {"id": 3, "name": "c", "support_local": {"dz_mm": 2.5}, "volume_ml": 30.0, "volume_plane_ml": 28.0, "volume_envelope_ml": 33.0}],
           "support": {"dish_surface": {"mode": "flat", "status": "ok", "h_med_mm": 5.2, "curved": None}}}
    rec = S.run_record(raw, {"orbit_centre": [0, 0, 0]}, 2, "scan", "FROZEN1", -1.0, 3.14)
    assert rec["guard"] == {"calls": 2, "shiftable_items": 2, "n_items": 3, "ok": True} and rec["shift_mm"] == -1.0 and rec["items"][2]["ring_dz_mm"] == 2.5
    assert not S.run_record(raw, {}, 3, "scan", "FROZEN1", 0.0, 1.0)["guard"]["ok"]
    json.dumps(rec)                                                                                                        # JSON-able


# ------------------------------------------------------------------------------------------------------------------------------ a fake world: rows, a model of the volumes, a fake runner
def _row(plate, scan, mode, item_id, food, pid, truth, e1, e2, env, order="masks-first"):
    from eval import realsession_score as RS
    arms = TV.arm_volumes(e2, e1)
    r = {"order": order, "scan_folder": scan, "plate_id": plate, "mode": mode, "repeat": 1, "scan_valid": True, "item_id": item_id, "food_name": food, "shape_class": "round", "vol_truth_ml": truth, "valid_volume": True,
         "pred_name": food, "pred_item_id": pid, "stock_ml": e2, "carve_ml": e2, "plane_ml": e1, "p3_ml": None, "p5_ml": None, "gate_estimator": "carve", "sigma_mm": 2.0, "carve_available": True, "identity_ok": True,
         "envelope_ml": env, "footprint_cm2": 33.0, "height_mm": 40.0, "height_med_mm": 25.0, "kind": "single", "status": "ok", **{f"{k}_ml": v for k, v in arms.items()}}
    for k, v in (("stock", e2), ("carve", e2), ("plane", e1), ("p3", None), ("p5", None), *arms.items()):
        r[f"err_{k}_pct"] = RS.pct(v, truth)
        r[f"abs_err_{k}_pct"] = None if r[f"err_{k}_pct"] is None else abs(r[f"err_{k}_pct"])
    return r


# model[(scan, pid)] = (base mm, E1 at 0, E2 at 0, slope of E1 per mm raised, slope of E2 per mm raised, kind)
def _world(model, truths):
    rows = []
    for (scan, pid), (b, e1, e2, k1, k2, kind) in model.items():
        plate, mode, item_id, food = truths[(scan, pid)]
        rows.append(_row(plate, scan, mode, item_id, food, pid, truths[(scan, pid, "truth")], e1, e2, 1.2 * e1))
    return rows


def _fake_rerun(model, h_med=None, calls=None):
    def rerun(cell, s):
        if calls is not None:
            calls.append((cell["scan"], round(s, 3)))
        items = []
        for (scan, pid), (b, e1, e2, k1, k2, kind) in model.items():
            if scan != cell["scan"]:
                continue
            items.append({"id": pid, "name": "x", "dish_dz_mm": b if kind == "flat" else None, "ring_dz_mm": b if kind == "ring" else None, "volume_ml": e2 - k2 * s, "volume_plane_ml": e1 - k1 * s, "volume_envelope_ml": 1.2 * e1,
                          "footprint_cm2": 33.0, "height_mm": 40.0, "height_med_mm": 25.0, "centroid_xyz": [0.05 * pid, 0.0, 0.02], "plane_normal": [0.0, 0.0, 1.0]})
        return {"scan": cell["scan"], "arm": cell["arm"], "order": "masks-first", "shift_mm": s, "seconds": 1.0, "dish_surface": {"mode": "flat", "status": "ok", "h_med_mm": h_med or 8.0, "curved": None, "deg": 2, "n_band": 100},
                "orbit_centre": [0.0, 0.0, 0.3], "guard": {"calls": len(items), "shiftable_items": len(items), "n_items": len(items), "ok": True}, "items": items}
    return rerun


def _three_plates():
    """3 plates x 2 items, guided scans; P01 and P02 sit at the floor (5.0 mm) and plane closing is low, P03 sits at 9 mm."""
    scans = {"P01": "20260101_a", "P02": "20260101_b", "P03": "20260101_c"}
    model, truths = {}, {}
    # (base, E1, E2, k1, k2, kind); truth chosen so that with a base 5 mm lower plane closing is close
    spec = {"P01": [(5.0, 80.0, 92.0, 2.5, 3.3), (5.0, 220.0, 250.0, 4.9, 6.7)], "P02": [(5.0, 85.0, 96.0, 2.6, 3.4), (5.0, 230.0, 262.0, 5.0, 6.8)], "P03": [(9.0, 100.0, 109.0, 3.0, 3.4), (9.0, 240.0, 262.0, 5.5, 6.8)]}
    for plate, scan in scans.items():
        for j, (b, e1, e2, k1, k2) in enumerate(spec[plate]):
            pid = j + 1
            model[(scan, pid)] = (b, e1, e2, k1, k2, "flat")
            truth = e1 + k1 * b                                                                                            # the truth is what plane closing would give with the base at the table (0 mm)
            truths[(scan, pid)] = (plate, "guided", f"{plate}{'ab'[j]}", ["kiwi", "sweet potato"][j])
            truths[(scan, pid, "truth")] = truth
    return scans, model, truths


def _cells(rows):
    return S.cells_of(rows)


# ------------------------------------------------------------------------------------------------------------------------------ the cell runner
def test_cell_runner_runs_shift_zero_first_then_pm1_then_the_measured_shifts_and_is_resumable(tmp_path):
    scans, model, truths = _three_plates()
    rows = _world(model, truths)
    cells = {c["scan"]: c for c in _cells(rows)}
    assert len(cells) == 3 and all(len(c["rows"]) == 2 for c in cells.values()) and {c["arm"] for c in cells.values()} == {"FROZEN1"}
    calls: list = []
    c = cells["20260101_c"]
    res = S.process_cell(tmp_path, c, {"P03": 3.0}, _fake_rerun(model, calls=calls), log=lambda m: None)
    assert res["identity"]["ok"] and res["errors"] == 0
    assert calls[0] == ("20260101_c", 0.0)                                                                                  # the identity gate comes first
    assert sorted(s for _, s in calls) == [-6.0, -1.0, 0.0, 1.0]                                                            # both items sit at 9 mm: one measured shift, 3 - 9 = -6 mm, shared
    files = sorted(p.name for p in (tmp_path / "runs" / "20260101_c__FROZEN1").glob("*.json"))
    assert files == ["s+0.000.json", "s+1.000.json", "s-1.000.json", "s-6.000.json"]
    n = len(calls)
    S.process_cell(tmp_path, c, {"P03": 3.0}, _fake_rerun(model, calls=calls), log=lambda m: None)                          # a second call reads the files
    assert len(calls) == n
    c2 = cells["20260101_a"]
    calls2: list = []
    S.process_cell(tmp_path, c2, None, _fake_rerun(model, calls=calls2), log=lambda m: None)                                # no plate_floor.csv: only 0, -1, +1
    assert sorted(s for _, s in calls2) == [-1.0, 0.0, 1.0]
    c3 = cells["20260101_b"]
    calls3: list = []
    S.process_cell(tmp_path, c3, {"P01": 3.0}, _fake_rerun(model, calls=calls3), log=lambda m: None)                        # a floor for another plate only: this cell gets none
    assert sorted(s for _, s in calls3) == [-1.0, 0.0, 1.0]


def test_a_failing_identity_gate_stops_the_cell_and_an_exception_is_an_error_record(tmp_path):
    scans, model, truths = _three_plates()
    rows = _world(model, truths)
    c = {c["scan"]: c for c in _cells(rows)}["20260101_a"]
    wrong = dict(model)
    wrong[("20260101_a", 1)] = (5.0, 80.0 * 1.01, 92.0, 2.5, 3.3, "flat")                                                   # the re-run's plane closing is 1 % off the row
    calls: list = []
    res = S.process_cell(tmp_path, c, {"P01": 1.0}, _fake_rerun(wrong, calls=calls), log=lambda m: None)
    assert not res["identity"]["ok"] and "E1 plane closing" in res["identity"]["why"] and [s for _, s in calls] == [0.0]    # nothing else was run, nothing is repaired
    assert [p.name for p in (tmp_path / "runs" / "20260101_a__FROZEN1").glob("*.json")] == ["s+0.000.json"]

    def boom(cell, s):
        raise RuntimeError("the saved masks are missing")
    c2 = {c["scan"]: c for c in _cells(rows)}["20260101_b"]
    res = S.process_cell(tmp_path / "b", c2, None, boom, log=lambda m: None)
    assert not res["identity"]["ok"] and res["errors"] == 1 and "the saved masks are missing" in res["identity"]["why"]
    rec = json.loads((tmp_path / "b" / "runs" / "20260101_b__FROZEN1" / "s+0.000.json").read_text())
    assert "error" in rec and "trace" in rec
    ok = S.ensure_run(tmp_path / "b", c2, 0.0, _fake_rerun(model), retry_errors=True)                                        # --retry-errors replaces an error record
    assert "error" not in ok


def test_plan_shifts_skips_items_the_shift_does_not_reach():
    scans, model, truths = _three_plates()
    rows = _world(model, truths)
    c = {c["scan"]: c for c in _cells(rows)}["20260101_a"]
    run0 = _fake_rerun(model)(c, 0.0)
    assert S.plan_shifts(c, run0, None) == [-1.0, 1.0] and S.plan_shifts(c, run0, {"P01": 5.0}) == [-1.0, 0.0, 1.0]
    run0["items"][0].update(dish_dz_mm=0.5)                                                                                  # item 1 is closed against the fused plane
    run0["items"][1].update(dish_dz_mm=7.0)
    assert S.plan_shifts(c, run0, {"P01": 2.0}) == [-5.0, -1.0, 1.0]                                                         # only item 2 (base 7 mm): measured - base = -5 mm
    assert S.plan_shifts(c, {**run0, "dish_surface": {"curved": True}}, {"P01": 2.0}) == []                                  # a curved surface: nothing is shiftable


# ------------------------------------------------------------------------------------------------------------------------------ the tables
def _run_all(tmp_path, model, rows, floors):
    for c in _cells(rows):
        S.process_cell(tmp_path, c, floors, _fake_rerun(model), log=lambda m: None)


def test_tables_without_plate_floor_print_a_to_d_alone(tmp_path):
    scans, model, truths = _three_plates()
    rows = _world(model, truths)
    rows.append({**rows[0], "order": "automatic"})                                                                           # the automatic order is not computed
    _run_all(tmp_path, model, rows, None)
    res = S.write_tables(rows, tmp_path, None, [], "synthetic", "density", boot=200, seed=1)
    items = res["items"]
    assert len(items) == 6 and all(x["status_a9"] == "ok" and x["base_kind"] == "flat" for x in items) and {x["order"] for x in items} == {"masks-first"}
    p1 = next(x for x in items if x["plate_id"] == "P01" and x["item_id"] == "P01a")
    assert p1["base_used_mm"] == 5.0 and p1["at_min"] is True and p1["floor_active"] is True and p1["dist_orbit_mm"] == pytest.approx(50.0)
    assert p1["slope_e1_ml_per_mm"] == pytest.approx(-2.5) and p1["slope_e2_ml_per_mm"] == pytest.approx(-3.3)              # raising the base lowers the volume
    assert p1["slope_e1_pct_truth_per_mm"] == pytest.approx(100 * -2.5 / p1["vol_truth_ml"]) and p1["slope_e1_pct_own_per_mm"] == pytest.approx(100 * -2.5 / 80.0)
    assert p1["slope_e2_pct_truth_per_mm"] == pytest.approx(100 * -3.3 / p1["vol_truth_ml"]) and p1["slope_e2_pct_own_per_mm"] == pytest.approx(100 * -3.3 / 92.0)      # E2 against its own (forced-carve) volume
    assert p1["e3_ml"] == pytest.approx(TV.arm_volumes(92.0, 80.0)["e3"]) and p1["err_e4_pct"] == pytest.approx(100 * (TV.arm_volumes(92.0, 80.0)["e4"] / p1["vol_truth_ml"] - 1))      # E3 and E4 at the base used are in the table
    p3 = next(x for x in items if x["plate_id"] == "P03" and x["item_id"] == "P03a")
    assert p3["base_used_mm"] == 9.0 and p3["at_min"] is False and all(p3[f"e{k}s_ml"] is None for k in (1, 2, 3, 4)) and p3["measured_status"] == "not computed: no plate_floor.csv"
    md = (tmp_path / "SUPPORT.md").read_text()
    assert "**No `plate_floor.csv`: (e) to (g) are not produced; (a) to (d) are printed alone.**" in md and "REHEARSAL" in md and "Q_E" not in md.split("## (e) to (g)")[1]
    assert not (tmp_path / "a9_measured_arms_items.csv").exists()
    assert {r["identity_ok"] for r in csv.DictReader(open(tmp_path / "identity.csv"))} == {"True"}
    assert set(csv.DictReader(open(tmp_path / "support_items.csv")).fieldnames) == set(S.ITEM_FIELDS)


def test_tables_with_plate_floor_reuse_the_a8_functions_and_move_the_base_to_the_measured_height(tmp_path, monkeypatch):
    scans, model, truths = _three_plates()
    rows = _world(model, truths)
    floors = {"P01": 0.0, "P02": 0.0}                                                                                        # P03 has no line
    _run_all(tmp_path, model, rows, floors)
    seen = {"summarize_a8": 0, "arm_volumes": 0, "a8_markdown": 0, "qe_outcome": 0}
    for name in seen:
        orig = getattr(TV, name)

        def spy(*a, _o=orig, _n=name, **k):
            seen[_n] += 1
            return _o(*a, **k)
        monkeypatch.setattr(TV, name, spy)
    res = S.write_tables(rows, tmp_path, floors, ["P03"], "synthetic", "density", boot=300, seed=7)
    assert seen["summarize_a8"] == 2 and seen["a8_markdown"] == 2 and seen["arm_volumes"] >= 4 and seen["qe_outcome"] >= 2             # the A8 functions are the ones called, not copies
    items = {(x["plate_id"], x["item_id"]): x for x in res["items"]}
    for (plate, iid), x in items.items():
        if plate == "P03":
            assert x["measured_status"] == "not computed: no line for plate P03 in plate_floor.csv" and x["e1s_ml"] is None
            continue
        b = x["base_used_mm"]
        assert x["measured_mm"] == 0.0 and x["support_error_mm"] == pytest.approx(b) and x["shift_mm"] == pytest.approx(-b)       # (e): base used minus measured; the shift is minus the error
        _, e1, e2, k1, k2, _ = next(m for key, m in model.items() if truths[key][2] == iid)
        assert x["e1s_ml"] == pytest.approx(e1 + k1 * b) and x["e2s_ml"] == pytest.approx(e2 + k2 * b)                             # the base lowered to the table: the volumes grow by slope x height
        arms = TV.arm_volumes(x["e2s_ml"], x["e1s_ml"])
        assert [x[f"e{k}s_ml"] for k in (1, 2, 3, 4)] == [arms["e1"], arms["e2"], arms["e3"], arms["e4"]]                          # E3s, E4s are the A8 blends of E1s and E2s
        assert x["err_e1s_pct"] == pytest.approx(0.0, abs=1e-9)                                                                    # the truth of the fake world is plane closing at 0 mm
    meas, used = res["summary"]["a8_measured_support"], res["summary"]["a8_used_base"]
    cm, cu = meas["cells"]["masks-first/guided"], used["cells"]["masks-first/guided"]
    assert cm["arms"]["e1"]["n_items"] == cu["arms"]["e1"]["n_items"] == 4 and cm["arms"]["e1"]["n_plates"] == 2                      # the same four items, two plates
    assert cm["arms"]["e1"]["signed_mean"]["est"] == pytest.approx(0.0, abs=1e-9) and cu["arms"]["e1"]["signed_mean"]["est"] < -5.0       # with the measured support plane closing is on the truth; at the base used it is low
    assert cm["arms"]["e2"]["signed_mean"]["est"] > 5.0                                                                                  # the forced carve is high
    assert cm["qe"]["outcome"] == TV.qe_outcome(cm["qe"]["abs_diff_e1_minus_e2"]) and cu["qe"]["outcome"] == TV.qe_outcome(cu["qe"]["abs_diff_e1_minus_e2"])
    assert cm["qe"]["outcome"] in TV.QE_OUTCOMES.values()
    exp = res["summary"]["expectation"]["guided"]
    assert exp["e1s_within_5pct"] is True and exp["e2s_above_0"] is True and exp["e1_at_min_below_0"] is True and exp["e1_at_min"]["n"] == 4 and exp["e1_not_at_min"]["n"] == 2
    md = (tmp_path / "SUPPORT.md").read_text()
    assert "No line for: P03" in md and "#### A8 tables, masks-first order" in md and md.count("#### A8 tables, masks-first order") == 2 and "automatic order" not in md.split("### The A8 tables")[1].split("## The expectation")[0]
    assert "Estimator question Q_E" in md and "REHEARSAL" in md
    assert (tmp_path / "a9_measured_arms_items.csv").exists() and {r["order"] for r in csv.DictReader(open(tmp_path / "a9_measured_arms_items.csv"))} == {"masks-first"}
    assert len(json.loads((tmp_path / "support.json").read_text())["items"]) == 6


def test_q_e_for_e1s_against_e2s_takes_the_three_labels_of_a8(tmp_path):
    """Three plates with measured support and a wide spread of the two estimators' errors: plane closing is closer, then the carve is closer, then neither is separable."""
    def world(e1_extra, e2_extra):
        scans = {"P01": "s_a", "P02": "s_b", "P03": "s_c", "P04": "s_d"}
        model, truths = {}, {}
        for i, (plate, scan) in enumerate(scans.items()):
            truth = 100.0 + 10 * i
            model[(scan, 1)] = (6.0, truth * (1 + e1_extra[i] / 100) - 3.0 * 6.0, truth * (1 + e2_extra[i] / 100) - 3.3 * 6.0, 3.0, 3.3, "flat")      # E1s = truth(1+e1), E2s = truth(1+e2) at base 0
            truths[(scan, 1)] = (plate, "guided", f"{plate}a", "kiwi")
            truths[(scan, 1, "truth")] = truth
        return model, truths
    outcomes = []
    for e1x, e2x in (([1, 1.5, 0.5, 1.2], [14, 15, 13, 16]), ([14, 15, 13, 16], [1, 1.5, 0.5, 1.2]), ([-5, 6, -4, 5], [3, -8, 2, -2])):
        model, truths = world(e1x, e2x)
        rows = _world(model, truths)
        d = tmp_path / f"case{len(outcomes)}"
        _run_all(d, model, rows, {p: 0.0 for p in ("P01", "P02", "P03", "P04")})
        res = S.write_tables(rows, d, {p: 0.0 for p in ("P01", "P02", "P03", "P04")}, [], "synthetic", "displacement", boot=500, seed=3)
        outcomes.append(res["summary"]["a8_measured_support"]["cells"]["masks-first/guided"]["qe"]["outcome"])
    assert outcomes == [TV.QE_OUTCOMES["plane"], TV.QE_OUTCOMES["carve"], TV.QE_OUTCOMES["tie"]]


def test_rows_with_a_failed_cell_or_a_base_the_shift_does_not_reach_are_listed_not_filled(tmp_path):
    scans, model, truths = _three_plates()
    model[("20260101_c", 2)] = (0.0, 240.0, 262.0, 5.5, 6.8, "fused")                                                         # item 2 of plate P03: closed against the fused plane
    rows = _world(model, truths)
    model_run = dict(model)
    wrong = {**model, ("20260101_b", 1): (5.0, 85.0 * 1.5, 96.0, 2.6, 3.4, "flat")}                                          # the re-run of plate P02's cell disagrees with its rows
    for c in _cells(rows):
        S.process_cell(tmp_path, c, {"P01": 0.0, "P02": 0.0, "P03": 3.0}, _fake_rerun(wrong if c["scan"] == "20260101_b" else model_run), log=lambda m: None)
    res = S.write_tables(rows, tmp_path, {"P01": 0.0, "P02": 0.0, "P03": 3.0}, [], "synthetic", "density", boot=100, seed=1)
    st = {(x["plate_id"], x["item_id"]): x for x in res["items"]}
    assert st[("P02", "P02a")]["status_a9"].startswith("A9 identity check failed") and st[("P02", "P02b")]["status_a9"].startswith("A9 identity check failed")
    assert st[("P03", "P03b")]["base_kind"] == "fused plane" and st[("P03", "P03b")]["base_used_mm"] == 0.0 and "does not reach" in st[("P03", "P03b")]["slope_status"] and st[("P03", "P03b")]["e1s_ml"] is None
    assert st[("P03", "P03a")]["measured_status"] == "ok" and st[("P03", "P03a")]["support_error_mm"] == pytest.approx(6.0)
    cells = {c["scan_folder"]: c for c in res["cells"]}
    assert cells["20260101_b"]["identity_ok"] is False and cells["20260101_a"]["identity_ok"] is True
    md = (tmp_path / "SUPPORT.md").read_text()
    assert "FAILED" in md and "not computed: A9 identity check failed" in md
    # a run file that is missing is a status, not a number
    (tmp_path / "runs" / "20260101_c__FROZEN1" / "s+1.000.json").unlink()
    res2 = S.write_tables(rows, tmp_path, {"P01": 0.0, "P02": 0.0, "P03": 3.0}, [], "synthetic", "density", boot=100, seed=1)
    x = next(x for x in res2["items"] if x["item_id"] == "P03a")
    assert x["slope_status"].startswith("not computed: run at -1 mm or +1 mm missing") and x["slope_e1_ml_per_mm"] is None and x["measured_status"] == "ok"


# ------------------------------------------------------------------------------------------------------------------------------ the committed text and the committed rehearsal
def test_the_planners_text_of_a9_is_verbatim_and_the_reading_names_what_the_code_has():
    doc = (REPO / "docs" / "REAL_SESSION_PREREG.md").read_text()
    i, j, k = doc.index("### A9, 2026-12-05"), doc.index("*Worker's reading of A9"), doc.index("## 9. Reproduce")
    assert doc.count("### A9,") == 1 and doc.count("### A9.1,") == 1 and doc.index("### A8,") < i < j < doc.index("### A9.1,") < k
    planner = doc[doc.index("**A9 (2026-12-05, planner, before the first scan of the session)"):j].rstrip("\n")
    assert hashlib.sha256(planner.encode()).hexdigest() == "89609b5bcdc96b4c70aae92d969c71089897ff28eadbf35b1f0f3764c7c5065b"      # the planner's text, verbatim, as committed
    reading = doc[j:k]
    for name in ("support_local[\"dish_dz_mm\"]", "DISH_MIN_M", "plate_floor.csv", "plate_id,mm", "famm_run.run_main_masks", "forced_carve", "covgap_support.base_shift", "arm_volumes", "summarize_a8", "a8_markdown", "qe_outcome",
                 "10000 and 20261203", "look_at", "view_policy", "masks-first order only", "identity.csv", "support_items.csv", "SUPPORT.md", "a9_measured_arms_items.csv", "a9_measured_arms_scans.csv", "ring plane",
                 "rel_tol=1e-3", "its thickness is neglected", "P02,0", "realsession_support.py", "test_realsession_support.py", "realsession_a9_check.py"):
        assert name in reading, name
    for fn in ("read_plate_floor", "base_height", "at_minimum", "slope_per_mm", "support_error_mm", "measured_shift_mm", "horizontal_distance_mm", "identity_check", "write_tables", "process_cell"):
        assert callable(getattr(S, fn)), fn
    assert S.IDENTITY_REL_TOL == S.IDENTITY_ABS_TOL == 1e-3 and S.PM_MM == 1.0 and S.MIN_TOL_MM == 1e-6 and S.PLATE_FLOOR_MAX_MM == 100.0 and S.PLATE_FLOOR_FILE == "plate_floor.csv" and S.ORDER == "masks-first"
    from eval import realsession_score as RS
    assert RS.BOOT_B == 10000 and RS.BOOT_SEED == 20261203


def test_masks_list_names_the_saved_mask_folders_of_the_scored_cells(capsys):
    fetch, sess = REPO / "results/realsession/a3_tv_rehearsal/fetch", REPO / "results/realsession/a9_rehearsal/session"
    if not (fetch.is_dir() and (sess / "items.csv").is_file() and Path("/home/nate/Thesis/lidarsim_data/real2").is_dir()):
        pytest.skip("the rehearsal inputs (the sheets, the chain's result files, the two development scans) are not present")
    rc = S.main(["masks-list", "--fetch", str(fetch), "--items", str(sess / "items.csv"), "--scans", str(sess / "scans.csv"), "--scans-root", "/home/nate/Thesis/lidarsim_data/real2"])
    out = capsys.readouterr().out.split()
    assert rc == 0 and sorted(out) == ["root/runs/FROZEN1/real/20261017_212836_scan.masks", "root/runs/SEG/real/20261017_213105_scan.masks"]


def test_the_committed_rehearsal_matches_the_read_outs_the_reading_registered():
    f = REPO / "results/realsession/a9_rehearsal/support_items.csv"
    if not f.is_file():
        pytest.skip("results/realsession/a9_rehearsal not present")
    rows = list(csv.DictReader(open(f)))
    assert len(rows) == 4 and all(r["status_a9"] == "ok" and r["order"] == "masks-first" for r in rows)
    towel = [r for r in rows if r["plate_id"] == "P02"]
    plate = [r for r in rows if r["plate_id"] == "P01"]
    assert len(towel) == 2 and all(r["at_min"] == "True" and float(r["base_used_mm"]) == pytest.approx(5.0, abs=1e-6) for r in towel)       # the towel scan sits at the fit's floor
    assert all(r["at_min"] == "False" and float(r["base_used_mm"]) > 5.0 for r in plate) and all(r["measured_mm"] == "" and r["e1s_ml"] == "" for r in plate)      # the plate scan has no line
    assert all(float(r["measured_mm"]) == 0.0 and float(r["shift_mm"]) == pytest.approx(-5.0) and float(r["support_error_mm"]) == pytest.approx(5.0) for r in towel)
    assert all(float(r["slope_e1_ml_per_mm"]) < 0 and float(r["slope_e2_ml_per_mm"]) < 0 for r in rows)


# ------------------------------------------------------------------------------------------------------------------------------ review of 2026-12-06 (track MAIN/realsession A9, stage 2): each test below failed before its fix
def _fake_session(monkeypatch, rows, plates):
    """`main` without real sheets: the sheet validator and the readout are replaced by a synthetic session and the rows of the fake world."""
    monkeypatch.setattr(S, "_session_rows", lambda a: ({"scans": [{"plate_id": p} for p in plates]}, rows))


def _cli(sub, tmp_path, *extra, fetch="fetch"):
    return [sub, "--fetch", str(tmp_path / fetch), "--items", str(tmp_path / "items.csv"), "--scans", str(tmp_path / "scans.csv"), "--scans-root", str(tmp_path / "scans"), *extra]


def test_the_median_of_the_slope_range_is_the_median_for_an_even_number_of_items(tmp_path):
    scans, model, truths = _three_plates()
    rows = _world(model, truths)                                                                                              # six items: an even count
    _run_all(tmp_path, model, rows, None)
    res = S.write_tables(rows, tmp_path, None, [], "synthetic", "density", boot=100, seed=1)
    v = [x["slope_e1_pct_truth_per_mm"] for x in res["items"]]
    assert len(v) == 6
    line = next(ln for ln in (tmp_path / "SUPPORT.md").read_text().splitlines() if ln.startswith("One millimetre of base height changes E1"))
    assert f"median {np.median(v):+.2f}" in line, line                                                                          # the upper middle element (v[3]) is not the median


def test_the_expectation_iii_is_printed_without_plate_floor_csv_and_i_and_ii_only_with_it(tmp_path):
    scans, model, truths = _three_plates()
    rows = _world(model, truths)
    _run_all(tmp_path, model, rows, None)
    S.write_tables(rows, tmp_path, None, [], "synthetic", "density", boot=200, seed=1)
    md = (tmp_path / "SUPPORT.md").read_text()
    assert "## The expectation of A9 item 4 as numbers" in md, "(iii) needs no measurement: reading point 10 prints it in every SUPPORT.md"
    exp = md.split("## The expectation of A9 item 4 as numbers")[1]
    assert "(iii)" in exp and "items AT the floor" in exp and "E1s" in exp                                                    # (i) and (ii) are named as not produced
    assert "not produced" in exp and "no `plate_floor.csv`" in exp.lower()
    d = tmp_path / "with"
    _run_all(d, model, rows, {"P01": 0.0, "P02": 0.0})
    S.write_tables(rows, d, {"P01": 0.0, "P02": 0.0}, ["P03"], "synthetic", "density", boot=200, seed=1)
    md2 = (d / "SUPPORT.md").read_text()
    assert "mean signed error of E1s" in md2 and "mean signed error of E2s" in md2 and "items AT the floor" in md2
    assert md2.count("## The expectation of A9 item 4 as numbers") == 1


def test_the_distance_column_carries_its_registered_label(tmp_path):
    scans, model, truths = _three_plates()
    rows = _world(model, truths)
    _run_all(tmp_path, model, rows, None)
    S.write_tables(rows, tmp_path, None, [], "synthetic", "density", boot=100, seed=1)
    head = next(ln for ln in (tmp_path / "SUPPORT.md").read_text().splitlines() if ln.startswith("| scan | plate | mode | item | pipeline item | kind of base"))
    assert "(d) distance from the orbit centre (proxy for the plate centre), mm" in head                                        # reading point 6: labelled so wherever it is printed


def test_the_measured_support_tables_say_e1s_to_e4s_and_the_base_used_tables_say_e1_to_e4(tmp_path):
    scans, model, truths = _three_plates()
    rows = _world(model, truths)
    floors = {"P01": 0.0, "P02": 0.0}
    _run_all(tmp_path, model, rows, floors)
    S.write_tables(rows, tmp_path, floors, ["P03"], "synthetic", "density", boot=200, seed=1)
    md = (tmp_path / "SUPPORT.md").read_text()
    meas = md.split("### The A8 tables on the measured-support items")[1].split("### The same items at the base the pipeline used")[0]
    used = md.split("### The same items at the base the pipeline used")[1].split("## The expectation")[0]
    for lab in ("E1s plane closing", "E2s forced carve", "E3s blend, w = 0.75", "E4s blend, w = 0.5", "mean signed error E1s", "mean signed error E2s", "abs(E1s) - abs(E2s)"):
        assert lab in meas, lab
    assert "| E1 plane closing |" not in meas and "| E2 forced carve |" not in meas
    assert "E1 plane closing" in used and "E1s" not in used and "abs(E1) - abs(E2)" in used


# ---- plate_floor.csv: the header, a negative zero
def test_plate_floor_header_must_be_exactly_plate_id_mm_and_a_negative_zero_is_zero(tmp_path):
    with pytest.raises(S.PlateFloorError, match="first line must be the header") as e:
        S.read_plate_floor(_write(tmp_path, "Plate_ID,MM\nP02,3\n"), PLATES)                                                    # "different" is an error; a difference of case is not corrected
    assert "plate_id,mm" in str(e.value) and ":1:" in str(e.value)
    floors, _ = S.read_plate_floor(_write(tmp_path, "plate_id,mm\nP01,-0\nP02,+3\nP03,5.\n", "z.csv"), PLATES)
    assert floors == {"P01": 0.0, "P02": 3.0, "P03": 5.0} and str(floors["P01"]) == "0.0"


# ---- the command line: the optional file in every state (reading point 7)
def test_cli_without_plate_floor_csv_says_so_in_one_line_and_prints_a_to_d(tmp_path, monkeypatch, capsys):
    scans, model, truths = _three_plates()
    rows = _world(model, truths)
    _fake_session(monkeypatch, rows, ["C01", "E01", "P01", "P02", "P03"])
    out = tmp_path / "out"
    _run_all(out, model, rows, None)
    assert S.main(_cli("table", tmp_path, "--out", str(out), "--reference", "density", "--boot", "100")) == 0
    text = capsys.readouterr().out
    assert f"no {tmp_path / 'plate_floor.csv'}: (e) to (g) are not produced; (a) to (d) only" in text and "6 computed" in text
    assert "**No `plate_floor.csv`: (e) to (g) are not produced; (a) to (d) are printed alone.**" in (out / "SUPPORT.md").read_text()
    assert not (out / "a9_measured_arms_items.csv").exists()


def test_cli_a_plate_without_a_line_is_listed_not_an_error_and_a_plate_with_a_line_is_used(tmp_path, monkeypatch, capsys):
    scans, model, truths = _three_plates()
    rows = _world(model, truths)
    _fake_session(monkeypatch, rows, ["C01", "E01", "P01", "P02", "P03"])
    (tmp_path / "plate_floor.csv").write_text("plate_id,mm\nP01,0\nP02,0\n")
    out = tmp_path / "out"
    _run_all(out, model, rows, {"P01": 0.0, "P02": 0.0})
    assert S.main(_cli("table", tmp_path, "--out", str(out), "--reference", "density", "--boot", "100")) == 0
    text = capsys.readouterr().out
    assert "no line in plate_floor.csv for plate(s): C01, E01, P03 (their items get no (e) to (g))" in text
    items = {(x["plate_id"], x["item_id"]): x for x in csv.DictReader(open(out / "support_items.csv"))}
    assert items[("P01", "P01a")]["measured_status"] == "ok" and items[("P03", "P03a")]["measured_status"].startswith("not computed: no line for plate P03")
    assert "No line for: C01, E01, P03" in (out / "SUPPORT.md").read_text()


@pytest.mark.parametrize("body, line, needle", [("plate_id,mm\nP99,3\n", 2, "`P99` is not a plate of the session"), ("plate_id,mm\nP01,abc\n", 2, "`abc`"), ("plate_id,mm\nP01,-2\n", 2, "outside 0 to 100"),
                                                ("plate_id,mm\nP01,3\nP01,4\n", 3, "appears twice"), ("P01,3\n", 1, "first line must be the header")])
def test_cli_a_faulty_plate_floor_csv_stops_run_and_table_with_a_message_and_runs_nothing(tmp_path, monkeypatch, body, line, needle):
    scans, model, truths = _three_plates()
    rows = _world(model, truths)
    _fake_session(monkeypatch, rows, ["P01", "P02", "P03"])
    (tmp_path / "plate_floor.csv").write_text(body)
    called = []
    monkeypatch.setattr(S, "process_cell", lambda *a, **k: called.append(a))
    monkeypatch.setattr(S, "require_open3d", lambda: None)
    for sub, extra in (("table", ["--out", str(tmp_path / "t")]), ("run", ["--masks-root", str(tmp_path / "m"), "--out", str(tmp_path / "r")])):
        with pytest.raises(SystemExit) as e:                                                                                    # a clear stop, not a traceback of an exception class
            S.main(_cli(sub, tmp_path, *extra))
        msg = str(e.value)
        assert "FATAL" in msg and "plate_floor.csv" in msg and f"plate_floor.csv:{line}:" in msg and needle in msg, msg
    assert not called and not (tmp_path / "t").exists() and not (tmp_path / "r").exists()                                       # nothing was run, nothing was written


def test_cli_an_explicit_plate_floor_path_that_does_not_exist_is_an_error_and_an_existing_one_is_used(tmp_path, monkeypatch, capsys):
    scans, model, truths = _three_plates()
    rows = _world(model, truths)
    _fake_session(monkeypatch, rows, ["P01", "P02", "P03"])
    with pytest.raises(SystemExit, match="file not found"):
        S.main(_cli("table", tmp_path, "--out", str(tmp_path / "o"), "--plate-floor", str(tmp_path / "nope.csv")))
    other = tmp_path / "elsewhere.csv"
    other.write_text("plate_id,mm\nP02,0\n")
    out = tmp_path / "o2"
    _run_all(out, model, rows, {"P02": 0.0})
    assert S.main(_cli("table", tmp_path, "--out", str(out), "--plate-floor", str(other), "--boot", "100")) == 0
    assert "no line in plate_floor.csv for plate(s): P01, P03" in capsys.readouterr().out


def test_run_stops_before_any_run_when_open3d_is_missing(tmp_path, monkeypatch):
    scans, model, truths = _three_plates()
    _fake_session(monkeypatch, _world(model, truths), ["P01", "P02", "P03"])
    monkeypatch.setitem(__import__("sys").modules, "open3d", None)                                                            # `import open3d` raises ImportError
    called = []
    monkeypatch.setattr(S, "process_cell", lambda *a, **k: called.append(a))
    with pytest.raises(SystemExit, match="open3d"):
        S.main(_cli("run", tmp_path, "--masks-root", str(tmp_path / "m"), "--out", str(tmp_path / "r")))
    assert not called and not (tmp_path / "r").exists()


# ---- the staged one-cell root of a run, the floor boundary, ring planes, the flag per row
def test_stage_root_copies_the_result_file_links_the_masks_and_names_what_is_missing(tmp_path):
    root, masks = tmp_path / "fetch" / "root", tmp_path / "inputs" / "root"
    (root / "runs" / "SEG" / "real").mkdir(parents=True)
    (root / "runs" / "SEG" / "real" / "scanA.json").write_text('{"items": [1]}')
    (masks / "runs" / "SEG" / "real" / "scanA.masks").mkdir(parents=True)
    (masks / "runs" / "SEG" / "real" / "scanA.masks" / "instances.json").write_text("{}")
    st = S._stage_root(root, masks, "SEG", "real", "scanA", tmp_path / "stage")
    assert json.loads((st / "runs" / "SEG" / "real" / "scanA.json").read_text()) == {"items": [1]}
    assert (st / "runs" / "SEG" / "real" / "scanA.masks" / "instances.json").read_text() == "{}"                              # the link resolves to the saved masks
    assert S.find_set(root, "SEG", "scanA") == "real" and S.find_set(root, "FROZEN1", "scanA") is None and S.find_set(root, "SEG", "nope") is None
    with pytest.raises(RuntimeError, match="result file is absent"):
        S._stage_root(root, masks, "SEG", "real", "scanB", tmp_path / "stage2")
    (root / "runs" / "SEG" / "real" / "scanB.json").write_text("{}")
    with pytest.raises(RuntimeError, match="saved masks of the automatic run are not at"):
        S._stage_root(root, masks, "SEG", "real", "scanB", tmp_path / "stage3")


def test_the_floor_is_active_from_exactly_five_millimetres_of_band_median_and_a_ring_base_at_five_is_flagged(tmp_path):
    scans, model, truths = _three_plates()
    rows = _world(model, truths)
    for h, expect in ((5.0, True), (4.999, False), (12.0, True)):
        d = tmp_path / f"h{h}"
        _run_all(d, model, rows, None)
        for p in d.glob("runs/*/*.json"):
            rec = json.loads(p.read_text())
            rec["dish_surface"]["h_med_mm"] = h
            p.write_text(json.dumps(rec))
        res = S.write_tables(rows, d, None, [], "synthetic", "density", boot=100, seed=1)
        assert {x["floor_active"] for x in res["items"]} == {expect} and {x["band_median_mm"] for x in res["items"]} == {h}
    ring = {k: (5.0, e1, e2, k1, k2, "ring") for k, (b, e1, e2, k1, k2, kind) in model.items()}                                   # no dish surface: the item-local ring plane, base 5.000 mm
    rows_r = _world(ring, truths)
    d = tmp_path / "ring"
    _run_all(d, ring, rows_r, None)
    res = S.write_tables(rows_r, d, None, [], "synthetic", "density", boot=100, seed=1)
    assert {x["base_kind"] for x in res["items"]} == {"ring plane"} and all(x["at_min"] is True and x["base_used_mm"] == 5.0 for x in res["items"])      # A9.1 item 1: flag (b) by the same test
    assert all(x["slope_status"] == "ok" and x["slope_e1_ml_per_mm"] < 0 for x in res["items"])                                   # and the ring base is reached by the shift


def test_expectation_groups_rows_by_their_own_flag_and_applies_the_5_percent_and_above_zero_tests():
    def cell(e1, e2):
        mk = lambda est: None if est is None else {"est": est, "lo": est - 1, "hi": est + 1}                                      # noqa: E731
        return {"cells": {"masks-first/guided": {"arms": {"e1": {"signed_mean": mk(e1), "n_items": 2}, "e2": {"signed_mean": mk(e2), "n_items": 2}}},
                          "masks-first/free": {"arms": {"e1": {"signed_mean": None, "n_items": 0}, "e2": {"signed_mean": None, "n_items": 0}}}}}
    items = [{"mode": "guided", "plate_id": "P01", "item_id": "a", "status_a9": "ok", "err_e1_pct": -12.0, "at_min": True},
             {"mode": "guided", "plate_id": "P01", "item_id": "a", "status_a9": "ok", "err_e1_pct": 4.0, "at_min": False},                    # the same item, a scan whose base was above the floor
             {"mode": "guided", "plate_id": "P02", "item_id": "b", "status_a9": "ok", "err_e1_pct": -8.0, "at_min": True},
             {"mode": "guided", "plate_id": "P02", "item_id": "c", "status_a9": "ok", "err_e1_pct": 2.0, "at_min": False},
             {"mode": "guided", "plate_id": "P02", "item_id": "d", "status_a9": "failed", "err_e1_pct": 50.0, "at_min": True}]               # not computed: left out
    e = S.expectation(items, cell(4.9, 0.0), 200, 1)["guided"]
    assert e["e1s_within_5pct"] is True and e["e2s_above_0"] is False and e["e1_at_min"]["n"] == 2 and e["e1_not_at_min"]["n"] == 2
    assert e["e1_at_min"]["est"] == pytest.approx(-10.0) and e["e1_not_at_min"]["est"] == pytest.approx(3.0) and e["e1_at_min_below_0"] is True       # a row is in the group of ITS flag
    for est, within in ((5.0, True), (5.1, False), (-5.1, False), (-5.0, True), (0.0, True)):
        assert S.expectation(items, cell(est, 0.1), 50, 1)["guided"]["e1s_within_5pct"] is within
    assert S.expectation(items, cell(None, None), 50, 1)["guided"]["e1s_within_5pct"] is None
    assert S.expectation(items, cell(1.0, 0.1), 50, 1)["guided"]["e2s_above_0"] is True and S.expectation(items, cell(1.0, -0.1), 50, 1)["guided"]["e2s_above_0"] is False


# ---- pinned for the deliberate-defect run (tools.realsession_a9_mutants): behaviours that no test checked before
def test_an_error_record_is_kept_on_a_second_call_and_replaced_only_with_retry_errors(tmp_path):
    scans, model, truths = _three_plates()
    c = {c["scan"]: c for c in _cells(_world(model, truths))}["20260101_b"]
    calls: list = []

    def boom(cell, s):
        calls.append(s)
        raise RuntimeError("out of memory")
    S.process_cell(tmp_path, c, None, boom, log=lambda m: None)
    S.process_cell(tmp_path, c, None, boom, log=lambda m: None)                                                              # the record is kept: the run is not repeated
    assert calls == [0.0]
    S.process_cell(tmp_path, c, None, boom, retry_errors=True, log=lambda m: None)                                           # --retry-errors repeats it
    assert calls == [0.0, 0.0]


def test_run_record_guard_needs_the_shift_to_have_been_applied_exactly_once_per_shiftable_item():
    raw = {"items": [{"id": 1, "name": "a", "support_local": {"dish_dz_mm": 6.0}, "volume_ml": 1.0, "volume_plane_ml": 1.0, "volume_envelope_ml": 1.0},
                     {"id": 2, "name": "b", "support_local": {"dish_dz_mm": 7.0}, "volume_ml": 1.0, "volume_plane_ml": 1.0, "volume_envelope_ml": 1.0}],
           "support": {"dish_surface": {"mode": "flat", "status": "ok", "h_med_mm": 9.0}}}
    ok = lambda calls, curved=None: S.run_record({**raw, "support": {"dish_surface": {"mode": "flat", "h_med_mm": 9.0, "curved": curved}}}, {}, calls, "s", "SEG", 1.0, 1.0)["guard"]       # noqa: E731
    assert [ok(n)["ok"] for n in (0, 1, 2, 3)] == [False, False, True, False]                                                  # fewer planes than items is as much a failure as more
    assert ok(0, curved=True)["ok"] and ok(0, curved=True)["shiftable_items"] == 0                                              # a curved surface: no flat base, no plane is built
    assert S.run_record(raw, {}, 2, "s", "SEG", 1.0, 1.0)["items"][0]["ring_status"] is None


def test_a_free_scan_is_a_cell_of_the_seg_arm_and_a_guided_scan_one_of_frozen1():
    rows = [_row("P01", "s_g", "guided", "P01a", "kiwi", 1, 90.0, 80.0, 92.0, 100.0), _row("P02", "s_f", "free", "P02a", "kiwi", 1, 90.0, 80.0, 92.0, 100.0)]
    assert {c["scan"]: c["arm"] for c in S.cells_of(rows)} == {"s_g": "FROZEN1", "s_f": "SEG"}
    assert S.find_set(Path("/nonexistent"), "SEG", "s_f") is None


def test_cli_run_takes_every_nth_cell_for_a_shard_and_reports_the_counts(tmp_path, monkeypatch, capsys):
    scans, model, truths = _three_plates()
    rows = _world(model, truths)
    _fake_session(monkeypatch, rows, ["P01", "P02", "P03"])
    monkeypatch.setattr(S, "require_open3d", lambda: None)
    seen: list = []

    def fake_job(j):
        seen.append(j[0]["scan"])
        return {"scan": j[0]["scan"], "arm": j[0]["arm"], "identity": {"ok": j[0]["scan"] != "20260101_b"}, "runs": 3, "errors": 0}
    monkeypatch.setattr(S, "_cell_job", fake_job)
    names = [c["scan"] for c in S.cells_of(rows)]
    got = {}
    for k in range(3):
        seen.clear()
        assert S.main(_cli("run", tmp_path, "--masks-root", str(tmp_path / "m"), "--out", str(tmp_path / "r"), "--shard", str(k), "--nshards", "3")) == 0
        got[k] = list(seen)
    assert got == {0: [names[0]], 1: [names[1]], 2: [names[2]]}                                                                 # every nth cell, starting at the shard number
    out = capsys.readouterr().out
    assert "1 cells of 3 in this shard, 1 worker(s)" in out and "A9 run: 1 cells, 3 runs, 1 cell(s) with a failed identity gate or an error run" in out
    seen.clear()
    S.main(_cli("run", tmp_path, "--masks-root", str(tmp_path / "m"), "--out", str(tmp_path / "r")))
    assert seen == names                                                                                                       # no shard options: all cells


def test_cli_table_default_reference_is_displacement_and_masks_list_names_the_masks_of_scored_cells(tmp_path, monkeypatch, capsys):
    scans, model, truths = _three_plates()
    rows = _world(model, truths)
    _fake_session(monkeypatch, rows, ["P01", "P02", "P03"])
    out = tmp_path / "out"
    _run_all(out, model, rows, None)
    S.main(_cli("table", tmp_path, "--out", str(out), "--boot", "100"))
    md = (out / "SUPPORT.md").read_text()
    assert "REHEARSAL" not in md and json.loads((out / "support.json").read_text())["reference"] == "displacement"            # the session's default: displacement truth
    fetch = tmp_path / "fetch" / "root" / "runs"
    (fetch / "FROZEN1" / "real").mkdir(parents=True)
    (fetch / "FROZEN1" / "real" / "20260101_a.json").write_text("{}")                                                          # only the scan a has an automatic result file here
    capsys.readouterr()
    assert S.main(_cli("masks-list", tmp_path)) == 0
    cap = capsys.readouterr()
    assert cap.out.split() == ["root/runs/FROZEN1/real/20260101_a.masks"] and "no automatic result file for 20260101_b" in cap.err and "20260101_c" in cap.err


def test_run_meal_builds_an_items_base_plane_only_in_the_two_places_the_reading_names():
    """The guard of every run (planes built through `base_shift` = items whose base is shiftable) rests on foodscan/run_meal.py building the item's flat base in exactly two places: the dish-surface lift
    (`dzs > 0.001`, kind flat) and the item-local ring lift (`dz > 0` with no dish surface, A9.1 kind ring plane).  A change of that file (it is fingerprinted and must not change) would break the reading."""
    import re
    src = (REPO / "pipeline/foodscan/run_meal.py").read_text()
    assert len(re.findall(r"\bPlane\(", src)) == 2
    assert "iplane = Plane(plane.normal, plane.d - dz)" in src and "iplane = Plane(plane.normal, plane.d - dzs)" in src
    assert "if dz > 0:" in src and "elif dzs > 0.001:" in src and 'sinfo = {**(sinfo or {}), "dish_dz_mm": 1e3 * dzs}' in src and "if ring is not None and dsf is None" in src
    assert S.FLAT_MIN_MM == 1.0                                                                                                  # dzs > 0.001 m is a recorded dish_dz_mm above 1 mm


def test_the_note_says_why_an_item_has_a_fused_plane_or_a_ring_plane_as_its_base(tmp_path):
    assert S.base_note("flat", None, {"status": "ok"}) is None and S.base_note("curved surface", None, {}) is None
    assert S.base_note("fused plane", "fallback:ring 12 px / 1 views", {"status": "fallback:300 band points < 500"}) == "ring estimate: fallback:ring 12 px / 1 views"
    assert S.base_note("fused plane", None, {"status": "fallback:300 band points < 500"}) == "dish fit: fallback:300 band points < 500"
    assert S.base_note("fused plane", "ok", {"status": "ok"}) == "the dish lift under the item is at most 1 mm"                 # a ring lift below its noise threshold is 0 with status ok
    assert S.base_note("ring plane", "ok", {"status": "fallback:300 band points < 500"}) == "item-local ring estimate (no dish surface fitted: fallback:300 band points < 500)"
    scans, model, truths = _three_plates()
    model[("20260101_c", 2)] = (0.0, 240.0, 262.0, 5.5, 6.8, "fused")
    rows = _world(model, truths)
    _run_all(tmp_path, model, rows, None)
    for p in tmp_path.glob("runs/20260101_c__FROZEN1/s*.json"):
        rec = json.loads(p.read_text())
        rec["items"][1]["ring_status"] = "fallback:ring 12 px / 1 views"
        p.write_text(json.dumps(rec))
    res = S.write_tables(rows, tmp_path, None, [], "synthetic", "density", boot=100, seed=1)
    x = next(x for x in res["items"] if x["item_id"] == "P03b")
    assert x["base_kind"] == "fused plane" and x["base_note"] == "ring estimate: fallback:ring 12 px / 1 views" and next(y for y in res["items"] if y["item_id"] == "P03a")["base_note"] is None
    assert "ring estimate: fallback:ring 12 px / 1 views" in (tmp_path / "SUPPORT.md").read_text() and "base_note" in set(csv.DictReader(open(tmp_path / "support_items.csv")).fieldnames)
