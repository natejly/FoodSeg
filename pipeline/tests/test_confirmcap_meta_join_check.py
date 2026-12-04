from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import confirmcap_meta_join_check as K  # noqa: E402


def _item(i, mesh="m1", vs="mesh_weld", **kw):
    return {"id": i, "mesh": mesh, "family": "f", "family_fresh": True, "mesh_in_old_pool": False, "mass_suspect": False, "volume_source": vs, **kw}


def _gt(items):
    return [{"id": i, "asset_id": m} for i, m in items]


def test_check_scene_finds_every_kind_of_join_failure():
    sc = {"items": [_item(1, "a"), _item(2, "b", vs="mesh_repaired_meshfix")]}
    ok = {"stock": _gt([(1, "a"), (2, "b")]), "T2": _gt([(1, "a"), (2, "b")])}
    assert K.check_scene("s", sc, ok) == []
    assert any("asset_id 'x' != summary mesh 'a'" in p for p in K.check_scene("s", sc, {**ok, "T2": _gt([(1, "x"), (2, "b")])}))
    assert any("gt item ids" in p for p in K.check_scene("s", sc, {**ok, "stock": _gt([(1, "a")])}))
    assert any("volume_source" in p for p in K.check_scene("s", {"items": [_item(1, "a", vs="hull"), _item(2, "b")]}, ok))
    assert any("field volume_source missing" in p for p in K.check_scene("s", {"items": [_item(1, "a", vs=None), _item(2, "b")]}, ok))
    assert K.check_scene("s", None, ok) == ["scene missing from the summary"]


def test_run_and_cli(tmp_path):
    for cap in ("stock", "t2"):
        d = tmp_path / cap / "s1"
        d.mkdir(parents=True)
        (d / "gt.json").write_text(json.dumps({"items": _gt([(1, "a")])}))
    sm = {"scenes": {"s1": {"items": [_item(1, "a")]}}}
    (tmp_path / "s.json").write_text(json.dumps(sm))
    (tmp_path / "ids.txt").write_text("s1\n")
    assert K.main(["--ids", str(tmp_path / "ids.txt"), "--summary", str(tmp_path / "s.json"), "--stock-root", str(tmp_path / "stock"), "--t2-root", str(tmp_path / "t2"), "--out", str(tmp_path / "o.json")]) == 0
    assert json.loads((tmp_path / "o.json").read_text())["volume_source_items"] == {"mesh_weld": 1}
    sm["scenes"]["s1"]["items"][0]["mesh"] = "zzz"
    (tmp_path / "s.json").write_text(json.dumps(sm))
    assert K.main(["--ids", str(tmp_path / "ids.txt"), "--summary", str(tmp_path / "s.json"), "--stock-root", str(tmp_path / "stock"), "--t2-root", str(tmp_path / "t2"), "--out", str(tmp_path / "o.json")]) == 3
