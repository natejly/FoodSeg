"""The capture wrapper of eval.s3deasy_stock around the harness' run_cell, on STUB modules (no pipeline, no open3d): it must record the poses of the frames when the carve views are built, copy the work-directory files before
the run deletes them, save the captures, leave the return values untouched and restore every module attribute."""
from __future__ import annotations

import json
import sys
import types
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import s3deasy_stock as ST  # noqa: E402


class FakeFrame:
    def __init__(self, i, normal=True):
        self.index, self.tracking_state = i, "normal" if normal else "limited"
        self.T_cw = np.eye(4) * 1.0
        self.T_cw[:3, 3] = [i, 0.0, 0.0]


@pytest.fixture()
def stubs(monkeypatch):
    stub = types.ModuleType("foodscan.run_meal")
    stub.depth_views = lambda scan, *a, **k: ["views"]
    monkeypatch.setitem(sys.modules, "foodscan.run_meal", stub)
    import foodscan
    monkeypatch.setattr(foodscan, "run_meal", stub, raising=False)
    return stub


def test_capture_records_files_poses_and_restores(tmp_path, stubs, monkeypatch):
    from eval import voldial_run as VR
    from eval import volseg_run as V
    work = tmp_path / "work" / "tag" / "B" / "EASY_s998000"
    calls = []

    def fake_one_run(cell, sd, kw, workdir, want_budget, entry=None, hull=None):
        calls.append(kw)
        stubs.depth_views(types.SimpleNamespace(frames=[FakeFrame(0), FakeFrame(1, normal=False), FakeFrame(2)]))
        work.mkdir(parents=True, exist_ok=True)
        np.savez(work / "lift.npz", xyz=np.zeros((5, 3), np.float32), lift_label=np.arange(5))
        (work / "masks_sam").mkdir(exist_ok=True)
        Image.fromarray(np.zeros((4, 4), np.uint8)).save(work / "masks_sam" / "000000.png")
        (work / "masks_sam" / "instances.json").write_text("{}")
        V.shutil.rmtree(work, ignore_errors=True)                                      # what volseg_run.run_one does at its end
        rec = {"caps": [{"id": 1, "x": np.zeros(3)}], "cloud": (np.zeros((4, 3)), np.arange(4), types.SimpleNamespace(normal=np.array([0.0, 1.0, 0.0]), d=0.25))}
        return {"items": [{"id": 1, "volume_ml": 12.5, "support_local": {"dish_dz_mm": 9.0}}], "gt_match": {"items": {}}, "support": {"carve": {"used": True}}, "frames": 3, "volume": "auto"}, rec

    monkeypatch.setattr(VR, "_one_run", fake_one_run)
    before = (VR._one_run, stubs.depth_views, V.shutil)
    dest = tmp_path / "cap"
    with ST.Capture(dest) as cap:
        r, rec = VR._one_run(None, None, {"volume": "auto"}, tmp_path, True, hull=None)
        assert r["items"][0]["volume_ml"] == 12.5 and "caps" in rec                       # return values are the wrapped function's own
        r2, _ = VR._one_run(None, None, {"volume": "carve"}, tmp_path, True)
    info = cap.save()
    assert (VR._one_run, stubs.depth_views, V.shutil) == before                           # restored
    assert calls == [{"volume": "auto"}, {"volume": "carve"}]
    for n in (1, 2):
        d = dest / f"run{n}"
        assert (d / "lift.npz").exists() and (d / "masks_sam/000000.png").exists() and (d / "masks_sam/instances.json").exists()
        assert (d / "caps.npz").exists() and (d / "cloud.npz").exists() and (d / "poses.npz").exists() and (d / "run.json").exists()
    z = np.load(dest / "run1/poses.npz")
    assert list(z["index"]) == [0, 1, 2] and list(z["normal"]) == [True, False, True] and z["T_cw"].shape == (3, 4, 4) and z["T_cw"][2][0, 3] == 2.0
    c = np.load(dest / "run1/cloud.npz")
    assert c["xyz"].shape == (4, 3) and list(c["n"]) == [0.0, 1.0, 0.0] and float(c["d"]) == 0.25
    j = json.loads((dest / "run2/run.json").read_text())
    assert j["kw"] == {"volume": "carve"} and j["items"][0]["support_local"]["dish_dz_mm"] == 9.0
    assert info["runs"] == 2 and "run1/masks_sam" in info["files"] and "run2/poses.npz" in info["files"]


def test_a_failing_capture_never_stops_a_run(tmp_path, stubs, monkeypatch):
    from eval import voldial_run as VR
    from eval import volseg_run as V

    def fake_one_run(cell, sd, kw, workdir, want_budget, entry=None, hull=None):
        bad = tmp_path / "w"
        bad.mkdir(exist_ok=True)
        (bad / "lift.npz").write_bytes(b"not an npz")                                  # unreadable lift
        V.shutil.rmtree(bad, ignore_errors=True)
        return {"items": []}, {}

    monkeypatch.setattr(VR, "_one_run", fake_one_run)
    with ST.Capture(tmp_path / "cap") as cap:
        r, _ = VR._one_run(None, None, {}, tmp_path, False)
    assert r == {"items": []} and "capture_error" in cap.runs[0]
    cap.save()


def test_plain_and_cloud_helpers(tmp_path):
    assert ST._plain({"a": np.float32(1.5), "b": (1, 2), "c": np.zeros(100), "d": Path("/x")}) == {"a": 1.5, "b": [1, 2], "c": "<array (100,)>", "d": "/x"}
    ST.save_cloud(tmp_path / "c.npz", (np.ones((3, 3)), np.array([0, 1, 253]), types.SimpleNamespace(normal=np.array([0, 1.0, 0]), d=0.1)))
    z = np.load(tmp_path / "c.npz")
    assert z["label"].dtype == np.int16 and z["xyz"].dtype == np.float32
