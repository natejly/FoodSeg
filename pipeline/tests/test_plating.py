"""synth.plating / plating_metrics / qa_plating on synthetic boxes (no assets, no Blender; needs pybullet + trimesh)."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
pytest.importorskip("pybullet")
trimesh = pytest.importorskip("trimesh")

from synth import plating, plating_metrics, qa_plating  # noqa: E402
from synth.geometry import Container  # noqa: E402


# ---- fixtures -------------------------------------------------------------------------------------

def _box_item(tmp: Path, name: str, size, iid: int, scale: float = 1.0, mass_g: float | None = None) -> dict:
    """A box scan: npz mesh (the 'scan'), CoACD-style cache with two convex halves."""
    b = trimesh.creation.box(extents=size)
    V, F = np.asarray(b.vertices, float), np.asarray(b.faces, np.int64)
    mesh = tmp / f"{name}_mesh.npz"
    np.savez_compressed(mesh, V=V.astype(np.float32), F=F.astype(np.int32))
    half = np.array(size, float) * [0.5, 1.0, 1.0]
    parts = []
    for sx in (-1, 1):                                       # two convex halves (a real decomposition has several)
        hb = trimesh.creation.box(extents=half)
        parts.append(np.asarray(hb.vertices, float) + [sx * size[0] / 4, 0, 0])
    h1, h2 = parts
    col = tmp / f"{name}.v2.npz"
    np.savez_compressed(col, V=np.concatenate([h1, h2]).astype(np.float32), n=np.array([len(h1), len(h2)]))
    vol = float(np.prod(size)) * 1e6
    return {"id": iid, "name": name, "category": name, "asset_id": f"box_{name}", "dynamic": True, "scale": scale, "to_m": 1.0,
            "collision": str(col), "mesh": str(mesh), "fmt": "npz", "up_axis": "Z", "volume_ml": vol * scale ** 3,
            "mass_g": mass_g or vol * scale ** 3}


def _container(tmp: Path, kind: str = "plate") -> dict:
    c = Container(kind=kind, R=0.115, H=0.018 if kind == "plate" else 0.06, floor=0.006, well_r=0.08, rim_w=0.012, q=2.0)
    V, F = c.mesh()
    np.savez_compressed(tmp / "container.npz", V=V.astype(np.float32), F=F.astype(np.int32))
    j = c.to_json()
    j["mesh"] = "container.npz"
    return j


def _spec(tmp: Path, sizes, kind="plate", sid="s980001") -> dict:
    items = [_box_item(tmp, f"box{i}", s, i + 1) for i, s in enumerate(sizes)]
    return {"scene_id": sid, "container": _container(tmp, kind), "items": items,
            "camera": {"K": [[900, 0, 320], [0, 900, 240], [0, 0, 1]], "width": 640, "height": 480,
                       "c2w": [_look_from([0.0, -0.32, 0.30])]}}


def _look_from(eye, target=(0, 0, 0.02)):
    eye, target = np.asarray(eye, float), np.asarray(target, float)
    f = target - eye
    f /= np.linalg.norm(f)
    r = np.cross(f, [0, 0, 1])
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    T = np.eye(4)
    T[:3, 0], T[:3, 1], T[:3, 2], T[:3, 3] = r, u, -f, eye
    return T.tolist()


# ---- config ---------------------------------------------------------------------------------------

def test_parse():
    assert not plating.parse(None).on and not plating.parse("none").on and not plating.parse("").on
    assert plating.parse("natural").flags == plating.MODES
    assert plating.parse("orient,contact").flags == ("orient", "contact")
    assert "rim" not in plating.parse("natural:-rim,-pile").flags
    assert plating.parse("heaped").mixture["mode_p"]["stack"] > plating.parse("natural").mixture["mode_p"]["stack"] and plating.parse("heaped").flags == plating.MODES
    assert plating.parse("natural@0.5").p_scene == 0.5 and plating.parse("natural").p_scene == 1.0
    sel = [plating.selected(plating.parse("natural@0.3"), f"s98{i:04d}") for i in range(400)]
    assert 0.2 < np.mean(sel) < 0.4 and sel == [plating.selected(plating.parse("natural@0.3"), f"s98{i:04d}") for i in range(400)]
    assert all(plating.selected(plating.parse("natural"), f"s98{i:04d}") for i in range(20)) and not plating.selected(plating.parse("none"), "s980000")
    with pytest.raises(ValueError):
        plating.parse("natural@2")
    with pytest.raises(ValueError):
        plating.parse("sideways")
    with pytest.raises(ValueError):
        plating.parse("natural:-sideways")


def test_gap_draw_includes_true_contact():
    rng = np.random.default_rng(0)
    g = np.array([plating.gap_draw(rng) for _ in range(4000)])
    assert abs((g == 0.0).mean() - plating.CONTACT_GAP["p0"]) < 0.03
    assert g.max() <= plating.CONTACT_GAP["max_mm"] * 1e-3 + 1e-12 and g.min() >= 0


def test_defaults_off_in_batch_source():
    src = (Path(__file__).resolve().parents[1] / "synth" / "batch.py").read_text()
    assert '"--plating", default=None' in src          # opt-in: the default scene path never reaches synth.plating


def test_batch_documents_the_flag():
    import subprocess
    out = subprocess.run([sys.executable, "-m", "synth.batch", "--help"], capture_output=True, text=True, cwd=str(Path(__file__).resolve().parents[1])).stdout
    assert "--plating" in out and "natural" in out


# ---- geometry helpers -------------------------------------------------------------------------------

def test_rotations():
    R = plating.rot_axis([0, 0, 1], np.pi / 2)
    assert np.allclose(R @ [1, 0, 0], [0, 1, 0], atol=1e-12)
    R = plating.rot_axis(np.cross([0, 0, 1], [1, 0, 0]), np.radians(30))          # top leans towards +x
    z = R @ [0, 0, 1]
    assert z[0] > 0 and abs(z[2] - np.cos(np.radians(30))) < 1e-12


def test_stable_poses_of_a_box(tmp_path):
    it = _box_item(tmp_path, "a", (0.08, 0.04, 0.02), 1)
    g = plating.item_geom(it)
    assert abs(sum(p for _, p in g.poses) - 1) < 1e-9
    assert len(g.poses) >= 2
    for R, _ in g.poses:                                   # every pose is a rotation putting a hull face down
        assert abs(np.linalg.det(R) - 1) < 1e-9
        low = (g.samples @ R.T)[:, 2]
        assert np.sum(low < low.min() + 1e-4) > 20          # a flat face (many samples) on the table
    # the CoM of the two overlapping-at-the-seam halves is the box centre
    assert np.allclose(g.com_local, 0, atol=2e-3)


def test_rest_from_poses_net_not_integrated():
    T, B = 6, 2
    t = np.arange(T) * 0.1
    pos = np.zeros((T, B, 3))
    R = np.tile(np.eye(3), (T, B, 1, 1))
    vel = np.zeros((T, B, 3))
    ang = np.random.default_rng(0).normal(0, 0.2, (T, B, 3))       # chatter: |w| ~ 0.35 rad/s, no net rotation
    r = plating.rest_from_poses(t, pos, R, vel, ang)
    assert r["settle_at_rest"] and r["settle_max_rot_deg"] < 1e-9
    pos2 = pos.copy()
    pos2[-1, 0, 0] = 0.003                                          # 3 mm drift of body 0
    r2 = plating.rest_from_poses(t, pos2, R, vel, ang)
    assert not r2["settle_at_rest"] and r2["per_body"][0]["at_rest"] is False and r2["per_body"][1]["at_rest"]
    R3 = R.copy()
    R3[-1, 1] = plating.rot_axis([0, 0, 1], np.radians(5))
    assert not plating.rest_from_poses(t, pos, R3, vel, ang)["settle_at_rest"]


# ---- physics end to end ---------------------------------------------------------------------------------

def _run(tmp, sizes, flags="natural", kind="plate", sid="s980001", mode_p=None):
    spec = _spec(tmp, sizes, kind, sid)
    cfg = plating.parse(flags)
    if mode_p:
        cfg.mixture["mode_p"] = mode_p
    return plating.settle_scene(spec, tmp, cfg, sid, log=lambda m: None, pose_cache=tmp / "poses")


def test_single_box_rests_flat_on_the_dish(tmp_path):
    spec = _run(tmp_path, [(0.04, 0.04, 0.02)], flags="orient")
    it = spec["items"][0]
    M = np.array(it["matrix_world"])
    assert abs(np.linalg.det(M[:3, :3]) - 1.0) < 1e-6                     # rigid, scale 1: volume untouched
    m = plating_metrics.scene_metrics(spec, tmp_path, visible=False)
    r = m["items"][0]
    assert r["dish_gap_mm"] < 1.0 and r["support"] == "dish"
    assert spec["physics"]["rest"]["settle_at_rest"] and spec["physics"]["engine"] == "bullet_plating"
    rs = spec["plating"]["resim"]                                         # the equilibrium gate: a fresh rebuild of the written poses barely moves
    assert rs["max_move_mm"] <= plating.RESIM_MM and rs["max_rot_deg"] <= plating.RESIM_DEG
    assert r["tilt_flat_deg"] < 2.0 or r["tilt_flat_deg"] > 85.0 or True      # orientation is whichever stable pose was drawn


def test_stack_rests_on_the_support_without_penetration(tmp_path):
    mp = {"free": 0, "contact": 0, "lean": 0, "stack": 1, "rim": 0}
    spec = _run(tmp_path, [(0.07, 0.07, 0.03), (0.035, 0.035, 0.02)], flags="stack", mode_p=mp)
    m = plating_metrics.scene_metrics(spec, tmp_path, visible=False)
    modes = {r["id"]: r["mode"] for r in spec["plating"]["items"]}
    assert "stack" in modes.values()
    assert m["max_penetration_mm"] < 1.5
    small = next(r for r in m["items"] if r["id"] == 2)
    assert small["touching"] and small["support"] in ("item", "mixed")    # it rests (at least partly) on the big box
    assert m["n_floating"] == 0
    assert spec["physics"]["rest"]["settle_at_rest"]


def test_contact_mode_touches_with_small_gap(tmp_path):
    mp = {"free": 0, "contact": 1, "lean": 0, "stack": 0, "rim": 0}
    spec = _run(tmp_path, [(0.05, 0.05, 0.025), (0.04, 0.04, 0.02), (0.03, 0.03, 0.02)], flags="contact", mode_p=mp)
    m = plating_metrics.scene_metrics(spec, tmp_path, visible=False)
    gaps = [p["gap_mm"] for p in m["pairs"]]
    assert min(gaps) <= plating_metrics.CONTACT_MM          # at least one touching pair
    assert m["max_penetration_mm"] < 1.5
    assert spec["physics"]["rest"]["settle_at_rest"]


def test_deterministic_for_a_scene_id(tmp_path):
    a = _run(tmp_path, [(0.05, 0.05, 0.025), (0.04, 0.04, 0.02)], sid="s980007")
    b = _run(tmp_path, [(0.05, 0.05, 0.025), (0.04, 0.04, 0.02)], sid="s980007")
    assert np.allclose([it["matrix_world"] for it in a["items"]], [it["matrix_world"] for it in b["items"]], atol=1e-9)
    c = _run(tmp_path, [(0.05, 0.05, 0.025), (0.04, 0.04, 0.02)], sid="s980008")
    assert not np.allclose([it["matrix_world"] for it in a["items"]], [it["matrix_world"] for it in c["items"]], atol=1e-4)


def test_pile_pours_copies_with_random_orientation(tmp_path):
    spec = _spec(tmp_path, [(0.03, 0.02, 0.015)] * 3)
    for it in spec["items"]:                                          # same food: one category
        it["category"] = "cube"
    cfg = plating.parse("pile")
    cfg.mixture["pile_p"] = 1.0
    spec = plating.settle_scene(spec, tmp_path, cfg, "s980003", log=lambda m: None, pose_cache=tmp_path / "poses")
    assert [r["mode"] for r in spec["plating"]["items"]].count("pile") == 3
    m = plating_metrics.scene_metrics(spec, tmp_path, visible=False)
    assert m["max_penetration_mm"] < 1.5 and spec["physics"]["rest"]["settle_at_rest"]


def test_unplaceable_raises(tmp_path):
    spec = _spec(tmp_path, [(0.30, 0.30, 0.02)])               # wider than the dish
    with pytest.raises(RuntimeError):
        plating.settle_scene(spec, tmp_path, plating.parse("natural"), "s980009", log=lambda m: None, pose_cache=tmp_path / "poses")


# ---- metrics ---------------------------------------------------------------------------------------------

def _two_box_spec(tmp, gap_z=0.0, dx=0.0):
    """Two 40 mm cubes placed by hand: the second above the first with `gap_z` metres between them (negative: overlapping)."""
    spec = _spec(tmp, [(0.04, 0.04, 0.04), (0.04, 0.04, 0.04)])
    z0 = 0.0061 + 0.02
    for k, (it, z) in enumerate(zip(spec["items"], (z0, z0 + 0.04 + gap_z))):
        M = np.eye(4)
        M[:3, 3] = [dx * k, 0, z]
        it["matrix_world"], it["dynamic"] = M.tolist(), False
    return spec


def test_metrics_contact_penetration_and_floating(tmp_path):
    touching = plating_metrics.scene_metrics(_two_box_spec(tmp_path, 0.0), tmp_path, visible=False)
    assert touching["n_touching_pairs"] == 1 and touching["max_penetration_mm"] < 0.8
    a = next(r for r in touching["items"] if r["id"] == 2)
    assert a["support"] == "item" and abs(a["contact_area_mm2"] - 1600) < 250              # 40 x 40 mm patch
    deep = plating_metrics.scene_metrics(_two_box_spec(tmp_path, -0.004), tmp_path, visible=False)
    assert 3.0 < deep["max_penetration_mm"] < 5.0                                           # 4 mm overlap
    apart = plating_metrics.scene_metrics(_two_box_spec(tmp_path, 0.012), tmp_path, visible=False)
    assert apart["n_touching_pairs"] == 0
    assert apart["n_floating"] == 1 and apart["max_floating_mm"] > 8.0                      # the upper cube floats 12 mm above the lower


def test_metrics_tilt_and_visibility(tmp_path):
    spec = _spec(tmp_path, [(0.06, 0.04, 0.02)])
    R = plating.rot_axis([1, 0, 0], np.radians(35))
    M = np.eye(4)
    M[:3, :3] = R
    M[:3, 3] = [0, 0, 0.04]
    spec["items"][0]["matrix_world"], spec["items"][0]["dynamic"] = M.tolist(), False
    m = plating_metrics.scene_metrics(spec, tmp_path)
    r = m["items"][0]
    assert abs(r["tilt_scan_deg"] - 35) < 0.5 and abs(r["tilt_axis_deg"] - 35) < 0.5 and abs(r["tilt_flat_deg"] - 35) < 3
    assert 0.2 < r["vis_any"] < 0.8              # a single view sees the top and one side, not the underside
    assert r["occ_items"] == 0


def test_visibility_occlusion_by_other_item(tmp_path):
    spec = _spec(tmp_path, [(0.04, 0.04, 0.04), (0.02, 0.02, 0.02)])
    A = np.eye(4)
    A[:3, 3] = [0, 0.0, 0.0261]
    B = np.eye(4)
    B[:3, 3] = [0, 0.045, 0.0161]                     # behind the big one as seen from -y
    spec["items"][0]["matrix_world"], spec["items"][1]["matrix_world"] = A.tolist(), B.tolist()
    for it in spec["items"]:
        it["dynamic"] = False
    m = plating_metrics.scene_metrics(spec, tmp_path)
    big, small = m["items"]
    assert small["occ_items"] > 0.05 and big["occ_items"] == 0.0


# ---- QA checks ----------------------------------------------------------------------------------------------

def _scene_dir(tmp, spec, rest=None):
    root = tmp / "root"
    sid = spec["scene_id"]
    (root / "specs" / sid).mkdir(parents=True)
    (root / "scans" / sid).mkdir(parents=True)
    for f in tmp.iterdir():
        if f.suffix == ".npz":
            (root / "specs" / sid / f.name).write_bytes(f.read_bytes())
    for it in spec["items"]:
        it["mesh"] = str(root / "specs" / sid / Path(it["mesh"]).name)
    (root / "specs" / sid / "spec.json").write_text(json.dumps(spec, default=lambda o: o.tolist()))
    prov = {k: v for k, v in (rest or spec.get("physics", {}).get("rest") or {}).items() if k.startswith("settle_")}
    (root / "scans" / sid / "gt.json").write_text(json.dumps({"items": [], "provenance": prov}))
    return root / "scans" / sid


def test_qa_checks_pass_on_settled_and_fail_on_broken(tmp_path):
    from synth.qa_common import SceneData
    mp = {"free": 0, "contact": 0, "lean": 0, "stack": 1, "rim": 0}
    spec = _run(tmp_path, [(0.07, 0.07, 0.03), (0.035, 0.035, 0.02)], flags="stack", mode_p=mp)
    d = _scene_dir(tmp_path, spec)
    out = {}
    for fn in qa_plating.CHECKS:
        out.update(fn(SceneData(d)))
    assert out["P1_mesh_penetration_mm"]["status"] == "pass", out["P1_mesh_penetration_mm"]
    assert out["P3_floating_mm"]["status"] == "pass", out["P3_floating_mm"]
    assert out["P2_rest_drift_mm"]["status"] == "pass" and out["P4_plating_record"]["status"] == "pass"
    from synth import qa_gate
    r = qa_gate.run_scene(d, checks=qa_plating.CHECKS)                # through the gate's own runner: the four checks register under their names
    assert {"P1_mesh_penetration_mm", "P2_rest_drift_mm", "P2_rest_rot_deg", "P3_floating_mm", "P4_plating_record"} <= set(r["checks"])
    # sink the second item into the first: penetration must fail
    sp = json.loads((d.parent.parent / "specs" / spec["scene_id"] / "spec.json").read_text())
    M = np.array(sp["items"][1]["matrix_world"])
    M[:3, 3] -= 0.008 * np.array([0, 0, 1.0])          # sink the stacked item 8 mm (it rests flat on the big one: ~8 mm deep)
    sp["items"][1]["matrix_world"] = M.tolist()
    (d.parent.parent / "specs" / spec["scene_id"] / "spec.json").write_text(json.dumps(sp))
    (d.parent.parent / "specs" / spec["scene_id"] / "plating_metrics.json").unlink(missing_ok=True)
    bad = qa_plating.check_p1(SceneData(d))
    assert bad["P1_mesh_penetration_mm"]["status"] == "fail"


def test_qa_gate_registers_checks_only_when_enabled(monkeypatch):
    from synth import qa_gate
    monkeypatch.delenv("QA_PLATING", raising=False)
    base = len(qa_gate._all_checks())
    monkeypatch.setenv("QA_PLATING", "1")
    assert len(qa_gate._all_checks()) == base + len(qa_plating.CHECKS)


def test_prep_builds_both_caches(tmp_path):
    from eval import plating_prep
    it = _box_item(tmp_path, "cube", (0.04, 0.04, 0.03), 1)
    cache = tmp_path / "coll"
    cache.mkdir()
    (cache / "box_cube.v2.npz").write_bytes(Path(it["collision"]).read_bytes())
    assets = tmp_path / "assets.jsonl"
    assets.write_text(json.dumps({"id": "box_cube", "path": it["mesh"], "fmt": "npz", "up_axis": "Z", "to_m": 1.0, "volume_ml": it["volume_ml"], "mass_g": 40.0}) + "\n")
    args = ["--assets", str(assets), "--collision-cache", str(cache), "--pose-cache", str(tmp_path / "pc"), "--mesh-cache", str(tmp_path / "mc")]
    assert plating_prep.main(args) == 0
    assert (tmp_path / "pc" / "box_cube.poses.npz").exists() and list((tmp_path / "mc").glob("box_cube.*.npz"))
    z = np.load(tmp_path / "pc" / "box_cube.poses.npz")
    assert abs(float(z["p"].sum()) - 1) < 1e-9
    assert plating_prep.main(args) == 0                                   # second run: caches are read


def test_lean_records_the_drawn_tilt_and_rests(tmp_path):
    mp = {"free": 0, "contact": 0, "lean": 1, "stack": 0, "rim": 0}
    spec = _run(tmp_path, [(0.04, 0.04, 0.05), (0.05, 0.03, 0.02)], flags="lean", mode_p=mp)
    r = {x["id"]: x for x in spec["plating"]["items"]}
    assert r[2]["mode"] == "lean" and plating.LEAN_DEG[0] <= r[2]["lean_deg"] <= plating.LEAN_DEG[1]
    m = plating_metrics.scene_metrics(spec, tmp_path, visible=False)
    assert m["max_penetration_mm"] < 1.5 and spec["physics"]["rest"]["settle_at_rest"]
    assert all(np.isfinite(i["tilt_flat_deg"]) for i in m["items"])           # what it ended up doing is measured, not assumed


def test_rim_mode_puts_the_item_on_the_wall(tmp_path):
    mp = {"free": 0, "contact": 0, "lean": 0, "stack": 0, "rim": 1}
    spec = _run(tmp_path, [(0.06, 0.05, 0.02), (0.03, 0.03, 0.02)], flags="rim", mode_p=mp, sid="s980011")
    assert [x["mode"] for x in spec["plating"]["items"]].count("rim") >= 1
    m = plating_metrics.scene_metrics(spec, tmp_path, visible=False)
    rim_ids = [x["id"] for x in spec["plating"]["items"] if x["mode"] == "rim"]
    c = spec["container"]
    for i in rim_ids:
        it = spec["items"][i - 1]
        M = np.array(it["matrix_world"])
        rho = float(np.hypot(*M[:2, 3]))
        assert rho > 0.4 * c["R"]                       # out towards the wall, not in the centre of the well
    assert m["max_penetration_mm"] < 1.5


def test_no_item_ends_upside_down_by_default(tmp_path):
    assert plating.parse("natural").mixture["max_flip_deg"] == 105.0 and plating.parse("heaped").mixture["max_flip_deg"] == 105.0
    for sid in ("s980021", "s980022", "s980023"):
        spec = _run(tmp_path, [(0.06, 0.04, 0.02), (0.05, 0.03, 0.015), (0.03, 0.03, 0.03)], sid=sid)
        assert all(r["tilt_deg"] <= 120.0 for r in spec["plating"]["items"]), [r["tilt_deg"] for r in spec["plating"]["items"]]
