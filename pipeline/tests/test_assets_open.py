"""Loaders, filters and pool selection of synth.assets_open on tiny procedural fixtures (no downloads)."""
import argparse
import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

trimesh = pytest.importorskip("trimesh")
pytest.importorskip("scipy")

from synth import assets_open as ao  # noqa: E402
from synth.geometry import Container, ellipsoid_mesh  # noqa: E402


def _dish(c: Container):
    V, F = c.mesh()
    return trimesh.Trimesh(V, F, process=False)


PLATE = Container("plate", R=0.10, H=0.022, floor=0.005, well_r=0.05, rim_w=0.008, wall=0.004, foot_r=0.06)
BOWL = Container("bowl", R=0.07, H=0.06, floor=0.008, q=2.5, rim_w=0.005, wall=0.005, foot_r=0.04)


def test_round_plate_measured():
    d = ao.dish_measure(_dish(PLATE))
    assert d["kind"] == "plate" and d["rot_symmetric"] and d["symmetry"] == "continuous"
    assert abs(d["outer_diameter_mm"] - 2 * (PLATE.R + PLATE.rim_w) * 1e3) < 4
    assert abs(d["depth_mm"] - (PLATE.H - PLATE.floor) * 1e3) < 2.5
    assert d["interior_clean"] and d["container_fit"]["fit_rms_mm"] < 2.0
    assert d["container_fit"]["kind"] == "plate"


def test_bowl_kind_and_fit():
    d = ao.dish_measure(_dish(BOWL))
    assert d["kind"] == "bowl" and d["rot_symmetric"]
    assert abs(d["depth_mm"] - (BOWL.H - BOWL.floor) * 1e3) < 3
    assert d["container_fit"]["fit_rms_mm"] < 2.5


def test_square_plate_is_c4_not_continuous():
    d = ao.dish_measure(_dish(replace(PLATE, square=4.5)))
    assert d["symmetry"] == "C4" and not d["rot_symmetric"]
    assert d["rim_width_min_mm"] < d["rim_diameter_range_mm"][1]


def test_elliptic_dish_is_c2():
    m = _dish(PLATE)
    V = m.vertices.copy()
    V[:, 0] *= 1.3
    d = ao.dish_measure(trimesh.Trimesh(V, m.faces, process=False))
    assert d["symmetry"] == "C2" and not d["rot_symmetric"]


def test_hole_in_interior_is_not_clean():
    m = _dish(PLATE)
    c = m.triangles_center
    keep = ~((np.hypot(c[:, 0], c[:, 1]) < 0.02) & (c[:, 2] > 0.004) & (m.face_normals[:, 2] > 0.5))
    assert keep.sum() < len(keep)
    d = ao.dish_measure(trimesh.Trimesh(m.vertices, m.faces[keep], process=False))
    assert not d["interior_clean"] and d["interior_open_edge_mm"] > 1.0


def test_weld_close_levels():
    box = trimesh.creation.box((0.04, 0.05, 0.03))
    soup = trimesh.Trimesh(box.vertices[box.faces].reshape(-1, 3), np.arange(len(box.faces) * 3).reshape(-1, 3), process=False)
    assert not soup.is_watertight
    w, how = ao.weld_close(soup)
    assert how == "closed_after_weld" and abs(w.volume - box.volume) < 1e-9
    holed = trimesh.Trimesh(box.vertices, box.faces[1:], process=False)
    assert ao.weld_close(holed)[1] == "closed_after_fill"
    assert ao.weld_close(box)[1] == "closed"
    fine = box.subdivide().subdivide().subdivide()                                # 768 faces: one stray face is < 0.5 %
    n = len(fine.vertices)
    V = np.vstack([fine.vertices, [[1, 1, 1], [1.01, 1, 1], [1, 1.01, 1]]])     # a stray triangle next to a closed box
    stray = trimesh.Trimesh(V, np.vstack([fine.faces, [[n, n + 1, n + 2]]]), process=False)
    w2, how2 = ao.weld_close(stray)
    assert how2 == "closed_after_sliver_removal" and abs(w2.volume - box.volume) < 1e-9


def test_gltf_is_y_up_and_volume_exact(tmp_path):
    V, F = ellipsoid_mesh(0.02, 0.05, 0.015)          # x, y, z semi-axes; glTF y is up
    p = tmp_path / "e.glb"
    trimesh.Trimesh(V, F).export(p)
    m, pieces = ao.load_zup(p, "glb")
    assert np.allclose(m.extents, [0.04, 0.03, 0.10], atol=1e-3)       # Z up: the y semi-axis became the height
    w, how = ao.weld_close(m)
    assert how in ("closed", "closed_after_weld")
    assert abs(w.volume - 4 / 3 * np.pi * 0.02 * 0.05 * 0.015) / w.volume < 0.02
    assert ao.bodies(w) == 1 and pieces


def test_size_check_flags_without_rescale():
    assert ao.size_check("apple", [0.09, 0.08, 0.08])["verdict"] == "plausible"
    assert ao.size_check("apple", [0.30, 0.1, 0.1])["verdict"] == "too_large"
    assert ao.size_check("apple", [0.02, 0.02, 0.02])["verdict"] == "too_small"
    assert ao.size_check("not a food", [0.1, 0.1, 0.1])["verdict"] == "no_reference"


