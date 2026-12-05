"""Part 2 of the CPU fits (eval.s3deasy_fit: S_fuse, f, S_mid, S_hid, the cell) of docs/S3D_EASY.md 0.9.5 to 0.9.9 on a SYNTHETIC scene of known geometry (tests/s3deasy_synth.py: a sphere on a plane, cameras on a ring, a
toy carve capture), and the 0.7 checks that belong to them: (1) no truth enters the scale step, the fusion, the hull or the completion; (2) the leak guard on the whole path of an arm."""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pytest

trimesh = pytest.importorskip("trimesh")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import s3deasy_synth as SY  # noqa: E402

from eval import s3deasy_fit as F  # noqa: E402
from eval import s3deasy_leak as L  # noqa: E402
from eval import splat_c_fit as SC  # noqa: E402
from eval.splat_s3d.s3d_baseline import baseline_row  # noqa: E402
from eval.splat_s3d.s3d_common import Item  # noqa: E402

V_TRUE = SY.V_SPHERE(SY.R_TRUE)


@pytest.fixture(scope="module")
def scene(tmp_path_factory):
    return SY.make_scene(tmp_path_factory.mktemp("scene"), picks=range(0, 24, 4))


def fit(sc, masks, guard=None, carve=True):
    kw = dict(scene=sc["scene"], masks=masks, iid=1, run_dir=sc["run_dir"], carve_dir=sc["run_dir"] if carve else None, views_dir=sc["views"], sam_dir=sc["sam"], scan_dir=sc["scan"])
    if guard is None:
        return F.fit_cell(**kw)
    with L.LeakGuard(guard) as g:
        r = F.fit_cell(**kw)
    r["leak"] = g.receipt()
    return r


@pytest.fixture(scope="module")
def res_sam(scene):
    return fit(scene, "sam", guard="sam")


@pytest.fixture(scope="module")
def res_gt(scene):
    return fit(scene, "gt", guard="gt")


# ---------------------------------------------------------------------------------------------------------------- the arms on a sphere of known size
def test_every_arm_follows_the_known_geometry(res_sam):
    a = {k: v["volume_ml"] for k, v in res_sam["arms"].items()}
    assert res_sam["n_meshes"] == 6 and all(a[k] is not None and np.isfinite(a[k]) for k in F.ARMS)
    assert a["S_raw"] == pytest.approx(SY.V_SPHERE(SY.R_LOCAL * SY.S_POSE), rel=0.05)             # the mesh at SAM 3D's own scale: radius 0.03 m
    assert a["S_ext"] == pytest.approx(V_TRUE * (1.98 / 2) ** 1.5, rel=0.03)                       # extent matching: the LiDAR sphere's height (99th percentile 1.98 R) and extent
    assert 1.0 <= a["S_fuse"] / a["S_ext"] <= 1.10                                                  # identical meshes fuse to one mesh; the filled surface voxelisation (1.5 mm) adds half a voxel on the surface
    assert 0.9 <= a["f"] / V_TRUE <= 1.16                                                           # hull of a full ring of silhouettes x the height map
    assert a["S_mid"] == pytest.approx((a["S_fuse"] + a["f"]) / 2.0, rel=1e-12)


def test_gt_and_chain_masks_that_are_the_same_pixels_give_the_same_numbers(res_sam, res_gt):
    for arm in F.ARMS:
        assert res_gt["arms"][arm]["volume_ml"] == res_sam["arms"][arm]["volume_ml"]
    assert res_gt["arms"]["f"]["frames"] == res_sam["arms"]["f"]["frames"] == list(range(24))


def test_s_hid_is_the_carve_plus_the_hidden_model_minus_the_clipped_completion(res_sam):
    h = res_sam["arms"]["S_hid"]
    xs = [v["hid"]["x_ml"] for v in res_sam["per_view"].values() if "hid" in v]
    surv = float(np.median([v["hid"]["surv_ml"] for v in res_sam["per_view"].values() if "hid" in v]))
    x = float(np.clip(np.median(xs), 0.0, 0.5 * surv))
    assert len(xs) == 6 and h["n"] == 6 and h["fallback"] is False and h["x_ml"] == pytest.approx(float(np.median(xs)))
    assert h["volume_ml"] == pytest.approx(250.0 + 6.0 - x, rel=1e-12)                                 # v_carve 250, hidden_ml 6 of the synthetic run record
    assert 0.0 < x < 0.5 * surv                                                                       # the wedge under the sphere survives the toy carve: a positive completion
    assert h["carve_run"] == "run1" and h["has_cap"]


