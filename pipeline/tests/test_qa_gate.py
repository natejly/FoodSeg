"""Integration tests of the QA gate (synth.qa_gate) on tiny synthetic fixture scenes (qa_fixtures.make_scene).

Tests marked `real` need the sibling modules synth.qa_geom / synth.qa_image; when one is missing a stub with an
empty CHECKS list is installed so the orchestration tests (which pass explicit `checks=`) still run.
"""
from __future__ import annotations

import importlib.util
import json
import sys
import types
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[0]))
from qa_fixtures import make_scene  # noqa: E402

REAL = all(importlib.util.find_spec(f"synth.{m}") is not None for m in ("qa_geom", "qa_image"))
if not REAL:       # pragma: no cover
    for _m, _t in (("qa_geom", "GEOM_THRESH"), ("qa_image", "IMAGE_THRESH")):
        if importlib.util.find_spec(f"synth.{_m}") is None:
            _stub = types.ModuleType(f"synth.{_m}")
            setattr(_stub, _t, {})
            _stub.CHECKS = []
            _stub.make_scene_sheet = lambda scene, result, out_path: Path(out_path).write_bytes(b"x")
            _stub.make_set_sheet = lambda entries, out_path: Path(out_path).write_bytes(b"x")
            sys.modules[f"synth.{_m}"] = _stub

from synth import qa_gate  # noqa: E402
from synth.qa_common import SceneData, res  # noqa: E402

real = pytest.mark.skipif(not REAL, reason="needs synth.qa_geom and synth.qa_image")
BOX = (0.06, 0.05, 0.04)


def _items(*specs):
    return [{"kind": "box", "size": s, "centre": c, "name": f"box{k}", **kw} for k, (s, c, kw) in enumerate(specs)]


@pytest.fixture(scope="module")
def root(tmp_path_factory):
    return tmp_path_factory.mktemp("scenes")


@pytest.fixture(scope="module")
def clean(root):
    return make_scene(root, "s000001")


def _failed(r):
    return r["failed"]


# ------------------------------------------------------------------------------------------ fixture self-test
def test_fixture_loads(clean):
    s = SceneData(clean)
    p, lab = s.points()
    assert p.shape[1] == 3 and {1, 2, 252, 254} <= set(lab.tolist())
    assert len(s.frames) == 24 and s.image_size() == (192, 144)
    uv, z = s.project(s.item_points(1), 0)
    assert (z > 0).all() and 0 <= uv[:, 0].min() and uv[:, 0].max() < 192
    assert (s.dir / "depth" / "000000.f32").stat().st_size == 256 * 192 * 4
    assert (s.dir / "conf" / "000000.u8").stat().st_size == 256 * 192
    assert len(list((s.dir / "gt" / "amodal").glob("*.npz"))) == 8
    assert len(s.items) == 2 and s.items[0]["frames_visible"] > 5


# ------------------------------------------------------------------------------------------ orchestration (stub checks)
def _ok(scene, assets=None, thresh=None):
    return {"ok_check": res("pass", 1.0, 2.0, "fine")}


def _warn(scene, assets=None, thresh=None):
    return {"warn_check": res("warn", 3.0, {"warn": 2, "fail": 5}, "borderline")}


def _boom(scene, assets=None, thresh=None):
    raise RuntimeError("kaboom")


def _numpy_out(scene, assets=None, thresh=None):
    return {"np_check": res("pass", np.float32(1.5), np.array([1, 2]), "np", extra=np.arange(3), nan=float("nan"))}


def test_run_scene_result_shape_and_json(clean):
    r = qa_gate.run_scene(clean, checks=[_ok, _warn, _numpy_out])
    assert r["status"] == "pass" and r["failed"] == [] and r["warned"] == ["warn_check"]
    assert r["scene"] == "s000001" and r["n_items"] == 2 and r["container_kind"] == "plate"
    vs = r["volume_summary"]
    assert abs(vs["total_volume_ml"] - (60 * 50 * 40 + 50 * 50 * 40) / 1000) < 1e-6
    assert len(vs["per_item"]) == 2 and vs["envelope_ratios"] == [1.0, 1.0]
    json.dumps(r, allow_nan=False)


