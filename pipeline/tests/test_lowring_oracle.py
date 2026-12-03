"""eval.lowring_oracle: the escape test, the direction set and the subset rule on toy geometry (no scans needed)."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import lowring_oracle as O  # noqa: E402


def test_directions():
    d = O.fibonacci_hemisphere(256)
    assert d.shape == (256, 3) and np.allclose(np.linalg.norm(d, axis=1), 1) and (d[:, 1] > 0).all() and (np.diff(d[:, 1]) <= 1e-12).all()
    assert abs((d[:, 1] >= O.EL15).mean() - (1 - O.EL15)) < 0.01          # equal area: the share above 15 deg is 1 - sin(15 deg)


def _toy(n=60):
    occ = np.zeros((n, n, n), bool)
    occ[:, :4, :] = True                                                   # floor
    occ[20:40, 4:24, 10:50] = True                                         # a thick block ...
    occ[25:35, 4:19, 25:35] = False                                        # ... with a hollow ...
    # (the hollow stays covered by the block above it: a closed pocket) ...
    occ[28:32, 4:8, 10:25] = False                                         # ... and a low tunnel (4 x 4 cells, 15 long) from the hollow out through the wall toward -z
    return occ


def test_escape_pocket_and_tunnel():
    occ = _toy()
    lo = np.zeros(3)
    p = O.PITCH
    dirs = O.fibonacci_hemisphere(128)
    out_top = (np.array([[30, 40, 30]]) + 0.5) * p                        # above the block
    assert O.escapes(out_top, dirs, occ, lo, p)[0]
    in_pocket = (np.array([[30, 5, 28]]) + 0.5) * p                       # low in the hollow, level with the tunnel
    assert O.escapes(in_pocket, dirs, occ, lo, p, el_min_sin=0.0)[0]      # a near-horizontal ray leaves through the tunnel
    assert not O.escapes(in_pocket, dirs, occ, lo, p, el_min_sin=O.EL15)[0]   # every ray of elevation >= 15 deg hits the wall / roof
    high = (np.array([[30, 15, 30]]) + 0.5) * p                           # high in the hollow: the tunnel is below it
    assert not O.escapes(high, dirs, occ, lo, p, el_min_sin=O.EL15)[0]


def test_escape_normals_filter():
    occ = np.zeros((40, 40, 40), bool)
    occ[:, :4, :] = True
    lo = np.zeros(3)
    p = O.PITCH
    pt = (np.array([[20, 5, 20]]) + 0.5) * p
    dirs = O.fibonacci_hemisphere(64)
    up = np.array([[0.0, 1.0, 0.0]])
    down = np.array([[0.0, -1.0, 0.0]])
    assert O.escapes(pt, dirs, occ, lo, p, 0.0, up)[0]
    assert not O.escapes(pt, dirs, occ, lo, p, 0.0, down)[0]               # a surface facing down is seen by no upper-hemisphere direction
