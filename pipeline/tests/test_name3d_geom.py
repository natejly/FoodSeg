import numpy as np

from eval import name3d_geom as G


def _cyl(r=0.03, h=0.04, base=0.0, n=4000, seed=0):
    rng = np.random.default_rng(seed)
    a = rng.uniform(0, 2 * np.pi, n)
    rr = r * np.sqrt(rng.uniform(0, 1, n))
    top = np.stack([rr * np.cos(a), np.full(n, base + h), rr * np.sin(a)], 1)          # top disc (y up)
    a2 = rng.uniform(0, 2 * np.pi, n)
    z = rng.uniform(base, base + h, n)
    side = np.stack([r * np.cos(a2), z, r * np.sin(a2)], 1)
    return np.concatenate([top, side])


def test_min_area_rect_recovers_a_rotated_rectangle():
    rng = np.random.default_rng(1)
    p = np.stack([rng.uniform(-0.05, 0.05, 3000), rng.uniform(-0.02, 0.02, 3000)], 1)
    a = np.radians(33)
    p = p @ np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    lng, sht = G.min_area_rect(p)
    assert abs(lng - 0.10) < 0.004 and abs(sht - 0.04) < 0.004


def test_fit_plane_on_a_tilted_table():
    rng = np.random.default_rng(2)
    xz = rng.uniform(-0.3, 0.3, (6000, 2))
    n_true = np.array([0.02, 1.0, -0.01])
    n_true /= np.linalg.norm(n_true)
    y = -(n_true[0] * xz[:, 0] + n_true[2] * xz[:, 1]) / n_true[1] + 0.001 * rng.normal(size=6000)
    P = np.stack([xz[:, 0], y, xz[:, 1]], 1)
    P = np.concatenate([P, _cyl() + [0.0, 0.0, 0.0]])             # an item sitting on the plane
    n, p0, frac = G.fit_plane(P)
    assert n @ n_true > 0.9995 and abs((p0 - P[0]) @ n) < 0.01 and frac > 0.4


def test_instance_geometry_of_a_cylinder():
    P = _cyl(r=0.03, h=0.04)
    g = G.instance_geometry(P, np.array([0.0, 1.0, 0.0]), np.zeros(3), vol_c=1.0)
    assert abs(g["height_cm"] - 4.0) < 0.5
    assert abs(g["long_cm"] - 6.0) < 0.6 and abs(g["short_cm"] - 6.0) < 0.6
    assert g["shape"] == "round"
    assert abs(g["prism_ml"] - np.pi * 3 ** 2 * 4) < 0.25 * np.pi * 3 ** 2 * 4        # pi r^2 h = 113 mL


def test_shape_words():
    assert G.shape_word(0.01, 0.10, 0.09, 1, 0.95) == "flat"
    assert G.shape_word(0.04, 0.12, 0.05, 1, 0.95) == "elongated"
    assert G.shape_word(0.04, 0.06, 0.05, 1, 0.95) == "round"
    assert G.shape_word(0.04, 0.10, 0.09, 4, 0.9) == "pile"
    assert G.shape_word(0.04, 0.10, 0.09, 1, 0.5) == "pile"


def test_pick_views_prefix_property_and_azimuth_spread():
    az = {i: 15.0 * i for i in range(24)}
    score = {i: 100.0 - abs(i - 5) for i in range(24)}
    v5 = G.pick_views(score, az, 5)
    assert v5[0] == 5
    assert G.pick_views(score, az, 3) == v5[:3] and G.pick_views(score, az, 1) == v5[:1]
    for a in range(len(v5)):
        for b in range(a):
            assert abs((az[v5[a]] - az[v5[b]] + 180) % 360 - 180) >= 40


def test_view_visibility_detects_occlusion():
    K = np.array([[200.0, 0, 64], [0, 200.0, 48], [0, 0, 1]])
    T = np.eye(4)                                                    # camera at the origin looking along +z (OpenCV)
    P = np.array([[0.0, 0.0, 0.5], [0.01, 0.0, 0.5], [0.0, 0.01, 0.5], [0.01, 0.01, 0.5]])
    depth = np.full((96, 128), 0.5)
    assert G.view_visibility(P, K, T, depth) == 1.0
    occl = depth.copy()
    occl[40:60, 55:75] = 0.3                                          # something 20 cm closer in front
    assert G.view_visibility(P, K, T, occl) == 0.0
    off = P + np.array([5.0, 0.0, 0.0])
    assert G.view_visibility(off, K, T, depth) == 0.0                 # outside the image


def test_support_height_ring():
    rng = np.random.default_rng(3)
    uv = rng.uniform(-0.02, 0.02, (500, 2))
    bg = rng.uniform(-0.08, 0.08, (4000, 2))
    bg_h = np.full(4000, 0.012)
    s = G.support_height(uv, bg, bg_h)
    assert s is not None and abs(s - 0.012) < 1e-6
    assert G.support_height(uv, None, None) is None
