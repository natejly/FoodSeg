"""mf3_foot: the cluster pre-flight of the EASY-single generator inputs, on small synthetic meshes (trimesh boxes written as OBJ)."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
trimesh = pytest.importorskip("trimesh")
from tools import mf3_foot as MF  # noqa: E402


def box(path: Path, ext):
    trimesh.creation.box(extents=ext).export(path)
    return str(path)


def row(i, path, vol, source="polyhaven"):
    return {"id": i, "source": source, "path": path, "volume_ml": vol, "fmt": "obj", "up_axis": "Z", "to_m": 1.0, "extent_m": [0.05, 0.05, 0.05], "role": "food", "category": "kiwi"}


def test_open_rows_are_tested_on_the_real_footprint_and_files_are_checked(tmp_path):
    small = box(tmp_path / "small.obj", [0.06, 0.06, 0.06])
    wide = box(tmp_path / "wide.obj", [0.30, 0.30, 0.02])                   # far wider than a plate can take
    col = tmp_path / "collision"
    col.mkdir()
    for i in ("polyhaven_small", "polyhaven_wide"):
        (col / f"{i}.v2.npz").write_bytes(b"x")
    (col / "metafood3d_X_a.v2.npz").symlink_to(tmp_path / "nowhere.npz")      # dangling link
    rows = [row("polyhaven_small", small, 100.0), row("polyhaven_wide", wide, 100.0), row("metafood3d_X_a", str(tmp_path / "missing.obj"), 50.0, "metafood3d")]
    recs = {r["id"]: r for r in MF.check_rows(rows, col)}
    assert recs["polyhaven_small"]["ok"] and recs["polyhaven_small"]["plate_ok"] and recs["polyhaven_small"]["footprint_from"] == "mesh"
    assert recs["polyhaven_wide"]["plate_ok"] is False and recs["polyhaven_wide"]["eligible_reason"] == "too_wide" and not recs["polyhaven_wide"]["ok"]
    assert recs["metafood3d_X_a"]["plate_ok"] is None and not recs["metafood3d_X_a"]["path_ok"] and not recs["metafood3d_X_a"]["collision_ok"] and not recs["metafood3d_X_a"]["ok"]


def test_main_exit_code_and_record(tmp_path):
    small = box(tmp_path / "small.obj", [0.05, 0.05, 0.05])
    col = tmp_path / "collision"
    col.mkdir()
    (col / "polyhaven_small.v2.npz").write_bytes(b"x")
    a = tmp_path / "assets.jsonl"
    a.write_text(json.dumps(row("polyhaven_small", small, 60.0)) + "\n")
    assert MF.main(["--assets", str(a), "--collision", str(col), "--out", str(tmp_path / "pre.json")]) == 0
    rec = json.loads((tmp_path / "pre.json").read_text())
    assert rec["n"] == 1 and rec["n_bad"] == 0
    (col / "polyhaven_small.v2.npz").unlink()
    assert MF.main(["--assets", str(a), "--collision", str(col), "--out", str(tmp_path / "pre2.json")]) == 1
