import numpy as np
from eval.segmethods.geom_refine import refine_scene

UP = [0, 0, 1]


def sphere(c, r, n, rng):
    v = rng.normal(size=(n, 3))
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    v = v * r + c
    return v[v[:, 2] > 0.002]


def scene():
    rng = np.random.default_rng(0)
    plane = np.c_[rng.uniform(-.12, .12, (6000, 2)), rng.normal(0, 4e-4, 6000)]
    a = sphere([-0.02, 0, 0.02], 0.025, 4000, rng)
    b = sphere([0.026, 0, 0.02], 0.025, 4000, rng)
    xyz = np.vstack([plane, a, b])
    lab = np.r_[np.full(len(plane), 254), np.ones(len(a) + len(b))].astype(np.int32)
    return xyz, lab, len(plane), len(a)


def test_split_two_touching_spheres():
    xyz, lab, npl, na = scene()
    for m in ("watershed", "kmeans", "gmm", "concave"):
        l, nm, d = refine_scene(xyz, lab, {1: "ball"}, {"ball": 2}, {"stages": ["count"], "split": m}, UP)
        ids = [i for i in np.unique(l) if i > 0]
        assert len(ids) == 2, m
        la = l[npl:npl + na]
        assert np.bincount(la[la > 0]).max() > 0.85 * na, m


def test_clean_drops_surface_points():
    xyz, lab, npl, na = scene()
    lab2 = lab.copy()
    lab2[:200] = 1
    l, nm, d = refine_scene(xyz, lab2, {1: "ball"}, {"ball": 1}, {"stages": ["clean"]}, UP)
    assert (l[:200] > 0).sum() < 20


def test_complete_adds_points():
    xyz, lab, npl, na = scene()
    drop = np.nonzero(lab == 1)[0][::3]
    lab2 = lab.copy()
    lab2[drop] = 0
    l, nm, d = refine_scene(xyz, lab2, {1: "ball"}, {"ball": 1}, {"stages": ["complete"]}, UP)
    assert (l > 0).sum() > (lab2 == 1).sum() + 0.5 * len(drop)


def test_prune_and_merge():
    xyz, lab, npl, na = scene()
    lab2 = lab.copy()
    idx = np.nonzero(lab == 1)[0]
    lab2[idx[:50]] = 2
    l, nm, d = refine_scene(xyz, lab2, {1: "ball", 2: "ball"}, {"ball": 1}, {"stages": ["count"]}, UP)
    assert len([i for i in np.unique(l) if i > 0]) == 1


def test_boundary_runs():
    xyz, lab, npl, na = scene()
    lab2 = lab.copy()
    lab2[npl + na:] = 2
    l, nm, d = refine_scene(xyz, lab2, {1: "ball", 2: "ball"}, {"ball": 2}, {"stages": ["boundary"]}, UP)
    assert len([i for i in np.unique(l) if i > 0]) == 2
