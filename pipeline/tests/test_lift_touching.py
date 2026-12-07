"""Two touching boxes, the tall one occluding the low one in some views: each item keeps its own label and volume.

Without drift each item's plane-closed volume is within 15 % of its box. With nvsynth-like pose drift the TSDF fusion itself
loses volume (see results/metafood3d/e2e/runs/lift_v1/README.md), so there only the lift is asserted: < 3 % of an item's fused
points get the other item's label, with and without the per-frame drift correction.

    python tests/test_lift_touching.py        (also collected by pytest)
"""
from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np
import pytest
o3d = pytest.importorskip("open3d")                                       # open3d is a cluster-environment library (not installed on every machine)
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eval.mf3d_touch_scan import compose, render_multi  # noqa: E402
from eval.lift_touch_eval import confusion  # noqa: E402
from foodscan.run_meal import run  # noqa: E402


def _box(w, d, h):
    b = o3d.geometry.TriangleMesh.create_box(w, d, h)
    b.translate([-w / 2, -d / 2, 0])
    b.compute_vertex_normals()
    return b


@pytest.mark.parametrize("drift", [False, True])
def test_touching_boxes_keep_own_volume(drift):
    tall, low = _box(0.07, 0.07, 0.06), _box(0.07, 0.07, 0.025)     # 294 mL and 122.5 mL
    gt = [0.07 * 0.07 * 0.06 * 1e6, 0.07 * 0.07 * 0.025 * 1e6]
    d = Path(tempfile.mkdtemp())
    try:
        rng = np.random.default_rng(3)
        compose([tall, low], rng, isolated_last=False)               # touching, random side
        render_multi([tall, low], [[0.7, 0.3, 0.2], [0.3, 0.6, 0.3]], ["tall box", "low box"], d, "touch000", rng, rgb_w=320,
                     drift=drift)
        res = run(d / "orbit/touch000", masks_dir=d / "orbit/touch000/gt/masks", names=["tall box", "low box"], nutrition=False,
                  poses="arkit", volume="plane")
        got = {it["name"]: it["volume_envelope_ml"] for it in res["items"]}
        assert set(got) == {"tall box", "low box"}, got               # not merged, none lost
        conf = confusion(d / "orbit/touch000", 2)
        for k, other in ((1, 2), (2, 1)):
            assert conf[k]["lost_to"].get(other, 0.0) < 0.03, conf[k]
        if not drift:
            for name, g in zip(("tall box", "low box"), gt):
                assert abs(got[name] - g) < 0.15 * g, (name, got[name], g)
    finally:
        shutil.rmtree(d, ignore_errors=True)


if __name__ == "__main__":
    for drift in (False, True):
        test_touching_boxes_keep_own_volume(drift)
    print("ok")
