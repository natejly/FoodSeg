"""volume.underside_corrected_ml: plane-closing underside correction (plane path only)."""
import numpy as np

import pytest

pytest.importorskip("open3d")                                       # open3d is a cluster-environment library (not installed on every machine)
from foodscan import volume as V


def _top_of_ball(R=0.03, n=60000, seed=0):
    """Visible upper surface of a ball of radius R resting on the y=0 plane (y up): widest part (rim) sits R above it."""
    x = np.random.default_rng(seed).uniform(-R, R, (n, 2))
    x = x[np.hypot(*x.T) < R]
    return np.c_[x[:, 0], R + np.sqrt(R * R - (x ** 2).sum(1)), x[:, 1]]


def test_rim_height_drives_waste_and_carve_untouched():
    plane = V.Plane(np.array([0.0, 1.0, 0.0]), 0.0)
    ball = _top_of_ball()
    flat = np.c_[ball[:, 0], np.full(len(ball), 0.004), ball[:, 2]]    # thin pancake: rim at 4 mm
    big = 100.0
    assert V.underside_corrected_ml(big, ball, plane) < 0.9 * big
    assert V.underside_corrected_ml(big, flat, plane) > 0.95 * big
    assert V.underside_corrected_ml(big, ball[:0], plane) == big
    r = V.item_volume_result(big, ball, plane, "apple", carved_ml=70.0)       # carved: reported volume is the carve, untouched
    assert r["volume_ml"] == 70.0 and r["volume_envelope_ml"] == big
    r = V.item_volume_result(big, ball, plane, "apple")                       # plane path: corrected volume, raw envelope kept for the mass
    assert r["volume_ml"] < big == r["volume_envelope_ml"]