def test_an_item_with_fewer_than_three_meshes_has_no_sam_3d_arm_but_keeps_f(tmp_path):
    sc = SY.make_scene(tmp_path, picks=[0, 12])
    r = fit(sc, "sam")
    assert r["n_meshes"] == 2
    for arm in ("S_raw", "S_ext", "S_fuse", "S_mid", "S_hid"):
        assert r["arms"][arm]["volume_ml"] is None
    assert r["arms"]["f"]["volume_ml"] is not None


# ---------------------------------------------------------------------------------------------------------------- 0.7 check (1): no truth on the path
def test_no_truth_field_of_the_item_is_read_by_any_arm(scene, res_sam, monkeypatch):
    class GuardItem(Item):
        @property
        def truth_ml(self):
            raise AssertionError("Item.truth_ml was read")

        @truth_ml.setter
        def truth_ml(self, v):
            pass

        @property
        def truth_g(self):
            raise AssertionError("Item.truth_g was read")

        @truth_g.setter
        def truth_g(self, v):
            pass
    monkeypatch.setattr(F, "Item", GuardItem)
    r = fit(scene, "sam")
    assert {k: v["volume_ml"] for k, v in r["arms"].items()} == {k: v["volume_ml"] for k, v in res_sam["arms"].items()}


def test_the_arms_are_the_same_without_any_ground_truth_file_and_with_another_true_volume(scene, res_sam, tmp_path):
    """The chain-mask arms on a copy of the scene from which every truth file is deleted and whose run record carries another true volume: the same numbers, bit for bit."""
    cp = tmp_path / "copy"
    shutil.copytree(scene["root"], cp)
    sc = {**scene, **{k: cp / Path(scene[k]).relative_to(scene["root"]) for k in ("scan", "run_dir", "views", "sam")}}
    shutil.rmtree(sc["scan"] / "gt")
    (sc["scan"] / "gt.json").unlink()
    rj = sc["run_dir"] / "run.json"
    j = json.loads(rj.read_text())
    j["gt_match"] = {"items": {"1": {"target_ml": 1.0}}}
    rj.write_text(json.dumps(j))
    r = fit(sc, "sam")
    assert {k: v["volume_ml"] for k, v in r["arms"].items()} == {k: v["volume_ml"] for k, v in res_sam["arms"].items()}


def test_load_run_drops_the_record_that_holds_true_volumes(scene):
    run = F.load_run(scene["run_dir"])
    assert set(run) == {"xyz", "lab", "n", "d", "poses", "normal", "items", "dir"}

    def has(o, v):
        if isinstance(o, dict):
            return any(has(x, v) for x in o.values())
        if isinstance(o, (list, tuple)):
            return any(has(x, v) for x in o)
        return isinstance(o, float) and abs(o - v) < 1e-9
    assert not has(run, SY.V_CANARY)


# ---------------------------------------------------------------------------------------------------------------- 0.7 check (2): the leak guard on the path of an arm
def test_the_leak_guard_is_clean_on_the_chain_mask_arms_and_sees_only_the_gt_masks_on_the_gt_arms(res_sam, res_gt):
    ra, rg = res_sam["leak"], res_gt["leak"]
    assert ra["violations"] == 0 and rg["violations"] == 0
    assert L.audit_receipt(ra, "sam")["ok"] and L.audit_receipt(rg, "gt")["ok"]
    assert not any("/gt/" in f or "gt.json" in f or "/gt__" in f for f in ra["files_read"])                       # the chain-mask arms never touched a ground-truth file ...
    assert any("/gt/masks/" in f for f in rg["files_read"])                                                         # ... the GT-mask arms read their own masks ...
    assert not any(f.endswith("points.npz") or f.endswith("gt.json") for f in rg["files_read"] + ra["files_read"])  # ... and never the true surface or the true volume
    assert any(f.endswith("caps.npz") for f in ra["files_read"]) and any("masks_sam" in f for f in ra["files_read"])  # the receipt does list what was read


def test_a_ground_truth_read_on_a_chain_mask_path_is_stopped(scene):
    with pytest.raises(L.LeakError):
        with L.LeakGuard("sam"):
            np.load(scene["scan"] / "gt" / "points.npz")
    with pytest.raises(L.LeakError):
        with L.LeakGuard("sam"):
            F.item_masks("gt", scene["scan"], scene["run_dir"], 1, [0])                                              # the GT masks as the silhouettes of a chain-mask cell: forbidden
    with pytest.raises(L.LeakError):
        with L.LeakGuard("gt"):
            (scene["scan"] / "gt.json").read_text()                                                                  # a true volume on the path of any S arm: forbidden
    with L.LeakGuard("gt"):
        F.item_masks("gt", scene["scan"], scene["run_dir"], 1, [0])                                                  # ... but the GT masks are the input of the GT-mask arms


