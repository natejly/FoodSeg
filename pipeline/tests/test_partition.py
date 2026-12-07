"""Opt-in scene partition (`run_meal --partition nearest`, foodscan/partition.py): box scenes of known volume, invariants, run_meal wiring.

    python -m pytest pipeline/tests/test_partition.py -q        (from the repo root; the run_meal tests need open3d)

Scene (mm, table z = 0): A 100 x 60 x 30 on the table (180 mL); B = a tall block 40 x 60 x 50 touching A's right end plus an overhang 30 x 60 x 20 over A's
last 30 mm (156 mL). A's body under the overhang is visible only from the sides. Per-item carving (today) cannot give it to A (A's footprint does not
enclose it) and the owner filter removes it from B; the partition gives it to A (nearest visible surface = A's side faces).
"""
import inspect
import sys
import tempfile
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
pytest.importorskip("open3d")                                       # open3d is a cluster-environment library (not installed on every machine)
sys.path.insert(0, str(ROOT / "pipeline"))
sys.path.insert(0, str(ROOT))

from foodscan import partition as PT  # noqa: E402
from foodscan.volume import Plane, carve_item_volume, carve_survivors, make_owner  # noqa: E402

Z = Plane(np.array([0.0, 0.0, 1.0]), 0.0)
W, H, F = 240, 180, 260.0
K = np.array([[F, 0, (W - 1) / 2], [0, F, (H - 1) / 2], [0, 0, 1.0]])
BOXES = [(1, (0.0, 0.0, 0.0), (0.10, 0.06, 0.03)),              # A
         (2, (0.10, 0.0, 0.0), (0.14, 0.06, 0.05)),             # B tall part
         (2, (0.07, 0.0, 0.03), (0.10, 0.06, 0.05))]            # B overhang
TRUE = {1: 180.0, 2: 156.0}
MARGIN = 0.002


def _pose(eye, target):
    z = target - eye
    z = z / np.linalg.norm(z)
    up = np.array([0, 1.0, 0]) if abs(z[2]) > 0.99 else np.array([0, 0, 1.0])
    x = np.cross(z, up)
    x /= np.linalg.norm(x)
    T = np.eye(4)
    T[:3, :3] = np.stack([x, np.cross(z, x), z], 1)
    T[:3, 3] = eye
    return T


def _render(T):
    """z-depth image (table included) and the visible box points with their box labels."""
    v, u = np.mgrid[0:H, 0:W]
    d = np.stack([(u - K[0, 2]) / F, (v - K[1, 2]) / F, np.ones((H, W))], -1).reshape(-1, 3) @ T[:3, :3].T
    e = T[:3, 3]
    tp = np.where(d[:, 2] < -1e-9, -e[2] / np.minimum(d[:, 2], -1e-9), np.inf)
    t, lab = tp.copy(), np.zeros(len(d), int)
    for i, lo, hi in BOXES:
        with np.errstate(all="ignore"):
            a, b = (np.array(lo) - e) / d, (np.array(hi) - e) / d
        t0, t1 = np.minimum(a, b).max(1), np.maximum(a, b).min(1)
        hit = (t0 <= t1) & (t0 > 0) & (t0 < t)
        t, lab = np.where(hit, t0, t), np.where(hit, i, lab)
    depth = np.where(np.isfinite(t), t, 0.0).reshape(H, W).astype(np.float32)
    m = lab > 0
    return depth, e + t[m, None] * d[m], lab[m]


def _scene():
    centre = np.array([0.07, 0.03, 0.025])
    views, P, L = [], [], []
    for k in range(24):
        az, el = np.radians(15 * k), np.radians(25 + 25 * (k % 3) / 2)
        T = _pose(centre + 0.40 * np.array([np.cos(az) * np.cos(el), np.sin(az) * np.cos(el), np.sin(el)]), centre)
        depth, p, lab = _render(T)
        views.append((K, T, depth))
        P.append(p)
        L.append(lab)
    P, L = np.concatenate(P), np.concatenate(L)
    keep = P[:, 2] > 0.001
    P, L = P[keep][::3], L[keep][::3]
    return views, {i: P[L == i] for i in (1, 2)}, P, L


