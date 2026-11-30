import json

import numpy as np

from foodscan import naming_variants as nv


def _fake(monkeypatch, reply):
    monkeypatch.setattr(nv, "_ask", lambda frames, text, schema, temp=0.0, n=1, multiview=True: [reply(text, n) for _ in range(n)])


def test_top3_keeps_alts_and_top1(monkeypatch):
    _fake(monkeypatch, lambda t, n: json.dumps({"items": [{"name": "Toast With Jam", "alternatives": ["bread", "jam sandwich"], "container": "plate"}]}))
    r = nv.name_variant([np.zeros((8, 8, 3), np.uint8)] * 3, "top3")
    assert [i["name"] for i in r["items"]] == ["toast with jam"] and r["alts"]["toast with jam"] == ["bread", "jam sandwich"] and r["calls"] == 4


def test_gcrop_boxes_then_names(monkeypatch):
    def reply(t, n):
        return json.dumps({"items": [{"bbox_2d": [0, 0, 500, 500]}, {"bbox_2d": [500, 500, 520, 520]}]}) if "Locate" in t else json.dumps({"items": [{"name": "dal"}]})
    _fake(monkeypatch, reply)
    r = nv.name_variant([np.zeros((100, 100, 3), np.uint8)] * 3, "gcrop")
    assert [i["name"] for i in r["items"]] == ["dal"] and r["calls"] == 2        # tiny box dropped


def test_gcrop_no_box_falls_back(monkeypatch):
    _fake(monkeypatch, lambda t, n: json.dumps({"items": []}))
    monkeypatch.setattr(nv.naming, "name_scan", lambda *a, **k: [{"name": "rice"}])
    assert nv.name_variant([np.zeros((10, 10, 3), np.uint8)] * 3, "gcrop")["fallback"]


def test_bad_json_is_empty_answer():
    assert nv._items("not json") == [] and nv._items('{"items": [{"name": " "}]}') == []
