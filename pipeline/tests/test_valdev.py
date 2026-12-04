"""eval.valdev_prep / eval.valdev_kcal / eval.valdev_table (docs/VAL_DEV_TABLE.md): the frozen arms on the NON-sealed validation plate scenes (development set).
Synthetic fixtures only (no cluster data)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from eval import valdev_prep as VP  # noqa: E402

REPO = Path(__file__).resolve().parents[2]


# ------------------------------------------------------------------------------------------------------------------------ valdev_prep
def _gt(items=None):
    items = items if items is not None else [{"id": 1, "name": "kiwi", "volume_ml": 50.0, "mass_g": 40.0, "kcal": 20.0, "off_container": False},
                                             {"id": 2, "name": "falafel", "volume_ml": 60.0, "mass_g": 55.0, "kcal": 180.0, "off_container": False}]
    return {"items": items, "container": {"kind": "plate"}}


def _scan(d: Path, n: int, gt: dict, masks: bool = True) -> None:
    for sub in ("rgb", "depth", "conf", "smooth_depth"):
        (d / sub).mkdir(parents=True)
        for k in range(n):
            (d / sub / f"{k:06d}.x").write_bytes(b"0")
    (d / "frames.jsonl").write_text("".join(json.dumps({"index": k}) + "\n" for k in range(n)))
    (d / "meta.json").write_text("{}")
    (d / "gt.json").write_text(json.dumps(gt))
    (d / "gt" / "masks").mkdir(parents=True)
    (d / "gt" / "points.npz").write_bytes(b"0")
    if masks:
        for k in range(n):
            (d / "gt" / "masks" / f"{k:06d}.png").write_bytes(b"0")
        (d / "gt" / "masks" / "instances.json").write_text("{}")


def _layout(tmp: Path, sids=("s992200", "s993202"), t2_gt=None):
    for s in sids:
        _scan(tmp / "stock" / s, VP.N_STOCK, _gt())
        _scan(tmp / "t2" / s, VP.N_T2, t2_gt or _gt())
    ids = tmp / "ids.txt"
    ids.write_text("".join(f"{s}\n" for s in sids))
    out = VP.make_lists(sorted(sids), tmp / "stock", tmp / "t2", tmp / "lists")
    meta = {"scenes": {s: {"recipe": "v1"} for s in sids}, "items": {f"{s}:{i}": {"family": "x"} for s in sids for i in (1, 2)}}
    return ids, meta, out


def test_ids_must_be_validation_ids_and_never_a_confirm_scene(tmp_path):
    p = tmp_path / "ids.txt"
    p.write_text("s992200\ns993202\ns992201\n")
    assert VP.read_val_ids(p) == ["s992200", "s992201", "s993202"]
    for bad in ("s990001", "s994000", "s991000", "s930000", "s9922000", "s99220"):
        p.write_text(f"s992200\n{bad}\n")
        with pytest.raises(SystemExit, match="REFUSED"):
            VP.read_val_ids(p)
    p.write_text("s992200\ns992200\n")
    with pytest.raises(ValueError, match="duplicate"):
        VP.read_val_ids(p)


def test_lists_have_the_frz_all_format_and_the_same_scenes_in_the_same_order(tmp_path):
    ids, meta, h = _layout(tmp_path)
    t0 = (tmp_path / "lists" / "T0.txt").read_text().splitlines()
    t2 = (tmp_path / "lists" / "T2.txt").read_text().splitlines()
    assert t0 == [f"val\t{tmp_path}/stock/s992200", f"val\t{tmp_path}/stock/s993202"] and t2 == [f"val\t{tmp_path}/t2/s992200", f"val\t{tmp_path}/t2/s993202"]
    assert h["n"] == 2 and len(h["T0"]) == 64
    from eval import frozen_score as FS
    assert list(FS.read_list(tmp_path / "lists" / "T0.txt")) == ["s992200", "s993202"]            # the scorer reads them


def test_check_passes_on_a_good_layout(tmp_path):
    ids, meta, _ = _layout(tmp_path)
    r = VP.check(VP.read_val_ids(ids), tmp_path / "lists", meta)
    assert r["ok"] and r["n_scored_gt_items"] == 4 and not r["scenes_with_problems"]


def test_check_finds_each_kind_of_problem(tmp_path):
    ids, meta, _ = _layout(tmp_path)
    (tmp_path / "stock" / "s992200" / "rgb" / "000003.x").unlink()                                 # a missing frame
    (tmp_path / "t2" / "s993202" / "gt" / "masks" / "000031.png").unlink()                        # a missing per-frame GT mask (the GTM arms read them)
    r = VP.check(VP.read_val_ids(ids), tmp_path / "lists", meta)
    assert not r["ok"]
    assert any("rgb: 23 files" in p for p in r["scenes_with_problems"]["s992200"])
    assert any("gt/masks holds 31" in p for p in r["scenes_with_problems"]["s993202"])


def test_check_finds_a_different_truth_in_the_two_captures_and_a_missing_metadata_entry(tmp_path):
    other = _gt([{"id": 1, "name": "kiwi", "volume_ml": 51.0, "mass_g": 40.0, "kcal": 20.0, "off_container": False}, {"id": 2, "name": "falafel", "volume_ml": 60.0, "mass_g": 55.0, "kcal": 180.0, "off_container": False}])
    ids, meta, _ = _layout(tmp_path, t2_gt=other)
    r = VP.check(VP.read_val_ids(ids), tmp_path / "lists", meta)
    assert all(any("scored GT items differ" in p for p in v) for v in r["scenes_with_problems"].values())
    ids, meta, _ = _layout(tmp_path / "b")
    del meta["items"]["s992200:2"]
    r = VP.check(VP.read_val_ids(ids), tmp_path / "b" / "lists", meta)
    assert r["scenes_with_problems"]["s992200"] == ["scored GT item s992200:2 has no metadata entry"] and "s993202" not in r["scenes_with_problems"]


def test_check_refuses_lists_that_differ_from_the_ids(tmp_path):
    ids, meta, _ = _layout(tmp_path)
    r = VP.check(["s992200", "s993202", "s992999"], tmp_path / "lists", meta)
    assert not r["ok"] and r["top_level"] and "s992999" in r["scenes_with_problems"]


def test_meta_comes_from_the_val_summary_and_a_confirm_summary_is_refused():
    summ = {"set": "val", "scenes": {"s992200": {"recipe": "v1", "family_status": "seen_only", "any_mass_suspect": False, "any_mesh_in_old_pool": True, "identity_exact": True, "in_both_list": True,
                                                  "items": [{"id": 1, "mesh": "m1", "category": "Kiwi", "family": "Kiwi", "family_fresh": False, "mesh_in_old_pool": False, "mass_suspect": False, "volume_source": "mesh_weld"}]}}}
    m = VP.make_meta(["s992200"], summ)
    assert m["scenes"]["s992200"]["recipe"] == "v1" and m["scenes"]["s992200"]["family_fresh"] is False and m["items"]["s992200:1"]["family"] == "Kiwi" and m["items"]["s992200:1"]["mesh_in_old_pool"] is False
    with pytest.raises(SystemExit, match="REFUSED"):
        VP.make_meta(["s992200"], {**summ, "set": "confirm"})
    with pytest.raises(KeyError):
        VP.make_meta(["s992201"], summ)


def test_the_real_val_summary_and_list_give_a_complete_meta():
    summ_p, ids_p = REPO / "results" / "valcap" / "valcap_summary.json", REPO / "results" / "valcap" / "val_plates_both.txt"
    if not summ_p.exists():
        pytest.skip("results/valcap not present")
    ids = VP.read_val_ids(ids_p)
    meta = VP.make_meta(ids, json.loads(summ_p.read_text()))
    assert len(ids) == 95 and len(meta["scenes"]) == 95 and len(meta["items"]) == 381
    assert all(not v["family_fresh"] for v in meta["scenes"].values())                              # the val split has no fresh family (docs/VAL_CAPTURE.md section 0)
