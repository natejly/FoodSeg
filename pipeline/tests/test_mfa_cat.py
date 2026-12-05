"""eval.mfa_cat: tables clustered by food category (track MAIN/mf3d-arms).  Fixtures: the committed validation-run rows (results/frozen/val, 95 plate scenes) trimmed to a few scenes and labelled with a made-up category;
the statistics are the scorer's own, so the point values must equal the scene-clustered ones and only the intervals may change."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from eval import frozen_score as FS  # noqa: E402
from eval import mfa_cat as MC  # noqa: E402

VAL = Path(__file__).resolve().parents[2] / "results" / "frozen" / "val"
pytestmark = pytest.mark.skipif(not (VAL / "rows_items.csv").exists(), reason="validation rows not present")


def _trim(tmp: Path, n_scenes: int = 8):
    scenes = sorted({r["scene"] for r in FS.read_csv(VAL / "rows_items.csv")})[:n_scenes]
    keep = set(scenes)
    for name in ("rows_items.csv", "rows_scenes.csv", "kcal_inputs.csv", "kcal_scenes.csv"):
        with open(VAL / name, newline="") as f:
            rd = csv.DictReader(f)
            rows = [r for r in rd if r["scene"] in keep]
            hdr = rd.fieldnames
        with open(tmp / name, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=hdr)
            w.writeheader()
            w.writerows(rows)
    cmap = {s: f"cat{i % 3}" for i, s in enumerate(scenes)}              # 3 categories over 8 scenes
    return scenes, cmap


def test_relabel_keeps_every_point_value_and_changes_only_the_clusters(tmp_path):
    src, out = tmp_path / "src", tmp_path / "cat"
    src.mkdir()
    scenes, cmap = _trim(src)
    info = MC.relabel_dir(src, cmap, out, B=30)
    assert info["categories"] == 3
    orig = FS.stats_from_rows(FS.read_csv(src / "rows_items.csv"), FS.read_csv(src / "rows_scenes.csv"), 30)
    cat = json.loads((out / "summary.json").read_text())
    for arm in ("BASE", "FROZEN1"):
        assert cat["absolute"][arm]["median_ape"][0] == pytest.approx(orig["absolute"][arm]["median_ape"][0])
        assert cat["absolute"][arm]["n_items"] == orig["absolute"][arm]["n_items"] and cat["absolute"][arm]["n_scenes"] == 3
    items = FS.read_csv(out / "rows_items.csv")
    assert {r["scene"] for r in items} == {"cat0", "cat1", "cat2"} and {r["scene_id"] for r in items} == set(scenes)
    t = json.loads((out / "tables.json").read_text())
    assert "kcal_inputs_vs_scorer_rows" not in t and (out / "tables.md").read_text().count("Consistency check") == 0
    assert "mass" in t


def test_a_scene_outside_the_dev_map_is_refused(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    scenes, cmap = _trim(src)
    del cmap[scenes[0]]
    with pytest.raises(SystemExit, match="not a DEV scene"):
        MC.relabel_dir(src, cmap, tmp_path / "out", B=10)
    with pytest.raises(SystemExit, match="not a DEV scene"):
        MC.relabelled(FS.read_csv(src / "rows_items.csv"), cmap)


def test_by_category_counts_and_medians(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    scenes, cmap = _trim(src)
    rows = MC.by_category(src, cmap)
    items = FS.read_csv(src / "rows_items.csv")
    assert sum(r["n_items"] for r in rows) == len(items)
    b0 = next(r for r in rows if r["category"] == "cat0" and r["arm"] == "BASE")
    sel = [float(r["ape"]) for r in items if r["arm"] == "BASE" and cmap[r["scene"]] == "cat0"]
    assert b0["n_items"] == len(sel) and b0["median_vol_ape"] == pytest.approx(float(np.median(sel)))
    assert b0["n_scenes"] == sum(1 for s in cmap.values() if s == "cat0")
    assert "| category | arm |" in MC.table_md(rows)


def test_strata_tables_cluster_by_category_and_use_one_subset_for_every_arm(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    scenes, cmap = _trim(src)
    strata = {"source": {s: ("open-licence" if i % 4 == 0 else "MetaFood3D") for i, s in enumerate(scenes)}, "size": {s: ("below 20 mL" if i % 2 else "20 mL and above") for i, s in enumerate(scenes)}}
    res = MC.strata_tables(src, cmap, strata, B=30)
    assert set(res["strata"]) == {"source: MetaFood3D", "source: open-licence", "size: below 20 mL", "size: 20 mL and above"}
    e = res["strata"]["source: open-licence"]
    assert e["n_scenes"] == 2 and e["n_categories"] <= 3 and set(e["arms"]) >= {"BASE", "FROZEN1"}
    n = {a: v["n_items"] for a, v in e["arms"].items()}
    assert len(set(n.values())) == 1                                                                 # the same items for every arm (paired)
    assert "| stratum |" in MC.strata_md(res)


def test_strata_of_scene_uses_the_item_metadata_and_the_true_volume():
    split = [{"category": "apple", "object": "o1", "scene_id": "s998000", "split": "DEV"}, {"category": "kiwi", "object": "o2", "scene_id": "s998001", "split": "DEV"}, {"category": "egg", "object": "o3", "scene_id": "s998003", "split": "TEST"}]
    objects = {"s998000": {"sid": "s998000", "source": "metafood3d", "mass_suspect": "0", "in_dev21": "1", "in_val95": "0", "in_train150_plan": "0", "in_sealed285": "0"},
               "s998001": {"sid": "s998001", "source": "polyhaven", "mass_suspect": "", "in_dev21": "", "in_val95": "", "in_train150_plan": "", "in_sealed285": ""}}
    items = [{"scene": "s998000", "gid": "1", "V_g": "240.0"}, {"scene": "s998001", "gid": "1", "V_g": "15.0"}]
    st = MC.strata_of_scene(split, objects, items)
    assert st["source"] == {"s998000": "MetaFood3D", "s998001": "open-licence"} and "s998003" not in st["source"]
    assert st["exposure"]["s998000"].startswith("exposed") and st["exposure"]["s998001"] == "never used"
    assert st["size"] == {"s998000": "20 mL and above", "s998001": "below 20 mL"}


def test_cli_wiring_end_to_end_on_renamed_scenes(tmp_path):
    """The three commands through main(): the trimmed validation rows with their scenes renamed to s998000.., a split file (3 DEV categories and one TEST scene) and an objects file."""
    src = tmp_path / "src"
    src.mkdir()
    scenes, _ = _trim(src)
    new = {s: f"s99800{i}" for i, s in enumerate(scenes)}
    for name in ("rows_items.csv", "rows_scenes.csv", "kcal_inputs.csv", "kcal_scenes.csv"):
        with open(src / name, newline="") as f:
            rd = csv.DictReader(f)
            hdr, rows = rd.fieldnames, list(rd)
        for r in rows:
            r["scene"] = new[r["scene"]]
        with open(src / name, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=hdr)
            w.writeheader()
            w.writerows(rows)
    cats = {new[s]: f"cat{i % 3}" for i, s in enumerate(scenes)}
    split = tmp_path / "split.tsv"
    split.write_text("category\tobject\tscene_id\tsplit\n" + "".join(f"{c}\to_{sid}\t{sid}\tDEV\n" for sid, c in cats.items()) + "egg\to_x\ts998050\tTEST\n")
    objs = tmp_path / "objects.tsv"
    objs.write_text("sid\tobject\tcategory\tsource\tmass_suspect\tvolume_source\tin_dev21\tin_val95\tin_train150_plan\tin_sealed285\n" +
                    "".join(f"{sid}\to_{sid}\t{c}\t{'polyhaven' if k % 3 == 0 else 'metafood3d'}\t{'' if k % 3 == 0 else '0'}\tmesh_weld\t{k % 2}\t0\t0\t0\n" for k, (sid, c) in enumerate(cats.items())))
    out = tmp_path / "cat"
    MC.main(["relabel", "--src", str(src), "--split", str(split), "--out", str(out), "--boot", "20"])
    MC.main(["table", "--src", str(src), "--split", str(split), "--out", str(out)])
    MC.main(["strata", "--src", str(src), "--split", str(split), "--objects", str(objs), "--out", str(out), "--boot", "20"])
    for f in ("summary.json", "summary.md", "tables.json", "tables.md", "by_category.csv", "by_category.md", "strata.json", "strata.md"):
        assert (out / f).is_file() and (out / f).stat().st_size > 0, f
    assert {r["category"] for r in csv.DictReader(open(out / "by_category.csv"))} == {"cat0", "cat1", "cat2"}
    # a scene of the TEST split in the rows is refused
    with open(src / "rows_items.csv", newline="") as f:
        rd = csv.DictReader(f)
        hdr, rows = rd.fieldnames, list(rd)
    rows[0]["scene"] = "s998050"
    with open(src / "rows_items.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=hdr)
        w.writeheader()
        w.writerows(rows)
    with pytest.raises(SystemExit, match="not a DEV scene"):
        MC.main(["relabel", "--src", str(src), "--split", str(split), "--out", str(tmp_path / "bad"), "--boot", "20"])
