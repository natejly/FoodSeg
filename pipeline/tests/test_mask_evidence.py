"""Opt-in mask evidence (foodscan.mask_evidence): item-local support, halo repair, silhouette carving, flag-off identity.

Scene: table z = 0, a flat plate floor (disc, radius 70 mm) lifted LIFT = 8 mm, and a dome (half ball, R = 25 mm, on the plate floor).
Truth volume = 2/3 pi R^3 = 32.7 mL; counted from the table plane the plate slab (pi r_fp^2 x 8 mm, 15.7 mL) is added on top.
"""
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
import pytest

pytest.importorskip("open3d")                                       # open3d is a cluster-environment library (not installed on every machine)
sys.path.insert(0, str(ROOT / "pipeline"))

from foodscan import mask_evidence as ME  # noqa: E402
from foodscan.volume import Plane, carve_item_volume, carve_survivors, make_owner  # noqa: E402

Z = Plane(np.array([0.0, 0.0, 1.0]), 0.0)
R, LIFT, PLATE_R = 0.025, 0.008, 0.07
W, H, F = 160, 120, 140.0
K = np.array([[F, 0, (W - 1) / 2], [0, F, (H - 1) / 2], [0, 0, 1.0]])
TRUE_ML = 2 / 3 * np.pi * R ** 3 * 1e6


def _pose(eye, target):
    z = target - eye
    z = z / np.linalg.norm(z)
    x = np.cross(z, [0, 0, 1.0])
    x /= np.linalg.norm(x)
    T = np.eye(4)
    T[:3, :3] = np.stack([x, np.cross(z, x), z], 1)
    T[:3, 3] = eye
    return T


def _render(T, domes, lift, rng, noise=0.0005):
    """(depth, label map) of a table + lifted plate + half-ball domes ((cx, cy, r) each, resting on the plate floor at z = lift)."""
    v, u = np.mgrid[0:H, 0:W]
    d = np.stack([(u - K[0, 2]) / F, (v - K[1, 2]) / F, np.ones((H, W))], -1).reshape(-1, 3) @ T[:3, :3].T
    e = T[:3, 3]
    t = np.full(len(d), np.inf)
    lab = np.zeros(len(d), int)
    tp = np.where(d[:, 2] < -1e-9, -e[2] / np.minimum(d[:, 2], -1e-9), np.inf)       # table
    t = tp.copy()
    tl = np.where(d[:, 2] < -1e-9, (lift - e[2]) / np.minimum(d[:, 2], -1e-9), np.inf)   # plate floor
    hit = e[None, :2] + tl[:, None] * d[:, :2]
    on_plate = np.isfinite(tl) & (np.hypot(hit[:, 0], hit[:, 1]) < PLATE_R) & (tl < t)
    t = np.where(on_plate, tl, t)
    for i, (cx, cy, r) in enumerate(domes, 1):
        c = np.array([cx, cy, lift])
        a, b, cc = (d * d).sum(1), 2 * d @ (e - c), ((e - c) ** 2).sum() - r * r
        disc = b * b - 4 * a * cc
        ts = np.where(disc > 0, (-b - np.sqrt(np.maximum(disc, 0))) / (2 * a), np.inf)
        ok = np.isfinite(ts) & (e[2] + ts * d[:, 2] >= lift) & (ts < t)
        t = np.where(ok, ts, t)
        lab[ok] = i
    depth = np.where(np.isfinite(t), t + rng.normal(0, noise, t.shape), 0.0)
    return depth.reshape(H, W).astype(np.float32), lab.reshape(H, W), e + t[:, None] * d


def _scene(domes, lift=LIFT, seed=0, n=24):
    rng = np.random.default_rng(seed)
    centre = np.array([np.mean([c[0] for c in domes]), np.mean([c[1] for c in domes]), lift + R / 2])
    views, labs, pts, plab = [], [], [], []
    for az, el in zip(np.radians(np.arange(0, 360, 360 / n)), np.radians(35 + 15 * rng.random(n))):
        T = _pose(centre + 0.32 * np.array([np.cos(az) * np.cos(el), np.sin(az) * np.cos(el), np.sin(el)]), centre)
        depth, lab, X = _render(T, domes, lift, rng)
        views.append((K, T, depth))
        labs.append(lab)
        m = lab.reshape(-1) > 0
        pts.append(X[m])
        plab.append(lab.reshape(-1)[m])
    return views, labs, np.concatenate(pts), np.concatenate(plab)