def test_crashing_check_is_a_fail(clean):
    r = qa_gate.run_scene(clean, checks=[_ok, _boom])
    assert r["status"] == "fail" and r["failed"] == ["_boom_crashed"]
    assert "kaboom" in r["checks"]["_boom_crashed"]["msg"] and "traceback" in r["checks"]["_boom_crashed"]


def test_thresholds_markdown(tmp_path):
    md = qa_gate.thresholds_markdown(tmp_path)
    assert "| threshold |" in md and "Gate policy" in md
    th = json.loads((tmp_path / "thresholds.json").read_text())
    assert set(th) >= {"thresholds", "gate_policy"}


def test_expand_and_list(root, clean, tmp_path):
    nested = tmp_path / "set" / "scans"
    nested.mkdir(parents=True)
    for k in range(2):
        make_scene(nested, f"s00001{k}")
    got = qa_gate.expand_scene_dirs([tmp_path / "set"])
    assert [p.name for p in got] == ["s000010", "s000011"]
    empty = tmp_path / "broken"
    empty.mkdir()
    assert qa_gate.expand_scene_dirs([empty]) == [empty]       # named explicitly: kept (structure failure)
    lst = tmp_path / "list.txt"
    lst.write_text(f"tagA\t{got[0]}\n{got[1]}\n\n")
    assert qa_gate._read_list(lst) == [str(got[0]), str(got[1])]


def test_missing_gt_json_runs_and_fails_stub(tmp_path):
    d = tmp_path / "s000777"
    d.mkdir()

    def needs_gt(scene, assets=None, thresh=None):
        return {"A3_stub": res("fail" if scene.gt is None else "pass", None, None, "gt.json missing")}
    r = qa_gate.run_scene(d, checks=[needs_gt])
    assert r["status"] == "fail" and r["n_items"] == 0 and r["container_kind"] is None


def test_set_run_slice_summarize_resume(root, tmp_path):
    dirs = [make_scene(root, f"s00010{k}", items=_items((BOX, (-0.04, 0.0), {})) if k else None) for k in range(4)]
    out = tmp_path / "qa"

    def mixed(scene, assets=None, thresh=None):      # scene 000102 fails on a numeric value
        v = 9.0 if scene.id.endswith("2") else 1.0
        return {"stub_val": res("fail" if v > 5 else "pass", v, 5.0, f"v={v}")}
    orig = qa_gate._all_checks
    qa_gate._all_checks = lambda: [mixed]
    try:
        s = qa_gate.run_set(dirs, out, sheet=True, workers=1)
        assert s["n_scenes"] == 4 and s["n_fail"] == 1 and s["n_pass"] == 3 and abs(s["pass_rate"] - 0.75) < 1e-9
        for d in dirs:
            assert (out / f"{d.name}.json").exists()
        for f in ("summary.json", "summary.md", "passed.txt", "failed.txt", "thresholds.json"):
            assert (out / f / "").exists(), f
        assert (out / "failed.txt").read_text().split() == [str(dirs[2].resolve())]
        assert len((out / "passed.txt").read_text().split()) == 3
        assert s["per_check"]["stub_val"]["value"]["max"] == 9.0 and s["worst"][0]["scene"] == "s000102"
        assert "s000102" in (out / "summary.md").read_text()
        assert (out / "sheets" / "s000102.jpg").exists() and (out / "sheets" / "_failed_scenes.jpg").exists()
        # resume: results are not recomputed (mutate a stored file, run again, it stays)
        p = out / "s000100.json"
        r = json.loads(p.read_text())
        r["elapsed_s"] = 123.0
        p.write_text(json.dumps(r))
        qa_gate.run_set(dirs, out)
        assert json.loads(p.read_text())["elapsed_s"] == 123.0
        qa_gate.run_set(dirs, out, resume=False)
        assert json.loads(p.read_text())["elapsed_s"] != 123.0
        # slice + summarize-only (cluster array pattern)
        out2 = tmp_path / "qa2"
        for i in range(2):
            rc = qa_gate.main([*map(str, dirs), "--out", str(out2), "--slice", f"{i}/2"])
            assert rc == 0
        assert not (out2 / "summary.json").exists()
        assert len(list(out2.glob("s*.json"))) == 4
        assert qa_gate.main(["--out", str(out2), "--summarize-only", "--fail-exit"]) == 1
        s2 = json.loads((out2 / "summary.json").read_text())
        assert s2["n_scenes"] == 4 and s2["n_fail"] == 1
        assert qa_gate.merge_summaries([out2])["failed_by_check"] == {"stub_val": ["s000102"]}
    finally:
        qa_gate._all_checks = orig


