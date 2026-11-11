"""view_policy (fuse stride / confidence gate from the scan), foodscan.dish_surface (one fitted support surface), carve_item_volume(floor=)."""
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from foodscan import dish_surface as DS  # noqa: E402
from foodscan.run_meal import view_policy  # noqa: E402
from foodscan.volume import Plane, carve_item_volume  # noqa: E402

Z = Plane(np.array([0.0, 0.0, 1.0]), 0.0)


# ---- view_policy -----------------------------------------------------------------------------------------------------------------

def _frame(az_deg, frac2=1.0, frac1=0.0, rng=np.random.default_rng(0)):
    """Camera 0.3 m from the origin at azimuth az looking at it (OpenCV +Z forward); depth map whose conf is 2 for `frac2`, 1 for `frac1`, else 0."""
    az = np.radians(az_deg)
    eye = 0.3 * np.array([np.cos(az), np.sin(az), 0.0])
    z = -eye / np.linalg.norm(eye)
    x = np.cross(z, [0, 0, 1.0])
    x /= np.linalg.norm(x)
    T = np.eye(4)
    T[:3, :3] = np.stack([x, np.cross(z, x), z], 1)
    T[:3, 3] = eye
    u = rng.random((20, 20))
    conf = np.where(u < frac2, 2, np.where(u < frac2 + frac1, 1, 0)).astype(np.uint8)
    return SimpleNamespace(T_cw=T, confidence=lambda: conf, depth=lambda: np.full((20, 20), 0.3, np.float32))


def _scan(step_deg, n=40, **kw):
    frames = [_frame(i * step_deg, **kw) for i in range(n)]
    return SimpleNamespace(good_frames=lambda stride=1: frames[::stride], frames=frames)


def test_view_policy_stride_from_angular_step():
    assert view_policy(_scan(0.5))["stride"] == 2           # phone scan: near-duplicate neighbours
    assert view_policy(_scan(15.0, n=24))["stride"] == 1    # 24-view orbit: every view counts
    assert view_policy(_scan(0.5))["step_deg"] == pytest.approx(0.5, abs=0.02)
    assert view_policy(SimpleNamespace(good_frames=lambda stride=1: [], frames=[]))["stride"] == 1   # too few frames: no subsampling


def test_view_policy_confidence_gate():
    assert view_policy(_scan(0.5))["min_conf"] == 2                                    # all conf 2
    assert view_policy(_scan(0.5, frac2=0.55, frac1=0.4))["min_conf"] == 2             # graded but enough high returns
    p = view_policy(_scan(0.5, frac2=0.1, frac1=0.8))                                  # almost nothing high: gate drops
    assert p["min_conf"] == 1 and p["frac_conf_ge2"] < 0.25
    assert view_policy(_scan(0.5, frac2=0.05, frac1=0.05))["min_conf"] == 0


# ---- dish_surface ----------------------------------------------------------------------------------------------------------------

def _cloud(floor, plate_r=0.09, n_plate=30000, noise=0.0005, seed=0, dome_r=0.025, n_table=5000):
    """Fused-cloud stand-in: dish points z = floor(x, y) (disc), table points outside it, one dome (food, label 1) on the dish at the origin."""
    rng = np.random.default_rng(seed)
    r = plate_r * np.sqrt(rng.random(n_plate))
    t = 2 * np.pi * rng.random(n_plate)
    x, y = r * np.cos(t), r * np.sin(t)
    plate = np.stack([x, y, floor(x, y) + rng.normal(0, noise, n_plate)], 1)
    rt = plate_r + 0.15 * rng.random(n_table)
    tt = 2 * np.pi * rng.random(n_table)
    table = np.stack([rt * np.cos(tt), rt * np.sin(tt), rng.normal(0, noise, n_table)], 1)
    keep = np.hypot(plate[:, 0], plate[:, 1]) > dome_r
    nd = 4000
    th, ph = np.arccos(rng.random(nd)), 2 * np.pi * rng.random(nd)           # upper hemisphere
    dome = np.stack([dome_r * np.sin(th) * np.cos(ph), dome_r * np.sin(th) * np.sin(ph), floor(0, 0) + dome_r * np.cos(th)], 1)
    pts = np.concatenate([plate[keep], table, dome])
    lab = np.concatenate([np.zeros(keep.sum() + n_table, int), np.ones(nd, int)])
    return pts, lab, dome


def _median_under(f, dome):
    return float(np.median(f(Z.project_2d(dome))))


def test_dish_surface_flat_plate_10mm():
    pts, lab, dome = _cloud(lambda x, y: 0.010 + 0 * x)
    f, info = DS.dish_surface(pts, lab, Z)
    assert f is not None and info["status"] == "ok", info
    assert abs(_median_under(f, dome) - 0.010) < 0.002


