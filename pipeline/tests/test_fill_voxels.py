"""fill_voxels / voxel_volume must be within +-1 % of analytic volume (closed, leaky and nested-shell meshes)."""
import sys
from pathlib import Path

import numpy as np
import pytest

trimesh = pytest.importorskip("trimesh")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "eval" / "sam3d_real" / "improve"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "eval" / "sam3d_test"))
from common import fill_voxels, voxel_volume  # noqa: E402

SPH = trimesh.creation.icosphere(4, radius=1.0)


def punch(m, n, r, seed=1):
    """Delete faces within r of n random vertices (open mesh, leaky voxel shell)."""
    c, rng, keep = m.triangles_center, np.random.default_rng(seed), np.ones(len(m.faces), bool)
    for _ in range(n):
        keep &= np.linalg.norm(c - m.vertices[rng.integers(len(m.vertices))], axis=1) > r
    return trimesh.Trimesh(m.vertices, m.faces[keep], process=False)


def cavity():
    inner = trimesh.creation.icosphere(3, radius=0.5)
    inner.invert()
    return trimesh.util.concatenate([SPH, inner])


def box(e, k, rot=False):
    m = trimesh.creation.box(e)
    for _ in range(k):
        m = m.subdivide()
    if rot:                                                              # generic orientation: an axis-aligned box is a worst case of voxel quantisation
        m.apply_transform(trimesh.transformations.euler_matrix(0.5, 0.3, 0.7))
    return m


CASES = {
    "sphere": (lambda: SPH, 4 / 3 * np.pi),
    "box": (lambda: box((2, 1.4, 1.0), 3, rot=True), 2.8),
    "slab": (lambda: box((3, 2, 0.1), 4), 0.6),
    "box_aligned": (lambda: box((2, 1.4, 1.0), 3), 2.8),                   # lattice-aligned faces: worst case of voxel quantisation
    "sphere_open_holes": (lambda: punch(SPH, 3, 0.02), 4 / 3 * np.pi),   # ~3-voxel leaks: plain .fill() would stay hollow
    "sphere_inner_shell": (cavity, 4 / 3 * np.pi),                         # nested inverted shell: solid volume expected
}


@pytest.mark.parametrize("name", CASES)
def test_fill_bias(name):
    make, truth = CASES[name]
    vox, mat = fill_voxels(make())
    assert abs(voxel_volume(vox, mat) / truth - 1) < 0.01