# ---------------------------------------------------------------------------------------------------------------- the pieces
def test_the_extent_step_on_points_is_the_arithmetic_of_baseline_row(scene):
    vf = sorted(scene["views"].glob("sam__*__f000000.npz"))
    f = F.make_frames(vf, scene["sam"], F.load_run(scene["run_dir"]))[0]
    run = F.load_run(scene["run_dir"])
    item = F.make_item(run, 1)
    row = baseline_row(f, item, "pm")
    s = f.sam("pm")
    Q = trimesh.sample.sample_surface(s.mesh, 6000, seed=0)[0]
    Qw = f.sam_to_world(Q, s, f.best_conv(s, Q, item.P))
    e = F.extent_scale_rel(item.P, item.n, item.d, Qw)
    assert e["s_ext"] == row["ext_scale_rel"] and e["hP"] * 100 == pytest.approx(row["lidar_h_cm"]) and e["LM"] * 100 == pytest.approx(row["mesh_len_cm"])


def test_hid_aggregate_formula_clip_fallback_and_their_boundaries():
    v = lambda xs, rs, s=100.0: [{"x_ml": x, "surv_ml": s, "resid_mm": r} for x, r in zip(xs, rs)]       # noqa: E731
    a = F.hid_aggregate(v([10, 12, 14], [1, 2, 3]), 100.0, 5.0)
    assert a["volume_ml"] == pytest.approx(100 + 5 - 12) and a["fallback"] is False and a["n"] == 3
    assert F.hid_aggregate(v([80, 80], [1, 1]), 100.0, 5.0)["volume_ml"] == pytest.approx(100 + 5 - 50)            # clipped to half the survivors
    assert F.hid_aggregate(v([-3, -4], [1, 1]), 100.0, 5.0)["volume_ml"] == pytest.approx(105.0)                   # clipped at zero
    assert F.hid_aggregate(v([10, 12, 14], [4.0, 4.0, 4.0]), 100.0, 5.0)["fallback"] is False                      # the residual of exactly 4 mm is kept ...
    fb = F.hid_aggregate(v([10, 12, 14], [4.01, 4.01, 4.01]), 100.0, 5.0)                                          # ... above 4 mm the model's own subtraction stays: V_hid = v_carve
    assert fb["fallback"] is True and fb["volume_ml"] == pytest.approx(100.0) and fb["x_used_ml"] == pytest.approx(5.0)
    assert F.hid_aggregate(v([10], [1]), 100.0, 5.0)["fallback"] is True                                           # fewer than two meshes
    assert F.hid_aggregate(v([10, 12], [1, 1]), 100.0, 5.0)["fallback"] is False
    assert F.hid_aggregate([], 100.0, 5.0)["fallback"] is True and F.hid_aggregate([], 100.0, 5.0)["volume_ml"] == pytest.approx(100.0)
    assert F.hid_aggregate(v([10, 12, 14], [1, 1, 1]), None, 5.0)["volume_ml"] is None                              # no carve volume: no S_hid
    assert F.hid_aggregate(v([10, 12, 14], [1, 1, 1]), 100.0, None)["volume_ml"] == pytest.approx(100.0 - 12.0)     # a missing hidden-volume model counts as 0


def test_unseen_x_on_the_toy_capture_equals_a_direct_count():
    """The completion X of docs/SPLAT_FUSION.md C.3 on a toy carve capture: survivors under the sphere in columns the shape occupies, below its lowest voxel of the column minus 2 mm, farther than 4 mm from the observed points."""
    cap = SY.toy_cap()
    c = np.array([0.0, SY.R_TRUE, 0.0])
    inside = lambda Q: np.linalg.norm(np.asarray(Q) - c, axis=1) < SY.R_TRUE                                  # noqa: E731
    far = np.array([[1.0, 1.0, 1.0]])                                                                         # an observed point far from everything: the 4 mm rule removes nothing
    x = SC.unseen_x(cap, inside, far)
    vox, nh = cap["vox"], cap["nh"]
    h = (np.arange(nh) + 0.5) * vox
    xx = (cap["ii"] + 0.5) * vox
    zz = (cap["jj"] + 0.5) * vox
    total, surv = 0, 0
    for i in range(len(xx)):
        ins = (xx[i] ** 2 + (h - SY.R_TRUE) ** 2 + zz[i] ** 2) < SY.R_TRUE ** 2
        s = cap["keep"][i * nh:(i + 1) * nh]
        surv += int(s.sum())
        if ins.any():
            low = int(np.argmax(ins))
            total += int(s[:max(low - 1, 0)].sum())
    assert x["x_ml"] == pytest.approx(total * vox ** 3 * 1e6) and x["surv_ml"] == pytest.approx(surv * vox ** 3 * 1e6) and total > 0
    near = SC.unseen_x(cap, inside, np.array([[0.025, 0.003, 0.0]]))                                         # an observed point inside the wedge under the item: survivors within 4 mm of it do not count
    assert 0 < near["x_ml"] < x["x_ml"]


