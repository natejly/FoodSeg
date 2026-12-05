"""F7 against the pipeline's own carve (docs/VOL_DIAL.md section 3): the REAL `foodscan.volume.carve_item_volume` / `carve_survivors` (loaded with a stub for open3d, which only the mesh functions use) on a synthetic
scene (a sphere on a plane, analytic depth maps and perfect masks, the synthetic T6 cameras of tests/hull_synth.py), the capture wrappers of eval.voldial_hull around fake `foodscan.run_meal` / `foodscan.segment`
modules, the label-id mapping, and the budget hook on the synthetic carve captures of tests/test_surfbias_budget.py.  What the real run_meal does around these calls is the cluster gate, not this file."""
from __future__ import annotations

import sys
import types
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import importlib.util  # noqa: E402

from eval import voldial_hull as H  # noqa: E402
from tests import hull_synth as S  # noqa: E402
from tests import test_surfbias_budget as TB  # noqa: E402


def _load_volume():
    """foodscan/volume.py loaded PRIVATELY (under an alias, with a throw-away stub for open3d, which only its mesh functions use): nothing of foodscan or open3d stays registered for the other test modules."""
    path = Path(__file__).resolve().parents[1] / "foodscan" / "volume.py"
    spec = importlib.util.spec_from_file_location("foodscan_volume_f7_tests", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod                                                  # dataclass needs its own module registered
    had = "open3d" in sys.modules
    if not had:
        sys.modules["open3d"] = types.ModuleType("open3d")
    try:
        spec.loader.exec_module(mod)
    finally:
        if not had:
            sys.modules.pop("open3d", None)
    return mod


V = _load_volume()

R = 0.035
PLANE = V.Plane(np.array([0.0, 0.0, 1.0]), 0.0)


def sphere_points(spacing=0.0007, r=R):
    n = int(4 * np.pi * r * r / spacing ** 2)
    i = np.arange(n) + 0.5
    phi = np.arccos(1 - 2 * i / n)
    th = np.pi * (1 + 5 ** 0.5) * i
    P = np.stack([np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)], 1) * r + np.array([0, 0, r])
    return P[P[:, 2] > 0.001]


def render_depth(T, r=R):
    """Noise-free depth (z along the optical axis, 256 x 192, pixel centres on integers) of a sphere of radius r on the plane z = 0."""
    K = S.K_depth()
    jj, ii = np.mgrid[0:S.DH, 0:S.DW]
    d_cam = np.stack([(ii - K[0, 2]) / K[0, 0], (jj - K[1, 2]) / K[1, 1], np.ones(ii.shape)], -1).reshape(-1, 3)
    dirw = d_cam @ T[:3, :3].T
    c = T[:3, 3]
    o = c - np.array([0, 0, r])
    a = (dirw * dirw).sum(1)
    b = dirw @ o
    disc = b ** 2 - a * (o @ o - r * r)
    t_s = np.where(disc >= 0, (-b - np.sqrt(np.clip(disc, 0, None))) / a, np.inf)
    t_s = np.where(t_s > 0, t_s, np.inf)
    t_p = np.where(dirw[:, 2] < 0, -c[2] / np.where(dirw[:, 2] < 0, dirw[:, 2], -1.0), np.inf)
    t = np.minimum(t_s, t_p)
    return np.where(np.isfinite(t), t, 0.0).reshape(S.DH, S.DW).astype(np.float32)


class Scene:
    def __init__(self, cap="T6", r=R, mw=960):
        self.sh = S.Sphere(r)
        self.Ts = S.cameras(cap, self.sh.centre)
        self.views = [(S.K_depth(), T, render_depth(T, r)) for T in self.Ts]
        self.pts = sphere_points(r=r)
        self.labels = np.full(len(self.pts), 1, np.int32)
        self.owner = V.make_owner(self.pts, self.labels)
        self.item_pts = self.pts[PLANE.height(self.pts) > 0.001]
        self.masks = {i: S.render_mask(self.sh, T, mw).astype(np.uint8) for i, T in enumerate(self.Ts)}      # label maps: 1 = the item
        self.frame_idx = list(range(len(self.Ts)))


@pytest.fixture(scope="module")
def scene():
    return Scene()


def real_call(scene, **kw):
    v, info = V.carve_item_volume(scene.item_pts, PLANE, scene.views, scene.owner, 1, margin=0.002, interface=True, **kw)
    return {"item_pts": scene.item_pts, "plane": PLANE, "views": scene.views, "owner": scene.owner, "item_id": 1, "kw": {"margin": 0.002, "interface": True, **kw}, "v": v, "info": info}


