"""realcheck helpers: frame-subset grid, PLY tilt estimator, sample-size functions, trajectory statistics (synthetic inputs, numpy / scipy only)."""
import json

import numpy as np

from eval import realcheck_inventory as RI
from eval import realcheck_plytilt as PT
from eval import realcheck_sizing as SZ
from eval.realcheck_run import subset_positions


def test_subset_positions_even_and_phases():
    p0 = subset_positions(292, 48, 0, 4)
    assert len(p0) == 48 and p0[0] == 0 and p0[-1] < 292
    assert np.all(np.diff(p0) >= 6)                     # 292 / 48 = 6.08
    p1 = subset_positions(292, 48, 1, 4)
    assert p1 != p0 and all(0 <= x < 292 for x in p1)
    assert subset_positions(100, None, 0, 4) == list(range(100)) and subset_positions(10, 12, 0, 4) == list(range(10))


def test_plytilt_recovers_tilt(tmp_path):
    rng = np.random.default_rng(0)
    th = np.radians(1.5)
    n = np.array([np.sin(th), np.cos(th), 0.0])
    u = np.cross(n, [0, 0, 1.0]); u /= np.linalg.norm(u)
    v = np.cross(n, u)
    P = rng.uniform(-.2, .2, (20000, 1)) * u + rng.uniform(-.2, .2, (20000, 1)) * v + rng.normal(0, .001, (20000, 1)) * n
    P = np.vstack([P, rng.uniform(-.05, .05, (3000, 3)) + [0, .03, 0]])
    f = tmp_path / "t.ply"
    f.write_bytes(("ply\nformat binary_little_endian 1.0\nelement vertex %d\nproperty float x\nproperty float y\nproperty float z\nend_header\n" % len(P)).encode() + P.astype("<f4").tobytes())
    nn, d, k = PT.ransac_plane(PT.read_ply(f))
    assert abs(np.degrees(np.arccos(nn[1])) - 1.5) < 0.1 and k > 18000


def test_sample_size_monotone():
    assert SZ.n_ci(5.0, 5.0) < SZ.n_ci(5.0, 2.0) < SZ.n_ci(5.0, 1.0)
    assert SZ.n_paired(2.8, 5.0) < SZ.n_paired(2.8, 2.0)
    assert SZ.n_paired(2.8, 3.0) <= SZ.n_paired(4.2, 3.0)


def test_inventory_stats_orbit(tmp_path):
    rows = []
    for k, a in enumerate(np.linspace(0, 2 * np.pi, 60, endpoint=False)):
        c = np.array([0.3 * np.cos(a), 0.3, 0.3 * np.sin(a)])         # 45 deg elevation (height 0.3 over a 0.3 m circle... look-at at the origin)
        z = -(0 - c) / np.linalg.norm(c)                               # camera looks along -z toward the origin: -z = (0 - c) / |c|
        x = np.cross([0, 1, 0], z); x /= np.linalg.norm(x)
        y = np.cross(z, x)
        T = np.eye(4); T[:3, 0], T[:3, 1], T[:3, 2], T[:3, 3] = x, y, z, c
        rows.append({"trackingState": "normal", "transform": T.tolist(), "timestamp": k * 0.05, "linearSpeed": 0.1, "angularSpeed": 10.0,
                     "imageWidth": 1920, "imageHeight": 1440, "depthWidth": 256, "depthHeight": 192, "intrinsics": [[1600, 0, 960], [0, 1600, 720], [0, 0, 1]]})
    (tmp_path / "frames.jsonl").write_text("\n".join(json.dumps(r) for r in rows))
    s = RI.stats(tmp_path)
    assert s["frames"] == 60 and abs(s["elev_deg"][2] - 45.0) < 1.0 and s["arc_deg"] > 340 and s["largest_azimuth_gap_deg"] < 10
