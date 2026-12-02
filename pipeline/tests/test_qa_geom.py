"""Tests of the geometry checks of the QA gate (synth.qa_geom) on tiny fixture scenes (qa_fixtures.make_scene).

Fixture plate: R 0.12, floor 4 mm at the centre rising to 12 mm at the rim (parabola), top + underside samples
(3 mm thick), table z = 0. Boxes are 40 mm high unless stated; `centre` with 2 values rests on the plate surface.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[0]))
from qa_fixtures import _K, _poses, make_scene  # noqa: E402

from synth import qa_geom  # noqa: E402
from synth.qa_common import SceneData  # noqa: E402

N_FRAMES = 12
BOX = lambda cx, cy=0.0, **k: {"kind": "box", "size": k.pop("size", (0.05, 0.05, 0.04)), "centre": (cx, cy) if "z" not in k else (cx, cy, k.pop("z")), **k}  # noqa: E731


@pytest.fixture(scope="module")
def mk(tmp_path_factory):
    root = tmp_path_factory.mktemp("qa_geom")
    cache = {}

    def make(name, items=None, **kw):
        if name not in cache:
            cache[name] = SceneData(make_scene(root, sid=f"s{len(cache) + 1:06d}", items=items, n_frames=N_FRAMES, **kw))
        return cache[name]
    return make


def run(scene, name, assets=None, thresh=None):
    out = {}
    for fn in qa_geom.CHECKS:
        out.update(fn(scene, assets, thresh))
    return out[name]


def test_thresholds_documented_and_checks_registered():
    assert len(qa_geom.CHECKS) >= 13 and qa_geom.GEOM_THRESH
    src = Path(qa_geom.__file__).read_text()
    for k in qa_geom.GEOM_THRESH:       # every entry carries a rationale comment on its line
        line = next(l for l in src.splitlines() if l.strip().startswith(f'"{k}"'))
        assert "#" in line, k
    names = {n for fn in qa_geom.CHECKS for n in fn.names}
    assert names == {"B1_item_item_depth", "B1_item_item_overlap", "B2_item_container", "B3_item_table", "C1_floating",
                     "C2_off_container", "C3_over_rim", "C4_stability", "D1_volume_vs_asset", "D1b_volume_vs_points",
                     "D2_volume_internal", "E1_container_in_frame", "E2_near_plane", "E3_food_cut_by_border",
                     "E4_orbit_azimuth"}


def test_clean_scene_all_pass(mk):
    sc = mk("clean")
    r = {}
    for fn in qa_geom.CHECKS:
        r.update(fn(sc, None, None))
    bad = {k: (v["status"], v["msg"]) for k, v in r.items() if v["status"] in ("warn", "fail")}
    assert not bad, bad
    assert r["D1_volume_vs_asset"]["status"] == "na"
    assert r["C1_floating"]["status"] == "pass" and len(r["C1_floating"]["gaps_mm"]) == 2


def test_b1_overlap_depth(mk):
    sc = mk("overlap", [BOX(0.0), BOX(0.03)])           # 20 mm overlap along x
    d = run(sc, "B1_item_item_depth")
    assert d["status"] == "fail" and sorted(d["items"]) == [1, 2]
    assert abs(d["value"] - 20.0) < 2.5, d["value"]
    o = run(sc, "B1_item_item_overlap")
    assert o["status"] == "fail" and 0.25 < o["value"] < 0.5, o["value"]    # true: 40 mL / 100 mL = 0.4


def test_b1_depth_10mm(mk):
    sc = mk("overlap10", [BOX(0.0), BOX(0.04)])
    d = run(sc, "B1_item_item_depth")
    assert abs(d["value"] - 10.0) < 2.5, d["value"]


def test_b1_touching_passes(mk):
    sc = mk("touching", [BOX(-0.0253), BOX(0.0253)])    # 0.6 mm gap
    assert run(sc, "B1_item_item_depth")["status"] == "pass"
    assert run(sc, "B1_item_item_overlap")["status"] == "pass"
    assert run(sc, "C1_floating")["status"] == "pass"


def test_b1_open_item_is_skipped_not_crash(mk):
    sc = mk("openitem", [BOX(0.0), BOX(0.03, volume_ml=5000.0)])      # gt volume far above the closed solid -> 'open'
    r = run(sc, "B1_item_item_depth")
    assert r["status"] in ("pass", "fail", "na") and 2 in r["skipped"] and "open" in r["skipped"][2]


def test_c1_floating(mk):
    sc = mk("float", [BOX(0.0, z=0.004 + 0.020 + 0.030)])
    r = run(sc, "C1_floating")
    assert r["status"] == "fail" and abs(r["value"] - 30.0) < 2.5, r["value"]
    assert r["items"] == [1] and abs(r["gaps_mm"][0] - r["value"]) < 1e-9


def test_c1_stack_chain_is_supported(mk):
    sc = mk("stack", [BOX(0.0, size=(0.04, 0.04, 0.02)), BOX(0.0, size=(0.04, 0.04, 0.02), z=0.004 + 0.02 + 0.01 + 0.0005)])
    r = run(sc, "C1_floating")
    assert r["status"] == "pass", r["msg"]


def test_b2_sunk_through_plate(mk):
    sc = mk("sunk", [BOX(0.0, z=0.004 + 0.020 - 0.008)])         # bottom 8 mm below the plate surface (4 mm below table)
    r = run(sc, "B2_item_container")
    assert r["status"] == "fail" and abs(r["value"] - 8.0) < 2.5, r["value"]
    b3 = run(sc, "B3_item_table")
    assert b3["status"] in ("warn", "fail") and abs(b3["below_container_base_mm"] - 5.0) < 2.5, b3["below_container_base_mm"]


def test_b3_below_table(mk):
    sc = mk("subtable", [BOX(0.2, z=0.01)])                      # bottom at z = -10 mm, well away from the plate
    r = run(sc, "B3_item_table")
    assert r["status"] == "fail" and abs(r["below_table_mm"] - 10.0) < 2.5 and r["items"] == [1]


def test_c2_off_plate(mk):
    sc = mk("offplate", [BOX(0.0), BOX(0.2, z=0.02)])
    r = run(sc, "C2_off_container")
    assert r["status"] == "fail" and r["items"] == [2], r
    assert run(sc, "B2_item_container")["status"] == "pass"
    assert run(sc, "C1_floating")["status"] == "pass"            # on the table counts as supported


def test_c3_over_rim(mk):
    sc = mk("overrim", [BOX(0.12, 0.0, z=0.03)])                 # straddling the rim
    r = run(sc, "C3_over_rim")
    assert r["status"] in ("warn", "fail") and r["max_excess_mm"] > 10


def test_c4_unstable(mk):
    sc = mk("tip", [BOX(0.0, size=(0.02, 0.02, 0.02)), BOX(0.05, size=(0.14, 0.04, 0.02), z=0.004 + 0.02 + 0.01 + 0.0005)])
    r = run(sc, "C4_stability")
    assert r["status"] != "pass" and 2 in r["items"], r
    assert "residual" in r["msg"]
    assert run(mk("clean"), "C4_stability")["status"] == "pass"


def test_d1_assets(mk):
    sc = mk("clean")
    vols = {it["asset_id"]: {"volume_ml": it["volume_ml"]} for it in sc.items}
    assert run(sc, "D1_volume_vs_asset", vols)["status"] == "pass"
    bad = {k: {"volume_ml": v["volume_ml"] * 1.5} for k, v in vols.items()}
    r = run(sc, "D1_volume_vs_asset", bad)
    assert r["status"] == "fail" and len(r["items"]) == 2
    assert run(sc, "D1_volume_vs_asset", None)["status"] == "na"
    b = run(sc, "D1b_volume_vs_points")
    assert b["status"] in ("pass", "warn") and b["value"] < 0.2


def test_d2_internal(mk, tmp_path):
    sc = mk("clean")
    assert run(sc, "D2_volume_internal")["status"] == "pass"
    d = tmp_path / "bad"
    d.mkdir()
    gt = json.loads((sc.dir / "gt.json").read_text())
    gt["items"][0]["scene_volume_ml"] *= 1.3
    gt["items"][1]["mass_g"] = None
    (d / "gt.json").write_text(json.dumps(gt))
    r = qa_geom.check_d2(SceneData(d))["D2_volume_internal"]
    assert r["status"] == "fail" and r["items"] == [1]


def _rewrite_frames(sc, **kw):
    """Copy the scene's frames.jsonl with a different orbit (poses from the fixture's generator) in a new SceneData."""
    gt = json.loads((sc.dir / "gt.json").read_text())
    W2A = np.array(gt["world_to_arkit"])
    lines = [json.loads(l) for l in (sc.dir / "frames.jsonl").read_text().splitlines()]
    poses = _poses(len(lines), **kw)
    for rec, T in zip(lines, poses):
        rec["transform"] = (W2A @ T).tolist()
    sc2 = SceneData(sc.dir)
    sc2._cache["frames"] = lines
    return sc2


def test_e_orbit_and_near(mk):
    sc = mk("clean")
    r = run(sc, "E4_orbit_azimuth")
    assert r["status"] == "pass" and r["value"] > 250
    half = _rewrite_frames(sc, sweep=np.pi)
    assert run(half, "E4_orbit_azimuth")["status"] == "fail"
    near = _rewrite_frames(sc, dist=0.10)       # camera close to GT samples: warn at most (graded on depth_clean)
    assert run(near, "E2_near_plane")["status"] == "warn"
    assert run(sc, "E2_near_plane")["status"] == "pass"
    # camera so close that the plate leaves the frame
    far_in = _rewrite_frames(sc, dist=0.12, elev_deg=60)
    assert run(far_in, "E1_container_in_frame")["status"] in ("warn", "fail")
    assert run(sc, "E1_container_in_frame")["status"] == "pass"


def test_e2_graded_on_clean_depth(mk, tmp_path):
    import shutil
    sc = mk("clean")
    for val, want in ((0.04, "fail"), (0.08, "warn")):
        d = tmp_path / f"e2_{want}"
        shutil.copytree(sc.dir, d)
        f = d / "gt" / "depth_clean" / "000002.f32"
        a = np.fromfile(f, "<f4")
        a[100] = val
        a.astype("<f4").tofile(f)
        assert run(SceneData(d), "E2_near_plane")["status"] == want


def test_e3_cut_by_border(mk):
    sc = mk("clean")
    assert run(sc, "E3_food_cut_by_border")["status"] == "pass"
    near = _rewrite_frames(sc, dist=0.13, elev_deg=50)
    r = run(near, "E3_food_cut_by_border")
    assert r["status"] in ("warn", "fail") and r["items"]


def test_threshold_override(mk):
    sc = mk("float")
    assert run(sc, "C1_floating", thresh={"C1_gap_mm": {"warn": 40.0, "fail": 50.0}})["status"] == "pass"


def test_malformed_never_raises(tmp_path):
    empty = SceneData(tmp_path)
    for fn in qa_geom.CHECKS:
        out = fn(empty, None, None)
        assert set(out) == set(fn.names)
        assert all(v["status"] in ("pass", "warn", "fail", "na") for v in out.values())
    d = tmp_path / "s9"
    (d / "gt").mkdir(parents=True)
    (d / "gt.json").write_text('{"items": [{"id": 1}], "world_to_arkit": "garbage"}')
    for fn in qa_geom.CHECKS:
        fn(SceneData(d), {}, None)


REAL = [Path(p) for p in (
    "/tmp/qa_samples/mf3dplate/pilot/scans/s900000", "/tmp/qa_samples/mf3dplate/pilot/scans/s900003",
    "/tmp/qa_samples/synthv7/heldout/scans/s008000", "/tmp/qa_samples/synthv7/heldout/scans/s008001",
    "/tmp/qa_samples/synthlearn/main/train/scans/s002000")]


@pytest.mark.skipif(not all(p.exists() for p in REAL), reason="real sample scenes not available")
def test_real_scenes_run_fast_and_report(capsys):
    import time
    for p in REAL:
        t0 = time.time()
        r = qa_geom.run_all(SceneData(p), None)
        dt = time.time() - t0
        assert dt < 8.0, (p, dt)
        assert set(r) >= {"B1_item_item_depth", "E4_orbit_azimuth"}
        with capsys.disabled():
            print(f"\n== {p.name} ({dt:.1f}s)")
            for k, v in r.items():
                val = f"{v['value']:.4g}" if isinstance(v["value"], (int, float)) else v["value"]
                print(f"  {k:26s} {v['status']:5s} {val}  {v['msg'][:110]}")