# ------------------------------------------------------------------------------------------------------------------------------ the candidate set and the survivors are the pipeline's
def test_candidate_set_is_the_pipelines_flat_support(scene):
    call = real_call(scene)
    X, geo = H.candidates(scene.item_pts, PLANE, 0.002, 0.002, True, None, V)
    assert len(X) == call["info"]["carve_candidates"] > 5000
    assert np.array_equal(geo["cand"], call["info"]["grid"][1]) and geo["nh"] == call["info"]["grid"][5]
    # the survivors of the pipeline's grid are the carve_survivors of those voxels (owner filter aside)
    keep = V.carve_survivors(X, scene.views, margin=0.002, min_votes=call["info"]["min_votes"])
    assert keep.sum() >= call["info"]["carve_voxels"] and call["info"]["carve_voxels"] == int(call["info"]["grid"][0].sum())


def test_candidate_set_with_a_curved_dish_surface(scene):
    floor = lambda uv: 0.0004 + 0.002 * (np.asarray(uv)[:, 0] ** 2 + np.asarray(uv)[:, 1] ** 2) / 0.035 ** 2          # noqa: E731
    call = real_call(scene, floor=floor)
    X, geo = H.candidates(scene.item_pts, PLANE, 0.002, 0.002, True, floor, V)
    assert len(X) == call["info"]["carve_candidates"] and np.array_equal(geo["cand"], call["info"]["grid"][1])


def test_the_uncapped_candidate_set_is_the_pipelines_cap_to_surface_false(scene):
    v, info = V.carve_item_volume(scene.item_pts, PLANE, scene.views, scene.owner, 1, margin=0.002, interface=True, cap_to_surface=False)
    X, geo = H.candidates(scene.item_pts, PLANE, 0.002, 0.002, False, None, V)
    assert len(X) == info["carve_candidates"] and np.array_equal(geo["cand"], info["grid"][1])


