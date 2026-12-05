"""tools.mf3_e2report (the numbers of the E2_near_plane diagnosis, MF3D EASY-single stage 2a): synthetic tables made by tools.mf3_e2diag from the three-frame scene of tests/test_valcap.py; no cluster."""
from __future__ import annotations

import csv
import gzip
import json
import sys
from pathlib import Path

import numpy as np
import pytest

TESTS = Path(__file__).resolve().parent
PIPE = TESTS.parent
sys.path.insert(0, str(PIPE))
sys.path.insert(0, str(TESTS))

pytest.importorskip("scipy")
from tools import mf3_e2diag as D                      # noqa: E402
from tools import mf3_e2report as R                    # noqa: E402
import test_valcap as TV                                # noqa: E402


def _lowring():
    return {"arm": "T6", "frames": [{"j": k, "slot": k, "ring": 0, "ring_el_deg": 15.0, "el_deg": 14.0 + k, "dist_m": 0.31, "raised_for_rim": True, "blocked_by": None, "dropped": False} for k in range(3)]}


def _put(root, cap, sid, fix_depth=False):
    scan, spec = TV._synthetic_scan(Path(root) / D.ARM_DIR[cap], sid)
    spec["lowring"] = _lowring() if cap == "T6" else {"el_deg": 20.0, "frames": []}
    if fix_depth:                                       # an accepted attempt: nothing closer than 0.30 m
        for i in range(3):
            np.full((TV.DH, TV.DW), 0.30, "<f4").tofile(scan / "gt" / "depth_clean" / f"{i:06d}.f32")
    sp = Path(root) / D.ARM_DIR[cap] / "specs" / sid / "spec.json"
    sp.parent.mkdir(parents=True, exist_ok=True)
    sp.write_text(json.dumps(spec))


def _world(tmp_path):
    root = tmp_path / "mf3d"
    (root / "state" / "done").mkdir(parents=True)
    (root / "state" / "done" / "s998001.json").write_text(json.dumps({"sid": "s998001", "attempt": 1}))
    for cap in ("T2", "T6"):
        _put(root, cap, "s998001", fix_depth=True)                       # accepted attempt 1
        _put(root / "rejected" / "s998001.a0", cap, "s998001")           # rejected attempt 0: frame 1 at 0.05 m from the bottle
    D.run_scan(root, tmp_path / "diag", log=lambda *_: None)
    # the chain's own QA records: E2 value and verdict per capture of every attempt (what e2_gate_values.tsv holds)
    rows = [("sid", "attempt", "label", "status", "depth_clean_min_m", "depth_noisy_min_m", "cam_to_gt_min_m", "failed", "source")]
    for att, v, fail in ((0, 0.05, True), (1, 0.30, False)):
        for lab in ("stock", "T2", "T6"):
            rows.append(("s998001", str(att), lab, "fail" if fail and lab != "stock" else "pass", str(v if lab != "stock" else 0.2), "0.1", "0.2", "E2_near_plane" if fail and lab != "stock" else "", "x"))
    qa = tmp_path / "qa.tsv"
    qa.write_text("\n".join("\t".join(r) for r in rows) + "\n")
    split = tmp_path / "split.tsv"
    split.write_text("category\tobject\tscene_id\tsplit\nkiwi\tkiwi_1\ts998001\tDEV\n")
    return root, qa, split


def test_num_med_stats_and_binomial_tail():
    assert R.num("0.5") == 0.5 and R.num("") is None and R.num(None) is None and R.num("nan") is None
    assert R.med([3, 1, 2]) == 2 and R.med([1, 2, 3, 4]) == 2.5 and R.med([]) is None
    assert R.stats([None, 1.0, 3.0]) == {"n": 2, "min": 1.0, "median": 2.0, "max": 3.0}
    assert R.binom_tail(4, 0, 0.3) == pytest.approx(1.0) and R.binom_tail(4, 4, 0.5) == pytest.approx(1 / 16) and R.binom_tail(16, 8, 0.5) == pytest.approx(0.598, abs=1e-3)