@pytest.fixture(scope="module")
def scene():
    views, pts, P, L = _scene()
    res = PT.partition_group(pts, {1: 0.0, 2: 0.0}, Z, views, MARGIN)
    return views, pts, P, L, res


def test_contact_groups(scene):
    _, pts, *_ = scene
    assert PT.contact_groups(pts) == [[1, 2]]
    far = {1: pts[1], 2: pts[2] + [0.2, 0.0, 0.0]}
    assert PT.contact_groups(far) == []
    assert PT.contact_groups({1: pts[1]}) == []


def test_plan_overlap_separates_a_pile_from_side_by_side(scene):
    _, pts, *_ = scene
    pile = PT.plan_overlap(pts[1], pts[2], Z)[0]                           # B overhangs A's last 30 mm: visible points of both over the same plan cells
    side = {1: pts[1], 2: pts[2][pts[2][:, 0] >= 0.1005]}                  # B's tall block only: touches A's end face, nothing above A
    flush = PT.plan_overlap(side[1], side[2], Z)[0]
    assert pile >= PT.OVERLAP_MIN_CELLS > flush, (pile, flush)
    assert PT.contact_groups(pts, plane=Z, overlap_min=PT.OVERLAP_MIN_CELLS) == [[1, 2]]
    assert PT.contact_groups(side, plane=Z, overlap_min=PT.OVERLAP_MIN_CELLS) == [] and PT.contact_groups(side) == [[1, 2]]   # contact alone (overlap_min 0) still groups them
    assert [e["overlap_cells"] for e in PT.contact_pairs(side, Z)] == [flush]


def test_apply_nearest_applies_the_hidden_fraction_to_the_own_column_share(scene):
    views, pts, *_ = scene
    items = [{"id": i, "name": "box", "kind": "rigid", "volume_ml": 1.0, "volume_envelope_ml": 100.0} for i in (1, 2)]
    pinfo = [(i, pts[i], Z, 0.0) for i in (1, 2)]
    diag = [{"carve_model_ml": 100.0, "hidden_ml": 10.0}, {"carve_model_ml": 100.0}]       # item 1: 10 % hidden fraction; item 2: no hidden model
    rec = PT.apply_nearest(items, pinfo, Z, views, MARGIN, lambda raw, iface, mv: raw, None, diag)
    assert [g["ids"] for g in rec["groups"]] == [[1, 2]]
    for it, f in zip(items, (0.10, 0.0)):
        p = it["partition"]
        assert p["frac"] == pytest.approx(f)
        assert it["volume_ml"] == pytest.approx(p["raw_ml"] * (1 - f * p["n_own_col"] / p["n_vox"]))
        assert it["volume_columns_ml"] == 1.0


def test_nearest_recovers_the_overhung_item_better_than_columns(scene):
    views, pts, P, L, res = scene
    owner = make_owner(P, L)
    col = {i: carve_item_volume(pts[i], Z, views, owner, i, margin=MARGIN)[0] for i in (1, 2)}
    near = {i: res["items"][i]["raw_ml"] for i in (1, 2)}
    err = lambda d, i: abs(d[i] / TRUE[i] - 1)    # noqa: E731
    assert err(near, 1) < 0.5 * err(col, 1), (col, near)                     # A: the body under the overhang comes back
    assert err(near, 1) < 0.15 and err(near, 2) < 0.15, near
    assert (err(near, 1) + err(near, 2)) < 0.5 * (err(col, 1) + err(col, 2)), (col, near)   # both items together: error more than halves
    assert abs(sum(near.values()) - res["pile_ml"]) < 1e-9                   # the volumes sum to the pile
    assert abs(res["pile_ml"] - sum(TRUE.values())) / sum(TRUE.values()) < 0.1


