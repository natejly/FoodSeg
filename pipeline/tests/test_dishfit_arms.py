"""Synthetic checks of the dishfit arms: a noisy bowl of revolution with a food blob in the middle."""
import numpy as np
import pytest

pytest.importorskip("open3d")                                       # open3d is a cluster-environment library (not installed on every machine)
from eval import dishfit_arms as A
from foodscan.volume import Plane

R_IN, H, FLOOR, Q = 0.10, 0.05, 0.008, 2.5


def bowl_scene(seed=0, sigma=0.0008, food_r=0.04, arc=2 * np.pi):
    rng = np.random.default_rng(seed)
    th = rng.uniform(-arc / 2, arc / 2, 60000)
    r = rng.uniform(0, R_IN, 60000)
    z = FLOOR + (H - FLOOR) * (r / R_IN) ** Q + rng.normal(0, sigma, len(r))
    dish = np.stack([r * np.cos(th), z, r * np.sin(th)], 1)
    # rim ring (a thin lip at the rim height, 5 mm wide) so the rim circle is observable
    thr = rng.uniform(-arc / 2, arc / 2, 4000)
    rr = rng.uniform(R_IN, R_IN + 0.005, 4000)
    rim = np.stack([rr * np.cos(thr), H + rng.normal(0, sigma, 4000), rr * np.sin(thr)], 1)
    tab = np.stack([rng.uniform(-0.3, 0.3, 20000), rng.normal(0, sigma, 20000), rng.uniform(-0.3, 0.3, 20000)], 1)
    tab = tab[np.linalg.norm(tab[:, [0, 2]], axis=1) > R_IN + 0.01]
    # food: a blob standing on the dish floor in the middle (labelled 1)
    fr = food_r * np.sqrt(rng.uniform(0, 1, 6000))
    ft = rng.uniform(0, 2 * np.pi, 6000)
    food = np.stack([fr * np.cos(ft), FLOOR + 0.02 + rng.normal(0, sigma, 6000), fr * np.sin(ft)], 1)
    keep = np.linalg.norm(dish[:, [0, 2]], axis=1) > food_r
    pts = np.concatenate([dish[keep], rim, tab, food])
    lab = np.concatenate([np.zeros(keep.sum() + len(rim) + len(tab), int), np.ones(len(food), int)])
    return pts, lab, Plane(np.array([0.0, 1.0, 0.0]), 0.0)


def truth(q):
    r = np.clip(np.linalg.norm(q, axis=1), 0, R_IN)
    return FLOOR + (H - FLOOR) * (r / R_IN) ** Q


@pytest.mark.parametrize("arm,tol", [("a", 0.0045), ("b", 0.0015), ("c", 0.0015)])
def test_arms_recover_support_under_food(arm, tol):
    pts, lab, plane = bowl_scene()
    f, info = A.make_arm(arm, {})(pts, lab, plane)
    assert info["status"] == "ok" and "fallback" not in info
    q = np.random.default_rng(1).uniform(-0.035, 0.035, (400, 2))
    err = f(q) - truth(q)
    assert abs(err.mean()) < tol, (arm, err.mean())
    assert info["rim_r_mm"] == pytest.approx(1e3 * R_IN, abs=4)


def test_partial_wall_arc_still_fits_axis():
    pts, lab, plane = bowl_scene(arc=np.radians(170))
    ax, why = A.find_axis(*A.observe(pts, lab, plane)[:4])
    assert ax is not None, why
    assert np.linalg.norm(ax["c"]) < 0.006


def test_isotonic_is_monotone_and_pools():
    y = np.array([1.0, 3.0, 2.0, 4.0, 3.5, 5.0])
    z = A.isotonic_increasing(y, np.ones(6))
    assert np.all(np.diff(z) >= -1e-12) and z[1] == pytest.approx(2.5)


def test_axis_offset_perturbation_changes_surface():
    pts, lab, plane = bowl_scene()
    f0, _ = A.make_arm("b", {})(pts, lab, plane)
    f2, _ = A.make_arm("b_dx2", {})(pts, lab, plane)
    q = np.array([[0.03, 0.0], [-0.03, 0.0]])
    assert np.abs(f2(q) - f0(q)).max() > 1e-4


def test_thin_offset_follows_local_bias():
    """A food item whose immediate surroundings sit 1.5 mm above the base surface gets a (shrunk) positive offset; an item above the threshold gets none."""
    pts, lab, plane = bowl_scene()
    r = np.linalg.norm(pts[:, [0, 2]], axis=1)
    bump = (lab == 0) & (r > 0.043) & (r < 0.052) & (pts[:, 1] > 0.002)       # the ring just outside the food (radius 4 cm)
    pts2 = pts.copy()
    pts2[bump, 1] += 0.0015
    f0, _ = A.make_arm("b", {})(pts2, lab, plane)
    f1, info = A.make_arm("b_thin40", {})(pts2, lab, plane)
    q = np.array([[0.0, 0.0], [0.01, 0.01]])
    assert 0.00003 < (f1(q) - f0(q)).mean() < 0.0016          # the base fit already absorbs most of the bump (leverage of the extrapolation)
    f2, _ = A.make_arm("b_thin5", {})(pts2, lab, plane)        # the item is ~12 mm above the surface: above T = 5 mm, no offset
    assert np.allclose(f2(q), f0(q))
