"""tools.mf3_e2diag (MF3D EASY-single stage 2a, the E2_near_plane diagnosis): synthetic scans only (the three-frame scene of tests/test_valcap.py), no cluster, no real scene, no render."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pytest

TESTS = Path(__file__).resolve().parent
PIPE = TESTS.parent
sys.path.insert(0, str(PIPE))
sys.path.insert(0, str(TESTS))

pytest.importorskip("scipy")
from tools import mf3_e2diag as D                      # noqa: E402
import test_valcap as TV                                # noqa: E402  (the synthetic scan fixture)


def _tsv(p):
    with open(p) as f:
        return list(csv.DictReader(f, delimiter="\t"))


def _put_capture(root, cap, sid, n_frames=3, lowring=None):
    scan, spec = TV._synthetic_scan(Path(root) / D.ARM_DIR[cap], sid, n_frames=n_frames)
    if lowring is not None:
        spec["lowring"] = lowring
    sp = Path(root) / D.ARM_DIR[cap] / "specs" / sid / "spec.json"
    sp.parent.mkdir(parents=True, exist_ok=True)
    sp.write_text(json.dumps(spec))
    return scan, spec


def test_find_attempts_reads_the_done_marker_and_the_rejected_dirs(tmp_path):
    root = tmp_path / "mf3d"
    (root / "state" / "done").mkdir(parents=True)
    (root / "state" / "done" / "s998000.json").write_text(json.dumps({"sid": "s998000", "attempt": 1}))
    for name in ("s998000.a0", "s998001.a0", "s998001.a1", "s998001.a1.1764900000", "notes", "s99.a0"):
        (root / "rejected" / name).mkdir(parents=True)
    got = D.find_attempts(root)
    assert [(a["sid"], a["attempt"], a["accepted"]) for a in got] == [("s998000", 1, True), ("s998000", 0, False), ("s998001", 0, False), ("s998001", 1, False), ("s998001", 1, False)]
    assert got[0]["base"] == root and got[1]["base"] == root / "rejected" / "s998000.a0"
    assert [(a["sid"], a["attempt"]) for a in D.find_attempts(root, ["s998001"])] == [("s998001", 0), ("s998001", 1), ("s998001", 1)]
    assert D.find_attempts(tmp_path / "nowhere") == []
    scan, spec_p = D.capture_paths(got[1], "T6")
    assert scan == root / "rejected" / "s998000.a0" / "T6" / "scans" / "s998000" and spec_p == root / "rejected" / "s998000.a0" / "T6" / "specs" / "s998000" / "spec.json"
    assert D.capture_paths(got[0], "T0")[0] == root / "gen" / "scans" / "s998000"


def test_frame_meta_names_the_rings_and_marks_the_stock_frames():
    frames = [{"j": k, "slot": k, "ring": 0 if k < 2 else 4, "ring_el_deg": 15.0 if k < 2 else None, "el_deg": 14.0 + k, "dist_m": 0.3 + 0.01 * k, "raised_for_rim": k == 0, "blocked_by": "mug" if k == 1 else None, "dropped": False}
              for k in range(4)] + [{"j": 4, "slot": None, "dropped": True, "ring": 4}]
    m6 = D.frame_meta({"lowring": {"frames": frames}}, "T6", 4)
    assert [m6[i]["ring"] for i in range(4)] == ["15", "15", "top", "top"] and m6[1]["blocked_by"] == "mug" and m6[0]["raised"] is True and m6[3]["el_deg"] == pytest.approx(17.0)
    assert m6[2]["ring_el_deg"] is None and m6[0]["ring_el_deg"] == 15.0
    lr = {"el_deg": 20.0, "frames": [{"slot": 24 + k, "el_deg": 19.0 + k, "dist_m": 0.31, "raised_for_rim": True, "blocked_by": None, "dropped": False} for k in range(2)]}
    m2 = D.frame_meta({"lowring": lr}, "T2", 26)
    assert [m2[i]["ring"] for i in (0, 23, 24, 25)] == ["stock", "stock", "low", "low"] and m2[24]["ring_el_deg"] == 20.0 and m2[25]["el_deg"] == pytest.approx(20.0)
    assert D.frame_meta({}, "T6", 2)[0]["ring"] == "" and D.frame_meta(None, "T2", 2)[0]["ring"] == "stock"


def test_level_thresholds_are_the_gates_own():
    from synth import qa_geom
    assert D.FAIL_M == qa_geom.GEOM_THRESH["E2_near_m"]["fail"] and D.WARN_M == qa_geom.GEOM_THRESH["E2_near_m"]["warn"]
    assert [D.level_of(x) for x in (None, 0.0599, 0.06, 0.0999, 0.10, 0.3)] == ["na", "fail", "warn", "warn", "ok", "ok"]


def test_scan_capture_rows_of_the_synthetic_scene(tmp_path):
    scan, spec = _put_capture(tmp_path, "T6", "s998001")
    a = {"sid": "s998001", "attempt": 0, "accepted": False, "base": tmp_path}
    r = D.scan_capture(a, "T6", scan, spec)
    fr = {x["frame"]: x for x in r["frames"]}
    assert sorted(fr) == [0, 1, 2] and fr[0]["level"] == "ok" and fr[0].get("cause") is None
    assert fr[1]["level"] == "fail" and fr[1]["cause"] == "table_object" and fr[1]["obj_name"] == "bottle" and fr[1]["min_depth_m"] == pytest.approx(0.05, abs=1e-6)
    assert fr[2]["level"] == "warn" and fr[2]["cause"] == "food_item" and fr[2]["obj_name"] == "kiwi"
    assert fr[1]["cam_height_m"] == pytest.approx(0.12) and fr[1]["cam_radius_m"] == pytest.approx(0.30)
    at = r["attempt"]
    assert at["gate_fail"] == 1 and at["deciding_frame"] == 1 and at["deciding_cause"] == "table_object" and at["deciding_object"] == "bottle" and at["n_fail_frames"] == 1 and at["n_warn_frames"] == 1
    assert at["n_frames"] == 3 and at["item_name"] == "kiwi" and at["dish_kind"] == "plate" and at["dish_R_m"] == pytest.approx(0.12) and at["n_distractors"] == 1
    assert at["min_cam_to_food_m"] is not None and at["min_cam_to_dish_m"] is not None and at["min_cam_to_table_m"] is not None and at["min_cam_to_distractor_m"] is not None
    assert at["min_cam_to_distractor_m"] < 0.2 and at["min_cam_to_dish_m"] > 0.1                      # the bottle's samples were placed 5 cm in front of the camera of frame 1
    assert len(r["distractors"]) == 1 and r["distractors"][0]["name"] == "bottle" and r["distractors"][0]["radius_m"] == pytest.approx(0.25) and r["distractors"][0]["glass"] is True
    assert r["distractors"][0]["min_cam_dist_m"] == pytest.approx(0.05, abs=0.01) and r["distractors"][0]["min_cam_xy_m"] is not None
    assert sum(x["n_frames"] for x in r["rings"]) == 3 and r["rings"][0]["n_below_006"] == 1 and r["rings"][0]["n_below_010"] == 2 and r["rings"][0]["min_depth_m"] == pytest.approx(0.05, abs=1e-6)


def test_run_scan_over_a_root_writes_the_four_tables_and_reports_missing_captures(tmp_path):
    root = tmp_path / "mf3d"
    (root / "state" / "done").mkdir(parents=True)
    (root / "state" / "done" / "s998001.json").write_text(json.dumps({"sid": "s998001", "attempt": 1}))
    for cap in ("T2", "T6"):
        _put_capture(root, cap, "s998001")
    rej = root / "rejected" / "s998001.a0"
    _put_capture(rej, "T6", "s998001")                                  # a rejected attempt with a T6 capture only: its T2 is missing, not an error
    meta = D.run_scan(root, tmp_path / "diag", log=lambda *_: None)
    assert meta["n_attempts"] == 2 and meta["missing"] == ["s998001 a0 T2"] and meta["errors"] == [] and meta["n_attempt_rows"] == 3 and meta["n_frame_rows"] == 9
    A = _tsv(tmp_path / "diag" / "attempts.tsv")
    assert [(x["sid"], x["attempt"], x["accepted"], x["cap"], x["gate_fail"]) for x in A] == [("s998001", "1", "1", "T2", "1"), ("s998001", "1", "1", "T6", "1"), ("s998001", "0", "0", "T6", "1")]
    assert list(A[0].keys()) == D.ATTEMPT_COLS and len(_tsv(tmp_path / "diag" / "frames_all.tsv")) == 9 and len(_tsv(tmp_path / "diag" / "distractors.tsv")) == 3
    assert json.loads((tmp_path / "diag" / "meta.json").read_text())["n_attempts"] == 2
    assert [x["sid"] for x in _tsv(tmp_path / "diag" / "rings.tsv")][0] == "s998001"
    only = D.run_scan(root, tmp_path / "diag2", sids=["s998999"], log=lambda *_: None)
    assert only["n_attempts"] == 0 and len(_tsv(tmp_path / "diag2" / "attempts.tsv")) == 0


def test_a_capture_whose_pose_count_differs_from_the_frame_count_is_an_error_not_a_row(tmp_path):
    root = tmp_path / "mf3d"
    (root / "state" / "done").mkdir(parents=True)
    (root / "state" / "done" / "s998001.json").write_text(json.dumps({"sid": "s998001", "attempt": 0}))
    scan, spec = _put_capture(root, "T6", "s998001")
    spec["camera"]["c2w"] = spec["camera"]["c2w"][:2]
    (root / "T6" / "specs" / "s998001" / "spec.json").write_text(json.dumps(spec))
    meta = D.run_scan(root, tmp_path / "diag", captures=("T6",), log=lambda *_: None)
    assert meta["n_attempt_rows"] == 0 and len(meta["errors"]) == 1 and "2 spec poses but 3 frames" in meta["errors"][0]
    assert D.main(["scan", "--root", str(root), "--out", str(tmp_path / "diag3"), "--captures", "T6"]) == 1
