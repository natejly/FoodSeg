"""tools.realsession_a11_passmarks: the six pass marks of point 14 (ii) of the A11 reading on a SYNTHETIC rehearsal folder (two cells, four items, one plate with a measured height), and one planted error per mark."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import realsession_a11_passmarks as PM  # noqa: E402

CELLS = [("scanA", "ARM", "P01", None), ("scanB", "ARM", "P02", 0.0)]


def _e(k, pid, s=False):
    return 100.0 + 10 * k + pid + (7.0 if s else 0.0)


def _csv(path: Path, rows: list[dict]):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def _receipt():
    return {"files_opened_by_directory": {"/x/scans/s": 3, "/x/envs/thesis/lib": 2}, "refused": []}


def _make(tmp: Path) -> tuple[Path, Path]:
    run = tmp / "run"
    plan = {"amendment": "A11", "k_views": 12, "cells": [{"scan": s, "arm": a, "plate_id": p, "mode": "guided", "measured_mm": m, "items": [{"pred_item_id": 1, "pred_name": "a"}, {"pred_item_id": 2, "pred_name": "b"}]} for s, a, p, m in CELLS]}
    (run / "plan").mkdir(parents=True)
    (run / "plan" / "cells.json").write_text(json.dumps(plan))
    rows, cells, meshes, a9 = [], [], [], []
    for s, a, p, m in CELLS:
        stem = f"{s}__{a}"
        cd = run / "fetch_a11" / "cells" / stem
        cd.mkdir(parents=True)
        shifts = {"1": (-5.0 if m is not None else None), "2": (-5.0 if m is not None else None)}
        (cd / "cell.json").write_text(json.dumps({"scan": s, "arm": a, "shifts": shifts, "runs": {}, "audit": _receipt()}))
        for tag, shifted in (("+0.000", False), ("-5.000", True)):
            if shifted and m is None:
                continue
            (cd / f"run_s{tag}.json").write_text(json.dumps({"hull_error": None, "items": [{"id": pid, "volume_plane_ml": _e(1, pid, shifted), "volume_ml": _e(2, pid, shifted)} for pid in (1, 2)]}))
        for pid in (1, 2):
            (cd / f"views_i{pid}.json").write_text(json.dumps({"n": 12}))
        for kind in ("sil", "sam"):
            (run / "fetch_a11" / kind).mkdir(exist_ok=True)
            (run / "fetch_a11" / kind / f"{stem}.json").write_text(json.dumps({"scan": s, "items": {"1": {"why": "x"}}, "audit": _receipt()}))
        cells.append({"scan_folder": s, "arm": a, "plate_id": p, "mode": "guided", "items": 2, "identity_ok": "True", "max_rel_diff": 0.0, "why": ""})
        for pid in (1, 2):
            meshes.append({"scan_folder": s, "arm": a, "plate_id": p, "pred_item_id": pid, "pred_name": "a", "n_picked": 12, "n_meshes": 12, "why": ""})
            row = {"scan_folder": s, "arm": a, "pred_item_id": pid, "a11_why": ""}
            for i, arm in enumerate(PM.ARMS):
                k = int(arm[1]) if arm in ("e1", "e2", "e3", "e4") else 5 + i
                row[f"{arm}_ml"] = _e(k, pid)
                row[f"{arm}_s_ml"] = _e(k, pid, True) if m is not None else ""
            rows.append(row)
            a9.append({"scan_folder": s, "pred_item_id": pid, "status_a9": "ok", **{f"e{k}_ml": _e(k, pid) for k in (1, 2, 3, 4)}, **{f"e{k}s_ml": (_e(k, pid, True) if m is not None else "") for k in (1, 2, 3, 4)}})
    _csv(run / "a11_rows.csv", rows)
    _csv(run / "a11_cells.csv", cells)
    _csv(run / "a11_meshes.csv", meshes)
    (run / "a11.json").write_text(json.dumps({"plates_without_line": ["P01"]}))
    (run / "fetch_a11" / "COLLECT.json").write_text(json.dumps({"files": 13, "error_records": [], "finished": "x"}))
    _csv(tmp / "a9.csv", a9)
    return run, tmp / "a9.csv"


def _result(run: Path, a9: Path, tmp: Path) -> dict:
    return {m["mark"]: m["result"] for m in PM.write_all(run, a9, tmp / "out")}


def _edit_json(path: Path, fn):
    o = json.loads(path.read_text())
    fn(o)
    path.write_text(json.dumps(o))


def _edit_csv(path: Path, fn):
    rows = list(csv.DictReader(open(path, newline="")))
    fn(rows)
    _csv(path, rows)


def test_all_six_marks_pass_on_the_clean_folder_and_the_files_are_written(tmp_path):
    run, a9 = _make(tmp_path)
    res = _result(run, a9, tmp_path)
    assert res == {f"P{i}": "PASS" for i in range(1, 7)}
    out = tmp_path / "out"
    assert (out / "passmarks.csv").is_file() and (out / "PASSMARKS.md").read_text().count("**PASS**") == 6
    e = list(csv.DictReader(open(out / "e_vs_a9.csv")))
    assert len(e) == 4 * 8 + 4 * 4 and all(r["within_1e-3"] == "True" for r in e)                              # E1 to E4 and E1s to E4s from the rows (8 per item), E1, E2, E1s, E2s from the run records (4 per item)


@pytest.mark.parametrize("name, marks, plant", [
    ("an error key in a sil file", {"P1"}, lambda r: _edit_json(r / "fetch_a11/sil/scanA__ARM.json", lambda o: o.update(error="no usable cell record"))),
    ("a hull error in a run record", {"P1"}, lambda r: _edit_json(r / "fetch_a11/cells/scanB__ARM/run_s-5.000.json", lambda o: o.update(hull_error="boom"))),
    ("a missing sam file", {"P1", "P6"}, lambda r: (r / "fetch_a11/sam/scanB__ARM.json").unlink()),
    ("an error record listed by collect", {"P1"}, lambda r: _edit_json(r / "fetch_a11/COLLECT.json", lambda o: o.update(error_records=["x"]))),
    ("a failing identity gate", {"P2"}, lambda r: _edit_csv(r / "a11_cells.csv", lambda rows: rows[1].update(identity_ok="False"))),
    ("a cell without a gate row", {"P2"}, lambda r: _edit_csv(r / "a11_cells.csv", lambda rows: rows.pop())),
    ("11 picked views and no reason", {"P3"}, lambda r: _edit_csv(r / "a11_meshes.csv", lambda rows: rows[0].update(n_picked="11"))),
    ("2 meshes and no reason", {"P3"}, lambda r: _edit_csv(r / "a11_meshes.csv", lambda rows: rows[2].update(n_meshes="2"))),
    ("an arm without a value or a reason", {"P4"}, lambda r: _edit_csv(r / "a11_rows.csv", lambda rows: rows[0].update(s_fuse_ml=""))),
    ("an s value where the plate has no line", {"P4"}, lambda r: _edit_csv(r / "a11_rows.csv", lambda rows: rows[0].update(t1_s_ml="1.0"))),
    ("an s gap on a plate with a measured height", {"P4"}, lambda r: _edit_csv(r / "a11_rows.csv", lambda rows: rows[3].update(f_s_ml=""))),
    ("E2 off by 2e-3 relative", {"P5"}, lambda r: _edit_csv(r / "a11_rows.csv", lambda rows: rows[0].update(e2_ml=str(_e(2, 1) * 1.002)))),
    ("E3s empty on one side", {"P4", "P5"}, lambda r: _edit_csv(r / "a11_rows.csv", lambda rows: rows[2].update(e3_s_ml=""))),
    ("E1 of the run record off by 1 %", {"P5"}, lambda r: _edit_json(r / "fetch_a11/cells/scanA__ARM/run_s+0.000.json", lambda o: o["items"][0].update(volume_plane_ml=_e(1, 1) * 1.01))),
    ("a refused open in a receipt", {"P6"}, lambda r: _edit_json(r / "fetch_a11/sam/scanA__ARM.json", lambda o: o["audit"].update(refused=["/x/items.csv"]))),
    ("a result file without a receipt", {"P6"}, lambda r: _edit_json(r / "fetch_a11/sil/scanB__ARM.json", lambda o: o.pop("audit"))),
])
def test_one_planted_error_fails_exactly_its_marks(tmp_path, name, marks, plant):
    run, a9 = _make(tmp_path)
    plant(run)
    res = _result(run, a9, tmp_path)
    assert {m for m, v in res.items() if v == "FAIL"} == marks, (name, res)                                       # the marks the error touches, and no other


def test_a_counted_reason_and_a_small_difference_pass(tmp_path):
    run, a9 = _make(tmp_path)
    _edit_csv(run / "a11_meshes.csv", lambda rows: rows[0].update(n_meshes="2", why="fewer than 3 usable meshes"))
    _edit_csv(run / "a11_rows.csv", lambda rows: rows[0].update(s_fuse_ml="", a11_why="fewer than 3 usable meshes"))
    _edit_csv(run / "a11_rows.csv", lambda rows: rows[1].update(e2_ml=str(_e(2, 2) * 1.0005)))
    res = _result(run, a9, tmp_path)
    assert res == {f"P{i}": "PASS" for i in range(1, 7)}


def test_a_folder_without_the_plan_or_the_tables_fails_every_mark_it_needs_and_the_exit_status_is_1(tmp_path):
    run, a9 = _make(tmp_path)
    (run / "a11_rows.csv").unlink()
    res = _result(run, a9, tmp_path)
    assert res["P4"] == "FAIL" and res["P5"] == "FAIL" and res["P1"] == "PASS"
    assert PM.main(["--run", str(run), "--a9", str(a9), "--out", str(tmp_path / "o2")]) == 1