def test_no_voxel_assigned_twice_and_nothing_lost(scene):
    *_, res = scene
    X = res["X"]
    assert len(np.unique(np.round(X / 1e-6).astype(np.int64), axis=0)) == len(X)       # voxel centres are distinct
    assert sum(e["n_vox"] for e in res["items"].values()) == res["n_pile"] == len(X)    # every survivor has exactly one owner
    assert set(np.unique(res["owner"])) <= {1, 2}
    assert res["n_nearest"] + res["n_tie"] + res["n_far"] >= 0 and res["n_nearest"] > 0.5 * res["n_pile"]


def test_carved_empty_space_is_never_assigned(scene):
    views, *_, res = scene
    own, keep, X = res["own_all"], res["keep"], res["X_all"]
    assert (own[~keep] == 0).all() and (own[keep] > 0).all()                 # only survivors are owned
    assert carve_survivors(res["X"], views, margin=MARGIN, min_votes=res["min_votes"]).all()   # re-carving the assigned voxels removes none
    lo, hi = np.array([-0.0, 0, 0]) - 0.0035, np.array([0.14, 0.06, 0.05]) + 0.0035
    assert ((res["X"] >= lo) & (res["X"] <= hi)).all()                       # nothing in the free space around the boxes
    top = np.where(res["X"][:, 0] > 0.10, 0.05, np.where(res["X"][:, 0] > 0.07, 0.05, 0.03))
    assert (res["X"][:, 2] <= top + 0.0035).all()


def test_far_voxels_fall_back_to_the_column_label(scene):
    views, pts, *_ = scene
    r = PT.partition_group(pts, {1: 0.0, 2: 0.0}, Z, views, MARGIN, cutoff=0.0)       # every voxel is "too far": the column rule everywhere
    assert r["n_far"] == r["n_pile"] and sum(e["n_vox"] for e in r["items"].values()) == r["n_pile"]
    assert r["items"][1]["raw_ml"] < 0.8 * TRUE[1] and r["items"][2]["raw_ml"] > 1.2 * TRUE[2]   # columns give B the body under its overhang


def test_support_height_is_respected(scene):
    views, pts, *_ = scene
    flat = PT.partition_group(pts, {1: 0.0, 2: 0.0}, Z, views, MARGIN)
    raised = PT.partition_group(pts, {1: lambda q: np.full(len(q), 0.004), 2: 0.004}, Z, views, MARGIN)
    assert abs(flat["pile_ml"] - raised["pile_ml"] - 0.004 * 0.14 * 0.06 * 1e6) < 12      # a 4 mm raised support removes 4 mm x the footprint


# ---- run_meal wiring --------------------------------------------------------------------------------------------------------------------

def test_default_is_columns_and_amodal_fill_is_exclusive():
    import foodscan.run_meal as rm
    assert inspect.signature(rm._run).parameters["partition"].default == "columns"
    with pytest.raises(ValueError):
        rm._run(Path("/nonexistent"), partition="nearest", amodal_fill="ckpt.pt")
    with pytest.raises(ValueError):
        rm._run(Path("/nonexistent"), partition="rows")


