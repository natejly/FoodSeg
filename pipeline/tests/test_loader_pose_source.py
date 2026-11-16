"""Scan(poses="auto") picks depth odometry for front-camera scans (meta poseSource "none"), ARKit otherwise."""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from foodscan.loader import Scan  # noqa: E402

ROW = {"index": 0, "timestamp": 0.0, "trackingState": "normal",
       "intrinsics": [[500, 0, 320], [0, 500, 240], [0, 0, 1]],
       "transform": [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]],
       "imageWidth": 1280, "imageHeight": 960, "depthWidth": 640, "depthHeight": 480}


def _pose_source(meta: dict, monkeypatch) -> str:
    monkeypatch.setattr(Scan, "_use_odometry", lambda self: None)  # the refinement itself needs real depth
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "meta.json").write_text(json.dumps(meta))
        (Path(d) / "frames.jsonl").write_text("".join(json.dumps({**ROW, "index": i, "timestamp": i / 15}) + "\n" for i in range(6)))  # arkit_runaway needs >= run rows
        return Scan(d).pose_source


def test_front_camera_uses_odometry(monkeypatch):
    assert _pose_source({"poseSource": "none", "depthSource": "truedepth"}, monkeypatch) == "odometry"


def test_arkit_and_old_scans_keep_arkit(monkeypatch):
    assert _pose_source({"poseSource": "arkit"}, monkeypatch) == "arkit"
    assert _pose_source({}, monkeypatch) == "arkit"