def _mviews(views, labs):
    return [dict(K=k, T=t, depth=dp, food=lb > 0, s=1.0, index=i) for i, ((k, t, dp), lb) in enumerate(zip(views, labs))]


def test_local_support_recovers_volume_and_global_plane_overcounts():
    views, labs, pts, plab = _scene([(0.0, 0.0, R)])
    ring = ME.ring_points(_mviews(views, labs), Z)
    lab = ME.assign_ring(ring, make_owner(pts, plab))
    for fit in ("plane", "const"):
        dz, info = ME.item_support(ring, lab == 1, pts, Z, fit)
        assert info["status"] == "ok" and abs(dz - LIFT) < 0.0012, (fit, dz, info)
    dz, _ = ME.item_support(ring, lab == 1, pts, Z)
    glob, _ = carve_item_volume(pts, Z, views, margin=0.002)
    loc, _ = carve_item_volume(pts[Z.height(pts) > dz + 0.001], Plane(Z.normal, Z.d - dz), views, margin=0.002)
    assert glob > 1.35 * TRUE_ML, (glob, TRUE_ML)              # the slab under the dome is counted from the table plane
    assert abs(loc / TRUE_ML - 1) < 0.10, (loc, TRUE_ML)


def test_local_support_falls_back_on_thin_or_inconsistent_ring():
    views, labs, pts, plab = _scene([(0.0, 0.0, R)], n=24)
    ring = ME.ring_points(_mviews(views, labs), Z)
    lab = ME.assign_ring(ring, make_owner(pts, plab))
    sel = lab == 1
    few = sel & (ring["view"] < 3)                               # too few views
    dz, info = ME.item_support(ring, few, pts, Z)
    assert dz == 0.0 and info["status"].startswith("fallback")
    r2 = dict(ring, h=ring["h"] + np.random.default_rng(0).normal(0, 0.01, len(ring["h"])))   # 10 mm scatter: inconsistent ring
    dz, info = ME.item_support(r2, sel, pts, Z)
    assert dz == 0.0 and "spread" in info["status"]
    bare, labs0, pts0, plab0 = _scene([(0.0, 0.0, R)], lift=0.0)   # no lift: dz ~ 0 (never negative)
    ring0 = ME.ring_points(_mviews(bare, labs0), Z)
    dz0, _ = ME.item_support(ring0, ME.assign_ring(ring0, make_owner(pts0, plab0)) == 1, pts0, Z)
    assert 0.0 <= dz0 < 0.001


def test_halo_fix_resets_bled_pixels_only():
    rng = np.random.default_rng(0)
    T = _pose(np.array([0.2, 0.0, 0.25]), np.array([0.0, 0.0, 0.01]))
    depth, lab, _ = _render(T, [(0.0, 0.0, R)], 0.0, rng, noise=0.0)
    food = lab > 0
    from scipy import ndimage
    D = ndimage.distance_transform_edt(~food)
    bled = depth.copy()
    band = (D > 0) & (D <= 2)
    bled[band] -= 0.010                                         # bleed: edge halo reads 10 mm too near
    fr = SimpleNamespace(index=0, depth=lambda smoothed=False: bled, K_depth=K, T_cw=T, depth_size=(W, H), lidar_size=(W, H), depth_edit=None)
    n = ME.halo_fix([fr], {0: lab.astype(np.uint8) * 3}, Z)
    e = fr.depth_edit
    assert n > 0.5 * band.sum()
    far = ~band
    assert np.array_equal(e[far], bled[far])                    # nothing outside the 2 px band (food pixels included) is touched
    fixed = band & (np.abs(e - depth) < 1e-4)
    assert fixed.sum() > 0.6 * band.sum()                       # bled band pixels are back at the table depth (the dome itself is untouched)