def test_the_mesh_volume_cache_returns_the_numbers_of_s3d_common_and_is_read_back(tmp_path, monkeypatch):
    from eval.splat_s3d import s3d_common as SCm
    ico = trimesh.creation.icosphere(subdivisions=3, radius=0.03)
    V, Fc = np.asarray(ico.vertices, float), np.asarray(ico.faces)
    ref = SCm.local_volume(V, Fc)
    with F.volume_cache(tmp_path / "cache"):
        a = SCm.local_volume(V, Fc)
        assert a[0] == ref[0] and a[1] == ref[1]
        monkeypatch.setattr("eval.splat_s3d.s3d_common.fill_voxels", lambda *a, **k: (_ for _ in ()).throw(AssertionError("the cache was not used")))
        b = SCm.local_volume(V, Fc)                                                                               # second call: from the cache file, no voxelisation
        assert b[0] == ref[0]
        assert len(list((tmp_path / "cache").glob("*.json"))) == 1
    assert SCm.local_volume is not None and "cache" not in getattr(SCm.local_volume, "__qualname__", "")           # restored


def test_s_hid_in_the_frame_of_the_forced_carve_run_when_the_stock_gate_chose_plane_closing(tmp_path):
    """A cell with a run 2: S_hid takes v_carve, the hidden-volume model, the plane, the poses and the capture of run 2; the other arms stay on run 1; the diagnostics say how far run 2's frame is from run 1's."""
    sc = SY.make_scene(tmp_path, picks=[0, 8, 16])
    run2 = SY.make_run2(sc)
    r = F.fit_cell(scene=sc["scene"], masks="sam", iid=1, run_dir=sc["run_dir"], carve_dir=run2, views_dir=sc["views"], sam_dir=sc["sam"], scan_dir=sc["scan"])
    h = r["arms"]["S_hid"]
    xs = [v["hid"]["x_ml"] for v in r["per_view"].values() if "hid" in v]
    surv = float(np.median([v["hid"]["surv_ml"] for v in r["per_view"].values() if "hid" in v]))
    assert h["carve_run"] == "run2" and h["has_cap"] and h["n"] == 3 and len(xs) == 3 and not [v for v in r["per_view"].values() if "hid_error" in v]
    assert h["volume_ml"] == pytest.approx(240.0 + 4.0 - float(np.clip(np.median(xs), 0.0, 0.5 * surv)), rel=1e-12)
    assert r["diag"]["carve_run_pose_maxdiff"] == 0.0 and r["diag"]["carve_run_lift_equal"] is True
    same = F.fit_cell(scene=sc["scene"], masks="sam", iid=1, run_dir=sc["run_dir"], carve_dir=None, views_dir=sc["views"], sam_dir=sc["sam"], scan_dir=sc["scan"], with_hid=False)
    for arm in ("S_raw", "S_ext", "S_fuse", "f", "S_mid"):
        assert r["arms"][arm]["volume_ml"] == same["arms"][arm]["volume_ml"]
    # run 2 in a frame 1 mm off: recorded, and the completion is computed in run 2's own frame (finite, not a fallback)
    sc2 = SY.make_scene(tmp_path / "b", picks=[0, 8, 16])
    r2 = F.fit_cell(scene=sc2["scene"], masks="sam", iid=1, run_dir=sc2["run_dir"], carve_dir=SY.make_run2(sc2, shift=0.001), views_dir=sc2["views"], sam_dir=sc2["sam"], scan_dir=sc2["scan"])
    assert r2["diag"]["carve_run_pose_maxdiff"] == pytest.approx(0.001) and r2["arms"]["S_hid"]["fallback"] is False and np.isfinite(r2["arms"]["S_hid"]["volume_ml"])
