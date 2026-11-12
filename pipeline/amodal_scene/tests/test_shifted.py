"""The claim of a GT mesh must have the mesh volume (the raw filled-voxel SDF is dilated by ~half a pitch)."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "sam3d_fuse" / ".."))


def test_shifted_volume():
    import trimesh
    from amodal_scene.shapes import make_sdf
    m = trimesh.creation.icosphere(subdivisions=4, radius=0.02)
    sdf = make_sdf(m, True)
    g = np.arange(-0.03, 0.03, 0.0005)
    X = np.stack(np.meshgrid(g, g, g, indexing="ij"), -1).reshape(-1, 3)
    vol = (sdf(X) <= 0).sum() * 0.0005 ** 3
    assert abs(vol / abs(m.volume) - 1) < 0.02
