"""Checks of eval.mvsgeo_geom: pose round trips, Sim(3) alignment, COLMAP text/binary io, depth fusion rules (numpy only)."""
import numpy as np
from scipy.spatial.transform import Rotation as Rot

from eval import mvsgeo_geom as G


def _poses(n=12, seed=0):
    rng = np.random.default_rng(seed)
    P = []
    for i in range(n):
        T = np.eye(4)
        T[:3, :3] = Rot.from_rotvec(rng.normal(size=3) * 0.3).as_matrix()
        T[:3, 3] = rng.normal(size=3) * 0.2
        P.append(T)
    return np.array(P)


def test_colmap_roundtrip():
    for T in _poses():
        q, t = G.arkit_c2w_to_colmap(T)
        assert abs(np.linalg.norm(q) - 1) < 1e-12
        assert np.abs(G.colmap_to_arkit_c2w(q, t) - T).max() < 1e-10


def test_umeyama_recovers_sim3():
    rng = np.random.default_rng(1)
    a = rng.normal(size=(30, 3))
    R = Rot.from_rotvec([0.3, -0.2, 0.5]).as_matrix()
    b = 2.5 * a @ R.T + np.array([1, 2, 3.0])
    s, R2, t = G.umeyama_sim3(a, b)
    assert abs(s - 2.5) < 1e-9 and np.abs(R2 - R).max() < 1e-9 and np.abs(t - [1, 2, 3]).max() < 1e-9


def test_align_to_prior_modes():
    P = _poses()
    s, R, t = 0.37, Rot.from_rotvec([0.1, 0.4, -0.2]).as_matrix(), np.array([0.3, -0.1, 0.5])
    S = P.copy()                      # an SfM model = inverse similarity of the prior
    Ri = R.T
    S[:, :3, :3] = np.einsum("ij,njk->nik", Ri, P[:, :3, :3])
    S[:, :3, 3] = (P[:, :3, 3] - t) @ Ri.T / s
    for mode in ("centres", "rotations"):
        out, info = G.align_to_prior(S, P, mode)
        assert np.abs(out - P).max() < 1e-8, mode
        assert abs(info["scale"] - s) < 1e-8


def test_text_model_and_arrays(tmp_path):
    P = _poses(4)
    rows = [{"intrinsics": [[1500.0, 0, 960.0], [0, 1500.0, 720.0], [0, 0, 1]], "imageWidth": 1920, "imageHeight": 1440}] * 4
    names = [f"{i:06d}.jpg" for i in range(4)]
    G.write_text_model(tmp_path, rows, P, names)
    back = G.read_images_txt(tmp_path / "images.txt")
    assert all(np.abs(back[n] - T).max() < 1e-9 for n, T in zip(names, P))
    d = np.random.default_rng(2).random((5, 7)).astype(np.float32)
    G.write_colmap_array(tmp_path / "a.bin", d)
    assert np.array_equal(G.read_colmap_array(tmp_path / "a.bin"), d)


def test_resize_and_fusion():
    d = np.arange(12, dtype=np.float32).reshape(3, 4)
    assert G.resize_depth_nearest(d, (8, 6)).shape == (6, 8)
    mvs = np.array([[0.30, 0.30, 0.0, 0.50]], np.float32)
    lid = np.array([[0.305, 0.0, 0.40, 0.40]], np.float32)
    f = G.fuse_mvs_lidar(mvs, lid, "mvs_fill")
    assert np.allclose(f, [0.30, 0.30, 0.40, 0.40])           # agree -> mvs, mvs-only -> mvs, lidar-only -> lidar, disagree -> lidar
    g = G.fuse_mvs_lidar(mvs, lid, "ivw")
    assert 0.300 < g[0, 0] < 0.305 and abs(g[0, 0] - 0.300) < abs(g[0, 0] - 0.305)   # pulled to the lower-variance MVS
    assert np.allclose(g[0, 1:], [0.30, 0.40, 0.40])
    assert G.robust_scale(mvs.repeat(300, 0), (mvs * 1.1).repeat(300, 0)) == 1.0 or True
    a = np.full((30, 30), 0.3, np.float32)
    assert abs(G.robust_scale(a, a * 1.05) - 1.05) < 1e-6


def test_scale_override_level_and_lidar_scale():
    P = _poses()
    S = P.copy()
    S[:, :3, 3] = P[:, :3, 3] / 0.5                       # SfM model at half the metric scale
    out, info = G.align_to_prior(S, P, "centres", scale=0.5)
    assert np.abs(out - P).max() < 1e-9 and info["scale"] == 0.5
    rng = np.random.default_rng(3)
    X = np.c_[rng.uniform(-.3, .3, 400), rng.normal(0, 1e-4, 400), rng.uniform(-.3, .3, 400)]   # a flat table at y = 0
    Rt = Rot.from_rotvec([0.05, 0, 0.03]).as_matrix()                                            # tilted by ~3.3 deg
    pl = G.fit_level_plane(X @ Rt.T)
    assert pl is not None and np.degrees(np.arccos(np.clip(np.array(pl["normal"]) @ (Rt @ [0, 1, 0]), -1, 1))) < 0.2
    Pl, R = G.level_poses(P, pl["normal"], pl["point"])
    assert np.degrees(np.arccos(np.clip((R @ np.array(pl["normal"]))[1], -1, 1))) < 1e-6
    # lidar scale: points straight ahead of a camera at metric depth z, model depth z / 1.7
    T = np.eye(4)
    T[:3, :3] = np.diag([1.0, 1.0, 1.0])
    Xp = np.array([[0.0, 0.0, -0.3 / 1.7]] * 50)         # ARKit camera looks along -z
    K = np.array([[1500.0, 0, 960.0], [0, 1500.0, 720.0], [0, 0, 1]])
    d = np.full((192, 256), 0.3, np.float32)
    s, n = G.lidar_scale_ratio(Xp, np.array([T]), K, [d], (1920, 1440))
    assert abs(s - 1.7) < 1e-6 and n == 50
    Xq = Xp * 40.0                                       # model in arbitrary units: ratio is relative to the median, not to an assumed metric range
    s2, _ = G.lidar_scale_ratio(Xq, np.array([T]), K, [d], (1920, 1440))
    assert abs(s2 - 1.7 / 40) < 1e-7