def test_report_numbers_on_a_synthetic_world(tmp_path):
    root, qa, split = _world(tmp_path)
    out = tmp_path / "out"
    res = R.report(tmp_path / "diag", qa, split, out)
    assert res["n_attempts"] == 2 and res["n_scenes"] == 1 and res["n_captures"] == 4 and res["n_frames"] == 12
    g = res["gate"]
    assert g["by_capture"]["T6"]["n_attempts"] == 2 and g["by_capture"]["T6"]["n_fail_e2"] == 1 and g["by_capture"]["T6"]["n_fail_accepted_attempts"] == 0
    assert g["crosscheck"]["n_compared"] == 4 and g["crosscheck"]["n_mismatch"] == 0 and g["crosscheck"]["n_missing_qa_record"] == 0
    assert g["failed_gate_sets_in_qa_records"] == {"T2:E2_near_plane": 1, "T6:E2_near_plane": 1}
    t6 = res["t6_failing"]
    assert t6["n_captures"] == 1 and t6["n_fail_frames"] == 1 and t6["fail_frames_by_ring"] == {"15": 1} and t6["captures_by_cause_of_deciding_frame"] == {"table_object:bottle": 1}
    assert t6["deciding_frame_index_range"] == [1, 1] and t6["cam_radius_m_of_deciding_frames"]["median"] == pytest.approx(0.30)
    assert res["near_frames_by_cause"]["T6"]["fail"] == {"table_object": 1} and res["near_frames_by_cause"]["T6"]["warn"] == {"food_item": 1}
    d = res["draw"]["T6"]
    assert d["fail_by_n_tall_table_objects"] == {"1": {"n": 2, "n_fail": 1}} and d["first_attempts"] == {"n": 1, "n_with_tall_table_object": 1, "n_fail": 1, "n_fail_with_tall": 1, "n_fail_without_tall": 0}
    assert d["fail_without_tall_table_object"] == [] and d["tall_table_objects"]["n_instances"] == 2 and d["tall_table_objects"]["by_name"] == {"bottle": 2}
    p = res["persistence"]
    assert p["scenes_with_two_or_more_attempts"] == 1 and p["elevation_jitter_max_abs_difference_deg_between_attempts"] == 0.0
    assert p["first_attempts"] == {"n": 1, "n_rejected_by_e2": 1, "rate": 1.0} and p["second_attempts"]["n"] == 1 and p["second_attempts"]["rate"] == 0.0
    assert p["p_all_four_further_attempts_fail_if_rate_is_first_attempt_rate"] == 1.0 and p["p_all_four_further_attempts_fail_if_rate_is_second_attempt_rate"] == 0.0
    assert res["object"]["n_first_attempts"] == 1 and res["object"]["n_failed_t2_or_t6"] == 1 and res["object"]["n_passed"] == 0
    rows = list(csv.DictReader(open(out / "t6_failing_captures.tsv"), delimiter="\t"))
    assert len(rows) == 1 and rows[0]["sid"] == "s998001" and rows[0]["attempt"] == "0" and rows[0]["cause"] == "table_object" and rows[0]["object"] == "bottle" and rows[0]["ring"] == "15"
    sc = list(csv.DictReader(open(out / "scene_attempts.tsv"), delimiter="\t"))
    assert {(r["sid"], r["attempt"], r["cap"]) for r in sc} == {("s998001", a, c) for a in ("0", "1") for c in ("T2", "T6")} and all(r["split"] == "DEV" and r["category"] == "kiwi" for r in sc)
    assert json.loads((out / "diagnosis.json").read_text())["n_attempts"] == 2 and (out / "rings_summary.tsv").exists() and (out / "t2_failing_captures.tsv").exists()


def test_a_qa_record_that_disagrees_is_counted_as_a_mismatch(tmp_path):
    root, qa, split = _world(tmp_path)
    txt = qa.read_text().replace("s998001\t0\tT6\tfail\t0.05", "s998001\t0\tT6\tfail\t0.0700")
    qa.write_text(txt)
    res = R.report(tmp_path / "diag", qa, split, tmp_path / "out")
    assert res["gate"]["crosscheck"]["n_mismatch"] == 1 and "s998001 a0 T6" in res["gate"]["crosscheck"]["mismatches"][0]
    # a verdict that disagrees with the tool's threshold counts too
    root, qa, split = _world(tmp_path / "b")
    qa.write_text(qa.read_text().replace("T6\tfail\t0.05\t0.1\t0.2\tE2_near_plane", "T6\tfail\t0.05\t0.1\t0.2\tF3_depth_vs_clean"))
    assert R.report(tmp_path / "b" / "diag", qa, split, tmp_path / "b" / "out")["gate"]["crosscheck"]["n_mismatch"] == 1


def test_gzip_tables_are_read(tmp_path):
    root, qa, split = _world(tmp_path)
    src = tmp_path / "diag" / "frames_all.tsv"
    with open(src, "rb") as f, gzip.open(str(src) + ".gz", "wb") as g:
        g.write(f.read())
    src.unlink()
    assert R.report(tmp_path / "diag", qa, split, tmp_path / "out")["n_frames"] == 12
    assert R.main(["--in", str(tmp_path / "diag"), "--gate-values", str(qa), "--split", str(split), "--out", str(tmp_path / "out2")]) == 0
