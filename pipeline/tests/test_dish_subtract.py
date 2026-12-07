"""dish_subtract on a synthetic bowl with a known food volume: the fitted dish floor closes the food volume within 15 % (prior profile q=3, floor 6 mm vs truth q=2.5, floor 7 mm; no wall visible, food fills to the rim)."""
import numpy as np

import pytest

pytest.importorskip("open3d")                                       # open3d is a cluster-environment library (not installed on every machine)
from foodscan.dish_subtract import fit_dish
from foodscan.volume import Plane

R, H, FL, Q = 0.07, 0.05, 0.007, 2.5          # inner rim radius, rim height, floor, profile exponent of z_in(r) = FL + (H - FL) (r/R)^Q


def z_in(r):
    return FL + (H - FL) * (np.clip(r, 0, R) / R) ** Q


def test_bowl_filled_to_rim_floor_and_volume():
    rng = np.random.default_rng(0)
    plane = Plane(np.array([0.0, 0.0, 1.0]), 0.0)
    # dish points: rim ring (r in R..R+8 mm at H) + outer wall (r R+8 mm .. R+30 mm, height falling to 0), none of the inner wall (food fills the bowl)
    th = rng.uniform(0, 2 * np.pi, 6000)
    rr = rng.uniform(R, R + 0.008, 6000)
    rim = np.c_[rr * np.cos(th), rr * np.sin(th), np.full(6000, H) + rng.normal(0, 3e-4, 6000)]
    ro = rng.uniform(R + 0.008, R + 0.03, 6000)
    outer = np.c_[ro * np.cos(th), ro * np.sin(th), H * (1 - (ro - R - 0.008) / 0.022)]
    # food: fills to the rim with a flat top at H; its column over (x, y) is H - z_in(r)
    r = np.sqrt(rng.uniform(0, 1, 40000)) * (R - 0.001)
    ph = rng.uniform(0, 2 * np.pi, 40000)
    food = np.c_[r * np.cos(ph), r * np.sin(ph), np.full(40000, H - 0.0005)]
    pts = np.r_[rim, outer, food]
    labels = np.r_[np.zeros(len(rim) + len(outer), int), np.ones(len(food), int)]
    f, info = fit_dish(pts, labels, plane, dish_pts=np.r_[rim, outer])
    assert f is not None and info["path"] == "revolution" and info["curved"]
    g = np.linspace(-R, R, 141)
    X, Y = np.meshgrid(g, g)
    m = np.hypot(X, Y) < R - 0.001
    uv = np.c_[X[m], Y[m]]
    cell = (g[1] - g[0]) ** 2
    true_ml = float(((H - z_in(np.hypot(*uv.T))) * cell).sum() * 1e6)
    est_ml = float(((H - f(uv)) * cell).sum() * 1e6)
    assert abs(est_ml / true_ml - 1) < 0.15, (est_ml, true_ml, info)
