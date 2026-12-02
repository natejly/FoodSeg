"""foodscan.main on synthetic scans in oracle mode (names + masks given: no VLM, no SAM 3, no GPU)."""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import make_truedepth_scan as mtd  # noqa: E402
from foodscan import main as fm  # noqa: E402
from _data_gate import needs_fndds  # noqa: E402

REPO = HERE.parents[1]
SCHEMA_ITEM = {"id", "name", "name_source", "kind", "footprint_cm2", "volume_ml", "volume_envelope_ml", "mass_g", "density_g_per_ml",
               "kcal", "protein_g", "carb_g", "fat_g", "nutrition_source", "mass_confidence", "warnings", "mask_color"}
SCHEMA_MEAL = {"schema_version", "scan", "status", "warnings", "config", "timings_s", "totals", "items", "capture_mode", "pose_source"}


def _lidar_scan(root: Path, frames: int = 48):
    """LiDAR-style scan (256x192 depth + conf/, ARKit y-up poses, 72 mL box + 84.8 mL cylinder) with oracle masks at depth resolution.
    The old tests/make_synthetic_scan.py box scan has a z-up world, which the main path (ARKit y-up) cannot use, so this reuses the
    TrueDepth scene geometry and rotates the poses into ARKit's y-up world."""
    scan, masks = root / "lidar", root / "lidar_masks"
    for d in ("rgb", "depth", "smooth_depth", "conf"):
        (scan / d).mkdir(parents=True)
    masks.mkdir()
    M = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1.0]])      # z-up scene -> y-up ARKit world
    Kr = mtd.K_RGB / np.array([[2], [2], [1]])
    Kr[2, 2] = 1
    Kd = np.diag([256 / 640, 192 / 480, 1.0]) @ Kr
    rng = np.random.default_rng(0)
    with open(scan / "frames.jsonl", "w") as f:
        for i in range(frames):
            T = mtd.orbit_pose(i, frames)
            d_w, d_cv = mtd._rays(T, 256, 192, Kd)
            t, mat = mtd.cast(T[:3, 3], d_w)
            z = (t / np.linalg.norm(d_cv, axis=1)).reshape(192, 256)
            z = z + rng.normal(0, 0.0015, z.shape) * (z / 0.3) ** 2
            z = np.where(np.isfinite(z) & (z >= 0.15) & (z <= 0.5), z, 0).astype("<f4")
            z.tofile(scan / "depth" / f"{i:06d}.f32")
            z.tofile(scan / "smooth_depth" / f"{i:06d}.f32")
            np.full((192, 256), 2, np.uint8).tofile(scan / "conf" / f"{i:06d}.u8")
            Image.fromarray(np.full((480, 640, 3), 150, np.uint8)).save(scan / "rgb" / f"{i:06d}.jpg")
            Image.fromarray(np.where(mat == 2, 1, np.where(mat == 3, 2, 0)).astype(np.uint8).reshape(192, 256)).save(masks / f"{i:06d}.png")
            f.write(json.dumps({"index": i, "timestamp": i / 15.0, "trackingState": "normal", "intrinsics": Kr.tolist(),
                                "transform": (M @ T).tolist(), "imageWidth": 640, "imageHeight": 480,
                                "depthWidth": 256, "depthHeight": 192}) + "\n")
    (scan / "meta.json").write_text(json.dumps({"formatVersion": 1, "app": "synthetic", "device": "synthetic", "savedFrames": frames,
                                                "depthSource": "lidar", "poseSource": "arkit"}))
    return scan, masks


