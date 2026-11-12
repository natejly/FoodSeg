"""eval.mf3d_to_scan --noise-profile: the default ("white") output is unchanged; iphone_v2 runs the synth.lidar sensor model."""
import hashlib
import tempfile
from pathlib import Path

import numpy as np
import pytest

o3d = pytest.importorskip("open3d")
from eval import mf3d_to_scan as S  # noqa: E402

# sha256 of the depth/*.f32 files of the 4-frame box scan below, taken from the pre-option mf3d_to_scan.py (HEAD)
GOLDEN_WHITE = "6f22ea6d79d0d4edd1908f332029c5183a2e14ca371eaf569023aef7e01e9e2c"


def _scan(**kw) -> Path:
    d = Path(tempfile.mkdtemp())
    box = o3d.geometry.TriangleMesh.create_box(0.10, 0.08, 0.05)
    box.translate([-0.05, -0.04, 0])
    box.compute_vertex_normals()
    S.render_scan(box, d, "box", {}, "box", np.random.default_rng(0), rgb_w=480, depth_noise=0.002, n_orbit=4, **kw)
    return d / "orbit/box"


def _hash(d: Path) -> str:
    return hashlib.sha256(b"".join(p.read_bytes() for p in sorted((d / "depth").glob("*.f32")))).hexdigest()


def test_default_output_bit_identical():
    assert _hash(_scan()) == GOLDEN_WHITE


def test_iphone_v2_scan():
    d = _scan(noise_profile="iphone_v2")
    assert _hash(d) != GOLDEN_WHITE
    z = np.fromfile(d / "depth/000001.f32", "<f4")
    c = np.fromfile(d / "conf/000001.u8", np.uint8)
    assert (z > 0).mean() > 0.95 and set(np.unique(c)) <= {0, 1, 2} and (c == 2).mean() > 0.8
    assert _hash(_scan(noise_profile="iphone_v2")) == _hash(d)      # deterministic per key
