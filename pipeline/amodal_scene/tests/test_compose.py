"""Partition rules on a toy scene: two touching boxes, the right one half hidden under a lid-like top surface of the left."""
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from amodal_scene.compose import Claim, partition  # noqa: E402


class _Plane:
    d = 0.0
    normal = np.array([0, 0, 1.0])

    def basis(self):
        return np.array([1.0, 0, 0]), np.array([0, 1.0, 0])


def toy():
    vox = 0.01
    g = SimpleNamespace(a0=0.0, b0=0.0, vox=vox, shape=(10, 4, 4), to_world=lambda pl, ia, ib, ih: np.stack(
        [(np.asarray(ia) + .5) * vox, (np.asarray(ib) + .5) * vox, (np.asarray(ih) + .5) * vox], -1))
    S = np.ones(g.shape, bool)
    top = np.full((10, 4), 0.04)
    lab = np.zeros((10, 4), int)
    lab[:5] = 1                                    # item 1 visible on the left five columns
    lab[5:] = 2
    P = np.array([[(i + .5) * vox, (j + .5) * vox, 0.04] for i in range(10) for j in range(4)])
    L = np.array([1 if p[0] < 0.05 else 2 for p in P])
    sc = SimpleNamespace(S=S, g=g, vox=vox, plane=_Plane(), top=top, toplab=lab, tree=cKDTree(P), L_all=L, items=[{"id": 1}, {"id": 2}])
    sc.S_voxels = lambda: (*np.nonzero(S), g.to_world(None, *np.nonzero(S)))
    return sc


def test_claim_rule_moves_hidden_voxels():
    sc = toy()
    # item 2's complete shape extends under item 1 down to x = 0.03 (box 0.03..0.10 in x), item 1 is x < 0.03 + its visible skin
    box2 = Claim(lambda X: np.maximum(0.03 - X[:, 0], X[:, 0] - 0.10), [0.065, 0.02, 0.02], 0.2)
    out = partition(sc, {2: box2}, skin=0.01, fallback="a")
    va, vb = out["vol"]["a"], out["vol"]["b"]
    assert va[1] > vb[1] and vb[2] > va[2]
    assert abs(sum(vb.values()) - out["S_ml"]) < 1e-6          # nothing lost, nothing invented
    assert "1-2" in out["iface"]["a"]