def _truedepth_scan(root: Path, frames: int = 48):
    """TrueDepth fixture (640x480 depth, no conf/, poseSource none, 72 mL box + 84.8 mL cylinder) with oracle masks."""
    scan = root / "td"
    mtd.write_scan(scan, frames=frames, rgb_scale=2)
    gt = np.load(scan / "gt_poses.npy")
    Kr = mtd.K_RGB / np.array([[2], [2], [1]])
    Kr[2, 2] = 1
    Kd = np.diag([mtd.D_W / (mtd.RGB_W // 2), mtd.D_H / (mtd.RGB_H // 2), 1.0]) @ Kr
    masks = root / "td_masks"
    masks.mkdir()
    for i in range(frames):
        d_w, _ = mtd._rays(gt[i], mtd.D_W, mtd.D_H, Kd)
        _, mat = mtd.cast(gt[i, :3, 3], d_w)
        Image.fromarray(np.where(mat == 2, 1, np.where(mat == 3, 2, 0)).astype(np.uint8).reshape(mtd.D_H, mtd.D_W)).save(masks / f"{i:06d}.png")
    return scan, masks


@pytest.fixture(scope="module")
def lidar(tmp_path_factory):
    root = tmp_path_factory.mktemp("lidar")
    scan, masks = _lidar_scan(root)
    out = root / "out"
    return scan, masks, out, fm.run(scan, out, names=["rice", "kiwi"], masks_dir=masks, plated_stack=False)


@pytest.fixture(scope="module")
def truedepth(tmp_path_factory):
    root = tmp_path_factory.mktemp("td")
    scan, masks = _truedepth_scan(root)
    out = root / "out"
    return scan, masks, out, fm.run(scan, out, names=["rice", "kiwi"], masks_dir=masks, plated_stack=False)


def test_result_schema_v1(lidar):
    scan, masks, out, res = lidar
    assert res["schema_version"] == 1 and SCHEMA_MEAL <= set(res) and res["capture_mode"] in ("lidar", "truedepth")
    assert res["capture_mode"] == "lidar" and TRUEDEPTH_OK(res) and res["pose_source"] == "arkit"
    assert res["status"] in ("ok", "partial") and len(res["items"]) == 2
    assert SCHEMA_ITEM <= set(res["items"][0])
    assert set(res["totals"]) == {"kcal", "protein_g", "carb_g", "fat_g", "mass_g"}
    assert res["config"]["settings"] == {**fm.SETTINGS, "plated_stack": False} and "git_commit" in res["config"] and res["timings_s"]["total"] > 0
    assert res["learned"]["applied"] is False and "plated stack off" in res["learned"]["reason"]      # additive block: the learned correction did not run
    assert json.loads((out / "result.json").read_text()) == res
    assert (out / "overlay.png").stat().st_size > 0 and Image.open(out / "overlay.png").size[0] > 0


def TRUEDEPTH_OK(res):
    return fm.TRUEDEPTH_WARNING not in res["warnings"]


def test_truedepth_main_path_e2e(truedepth):
    """TrueDepth scan (poseSource none -> depth odometry), merged defaults incl. pose_refine, 640x480 depth and no conf/ folder."""
    scan, masks, out, res = truedepth
    assert not (scan / "conf").exists()                       # (b) 640x480 depth with no conf/ goes through the main path
    assert res["status"] == "ok" and res["capture_mode"] == "truedepth", res["warnings"]
    assert res["pose_source"] == "odometry"
    vols = {it["name"]: it["volume_ml"] for it in res["items"]}
    assert abs(vols["rice"] - mtd.BOX_ML) / mtd.BOX_ML < 0.10, vols
    assert abs(vols["kiwi"] - mtd.CYL_ML) / mtd.CYL_ML < 0.10, vols


def test_truedepth_scan_flagged(truedepth):
    assert truedepth[3]["capture_mode"] == "truedepth" and fm.TRUEDEPTH_WARNING in truedepth[3]["warnings"]


def test_volume_close_to_gt(lidar):
    vols = {it["name"]: it["volume_ml"] for it in lidar[3]["items"]}
    assert abs(vols["rice"] - 72.0) / 72.0 < 0.10 and abs(vols["kiwi"] - 84.8) / 84.8 < 0.10, vols


@needs_fndds
def test_recompute_same_name_matches_pipeline(truedepth):
    res = truedepth[3]
    again = fm.recompute(res, {it["id"]: it["name"] for it in res["items"]}, set())
    assert again["items"] == res["items"] and again["totals"] == res["totals"]
    rice = next(it for it in res["items"] if it["name"] == "rice")
    fm._price(rice2 := {**rice, "warnings": []})                # same pricing call as a rename: matches the pipeline's mass
    assert rice2["mass_g"] == pytest.approx(rice["mass_g"], rel=1e-9) and rice2["kcal"] == pytest.approx(rice["kcal"], rel=1e-9)


def test_no_items_is_failed(tmp_path):
    scan, masks = _lidar_scan(tmp_path, frames=8)
    for p in masks.glob("*.png"):
        Image.fromarray(np.zeros((192, 256), np.uint8)).save(p)
    (masks / "instances.json").write_text("{}")
    res = fm.run(scan, tmp_path / "out", names=["rice"], masks_dir=masks)
    assert res["status"] == "failed" and res["warnings"] and res["totals"]["kcal"] is None and res["items"] == []


def _meal():
    """A priced one-item result built without running the pipeline."""
    it = {"id": 1, "name": "rice", "name_source": "vlm", "volume_ml": 200.0, "volume_envelope_ml": 200.0, "mass_volume_ml": 200.0,
          "footprint_cm2": 60.0, "height_mm": 40.0, "mask_color": "#e6194b", "warnings": []}
    it2 = {**it, "id": 2, "name": "kiwi", "volume_ml": 80.0, "volume_envelope_ml": 80.0, "mass_volume_ml": 80.0, "mask_color": "#3cb44b"}
    for i in (it, it2):
        fm._price(i)
    items = [it, it2]
    totals, _ = fm._totals(items)
    return {"schema_version": 1, "scan": "x", "status": "ok", "capture_mode": "lidar", "warnings": [], "config": {}, "timings_s": {},
            "totals": totals, "items": items}


@needs_fndds
def test_recompute_rename_changes_mass():
    r = _meal()
    new = fm.recompute(r, {1: "broccoli"}, set())
    a, b = r["items"][0], new["items"][0]
    assert b["name"] == "broccoli" and b["name_source"] == "user" and new["items"][1]["name_source"] == "vlm"
    assert b["mass_g"] != a["mass_g"] and b["kcal"] != a["kcal"] and b["volume_ml"] == a["volume_ml"] == 200.0
    assert new["totals"]["kcal"] == pytest.approx(b["kcal"] + new["items"][1]["kcal"])
    assert r["items"][0]["name"] == "rice"                       # the input is not mutated


@needs_fndds
def test_recompute_kind_change_warns():
    r = _meal()
    new = fm.recompute(r, {1: "ketchup"}, set())
    assert r["items"][0]["kind"] != new["items"][0]["kind"] and fm.KIND_WARNING in new["items"][0]["warnings"]
    same = fm.recompute(r, {1: "white rice"}, set())            # same kind: no warning
    assert same["items"][0]["kind"] == r["items"][0]["kind"] and fm.KIND_WARNING not in same["items"][0]["warnings"]


@needs_fndds
def test_recompute_unknown_food(monkeypatch):
    r = _meal()
    monkeypatch.setitem(fm.SETTINGS, "rename_fusion", False)     # fusion off: the typed name is priced as before
    monkeypatch.setitem(fm.SETTINGS, "kcal_fallback", False)     # fallback off: the pre-fallback contract (a miss is kcal None, status partial)
    new = fm.recompute(r, {1: "zzz unknown"}, set())
    it = new["items"][0]
    assert it["kcal"] is None and it["mass_g"] is not None and any("no nutrition data" in w for w in it["warnings"])
    assert new["totals"]["kcal"] == pytest.approx(r["items"][1]["kcal"]) and any("totals exclude" in w for w in new["warnings"])
    assert new["status"] == "partial"


@needs_fndds
def test_recompute_generic_rename_keeps_vlm_lookup(monkeypatch):
    r = _meal()
    a = r["items"][1]                                            # kiwi
    new = fm.recompute(r, {2: "fruit"}, set())["items"][1]
    assert new["name"] == "fruit" and new["lookup_name"] == "kiwi" and new["vlm_name"] == "kiwi" and new["name_source"] == "vlm_kept_more_specific"
    assert (new["kcal"], new["mass_g"]) == (a["kcal"], a["mass_g"])
    again = fm.recompute(fm.recompute(r, {2: "fruit"}, set()), {2: "broccoli"}, set())["items"][1]   # a later specific rename still compares with the VLM name
    assert again["name"] == "broccoli" and again["lookup_name"] == "broccoli" and again["name_source"] == "user" and again["vlm_name"] == "kiwi"
    monkeypatch.setitem(fm.SETTINGS, "rename_fusion", False)
    off = fm.recompute(r, {2: "fruit"}, set())["items"][1]
    assert off["lookup_name"] == "fruit" and off["name_source"] == "user" and off["kcal"] != a["kcal"]


def test_recompute_empty_rename_and_old_result():
    r = _meal()
    assert fm.recompute(r, {1: "  "}, set())["items"] == r["items"]
    old = _meal()                                                # a result with no lookup_name/vlm_name: priced from the shown name
    assert "lookup_name" not in old["items"][0] and fm.recompute(old, {}, set())["totals"] == old["totals"]


@needs_fndds
def test_recompute_delete():
    r = _meal()
    new = fm.recompute(r, {}, {1})
    assert [it["id"] for it in new["items"]] == [2]
    assert new["totals"]["kcal"] == pytest.approx(r["totals"]["kcal"] - r["items"][0]["kcal"])
    gone = fm.recompute(r, {}, {1, 2})
    assert gone["status"] == "failed" and gone["totals"]["kcal"] is None and gone["warnings"]


def test_settings_match_best_results():
    """SETTINGS vs the final default table: BEST_RESULTS.md section 8 row "(none)" (carve stack, pose refinement, local support, dish
    surface, view policy), section 3.1/3.3, FINAL_DEFAULTS.md section 2; and run_meal's own resolved defaults."""
    from foodscan import run_meal as rm
    text = (REPO / "results/BEST_RESULTS.md").read_text()
    row = re.search(r"^\| \(none\) \| (.+?) \| Default \|", text, re.M).group(1)
    assert all(w in row for w in ("Carve stack", "pose refinement", "local support", "dish surface", "view policy")), row
    EXPECTED = {"seg_mode": "image", "linker": "covote", "merge": "name", "simplify_names": False, "partition": "columns",
                "volume": "auto", "carve_legacy": False, "carve_view_stride": 1, "carve_shell_model": True,
                "carve_hidden_model": "frac", "pose_refine": True, "pose_refine_kw": rm.POSE_REFINE_DEFAULT_KW,
                "support_local": True, "dish_surface": "flat", "mass_rule": "envelope", "voxel": 0.0015, "rename_fusion": True, "matching": "L1b", "plated_stack": "auto",
                "gpt_assist": False, "gpt_model": "gpt-6.2-sol", "kcal_fallback": "auto"}
    assert fm.SETTINGS == EXPECTED
    assert rm._resolve_defaults(False, None, None, None) == (fm.SETTINGS["pose_refine"], fm.SETTINGS["support_local"], fm.SETTINGS["pose_refine_kw"])
    assert rm.resolve_dish_surface(False, None) == fm.SETTINGS["dish_surface"]
    assert "noise_adapt" not in fm.SETTINGS["pose_refine_kw"]
    import inspect
    d = inspect.signature(rm._run).parameters
    assert d["merge"].default == fm.SETTINGS["merge"] and d["partition"].default == fm.SETTINGS["partition"]
    assert d["volume"].default == fm.SETTINGS["volume"] and d["mass_rule"].default == fm.SETTINGS["mass_rule"]
    assert d["seg_mode"].default == fm.SETTINGS["seg_mode"] and d["linker"].default == fm.SETTINGS["linker"]


def test_no_torch_import_at_module_import():
    code = "import sys; import foodscan.main; assert 'torch' not in sys.modules and 'sam3' not in sys.modules"
    subprocess.run([sys.executable, "-c", code], check=True, cwd=HERE.parent)


@pytest.fixture
def no_sam(monkeypatch):
    """Naming is monkeypatched by each test; SAM 3 must never be reached."""
    from foodscan import segment
    calls = []
    monkeypatch.setattr(segment, "segment_scan", lambda *a, **k: calls.append(1) or (_ for _ in ()).throw(AssertionError("SAM 3 called")))
    return calls


def _check_naming_failed(res, out, calls):
    assert res["status"] == "naming_failed" and res["items"] == [] and res["warnings"] and res["totals"]["kcal"] is None
    assert any("naming failed" in w for w in res["warnings"]) and not calls
    assert json.loads((out / "result.json").read_text()) == res and (out / "overlay.png").exists()


def test_naming_connection_error_is_naming_failed(tmp_path, monkeypatch, no_sam):
    from foodscan import naming
    scan, _ = _lidar_scan(tmp_path, frames=8)

    def boom(*a, **k):
        raise ConnectionError("Connection refused")       # stands in for openai.APIConnectionError
    monkeypatch.setattr(naming, "name_scan", boom)
    _check_naming_failed(fm.run(scan, tmp_path / "out"), tmp_path / "out", no_sam)


def test_generic_names_is_naming_failed(tmp_path, monkeypatch, no_sam):
    from foodscan import naming
    scan, _ = _lidar_scan(tmp_path, frames=8)
    monkeypatch.setattr(naming, "name_scan", lambda *a, **k: [{"name": "food"}])
    _check_naming_failed(fm.run(scan, tmp_path / "out"), tmp_path / "out", no_sam)


def test_poses_kwarg_passed_through(tmp_path, monkeypatch):
    from foodscan import run_meal
    seen = []
    monkeypatch.setattr(fm, "_check_version", lambda ckpt: None)      # two foods = plated stack: the checkpoint pre-check would unpickle it (numpy 2); tested in test_plated_stack.py
    monkeypatch.setattr(run_meal, "run", lambda *a, **k: seen.append(k.get("poses")) or (_ for _ in ()).throw(RuntimeError("stop")))
    scan, masks = _lidar_scan(tmp_path, frames=8)
    for kw, want in (({}, "auto"), ({"poses": "arkit"}, "arkit")):
        with pytest.raises(RuntimeError):
            fm.run(scan, tmp_path / "out", names=["rice", "kiwi"], masks_dir=masks, **kw)
        assert seen[-1] == want


def test_git_commit_falls_back_to_revision_file(tmp_path, monkeypatch):
    def no_git(*a, **k):
        raise FileNotFoundError("git")
    monkeypatch.setattr(fm.subprocess, "run", no_git)
    monkeypatch.setattr(fm, "REPO_ROOT", tmp_path)
    assert fm._git_commit() is None
    (tmp_path / "REVISION").write_text("abc123-dirty\n")
    assert fm._git_commit() == "abc123-dirty"
