"""Crowded layout of --mesh-only (synth.mesh_place.place_crowded) and the benchmark planner: pure numpy."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from synth import mesh_place as mp  # noqa: E402
from synth.geometry import Container  # noqa: E402


def asset(i, sx, sy, h):
    return {"id": f"a{i}", "name": f"n{i}", "category": f"c{i}", "extent_m": [sx, sy, h], "fmt": "obj", "up_axis": "Z",
            "volume_ml": 50.0, "procedural": False, "role": "food", "path": f"/nonexistent/{i}.obj", "to_m": 1.0}


def test_place_crowded_touching_cluster_no_overlap():
    c = Container("plate", R=0.12, H=0.022, floor=0.004, well_r=0.06, rim_w=0.012)
    pcs = [{"asset": asset(i, 0.05, 0.04, 0.02), "scale": 1.0, "group": i} for i in range(5)]
    for seed in range(5):
        pl, un = mp.place_crowded(np.random.default_rng(seed), pcs, c.z_in, 0.095)
        assert not un
        d = [mp.poly_distance(a["poly"], b["poly"]) for k, a in enumerate(pl) for b in pl[k + 1:]]
        assert min(d) >= mp.CROWD_GAP_M[0] * 0.5               # hulls never intersect
        for k, a in enumerate(pl[1:], 1):                      # each piece touches an earlier one (grown by contact)
            assert min(mp.poly_distance(a["poly"], b["poly"]) for b in pl[:k]) <= mp.CROWD_GAP_M[1] + 1e-6


def test_default_mesh_only_has_sparse_layout():
    from synth import spec_hard
    spec_hard.enable_mesh_only()
    try:
        assert spec_hard.MESH_ONLY["layout"] == "sparse" and spec_hard.MESH_ONLY["plan"] == {}
    finally:
        spec_hard.MESH_ONLY = None
