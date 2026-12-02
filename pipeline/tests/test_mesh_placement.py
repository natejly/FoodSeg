"""Placement / rest-check logic of --mesh-only (synth.mesh_place): pure numpy, no Taichi / Blender."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from synth import mesh_place as mp  # noqa: E402
from synth.geometry import Container  # noqa: E402


def asset(i, sx, sy, h, vol=50.0, cat=None, fmt="obj", up="Z"):
    return {"id": f"a{i}", "name": cat or f"n{i}", "category": cat or f"c{i}", "extent_m": [sx, sy, h], "fmt": fmt, "up_axis": up,
            "volume_ml": vol, "procedural": False, "role": "food", "path": f"/nonexistent/{i}.obj", "to_m": 1.0}


def plate():
    return Container("plate", R=0.12, H=0.022, floor=0.004, well_r=0.06, rim_w=0.012)


def bowl():
    return Container("bowl", R=0.075, H=0.055, floor=0.005, q=2.0, rim_w=0.01)


def test_capture_dims_keeps_up_axis():
    assert mp.capture_dims([0.1, 0.05, 0.03], "obj", "Z") == (0.1, 0.05, 0.03)
    # Y-up sources are imported (x, y, z) -> (x, -z, y): the file's y extent is the height
    assert mp.capture_dims([0.1, 0.03, 0.05], "obj", "Y") == (0.1, 0.05, 0.03)
    assert mp.capture_dims([0.1, 0.03, 0.05], "glb", "Z") == (0.1, 0.05, 0.03)


@pytest.mark.parametrize("seed", range(12))
def test_plate_footprints_never_overlap_with_margin(seed):
    rng = np.random.default_rng(seed)
    c = plate()
    pieces = [{"asset": asset(i, *rng.uniform([0.03, 0.03, 0.01], [0.09, 0.07, 0.04])), "scale": float(rng.uniform(0.95, 1.05)), "group": i}
              for i in range(6)]
    placed, unplaced = mp.place_items(rng, pieces, c.z_in, c.fit_r)
    assert len(placed) + len(unplaced) == 6 and placed
    for k, a in enumerate(placed):
        assert np.linalg.norm(a["poly"], axis=1).max() <= c.fit_r + 1e-9              # on the dish
        for b in placed[k + 1:]:
            assert mp.poly_distance(a["poly"], b["poly"]) >= mp.MARGIN_M - 1e-9
    assert mp.max_overlap_margin(placed) >= mp.MARGIN_M - 1e-9


def test_placed_polygon_uses_yaw_and_scale_only():
    a = asset(0, 0.08, 0.04, 0.02)
    P0 = mp.box_poly(0.08, 0.04)
    P = mp.place_poly(P0, (0.01, -0.02), np.pi / 2, 1.05)
    assert np.allclose(P.mean(0), [0.01, -0.02], atol=1e-9)
    assert np.isclose(mp.poly_area(P), 0.08 * 0.04 * 1.05 ** 2)
    assert np.isclose(np.ptp(P[:, 0]), 0.04 * 1.05) and np.isclose(np.ptp(P[:, 1]), 0.08 * 1.05)       # yawed 90 deg
    rng = np.random.default_rng(1)
    placed, _ = mp.place_items(rng, [{"asset": a, "scale": 1.0, "group": 0}], plate().z_in, plate().fit_r)
    assert placed[0]["z_start"] > placed[0]["z_bottom"]                                # dropped from just above the surface
    assert placed[0]["z_start"] - placed[0]["z_bottom"] < 0.04


def test_poly_distance():
    A = mp.box_poly(0.02, 0.02)
    assert mp.poly_distance(A, A + [0.01, 0.0]) == 0.0
    assert np.isclose(mp.poly_distance(A, A + [0.03, 0.0]), 0.01)
    assert np.isclose(mp.poly_distance(A, A + [0.03, 0.03]), 0.01 * np.sqrt(2))


def test_overlap_rejected_when_dish_is_full():
    rng = np.random.default_rng(0)
    c = plate()
    big = [{"asset": asset(i, 0.14, 0.14, 0.02), "scale": 1.0, "group": i} for i in range(3)]
    placed, unplaced = mp.place_items(rng, big, c.z_in, c.fit_r)
    assert len(placed) < 3 and unplaced                                               # no room: not stacked, not squeezed in
    assert mp.max_overlap_margin(placed) >= mp.MARGIN_M - 1e-9


def test_bowl_fit_rules():
    c = bowl()
    b = {"floor": c.floor, "H": c.H, "z_in": c.z_in}
    ok = mp.eligible(asset(0, 0.03, 0.03, 0.025, 20), "bowl", bowl=b)
    assert ok is None
    assert mp.eligible(asset(1, 0.03, 0.03, 0.08, 20), "bowl", bowl=b) == "too_tall_for_bowl"
    assert mp.eligible(asset(2, 0.14, 0.12, 0.03, 20), "bowl", bowl=b) == "too_wide_for_bowl"
    assert mp.eligible(asset(3, 0.03, 0.03, 0.025, 130), "bowl", bowl=b) == "too_big_volume"
    assert mp.eligible(asset(4, 0.03, 0.03, 0.025, 130), "plate", max_plate_r=0.11) is None
    assert mp.eligible(asset(5, 0.03, 0.03, 0.025, 300), "plate", max_plate_r=0.11) == "too_big_volume"
    # a tall piece on the flat floor may poke 10 mm above the rim, not more
    tall = asset(6, 0.02, 0.02, (c.H - c.floor + 0.007) / 1.05, 10)
    assert mp.eligible(tall, "bowl", bowl=b) is None
    assert mp.eligible(asset(7, 0.02, 0.02, c.H - c.floor + 0.015, 10), "bowl", bowl=b) == "too_tall_for_bowl"


@pytest.mark.parametrize("seed", range(8))
def test_bowl_placement_stays_below_rim_tolerance(seed):
    rng = np.random.default_rng(seed)
    c = bowl()
    b = {"floor": c.floor, "H": c.H, "z_in": c.z_in}
    pool = [asset(i, *rng.uniform([0.015, 0.015, 0.012], [0.04, 0.04, 0.03]), vol=10, cat=f"berry{i % 3}") for i in range(10)]
    pieces = mp.pick_items(rng, pool, "bowl", (2, 3), 0.4 * np.pi * 0.05 ** 2, bowl=b, max_plate_r=c.R)
    assert pieces
    placed, _ = mp.place_items(rng, pieces, c.z_in, 0.9 * c.R, c.H)
    for pl in placed:
        h = mp.asset_dims(pieces[pl["index"]]["asset"], pieces[pl["index"]]["scale"])[2]
        assert pl["z_bottom"] + h <= c.H + mp.RIM_TOL_M + 1e-9
        assert pl["z_bottom"] - c.floor <= mp.BOWL_EDGE_TOL_M + 1e-9                  # sits in the floor region, not up the wall
    assert mp.max_overlap_margin(placed) >= mp.MARGIN_M - 1e-9


def test_area_cap_and_piece_cap():
    rng = np.random.default_rng(3)
    pool = [asset(i, 0.05, 0.05, 0.02, 30, cat=f"c{i}") for i in range(10)] + [asset(20 + i, 0.025, 0.02, 0.015, 8, cat="berry") for i in range(4)]
    for cap in (0.002, 0.006, 0.02):
        for _ in range(20):
            pieces = mp.pick_items(rng, pool, "plate", (2, 4), cap)
            assert sum(mp.inflated_area(mp.footprint_poly(p["asset"]), p["scale"]) for p in pieces) <= cap + 1e-12
            assert len(pieces) <= mp.MAX_PIECES
            assert all(mp.SCALE_RANGE[0] <= p["scale"] <= mp.SCALE_RANGE[1] for p in pieces)


def test_small_items_come_as_copies_and_big_ones_do_not():
    rng = np.random.default_rng(0)
    small = [asset(i, 0.025, 0.02, 0.015, 6, cat="berry") for i in range(3)]
    big = [asset(10, 0.12, 0.09, 0.04, 150, cat="steak")]
    only_small = mp.pick_items(rng, small, "plate", (1, 1), 0.05)
    assert 2 <= len(only_small) <= mp.MAX_COPIES and {p["asset"]["category"] for p in only_small} == {"berry"}
    only_big = mp.pick_items(rng, big, "plate", (1, 1), 0.05)
    assert len(only_big) == 1
    assert mp.pick_items(rng, [asset(0, 0.3, 0.3, 0.05, 100)], "plate", (1, 1), 0.05, max_plate_r=0.11) == []     # too wide for any plate


def test_rejects_file_and_exclusion(tmp_path):
    f = tmp_path / "rej.json"
    f.write_text(json.dumps({"rejects": [{"id": "a1", "reason": "bad scan"}, {"id": "n2", "reason": "by name"}]}))
    rej = mp.load_rejects(f)
    assert rej == {"a1", "n2"} and mp.load_rejects(None) == set()
    pool = [asset(i, 0.04, 0.04, 0.02, 30) for i in range(4)]
    seen = set()
    for s in range(30):
        seen |= {p["asset"]["id"] for p in mp.pick_items(np.random.default_rng(s), pool, "plate", (1, 4), 0.05, rej)}
    assert seen and not (seen & {"a1", "a2"})


def test_rest_report():
    t = np.linspace(0.0, 1.0, 101)
    T, B = len(t), 2
    still = np.zeros((T, B, 3))
    rep = mp.rest_report(t, still + [0.0, 0.0, 0.01], still, None, still)
    assert rep["settle_at_rest"] and rep["settle_max_drift_mm"] == 0 and set(mp.REST_META_KEYS) <= set(rep)
    moving = still.copy()
    moving[:, 1, 0] = 0.05                                                            # body 1 slides at 5 cm/s
    pos = np.cumsum(moving, 0) * 0.01
    bad = mp.rest_report(t, pos, moving, None, still)
    assert not bad["settle_at_rest"] and bad["per_body"][0]["at_rest"] and not bad["per_body"][1]["at_rest"]
    spin = still.copy()
    spin[:, 0, 2] = 1.0                                                               # body 0 spins 1 rad/s
    assert not mp.rest_report(t, still, still, None, spin)["settle_at_rest"]
    early = still.copy()
    early[:50, :, 0] = 1.0                                                            # fast only before the window
    assert mp.rest_report(t, still, early, None, still)["settle_at_rest"]


def test_qa_gate_reads_the_rest_keys():
    from synth import qa_geom
    assert all(any(k_ in key for k_ in qa_geom.RESIDUAL_KEYS) for key in mp.REST_META_KEYS)


def test_separate_bodies_resolves_overlap():
    g = np.stack(np.meshgrid(np.arange(0, 0.03, 0.002), np.arange(0, 0.03, 0.002), [0.01]), -1).reshape(-1, 3)
    X = np.concatenate([g, g + [0.01, 0.0, 0.0]])                                      # two 3 cm squares overlapping by 2 cm
    body = np.r_[np.zeros(len(g), int), np.ones(len(g), int)]
    Y, sh = mp.separate_bodies(X, body, gap=0.004)
    from scipy.spatial import cKDTree
    d = cKDTree(Y[body == 0, :2]).query(Y[body == 1, :2])[0].min()
    assert d >= 0.004 - 1e-9 and np.abs(sh).max() > 0
    assert np.allclose(Y[:, 2], X[:, 2])                                              # z untouched
    Z, sh0 = mp.separate_bodies(X + np.where(body[:, None] == 1, [0.05, 0, 0], 0), body, gap=0.004)
    assert np.abs(sh0).max() == 0                                                     # apart already: left alone


def _fake_assets():
    cats = ["burger", "steak", "cookies", "broccoli", "sushi", "peach", "tofu", "waffle", "kiwi", "gyoza", "berries", "nuggets"]
    out = []
    for k, cat in enumerate(cats):
        for j in range(2):
            ext = [0.03 + 0.006 * k, 0.028 + 0.005 * k, 0.02 + 0.002 * k]
            out.append({"id": f"mf3d_{cat}_{j}", "source": "metafood3d", "name": cat, "category": cat, "object": f"{cat}_{j}",
                        "path": f"/x/{cat}_{j}.obj", "fmt": "obj", "to_m": 1.0, "volume_ml": 8.0 + 12 * k, "mass_g": 70.0,
                        "procedural": False, "generated": False, "watertight": True, "volume_ok": True,
                        "container_shaped": False, "extent_m": ext, "up_axis": "Z", "serve": "plated", "kcal": 100.0})
    return out


def test_mesh_only_scene_spec(tmp_path):
    from synth import spec_hard
    from synth.spec_hard import sample_scene_hard
    spec_hard.enable_mesh_only("alternate", (2, 4), rejects={"mf3d_burger_0", "mf3d_burger_1", "steak"})
    try:
        assert spec_hard.MESH_ONLY["scale"] == (0.95, 1.05)
        n_items = 0
        for i in range(12):
            sp = sample_scene_hard(np.random.default_rng([5, i]), _fake_assets(), tmp_path / f"s{i}", f"s5{i:05d}", n_views=4, res_scale=0.25)
            its = sp["items"]
            n_items += len(its)
            polys = []
            for it in its:
                assert it["init_euler"][:2] == [0.0, 0.0]                              # capture pose, no tumble
                assert 0.95 - 1e-9 <= it["scale"] <= 1.05 + 1e-9
                assert it["category"] not in ("burger", "steak")
                polys.append(np.asarray(it["footprint_xy"]))
            for k, a in enumerate(polys):
                for b in polys[k + 1:]:
                    assert mp.poly_distance(a, b) >= spec_hard.MESH_ONLY["margin_m"] - 1e-9
            cj = sp["container"]
            if its and cj["kind"] == "plate":
                assert all(np.linalg.norm(p, axis=1).max() <= cj["R"] for p in polys)
            if its:
                assert sp["mesh_only"]["gap_m"] > 0 and sp["mesh_only"]["placed"] == len(its)
        assert n_items >= 12
    finally:
        spec_hard.MESH_ONLY = None


def test_penetration_depth():
    from synth.geometry import box_mesh
    V, F = box_mesh(0.04, 0.04, 0.02)
    V, F = np.asarray(V, float), np.asarray(F)
    deep, pair = mp.penetration_mm({1: (V, F), 2: (V + [0.03, 0, 0], F)})
    assert deep > 8 and pair is not None                                              # 1 cm overlap
    assert mp.penetration_mm({1: (V, F), 2: (V + [0.0405, 0, 0], F)})[0] < 1.0       # apart
    assert mp.penetration_mm({1: (V, F), 2: (V + [0.0395, 0, 0], F)})[0] < mp.PEN_MM  # touching within the slack


INDEX = Path("/tmp/foodseg-pics/work/assets_mf3d.jsonl")


def _real_assets():
    return [json.loads(line) for line in INDEX.read_text().splitlines() if line.strip()]


@pytest.mark.skipif(not INDEX.exists(), reason="real asset index not available")
def test_real_index_plates_get_a_mix_and_bowls_several_pieces():
    from dataclasses import replace
    from synth.geometry import sample_container
    A = [a for a in _real_assets() if a.get("role", "food") == "food"]
    kinds_plate, pieces_bowl, big_share = [], [], []
    for sd in range(60):
        rng = np.random.default_rng(sd)
        c = sample_container(rng, "plate", p_square=0.5)
        fm = c.fit_r * 0.128 / (c.R + c.rim_w)
        cap = mp.USABLE_FRAC["plate"] * np.pi * fm ** 2
        pcs = mp.pick_items(rng, A, "plate", (2, 4), cap, max_plate_r=fm)
        kinds_plate.append(len({p["group"] for p in pcs}))
        areas = {}
        for p in pcs:
            areas[p["group"]] = areas.get(p["group"], 0) + mp.inflated_area(mp.footprint_poly(p["asset"]), p["scale"])
        big_share.append(max(areas.values()) / cap)
        c = sample_container(rng, "bowl", p_square=0.5)
        k = rng.uniform(*mp.BOWL_SCALE)
        c = replace(c, R=c.R * k, H=c.H * k, rim_w=c.rim_w * k)
        b = {"floor": c.floor, "H": c.H, "z_in": c.z_in, "R": c.R}
        pcs = mp.pick_items(rng, A, "bowl", (2, 4), mp.USABLE_FRAC["bowl"] * np.pi * mp.bowl_use_r(c) ** 2, bowl=b, max_plate_r=c.R)
        pl, _ = mp.place_items(rng, pcs, c.z_in, 0.9 * c.R, c.H) if pcs else ([], [])
        pieces_bowl.append(len(pl))
    assert min(kinds_plate) >= 2 and np.mean(kinds_plate) >= 2.3         # never one scan alone on a plate
    assert max(big_share) <= mp.GROUP_SHARE + 1e-9                       # no kind takes more than its share
    assert np.mean(np.array(pieces_bowl) >= 2) >= 0.5 and min(pieces_bowl) >= 1


def test_serving_ok_rules():
    assert not mp.serving_ok("plate", 1, 1)                 # a lone 232 mL apple is not a serving
    assert not mp.serving_ok("plate", 1, 4)                 # nor four copies on a plate
    assert mp.serving_ok("plate", 2, 2)
    assert mp.serving_ok("bowl", 1, 3) and not mp.serving_ok("bowl", 1, 1)


@pytest.mark.skipif(not INDEX.exists(), reason="real asset index not available")
def test_mesh_only_scenes_are_servings_and_log_one_line(tmp_path, capsys):
    from synth import spec_hard
    from synth.spec_hard import sample_scene_hard
    spec_hard.enable_mesh_only("alternate", (2, 4))
    try:
        assets = _real_assets()
        for i in range(901000, 901016):
            sp = sample_scene_hard(np.random.default_rng([901, i]), assets, tmp_path / f"s{i}", f"s{i:06d}", n_views=4, res_scale=0.25)
            assert mp.serving_ok(sp["container"]["kind"], len({it["category"] for it in sp["items"]}), len(sp["items"])), i
            assert sp["mesh_only"]["placed_list"] and sp["mesh_only"]["dish"]
        out = capsys.readouterr().out
        assert out.count("[mesh-only] s901000") >= 1 and "picked" in out and "placed" in out and "dropped" in out
    finally:
        spec_hard.MESH_ONLY = None
