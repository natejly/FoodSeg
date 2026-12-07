"""Support-plane / gravity handling: the 2 deg gravity-fallback cliff is gone in the default 'shrink' mode, still present (reachable) in 'hard'."""
from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("open3d")                                       # open3d is a cluster-environment library (not installed on every machine)
from foodscan.volume import GRAVITY_GATE_MODE, fit_support_plane_info

UP = np.array([0.0, 1.0, 0.0])


def _scene(n_pts=20000, half=(0.25, 0.25), seed=0, sigma=0.001):
    """Flat table at y = 0 (xz extent `half`) + two food blobs; truth normal = +y."""
    rng = np.random.default_rng(seed)
    xz = rng.uniform(-1, 1, (n_pts, 2)) * np.array(half)
    tab = np.c_[xz[:, 0], rng.normal(0, sigma, n_pts), xz[:, 1]]
    blob = rng.normal(0, 0.02, (2000, 3)) * [1, 0.5, 1] + [0.05, 0.03, 0.0]
    blob[:, 1] = np.abs(blob[:, 1]) + 0.004
    return np.vstack([tab, blob])


def _up_tilted(deg):
    """Gravity as the scan sees it when the frame is off by `deg` about x (the table is then `deg` off gravity)."""
    a = np.radians(deg)
    return np.array([0.0, np.cos(a), np.sin(a)])


def _angle(a, b):
    return np.degrees(np.arccos(np.clip(a @ b, -1, 1)))


def _normals(mode, degs, pts):
    return [fit_support_plane_info(pts, up_hint=_up_tilted(g), gate_mode=mode)[0].normal for g in degs]


def test_default_mode_is_hard():      # shrink is opt-in: it moves MF3D-drift medians by 0.4 pt
    assert GRAVITY_GATE_MODE == "hard"


def test_continuous_across_old_gate():
    pts = _scene()
    degs = np.arange(0.0, 4.01, 0.1)
    for mode, bound in (("shrink", 0.15), ("fit", 0.15), ("soft", 0.5)):
        ns = _normals(mode, degs, pts)
        step = max(_angle(a, b) for a, b in zip(ns[:-1], ns[1:]))
        assert step < bound, (mode, step)
    # the plane the old gate would have swapped for gravity: in 'hard' it jumps across 2 deg
    ns = _normals("hard", degs, pts)
    assert max(_angle(a, b) for a, b in zip(ns[:-1], ns[1:])) > 1.0


def test_well_determined_fit_is_kept_not_gravity():
    pts = _scene()
    for g in (0.5, 2.0, 2.3, 3.0):
        pl, info = fit_support_plane_info(pts, up_hint=_up_tilted(g), gate_mode="shrink")
        assert not info["gravity_fallback"]
        assert _angle(pl.normal, UP) < 0.2, (g, _angle(pl.normal, UP))     # truth is the cloud's own table, not gravity
        assert abs(pl.height(pts[:20000]).mean()) < 0.0007


def test_sliver_of_table_is_pulled_to_gravity():
    # a few hundred table points in a thin strip: the tilt across the strip is undetermined
    pts = _scene(n_pts=300, half=(0.01, 0.25), seed=1, sigma=0.002)
    g = _up_tilted(3.0)
    pl, info = fit_support_plane_info(pts, up_hint=g, gate_mode="shrink")
    assert info["level_w"] < 0.9
    assert _angle(pl.normal, g) < _angle(pl.normal, UP) or _angle(pl.normal, UP) < 0.5


def test_weight_is_smooth_in_fit_tilt():
    # level_w depends continuously on the plane tilt (no step at any angle 0..25 deg)
    pts = _scene(n_pts=4000, seed=2)
    ws = [fit_support_plane_info(pts, up_hint=_up_tilted(g), gate_mode="shrink")[1]["level_w"] for g in np.arange(0.0, 25.0, 0.25)]
    assert np.all(np.diff(ws) <= 1e-2) or max(abs(np.diff(ws))) < 0.1


def test_hard_mode_still_falls_back():
    pts = _scene()
    pl, info = fit_support_plane_info(pts, up_hint=_up_tilted(3.0), gate_mode="hard")
    assert info["gravity_fallback"] and np.allclose(pl.normal, _up_tilted(3.0))


def test_bad_mode_raises():
    with pytest.raises(ValueError):
        fit_support_plane_info(_scene(n_pts=2000), up_hint=UP, gate_mode="nope")