def test_dish_surface_sloped_plate():
    floor = lambda x, y: 0.010 + 0.1 * x                     # ~5.7 deg tilt: 4 mm..16 mm over the plate  # noqa: E731
    pts, lab, dome = _cloud(floor)
    f, info = DS.dish_surface(pts, lab, Z)
    assert f is not None and info["deg"] >= 1, info
    q = Z.project_2d(dome)
    assert abs(f(np.zeros((1, 2)))[0] - 0.010) < 0.002 and abs(np.median(f(q)) - np.median(floor(q[:, 0], q[:, 1]))) < 0.002


def test_dish_surface_bowl():
    floor = lambda x, y: 0.010 + 10.0 * (x * x + y * y)      # curved wall: 10 mm at the centre, ~43 mm at r = 57 mm  # noqa: E731
    pts, lab, dome = _cloud(floor, plate_r=0.06)
    f, info = DS.dish_surface(pts, lab, Z, "auto")
    assert f is not None and info["deg"] == 2, info
    q = Z.project_2d(dome)
    assert abs(np.median(f(q)) - np.median(floor(q[:, 0], q[:, 1]))) < 0.002


def test_dish_surface_none_without_dish_points():
    # bare table (isolated object: MF3D / NV-3D): noisy table points around the food, nothing above 2 mm that is not food
    pts, lab, _ = _cloud(lambda x, y: 0 * x, noise=0.001)
    assert DS.dish_surface(pts, lab, Z)[0] is None
    pts2 = pts[lab > 0]                                      # no non-food points at all
    assert DS.dish_surface(pts2, lab[lab > 0], Z)[0] is None
    assert DS.dish_surface(pts, np.zeros(len(pts), int), Z)[1]["status"] == "no food"


def test_dish_surface_support_is_container_support():
    pts, lab, dome = _cloud(lambda x, y: 0.010 + 0 * x)
    f, _ = DS.dish_surface(pts, lab, Z)
    sup = DS.surface_support(f, pts, lab, Z)
    assert abs(float(np.median(sup.height_at(dome))) - 0.010) < 0.002


# ---- carve_item_volume(floor=) ---------------------------------------------------------------------------------------------------

def test_carve_floor():
    import test_mask_evidence as TM
    views, labs, pts, plab = TM._scene([(0.0, 0.0, TM.R)])
    base, _ = carve_item_volume(pts, Z, views, margin=0.002)
    assert carve_item_volume(pts, Z, views, margin=0.002, floor=None)[0] == base                    # default path unchanged
    zero = carve_item_volume(pts, Z, views, margin=0.002, floor=lambda q: np.zeros(len(q)))[0]
    assert abs(zero / base - 1) < 0.01
    dz = TM.LIFT
    raised = carve_item_volume(pts[Z.height(pts) > dz + 0.001], Plane(Z.normal, Z.d - dz), views, margin=0.002)[0]
    fl = carve_item_volume(pts[Z.height(pts) > dz + 0.001], Z, views, margin=0.002, floor=lambda q: np.full(len(q), dz))[0]
    assert abs(fl / raised - 1) < 0.03, (fl, raised)
    assert abs(fl / TM.TRUE_ML - 1) < 0.10


def test_run_meal_dish_surface_identical_on_bare_table():
    """Isolated object on a bare table: no dish found -> dish_surface flat/surface give the same items as off (ring support stays)."""
    import tempfile
    import open3d as o3d
    import foodscan.run_meal as rm
    from eval.mf3d_to_scan import render_scan
    box = o3d.geometry.TriangleMesh.create_box(0.06, 0.05, 0.04).translate([-0.03, -0.025, 0])
    box.compute_vertex_normals()
    with tempfile.TemporaryDirectory() as d:
        render_scan(box, Path(d), "box", {}, "box", np.random.default_rng(0), rgb_w=320, depth_noise=0.002)
        scan = Path(d) / "orbit" / "box"
        kw = dict(masks_dir=scan / "gt/masks", names=["box"], nutrition=False, poses="arkit", volume="auto", pose_refine=False, support_local=True)
        off = rm.run(scan, **kw)
        for mode in ("flat", "surface"):
            r = rm.run(scan, dish_surface=mode, **kw)
            assert r["support"]["dish_surface"]["status"].startswith("fallback") or r["support"]["dish_surface"]["status"] == "no food"
            assert r["items"] == off["items"] and r["totals"] == off["totals"]
        with pytest.raises(ValueError):
            rm._run(Path("/nonexistent"), dish_surface="bogus")