def test_the_carve_decides_each_voxel_alone(scene):
    """H_deep applies the doubled-margin carve to the voxels that survive the silhouettes only: this equals the same carve of all candidates restricted to them because every voxel's votes are its own."""
    X, _ = H.candidates(scene.item_pts, PLANE, 0.002, 0.002, True, None, V)
    rng = np.random.default_rng(0)
    idx = np.sort(rng.choice(len(X), len(X) // 3, replace=False))
    full = V.carve_survivors(X, scene.views, margin=0.004, min_votes=4)
    sub = V.carve_survivors(X[idx], scene.views, margin=0.004, min_votes=4)
    assert np.array_equal(full[idx], sub)


# ------------------------------------------------------------------------------------------------------------------------------ the three variants on a real carve call
CFG = {"d": [2.0, 4.0, 8.0, 1e6], "m": [1, 2, 3, 100], "variants": ["on_carve", "only", "deep"], "free": True, "budget": False, "rgb_w": 1920.0}


def test_variants_on_a_real_carve_call(scene):
    call = real_call(scene)
    out, keeps = H.item_f7(call, scene.frame_idx, scene.masks, [1], CFG, volume=V)
    cell = out["cell_ml"]
    assert out["cand_count_matches_pipeline"] and out["cand_grid_matches_pipeline"] and out["carve_count_matches_pipeline"]
    assert out["n_views"] == out["n_views_used"] == 64
    assert out["carve_ml"] == pytest.approx(call["v"], abs=1e-9)                              # the pipeline's raw carved volume
    big = H.key_of(1e6, 100)
    # an unlimited dilation and an unreachable vote count remove nothing: H_on_carve is the pipeline's survivors, H_only the candidate set, H_deep the doubled-margin carve of it
    assert out["vol"]["on_carve"][big] == pytest.approx(call["v"], abs=1e-9)
    assert out["vol"]["only"][big] == pytest.approx(out["cand_ml"], abs=1e-9)
    X, _ = H.candidates(scene.item_pts, PLANE, 0.002, 0.002, True, None, V)
    k2 = V.carve_survivors(X, scene.views, margin=0.004, min_votes=call["info"]["min_votes"])
    assert out["vol"]["deep"][big] == pytest.approx(k2.sum() * cell, abs=1e-9)
    # containment for every setting: H_deep in H_only in the candidates, H_on_carve in the carve survivors; monotone in d and m
    kc = call["info"]["grid"][0]
    for (var, i, j), kp in keeps.items():
        if var == "on_carve":
            assert not (kp & ~kc).any()
        if var == "deep":
            assert not (kp & ~keeps[("only", i, j)]).any()
        if i + 1 < len(CFG["d"]):
            assert not (kp & ~keeps[(var, i + 1, j)]).any()                                    # a larger dilation keeps a superset
        if j + 1 < len(CFG["m"]):
            assert not (kp & ~keeps[(var, i, j + 1)]).any()                                    # a larger vote count keeps a superset
    assert out["vol"]["only"][H.key_of(2.0, 1)] < out["cand_ml"] * 0.9                           # the silhouettes cut the plane-closed candidates (the wedge under the sphere)
    assert out["vol"]["free"][H.key_of(2.0, 1)] > 0 and out["free_n_cand"] > out["n_cand"]


def test_without_the_interface_grid_the_survivors_are_recomputed_and_agree(scene):
    """interface=False (no shell model): `info` has no grid; the carve survivors and the owner filter are recomputed with the carve's own functions and must give the pipeline's own count."""
    v, info = V.carve_item_volume(scene.item_pts, PLANE, scene.views, scene.owner, 1, margin=0.002, interface=False)
    assert "grid" not in info
    call = {"item_pts": scene.item_pts, "plane": PLANE, "views": scene.views, "owner": scene.owner, "item_id": 1, "kw": {"margin": 0.002, "interface": False}, "v": v, "info": info}
    out, keeps = H.item_f7(call, scene.frame_idx, scene.masks, [1], CFG, volume=V)
    assert out["carve_count_matches_pipeline"] and "cand_grid_matches_pipeline" not in out and out["carve_ml"] == pytest.approx(v, abs=1e-9)
    assert out["vol"]["on_carve"][H.key_of(1e6, 100)] == pytest.approx(v, abs=1e-9)


def test_masks_of_other_labels_and_missing_frames_are_not_the_item(scene):
    call = real_call(scene)
    masks = {k: np.where(v > 0, 7, 0).astype(np.uint8) for k, v in scene.masks.items()}        # the item carries label 7 in the maps
    ok, _ = H.item_f7(call, scene.frame_idx, masks, [7], CFG, volume=V)
    ref, _ = H.item_f7(call, scene.frame_idx, scene.masks, [1], CFG, volume=V)
    assert ok["vol"]["only"] == ref["vol"]["only"]
    wrong, _ = H.item_f7(call, scene.frame_idx, masks, [1], CFG, volume=V)                               # label 1 does not occur: no mask in any view, no vote, nothing removed
    assert wrong["n_views_used"] == 0 and wrong["vol"]["only"][H.key_of(2.0, 1)] == pytest.approx(ref["cand_ml"], abs=1e-9)
    half = {k: v for k, v in scene.masks.items() if k % 2 == 0}                                # half of the frames have no mask file
    part, _ = H.item_f7(call, scene.frame_idx, half, [1], CFG, volume=V)
    assert part["n_views_used"] == 32 and part["vol"]["only"][H.key_of(2.0, 1)] >= ref["vol"]["only"][H.key_of(2.0, 1)]


def test_label_ids_follow_the_merge_maps():
    res = {"support": {"lift": {"merged_ids": {5: 3, 6: 3, 9: 8}}, "merge": {"merged": {3: 2, 8: 2}}}}
    assert H.label_ids(2, res) == [2, 3, 5, 6, 8, 9]                                           # raw 5, 6 -> 3 -> 2 ; raw 9 -> 8 -> 2
    assert H.label_ids(3, res) == []                                                           # 3 was merged into 2: it is no item any more
    assert H.label_ids(4, res) == [4] and H.label_ids(4, {}) == [4]


# ------------------------------------------------------------------------------------------------------------------------------ the capture wrappers
class FakeFrame:
    def __init__(self, index):
        self.index = index


class FakeScan:
    def __init__(self, n):
        self.frames = [FakeFrame(10 + i) for i in range(n)]

    def good_frames(self, stride=1):
        return self.frames[::stride]


@pytest.fixture
def fake_pipeline(monkeypatch, scene):
    import foodscan
    RM = types.ModuleType("foodscan.run_meal")
    SEG = types.ModuleType("foodscan.segment")
    scan = FakeScan(len(scene.views))
    RM.depth_views = lambda scan_, stride=2, min_conf=2, max_depth=0.8: list(scene.views)[::stride]
    RM.carve_item_volume = V.carve_item_volume
    SEG.load_masks = lambda scan_dir, mdir=None: ({10 + k: m for k, m in scene.masks.items()}, {1: {"name": "ball"}})
    monkeypatch.setitem(sys.modules, "foodscan.run_meal", RM)
    monkeypatch.setitem(sys.modules, "foodscan.segment", SEG)
    monkeypatch.setattr(foodscan, "run_meal", RM, raising=False)
    monkeypatch.setattr(foodscan, "segment", SEG, raising=False)
    return RM, SEG, scan


def mini_run(RM, SEG, scan, scene):
    """The calls run_meal makes around the carve: depth_views, load_masks (twice: the support-local read and the lift read), carve_item_volume per item."""
    views = RM.depth_views(scan, stride=1, min_conf=2)
    SEG.load_masks(Path("/x"), Path("/x/masks"))
    SEG.load_masks(Path("/x"), Path("/x/masks"))
    v, info = RM.carve_item_volume(scene.item_pts, PLANE, views, scene.owner, 1, margin=0.002, interface=True, outside=None, floor=None)
    return {"items": [{"id": 1, "carve_raw_ml": v}], "support": {"lift": {"merged_ids": {}}}}, (v, info)


def test_wrappers_return_what_they_wrap_and_are_restored(fake_pipeline, scene):
    RM, SEG, scan = fake_pipeline
    o_c, o_v, o_m = RM.carve_item_volume, RM.depth_views, SEG.load_masks
    run = H.HullRun({**CFG, "free": False}, volume=V)
    restore = run.install()
    assert RM.carve_item_volume is not o_c and SEG.load_masks is not o_m
    res, (v, info) = mini_run(RM, SEG, scan, scene)
    restore()
    assert (RM.carve_item_volume, RM.depth_views, SEG.load_masks) == (o_c, o_v, o_m)
    v0, info0 = V.carve_item_volume(scene.item_pts, PLANE, scene.views, scene.owner, 1, margin=0.002, interface=True, outside=None, floor=None)
    assert v == v0 and info["carve_voxels"] == info0["carve_voxels"] and np.array_equal(info["grid"][0], info0["grid"][0])        # exactly what the unwrapped function returns
    assert len(run.calls) == 1 and run.masks is not None and sorted(run.masks)[0] == 10
    run.compute(res)
    assert run.error is None and set(run.items) == {1} and "error" not in run.items[1]
    assert run.items[1]["n_views_used"] == 64 and run.items[1]["label_ids"] == [1]
    assert (1, 0, 0) in {k for k in run.keeps[1] if k[0] == "only"} or ("only", 0, 0) in run.keeps[1]
    assert H.flat_columns(run.items[1])["h_only_d2m1_ml"] == run.items[1]["vol"]["only"]["d2m1"]


def test_an_item_without_a_carve_call_and_a_failing_item_do_not_raise(fake_pipeline, scene):
    RM, SEG, scan = fake_pipeline
    run = H.HullRun(CFG, volume=V)
    restore = run.install()
    res, _ = mini_run(RM, SEG, scan, scene)
    restore()
    res["items"].append({"id": 2, "carve_raw_ml": None})                                       # a plane-path item: no carve call
    res["items"].append({"id": 3, "carve_raw_ml": 12.0})                                       # no call matches
    run.compute(res)
    assert set(run.items) == {1} and "error" not in run.items[1]
    run2 = H.HullRun(CFG, volume=V)
    run2.calls = list(run.calls)
    run2.view_frames = {}                                                                      # the frame indices of the views were never recorded
    run2.masks = run.masks
    run2.compute({"items": [{"id": 1, "carve_raw_ml": run.calls[0]["v"]}]})
    assert "no frame indices" in run2.items[1]["error"] and run2.error is None
    run3 = H.HullRun(CFG)
    run3.compute({"items": 5})                                                                 # garbage in the result: the run-level error is recorded, nothing raised
    assert run3.error is not None


def test_a_rebuilt_candidate_set_that_is_not_the_pipelines_is_an_error_not_a_number(scene):
    call = real_call(scene)
    call["info"] = {**call["info"], "carve_candidates": call["info"]["carve_candidates"] + 1}
    with pytest.raises(RuntimeError, match="not the pipeline's"):
        H.item_f7(call, scene.frame_idx, scene.masks, [1], CFG, volume=V)


# ------------------------------------------------------------------------------------------------------------------------------ the budget hook
def _budget_inputs():
    cap = TB.capture()
    cap["id"] = 7
    tr = TB.T.ItemTruth(TB.box_points(), float(np.prod(TB.BOX) * 1e6))
    ident = lambda x: np.asarray(x, float)                                                       # noqa: E731
    vs = cap["keep"].sum() * TB.VOX ** 3 * 1e6
    sc = {"carve_raw_ml": vs, "carve_model_ml": vs + 0.5, "hidden_ml": 1.0, "v_final_ml": vs - 0.5, "gt_ml": float(np.prod(TB.BOX) * 1e6)}
    return cap, tr, ident, sc


def test_budget_hook_leaves_the_stock_row_unchanged_and_adds_closing_rows():
    from eval import surfbias_budget as B
    cap, tr, ident, sc = _budget_inputs()
    dish = lambda uv: np.zeros(len(uv))                                                          # noqa: E731
    plain = B.item_budget(cap, tr, [], 1, ident, ident, dish, sc)
    run = H.HullRun({**CFG, "d": [2.0], "m": [1]})
    keep_a = cap["keep"].copy()                                                                  # identical to the stock survivors
    keep_b = cap["keep"].copy()
    keep_b[np.flatnonzero(keep_b)[::7]] = False                                                  # a variant that removes every 7th survivor
    run.keeps = {7: {("on_carve", 0, 0): keep_a, ("only", 0, 0): keep_b}}
    store: dict = {}
    orig = (B.item_budget, __import__("eval.surfbias_truth", fromlist=["x"]).fractions)
    with H.budget_patch(run, store):
        patched = B.item_budget(cap, tr, [], 1, ident, ident, dish, sc)
    assert (B.item_budget, B.T.fractions) == orig                                                # restored
    assert patched == plain                                                                      # the stock row is exactly the unpatched one
    assert "error" not in store and set(store[7]) == {("on_carve", "d2m1"), ("only", "d2m1")}
    cell = TB.VOX ** 3 * 1e6
    for key, kp in (("on_carve", keep_a), ("only", keep_b)):
        row = store[7][(key, "d2m1")]
        comps = sum(row[c] for c in ("support", "top", "side", "bottom_vis", "hidden", "neighbour", "far", "deep", "shell", "mesh_closing", "hidden_model", "residual"))
        assert row["survivors_ml"] == pytest.approx(kp.sum() * cell, abs=1e-9) and row["v_final_ml"] == pytest.approx(kp.sum() * cell, abs=1e-9)
        assert comps == pytest.approx(row["total_ml"], abs=1e-6) and abs(row["check_sum"]) < 1e-6      # the components close to V_H - V_true
        assert row["shell"] == 0.0 and row["hidden_model"] == 0.0                                  # no shell model and no hidden-volume subtraction in an H volume
    same = B.item_budget(cap, tr, [], 1, ident, ident, dish, {**sc, "carve_model_ml": sc["carve_raw_ml"], "hidden_ml": 0.0, "v_final_ml": sc["carve_raw_ml"]})
    for c in B.COMPONENTS:
        assert store[7][("on_carve", "d2m1")][c] == pytest.approx(same[c], abs=1e-9)             # H_on_carve with nothing removed = the stock carve's own budget
    assert store[7][("only", "d2m1")]["total_ml"] < store[7][("on_carve", "d2m1")]["total_ml"]


def test_budget_hook_errors_never_reach_the_caller():
    from eval import surfbias_budget as B
    cap, tr, ident, sc = _budget_inputs()
    run = H.HullRun({**CFG, "d": [2.0], "m": [1]})
    run.keeps = {7: {("only", 0, 0): np.ones(len(cap["keep"]) + 3, bool)}}                     # wrong length: skipped, not an error
    store: dict = {}
    with H.budget_patch(run, store):
        row = B.item_budget(cap, tr, [], 1, ident, ident, lambda uv: np.zeros(len(uv)), sc)
    assert row["id"] == 1 and 7 not in store and "error" not in store
    run.keeps = {7: {("only", 0, 0): None}}                                                    # garbage: recorded, not raised
    with H.budget_patch(run, store):
        row2 = B.item_budget(cap, tr, [], 1, ident, ident, lambda uv: np.zeros(len(uv)), sc)
    assert row2 == row and "error" in store
