"""Tests of tools.writeup_dataset_scenestyle: the scene-style parameters of the 21 older development plates (DATASET.md section 2.3, Table 10.10)."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from tools import writeup_dataset_scenestyle as ss

REPO = Path(__file__).resolve().parents[2]


def spec(style="home", square=3.6, sun=None, hand=None, rig=None, pbr=False, mat=None, dist=(), kind="plate"):
    return {"style": style, "container": {"kind": kind, "square": square}, "lighting": {"sun": sun, "hand": hand},
            "rig": rig, "table": {"pbr": {"dir": "x"}} if pbr else {"color": [0.5, 0.5, 0.5]}, "mat": mat,
            "distractors": [{"name": n} for n in dist]}


def test_features_read_the_keys_of_the_generator_spec():
    f = ss.features("s1", spec(sun={"gobo": {"kind": "mullion"}}, hand={"r": 0.1}, pbr=True, mat={"kind": "board"}, dist=("fork", "plate2")))
    assert f == {"scene": "s1", "style": "home", "plate_outline": "rounded square", "hard_key": "yes", "key_window_pattern": "yes", "hand_shadow": "yes",
                 "glass_pane_rig": "no", "table_surface": "photographed texture", "mat_under_plate": "board", "table_objects": 2, "second_dish": "yes"}
    g = ss.features("s2", spec(style="cafeteria", square=0.0, rig={"pane": [0.37, 0.35]}))
    assert (g["plate_outline"], g["hard_key"], g["key_window_pattern"], g["hand_shadow"], g["glass_pane_rig"], g["table_surface"], g["mat_under_plate"],
            g["table_objects"], g["second_dish"]) == ("round", "no", "no", "no", "yes", "plain colour", "none", 0, "no")


def test_a_sun_without_a_pattern_is_a_key_without_a_window_pattern():
    assert ss.features("s3", spec(sun={"gobo": None}))["key_window_pattern"] == "no"


def test_build_refuses_a_missing_specification_and_a_bowl(tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "a" / "spec.json").write_text(json.dumps(spec()))
    assert ss.build(tmp_path, ["a"])[0]["scene"] == "a"
    with pytest.raises(SystemExit):
        ss.build(tmp_path, ["a", "missing"])
    (tmp_path / "b").mkdir()
    (tmp_path / "b" / "spec.json").write_text(json.dumps(spec(kind="bowl")))
    with pytest.raises(SystemExit):
        ss.build(tmp_path, ["b"])


def test_the_committed_file_holds_the_plates_of_set_d_and_what_the_generator_forces():
    d = pd.read_csv(ss.OUT, dtype=str)
    assert list(d.columns) == ss.COLUMNS
    assert sorted(d["scene"]) == ss.plate_scenes() and len(d) == 21
    assert set(d["style"]) <= {"home", "cafeteria"}
    assert (d[d["glass_pane_rig"] == "yes"]["style"] == "cafeteria").all()                       # the rig exists only in the cafeteria style
    assert (d[d["glass_pane_rig"] == "yes"]["mat_under_plate"] == "none").all()                  # and replaces the mat under the plate
    assert (d[d["key_window_pattern"] == "yes"]["hard_key"] == "yes").all()
    assert set(d["table_objects"]) <= {"0", "1", "2", "3"}
