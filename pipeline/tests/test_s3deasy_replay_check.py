"""The replay identity check (tools.s3deasy_replay_check) on synthetic cell JSONs and round-1 rows."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import s3deasy_replay_check as RC  # noqa: E402


def r1_rows():
    return pd.DataFrame([
        {"scene": "s1", "item_id": 1, "capture": "T0", "sensor": "ip", "rung": "B", "masks": "sam", "knob": "stock", "v_stock": 100.0, "v_carve": 101.0, "v_plane": 90.0, "v_env": 120.0, "true_vol_ml": 95.0, "scored": True, "gt_id": 1.0},
        {"scene": "s1", "item_id": 2, "capture": "T0", "sensor": "ip", "rung": "B", "masks": "sam", "knob": "stock", "v_stock": 5.0, "v_carve": 5.0, "v_plane": 4.0, "v_env": 6.0, "true_vol_ml": float("nan"), "scored": False, "gt_id": float("nan")},
    ])


def cell(v_stock=100.0, drop_phantom=False, scored2=False):
    rows = [{"item_id": 1, "v_stock": v_stock, "v_carve": 101.0, "v_plane": 90.0, "v_env": 120.0, "true_vol_ml": 95.0, "scored": True, "gt_ids": [1]}]
    if not drop_phantom:
        rows.append({"item_id": 2, "v_stock": 5.0, "v_carve": 5.0, "v_plane": 4.0, "v_env": 6.0, "true_vol_ml": None, "scored": scored2, "gt_ids": []})
    return {"scene": "s1", "capture": "T0", "sensor": "ip", "rung": "B", "masks": "sam", "knob": "stock", "rows": rows}


def test_identical_replay_passes(tmp_path):
    (tmp_path / "s1.json").write_text(json.dumps(cell()))
    r = RC.compare(tmp_path, r1_rows())
    assert r["ok"] and r["cells"] == 1 and r["rows"] == 2 and r["max_abs_diff_ml"] == 0.0


def test_a_volume_difference_and_a_missing_row_fail(tmp_path):
    (tmp_path / "s1.json").write_text(json.dumps(cell(v_stock=100.001)))
    r = RC.compare(tmp_path, r1_rows())
    assert not r["ok"] and r["mismatch"][0]["item_id"] == 1 and r["max_abs_diff_ml"] > 1e-4
    (tmp_path / "s1.json").write_text(json.dumps(cell(drop_phantom=True)))
    r = RC.compare(tmp_path, r1_rows())
    assert not r["ok"] and r["missing_in_replay"] == [["s1", 2]]


def test_scored_flag_mismatch_and_error_cells_fail(tmp_path):
    (tmp_path / "s1.json").write_text(json.dumps(cell(scored2=True)))
    assert RC.compare(tmp_path, r1_rows())["id_mismatch"]
    (tmp_path / "s1.json").write_text(json.dumps({"scene": "s1", "error": "boom"}))
    assert not RC.compare(tmp_path, r1_rows())["ok"]