def test_density_by_name():
    assert ao.density_info("apple")["density_hit"] is None            # the generator table has no row: its default
    assert ao.density_info("white rice")["density_hit"] == "white rice"


INDEX = [
    {"id": "polyhaven_a", "pool_kind": "asset", "pool": "polyhaven_food", "open_ok": True, "role": "food"},
    {"id": "polyhaven_bad", "pool_kind": "asset", "pool": "polyhaven_food", "open_ok": False, "role": "food"},
    {"id": "gso_bowl", "pool_kind": "dish", "pool": "gso", "open_ok": True, "role": "container"},
    {"id": "hdri_x", "pool_kind": "hdri", "pool": "polyhaven", "open_ok": True, "role": "hdri", "path": "/nonexistent/x.hdr"},
]


def test_select_pool_and_errors():
    assert [r["id"] for r in ao.select_pool(INDEX, "asset", "polyhaven_food")] == ["polyhaven_a"]
    assert [r["id"] for r in ao.select_pool(INDEX, "dish", ["gso", "polyhaven"])] == ["gso_bowl"]
    with pytest.raises(ValueError):
        ao.select_pool(INDEX, "dish", "nope")
    assert ao.hdri_paths(INDEX, "polyhaven") == []                        # file missing: not offered


def test_table_entries(tmp_path):
    d = tmp_path / "wood"
    d.mkdir()
    (d / "diffuse.jpg").write_bytes(b"x")
    idx = [{"id": "t", "pool_kind": "table", "pool": "polyhaven", "open_ok": True, "path": str(d), "kind": "wood", "tile_m": 0.5}]
    assert ao.table_entries(idx, "polyhaven") == [{"dir": str(d), "kind": "wood", "tile_m": 0.5}]


def test_cli_default_is_a_no_op(tmp_path):
    ap = argparse.ArgumentParser()
    ao.add_cli_args(ap)
    args = ap.parse_args([])
    assets, h, s = [{"id": "x"}], ["h"], [{"dir": "d"}]
    out = ao.apply_cli(args, assets, h, s)
    assert out[0] is assets and out[1] is h and out[2] is s
    ip = tmp_path / "i.jsonl"
    ip.write_text("".join(json.dumps(r) + "\n" for r in INDEX))
    a2, h2, _ = ao.apply_cli(ap.parse_args(["--open-index", str(ip), "--asset-pool", "polyhaven_food", "--dish-pool", "gso",
                                            "--hdri-pool", "polyhaven"]), assets, h, s)
    assert {a["id"] for a in a2} == {"x", "polyhaven_a", "gso_bowl"} and h2 == []
    with pytest.raises(SystemExit):
        ao.apply_cli(ap.parse_args(["--asset-pool", "polyhaven_food"]), assets, h, s)


# ---- the mesh-only hook (spec_hard / batch): scanned dishes are opt-in, default untouched ---------------------
def _foods():
    from tests.test_synth_mesh_only import _fake_assets
    return _fake_assets()


def _dish_asset(c: Container, name: str) -> dict:
    ext = [2 * (c.R + c.rim_w), 2 * (c.R + c.rim_w), c.H]
    return {"id": f"gso_{name}", "source": "gso", "name": name, "category": name, "object": name, "path": f"/x/{name}.obj",
            "fmt": "obj", "to_m": 1.0, "volume_ml": 100.0, "mass_g": None, "procedural": False, "generated": False, "watertight": True,
            "volume_ok": True, "container_shaped": False, "extent_m": ext, "up_axis": "Z", "role": "container", "licence": "CC BY 4.0",
            "container_fit": c.to_json()}


@pytest.mark.parametrize("kind,c", [("plate", PLATE), ("bowl", BOWL)])
def test_mesh_only_scanned_dish_opt_in(tmp_path, kind, c):
    from synth import spec_hard
    from synth.spec_hard import sample_scene_hard
    assets = _foods() + [_dish_asset(c, f"dish_{kind}")]
    try:
        spec_hard.enable_mesh_only(kind, (2, 3), (0.95, 1.05))                # default: real_dish_p = 0
        sp = sample_scene_hard(np.random.default_rng([4, 1]), assets, tmp_path / "a", "s400001", n_views=4, res_scale=0.25)
        assert not sp["container"].get("asset")                               # procedural dish, as before
        spec_hard.enable_mesh_only(kind, (2, 3), (0.95, 1.05), real_dish_p=1.0)
        sp = sample_scene_hard(np.random.default_rng([4, 1]), assets, tmp_path / "b", "s400001", n_views=4, res_scale=0.25)
    finally:
        spec_hard.MESH_ONLY = None
    a = sp["container"]["asset"]
    assert a["name"] == f"gso_dish_{kind}" and sp["container"]["source"] == "gso"
    assert sp["container"]["kind"] == kind
    assert abs(sp["container"]["R"] - c.R) < 1e-9 and abs(sp["container"]["H"] - c.H) < 1e-9     # the fitted dish, not rescaled
    assert len(sp["items"]) >= 2
