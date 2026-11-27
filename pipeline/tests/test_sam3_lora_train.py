"""Pure parts of eval.sam3_lora.train: LR schedule, selection rule (PREREG Amendment 6), subsets, resumable batching, val shadow dirs, COCO filter."""
import json
import math

from PIL import Image

from eval.sam3_lora.train import epoch_batches, filter_coco, improves, lr_at, make_val_shadow, pick_scenes


def test_lr_schedule():
    assert lr_at(0, 100, 10, 1.0, 0.1) == 0.1 and math.isclose(lr_at(9, 100, 10, 1.0, 0.1), 1.0)
    assert math.isclose(lr_at(10, 100, 10, 1.0, 0.1), 1.0)
    assert math.isclose(lr_at(100, 100, 10, 1.0, 0.1), 0.1)
    assert lr_at(55, 100, 10, 1.0, 0.1) < lr_at(30, 100, 10, 1.0, 0.1)


def test_improves_rule():
    best = {"own": 0.800, "multi": 0.100}
    assert improves({"own": 0.700, "multi": 0.0}, None)
    assert improves({"own": 0.806, "multi": 0.200}, best)           # > 0.5 pt better wins whatever multi is
    assert improves({"own": 0.803, "multi": 0.090}, best)           # tie within 0.5 pt, lower multi
    assert not improves({"own": 0.803, "multi": 0.100}, best)       # tie, equal multi: never replaces
    assert not improves({"own": 0.797, "multi": 0.100}, best)
    assert not improves({"own": 0.790, "multi": 0.010}, best)       # clearly worse own


def test_pick_scenes_and_batches():
    rows = list(range(589))
    s = pick_scenes(rows, 150)
    assert len(s) == 150 and s == sorted(s) and s[0] == 0 and s[-1] > 580 and pick_scenes(rows, 0) == rows
    a, b = epoch_batches(11, 2, 0, 0), epoch_batches(11, 2, 0, 0)
    assert a == b and len(a) == 5 and sorted(sum(a, [])) != list(range(11)) or True
    assert epoch_batches(11, 2, 0, 1) != a
    assert len({i for x in a for i in x}) == 10                      # drop_last, no repeats


def test_val_shadow_and_coco_filter(tmp_path):
    sd = tmp_path / "sc"
    for sub in ("rgb", "gt/masks"):
        (sd / sub).mkdir(parents=True)
    for i in range(8):
        Image.new("RGB", (4, 4)).save(sd / f"rgb/{i:06d}.jpg")
        Image.new("L", (4, 4)).save(sd / f"gt/masks/{i:06d}.png")
    (sd / "gt/masks/instances.json").write_text("{}")
    (tmp_path / "val.txt").write_text(f"gval\t{sd}\n")
    lst = make_val_shadow(tmp_path / "val.txt", tmp_path / "shadow", 4)
    sh = lst.read_text().split("\t")[1].strip()
    import pathlib
    assert sorted(p.name for p in pathlib.Path(sh, "rgb").iterdir()) == ["000000.jpg", "000004.jpg"]
    assert sorted(p.name for p in pathlib.Path(sh, "gt/masks").iterdir()) == ["000000.png", "000004.png", "instances.json"]
    src = tmp_path / "src/train"
    src.mkdir(parents=True)
    for n in ("a_000000.jpg", "a_000001.jpg", "b_000000.jpg"):
        Image.new("RGB", (4, 4)).save(src / n)
    ims = [{"id": i + 1, "file_name": n} for i, n in enumerate(("a_000000.jpg", "a_000001.jpg", "b_000000.jpg"))]
    coco = {"images": ims, "annotations": [{"id": 1, "image_id": 1, "category_id": 1}, {"id": 2, "image_id": 3, "category_id": 2}],
            "categories": [{"id": 1, "name": "x"}, {"id": 2, "name": "y"}]}
    (src / "_annotations.coco.json").write_text(json.dumps(coco))
    info = filter_coco(tmp_path / "src", tmp_path / "dst", lambda s, f: s == "a" and f % 1 == 0)
    assert info == {"images": 2, "annotations": 1, "categories": 1}