def test_mask_carve_removes_bleed_wider_than_the_halo_and_keeps_the_object():
    # fronto-parallel: object pixels cols 40-79 at 0.30 m, background 0.40 m, depth bleed: cols 80-91 (12 px) also read 0.30 m
    from scipy import ndimage
    depth = np.full((20, 160), 0.40, np.float32)
    depth[:, 40:92] = 0.30
    Kf = np.array([[100.0, 0, 79.5], [0, 100.0, 9.5], [0, 0, 1.0]])
    food = np.zeros(depth.shape, bool)
    food[:, 40:80] = True
    out = [ndimage.distance_transform_edt(~food) > ME.MASK_TOL_PX]
    at = lambda col: np.array([[(col - 79.5) * 0.30 / 100, 0.0, 0.30]])        # noqa: E731  voxel on the 0.30 m surface at that pixel column
    for col, expect_removed in ((60, False), (81, False), (86, True), (90, True)):   # inside, 2 px out (halo, kept), 7 and 11 px out (carved)
        plain = carve_survivors(at(col), [(Kf, np.eye(4), depth)], margin=0.002)
        sil = carve_survivors(at(col), [(Kf, np.eye(4), depth)], margin=0.002, outside=out)
        assert plain.all() and bool(sil.all()) != expect_removed, col

    views, labs, pts, plab = _scene([(0.0, 0.0, R)])           # on a clean orbit the silhouette evidence does not erode the object
    outside = ME.outside_maps([SimpleNamespace(index=i, depth_size=(W, H), lidar_size=(W, H)) for i in range(len(labs))],
                              {i: lb.astype(np.uint8) for i, lb in enumerate(labs)})
    cand = pts[Z.height(pts) > LIFT + 0.001]
    pl = Plane(Z.normal, Z.d - LIFT)
    clean, _ = carve_item_volume(cand, pl, views, margin=0.002, outside=outside)
    plain, _ = carve_item_volume(cand, pl, views, margin=0.002)
    assert abs(clean / TRUE_ML - 1) < 0.10 and clean <= plain + 1e-9, (clean, plain, TRUE_ML)


def test_other_item_pixels_do_not_carve_this_item():
    # one view, fronto-parallel: item A pixels (cols 40-79) depth 0.30; neighbour B (cols 80-119) depth 0.30 as well (touching)
    depth = np.full((20, 160), 0.40, np.float32)
    depth[:, 40:120] = 0.30
    Kf = np.array([[100.0, 0, 79.5], [0, 100.0, 9.5], [0, 0, 1.0]])
    T = np.eye(4)
    food_union = np.zeros(depth.shape, bool)
    food_union[:, 40:120] = True
    food_a = np.zeros(depth.shape, bool)
    food_a[:, 40:80] = True
    from scipy import ndimage
    out = lambda f: ndimage.distance_transform_edt(~f) > 3          # noqa: E731
    X = np.array([[(100 - 79.5) * 0.3 / 100, 0.0, 0.30]])            # on B's surface, i.e. a voxel at the contact face / inside B's pixels
    keep_union = carve_survivors(X, [(Kf, T, depth)], margin=0.002, outside=[out(food_union)])
    keep_a_only = carve_survivors(X, [(Kf, T, depth)], margin=0.002, outside=[out(food_a)])
    assert keep_union.all() and not keep_a_only.all()           # only the union map treats B's pixels as 'not empty'
    # occlusion: a voxel behind the surface of an outside pixel is not carved
    Xb = np.array([[(10 - 79.5) * 0.45 / 100, 0.0, 0.45]])           # behind the 0.40 m background surface
    assert carve_survivors(Xb, [(Kf, T, depth)], margin=0.002, outside=[out(food_union)]).all()
    Xf = np.array([[(10 - 79.5) * 0.35 / 100, 0.0, 0.35]])           # in front of it, over an outside pixel -> empty
    assert not carve_survivors(Xf, [(Kf, T, depth)], margin=0.002, outside=[out(food_union)]).all()