def test_gate_scenes_api(clean, tmp_path):
    passed, failed = qa_gate.gate_scenes([clean], out_dir=tmp_path, checks=[_ok])
    assert passed == [clean] and failed == []
    passed, failed = qa_gate.gate_scenes([clean], checks=[_boom])
    assert failed == [clean]


# ------------------------------------------------------------------------------------------ real checks on fixtures
@real
def test_clean_scene_passes(clean):
    r = qa_gate.run_scene(clean)
    assert r["status"] == "pass", {k: r["checks"][k]["msg"] for k in r["failed"]}
    assert not any(k.endswith("_crashed") for k in r["checks"])


@real
@pytest.mark.parametrize("name,items,prefix", [
    ("overlap", _items((BOX, (-0.02, 0.0), {}), (BOX, (0.01, 0.0), {})), "B1"),
    ("floating", _items((BOX, (-0.04, 0.0, 0.07), {}), (BOX, (0.045, 0.0), {})), "C1"),
    ("sunk", _items((BOX, (0.08, 0.0, 0.022), {}), (BOX, (-0.04, 0.0), {})), "B2"),
])
def test_geometry_faults(root, name, items, prefix):
    d = make_scene(root, f"s0002{len(name):02d}", items=items)
    r = qa_gate.run_scene(d)
    assert r["status"] == "fail" and any(k.startswith(prefix) for k in r["failed"]), (r["failed"], name)


@real
@pytest.mark.parametrize("fault,prefix", [("black_frame", "F"), ("nan_depth", "F"), ("magenta_item", "F"),
                                          ("missing_frame", "A1")])
def test_render_faults(root, fault, prefix):
    d = make_scene(root, f"s0003{len(fault):02d}", faults={fault})
    r = qa_gate.run_scene(d)
    assert r["status"] == "fail" and any(k.startswith(prefix) for k in r["failed"]), (r["failed"], fault)


@real
def test_real_set_run_with_sheets(root, tmp_path):
    ds = [make_scene(root, "s000401"),
          make_scene(root, "s000402", items=_items((BOX, (-0.02, 0.0), {}), (BOX, (0.01, 0.0), {}))),
          make_scene(root, "s000403", faults={"black_frame"}),
          make_scene(root, "s000404")]
    out = tmp_path / "qa"
    s = qa_gate.run_set(ds, out, sheet=True)
    assert s["n_scenes"] == 4 and s["n_fail"] >= 2
    for f in ("summary.json", "summary.md", "passed.txt", "failed.txt", "thresholds.json"):
        assert (out / f).exists()
    assert all((out / f"{d.name}.json").exists() for d in ds)
    assert (out / "sheets" / "_failed_scenes.jpg").exists()
    assert (out / "sheets" / "s000402.jpg").exists()
    assert str(ds[0].resolve()) in (out / "passed.txt").read_text()
