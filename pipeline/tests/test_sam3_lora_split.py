import pytest

from eval.sam3_lora import split_check as sc


def _w(tmp, name, rows):
    p = tmp / name
    p.write_text("".join(f"{t}\t/x/{t}/{n}\n" for t, n in rows))
    return p


def _rec(scene, asset=None, template=None, proc=None):
    items = [{"asset": asset, "source": None, "name": "a", "kind": None}] if asset else []
    if proc:
        items.append({"asset": None, "source": "procedural_piece", "name": proc, "kind": None})
    return {"scene": scene, "items": items, "template": template}


def test_dev_removed_from_train(tmp_path):
    allp = _w(tmp_path, "all.txt", [("gtrain", "s1"), ("gtrain", "s2"), ("v3train", "s3"), ("gval", "s4"), ("v3val", "s5"), ("nvtrain", "s1")])
    dev = _w(tmp_path, "dev.txt", [("gtrain", "s2"), ("v3val", "s5")])
    train = sc.build_train_list(allp, dev)
    assert not set(train) & {"gtrain/s2", "v3val/s5"}
    assert set(train) == {"gtrain/s1", "v3train/s3", "nvtrain/s1"}      # same name in another set is a different scene
    assert "gval/s4" not in train                                       # validation fold excluded


def test_scene_overlap_raises():
    with pytest.raises(sc.LeakageError):
        sc.check(["a"], [], ["a"], [])


def test_asset_overlap_with_test_raises():
    inv = {"a": _rec("a", asset="m1"), "t": _rec("t", asset="m1")}
    with pytest.raises(sc.LeakageError):
        sc.check(["a"], [], [], ["t"], inv=inv)
    inv = {"a": _rec("a", proc="x"), "t": _rec("t", proc="x")}
    with pytest.raises(sc.LeakageError):
        sc.check(["a"], [], [], ["t"], inv=inv)
    inv = {"a": _rec("a", template="T"), "t": _rec("t", template="T")}
    with pytest.raises(sc.LeakageError):
        sc.check(["a"], [], [], ["t"], inv=inv)


def test_dev_asset_overlap_reported_not_raised():
    inv = {"a": _rec("a", asset="m1"), "d": _rec("d", asset="m1"), "t": _rec("t", asset="m2")}
    r = sc.check(["a"], [], ["d"], ["t"], inv=inv)
    assert r["dev_train_mesh_overlap"] == 1 and r["test_train_mesh_overlap"] == 0