def test_missing_masks_and_flag_off_are_identity():
    views, labs, pts, plab = _scene([(0.0, 0.0, R)], n=8)
    X = np.random.default_rng(0).uniform(-0.03, 0.03, (4000, 3)) + [0, 0, 0.03]
    base = carve_survivors(X, views, margin=0.002, min_votes=2)
    assert np.array_equal(base, carve_survivors(X, views, margin=0.002, min_votes=2, outside=[None] * len(views)))
    # a frame without a mask, and one whose union is empty, give no silhouette evidence
    frames = [SimpleNamespace(index=i, depth_size=(W, H), lidar_size=(W, H)) for i in range(3)]
    om = ME.outside_maps(frames, {0: np.zeros((H, W), np.uint8), 1: (labs[1] > 0).astype(np.uint8)})
    assert om[0] is None and om[2] is None and om[1] is not None
    a, _ = carve_item_volume(pts, Z, views)
    b, _ = carve_item_volume(pts, Z, views, outside=None)
    assert a == b


def test_run_meal_flags_defaults():
    """halo_fix / mask_carve stay opt-in; support_local is None (default on, resolved in _run; off under carve_legacy)."""
    import inspect
    from foodscan import run_meal
    sig = inspect.signature(run_meal._run).parameters
    assert all(sig[k].default is False for k in ("halo_fix", "mask_carve")) and sig["support_local"].default is None


def _ring_scene(lift=LIFT):
    views, labs, pts, plab = _scene([(0.0, 0.0, R)], lift=lift)
    ring = ME.ring_points(_mviews(views, labs), Z)
    return ring, ME.assign_ring(ring, make_owner(pts, plab)) == 1, pts


def _offset_views(ring, sd, seed=0):
    """Per-view vertical offsets (pose drift / correlated depth bias): every view sees the support shifted by its own amount."""
    off = np.random.default_rng(seed).normal(0, sd, int(ring["view"].max()) + 1)
    return dict(ring, h=ring["h"] + off[ring["view"].astype(int)])


def test_drifted_ring_is_refused_even_when_it_reports_a_lift():
    """The granola-bar failure: un-refined drifted poses make the ring a smear of views at different heights (view scatter ~5 mm); the old
    spread limit scaled with the drift-inclusive noise and accepted a 3.8 mm lift under a 2 mL item. Views that disagree must give dz = 0."""
    ring, sel, pts = _ring_scene(lift=0.0)
    for sd in (0.003, 0.006):
        dz, info = ME.item_support(_offset_views(ring, sd), sel, pts, Z)
        assert dz == 0.0 and info["status"].startswith("fallback") and info["view_sd_mm"] > 1.0, (sd, dz, info)
    ring, sel, pts = _ring_scene()                                   # a true 8 mm lift with 0.3 mm view jitter is still recovered
    dz, info = ME.item_support(_offset_views(ring, 0.0003), sel, pts, Z)
    assert info["status"] == "ok" and abs(dz - LIFT) < 0.0015, (dz, info)


def test_lift_within_the_noise_of_the_views_is_not_applied():
    """Correlated-noise case (analytic shapes, 5 mm correlated depth bias, flat table): the views agree to ~0.5 mm but a 0.3 mm 'lift' is inside
    2 standard errors of that scatter. Clipping such noise at 0 makes the estimate one-sided (+0.1..1 mm) and cost 0.5 pp median APE."""
    ring, sel, pts = _ring_scene(lift=0.0)
    jit = _offset_views(ring, 0.0005)
    jit["h"] = jit["h"] + 0.00015                                 # positive common offset: estimate ~ +0.1 mm, below 2 se
    dz, info = ME.item_support(jit, sel, pts, Z)
    assert info["status"] == "ok" and 0.3 < info["view_sd_mm"] <= 1.0, info
    assert info["dz_mm"] < 0.25 and (dz == 0.0 or 1e3 * dz > ME.LIFT_Z * info["se_mm"]), (dz, info)
    assert info["dz_const_mm"] > 0.0 and dz == 0.0, info          # a positive estimate inside 2 se (seed 0) is dropped, not applied
    jit["h"] = jit["h"] + 0.002                                   # the same scatter around a real 2 mm lift: kept
    dz2, _ = ME.item_support(jit, sel, pts, Z)
    assert abs(dz2 - 0.002) < 0.0007, dz2
