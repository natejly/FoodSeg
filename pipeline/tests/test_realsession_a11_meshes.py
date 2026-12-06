"""Tests of tools/realsession_a11_meshes.py (sizes of the SAM 3D mesh files and the lossless geometry-only copy): synthetic meshes only; no SAM 3D output is read or written."""
import json

import numpy as np
import pytest

from tools import realsession_a11_meshes as M


def _mesh(path, extra=False, seed=0):
    rng = np.random.default_rng(seed)
    v = rng.normal(size=(3000, 3)).astype(np.float32)
    f = rng.integers(0, 3000, size=(9000, 3)).astype(np.int32)
    arrs = {"verts": v, "faces": f, "quat": np.array([[1, 0, 0, 0.0]], np.float32), "trans": np.zeros((1, 3), np.float32), "scale": np.ones((1, 3), np.float32), "sec": np.array(3.2, np.float32)}
    if extra:
        arrs["texture"] = rng.integers(0, 255, size=(64, 64, 3)).astype(np.uint8)
    np.savez_compressed(path, **arrs)
    return arrs


def test_geometry_copy_is_equal_in_dtype_shape_and_value_and_drops_only_other_arrays(tmp_path):
    src = tmp_path / "a__pm.npz"
    a = _mesh(src, extra=True)
    r = M.geometry_copy(src, tmp_path / "copy" / "a__pm.npz")
    assert r["extra_arrays_dropped"] == ["texture"]
    b = M.load_arrays(tmp_path / "copy" / "a__pm.npz")
    assert set(b) == set(M.ARRAYS) and M.same_arrays({k: a[k] for k in M.ARRAYS}, b)
    assert r["bytes"] < src.stat().st_size                        # the texture is gone


def test_geometry_copy_of_a_file_without_extra_arrays_saves_nothing_to_speak_of(tmp_path):
    src = tmp_path / "a__pm.npz"
    _mesh(src)
    r = M.geometry_copy(src, tmp_path / "c.npz")
    assert r["extra_arrays_dropped"] == []
    assert abs(r["bytes"] - src.stat().st_size) < 0.01 * src.stat().st_size


def test_a_file_without_a_needed_array_is_refused(tmp_path):
    np.savez(tmp_path / "b__pm.npz", verts=np.zeros((4, 3), np.float32), faces=np.zeros((1, 3), np.int32))
    with pytest.raises(ValueError):
        M.geometry_copy(tmp_path / "b__pm.npz", tmp_path / "c.npz")


def test_same_arrays_sees_a_dtype_a_shape_and_a_value_change():
    a = {"x": np.arange(6, dtype=np.int32).reshape(2, 3)}
    assert M.same_arrays(a, {"x": a["x"].copy()})
    assert not M.same_arrays(a, {"x": a["x"].astype(np.int64)})
    assert not M.same_arrays(a, {"x": a["x"].reshape(3, 2)})
    b = a["x"].copy()
    b[0, 0] = 99
    assert not M.same_arrays(a, {"x": b})


def test_every_codec_is_checked_lossless_and_reports_a_size(tmp_path):
    src = tmp_path / "a__pm.npz"
    _mesh(src)
    out = M.codec_sizes(M.load_arrays(src))
    assert len(out) == 5 and all(nb > 0 for nb, _ in out.values())


def test_sizes_command_writes_the_tables(tmp_path):
    for i in range(2):
        _mesh(tmp_path / f"v{i}__pm.npz", extra=(i == 0), seed=i)
    out = tmp_path / "out"
    assert M.main(["sizes", "--dir", str(tmp_path), "--out", str(out), "--codec-files", "1"]) == 0
    s = json.loads((out / "mesh_sizes.json").read_text())
    assert s["n_files"] == 2 and s["arrays_other_than_the_six"] == ["texture"] and "xz-6" in s["codecs_on_first_files"]
    assert (out / "mesh_sizes.csv").exists() and (out / "mesh_codecs.csv").exists() and not (out / "_tmp_copy.npz").exists()


def test_compare_trees_finds_one_changed_value_and_ignores_timings(tmp_path):
    for d in ("a", "b"):
        (tmp_path / d).mkdir()
        (tmp_path / d / "x.json").write_text(json.dumps({"s_ext": 10.5, "per_view": {"1": 3.0, "2": [1, 2, 3]}, "seconds": 12.0 if d == "a" else 99.0}))
    assert M.main(["compare", "--a", str(tmp_path / "a"), "--b", str(tmp_path / "b"), "--out", str(tmp_path / "c.csv")]) == 0
    (tmp_path / "b" / "x.json").write_text(json.dumps({"s_ext": 10.5000001, "per_view": {"1": 3.0, "2": [1, 2, 3]}}))
    rows = M.compare_trees(tmp_path / "a", tmp_path / "b")
    bad = [r for r in rows if not r["equal"]]
    assert len(bad) == 1 and bad[0]["key"] == "/s_ext" and bad[0]["abs_diff"] == pytest.approx(1e-7)
