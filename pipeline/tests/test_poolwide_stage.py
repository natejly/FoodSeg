import json
import tarfile
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("scipy")

from eval import poolwide_census as C  # noqa: E402
from eval import poolwide_stage as S  # noqa: E402


def cube_obj(path: Path, size=0.04, quad=True, hole=False):
    v = [(x, y, z) for x in (0, size) for y in (0, size) for z in (0, size)]
    f = [(1, 3, 4, 2), (5, 6, 8, 7), (1, 2, 6, 5), (3, 7, 8, 4), (1, 5, 7, 3), (2, 4, 8, 6)]
    with open(path, "w") as fh:
        for p in v:
            fh.write("v %f %f %f\n" % p)
        fh.write("vt 0 0\n")
        for q in (f[:-1] if hole else f):
            fh.write("f " + " ".join(f"{i}/1" for i in q) + "\n")


def test_read_obj_triangulates_quads(tmp_path):
    cube_obj(tmp_path / "c.obj")
    V, F = C.read_obj(tmp_path / "c.obj")
    assert len(V) == 8 and len(F) == 12


def test_census_closed_vs_open(tmp_path):
    d = tmp_path / "Cat"
    d.mkdir()
    cube_obj(d / "a__a.obj")
    cube_obj(d / "b__b.obj", hole=True)
    ra = C.census_one((str(d / "a__a.obj"), None))
    rb = C.census_one((str(d / "b__b.obj"), None))
    assert ra["closed_weld"] and ra["volume_closed_ml"] == pytest.approx(0.04 ** 3 * 1e6, rel=1e-6)
    assert not rb["closed_weld"] and rb["edge_stats"]["n_boundary"] == 4


def test_extract_streams_geometry_and_full_objects(tmp_path):
    src = tmp_path / "src"
    for cat, obj in (("A", "a1"), ("A", "a2"), ("B", "b1")):
        (src / "3D_Mesh" / cat / obj).mkdir(parents=True)
        cube_obj(src / "3D_Mesh" / cat / obj / f"{obj}.obj")
        (src / "3D_Mesh" / cat / obj / "tex.jpg").write_bytes(b"jpg")
    tar = tmp_path / "m.tar.gz"
    with tarfile.open(tar, "w:gz") as t:
        t.add(src / "3D_Mesh", arcname="3D_Mesh")
    res = S.extract(tar, [{"category": "A", "inst": "a2"}], tmp_path / "full", tmp_path / "geom")
    assert res["obj_files_geom"] == 3 and res["full_objects"] == 1
    assert (tmp_path / "full" / "3D_Mesh" / "A" / "a2" / "tex.jpg").exists()
    assert not (tmp_path / "full" / "3D_Mesh" / "A" / "a1").exists()
    res2 = S.extract(tar, [{"category": "B", "inst": "b1"}], tmp_path / "full2", None)
    assert res2["obj_files_geom"] == 0 and res2["full_objects"] == 1


def test_select_extra_counts(tmp_path):
    # 3 objects of one category, all passing the filters; the best-agreeing one is selected, the other two are the extras
    for i, agree in enumerate((1.0, 1.02, 1.05)):
        d = tmp_path / f"Apple__a{i}"
        d.mkdir()
        json.dump({"key": f"Apple__a{i}", "category": "Apple", "food_type": f"a{i}", "inst": f"a{i}", "mesh_vol": 100.0 * agree, "vol_gt": 100.0,
                   "weight_g": 80.0, "bowl": False, "extent_cm": [7, 7, 7]}, open(d / "gt.json", "w"))
    r = S.select_extra(tmp_path)
    assert r["n_candidates"] == 3 and r["n_selected_existing"] == 1 and r["n_extra"] == 2