def _two_item_scan(out, gap):
    """Two 60 x 50 x 40 / 50 x 50 x 30 mm boxes `gap` mm apart (0 = touching) rendered like eval.mf3d_to_scan, with one GT mask per box."""
    import open3d as o3d
    from eval import mf3d_to_scan as S
    from foodscan.run_meal import ARKIT_UP  # noqa: F401
    rng = np.random.default_rng(0)

    def box(x0, w, d, h):
        m = o3d.geometry.TriangleMesh.create_box(w, d, h).translate([x0, -d / 2, 0])
        m.compute_vertex_normals()
        return m
    a, b = box(-0.055 - gap / 2000, 0.06, 0.05, 0.04), box(0.005 + gap / 2000, 0.05, 0.05, 0.03)
    R_ = {k: S.Renderer(m, 320, rng) for k, m in (("all", a + b), ("a", a), ("b", b))}
    centre = np.array([0, 0, 0.02])
    frames = []
    for eye, target in S.trajectory(centre, 0.40, rng, 24):
        R = S.camera(eye, target, R_["all"].Kd)
        depth, ok = R_["all"].depth(R, eye, 0.001)
        rgb, _ = R_["all"].rgb(R, eye)
        ta, tb = (R_[k].cast(R, eye, R_[k].K, R_[k].w, R_[k].h) for k in "ab")
        ca, cb = np.where(ta[2], ta[0], np.inf), np.where(tb[2], tb[0], np.inf)
        mask = np.where(ca <= cb, np.where(ta[2], 1, 0), np.where(tb[2], 2, 0)).reshape(R_["all"].h, R_["all"].w)[::2, ::2].astype(np.uint8)
        T = S.M @ np.r_[np.c_[R.T, eye], [[0, 0, 0, 1]]] @ S.FLIP
        frames.append({"rgb": rgb, "depth": depth, "conf": np.where(ok, 2, 0), "mask": mask, "K": R_["all"].K, "T": T})
    scan = Path(out) / f"two_{gap}"
    S.write_scan(scan, frames, {"up_axis": "y"}, "a", (R_["all"].w, R_["all"].h))
    import json
    (scan / "gt/masks/instances.json").write_text(json.dumps({"1": {"name": "box a", "concept_index": 0, "mean_score": 1.0, "kind": "food"},
                                                              "2": {"name": "box b", "concept_index": 1, "mean_score": 1.0, "kind": "food"}}))
    return scan


KW = dict(nutrition=False, poses="arkit", volume="auto", pose_refine=False, support_local=False, dish_surface="off")


def test_run_meal_wiring_touching_and_separate_items():
    import foodscan.run_meal as rm
    with tempfile.TemporaryDirectory() as d:
        for gap, touching in ((0, True), (60, False)):
            scan = _two_item_scan(d, gap)
            run = lambda **k: rm.run(scan, masks_dir=scan / "gt/masks", **KW, **k)   # noqa: E731
            base, col, near = run(), run(partition="columns"), run(partition="nearest")
            vol = lambda r: [(i["id"], i["volume_ml"], i["mass_volume_ml"]) for i in r["items"]]   # noqa: E731
            assert vol(base) == vol(col) and len(base["items"]) == 2                  # flag off: bit-identical to the default
            assert "partition" not in base["support"] and all("partition" not in i for i in base["items"])
            rec = near["support"]["partition"]
            assert rec["groups"] == [] and vol(near) == vol(base)                      # apart, or touching side by side (no overlap in plan): per-item path untouched
            assert bool(rec["pairs"]) == touching and all(e["overlap_cells"] < PT.OVERLAP_MIN_CELLS for e in rec["pairs"])


def test_isolated_item_is_unchanged_with_the_flag_on():
    import open3d as o3d
    import foodscan.run_meal as rm
    from eval.mf3d_to_scan import render_scan
    box = o3d.geometry.TriangleMesh.create_box(0.06, 0.05, 0.04).translate([-0.03, -0.025, 0])
    box.compute_vertex_normals()
    with tempfile.TemporaryDirectory() as d:
        render_scan(box, Path(d), "box", {}, "box", np.random.default_rng(0), rgb_w=320, depth_noise=0.002)
        scan = Path(d) / "orbit" / "box"
        off = rm.run(scan, masks_dir=scan / "gt/masks", **KW)
        on = rm.run(scan, masks_dir=scan / "gt/masks", partition="nearest", **KW)
        assert on["items"] == off["items"] and on["totals"] == off["totals"]
        assert on["support"]["partition"]["groups"] == [] and on["support"]["partition"]["pairs"] == []
